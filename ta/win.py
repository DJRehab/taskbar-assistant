"""Windows backend: mss screenshots, Windows.Media.Ocr (on-device), Caps Lock through
keybd_event, and a system tray icon that shows the answer letter."""

import asyncio
import ctypes
import os
import shutil
import subprocess
from ctypes import wintypes

from PySide6.QtCore import QObject, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor, QCursor, QFont, QGuiApplication, QIcon, QPainter, QPainterPath, QPixmap,
)

from . import icons
from PySide6.QtWidgets import QSystemTrayIcon

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
_H = wintypes.HWND
for _name, _args, _res in [
    ("GetForegroundWindow", [], _H), ("GetTopWindow", [_H], _H), ("GetWindow", [_H, wintypes.UINT], _H),
    ("IsWindowVisible", [_H], wintypes.BOOL), ("IsIconic", [_H], wintypes.BOOL),
    ("GetWindowThreadProcessId", [_H, ctypes.POINTER(wintypes.DWORD)], wintypes.DWORD),
    ("GetWindowLongW", [_H, ctypes.c_int], ctypes.c_long),
    ("GetClassNameW", [_H, wintypes.LPWSTR, ctypes.c_int], ctypes.c_int),
    ("GetWindowRect", [_H, ctypes.c_void_p], wintypes.BOOL),
    ("GetKeyState", [ctypes.c_int], ctypes.c_short),
    ("keybd_event", [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_void_p], None),
]:
    _fn = getattr(user32, _name)
    _fn.argtypes, _fn.restype = _args, _res
dwmapi.DwmGetWindowAttribute.argtypes = [_H, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long

# ---- paths / process ------------------------------------------------------------
SETTINGS_PATH = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                             "taskbar-assistant", "settings.json")
LOG_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "TaskbarAssistant")
SUBPROCESS_KW = {"creationflags": 0x08000000}  # CREATE_NO_WINDOW: no console flash per call


def find_claude() -> str:
    native = os.path.expanduser(r"~\.local\bin\claude.exe")  # the native installer's location
    if os.path.exists(native):
        return native
    return shutil.which("claude") or native  # npm installs a claude.cmd shim


def find_codex() -> str:
    return shutil.which("codex") or "codex"  # npm installs a codex.cmd shim


def open_terminal(cmd: list[str]) -> None:
    """Runs cmd in a new console window that stays open, so its prompts stay visible."""
    # cmd /k drops the first and last quote of what follows: an extra pair keeps a quoted
    # path with spaces intact
    subprocess.Popen(f'cmd.exe /k "{subprocess.list2cmdline(cmd)}"',
                     creationflags=0x00000010)  # CREATE_NEW_CONSOLE


# ---- hotkey labels ----------------------------------------------------------------
MOD_SYMBOLS = {"ctrl": "Ctrl", "alt": "Alt", "cmd": "Win", "shift": "Shift"}
# Left Ctrl + Alt. The AltGr key reports as alt_gr, so typing @ { } with AltGr won't fire it.
DEFAULT_HOTKEY = ["ctrl", "alt"]
DEFAULT_HOTKEY_LABEL = "Ctrl + Alt"


def hotkey_hint(parts: list[str]) -> str:
    return "+".join(parts)


# ---- fonts --------------------------------------------------------------------------
FONT_FILES = {}
BASE_FAMILIES = ["Segoe UI Variable Text", "Segoe UI"]
MONO_FAMILIES = ["Cascadia Mono", "Consolas"]


# ---- capture ------------------------------------------------------------------------
class _RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


_SKIP_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW",
                 "NotifyIconOverflowWindow", "Windows.UI.Core.CoreWindow"}


def _window_rect(hwnd):
    """Visible bounds in physical pixels (without the invisible resize border)."""
    r = _RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)):
        user32.GetWindowRect(hwnd, ctypes.byref(r))  # DWMWA_EXTENDED_FRAME_BOUNDS failed
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def _usable(hwnd) -> bool:
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == os.getpid():
        return False
    if user32.GetWindowLongW(hwnd, -20) & 0x80:  # WS_EX_TOOLWINDOW
        return False
    cloaked = ctypes.c_int(0)  # hidden UWP windows / other virtual desktops
    dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), 4)
    if cloaked.value:
        return False
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    if buf.value in _SKIP_CLASSES:
        return False
    _, _, w, h = _window_rect(hwnd)
    return w > 200 and h > 150


def _front_window():
    """The foreground window, or the topmost usable one if that's ours / unusable."""
    fg = user32.GetForegroundWindow()
    if _usable(fg):
        return fg
    h = user32.GetTopWindow(None)
    while h:  # z-order, front to back
        if _usable(h):
            return h
        h = user32.GetWindow(h, 2)  # GW_HWNDNEXT
    return None


def _grab(path, x, y, w, h):
    import mss
    import mss.tools
    with mss.mss() as sct:
        if w <= 0 or h <= 0:  # whole virtual screen
            mon = sct.monitors[0]
        else:
            mon = {"left": int(x), "top": int(y), "width": int(w), "height": int(h)}
        img = sct.grab(mon)
        mss.tools.to_png(img.rgb, img.size, output=path)


def capture(path: str, mode: str, region, select_cb) -> bool:
    """Writes a PNG to path. Returns False if the user cancelled a selection.
    region and select_cb()'s result are [x, y, w, h] in physical pixels."""
    if mode == "select":
        rect = select_cb()  # our own crosshair overlay (Windows has no CLI for this)
        if not rect:
            return False
        _grab(path, *rect)
        return True
    if mode == "region" and region:
        _grab(path, *region)
        return True
    hwnd = _front_window()
    if hwnd:
        _grab(path, *_window_rect(hwnd))
    else:
        _grab(path, 0, 0, 0, 0)
    return True


def to_capture_rect(qrect) -> list:
    """Qt logical coords -> physical pixels for mss. Qt 6 keeps each screen's top-left at its
    native position and scales only within the screen, so map relative to that screen."""
    scr = QGuiApplication.screenAt(qrect.center()) or QGuiApplication.primaryScreen()
    g, dpr = scr.geometry(), scr.devicePixelRatio()
    return [round(g.x() + (qrect.x() - g.x()) * dpr), round(g.y() + (qrect.y() - g.y()) * dpr),
            round(qrect.width() * dpr), round(qrect.height() * dpr)]


# ---- OCR ----------------------------------------------------------------------------
async def _ocr_async(path):
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage import FileAccessMode, StorageFile
    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        return ""
    f = await StorageFile.get_file_from_path_async(os.path.abspath(path))
    stream = await f.open_async(FileAccessMode.READ)
    decoder = await BitmapDecoder.create_async(stream)
    bitmap = await decoder.get_software_bitmap_async()
    result = await engine.recognize_async(bitmap)
    return "\n".join(line.text for line in result.lines)


def ocr(image_path: str) -> str:
    """On-device OCR with Windows.Media.Ocr (uses the OCR packs of your Windows display
    languages). Returns '' if it isn't available, so the image gets sent instead."""
    try:
        return asyncio.run(_ocr_async(image_path))
    except Exception as e:  # noqa: BLE001
        print(f"OCR unavailable ({type(e).__name__}: {e}); sending the image", flush=True)
        return ""


# ---- Caps Lock ----------------------------------------------------------------------
_VK_CAPITAL = 0x14


def caps_get() -> bool:
    return bool(user32.GetKeyState(_VK_CAPITAL) & 1)


def caps_set(on: bool):
    if caps_get() != bool(on):  # a synthetic Caps Lock press toggles it
        user32.keybd_event(_VK_CAPITAL, 0x3A, 0x1, 0)        # KEYEVENTF_EXTENDEDKEY
        user32.keybd_event(_VK_CAPITAL, 0x3A, 0x1 | 0x2, 0)  # + KEYEVENTF_KEYUP


# ---- permissions (none needed on Windows) -------------------------------------------
def missing_permissions() -> list[str]:
    return []


def open_permission_settings():
    pass


# ---- windows ------------------------------------------------------------------------
def app_setup(qapp):
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("local.taskbar-assistant")
    except Exception:  # noqa: BLE001
        pass


def style_popup(widget, radius, blur=True, interactive=True) -> bool:
    return False  # no blur: the panel paints a near-opaque tint instead


def style_overlay(widget):
    pass


def refresh_shadow(widget):
    pass


def activate_app():
    pass


def give_back_focus():
    pass  # Windows re-activates the previous window when ours hides


# ---- tray icon ----------------------------------------------------------------------
def _light_taskbar() -> bool:
    """Windows light theme: the taskbar is light, so tray glyphs should be dark."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion"
                            r"\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "SystemUsesLightTheme")[0] == 1
    except OSError:
        return False


def _icon_for(text: str, style: str = "letter", options=None) -> QIcon:
    """The tray icon: an amber tile with 1-2 characters, or a plain bars / dots glyph."""
    icon = QIcon()
    if style in ("bars", "dots"):
        ink = QColor(28, 28, 30) if _light_taskbar() else QColor(255, 255, 255)
        for size in (16, 20, 24, 32, 40, 48, 64):
            icon.addPixmap(QPixmap.fromImage(icons.image(text, style, size, size, ink, size * 0.12,
                                                         options)))
        return icon
    shown = text if len(text) <= 2 else ("✓" if text not in ("…",) else text)
    for size in (16, 20, 24, 32, 40, 48, 64):
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        idle = text == "TA"
        path = QPainterPath()
        path.addRoundedRect(QRectF(0.5, 0.5, size - 1, size - 1), size * 0.22, size * 0.22)
        p.fillPath(path, QColor(60, 60, 66) if idle else
                   QColor(255, 102, 92) if text == "!" else QColor(255, 184, 76))
        f = QFont("Segoe UI")
        f.setBold(True)
        f.setPixelSize(int(size * (0.62 if len(shown) == 1 else 0.46)))
        p.setFont(f)
        p.setPen(QColor(255, 255, 255) if idle or text == "!" else QColor(32, 21, 6))
        p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, shown)
        p.end()
        icon.addPixmap(pm)
    return icon


class StatusItem(QObject):
    """Tray icon. Shows the answer letter (✓ for longer answers); the tooltip holds
    the full answer + reason. Left click opens the panel, right click a small menu."""
    clicked = Signal()
    hoverEnter = Signal()
    hoverExit = Signal()
    HAS_HOVER = True

    def __init__(self, text):
        super().__init__()
        self.text, self.style, self.tip, self.options = text, "letter", "", None
        self.tray = QSystemTrayIcon(_icon_for(text))
        self.tray.setToolTip("Taskbar Assistant")
        self.tray.activated.connect(self._activated)
        self.tray.show()
        # Windows has no tray hover event: watch the mouse over the icon instead, and show
        # the same answer bubble as on macOS
        self.hovering = False
        self.hoverTimer = QTimer(self)
        self.hoverTimer.timeout.connect(self._poll_hover)
        self.hoverTimer.start(120)

    def _icon_rect(self):
        g = self.tray.geometry()
        return g if g.isValid() and not g.isEmpty() else None

    def _poll_hover(self):
        g = self._icon_rect()
        inside = g is not None and g.adjusted(-1, -1, 1, 1).contains(QCursor.pos())
        if inside != self.hovering:
            self.hovering = inside
            (self.hoverEnter if inside else self.hoverExit).emit()

    def _activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.clicked.emit()

    def set_text(self, text, options=None):
        """options: how many options the question has (bars / dots icons draw that many)."""
        self.text, self.options = text, options
        self.tray.setIcon(_icon_for(text, self.style, options))

    def set_style(self, style):
        self.style = style
        self.set_text(self.text, self.options)

    def set_tooltip(self, text):
        # The hover bubble shows the answer; the native tooltip would cover it. Only when
        # the icon's position is unknown (hidden under ^) fall back to the tooltip.
        self.tray.setToolTip("" if self._icon_rect() else text[:120])  # max 127 chars

    def anchor(self) -> QRect:
        return self.tray.geometry()

    def set_menu(self, menu):
        """Right-click menu (built by the UI)."""
        self.tray.setContextMenu(menu)

    def notify(self, title, text):
        self.tray.showMessage(title, text, QSystemTrayIcon.Information, 6000)

    def remove(self):
        self.tray.hide()

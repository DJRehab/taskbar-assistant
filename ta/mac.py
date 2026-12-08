"""macOS backend: screencapture, Vision OCR, IOKit Caps Lock, a native NSStatusItem
(so the menu bar shows the answer as text) and AppKit touches on the Qt windows
(blur, menu-level, all Spaces)."""

import ctypes
import ctypes.util
import os
import shutil
import subprocess

import objc
from AppKit import (
    NSApplication, NSAppearance, NSBezierPath, NSColor, NSFont, NSFontWeightSemibold,
    NSImage, NSMakeRect, NSScreen, NSStatusBar, NSTrackingArea, NSURL, NSVisualEffectView,
    NSWorkspace,
)
from Foundation import NSObject
from PySide6.QtCore import QObject, QPoint, QRect, Signal

# ---- paths / process ------------------------------------------------------------
SETTINGS_PATH = os.path.expanduser("~/.config/taskbar-assistant/settings.json")
LOG_DIR = os.path.expanduser("~/Library/Logs")
SUBPROCESS_KW = {}

# Opened from Finder an app gets a bare PATH (/usr/bin:/bin:...): add where the claude and
# codex CLIs usually live, for find_claude() / find_codex() and for whatever they start
_path = os.environ.get("PATH", "").split(os.pathsep)
os.environ["PATH"] = os.pathsep.join(
    [d for d in (os.path.expanduser("~/.local/bin"), "/opt/homebrew/bin", "/usr/local/bin")
     if d not in _path] + _path)


def find_claude() -> str:
    return shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")


def find_codex() -> str:
    return shutil.which("codex") or "/opt/homebrew/bin/codex"


def open_terminal(cmd: list[str]) -> None:
    """Runs cmd in a new Terminal window (a .command file: needs no Automation permission)."""
    import shlex
    import tempfile
    fd, path = tempfile.mkstemp(prefix="ta-signin-", suffix=".command")
    with os.fdopen(fd, "w") as f:
        f.write(f"#!/bin/zsh\nexport PATH={shlex.quote(os.environ['PATH'])}\n"
                f"{shlex.join(cmd)}\nrm -f {shlex.quote(path)}\n")
    os.chmod(path, 0o700)
    subprocess.Popen(["open", "-a", "Terminal", path])


# ---- hotkey labels ----------------------------------------------------------------
MOD_SYMBOLS = {"ctrl": "⌃ Control", "alt": "⌥ Option", "cmd": "⌘ Command", "shift": "⇧ Shift"}
DEFAULT_HOTKEY = ["ctrl", "alt"]
DEFAULT_HOTKEY_LABEL = "⌃ Control + ⌥ Option"
_MOD_GLYPHS = "⌃⌥⇧⌘"


def hotkey_hint(parts: list[str]) -> str:
    """'⌃ Control + ⌥ Option' parts -> '⌃⌥' for the Capture button."""
    glyphs = [p[0] if p[:1] in _MOD_GLYPHS else p for p in parts]
    return ("" if all(g in _MOD_GLYPHS for g in glyphs) else " ").join(glyphs)


# ---- fonts --------------------------------------------------------------------------
FONT_FILES = {"rounded": "/System/Library/Fonts/SFNSRounded.ttf",
              "mono": "/System/Library/Fonts/SFNSMono.ttf"}
BASE_FAMILIES = [".AppleSystemUIFont", "Helvetica Neue"]
MONO_FAMILIES = ["SF Mono", "Menlo"]


# ---- capture ------------------------------------------------------------------------
def _front_window_id() -> int | None:
    """Id of the frontmost other app's main window (skips menu bar, Dock, our panel)."""
    import Quartz
    me = os.getpid()
    front = NSWorkspace.sharedWorkspace().frontmostApplication()
    front_pid = front.processIdentifier() if front else None
    wins = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
        Quartz.kCGNullWindowID) or []
    candidates = []
    for w in wins:  # ordered front to back
        b = w.get("kCGWindowBounds", {})
        if (w.get("kCGWindowLayer") == 0 and w.get("kCGWindowOwnerPID") != me
                and b.get("Width", 0) > 200 and b.get("Height", 0) > 150):
            candidates.append(w)
    for w in candidates:
        if w.get("kCGWindowOwnerPID") == front_pid:
            return int(w["kCGWindowNumber"])
    return int(candidates[0]["kCGWindowNumber"]) if candidates else None


def capture(path: str, mode: str, region, select_cb) -> bool:
    """Writes a PNG to path. Returns False if the user cancelled a selection.
    select_cb is unused here: macOS has its own crosshair (screencapture -i)."""
    if mode == "select":  # native crosshair selection, Esc cancels
        subprocess.run(["screencapture", "-i", "-s", "-x", "-t", "png", path],
                       check=False, capture_output=True)
        return os.path.exists(path)
    if mode == "region" and region:
        x, y, w, h = (int(round(v)) for v in region)
        subprocess.run(["screencapture", "-x", "-t", "png", f"-R{x},{y},{w},{h}", path],
                       check=False, capture_output=True)
        if not os.path.exists(path):
            raise RuntimeError("Screenshot blocked: allow Screen Recording")
        return True
    wid = _front_window_id()
    cmd = ["screencapture", "-x", "-o", "-t", "png"] + (["-l", str(wid)] if wid else []) + [path]
    subprocess.run(cmd, check=False, capture_output=True)
    if not os.path.exists(path):
        subprocess.run(["screencapture", "-x", "-t", "png", path], check=False, capture_output=True)
    if not os.path.exists(path):
        raise RuntimeError("Screenshot blocked: allow Screen Recording")
    return True


def to_capture_rect(qrect) -> list:
    """Qt global coords on macOS are already screen points with a top-left origin,
    which is what screencapture -R wants."""
    return [qrect.x(), qrect.y(), qrect.width(), qrect.height()]


# ---- OCR ----------------------------------------------------------------------------
def ocr(image_path: str) -> str:
    """On-device text recognition with Apple's Vision framework (free, ~0.4s)."""
    import Vision
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(True)
    if hasattr(req, "setAutomaticallyDetectsLanguage_"):
        req.setAutomaticallyDetectsLanguage_(True)
    handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(
        NSURL.fileURLWithPath_(image_path), None)
    ok, _ = handler.performRequests_error_([req], None)
    if not ok:
        return ""
    obs = sorted(req.results() or [],
                 key=lambda o: (-round(o.boundingBox().origin.y, 2), o.boundingBox().origin.x))
    return "\n".join(o.topCandidates_(1)[0].string() for o in obs if o.topCandidates_(1))


# ---- Caps Lock (IOKit HID) ----------------------------------------------------------
_caps = {}


def _caps_open():
    if _caps:
        return _caps["io"], _caps["conn"]
    u32 = ctypes.c_uint32
    io = ctypes.cdll.LoadLibrary(ctypes.util.find_library("IOKit"))
    libc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("c"))
    io.IOServiceMatching.restype = ctypes.c_void_p
    io.IOServiceMatching.argtypes = [ctypes.c_char_p]
    io.IOServiceGetMatchingService.restype = u32
    io.IOServiceGetMatchingService.argtypes = [u32, ctypes.c_void_p]
    io.IOServiceOpen.argtypes = [u32, u32, u32, ctypes.POINTER(u32)]
    io.IOObjectRelease.argtypes = [u32]
    io.IOHIDGetModifierLockState.argtypes = [u32, ctypes.c_int, ctypes.POINTER(ctypes.c_bool)]
    io.IOHIDSetModifierLockState.argtypes = [u32, ctypes.c_int, ctypes.c_bool]
    svc = io.IOServiceGetMatchingService(0, io.IOServiceMatching(b"IOHIDSystem"))
    if not svc:
        raise RuntimeError("IOHIDSystem not found")
    conn = u32()
    err = io.IOServiceOpen(svc, u32.in_dll(libc, "mach_task_self_").value, 1,  # param connect
                           ctypes.byref(conn))
    io.IOObjectRelease(svc)
    if err:
        raise RuntimeError(f"IOServiceOpen failed ({err})")
    _caps.update(io=io, conn=conn.value)
    return io, conn.value


def caps_get() -> bool:
    io, conn = _caps_open()
    st = ctypes.c_bool()
    io.IOHIDGetModifierLockState(conn, 1, ctypes.byref(st))  # 1 = Caps Lock
    return st.value


def caps_set(on: bool):
    io, conn = _caps_open()
    io.IOHIDSetModifierLockState(conn, 1, on)


# ---- permissions --------------------------------------------------------------------
def missing_permissions() -> list[str]:
    from ApplicationServices import AXIsProcessTrusted
    import Quartz
    missing = []
    if not AXIsProcessTrusted():
        missing.append("accessibility")
    if not Quartz.CGPreflightScreenCaptureAccess():
        missing.append("screen")
    return missing


def open_permission_settings():
    import Quartz
    from ApplicationServices import AXIsProcessTrusted
    pane = "Privacy_Accessibility" if not AXIsProcessTrusted() else "Privacy_ScreenCapture"
    if not Quartz.CGPreflightScreenCaptureAccess():
        Quartz.CGRequestScreenCaptureAccess()
    NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(
        f"x-apple.systempreferences:com.apple.preference.security?{pane}"))


# ---- windows ------------------------------------------------------------------------
def app_setup(qapp):
    NSApplication.sharedApplication().setActivationPolicy_(1)  # accessory: menu bar only


def _nswindow(widget):
    from PySide6.QtGui import QGuiApplication
    if QGuiApplication.platformName() != "cocoa":  # offscreen / minimal: no real NSView
        raise RuntimeError("not running on the cocoa platform")
    view = objc.objc_object(c_void_p=int(widget.winId()))
    return view.window()


def _rounded_mask(r):
    """Stretchable rounded-rect mask, so the blurred panel gets real rounded corners."""
    def draw(rect):
        NSColor.blackColor().set()
        NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, r, r).fill()
        return True
    img = NSImage.imageWithSize_flipped_drawingHandler_((2 * r + 1, 2 * r + 1), False, draw)
    img.setCapInsets_((r, r, r, r))
    img.setResizingMode_(1)  # stretch
    return img


def style_popup(widget, radius, blur=True, interactive=True) -> bool:
    """Menu-level, on every Space and over full-screen apps, dark, with the HUD blur
    behind the (translucent) Qt content. Returns True if the blur is in place."""
    try:
        win = _nswindow(widget)
        win.setLevel_(101)  # like a menu
        win.setCollectionBehavior_((1 << 0) | (1 << 8))  # all spaces + over full-screen apps
        win.setHidesOnDeactivate_(False)
        win.setOpaque_(False)
        win.setBackgroundColor_(NSColor.clearColor())
        win.setHasShadow_(True)
        win.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameDarkAqua"))
        if not interactive:
            win.setIgnoresMouseEvents_(True)
        if not blur:
            return False
        content = win.contentView()
        fx = NSVisualEffectView.alloc().initWithFrame_(content.frame())
        fx.setMaterial_(13)       # HUD
        fx.setBlendingMode_(0)    # blur what's behind the window
        fx.setState_(1)           # always active
        fx.setMaskImage_(_rounded_mask(radius))
        fx.setAutoresizingMask_(2 | 16)  # width + height sizable
        content.superview().addSubview_positioned_relativeTo_(fx, -1, content)  # below Qt
        return True
    except Exception as e:  # noqa: BLE001 - cosmetic only
        print(f"blur unavailable: {e}", flush=True)
        return False


def style_overlay(widget):
    try:
        win = _nswindow(widget)
        win.setLevel_(1000)  # above everything, menu bar included
        win.setCollectionBehavior_((1 << 0) | (1 << 8))
        f = NSScreen.screens()[0].frame().size.height
        g = widget.geometry()
        win.setFrame_display_(NSMakeRect(g.x(), f - g.y() - g.height(), g.width(), g.height()),
                              True)
    except Exception:  # noqa: BLE001
        pass


def refresh_shadow(widget):
    try:
        _nswindow(widget).invalidateShadow()
    except Exception:  # noqa: BLE001
        pass


def activate_app():
    NSApplication.sharedApplication().activateIgnoringOtherApps_(True)


def give_back_focus():
    """After the panel closes, hand focus back to the app that had it."""
    app = NSApplication.sharedApplication()
    if app.isActive():
        app.hide_(None)  # our status item stays; the previous app becomes active again


# ---- menu bar item ------------------------------------------------------------------
class _StatusTarget(NSObject):
    def initWithOwner_(self, owner):
        self = objc.super(_StatusTarget, self).init()
        if self is None:
            return None
        self.owner = owner
        return self

    def clicked_(self, sender):
        ev = NSApplication.sharedApplication().currentEvent()
        right = ev is not None and (ev.type() == 4 or ev.modifierFlags() & (1 << 18))  # ctrl
        if right and self.owner.menu is not None:
            self.owner.popMenu()
        else:
            self.owner.clicked.emit()

    def mouseEntered_(self, event):
        self.owner.hoverEnter.emit()

    def mouseExited_(self, event):
        self.owner.hoverExit.emit()


class StatusItem(QObject):
    """Native NSStatusItem: the menu bar shows the answer as text (up to 22 chars)."""
    clicked = Signal()
    hoverEnter = Signal()
    hoverExit = Signal()
    HAS_HOVER = True

    def __init__(self, text):
        super().__init__()
        self.item = NSStatusBar.systemStatusBar().statusItemWithLength_(-1)
        self.target = _StatusTarget.alloc().initWithOwner_(self)
        btn = self.item.button()
        btn.setTitle_(text)
        btn.setFont_(NSFont.monospacedDigitSystemFontOfSize_weight_(13, NSFontWeightSemibold))
        btn.setTarget_(self.target)
        btn.setAction_("clicked:")
        btn.sendActionOn_((1 << 2) | (1 << 4))  # left + right mouse up
        self.menu = None
        btn.addTrackingArea_(NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            NSMakeRect(0, 0, 0, 0), 0x01 | 0x80 | 0x200, self.target, None))

    def set_text(self, text, options=None):
        """options: how many options the question has (bars / dots icons draw that many)."""
        self.text, self.options = text, options
        btn = self.item.button()
        if getattr(self, "style", "letter") == "letter":
            btn.setImage_(None)
            btn.setTitle_(text)
            return
        # bars / dots: a template image, tinted by macOS like the other menu bar icons
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice
        from PySide6.QtGui import QColor
        from Foundation import NSData
        from . import icons
        w = round(icons.width_for(text, self.style, 15, options))  # wider for 5+ options
        img = icons.image(text, self.style, w * 2, 15 * 2, QColor(0, 0, 0), 0.0, options)
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.WriteOnly)
        img.save(buf, "PNG")
        data = bytes(ba.data())
        ns = NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(data, len(data)))
        ns.setSize_((w, 15))
        ns.setTemplate_(True)
        btn.setTitle_("")
        btn.setImage_(ns)

    def set_style(self, style):
        self.style = style
        self.set_text(getattr(self, "text", ""), getattr(self, "options", None))

    def set_tooltip(self, text):
        pass  # the hover preview bubble does this job on macOS

    def notify(self, title, text):
        pass  # nothing to report on macOS (Windows: install / update messages)

    def set_menu(self, menu):
        """Right-click (or Ctrl-click) menu (built by the UI)."""
        self.menu = menu

    def popMenu(self):
        a = self.anchor()
        self.menu.popup(QPoint(a.left(), a.bottom() + 4))

    def anchor(self) -> QRect:
        """The icon's rect in Qt global coordinates (top-left origin)."""
        btn = self.item.button()
        bwin = btn.window()
        r = bwin.convertRectToScreen_(btn.convertRect_toView_(btn.bounds(), None))
        main_h = NSScreen.screens()[0].frame().size.height
        return QRect(int(r.origin.x), int(main_h - r.origin.y - r.size.height),
                     int(r.size.width), int(r.size.height))

    def remove(self):
        NSStatusBar.systemStatusBar().removeStatusItem_(self.item)

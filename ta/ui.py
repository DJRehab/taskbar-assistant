"""The app: one Qt UI for macOS and Windows. Platform specifics live in ta/mac.py and
ta/win.py (through ta/plat.py); everything else lives here and in ta/core.py."""

import functools
import html
import math
import os
import re
import sys
import tempfile
import threading
import time

from PySide6.QtCore import (
    QAbstractAnimation, QEasingCurve, QEvent, QLockFile, QObject, QParallelAnimationGroup,
    QPoint, QPointF, QPropertyAnimation, QRect, QRectF, Qt, QTimer, Signal,
)
from PySide6.QtGui import (
    QAbstractTextDocumentLayout, QColor, QCursor, QFont, QFontDatabase, QFontMetricsF,
    QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPalette, QPen,
    QRadialGradient, QTextDocument,
)
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QLayout, QMenu, QScrollArea, QStackedWidget,
    QVBoxLayout, QWidget,
)
from pynput import keyboard

from . import __version__, core, i18n, icons, plat, updater
from .i18n import t
from .core import (
    CAPS, CAPTURE_MODES, CAPTURE_SHORT, CORNER_DWELL, CORNER_EDGE, CORNER_POLL, CORNER_REARM,
    EFFORTS, HISTORY_ROWS, IDLE_ICON, INSTALL_URLS, MENU_BAR_MAX, MODEL_KEYS, MODELS, PANEL_W,
    PREVIEW_W, PROVIDERS, QUESTION_MODES, QUESTION_SHORT, QUESTION_TAGS, SEND_MODES, SEND_SHORT,
    TRIGGER_MODES, CaptureCancelled, ask, build_content, latex_to_unicode, load_settings, save_settings,
)

IS_WIN = sys.platform == "win32"


# ---- keys -------------------------------------------------------------------------
MOD_NAMES = {
    keyboard.Key.ctrl: "ctrl", keyboard.Key.ctrl_l: "ctrl", keyboard.Key.ctrl_r: "ctrl",
    keyboard.Key.alt: "alt", keyboard.Key.alt_l: "alt", keyboard.Key.alt_r: "alt",
    keyboard.Key.cmd: "cmd", keyboard.Key.cmd_l: "cmd", keyboard.Key.cmd_r: "cmd",
    keyboard.Key.shift: "shift", keyboard.Key.shift_l: "shift", keyboard.Key.shift_r: "shift",
}
MOD_ORDER = ["ctrl", "alt", "shift", "cmd"]


def key_id(key) -> str:
    # Windows: AltGr (right Alt) also sends a fake left Ctrl. Keep it apart from "alt" so
    # typing @ { } \ with AltGr doesn't look like Ctrl + Alt.
    if IS_WIN and key == keyboard.Key.alt_gr:
        return "altgr"
    if key in MOD_NAMES:
        return MOD_NAMES[key]
    if isinstance(key, keyboard.Key):
        return key.name
    if getattr(key, "vk", None) is not None:
        return f"vk:{key.vk}"
    return f"char:{key.char}"


def key_label(key) -> str:
    kid = key_id(key)
    if kid in plat.MOD_SYMBOLS:
        return plat.MOD_SYMBOLS[kid]
    if kid == "altgr":
        return "AltGr"
    if isinstance(key, keyboard.Key):
        return key.name.upper()
    return (key.char or kid).upper()


# ---- theme ----------------------------------------------------------------------
def rgba(r, g, b, a=1.0) -> QColor:
    c = QColor(int(round(r)), int(round(g)), int(round(b)))
    c.setAlphaF(a)
    return c


def alpha(c: QColor, a: float) -> QColor:
    c = QColor(c)
    c.setAlphaF(a)
    return c


ACCENT = rgba(255, 184, 76)          # amber
ACCENT_HI = rgba(255, 206, 134)      # amber, hovered
ACCENT_2 = rgba(255, 130, 54)        # tile gradient end
ACCENT_INK = rgba(32, 21, 6)         # text drawn on amber
INK = rgba(255, 255, 255, 0.92)
INK_2 = rgba(255, 255, 255, 0.58)
INK_3 = rgba(255, 255, 255, 0.36)
TRACK = rgba(255, 255, 255, 0.06)
HOVER = rgba(255, 255, 255, 0.11)
HAIRLINE = rgba(255, 255, 255, 0.09)
PANEL_TINT = rgba(17, 17, 20, 0.80)   # over the blur (macOS)
PANEL_SOLID = rgba(24, 24, 28, 0.97)  # no blur (Windows)
GOOD = rgba(96, 214, 142)
BAD = rgba(255, 102, 92)
WARN = rgba(255, 162, 70)
MEDIUM, SEMIBOLD, BOLD, HEAVY = 0.23, 0.3, 0.4, 0.56   # AppKit weight scale
RADIUS = 16
SCROLL_INSET = 6     # scrolled content stops this far from the panel's top / bottom edge
SCROLLBAR_W = 8
SCROLL_CSS = f"""
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: {SCROLLBAR_W}px; margin: 4px 2px 4px 0; }}
QScrollBar::handle:vertical {{ background: rgba(255, 255, 255, 46); border-radius: 3px;
                               min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: rgba(255, 255, 255, 90); }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
"""

_FAM = {}


def init_fonts():
    for key, path in plat.FONT_FILES.items():
        if os.path.exists(path):
            fams = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(path))
            if fams:
                _FAM[key] = fams[0]
    have = set(QFontDatabase.families())
    _FAM["base"] = next((f for f in plat.BASE_FAMILIES if f in have), QApplication.font().family())
    _FAM.setdefault("mono", next((f for f in plat.MONO_FAMILIES if f in have),
                                 QFontDatabase.systemFont(QFontDatabase.FixedFont).family()))
    _FAM.setdefault("rounded", _FAM["base"])


def _qweight(w):
    return (QFont.ExtraBold if w >= 0.5 else QFont.Bold if w >= 0.4 else QFont.DemiBold
            if w >= 0.3 else QFont.Medium if w >= 0.2 else QFont.Normal)


@functools.lru_cache(maxsize=None)
def font(size, weight=0.0, mono=False, rounded=False, kern=0.0) -> QFont:
    """size is in screen points / logical pixels, the same number on both platforms."""
    f = QFont(_FAM["mono" if mono else "rounded" if rounded else "base"])
    dpi = QGuiApplication.primaryScreen().logicalDotsPerInch() or 72
    f.setPointSizeF(size * 72.0 / dpi)
    f.setWeight(_qweight(weight))
    if kern:
        f.setLetterSpacing(QFont.AbsoluteSpacing, kern)
    return f


def text_width(text, fnt) -> float:
    return QFontMetricsF(fnt).horizontalAdvance(text)


def draw_text(p, text, rect, fnt, color, align="center", pad=0):
    p.setFont(fnt)
    p.setPen(color)
    r = QRectF(rect).adjusted(pad, 0, -pad, 0)
    a = {"left": Qt.AlignLeft, "right": Qt.AlignRight}.get(align, Qt.AlignHCenter)
    p.drawText(r, a | Qt.AlignVCenter | Qt.TextSingleLine | Qt.TextDontClip, text)


def fill_round(p, rect, radius, color):
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(QRectF(rect), radius, radius)


def oval(p, cx, cy, r, color):
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawEllipse(QPointF(cx, cy), r, r)


# ---- maths label ------------------------------------------------------------------------
class _Doc(QTextDocument):
    """Text document whose images (typeset formulas) come from a dict, not files."""
    def __init__(self):
        super().__init__()
        self.images = {}

    def loadResource(self, kind, url):
        img = self.images.get(url.toString())
        return img if img is not None else super().loadResource(kind, url)


class MathLabel(QWidget):
    """Wrapping label; $...$ parts are typeset with matplotlib (Unicode as a fallback)."""
    _n = 0

    def __init__(self, width, size, weight=0.0, color=INK, rounded=False):
        super().__init__()
        self.size_, self.color, self.w = size, color, width
        self.doc = _Doc()
        self.doc.setDocumentMargin(0)
        self.doc.setDefaultFont(font(size, weight, rounded=rounded))
        self.doc.setTextWidth(width)
        self.setFixedWidth(width)
        self.set_text("")

    def _image(self, tex):
        c = self.color
        with core._math_lock:
            r = core._math_png(tex, round(self.size_ * 1.05, 1),
                               (round(c.redF(), 3), round(c.greenF(), 3), round(c.blueF(), 3),
                                round(c.alphaF(), 3)))
        if not r:
            return None
        png, depth = r
        img = QImage.fromData(png)
        if img.isNull():
            return None
        w, h = img.width() / 2, img.height() / 2  # rendered at 144 dpi = 2x
        scale = min(1.0, self.w / w) if w else 1.0  # shrink long formulas to fit
        MathLabel._n += 1
        name = f"math{MathLabel._n}"
        self.doc.images[name] = img
        # baseline: Qt lays out and draws "middle"-aligned images at different heights
        return f'<img src="{name}" width="{w * scale:.1f}" height="{h * scale:.1f}">'

    def set_text(self, text, display=False, color=None):
        """display=True draws fractions full size (\\dfrac), for the big answer line."""
        if color is not None:
            self.color = color
        self.doc.images.clear()
        esc = lambda t: html.escape(t).replace("\n", "<br>")  # noqa: E731
        out, pos = [], 0
        for m in core._MATH_SPAN.finditer(text or ""):
            out.append(esc(text[pos:m.start()]))
            tex = core._math_src(m).strip()
            shown = re.sub(r"\\[td]?frac(?![a-z])", r"\\dfrac", tex) if display else tex
            out.append(self._image(shown) or esc(core._tex_unicode(tex).strip()))
            pos = m.end()
        out.append(esc((text or "")[pos:]))
        self.doc.setHtml("".join(out))
        self.setFixedHeight(math.ceil(self.doc.size().height()))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform
                         | QPainter.TextAntialiasing)
        ctx = QAbstractTextDocumentLayout.PaintContext()
        ctx.palette.setColor(QPalette.Text, self.color)
        self.doc.documentLayout().draw(p, ctx)


# ---- layout helpers ---------------------------------------------------------------
def label(text="", size=12, weight=0.0, color=INK, wrap=False, mono=False, rounded=False,
          width=None, kern=0.0):
    f = QLabel(text)
    f.setFont(font(size, weight, mono, rounded, kern))
    set_color(f, color)
    if wrap:
        f.setWordWrap(True)
    if width:
        f.setFixedWidth(width)
    return f


def set_color(lab, color):
    pal = lab.palette()
    pal.setColor(QPalette.WindowText, color)
    lab.setPalette(pal)


def caps(text, color=INK_3):
    """Small, letter-spaced section label."""
    return label(text, 9.5, SEMIBOLD, color, kern=1.1)


def _box(layout, items, spacing, align):
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    for it in items:
        if it is None:
            layout.addStretch(1)
        else:
            layout.addWidget(it, 0, align)
    w = QWidget()
    w.setLayout(layout)
    return w


def vstack(items, spacing=8):
    return _box(QVBoxLayout(), items, spacing, Qt.AlignLeft | Qt.AlignTop)


def hstack(items, spacing=8, align=Qt.AlignVCenter):
    return _box(QHBoxLayout(), items, spacing, align)


def sized(w, width, height=None):
    if height is None:
        w.setFixedWidth(width)
    else:
        w.setFixedSize(width, height)
    return w


class Hairline(QWidget):
    def __init__(self, w):
        super().__init__()
        self.setFixedSize(w, 1)

    def paintEvent(self, e):
        QPainter(self).fillRect(self.rect(), HAIRLINE)


# ---- custom controls --------------------------------------------------------------
class HoverWidget(QWidget):
    """Base for the custom controls: hover tracking, pointer cursor, click -> clicked(pt)."""
    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.hoverPt = None
        self.active = True
        self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self, e):
        self.hoverPt = e.position()
        self.update()

    def mouseMoveEvent(self, e):
        self.hoverPt = e.position()
        self.update()

    def leaveEvent(self, e):
        self.hoverPt = None
        self.update()

    def mousePressEvent(self, e):
        if self.active and e.button() == Qt.LeftButton:
            self.clicked(e.position())

    def clicked(self, pt):
        pass

    def hovered(self):
        return self.hoverPt is not None and self.active

    def set_active(self, on):
        self.active = on
        self.setCursor(Qt.PointingHandCursor if on else Qt.ArrowCursor)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.draw(p, QRectF(self.rect()))

    def draw(self, p, b):
        pass


class Pill(HoverWidget):
    """Rounded button. primary = amber fill. Optional right-aligned hint (e.g. the hotkey)."""
    def __init__(self, title, on_click, primary=False, hint=""):
        super().__init__()
        self.title, self.onClick, self.primary, self.hint = title, on_click, primary, hint

    def set_hint(self, hint):
        self.hint = hint
        self.update()

    def draw(self, p, b):
        if self.primary:
            fill_round(p, b, 10, ACCENT_HI if self.hovered() else ACCENT)
            ink, sub = ACCENT_INK, alpha(ACCENT_INK, 0.5)
        else:
            fill_round(p, b, 10, HOVER if self.hovered() else TRACK)
            ink, sub = (INK if self.active else INK_3), INK_3
        f = font(12.5, SEMIBOLD if self.primary else MEDIUM, rounded=True)
        if self.hint:
            draw_text(p, self.title, b, f, ink, "left", 14)
            draw_text(p, self.hint, b, font(12.5, MEDIUM, rounded=True), sub, "right", 14)
        else:
            draw_text(p, self.title, b, f, ink)

    def clicked(self, pt):
        self.onClick()


class Chips(HoverWidget):
    """Segmented picker: one rounded track, the chosen option filled amber."""
    def __init__(self, options, sel, on_pick):
        super().__init__()
        self.options, self.sel, self.onPick = list(options), sel, on_pick

    def set_sel(self, i):
        self.sel = i
        self.update()

    def set_options(self, options, sel):
        self.options, self.sel = list(options), sel
        self.update()

    def seg_rect(self, i):
        pad = 3
        w = (self.width() - 2 * pad) / len(self.options)
        return QRectF(pad + i * w, pad, w, self.height() - 2 * pad)

    def index_at(self, pt):
        if pt is None:
            return None
        return next((i for i in range(len(self.options)) if self.seg_rect(i).contains(pt)), None)

    def draw(self, p, b):
        fill_round(p, b, 9, TRACK)
        hov = self.index_at(self.hoverPt)
        for i, title in enumerate(self.options):
            r = self.seg_rect(i)
            chosen = i == self.sel
            if chosen:
                fill_round(p, r, 7, ACCENT)
            elif i == hov:
                fill_round(p, r, 7, HOVER)
            draw_text(p, title, r, font(11.5, SEMIBOLD if chosen else MEDIUM, rounded=True),
                      ACCENT_INK if chosen else (INK if i == hov else INK_2))

    def clicked(self, pt):
        i = self.index_at(pt)
        if i is not None and i != self.sel:
            self.set_sel(i)
            self.onPick(i)


# effort heat: one colour per detent, Low (warm yellow) -> Max (hot red)
HEAT = [(255, 216, 122), (255, 184, 76), (255, 148, 58), (255, 108, 56), (255, 66, 72)]


def heat(pos) -> QColor:
    """Colour at a fractional detent position (0 .. len(HEAT)-1)."""
    pos = max(0.0, min(pos, len(HEAT) - 1))
    i = min(int(pos), len(HEAT) - 2)
    t = pos - i
    return rgba(*(HEAT[i][k] + (HEAT[i + 1][k] - HEAT[i][k]) * t for k in range(3)))


class EffortSlider(HoverWidget):
    """Animated detent slider: drag or click, the knob glides and snaps, the track heats up."""
    def __init__(self, options, sel, on_pick):
        super().__init__()
        self.options, self.sel, self.onPick = list(options), sel, on_pick
        self.pos = self.target = float(sel)   # pos animates toward target
        self.dragging, self.phase = False, 0.0
        self.grab = 0.0                       # 0..1, knob grows while held
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)

    def ends(self):
        return 16.0, self.width() - 16.0

    def x_of(self, pos):
        x0, x1 = self.ends()
        return x0 + pos * (x1 - x0) / (len(self.options) - 1)

    def pos_of(self, x):
        x0, x1 = self.ends()
        n = len(self.options) - 1
        return max(0.0, min((x - x0) / (x1 - x0) * n, float(n)))

    def animate(self):
        if not self.timer.isActive():
            self.timer.start()

    def tick(self):
        self.phase = (self.phase + 1 / 60 / 1.4) % 1.0
        if not self.dragging:
            self.pos += (self.target - self.pos) * 0.22       # ease out toward the detent
        self.grab += ((1.0 if self.dragging else 0.0) - self.grab) * 0.25
        self.update()
        settled = abs(self.target - self.pos) < 0.002 and self.grab < 0.01
        if settled and not self.dragging and self.hoverPt is None:
            self.pos, self.grab = self.target, 0.0
            self.timer.stop()

    def enterEvent(self, e):
        super().enterEvent(e)
        self.animate()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.dragging = True
        self.pos = self.pos_of(e.position().x())
        self.animate()

    def mouseMoveEvent(self, e):
        super().mouseMoveEvent(e)
        if self.dragging:
            self.pos = self.pos_of(e.position().x())

    def mouseReleaseEvent(self, e):
        if not self.dragging:
            return
        self.dragging = False
        self.target = float(round(self.pos))
        new = int(self.target)
        if new != self.sel:
            self.sel = new
            self.onPick(new)
        self.animate()

    def draw(self, p, b):
        h = b.height()
        x0, x1 = self.ends()
        cy = 18                          # track centre line (from the top)
        th = 6                           # track thickness
        kx = self.x_of(self.pos)
        live = self.hoverPt is not None or self.dragging
        hot = heat(self.pos)

        # track background + heated fill
        fill_round(p, QRectF(x0 - 3, cy - th / 2, x1 - x0 + 6, th), th / 2, TRACK)
        fill_rect = QRectF(x0 - 3, cy - th / 2, max(th, kx - x0 + 3), th)
        fill_path = QPainterPath()
        fill_path.addRoundedRect(fill_rect, th / 2, th / 2)
        g = QLinearGradient(fill_rect.left(), 0, fill_rect.right(), 0)
        g.setColorAt(0, heat(0))
        g.setColorAt(1, hot)
        p.fillPath(fill_path, g)
        if live:  # a light band sweeping along the filled part
            p.save()
            p.setClipPath(fill_path)
            band = 46
            bx = x0 - band + self.phase * (kx - x0 + 2 * band)
            sg = QLinearGradient(bx, 0, bx + band, 0)
            sg.setColorAt(0, rgba(255, 255, 255, 0))
            sg.setColorAt(0.5, rgba(255, 255, 255, 0.55))
            sg.setColorAt(1, rgba(255, 255, 255, 0))
            p.fillRect(QRectF(bx, cy - th, band, 2 * th), sg)
            p.restore()

        # detent dots + labels
        lf = font(10.5, MEDIUM, rounded=True)
        lb = font(10.5, BOLD, rounded=True)
        for i, name in enumerate(self.options):
            x = self.x_of(i)
            lit = i <= self.pos + 0.01
            oval(p, x, cy, 1.5, rgba(30, 20, 6, 0.55) if lit else rgba(255, 255, 255, 0.22))
            near = max(0.0, 1.0 - abs(self.pos - i))       # 1 at the knob, fading to 0
            color = alpha(heat(i), 0.45 + 0.55 * near) if near > 0.02 else INK_3
            f = lb if near > 0.5 else lf
            tw = text_width(name, f) + 2          # keep the end labels inside the widget
            lx = max(0.0, min(x - tw / 2, b.width() - tw))
            draw_text(p, name, QRectF(lx, h - 16, tw, 16), f, color)

        # knob: glow grows with effort (and pulses while hovered), white face, heated ring
        level = self.pos / (len(self.options) - 1)
        pulse = (math.sin(self.phase * 2 * math.pi) + 1) / 2 if live else 0.0
        r = 9 + 2 * self.grab
        blur = 5 + 9 * level + 4 * pulse
        glow = QRadialGradient(QPointF(kx, cy), r + blur)
        glow.setColorAt(r / (r + blur) * 0.85, alpha(hot, 0.55 + 0.35 * level))
        glow.setColorAt(1.0, alpha(hot, 0.0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(kx, cy), r + blur, r + blur)
        oval(p, kx, cy, r, hot)
        oval(p, kx, cy, r - 3, rgba(255, 255, 255, 0.96))
        oval(p, kx, cy, 2.5, hot)


class ToggleRow(HoverWidget):
    """Full-width row: title + hint on the left, switch on the right; click anywhere."""
    def __init__(self, title, hint, on, on_change):
        super().__init__()
        self.title, self.hint, self.on, self.onChange = title, hint, on, on_change

    def set_hint(self, hint):
        self.hint = hint
        self.update()

    def draw(self, p, b):
        w, h = b.width(), b.height()
        if self.hovered():
            fill_round(p, b, 10, TRACK)
        draw_text(p, self.title, QRectF(0, 5, w - 60, h / 2 - 5),
                  font(12.5, MEDIUM, rounded=True), INK, "left", 10)
        draw_text(p, self.hint, QRectF(0, h / 2, w - 60, h / 2 - 5), font(11), INK_3, "left", 10)
        sw, sh = 34, 20
        x, y = w - 10 - sw, (h - sh) / 2
        fill_round(p, QRectF(x, y, sw, sh), sh / 2, ACCENT if self.on else rgba(255, 255, 255, 0.16))
        kx = x + sw - sh + 2 if self.on else x + 2
        p.setBrush(QColor(255, 255, 255))
        p.drawEllipse(QRectF(kx, y + 2, sh - 4, sh - 4))

    def clicked(self, pt):
        self.on = not self.on
        self.update()
        self.onChange(self.on)


class Disclosure(HoverWidget):
    """'▸ SETTINGS' / '▸ RECENT' header with a one-line summary on the right."""
    def __init__(self, title, expanded, on_toggle):
        super().__init__()
        self.title, self.expanded, self.onToggle, self.summary = title, expanded, on_toggle, ""

    def set_summary(self, text):
        self.summary = text
        self.update()

    def draw(self, p, b):
        if self.hovered():
            fill_round(p, b, 8, TRACK)
        draw_text(p, ("▾  " if self.expanded else "▸  ") + self.title, b,
                  font(10, SEMIBOLD, kern=1.1), INK if self.hovered() else INK_2, "left", 8)
        draw_text(p, self.summary, b, font(11, rounded=True), INK_3, "right", 8)

    def clicked(self, pt):
        self.expanded = not self.expanded
        self.update()
        self.onToggle(self.expanded)


class KeyCaps(QWidget):
    """Hotkey drawn as keyboard keys, or a message while recording."""
    def __init__(self):
        super().__init__()
        self.keys, self.message, self.msgColor = [], None, INK_2

    def set_keys(self, keys):
        self.keys, self.message = keys, None
        self.update()

    def set_message(self, text, color):
        self.message, self.msgColor = text, color
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        b = QRectF(self.rect())
        f = font(12, MEDIUM, rounded=True)
        if self.message:
            draw_text(p, self.message, b, f, self.msgColor, "left", 2)
            return
        x, h = 0, b.height()
        for k in self.keys:
            w = text_width(k, f) + 18
            fill_round(p, QRectF(x, 2, w, h - 3), 6, rgba(0, 0, 0, 0.45))      # key edge
            fill_round(p, QRectF(x, 1, w, h - 4), 6, rgba(255, 255, 255, 0.12))  # key top
            draw_text(p, k, QRectF(x, 1, w, h - 4), f, INK)
            x += w + 6


class AnswerTile(QWidget):
    """The big answer letter. Dots under it = how many times the Caps Lock light blinks."""
    def __init__(self):
        super().__init__()
        self.letter, self.mode = "–", "idle"

    def update_tile(self, letter, mode):
        self.letter, self.mode = letter, mode
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        b = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(b, 18, 18)
        if self.mode == "answer":
            g = QLinearGradient(0, 0, 0, b.height())
            g.setColorAt(0, ACCENT)
            g.setColorAt(1, ACCENT_2)
            p.fillPath(path, g)
            ink = ACCENT_INK
        else:
            p.fillPath(path, rgba(255, 102, 92, 0.16) if self.mode == "error" else TRACK)
            p.setPen(QPen(HAIRLINE, 1))
            p.drawPath(path)
            ink = BAD if self.mode == "error" else (INK_2 if self.mode == "busy" else INK_3)
        one = len(self.letter) == 1
        dots = (ord(self.letter) - 64 if self.mode == "answer" and one and "A" <= self.letter <= "H"
                else 0)
        lift = 5 if dots else 0
        text, size = self.letter, 40
        W = b.width()
        if not one:  # free-text answer: shrink to fit, or show ✓ if it's too long
            while size > 18 and text_width(text, font(size, HEAVY, rounded=True)) > W - 12:
                size -= 2
            if text_width(text, font(size, HEAVY, rounded=True)) > W - 12:
                text, size = "✓", 36
        draw_text(p, text, QRectF(0, -lift, W, b.height()), font(size, HEAVY, rounded=True), ink)
        if dots:
            d, gap = 4, 4
            x = (W - (dots * d + (dots - 1) * gap)) / 2
            for i in range(dots):
                oval(p, x + i * (d + gap) + d / 2, b.height() - 10 - d / 2, d / 2, alpha(ink, 0.55))


class HistoryRow(QWidget):
    def __init__(self):
        super().__init__()
        self.entry = None

    def set_entry(self, entry):
        self.entry = entry
        self.update()

    def paintEvent(self, e):
        h = self.entry
        if not h:
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        b = QRectF(self.rect())
        bf = font(11, BOLD, mono=True)
        ans = latex_to_unicode(h["letter"])
        ans = ans if len(ans) <= 12 else ans[:11] + "…"
        bw = max(20, text_width(ans, bf) + 12)
        badge = QRectF(0, (b.height() - 20) / 2, bw, 20)
        fill_round(p, badge, 6, alpha(ACCENT, 0.16))
        draw_text(p, ans, badge, bf, ACCENT)
        draw_text(p, f"{h['in']:,} in · {h['out']:,} out", b, font(10.5, mono=True), INK_2,
                  "left", bw + 10)
        draw_text(p, f"{h['secs']:.1f}s · {t('sent_' + h['sent'])} · {h['when']}", b, font(10.5, mono=True),
                  INK_3, "right")


# ---- windows ----------------------------------------------------------------------
class Popup(QWidget):
    """Frameless, translucent, always-on-top window with the dark rounded panel look."""
    def __init__(self, radius, interactive=True):
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        if not interactive:
            flags |= Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        super().__init__(None, flags)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        if not interactive:
            self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.radius, self.interactive, self.tint = radius, interactive, PANEL_SOLID
        self.styled = False
        self.anim = None

    def ensure_styled(self):
        """AppKit / Win32 touches need the native window, so do them on first show."""
        if not self.styled:
            self.styled = True
            if plat.style_popup(self, self.radius, True, self.interactive):
                self.tint = PANEL_TINT
                self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(HAIRLINE, 1))
        p.setBrush(self.tint)
        p.drawRoundedRect(r, self.radius, self.radius)

    def run_anim(self, ms, opacity, pos_from=None, pos_to=None, done=None):
        if self.anim is not None:
            self.anim.stop()
        grp = QParallelAnimationGroup(self)
        a = QPropertyAnimation(self, b"windowOpacity")
        a.setDuration(ms)
        a.setEndValue(opacity)
        grp.addAnimation(a)
        if pos_to is not None:
            m = QPropertyAnimation(self, b"pos")
            m.setDuration(ms)
            m.setStartValue(pos_from)
            m.setEndValue(pos_to)
            m.setEasingCurve(QEasingCurve.OutCubic)
            grp.addAnimation(m)
        if done:
            grp.finished.connect(done)
        self.anim = grp
        grp.start()


class Panel(Popup):
    def __init__(self, ctl):
        super().__init__(RADIUS)
        self.ctl = ctl
        self.setFocusPolicy(Qt.StrongFocus)

    def keyPressEvent(self, e):
        if self.ctl.recording:
            return
        if e.key() == Qt.Key_Escape:
            self.ctl.hidePanel()
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.ctl.captureNow()
        else:
            super().keyPressEvent(e)

    def changeEvent(self, e):
        # click anywhere else (another app, the desktop) -> close, like a menu
        if (e.type() == QEvent.ActivationChange and not self.isActiveWindow()
                and self.isVisible() and self.windowOpacity() > 0.5):
            self.ctl.autoHide()
        super().changeEvent(e)


class RegionOverlay(QWidget):
    """Full-screen dimmed overlay: drag a box, release to pick it, Esc to cancel.
    Calls on_done with a QRect in global Qt coordinates, or None."""
    def __init__(self, screen, on_done):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CrossCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.start = self.cur = None
        self.onDone = on_done
        self.finished = False

    def selRect(self):
        if self.start is None or self.cur is None:
            return None
        return QRectF(self.start, self.cur).normalized()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        full = QPainterPath()
        full.addRect(QRectF(self.rect()))
        r = self.selRect()
        if r:
            hole = QPainterPath()
            hole.addRect(r)
            full = full.subtracted(hole)
        p.fillPath(full, QColor(0, 0, 0, 89))
        if r:
            p.setPen(QPen(QApplication.palette().color(QPalette.Highlight), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(r)
        draw_text(p, t("overlay_hint"),
                  QRectF(0, 70, self.width(), 24), font(15, SEMIBOLD), QColor(255, 255, 255))

    def mousePressEvent(self, e):
        self.start = self.cur = e.position()
        self.update()

    def mouseMoveEvent(self, e):
        if self.start is not None:
            self.cur = e.position()
            self.update()

    def mouseReleaseEvent(self, e):
        r = self.selRect()
        if r and r.width() > 20 and r.height() > 20:
            g = r.toRect().translated(self.geometry().topLeft())
            self.finish(g)
        else:
            self.start = self.cur = None
            self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.finish(None)

    def finish(self, rect):
        if not self.finished:
            self.finished = True
            self.close()
            self.onDone(rect)


# ---- app controller -------------------------------------------------------------
class Bridge(QObject):
    """Runs callables on the Qt main thread (from pynput / worker threads)."""
    call = Signal(object)

    def __init__(self):
        super().__init__()
        self.call.connect(lambda fn: fn(), Qt.QueuedConnection)


class Controller(QObject):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        self.workdir = tempfile.mkdtemp(prefix="taskbar-assistant-")
        self.busy = threading.Lock()
        self.pressed = set()
        self.recording = False
        self.recorded = {}
        self.history = []          # newest first: dicts with letter/in/out/secs/sent/when
        self.total_in = self.total_out = 0
        self.panelGen = 0          # bumps on every show/hide so a stale fade-out can't hide it
        self.lastAutoHide = 0.0
        self.anchorBelow = True    # panel hangs below the icon (macOS) or sits above it (Windows)
        self.overlay = None
        self.preview = None        # (answer, reason) shown when hovering the icon
        self.accountState = {}     # provider -> signed in True / False, None = not installed
        self.accountGen = 0        # bumps on every sign-in check so a stale answer is dropped
        self.bridge = Bridge()
        if not self.settings.get("lang"):
            self.settings["lang"] = i18n.detect()
        i18n.set_lang(self.settings["lang"])

        self.status = plat.StatusItem(IDLE_ICON)
        self.status.set_style(self.settings.get("tray_style", "letter"))
        self.status.clicked.connect(self.togglePanel)
        self.status.hoverEnter.connect(self.showPreview)
        self.status.hoverExit.connect(self.hidePreview)
        self.update = None         # {"tag", "zip"} when a newer release exists
        self.updMsg = None
        self.updBusy = False
        self.menu = None

        self.buildPanel()
        self.buildMenu()
        self.buildPreview()

        keyboard.Listener(on_press=self.onPress, on_release=self.onRelease).start()
        self.cornerSince = None    # when the mouse entered an active corner
        self.cornerArmed = True    # False after firing, until the mouse moves away
        self.cornerTimer = QTimer(self)
        self.cornerTimer.timeout.connect(self.pollCorner)
        self.cornerTimer.start(int(CORNER_POLL * 1000))
        self.renderHistory()
        self.showIdle()
        QTimer.singleShot(4000, self.checkUpdates)       # a newer release on GitHub?
        self.updTimer = QTimer(self)
        self.updTimer.timeout.connect(self.checkUpdates)
        self.updTimer.start(6 * 3600 * 1000)

        # Windows: just installed / updated by running a downloaded .exe (see ta/install.py)
        flag = next((a for a in sys.argv if a.startswith("--installed=")), None)
        if flag is not None:
            old = flag.split("=", 1)[1]
            QTimer.singleShot(1500, lambda: self.status.notify(
                "Taskbar Assistant",
                t("updated", old=old, new=__version__) if old and old != __version__
                else t("installed", new=__version__)))

    def ui(self, fn, *args):
        self.bridge.call.emit(functools.partial(fn, *args))

    # -- panel -----------------------------------------------------------------------
    def buildPanel(self):
        pad = 16
        inner = PANEL_W - 2 * pad
        self.panel = Panel(self)

        # header: name + version + status
        title = label("Taskbar Assistant", 13.5, BOLD, INK, rounded=True)
        version = label(f"v{__version__}", 10, color=INK_3, mono=True)
        self.statusDot = label("●", 8, color=GOOD)
        self.statusLabel = label(t("ready"), 11, MEDIUM, INK_2, rounded=True)
        header = sized(hstack([title, version, None, self.statusDot, self.statusLabel], 5), inner)

        # tabs: Answer · History · Settings (fixed height, so the panel never piles up)
        self.tabChips = sized(Chips(t("tabs"), 0, self.tabPicked), inner, 30)
        self.pages = QStackedWidget()

        # -- Answer page
        self.tile = sized(AnswerTile(), 76, 76)
        tw = inner - 76 - 14
        self.whyLabel = MathLabel(tw, 12.5, color=INK)
        self.metaLabel = label("", 10, color=INK_3, mono=True)
        self.answerLabel = MathLabel(tw, 16, SEMIBOLD, ACCENT, rounded=True)
        self.answerLabel.setVisible(False)
        card = hstack([self.tile, vstack([self.answerLabel, self.whyLabel, self.metaLabel], 6)],
                      14, Qt.AlignTop)
        self.permLabel = label("", 11, MEDIUM, WARN, wrap=True, width=inner - 120)
        self.permRow = hstack([self.permLabel, sized(Pill(t("open_settings"),
                                                          plat.open_permission_settings), 112, 30)], 8)
        self.updLabel = label("", 11, MEDIUM, ACCENT, wrap=True, width=inner - 100)
        self.updRow = hstack([self.updLabel, None, sized(Pill(t("update_now"), self.doUpdate,
                                                              primary=True), 92, 30)], 8)
        self.updRow.setVisible(False)
        self.recentRows = [sized(HistoryRow(), inner, 22) for _ in range(3)]
        recentHead = sized(hstack([caps(t("recent")), None,
                                   sized(Pill(t("all_recent"), lambda: self.tabPicked(1)), 64, 22)]),
                           inner)
        self.recentBox = vstack([Hairline(inner), recentHead, *self.recentRows], 6)
        self.pages.addWidget(vstack([card, self.permRow, self.updRow, self.recentBox, None], 14))

        # -- History page
        self.histSummary = label("", 10.5, color=INK_3, mono=True)
        self.histEmpty = label(t("no_sends"), 12, color=INK_2, wrap=True, width=inner)
        self.histRows = [sized(HistoryRow(), inner, 22) for _ in range(HISTORY_ROWS)]
        self.pages.addWidget(vstack([self.histSummary, self.histEmpty, *self.histRows, None], 6))

        # -- Settings page: AI · Capture · App
        s = self.settings
        ev, sv = list(EFFORTS.values()), list(SEND_MODES.values())
        qv = list(QUESTION_MODES.values())
        prov = self.provider()
        self.providerChips = sized(Chips(list(PROVIDERS.values()), list(PROVIDERS).index(prov),
                                         self.providerPicked), inner, 30)
        self.accountLabel = label("", 11, MEDIUM, INK_2, wrap=True, width=inner - 100)
        self.accountBtn = sized(Pill(t("sign_in"), self.accountClicked), 92, 30)
        self.questionChips = sized(Chips(
            t("q_chips"), qv.index(s["question"]) if s["question"] in qv else 0,
            self.questionPicked), inner, 30)
        self.modelChips = sized(Chips(*self.modelChoices(prov), self.modelPicked), inner, 30)
        self.effortSlider = sized(EffortSlider(
            t("effort_chips"), ev.index(s["effort"]) if s["effort"] in ev else 0, self.effortPicked),
            inner, 44)
        self.captureCaps = caps(t("capture"))
        self.captureChips = sized(Chips(t("capture_chips"), 0, self.capturePicked), inner - 92, 30)
        setArea = sized(Pill(t("set_area"), self.setArea), 84, 30)
        self.sendChips = sized(Chips(
            t("send_chips"), sv.index(s["send_mode"]) if s["send_mode"] in sv else 0, self.sendPicked),
            inner, 30)
        self.explainRow = sized(ToggleRow(t("explain"), "", s["explain"], self.explainToggled),
                                inner, 44)
        self.capsRow = sized(ToggleRow(
            t("caps_blink"), t("caps_hint"), s["caps_blink"],
            self.capsToggled), inner, 44)
        tv = list(TRIGGER_MODES.values())
        self.triggerChips = sized(Chips(
            t("trigger_chips"), tv.index(s["trigger"]) if s["trigger"] in tv else 0,
            self.triggerPicked), inner, 30)
        self.keycaps = sized(KeyCaps(), inner - 92, 28)
        self.recordBtn = sized(Pill(t("record"), self.recordHotkey), 84, 30)
        self.iconChips = sized(Chips(t("icon_chips"), icons.STYLES.index(s.get("tray_style", "letter"))
                                     if s.get("tray_style") in icons.STYLES else 0,
                                     self.iconPicked), inner, 30)
        langs = list(i18n.LANGUAGES)
        self.langChips = sized(Chips(list(i18n.LANGUAGES.values()), langs.index(i18n.lang()),
                                     self.languagePicked), inner, 30)
        self.aboutStatus = label(t("version_line", v=__version__), 11, color=INK_2, wrap=True,
                                 width=inner)
        self.updateBtn = sized(Pill(t("check_updates"), self.doUpdate), inner, 30)
        credits = hstack([label(t("made_by"), 11, MEDIUM, INK_2), None,
                          sized(Pill("GitHub ↗", lambda: updater.open_url(updater.PROFILE_URL)),
                                92, 28)], 8)

        def field(cap, view):
            return vstack([caps(cap) if isinstance(cap, str) else cap, view], 7)
        self.subPages = QStackedWidget()
        self.subPages.addWidget(vstack([
            field(t("ai"), self.providerChips),
            field(t("account"), hstack([self.accountLabel, None, self.accountBtn], 8)),
            field(t("model"), self.modelChips),
            field(t("questions"), self.questionChips),
            field(t("effort"), self.effortSlider),
            vstack([self.explainRow, self.capsRow], 2), None,
        ], 14))
        self.subPages.addWidget(vstack([
            field(self.captureCaps, hstack([self.captureChips, setArea], 8)),
            field(t("send_as"), self.sendChips),
            field(t("activate_with"), self.triggerChips),
            field(t("hotkey"), hstack([self.keycaps, self.recordBtn], 8)), None,
        ], 14))
        self.subPages.addWidget(vstack([
            field(t("language"), self.langChips),
            field(t("icon"), self.iconChips),
            field(t("about"), vstack([self.aboutStatus, self.updateBtn, credits], 8)), None,
        ], 14))
        sub = s.get("settings_tab", 0)
        self.subChips = sized(Chips(t("sub_tabs"), sub, self.subTabPicked), inner, 28)
        self.subPages.setCurrentIndex(sub)
        self.pages.addWidget(vstack([self.subChips, self.subPages, None], 14))

        # footer: always reachable
        self.captureBtn = sized(Pill(t("capture_now"), self.captureNow, primary=True), inner - 78, 36)
        quit_ = sized(Pill(t("quit"), self.quitApp), 70, 36)
        actions = hstack([self.captureBtn, quit_], 8)
        self.updateExplainHint()
        self.syncCapture()
        self.syncHotkey()

        self.content = QWidget()
        root = QVBoxLayout(self.content)
        root.setContentsMargins(pad, pad - SCROLL_INSET, pad, pad - SCROLL_INSET)
        root.setSpacing(14)
        root.setSizeConstraint(QLayout.SetFixedSize)
        for w in (header, self.tabChips, self.pages, Hairline(inner), actions):
            root.addWidget(w, 0, Qt.AlignLeft | Qt.AlignTop)
        self.renderUpdate()

        # Taller than the screen (small display, taskbar at the bottom)? Then it scrolls.
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.content)
        self.scroll.setWidgetResizable(False)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setFocusPolicy(Qt.NoFocus)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.content.setAutoFillBackground(False)
        self.scroll.setStyleSheet(SCROLL_CSS)
        outer = QVBoxLayout(self.panel)
        outer.setContentsMargins(0, SCROLL_INSET, 0, SCROLL_INSET)  # keeps scrolled content
        outer.addWidget(self.scroll)                                 # off the rounded corners

    def buildPreview(self):
        """Small read-only bubble with the answer + reasoning, shown while hovering the icon."""
        inner = PREVIEW_W - 24
        self.previewWin = Popup(12, interactive=False)
        self.prevAnswer = MathLabel(inner, 15, SEMIBOLD, ACCENT, rounded=True)
        self.prevWhy = MathLabel(inner, 12, color=INK)
        lay = QVBoxLayout(self.previewWin)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(6)
        lay.setSizeConstraint(QLayout.SetFixedSize)
        lay.addWidget(self.prevAnswer)
        lay.addWidget(self.prevWhy)

    def anchorPos(self, size) -> QPoint:
        """Top-left for a window of this size next to the menu bar / tray icon, on screen."""
        a, avail, self.anchorBelow = self.anchorInfo()
        x = a.center().x() - size.width() / 2
        x = max(avail.left() + 8, min(x, avail.right() - size.width() - 8))
        y = a.bottom() + 6 if self.anchorBelow else a.top() - 6 - size.height()
        y = max(avail.top() + 4, min(y, avail.bottom() - size.height() - 4))
        return QPoint(int(x), int(y))

    def showPreview(self):
        if not self.preview or self.panel.isVisible():
            return
        answer, why = self.preview
        self.prevAnswer.set_text(answer, display=True)
        self.prevWhy.set_text(why)
        self.prevWhy.setVisible(bool(why))
        self.previewWin.layout().activate()
        self.previewWin.adjustSize()
        self.previewWin.move(self.anchorPos(self.previewWin.size()))
        self.previewWin.setWindowOpacity(0.0)
        self.previewWin.show()
        self.previewWin.ensure_styled()
        plat.refresh_shadow(self.previewWin)
        self.previewWin.run_anim(120, 1.0)

    def hidePreview(self):
        self.previewWin.hide()

    def anchorInfo(self):
        """(icon rect, available screen area, panel hangs below the icon?)"""
        a = self.status.anchor()
        scr = (QGuiApplication.screenAt(a.center()) if a.isValid() and not a.isEmpty()
               else None) or QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        avail = scr.availableGeometry()
        if not a.isValid() or a.isEmpty():  # tray icon hidden in the overflow: bottom right
            a = QRect(avail.right() - 40, avail.bottom(), 1, 1)
        return a, avail, a.center().y() < avail.center().y()

    def fitPanel(self):
        """Sizes the panel to its content, but never taller than the space between the
        menu bar / taskbar and the far screen edge; the rest scrolls."""
        lay = self.content.layout()
        lay.activate()
        self.content.adjustSize()
        a, avail, below = self.anchorInfo()
        room = (avail.bottom() - a.bottom() - 6 - 8) if below else (a.top() - 6 - avail.top() - 8)
        room = min(room, avail.height() - 16)
        want = self.content.sizeHint().height() + 2 * SCROLL_INSET
        scrolls = want > room
        m = lay.contentsMargins()
        right = 16 - SCROLLBAR_W if scrolls else 16  # the scrollbar sits in the right padding
        if m.right() != right:
            lay.setContentsMargins(m.left(), m.top(), right, m.bottom())
            lay.activate()
            self.content.adjustSize()
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn if scrolls
                                               else Qt.ScrollBarAlwaysOff)
        self.panel.setFixedSize(PANEL_W, min(want, room))

    def resizePanel(self):
        old = self.panel.geometry()
        self.fitPanel()
        if not self.panel.isVisible():
            return
        if not self.anchorBelow:  # sits above the taskbar: keep the bottom edge put
            self.panel.move(old.x(), old.bottom() + 1 - self.panel.height())
        plat.refresh_shadow(self.panel)

    def showPanel(self):
        self.hidePreview()
        self.refreshPermissions()
        self.refreshAccount()
        self.panelGen += 1
        self.fitPanel()
        self.scroll.verticalScrollBar().setValue(0)
        target = self.anchorPos(self.panel.size())
        start = target + QPoint(0, -6 if self.anchorBelow else 6)
        self.panel.move(start)
        self.panel.setWindowOpacity(0.0)
        self.panel.show()
        self.panel.ensure_styled()
        plat.activate_app()
        self.panel.raise_()
        self.panel.activateWindow()
        self.panel.setFocus()
        plat.refresh_shadow(self.panel)
        self.panel.run_anim(160, 1.0, start, target)

    def hidePanel(self, refocus=True):
        if not self.panel.isVisible():
            return
        self.panelGen += 1
        gen = self.panelGen

        def done():
            if gen == self.panelGen:
                self.panel.hide()
                if refocus:
                    plat.give_back_focus()
        self.panel.run_anim(100, 0.0, done=done)

    def autoHide(self):
        if self.overlay is not None:
            return
        self.lastAutoHide = time.time()
        self.hidePanel()

    def togglePanel(self):
        if self.panel.isVisible() and self.panel.windowOpacity() > 0.5:
            self.hidePanel()
        elif time.time() - self.lastAutoHide > 0.3:  # Windows: the tray click itself closed it
            self.showPanel()

    def tabPicked(self, i):
        self.tabChips.set_sel(i)
        self.pages.setCurrentIndex(i)

    def showTab(self, i):
        if self.pages.currentIndex() != i:
            self.tabPicked(i)

    def subTabPicked(self, i):
        self.subChips.set_sel(i)
        self.subPages.setCurrentIndex(i)
        self.save(settings_tab=i)

    def iconPicked(self, i):
        self.iconChips.set_sel(i)
        self.save(tray_style=icons.STYLES[i])
        self.status.set_style(icons.STYLES[i])

    def languagePicked(self, i):
        code = list(i18n.LANGUAGES)[i]
        self.save(lang=code)
        i18n.set_lang(code)
        QTimer.singleShot(0, self.rebuildPanel)  # not from inside the chip's own click

    def rebuildPanel(self):
        """Builds the panel again in the new language and shows it where it was."""
        was_visible = self.panel.isVisible()
        tab = self.pages.currentIndex()
        old = self.panel
        old.hide()
        self.buildPanel()
        old.deleteLater()
        self.renderHistory()
        fn, args = self.lastView
        fn(*args)
        self.buildMenu()
        self.tabPicked(tab)
        if was_visible:
            self.showPanel()

    # -- right-click menu + updates -------------------------------------------------
    def buildMenu(self):
        m = QMenu()
        m.addAction(t("open_panel"), self.showPanel)
        m.addAction(t("capture_now"), self.captureNow)
        m.addSeparator()
        m.addAction(f"Taskbar Assistant v{__version__}").setEnabled(False)
        self.menuUpdate = m.addAction(t("check_updates"), self.doUpdate)
        m.addAction(t("releases_page"), lambda: updater.open_url(updater.RELEASES_URL))
        m.addSeparator()
        m.addAction(t("made_by")).setEnabled(False)
        m.addAction(t("github_profile") + "  ↗", lambda: updater.open_url(updater.PROFILE_URL))
        m.addSeparator()
        m.addAction(t("quit"), self.quitApp)
        self.menu = m
        self.status.set_menu(m)
        self.renderUpdate()

    def checkUpdates(self, manual=False):
        if self.updBusy:
            return
        self.updBusy = True
        if manual:
            self.updMsg = t("checking")
            self.renderUpdate()

        def work():
            try:
                res, err = updater.latest(), None
            except Exception as e:  # noqa: BLE001 - offline etc.
                res, err = None, f"{type(e).__name__}: {e}"
            self.ui(self.gotUpdate, res, err, manual)
        threading.Thread(target=work, daemon=True).start()

    def gotUpdate(self, res, err, manual):
        self.updBusy = False
        if err:
            print("update check failed:", err, flush=True)
            self.updMsg = t("check_failed", e=err[:80]) if manual else None
        else:
            self.update = res
            self.updMsg = None if res else (t("up_to_date") if manual else None)
            if res and self.settings.get("notified_update") != res["tag"]:
                self.save(notified_update=res["tag"])
                self.status.notify("Taskbar Assistant", t("update_notify", v=res["tag"]))
        self.renderUpdate()

    def renderUpdate(self):
        if not hasattr(self, "updateBtn"):
            return
        tag = self.update["tag"] if self.update else None
        line = t("version_line", v=__version__)
        if tag:
            line += "  ·  " + t("update_available", v=tag)
        if self.updMsg:
            line += "\n" + self.updMsg
        self.aboutStatus.setText(line)
        btn = t("update_to", v=tag) if tag else t("check_updates")
        self.updateBtn.title = btn
        self.updateBtn.update()
        self.updLabel.setText(t("update_available", v=tag) if tag else "")
        self.updRow.setVisible(bool(tag))
        if getattr(self, "menu", None) is not None:
            self.menuUpdate.setText(btn)
        if self.panel.isVisible():
            self.resizePanel()

    def doUpdate(self):
        if not self.update:
            self.checkUpdates(manual=True)
            return
        if not (updater.can_self_update() and self.update.get("zip")):
            updater.open_url(updater.RELEASES_URL)  # from source: get it by hand
            return
        tag = self.update["tag"]
        self.updMsg = t("downloading", v=tag)
        self.renderUpdate()
        self.setStatus(t("downloading", v=tag), ACCENT)

        def work():
            # Ask GitHub again: the saved result can be hours old, and installing that would
            # walk through every release in between one at a time. Offline: use what we have.
            try:
                fresh = updater.latest()
            except Exception:  # noqa: BLE001
                fresh = None
            upd = fresh if fresh and fresh.get("zip") else self.update
            if upd["tag"] != tag:
                self.ui(self.showDownloading, upd)
            try:
                updater.download_and_run(upd["zip"])  # the new version takes over once we quit
                self.ui(self.quitApp)
            except Exception as e:  # noqa: BLE001
                self.ui(self.updateFailed, f"{type(e).__name__}: {e}")
        threading.Thread(target=work, daemon=True).start()

    def showDownloading(self, upd):
        self.update = upd
        self.updMsg = t("downloading", v=upd["tag"])
        self.renderUpdate()
        self.setStatus(t("downloading", v=upd["tag"]), ACCENT)

    def updateFailed(self, err):
        self.updMsg = t("update_failed", e=err[:80])
        self.setStatus(t("error"), BAD)
        self.renderUpdate()

    def refreshPermissions(self):
        missing = plat.missing_permissions()
        self.permRow.setVisible(bool(missing))
        names = {"accessibility": t("perm_accessibility"), "screen": t("perm_screen")}
        self.permLabel.setText(t("needs", what=" + ".join(names.get(m, m) for m in missing))
                               if missing else "")

    def renderHistory(self):
        n = len(self.history)
        self.recentBox.setVisible(n > 0)
        for i, row in enumerate(self.recentRows):
            row.setVisible(i < n)
            if i < n:
                row.set_entry(self.history[i])
        self.histEmpty.setVisible(n == 0)
        self.histSummary.setVisible(n > 0)
        for i, row in enumerate(self.histRows):
            if i < n:
                row.set_entry(self.history[i])
                row.setVisible(True)
            else:
                row.setVisible(False)
        self.histSummary.setText(
            t("sends" if n == 1 else "sends_n", n=n, tok=f"{self.total_in + self.total_out:,}"))

    # -- state display ------------------------------------------------------------
    def setStatus(self, text, color):
        self.statusLabel.setText(text)
        set_color(self.statusDot, color)

    def showIdle(self):
        self.status.set_text(IDLE_ICON)
        self.lastView = (self.showIdle, ())
        self.status.set_tooltip(t("tray_idle", hint=self.triggerHint()))
        self.setStatus(t("ready"), GOOD)
        self.tile.update_tile("–", "idle")
        self.answerLabel.setVisible(False)
        self.whyLabel.set_text(t("idle_hint", trigger=self.triggerHint()))
        self.metaLabel.setText("")
        self.resizePanel()

    def showBusy(self, status):
        self.status.set_text("…")
        self.status.set_tooltip(f"Taskbar Assistant\n{status}")
        self.setStatus(status, ACCENT)
        self.tile.update_tile("…", "busy")
        self.showTab(0)

    def showAnswer(self, letter, why, meta, entry=None, kind="choice", options=None):
        if entry:
            self.history.insert(0, entry)
            del self.history[HISTORY_ROWS:]
            self.total_in += entry["in"]
            self.total_out += entry["out"]
            self.renderHistory()
        bar = latex_to_unicode(letter)  # the menu bar is one line of plain text
        self.status.set_text(bar if len(bar) <= MENU_BAR_MAX
                             else bar[:MENU_BAR_MAX - 1].rstrip() + "…", options)
        self.status.set_tooltip(f"{bar}\n{latex_to_unicode(why)}")
        self.lastView = (self.showAnswer, (letter, why, meta, None, kind, options))
        self.setStatus(t("done"), GOOD)
        self.showTab(0)
        self.tile.update_tile("i" if kind == "define" else letter, "answer")
        self.answerLabel.set_text(letter, display=True)
        self.answerLabel.setVisible(len(letter) != 1)
        self.whyLabel.set_text(why)
        self.metaLabel.setText(meta)
        self.preview = (letter, why)
        self.resizePanel()

    def showError(self, msg):
        self.status.set_text("!")
        self.lastView = (self.showError, (msg,))
        self.status.set_tooltip(f"{t('error')}\n{msg}")
        self.setStatus(t("error"), BAD)
        self.tile.update_tile("!", "error")
        self.showTab(0)
        self.answerLabel.setVisible(False)
        self.whyLabel.set_text(msg)
        self.metaLabel.setText("")
        self.preview = (t("error"), msg)
        self.resizePanel()

    # -- settings actions -----------------------------------------------------------
    def save(self, **kw):
        self.settings.update(kw)
        save_settings(self.settings)

    def triggerHint(self):
        return {"left": t("corner_left"), "right": t("corner_right"),
                "both": t("corner_both")}.get(
            self.settings["trigger"], t("hold", keys=self.settings["hotkey_label"]))

    def triggerPicked(self, i):
        self.save(trigger=list(TRIGGER_MODES.values())[i])
        self.cornerSince, self.cornerArmed = None, True
        if self.tile.mode == "idle":
            self.showIdle()

    def questionPicked(self, i):
        self.save(question=list(QUESTION_MODES.values())[i])

    def provider(self):
        p = self.settings.get("provider")
        return p if p in PROVIDERS else "claude"

    def modelChoices(self, prov):
        """(chip labels, selected index) for the provider's model picker."""
        values = list(MODELS[prov].values())
        cur = self.settings.get(MODEL_KEYS[prov])
        return ([t("default_model")] + list(MODELS[prov])[1:],
                values.index(cur) if cur in values else 0)

    def providerPicked(self, i):
        prov = list(PROVIDERS)[i]
        self.save(provider=prov)
        self.modelChips.set_options(*self.modelChoices(prov))
        self.refreshAccount()

    def modelPicked(self, i):
        prov = self.provider()
        self.save(**{MODEL_KEYS[prov]: list(MODELS[prov].values())[i]})

    def refreshAccount(self, polls=0):
        """Checks the chosen CLI's sign-in in the background. polls > 0: keep checking
        every 3 s until signed in (while the user finishes the browser sign-in)."""
        prov = self.provider()
        self.accountGen += 1
        gen = self.accountGen
        cached = self.accountState.get(prov, "?")
        if cached == "?":
            self.accountLabel.setText(t("checking_account"))
            set_color(self.accountLabel, INK_2)
        else:
            self.showAccount(prov, cached, gen, 0)

        def work():
            self.ui(self.showAccount, prov, core.signed_in(prov), gen, polls)
        threading.Thread(target=work, daemon=True).start()

    def showAccount(self, prov, state, gen, polls):
        self.accountState[prov] = state
        if gen != self.accountGen or prov != self.provider():
            return
        if state is None:
            text, color = t("not_installed", ai=PROVIDERS[prov]), WARN
        else:
            text, color = (t("signed_in"), GOOD) if state else (t("signed_out"), WARN)
        self.accountLabel.setText(text)
        set_color(self.accountLabel, color)
        self.accountBtn.title = t("install") if state is None else t("sign_in")
        self.accountBtn.update()
        if polls and state is False:
            QTimer.singleShot(3000, lambda: gen == self.accountGen
                              and self.refreshAccount(polls - 1))

    def accountClicked(self):
        prov = self.provider()
        if self.accountState.get(prov) is None:
            updater.open_url(INSTALL_URLS[prov])
            self.refreshAccount()
            return
        core.sign_in(prov)
        self.refreshAccount(polls=60)  # up to 3 minutes

    def effortPicked(self, i):
        self.save(effort=list(EFFORTS.values())[i])

    def sendPicked(self, i):
        self.save(send_mode=list(SEND_MODES.values())[i])

    def syncCapture(self):
        cm = list(CAPTURE_MODES.values())
        mode = self.settings["capture"]
        if mode == "region" and not self.settings["region"]:
            mode = "window"
        self.captureChips.set_sel(cm.index(mode) if mode in cm else 0)
        reg = self.settings["region"]
        self.captureCaps.setText(t("saved_area", w=int(reg[2]), h=int(reg[3]))
                                 if reg else t("capture"))

    def capturePicked(self, i):
        mode = list(CAPTURE_MODES.values())[i]
        if mode == "region" and not self.settings["region"]:
            self.setArea()  # nothing saved yet -> draw one now
            return
        self.save(capture=mode)

    def openOverlay(self, on_done):
        """Shows the box-drawing overlay on the screen under the mouse."""
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()

        def done(rect):
            self.overlay = None
            on_done(rect)
        self.overlay = RegionOverlay(screen, done)
        self.overlay.show()
        plat.style_overlay(self.overlay)
        plat.activate_app()
        self.overlay.raise_()
        self.overlay.activateWindow()
        self.overlay.setFocus()

    def setArea(self):
        self.hidePanel(refocus=False)
        self.openOverlay(self.areaPicked)

    def areaPicked(self, rect):
        if rect is not None:  # saved in Qt global coordinates (screen points, top-left origin)
            self.save(capture="region", region=[rect.x(), rect.y(), rect.width(), rect.height()])
        plat.give_back_focus()
        self.syncCapture()

    def updateExplainHint(self):
        self.explainRow.set_hint(t("explain_on") if self.settings["explain"]
                                 else t("explain_off"))

    def explainToggled(self, on):
        self.save(explain=on)
        self.updateExplainHint()

    def capsToggled(self, on):
        self.save(caps_blink=on)

    def syncHotkey(self):
        parts = self.settings["hotkey_label"].split(" + ")
        self.keycaps.set_keys(parts)
        self.captureBtn.set_hint(plat.hotkey_hint(parts))

    def recordHotkey(self):
        self.recording, self.recorded = True, {}
        self.pressed.clear()
        self.keycaps.set_message(t("press_keys"), ACCENT)
        self.recordBtn.set_active(False)

    def finishRecording(self, ids=None, text=None, error=None):
        self.recording = False
        self.recordBtn.set_active(True)
        if ids:
            self.save(hotkey=ids, hotkey_label=text)
        if error:
            self.keycaps.set_message(error, WARN)
            QTimer.singleShot(1500, self.finishRecording)
        else:
            self.syncHotkey()
        if self.tile.mode == "idle":
            self.showIdle()

    def captureNow(self):
        self.hidePanel()
        self.trigger(delay=0.35)  # let the panel fade so the real window is in front

    def quitApp(self):
        self.status.remove()
        QApplication.quit()

    # -- hotkey (pynput thread) -------------------------------------------------
    def onPress(self, key):
        kid = key_id(key)
        if self.recording:
            if key == keyboard.Key.esc:
                self.ui(self.finishRecording)
            else:
                self.recorded[kid] = key_label(key)
            return
        self.pressed.add(kid)
        if self.settings["trigger"] == "hotkey" and set(self.settings["hotkey"]) <= self.pressed:
            self.pressed.clear()
            self.ui(self.hotkeyFired)

    def onRelease(self, key):
        self.pressed.discard(key_id(key))
        if self.recording and self.recorded:
            rec, self.recorded = self.recorded, {}
            if len(rec) >= 2:
                ids = sorted(rec, key=lambda k: (MOD_ORDER.index(k) if k in MOD_ORDER else 9, k))
                self.ui(self.finishRecording, ids, " + ".join(rec[k] for k in ids))
            else:
                self.ui(self.finishRecording, None, None, t("need_2_keys"))

    def hotkeyFired(self):
        self.hidePanel()
        self.trigger()

    # -- hot corners (main thread timer) -------------------------------------------
    def pollCorner(self):
        mode = self.settings["trigger"]
        if mode == "hotkey" or self.recording or self.overlay is not None:
            return
        p = QCursor.pos()  # global, top-left origin, same space as screen geometries
        hit, near = False, False
        for scr in QGuiApplication.screens():
            g = scr.geometry()
            x0, x1, y1 = g.x(), g.x() + g.width(), g.y() + g.height()
            corners = ([(x0, y1)] if mode in ("left", "both") else []) + \
                      ([(x1, y1)] if mode in ("right", "both") else [])
            for cx, cy in corners:
                dx, dy = abs(p.x() - cx), abs(p.y() - cy)
                if dx <= CORNER_EDGE and dy <= CORNER_EDGE:
                    hit = True
                if dx < CORNER_REARM and dy < CORNER_REARM:
                    near = True
        if not near:
            self.cornerArmed = True
        if not hit or not self.cornerArmed:
            self.cornerSince = None
            return
        now = time.time()
        if self.cornerSince is None:
            self.cornerSince = now
        elif now - self.cornerSince >= CORNER_DWELL:
            self.cornerSince, self.cornerArmed = None, False
            self.hidePanel()
            self.trigger()

    # -- pipeline -----------------------------------------------------------------
    def trigger(self, delay=0.0):
        """Main thread only: starts a capture in the background."""
        if self.recording or self.overlay is not None or not self.busy.acquire(blocking=False):
            return
        s = dict(self.settings)
        reg = s["region"]
        s["region_native"] = plat.to_capture_rect(QRect(*map(int, reg))) if reg else None
        threading.Thread(target=self.run, args=(s, delay), daemon=True).start()

    def selectArea(self):
        """Worker thread: shows the overlay on the main thread and waits for the box."""
        done, out = threading.Event(), {}

        def picked(rect):
            out["rect"] = plat.to_capture_rect(rect) if rect is not None else None
            done.set()
        self.ui(self.openOverlay, picked)
        done.wait()
        time.sleep(0.2)  # let the overlay disappear before the screenshot
        return out.get("rect")

    def run(self, s, delay):
        ui = self.ui
        try:
            time.sleep(delay)
            ui(self.showBusy, t("select_question") if s["capture"] == "select" else t("capturing"))
            t0 = time.time()
            shot = os.path.join(self.workdir, f"shot_{int(time.time() * 1000)}.png")
            if not plat.capture(shot, s["capture"], s["region_native"], self.selectArea):
                raise CaptureCancelled()
            ui(self.showBusy, t("reading"))
            content, sent = build_content(shot, s["send_mode"], s["question"])
            os.remove(shot)
            prov = s["provider"] if s.get("provider") in PROVIDERS else "claude"
            ai, model_id = PROVIDERS[prov], s.get(MODEL_KEYS[prov])
            ui(self.showBusy, t("asking", ai=ai, sent=t("sent_" + sent)))
            letter, why, tok_in, tok_out, kind, opts = ask(prov, content, model_id, s["effort"],
                                                           s["explain"], s["question"],
                                                           i18n.lang())
            why = why or t("no_reason")
            secs = time.time() - t0
            names, sel = self.modelChoices(prov)
            model = f"{ai} {names[sel] if model_id in MODELS[prov].values() else model_id}"
            tags = {"any": t("tag_any"), "define": t("tag_define")}
            meta = (f"{secs:.1f}s · {tok_in:,} in / {tok_out:,} out tok\n"
                    f"{t('sent_' + sent)} · {model} · {s['effort']}"
                    + ("" if s["explain"] else f" · {t('answer_only')}")
                    + (f" · {t('auto_define' if kind == 'define' else 'auto_answer')}"
                       if s["question"] == "auto"
                       else f" · {tags[s['question']]}" if s["question"] in tags else ""))
            entry = {"letter": letter, "in": tok_in, "out": tok_out, "secs": secs,
                     "sent": sent, "when": time.strftime("%H:%M"), "options": opts}
            ui(self.showAnswer, letter, why, meta, entry, kind, opts)
            if s["caps_blink"]:
                CAPS.blink_letter(letter)
        except CaptureCancelled:
            ui(self.showIdle)
        except Exception as e:  # noqa: BLE001 - surface anything in the panel
            ui(self.showError, f"{type(e).__name__}: {e}"[:300])
        finally:
            self.busy.release()


def main():
    # pythonw / built app (its output would go nowhere): log to a file
    if sys.stdout is None or sys.stderr is None or getattr(sys, "frozen", False):
        os.makedirs(plat.LOG_DIR, exist_ok=True)
        log = open(os.path.join(plat.LOG_DIR, "TaskbarAssistant.log"), "a",  # noqa: SIM115
                   encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = log
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Taskbar Assistant")
    lock = QLockFile(os.path.join(tempfile.gettempdir(), "taskbar-assistant.lock"))
    if not lock.tryLock(100):
        print("already running", flush=True)
        return 0
    plat.app_setup(app)
    init_fonts()
    ctl = Controller()  # noqa: F841 - keeps everything alive
    core.warm_mathtext()
    return app.exec()

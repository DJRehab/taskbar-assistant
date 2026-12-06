"""Low-key tray / menu bar icons that encode the answer without showing a letter.

  bars  - looks like a signal meter: one bar per option, the correct ones stand tall
          (A,C -> bars 1 and 3 up). Idle: an ordinary rising meter.
  dots  - a grid with the correct ones filled: 2x2 (A B / C D), 3x2 up to F, 3x3 up to I,
          4x3 up to J.

Up to MAX_OPTIONS (A-J). The count grows with the highest correct letter (at least 4), so a
"G" shows 7 bars; it never says how many options the question really had.

Drawn in one colour (white on a dark taskbar, dark on a light one, template black on
macOS, which tints it like the other menu bar icons).
"""
import re

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen

STYLES = ["letter", "bars", "dots"]
MAX_OPTIONS = 10  # A-J
IDLE, BUSY, ERROR = "TA", "…", "!"


def answer_letters(text: str):
    """'C' -> [2]; 'A, C' / 'A,C' / 'A · C' -> [0, 2]; anything else -> None."""
    parts = [x for x in re.split(r"[\s,;·/&]+|\band\b|\bés\b", text.strip()) if x]
    if not parts or not all(re.fullmatch(r"[A-Ja-j]", x) for x in parts):
        return None
    return sorted({ord(x.upper()) - 65 for x in parts})


def _count(lit):
    return min(MAX_OPTIONS, max(4, (max(lit) + 1) if lit else 4))


def _grid(n):
    """(columns, rows) of the dots grid for n options."""
    return (2, 2) if n <= 4 else (3, 2) if n <= 6 else (3, 3) if n <= 9 else (4, 3)


def width_for(text: str, style: str, height: float) -> float:
    """Width the icon wants at this height where it can grow (the macOS menu bar)."""
    n = _count(answer_letters(text))
    if style == "bars":
        return max(height * 4 / 3, height * 0.27 * n)
    cols, rows = _grid(n)
    return max(height * 16 / 15, height * cols / rows)


def draw(p: QPainter, r: QRectF, text: str, style: str, color: QColor):
    lit = answer_letters(text)
    state = ("idle" if text == IDLE else "busy" if text == BUSY else "error" if text == ERROR
             else "letters" if lit is not None else "text")
    n = _count(lit)
    p.setRenderHint(QPainter.Antialiasing)

    def col(a):
        c = QColor(color)
        c.setAlphaF(a)
        return c

    if style == "bars":
        # gap a fixed share of a bar, so up to 10 bars still fit a square tray icon; past 5,
        # a double gap after every 5th bar (like tally marks) keeps them countable
        ratio = 0.5 if n <= 5 else 0.4
        groups = (n - 1) // 5
        w = r.width() / (n + (n - 1 + groups) * ratio)
        gap = w * ratio
        for i in range(n):
            if state == "letters":
                h, a = (1.0, 1.0) if i in lit else (0.22, 0.4)
            elif state == "text":
                h, a = 1.0, 1.0                                  # full signal: see the panel
            elif state == "error":
                h, a = 0.22, 1.0
            else:                                                 # idle / busy: a plain meter
                h, a = 0.3 + 0.7 * (i + 1) / n, 0.55 if state == "idle" else 0.85
            bh = max(r.height() * h, w * 0.9)
            path = QPainterPath()
            path.addRoundedRect(QRectF(r.left() + i * (w + gap) + (i // 5) * gap,
                                       r.bottom() - bh, w, bh),
                                w * 0.3, w * 0.3)
            p.fillPath(path, col(a))
    else:  # dots
        cols, rows = _grid(n)
        cell = min(r.width() / cols, r.height() / rows)
        rad = cell * (0.32 if rows == 2 else 0.36)
        ox = r.left() + (r.width() - cell * cols) / 2
        oy = r.top() + (r.height() - cell * rows) / 2
        for i in range(n if state == "letters" else cols * rows):
            cx, cy = ox + (i % cols + 0.5) * cell, oy + (i // cols + 0.5) * cell
            filled = (state == "letters" and i in lit) or state == "text"
            a = 0.55 if state == "idle" else 1.0
            if filled:
                p.setPen(Qt.NoPen)
                p.setBrush(col(1.0))
                p.drawEllipse(QRectF(cx - rad, cy - rad, 2 * rad, 2 * rad))
            else:
                pw = max(1.0, rad * 0.35)
                p.setPen(QPen(col(a), pw))
                p.setBrush(Qt.NoBrush)
                rr = rad - pw / 2
                p.drawEllipse(QRectF(cx - rr, cy - rr, 2 * rr, 2 * rr))
        if state == "error":  # a small bar under the grid
            p.setPen(Qt.NoPen)
            p.setBrush(col(1.0))
            p.drawRect(QRectF(ox, r.bottom() - rad * 0.5, cell * cols, rad * 0.5))


def image(text, style, w, h, color, pad=0.0) -> QImage:
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    draw(p, QRectF(pad, pad, w - 2 * pad, h - 2 * pad), text, style, color)
    p.end()
    return img

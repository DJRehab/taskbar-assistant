#!/usr/bin/env python3
"""Taskbar Assistant - menu bar (macOS) / system tray (Windows) app.

Hold the hotkey (default: Control + Option on macOS, Ctrl + Alt on Windows), or park the
mouse in a bottom screen corner (optional) -> captures the front window -> reads it
on-device (Vision OCR on macOS, Windows.Media.Ocr on Windows) -> one lean call to Claude
through your logged-in Claude Code CLI (your subscription, no API key) -> the menu bar /
tray icon turns into the answer. Click the icon for the panel with the explanation and
the settings.

Code layout:
  ta/core.py  prompts, settings, OCR heuristics, Claude call, answer parsing, maths
  ta/ui.py    the whole UI (Qt), shared by both platforms
  ta/mac.py   macOS backend     ta/win.py  Windows backend     (picked by ta/plat.py)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ta.ui import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

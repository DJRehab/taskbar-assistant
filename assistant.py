#!/usr/bin/env python3
"""Taskbar Assistant - menu bar (macOS) / system tray (Windows) app.

Hold the hotkey (default: Control + Option on macOS, Ctrl + Alt on Windows), or park the
mouse in a bottom screen corner (optional) -> captures the front window -> reads it
on-device (Vision OCR on macOS, Windows.Media.Ocr on Windows) -> one lean call to Claude
or ChatGPT through your logged-in Claude Code / Codex CLI (your subscription, no API key)
-> the menu bar / tray icon turns into the answer. Click the icon for the panel with the explanation and
the settings.

Code layout:
  ta/core.py  prompts, settings, OCR heuristics, Claude / Codex call, sign-in, answer
              parsing, maths
  ta/ui.py    the whole UI (Qt), shared by both platforms
  ta/mac.py   macOS backend     ta/win.py  Windows backend     (picked by ta/plat.py)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    if "--self-test" in sys.argv:  # CI / debugging: checks the built app can reach GitHub
        from ta.selftest import run
        sys.exit(run(sys.argv[sys.argv.index("--self-test") + 1:]))

    from ta.install import maybe_install
    try:
        if maybe_install():  # Windows: a downloaded .exe installs / updates itself, then exits
            sys.exit(0)
    except Exception as e:  # noqa: BLE001 - can't install? still run from where it is
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None, f"Couldn't install / update ({type(e).__name__}: {e}).\n\n"
            "Running from this folder instead.", "Taskbar Assistant", 0x30)

    try:
        from ta.ui import main
        sys.exit(main())
    except Exception:  # noqa: BLE001 - a windowed app has no console: log it, show it
        import traceback
        from ta import plat
        os.makedirs(plat.LOG_DIR, exist_ok=True)
        log = os.path.join(plat.LOG_DIR, "TaskbarAssistant.log")
        with open(log, "a", encoding="utf-8") as f:
            f.write("\n=== crash ===\n" + traceback.format_exc())
        if sys.platform == "win32" and "--smoke-test" not in sys.argv:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, traceback.format_exc()[-1500:] + f"\n\nLog: {log}",
                                             "Taskbar Assistant crashed", 0x10)
        sys.exit(1)

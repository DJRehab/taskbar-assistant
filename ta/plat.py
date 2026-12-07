"""Picks the platform backend. Both modules expose the same names:

  SETTINGS_PATH, LOG_DIR, SUBPROCESS_KW, DOCK_ICON, find_claude()
  MOD_SYMBOLS, DEFAULT_HOTKEY, DEFAULT_HOTKEY_LABEL, hotkey_hint(parts)
  FONT_FILES, BASE_FAMILIES, MONO_FAMILIES
  capture(path, mode, region, select_cb) -> bool   (False = user cancelled)
  ocr(path) -> str
  caps_get() -> bool, caps_set(on)
  missing_permissions() -> list[str], open_permission_settings()
  to_capture_rect(qrect) -> [x, y, w, h]  (Qt logical coords -> what capture() expects)
  app_setup(qapp), style_popup(widget, radius, blur, interactive) -> bool,
  style_overlay(widget), refresh_shadow(widget), activate_app(), give_back_focus()
  StatusItem(QObject) with signals clicked / hoverEnter / hoverExit,
      set_text(text), set_tooltip(text), anchor() -> QRect, remove()
"""
import sys

if sys.platform == "darwin":
    from .mac import *  # noqa: F401,F403
elif sys.platform == "win32":
    from .win import *  # noqa: F401,F403
else:
    raise SystemExit("Taskbar Assistant runs on macOS and Windows only.")

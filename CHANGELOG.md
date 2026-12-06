# Changelog

A projekt minden fontos változása ebben a fájlban szerepel. Verziószámozás: `MAJOR.MINOR.PATCH`.

## [2.0.0] - 2026-12-06

### Added
- Windows-támogatás: tálcaikon (system tray), amely a válasz betűjét mutatja; a tooltipben a teljes válasz és az indoklás, jobb klikkre *Capture now* / *Quit* menü
- Windows OCR: a beépített Windows.Media.Ocr motor olvassa a képernyőt; ha nem elérhető, a szöveg helyett a képernyőkép megy el
- Saját kijelölő overlay Windowson a *Select area each time* módhoz
- Letölthető Windows `.exe` minden release-hez a Releases oldalon; a GitHub Actions minden push után buildel
- Egyszerre csak egy példány fut: a második indítás azonnal kilép

### Changed
- **BREAKING:** A felület Qt-ra (PySide6) költözött, a macOS és a Windows ugyanazt a kódot használja; forrásból futtatáskor újra kell telepíteni a `requirements.txt`-t
- A kód modulokra bomlott: `ta/core.py`, `ta/ui.py`, `ta/mac.py`, `ta/win.py`; a régi egyfájlos AppKit-változat a `legacy/` mappába került
- A rendszerprompt fájlban megy át a `claude` CLI-nek (`--system-prompt-file`), így Windowson a `.cmd` shim sem rontja el
- A képek kicsinyítését a Pillow végzi a macOS-es `sips` helyett

### Documentation
- Új, átírt README angolul és magyarul, letöltési és telepítési útmutatóval

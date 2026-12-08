# Changelog

A projekt fontos változásai. Verziószámozás: `MAJOR.MINOR.PATCH`.

## [2.9.2] - 2026-12-08

### Improved
- Rövidebb felületi szövegek: üres előzmények, frissítési és telepítési értesítés, kijelölési segítség

### Performance
- ChatGPT: kevesebb bemeneti token. A Codex beépített eszközei (shell, képnézegető, webkeresés, többügynökös eszközök, appok) és a skillek listája kikapcsolva

### Documentation
- Tömörebb README és changelog

## [2.9.0] - 2026-12-08

### Added
- ChatGPT a Claude mellett, a Codex CLI-n keresztül, saját ChatGPT-fiókkal (az ingyenes is jó). Váltás: Beállítások → MI
- Fiók sor: bejelentkezési állapot, **Belépés…** (a CLI böngészős bejelentkezése terminálablakban), **Telepítés…** hiányzó CLI esetén
- Külön modellválasztás az MI-k szerint: Claude: Alap · Opus · Sonnet · Haiku, ChatGPT: Alap · 6.2 Sol · 6.1 Sol · 6 Luna

### Changed
- A **Claude** alfül neve **MI** (angolul **AI**). A válasz alatti sor az MI nevét is mutatja, pl. `ChatGPT 6.1 Sol`

## [2.8.3] - 2026-12-07

### Changed
- Egyszerűbb szövegek: csak válasz mód üzenete, macOS „Képernyőfelvétel szükséges” hiba
- Rövidebb README és release leírás

## [2.8.2] - 2026-12-07

### Fixed
- macOS: frissítés után elvesztek a Kisegítő lehetőségek és a Képernyőfelvétel engedélyei. A 2.8.2-re frissítés után még egyszer töröld és add hozzá újra a Taskbar Assistantot mindkét listán

## [2.8.1] - 2026-12-07

### Added
- Frissítési tesztek mindkét platformon minden build után, és `--self-test` kapcsoló: hibás build nem kerülhet release-be

### Changed
- macOS: csak a menüsorban látszik, a Dockban nem

### Fixed
- macOS: a frissítéskeresés mindig hibát adott (hiányzó HTTPS-tanúsítványok). A 2.8.0-ról kézzel kell frissíteni
- macOS: üres napló (`~/Library/Logs/TaskbarAssistant.log`)

## [2.8.0] - 2026-12-07

### Added
- Letölthető macOS-alkalmazás (Apple Silicon): `Taskbar-Assistant-<verzió>-macos.zip`, Python nélkül. Aláíratlan: első megnyitás után Rendszerbeállítások → Adatvédelem és biztonság → **Megnyitás mindenképp**
- macOS: a **Frissítés** gomb telepíti az új verziót és újraindítja az alkalmazást (forrásból futtatva a Releases oldalt nyitja meg)

## [2.7.0] - 2026-12-06

### Added
- A Jelzősáv és a Pöttyök ikon annyi elemet mutat, ahány válaszlehetőség van (2-10). Az MI `B of 6` formában adja meg a számukat, kb. +20 bemeneti token küldésenként
- Legfeljebb 10 válaszlehetőség (A-J): felismerés, ikonok és Caps Lock villogás

### Fixed
- A **Frissítés** gomb kattintáskor újra ellenőriz, és mindig a legújabb verziót telepíti
- A Jelzősáv és a Pöttyök 6-nál több lehetőségnél üres maradt G vagy H válasznál
- ` · ` jellel elválasztott több válasz (pl. `B · G`) betűnként villog a Caps Lockon

### Improved
- 5-nél több lehetőségnél ötös csoportos Jelzősáv, 3×3-as (10-nél 4×3-as) Pöttyök. macOS-en az ikon a lehetőségek számával szélesedik
- Kis tálcaikonon (16-24 px) a vékony oszlopok pixelre igazodnak, nem mosódnak el

## [2.6.1] - 2026-12-06

### Fixed
- Csak betűs módban rossz betű jelent meg, ha a válasz előtt levezetés állt. Teszten 24/24 helyes Opusszal és Sonnettel
- Magyar nyelvnél angol kifejezések definíciója is magyarul jön. Idegen nyelvű feladat a saját nyelvén marad
- Definíció módban nem látszik a `DEFINE:` előtag

### Performance
- Rövidebb rendszerpromptok: 20-37%-kal kevesebb bemeneti token küldésenként (pl. Auto, csak válasz: kb. 1600 → 1000), azonos pontossággal

## [2.6.0] - 2026-12-06

### Added
- Ikonstílusok (Beállítások → Alkalmazás → Ikon): **Jelzősáv** és **Pöttyök**, a helyes válaszok kiemelve, több helyes válasz is látszik
- Az utolsó 3 küldés a Válasz fülön, **Mind →** az Előzményekhez

### Fixed
- Windows: az ikon fölé víve az egeret válasz-buborék jelenik meg a levágott tooltip helyett

## [2.5.0] - 2026-12-06

### Added
- Magyar nyelvű válaszok magyar felületnél. Nyelvhez kötött feladat (fordítás, idegen nyelvű hiányzó szó, nyelvtan, kód) az eredeti nyelven marad

### Changed
- Verziószám a letöltött fájl nevében: `Taskbar-Assistant-<verzió>-windows.zip`

## [2.4.0] - 2026-12-06

### Added
- Frissítésfigyelés indításkor és 6 óránként, értesítés és **Frissítés** gomb új release esetén
- Egy kattintásos frissítés Windowson
- Jobb klikkes menü az ikonon: panel, fotózás, verzió, frissítés, Releases oldal, készítő, kilépés
- Névjegy: Beállítások → Alkalmazás

### Changed
- A panel fülekre bontva: **Válasz · Előzmények · Beállítások**, alfülek: **Claude · Fotózás · Alkalmazás**. Fix magasság, nincs görgetés
- Nyelvválasztó: Beállítások → Alkalmazás
- Előzmények: utolsó 8 küldés

## [2.3.0] - 2026-12-06

### Added
- Magyar felület (English / Magyar), alapból a rendszer nyelve

### Fixed
- Az erőfeszítés csúszka feliratai kilógtak a panelből

## [2.2.0] - 2026-12-06

### Added
- Egylépéses telepítés és frissítés: a letöltött `.exe` a `%LOCALAPPDATA%\Programs\Taskbar Assistant` mappába települ, lecseréli a régi verziót, Start menü parancsikont készít
- Tálcaértesítés telepítés és frissítés után
- Hibanapló és hibaablak indításkori összeomlásnál

### Changed
- Frissítés az új `.exe` futtatásával, automatikus GitHub-keresés nélkül

## [2.1.0] - 2026-12-06

### Added
- Automatikus frissítés a Windowsos `.exe`-hez, indításkor és 6 óránként
- Összecsukható RECENT szekció
- Verziószám a panel fejlécében

### Fixed
- Alsó tálcánál vagy kis kijelzőn a panel kilógott a képernyőből. Most görgethető

## [2.0.0] - 2026-12-06

### Added
- Windows-támogatás: tálcaikon a válasz betűjével, tooltipben a válasz és az indoklás, jobb klikkes menü
- Windows OCR (Windows.Media.Ocr), hiányában a képernyőkép megy el
- Kijelölő overlay Windowson
- Letölthető Windows `.exe` minden release-hez, GitHub Actions build minden pushra
- Egyszerre csak egy példány fut

### Changed
- **BREAKING:** Qt-alapú (PySide6) felület, közös kód macOS-re és Windowsra. Forrásból futtatáskor újra kell telepíteni a `requirements.txt`-t
- Modulokra bontott kód: `ta/core.py`, `ta/ui.py`, `ta/mac.py`, `ta/win.py`. A régi AppKit-változat a `legacy/` mappában
- A rendszerprompt fájlban megy a `claude` CLI-nek (`--system-prompt-file`), Windowson is működik a `.cmd` shimmel
- Képkicsinyítés Pillow-val a `sips` helyett

### Documentation
- Új README angolul és magyarul, letöltési és telepítési útmutatóval

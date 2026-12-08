# Changelog

A projekt minden fontos változása ebben a fájlban szerepel. Verziószámozás: `MAJOR.MINOR.PATCH`.

## [2.9.1] - 2026-12-08

### Performance
- ChatGPT: kevesebb bemeneti token küldésenként. A Codex minden híváshoz hozzáadta a beépített eszközeit (shell, képnézegető, webkeresés, többügynökös eszközök, appok) és a skillek listáját, ami egy rövid kérdésnél kb. 11k tokent jelentett. Ezek most ki vannak kapcsolva, mert az appnak csak a válasz kell

## [2.9.0] - 2026-12-08

### Added
- ChatGPT is választható a Claude mellett: a Beállítások → MI fülön lehet váltani a kettő között. A ChatGPT a Codex CLI-n keresztül, a saját ChatGPT-fiókoddal fut (az ingyenes is jó), API-kulcs nem kell. Szöveget és képernyőképet is tud küldeni
- Bejelentkezés az alkalmazásból: a Fiók sor mutatja, hogy be vagy-e jelentkezve a kiválasztott MI-be. A **Belépés…** gomb terminálablakban elindítja a CLI böngészős bejelentkezését, a panel pedig magától frissül, amint sikerült. Ha a CLI nincs telepítve, a gomb **Telepítés…** lesz, és megnyitja a telepítési útmutatót
- Saját modellválasztás mindkét MI-hez: Claude-nál Alap · Opus · Sonnet · Haiku, ChatGPT-nél Alap · 6.2 Sol · 6.1 Sol · 6 Luna. Mindkettő megjegyzi a saját beállítását

### Changed
- A Beállítások első alfülének neve **Claude** helyett **MI** (angolul **AI**), a válasz alatti sor pedig a használt MI nevét is mutatja (pl. `ChatGPT 6.1 Sol`)

## [2.8.3] - 2026-12-07

### Changed
- Egyszerűbb szövegek: a csak válasz mód üzenete és a macOS „Képernyőfelvétel szükséges” hibaüzenet gondolatjel helyett rövid mondatokat használ
- A README és a release leírások rövidebb, egyszerűbb megfogalmazást kaptak

## [2.8.2] - 2026-12-07

### Fixed
- macOS-en frissítés után elvesztek a Kisegítő lehetőségek és a Képernyőfelvétel engedélyei. A Rendszerbeállításokban bekapcsolva látszottak, a panel mégis „engedély szükséges” figyelmeztetést mutatott. Az engedélyek most a frissítések után is megmaradnak. A 2.8.2-re frissítés után egyszer még újra meg kell adni őket: töröld a Taskbar Assistantot mindkét listáról, és add hozzá újra

## [2.8.1] - 2026-12-07

### Fixed
- macOS-en a frissítés keresése mindig hibával leállt: a letölthető alkalmazásból hiányoztak a HTTPS-hez szükséges tanúsítványok, így a GitHubot sem érte el. A 2.8.0-ról ezért kézzel kell frissíteni (le kell tölteni a 2.8.1-et), utána már a **Frissítés** gomb is működik
- A macOS-alkalmazás naplója (`~/Library/Logs/TaskbarAssistant.log`) üres maradt, mert a kimenete sehová sem került. Most oda ír, így a hibák (pl. sikertelen frissítéskeresés) látszanak benne

### Changed
- macOS-en az alkalmazás ismét csak a menüsorban látszik, a Dockban nem jelenik meg

### Added
- Automatikus tesztek a frissítéshez: a GitHub mindkét platformon lefuttatja őket minden build után, és az elkészült alkalmazás `--self-test` kapcsolóval ellenőrzi, hogy eléri-e a GitHubot és megtalálja-e a saját letöltését. Hibás build így nem kerülhet ki release-be

## [2.8.0] - 2026-12-07

### Added
- macOS-re is van letölthető alkalmazás: a release-ekben megjelenik a `Taskbar-Assistant-<verzió>-macos.zip` (Apple Silicon), Python és forráskód nélkül futtatható. Nincs aláírva, ezért az első megnyitás után a Rendszerbeállítások → Adatvédelem és biztonság → **Megnyitás mindenképp** gomb kell. A letöltött alkalmazásnak Dock ikonja is van: rákattintva (vagy ⌘-Tabbal odaváltva) megnyílik a panel. Forrásból futtatva továbbra is csak a menüsorban látszik
- macOS-en a **Frissítés** gomb letölti és a helyére teszi az új verziót, majd újraindítja az alkalmazást (eddig csak a Releases oldalt nyitotta meg). Ez a letöltött alkalmazásra érvényes; forrásból futtatva továbbra is a Releases oldal nyílik meg

## [2.7.0] - 2026-12-06

### Added
- A Jelzősáv és Pöttyök ikon annyi oszlopot / pöttyöt mutat, ahány válaszlehetőség a kérdésben van (2-10): Claude a betű mellé a lehetőségek számát is megadja (pl. `B of 6`), az app ezt leválasztja, a válaszban csak a betű látszik. Számozatlan (rádiógombos) lehetőségeknél és képként küldött kérdésnél is működik. Ára kb. 20 bemeneti token küldésenként
- Legfeljebb 10 válaszlehetőség (A-J) a feleletválasztós kérdéseknél: a válaszfelismerés, a Jelzősáv és Pöttyök ikon, valamint a Caps Lock villogás is kezeli az I és J betűt

### Fixed
- A **Frissítés** gomb mindig a legújabb verziót telepíti: kattintáskor újra megnézi a GitHubot, nem az órákkal korábbi ellenőrzés eredményét használja (eddig több új kiadásnál egyesével lépkedett végig rajtuk). Ez a 2.7.0-ra frissítés utáni frissítésektől érvényes
- A Jelzősáv és Pöttyök ikon legfeljebb 6 lehetőséget rajzolt ki, így egy helyes G vagy H válasznál egyik oszlop / pötty sem világított
- A ` · ` jellel elválasztott több helyes válasz (pl. `B · G`) a Caps Lock villogásnál egyetlen hosszú villanás lett a betűnkénti villogás helyett

### Improved
- 5-nél több lehetőségnél a Jelzősáv ötösével csoportosítja az oszlopokat (mint a strigulák), a Pöttyök 3×3-as, 10 lehetőségnél 4×3-as rácsra vált; macOS-en az ikon a lehetőségek számával szélesedik. 2-3 lehetőségnél az oszlopok nem lesznek túl szélesek
- Kis tálcaikonon (16-24 px) a 2 px-nél vékonyabb oszlopok egész pixelre igazodnak, így a helyes válasz oszlopa sok lehetőségnél is éles fehér marad, nem mosódik szürkévé

## [2.6.1] - 2026-12-06

### Fixed
- Csak betűs válasz módban (feleletválasztós, indoklás nélkül) rossz betű jelent meg, ha Claude a válasz előtt levezette a megoldást (pl. `f'(x)=…` → **F**). Most a levezetés utáni, külön sorban álló betű számít; a teszt kérdéseken Opusszal és Sonnettel 24/24 helyes válasz (korábban 5/8)
- Magyar nyelvnél az angol kifejezések (pl. *Photosynthesis*) definíciója is magyarul érkezik; idegen nyelvű feladat (fordítás, hiányzó szó) továbbra is a feladat nyelvén marad
- Definíció módban nem jelenik meg a válasz előtt a `DEFINE:` előtag

### Performance
- Rövidebb rendszerpromptok minden módban: küldésenként 20-37%-kal kevesebb bemeneti token (pl. Auto, csak válasz: kb. 1600 → 1000 token), Opus és Sonnet mellett változatlan pontossággal. A kb. 600 token alap overhead a Claude Code-é, az nem csökkenthető

## [2.6.0] - 2026-12-06

### Added
- Feltűnésmentes ikonstílusok a tálcán / menüsorban (Beállítások → Alkalmazás → Ikon): **Jelzősáv** (térerő-jelzőnek látszik, a helyes válaszok oszlopai magasak, pl. A, C → 1. és 3. oszlop) és **Pöttyök** (2×2-es rács, a helyes válaszok kitöltve). Több helyes válasz is látszik rajtuk. Windowson fehérek (világos tálcán sötétek), macOS-en a rendszer ikonjaihoz igazodnak
- Az utolsó 3 küldés a Válasz fülön is látszik, a **Mind →** gomb az Előzmények fülre visz

### Fixed
- Windowson az ikon fölé víve az egeret megjelenik a válasz-buborék (mint macOS-en); a régi, levágott tooltip helyett

## [2.5.0] - 2026-12-06

### Added
- Magyar nyelvű válaszok: ha a felület nyelve Magyar, Claude magyarul írja az indoklást, a definíciót és a szabad szöveges választ. A feladat nyelvéhez kötött válaszok (idegen nyelvű szöveg hiányzó szava, fordítás, nyelvtani feladat, kód) az eredeti nyelven maradnak, a betűjelek nem változnak

### Changed
- A letölthető fájl neve tartalmazza a verziószámot: `Taskbar-Assistant-<verzió>-windows.zip`

## [2.4.0] - 2026-12-06

### Added
- Frissítésfigyelés: indításkor és 6 óránként megnézi a GitHubon, van-e újabb release; ha van, értesítést küld, és a panelen megjelenik egy **Frissítés** gomb
- Egy kattintásos frissítés Windowson: letölti az új verziót, és a meglévő telepítés helyére teszi
- Jobb klikkes menü a tálca- / menüsor-ikonon: panel megnyitása, fotózás, verziószám, frissítés keresése, Releases oldal, készítő (DJRehab) és GitHub link, kilépés
- Névjegy a Beállítások → Alkalmazás fülön: verzió, frissítés keresése, GitHub link

### Changed
- A panel fülekre bontva: **Válasz · Előzmények · Beállítások**, a beállítások további fülekkel (**Claude · Fotózás · Alkalmazás**). A panel fix, alacsony magasságú, így kis képernyőn sem lóg le, és nem kell görgetni
- A nyelvválasztó a ⚙ gomb helyett a Beállítások → Alkalmazás fülre került
- Az előzmények 5 helyett az utolsó 8 küldést mutatják

## [2.3.0] - 2026-12-06

### Added
- Magyar nyelvű felület: a panel fejlécében lévő ⚙ gomb alatt választható a nyelv (English / Magyar); első indításkor a rendszer nyelvét veszi át, és a váltás azonnal érvényes
- Visszafogott ⚙ gomb a panel fejlécében a ritkán használt beállításokhoz

### Fixed
- Az erőfeszítés csúszka szélső feliratai nem lógnak le a panelről

## [2.2.0] - 2026-12-06

### Added
- Telepítés és frissítés egy lépésben: a letöltött `.exe` futtatása a `%LOCALAPPDATA%\Programs\Taskbar Assistant` mappába telepít, bezárja és lecseréli a régi verziót, Start menü parancsikont készít, majd elindítja az újat; a beállítások megmaradnak
- Tálcaértesítés telepítés és frissítés után
- Hibanapló és hibaüzenet-ablak, ha az alkalmazás indításkor összeomlik

### Changed
- A GitHub-ról való automatikus frissítéskeresés helyett a frissítés a letöltött új `.exe` futtatásával történik (privát repóból az automatikus keresés nem működhetett)

## [2.1.0] - 2026-12-06

### Added
- Automatikus frissítés a Windowsos `.exe`-hez: induláskor és 6 óránként megnézi a legfrissebb release-t, letölti, lecseréli magát és újraindul; a beállítások megmaradnak
- Összecsukható RECENT szekció a panelen, az állapotát megjegyzi
- A panel fejlécében látszik a verziószám

### Fixed
- A panel kilógott a képernyőből, ha alul van a tálca vagy kicsi a kijelző; most legfeljebb a képernyő magasságáig nő, a többi görgethető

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

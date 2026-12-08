<div align="center">

# Taskbar Assistant

**Tartsd lenyomva a gyorsbillentyűt, és megkapod a választ.**

Windows- és macOS-alkalmazás. Kiolvassa a képernyőn lévő kérdést, elküldi Claude-nak vagy a ChatGPT-nek a saját fiókoddal, a választ a tálca / menüsor ikonján mutatja.

[⬇️ Letöltés](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇬🇧 [English](README.md)

</div>

---

## Hogyan működik?

1. Tartsd lenyomva a **Ctrl + Alt** (Windows) vagy a **⌃ Control + ⌥ Option** (macOS) billentyűket, vagy vidd az egeret egy alsó képernyősarokba.
2. Az alkalmazás lefotózza az előtérben lévő ablakot vagy a kijelölt területet, az OCR a gépeden fut.
3. Egy rövid kérés megy Claude-nak (**Claude Code** CLI) vagy a ChatGPT-nek (**Codex** CLI) a saját előfizetéseddel. API-kulcs nem kell.
4. Az ikon a választ mutatja, pl. **`B`**.

Feladattípusok: feleletválasztós (legfeljebb 10 lehetőség), több helyes válaszos, kiegészítős, igaz/hamis, párosítós, sorba rendezős, számolás, rövid kifejtős. Ha nincs kérdés, definiálja, ami látszik: grafikon, fogalom, képlet, kód. A képleteket szedve mutatja.

## Telepítés

Kell hozzá az egyik:

- **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** Claude-fiókkal
- **[Codex CLI](https://developers.openai.com/codex/cli)** ChatGPT-fiókkal, az ingyenes is jó

Választás: Beállítások → MI. A **Belépés…** terminálablakban futtatja a CLI böngészős bejelentkezését.

### Windows

1. Töltsd le a **`Taskbar-Assistant-<verzió>-windows.zip`** fájlt a **[legújabb release](../../releases/latest)** oldaláról.
2. Csomagold ki, és indítsd el a **`Taskbar Assistant.exe`** fájlt.
3. Az alkalmazás nincs aláírva. *„A Windows megvédte a számítógépet”* esetén: **További információ → Futtatás mindenképp**.
4. A `%LOCALAPPDATA%\Programs\Taskbar Assistant` mappába települ, Start menü parancsikonnal. A tálcaikon a **^** nyíl alatt is lehet.

### macOS (Apple Silicon)

1. Töltsd le a **`Taskbar-Assistant-<verzió>-macos.zip`** fájlt a **[legújabb release](../../releases/latest)** oldaláról.
2. Csomagold ki, és húzd a **Taskbar Assistant**-ot az **Alkalmazások** mappába.
3. Az alkalmazás nincs aláírva. Nyisd meg egyszer, majd **Rendszerbeállítások → Adatvédelem és biztonság → Megnyitás mindenképp**.
4. Engedélyezd a **Kisegítő lehetőségeket** (gyorsbillentyű) és a **Képernyőfelvételt** (fotózás), aztán indítsd újra.

Csak a menüsorban látszik, a Dockban nem.

### Frissítés

Új release esetén a panelen megjelenik a **Frissítés** gomb.

### Automatikus indítás

- **Windows:** másold a Start menü parancsikont a `shell:startup` mappába (`Win + R`).
- **macOS:** Rendszerbeállítások → Általános → Bejelentkezési elemek → **+** → Taskbar Assistant.

## Használat

| | |
|---|---|
| **Fotózás** | Tartsd lenyomva a gyorsbillentyűt, használd a sarkot, vagy kattints a panelen a **Fotózás most** gombra. Az Enter is működik |
| **A válasz** | Az ikonon. Fölé víve az egeret az indoklás is látszik |
| **Fülek** | **Válasz · Előzmények · Beállítások**. A Beállítások alfülei: **MI · Fotózás · Alkalmazás** |
| **Jobb klikkes menü** | Panel, fotózás, verzió, frissítés, Releases oldal, készítő, kilépés |
| **Nyelv** | Beállítások → Alkalmazás → **Magyar** vagy **English**. Alapból a rendszer nyelve. Magyarnál a válasz is magyar, hacsak a feladat nem kér más nyelvet |
| **Ikonstílus** | Beállítások → Alkalmazás → Ikon: **Betű**, **Jelzősáv** vagy **Pöttyök**. A sáv és a pöttyök rendszerikonnak látszanak: lehetőségenként egy, a helyesek magasak vagy kitöltöttek |

### Beállítások

| Beállítás | Mit csinál |
|---|---|
| **MI** | **Claude** vagy **ChatGPT**, bejelentkezési állapot, **Belépés…** / **Telepítés…** |
| **Kérdések** | **Auto**: válasz vagy magyarázat, az MI dönt · **Választós**: csak betűk · **Bármi**: bármilyen feladat, legrövidebb válasz · **Magyaráz**: definiálja, ami látszik |
| **Modell** | Claude: Alap · Opus · Sonnet · Haiku. ChatGPT: Alap · 6.2 Sol · 6.1 Sol · 6 Luna. Az elérhetőség előfizetésfüggő |
| **Erőfeszítés** | Kevés → Max. Kevés: gyorsabb, kevesebb token |
| **Fotózás** | **Ablak**: az előtérben lévő ablak · **Kijelölés**: minden alkalommal új terület · **Terület**: egyszer kijelölve a *Terület…* gombbal |
| **Küldés mint** | **Auto**: OCR-szöveg (≈700–1100 token), ha nem elég, a kép (≈3k) · **Szöveg** / **Kép**: csak az egyik |
| **Magyarázat** | Be: válasz és egysoros indoklás · Ki: csak a válasz, kevesebb token |
| **Caps Lock villogás** | A Caps Lock lámpa kivillogja a választ: A = 1, B = 2… |
| **Indítás** | Gyorsbillentyű, ↙ sarok, ↘ sarok vagy mindkét sarok |
| **Gyorsbillentyű** | **Felvétel…**, majd tarts lenyomva 2+ billentyűt. A csak módosítókból álló kombinációk a legjobbak |

Beállításfájl: Windowson `%APPDATA%\taskbar-assistant\settings.json`, macOS-en `~/.config/taskbar-assistant/settings.json`.

## Hibaelhárítás

| Probléma | Megoldás |
|---|---|
| Az ikonon **`!`** látszik | Kattints rá a hibáért. Bejelentkezési hiba: **Belépés…** a Beállítások → MI fülön |
| Rossz válaszok (Windows) | Az OCR a Windows megjelenítési nyelveit használja. Add hozzá a szöveg nyelvét (Gépház → Idő és nyelv → Nyelv), vagy **Küldés mint → Kép** |
| Az AltGr is elindítja (Windows) | Vegyél fel másik gyorsbillentyűt |
| A frissítés után semmi sem változott (Windows) | Fut egy régi példány. Lépj ki belőle, indítsd a Start menüből, töröld a régi kicsomagolt mappákat |
| A macOS nem nyitja meg az alkalmazást | Rendszerbeállítások → Adatvédelem és biztonság → **Megnyitás mindenképp**, vagy `xattr -dr com.apple.quarantine "/Applications/Taskbar Assistant.app"` |
| Nem működik a gyorsbillentyű vagy a fotózás (macOS) | Töröld és add hozzá újra a Taskbar Assistantot a **Kisegítő lehetőségek** és a **Képernyőfelvétel** listán, majd indítsd újra |
| A jobb alsó sarok Gyorsjegyzetet nyit (macOS) | Rendszerbeállítások → Asztal és Dock → Aktív sarkok → „–” |
| Naplók | Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` · macOS: `~/Library/Logs/TaskbarAssistant.log` |

## A motorháztető alatt

Minden fotó egyetlen `claude -p` hívás rövid rendszerprompttal: nincs eszköz, MCP szerver, beállítás, CLAUDE.md vagy mentett munkamenet. ChatGPT: egyetlen `codex exec` hívás, csak olvasható sandbox, ugyanaz a prompt a Codex utasításai helyett, beépített eszközök kikapcsolva, felhasználói beállítás és mentett munkamenet nélkül. A hívásonkénti tokenhasználat a panelen látszik. Az OCR helyben fut (Windows.Media.Ocr, Apple Vision). Az MI a szöveget kapja, vagy a képernyőképet **Küldés mint → Kép** esetén, illetve ha az Auto arra vált.

## Közreműködés

Pull requestet bárki küldhet. DJRehab minden változtatást átnéz, és ő adja ki a release-eket.

---

<div align="center">Készítette: <a href="https://github.com/DJRehab">DJRehab</a></div>

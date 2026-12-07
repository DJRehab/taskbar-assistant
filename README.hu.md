<div align="center">

# Taskbar Assistant

**Tartsd lenyomva a gyorsbillentyűt, és megkapod a választ.**

Kis alkalmazás Windowsra és macOS-re. Elolvassa a képernyőn lévő kérdést, elküldi Claude-nak a Claude Code bejelentkezéseddel, és a választ a tálca / menüsor ikonján mutatja.

[⬇️ Letöltés](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇬🇧 [English](README.md)

</div>

---

## Hogyan működik?

1. Tartsd lenyomva a **Ctrl + Alt** (Windows) vagy a **⌃ Control + ⌥ Option** (macOS) billentyűket. Az egeret a képernyő egyik alsó sarkába is tolhatod.
2. Az alkalmazás lefotózza az előtérben lévő ablakot vagy a kijelölt területet, és a gépeden kiolvassa belőle a szöveget.
3. Egy rövid kérést küld Claude-nak a **Claude Code** CLI-n keresztül. A Claude-előfizetésedet használja, API-kulcs nem kell.
4. Az ikon átvált a válaszra, például **`B`**-re. Kattints rá a panelért.

Kezelt feladattípusok: feleletválasztós (legfeljebb 10 lehetőség), több helyes válaszos, kiegészítős, igaz/hamis, párosítós, sorba rendezős, számolás és rövid kifejtős kérdés. Ha nincs kérdés a képernyőn, elmagyarázza, ami látszik, például egy grafikont, fogalmat, képletet vagy kódrészletet. A képleteket szedve mutatja.

## Telepítés

Kell hozzá a **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)**, telepítve és egyszer bejelentkezve. Ellenőrizd, hogy a `claude` parancs fut a terminálban.

### Windows

1. Töltsd le a **`Taskbar-Assistant-<verzió>-windows.zip`** fájlt a **[legújabb release](../../releases/latest)** oldaláról.
2. Csomagold ki, és indítsd el a **`Taskbar Assistant.exe`** fájlt.
3. Az alkalmazás nincs aláírva, ezért a SmartScreen azt írja: *„A Windows megvédte a számítógépet”*. Kattints a **További információ → Futtatás mindenképp** gombra.
4. Az alkalmazás feltelepíti magát a `%LOCALAPPDATA%\Programs\Taskbar Assistant` mappába, parancsikont tesz a Start menübe, és elindul. A narancssárga ikonja a tálcán, az óra mellett van. Ha nem látod, nézd meg a **^** nyíl alatt, és húzd ki onnan.
5. Töröld a letöltött fájlokat.

### macOS (Apple Silicon)

1. Töltsd le a **`Taskbar-Assistant-<verzió>-macos.zip`** fájlt a **[legújabb release](../../releases/latest)** oldaláról.
2. Csomagold ki, és húzd a **Taskbar Assistant**-ot az **Alkalmazások** mappába.
3. Az alkalmazás nincs aláírva, ezért a macOS letiltja az első indítást. Nyisd meg egyszer, majd a **Rendszerbeállítások → Adatvédelem és biztonság** alatt kattints a **Megnyitás mindenképp** gombra.
4. Engedélyezd a **Kisegítő lehetőségeket** a gyorsbillentyűhöz és a **Képernyőfelvételt** a képernyőképhez, aztán indítsd újra az alkalmazást.

Az alkalmazás csak a menüsorban látszik. Kattints az ikonjára a panelért.

### Frissítés

Ha új verzió jelenik meg, az alkalmazás egy **Frissítés** gombot mutat. Rákattintva letölti és telepíti az új verziót, majd újraindul. A beállítások megmaradnak.

### Automatikus indítás

- **Windows:** nyomd meg a `Win + R` billentyűket, írd be, hogy `shell:startup`, és másold a megnyíló mappába a **Taskbar Assistant** Start menü parancsikont.
- **macOS:** Rendszerbeállítások → Általános → Bejelentkezési elemek → **+** → Taskbar Assistant.

## Használat

| | |
|---|---|
| **Fotózás** | Tartsd lenyomva a gyorsbillentyűt, használd a sarkot, vagy kattints a panelen a **Fotózás most** gombra. Az Enter is működik |
| **A válasz** | Az ikonon látszik. Ha fölé viszed az egeret, a választ az indoklással együtt mutatja, kattintásra megnyílik a panel |
| **A panel bezárása** | Esc, vagy kattints a panelen kívülre |
| **Fülek** | **Válasz · Előzmények · Beállítások**. A Beállítások alfülei: **Claude · Fotózás · Alkalmazás** |
| **Jobb klikkes menü** | Jobb klikk az ikonra (macOS-en Ctrl + kattintás): panel, fotózás, verzió, frissítés, Releases oldal, készítő, kilépés |
| **Nyelv** | Beállítások → Alkalmazás → **Magyar** vagy **English**. Első indításkor a rendszer nyelvét használja. Magyar nyelvnél Claude is magyarul válaszol, hacsak a feladat nem kér más nyelvet |
| **Ikonstílus** | Beállítások → Alkalmazás → Ikon: **Betű**, **Jelzősáv** vagy **Pöttyök**. A sáv és a pöttyök hétköznapi rendszerikonnak látszanak: lehetőségenként egy oszlop vagy pötty, a helyesek magasak vagy kitöltöttek |
| **Kilépés** | **Kilépés** a panelen vagy a jobb klikkes menüben |

### Beállítások

| Beállítás | Mit csinál |
|---|---|
| **Kérdések** | **Auto**: Claude dönti el, hogy válaszol vagy magyaráz · **Választós**: csak betűk · **Bármi**: bármilyen feladat, a legrövidebb válasszal · **Magyaráz**: elmagyarázza, ami látszik |
| **Modell** | Alap · Opus · Sonnet · Haiku |
| **Erőfeszítés** | Kevés → Max. Kevésnél gyorsabb és kevesebb tokent használ, Maxnál tovább gondolkodik |
| **Fotózás** | **Ablak**: az előtérben lévő ablak · **Kijelölés**: minden alkalommal kijelölsz egy területet · **Terület**: egyszer kijelölöd a *Terület…* gombbal, és azt használja |
| **Küldés mint** | Az **Auto** a kiolvasott szöveget küldi (≈700–1100 token), és ha az nem elég, a képet (≈3k token). A **Szöveg** és a **Kép** az egyiket kényszeríti |
| **Magyarázat** | Be: válasz és egysoros indoklás · Ki: csak a válasz, kevesebb token |
| **Caps Lock villogás** | A Caps Lock lámpa kivillogja a választ: A = 1 villanás, B = 2 és így tovább. Utána a Caps Lock visszaáll |
| **Indítás** | Gyorsbillentyű, ↙ sarok, ↘ sarok vagy mindkét sarok |
| **Gyorsbillentyű** | Kattints a **Felvétel…** gombra, és tarts lenyomva egyszerre legalább 2 billentyűt. A csak módosítóbillentyűkből álló kombinációk működnek a legjobban |

A beállítások helye Windowson `%APPDATA%\taskbar-assistant\settings.json`, macOS-en `~/.config/taskbar-assistant/settings.json`.

## Hibaelhárítás

| Probléma | Megoldás |
|---|---|
| Az ikonon **`!`** látszik | Kattints rá a hibaüzenetért. Ha a Claude Code-dal van gond, futtasd a `claude` parancsot egy terminálban, és jelentkezz be |
| Rossz válaszok Windowson | Az OCR a Windows megjelenítési nyelveit használja. Add hozzá a szöveg nyelvét (Gépház → Idő és nyelv → Nyelv), vagy állítsd a **Küldés mint** beállítást **Kép**-re |
| Az AltGr is elindítja (Windows) | Vegyél fel másik gyorsbillentyűt |
| A frissítés után semmi sem változott (Windows) | Még fut egy régi példány. Lépj ki belőle a tálcaikon menüjéből, indítsd a **Taskbar Assistant**-ot a Start menüből, és töröld a régi kicsomagolt mappákat |
| A macOS nem nyitja meg az alkalmazást | Rendszerbeállítások → Adatvédelem és biztonság → **Megnyitás mindenképp**. Ha ez nem segít: `xattr -dr com.apple.quarantine "/Applications/Taskbar Assistant.app"` |
| Nem működik a gyorsbillentyű vagy a képernyőkép (macOS) | Ha hiányzik egy engedély, a panelen narancssárga figyelmeztetés látszik. A **Kisegítő lehetőségek** és a **Képernyőfelvétel** listán töröld a Taskbar Assistantot, add hozzá újra, és indítsd újra az alkalmazást. A 2.8.2-re frissítés után ez egyszer kell |
| A jobb alsó sarok Gyorsjegyzetet nyit (macOS) | Rendszerbeállítások → Asztal és Dock → Aktív sarkok → állítsd „–”-ra |
| Naplók | Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` · macOS: `~/Library/Logs/TaskbarAssistant.log` |

## A motorháztető alatt

Minden fotó egyetlen `claude -p` hívás egy rövid rendszerprompttal, más nem töltődik be: nincs eszköz, MCP szerver, beállítás, CLAUDE.md vagy mentett munkamenet. A panel mutatja, hány tokent használt az egyes hívás. Az OCR a gépeden fut (Windowson Windows.Media.Ocr, macOS-en Apple Vision). Claude a szöveget kapja meg, vagy a képernyőképet, ha a **Küldés mint** értéke **Kép**, vagy ha az Auto arra vált.

## Fejlesztőknek

A két platform egy kódbázison osztozik:

| Fájl | Tartalom |
|---|---|
| `ta/core.py` | promptok, beállítások, OCR-heurisztikák, a Claude-hívás, a válasz feldolgozása, képletek |
| `ta/ui.py` | a felület (Qt / PySide6), mindkét platformon közös |
| `ta/mac.py` | macOS: képernyőkép, Vision OCR, Caps Lock, menüsor-elem, elmosás |
| `ta/win.py` | Windows: képernyőkép, Windows OCR, Caps Lock, tálcaikon |
| `ta/updater.py` · `ta/install.py` | frissítés keresése, egykattintásos frissítés, windowsos öntelepítés |
| `assistant.py` | belépési pont |

A `core.py`-ban vagy a `ui.py`-ban végzett módosítás mindkét alkalmazásra érvényes.

**Futtatás forrásból (macOS)**

```bash
git clone https://github.com/DJRehab/taskbar-assistant.git
cd taskbar-assistant
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

Az engedélyeket annak a terminálnak add meg, amelyikből indítod. Ebben a módban a **Frissítés** a Releases oldalt nyitja meg.

**Buildelés**
- **macOS:** a `./build_mac.sh` PyInstallerrel elkészíti a release-ekben szereplő `.app`-ot és zipet. A `--install` az Alkalmazások mappába is bemásolja. A `./build_app.sh --install` gyors fejlesztői build, venv-ből fut.
- **Windows:** futtasd a `build_win.ps1`-et egy windowsos gépen. A GitHub Actions a `main` ágra küldött minden push után mindkét alkalmazást elkészíti, a futás *Artifacts* részéből tölthetők le.

**Tesztek:** a `python -m unittest discover -s tests -v` a frissítéskeresést, a verzió-összehasonlítást, a letöltés kiválasztását és a macOS-es alkalmazáscserét teszteli. Az elkészült alkalmazás a `"<app>" --self-test` kapcsolóval teszteli magát: el kell érnie a GitHubot, és le kell töltenie a release zipjét. A CI minden build után mindkettőt lefuttatja Windowson és macOS-en.

**Release kiadása:** emeld a verziót a `ta/__init__.py`-ban, írd be a `CHANGELOG.md`-be, aztán futtasd:

```bash
git tag v2.8.0 && git push origin v2.8.0
```

A GitHub elkészíti és leteszteli mindkét alkalmazást, majd kiad egy release-t a windowsos és a macOS-es zippel és a changelog bejegyzéssel.

---

<div align="center">Készítette: <a href="https://github.com/DJRehab">DJRehab</a></div>

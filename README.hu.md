<div align="center">

# Taskbar Assistant

**Nyomd le a gyorsbillentyűt, és megkapod a választ.** Egy pici menüsoros (macOS) és tálcás (Windows) alkalmazás, amely elolvassa a képernyőn lévő kérdést, és megkérdezi Claude-ot a saját Claude Code bejelentkezéseddel.

[⬇️ Letöltés Windowsra / macOS-re](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇬🇧 [English](README.md)

</div>

---

## Mit csinál?

1. Lenyomva tartod a **Ctrl + Alt** (Windows) vagy a **⌃ Control + ⌥ Option** (macOS) billentyűket. Ehelyett az egeret a képernyő egyik alsó sarkába is húzhatod.
2. Lefotózza az előtérben lévő ablakot (vagy a kijelölt területet), és **a gépeden** kiolvassa belőle a szöveget.
3. Egyetlen kis kérést küld Claude-nak a bejelentkezett **Claude Code** CLI-n keresztül. Ez a saját Claude-előfizetésedet használja, API-kulcs nem kell.
4. Az ikon átvált a válaszra, például **`B`**-re. Kattints rá a magyarázatért, az előző válaszokért és a beállításokért.

Kezeli a feleletválasztós, a több helyes válaszos, a kiegészítős, az igaz/hamis, a párosítós és a sorba rendezős feladatokat, a számolást és a rövid kifejtős kérdéseket is. Ha nincs kérdés a képernyőn, **megmagyarázza**, ami látszik (grafikont, fogalmat, képletet, kódot). A képleteket szépen szedve mutatja.

## Letöltés és telepítés

### Windows

1. Telepítsd a **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)**-ot, és jelentkezz be egyszer. Ha a `claude` parancs működik a terminálban, minden rendben.
2. Töltsd le a **`Taskbar-Assistant-<verzió>-windows.zip`** fájlt (pl. `Taskbar-Assistant-2.4.1-windows.zip`) a **[legfrissebb release](../../releases/latest)** oldaláról.
3. Csomagold ki, és indítsd el a `Taskbar Assistant` mappában lévő **`Taskbar Assistant.exe`** fájlt.
4. Ha a Windows SmartScreen azt írja, hogy *„A Windows megvédte a számítógépet”* (az alkalmazás nincs aláírva), kattints a **További információ → Futtatás mindenképp** gombra.
5. Az alkalmazás feltelepíti magát a `%LOCALAPPDATA%\Programs\Taskbar Assistant` mappába, a **Start menübe** parancsikont tesz, és elindul. Az óra mellett, a tálcán megjelenik egy narancssárga ikon. Lehet, hogy a **^** nyíl alá kerül; húzd ki onnan, hogy mindig látszódjon.
6. A letöltött zip fájlt és a kicsomagolt mappát ezután törölheted.

**Frissítés:** a 2.4.0-tól kezdve elég a **Frissítés** gombra kattintani, amikor az alkalmazás szól, hogy van új verzió. Az új release zip fájlját letöltve és a benne lévő `.exe`-t futtatva is működik, pont úgy, mint először. Bezárja és lecseréli a régi verziót, elindítja az újat, és egy értesítés jelzi az új verziószámot. A beállítások megmaradnak.

> Ha a Windowszal együtt szeretnéd indítani: nyomd meg a `Win + R` billentyűket, írd be, hogy `shell:startup`, és másold a megnyíló mappába a **Taskbar Assistant** Start menü parancsikont. Frissítéskor a parancsikon az új verzióra mutat majd.

### macOS

1. Telepítsd a **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)**-ot, és jelentkezz be egyszer.
2. Töltsd le a **`Taskbar-Assistant-<verzió>-macos.zip`** fájlt a **[legújabb release](../../releases/latest)** oldalról (Apple Silicon Mac: M1 vagy újabb).
3. Csomagold ki, és húzd a **Taskbar Assistant**-ot az **Alkalmazások** mappába.
4. Az alkalmazás nincs aláírva, ezért az első megnyitást a macOS letiltja. Jobb klikk rá → **Megnyitás**, vagy nyisd meg egyszer, majd **Rendszerbeállítások → Adatvédelem és biztonság → Megnyitás mindenképp**.

**Frissítés:** a 2.8.0-tól kezdve elég a **Frissítés** gombra kattintani, amikor az alkalmazás szól, hogy van új verzió. Letölti, a helyére teszi az új verziót és újraindul. A beállítások megmaradnak.

Vagy futtasd forrásból:

```bash
git clone https://github.com/DJRehab/taskbar-assistant.git
cd taskbar-assistant
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh                    # azonnali indítás, vagy:
./build_app.sh --install    # „Taskbar Assistant.app” telepítése az Alkalmazások mappába
```

Első használatkor engedélyezd a **Rendszerbeállítások → Adatvédelem és biztonság** alatt:
- **Kisegítő lehetőségek** (vagy Bemenetfigyelés), a gyorsbillentyűhöz
- **Képernyőfelvétel**, a képernyőképhez

Az alkalmazást engedélyezd, vagy azt a terminált, amelyikből indítottad, aztán indítsd újra. Mivel az alkalmazás nincs aláírva, frissítés után a macOS újra kérheti ezeket: ha a gyorsbillentyű vagy a képernyőkép nem működik, töröld a Taskbar Assistantot mindkét listáról, add hozzá újra, és indítsd újra. Automatikus indítás: Rendszerbeállítások → Általános → Bejelentkezési elemek → **+** → Taskbar Assistant.

## Használat

| | |
|---|---|
| **Fotózás** | Tartsd lenyomva a gyorsbillentyűt, használd a sarkot, vagy kattints a panelen a **Capture now** gombra (az Enter is jó) |
| **A válasz** | Az ikonon látszik. Ha fölé viszed az egeret, egy buborék mutatja a választ és az indoklást; kattintásra megnyílik a panel |
| **A panel bezárása** | Esc, vagy kattints bárhová máshová |
| **Fülek** | A panelnek három füle van: **Válasz · Előzmények · Beállítások**. A Beállításokon belül: **Claude · Fotózás · Alkalmazás** |
| **Nyelv** | Beállítások → Alkalmazás → **Magyar** vagy **English**. Első indításkor a rendszer nyelvét használja. Magyar beállításnál Claude is magyarul válaszol (kivéve, ha a feladat más nyelvet kíván, pl. egy angol szöveg hiányzó szava) |
| **Ikonstílus** | Beállítások → Alkalmazás → Ikon: **Betű** (narancs négyzet), **Jelzősáv** vagy **Pöttyök**. A sáv és a pöttyök hétköznapi rendszerikonnak látszanak: a helyes válaszok oszlopai magasak (A, C → 1. és 3. oszlop), illetve a pöttyeik kitöltöttek (rács: A B / C D) |
| **Jobb klikkes menü** | Jobb klikk az ikonra (macOS-en Ctrl + kattintás): panel, fotózás, verzió, frissítés keresése, Releases oldal, készítő, kilépés |
| **Frissítés** | Indításkor és 6 óránként megnézi a GitHubot. Ha van új verzió, értesítést kapsz és megjelenik egy **Frissítés** gomb. Ez egy kattintással letölti és telepíti (forrásból futtatva a Releases oldalt nyitja meg) |
| **Kilépés** | **Kilépés** a panelen vagy a jobb klikkes menüben |

### Beállítások (panel → Beállítások fül)

| Beállítás | Lehetőségek |
|---|---|
| **Questions** | **Auto**: Claude dönti el, hogy válaszol vagy magyaráz. **Choice**: csak A/B/C/D. **Any**: bármilyen feladat, a lehető legrövidebb válasszal. **Define**: elmagyarázza, ami látszik |
| **Model** | Default · Opus · Sonnet · Haiku |
| **Effort** | Low → Max. Az alacsonyabb gyorsabb és olcsóbb, a magasabb alaposabban gondolkodik |
| **Capture** | **Window**: az előtérben lévő ablak. **Select**: minden alkalommal kijelölsz egy területet. **Area**: egyszer kijelölöd a *Set area…* gombbal, és mindig azt használja |
| **Send as** | Az **Auto** a kiolvasott szöveget küldi (≈700–1100 token), és csak szükség esetén a képet (≈3k token). Kényszeríthető a **Text** vagy az **Image** is |
| **Explain** | Bekapcsolva: válasz + egysoros indoklás. Kikapcsolva: csak a válasz, kevesebb token |
| **Caps Lock blink** | A Caps Lock lámpa kivillogja a választ: A = 1 villanás, B = 2… Utána a Caps Lock visszaáll az eredeti állapotába |
| **Activate with** | Gyorsbillentyű, ↙ sarok, ↘ sarok vagy mindkét sarok |
| **Hotkey** | **Record…**, majd nyomj le egyszerre 2 vagy több billentyűt. A csak módosítóbillentyűkből álló kombinációk a legjobbak |

A beállítások helye: `~/.config/taskbar-assistant/settings.json` (macOS) vagy `%APPDATA%\taskbar-assistant\settings.json` (Windows).

## Hibaelhárítás

| Probléma | Megoldás |
|---|---|
| Az ikonon **`!`** látszik | Kattints rá: a panelen ott a hibaüzenet. Általában a Claude Code nincs telepítve vagy nincs bejelentkezve. Futtasd egyszer a `claude` parancsot egy terminálban |
| A gyorsbillentyűre semmi sem történik (macOS) | Engedélyezd a Kisegítő lehetőségeket / Bemenetfigyelést, majd indítsd újra az alkalmazást. Ha hiányzik egy engedély, a panelen narancssárga figyelmeztetés jelenik meg |
| Rossz válaszok Windowson | Az OCR a Windows megjelenítési nyelveit használja. Add hozzá a nyelvet, amelyen olvasol (Gépház → Idő és nyelv → Nyelv), vagy állítsd a **Send as** beállítást **Image**-re |
| Az AltGr is elindítja (Windows) | Nem kellene: az AltGr külön billentyűnek számít. Ha mégis, vegyél fel másik gyorsbillentyűt |
| A jobb alsó sarok Gyorsjegyzetet nyit (macOS) | Rendszerbeállítások → Asztal és Dock → Aktív sarkok → állítsd „–”-ra |
| A frissítés után semmi sem változott (nincsenek fülek, régi verziószám a panel fejlécében) | Még egy régi példány fut. Lépj ki belőle (jobb klikk a tálcaikonon → Kilépés), majd indítsd a **Taskbar Assistant**-ot a Start menüből. Töröld a régi kicsomagolt mappákat, nehogy véletlenül azokat indítsd |
| Naplók | macOS: `~/Library/Logs/TaskbarAssistant.log` · Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` |

## Hogyan működik?

Minden fotó **egyetlen** lecsupaszított `claude -p` hívás. Rövid, saját rendszerpromptot használ, eszközök, MCP szerverek, beállítások és CLAUDE.md nélkül, mentett munkamenet nélkül, így gyors és olcsó marad. Az OCR helyben fut (macOS-en Apple Vision, Windowson Windows.Media.Ocr). A panel mutatja, hány tokent használt az egyes küldés.

## Fejlesztőknek

Egy kódbázis, két platform:

| Fájl | Mit tartalmaz |
|---|---|
| `ta/core.py` | promptok, beállítások, OCR-heurisztikák, a Claude-hívás, a válasz feldolgozása, képletek |
| `ta/ui.py` | a teljes felület (Qt / PySide6), mindkét platformon közös |
| `ta/mac.py` | macOS: képernyőkép, Vision OCR, Caps Lock, natív menüsor-elem, elmosás |
| `ta/win.py` | Windows: képernyőkép, Windows OCR, Caps Lock, tálcaikon |
| `assistant.py` | belépési pont |

Ha a `core.py`-ban vagy a `ui.py`-ban egyszer módosítasz valamit, mindkét alkalmazás megkapja.

**Buildelés**
- **macOS-alkalmazás:** a `./build_mac.sh --install` a release-ekben is szereplő, önálló alkalmazást készíti el (PyInstaller). A `./build_app.sh --install` a gyorsabb, forrásból készülő fejlesztői build; ez nem tud frissíteni magát.
- **Windows `.exe`:** a `main` ágra küldött minden push után a GitHub Actions elkészíti; a futás *Artifacts* részéből tölthető le. Windowsos gépen a `build_win.ps1` is használható.
- **Release kiadása:** írd be az új verziót a `CHANGELOG.md`-be, aztán:
  ```bash
  git tag v2.1.0 && git push origin v2.1.0
  ```
  A GitHub elkészíti mindkét alkalmazást, és kiad egy release-t a windowsos és a macOS-es zip fájllal és a changelog bejegyzéssel.

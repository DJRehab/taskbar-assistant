<div align="center">

# Taskbar Assistant

**Nyomd le a gyorsbillentyűt, és megkapod a választ.**

Pici alkalmazás Windowsra és macOS-re: elolvassa a képernyőn lévő kérdést, megkérdezi Claude-ot a saját Claude Code bejelentkezéseddel, és a választ ott mutatja a tálcán / menüsorban.

[⬇️ Letöltés](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇬🇧 [English](README.md)

</div>

---

## Hogyan működik?

1. **Tartsd lenyomva a gyorsbillentyűt**: Windowson **Ctrl + Alt**, macOS-en **⌃ Control + ⌥ Option**. Vagy told az egeret a képernyő egyik alsó sarkába.
2. Lefotózza az előtérben lévő ablakot (vagy a kijelölt területet), és **a gépeden** kiolvassa belőle a szöveget.
3. Egyetlen kis kérést küld Claude-nak a bejelentkezett **Claude Code** CLI-n keresztül. Ezt a Claude-előfizetésed fizeti: API-kulcs nem kell.
4. **Az ikon átvált a válaszra**, például **`B`**-re. Kattints rá az indoklásért, az előzményekért és a beállításokért.

Kezeli a feleletválasztós (legfeljebb 10 lehetőség), a több helyes válaszos, a kiegészítős, az igaz/hamis, a párosítós és a sorba rendezős feladatokat, a számolást és a rövid kifejtős kérdéseket. Ha nincs kérdés a képernyőn, **megmagyarázza**, ami látszik: grafikont, fogalmat, képletet, kódot. A képleteket szépen szedve mutatja.

## Telepítés

Kell hozzá a **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)**, telepítve és egyszer bejelentkezve. Ha a `claude` parancs működik a terminálban, minden rendben.

### Windows

1. Töltsd le a **`Taskbar-Assistant-<verzió>-windows.zip`** fájlt a **[legújabb release](../../releases/latest)** oldaláról.
2. Csomagold ki, és indítsd el a **`Taskbar Assistant.exe`** fájlt.
3. A SmartScreen azt írja, hogy *„A Windows megvédte a számítógépet”*, mert az alkalmazás nincs aláírva: kattints a **További információ → Futtatás mindenképp** gombra.
4. Feltelepíti magát a `%LOCALAPPDATA%\Programs\Taskbar Assistant` mappába, a **Start menübe** parancsikont tesz, és elindul. A narancssárga ikon az óra mellett van a tálcán (lehet, hogy a **^** nyíl alatt: húzd ki onnan, hogy mindig látszódjon).
5. A letöltött fájlokat törölheted, többé nem kellenek.

### macOS (Apple Silicon)

1. Töltsd le a **`Taskbar-Assistant-<verzió>-macos.zip`** fájlt a **[legújabb release](../../releases/latest)** oldaláról.
2. Csomagold ki, és húzd a **Taskbar Assistant**-ot az **Alkalmazások** mappába.
3. Az alkalmazás nincs aláírva, ezért az első megnyitást a macOS letiltja. Nyisd meg egyszer, majd **Rendszerbeállítások → Adatvédelem és biztonság → Megnyitás mindenképp**.
4. Amikor kéri, engedélyezd a **Kisegítő lehetőségeket** (a gyorsbillentyűhöz) és a **Képernyőfelvételt** (a képernyőképhez), aztán indítsd újra az alkalmazást.

Az alkalmazás csak a menüsorban látszik (Dock ikon nélkül): ott jelenik meg a válasz, kattintásra megnyílik a panel.

### Frissítés

Ha új verzió jelenik meg, az alkalmazás szól, és megjelenik egy **Frissítés** gomb. Egy kattintással letölti, lecseréli a régi verziót és újraindul. A beállítások megmaradnak. (Windowson a 2.4.0-tól, macOS-en a 2.8.1-től; a 2.8.0-ról egyszer kézzel kell letölteni az új verziót.)

### Automatikus indítás

- **Windows:** `Win + R` → `shell:startup` → másold a megnyíló mappába a **Taskbar Assistant** Start menü parancsikont. Frissítés után is működik.
- **macOS:** Rendszerbeállítások → Általános → Bejelentkezési elemek → **+** → Taskbar Assistant.

## Használat

| | |
|---|---|
| **Fotózás** | Tartsd lenyomva a gyorsbillentyűt, használd a sarkot, vagy kattints a panelen a **Capture now** gombra (az Enter is jó) |
| **A válasz** | Az ikonon látszik. Ha fölé viszed az egeret, egy buborék mutatja a választ és az indoklást; kattintásra megnyílik a panel |
| **A panel bezárása** | Esc, vagy kattints bárhová máshová |
| **Fülek** | **Válasz · Előzmények · Beállítások**. A Beállításokon belül: **Claude · Fotózás · Alkalmazás** |
| **Jobb klikkes menü** | Jobb klikk az ikonra (macOS-en Ctrl + kattintás): panel, fotózás, verzió, frissítés, Releases oldal, készítő, kilépés |
| **Nyelv** | Beállítások → Alkalmazás → **Magyar** vagy **English** (először a rendszer nyelvén indul). Magyar beállításnál Claude is magyarul válaszol, kivéve, ha a feladat más nyelvet kíván |
| **Ikonstílus** | Beállítások → Alkalmazás → Ikon: **Betű** (narancs négyzet), **Jelzősáv** vagy **Pöttyök**. A sáv és a pöttyök hétköznapi rendszerikonnak látszanak: lehetőségenként egy oszlop / pötty, a helyesek magasak, illetve kitöltöttek |
| **Kilépés** | **Kilépés** a panelen vagy a jobb klikkes menüben |

### Beállítások

| Beállítás | Mit csinál |
|---|---|
| **Questions** | **Auto**: Claude dönti el, hogy válaszol vagy magyaráz · **Choice**: csak betűk · **Any**: bármilyen feladat, a lehető legrövidebben · **Define**: elmagyarázza, ami látszik |
| **Model** | Default · Opus · Sonnet · Haiku |
| **Effort** | Low → Max. Az alacsonyabb gyorsabb és olcsóbb, a magasabb alaposabban gondolkodik |
| **Capture** | **Window**: az előtérben lévő ablak · **Select**: minden alkalommal kijelölsz egy területet · **Area**: egyszer kijelölöd (*Set area…*), és mindig azt használja |
| **Send as** | Az **Auto** a kiolvasott szöveget küldi (≈700–1100 token), és csak szükség esetén a képet (≈3k token). Kényszeríthető a **Text** vagy az **Image** is |
| **Explain** | Bekapcsolva: válasz + egysoros indoklás · Kikapcsolva: csak a válasz, kevesebb token |
| **Caps Lock blink** | A Caps Lock lámpa kivillogja a választ: A = 1 villanás, B = 2…, utána visszaáll |
| **Activate with** | Gyorsbillentyű, ↙ sarok, ↘ sarok vagy mindkét sarok |
| **Hotkey** | **Record…**, majd nyomj le egyszerre 2 vagy több billentyűt. A csak módosítóbillentyűkből álló kombinációk a legjobbak |

A beállítások helye: `%APPDATA%\taskbar-assistant\settings.json` (Windows) vagy `~/.config/taskbar-assistant/settings.json` (macOS).

## Hibaelhárítás

| Probléma | Megoldás |
|---|---|
| Az ikonon **`!`** látszik | Kattints rá: a panelen ott a hibaüzenet. Általában a Claude Code nincs telepítve vagy nincs bejelentkezve: futtasd egyszer a `claude` parancsot egy terminálban |
| Rossz válaszok (Windows) | Az OCR a Windows megjelenítési nyelveit használja. Add hozzá a nyelvet, amelyen olvasol (Gépház → Idő és nyelv → Nyelv), vagy állítsd a **Send as** beállítást **Image**-re |
| Az AltGr is elindítja (Windows) | Nem kellene, az AltGr külön billentyű. Ha mégis, vegyél fel másik gyorsbillentyűt |
| A frissítés után semmi sem változott (Windows) | Még egy régi példány fut. Lépj ki belőle a tálcaikon menüjéből, indítsd a **Taskbar Assistant**-ot a Start menüből, és töröld a régi kicsomagolt mappákat |
| A macOS nem nyitja meg az alkalmazást | Rendszerbeállítások → Adatvédelem és biztonság → **Megnyitás mindenképp**. Ha így sem: `xattr -dr com.apple.quarantine "/Applications/Taskbar Assistant.app"` |
| Nem működik a gyorsbillentyű vagy a képernyőkép (macOS) | A 2.8.2-ig frissítés után fordult elő (a macOS elfelejtette az aláíratlan build engedélyeit; a 2.8.2-től megmaradnak). Töröld a Taskbar Assistantot a **Kisegítő lehetőségek** és a **Képernyőfelvétel** listáról, add hozzá újra, és indítsd újra. Ha hiányzik egy engedély, a panelen narancssárga figyelmeztetés jelenik meg |
| A jobb alsó sarok Gyorsjegyzetet nyit (macOS) | Rendszerbeállítások → Asztal és Dock → Aktív sarkok → állítsd „–”-ra |
| Naplók | Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` · macOS: `~/Library/Logs/TaskbarAssistant.log` |

## A motorháztető alatt

Minden fotó **egyetlen** lecsupaszított `claude -p` hívás: rövid, saját rendszerprompt, eszközök, MCP szerverek, beállítások és CLAUDE.md nélkül, mentett munkamenet nélkül. Így gyors és olcsó marad; a panel mutatja, hány tokent használt az egyes küldés. Az OCR helyben fut (Windowson Windows.Media.Ocr, macOS-en Apple Vision), így csak szöveg hagyja el a gépedet, kivéve, ha képet küld (**Send as → Image**, vagy az Auto tartalék megoldásaként).

## Fejlesztőknek

Egy kódbázis, két platform:

| Fájl | Mit tartalmaz |
|---|---|
| `ta/core.py` | promptok, beállítások, OCR-heurisztikák, a Claude-hívás, a válasz feldolgozása, képletek |
| `ta/ui.py` | a teljes felület (Qt / PySide6), mindkét platformon közös |
| `ta/mac.py` | macOS: képernyőkép, Vision OCR, Caps Lock, menüsor-elem, elmosás |
| `ta/win.py` | Windows: képernyőkép, Windows OCR, Caps Lock, tálcaikon |
| `ta/updater.py` · `ta/install.py` | frissítés keresése, egykattintásos frissítés, windowsos öntelepítés |
| `assistant.py` | belépési pont |

Ha a `core.py`-ban vagy a `ui.py`-ban egyszer módosítasz valamit, mindkét alkalmazás megkapja.

**Futtatás forrásból (macOS)**

```bash
git clone https://github.com/DJRehab/taskbar-assistant.git
cd taskbar-assistant
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

Forrásból futtatva a **Frissítés** a Releases oldalt nyitja meg. Az engedélyeket annak a terminálnak add meg, amelyikből indítod.

**Buildelés**
- **macOS:** a `./build_mac.sh` elkészíti a release-ekben is szereplő önálló `.app`-ot és zipet (PyInstaller); a `--install` az Alkalmazások mappába is felteszi. A `./build_app.sh --install` gyors fejlesztői build, venv-ből fut.
- **Windows:** `build_win.ps1` egy windowsos gépen. A `main` ágra küldött minden push után a GitHub Actions mindkét alkalmazást elkészíti; a futás *Artifacts* részéből tölthetők le.

**Tesztek:** `python -m unittest discover -s tests -v` (frissítéskeresés, verzió-összehasonlítás, a letöltés kiválasztása, a macOS-es alkalmazáscsere). Az elkészült alkalmazás `"<app>" --self-test` kapcsolóval ellenőrzi magát: el kell érnie a GitHubot és le kell tudnia tölteni a saját release zipjét. A CI minden build után mindkettőt lefuttatja Windowson és macOS-en.

**Release kiadása:** emeld a verziót a `ta/__init__.py`-ban, írd be a `CHANGELOG.md`-be, aztán

```bash
git tag v2.8.0 && git push origin v2.8.0
```

A GitHub elkészíti és leteszteli mindkét alkalmazást, majd kiad egy release-t a windowsos és a macOS-es zip fájllal és a changelog bejegyzéssel.

---

<div align="center">Készítette: <a href="https://github.com/DJRehab">DJRehab</a></div>

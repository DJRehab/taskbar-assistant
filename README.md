<div align="center">

# Taskbar Assistant

**Hold a hotkey, get the answer.**

A small Windows and macOS app. It reads the question on your screen, sends it to Claude through your Claude Code login and puts the answer on the taskbar / menu bar icon.

[⬇️ Download](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇭🇺 [Magyar leírás](README.hu.md)

</div>

---

## How it works

1. Hold **Ctrl + Alt** on Windows or **⌃ Control + ⌥ Option** on macOS. You can also push the mouse into a bottom screen corner.
2. The app captures the front window, or an area you picked, and reads its text on your computer.
3. It sends one short request to Claude through the **Claude Code** CLI. It runs on your Claude subscription, so you don't need an API key.
4. The icon changes to the answer, for example **`B`**. Click it to open the panel.

Supported question types: multiple choice with up to 10 options, select-all, fill-in-the-gaps, true/false, matching, ordering, calculations and short open questions. If the screen has no question, it explains what's shown, such as a graph, a term, a formula or a piece of code. Maths is typeset.

## Install

You need **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)**, installed and logged in once. Check that `claude` runs in a terminal.

### Windows

1. Download **`Taskbar-Assistant-<version>-windows.zip`** from the **[latest release](../../releases/latest)**.
2. Unzip it and run **`Taskbar Assistant.exe`**.
3. The app isn't signed, so SmartScreen shows *"Windows protected your PC"*. Click **More info → Run anyway**.
4. The app installs itself to `%LOCALAPPDATA%\Programs\Taskbar Assistant`, adds a Start menu shortcut and starts. Its orange icon is in the tray next to the clock. If you don't see it, look under the **^** arrow and drag it out.
5. Delete the downloaded files.

### macOS (Apple Silicon)

1. Download **`Taskbar-Assistant-<version>-macos.zip`** from the **[latest release](../../releases/latest)**.
2. Unzip it and drag **Taskbar Assistant** into **Applications**.
3. The app isn't signed, so macOS blocks the first launch. Open it once, then go to **System Settings → Privacy & Security** and click **Open Anyway**.
4. Allow **Accessibility** for the hotkey and **Screen Recording** for the screenshot, then reopen the app.

The app shows only in the menu bar. Click its icon to open the panel.

### Updating

When a new version is out, the app shows an **Update** button. Clicking it downloads the new version, installs it and restarts the app. Your settings are kept.

### Start at login

- **Windows:** press `Win + R`, type `shell:startup` and copy the **Taskbar Assistant** Start menu shortcut into that folder.
- **macOS:** System Settings → General → Login Items → **+** → Taskbar Assistant.

## Using it

| | |
|---|---|
| **Capture** | Hold the hotkey, use a corner, or click **Capture now** in the panel. Return also works |
| **Read the answer** | It's on the icon. Hover over the icon to see the answer with its reason, click it to open the panel |
| **Close the panel** | Esc, or click outside it |
| **Panel tabs** | **Answer · History · Settings**. Settings has **Claude · Capture · App** sub-tabs |
| **Right-click menu** | Right-click the icon (Ctrl-click on macOS) for the panel, capture, version, updates, the Releases page, credits and Quit |
| **Language** | Settings → App → **English** or **Magyar**. The first start uses your system language. With Magyar, Claude answers in Hungarian unless the task needs another language |
| **Icon style** | Settings → App → Icon: **Letter**, **Signal bars** or **Dots**. Bars and dots look like ordinary system icons: one bar or dot per option, and the correct ones are tall or filled |
| **Quit** | **Quit** in the panel or the right-click menu |

### Settings

| Setting | What it does |
|---|---|
| **Questions** | **Auto**: Claude decides whether to answer or explain · **Choice**: letters only · **Any**: any task, shortest possible answer · **Define**: explains what's shown |
| **Model** | Default · Opus · Sonnet · Haiku |
| **Effort** | Low to Max. Low answers faster and uses fewer tokens, Max thinks longer |
| **Capture** | **Window**: the front window · **Select**: draw a box each time · **Area**: draw a box once with *Set area…* and reuse it |
| **Send as** | **Auto** sends the OCR text (≈700–1,100 tokens) and sends the image (≈3k tokens) when the text isn't enough. **Text** and **Image** force one of them |
| **Explain** | On: answer and a one-line reason · Off: answer only, fewer tokens |
| **Caps Lock blink** | The Caps Lock light blinks the answer: A = 1 blink, B = 2 and so on. Caps Lock is restored afterwards |
| **Activate with** | Hotkey, ↙ corner, ↘ corner or both corners |
| **Hotkey** | Click **Record…** and hold 2 or more keys together. Modifier-only combinations work best |

Settings are saved in `%APPDATA%\taskbar-assistant\settings.json` on Windows and `~/.config/taskbar-assistant/settings.json` on macOS.

## Troubleshooting

| Problem | Fix |
|---|---|
| The icon shows **`!`** | Click it to see the error. If it's about Claude Code, run `claude` in a terminal and log in |
| Wrong answers on Windows | OCR uses your Windows display languages. Add the language of the text (Settings → Time & language → Language), or set **Send as → Image** |
| AltGr triggers it (Windows) | Record a different hotkey |
| An update changed nothing (Windows) | An old copy is still running. Quit it from the tray icon menu, start **Taskbar Assistant** from the Start menu and delete old unzipped folders |
| macOS won't open the app | System Settings → Privacy & Security → **Open Anyway**. If that fails, run `xattr -dr com.apple.quarantine "/Applications/Taskbar Assistant.app"` |
| Hotkey or screenshot doesn't work (macOS) | The panel shows an orange warning when a permission is missing. In **Accessibility** and **Screen Recording**, remove Taskbar Assistant, add it again and reopen the app. Updating to 2.8.2 needs this once |
| Bottom-right corner opens Quick Note (macOS) | System Settings → Desktop & Dock → Hot Corners → set it to "–" |
| Logs | Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` · macOS: `~/Library/Logs/TaskbarAssistant.log` |

## Under the hood

Each capture is one `claude -p` call with a short system prompt and nothing else loaded: no tools, MCP servers, settings, CLAUDE.md or saved session. The panel shows the tokens each call used. OCR runs on your computer (Windows.Media.Ocr on Windows, Apple Vision on macOS). Claude gets the text, or the screenshot when **Send as** is **Image** or Auto falls back to it.

## For developers

Both platforms share one codebase:

| File | Contents |
|---|---|
| `ta/core.py` | prompts, settings, OCR heuristics, the Claude call, answer parsing, maths |
| `ta/ui.py` | the UI (Qt / PySide6), shared by both platforms |
| `ta/mac.py` | macOS: screencapture, Vision OCR, Caps Lock, menu bar item, blur |
| `ta/win.py` | Windows: screenshots, Windows OCR, Caps Lock, tray icon |
| `ta/updater.py` · `ta/install.py` | update check, one-click update, Windows self-install |
| `assistant.py` | entry point |

A change in `core.py` or `ui.py` applies to both apps.

**Run from source (macOS)**

```bash
git clone https://github.com/DJRehab/taskbar-assistant.git
cd taskbar-assistant
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

Give the permissions to the terminal you start it from. In this mode **Update** opens the Releases page.

**Building**
- **macOS:** `./build_mac.sh` builds the `.app` and zip that releases ship, with PyInstaller. `--install` also copies it to /Applications. `./build_app.sh --install` makes a quick development build that runs from a venv.
- **Windows:** run `build_win.ps1` on a Windows PC. GitHub Actions builds both apps on every push to `main`; download them from the run's *Artifacts*.

**Tests:** `python -m unittest discover -s tests -v` covers the update check, version comparison, asset selection and the macOS app swap. A built app tests itself with `"<app>" --self-test`, which must reach GitHub and download its release zip. CI runs both on Windows and macOS after every build.

**Releasing:** bump `ta/__init__.py`, add the version to `CHANGELOG.md`, then run

```bash
git tag v2.8.0 && git push origin v2.8.0
```

GitHub builds and tests both apps, then publishes a release with the Windows and macOS zips and the changelog entry.

---

<div align="center">Made by <a href="https://github.com/DJRehab">DJRehab</a></div>

<div align="center">

# Taskbar Assistant

**Hold a hotkey, get the answer.**

A tiny app for Windows and macOS that reads the question on your screen, asks Claude through your own Claude Code login, and shows the answer right in the taskbar / menu bar.

[⬇️ Download](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇭🇺 [Magyar leírás](README.hu.md)

</div>

---

## How it works

1. **Hold the hotkey**: **Ctrl + Alt** on Windows, **⌃ Control + ⌥ Option** on macOS. Or push the mouse into a bottom screen corner.
2. It captures the front window (or an area you picked) and reads the text **on your device**.
3. It sends one small request to Claude through the **Claude Code** CLI you're logged into. Your Claude subscription pays for it: no API key needed.
4. **The icon turns into the answer**, e.g. **`B`**. Click it for the reasoning, your history and the settings.

It handles multiple choice (up to 10 options), select-all, fill-in-the-gaps, true/false, matching, ordering, calculations and short open questions. With no question on screen, it **defines** what's shown instead: a graph, a term, a formula, a piece of code. Maths comes out properly typeset.

## Install

You need **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** installed and logged in once. If `claude` works in a terminal, you're set.

### Windows

1. Download **`Taskbar-Assistant-<version>-windows.zip`** from the **[latest release](../../releases/latest)**.
2. Unzip it and run **`Taskbar Assistant.exe`**.
3. SmartScreen says *"Windows protected your PC"* because the app isn't signed: click **More info → Run anyway**.
4. It installs itself to `%LOCALAPPDATA%\Programs\Taskbar Assistant`, adds a **Start menu** shortcut and starts. The orange icon sits in the tray next to the clock (maybe under the **^** arrow: drag it out to keep it visible).
5. Delete the download, you don't need it any more.

### macOS (Apple Silicon)

1. Download **`Taskbar-Assistant-<version>-macos.zip`** from the **[latest release](../../releases/latest)**.
2. Unzip it and drag **Taskbar Assistant** into **Applications**.
3. The app isn't signed, so macOS blocks the first open. Open it once, then **System Settings → Privacy & Security → Open Anyway**.
4. Allow **Accessibility** (for the hotkey) and **Screen Recording** (for the screenshot) when asked, then reopen the app.

The app lives in the menu bar only (no Dock icon): the answer shows up there, click it for the panel.

### Updating

When a new version is out, the app tells you and shows an **Update** button. One click downloads it, replaces the old version and restarts. Your settings are kept. (Windows: from 2.4.0 · macOS: from 2.8.1; on 2.8.0 download the new version by hand once.)

### Start at login

- **Windows:** `Win + R` → `shell:startup` → copy the **Taskbar Assistant** Start menu shortcut into that folder. Updates keep it working.
- **macOS:** System Settings → General → Login Items → **+** → Taskbar Assistant.

## Using it

| | |
|---|---|
| **Capture** | Hold the hotkey, use a corner, or click **Capture now** in the panel (Return works too) |
| **Read the answer** | The icon shows it. Hover for a bubble with the answer and the reason; click for the panel |
| **Close the panel** | Esc, or click anywhere else |
| **Panel tabs** | **Answer · History · Settings**. Settings is split into **Claude · Capture · App** |
| **Right-click menu** | Right-click the icon (Ctrl-click on macOS): panel, capture, version, updates, Releases page, credits, quit |
| **Language** | Settings → App → **English** or **Magyar** (starts in your system language). With Magyar, Claude answers in Hungarian too, except where the task needs another language |
| **Icon style** | Settings → App → Icon: **Letter** (amber tile), **Signal bars** or **Dots**. Bars and dots pass for ordinary system icons: one bar or dot per option, the correct ones stand tall or filled |
| **Quit** | **Quit** in the panel or the right-click menu |

### Settings

| Setting | What it does |
|---|---|
| **Questions** | **Auto**: Claude decides to answer or define · **Choice**: letters only · **Any**: any task, as short as possible · **Define**: explains what's shown |
| **Model** | Default · Opus · Sonnet · Haiku |
| **Effort** | Low → Max. Lower is faster and cheaper, higher thinks harder |
| **Capture** | **Window**: the front window · **Select**: draw a box each time · **Area**: draw a box once (*Set area…*) and reuse it |
| **Send as** | **Auto** sends the OCR text (≈700–1,100 tokens) and falls back to the image (≈3k tokens). Or force **Text** / **Image** |
| **Explain** | On: answer + one-line reason · Off: answer only, fewer tokens |
| **Caps Lock blink** | The Caps Lock light blinks the answer: A = 1 blink, B = 2… and is put back afterwards |
| **Activate with** | Hotkey, ↙ corner, ↘ corner or both corners |
| **Hotkey** | **Record…**, then hold 2+ keys together. Modifier-only combos work best |

Settings live in `%APPDATA%\taskbar-assistant\settings.json` (Windows) or `~/.config/taskbar-assistant/settings.json` (macOS).

## Troubleshooting

| Problem | Fix |
|---|---|
| The icon shows **`!`** | Click it: the panel shows the error. Usually Claude Code isn't installed or logged in: run `claude` in a terminal once |
| Answers are wrong (Windows) | OCR uses your Windows display languages. Add the language you read in (Settings → Time & language → Language), or set **Send as → Image** |
| AltGr triggers it (Windows) | It shouldn't, AltGr is a separate key. If it does, record another hotkey |
| An update changed nothing (Windows) | An old copy is still running. Quit it from the tray icon's menu, start **Taskbar Assistant** from the Start menu, and delete old unzipped folders |
| macOS won't open the app | System Settings → Privacy & Security → **Open Anyway**. Still stuck: `xattr -dr com.apple.quarantine "/Applications/Taskbar Assistant.app"` |
| Hotkey or screenshot stopped working (macOS) | Happened after updates up to 2.8.2 (the build was unsigned, so macOS forgot its permissions; from 2.8.2 on they stay). Remove Taskbar Assistant from **Accessibility** and **Screen Recording**, add it again, reopen it. The panel shows an orange warning when a permission is missing |
| Bottom-right corner opens Quick Note (macOS) | System Settings → Desktop & Dock → Hot Corners → set it to "–" |
| Logs | Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` · macOS: `~/Library/Logs/TaskbarAssistant.log` |

## Under the hood

Each capture is **one** stripped-down `claude -p` call: a short custom system prompt, no tools, no MCP servers, no settings or CLAUDE.md, no saved session. That keeps it fast and cheap; the panel shows the tokens each send used. OCR runs locally (Windows.Media.Ocr on Windows, Apple Vision on macOS), so only text leaves your machine, unless an image is sent (**Send as → Image**, or Auto's fallback).

## For developers

One codebase, both platforms:

| File | What it holds |
|---|---|
| `ta/core.py` | prompts, settings, OCR heuristics, the Claude call, answer parsing, maths |
| `ta/ui.py` | the whole UI (Qt / PySide6), shared by both platforms |
| `ta/mac.py` | macOS: screencapture, Vision OCR, Caps Lock, menu bar item, blur |
| `ta/win.py` | Windows: screenshots, Windows OCR, Caps Lock, tray icon |
| `ta/updater.py` · `ta/install.py` | update check, one-click update, Windows self-install |
| `assistant.py` | entry point |

Change something once in `core.py` or `ui.py` and both apps get it.

**Run from source (macOS)**

```bash
git clone https://github.com/DJRehab/taskbar-assistant.git
cd taskbar-assistant
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

From source, **Update** opens the Releases page. Grant the permissions to the terminal you start it from.

**Building**
- **macOS:** `./build_mac.sh` builds the self-contained `.app` and zip the releases ship (PyInstaller); `--install` also puts it in /Applications. `./build_app.sh --install` is a quick dev build that runs from a venv.
- **Windows:** `build_win.ps1` on a Windows PC. Every push to `main` builds both apps on GitHub Actions; grab them from the run's *Artifacts*.

**Tests:** `python -m unittest discover -s tests -v` (update check, version compare, asset picking, the macOS app swap). A built app checks itself with `"<app>" --self-test`: it must reach GitHub and download its own release zip. CI runs both on Windows and macOS after every build.

**Releasing:** bump `ta/__init__.py`, add the version to `CHANGELOG.md`, then

```bash
git tag v2.8.0 && git push origin v2.8.0
```

GitHub builds and smoke-tests both apps and publishes a release with the Windows and macOS zips and the changelog entry.

---

<div align="center">Made by <a href="https://github.com/DJRehab">DJRehab</a></div>

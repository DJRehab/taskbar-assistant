<div align="center">

# Taskbar Assistant

**Hold a hotkey, get the answer.** A tiny menu bar (macOS) and system tray (Windows) app that reads what's on your screen and asks Claude, through your own Claude Code login.

[⬇️ Download for Windows / macOS](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇭🇺 [Magyar leírás](README.hu.md)

</div>

---

## What it does

1. You hold **Ctrl + Alt** (Windows) or **⌃ Control + ⌥ Option** (macOS). You can also move the mouse into a bottom screen corner instead.
2. It captures the front window (or an area you picked) and reads the text **on your device**.
3. It sends one small request to Claude through your logged-in **Claude Code** CLI. That uses your Claude subscription, so no API key is needed.
4. The icon turns into the answer, e.g. **`B`**. Click it for the explanation, recent answers and settings.

It handles multiple choice, select-all, fill-in-the-gaps, true/false, matching, ordering, calculations and short open questions. If there's no question on screen, it can **define** what's shown instead (a graph, a term, a formula, code). Maths is shown properly typeset.

## Download and install

### Windows

1. Install **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** and log in once. If `claude` works in a terminal, you're set.
2. Download **`Taskbar-Assistant-<version>-windows.zip`** (e.g. `Taskbar-Assistant-2.4.1-windows.zip`) from the **[latest release](../../releases/latest)**.
3. Unzip it and run **`Taskbar Assistant.exe`** from the `Taskbar Assistant` folder.
4. If Windows SmartScreen says *"Windows protected your PC"* (the app isn't signed), click **More info → Run anyway**.
5. It installs itself to `%LOCALAPPDATA%\Programs\Taskbar Assistant`, adds a **Start menu** shortcut and starts. An orange icon appears in the system tray next to the clock. It may be hidden under the **^** arrow; drag it out to keep it visible.
6. You can delete the downloaded zip and folder now.

**Updating:** from 2.4.0 on, click **Update** when the app tells you a new version is out. You can also download the new release's zip and run its `.exe`, exactly like the first time. It closes the old version, replaces it and starts the new one, and a notification confirms the new version. Your settings are kept.

> To start it with Windows, press `Win + R`, type `shell:startup`, and copy the **Taskbar Assistant** Start menu shortcut into the folder that opens. Updates keep it pointing at the new version.

### macOS

1. Install **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** and log in once.
2. Download **`Taskbar-Assistant-<version>-macos.zip`** from the **[latest release](../../releases/latest)** (Apple Silicon Macs: M1 or newer).
3. Unzip it and drag **Taskbar Assistant** into **Applications**.
4. The app isn't signed, so the first open is blocked. Right-click it → **Open**, or open it once and then go to **System Settings → Privacy & Security → Open Anyway**.

**Updating:** from 2.8.0 on, click **Update** when the app tells you a new version is out. It downloads the new version, swaps it into place and restarts. Your settings are kept.

Or run it from source:

```bash
git clone https://github.com/DJRehab/taskbar-assistant.git
cd taskbar-assistant
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh                    # run it now, or:
./build_app.sh --install    # build "Taskbar Assistant.app" into /Applications
```

On first use, allow it in **System Settings → Privacy & Security**:
- **Accessibility** (or Input Monitoring), for the hotkey
- **Screen Recording**, for the screenshot

Allow the app, or the terminal you started it from, then reopen it. Because the app isn't signed, macOS may ask for these again after an update: if the hotkey or the screenshot stops working, remove Taskbar Assistant from both lists, add it again and reopen it. Login item: System Settings → General → Login Items → **+** → Taskbar Assistant.

## Using it

| | |
|---|---|
| **Capture** | Hold the hotkey, use a corner, or click **Capture now** in the panel (Return also works) |
| **See the answer** | The icon shows it. Hover the icon for a bubble with the answer and reason; click it for the panel |
| **Close the panel** | Esc, or click anywhere else |
| **Tabs** | The panel has three tabs: **Answer · History · Settings**. Settings is split into **Claude · Capture · App** |
| **Language** | Settings → App → **English** or **Magyar**. It starts in your system language. With Magyar, Claude also answers in Hungarian (except answers the task needs in another language, like a word for an English gap) |
| **Icon style** | Settings → App → Icon: **Letter** (amber tile), **Signal bars** or **Dots**. Bars and dots look like ordinary system icons: the correct options' bars stand tall (A, C → bars 1 and 3) or their dots are filled (grid A B / C D) |
| **Right-click menu** | Right-click the icon (Ctrl-click on macOS): open the panel, capture, version, check for updates, Releases page, credits, quit |
| **Updates** | It checks GitHub at start-up and every 6 hours. When a new version is out you get a notification and an **Update** button. It downloads and installs it in one click (run from source, it opens the Releases page) |
| **Quit** | **Quit** in the panel, or in the right-click menu |

### Settings (panel → Settings tab)

| Setting | Options |
|---|---|
| **Questions** | **Auto**: Claude decides whether to answer or define. **Choice**: A/B/C/D only. **Any**: any task, answered as briefly as possible. **Define**: explains what's shown |
| **Model** | Default · Opus · Sonnet · Haiku |
| **Effort** | Low → Max. Lower is faster and cheaper; higher thinks harder |
| **Capture** | **Window**: the front window. **Select**: draw a box each time. **Area**: draw a box once with *Set area…* and reuse it |
| **Send as** | **Auto** sends the OCR text (≈700–1,100 tokens) and falls back to the image (≈3k tokens). Or force **Text** / **Image** |
| **Explain** | On: answer + a one-line reason. Off: answer only, fewer tokens |
| **Caps Lock blink** | The Caps Lock light blinks the answer: A = 1 blink, B = 2… Caps Lock is put back afterwards |
| **Activate with** | Hotkey, ↙ corner, ↘ corner or both corners |
| **Hotkey** | **Record…**, then hold 2+ keys together. Modifier-only combos work best |

Settings are saved in `~/.config/taskbar-assistant/settings.json` (macOS) or `%APPDATA%\taskbar-assistant\settings.json` (Windows).

## Troubleshooting

| Problem | Fix |
|---|---|
| The icon shows **`!`** | Click it: the panel shows the error. Usually Claude Code isn't installed or isn't logged in. Run `claude` in a terminal once |
| Nothing happens on the hotkey (macOS) | Grant Accessibility / Input Monitoring, then reopen the app. The panel shows an orange warning when a permission is missing |
| Answers are wrong on Windows | OCR uses your Windows display languages. Add the language you read in (Settings → Time & language → Language), or set **Send as → Image** |
| AltGr triggers it (Windows) | It shouldn't: AltGr is a separate key. If it does, record another hotkey |
| The bottom-right corner opens Quick Note (macOS) | System Settings → Desktop & Dock → Hot Corners → set it to "–" |
| An update didn't change anything (no tabs, old version number in the panel header) | An older copy is still running. Quit it (right-click the tray icon → Quit), then start **Taskbar Assistant** from the Start menu. Delete old unzipped folders so you don't start them by accident |
| Logs | macOS: `~/Library/Logs/TaskbarAssistant.log` · Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` |

## How it works

Each capture is **one** stripped-down `claude -p` call. It uses a short custom system prompt, no tools, no MCP servers, no settings or CLAUDE.md, and no saved session, so it stays fast and cheap. OCR runs locally (Apple Vision on macOS, Windows.Media.Ocr on Windows). The panel shows how many tokens each send used.

## For developers

One codebase, two platforms:

| File | What it holds |
|---|---|
| `ta/core.py` | prompts, settings, OCR heuristics, the Claude call, answer parsing, maths |
| `ta/ui.py` | the whole UI (Qt / PySide6), shared by both platforms |
| `ta/mac.py` | macOS: screencapture, Vision OCR, Caps Lock, native menu bar item, blur |
| `ta/win.py` | Windows: screenshots, Windows OCR, Caps Lock, tray icon |
| `assistant.py` | entry point |

Change something once in `core.py` or `ui.py` and both apps get it.

**Building**
- **macOS app:** `./build_mac.sh --install` builds the self-contained app the releases ship (PyInstaller). `./build_app.sh --install` is the quicker from-source build for development; it can't update itself.
- **Windows `.exe`:** every push to `main` is built by GitHub Actions; download it from the run's *Artifacts*. On a Windows PC you can also run `build_win.ps1`.
- **Releasing:** add the version to `CHANGELOG.md`, then:
  ```bash
  git tag v2.1.0 && git push origin v2.1.0
  ```
  GitHub builds both apps and publishes a release with the Windows and macOS zips and the changelog entry.

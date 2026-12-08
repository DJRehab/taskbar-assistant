<div align="center">

# Taskbar Assistant

**Hold a hotkey, get the answer.**

Windows and macOS app. Reads the question on screen, sends it to Claude or ChatGPT through your own account, shows the answer on the taskbar / menu bar icon.

[⬇️ Download](../../releases/latest) · [Changelog](CHANGELOG.md) · 🇭🇺 [Magyar leírás](README.hu.md)

</div>

---

## How it works

1. Hold **Ctrl + Alt** (Windows) or **⌃ Control + ⌥ Option** (macOS), or move the mouse into a bottom screen corner.
2. The app captures the front window or a picked area and runs OCR locally.
3. One short request goes to Claude (**Claude Code** CLI) or ChatGPT (**Codex** CLI) on your own subscription. No API key.
4. The icon shows the answer, e.g. **`B`**.

Question types: multiple choice (up to 10 options), select-all, fill-in-the-gaps, true/false, matching, ordering, calculations, short open questions. With no question on screen, it defines what's shown: a graph, term, formula or code. Maths is typeset.

## Install

Requires one of:

- **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** with a Claude account
- **[Codex CLI](https://developers.openai.com/codex/cli)** with a ChatGPT account, free plan included

Choose under Settings → AI. **Sign in…** runs the CLI's browser sign-in in a terminal window.

### Windows

1. Download **`Taskbar-Assistant-<version>-windows.zip`** from the **[latest release](../../releases/latest)**.
2. Unzip it and run **`Taskbar Assistant.exe`**.
3. The app is unsigned. On *"Windows protected your PC"*, click **More info → Run anyway**.
4. It installs to `%LOCALAPPDATA%\Programs\Taskbar Assistant` with a Start menu shortcut. The tray icon may be hidden under the **^** arrow.

### macOS (Apple Silicon)

1. Download **`Taskbar-Assistant-<version>-macos.zip`** from the **[latest release](../../releases/latest)**.
2. Unzip it and drag **Taskbar Assistant** into **Applications**.
3. The app is unsigned. Open it once, then click **Open Anyway** in **System Settings → Privacy & Security**.
4. Allow **Accessibility** (hotkey) and **Screen Recording** (capture), then reopen the app.

Menu bar only, no Dock icon.

### Updating

The panel shows **Update** when a new release is out.

### Start at login

- **Windows:** copy the Start menu shortcut into `shell:startup` (`Win + R`).
- **macOS:** System Settings → General → Login Items → **+** → Taskbar Assistant.

## Using it

| | |
|---|---|
| **Capture** | Hold the hotkey, use a corner, or click **Capture now** in the panel. Return also works |
| **Answer** | On the icon. Hover for the answer and reason |
| **Panel tabs** | **Answer · History · Settings**. Settings has **AI · Capture · App** sub-tabs |
| **Right-click menu** | Panel, capture, version, updates, Releases page, credits, Quit |
| **Language** | Settings → App → **English** or **Magyar**. Defaults to the system language. With Magyar, answers are in Hungarian unless the task needs another language |
| **Icon style** | Settings → App → Icon: **Letter**, **Signal bars** or **Dots**. Bars and dots pass as system icons: one per option, correct ones tall or filled |

### Settings

| Setting | What it does |
|---|---|
| **AI** | **Claude** or **ChatGPT**, sign-in state, **Sign in…** / **Install…** |
| **Questions** | **Auto**: answer or define, the AI decides · **Choice**: letters only · **Any**: any task, shortest answer · **Define**: defines what's shown |
| **Model** | Claude: Default · Opus · Sonnet · Haiku. ChatGPT: Default · 6.2 Sol · 6.1 Sol · 6 Luna. Availability depends on your plan |
| **Effort** | Low to Max. Low: faster, fewer tokens |
| **Capture** | **Window**: the front window · **Select**: draw a box each time · **Area**: draw a box once with *Set area…* and reuse it |
| **Send as** | **Auto**: OCR text (≈700–1,100 tokens), the image (≈3k) when text isn't enough · **Text** / **Image**: force one |
| **Explain** | On: answer and a one-line reason · Off: answer only, fewer tokens |
| **Caps Lock blink** | The Caps Lock light blinks the answer: A = 1, B = 2… |
| **Activate with** | Hotkey, ↙ corner, ↘ corner or both corners |
| **Hotkey** | **Record…**, then hold 2+ keys. Modifier-only combos work best |

Settings file: `%APPDATA%\taskbar-assistant\settings.json` on Windows and `~/.config/taskbar-assistant/settings.json` on macOS.

## Troubleshooting

| Problem | Fix |
|---|---|
| Icon shows **`!`** | Click it for the error. Sign-in errors: **Sign in…** under Settings → AI |
| Wrong answers (Windows) | OCR uses the Windows display languages. Add the text's language (Settings → Time & language → Language) or set **Send as → Image** |
| AltGr triggers it (Windows) | Record a different hotkey |
| Update changed nothing (Windows) | An old copy is running. Quit it, start the app from the Start menu, delete old unzipped folders |
| macOS won't open the app | System Settings → Privacy & Security → **Open Anyway**, or `xattr -dr com.apple.quarantine "/Applications/Taskbar Assistant.app"` |
| Hotkey or capture fails (macOS) | Remove and re-add Taskbar Assistant under **Accessibility** and **Screen Recording**, then reopen it |
| Bottom-right corner opens Quick Note (macOS) | System Settings → Desktop & Dock → Hot Corners → "–" |
| Logs | Windows: `%LOCALAPPDATA%\TaskbarAssistant\TaskbarAssistant.log` · macOS: `~/Library/Logs/TaskbarAssistant.log` |

## Under the hood

Each capture is one `claude -p` call with a short system prompt: no tools, MCP servers, settings, CLAUDE.md or saved session. ChatGPT: one `codex exec` call, read-only sandbox, the same prompt replacing Codex's instructions, built-in tools off, no user config or saved session. Token use per call is in the panel. OCR is local (Windows.Media.Ocr, Apple Vision). The AI gets the text, or the screenshot with **Send as → Image** or when Auto falls back.

## Contributing

Pull requests welcome. DJRehab reviews every change and publishes releases.

---

<div align="center">Made by <a href="https://github.com/DJRehab">DJRehab</a></div>

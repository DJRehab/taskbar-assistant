# Taskbar Assistant

A menu bar app for macOS and a system tray app for Windows, built from **one codebase**. Hold **⌃ Control + ⌥ Option** (or, if you choose, move the mouse into a bottom screen corner). It takes a screenshot, sends it to Claude through your logged-in Claude Code CLI (your subscription, no API key), and the menu bar icon changes to the answer letter. Open the dropdown to see Claude's short explanation.

## Code layout (one codebase, two platforms)
| File | What it holds |
|---|---|
| `ta/core.py` | prompts, settings, OCR heuristics, the Claude call, answer parsing, maths |
| `ta/ui.py` | the whole UI (Qt / PySide6): panel, controls, hotkey, hot corners, pipeline |
| `ta/mac.py` | macOS: screencapture, Vision OCR, IOKit Caps Lock, native menu bar item, blur |
| `ta/win.py` | Windows: mss screenshots, Windows.Media.Ocr, Caps Lock, tray icon |
| `assistant.py` | entry point |

Change a prompt, the panel or a setting once, and both apps get it. Only capture, OCR, Caps Lock and the menu bar / tray icon have a version per platform. The old AppKit-only version is kept in `legacy/assistant_appkit.py`.

## Run (macOS)
```bash
./run.sh            # starts in background, logs to assistant.log
```
Quit it from the menu bar dropdown. First time: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## One-time macOS permissions
In System Settings → Privacy & Security, allow the app that launches it (Terminal / iTerm / your IDE) under:
- **Input Monitoring** (or **Accessibility**), for the hotkey
- **Screen Recording**, for the screenshot

Restart the terminal after granting them.

**Hover preview**: point at the menu bar icon (no click) and a small bubble drops down with the last answer and Claude's reasoning. Move away and it disappears.

## The panel (click the menu bar icon)
A dark panel drops down under the icon. **Esc** closes it, **Return** captures, and clicking anywhere else also closes it. The main view shows the answer, **Capture now** / **Quit** and recent sends. Click **▸ Settings** to show the settings below (a summary of them is shown next to it). The panel remembers whether Settings is open.

- **Answer card**: the big letter, Claude's one-line reason, the time, input / output tokens, send mode, model and effort
- **Recent sends**: the last 5 sends, each with its time, answer, input / output tokens, how long it took and whether it went as text or image, plus a running session total
- **Questions**:
  - *Auto* (default): you don't need to pick a mode. In the same single call, Claude decides whether the capture contains a question or task (it answers it, using the *Any question* rules below) or is just something to explain, such as a graph, term or formula (it defines it, using the *Define* rules). The meta line shows what it chose, e.g. `auto → define`. The longer instructions cost about 500 more input tokens per capture. The other modes are optional overrides, e.g. *Define* when you want a term inside a question explained.
  - *Choice*: A/B/C/D only, as before.
  - *Any question*: any task, answered as briefly as possible. One-answer multiple choice gives `B`; select-all gives `A, C`; fill in the gaps gives `mitochondrion · ATP`; true/false gives `True · False`; matching gives `1-B · 2-C · 3-A`; ordering gives `B, D, A, C`. Calculations give only the result, and open questions get at most 12 words.
  - *Define*: says what's on screen in as few words as possible. That can be a graph or chart (its type and what it shows), a term, a formula, a diagram, code or a picture. The panel shows a short name, such as "Line graph of population growth", plus a definition of at most 20 words. With Explain off you get a single line of at most 12 words. In *Auto* send mode, Define always sends the image so graphs can be read; *Text only* forces OCR.
  - The answer appears in the menu bar (cut short after 22 characters), in the panel and in recent sends. In Any question mode with *Auto* send, text with gaps (`___`, `...`), a `?`, maths or question words goes as OCR text; anything else goes as an image.
  - **Maths**: Claude writes formulas as LaTeX (`$\frac{3}{4}$`). The panel and hover bubble typeset them (via matplotlib; long formulas shrink to fit). The menu bar and recent-sends badges can only hold one line of plain text, so there they become Unicode, e.g. `x = (−b ± √(b²−4ac))/2a`. Without matplotlib the panel shows the Unicode version too.
  - **Caps Lock blink**: one letter blinks its count; several letters (`A, C`) blink each count with a pause between them; any other answer gives one long blink.
- **Model**: Default / Opus / Sonnet / Haiku
- **Effort**: a slider with five stops: Low / Med / High / XHigh / Max. Drag it or click a stop; the knob glides there and snaps into place. The track changes colour from amber to red as effort rises, and the knob's glow grows with it. Lower is faster and uses fewer tokens; higher thinks harder.
- **Capture**: *Front window*; *Select area each time* (draw a box with the crosshair on every capture, Esc cancels); or *Saved area*: draw a box once with **Set area…** and every capture after that uses it. A box drawn only around the question keeps OCR text and images small.
- **Send as**: *Auto* reads the text on screen with macOS OCR and sends only the text (~700 tokens). If no A/B/C/D options are found, it sends the image (~3k tokens). *Text only* and *Image only* force one or the other.
- **Explain**: on = letter + one-line reason; off = letter only, with a shorter prompt and a 1-token reply (~70 fewer tokens in, ~35 fewer out)
- **Caps Lock**: on = the Caps Lock light also blinks the answer: A = 1 blink, B = 2, C = 3, D = 4, E = 5 (and so on). The count plays twice with a short pause between. `?` or `!` = one long blink. Caps Lock is put back the way it was afterwards. Avoid typing while it blinks, because the blinks really switch Caps Lock on and off.
- **Activate with**: *Hotkey* (default), *↙ Corner*, *↘ Corner* or *Both ↙↘*. In a corner mode, moving the mouse into that bottom corner of any screen captures, just like the hotkey, and the hotkey is turned off. The mouse has to stay there for about 0.15 s. To capture again, move it away (about 40 px) and back. If macOS already uses that corner (System Settings → Desktop & Dock → Hot Corners; bottom-right is Quick Note by default), set it to "–" so both don't fire.
- **Hotkey → Record…**: hold 2 or more keys together and let go. Esc cancels.
- **Capture now** / **Quit**
- If a permission is missing, an orange warning appears with an **Open Settings** button.

Settings are saved to `~/.config/taskbar-assistant/settings.json`.
Tip: combos made only of modifier keys (⌃ ⌥ ⇧ ⌘) are best. If a combo includes a letter, that letter also gets typed into whatever app is in front.

## Windows
Requires the Claude Code CLI installed and logged in on that PC (`claude` in a terminal works).

- **From source:** double-click `run_win.bat`. The first run creates `.venv-win` and installs everything.
- **Build an .exe on Windows:** `powershell -ExecutionPolicy Bypass -File build_win.ps1` creates `dist\Taskbar Assistant\Taskbar Assistant.exe` and a `.zip` of it.
- **Build from your Mac:** push the repo to GitHub. `.github/workflows/build-windows.yml` builds the Windows app on every push, and you download it from the run's *Artifacts*. A Mac can't build a Windows .exe itself.
- To start it at login: put a shortcut to the .exe in `shell:startup`.

How it differs from the Mac version:
- **Tray icon**: the icon shows the answer letter (✓ for longer answers). Hover for a tooltip with the answer and reason, left-click for the panel, and right-click for *Capture now* / *Quit*.
- **Hotkey**: the default is **Ctrl + Alt** (left keys). AltGr counts as its own key, so typing `@ { } \` with AltGr doesn't fire it.
- **OCR** uses Windows' built-in engine, for the languages installed in Settings → Time & language → Language. If OCR isn't available, the image is sent instead.
- **Select area each time** uses the app's own crosshair overlay.
- No permission prompts are needed. Settings are in `%APPDATA%\taskbar-assistant\settings.json` and logs in `%LOCALAPPDATA%\TaskbarAssistant\`.

## Build the Mac app
```bash
./build_app.sh             # creates dist/Taskbar Assistant.app
./build_app.sh --install   # also copies it to /Applications and launches it
```
After you edit `assistant.py`, run the build again.
It runs only in the menu bar (no Dock icon). Logs go to `~/Library/Logs/TaskbarAssistant.log`.
To start it at login: System Settings → General → Login Items → + → Taskbar Assistant.

Permissions: give **Taskbar Assistant** access in Accessibility / Input Monitoring and Screen Recording, then reopen the app.
If it doesn't appear in those lists, add `/opt/homebrew/opt/python@3.15/Frameworks/Python.framework/Versions/3.15/Resources/Python.app` there instead.

## Token usage
Each capture runs a single stripped-down `claude -p` call: custom system prompt, no tools, no MCP servers, no settings or CLAUDE.md, low effort, no saved session. Only the front window is captured. After each answer, the dropdown shows the tokens used and the time it took.

"""Writes the GitHub Release text for a tag: a short install guide + that version's
CHANGELOG.md section.   python tools/release_notes.py v2.0.0 release-notes.md"""
import re
import sys

tag, out = sys.argv[1], sys.argv[2]
version = tag.lstrip("v")
log = open("CHANGELOG.md", encoding="utf-8").read()
m = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", log, re.S | re.M)
changes = m.group(1).strip() if m else "_No changelog entry for this version._"

notes = f"""## ⬇️ Windows

1. Download **`Taskbar-Assistant-{version}-windows.zip`** from *Assets* below.
2. Unzip it and run **`Taskbar Assistant.exe`**. It installs or updates itself.
3. The app is unsigned. On *"Windows protected your PC"*, click **More info → Run anyway**.

## ⬇️ macOS (Apple Silicon)

1. Download **`Taskbar-Assistant-{version}-macos.zip`**, unzip it and drag **Taskbar Assistant** into **Applications**.
2. The app is unsigned. Open it once, then click **Open Anyway** in System Settings → Privacy & Security.
3. Allow **Accessibility** and **Screen Recording**, then reopen the app.

Requires **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** (Claude) or the **[Codex CLI](https://developers.openai.com/codex/cli)** (ChatGPT), signed in.

Full guide: [README](../../#readme) · [Magyar útmutató](../../blob/main/README.hu.md)

## Változások / Changes

{changes}
"""
with open(out, "w", encoding="utf-8") as f:
    f.write(notes)
print(f"wrote {out} ({len(notes)} chars)")

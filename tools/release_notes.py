"""Writes the GitHub Release text for a tag: a short install guide + that version's
CHANGELOG.md section.   python tools/release_notes.py v2.0.0 release-notes.md"""
import re
import sys

tag, out = sys.argv[1], sys.argv[2]
version = tag.lstrip("v")
log = open("CHANGELOG.md", encoding="utf-8").read()
m = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", log, re.S | re.M)
changes = m.group(1).strip() if m else "_No changelog entry for this version._"

notes = f"""## ⬇️ Download (Windows)

1. Download **`Taskbar-Assistant-{version}-windows.zip`** below (under *Assets*).
2. Unzip it and run **`Taskbar Assistant.exe`**. It installs itself, or **updates your existing install** (your settings are kept), then starts. Afterwards you'll find it in the tray and in the Start menu, and you can delete the download.
3. Windows SmartScreen will say *"Windows protected your PC"*, because the app isn't signed. Click **More info → Run anyway**.
4. You need **[Claude Code](https://docs.claude.com/en/docs/claude-code/setup)** installed and logged in (`claude` works in a terminal).

## ⬇️ Download (macOS, Apple Silicon)

1. Download **`Taskbar-Assistant-{version}-macos.zip`**, unzip it and drag **Taskbar Assistant** into **Applications**.
2. The app isn't signed, so macOS blocks the first open: open it once, then System Settings → Privacy & Security → **Open Anyway**.
3. Allow **Accessibility** and **Screen Recording** when asked, then reopen it. Claude Code is needed here too.

Full guide: [README](../../#readme) · [Magyar útmutató](../../blob/main/README.hu.md)


## Változások / Changes

{changes}
"""
with open(out, "w", encoding="utf-8") as f:
    f.write(notes)
print(f"wrote {out} ({len(notes)} chars)")

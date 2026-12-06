"""Version check against GitHub Releases (the repo is public, so no login is needed).

Windows .exe: "Update" downloads the release zip and starts the new .exe, which installs
itself over this one (see ta/install.py) and restarts. Elsewhere (macOS / from source)
"Update" opens the Releases page instead.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import webbrowser
import zipfile

from . import __version__

REPO = "DJRehab/taskbar-assistant"
ASSET = re.compile(r"^Taskbar-Assistant-(\d+\.\d+\.\d+-)?windows\.zip$")  # versioned or old name
EXE = "Taskbar Assistant.exe"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases/latest"
PROFILE_URL = "https://github.com/DJRehab"
UA = {"User-Agent": "taskbar-assistant", "Accept": "application/vnd.github+json"}


def can_self_update() -> bool:
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def _ver(tag: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", tag or "")[:3])


def latest() -> dict | None:
    """The newest release if it's newer than this build: {"tag", "zip"}; else None."""
    with urllib.request.urlopen(urllib.request.Request(API, headers=UA), timeout=15) as r:
        rel = json.load(r)
    tag = rel.get("tag_name", "")
    if not tag or rel.get("draft") or rel.get("prerelease") or _ver(tag) <= _ver(__version__):
        return None
    assets = sorted(rel.get("assets", []),  # the versioned name first
                    key=lambda a: not ASSET.match(a.get("name", "")) or not ASSET.match(
                        a.get("name", "")).group(1))
    zip_url = next((a["browser_download_url"] for a in assets
                    if ASSET.match(a.get("name", ""))), None)
    return {"tag": tag, "zip": zip_url}


def download_and_run(zip_url: str):
    """Downloads the release, unpacks it to a temp folder and starts its .exe, which then
    closes this app, installs itself and starts. Call quit right after."""
    tmp = tempfile.mkdtemp(prefix="ta-update-")
    zpath = os.path.join(tmp, "update.zip")
    with urllib.request.urlopen(urllib.request.Request(zip_url, headers=UA), timeout=180) as r, \
            open(zpath, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(os.path.join(tmp, "new"))
    exe = next((os.path.join(root, EXE) for root, _d, files in os.walk(os.path.join(tmp, "new"))
                if EXE in files), None)
    if not exe:
        raise RuntimeError("the release zip has no " + EXE)
    subprocess.Popen([exe], cwd=os.path.dirname(exe), close_fds=True,
                     creationflags=0x00000008 | 0x00000200)  # detached, own process group


def open_url(url):
    webbrowser.open(url)

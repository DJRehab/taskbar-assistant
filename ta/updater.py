"""Self-update for the Windows .exe build.

At start-up (and every few hours) it asks GitHub for the latest release. If that release
is newer than this build, it downloads Taskbar-Assistant-windows.zip, unpacks it next to
the temp folder, and hands over to a small batch script that waits for this process to
exit, mirrors the new files over the install folder and starts the new version.
Settings live in %APPDATA%, so they survive. Running from source (or on macOS) it does
nothing: use git pull there.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from . import __version__

REPO = "DJRehab/taskbar-assistant"
ASSET = "Taskbar-Assistant-windows.zip"
EXE = "Taskbar Assistant.exe"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
UA = {"User-Agent": "taskbar-assistant-updater", "Accept": "application/vnd.github+json"}


def can_self_update() -> bool:
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def _ver(tag: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", tag)[:3])


def latest_release():
    """-> (tag, zip download url) if GitHub has a newer release than this build, else None."""
    with urllib.request.urlopen(urllib.request.Request(API, headers=UA), timeout=15) as r:
        rel = json.load(r)
    tag = rel.get("tag_name", "")
    if not tag or rel.get("draft") or rel.get("prerelease") or _ver(tag) <= _ver(__version__):
        return None
    url = next((a["browser_download_url"] for a in rel.get("assets", [])
                if a.get("name") == ASSET), None)
    return (tag, url) if url else None


def download_and_stage(url: str) -> tuple[str, str]:
    """Downloads + unpacks the release. -> (temp folder, folder that holds the new .exe)."""
    tmp = tempfile.mkdtemp(prefix="ta-update-")
    zpath = os.path.join(tmp, ASSET)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, \
            open(zpath, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(os.path.join(tmp, "new"))
    for root, _dirs, files in os.walk(os.path.join(tmp, "new")):
        if EXE in files:
            return tmp, root
    raise RuntimeError("the release zip has no " + EXE)


def apply_and_restart(tmp: str, new_dir: str):
    """Starts the hand-over script. The caller must quit the app right after this."""
    install_dir = os.path.dirname(sys.executable)
    bat = os.path.join(tempfile.gettempdir(), f"ta-update-{os.getpid()}.bat")
    pid = os.getpid()
    with open(bat, "w", encoding="utf-8") as f:
        f.write(f"""@echo off
chcp 65001 >nul
:wait
tasklist /FI "PID eq {pid}" 2>nul | find "{pid}" >nul && (timeout /t 1 /nobreak >nul & goto wait)
robocopy "{new_dir}" "{install_dir}" /MIR /R:10 /W:1 /NFL /NDL /NJH /NJS /NP >nul
start "" "{os.path.join(install_dir, EXE)}"
rmdir /s /q "{tmp}" 2>nul
(goto) 2>nul & del "%~f0"
""")
    flags = 0x08000000 | 0x00000008 | 0x00000200  # no window, detached, new process group
    subprocess.Popen(["cmd.exe", "/c", bat], creationflags=flags, close_fds=True)

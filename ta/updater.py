"""Version check against GitHub Releases (the repo is public, so no login is needed).

Windows .exe: "Update" downloads the release zip and starts the new .exe, which installs
itself over this one (see ta/install.py) and restarts.
macOS .app (built by build_mac.sh): "Update" downloads the release zip and a small shell
script swaps the new .app in for this one once it has quit, then opens it.
From source (run.sh / build_app.sh): "Update" opens the Releases page instead.
"""
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.request
import webbrowser
import zipfile

from . import __version__

REPO = "DJRehab/taskbar-assistant"
PLATFORM = "macos" if sys.platform == "darwin" else "windows"
# versioned name, or (Windows only) the old unversioned one
ASSET = re.compile(rf"^Taskbar-Assistant-(\d+\.\d+\.\d+-)?{PLATFORM}\.zip$")
EXE = "Taskbar Assistant.exe"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{REPO}/releases/latest"
PROFILE_URL = "https://github.com/DJRehab"
UA = {"User-Agent": "taskbar-assistant", "Accept": "application/vnd.github+json"}


def can_self_update() -> bool:
    return sys.platform in ("win32", "darwin") and getattr(sys, "frozen", False)


def _ver(tag: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", tag or "")[:3])


def _ssl_context() -> ssl.SSLContext:
    """Trusts the system's certificates plus certifi's. The macOS .app needs certifi: its
    bundled OpenSSL looks for certificates in the build machine's Python folder, which
    doesn't exist on the user's Mac, so every HTTPS request failed without it."""
    ctx = ssl.create_default_context()
    try:
        import certifi
        ctx.load_verify_locations(certifi.where())
    except Exception:  # noqa: BLE001 - not installed (Windows / source): system store only
        pass
    return ctx


def _open(url, timeout, headers=None):
    headers = {**UA, **(headers or {})}
    token = os.environ.get("TA_GITHUB_TOKEN")  # CI only: avoids the shared runners' rate limit
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(req, timeout=timeout, context=_ssl_context())


def pick_zip(assets: list) -> str | None:
    """This platform's zip among a release's assets, the versioned name first."""
    ok = [a for a in assets if ASSET.match(a.get("name", ""))]
    ok.sort(key=lambda a: not ASSET.match(a["name"]).group(1))
    return ok[0].get("browser_download_url") if ok else None


def newest() -> dict:
    """The latest published release on GitHub: {"tag", "zip"} (zip: this platform's
    download, or None)."""
    with _open(API, 15) as r:
        rel = json.load(r)
    if rel.get("draft") or rel.get("prerelease"):
        return {"tag": "", "zip": None}
    return {"tag": rel.get("tag_name", ""), "zip": pick_zip(rel.get("assets", []))}


def is_newer(tag: str) -> bool:
    return bool(tag) and _ver(tag) > _ver(__version__)


def latest() -> dict | None:
    """The newest release if it's newer than this build: {"tag", "zip"}; else None."""
    rel = newest()
    return rel if is_newer(rel["tag"]) else None


def download_and_run(zip_url: str):
    """Downloads the release and hands over to the new version, which starts once this app
    has quit. Call quit right after."""
    tmp = tempfile.mkdtemp(prefix="ta-update-")
    zpath = os.path.join(tmp, "update.zip")
    with _open(zip_url, 180) as r, open(zpath, "wb") as f:
        while chunk := r.read(1 << 16):
            f.write(chunk)
    new = os.path.join(tmp, "new")
    if sys.platform == "darwin":
        _swap_mac_app(zpath, new, tmp)
        return
    with zipfile.ZipFile(zpath) as z:
        z.extractall(new)
    exe = next((os.path.join(root, EXE) for root, _d, files in os.walk(new) if EXE in files), None)
    if not exe:
        raise RuntimeError("the release zip has no " + EXE)
    subprocess.Popen([exe], cwd=os.path.dirname(exe), close_fds=True,
                     creationflags=0x00000008 | 0x00000200)  # detached, own process group


# Waits for the old app to quit (killing it after ~20 s), swaps the .app bundles with a
# rollback if the second move fails, then opens the new one. $1 pid, $2 new .app,
# $3 installed .app, $4 temp folder.
_MAC_SWAP = """
i=0
while kill -0 "$1" 2>/dev/null; do
  i=$((i+1)); [ $i -gt 70 ] && kill -9 "$1" 2>/dev/null; sleep 0.3
done
xattr -dr com.apple.quarantine "$2" 2>/dev/null
rm -rf "$3.old"
if mv "$3" "$3.old"; then
  if mv "$2" "$3"; then rm -rf "$3.old"; else mv "$3.old" "$3"; fi
fi
open "$3"
rm -rf "$4"
"""


def _swap_mac_app(zpath, new, tmp):
    # this app: .../Taskbar Assistant.app/Contents/MacOS/<exe>
    target = os.path.realpath(os.path.join(os.path.dirname(sys.executable), "..", ".."))
    if not target.endswith(".app"):
        raise RuntimeError("not running from an .app bundle")
    if not os.access(os.path.dirname(target), os.W_OK):
        raise RuntimeError("no write access to " + os.path.dirname(target))
    # ditto, not zipfile: keeps the symlinks and permissions inside the Qt frameworks
    subprocess.run(["ditto", "-x", "-k", zpath, new], check=True, capture_output=True)
    app = next((os.path.join(new, n) for n in os.listdir(new) if n.endswith(".app")), None)
    if not app:
        raise RuntimeError("the release zip has no .app")
    subprocess.Popen(["/bin/sh", "-c", _MAC_SWAP, "sh", str(os.getpid()), app, target, tmp],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def open_url(url):
    webbrowser.open(url)

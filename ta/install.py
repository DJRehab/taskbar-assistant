"""Windows .exe: install / update in place.

Running "Taskbar Assistant.exe" from anywhere else (e.g. a freshly unzipped download)
copies it to %LOCALAPPDATA%\\Programs\\Taskbar Assistant, replacing the version that is
there, closes the old one if it's running, adds a Start menu shortcut and starts the
installed copy. Settings live in %APPDATA%, so they are kept. No Qt in here: this runs
before the UI starts. On macOS / from source it does nothing.
"""
import ctypes
import os
import re
import shutil
import subprocess
import sys
import time

from . import __version__

EXE = "Taskbar Assistant.exe"
INSTALL_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
                           "Programs", "Taskbar Assistant")
VERSION_FILE = "version.txt"
START_MENU = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu",
                          "Programs")
NO_WINDOW = 0x08000000
DETACHED = 0x00000008 | 0x00000200  # detached + new process group


def _ver(s: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", s or "")[:3])


def installed_version():
    try:
        with open(os.path.join(INSTALL_DIR, VERSION_FILE), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def _ask(text) -> bool:
    return ctypes.windll.user32.MessageBoxW(None, text, "Taskbar Assistant", 0x4 | 0x30) == 6


def _stop_running():
    """Closes every other running Taskbar Assistant (the old version)."""
    subprocess.run(["taskkill", "/F", "/FI", f"IMAGENAME eq {EXE}", "/FI", f"PID ne {os.getpid()}"],
                   capture_output=True, creationflags=NO_WINDOW)
    time.sleep(1.0)  # let Windows release the old files


def _retry(fn, tries=20):
    for i in range(tries):
        try:
            return fn()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(0.5)


def _copy_over(src):
    """Copies the new build next to the install folder, then swaps it in."""
    parent = os.path.dirname(INSTALL_DIR)
    os.makedirs(parent, exist_ok=True)
    new, old = INSTALL_DIR + ".new", INSTALL_DIR + ".old"
    for d in (new, old):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(src, new)
    with open(os.path.join(new, VERSION_FILE), "w", encoding="utf-8") as f:
        f.write(__version__)
    if os.path.exists(INSTALL_DIR):
        _retry(lambda: os.replace(INSTALL_DIR, old))
    _retry(lambda: os.replace(new, INSTALL_DIR))
    shutil.rmtree(old, ignore_errors=True)


def _shortcut(lnk, target):
    ps = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}'); "
          f"$s.TargetPath = '{target}'; $s.WorkingDirectory = '{os.path.dirname(target)}'; "
          f"$s.Description = 'Taskbar Assistant'; $s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   capture_output=True, creationflags=NO_WINDOW)


def _shortcuts():
    target = os.path.join(INSTALL_DIR, EXE)
    _shortcut(os.path.join(START_MENU, "Taskbar Assistant.lnk"), target)
    startup = os.path.join(START_MENU, "Startup", "Taskbar Assistant.lnk")
    if os.path.exists(startup):  # it was set to start with Windows: point it at the new copy
        _shortcut(startup, target)


def _launch(args):
    subprocess.Popen([os.path.join(INSTALL_DIR, EXE), *args], cwd=INSTALL_DIR,
                     creationflags=DETACHED, close_fds=True)


def maybe_install() -> bool:
    """True if this process installed / handed over to the installed copy and must exit."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False) or "--portable" in sys.argv:
        return False
    src = os.path.dirname(os.path.abspath(sys.executable))
    if os.path.normcase(src) == os.path.normcase(INSTALL_DIR):
        return False  # we are the installed copy: just run
    old = installed_version()
    if old and _ver(old) > _ver(__version__) and not _ask(
            f"Taskbar Assistant v{old} is installed, which is newer than this download "
            f"(v{__version__}).\n\nReplace it with the older v{__version__}?"):
        _launch([])  # keep the newer one, just start it
        return True
    _stop_running()
    _copy_over(src)
    _shortcuts()
    _launch([f"--installed={old or ''}"])
    return True

"""`<app> --self-test [report-file]`: checks what only breaks in the built app, such as
missing CA certificates or a release without this platform's zip. Exit code 0 = all
passed. The report goes to stdout and, if given, to report-file (a windowed .exe has no
stdout). No Qt and no install step: safe to run on a build machine."""
import sys
import traceback

from . import __version__, updater


def _checks():
    yield "version", lambda: f"{__version__} -> {updater._ver(__version__)}" \
        if len(updater._ver(__version__)) == 3 else _fail("bad version " + __version__)

    rel = {}

    def check_github():
        rel.update(updater.newest())  # HTTPS to api.github.com: fails without certificates
        if not rel["tag"]:
            _fail("no published release found")
        return f'latest release {rel["tag"]} (newer than this build: {updater.is_newer(rel["tag"])})'
    yield "update check", check_github

    def check_zip():
        if not rel.get("zip"):
            _fail(f'release {rel.get("tag")} has no {updater.PLATFORM} zip')
        # first bytes only: proves the download (a redirect to another host) works too
        with updater._open(rel["zip"], 30, {"Range": "bytes=0-3"}) as r:
            head = r.read(4)
        if head != b"PK\x03\x04":
            _fail(f"download is not a zip ({head!r})")
        return rel["zip"].rsplit("/", 1)[-1] + " downloads"
    yield "release download", check_zip


def _info():
    """Reported, not checked: a build machine has no permissions to give."""
    if sys.platform == "darwin":
        try:
            from .mac import missing_permissions
            yield f"permissions missing: {missing_permissions() or 'none'}"
        except Exception as e:  # noqa: BLE001
            yield f"permissions: couldn't check ({type(e).__name__}: {e})"


def _fail(msg):
    raise AssertionError(msg)


def run(args) -> int:
    lines, ok = [f"Taskbar Assistant {__version__} self-test ({sys.platform}, "
                 f"{'built app' if getattr(sys, 'frozen', False) else 'from source'})"], True
    for name, fn in _checks():
        try:
            lines.append(f"PASS {name}: {fn()}")
        except Exception as e:  # noqa: BLE001
            ok = False
            lines.append(f"FAIL {name}: {type(e).__name__}: {e}")
            if not isinstance(e, AssertionError):
                lines.append(traceback.format_exc().rstrip())
    lines += [f"INFO {line}" for line in _info()]
    lines.append("SELF-TEST PASSED" if ok else "SELF-TEST FAILED")
    report = "\n".join(lines) + "\n"
    if sys.stdout:
        sys.stdout.write(report)
        sys.stdout.flush()
    if args:
        with open(args[0], "w", encoding="utf-8") as f:
            f.write(report)
    return 0 if ok else 1

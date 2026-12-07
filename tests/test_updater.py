"""Updater tests, run from source on both platforms:  python -m unittest discover -s tests -v
(The built apps are checked with `--self-test`, see ta/selftest.py.)"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ta import updater  # noqa: E402

MAC = re.compile(r"^Taskbar-Assistant-(\d+\.\d+\.\d+-)?macos\.zip$")
WIN = re.compile(r"^Taskbar-Assistant-(\d+\.\d+\.\d+-)?windows\.zip$")
ASSETS = [{"name": n, "browser_download_url": "https://dl/" + n} for n in (
    "Taskbar-Assistant-windows.zip", "Taskbar-Assistant-9.9.9-windows.zip",
    "Taskbar-Assistant-9.9.9-macos.zip", "notes.txt")]


def fake_release(tag, assets=ASSETS, **extra):
    body = json.dumps({"tag_name": tag, "assets": assets, **extra}).encode()
    return mock.patch.object(updater, "_open", lambda *a, **k: io.BytesIO(body))


class Versions(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(updater._ver("v2.10.3"), (2, 10, 3))
        self.assertEqual(updater._ver(""), ())

    def test_newer(self):
        with mock.patch.object(updater, "__version__", "2.8.0"):
            self.assertTrue(updater.is_newer("v2.8.1"))
            self.assertTrue(updater.is_newer("v2.10.0"))  # numbers, not text
            self.assertFalse(updater.is_newer("v2.8.0"))
            self.assertFalse(updater.is_newer("v2.7.9"))
            self.assertFalse(updater.is_newer(""))


class Assets(unittest.TestCase):
    def test_mac_zip(self):
        with mock.patch.object(updater, "ASSET", MAC):
            self.assertEqual(updater.pick_zip(ASSETS), "https://dl/Taskbar-Assistant-9.9.9-macos.zip")

    def test_windows_prefers_versioned_name(self):
        with mock.patch.object(updater, "ASSET", WIN):
            self.assertEqual(updater.pick_zip(ASSETS), "https://dl/Taskbar-Assistant-9.9.9-windows.zip")

    def test_windows_old_name_still_works(self):
        with mock.patch.object(updater, "ASSET", WIN):
            self.assertEqual(updater.pick_zip(ASSETS[:1]), "https://dl/Taskbar-Assistant-windows.zip")

    def test_no_zip_for_platform(self):
        with mock.patch.object(updater, "ASSET", MAC):
            self.assertIsNone(updater.pick_zip(ASSETS[:2]))

    def test_this_platform_pattern(self):
        self.assertTrue(updater.ASSET.match(f"Taskbar-Assistant-1.2.3-{updater.PLATFORM}.zip"))


class Latest(unittest.TestCase):
    def test_newer_release(self):
        with mock.patch.object(updater, "__version__", "2.8.0"), fake_release("v9.9.9"):
            res = updater.latest()
        self.assertEqual(res["tag"], "v9.9.9")
        self.assertTrue(res["zip"].endswith(f"9.9.9-{updater.PLATFORM}.zip"))

    def test_same_or_older_release(self):
        with mock.patch.object(updater, "__version__", "2.8.0"):
            for tag in ("v2.8.0", "v2.7.0"):
                with fake_release(tag):
                    self.assertIsNone(updater.latest())

    def test_prerelease_ignored(self):
        with mock.patch.object(updater, "__version__", "2.8.0"), fake_release("v9.9.9", prerelease=True):
            self.assertIsNone(updater.latest())


class Certificates(unittest.TestCase):
    def test_context_has_ca_certs(self):
        """The macOS .app bug: no CA certificates -> every HTTPS request failed."""
        self.assertGreater(updater._ssl_context().cert_store_stats()["x509_ca"], 0)


@unittest.skipIf(os.environ.get("TA_OFFLINE"), "TA_OFFLINE is set")
class LiveGitHub(unittest.TestCase):
    def test_latest_release_has_this_platforms_zip(self):
        rel = updater.newest()
        self.assertTrue(rel["tag"])
        self.assertIsNotNone(rel["zip"], f'{rel["tag"]} has no {updater.PLATFORM} zip')


@unittest.skipUnless(sys.platform == "darwin", "macOS only")
class MacSwap(unittest.TestCase):
    def test_swaps_app_after_old_one_quits(self):
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "Apps", "Taskbar Assistant.app")
            os.makedirs(os.path.join(target, "Contents", "MacOS"))
            open(os.path.join(target, "old"), "w").close()
            # a fake release zip holding a new .app
            src = os.path.join(d, "src", "Taskbar Assistant.app")
            os.makedirs(src)
            open(os.path.join(src, "new"), "w").close()
            zpath = os.path.join(d, "update.zip")
            subprocess.run(["ditto", "-c", "-k", "--keepParent", src, zpath], check=True)
            tmp = os.path.join(d, "tmp")
            os.makedirs(tmp)

            old_app = subprocess.Popen(["sleep", "1"])  # stands in for the running app
            script = updater._MAC_SWAP.replace('open "$3"', 'touch "$3.opened"')
            with mock.patch.object(updater, "_MAC_SWAP", script), \
                    mock.patch.object(updater.os, "getpid", lambda: old_app.pid), \
                    mock.patch.object(updater.sys, "executable",
                                      os.path.join(target, "Contents", "MacOS", "x")):
                updater._swap_mac_app(zpath, os.path.join(tmp, "new"), tmp)
            self.assertTrue(os.path.exists(os.path.join(target, "old")), "swapped too early")
            old_app.wait()
            for _ in range(50):
                if os.path.exists(target + ".opened"):
                    break
                time.sleep(0.1)
            self.assertTrue(os.path.exists(os.path.join(target, "new")))
            self.assertFalse(os.path.exists(target + ".old"))
            self.assertTrue(os.path.exists(target + ".opened"))
            self.assertFalse(os.path.exists(tmp))


if __name__ == "__main__":
    unittest.main()

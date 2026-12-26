import io
import json
import unittest
from unittest import mock

from wiwios_manager import backend as b, extras, selfupdate, updater


def release(*names, tag="v0.1.0"):
    return {"tag_name": tag, "assets": [{"name": n, "browser_download_url": "https://x/" + n}
                                        for n in names]}


def pair(package, version="0.1.0"):
    return (f"{package}-{version}.zip", f"{package}-{version}.zip.minisig2")


class ExtrasTests(unittest.TestCase):
    def test_accepts_signed_wiwios_package(self):
        extra = extras.from_release({"description": "d"},
                                    release(*pair("wiwios-system-monitor")))
        self.assertEqual(extra.title, "wiwiOS System Monitor")
        self.assertEqual(extra.release.name, "wiwios-system-monitor")

    def test_rejects_unsigned_foreign_manager_and_wrong_tag(self):
        for data in (release("wiwios-x-0.1.0.zip"), release(*pair("linux")),
                     release(*pair("wiwios-manager")),
                     release(*pair("wiwios-x"), tag="v0.2.0")):
            self.assertIsNone(extras.from_release({}, data))

    def test_discover_skips_excluded_repositories(self):
        asked = []

        def fake(url):
            asked.append(url)
            if "/users/" in url:
                data = [{"name": n} for n in ("wiwiOS", "wiwiosmanager", "monitor")]
            else:
                data = release(*pair("wiwios-system-monitor"))
            return io.BytesIO(json.dumps(data).encode())

        with mock.patch.object(updater, "_open", fake), \
             mock.patch.object(updater, "repository", return_value="org/wiwiosmanager"):
            self.assertEqual([e.package for e in extras.discover()], ["wiwios-system-monitor"])
        self.assertEqual(len(asked), 2)

    def test_helper_refuses_system_packages(self):
        self.assertEqual(selfupdate.main(["x", "a.zip", "a.sig", "linux"]), 4)

    def test_command_passes_package_name(self):
        with mock.patch.object(b.os.path, "exists", return_value=True):
            command = b.Backend().command("install-extra", ["wiwios-x", "/a.zip", "/a.sig"])
        self.assertEqual(command[-3:], ["/a.zip", "/a.sig", "wiwios-x"])


if __name__ == "__main__":
    unittest.main()

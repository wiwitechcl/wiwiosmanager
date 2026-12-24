import ast
import io
import json
import unittest
from pathlib import Path
from unittest import mock

from wiwios_manager import backend as b, i18n, updater
from wiwios_manager.catalog import load_catalog, load_kits

ROOT = Path(__file__).parent.parent / "wiwios_manager"
KITS = ["Network", "Wireless", "Web Security", "Passwords", "Exploitation",
        "Reverse Engineering", "Forensics", "OSINT", "Sniffing", "Hardware", "Privacy",
        "Development", "Reporting"]


class KitTests(unittest.TestCase):
    def test_all_kits_with_valid_packages(self):
        kits = load_kits()
        self.assertEqual([k.name for k in kits], KITS)
        for kit in kits:
            names = [t.package for t in kit.tools]
            b.check_names(names)
            self.assertEqual(len(names), len(set(names)), kit.name)


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.set_language, i18n.language(), False)

    def test_every_literal_has_english(self):
        missing = []
        for path in ROOT.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_"
                        and node.args and isinstance(node.args[0], ast.Constant)):
                    if node.args[0].value not in i18n.EN:
                        missing.append(node.args[0].value)
        self.assertEqual(missing, [])

    def test_switch(self):
        i18n.set_language("en", save=False)
        self.assertEqual(i18n._("Quitar"), "Remove")
        self.assertEqual(load_catalog()[0].name, "Development")
        i18n.set_language("es", save=False)
        self.assertEqual(load_catalog()[0].name, "Desarrollo")


class RemovePreviewTests(unittest.TestCase):
    def test_print_without_nosave(self):
        with mock.patch.object(b.Backend, "_query", return_value="git 1-1\n") as query:
            b.Backend().preview("remove", ["git"])
        args = query.call_args.args[0]
        self.assertNotIn("-Rns", args)
        self.assertIn("--print", args)


class UpdaterTests(unittest.TestCase):
    def test_unconfigured(self):
        with mock.patch.object(updater, "repository", return_value=""):
            self.assertEqual(updater.check("0.2.0")[0], "unconfigured")

    def test_release_zip_asset(self):
        data = {"tag_name": "v0.10.0", "zipball_url": "https://x/src",
                "assets": [{"name": "app.zip", "browser_download_url": "https://x/app.zip"}]}
        with mock.patch.object(updater, "_open",
                               return_value=io.BytesIO(json.dumps(data).encode())):
            release = updater.latest_release("a/b")
        self.assertEqual(release.zip_url, "https://x/app.zip")
        self.assertGreater(updater.version_tuple(release.version),
                           updater.version_tuple("0.2.0"))


if __name__ == "__main__":
    unittest.main()

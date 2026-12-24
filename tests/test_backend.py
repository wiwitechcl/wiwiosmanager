import unittest
from unittest import mock

from wiwios_manager import backend as b
from wiwios_manager.catalog import load_catalog


class ParserTests(unittest.TestCase):
    def test_search(self):
        text = ("extra/git 2.47.1-1 [installed]\n    version control\n"
                "extra/gitg 44-1 (gnome-extra)\n    GUI\n"
                "core/foo 1-1 [installed: 0.9-1]\n    x\n")
        result = b.parse_search(text)
        self.assertEqual([p.name for p in result], ["git", "gitg", "foo"])
        self.assertEqual([p.installed for p in result], [True, False, True])
        self.assertEqual(result[0].description, "version control")

    def test_info(self):
        text = ("Name            : git\nVersion         : 2.47.1-1\n"
                "Description     : the fast\n                  vcs\n"
                "Installed Size  : 30.00 MiB\nInstall Reason  : Explicitly installed\n\n"
                "Name            : zlib\nVersion         : 1.3-1\n"
                "Install Reason  : Installed as a dependency for another package\n")
        git, zlib = b.parse_info(text)
        self.assertEqual(git.description, "the fast vcs")
        self.assertTrue(git.explicit)
        self.assertFalse(zlib.explicit)

    def test_updates(self):
        result = b.parse_updates("git 1-1 -> 2-1\nlinux 1 -> 2 [ignored]\n")
        self.assertEqual([(p.name, p.new_version) for p in result], [("git", "2-1")])


class CommandTests(unittest.TestCase):
    def test_privileged_commands(self):
        self.assertEqual(b.Backend().command("install", ["git"]),
                         [b.PKEXEC, b.PACMAN, "-S", "--needed", "--noconfirm", "--", "git"])
        self.assertEqual(b.Backend().command("upgrade"),
                         [b.PKEXEC, b.PACMAN, "-Syu", "--noconfirm"])

    def test_rejects_bad_input(self):
        for names in (["--root=/tmp"], ["a; rm -rf /"], []):
            with self.assertRaises(b.BackendError):
                b.Backend().command("install", names)

    def test_protected(self):
        with self.assertRaises(b.BackendError):
            b.Backend().command("remove", ["pacman"])

    def test_locked_database(self):
        with mock.patch.object(b.os.path, "exists", return_value=True):
            with self.assertRaises(b.BackendError):
                b.Backend().run("install", ["git"], print)

    def test_streaming_and_cancelled_auth(self):
        lines = []
        with mock.patch.object(b.Backend, "command",
                               return_value=["sh", "-c", "echo hola; exit 126"]), \
             mock.patch.object(b.os.path, "exists", return_value=False):
            with self.assertRaisesRegex(b.BackendError, "cancelada|cancelled"):
                b.Backend().run("install", ["git"], lines.append)
        self.assertIn("hola", lines)


class CatalogTests(unittest.TestCase):
    def test_names_are_valid_and_unique(self):
        names = [t.package for c in load_catalog() for t in c.tools]
        self.assertTrue(names)
        b.check_names(names)
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()

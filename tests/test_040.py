import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from wiwios_manager import backend as b, news, settings, terminal, updater

FEED = b"""<rss version="2.0"><channel>
<item><title>Vieja</title><link>https://archlinux.org/news/a/</link>
<pubDate>Mon, 01 Jun 2026 10:00:00 +0000</pubDate></item>
<item><title>Nueva</title><link>https://archlinux.org/news/b/</link>
<pubDate>Tue, 01 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>Ajena</title><link>https://example.com/</link>
<pubDate>Tue, 01 Dec 2026 10:00:00 +0000</pubDate></item>
</channel></rss>"""


class NewsTests(unittest.TestCase):
    def test_feed_sorted_and_only_official_links(self):
        self.assertEqual([n.title for n in news.parse_feed(FEED)], ["Nueva", "Vieja"])

    def test_last_upgrade(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder, "pacman.log")
            log.write_text(
                "[2026-01-01T10:00:00+0000] [PACMAN] starting full system upgrade\n"
                "[2026-11-02T09:30:00-0300] [PACMAN] starting full system upgrade\n"
                "[2026-12-01T00:00:00+0000] [ALPM] installed x (1-1)\n")
            self.assertEqual(news.last_upgrade(str(log)),
                             datetime(2026, 11, 2, 12, 30, tzinfo=timezone.utc))
            self.assertIsNone(news.last_upgrade(str(log) + ".no"))


class TerminalTests(unittest.TestCase):
    def test_interactive_command(self):
        command = b.Backend().command("install", ["git"])
        args = terminal.pacman_args(command)
        self.assertEqual(args, [b.PACMAN, "-S", "--needed", "--", "git"])
        line = terminal.command_line("kitty", args)
        self.assertEqual(line[-len(args):], args)
        self.assertNotIn("git", terminal.SCRIPT)

    def test_prefers_environment(self):
        with mock.patch.dict(terminal.os.environ, {"TERMINAL": "/usr/bin/foot"}), \
             mock.patch.object(terminal.shutil, "which", return_value="/x"):
            self.assertEqual(terminal.find(), "foot")


class DetailTests(unittest.TestCase):
    def test_fields(self):
        text = ("Name            : git\nDepends On      : curl  expat\n"
                "Optional Deps   : tk: gitk\n                  perl: svn\n\n"
                "Name            : other\n")
        fields = b.parse_fields(text)
        self.assertEqual(fields["Name"], "git")
        self.assertEqual(fields["Optional Deps"], "tk: gitk\nperl: svn")


class SettingsTests(unittest.TestCase):
    def test_keys_are_merged(self):
        with tempfile.TemporaryDirectory() as folder, \
             mock.patch.dict(settings.os.environ, {"XDG_CONFIG_HOME": folder}):
            settings.save("language", "en")
            settings.save("check_updates", False)
            self.assertEqual(settings.load(), {"language": "en", "check_updates": False})


class UpdateCheckTests(unittest.TestCase):
    def test_check_does_not_download(self):
        release = updater.Release("9.0.0", "https://x/a.zip", "https://x/a.sig", "notas")
        with mock.patch.object(updater, "latest_release", return_value=release), \
             mock.patch.object(updater, "repository", return_value="a/b"), \
             mock.patch.object(updater, "download") as download:
            self.assertEqual(updater.check("0.4.0"), ("available", release))
        download.assert_not_called()


if __name__ == "__main__":
    unittest.main()

"""Pruebas contra un pacman real, sobre una raíz temporal. Se omiten si no hay pacman."""

import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from wiwios_manager import backend as b


@unittest.skipUnless(shutil.which("repo-add") and os.path.exists(b.PACMAN), "sin pacman")
class RealPacmanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for name in ("root", "db", "repo", "cache"):
            (base / name).mkdir()
        for name, extra in (("lib", ""), ("app", "depend = lib\n")):
            info = (f"pkgname = {name}\npkgver = 1-1\npkgdesc = prueba {name}\n"
                    f"arch = any\nsize = 1\n{extra}").encode()
            with tarfile.open(base / f"repo/{name}-1-1-any.pkg.tar.gz", "w:gz") as tar:
                member = tarfile.TarInfo(".PKGINFO")
                member.size = len(info)
                tar.addfile(member, io.BytesIO(info))
        subprocess.run(["repo-add", "-q", base / "repo/test.db.tar.gz",
                        *base.glob("repo/*.pkg.tar.gz")], check=True, capture_output=True)
        (base / "pacman.conf").write_text(
            "[options]\nArchitecture = auto\nSigLevel = Never\n"
            f"[test]\nServer = file://{base}/repo\n")
        self.options = ["--config", str(base / "pacman.conf"), "--root", str(base / "root"),
                        "--dbpath", str(base / "db"), "--cachedir", str(base / "cache"),
                        "--logfile", str(base / "log")]
        self.backend = b.Backend()
        self.backend.options = self.options
        (base / "db/sync").mkdir(); shutil.copy(base / "repo/test.db", base / "db/sync/test.db")

    def pacman(self, *args):
        subprocess.run([b.PACMAN, *self.options, "--noconfirm", *args], check=True,
                       capture_output=True)

    @unittest.skipUnless(os.geteuid() == 0, "requiere root para instalar en la raíz temporal")
    def test_install_preview_remove(self):
        self.assertEqual(self.backend.preview("install", ["app"]), ["lib 1-1", "app 1-1"])
        self.pacman("-S", "app")
        self.assertEqual({p.name for p in self.backend.installed()}, {"app", "lib"})
        self.assertEqual(sorted(self.backend.preview("remove", ["app"])), ["app 1-1", "lib 1-1"])
        self.pacman(*self.backend.command("remove", ["app"])[2:])
        self.assertEqual(self.backend.installed_names(), set())

    def test_search_and_available(self):
        self.assertEqual([p.name for p in self.backend.search("prueba")], ["app", "lib"])
        self.assertEqual(self.backend.available_names(), {"app", "lib"})


if __name__ == "__main__":
    unittest.main()

"""Firma y contenido de las actualizaciones. Las pruebas de firma requieren minisign >= 2."""

import os
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from wiwios_manager import selfupdate as s

MINISIGN = os.environ.get("MINISIGN") or shutil.which("minisign") or ""


def is_minisign2():
    if not MINISIGN:
        return False
    out = subprocess.run([MINISIGN, "-v"], capture_output=True, text=True).stdout.split()
    return bool(out) and int(out[-1].split(".")[0]) >= 2


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.zip = str(self.dir / "u.zip")
        with zipfile.ZipFile(self.zip, "w") as archive:
            archive.writestr("wiwios-manager-0.4.0-1-any.pkg.tar.zst", "paquete")
            archive.writestr("../fuera", "x")


class ContentTests(Base):
    def test_extracts_only_expected_package(self):
        out = self.dir / "out"
        out.mkdir()
        target = s.extract_package(self.zip, "0.4.0", str(out))
        self.assertEqual(os.listdir(out), [os.path.basename(target)])
        self.assertFalse((self.dir / "fuera").exists())
        with self.assertRaises(s.Rejected):
            s.extract_package(self.zip, "0.5.0", str(out))

    def test_versions(self):
        self.assertTrue(s.newer("0.10.0", "0.9.0-1"))
        self.assertFalse(s.newer("0.3.0", "0.3.0-1"))

    def test_symlink_rejected(self):
        (self.dir / "link").symlink_to(self.zip)
        with self.assertRaises(OSError):
            s.private_copy(str(self.dir / "link"), str(self.dir / "copy"), 1000)


@unittest.skipUnless(is_minisign2(), "requiere minisign 2")
class SignatureTests(Base):
    def sign(self, comment):
        pub, key = str(self.dir / "t.pub"), str(self.dir / "t.key")
        subprocess.run([MINISIGN, "-G", "-f", "-W", "-p", pub, "-s", key],
                       check=True, capture_output=True)
        subprocess.run([MINISIGN, "-S", "-s", key, "-m", self.zip, "-t", comment],
                       check=True, capture_output=True)
        return pub

    def verify(self, pubkey):
        return s.signed_version(self.zip, self.zip + ".minisig2", pubkey, MINISIGN)

    def test_valid(self):
        self.assertEqual(self.verify(self.sign("wiwios-manager 0.4.0")), "0.4.0")

    def test_tampered(self):
        pub = self.sign("wiwios-manager 0.4.0")
        with open(self.zip, "ab") as handle:
            handle.write(b"x")
        with self.assertRaises(s.Rejected):
            self.verify(pub)

    def test_other_key_and_bad_comment(self):
        self.sign("wiwios-manager 0.4.0")
        with self.assertRaises(s.Rejected):  # firmado con otra clave
            self.verify(s.PUBKEY)
        with self.assertRaises(s.Rejected):
            self.verify(self.sign("otra cosa"))


if __name__ == "__main__":
    unittest.main()

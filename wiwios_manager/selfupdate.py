"""Verifica e instala un paquete wiwiOS firmado. Se ejecuta como root con pkexec.

Uso: selfupdate.py ARCHIVO.zip ARCHIVO.zip.minisig2 [PAQUETE]

Sin PAQUETE se actualiza el propio gestor (wiwios-manager).

Solo usa la biblioteca estándar y no importa el resto de la aplicación. Se copian
los archivos a una carpeta de root ANTES de verificarlos, para que nadie pueda
cambiarlos entre la verificación y la instalación.
"""

import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

PUBKEY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "wiwios.pub")
MINISIGN = "/usr/bin/minisign"
PACMAN = "/usr/bin/pacman"
NAME = "wiwios-manager"
MAX_ZIP = 100 * 1024 * 1024


class Rejected(Exception):
    pass


def private_copy(source, target, limit):
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise Rejected("No es un archivo normal / not a regular file")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Rejected("Archivo demasiado grande / file too large")
    with open(target, "xb") as output:
        output.write(data)


def signed_version(zip_path, sig_path, pubkey=PUBKEY, minisign=MINISIGN, name=NAME):
    """Comprueba la firma y devuelve la versión escrita en el comentario firmado."""
    result = subprocess.run(
        [minisign, "-V", "-Q", "-m", zip_path, "-x", sig_path, "-p", pubkey],
        capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        raise Rejected("FIRMA NO VÁLIDA / INVALID SIGNATURE: " + result.stderr.strip())
    match = re.fullmatch(rf"{re.escape(name)} (\d+\.\d+\.\d+)", result.stdout.strip())
    if not match:
        raise Rejected("Comentario firmado inesperado / unexpected trusted comment")
    return match.group(1)


def newer(candidate, installed):
    def parts(text):
        return tuple(int(n) for n in text.split("-")[0].split("."))
    return parts(candidate) > parts(installed)


def extract_package(zip_path, version, folder, name=NAME):
    """Extrae únicamente el paquete esperado; el resto del zip se ignora."""
    pattern = re.compile(rf"{re.escape(name)}-{re.escape(version)}-\d+-(any|x86_64)\.pkg\.tar\.zst")
    with zipfile.ZipFile(zip_path) as archive:
        members = [m for m in archive.infolist() if pattern.fullmatch(m.filename)]
        if len(members) != 1 or members[0].file_size > MAX_ZIP:
            raise Rejected(f"El zip no contiene el paquete de la versión {version}")
        target = os.path.join(folder, members[0].filename)
        with archive.open(members[0]) as source, open(target, "xb") as output:
            shutil.copyfileobj(source, output)
    return target


def query(*args):
    result = subprocess.run([PACMAN, *args], capture_output=True, text=True,
                            env={"LC_ALL": "C", "PATH": "/usr/bin"})
    if result.returncode != 0:
        raise Rejected(result.stderr.strip())
    return result.stdout.split()


def installed_version(name):
    try:
        return query("-Q", name)[1]
    except Rejected:
        return None


def main(argv):
    if len(argv) not in (3, 4):
        print(__doc__, file=sys.stderr)
        return 2
    expected = argv[3] if len(argv) == 4 else NAME
    try:
        # Solo paquetes propios: una firma válida no puede sustituir paquetes del sistema.
        if not re.fullmatch(r"wiwios-[a-z0-9-]+", expected):
            raise Rejected(f"Paquete no permitido: {expected}")
        installed = installed_version(expected)
        if expected == NAME and installed is None:
            raise Rejected(f"{NAME} no está instalado")
        with tempfile.TemporaryDirectory() as folder:
            zip_path = os.path.join(folder, "update.zip")
            sig_path = zip_path + ".minisig2"
            private_copy(argv[1], zip_path, MAX_ZIP)
            private_copy(argv[2], sig_path, 64 * 1024)
            version = signed_version(zip_path, sig_path, name=expected)
            print(f"Firma correcta / signature OK: {expected} {version}", flush=True)
            if installed and not newer(version, installed):
                raise Rejected(f"{version} no es más nueva que {installed}")
            package = extract_package(zip_path, version, folder, expected)
            name, package_version = query("-Qp", package)[:2]
            if name != expected or package_version.rsplit("-", 1)[0] != version:
                raise Rejected("El paquete no coincide con la versión firmada")
            return subprocess.run([PACMAN, "-U", "--noconfirm", "--", package]).returncode
    except (Rejected, OSError, zipfile.BadZipFile) as error:
        print(f"Actualización rechazada / update rejected: {error}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main(sys.argv))

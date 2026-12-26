"""Capa sobre pacman. Sin dependencias de GTK para poder probarla aparte.

Las consultas se ejecutan como usuario normal. Solo las operaciones que
modifican el sistema pasan por pkexec (PolicyKit).
"""

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import extras, news
from .i18n import _

PACMAN = "/usr/bin/pacman"
PACCACHE = "/usr/bin/paccache"
PKEXEC = "/usr/bin/pkexec"
PACMAN_CONF = "/usr/bin/pacman-conf"
SELFUPDATE = "/usr/lib/wiwios-manager/wiwios_manager/selfupdate.py"
BLACKARCH_SCRIPT = str(Path(__file__).parent / "data/enable-blackarch.sh")
DB_LOCK = "/var/lib/pacman/db.lck"

# Quitar cualquiera de estos puede dejar el sistema sin arrancar.
PROTECTED = frozenset({
    "base", "bash", "coreutils", "filesystem", "glibc", "linux", "linux-lts",
    "linux-zen", "linux-hardened", "linux-firmware", "pacman", "polkit",
    "sudo", "systemd", "util-linux", "mkinitcpio", "grub", "hyprland",
})

_PKG_NAME = re.compile(r"^[A-Za-z0-9@_+][A-Za-z0-9@._+-]*$")
_SEARCH_HEAD = re.compile(r"^([^/\s]+)/(\S+)\s+(\S+)(.*)$")


class BackendError(Exception):
    pass


class OperationFailed(BackendError):
    """pacman terminó con error; puede reintentarse en una terminal."""


@dataclass
class Package:
    name: str
    version: str = ""
    description: str = ""
    repo: str = ""
    installed: bool = False
    new_version: str = ""
    explicit: bool = False
    size: str = ""


def check_names(names):
    """Rechaza cualquier cosa que no sea un nombre de paquete (p. ej. opciones)."""
    names = list(names)
    if not names:
        raise BackendError(_("No se indicó ningún paquete."))
    for name in names:
        if not _PKG_NAME.match(name):
            raise BackendError(_("Nombre de paquete no válido: {name}", name=repr(name)))
    return names


def parse_search(text):
    packages = []
    for line in text.splitlines():
        if line.startswith("    "):
            if packages:
                packages[-1].description = (packages[-1].description + " " + line.strip()).strip()
            continue
        match = _SEARCH_HEAD.match(line)
        if match:
            repo, name, version, rest = match.groups()
            packages.append(Package(name, version, repo=repo,
                                    installed="[installed" in rest))
    return packages


def parse_info(text):
    """Interpreta la salida de `pacman -Qi` (con LC_ALL=C)."""
    packages = []
    for block in text.split("\n\n"):
        fields, key = {}, None
        for line in block.splitlines():
            if not line.startswith(" ") and " : " in line:
                key, value = line.split(" : ", 1)
                key = key.strip()
                fields[key] = value.strip()
            elif key:
                fields[key] += " " + line.strip()
        if "Name" in fields:
            packages.append(Package(
                fields["Name"], fields.get("Version", ""),
                fields.get("Description", ""), installed=True,
                explicit=fields.get("Install Reason", "").startswith("Explicitly"),
                size=fields.get("Installed Size", ""),
            ))
    return packages


def parse_fields(text):
    """Primer bloque de `pacman -Si/-Qi` como diccionario."""
    fields, key = {}, None
    for line in text.strip().split("\n\n")[0].splitlines():
        if not line.startswith(" ") and " : " in line:
            key, value = line.split(" : ", 1)
            key = key.strip()
            fields[key] = value.strip()
        elif key:
            joiner = "\n" if key == "Optional Deps" else " "
            fields[key] += joiner + line.strip()
    return fields


def parse_updates(text):
    packages = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[2] == "->" and "[ignored]" not in line:
            packages.append(Package(parts[0], parts[1], installed=True,
                                    new_version=parts[3]))
    return packages


class Backend:
    demo = False
    options = []  # opciones extra para las consultas (lo usan las pruebas)

    # -- consultas (sin privilegios) -------------------------------------

    def _query(self, args, ok=(0,)):
        env = dict(os.environ, LC_ALL="C")
        if args[0] == PACMAN:
            args = [PACMAN, *self.options, *args[1:]]
        try:
            result = subprocess.run(args, capture_output=True, text=True,
                                    errors="replace", env=env, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise BackendError(_("No se pudo ejecutar {cmd}: {error}", cmd=args[0],
                                 error=error)) from error
        if result.returncode not in ok:
            raise BackendError(result.stderr.strip() or _("{cmd} falló", cmd=args[0]))
        return result.stdout

    def search(self, term):
        words = [re.escape(word) for word in term.split()]
        if not words:
            return []
        # pacman devuelve 1 cuando no hay resultados.
        return parse_search(self._query([PACMAN, "-Ss", "--color", "never", "--", *words],
                                        ok=(0, 1)))

    def installed(self):
        return parse_info(self._query([PACMAN, "-Qi"]))

    def installed_names(self):
        return set(self._query([PACMAN, "-Qq"], ok=(0, 1)).split())

    def available_names(self):
        return set(self._query([PACMAN, "-Slq"]).split())

    def details(self, name):
        check_names([name])
        flag = "-Qi" if name in self.installed_names() else "-Si"
        return parse_fields(self._query([PACMAN, flag, "--", name]))

    def extras(self):
        return extras.discover()

    def versions(self):
        """{paquete: versión} de todo lo instalado."""
        out = self._query([PACMAN, "-Q"], ok=(0, 1))
        return dict(line.split(None, 1) for line in out.splitlines() if " " in line)

    def news(self):
        """(noticias, fecha de la última actualización)."""
        return news.fetch(), news.last_upgrade()

    def blackarch_enabled(self):
        return "blackarch" in self._query([PACMAN_CONF, "--repo-list"]).split()

    def updates(self):
        # checkupdates (pacman-contrib) sincroniza una copia temporal de la base
        # de datos. Nunca hacemos `pacman -Sy` solo: provoca actualizaciones parciales.
        tool = shutil.which("checkupdates")
        if tool:
            return parse_updates(self._query([tool, "--nocolor"], ok=(0, 2)))
        return parse_updates(self._query([PACMAN, "-Qu"], ok=(0, 1)))

    def orphans(self):
        return self._query([PACMAN, "-Qdtq"], ok=(0, 1)).split()

    def preview(self, action, names):
        """Lista de paquetes que realmente se verían afectados."""
        names = check_names(names)
        # Ojo: pacman no admite --nosave (-n) junto con --print. La lista de
        # paquetes es la misma; -n solo se usa al ejecutar de verdad.
        flags = ["-S", "--needed"] if action == "install" else ["-R", "-s"]
        out = self._query([PACMAN, *flags, "--print", "--print-format",
                           "%n %v", "--", *names])
        return [line for line in out.splitlines() if line and not line.startswith("::")]

    # -- operaciones con privilegios -------------------------------------

    def command(self, action, names=()):
        if action == "install":
            args = [PACMAN, "-S", "--needed", "--noconfirm", "--", *check_names(names)]
        elif action == "remove":
            blocked = sorted(PROTECTED.intersection(names))
            if blocked:
                raise BackendError(_("Paquetes protegidos del sistema: {names}",
                                     names=", ".join(blocked)))
            args = [PACMAN, "-Rns", "--noconfirm", "--", *check_names(names)]
        elif action == "upgrade":
            args = [PACMAN, "-Syu", "--noconfirm"]
        elif action == "self-update":
            # Solo el script instalado (propiedad de root), nunca uno del usuario.
            if not os.path.exists(SELFUPDATE):
                raise BackendError(_("Instala la aplicación con makepkg para poder actualizarla."))
            args = ["/usr/bin/python3", "-I", SELFUPDATE, *names]
        elif action == "install-extra":
            if not os.path.exists(SELFUPDATE):
                raise BackendError(_("Instala la aplicación con makepkg para poder actualizarla."))
            package, archive, signature = names
            args = ["/usr/bin/python3", "-I", SELFUPDATE, archive, signature, package]
        elif action == "enable-blackarch":
            args = ["/bin/sh", BLACKARCH_SCRIPT]
        elif action == "clean-cache":
            if not os.path.exists(PACCACHE):
                raise BackendError(_("Falta paccache. Instala el paquete pacman-contrib."))
            args = [PACCACHE, "-rk2"]
        else:
            raise BackendError(f"Acción desconocida: {action}")
        return [PKEXEC, *args]

    def run(self, action, names, on_line):
        """Ejecuta una operación y entrega la salida línea a línea."""
        if action != "clean-cache" and os.path.exists(DB_LOCK):
            raise BackendError(_(
                "La base de datos de pacman está bloqueada. Cierra cualquier otro "
                "gestor de paquetes. Si no hay ninguno, revisa {path}.", path=DB_LOCK))
        args = self.command(action, names)
        on_line("$ " + " ".join(args))
        try:
            process = subprocess.Popen(args, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, errors="replace")
        except OSError as error:
            raise BackendError(_("No se pudo iniciar pkexec: {error}", error=error)) from error
        with process:
            for line in process.stdout:
                on_line(line.rstrip("\n"))
        if process.returncode == 126:
            raise BackendError(_("Autenticación cancelada."))
        if process.returncode == 127:
            raise BackendError(_("PolicyKit denegó la autorización. Comprueba que haya "
                                 "un agente activo (p. ej. hyprpolkitagent)."))
        if process.returncode == 3 and action == "enable-blackarch":
            raise BackendError(_("strap.sh cambió y no coincide con la versión revisada. "
                                 "Consulta el README."))
        if process.returncode == 4 and action in ("self-update", "install-extra"):
            raise BackendError(_("Actualización rechazada. Revisa el registro."))
        if process.returncode != 0:
            raise OperationFailed(_("La operación falló (código {code}). Revisa el registro.",
                                 code=process.returncode))


class DemoBackend(Backend):
    """Datos ficticios para probar la interfaz sin tocar el sistema."""

    demo = True

    def __init__(self):
        sample = [
            ("base", "3-2", "Minimal package set to define a basic Arch Linux installation", True),
            ("firefox", "134.0-1", "Fast, Private & Safe Web Browser", True),
            ("git", "2.47.1-1", "The fast distributed version control system", True),
            ("hyprland", "0.46.2-1", "A highly customizable dynamic tiling Wayland compositor", True),
            ("kitty", "0.38.1-1", "A modern, hackable, featureful, OpenGL-based terminal", True),
            ("neovim", "0.10.3-1", "Fork of Vim aiming to improve user experience", True),
            ("btop", "1.4.0-1", "A monitor of system resources", False),
            ("gimp", "2.10.38-2", "GNU Image Manipulation Program", False),
            ("vlc", "3.0.21-5", "Free and open source cross-platform multimedia player", False),
        ]
        self._packages = {
            name: Package(name, version, desc, "extra", installed, explicit=installed,
                          size="12.40 MiB" if installed else "")
            for name, version, desc, installed in sample
        }
        self._blackarch = False
        self._pending = {"firefox": "134.0.1-1", "git": "2.48.0-1", "kitty": "0.39.0-1"}

    def search(self, term):
        words = term.lower().split()
        return [p for p in self._packages.values()
                if words and all(w in (p.name + " " + p.description).lower() for w in words)]

    def installed(self):
        return [p for p in self._packages.values() if p.installed]

    def installed_names(self):
        return {p.name for p in self.installed()}

    def available_names(self):
        from .catalog import load_catalog, load_kits
        return set(self._packages) | {
            t.package for c in load_catalog() + load_kits() for t in c.tools
            if t.source != "blackarch" or self._blackarch}

    def blackarch_enabled(self):
        return self._blackarch

    def extras(self):
        from .updater import Release
        return [extras.Extra(
            "wiwios-system-monitor", "wiwiOS System Monitor",
            "Ejemplo: monitor de recursos del sistema", "https://github.com/wiwitechcl",
            Release("0.1.0", "https://x/a.zip", "https://x/a.sig", "Primera versión",
                    "wiwios-system-monitor"))]

    def versions(self):
        return {p.name: p.version for p in self.installed()}

    def details(self, name):
        check_names([name])
        package = self._packages.get(name) or Package(name, "1.0-1")
        return {"Name": name, "Version": package.version, "Repository": "extra",
                "Description": package.description, "URL": "https://archlinux.org/packages/",
                "Depends On": "glibc  curl", "Required By": "None"}

    def news(self):
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc)
        items = [news.News("Ejemplo: paquete que requiere intervención manual", now,
                           "https://archlinux.org/news/"),
                 news.News("Ejemplo: noticia anterior", now - timedelta(days=40),
                           "https://archlinux.org/news/")]
        return items, now - timedelta(days=7)

    def updates(self):
        return [Package(n, self._packages[n].version, installed=True, new_version=v)
                for n, v in self._pending.items() if self._packages[n].installed]

    def orphans(self):
        return []

    def preview(self, action, names):
        return [f"{name} (demo)" for name in check_names(names)]

    def run(self, action, names, on_line):
        self.command_check(action, names)
        on_line(_("Modo demostración: no se modifica el sistema."))
        if action == "install-extra":
            self._packages[names[0]] = Package(names[0], "0.1.0-1", installed=True)
        if action not in ("install", "remove"):
            names = []
        for name in names:
            package = self._packages.setdefault(name, Package(name, "1.0-1", repo="extra"))
            package.installed = action == "install"
        if action == "enable-blackarch":
            self._blackarch = True
        if action == "upgrade":
            for name, version in self._pending.items():
                self._packages[name].version = version
            self._pending = {}

    def command_check(self, action, names):
        if action in ("install", "remove", "upgrade"):
            self.command(action, names)  # aplica las mismas validaciones

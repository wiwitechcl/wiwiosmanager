"""Actualización de la aplicación desde releases de GitHub.

Aquí solo se consulta y descarga (como usuario normal). La verificación de la
firma y la instalación ocurren como root en selfupdate.py.

Cada release debe llevar wiwios-manager-X.Y.Z.zip y su .zip.minisig2 (ver
release.sh). El repositorio se puede cambiar en /etc/wiwios-manager/updater.json
con el formato {"repo": "owner/repo"}.
"""

import json
import os
import re
import shutil
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

GITHUB_REPO = "wiwitechcl/wiwiosmanager"
CONFIG = Path("/etc/wiwios-manager/updater.json")  # solo lo puede escribir root
API = "https://api.github.com/repos/{repo}/releases/latest"


class UpdateError(Exception):
    pass


@dataclass
class Release:
    version: str
    zip_url: str
    sig_url: str
    notes: str = ""
    name: str = ""


def repository():
    try:
        repo = json.loads(CONFIG.read_text(encoding="utf-8"))["repo"]
    except (OSError, ValueError, KeyError, TypeError):
        repo = GITHUB_REPO
    return repo if re.fullmatch(r"[\w.-]+/[\w.-]+", repo or "") else ""


def version_tuple(text):
    return tuple(int(n) for n in re.findall(r"\d+", text)[:3])


def _open(url):
    if not url.startswith("https://"):
        raise UpdateError("URL sin HTTPS")
    request = urllib.request.Request(url, headers={"User-Agent": "wiwios-manager"})
    return urllib.request.urlopen(request, timeout=30)


def latest_release(repo):
    try:
        with _open(API.format(repo=repo)) as response:
            data = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:  # repositorio sin releases publicados
            return None
        raise
    version = data["tag_name"].lstrip("v")
    assets = {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}
    name = f"wiwios-manager-{version}.zip"
    # Sin firma no hay actualización; el .zip de código fuente no sirve.
    return Release(version, assets.get(name, ""), assets.get(name + ".minisig2", ""),
                   data.get("body") or "")


def _fetch(url, target):
    partial = target.with_name(target.name + ".part")
    with _open(url) as response, partial.open("wb") as output:
        shutil.copyfileobj(response, output)
    partial.replace(target)


def download(release):
    """Descarga el .zip y su firma; devuelve ambas rutas."""
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "wiwios-manager"
    cache.mkdir(parents=True, exist_ok=True)
    version = ".".join(map(str, version_tuple(release.version)))
    target = cache / f"{release.name or 'update'}-{version}.zip"
    signature = target.with_name(target.name + ".minisig2")
    _fetch(release.zip_url, target)
    _fetch(release.sig_url, signature)
    return target, signature


def check(current_version):
    """Consulta sin descargar. Devuelve (estado, release).

    Estado: unconfigured | no-release | current | unsigned | available.
    """
    repo = repository()
    if not repo:
        return "unconfigured", None
    release = latest_release(repo)
    if release is None:
        return "no-release", None
    if version_tuple(release.version) <= version_tuple(current_version):
        return "current", release
    if not (release.zip_url and release.sig_url):
        return "unsigned", release
    return "available", release

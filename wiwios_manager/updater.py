"""ESQUELETO: actualización de la aplicación desde releases de GitHub.

Flujo: consultar el último release -> descargar su .zip completo -> instalar.

El repositorio se puede cambiar en /etc/wiwios-manager/updater.json con el
formato {"repo": "owner/repo"}.

Pendiente:
  1. Verificar la firma minisign del .zip ANTES de instalar (falta la clave pública).
  2. Implementar install(): extraer de forma segura y reemplazar la app con pkexec
     (o construir el paquete con makepkg e instalarlo con pacman -U).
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
    # El .zip adjunto al release; si no hay, el del código fuente.
    zips = [a["browser_download_url"] for a in data.get("assets", [])
            if a["name"].endswith(".zip")]
    return Release(data["tag_name"].lstrip("v"), zips[0] if zips else data["zipball_url"])


def download(release):
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "wiwios-manager"
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"update-{'.'.join(map(str, version_tuple(release.version)))}.zip"
    partial = target.with_suffix(".part")
    with _open(release.zip_url) as response, partial.open("wb") as output:
        shutil.copyfileobj(response, output)
    partial.replace(target)
    return target


def install(zip_path):
    raise NotImplementedError("TODO: verificar e instalar " + str(zip_path))


def check(current_version):
    """Devuelve (estado, release, ruta). Estado: unconfigured | no-release | current | downloaded."""
    repo = repository()
    if not repo:
        return "unconfigured", None, None
    release = latest_release(repo)
    if release is None:
        return "no-release", None, None
    if version_tuple(release.version) <= version_tuple(current_version):
        return "current", release, None
    return "downloaded", release, download(release)

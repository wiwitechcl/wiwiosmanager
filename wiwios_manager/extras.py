"""wiwiOS Extras: otras aplicaciones publicadas en la organización de GitHub.

Una app aparece si su último release (etiqueta vX.Y.Z) trae
<paquete>-X.Y.Z.zip y <paquete>-X.Y.Z.zip.minisig2, con <paquete> empezando
por "wiwios-". La firma se verifica al instalar (selfupdate.py).
"""

import json
import re
import urllib.error
from dataclasses import dataclass

from . import updater
from .i18n import _

EXCLUDED = {"wiwios", "wiwiosmanager", "wiwios-manager"}
REPOS = "https://api.github.com/users/{owner}/repos?per_page=100&sort=updated"
ASSET = re.compile(r"(wiwios-[a-z0-9-]+)-(\d+\.\d+\.\d+)\.zip")


@dataclass
class Extra:
    package: str
    title: str
    description: str
    url: str
    release: updater.Release


def title_for(package):
    words = package.removeprefix("wiwios-").replace("-", " ")
    return "wiwiOS " + words.title()


def from_release(repo, data):
    """Construye un Extra a partir del repositorio y su último release, o None."""
    version = data.get("tag_name", "").removeprefix("v")
    assets = {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}
    for name, url in assets.items():
        match = ASSET.fullmatch(name)
        if not match or match.group(2) != version:
            continue
        package = match.group(1)
        signature = assets.get(name + ".minisig2")
        if package in EXCLUDED or not signature:
            continue
        release = updater.Release(version, url, signature, data.get("body") or "", package)
        return Extra(package, title_for(package), repo.get("description") or "",
                     repo.get("html_url") or "", release)
    return None


def _json(url):
    with updater._open(url) as response:
        return json.load(response)


def discover():
    repo_name = updater.repository()
    if not repo_name:
        return []
    owner = repo_name.split("/")[0]
    found = []
    try:
        for repo in _json(REPOS.format(owner=owner)):
            if repo["name"].lower() in EXCLUDED or repo.get("archived"):
                continue
            try:
                data = _json(updater.API.format(repo=f"{owner}/{repo['name']}"))
            except urllib.error.HTTPError as error:
                if error.code == 404:  # sin releases
                    continue
                raise
            extra = from_release(repo, data)
            if extra:
                found.append(extra)
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise OSError(_("GitHub limitó las consultas. Prueba de nuevo más tarde.")) from error
        raise
    return sorted(found, key=lambda e: e.title)

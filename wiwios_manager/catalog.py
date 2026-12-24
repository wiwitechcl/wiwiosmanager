"""Carga del catálogo y de los kits (JSON).

Se usa el primer archivo que exista y sea válido:
  1. ~/.config/wiwios-manager/<archivo>   (usuario)
  2. /etc/wiwios-manager/<archivo>        (distribución / administrador)
  3. data/<archivo>                       (incluido con la app)
"""

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from .i18n import language

DATA_DIR = Path(__file__).parent / "data"


@dataclass
class Tool:
    package: str
    name: str
    description: str
    source: str = "arch"


@dataclass
class Category:
    id: str
    name: str
    icon: str
    tools: list
    description: str = ""


def _text(entry, key, default=""):
    """Campo traducido (p. ej. description_en), o el original en español."""
    return entry.get(f"{key}_{language()}") or entry.get(key, default)


def parse_catalog(data):
    return [
        Category(c["id"], _text(c, "name"), c.get("icon", "application-x-executable-symbolic"),
                 [Tool(t["package"], _text(t, "name", t["package"]), _text(t, "description"),
                       t.get("source", "arch")) for t in c["tools"]],
                 _text(c, "description"))
        for c in data["categories"]
    ]


def config_paths(filename):
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return [config / "wiwios-manager" / filename,
            Path("/etc/wiwios-manager") / filename,
            DATA_DIR / filename]


def load_catalog(filename="catalog.json"):
    for path in config_paths(filename):
        if not path.is_file():
            continue
        try:
            return parse_catalog(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Catálogo ignorado ({path}): {error}", file=sys.stderr)
    return []


def load_kits():
    return load_catalog("kits.json")

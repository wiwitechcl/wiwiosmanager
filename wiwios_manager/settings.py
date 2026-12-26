"""Ajustes del usuario en ~/.config/wiwios-manager/settings.json."""

import json
import os
from pathlib import Path


def path():
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return config / "wiwios-manager/settings.json"


def load():
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(key, value):
    data = load()
    data[key] = value
    try:
        path().parent.mkdir(parents=True, exist_ok=True)
        path().write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass  # el cambio vale para esta sesión

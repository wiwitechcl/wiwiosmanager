"""Abre la interfaz en modo demostración y recorre las pantallas. Requiere display."""

import os
import sys
import tempfile
import traceback

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from wiwios_manager.app import Application  # noqa: E402
from wiwios_manager.window import PAGES  # noqa: E402
from gi.repository import GLib  # noqa: E402

errors = []
sys.excepthook = lambda *info: (errors.append(info), traceback.print_exception(*info))

app = Application(demo=True)


def window():
    return next(w for w in app.get_windows() if type(w).__name__ == "MainWindow")


steps = [lambda p=page: window().show_page(p) for page, *_rest in PAGES]
steps += [
    lambda: window().show_details("git"),
    lambda: window().confirm("upgrade", []),
    lambda: window().offer_terminal("install", ["git"]),
    lambda: window().show_update_banner("9.9.9"),
    lambda: window().language_drop.set_selected(1),
    lambda: window().show_page("kits"),
]


def step():
    if not steps:
        app.quit()
        return False
    try:
        steps.pop(0)()
    except Exception:
        sys.excepthook(*sys.exc_info())
    return True


GLib.timeout_add(700, step)
app.run([])
sys.exit(1 if errors or steps else 0)

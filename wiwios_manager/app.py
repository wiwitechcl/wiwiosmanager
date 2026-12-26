import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from . import APP_ID, APP_NAME  # noqa: E402
from .backend import Backend, DemoBackend  # noqa: E402
from .catalog import DATA_DIR  # noqa: E402
from .window import MainWindow  # noqa: E402


class Application(Adw.Application):
    def __init__(self, demo=False):
        flags = Gio.ApplicationFlags.NON_UNIQUE if demo else Gio.ApplicationFlags.DEFAULT_FLAGS
        super().__init__(application_id=APP_ID, flags=flags)
        self.backend = DemoBackend() if demo else Backend()
        self.update_checked = False
        self.available_update = None
        self.restart_requested = False

    def restart(self):
        self.restart_requested = True
        self.quit()

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.get_style_manager().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        css = Gtk.CssProvider()
        css.load_from_path(str(DATA_DIR / "style.css"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(DATA_DIR))

        for name, keys, callback in (
            ("quit", ["<Primary>q"], lambda *_: self._quit()),
            ("search", ["<Primary>f"], lambda *_: self.props.active_window.show_page("search")),
            ("refresh", ["<Primary>r", "F5"], lambda *_: self.props.active_window.refresh()),
        ):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", callback)
            self.add_action(action)
            self.set_accels_for_action(f"app.{name}", keys)

    def do_activate(self):
        window = self.props.active_window or MainWindow(self, self.backend)
        window.present()

    def rebuild_window(self, old):
        """Vuelve a crear la ventana (cambio de idioma) conservando el registro."""
        new = MainWindow(self, self.backend, log_text=old.log_text(),
                         page=old.stack.get_visible_child_name())
        new.set_default_size(old.get_width(), old.get_height())
        new.present()
        old.destroy()

    def _quit(self):
        window = self.props.active_window
        if window:
            window.close()  # respeta el bloqueo durante una operación


def main(argv):
    demo = "--demo" in argv
    argv = [a for a in argv if a != "--demo"]
    Gtk.Window.set_default_icon_name("wiwios-manager")
    from gi.repository import GLib
    GLib.set_prgname(APP_ID)
    GLib.set_application_name(APP_NAME)
    app = Application(demo)
    status = app.run(argv)
    if app.restart_requested:
        # Solo tras actualizar la versión instalada.
        os.execv("/usr/bin/wiwios-manager", ["wiwios-manager"])
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv))

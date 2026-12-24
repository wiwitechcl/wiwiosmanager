import threading

from gi.repository import Adw, Gio, GLib, GObject, Gtk, Pango

from . import APP_NAME, VERSION
from . import updater
from .backend import PROTECTED, Package
from .catalog import DATA_DIR, load_catalog, load_kits
from .i18n import LANGUAGES, _, language, set_language

PAGES = [
    ("home", "Inicio", "go-home-symbolic"),
    ("catalog", "Catálogo", "view-grid-symbolic"),
    ("kits", "Kits Ciberseguridad", "security-high-symbolic"),
    ("search", "Buscar", "system-search-symbolic"),
    ("installed", "Instalados", "drive-harddisk-symbolic"),
    ("updates", "Actualizaciones", "software-update-available-symbolic"),
    ("maintenance", "Mantenimiento", "applications-utilities-symbolic"),
    ("log", "Registro", "utilities-terminal-symbolic"),
    ("settings", "Ajustes", "emblem-system-symbolic"),
]


def in_thread(work, done):
    """Ejecuta `work` en segundo plano y entrega (resultado, error) a la interfaz."""
    def target():
        try:
            result, error = work(), None
        except Exception as exc:  # se muestra al usuario
            result, error = None, exc
        GLib.idle_add(lambda: done(result, error) and False)
    threading.Thread(target=target, daemon=True).start()


def header_bar(**props):
    """HeaderBar sin el icono de ventana: el logo ya está en la barra lateral."""
    header = Adw.HeaderBar(**props)
    layout = Gtk.Settings.get_default().props.gtk_decoration_layout or ":"
    header.set_decoration_layout(":".join(
        ",".join(item for item in side.split(",") if item not in ("icon", "menu"))
        for side in layout.split(":")))
    return header


def label(text="", *classes, **props):
    widget = Gtk.Label(label=text, xalign=0, **props)
    for css in classes:
        widget.add_css_class(css)
    return widget


class Item(GObject.Object):
    def __init__(self, package, title=None):
        super().__init__()
        self.package = package
        self.title = title or package.name
        self.haystack = f"{self.title} {package.name} {package.description}".lower()


class PackageList(Gtk.Stack):
    """Lista virtualizada: fluida incluso con miles de paquetes."""

    def __init__(self, window, empty_icon, empty_title):
        super().__init__(vexpand=True)
        self.window = window
        self.query = ""
        self.store = Gio.ListStore(item_type=Item)
        self.filter = Gtk.CustomFilter.new(lambda item: self.query in item.haystack)
        self.model = Gtk.FilterListModel(model=self.store, filter=self.filter)

        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._setup)
        factory.connect("bind", self._bind)
        view = Gtk.ListView(model=Gtk.NoSelection(model=self.model), factory=factory)
        scroll = Gtk.ScrolledWindow(child=Adw.ClampScrollable(child=view, maximum_size=900))
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self.empty = Adw.StatusPage(icon_name=empty_icon, title=empty_title)
        spinner = Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER,
                              valign=Gtk.Align.CENTER, width_request=36, height_request=36)
        self.add_named(scroll, "list")
        self.add_named(self.empty, "empty")
        self.add_named(spinner, "loading")
        self.set_visible_child_name("empty")

    def loading(self):
        self.set_visible_child_name("loading")

    def fill(self, items):
        self.store.splice(0, self.store.get_n_items(), items)
        self._update()

    def set_query(self, text):
        self.query = text.strip().lower()
        self.filter.changed(Gtk.FilterChange.DIFFERENT)
        self._update()

    def _update(self):
        self.set_visible_child_name("list" if self.model.get_n_items() else "empty")

    def _setup(self, _factory, list_item):
        card = Gtk.Box(spacing=14, margin_start=18, margin_end=18)
        card.add_css_class("package-card")
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True)
        head = Gtk.Box(spacing=8)
        card.title = label("", "package-name", ellipsize=Pango.EllipsizeMode.END)
        card.chip = label("", "chip")
        card.version = label("", "dim-label", "caption", ellipsize=Pango.EllipsizeMode.END)
        for widget in (card.title, card.chip, card.version):
            head.append(widget)
        card.description = label("", "dim-label", wrap=True, lines=2,
                                 ellipsize=Pango.EllipsizeMode.END)
        text.append(head)
        text.append(card.description)
        card.button = Gtk.Button(valign=Gtk.Align.CENTER)
        card.button.connect("clicked", lambda button: self.window.confirm(*button.request))
        card.append(text)
        card.append(card.button)
        list_item.set_child(card)

    def _bind(self, _factory, list_item):
        card, item = list_item.get_child(), list_item.get_item()
        package = item.package
        card.title.set_label(item.title)
        card.description.set_label(package.description or _("Sin descripción"))

        if package.new_version:
            version = f"{package.version} → {package.new_version}"
        else:
            version = "  ·  ".join(filter(None, [package.version, package.size]))
        card.version.set_label(version)

        chip = _("instalado") if package.installed else package.repo
        card.chip.set_label(chip)
        card.chip.set_visible(bool(chip) and not package.new_version)

        button = card.button
        for css in ("suggested-action", "destructive-action"):
            button.remove_css_class(css)
        button.set_sensitive(True)
        button.set_visible(not package.new_version)  # se actualiza todo a la vez
        if package.repo in ("unavailable", "needs-blackarch"):
            card.chip.set_visible(False)
            button.set_label(_("No disponible") if package.repo == "unavailable"
                             else _("Requiere BlackArch"))
            button.set_sensitive(False)
        elif package.installed and package.name in PROTECTED:
            button.set_label(_("Protegido"))
            button.set_sensitive(False)
        elif package.installed:
            button.set_label(_("Quitar"))
            button.add_css_class("destructive-action")
            button.request = ("remove", [package.name])
        else:
            button.set_label(_("Instalar"))
            button.add_css_class("suggested-action")
            button.request = ("install", [package.name])


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app, backend, log_text="", page="home"):
        super().__init__(application=app, title=APP_NAME,
                         default_width=1100, default_height=720)
        self.set_size_request(360, 400)  # Hyprland puede dejar la ventana muy estrecha
        self.backend = backend
        self.catalog = load_catalog()
        self.kits = load_kits()
        self.kit = self.kits[0] if self.kits else None
        self.blackarch = False
        self.busy = False
        self.updating_app = False
        self.orphan_names = []
        self.installed_set, self.available_set = set(), set()
        self.descriptions = {}
        self.pending = []
        self.search_serial = 0
        self.search_timer = 0

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.stack.add_named(self._build_home(), "home")
        self.stack.add_named(self._build_catalog(), "catalog")
        self.stack.add_named(self._build_kits(), "kits")
        self.stack.add_named(self._build_search(), "search")
        self.stack.add_named(self._build_installed(), "installed")
        self.stack.add_named(self._build_updates(), "updates")
        self.stack.add_named(self._build_maintenance(), "maintenance")
        self.stack.add_named(self._build_log(), "log")
        self.stack.add_named(self._build_settings(), "settings")
        self.log_view.get_buffer().set_text(log_text)

        header = header_bar()
        self.title_widget = Adw.WindowTitle(title=_("Inicio"))
        header.set_title_widget(self.title_widget)
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=_("Recargar (Ctrl+R)"),
                             action_name="app.refresh")
        header.pack_end(refresh)
        self.spinner = Gtk.Spinner()
        header.pack_end(self.spinner)

        content = Adw.ToolbarView(content=self.stack)
        content.add_top_bar(header)
        if backend.demo:
            content.add_top_bar(Adw.Banner(title=_("Modo demostración: datos ficticios"),
                                           revealed=True))
        self.toasts = Adw.ToastOverlay(child=content)

        self.split = Adw.NavigationSplitView(
            sidebar=Adw.NavigationPage(title=APP_NAME, child=self._build_sidebar()),
            content=Adw.NavigationPage(title="Contenido", child=self.toasts),
            min_sidebar_width=220, max_sidebar_width=250)
        self.set_content(self.split)

        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 700sp"))
        narrow.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(narrow)

        self.connect("close-request", self._on_close)
        self.show_page(page)
        self.refresh()

    # -- construcción ----------------------------------------------------

    def _build_sidebar(self):
        brand = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        logo = Gtk.Image.new_from_file(str(DATA_DIR / "wiwios-cat.svg"))
        logo.set_pixel_size(30)
        name = label("", "brand")
        name.set_markup('wiwi<span foreground="#2ee885">OS</span> Manager')
        brand.append(logo)
        brand.append(name)

        self.nav = Gtk.ListBox()
        self.nav.add_css_class("navigation-sidebar")
        for page_id, title, icon in PAGES:
            box = Gtk.Box(spacing=12)
            box.append(Gtk.Image.new_from_icon_name(icon))
            box.append(label(_(title), ellipsize=Pango.EllipsizeMode.END))
            row = Gtk.ListBoxRow(child=box)
            row.page_id, row.title = page_id, _(title)
            self.nav.append(row)
        self.nav.connect("row-selected", self._on_nav)
        self.nav.connect("row-activated", lambda *_: self.split.set_show_content(True))

        view = Adw.ToolbarView(content=Gtk.ScrolledWindow(child=self.nav))
        view.add_top_bar(header_bar(title_widget=brand))
        footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_start=14,
                         margin_end=14, margin_bottom=10, margin_top=6)
        codes = list(LANGUAGES)
        self.language_drop = Gtk.DropDown.new_from_strings(list(LANGUAGES.values()))
        self.language_drop.set_selected(codes.index(language()))
        self.language_drop.set_tooltip_text(_("Idioma"))
        self.language_drop.connect(
            "notify::selected", lambda drop, _p: self._change_language(codes[drop.get_selected()]))
        footer.append(self.language_drop)
        footer.append(label(f"v{VERSION}", "dim-label", "caption"))
        view.add_bottom_bar(footer)
        return view

    def _column(self, *children):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18,
                      margin_bottom=18, margin_start=18, margin_end=18)
        for child in children:
            box.append(child)
        return Gtk.ScrolledWindow(child=Adw.Clamp(child=box, maximum_size=900))

    def _build_home(self):
        hero = Gtk.Box(spacing=18)
        hero.add_css_class("hero")
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True,
                       valign=Gtk.Align.CENTER)
        text.append(label(_("Tu sistema, bajo control"), "title-1", wrap=True))
        text.append(label(_("Instala, actualiza y limpia paquetes de wiwiOS."),
                          "dim-label", wrap=True))
        cat = Gtk.Image.new_from_file(str(DATA_DIR / "wiwios-cat.svg"))
        cat.set_pixel_size(96)
        hero.append(text)
        hero.append(cat)

        stats = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                            column_spacing=12, row_spacing=12, max_children_per_line=3)
        self.stats = {}
        for key, caption, page in (("installed", "Paquetes instalados", "installed"),
                                   ("updates", "Actualizaciones", "updates"),
                                   ("orphans", "Huérfanos", "maintenance")):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            self.stats[key] = label("…", "stat-value")
            box.append(self.stats[key])
            box.append(label(_(caption), "dim-label", wrap=True))
            button = Gtk.Button(child=box)
            button.add_css_class("stat-card")
            button.add_css_class("flat")
            button.connect("clicked", lambda _b, p=page: self.show_page(p))
            stats.append(button)
        return self._column(hero, stats)

    def _build_catalog(self):
        bar = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=8,
                          margin_start=18, margin_end=18, margin_top=8, margin_bottom=12,
                          column_spacing=4, row_spacing=4)
        bar.add_css_class("categories")
        self.catalog_list = PackageList(self, "view-grid-symbolic", _("Catálogo vacío"))
        self.category = self.catalog[0] if self.catalog else None
        first = None
        for category in self.catalog:
            content = Adw.ButtonContent(label=category.name, icon_name=category.icon)
            button = Gtk.ToggleButton(child=content, group=first, active=first is None)
            button.connect("toggled", self._on_category, category)
            first = first or button
            bar.append(button)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(bar)
        box.append(self.catalog_list)
        return box

    def _build_kits(self):
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=18,
                      margin_end=18, margin_top=12, margin_bottom=12)
        self.blackarch_box = Gtk.Box(spacing=12, visible=False)
        self.blackarch_box.add_css_class("package-card")
        self.blackarch_box.append(label(_("Repositorio BlackArch no activado"), "heading",
                                        hexpand=True, wrap=True))
        enable = Gtk.Button(label=_("Activar BlackArch"), valign=Gtk.Align.CENTER)
        enable.add_css_class("suggested-action")
        enable.connect("clicked", lambda _b: self.confirm("enable-blackarch", []))
        self.blackarch_box.append(enable)
        top.append(self.blackarch_box)

        bar = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5,
                          min_children_per_line=2, column_spacing=4, row_spacing=4)
        bar.add_css_class("categories")
        first = None
        for kit in self.kits:
            button = Gtk.ToggleButton(
                child=Adw.ButtonContent(label=kit.name, icon_name=kit.icon, can_shrink=True),
                group=first, active=first is None)
            button.connect("toggled", self._on_kit, kit)
            first = first or button
            bar.append(button)
        top.append(bar)

        head = Gtk.Box(spacing=12)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        self.kit_title = label("", "title-3", wrap=True)
        self.kit_status = label("", "dim-label", wrap=True)
        text.append(self.kit_title)
        text.append(self.kit_status)
        self.kit_button = Gtk.Button(valign=Gtk.Align.CENTER, sensitive=False)
        self.kit_button.add_css_class("suggested-action")
        self.kit_button.connect("clicked", lambda _b: self._install_kit())
        head.append(text)
        head.append(self.kit_button)
        top.append(head)
        top.append(label(
            _("Usa estas herramientas solo en sistemas propios o con autorización por escrito."),
            "dim-label", "caption", wrap=True))

        self.kit_list = PackageList(self, "security-high-symbolic", _("Catálogo vacío"))
        self.kit_list.set_vexpand(False)
        # Toda la página se desplaza junta: en ventanas bajas no se aplasta la lista.
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(Adw.Clamp(child=top, maximum_size=900))
        scroll = self.kit_list.get_child_by_name("list")
        scroll.set_propagate_natural_height(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.NEVER)
        box.append(self.kit_list)
        return Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER)

    def _build_settings(self):
        group = Adw.PreferencesGroup(title=_("Actualización de la aplicación"))
        self.app_update_row = Adw.ActionRow(title=_("Versión instalada: {v}", v=VERSION))
        self.app_update_button = Gtk.Button(label=_("Buscar actualización"),
                                            valign=Gtk.Align.CENTER)
        self.app_update_button.connect("clicked", lambda _b: self._check_app_update())
        self.app_update_row.add_suffix(self.app_update_button)
        group.add(self.app_update_row)
        return self._column(group)

    def _check_app_update(self):
        self.app_update_button.set_sensitive(False)

        def done(result, error):
            self.app_update_button.set_sensitive(True)
            if error:
                message = _("No se pudo actualizar: {error}", error=error)
            else:
                state, release, paths = result
                message = {
                    "unconfigured": lambda: _("Repositorio de actualizaciones sin configurar."),
                    "no-release": lambda: _("Aún no hay releases publicados."),
                    "current": lambda: _("Ya tienes la última versión."),
                    "unsigned": lambda: _("La versión {v} no tiene firma; no se instalará.",
                                          v=release.version),
                    "downloaded": lambda: _("Versión {v} descargada.", v=release.version),
                }[state]()
            self.app_update_row.set_subtitle(GLib.markup_escape_text(message))
            if not error and result[0] == "downloaded":
                self.confirm("self-update", [str(p) for p in result[2]])

        in_thread(lambda: updater.check(VERSION), done)

    def _list_page(self, header, package_list):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(Adw.Clamp(child=header, maximum_size=900))
        box.append(package_list)
        return box

    def _entry(self, placeholder):
        return Gtk.SearchEntry(placeholder_text=placeholder, margin_start=18,
                               margin_end=18, margin_top=12, margin_bottom=12)

    def _build_search(self):
        self.search_entry = self._entry(_("Buscar en los repositorios…"))
        self.search_list = PackageList(self, "system-search-symbolic",
                                       _("Escribe para buscar paquetes"))
        self.search_entry.connect("search-changed", self._on_search)
        return self._list_page(self.search_entry, self.search_list)

    def _build_installed(self):
        entry = self._entry(_("Filtrar paquetes instalados…"))
        self.installed_list = PackageList(self, "drive-harddisk-symbolic", _("Sin resultados"))
        entry.connect("search-changed", lambda e: self.installed_list.set_query(e.get_text()))
        return self._list_page(entry, self.installed_list)

    def _build_updates(self):
        bar = Gtk.Box(spacing=12, margin_start=18, margin_end=18,
                      margin_top=12, margin_bottom=12)
        self.updates_label = label(_("Comprobando…"), "heading", hexpand=True, wrap=True)
        self.upgrade_button = Gtk.Button(label=_("Actualizar sistema"), sensitive=False)
        self.upgrade_button.add_css_class("suggested-action")
        self.upgrade_button.connect("clicked", lambda _b: self.confirm("upgrade", []))
        bar.append(self.updates_label)
        bar.append(self.upgrade_button)
        self.updates_list = PackageList(self, "emblem-ok-symbolic", _("Todo está al día"))
        return self._list_page(bar, self.updates_list)

    def _build_maintenance(self):
        group = Adw.PreferencesGroup(title=_("Limpieza"))
        self.orphan_row = Adw.ActionRow(title=_("Paquetes huérfanos"), subtitle=_("Comprobando…"))
        self.orphan_button = Gtk.Button(label=_("Eliminar"), valign=Gtk.Align.CENTER,
                                        sensitive=False)
        self.orphan_button.add_css_class("destructive-action")
        self.orphan_button.connect(
            "clicked", lambda _b: self.confirm("remove", self.orphan_names))
        self.orphan_row.add_suffix(self.orphan_button)
        cache = Adw.ActionRow(title=_("Caché de paquetes"),
                              subtitle=_("Conserva las 2 últimas versiones de cada paquete"))
        clean = Gtk.Button(label=_("Limpiar"), valign=Gtk.Align.CENTER)
        clean.connect("clicked", lambda _b: self.confirm("clean-cache", []))
        cache.add_suffix(clean)
        group.add(self.orphan_row)
        group.add(cache)
        return self._column(group)

    def _build_log(self):
        self.log_view = Gtk.TextView(editable=False, cursor_visible=False, left_margin=14,
                                     top_margin=14, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.log_view.add_css_class("log")
        return Gtk.ScrolledWindow(child=self.log_view, vexpand=True)

    # -- navegación ------------------------------------------------------

    def _on_nav(self, _listbox, row):
        if row:
            self.stack.set_visible_child_name(row.page_id)
            self.title_widget.set_title(row.title)

    def show_page(self, page_id):
        index = [p[0] for p in PAGES].index(page_id)
        self.nav.select_row(self.nav.get_row_at_index(index))
        self.split.set_show_content(True)
        if page_id == "search":
            self.search_entry.grab_focus()

    # -- datos -----------------------------------------------------------

    def refresh(self):
        self.installed_list.loading()
        self.kit_button.set_sensitive(False)
        in_thread(lambda: (self.backend.installed(), self.backend.available_names(),
                           self.backend.blackarch_enabled()),
                  self._on_installed)
        self.pending = []
        self.updates_list.loading()
        self.upgrade_button.set_sensitive(False)
        self.updates_label.set_label(_("Comprobando…"))
        self.stats["updates"].set_label("…")
        in_thread(self.backend.updates, self._on_updates)
        in_thread(self.backend.orphans, self._on_orphans)
        if self.search_entry.get_text():
            self._run_search()

    def _on_installed(self, result, error):
        if error:
            self.installed_list.fill([])
            self.stats["installed"].set_label("—")
            return self.toast(str(error))
        packages, self.available_set, self.blackarch = result
        self.installed_set = {p.name for p in packages}
        packages.sort(key=lambda p: (not p.explicit, p.name))
        self.installed_list.fill([Item(p) for p in packages])
        self.descriptions = {p.name: p.description for p in packages}
        self._fill_updates()
        self.stats["installed"].set_label(str(len(packages)))
        self._fill_catalog()
        self.blackarch_box.set_visible(not self.blackarch)
        self._fill_kit()

    def _on_updates(self, packages, error):
        if error:
            self.updates_list.fill([])
            self.stats["updates"].set_label("—")
            self.updates_label.set_label(_("No se pudo comprobar (¿hay conexión?)"))
            self.upgrade_button.set_sensitive(not self.busy)
            return self.toast(str(error))
        self.pending = packages
        self._fill_updates()
        self.stats["updates"].set_label(str(len(packages)))
        if not packages:
            self.updates_list.fill([])
        count = len(packages)
        self.updates_label.set_label(
            _("1 actualización disponible") if count == 1
            else _("{n} actualizaciones disponibles", n=count))
        self.upgrade_button.set_sensitive(count > 0 and not self.busy)

    def _fill_updates(self):
        for package in self.pending:
            package.description = self.descriptions.get(package.name, "")
        if self.pending:
            self.updates_list.fill([Item(p) for p in self.pending])

    def _on_orphans(self, names, error):
        self.orphan_names = names or []
        self.stats["orphans"].set_label("—" if error else str(len(self.orphan_names)))
        self.orphan_row.set_subtitle(
            str(error) if error else
            GLib.markup_escape_text(", ".join(self.orphan_names)) or _("No hay huérfanos"))
        self.orphan_button.set_sensitive(bool(self.orphan_names))

    def _on_category(self, button, category):
        if button.get_active():
            self.category = category
            self._fill_catalog()

    def _fill_catalog(self):
        if not self.category:
            return
        self.catalog_list.fill(self._tool_items(self.category.tools))

    def _tool_items(self, tools):
        items = []
        for tool in tools:
            installed = tool.package in self.installed_set
            repo = ""
            if not installed and tool.package not in self.available_set:
                repo = ("needs-blackarch" if tool.source == "blackarch" and not self.blackarch
                        else "unavailable")
            elif not installed and tool.source == "blackarch":
                repo = "blackarch"
            items.append(Item(Package(tool.package, description=tool.description,
                                      installed=installed, repo=repo), tool.name))
        return items

    def _on_kit(self, button, kit):
        if button.get_active():
            self.kit = kit
            self._fill_kit()

    def _kit_pending(self):
        """(paquetes instalables, cantidad no disponible) del kit actual."""
        missing = [t.package for t in self.kit.tools if t.package not in self.installed_set]
        ready = [name for name in missing if name in self.available_set]
        return ready, len(missing) - len(ready)

    def _fill_kit(self):
        if not self.kit:
            return
        self.kit_list.fill(self._tool_items(self.kit.tools))
        ready, unavailable = self._kit_pending()
        total = len(self.kit.tools)
        done = total - len(ready) - unavailable
        self.kit_title.set_label(self.kit.description)
        self.kit_status.set_label(_("{done} de {total} instalados", done=done, total=total))
        self.kit_button.set_label(_("Kit instalado") if done == total
                                  else _("Instalar kit completo"))
        self.kit_button.set_sensitive(bool(ready))

    def _install_kit(self):
        ready, unavailable = self._kit_pending()
        if not ready:
            return self.toast(_("No hay paquetes por instalar en este kit."))
        note = _("Se omitirán {n} paquetes no disponibles.", n=unavailable) if unavailable else ""
        self.confirm("install", ready, note)

    def _change_language(self, code):
        if code == language():
            return
        if self.busy:
            self.language_drop.set_selected(list(LANGUAGES).index(language()))
            return self.toast(_("Espera a que termine la operación actual."))
        set_language(code)
        # Se reconstruye fuera del manejador de la señal.
        GLib.idle_add(lambda: self.get_application().rebuild_window(self) and False)

    def log_text(self):
        buffer = self.log_view.get_buffer()
        return buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)

    def _on_search(self, _entry):
        if self.search_timer:
            GLib.source_remove(self.search_timer)
        self.search_timer = GLib.timeout_add(300, self._run_search)

    def _run_search(self):
        self.search_timer = 0
        self.search_serial += 1
        serial, term = self.search_serial, self.search_entry.get_text().strip()
        if len(term) < 2:
            self.search_list.empty.set_title(_("Escribe para buscar paquetes"))
            self.search_list.fill([])
            return False
        self.search_list.loading()

        def done(packages, error):
            if serial != self.search_serial:  # llegó tarde, ya hay otra búsqueda
                return
            if error:
                self.toast(str(error))
            self.search_list.empty.set_title(_("Sin resultados"))
            self.search_list.fill([Item(p) for p in packages or []])

        in_thread(lambda: self.backend.search(term), done)
        return False

    # -- operaciones -----------------------------------------------------

    def confirm(self, action, names, note=""):
        if self.busy:
            return self.toast(_("Espera a que termine la operación actual."))
        names = list(names)
        if action in ("install", "remove"):
            in_thread(lambda: self.backend.preview(action, names),
                      lambda lines, error: self.toast(str(error).splitlines()[0]) if error
                      else self._ask(action, names, lines, note))
        else:
            self._ask(action, names, [])

    def _ask(self, action, names, affected, note=""):
        heading, verb, body = {
            "install": ("¿Instalar?", "Instalar", "Se instalarán estos paquetes:"),
            "remove": ("¿Quitar?", "Quitar",
                       "Se eliminarán estos paquetes y su configuración no modificada:"),
            "upgrade": ("¿Actualizar el sistema?", "Actualizar",
                        "Se ejecutará pacman -Syu. Revisa antes las noticias de Arch Linux "
                        "por si hay pasos manuales."),
            "clean-cache": ("¿Limpiar la caché?", "Limpiar",
                            "Se borrarán las versiones antiguas descargadas."),
            "self-update": (
                "¿Instalar la actualización?", "Instalar",
                "Se comprobará la firma y se instalará como administrador."),
            "enable-blackarch": (
                "¿Activar el repositorio BlackArch?", "Activar",
                "Se descargará y ejecutará como administrador el script oficial strap.sh "
                "(verificado con SHA-256). Añade un repositorio de terceros a pacman.conf y "
                "actualiza todo el sistema."),
        }[action]
        heading, verb, body = _(heading), _(verb), _(body)
        if note:
            body = f"{note}\n{body}"
        dialog = Adw.MessageDialog(transient_for=self, heading=heading, body=body)
        if affected:
            listing = label("\n".join(affected), selectable=True, wrap=True)
            dialog.set_extra_child(Gtk.ScrolledWindow(
                child=listing, propagate_natural_height=True, max_content_height=220))
        dialog.add_response("cancel", _("Cancelar"))
        dialog.add_response("ok", verb)
        dialog.set_response_appearance(
            "ok", Adw.ResponseAppearance.DESTRUCTIVE if action == "remove"
            else Adw.ResponseAppearance.SUGGESTED)
        dialog.set_close_response("cancel")
        dialog.connect("response",
                       lambda _d, response: response == "ok" and self._execute(action, names))
        dialog.present()

    def _execute(self, action, names):
        if self.busy:
            return
        self._set_busy(True)
        self.show_page("log")
        self.updating_app = action == "self-update"
        in_thread(lambda: self.backend.run(
            action, names, lambda line: GLib.idle_add(self._append_log, line)),
            self._on_finished)

    def _on_finished(self, _result, error):
        self._set_busy(False)
        if error:
            self._append_log(f"ERROR: {error}")
            self.toast(str(error))
        else:
            self._append_log(_("✔ Operación completada."))
            self.toast(_("Reinicia wiwiOS Manager para usar la nueva versión.")
                       if self.updating_app else _("Operación completada"))
        self.refresh()

    def _set_busy(self, busy):
        self.busy = busy
        self.spinner.set_spinning(busy)

    def _append_log(self, line):
        buffer = self.log_view.get_buffer()
        buffer.insert(buffer.get_end_iter(), line + "\n")
        self.log_view.scroll_to_mark(buffer.get_insert(), 0, False, 0, 0)
        buffer.place_cursor(buffer.get_end_iter())
        return False

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=GLib.markup_escape_text(text), timeout=5))

    def _on_close(self, _window):
        if self.busy:
            self.toast(_("Hay una operación en curso: no cierres la aplicación."))
            return True
        return False

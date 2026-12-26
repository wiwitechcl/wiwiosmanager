"""Ventanas auxiliares: ficha de paquete, noticias y notas de versión."""

from gi.repository import Adw, Gtk

from .i18n import _

DETAIL_FIELDS = (
    ("Version", "Versión"), ("Repository", "Repositorio"), ("URL", "Sitio web"),
    ("Licenses", "Licencias"), ("Installed Size", "Tamaño instalado"),
    ("Download Size", "Tamaño de descarga"), ("Depends On", "Depende de"),
    ("Optional Deps", "Dependencias opcionales"), ("Required By", "Requerido por"),
)


def open_link(parent, uri):
    if uri.startswith(("https://", "http://")):
        Gtk.UriLauncher.new(uri).launch(parent, None, None)


def _link_button(parent, uri):
    button = Gtk.Button(icon_name="web-browser-symbolic", valign=Gtk.Align.CENTER,
                        tooltip_text=_("Abrir en el navegador"))
    button.add_css_class("flat")
    button.connect("clicked", lambda _b: open_link(parent, uri))
    return button


def package_details(parent, name, fields):
    group = Adw.PreferencesGroup(description=fields.get("Description", ""))
    # La descripción del grupo interpreta marcado: se escapa.
    group.set_description(_escape(fields.get("Description", "")))
    for key, title in DETAIL_FIELDS:
        value = fields.get(key, "")
        if not value or value == "None":
            continue
        row = Adw.ActionRow(use_markup=False, title=_(title), subtitle=value,
                            subtitle_selectable=True)
        row.add_css_class("property")
        if key == "URL":
            row.add_suffix(_link_button(parent, value))
        group.add(row)
    page = Adw.PreferencesPage()
    page.add(group)
    view = Adw.ToolbarView(content=page)
    view.add_top_bar(Adw.HeaderBar(title_widget=Adw.WindowTitle(title=name)))
    window = Adw.Window(transient_for=parent, modal=True, content=view,
                        default_width=520, default_height=600)
    keys = Gtk.ShortcutController()
    keys.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string("Escape"),
                                   action=Gtk.NamedAction.new("window.close")))
    window.add_controller(keys)
    window.present()
    return window


def _escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def news_list(parent, items, since):
    """Noticias de Arch; marca las posteriores a la última actualización."""
    box = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
    box.add_css_class("boxed-list")
    for item in items:
        date = item.date.strftime("%Y-%m-%d")
        new = since is not None and item.date > since
        subtitle = f"{date}  ·  {_('NUEVA')}" if new else date
        row = Adw.ActionRow(use_markup=False, title=item.title, subtitle=subtitle)
        row.add_suffix(_link_button(parent, item.link))
        box.append(row)
    return Gtk.ScrolledWindow(child=box, propagate_natural_height=True,
                              max_content_height=260,
                              hscrollbar_policy=Gtk.PolicyType.NEVER)


def notes(text):
    """Notas de versión como texto plano."""
    view = Gtk.Label(label=text[:4000], xalign=0, wrap=True, selectable=True)
    return Gtk.ScrolledWindow(child=view, propagate_natural_height=True,
                              max_content_height=260,
                              hscrollbar_policy=Gtk.PolicyType.NEVER)

"""Idiomas de la interfaz. El texto en español es la clave."""

import os

from . import settings

LANGUAGES = {"es": "Español", "en": "English"}

EN = {
    "Versión": "Version", "Repositorio": "Repository", "Sitio web": "Website",
    "Licencias": "Licenses", "Tamaño instalado": "Installed size",
    "Tamaño de descarga": "Download size", "Depende de": "Depends on",
    "Dependencias opcionales": "Optional dependencies", "Requerido por": "Required by",
    "Abrir en el navegador": "Open in browser", "NUEVA": "NEW", "Detalles": "Details",
    "No se pudieron cargar las noticias de Arch. Revísalas en archlinux.org antes de actualizar.":
        "Could not load Arch news. Check archlinux.org before upgrading.",
    "Se ejecutará pacman -Syu. Revisa estas noticias de Arch por si hay pasos manuales.":
        "pacman -Syu will run. Check this Arch news for manual steps.",
    "¿Continuar en una terminal?": "Continue in a terminal?",
    "pacman no pudo terminar solo. En una terminal podrás responder sus preguntas:":
        "pacman could not finish on its own. In a terminal you can answer its questions:",
    "Abrir terminal": "Open terminal", "Cerrar": "Close",
    "No se encontró una terminal. Copia y ejecuta el comando.":
        "No terminal was found. Copy and run the command.",
    "Al terminar en la terminal, pulsa Recargar.": "When the terminal finishes, press Reload.",
    "Buscar actualizaciones de la aplicación al iniciar":
        "Check for application updates on startup",
    "Nueva versión {v} disponible": "New version {v} available", "Ver": "View",
    "Versión {v} disponible.": "Version {v} available.",
    "¿Instalar la versión {v}?": "Install version {v}?",
    "Descargando…": "Downloading…", "Reiniciar": "Restart", "Más tarde": "Later",
    "Actualización instalada": "Update installed",
    "Reinicia la aplicación para usar la nueva versión.":
        "Restart the application to use the new version.",
    "GitHub limitó las consultas. Prueba de nuevo más tarde.":
        "GitHub rate limit reached. Try again later.",
    "Aplicaciones de wiwiOS publicadas en GitHub y firmadas.":
        "Signed wiwiOS applications published on GitHub.",
    "Buscar apps": "Find apps", "Filtrar apps…": "Filter apps…",
    "No se pudo consultar GitHub: {error}": "Could not query GitHub: {error}",
    "Todavía no hay apps publicadas.": "No apps have been published yet.",
    "¿Instalar {name}?": "Install {name}?",
    "Inicio": "Home", "Catálogo": "Catalog", "Buscar": "Search", "Instalados": "Installed",
    "Actualizaciones": "Updates", "Mantenimiento": "Maintenance", "Registro": "Log",
    "Kits Ciberseguridad": "Cybersecurity Kits", "Ajustes": "Settings", "Idioma": "Language",
    "Instalar": "Install", "Quitar": "Remove", "Protegido": "Protected",
    "No disponible": "Unavailable", "Requiere BlackArch": "Needs BlackArch",
    "instalado": "installed", "Sin descripción": "No description",
    "Tu sistema, bajo control": "Your system, under control",
    "Instala, actualiza y limpia paquetes de wiwiOS.":
        "Install, update and clean wiwiOS packages.",
    "Paquetes instalados": "Installed packages", "Huérfanos": "Orphans",
    "Catálogo vacío": "Empty catalog",
    "Buscar en los repositorios…": "Search the repositories…",
    "Escribe para buscar paquetes": "Type to search packages",
    "Sin resultados": "No results",
    "Filtrar paquetes instalados…": "Filter installed packages…",
    "Comprobando…": "Checking…", "Actualizar sistema": "Upgrade system",
    "Todo está al día": "Everything is up to date",
    "{n} actualizaciones disponibles": "{n} updates available",
    "1 actualización disponible": "1 update available",
    "No se pudo comprobar (¿hay conexión?)": "Could not check (are you online?)",
    "Limpieza": "Cleanup", "Paquetes huérfanos": "Orphan packages", "Eliminar": "Delete",
    "No hay huérfanos": "No orphans", "Caché de paquetes": "Package cache",
    "Conserva las 2 últimas versiones de cada paquete":
        "Keeps the last 2 versions of each package",
    "Limpiar": "Clean", "Recargar (Ctrl+R)": "Reload (Ctrl+R)",
    "Modo demostración: datos ficticios": "Demo mode: sample data",
    "¿Instalar?": "Install?", "¿Quitar?": "Remove?",
    "Se instalarán estos paquetes:": "These packages will be installed:",
    "Se eliminarán estos paquetes y su configuración no modificada:":
        "These packages and their unmodified configuration will be removed:",
    "¿Actualizar el sistema?": "Upgrade the system?", "Actualizar": "Upgrade",
    "¿Limpiar la caché?": "Clean the cache?",
    "Se borrarán las versiones antiguas descargadas.":
        "Old downloaded versions will be deleted.",
    "Cancelar": "Cancel",
    "Espera a que termine la operación actual.": "Wait for the current operation to finish.",
    "✔ Operación completada.": "✔ Operation completed.",
    "Operación completada": "Operation completed",
    "Hay una operación en curso: no cierres la aplicación.":
        "An operation is running: do not close the application.",
    # kits
    "Instalar kit completo": "Install full kit", "Kit instalado": "Kit installed",
    "{done} de {total} instalados": "{done} of {total} installed",
    "Usa estas herramientas solo en sistemas propios o con autorización por escrito.":
        "Use these tools only on your own systems or with written authorization.",
    "Repositorio BlackArch no activado": "BlackArch repository not enabled",
    "Activar BlackArch": "Enable BlackArch",
    "¿Activar el repositorio BlackArch?": "Enable the BlackArch repository?",
    "Se descargará y ejecutará como administrador el script oficial strap.sh (verificado con SHA-256). Añade un repositorio de terceros a pacman.conf y actualiza todo el sistema.":
        "The official strap.sh script will be downloaded and run as administrator (SHA-256 verified). It adds a third-party repository to pacman.conf and upgrades the whole system.",
    "Activar": "Enable",
    "Se omitirán {n} paquetes no disponibles.": "{n} unavailable packages will be skipped.",
    "No hay paquetes por instalar en este kit.": "There is nothing to install in this kit.",
    "strap.sh cambió y no coincide con la versión revisada. Consulta el README.":
        "strap.sh changed and no longer matches the reviewed version. See the README.",
    # actualización de la app
    "Actualización de la aplicación": "Application update",
    "Versión instalada: {v}": "Installed version: {v}",
    "Buscar actualización": "Check for update",
    "Repositorio de actualizaciones sin configurar.": "Update repository not configured.",
    "Aún no hay releases publicados.": "No releases have been published yet.",
    "Ya tienes la última versión.": "You already have the latest version.",
    "La versión {v} no tiene firma; no se instalará.":
        "Version {v} is not signed; it will not be installed.",
    "¿Instalar la actualización?": "Install the update?",
    "Se comprobará la firma y se instalará como administrador.":
        "The signature will be checked and it will be installed as administrator.",
    "Instala la aplicación con makepkg para poder actualizarla.":
        "Install the application with makepkg to be able to update it.",
    "Actualización rechazada. Revisa el registro.": "Update rejected. Check the log.",
    "No se pudo actualizar: {error}": "Update failed: {error}",
    # backend
    "No se indicó ningún paquete.": "No package was given.",
    "Nombre de paquete no válido: {name}": "Invalid package name: {name}",
    "No se pudo ejecutar {cmd}: {error}": "Could not run {cmd}: {error}",
    "{cmd} falló": "{cmd} failed",
    "Paquetes protegidos del sistema: {names}": "Protected system packages: {names}",
    "Falta paccache. Instala el paquete pacman-contrib.":
        "paccache is missing. Install the pacman-contrib package.",
    "La base de datos de pacman está bloqueada. Cierra cualquier otro gestor de paquetes. Si no hay ninguno, revisa {path}.":
        "The pacman database is locked. Close any other package manager. If there is none, check {path}.",
    "No se pudo iniciar pkexec: {error}": "Could not start pkexec: {error}",
    "Autenticación cancelada.": "Authentication cancelled.",
    "PolicyKit denegó la autorización. Comprueba que haya un agente activo (p. ej. hyprpolkitagent).":
        "PolicyKit denied authorization. Check that an agent is running (e.g. hyprpolkitagent).",
    "La operación falló (código {code}). Revisa el registro.":
        "The operation failed (code {code}). Check the log.",
    "Modo demostración: no se modifica el sistema.": "Demo mode: the system is not modified.",
}


def _initial_language():
    saved = settings.load().get("language")
    if saved in LANGUAGES:
        return saved
    locale = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG", "")
    return "en" if locale.startswith("en") else "es"


_language = _initial_language()


def language():
    return _language


def set_language(code, save=True):
    global _language
    _language = code
    if save:
        settings.save("language", code)


def _(text, **values):
    if _language == "en":
        text = EN.get(text, text)
    return text.format(**values) if values else text

# wiwiOS Manager

Gestor de paquetes gráfico para wiwiOS (Arch Linux + Hyprland).

## Probar e instalar

    sudo pacman -S --needed python-gobject gtk4 libadwaita librsvg pacman-contrib polkit
    ./run.sh --demo      # datos ficticios, no modifica nada
    ./run.sh             # sistema real
    makepkg -si          # instalar como paquete

En Hyprland debe haber un agente de PolicyKit en ejecución para que aparezca el
diálogo de contraseña:

    sudo pacman -S hyprpolkitagent
    systemctl --user enable --now hyprpolkitagent.service

## Funciones

- Inicio con resumen: instalados, actualizaciones y huérfanos.
- Catálogo por categorías, definido en JSON.
- 13 kits de ciberseguridad: instala el kit completo o paquetes sueltos.
- Activación del repositorio BlackArch desde la app.
- Interfaz en español e inglés (selector en la barra lateral).
- Búsqueda en los repositorios y filtro de instalados.
- Instalar, quitar (-Rns) y actualizar todo (-Syu), con confirmación previa.
- Limpieza de huérfanos y de caché.
- Registro en vivo de cada operación.
- Atajos: Ctrl+F buscar, Ctrl+R recargar, Ctrl+Q salir.

## wiwiOS Extras

La pestaña busca en la organización de GitHub las demás apps de wiwiOS y las
instala tras verificar su firma. Para publicar una (p. ej. System Monitor):

1. Crea un repositorio público en la organización con un `PKGBUILD` cuyo
   `pkgname` empiece por `wiwios-` (p. ej. `wiwios-system-monitor`).
2. Copia `packaging/extra-release.sh` junto al `PKGBUILD` y ejecútalo con la
   misma clave privada.
3. Crea el release `vX.Y.Z` (igual a `pkgver`) y adjunta los dos archivos.

Los repositorios `wiwiOS` y `wiwiosmanager` no se listan.

## Novedades de la 0.4.0

- Noticias de Arch Linux antes de actualizar el sistema.
- "Continuar en terminal" cuando pacman necesita que decidas algo.
- Ficha de cada paquete: dependencias, tamaño, sitio web y quién lo requiere.
- Aviso de nueva versión al iniciar (se puede desactivar), notas y reinicio.
- Pruebas automáticas en GitHub sobre Arch Linux (`.github/workflows/tests.yml`).

## Personalizar

- **Catálogo:** copia `wiwios_manager/data/catalog.json` a
  `/etc/wiwios-manager/catalog.json` (toda la distro) o a
  `~/.config/wiwios-manager/catalog.json` (un usuario).
- **Logo:** `wiwios_manager/data/wiwios-manager.svg` (icono) y `wiwios-cat.svg` (dentro de la app).
- **Kits:** `wiwios_manager/data/kits.json`; se puede sustituir igual que el catálogo.
- **Colores:** `wiwios_manager/data/style.css`.
- **Paquetes protegidos:** `PROTECTED` en `wiwios_manager/backend.py`.

## BlackArch

El botón "Activar BlackArch" ejecuta como root el `strap.sh` oficial, solo si su
SHA-256 coincide con la versión revisada. BlackArch actualiza ese script de vez en
cuando; entonces la app lo rechazará. Tras revisar la versión nueva, guarda su
suma en `/etc/wiwios-manager/strap.sha256`:

    curl -O https://blackarch.org/strap.sh
    less strap.sh
    sha256sum strap.sh | sudo tee /etc/wiwios-manager/strap.sha256

"Instalar kit completo" instala los paquetes del kit, no todo el grupo de BlackArch.
Usa las herramientas solo en sistemas propios o con autorización.

## Seguridad

La interfaz corre como usuario normal; solo pacman y paccache se ejecutan con
`pkexec` (además del script de activación de BlackArch). Los nombres de paquete se validan y nunca se pasan por una shell.
Nunca se ejecuta `pacman -Sy` por separado.

## Limitaciones

- Solo repositorios de pacman, incluido BlackArch (no AUR).
- Las operaciones usan `--noconfirm`: si pacman necesita que decidas algo
  (conflictos, reemplazos), puede fallar; resuélvelo desde una terminal.
- Una operación en curso no se puede cancelar desde la app.

## Licencia

Copyright (C) 2026 wiwitechcl. GPL-3.0-or-later; ver `LICENSE`.
El nombre wiwiOS y su logo no están cubiertos por esta licencia.

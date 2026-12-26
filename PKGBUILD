# Uso: makepkg -si   (desde esta carpeta)
pkgname=wiwios-manager
pkgver=0.4.0
pkgrel=1
pkgdesc="Gestor de paquetes gráfico de wiwiOS"
arch=('any')
url='https://github.com/wiwitechcl/wiwiosmanager'
license=('GPL-3.0-or-later')
depends=('python' 'python-gobject' 'gtk4' 'libadwaita' 'librsvg' 'polkit' 'pacman'
         'pacman-contrib' 'adwaita-icon-theme' 'curl' 'gnupg' 'minisign>=2')
optdepends=('hyprpolkitagent: diálogo de contraseña en Hyprland')

package() {
  cd "$startdir"
  local lib="$pkgdir/usr/lib/wiwios-manager/wiwios_manager"
  install -Dm644 wiwios_manager/*.py -t "$lib"
  install -Dm644 wiwios_manager/data/* -t "$lib/data"
  install -Dm644 LICENSE -t "$pkgdir/usr/share/licenses/$pkgname"
  install -Dm755 packaging/wiwios-manager "$pkgdir/usr/bin/wiwios-manager"
  install -Dm644 packaging/org.wiwios.Manager.desktop -t "$pkgdir/usr/share/applications"
  install -Dm644 wiwios_manager/data/wiwios-manager.svg -t "$pkgdir/usr/share/icons/hicolor/scalable/apps"
}

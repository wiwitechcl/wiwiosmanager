#!/bin/sh
# Construye, empaqueta y firma un release. Uso: ./release.sh /ruta/a/wiwios.key
set -eu
key=$(readlink -f "${1:?Uso: ./release.sh /ruta/a/wiwios.key}")
cd "$(dirname "$(readlink -f "$0")")"

version=$(sed -n 's/^VERSION = "\(.*\)"$/\1/p' wiwios_manager/__init__.py)
pkgver=$(sed -n 's/^pkgver=//p' PKGBUILD)
[ "$version" = "$pkgver" ] || { echo "VERSION ($version) y pkgver ($pkgver) no coinciden"; exit 1; }

python3 -B -m unittest discover -s tests

out="$PWD/dist"
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
PKGDEST="$build" PKGEXT=.pkg.tar.zst makepkg -f
mkdir -p "$out"
zip="$out/wiwios-manager-$version.zip"
rm -f "$zip" "$zip.minisig2"
(cd "$build" && python3 -m zipfile -c "$zip" wiwios-manager-"$version"-*-any.pkg.tar.zst)
minisign -S -s "$key" -m "$zip" -t "wiwios-manager $version"
minisign -V -m "$zip" -p wiwios_manager/data/wiwios.pub

echo
echo "Sube a GitHub, en un release con etiqueta v$version:"
echo "  $zip"
echo "  $zip.minisig2"

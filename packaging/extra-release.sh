#!/bin/sh
# Para las apps de wiwiOS Extras: cópialo junto al PKGBUILD de la app nueva.
# Uso: ./extra-release.sh /ruta/a/wiwios.key
set -eu
key=$(readlink -f "${1:?Uso: ./extra-release.sh /ruta/a/wiwios.key}")
cd "$(dirname "$(readlink -f "$0")")"

name=$(sed -n 's/^pkgname=//p' PKGBUILD)
version=$(sed -n 's/^pkgver=//p' PKGBUILD)
case $name in wiwios-*) ;; *) echo "pkgname debe empezar por wiwios-"; exit 1 ;; esac

build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
PKGDEST="$build" PKGEXT=.pkg.tar.zst makepkg -f
mkdir -p dist
zip="$PWD/dist/$name-$version.zip"
rm -f "$zip" "$zip.minisig2"
(cd "$build" && python3 -m zipfile -c "$zip" "$name-$version"-*.pkg.tar.zst)
minisign -S -s "$key" -m "$zip" -x "$zip.minisig2" -t "$name $version"

echo
echo "Sube a un release con etiqueta v$version:"
echo "  $zip"
echo "  $zip.minisig2"

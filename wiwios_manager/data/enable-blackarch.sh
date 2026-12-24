#!/bin/sh
# Activa el repositorio BlackArch con el script oficial strap.sh. Se ejecuta como root.
# Solo se ejecuta si la suma SHA-256 coincide con una versión revisada.
# Para aceptar una versión nueva (tras revisarla), escribe su SHA-256 en
# /etc/wiwios-manager/strap.sha256
set -eu
export PATH=/usr/bin TERM=dumb
umask 022

expected=dc0737cc75d64d03e9ec2212f989f17cdcf0162c2db5980e256093e293abfb8b
if [ -r /etc/wiwios-manager/strap.sha256 ]; then
  expected=$(cut -d' ' -f1 /etc/wiwios-manager/strap.sha256)
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"

echo "Descargando / Downloading strap.sh"
curl --proto '=https' --tlsv1.2 -fsSL -o strap.sh https://blackarch.org/strap.sh
actual=$(sha256sum strap.sh | cut -d' ' -f1)
if [ "$actual" != "$expected" ]; then
  echo "SHA-256 inesperado / unexpected: $actual" >&2
  exit 3
fi

# Sin terminal de control, strap.sh no puede quedarse esperando una respuesta.
setsid -w sh strap.sh </dev/null
# strap.sh sincroniza las bases; actualizamos para evitar un estado parcial.
pacman -Syu --noconfirm
pacman -Sl blackarch >/dev/null

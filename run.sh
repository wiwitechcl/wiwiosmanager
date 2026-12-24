#!/bin/sh
# Ejecuta desde el código fuente. Usa --demo para probar sin tocar el sistema.
cd "$(dirname "$(readlink -f "$0")")" && exec python3 -m wiwios_manager "$@"

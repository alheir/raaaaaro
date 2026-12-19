#!/bin/sh
# Resumen de visitas del sitio. Uso: RAAAAARO_HOST=<alias ssh> ./visitas.sh [días, por defecto 7]
set -e
: "${RAAAAARO_HOST:?definí RAAAAARO_HOST con el alias ssh del servidor}"
cd "$(dirname "$0")"
ssh "$RAAAAARO_HOST" "sudo python3 - ${1:-7}" < pipeline/visitas.py

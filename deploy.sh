#!/bin/sh
# Publica site/ en el servidor. Uso: RAAAAARO_HOST=<alias ssh> ./deploy.sh
# Corre los tests antes y no pisa los datos que el servidor genera solo cada noche.
set -e
: "${RAAAAARO_HOST:?definí RAAAAARO_HOST con el alias ssh del servidor}"
cd "$(dirname "$0")"
(cd pipeline && uv run python test_pipelines.py && uv run python test_sube.py && uv run python test_indicadores.py)
test -s site/data/lugares.json || python pipeline/geografia.py
# Energía no responde al servidor: la nafta se baja acá. Si falla, queda el archivo anterior.
uv run pipeline/surtidores.py || echo "surtidores: se publica el archivo anterior"
uv run pipeline/autos.py || echo "autos: se publica el archivo anterior"
python pipeline/test_sitio.py
python pipeline/test_recortes.py
python pipeline/sitemap.py
python pipeline/seo.py
for f in site/js/*.js; do node --check "$f"; done
tar -C site \
  --exclude=./data/rios.json --exclude=./data/bancos.json --exclude=./data/sube.json --exclude=./data/sube_lineas.json \
  --exclude=./data/indicadores.json --exclude=./data/series.json --exclude=./data/dominios.json --exclude=./data/dominios_lista.json \
  --exclude=./data/regalos.json --exclude=./data/viajes.json \
  --exclude=./_og.html --exclude=./_historia.html -cf - . |
  ssh "$RAAAAARO_HOST" "tar -C /srv/raaaaaro --no-same-owner --no-overwrite-dir -xf - && find /srv/raaaaaro -path /srv/raaaaaro/data -prune -o -exec chmod a+rX {} + ; chmod -R a+rX /srv/raaaaaro/data/mesas 2>/dev/null; true"
echo publicado

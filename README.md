# raaaaaro

Rarezas en datos públicos argentinos. Sitio estático: https://raaaaaro.aheir.com.ar

## Elecciones 2023

```sh
uv run pipeline/elecciones.py   # baja los CSV de la DINE a data/raw y escribe site/data/elecciones.json
python -m http.server -d site   # ver local
```

Compara cada mesa con las demás de su circuito (desvío robusto con la mediana y el MAD): resultado del balotaje, salto entre la general y el balotaje, y participación. También mira el segundo dígito de Benford a nivel país.

## Fuego y agua

```sh
uv run pipeline/rios.py   # ~500 pedidos al INA, de a uno: site/data/rios.json
```

Rankings de ríos (percentil de la altura de hoy contra el último año, crecida semanal, nivel de alerta). El mapa pide en vivo, desde el navegador, los focos de la CONAE y la serie de cada estación al INA.

## Deploy

Es HTML estático: se sirve `site/` con cualquier servidor de archivos.

## Datos

DINE, resultados provisorios por mesa (datos.gob.ar, CC-BY 4.0). Tipografías Libre Caslon e IBM Plex Mono (SIL OFL).

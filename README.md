# raaaaaro

Rarezas en datos públicos argentinos. Sitio estático: https://raaaaaro.aheir.com.ar

## Elecciones 2023

```sh
uv run pipeline/elecciones.py   # baja los CSV de la DINE a data/raw y escribe site/data/elecciones.json
python -m http.server -d site   # ver local
```

Compara cada mesa con las demás de su circuito (desvío robusto con la mediana y el MAD): voto a LLA en el balotaje, salto entre la general y el balotaje, y participación. También mira el segundo dígito de Benford a nivel país.

## Deploy

```sh
tar -C site -cf - . | ssh <host> "tar -C /srv/raaaaaro --no-same-owner -xf -"
```

## Datos

DINE, resultados provisorios por mesa (datos.gob.ar, CC-BY 4.0). Tipografías Libre Caslon e IBM Plex Mono (SIL OFL).

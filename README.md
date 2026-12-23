# raaaaaro

Rarezas en datos públicos argentinos. Sitio estático: https://raaaaaro.aheir.com.ar

## Prueba de imprenta

`site/` sigue con la edición 10. La 11 se prepara en un directorio nuevo, fuera
de `site/`. Los insumos editoriales están en `ediciones/11/`: tres notas, tres
grabados y una selección de diez leyes con fecha de sanción e ID de Normativa.
Para revisar la próxima tapa con sus datos locales e imágenes (requiere Edge):

```sh
uv run --with playwright python pipeline/edicion.py data/previa-11 --fecha 2026-12-19
python pipeline/test_sitio.py data/previa-11
python pipeline/test_recortes.py data/previa-11
python -m http.server 8766 --bind 127.0.0.1 --directory data/previa-11
```

Con el servidor abierto, `uv run --with playwright python pipeline/test_tapa.py 8766`
prueba la navegación, la música, el sorteo y las localidades. Necesita los JSON
locales de Geografía. Las URL para redes son las definitivas: las de la 11 no
funcionarán afuera hasta que se publique. `python pipeline/test_edicion.py`
verifica el armado sin navegador ni datos.

El cambio de edición es manual. Con la fecha de cierre definitiva, generar
otra prueba en un directorio nuevo, validarla y trasladar a `site/` solamente
`index.html`, `archivo/index.html`, `archivo/11/`, los tres directorios nuevos
de `recortes/` y sus imágenes `og/recortes-*.png`, `og/tapa.png` y
`og/archivo-11.png`. No reemplazar los datos diarios ni las ediciones anteriores.
Revisar el diff y volver a probar antes de publicar. Para regenerar las imágenes
verticales y los enlaces de las notas actuales, usar
`uv run --with playwright python pipeline/recortes.py site`.

## Música

Cada tema es un programa en `musica/` (el tango en `tango.py`, la zamba en `zamba.py`, los demás en
`otros.py`). Con FluidSynth y el banco GeneralUser GS en `data/`:

```sh
uv run --no-project --with mido --with numpy==2.5.5 python musica/disco.py [tema ...]
uv run --no-project --with mido --with numpy==2.5.5 --with music21==10.5.2 --with verovio==6.4.1 --with playwright python musica/cancionero.py
```

El primero graba los MP3 de `site/musica/`; el segundo arma `site/cancionero/` (PDF, MusicXML, MIDI
y la página) con las mismas notas. `node --test musica/musica.test.cjs` prueba el reproductor.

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

Las series con más de diez años se comparan también con el mismo mes de años anteriores. Es una corrida manual,
una vez por año, que se puede retomar si se corta:

```sh
uv run pipeline/rios_historia.py   # unos 3.000 pedidos al INA: site/data/rios_historia.json
```

## Regalos, viajes, autos y surtidores

```sh
uv run pipeline/regalos.py      # site/data/regalos.json y viajes.json, sin documentos ni nombres de particulares
uv run pipeline/autos.py        # site/data/autos.json; guarda ~100 MB en data/autos/ y lo corre deploy.sh
python pipeline/autos_fotos.py  # una foto por modelo, de Wikimedia Commons
uv run pipeline/nombres.py      # site/data/nombres.json; corrida manual, una vez por año
uv run pipeline/surtidores.py   # site/data/surtidores.json, nafta súper; lo corre deploy.sh
```

## Deploy

Es HTML estático: se sirve `site/` con cualquier servidor de archivos.

## Datos

DINE, resultados provisorios por mesa (datos.gob.ar, CC-BY 4.0). Tipografías Libre Caslon e IBM Plex Mono (SIL OFL).

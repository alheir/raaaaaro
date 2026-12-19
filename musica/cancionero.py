"""Cancionero: la partitura de cada tema, salida de los mismos programas que el disco.

Desde la raíz (necesita Edge):
  uv run --no-project --with mido --with numpy==2.5.5 --with lameenc==1.9.0 --with music21==10.5.2 --with verovio==6.4.1 --with playwright musica/cancionero.py

Para cada tema deja en site/cancionero/:
  TEMA.pdf       una hoja con el grabado del género, la melodía y el cifrado, y después la partitura general;
  TEMA.musicxml  la partitura general, para abrir en MuseScore (la percusión de oficina queda solo en el MIDI);
  TEMA.mid       el MIDI del disco, una pista por instrumento.
Y la página, index.html. La partitura sale de las mismas notas que el disco, sin el desfasaje humano
(PARTITURA=1 en otros.py); los grabados son los de la tapa (site/js/orejas.js).
"""

import copy
import functools
import html
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import mido
import verovio
from music21 import (chord, clef, converter, duration, expressions, harmony, key, layout, metadata, meter, note, stream,
                     tempo)
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
SITIO = RAIZ / "site/cancionero"
# tema: (programa, argumentos, género, compás, tonalidad, reseña)
TEMAS = {
    "tango": ("tango.py", [], "Tango", "4/4", "re menor",
              "Para orquesta típica chica (bandoneón, violín, piano y contrabajo) y una máquina de escribir. "
              "Arranca la máquina sola; después vienen la parte A con marcato en cuatro, la A' con contracanto de "
              "violín y una pifia del bandoneón, la B en fa con síncopa, una variación del fueye en semicorcheas y "
              "el chan-chán con un sello."),
    "milonga": ("otros.py", ["milonga"], "Milonga ciudadana", "2/4", "la menor",
                "Más rápida que el tango. El bajo y la guitarra marcan el 3-3-2; cada frase termina en un corte y el "
                "bajo arrastra hacia la siguiente. En la parte B, en do mayor, canta la guitarra."),
    "vals": ("otros.py", ["vals"], "Vals criollo", "3/4", "sol mayor",
             "Bajo en el uno y guitarra en el dos y el tres, con bordoneo al final de cada frase. Bandoneón y violín "
             "se pasan la melodía; la parte B baja a mi menor y en la segunda vuelta entra la rotativa."),
    "chamame": ("otros.py", ["chamame"], "Chamamé", "6/8", "la mayor",
                "El acordeón va en terceras y adorna las notas largas. La guitarra rasguea con el «chas» antes del "
                "bajo, y al cierre de cada frase larga todo cae en 3/4. La parte B pasa a re."),
    "zamba": ("zamba.py", ["--midi"], "Zamba", "6/8", "re menor",
              "La quena canta la copla y en la segunda vuelta le toma la voz el requinto. El estribillo pasa al "
              "relativo mayor. Es la única que no usa banco de sonidos: guitarra, quena y bombo legüero se "
              "sintetizan nota por nota."),
    "chacarera": ("otros.py", ["chacarera"], "Chacarera", "6/8", "sol mayor",
                  "Violín al frente, guitarra y bombo. La primera vuelta pregunta y la segunda contesta; en el medio "
                  "se va el rasguido y el final vuelve con zapateo."),
    "cierre": ("otros.py", ["cierre"], "Popurrí", "varios", "varias",
               "La máquina se acelera sobre un redoble de timbal y pasan el tango, la milonga, el vals, el chamamé, "
               "la zamba y la chacarera; cada uno termina en la dominante del que sigue. Vuelve el tango, lento, con "
               "cuerdas, coro y timbales. Las melodías están en la hoja de cada tema."),
    "fuga": ("otros.py", ["fuga"], "Fuga a tres voces", "4/4", "re menor",
             "Violín, bandoneón y piano, un pentagrama cada uno. El sujeto es la cabeza del tango y la respuesta "
             "entra a la quinta. Hay entradas en fa mayor y en sol menor, un pedal de dominante y un final con "
             "tercera de picardía."),
}
TITULOS = {"cierre": "Cierre de edición", "fuga": "Fuga de redacción"}  # los que no tienen hoja
EFECTOS = {"Percusión", "Timbre", "Bombo legüero"}
ABREVIADOS = {"Bandoneón": "Band.", "Violín": "Vl.", "Piano": "Pno.", "Contrabajo": "Cb.", "Guitarra": "Guit.", "Requinto": "Req.",
              "Acordeón": "Acord.", "Cuerdas": "Cuer.", "Coro": "Coro", "Timbales": "Timb.", "Quena": "Quena"}


def generar(tema, ruta, partitura):
    programa, args = TEMAS[tema][:2]
    env = dict(os.environ, PARTITURA="1" if partitura else "0")
    subprocess.run([sys.executable, RAIZ / "musica" / programa, *args, ruta], check=True, env=env, capture_output=True)


def ortografia(notas):
    """Los MIDI no dicen si es la# o sib. Las notas de la armadura van como en ella; las demás teclas negras,
    con sostenido (sensibles y dominantes secundarias), salvo el bemol que sigue en el círculo y el sib en
    tonalidades sin bemoles."""
    for n in notas:
        ks = n.getContextByClass(key.KeySignature)
        alteraciones = ks.sharps if ks else 0
        diatonicas = {p.pitchClass: p.name for p in key.KeySignature(alteraciones).asKey("major").pitches}
        siguiente_bemol = key.KeySignature(alteraciones - 1).alteredPitches[-1].pitchClass if alteraciones <= 0 else None
        for p in n.pitches:
            pc = p.pitchClass
            if pc in diatonicas:
                nombre = diatonicas[pc]
            elif pc in (1, 3, 6, 8, 10):
                bemol = pc == siguiente_bemol or (alteraciones >= 0 and pc == 10)
                nombre = {1: "C#", 3: "D#", 6: "F#", 8: "G#", 10: "A#"}[pc] if not bemol else {1: "D-", 3: "E-", 6: "G-", 8: "A-", 10: "B-"}[pc]
            else:
                continue
            octava = p.octave
            p.name = nombre
            p.octave = octava + (1 if nombre == "C-" else -1 if nombre == "B#" else 0)


def tonalidad(nombre):
    return key.Key(nombre[0].lower() + nombre[1:-1].replace("b", "-")) if nombre.endswith("m") else key.Key(nombre.replace("b", "-"))


def metronomo(bpm, compas):
    if compas.endswith("/8"):  # en 6/8, la negra con puntillo
        return tempo.MetronomeMark(number=round(bpm / 1.5), referent=duration.Duration(1.5))
    return tempo.MetronomeMark(number=bpm, referent=duration.Duration(1))


def hoja_partitura(h):
    p = stream.Part()
    p.partName = "Melodía"
    p.insert(0, tonalidad(h["tonalidad"]))
    p.insert(0, meter.TimeSignature(h["compas"]))
    p.insert(0, metronomo(h["tempo"], h["compas"]))
    largo, inicio, previa = h["largo"] / 4, 0.0, None
    for seccion in h["secciones"]:
        p.insert(inicio, expressions.RehearsalMark(seccion["nombre"]))
        for i, (renglon, cifra) in enumerate(zip(seccion["compases"], seccion["cifras"])):
            if cifra != previa:
                figura = cifra[0] + "-" + cifra[2:] if cifra[1:2] == "b" else cifra
                p.insert(inicio + i * largo, harmony.ChordSymbol(figura))
            previa = cifra
            for n, ini, dur in renglon:
                p.insert(inicio + i * largo + ini / 4, note.Note(n, quarterLength=dur / 4))
        inicio += len(seccion["compases"]) * largo
    p.makeRests(fillGaps=True, inPlace=True, timeRangeFromBarDuration=True)
    p = p.makeNotation()
    ortografia(p.recurse().notes)
    s = stream.Score([p])
    s.metadata = metadata.Metadata(title=h["titulo"], composer="raaaaaro")
    return s


def a_dos_manos(parte, nombre):
    """Piano en dos pentagramas: el bajo (hasta re 3) en clave de fa; los acordes y la melodía, en sol."""
    plano, fin = parte.stripTies().flatten(), parte.highestTime
    manos = (stream.PartStaff(), stream.PartStaff())
    for mano, llave in zip(manos, (clef.TrebleClef(), clef.BassClef())):
        mano.insert(0, copy.deepcopy(parte.getInstrument()))
        mano.insert(0, llave)
        for marca in plano.getElementsByClass((meter.TimeSignature, key.KeySignature)):
            mano.insert(marca.offset, copy.deepcopy(marca))
    for el in plano.notes:
        for mano, alturas in zip(manos, ([p for p in el.pitches if p.midi > 50], [p for p in el.pitches if p.midi <= 50])):
            if alturas:
                largo = el.quarterLength
                mano.insert(el.offset, chord.Chord(alturas, quarterLength=largo) if len(alturas) > 1 else note.Note(alturas[0], quarterLength=largo))
    for mano in manos:
        mano.makeRests(fillGaps=True, inPlace=True, refStreamOrTimeRange=[0, fin])
    manos = tuple(m.makeNotation() for m in manos)
    manos[0].partName, manos[0].partAbbreviation = nombre, ABREVIADOS[nombre]
    return manos


def completa(ruta, titulo):
    s = converter.parse(ruta, format="midi", quantizePost=True, quarterLengthDivisors=(4,))
    # music21 nombra las partes por el programa General MIDI ("Accordion"); van los nombres de las pistas.
    nombres = [p.name for p in mido.MidiFile(ruta).tracks if any(m.type == "note_on" for m in p)]
    assert len(nombres) == len(s.parts), (ruta, nombres)
    partes, grupos = [], []
    for parte, nombre in zip(list(s.parts), nombres):
        if nombre in EFECTOS:
            continue
        parte.partName, parte.partAbbreviation = nombre, ABREVIADOS[nombre]
        instrumento = parte.getInstrument()
        instrumento.partName = instrumento.instrumentName = nombre
        instrumento.partAbbreviation = instrumento.instrumentAbbreviation = ABREVIADOS[nombre]
        alturas = [p.midi for p in parte.flatten().pitches]
        if nombre == "Piano" and max(alturas) >= 60 and min(alturas) <= 50:  # acordes arriba y bajo abajo
            arriba, abajo = a_dos_manos(parte, nombre)
            partes += [arriba, abajo]
            grupos.append(layout.StaffGroup([arriba, abajo], name=nombre, abbreviation=ABREVIADOS[nombre], symbol="brace"))
        else:
            partes.append(parte)
    if titulo == "Fuga de redacción":  # de la voz más aguda a la más grave
        partes.sort(key=lambda parte: ["Violín", "Bandoneón", "Piano"].index(parte.partName))
    salida = stream.Score(partes)  # en orden: insertar de a una en 0 las invierte
    for grupo in grupos:
        salida.insert(0, grupo)
    ortografia(salida.recurse().notes)
    salida.metadata = metadata.Metadata(title=titulo, composer="raaaaaro")
    return salida


def paginas(musicxml, ancho, alto, **opciones):
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": ancho, "pageHeight": alto, "scale": 40, "breaks": "auto", "svgViewBox": True,
                   "pageMarginLeft": 90, "pageMarginRight": 90, **opciones})
    if not tk.loadData(Path(musicxml).read_text(encoding="utf-8")):
        raise SystemExit(f"Verovio no pudo con {musicxml}: {tk.getLog()}")
    # Verovio escribe la raya del número de página como UTF-8 leído en cp1252.
    return [tk.renderToSVG(n).replace("â€“", "–") for n in range(1, tk.getPageCount() + 1)]


def duracion(tema):
    s = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                       RAIZ / f"site/musica/{tema}.mp3"], encoding="utf-8"))
    return f"{int(s // 60)}:{round(s % 60):02d}"


def ficha(tema, h):
    _, _, genero, compas, tono, _ = TEMAS[tema]
    partes = [genero, compas if compas != "varios" else "", tono if tono != "varias" else ""]
    if h:
        bpm = h["tempo"]
        partes.append(f"♩. = {round(bpm / 1.5)}" if compas.endswith("/8") else f"♩ = {bpm}")
    return " · ".join(p for p in partes + [duracion(tema)] if p)


IMPRESA = """<!DOCTYPE html><meta charset="utf-8">
<link rel="stylesheet" href="/css/diario.css">
<style>
@page { size: A4; margin: 0; }
html, body { background: #fff; color: var(--tinta); }
body { margin: 0; padding: 0; max-width: none; }
.cp-portada { position: relative; box-sizing: border-box; height: 292mm; padding: 16mm 15mm 14mm; break-after: page; overflow: hidden; }
.cp-cinta { display: flex; justify-content: space-between; font: 8pt var(--mono); text-transform: uppercase; letter-spacing: .08em;
         border-bottom: 2px solid var(--tinta); padding-bottom: 2mm; }
.cp-cinta b { color: var(--rojo); font-weight: 400; }
.cp-cabeza { display: grid; grid-template-columns: 1fr 38mm; gap: 8mm; margin-top: 7mm; border-bottom: 1px solid var(--filete); padding-bottom: 5mm; }
h1 { font: 30pt/1.05 "Caslon Display", var(--serif); margin: 0 0 3mm; }
.cp-ficha { font: 9pt var(--mono); color: var(--gris); margin: 0 0 4mm; }
.cp-resena { font: 11pt/1.45 var(--serif); margin: 0; }
figure { margin: 0; text-align: center; }
figure svg { width: 38mm; height: auto; }
figcaption { font: 6.5pt var(--mono); text-transform: uppercase; letter-spacing: .05em; color: var(--gris); }
.cp-hoja { margin-top: 4mm; }
.cp-hoja svg { width: 100%; height: auto; }
.cp-sigue { font: italic 10pt var(--serif); color: var(--gris); text-align: right; margin: 2mm 0 0; }
.cp-sello { position: absolute; right: 18mm; bottom: 22mm; transform: rotate(-8deg); border: 3px double var(--rojo); color: var(--rojo);
         font: 9pt var(--mono); text-transform: uppercase; letter-spacing: .12em; padding: 2mm 4mm; opacity: .78; text-align: center; }
.cp-sello span { display: block; font-size: 7pt; letter-spacing: .06em; }
.cp-ronda { position: absolute; left: 9mm; bottom: 15mm; width: 34mm; opacity: .1; transform: rotate(-20deg); }
.cp-pie { position: absolute; left: 15mm; right: 15mm; bottom: 11mm; border-top: 1px solid var(--filete); padding-top: 2mm;
       font: 7pt var(--mono); color: var(--gris); }
.cp-pagina { width: 210mm; height: 292mm; break-after: page; overflow: hidden; }
.cp-pagina:last-child { break-after: auto; }
.cp-pagina svg { width: 100%; height: 100%; display: block; }
</style>
<div class="cp-portada">
  <div class="cp-cinta"><span>raaa<b>a</b>aro · Cancionero de la redacción</span><span>Hoja {numero} de {total}</span></div>
  <div class="cp-cabeza">
    <div><h1>{titulo}</h1><p class="cp-ficha">{ficha}</p><p class="cp-resena">{resena}</p></div>
    <figure>{grabado}<figcaption>{pie}</figcaption></figure>
  </div>
  <div class="cp-hoja">{hoja}</div>
  <p class="cp-sigue">{sigue}</p>
  <svg class="cp-ronda" viewBox="0 0 100 100" aria-hidden="true"><g fill="none" stroke="#6b4a1f">
    <circle cx="50" cy="50" r="40" stroke-width="5"/><path d="M14 38a40 40 0 0 1 30-27" stroke-width="2.5"/>
    <path d="M86 60a38 38 0 0 1-22 26" stroke-width="1.5"/></g></svg>
  <div class="cp-sello">Copia de redacción<span>no se devuelven originales</span></div>
  <div class="cp-pie">raaaaaro.aheir.com.ar · el código de cada tema: github.com/alheir/raaaaaro/tree/main/musica</div>
</div>
{partitura}
"""


def imprimir(pagina, destino, **campos):
    texto = IMPRESA
    for campo, valor in campos.items():  # sin str.format: el CSS tiene llaves
        texto = texto.replace("{" + campo + "}", str(valor))
    temporal = RAIZ / "site/_impresion.html"  # servida junto al sitio para que cargue diario.css y las fuentes
    try:
        temporal.write_text(texto, encoding="utf-8")
        pagina.goto(f"{BASE}/{temporal.name}")
        pagina.wait_for_load_state("networkidle")
        pagina.pdf(path=destino, format="A4", margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    finally:
        temporal.unlink(missing_ok=True)


def grabados(pagina):
    """Los grabados de cada tema, tal como los pinta orejas.js en la tapa cuando suena la música."""
    pagina.set_viewport_size({"width": 1200, "height": 900})
    pagina.goto(BASE + "/index.html")
    salida = {}
    for tema in TEMAS:
        pagina.evaluate("t => document.dispatchEvent(new CustomEvent('musica', {detail: {id: t, sonando: true}}))", tema)
        pagina.wait_for_timeout(450)
        salida[tema] = pagina.evaluate("""() => { const f = document.querySelector('.oreja-der');
            return [f.querySelector('figcaption').textContent, f.querySelector('svg').outerHTML]; }""")
        pagina.evaluate("t => document.dispatchEvent(new CustomEvent('musica', {detail: {id: t, sonando: false}}))", tema)
        pagina.wait_for_timeout(450)
    return salida


def servir():
    global BASE
    class Callado(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    manejador = functools.partial(Callado, directory=RAIZ / "site")
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), manejador)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    BASE = f"http://127.0.0.1:{servidor.server_port}"
    return servidor


def pagina_web(fichas):
    """index.html con los mismos datos que las hojas; versiones de CSS y JS tomadas de fuentes.html."""
    fuentes = (RAIZ / "site/fuentes.html").read_text(encoding="utf-8")
    v = lambda archivo: re.search(re.escape(archivo) + r"\?v=(\d+)", fuentes)[1]
    audio = re.search(r"/musica/\$\{id\}\.mp3\?v=(\d+)", (RAIZ / "site/js/musica.js").read_text(encoding="utf-8"))[1]
    temas = "\n".join(f"""  <section class="cancion" id="{tema}">
    <figure class="grabado">{grabado}<figcaption>{html.escape(pie)}</figcaption></figure>
    <div>
      <h3>{html.escape(titulo)}</h3>
      <p class="tecnica">{html.escape(datos)}</p>
      <p>{html.escape(TEMAS[tema][5])}</p>
      <audio controls preload="none" src="/musica/{tema}.mp3?v={audio}"></audio>
      <p class="descargas"><a href="{tema}.pdf" target="_blank" rel="noopener">Partitura (PDF, {hojas} págs.)</a> · <a href="{tema}.musicxml" download>MusicXML</a> · <a href="{tema}.mid" download>MIDI</a> · <a href="/musica/{tema}.mp3" download>MP3</a></p>
    </div>
  </section>""" for tema, (titulo, datos, pie, grabado, hojas) in fichas.items())
    return f"""<!DOCTYPE html>
<html lang="es-AR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cancionero de la redacción: las ocho piezas que suenan en raaaaaro · raaaaaro</title>
<link rel="canonical" href="https://raaaaaro.aheir.com.ar/cancionero/">
<meta name="description" content="Tango, milonga, vals, chamamé, zamba, chacarera, un popurrí y una fuga compuestos para el sitio. Partituras en PDF y MusicXML, MIDI y grabaciones.">
<meta property="og:title" content="Cancionero de la redacción: las ocho piezas que suenan en raaaaaro">
<meta property="og:description" content="Tango, milonga, vals, chamamé, zamba, chacarera, un popurrí y una fuga compuestos para el sitio. Partituras en PDF y MusicXML, MIDI y grabaciones.">
<meta property="og:image" content="https://raaaaaro.aheir.com.ar/og/cancionero.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#f2ece0">
<link rel="stylesheet" href="/css/diario.css?v={v('diario.css')}">
<link rel="stylesheet" href="/css/buscador.css?v={v('buscador.css')}">
<style>
.cancion {{ display: grid; grid-template-columns: 6.5rem 1fr; gap: 1.2rem; border-top: 1px solid var(--filete); padding: 1.2rem 0; }}
.cancion h3 {{ margin-top: 0; }}
.grabado {{ margin: 0; text-align: center; color: var(--tinta); }}
.grabado svg {{ width: 100%; height: auto; display: block; }}
.grabado figcaption {{ font: .58rem/1.3 var(--mono); letter-spacing: .04em; text-transform: uppercase; color: var(--gris); margin-top: .2rem; }}
.tecnica {{ font-family: var(--mono); font-size: .8rem; color: var(--gris); }}
.cancion:first-child {{ border-top: 0; padding-top: 0; }}
.cancion audio {{ width: 100%; max-width: 28rem; }}
.descargas {{ font-family: var(--mono); font-size: .8rem; }}
@media (max-width: 560px) {{ .cancion {{ grid-template-columns: 4.5rem 1fr; gap: .8rem; }} }}
</style>
<script>
const t = localStorage.getItem("tema"); if (t) document.documentElement.dataset.tema = t;
function cambiarTema() {{
  const noche = document.documentElement.dataset.tema ? document.documentElement.dataset.tema === "noche" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.tema = noche ? "dia" : "noche";
  localStorage.setItem("tema", document.documentElement.dataset.tema);
}}
</script>
</head>
<body>
<header class="cabezal">
  <div class="fecha"><span><button class="tema" onclick="cambiarTema()" aria-label="Cambiar entre edición de día y de noche">◐</button> Cancionero</span><span>de la redacción</span><span><button class="pastilla" id="musica" aria-pressed="false" aria-label="Tango de redacción (apagado)" title="Música de fondo"><span class="eq" aria-hidden="true"><i></i><i></i><i></i></span> Tango</button> <a href="/">← Tapa</a></span></div>
  <h1><a href="/" aria-label="raaaaaro">raaa<span class="rara">a</span>aro</a></h1>
</header>
<!-- Generado por musica/cancionero.py: los cambios van ahí. -->
<article class="nota">
  <header>
    <p class="volanta">Música · Partituras</p>
    <h2>Cancionero de la redacción: las ocho piezas que suenan en raaaaaro</h2>
    <p class="bajada">Un tango, una milonga, un vals, un chamamé, una zamba, una chacarera, un popurrí y una fuga, compuestos para el sitio. Acá están las partituras, para escuchar, imprimir o tocar.</p>
  </header>
  <aside>
    <p><strong>Qué trae cada PDF.</strong> Una hoja con la melodía y el cifrado de cada parte, y después la partitura general con todos los instrumentos. En la fuga y el popurrí va solo la general.</p>
    <p><strong>Para tocar o cambiar.</strong> El MusicXML se abre en <a href="https://musescore.org/es">MuseScore</a> y otros editores, que sacan las particellas. El MIDI trae una pista por instrumento; la máquina de escribir y los sellos están solo ahí.</p>
    <p><strong>Cómo suena.</strong> Con <a href="https://www.fluidsynth.org/">FluidSynth</a> y el banco <a href="https://github.com/mrbumpy409/GeneralUser-GS">GeneralUser GS</a>; la zamba, con síntesis propia. Partituras grabadas con <a href="https://www.verovio.org/">Verovio</a> a partir de <a href="https://www.music21.org/">music21</a>. <a href="https://github.com/alheir/raaaaaro/tree/main/musica">El código de cada tema</a>.</p>
  </aside>
  <section>
{temas}
  </section>
</article>
<footer class="pie">
  <span class="firma" aria-hidden="true">a</span> Hecho por <a href="https://aheir.com.ar">Ale</a> con datos abiertos y <svg class="mate" viewBox="0 0 24 28" aria-hidden="true"><path d="M17 1 13 10" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><path d="M6.5 9.5h11c.6 0 1 .4 1 1v1.2c2.2 1.6 3.5 4.2 3.5 7.1 0 4.8-4 8.2-10 8.2S2 23.6 2 18.8c0-2.9 1.3-5.5 3.5-7.1v-1.2c0-.6.4-1 1-1Z" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M6 14c2.5 1.2 9.5 1.2 12 0" fill="none" stroke="var(--rojo)" stroke-width="1.2"/></svg>. Código en <a href="https://github.com/alheir/raaaaaro">GitHub</a>. <a href="/fuentes.html">Fuentes y licencias</a>.
</footer>
<script>
// Un reproductor a la vez: al tocar uno, se callan los demás y la música de fondo.
document.querySelectorAll(".cancion audio").forEach(a => a.addEventListener("play", () => {{
  document.querySelectorAll(".cancion audio").forEach(b => b !== a && b.pause());
  const fondo = document.getElementById("musica");
  if (fondo?.getAttribute("aria-pressed") === "true") fondo.click();
}}));
</script>
<script src="/js/musica.js?v={v('musica.js')}"></script>
<script src="/js/dock.js?v={v('dock.js')}"></script>
<script src="/js/buscador.js?v={v('buscador.js')}"></script>
</body>
</html>
"""


def main():
    SITIO.mkdir(parents=True, exist_ok=True)
    for viejo in SITIO.glob("*.*"):
        if viejo.name != "index.html":
            viejo.unlink()
    servidor = servir()
    fichas = {}
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        tmp = Path(tmp)
        nav = p.chromium.launch(channel="msedge")
        pagina = nav.new_page()
        arte = grabados(pagina)
        for numero, tema in enumerate(TEMAS, 1):
            disco, notas = tmp / f"{tema}.mid", tmp / f"{tema}-partitura.mid"
            generar(tema, disco, partitura=False)
            generar(tema, notas, partitura=True)
            (SITIO / f"{tema}.mid").write_bytes(disco.read_bytes())
            hoja = disco.with_suffix(".hoja.json")
            h = json.loads(hoja.read_text(encoding="utf-8")) if hoja.exists() else None
            titulo = h["titulo"] if h else TITULOS[tema]
            partitura = completa(notas, titulo)
            partitura.write("musicxml", fp=SITIO / f"{tema}.musicxml")
            # Con muchos pentagramas, una hoja virtual más grande que se achica a A4: menos páginas, pentagramas
            # de unos 5 mm. (Verovio no oculta los pentagramas vacíos de un MusicXML.)
            f = 1.3 if len(partitura.parts) > 6 else 1
            general = paginas(SITIO / f"{tema}.musicxml", int(2100 * f), int(2970 * f), pageMarginTop=80, pageMarginBottom=80,
                              header="auto", footer="auto")
            melodia = ""
            if h:
                hoja_partitura(h).write("musicxml", fp=tmp / f"{tema}-hoja.musicxml")
                melodia = paginas(tmp / f"{tema}-hoja.musicxml", 2100, 60000, adjustPageHeight=True,
                                  header="none", footer="none", pageMarginTop=0, pageMarginBottom=0)[0]
            pie, grabado = arte[tema]
            datos = ficha(tema, h)
            imprimir(pagina, SITIO / f"{tema}.pdf", numero=numero, total=len(TEMAS), titulo=html.escape(titulo),
                     ficha=html.escape(datos), resena=html.escape(TEMAS[tema][5]), grabado=grabado,
                     pie=html.escape(pie), hoja=melodia,
                     sigue="Sigue la partitura general →" if h else "En las páginas que siguen, la partitura general →",
                     partitura="".join(f'<div class="cp-pagina">{s}</div>' for s in general))
            fichas[tema] = (titulo, datos, pie, grabado, len(general) + 1)
            print(tema, f"{len(general) + 1} pág.", *(f"{f.name} {f.stat().st_size // 1024} KB" for f in sorted(SITIO.glob(f"{tema}.*"))))
        nav.close()
    servidor.shutdown()
    (SITIO / "index.html").write_text(pagina_web(fichas), encoding="utf-8")


if __name__ == "__main__":
    main()

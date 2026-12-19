"""Prueba de imprenta: uv run --with playwright python pipeline/edicion.py data/previa-11"""
import argparse
import csv
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SITIO = RAIZ / "site"
PLIEGO = RAIZ / "ediciones/11"
TITULO = "¿Capital de qué?"
BASE = "https://raaaaaro.aheir.com.ar"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def reemplazar(texto, patron, nuevo):
    salida, n = re.subn(patron, lambda _: nuevo, texto, flags=re.S)
    if n != 1:
        raise ValueError(f"Se esperaba una coincidencia de {patron}, hay {n}")
    return salida


def pagina(modelo, ruta, titulo, bajada):
    html = (SITIO / modelo).read_text(encoding="utf-8")
    url = BASE + ruta
    slug = ruta.strip("/").replace("/", "-") or "tapa"
    html = reemplazar(html, r"<title>.*?</title>", f"<title>{escape(titulo)} · raaaaaro</title>")
    html = reemplazar(html, r'<link rel="canonical".*?>', f'<link rel="canonical" href="{url}">')
    for campo, valor in (("description", bajada), ("og:url", url), ("og:title", titulo),
                         ("og:description", bajada), ("og:image", f"{BASE}/og/{slug}.png")):
        tipo = "property" if campo.startswith("og:") else "name"
        tag = f'<meta {tipo}="{campo}"'
        html = reemplazar(html, tag + ".*?>", f'{tag} content="{escape(valor)}">')
    return html


def ficha(ley):
    url = f'https://www.argentina.gob.ar/normativa/nacional/norma-{ley["norma"]}/texto'
    fecha = date.fromisoformat(ley["sancion"]).strftime("%d/%m/%Y")
    lugar = ley["lugar"]
    if not lugar.startswith("Provincia de "):
        lugar += ", " + ley["provincia"]
    return (f'<li><b>{lugar}</b>Capital Nacional {ley["titulo"]} · '
            f'<a href="{url}">Ley {ley["ley"]}</a> · {fecha}</li>')


def grabado(nota):
    return f"""<figure class="croquis">
      <img src="/recortes/{nota['slug']}/grabado.svg" width="600" height="310" alt="{nota['pie']}">
      <figcaption>{nota['pie']}</figcaption>
    </figure>"""


def recorte(destino, nota, siguiente, leyes, fecha):
    slug = nota["slug"]
    carpeta = destino / "recortes" / slug
    carpeta.mkdir()
    shutil.copyfile(PLIEGO / f"{slug}.svg", carpeta / "grabado.svg")
    descarga = ""
    if slug == "doble-capital":
        shutil.copyfile(PLIEGO / "leyes.csv", carpeta / "leyes.csv")
        descarga = '<p><a href="leyes.csv" download>Descargar el listado de las diez leyes (CSV)</a></p>\n    '
    texto = "\n    ".join(f"<p>{escape(p)}</p>" for p in nota["texto"])
    fichas = "\n      ".join(ficha(leyes[num]) for num in nota["leyes"])
    html = pagina("recortes/caju/index.html", f"/recortes/{slug}/", nota["titulo"], nota["bajada"])
    cuerpo = f"""<main class="recorte">
  <article>
    <p class="volanta">{nota['volanta']} · {fecha}</p>
    <h1>{nota['titulo']}</h1>
    <p class="bajada">{nota['bajada']}</p>
    {grabado(nota)}
    {texto}
    <h3>El texto de cada ley</h3>
    <p class="fuente"><strong>Fuente.</strong> Normativa nacional. Cada enlace abre la ley completa. Las fechas son de sanción.</p>
    <ol class="renglones">
      {fichas}
    </ol>
    {descarga}<aside class="compartir" aria-labelledby="pasa-el-dato"
      data-texto="{escape(nota['mensaje'])}" data-fuente="Congreso de la Nación · Normativa nacional"
      data-ilustracion="grabado.svg"></aside>
  </article>
  <p class="volanta">Otro recorte</p>
  <h3><a href="/recortes/{siguiente['slug']}/">{siguiente['titulo']}</a></h3>
  <p><a href="/archivo/11/">La edición completa →</a></p>
</main>"""
    html = reemplazar(html, r'<main class="recorte">.*?</main>', cuerpo)
    (carpeta / "index.html").write_text(html, encoding="utf-8")


def preparar(destino, datos=True, cierre=date(2026, 12, 19)):
    destino = destino.resolve()
    if destino.exists() or destino.is_relative_to(SITIO.resolve()):
        raise ValueError("Elegí un directorio nuevo fuera de site/ para la prueba.")
    excluir = shutil.ignore_patterns("sitemap.xml", *([] if datos else ["data"]))
    shutil.copytree(SITIO, destino, ignore=excluir)
    fecha = f'<time datetime="{cierre}">{cierre.day} de {MESES[cierre.month - 1]} de {cierre.year}</time>'
    with (PLIEGO / "leyes.csv").open(encoding="utf-8") as archivo:
        leyes = {f["ley"]: f for f in csv.DictReader(archivo, delimiter=";")}
    notas = json.loads((PLIEGO / "notas.json").read_text(encoding="utf-8"))
    for i, nota in enumerate(notas):
        recorte(destino, nota, notas[(i + 1) % len(notas)], leyes, fecha)

    def enlace(n):
        return f'<a href="/recortes/{n["slug"]}/">{n["titulo"]}</a>'

    principal = notas[0]
    breves = "\n".join(f"""    <article>
      <p class="volanta">{n['volanta']}</p>
      <h3>{enlace(n)}</h3>
      <p>{n['bajada']}</p>
    </article>""" for n in notas[1:])
    pliego = f"""<div class="cierre meta"><span>N.º 11 · {TITULO} · {fecha}</span><a href="/archivo/">Todas las tapas</a></div>
<main class="tapa edicion">
  <article>
    <p class="volanta">{principal['volanta']}</p>
    <h2>{enlace(principal)}</h2>
    <p class="bajada">{principal['bajada']}</p>
    {grabado(principal)}
    <a class="seguir-nota" href="/recortes/madryn/">Leer la nota →</a>
  </article>
  <div class="breves">
{breves}
    <p class="meta"><a href="/archivo/10/">Anterior · La Argentina entre paréntesis →</a></p>
  </div>
</main>"""
    patron = r'<div class="cierre meta">.*?</main>'
    tapa = pagina("index.html", "/", TITULO, principal["titulo"])
    tapa = reemplazar(tapa, patron, pliego)
    sorteos = "\n      ".join(enlace(n) for n in notas)
    tapa = reemplazar(tapa, '<template id="bolillero">', '<template id="bolillero">\n      ' + sorteos)
    tapa = reemplazar(tapa, "<h2>De otras ediciones</h2>", """<h2>De otras ediciones</h2>
  <p><span class="meta">N.º 10 · Geografía</span> <a href="/recortes/las-palmitas/">Las Palmitas figura en Santiago del Estero, pero fue censada en Catamarca</a></p>
  <p><span class="meta">N.º 10 · Árboles</span> <a href="/recortes/caju/">¿Sigue ahí el cajú de Gaona al 3200?</a></p>""")
    (destino / "index.html").write_text(tapa, encoding="utf-8")
    copia = pagina("archivo/10/index.html", "/archivo/11/", f"Tapa N.º 11: {TITULO}", principal["titulo"])
    copia = reemplazar(copia, patron, pliego).replace("Tapa 10", "Tapa 11")
    (destino / "archivo/11").mkdir()
    (destino / "archivo/11/index.html").write_text(copia, encoding="utf-8")
    indice = destino / "archivo/index.html"
    nueva = f"""  <article>
    <p class="meta">N.º 11 · {fecha}</p>
    <h3><a href="/archivo/11/">{TITULO}</a></h3>
    <p>De la porcelana al asado con cuero: diez leyes que declararon capitales nacionales en la Argentina.</p>
  </article>"""
    html = indice.read_text(encoding="utf-8").replace("  <article>", nueva + "\n  <article>", 1)
    indice.write_text(html, encoding="utf-8")
    return {n["slug"] for n in notas}


if __name__ == "__main__":
    from recortes import generar
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--fecha", type=date.fromisoformat, default=date(2026, 12, 19))
    args = parser.parse_args()
    nuevas = preparar(args.destino, cierre=args.fecha)
    generar(args.destino, nuevas=nuevas, tapas=("index.html", "archivo/11/index.html"))

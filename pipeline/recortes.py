"""uv run --with playwright python pipeline/recortes.py [RUTA_SITIO]

Requiere Edge. No levanta un servidor ni accede a la red. En cada
recortes/<slug>/index.html completa el interior de:

    <aside class="compartir" aria-labelledby="pasa-el-dato"
      data-texto="Mensaje sin URL" data-fuente="Crédito breve"
      data-ilustracion="/dibujos/nota.svg"></aside>

Lee la URL canónica, el titular y .volanta con time. Sin data-fuente
usa .fuente; sin data-ilustracion usa el grabado del slug o el genérico.
Incluir /css/recorte.css en el head y /js/recorte.js al final del body.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlencode, urlsplit

from playwright.sync_api import sync_playwright

SITIO = Path(__file__).resolve().parents[1] / "site"
HOST = "recortes.invalid"
BLOQUE = re.compile(r'''<aside\b[^>]*\bclass=["']compartir["'][^>]*>(.*?)</aside>''', re.S)


def generar(sitio, *, nuevas=None, tapas=()):
    sitio = sitio.resolve()
    notas = sorted((sitio / "recortes").glob("*/index.html"))
    if nuevas is not None:
        notas = [n for n in notas if n.parent.name in nuevas]
    if not notas:
        raise ValueError(f"No hay recortes en {sitio}")

    def servir(ruta):
        url = urlsplit(ruta.request.url)
        if url.netloc != HOST:
            return ruta.abort()
        archivo = (sitio / unquote(url.path).lstrip("/")).resolve()
        if not archivo.is_relative_to(sitio) or not archivo.is_file():
            ruta.abort()
        else:
            ruta.fulfill(path=archivo)

    with sync_playwright() as p:
        # Evitar que Edge mezcle mosaicos de dos cuadros al rasterizar los grabados.
        navegador = p.chromium.launch(channel="msedge", args=["--disable-gpu", "--disable-partial-raster"])
        pagina = navegador.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        pagina.route("**/*", servir)
        pagina.goto(f"https://{HOST}/_historia.html")
        for nota in notas:
            slug = nota.parent.name
            original = nota.read_bytes().decode("utf-8")
            bloque = BLOQUE.search(original)
            if not bloque:
                raise ValueError(f"Falta <aside class=\"compartir\"> en {nota}")
            acciones = pagina.evaluate("componer", [slug, original])
            png = pagina.screenshot(type="png", animations="disabled")
            nota.with_name("historia.png").write_bytes(png)
            if "\r\n" in original:
                acciones = acciones.replace("\n", "\r\n")
            if acciones != bloque[1]:
                nota.write_bytes((original[:bloque.start(1)] + acciones + original[bloque.end(1):]).encode("utf-8"))
            print(f"{slug}: historia.png y enlaces")
        if tapas:
            pagina.set_viewport_size({"width": 1200, "height": 630})
            for archivo in [*notas, *(sitio / ruta for ruta in tapas)]:
                doc = archivo.read_text(encoding="utf-8")
                volanta, titular, imagen = pagina.evaluate("""html => {
                  const doc = new DOMParser().parseFromString(html, "text/html");
                  const meta = key => doc.querySelector(`meta[property="og:${key}"]`).content;
                  return [doc.querySelector(".recorte .volanta")?.textContent || meta("title"),
                          doc.querySelector("article h1, h2").textContent, new URL(meta("image")).pathname];
                }""", doc)
                url = urlencode({"v": volanta, "t": titular})
                pagina.goto(f"https://{HOST}/_og.html?{url}")
                pagina.evaluate("document.fonts.ready")
                pagina.screenshot(path=sitio / "og" / Path(imagen).name, animations="disabled")
        navegador.close()


if __name__ == "__main__":
    generar(Path(sys.argv[1]) if sys.argv[1:] else SITIO)

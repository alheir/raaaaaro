"""python pipeline/test_recortes.py [sitio] verifica la entrega estática sin JS ni red.
uv run --with playwright python pipeline/test_recortes.py --generar prueba además una copia.
"""
import argparse
import html
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit


def comprobar(sitio):
    notas = sorted((sitio / "recortes").glob("*/index.html"))
    assert notas, sitio
    mensajes = set()
    for nota in notas:
        pagina = nota.read_text(encoding="utf-8")
        assert "Pasá el dato" in pagina, nota
        url = f"https://raaaaaro.aheir.com.ar/recortes/{nota.parent.name}/"
        enlaces = [urlsplit(html.unescape(h)) for h in re.findall(r'href="([^"]+)"', pagina)]
        wa, = [parse_qs(e.query) for e in enlaces if e.netloc == "wa.me"]
        x, = [parse_qs(e.query) for e in enlaces if e.netloc == "twitter.com" and e.path == "/intent/tweet"]
        texto = x["text"][0]
        assert texto and texto not in mensajes and texto == html.unescape(re.search(r'data-texto="([^"]+)"', pagina)[1]), nota
        mensajes.add(texto)
        assert x["url"] == [url] and wa["text"] == [f"{texto} {url}"], nota
        assert 'href="historia.png" download=' in pagina, nota
        with nota.with_name("historia.png").open("rb") as archivo:
            assert archivo.read(8) == b"\x89PNG\r\n\x1a\n", nota
            archivo.seek(16)
            assert struct.unpack(">II", archivo.read(8)) == (1080, 1920), nota
    print(f"ok: {len(notas)} recortes")


def probar_copia(sitio):
    with TemporaryDirectory() as tmp:
        copia = Path(tmp)
        for archivo in ("_historia.html", "las-palmitas.svg"):
            shutil.copy(sitio / archivo, copia)
        for carpeta in ("css", "fonts"):
            shutil.copytree(sitio / carpeta, copia / carpeta)
        for slug, dibujo in (("con-dibujo", 'data-ilustracion="/las-palmitas.svg"'), ("sin-dibujo", "")):
            destino = copia / "recortes" / slug
            destino.mkdir(parents=True)
            (destino / "index.html").write_text(f"""
                <link rel="canonical" href="https://raaaaaro.aheir.com.ar/recortes/{slug}/">
                <article>
                <p class="volanta">Archivo · <time>1 de mayo de 2026</time></p>
                <h2>Una nota <em>nueva</em></h2>
                <p class="fuente">Fuente. Redacción</p>
                <aside class="compartir" data-texto="Mirá: {slug} &amp; más" {dibujo}></aside>
                </article>""", encoding="utf-8")
        comando = [sys.executable, Path(__file__).with_name("recortes.py"), copia]
        subprocess.run(comando, check=True)
        comprobar(copia)
        archivos = {p: p.read_bytes() for p in copia.glob("recortes/*/*")}
        assert len({datos for p, datos in archivos.items() if p.suffix == ".png"}) == 2
        subprocess.run(comando, check=True)
        for archivo, datos in archivos.items():
            assert archivo.read_bytes() == datos, archivo
        print("ok: copia reproducible, grabado genérico e ilustración local")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sitio", type=Path, nargs="?", default=Path(__file__).resolve().parents[1] / "site")
    parser.add_argument("--generar", action="store_true")
    args = parser.parse_args()
    comprobar(args.sitio)
    if args.generar:
        probar_copia(args.sitio)

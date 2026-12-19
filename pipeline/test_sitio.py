"""Cada link y recurso interno de site/*.html apunta a un archivo que existe. python pipeline/test_sitio.py"""
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SITE = Path(__file__).resolve().parent.parent / "site"
rotos = []
for html in SITE.glob("**/*.html"):
    if html.name.startswith("_"):
        continue
    contenido = html.read_text(encoding="utf-8")
    if html.parent.parent == SITE / "recortes":
        url = f"https://raaaaaro.aheir.com.ar/recortes/{html.parent.name}/"
        imagen = f"og/recortes-{html.parent.name}.png"
        assert f'rel="canonical" href="{url}"' in contenido, html
        assert f'property="og:url" content="{url}"' in contenido, html
        assert f'property="og:image" content="https://raaaaaro.aheir.com.ar/{imagen}"' in contenido, html
        assert (SITE / imagen).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", imagen
        assert '<time datetime="' in contenido and 'class="fuente"' in contenido, html
        whatsapp = re.search(r'href="https://wa.me/\?([^"]+)"', contenido)
        assert whatsapp and parse_qs(whatsapp[1])["text"][0].endswith(url), html
    for ref in re.findall(r'(?:href|src)="([^"]+)"', contenido):
        u = urlsplit(ref)
        # externos, anclas y /data/ (los datos los genera el pipeline, no están en el repo) no se chequean
        if u.scheme or u.netloc or ref.startswith(("#", "mailto:", "/data/")) or "${" in ref:
            continue
        destino = (SITE / u.path.lstrip("/")) if u.path.startswith("/") else (html.parent / u.path)
        if destino.is_dir() or u.path.endswith("/"):
            destino = destino / "index.html"
        if not destino.exists():
            rotos.append(f"{html.relative_to(SITE)} -> {ref}")
assert not rotos, "\n".join(rotos)
print("ok", len(list(SITE.glob("**/*.html"))), "páginas")

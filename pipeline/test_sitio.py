"""Cada link y recurso interno de site/*.html apunta a un archivo que existe. python pipeline/test_sitio.py"""
import re
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent.parent / "site"
rotos = []
for html in SITE.glob("**/*.html"):
    if html.name.startswith("_"):
        continue
    for ref in re.findall(r'(?:href|src)="([^"]+)"', html.read_text(encoding="utf-8")):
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

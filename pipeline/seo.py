"""Datos estructurados (JSON-LD) para buscadores, a partir de lo que cada página ya declara en su <head>.

Las notas llevan NewsArticle (titular, bajada, imagen og y fecha del primer commit); la tapa, WebSite.
Reescribe el bloque si ya estaba, así que se puede correr siempre. Lo corre deploy.sh.
Uso: python pipeline/seo.py
"""
import html
import json
import re
import subprocess
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE = "https://raaaaaro.aheir.com.ar"
EDITOR = {"@type": "Organization", "name": "raaaaaro", "url": BASE + "/",
          "logo": {"@type": "ImageObject", "url": BASE + "/favicon-192.png"}}
BLOQUE = re.compile(r'\n?<script type="application/ld\+json">.*?</script>', re.S)


def meta(s: str, patron: str) -> str:
    m = re.search(patron, s, re.S)
    return html.unescape(m.group(1)) if m else ""


def publicada(ruta: Path) -> str:
    """Fecha del commit que agregó la página; hoy, si todavía no está en git."""
    out = subprocess.run(["git", "log", "--diff-filter=A", "--follow", "--format=%cs", "--", str(ruta)],
                         cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split()
    return out[-1] if out else date.today().isoformat()


def datos(ruta: Path, s: str) -> dict | None:
    rel = ruta.relative_to(RAIZ / "site").as_posix()
    url = meta(s, r'<link rel="canonical" href="([^"]+)"')
    descripcion = meta(s, r'<meta name="description" content="([^"]*)"')
    if rel == "index.html":
        return {"@context": "https://schema.org", "@type": "WebSite", "name": "raaaaaro", "url": url,
                "description": descripcion, "inLanguage": "es-AR", "publisher": EDITOR}
    if '<p class="marca">' not in s:  # archivo, fuentes, 404: no son notas
        return None
    return {"@context": "https://schema.org", "@type": "NewsArticle",
            "headline": meta(s, r'<meta property="og:title" content="([^"]*)"'), "description": descripcion,
            "image": [meta(s, r'<meta property="og:image" content="([^"]*)"')], "url": url, "mainEntityOfPage": url,
            "datePublished": publicada(ruta), "inLanguage": "es-AR", "author": EDITOR, "publisher": EDITOR}


def main() -> None:
    cambiadas = 0
    for ruta in sorted((RAIZ / "site").rglob("*.html")):
        if ruta.name.startswith("_"):
            continue
        s = ruta.read_text(encoding="utf-8")
        d = datos(ruta, s)
        nuevo = BLOQUE.sub("", s)
        if d:
            # "</" escapado para que el JSON no pueda cerrar el <script>
            js = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            nuevo = nuevo.replace("</head>", f'<script type="application/ld+json">{js}</script>\n</head>', 1)
        if nuevo != s:
            ruta.write_text(nuevo, encoding="utf-8")
            cambiadas += 1
    print(f"seo: {cambiadas} páginas actualizadas")


if __name__ == "__main__":
    main()

"""Imágenes para redes (1200x630), una por página, a partir de site/_og.html.

Uso, con el sitio servido en localhost:8765: python pipeline/og.py site
Toma la volanta y el titular de cada index.html y actualiza su og:image.
"""
import re, subprocess, sys, html, urllib.parse
from pathlib import Path
EDGE = r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
site = Path(sys.argv[1])
pags = [p for p in sorted(site.glob("**/index.html")) if "_" not in p.as_posix()]
for p in pags:
    s = p.read_text(encoding="utf-8")
    rel = p.parent.relative_to(site).as_posix()
    slug = "tapa" if rel == "." else rel.replace("/", "-")
    texto = lambda pat: html.unescape(re.sub(r"<[^>]+>", "", (re.search(pat, s, re.S) or [None, ""])[1])).strip()
    v = texto(r'<p class="volanta">(.*?)</p>')
    t = texto(r"<h2[^>]*>(.*?)</h2>")
    if slug == "tapa":
        v, t = "Datos públicos argentinos", "Las rarezas de los datos abiertos del Estado, en formato de diario"
    url = "http://localhost:8765/_og.html?" + urllib.parse.urlencode({"v": v, "t": t})
    out = site / "og" / f"{slug}.png"
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,630",
                    "--virtual-time-budget=4000", f"--screenshot={out.resolve()}", url], capture_output=True, timeout=90)
    # og:image de la página
    nueva = f"https://raaaaaro.aheir.com.ar/og/{slug}.png"
    s2 = re.sub(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{nueva}">', s)
    p.write_text(s2, encoding="utf-8")
    print(slug, out.exists(), "|", v, "|", t[:60])

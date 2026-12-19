"""Escribe site/sitemap.xml con las páginas versionadas y la fecha de su último commit. Lo corre deploy.sh."""
import subprocess
from pathlib import Path

BASE = "https://raaaaaro.aheir.com.ar/"
raiz = Path(__file__).resolve().parent.parent
paginas = subprocess.run(["git", "ls-files", "site/*.html", "site/**/index.html"], cwd=raiz,
                         capture_output=True, text=True, check=True).stdout.split()
urls = []
for p in sorted(paginas):
    if p.endswith("404.html") or Path(p).name.startswith("_"):
        continue
    fecha = subprocess.run(["git", "log", "-1", "--format=%cs", "--", p], cwd=raiz,
                           capture_output=True, text=True, check=True).stdout.strip()
    ruta = p.removeprefix("site/").removesuffix("index.html")
    urls.append(f"  <url><loc>{BASE}{ruta}</loc><lastmod>{fecha}</lastmod></url>")
(raiz / "site" / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
print(f"sitemap.xml: {len(urls)} páginas")

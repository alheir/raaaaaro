"""Una foto por especie para la nota de los árboles, de Wikimedia Commons.

Toma la imagen principal del artículo de cada especie (Wikipedia en español y, si no hay, en inglés), se queda
solo con licencias libres (CC BY, CC BY-SA, CC0, dominio público), baja una copia chica a site/img/arboles/
y anota autor y licencia en site/data/arboles_fotos.json. Las que no tienen foto usable quedan afuera.
Uso: python pipeline/arboles_fotos.py   (solo biblioteca estándar; las ya bajadas no se piden de nuevo)
"""

import html
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATOS = ROOT / "site" / "data" / "arboles.json"
SALIDA = ROOT / "site" / "data" / "arboles_fotos.json"
CARPETA = ROOT / "site" / "img" / "arboles"
UA = {"User-Agent": "arboles-fotos/1.0 (python-urllib)"}
LIBRES = re.compile(r"^(cc[ -]by|cc0|public domain|pd|fal|free art)", re.I)


# el censo trae algunos nombres mal escritos; para buscar en Wikipedia se usa el correcto
GRAFIA = {"Butya capitata": "Butia capitata", "Aloysia citriadora": "Aloysia citrodora", "Cajanus cajana": "Cajanus cajan",
          "Carica Papaya": "Carica papaya", "Erythryna poepiggiana": "Erythrina poeppigiana",
          "Evonymus japonica": "Euonymus japonicus", "Eucalyptus globulus var. globulus": "Eucalyptus globulus",
          "Buxus sempervirens variegata": "Buxus sempervirens"}


def pedir(url: str) -> bytes:
    for intento in range(5):
        time.sleep(1.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or intento == 4:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 30))


def api(base: str, **q) -> dict:
    return json.loads(pedir(f"{base}/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", **q})))


def portada(especie: str) -> str | None:
    """Nombre del archivo de la imagen principal del artículo de la especie."""
    for wiki in ("https://es.wikipedia.org", "https://en.wikipedia.org"):
        especie = GRAFIA.get(especie, especie)
        for titulo in dict.fromkeys((especie, especie.replace(" x ", " × "))):
            paginas = api(wiki, titles=titulo, redirects=1, prop="pageimages", piprop="name")["query"].get("pages", {})
            for p in paginas.values():
                if p.get("pageimage", "").lower().endswith((".jpg", ".jpeg")):
                    return p["pageimage"]
    return None


def limpio(x: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(x or ""))).split())


def achicar(ruta: Path) -> None:
    """Commons manda miniaturas pesadas: 420 px de ancho y JPEG más comprimido (ffmpeg)."""
    tmp = ruta.with_suffix(".tmp.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ruta), "-vf", "scale='min(420,iw)':-2",
                    "-q:v", "7", str(tmp)], check=True)
    tmp.replace(ruta)


def autor(x: str) -> str:
    """'No machine-readable author provided. Velela assumed (based on copyright claims).' -> 'Velela'."""
    m = re.match(r"No machine-readable author provided\. (.+?) assumed", x)
    return m.group(1) if m else x


def slug(especie: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", especie.lower()).strip("-")


def main() -> None:
    d = json.loads(DATOS.read_text(encoding="utf-8"))
    especies = sorted({e["especie"] for e in d["ejemplares"]} | {e for e, _ in d["top"]})
    previas = json.loads(SALIDA.read_text(encoding="utf-8")) if SALIDA.exists() else {}
    CARPETA.mkdir(parents=True, exist_ok=True)
    fotos = {}
    for especie in especies:
        if especie in previas and (ROOT / "site" / previas[especie]["foto"].lstrip("/")).exists():
            fotos[especie] = {**previas[especie], "autor": autor(previas[especie]["autor"])}
            continue
        archivo = portada(especie)
        if not archivo:
            print(f"sin foto: {especie}")
            continue
        paginas = api("https://commons.wikimedia.org", titles=f"File:{archivo}", prop="imageinfo",
                      iiprop="url|extmetadata", iiurlwidth=420)["query"]["pages"]
        info = next(iter(paginas.values())).get("imageinfo", [None])[0]
        if not info:
            print(f"no está en Commons: {especie} ({archivo})")
            continue
        meta = {k: limpio(v.get("value")) for k, v in info["extmetadata"].items()}
        licencia = meta.get("LicenseShortName", "")
        if not LIBRES.match(licencia):
            print(f"licencia no libre: {especie} ({licencia})")
            continue
        destino = CARPETA / f"{slug(especie)}.jpg"
        destino.write_bytes(pedir(info["thumburl"]))
        achicar(destino)
        fotos[especie] = {"foto": f"/img/arboles/{destino.name}", "autor": autor(meta.get("Artist") or "autor sin nombre"),
                          "licencia": licencia, "licencia_url": meta.get("LicenseUrl", ""), "fuente": info["descriptionurl"]}
        print(f"ok: {especie} ({licencia}, {destino.stat().st_size // 1024} KB)")
        SALIDA.write_text(json.dumps(fotos, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    SALIDA.write_text(json.dumps(fotos, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    print(f"{len(fotos)} de {len(especies)} especies con foto")


if __name__ == "__main__":
    main()

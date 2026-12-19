"""Los árboles solitarios: especies con un solo ejemplar en las veredas de la Ciudad de Buenos Aires.

Fuente: censo de arbolado público lineal 2017-2018, Buenos Aires Data (GCBA).
Uso: uv run pipeline/arboles.py  ->  site/data/arboles.json
Solo biblioteca estándar.
"""

import csv
import json
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "arbolado" / "2017.csv"
URL = ("https://cdn.buenosaires.gob.ar/datosabiertos/datasets/atencion-ciudadana/"
       "arbolado-publico-lineal/arbolado-publico-lineal-2017-2018.csv")
OUT = ROOT / "site" / "data" / "arboles.json"


def especie(x: str) -> str:
    """'schefflera digitata ' -> 'Schefflera digitata'."""
    x = " ".join(x.split())
    return x[:1].upper() + x[1:]


def main() -> None:
    if not RAW.exists() or RAW.stat().st_size < 1_000_000:
        RAW.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=900) as r, open(RAW, "wb") as f:
            f.write(r.read())
    filas = list(csv.DictReader(open(RAW, encoding="utf-8")))
    for f in filas:
        f["especie"] = especie(f["nombre_cientifico"])
    cuenta = Counter(f["especie"] for f in filas if f["especie"])
    # solo especies con nombre completo: "Ulmus sp." o "Cactus" no son una especie identificada
    solas = sorted(f for f in cuenta if cuenta[f] == 1)
    identificadas = [e for e in solas if len(e.split()) >= 2 and not e.endswith(" sp.")]
    ejemplares = []
    for f in filas:
        if f["especie"] in identificadas:
            ejemplares.append({"especie": f["especie"], "direccion": f["direccion_normalizada"].title(),
                               "comuna": f["comuna"], "altura": float(f["altura_arbol"] or 0),
                               "lat": round(float(f["lat"]), 6), "lon": round(float(f["long"]), 6)})
    ejemplares.sort(key=lambda e: e["especie"])
    out = {
        "fuente": "Censo de arbolado público lineal 2017-2018, Buenos Aires Data (GCBA)",
        "arboles": len(filas),
        "especies": len(cuenta),
        "top": cuenta.most_common(5),
        "solitarias": len(solas),
        "ejemplares": ejemplares,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{OUT}: {len(filas)} árboles, {len(cuenta)} especies, {len(solas)} con un solo ejemplar "
          f"({len(identificadas)} identificadas), top {cuenta.most_common(1)}")


if __name__ == "__main__":
    assert especie("  schefflera  digitata ") == "Schefflera digitata"
    main()

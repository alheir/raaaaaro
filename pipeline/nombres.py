"""La curva de cada nombre de pila, 1922-2024: cuántos de cada 10.000 nombres anotados en el año.

Dos registros de datos.gob.ar (CC-BY 4.0). El histórico (1922-2015) cuenta nombres completos y suma de más, incluso más que los
nacimientos de cada año, pero parejo: comparado con el del RENAPER (2012-2024, nombre por nombre, con metodología publicada),
las proporciones de los 300 nombres más comunes coinciden. Por eso se publican proporciones y nunca cantidades.
Hasta 2011 se usa el histórico y desde 2012, el del RENAPER. comparar() vuelve a hacer el control en cada corrida.

Uso: uv run pipeline/nombres.py  ->  site/data/nombres.json. Corrida manual, una vez por año. Solo biblioteca estándar.
"""
import csv
import io
import json
import statistics
import unicodedata
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / "data/nombres"
OUT = RAIZ / "site/data/nombres.json"
HISTORICO = "https://infra.datos.gob.ar/catalog/otros/dataset/2/distribution/2.1/download/historico-nombres.zip"
RENAPER = "https://datosabiertos.renaper.gob.ar/nombres_propios_provincia_anio_2012_2024.csv"
EMPALME = 2012
MINIMO, MINIMO_ANIO = 200, 5  # nombres con menos casos en total no se publican; un año con menos de cinco va en cero
VACIAS = {"de", "del", "la", "las", "los", "el", "y", "e", "da", "do", "dos", "nombre", "unico"}


def bajar(url: str, nombre: str) -> bytes:
    ruta = CACHE / nombre
    if not ruta.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "raaaaaro (datos abiertos)"}), timeout=180) as r:
            ruta.write_bytes(r.read())
    return ruta.read_bytes()


def palabras(nombre: str) -> set[str]:
    """«María de los Ángeles» -> {maria, angeles}. La ñ se conserva."""
    t = unicodedata.normalize("NFD", nombre.lower().replace("ñ", "\0"))
    t = "".join(c for c in t if not unicodedata.combining(c)).replace("\0", "ñ")
    return {p for p in t.replace("-", " ").replace(".", " ").split() if p.isalpha() and len(p) > 1 and p not in VACIAS}


def contar(filas) -> dict[int, Counter]:
    """filas: (nombre, cantidad, año)"""
    cuenta = defaultdict(Counter)
    for nombre, cantidad, anio in filas:
        for p in palabras(nombre):
            cuenta[int(anio)][p] += int(cantidad)
    return cuenta


def cada_diez_mil(c: Counter) -> dict[str, float]:
    total = sum(c.values())
    return {n: 1e4 * v / total for n, v in c.items() if v >= MINIMO_ANIO}


def comparar(viejo: dict[int, Counter], nuevo: dict[int, Counter]) -> None:
    for a in sorted(viejo.keys() & nuevo.keys()):
        v, n = cada_diez_mil(viejo[a]), cada_diez_mil(nuevo[a])
        razon = sorted(v.get(x, 0) / n[x] for x in sorted(n, key=n.get)[-300:])
        print(f"{a}: histórico/RENAPER, mediana {statistics.median(razon):.2f}; de {razon[15]:.2f} a {razon[-16]:.2f} en el 90 % central")
        assert .9 < razon[15] and razon[-16] < 1.1, a


def armar(viejo: dict[int, Counter], nuevo: dict[int, Counter]) -> dict:
    cuenta = {a: c for a, c in viejo.items() if a < EMPALME} | {a: c for a, c in nuevo.items() if a >= EMPALME}
    anios = sorted(cuenta)
    assert anios == list(range(anios[0], anios[-1] + 1)), anios
    total = Counter()
    for c in cuenta.values():
        total.update(c)
    partes = [cada_diez_mil(cuenta[a]) for a in anios]
    return {"desde": anios[0], "nombres": {n: [round(10 * p.get(n, 0)) for p in partes] for n in sorted(total) if total[n] >= MINIMO}}


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(bajar(HISTORICO, "historico.zip"))) as z:
        viejo = contar((r["nombre"], r["cantidad"], r["anio"]) for r in csv.DictReader(io.TextIOWrapper(z.open("historico-nombres.csv"), "utf-8-sig")))
    nuevo = contar((r["nombre"], r["cantidad"], r["anio"]) for r in csv.DictReader(io.StringIO(bajar(RENAPER, "renaper.csv").decode("utf-8-sig"))))
    comparar(viejo, nuevo)
    d = armar(viejo, nuevo)
    OUT.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{OUT}: {len(d['nombres'])} nombres desde {d['desde']}, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

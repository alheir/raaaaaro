"""Geografía rara: nombres y distancias de los asentamientos argentinos (BAHRA).

Fuente: Base de Asentamientos Humanos de la República Argentina (BAHRA), vía datos.gob.ar.
Uso: uv run pipeline/geografia.py  ->  site/data/geografia.json y site/data/lugares.json
Solo biblioteca estándar.
"""

import csv
import json
import math
import re
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "bahra" / "localidades.csv"
URL = ("https://datos.energia.gob.ar/dataset/91b12d26-7dfa-4380-9a50-e92988621d5f/resource/"
       "f125ca99-9aa8-46bc-b453-26a5471ff9ef/download/localidades_bahra.csv")
OUT = ROOT / "site" / "data" / "geografia.json"
MENORES = {"De", "Del", "La", "Las", "Los", "Y", "El", "En"}
# BAHRA viene sin tildes; los nombres de provincia sí se pueden reponer
TILDES = {"Cordoba": "Córdoba", "Rio Negro": "Río Negro", "Tucuman": "Tucumán", "Neuquen": "Neuquén",
          "Entre Rios": "Entre Ríos", "Ciudad de Buenos Aires": "Ciudad de Buenos Aires",
          "Tierra del Fuego": "Tierra del Fuego, Antártida e Islas del Atlántico Sur"}


def titulo(x: str) -> str:
    return " ".join(w.lower() if i and w in MENORES else w for i, w in enumerate(x.title().split()))


def km(a, b) -> float:
    """Distancia sobre la esfera entre dos (lat, lon), en km."""
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def vecino(puntos):
    """Para cada punto, distancia al más cercano. Grilla de 0,5°, se busca en anillos hasta asegurar el mínimo."""
    celda = 0.5
    grilla = defaultdict(list)
    for i, (la, lo) in enumerate(puntos):
        grilla[(int(la // celda), int(lo // celda))].append(i)
    res = []
    for i, p in enumerate(puntos):
        ci, cj = int(p[0] // celda), int(p[1] // celda)
        mejor, r = math.inf, 0
        while True:
            for di in range(-r, r + 1):
                for dj in range(-r, r + 1):
                    if max(abs(di), abs(dj)) != r:
                        continue
                    for j in grilla.get((ci + di, cj + dj), ()):
                        if j != i:
                            mejor = min(mejor, km(p, puntos[j]))
            # un anillo r garantiza todo lo que esté a menos de r celdas (~55 km por celda en latitud)
            if mejor <= r * celda * 111 * math.cos(math.radians(abs(p[0]))) or r > 40:
                break
            r += 1
        res.append(mejor)
    return res


def leer(archivo):
    filas = []
    for x in csv.DictReader(archivo):
        lon, lat = json.loads(x["geojson"])["coordinates"]
        prov = titulo(x["nom_prov"])
        filas.append({"nombre": x["nombre"], "provincia": TILDES.get(prov, prov), "depto": titulo(x["nom_depto"]),
                      "tipo": x["tipo"].capitalize(), "fuente": x["fuente"], "lat": round(lat, 5), "lon": round(lon, 5)})
    return filas


def indice_lugares(filas):
    """Una fila por registro original. Solo se codifican los campos repetidos."""
    zonas, tipos, fuentes, variantes = {}, {}, {}, {}
    lugares, por_base = [], defaultdict(list)
    for i, f in enumerate(filas):
        nombre = f["nombre"]
        base = nombre.partition("(")[0].strip() or nombre
        if base != nombre:
            variantes[nombre] = base
        por_base[base].append(i)
        zona = zonas.setdefault((f["provincia"], f["depto"]), len(zonas))
        tipo = tipos.setdefault(f["tipo"], len(tipos))
        fuente = fuentes.setdefault(f["fuente"], len(fuentes))
        lugares.append([nombre, zona, tipo, fuente, f["lat"], f["lon"]])

    # En la ficha se muestran TODOS los pares a menos de 1 km, aun dentro
    # de una misma provincia. Una cercanía no implica que sean el mismo lugar.
    cercanos = defaultdict(list)
    for grupo in por_base.values():
        for pos, i in enumerate(grupo):
            for j in grupo[:pos]:
                d = km(lugares[i][-2:], lugares[j][-2:])
                if d < 1:
                    cercanos[i].append([j, round(d * 1000)])
                    cercanos[j].append([i, round(d * 1000)])
    return {"zonas": [list(z) for z in zonas], "tipos": list(tipos), "fuentes": list(fuentes),
            "variantes": variantes, "cercanos": cercanos, "lugares": lugares}


def main() -> None:
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, RAW)
    with RAW.open(encoding="utf-8") as archivo:
        filas = leer(archivo)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.with_name("lugares.json").write_text(
        json.dumps(indice_lugares(filas), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # El resumen histórico sigue usando el nombre completo, sin quitar paréntesis.
    for f in filas:
        f["nombre"] = titulo(f["nombre"])

    # el mismo nombre en más provincias
    provs = defaultdict(set)
    for f in filas:
        provs[f["nombre"]].add(f["provincia"])
    veces = Counter(f["nombre"] for f in filas)
    repetidos = [{"nombre": n, "veces": veces[n], "provincias": len(provs[n])}
                 for n in sorted(veces, key=lambda n: (-len(provs[n]), -veces[n]))[:15]]

    # los nombres más cortos (sin abreviaturas con punto)
    cortos = sorted((f for f in filas if "." not in f["nombre"]), key=lambda f: (len(f["nombre"]), f["nombre"]))[:12]

    # el más aislado: el que tiene a su vecino más cercano más lejos
    dist = vecino([(f["lat"], f["lon"]) for f in filas])
    for f, d in zip(filas, dist):
        f["vecino_km"] = round(d, 1)
    antartida = lambda f: "Atlantico Sur" in f["depto"]
    aislados = sorted((f for f in filas if not antartida(f)), key=lambda f: -f["vecino_km"])[:12]
    antarticos = sorted((f for f in filas if antartida(f)), key=lambda f: -f["vecino_km"])

    # "Kilómetro 1103": los parajes que se llaman como un mojón del ferrocarril o la ruta
    kms = []
    for f in filas:
        m = re.match(r"^(?:Kil[oó]metro|Km\.?)\s*(\d+)", f["nombre"], re.I)
        if m:
            kms.append(f | {"km": int(m.group(1))})
    kms.sort(key=lambda f: -f["km"])

    # mismo nombre, distinta provincia, a menos de 1 km: casi siempre es el mismo lugar anotado en dos provincias
    # (por ejemplo, la localidad según INDEC y su escuela según Educación). Lo raro es el registro, no el pueblo.
    por_nombre = defaultdict(list)
    for f in filas:
        por_nombre[f["nombre"]].append(f)
    pares = []
    for n, fs in por_nombre.items():
        for i in range(len(fs)):
            for j in range(i + 1, len(fs)):
                a, b = fs[i], fs[j]
                if a["provincia"] != b["provincia"]:
                    pares.append((km((a["lat"], a["lon"]), (b["lat"], b["lon"])), a, b))
    pares.sort(key=lambda p: p[0])
    vistos, cercanos = set(), []  # un solo par por nombre: el más cercano
    for d, a, b in pares:
        if d < 1 and a["nombre"] not in vistos:
            vistos.add(a["nombre"])
            cercanos.append({"nombre": a["nombre"], "km": round(d, 2), "a": a, "b": b})
    limites = Counter(" y ".join(sorted((c["a"]["provincia"], c["b"]["provincia"]))) for c in cercanos)

    out = {
        "fuente": "BAHRA, Base de Asentamientos Humanos de la República Argentina (datos.gob.ar)",
        "asentamientos": len(filas),
        "repetidos": repetidos,
        "cortos": cortos,
        "aislados": aislados,
        "antarticos": antarticos,
        "kilometros": {"total": len(kms), "top": kms[:10]},
        "dos_provincias": {"total": len(cercanos), "limites": limites.most_common(5), "top": cercanos[:12]},
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{OUT}: {len(filas)} asentamientos, aislado {aislados[0]['nombre']} ({aislados[0]['vecino_km']} km), "
          f"{len(kms)} kilómetros, {len(cercanos)} lugares en dos provincias {limites.most_common(3)}")


if __name__ == "__main__":
    km_ba_mdq = km((-34.6037, -58.3816), (-38.0055, -57.5426))
    assert 380 < km_ba_mdq < 390, km_ba_mdq  # Buenos Aires – Mar del Plata, ~385 km en línea recta
    main()

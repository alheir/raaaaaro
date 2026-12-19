"""Transporte: transacciones con SUBE por día y por línea, en todo el país.

Fuente: Ministerio de Transporte, "SUBE - Cantidad de transacciones (usos) por fecha" (datos.gob.ar).
Uso: uv run pipeline/sube.py  ->  site/data/sube.json

Rarezas de la última semana: cada línea se compara con lo que suele hacer el mismo día de la
semana (mediana de las 8 semanas anteriores) y, para descontar feriados y lluvias, con lo que
hizo en esos días el total de su provincia.
"""

import csv
import io
import json
import os
import re
import statistics
import unicodedata
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

URL = "https://archivos-datos.transporte.gob.ar/upload/Dat_Ab_Usos/dat-ab-usos-{}.csv"
OUT = Path(os.environ.get("RAAAAARO_OUT_SUBE") or Path(__file__).resolve().parent.parent / "site" / "data" / "sube.json")
SEMANAS_BASE = 8
MIN_BASE_SEMANA = 7000  # usos esperados en la semana: debajo de eso, una línea chica salta por cualquier cosa
TOP = 15


def filas(anio: int):
    req = urllib.request.Request(URL.format(anio), headers={"User-Agent": "raaaaaro (datos abiertos)"})
    with urllib.request.urlopen(req, timeout=600) as r:
        yield from csv.DictReader(io.TextIOWrapper(r, encoding="utf-8-sig"))


TRENES = {"SAR": "Sarmiento", "SANM": "San Martín", "BELG": "Belgrano", "MIT": "Mitre", "URQ": "Urquiza"}


def sin_tildes(x: str) -> str:
    return unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode()


MENORES = {"De", "Del", "La", "Las", "Los", "Y", "El"}


def titulo(x: str) -> str:
    return " ".join(w.lower() if i and w in MENORES else w for i, w in enumerate(x.title().split()))


def nombre(linea: str, tipo: str) -> str:
    """'BSAS_LINEA_388' -> 'Línea 388', 'LINEA_104_CAT' -> 'Línea 104', 'FFCC_SANM' -> 'Tren San Martín'."""
    if tipo == "TREN" or re.match(r"F?FCC", linea, re.I):
        resto = re.sub(r"^F?FCC[- ]*|\bTREN\b", " ", linea.replace("_", " "), flags=re.I)
        return "Tren " + " ".join(TRENES.get(w.upper(), w.title()) for w in resto.split()).strip(" -")
    if tipo == "SUBTE":
        return "Premetro" if "PREMETRO" in linea.upper() else "Subte " + re.sub(r"^.*(?:LINEA|SUBTE)[_ ]*", "", linea, flags=re.I)
    n = re.sub(r"^(BSAS_)?L[IÍ]NEA[_ ]*", "", linea, flags=re.I)
    n = re.sub(r"_[A-Z]+$", "", n).replace("_", " ").strip()
    n = re.sub(r"^0+(?=\d)", "", n)
    if re.search(r"[A-ZÁÉÍÓÚÑ]{3,}", n):  # nombres de recorrido en mayúsculas: "PARANA - VIALE" -> "Parana - Viale"
        n = titulo(n)
    return ("Lancha " if tipo == "LANCHAS" else "Línea ") + n


def lugar(provincia: str, municipio: str, tipo: str) -> str:
    if municipio and municipio not in ("SN", "SD"):
        return f"{titulo(municipio)}, {titulo(provincia)}"
    if provincia in ("", "JN"):
        return {"SUBTE": "Ciudad de Buenos Aires", "TREN": "Trenes nacionales"}.get(tipo, "Área metropolitana de Buenos Aires")
    return titulo(provincia)


def escribir(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(ruta)


def ultima_semana(total):
    """El último día suele venir incompleto: exigimos el 60% del mismo día de la semana anterior."""
    for d in sorted(total, reverse=True):
        fin = date.fromisoformat(d)
        anterior = total.get((fin - timedelta(days=7)).isoformat(), 0)
        if total[d] > 0 and total[d] >= 0.6 * anterior:
            return [(fin - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    return []


def clasificar(lineas):
    """Contar sobre todas las fichas elegibles, antes de recortar cada lista."""
    grupos = {"caidas": [], "subas": [], "sin_registros": []}
    for r in lineas:
        if r["esperado"] < MIN_BASE_SEMANA:
            continue
        if r["real"] == 0:
            grupos["sin_registros"].append(r)
        elif r["rel"] is not None:
            if r["rel"] < 0.8:
                grupos["caidas"].append(r)
            elif r["rel"] > 1.25:
                grupos["subas"].append(r)
    grupos["caidas"].sort(key=lambda r: r["rel"])
    grupos["subas"].sort(key=lambda r: r["rel"], reverse=True)
    grupos["sin_registros"].sort(key=lambda r: r["esperado"], reverse=True)
    return {
        "totales": {k: len(v) for k, v in grupos.items()},
        **{k: v[:TOP] for k, v in grupos.items()},
    }


def main() -> None:
    hoy = date.today()
    total = defaultdict(int)  # fecha -> usos del país
    prelim = set()
    linea = defaultdict(lambda: defaultdict(int))  # clave -> fecha -> usos
    prov = defaultdict(lambda: defaultdict(int))  # provincia -> fecha -> usos
    info = {}
    desde_lineas = (hoy - timedelta(days=7 * (SEMANAS_BASE + 3))).isoformat()
    for anio in sorted({hoy.year - 1, hoy.year}):
        try:
            it = filas(anio)
            for f in it:
                d, n = f["DIA_TRANSPORTE"], int(f["CANTIDAD"] or 0)
                total[d] += n
                if f["DATO_PRELIMINAR"] == "SI":
                    prelim.add(d)
                if d >= desde_lineas:
                    k = (f["NOMBRE_EMPRESA"].strip(), f["LINEA"].strip(), f["PROVINCIA"].strip(), f["MUNICIPIO"].strip())
                    linea[k][d] += n
                    prov[k[2]][d] += n
                    info[k] = (f["TIPO_TRANSPORTE"], f["JURISDICCION"], f["AMBA"])
        except urllib.error.HTTPError as e:  # el archivo del año nuevo tarda unos días en aparecer
            if anio != hoy.year:
                raise
            print(f"{anio}: {e}")

    semana = ultima_semana(total)
    if not semana:
        raise ValueError("SUBE no informó transacciones; se conservan los archivos anteriores")
    fin = semana[-1]

    def base(serie, d):  # mediana del mismo día de la semana en las semanas anteriores
        dd = date.fromisoformat(d)
        return statistics.median(serie.get((dd - timedelta(days=7 * w)).isoformat(), 0) for w in range(1, SEMANAS_BASE + 1))

    ratio_prov = {}
    for p, s in prov.items():
        esp = sum(base(s, d) for d in semana)
        ratio_prov[p] = sum(s.get(d, 0) for d in semana) / esp if esp else None

    def ficha(k, s):
        esp = sum(base(s, d) for d in semana)
        real = sum(s.get(d, 0) for d in semana)
        ajuste = ratio_prov[k[2]]
        return {
            "id": re.sub(r"[^a-z0-9]+", "-", sin_tildes(f"{k[1]} {k[2]} {k[3]}").lower()).strip("-"),
            "nombre": nombre(k[1], info[k][0]), "lugar": lugar(k[2], k[3], info[k][0]),
            "empresa": k[0], "linea": k[1], "provincia": k[2], "municipio": k[3],
            "tipo": info[k][0], "jurisdiccion": info[k][1], "amba": info[k][2] == "SI",
            "real": real, "esperado": round(esp),
            "rel_cruda": round(real / esp, 3) if real and esp else None,
            "rel": round((real / esp) / ajuste, 3) if real and esp and ajuste else None,
            "dias": [s.get(d, 0) for d in semana], "base": [round(base(s, d)) for d in semana],
        }

    todas = [ficha(k, s) for k, s in linea.items() if any(s.get(d) for d in semana) or sum(base(s, d) for d in semana)]
    vistos = defaultdict(int)  # misma línea con dos empresas: id con sufijo
    for f in todas:
        vistos[f["id"]] += 1
        if vistos[f["id"]] > 1:
            f["id"] += f"-{vistos[f['id']]}"

    # Se conservan las claves históricas "viajes" y "viajes_semana": cuentan usos.
    serie = [[d, total[d]] for d in sorted(total) if d <= fin]
    rel_dia = []
    for d, n in serie[7 * SEMANAS_BASE:]:
        b = base(total, d)
        if b:
            rel_dia.append({"fecha": d, "viajes": n, "rel": round(n / b, 3)})
    rel_dia.sort(key=lambda x: x["rel"])

    ult = {k: s for k, s in linea.items() if any(s.get(d) for d in semana)}
    prom = sorted(((sum(s.get(d, 0) for d in semana) / 7, k) for k, s in ult.items()), reverse=True)
    def fila(p, k): return {"nombre": nombre(k[1], info[k][0]), "lugar": lugar(k[2], k[3], info[k][0]), "empresa": k[0], "linea": k[1], "provincia": k[2], "municipio": k[3], "tipo": info[k][0], "por_dia": round(p, 1)}

    out = {
        "fuente": "Ministerio de Transporte, SUBE: cantidad de transacciones (usos) por fecha",
        "generado": hoy.isoformat(),
        "semana": semana,
        "preliminar": sorted(d for d in semana if d in prelim),
        "lineas_activas": len(ult),
        "viajes_semana": sum(total[d] for d in semana),
        "serie": serie[-400:],
        "dias_raros": rel_dia[:8],
        **clasificar(todas),
        "mas_usadas": [fila(p, k) for p, k in prom[:10]],
        "menos_usadas": [fila(p, k) for p, k in prom[::-1] if p >= 1][:10],
    }
    escribir(OUT, out)
    # todas las líneas, para el buscador y las fichas de /transporte/#linea=<id>
    escribir(OUT.with_name("sube_lineas.json"), {"semana": semana, "lineas": todas})
    t = out["totales"]
    print(f"{OUT}: semana {semana[0]}..{fin}, {t['caidas']} caídas, {t['subas']} subas, "
          f"{t['sin_registros']} sin registros, {len(todas)} fichas, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

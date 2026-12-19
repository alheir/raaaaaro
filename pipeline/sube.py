"""Transporte: viajes con SUBE por día y por línea, en todo el país.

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
import statistics
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

URL = "https://archivos-datos.transporte.gob.ar/upload/Dat_Ab_Usos/dat-ab-usos-{}.csv"
OUT = Path(os.environ.get("RAAAAARO_OUT_SUBE") or Path(__file__).resolve().parent.parent / "site" / "data" / "sube.json")
SEMANAS_BASE = 8
MIN_BASE_SEMANA = 7000  # viajes esperados en la semana: debajo de eso, una línea chica salta por cualquier cosa
TOP = 15


def filas(anio: int):
    req = urllib.request.Request(URL.format(anio), headers={"User-Agent": "raaaaaro (datos abiertos)"})
    with urllib.request.urlopen(req, timeout=600) as r:
        yield from csv.DictReader(io.TextIOWrapper(r, encoding="utf-8-sig"))


def main() -> None:
    hoy = date.today()
    total = defaultdict(int)  # fecha -> viajes del país
    prelim = set()
    linea = defaultdict(lambda: defaultdict(int))  # clave -> fecha -> viajes
    prov = defaultdict(lambda: defaultdict(int))  # provincia -> fecha -> viajes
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

    fechas = sorted(total)
    # el último día suele venir incompleto: se toma como fin el último con al menos 60% del mismo día de la semana anterior
    fin = next(d for d in reversed(fechas)
               if total[d] >= 0.6 * total.get((date.fromisoformat(d) - timedelta(days=7)).isoformat(), 0))
    fin_d = date.fromisoformat(fin)
    semana = [(fin_d - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]

    def base(serie, d):  # mediana del mismo día de la semana en las semanas anteriores
        dd = date.fromisoformat(d)
        return statistics.median(serie.get((dd - timedelta(days=7 * w)).isoformat(), 0) for w in range(1, SEMANAS_BASE + 1))

    ratio_prov = {}
    for p, s in prov.items():
        esp = sum(base(s, d) for d in semana)
        ratio_prov[p] = sum(s.get(d, 0) for d in semana) / esp if esp else 1

    raras = []
    for k, s in linea.items():
        esp = sum(base(s, d) for d in semana)
        if esp < MIN_BASE_SEMANA:
            continue
        real = sum(s.get(d, 0) for d in semana)
        rel = (real / esp) / (ratio_prov[k[2]] or 1)
        raras.append({
            "empresa": k[0], "linea": k[1], "provincia": k[2], "municipio": k[3],
            "tipo": info[k][0], "jurisdiccion": info[k][1], "amba": info[k][2] == "SI",
            "real": real, "esperado": round(esp), "rel": round(rel, 3),
            "dias": [s.get(d, 0) for d in semana], "base": [round(base(s, d)) for d in semana],
        })
    raras.sort(key=lambda r: r["rel"])
    caidas = [r for r in raras if r["rel"] < 0.8][:TOP]
    subas = [r for r in raras[::-1] if r["rel"] > 1.25][:TOP]

    # récords del año: los días con menos viajes en relación con su día de la semana
    serie = [[d, total[d]] for d in fechas if d <= fin]
    rel_dia = []
    for d, n in serie[7 * SEMANAS_BASE:]:
        b = base(total, d)
        if b:
            rel_dia.append({"fecha": d, "viajes": n, "rel": round(n / b, 3)})
    rel_dia.sort(key=lambda x: x["rel"])

    ult = {k: s for k, s in linea.items() if any(s.get(d) for d in semana)}
    prom = sorted(((sum(s.get(d, 0) for d in semana) / 7, k) for k, s in ult.items()), reverse=True)
    def fila(p, k): return {"empresa": k[0], "linea": k[1], "provincia": k[2], "municipio": k[3], "tipo": info[k][0], "por_dia": round(p, 1)}

    out = {
        "fuente": "Ministerio de Transporte, SUBE: cantidad de transacciones (usos) por fecha",
        "generado": hoy.isoformat(),
        "semana": semana,
        "preliminar": sorted(d for d in semana if d in prelim),
        "lineas_activas": len(ult),
        "viajes_semana": sum(total[d] for d in semana),
        "serie": serie[-400:],
        "dias_raros": rel_dia[:8],
        "caidas": caidas, "subas": subas,
        "mas_usadas": [fila(p, k) for p, k in prom[:10]],
        "menos_usadas": [fila(p, k) for p, k in prom[::-1] if p >= 1][:10],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(OUT)
    print(f"{OUT}: semana {semana[0]}..{fin}, {len(raras)} líneas comparadas, "
          f"{len(caidas)} caídas, {len(subas)} subas, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

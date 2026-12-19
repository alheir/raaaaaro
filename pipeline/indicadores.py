"""Indicadores: las series oficiales que más se salieron de su comportamiento habitual.

Fuente: API de Series de Tiempo (apis.datos.gob.ar/series), Dirección de Datos Abiertos.
Uso: uv run pipeline/indicadores.py  ->  site/data/indicadores.json
Tarda ~40 min (la API acepta 40 series por pedido y cada pedido demora ~20 s; van 4 a la vez). Corre una vez por semana:
si el JSON tiene menos de 6 días, no hace nada.

Medida: para mensuales y trimestrales se puntúan la variación interanual y su cambio
respecto del período anterior (z robusto: mediana y MAD). Para diarias, la variación
contra el dato anterior disponible.
"""

import csv
import re
import hashlib
import io
import json
import math
import os
import statistics
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from pathlib import Path

API = "https://apis.datos.gob.ar/series/api"
OUT = Path(os.environ.get("RAAAAARO_OUT_INDICADORES") or Path(__file__).resolve().parent.parent / "site" / "data" / "indicadores.json")
FRECUENCIAS = {  # lag interanual, desde cuándo pedir, antigüedad máxima del último dato, historia mínima, series por pedido
    "R/P1M": {"lag": 12, "desde": "2012-01-01", "fresco": 150, "min_hist": 36, "nombre": "mensual", "lote": 40},
    "R/P3M": {"lag": 4, "desde": "2006-01-01", "fresco": 270, "min_hist": 20, "nombre": "trimestral",
              "lote": 10},  # en lotes de 40 desde 2006 la API devuelve 504
    "R/P1D": {"lag": 1, "desde": "2024-01-01", "fresco": 20, "min_hist": 200, "nombre": "diaria", "lote": 40},
}
PISO_MAD = 0.02  # 2 puntos de variación logarítmica
EN_PARALELO = 4  # pedidos simultáneos a la API; cada uno tarda ~20 s
TOP = 30
UMBRAL = 2  # mínimo del puntaje robusto en valor absoluto
MAX_POR_DATASET = 2
EXCLUIR_DATASETS = ("Indicadores de la Red de Datos Abiertos",)  # métricas del propio portal
# partidas residuales y medidas derivadas: se mueven por arrastre contable, no cuentan nada
# series en pesos corrientes y de precios: con la inflación bajando, su variación interanual se desploma en todas a la vez.
# Eso es desinflación, no una rareza de la serie: quedan en el índice del buscador pero fuera del ranking.
NOMINALES = re.compile(r"pesos|\$", re.I)
PRECIOS = re.compile(r"precio|IPC|implícit|inflaci", re.I)
RESIDUALES = re.compile(r"\b(otros|otras|resto|figurativ\w*|incidencia|discrepancia)\b", re.I)


def get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "raaaaaro (datos abiertos)"})
    for intento in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except Exception:
            if intento == 2:
                raise
            time.sleep(10 * (intento + 1))


def catalogo() -> list[dict]:
    texto = get(f"{API}/dump/series-tiempo-metadatos.csv").decode("utf-8")
    hoy = date.today()
    out = []
    for s in csv.DictReader(io.StringIO(texto)):
        f = FRECUENCIAS.get(s["indice_tiempo_frecuencia"])
        if not f or s["serie_discontinuada"] == "True" or s["dataset_titulo"].startswith(EXCLUIR_DATASETS) \
                or RESIDUALES.search(s["serie_descripcion"] or s["serie_titulo"]):
            continue
        # el volcado del catálogo puede tener meses; se descarta lo que ya venía atrasado ahí
        if s["serie_indice_final"] and s["serie_indice_final"] >= (hoy - timedelta(days=f["fresco"] + 240)).isoformat():
            out.append(s)
    return out


CACHE = os.environ.get("RAAAAARO_CACHE")  # carpeta opcional para no volver a bajar todo al ajustar la medida


def bajar(ids: list[str], desde: str) -> dict[str, list[tuple[str, float]]]:
    q = urllib.parse.urlencode({"ids": ",".join(ids), "start_date": desde, "limit": 5000, "format": "json"})
    archivo = CACHE and Path(CACHE) / f"{hashlib.sha1(q.encode()).hexdigest()}.json"
    if archivo and archivo.exists():
        d = json.loads(archivo.read_text(encoding="utf-8"))
    else:
        d = json.loads(get(f"{API}/series/?{q}"))
        if archivo:
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_text(json.dumps(d), encoding="utf-8")
    series = {i: [] for i in ids}
    for fila in d["data"]:
        for i, v in zip(ids, fila[1:]):
            if v is not None:
                series[i].append((fila[0], v))
    return series


def robusto(x: float, hist: list[float]) -> float:
    med = statistics.median(hist)
    mad = statistics.median(abs(h - med) for h in hist) * 1.4826
    return (x - med) / max(mad, PISO_MAD)  # el piso evita z enormes en series casi quietas


def analizar(meta: dict, puntos: list[tuple[str, float]]) -> dict | None:
    f = FRECUENCIAS[meta["indice_tiempo_frecuencia"]]
    lag = f["lag"]
    if lag > 1:
        # bajar omite los nulos. Solo en el tramo continuo más reciente, retroceder
        # 12 meses o 4 trimestres por posición equivale a retroceder un año.
        meses = [int(fecha[:4]) * 12 + int(fecha[5:7]) for fecha, _ in puntos]
        for i in range(len(meses) - 1, 0, -1):
            if meses[i] - meses[i - 1] != 12 // lag:
                puntos = puntos[i:]
                break
    if len(puntos) < f["min_hist"] + lag + 2:
        return None
    if puntos[-1][0] < (date.today() - timedelta(days=f["fresco"])).isoformat():
        return None
    fechas, v = zip(*puntos)
    if not all(x > 0 for x in v) or len(set(v[-24:])) < 12:  # flujos que cambian de signo o series casi constantes
        return None
    var = [math.log(v[i] / v[i - lag]) for i in range(lag, len(v))]  # variación logarítmica
    if lag == 1:
        z = robusto(var[-1], var[:-1])
    else:
        # raro de dos maneras: la variación interanual es inusual para la serie, y además cambió de golpe.
        # Solo el cambio premia el efecto base (un pico el año pasado hace que este año "caiga" al volver a lo normal);
        # solo el nivel premia las tendencias largas, que no son noticia de la semana.
        cambio = robusto(var[-1] - var[-2], [var[i] - var[i - 1] for i in range(1, len(var) - 1)])
        nivel = robusto(var[-1], var[:-1])
        z = math.copysign(min(abs(cambio), abs(nivel)), cambio) if cambio * nivel > 0 else 0.0
    if not math.isfinite(z):
        return None
    a_pct = lambda c: (math.exp(c) - 1) * 100
    return {
        "id": meta["serie_id"],
        "titulo": meta["serie_descripcion"] or meta["serie_titulo"],
        "dataset": meta["dataset_titulo"],
        "fuente": meta["dataset_fuente"] or meta["dataset_responsable"],
        "unidades": meta["serie_unidades"],
        "frecuencia": f["nombre"],
        "fecha": fechas[-1],
        "valor": v[-1],
        "pct": True,
        "var": round(a_pct(var[-1]), 2),
        "var_previa": round(a_pct(var[-2]), 2),
        "z": round(z, 1),
        "serie": [round(x, 4) for x in v[-120:]] if lag == 1 else None,
        # el mismo mes (o trimestre) de cada año, para comparar como compara la variación interanual
        "mismo_periodo": None if lag == 1 else [[fechas[i][:4], round(v[i], 4)] for i in range(len(v) - 1, -1, -lag)][:10][::-1],
        "habitual": [round(a_pct(q), 1) for q in statistics.quantiles(var[:-1], n=10)[::8]],  # del 10% al 90% de los casos
        "_dataset_id": meta["dataset_id"],
    }


def main() -> None:
    if OUT.exists() and datetime.now().timestamp() - OUT.stat().st_mtime < 6 * 86400:
        print(f"{OUT} tiene menos de 6 días; nada que hacer")
        return
    metas = catalogo()
    print(f"{len(metas)} series candidatas", flush=True)
    resultados = []
    for freq, f in FRECUENCIAS.items():
        grupo = [m for m in metas if m["indice_tiempo_frecuencia"] == freq]
        lotes = [grupo[i:i + f["lote"]] for i in range(0, len(grupo), f["lote"])]
        with ThreadPoolExecutor(EN_PARALELO) as ex:
            futuros = {ex.submit(bajar, [m["serie_id"] for m in lote], f["desde"]): lote for lote in lotes}
            for n, fut in enumerate(as_completed(futuros), 1):
                try:
                    datos = fut.result()
                except Exception as e:  # un lote caído no frena el resto
                    print(f"  lote {freq}: {e}", flush=True)
                    continue
                for m in futuros[fut]:
                    r = analizar(m, datos[m["serie_id"]])
                    if r:
                        resultados.append(r)
                if n % 10 == 0 or n == len(lotes):
                    print(f"  {freq} {n}/{len(lotes)} lotes", flush=True)

    resultados.sort(key=lambda r: -abs(r["z"]))
    top, por_dataset, titulos, ecos = [], {}, set(), set()
    for r in resultados:
        if abs(r["z"]) < UMBRAL:
            break
        k = r["_dataset_id"]
        clave = re.sub(r"[\W_]+", " ", r["titulo"]).strip().lower()
        if clave in titulos:
            continue
        if NOMINALES.search(r["unidades"] or "") or PRECIOS.search(r["titulo"]):
            continue
        eco = (k, r["fecha"], round(r["var"], 1))  # la misma serie en otra unidad (acumulado y promedio diario)
        if eco in ecos:
            continue
        ecos.add(eco)
        titulos.add(clave)
        if por_dataset.get(k, 0) < MAX_POR_DATASET:
            por_dataset[k] = por_dataset.get(k, 0) + 1
            top.append({k2: v for k2, v in r.items() if not k2.startswith("_")})
        if len(top) == TOP:
            break

    # índice de todas las series candidatas, para el buscador y las fichas de /indicadores/#serie=<id>
    z = {r["id"]: r["z"] for r in resultados}
    indice = [[m["serie_id"], m["serie_descripcion"] or m["serie_titulo"], m["dataset_titulo"],
               m["dataset_fuente"] or m["dataset_responsable"], FRECUENCIAS[m["indice_tiempo_frecuencia"]]["nombre"],
               m["serie_unidades"], z.get(m["serie_id"])] for m in metas]
    ruta = OUT.with_name("series.json")
    ruta.write_text(json.dumps({"campos": ["id", "titulo", "dataset", "fuente", "frecuencia", "unidades", "z"], "series": indice},
                               ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ruta.chmod(0o644)

    out = {
        "fuente": "Series de Tiempo de la Administración Pública Nacional (apis.datos.gob.ar/series)",
        "generado": datetime.now().astimezone().isoformat(timespec="minutes"),
        "analizadas": len(resultados),
        "top": top,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(OUT)
    print(f"{OUT}: {len(resultados)} series analizadas, top {len(top)}, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

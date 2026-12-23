"""Historia mensual de los ríos: percentiles por mes calendario de cada estación con series largas del INA.

Uso: uv run pipeline/rios_historia.py  ->  site/data/rios_historia.json
Es de corrida manual (una vez por año alcanza): unos 3.000 pedidos, de a uno y con pausa.
Los promedios diarios quedan en data/rios_historia/ para retomar si se corta.
"""

import json
import time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from rios import API, PAUSA, diarios, get

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "rios_historia.json"
CACHE = ROOT / "data" / "rios_historia"
DESDE = 1990
SERIE_ANTERIOR_A = 2013
MIN_ANIOS = 10      # años distintos con datos para describir un mes
MIN_DIAS = 15       # días medidos para que un año cuente en ese mes
CUANTILES = (5, 10, 25, 50, 75, 90, 95)


def validos(dias: dict[str, float]) -> dict[str, float]:
    """Sin centinelas del tipo -999 o 9999: ninguna escala del INA llega a esos metros."""
    return {d: v for d, v in dias.items() if -50 < v < 900}


def mensual(dias: dict[str, float]) -> dict[str, dict]:
    """{"12": {"anios": n, "desde": a, "hasta": b, "q": [mín, p5..p95, máx]}}, solo meses con historia suficiente."""
    por_mes = defaultdict(lambda: defaultdict(list))
    for d, v in dias.items():
        por_mes[int(d[5:7])][int(d[:4])].append(v)
    salida = {}
    for mes, anios in sorted(por_mes.items()):
        anios = {a: v for a, v in anios.items() if len(v) >= MIN_DIAS}
        if len(anios) < MIN_ANIOS:
            continue
        xs = sorted(v for vs in anios.values() for v in vs)
        q = [xs[0], *(xs[round((len(xs) - 1) * c / 100)] for c in CUANTILES), xs[-1]]
        salida[str(mes)] = {"anios": len(anios), "desde": min(anios), "hasta": max(anios), "q": [round(x, 2) for x in q]}
    return salida


def historia(sid: int, inicio: int, fin: int) -> dict[str, float]:
    """Promedios diarios de inicio a fin, ambos inclusive. Un año bajado no se vuelve a pedir."""
    ruta = CACHE / f"{sid}.json"
    anios = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    for a in range(inicio, fin + 1):
        if str(a) in anios:
            continue
        # el último día del año argentino termina a las 03 UTC del 1° de enero
        obs = get(f"obs/puntual/observaciones?series_id={sid}&timestart={a}-01-01T03:00:00Z&timeend={a + 1}-01-01T02:59:59Z&format=json")
        anios[str(a)] = {d: round(v, 3) for d, v in diarios(obs).items() if d.startswith(str(a))}
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(json.dumps(anios, separators=(",", ":")), encoding="utf-8")
        tmp.replace(ruta)
        time.sleep(PAUSA)
    return {d: v for dias in anios.values() for d, v in dias.items()}


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    fin = date.today().year - 1  # solo años completos
    reciente = (date.today() - timedelta(days=30)).isoformat()  # las que el parte diario puede mostrar
    series = [f["properties"] for f in get("obs/puntual/series?format=geojson&var_id=2&proc_id=1")["features"]]
    series = [s for s in series if s.get("public") and (s.get("timeend") or "") >= reciente
              and s.get("timestart") and int(s["timestart"][:4]) < SERIE_ANTERIOR_A]
    print(f"{len(series)} series largas ({API})", flush=True)
    salida, fallidas = {}, []
    for i, s in enumerate(series, 1):
        sid = s["series_id"]
        try:
            meses = mensual(validos(historia(sid, max(DESDE, int(s["timestart"][:4])), fin)))
            if meses:
                salida[str(sid)] = meses
        except Exception as ex:  # una serie rota no frena el resto; al volver a correr se retoma
            fallidas.append(sid)
            print(f"  serie {sid}: {ex}", flush=True)
        if i % 10 == 0:
            print(f"  {i}/{len(series)}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps({"fuente": "INA, sistema de alerta hidrológica (alerta.ina.gob.ar)", "cuantiles": CUANTILES,
                               "estaciones": salida}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    tmp.replace(OUT)
    print(f"{OUT}: {len(salida)} estaciones, {len(fallidas)} fallidas {fallidas}, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

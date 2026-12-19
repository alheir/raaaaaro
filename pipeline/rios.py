"""Ríos raros: último promedio diario contra el último año de cada estación del INA.

Fuente: INA, sistema de alerta (alerta.ina.gob.ar/a5).
Uso: uv run pipeline/rios.py  ->  site/data/rios.json
Pide de a una serie, con pausa: son ~500 pedidos chicos, no hay apuro.
"""

import gzip
import json
import os
import statistics
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://alerta.ina.gob.ar/a5"
ARG = timezone(timedelta(hours=-3))
OUT = Path(os.environ.get("RAAAAARO_OUT") or Path(__file__).resolve().parent.parent / "site" / "data" / "rios.json")
PAUSA = 0.4
TOP = 15
# el INA a veces da el río como código; lo que no está acá y viene en mayúsculas se descarta
# (el nombre de la estación ya suele traer el río)
RIOS = {
    "URUGUAY": "Uruguay", "PARANAINF": "Paraná", "PARANAMED": "Paraná", "RIODELAPLATA": "Río de la Plata",
    "SALADOSANTAFE": "Salado santafesino", "PARANADELASPALMAS": "Paraná de las Palmas", "PARAGUAY": "Paraguay",
    "LUJAN": "Luján", "IGUAZU": "Iguazú", "PARANAIBICUY": "Paraná Ibicuy", "GUALEGUAY": "Gualeguay",
    "PARANAGUAZU": "Paraná Guazú", "GUALEGUAYCHU": "Gualeguaychú",
}


def rio(nombre: str | None) -> str | None:
    if not nombre:
        return None
    return RIOS.get(nombre, None if nombre.isupper() else nombre)


def get(path: str):
    req = urllib.request.Request(f"{API}/{path}", headers={
        "Accept-Encoding": "gzip", "User-Agent": "raaaaaro (datos abiertos)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
    return json.loads(body)


def diarios(obs: list[dict]) -> dict[str, float]:
    """Promedio por día de Argentina, incluso si el INA ya indica el huso."""
    por_dia = defaultdict(list)
    for o in obs:
        if o["valor"] is None:
            continue
        t = datetime.fromisoformat(o["timestart"].replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        por_dia[t.astimezone(ARG).date().isoformat()].append(o["valor"])
    return {d: statistics.fmean(v) for d, v in sorted(por_dia.items())}


def percentil(x: float, xs: list[float]) -> float:
    return sum(v <= x for v in xs) / len(xs)


def estacion(props: dict, desde: str, hasta: str) -> dict | None:
    sid = props["series_id"]
    d = diarios(get(f"obs/puntual/observaciones?series_id={sid}&timestart={desde}&timeend={hasta}&format=json"))
    if len(d) < 120:  # sin historia suficiente, el percentil no dice nada
        return None
    fechas, vals = list(d), list(d.values())
    ultimo = vals[-1]
    hace7 = d.get((datetime.fromisoformat(fechas[-1]) - timedelta(days=7)).date().isoformat())
    meta = get(f"obs/puntual/series/{sid}?format=json")["estacion"]
    lon, lat = meta["geom"]["coordinates"]
    return {
        "id": sid,
        "nombre": meta["nombre"],
        "rio": rio(props.get("rio") or meta.get("rio")),
        "lat": round(lat, 4), "lon": round(lon, 4),
        "fecha": fechas[-1],
        "altura": round(ultimo, 2),
        "min": round(min(vals), 2), "max": round(max(vals), 2),
        "pct": round(percentil(ultimo, vals), 3),
        "cambio7": None if hace7 is None else round(ultimo - hace7, 2),
        "alerta": meta.get("nivel_alerta"),
        "evacuacion": meta.get("nivel_evacuacion"),
        "dias": len(vals),
        "serie": [round(v, 2) for v in vals],
    }


def main() -> None:
    hoy = datetime.now(timezone.utc)
    desde = (hoy - timedelta(days=366)).date().isoformat()
    hasta = (hoy + timedelta(days=1)).date().isoformat()
    reciente = (hoy - timedelta(days=3)).isoformat()[:19]

    series = [f["properties"] for f in get("obs/puntual/series?format=geojson&var_id=2&proc_id=1")["features"]]
    series = [s for s in series if s.get("public") and (s.get("timeend") or "") >= reciente]
    print(f"{len(series)} series con datos de los últimos 3 días", flush=True)

    ok = []
    fallidas = 0
    for i, s in enumerate(series, 1):
        try:
            e = estacion(s, desde, hasta)
            if e:
                ok.append(e)
        except Exception as ex:  # una estación rota no frena el resto
            fallidas += 1
            print(f"  serie {s['series_id']}: {ex}")
        if i % 50 == 0:
            print(f"  {i}/{len(series)}")
        time.sleep(PAUSA)

    altos = sorted(ok, key=lambda e: -e["pct"])[:TOP]
    bajos = sorted(ok, key=lambda e: e["pct"])[:TOP]
    subidas = sorted((e for e in ok if e["cambio7"] is not None),
                     key=lambda e: -e["cambio7"] / max(e["max"] - e["min"], 0.1))[:TOP]
    en_alerta = [e for e in ok if e["alerta"] is not None and e["altura"] >= e["alerta"]]
    destacadas = {e["id"] for e in altos + bajos + subidas + en_alerta}

    out = {
        "fuente": "INA, sistema de alerta hidrológica (alerta.ina.gob.ar)",
        "generado": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "cobertura": {"consultadas": len(series), "fallidas": fallidas,
                      "sin_historia": len(series) - len(ok) - fallidas},
        "altos": [e["id"] for e in altos],
        "bajos": [e["id"] for e in bajos],
        "subidas": [e["id"] for e in subidas],
        "en_alerta": [e["id"] for e in en_alerta],
        # serie diaria solo para las destacadas, para que el JSON siga chico
        "estaciones": [e if e["id"] in destacadas else {k: v for k, v in e.items() if k != "serie"} for e in ok],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")  # escribir aparte y renombrar: nunca se sirve un JSON a medias
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(OUT)
    print(f"{OUT}: {len(ok)} estaciones, {len(en_alerta)} sobre nivel de alerta, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

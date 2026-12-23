"""Nafta súper por estación de servicio, para «Cerca tuyo».

Fuente: Secretaría de Energía, precios en surtidor, resolución 314/2016 (CC-BY).
Muchas estaciones dejan de informar: el archivo mezcla precios de hoy con otros de hace más de un año.
Quedan solo los vigentes desde hace DIAS o menos, siempre con su fecha.

Uso: uv run pipeline/surtidores.py  ->  site/data/surtidores.json
Variable: RAAAAARO_OUT_SURTIDORES (archivo de salida). Solo biblioteca estándar.
"""

import csv
import io
import json
import os
import statistics
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from regalos import get, prolijo

OUT = Path(os.environ.get("RAAAAARO_OUT_SURTIDORES") or Path(__file__).resolve().parent.parent / "site" / "data" / "surtidores.json")
PAQUETE = "https://datos.energia.gob.ar/api/3/action/package_show?id=precios-en-surtidor"
DIAS = 90
SUPER = "2"
BANDERAS = {"SHELL C.A.P.S.A.": "Shell", "DAPSA S.A.": "Dapsa", "BLANCA": "Sin bandera", "SIN EMPRESA BANDERA": "Sin bandera",
            "YPF": "YPF", "AXION": "Axion", "PUMA": "Puma", "GULF": "Gulf"}


def reducir(filas, hoy: date) -> list[list]:
    """[bandera, dirección, localidad, lat, lon, precio, fecha] por estación, con el precio más reciente."""
    desde, ultimas = (hoy - timedelta(days=DIAS)).isoformat(), {}
    for f in filas:
        if f["idproducto"] != SUPER or f["tipohorario"] != "Diurno":
            continue
        try:
            precio, lat, lon = float(f["precio"]), float(f["latitud"]), float(f["longitud"])
        except ValueError:
            continue
        dia = f["fecha_vigencia"][:10]
        if not desde <= dia <= hoy.isoformat() or not (-56 < lat < -21 and -74 < lon < -53):
            continue
        clave = (f["idempresa"], f["direccion"])
        if clave not in ultimas or dia > ultimas[clave][6]:
            bandera = BANDERAS.get(f["empresabandera"].strip(), prolijo(f["empresabandera"]))
            ultimas[clave] = [bandera, prolijo(f["direccion"]), prolijo(f["localidad"]), round(lat, 5), round(lon, 5), precio, dia]
    if not ultimas:
        return []
    mediana = statistics.median(e[5] for e in ultimas.values())
    # lejos de la mediana suele ser un error de carga o un precio que nadie actualizó
    return [e for e in ultimas.values() if .7 * mediana <= e[5] <= 1.4 * mediana]


def main() -> None:
    recursos = json.loads(get(PAQUETE))["result"]["resources"]
    url = next(r["url"] for r in recursos if "314" in r["name"] and r["url"].endswith(".csv"))
    estaciones = reducir(csv.DictReader(io.StringIO(get(url).decode("utf-8-sig"))), date.today())
    if len(estaciones) < 100:
        raise SystemExit(f"solo {len(estaciones)} estaciones con precio reciente: se conserva el archivo anterior")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps({"fuente": "Secretaría de Energía, precios en surtidor (datos.energia.gob.ar)", "dias": DIAS,
                               "generado": datetime.now(timezone.utc).isoformat(timespec="minutes"), "estaciones": estaciones},
                              ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(OUT)
    print(f"{OUT}: {len(estaciones)} estaciones, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

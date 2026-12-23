"""Falla si algún JSON que se renueva solo quedó viejo: así systemd marca la corrida como fallida y avisa.

Los colectores nocturnos corren con "-" (uno caído no frena al resto), así que sin esto un INA o un BCRA
que fallan varias noches seguidas pasan desapercibidos y el sitio sigue mostrando el dato viejo.
Tolera una noche mala: avisa recién cuando el archivo tiene más de dos días.
Uso: RAAAAARO_DATOS=/ruta/a/data python3 pipeline/frescura.py   (por defecto, site/data)
"""
import os
import sys
import time
from pathlib import Path

DATOS = Path(os.environ.get("RAAAAARO_DATOS") or Path(__file__).resolve().parent.parent / "site" / "data")
LIMITE_DIAS = {"rios.json": 2, "bancos.json": 2, "dominios.json": 2, "dominios_lista.json": 2,
               "sube.json": 2, "sube_lineas.json": 2, "regalos.json": 2, "viajes.json": 2,
               "indicadores.json": 8, "series.json": 8}


def viejos(ahora: float) -> list[str]:
    salida = []
    for nombre, dias in LIMITE_DIAS.items():
        ruta = DATOS / nombre
        edad = (ahora - ruta.stat().st_mtime) / 86400 if ruta.exists() else float("inf")
        if edad > dias:
            salida.append(f"{nombre}: {'no existe' if edad == float('inf') else f'{edad:.1f} días'} (tope {dias})")
    return salida


if __name__ == "__main__":
    problemas = viejos(time.time())
    for p in problemas:
        print("viejo:", p)
    print("frescura: todo al día" if not problemas else f"frescura: {len(problemas)} archivos viejos")
    sys.exit(1 if problemas else 0)

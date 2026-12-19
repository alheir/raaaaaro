"""uv run python pipeline/test_indicadores.py"""
from datetime import date, timedelta

from indicadores import analizar

meta = {"indice_tiempo_frecuencia": "R/P1M", "serie_id": "x", "serie_descripcion": "x", "serie_titulo": "x",
        "dataset_titulo": "d", "dataset_fuente": "f", "dataset_responsable": "", "serie_unidades": "u", "dataset_id": "1"}
hoy = date.today()
fechas = [(hoy - timedelta(days=30 * i)).isoformat() for i in range(80, 0, -1)]

# inflación pareja con estacionalidad: nada raro aunque crezca 3% por mes
pareja = [100 * 1.03 ** i * (1.1 if i % 12 == 0 else 1) + (i % 3) * 0.01 for i in range(80)]
r = analizar(meta, list(zip(fechas, pareja)))
assert r and abs(r["z"]) < 5, r and r["z"]

# misma serie con un salto de 40% en el último dato
salto = pareja[:-1] + [pareja[-1] * 1.4]
r = analizar(meta, list(zip(fechas, salto)))
assert r and r["z"] > 10, r and r["z"]
print("ok")

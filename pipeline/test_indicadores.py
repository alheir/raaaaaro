"""uv run python pipeline/test_indicadores.py"""
from datetime import date, timedelta

from indicadores import analizar

meta = {"indice_tiempo_frecuencia": "R/P1M", "serie_id": "x", "serie_descripcion": "x", "serie_titulo": "x",
        "dataset_titulo": "d", "dataset_fuente": "f", "dataset_responsable": "", "serie_unidades": "u", "dataset_id": "1"}
hoy = date.today()
mes = hoy.year * 12 + hoy.month - 1
fechas = [date(i // 12, i % 12 + 1, 1).isoformat() for i in range(mes - 79, mes + 1)]

# Un lote puede traer una serie sin observaciones útiles.
for frecuencia in ("R/P1M", "R/P3M", "R/P1D"):
    assert analizar({**meta, "indice_tiempo_frecuencia": frecuencia}, []) is None

# inflación pareja con estacionalidad: nada raro aunque crezca 3% por mes
pareja = [100 * 1.03 ** i * (1.1 if i % 12 == 0 else 1) + (i % 3) * 0.01 for i in range(80)]
r = analizar(meta, list(zip(fechas, pareja)))
assert r and abs(r["z"]) < 5, r and r["z"]

# misma serie con un salto de 40% en el último dato
salto = pareja[:-1] + [pareja[-1] * 1.4]
r = analizar(meta, list(zip(fechas, salto)))
assert r and r["z"] > 10, r and r["z"]
assert r["var"] == round((salto[-1] / salto[-13] - 1) * 100, 2)
assert r["habitual"][0] <= r["habitual"][1] < r["var"]

# Un mes ausente no debe desplazar la comparación interanual a otro mes.
puntos = list(zip(fechas, salto))
assert analizar(meta, puntos[:-3] + puntos[-2:]) is None
assert analizar(meta, puntos[:5] + puntos[6:]) == analizar(meta, puntos[6:])

trimestres = puntos[1::3]
trimestral = {**meta, "indice_tiempo_frecuencia": "R/P3M"}
r = analizar(trimestral, trimestres)
assert r and r["var"] == round((salto[-1] / salto[-13] - 1) * 100, 2)
assert analizar(trimestral, trimestres[:-3] + trimestres[-2:]) is None

# La variación diaria sí se compara con el dato anterior disponible.
diarios = [((hoy - timedelta(days=i)).isoformat(), 100 + i) for i in range(220, 1, -1)]
r = analizar({**meta, "indice_tiempo_frecuencia": "R/P1D"}, diarios + [(hoy.isoformat(), 153)])
assert r and r["var"] == 50 and r["mismo_periodo"] is None

# efecto base: un pico de +60% en el período anterior y hoy todo normal. El salto de la interanual es enorme
# (de +60% a lo de siempre), pero la interanual de hoy es la habitual: no es raro
pico = pareja[:]
pico[-2] *= 1.6
r = analizar(meta, list(zip(fechas, pico)))
assert r and abs(r["z"]) < 5, r and r["z"]
assert len(r["mismo_periodo"]) == 7 and r["mismo_periodo"][-1][1] == round(pico[-1], 4), r["mismo_periodo"]
print("ok")

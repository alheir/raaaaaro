"""Pruebas sin red: python pipeline/test_sube.py"""
from datetime import date, timedelta

from sube import MIN_BASE_SEMANA, TOP, clasificar, ultima_semana


def ficha(rel, real=1000, esperado=MIN_BASE_SEMANA):
    return {"rel": rel, "real": real, "esperado": esperado}


# El recorte no altera los totales ni mezcla ausencias con caídas.
caidas = [ficha(0.7 - i / 100) for i in range(TOP + 1)]
subas = [ficha(1.3 + i / 100) for i in range(TOP + 2)]
ausentes = [ficha(0, 0, MIN_BASE_SEMANA + i) for i in range(TOP + 3)]
lineas = caidas + subas + ausentes
lineas += [ficha(0.8), ficha(1.25), ficha(None), ficha(0.5, esperado=MIN_BASE_SEMANA - 1),
           ficha(0, 0, MIN_BASE_SEMANA - 1)]
r = clasificar(lineas)
assert r["totales"] == {"caidas": TOP + 1, "subas": TOP + 2, "sin_registros": TOP + 3}
assert r["caidas"] == caidas[::-1][:TOP]
assert r["subas"] == subas[::-1][:TOP]
assert r["sin_registros"] == ausentes[::-1][:TOP]

# El ranking usa el cambio ajustado y no la variación cruda. Un ratio redondeado
# a cero con usos informados sí es una caída; un cero sin usos no lo es.
assert clasificar([ficha(1, real=1), ficha(0, real=1), ficha(None, 0)])["totales"] == {
    "caidas": 1, "subas": 0, "sin_registros": 1,
}
assert clasificar([]) == {
    "totales": {"caidas": 0, "subas": 0, "sin_registros": 0},
    "caidas": [], "subas": [], "sin_registros": [],
}
assert ultima_semana({}) == []
assert ultima_semana({"2026-01-01": 0}) == []
fechas = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(8)]
assert ultima_semana({**dict.fromkeys(fechas, 100), fechas[-1]: 59}) == fechas[:7]
print("ok")

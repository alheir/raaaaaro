"""Chequeos sin red de las funciones puras de los pipelines. uv run python pipeline/test_pipelines.py"""
from io import StringIO

import dominios
import elecciones
import geografia
import rios
import sube

# privacidad: de la lista de NIC nunca sale el titular ni el documento
csv_nic = ("tipo,dominio,zona,id_dominio,titular,numero_doc,tipo_doc,fecha_registro\n"
           "A,Mate-Amargo,com.ar,1,PEREZ JUAN,20123456789,CUIT,2026-12-04 17:21:51\n")
fila = dominios.reducir(csv_nic)
assert fila == [["A", "mate-amargo", "com.ar", "17"]], fila
assert "PEREZ" not in str(fila) and "20123456789" not in str(fila)
assert dominios.palabras("vaca-muerta-2026") == {"vaca", "muerta"}

assert sube.nombre("60", "COLECTIVO") == "Línea 60"
assert sube.nombre("SARMIENTO", "TREN") == "Tren Sarmiento"
assert sube.lugar("JN", "", "TREN") == "Trenes nacionales"

assert 380 < geografia.km((-34.6, -58.38), (-38.0, -57.55)) < 390  # Buenos Aires - Mar del Plata
assert geografia.titulo("SANTIAGO DEL ESTERO") == "Santiago del Estero"

# El buscador relaciona variantes sin reescribir nombres ni deduplicar registros.
csv_bahra = '''nom_prov,nom_depto,nombre,tipo,fuente,geojson
CATAMARCA,LA PAZ,LAS PALMITAS,LOCALIDAD,INDEC,"{""coordinates"":[-64.98707,-28.64024]}"
SANTIAGO DEL ESTERO,CHOYA,LAS PALMITAS (CENSADA EN CATAMARCA),LOCALIDAD,INDEC,"{""coordinates"":[-64.98704,-28.64274]}"
SANTIAGO DEL ESTERO,CHOYA,LAS PALMITAS,SITIO EDIFICADO,EDUCACION,"{""coordinates"":[-64.98574,-28.63724]}"
CORDOBA,RIO PRIMERO,LAS PALMITAS,SITIO EDIFICADO,EDUCACION,"{""coordinates"":[-63.51288,-30.83706]}"
CORDOBA,SAN ALBERTO,EL CADILLO,SITIO EDIFICADO,EDUCACION,"{""coordinates"":[-65.77319,-31.88091]}"
LA RIOJA,GENERAL SAN MARTIN,EL CADILLO,SITIO EDIFICADO,EDUCACION,"{""coordinates"":[-65.77251,-31.88860]}"
'''
filas = geografia.leer(StringIO(csv_bahra))
indice = geografia.indice_lugares(filas)
assert len(indice["lugares"]) == 6
variante, zona, tipo, fuente, lat, lon = indice["lugares"][1]
assert variante == "LAS PALMITAS (CENSADA EN CATAMARCA)"
assert indice["variantes"][variante] == "LAS PALMITAS"
assert indice["zonas"][zona] == ["Santiago del Estero", "Choya"]
assert (indice["tipos"][tipo], indice["fuentes"][fuente]) == ("Localidad", "INDEC")
assert (lat, lon) == (-28.64274, -64.98704)
assert {i for i, metros in indice["cercanos"][1] if 270 < metros < 640} == {0, 2}
assert 3 not in indice["cercanos"]
assert 850 < dict(indice["cercanos"][4])[5] < 870

# Con la copia local se verifica también el universo, sin descargar nada en CI.
if geografia.RAW.exists():
    with geografia.RAW.open(encoding="utf-8") as archivo:
        filas = geografia.leer(archivo)
    indice = geografia.indice_lugares(filas)
    assert len(filas) == len(indice["lugares"]) == 13522
    assert [r[0] for r in indice["lugares"]] == [f["nombre"] for f in filas]
    bella = [r for r in indice["lugares"] if r[0] == "BELLA VISTA"]
    assert len(bella) == 32 and len({indice["zonas"][r[1]][0] for r in bella}) == 16
    assert sum(r[0] == "EL CADILLO" for r in indice["lugares"]) == 4
    assert sum(r[0] == "LAS PALMITAS" for r in indice["lugares"]) == 8
    censada = next(i for i, r in enumerate(indice["lugares"]) if r[0] == variante)
    assert [indice["lugares"][i][0] for i, _ in indice["cercanos"][censada]] == ["LAS PALMITAS"] * 2

assert rios.percentil(5, list(range(1, 11))) == 0.5
assert rios.diarios([
    {"timestart": "2026-12-19T02:30:00Z", "valor": 1},
    {"timestart": "2026-12-18T23:50:00-03:00", "valor": 3},
    {"timestart": "2026-12-19T00:30:00-03:00", "valor": 5},
]) == {"2026-12-18": 2, "2026-12-19": 5}
assert elecciones.nombre("CIUDAD AUTÓNOMA DE BUENOS AIRES") == "Ciudad Autónoma de Buenos Aires"
print("ok")

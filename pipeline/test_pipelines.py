"""Chequeos sin red de las funciones puras de los pipelines. uv run python pipeline/test_pipelines.py"""
from datetime import date
from io import StringIO

import autos
import dominios
import elecciones
import geografia
import nombres
import regalos
import rios
import rios_historia
import sube
import surtidores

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

# Regalos: ni documentos, ni nombres de particulares, familiares o funcionarios sin rango llegan a la salida.
vacio = dict.fromkeys(("funcionario_nombre_completo funcionario_apellido_completo funcionario_cuil funcionario_jurisdiccion funcionario_funcion "
                       "obsequio_tipo obsequio_descripcion obsequio_fecha_recepcion obsequio_destino obsequiador_tipo obsequiador_nombre_completo "
                       "obsequiador_apellido_completo obsequiador_cuit obsequiador_razon_social obsequiador_organismo "
                       "obsequiador_nombre_representante obsequiador_apellido_representante").split(), "")
presidente = {**vacio, "funcionario_nombre_completo": "Zenón", "funcionario_apellido_completo": "PRESI", "funcionario_cuil": "20111111112",
              "funcionario_jurisdiccion": "Presidencia de la Nación", "funcionario_funcion": "Presidente de la Nación"}
d = regalos.regalos([
    {**presidente, "obsequio_descripcion": "Mate - Rosa Inés Pérez, DNI 12.345.678, rosa@example.com", "obsequio_fecha_recepcion": "2024-05-01",
     "obsequiador_tipo": "Persona Humana", "obsequiador_nombre_completo": "ROSA INES", "obsequiador_apellido_completo": "PEREZ"},
    {**presidente, "funcionario_funcion": "Hija del Señor Presidente, Srita. Clarita Presi", "obsequio_descripcion": "Taza que dice Clarita",
     "obsequio_fecha_recepcion": "2924-05-01", "obsequiador_tipo": "Organismo Público", "obsequiador_organismo": "MUNICIPALIDAD DE AZUL"},
    {**vacio, "funcionario_nombre_completo": "Bruno", "funcionario_apellido_completo": "Analista", "funcionario_funcion": "Analista",
     "obsequio_descripcion": "Libro", "obsequio_fecha_recepcion": "2024-04-01", "obsequio_destino": "en manos del Lic. Bruno Analista",
     "obsequiador_tipo": "Persona Jurídica", "obsequiador_razon_social": "Marta Gómez", "obsequiador_cuit": "27-11111111-2"},
    {**vacio, "funcionario_funcion": "Prueba"},
])
texto = str(d)
for dato in ("20111111112", "12.345.678", "example.com", "Pérez", "PEREZ", "Clarita", "Bruno", "Marta"):
    assert dato not in texto, dato
assert len(d["filas"]) == 3 and d["nombres"] == ["Zenón Presi"]
assert d["filas"][2][0] is None  # 2924 no es una fecha posible
assert [d["donantes"][f[5]] for f in d["filas"]] == [regalos.PARTICULAR, regalos.PARTICULAR, "Municipalidad de Azul"]
assert d["cargos"][d["filas"][2][3]] == regalos.FAMILIAR
assert regalos.nombre_propio("Zenón Pre20111111112si") == "Zenón Presi"
assert "20111111112" not in regalos.limpio("mate20111111112x")
assert regalos.filtrados([{"funcionario_cuil": "20-11111111-2"}], "x20111111112y") and not regalos.filtrados([{"funcionario_cuil": "20111111112"}], texto)
assert regalos.sin_persona("Remera del Club Azul", ("Club", "Azul")) == "Remera del Club Azul"

for cargo, jurisdiccion, esperado in (
    ("MINISTRA DE SALUD DE LA NACION", "Ministerio de Salud", True), ("Secretario", "Ministerio de Defensa", True),
    ("Secretario", "Ministerio de Relaciones Exteriores y Culto", False), ("Secretario de Embajada", "MREC", False),
    ("SECRETARIO DE  3RA", "MREC", False), ("Ministro de 2a", "MREC", False), ("Subsecretario", "Ministerio de Defensa", False),
    ("Presidente", "Agencia de Administración de Bienes del Estado", False), ("Vicepresidenta de la Nación", "", True),
    ("Jefe de Gabinete", "", False), ("Jefe de Gabinete de Ministros", "", True)):
    assert regalos.se_nombra(cargo, jurisdiccion) is esperado, cargo
assert regalos.quien("Zenón Presi", "Sra. Ana Suárez- Secretaria Gral de Presidencia", "")[0] == "Ana Suárez"

# Surtidores: fuera los precios viejos, los atípicos y las coordenadas imposibles; una fila por estación.
def surtidor(i, precio="2200", dia="2026-12-01", lat="-34.6", horario="Diurno", producto="2"):
    return {"idempresa": str(i), "direccion": "CALLE 1", "localidad": "AZUL", "empresabandera": "YPF", "idproducto": producto, "tipohorario": horario,
            "precio": precio, "latitud": lat, "longitud": "-58.4", "fecha_vigencia": f"{dia} 10:00:00"}
estaciones = surtidores.reducir([surtidor(1), surtidor(1, "2300", "2026-12-10"), surtidor(2), surtidor(3), surtidor(4, dia="2025-06-01"),
                                 surtidor(5, "900"), surtidor(6, lat="34.6"), surtidor(7, horario="Nocturno"), surtidor(8, producto="3"),
                                 surtidor(9, dia="2027-01-01"), surtidor(10, "")], date(2026, 12, 22))
assert [(e[5], e[6]) for e in estaciones] == [(2300, "2026-12-10"), (2200, "2026-12-01"), (2200, "2026-12-01")], estaciones

# Historia de ríos: hacen falta diez años con al menos quince días medidos en ese mes.
dias = {f"{a}-12-{d:02}": float(d) for a in range(2000, 2010) for d in range(1, 21)}
dias |= {f"{a}-11-{d:02}": 1.0 for a in range(2000, 2009) for d in range(1, 21)}
dias |= {f"{a}-10-01": 1.0 for a in range(2000, 2020)}
meses = rios_historia.mensual(rios_historia.validos({**dias, "2005-12-25": -999.0}))
assert list(meses) == ["12"]
assert (meses["12"]["anios"], meses["12"]["desde"], meses["12"]["hasta"]) == (10, 2000, 2009)
assert meses["12"]["q"][0] == 1 and meses["12"]["q"][-1] == 20 and meses["12"]["q"] == sorted(meses["12"]["q"])

# Autos: una fila es un vehículo, los recuperos no suman como robo y del titular no pasa nada.
def auto(tramite, anio="2021", modelo="1912", origen="Importado"):
    return {"tramite_tipo": tramite, "tramite_fecha": f"{anio}-09-24", "automotor_origen": origen, "automotor_anio_modelo": modelo,
            "automotor_marca_descripcion": "ANASAGASTI", "automotor_modelo_descripcion": "DOBLE  PHAETON", "titular_domicilio_localidad": "AZUL"}
flota = auto("INSCRIPCION INICIAL NACIONAL", "2022", "2022", "Nacional")
r = autos.resumir([auto("INSCRIPCION INICIAL AUTO CLASICO"), flota, flota], [auto("DENUNCIA DE ROBO O HURTO", "2022"), auto("COMUNICACIÓN DE RECUPERO")], [2021, 2022])
assert r["modelos"] == [[0, "DOBLE PHAETON", [1, 2], [0, 1]]] and r["origen"] == {"nacional": [0, 2], "importado": [1, 0]}, r
assert r["antiguos"] == [[1912, "ANASAGASTI", "DOBLE PHAETON", 2021, False]] and "AZUL" not in str(r)

# Nombres: cada nombre de pila por separado, sin tildes; los casos de menos de cinco en un año no se muestran.
assert nombres.palabras("María de los Ángeles") == {"maria", "angeles"} and nombres.palabras("Begoña") == {"begoña"}
n = nombres.armar(nombres.contar([("Eva María", 300, 2011), ("Zoe", 300, 2012)]), nombres.contar([("EVA", 396, 2012), ("ZOE", 4, 2012)]))
assert n == {"desde": 2011, "nombres": {"eva": [50000, 99000], "maria": [50000, 0]}}, n

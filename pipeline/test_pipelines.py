"""Chequeos sin red de las funciones puras de los pipelines. uv run python pipeline/test_pipelines.py"""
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

assert rios.percentil(5, list(range(1, 11))) == 0.5
assert elecciones.nombre("CIUDAD AUTÓNOMA DE BUENOS AIRES") == "Ciudad Autónoma de Buenos Aires"
print("ok")

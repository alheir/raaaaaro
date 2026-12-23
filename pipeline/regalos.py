"""Regalos a funcionarios y viajes pagados por terceros, según los registros de la Oficina Anticorrupción.

Fuente: datos.jus.gob.ar (CC-BY 4.0), un CSV acumulado por mes.
Privacidad: el CSV trae CUIL, CUIT y nombres de particulares; se descartan al leer y nunca se escriben a disco.
Se nombra solo a presidentes, vices, jefes de Gabinete, ministros y secretarios. Del resto quedan cargo y organismo.

Uso: uv run pipeline/regalos.py  ->  site/data/regalos.json y site/data/viajes.json
Variable: RAAAAARO_OUT_REGALOS (carpeta de salida). Solo biblioteca estándar.
"""

import csv
import io
import json
import os
import re
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

OUT = Path(os.environ.get("RAAAAARO_OUT_REGALOS") or Path(__file__).resolve().parent.parent / "site" / "data")
API = "https://datos.jus.gob.ar/api/3/action/package_show?id="
REGALOS = "registro-de-obsequios-a-funcionarios-publicos"
VIAJES = "registro-de-viajes-financiados-por-terceros"
UA = {"User-Agent": "raaaaaro (datos abiertos)"}
PARTICULAR = "Un particular o sin identificar"
SIN_DATO = "Sin informar"
FAMILIAR = "Familiar del Presidente"

DOCUMENTO = re.compile(r"\b(?:DNI|CUI[LT])\W{0,4}[\d.\-]+|\b\d{1,2}\.\d{3}\.\d{3}\b|(?<!\d)(?:2[03-7]|3[034])-?\d{8}-?\d(?!\d)", re.I)
CORREO = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# rangos del Servicio Exterior y puestos de apoyo: no son ministros ni secretarios de Estado
RANGO = re.compile(r"embajada|\bemb\b|consul|clase|primera|segunda|tercera|\b[123] ?(?:ra|da|a)\b|plenipot|privad|ejecutiv|legal y admin|/|^secretari[oa] general$")
# instituciones que la planilla carga en los campos de nombre y apellido
INSTITUCION = re.compile(r"\b(?:banco|club|camara|escuela|colegio|fundacion|municip\w*|seleccion|grupo|policia|ejercito|armada|universidad|instituto|asociacion|"
                         r"federacion|bomberos|centro|agrupacion|sindicato|union|cooperativa|gobierno|ministerio|embajada|provincia|empresa|ciudadan[oa]|museo|"
                         r"regimiento|comunidad|iglesia|hospital|partido|convencion|copa|feria|atletico|deportivo|nacional|argentin[oa]|se desconoce)\b")
DESTINOS = [  # el primero que coincide gana; el texto original a veces trae nombres y no se publica
    ("Residencia de Olivos", r"olivos"),
    ("Museo, biblioteca o patrimonio", r"museo|bibliot|patrimonio(?! (?:personal|del senor))|archivo"),
    ("Sorteo entre empleados", r"sorteo"),
    ("Donación", r"dona|garrahan|hospital"),
    ("Devuelto", r"devuel"),
    ("Lo conserva el funcionario", r"conse?r?va|personal|en manos|particular|individual|para su uso|uso diario|^funcionario|patrimonio del senor"),
    ("Consumo", r"consum"),
    ("Casa de Gobierno", r"casa (?:de gobierno|rosada)"),
    ("Oficina u organismo público", r"minist|minsit|secret|despacho|direcc|oficina|privada|jefatura|ceremonial|cancill|agencia|cartera|unidad|coordinac|procurac"),
]
FINANCISTAS = [
    ("Organismo Internacional de Energía Atómica (OIEA)", r"\b(?:oiea|iaea)\b|energia atomica|atomic energy"),
    ("Banco Interamericano de Desarrollo (BID)", r"\bbid\b|banco interamericano de desarrollo|inter-american development"),
    ("Banco Mundial", r"banco mundial|world bank"),
    ("Organización Mundial de Aduanas (OMA)", r"mundial de aduanas|world customs"),
    ("Organización Meteorológica Mundial (OMM)", r"meteorologica mundial|world meteorolog"),
    ("CAF, Banco de Desarrollo de América Latina", r"\bcaf\b|desarrollo de america latina"),
]


def plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


def prolijo(t: str) -> str:
    """Espacios simples; si vino todo en mayúsculas o minúsculas, como título."""
    t = re.sub(r"\s+", " ", t).strip(" .-|")
    if len(t) > 5 and (t.isupper() or t.islower()):
        t = re.sub(r"\b(De|Del|La|Las|Los|El|Y|E|En|Para|Por|Con)\b", lambda m: m[0].lower(), t.title())
        t = t[:1].upper() + t[1:]
    return t


def nombre_propio(t: str) -> str:
    """«Juan Luís MANZUR» -> «Juan Luís Manzur»: corrige solo las palabras en mayúsculas o todo en minúsculas."""
    t = re.sub(r"\s+", " ", re.sub(r"\d+", "", t)).strip(" .-|")  # hay un CUIL escrito en medio de un apellido
    if t.islower():
        t = t.title()
    return " ".join(p.capitalize() if len(p) > 1 and p.isupper() and p[-1] != "." else p for p in t.split(" "))


def limpio(t: str, ocultar: re.Pattern | None = None) -> str:
    t = CORREO.sub("[correo]", DOCUMENTO.sub("[documento]", t))
    if ocultar:
        t = ocultar.sub("[nombre]", t)
    return re.sub(r"\s+", " ", re.sub(r'"{2,}', '"', t)).strip(" -.")


def fecha(t: str) -> str | None:
    """Fecha ISO, o None si falta o es imposible (hay un viaje anotado en 2924)."""
    try:
        d = date.fromisoformat(t[:10])
    except ValueError:
        return None
    return d.isoformat() if 2003 <= d.year <= date.today().year + 1 else None


def se_nombra(cargo: str, jurisdiccion: str) -> bool:
    c = plano(cargo).strip(" .-")
    if RANGO.search(c):
        return False
    if re.match(r"(?:vice)?president[ea] de la nacion|presidencia de la nacion|jef[ea](?:tura)? de gabinete de ministros|canciller", c):
        return True
    if re.fullmatch(r"ministr[oa]|secretari[oa]", c):  # a secas, en Cancillería puede ser un rango diplomático
        return not re.search(r"exterior|administracion publica|cancill", plano(jurisdiccion)) and bool(jurisdiccion.strip())
    return bool(re.match(r"(?:ministr[oa]|mtr[oa]\.?|secretari[oa]) ", c))


def quien(nombre: str, cargo: str, jurisdiccion: str) -> tuple[str | None, str]:
    """(nombre o None, cargo). La planilla anota en el cargo los regalos a la familia presidencial."""
    c = plano(cargo)
    if re.search(r"\bhij[oa]\b", c):
        return None, FAMILIAR
    if re.search(r"primera dama|senora de ", c):
        return None, "Primera Dama"
    m = re.match(r"\s*(?:Sra?\.?|Señora?)\s+([^-]+?)\s*-\s*(.+)", cargo, re.I)
    if m:
        nombre, cargo = m[1], m[2]
    elif re.search(r"\bsenora?\b|\bsrt?i?t?a\b", c):
        return None, FAMILIAR
    cargo = prolijo(cargo) or "Sin cargo informado"
    return (nombre_propio(nombre) if se_nombra(cargo, jurisdiccion) else None), limpio(cargo)


def categoria(t: str, reglas: list, otro: str) -> str:
    p = plano(t)
    if not p.strip(" -.|"):
        return SIN_DATO
    return next((n for n, r in reglas if re.search(r, p)), otro)


def nombres_reservados(filas: list[dict]) -> re.Pattern | None:
    """Nombres de pila de hijas e hijos que la planilla escribe en el cargo, para sacarlos también de las descripciones."""
    pilas = {m[1] for f in filas if re.search(r"\bhij[oa]\b", f["funcionario_funcion"], re.I)
             for m in re.finditer(r"Srt?i?t?a?\.?\s+(\w+)", f["funcionario_funcion"])}
    pilas -= {"Juliana"}  # figura como «Hija de la Primera Dama, Sra. Juliana…»: es la madre
    return re.compile(r"\b(?:%s)\b" % "|".join(map(re.escape, sorted(pilas))), re.I) if pilas else None


class Tabla:
    """Lista de textos con índice: une variantes que solo difieren en tildes o mayúsculas."""
    def __init__(self):
        self.ids, self.variantes = {}, defaultdict(Counter)

    def __call__(self, texto: str | None) -> int | None:
        if texto is None:
            return None
        i = self.ids.setdefault(plano(texto), len(self.ids))
        self.variantes[i][texto] += 1
        return i

    def lista(self) -> list[str]:
        # la grafía con más tildes y, a igualdad, la más usada
        tildes = lambda t: sum(c in "áéíóúñüÁÉÍÓÚÑÜ" for c in t)
        return [max(v, key=lambda t: (tildes(t), v[t])) for v in self.variantes.values()]


def sin_documento(entidad: str) -> str:
    t = limpio(prolijo(entidad))
    return SIN_DATO if not t or t == "[documento]" else t


def es_prueba(cargo: str, organismo: str) -> bool:
    """La planilla oficial conserva registros de prueba."""
    return "prueba" in (plano(cargo), plano(organismo))


def de_persona(cuit: str) -> bool:
    """CUIT de persona humana, aunque la planilla la haya anotado como persona jurídica u organismo."""
    return re.sub(r"\D", "", cuit)[:2] in ("20", "23", "24", "25", "26", "27")


def sin_persona(texto: str, *personas: tuple[str, str]) -> str:
    """Saca de un texto el nombre y apellido de quien regala o firma, con o sin tildes y en cualquier orden."""
    p = "".join(plano(c) or " " for c in texto)  # mismo largo que el original
    if len(p) != len(texto):
        return texto
    tramos = []
    for nombre, apellido in personas:
        n, a = (re.findall(r"\w+", plano(x)) for x in (nombre, apellido))
        if INSTITUCION.search(plano(f"{nombre} {apellido}")) or not n or not a or len(n[0]) < 3 or len(a[0]) < 3:
            continue
        for uno, otro in ((n, a), (a, n)):
            medio = r"\W+(?:\w+\W+){0,2}?"  # admite un segundo nombre
            cola = "".join(rf"(?:\W+{re.escape(x)})?" for x in otro[1:])
            tramos += [m.span() for m in re.finditer(rf"\b{re.escape(uno[0])}{medio}{re.escape(otro[0])}\b{cola}", p)]
    for i, j in sorted(tramos, reverse=True):
        texto = texto[:i] + "[nombre]" + texto[j:]
    return re.sub(r"(?:\[nombre\]\W*){2,}", "[nombre] ", texto)


def regalos(filas: list[dict]) -> dict:
    nombres, cargos, organismos, donantes, destinos, tipos = (Tabla() for _ in range(6))
    ocultar, salida = nombres_reservados(filas), []
    for f in filas:
        if es_prueba(f["funcionario_funcion"], f["funcionario_jurisdiccion"]):
            continue
        nombre, cargo = quien(f'{f["funcionario_nombre_completo"]} {f["funcionario_apellido_completo"]}',
                              f["funcionario_funcion"], f["funcionario_jurisdiccion"])
        personas = [(f["obsequiador_nombre_completo"], f["obsequiador_apellido_completo"]),
                    (f["obsequiador_nombre_representante"], f["obsequiador_apellido_representante"])]
        donante = PARTICULAR
        if f["obsequiador_tipo"] not in ("Persona Humana", "Otros no identificados") and not de_persona(f["obsequiador_cuit"]):
            entidad = f["obsequiador_organismo"] or f["obsequiador_razon_social"]
            # una sociedad puede llevar un apellido; solo se descarta si el campo es, entero, el nombre de una persona
            if not re.fullmatch(r"\W*nombre\W*", sin_persona(entidad, *personas)):
                donante = sin_documento(entidad)
        salida.append([fecha(f["obsequio_fecha_recepcion"]), limpio(sin_persona(f["obsequio_descripcion"], *personas), ocultar), nombres(nombre), cargos(cargo),
                       organismos(prolijo(f["funcionario_jurisdiccion"]) or SIN_DATO), donantes(donante),
                       destinos(categoria(f["obsequio_destino"], DESTINOS, "Otro")), tipos(f["obsequio_tipo"] or SIN_DATO)])
    salida.sort(key=lambda r: r[0] or "", reverse=True)
    return {"nombres": nombres.lista(), "cargos": cargos.lista(), "organismos": organismos.lista(), "donantes": donantes.lista(),
            "destinos": destinos.lista(), "tipos": tipos.lista(), "filas": salida}


def viajes(filas: list[dict]) -> dict:
    nombres, cargos, organismos, paises, fuentes = (Tabla() for _ in range(5))
    salida = []
    for f in filas:
        if es_prueba(f["funcionario_cargo"], f["funcionario_jurisdiccion"]):
            continue
        nombre, cargo = quien(f'{f["funcionario_nombre"]} {f["funcionario_apellido"]}', f["funcionario_cargo"], f["funcionario_jurisdiccion"])
        fuente = PARTICULAR
        if f["financiamiento_fuente"] != "Persona Humana" and not de_persona(f["financiamiento_cuit"]):
            t = f["financiamiento_organismo"] or f["financiamiento_razon_social"]
            fuente = categoria(t, FINANCISTAS, sin_documento(t))
        salida.append([fecha(f["viaje_fecha_inicio"]), fecha(f["viaje_fecha_fin"]), paises(nombre_propio(f["viaje_destino"]) or SIN_DATO),
                       limpio(f["evento_participacion"]), nombres(nombre), cargos(cargo),
                       organismos(prolijo(f["funcionario_jurisdiccion"]) or SIN_DATO), fuentes(fuente)])
    salida.sort(key=lambda r: r[0] or "", reverse=True)
    return {"nombres": nombres.lista(), "cargos": cargos.lista(), "organismos": organismos.lista(), "paises": paises.lista(),
            "fuentes": fuentes.lista(), "filas": salida}


def filtrados(filas: list[dict], texto: str) -> set[str]:
    """Documentos de las columnas de CUIL y CUIT que llegaron a la salida. Tiene que dar vacío."""
    documentos = {re.sub(r"\D", "", v or "") for f in filas for c, v in f.items() if c and c.endswith(("_cuil", "_cuit"))}
    documentos = {x for x in documentos if len(x) >= 7}
    return documentos & (set(re.findall(r"\d{7,}", texto)) | {re.sub(r"\D", "", x) for x in re.findall(r"\d[\d.\-]{6,}\d", texto)})


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        return r.read()


def bajar(paquete: str) -> tuple[list[dict], str]:
    """Filas del CSV acumulado más nuevo y su fecha de publicación. La URL cambia todos los meses."""
    recursos = json.loads(get(API + paquete))["result"]["resources"]
    r = max((r for r in recursos if r["url"].lower().endswith(".csv")), key=lambda r: r.get("last_modified") or r.get("created") or "")
    filas = list(csv.DictReader(io.StringIO(get(r["url"]).decode("utf-8-sig"))))
    return filas, (r.get("last_modified") or r.get("created") or "")[:10]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for paquete, reducir, archivo, minimo in ((REGALOS, regalos, "regalos.json", 9000), (VIAJES, viajes, "viajes.json", 2500)):
        filas, publicado = bajar(paquete)
        if len(filas) < minimo:  # el registro solo crece: un archivo corto es una descarga o una publicación fallida
            raise SystemExit(f"{paquete}: {len(filas)} filas, se esperaban al menos {minimo}")
        datos = {"fuente": f"https://datos.jus.gob.ar/dataset/{paquete}", "publicado": publicado,
                 "generado": datetime.now(timezone.utc).isoformat(timespec="minutes"), **reducir(filas)}
        texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
        if filtrados(filas, texto):
            raise SystemExit(f"{archivo}: quedaron documentos en la salida; no se publica")
        ruta = OUT / archivo
        tmp = ruta.with_suffix(".tmp")
        tmp.write_text(texto, encoding="utf-8")
        tmp.chmod(0o644)
        tmp.replace(ruta)
        print(f"{ruta}: {len(datos['filas'])} de {len(filas)} registros, {ruta.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

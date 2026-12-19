"""Mesas raras: elecciones nacionales 2015, 2017, 2019, 2021, 2023 y 2025.

Fuente: DINE, resultados provisorios por mesa (datos.gob.ar, CC-BY 4.0).
Uso: uv run pipeline/elecciones.py  ->  site/data/elecciones.json (notas de 2023)
                                       site/data/mesas/<año>/<distrito>.json (buscador de mesas)
"""

import json
import math
import shutil
import urllib.request
import zipfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "site" / "data" / "elecciones.json"

FUENTES = {
    "gen": (
        "https://www.argentina.gob.ar/sites/default/files/2023_generales_1.zip",
        "2023_Generales/ResultadoElectorales_2023_Generales.csv",
    ),
    "bal": (
        "https://www.argentina.gob.ar/sites/default/files/2023_segundavuelta.zip",
        "2023_segundavuelta/ResultadosElectorales_2023_SegundaVuelta.csv",
    ),
    "paso19": ("https://www.argentina.gob.ar/sites/default/files/2019-provisorios_paso.zip", "2019_PASO/ResultadosElectorales.csv"),
    "gen19": ("https://www.argentina.gob.ar/sites/default/files/2019-provisorios_generales.zip", "2019_Generales/ResultadosElectorales.csv"),
    "gen15": ("https://www.argentina.gob.ar/sites/default/files/2015-provisorios_generales.zip", "2015_Generales/ResultadosElectorales.csv"),
    "bal15": ("https://www.argentina.gob.ar/sites/default/files/2015-provisorios_ballotage.zip", "2015_Ballotage/ResultadosElectorales.csv"),
    "paso17": ("https://www.argentina.gob.ar/sites/default/files/2017-provisorios_paso.zip", "2017_PASO/ResultadosElectorales.csv"),
    "gen17": ("https://www.argentina.gob.ar/sites/default/files/2017-provisorios_generales.zip", "2017_Generales/ResultadosElectorales.csv"),
    "paso21": ("https://www.argentina.gob.ar/sites/default/files/2021-provisorios_paso.zip", "2021_PASO/ResultadosElectorales.csv"),
    "gen21": ("https://www.argentina.gob.ar/sites/default/files/2021-provisorios_generales.zip", "2021_Generales/ResultadosElectorales.csv"),
    "gen25": ("https://datos.mininterior.gob.ar/dataset/947e871a-650e-4b63-8939-ecb29acb717c/resource/"
              "a24110fb-bfcf-47a6-8aa7-2e53dab9caf5/download/elecciones_legislativas_2025.zip", "resultados2025.csv"),
}
# Cada año: hasta dos vueltas (tabla, nombre, cargo) y dos fuerzas (nombre, filtro SQL).
# "f" es la fuerza ganadora del año: sobre ella se mide el desvío y el salto, para que la vara sea la misma.
# En las legislativas cada coalición se presenta con nombres provinciales: se agrupan por nombre.
# Juntos por el Cambio 2021: "Juntos", "Juntos por …", "Cambia …" y ECO + Vamos Corrientes; no "Juntos Somos Río Negro".
JXC21 = ("(trim(agrupacion_nombre) = 'JUNTOS' or (agrupacion_nombre ilike '%JUNTOS POR%')"
         " or agrupacion_nombre ilike 'CAMBIA %' or agrupacion_nombre ilike 'ECO + VAMOS%')")
ANIOS = {
    2023: {"vueltas": [("gen", "General", 1), ("bal", "Balotaje", 1)], "cargo": "Presidente",
           "a": ("UxP", "agrupacion_id = 134"), "b": ("LLA", "agrupacion_id = 135"), "f": "b"},
    2019: {"vueltas": [("paso19", "PASO", 1), ("gen19", "General", 1)], "cargo": "Presidente",
           "a": ("Frente de Todos", "agrupacion_id = '136'"), "b": ("Juntos por el Cambio", "agrupacion_id = '135'"), "f": "a"},
    2015: {"vueltas": [("gen15", "General", 1), ("bal15", "Balotaje", 1)], "cargo": "Presidente",
           "a": ("FpV", "trim(agrupacion_id) = '0131'"), "b": ("Cambiemos", "trim(agrupacion_id) = '0135'"), "f": "b"},
    2017: {"vueltas": [("paso17", "PASO", 3), ("gen17", "General", 3)], "cargo": "Diputados nacionales",
           "a": ("Cambiemos", "(agrupacion_nombre ilike '%CAMBIEMOS%' or trim(agrupacion_nombre) = 'VAMOS JUNTOS')"),
           "b": ("Unidad Ciudadana", "agrupacion_nombre ilike '%UNIDAD CIUDADANA%'"), "f": "a"},
    2021: {"vueltas": [("paso21", "PASO", 3), ("gen21", "General", 3)], "cargo": "Diputados nacionales",
           "a": ("Juntos", JXC21), "b": ("Frente de Todos", "agrupacion_nombre ilike '%FRENTE DE TODOS%'"), "f": "a"},
    2025: {"vueltas": [("gen25", "General", 3)], "cargo": "Diputados nacionales",
           "a": ("LLA", "agrupacion_nombre ilike '%LIBERTAD AVANZA%'"), "b": ("Fuerza Patria", "agrupacion_nombre ilike '%FUERZA PATRIA%'"), "f": "a"},
}
TOP = 20
MIN_VOTOS = 50  # mesas con menos votos son puro ruido
MIN_MESAS_CIRCUITO = 8
KEY = "distrito_id, seccion_id, circuito_id, mesa_id"


def csv_de(nombre: str) -> Path:
    url, miembro = FUENTES[nombre]
    destino = RAW / nombre / Path(miembro).name
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    zpath = RAW / Path(url).name
    if not zpath.exists():
        print("bajando", url)
        urllib.request.urlretrieve(url, zpath)
    with zipfile.ZipFile(zpath) as z, z.open(miembro) as src, open(destino, "wb") as dst:
        shutil.copyfileobj(src, dst)
    return destino


def cargar(c: duckdb.DuckDBPyConnection) -> None:
    for cfg in ANIOS.values():
        for nombre, _, cargo in cfg["vueltas"]:
            # ids como enteros en todos los años (2019 los trae como texto con ceros)
            c.sql(f"""
            create table {nombre} as
            select distrito_id::int distrito_id, any_value(distrito_nombre) distrito,
                   seccion_id::int seccion_id, any_value(seccion_nombre) seccion,
                   trim(circuito_id) circuito_id, mesa_id::int mesa_id, any_value(mesa_electores) electores,
                   sum(votos_cantidad) total,
                   sum(votos_cantidad) filter (votos_tipo = 'POSITIVO') positivos,
                   sum(votos_cantidad) filter ({cfg['a'][1]}) a,
                   sum(votos_cantidad) filter ({cfg['b'][1]}) b,
                   list(votos_cantidad) filter (votos_tipo = 'POSITIVO' and votos_cantidad >= 10) conteos
            from read_csv('{csv_de(nombre).as_posix()}', all_varchar = true, ignore_errors = true, types = {{'votos_cantidad': 'BIGINT', 'mesa_electores': 'BIGINT'}})
            where cargo_id::int = {cargo} and coalesce(mesa_tipo, 'NATIVOS') like 'NATIVO%'  -- 2017 dice NATIVO
            group by all_except_votos
            having sum(votos_cantidad) > 0
            """.replace("all_except_votos", "distrito_id::int, seccion_id::int, trim(circuito_id), mesa_id::int"))


def filas(rel) -> list[dict]:
    cols = rel.columns
    return [dict(zip(cols, r)) for r in rel.fetchall()]


def vecinas(c, tabla: str, expr: str, base: str | None = None) -> None:
    """Crea `tabla`_z con la columna z: desvío robusto de `expr` contra el resto de su circuito."""
    c.sql(f"""
    create or replace table {tabla}_z as
    with b as (select *, {expr} x from {base or tabla} where positivos >= {MIN_VOTOS}),
    circ as (
        select distrito_id, seccion_id, circuito_id, median(x) med, count(*) n,
               list(round(x, 3) order by x) xs
        from b group by all having count(*) >= {MIN_MESAS_CIRCUITO}
    ),
    mad as (
        select distrito_id, seccion_id, circuito_id, median(abs(b.x - circ.med)) mad
        from b join circ using (distrito_id, seccion_id, circuito_id) group by all
    )
    select b.*, circ.med, circ.n, circ.xs,
           (b.x - circ.med) / greatest(1.4826 * mad.mad, 0.02) z
    from b join circ using (distrito_id, seccion_id, circuito_id)
           join mad using (distrito_id, seccion_id, circuito_id)
    """)


def mesa(r: dict) -> dict:
    return {
        "distrito": nombre(r["distrito"]),
        "seccion": nombre(r["seccion"]),
        "circuito": r["circuito_id"],
        "mesa": r["mesa_id"],
        "electores": r["electores"],
        "votos": int(r["total"]),
    }


def benford2(c, tablas) -> dict:
    """Segundo dígito de los conteos por fuerza (>= 10 votos) de todas las mesas de las tablas dadas."""
    obs = [0] * 10
    for t in tablas:
        for (d, n) in c.sql(f"""
            select substr(v::varchar, 2, 1)::int d, count(*) n
            from (select unnest(conteos) v from {t}) group by d
        """).fetchall():
            obs[d] += n
    esp = [sum(math.log10(1 + 1 / (10 * k + d)) for k in range(1, 10)) for d in range(10)]
    tot = sum(obs)
    return {"observado": [o / tot for o in obs], "esperado": esp, "n": tot}


MENORES = {"De", "Del", "La", "Las", "Los", "Y", "El"}


def nombre(x: str) -> str:
    """'CIUDAD AUTÓNOMA DE BUENOS AIRES' -> 'Ciudad Autónoma de Buenos Aires'; deja como está lo que ya viene bien."""
    if not x.isupper():
        return x
    return " ".join(w.lower() if i and w in MENORES else w for i, w in enumerate(x.title().split()))


def fichas(c) -> None:
    """Por año, un archivo por distrito con todas sus mesas, para el buscador "Buscá tu mesa".

    Cada mesa: [mesa, seccion, circuito, electores, votos1, pos1, a1, b1, votos2, pos2, a2, b2, z_part, z_fuerza, z_salto]
    (1 y 2 son las vueltas del año; si hay una sola, los campos de la 2 van vacíos).
    Cada circuito: [mediana participación, mediana fuerza, mediana salto, mesas].
    """
    indice = []
    for anio, cfg in ANIOS.items():
        v = [t for t, _, _ in cfg["vueltas"]]
        uno, ult = v[0], v[-1]
        f = cfg["f"]
        vecinas(c, f"p{anio}", "total / electores", base=uno)
        vecinas(c, f"f{anio}", f"{f} / positivos", base=ult)
        if len(v) == 2:
            c.sql(f"""create or replace table s{anio} as select d.*, u.{f} u_f, u.positivos u_pos, u.total u_total
                      from {ult} d join {uno} u using ({KEY}) where u.positivos >= {MIN_VOTOS}""")
            vecinas(c, f"s{anio}", f"{f} / positivos - u_f / u_pos", base=f"s{anio}")
        dos = f"left join {ult} d using ({KEY})" if len(v) == 2 else ""
        dsel = "d.total dt, d.positivos dp, d.a da, d.b db" if len(v) == 2 else "null dt, null dp, null da, null db"
        sal = f"left join s{anio}_z sz using ({KEY})" if len(v) == 2 else ""
        ssel = "sz.z zs, sz.med ms" if len(v) == 2 else "null zs, null ms"
        rel = c.sql(f"""
        select u.distrito_id, u.distrito, u.seccion_id, u.seccion, u.circuito_id, u.mesa_id, u.electores,
               u.total ut, u.positivos up, u.a ua, u.b ub, {dsel},
               pz.z zp, fz.z zf, {ssel}, pz.med mp, fz.med mf, pz.n n
        from {uno} u {dos}
        left join p{anio}_z pz using ({KEY}) left join f{anio}_z fz using ({KEY}) {sal}
        order by u.distrito_id, u.mesa_id
        """)
        r1 = lambda x: None if x is None else round(x, 1)
        r3 = lambda x: None if x is None else round(x, 3)
        n = lambda x: None if x is None else int(x)
        por = {}
        for m in filas(rel):
            d = por.setdefault(m["distrito_id"], {"distrito": nombre(m["distrito"]),
                                                  "secciones": {}, "circuitos": {}, "mesas": []})
            d["secciones"][m["seccion_id"]] = nombre(m["seccion"])
            if m["mp"] is not None:
                d["circuitos"][f"{m['seccion_id']}|{m['circuito_id']}"] = [r3(m["mp"]), r3(m["mf"]), r3(m["ms"]), m["n"]]
            d["mesas"].append([m["mesa_id"], m["seccion_id"], m["circuito_id"], n(m["electores"]),
                               n(m["ut"]), n(m["up"]), n(m["ua"]), n(m["ub"]), n(m["dt"]), n(m["dp"]), n(m["da"]), n(m["db"]),
                               r1(m["zp"]), r1(m["zf"]), r1(m["zs"])])
        destino = OUT.parent / "mesas" / str(anio)
        destino.mkdir(parents=True, exist_ok=True)
        for did, d in por.items():
            (destino / f"{did}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        indice.append({"anio": anio, "cargo": cfg["cargo"], "vueltas": [nom for _, nom, _ in cfg["vueltas"]],
                       "a": cfg["a"][0], "b": cfg["b"][0], "f": cfg["f"],
                       "distritos": {did: d["distrito"] for did, d in sorted(por.items())}})
        print(f"{destino}: {len(por)} distritos, {sum(len(d['mesas']) for d in por.values())} mesas")
    (OUT.parent / "mesas" / "indice.json").write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")


def nota(c, anio: int, cfg: dict) -> dict:
    """Los rankings de un año: participación, desvío de la ganadora, salto entre vueltas, imposibles, Benford."""
    v = [(t, nom) for t, nom, _ in cfg["vueltas"]]
    uno, ult = v[0][0], v[-1][0]
    f = cfg["f"]
    imposibles = filas(c.sql(" union all by name ".join(
        f"select *, '{nom}' eleccion, total / electores part from {t} where total > electores" for t, nom in v) + " order by part desc"))
    participacion = filas(c.sql(f"select * from p{anio}_z order by abs(z) desc limit {TOP}"))
    desvio = filas(c.sql(f"select * from f{anio}_z order by abs(z) desc limit {TOP}"))
    saltos = filas(c.sql(f"select * from s{anio}_z order by abs(z) desc limit {TOP}")) if len(v) == 2 else []
    base = lambda r: mesa(r) | {"mediana": round(r["med"], 3), "z": round(r["z"], 1), "vecinas": r["xs"]}
    return {
        "anio": anio, "cargo": cfg["cargo"], "vueltas": [nom for _, nom in v], "fuerza": cfg[f][0],
        "a": cfg["a"][0], "b": cfg["b"][0],
        "fuente": f"DINE, resultados provisorios por mesa {anio} (datos.gob.ar, CC-BY 4.0)",
        "mesas": {nom: c.sql(f"select count(*) from {t}").fetchall()[0][0] for t, nom in v},
        "imposibles": [mesa(r) | {"eleccion": r["eleccion"], "participacion": round(r["part"], 3)} for r in imposibles[:TOP]],
        "imposibles_total": len(imposibles),
        "participacion": [base(r) | {"participacion": round(r["x"], 3)} for r in participacion],
        "desvio": [base(r) | {"f": round(r["x"], 3)} for r in desvio],
        "saltos": [base(r) | {"votos_uno": int(r["u_total"]) if r.get("u_total") else None,
                              "f_uno": round(r["u_f"] / r["u_pos"], 3), "f_dos": round(r[f] / r["positivos"], 3),
                              "salto": round(r["x"], 3)} for r in saltos],
        "benford2": benford2(c, [t for t, _ in v]),
    }


def main() -> None:
    c = duckdb.connect()
    cargar(c)
    fichas(c)
    for anio, cfg in ANIOS.items():
        out = nota(c, anio, cfg)
        ruta = OUT if anio == 2023 else OUT.with_name(f"elecciones_{anio}.json")
        ruta.write_text(json.dumps(out, ensure_ascii=False, default=float), encoding="utf-8")
        print(f"{ruta}: {out['imposibles_total']} imposibles, z máx. desvío {out['desvio'][0]['z']}, "
              f"salto {out['saltos'][0]['z'] if out['saltos'] else '-'}")


if __name__ == "__main__":
    main()

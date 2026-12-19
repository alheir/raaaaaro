"""Mesas raras, elecciones presidenciales 2023 (generales y balotaje).

Fuente: DINE, resultados provisorios por mesa (datos.gob.ar, CC-BY 4.0).
Uso: uv run pipeline/elecciones.py  ->  site/data/elecciones.json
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
}
UXP, LLA = 134, 135
TOP = 20
MIN_VOTOS = 50  # mesas con menos votos son puro ruido
MIN_MESAS_CIRCUITO = 8
KEY = "distrito_id, seccion_id, circuito_id, mesa_id"


def csv_de(nombre: str) -> Path:
    url, miembro = FUENTES[nombre]
    destino = RAW / Path(miembro).name
    if destino.exists():
        return destino
    RAW.mkdir(parents=True, exist_ok=True)
    zpath = RAW / Path(url).name
    if not zpath.exists():
        print("bajando", url)
        urllib.request.urlretrieve(url, zpath)
    with zipfile.ZipFile(zpath) as z, z.open(miembro) as src, open(destino, "wb") as dst:
        shutil.copyfileobj(src, dst)
    return destino


def cargar(c: duckdb.DuckDBPyConnection) -> None:
    for nombre in FUENTES:
        c.sql(f"""
        create table {nombre} as
        select distrito_id, any_value(distrito_nombre) distrito,
               seccion_id, any_value(seccion_nombre) seccion,
               circuito_id, mesa_id, any_value(mesa_electores) electores,
               sum(votos_cantidad) total,
               sum(votos_cantidad) filter (votos_tipo = 'POSITIVO') positivos,
               sum(votos_cantidad) filter (agrupacion_id = {UXP}) uxp,
               sum(votos_cantidad) filter (agrupacion_id = {LLA}) lla,
               list(votos_cantidad) filter (votos_tipo = 'POSITIVO' and votos_cantidad >= 10) conteos
        from read_csv('{csv_de(nombre).as_posix()}')
        where cargo_id = 1
        group by {KEY}
        having sum(votos_cantidad) > 0
        """)


def filas(rel) -> list[dict]:
    cols = rel.columns
    return [dict(zip(cols, r)) for r in rel.fetchall()]


def vecinas(c, tabla: str, expr: str) -> None:
    """Agrega a `tabla` la columna z: desvío robusto de `expr` contra el resto de su circuito."""
    c.sql(f"""
    create or replace table {tabla}_z as
    with b as (select *, {expr} x from {tabla} where positivos >= {MIN_VOTOS}),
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
        "distrito": r["distrito"],
        "seccion": r["seccion"],
        "circuito": r["circuito_id"],
        "mesa": r["mesa_id"],
        "electores": r["electores"],
        "votos": int(r["total"]),
    }


def benford2(c) -> dict:
    """Segundo dígito de los conteos por fuerza (>= 10 votos), todas las mesas, balotaje y generales."""
    obs = [0] * 10
    for t in FUENTES:
        for (d, n) in c.sql(f"""
            select substr(v::varchar, 2, 1)::int d, count(*) n
            from (select unnest(conteos) v from {t}) group by d
        """).fetchall():
            obs[d] += n
    esp = [sum(math.log10(1 + 1 / (10 * k + d)) for k in range(1, 10)) for d in range(10)]
    tot = sum(obs)
    return {"observado": [o / tot for o in obs], "esperado": esp, "n": tot}


def fichas(c) -> None:
    """Un archivo por distrito con todas sus mesas, para el buscador "Buscá tu mesa".

    Cada mesa: [mesa, seccion, circuito, electores, votos_gen, pos_gen, uxp_gen, lla_gen,
                votos_bal, pos_bal, uxp_bal, lla_bal, z_part, z_lla, z_salto]
    Cada circuito: [mediana participación, mediana LLA balotaje, mediana salto, mesas].
    """
    destino = OUT.parent / "mesas"
    destino.mkdir(parents=True, exist_ok=True)
    rel = c.sql(f"""
    select g.distrito_id, g.distrito, g.seccion_id, g.seccion, g.circuito_id, g.mesa_id, g.electores,
           g.total gt, g.positivos gp, g.uxp gu, g.lla gl, b.total bt, b.positivos bp, b.uxp bu, b.lla bl,
           gz.z zp, bz.z zl, sz.z zs, gz.med mp, bz.med ml, sz.med ms, gz.n n
    from gen g left join bal b using ({KEY})
    left join gen_z gz using ({KEY}) left join bal_z bz using ({KEY}) left join salto_z sz using ({KEY})
    order by g.distrito_id, g.mesa_id
    """)
    r1 = lambda x: None if x is None else round(x, 1)
    r3 = lambda x: None if x is None else round(x, 3)
    n = lambda x: None if x is None else int(x)
    por = {}
    for f in filas(rel):
        d = por.setdefault(f["distrito_id"], {"distrito": f["distrito"], "secciones": {}, "circuitos": {}, "mesas": []})
        d["secciones"][f["seccion_id"]] = f["seccion"]
        if f["mp"] is not None:
            d["circuitos"][f"{f['seccion_id']}|{f['circuito_id']}"] = [r3(f["mp"]), r3(f["ml"]), r3(f["ms"]), f["n"]]
        d["mesas"].append([f["mesa_id"], f["seccion_id"], f["circuito_id"], n(f["electores"]),
                           n(f["gt"]), n(f["gp"]), n(f["gu"]), n(f["gl"]), n(f["bt"]), n(f["bp"]), n(f["bu"]), n(f["bl"]),
                           r1(f["zp"]), r1(f["zl"]), r1(f["zs"])])
    indice = []
    for did, d in por.items():
        (destino / f"{did}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        indice.append({"id": did, "distrito": d["distrito"], "mesas": len(d["mesas"])})
    (destino / "indice.json").write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
    print(f"{destino}: {len(indice)} distritos, {sum(i['mesas'] for i in indice)} mesas")


def main() -> None:
    c = duckdb.connect()
    cargar(c)

    imposibles = filas(c.sql("""
        select *, 'generales' eleccion, total / electores part from gen where total > electores
        union all by name
        select *, 'balotaje' eleccion, total / electores part from bal where total > electores
        order by part desc
    """))

    vecinas(c, "gen", "total / electores")
    participacion = filas(c.sql(f"select * from gen_z order by abs(z) desc limit {TOP}"))

    vecinas(c, "bal", "lla / positivos")
    desvio = filas(c.sql(f"select * from bal_z order by abs(z) desc limit {TOP}"))

    c.sql(f"""
    create table salto as
    select b.*, g.total g_total, g.lla g_lla, g.positivos g_pos
    from bal b join gen g using ({KEY})
    where g.positivos >= {MIN_VOTOS}
    """)
    vecinas(c, "salto", "lla / positivos - g_lla / g_pos")
    saltos = filas(c.sql(f"select * from salto_z order by abs(z) desc limit {TOP}"))

    fichas(c)

    out = {
        "fuente": "DINE, resultados provisorios por mesa 2023 (datos.gob.ar, CC-BY 4.0)",
        "mesas": {t: c.sql(f"select count(*) from {t}").fetchall()[0][0] for t in FUENTES},
        "imposibles": [
            mesa(r) | {"eleccion": r["eleccion"], "participacion": round(r["part"], 3)}
            for r in imposibles[:TOP]
        ],
        "imposibles_total": len(imposibles),
        "participacion": [
            mesa(r) | {"participacion": round(r["x"], 3), "mediana": round(r["med"], 3), "z": round(r["z"], 1), "vecinas": r["xs"]}
            for r in participacion
        ],
        "desvio": [
            mesa(r) | {"lla": round(r["x"], 3), "mediana": round(r["med"], 3), "z": round(r["z"], 1), "vecinas": r["xs"]}
            for r in desvio
        ],
        "saltos": [
            mesa(r) | {"votos_gen": int(r["g_total"]), "lla_gen": round(r["g_lla"] / r["g_pos"], 3), "lla_bal": round(r["lla"] / r["positivos"], 3),
                       "salto": round(r["x"], 3), "mediana": round(r["med"], 3), "z": round(r["z"], 1), "vecinas": r["xs"]}
            for r in saltos
        ],
        "benford2": benford2(c),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, default=float), encoding="utf-8")
    print(f"{OUT}: {len(out['imposibles'])} imposibles ({len(imposibles)} total), "
          f"{len(desvio)} desvíos, {len(saltos)} saltos")


if __name__ == "__main__":
    main()

"""Dominios .ar: altas y transferencias diarias publicadas por NIC Argentina.

Fuente: https://rdlist.nic.ar/rd_list/ (un CSV por día, sin login).
Privacidad: el CSV trae titular y CUIT; acá se descartan al leer y nunca se escriben a disco.
De cada fila se guarda solo tipo, dominio, zona y hora, en un TSV por día (estado).

Uso: uv run pipeline/dominios.py  ->  site/data/dominios.json
Variables: RAAAAARO_OUT_DOMINIOS (salida), RAAAAARO_ESTADO_NIC (carpeta de estado).
Solo biblioteca estándar.
"""

import csv
import io
import json
import os
import re
import statistics
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("RAAAAARO_OUT_DOMINIOS", ROOT / "site" / "data" / "dominios.json"))
ESTADO = Path(os.environ.get("RAAAAARO_ESTADO_NIC", ROOT / "data" / "nic"))
BASE = "https://rdlist.nic.ar/rd_list/"
DIAS = 120          # historia que se mantiene
UA = {"User-Agent": "raaaaaro (datos abiertos)"}
FILA = re.compile(r'<td><span class="tablesaw-cell-content">(\d\d-\d\d-\d{4})</span></td>.*?download/(\d+)/csv/', re.S)


def get(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read().decode("utf-8", "replace")


def reducir(texto: str) -> list[list[str]]:
    """CSV de NIC -> [tipo, dominio, zona, hora]. Titular, documento e id quedan afuera."""
    return [[r["tipo"], r["dominio"].lower(), r["zona"], r["fecha_registro"][11:13]]
            for r in csv.DictReader(io.StringIO(texto)) if r.get("dominio")]


def actualizar() -> None:
    ESTADO.mkdir(parents=True, exist_ok=True)
    corte = date.today() - timedelta(days=DIAS)
    for pagina in range(1, 40):
        filas = FILA.findall(get(f"{BASE}?page={pagina}"))
        if not filas:
            break
        viejo = False
        for f, ident in filas:
            dia = datetime.strptime(f, "%d-%m-%Y").date()
            if dia < corte:
                viejo = True
                continue
            destino = ESTADO / f"{dia}.tsv"
            if destino.exists():
                continue
            rows = reducir(get(f"{BASE}download/{ident}/csv/"))
            tmp = destino.with_suffix(".tmp")
            tmp.write_text("\n".join("\t".join(r) for r in rows), encoding="utf-8")
            tmp.replace(destino)
            print("  bajado", dia, len(rows), flush=True)
            time.sleep(1)  # de a uno, sin apuro
        if viejo:
            break
    for p in ESTADO.glob("*.tsv"):  # lo que salió de la ventana se borra
        if date.fromisoformat(p.stem) < corte:
            p.unlink()


def palabras(dominio: str) -> set[str]:
    return {w for w in re.split(r"[^a-zñ]+", dominio) if len(w) >= 4}


def analizar() -> dict:
    dias = {}
    for p in sorted(ESTADO.glob("*.tsv")):
        txt = p.read_text(encoding="utf-8")
        dias[p.stem] = [l.split("\t") for l in txt.splitlines() if l]
    fechas = sorted(dias)
    serie = [[f, sum(r[0] == "A" for r in dias[f]), sum(r[0] != "A" for r in dias[f])] for f in fechas]
    ult = fechas[-1]
    d_ult = date.fromisoformat(ult)
    mismos = [s[1] for s in serie if date.fromisoformat(s[0]).weekday() == d_ult.weekday() and s[0] != ult][-8:]
    habitual = statistics.median(mismos) if mismos else None

    altas = lambda fs: [r for f in fs for r in dias[f] if r[0] == "A"]
    # vocabulario: palabras sueltas (separadas por guiones o números) presentes en al menos 5 dominios de la ventana
    cuenta = Counter(w for r in altas(fechas) for w in palabras(r[1]))
    vocab = sorted((w for w, n in cuenta.items() if n >= 5), key=len, reverse=True)
    patron = re.compile("|".join(map(re.escape, vocab))) if vocab else None

    def contiene(fs):
        por = defaultdict(set)
        for r in altas(fs):
            for m in set(patron.findall(r[1])):
                por[m].add(r[1] + "." + r[2])
        return por

    def picos(semana, previas):
        ahora, antes = contiene(semana), contiene(previas)
        semanas_previas = max(len(previas) / 7, 1)
        pal = []
        for w, doms in ahora.items():
            base = len(antes.get(w, ())) / semanas_previas
            if len(doms) >= 4 and len(doms) >= 3 * (base + 1):
                pal.append({"palabra": w, "semana": len(doms), "habitual": round(base, 1),
                            "ejemplos": sorted(doms, key=len)[:3]})
        # una campaña (muchos dominios con la misma raíz) se muestra una vez: las palabras que comparten
        # la mayoría de sus dominios con una de más arriba se suman a esa como "junto"
        grupos = []
        for x in sorted(pal, key=lambda x: -x["semana"]):
            doms = ahora[x["palabra"]]
            g = next((g for g in grupos if len(doms & g["_doms"]) >= len(doms) / 2), None)
            if g:
                g["junto"].append(x["palabra"]); g["_doms"] |= doms
            else:
                grupos.append(x | {"junto": [], "_doms": set(doms)})
        for g in grupos:
            g["dominios"] = len(g.pop("_doms"))
        return grupos[:8]

    # cada semana cerrada contra las ocho anteriores; la primera es la actual
    semanas = []
    for k in range(0, len(fechas) - 63 + 1, 7):
        fin = len(fechas) - k
        sem = fechas[fin - 7:fin]
        semanas.append({"desde": sem[0], "hasta": sem[-1], "palabras": picos(sem, fechas[fin - 63:fin - 7])})
    pal = semanas[0]["palabras"] if semanas else []

    ult28 = altas(fechas[-28:])
    horas = Counter(int(r[3]) for r in ult28 if r[3].isdigit())
    zonas = Counter(r[2] for r in ult28)
    return {
        "fuente": "NIC Argentina, altas y transferencias diarias (rdlist.nic.ar)",
        "generado": datetime.now().astimezone().isoformat(timespec="minutes"),
        "ultimo": {"fecha": ult, "altas": serie[-1][1], "transferencias": serie[-1][2], "habitual": habitual},
        "serie": serie,
        "palabras": pal,
        "semanas": semanas,
        "horas": [horas.get(h, 0) for h in range(24)],
        "zonas": zonas.most_common(),
    }


def main() -> None:
    try:
        actualizar()
    except Exception as e:  # sin red, se analiza lo que ya hay
        print("NIC no respondió:", e)
    out = analizar()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(OUT)
    # lista para el buscador por palabra: solo altas, dominio y día (índice en "fechas")
    fechas = sorted(p.stem for p in ESTADO.glob("*.tsv"))
    lista = {"fechas": fechas, "d": [[r[1] + "." + r[2], i] for i, f in enumerate(fechas)
                                     for r in (l.split("\t") for l in (ESTADO / f"{f}.tsv").read_text(encoding="utf-8").splitlines() if l)
                                     if r[0] == "A"]}
    ruta = OUT.with_name("dominios_lista.json")
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(lista, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(ruta)
    u = out["ultimo"]
    print(f"{OUT}: {len(out['serie'])} días, último {u['fecha']} con {u['altas']} altas (habitual {u['habitual']}), "
          f"palabras {[p['palabra'] for p in out['palabras'][:6]]}")


if __name__ == "__main__":
    assert reducir("tipo,dominio,zona,id_dominio,titular,numero_doc,tipo_doc,fecha_registro\n"
                   "A,Hola,com.ar,1,X Y,20,CUIT,2026-12-04 17:21:51\n") == [["A", "hola", "com.ar", "17"]]
    assert palabras("mundial-2026x-ar") == {"mundial"}
    main()

"""Vehículos inscriptos por provincia desde 2000, y por marca y modelo desde 2018, con las denuncias de robo.

Fuente: Registro de la Propiedad Automotor, en datos.jus.gob.ar (CC-BY 4.0), un zip por año. Una fila es un vehículo: los totales coinciden con la estadística
oficial mensual (menos de 0,3 % de diferencia por año). No se deduplica: las filas iguales son flotas.
Del titular no se lee nada, y de los autos antiguos se omite la provincia.

Uso: uv run pipeline/autos.py  ->  site/data/autos.json. Guarda los zip en data/autos/ (~100 MB) y vuelve a bajar
solo el año en curso, cuando aparece un mes nuevo. Solo biblioteca estándar.
"""
import csv
import io
import json
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / "data/autos"
OUT = RAIZ / "site/data/autos.json"
API = "https://datos.jus.gob.ar/api/3/action/package_show?id="
INSCRIPCIONES, ROBOS = "inscripciones-iniciales-de-autos", "robos-y-recuperos-de-autos"
ESTADISTICA = "estadistica-de-tramites-de-automotores"
ANTIGUO = 1930  # hasta este año de modelo se listan uno por uno


def pedir(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "raaaaaro (datos abiertos)"}), timeout=120) as r:
        return r.read()


def bajar(paquete: str) -> tuple[dict[int, Path], str]:
    """Zip por año y último mes publicado (AAAA-MM)."""
    urls = [r["url"] for r in json.loads(pedir(API + paquete))["result"]["resources"]]
    mes = max(m[1] for u in urls if (m := re.search(r"-(\d{6})\.csv$", u)))
    sello = CACHE / f"{paquete}.txt"
    nuevo = not sello.exists() or sello.read_text() != mes
    zips = {}
    for u in urls:
        if not (m := re.search(r"-(\d{4})\.zip$", u)):
            continue
        ruta = zips[int(m[1])] = CACHE / u.rsplit("/", 1)[1]
        if not ruta.exists() or (nuevo and m[1] == mes[:4]):
            tmp = ruta.with_suffix(".tmp")
            tmp.write_bytes(pedir(u))
            assert zipfile.is_zipfile(tmp), u
            tmp.replace(ruta)
    sello.write_text(mes)
    return zips, f"{mes[:4]}-{mes[4:]}"


def filas(ruta: Path):
    with zipfile.ZipFile(ruta) as z:
        for n in z.namelist():
            if n.endswith(".csv"):
                yield from csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig", errors="replace"))


def limpio(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip() or "SIN DATO"


def resumir(inscripciones, robos, anios: list[int]) -> dict:
    pos = {str(a): i for i, a in enumerate(anios)}
    cuenta = defaultdict(lambda: ([0] * len(anios), [0] * len(anios)))
    origen, antiguos = {k: [0] * len(anios) for k in ("nacional", "importado")}, Counter()
    for x in inscripciones:
        i = pos[x["tramite_fecha"][:4]]
        marca, modelo = limpio(x["automotor_marca_descripcion"]), limpio(x["automotor_modelo_descripcion"])
        cuenta[marca, modelo][0][i] += 1
        nacional = x["automotor_origen"] == "Nacional"
        origen["nacional" if nacional else "importado"][i] += 1
        anio = x["automotor_anio_modelo"].strip()
        if anio.isdigit() and 1880 < int(anio) <= ANTIGUO:
            antiguos[int(anio), marca, modelo, anios[i], nacional] += 1
    for x in robos:
        if not x["tramite_tipo"].startswith("DENUNCIA"):  # el recupero es otro trámite y no mide cuántos aparecen
            continue
        cuenta[limpio(x["automotor_marca_descripcion"]), limpio(x["automotor_modelo_descripcion"])][1][pos[x["tramite_fecha"][:4]]] += 1
    marcas = sorted({m for m, _ in cuenta})
    n = {m: i for i, m in enumerate(marcas)}
    return {"anios": anios, "origen": origen, "marcas": marcas,
            "modelos": [[n[m], mod, ins if any(ins) else 0, rob if any(rob) else 0] for (m, mod), (ins, rob) in sorted(cuenta.items())],
            "antiguos": [list(k) for k, c in sorted(antiguos.items()) for _ in range(c)]}


def provincias(texto: str) -> dict:
    """Total anual por provincia, de la estadística oficial que empieza en 2000."""
    cuenta = defaultdict(Counter)
    for x in csv.DictReader(io.StringIO(texto)):
        cuenta[x["provincia_inscripcion_inicial"]][int(x["anio_inscripcion_inicial"])] += int(x["cantidad_inscripciones_iniciales"] or 0)
    anios = sorted({a for c in cuenta.values() for a in c})
    return {"desde": anios[0], "totales": {p: [c[a] for a in range(anios[0], anios[-1] + 1)] for p, c in sorted(cuenta.items())}}


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (zi, mes), (zr, mes_robos) = bajar(INSCRIPCIONES), bajar(ROBOS)
    anios = sorted(zi)
    assert anios == sorted(zr) == list(range(anios[0], anios[-1] + 1)), (anios, sorted(zr))
    d = resumir((x for a in anios for x in filas(zi[a])), (x for a in anios for x in filas(zr[a])), anios)
    total = sum(map(sum, d["origen"].values()))
    assert total > 4_000_000, total
    url = next(r["url"] for r in json.loads(pedir(API + ESTADISTICA))["result"]["resources"] if "inscripciones-iniciales" in r["url"])
    d = {"hasta": min(mes, mes_robos), "provincias": provincias(pedir(url).decode("utf-8-sig")), **d}
    for i, a in enumerate(anios):  # las dos fuentes tienen que contar lo mismo
        oficial = sum(t[a - d["provincias"]["desde"]] for t in d["provincias"]["totales"].values())
        assert abs(d["origen"]["nacional"][i] + d["origen"]["importado"][i] - oficial) < oficial * .01, (a, oficial)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(OUT)
    print(f"{OUT}: {total} vehículos, {len(d['modelos'])} modelos, {len(d['antiguos'])} antiguos, hasta {d['hasta']}, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

"""Clasificados: lo que informan bancos y financieras al Régimen de Transparencia del BCRA.

Fuente: BCRA, API Régimen de Transparencia v1.0 (api.bcra.gob.ar/transparencia).
Uso: uv run pipeline/bancos.py  ->  site/data/bancos.json
"""

import json
import os
import re
import statistics
import urllib.request
from datetime import date, timedelta
from pathlib import Path

API = "https://api.bcra.gob.ar/transparencia/v1.0"
OUT = Path(os.environ.get("RAAAAARO_OUT_BANCOS") or Path(__file__).resolve().parent.parent / "site" / "data" / "bancos.json")
VIGENTE = (date.today() - timedelta(days=365)).isoformat()  # avisos informados en el último año
NO_PESOS = re.compile(r"UVA|UVI|D[OÓ]LAR|USD|U\$S|U\$D|EURO|T[IÍ]TULO", re.I)  # sin \b: aparecen pegados ("PFPRCUVA")


def get(ep: str) -> list[dict]:
    req = urllib.request.Request(f"{API}/{ep}", headers={"User-Agent": "raaaaaro (datos abiertos)"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["results"]


def nombre(p: dict) -> str:
    return (p.get("nombreCorto") or p.get("nombreCompleto") or "").strip()


def vigentes(rows: list[dict]) -> list[dict]:
    return [p for p in rows if (p.get("fechaInformacion") or "") >= VIGENTE]


def resumen(xs: list[float]) -> dict:
    q = statistics.quantiles(xs, n=20)
    return {"n": len(xs), "p05": q[0], "mediana": statistics.median(xs), "p95": q[-1], "max": max(xs), "min": min(xs)}


def main() -> None:
    prest = [
        {"e": p["descripcionEntidad"].strip(), "n": nombre(p), "tea": p["tasaEfectivaAnualMaxima"],
         "cft": p["costoFinancieroEfectivoTotalMaximo"], "monto": p["montoMaximoOtorgable"],
         "plazo": p["plazoMaximoOtorgable"], "f": p["fechaInformacion"]}
        for p in vigentes(get("Prestamos/Personales"))
        if p.get("costoFinancieroEfectivoTotalMaximo") and p.get("tasaEfectivaAnualMaxima")
        and not NO_PESOS.search(nombre(p) + " " + (p.get("nombreCompleto") or "") + " " + (p.get("denominacion") or ""))
    ]
    plazos = [
        {"e": p["descripcionEntidad"].strip(), "n": nombre(p), "tea": p["tasaEfectivaAnualMinima"],
         "monto": p["montoMinimoInvertir"], "dias": p["plazoMinimoInvertirDias"], "canal": p["canalConstitucion"],
         "f": p["fechaInformacion"]}
        for p in vigentes(get("PlazosFijos"))
        # UVA y moneda extranjera informan tasas de 0,01%: no se comparan con los de pesos
        # menos de 1% es casi siempre moneda extranjera mal rotulada o un dato incompleto
        if (p.get("tasaEfectivaAnualMinima") or 0) >= 1 and not NO_PESOS.search(nombre(p) + " " + (p.get("nombreCompleto") or ""))
        and (p.get("denominacion") or "PESOS").upper().startswith("PESO")
    ]
    tarjetas = [
        {"e": p["descripcionEntidad"].strip(), "n": nombre(p), "seg": p.get("segmento"),
         "com": p["comisionMaximaAdministracionMantenimiento"], "renov": p.get("comisionMaximaRenovacion"),
         "fin": p.get("tasaEfectivaAnualMaximaFinanciacion"), "adel": p.get("tasaEfectivaAnualMaximaAdelantoEfectivo"),
         "f": p["fechaInformacion"]}
        for p in vigentes(get("TarjetasCredito")) if p.get("comisionMaximaAdministracionMantenimiento")
    ]
    paquetes = [
        {"e": p["descripcionEntidad"].strip(), "n": nombre(p), "seg": p.get("segmento"),
         "com": p["comisionMaximaMantenimiento"], "ingreso": p.get("ingresoMinimoMensual"), "f": p["fechaInformacion"]}
        for p in vigentes(get("PaquetesProductos")) if p.get("comisionMaximaMantenimiento")
    ]

    # una misma entidad a veces informa el mismo producto dos veces
    def unicos(rows):
        vistos = set()
        return [r for r in rows if not ((k := tuple(sorted(r.items()))) in vistos or vistos.add(k))]
    prest, plazos, tarjetas, paquetes = map(unicos, (prest, plazos, tarjetas, paquetes))

    out = {
        "fuente": "BCRA, Régimen de Transparencia (api.bcra.gob.ar)",
        "generado": date.today().isoformat(),
        "vigente_desde": VIGENTE,
        "resumen": {
            "cft": resumen([p["cft"] for p in prest]),
            "plazo_tea": resumen([p["tea"] for p in plazos]),
            "tarjeta_com": resumen([p["com"] for p in tarjetas]),
            "paquete_com": resumen([p["com"] for p in paquetes]),
        },
        "prestamos": prest, "plazos": plazos, "tarjetas": tarjetas, "paquetes": paquetes,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.chmod(0o644)
    tmp.replace(OUT)
    print(f"{OUT}: {len(prest)} préstamos, {len(plazos)} plazos fijos, {len(tarjetas)} tarjetas, "
          f"{len(paquetes)} paquetes, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()

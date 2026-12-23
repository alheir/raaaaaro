"""Gráfico de la nota /recortes/parana-diciembre/: los diciembres del Paraná en Corrientes, 1990-2026.

Usa los promedios diarios que ya guardó rios_historia.py y pide al INA los de diciembre de 2026.
Uso: python pipeline/grafico_parana.py   (el pedido se guarda, así que el dibujo no cambia al repetirlo)
"""
import json
from pathlib import Path

from rios import diarios, get

RAIZ = Path(__file__).resolve().parent.parent
SERIE, EVACUACION = 19, 7.0
HISTORIA = RAIZ / "data/rios_historia" / f"{SERIE}.json"
ESTE_MES = RAIZ / "data/parana_2026-12.json"
OUT = RAIZ / "site/recortes/parana-diciembre/grafico.svg"


def x(dia: int) -> float:
    return round(48 + (dia - 1) * 452 / 30, 1)


def y(m: float) -> float:
    return round(262 - m * 28, 1)


def linea(dias: dict[str, float]) -> str:
    return "M" + "L".join(f"{x(int(d[8:]))} {y(v)}" for d, v in sorted(dias.items()))


def main() -> None:
    if not ESTE_MES.exists():
        obs = get(f"obs/puntual/observaciones?series_id={SERIE}&timestart=2026-12-01T03:00:00Z&timeend=2026-12-23T02:59:59Z&format=json")
        ESTE_MES.write_text(json.dumps(diarios(obs)), encoding="utf-8")
    actual = {d: v for d, v in json.loads(ESTE_MES.read_text(encoding="utf-8")).items() if "2026-12-01" <= d <= "2026-12-22"}
    dic = {a: {d: v for d, v in dias.items() if d[5:7] == "12"}
           for a, dias in json.loads(HISTORIA.read_text(encoding="utf-8")).items()}
    dic = {a: d for a, d in dic.items() if d}
    anterior = max(dic, key=lambda a: max(dic[a].values()))
    dia, pico = max(actual.items(), key=lambda kv: kv[1])
    dia15, pico15 = max(dic[anterior].items(), key=lambda kv: kv[1])
    coma = lambda v: f"{v:.2f}".replace(".", ",")
    print(len(dic), "diciembres;", anterior, dia15, pico15, "| 2026:", dia, pico, actual)
    grises = "".join(f'<path d="{linea(d)}"/>' for a, d in dic.items() if a != anterior)
    OUT.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 300" role="img" aria-labelledby="titulo descripcion">
  <title id="titulo">El Paraná en Corrientes, todos los diciembres desde 1990</title>
  <desc id="descripcion">Altura media diaria. El 22 de diciembre de 2026 marcó {coma(pico)} metros. El máximo anterior en un diciembre era de {coma(pico15)}, en {anterior}.</desc>
  <style>text {{ fill: #262018; font: 14px monospace }} .rojo {{ fill: #b51d14 }}</style>
  <rect width="520" height="300" fill="#f2ece0"/>
  <g stroke="#837968" stroke-opacity=".4" stroke-dasharray="2 3">{"".join(f'<path d="M48 {y(m)}H500"/>' for m in (0, 2, 4, 6, 8))}</g>
  <path d="M48 {y(EVACUACION)}H500" stroke="#262018" stroke-dasharray="7 4"/>
  <g fill="none" stroke="#837968" stroke-opacity=".6" stroke-width=".9">{grises}</g>
  <path d="{linea(dic[anterior])}" fill="none" stroke="#262018" stroke-width="2"/>
  <path d="{linea(actual)}" fill="none" stroke="#b51d14" stroke-width="3.5"/>
  <circle cx="{x(int(dia[8:]))}" cy="{y(pico)}" r="5" fill="#b51d14"/>
  {"".join(f'<text x="38" y="{y(m) + 5}" text-anchor="end">{m}</text>' for m in (0, 2, 4, 6, 8))}
  <text x="10" y="18">metros</text>
  <text x="{x(int(dia[8:])) + 10}" y="{y(pico) - 4}" class="rojo">2026: {coma(pico)}</text>
  <text x="54" y="{y(EVACUACION) - 6}">evacuación: 7 m</text>
  <text x="48" y="284">1 dic</text><text x="{x(15)}" y="284" text-anchor="middle">15 dic</text><text x="500" y="284" text-anchor="end">31 dic</text>
</svg>
""", encoding="utf-8")


if __name__ == "__main__":
    main()

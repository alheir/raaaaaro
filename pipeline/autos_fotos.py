"""Fotos de modelos para la nota de los autos, de Wikimedia Commons, con las reglas de licencia de arboles_fotos.py.

Cada archivo está elegido a mano: la imagen principal de Wikipedia a veces es un logo o un auto de carrera. El epígrafe dice
año y versión según el autor de la foto. PATENTES tapa las legibles, en píxeles de la foto ya achicada a 420 de ancho.
Uso: python pipeline/autos_fotos.py   (pide ffmpeg; las ya bajadas no se piden de nuevo: para rehacer una, borrar su .jpg)
"""
import json
import subprocess

from arboles_fotos import LIBRES, ROOT, achicar, api, autor, limpio, pedir, slug

SALIDA = ROOT / "site/data/autos_fotos.json"
CARPETA = ROOT / "site/img/autos"
# cómo empieza la marca y el modelo en el Registro: (archivo de Commons, epígrafe)
MODELOS = {
    "anasagasti": ("Anasagasti01.jpg", "Anasagasti del Museo Nacional de Aeronáutica"),
    "ford t": ("Late model Ford Model T.jpg", "Ford T de 1927"),
    "ford a": ("1928 Ford Phaeton, front right, 06-08-2024.jpg", "Ford A Phaeton de 1928"),
    "fiat cronos": ("2022 Fiat Cronos 1.3 Drive GSE (front view).jpg", "Fiat Cronos 1.3 Drive GSE de 2022"),
    "chevrolet tracker": ("2022 Chevrolet Tracker 1.2 Turbo LTZ, front (Argentina).jpg", "Chevrolet Tracker 1.2 Turbo LTZ de 2022, en Villa Lynch, Buenos Aires"),
    "volkswagen taos": ("2022 Volkswagen Taos 1.4 250 TSI Comfortline (Argentina).jpg", "Volkswagen Taos 250 TSI Comfortline de 2022, en la Argentina"),
    "jeep renegade": ("2025 Jeep Renegade Longitude in Argentina.jpg", "Jeep Renegade Longitude de 2025, en la Argentina"),
    "renault kwid": ("2018 Renault Kwid 1.0 SCe Iconic (Brazil), frontal view.jpg", "Renault Kwid 1.0 Iconic de 2018, en Villa Raffo, Buenos Aires"),
    "fiat toro": ("Fiat Toro 2018 in Punta del Este (front) 01.jpg", "Fiat Toro de 2018, en Punta del Este"),
    "renault duster": ("Renault Duster Techroad, Natal (DSC05979).jpg", "Renault Duster Techroad, en Brasil"),
    "ferrari 348": ("03 - 348er Treffen Odenwald 2016.jpg", "Ferrari 348, en Alemania"),
    "lamborghini urus": ("Lamborghini Urus S 1X7A6798.jpg", "Lamborghini Urus S, en Alemania"),
    "rolls royce phantom": ("1929 Rolls-Royce Phantom I Regent Convertible Coupe by Brewster, front right.jpg", "Rolls-Royce Phantom I de 1929"),
    "tesla cybertruck": ("2024 Tesla Cybertruck, front left, 07-27-2024.jpg", "Tesla Cybertruck de 2024"),
    "byd dolphin mini": ("2025 BYD Seagull EV in Sprout Green, front left.jpg", "BYD Seagull de 2025, que acá se vende como Dolphin Mini"),
    "toyota hilux": ("Toyota HiLux Invincible (AN220-AN230) IMG 8501.jpg", "Toyota Hilux Invincible, en Alemania"),
    "toyota corolla": ("2019-2022 Toyota Corolla G-X 1.8 3BA-ZRE212 (20220911).jpg", "Toyota Corolla G-X, de 2019 a 2022, en Japón"),
}
PATENTES = {"toyota hilux": [(359, 130, 42, 20)], "renault duster": [(30, 175, 20, 20)], "ferrari 348": [(202, 235, 30, 12)]}  # x, y, ancho, alto


def tapar(ruta, cajas) -> None:
    tmp = ruta.with_suffix(".tmp.jpg")
    filtro = ",".join(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=0x8a8a8a:t=fill" for x, y, w, h in cajas)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ruta), "-vf", filtro, "-q:v", "5", str(tmp)], check=True)
    tmp.replace(ruta)


def main() -> None:
    fotos = json.loads(SALIDA.read_text(encoding="utf-8")) if SALIDA.exists() else {}
    fotos = {k: v for k, v in fotos.items() if k in MODELOS and (ROOT / "site" / v["foto"].lstrip("/")).exists()}
    CARPETA.mkdir(parents=True, exist_ok=True)
    faltan = [k for k in MODELOS if k not in fotos]
    if faltan:
        paginas = api("https://commons.wikimedia.org", titles="|".join(f"File:{MODELOS[k][0]}" for k in faltan),
                      prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=500)["query"]["pages"].values()
        infos = {p["title"].removeprefix("File:"): p["imageinfo"][0] for p in paginas if "imageinfo" in p}
    for k in faltan:
        archivo, que = MODELOS[k]
        info = infos.get(archivo)
        meta = {c: limpio(v.get("value")) for c, v in info["extmetadata"].items()} if info else {}
        if not LIBRES.match(meta.get("LicenseShortName", "")):
            print("sin archivo o licencia libre:", k, flush=True)
            continue
        destino = CARPETA / f"{slug(k)}.jpg"
        destino.write_bytes(pedir(info["thumburl"]))
        achicar(destino)
        if k in PATENTES:
            tapar(destino, PATENTES[k])
        fotos[k] = {"foto": f"/img/autos/{destino.name}", "que": que, "tapada": k in PATENTES, "autor": autor(meta.get("Artist") or "autor sin nombre"),
                    "licencia": meta["LicenseShortName"], "licencia_url": meta.get("LicenseUrl", ""), "fuente": info["descriptionurl"]}
        SALIDA.write_text(json.dumps(fotos, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        print("ok:", k, "|", meta.get("ImageDescription", "")[:110], "|", fotos[k]["autor"], flush=True)
    print(len(fotos), "de", len(MODELOS))


if __name__ == "__main__":
    main()

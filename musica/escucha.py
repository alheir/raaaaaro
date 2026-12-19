"""Prueba A/B con FFmpeg. Las copias de escucha no se sirven desde site/."""
import json
import re
import shutil
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "site/musica"
DESTINO = RAIZ / "data/escucha"

# Ajustes sobre las grabaciones mono. No intentamos recrear un estéreo artificial.
CURVAS = {
    "tango": "equalizer=f=320:t=q:w=1.1:g=-1.5,equalizer=f=1850:t=q:w=.9:g=1.2",
    "milonga": "equalizer=f=185:t=q:w=.8:g=1,equalizer=f=2850:t=q:w=1.2:g=-1.6",
    "vals": "equalizer=f=420:t=q:w=1.3:g=-1.6,equalizer=f=3600:t=q:w=.85:g=1",
    "chamame": "equalizer=f=205:t=q:w=.8:g=1.4,equalizer=f=2350:t=q:w=1.5:g=-1.8",
    "zamba": "equalizer=f=145:t=q:w=.85:g=1.4,equalizer=f=900:t=q:w=1.4:g=-1.5",
    "cierre": "equalizer=f=300:t=q:w=1:g=-1.4,equalizer=f=1550:t=q:w=1:g=.8",
}


def procesar(*args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *args],
                          capture_output=True, encoding="utf-8", errors="replace", check=True).stderr


def medir(*entrada):
    log = procesar(*entrada, "-f", "null", "-")
    return json.loads(re.search(r'\{\s*"input_i".*?\}', log, re.S)[0])


def grabar(tema):
    original = ORIGEN / f"{tema}.mp3"
    shutil.copyfile(original, DESTINO / f"{tema}-a.mp3")
    nuevo = DESTINO / f"{tema}-b.mp3"
    entrada = ["-i", original]
    arreglo = "[0:a]"
    if tema == "cierre":
        # El chamamé entrega un La7. Cuatro compases de la zamba (Rem, Do7,
        # Fa, La7) devuelven la dominante justo antes del crescendo del tango.
        entrada.extend(["-i", ORIGEN / "zamba.mp3"])
        arreglo = (
            "[0:a]asplit=2[i][f];[i]atrim=end=77.92,asetpts=PTS-STARTPTS[antes];"
            "[1:a]atrim=start=7.98:end=16.02,asetpts=PTS-STARTPTS[puente];"
            "[f]atrim=start=77.92,asetpts=PTS-STARTPTS[despues];"
            "[antes][puente]acrossfade=d=0.02[mitad];[mitad][despues]acrossfade=d=0.02[unido];[unido]"
        )
    filtro = arreglo + CURVAS[tema] + ",loudnorm=I=-19.5:LRA=11:TP=-2"
    m = medir(*entrada, "-filter_complex", filtro + ":print_format=json")
    ajuste = (f":measured_I={m['input_i']}:measured_LRA={m['input_lra']}:measured_TP={m['input_tp']}"
              f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    procesar(*entrada, "-filter_complex", filtro + ajuste, "-ar", "44100", "-ac", "1", "-b:a", "144k", nuevo)
    control = medir("-i", nuevo, "-af", "loudnorm=print_format=json")
    print(f"{tema}: {control['input_i']} LUFS, {control['input_tp']} dBTP")
    if float(control["input_tp"]) > -1 or abs(float(control["input_i"]) + 19.5) > 1:
        raise ValueError(f"Revisar el nivel de {tema}")


if __name__ == "__main__":
    DESTINO.mkdir(exist_ok=True, parents=True)
    for nombre in CURVAS:
        grabar(nombre)
    shutil.copyfile(Path(__file__).with_name("escucha.html"), DESTINO / "index.html")

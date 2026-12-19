"""Graba el disco de raaaaaro: MIDI, FluidSynth y un gramófono parejo.

Desde la raíz, con FluidSynth y el banco en data/:
  uv run --no-project --with mido --with numpy==2.5.5 --with lameenc==1.9.0 musica/disco.py
Deja los MP3 en site/musica y una copia de las tomas anteriores en data/escucha.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FLUID = RAIZ / "data/sonido/fluid/fluidsynth-v2.6.4-win10-x64-cpp11/bin/fluidsynth.exe"
BANCO = RAIZ / "data/GeneralUser-GS.sf2"
SALIDA = RAIZ / "data/disco"
SITIO = RAIZ / "site/musica"
ESCUCHA = RAIZ / "data/escucha"
TEMAS = ("tango", "milonga", "vals", "chamame", "zamba", "chacarera", "cierre", "fuga")


def correr(*args):
    subprocess.run(args, check=True)


def midi(tema):
    destino = SALIDA / f"{tema}.mid"
    if tema == "tango":
        correr(sys.executable, RAIZ / "musica/tango.py", destino)
    else:
        correr(sys.executable, RAIZ / "musica/otros.py", tema, destino)
    return destino


def wav(tema, partitura):
    crudo = SALIDA / f"{tema}.wav"
    correr(str(FLUID), "-ni", "-F", str(crudo), "-r", "44100", "-g", "0.6", str(BANCO), str(partitura))
    # FluidSynth deja la cola de sala; el disco corta cerca del final de la partitura.
    import mido
    tope = mido.MidiFile(partitura).length + 1.8
    if duracion(crudo) > tope + 0.2:
        corto = SALIDA / f"{tema}-corto.wav"
        correr("ffmpeg", "-y", "-loglevel", "error", "-i", str(crudo), "-t", f"{tope:.3f}", str(corto))
        corto.replace(crudo)
    return crudo


def duracion(ruta):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        encoding="utf-8")
    return float(out)


def gramofono(tema, origen, destino, empalme=False):
    d = duracion(origen)
    if tema == "tango":
        d = min(d, 86.9)
        empalme = True
    if empalme:
        armar = f"[0]atrim=0:{d},asetpts=PTS-STARTPTS[a];[0]atrim=start={d},asetpts=PTS-STARTPTS[b];[a][b]amix=inputs=2:normalize=0:duration=first[s]"
        fin = "anull"
    else:
        armar = f"[0]atrim=0:{d}[s]"
        fin = f"afade=t=out:st={max(0, d - 2.5)}:d=2.5"
    filtro = (
        f"{armar};[s]aformat=channel_layouts=mono,highpass=f=140,lowpass=f=5200,"
        "equalizer=f=280:t=q:w=1:g=-1.2,equalizer=f=1800:t=q:w=1:g=1.1,"
        "acompressor=threshold=-18dB:ratio=2.4:attack=12:release=180,"
        f"alimiter=limit=0.84,{fin},loudnorm=I=-19.5:TP=-2:LRA=11"
    )
    correr("ffmpeg", "-y", "-loglevel", "error", "-i", str(origen), "-filter_complex", filtro,
           "-ac", "1", "-b:a", "96k", str(destino))
    print(f"{destino.name}: {duracion(destino):.1f} s")


def main():
    if not FLUID.exists() or not BANCO.exists():
        raise SystemExit("Faltan FluidSynth o GeneralUser GS en data/.")
    SALIDA.mkdir(parents=True, exist_ok=True)
    ESCUCHA.mkdir(parents=True, exist_ok=True)
    for tema in sys.argv[1:] or TEMAS:  # o solo los que se nombren
        actual = SITIO / f"{tema}.mp3"
        previo = ESCUCHA / f"{tema}-a.mp3"
        if actual.exists() and not previo.exists():
            shutil.copyfile(actual, previo)
        if tema == "zamba":  # síntesis propia, sin banco: zamba.py la deja cruda en site/ y acá se nivela una vez
            correr(sys.executable, RAIZ / "musica/zamba.py")
            gramofono(tema, actual, SALIDA / "zamba.mp3")
            shutil.copyfile(SALIDA / "zamba.mp3", actual)
            shutil.copyfile(actual, ESCUCHA / "zamba-b.mp3")
            continue
        partitura = midi(tema)
        crudo = wav(tema, partitura)
        destino = SALIDA / f"{tema}.mp3"
        gramofono(tema, crudo, destino, empalme=tema == "tango")
        shutil.copyfile(destino, SITIO / f"{tema}.mp3")
        shutil.copyfile(destino, ESCUCHA / f"{tema}-b.mp3")


if __name__ == "__main__":
    main()

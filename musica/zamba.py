"""Zamba de los parajes. Composición y síntesis originales, sin muestras ni banco MIDI.

Desde la raíz: uv run --no-project --with numpy==2.5.5 --with lameenc==1.9.0 musica/zamba.py
Con --midi RUTA (y --with mido) no sintetiza: escribe las mismas notas como MIDI y la hoja para el cancionero.
Re menor, 6/8 a 60 negras con puntillo. Introducción, dos coplas de doce compases
y estribillo en el relativo mayor, con vuelta a re menor y remate. En la segunda
copla el requinto le toma la voz a la quena, que contesta en los silencios.
"""

import sys
from pathlib import Path

import lameenc
import numpy as np


HZ = 44100
COMPAS = 2
CORCHEA = COMPAS / 6
AZAR = np.random.default_rng(1937)
TAU = 2 * np.pi

# Bordona y posiciones de la guitarra; números de nota MIDI.
ACORDES = {
    "Dm": (38, (50, 57, 62, 65)), "D7": (38, (50, 57, 60, 66)),
    "Gm": (43, (50, 58, 62, 67)), "A7": (45, (52, 55, 61, 64)),
    "C7": (48, (52, 58, 60, 67)), "F": (41, (53, 57, 60, 65)),
    "Bb": (46, (53, 58, 62, 65)),
}
INTRO = "Dm Gm Dm A7".split()
COPLA = "Dm C7 F A7 Dm D7 Gm C7 F Gm A7 Dm".split()
ESTRIBILLO = "Bb C7 F D7 Gm C7 F Bb Gm A7 A7 Dm".split()
ARMONIA = INTRO + COPLA + COPLA + ESTRIBILLO + ["A7", "Dm"]
DURACION = len(ARMONIA) * COMPAS + 1
mezcla = np.zeros(HZ * DURACION)
REGISTRO = [] if "--midi" in sys.argv else None  # (parte, nota, inicio, duración, volumen) en segundos
parte = "guitarra"

# (nota, corcheas); 0 deja respirar la frase. Cada renglón ocupa un compás.
A = [
    [(69, 2), (65, 1), (64, .5), (65, 1.5), (69, 1)],
    [(70, 3), (67, 2), (64, 1)],
    [(65, 1.5), (67, .5), (69, 2), (72, 2)],
    [(73, 2), (76, 1), (69, 2), (67, 1)],
    [(65, 2), (64, 1), (62, 3)],
    [(0, 3), (66, 1), (69, 1), (72, 1)],
    [(70, 2), (69, 1), (67, 2), (74, 1)],
    [(76, 1), (74, 1), (72, 2), (70, 2)],
    [(69, 4), (0, 1), (72, 1)],
    [(70, 1.5), (69, .5), (67, 1), (62, 2), (65, 1)],
    [(64, 2), (67, 1), (61, 3)],
    [(62, 4), (0, 2)],
]
B = [
    [(74, 3), (77, 2), (74, 1)],
    [(76, 2), (72, 1), (70, 2), (67, 1)],
    [(69, 1), (72, 2), (77, 3)],
    [(78, 1), (76, 1), (74, 2), (72, 2)],
    [(70, 3), (67, 2), (69, 1)],
    [(70, 2), (72, 1), (76, 2), (74, 1)],
    [(72, 4), (69, 1), (72, 1)],
    [(74, 2), (70, 1), (65, 2), (69, 1)],
    [(67, 2), (70, 1), (74, 2), (77, 1)],
    [(76, 2), (73, 1), (69, 2), (67, 1)],
    [(65, 1), (64, 2), (61, 2), (64, 1)],
    [(62, 4), (0, 2)],
]


def sumar(inicio, sonido, volumen):
    i = round(inicio * HZ)
    mezcla[i:i + len(sonido)] += sonido * volumen * AZAR.uniform(.94, 1.06)


def cuerda(inicio, nota, dur, volumen):
    """Punteo de nylon: posición del dedo, parciales algo inarmónicos y apagado."""
    if REGISTRO is not None:
        return REGISTRO.append((parte, nota, inicio, dur, volumen))
    t = np.arange(round((dur + .06) * HZ)) / HZ
    f = 440 * 2 ** ((nota - 69 + AZAR.uniform(-.025, .025)) / 12)
    fase = TAU * f * (t - .00016 * np.exp(-40 * t))
    dedo = AZAR.uniform(.14, .24)
    y = np.zeros_like(t)
    for k in range(1, 13):
        amp = np.sin(np.pi * k * dedo) / k ** .99
        y += amp * np.sin(fase * k * (1 + .00004 * k * k)) * np.exp(-(1.45 + .68 * k) * t)
    y += .065 * AZAR.normal(size=len(t)) * np.exp(-95 * t)
    y *= (1 - np.exp(-340 * t)) * np.clip((dur + .06 - t) / .06, 0, 1)
    sumar(inicio, y, volumen)


def quena(inicio, nota, dur, volumen):
    if REGISTRO is not None:
        return REGISTRO.append(("quena", nota, inicio, dur, volumen))
    t = np.arange(round((dur + .08) * HZ)) / HZ
    f = 440 * 2 ** ((nota - 69) / 12)
    vibrato = np.sin(TAU * AZAR.uniform(4.6, 5.2) * t) * np.minimum(t * 3, 1)
    fase = TAU * f * (t + .00055 * np.exp(-27 * t) + .00011 * vibrato)
    y = np.sin(fase) + .42 * np.sin(2 * fase + .5) + .22 * np.sin(3 * fase) + .1 * np.sin(4 * fase)
    aire = AZAR.normal(size=len(t))
    y += (.075 + .24 * np.exp(-32 * t)) * (aire - np.roll(aire, 6))
    y *= (1 - np.exp(-44 * t)) * (.93 + .07 * vibrato) * np.clip((dur + .08 - t) / .13, 0, 1)
    sumar(inicio, y, volumen)


def bombo(inicio, volumen, aro=False):
    if REGISTRO is not None:
        return REGISTRO.append(("bombo", 37 if aro else 36, inicio, .15, volumen))
    t = np.arange(round(.65 * HZ)) / HZ
    f = (540 if aro else 88) * AZAR.uniform(.98, 1.02)
    fase = TAU * f * (t - .004 * np.exp(-40 * t))
    y = np.sin(fase) + .57 * np.sin(1.59 * fase) + .36 * np.sin(2.17 * fase)
    y *= np.exp((-65 if aro else -10) * t)
    y += AZAR.normal(size=len(t)) * np.exp(-110 * t)
    sumar(inicio, y * (1 - np.exp(-800 * t)), volumen)


def base():
    global parte
    parte = "guitarra"
    for i, acorde in enumerate(ARMONIA):
        t, (bajo, notas) = i * COMPAS, ACORDES[acorde]
        fuerza = .84 if i < 4 else 1.09 if 28 <= i < 40 else 1
        cuerda(t, bajo, 1.3, .91 * fuerza)
        if i < 4:
            for j, n in enumerate((0, 1, 3, 2, 1), 1):
                cuerda(t + j * CORCHEA, notas[n], .88, .56)
            continue
        # Rasguido en dos contra tres: el aro en la tercera corchea, la mano
        # sube en la cuarta y el parche y la bordona caen juntos en la quinta.
        corte = i in (15, 27, 39, 41)
        rasgueos = [(0, .46, 1.7)] if corte else [(0, .31, .55), (2, .27, .12), (3, .17, .2), (4, .36, .53)]
        for g, v, d in rasgueos:
            for j, n in enumerate(notas[::-1] if g == 3 else notas):
                cuerda(t + g * CORCHEA + j * .012, n, d, v * fuerza)
        bombo(t, .22 * fuerza)
        if not corte:
            bombo(t + 2 * CORCHEA, .11, aro=True)
            bombo(t + 4 * CORCHEA, .29 * fuerza)
            cuerda(t + 4 * CORCHEA, bajo + (7 if bajo < 43 else -5), .56, .64)
        if i % 4 == 2:
            bombo(t + 5.5 * CORCHEA, .07, aro=True)


def canto(compas, frase, instrumento, volumen):
    global parte
    parte = "requinto"
    for i, notas in enumerate(frase):
        g = 0
        for nota, largo in notas:
            if nota:
                t = (compas + i) * COMPAS + g * CORCHEA + AZAR.uniform(.005, .026)
                instrumento(t, nota, largo * CORCHEA * .95, volumen * (1 if g in (0, 3) else .87))
            g += largo
        assert g == 6


def grabar():
    # Sala corta, gramófono mono y un poco de ruido de surco; disco.py después la nivela con los demás.
    t = np.arange(HZ) / HZ
    sala = AZAR.normal(size=HZ) * np.exp(-7 * t) * .003
    sala[:900] = 0
    sala[0], sala[1330], sala[2090] = 1, .13, -.09
    f = np.fft.rfftfreq(len(mezcla), 1 / HZ)
    filtro = f**2 / np.sqrt(f**4 + 115**4) / np.sqrt(1 + (f / 4800)**6)
    filtro *= 1 + .68 * f**2 / (f**2 + 1250**2)  # presencia de las cuerdas y el soplido
    y = np.fft.irfft(np.fft.rfft(mezcla) * np.fft.rfft(sala, len(mezcla)) * filtro)
    y = .78 * np.tanh(y * .156 / y.std())
    y += .002 * AZAR.normal(size=len(y))
    y[-2 * HZ:] *= np.linspace(1, 0, 2 * HZ)
    mp3 = lameenc.Encoder()
    mp3.set_channels(1)
    mp3.set_in_sample_rate(HZ)
    mp3.set_bit_rate(80)
    mp3.set_quality(2)
    salida = Path(__file__).resolve().parents[1] / "site/musica/zamba.mp3"
    salida.write_bytes(mp3.encode((32767 * y).astype("<i2").tobytes()) + mp3.flush())
    print(f"{salida}: {DURACION} s, compás {COMPAS} s, guiños {28 * COMPAS} y {41 * COMPAS} s")


def midi(ruta):
    """Las notas registradas, a 90 negras (un compás de 6/8 dura dos segundos)."""
    import mido
    from otros import escribir, hoja
    canales = {"guitarra": 5, "requinto": 6, "quena": 11, "bombo": 9}
    tick = lambda s: round(s * 1.5 * 480)
    eventos = [(0, 0, mido.MetaMessage("time_signature", numerator=6, denominator=8)),
               (0, 0, mido.MetaMessage("key_signature", key="Dm"))]
    for p, n, ini, dur, vol in REGISTRO:
        c, t = canales[p], tick(ini)
        eventos.append((t, 1, mido.Message("note_on", channel=c, note=n, velocity=max(1, min(127, round(vol * 110))))))
        eventos.append((t + max(1, tick(dur)), 0, mido.Message("note_off", channel=c, note=n)))
    def renglones(frase):  # (nota, corcheas) por compás -> (nota, inicio, duración) en semicorcheas
        salida = []
        for compas in frase:
            g, r = 0, []
            for n, largo in compas:
                if n:
                    r.append((n, round(g * 2), round(largo * 2)))
                g += largo
            salida.append(r)
        return salida
    escribir(ruta, eventos, 90, tick(DURACION), programas={5: 24, 6: 24, 11: 75},
             nombres={5: "Guitarra", 6: "Requinto", 11: "Quena", 9: "Bombo legüero"},
             hoja=hoja("Zamba de los parajes", "6/8", "Dm", 90, 12, ("Copla", renglones(A), COPLA), ("Estribillo", renglones(B), ESTRIBILLO)))


if __name__ == "__main__":
    base()
    canto(0, [[(69, 3), (74, 2), (72, 1)], [(70, 2), (67, 2), (62, 2)],
              [(65, 3), (69, 3)], [(67, 2), (64, 2), (61, 2)]], cuerda, 1.05)
    canto(4, A, quena, .38)
    segunda = A.copy()
    segunda[4] = [(65, 1), (69, 1), (65, .5), (64, .5), (62, 3)]
    segunda[8] = [(69, 2), (65, 1), (69, 1), (70, 1), (72, 1)]
    canto(16, segunda, cuerda, 1.02)
    canto(15, [[(0, 4), (65, 1), (69, 1)]], quena, .27)
    canto(19, [[(0, 3), (72, 1), (74, 1), (72, 1)]], quena, .24)
    canto(21, [[(0, 1), (74, 1), (72, 1), (0, 3)]], quena, .27)
    canto(25, [[(0, 4), (67, 1), (70, 1)]], quena, .23)
    canto(27, [[(0, 4), (69, 1), (72, 1)]], quena, .27)
    canto(28, B, quena, .34)
    canto(28, [[(n, d) if j % 2 == 0 else (0, d) for n, d in c] for j, c in enumerate(B)], cuerda, .38)
    canto(32, B[4:8], cuerda, .46)
    canto(40, [[(69, 2), (67, 1), (64, 2), (61, 1)], [(62, 6)]], quena, .31)
    cuerda(41 * COMPAS, 74, 2, .78)
    if REGISTRO is None:
        grabar()
    else:
        midi(sys.argv[sys.argv.index("--midi") + 1])

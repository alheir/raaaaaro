"""Zamba de los parajes. Composición original; suena con el mismo banco que los demás temas.

Desde la raíz: uv run --no-project --with numpy==2.5.5 --with mido musica/zamba.py --midi RUTA
Escribe el MIDI y la hoja para el cancionero; disco.py lo pasa por FluidSynth y el gramófono.
Re menor, 6/8 a 60 negras con puntillo. Introducción, dos coplas de doce compases
y estribillo en el relativo mayor, con vuelta a re menor y remate. En la segunda
copla el requinto le toma la voz a la quena, que contesta en los silencios.
"""

import sys

import numpy as np


COMPAS = 2
CORCHEA = COMPAS / 6
AZAR = np.random.default_rng(1937)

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
REGISTRO = []  # (parte, nota, inicio, duración, volumen) en segundos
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


def cuerda(inicio, nota, dur, volumen):
    REGISTRO.append((parte, nota, inicio, dur, volumen))


def quena(inicio, nota, dur, volumen):
    REGISTRO.append(("quena", nota, inicio, dur, volumen))


def bombo(inicio, volumen, aro=False):
    REGISTRO.append(("bombo", 37 if aro else 36, inicio, .15, volumen))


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
        # el volumen se pensó para la síntesis: con el banco la quena queda tapada y la bordona adelante
        vol *= 2.3 if p == "quena" else .45 if p == "guitarra" and n < 50 else 1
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
    midi(sys.argv[sys.argv.index("--midi") + 1])

"""Tango de redacción: la música de fondo de raaaaaro.

Escribe la partitura como MIDI; después se pasa a audio con FluidSynth y GeneralUser GS:
  uvx --with mido python musica/tango.py tango.mid
  fluidsynth -ni -F tango.wav -r 44100 GeneralUser-GS.sf2 tango.mid
La edición de disco (disco.py) repliega la cola de sala sobre la introducción.

Tango en re menor para orquesta típica chica (bandoneón, violín, piano, contrabajo) y máquina de
escribir. Percusión de tango (chicharra, golpe de caja) y de oficina (máquina, sellos, cajón).
Partes: intro de máquina, A con marcato en cuatro, A' con contracanto de violín (y una
pifia del bandoneón), B lírico en fa con síncopa, variación de bandoneón en semicorcheas, A final
a dúo y el chan-chán con sello.
"""

import random
import sys

import mido

from otros import PARTITURA, escribir, hoja

random.seed(1922)  # siempre la misma partitura
TPQ = 480
S = TPQ // 4  # semicorchea
COMPAS = 16 * S  # 4/4
BPM = 116

BANDO, VIOLIN, PIANO, BAJO, TIMBRE, PERC = 0, 1, 2, 3, 4, 9
PROGRAMAS = {BANDO: 23, VIOLIN: 40, PIANO: 0, BAJO: 32, TIMBRE: 112}

# acorde: (raíz del bajo, notas del piano)
AC = {
    "Dm": (38, [57, 62, 65]), "Gm6": (43, [55, 58, 64]), "A7": (45, [55, 61, 64]),
    "Bb7": (46, [56, 62, 65]), "F": (41, [57, 60, 65]), "C7": (36, [55, 58, 64]),
    "D7": (38, [54, 60, 62]), "Gm": (43, [55, 58, 62]), "E7": (40, [56, 62, 64]),
}
ARM_A = ["Dm", "Gm6", "A7", "Dm", "Bb7", "A7", "Dm", "A7"]
ARM_B = ["F", "C7", "C7", "F", "D7", "Gm", "E7", "A7"]

# melodías: por compás, (nota, inicio en semicorcheas, duración)
TEMA_A = [
    [(74, 0, 3), (77, 3, 1), (81, 4, 4), (79, 10, 2), (77, 12, 2), (76, 14, 2)],
    [(74, 0, 3), (76, 3, 1), (79, 4, 4), (82, 10, 2), (81, 12, 2), (79, 14, 2)],
    [(76, 0, 3), (79, 3, 1), (81, 4, 4), (82, 10, 1), (81, 11, 1), (79, 12, 2), (76, 14, 2)],
    [(77, 0, 6), (74, 8, 4)],
    [(74, 0, 3), (77, 3, 1), (80, 4, 4), (79, 10, 2), (77, 12, 2), (74, 14, 2)],
    [(73, 0, 3), (76, 3, 1), (79, 4, 4), (77, 10, 1), (76, 11, 1), (74, 12, 2), (73, 14, 2)],
    [(74, 0, 2), (69, 2, 2), (74, 4, 2), (77, 6, 2), (81, 8, 4), (86, 12, 4)],
    [(85, 0, 4)],
]
PIFIA = [(74, 0, 3), (76, 3, 1), (80, 4, 4), (82, 10, 2), (81, 12, 2), (79, 14, 2)]  # el sol sostenido que no va
CONTRA_A = [  # violín, notas largas debajo del bandoneón
    [(69, 0, 16)], [(70, 0, 16)], [(73, 0, 8), (76, 8, 8)], [(74, 0, 16)],
    [(74, 0, 8), (77, 8, 8)], [(76, 0, 8), (73, 8, 8)], [(77, 0, 16)], [(76, 0, 12), (73, 12, 4)],
]
TEMA_B = [
    [(84, 0, 8), (81, 8, 4), (77, 12, 4)],
    [(79, 0, 6), (82, 6, 2), (76, 8, 8)],
    [(79, 0, 4), (77, 4, 2), (76, 6, 2), (74, 8, 4), (72, 12, 4)],
    [(81, 0, 12)],
    [(78, 0, 4), (81, 4, 4), (84, 8, 6), (86, 14, 2)],
    [(82, 0, 8), (79, 8, 4), (74, 12, 4)],
    [(80, 0, 4), (83, 4, 4), (86, 8, 4), (83, 12, 2), (80, 14, 2)],
    [(81, 0, 8), (76, 8, 4), (79, 12, 4)],
]
GLISAR_B = {(0, 0), (3, 0), (4, 8), (7, 0)}  # (compás, inicio): el violín entra arrastrando

eventos = []


def nota(canal, n, t, dur, vel):
    t = max(0, t)
    eventos.append((t, 1, mido.Message("note_on", channel=canal, note=n, velocity=max(1, min(127, vel)))))
    eventos.append((t + max(1, dur), 0, mido.Message("note_off", channel=canal, note=n)))


def bend(canal, t, valor):
    eventos.append((max(0, t), 0, mido.Message("pitchwheel", channel=canal, pitch=valor)))


def glisando(canal, t, desde=-2600, pasos=8, largo=None):
    largo = largo or 2 * S
    for i in range(pasos + 1):
        bend(canal, t + largo * i // pasos, int(desde * (1 - i / pasos)))


def melodia(canal, compases, t0, vel, octava=0, legato=0.85, glisar=frozenset(), pifias=0):
    for i, compas in enumerate(compases):
        for n, ini, dur in compas:
            t = t0 + i * COMPAS + ini * S
            if (i, ini) in glisar and not PARTITURA:
                glisando(canal, t)
            acento = 12 if ini in (0, 8) else 0
            nota(canal, n + 12 * octava, t + random.randint(-6, 6), int(dur * S * (1 if PARTITURA else legato)), vel + acento + random.randint(-5, 5))


def piano(armonia, t0, estilo):
    for i, ac in enumerate(armonia):
        t = t0 + i * COMPAS
        golpes = {"marcato": (0, 4, 8, 12), "sincopa": (0, 6, 12), "suave": (0, 8),
                  "yumba": (0, 7, 8, 15) if i % 2 == 0 else (0, 6, 8)}[estilo]
        for g in golpes:
            vel = 74 if g in (0, 8) else 53
            if estilo == "yumba" and g in (0, 8):
                nota(PIANO, AC[ac][0], t + g * S, 2 * S, 83)
            for n in AC[ac][1]:
                nota(PIANO, n, t + g * S + random.randint(-4, 4), S * (3 if estilo == "suave" else 1), vel)


def contrabajo(armonia, t0, estilo):
    for i, ac in enumerate(armonia):
        t, raiz = t0 + i * COMPAS, AC[ac][0]
        quinta = raiz + 7 if raiz < 41 else raiz - 5
        if estilo == "sincopa":
            for g, n in ((0, raiz), (6, quinta), (12, raiz)):
                nota(BAJO, n, t + g * S, 3 * S, 92)
        else:
            nota(BAJO, raiz, t, 3 * S, 96)
            nota(BAJO, quinta, t + 8 * S, 3 * S, 84)
        sig = AC[armonia[(i + 1) % len(armonia)]][0]
        if i % 2 == 1:  # arrastre: tres semicorcheas cromáticas que caen en la próxima tónica
            for k, n in enumerate((sig - 3, sig - 2, sig - 1)):
                nota(BAJO, n, t + (13 + k) * S, S, 70 + 8 * k)


def maquina(t0, compases, densidad, base=36):
    for i in range(compases * 16):
        fuerte = i % 4 == 0
        if fuerte or random.random() < densidad:
            nota(PERC, 76 if random.random() < 0.6 else 77, t0 + i * S, S // 2, random.randint(base, base + 16) + (14 if fuerte else 0))


def chicharra(t0, compases):
    """El violín frotado detrás del puente en los tiempos 2 y 4: acá, un güiro corto."""
    for i in range(compases):
        for g in (4, 12):
            nota(PERC, 73, t0 + i * COMPAS + g * S, S, 54 + random.randint(-6, 6))


def caja(t0, compases):
    """Golpe de caja del contrabajo: la mano sobre la madera donde cae cada arrastre."""
    for i in range(0, compases, 2):
        nota(PERC, 41, t0 + (i + 1) * COMPAS, S, 62)
        nota(PERC, 75, t0 + (i + 1) * COMPAS, S, 40)


def oficina(t0, compases):
    """Sellos en el 1 y el 3, cajón que se cierra en el 4 de cada frase."""
    for i in range(compases):
        t = t0 + i * COMPAS
        for g in (0, 8):
            sello(t + g * S, 64 if g == 0 else 50)
        if i % 4 == 3:
            nota(PERC, 58, t + 12 * S, 2 * S, 50)  # vibraslap: el cajón del escritorio


def sello(t, vel):
    """Sello de goma contra el escritorio: madera y un poco de cuerpo, nada de batería."""
    nota(PERC, 37, t, S, vel)  # golpe de aro
    nota(PERC, 77, t, S, int(vel * 0.8))  # wood block grave
    nota(PERC, 41, t, S, int(vel * 0.45))  # tom bajo apagado, el cuerpo del golpe


def ding(t):
    nota(PERC, 73, t - 2 * S, S, 58)  # el carro vuelve
    nota(TIMBRE, 100, t - S, 4 * S, 64)


def variacion(armonia, t0):
    """Variación escrita a dos manos: el piano completa las frases del fueye."""
    frases = [
        [74, 77, 81, 80, 81, 77, 74, 69, 65, 69, 74, 77],
        [79, 82, 81, 79, 76, 74, 70, 67],
        [73, 76, 79, 82, 81, 79, 76, 73, 69, 73, 76, 79],
        [77, 76, 74, 69, 65, 64, 62, 61],
        [62, 65, 68, 70, 74, 77, 80, 82, 80, 77, 74, 70],
        [69, 73, 76, 79, 82, 81, 79, 76],
        [77, 74, 69, 65, 62, 65, 69, 74, 77, 81, 86, 81],
        [85, 81, 79, 76, 73, 69, 67, 64],
    ]
    for i, frase in enumerate(frases):
        t = t0 + i * COMPAS
        for k, n in enumerate(frase):
            nota(BANDO, n, t + k * S, int(S * (.94 if k % 4 < 3 else .68)),
                 65 + (14 if k % 4 == 0 else 0) + i)
        if i % 2:
            for j, n in enumerate(AC[armonia[i]][1]):
                nota(PIANO, n + 12, t + (10 + 2 * j) * S, 2 * S, 60 + 7 * j)


t = 0
eventos += [(0, 0, mido.MetaMessage("time_signature", numerator=4, denominator=4)), (0, 0, mido.MetaMessage("key_signature", key="Dm"))]
# intro: máquina de escribir sola y el contrabajo que se acerca
maquina(t, 2, 0.45)
contrabajo(["Dm", "A7"], t, "marcato")
ding(t + 2 * COMPAS)
t += 2 * COMPAS
# A: bandoneón con marcato en cuatro
melodia(BANDO, TEMA_A, t, 82, legato=0.7)
piano(ARM_A, t, "marcato"); contrabajo(ARM_A, t, "marcato"); maquina(t, 8, 0.1, base=32); caja(t, 8)
t += 8 * COMPAS
# A': contracanto de violín, y el bandoneón pifia
melodia(BANDO, [TEMA_A[0], TEMA_A[1], TEMA_A[2], TEMA_A[3], PIFIA] + TEMA_A[5:], t, 80, legato=0.7)
melodia(VIOLIN, CONTRA_A, t + 22, 60, legato=0.96)
piano(ARM_A, t, "yumba"); contrabajo(ARM_A, t, "marcato"); chicharra(t, 4)
ding(t + 8 * COMPAS)
t += 8 * COMPAS
# B: el violín canta en fa, con síncopa abajo
melodia(VIOLIN, TEMA_B, t, 80, legato=0.98, glisar=GLISAR_B)
melodia(BANDO, [[], [(64, 9, 3), (67, 12, 4)], [], [(69, 8, 3), (72, 11, 2), (77, 13, 3)],
                [(72, 0, 7)], [(70, 0, 7), (67, 8, 6)], [(68, 0, 10)], [(69, 0, 8), (73, 10, 4)]],
        t, 56, legato=.94)
piano(ARM_B, t, "sincopa"); contrabajo(ARM_B, t, "sincopa")
t += 8 * COMPAS
# variación: el bandoneón se luce, el violín sostiene
variacion(ARM_A, t)
melodia(VIOLIN, CONTRA_A[4:], t + 4 * COMPAS, 55, legato=0.96)
piano(ARM_A, t, "suave"); contrabajo(ARM_A, t, "sincopa"); maquina(t + 6 * COMPAS, 2, 0.2, base=30)
t += 8 * COMPAS
# A final: bandoneón y violín al unísono, una octava de distancia
melodia(BANDO, TEMA_A[:7], t, 88, legato=0.7)
melodia(VIOLIN, TEMA_A[:7], t, 74, octava=-1, legato=0.8)
piano(ARM_A[:7], t, "marcato"); contrabajo(ARM_A[:7], t, "marcato"); oficina(t, 4); chicharra(t + 4 * COMPAS, 3)
t += 7 * COMPAS
# chan-chán: dominante con todo, silencio, tónica cortita y el sello
for canal, notas in ((PIANO, AC["A7"][1]), (BANDO, [n + 12 for n in AC["A7"][1]]), (VIOLIN, [73])):
    for n in notas:
        nota(canal, n, t, 2 * S, 108)
nota(BAJO, 33, t, 2 * S, 110)
for canal, notas in ((PIANO, AC["Dm"][1]), (BANDO, [n + 12 for n in AC["Dm"][1]]), (VIOLIN, [74])):
    for n in notas:
        nota(canal, n, t + 6 * S, S, 100)
nota(BAJO, 38, t + 6 * S, S, 110)
sello(t + 6 * S, 100)
ding(t + COMPAS)
t += COMPAS

escribir(sys.argv[1] if len(sys.argv) > 1 else "tango.mid", eventos, BPM, t, PROGRAMAS,
         controles=((VIOLIN, 91, 70), (PIANO, 7, 88)),  # más sala para el violín
         hoja=hoja("Tango de redacción", "4/4", "Dm", BPM, 16, ("A", TEMA_A, ARM_A), ("B", TEMA_B, ARM_B)))
print(f"{t // COMPAS} compases")

"""Más música de fondo para raaaaaro: una milonga y un vals, con la misma orquesta que el tango.

  uvx --with mido python musica/otros.py milonga milonga.mid
  uvx --with mido python musica/otros.py vals vals.mid
  uvx --with mido python musica/otros.py chamame chamame.mid
  uvx --with mido python musica/otros.py cierre cierre.mid
Nivel parejo con el tango (-19 dB medio): GANANCIA=19.5 para el chamamé, 17.5 para el cierre, 20 el resto.
Después, igual que el tango: FluidSynth con GeneralUser GS y el gramófono de musica/render.sh.

Milonga del padrón: milonga ciudadana en la menor, 3-3-2 en el bajo y la guitarra, bandoneón al frente,
a 138, más rápida que el tango; guitarra rasgueada que alterna 3-3-2 y habanera, corte al final de cada frase con el bajo que arrastra a la siguiente,
puente en do mayor con la guitarra cantando y un sello de votación cada dos compases.
Vals de la imprenta: vals criollo en sol mayor, bajo en el uno y guitarra en el dos y el tres, bandoneón y
violín alternándose, bordoneo de guitarra al cierre de cada frase, rotativa de imprenta en la segunda vuelta,
parte B en mi menor y la campanita de la máquina de escribir cada ocho compases.
Chamamé de la crecida: en la mayor a 116, acordeón en terceras con mordentes, rasguido de 6/8 con el chas antes
del bajo y hemiola de 3/4 al cierre de cada frase larga,
guitarra rasgueando en el medio y parte B en re; sin percusión, salvo la campanita del final.
Cierre de edición: la redacción a la hora de cerrar. La máquina se acelera sobre un redoble de timbal y pasan
el tango, la milonga, el vals y el chamamé encadenados como en un popurrí de orquesta típica: cada uno termina en
la dominante del que sigue (mi 7, re 7, mi 7, la 7) mientras el tempo acelera o frena hacia el nuevo. El tango
vuelve lento y grandioso con cuerdas, coro y timbales hasta el chan-chán final.
"""

import random
import sys

import mido

random.seed(1946)
TPQ = 480
S = TPQ // 4
BANDO, VIOLIN, PIANO, BAJO, TIMBRE, GUITARRA, ACORDEON, CUERDAS, CORO, PERC, TIMBAL = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
PROGRAMAS = {BANDO: 23, VIOLIN: 40, PIANO: 0, BAJO: 32, TIMBRE: 112, GUITARRA: 24, ACORDEON: 21, CUERDAS: 48, CORO: 52, TIMBAL: 47}

eventos = []


def nota(canal, n, t, dur, vel):
    t = max(0, t)
    eventos.append((t, 1, mido.Message("note_on", channel=canal, note=n, velocity=max(1, min(127, vel)))))
    eventos.append((t + max(1, dur), 0, mido.Message("note_off", channel=canal, note=n)))


def melodia(canal, compases, t0, compas, vel, octava=0, legato=0.85):
    for i, c in enumerate(compases):
        for n, ini, dur in c:
            acento = 10 if ini == 0 else 0
            nota(canal, n + 12 * octava, t0 + i * compas + ini * S + random.randint(-5, 5),
                 int(dur * S * legato), vel + acento + random.randint(-5, 5))


def sello(t, vel):
    nota(PERC, 37, t, S, vel); nota(PERC, 77, t, S, int(vel * 0.8)); nota(PERC, 41, t, S, int(vel * 0.45))


def ding(t):
    nota(PERC, 73, t - 2 * S, S, 58); nota(TIMBRE, 100, t - S, 4 * S, 64)


def tempo(t, bpm):
    eventos.append((t, 0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))))


def guardar(ruta, bpm, fin):
    mid = mido.MidiFile(ticks_per_beat=TPQ)
    pista = mido.MidiTrack(); mid.tracks.append(pista)
    pista.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    for canal, prog in PROGRAMAS.items():
        pista.append(mido.Message("program_change", channel=canal, program=prog))
    pista.append(mido.Message("control_change", channel=VIOLIN, control=91, value=70))
    pista.append(mido.Message("control_change", channel=GUITARRA, control=91, value=40))
    anterior = 0
    for tick, _, msg in sorted(eventos, key=lambda e: (e[0], e[1])):
        pista.append(msg.copy(time=tick - anterior)); anterior = tick
    pista.append(mido.MetaMessage("end_of_track", time=max(0, fin - anterior)))
    mid.save(ruta)
    print(f"{ruta}: {mid.length:.1f} s")


# ---------------------------------------------------------------- milonga
def milonga(ruta=None, t0=None, pivote=None):
    C = 16 * S  # dos compases de 2/4
    AC = {"Am": (45, [57, 60, 64]), "E7": (40, [56, 62, 64]), "D7": (38, [54, 60, 62]), "Dm": (38, [57, 62, 65]), "G7": (43, [55, 59, 65]),
          "C": (36, [55, 60, 64]), "A7": (45, [55, 61, 64])}
    ARM_A = ["Am", "E7", "Am", "Dm", "G7", "C", "E7", "Am"]
    ARM_B = ["C", "G7", "G7", "C", "A7", "Dm", "E7", "Am"]
    A = [[(76, 0, 3), (74, 3, 3), (72, 6, 2), (71, 8, 3), (72, 11, 3), (74, 14, 2)],
         [(71, 0, 3), (74, 3, 3), (76, 6, 2), (80, 8, 6)],
         [(81, 0, 3), (79, 3, 3), (77, 6, 2), (76, 8, 3), (74, 11, 3), (72, 14, 2)],
         [(74, 0, 3), (77, 3, 3), (81, 6, 2), (77, 8, 8)],
         [(79, 0, 3), (77, 3, 3), (74, 6, 2), (71, 8, 3), (74, 11, 3), (77, 14, 2)],
         [(76, 0, 3), (72, 3, 3), (67, 6, 2), (72, 8, 8)],
         [(71, 0, 2), (74, 2, 2), (76, 4, 2), (80, 6, 2), (83, 8, 3), (80, 11, 3), (76, 14, 2)],
         [(81, 0, 6), (69, 8, 4)]]
    B = [[(79, 0, 6), (76, 6, 2), (72, 8, 8)],
         [(77, 0, 3), (76, 3, 3), (74, 6, 2), (71, 8, 8)],
         [(74, 0, 3), (77, 3, 3), (79, 6, 2), (83, 8, 6)],
         [(84, 0, 12)],
         [(81, 0, 3), (79, 3, 3), (76, 6, 2), (73, 8, 8)],
         [(74, 0, 3), (77, 3, 3), (81, 6, 2), (86, 8, 6)],
         [(83, 0, 3), (80, 3, 3), (76, 6, 2), (74, 8, 3), (71, 11, 3), (68, 14, 2)],
         [(69, 0, 8)]]
    TRESTRESDOS = (0, 3, 6, 8, 11, 14)

    def base(arm, t0, guitarra=True, piano=False, sellos=False, cortar=True):
        """El bajo lleva el 3-3-2; la guitarra rasguea (las cuerdas no suenan juntas), abajo en el tiempo y
        arriba en el contratiempo, y alterna el 3-3-2 con la habanera. Al final de cada frase, corte: el uno y silencio."""
        for i, ac in enumerate(arm):
            t, (raiz, notas) = t0 + i * C, AC[ac]
            corte = cortar and i == len(arm) - 1 and len(arm) > 2  # la intro no corta
            for k, g in enumerate(TRESTRESDOS[:1] if corte else TRESTRESDOS):
                nota(BAJO, raiz if k % 3 != 1 else raiz + 7, t + g * S + random.randint(-4, 4), int(1.4 * S),
                     (84 if k % 3 == 0 else 62) + random.randint(-6, 6))
            if corte:  # después del corte, el bajo sube cromático a la tónica de la frase que viene
                sig = AC[arm[0]][0]
                for k, n in enumerate((sig - 3, sig - 2, sig - 1)):
                    nota(BAJO, n, t + (13 + k) * S, S, 68 + 8 * k)
            if guitarra and not corte:
                for mitad, golpes in ((0, (0, 3, 6)), (8, (0, 3, 4, 6) if i % 2 else (0, 3, 6))):
                    for g in golpes:
                        cuerdas = notas if g in (0, 4) else notas[::-1][:2]
                        for j, n in enumerate(cuerdas):
                            nota(GUITARRA, n - 12, t + (mitad + g) * S + j * 14 + random.randint(-6, 6), S,
                                 (60 if g == 0 else 44) + random.randint(-6, 6))
            if piano and not corte:
                for n in notas:
                    nota(PIANO, n, t + random.randint(-4, 4), S, 56)
            if sellos:  # un sello por compás doble, en el uno
                sello(t, 44)

    if t0 is not None:  # solo la parte A, para el cierre; el último compás pasa a la dominante del tema que sigue
        melodia(BANDO, A, t0, C, 86, legato=0.88); base(ARM_A[:-1] + [pivote], t0, piano=True, sellos=True, cortar=False)
        return t0 + 8 * C
    t = 0
    base(["Am", "E7"], t); t += 2 * C  # intro: bajo y guitarra solos
    melodia(BANDO, A, t, C, 84, legato=0.88); base(ARM_A, t); t += 8 * C
    melodia(BANDO, A, t, C, 82, legato=0.88); melodia(VIOLIN, [[(n - 12, i, d)] for c in A for (n, i, d) in c[:1]], t, C, 56, legato=0.98)
    base(ARM_A, t, piano=True, sellos=True); t += 8 * C
    melodia(GUITARRA, B, t, C, 92, octava=-1, legato=0.9)
    for i, ac in enumerate(ARM_B):
        for n in AC[ac][1]:
            nota(BANDO, n, t + i * C, 15 * S, 40)
    base(ARM_B, t, guitarra=False, piano=True); ding(t + 8 * C); t += 8 * C
    melodia(BANDO, B, t, C, 84, legato=0.88); base(ARM_B, t, piano=True, sellos=True); t += 8 * C
    melodia(BANDO, A, t, C, 90, legato=0.88); melodia(VIOLIN, A, t, C, 70, octava=-1, legato=0.8)
    base(ARM_A[:7], t, piano=True, sellos=True); t += 7 * C
    # chan-chán
    for canal, ns in ((PIANO, AC["E7"][1]), (BANDO, [n + 12 for n in AC["E7"][1]]), (GUITARRA, AC["E7"][1])):
        for n in ns:
            nota(canal, n, t, 2 * S, 108)
    nota(BAJO, 40, t, 2 * S, 110)
    for canal, ns in ((PIANO, AC["Am"][1]), (BANDO, [n + 12 for n in AC["Am"][1]]), (GUITARRA, AC["Am"][1])):
        for n in ns:
            nota(canal, n, t + 6 * S, S, 100)
    nota(BAJO, 45, t + 6 * S, S, 110); sello(t + 6 * S, 100)
    t += C
    guardar(ruta, 138, t)


# ---------------------------------------------------------------- vals
def vals(ruta=None, t0=None, pivote=None):
    C = 12 * S  # 3/4
    AC = {"G": (43, [59, 62, 67]), "D7": (38, [57, 60, 66]), "E7": (40, [56, 62, 64]), "G7": (43, [59, 62, 65]), "C": (36, [60, 64, 67]),
          "Em": (40, [59, 64, 67]), "B7": (35, [59, 63, 66]), "Am": (45, [57, 60, 64])}
    ARM_A = ["G", "G", "D7", "D7", "D7", "D7", "G", "G", "G7", "G7", "C", "C", "D7", "D7", "G", "G"]
    ARM_B = ["Em", "Em", "B7", "B7", "B7", "B7", "Em", "Em", "Am", "Am", "Em", "Em", "B7", "B7", "Em", "D7"]
    A = [[(71, 0, 4), (74, 4, 4), (79, 8, 4)], [(78, 0, 8), (79, 8, 4)], [(81, 0, 4), (78, 4, 4), (74, 8, 4)],
         [(72, 0, 12)], [(72, 0, 4), (74, 4, 4), (78, 8, 4)], [(81, 0, 8), (79, 8, 4)],
         [(78, 0, 4), (79, 4, 4), (83, 8, 4)], [(79, 0, 12)], [(77, 0, 4), (79, 4, 4), (83, 8, 4)],
         [(86, 0, 8), (84, 8, 4)], [(84, 0, 4), (83, 4, 4), (79, 8, 4)], [(76, 0, 12)],
         [(78, 0, 4), (81, 4, 4), (84, 8, 4)], [(83, 0, 4), (81, 4, 4), (78, 8, 4)], [(79, 0, 12)], [(74, 8, 4)]]
    B = [[(79, 0, 8), (76, 8, 4)], [(71, 0, 12)], [(75, 0, 4), (78, 4, 4), (81, 8, 4)], [(83, 0, 12)],
         [(81, 0, 4), (78, 4, 4), (75, 8, 4)], [(71, 0, 8), (75, 8, 4)], [(76, 0, 12)],
         [(79, 0, 4), (83, 4, 4), (88, 8, 4)], [(84, 0, 8), (81, 8, 4)], [(76, 0, 12)],
         [(79, 0, 4), (76, 4, 4), (71, 8, 4)], [(67, 0, 12)], [(71, 0, 4), (75, 4, 4), (78, 8, 4)],
         [(81, 0, 4), (78, 4, 4), (75, 8, 4)], [(76, 0, 12)], [(74, 0, 4), (78, 4, 4), (81, 8, 4)]]

    SOL = sorted(n + 12 * o for n in (43, 45, 47, 48, 50, 52, 54) for o in (-1, 0, 1))  # sol mayor

    def base(arm, t0, piano=False, rotativa=False, enlaza=False):
        for i, ac in enumerate(arm):
            t, (raiz, notas) = t0 + i * C, AC[ac]
            nota(BAJO, raiz if i % 2 == 0 else raiz + 7 if raiz < 40 else raiz - 5, t, 3 * S, 94)
            if i % 4 == 3 and i + 1 < len(arm):  # bordoneo: la guitarra camina por la escala hasta la próxima tónica
                sig = AC[arm[i + 1]][0]
                sig += 12 * ((52 - sig) // 12)
                for k, n in enumerate([n for n in SOL if n < sig][-4:]):
                    nota(GUITARRA, n, t + (4 + 2 * k) * S, 2 * S, 66 + 5 * k)
            else:
                for g in (4, 8):
                    for n in notas:
                        nota(GUITARRA, n - 12, t + g * S + random.randint(0, 10), 2 * S, 62)
            if piano:
                for g in (4, 8):
                    for n in notas:
                        nota(PIANO, n, t + g * S, S, 52)
            if rotativa:  # la imprenta: un golpe sordo en el uno y el papel que pasa en el dos y el tres
                nota(PERC, 77, t, S, 40)
                for g in (4, 8):
                    nota(PERC, 70, t + g * S, S, 30)
            if i % 8 == 7 and not (enlaza and i == len(arm) - 1):  # en el popurrí, sin campanita en la unión
                ding(t + C)

    if t0 is not None:
        melodia(VIOLIN, A, t0, C, 82, legato=0.97); melodia(BANDO, A, t0, C, 66, octava=-1, legato=0.8)
        base(ARM_A[:-1] + [pivote], t0, piano=True, rotativa=True, enlaza=True)
        return t0 + 16 * C
    t = 0
    base(["G", "G", "D7", "D7"], t); t += 4 * C
    melodia(BANDO, A, t, C, 82, legato=0.8); base(ARM_A, t); t += 16 * C
    melodia(VIOLIN, A, t, C, 78, legato=0.97); base(ARM_A, t, piano=True, rotativa=True); t += 16 * C
    melodia(VIOLIN, B, t, C, 80, legato=0.97)
    for i, ac in enumerate(ARM_B):
        for n in AC[ac][1]:
            nota(BANDO, n, t + i * C, 11 * S, 38)
    base(ARM_B, t, piano=True); t += 16 * C
    melodia(BANDO, A[:15], t, C, 86, legato=0.8); melodia(VIOLIN, A[:15], t, C, 70, octava=1, legato=0.95)
    base(ARM_A[:15], t, piano=True); t += 15 * C
    for canal, ns in ((PIANO, AC["G"][1]), (BANDO, [n + 12 for n in AC["G"][1]]), (GUITARRA, AC["G"][1]), (VIOLIN, [79])):
        for n in ns:
            nota(canal, n, t, 8 * S, 96)
    nota(BAJO, 31, t, 8 * S, 104); ding(t + 6 * S)
    t += 2 * C
    guardar(ruta, 176, t)


# ---------------------------------------------------------------- chamamé
def chamame(ruta=None, t0=None, pivote=None):
    C = 12 * S  # un compás de 6/8: seis corcheas de dos semicorcheas
    AC = {"A": (45, [57, 61, 64]), "E7": (40, [56, 62, 64]), "A7": (45, [55, 61, 64]), "D": (38, [57, 62, 66]),
          "F#m": (42, [57, 61, 66]), "Bm": (47, [59, 62, 66])}
    ARM_A = ["A", "A", "E7", "E7", "E7", "E7", "A", "A", "A7", "A7", "D", "D", "E7", "E7", "A", "A"]
    ARM_B = ["D", "D", "A", "A", "E7", "E7", "A", "A", "D", "D", "A", "F#m", "Bm", "E7", "A", "E7"]
    A = [[(76, 0, 4), (73, 4, 2), (76, 6, 4), (81, 10, 2)], [(80, 0, 4), (78, 4, 2), (76, 6, 6)],
         [(74, 0, 4), (76, 4, 2), (78, 6, 4), (80, 10, 2)], [(83, 0, 6), (80, 6, 6)],
         [(78, 0, 4), (80, 4, 2), (81, 6, 4), (78, 10, 2)], [(76, 0, 4), (74, 4, 2), (71, 6, 6)],
         [(73, 0, 4), (76, 4, 2), (81, 6, 4), (80, 10, 2)], [(81, 0, 12)],
         [(79, 0, 4), (81, 4, 2), (83, 6, 4), (85, 10, 2)], [(86, 0, 6), (85, 6, 6)],
         [(86, 0, 4), (85, 4, 2), (83, 6, 4), (81, 10, 2)], [(78, 0, 12)],
         [(80, 0, 4), (83, 4, 2), (86, 6, 4), (83, 10, 2)], [(80, 0, 4), (78, 4, 2), (76, 6, 6)],
         [(73, 0, 4), (76, 4, 2), (81, 6, 6)], [(81, 0, 6)]]
    B = [[(78, 0, 6), (81, 6, 6)], [(86, 0, 4), (85, 4, 2), (83, 6, 6)], [(81, 0, 6), (76, 6, 6)], [(73, 0, 12)],
         [(74, 0, 4), (76, 4, 2), (78, 6, 4), (80, 10, 2)], [(83, 0, 12)],
         [(81, 0, 4), (80, 4, 2), (78, 6, 4), (76, 10, 2)], [(76, 0, 12)],
         [(78, 0, 4), (81, 4, 2), (86, 6, 6)], [(85, 0, 4), (83, 4, 2), (81, 6, 6)],
         [(81, 0, 4), (76, 4, 2), (73, 6, 6)], [(78, 0, 12)], [(74, 0, 4), (78, 4, 2), (83, 6, 6)],
         [(80, 0, 4), (83, 4, 2), (86, 6, 6)], [(85, 0, 12)], [(83, 0, 4), (80, 4, 2), (76, 6, 6)]]
    ESCALA = sorted(n + 12 * o for n in (57, 59, 61, 62, 64, 66, 68) for o in range(-1, 3))  # la mayor

    def terceras(compases):
        """La voz de abajo del acordeón: una tercera diatónica por debajo de cada nota."""
        return [[(n - 3 if n - 3 in ESCALA else n - 4, i, d) for n, i, d in c] for c in compases]

    def base(arm, t0, guitarra=True):
        for i, ac in enumerate(arm):
            t, (raiz, notas) = t0 + i * C, AC[ac]
            # 6/8 con el rasguido chamamecero: bajo en el uno y el cuatro, roce suave después del bajo y
            # un "chas" apagado y fuerte justo antes del bajo siguiente (el galope). Al cierre de cada
            # frase larga todo cae en 3/4: la hemiola de cadencia
            cierre = i % 8 == 7
            nota(BAJO, raiz, t, 4 * S, 96)
            nota(BAJO, raiz + 7 if raiz < 43 else raiz - 5, t + (8 if cierre else 6) * S, 4 * S, 84)
            if guitarra:
                golpes = ((4, 70), (8, 70)) if cierre else ((2, 40), (4, 76), (8, 40), (10, 76))
                for g, v in golpes:
                    largo = S // 2 if v > 70 and not cierre else int(1.6 * S)  # el chas se apaga con la mano
                    for k, n in enumerate(notas):
                        nota(GUITARRA, n - 12, t + g * S + k * 6, largo, v)

    def mordentes(compases, t0, vel):
        """El acordeón chamamecero adorna las notas largas con la vecina de arriba, al pasar."""
        for i, c in enumerate(compases):
            for n, ini, d in c:
                if d >= 6:
                    arriba = next(m for m in ESCALA if m > n)
                    nota(ACORDEON, arriba, t0 + i * C + ini * S - 50, 40, vel)

    if t0 is not None:
        melodia(ACORDEON, A, t0, C, 86, legato=0.9); melodia(ACORDEON, terceras(A), t0, C, 72, legato=0.9); mordentes(A, t0, 66)
        base(ARM_A[:-1] + [pivote], t0)
        return t0 + 16 * C
    t = 0
    base(["A", "A", "E7", "A"], t); t += 4 * C
    melodia(ACORDEON, A, t, C, 84, legato=0.9); melodia(ACORDEON, terceras(A), t, C, 70, legato=0.9); mordentes(A, t, 64)
    base(ARM_A, t); t += 16 * C
    melodia(ACORDEON, B, t, C, 82, legato=0.92); melodia(GUITARRA, B, t, C, 58, octava=-1, legato=0.7)
    base(ARM_B, t, guitarra=False); t += 16 * C
    melodia(ACORDEON, A[:15], t, C, 90, legato=0.9); melodia(ACORDEON, terceras(A[:15]), t, C, 76, legato=0.9); mordentes(A[:15], t, 70)
    melodia(VIOLIN, A[:15], t, C, 54, octava=-1, legato=0.97)
    base(ARM_A[:15], t); t += 15 * C
    for canal, ns in ((ACORDEON, [n + 12 for n in AC["A"][1]]), (GUITARRA, AC["A"][1])):
        for n in ns:
            nota(canal, n, t, 8 * S, 100)
    nota(BAJO, 33, t, 8 * S, 106); ding(t + 6 * S)
    t += 2 * C
    guardar(ruta, 116, t)


# ---------------------------------------------------------------- cierre de edición
def cierre(ruta):
    C = 16 * S  # 4/4
    # el tema A y la armonía del tango, copiados de musica/tango.py (que se ejecuta entero al importarlo)
    AC = {"Dm": (38, [57, 62, 65]), "Gm6": (43, [55, 58, 64]), "A7": (45, [55, 61, 64]), "Bb7": (46, [56, 62, 65]),
          "E7": (40, [56, 62, 64])}
    ARM = ["Dm", "Gm6", "A7", "Dm", "Bb7", "A7", "Dm", "A7"]
    TEMA = [[(74, 0, 3), (77, 3, 1), (81, 4, 4), (79, 10, 2), (77, 12, 2), (76, 14, 2)],
            [(74, 0, 3), (76, 3, 1), (79, 4, 4), (82, 10, 2), (81, 12, 2), (79, 14, 2)],
            [(76, 0, 3), (79, 3, 1), (81, 4, 4), (82, 10, 1), (81, 11, 1), (79, 12, 2), (76, 14, 2)],
            [(77, 0, 6), (74, 8, 4)],
            [(74, 0, 3), (77, 3, 1), (80, 4, 4), (79, 10, 2), (77, 12, 2), (74, 14, 2)],
            [(73, 0, 3), (76, 3, 1), (79, 4, 4), (77, 10, 1), (76, 11, 1), (74, 12, 2), (73, 14, 2)],
            [(74, 0, 2), (69, 2, 2), (74, 4, 2), (77, 6, 2), (81, 8, 4), (86, 12, 4)],
            [(85, 0, 16)]]
    TEMA_PASE = TEMA[:7] + [[(83, 0, 8), (80, 8, 8)]]  # la primera vuelta termina en mi 7, hacia la milonga
    tempos = []  # (tick, bpm), para ubicar en segundos los guiños de la "a"

    def a_tempo(t, bpm):
        tempo(t, bpm); tempos.append((t, bpm))

    def segundos(t):
        tramos = zip(tempos, tempos[1:] + [(float("inf"), 0)])
        return sum(mido.tick2second(min(t, t2) - t1, TPQ, mido.bpm2tempo(b)) for (t1, b), (t2, _) in tramos if t > t1)

    def maquina(t0, compases, desde, hasta):
        for i in range(compases * 16):
            if i % 4 == 0 or random.random() < desde + (hasta - desde) * i / (compases * 16):
                nota(PERC, 76 if random.random() < 0.6 else 77, t0 + i * S, S // 2, random.randint(40, 58) + (14 if i % 4 == 0 else 0))

    def redoble(t0, largo, nota_timbal, desde, hasta):
        pasos = largo // (S // 2)
        for k in range(pasos):
            nota(TIMBAL, nota_timbal, t0 + k * S // 2, S // 2, int(desde + (hasta - desde) * k / pasos))

    def marcato(t0, arm, vel):
        for i, ac in enumerate(arm):
            t, (raiz, notas) = t0 + i * C, AC[ac]
            nota(BAJO, raiz, t, 3 * S, vel + 10); nota(BAJO, raiz + 7 if raiz < 41 else raiz - 5, t + 8 * S, 3 * S, vel)
            for g in (0, 4, 8, 12):
                for n in notas:
                    nota(PIANO, n, t + g * S + random.randint(-4, 4), S, vel - (0 if g in (0, 8) else 16))

    def rampa(t0, largo, desde, hasta, pasos=8):  # accelerando o ritardando a lo largo del compás de pase
        for k in range(pasos):
            a_tempo(t0 + largo * k // pasos, round(desde + (hasta - desde) * (k + 1) / pasos))

    t = 0
    a_tempo(t, 116)
    # 1. la redacción a la hora del cierre: la máquina se acelera y el timbal crece
    maquina(t, 3, 0.15, 0.95)
    redoble(t + 2 * C, C, 38, 30, 96)
    t += 3 * C
    nota(TIMBAL, 38, t, 4 * S, 110); ding(t); sello(t, 70)
    # 2. tango, que en el último compás pasa a mi 7 y acelera hacia la milonga
    melodia(BANDO, TEMA_PASE, t, C, 86, legato=0.7); marcato(t, ARM[:-1] + ["E7"], 76); maquina(t, 7, 0.08, 0.08)
    rampa(t + 7 * C, C, 116, 138)
    t += 8 * C
    # 3. milonga en la menor -> re 7; 4. vals en sol -> mi 7; 5. chamamé en la -> la 7, cada pase con su rampa
    pulsos = [(0, 2 * 60 / 116)]  # (segundo, período): el latido de la "a", un pulso por tiempo fuerte
    pulsos.append((segundos(t), 2 * 60 / 138))
    t_ini = t; t = milonga(t0=t, pivote="D7"); rampa(t - (t - t_ini) // 8, (t - t_ini) // 8, 138, 176)
    pulsos.append((segundos(t), 3 * 60 / 176))
    t_ini = t; t = vals(t0=t, pivote="E7"); rampa(t - (t - t_ini) // 16, (t - t_ini) // 16, 176, 116)
    pulsos.append((segundos(t), 1.5 * 60 / 116))
    t_ini = t; t = chamame(t0=t, pivote="A7"); rampa(t - (t - t_ini) // 16, (t - t_ini) // 16, 116, 92)
    pulsos.append((segundos(t), 2 * 60 / 92))
    # 6. crecida: dominante de re con trémolo de cuerdas y redoble que sube
    for n in (45, 57, 61, 64, 67):
        for k in range(32):
            nota(CUERDAS, n, t + k * S, S, 40 + k * 2)
    redoble(t, 2 * C, 45, 36, 118)
    for n in (33, 45):
        nota(BAJO, n, t, 2 * C, 90)
    t += 2 * C
    guino = [segundos(t)]
    # 7. el tango grandioso: todos, el tema en tres octavas, coro y timbales
    melodia(BANDO, TEMA, t, C, 100, legato=0.8)
    melodia(VIOLIN, TEMA, t, C, 92, legato=0.95)
    melodia(CUERDAS, TEMA, t, C, 84, octava=-1, legato=0.98)
    marcato(t, ARM, 92)
    for i, ac in enumerate(ARM):
        tt, (raiz, notas) = t + i * C, AC[ac]
        for n in notas:
            nota(CORO, n, tt, 15 * S, 64)
            nota(CUERDAS, n - 12, tt, 15 * S, 58)
        nota(BAJO, raiz - 12, tt, 6 * S, 100)
        for g in (0, 8):
            nota(TIMBAL, 38 if ac in ("Dm", "Bb7") else 45, tt + g * S, 2 * S, 104 if g == 0 else 86)
        if i % 2 == 1:
            sello(tt + 12 * S, 60)
    a_tempo(t + 6 * C, 84); a_tempo(t + 7 * C, 72)  # se ensancha antes del final
    pulsos += [(segundos(t + 6 * C), 2 * 60 / 84), (segundos(t + 7 * C), 2 * 60 / 72), (segundos(t + 8 * C), 0)]
    t += 8 * C
    # 8. chan-chán: dominante con todo, silencio, tónica cortita, timbal, sello y campanita
    for canal, notas in ((PIANO, AC["A7"][1]), (BANDO, [n + 12 for n in AC["A7"][1]]), (CUERDAS, AC["A7"][1] + [69, 73]),
                         (CORO, AC["A7"][1]), (VIOLIN, [73, 85])):
        for n in notas:
            nota(canal, n, t, 2 * S, 112)
    nota(BAJO, 33, t, 2 * S, 116); nota(TIMBAL, 45, t, 2 * S, 116)
    for canal, notas in ((PIANO, AC["Dm"][1]), (BANDO, [n + 12 for n in AC["Dm"][1]]), (CUERDAS, AC["Dm"][1] + [74]),
                         (CORO, AC["Dm"][1]), (VIOLIN, [74, 86])):
        for n in notas:
            nota(canal, n, t + 6 * S, S, 110)
    nota(BAJO, 26, t + 6 * S, S, 118); nota(TIMBAL, 38, t + 6 * S, 4 * S, 122); sello(t + 6 * S, 110)
    guino.append(segundos(t + 6 * S))
    ding(t + C)  # la campanita apenas se apaga el acorde
    t += C + C // 2
    guardar(ruta, 116, t)
    print("guiños:", ", ".join(f"{g:.1f}" for g in guino))
    print("pulsos:", ", ".join(f"[{a:.2f}, {b:.3f}]" for a, b in pulsos))


if __name__ == "__main__":
    {"milonga": milonga, "vals": vals, "chamame": chamame, "cierre": cierre}[sys.argv[1]](sys.argv[2])

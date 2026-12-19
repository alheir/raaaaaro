"""Más música de fondo para raaaaaro: una milonga y un vals, con la misma orquesta que el tango.

  uvx --with mido python musica/otros.py milonga milonga.mid
  uvx --with mido python musica/otros.py vals vals.mid
  uvx --with mido python musica/otros.py chamame chamame.mid
  uvx --with mido python musica/otros.py chacarera chacarera.mid
  uvx --with mido python musica/otros.py cierre cierre.mid
La grabación del disco la arma musica/disco.py.

Milonga del padrón: milonga ciudadana en la menor, 3-3-2 en el bajo y la guitarra, bandoneón al frente,
a 138, más rápida que el tango; guitarra rasgueada que alterna 3-3-2 y habanera, corte al final de cada frase con el bajo que arrastra a la siguiente,
puente en do mayor con la guitarra cantando y un sello de votación cada dos compases.
Vals de la imprenta: vals criollo en sol mayor, bajo en el uno y guitarra en el dos y el tres, bandoneón y
violín alternándose, bordoneo de guitarra al cierre de cada frase, rotativa de imprenta en la segunda vuelta,
parte B en mi menor y la campanita de la máquina de escribir cada ocho compases.
Chamamé de la crecida: en la mayor a 116, acordeón en terceras con mordentes, rasguido de 6/8 con el chas antes
del bajo y hemiola de 3/4 al cierre de cada frase larga,
guitarra rasgueando en el medio y parte B en re; sin percusión, salvo la campanita del final.
Chacarera del escrutinio: chacarera en sol, 6/8, violín al frente, guitarra y bombo. La primera
vuelta pregunta, la segunda contesta, el medio deja el rasguido y el final vuelve con zapateo.
Cierre de edición: la redacción a la hora de cerrar. La máquina se acelera sobre un redoble de timbal y pasan
el tango, la milonga, el vals, el chamamé, la zamba y la chacarera. Cada uno termina en la dominante
del que sigue mientras el tempo se acomoda. El tango vuelve lento con cuerdas y timbales hasta el chan-chán.
Fuga de redacción: fuga a tres voces en re menor (violín, bandoneón y piano). El sujeto es la cabeza
del tango; la respuesta es real, a la quinta. Episodio por quintas descendentes con arpegios de vals,
entradas en fa mayor y en sol menor (con cadencia frigia), pedal de dominante, sujeto en re y final
con tercera de picardía.
"""

import json
import os
import random
import sys
from pathlib import Path

import mido

random.seed(1946)
TPQ = 480
S = TPQ // 4
BANDO, VIOLIN, PIANO, BAJO, TIMBRE, GUITARRA, ACORDEON, CUERDAS, CORO, PERC, TIMBAL, QUENA = 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
PROGRAMAS = {BANDO: 23, VIOLIN: 40, PIANO: 0, BAJO: 32, TIMBRE: 112, GUITARRA: 24, ACORDEON: 21, CUERDAS: 48, CORO: 52, TIMBAL: 47, QUENA: 75}
NOMBRES = {BANDO: "Bandoneón", VIOLIN: "Violín", PIANO: "Piano", BAJO: "Contrabajo", TIMBRE: "Timbre", GUITARRA: "Guitarra",
           ACORDEON: "Acordeón", CUERDAS: "Cuerdas", CORO: "Coro", PERC: "Percusión", TIMBAL: "Timbales", QUENA: "Quena"}

# PARTITURA=1 escribe las mismas notas sin interpretación: sin desfasajes al azar, con la duración escrita
# y sin adornos. El azar se consume igual, así que la música es la misma que la del disco.
PARTITURA = os.environ.get("PARTITURA") == "1"
if PARTITURA:
    _azar = random.randint
    random.randint = lambda a, b: (_azar(a, b), 0)[1]

eventos = []


def nota(canal, n, t, dur, vel):
    t = max(0, t)
    eventos.append((t, 1, mido.Message("note_on", channel=canal, note=n, velocity=max(1, min(127, vel)))))
    eventos.append((t + max(1, dur), 0, mido.Message("note_off", channel=canal, note=n)))


def melodia(canal, compases, t0, compas, vel, octava=0, legato=0.85):
    for i, c in enumerate(compases):
        for n, ini, dur in c:
            acento = (8 if ini == 0 else 0) + (0, 3, 5, -3)[i % 4]
            atraso = 0 if PARTITURA else 13 if canal == VIOLIN else -6 if canal == BANDO else 0
            nota(canal, n + 12 * octava, t0 + i * compas + ini * S + atraso + random.randint(-7, 7),
                 int(dur * S * (1 if PARTITURA else legato)), vel + acento + random.randint(-4, 4))


def sello(t, vel):
    nota(PERC, 37, t, S, vel); nota(PERC, 77, t, S, int(vel * 0.8)); nota(PERC, 41, t, S, int(vel * 0.45))


def ding(t):
    nota(PERC, 73, t - 2 * S, S, 58); nota(TIMBRE, 100, t - S, 4 * S, 64)


def tempo(t, bpm):
    eventos.append((t, 0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))))


def metro(t, compas, tonalidad):
    """Compás ("6/8") y armadura ("Dm", "Bb") desde t; van al MIDI y a la partitura."""
    num, den = map(int, compas.split("/"))
    eventos.append((t, 0, mido.MetaMessage("time_signature", numerator=num, denominator=den)))
    eventos.append((t, 0, mido.MetaMessage("key_signature", key=tonalidad)))


def escribir(ruta, eventos, bpm, fin, programas=PROGRAMAS, controles=(), hoja=None, nombres=NOMBRES):
    """MIDI tipo 1: una pista de director (tempo, compás, armadura) y una por instrumento, con su nombre.
    La hoja (melodía y cifrado de cada sección) queda al lado, en .hoja.json, para el cancionero."""
    ruta = Path(ruta)
    mid = mido.MidiFile(type=1, ticks_per_beat=TPQ)
    propio = any(t == 0 and m.type == "set_tempo" for t, _, m in eventos)  # si el tema fija su tempo, no se repite
    pistas = {None: [] if propio else [(0, 0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))]}
    for tick, orden, msg in eventos:
        pistas.setdefault(getattr(msg, "channel", None), []).append((tick, orden, msg))
    for canal in sorted(pistas, key=lambda c: -1 if c is None else c):
        pista = mido.MidiTrack(); mid.tracks.append(pista)
        if canal is not None:
            pista.append(mido.MetaMessage("track_name", name=nombres[canal]))
            if canal in programas:
                pista.append(mido.Message("program_change", channel=canal, program=programas[canal]))
            for c, control, valor in controles:
                if c == canal:
                    pista.append(mido.Message("control_change", channel=canal, control=control, value=valor))
        anterior = 0
        for tick, _, msg in sorted(pistas[canal], key=lambda e: (e[0], e[1])):
            pista.append(msg.copy(time=tick - anterior)); anterior = tick
        pista.append(mido.MetaMessage("end_of_track", time=max(0, fin - anterior)))
    mid.save(ruta)
    if hoja:
        ruta.with_suffix(".hoja.json").write_text(json.dumps(hoja, ensure_ascii=False), encoding="utf-8")
    print(f"{ruta}: {mid.length:.1f} s")


def guardar(ruta, bpm, fin, hoja=None):
    escribir(ruta, eventos, bpm, fin, controles=((VIOLIN, 91, 70), (GUITARRA, 91, 40)), hoja=hoja)


def hoja(titulo, compas, tonalidad, bpm, largo, *secciones):
    """largo: semicorcheas por renglón de la melodía. secciones: (nombre, melodía, cifras por renglón)."""
    return {"titulo": titulo, "compas": compas, "tonalidad": tonalidad, "tempo": bpm, "largo": largo,
            "secciones": [{"nombre": n, "compases": m, "cifras": c} for n, m, c in secciones]}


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
        metro(t0, "2/4", "Am")
        melodia(BANDO, A, t0, C, 86, legato=0.88); base(ARM_A[:-1] + [pivote], t0, piano=True, sellos=True, cortar=False)
        return t0 + 8 * C
    t = 0
    metro(t, "2/4", "Am")
    base(["Am", "E7"], t); t += 2 * C  # intro: bajo y guitarra solos
    melodia(BANDO, A, t, C, 84, legato=0.88); base(ARM_A, t); t += 8 * C
    for i in (0, 4):
        melodia(BANDO, A[i:i+2], t + i*C, C, 82, legato=.77)
        melodia(VIOLIN, A[i+2:i+4], t + (i+2)*C, C, 78, legato=.93)
    melodia(PIANO, [[], [(64, 10, 2), (62, 12, 2), (59, 14, 2)], [], [(57, 9, 2), (62, 12, 3)],
                    [], [(60, 9, 2), (64, 12, 2), (67, 14, 2)]], t, C, 62)
    base(ARM_A, t, piano=True, sellos=True); t += 8 * C
    melodia(GUITARRA, B, t, C, 92, octava=-1, legato=0.9)
    melodia(BANDO, [[], [(67, 8, 3), (71, 11, 3), (74, 14, 2)], [], [(72, 6, 5), (67, 12, 2)],
                    [], [(69, 8, 3), (65, 11, 3), (62, 14, 2)], [], [(64, 3, 3), (60, 6, 2)]],
            t, C, 54, legato=.72)
    base(ARM_B, t, guitarra=False); ding(t + 8 * C); t += 8 * C
    melodia(BANDO, B, t, C, 84, legato=0.88); base(ARM_B, t, piano=True, sellos=True); t += 8 * C
    melodia(BANDO, A[:7], t, C, 88, legato=0.82); melodia(VIOLIN, A[4:7], t + 4*C, C, 70, octava=-1, legato=0.8)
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
    guardar(ruta, 138, t, hoja("Milonga del padrón", "2/4", "Am", 138, 16, ("A", A, ARM_A), ("B", B, ARM_B)))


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
        metro(t0, "3/4", "G")
        melodia(VIOLIN, A, t0, C, 82, legato=0.97); melodia(BANDO, A, t0, C, 66, octava=-1, legato=0.8)
        base(ARM_A[:-1] + [pivote], t0, piano=True, rotativa=True, enlaza=True)
        return t0 + 16 * C
    t = 0
    metro(t, "3/4", "G")
    base(["G", "G", "D7", "D7"], t); t += 4 * C
    melodia(BANDO, A, t, C, 82, legato=0.8); base(ARM_A, t); t += 16 * C
    melodia(VIOLIN, A, t, C, 78, legato=0.97)
    melodia(BANDO, [[], [], [(74, 8, 4)], [], [], [], [(79, 8, 4)], []], t, C, 48, octava=-1, legato=.9)
    base(ARM_A, t, piano=True, rotativa=True); t += 16 * C
    melodia(VIOLIN, B, t, C, 80, legato=0.97)
    melodia(BANDO, [[(64, 0, 8)], [], [(66, 0, 10)], [], [], [(67, 4, 8)], [], []], t, C, 46, legato=.92)
    base(ARM_B, t, piano=True); t += 16 * C
    melodia(BANDO, A[:8], t, C, 84, legato=0.8)
    melodia(VIOLIN, A[8:15], t + 8*C, C, 76, legato=0.95)
    base(ARM_A[:15], t, piano=True); t += 15 * C
    for canal, ns in ((PIANO, AC["G"][1]), (BANDO, [n + 12 for n in AC["G"][1]]), (GUITARRA, AC["G"][1]), (VIOLIN, [79])):
        for n in ns:
            nota(canal, n, t, 8 * S, 96)
    nota(BAJO, 31, t, 8 * S, 104); ding(t + 6 * S)
    t += 2 * C
    guardar(ruta, 176, t, hoja("Vals de la imprenta", "3/4", "G", 176, 12, ("A", A, ARM_A), ("B", B, ARM_B)))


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
        if PARTITURA:
            return
        for i, c in enumerate(compases):
            for n, ini, d in c:
                if d >= 6:
                    arriba = next(m for m in ESCALA if m > n)
                    nota(ACORDEON, arriba, t0 + i * C + ini * S - 50, 40, vel)

    if t0 is not None:
        metro(t0, "6/8", "A")
        melodia(ACORDEON, A, t0, C, 86, legato=0.9); melodia(ACORDEON, terceras(A), t0, C, 72, legato=0.9); mordentes(A, t0, 66)
        base(ARM_A[:-1] + [pivote], t0)
        return t0 + 16 * C
    t = 0
    metro(t, "6/8", "A")
    base(["A", "A", "E7", "A"], t); t += 4 * C
    melodia(ACORDEON, A, t, C, 84, legato=0.9); melodia(ACORDEON, terceras(A), t, C, 70, legato=0.9); mordentes(A, t, 64)
    base(ARM_A, t); t += 16 * C
    melodia(ACORDEON, B, t, C, 82, legato=0.92); melodia(GUITARRA, B, t, C, 58, octava=-1, legato=0.7)
    base(ARM_B, t, guitarra=False); t += 16 * C
    melodia(ACORDEON, A[:15], t, C, 90, legato=0.9); melodia(ACORDEON, terceras(A[:8]), t, C, 72, legato=0.9); mordentes(A[:15], t, 70)
    melodia(VIOLIN, A[8:15], t + 8*C, C, 58, octava=-1, legato=0.97)
    base(ARM_A[:15], t); t += 15 * C
    for canal, ns in ((ACORDEON, [n + 12 for n in AC["A"][1]]), (GUITARRA, AC["A"][1])):
        for n in ns:
            nota(canal, n, t, 8 * S, 100)
    nota(BAJO, 33, t, 8 * S, 106); ding(t + 6 * S)
    t += 2 * C
    guardar(ruta, 116, t, hoja("Chamamé de la crecida", "6/8", "A", 116, 12, ("A", A, ARM_A), ("B", B, ARM_B)))


# ---------------------------------------------------------------- zamba (solo para el cierre; el disco sale de zamba.py)
def zamba(t0, pivote):
    C = 12 * S  # 6/8
    AC = {"Dm": (38, [50, 57, 62, 65]), "Gm": (43, [50, 58, 62, 67]), "A7": (45, [52, 55, 61, 64]),
          "C7": (48, [52, 58, 60, 67]), "F": (41, [53, 57, 60, 65]), "D7": (38, [54, 57, 60, 66]),
          "Bb": (46, [53, 58, 62, 65])}
    ARM = ["Dm", "Gm", "Dm", "A7", "Dm", "C7", "F", "A7", "Dm", "D7", "Gm", "C7", "F", "Gm", "A7", "Dm"]
    A = [[(69, 0, 4), (65, 4, 2), (64, 6, 1), (65, 7, 3), (69, 10, 2)],
         [(70, 0, 6), (67, 6, 4), (64, 10, 2)],
         [(65, 0, 3), (67, 3, 1), (69, 4, 4), (72, 8, 4)],
         [(73, 0, 4), (76, 4, 2), (69, 6, 4), (67, 10, 2)],
         [(65, 0, 4), (64, 4, 2), (62, 6, 6)],
         [(66, 6, 2), (69, 8, 2), (72, 10, 2)],
         [(70, 0, 4), (69, 4, 2), (67, 6, 4), (74, 10, 2)],
         [(76, 0, 2), (74, 2, 2), (72, 4, 4), (70, 8, 4)],
         [(69, 0, 8), (72, 10, 2)],
         [(70, 0, 3), (69, 3, 1), (67, 4, 2), (62, 6, 4), (65, 10, 2)],
         [(64, 0, 4), (67, 4, 2), (61, 6, 6)],
         [(62, 0, 8)],
         [(74, 0, 6), (77, 6, 4), (74, 10, 2)],
         [(76, 0, 4), (72, 4, 2), (70, 6, 4), (67, 10, 2)],
         [(69, 0, 2), (72, 2, 4), (77, 6, 6)],
         [(74, 0, 8)]]

    def base(arm, t0, corte=False):
        for i, ac in enumerate(arm):
            t, (bajo, notas) = t0 + i * C, AC[ac]
            nota(BAJO, bajo, t, 5 * S, 88)
            nota(GUITARRA, notas[0], t + 2 * S, 2 * S, 54)
            for j, n in enumerate(notas[1:]):
                nota(GUITARRA, n, t + 4 * S + j * 8, 3 * S, 62)
            nota(PERC, 36, t, S, 78)
            nota(PERC, 37, t + 4 * S, S, 52)
            nota(PERC, 36, t + 8 * S, S, 86)
            if corte and i == len(arm) - 1:
                break

    metro(t0, "6/8", "Dm")
    melodia(QUENA, A[:7] + [[(69, 0, 4), (66, 4, 2), (62, 6, 6)]], t0, C, 78, legato=.92)
    base(ARM[:7] + [pivote], t0)
    return t0 + 8 * C


# ---------------------------------------------------------------- chacarera
def chacarera(ruta=None, t0=None, pivote=None):
    C = 12 * S  # 6/8
    AC = {"G": (43, [55, 59, 62]), "D7": (38, [54, 57, 60, 66]), "C": (36, [55, 60, 64]),
          "Em": (40, [55, 59, 64]), "B7": (35, [54, 59, 63, 66]), "Am": (45, [57, 60, 64]),
          "A7": (45, [55, 61, 64])}
    ARM_A = ["G", "G", "D7", "D7", "C", "D7", "G", "G"]
    ARM_B = ["Em", "B7", "Em", "D7", "C", "G", "D7", "G"]
    A = [[(71, 0, 2), (74, 2, 2), (79, 4, 4), (78, 8, 2), (79, 10, 2)],
         [(76, 0, 4), (74, 4, 2), (71, 6, 6)],
         [(69, 0, 2), (73, 2, 2), (78, 4, 4), (76, 8, 2), (74, 10, 2)],
         [(73, 0, 6), (69, 6, 4), (66, 10, 2)],
         [(72, 0, 2), (76, 2, 2), (79, 4, 4), (76, 8, 4)],
         [(74, 0, 2), (78, 2, 2), (81, 4, 2), (78, 6, 2), (74, 8, 4)],
         [(71, 0, 4), (74, 4, 2), (79, 6, 6)],
         [(79, 0, 8)]]
    B = [[(76, 0, 4), (79, 4, 2), (83, 6, 6)],
         [(81, 0, 2), (78, 2, 2), (75, 4, 4), (78, 8, 4)],
         [(79, 0, 6), (76, 6, 4), (71, 10, 2)],
         [(74, 0, 4), (78, 4, 2), (81, 6, 6)],
         [(79, 0, 2), (76, 2, 2), (72, 4, 4), (76, 8, 4)],
         [(74, 0, 4), (71, 4, 2), (67, 6, 6)],
         [(69, 0, 2), (73, 2, 2), (78, 4, 4), (81, 8, 2), (78, 10, 2)],
         [(79, 0, 6), (74, 6, 2), (71, 8, 4)]]

    def zapateo(t, vel=70):
        nota(PERC, 37, t + 2 * S, S, vel)
        nota(PERC, 39, t + 6 * S, S, vel - 8)
        nota(PERC, 37, t + 10 * S, S, vel + 6)

    def base(arm, t0, bombo=True, guitarra=True):
        for i, ac in enumerate(arm):
            t, (raiz, notas) = t0 + i * C, AC[ac]
            nota(BAJO, raiz, t, 4 * S, 92)
            nota(BAJO, raiz + 7 if raiz < 42 else raiz - 5, t + 6 * S, 4 * S, 80)
            if guitarra:
                for g, v in ((2, 48), (4, 70), (8, 46), (10, 74)):
                    for k, n in enumerate(notas):
                        nota(GUITARRA, n, t + g * S + k * 7, S if v > 68 else 2 * S, v)
            if bombo:
                nota(PERC, 36, t, S, 84)
                nota(PERC, 36, t + 6 * S, S, 72)
                zapateo(t, 58 if i % 2 else 66)

    if t0 is not None:
        metro(t0, "6/8", "G")
        melodia(VIOLIN, A, t0, C, 86, legato=.78)
        base(ARM_A[:-1] + [pivote], t0)
        return t0 + 8 * C
    t = 0
    metro(t, "6/8", "G")
    base(["G", "D7", "G", "G"], t); t += 4 * C
    melodia(VIOLIN, A, t, C, 84, legato=.78); base(ARM_A, t); t += 8 * C
    melodia(VIOLIN, A, t, C, 80, legato=.8)
    melodia(GUITARRA, [[], [(62, 8, 2), (66, 10, 2)], [], [(64, 6, 2), (62, 8, 4)],
                       [], [(67, 8, 2), (71, 10, 2)], [], [(74, 4, 4)]], t, C, 70, legato=.7)
    base(ARM_A, t); t += 8 * C
    melodia(GUITARRA, B, t, C, 88, legato=.82)
    melodia(VIOLIN, [[], [(71, 8, 4)], [], [(69, 8, 4)], [], [(67, 6, 4)], [], [(74, 0, 6)]], t, C, 60, legato=.9)
    base(ARM_B, t, guitarra=False); t += 8 * C
    melodia(VIOLIN, A[:7], t, C, 90, legato=.76)
    melodia(GUITARRA, A[:7], t, C, 58, octava=-1, legato=.7)
    base(ARM_A[:7], t); t += 7 * C
    for canal, ns in ((VIOLIN, [79, 83]), (GUITARRA, AC["G"][1])):
        for n in ns:
            nota(canal, n, t, 8 * S, 100)
    nota(BAJO, 31, t, 8 * S, 104); nota(PERC, 36, t, 2 * S, 108); zapateo(t, 80)
    t += 2 * C
    guardar(ruta, 168, t, hoja("Chacarera del escrutinio", "6/8", "G", 168, 12, ("A", A, ARM_A), ("B", B, ARM_B)))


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
    # la primera vuelta termina en mi 7 y el bandoneón sube por si-do-re al mi con que arranca la milonga
    TEMA_PASE = TEMA[:7] + [[(83, 0, 8), (80, 8, 2), (71, 10, 2), (72, 12, 2), (74, 14, 2)]]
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

    def anacrusa(canal, notas, t):  # el tema que entra se anuncia con tres corcheas antes del compás de unión
        for k, n in enumerate(notas):
            nota(canal, n, t - (len(notas) - k) * 2 * S, 2 * S - 20, 66 + 6 * k)

    def rampa(t0, largo, desde, hasta, pasos=8):  # accelerando o ritardando a lo largo del compás de pase
        for k in range(pasos):
            a_tempo(t0 + largo * k // pasos, round(desde + (hasta - desde) * (k + 1) / pasos))

    t = 0
    a_tempo(t, 116)
    metro(t, "4/4", "Dm")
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
    t_ini = t; t = milonga(t0=t, pivote="D7"); anacrusa(VIOLIN, (66, 67, 69), t); rampa(t - (t - t_ini) // 8, (t - t_ini) // 8, 138, 176)
    pulsos.append((segundos(t), 3 * 60 / 176))
    t_ini = t; t = vals(t0=t, pivote="E7"); anacrusa(ACORDEON, (71, 73, 74), t); rampa(t - (t - t_ini) // 16, (t - t_ini) // 16, 176, 116)
    pulsos.append((segundos(t), 1.5 * 60 / 116))
    t_ini = t; t = chamame(t0=t, pivote="A7"); anacrusa(QUENA, (64, 65, 67), t); rampa(t - (t - t_ini) // 16, (t - t_ini) // 16, 116, 90)
    pulsos.append((segundos(t), 2 * 60 / 90))
    t_ini = t; t = zamba(t, "D7"); anacrusa(VIOLIN, (66, 67, 69), t); rampa(t - (t - t_ini) // 8, (t - t_ini) // 8, 90, 168)
    pulsos.append((segundos(t), 1.5 * 60 / 168))
    t_ini = t; t = chacarera(t0=t, pivote="A7"); rampa(t - (t - t_ini) // 8, (t - t_ini) // 8, 168, 92)
    pulsos.append((segundos(t), 2 * 60 / 92))
    metro(t, "4/4", "Dm")
    # 8. crecida: dominante de re con trémolo de cuerdas y redoble que sube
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


# ---------------------------------------------------------------- fuga de redacción
# Tres voces, una por pentagrama: violín (soprano), bandoneón (contralto) y piano (bajo).
# Por compás de 4/4, (nota, inicio, duración) en semicorcheas; la duración puede pasar al compás siguiente.
FUGA = {
    BANDO: [
        [(62, 0, 3), (65, 3, 1), (69, 4, 4), (67, 8, 2), (65, 10, 2), (64, 12, 2), (62, 14, 2)],  # sujeto
        [(61, 0, 4), (62, 4, 2), (64, 6, 2), (65, 8, 2), (64, 10, 2), (62, 12, 4)],
        [(60, 0, 4), (67, 4, 4), (65, 8, 2), (64, 10, 2), (62, 12, 2), (60, 14, 2)],  # contrasujeto
        [(59, 0, 2), (64, 2, 2), (60, 4, 4), (64, 8, 2), (62, 10, 2), (60, 12, 4)],
        [(65, 0, 4), (62, 4, 2), (65, 6, 2), (64, 8, 2), (73, 10, 6)],  # codetta
        [(69, 0, 4), (65, 4, 4), (62, 8, 4), (61, 12, 2), (62, 14, 2)],
        [(69, 0, 16)],
        [(65, 0, 2), (69, 2, 2), (74, 4, 2), (77, 6, 2), (70, 8, 2), (74, 10, 2), (79, 12, 2), (74, 14, 2)],  # episodio: arpegios de vals
        [(64, 0, 2), (67, 2, 2), (72, 4, 2), (67, 6, 2), (69, 8, 2), (72, 10, 2), (77, 12, 2), (72, 14, 2)],
        [(69, 0, 4), (76, 4, 4), (74, 8, 2), (72, 10, 2), (70, 12, 2), (69, 14, 2)],  # contrasujeto en fa
        [(67, 0, 2), (72, 2, 2), (69, 4, 4), (72, 8, 2), (70, 10, 2), (69, 12, 4)],
        [(69, 0, 8), (74, 8, 8)],
        [(72, 0, 8), (69, 8, 8)],
        [(70, 0, 4), (77, 4, 4), (75, 8, 2), (74, 10, 2), (72, 12, 2), (70, 14, 2)],  # contrasujeto en sol menor
        [(69, 0, 2), (74, 2, 2), (70, 4, 4), (74, 8, 2), (72, 10, 2), (70, 12, 4)],
        [(67, 0, 8), (59, 8, 8)],
        [(61, 0, 8), (64, 8, 8)],
        [(65, 0, 4), (72, 4, 4), (70, 8, 2), (69, 10, 2), (67, 12, 2), (65, 14, 2)],  # contrasujeto en re
        [(64, 0, 2), (69, 2, 2), (65, 4, 4), (69, 8, 2), (67, 10, 2), (65, 12, 4)],
        [(67, 0, 8), (64, 8, 8)],
        [(66, 0, 16), (69, 0, 16)],
    ],
    VIOLIN: [
        [], [],
        [(69, 0, 3), (72, 3, 1), (76, 4, 4), (74, 8, 2), (72, 10, 2), (71, 12, 2), (69, 14, 2)],  # respuesta
        [(68, 0, 4), (69, 4, 2), (71, 6, 2), (72, 8, 2), (71, 10, 2), (69, 12, 4)],
        [(74, 0, 2), (76, 2, 2), (77, 4, 2), (74, 6, 2), (73, 8, 2), (76, 10, 2), (81, 12, 2), (79, 14, 2)],
        [(77, 0, 4), (84, 4, 4), (82, 8, 2), (81, 10, 2), (79, 12, 2), (77, 14, 2)],  # contrasujeto arriba
        [(76, 0, 2), (81, 2, 2), (77, 4, 4), (81, 8, 2), (79, 10, 2), (77, 12, 4)],
        [(81, 0, 8), (82, 8, 16)],  # retardos sobre las quintas
        [(81, 8, 8)],
        [(77, 0, 3), (81, 3, 1), (84, 4, 4), (82, 8, 2), (81, 10, 2), (79, 12, 2), (77, 14, 2)],  # sujeto en fa
        [(76, 0, 4), (77, 4, 2), (79, 6, 2), (81, 8, 2), (79, 10, 2), (77, 12, 4)],
        [(77, 0, 16)],
        [(79, 0, 8), (78, 8, 8)],  # cadencia frigia hacia sol menor
        [(79, 0, 3), (82, 3, 1), (86, 4, 4), (84, 8, 2), (82, 10, 2), (81, 12, 2), (79, 14, 2)],  # sujeto en sol menor
        [(78, 0, 4), (79, 4, 2), (81, 6, 2), (82, 8, 2), (81, 10, 2), (79, 12, 4)],
        [(74, 0, 2), (79, 2, 2), (82, 4, 2), (79, 6, 2), (77, 8, 2), (74, 10, 2), (71, 12, 2), (74, 14, 2)],
        [(73, 0, 2), (76, 2, 2), (79, 4, 2), (76, 6, 2), (76, 8, 2), (74, 10, 2), (73, 12, 4)],
        [(74, 0, 3), (77, 3, 1), (81, 4, 4), (79, 8, 2), (77, 10, 2), (76, 12, 2), (74, 14, 2)],  # sujeto en re
        [(73, 0, 4), (74, 4, 2), (76, 6, 2), (77, 8, 2), (76, 10, 2), (74, 12, 4)],
        [(74, 0, 8), (73, 8, 8)],
        [(74, 0, 16)],
    ],
    PIANO: [
        [], [], [], [], [],
        [(50, 0, 3), (53, 3, 1), (57, 4, 4), (55, 8, 2), (53, 10, 2), (52, 12, 2), (50, 14, 2)],  # sujeto en el bajo
        [(49, 0, 4), (50, 4, 2), (52, 6, 2), (53, 8, 2), (52, 10, 2), (50, 12, 4)],
        [(50, 0, 8), (55, 8, 8)],
        [(48, 0, 8), (53, 8, 8)],
        [(53, 0, 4), (48, 4, 4), (43, 8, 4), (48, 12, 4)],
        [(48, 0, 4), (53, 4, 8), (50, 12, 4)],
        [(50, 0, 2), (52, 2, 2), (53, 4, 2), (50, 6, 2), (46, 8, 2), (48, 10, 2), (50, 12, 2), (46, 14, 2)],
        [(51, 0, 2), (53, 2, 2), (55, 4, 2), (51, 6, 2), (50, 8, 2), (52, 10, 2), (54, 12, 2), (50, 14, 2)],
        [(43, 0, 4), (46, 4, 4), (48, 8, 4), (50, 12, 4)],
        [(50, 0, 4), (43, 4, 4), (50, 8, 4), (43, 12, 4)],
        [(46, 0, 8), (47, 8, 8)],
        [(45, 0, 16)],  # pedal de dominante
        [(50, 0, 4), (53, 4, 4), (55, 8, 4), (57, 12, 4)],
        [(45, 0, 4), (50, 4, 12)],
        [(46, 0, 8), (45, 8, 8)],
        [(38, 0, 16), (50, 0, 16)],
    ],
}
ENTRADAS = {(BANDO, 0), (VIOLIN, 2), (PIANO, 5), (VIOLIN, 9), (VIOLIN, 13), (VIOLIN, 17)}  # (voz, compás) del sujeto


def fuga(ruta):
    """Fuga a tres voces en re menor, para después del cierre."""
    C = 16 * S
    for canal, compases in FUGA.items():
        for i, compas in enumerate(compases):
            sujeto = any((canal, k) in ENTRADAS for k in (i, i - 1))
            for n, ini, dur in compas:
                vel = (84 if sujeto else 66) + (6 if ini % 4 == 0 else 0)
                nota(canal, n, i * C + ini * S + random.randint(-4, 4), int(dur * S * (1 if PARTITURA else .94)), vel + random.randint(-3, 3))
    metro(0, "4/4", "Dm")
    tempo(19 * C, 68); tempo(19 * C + C // 2, 60); tempo(20 * C, 52)  # se ensancha antes del acorde final
    t = len(FUGA[BANDO]) * C
    escribir(ruta, eventos, 76, t, programas={BANDO: 23, VIOLIN: 40, PIANO: 0}, controles=((VIOLIN, 91, 60), (BANDO, 91, 40)))


if __name__ == "__main__":
    {"milonga": milonga, "vals": vals, "chamame": chamame,
     "chacarera": chacarera, "cierre": cierre, "fuga": fuga}[sys.argv[1]](sys.argv[2])

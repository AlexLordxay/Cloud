"""Рок-аранжування пісні автора (стиль м'якого укр. року).
Біт-сітка й акорди — з аналізу запису (librosa): 8 восьмих на такт, Am F C G по такту.
Вихід: окремі MIDI на інструмент -> fluidsynth -> wav-доріжки.
Запуск: python3 arrange.py <тека з beats.npy> <вихідна тека>
"""
import sys, os, subprocess
import numpy as np
import pretty_midi as pm

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
b = np.load(os.path.join(src, 'beats.npy'))
step = np.median(np.diff(b))
b = np.concatenate([b, b[-1] + step * np.arange(1, 17)])  # продовження сітки для фіналу
N = 262  # восьмих у записі
SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'

ROOT = {'Am': 45, 'F': 41, 'C': 48, 'G': 43}       # корінь для гітари (A2...)
TRI = {'Am': [0, 3, 7], 'F': [0, 4, 7], 'C': [0, 4, 7], 'G': [0, 4, 7]}
PROG = ['Am', 'F', 'C', 'G']

def t(i):
    return float(b[i])

def chord(i):
    return PROG[(i // 8) % 4]

# секції по 32 восьмих: 0 інтро, 1 легко, 2-3 повно, 4 спад, 5-7 повно+, 8 кінець
def sec(i):
    return i // 32

FULL = {2, 3, 5, 6, 7}

def inst(prog, drum=False):
    return pm.Instrument(program=prog, is_drum=drum)

def note(ins, p, v, i0, i1):
    ins.notes.append(pm.Note(velocity=int(v), pitch=int(p), start=t(i0), end=t(i1) - 0.01))

drums, bass, egL, egR, strings = inst(0, True), inst(33), inst(29), inst(29), inst(48)
KICK, SNARE, HAT, OHAT, CRASH, RIDE, TOM1, TOM2, TOM3, SIDE = 36, 38, 42, 46, 49, 51, 48, 45, 41, 37

for i in range(N):
    s, k = sec(i), i % 8
    loopend = (i % 32) >= 24          # останній такт секції
    nxt_full = sec(i + 8) in FULL if i + 8 < N else False
    # ---- барабани ----
    if s == 0:
        if i >= 24:  # наростання тарілки перед вступом
            note(drums, RIDE, 30 + (i - 24) * 8, i, i + 1)
    elif s == 1 or s == 4:
        if k in (0, 5): note(drums, KICK, 90, i, i + 1)
        if k in (2, 6): note(drums, SIDE, 75, i, i + 1)
        note(drums, HAT, 55 + (10 if k % 2 == 0 else 0), i, i + 1)
    elif s in FULL:
        if k in (0, 3, 4): note(drums, KICK, 105, i, i + 1)
        if k in (2, 6): note(drums, SNARE, 105, i, i + 1)
        if s >= 5:
            note(drums, RIDE, 70 + (12 if k % 2 == 0 else 0), i, i + 1)
        else:
            note(drums, OHAT if k == 7 else HAT, 70 + (12 if k % 2 == 0 else 0), i, i + 1)
    if s in FULL and (i % 32) == 0:
        note(drums, CRASH, 110, i, i + 2)
    # брейки в кінці секції перед повною частиною
    if loopend and k >= 4 and nxt_full and s != 0:
        for j, tom in zip(range(4), [SNARE, TOM1, TOM2, TOM3]):
            if k == 4 + j:
                note(drums, tom, 95 + j * 5, i, i + 1)
    # ---- бас ----
    r = ROOT[chord(i)] - 12
    if s == 0:
        if k == 0 and i >= 8: note(bass, r, 80, i, i + 8)
    elif s in (1, 4):
        if k in (0, 3, 4, 6): note(bass, r, 88, i, i + (3 if k == 0 else 1 if k == 3 else 2))
    elif s in FULL:
        note(bass, r + (12 if (k == 7 and s >= 5) else 0), 100 if k % 2 == 0 else 88, i, i + 1)
    # ---- електрогітари: витримані квінти (L/R — різна атака) ----
    if s in FULL and k == 0:
        p = ROOT[chord(i)]
        for ins, v in ((egL, 92), (egR, 86)):
            for d in (0, 7, 12):
                note(ins, p + d, v, i, i + 8)
    if s in FULL and k in (3, 6):  # легкі акценти
        p = ROOT[chord(i)]
        for d in (0, 7):
            note(egR, p + d, 70, i, i + 1)
    # ---- струнні ----
    if s in (4, 5, 6, 7) and k == 0:
        p = ROOT[chord(i)] + 12
        for d in TRI[chord(i)] + [12]:
            note(strings, p + d, 55 if s == 4 else 70, i, i + 8)

# ---- фінал: удар на Am ----
F0 = N
note(drums, CRASH, 115, F0, F0 + 12)
note(drums, KICK, 110, F0, F0 + 1)
note(bass, ROOT['Am'] - 12, 105, F0, F0 + 14)
for ins in (egL, egR):
    for d in (0, 7, 12):
        note(ins, ROOT['Am'] + d, 95, F0, F0 + 14)
for d in [0, 3, 7, 12]:
    note(strings, ROOT['Am'] + 12 + d, 70, F0, F0 + 14)

for name, ins in [('drums', drums), ('bass', bass), ('egL', egL), ('egR', egR), ('strings', strings)]:
    m = pm.PrettyMIDI(initial_tempo=80)
    m.instruments.append(ins)
    mid = os.path.join(out, name + '.mid')
    m.write(mid)
    subprocess.run(['fluidsynth', '-ni', '-g', '0.8', '-r', '48000', '-F',
                    os.path.join(out, name + '.wav'), SF, mid], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(name, len(ins.notes))

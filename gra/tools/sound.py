# Музика й звуки гри «Політ зорі» — усе синтезовано тут, без семплів і чужих мелодій.
#   python3 gra/tools/sound.py [sfx]       -> gra/site/snd/*.mp3, snd.json (sfx — лише звуки подій)
# Смак автора (MUSIC.md): орган у дусі «Інтерстеллара», «годинник» вісімками по три, хвилі динаміки; без басового дрону й барабанів.
# Музика — шари, що звучать разом і завжди в такт: chords (акорди), figure (годинник), run (розгін), melody (мелодія), crown (фінал), danger (тривога), boss (велетень, удвічі коротший).
import json, math, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
import imageio_ffmpeg

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../site/snd')
FF = imageio_ffmpeg.get_ffmpeg_exe()
rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def filt(x, f, k, o=2):
    return sosfilt(butter(o, f, k, fs=SR, output='sos'), x, axis=0)


def hall(sec, bright, seed):
    """імпульс зали: два незалежні канали шуму, що згасає; верхи згасають швидше"""
    r = np.random.default_rng(seed); n = int(sec * SR); t = np.arange(n) / SR; o = []
    for _ in range(2):
        w = r.standard_normal(n); lo = filt(w, 900, 'lowpass') * np.exp(-t * 5.2 / sec); hi = filt(w, [900, bright], 'bandpass') * np.exp(-t * 9.5 / sec)
        y = (lo * 1.3 + hi) * np.clip(t / .012, 0, 1); o.append(y / np.sqrt((y ** 2).sum()))
    return np.stack(o, 1)


# ---------------------------------------------------------------- музика: 16 тактів по 2,4 с, хвости загортаються на початок — петля без шва
B = .6; BAR = 4 * B; NB = 16; L = int(NB * BAR * SR)


class Loop:
    def __init__(s, n=None): s.n = n or L; s.dry, s.wet = np.zeros((s.n, 2)), np.zeros((s.n, 2))
    def put(s, y, t, g, pan=0., send=.5):
        a = (pan + 1) * math.pi / 4; i = (int(t * SR) + np.arange(len(y))) % s.n; st = np.stack([y * math.cos(a), y * math.sin(a)], 1) * g
        np.add.at(s.dry, i, st); np.add.at(s.wet, i, st * send)
    def mix(s, ir):
        h = np.zeros((s.n, 2)); m = min(s.n, len(ir)); h[:m] = ir[:m]; w = np.fft.irfft(np.fft.rfft(s.wet, axis=0) * np.fft.rfft(h, axis=0), s.n, axis=0); return s.dry + w


def pipe(m, dur, ranks, at=.03, rel=.25, chiff=.05, trem=0., bend=0.):
    """труба органа: кілька регістрів, легке «чух» на початку, ледь помітне розладнання"""
    n = int((dur + rel) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for mul, amp, harm in ranks:
        f = hz(m) * mul
        for d in (-.0007, .0009):
            fr = f * (1 + d + rng.normal(0, .0004)); ph = 2 * np.pi * fr * t + (0.0 if not trem else trem * np.sin(2 * np.pi * 5.1 * t))
            for h, a in enumerate(harm, 1):
                if fr * h < 9000: y += amp * a * np.sin(ph * h + rng.uniform(0, 6.28))
    e = np.clip(t / at, 0, 1); e = e * e * (3 - 2 * e) * np.clip((dur + rel - t) / rel, 0, 1) ** 1.6
    c = filt(rng.standard_normal(n), [min(hz(m) * 2, 5000), min(hz(m) * 5, 9000)], 'bandpass') * np.exp(-t / .03) * chiff
    return y * e + c


FLUTE = [(1, 1, (1, .16, .05)), (2, .33, (1, .08))]
PRINC = [(1, 1, (1, .42, .26, .12, .06)), (2, .42, (1, .25, .1)), (3, .14, (1, .1))]
HIGH = [(1, 1, (1, .1)), (2, .5, (1,)), (4, .12, (1,))]


def celesta(m, d=2.6):
    n = int(d * SR); t = np.arange(n) / SR; f = hz(m)
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * q) for k, a, q in ((1, 1, 2.0), (2.005, .22, 3.4), (4.02, .20, 6.5), (8.1, .05, 14))) * np.clip(t / .002, 0, 1)


# акорди по два такти: (фігура «корінь-квінта-октава», голоси)
CH = [((57, 64, 69), (60, 64, 67, 71)), ((53, 60, 65), (57, 60, 64, 69)), ((60, 67, 72), (55, 60, 64, 67)), ((59, 62, 67), (55, 59, 62, 67)),
      ((62, 69, 74), (57, 60, 65, 69)), ((53, 60, 65), (57, 60, 65, 69)), ((64, 67, 72), (55, 60, 64, 72)), ((55, 62, 67), (55, 60, 62, 67))]
DN = [((57, 64, 69), (60, 64, 69, 76)), ((57, 65, 69), (60, 65, 69, 77)), ((57, 62, 69), (62, 65, 69, 77)), ((56, 64, 68), (59, 64, 68, 76)),
      ((57, 64, 69), (60, 64, 69, 76)), ((60, 67, 72), (60, 64, 67, 76)), ((57, 65, 69), (60, 65, 69, 77)), ((56, 64, 71), (59, 62, 68, 76))]
wave = lambda t: .72 + .28 * math.sin(2 * math.pi * (t / (NB * BAR) * 2 - .25))      # хвилі динаміки: два подихи на петлю


# ---- простір: ліве й праве вухо чують різні труби (окреме розладнання), тому звук не «в голові», а довкола
def duo(s, m, dur, ranks, t, g, pan=0., width=.8, send=.6, **k):
    for q in (-1, 1): s.put(pipe(m, dur, ranks, **k), t + (q > 0) * .009, g * .74, max(-1, min(1, pan + q * width)), send)


def echo(x, sec, k, n=3):
    """відлуння, що стрибає з вуха у вухо"""
    o = x.copy(); y = x
    for i in range(n): y = np.roll(y[:, ::-1], int(sec * SR), 0) * k; o += y
    return o


def figure():
    """годинник вісімками, по три проти такту; відповідь летить у друге вухо"""
    s = Loop()
    for i in range(NB * 8):
        t = i * B / 2; f = CH[int(t / BAR) // 2][0]; m = f[i % 3] + (12 if i % 6 == 5 else 0); acc = 1.0 if i % 3 == 0 else .62
        s.put(pipe(m + 12, .16, FLUTE, .006, .22, .10), t + rng.normal(0, .003), .10 * acc * wave(t), -.55 + .55 * (i % 3), .6)
        if i % 3 == 0: s.put(celesta(m + 24, 1.6), t, .020 * wave(t), .6 if i % 2 else -.6, .8)
    return echo(s.mix(hall(3.8, 6500, 1)), B * .75, .34)


SWELL = PRINC + [(4, .17, (1, .2)), (6, .07, (1,))]


def chords():
    """акорди, що дихають: чотири голоси на всю ширину й тихий верхній ореол"""
    s = Loop()
    for k, (_, v) in enumerate(CH):
        t0 = k * 2 * BAR
        for j, m in enumerate(v): duo(s, m, 2 * BAR - .5, SWELL if j < 3 else FLUTE, t0 - .3, .040 * wave(t0 + BAR), (-.35, .1, -.1, .35)[j], .65, 1.0, at=1.5, rel=1.6, chiff=0, trem=.10)
        for j, m in enumerate(v[1:]): duo(s, m + 12, 2 * BAR - 1.4, [(1, 1, (1, .06))], t0 + .5, .012 * wave(t0 + BAR), 0, 1., 1.3, at=2.0, rel=1.8, chiff=0, trem=.2)
    return s.mix(hall(6.0, 5200, 2))


MEL = [(0, 3, 76), (3, 1, 74), (4, 4, 72), (8, 2, 69), (10, 2, 72), (12, 3, 74), (15, 1, 72), (16, 3, 76), (19, 1, 79), (20, 4, 79), (24, 3, 74), (27, 1, 76), (28, 4, 74),
       (32, 3, 77), (35, 1, 76), (36, 4, 74), (40, 2, 72), (42, 2, 74), (44, 4, 69), (48, 2, 67), (50, 2, 72), (52, 4, 76), (56, 3, 74), (59, 1, 72), (60, 4, 74)]


def melody():
    s = Loop()
    for b, d, m in MEL:
        duo(s, m, d * B - .06, HIGH, b * B, .085, -.1, .45, .95, at=.09, rel=.55, chiff=.06, trem=.16); duo(s, m - 12, d * B - .06, FLUTE, b * B, .040, .2, .7, .95, at=.12, rel=.5, chiff=.03, trem=.10)
        s.put(celesta(m + 12), b * B, .045, .6, 1.0); s.put(celesta(m + 12, 1.8), b * B + 1.5 * B, .018, -.7, 1.0)
    for i in range(NB * 8):
        if i % 8 in (2, 5, 7): s.put(celesta(CH[i // 16][1][i % 4] + 24, 1.4), i * B / 2, .014, rng.uniform(-.9, .9), 1.0)
    return s.mix(hall(5.0, 7600, 3))


def run():
    """розгін: шістнадцятки дугою вгору й униз, що перелітають з вуха у вухо; чим швидше летиш, тим їх чутніше"""
    s = Loop(); ARC = (0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1, 2, 1)
    for i in range(NB * 16):
        t = i * B / 4; v = CH[int(t / BAR) // 2][1]; n = [m + 12 * o for o in (0, 1, 2) for m in v]; m = n[ARC[i % 16]]; acc = 1.0 if i % 8 in (0, 3, 6) else .5
        s.put(pipe(m + 12, .07, HIGH, .004, .16, .14), t + rng.normal(0, .002), .070 * acc * wave(t), .85 * math.sin(2 * math.pi * i / 16), .5)
        if i % 8 in (0, 3, 6): s.put(celesta(m + 12, .9), t, .020, -.85 * math.sin(2 * math.pi * i / 16), .9)
    return echo(s.mix(hall(2.8, 8000, 5)), B * .75, .28, 2)


WIDE = 1.25      # ширина: у скільки разів підсилити різницю між вухами (у моно нічого не губиться)
AIR = dict(chords=2.6, melody=1.5, figure=.9, run=.5, crown=1.0, danger=1.2, boss=.5)      # скільки верхів додати шарові
FULL = [(1, 1, (1, .5, .34, .2, .12, .07)), (2, .62, (1, .32, .16, .08)), (3, .30, (1, .2, .08)), (4, .24, (1, .14)), (6, .08, (1,))]      # повний орган із мікстурами
TOP = [76, 77, 79, 79, 81, 84, 88, 86]


def crown():
    """фінал: орган розкривається на всю залу, згори — довгий голос, що підіймається до вершини; вступає хвилею, не ударом"""
    s = Loop()
    for k, (f, v) in enumerate(CH):
        t0 = k * 2 * BAR; lift = .78 + .32 * k / 7
        for j, m in enumerate(v): duo(s, m, 2 * BAR - .35, FULL, t0 - .15, .030 * lift, (-.4, .15, -.15, .4)[j], .6, .9, at=.8, rel=1.3, chiff=0, trem=.08)
        duo(s, f[1] + 12, 2 * BAR - .35, PRINC, t0 - .1, .018 * lift, 0, .9, .9, at=.9, rel=1.2, chiff=0)
        duo(s, TOP[k], 2 * BAR - .2, HIGH, t0, .070 * lift, 0, .5, 1.1, at=.5, rel=1.0, chiff=.03, trem=.2); duo(s, TOP[k] - 12, 2 * BAR - .2, PRINC, t0, .030 * lift, 0, .8, 1.0, at=.6, rel=1.0, chiff=0, trem=.1)
        for i in range(16):
            if i % 8 in (0, 3, 6): s.put(celesta((v[i % 4]) + 24, 2.0), t0 + i * B / 2, .028 * lift, .9 * (-1) ** i, 1.2)
    return s.mix(hall(6.2, 7200, 6))


def danger():
    s = Loop(); G = (0, 1, 2, 1, 2, 0, 1, 2)
    for i in range(NB * 16):
        t = i * B / 4; f = DN[int(t / BAR) // 2][0]; m = f[G[i % 8]]; acc = 1.0 if i % 8 in (0, 3, 6) else .5; up = .62 + .6 * ((t / BAR) % 4) / 4
        s.put(pipe(m + 12, .075, PRINC, .004, .13, .12), t, .058 * acc * up, -.75 if i % 2 else .75, .5)
        if i % 4 == 0: s.put(pipe(88 if int(t / BAR) // 2 % 4 != 1 else 89, .10, HIGH, .005, .2, .05), t, .026 * up, 0, 1.0)
    for k, (_, v) in enumerate(DN):
        t0 = k * 2 * BAR
        for j, m in enumerate(v): duo(s, m, 2 * BAR - .7, PRINC, t0 - .2, .036, (-.3, .1, -.1, .3)[j], .7, .9, at=1.9, rel=.9, chiff=0, trem=.14)
    return s.mix(hall(4.2, 5600, 4))


REED = [(1, 1, (1, .82, .66, .5, .4, .3, .22, .16, .11, .07)), (2, .35, (1, .6, .4, .25, .15))]      # язичкові труби: грізні, мідні
BN = [((57, 64, 69), (57, 60, 64, 69)), ((57, 65, 70), (58, 62, 65, 70)), ((57, 63, 69), (57, 60, 63, 66)), ((56, 64, 68), (56, 59, 62, 68))]      # ля мінор, сі-бемоль, зменшений, домінанта: вихід щоразу відсувається
RISE = [76, 77, 78, 79, 80, 81, 82, 83]


def boss():
    """велетень: уперта шістнадцяткова хода язичкових труб, акорди-удари по 3+3+2 і голос, що повзе вгору півтонами. Вісім тактів"""
    s = Loop(L // 2); PAT = (0, 0, 2, 0, 1, 0, 2, 0, 0, 1, 2, 0, 1, 2, 1, 0)
    for i in range(NB * 8):
        t = i * B / 4; k = int(t / BAR) // 2 % 4; f, v = BN[k]; acc = 1.0 if i % 8 in (0, 3, 6) else .42; up = .7 + .45 * ((t / BAR) % 8) / 8
        s.put(pipe(f[PAT[i % 16]], .085, REED, .004, .11, .16), t, .046 * acc * up, -.7 if i % 2 else .7, .42)
        if i % 8 in (0, 3, 6) and i % 32 < 16:
            for j, m in enumerate(v): s.put(pipe(m + (12 if j == 0 else 0), .13, FULL, .006, .32, .2), t, .026 * up, (-.9, .3, -.3, .9)[j], .8)
        if i % 4 == 0: s.put(celesta(93 if i % 8 else 88, .5), t, .030, .9 if i % 8 else -.9, .9)
    for b in range(NB // 2):
        m = RISE[b % 8]; duo(s, m, BAR - .05, HIGH, b * BAR, .030 + .006 * (b % 8), 0, .7, 1.0, at=.35, rel=.5, chiff=0, trem=.5); duo(s, m - 12, BAR - .05, REED, b * BAR, .007 + .002 * (b % 8), 0, .9, 1.0, at=.5, rel=.5, chiff=0, trem=.2)
    return s.mix(hall(3.4, 6200, 8))


# ---------------------------------------------------------------- звуки подій
# Два роди. Ноти трьох інструментів (p — щипок, b — дзвіночок, o — орган): гра сама складає з них короткі мелодії в акорді, що звучить тієї миті.
# Фактури без висоти: повітря, каміння, грім, лід. Усе в стерео, з м'яким початком і без шипіння вгорі.
T = lambda d: np.arange(int(d * SR)) / SR
env = lambda t, a, k: np.clip(t / a, 0, 1) * np.exp(-t * k)
up = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
IRS, IRM, IRL = hall(1.3, 5200, 9), hall(2.1, 5600, 11), hall(3.2, 5200, 10)
two = lambda y: y if y.ndim == 2 else np.stack([y, y], 1)


def room(y, wet, ir, tail):
    """стереозала: сухий звук і відлуння, плавний кінець"""
    y = two(y); n = len(y) + int(tail * SR); m = 1 << int(np.ceil(np.log2(n + len(ir)))); w = np.fft.irfft(np.fft.rfft(y, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)[:n]
    o = np.zeros((n, 2)); o[:len(y)] = y; o += w * wet; k = int(min(.5, tail * .6) * SR); o[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.6; return o


def noise(n, tilt=.5):
    """два канали шуму зі спадом угору: tilt .5 — рожевий, 1 — бурий"""
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]; k = (f / 200) ** -tilt * (f > 25); return np.stack([np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * k, n) for _ in range(2)], 1)


def air(d, fc, w=.7, tilt=.5):
    """повітря: смуга шуму, центр якої плавно ходить за fc(t) — без свисту різкого фільтра"""
    n = int(d * SR); t = np.arange(n) / SR; x = np.fft.rfft(noise(n, tilt), axis=0); f = np.log2(np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)); c = np.log2(fc(t)); o = np.zeros((n, 2))
    for j in np.arange(np.log2(50), np.log2(9000), .5): o += np.fft.irfft(x * np.exp(-((f - j) / .42) ** 2)[:, None], n, axis=0) * np.exp(-((j - c) / w) ** 2)[:, None]
    return o / np.sqrt((o ** 2).mean())


def thump(d, f0, f1, k, fall=14):
    """м'який поштовх: тон, що осідає; обертони роблять його чутним і в маленькому динаміку телефона"""
    t = T(d); p = 2 * np.pi * (f1 * t + (f0 - f1) * (1 - np.exp(-t * fall)) / fall); return (np.sin(p) + .5 * np.sin(2 * p) * np.exp(-t * 3) + .3 * np.sin(3 * p) * np.exp(-t * 7) + .14 * np.sin(5 * p) * np.exp(-t * 14)) * np.clip(t / .006, 0, 1) * np.exp(-t * k) * .7


def grain(f, k, ratios=(1, 1.52, 2.31, 3.47)):
    """камінець: кілька згасних тонів, як у справжнього удару каменя об камінь"""
    t = T(min(.5, 6 / k)); return sum(rng.uniform(.3, 1) / (i + 1) * np.sin(2 * np.pi * f * r * rng.uniform(.97, 1.03) * t) * np.exp(-t * k * (1 + .6 * i)) for i, r in enumerate(ratios) if f * r < 9000) * np.clip(t / .0012, 0, 1)


def scatter(d, n, f, k, dens=1.8, g=lambda u: 1 - .75 * u):
    """розсип зерен по часу й між вухами"""
    o = np.zeros((int(d * SR), 2))
    for _ in range(n):
        u = rng.random() ** dens; y = grain(f(), k() if callable(k) else k); i = int(u * .85 * d * SR); y = y[:len(o) - i]; a = (rng.uniform(-.8, .8) + 1) * math.pi / 4; o[i:i + len(y)] += np.outer(y, (math.cos(a), math.sin(a))) * g(u) * rng.uniform(.3, 1)
    return o


def mix(d, *p):
    o = np.zeros((int(d * SR), 2))
    for y, t, g in p: i = int(t * SR); y = two(y)[:len(o) - i]; o[i:i + len(y)] += y * g
    return o


def pluck(m):
    """щипок між арфою й калімбою: м'який, теплий, верхи гаснуть першими"""
    d = 1.5; t = T(d); f = hz(m); o = np.zeros((len(t), 2))
    for ch, dt in ((0, -.0006), (1, .0007)):
        for h in range(1, 9):
            fr = f * h * (1 + dt) * math.sqrt(1 + .00012 * h * h)
            if fr < 9000: o[:, ch] += abs(math.sin(math.pi * h * .29)) / h ** 1.75 * np.sin(2 * np.pi * fr * t + h * .7 * ch) * np.exp(-t * (2.6 + .55 * (h - 1) ** 1.25) * (f / 440) ** .45)
    o += two(np.sin(2 * np.pi * f * 4.02 * t) * np.exp(-t * 26) * .05) if f * 4 < 9000 else 0
    k = filt(noise(int(.03 * SR)), min(2200, f * 3), 'lowpass') * np.exp(-T(.03) / .006)[:, None] * .02; o[:len(k)] += k; return room(o * np.clip(t / .0035, 0, 1)[:, None], .30, IRM, .35)


def bell(m):
    """дзвіночок: чистий тон, легке скло зверху, довге світле відлуння"""
    d = 1.9; t = T(d); f = hz(m); o = np.zeros((len(t), 2)); q = (f / 880) ** .35
    for ch, dt in ((0, -.0005), (1, .0006)):
        for r, a, k in ((1, 1, 1.9), (2.0, .20, 3.0), (3.01, .11, 5.2), (4.18, .045, 8.5)):
            if f * r < 9500: o[:, ch] += a * np.sin(2 * np.pi * f * r * (1 + dt) * t + r * ch) * np.exp(-t * k * q)
    return room(o * up(t / .006)[:, None], .55, IRL, .5)


def organ(m):
    """коротке дихання органа: флейтові труби, плавний вступ"""
    y = np.stack([pipe(m, .42, FLUTE, .09, .95, .025, .08) for _ in range(2)], 1); return room(y, .75, IRL, .7)


PITCH = dict(p=range(55, 96, 5), b=range(65, 106, 5), o=range(50, 86, 5)); PEN = (0, 2, 4, 7, 9)


def sfx():
    S = {}
    for k, f in (('p', pluck), ('b', bell), ('o', organ)):
        for m in PITCH[k]: S[f'{k}{m}'] = f(m)
    lg = lambda a, b: math.exp(rng.uniform(math.log(a), math.log(b))); pen = lambda a, b: hz(rng.choice([m for m in range(a, b) if m % 12 in PEN]))
    # повз вухо: наближається, минає, віддаляється
    for i, q in enumerate((-1, 1)):
        d = .55; t = T(d); y = air(d, lambda t: 420 * 2 ** (1.7 * np.exp(-((t - .17) / .11) ** 2)), .55) * (np.exp(-((t - .19) / np.where(t < .19, .075, .13)) ** 2))[:, None]; p = np.clip((t - .19) / .2, -1, 1) * .55 * q; S[f'near{i}'] = room(y * np.stack([np.sqrt(.5 - p / 2), np.sqrt(.5 + p / 2)], 1), .25, IRS, .35)
    # спалах: м'який поштовх і тепла хвиля повітря назовні
    d = 1.15; t = T(d); S['bloom'] = room(mix(d, (air(d, lambda t: 260 + 2300 * up(t / .13) * np.exp(-np.maximum(0, t - .13) * 2.6), .8) * (np.clip(t / .014, 0, 1) * np.exp(-t * 4.2))[:, None], 0, .55), (thump(.55, 190, 88, 7, 12), 0, .8)), .42, IRM, .8)
    # каміння: камінці замість шуму
    for i in range(3):
        d = .85; S[f'smash{i}'] = room(mix(d, (scatter(.05, 5, lambda: lg(260, 700), 55, 1), 0, .8), (scatter(d, 26, lambda: lg(420, 2400), lambda: rng.uniform(45, 120)), .012, .75), (thump(.3, 210 - 18 * i, 105, 15, 20), 0, .6), (filt(noise(int(.16 * SR)), 1400, 'lowpass') * env(T(.16), .003, 26)[:, None], 0, .16)), .26, IRS, .45)
    d = .75; t = T(d); S['hit'] = room(mix(d, (thump(d, 220, 82, 6.5, 13), 0, .9), (filt(noise(int(.3 * SR)), 900, 'lowpass') * env(T(.3), .004, 13)[:, None], 0, .30), (scatter(.35, 7, lambda: lg(240, 800), 50), .01, .35)), .32, IRM, .6)
    d = 1.1; S['bosshit'] = room(mix(d, (thump(d, 180, 73, 4.6, 11), 0, .9), (scatter(d, 34, lambda: lg(200, 1300), lambda: rng.uniform(28, 80)), .015, .8), (filt(noise(int(.3 * SR)), 800, 'lowpass') * env(T(.3), .004, 13)[:, None], 0, .22)), .42, IRM, .8)
    d = 2.6; t = T(d); S['bossdie'] = room(mix(d, (thump(2.0, 170, 65, 2.4, 7), 0, .8), (air(d, lambda t: 260 + 900 * np.exp(-t * 2.2), .9, .6) * (up(t / .02) * np.exp(-t * 1.7))[:, None], 0, .34), (scatter(d, 110, lambda: lg(220, 2200), lambda: rng.uniform(30, 90), 1.5), .02, .7), (scatter(2.2, 30, lambda: pen(88, 106), lambda: rng.uniform(5, 9), 1.0), .35, .10)), .5, IRL, 1.0)
    # грім: далекий розкотистий, без сухого тріску
    d = 2.3; t = T(d); r = np.interp(t, np.linspace(0, d, 16), np.r_[1, rng.uniform(.25, 1, 15)]); S['thunder'] = room(mix(d, (air(d, lambda t: 190 + 800 * np.exp(-t * 5), .85, .65) * (up(t / .012) * np.exp(-t * 1.75) * r)[:, None], 0, .8), (scatter(.35, 16, lambda: lg(500, 2200), lambda: rng.uniform(50, 110), 1.6), 0, .30), (thump(1.0, 150, 70, 3.8, 8), 0, .6)), .45, IRL, .8)
    # іскріння перед блискавкою: зернятка частішають
    d = .95; S['crackle'] = room(scatter(d, 60, lambda: lg(900, 3200), lambda: rng.uniform(90, 200), .55, lambda u: .15 + .85 * u), .22, IRS, .35)
    d = 1.9; t = T(d); S['gust'] = room(air(d, lambda t: 300 + 260 * np.sin(np.pi * t / d) ** 2 + 60 * np.sin(2 * np.pi * 1.7 * t), .6, .7) * (np.sin(np.pi * t / d) ** 2 * (1 + .25 * np.sin(2 * np.pi * 2.3 * t)))[:, None], .3, IRM, .4)
    d = 1.15; t = T(d); S['jet'] = room(air(d, lambda t: 380 + 900 * np.sin(np.pi * (t / d) ** .6) ** 2, .7, .6) * (np.sin(np.pi * (t / d) ** .55) ** 1.6)[:, None], .32, IRM, .5)
    d = 1.0; t = T(d); a = np.sin(np.pi * (t / d) ** .62) ** 1.8; p = np.linspace(-.5, .5, len(t)); S['pass'] = room(air(d, lambda t: 320 * 2 ** (2.1 * np.sin(np.pi * (t / d) ** .62)), .6) * np.stack([np.sqrt(.5 - p / 2), np.sqrt(.5 + p / 2)], 1) * a[:, None], .4, IRM, .6)
    # лід і зоряний пил: зернятка лише з нот, що пасують до музики
    S['ice'] = room(mix(1.0, (scatter(1.0, 22, lambda: pen(91, 109), lambda: rng.uniform(16, 34), 1.2), 0, .6), (scatter(.3, 9, lambda: lg(900, 2600), 70), 0, .5)), .4, IRM, .6)
    S['shimmer'] = room(scatter(1.5, 34, lambda: pen(88, 108), lambda: rng.uniform(5, 11), 1.1), .7, IRL, .9)
    d = 2.6; t = T(d); gl = 2 ** (-np.clip(t / d, 0, 1) ** 1.3 * 2.1); v = sum(a * np.sin(2 * np.pi * np.cumsum(f * gl * (1 + .004 * np.sin(2 * np.pi * (3 + i) * t))) / SR) for i, (f, a) in enumerate(((hz(69), .5), (hz(64), .4), (hz(57), .5)))); S['hole'] = room(mix(d, (air(d, lambda t: 1300 * 2 ** (-t / d * 3.6), .7, .7) * (up(t / 1.3) * np.exp(-np.maximum(0, t - 1.4) * 2.4))[:, None], 0, .55), (v * up(t / .5) * np.exp(-t * .9), 0, .35)), .6, IRL, .9)
    d = 2.5; t = T(d); S['worm'] = room(mix(d, (air(d, lambda t: 260 * 2 ** (3.4 * t / d), .7) * (np.sin(np.pi * (t / d) ** 1.4) ** 2)[:, None], 0, .5), (scatter(d, 40, lambda: pen(76, 104), lambda: rng.uniform(5, 10), .7, lambda u: .3 + .7 * u), 0, .32)), .6, IRL, .9)
    return S


# гучність на слух: найгучніші 60 мс зі зважуванням за чутливістю вуха (крива A), у децибелах
LEVEL = dict(p=-23, b=-24, o=-24, near=-25, bloom=-19, smash=-20, hit=-19, bosshit=-18, bossdie=-15, thunder=-18, crackle=-29, gust=-30, jet=-25, **{'pass': -24}, ice=-26, shimmer=-31, hole=-21, worm=-22)


def loud(y):
    n = len(y); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); A = 1.2589 * 12194 ** 2 * f ** 4 / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2)); A *= f ** 2 / (f ** 2 + 190 ** 2); w = np.fft.irfft(np.fft.rfft(y, axis=0) * A[:, None], n, axis=0)      # і без низів, яких телефон не грає
    k = int(.06 * SR); e = np.convolve((w ** 2).mean(1), np.ones(k) / k, 'valid'); return 10 * math.log10(e.max() + 1e-12)


def mp3(name, x, rate):
    p = os.path.join('/tmp', 'gra_' + name + '.wav'); wavfile.write(p, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16)); subprocess.run([FF, '-y', '-loglevel', 'error', '-i', p, '-codec:a', 'libmp3lame', '-b:a', rate, os.path.join(OUT, name + '.mp3')], check=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); only = sys.argv[1:]; meta = os.path.join(OUT, 'snd.json'); J = json.load(open(meta)) if os.path.exists(meta) else {}
    PRE = .25      # запас із кожного боку: петля періодична, тож зсув кодека не чути
    for name, f, rms in (('figure', figure, .068), ('chords', chords, .078), ('melody', melody, .070), ('run', run, .060), ('crown', crown, .115), ('danger', danger, .085), ('boss', boss, .105)):
        if only and name not in only: continue
        # AIR — більше повітря вгорі: динамік телефона низів не грає
        x = f(); x = filt(np.concatenate([x[-SR:], x]), 70, 'highpass')[SR:]; x += AIR.get(name, 1.1) * filt(np.concatenate([x[-SR:], x]), 1500, 'highpass', 1)[SR:]; md = x.mean(1, keepdims=True); x = md + (x - md) * WIDE; x *= rms / np.sqrt((x ** 2).mean()); pk = np.abs(x).max(); x = np.tanh(x / .8) * .8 if pk > .8 else x; k = int(PRE * SR)
        mp3(name, np.concatenate([x[-k:], x, x[:k]]), '96k'); print(name, 'пік', round(float(pk), 2), 'шов', round(float(np.abs(x[0] - x[-1]).max()), 4))
    J.update(pre=PRE, loop=L / SR)
    if not only or 'sfx' in only:
        S = sfx(); mark = np.zeros((int(.35 * SR), 2)); mark[int(.05 * SR):int(.05 * SR) + 12] = .95; o = [mark]; pos = len(mark); J['sfx'] = {}; J['notes'] = {k: list(v) for k, v in PITCH.items()}      # на 0,05 с — мітка: за нею гра звіряє зсув кодека
        for n, y in S.items():
            i = n.rstrip('0123456789'); y = filt(y, 32, 'highpass'); y = y * 10 ** ((LEVEL[i] - loud(y)) / 20); pk = np.abs(y).max(); y = np.tanh(y / .8) * .8 if pk > .8 else y; J['sfx'][n] = [round(pos / SR - .05, 4), round(len(y) / SR, 3)]; o += [y, np.zeros((int(.12 * SR), 2))]; pos += len(y) + int(.12 * SR)
            if len(sys.argv) > 2: f = np.fft.rfftfreq(len(y), 1 / SR); q = (np.abs(np.fft.rfft(y.mean(1))) ** 2); print(f'{n:9} {len(y) / SR:.2f} с  пік {pk:.2f}  центр {(f * q).sum() / q.sum():5.0f} Гц  вище 5 кГц {q[f > 5000].sum() / q.sum() * 100:4.1f}%')
        x = np.concatenate(o); mp3('sfx', x, '112k'); print('sfx', round(len(x) / SR, 1), 'с', len(S))
    json.dump(J, open(meta, 'w')); print({f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in sorted(os.listdir(OUT))})

# Музика й звуки гри «Політ зорі» — усе синтезовано тут, без семплів і чужих мелодій.
#   python3 scenes/gra/sound.py            -> planetarium/gra/snd/*.mp3, snd.json
# Смак автора (MUSIC.md): орган у дусі «Інтерстеллара», «годинник» вісімками по три, хвилі динаміки; без басового дрону й барабанів.
# Музика — шари однакової довжини, які звучать разом: figure (годинник), chords (акорди), melody (мелодія), danger (тривога).
import json, math, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
import imageio_ffmpeg

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../planetarium/gra/snd')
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
    def __init__(s): s.dry, s.wet = np.zeros((L, 2)), np.zeros((L, 2))
    def put(s, y, t, g, pan=0., send=.5):
        a = (pan + 1) * math.pi / 4; i = (int(t * SR) + np.arange(len(y))) % L; st = np.stack([y * math.cos(a), y * math.sin(a)], 1) * g
        np.add.at(s.dry, i, st); np.add.at(s.wet, i, st * send)
    def mix(s, ir):
        h = np.zeros((L, 2)); m = min(L, len(ir)); h[:m] = ir[:m]; w = np.fft.irfft(np.fft.rfft(s.wet, axis=0) * np.fft.rfft(h, axis=0), L, axis=0); return s.dry + w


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


def figure():
    s = Loop()
    for i in range(NB * 8):
        t = i * B / 2; f = CH[int(t / BAR) // 2][0]; m = f[i % 3] + (12 if i % 6 == 5 else 0); acc = 1.0 if i % 3 == 0 else .72
        s.put(pipe(m + 12, .16, FLUTE, .006, .22, .10), t + rng.normal(0, .003), .10 * acc * wave(t), -.35 + .35 * (i % 3), .55)
        if i % 3 == 0: s.put(celesta(m + 24, 1.6), t, .020 * wave(t), .4, .7)
    return s.mix(hall(3.4, 6000, 1))


def chords():
    s = Loop()
    for k, (_, v) in enumerate(CH):
        t0 = k * 2 * BAR
        for j, m in enumerate(v): s.put(pipe(m, 2 * BAR - .5, PRINC if j < 3 else FLUTE, 1.5, 1.5, .0, .10), t0 - .3, .040 * wave(t0 + BAR), (-.6, .2, -.2, .6)[j], .9)
    return s.mix(hall(5.0, 4200, 2))


MEL = [(0, 3, 76), (3, 1, 74), (4, 4, 72), (8, 2, 69), (10, 2, 72), (12, 3, 74), (15, 1, 72), (16, 3, 76), (19, 1, 79), (20, 4, 79), (24, 3, 74), (27, 1, 76), (28, 4, 74),
       (32, 3, 77), (35, 1, 76), (36, 4, 74), (40, 2, 72), (42, 2, 74), (44, 4, 69), (48, 2, 67), (50, 2, 72), (52, 4, 76), (56, 3, 74), (59, 1, 72), (60, 4, 74)]


def melody():
    s = Loop()
    for b, d, m in MEL:
        s.put(pipe(m, d * B - .06, HIGH, .09, .5, .06, .16), b * B, .085, -.15, .9); s.put(pipe(m - 12, d * B - .06, FLUTE, .12, .5, .03, .10), b * B, .040, .25, .9)
        s.put(celesta(m + 12), b * B, .045, .45, 1.0); s.put(celesta(m + 12, 1.8), b * B + 1.5 * B, .016, -.5, 1.0)
    for i in range(NB * 8):
        if i % 8 in (2, 5, 7): s.put(celesta(CH[i // 16][1][i % 4] + 24, 1.4), i * B / 2, .014, rng.uniform(-.7, .7), 1.0)
    return s.mix(hall(4.4, 7000, 3))


def danger():
    s = Loop(); G = (0, 1, 2, 1, 2, 0, 1, 2)
    for i in range(NB * 16):
        t = i * B / 4; f = DN[int(t / BAR) // 2][0]; m = f[G[i % 8]]; acc = 1.0 if i % 8 in (0, 3, 6) else .6; up = .7 + .5 * ((t / BAR) % 4) / 4
        s.put(pipe(m + 12, .075, PRINC, .004, .13, .12), t, .058 * acc * up, -.4 if i % 2 else .4, .45)
        if i % 4 == 0: s.put(pipe(88 if int(t / BAR) // 2 % 4 != 1 else 89, .10, HIGH, .005, .2, .05), t, .026 * up, 0, 1.0)
    for k, (_, v) in enumerate(DN):
        t0 = k * 2 * BAR
        for j, m in enumerate(v): s.put(pipe(m, 2 * BAR - .7, PRINC, 1.9, .9, 0, .14), t0 - .2, .036, (-.6, .2, -.2, .6)[j], .8)
    return s.mix(hall(3.6, 5200, 4))


# ---------------------------------------------------------------- звуки подій
T = lambda d: np.arange(int(d * SR)) / SR
N = lambda d: rng.standard_normal(int(d * SR))
env = lambda t, a, k: np.clip(t / a, 0, 1) * np.exp(-t * k)
IRS = hall(1.7, 7500, 9)[:, 0]; IRL = hall(3.2, 6000, 10)[:, 0]


def sweep(x, f0, f1, q=.5):
    """шум крізь фільтр, що ковзає"""
    n = len(x); o = np.zeros(n); lo = bp = 0.; f = 2 * np.sin(np.pi * np.minimum(f0 * (f1 / f0) ** (np.arange(n) / n), 9000) / SR)
    for i in range(n): lo += f[i] * bp; hp = x[i] - lo - q * bp; bp += f[i] * hp; o[i] = bp
    return o


def room(y, wet, ir=IRS, tail=.9):
    n = len(y) + int(tail * SR); m = 1 << int(np.ceil(np.log2(n + len(ir)))); w = np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(ir, m), m)[:n]; o = np.zeros(n); o[:len(y)] = y; o += w * wet
    k = int(.25 * SR); o[-k:] *= np.linspace(1, 0, k) ** 1.5; return o


def glass(f, d, k=5): t = T(d); return sum(a * np.sin(2 * np.pi * f * m * t + m) * np.exp(-t * k * (1 + .5 * i)) for i, (m, a) in enumerate(((1, 1), (2.32, .5), (4.25, .28), (6.63, .12)))) * np.clip(t / .0015, 0, 1)
def add(n, *p):
    o = np.zeros(int(n * SR))
    for y, t, g in p: i = int(t * SR); y = y[:len(o) - i]; o[i:i + len(y)] += y * g
    return o
def debris(d, n, f0, f1):
    o = np.zeros(int(d * SR))
    for _ in range(n):
        t0 = d * .8 * rng.random() ** 1.8; k = rng.uniform(.015, .05); g = filt(N(k * 3), rng.uniform(f0, f1), 'highpass' if rng.random() < .3 else 'lowpass') * np.exp(-T(k * 3) / k * 2.5); i = int(t0 * SR); g = g[:len(o) - i]; o[i:i + len(g)] += g * rng.uniform(.2, 1) * (1 - t0 / d)
    return o
org = lambda ms, d, at=.02, rel=.8, r=PRINC: sum(np.pad(pipe(m, d, r, at, rel, .05, .08), (0, 0)) for m in ms)


def sfx():
    S = {}; t = T
    S['ping'] = room(add(.55, (celesta(81, .55), 0, .8), (glass(1760, .3, 14), 0, .10)), .30, tail=.5)
    S['near'] = room(sweep(N(.26), 700, 3600, .35) * np.sin(np.pi * np.linspace(0, 1, int(.26 * SR))) ** 1.5, .35, tail=.4)
    w = sweep(N(.62), 260, 5200, .3) * np.clip(t(.62) / .05, 0, 1) * np.exp(-t(.62) * 3.4); S['flash'] = room(add(.95, (w, 0, .8), (org((69, 76, 81), .12, .01, .6), .02, .10), (celesta(93, .8), .06, .25), (celesta(100, .7), .12, .16), (np.sin(2 * np.pi * (70 * t(.3) + 40 * (1 - np.exp(-t(.3) * 18)) / 18 * 3)) * env(t(.3), .003, 11), 0, .55)), .5, IRL)
    S['smash'] = room(add(.9, (filt(N(.09), 2600, 'lowpass') * env(t(.09), .001, 45), 0, 1.0), (debris(.85, 34, 900, 5200), .01, .7), (np.sin(2 * np.pi * (62 * t(.3) + 50 * (1 - np.exp(-t(.3) * 30)) / 30 * 2)) * env(t(.3), .002, 13), 0, .7)), .45)
    S['hit'] = room(add(1.0, (np.sin(2 * np.pi * (48 * t(.5) + 80 * (1 - np.exp(-t(.5) * 22)) / 22 * 1.6)) * env(t(.5), .002, 7), 0, 1.0), (filt(N(.2), 1500, 'lowpass') * env(t(.2), .001, 24), 0, .8), (glass(392, .9, 4) + glass(370, .9, 4), .03, .16), (glass(294, .8, 5), .16, .16)), .5)
    S['bonus'] = room(add(1.0, *[(celesta(m, .9), i * .07, .5) for i, m in enumerate((69, 72, 76, 81, 84))], (org((69, 76), .3, .05, .5, FLUTE), .0, .10)), .5, IRL)
    S['gem'] = room(add(.9, (glass(2093, .8, 6), 0, .5), (glass(2637, .8, 6), .06, .42), (glass(3136, .7, 7), .12, .34), (glass(4186, .6, 8), .19, .22)), .55, IRL)
    S['gate'] = room(add(1.0, (sweep(N(.7), 300, 2600, .4) * np.sin(np.pi * np.linspace(0, 1, int(.7 * SR)) ** .7), 0, .5), (org((69, 76, 81), .35, .10, .5, FLUTE), .04, .26), (celesta(88, .8), .1, .25)), .55, IRL)
    S['shield'] = room(add(1.0, (glass(523, 1.0, 4), 0, .6), (glass(784, 1.0, 4.4), .01, .4), (sweep(N(.4), 3000, 500, .3) * env(t(.4), .01, 8), 0, .3)), .6, IRL)
    c = np.where(rng.random(int(.95 * SR)) < .004 + .02 * np.linspace(0, 1, int(.95 * SR)) ** 2, rng.uniform(-1, 1, int(.95 * SR)), 0); S['warn'] = room(filt(c, [1800, 7000], 'bandpass') * 4 * np.linspace(.2, 1, len(c)) + .05 * np.sin(2 * np.pi * (500 * t(.95) + 600 * t(.95) ** 2)) * np.linspace(0, 1, len(c)) ** 2, .25, tail=.25)
    d = 1.7; S['thunder'] = room(add(d, (filt(N(.12), 5200, 'lowpass') * env(t(.12), .001, 30), 0, 1.3), (debris(.5, 40, 2000, 8000), .02, .8), (filt(N(d), 260, 'lowpass') * env(t(d), .02, 2.4) * (1 + .6 * np.sin(2 * np.pi * 7 * t(d) + 3 * np.sin(9 * t(d)))), .03, 2.6)), .5, IRL)
    S['bosshit'] = room(add(1.2, (np.sin(2 * np.pi * (40 * t(.7) + 70 * (1 - np.exp(-t(.7) * 16)) / 16 * 2)) * env(t(.7), .002, 5), 0, 1.1), (filt(N(.25), 1900, 'lowpass') * env(t(.25), .001, 16), 0, 1.0), (debris(1.1, 40, 500, 3000), .02, .9)), .6, IRL)
    d = 2.6; S['bossdie'] = room(add(d, (filt(N(d), 700, 'lowpass') * env(t(d), .004, 1.9), 0, 1.6), (np.sin(2 * np.pi * (34 * t(1.6) + 90 * (1 - np.exp(-t(1.6) * 9)) / 9 * 1.6)) * env(t(1.6), .003, 2.4), 0, 1.0), (debris(d, 120, 500, 5000), .02, 1.1), (org((60, 64, 67, 72, 79), .9, .5, 1.1), .25, .10), *[(celesta(m, 1.5), .5 + i * .09, .28) for i, m in enumerate((72, 76, 79, 84, 88, 91))]), .6, IRL, 1.2)
    d = 2.4; x = t(d); S['hole'] = room(add(d, (sweep(N(d), 2600, 90, .3) * np.clip(x / 1.3, 0, 1) ** 2 * np.exp(-np.maximum(0, x - 1.3) * 3), 0, .8), (np.sin(2 * np.pi * np.cumsum(330 * 2 ** (-x * 1.7)) / SR) * np.clip(x / .2, 0, 1) * np.exp(-x * .9), 0, .45), (np.sin(2 * np.pi * np.cumsum(494 * 2 ** (-x * 1.72)) / SR) * np.clip(x / .3, 0, 1) * np.exp(-x), 0, .3)), .7, IRL, 1.0)
    d = 2.2; x = t(d); g = sum(np.sin(2 * np.pi * np.cumsum(hz(m) * 2 ** (x * .5 + .012 * np.sin(2 * np.pi * (3 + i) * x))) / SR) for i, m in enumerate((57, 64, 69, 76))); S['worm'] = room(add(d + .4, (g * np.sin(np.pi * np.clip(x / d, 0, 1)) ** 1.2, 0, .16), (sweep(N(d), 300, 6500, .35) * np.sin(np.pi * x / d) ** 2, 0, .45), *[(celesta(76 + (i * 5) % 24, .9), .2 + i * .11, .16) for i in range(16)]), .8, IRL, 1.2)
    S['gust'] = room(sweep(N(1.5), 240, 620, .5) * np.sin(np.pi * np.linspace(0, 1, int(1.5 * SR))) ** 2, .3, tail=.4)
    S['jet'] = room(sweep(N(1.0), 500, 2400, .4) * np.sin(np.pi * np.linspace(0, 1, SR) ** .6) ** 1.5, .4, tail=.4)
    S['frost'] = room(add(.9, *[(glass(rng.uniform(2200, 5200), .3, 16), .05 + .7 * rng.random(), rng.uniform(.1, .35)) for _ in range(16)]), .5)
    S['zone'] = room(add(1.6, (celesta(76, 1.5), 0, .5), (celesta(81, 1.5), .16, .5), (org((57, 64, 69), .5, .12, .9, FLUTE), 0, .16)), .7, IRL)
    S['mul'] = room(add(.9, (celesta(81, .8), 0, .4), (celesta(84, .8), .06, .4), (celesta(88, .8), .12, .45), (celesta(93, .8), .18, .4)), .55, IRL)
    S['lose'] = room(add(2.8, *[(org((m,), .55, .06, 1.0), i * .42, .26) for i, m in enumerate((72, 69, 65, 64))], (org((57, 60, 64), .9, .3, 1.0, FLUTE), 1.2, .15)), .8, IRL, 1.2)
    S['win'] = room(add(4.2, *[(org(v, .75 if i < 2 else 1.7, .12, .9), i * .72, .115) for i, v in enumerate(((57, 60, 65, 69), (55, 59, 62, 67, 71), (57, 61, 64, 69, 73, 76)))], *[(celesta(m, 1.6), 1.44 + i * .10, .36) for i, m in enumerate((81, 85, 88, 93, 97, 100))]), .8, IRL, 1.4)
    S['click'] = room(add(.12, (glass(1318, .12, 40), 0, .5), (filt(N(.02), 3000, 'lowpass') * env(t(.02), .001, 200), 0, .4)), .2, tail=.2)
    S['buy'] = room(add(1.0, *[(glass(f, .7, 8), i * .06, .3) for i, f in enumerate((1318, 1760, 2093, 2637, 3520))], (org((69, 73, 76), .25, .04, .6, FLUTE), .1, .12)), .55, IRL)
    return S


LEVEL = dict(ping=.42, near=.40, flash=.80, smash=.80, hit=.95, bonus=.62, gem=.60, gate=.62, shield=.70, warn=.42, thunder=.95, bosshit=.95, bossdie=1.0, hole=.90, worm=.75, gust=.50, jet=.60, frost=.45, zone=.55, mul=.55, lose=.75, win=.85, click=.40, buy=.60)


def mp3(name, x, rate):
    p = os.path.join('/tmp', 'gra_' + name + '.wav'); wavfile.write(p, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16)); subprocess.run([FF, '-y', '-loglevel', 'error', '-i', p, '-codec:a', 'libmp3lame', '-b:a', rate, os.path.join(OUT, name + '.mp3')], check=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); only = sys.argv[1:]; meta = os.path.join(OUT, 'snd.json'); J = json.load(open(meta)) if os.path.exists(meta) else {}
    PRE = .25      # запас із кожного боку: петля періодична, тож зсув кодека не чути
    for name, f, rms in (('figure', figure, .070), ('chords', chords, .075), ('melody', melody, .070), ('danger', danger, .085)):
        if only and name not in only: continue
        x = f(); x = filt(np.concatenate([x[-SR:], x]), 70, 'highpass')[SR:]; x *= rms / np.sqrt((x ** 2).mean()); pk = np.abs(x).max(); x = np.tanh(x / .8) * .8 if pk > .8 else x; k = int(PRE * SR)
        mp3(name, np.concatenate([x[-k:], x, x[:k]]), '96k'); print(name, 'пік', round(float(pk), 2), 'шов', round(float(np.abs(x[0] - x[-1]).max()), 4))
    J.update(pre=PRE, loop=L / SR)
    if not only or 'sfx' in only:
        S = sfx(); o = [np.zeros(int(.05 * SR)), np.r_[np.ones(12) * .95, np.zeros(int(.3 * SR))]]; pos = sum(map(len, o)); J['sfx'] = {}      # на 0,05 с — мітка: за нею гра звіряє зсув кодека
        for n, y in S.items():
            y = y / np.abs(y).max() * LEVEL[n] * .9; J['sfx'][n] = [round(pos / SR - .05, 4), round(len(y) / SR, 3)]; o += [y, np.zeros(int(.12 * SR))]; pos += len(y) + int(.12 * SR)
        x = np.concatenate(o); mp3('sfx', x, '112k'); print('sfx', round(len(x) / SR, 1), 'с', len(S))
    json.dump(J, open(meta, 'w')); print({f: os.path.getsize(os.path.join(OUT, f)) // 1024 for f in sorted(os.listdir(OUT))})

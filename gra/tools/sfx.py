# Звуки подій гри «Політ зорі»: python3 gra/tools/sfx.py [sfx|amb|ins]  -> gra/site/snd/sfx.mp3, amb.mp3, ins_t1…t4.mp3 і таблиці в snd.json
# Кожен звук — кілька шарів (удар, тіло, уламки, зала) і кілька варіантів. Матеріал — записи (папка rec/):
#   mars_*.flac — мікрофон марсохода «Персевіренс» (вітер і піщаний вихор), NASA/JPL-Caltech/LANL/CNES/CNRS/INTA-CSIC/SSI/ISAE-Supaero; jupiter_juno — радіохвилі полярних сяйв Юпітера, NASA/JPL-Caltech/SwRI/Univ. of Iowa;
#   saturn_cassini — плазмові хвилі між Сатурном і Енцеладом, NASA/JPL-Caltech/University of Iowa; sun_soho — коливання Сонця (SOHO, NASA/ESA); claves, wood_click, bdrum — VCSL і VSCO 2 CE, CC0.
import json, math, os, subprocess, sys
import numpy as np
from scipy.io import wavfile
import fluid
from fluid import SR, play, hall, conv, filt, rms, hz

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../site/snd'); R = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
up = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
env = lambda t, a, k: np.clip(t / a, 0, 1) * np.exp(-t * k)
two = lambda y: y if y.ndim == 2 else np.stack([y, y], 1)
lg = lambda a, b: math.exp(R.uniform(math.log(a), math.log(b)))
IRS, IRM, IRL = hall(1.1, 9, .9, .006), hall(2.2, 11, .9, .014), hall(3.8, 10, .8, .025)


def rec(n, ch=1): return np.frombuffer(subprocess.run([__import__('imageio_ffmpeg').get_ffmpeg_exe(), '-loglevel', 'error', '-i', f'{HERE}/rec/{n}.flac', '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).astype(float).reshape(-1, ch).squeeze()
def spd(x, r): n = int(len(x) / r); return np.interp(np.arange(n) * r, np.arange(len(x)), x) if x.ndim == 1 else np.stack([spd(x[:, c], r) for c in (0, 1)], 1)


def mix(d, *p):
    o = np.zeros((int(d * SR), 2))
    for y, t, g in p: i = int(t * SR); y = two(y)[:max(0, len(o) - i)]; o[i:i + len(y)] += y * g
    return o


def room(y, wet, ir, tail):
    y = two(y); n = len(y) + int(tail * SR); o = np.zeros((n, 2)); o[:len(y)] = y; w = conv(y, ir)[:n]; o[:len(w)] += w * wet; k = int(min(.6, tail * .6) * SR); o[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.6; return o


def noise(n, tilt=.5):
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = f[1]; k = (f / 200) ** -tilt * (f > 25); return np.stack([np.fft.irfft(np.fft.rfft(R.standard_normal(n)) * k, n) for _ in range(2)], 1)


def air(d, fc, w=.7, tilt=.5):
    """повітря: смуга шуму, центр якої плавно ходить за fc(t)"""
    n = int(d * SR); t = np.arange(n) / SR; x = np.fft.rfft(noise(n, tilt), axis=0); f = np.log2(np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)); c = np.log2(np.maximum(fc(t), 30)) * np.ones(n); o = np.zeros((n, 2))
    for j in np.arange(np.log2(50), np.log2(11000), .5): o += np.fft.irfft(x * np.exp(-((f - j) / .42) ** 2)[:, None], n, axis=0) * np.exp(-((j - c) / w) ** 2)[:, None]
    return o / np.sqrt((o ** 2).mean())


def thump(d, f0, f1, k, fall=14):
    t = T(d); p = 2 * np.pi * (f1 * t + (f0 - f1) * (1 - np.exp(-t * fall)) / fall); return np.tanh((np.sin(p) + .5 * np.sin(2 * p) * np.exp(-t * 3) + .35 * np.sin(3 * p) * np.exp(-t * 7) + .18 * np.sin(5 * p) * np.exp(-t * 14)) * 1.2) * np.clip(t / .004, 0, 1) * np.exp(-t * k) * .7


def pan(y, a): return np.stack([y * math.cos((a + 1) * math.pi / 4), y * math.sin((a + 1) * math.pi / 4)], 1)


# ---- каміння: справжні сухі удари дерева й клавесів, сповільнені до ваги каменя
KN = None
def knock(size):
    """один удар каменя; size 0…1 — від камінця до брили"""
    global KN
    if KN is None: KN = [x[np.argmax(np.abs(x) > .05 * np.abs(x).max()):][:int(.5 * SR)] / np.abs(x).max() for x in map(rec, ('claves', 'wood_click_f_rr1', 'wood_click_f_rr2', 'wood_click_pp_rr1', 'wood_click_pp_rr2'))]
    x = spd(KN[R.integers(5)], lg(.95 - .62 * size, 1.5 - .95 * size)); x = x * np.exp(-np.arange(len(x)) / SR * R.uniform(7, 16) * (1.3 - size)); return filt(x, 6500 - 3800 * size, 'lowpass', 1)


def debris(d, k, s0, s1, dens=1.8, fade=.8, w=.9):
    """уламки: розсип ударів, що рідшає; більші падають раніше"""
    o = np.zeros((int(d * SR), 2))
    for _ in range(k):
        u = R.random() ** dens; y = knock(s1 + (s0 - s1) * (1 - u) * R.uniform(.5, 1)); i = int(u * .88 * d * SR); y = y[:len(o) - i]; o[i:i + len(y)] += pan(y, R.uniform(-w, w)) * (1 - fade * u) * R.uniform(.25, 1)
    return o


def crackle(d, k, lo, hi, dens=1.):
    """сухий тріск: короткі сплески шуму між вухами, без шипіння на самому верху"""
    o = np.zeros((int(d * SR), 2))
    for _ in range(k): i = int(R.random() ** dens * .96 * d * SR); m = int(R.uniform(.0015, .007) * SR); f = lg(lo, hi); y = filt(R.standard_normal(m + 200), [f * .6, min(15000, f * 1.5)], 'bandpass', 1)[200:] * np.exp(-np.arange(m) / m * 5); y = y[:len(o) - i]; o[i:i + len(y)] += pan(y, R.uniform(-.9, .9)) * R.uniform(.1, 1) ** 2
    return filt(o, 8500, 'lowpass', 1)


def flyby(d, tc, v, dist, side, size):
    """камінь пролітає повз: справжній Доплер, напрям і відстань; size — вага"""
    c, t = 340., T(d); x = v * (t - tc); r = np.sqrt(x * x + dist * dist); tau = t - r / c; n = int((d + 1.5) * SR); tt = np.arange(n) / SR; am = 1 + .55 * np.sin(2 * np.pi * (15 - 8 * size) * tt + 1.) + .25 * np.sin(2 * np.pi * (23 - 9 * size) * tt)
    s = noise(n, .8)[:, 0]; s = filt(s, [150 - 70 * size, 1500 - 900 * size], 'bandpass', 1) + .8 * filt(s, [520 - 280 * size, 760 - 400 * size], 'bandpass', 2) + .30 * filt(s, [2200, 7000], 'bandpass', 1); s = s / rms(s) * am
    y = np.interp((tau + 1.2) * SR, np.arange(n), s); near = (dist / r); y = y * near ** 1.25; far = filt(y, 1300, 'lowpass', 1); y = far + (y - far) * near ** .7; a = np.clip(side * near ** 1.4 * .95, -1, 1); k = (a + 1) * np.pi / 4; o = np.stack([y * np.cos(k), y * np.sin(k)], 1); return o * np.minimum(1, np.minimum(t / .05, (d - t) / .12))[:, None]


# ---------------------------------------------------------------- події
def sfx():
    S = {}; BD = [rec('bdrum_fff_1', 2), rec('bdrum_fff_2', 2), rec('bdrum_mp_1', 2)]; BD = [x / np.abs(x).max() for x in BD]; devil, mars = rec('mars_devil'), rec('mars_wind')
    for m in range(50, 86, 5):      # орган: записані труби, дві трохи різні з різних боків, і велика зала
        y = play('organ2', [(0, .55, m, .85)], 1.6, [(0, 11, 60), (.12, 11, 120)]); S[f'o{m}'] = room(filt(y / np.abs(y).max(), 9000, 'lowpass', 1), .9, IRL, .9)
    for i in range(6):      # камінь пролітає повз: 0–2 дрібний, 3–5 важкий; бік ставить гра
        big = i > 2; S[f'fly{i}'] = room(flyby(1.1 if big else .75, .55 if big else .34, R.uniform(70, 100) if big else R.uniform(95, 130), R.uniform(3.2, 4.5) if big else R.uniform(2.2, 3), .25, .85 if big else .25), .28, IRM, .5)
    for i in range(3): S[f'near{i}'] = room(mix(.8, (flyby(.8, .33, 150, 1.6, .2, .1), 0, 1), (air(.5, lambda t: 1500 * 2 ** (1.6 * np.exp(-((t - .2) / .07) ** 2)), .6) * np.exp(-((T(.5) - .2) / .07) ** 2)[:, None], .13, .18)), .25, IRS, .35)
    for i in range(5):      # удар об камінь: тріск, тіло, уламки
        d = 1.15; S[f'smash{i}'] = room(mix(d, (knock(.35), 0, .9), (knock(.8), .006, .9), (spd(BD[i % 2], 1.25 + .1 * i)[:int(.5 * SR)], 0, .42), (debris(d, 30 + 5 * i, .6, .05), .015, .62), (air(.5, lambda t: 2400 * np.exp(-t * 5) + 250, .9) * env(T(.5), .002, 11)[:, None], 0, .10), (crackle(.35, 22, 2500, 9000, 2.2), 0, .5)), .34, IRM, .7)
    for i in range(3): d = .55; S[f'chip{i}'] = room(mix(d, (knock(.2), 0, .8), (debris(d, 13, .3, 0), .008, .7), (crackle(.2, 10, 3000, 9000, 2), 0, .4)), .25, IRS, .35)
    for i in range(3):      # удар по герою: глухий поштовх, тріск скла, далі ніби вуха заклало
        d = 1.0; t = T(d); S[f'hit{i}'] = room(mix(d, (spd(BD[i % 2], 1.1 - .08 * i)[:int(.8 * SR)], 0, .85), (thump(.6, 210, 70, 7), 0, .55), (knock(.7), .004, .8), (debris(.7, 14, .5, .1), .02, .45), (crackle(.3, 16, 3500, 11000, 2.4), .006, .5), (np.sin(2 * np.pi * (2950 + 90 * i) * t) * env(t, .05, 3.6), .05, .012)), .36, IRM, .8)
    for i in range(3):      # спалах: вдих, поштовх і кільце світла, що розбігається
        d = 1.6; t = T(d); tc = .11; ring = air(d, lambda t: 500 + 5200 * up((t - tc) / .22) * np.exp(-np.maximum(0, t - tc - .22) * 2.0), .75, .4) * (up((t - tc) / .03) * np.exp(-np.maximum(0, t - tc) * 3.1) * (1 + .35 * np.sin(2 * np.pi * (9 + 4 * i) * t)))[:, None]; ring = mix(d, (ring[:, 0], .0, .5), (pan(ring[:, 0], -.9), .012, .5), (pan(ring[:, 1], .9), .019, .5))
        S[f'bloom{i}'] = room(mix(d, (air(.14, lambda t: 300 + 3000 * (t / .14) ** 2, .6) * (T(.14) / .14)[:, None] ** 2.2, 0, .18), (ring, 0, .50), (spd(BD[1], .92 + .08 * i)[:int(.9 * SR)], tc, .8), (thump(.7, 170, 62, 5), tc, .6), (crackle(.9, 26, 5000, 12000, 1.6), tc, .35)), .45, IRL, 1.1)
    for i in range(3):      # велетень: гуркіт нутра; удар по ньому; кінець
        d = 1.5; S[f'boss{i}'] = room(mix(d, (spd(BD[i % 2], .72 + .05 * i), 0, 1.), (knock(1.), 0, 1.), (knock(.95), .03, .8), (debris(d, 44, .95, .2, 1.5), .02, .8), (air(.9, lambda t: 900 * np.exp(-t * 4) + 120, 1., .8) * env(T(.9), .003, 5)[:, None], 0, .28), (crackle(.5, 26, 2000, 8000, 2), 0, .5)), .5, IRL, 1.1)
    for i in range(2):
        d = 2.4; t = T(d); g = noise(len(t), .9)[:, 0]; am = .5 + .5 * np.sin(2 * np.pi * np.cumsum(23 - 7 * t / d + 3 * np.sin(2 * np.pi * 1.3 * t + i)) / SR); f = sum(filt(g, [a * (.86 + .1 * i), b * (.86 + .1 * i)], 'bandpass') * k for a, b, k in ((95, 150, 1.), (260, 380, .9), (620, 840, .5), (1300, 1700, .22))); S[f'roar{i}'] = room(mix(d, (np.tanh(f / rms(f) * (.35 + .65 * am) * .9) * np.sin(np.pi * np.clip(t / d, 0, 1) ** .6) ** 1.3, 0, .7), (debris(d, 30, 1., .5, 1.), .1, .4)), .55, IRL, 1.3)
    d = 4.2; t = T(d); S['bossdie'] = room(mix(d, (spd(BD[0], .62), .10, 1.), (spd(BD[1], .55), .34, .9), (knock(1.), .10, 1.), (knock(1.), .34, 1.), (debris(d, 170, 1., 0, 1.7), .12, .95), (air(d, lambda t: 2600 * np.exp(-t * 1.5) + 160, 1.1, .6) * (up((t - .1) / .03) * np.exp(-np.maximum(0, t - .1) * 1.25))[:, None], 0, .42), (crackle(3.4, 150, 3000, 11000, 1.7), .12, .55), (air(.12, lambda t: 300 + 4000 * (t / .12) ** 2, .7) * (T(.12) / .12)[:, None] ** 2, 0, .2)), .55, IRL, 1.5)
    for i in range(3):      # блискавка поруч: дуговий розряд
        d = .7; t = T(d); gate = np.repeat((R.random(int(d * 130) + 1) > .35).astype(float), SR // 130)[:len(t)]; gate = np.pad(gate, (0, len(t) - len(gate))); bz = np.sign(np.sin(2 * np.pi * 105 * t + 3 * np.sin(2 * np.pi * 31 * t))) * .5 + R.standard_normal(len(t)); S[f'zap{i}'] = room(mix(d, (filt(bz * gate, [900 + 200 * i, 7500], 'bandpass', 1) * env(t, .001, 8), 0, .42), (crackle(.5, 46, 2500, 12000, 2.2), 0, 1.), (thump(.25, 380, 110, 16), 0, .5), (knock(.3), 0, .5)), .34, IRM, .6)
    for i in range(3):      # грім: розкоти один за одним, що тікають убік
        d = 3.4; t = T(d); o = np.zeros((len(t), 2)); a = 0.
        for j in range(6): q = air(1.6, lambda t, j=j: (1100 if j == 0 else 420) * np.exp(-t * 3.2) + 130 - 8 * j, .95, .7) * env(T(1.6), .01 if j == 0 else .09, 2.6)[:, None]; m = int(a * SR); q = q[:len(o) - m]; w = R.uniform(-.8, .8); o[m:m + len(q)] += q * np.array((1 - w * .7, 1 + w * .7)) * (.9 if j == 0 else R.uniform(.3, .85) * (1 - j * .1)); a += R.uniform(.16, .5)
        S[f'thunder{i}'] = room(mix(d, (o, 0, .5), (crackle(.35, 40, 1800, 9000, 2.2), 0, .8 - .2 * i), (spd(BD[0], .6), .02, .6)), .5, IRL, 1.2)
    d = 1.1; S['spark'] = room(mix(d, (crackle(d, 90, 2200, 9000, .5), 0, 1.), (filt(noise(int(d * SR), .2), [1800, 6000], 'bandpass', 1) * (T(d) / d)[:, None] ** 2.5 * (.5 + .5 * np.sign(np.sin(2 * np.pi * 52 * T(d))))[:, None], 0, .05)), .25, IRS, .35)
    # справжній вітер Марса, пришвидшений, щоб його було чути й у телефоні
    for i, (x, a, b, r) in enumerate(((devil, 7.5, 11.2, 2.3), (mars, 5.5, 9.8, 2.6), (mars, 9.6, 14.5, 3.1))):
        y = spd(x[int(a * SR):int(b * SR)], r); n = len(y); t = np.arange(n) / n; y = filt(y, 130, 'highpass'); y = y / rms(y); y = .6 * y + .8 * filt(np.tanh(y * 2.2), 260, 'highpass'); z = np.stack([y, np.roll(y, int(.011 * SR))], 1); S[f'gust{i}'] = room(mix(n / SR, (z * (np.sin(np.pi * t) ** .8)[:, None], 0, .8), (air(n / SR, lambda q: 500 + 900 * np.sin(np.pi * q / (n / SR)) ** 2, .8) * (np.sin(np.pi * t) ** 2 * np.clip(np.abs(np.convolve(y, np.ones(2000) / 2000, 'same')) * 3 + .3, 0, 1.4))[:, None], 0, .4)), .3, IRM, .6)
    for i in range(2): d = 1.5; t = T(d); S[f'jet{i}'] = room(mix(d, (air(d, lambda t: 300 + 1500 * np.sin(np.pi * (t / d) ** .5) ** 2, .8, .5) * (np.sin(np.pi * (t / d) ** .45) ** 1.5 * (1 + .4 * filt(R.standard_normal(len(t)), 60, 'lowpass') / .05 * .1))[:, None], 0, .8), (crackle(d, 50, 1500, 7000, 1.4), 0, .5), (thump(.5, 140, 60, 7), 0, .6)), .35, IRM, .7)
    for i in range(3): d = 1.1; S[f'pass{i}'] = room(mix(d, (flyby(d, .45, 110, 3.2, .1, .45 + .2 * i), 0, .9), (air(d, lambda t: 500 * 2 ** (2.6 * np.sin(np.pi * np.clip(t / .9, 0, 1) ** .7)), .55) * (np.sin(np.pi * np.clip(T(d) / .9, 0, 1) ** .7) ** 2)[:, None], 0, .35)), .45, IRL, .9)
    for i in range(3):      # лід: тріщина біжить, скалки дзенькають (записані дзвіночки й скринька)
        d = 1.5; t0 = np.sort(R.random(16) ** 1.5 * .9); g = play('glock', [(float(t), .3, int(R.integers(92, 109)), float(R.uniform(.15, .7))) for t in t0], d); S[f'ice{i}'] = room(mix(d, (g / np.abs(g).max(), 0, .42), (debris(.9, 24, .12, 0, 1.4), 0, .7), (crackle(.9, 60, 4000, 12000, 1.5), 0, .8), (knock(.3), 0, .5)), .45, IRL, .9)
    for i in range(2): d = 2.2; t0 = np.sort(R.random(30)) * 1.6; g = play('celesta' if i else 'box', [(float(t), .5, int(R.choice([88, 91, 93, 96, 98, 100, 103, 105])), float(R.uniform(.12, .5))) for t in t0], d); S[f'shimmer{i}'] = room(mix(d, (g / np.abs(g).max(), 0, .7), (crackle(d, 50, 7000, 13000, 1.2), 0, .25)), .8, IRL, 1.2)
    # чорна діра: усе затягує вниз, просторі й низькі голоси
    for i in range(2):
        d = 3.0; t = T(d); gl = 2 ** (-np.clip(t / d, 0, 1) ** 1.2 * (2.2 + .4 * i)); v = sum(a * np.sin(2 * np.pi * np.cumsum(f * gl * (1 + .006 * np.sin(2 * np.pi * (3 + j) * t))) / SR + 2.5 * np.sin(2 * np.pi * np.cumsum(f * gl * .5) / SR) * (1 - t / d)) for j, (f, a) in enumerate(((hz(69), .5), (hz(64), .4), (hz(57), .5)))); S[f'hole{i}'] = room(mix(d, (air(d, lambda t: 3600 * 2 ** (-t / d * 5.2), .7, .6) * (up(t / 1.5) * np.exp(-np.maximum(0, t - 1.6) * 2.2))[:, None], 0, .6), (v * up(t / .5) * np.exp(-t * .8), 0, .30), (spd(BD[0], .5), 1.5, .5)), .7, IRL, 1.3)
    d = 3.0; t = T(d); S['worm'] = room(mix(d, (air(d, lambda t: 220 * 2 ** (4.6 * t / d), .65, .4) * (np.sin(np.pi * (t / d) ** 1.5) ** 2 * (1 + .6 * np.sin(2 * np.pi * np.cumsum(4 + 16 * t / d) / SR)))[:, None], 0, .55), (sum(np.sin(2 * np.pi * np.cumsum(f * 2 ** (1.5 * (t / d) ** 2)) / SR) for f in (220, 331, 441)) * up(t / 1.) * np.exp(-np.maximum(0, t - 2.2) * 5), 0, .07)), .7, IRL, 1.2)
    # щит, балон, кнопка
    for i in range(2): d = .9; t = T(d); S[f'field{i}'] = room(mix(d, (np.sin(2 * np.pi * np.cumsum(140 + 260 * up(t / .3)) / SR + 3 * np.sin(2 * np.pi * (71 + 9 * i) * t)) * env(t, .05, 4.5), 0, .35), (air(d, lambda t: 800 + 3200 * up(t / .35), .5) * env(t, .12, 5)[:, None], 0, .3), (crackle(.5, 18, 5000, 12000, 1.4), 0, .4)), .5, IRM, .7)
    for i in range(3): d = .32; t = T(d); S[f'pop{i}'] = room(mix(d, (np.sin(2 * np.pi * np.cumsum((330 + 40 * i) * 2 ** (1.7 * up(t / .09))) / SR) * env(t, .003, 16), 0, .7), (knock(.02), 0, .3)), .4, IRM, .5)
    for i in range(3): S[f'tick{i}'] = room(mix(.12, (spd(knock(.05), 1.1 + .2 * i), 0, .8)), .18, IRS, .15)
    d = 2.6; t = T(d); S['burn'] = room(mix(d, (spd(BD[0], .8), 0, 1.), (air(d, lambda t: 250 + 2200 * up(t / .18) * np.exp(-t * .55), 1., .5) * (up(t / .05) * np.exp(-t * 1.15) * (1 + .5 * np.clip(filt(R.standard_normal(len(t)), 45, 'lowpass') * 14, -1, 1)))[:, None], 0, .8), (crackle(d, 130, 1200, 8000, 1.3), 0, .8)), .4, IRL, 1.1)      # двигун: займання, рев і тріск, як у справжньої ракети
    return S


LEVEL = dict(o=-24, fly=-24, near=-24, smash=-19, chip=-25, hit=-18, bloom=-18, boss=-17, roar=-20, bossdie=-14, zap=-20, thunder=-19, spark=-28, gust=-27, jet=-24, **{'pass': -23}, ice=-24, shimmer=-29, hole=-20, worm=-21, field=-25, pop=-26, tick=-30, burn=-17)


# ---------------------------------------------------------------- голоси місць: тихі, здалеку, не суцільні
def amb():
    S = {}; juno, cas, sun, devil, mars = (rec(n) for n in ('jupiter_juno', 'saturn_cassini', 'sun_soho', 'mars_devil', 'mars_wind')); cut = lambda x, a, d, r=1.: spd(x[int(a * SR):int((a + d * r) * SR)], r)
    hann = lambda n, p=1.: np.sin(np.pi * np.arange(n) / n) ** p
    def real(x, lo, hi, wet=.5, p=.8): x = filt(x, [lo, hi], 'bandpass', 1); n = len(x); y = np.stack([x, np.roll(x, int(.017 * SR))], 1) * hann(n, p)[:, None]; return room(y / rms(y) * .2, wet, IRL, 1.)
    for i, a in enumerate((27.5, 38.5, 44.)): S[f'jup{i}'] = real(cut(juno, a, 4.2), 180, 7000)
    for i, a in enumerate((3., 11., 20.)): S[f'sat{i}'] = real(cut(cas, a, 4.5), 180, 6000)
    for i, (x, a, r) in enumerate(((mars, 5.2, 2.2), (devil, 8.0, 2.0), (mars, 9.5, 1.8))): y = filt(cut(x, a, 2.6 if i == 1 else 2.9, r), 140, 'highpass'); S[f'mars{i}'] = real(np.tanh(y / rms(y) * 1.6), 260, 4000, .35)
    for i in range(2): y = cut(sun, .1, 2.0 - .2 * i, 2.4 + .5 * i); n = len(y); S[f'sun{i}'] = room(mix(3.2, (real(np.tile(y, 2)[:int(3 * SR)], 90, 2500, .2)[:int(3 * SR)], 0, 1.), (air(3., lambda t: 240 + 150 * np.sin(2 * np.pi * .7 * t + i), .8, .7) * hann(int(3 * SR), 1.5)[:, None], 0, .10), (crackle(3., 30, 900, 5000), 0, .12)), .3, IRL, .8)
    # свисти блискавок: радіохвилі, які плазма розтягує згори вниз (на Землі, Юпітері й Нептуні їх справді чули)
    for i in range(3):
        d = 2.6; t = T(d); o = np.zeros((len(t), 2))
        for j in range(3 + i): t0 = R.uniform(0, 1.2); D = R.uniform(28, 60); u = np.maximum(t - t0, .004); f = np.clip((D / u) ** 2 * .35, 350, 6500); o += pan(np.sin(2 * np.pi * np.cumsum(f) / SR) * (t > t0) * np.exp(-((u - .55) / .5) ** 2) * np.clip((6400 - f) / 2500, 0, 1), R.uniform(-.9, .9)) * R.uniform(.4, 1)
        S[f'whis{i}'] = room(mix(d, (o, 0, .2), (crackle(d, 16, 2500, 8000), 0, .25)), .6, IRL, 1.1)
    # далекі голоси порожнечі: скло й орган, що підпливають і тануть
    for i, (a, b) in enumerate(((62, 69), (57, 66), (64, 71))): d = 4.6; y = play('glass', [(0, 3.2, a, .7), (.9, 2.6, b, .6), (1.6, 2., a + 12, .4)], d, [(t, 11, 20 + 105 * math.sin(math.pi * min(1, t / 4.4)) ** 1.5) for t in np.arange(0, 4.5, .08)]); S[f'deep{i}'] = room(filt(y / np.abs(y).max(), 2400, 'lowpass', 1), 1.1, IRL, 1.4)
    for i in range(3): d = 2.8; t0 = np.sort(R.random(9 + 3 * i)) * 2.2; g = play('glock', [(float(t), .3, int(R.integers(94, 108)), float(R.uniform(.06, .4))) for t in t0], d); S[f'ring{i}'] = room(mix(d, (g / np.abs(g).max(), 0, .5), (debris(2.4, 16, .1, 0, 1., 0), 0, .32), (crackle(2.4, 26, 5000, 12000), 0, .25)), 1., IRL, 1.2)
    for i in range(2): d = 2.6; S[f'rock{i}'] = room(mix(d, (debris(d, 7 + 4 * i, 1., .5, 1., .2), 0, .9), (debris(1.2, 14, .4, 0, 1.4), .9, .3)), 1.2, IRL, 1.3)
    # радіозв'язок: сигнали «Аполлонів» 2525 і 2475 Гц та нерозбірливий голос крізь шум
    for i in range(3):
        d = 2.4; t = T(d); q = lambda f, a: np.sin(2 * np.pi * f * t) * (np.clip((t - a) / .004, 0, 1) * np.clip((a + .25 - t) / .004, 0, 1)); g = R.standard_normal(len(t)); sy = np.interp(t, np.linspace(0, d, 15), R.uniform(0, 1, 15) * (R.random(15) > .3)); pit = np.sign(np.sin(2 * np.pi * np.cumsum(118 + 22 * np.sin(2 * np.pi * .9 * t + i) + 14 * np.sin(2 * np.pi * 3.1 * t)) / SR)); f1 = np.interp(t, np.linspace(0, d, 13), R.uniform(380, 800, 13)); vo = filt(pit * .6 + g * .2, [450, 2300], 'bandpass') * sy * (.6 + .4 * np.sin(2 * np.pi * np.cumsum(f1 / 90) / SR)); act = (t > .35) & (t < 1.9); S[f'radio{i}'] = room(filt(np.tanh(vo * act * 1.5) * .5 + filt(g, [700, 2600], 'bandpass') * .05 * ((t > .25) & (t < 2.1)) + .16 * q(2525, .05) + .16 * q(2475, 2.05), [500, 2700], 'bandpass') * 1.0, .25, IRM, .5)
    # плазма за межею геліосфери: тони, які записав «Вояджер-1», повільно ростуть
    for i in range(2): d = 3.4; t = T(d); S[f'plas{i}'] = room(sum(pan(np.sin(2 * np.pi * np.cumsum(f * (1 + .10 * t / d + .004 * np.sin(2 * np.pi * (2.3 + j) * t))) / SR) * hann(len(t), 1.4), w) for j, (f, w) in enumerate(((620 + 90 * i, -.6), (627 + 90 * i, .6), (1240 + 180 * i, 0)))) * .12 + two(crackle(d, 20, 3000, 9000)) * .2, .9, IRL, 1.1)
    # пульсар: нейтронна зоря цокає рівно, як у записах радіотелескопів (Вела, 11 обертів за секунду, і повільний 0329+54)
    for i, per in enumerate((.714, .0893 * 2)): d = 2.9; o = np.zeros((int(d * SR), 2)); k = int(d / per); [o.__setitem__(slice(int(j * per * SR), int(j * per * SR) + 2600), pan(filt(R.standard_normal(2900), [300, 3200], 'bandpass')[300:] * np.exp(-np.arange(2600) / 420) * (.6 + .4 * R.random()), .5 * (-1) ** j)) for j in range(k) if int(j * per * SR) + 2600 < len(o)]; S[f'puls{i}'] = room(o * hann(len(o), .6)[:, None], .5, IRM, .6)
    return S


# ---------------------------------------------------------------- ноти для звуків гри: свій щипок (p) і свій дзвін (b) у кожного світу
INS = dict(t1=(('harp', 1.3), ('celesta', 1.7)), t2=(('kalimba', .9), ('dulcimer', 1.5)), t3=(('box', 1.3), ('vibra', 1.7)), t4=(('guitar', 1.1), ('tube', 1.8)))
PN, BN = range(57, 97, 5), range(69, 104, 5)


def ins(k):
    S = {}
    for c, (i, d), N, wet, ir in (('p', INS[k][0], PN, .30, IRM), ('b', INS[k][1], BN, .55, IRL)):
        for m in N: y = play(i, [(0, d * .9, m, .8)], d + .1); j = np.argmax(np.abs(y).max(1) > .02 * np.abs(y).max()); y = y[max(0, j - 60):]; y = y / np.abs(y).max(); z = y + np.roll(y[:, ::-1], int(.007 * SR), 0) * .35; z = filt(z, 3800, 'lowpass') if i == 'tube' else z + .35 * filt(z, 3000, 'highpass', 1); S[f'{c}{m}'] = room(z, wet, ir, .55)
    return S


def loud(y):
    """гучність на слух: найгучніші 60 мс, крива A, без низів, яких телефон не грає"""
    n = len(y); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1); A = 1.2589 * 12194 ** 2 * f ** 4 / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194 ** 2)); A *= f ** 2 / (f ** 2 + 190 ** 2); w = np.fft.irfft(np.fft.rfft(y, axis=0) * A[:, None], n, axis=0); k = int(.06 * SR); e = np.convolve((w ** 2).mean(1), np.ones(k) / k, 'valid'); return 10 * math.log10(e.max() + 1e-12)


def sheet(name, S, lev, rate, J):
    """усі звуки підряд в один файл; на 0,05 с — мітка, за нею гра звіряє зсув кодека"""
    mark = np.zeros((int(.35 * SR), 2)); mark[int(.05 * SR):int(.05 * SR) + 12] = .95; o = [mark]; pos = len(mark); tab = {}
    for n, y in S.items():
        i = n.rstrip('0123456789'); y = filt(y, 32, 'highpass'); M, D = y.sum(1, keepdims=True) / 2, (y[:, :1] - y[:, 1:]) / 2; D *= min(1, .85 * rms(M) / rms(D)); y = np.concatenate([M + D, M - D], 1); e = np.sqrt(np.convolve((y ** 2).mean(1), np.ones(882) / 882, 'same')); q = min(len(y), int(np.nonzero(e > e.max() * .006)[0][-1]) + 2000); y = y[:q]; f = min(q // 3, 9000); y[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5      # без зайвої тиші в кінці
        y = y * 10 ** ((lev(i) - loud(y)) / 20); pk = np.abs(y).max(); y = np.where(np.abs(y) > .6, np.sign(y) * (.6 + .36 * np.tanh((np.abs(y) - .6) / .36)), y); tab[n] = [round(pos / SR - .05, 4), round(len(y) / SR, 3)]; o += [y, np.zeros((int(.1 * SR), 2))]; pos += len(y) + int(.1 * SR)
        if 'v' in sys.argv: f = np.fft.rfftfreq(len(y), 1 / SR); q = np.abs(np.fft.rfft(y.mean(1))) ** 2; print(f'{n:9} {len(y) / SR:.2f} с  пік {pk:.2f}  центр {(f * q).sum() / q.sum():5.0f} Гц  нижче 200 {q[f < 200].sum() / q.sum() * 100:3.0f}%  вище 4к {q[f > 4000].sum() / q.sum() * 100:3.0f}%  ширина {rms(y[:, 0] - y[:, 1]) / rms(y.sum(1)):.2f}')
    x = np.concatenate(o); w = f'/tmp/gra_{name}.wav'; wavfile.write(w, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16)); subprocess.run([__import__('imageio_ffmpeg').get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', w, '-codec:a', 'libmp3lame', '-b:a', rate, os.path.join(OUT, name + '.mp3')], check=True); print(name, round(len(x) / SR, 1), 'с', len(S)); return tab


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != 'v'] or ['sfx', 'amb', 'ins']; p = os.path.join(OUT, 'snd.json'); J = json.load(open(p)); N = {}
    if 'sfx' in a: N['sfx'] = sheet('sfx', sfx(), lambda i: LEVEL[i], '96k', J)
    if 'amb' in a: N['amb'] = sheet('amb', amb(), lambda i: -27, '80k', J)
    if 'ins' in a: N['ins'] = {k: sheet('ins_' + k, ins(k), lambda i: -23 if i == 'p' else -24, '96k', J) for k in INS}; N['notes'] = dict(p=list(PN), b=list(BN), o=list(range(50, 86, 5)))
    J = json.load(open(p)); J.update(N); json.dump(J, open(p, 'w'))

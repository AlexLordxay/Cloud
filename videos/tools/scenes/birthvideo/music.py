# «Твій політ до народження» — власна музика, написана під це відео (синтез, без семплів і чужих мелодій) -> work/birthvideo/music.wav
# Фортепіано-колискова (ля мажор), серцебиття 66 уд./хв, струнні, арфа, далекий хор. Зорі над містом — хор і арфа; кульмінація — мить, коли засвічується вікно (65,35 с).
import math, os, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 44100; DUR = 76.0; TB = 65.35; N = int((DUR + 5) * SR); rng = np.random.default_rng(12); WK = 'work/birthvideo'; B = (TB - .44) / 18 / 4           # удар (≈66,5 уд./хв): 18 тактів до народження
dry, wet = np.zeros((N, 2)), np.zeros((N, 2)); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def filt(x, f, k, o=2): return sosfilt(butter(o, f, k, fs=SR, output='sos'), x, axis=0)
def put(y, t, g=1.0, pan=0.0, send=.4):
    i = int(t * SR); y = y[:max(0, N - i)]; a = (pan + 1) * math.pi / 4; s = np.stack([y * math.cos(a), y * math.sin(a)], 1) * g * 1.3; dry[i:i + len(y)] += s; wet[i:i + len(y)] += s * send
_c = {}
def piano(m, vel):
    """фетрове фортепіано: негармонійні обертони, три струни, м'який молоточок, стук механіки"""
    k = (m, round(vel, 1))
    if k in _c: return _c[k]
    f = hz(m); d = 7.5 * 2 ** (-(m - 48) / 22); n = int(min(8, d * 1.5 + 1) * SR); t = np.arange(n) / SR; y = np.zeros(n); Bq = 3.2e-4 * 2 ** ((m - 60) / 14); br = 1.15 + 1.1 * (1 - vel)
    for h in range(1, 15):
        fh = f * h * math.sqrt(1 + Bq * h * h)
        if fh > 9000: break
        a = math.exp(-br * (h - 1) ** .82 * .62) * (1 + .3 * math.sin(h * 2.3)) * abs(math.sin(math.pi * h * .127) + .12)
        for dt in (-.00028, 0, .00033): y += a * np.sin(2 * np.pi * fh * (1 + dt) * t + rng.uniform(0, 6.28)) * (.72 * np.exp(-t / (d * .22 / h ** .55)) + .28 * np.exp(-t / (d * .75 / h ** .4)))
    y *= np.clip(t / .006, 0, 1) ** 1.3; kn = filt(rng.standard_normal(n), [140, 900], 'bandpass') * np.exp(-t / .022) * .9; y = y / np.abs(y).max() + kn * .05; y *= np.clip((n / SR - t) / .4, 0, 1); _c[k] = y * vel; return _c[k]
def pno(m, t, vel, pan=None): put(piano(m, vel), t + rng.uniform(-.008, .010), .30, (m - 66) / 46 if pan is None else pan, .55)
def bow(m, t0, t1, g, pan, cut0=700, cut1=1500, at=1.6, rel=2.2):
    """струнна група: шість трохи розладнаних «скрипалів» із живим вібрато"""
    n = int((t1 - t0 + rel) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for q in range(6): vb = 4.7 + rng.uniform(-.5, .5); dp = np.clip(t / 1.6, 0, 1) * .0036; f = hz(m) * (1 + rng.normal(0, .0016)) * (1 + dp * np.sin(2 * np.pi * vb * t + rng.uniform(0, 6)) + .0012 * np.sin(2 * np.pi * .31 * t + q)); ph = np.cumsum(f) / SR + rng.random(); y += sum(np.sin(2 * np.pi * h * ph) / h ** 1.12 for h in range(1, min(14, int(7000 / hz(m)) + 2)))
    e = np.clip(t / at, 0, 1) ** 1.5 * np.clip((t1 - t0 + rel - t) / rel, 0, 1) ** 1.4; lo, hi = filt(y, cut0, 'lowpass'), filt(y, cut1, 'lowpass'); y = lo * (1 - e) + hi * e; put(y * e / 14, t0, g, pan, .8)
def choir(m, t0, t1, g, pan):
    n = int((t1 - t0 + 3) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for q in range(5): f = hz(m) * (1 + rng.normal(0, .003)) * (1 + .004 * np.sin(2 * np.pi * (4.6 + q * .17) * t + q)); ph = np.cumsum(f) / SR; y += sum(np.sin(2 * np.pi * h * ph + q) / h for h in range(1, 12))
    y = sum(filt(y, [c - w, c + w], 'bandpass') * a for c, w, a in ((620, 110, 1), (1080, 140, .5), (2650, 260, .10))) + filt(rng.standard_normal(n), [900, 3200], 'bandpass') * .10; e = np.clip(t / 2.4, 0, 1) ** 1.5 * np.clip((t1 - t0 + 3 - t) / 3, 0, 1) ** 1.5; put(y * e / 6, t0, g, pan, 1.3)
def harp(m, t, g, pan=0.0):
    f = hz(m); d = 2.6 * 2 ** (-(m - 60) / 26); n = int(d * 2 * SR); u = np.arange(n) / SR; y = sum(np.sin(2 * np.pi * f * h * u) * np.exp(-u * h ** .8 / d * 2.6) / h ** 1.5 * abs(math.sin(math.pi * h * .31)) for h in range(1, 9)); put(y * np.clip(u / .002, 0, 1), t, g, pan, .9)
def heart(t, g):
    for dt, a, f0 in ((0, 1, 58), (.235, .62, 50)): n = int(.42 * SR); u = np.arange(n) / SR; y = np.sin(2 * np.pi * (f0 * u + 9 * (1 - np.exp(-u * 22)) / 22 * 3)) * np.exp(-u / .085) * np.clip(u / .006, 0, 1); y += filt(rng.standard_normal(n), 130, 'lowpass') * np.exp(-u / .05) * 1.2; put(y, t + dt, g * a, 0, .12)
def swell(t0, t1, f0, g):      # подих повітря: тихий наростаючий шум перед великими моментами — ледь чутно
    n = int((t1 - t0) * SR); u = np.linspace(0, 1, n); y = filt(rng.standard_normal(n), [f0, f0 * 5], 'bandpass') * u ** 3 * np.clip((1 - u) / .02, 0, 1); put(y, t0, g, 0, .8)
# ---------------------------------------------------------------- партитура: такт 4 удари = 3,636 с; такт 14 починається о 50,9 c -> зсув, щоб сильна доля впала на 51,35
BAR = 4 * B; OFF = .44; SRC = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 6, 7, 8, 9, 12, 13, 14, 15, 16]      # такти: початок · проліт системою · планети · зорі над містом · тиша · світло
CH = {'A': (45, [57, 61, 64, 69]), 'E/G#': (44, [56, 59, 64, 68]), 'F#m': (42, [54, 57, 61, 66]), 'D': (38, [54, 57, 62, 66]), 'A/C#': (37, [57, 61, 64, 69]), 'Bm': (35, [54, 59, 62, 66]), 'E': (40, [56, 59, 64, 68]), 'Dadd9': (38, [57, 62, 64, 66]), 'Asus': (45, [57, 62, 64, 69])}
P = ['A', 'E/G#', 'F#m', 'D', 'A/C#', 'Bm', 'Dadd9', 'E', 'F#m', 'D', 'A/C#', 'Bm', 'Dadd9', 'E', 'A', 'D', 'A']
# мелодія-колискова: (доля такту, висота, гучність)
M = {0: [(0, 76, .5), (2, 73, .4), (3, 71, .35)], 1: [(0, 71, .45), (2, 68, .35)], 2: [(0, 69, .45), (1.5, 71, .35), (2, 73, .5)], 3: [(0, 74, .45), (2, 73, .4), (3, 69, .35)], 4: [(0, 76, .5), (1.5, 78, .4), (2, 76, .5), (3, 73, .4)], 5: [(0, 74, .5), (1.5, 73, .35), (2, 71, .45)], 6: [(0, 73, .5), (1, 74, .4), (2, 76, .5), (3, 78, .45)], 7: [(0, 80, .5), (2, 76, .45)],
     8: [(0, 81, .6), (1.5, 80, .4), (2, 78, .5), (3, 76, .45)], 9: [(0, 78, .55), (1.5, 76, .4), (2, 74, .5)], 10: [(0, 76, .55), (1, 73, .4), (2, 76, .5), (3, 81, .5)], 11: [(0, 78, .55), (1.5, 76, .4), (2, 74, .5)], 12: [(0, 73, .42), (2, 74, .38)], 13: [(0, 71, .36), (2.5, 73, .30)], 14: [(0, 76, .70), (2, 73, .5), (3, 76, .5)], 15: [(0, 78, .6), (1.5, 76, .45), (2, 74, .45), (3, 73, .4)], 16: [(0, 69, .55)]}
P = [P[k] for k in SRC]; M = {i: M[k] for i, k in enumerate(SRC)}
Q = [0, 1, 2, 2, 2, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 5, 3, 3, 4, 4, 4]
for i, nm in enumerate(P):
    t0 = OFF + i * BAR; b, c = CH[nm]; t1 = t0 + BAR; q = Q[i]; last = i == len(P) - 1; star = q == 5; q = 3 if star else q       # 0 початок · 1 політ · 2 розгортання · 5 зорі · 3 затишок перед народженням · 4 світло
    pat = {0: [(0, 0), (1, 2), (2, 1), (3, 2)], 1: [(k * .5, (0, 2, 1, 3, 2, 1, 3, 2)[k]) for k in range(8)], 2: [(k * .5, (0, 2, 1, 3, 2, 1, 3, 2)[k]) for k in range(8)], 3: [(0, 0), (1.5, 2), (3, 1)], 4: [(k * .5, (0, 1, 2, 3, 2, 3, 1, 2)[k]) for k in range(8)] if not last else [(0, 0), (.25, 1), (.5, 2), (.75, 3)]}[q]
    pno(b, t0, (.40, .46, .56, .34, .62)[q]); 
    if q in (1, 2, 4): pno(b + 12, t0 + 2 * B, .30)
    for k, v in pat: pno(c[v], t0 + k * B, (.26, .27, .33, .22, .34)[q] * (1.1 if k in (0, 2) else .92))
    for k, m, v in M[i]:
        pno(m, t0 + k * B, v * (.9 if q == 0 else 1)); 
        if q in (2, 4): pno(m - 12, t0 + k * B, v * .42)
    if q >= 1:
        g = (0, .050, .092, .034, .125)[q]; [bow(m, t0 - .25, t1, g, p, 500, (0, 1000, 1700, 800, 2300)[q]) for m, p in ((c[0], -.5), (c[1], .35), (c[2], -.15), (c[3], .55))]; bow(b, t0 - .1, t1, g * 1.25, .1, 300, 620)
    if q in (2, 4): [bow(m, t0 + k * B - .15, t0 + (k + 1.4) * B, (.034 if q == 2 else .055), -.35, 900, 2600, .45, .9) for k, m, v in M[i] if v >= .45]
    if i in (3, 4, 8, 10, 12) or star or q == 4: [choir(m, t0 - .3, t1, (.045 if star else .020 if q < 4 else .050), p) for m, p in ((c[1] + 12, -.4), (c[2] + 12, .4), (c[3] + 12, 0))]
    if i in (2, 4, 7, 9, 11, 13) : [harp(c[k % 4] + 12 * (1 + k // 4), t0 + 3 * B + k * .085, .050 + .004 * k, -.5 + k * .1) for k in range(9)]
[harp(m, TB + .055 * k, .075, -.7 + .095 * k) for k, m in enumerate([57, 61, 64, 69, 73, 76, 81, 85, 88, 93, 97, 100])]
[harp(c_ + 24, 54.55 + .16 * k + .02 * (k % 3), .034 + .010 * math.sin(k * 1.7), -.6 + .06 * k) for k, c_ in enumerate([54, 57, 62, 66, 69, 64, 69, 73, 66, 74, 69, 78, 73, 81, 76, 69, 74, 66])]      # зорі загораються одна за одною
[harp(m, TB + BAR * 2 + .10 * k, .045, -.4 + .1 * k) for k, m in enumerate([69, 73, 76, 81, 85, 88])]
t = .35       # серце: ледь чутне на початку, ближче — виразніше; після народження — спокійне й тихе
while t < 74: heart(t, float(np.interp(t, [0, 4, 36, 47, 54, 60, 64.6, 65.2, 67, 74], [.40, .22, .20, .40, .34, .62, .85, .25, .22, .08]))); t += B if t < 65 else B * 1.06
swell(62.6, 65.33, 260, .05); swell(16.3, 19.2, 300, .016); swell(53.0, 55.2, 420, .018)
# велика м'яка зала
L = int(4.6 * SR); u = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 5200, 'lowpass') * np.exp(-u / 1.05) * np.clip(u / .012, 0, 1) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); out = dry + np.stack([fftconvolve(filt(wet[:, k], 180, 'highpass'), ir[:, k])[:N] for k in (0, 1)], 1) * .85
out = filt(out, 26, 'highpass')[:int((DUR + 1) * SR)]; tt = np.arange(len(out)) / SR; out = out + filt(out, 1900, 'highpass') * .55; out *= np.interp(tt, [0, 14, 20, 50, 58, 64.8, 65.3, 76], [.95, .95, .86, .86, .84, .80, 1.16, 1.12])[:, None]; out *= (np.clip(tt / .25, 0, 1) * np.clip((DUR - tt) / 3.2, 0, 1) ** 1.2)[:, None]; out = np.tanh(out / np.abs(out).max() * 1.25) / math.tanh(1.25) * .86
wavfile.write(f'{WK}/music.wav', SR, (out * 32767).astype(np.int16)); r = lambda a, b: round(float(np.sqrt((out[int(a * SR):int(b * SR)] ** 2).mean())), 3); print('гучність по ділянках', [r(a, a + 4) for a in range(0, 76, 4)])

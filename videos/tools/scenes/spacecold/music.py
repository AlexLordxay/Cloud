# «Справжній холод у космосі» — власна музика (синтез, без семплів і чужих мелодій) -> work/spacecold/music.wav; sfx.wav — тихий вітер і бульбашки
# Орган і холодна арфа: ля мінор (холод) · повернення тепла — до мажор (60 с, фінал). Без барабанів, басового гудіння й різких вершин
import os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, '..', 'birthvideo', 'music.py')).read().split('# ----')[0]
src = src.replace('DUR = 66.7', 'DUR = 74.4').replace("WK = 'work/birthvideo'", "WK = 'work/spacecold'").replace('default_rng(12)', 'default_rng(27)'); exec(src)
def org(m, t0, d, g, pan=0.0, bright=.5, at=.18, rel=.7):
    """органна труба: м'який флейтовий регістр, легкий подих, без низів"""
    n = int((d + rel) * SR); u = np.arange(n) / SR; f = hz(m); y = np.zeros(n)
    for h, a in ((1, 1), (2, .42), (3, .20 * bright), (4, .24 * bright), (6, .09 * bright), (8, .07 * bright)):
        if f * h < 9000: y += a * np.sin(2 * np.pi * f * h * (1 + rng.normal(0, .0004)) * u + rng.uniform(0, 6.28))
    y += filt(rng.standard_normal(n), [f * .9, min(f * 4, 12000)], 'bandpass') * .035 * np.exp(-u / .12); e = np.clip(u / at, 0, 1) ** 1.3 * np.clip((d + rel - u) / rel, 0, 1) ** 1.5; put(y * e, t0, g, pan, .9)
BAR = 4.8; B = BAR / 8
CH = {'Am': [57, 64, 69, 72], 'F': [53, 60, 65, 69], 'C': [55, 60, 64, 72], 'G': [55, 62, 67, 71], 'Dm': [57, 62, 65, 69], 'E': [56, 59, 64, 71], 'Em': [55, 59, 64, 71], 'Cmaj': [60, 64, 67, 71], 'F9': [57, 60, 65, 67]}
P = ['Am', 'F', 'C', 'G', 'Am', 'F', 'Dm', 'E', 'Am', 'Em', 'F', 'E', 'C', 'G', 'F9', 'Cmaj']
V = [.80, .85, .95, .80, .70, .90, .95, .85, .55, .45, .55, .60, .95, 1.0, .80, .70]      # хвилі: гачок · хуртовина · тепло · замерзання · затишшя (подих) · пульт · повернення тепла · ніч
TOP = [76, 77, 79, 74, 76, 72, 74, 71, 76, 71, 72, 68, 79, 79, 77, 76]
for i, nm in enumerate(P):
    t0 = i * BAR + .02; c = CH[nm]; v = V[i]
    if t0 > DUR - .6: break
    for m, p in zip(c, (-.5, .4, -.2, .55)): org(m, max(.02, t0 - .15), BAR - .1, .030 * v, p, .35, .9 if i else .25, 1.5)
    fig = (0, 1, 2, 3, 1, 2, 0, 3)      # вісімки групами по три проти такту
    for k in range(8):
        if v < .5 and k % 2: continue
        q = c[fig[(k + 3 * i) % 8]] + 12; org(q, t0 + k * B, B * .9, .020 * v * (1.25 if (k + i * 8) % 3 == 0 else .85), -.35 + .1 * (k % 8), .55, .03, .45)
    org(TOP[i], t0 + .1, BAR * .8, .026 * v, .1, .25, .7, 1.4); i % 2 == 0 and harp(TOP[i] + 12, t0 + .05, .030 * v, .5); harp(c[2] + 24, t0 + 2.5 * B * 2, .020 * v, -.5)
for t0, n in ((.1, [69, 76, 81, 84, 88, 93]), (60.0, [60, 67, 72, 76, 79, 84, 88]), (67.3, [67, 72, 76, 79, 83, 88, 91])): [harp(m, t0 + .07 * k, .045, -.6 + .18 * k) for k, m in enumerate(n)]
L = int(4.8 * SR); u = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 5600, 'lowpass') * np.exp(-u / 1.3) * np.clip(u / .012, 0, 1) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); out = dry + np.stack([fftconvolve(filt(wet[:, k], 200, 'highpass'), ir[:, k])[:N] for k in (0, 1)], 1) * .9
out = filt(out, 110, 'highpass')[:int((DUR + 1) * SR)]; tt = np.arange(len(out)) / SR; out *= (np.clip(tt / .15, 0, 1) * np.clip((DUR - tt) / 3.0, 0, 1) ** 1.2)[:, None]; out = np.tanh(out / np.abs(out).max() * 1.2) / math.tanh(1.2) * .86; wavfile.write(f'{WK}/music.wav', SR, (out * 32767).astype(np.int16))
n = len(out); w = np.zeros((n, 2)); env = np.interp(tt, [12.3, 13.0, 18.2, 19.0, 27.6, 29.0, 35.0, 35.8], [0, 1, 1, 0, 0, .45, .45, 0])
for k in (0, 1): a = filt(rng.standard_normal(n), [260, 900], 'bandpass'); b = filt(rng.standard_normal(n), [700, 1900], 'bandpass'); g = .55 + .45 * np.sin(2 * np.pi * (.23 * tt + .1 * np.sin(tt * .7 + k))); w[:, k] = (a * g + b * .35 * g ** 2) * env * .20
for _ in range(70):
    t0 = rng.uniform(55.5, 57.8); f = rng.uniform(420, 1150); m = int(.09 * SR); q = np.arange(m) / SR; y = np.sin(2 * np.pi * (f * q + f * 2.2 * q * q)) * np.exp(-q / .018) * np.clip(q / .003, 0, 1) * rng.uniform(.03, .10); i = int(t0 * SR); p = rng.uniform(.25, .75); w[i:i + m, 0] += y * (1 - p); w[i:i + m, 1] += y * p
wavfile.write(f'{WK}/sfx.wav', SR, (np.clip(w, -1, 1) * 32767).astype(np.int16)); print('музика', [round(float(np.sqrt((out[int(a * SR):int((a + 4) * SR)] ** 2).mean())), 3) for a in range(0, 72, 5)])

# «Три Сонця на небі» — власна музика (синтез, без семплів і чужих мелодій) -> work/threesuns/music.wav; sfx.wav — тиша
# Соль мажор, такт 4,1 с: три Сонця · крижинки (12,3 с, арфа) · долоня · літопис (36,9 с, тихо) · Київ (41,0 с — сильна доля) · вечір · зима
import os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, '..', 'birthvideo', 'music.py')).read().split('# ----')[0]
src = src.replace('DUR = 66.7', 'DUR = 60.6').replace("WK = 'work/birthvideo'", "WK = 'work/threesuns'").replace('default_rng(12)', 'default_rng(63)'); exec(src)
BAR = 4.1; B = BAR / 4; T0 = .02
CH = {'G': (43, [59, 62, 67, 71]), 'D/F#': (42, [57, 62, 66, 69]), 'Em': (40, [59, 64, 67, 71]), 'C': (36, [60, 64, 67, 72]), 'Am': (45, [57, 60, 64, 69]), 'D': (38, [57, 62, 66, 69]), 'Cmaj': (36, [59, 64, 67, 71]), 'Em9': (40, [59, 62, 67, 71]), 'G8': (43, [62, 67, 71, 74]), 'Bm': (35, [59, 62, 66, 71])}
P = ['G', 'D/F#', 'Em', 'Cmaj', 'Am', 'Bm', 'C', 'G', 'D', 'Em9', 'Em', 'C', 'G', 'D', 'G8']; Q = [0, 1, 1, 3, 3, 2, 1, 1, 2, 3, 4, 1, 1, 5, 5]      # 0 подив · 1 рух · 2 підйом · 3 тихо, арфа · 4 кульмінація · 5 зимовий спокій
M = {0: [(1, 83, .42), (2, 79, .36), (3, 74, .32)], 1: [(0, 78, .42), (2, 74, .36)], 2: [(0, 76, .42), (1.5, 79, .36), (3, 83, .34)], 3: [(0, 83, .40), (2, 88, .30)], 4: [(0, 81, .34), (2, 76, .30)], 5: [(0, 78, .38), (2, 81, .36), (3, 83, .36)], 6: [(0, 84, .44), (2, 79, .36)], 7: [(0, 83, .42), (2, 79, .36)], 8: [(0, 81, .40), (2, 78, .36)], 9: [(0, 74, .30), (2, 71, .28)], 10: [(0, 83, .58), (1.5, 81, .42), (2, 79, .46), (3, 76, .38)], 11: [(0, 79, .44), (2, 76, .36)], 12: [(0, 78, .40), (2, 74, .34)], 13: [(0, 76, .36), (2, 74, .32)], 14: [(0, 79, .44), (2, 83, .30)]}
for i, nm in enumerate(P):
    t0 = T0 + i * BAR; b, c = CH[nm]; t1 = t0 + BAR; q = Q[i]
    if t0 > DUR - .4: break
    pat = {0: [(.5, 0), (1.5, 2)], 1: [(k * .5, (0, 2, 1, 3, 2, 3, 1, 2)[k]) for k in range(8)], 2: [(k * .5, (0, 1, 2, 3, 2, 3, 1, 2)[k]) for k in range(8)], 3: [(0, 0), (1.5, 2), (3, 1)], 4: [(k * .5, (0, 1, 2, 3, 2, 3, 1, 2)[k]) for k in range(8)], 5: [(0, 0), (1, 1), (2, 2), (3, 1)]}[q]
    pno(b, max(.02, t0), (.42, .34, .44, .30, .58, .36)[q]); q in (2, 4) and pno(b + 12, t0 + 2 * B, .24)
    for k, v in pat:
        if t0 + k * B < 0: continue
        if q in (1, 3): harp(c[v] + 12, t0 + k * B, .052 if k % 2 else .068, -.4 + .1 * v)
        else: pno(c[v], t0 + k * B, (.20, .2, .24, .18, .30, .20)[q])
    for k, m, v in M.get(i, []): pno(m, t0 + k * B, v); q == 4 and pno(m - 12, t0 + k * B, v * .35)
    g = (.070, .064, .084, .052, .118, .060)[q]; a0 = max(.02, t0 - .25); [bow(m, a0, t1, g, p, 460, (1300, 1200, 1700, 800, 2300, 1100)[q]) for m, p in ((c[0], -.5), (c[1], .35), (c[2], -.15), (c[3], .55))]; bow(b if b > 34 else b + 12, a0, t1, g * 1.2, .1, 260, 560)
    if q in (0, 4, 5): [choir(m, a0, t1, (.040 if q == 0 else .050 if q == 4 else .030), p) for m, p in ((c[1] + 12, -.4), (c[2] + 12, .4), (c[3] + 12, 0))]
for t0, n in ((.25, [67, 71, 74, 79, 83, 86, 91, 95]), (41.05, [64, 67, 71, 76, 79, 83, 88, 91, 95])): [harp(m, t0 + .055 * k, .055, -.7 + .12 * k) for k, m in enumerate(n)]
[harp((79, 83, 86, 88, 91, 95, 86, 83)[k % 8] + 0 * k, 12.4 + .36 * k, .020, -.8 + .07 * (k * 5 % 23)) for k in range(34)]; swell(38.8, 40.95, 300, .014); swell(5.0, 6.0, 300, .008)
L = int(4.6 * SR); u = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 5200, 'lowpass') * np.exp(-u / 1.15) * np.clip(u / .012, 0, 1) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); out = dry + np.stack([fftconvolve(filt(wet[:, k], 180, 'highpass'), ir[:, k])[:N] for k in (0, 1)], 1) * .95
out = filt(out, 26, 'highpass')[:int((DUR + 1) * SR)]; tt = np.arange(len(out)) / SR; out = out + filt(out, 1900, 'highpass') * .45; out *= np.interp(tt, [0, 5, 12, 20, 25, 36, 40, 42, 47, 53, 57, 60.6], [1.15, 1.0, .92, .92, .95, .92, .85, 1.02, .92, .95, 1.1, 1.15])[:, None]; out *= (np.clip(tt / .2, 0, 1) * np.clip((DUR - tt) / 2.6, 0, 1) ** 1.2)[:, None]; out = np.tanh(out / np.abs(out).max() * 1.25) / math.tanh(1.25) * .86; wavfile.write(f'{WK}/music.wav', SR, (out * 32767).astype(np.int16))
w = np.zeros((len(out), 2)); wavfile.write(f'{WK}/sfx.wav', SR, w.astype(np.int16))
print('музика', [round(float(np.sqrt((out[int(a * SR):int((a + 4) * SR)] ** 2).mean())), 3) for a in range(0, 58, 6)])

# «Зоря твого дня народження» — власна музика (синтез, без семплів і чужих мелодій) -> work/birthstar/music.wav; sfx.wav — тиша
# Ре мажор, такт 3,72 с: зоря · шлях світла · Земля · п'ять зір · Сонце (33,5 с — сильна доля, світанок) · зимове небо
import os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, '..', 'birthvideo', 'music.py')).read().split('# ----')[0]
src = src.replace('DUR = 66.7', 'DUR = 45.4').replace("WK = 'work/birthvideo'", "WK = 'work/birthstar'").replace('default_rng(12)', 'default_rng(52)'); exec(src)
BAR = 3.72; B = BAR / 4; T0 = .04
CH = {'D': (38, [57, 62, 66, 69]), 'Bm': (35, [59, 62, 66, 71]), 'G': (43, [59, 62, 67, 71]), 'A': (45, [57, 61, 64, 69]), 'F#m': (42, [57, 61, 66, 69]), 'D/F#': (42, [57, 62, 66, 69]), 'Em7': (40, [59, 62, 64, 67]), 'Asus': (33, [57, 62, 64, 69]), 'D8': (38, [62, 66, 69, 74])}
P = ['D', 'Bm', 'G', 'A', 'Bm', 'F#m', 'G', 'D/F#', 'Em7', 'D8', 'G', 'Asus', 'D']; Q = [0, 1, 2, 1, 1, 3, 3, 1, 2, 4, 5, 5, 5]      # 0 подив · 1 рух · 2 підйом · 3 тихіше · 4 світанок · 5 зимове небо
M = {0: [(1, 81, .42), (2, 78, .36), (3, 74, .32)], 1: [(0, 74, .44), (2, 78, .38)], 2: [(0, 79, .42), (1.5, 78, .34), (3, 74, .32)], 3: [(0, 76, .42), (2, 73, .34)], 4: [(0, 78, .42), (2, 81, .40)], 5: [(0, 73, .34), (2, 69, .30)], 6: [(0, 74, .34), (2, 71, .30)], 7: [(0, 81, .44), (2, 78, .38)], 8: [(0, 79, .42), (1.5, 76, .36), (3, 74, .34)], 9: [(0, 81, .60), (1.5, 86, .42), (2, 81, .46), (3, 78, .36)], 10: [(0, 83, .42), (2, 79, .36)], 11: [(0, 76, .38), (2, 74, .32)], 12: [(0, 78, .42), (2, 81, .30)]}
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
for t0, n in ((.30, [62, 66, 69, 74, 78, 81, 86, 90]), (33.55, [62, 66, 69, 74, 78, 81, 86, 90, 93])): [harp(m, t0 + .055 * k, .055, -.7 + .12 * k) for k, m in enumerate(n)]
[harp((62, 66, 69, 71, 74, 78, 81, 83)[k % 8] + 12 * (k // 8), 4.1 + .17 * k, .024, -.8 + .07 * k) for k in range(23)]; swell(7.4, 9.3, 300, .012); swell(31.4, 33.45, 300, .014)
L = int(4.6 * SR); u = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 5200, 'lowpass') * np.exp(-u / 1.15) * np.clip(u / .012, 0, 1) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); out = dry + np.stack([fftconvolve(filt(wet[:, k], 180, 'highpass'), ir[:, k])[:N] for k in (0, 1)], 1) * .95
out = filt(out, 26, 'highpass')[:int((DUR + 1) * SR)]; tt = np.arange(len(out)) / SR; out = out + filt(out, 1900, 'highpass') * .45; out *= np.interp(tt, [0, 4, 11, 15, 26, 31, 34, 37, 41.5, 45.4], [1.15, 1.0, .92, .92, .92, .95, 1.02, .95, 1.08, 1.15])[:, None]; out *= (np.clip(tt / .2, 0, 1) * np.clip((DUR - tt) / 2.6, 0, 1) ** 1.2)[:, None]; out = np.tanh(out / np.abs(out).max() * 1.25) / math.tanh(1.25) * .86; wavfile.write(f'{WK}/music.wav', SR, (out * 32767).astype(np.int16))
w = np.zeros((len(out), 2)); wavfile.write(f'{WK}/sfx.wav', SR, w.astype(np.int16))
print('музика', [round(float(np.sqrt((out[int(a * SR):int((a + 4) * SR)] ** 2).mean())), 3) for a in range(0, 42, 6)])

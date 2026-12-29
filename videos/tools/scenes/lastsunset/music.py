# «Останній захід» — власна музика (синтез, без семплів і чужих мелодій) -> work/lastsunset/music.wav, вітер -> sfx.wav. Інструменти — з «Твого польоту до народження»
# Ре мажор, 84 уд./хв: такт = одне місто (сильна доля — на імені); на світанку — хор і повні струнні; наприкінці лишаються фортепіано й арфа
import os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, '..', 'birthvideo', 'music.py')).read().split('# ----')[0]
src = src.replace('DUR = 66.7', 'DUR = 49.5').replace("WK = 'work/birthvideo'", "WK = 'work/lastsunset'").replace('default_rng(12)', 'default_rng(31)'); exec(src)
BAR = 2.86; B = BAR / 4; T0 = 16.05 - 6 * BAR
CH = {'D': (38, [57, 62, 66, 69]), 'Bm': (35, [59, 62, 66, 71]), 'G': (31, [59, 62, 67, 71]), 'A': (33, [57, 61, 64, 69]), 'A/C#': (37, [57, 61, 64, 69]), 'F#m': (42, [57, 61, 66, 69]), 'D/F#': (42, [57, 62, 66, 69]), 'Em': (40, [59, 64, 67, 71]), 'Asus': (33, [57, 62, 64, 69]), 'Gadd': (43, [59, 62, 69, 71])}
P = ['D', 'D', 'Bm', 'G', 'A', 'Bm', 'D', 'A/C#', 'Bm', 'F#m', 'G', 'D/F#', 'Em', 'Asus', 'D', 'Gadd', 'D/F#', 'G', 'D']
Q = [0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 3, 4, 4, 5, 5, 5]      # 0 Сонце за горою · 1 космос · 2 міста · 3 затихання · 4 світанок · 5 запитання
M = {1: [(0, 78, .50), (1.5, 76, .36), (2, 74, .42)], 2: [(0, 73, .40), (2, 71, .34)], 3: [(0, 74, .44), (2, 79, .42)], 4: [(0, 76, .42), (2, 73, .34)], 5: [(0, 74, .46), (1.5, 78, .40), (2, 81, .44)], 6: [(0, 78, .52), (2, 74, .38)], 7: [(0, 76, .48), (2, 73, .36)], 8: [(0, 74, .48), (2, 78, .40)], 9: [(0, 73, .46), (2, 69, .36)], 10: [(0, 71, .44), (1.5, 74, .36), (2, 79, .46)], 11: [(0, 78, .50), (2, 74, .38)], 12: [(0, 76, .46), (2, 71, .32)], 13: [(0, 74, .34), (2, 73, .26)],
     14: [(0, 86, .58), (1.5, 85, .42), (2, 81, .46)], 15: [(0, 83, .54), (1.5, 81, .42), (2, 78, .44)], 16: [(0, 81, .44), (2, 78, .34)], 17: [(0, 79, .36), (2, 74, .28)], 18: [(0, 78, .40)]}
for i, nm in enumerate(P):
    t0 = T0 + i * BAR; b, c = CH[nm]; t1 = t0 + BAR; q = Q[i]; a0 = max(t0, .02)
    if t0 > DUR - .4: break
    pat = {0: [(0, 0), (2, 2)], 1: [(k * .5, (0, 2, 1, 3, 2, 3, 1, 2)[k]) for k in range(8)], 2: [(k * .5, (0, 1, 2, 3, 2, 3, 1, 2)[k]) for k in range(8)], 3: [(0, 0), (1.5, 2)], 4: [(k * .5, (0, 1, 2, 3, 2, 3, 1, 2)[k]) for k in range(8)], 5: [(0, 0), (1.5, 1), (2.5, 2)]}[q]
    if t0 >= 0:
        pno(b, t0, (.34, .32, .44, .30, .52, .30)[q]); q in (2, 4) and pno(b + 12, t0 + 2 * B, .24)
        for k, v in pat:
            if q == 1: harp(c[v] + 12, t0 + k * B, .056 if k % 2 else .072, -.4 + .1 * v)
            else: pno(c[v], t0 + k * B, (.20, .2, .24, .18, .30, .20)[q])
    for k, m, v in M.get(i, []):
        if t0 + k * B > 0: pno(m, t0 + k * B, v); q in (2, 4) and pno(m - 12, t0 + k * B, v * .35)
    g = (.062, .066, .080, .048, .118, .050)[q]; [bow(m, a0 - (.25 if a0 > .3 else 0), t1, g, p, 460, (1100, 1100, 1500, 800, 2300, 1000)[q]) for m, p in ((c[0], -.5), (c[1], .35), (c[2], -.15), (c[3], .55))]; bow(b if b > 34 else b + 12, max(0, a0 - .1), t1, g * 1.2, .1, 260, 560)
    if q in (4, 5) or i in (0, 1): [choir(m, max(0, t0 - .3), t1, (.050 if q == 4 else .030), p) for m, p in ((c[1] + 12, -.4), (c[2] + 12, .4), (c[3] + 12, 0))]
for i in range(6, 13): c = CH[P[i]][1]; [harp(m + 12 * (1 + (k > 3)), T0 + i * BAR + .06 * k + .55, .040, -.5 + .12 * k) for k, m in enumerate((c + c)[:7])]      # міста засвічуються — розсип арфи
[harp(m, T0 + 14 * BAR + .055 * k, .060, -.7 + .1 * k) for k, m in enumerate([62, 66, 69, 74, 78, 81, 86, 90, 93, 98])]; swell(36.6, 38.9, 300, .016)
L = int(4.6 * SR); u = np.arange(L) / SR; ir = np.stack([filt(rng.standard_normal(L), 5200, 'lowpass') * np.exp(-u / 1.15) * np.clip(u / .012, 0, 1) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); out = dry + np.stack([fftconvolve(filt(wet[:, k], 180, 'highpass'), ir[:, k])[:N] for k in (0, 1)], 1) * .95
out = filt(out, 26, 'highpass')[:int((DUR + 1) * SR)]; tt = np.arange(len(out)) / SR; out = out + filt(out, 1900, 'highpass') * .45; out *= np.interp(tt, [0, 6, 10, 16, 34, 37, 39, 42, 45, 49.5], [1.15, 1.05, 1.05, .95, .95, .90, 1.0, .95, 1.05, 1.1])[:, None]; out *= (np.clip(tt / .25, 0, 1) * np.clip((DUR - tt) / 2.4, 0, 1) ** 1.2)[:, None]; out = np.tanh(out / np.abs(out).max() * 1.25) / math.tanh(1.25) * .86
wavfile.write(f'{WK}/music.wav', SR, (out * 32767).astype(np.int16))
w = np.zeros((len(out), 2))      # вітер на вершині — ледь чутний
for k in (0, 1): a = filt(rng.standard_normal(len(out)), [140, 620], 'bandpass'); w[:, k] = a / np.abs(a).max() * np.interp(tt, np.arange(0, 60, 1.3), rng.uniform(.35, 1, 47))
w *= (.11 * np.interp(tt, [0, .3, 5.0, 6.0, 40.2, 41.4, 46, 48.5], [.9, 1, .9, 0, 0, .9, .8, 0]))[:, None]; wavfile.write(f'{WK}/sfx.wav', SR, (w * 32767).astype(np.int16)); print('музика', [round(float(np.sqrt((out[int(a * SR):int((a + 4) * SR)] ** 2).mean())), 3) for a in range(0, 48, 6)])

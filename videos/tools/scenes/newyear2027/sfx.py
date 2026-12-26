# «Небо новорічної ночі»: лише тихий зимовий вітер у сценах на снігу і далекий бій годинника опівночі (синтез) -> sfx.wav, music.wav
import json, os, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, '..', '..', 'work', 'newyear2027'); SR = 44100; DUR = json.load(open(os.path.join(HERE, 'scene.json')))['duration']; N = int((DUR + 1) * SR); t = np.arange(N) / SR; rng = np.random.default_rng(4); out = np.zeros((N, 2))
def filt(x, f, kind, o=2): return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)
for ch in range(2):
    w = filt(rng.standard_normal(N), [140, 620], 'bandpass'); w /= np.abs(w).max(); sl = np.interp(t, np.arange(0, DUR + 3, 1.7), rng.uniform(.35, 1, len(np.arange(0, DUR + 3, 1.7)))); out[:, ch] += w * sl * .055 * np.interp(t, [0, 1, 11, 13.5, 42, 43, 45, 46.5, 50, 51, 67, 74, 77], [.6, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 0])
def toll(t0, g):
    n = int(5 * SR); u = np.arange(n) / SR; y = sum(a * np.sin(2 * np.pi * 196 * r * u + r) * np.exp(-u / d) for r, a, d in ((.5, .35, 2.6), (1, 1, 1.9), (1.19, .45, 1.5), (1.5, .3, 1.1), (2, .5, .9), (2.67, .22, .5), (3.02, .15, .35))); y = filt(y * np.clip(u / .004, 0, 1), 1500, 'lowpass'); y /= np.abs(y).max(); i = int(t0 * SR); out[i:i + n] += (y * g)[:len(out) - i, None]
toll(10.05, .085); toll(12.1, .055)
d = out.copy()
for dl, g in ((.083, .30), (.151, .26), (.262, .2), (.41, .15), (.63, .1)): k = int(dl * SR); out[k:] += filt(d[:-k, ::-1].T, 1800, 'lowpass').T * g
wavfile.write(WORK + '/sfx.wav', SR, (np.clip(out, -1, 1) * 32767).astype(np.int16)); sr, m = wavfile.read(WORK + '/audio.wav'); m = m.astype(np.float64); q = np.arange(len(m)) / sr; wavfile.write(WORK + '/music.wav', sr, np.clip(m * np.interp(q, [0, 38, 41, 72.5, 73.5], [1.05, 1, 1.1, 1, 1.2])[:, None], -32768, 32767).astype(np.int16)); print('sfx', np.abs(out).max())

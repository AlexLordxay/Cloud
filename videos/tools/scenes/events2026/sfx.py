# «2026-й у небі» — звуки, синтезовані з шуму й синусоїд (без ШІ) -> work/events2026/sfx.wav, music.wav (після audio.js)
import json, os
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); WORK = os.path.join(TOOLS, 'work', 'events2026')
SR = 44100; DUR = json.load(open(os.path.join(HERE, 'scene.json')))['duration']; N = int((DUR + 1) * SR)
rng = np.random.default_rng(11); out = np.zeros((N, 2)); tt = np.arange(N) / SR
def filt(x, f, kind, o=2): return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)
def noise(n): return rng.standard_normal(n)
def bump(t, a, p, b, k=2.0):
    """0 at a, 1 at p, 0 at b"""
    u = np.where(t < p, (t - a) / (p - a), (b - t) / (b - p)); return np.clip(u, 0, 1) ** k
def sweep(n, f, q=0.55):
    """noise through a band whose centre follows f(n): a crossfade of fixed bands"""
    x = noise(n); fs = np.geomspace(60, 9000, 22); y = np.zeros(n); lf = np.log(f)
    for c in fs:
        w = np.exp(-((lf - np.log(c)) / q) ** 2)
        if w.max() > 0.01: y += filt(x, [c * 0.84, min(c * 1.19, 20000)], 'bandpass') * w
    return y
def put(y, t0, g, pan=None):
    """pan: -1…1 (array or number)"""
    i = int(t0 * SR); n = min(len(y), N - i); p = 0.0 if pan is None else pan; p = np.broadcast_to(p, (len(y),))[:n]; a = (p + 1) * np.pi / 4
    out[i:i + n, 0] += y[:n] * g * np.cos(a) * 1.4; out[i:i + n, 1] += y[:n] * g * np.sin(a) * 1.4
def whoosh(t0, tp, t1, f0, fp, f1, g, p0=-0.5, p1=0.5, low=0.5, k=2.0):
    n = int((t1 - t0) * SR); t = t0 + np.arange(n) / SR
    f = np.where(t < tp, f0 * (fp / f0) ** np.clip((t - t0) / (tp - t0), 0, 1) ** 1.6, fp * (f1 / fp) ** np.clip((t - tp) / (t1 - tp), 0, 1) ** 0.7)
    e = bump(t, t0, tp, t1, k); y = sweep(n, f) * e
    y = y / (np.abs(y).max() + 1e-9); r = filt(noise(n), 90, 'lowpass') * e; r = r / (np.abs(r).max() + 1e-9)
    put(y + r * low * 0.7, t0, g * 0.62, np.interp(t, [t0, tp, t1], [p0, 0, p1]))
def bell(t0, notes, g, d=3.2):
    n = int((d + 1) * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for i, f in enumerate(notes):
        dl = i * 0.055
        for h, a, q in ((1, 1, 1), (2.0, 0.35, 0.6), (3.01, 0.14, 0.35), (5.4, 0.05, 0.2)):
            y += a * np.sin(2 * np.pi * f * h * np.maximum(t - dl, 0)) * np.exp(-np.maximum(t - dl, 0) / (d * 0.32 * q)) * np.clip((t - dl) / 0.012, 0, 1)
    y /= np.abs(y).max(); put(y, t0, g, -0.2); put(np.roll(y, int(0.013 * SR)), t0, g * 0.8, 0.35)
def sub(t0, t1, f0, f1, g):
    n = int((t1 - t0) * SR); u = np.arange(n) / n; f = f0 * (f1 / f0) ** u
    put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) ** 1.5, t0, g)

# полярне сяйво: повільний подих
whoosh(0.0, 1.6, 5.4, 120, 620, 130, 0.30, -0.5, 0.5, low=0.8, k=1.4); bell(0.25, [392.0, 587.33, 783.99], 0.12, 4.0)
# перехід до кожної події
for c in (5.75, 13.85, 21.45, 38.4, 45.8, 53.0, 61.8): whoosh(c - .75, c + .02, c + 1.0, 170, 1700, 190, 0.26, -0.6, 0.6, low=0.55, k=2.2)
for c in (9.75, 17.45, 32.6, 35.3, 50.0, 57.7): whoosh(c - .5, c, c + .9, 140, 700, 130, 0.11, 0.4, -0.4, low=0.6, k=1.6)
bell(18.0, [523.25, 783.99, 1046.5], 0.15, 3.6); sub(21.6, 27.6, 46, 36, 0.06)
# старти ракет: гуркіт із тріском
def rocket(t0, t1, g):
    n = int((t1 - t0) * SR); u = np.arange(n) / SR; T_ = t1 - t0
    r = filt(noise(n), 170, 'lowpass', 3); r /= np.abs(r).max(); m = filt(noise(n), [250, 1500], 'bandpass'); m /= np.abs(m).max()
    k = np.clip(filt(np.abs(noise(n)) ** 6, 14, 'lowpass'), 0, None); k /= k.max()
    y = (r + .30 * m * (.35 + .65 * k)) * np.clip(u / .35, 0, 1) * np.clip((T_ - u) / 1.3, 0, 1); put(y / np.abs(y).max(), t0, g, 0.0)
whoosh(27.7, 28.45, 29.6, 170, 1300, 190, 0.22, -0.6, 0.6); rocket(28.25, 33.3, 0.27); rocket(55.6, 58.3, 0.16)
# Венера й Юпітер, корона, «діамантове кільце», Земля-цятка, повня
bell(39.0, [783.99, 1174.66], 0.11, 3.0); bell(43.45, [659.25, 987.77, 1318.5], 0.12, 3.4); sub(45.9, 52.6, 40, 56, 0.075)
whoosh(51.4, 52.2, 53.3, 400, 3200, 500, 0.13, 0.0, 0.5, low=0.2); bell(52.05, [1046.5, 1568.0, 2093.0], 0.10, 2.6)
bell(59.2, [1046.5, 1318.5], 0.08, 3.5); sub(57.8, 61.6, 50, 34, 0.07); bell(62.1, [392.0, 523.25, 659.25, 783.99], 0.14, 4.2)
def tick(t0, f, g):   # рамка переходить на наступне фото
    n = int(.22 * SR); u = np.arange(n) / SR; y = np.sin(2 * np.pi * f * u) * np.exp(-u * 34) + .45 * filt(noise(n), [2500, 6500], 'bandpass') * np.exp(-u * 160); put(y / np.abs(y).max() * np.clip(u / .001, 0, 1), t0, g)
for k in range(8): tick(67.75 + .36 * k, 660 * 2 ** ((0, 2, 4, 7, 9, 12, 14, 16)[k] / 12), 0.12)
whoosh(66.3, 67.02, 68.0, 170, 1500, 190, 0.22, -0.5, 0.5); bell(71.25, [523.25, 659.25, 783.99, 1046.5], 0.14, 4.0)
# a big, soft room
d = out.copy()
for dl, g in ((0.071, 0.26), (0.113, 0.22), (0.197, 0.17), (0.311, 0.12), (0.467, 0.08)):
    k = int(dl * SR); out[k:] += filt(d[:-k, ::-1].T, 3800, 'lowpass').T * g
out = filt(out.T, 28, 'highpass').T
wavfile.write(os.path.join(WORK, 'sfx.wav'), SR, (np.clip(out * 0.9, -1, 1) * 32767).astype(np.int16)); print('sfx peak %.2f' % np.abs(out).max())
# музика тихіша під стартом ракети, повніша наприкінці
sr, m = wavfile.read(os.path.join(WORK, 'audio.wav')); m = m.astype(np.float64); t = np.arange(len(m)) / sr
g = np.interp(t, [0, 28, 29, 32.5, 34, 57.5, 58.5, 61.5, 62.5, 80], [1, 1, .75, .75, 1, 1, .7, .7, 1.1, 1.1]); wavfile.write(os.path.join(WORK, 'music.wav'), sr, (np.clip(m * g[:, None], -32768, 32767)).astype(np.int16))

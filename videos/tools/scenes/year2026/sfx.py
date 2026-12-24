# «Скільки ми пролетіли за 2026 рік» — sound effects synthesised from noise and sines (no AI), laid on the timeline
# -> work/year2026/sfx.wav; and the music with a hush over the empty place -> work/year2026/music.wav
#   python3 sfx.py   (after audio.js)
import json, os
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); WORK = os.path.join(TOOLS, 'work', 'year2026')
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

# the Earth flies past
whoosh(0.0, 3.0, 6.6, 110, 900, 140, 0.50, -0.7, 0.7, low=0.9, k=1.7); sub(1.4, 4.8, 62, 34, 0.075)
# the thread winds faster and faster: a soft purr that rises
n = int(4.9 * SR); t = np.arange(n) / SR; ph = np.cumsum(2.0 * np.exp(t * 0.62)) / SR
y = sweep(n, 500 * np.exp(t * 0.42), 0.4) * (0.55 + 0.45 * np.sin(2 * np.pi * ph)) * (t / 4.9) ** 1.6 * np.clip((4.9 - t) / 0.25, 0, 1)
put(y / np.abs(y).max(), 10.9, 0.13, 0.5 * np.sin(2 * np.pi * ph * 0.5))
# to the Moon
whoosh(15.8, 17.5, 19.0, 180, 2100, 260, 0.34, 0.5, -0.4, low=0.5); sub(17.7, 19.2, 48, 36, 0.09)
# round the Sun: a low breath, and the circle closes
whoosh(19.6, 22.6, 27.6, 90, 380, 120, 0.15, -0.6, 0.6, low=0.8, k=1.3); bell(28.28, [523.25, 659.25, 783.99, 1046.5], 0.17)
# out of the Solar System, out of the disc
whoosh(28.7, 31.4, 34.4, 80, 1500, 130, 0.36, -0.3, 0.3, low=0.9, k=1.8); sub(30.6, 34.2, 38, 58, 0.075)
bell(38.62, [392.0, 587.33, 783.99, 1174.66], 0.16)
# among the galaxies; then the planets fly by
whoosh(39.2, 41.6, 44.2, 70, 300, 110, 0.13, 0.4, -0.4, low=1.0, k=1.2); whoosh(43.6, 44.6, 47.4, 200, 1500, 200, 0.20, -0.6, 0.5, low=0.5)
# the Earth leaves; what stays is almost silence
whoosh(51.9, 53.25, 54.9, 140, 1300, 90, 0.42, -0.2, 0.9, low=1.0, k=2.2); sub(53.2, 57.4, 44, 38, 0.06)
# the sunrise
n = int(5.4 * SR); t = np.arange(n) / SR; y = np.zeros(n)
for f, a in ((130.81, 1), (196.0, 0.8), (261.63, 0.6), (392.0, 0.4), (523.25, 0.3), (659.25, 0.22)): y += a * (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.003 * t + 1.1) * 0.7)
y *= np.clip(t / 1.7, 0, 1) ** 2 * np.clip((5.4 - t) / 3.2, 0, 1) ** 1.2; put(filt(y, 2200, 'lowpass') / np.abs(y).max(), 57.7, 0.16)
bell(59.05, [523.25, 783.99, 1046.5, 1318.5], 0.13, 4.0)
# a big, soft room
d = out.copy()
for dl, g in ((0.071, 0.26), (0.113, 0.22), (0.197, 0.17), (0.311, 0.12), (0.467, 0.08)):
    k = int(dl * SR); out[k:] += filt(d[:-k, ::-1].T, 3800, 'lowpass').T * g
out = filt(out.T, 28, 'highpass').T
wavfile.write(os.path.join(WORK, 'sfx.wav'), SR, (np.clip(out * 0.9, -1, 1) * 32767).astype(np.int16)); print('sfx peak %.2f' % np.abs(out).max())
# the music: a hush over the empty place, back with the Sun
sr, m = wavfile.read(os.path.join(WORK, 'audio.wav')); m = m.astype(np.float64); t = np.arange(len(m)) / sr
g = np.interp(t, [0, 52.7, 53.9, 57.2, 58.9, 70], [1, 1, 0.16, 0.16, 1.12, 1.12]); wavfile.write(os.path.join(WORK, 'music.wav'), sr, (np.clip(m * g[:, None], -32768, 32767)).astype(np.int16))

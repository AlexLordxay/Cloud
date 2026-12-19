# «Колядка» — the sound under the carol, made here (no samples): a quiet winter wind (filtered noise with slow gusts
# and a faint whistle), boots crunching in deep powder in step with the walk of the first shot, and later the hush of
# the sea. Then mixed with the song: song_raw.mp3 at full level, the rest low under it.
#   python3 scenes/koliadka/sound.py [duration]   -> work/koliadka/sfx.wav, work/koliadka/mix.wav
import os, sys, subprocess
import numpy as np
from scipy.signal import butter, sosfilt
import imageio_ffmpeg
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'koliadka'); os.makedirs(WK, exist_ok=True)
SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 84.0
FF = imageio_ffmpeg.get_ffmpeg_exe()
rng = np.random.default_rng(7)
n = int(DUR * SR); t = np.arange(n) / SR

def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, order=2): return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)
def smoothstep(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

def wind():
    out = np.zeros((n, 2))
    for ch in range(2):
        w = rng.standard_normal(n)
        body = lp(w, 520, 2) * .9 + bp(w, 150, 900, 1) * .4
        gust = .55 + .45 * np.sin(2 * np.pi * (.07 + .02 * ch) * t + ch) * np.sin(2 * np.pi * .023 * t + .5 * ch) + .15 * lp(rng.standard_normal(n), 1.5, 1) * 40
        whistle = bp(rng.standard_normal(n), 1050 + 120 * ch, 1250 + 120 * ch, 2) * (.25 + .75 * smoothstep(.75, 1.1, gust))
        out[:, ch] = body * np.clip(gust, .15, 1.4) + whistle * .5
    return out / np.max(np.abs(out)) * .9

def crunch(len_s=.26):
    m = int(len_s * SR); y = np.zeros(m)
    # many tiny breaking crystals: a Poisson rain of clicks under an envelope (heel, then the roll to the toe)
    env = np.exp(-np.arange(m) / (.05 * SR)) * .6 + np.exp(-np.maximum(np.arange(m) - .07 * SR, 0) / (.07 * SR)) * (np.arange(m) > .07 * SR) * .8
    k = rng.poisson(2600 * len_s); pos = rng.integers(0, m - 400, k)
    for p in pos:
        L = rng.integers(20, 160); a = rng.uniform(.2, 1) * env[p]
        y[p:p + L] += a * rng.standard_normal(L) * np.exp(-np.arange(L) / (L / 4))
    y = bp(y, 700, 7500, 2) * 1.0 + lp(y, 180, 2) * 2.5           # the crisp crackle and the soft thud of compressing snow
    return y / (np.max(np.abs(y)) + 1e-9)

def sea():
    out = np.zeros((n, 2))
    for ch in range(2):
        w = rng.standard_normal(n)
        swell = .5 + .5 * np.sin(2 * np.pi * .11 * t + ch * 1.3) ** 2
        out[:, ch] = lp(w, 700, 2) * swell * .7 + bp(w, 2000, 6000, 1) * swell ** 3 * .15
    return out / np.max(np.abs(out)) * .9

W = wind(); S = sea()
steps = np.zeros((n, 2))
for k in range(1, 11):
    t0 = .82 * k - .05
    if t0 > 8.4: break
    c = crunch(); i0 = int(t0 * SR); m = min(len(c), n - i0)
    side = .65 if k % 2 else 1.0
    g = 1 - .5 * smoothstep(6.5, 8.4, t0)
    steps[i0:i0 + m, 0] += c[:m] * g * side; steps[i0:i0 + m, 1] += c[:m] * g * (1.65 - side)
# levels over the video: wind on the mountain (0–18 s and again at the end), the sea under the sea shots
gw = (1 - smoothstep(15, 18.5, t)) + smoothstep(70, 74, t)
gs = smoothstep(17, 20, t) * (1 - smoothstep(42.5, 44, t)) * .9 + smoothstep(43, 44.5, t) * (1 - smoothstep(51, 53, t)) * .35
sfx = W * (gw * .16)[:, None] + steps * .5 + S * (gs * .12)[:, None]
sfx = np.clip(sfx, -1, 1)
import wave
def wav(path, x):
    with wave.open(path, 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
wav(os.path.join(WK, 'sfx.wav'), sfx)
# the mix: the song from 0, the effects under it
song = os.path.join(HERE, 'song_raw.mp3')
subprocess.run([FF, '-y', '-loglevel', 'error', '-i', song, '-i', os.path.join(WK, 'sfx.wav'), '-filter_complex',
                f'[0:a]aresample=48000,apad=whole_dur={DUR}[s];[1:a]volume=1.0[f];[s][f]amix=inputs=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[o]',
                '-map', '[o]', '-ar', '48000', '-t', str(DUR), os.path.join(WK, 'mix.wav')], check=True)
print('ok', os.path.join(WK, 'mix.wav'))

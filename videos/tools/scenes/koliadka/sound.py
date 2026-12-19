# «Колядка» — the sound under the carol: a quiet winter wind (a recording, or synthesized) (filtered noise with slow gusts
# and a faint whistle), boots crunching in deep powder in step with the walk of the first shot, and later the hush of
# the sea (all synthesized; the steps can come from a recording, see STEPS). Then mixed with the song: song_raw.mp3 at full level, the rest low under it.
#   python3 scenes/koliadka/sound.py [duration]   -> work/koliadka/sfx.wav, work/koliadka/mix.wav
import os, sys, subprocess
import numpy as np
from scipy.signal import butter, sosfilt
import imageio_ffmpeg
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'koliadka'); os.makedirs(WK, exist_ok=True)
SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 89.0
FF = imageio_ffmpeg.get_ffmpeg_exe()
rng = np.random.default_rng(7)
# a recording of boots in snow (env STEPS=path, STEPS_FROM=seconds into it, STEPS_GAIN); without it, the synthetic crunch
# the licensed recordings (Epidemic Sound via Higgsfield, downloaded 19.12.2026; kept out of git): work/koliadka/sfx/
SFX = os.path.join(WK, 'sfx'); _f = lambda name: os.path.join(SFX, name) if os.path.exists(os.path.join(SFX, name)) else None
STEPS_FILE = os.environ.get('STEPS', _f('steps_iceland.mp3')); STEPS_FROM = float(os.environ.get('STEPS_FROM', 2.4)); STEPS_GAIN = float(os.environ.get('STEPS_GAIN', .6))
MIX = os.environ.get('MIX', 'mix.wav')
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

def load(path):
    r = subprocess.run([FF, '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
def place(rec, pieces, peak_db):
    """lay pieces of a recording on the timeline: (video t0, video t1, seconds into the file); 0.5 s soft joins; then
    scaled so the loudest half-second sits at peak_db dBFS"""
    out = np.zeros((n, 2)); fx = int(.5 * SR)
    for t0, t1, src in pieces:
        i0, i1, j0 = int(t0 * SR), min(int(t1 * SR), n), int(src * SR); L = min(i1 - i0, len(rec) - j0)
        w = np.ones(L); w[:fx] = np.linspace(0, 1, fx); w[-fx:] = np.linspace(1, 0, fx)
        out[i0:i0 + L] += rec[j0:j0 + L] * w[:, None]
    from scipy.ndimage import uniform_filter1d
    rms = np.sqrt(uniform_filter1d((out ** 2).mean(1), int(.5 * SR)).max())
    return out * 10 ** (peak_db / 20) / (rms + 1e-12)
# wind: a recording of a quiet wind over an open field that swells and dies away on its own (env WIND); it swells as
# the world goes dark (11–16 s) and once more at the end. The sea: small waves lapping on rocks (env SEA).
WIND_FILE = os.environ.get('WIND', _f('wind_field.mp3')); SEA_FILE = os.environ.get('SEA', _f('sea_rocks.mp3'))
if WIND_FILE:
    rw = load(WIND_FILE); rw = np.stack([lp(hp(rw[:, c], 70, 2), 6000, 2) for c in range(2)], 1)
    W = place(rw, [(0, 19, 5.0), (69, DUR, 35.0)], float(os.environ.get('WIND_DB', -30)))
else:
    W = wind() * .16
if SEA_FILE:
    rs = load(SEA_FILE); rs = np.stack([hp(rs[:, c], 60, 2) for c in range(2)], 1)
    S = place(rs, [(16, 54, 20.0)], float(os.environ.get('SEA_DB', -31)))
    under = np.stack([lp(S[:, c], 500, 2) for c in range(2)], 1) * 1.6      # the same sea heard from under the water
else:
    S = sea() * .12; under = S
steps = np.zeros((n, 2))
STEP_T = [.82 * k - .05 for k in range(1, 11) if .82 * k - .05 <= 8.4]
if STEPS_FILE:
    # real boots in snow: cut whole footfalls out of the recording (from just before each onset to just before the
    # next one) and lay them on the walk's beat, with soft overlapping edges so the room tone stays continuous
    from scipy.ndimage import uniform_filter1d
    from scipy.signal import find_peaks
    r = subprocess.run([FF, '-v', 'error', '-i', STEPS_FILE, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True)
    rec = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    e = 10 * np.log10(uniform_filter1d(rec.mean(1) ** 2, int(.08 * SR))[::240] + 1e-12)
    pk, _ = find_peaks(e, height=np.percentile(e, 15) + 10, distance=int(.42 / .005), prominence=9)
    ons = []
    for p in pk:
        q = p
        while q > 0 and e[q] > e[p] - 14 and p - q < 60: q -= 1
        ons.append(q * 240)
    ons = [o for o in ons if o / SR >= STEPS_FROM][:len(STEP_T) + 1]
    pre, fin, fout = int(.07 * SR), int(.03 * SR), int(.18 * SR)
    for k, t0 in enumerate(STEP_T):
        a = ons[k] - pre; b = min(ons[k + 1] - pre + fout, len(rec)) if k + 1 < len(ons) else min(a + int(.95 * SR), len(rec))
        seg = rec[a:b].copy(); L = len(seg)
        w = np.ones(L); w[:fin] = np.sin(np.linspace(0, np.pi / 2, fin)) ** 2; w[L - fout:] = np.cos(np.linspace(0, np.pi / 2, fout)) ** 2
        i0 = int(t0 * SR) - pre; m = min(L, n - i0)
        g = 1 - .45 * smoothstep(6.5, 8.4, t0)
        steps[i0:i0 + m] += seg[:m] * w[:m, None] * g
    steps = np.stack([lp(steps[:, c], 9000, 2) for c in range(2)], 1)          # a touch less hiss
    steps *= STEPS_GAIN / (np.max(np.abs(steps)) + 1e-9)
else:
    for k, t0 in enumerate(STEP_T, 1):
        c = crunch(); i0 = int(t0 * SR); m = min(len(c), n - i0)
        side = .65 if k % 2 else 1.0
        g = 1 - .5 * smoothstep(6.5, 8.4, t0)
        steps[i0:i0 + m, 0] += c[:m] * g * side; steps[i0:i0 + m, 1] += c[:m] * g * (1.65 - side)
    steps *= .5
# levels over the video: wind on the mountain (0–18 s and again at the end), the sea under the sea shots
gw = (1 - smoothstep(15, 18.5, t)) + smoothstep(70, 74, t)
gs = smoothstep(17, 20, t) * (1 - smoothstep(42.5, 44, t))
gu = smoothstep(43, 44.5, t) * (1 - smoothstep(51, 53, t)) * .6
# the doves going in (34.6 s + their dive times in bl/flypath.py), under the sea, the golden sand
EXTRA = np.zeros((n, 2))
if _f('splash_stone.mp3'):
    sp = load(_f('splash_stone.mp3'))
    for t0, rate, g, pan in ((40.3, 1.0, 1.0, .35), (40.8, .92, .8, .5), (41.4, 1.07, .9, .3)):
        src = np.arange(0, len(sp) - 1, rate); y = np.stack([np.interp(src, np.arange(len(sp)), sp[:, c]) for c in range(2)], 1)
        i0 = int((t0 - .06) * SR); m = min(len(y), n - i0)
        EXTRA[i0:i0 + m, 0] += y[:m, 0] * g * (1 - pan) * 2; EXTRA[i0:i0 + m, 1] += y[:m, 1] * g * pan * 2
    EXTRA *= 10 ** (-12 / 20) / (np.max(np.abs(EXTRA)) + 1e-9)
if _f('underwater.mp3'):
    uw = load(_f('underwater.mp3'))
    U = place(uw, [(42.9, 53.2, 2.0)], -29.0) * (smoothstep(42.9, 43.3, t) * (1 - smoothstep(51.4, 53.0, t)))[:, None]
    EXTRA += U; gu *= 0
if _f('shimmer.mp3'):
    sh = load(_f('shimmer.mp3'))
    EXTRA += place(sh, [(48.4, 58.4, 0.0)], -31.0) * (1 - smoothstep(53.5, 57.5, t))[:, None]
sfx = W * gw[:, None] + steps + S * gs[:, None] + under * gu[:, None] + EXTRA
sfx *= (1 - smoothstep(87.4, 89.0, t))[:, None]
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
                '-map', '[o]', '-ar', '48000', '-t', str(DUR), os.path.join(WK, MIX)], check=True)
print('ok', os.path.join(WK, MIX))

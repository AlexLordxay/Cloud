# «Темний ліс» (парадокс Фермі, ч. 5) — every frame. The opening night forest is ray traced by the «Бетельгейзе» ground
# engine (forest.py); the space shots use the engine of parts 3–4 (the Earth of «Магнітні бурі», the real sky ESO/S.
# Brunier, the Galaxy NASA/JPL-Caltech/R. Hurt). Video time = voice (voice_raw.mp3) + 0.3 s.
#   python3 render.py [workers] [from_s] [to_s]   -> work/fermi5/frames/f_%05d.jpg, work/fermi5/labels.json
import importlib.util, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
F4 = _load('fermi4_render', os.path.join(TOOLS, 'scenes', 'fermi4', 'render.py'))
F3, S3, MS, NW, F1 = F4.F3, F4.S3, F4.MS, F4.NW, F4.F1
ll, nrm, sm, lerp, ease = F3.ll, F3.nrm, F3.sm, F3.lerp, F3.ease
WK = os.path.join(TOOLS, 'work', 'fermi5'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 106.0, 1080, 1920
Z = np.array([0.0, 0.0, 1.0])

# ------------------------------------------------------------------------------------------------ AR: the Arecibo message
BITS = np.load(os.path.join(HERE, 'arecibo_bits.npy'))          # 73 rows × 23 columns, the real 1974 message (1 679 bits)
ARECIBO = ll(18.34, -66.75)

def message(img, cx, cy, cell, k=1.0, col=(0.62, 0.85, 1.0)):
    """the message as it was sent: a 23 × 73 grid of bits; ones glow, the frame of zeros faintly shown"""
    if k <= 0 or cell < 0.6: return
    rows, cols = BITS.shape
    x0, y0 = cx - cols * cell / 2, cy - rows * cell / 2
    lay = np.zeros((H, W), np.float32)
    s = max(1, int(round(cell * 0.82)))
    for r in range(rows):
        for c in range(cols):
            if BITS[r, c]:
                x, y = int(round(x0 + c * cell)), int(round(y0 + r * cell))
                if 0 <= x < W and 0 <= y < H: lay[y:y + s, x:x + s] = 1.0
    glow = cv2.GaussianBlur(lay, (0, 0), max(1.0, cell * 0.9)) * 0.9 + cv2.GaussianBlur(lay, (0, 0), max(3.0, cell * 4)) * 0.6
    img += ((lay * 1.6 + glow) * k)[..., None] * np.asarray(col, np.float32)

def m13(img, cx, cy, R, k=1.0, seed=13):
    """a globular cluster like M13: a few thousand old stars packed towards the centre (an illustration)"""
    if k <= 0: return
    rng = np.random.default_rng(seed)
    n = 3500
    r = R * np.sqrt(rng.random(n)) ** 2.2 * 1.25; a = rng.uniform(0, 2 * math.pi, n)
    xs, ys = cx + r * np.cos(a), cy + r * np.sin(a)
    b = rng.pareto(2.2, n) * 0.06 + 0.02
    col = np.stack([np.ones(n), 0.88 + 0.06 * rng.random(n), 0.70 + 0.15 * rng.random(n)], -1)
    lay = S3.splat((xs, ys, b[:, None] * col))
    img += (cv2.GaussianBlur(lay, (0, 0), 0.8) * 1.0 + cv2.GaussianBlur(lay, (0, 0), 4.0) * 0.5) * k
    NW.glow(img, cx, cy, R * 0.55, (1.0, 0.9, 0.72), 0.35 * k)

SUN_AR = nrm(ll(-8.0, -30.0))
def shot_AR(t, t0=56.0, t1=63.0):
    u = (t - t0) / (t1 - t0)
    p = nrm(ARECIBO - Z * 0.25) * lerp(2.35, 2.6, ease(u))         # from south of Puerto Rico, looking north-up past it
    g = ARECIBO * 0.55 + Z * 0.85
    bg = F3.sky_bg(S3.vec(250, 38), 50, glow=0.26)           # Hercules, where M13 is, behind the message
    img, cam, (f, r, uu, k) = F3.earth(t, p, g, Z, 50, SUN_AR, bg=bg)
    # M13 far up, the message flying to it
    m13(img, 610, 360, 70, k=sm((t - t0 - 0.3) / 1.0))
    e = ease(min(1.0, max(0.0, u * 1.1)))
    cx, cy = lerp(505, 600, e), lerp(1400, 470, e)
    cell = lerp(11.0, 1.2, e ** 0.8)
    message(img, cx, cy, cell, k=sm((t - t0) / 0.6) * (1 - 0.6 * e))
    return img, 'lin', {'msg': [cx, cy, cell], 'm13': [610, 360]}

SHOT_FN = {'AR': shot_AR}
SHOTS = [('AR', 56.0, 63.0)]

def render_disp(name, t):
    img, kind, lab = SHOT_FN[name](t)
    return (img if kind == 'disp' else F3.post(img)), lab

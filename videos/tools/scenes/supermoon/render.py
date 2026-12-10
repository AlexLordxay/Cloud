# «Суперповня» — every frame (before the captions): the two full Moons side by side (31.05 and 24.12, true sizes),
# the orbit (a scheme), the Moon up close from NASA's LRO maps (the light sweeping across, the seas, Apollo 11,
# Tycho), the "twice as big?" myth, the Moon illusion, when and where to look, the photo tip.
#   python3 render.py [workers] [from_s] [to_s]  -> work/supermoon/frames/f_%05d.jpg, work/supermoon/labels.json
import json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import moon as MO

TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'supermoon'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 76.0, 1080, 1920
D_MAY, D_DEC = 406126.0, 356729.0
K_MAY = D_DEC / D_MAY                                       # the May Moon's size relative to December's (0.878)

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, x): return a + (b - a) * x

def tone(x, e=1.0):
    y = x * e; y = y / (1 + y * 0.25)
    return np.clip(y, 0, 1) ** (1 / 2.2)

_BG = None
def stars():
    global _BG
    if _BG is None:
        rng = np.random.default_rng(3)
        lay = np.zeros((H, W, 3), np.float32)
        for _ in range(900):
            x, y = rng.uniform(0, W), rng.uniform(0, H); b = rng.uniform(0, 1) ** 5
            c = np.array([0.8, 0.88, 1.0]) if rng.random() < 0.6 else np.array([1.0, 0.88, 0.7])
            cv2.circle(lay, (int(x * 8), int(y * 8)), int(5 + 8 * b), tuple(float(v) for v in c * (0.006 + 0.12 * b)), -1, cv2.LINE_AA, 3)
        _BG = cv2.GaussianBlur(lay, (0, 0), 0.7) + np.array([0.0006, 0.0009, 0.0022], np.float32)
    return _BG.copy()

def halo(img, cx, cy, R, k=1.0, col=(0.9, 0.92, 1.0)):
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / R
    g = np.exp(-np.clip(d - 1, 0, None) / 0.06) * 0.10 + np.exp(-np.clip(d - 1, 0, None) / 0.5) * 0.035
    img += (g * k * (d > 0.98))[..., None] * np.array(col, np.float32)

def moon_at(img, cx, cy, R, **kw):
    m, a = MO.render(W, H, cx, cy, R, **kw)
    img[:] = img * (1 - a[..., None]) + m
    return a

# ---------------------------------------------------------------- the shots
def shot_two(t, u):
    """the two full Moons side by side; from 6.4 s May's outline slides onto December's"""
    img = stars()
    z = 1.0 + 0.05 * ease(u)
    Rd = 232 * z; Rm = Rd * K_MAY
    cy = 900
    xm, xd = 540 - 265 * z, 540 + 265 * z
    halo(img, xm, cy, Rm, 0.8); halo(img, xd, cy, Rd, 1.0)
    moon_at(img, xm, cy, Rm, phase=2.0, relief=1.5, gain=2.0)
    moon_at(img, xd, cy, Rd, phase=2.0, relief=1.5, gain=2.0)
    lab = dict(may=[xm, cy, Rm], dec=[xd, cy, Rd])
    k = ease((t - 6.6) / 1.6)
    if k > 0:
        # May's size, as a dashed ring, over the December Moon
        out = tone(img, 1.0)
        ring = np.zeros((H, W), np.float32)
        xr = lerp(xm, xd, k)
        for i in range(48):
            a0 = i * 2 * math.pi / 48
            if i % 2: continue
            pts = [(xr + Rm * math.cos(a0 + s), cy + Rm * math.sin(a0 + s)) for s in np.linspace(0, 2 * math.pi / 48, 4)]
            cv2.polylines(ring, [np.int32(np.array(pts) * 8)], False, 1.0, 3, cv2.LINE_AA, 3)
        ring = cv2.GaussianBlur(ring, (0, 0), 0.6)
        out = out * (1 - ring[..., None] * 0.9) + ring[..., None] * np.array([1.0, 0.75, 0.40], np.float32) * 0.9
        lab['ring'] = [xr, cy, Rm, k]
        return out, lab
    return tone(img, 1.0), lab

def shot_orbit(t, u):
    """the orbit as a scheme (the ellipse exaggerated): the Moon from apogee to perigee, the distance counting down"""
    img = stars()
    cx, cy = 540, 900
    a, b = 420.0, 330.0; e = 0.42; c = a * e                    # the ellipse (exaggerated), the Earth at a focus
    ex, ey = cx + c * 0.0, cy
    Cx = ex - c                                                 # the ellipse's centre (perigee to the right)
    lay = np.zeros((H, W), np.float32)
    pts = [(Cx + a * math.cos(q), cy + b * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 240)]
    cv2.polylines(lay, [np.int32(np.array(pts) * 8)], True, 1.0, 2, cv2.LINE_AA, 3)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8)
    img += lay[..., None] * np.array([0.10, 0.12, 0.18], np.float32) * 1.5
    # the Earth (a small blue marble with a glow)
    yy, xx = np.ogrid[0:H, 0:W]; d = np.sqrt((xx - ex) ** 2 + (yy - ey) ** 2)
    img += (np.clip(34 - d, 0, 1) * 0.30)[..., None] * np.array([0.25, 0.45, 1.0], np.float32)
    img += (np.exp(-np.clip(d - 34, 0, None) / 18) * 0.05)[..., None] * np.array([0.3, 0.5, 1.0], np.float32)
    # the Moon: from the apogee (left) along the lower half to the perigee (right)
    k = ease((t - 14.2) / 7.4)
    q = math.pi * (1 - k)
    mx, my = Cx + a * math.cos(q), cy + b * math.sin(q) * (1 if k < 1 else 1)
    my = cy + b * math.sin(q)
    R = lerp(26, 26 / K_MAY, k)
    moon_at(img, mx, my, R, phase=2.0, relief=1.0, gain=2.0)
    dist = lerp(D_MAY, D_DEC, k)
    return tone(img, 1.0), dict(earth=[ex, ey], moonp=[mx, my, R], apo=[Cx - a, cy], peri=[Cx + a, cy], dist=dist, k=k)

# the Moon up close: keyframes (video s): R, lat0, lon0, phase, relief, cy
FEAT = {'Море Ясності': (28.0, 17.5), 'Море Дощів': (32.8, -15.6), 'Океан Бур': (18.4, -57.4),
        'Море Спокою': (8.5, 31.4), 'Аполлон-11': (0.674, 23.473), 'Тихо': (-43.31, -11.36)}
KEYS = [  # t, R, lat0, lon0, phase, relief
    (23.9, 430, 0.0, 0.0, 88, 3.0),
    (24.6, 450, 0.0, 0.0, 86, 3.0),
    (28.4, 560, 4.0, 2.0, 3, 1.8),
    (30.4, 620, 6.0, 4.0, 3, 1.8),
    (33.0, 3600, 3.0, 25.5, 6, 2.2),
    (36.6, 4100, 1.5, 24.0, 7, 2.2),
    (38.8, 2700, -40.0, -11.0, 4, 1.6),
    (41.8, 3300, -43.0, -11.4, 4, 1.6),
    (45.0, 1250, -30.0, -8.0, 3, 1.5),
    (46.2, 1150, -28.0, -7.0, 3, 1.5),
]
def key_at(t):
    if t <= KEYS[0][0]: return KEYS[0][1:]
    for k0, k1 in zip(KEYS, KEYS[1:]):
        if t <= k1[0]:
            x = ease((t - k0[0]) / (k1[0] - k0[0]))
            # zoom geometrically
            R = math.exp(lerp(math.log(k0[1]), math.log(k1[1]), x))
            return (R,) + tuple(lerp(a, b, x) for a, b in zip(k0[2:], k1[2:]))
    return KEYS[-1][1:]

def shot_close(t, u):
    img = stars()
    R, lat0, lon0, ph, rel = key_at(t)
    cx, cy = 540, 900
    if R < 900: halo(img, cx, cy, R, 1.0)
    g = 2.0 if R < 700 else lerp(2.0, 1.25, min(1.0, (R - 700) / 1800))     # up close, a little less light (no glare)
    moon_at(img, cx, cy, R, lat0=lat0, lon0=lon0, phase=ph, relief=rel, gain=g)
    lab = {}
    for name, (la, lo) in FEAT.items():
        x, y, vis = MO.to_screen(la, lo, cx, cy, R, lat0, lon0)
        if vis and -200 < x < W + 200 and -200 < y < H + 200: lab[name] = [x, y]
    lab['R'] = R
    return tone(img, 1.0), lab

def shot_myth(t, u):
    """twice as big? — no: +14 % across, ~+30 % brighter (the December disc shown against May's)"""
    img = stars()
    Rd = 250; Rm = Rd * K_MAY; cy = 900
    xm, xd = 540 - 275, 540 + 275
    glow = 1.0 + 0.30 * sm((t - 53.3) / 1.2)                      # "майже на третину яскравіша"
    halo(img, xm, cy, Rm, 0.8); halo(img, xd, cy, Rd, glow)
    moon_at(img, xm, cy, Rm, phase=2.0, relief=1.5, gain=2.0)
    moon_at(img, xd, cy, Rd, phase=2.0, relief=1.5, gain=2.0 * glow)
    out = tone(img, 1.0)
    lab = dict(may=[xm, cy, Rm], dec=[xd, cy, Rd])
    # the "twice as big" ghost: a dashed circle twice May's size round December's, crossed out at «Ні»
    k = sm((t - 46.6) / 0.6) * (1 - sm((t - 49.9) / 0.5))
    if k > 0:
        ring = np.zeros((H, W), np.float32)
        R2 = Rm * 2
        for i in range(0, 64, 2):
            pts = [(xd - 120 + R2 * math.cos(i * 2 * math.pi / 64 + s), cy + R2 * math.sin(i * 2 * math.pi / 64 + s)) for s in np.linspace(0, 2 * math.pi / 64, 4)]
            cv2.polylines(ring, [np.int32(np.array(pts) * 8)], False, 1.0, 3, cv2.LINE_AA, 3)
        x_ = sm((t - 49.1) / 0.35)
        if x_ > 0:
            L_ = R2 * 0.8 * x_
            cv2.line(ring, (int((xd - 120 - L_) * 8), int((cy - L_) * 8)), (int((xd - 120 + L_) * 8), int((cy + L_) * 8)), 1.0, 7, cv2.LINE_AA, 3)
            cv2.line(ring, (int((xd - 120 + L_) * 8), int((cy - L_) * 8)), (int((xd - 120 - L_) * 8), int((cy + L_) * 8)), 1.0, 7, cv2.LINE_AA, 3)
        ring = cv2.GaussianBlur(ring, (0, 0), 0.6)
        out = out * (1 - ring[..., None] * 0.85 * k) + ring[..., None] * np.array([1.0, 0.42, 0.35], np.float32) * 0.9 * k
        lab['twice'] = [xd - 120, cy, R2, k]
    return out, lab

def landscape(img, seed=5, snow=True):
    """a snowy horizon with a fringe of bare trees and spruces (no village, no church)"""
    rng = np.random.default_rng(seed)
    ground = np.zeros((H, W), np.float32)
    hy = 1380
    xs = np.arange(W)
    prof = hy + 18 * np.sin(xs / 210.0 + 1.0) + 9 * np.sin(xs / 73.0)
    ground[np.arange(H)[:, None] > prof[None, :]] = 1.0
    trees = np.zeros((H, W), np.float32)
    for _ in range(22):
        x = rng.uniform(-20, W + 20); s = rng.uniform(0.5, 1.3); base = hy + 18 * math.sin(x / 210 + 1) + 9 * math.sin(x / 73) + 6
        if rng.random() < 0.5:   # a spruce
            for j in range(7):
                w_ = (7 - j) * 9 * s; y_ = base - j * 16 * s
                cv2.fillPoly(trees, [np.int32([[x - w_, y_], [x + w_, y_], [x, y_ - 30 * s]])], 1.0, cv2.LINE_AA)
        else:                    # a bare tree
            def br(x0, y0, ang, L, wdt, d):
                if d > 5 or L < 4: return
                x1, y1 = x0 + math.sin(ang) * L, y0 - math.cos(ang) * L
                cv2.line(trees, (int(x0 * 4), int(y0 * 4)), (int(x1 * 4), int(y1 * 4)), 1.0, max(1, int(wdt * 4)), cv2.LINE_AA, 2)
                for sgn in (-1, 1):
                    br(x1, y1, ang + sgn * rng.uniform(0.25, 0.6), L * rng.uniform(0.6, 0.78), wdt * 0.65, d + 1)
            br(x, base, rng.normal(0, 0.05), 60 * s, 6 * s, 0)
    sil = np.clip(np.maximum(ground, cv2.GaussianBlur(trees, (0, 0), 0.6)), 0, 1)
    snowcol = np.array([0.035, 0.040, 0.060], np.float32) if snow else np.array([0.004, 0.004, 0.006], np.float32)
    img[:] = img * (1 - sil[..., None]) + (ground[..., None] * snowcol + (1 - ground)[..., None] * np.array([0.003, 0.003, 0.005], np.float32)) * sil[..., None]

def sky(top=(0.004, 0.008, 0.028), bot=(0.030, 0.030, 0.060)):
    y = np.linspace(0, 1, H)[:, None, None]
    return (np.array(top, np.float32) * (1 - y) + np.array(bot, np.float32) * y) * np.ones((1, W, 1), np.float32)

def shot_illusion(t, u):
    """the Moon illusion: the low Moon by the trees and the high Moon — the same size (a caliper shows it)"""
    img = sky() + stars() * 0.6
    R = 46
    xl, yl = 270, 1300                                           # low, just over the trees
    xh, yh = 760, 520
    halo(img, xl, yl, R, 1.6, (1.0, 0.6, 0.3)); halo(img, xh, yh, R, 1.0)
    m, a = MO.render(W, H, xl, yl, R, phase=2.0, relief=1.0, gain=1.6)
    img[:] = img * (1 - a[..., None]) + m * np.array([1.0, 0.62, 0.34], np.float32)
    moon_at(img, xh, yh, R, phase=2.0, relief=1.0, gain=2.0)
    landscape(img)
    out = tone(img, 1.0)
    return out, dict(low=[xl, yl, R], high=[xh, yh, R])

def shot_where(t, u):
    """where and when: the north-eastern horizon at dusk, the full Moon coming up at azimuth 46°"""
    y = np.linspace(0, 1, H)[:, None, None]
    img = (np.array([0.006, 0.012, 0.040]) * (1 - y) + np.array([0.06, 0.045, 0.075]) * y).astype(np.float32) * np.ones((1, W, 1), np.float32)
    img += stars() * 0.25
    # the azimuth scale: 0..90 across the screen (north on the left, east on the right)
    az0, az1 = 0.0, 90.0
    def ax(az): return 90 + (az - az0) / (az1 - az0) * (W - 180)
    k = ease((t - 61.0) / 5.0)
    R = 70
    mx = ax(46 + 4.5 * k); my = 1380 - 30 - 230 * k             # rising, drifting a little to the right
    halo(img, mx, my, R, 1.6, (1.0, 0.55, 0.28))
    m, a = MO.render(W, H, mx, my, R, phase=2.0, relief=1.0, gain=1.7)
    img[:] = img * (1 - a[..., None]) + m * np.array([1.0, 0.60, 0.32], np.float32)
    landscape(img, seed=9)
    return tone(img, 1.0), dict(ticks=[[ax(a_), a_] for a_ in (0, 45, 90)], moonp=[mx, my, R], hy=1380)

def shot_cta(t, u):
    """the photo tip: a big orange Moon low behind a bare tree, in a camera's frame"""
    img = sky((0.004, 0.006, 0.020), (0.040, 0.030, 0.050)) + stars() * 0.5
    R = 230 * (1 + 0.04 * ease(u))
    cx, cy = 600, 1180
    halo(img, cx, cy, R, 2.0, (1.0, 0.55, 0.28))
    m, a = MO.render(W, H, cx, cy, R, phase=2.0, relief=1.2, gain=1.8)
    img[:] = img * (1 - a[..., None]) + m * np.array([1.0, 0.64, 0.36], np.float32)
    landscape(img, seed=21)
    # one big bare tree in front, on the left
    tree = np.zeros((H, W), np.float32); rng = np.random.default_rng(4)
    def br(x0, y0, ang, L, wdt, d):
        if d > 7 or L < 5: return
        x1, y1 = x0 + math.sin(ang) * L, y0 - math.cos(ang) * L
        cv2.line(tree, (int(x0 * 4), int(y0 * 4)), (int(x1 * 4), int(y1 * 4)), 1.0, max(1, int(wdt * 4)), cv2.LINE_AA, 2)
        for sgn in (-1, 1):
            br(x1, y1, ang + sgn * rng.uniform(0.25, 0.55), L * rng.uniform(0.62, 0.8), wdt * 0.66, d + 1)
    br(330, 1500, 0.12, 300, 30, 0)
    tree = cv2.GaussianBlur(tree, (0, 0), 0.7)
    img[:] = img * (1 - tree[..., None]) + tree[..., None] * 0.002
    out = tone(img, 1.0)
    # the camera's frame corners
    k = sm((t - 67.0) / 0.6)
    if k > 0:
        lay = np.zeros((H, W), np.float32)
        x0, y0, x1, y1, L = 120, 560, 960, 1560, 90
        for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            cv2.line(lay, (px * 8, py * 8), ((px + dx * L) * 8, py * 8), 1.0, 5, cv2.LINE_AA, 3)
            cv2.line(lay, (px * 8, py * 8), (px * 8, (py + dy * L) * 8), 1.0, 5, cv2.LINE_AA, 3)
        out = out * (1 - lay[..., None] * k * 0.9) + lay[..., None] * k * 0.9
    return out, dict(moonp=[cx, cy, R])

SHOTS = [('two', 0.0, 10.9, shot_two), ('orbit', 10.4, 24.3, shot_orbit), ('close', 23.8, 46.0, shot_close),
         ('myth', 45.6, 55.4, shot_myth), ('illusion', 54.9, 60.8, shot_illusion), ('where', 60.3, 66.9, shot_where),
         ('cta', 66.4, DUR, shot_cta)]

def draw(i):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2] or (s[0] == 'cta' and t >= s[1])]
    outs = []
    for name, a, b, fn in act:
        img, lab = fn(t, (t - a) / (b - a))
        outs.append((name, a, b, img, lab))
    if len(outs) == 1:
        img = outs[0][3]; lab = dict(outs[0][4], shot=outs[0][0])
    else:
        (n0, a0, b0, i0, l0), (n1, a1, b1, i1, l1) = outs[0], outs[1]
        w = sm((t - a1) / (b0 - a1))
        img = i0 * (1 - w) + i1 * w
        lab = dict(l1 if w > 0.5 else l0, shot=n1 if w > 0.5 else n0, mix=w)
    img = img + (np.random.default_rng(i).random((H, W, 1), np.float32) - 0.5) / 255.0      # dither: no banding in the skies
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
    return i, clean(lab)

def clean(v):
    if isinstance(v, dict): return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)): return [clean(x) for x in v]
    if isinstance(v, (bool, np.bool_)): return bool(v)
    if isinstance(v, (int, float, np.floating, np.integer)): return float(v)
    return v

def init():
    cv2.setNumThreads(1); MO.maps()

if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    os.makedirs(FR, exist_ok=True)
    lp = os.path.join(WK, 'labels.json')
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    todo = list(range(int(round(t0 * FPS)), int(round(t1 * FPS))))
    with Pool(workers, initializer=init) as p:
        for n, (i, lab) in enumerate(p.imap(draw, todo, chunksize=4)):
            labels[str(i)] = lab
            if n % 300 == 0: print(n, '/', len(todo), flush=True)
    json.dump(labels, open(lp, 'w'))
    print('done', len(todo))

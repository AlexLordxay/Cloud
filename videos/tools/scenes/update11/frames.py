# «Оновлення 1.1» — the frames: the phone (a dark-titanium iPhone-like body) with the real screen recording in it
# (rec_ui.js), over a slowly drifting Milky Way (ESO panorama, as in our other videos); a gentle camera that leans in on
# what is being tapped; a ripple where the finger touches; clips cross-fade on the phone's screen.
#   node rec_ui.js <site>  &&  python3 frames.py [workers]   ->  ../../work/update11/frames/f_%05d.jpg
import json, math, os, sys
import numpy as np, cv2
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'update11'); SCR = os.path.join(WK, 'screen'); FR = os.path.join(WK, 'frames')
W, H, FPS = 1080, 1920, 30
DUR = 62.6

# ---- layout: the screen 600 × 1298 (390 × 844 CSS px × 1.5385), its top at y 540
SW, SH = 600, 1298
SX, SY = (W - SW) // 2, 540
K = SW / 390.0                                         # CSS px -> frame px
BEZ, RIM = 16, 7                                      # black bezel, metal rim

# ---- the timeline: (clip, video start, video end, clip offset s, camera keys [(clip t, scale, fx, fy CSS)])
C0 = [(0, 1.0, 195, 422)]
TL = [
    ('A', 0.0, 4.40, 0.0, [(0, 1.0, 195, 500), (4.4, 1.07, 195, 470)]),
    ('B', 4.40, 21.02, 0.0, [(0, 1.0, 195, 422), (9.4, 1.0, 195, 422), (10.3, 1.36, 140, 560), (11.9, 1.36, 140, 560),
                             (12.7, 1.22, 175, 610), (15.5, 1.22, 175, 610), (16.3, 1.0, 195, 450)]),
    ('E', 21.02, 24.60, 0.0, [(0, 1.0, 195, 430), (3.4, 1.12, 195, 420)]),
    ('F', 24.60, 29.33, 0.0, [(0, 1.0, 195, 422), (1.2, 1.0, 195, 422), (2.4, 1.4, 150, 150), (5.0, 1.4, 150, 150)]),
    ('F2', 29.33, 31.10, 0.0, [(0, 1.0, 195, 422)]),
    ('G', 31.10, 39.40, 0.0, [(0, 1.15, 175, 430), (1.4, 1.15, 175, 430), (3.2, 1.0, 195, 422), (8.3, 1.1, 195, 360)]),
    ('H', 39.40, 40.43, 0.0, [(0, 1.0, 195, 422), (0.7, 1.4, 300, 90), (1.2, 1.4, 300, 90)]),
    ('H2', 40.43, 44.90, 0.0, [(0, 1.0, 195, 422), (4.3, 1.04, 195, 422)]),
    ('I_sun', 44.90, 49.05, 0.0, [(0, 1.0, 195, 420), (4.2, 1.12, 195, 420)]),
    ('I_jupiter', 49.05, 50.25, 0.0, [(0, 1.0, 195, 420), (1.2, 1.06, 195, 420)]),
    ('I_saturn', 50.25, 51.40, 0.0, [(0, 1.0, 195, 420), (1.2, 1.06, 195, 420)]),
    ('I_mars', 51.40, 53.00, 0.0, [(0, 1.0, 195, 420), (1.6, 1.08, 195, 420)]),
    ('J', 53.00, DUR, 0.0, [(0, 1.0, 195, 500), (9.6, 1.05, 195, 500)]),
]
XF = 0.22                                             # cross-fade between clips, s

def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

_meta, _cache = {}, {}
def meta(clip):
    if clip not in _meta: _meta[clip] = json.load(open(os.path.join(SCR, clip, 'taps.json')))
    return _meta[clip]
def shot(clip, t):
    """the clip's screen at clip time t (held on its last frame), with tap ripples, as a 600 × 1298 BGR float image"""
    m = meta(clip)
    i = min(m['frames'] - 1, max(0, int(round(t * FPS))))
    key = (clip, i)
    if key not in _cache:
        if len(_cache) > 6: _cache.pop(next(iter(_cache)))
        im = cv2.imread(os.path.join(SCR, clip, f'f_{i:04d}.jpg'))
        _cache[key] = cv2.resize(im, (SW, SH), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    im = _cache[key].copy()
    for tp in m['taps']:                               # the finger: a soft dot, then a ring spreading out
        dt = t - tp['f'] / FPS
        if -0.12 <= dt <= 0.55:
            cx, cy = tp['x'] * K, tp['y'] * K
            yy, xx = np.ogrid[:SH, :SW]
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            if dt < 0.18:
                a = 0.42 * ease((dt + 0.12) / 0.12) * (1 - ease((dt - 0.08) / 0.1))
                im += (np.clip(1 - d / 38, 0, 1) ** 1.5 * a)[..., None]
            if dt > 0:
                r = 30 + 90 * ease(dt / 0.55); a = 0.55 * (1 - dt / 0.55)
                im += (np.exp(-((d - r) / 5.0) ** 2) * a)[..., None]
    return np.clip(im, 0, 1)

def screen_at(t):
    """the screen picture at video time t, and the camera (scale, focus in CSS px)"""
    act = [c for c in TL if c[1] - XF / 2 <= t < c[2] + XF / 2]
    out, cam = None, None
    for clip, a, b, off, keys in act:
        ct = t - a + off
        w = 1.0
        if t < a + XF / 2 and clip != TL[0][0]: w = ease((t - (a - XF / 2)) / XF)
        im = shot(clip, ct)
        out = im if out is None else out * (1 - w) + im * w
        c = camera(keys, ct)
        cam = c if cam is None else tuple(cam[k] * (1 - w) + c[k] * w for k in range(3))
    return out, cam

def camera(keys, t):
    if t <= keys[0][0]: return keys[0][1:]
    for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
        if t < t1:
            u = ease((t - t0) / (t1 - t0)); return tuple(a[k] + (b[k] - a[k]) * u for k in range(3))
    return keys[-1][1:]

# ---- the phone body, drawn once: a rounded titanium frame, a black bezel, the Dynamic Island; and the screen mask
def rrect(h, w, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r - 1, h - 1), 255, -1); cv2.rectangle(m, (0, r), (w - 1, h - r - 1), 255, -1)
    for cx, cy in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)): cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255
def phone_layers():
    PW, PH = SW + 2 * (BEZ + RIM), SH + 2 * (BEZ + RIM)
    X0, Y0 = SX - BEZ - RIM, SY - BEZ - RIM
    body = np.zeros((H, W, 4), np.float32)
    outer = rrect(PH, PW, 92)
    inner = np.pad(rrect(PH - 2 * RIM, PW - 2 * RIM, 86), RIM)
    scr = np.pad(rrect(SH, SW, 68), BEZ + RIM)
    # the metal rim: graphite with a light edge from the upper left
    yy, xx = np.mgrid[:PH, :PW].astype(np.float32)
    shade = 0.16 + 0.10 * (1 - (xx / PW + yy / PH) / 2) + 0.05 * np.cos(xx / PW * math.pi * 2) * 0.5
    rim = np.clip(outer - inner, 0, 1)
    glint = np.clip(outer - np.pad(rrect(PH - 4, PW - 4, 90), 2), 0, 1) * 0.35
    col = np.dstack([shade * 0.96 + glint, shade * 0.98 + glint, shade * 1.04 + glint])
    rgb = col * rim[..., None] + np.array([0.012, 0.012, 0.016]) * (inner - scr)[..., None]
    a = np.clip(rim + (inner - scr), 0, 1)
    # side buttons
    for (bx, by, bh) in ((-3, 300, 110), (-3, 450, 110), (PW - 1, 380, 170)):
        cv2.rectangle(rgb, (max(0, bx), by), (min(PW - 1, bx + 3), by + bh), (0.2, 0.2, 0.22), -1)
        cv2.rectangle(a, (max(0, bx), by), (min(PW - 1, bx + 3), by + bh), 1.0, -1)
    body[Y0:Y0 + PH, X0:X0 + PW, :3] = rgb; body[Y0:Y0 + PH, X0:X0 + PW, 3] = a
    # the Dynamic Island, over the screen
    isl = np.zeros((H, W), np.float32)
    cv2.ellipse(isl, (W // 2 - 52, SY + 30), (19, 19), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    cv2.ellipse(isl, (W // 2 + 52, SY + 30), (19, 19), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    cv2.rectangle(isl, (W // 2 - 52, SY + 11), (W // 2 + 52, SY + 49), 1.0, -1)
    body[..., :3] = body[..., :3] * (1 - isl[..., None]) + 0.0 * isl[..., None]; body[..., 3] = np.maximum(body[..., 3], isl)
    smask = np.zeros((H, W), np.float32); smask[Y0:Y0 + PH, X0:X0 + PW] = scr
    # a soft shadow under the phone and a faint glow round it
    sh = np.zeros((H, W), np.float32); sh[Y0:Y0 + PH, X0:X0 + PW] = outer
    shadow = cv2.GaussianBlur(sh, (0, 0), 38)
    return body, smask, shadow

# ---- the backdrop: the Milky Way, once, drifting and darkened
def backdrop():
    p = os.path.join(WK, 'sky.npy')
    if os.path.exists(p): return np.load(p)
    import importlib.util
    spec = importlib.util.spec_from_file_location('fermi3_render', os.path.join(TOOLS, 'scenes', 'fermi3', 'render.py'))
    F3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F3)
    S3 = F3.S3
    BW, BH = 1300, 2310
    img = F3.post(F3.sky_bg(S3.vec(266, -29), 78, glow=0.3))          # the Milky Way's heart, as in our other videos (RGB)
    img = cv2.resize(np.clip(np.asarray(img, np.float32), 0, 1), (BW, BH), interpolation=cv2.INTER_CUBIC)[..., ::-1]   # -> BGR
    img = np.ascontiguousarray(img).astype(np.float32)
    np.save(p, img); return img

BODY = SMASK = SHADOW = BG = None
def init():
    global BODY, SMASK, SHADOW, BG
    cv2.setNumThreads(1)
    BODY, SMASK, SHADOW = phone_layers()
    BG = backdrop()

def draw(i):
    t = i / FPS
    # backdrop: a slow drift and zoom over the whole video
    u = t / DUR
    s = 1.0 + 0.08 * u; ox = 60 + 80 * u; oy = 120 + 120 * u
    M = np.float32([[s, 0, -ox * s], [0, s, -oy * s]])
    bg = cv2.warpAffine(BG, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    bg = bg * 0.42
    scr, (zs, fx, fy) = screen_at(t)
    # the camera works inside the screen, like a zoomed screen recording: the phone stays where it is, clear of the
    # captions, and the picture in it leans in on what is being tapped (the focus drawn part of the way to the middle)
    if zs > 1.001:
        px, py = fx * K, fy * K
        m = min(1.0, (zs - 1) / 0.5) * 0.85
        cx, cy = px + (SW / 2 - px) * m, py + (SH * 0.45 - py) * m
        A = np.float32([[zs, 0, cx - zs * px], [0, zs, cy - zs * py]])
        scr = cv2.warpAffine(scr, A, (SW, SH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    layer = np.zeros((H, W, 3), np.float32); layer[SY:SY + SH, SX:SX + SW] = np.clip(scr, 0, 1)
    rgb = layer * SMASK[..., None] * (1 - BODY[..., 3:4]) + BODY[..., :3] * BODY[..., 3:4]
    alpha = np.clip(SMASK + BODY[..., 3], 0, 1)
    out = bg * (1 - 0.65 * SHADOW[..., None])
    out = out * (1 - alpha[..., None]) + rgb
    out = np.clip(out, 0, 1)
    cv2.imwrite(os.path.join(FR, f'f_{i:05d}.jpg'), (out * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    return i

if __name__ == '__main__':
    os.makedirs(FR, exist_ok=True)
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    sel = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else list(range(int(DUR * FPS)))
    init()                                            # the backdrop once, before the workers share it
    with Pool(workers, initializer=init) as p:
        for n, _ in enumerate(p.imap(draw, sel, chunksize=8)):
            if n % 300 == 0: print(n, '/', len(sel), flush=True)
    print('done', len(sel))

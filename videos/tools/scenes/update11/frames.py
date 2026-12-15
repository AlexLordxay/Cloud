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
DUR = 71.5

# ---- layout: the screen 600 × 1298 (390 × 844 CSS px × 1.5385), its top at y 540
SW, SH = 600, 1298
SX, SY = (W - SW) // 2, 540
K = SW / 390.0                                         # CSS px -> frame px
BEZ, RIM = 16, 7                                      # black bezel, metal rim

# ---- the timeline: (clip, video start, video end, clip offset s, camera keys [(clip t, scale, fx, fy CSS)], kind, fade-in s)
# kind 'phone': the recording in the phone; 'full': the same site full-frame 9:16 (its buttons hidden) for the 3D moments.
# A clip fades in from its start over its fade-in; it is drawn until its end (= when the next one has fully faded in).
TL = [
    ('A', 0.0, 4.51, 0.0, [(0, 1.0, 195, 500), (4.4, 1.07, 195, 470)], 'phone', 0),
    ('B', 4.40, 21.13, 0.0, [(0, 1.0, 195, 422), (9.4, 1.0, 195, 422), (10.3, 1.36, 140, 560), (11.9, 1.36, 140, 560),
                             (12.7, 1.22, 175, 610), (15.5, 1.22, 175, 610), (16.3, 1.0, 195, 450)], 'phone', 0.22),
    ('E', 21.02, 24.71, 0.0, [(0, 1.0, 195, 430), (3.4, 1.12, 195, 420)], 'phone', 0.22),
    ('F', 24.60, 29.44, 0.0, [(0, 1.0, 195, 422), (1.2, 1.0, 195, 422), (2.4, 1.4, 150, 150), (5.0, 1.4, 150, 150)], 'phone', 0.22),
    ('F2', 29.33, 31.21, 0.0, [(0, 1.0, 195, 422)], 'phone', 0.22),
    ('G', 31.10, 33.40, 0.0, [(0, 1.15, 175, 430), (1.4, 1.15, 175, 430), (2.2, 1.0, 195, 422)], 'phone', 0.22),
    ('GF', 32.70, 39.90, 1.60, [(1.6, 1.0), (8.3, 1.08)], 'full', 0.7),
    ('H', 39.40, 40.54, 0.0, [(0, 1.0, 195, 422), (0.7, 1.4, 300, 90), (1.2, 1.4, 300, 90)], 'phone', 0.5),
    ('H2', 40.43, 45.50, 0.0, [(0, 1.0, 195, 422), (4.3, 1.04, 195, 422)], 'phone', 0.22),
    ('IF_sun', 44.90, 49.16, 0.0, [(0, 1.0), (4.2, 1.1)], 'full', 0.6),
    ('IF_jupiter', 49.05, 50.21, 0.0, [(0, 1.0), (1.3, 1.06)], 'full', 0.22),
    ('IF_saturn', 50.10, 52.51, 0.0, [(0, 1.0), (2.4, 1.08)], 'full', 0.22),     # «…й Сатурна течуть за справжніми вітрами»
    ('IF_mars', 52.10, 53.29, 0.0, [(0, 1.0), (1.9, 1.08)], 'full', 0.4),          # «а Марс…» (52.75–53.19)
    ('IF_mercury', 52.98, 56.29, 0.0, [(0, 1.0), (3.4, 1.1)], 'full', 0.3),        # «…і Меркурій отримали справжній рельєф» (53.2–55.63)
    ('K', 55.78, 65.74, 0.0, [(0, 1.0, 195, 422), (6.6, 1.0, 195, 440), (7.3, 1.2, 195, 430), (9.6, 1.2, 195, 430)], 'phone', 0.5),   # support (voice 56.17–64.72)
    ('JF', 65.23, DUR, 0.0, [(0, 1.0), (8.4, 1.05)], 'full', 0.5),                 # «Посилання — у профілі…» (65.27)
]
XF = 0.22
# each clip is drawn until the next one has fully faded in
TL = [c[:2] + ((TL[n + 1][1] + TL[n + 1][6] + 0.01) if n + 1 < len(TL) else DUR,) + c[3:] for n, c in enumerate(TL)]

def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

_meta, _cache = {}, {}
def meta(clip):
    if clip not in _meta: _meta[clip] = json.load(open(os.path.join(SCR, clip, 'taps.json')))
    return _meta[clip]
# a real tap on a link starts loading the next page: from there the clip holds its last frame before it
HOLD_FROM = {'B': 496, 'F': 140, 'H': 29}
def shot(clip, t):
    """the clip's screen at clip time t (held on its last frame), with tap ripples, as a 600 × 1298 BGR float image"""
    m = meta(clip)
    i = min(m['frames'] - 1, HOLD_FROM.get(clip, 10 ** 6), max(0, int(round(t * FPS))))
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

def camera(keys, t):
    if t <= keys[0][0]: return keys[0][1:]
    for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
        if t < t1:
            u = ease((t - t0) / (t1 - t0)); return tuple(a[k] + (b[k] - a[k]) * u for k in range(len(a)))
    return keys[-1][1:]

def full_shot(clip, t, zs):
    """a full-frame clip at clip time t, leaning in by zs about the middle (BGR float)"""
    m = meta(clip)
    i = min(m['frames'] - 1, max(0, int(round(t * FPS))))
    im = cv2.imread(os.path.join(SCR, clip, f'f_{i:04d}.jpg')).astype(np.float32) / 255
    if im.shape[1] != W or im.shape[0] != H: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    if zs > 1.001:
        A = np.float32([[zs, 0, W / 2 * (1 - zs)], [0, zs, H * 0.5 * (1 - zs)]])
        im = cv2.warpAffine(im, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return im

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

def phone_frame(bg, scr, zs, fx, fy, grow):
    """the phone over the backdrop with this screen; the camera inside the screen; grow > 1: the whole phone scales up
    (towards / away from a full-frame shot)"""
    if zs > 1.001:
        px, py = fx * K, fy * K
        m = min(1.0, (zs - 1) / 0.5) * 0.85
        cx, cy = px + (SW / 2 - px) * m, py + (SH * 0.45 - py) * m
        # (kept so the enlarged picture always covers the whole screen: no smeared edge rows)
        tx = min(0.0, max(SW - zs * SW, cx - zs * px)); ty = min(0.0, max(SH - zs * SH, cy - zs * py))
        A = np.float32([[zs, 0, tx], [0, zs, ty]])
        scr = cv2.warpAffine(scr, A, (SW, SH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    layer = np.zeros((H, W, 3), np.float32); layer[SY:SY + SH, SX:SX + SW] = np.clip(scr, 0, 1)
    rgb = layer * SMASK[..., None] * (1 - BODY[..., 3:4]) + BODY[..., :3] * BODY[..., 3:4]
    alpha = np.clip(SMASK + BODY[..., 3], 0, 1)
    shadow = SHADOW
    if grow > 1.001:
        cx, cy = W / 2, SY + SH / 2
        A = np.float32([[grow, 0, cx * (1 - grow)], [0, grow, cy * (1 - grow)]])
        rgb = cv2.warpAffine(rgb, A, (W, H), flags=cv2.INTER_LINEAR)
        alpha = cv2.warpAffine(alpha, A, (W, H), flags=cv2.INTER_LINEAR)
        shadow = cv2.warpAffine(shadow, A, (W, H), flags=cv2.INTER_LINEAR)
    out = bg * (1 - 0.65 * shadow[..., None])
    return out * (1 - alpha[..., None]) + rgb

def draw(i):
    t = i / FPS
    # backdrop: a slow drift and zoom over the whole video
    u = t / DUR
    s = 1.0 + 0.08 * u; ox = 60 + 80 * u; oy = 120 + 120 * u
    M = np.float32([[s, 0, -ox * s], [0, s, -oy * s]])
    bg = cv2.warpAffine(BG, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * 0.42
    act = [(n, c) for n, c in enumerate(TL) if c[1] <= t < c[2]]
    out = None
    for k, (n, (clip, a, b, off, keys, kind, xf)) in enumerate(act):
        ct = t - a + off
        w = 1.0 if (out is None or xf <= 0) else ease((t - a) / xf)
        if kind == 'full':
            img = full_shot(clip, ct, camera(keys, ct)[0])
        else:
            zs, fx, fy = camera(keys, ct)
            # into a full-frame shot: the phone grows as that shot fades in; out of one: it settles back from big
            nxt = act[k + 1][1] if k + 1 < len(act) else None
            grow = 1.0
            if nxt and nxt[5] == 'full': grow += 0.45 * ease((t - nxt[1]) / nxt[6])
            if n > 0 and TL[n - 1][5] == 'full': grow += 0.35 * (1 - ease((t - a) / xf))
            img = phone_frame(bg, shot(clip, ct), zs, fx, fy, grow)
        out = img if out is None else out * (1 - w) + img * w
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

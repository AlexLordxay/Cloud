# «Перша зоря Святвечора» — the drawn (not photographed) pictures: Capella as it is (two yellow giants close together
# and a pair of red dwarfs far off, the Sun to scale), and the three guesses at the Star of Bethlehem over the
# village sky (Jupiter and Saturn closing in, a comet, a nova). All of it is labelled as an illustration on screen.
import math
import numpy as np
import cv2

def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

_TEX = {}
def granules(seed, n=1024):
    """a granulation texture (convection cells): a few octaves of blurred noise, cells brighter in the middle"""
    if seed in _TEX: return _TEX[seed]
    rng = np.random.default_rng(seed)
    acc = np.zeros((n, n), np.float32)
    for k, (cells, w) in enumerate(((96, 1.0), (48, 0.6), (16, 0.35), (6, 0.25))):
        a = rng.random((cells, cells)).astype(np.float32)
        a = cv2.resize(a, (n, n), interpolation=cv2.INTER_CUBIC)
        acc += a * w
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    _TEX[seed] = acc
    return acc

def star_disc(img, cx, cy, R, col, t, seed, spin=0.03, glow=1.0, depth_dim=1.0):
    """a star seen up close: granulated, limb-darkened, a soft corona and glare round it (linear light, added)"""
    H, W = img.shape[:2]
    pad = int(R * 3.5) + 4
    x0, y0, x1, y1 = max(0, int(cx - pad)), max(0, int(cy - pad)), min(W, int(cx + pad)), min(H, int(cy + pad))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    nx = (xx + 0.5 - cx) / R; ny = (yy + 0.5 - cy) / R
    r2 = nx * nx + ny * ny; r = np.sqrt(r2)
    inside = r2 < 1.0
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    lon = (np.arctan2(nx, nz) / (2 * math.pi) + t * spin) % 1.0; lat = np.arcsin(np.clip(ny, -1, 1)) / math.pi + 0.5
    tex = granules(seed)
    g = cv2.remap(tex, (lon * 1023).astype(np.float32), (lat * 1023).astype(np.float32), cv2.INTER_LINEAR)
    mu = nz
    limb = 1 - 0.62 * (1 - mu) - 0.18 * (1 - mu) ** 2                    # limb darkening (solar-like)
    g = np.clip((g - 0.5) * 1.6 + 0.5, 0, 1)
    surf = limb * (0.72 + 0.56 * g) * np.clip((1 - r) * R / 1.2 + 0.5, 0, 1)
    col = np.asarray(col, np.float32)
    # the limb also gets redder (cooler layers seen there)
    tint = col * (1 - 0.25 * (1 - mu))[..., None] + np.array([0.0, -0.05, -0.12], np.float32) * (1 - mu)[..., None]
    lay = surf[..., None] * tint * 1.25 * depth_dim
    # the corona and the glare (outside the disc, falling off)
    out = np.clip(r - 1.0, 0, None)
    edge = np.clip(1 - r / (pad / R), 0, 1) ** 2                         # to nothing at the patch's edge (no box)
    halo = (np.exp(-out / 0.05) * 0.45 + np.exp(-out / 0.30) * 0.16 + np.exp(-out / 1.1) * 0.05) * edge
    lay += (halo * glow)[..., None] * col
    img[y0:y1, x0:x1] += lay

def space_bg(W, H, seed=5):
    rng = np.random.default_rng(seed)
    img = np.zeros((H, W, 3), np.float32)
    yy = np.linspace(0, 1, H)[:, None, None]
    img += np.array([0.004, 0.006, 0.014], np.float32) * (1.0 - 0.4 * yy)
    # a faint band of the Milky Way, diagonal
    yy2, xx2 = np.mgrid[0:H, 0:W].astype(np.float32)
    d = (xx2 * 0.55 + yy2 * 0.83 - 1250) / 260
    neb = cv2.resize(rng.random((H // 40, W // 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    img += (np.exp(-d * d) * (0.5 + 0.8 * neb) * 0.010)[..., None] * np.array([0.8, 0.85, 1.0], np.float32)
    n = 1400
    xs = rng.uniform(0, W, n); ys = rng.uniform(0, H, n); m = rng.uniform(0, 1, n) ** 4
    lay = np.zeros((H, W, 3), np.float32)
    for x, y, b, c in zip(xs, ys, m, rng.uniform(0, 1, n)):
        col = np.array([0.8, 0.88, 1.0]) * (1 - c) + np.array([1.0, 0.85, 0.65]) * c
        cv2.circle(lay, (int(x * 8), int(y * 8)), int(4 + 6 * b), tuple(float(v) for v in col * (0.02 + 0.25 * b)), -1, cv2.LINE_AA, 3)
    img += cv2.GaussianBlur(lay, (0, 0), 0.7)
    return img

_BG = None
def capella(t, u, W=1080, H=1920):
    """Capella up close. t: video seconds (for the surfaces' slow churn), u: 0..1 through the shot.
    The two giants: Aa (G8 III, 11.98 R☉, a deeper yellow) and Ab (G0 III, 8.83 R☉, paler) — their sizes to scale with
    each other and with the Sun beside them; the distances are not to scale. Returns (linear RGB, label positions)."""
    global _BG
    if _BG is None: _BG = space_bg(W, H)
    img = _BG.copy()
    # the camera eases back from the glare we zoomed into
    z = 1.0 + 0.9 * (1 - sm(u / 0.22)) ** 2
    cx0, cy0 = 540, 930
    # the pair turns slowly round its middle (orbit seen at a slant)
    th = math.radians(200 + 18 * u)
    sep = 290
    ax, ay, az_ = math.cos(th) * sep, math.sin(th) * sep * 0.32, math.sin(th)
    pos = [(cx0 + ax * z, cy0 + ay * z, 230 * z, (1.0, 0.66, 0.30), 11, az_),
           (cx0 - ax * z, cy0 - ay * z, 170 * z, (1.0, 0.80, 0.50), 12, -az_)]
    lab = {}
    for (x, y, R, col, seed, d) in sorted(pos, key=lambda p: -p[5]):     # the far one first
        star_disc(img, x, y, R, col, t, seed, spin=0.012, glow=1.0)
    lab['Aa'] = (pos[0][0], pos[0][1], pos[0][2]); lab['Ab'] = (pos[1][0], pos[1][1], pos[1][2])
    # the Sun to the same scale (230 px = 11.98 R☉ -> R☉ ≈ 19 px), lower left
    rs = 230 / 11.98 * z
    sx, sy = 205, 1300
    star_disc(img, sx, sy, rs, (1.0, 0.86, 0.60), t, 13, spin=0.02, glow=0.7)
    lab['sun'] = (sx, sy, rs)
    # the red dwarfs H and L, a pale pair far off (upper right), fading in later
    k = sm((u - 0.79) / 0.08)
    if k > 0:
        for (x, y, R) in ((900, 470, 7.5), (930, 492, 6.0)):
            star_disc(img, x, y, R * z, (1.0, 0.42, 0.22), t, 14, glow=1.6 * k, depth_dim=k)
        lab['dwarfs'] = (915, 481, k)
    # the glare we come out of (the end of the zoom into the point of light)
    fl = (1 - sm(u / 0.14)) ** 1.5
    if fl > 0:
        yy, xx = np.ogrid[0:H, 0:W]
        r2 = (xx - cx0) ** 2 + (yy - cy0) ** 2
        img += (np.exp(-r2 / (2 * 70.0 ** 2)) * 3.0 * fl + np.exp(-r2 / (2 * 220.0 ** 2)) * 0.25 * fl)[..., None] * np.array([1.0, 0.86, 0.66], np.float32)
    return img, lab

# ---------------------------------------------------------------- the Star of Bethlehem guesses (over the sky)
def bethlehem(img, t, u, W, H, cx=560, cy=560):
    """drawn into the linear sky of a frame: 0..0.44 Jupiter and Saturn drawing together, 0.42..0.64 a comet,
    0.62..1 a nova flaring up. u: 0..1 through the part of the voice that names them. Returns label anchors."""
    lab = {}
    yy, xx = np.ogrid[0:H, 0:W]
    def dot(x, y, b, col, s=2.2, spikes=0.0):
        r2 = (xx - x) ** 2 + (yy - y) ** 2
        g = np.exp(-r2 / (2 * s * s)) * b + np.exp(-r2 / (2 * (s * 7) ** 2)) * b * 0.06
        if spikes > 0:
            dx = np.abs(xx - x).astype(np.float32); dy = np.abs(yy - y).astype(np.float32)
            g = g + (np.exp(-dx / 1.1) * np.exp(-dy / 55) + np.exp(-dy / 1.1) * np.exp(-dx / 55)) * spikes * b * 0.08
        img[:] += g[..., None] * np.asarray(col, np.float32)
    # 1) the conjunction: two points slide together
    a1 = sm(u / 0.06) * (1 - sm((u - 0.40) / 0.05))
    if a1 > 0:
        k = sm(u / 0.40)
        sep = 70 * (1 - k) + 16
        dot(cx - sep / 2, cy + sep * 0.25, 2.2 * a1, (1.0, 0.95, 0.86), 3.2, 1.6)      # Jupiter
        dot(cx + sep / 2, cy - sep * 0.25, 1.2 * a1, (1.0, 0.86, 0.62), 2.7, 1.0)     # Saturn
        lab['conj'] = (cx, cy, a1)
    # 2) a comet: the head and a long, faintly curved tail away from (an imagined) Sun below the horizon
    a2 = sm((u - 0.42) / 0.05) * (1 - sm((u - 0.62) / 0.05))
    if a2 > 0:
        hx, hy = cx - 40, cy + 40
        tail = np.zeros((H, W), np.float32)
        L = 420
        for i in range(60):
            f = i / 59
            px = hx + f * L * 0.85 + 30 * f * f; py = hy - f * L * 0.52
            cv2.circle(tail, (int(px * 4), int(py * 4)), int((3 + 26 * f) * 4), float((1 - f) ** 1.4 * 0.16), -1, cv2.LINE_AA, 2)
        tail = cv2.GaussianBlur(tail, (0, 0), 6)
        img[:] += (tail * a2)[..., None] * np.array([0.75, 0.88, 1.0], np.float32)
        dot(hx, hy, 1.5 * a2, (0.85, 1.0, 0.95), 3.6, 0.6)
        lab['comet'] = (hx, hy, a2)
    # 3) a nova: a faint point that flares up
    a3 = sm((u - 0.63) / 0.05)
    if a3 > 0:
        b = 0.2 + 2.6 * sm((u - 0.67) / 0.14) * (0.92 + 0.08 * math.sin(t * 11))
        dot(cx + 10, cy - 10, b * a3, (0.92, 0.95, 1.0), 3.0, 2.2)
        lab['nova'] = (cx + 10, cy - 10, a3)
    return lab

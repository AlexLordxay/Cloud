# «Перша зоря Святвечора» — the snowy Ukrainian village at dusk, looking east (Kyiv, 24 Dec 2026, ~16:40).
# A layered 2.5D painting in numpy/cv2 (HDR, then a soft filmic tone curve): the twilight sky with the Earth's shadow
# and the Belt of Venus over the eastern horizon, the real bright stars (Capella in the north-east), the full Moon
# rising over a far forested ridge, white-washed хати under thick snow with warm windows and chimney smoke, a wattle
# fence (тин), a well sweep (журавель), snowy firs, falling snow.
#   python3 village.py [t] -> work/christmas/village_<t>.jpg
import math, os, sys
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(TOOLS, 'work', 'christmas'); os.makedirs(WORK, exist_ok=True)
W, H = 1080, 1920
SS = 4                       # sub-pixel shift for anti-aliased polygons
HOR = 1060                   # the horizon line (px)
PPD = 26.0                   # px per degree (sky)
AZ0 = 62.0                   # azimuth of the frame's centre (east-north-east)

def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def poly(layer, pts, val=1.0):
    p = (np.asarray(pts, np.float64) * (1 << SS)).astype(np.int32)
    cv2.fillPoly(layer, [p], val, lineType=cv2.LINE_AA, shift=SS)

def mask_of(pts):
    m = np.zeros((H, W), np.float32); poly(m, pts, 1.0); return m

def over(img, col, m):
    m = m[..., None] if m.ndim == 2 else m
    img[:] = img * (1 - m) + np.asarray(col, np.float32) * m

def add_glow(img, x, y, r, col, gain):
    yy, xx = np.ogrid[0:H, 0:W]
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    img += (np.exp(-d2 / (2 * r * r)) * gain)[..., None] * np.asarray(col, np.float32)

def noise1(x, seed, octaves=((60, 1.0), (23, 0.45), (9, 0.2), (3.5, 0.08))):
    rng = np.random.default_rng(seed); v = np.zeros_like(x, dtype=np.float64)
    for l, a in octaves:
        ph = rng.uniform(0, 100); v += a * np.sin(x / l + ph) * np.cos(x / (l * 1.7) + ph * 0.7)
    return v

def alt_to_y(alt): return HOR - alt * PPD
def az_to_x(az, alt=0.0): return W / 2 + (az - AZ0) * PPD * math.cos(math.radians(alt))

# ---------------------------------------------------------------- sky
def sky(t):
    y = np.arange(H, dtype=np.float32)[:, None]
    alt = (HOR - y) / PPD                                # degrees above the horizon
    # deep blue above; the Belt of Venus (pink) 7–20°; the Earth's shadow (grey-blue) below ~6°
    top = np.array([0.004, 0.008, 0.035]); mid = np.array([0.016, 0.030, 0.090])
    belt = np.array([0.110, 0.050, 0.075]); shadow = np.array([0.026, 0.032, 0.070])
    k_top = sm((alt - 14) / 26)
    base = mid * (1 - k_top) + top * k_top
    b = np.exp(-((alt - 10.5) / 5.5) ** 2)
    base = base * (1 - b * 0.7) + belt * b
    s = sm((7.5 - alt) / 5)
    base = base * (1 - s) + shadow * s
    img = np.broadcast_to(base[:, None, :] if base.ndim == 2 else base, (H, W, 3)).astype(np.float32).copy()
    img = np.repeat(base[:, None, :], W, axis=1).astype(np.float32) if base.shape[1] == 3 else img
    # a little lighter towards the west side of the frame (right is south-east: darker) — keep subtle
    xx = np.arange(W, dtype=np.float32)[None, :, None] / W
    img *= (1.04 - 0.08 * xx)
    return img

BRIGHT = [  # name, RA h, Dec°, mag — for the sky at 16:40 (alt/az from astronomy-engine, Kyiv)
]
def stars(img, t, gain=1.0):
    # real alt/az of the brighter stars at 16:40 local; fainter ones random (in twilight only the bright show)
    S = [('Capella', 31.0, 53.5, 0.08), ('Aldebaran', 15.5, 83.0, 0.85), ('Elnath', 20.5, 66.0, 1.65), ('Menkalinan', 33.5, 45.0, 1.9),
         ('Pleiades', 26.0, 92.0, 1.6), ('Mirfak', 49.0, 50.0, 1.8), ('Algol', 45.5, 67.0, 2.1), ('Hamal', 39.5, 108.0, 2.0)]
    lay = np.zeros((H, W, 3), np.float32)
    for name, alt, az, mag in S:
        x, y = az_to_x(az, alt), alt_to_y(alt)
        if not (0 <= x < W and 0 <= y < HOR - 40): continue
        b = 10 ** (-0.4 * (mag - 0.0)) * gain
        tw = 1 + 0.12 * math.sin(t * 7.3 + x)
        col = (1.0, 0.92, 0.72) if name in ('Capella', 'Aldebaran') else (0.85, 0.9, 1.0)
        cv2.circle(lay, (int(x * 16), int(y * 16)), int(16 * (1.4 + 1.6 * min(b, 1.2) ** 0.5)), tuple(float(c * b * tw * 1.4) for c in col), -1, cv2.LINE_AA, 4)
    rng = np.random.default_rng(4)
    n = 260; xs = rng.uniform(0, W, n); ys = rng.uniform(0, HOR - 260, n); m = rng.uniform(2.3, 4.2, n)
    for x, y, mg in zip(xs, ys, m):
        b = 10 ** (-0.4 * mg) * 1.4 * gain * (1 - y / HOR) ** 0.5
        cv2.circle(lay, (int(x * 16), int(y * 16)), 16, (b * 0.9, b * 0.95, b), -1, cv2.LINE_AA, 4)
    img += cv2.GaussianBlur(lay, (0, 0), 0.8) * 1.3 + cv2.GaussianBlur(lay, (0, 0), 6) * 0.9

def moon(img, t, alt=3.6, az=54.5):
    x, y = az_to_x(az, alt), alt_to_y(alt)
    r = 0.26 * PPD * 1.0
    add_glow(img, x, y, r * 7, (0.9, 0.55, 0.32), 0.10)
    add_glow(img, x, y, r * 2.2, (1.0, 0.62, 0.35), 0.35)
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    disc = np.clip(r + 0.5 - d, 0, 1)
    rng = np.random.default_rng(9)
    tex = 0.85 + 0.15 * np.sin((xx - x) * 0.9 + 1) * np.cos((yy - y) * 1.1)
    over(img, np.array([1.9, 1.05, 0.55], np.float32), (disc * 1.0))
    return x, y

# ---------------------------------------------------------------- land
def ridge_y(x, base, amp, seed):
    return base + amp * noise1(x, seed)

def far_ridge(img):
    x = np.arange(W, dtype=np.float64)
    # far forested hill with a jagged top of tree crowns, hazy (in the Earth's shadow light)
    y0 = ridge_y(x, HOR - 18, 14, 1) + 9 * np.abs(noise1(x, 2, ((2.2, 1.0), (1.1, 0.6)))) * -1
    yy = np.arange(H)[:, None]
    m = (yy > y0[None, :]).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 0.7)
    over(img, (0.012, 0.016, 0.034), m)
    # nearer ridge: snowy fields with forest strips
    y1 = ridge_y(x, HOR + 26, 22, 3)
    m1 = cv2.GaussianBlur((yy > y1[None, :]).astype(np.float32), (0, 0), 0.8)
    over(img, (0.030, 0.037, 0.075), m1)
    # forest strip along it (dark crowns)
    y2 = y1 + 4 - 10 * np.abs(noise1(x, 5, ((1.8, 1.0), (0.9, 0.5))))
    band = ((yy > y2[None, :]) & (yy < y1[None, :] + 26)).astype(np.float32)
    band *= (noise1(x, 8, ((70, 1.0), (25, 0.5)))[None, :] > -0.2)
    over(img, (0.008, 0.011, 0.022), cv2.GaussianBlur(band, (0, 0), 0.8))

def ground(img):
    # the village's snowy slope: brighter where it faces the sky, a gentle swell, the moonlit/skylit snow
    y = np.arange(H, dtype=np.float32)[:, None]; x = np.arange(W, dtype=np.float32)[None, :]
    gy = HOR + 70 + 30 * np.sin(x / 260 + 0.5)
    m = sm((y - gy) / 3)
    k = np.clip((y - gy) / (H - gy), 0, 1)
    col_far = np.array([0.040, 0.050, 0.098], np.float32); col_near = np.array([0.060, 0.072, 0.135], np.float32)
    snow = col_far * (1 - k[..., None]) + col_near * k[..., None]
    snow = snow * (1 + 0.06 * np.sin(x / 90 + y / 40)[..., None])
    img[:] = img * (1 - m[..., None]) + snow * m[..., None]
    return gy

# ---------------------------------------------------------------- the хата
WARM = np.array([1.0, 0.40, 0.09], np.float32)
def hata(img, light, cx, base, s, flip=False, win_on=(1, 1), door=True, chimney=True, glow=1.0):
    """a white-washed house (хата) under a thick snowy hip roof, seen nearly front-on; cx, base: the wall's bottom centre"""
    w, h = 250 * s, 100 * s
    x0, x1 = cx - w / 2, cx + w / 2
    # the wall (white-wash in the blue dusk), a little lighter at the left (towards the west glow)
    wall = mask_of([(x0, base), (x1, base), (x1, base - h), (x0, base - h)])
    over(img, (0.085, 0.092, 0.150), wall)
    # the roof: thatch under snow, a hip roof — a trapezoid, the snow cap thick and rounded, an overhang
    ov = 24 * s; rh = 135 * s
    roof = [(x0 - ov, base - h + 4 * s), (x1 + ov, base - h + 4 * s), (x1 - 40 * s, base - h - rh), (x0 + 40 * s, base - h - rh)]
    over(img, (0.090, 0.105, 0.180), mask_of(roof))
    # the snow cap's lit upper part and its rounded front edge
    cap = [(x0 - ov - 6 * s, base - h + 6 * s), (x1 + ov + 6 * s, base - h + 6 * s), (x1 + ov, base - h - 6 * s), (x0 - ov, base - h - 6 * s)]
    over(img, (0.110, 0.125, 0.205), mask_of(cap))
    hi = [(x0 + 40 * s, base - h - rh), (x1 - 40 * s, base - h - rh), (x1 - 52 * s, base - h - rh + 12 * s), (x0 + 52 * s, base - h - rh + 12 * s)]
    over(img, (0.130, 0.150, 0.240), mask_of(hi))
    # the shadow under the eaves
    eave = mask_of([(x0, base - h + 6 * s), (x1, base - h + 6 * s), (x1, base - h + 20 * s), (x0, base - h + 20 * s)])
    over(img, (0.045, 0.05, 0.085), cv2.GaussianBlur(eave, (0, 0), 3 * s) * 0.8)
    # windows: small, four panes, warm; light spills on the wall and the snow
    wx = [x0 + 0.27 * w, x0 + 0.73 * w] if not flip else [x0 + 0.30 * w, x0 + 0.70 * w]
    ww, wh = 34 * s, 40 * s; wy = base - h * 0.62
    for on, xx_ in zip(win_on, wx):
        frame = mask_of([(xx_ - ww / 2 - 4 * s, wy - wh / 2 - 4 * s), (xx_ + ww / 2 + 4 * s, wy - wh / 2 - 4 * s), (xx_ + ww / 2 + 4 * s, wy + wh / 2 + 4 * s), (xx_ - ww / 2 - 4 * s, wy + wh / 2 + 4 * s)])
        over(img, (0.07, 0.055, 0.05), frame)
        if on:
            pane = mask_of([(xx_ - ww / 2, wy - wh / 2), (xx_ + ww / 2, wy - wh / 2), (xx_ + ww / 2, wy + wh / 2), (xx_ - ww / 2, wy + wh / 2)])
            yy = np.arange(H, dtype=np.float32)[:, None]
            grad = 1.25 - 0.45 * np.clip((yy - (wy - wh / 2)) / wh, 0, 1)
            img += (pane * grad)[..., None] * WARM * 1.05 * glow
            light[:] += pane * glow * 1.0
            # the mullions
            mul = mask_of([(xx_ - 1.6 * s, wy - wh / 2), (xx_ + 1.6 * s, wy - wh / 2), (xx_ + 1.6 * s, wy + wh / 2), (xx_ - 1.6 * s, wy + wh / 2)])
            mul += mask_of([(xx_ - ww / 2, wy - 1.6 * s), (xx_ + ww / 2, wy - 1.6 * s), (xx_ + ww / 2, wy + 1.6 * s), (xx_ - ww / 2, wy + 1.6 * s)])
            over(img, (0.12, 0.06, 0.03), np.clip(mul, 0, 1) * 0.9)
            # the pool of light on the snow in front
            add_glow(img, xx_, base + 30 * s, 46 * s, WARM, 0.07 * glow)
            add_glow(img, xx_, wy, 26 * s, WARM, 0.05 * glow)
    if door:
        dx = cx + (0.02 if not flip else -0.02) * w
        d = mask_of([(dx - 20 * s, base), (dx + 20 * s, base), (dx + 20 * s, base - 64 * s), (dx - 20 * s, base - 64 * s)])
        over(img, (0.05, 0.04, 0.045), d)
    # a snowdrift along the wall's foot
    drift = mask_of([(x0 - 30 * s, base + 10 * s), (x1 + 30 * s, base + 10 * s), (x1 + 10 * s, base - 8 * s), (x0 - 10 * s, base - 8 * s)])
    over(img, (0.070, 0.082, 0.145), cv2.GaussianBlur(drift, (0, 0), 4 * s))
    top = None
    if chimney:
        chx = cx + (0.18 if not flip else -0.18) * w; cy0 = base - h - rh * 0.62
        ch = mask_of([(chx - 9 * s, cy0 + 10 * s), (chx + 9 * s, cy0 + 10 * s), (chx + 9 * s, cy0 - 30 * s), (chx - 9 * s, cy0 - 30 * s)])
        over(img, (0.10, 0.08, 0.09), ch)
        capm = mask_of([(chx - 12 * s, cy0 - 30 * s), (chx + 12 * s, cy0 - 30 * s), (chx + 9 * s, cy0 - 38 * s), (chx - 9 * s, cy0 - 38 * s)])
        over(img, (0.13, 0.15, 0.24), capm)
        top = (chx, cy0 - 38 * s)
    return top

def smoke(img, x0, y0, s, t, seed):
    # wood smoke: soft puffs rising and widening, drifting with a light breeze to the right; lit faintly by the sky
    rng = np.random.default_rng(seed)
    lay = np.zeros((H, W), np.float32)
    n = 26
    for i in range(n):
        age = ((t * 0.12 + i / n) % 1.0)
        h = age * 260 * s
        x = x0 + (age ** 1.6) * 120 * s + 10 * s * math.sin(age * 9 + seed + t * 0.3)
        y = y0 - h
        r = (6 + age * 40) * s
        a = (1 - age) ** 1.3 * 0.55 * min(1.0, age * 8)
        cv2.circle(lay, (int(x * 4), int(y * 4)), int(r * 4), a, -1, cv2.LINE_AA, 2)
    lay = cv2.GaussianBlur(lay, (0, 0), 7 * s + 2)
    over(img, (0.075, 0.080, 0.125), np.clip(lay, 0, 0.75))

def fence(img, y_base, x_from, x_to, s, seed):
    # a wattle fence (тин): stakes, woven rods, a ridge of snow on top
    rng = np.random.default_rng(seed)
    hgt = 70 * s
    col = (0.035, 0.028, 0.030)
    m = np.zeros((H, W), np.float32)
    x = x_from
    while x < x_to:
        poly(m, [(x - 2.4 * s, y_base + 4 * s), (x + 2.4 * s, y_base + 4 * s), (x + 2.0 * s, y_base - hgt - 8 * s), (x - 2.0 * s, y_base - hgt - 8 * s)])
        x += rng.uniform(26, 34) * s
    for k in range(7):
        yy = y_base - 6 * s - k * hgt / 7
        pts = [(xx, yy + 2.2 * s * math.sin(xx / (9 * s) + k)) for xx in np.linspace(x_from, x_to, 60)]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            cv2.line(m, (int(a * 16), int(b * 16)), (int(c * 16), int(d * 16)), 1.0, max(1, int(3.2 * s * 16 / 16)), cv2.LINE_AA, 4)
    over(img, col, np.clip(m, 0, 1))
    snow = np.zeros((H, W), np.float32)
    pts = np.array([(xx, y_base - hgt - 4 * s + 1.5 * s * math.sin(xx / 13)) for xx in np.linspace(x_from, x_to, 80)])
    for (a, b), (c, d) in zip(pts, pts[1:]):
        cv2.line(snow, (int(a * 16), int(b * 16)), (int(c * 16), int(d * 16)), 1.0, max(1, int(5 * s)), cv2.LINE_AA, 4)
    over(img, (0.12, 0.14, 0.23), np.clip(cv2.GaussianBlur(snow, (0, 0), 0.8), 0, 1))

def well(img, x, base, s):
    # the well sweep (журавель): a forked post, a long pole on a pivot, a rope with a bucket; a small log well
    m = np.zeros((H, W), np.float32)
    poly(m, [(x - 4 * s, base), (x + 4 * s, base), (x + 3 * s, base - 150 * s), (x - 3 * s, base - 150 * s)])
    px, py = x, base - 150 * s
    a = math.radians(28)
    L1, L2 = 90 * s, 230 * s
    ex, ey = px - L1 * math.cos(a), py + L1 * math.sin(a)
    tx, ty = px + L2 * math.cos(a), py - L2 * math.sin(a)
    cv2.line(m, (int(ex * 16), int(ey * 16)), (int(tx * 16), int(ty * 16)), 1.0, max(1, int(4 * s)), cv2.LINE_AA, 4)
    bx = tx; cv2.line(m, (int(tx * 16), int(ty * 16)), (int(bx * 16), int((base - 60 * s) * 16)), 1.0, 1, cv2.LINE_AA, 4)
    poly(m, [(bx - 7 * s, base - 60 * s), (bx + 7 * s, base - 60 * s), (bx + 6 * s, base - 46 * s), (bx - 6 * s, base - 46 * s)])
    poly(m, [(bx - 22 * s, base + 2 * s), (bx + 22 * s, base + 2 * s), (bx + 22 * s, base - 26 * s), (bx - 22 * s, base - 26 * s)])
    over(img, (0.03, 0.028, 0.035), np.clip(m, 0, 1))
    cap = mask_of([(bx - 25 * s, base - 26 * s), (bx + 25 * s, base - 26 * s), (bx + 20 * s, base - 34 * s), (bx - 20 * s, base - 34 * s)])
    over(img, (0.12, 0.14, 0.23), cap)

def fir(img, x, base, h, seed, col=(0.006, 0.010, 0.016), snow=(0.10, 0.12, 0.20)):
    # a snow-laden fir: tiers of drooping branches, snow lying on their tops
    rng = np.random.default_rng(seed)
    m = np.zeros((H, W), np.float32); sn = np.zeros((H, W), np.float32)
    tiers = 9
    for i in range(tiers):
        f = i / (tiers - 1)
        y = base - h * (0.08 + 0.92 * (1 - f) ** 1.0)
        wdt = h * 0.36 * (0.15 + 0.85 * f) * rng.uniform(0.9, 1.1)
        top = y - h * 0.16
        poly(m, [(x, top), (x + wdt, y + h * 0.03), (x + wdt * 0.5, y - h * 0.01), (x, y + h * 0.02), (x - wdt * 0.5, y - h * 0.01), (x - wdt, y + h * 0.03)])
        th = h * 0.012
        poly(sn, [(x, top), (x + wdt * 0.92, y + h * 0.022), (x + wdt * 0.92, y + h * 0.022 - th), (x, top + th * 2.5), (x - wdt * 0.92, y + h * 0.022 - th), (x - wdt * 0.92, y + h * 0.022)])
    poly(m, [(x - h * 0.02, base), (x + h * 0.02, base), (x + h * 0.015, base - h * 0.1), (x - h * 0.015, base - h * 0.1)])
    over(img, col, np.clip(m, 0, 1))
    over(img, snow, np.clip(cv2.GaussianBlur(sn, (0, 0), 0.8) * m, 0, 1) * 0.9)

def snowfall(img, t, seed=11, n=150):
    rng = np.random.default_rng(seed)
    x0 = rng.uniform(0, W, n); y0 = rng.uniform(0, H, n); z = rng.uniform(0.35, 1.0, n) ** 1.5
    lay = np.zeros((H, W), np.float32); big = np.zeros((H, W), np.float32)
    for xi, yi, zi in zip(x0, y0, z):
        sp = 40 + 120 * zi
        y = (yi + t * sp) % H; x = (xi + 20 * math.sin(t * 0.7 + yi) * zi + t * 12 * zi) % W
        r = 0.8 + 4.0 * zi
        (big if zi > 0.55 else lay)
        cv2.circle(big if zi > 0.55 else lay, (int(x * 4), int(y * 4)), int(r * 4), 0.35 + 0.5 * zi, -1, cv2.LINE_AA, 2)
    snow = cv2.GaussianBlur(lay, (0, 0), 0.7) + cv2.GaussianBlur(big, (0, 0), 3.0) * 0.8
    img += snow[..., None] * np.array([0.10, 0.11, 0.15], np.float32)

def tone(img, expo=1.9):
    y = img * expo
    y = y / (1 + y * 0.45)                       # soft shoulder: lights glow, nothing burns out
    y = np.clip(y, 0, 1) ** (1 / 2.2)
    # an S-curve: deep shadows (no milky veil), the lights keep their colour
    y = np.clip((y - 0.035) / 0.965, 0, 1)
    y = y * y * (3 - 2 * y) * 0.55 + y * 0.45
    # fine film grain (keeps flat areas alive)
    g = np.random.default_rng(1).normal(0, 0.006, (H, W, 1)).astype(np.float32)
    return np.clip(y + g, 0, 1)

def village(t=0.0):
    img = sky(t)
    stars(img, t)
    mx, my = moon(img, t)
    far_ridge(img)
    gy = ground(img)
    light = np.zeros((H, W), np.float32)
    tops = []
    # far houses (small), then nearer ones
    for cx, base, s, seed, flip, win in [(170, HOR + 110, 0.34, 1, False, (1, 0)), (760, HOR + 104, 0.30, 2, True, (1, 1)),
                                         (950, HOR + 120, 0.36, 3, False, (0, 1)), (430, HOR + 150, 0.48, 4, True, (1, 1))]:
        tops.append((hata(img, light, cx, base, s, flip, win), s, seed))
    fir(img, 620, HOR + 150, 150, 5); fir(img, 660, HOR + 160, 110, 6); fir(img, 40, HOR + 130, 140, 7)
    well(img, 250, HOR + 300, 0.95)
    tops.append((hata(img, light, 760, HOR + 420, 1.25, False, (1, 1)), 1.25, 9))
    for top, s, seed in tops:
        if top: smoke(img, top[0], top[1], s, t, seed)
    path = mask_of([(520, H), (900, H), (800, HOR + 440), (700, HOR + 440)])
    over(img, (0.030, 0.036, 0.068), cv2.GaussianBlur(path, (0, 0), 14) * 0.6)
    fence(img, HOR + 600, -20, 640, 1.35, 3)
    fir(img, 1010, H - 40, 760, 12, col=(0.004, 0.006, 0.010), snow=(0.075, 0.09, 0.15))
    # the glow of the windows in the cold air (bloom)
    bloom = cv2.GaussianBlur(light, (0, 0), 18) * 0.5 + cv2.GaussianBlur(light, (0, 0), 60) * 0.35
    img += bloom[..., None] * WARM
    snowfall(img, t)
    return tone(img)

if __name__ == '__main__':
    t = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    y = village(t)
    p = os.path.join(WORK, f'village_{t:05.2f}.jpg')
    Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(p, quality=93); print(p)

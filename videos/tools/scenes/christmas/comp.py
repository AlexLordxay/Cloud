# «Перша зоря Святвечора» — the frame from a plate (land.py): the twilight sky of Kyiv on 24 Dec 2026 (the Earth's
# shadow and the Belt of Venus over the east, the real stars coming out — Capella first, the Moon rising), the passes
# lit and mixed, the haze by depth, wood smoke from the chimneys, snow glints, falling snow, the glow of the windows.
#   python3 comp.py <plate> <t> [minute]  -> work/christmas/comp_<plate>_<t>.jpg   (minute: local time, e.g. 16:45 -> 1005)
import math, os, sys, json, datetime
import numpy as np
import cv2
from PIL import Image
import astronomy as AE

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'christmas')
LAT, LON = 50.45, 30.52
OBS = AE.Observer(LAT, LON, 170)

def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

# ---------------------------------------------------------------- geometry
def pixel_dirs(P, W, H):
    fw, rt, up, fov = P['fw'], P['rt'], P['up'], float(P['fov'])
    k = (H / 2) / math.tan(math.radians(fov) / 2)
    X = (np.arange(W) + 0.5 - W / 2) / k; Y = -(np.arange(H) + 0.5 - H / 2) / k
    D = fw[None, None, :] + X[None, :, None] * rt[None, None, :] + Y[:, None, None] * up[None, None, :]
    D /= np.linalg.norm(D, axis=2, keepdims=True)
    return D

def project(P, W, H, V):
    fw, rt, up, fov = P['fw'], P['rt'], P['up'], float(P['fov'])
    k = (H / 2) / math.tan(math.radians(fov) / 2)
    V = np.atleast_2d(V); z = V @ fw
    return W / 2 + k * (V @ rt) / z, H / 2 - k * (V @ up) / z, z

def altaz_vec(az, alt):
    a, e = np.radians(az), np.radians(alt)
    return np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], -1)

# ---------------------------------------------------------------- time
def utc_of(minute):
    # local time in Kyiv on 24 Dec 2026 (UTC+2)
    return datetime.datetime(2026, 12, 24, 0, 0) + datetime.timedelta(minutes=minute - 120)

def ae_time(dt):
    return AE.Time.Make(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second + dt.microsecond / 1e6)

def body_altaz(body, dt):
    t = ae_time(dt); eq = AE.Equator(body, t, OBS, True, True); h = AE.Horizon(t, OBS, eq.ra, eq.dec, AE.Refraction.Normal)
    return h.azimuth, h.altitude

# ---------------------------------------------------------------- the sky
def sky_radiance(D, sun_alt, sun_az):
    """twilight sky (linear): the Earth's shadow rising in the east, the Belt of Venus above it, blue overhead"""
    alt = np.degrees(np.arcsin(np.clip(D[..., 2], -1, 1)))
    az = np.degrees(np.arctan2(D[..., 0], D[..., 1])) % 360
    anti = (sun_az + 180) % 360
    dan = np.abs((az - anti + 180) % 360 - 180)                    # degrees from the antisolar azimuth
    dep = -sun_alt                                                   # the Sun's depression
    sh_top = 0.9 * dep                                               # the Earth's shadow edge over the east
    dim = math.exp(-max(0.0, dep - 4.0) / 3.2)                       # the sky dims as the Sun sinks
    zen = np.array([0.006, 0.012, 0.040]); hi = np.array([0.022, 0.036, 0.085])
    k = sm((alt - 12) / 45)[..., None]
    base = hi * (1 - k) + zen * k
    # the Belt of Venus: pink, strongest towards the antisolar point, just above the shadow
    belt = np.exp(-((alt - (sh_top + 5.0)) / 5.0) ** 2) * (0.55 + 0.45 * np.cos(np.radians(np.minimum(dan, 120)) * 0.75))
    base = base + belt[..., None] * np.array([0.085, 0.038, 0.055]) * dim
    # the Earth's shadow: a blue-grey band from the horizon up to sh_top
    sh = sm((sh_top - alt) / 3.0)[..., None]
    base = base * (1 - sh) + np.array([0.020, 0.026, 0.052]) * sh
    # horizon brightening (airmass) and a warmer west (left/behind) — weak in the east view
    base = base + np.exp(-np.maximum(alt, 0) / 3.0)[..., None] * np.array([0.010, 0.010, 0.016])
    return (base * (0.45 + 0.55 * dim)).astype(np.float32), alt, az

_STARS = None
def catalog():
    global _STARS
    if _STARS is None:
        d = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))
        ra = np.array([f['geometry']['coordinates'][0] for f in d['features']]) % 360
        de = np.array([f['geometry']['coordinates'][1] for f in d['features']])
        mag = np.array([f['properties']['mag'] for f in d['features']])
        bv = np.array([float(f['properties'].get('bv') or 0.6) for f in d['features']])
        _STARS = ra, de, mag, bv
    return _STARS

def gmst_deg(dt):
    jd = (dt - datetime.datetime(2000, 1, 1, 12)).total_seconds() / 86400.0
    return (280.46061837 + 360.98564736629 * jd) % 360

def star_altaz(dt):
    ra, de, mag, bv = catalog()
    lst = (gmst_deg(dt) + LON) % 360
    Hh = np.radians((lst - ra) % 360); d = np.radians(de); p = math.radians(LAT)
    alt = np.arcsin(np.sin(d) * math.sin(p) + np.cos(d) * math.cos(p) * np.cos(Hh))
    az = np.arctan2(-np.sin(Hh) * np.cos(d), np.sin(d) * math.cos(p) - np.cos(d) * math.sin(p) * np.cos(Hh))
    alt = np.degrees(alt); az = np.degrees(az) % 360
    alt = alt + 1.02 / np.tan(np.radians(alt + 10.3 / (alt + 5.11))) / 60.0      # refraction
    return az, alt, mag, bv

def bv_rgb(bv):
    t = np.clip((bv + 0.2) / 1.8, 0, 1)[:, None]
    return np.array([0.78, 0.86, 1.0]) * (1 - t) + np.array([1.0, 0.82, 0.58]) * t

def draw_stars(img, P, W, H, dt, mlim, t, skymask, scale=1.0):
    az, alt, mag, bv = star_altaz(dt)
    ok = (alt > 0.5) & (mag < mlim + 0.8)
    V = altaz_vec(az[ok], alt[ok]); x, y, z = project(P, W, H, V)
    m = mag[ok]; c = bv_rgb(bv[ok])
    vis = (z > 0) & (x > -4) & (x < W + 4) & (y > -4) & (y < H + 4)
    lay = np.zeros((H, W, 3), np.float32)
    for xi, yi, mi, ci, ai in zip(x[vis], y[vis], m[vis], c[vis], alt[ok][vis]):
        fade = sm((mlim + 0.6 - mi) / 1.2)
        if fade <= 0: continue
        ext = 10 ** (-0.4 * 0.25 / max(0.15, math.sin(math.radians(ai))))       # extinction low down
        b = 10 ** (-0.4 * (mi - 1.0)) * fade * ext * 0.09
        tw = 1.0 + 0.18 * math.sin(t * 9.1 + xi * 0.37) * math.sin(t * 5.3 + yi * 0.21)
        r = (0.9 + 0.9 * min(b * 8, 1.6) ** 0.5) * scale
        cv2.circle(lay, (int(xi * 16), int(yi * 16)), max(1, int(r * 16)), tuple(float(v) for v in ci * b * tw), -1, cv2.LINE_AA, 4)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.6 * scale) * 1.0 + cv2.GaussianBlur(lay, (0, 0), 5 * scale) * 0.6
    img += lay * skymask[..., None]

_MOONTEX = None
def moon_tex():
    global _MOONTEX
    if _MOONTEX is None:
        im = Image.open(os.path.join(TOOLS, 'scenes', 'birth_month2', 'assets', 'sep_harvest_moon_iss.jpg')).convert('RGB')
        w, h = im.size; cx, cy, r = 0.5037 * w, 0.497 * h, 0.063 * w * 1.04
        _MOONTEX = np.asarray(im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((512, 512), Image.LANCZOS), np.float32) / 255
    return _MOONTEX

def draw_moon(img, P, W, H, dt, skymask, size_mult=1.0):
    maz, malt = body_altaz(AE.Body.Moon, dt)
    V = altaz_vec(np.array([maz]), np.array([malt])); x, y, z = project(P, W, H, V)
    if z[0] <= 0: return None
    x, y = float(x[0]), float(y[0])
    k = (H / 2) / math.tan(math.radians(float(P['fov'])) / 2)
    r = k * math.tan(math.radians(0.2785)) * size_mult       # 33.4' across (the perigee Moon)
    # the colour of a Moon this low: orange-red through ~30 airmasses; brightness down by the same
    am = 1 / max(0.05, math.sin(math.radians(max(malt, 0.5)) + 0.15 * (malt + 3.885) ** -1.253))
    col = np.array([1.0, 0.56, 0.30]) * 0.9
    tex = moon_tex()
    R = int(math.ceil(r * 1.0)) + 2
    x0, y0 = int(x) - R, int(y) - R
    xs = np.arange(x0, x0 + 2 * R + 1); ys = np.arange(y0, y0 + 2 * R + 1)
    gx, gy = np.meshgrid(xs, ys)
    dd = np.sqrt((gx + 0.5 - x) ** 2 + (gy + 0.5 - y) ** 2)
    a = np.clip(r - dd + 0.5, 0, 1)
    u = ((gx + 0.5 - x) / r * 0.5 + 0.5) * 511; v = ((gy + 0.5 - y) / r * 0.5 + 0.5) * 511
    t_ = cv2.remap(tex, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
    lum = t_.mean(axis=2, keepdims=True)
    disc = (0.25 + 0.75 * lum / max(1e-3, float(lum.max()))) * col * 2.2
    ok = (gx >= 0) & (gx < W) & (gy >= 0) & (gy < H)
    gxo, gyo = gx[ok], gy[ok]
    aa = (a[ok] * skymask[gyo, gxo])[:, None]
    img[gyo, gxo] = img[gyo, gxo] * (1 - aa) + disc[ok] * aa
    # the aureole and the warm haze round a low Moon
    yy, xx = np.ogrid[0:H, 0:W]
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    g = np.exp(-d2 / (2 * (r * 3.0) ** 2)) * 0.22 + np.exp(-d2 / (2 * (r * 14) ** 2)) * 0.05
    img += (g * (0.35 + 0.65 * skymask))[..., None] * np.array([1.0, 0.55, 0.30], np.float32) * 0.35
    return x, y, r

# ---------------------------------------------------------------- the land
WARM = np.array([1.0, 0.47, 0.14], np.float32)
def flicker(t, seed):
    return 1.0 + 0.05 * math.sin(t * 7.1 + seed * 2.1) + 0.03 * math.sin(t * 13.7 + seed) + 0.02 * math.sin(t * 23.0 + seed * 5)

def smoke(img, P, W, H, chim, t, depth, scale=1.0):
    k = (H / 2) / math.tan(math.radians(float(P['fov'])) / 2)
    cam = P['cam']
    lay = np.zeros((H, W), np.float32)
    for n, c in enumerate(chim):
        V = c - cam; dist = np.linalg.norm(V)
        x, y, z = project(P, W, H, V / dist)
        if z[0] <= 0: continue
        x, y = float(x[0]), float(y[0])
        mpx = k / dist                                   # px per metre there
        if not (-50 < x < W + 50 and -200 < y < H): continue
        for i in range(30):
            age = (t * 0.10 + i / 30 + n * 0.137) % 1.0
            hgt = 0.35 + age * 9.0                       # metres up, from just above the hood
            dx = (age ** 1.7) * 5.0 + 0.3 * math.sin(age * 8 + n + t * 0.4)   # rises, then drifts in a light breeze
            px_, py_ = x + dx * mpx, y - hgt * mpx
            r = (0.30 + 1.6 * age) * mpx
            a = (1 - age) ** 1.4 * min(1.0, age * 6) * 0.22
            if r < 0.6: continue
            cv2.circle(lay, (int(px_ * 4), int(py_ * 4)), max(1, int(r * 4)), a, -1, cv2.LINE_AA, 2)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.5 * scale)
    return np.clip(lay, 0, 0.6)

def snow_glints(P, W, H, S, depth, t, scale=1.0):
    rng = np.random.default_rng(3)
    n = int(W * H / 900)
    xs = rng.integers(0, W, n); ys = rng.integers(0, H, n); ph = rng.uniform(0, 6.28, n)
    ok = (S[ys, xs] > 0.6) & (depth[ys, xs] < 250)
    lay = np.zeros((H, W), np.float32)
    v = np.clip(np.sin(t * 2.2 + ph[ok] * 7) - 0.75, 0, 1) * 4.0
    lay[ys[ok], xs[ok]] = v * (1 - depth[ys[ok], xs[ok]] / 260)
    return cv2.GaussianBlur(lay, (0, 0), 0.7 * scale)

def snowfall(W, H, t, scale=1.0, n=90, seed=11):
    rng = np.random.default_rng(seed)
    x0 = rng.uniform(0, W, n); y0 = rng.uniform(0, H, n); z = 0.35 + 0.65 * rng.uniform(0, 1, n) ** 1.3
    near = np.zeros((H, W), np.float32); far = np.zeros((H, W), np.float32)
    for xi, yi, zi, s in zip(x0, y0, z, rng.uniform(0, 6.28, n)):
        sp = (30 + 160 * zi) * scale
        y = (yi + t * sp) % H; x = (xi + (8 + 20 * zi) * math.sin(t * 0.8 + s) * scale + t * 10 * zi * scale) % W
        r = (0.6 + 3.2 * zi) * scale
        cv2.circle(near if zi > 0.5 else far, (int(x * 4), int(y * 4)), max(1, int(r * 4)), 0.3 + 0.6 * zi, -1, cv2.LINE_AA, 2)
    return cv2.GaussianBlur(far, (0, 0), 0.6 * scale) + cv2.GaussianBlur(near, (0, 0), 2.4 * scale) * 0.7

# ---------------------------------------------------------------- the child at the window
def child_mask(n=512, t=0.0):
    """the silhouette in glass coordinates (0..1 across, 0..1 down): a child seen from the chest up, the head tilted
    up to the sky, both palms pressed flat on the pane (fingers spread); returns (body, hands) masks"""
    im = np.zeros((n, n), np.float32); hd = np.zeros((n, n), np.float32)
    S = n / 1.0
    def ell(cx, cy, rx, ry, ang=0.0, val=1.0, m=im):
        cv2.ellipse(m, (int(cx * S * 16), int(cy * S * 16)), (int(rx * S * 16), int(ry * S * 16)), ang, 0, 360, val, -1, cv2.LINE_AA, 4)
    sway = 0.006 * math.sin(t * 0.9)
    # shoulders and chest (below the bar), the neck, the head (a little up, tilted), hair
    ell(0.50 + sway, 1.02, 0.34, 0.30)
    ell(0.50 + sway, 0.70, 0.075, 0.10)
    ell(0.51 + sway, 0.50, 0.17, 0.20, -8)
    ell(0.49 + sway, 0.42, 0.18, 0.15, -8)             # the hair, a little fuller on top
    # the ears
    ell(0.33 + sway, 0.52, 0.03, 0.045); ell(0.69 + sway, 0.51, 0.03, 0.045)
    # the hands: palms flat on the glass at both sides of the face, fingers spread, thumbs turned in towards the face
    def cap(x0, y0, x1, y1, w, m):
        cv2.line(m, (int(x0 * S * 16), int(y0 * S * 16)), (int(x1 * S * 16), int(y1 * S * 16)), 1.0, max(1, int(w * S)), cv2.LINE_AA, 4)
    for side in (-1, 1):
        px, py = 0.50 + side * 0.30, 0.50
        ell(px, py, 0.052, 0.062, side * 10, m=hd)                        # the palm
        cap(0.50 + side * 0.22, 0.98, px + side * 0.01, py + 0.05, 0.075, im)          # the forearm up to it
        # four fingers from the top of the palm, fanning out (the outer ones lean away from the face)
        for k, (ang, ln) in enumerate(((-22, 0.075), (-7, 0.088), (8, 0.084), (22, 0.068))):
            a_ = math.radians(ang * side + side * 8)
            bx = px + side * (k - 1.5) * 0.022; by = py - 0.045
            cap(bx, by, bx + math.sin(a_) * ln, by - math.cos(a_) * ln, 0.024, hd)
        # the thumb, low on the inner side, pointing up and in
        tx, ty = px - side * 0.045, py + 0.01
        cap(tx, ty, tx - side * 0.045, ty - 0.04, 0.026, hd)
    return np.clip(cv2.GaussianBlur(im, (0, 0), 1.2), 0, 1), np.clip(cv2.GaussianBlur(hd, (0, 0), 0.8), 0, 1)

def draw_child(img, P, W, H, win, t, glass_hw=(0.36, 0.43)):
    """the silhouette over one window's glass (world quad -> screen), dark against the warm room, the palms a shade
    lighter where they touch the cold pane"""
    cx, cy, cz, ux, uy, nx, ny = win
    cam = P['cam']
    hw, hh = glass_hw
    corners = []
    for su, sv in ((-1, 1), (1, 1), (1, -1), (-1, -1)):          # top-left, top-right, bottom-right, bottom-left
        p = np.array([cx + su * hw * ux, cy + su * hw * uy, cz + sv * hh]) - cam
        x, y, z = project(P, W, H, p / np.linalg.norm(p))
        corners.append([float(x[0]), float(y[0])])
    corners = np.float32(corners)
    if (corners[:, 0].max() < 0) or (corners[:, 0].min() > W): return
    n = 512
    body, hands = child_mask(n, t)
    src = np.float32([[0, 0], [n, 0], [n, n], [0, n]])
    M = cv2.getPerspectiveTransform(src, corners)
    b = cv2.warpPerspective(body, M, (W, H)); h_ = cv2.warpPerspective(hands, M, (W, H))
    sil = np.array([0.020, 0.010, 0.006], np.float32); palm = np.array([0.10, 0.045, 0.02], np.float32)
    a = np.clip(b * 0.92, 0, 1)[..., None]
    img[:] = img * (1 - a) + sil * a
    a2 = np.clip(h_ * 0.9, 0, 1)[..., None]
    img[:] = img * (1 - a2) + palm * a2

def draw_star(img, P, W, H, pos, t, size=0.40):
    """the carolers' star (звізда) on its pole: eight sharp golden points round a round middle (an icon of paper),
    turning slowly on the pole (it narrows and widens as it turns), a candle glowing inside, a small soft glow"""
    cam = P['cam']; V = pos - cam; dist = np.linalg.norm(V)
    x, y, z = project(P, W, H, V / dist)
    if z[0] <= 0: return
    x, y = float(x[0]), float(y[0])
    k = (H / 2) / math.tan(math.radians(float(P['fov'])) / 2)
    R = max(2.5, size * k / dist)                       # px
    pad = int(R * 3.2) + 6
    x0, y0 = int(x) - pad, int(y) - pad
    S = 2 * pad + 1
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    turn = math.cos(t * 0.9)
    sx = 0.25 + 0.75 * abs(turn)                         # the turning star seen from the side gets narrow
    dx = (xx + x0 + 0.5 - x) / sx; dy = yy + y0 + 0.5 - y
    r = np.sqrt(dx * dx + dy * dy) + 1e-6; a = np.arctan2(dy, dx)
    # an eight-pointed star: the radius goes in and out sharply between the points
    f = np.abs(((a / (2 * math.pi / 8)) % 1.0) - 0.5) * 2          # 1 at a point, 0 between
    rr = R * (0.42 + 0.58 * f ** 2.2)
    edge = max(0.7, R * 0.05)
    shape = np.clip((rr - r) / edge + 0.5, 0, 1)
    mid = np.clip((R * 0.34 - r) / edge + 0.5, 0, 1)                # the round middle
    ring = np.clip(1 - np.abs(r - R * 0.36) / max(0.6, R * 0.04), 0, 1)
    fl = 1.0 + 0.05 * math.sin(t * 9.0) + 0.03 * math.sin(t * 17.0)
    gold = np.array([1.0, 0.70, 0.26], np.float32); core = np.array([1.0, 0.86, 0.55], np.float32)
    # the paper glows from the candle inside: brighter in the middle, the points a deeper gold
    lit = (shape * (0.35 + 0.35 * (1 - np.clip(r / R, 0, 1))))[..., None] * gold + (mid * 0.55)[..., None] * core - (ring * 0.25)[..., None] * gold
    rg = np.sqrt((xx + x0 + 0.5 - x) ** 2 + dy ** 2)
    glow = np.exp(-(rg / (R * 1.1)) ** 2) * 0.10 * np.clip(1 - rg / (pad - 1), 0, 1) ** 2
    add = (lit * fl + glow[..., None] * gold) * 0.75
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(W, x0 + S), min(H, y0 + S)
    if X1 <= X0 or Y1 <= Y0: return
    img[Y0:Y1, X0:X1] += add[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]

def tone(img, expo):
    y = img * expo
    y = y / (1 + y * 0.6)
    y = np.clip(y, 0, 1) ** (1 / 2.2)
    y = np.clip((y - 0.02) / 0.98, 0, 1)
    y = y * y * (3 - 2 * y) * 0.4 + y * 0.6
    return y

def frame(plate, t, minute, P=None, light=1.0):
    P = P or dict(np.load(os.path.join(WK, f'plate_{plate}.npz')))
    if 'wins' not in P or 'star' not in P:
        # an older plate: take the windows and the star from the scene description
        import importlib.util
        spec = importlib.util.spec_from_file_location('land', os.path.join(HERE, 'land.py')); L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
        HG, FG, CG = L.ground_heights()
        P['wins'] = L.window_quads(HG)
        P['star'] = L.star_positions(HG)
    H, W = P['M'].shape
    scale = W / 1080.0
    dt = utc_of(minute)
    saz, salt = body_altaz(AE.Body.Sun, dt)
    D = pixel_dirs(P, W, H)
    sky, alt, az = sky_radiance(D, salt, saz)
    skym = P['M']
    img = sky.copy()
    # stars: the limiting magnitude grows as it darkens (Capella first)
    mlim = float(np.clip(-0.6 + (-salt - 4.0) * 0.55, -1.0, 5.5))
    draw_stars(img, P, W, H, dt, mlim, t, skym, scale)
    moon = draw_moon(img, P, W, H, dt, skym)
    maz, malt = body_altaz(AE.Body.Moon, dt)
    mlight = max(0.0, math.sin(math.radians(max(malt, 0)))) ** 0.6 * 0.10
    dim = math.exp(-max(0.0, -salt - 4.0) / 3.2)
    land = (P['A'] * (0.55 + 0.45 * dim) + P['C'] * np.array([1.0, 0.55, 0.32]) * mlight
            + (P['W0'] * flicker(t, 0) + P['W1'] * flicker(t, 1) + P['W2'] * flicker(t, 2)) * WARM * 2.6 * light
            + P['E'] * 1.0 * light)
    img = img * skym[..., None] + land * (1 - skym[..., None])
    # the child at the right window of the nearest хата (window 2 of house 0)
    if 'wins' in P: draw_child(img, P, W, H, P['wins'][0], t)
    if 'star' in P:
        for k_, sp in enumerate(np.atleast_2d(P['star'])): draw_star(img, P, W, H, sp, t + k_ * 1.7)
    # haze by distance (the colour of the sky low down in that direction)
    dep = np.where(skym > 0.5, 1e5, P['depth'])
    hz = np.repeat(sky_radiance(np.stack([D[..., 0], D[..., 1], np.full_like(D[..., 2], 0.012)], -1) /
                                np.linalg.norm(np.stack([D[..., 0], D[..., 1], np.full_like(D[..., 2], 0.012)], -1), axis=2, keepdims=True), salt, saz)[0][None, ...], 1, 0)[0]
    f = (1 - np.exp(-dep / 3500.0)) * 0.70 + (1 - np.exp(-dep / 400.0)) * 0.06
    f = np.where(skym > 0.5, 0, f)[..., None]
    img = img * (1 - f) + hz * f
    # wood smoke
    if 'chim' in P:
        sl = smoke(img, P, W, H, P['chim'], t, P['depth'], scale)
        img = img * (1 - sl[..., None]) + np.array([0.060, 0.064, 0.085], np.float32) * sl[..., None]
    # glints on the snow, the windows' glow in the frosty air (bloom), falling snow
    img += snow_glints(P, W, H, P['S'], P['depth'], t, scale)[..., None] * np.array([0.10, 0.11, 0.14], np.float32)
    lum = np.clip(img - 0.05, 0, None)
    img += cv2.GaussianBlur(lum, (0, 0), 6 * scale) * 0.35 + cv2.GaussianBlur(lum, (0, 0), 28 * scale) * 0.25
    img += snowfall(W, H, t, scale)[..., None] * np.array([0.050, 0.055, 0.075], np.float32)
    out = tone(img, 6.5)
    # a gentle vignette
    yy, xx = np.ogrid[0:H, 0:W]
    v = 1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.55) / (H * 0.6)) ** 2)
    out = np.clip(out * np.clip(v, 0.6, 1)[..., None], 0, 1)
    return out, dict(moon=moon)

if __name__ == '__main__':
    plate, t = sys.argv[1], float(sys.argv[2])
    minute = float(sys.argv[3]) if len(sys.argv) > 3 else 16 * 60 + 45
    out, lab = frame(plate, t, minute)
    H, W = out.shape[:2]
    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8))
    if W != 1080: im = im.resize((1080, 1920), Image.LANCZOS)
    p = os.path.join(WK, f'comp_{plate}_{t:05.2f}.jpg'); im.save(p, quality=93); print(p, lab)

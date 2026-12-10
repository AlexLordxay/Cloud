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

def soft_blur(img, sigma, f=4):
    H, W = img.shape[:2]
    if sigma < 2 * f: return cv2.GaussianBlur(img, (0, 0), sigma)
    sm_ = cv2.resize(img, (W // f, H // f), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(sm_, (0, 0), sigma / f), (W, H), interpolation=cv2.INTER_LINEAR)

def look(az, pitch, roll=0.0):
    a, p = math.radians(az), math.radians(pitch)
    fw = np.array([math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p)])
    rt = np.array([math.cos(a), -math.sin(a), 0.0]); up = np.cross(rt, fw)
    if roll:
        r = math.radians(roll); rt, up = rt * math.cos(r) + up * math.sin(r), -rt * math.sin(r) + up * math.cos(r)
    return fw, rt, up

PASSES3 = ('A', 'C', 'W0', 'W1', 'W2', 'E')
def view_plate(P, view, Wo=1080, Ho=1920):
    """the plate seen by a camera turned and zoomed at the same spot: a pure rotation, so the remap is exact (no
    parallax); the sky is drawn for the new view anyway. view: daz, dpitch (degrees), zoom (>1 closer), roll.
    Beyond the plate's edges it counts as sky: only tilt up past the top."""
    fw0 = P['fw']; fov0 = float(P['fov'])
    az0 = math.degrees(math.atan2(fw0[0], fw0[1])); p0 = math.degrees(math.asin(max(-1.0, min(1.0, fw0[2]))))
    zoom = float(view.get('zoom', 1.0))
    fov = math.degrees(2 * math.atan(math.tan(math.radians(fov0) / 2) / zoom))
    fw, rt, up = look(az0 + view.get('daz', 0.0), p0 + view.get('dpitch', 0.0), view.get('roll', 0.0))
    Hp, Wp = P['M'].shape
    Q = dict(P); Q.update(fw=fw, rt=rt, up=up, fov=fov, W=Wo, H=Ho)
    D = pixel_dirs(Q, Wo, Ho).reshape(-1, 3)
    x, y, z = project(P, Wp, Hp, D)
    bad = z <= 1e-6
    mx = np.where(bad, -1e4, x - 0.5).reshape(Ho, Wo).astype(np.float32)
    my = np.where(bad, -1e4, y - 0.5).reshape(Ho, Wo).astype(np.float32)
    for k in PASSES3:
        Q[k] = cv2.remap(P[k], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    Q['M'] = cv2.remap(P['M'], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1.0)
    Q['S'] = cv2.remap(P['S'], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
    Q['depth'] = cv2.remap(P['depth'], mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
    return Q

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
    lay = cv2.GaussianBlur(lay, (0, 0), 0.6 * scale) * 1.0 + soft_blur(lay, 5 * scale, 2) * 0.6
    img += lay * skymask[..., None]

_MOONTEX = None
def moon_tex():
    global _MOONTEX
    if _MOONTEX is None:
        im = Image.open(os.path.join(TOOLS, 'scenes', 'birth_month2', 'assets', 'sep_harvest_moon_iss.jpg')).convert('RGB')
        w, h = im.size; cx, cy, r = 0.4940 * w, 0.4809 * h, 0.0652 * w        # the disc's own centre and limb (measured)
        _MOONTEX = np.asarray(im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((512, 512), Image.LANCZOS), np.float32) / 255
    return _MOONTEX

def draw_moon(img, P, W, H, dt, skymask, size_mult=1.0, ext=False):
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
    u = ((gx + 0.5 - x) / r * 0.5 / 1.02 + 0.5) * 511; v = ((gy + 0.5 - y) / r * 0.5 / 1.02 + 0.5) * 511   # inside the photo's limb
    t_ = cv2.remap(tex, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
    lum = t_.mean(axis=2, keepdims=True)
    disc = (0.25 + 0.75 * lum / max(1e-3, float(lum.max()))) * col * 2.2
    if ext:
        # through ~10 airmasses: dimmer, and redder (blue goes first) — the maria show
        kx = np.array([0.12, 0.20, 0.36], np.float32)
        disc = (0.10 + 0.90 * (lum / max(1e-3, float(lum.max()))) ** 1.8) * 0.78 * 10 ** (-0.4 * kx * min(am, 25.0))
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
            ix, iy = int(px_), int(py_)
            if 0 <= ix < W and 0 <= iy < H and 0 < depth[iy, ix] < dist * 0.95: continue     # behind a nearer roof or wall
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
def child_mask(n=512, t=0.0, ox=0.0, oy=0.0, spread=0.30):
    """the silhouette in glass coordinates (0..1 across, 0..1 down): a child seen from the chest up, the head tilted
    up to the sky, both palms pressed flat on the pane (fingers spread); returns (body, hands) masks"""
    im = np.zeros((n, n), np.float32); hd = np.zeros((n, n), np.float32)
    S = n / 1.0
    def ell(cx, cy, rx, ry, ang=0.0, val=1.0, m=im):
        cx += ox; cy += oy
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
        x0 += ox; x1 += ox; y0 += oy; y1 += oy
        cv2.line(m, (int(x0 * S * 16), int(y0 * S * 16)), (int(x1 * S * 16), int(y1 * S * 16)), 1.0, max(1, int(w * S)), cv2.LINE_AA, 4)
    for side in (-1, 1):
        px, py = 0.50 + side * spread, 0.50
        ell(px, py, 0.052, 0.062, side * 10, m=hd)                        # the palm
        cap(0.50 + side * spread * 0.73, 0.98, px + side * 0.01, py + 0.05, 0.075, im)          # the forearm up to it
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

_FROST = {}
def frost_layer(Tw, Th, S):
    """морозні візерунки on the inside of the glass: a granular crust along the bottom and in the corners of every
    pane, and fern-like feathers (a stem with short shoots on alternate sides at ~60°, shorter towards the tip)
    growing up and in from it. Seeded: the frost doesn't move. Texture coords as in window_tex."""
    key = (Tw, Th)
    if key in _FROST: return _FROST[key]
    rng = np.random.default_rng(24)
    u = (np.arange(Tw) + 0.5) / S - 0.36; z = 0.43 - (np.arange(Th) + 0.5) / S
    U, Z = np.meshgrid(u, z)
    panes = [(-0.36, -0.03, 0.15, 0.43), (0.03, 0.36, 0.15, 0.43), (-0.36, -0.03, -0.43, 0.09), (0.03, 0.36, -0.43, 0.09)]
    F = np.zeros((Th, Tw), np.float32)
    noise = cv2.resize(rng.random((Th // 10 + 2, Tw // 10 + 2)).astype(np.float32), (Tw, Th), interpolation=cv2.INTER_CUBIC)
    grain = cv2.GaussianBlur(rng.random((Th, Tw)).astype(np.float32), (0, 0), 0.9)
    for u0, u1, z0, z1 in panes:
        inside = (U > u0) & (U < u1) & (Z > z0) & (Z < z1)
        db = Z - z0; ds = np.minimum(U - u0, u1 - U); dt_ = z1 - Z
        crust = np.exp(-db / 0.030) + 0.7 * np.exp(-ds / 0.014) * np.exp(-db / 0.16) + 0.4 * np.exp(-dt_ / 0.012) * np.exp(-ds / 0.04)
        F = np.where(inside, np.maximum(F, crust), F)
    F = np.clip(F * (0.45 + 1.0 * noise) - 0.30, 0, 1) * (0.55 + 0.9 * grain)
    SS = 3                                               # supersampled lines
    lay = np.zeros((Th * SS, Tw * SS), np.float32)
    def px(uu, zz): return (int((uu + 0.36) * S * SS * 4), int((0.43 - zz) * S * SS * 4))
    def line(u0_, z0_, u1_, z1_, v, w):
        cv2.line(lay, px(u0_, z0_), px(u1_, z1_), v, max(1, int(w * S * SS)), cv2.LINE_AA, 2)
    def frond(uu, zz, ang, L, w, level):
        """a stem from (uu, zz) heading `ang` (0 = up), L long, with alternating shoots"""
        n = max(3, int(L / 0.0025)); a = ang; side = 1
        for i in range(n):
            a += rng.normal(0, 0.035)
            st = L / n
            u2 = uu + math.sin(a) * st; z2 = zz + math.cos(a) * st
            line(uu, zz, u2, z2, 0.95 - 0.2 * level, w)
            f = 1 - i / n                                 # the fern's taper
            if level < 2 and i > 1:
                sl = L * (0.30 if level == 0 else 0.45) * f * rng.uniform(0.7, 1.1)
                if sl > 0.0025:
                    frond(u2, z2, a + side * math.radians(rng.uniform(50, 66)), sl, w * 0.65, level + 1)
                side = -side
            uu, zz = u2, z2
    for u0, u1, z0, z1 in panes:
        low = z0 < 0.0
        for _ in range(26 if low else 12):
            e = rng.random()
            if e < 0.6:    # up from the bottom, fanning
                uu = rng.uniform(u0 + 0.01, u1 - 0.01)
                frond(uu, z0 + 0.003, rng.normal(0, 0.45), rng.uniform(0.04, 0.13 if low else 0.07), 0.0011, 0)
            else:          # in from a side, low down, curving up
                left = e < 0.8
                frond(u0 + 0.003 if left else u1 - 0.003, z0 + (z1 - z0) * rng.uniform(0.0, 0.55) ** 1.5,
                      (1 if left else -1) * rng.uniform(0.7, 1.4), rng.uniform(0.03, 0.09), 0.0010, 0)
    lay = cv2.resize(lay, (Tw, Th), interpolation=cv2.INTER_AREA)
    lay = lay + cv2.GaussianBlur(lay, (0, 0), 3.0) * 0.6        # the frost glows a little round its lines
    F = np.clip(np.maximum(F, lay * 0.9), 0, 1)
    _FROST[key] = F
    return F

# a child's head and shoulders in profile, facing +u, in head units (x right, y down; ~1 from crown to chin)
PROFILE = [(0.05, 0.0), (0.25, 0.03), (0.42, 0.12), (0.53, 0.28), (0.56, 0.46), (0.50, 0.64), (0.40, 0.77),
           (0.34, 0.90), (0.36, 1.04), (0.58, 1.12), (0.78, 1.26), (0.90, 3.00), (-0.66, 3.00), (-0.52, 1.30),
           (-0.30, 1.10), (-0.16, 1.00), (-0.17, 0.90), (-0.25, 0.86), (-0.33, 0.83), (-0.39, 0.78), (-0.41, 0.73),
           (-0.39, 0.69), (-0.41, 0.665), (-0.38, 0.645), (-0.42, 0.615), (-0.43, 0.58), (-0.445, 0.555),
           (-0.51, 0.53), (-0.49, 0.50), (-0.45, 0.45), (-0.43, 0.40), (-0.44, 0.35), (-0.43, 0.30), (-0.39, 0.20),
           (-0.29, 0.08), (-0.13, 0.01)]

def child_profile(Tw, Th, S, t, hu=-0.225, hz=0.035, size=0.185):
    """the child at the window in profile (in glass texture pixels): looking up and out (the chin raised), soft
    hair, one palm flat on the glass in front of the face, fingers spread. -> (body, hand, mouth (u, z))"""
    body = np.zeros((Th, Tw), np.float32); hand = np.zeros((Th, Tw), np.float32)
    tilt = math.radians(-14 + 1.5 * math.sin(t * 0.7))            # the chin up (looking at the sky)
    bob = 0.002 * math.sin(t * 1.3)
    piv = np.array([0.0, 0.95])                                     # the neck
    def to_px(pts, rot=True):
        out = []
        for x, y in pts:
            p = np.array([-x, y], float)                            # face towards -x in the list -> flip to face +u
            if rot and y < 1.0:
                d = p - np.array([-piv[0], piv[1]])
                c, s_ = math.cos(tilt), math.sin(tilt)
                p = np.array([-piv[0], piv[1]]) + np.array([c * d[0] - s_ * d[1], s_ * d[0] + c * d[1]])
            u = hu + p[0] * size; z = hz - p[1] * size + bob
            out.append([(u + 0.36) * S * 8, (0.43 - z) * S * 8])
        return np.int32(out)
    cv2.fillPoly(body, [to_px(PROFILE)], 1.0, cv2.LINE_AA, 3)
    # soft hair: small tufts round the crown and the back of the head
    rng = np.random.default_rng(31)
    for a in np.linspace(-0.2, 2.2, 22):
        x = 0.05 + 0.50 * math.cos(math.pi / 2 - a) * 0.95; y = 0.42 - 0.44 * math.sin(math.pi / 2 - a + 0.0) * 0.98
        if y > 0.75: continue
        r = 0.035 + 0.02 * rng.random()
        p = to_px([(x * 1.02, y)])[0]
        cv2.circle(body, (int(p[0]), int(p[1])), int(r * size * S * 8), 1.0, -1, cv2.LINE_AA, 3)
    # the palm on the glass in front of the face (fingers spread), the forearm down out of view
    pc = np.array([hu + 0.78 * size, hz - 0.66 * size])
    def P2(u, z): return (int((u + 0.36) * S * 8), int((0.43 - z) * S * 8))
    cv2.ellipse(hand, P2(*pc), (int(0.030 * S * 8), int(0.036 * S * 8)), 0, 0, 360, 1.0, -1, cv2.LINE_AA, 3)
    for k, (ang, ln) in enumerate(((-26, 0.034), (-8, 0.042), (8, 0.040), (25, 0.032))):
        a = math.radians(ang); bx = pc[0] + (k - 1.5) * 0.0125; bz = pc[1] + 0.024
        cv2.line(hand, P2(bx, bz), P2(bx + math.sin(a) * ln, bz + math.cos(a) * ln), 1.0, max(1, int(0.0125 * S)), cv2.LINE_AA, 3)
    cv2.line(hand, P2(pc[0] - 0.022, pc[1] - 0.008), P2(pc[0] - 0.046, pc[1] + 0.016), 1.0, max(1, int(0.014 * S)), cv2.LINE_AA, 3)
    cv2.line(body, P2(pc[0] + 0.003, pc[1] - 0.02), P2(pc[0] - 0.03, hz - 3.0 * size), 1.0, max(1, int(0.040 * S)), cv2.LINE_AA, 3)
    body = cv2.GaussianBlur(body, (0, 0), 1.0); hand = cv2.GaussianBlur(hand, (0, 0), 0.8)
    m = to_px([(-0.40, 0.66)])[0]
    mouth = ((m[0] / 8) / S - 0.36, 0.43 - (m[1] / 8) / S)
    return np.clip(body, 0, 1), np.clip(hand, 0, 1), mouth

def window_tex(t, S=1200):
    """the window seen up close, in glass coordinates (u -0.36..0.36 across, z 0.43..-0.43 down, metres): the warm room
    (candles on the table far behind, out of focus; a lampadka's red glow in the icon corner), a lace valance at the
    top, the child with both palms on the pane, a candle on the inner sill, frost over it all.
    -> (radiance, alpha: 0 on the glazing bars)"""
    Tw, Th = int(0.72 * S), int(0.86 * S)
    u = (np.arange(Tw) + 0.5) / S - 0.36; z = 0.43 - (np.arange(Th) + 0.5) / S
    U, Z = np.meshgrid(u, z)
    fl = flicker(t, 7)
    cu, cz = 0.215 + 0.0015 * math.sin(t * 3.1), -0.338          # the flame's middle
    dc = np.sqrt((U - cu) ** 2 + (Z - cz) ** 2)
    WR = np.array([1.0, 0.45, 0.13], np.float32)
    # the room: dim warm, darker up in the corners, brighter low down and round the candle
    room = (0.022 + 0.030 * sm((0.25 - Z) / 0.6) + 0.13 * np.exp(-dc / 0.18) * fl)[..., None] * WR
    room *= (1 - 0.35 * sm((np.abs(U) - 0.15) / 0.25))[..., None]
    # far in the room, out of focus: the candles on the святвечірній table, soft warm discs
    for bu, bz, br_, bi, sd in ((-0.17, -0.12, 0.030, 0.10, 1), (-0.07, -0.16, 0.024, 0.07, 2), (0.10, -0.14, 0.028, 0.09, 3),
                                 (0.27, -0.10, 0.022, 0.06, 4), (-0.30, -0.20, 0.020, 0.05, 5)):
        d_ = np.sqrt((U - bu) ** 2 + (Z - bz) ** 2)
        disc = np.clip((br_ - d_) / 0.008 + 0.5, 0, 1) * (0.75 + 0.25 * np.clip(d_ / br_, 0, 1) ** 4)
        room += (disc * bi * 0.6 * (0.85 + 0.15 * flicker(t, sd)))[..., None] * np.array([1.0, 0.58, 0.22], np.float32)
    # the lampadka in the icon corner, top left, a tiny red flame
    dl = np.sqrt((U + 0.25) ** 2 + (Z - 0.26) ** 2)
    room += (np.exp(-(dl / 0.010) ** 2) * 0.45 + np.exp(-dl / 0.04) * 0.05)[..., None] * np.array([1.0, 0.22, 0.06], np.float32) * flicker(t, 9)
    # the lace valance at the top: soft folds, a fine pattern, a scalloped hem; lit from the room
    hem = 0.335 - 0.012 * np.abs(np.sin(U * math.pi / 0.03))
    on = sm((Z - hem) / 0.003)
    fold = 0.75 + 0.25 * np.sin(U * 2 * math.pi / 0.055)
    gx = (U / 0.024) % 1 - 0.5; gz = ((Z - 0.335) / 0.024) % 1 - 0.5
    rr = np.sqrt(gx * gx + gz * gz)
    pat = 0.86 + 0.14 * np.clip(1 - np.abs(rr - 0.32) / 0.10, 0, 1) - 0.08 * np.clip(1 - rr / 0.12, 0, 1)
    room = room * (1 - on[..., None] * 0.6) + (on * fold * pat * 0.042)[..., None] * np.array([1.0, 0.70, 0.40], np.float32)
    # the boy (child.py): a dark silhouette against the warm room. Backlit, the light wraps a thin warm edge round
    # him, glows through the edges of his fingers (red, as backlit fingers do) and catches the fuzz of his hair;
    # the candle beside him warms the edge facing it; the hand pressed on the glass is sharp, its pads a shade lighter
    import child as CH
    m = CH.boy(Tw, Th, S, t)
    body, hair, hand = m['body'], m['hair'], m['hand']
    sil = np.clip(np.maximum(np.maximum(body, hair), hand), 0, 1)
    rl = room.mean(axis=2)                                           # how bright the room is behind each point
    inner = cv2.GaussianBlur(cv2.erode(sil, np.ones((5, 5), np.uint8)), (0, 0), 1.5)
    wrap = np.clip(sil - inner, 0, 1)                                # a thin band just inside the outline
    dark = np.array([0.0030, 0.0016, 0.0011], np.float32) * (1 + 1.5 * np.exp(-dc / 0.18))[..., None]
    img = room * (1 - sil[..., None] * 0.985) + dark * sil[..., None]
    img += (wrap * rl * 0.22)[..., None] * np.array([1.0, 0.55, 0.25], np.float32)
    shift = np.roll(np.roll(sil, -int(0.004 * S), axis=1), int(0.002 * S), axis=0)
    cand = np.clip(sil - shift, 0, 1) * np.exp(-dc / 0.20)
    img += cv2.GaussianBlur(cand, (0, 0), 1.2)[..., None] * np.array([1.0, 0.52, 0.20], np.float32) * 0.28
    img += (m['edge'] * rl * 0.55)[..., None] * np.array([1.0, 0.26, 0.10], np.float32)
    img += (hair * (1 - cv2.erode(sil, np.ones((5, 5), np.uint8))) * rl * 0.45)[..., None] * np.array([1.0, 0.62, 0.32], np.float32)
    mouth = m['mouth']
    # the breath's mist on the glass in front of the mouth, slowly breathing
    br = 0.5 + 0.5 * math.sin(t * 1.3)
    dm = np.sqrt(((U - mouth[0] - 0.03) / 1.3) ** 2 + (Z - mouth[1]) ** 2)
    mist = np.exp(-(dm / (0.024 + 0.008 * br)) ** 2) * (0.10 + 0.12 * br)
    img = img * (1 - mist[..., None] * 0.3) + mist[..., None] * (room * 0.9 + np.array([0.012, 0.010, 0.010], np.float32))
    # the candle on the inner sill: a cream stick and a teardrop flame, a glow round it
    stick = np.clip((0.013 - np.abs(U - 0.215)) / 0.0015, 0, 1) * (Z < -0.352)
    sc_ = np.array([0.30, 0.19, 0.09], np.float32) * (1.0 - 0.6 * np.clip((-0.352 - Z) / 0.08, 0, 1))[..., None] * fl
    img = img * (1 - stick[..., None]) + sc_ * stick[..., None]
    fy = (Z - cz) / 0.020; fx = (U - cu) / (0.0075 * (1.0 - 0.6 * np.clip(fy, -1, 1)))
    flame = np.clip(1.2 - np.sqrt(fx * fx + fy * fy), 0, 1)
    img += flame[..., None] * np.array([3.0, 2.0, 0.8], np.float32) * fl
    img += (np.exp(-(dc / 0.025) ** 2) * 0.45)[..., None] * np.array([1.0, 0.62, 0.25], np.float32) * fl
    # the frost: white crystals catching the room's light from behind and a little of the cold sky
    F = frost_layer(Tw, Th, S)
    lum = room.mean(axis=2, keepdims=True) + (np.exp(-dc / 0.10) * 0.25 * fl)[..., None]
    lit = lum * np.array([1.6, 1.15, 0.80], np.float32) + np.array([0.010, 0.013, 0.020], np.float32)
    img = img * (1 - F[..., None] * 0.45) + lit * F[..., None] * 0.95
    # alpha: the glass only (not the glazing bars)
    a = np.clip((np.abs(U) - 0.03) / 0.002, 0, 1) * np.clip((np.abs(Z - 0.12) - 0.03) / 0.002, 0, 1)
    return img.astype(np.float32), a.astype(np.float32)

def draw_window(img, P, W, H, win, t):
    """the close-up window: window_tex laid onto the glass quad in perspective"""
    cx, cy, cz, ux, uy, nx, ny = win
    cam = P['cam']; corners = []
    for su, sv in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        p = np.array([cx + su * 0.36 * ux, cy + su * 0.36 * uy, cz + sv * 0.43]) - cam
        x, y, z = project(P, W, H, p / np.linalg.norm(p))
        corners.append([float(x[0]), float(y[0])])
    tex, a = window_tex(t)
    Th, Tw = a.shape
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [Tw, 0], [Tw, Th], [0, Th]]), np.float32(corners))
    tw = cv2.warpPerspective(tex, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # the glass as the plate drew it (it glowed there; the bars and the frame didn't), a pixel wider
    glass = np.clip(P['E'].mean(axis=2) / 0.12, 0, 1).astype(np.float32)
    glass = cv2.dilate(glass, np.ones((3, 3), np.uint8))[..., None]
    img[:] = img * (1 - glass) + tw * glass

def draw_star(img, P, W, H, pos, t, size=0.40):
    """the carolers' star (звізда) on its pole: eight sharp golden points round a round middle (an icon of paper),
    turning slowly on the pole (it narrows and widens as it turns), a candle glowing inside, a small soft glow"""
    cam = P['cam']; V = pos - cam; dist = np.linalg.norm(V)
    x, y, z = project(P, W, H, V / dist)
    if z[0] <= 0: return
    x, y = float(x[0]), float(y[0])
    ix, iy = int(x), int(y)
    if 0 <= ix < W and 0 <= iy < H and 0 < P['depth'][iy, ix] < dist * 0.9: return      # behind a wall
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

_PLATES = {}
def load_plate(plate):
    if plate not in _PLATES: _PLATES[plate] = dict(np.load(os.path.join(WK, f'plate_{plate}.npz')))
    return _PLATES[plate]

def screen_of(P, W, H, az, alt):
    x, y, z = project(P, W, H, altaz_vec(np.array([az]), np.array([alt])))
    return (float(x[0]), float(y[0])) if z[0] > 0 else None

def frame(plate, t, minute, P=None, light=1.0, view=None, close=False, expo=6.5, Wo=1080, Ho=1920, mlim=None, cap_glow=0.0, moon_ext=False):
    """one finished frame (0..1 RGB) and where things landed on it (the Moon, Capella, the sky bands)
    view: turn/zoom the camera (see view_plate); close: the window close-up (frost, candle, the child)"""
    P = dict(P or load_plate(plate))
    if view is not None: P = view_plate(P, view, Wo, Ho)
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
    # the sky is smooth: work it out at half size and scale it up
    Dh = pixel_dirs(P, W // 2, H // 2)
    sky = cv2.resize(sky_radiance(Dh, salt, saz)[0], (W, H), interpolation=cv2.INTER_LINEAR)
    skym = P['M']
    img = sky.copy()
    # stars: the limiting magnitude grows as it darkens (Capella first)
    if mlim is None: mlim = float(np.clip(-0.6 + (-salt - 4.0) * 0.55, -1.0, 5.5))
    draw_stars(img, P, W, H, dt, mlim, t, skym, scale)
    if cap_glow > 0:
        # Capella lighting up as the first star: a soft glow and four fine rays round it
        ra, de, mag, bv = catalog(); j = int(np.argmin((ra - 79.17) ** 2 + (de - 45.998) ** 2))
        az_, alt_, _, _ = star_altaz(dt); cp = screen_of(P, W, H, az_[j], alt_[j])
        if cp is not None:
            yy, xx = np.ogrid[0:H, 0:W]; dx_ = xx - cp[0]; dy_ = yy - cp[1]; r2 = dx_ * dx_ + dy_ * dy_
            g = np.exp(-r2 / (2 * (6 * scale) ** 2)) * 0.30 + np.exp(-r2 / (2 * (40 * scale) ** 2)) * 0.035
            ray = (np.exp(-np.abs(dx_) / (1.2 * scale)) * np.exp(-np.abs(dy_) / (70 * scale)) + np.exp(-np.abs(dy_) / (1.2 * scale)) * np.exp(-np.abs(dx_) / (70 * scale))) * 0.05
            img += ((g + ray) * cap_glow * skym)[..., None] * np.array([1.0, 0.90, 0.72], np.float32)
    moon = draw_moon(img, P, W, H, dt, skym, ext=moon_ext)
    maz, malt = body_altaz(AE.Body.Moon, dt)
    mlight = max(0.0, math.sin(math.radians(max(malt, 0)))) ** 0.6 * 0.10
    dim = math.exp(-max(0.0, -salt - 4.0) / 3.2)
    land = (P['A'] * (0.55 + 0.45 * dim) + P['C'] * np.array([1.0, 0.55, 0.32]) * mlight
            + (P['W0'] * flicker(t, 0) + P['W1'] * flicker(t, 1) + P['W2'] * flicker(t, 2)) * WARM * 2.6 * light * (0.45 if close else 1.0)
            + P['E'] * 1.0 * light)
    img = img * skym[..., None] + land * (1 - skym[..., None])
    # the child at the left window of the nearest хата (window 0 of house 0); up close: the whole window
    if close: draw_window(img, P, W, H, P['wins'][0], t)
    elif 'wins' in P: draw_child(img, P, W, H, P['wins'][0], t)
    if 'star' in P and not close:
        for k_, sp in enumerate(np.atleast_2d(P['star'])): draw_star(img, P, W, H, sp, t + k_ * 1.7)
    # haze by distance (the colour of the sky low down in that direction)
    dep = np.where(skym > 0.5, 1e5, P['depth'])
    Dq = pixel_dirs(P, W // 4, H // 4)
    Dz = np.stack([Dq[..., 0], Dq[..., 1], np.full_like(Dq[..., 2], 0.012)], -1)
    hz = cv2.resize(sky_radiance(Dz / np.linalg.norm(Dz, axis=2, keepdims=True), salt, saz)[0], (W, H), interpolation=cv2.INTER_LINEAR)
    f = (1 - np.exp(-dep / 3500.0)) * 0.70 + (1 - np.exp(-dep / 400.0)) * 0.06
    f = np.where(skym > 0.5, 0, f)[..., None]
    img = img * (1 - f) + hz * f
    # wood smoke
    if 'chim' in P and not close:
        sl = smoke(img, P, W, H, P['chim'], t, P['depth'], scale)
        img = img * (1 - sl[..., None]) + np.array([0.060, 0.064, 0.085], np.float32) * sl[..., None]
    # glints on the snow, the windows' glow in the frosty air (bloom), falling snow
    img += snow_glints(P, W, H, P['S'], P['depth'], t, scale)[..., None] * np.array([0.10, 0.11, 0.14], np.float32)
    lum = np.clip(img - 0.05, 0, None)
    img += soft_blur(lum, 6 * scale, 2) * 0.35 + soft_blur(lum, 28 * scale, 4) * 0.25
    img += snowfall(W, H, t, scale)[..., None] * np.array([0.050, 0.055, 0.075], np.float32)
    out = tone(img, expo)
    # a gentle vignette
    yy, xx = np.ogrid[0:H, 0:W]
    v = 1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.55) / (H * 0.6)) ** 2)
    out = np.clip(out * np.clip(v, 0.6, 1)[..., None], 0, 1)
    # where things are on the frame, for the labels
    lab = dict(moon=moon, sun_alt=salt)
    ra, de, mag, bv = catalog()
    j = int(np.argmin((ra - 79.17) ** 2 + (de - 45.998) ** 2))
    az_, alt_, _, _ = star_altaz(dt)
    lab['capella'] = screen_of(P, W, H, az_[j], alt_[j])
    fw = P['fw']; vaz = math.degrees(math.atan2(fw[0], fw[1]))
    lab['shadow'] = screen_of(P, W, H, vaz, 0.9 * -salt)
    lab['belt'] = screen_of(P, W, H, vaz, 0.9 * -salt + 5.0)
    if 'wins' in P:
        w0 = np.asarray(P['wins'][0][:3], float) - P['cam']
        x_, y_, z_ = project(P, W, H, w0 / np.linalg.norm(w0))
        lab['win0'] = (float(x_[0]), float(y_[0])) if z_[0] > 0 else None
    return out, lab

if __name__ == '__main__':
    plate, t = sys.argv[1], float(sys.argv[2])
    minute = float(sys.argv[3]) if len(sys.argv) > 3 else 16 * 60 + 45
    view = json.loads(sys.argv[4]) if len(sys.argv) > 4 else None
    out, lab = frame(plate, t, minute, view=view, close=(plate == 'window'))
    H, W = out.shape[:2]
    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8))
    if W != 1080: im = im.resize((1080, 1920), Image.LANCZOS)
    p = os.path.join(WK, f'comp_{plate}_{t:05.2f}.jpg'); im.save(p, quality=93); print(p, lab)

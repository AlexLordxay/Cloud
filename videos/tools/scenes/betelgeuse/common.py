# «Бетельгейзе» — shared pieces for frames.py: the real sky (stars to mag 6 from the Yale BSC/Hipparcos via
# d3-celestial, plus fainter random ones along the Milky Way), its orientation over Ukraine for a date and time,
# point-source glare, a filmic tone curve and grain.
import json, math, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'betelgeuse'); os.makedirs(WK, exist_ok=True)
D2R = math.pi / 180
LAT = 50.45                    # central Ukraine
LON = 30.52

def vec(ra, dec):
    ra, dec = ra * D2R, dec * D2R
    return np.array([math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec)])

def bv_rgb(bv):
    bv = max(-0.4, min(2.0, bv)); t = (bv + 0.4) / 2.4
    stops = [(0.0, (155, 176, 255)), (0.25, (202, 216, 255)), (0.4, (248, 247, 255)), (0.55, (255, 244, 234)),
             (0.7, (255, 210, 161)), (1.0, (255, 150, 85))]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0); return np.array([c0[i] + (c1[i] - c0[i]) * k for i in range(3)]) / 255
    return np.array(stops[-1][1]) / 255

_st = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))['features']
STAR_V = np.array([vec(*f['geometry']['coordinates']) for f in _st])
STAR_M = np.array([f['properties']['mag'] for f in _st])
STAR_C = np.array([bv_rgb(float(f['properties'].get('bv') or 0.6)) for f in _st])
STAR_ID = np.array([f['id'] for f in _st])
BETEL = int(np.where(STAR_ID == 27989)[0][0])
BETEL_V = STAR_V[BETEL]
LINES = {f['id']: [[vec(*p) for p in seg] for seg in f['geometry']['coordinates']] for f in json.load(open(os.path.join(TOOLS, 'data', 'sky', 'constellations.lines.json')))['features']}
# faint stars (mag 6–8), more along the Milky Way (its map's brightness)
MWMAP = np.load(os.path.join(WK, 'mw_eq.npy')) if os.path.exists(os.path.join(WK, 'mw_eq.npy')) else None
_rng = np.random.default_rng(5)
_u = _rng.normal(size=(150000, 3)); _u /= np.linalg.norm(_u, axis=1)[:, None]
if MWMAP is not None:
    _ra = np.degrees(np.arctan2(_u[:, 1], _u[:, 0])) % 360; _de = np.degrees(np.arcsin(_u[:, 2]))
    _w = MWMAP[np.clip(((90 - _de) / 180 * 1024).astype(int), 0, 1023), np.clip((_ra / 360 * 2048).astype(int), 0, 2047)].mean(1)
    _keep = _rng.random(len(_u)) < 0.2 + 0.8 * np.clip(_w / np.percentile(_w, 98), 0, 1)
    _u = _u[_keep]
FAINT_V = _u[:70000]
FAINT_M = _rng.uniform(6.0, 8.2, len(FAINT_V)) ** 1.0
FAINT_C = np.array([bv_rgb(x) for x in _rng.normal(0.65, 0.4, len(FAINT_V))])

def lst_deg(year, month, day, hour_local, tz=2.0, lon=LON):
    # local sidereal time (degrees) for a civil date/time (tz hours east of UTC)
    ut = hour_local - tz
    a = (14 - month) // 12; y = year + 4800 - a; m = month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    jd = jdn - 0.5 + ut / 24.0
    T = jd - 2451545.0
    g = 280.46061837 + 360.98564736629 * T
    return (g + lon) % 360

def enu_basis(lst, lat=LAT):
    # rows: East, North, Up as equatorial unit vectors
    th, ph = lst * D2R, lat * D2R
    E = np.array([-math.sin(th), math.cos(th), 0.0])
    N = np.array([-math.sin(ph) * math.cos(th), -math.sin(ph) * math.sin(th), math.cos(ph)])
    U = np.array([math.cos(ph) * math.cos(th), math.cos(ph) * math.sin(th), math.sin(ph)])
    return np.ascontiguousarray(np.stack([E, N, U]))

def to_enu(M, v):
    return np.asarray(v) @ M.T

def altaz(M, v):
    e = to_enu(M, v); return math.degrees(math.asin(e[2])), math.degrees(math.atan2(e[0], e[1])) % 360

def dir_az(az, alt):
    a, e = az * D2R, alt * D2R
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])

def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def look_dir(d, roll=0.0):
    fw = nrm(d); rt = nrm(np.cross(fw, [0, 0, 1])); up = np.cross(rt, fw)
    if roll:
        c, s = math.cos(roll * D2R), math.sin(roll * D2R); rt, up = rt * c + up * s, -rt * s + up * c
    return fw, rt, up

def project(V, fw, rt, up, fov, W, H):
    # V (n, 3) directions -> pixel x, y, in-front flag
    f = (H / 2) / math.tan(fov / 2)
    z = V @ fw
    x = W / 2 + (V @ rt) / np.maximum(z, 1e-6) * f; y = H / 2 - (V @ up) / np.maximum(z, 1e-6) * f
    return x, y, z > 0.05

def splat(img, x, y, flux, col, sigma, mask=None):
    # gaussian points (sub-pixel), flux in image units (sum)
    H, W = img.shape[:2]
    r = int(math.ceil(sigma * 3))
    ok = (x > -r) & (x < W + r) & (y > -r) & (y < H + r) & (flux > 1e-5)
    x, y, flux, col = x[ok], y[ok], flux[ok], col[ok]
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int)
    for dy_ in range(-r, r + 2):
        for dx_ in range(-r, r + 2):
            px = xi + dx_; py = yi + dy_
            w = np.exp(-((px + 0.5 - x) ** 2 + (py + 0.5 - y) ** 2) / (2 * sigma * sigma)) / (2 * math.pi * sigma * sigma)
            m = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            if mask is not None:
                vis = np.zeros_like(w); vis[m] = mask[py[m], px[m]]; w = w * vis
            np.add.at(img, (py[m], px[m]), (flux[m] * w[m])[:, None] * col[m])

def draw_stars(img, mask, M, fw, rt, up, fov, gain=1.0, faint=True, hide=(), extinct=True, sigma=0.75, mag_bright=None, mag_limit=9.0):
    H, W = img.shape[:2]
    for V, mag, col, isf in ((STAR_V, STAR_M, STAR_C, False), (FAINT_V, FAINT_M, FAINT_C, True)):
        if isf and not faint: continue
        E = V @ M.T                                   # ENU
        alt = E[:, 2]
        m = mag.copy()
        if mag_bright is not None and not isf:
            for i, mm in mag_bright.items(): m[i] = mm
        if extinct:
            X = 1.0 / np.maximum(alt + 0.025 * np.exp(-alt / 0.04), 0.02)
            m = m + 0.22 * (X - 1)
        fl = gain * 10 ** (-0.4 * (m - 1.0)) * np.clip((mag_limit - m) / 0.8, 0, 1)
        if not isf:
            for i in hide: fl[i] = 0.0
        x, y, ok = project(E, fw, rt, up, fov, W, H)
        ok &= alt > -0.01
        splat(img, x[ok], y[ok], fl[ok], col[ok], sigma, mask)
        # a little halo round the brighter stars (lens / eye)
        b = ok & (fl > 0.8 * gain)
        if b.any():
            splat(img, x[b], y[b], fl[b] * 0.06, col[b], sigma * 5, mask)

def glare(img, x, y, flux, col, H_, spikes=True, rays_rot=0.0, scale=1.0):
    # a point too bright for the "lens": core, wide halo, faint diffraction spikes
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    s = scale
    core = np.exp(-d2 / (2 * (1.6 * s) ** 2)) * 1.0 / (2 * math.pi * (1.6 * s) ** 2)
    halo1 = np.exp(-np.sqrt(d2) / (5 * s)) / (2 * math.pi * (5 * s) ** 2)
    halo2 = np.exp(-np.sqrt(d2) / (28 * s)) / (2 * math.pi * (28 * s) ** 2)
    halo3 = 1.0 / (1 + d2 / (220 * s) ** 2) / (math.pi * (220 * s) ** 2 * 6)
    g = flux * (0.50 * core + 0.30 * halo1 + 0.15 * halo2 + 0.05 * halo3)
    if spikes:
        ang = np.arctan2(yy - y, xx - x) - rays_rot
        r = np.sqrt(d2) + 1
        sp = (np.exp(-((np.sin(2 * ang)) ** 2) * r * r / (2 * 1.1 ** 2) / 40) ) * np.exp(-r / (110 * s)) / (r * 40 * s)
        g = g + flux * 0.05 * sp
    img += g[..., None] * np.asarray(col, np.float32)

def tonemap(img, expo=1.0, sat=1.0, toe=0.0, presat=1.0):
    x = img * expo
    if presat != 1.0:
        l = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        x = np.maximum(l[..., None] + (x - l[..., None]) * presat, 0)
    # ACES fit (Narkowicz)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
    if sat != 1.0:
        l = y @ np.array([0.2126, 0.7152, 0.0722])
        y = np.clip(l[..., None] + (y - l[..., None]) * sat, 0, 1)
    return y ** (1 / 2.2)

def grain(y, amt=0.012, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amt, y.shape[:2]).astype(np.float32)
    n = gaussian_filter(n, 0.6) * 1.6
    return np.clip(y + n[..., None] * (0.4 + 0.6 * (1 - y)), 0, 1)

def save(y, path):
    Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=93)

def bloom(img, amt=0.08, sizes=(6, 24, 80)):
    out = img.copy()
    for i, s in enumerate(sizes):
        out += gaussian_filter(img, (s, s, 0)) * amt / (i + 1)
    return out

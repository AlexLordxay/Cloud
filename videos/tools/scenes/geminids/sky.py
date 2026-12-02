# «Геміниди» — the night sky over the Carpathians for a date and local time, and the meteors.
#   sky(plate, hour, ...) -> HDR image (H, W, 3): the plate's ground lit by the night (+ the hut's window, + the Moon),
#   the sky gradient and airglow, the Milky Way, the real stars (Yale BSC via betelgeuse/common.py), the Geminid
#   meteors (from the radiant in Gemini, RA 112°, Dec +33°) and all of it mirrored in the black ice of the lake.
# The meteors are a fixed random set on a story clock: each has a start time, a start point (angular distance from
# the radiant, position angle), a length, a duration, a peak brightness and a colour; bright ones leave a glowing
# train that fades over a second or two.
import math, os, sys
import numpy as np
import cv2
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('bcommon', os.path.join(TOOLS, 'scenes', 'betelgeuse', 'common.py'))
BC = _ilu.module_from_spec(_spec); _spec.loader.exec_module(BC); sys.modules['bcommon'] = BC
from bcommon import (STAR_V, STAR_M, STAR_C, FAINT_V, FAINT_M, FAINT_C, LINES, MWMAP, lst_deg, enu_basis, to_enu,
                     splat, glare, vec, D2R, tonemap)

WK = os.path.join(TOOLS, 'work', 'geminids')
if MWMAP is not None:
    from scipy.ndimage import gaussian_filter as _gf
    MWMAP = _gf(MWMAP.astype(np.float32), (9.0, 12.0, 0))
W, H = 1080, 1920
RADIANT = vec(112.3, 32.6)          # the Geminid radiant at the maximum (IMO)
DATE = (2026, 12, 13)
LAT_C, LON_C = 48.2, 24.5          # the Carpathians (Chornohora)

_PL = {}
def plate(name):
    if name not in _PL:
        d = dict(np.load(os.path.join(WK, f'plate_{name}.npz')))
        Hp, Wp = d['mask'].shape
        s = W / Wp
        for k in ('A', 'C', 'Wn', 'refl'):
            d[k] = cv2.resize(d[k], (W, H), interpolation=cv2.INTER_LINEAR)
        for k in ('mask', 'lake', 'depth'):
            d[k] = cv2.resize(d[k], (W, H), interpolation=cv2.INTER_LINEAR)
        _PL[name] = d
    return _PL[name]

def dir_enu(az, alt):
    a, e = math.radians(az), math.radians(alt)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])

def proj(V, fw, rt, up, fov):
    f = (H / 2) / math.tan(fov / 2)
    z = V @ fw
    x = W / 2 + (V @ rt) / np.maximum(z, 1e-6) * f; y = H / 2 - (V @ up) / np.maximum(z, 1e-6) * f
    return x, y, z > 0.05

def M_at(hour):
    """ENU basis for the local time (hours after midnight of 13 Dec may exceed 24)"""
    y, m, d = DATE
    return enu_basis(lst_deg(y, m, d + int(hour // 24), hour % 24, lon=LON_C), lat=LAT_C)

# ---------------------------------------------------------------- the meteors
class Meteor:
    pass

def make_meteors(n, t0, t1, seed, rate_shape=None, bright=1.0):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        m = Meteor()
        m.t = t0 + (t1 - t0) * rng.random()
        m.d0 = math.radians(4 + 60 * rng.random() ** 1.3)       # start: distance from the radiant
        m.pa = rng.random() * 2 * math.pi                         # direction away from it
        m.L = math.radians(6 + 22 * rng.random() ** 1.5)          # length on the sky
        m.dur = 0.35 + 0.9 * rng.random()
        mag = -3.5 + 6.0 * rng.random() ** 0.6                    # a few fireballs, most mag 0–2
        m.I = 10 ** (-0.4 * (mag - 1.0)) * bright
        c = rng.random()
        m.col = (1.0, 0.95, 0.85) if c < 0.55 else ((0.80, 1.0, 0.85) if c < 0.75 else ((1.0, 0.85, 0.55) if c < 0.9 else (0.75, 0.85, 1.0)))
        m.train = mag < -1.0
        out.append(m)
    return out

def plate_cam(name):
    """the camera of a plate (as land.py renders it), without loading the plate"""
    import land
    p = land.PLATES[name]
    fw, rt, up = land.look(p['az'], p['pitch'])
    return fw, rt, up, math.radians(p['fov'])

def screen_pt(m, u, name, hour):
    """where meteor m is at fraction u of its path, on plate name's screen at the given hour"""
    fw, rt, up, fov = plate_cam(name)
    S, D = meteor_path(m)
    E = _gc_point(S, D, m.L * u) @ M_at(hour).T
    x, y, ok = proj(E[None], fw, rt, up, fov)
    return float(x[0]), float(y[0]), bool(ok[0]) and E[2] > 0.10

def make_meteors_view(n, t0, t1, seed, name, hour, bright=1.0, ytop=150.0, ybot=0.60, margin=60.0):
    """n meteors that cross plate name's frame (their middle in the sky part of it), for a sky full of them"""
    out = []
    for m in make_meteors(n * 60, t0, t1, seed, bright=bright):
        x, y, ok = screen_pt(m, 0.5, name, hour)
        if ok and margin < x < W - margin and ytop < y < H * ybot:
            out.append(m)
            if len(out) >= n: break
    return out

def find_meteor(name, hour, u, target, heading, L, ytop=380.0):
    """(d0, pa) of a meteor whose point at fraction u of its path lands nearest the target pixel, travelling roughly
    along heading (screen dx, dy), and staying below ytop all along"""
    best = None
    m = Meteor(); m.L = L
    for d0 in np.radians(np.arange(6.0, 50.0, 1.0)):
        for pa in np.radians(np.arange(0.0, 360.0, 2.0)):
            m.d0 = d0; m.pa = pa
            x, y, ok = screen_pt(m, u, name, hour)
            if not ok: continue
            x2, y2, ok2 = screen_pt(m, min(1.0, u + 0.1), name, hour)
            x0, y0, ok0 = screen_pt(m, 0.0, name, hour)
            x1, y1, ok1 = screen_pt(m, 1.0, name, hour)
            if not (ok2 and ok0 and ok1) or min(y0, y1, y) < ytop: continue
            v = np.array([x2 - x, y2 - y]); v /= (np.linalg.norm(v) + 1e-9)
            cost = math.hypot(x - target[0], y - target[1]) + 300.0 * (1.0 - v @ np.asarray(heading) / np.linalg.norm(heading))
            if best is None or cost < best[0]: best = (cost, d0, pa)
    return best[1], best[2]

def _gc_point(a, b_dir, ang):
    """the point at angle ang from a along the great circle heading b_dir (unit, ⟂ a)"""
    return a * math.cos(ang) + b_dir * math.sin(ang)

def meteor_path(m):
    """unit vectors (equatorial) of the start and the direction of travel"""
    R = RADIANT
    e1 = np.cross(R, [0.0, 0.0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(R, e1)
    tang = e1 * math.cos(m.pa) + e2 * math.sin(m.pa)
    S = _gc_point(R, tang, m.d0)
    # the direction of travel at S: along the great circle away from the radiant
    D = -R * math.sin(m.d0) + tang * math.cos(m.d0)
    return S, D

def draw_meteors(img, mask, mets, t, M, fw, rt, up, fov, mirror=False, gain=1.0, show_back=0.0):
    """streaks into img (only where mask > 0: the sky, or the lake for the mirror). show_back: dashed lines back to
    the radiant (to show where the trails converge)"""
    for m in mets:
        age = t - m.t
        if age < 0 or age > m.dur + (2.2 if m.train else 0.0): continue
        S, D = meteor_path(m)
        k = min(1.0, age / m.dur)
        # the brightness along the flight: rises, peaks ~65 %, ends with a flare for the bright ones
        def lum(u):
            return math.sin(math.pi * min(1.0, u) ** 0.8) ** 1.3 + (0.8 if (m.train and 0.75 < u < 0.9) else 0.0)
        n = 240
        us = np.linspace(0, k, n)
        Vs = np.array([_gc_point(S, D, m.L * u) for u in us])
        E = Vs @ M.T
        if mirror: E[:, 2] = -E[:, 2]
        x, y, ok = proj(E, fw, rt, up, fov)
        if age < m.dur:
            # the moving head and a short fading tail
            w = np.exp(-((k - us) / 0.18) ** 2) * np.array([lum(u) for u in us])
            fl = w * m.I * gain * 0.9 * 70.0 / n
            splat(img, x[ok], y[ok], fl[ok], np.tile(m.col, (ok.sum(), 1)), 1.1, mask)
            splat(img, x[ok], y[ok], fl[ok] * 0.35, np.tile(m.col, (ok.sum(), 1)), 4.0, mask)
            if ok[-1] and m.I > 2.0:
                glare(img, float(x[-1]), float(y[-1]), m.I * gain * 45.0 * lum(k), m.col, H, spikes=False, scale=0.6)
        if m.train:
            # the train: a faint glowing line along the whole path, fading after the meteor is gone
            fade = min(1.0, age / m.dur) * math.exp(-max(0.0, age - m.dur) / 0.9)
            fl = np.full(n, 0.05 * m.I * gain * fade * 70.0 / n)
            splat(img, x[ok], y[ok], fl[ok], np.tile((0.65, 0.95, 0.80), (ok.sum(), 1)), 2.5, mask)
        if show_back > 0 and not mirror:
            # a faint dashed line back to the radiant
            back = np.array([_gc_point(S, -D, a) for a in np.linspace(0, m.d0 * 0.97, 40)])
            Eb = back @ M.T
            xb, yb, okb = proj(Eb, fw, rt, up, fov)
            dash = (np.arange(40) % 3 != 0) & okb
            splat(img, xb[dash], yb[dash], np.full(dash.sum(), 0.04 * show_back), np.tile((1.0, 0.8, 0.5), (dash.sum(), 1)), 1.0, mask)

# ---------------------------------------------------------------- the sky
def stars(img, mask, M, fw, rt, up, fov, gain, lim=6.6, faint=True, mirror=False):
    for V, mag, col, isf in ((STAR_V, STAR_M, STAR_C, False), (FAINT_V, FAINT_M, FAINT_C, True)):
        if isf and not faint: continue
        E = V @ M.T
        if mirror: E = E.copy(); E[:, 2] = -E[:, 2]
        alt = np.abs(E[:, 2])
        X = 1.0 / np.maximum(alt + 0.025 * np.exp(-alt / 0.04), 0.02)
        m = mag + 0.22 * (X - 1)
        fl = gain * 10 ** (-0.4 * (m - 1.0)) * np.clip((lim - m) / 0.8, 0, 1)
        x, y, ok = proj(E, fw, rt, up, fov)
        ok = ok & ((E[:, 2] > -0.01) if not mirror else (E[:, 2] < 0.01)) & (fl > 1e-4)
        rel = fl / (gain * 10 ** (-0.4 * (2.0 - 1.0)))
        for lo, hi, sg in ((0, 0.4, 0.85), (0.4, 1.5, 1.4), (1.5, 5, 2.2), (5, 1e9, 3.2)):
            c_ = ok & (rel >= lo) & (rel < hi)
            if c_.any(): splat(img, x[c_], y[c_], fl[c_] * (sg / 0.85) ** 1.5, col[c_], sg, mask)
        b = ok & (rel > 0.8)
        if b.any(): splat(img, x[b], y[b], fl[b] * 0.5, col[b], 5.0, mask)

_DIRS = {}
def pixel_dirs(fw, rt, up, fov):
    key = (tuple(np.round(fw, 6)), round(fov, 4))
    if key not in _DIRS:
        f = (H / 2) / math.tan(fov / 2)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        D = fw[None, None] + ((xx + 0.5 - W / 2) / f)[..., None] * rt[None, None] - ((yy + 0.5 - H / 2) / f)[..., None] * up[None, None]
        D /= np.linalg.norm(D, axis=2, keepdims=True)
        _DIRS[key] = D.astype(np.float32)
    return _DIRS[key]

def sky_glow(D, M, dusk=0.0, mw=1.0, glow_az=200.0, town=0.0, town_az=70.0):
    """the sky's own light per direction (ENU): night gradient + airglow band + far town glow + Milky Way + dusk"""
    alt = np.arcsin(np.clip(D[..., 2], -1, 1))
    az = np.arctan2(D[..., 0], D[..., 1])
    h = np.clip(alt, 0, None)
    out = np.zeros(D.shape, np.float32)
    out += (np.exp(-h / 0.35)[..., None] * np.array([0.0035, 0.0045, 0.0085]) + np.array([0.0007, 0.0010, 0.0022])).astype(np.float32)
    # airglow: a faint green-then-red band ~10–20° up
    ag = np.exp(-((np.degrees(h) - 12.0) / 9.0) ** 2)
    out += (ag[..., None] * np.array([0.0012, 0.0026, 0.0013])).astype(np.float32)
    # a far town's glow low in one direction
    dg = np.cos(az - math.radians(glow_az))
    out += (np.exp(-h / 0.08)[..., None] * np.clip(dg, 0, 1)[..., None] ** 6 * np.array([0.006, 0.0045, 0.003])).astype(np.float32)
    if town > 0:
        # a light-polluted sky: an orange dome over a near town, a grey wash all over
        dt = np.clip(np.cos(az - math.radians(town_az)), 0, 1)
        out += (town * (np.exp(-h / 0.22)[..., None] * (0.3 + 0.7 * dt[..., None] ** 2) * np.array([0.040, 0.026, 0.013])
                        + np.array([0.004, 0.0035, 0.003]))).astype(np.float32)
    if mw > 0 and MWMAP is not None:
        Eq = D @ M        # ENU -> equatorial (M rows are E, N, U in equatorial)
        ra = (np.degrees(np.arctan2(Eq[..., 1], Eq[..., 0])) % 360); de = np.degrees(np.arcsin(np.clip(Eq[..., 2], -1, 1)))
        fy = ((90 - de) / 180 * MWMAP.shape[0] - 0.5).astype(np.float32); fx = (ra / 360 * MWMAP.shape[1] - 0.5).astype(np.float32)
        mh, mw_ = MWMAP.shape[:2]
        x0 = np.floor(fx).astype(np.int64); y0 = np.clip(np.floor(fy).astype(np.int64), 0, mh - 2)
        ax = (fx - x0)[..., None]; ay = np.clip(fy - y0, 0, 1)[..., None]
        x0 %= mw_; x1 = (x0 + 1) % mw_
        mwv = ((MWMAP[y0, x0] * (1 - ax) + MWMAP[y0, x1] * ax) * (1 - ay) + (MWMAP[y0 + 1, x0] * (1 - ax) + MWMAP[y0 + 1, x1] * ax) * ay)
        out += (mwv * 0.30 * mw * np.clip(h / 0.15, 0, 1)[..., None]).astype(np.float32)
    if dusk > 0:
        # twilight in the south-west: warm at the horizon, deep blue above
        dw = np.clip(np.cos(az - math.radians(232.0)), 0, 1)
        out += (dusk * (np.exp(-h / 0.12)[..., None] * (dw[..., None] ** 2) * np.array([0.05, 0.025, 0.012])
                       + np.exp(-h / 0.5)[..., None] * np.array([0.004, 0.008, 0.020]))).astype(np.float32)
    return out

def scene(name, hour, t, mets=(), win=1.0, moon=0.0, dusk=0.0, star_gain=1.0, mw=1.0, back=0.0, night=2.6, lim=7.2, town=0.0):
    p = plate(name)
    fw, rt, up, fov = p['fw'], p['rt'], p['up'], math.radians(float(p['fov']))
    M = M_at(hour)
    D = pixel_dirs(fw, rt, up, fov)
    msk = p['mask']; lake = p['lake']
    img = (p['A'] * night + p['Wn'] * win + p['C'] * moon).astype(np.float32)
    sky = sky_glow(D, M, dusk=dusk, mw=mw, town=town) * 1.5
    img = img * (1 - msk[..., None]) + sky * msk[..., None]
    stars(img, msk, M, fw, rt, up, fov, gain=14.0 * star_gain, lim=lim)
    draw_meteors(img, msk, mets, t, M, fw, rt, up, fov, gain=1.0)
    # the mirror: the sky reflected in the black ice (directions mirrored), blurred a little, darkened
    if lake.max() > 0.01:
        ref = np.zeros_like(img)
        Dm = p['refl']
        ok = lake > 0.01
        rs = np.zeros_like(img); rs[ok] = sky_glow(Dm[ok][None], M, dusk=dusk, mw=mw, town=town)[0]
        ref += rs
        lm = (lake > 0.01).astype(np.float32)
        stars(ref, lm, M, fw, rt, up, fov, gain=14.0 * star_gain, lim=lim - 1.0, faint=False, mirror=True)
        draw_meteors(ref, lm, mets, t, M, fw, rt, up, fov, mirror=True, gain=1.0)
        ref = cv2.GaussianBlur(ref, (0, 0), 1.3)
        img += ref * lake[..., None] * 0.55
    return img, (M, fw, rt, up, fov)

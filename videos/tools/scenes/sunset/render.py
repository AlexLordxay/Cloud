# «Найраніший захід» — every frame (1080x1920, 30 fps). Shots (video seconds; the voice runs from 0.3 s):
#   SPACE    0–7.6    the Earth from orbit on 12 Dec, 15:30→15:47 Kyiv time: the terminator over Ukraine, the Sun at the limb
#   SET      7.2–11.9 the ground: the Sun sets into a channel of the Dnipro reservoir at 15:54 (telephoto, birds)
#   RISE     11.9–15.2 31 Dec: the Sun comes up at 7:58 over the same reservoir (snow)
#   DUSK     15.2–20.0 «як так?»: the blue hour over the town, the lights come on (the day bars are drawn in captions.py)
#   NOON     20.0–29.0 the noon Sun on the meridian, day after day (1→31 Dec): the noon creeps from 11:47 to 12:01
#   SDAY     29.0–33.4 the Earth turning: the solar day is longer than 24 h
#   ORBIT    33.4–43.7 the orbit: the Earth at perihelion (3 Jan) moves fastest
#   AXIS     43.7–48.2 the tilt of the axis
#   STROBE   48.2–54.2 12:00 by the clock, day after day: the Sun lags behind
#   GRAPH    54.2–75.2 the evening over the town (the sunrise/sunset curves are drawn in captions.py)
#   LATER    75.2–80.4 16:00 by the clock, 12 Dec → 31 Jan: the evenings get lighter
#   ASK      80.4–89   evening | morning, split
#   python3 render.py [workers] [frame …]  |  python3 render.py still t1 t2 …
import math, os, sys, json
import numpy as np
from PIL import Image, ImageDraw
from multiprocessing import Pool
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'winter_sun'))
import land as LD
import town as TN
from common import sm, ramp, lerp, lerpv, nrm, ease, ll, cam, cam_dir, project, W, H, FPS
import earthw as E
import importlib.util
_spec = importlib.util.spec_from_file_location('ws_render', os.path.join(TOOLS, 'scenes', 'winter_sun', 'render.py'))
WS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(WS)

WORK = os.path.join(TOOLS, 'work', 'sunset'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']
LAT, LON = '50.4501', '30.5234'

# ---------------------------------------------------------------- time and the Sun
import ephem
def utc(y, mo, d, hh, mm, ss=0.0):
    """Kyiv winter time (UTC+2) -> ephem date"""
    return ephem.Date((y, mo, d, hh - 2, mm, ss))

def sun_altaz(date):
    o = ephem.Observer(); o.lat, o.lon = LAT, LON; o.pressure = 0; o.date = date
    s = ephem.Sun(o)
    return math.degrees(s.alt), math.degrees(s.az)

def body_altaz(name, date):
    o = ephem.Observer(); o.lat, o.lon = LAT, LON; o.pressure = 0; o.date = date
    b = getattr(ephem, name)(o)
    return math.degrees(b.alt), math.degrees(b.az)

def sun_ecef(date):
    """the Sun's direction in the Earth-fixed frame (x: lon 0, z: north)"""
    s = ephem.Sun(); s.compute(date)
    o = ephem.Observer(); o.lon = '0'; o.lat = '0'; o.date = date
    gst = o.sidereal_time()
    lon = float(s.ra) - float(gst); dec = float(s.dec)
    return np.array([math.cos(dec) * math.cos(lon), math.cos(dec) * math.sin(lon), math.sin(dec)])

def kmin(t, keys):
    """piecewise-linear keys [(video s, value)]"""
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b: return va + (vb - va) * (t - a) / (b - a)
    return keys[-1][1]

# ---------------------------------------------------------------- post
def aces(v):
    a, b, c, d, f = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((v * (a * v + b)) / (v * (c * v + d) + f), 0, 1)

def post(img, expo, bloom_k=0.6, vig=0.25, sat_k=1.08, grain=0.012, seed=0):
    x = np.nan_to_num(img, nan=0.0, posinf=50.0) * expo
    b = np.clip(x - 1.0, 0, 60).astype(np.float32)
    if b.max() > 0:
        s = b.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
        acc = gaussian_filter(s, (2, 2, 0)) * 0.5 + gaussian_filter(s, (8, 8, 0)) * 0.35 + gaussian_filter(s, (30, 30, 0)) * 0.3
        x = x + np.repeat(np.repeat(acc, 4, 0), 4, 1) * bloom_k
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - vig * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    x = x * v[..., None]
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lt = aces(lum)
    y1 = x * (lt / np.maximum(lum, 1e-6))[..., None]
    y = y1 * 0.7 + aces(x) * 0.3
    l = y.mean(axis=2, keepdims=True)
    y = np.clip(l + (y - l) * sat_k, 0, 1) ** (1 / 2.2)
    if grain:
        rng = np.random.default_rng(seed)
        y = y + (rng.random((H, W, 1), np.float32) - 0.5) * grain
    return np.clip(y, 0, 1)

def to_u8(a): return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

# ---------------------------------------------------------------- the ground render (with the town)
_T = {}
def town():
    if not _T:
        t, tid, m = TN.load()
        _T['t'] = t; _T['tid'] = tid; _T['m'] = (m['az0'], m['el1'], m['res']); _T['smokes'] = m['smokes']
    return _T

def ground(cam_, date, t, lights=0.0, clouds=(0.5, 0.35), snow=0.4, wind=None, ripple=0.012, lamp_k=0.06, sun=None, reeds=None, mk=1.0):
    T_ = town()
    alt, az = sun if sun is not None else sun_altaz(date)
    img, ex = LD.render(cam_, alt, az, t, town=T_['t'], tid=T_['tid'], town_meta=T_['m'], clouds_cov=clouds,
                        wind_t=t * 1.0 if wind is None else wind, snow=snow, ripple=ripple, lights_on=lights, lamp_k=lamp_k,
                        reeds=(1.0 if cam_[2] > 20 else 0.0) if reeds is None else reeds, mk=mk)
    return img, ex, (alt, az)

def auto_expo(img, key=0.55, pct=93):
    v = float(np.percentile(img.mean(axis=2), pct))
    return key / max(v, 1e-5)

# ---------------------------------------------------------------- birds: a flock crossing the frame
def birds(img, t, t0, t1, cx0, cy0, cx1, cy1, n=14, size=9.0, col=0.02, seed=3):
    if not (t0 <= t <= t1): return
    k = (t - t0) / (t1 - t0)
    rng = np.random.default_rng(seed)
    offs = rng.normal(0, 1, (n, 2)) * np.array([70.0, 26.0])
    ph = rng.random(n) * 6.28
    sz = size * rng.uniform(0.7, 1.25, n)
    mask = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mask)
    for i in range(n):
        x = cx0 + (cx1 - cx0) * k + offs[i, 0] + 8 * math.sin(t * 1.3 + i)
        y = cy0 + (cy1 - cy0) * k + offs[i, 1] + 5 * math.sin(t * 2.1 + i * 2)
        f = math.sin(t * 11.0 + ph[i])                      # wing beat
        s = sz[i]
        wy = -f * s * 0.55
        pts = [(x - s, y + wy), (x - s * 0.45, y - s * 0.05 + wy * 0.4), (x, y + s * 0.12), (x + s * 0.45, y - s * 0.05 + wy * 0.4),
               (x + s, y + wy), (x + s * 0.45, y + s * 0.18), (x, y + s * 0.3), (x - s * 0.45, y + s * 0.18)]
        d.polygon(pts, fill=255)
    m = np.asarray(mask.resize((W, H)), np.float32) / 255.0
    m = gaussian_filter(m, 0.6)
    img *= (1 - m[..., None])
    img += m[..., None] * col

# ---------------------------------------------------------------- smoke from the chimneys (soft puffs, lit by the sky)
def smoke(img, cam_, t, amb, strength=1.0):
    if strength <= 0: return
    T_ = town()
    fovk = (H / 2) / math.tan(math.radians(cam_[2]) / 2)
    pixm = 1.0 / (fovk * LD.D_BANK * 1000.0)             # radians per metre at the far bank
    acc = np.zeros((H // 2, W // 2), np.float32)
    for k, (az, z) in enumerate(T_['smokes']):
        if abs(((az - cam_[0] + 180) % 360) - 180) > cam_[2] * 0.4 + 2: continue
        for j in range(10):
            age = ((t * 0.35 + j / 10 + k * 0.137) % 1.0)
            hz = z + age * 18.0
            dx = age * 14.0 + 2.0 * math.sin(t * 0.7 + j + k)
            el = math.degrees(math.atan((hz - LD.H_OBS * 1000) / (LD.D_BANK * 1000)))
            p = LD.to_screen(cam_, el, az + math.degrees(dx / (LD.D_BANK * 1000)))
            if p is None: continue
            r = (1.2 + age * 5.0) / (LD.D_BANK * 1000) * fovk / 2
            if r < 0.6: continue
            x, y = p[0] / 2, p[1] / 2
            x0, x1 = int(max(0, x - 3 * r)), int(min(W // 2, x + 3 * r + 1)); y0, y1 = int(max(0, y - 3 * r)), int(min(H // 2, y + 3 * r + 1))
            if x1 <= x0 or y1 <= y0: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            acc[y0:y1, x0:x1] += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)) * 0.22 * (1 - age) * strength
    if acc.max() <= 0: return
    a = np.clip(np.repeat(np.repeat(acc, 2, 0), 2, 1), 0, 0.8)
    col = np.asarray(amb, np.float32) * 0.35
    img *= (1 - a[..., None]); img += a[..., None] * col

# ---------------------------------------------------------------- SPACE: the Earth from orbit, the terminator over Ukraine
KYIV = (50.45, 30.52)
_SV = {}
def space_view(t):
    """camera over the night side, east of the terminator, looking west along the Sun: it sets behind the limb"""
    k = ease(min(1.0, t / 7.6))
    date = ephem.Date(utc(2026, 12, 12, 15, 30) + kmin(t, [(0.0, 0.0), (7.6, 17.0)]) / 1440.0)
    s = sun_ecef(date)
    alt = lerp(950.0, 520.0, k); lat = lerp(51.0, 50.6, k)
    dip = math.acos(E.RE / (E.RE + alt))
    # the Sun above the limb: +2.6° at the start, behind it (-0.6°) at 7.2 s
    target = math.radians(kmin(t, [(0.0, 2.6), (7.2, -0.6), (7.6, -0.9)]))
    lo, hi = 32.0, 90.0
    for _ in range(40):
        mid = (lo + hi) / 2
        up = ll(lat, mid)
        e = math.asin(float(s @ up)) + dip
        if e > target: lo = mid
        else: hi = mid
    lon = (lo + hi) / 2
    up = ll(lat, lon)
    o = up * (E.RE + alt)
    sh = nrm(s - up * (s @ up))                     # the Sun's horizontal direction
    pitch = dip + math.radians(lerp(9.0, 7.0, k))
    f = nrm(sh * math.cos(pitch) - up * math.sin(pitch))
    return cam_dir(o, f, up, lerp(44.0, 34.0, k)), s

def shot_space(t):
    c, s = space_view(t)
    img = np.zeros((H, W, 3), np.float32)
    from common import sky as starsky
    starsky(img, c, WS.GAL, 0.8, stars=1.0, band=0.25)
    E.earth(img, c, s, sun_k=18.0, disc_k=4.0, disc_rad=math.radians(0.27), cloud_k=0.5, night_k=4.0, snow=0.85, expo=0.45, air_k=1.0)
    # night: the dark ground goes deep blue (the city lights and the lit limb stay as they are)
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    kk = np.clip(lum / 0.12, 0, 1)[..., None]; kk = kk * kk * (3 - 2 * kk)
    img = img * (np.array([0.32, 0.45, 0.85], np.float32) * (1 - kk) + kk)
    lab = {'shot': 'space'}
    x, y, z = WS.proj1(c, ll(*KYIV) * E.RE)
    lab['kyiv'] = [x, y]
    x, y, z = WS.proj1(c, c[0] + s * 1e5)
    lab['sun'] = [x, y]
    return post(img, 1.0, bloom_k=0.9, vig=0.2, sat_k=1.15, grain=0.0), lab

# ---------------------------------------------------------------- SET: the Sun goes down into the channel (12 Dec)
def clock_set(t):     # minutes after 15:00 (Kyiv) for the SPACE+SET stretch: 15:30 at 0 s … 15:57 at 11.9 s
    return kmin(t, [(0.0, 30.0), (7.6, 47.0), (10.75, 54.0), (11.9, 57.0)])

def shot_set(t):
    m = clock_set(t)
    date = ephem.Date(utc(2026, 12, 12, 15, 0) + m / 1440.0)
    k = ease((t - 7.2) / 4.7)
    fov = math.exp(lerp(math.log(float(os.environ.get('F0', 30.0))), math.log(float(os.environ.get('F1', 12.0))), k))
    cam_ = (lerp(232.2, 232.85, k), fov * 0.12 - 0.5, fov)
    img, ex, (alt, az) = ground(cam_, date, t, lights=lerp(0.0, 0.07, k), clouds=(0.62, 0.22), snow=0.35, ripple=0.016)
    expo = float(os.environ.get('XK', 0.30)) / max(1e-4, float(np.percentile(img.mean(axis=2), 50)))
    smoke(img, cam_, t, ex['amb'])
    birds(img, t, 7.4, 10.4, -150, 640, 1250, 520, n=13, size=10.0, col=0.0)
    lab = {'shot': 'set'}
    p = LD.to_screen(cam_, alt + LD.refr(alt), az)
    if p: lab['sun'] = list(p)
    return post(img, expo, bloom_k=0.55, seed=int(t * 30)), lab

# ---------------------------------------------------------------- RISE: 31 Dec, the Sun comes up at 7:58
def clock_rise(t):    # minutes after 7:00
    return kmin(t, [(11.9, 51.0), (14.2, 58.5), (15.2, 61.0)])

def shot_rise(t):
    m = clock_rise(t)
    date = ephem.Date(utc(2026, 12, 31, 7, 0) + m / 1440.0)
    k = ease((t - 11.9) / 3.3)
    cam_ = (lerp(127.2, 127.6, k), lerp(-0.1, 0.0, k), lerp(8.0, 7.0, k))
    img, ex, (alt, az) = ground(cam_, date, t, lights=lerp(0.22, 0.12, k), clouds=(0.42, 0.1), snow=0.95, ripple=0.008, mk=0.55)
    expo = float(os.environ.get('XK', 0.30)) / max(1e-4, float(np.percentile(img.mean(axis=2), 50)))
    smoke(img, cam_, t, ex['amb'])
    lab = {'shot': 'rise'}
    img *= np.array([0.86, 0.96, 1.18], np.float32)          # a frosty morning: cooler
    return post(img, expo, bloom_k=0.55, seed=int(t * 30) + 7), lab

# ---------------------------------------------------------------- DUSK: «як так?» — the blue hour, the lights come on
def shot_dusk(t):
    k = (t - 15.2) / 4.8
    m = lerp(62.0, 74.0, k)                            # 16:02 → 16:14 on 12 Dec
    date = ephem.Date(utc(2026, 12, 12, 16, 0) + (m - 60.0) / 1440.0)
    cam_ = (lerp(228.0, 231.0, ease(k)), lerp(12.0, 11.0, ease(k)), 48.0)
    img, ex, _ = ground(cam_, date, t, lights=lerp(0.25, 0.6, k), clouds=(0.5, 0.45), snow=0.35)
    expo = 0.55 / max(1e-4, float(np.percentile(img.mean(axis=2), 90)))
    smoke(img, cam_, t, ex['amb'], 0.6)
    return post(img, expo, seed=int(t * 30) + 11), {'shot': 'dusk'}

# ---------------------------------------------------------------- NOON: the noon Sun on the meridian, 1 → 31 Dec
NOON_T0, NOON_T1 = 20.0, 29.0
_N = {}
def noon_times():
    if not _N:
        o = ephem.Observer(); o.lat, o.lon = LAT, LON; o.pressure = 0
        out = []
        for d in range(1, 32):
            o.date = ephem.Date((2026, 12, d, 0, 0, 0))
            tr = o.next_transit(ephem.Sun())
            out.append(ephem.Date(tr))
        _N['n'] = out
    return _N['n']

def noon_day(t):
    """the day (1…31, fractional) shown at time t in the NOON shot"""
    return kmin(t, [(NOON_T0, 1.0), (NOON_T0 + 1.2, 1.0), (NOON_T1 - 0.8, 31.0), (NOON_T1, 31.0)])

def shot_noon(t, strobe=False):
    if strobe:
        day = kmin(t, [(48.2, 1.0), (48.9, 1.0), (53.6, 31.0), (54.2, 31.0)])
    else:
        day = noon_day(t)
    di = int(min(31, max(1, math.floor(day + 0.5))))
    if strobe:
        date = utc(2026, 12, di, 12, 0)
    else:
        date = noon_times()[di - 1]
    k = (t - (48.2 if strobe else NOON_T0)) / 6.0
    cam_ = (180.0 + (lerp(-1.2, 1.2, ease(min(1.0, k))) if not strobe else -1.6), 11.0 if not strobe else 12.0, 30.0 if not strobe else 24.0)
    # every day its own clouds and its own snow
    rng = np.random.default_rng(di * 31 + 5)
    cl = (float(rng.uniform(0.2, 0.5)), float(rng.uniform(0.15, 0.5)))
    snow = float(min(1.0, 0.25 + di / 31 * 0.75))
    img, ex, (alt, az) = ground(cam_, ephem.Date(date), t, lights=0.0, clouds=cl, snow=snow, wind=di * 37.0 + t * 0.6, ripple=0.012, mk=0.28)
    expo = float(os.environ.get('XN', 0.30)) / max(1e-4, float(np.percentile(img.mean(axis=2), 50)))
    smoke(img, cam_, t, ex['amb'], 0.8)
    lab = {'shot': 'strobe' if strobe else 'noon', 'day': di}
    p = LD.to_screen(cam_, alt + LD.refr(alt), az)
    if p: lab['sun'] = list(p)
    s0 = LD.to_screen(cam_, 0.0, 180.0); s1 = LD.to_screen(cam_, 30.0, 180.0)
    lab['meridian'] = [s0[0], s0[1], s1[0], s1[1]]
    if strobe:
        # the Sun at 12:00 on the days so far: ghost discs
        pts = []
        for d in range(1, di + 1):
            a2, z2 = sun_altaz(utc(2026, 12, d, 12, 0))
            q = LD.to_screen(cam_, a2 + LD.refr(a2), z2)
            if q: pts.append([q[0], q[1], d])
        lab['ghosts'] = pts
    return post(img, expo, sat_k=1.25, seed=int(t * 30) + 13), lab

# ---------------------------------------------------------------- the space shots, from «Чому взимку холодно»
L_DEC12 = WS.L_date(346.0)
def shot_sday(t):
    """the Earth turning, Kyiv marked: from the morning side into noon (it faces the Sun)"""
    k = (t - 29.0) / 4.4
    L = WS.L_date(346.0)
    P = WS.epos(L)
    sdir = nrm(-P)
    th0 = WS.theta_noon(L, 30.5) - 1.1; th1 = WS.theta_noon(L, 30.5) + 0.12
    th = lerp(th0, th1, ease(min(1.0, k)))
    K0 = WS.ecl_to_ecef(th0).T @ ll(*KYIV); K1 = WS.ecl_to_ecef(th1).T @ ll(*KYIV)
    v = nrm(nrm(K0 + K1) * 1.0 + sdir * 0.25 + np.array([0, 0, 0.15]))
    d = lerp(0.046, 0.040, ease(k))
    c = cam(P + v * d, P, [0, 0, 1.0], 40)
    lab = {'shot': 'sday'}
    img = WS.orbit_picture(c, t, L, th, 1.0, WS.SMAG, orbit_a=0.0, ghost=0.0, lab=lab, snow=1.0)
    Kp = P + (WS.ecl_to_ecef(th).T @ ll(*KYIV)) * WS.R_EARTH
    x, y, z = WS.proj1(c, Kp)
    lab['kyiv'] = [x, y, 1.0]
    lab['noon'] = float(nrm(Kp - P) @ sdir)
    xs, ys, zs = WS.proj1(c, P + sdir * WS.R_EARTH * 2.2)
    lab['sundir'] = [xs, ys]
    return WS.post(img, 1.0, grade=True), lab

def shot_orbit(t):
    k = (t - 33.4) / 10.3
    c = WS.orbit_cam(lerp(0.0, 4.0, ease(k)), el0=40.0, el1=52.0, d0=820.0, d1=720.0, az=30.0)
    # the Earth runs around the year (Dec → Jan → …), fastest near perihelion (Kepler): a year in ~8 s
    run = ease(min(1.0, max(0.0, (t - 34.2) / 8.6)))
    day = 300.0 + run * 160.0
    L = WS.L_date(day % 365.25)
    lab = {'shot': 'orbit', 'day': day % 365.25}
    img = WS.orbit_picture(c, t, L, WS.theta_noon(L, 30.5) + t * 0.2, WS.EMAG_FAR, WS.SMAG, orbit_a=1.0,
                           ghost=ramp(t, 35.0, 36.0), lab=lab)
    # the perihelion point
    x, y, z = WS.proj1(c, WS.epos(WS.L_JAN3)); lab['peri'] = [x, y]
    return WS.post(img, 1.0, grade=True), lab

def shot_axis(t):
    T0 = 43.7
    k = (t - T0) / 4.5
    L = WS.L_date(346.0)
    P = WS.epos(L)
    sdir = nrm(-P)
    side = nrm(np.cross([0, 0, 1.0], sdir))
    v = nrm(side + np.array([0, 0, lerp(0.5, 0.18, ease(min(1.0, k * 1.5)))]) + sdir * 1.35)
    c = cam(P + v * lerp(0.048, 0.044, ease(k)), P, [0, 0, 1.0], 40)
    lab = {'shot': 'axis'}
    th = WS.face_theta(c[0] - P, 26.0) + (t - T0) * 0.25
    img = WS.orbit_picture(c, t, L, th, 1.0, WS.SMAG, orbit_a=0.0, ghost=0.0, axis_a=ramp(t, T0 + 0.4, T0 + 1.1), lab=lab)
    return WS.post(img, 1.0, grade=True), lab

# ---------------------------------------------------------------- GRAPH: the evening over the town, slowly
def shot_graph(t):
    k = (t - 54.2) / 21.0
    m = lerp(52.0, 70.0, k)                    # 15:52 → 16:10, 12 Dec
    date = ephem.Date(utc(2026, 12, 12, 15, 0) + m / 1440.0)
    cam_ = (lerp(236.0, 226.0, ease(k)), lerp(11.5, 12.5, ease(k)), 50.0)
    img, ex, _ = ground(cam_, date, t, lights=lerp(0.0, 0.5, k), clouds=(0.55, 0.45), snow=0.35)
    expo = 0.55 / max(1e-4, float(np.percentile(img.mean(axis=2), 90)))
    smoke(img, cam_, t, ex['amb'], 0.6)
    return post(img, expo, seed=int(t * 30) + 17), {'shot': 'graph'}

# ---------------------------------------------------------------- LATER: 16:00 by the clock, 12 Dec → 31 Jan
def later_day(t):
    return kmin(t, [(75.2, 0.0), (75.8, 0.0), (79.8, 50.0), (80.4, 50.0)])

def shot_later(t):
    dd = later_day(t)
    date = ephem.Date(utc(2026, 12, 12, 16, 0) + int(dd))
    cam_ = (238.0, 9.0, 40.0)
    alt, az = sun_altaz(date)
    img, ex, _ = ground(cam_, date, t, lights=max(0.0, 0.35 - alt * 0.08), clouds=(0.45, 0.4), snow=0.6, wind=int(dd) * 23.0 + t)
    expo = 0.5 / max(1e-4, float(np.percentile(img.mean(axis=2), 90))) * lerp(0.8, 1.0, min(1.0, dd / 50))
    lab = {'shot': 'later', 'day': int(dd)}
    p = LD.to_screen(cam_, alt + LD.refr(alt), az)
    if p: lab['sun'] = list(p)
    return post(img, expo, seed=int(t * 30) + 19), lab

# ---------------------------------------------------------------- ASK: evening | morning
def shot_ask(t):
    ev_date = ephem.Date(utc(2026, 12, 12, 16, 8) + (t - 80.4) / 1440.0 * 2)
    mo_date = ephem.Date(utc(2026, 12, 31, 7, 28) + (t - 80.4) / 1440.0 * 2)
    a, _, _ = ground((232.0, 11.0, 46.0), ev_date, t, lights=0.45, clouds=(0.5, 0.4), snow=0.35)
    b, _, _ = ground((128.0, 11.0, 46.0), mo_date, t, lights=0.55, clouds=(0.35, 0.5), snow=0.95)
    ea = 0.55 / max(1e-4, float(np.percentile(a.mean(axis=2), 90)))
    eb = 0.55 / max(1e-4, float(np.percentile(b.mean(axis=2), 90)))
    A = post(a, ea, seed=int(t * 30) + 23); B = post(b, eb * 0.85, seed=int(t * 30) + 29)
    # a diagonal split that opens from the middle
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    k = ease(min(1.0, (t - 80.4) / 0.8))
    edge = (xx - W / 2) + (yy - H / 2) * 0.18 - lerp(W * 0.6, 0.0, k)
    m = np.clip(edge / 2.0 + 0.5, 0, 1)[..., None]
    out = A * (1 - m) + B * m
    line = np.exp(-(edge / 2.5) ** 2)[..., None] * 0.6
    out = out * (1 - line) + line
    return out, {'shot': 'ask'}

# ---------------------------------------------------------------- the timeline (overlaps dissolve)
SHOTS = [(0.0, 7.6, shot_space), (7.2, 11.9, shot_set), (11.75, 15.2, shot_rise), (15.05, 20.0, shot_dusk),
         (19.85, 29.0, shot_noon), (28.85, 33.4, shot_sday), (33.25, 43.7, shot_orbit), (43.55, 48.2, shot_axis),
         (48.05, 54.2, lambda t: shot_noon(t, strobe=True)), (54.05, 75.2, shot_graph), (75.05, 80.4, shot_later),
         (80.25, DUR + 1, shot_ask)]

def frame(t):
    act = [(a, b, f) for a, b, f in SHOTS if a <= t <= b]
    out = None; lab = {}
    for a, b, f in act:
        im, lb = f(t)
        if out is None: out = im; lab = lb
        else:
            prev_end = max(bb for aa, bb, ff in act if ff is not f and aa < a)
            kk = sm((t - a) / max(1e-3, prev_end - a))
            out = out * (1 - kk) + im * kk
            if kk > 0.5: lab = lb
    if out is None: out = np.zeros((H, W, 3), np.float32)
    return Image.fromarray(to_u8(out)), lab

def job(i):
    p = os.path.join(OUT, f'f_{i:05d}.jpg')
    if os.path.exists(p): return i, None
    im, lab = frame(i / FPS)
    im.save(p + '.tmp.jpg', quality=94); os.replace(p + '.tmp.jpg', p)
    return i, lab

def jsonable(d):
    out = {}
    for k_, v in d.items():
        if isinstance(v, (list, tuple, np.ndarray)): out[k_] = [float(x) if not isinstance(x, list) else [float(y) for y in x] for x in v]
        elif isinstance(v, (int, float, np.floating)): out[k_] = float(v)
        else: out[k_] = v
    return out

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        sp = os.environ.get('STILL_DIR', '/tmp')
        for a in sys.argv[2:]:
            im, lab = frame(float(a)); im.save(os.path.join(sp, f'st_{a}.jpg'), quality=90); print(a, jsonable(lab), flush=True)
        sys.exit()
    n = int(DUR * FPS)
    todo = [int(a) for a in sys.argv[2:]] if len(sys.argv) > 2 else [i for i in range(n) if not os.path.exists(os.path.join(OUT, f'f_{i:05d}.jpg'))]
    LP = os.path.join(WORK, 'labels.json')
    labs = json.load(open(LP)) if os.path.exists(LP) else {}
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        for cnt, (i, lab) in enumerate(pool.imap_unordered(job, todo, chunksize=1)):
            if lab is not None: labs[str(i)] = jsonable(lab)
            if cnt % 30 == 0:
                print('frame', cnt, '/', len(todo), flush=True)
                json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w'))
    print('frames done', n)

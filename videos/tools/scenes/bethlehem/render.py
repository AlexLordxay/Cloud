# «Віфлеємська зоря: що бачили волхви?» — every frame, 1080x1920, 30 fps.
# The sky over Bethlehem (31.705° N, 35.20° E) as it was: the stars of the Yale catalogue precessed to the date (Astronomy
# Engine: EQJ -> horizon of date, with refraction), the planets and the Moon from Astronomy Engine, the twilight sky of
# christmas/comp.py (the Earth's shadow, the Belt of Venus) with an afterglow in the west, over the land panorama (land.py).
# Dates are Gregorian in the code (Astronomy Engine); the captions give the historians' Julian dates (+2 days then).
#   HOOK    17 Jun 2 BC (Julian), dusk: one dazzling «star» low in the west over the little town
#   SPIN    the sky turning back through the centuries (the stars wheel round the pole), a year counter
#   JS      7 BC: a telephoto field on Pisces, months in seconds: Jupiter and Saturn pass each other three times
#   COMET   spring 5 BC, before dawn in the east: a «broom star» over the rift (an artist's view)
#   ZOOM    17 Jun 2 BC again: a telescope view of the «star» — two points, Venus and Jupiter 2′ apart — pulling out to the town
#   END     the town under the star
#   python3 render.py [workers] [frame …]   /   python3 render.py still t1 t2 …
import math, os, sys, json, importlib.util
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
K = _load('comp', os.path.join(TOOLS, 'scenes', 'christmas', 'comp.py'))
import astronomy as AE
W, H, FPS = 1080, 1920, 30
WORK = os.path.join(TOOLS, 'work', 'bethlehem'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']; T = CFG['times']
OBS = AE.Observer(31.705, 35.200, 780)

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ramp(t, a, b): return sm((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k
def ease(x):
    x = min(1.0, max(0.0, x)); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2

# ---------------------------------------------------------------- the sky of a date
SS_2BC = AE.SearchRiseSet(AE.Body.Sun, OBS, AE.Direction.Set, AE.Time.Make(-1, 6, 15, 0, 0, 0), 1)   # = 17 Jun 2 BC Julian
def t_2bc(minutes_after_sunset): return SS_2BC.AddDays(minutes_after_sunset / 1440.0)

_CAT = {}
def catalog_vecs():
    if not _CAT:
        ra, de, mag, bv = K.catalog()
        a, d = np.radians(ra), np.radians(de)
        _CAT['v'] = np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], 1)
        _CAT['mag'] = mag; _CAT['bv'] = bv; _CAT['rgb'] = K.bv_rgb(bv)
    return _CAT

def hor_matrix(t):
    r = AE.Rotation_EQJ_HOR(t, OBS)
    return np.array(r.rot, float).T          # column-vector convention: hor = M @ eqj

def to_altaz(hv):
    """horizon vectors (x north, y west, z up) -> alt, az (deg, from north through east), with refraction"""
    alt = np.degrees(np.arcsin(np.clip(hv[..., 2], -1, 1)))
    az = np.degrees(np.arctan2(-hv[..., 1], hv[..., 0])) % 360
    alt = alt + np.where(alt > -1, 1.02 / np.tan(np.radians(alt + 10.3 / (alt + 5.11))) / 60.0, 0)
    return alt, az

def body_altaz(body, t):
    eq = AE.Equator(body, t, OBS, True, True); h = AE.Horizon(t, OBS, eq.ra, eq.dec, AE.Refraction.Normal)
    return h.azimuth, h.altitude

def view(az, pitch, fov):
    fw, rt, up = K.look(az, pitch); return dict(fw=fw, rt=rt, up=up, fov=fov)

def px(P, az, alt):
    return K.screen_of(P, W, H, az, alt)

def glow_point(img, p, mag, col, scale=1.0, k=1.0, ray=0.0):
    """a point source of a given magnitude: a tight core and a soft halo (and fine rays for the brightest)"""
    if p is None: return
    x, y = p
    b = 10 ** (-0.4 * (mag - 1.0)) * 0.09 * k
    R = int(60 * scale + 40)
    x0, x1 = max(0, int(x - R)), min(W, int(x + R)); y0, y1 = max(0, int(y - R)), min(H, int(y + R))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - x, yy - y; r2 = dx * dx + dy * dy
    core = np.exp(-r2 / (2 * (1.1 * scale) ** 2)) * b * 2.2
    halo = np.exp(-r2 / (2 * (5.0 * scale) ** 2)) * b * 0.30 + np.exp(-r2 / (2 * (22.0 * scale) ** 2)) * b * 0.05
    rays = (np.exp(-np.abs(dx) / 1.2) * np.exp(-np.abs(dy) / (26 * scale)) + np.exp(-np.abs(dy) / 1.2) * np.exp(-np.abs(dx) / (26 * scale))) * b * 0.035 * ray
    img[y0:y1, x0:x1] += (core + halo + rays)[..., None] * np.asarray(col, np.float32)

def draw_stars(img, P, t, mlim, skymask, M=None, extra_rot=None):
    C = catalog_vecs()
    M = hor_matrix(t) if M is None else M
    hv = C['v'] @ M.T
    if extra_rot is not None: hv = hv @ extra_rot.T
    alt, az = to_altaz(hv)
    ok = (alt > 0.3) & (C['mag'] < mlim + 0.8)
    V = K.altaz_vec(az[ok], alt[ok]); x, y, z = K.project(P, W, H, V)
    m = C['mag'][ok]; c = C['rgb'][ok]; al = alt[ok]
    vis = (z > 0) & (x > -4) & (x < W + 4) & (y > -4) & (y < H + 4)
    lay = np.zeros((H, W, 3), np.float32)
    k_ = (H / 2) / math.tan(math.radians(P['fov']) / 2) / 1771.0       # zoomed views show the stars a little bigger
    for xi, yi, mi, ci, ai in zip(x[vis], y[vis], m[vis], c[vis], al[vis]):
        fade = sm((mlim + 0.6 - mi) / 1.2)
        if fade <= 0: continue
        ext = 10 ** (-0.4 * 0.25 / max(0.15, math.sin(math.radians(ai))))
        b = 10 ** (-0.4 * (mi - 1.0)) * fade * ext * 0.09
        r = (0.9 + 0.9 * min(b * 8, 1.6) ** 0.5) * min(2.2, max(1.0, k_ ** 0.3))
        cv2.circle(lay, (int(xi * 16), int(yi * 16)), max(1, int(r * 16)), tuple(float(v) for v in ci * b), -1, cv2.LINE_AA, 4)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.6) + K.soft_blur(lay, 5, 2) * 0.6
    img += lay * skymask[..., None]

def sky_radiance(D, salt, saz):
    """a twilight sky built for every direction (christmas/comp.py only painted the east): a deep blue overhead, a pale
    glow over the set Sun — warm orange right at the horizon, yellowish above, a hint of turquoise where it meets the
    blue — and the Earth's shadow with the Belt of Venus only on the side away from the Sun"""
    alt = np.degrees(np.arcsin(np.clip(D[..., 2], -1, 1)))
    az = np.degrees(np.arctan2(D[..., 0], D[..., 1])) % 360
    dz = np.abs((az - saz + 180) % 360 - 180)
    dep = max(0.0, -salt)
    a = np.maximum(alt, 0.0)
    f1 = math.exp(-max(0.0, dep - 3.0) / 5.2) + 0.03          # the whole sky dims as the Sun sinks
    zen = np.array([0.0065, 0.0125, 0.034], np.float32)
    low = np.array([0.016, 0.022, 0.040], np.float32)
    kz = np.clip(a / 60.0, 0, 1)[..., None] ** 0.7
    sky = (low * (1 - kz) + zen * kz) * f1
    # the glow over the set Sun
    f2 = math.exp(-max(0.0, dep - 1.0) / 4.8)
    hgt = 3.0 + dep * 0.45                                     # the band lies lower as it fades
    wid = 38.0 + dep * 2.0
    g = np.exp(-a / hgt) * np.exp(-(dz / wid) ** 2) * f2
    warm = np.exp(-a / (hgt * 0.45))[..., None]
    col = np.array([0.30, 0.135, 0.040], np.float32) * warm + np.array([0.15, 0.13, 0.075], np.float32) * (1 - warm)
    sky = sky + g[..., None] * col
    halo = np.exp(-a / (hgt * 3.2)) * np.exp(-(dz / (wid * 1.8)) ** 2) * f2 * 0.45
    sky = sky + halo[..., None] * np.array([0.030, 0.045, 0.048], np.float32)          # the turquoise transition
    # the side away from the Sun: the Earth's shadow and a faint Belt of Venus
    anti = np.clip((dz - 95.0) / 60.0, 0, 1)
    if dep < 8.0:
        sh_top = 0.9 * dep
        belt = np.exp(-((a - (sh_top + 4.5)) / 4.0) ** 2) * anti * math.exp(-max(0.0, dep - 3.0) / 2.5)
        sky = sky + belt[..., None] * np.array([0.040, 0.022, 0.030], np.float32)
        shd = (1 / (1 + np.exp((a - sh_top) / 1.2)) * anti)[..., None]
        sky = sky * (1 - 0.35 * shd) + np.array([0.010, 0.014, 0.030], np.float32) * 0.35 * shd * f1
    return sky.astype(np.float32)

# ---------------------------------------------------------------- the land (panorama)
_PANO = None
def pano():
    global _PANO
    if _PANO is None:
        z = np.load(os.path.join(WORK, 'pano.npz'))
        _PANO = {k: (z[k].astype(np.float32) if z[k].dtype in (np.float16, np.uint8) else z[k]) for k in z.files}
    return _PANO

def land_layers(P, D):
    alt = np.degrees(np.arcsin(np.clip(D[..., 2], -1, 1))); azp = np.degrees(np.arctan2(D[..., 0], D[..., 1])) % 360
    Pn = pano(); AZ0_, AZS, ALT0_, ALT1_, RES_ = Pn['meta']
    mx = (((azp - AZ0_) % 360) / RES_ - 0.5).astype(np.float32); my = ((ALT1_ - alt) / RES_ - 0.5).astype(np.float32)
    def rm(k, inter=cv2.INTER_LINEAR, border=0.0):
        return cv2.remap(Pn[k], mx, my, inter, borderMode=cv2.BORDER_REPLICATE if k in ('KIND', 'DIST', 'NZ') else cv2.BORDER_CONSTANT, borderValue=border)
    A = np.where(alt < ALT0_, 1.0, rm('A'))
    return dict(A=A, KIND=rm('KIND', cv2.INTER_NEAREST), DIST=rm('DIST', cv2.INTER_NEAREST), NZ=rm('NZ'), CAP=rm('CAP'), LIT=rm('LIT'), FL=rm('FL'), alt=alt, az=azp)

def frame_sky_land(t, tt, P, mlim=None, planets=True, moon=True, comet=None, sun_override=None, star_rot=None, lamp=1.0, expo=6.5, zoom_points=None):
    """one landscape frame: the sky of Astronomy-Engine time tt seen through view P"""
    saz, salt = body_altaz(AE.Body.Sun, tt) if sun_override is None else sun_override
    Dh = K.pixel_dirs(P, W // 2, H // 2)
    sky = cv2.resize(sky_radiance(Dh, salt, saz), (W, H), interpolation=cv2.INTER_LINEAR)
    D = K.pixel_dirs(P, W, H)
    L = land_layers(P, D)
    skym = np.clip(1 - L['A'], 0, 1)
    img = sky.copy()
    if mlim is None: mlim = float(np.clip(-0.6 + (-salt - 4.0) * 0.55, -1.0, 5.5))
    draw_stars(img, P, tt, mlim, skym, extra_rot=star_rot)
    lab = {'sun_alt': salt}
    if planets:
        for body, nm, col in ((AE.Body.Venus, 'venus', (1.0, 0.98, 0.92)), (AE.Body.Jupiter, 'jupiter', (1.0, 0.94, 0.82)),
                              (AE.Body.Saturn, 'saturn', (1.0, 0.90, 0.70)), (AE.Body.Mars, 'mars', (1.0, 0.7, 0.5))):
            az, al = body_altaz(body, tt)
            if al < -1: continue
            p = px(P, az, al)
            if p is None: continue
            mag = AE.Illumination(body, tt).mag
            ext = 10 ** (-0.4 * 0.25 / max(0.12, math.sin(math.radians(max(al, 0.5)))))
            m_eff = mag - 2.5 * math.log10(ext)
            if 0 <= p[1] < H and 0 <= p[0] < W and skym[int(p[1]), int(p[0])] < 0.5: continue
            glow_point(img, p, m_eff, col, scale=1.0, k=sm((mlim + 3.5 - mag) / 1.5), ray=1.0 if mag < -1 else 0.0)
            lab[nm] = list(p)
    if moon:
        mo = K.draw_moon.__wrapped__(img, P, W, H, tt, skym) if hasattr(K.draw_moon, '__wrapped__') else None
    if comet is not None: comet(img, P, skym, lab)
    # the land: sky-lit ground, dark olives and cypresses, stone houses with warm lamps; haze by distance
    top = sky_radiance(K.altaz_vec(np.linspace(0, 360, 24, endpoint=False), np.full(24, 45.0)), salt, saz).mean(axis=0)
    wg = sky_radiance(K.altaz_vec(np.array([saz]), np.array([3.0])), salt, saz)[0]
    Dz = K.altaz_vec(L['az'][::4, ::4], np.full_like(L['az'][::4, ::4], 1.0))
    hz = cv2.resize(sky_radiance(Dz, salt, saz), (W, H), interpolation=cv2.INTER_LINEAR)
    KIND, NZ, CAP = L['KIND'], L['NZ'], L['CAP']
    soil = np.array([0.55, 0.46, 0.38], np.float32)
    ground = (top[None, None, :] * (0.30 + 0.45 * NZ[..., None]) + hz * 0.16) * soil * np.where(L['DIST'] > 500, 0.72, 1.0)[..., None]
    tree = top[None, None, :] * 0.10 * np.array([0.55, 0.65, 0.55], np.float32) + (top + wg * 0.6)[None, None, :] * CAP[..., None] * 0.07
    stone = np.array([0.80, 0.72, 0.60], np.float32)
    house = top[None, None, :] * (0.30 + 0.9 * CAP[..., None]) * stone + wg[None, None, :] * CAP[..., None] * 0.35
    far = top[None, None, :] * 0.25 * np.array([0.6, 0.6, 0.65], np.float32)
    rock = top[None, None, :] * (0.34 + 0.45 * CAP[..., None]) * np.array([0.70, 0.67, 0.62], np.float32)
    wool = top[None, None, :] * (0.32 + 0.4 * CAP[..., None]) * np.array([0.82, 0.78, 0.72], np.float32)
    land = np.where((KIND == 2)[..., None], tree, np.where((KIND == 3)[..., None], house, np.where((KIND == 4)[..., None], far,
           np.where((KIND == 5)[..., None], rock, np.where((KIND == 6)[..., None], wool, ground)))))
    # the shepherds' fire lights the ground, the stones and the sheep round it
    fl = 0.85 + 0.15 * math.sin(t * 13.1) * math.sin(t * 7.7 + 1.0)
    alb = np.where((KIND == 6)[..., None], 0.8, np.where((KIND == 2)[..., None], 0.25, 0.55))
    land = land + (L['FL'] * fl)[..., None] * alb * np.array([0.55, 0.26, 0.08], np.float32) * 0.11
    # a thin mist in the valley under the town
    Dd = L['DIST']; vm = (np.clip((Dd - 90) / 250, 0, 1) * np.clip((1500 - Dd) / 500, 0, 1) * (L['KIND'] != 0)).astype(np.float32)[..., None]
    land = land * (1 - 0.06 * vm) + hz * 0.06 * vm
    fz = (1 - np.exp(-L['DIST'] / 22000.0))[..., None]
    land = land * (1 - fz) + hz * 0.9 * fz
    lamp_c = np.array([1.0, 0.58, 0.22], np.float32)
    land = land + (L['LIT'] * lamp * (0.92 + 0.08 * math.sin(t * 5.3)))[..., None] * lamp_c * 0.9
    img = img * skym[..., None] + land * (1 - skym[..., None])
    fire_draw(img, P, t, salt)
    lum = np.clip(img - 0.12, 0, None)
    img = img + K.soft_blur(lum, 4, 2) * 0.22 + K.soft_blur(lum, 20, 4) * 0.06
    out = K.tone(img, expo)
    # crisper: a little local contrast (unsharp mask) and a firmer black point
    bl = cv2.GaussianBlur(out, (0, 0), 3.0)
    out = np.clip(out + (out - bl) * 0.55, 0, 1)
    out = np.clip((out - 0.035) / 0.965, 0, 1) ** 1.08
    yy, xx = np.ogrid[0:H, 0:W]
    v = 1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.55) / (H * 0.6)) ** 2)
    return np.clip(out * np.clip(v, 0.6, 1)[..., None], 0, 1), lab

_FIRE = None
def fire_draw(img, P, t, salt):
    """the shepherds' fire: a small flickering flame, its glow, and a thin smoke rising and drifting (screen space)"""
    global _FIRE
    if _FIRE is None: _FIRE = np.load(os.path.join(WORK, 'fire.npy'))
    az, alt, d = _FIRE
    p = px(P, az, alt)
    if p is None or not (-100 < p[0] < W + 100 and -100 < p[1] < H + 100): return
    k = (H / 2) / math.tan(math.radians(P['fov']) / 2)
    s = k * 0.8 / d                                   # pixels per metre at the fire
    x, y = p
    fl = 0.8 + 0.2 * math.sin(t * 17.0) * math.sin(t * 9.3 + 0.5)
    yy, xx = np.ogrid[0:H, 0:W]
    dx = (xx - x) / max(1.0, s); dy = (yy - y) / max(1.0, s)
    flame = np.exp(-(dx / 0.35) ** 2 - ((dy + 0.35) / 0.55) ** 2) * (dy < 0.3)
    glow = np.exp(-(dx ** 2 + dy ** 2) / (2 * 2.5 ** 2))
    img += (flame * 0.55 * fl)[..., None] * np.array([1.0, 0.60, 0.22], np.float32) + (glow * 0.0175 * fl)[..., None] * np.array([1.0, 0.5, 0.15], np.float32)
    # smoke: puffs rising, widening, drifting with a light wind to the left
    for j in range(14):
        ph = ((t * 0.18 + j / 14.0) % 1.0)
        hm = 0.6 + ph * 9.0
        cx = x - s * (ph ** 1.4) * 3.5 + s * 0.3 * math.sin(t * 0.7 + j)
        cy = y - s * hm
        rad = s * (0.35 + ph * 1.6)
        a = 0.05 * (1 - ph) ** 1.5
        sm_ = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rad * rad)) * a
        img += sm_[..., None] * np.array([0.05, 0.05, 0.06], np.float32) * (1 + 3 * math.exp(-ph * 6))

# ---------------------------------------------------------------- shots
HOOK_VIEW = (278.0, 12.0, 46.0)
def hook_tt(t): return t_2bc(lerp(50.0, 55.0, ease(min(1.0, max(0.0, t / 8.0)))))

def shot_hook(t):
    k = ease(t / (T['spin'] + 0.6))
    P = view(lerp(278.0, 278.6, k), lerp(12.0, 12.4, k), lerp(46.0, 44.0, k))
    return frame_sky_land(t, hook_tt(t), P)

# SPIN: the sky wheels round the pole (the centuries running back), star trails; the planets hidden meanwhile
POLE = None
def rot_about(axis, ang):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); c, s_ = math.cos(ang), math.sin(ang)
    Kx = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + s_ * Kx + (1 - c) * Kx @ Kx
def shot_spin(t):
    a0, a1 = T['spin'] - 0.4, T['js'] + 0.2
    k = (t - a0) / (a1 - a0)
    sp = ease(min(1.0, max(0.0, k)))
    P = view(lerp(278.6, 300.0, sp), lerp(12.4, 22.0, sp), 46.0)
    tt = hook_tt(a0)
    # angular speed: up then down; trails from 6 sub-steps
    pole = np.array([math.cos(math.radians(31.705)), 0.0, math.sin(math.radians(31.705))])   # horizon frame: x north, z up
    total = 2 * math.pi * 1.25
    ang = lambda q: total * (3 * q * q - 2 * q ** 3)
    saz, salt = body_altaz(AE.Body.Sun, tt)
    Dh = K.pixel_dirs(P, W // 2, H // 2)
    sky = cv2.resize(sky_radiance(Dh, salt - 7.0 * math.sin(math.pi * min(1.0, k)), saz), (W, H), interpolation=cv2.INTER_LINEAR)
    D = K.pixel_dirs(P, W, H); L = land_layers(P, D); skym = np.clip(1 - L['A'], 0, 1)
    img = sky.copy()
    M = hor_matrix(tt)
    q0 = min(1.0, max(0.0, k)); dq = 0.03
    # continuous star trails: each star's path over the last dq of the spin, drawn as an anti-aliased polyline,
    # brightest at its head (as a long exposure that keeps going)
    C = catalog_vecs(); hv0 = C['v'] @ M.T
    sel = C['mag'] < 5.0
    hv0 = hv0[sel]; mags = C['mag'][sel]; cols = C['rgb'][sel]
    NS = 14
    pts = []
    for j in range(NS):
        q = max(0.0, q0 - dq * j / (NS - 1))
        R = rot_about(pole, -ang(q))
        hv = hv0 @ R.T
        alt, az = to_altaz(hv)
        V = K.altaz_vec(az, alt); x, y, z = K.project(P, W, H, V)
        pts.append((x, y, z, alt))
    lay = np.zeros((H, W, 3), np.float32)
    for i in range(len(mags)):
        b = 10 ** (-0.4 * (mags[i] - 1.0)) * 0.09 * 1.4
        if b < 0.002: continue
        for j in range(NS - 1):
            x0, y0, z0, a0_ = pts[j][0][i], pts[j][1][i], pts[j][2][i], pts[j][3][i]
            x1, y1, z1, a1_ = pts[j + 1][0][i], pts[j + 1][1][i], pts[j + 1][2][i], pts[j + 1][3][i]
            if z0 <= 0 or z1 <= 0 or a0_ < 0.3 or a1_ < 0.3: continue
            if not (-50 < x0 < W + 50 and -50 < y0 < H + 50): continue
            w_ = (1 - j / (NS - 1)) ** 1.5
            cv2.line(lay, (int(x0 * 8), int(y0 * 8)), (int(x1 * 8), int(y1 * 8)), tuple(float(v) for v in cols[i] * b * (0.35 + 0.65 * w_)), 2, cv2.LINE_AA, 3)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8) * 1.6 + K.soft_blur(lay, 4, 2) * 0.5
    img += lay * skym[..., None]
    out, lab = finish_land(t, img, P, L, tt, salt - 7.0 * math.sin(math.pi * min(1.0, k)), saz)
    lab['year'] = lerp(2026.0, -6.0, ease(min(1.0, max(0.0, (t - T['spin']) / (T['js'] - T['spin'] - 0.6)))))
    return out, lab

# JS: 7 BC, a telephoto field (equatorial, east up): Jupiter and Saturn, months in seconds
JS_T0 = AE.Time.Make(-6, 4, 10, 0, 0, 0); JS_DAYS = 255
def eqd_vec(ra_h, dec):
    a, d = math.radians(ra_h * 15), math.radians(dec)
    return np.array([math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d)])
def shot_js(t):
    a0, a1 = T['js'] - 0.5, T['comet'] + 0.5
    k = (t - a0) / (a1 - a0)
    run = sm(min(1.0, max(0.0, (t - T['js'] - 0.3) / (T['comet'] - T['js'] - 1.4))))
    tt = JS_T0.AddDays(JS_DAYS * run)
    ra0, de0 = 349.0 / 15, -6.2
    c = eqd_vec(ra0, de0); e = np.array([-math.sin(math.radians(ra0 * 15)), math.cos(math.radians(ra0 * 15)), 0.0])
    n = np.cross(c, e)
    fov = lerp(21.0, 19.0, ease(k))
    P = dict(fw=c, rt=n, up=e, fov=fov)
    img = np.zeros((H, W, 3), np.float32) + np.array([0.0015, 0.0025, 0.006], np.float32)
    # the stars, precessed to the date (EQJ -> EQD)
    C = catalog_vecs(); Rq = np.array(AE.Rotation_EQJ_EQD(tt).rot, float).T
    v = C['v'] @ Rq.T
    x, y, z = K.project(P, W, H, v)
    ok = (z > 0) & (x > -5) & (x < W + 5) & (y > -5) & (y < H + 5) & (C['mag'] < 7.0)
    lay = np.zeros((H, W, 3), np.float32)
    for xi, yi, mi, ci in zip(x[ok], y[ok], C['mag'][ok], C['rgb'][ok]):
        b = 10 ** (-0.4 * (mi - 1.0)) * 0.34
        r = 1.2 + 1.3 * min(b * 8, 1.6) ** 0.5
        cv2.circle(lay, (int(xi * 16), int(yi * 16)), max(1, int(r * 16)), tuple(float(q) for q in ci * b), -1, cv2.LINE_AA, 4)
    img += cv2.GaussianBlur(lay, (0, 0), 0.7) + K.soft_blur(lay, 5, 2) * 0.5
    # the trails (a stacked time-lapse: faint), then the planets now
    lab = {}
    trail = np.zeros((H, W), np.float32); trail2 = np.zeros((H, W), np.float32)
    for body, tr in ((AE.Body.Jupiter, trail), (AE.Body.Saturn, trail2)):
        pts = []
        for q in np.linspace(0.0, run, max(2, int(run * 400))):
            eq = AE.Equator(body, JS_T0.AddDays(JS_DAYS * q), OBS, True, True); vv = eqd_vec(eq.ra, eq.dec)
            xx, yy, zz = K.project(P, W, H, vv[None]); pts.append((int(xx[0] * 4), int(yy[0] * 4)))
        if len(pts) > 1: cv2.polylines(tr, [np.array(pts, np.int32)], False, 1.0, 7, cv2.LINE_AA, 2)
    img += cv2.GaussianBlur(trail, (0, 0), 3.0)[..., None] * np.array([0.0035, 0.0030, 0.0022], np.float32)
    img += cv2.GaussianBlur(trail2, (0, 0), 3.0)[..., None] * np.array([0.0035, 0.0028, 0.0018], np.float32)
    for body, nm, col in ((AE.Body.Jupiter, 'jupiter', (1.0, 0.95, 0.85)), (AE.Body.Saturn, 'saturn', (1.0, 0.88, 0.66))):
        eq = AE.Equator(body, tt, OBS, True, True); vv = eqd_vec(eq.ra, eq.dec)
        xx, yy, zz = K.project(P, W, H, vv[None]); pp = (float(xx[0]), float(yy[0]))
        glow_point(img, pp, AE.Illumination(body, tt).mag, col, scale=1.3, ray=0.6)
        lab[nm] = list(pp)
    sep = AE.AngleBetween(AE.GeoVector(AE.Body.Jupiter, tt, True), AE.GeoVector(AE.Body.Saturn, tt, True))
    lab['sep'] = sep; lab['day'] = JS_DAYS * run
    out = K.tone(img + K.soft_blur(np.clip(img - 0.1, 0, None), 6, 2) * 0.3, 6.5)
    return np.clip(out, 0, 1), lab

# COMET: spring 5 BC, before dawn, east: a «broom star» rising (an artist's view; Han shu: Qianniu = Capricornus)
CM_TT = AE.SearchRiseSet(AE.Body.Sun, OBS, AE.Direction.Rise, AE.Time.Make(-4, 3, 25, 0, 0, 0), 1).AddDays(-56 / 1440)
COMET_J2000 = (20.45, -15.5)            # RA h, Dec — the head, in Capricornus
def comet_draw_factory(tt, k):
    def draw(img, P, skym, lab):
        M = hor_matrix(tt)
        hv = M @ eqd_vec(*COMET_J2000)
        alt, az = to_altaz(hv[None]); alt, az = float(alt[0]), float(az[0])
        ph = px(P, az, alt)
        saz, salt = body_altaz(AE.Body.Sun, tt)
        ps = px(P, saz, salt)
        if ph is None: return
        if ps is None: dirv = np.array([0.35, -1.0])
        else: dirv = np.array([ph[0] - ps[0], ph[1] - ps[1]])
        dirv = dirv / (np.linalg.norm(dirv) + 1e-9)
        nrm_ = np.array([-dirv[1], dirv[0]])
        kpx = (H / 2) / math.tan(math.radians(P['fov']) / 2)
        Lp = kpx * math.radians(17.0)                      # the tail, ~17° long
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx - ph[0], yy - ph[1]
        u = dx * dirv[0] + dy * dirv[1]; v = dx * nrm_[0] + dy * nrm_[1]
        uu = np.clip(u / Lp, 0, None)
        # the dust tail: broad, curved a little, yellowish; the ion tail: narrow, straight, bluish
        curve = 0.10 * Lp * uu ** 2
        wd = 6 + 90 * uu ** 0.9
        dust = np.exp(-((v - curve) / wd) ** 2) * np.exp(-uu * 2.4) * (u > 0)
        ion = np.exp(-(v / (3 + 18 * uu)) ** 2) * np.exp(-uu * 1.6) * (u > 0) * (0.6 + 0.4 * np.sin(uu * 40 + v * 0.05) ** 2)
        r2 = dx * dx + dy * dy
        coma = np.exp(-r2 / (2 * 7.0 ** 2)) * 1.6 + np.exp(-r2 / (2 * 22.0 ** 2)) * 0.25
        b = 0.12 * k
        img += ((dust * 0.55)[..., None] * np.array([1.0, 0.92, 0.74], np.float32) + (ion * 0.35)[..., None] * np.array([0.62, 0.80, 1.0], np.float32)
                + coma[..., None] * np.array([0.95, 1.0, 0.95], np.float32)) * b * skym[..., None]
        lab['comet'] = list(ph)
    return draw

def shot_comet(t):
    a0, a1 = T['comet'] - 0.5, T['zoom'] + 0.5
    k = ease((t - a0) / (a1 - a0))
    tt = CM_TT.AddDays(lerp(0.0, 14.0, k) / 1440)
    hv = hor_matrix(tt) @ eqd_vec(*COMET_J2000); hal, haz = to_altaz(hv[None]); hal, haz = float(hal[0]), float(haz[0])
    P = view(haz + lerp(6.0, 4.0, k), hal - lerp(11.0, 9.5, k), lerp(60.0, 56.0, k))
    return frame_sky_land(t, tt, P, comet=comet_draw_factory(tt, ramp(t, a0, a0 + 1.5)), lamp=0.25)

# ZOOM: the «star» in a telescope — Venus (gibbous) and Jupiter with its moons 2′ apart — then out to the town
def disc(img, p, rpx, col, frac=1.0, lit_dir=(1.0, 0.0), bands=False, gain=1.0):
    if p is None: return
    x, y = p; R = int(rpx * 9 + 12)
    x0, x1 = max(0, int(x - R)), min(W, int(x + R)); y0, y1 = max(0, int(y - R)), min(H, int(y + R))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = (xx - x) / rpx, (yy - y) / rpx
    r2 = dx * dx + dy * dy
    inside = np.clip((1 - np.sqrt(r2)) * rpx + 0.5, 0, 1)
    mu = np.sqrt(np.clip(1 - r2, 0, 1))
    shade = 0.45 + 0.55 * mu
    if frac < 0.999:
        lx, ly = lit_dir; a = dx * lx + dy * ly
        perp = -dx * ly + dy * lx
        term = (2 * frac - 1) * np.sqrt(np.clip(1 - perp * perp, 0, 1))
        shade = shade * np.clip((a - (-term)) * rpx * 0.5 + 0.5, 0, 1)
    if bands: shade = shade * (0.85 + 0.15 * np.cos(dy * 9.0)) * (1 - 0.18 * np.exp(-((dy - 0.25) / 0.1) ** 2))
    img[y0:y1, x0:x1] += (inside * shade * gain)[..., None] * np.asarray(col, np.float32)
    halo = np.exp(-r2 / 3.0) * 0.025 * gain
    img[y0:y1, x0:x1] += halo[..., None] * np.asarray(col, np.float32)

def shot_zoom(t):
    a0, a1 = T['zoom'] - 0.5, T['end'] + 0.5
    tt = hook_tt(8.0)
    zk = ease(min(1.0, max(0.0, (t - T['reveal']) / 4.4)))
    fov = math.exp(lerp(math.log(0.30), math.log(46.0), zk))
    vaz, val = body_altaz(AE.Body.Venus, tt); jaz, jal = body_altaz(AE.Body.Jupiter, tt)
    caz, cal = (vaz + jaz) / 2, (val + jal) / 2
    off = min(cal - 12.4, 0.30 * fov * sm(zk * 1.6))
    P = view(caz + (278.6 - caz) * min(1.0, off / max(1e-6, cal - 12.4)), cal - off, fov)
    if fov < 20.0:
        # the telescope view: a dark-blue field, the two discs, Jupiter's moons, faint stars
        saz, salt = body_altaz(AE.Body.Sun, tt)
        Dh = K.pixel_dirs(P, W // 4, H // 4)
        img = cv2.resize(sky_radiance(Dh, salt, saz), (W, H), interpolation=cv2.INTER_LINEAR)
        draw_stars(img, P, tt, 7.5, np.ones((H, W), np.float32))
        kpx = (H / 2) / math.tan(math.radians(fov) / 2)
        pv = px(P, vaz, val); pj = px(P, jaz, jal)
        ps = px(P, saz, salt)
        ld = (1.0, 0.0)
        if ps is not None and pv is not None:
            dv = np.array([ps[0] - pv[0], ps[1] - pv[1]]); dv = dv / (np.linalg.norm(dv) + 1e-9); ld = (float(dv[0]), float(dv[1]))
        rv = max(1.0, kpx * math.radians(26.0 / 3600) / 2); rj = max(1.0, kpx * math.radians(34.0 / 3600) / 2)
        g = min(1.0, (20.0 - fov) / 6.0)
        disc(img, pv, rv, (1.6, 1.55, 1.45), frac=0.46, lit_dir=ld, gain=g * 0.75)
        disc(img, pj, rj, (1.15, 1.02, 0.85), bands=True, gain=g * 0.26)
        jm = AE.JupiterMoons(tt); gj = AE.GeoVector(AE.Body.Jupiter, tt, True)
        M = hor_matrix(tt)
        for mname in ('io', 'europa', 'ganymede', 'callisto'):
            sv = getattr(jm, mname)
            vv = np.array([gj.x + sv.x, gj.y + sv.y, gj.z + sv.z]); vv = vv / np.linalg.norm(vv)
            al, az = to_altaz((M @ vv)[None])
            glow_point(img, px(P, float(az[0]), float(al[0])), 5.3, (1.0, 0.97, 0.9), scale=1.0, k=g)
        # crossfade into the wide landscape as the field opens
        lab = {'venus': list(pv) if pv else None, 'jupiter': list(pj) if pj else None, 'fov': fov}
        out = K.tone(img + K.soft_blur(np.clip(img - 0.4, 0, None), 4, 2) * 0.12, 6.5)
        if fov > 8.0:
            wide, lb = frame_sky_land(t, tt, P)
            q = sm((fov - 8.0) / 12.0); out = out * (1 - q) + wide * q
        return np.clip(out, 0, 1), lab
    out, lab = frame_sky_land(t, tt, P)
    lab['fov'] = fov
    return out, lab

def shot_end(t):
    P = view(278.6, 12.4, 44.0)
    return frame_sky_land(t, hook_tt(8.0 + (t - T['end']) * 0.2), P)

def finish_land(t, img, P, L, tt, salt, saz):
    """the land part of frame_sky_land for a sky image drawn elsewhere (SPIN)"""
    top = sky_radiance(K.altaz_vec(np.linspace(0, 360, 24, endpoint=False), np.full(24, 45.0)), salt, saz).mean(axis=0)
    Dz = K.altaz_vec(L['az'][::4, ::4], np.full_like(L['az'][::4, ::4], 1.0))
    hz = cv2.resize(sky_radiance(Dz, salt, saz), (W, H), interpolation=cv2.INTER_LINEAR)
    KIND, NZ, CAP = L['KIND'], L['NZ'], L['CAP']
    soil = np.array([0.55, 0.46, 0.38], np.float32)
    ground = (top[None, None, :] * (0.30 + 0.45 * NZ[..., None]) + hz * 0.16) * soil * np.where(L['DIST'] > 500, 0.72, 1.0)[..., None]
    tree = top[None, None, :] * 0.10 * np.array([0.55, 0.65, 0.55], np.float32)
    house = top[None, None, :] * (0.30 + 0.9 * CAP[..., None]) * np.array([0.80, 0.72, 0.60], np.float32)
    land = np.where((KIND == 2)[..., None], tree, np.where((KIND == 3)[..., None], house, ground))
    land = land + L['LIT'][..., None] * np.array([1.0, 0.58, 0.22], np.float32) * 0.9
    skym = np.clip(1 - L['A'], 0, 1)
    img = img * skym[..., None] + land * (1 - skym[..., None])
    out = K.tone(img + K.soft_blur(np.clip(img - 0.12, 0, None), 4, 2) * 0.22, 6.5)
    bl = cv2.GaussianBlur(out, (0, 0), 3.0)
    out = np.clip(out + (out - bl) * 0.55, 0, 1)
    return np.clip((out - 0.035) / 0.965, 0, 1) ** 1.08, {}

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
            lab = dict(lab, **lb) if kk > 0.5 else dict(lb, **lab)
    if out is None: out = np.zeros((H, W, 3), np.float32)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)), lab

SHOTS = [(0.0, T['spin'] + 0.2, shot_hook), (T['spin'] - 0.4, T['js'] + 0.2, shot_spin), (T['js'] - 0.5, T['comet'] + 0.5, shot_js),
         (T['comet'] - 0.5, T['zoom'] + 0.5, shot_comet), (T['zoom'] - 0.5, T['end'] + 0.5, shot_zoom), (T['end'] - 0.1, DUR + 1, shot_end)]

def job(i):
    p = os.path.join(OUT, f'f_{i:05d}.jpg')
    if os.path.exists(p): return i, None
    im, lab = frame(i / FPS)
    im.save(p + '.tmp.jpg', quality=94); os.replace(p + '.tmp.jpg', p)
    return i, lab

def jsonable(d):
    out = {}
    for k_, v in d.items():
        if isinstance(v, (list, tuple, np.ndarray)): out[k_] = [float(x) for x in v]
        elif v is None: continue
        else: out[k_] = float(v)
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
                print('frame', cnt, '/', len(todo), flush=True); json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w'))
    print('frames done', n)

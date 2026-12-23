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
    ground = (top[None, None, :] * (0.30 + 0.45 * NZ[..., None]) + hz * 0.16) * soil * np.where(L['DIST'] > 500, 0.72, 1.0)[..., None] + (wg[None, None, :] * CAP[..., None] * 0.6)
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
    land = land + (L['FL'] * fl)[..., None] * alb * np.array([0.55, 0.26, 0.08], np.float32) * 0.5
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
    img += (flame * 3.0 * fl)[..., None] * np.array([1.0, 0.62, 0.22], np.float32) + (glow * 0.10 * fl)[..., None] * np.array([1.0, 0.5, 0.15], np.float32)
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
def shot_hook(t):
    # 60 min after sunset: the Sun ~11° down, the «star» at ~24° in the west over the town
    k = ease(t / (T['spin'] + 0.6))
    tt = t_2bc(lerp(50.0, 55.0, k))
    P = view(lerp(278.0, 279.0, k), lerp(12.0, 12.5, k), lerp(46.0, 42.0, k))
    out, lab = frame_sky_land(t, tt, P)
    return out, lab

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

SHOTS = [(0.0, DUR + 1, shot_hook)]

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

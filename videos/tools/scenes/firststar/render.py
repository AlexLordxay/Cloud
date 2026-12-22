# «Перша зоря на Святвечір: о котрій у вашому місті» (24.12.2026) — every frame, 1080x1920, 30 fps.
# Realistic, no drawn lines: the Earth renderer of «Найдовша ніч року» (NASA Blue/Black Marble, air, clouds, city lights,
# the real Sun from ephem) and the twilight sky of «Перша зоря Святвечора» (christmas/comp.py: the Earth's shadow, the
# Belt of Venus, the real stars by magnitude, the perigee Moon) over a snowy field with a spruce forest edge.
# Video time = voice time + 0.4 s. Times of the shots and the clock anchors are in scene.json.
#   SPLIT  Ukraine from orbit on 24 Dec at ~15:45 Kyiv: the east already in the night, the west in the sunset light
#   SWEEP  the same, 15:50 -> 16:55 in 9 s: the night comes from the east, the cities light up
#   SKY    a snowy field near Kyiv, looking north-east, 15:55 -> 16:36: the full Moon rises, Capella comes out right
#          above it; then the camera turns west: Vega
#   MAP    Ukraine from orbit again, the camera drifting east -> west with the clock; each city's label appears
#          (captions.py) when the Sun there is 5° under the horizon — the clock is pinned to the voice reading the times
#   ALL    out to the whole country: all 15 cities
#   python3 render.py [workers] [frame …]   -> work/firststar/frames/f_%05d.jpg (+ labels.json)
#   python3 render.py still t1 t2 …         -> $STILL_DIR stills
import math, os, sys, json, importlib.util
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
S = _load('sol', os.path.join(TOOLS, 'scenes', 'solstice', 'render.py'))       # the Earth shots
K = _load('comp', os.path.join(TOOLS, 'scenes', 'christmas', 'comp.py'))        # the twilight sky
from common import sm, ramp, lerp, lerpv, nrm, ease, ll, cam, cam_dir, W, H, FPS, to_u8
E = S.E; RE = E.RE
# city lights pre-filtered (in linear light, energy kept) so sub-pixel lights don't shimmer as the camera moves (author, 22.12)
_NAA = os.path.join(TOOLS, 'work', 'firststar', 'night_aa.npy')
if os.path.exists(_NAA):
    E.maps(); E._M['night'] = np.load(_NAA, mmap_mode='r')

WORK = os.path.join(TOOLS, 'work', 'firststar'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']; T = CFG['times']
CLOCK = CFG['clock']                       # [[video s, Kyiv minute], …] for the MAP shot

CITIES = json.load(open(os.path.join(HERE, 'cities.json')))      # name -> [lat, lon, first-star minute]

import ephem
D0 = ephem.Date('2026/12/24 00:00:00')
def sun_at_min(minute):
    """the Sun (Earth-fixed unit vector) at a Kyiv local minute of 24 Dec (UTC+2)"""
    return S.sun_ecef(ephem.Date(D0 + (minute - 120) / 1440.0))

def clock(t):
    ks = CLOCK
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b: return lerp(va, vb, (t - a) / (b - a))
    return ks[-1][1]

def target_cam(lat, lon, dist, el=58.0, az=182.0, fov=50.0):
    """look at (lat, lon) on the ground from the direction az (deg from north), el degrees above its horizon"""
    up, east, north = E.local_axes(lat, lon)
    P = up * RE
    e, a = math.radians(el), math.radians(az)
    v = up * math.sin(e) + (north * math.cos(a) + east * math.sin(a)) * math.cos(e)
    return cam(P + v * dist, P, up, fov)

def city_labels(c):
    lab = {}
    for nm, (la, lo, mn) in CITIES.items():
        X = ll(la, lo) * RE
        if S.visible(c, X):
            x, y, z = S.proj1(c, X)
            if -200 < x < W + 200 and -200 < y < H + 200: lab['c_' + nm] = [x, y]
    return lab

def earth_frame(c, minute, night_k=2.0, expo=0.40):
    img = S.render_earth(c, sun_at_min(minute), night_k=night_k, cloud_k=0.30, snow=0.0, expo=expo, air_k=0.6)
    return S.post(img, 1.05, thr=2.5, bk=0.3)

# ---------------------------------------------------------------- SPLIT + SWEEP: the night comes from the east
T_A1 = T['sky']
WIDE = (48.9, 31.0, 2750.0)                # the whole country
def cam_wide(t):
    k = ease(min(1.0, t / (T_A1 + 0.5)))
    lat, lon, d = WIDE
    return target_cam(lat + lerp(0.3, 0.0, k), lon + lerp(1.0, -0.5, k), d * lerp(1.02, 0.97, k), el=lerp(50.0, 47.0, k))

def min_sweep(t):
    # 15:42 -> 15:52 through the hook, then fast to 16:55
    a = T['sweep']
    if t < a: return lerp(15 * 60 + 42, 15 * 60 + 52, t / a)
    return lerp(15 * 60 + 52, 16 * 60 + 55, sm((t - a) / (T_A1 - a)) * 0.85 + (t - a) / (T_A1 - a) * 0.15)

def shot_wide(t):
    c = cam_wide(t); m = min_sweep(t)
    lab = city_labels(c); lab['clock'] = m
    return earth_frame(c, m), lab

# ---------------------------------------------------------------- SKY: a snowy field near Kyiv
T_C0, T_C1 = T['sky'] - 0.8, T['map'] + 1.2
def fbm1(x, seed, o=5):
    s = 0.0; a = 0.5; tot = 0.0
    for i in range(o):
        s = s + a * np.sin(x * (1.7 ** i) * 0.9 + seed * (i + 1) * 1.3 + np.sin(x * (2.3 ** i) * 0.37 + seed) * 1.1)
        tot += a; a *= 0.55
    return s / tot

_TREES = None
def trees():
    """spruces at the forest edge (az, height in degrees, width) and a few near ones"""
    global _TREES
    if _TREES is None:
        r = np.random.default_rng(7)
        az = np.sort(r.uniform(0, 360, 3400))
        h = r.uniform(1.4, 3.0, az.size) * (0.6 + 0.4 * (np.sin(np.radians(az) * 3.0 + 1.0) * 0.5 + 0.5))
        w = h * r.uniform(0.15, 0.21, az.size)
        near = np.array([[74.0, 9.5, 2.4], [80.0, 6.0, 1.6], [256.0, 11.0, 2.8], [264.5, 7.0, 1.8], [21.0, 5.0, 1.3]])
        _TREES = (az, h, w, near)
    return _TREES

def ground_profile(az):
    """the snowfield edge (base) and the forest top by azimuth (deg)"""
    az_t, h, w, near = trees()
    base = 0.55 + 0.25 * fbm1(np.radians(az) * 6.0, 2.0)
    top = base.copy()
    jag = 0.06 * np.sin(az * 211.0) * np.sin(az * 97.0 + 1.3)          # branch tips
    for a0, h0, w0 in zip(az_t, h, w):
        d = np.abs((az - a0 + 180) % 360 - 180)
        m = d < w0
        if not m.any(): continue
        y = 1 - d[m] / w0
        prof = h0 * y ** 1.15 + jag[m] * h0
        top[m] = np.maximum(top[m], base[m] + prof)
    return base, top

def near_trees(az, alt):
    """near spruces: mask (1 = tree): drooping tiers, ragged edges, a thin trunk at the foot"""
    _, _, _, near = trees()
    m = np.zeros_like(az, dtype=np.float32)
    for a0, h0, w0 in near:
        d = (az - a0 + 180) % 360 - 180
        foot = -1.6
        y = (alt - foot) / (h0 - foot)                   # 0 at the foot … 1 at the tip
        q = np.clip(1 - y, 0, 1)
        tier = (y * 11.0) % 1.0                          # within a tier: narrow at its top, widest at its drooping bottom
        half = w0 * q ** 0.9 * (0.72 + 0.28 * (1 - tier) ** 0.6) * (0.9 + 0.1 * np.sin(alt * 23.0 + a0))
        half = half * (1 + 0.12 * np.sin(d * 9.0 + alt * 4.0) * np.sin(alt * 31.0))
        crown = (np.abs(d) < half) & (y > 0.06) & (y < 1.0)
        trunk = (np.abs(d) < w0 * 0.06) & (y > 0.0) & (y <= 0.08)
        m = np.maximum(m, (crown | trunk).astype(np.float32))
    return m

def ground_xy(az, alt, h=1.6):
    """where a ray below the horizon meets the snowfield (metres east, north)"""
    dist = h / np.tan(np.radians(np.clip(-alt, 0.05, 89.0)))
    a = np.radians(az)
    return dist * np.sin(a), dist * np.cos(a), dist

_PANO = None
def pano():
    global _PANO
    if _PANO is None:
        z = np.load(os.path.join(WORK, 'pano.npz'))
        _PANO = {k: z[k].astype(np.float32) if z[k].dtype == np.float16 else z[k] for k in z.files}
        _PANO['KIND'] = _PANO['KIND'].astype(np.float32)
    return _PANO

def sky_view(t, minute, az, pitch, fov=62.0):
    fw, rt, up = K.look(az, pitch)
    P = dict(fw=fw, rt=rt, up=up, fov=fov)
    dt = K.utc_of(minute)
    saz, salt = K.body_altaz(K.AE.Body.Sun, dt)
    def skyrad(D):
        sky, alt_h, az_h = K.sky_radiance(D, salt, saz)
        # the afterglow over the west (christmas/comp only paints the east)
        dz = np.abs((az_h - saz + 180) % 360 - 180)
        dimw = math.exp(-max(0.0, -salt - 2.0) / 3.0)
        glow = np.exp(-np.maximum(alt_h, 0) / 7.0) * np.exp(-(dz / 55.0) ** 2) * dimw
        return (sky + glow[..., None] * np.array([0.22, 0.10, 0.035], np.float32)
                + (np.exp(-np.maximum(alt_h, 0) / 22.0) * np.exp(-(dz / 80.0) ** 2) * dimw)[..., None] * np.array([0.05, 0.045, 0.05], np.float32)).astype(np.float32)
    Dh = K.pixel_dirs(P, W // 2, H // 2)
    sky = cv2.resize(skyrad(Dh), (W, H), interpolation=cv2.INTER_LINEAR)
    D = K.pixel_dirs(P, W, H)
    alt = np.degrees(np.arcsin(np.clip(D[..., 2], -1, 1))); azp = np.degrees(np.arctan2(D[..., 0], D[..., 1])) % 360
    # the land from the panorama (land.py)
    Pn = pano(); AZ0_, AZS, ALT0_, ALT1_, RES_ = Pn['meta']
    mx = (((azp - AZ0_) % 360) / RES_ - 0.5).astype(np.float32); my = ((ALT1_ - alt) / RES_ - 0.5).astype(np.float32)
    def rm(k, inter=cv2.INTER_LINEAR, border=0.0):
        return cv2.remap(Pn[k], mx, my, inter, borderMode=cv2.BORDER_CONSTANT, borderValue=border)
    A = np.where(alt < ALT0_, 1.0, rm('A'))
    KIND = rm('KIND', cv2.INTER_NEAREST); DIST = rm('DIST', cv2.INTER_NEAREST, 1e5)
    NZ = rm('NZ', border=1.0); NW = rm('NW'); CAP = rm('CAP'); GL = rm('GL', cv2.INTER_NEAREST); LIT = rm('LIT'); AO = rm('AO', border=1.0)
    skym = np.clip(1 - A, 0, 1)
    img = sky.copy()
    mlim = float(np.clip(-0.6 + (-salt - 4.0) * 0.55, -1.0, 5.5))
    K.draw_stars(img, P, W, H, dt, mlim, t, skym, 1.0)
    moon = K.draw_moon(img, P, W, H, dt, skym, ext=True)
    # the light on the land: the sky overhead, the glow in the west, the horizon colour in each direction (haze)
    top = skyrad(K.altaz_vec(np.linspace(0, 360, 24, endpoint=False), np.full(24, 45.0))).mean(axis=0)
    wg = skyrad(K.altaz_vec(np.array([saz]), np.array([3.0])))[0]
    Dz = K.altaz_vec(azp[::4, ::4], np.full_like(azp[::4, ::4], 1.0))
    hz = cv2.resize(skyrad(Dz), (W, H), interpolation=cv2.INTER_LINEAR)
    snowr = (top[None, None, :] * (0.55 + 0.75 * NZ[..., None]) + wg[None, None, :] * NW[..., None] * 0.9 + hz * 0.30) * AO[..., None] * np.array([0.92, 0.98, 1.08], np.float32)
    tree = top[None, None, :] * 0.07 * np.array([0.55, 0.75, 0.70], np.float32) + snowr * CAP[..., None] * 0.75
    stack = top[None, None, :] * 0.42 * np.array([0.95, 0.78, 0.55], np.float32) * (1 - CAP[..., None]) + snowr * CAP[..., None] * 0.85
    land = np.where((KIND == 1)[..., None], snowr, np.where((KIND == 3)[..., None], stack, tree))
    fz = (1 - np.exp(-DIST / 2300.0))[..., None]
    land = land * (1 - fz) + hz * 0.95 * fz
    # sparkles in the snow and the windows of the far village
    tw = 0.5 + 0.5 * np.sin(t * 7.0 + mx * 0.37 + my * 0.91)
    land = land + (GL * tw * 0.20)[..., None] * np.array([0.9, 0.95, 1.0], np.float32)
    land = land + (LIT * (0.9 + 0.1 * math.sin(t * 3.1)))[..., None] * np.array([1.0, 0.55, 0.20], np.float32) * 0.9
    img = img * skym[..., None] + land * (1 - skym[..., None])
    # bloom and tone
    lum = np.clip(img - 0.05, 0, None)
    img = img + K.soft_blur(lum, 6, 2) * 0.35 + K.soft_blur(lum, 28, 4) * 0.25
    out = K.tone(img, 6.5)
    yy, xx = np.ogrid[0:H, 0:W]
    v = 1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.55) / (H * 0.6)) ** 2)
    out = np.clip(out * np.clip(v, 0.6, 1)[..., None], 0, 1)
    # where Capella, Vega and the Moon are
    ra, de, mag, bv = K.catalog(); saz_, salt_, _, _ = K.star_altaz(dt)
    lab = {'clock': minute, 'sun_alt': salt}
    for nm, (r0, d0) in (('capella', (79.17, 45.998)), ('vega', (279.23, 38.78))):
        j = int(np.argmin((ra - r0) ** 2 + (de - d0) ** 2))
        p = K.screen_of(P, W, H, saz_[j], salt_[j])
        if p is not None: lab[nm] = list(p)
    if moon is not None: lab['moon'] = [moon[0], moon[1], moon[2]]
    return out, lab

def star_glow(img, p, k, col=(1.0, 0.92, 0.75)):
    """a soft glow and four fine rays round a star that has just come out"""
    if p is None or k <= 0: return img
    yy, xx = np.ogrid[0:H, 0:W]; dx = xx - p[0]; dy = yy - p[1]; r2 = dx * dx + dy * dy
    g = np.exp(-r2 / (2 * 7.0 ** 2)) * 0.38 + np.exp(-r2 / (2 * 46.0 ** 2)) * 0.045
    ray = (np.exp(-np.abs(dx) / 1.2) * np.exp(-np.abs(dy) / 70.0) + np.exp(-np.abs(dy) / 1.2) * np.exp(-np.abs(dx) / 70.0)) * 0.05
    return np.clip(img + ((g + ray) * k)[..., None] * np.array(col, np.float32), 0, 1)

def sky_minute(t):
    # 15:55 at the start; Capella faintly out (16:28) while the voice says «шукайте її…», 16:30:30 at «це Капелла», 16:36 at the end
    a, c = T['capella'] - 3.0, T['capella']
    if t < a: return lerp(15 * 60 + 55, 16 * 60 + 28, sm((t - T_C0) / (a - T_C0)) * 0.5 + (t - T_C0) / (a - T_C0) * 0.5)
    if t < c: return lerp(16 * 60 + 28, 16 * 60 + 30.5, (t - a) / (c - a))
    return lerp(16 * 60 + 30.5, 16 * 60 + 36, (t - c) / (T_C1 - c))

def shot_sky(t):
    m = sky_minute(t)
    # north-east (the Moon and Capella), then a turn through the north to the west (Vega)
    tw0, tw1 = T['vega'] - 1.3, T['vega'] + 0.5
    k = ease(min(1.0, max(0.0, (t - tw0) / (tw1 - tw0))))
    az = lerp(50.0, 50.0 - 131.0, k) % 360
    pitch = lerp(lerp(13.0, 15.0, min(1.0, (t - T_C0) / 10.0)), 30.5, k)
    out, lab = sky_view(t, m, az, pitch)
    if 'capella' in lab: out = star_glow(out, lab['capella'], (0.35 * ramp(t, T['capella'] - 3.0, T['capella'] - 0.4) + 0.95 * ramp(t, T['capella'] - 0.4, T['capella'] + 0.5)) * (1 - 0.6 * k))
    if 'vega' in lab: out = star_glow(out, lab['vega'], 1.2 * ramp(t, T['vega'] - 0.2, T['vega'] + 0.6) * (1 - ramp(t, T['map'] + 0.3, T['map'] + 0.7)), (0.85, 0.92, 1.0))
    lab['turn'] = k
    return out, lab

# ---------------------------------------------------------------- MAP: east -> west with the clock
T_D0, T_D1 = T['map'] + 0.6, T['all']
def cam_map(t):
    m = clock(t)
    # the camera's target: the longitude where the first star is coming out now (≈ where the Sun is at -5° at 48.5° N)
    lon = 39.5 - (m - (16 * 60 + 1)) / 68.0 * 17.0
    lon = min(39.0, max(23.0, lon))
    k0 = ease(min(1.0, (t - T_D0) / 2.4))
    return target_cam(48.9, lon - 1.5, lerp(2600.0, 1700.0, k0), el=lerp(48.0, 44.0, k0), az=184.0)

def shot_map(t):
    c = cam_map(t); m = clock(t)
    lab = city_labels(c); lab['clock'] = m
    return earth_frame(c, m), lab

# ---------------------------------------------------------------- ALL: the whole country
T_E0 = T['all'] - 0.8
def shot_all(t):
    k = ease(min(1.0, (t - T_E0) / 3.0))
    c0 = cam_map(T_E0)
    lat, lon, d = WIDE
    c1 = target_cam(lat, lon, d * 1.02, el=48.0)
    o = lerpv(c0[0], c1[0], k); f = nrm(lerpv(c0[1], c1[1], k))
    up = nrm(lerpv(c0[3], c1[3], k))
    c = cam_dir(o, f, up, 50.0)
    m = clock(t) + (t - T_E0) * 0.5
    lab = city_labels(c); lab['clock'] = m
    return earth_frame(c, m), lab

# ---------------------------------------------------------------- the timeline
SHOTS = [(0.0, T_A1, shot_wide), (T_C0, T_C1, shot_sky), (T_D0, T_D1, shot_map), (T_E0, DUR + 1, shot_all)]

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
                print('frame', cnt, '/', len(todo), flush=True)
                json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w'))
    print('frames done', n)

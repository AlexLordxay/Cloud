# «Найдовша ніч року» (зимове сонцестояння 21.12.2026, 20:50 UTC = 22:50 Київ) — every frame, 1080x1920, 30 fps.
# All realistic: the Earth renderer of «Чому взимку холодно» (NASA Blue Marble / Black Marble, single-scattering air,
# seasonal snow, clouds, city lights), the real Sun direction from ephem; no drawn lines — only captions (captions.py).
#   NIGHT   Europe at 22:50 Kyiv: Ukraine in the night, city lights, the horizon and the stars
#   POLAR   out to the whole globe; a day in 8 s: the Earth turns, the Arctic stays in the dark, Antarctica in the light
#   UKRAINE down to Ukraine at noon (snow, the low Sun): Chernihiv → Kyiv → the south of Crimea (positions -> labels)
#   DUSK    Ukraine, 13:00–15:20 UTC in 11 s: the night comes from the east, the lights come on
#   DAWN    low orbit over the night side: the Sun rises over the limb
#   python3 render.py [workers] [frame …]   -> work/solstice/frames/f_%05d.jpg (+ labels.json)
#   python3 render.py still t1 t2 …         -> $STILL_DIR stills
import math, os, sys, json
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'winter_sun'))
from common import sm, ramp, lerp, lerpv, nrm, ease, ll, cam, cam_dir, project, sky, rot_axis, bloom, tonemap, vignette, to_u8, W, H, FPS
import earthw as E
import ephem

WORK = os.path.join(TOOLS, 'work', 'solstice'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']
T = CFG['times']
RE = E.RE
GAL = rot_axis([0.3, 1.0, 0.2], 2.2)

def sun_ecef(utc):
    """unit vector to the Sun in the Earth-fixed frame at 'YYYY/MM/DD HH:MM:SS' UTC (or ephem.Date)"""
    ob = ephem.Observer(); ob.lon = '0'; ob.lat = '0'; ob.date = utc
    s = ephem.Sun(ob)
    gst = float(ob.sidereal_time())
    return ll(math.degrees(float(s.dec)), math.degrees(float(s.ra) - gst))

D0 = ephem.Date('2026/12/21 00:00:00')
def at_utc(h): return ephem.Date(D0 + h / 24.0)

def proj1(c, X):
    x, y, z = project(c, np.asarray(X, float)[None])
    return float(x[0]), float(y[0]), float(z[0])

def visible(c, X):
    """X (on the ground) is on the side facing the camera"""
    o = c[0]; n = nrm(X)
    return float(n @ (o - X)) > 0

def post(img, expo=1.0, thr=1.1, bk=0.5, vig=0.22, sat=1.22, curve=1.12):
    img = np.nan_to_num(img, nan=0.0, posinf=40.0, neginf=0.0)
    img = bloom(img, thr, bk, 1.0)
    y = tonemap(vignette(img, vig), expo)
    l = y.mean(axis=2, keepdims=True)
    return np.clip(l + (y - l) * sat, 0, 1) ** curve

def sun_disc(img, c, s, gain=60.0, rad=math.radians(0.267)):
    """the Sun's disc in space (behind the Earth: the renderer then dims/hides it with the air and the ground)"""
    o, f, r, u, k = c
    z = float(s @ f)
    if z <= 0: return
    x = W / 2 + k * float(s @ r) / z; y = H / 2 - k * float(s @ u) / z
    rp = k * math.tan(rad)
    x0, x1, y0, y1 = 0, W, 0, H
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    d = np.hypot(xx - x, yy - y)
    v = np.clip(rp + 0.7 - d, 0, 1) * gain + gain * 0.02 * np.exp(-(d / (rp * 6)) ** 2) + gain * 0.004 * np.exp(-(d / (rp * 22)) ** 2)
    img[y0:y1, x0:x1] += v[..., None] * np.array([1.0, 0.93, 0.82], np.float32)

def render_earth(c, s, night_k=1.4, cloud_k=0.6, snow=1.0, expo=0.34, sky_gain=1.0, disc=0.0, air_k=0.8):
    img = np.zeros((H, W, 3), np.float32)
    sky(img, c, GAL, sky_gain, stars=1.0, band=0.12)
    if disc > 0: sun_disc(img, c, s, gain=disc)
    E.earth(img, c, s, sun_k=18.0, disc_k=0.0, cloud_k=cloud_k, night_k=night_k, snow=snow, expo=expo, air_k=air_k)
    return img

def look_from(lat, lon, alt_km, az, pitch, fov, roll=0.0):
    """a camera alt_km above (lat, lon), looking at azimuth az (deg from north, clockwise), pitch deg (negative = down)"""
    up, east, north = E.local_axes(lat, lon)
    o = up * (RE + alt_km)
    a, p = math.radians(az), math.radians(pitch)
    f = nrm((north * math.cos(a) + east * math.sin(a)) * math.cos(p) + up * math.sin(p))
    return cam_dir(o, f, up, fov, roll)

# ---------------------------------------------------------------- NIGHT
T_A1 = T['polar']
def cam_night(t):
    k = ease(t / (T_A1 + 1.0))
    # over the Black Sea / Turkey, looking north across Ukraine to the horizon
    return look_from(lerp(41.0, 41.8, k), lerp(29.5, 30.3, k), lerp(1250.0, 1400.0, k), lerp(354.0, 358.0, k), lerp(-44.0, -46.0, k), 50)

def shot_night(t):
    c = cam_night(t)
    s = sun_ecef(at_utc(20.0 + 50 / 60 + t * 0.002))
    img = render_earth(c, s, night_k=2.4, cloud_k=0.55, expo=0.34)
    return post(img, 1.15), {}

# ---------------------------------------------------------------- POLAR: the globe, a day in 8 s
T_B0, T_B1 = T['polar'] - 0.8, T['ukraine']
SOL = 20.0 + 50 / 60
def polar_frame(t):
    """camera and Sun rotated together round the polar axis (= the Earth turning under a fixed view)"""
    k = (t - T_B0) / (T_B1 - T_B0)
    spin = -2 * math.pi * ease(min(1.0, max(0.0, (t - T_B0 - 1.6) / (T_B1 - T_B0 - 2.4)))) * 1.0
    s0 = sun_ecef(at_utc(SOL))
    R = rot_axis([0, 0, 1.0], spin)
    return R, k

def cam_polar(t):
    R, k = polar_frame(t)
    s0 = sun_ecef(at_utc(SOL))
    # the view: 75° round from the Sun towards the evening side, 22° above the equator — the terminator and the dark
    # Arctic both in sight; the Sun to the right
    lon_s = math.degrees(math.atan2(s0[1], s0[0]))
    v = ll(33.0, lon_s - 78.0)
    d = RE * lerp(4.9, 5.2, ease(k))
    return cam(R @ (v * d), np.zeros(3), [0, 0, 1.0], 44), R

def shot_polar(t):
    c1, R = cam_polar(t)
    s = R @ sun_ecef(at_utc(SOL))
    k = ramp(t, T_B0, T_B0 + 1.6)
    if k < 1:
        # out from the night view to the globe
        c0 = cam_night(T_B0)
        e = ease(k)
        o = nrm(lerpv(nrm(c0[0]), nrm(c1[0]), e)) * math.exp(lerp(math.log(np.linalg.norm(c0[0])), math.log(np.linalg.norm(c1[0])), e))
        f = nrm(lerpv(c0[1], c1[1], e))
        c = cam_dir(o, f, [0, 0, 1.0], lerp(52, 44, e))
        s = lerpv(sun_ecef(at_utc(SOL)), s, e)
    else:
        c = c1
    img = render_earth(c, nrm(s), night_k=1.3, cloud_k=0.65, expo=0.34)
    return post(img, 1.05, thr=3.0, bk=0.25), {}

UK_CL, UK_SN, UK_EX, UK_AIR = [float(x) for x in os.environ.get('UK', '0.3 0.0 0.45 0.35').split()]
# ---------------------------------------------------------------- UKRAINE at noon: Chernihiv -> Kyiv -> Crimea
T_C0, T_C1 = T['ukraine'] - 0.8, T['dusk']
CITIES = {'chernihiv': (51.494, 31.294), 'kyiv': (50.450, 30.523), 'crimea': (44.50, 34.17)}
def cam_ukraine(t):
    # look at a point on the ground (target lat, lon) from the south, steeply, from dist km away
    tk = [(T['ukraine'] - 0.8, (50.2, 31.0, 3400.0)), (T['ukraine'] + 1.6, (50.6, 31.2, 1900.0)),
          (T['kyiv'] - 0.2, (50.9, 31.1, 1700.0)), (T['kyiv'] + 1.4, (50.0, 30.9, 1750.0)),
          (T['crimea'] + 0.4, (46.6, 32.6, 1900.0)), (T['dusk'] + 0.8, (46.0, 33.0, 2000.0))]
    def kv(t):
        if t <= tk[0][0]: return tk[0][1]
        for (a, va), (b, vb) in zip(tk, tk[1:]):
            if t <= b:
                e = sm((t - a) / (b - a)); return tuple(lerp(x, y, e) for x, y in zip(va, vb))
        return tk[-1][1]
    lat, lon, dist = kv(t)
    up, east, north = E.local_axes(lat, lon)
    P = up * RE
    el = math.radians(60.0); az = math.radians(184.0)
    v = up * math.sin(el) + (north * math.cos(az) + east * math.sin(az)) * math.cos(el)
    return cam(P + v * dist, P, up, 46)

def shot_ukraine(t):
    c = cam_ukraine(t)
    s = sun_ecef(at_utc(9.9 + (t - T_C0) * 0.01))
    img = render_earth(c, s, night_k=0.0, cloud_k=UK_CL, snow=UK_SN, expo=UK_EX, air_k=UK_AIR)
    lab = {}
    for nm, (la, lo) in CITIES.items():
        X = ll(la, lo) * RE
        if visible(c, X):
            x, y, z = proj1(c, X); lab[nm] = [x, y]
    if t < T_C0 + 1.6:
        k = ease((t - T_C0) / 1.6)
        c0, R = cam_polar(T_C0)
        s0 = R @ sun_ecef(at_utc(SOL))
        # blend from the turning globe: render both and dissolve (handled by the timeline)
    return post(img, 1.0), lab

# ---------------------------------------------------------------- DUSK over Ukraine (time-lapse)
T_D0, T_D1 = T['dusk'] - 0.8, T['dawn']
def cam_dusk(t):
    k = ease((t - T_D0) / (T_D1 - T_D0))
    # from the south-west, high: the night coming from the east, the lights coming on
    return look_from(lerp(43.0, 43.4, k), lerp(25.0, 25.6, k), lerp(1500.0, 1400.0, k), lerp(40.0, 43.0, k), lerp(-46.0, -44.0, k), 50)

def shot_dusk(t):
    c = cam_dusk(t)
    k = (t - T_D0) / (T_D1 - T_D0)
    h = lerp(12.2, 15.0, k)
    s = sun_ecef(at_utc(h))
    img = render_earth(c, s, night_k=2.0, cloud_k=0.3, snow=0.55, expo=0.40, air_k=0.6)
    lab = {'utc': h}
    X = ll(*CITIES['kyiv']) * RE
    if visible(c, X):
        x, y, z = proj1(c, X); lab['kyiv'] = [x, y]
    return post(img, 1.05), lab

# ---------------------------------------------------------------- DAWN: the Sun over the limb from low orbit
T_E0, T_E1 = T['dawn'] - 0.8, DUR
def dawn_cam_sun(t):
    k = (t - T_E0) / (T_E1 - T_E0)
    lat, lon, alt = 49.0, 33.0, 420.0
    up, east, north = E.local_axes(lat, lon)
    az = math.radians(128.0)
    hd = nrm(north * math.cos(az) + east * math.sin(az))
    dip = math.degrees(math.acos(RE / (RE + alt)))          # the horizon from that height (~20.6°)
    # the Sun: from 2.2° under the limb to 2.6° above it (the camera drifts eastwards)
    e = math.radians(-dip + lerp(-2.2, 2.6, sm(min(1.0, max(0.0, (k - 0.08) / 0.8)))))
    s = nrm(hd * math.cos(e) + up * math.sin(e))
    pitch = -dip + lerp(5.0, 7.5, ease(k))
    c = look_from(lat, lon, alt, 128.0 + lerp(-3.0, 0.0, k), pitch, 50)
    return c, s

def shot_dawn(t):
    c, s = dawn_cam_sun(t)
    img = render_earth(c, s, night_k=1.6, cloud_k=0.7, snow=1.0, expo=0.36, disc=70.0, air_k=1.0)
    return post(img, 1.0, thr=1.0, bk=0.7), {}

# ---------------------------------------------------------------- the timeline
SHOTS = [(0.0, T_A1, shot_night), (T_B0, T_B1, shot_polar), (T_C0, T_C1, shot_ukraine), (T_D0, T_D1, shot_dusk),
         (T_E0, DUR + 1, shot_dawn)]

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
    return {k_: ([float(x) for x in v] if isinstance(v, (list, tuple, np.ndarray)) else float(v)) for k_, v in d.items()}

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

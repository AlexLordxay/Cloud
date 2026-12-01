# «Апофіс» — every frame (1080x1920, 30 fps). Shots (video seconds; the voice starts at 0.3 s):
#   HOOK   0–5.5    the rock close up, the night Earth behind it (Europe's lights, the terminator over the Atlantic)
#   RING   5.5–14.3 out to the whole Earth: the geostationary ring of satellites, Apophis's path inside it; then the Moon
#   NAME  14.3–22   the rock turning in the sunlight (the name, the god of chaos)
#   FOUND 22–31.6   the discovery: a star field, a faint moving dot, the impact probability climbing to 2.7 %
#   WHATIF 31.6–45.6 «якби»: the rock falling into the air over a desert (a fireball), the flash, the 15-km ring
#   SAFE  45.6–54.3 the real path: it misses, bent by the Earth's gravity (2029 · 2068 · 100+ years)
#   SKY   54.3–65.7 the night sky over Ukraine, 13 April 2029, ~23:45: a «star» gliding across the south
#   PROBE 65.7–74.2 the rock with two probes (NASA OSIRIS-APEX, ESA Ramses)
#   END   74.2–82   the rock and the Earth again; the question; the end card
# Geometry: the Earth-fixed frame (km, z = north) for the Earth; the rock in metres around its own centre, same axes.
# The Sun for 13 Apr 2029 ~21:00 UTC: subsolar point ~9° N, 135° W (the Pacific) — so Europe and Africa are at night,
# the terminator crosses the Atlantic, exactly where Apophis passes (closest ~21:46 UTC).
#   python3 render.py [workers] [frame …]        -> work/apophis/frames/f_%05d.jpg (+ labels.json)
#   python3 render.py still t1 t2 …              -> $STILL_DIR stills
import math, os, sys, json
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'winter_sun'))
sys.path.insert(0, HERE)
from common import sm, ramp, lerp, lerpv, nrm, ease, ll, cam, cam_dir, project, sky, rot_axis, to_u8, W, H, FPS
import earthw as E
import rock as RK
from fx import keys, logkeys, glow_lines, glow_dot, proj_many, post

WORK = os.path.join(TOOLS, 'work', 'apophis'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']
RE = 6371.0
SUN = nrm(ll(9.0, -135.0))
GAL = rot_axis([0.3, 1.0, 0.2], 2.2)

# the Kyiv maps of earthw are not needed (we never get that close): small stand-ins
def _stub_maps():
    M = E._M
    if 'day' not in M:
        S = os.path.join(TOOLS, 'work', 'sun_imagine')
        for n in ('day', 'ua', 'night', 'clouds'):
            M[n] = np.load(os.path.join(S, n + '.npy'), mmap_mode='r')
        z = np.zeros((4, 4, 3), np.float32)
        for n in ('kyiv', 'kyiv_w', 'kyiv75', 'kyiv75_w'):
            M[n] = z
        M['T'] = E.make_lut(5.8e-3, 13.5e-3, 33.1e-3, E.BM)

def proj1(c, X):
    x, y, z = project(c, np.asarray(X, float)[None])
    return float(x[0]), float(y[0]), float(z[0])

def earth(img, c_km, cloud_k=0.55, night_k=2.2, expo=0.33, air_k=0.8):
    _stub_maps()
    E.earth(img, c_km, SUN, sun_k=18.0, disc_k=0.0, cloud_k=cloud_k, night_k=night_k, snow=0.0, expo=expo, air_k=air_k)

def stars(img, c, gain=1.0, band=0.12):
    sky(img, c, GAL, gain, stars=1.0, band=0.0)

# ---------------------------------------------------------------- the rock's place and spin
# Apophis at the moment of the hook: above the mid-Atlantic, ~38 000 km from the Earth's centre
A_POS = ll(9.0, -36.0) * (RE + 31600.0)
def spin(t, w=0.035):
    # a slow tumble (the real one: ~30.6 h, plus a precession); sped up for the eye
    return RK.rot(0.6 + w * t, 0.35 + 0.4 * w * t, 0.2 + 0.15 * w * t)

def rock_shot(c_m, t, earth_cam_km=None, R=None, sun_k=1.3, ss=1, img=None, star_gain=1.0, cloud_k=0.55):
    """c_m: camera in metres around the rock's centre (world axes). Draws the stars, the Earth (from the camera's
    place in km) and the rock in front."""
    o, f, r, u, k = c_m
    if img is None:
        img = np.zeros((H, W, 3), np.float32)
        stars(img, c_m, star_gain)
        ce = (A_POS + o / 1000.0, f, r, u, k) if earth_cam_km is None else earth_cam_km
        earth(img, ce, cloud_k=cloud_k)
    dep = np.full((H, W), 1e30)
    edir = nrm(-A_POS)
    RK.rock(img, dep, c_m, spin(t) if R is None else R, np.zeros(3), SUN, edir, sun_k=sun_k, ss=ss)
    return img

# ---------------------------------------------------------------- HOOK
T_HOOK1 = 5.5
def shot_hook(t):
    # the camera ~1.1 km from the rock, looking past it at the Earth; slow push in and drift
    edir = nrm(-A_POS)
    side = nrm(np.cross(edir, [0, 0, 1.0])); up = np.cross(side, edir)
    k = t / T_HOOK1
    back = lerp(1250.0, 980.0, ease(k))
    o = -edir * back + side * lerp(-230.0, -120.0, k) + up * lerp(260.0, 200.0, k)
    tgt = edir * 2600.0 + up * lerp(-150.0, -80.0, k) + side * 40.0
    c = cam(o, tgt, up, 40.0)
    img = rock_shot(c, t, ss=1)
    lab = {}
    x, y, z = proj1(c, np.zeros(3)); lab['rock'] = [x, y, z]
    lab['m2px'] = c[4] / z
    return post(img, 1.0, thr=1.2, bk=0.45, grade=True), lab


# ---------------------------------------------------------------- RING: the geostationary belt and Apophis's path
GEO = 42164.0
_rng = np.random.default_rng(3)
SATS = []
for i in range(520):
    lon = _rng.random() * 2 * math.pi
    # clusters over the busy longitudes (Europe/Africa, the Americas, Asia)
    if _rng.random() < 0.6:
        lon = math.radians(_rng.choice([10, 30, -75, -100, 80, 110, 140, 60]) + _rng.normal() * 9)
    inc = math.radians(abs(_rng.normal()) * 0.9)
    SATS.append([GEO * math.cos(lon), GEO * math.sin(lon), GEO * math.sin(inc) * math.sin(lon * 3.1)])
SATS = np.array(SATS)
# Apophis's path past the Earth (a hyperbola: v_inf ~5.8 km/s, perigee 38 000 km from the centre), as a polyline in km.
# The plane: tilted ~40° to the equator; perigee above the mid-Atlantic (as in the hook).
def apo_path(n=400, span=2.2e5):
    mu = 398600.4; rp = RE + 31600.0; vinf = 5.84
    a = -mu / vinf ** 2; e = 1 - rp / a
    nu_max = math.acos(-1 / e) * 0.985
    nus = np.linspace(-nu_max, nu_max, n)
    p = a * (1 - e * e)
    r = p / (1 + e * np.cos(nus))
    ok = r < span
    x = r * np.cos(nus); y = r * np.sin(nus)
    # the plane: x towards perigee, y along the motion
    P0 = nrm(A_POS); Q0 = nrm(np.cross(nrm(rot_axis(P0, 0.0) @ np.array([0.0, 0.0, 1.0])), P0))
    Q0 = nrm(rot_axis(P0, math.radians(40.0)) @ Q0)
    pts = x[:, None] * P0[None] + y[:, None] * Q0[None]
    return pts[ok], nus[ok]
APATH, ANU = apo_path()
# the straight line it would follow without the Earth's pull (the asymptote direction before the encounter)
def apo_at(f):
    """f 0…1 along the drawn path"""
    i = f * (len(APATH) - 1); i0 = int(min(len(APATH) - 2, max(0, math.floor(i)))); k = i - i0
    return APATH[i0] * (1 - k) + APATH[i0 + 1] * k

def ring_cam(t, t0, t1, d0, d1, el0=20.0, el1=24.0, az0=-60.0, az1=-38.0, fov=50.0):
    k = ease((t - t0) / (t1 - t0))
    d = math.exp(lerp(math.log(d0), math.log(d1), k)); el = math.radians(lerp(el0, el1, k)); az = math.radians(lerp(az0, az1, k))
    o = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]) * d
    return cam(o, np.zeros(3), [0, 0, 1.0], fov)

def behind_earth(c, P):
    """True for points hidden by the Earth's disc"""
    o = c[0]; v = P - o; L = np.linalg.norm(v, axis=1); dvec = v / L[:, None]
    b = -(o[None] @ dvec.T)[0] if False else -(dvec @ o)
    near = (b > 0) & (b < L)
    dist2 = np.sum((o[None] + dvec * b[:, None]) ** 2, axis=1)
    return near & (dist2 < RE * RE)

def ring_picture(c, t, sat_a=1.0, path_a=1.0, apo_f=None, moon_a=0.0, lab=None, cloud_k=0.55):
    img = np.zeros((H, W, 3), np.float32)
    stars(img, c, 1.0)
    earth(img, c, cloud_k=cloud_k)
    o, f, r, u, k = c
    if sat_a > 0:
        hid = behind_earth(c, SATS)
        xy = proj_many(c, SATS)
        for (x, y), h in zip(xy, hid):
            if h or not np.isfinite(x): continue
            glow_dot(img, x, y, 1.1, (0.75, 0.85, 1.0), gain=0.9 * sat_a, halo=2.5)
        ring = np.array([[GEO * math.cos(a), GEO * math.sin(a), 0.0] for a in np.linspace(0, 2 * math.pi, 361)])
        pts = proj_many(c, ring); pts[behind_earth(c, ring)] = np.nan
        glow_lines(img, pts, (0.45, 0.65, 1.0), w=1.2, gain=0.30 * sat_a, halo=0.8)
        if lab is not None:
            # a point on the ring facing the viewer's right, for the label
            best = None
            for a in np.linspace(0, 2 * math.pi, 73):
                X = np.array([GEO * math.cos(a), GEO * math.sin(a), 0.0])
                x, y, z = proj1(c, X)
                if 120 < x < 960 and 300 < y < 1600 and (best is None or y > best[1]): best = (x, y)
            if best: lab['geo'] = list(best)
    if path_a > 0:
        pts = proj_many(c, APATH); pts[behind_earth(c, APATH)] = np.nan
        n = len(pts) if apo_f is None else max(2, int(apo_f * (len(pts) - 1)) + 1)
        glow_lines(img, pts[:n], (1.0, 0.62, 0.30), w=2.0, gain=0.85 * path_a, halo=0.9)
        if apo_f is not None:
            glow_lines(img, pts[n - 1:], (1.0, 0.62, 0.30), w=1.4, gain=0.35 * path_a, halo=0.5, dash=16.0)
            X = apo_at(apo_f)
            if not behind_earth(c, X[None])[0]:
                x, y, z = proj1(c, X)
                glow_dot(img, x, y, 3.2, (1.0, 0.75, 0.45), gain=2.2 * path_a, halo=3.5)
                if lab is not None: lab['apo'] = [x, y]
    if moon_a > 0:
        ang = math.radians(28.0)
        Mo = np.array([384400.0 * math.cos(ang), 384400.0 * math.sin(ang), 30000.0])
        orb = np.array([[384400.0 * math.cos(a), 384400.0 * math.sin(a), 30000.0 * math.cos(a - ang)] for a in np.linspace(0, 2 * math.pi, 361)])
        glow_lines(img, proj_many(c, orb), (0.7, 0.75, 0.85), w=1.2, gain=0.30 * moon_a, halo=0.6, dash=14.0)
        x, y, z = proj1(c, Mo)
        glow_dot(img, x, y, 4.0, (0.95, 0.93, 0.88), gain=1.4 * moon_a, halo=2.5)
        if lab is not None: lab['moon'] = [x, y]
    if lab is not None:
        x, y, z = proj1(c, np.zeros(3)); lab['earth'] = [x, y, c[4] * RE / z]
    return img

T_RING0, T_RING1 = T_HOOK1 - 0.4, 14.3
def shot_ring(t):
    lab = {}
    if t < 10.8:
        c = ring_cam(t, T_RING0, 10.8, 150000.0, 118000.0)
        img = ring_picture(c, t, sat_a=ramp(t, 5.4, 6.4), path_a=ramp(t, 7.4, 8.2),
                           apo_f=lerp(0.30, 0.52, (t - 7.4) / 3.4) if t > 7.4 else 0.3, lab=lab)
    else:
        c = ring_cam(t, 10.8, 13.6, 118000.0, 1150000.0, el1=34.0, az1=-30.0)
        img = ring_picture(c, t, sat_a=1.0, path_a=1.0, apo_f=0.52 + 0.04 * (t - 10.8), moon_a=ramp(t, 11.4, 12.4), lab=lab)
    lab['shot'] = 'ring'
    return post(img, 1.0, thr=1.3, bk=0.4, grade=True), lab

# ---------------------------------------------------------------- NAME: the rock turning
T_NAME0, T_NAME1 = 14.3 - 0.5, 22.2
def shot_name(t):
    k = (t - T_NAME0) / (T_NAME1 - T_NAME0)
    edir = nrm(-A_POS); side = nrm(np.cross(edir, [0, 0, 1.0])); up = np.cross(side, edir)
    # look at the rock from the Sun's side, a little across (grazing light), the camera circling slowly
    sd = SUN; q = nrm(np.cross(sd, up))
    ang = lerp(-0.95, -0.55, k)
    o = (sd * math.cos(ang) + q * math.sin(ang)) * lerp(820.0, 700.0, ease(k)) + up * 140.0
    c = cam(o, up * -10.0, up, 42.0)
    img = np.zeros((H, W, 3), np.float32)
    stars(img, c, 0.9)
    img = rock_shot(c, t + 40.0, img=img, ss=1)
    return post(img, 1.0, thr=1.3, bk=0.35, grade=True), {'shot': 'name'}

# ---------------------------------------------------------------- FOUND: the discovery plates (2004)
_rs = np.random.default_rng(11)
PLATE = np.c_[_rs.random(900) * W, _rs.random(900) * H, _rs.random(900) ** 3.2]
T_FD0, T_FD1 = 22.2 - 0.5, 31.6
def shot_found(t):
    img = np.zeros((H, W, 3), np.float32) + np.array([0.010, 0.011, 0.013], np.float32)
    # a grey photographic star field, slowly zooming
    z = 1.0 + 0.04 * (t - T_FD0)
    for x, y, m in PLATE:
        xx = W / 2 + (x - W / 2) * z; yy = H / 2 + (y - H / 2) * z
        if -10 < xx < W + 10 and -10 < yy < H + 10:
            glow_dot(img, xx, yy, 0.8 + 2.4 * m, (0.85, 0.87, 0.9), gain=0.35 + 1.6 * m, halo=1.4)
    # the moving dot: it jumps between «exposures» (3 per second), leaving fading ghosts
    p0 = np.array([300.0, 1180.0]); p1 = np.array([780.0, 760.0])
    lab = {'shot': 'found'}
    steps = max(0, int((t - (T_FD0 + 0.8)) * 3))
    for s_ in range(max(0, steps - 5), max(0, steps) + 1):
        kk = min(1.0, s_ / 26.0)
        P = p0 + (p1 - p0) * kk
        P = W / 2 + (P - [W / 2, H / 2]) * z + [0, H / 2 - H / 2 * 1]
        age = steps - s_
        glow_dot(img, P[0], P[1], 2.6, (1.0, 0.78, 0.5), gain=(1.8 if age == 0 else 0.45 / (age + 1)), halo=2.6)
        if age == 0: lab['dot'] = [float(P[0]), float(P[1])]
    return post(img, 1.0, thr=1.5, bk=0.3, vig=0.35), lab

# ---------------------------------------------------------------- WHATIF: the fireball and the ring
SUN_W = nrm(ll(18.0, 0.0))          # a «what if» afternoon over the Sahara (not 2029)
IMP = ll(23.5, 12.0) * RE           # an empty spot in the Sahara (southern Libya / Niger border)
def earth_w(img, c, expo=0.11, cloud_k=0.35):
    _stub_maps()
    E.earth(img, c, SUN_W, sun_k=18.0, disc_k=0.0, cloud_k=cloud_k, night_k=1.2, snow=0.0, expo=expo, air_k=0.9)

T_WI0, T_WI1 = 31.6 - 0.4, 40.0
def shot_whatif(t):
    # from ~1500 km up and to the side: the fireball comes down at 45° into the haze
    upv = nrm(IMP); east = nrm(np.cross([0, 0, 1.0], upv)); north = np.cross(upv, east)
    k = (t - T_WI0) / (T_WI1 - T_WI0)
    o = IMP + upv * 1350.0 - north * 2100.0 + east * lerp(-500.0, -380.0, k)
    c = cam(o, IMP + upv * lerp(260.0, 120.0, ease(k)), upv, 40.0)
    img = np.zeros((H, W, 3), np.float32)
    stars(img, c, 0.6)
    earth_w(img, c)
    lab = {'shot': 'whatif'}
    T_HIT = 37.25
    dirv = nrm(-upv * 0.75 - east * 0.45 + north * 0.48)
    if t < T_HIT:
        # the head: from 900 km out to the ground, 12.6 km/s × time-squeeze
        f = ramp(t, 32.2, T_HIT) ** 0.9
        head = IMP - dirv * lerp(1400.0, 0.0, f)
        trail = np.array([head - dirv * d for d in np.linspace(0, lerp(40.0, 420.0, f), 40)])
        tr = proj_many(c, trail)
        hot = min(1.0, max(0.0, 1.0 - np.linalg.norm(head - IMP) / 160.0 - 0.0)) if np.linalg.norm(head) - RE < 160 else 0.0
        heat = 0.25 + 3.5 * max(0.0, 1.0 - (np.linalg.norm(head) - RE) / 120.0)
        glow_lines(img, tr, (1.0, 0.55, 0.22), w=3.0, gain=0.6 * heat, halo=2.0)
        x, y, z = proj1(c, head)
        glow_dot(img, x, y, 3.0 + 4.0 * heat, (1.0, 0.85, 0.6), gain=1.5 * heat, halo=4.0)
        lab['head'] = [x, y]
    else:
        x, y, z = proj1(c, IMP)
        e = t - T_HIT
        fl = math.exp(-e * 2.2)
        glow_dot(img, x, y, 6 + 30 * (1 - math.exp(-e * 3.0)), (1.0, 0.9, 0.75), gain=6.0 * fl, halo=7.0)
        glow_dot(img, x, y, 3.0, (1.0, 0.7, 0.4), gain=2.0 * math.exp(-e * 0.6), halo=6.0)
        img += np.array([1.0, 0.9, 0.8], np.float32) * (1.5 * fl * fl)
    return post(img, 1.0, thr=1.2, bk=0.6, grade=True), lab

T_RG0, T_RG1 = 39.6, 46.0
def shot_ringdmg(t):
    # an oblique look from ~40 km up, 90 km off: the shock front (a low wall of dust) runs out to 15 km and stops;
    # inside, the ground darkens; in the middle a column of dust and fire climbs
    upv = nrm(IMP); east = nrm(np.cross([0, 0, 1.0], upv)); north = np.cross(upv, east)
    k = (t - T_RG0) / (T_RG1 - T_RG0)
    o = IMP + upv * lerp(44.0, 38.0, k) - north * lerp(95.0, 80.0, ease(k)) + east * lerp(-18.0, -8.0, k)
    c = cam(o, IMP + upv * 6.0, upv, 44.0)
    img = np.zeros((H, W, 3), np.float32)
    stars(img, c, 0.3)
    earth_w(img, c, expo=0.11, cloud_k=0.0)
    e = t - 39.9
    R = 15.0 * min(1.0, max(0.0, e / 3.6) ** 0.55)
    lab = {'shot': 'ringdmg'}
    x0, y0, z0 = proj1(c, IMP)
    if R > 0.05:
        rng = np.random.default_rng(int(t * 30))
        # the scorched, flattened ground inside the ring
        circ = np.array([IMP + (east * math.cos(a) + north * math.sin(a)) * R for a in np.linspace(0, 2 * math.pi, 181)])
        pts = proj_many(c, circ)
        from PIL import ImageDraw as _D
        m = Image.new('L', (W, H), 0); _D.Draw(m).polygon([tuple(p) for p in pts if np.all(np.isfinite(p))], fill=255)
        mk = np.asarray(m, np.float32)[..., None] / 255.0
        img *= 1 - 0.55 * mk
        # the dust wall along the front
        for a in np.linspace(0, 2 * math.pi, 420, endpoint=False):
            for hgt in (0.15, 0.6, 1.1):
                P = IMP + (east * math.cos(a) + north * math.sin(a)) * (R + rng.normal() * 0.25) + upv * (hgt * (0.6 + 0.4 * rng.random()))
                x, y, z = proj1(c, P)
                if z > 0:
                    glow_dot(img, x, y, 2.2, (0.95, 0.62, 0.32), gain=0.18 * (1.3 - hgt * 0.5) * max(0.35, 1.0 - e / 9.0), halo=2.2)
        glow_lines(img, pts, (1.0, 0.58, 0.28), w=2.4, gain=0.55 * max(0.4, 1.0 - e / 8.0), halo=1.2)
        lab['edge'] = [float(np.nanmax(pts[:, 0])), float(pts[np.nanargmax(pts[:, 0])][1])]
    # the column
    if e > 0:
        top = min(30.0, 7.0 * e ** 0.7)
        for i in range(90):
            hh = top * (i / 89.0)
            w_ = 1.2 + 0.25 * hh + (4.5 if hh > top * 0.8 else 0.0) * ((hh - top * 0.8) / (top * 0.2 + 1e-6))
            P = IMP + upv * hh
            x, y, z = proj1(c, P)
            rpx = c[4] * w_ / max(z, 1.0)
            hot = math.exp(-hh / 4.0) * math.exp(-e * 0.25)
            col = (0.50 + 0.50 * hot, 0.36 + 0.30 * hot, 0.26 + 0.12 * hot)
            glow_dot(img, x, y, rpx, col, gain=0.035 + 0.30 * hot, halo=1.2)
    lab['centre'] = [x0, y0]
    return post(img, 1.0, thr=1.2, bk=0.5, grade=True), lab

# ---------------------------------------------------------------- SAFE: the real path misses
T_SF0, T_SF1 = 45.6, 54.4
def shot_safe(t):
    lab = {}
    c = ring_cam(t, T_SF0, T_SF1, 260000.0, 210000.0, el0=26.0, el1=30.0, az0=-20.0, az1=-5.0)
    f = lerp(0.18, 0.86, ease((t - (T_SF0 + 0.6)) / 7.6))
    img = ring_picture(c, t, sat_a=0.55, path_a=1.0, apo_f=f, lab=lab)
    lab['shot'] = 'safe'
    return post(img, 1.0, thr=1.3, bk=0.4, grade=True), lab

# ---------------------------------------------------------------- SKY: the night over Ukraine, 13 April 2029
STARS = None
def _stars():
    global STARS
    if STARS is None:
        d = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))
        a = []
        for ft in d['features']:
            m = ft['properties']['mag']
            if m > 5.6: continue
            ra, de = ft['geometry']['coordinates']
            try: bv = float(ft['properties']['bv'])
            except Exception: bv = 0.6
            a.append([math.radians(ra % 360.0), math.radians(de), m, bv])
        STARS = np.array(a)
    return STARS
LAT_UA = math.radians(49.5); LON_UA = 31.0
def lst(utc_h):
    # 2029-04-13 0h UTC: JD 2462239.5
    jd = 2462239.5 + utc_h / 24.0
    T = (jd - 2451545.0) / 36525.0
    g = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T
    return math.radians((g + LON_UA) % 360.0)
def altaz(ra, de, ls):
    ha = ls - ra
    sa = np.sin(de) * math.sin(LAT_UA) + np.cos(de) * math.cos(LAT_UA) * np.cos(ha)
    alt = np.arcsin(np.clip(sa, -1, 1))
    az = np.arctan2(-np.sin(ha) * np.cos(de), np.sin(de) * math.cos(LAT_UA) - np.cos(de) * math.sin(LAT_UA) * np.cos(ha))
    return alt, az % (2 * math.pi)
# Apophis from Ukraine (JPL Horizons, Kyiv, local = UTC+3): (local hour, az°, alt°, mag)
APO_SKY = [(22.0, 154.2, 20.5, 3.43), (22.25, 160.1, 23.4, 3.32), (22.5, 166.7, 26.3, 3.22), (22.75, 174.1, 29.0, 3.12),
           (23.0, 182.7, 31.5, 3.04), (23.167, 189.2, 33.0, 3.00), (23.333, 196.4, 34.3, 2.96), (23.5, 204.3, 35.3, 2.94),
           (23.667, 212.9, 35.8, 2.94), (23.833, 222.3, 35.8, 2.96), (24.0, 232.2, 35.1, 3.01), (24.167, 242.6, 33.7, 3.11),
           (24.333, 253.0, 31.5, 3.25), (24.5, 263.3, 28.5, 3.45)]
def apo_sky(hloc):
    A = APO_SKY
    if hloc <= A[0][0]: return A[0][1:]
    for p, q in zip(A, A[1:]):
        if hloc <= q[0]:
            k = (hloc - p[0]) / (q[0] - p[0]); return tuple(p[i] + (q[i] - p[i]) * k for i in (1, 2, 3))
    return A[-1][1:]
def hz(az, alt):
    """az (from north, through east), alt -> local frame: x east, y north, z up"""
    return np.array([math.cos(alt) * math.sin(az), math.cos(alt) * math.cos(az), math.sin(alt)])
_hs = np.random.default_rng(5)
HILLS = np.cumsum(_hs.normal(0, 1, 800)); HILLS = (HILLS - HILLS.mean()) / (np.abs(HILLS).max() + 1e-9)
T_SKY0, T_SKY1 = 54.1, 65.9
def shot_sky(t):
    k = (t - T_SKY0) / (T_SKY1 - T_SKY0)
    hloc = lerp(22.0, 24.35, ease(k))                 # a time-lapse: 22:00 → ~00:20
    utc = hloc - 3.0
    ls = lst(utc)
    c = cam_dir(np.zeros(3), hz(math.radians(lerp(188.0, 212.0, k)), math.radians(24.0)), [0, 0, 1.0], 78.0)
    img = np.zeros((H, W, 3), np.float32)
    # the sky glow: deep blue at the top, a faint warm haze (town lights) at the horizon
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img += (np.array([0.006, 0.010, 0.026]) * (1 - yy) + np.array([0.060, 0.048, 0.058]) * yy ** 4).astype(np.float32)
    S = _stars()
    alt, az = altaz(S[:, 0], S[:, 1], ls)
    vis = alt > -0.05
    X = np.stack([np.cos(alt) * np.sin(az), np.cos(alt) * np.cos(az), np.sin(alt)], 1)[vis]
    xy = proj_many(c, X); mags = S[vis, 2]; bvs = S[vis, 3]
    for (x, y), m, bv in zip(xy, mags, bvs):
        if not (np.isfinite(x) and -5 < x < W + 5 and -5 < y < H + 5): continue
        b = 10 ** (-0.4 * (m - 1.0))
        col = (1.0, 0.85, 0.7) if bv > 1.0 else ((0.8, 0.88, 1.0) if bv < 0.2 else (1.0, 0.97, 0.92))
        glow_dot(img, x, y, 0.9 + 1.3 * min(1.0, b), col, gain=0.7 + 2.6 * min(1.6, b), halo=1.8)
    # Apophis: the trail so far and the dot
    lab = {'shot': 'sky', 'h': hloc}
    tr = [hz(math.radians(apo_sky(h)[0]), math.radians(apo_sky(h)[1])) for h in np.linspace(22.0, hloc, 60)]
    pts = proj_many(c, np.array(tr))
    glow_lines(img, pts, (1.0, 0.85, 0.6), w=1.4, gain=0.22, halo=0.8)
    az_, al_, mg = apo_sky(hloc)
    x, y, z = proj1(c, hz(math.radians(az_), math.radians(al_)))
    b = 10 ** (-0.4 * (mg - 1.0))
    glow_dot(img, x, y, 2.6, (1.0, 0.93, 0.82), gain=1.6 + 2.5 * b, halo=2.6)
    lab['apo'] = [x, y]
    # the land: a dark rolling skyline with a few far lights
    azs = np.linspace(0, 2 * math.pi, 801)
    for i, a in enumerate(azs[:-1]):
        pass
    sil = []
    for j, a in enumerate(np.linspace(math.radians(120.0), math.radians(300.0), 400)):
        h = 1.2 + 0.9 * HILLS[j % 800] + 0.35 * math.sin(a * 7.0)
        sil.append(hz(a, math.radians(h)))
    sp = proj_many(c, np.array(sil))
    ys = np.full(W, H + 0.0)
    for (x0, y0), (x1, y1) in zip(sp[:-1], sp[1:]):
        if not (np.isfinite(x0) and np.isfinite(x1)): continue
        lo, hi = int(max(0, min(x0, x1))), int(min(W - 1, max(x0, x1)) + 1)
        for x in range(lo, hi):
            kk = (x - x0) / (x1 - x0 + 1e-9); ys[x] = min(ys[x], y0 + (y1 - y0) * kk)
    yy2 = np.arange(H)[:, None]
    mask = yy2 > ys[None, :]
    img[mask] = img[mask] * 0.04 + np.array([0.003, 0.004, 0.006], np.float32)
    # trees on the skyline
    for x in range(0, W, 3):
        hh = _hs.random()
    lab['ground'] = float(np.nanmean(ys))
    return post(img, 1.0, thr=1.6, bk=0.35, vig=0.3), lab

# ---------------------------------------------------------------- ORBIT: the Earth's pull changes Apophis's orbit
T_OB0, T_OB1 = 65.6, 68.4
def ell_pts(a, e, w, n=361):
    th = np.linspace(0, 2 * math.pi, n); r = a * (1 - e * e) / (1 + e * np.cos(th))
    return np.stack([r * np.cos(th + w), r * np.sin(th + w), np.zeros(n)], 1)
def shot_orbit(t):
    k = ramp(t, 66.0, 67.9)
    c = cam([0.0, -2.9, 2.6], [0, 0.05, 0], [0, 0, 1.0], 50.0)
    img = np.zeros((H, W, 3), np.float32)
    stars(img, c, 0.7)
    x, y, z = proj1(c, np.zeros(3))
    glow_dot(img, x, y, 9.0, (1.0, 0.85, 0.55), gain=3.0, halo=4.0)
    glow_lines(img, proj_many(c, ell_pts(1.0, 0.0167, 0.0)), (0.45, 0.65, 1.0), w=1.6, gain=0.7, halo=0.7)
    # before: Aten (a 0.92 AU, e 0.19); after: Apollo (a ~1.10 AU, e ~0.19) — ESA
    a_ = lerp(0.922, 1.10, k); e_ = lerp(0.191, 0.19, k)
    w0 = math.radians(126.0)
    if k > 0.02:
        glow_lines(img, proj_many(c, ell_pts(0.922, 0.191, w0)), (1.0, 0.62, 0.30), w=1.2, gain=0.35, halo=0.5, dash=14.0)
    glow_lines(img, proj_many(c, ell_pts(a_, e_, w0)), (1.0, 0.62, 0.30), w=2.0, gain=0.9, halo=0.9)
    # the Earth and Apophis together at the encounter point
    ang = math.radians(30.0)
    Pe = np.array([math.cos(ang), math.sin(ang), 0.0])
    x, y, z = proj1(c, Pe)
    glow_dot(img, x, y, 4.5, (0.5, 0.75, 1.0), gain=2.0, halo=3.0)
    return post(img, 1.0, thr=1.4, bk=0.4), {'shot': 'orbit', 'earth': [x, y], 'k': k}

# ---------------------------------------------------------------- PROBE: two spacecraft by the rock
T_PR0, T_PR1 = 68.0, 74.4
def probe(img, c, P, scale_px_gain=1.0, gold=(1.0, 0.78, 0.38)):
    x, y, z = proj1(c, P)
    if z <= 0: return None
    s = c[4] / z    # px per metre
    # body (2 m) + two panels (≈ 6 m each side): flat glinting shapes
    ax = nrm(np.cross(c[1], [0, 0, 1.0])) if True else None
    for side in (-1, 1):
        a = P + ax * side * 1.6; b = P + ax * side * 7.5
        pa = proj1(c, a); pb = proj1(c, b)
        glow_lines(img, np.array([[pa[0], pa[1]], [pb[0], pb[1]]]), (0.35, 0.45, 0.75), w=max(1.5, 2.2 * s), gain=0.9, halo=0.4)
    glow_dot(img, x, y, max(1.4, 1.2 * s), gold, gain=2.2, halo=2.4)
    return [x, y]
def shot_probe(t):
    k = (t - T_PR0) / (T_PR1 - T_PR0)
    edir = nrm(-A_POS); side = nrm(np.cross(edir, [0, 0, 1.0])); up = np.cross(side, edir)
    o = -edir * lerp(1550.0, 1350.0, k) + side * 420.0 + up * 380.0
    c = cam(o, edir * 400.0 + up * 20.0, up, 42.0)
    img = rock_shot(c, t, ss=1)
    lab = {'shot': 'probe'}
    def at_px(px, py, dist):
        o_, f_, r_, u_, k_ = c
        return o_ + nrm(f_ + r_ * (px - W / 2) / k_ - u_ * (py - H / 2) / k_) * dist
    p1 = at_px(lerp(250.0, 300.0, k), lerp(640.0, 600.0, k), 900.0)
    p2 = at_px(lerp(820.0, 770.0, k), lerp(1330.0, 1360.0, k), 1150.0)
    a = probe(img, c, p1); b = probe(img, c, p2)
    if a: lab['p1'] = a
    if b: lab['p2'] = b
    return post(img, 1.0, thr=1.2, bk=0.45, grade=True), lab

# ---------------------------------------------------------------- END: the rock and the Earth, the question
T_EN0 = 74.4 - 0.5
def shot_end(t):
    k = (t - T_EN0) / (DUR - T_EN0)
    edir = nrm(-A_POS); side = nrm(np.cross(edir, [0, 0, 1.0])); up = np.cross(side, edir)
    o = -edir * lerp(1500.0, 1900.0, ease(k)) + side * lerp(260.0, 340.0, k) + up * 120.0
    tgt = edir * 2600.0 + up * 120.0 - side * 120.0
    c = cam(o, tgt, up, 40.0)
    img = rock_shot(c, t, ss=1)
    return post(img, 1.0, thr=1.2, bk=0.45, grade=True), {'shot': 'end'}

SHOTS = [(0.0, T_HOOK1 + 0.4, shot_hook), (T_RING0, T_RING1, shot_ring), (T_NAME0, T_NAME1, shot_name),
         (T_FD0, T_FD1, shot_found), (T_WI0, T_WI1, shot_whatif), (T_RG0, T_RG1, shot_ringdmg),
         (T_SF0, T_SF1, shot_safe), (T_SKY0, T_SKY1, shot_sky), (T_OB0, T_OB1, shot_orbit),
         (T_PR0, T_PR1, shot_probe), (T_EN0, DUR + 1, shot_end)]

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
        if isinstance(v, (list, tuple, np.ndarray)): out[k_] = [float(x) for x in v]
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
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 1) as pool:
        for cnt, (i, lab) in enumerate(pool.imap_unordered(job, todo, chunksize=1)):
            if lab is not None: labs[str(i)] = jsonable(lab)
            if cnt % 30 == 0:
                print('frame', cnt, '/', len(todo), flush=True)
                json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w'))
    print('frames done', n)

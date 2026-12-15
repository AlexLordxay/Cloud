# «Гіпотеза зоопарку» (парадокс Фермі, ч. 4) — every frame, on the engine of part 3 (fermi3/render.py: the Earth of
# «Магнітні бурі», the real sky ESO/S. Brunier in sky3.py, the Galaxy picture NASA/JPL-Caltech/R. Hurt, post()).
# Video time = voice (voice_raw.mp3) + 0.3 s. One big realistic object per shot, the camera always moving, dissolves.
#   RT  0–6.6     a radio telescope under the Milky Way at night (a silhouette: a 26 m dish like Ozma's at Green Bank, 1960)
#   E1  6.2–10.4  the Earth at night, we pull away: the silence
#   SK  10–16.6   the real sky (1973, John Ball)
#   G   16.3–25.2 the Galaxy (NASA/JPL-Caltech/R. Hurt); faint points all over the disc: older Earths (an illustration)
#   SY  24.9–29.4 the known planetary systems on the real sky (Open Exoplanet Catalogue)
#   MO  29–35.6   the Moon close in front, the small Earth behind it — the view of someone watching from beyond the Moon
#   L   35.3–43.4 the Earth at night in a faint glass (the zoo; as at the end of part 3)
#   E2  43–46.7   the sunrise over the Earth's limb («until we grow up»)
#   DO  46.3–53.6 the real sky, and faint on it the ribs of a planetarium dome (Baxter's planetarium hypothesis — an illustration)
#   RT2 53.3–61.3 the radio telescope again, from the other side: still nothing
#   GA  60.9–72   the Galaxy with all its civilisations (an illustration); one breaks the rule: a flash, rings of signal
#   L2  71.6–87   the Earth at night in its glass; the end card
#   python3 render.py [workers] [from_s] [to_s]   -> work/fermi4/frames/f_%05d.jpg, work/fermi4/labels.json
import importlib.util, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
F3 = _load('fermi3_render', os.path.join(TOOLS, 'scenes', 'fermi3', 'render.py'))
S3, MS, NW, F1 = F3.S3, F3.MS, F3.NW, F3.F1
ll, nrm, sm, lerp, ease = F3.ll, F3.nrm, F3.sm, F3.lerp, F3.ease
WK = os.path.join(TOOLS, 'work', 'fermi4'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 87.0, 1080, 1920
Z = np.array([0.0, 0.0, 1.0])
SS = 3

# ------------------------------------------------------------------------------------------------ RT: the radio telescope
class GCam:
    """a ground camera: position (m), forward, up (world z up), vertical fov; projects points to the screen"""
    def __init__(self, pos, fwd, fov):
        self.p = np.asarray(pos, float); f = nrm(np.asarray(fwd, float)); r = nrm(np.cross(f, Z)); u = np.cross(r, f)
        self.f, self.r, self.u = f, r, u
        self.k = (H / 2) / math.tan(math.radians(fov) / 2)
    def proj(self, P):
        d = np.asarray(P, float) - self.p
        z = d @ self.f
        return W / 2 + (d @ self.r) / z * self.k, H / 2 - (d @ self.u) / z * self.k, z

def dish_axis(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])

def telescope_mask(cam, base=(0.0, 0.0, 0.0), az=210.0, el=52.0):
    """the telescope as a silhouette (SS× canvas -> (H, W) coverage): a 26 m paraboloid (f/D 0.42) on a lattice tower,
    the feed on four legs, the counterweight arm and the yoke"""
    m = np.zeros((H * SS, W * SS), np.uint8)
    def P(pts):
        x, y, z = cam.proj(np.atleast_2d(pts)); return np.stack([x * SS, y * SS], -1), z
    def seg(a, b, wm):
        (pa, za), (pb, zb) = P(a), P(b)
        if za[0] <= 0.5 or zb[0] <= 0.5: return
        w = max(1, int(round(wm * cam.k / ((za[0] + zb[0]) / 2) * SS)))
        cv2.line(m, tuple(np.round(pa[0]).astype(int)), tuple(np.round(pb[0]).astype(int)), 255, w, cv2.LINE_AA)
    def poly(pts):
        p, z = P(pts)
        if (z <= 0.5).any(): return
        cv2.fillConvexPoly(m, cv2.convexHull(np.round(p).astype(np.int32)), 255, cv2.LINE_AA)
    b = np.asarray(base, float)
    hub = b + np.array([0, 0, 21.0])                      # the elevation axle, 21 m up
    ax = dish_axis(az, el)
    e1 = nrm(np.cross(ax, Z)); e2 = np.cross(ax, e1)
    D, F = 26.0, 26.0 * 0.42
    vert = hub + ax * 1.5                                 # the dish's vertex a little in front of the axle
    # the bowl (convex: its silhouette is the hull of its points)
    rr, ph = np.meshgrid(np.linspace(0, D / 2, 14), np.linspace(0, 2 * math.pi, 73))
    pts = vert + ax * (rr[..., None] ** 2 / (4 * F)) + e1 * (rr * np.cos(ph))[..., None] + e2 * (rr * np.sin(ph))[..., None]
    poly(pts.reshape(-1, 3))
    # the feed: four legs from the rim to a small cabin at the focus
    foc = vert + ax * F
    for k in range(4):
        q = math.radians(45 + 90 * k)
        rim = vert + ax * ((D / 2) ** 2 / (4 * F)) + (e1 * math.cos(q) + e2 * math.sin(q)) * (D / 2 - 0.3)
        seg(rim, foc, 0.32)
    cab = [foc + ax * dz + e1 * dx + e2 * dy for dz in (-0.6, 1.1) for dx in (-0.8, 0.8) for dy in (-0.8, 0.8)]
    poly(np.array(cab))
    # behind the bowl: the counterweight arm and its block
    cw = hub - ax * 6.0 - Z * 1.0
    seg(hub, cw, 0.9)
    poly(np.array([cw + e1 * dx + Z * dz + ax * dy for dx in (-1.6, 1.6) for dz in (-1.4, 1.4) for dy in (-1.0, 1.0)]))
    # the yoke and the axle
    side = nrm(np.cross(Z, ax)); side = side if np.linalg.norm(side) > 0 else np.array([1.0, 0, 0])
    for s_ in (-1, 1):
        seg(hub + side * 7.5 * s_, b + np.array([0, 0, 15.0]) + side * 4.2 * s_, 0.8)
    seg(hub - side * 7.8, hub + side * 7.8, 0.7)
    # the tower: a tapered lattice of four legs with cross bracing
    legs = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        legs.append((b + np.array([sx * 6.0, sy * 6.0, 0.0]), b + np.array([sx * 3.2, sy * 3.2, 15.0])))
    for lo, hi in legs: seg(lo, hi, 0.55)
    for k in range(4):
        a0, a1 = legs[k], legs[(k + 1) % 4]
        for lev in range(5):
            u0, u1 = lev / 5, (lev + 1) / 5
            p0 = a0[0] + (a0[1] - a0[0]) * u0; p1 = a1[0] + (a1[1] - a1[0]) * u1
            q0 = a1[0] + (a1[1] - a1[0]) * u0; q1 = a0[0] + (a0[1] - a0[0]) * u1
            seg(p0, p1, 0.18); seg(q0, q1, 0.18); seg(p0, q0, 0.22)
    poly(np.array([b + np.array([dx, dy, dz]) for dx in (-3.6, 3.6) for dy in (-3.6, 3.6) for dz in (14.0, 16.2)]))
    return cv2.resize(m.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)

def ground_mask(cam, seed=3):
    """the land: a far gentle ridge and a nearer line of trees, as screen masks (where the horizon is for this camera)"""
    x = np.arange(W, dtype=np.float32)
    _, yh, _ = cam.proj(np.atleast_2d(cam.p + np.array([cam.f[0], cam.f[1], 0.0]) * 4000.0))   # the true horizon's height on screen
    rng = np.random.default_rng(seed)
    def noise(n, oct_):
        s = np.zeros(W, np.float32)
        for o in range(oct_):
            ph = rng.uniform(0, 6.28, 3); fr = (o + 1) * 1.7
            s += (np.sin(x / W * fr * 6.28 * n + ph[0]) + 0.5 * np.sin(x / W * fr * 13.1 * n + ph[1])) / (o + 1)
        return s
    ridge = yh[0] - 40 - 26 * noise(1.0, 3)
    trees = yh[0] + 30 - 18 * noise(2.5, 2) - np.abs(np.sin(x * 0.21) * np.sin(x * 0.047 + 1.3)) * 26
    yy = np.arange(H, dtype=np.float32)[:, None]
    m1 = np.clip(yy - ridge[None, :] + 0.5, 0, 1); m2 = np.clip(yy - trees[None, :] + 0.5, 0, 1)
    return m1, m2, float(yh[0])

RT_BASE = np.array([0.0, 62.0, 0.0])
def shot_RT(t, var=0):
    if var == 0:                                     # 0–6.6 s: we come up to it
        u = ease(t / 6.4)
        cam = GCam(np.array([-6.0 + 5.0 * u, 0.0 + 10.0 * u, 1.7]), np.array([0.08, 1.0, 0.36 + 0.03 * u]), 62)
        az, el = 210.0 - 4 * u, 52.0 + 3 * u
    else:                                            # 53–61 s: from the other side, looking up past it, slowly round
        u = ease((t - 53.3) / 8.0)
        pos = np.array([30.0 - 6.0 * u, 18.0 + 5.0 * u, 1.7])
        aim = RT_BASE + np.array([0.0, 0.0, 24.0]) - pos
        cam = GCam(pos, aim / np.linalg.norm(aim) + np.array([0.0, 0.0, 0.12]), 60)
        az, el = 150.0 + 6 * u, 62.0 + 2 * u
    # the sky for the same view direction: the Milky Way's heart rises behind the dish (local frame -> equatorial)
    gc = S3.vec(266.4, -29.0); ncp = np.array([0.0, 0.0, 1.0])
    E_ = nrm(np.cross(ncp, gc)); N_ = np.cross(gc, E_)
    hd = nrm(np.array([cam.f[0], cam.f[1], 0.0])); rt = np.cross(hd, Z)               # the way the camera faces, its right
    def loc2eq(v):                                                 # local -> sky: the Milky Way's heart rises ahead of us
        a, b, c = v @ rt, v @ hd, v[2]
        return nrm(a * E_ * 0.9 + b * gc + c * (N_ * 0.95 + gc * 0.2))
    scam = S3.Cam(loc2eq(cam.f), loc2eq(cam.u), 62)
    img = S3.sky(scam, glow=0.42)
    # airglow and a far town's light low over the horizon, so the silhouettes stand out
    m1, m2, yh = ground_mask(cam, seed=3 + var)
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    img += np.exp(-np.clip(yh - yy, 0, None) / 260.0) * np.array([0.010, 0.012, 0.016]) + np.exp(-np.clip(yh - yy, 0, None) / 90.0) * np.array([0.020, 0.013, 0.008])
    tm = telescope_mask(cam, base=RT_BASE, az=az, el=el)
    # the silhouettes: near-black, the far ridge a touch of haze
    land = np.exp(-np.clip(yy - yh, 0, None) / 140.0) * 0.6 + 0.4                       # a hint of sky light on the near land
    img = img * (1 - m1[..., None]) + m1[..., None] * np.array([0.0040, 0.0047, 0.0068])
    img = img * (1 - m2[..., None]) + m2[..., None] * np.array([0.0010, 0.0012, 0.0017]) * land
    rim = np.clip(cv2.GaussianBlur(tm, (0, 0), 1.2) - tm, 0, 1)                    # a hair of sky light on its edges
    img = img * (1 - tm[..., None]) + tm[..., None] * np.array([0.004, 0.0045, 0.006]) + rim[..., None] * np.array([0.02, 0.024, 0.032])
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ MO: from beyond the Moon
SUN_MO = nrm(ll(5.0, 30.0))
def shot_MO(t):
    u = ease((t - 28.0) / 6.0)
    dirc = ll(14 + 4 * u, 70 + 6 * u)
    p = dirc * 62.0                                                 # the camera ~ at the Moon's distance (60 Earth radii)
    up = Z
    fov = lerp(11.0, 9.6, u)
    bg = F3.sky_bg(S3.vec(70 + 2 * u, 16), fov * 1.0, glow=0.22)
    img, cam, (f, r, uu, k) = F3.earth(t, p, Z * 0.0, up, fov, SUN_MO, bg=bg)
    # the Moon close in front, low on the left: lit by the same Sun
    sun_scr = (float(SUN_MO @ r), float(SUN_MO @ uu), float(-(SUN_MO @ f)))
    F3.body(img, 230 - 30 * u, 2060 + 20 * u, 930, 'moon', 8, 120 + 8 * u, sun_scr, gain=1.55)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ DO: the planetarium dome
def shot_DO(t):
    u = ease((t - 46.0) / 7.0)
    f = MS.NW.slerp(S3.vec(84, 6), S3.vec(92, 14), u)
    cam = S3.Cam(f, (0, 0, 1), lerp(92, 84, u))
    img = S3.sky(cam, glow=0.36)
    ka = sm((t - 47.6) / 1.6) * 0.9
    if ka > 0:
        pole = nrm(cam.f + cam.u * cam.ty * 0.78)                  # the dome's crown, near the top of the picture
        e1 = nrm(np.cross(pole, cam.f)); e2 = np.cross(pole, e1)
        segs = []
        for az in range(0, 360, 12):                               # ribs
            a = math.radians(az)
            V = np.array([nrm(pole * math.sin(math.radians(al)) + (e1 * math.cos(a) + e2 * math.sin(a)) * math.cos(math.radians(al)))
                          for al in np.linspace(-10, 88, 120)])
            x, y, ok = cam.project(V)
            segs.append(([(float(xx), float(yy)) for xx, yy, o in zip(x, y, ok) if o], 0.6))
        for al in range(0, 90, 9):                                 # rings
            c = math.radians(al)
            V = np.array([nrm(pole * math.sin(c) + (e1 * math.cos(a) + e2 * math.sin(a)) * math.cos(c)) for a in np.linspace(0, 6.2832, 360)])
            x, y, ok = cam.project(V)
            run = []
            for xx, yy, o in zip(x, y, ok):
                if o: run.append((float(xx), float(yy)))
                elif len(run) > 1: segs.append((run, 0.6)); run = []
            if len(run) > 1: segs.append((run, 0.6))
        F3.lines(img, segs, (0.55, 0.62, 0.75), width=1, k=0.10 * ka, blur=0)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ E1: the Earth at night, we pull away
SUN_NIGHT = ll(-6.0, -115.0)
def shot_E1(t):
    keys = [(6.2, ll(38, 26) * 2.4, Z * 0.0, Z, 46), (10.6, ll(42, 34) * 4.6, Z * 0.0, Z, 42)]
    p, g, up, fov = F3.keyed(t, keys)
    img, cam, _ = F3.earth(t, p, g, up, fov, SUN_NIGHT)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ SK: the sky, 1973
def shot_SK(t):
    u = ease((t - 10.0) / 6.6)
    f = MS.NW.slerp(S3.vec(246, -18), S3.vec(262, -27), u)
    cam = S3.Cam(f, (0, 0, 1), lerp(96, 80, u))
    return S3.sky(cam, glow=0.38), 'lin', {}

# ------------------------------------------------------------------------------------------------ G, GA: the Galaxy
GC_W = (0.0, -26000.0)
def disc_points(n, seed):
    """points scattered over the Galaxy's disc (an exponential disc, none in the bulge): world ly"""
    rng = np.random.default_rng(seed)
    r = 3500 + rng.gamma(2.0, 6500, n); r = np.minimum(r, 48000); a = rng.uniform(0, 2 * math.pi, n)
    return GC_W[0] + r * np.cos(a), GC_W[1] + r * np.sin(a) * 0.8, rng.uniform(0, 1, n)

def galaxy(t, k, cx, cy):
    img, lab = F1.space_view(t, k, cx, cy, 100, 0.0, gal_alpha=0.85)
    return img * 0.9, lab

def shot_G(t):
    """older Earths everywhere: faint points come up all over the disc (an illustration)"""
    u = (t - 16.3) / 9.0
    k = lerp(0.0094, 0.0106, ease(u)); cx, cy = GC_W[0], GC_W[1] + 1500
    img, lab = galaxy(t, k, cx, cy)
    xs, ys, ph = disc_points(260, 11)
    sx = W / 2 + (xs - cx) * k; sy = H / 2 + (ys - cy) * k
    for j in range(len(xs)):
        a = sm((t - 17.0 - ph[j] * 4.0) / 0.8) * (0.55 + 0.45 * math.sin(t * 1.7 + ph[j] * 40))
        if a > 0: NW.glow(img, float(sx[j]), float(sy[j]), 2.6, (0.75, 0.9, 1.0), 0.9 * a)
    bx, by = lab['bubble'][:2]
    NW.glow(img, bx, by, 6, (0.5, 0.85, 1.0), 1.2)
    return F1.tone(img, 1.0), 'disp', {'sun': [bx, by]}

def ga_view(t):
    u = (t - 60.9) / 11.0
    return lerp(0.0086, 0.0118, ease(u)), GC_W[0] - 2500 * ease(u), GC_W[1] + 4000 * ease(u)

def violator():
    """the one that breaks the rule: the point nearest (700, 700) on the screen when it flashes"""
    k, cx, cy = ga_view(69.8); xs, ys, _ = disc_points(220, 23)
    return int(np.argmin(np.hypot(W / 2 + (xs - cx) * k - 700, H / 2 + (ys - cy) * k - 700)))
def shot_GA(t):
    """all the civilisations of the Galaxy (an illustration); then one of them breaks the rule: a flash, a ring of signal"""
    k, cx, cy = ga_view(t)
    img, lab = galaxy(t, k, cx, cy)
    xs, ys, ph = disc_points(220, 23); VIOL = violator()
    sx = W / 2 + (xs - cx) * k; sy = H / 2 + (ys - cy) * k
    ca = sm((t - 61.6) / 1.4)
    for j in range(len(xs)):
        if j == VIOL: continue
        a = ca * (0.5 + 0.5 * math.sin(t * 1.3 + ph[j] * 50)) * 0.8
        if a > 0: NW.glow(img, float(sx[j]), float(sy[j]), 2.4, (1.0, 0.85, 0.6), a)
    vx, vy = float(sx[VIOL]), float(sy[VIOL])
    NW.glow(img, vx, vy, 2.4, (1.0, 0.85, 0.6), ca * 0.8)
    d = t - 69.8
    if d > 0:
        NW.glow(img, vx, vy, 5 + 10 * sm(d / 0.4), (1.0, 0.55, 0.35), 2.6 * sm(d / 0.3) * (0.7 + 0.3 * math.sin(t * 9)))
        segs = []
        for q in range(3):
            dd = d - q * 0.55
            if dd <= 0: continue
            rr = 30 + dd * 260; al = max(0.0, 1 - dd / 2.2)
            ang = np.linspace(0, 2 * math.pi, 160)
            segs.append(([(vx + rr * math.cos(a_), vy + rr * math.sin(a_) * 0.8) for a_ in ang], al))
        MS.draw_lines(img, segs, (1.0, 0.6, 0.4), width=1, k=0.6, blur=2)
    return F1.tone(img, 1.0), 'disp', {'viol': [vx, vy]}

# ------------------------------------------------------------------------------------------------ SY: the known systems
def shot_SY(t):
    u = ease((t - 24.9) / 4.6)
    f = MS.NW.slerp(S3.vec(112, -6), S3.vec(122, 3), u)
    cam = S3.Cam(f, (0, 0, 1), lerp(86, 70, u))
    img = S3.sky(cam, glow=0.32)
    F3.systems_on(img, cam, k=sm((t - 25.2) / 1.0), t=t)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ L, L2: the Earth in its glass (the zoo)
def earth_glass(t, t0, t1, key0, key1, ga):
    p, g, up, fov = F3.keyed(t, [(t0,) + key0, (t1,) + key1])
    img, cam, _ = F3.earth(t, p, g, up, fov, SUN_NIGHT, bg=F3.sky_bg(S3.vec(100 + (t - t0) * 0.3, 4), fov, glow=0.26))
    if ga > 0:
        er = cam.k * math.tan(math.asin(1 / np.linalg.norm(p)))
        Rg = er * 1.22
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot(xx - W / 2, yy - H / 2) / Rg
        ins = d < 1
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        fr = (1 - nz) ** 3 * ins
        hl = np.exp(-(((xx - (W / 2 - Rg * 0.42)) / (Rg * 0.20)) ** 2 + ((yy - (H / 2 - Rg * 0.48)) / (Rg * 0.10)) ** 2))
        img = img * (1 - 0.08 * ga * ins[..., None]) + ((fr * 0.18 + hl * 0.22 * ins) * ga)[..., None] * np.array([0.7, 0.85, 1.0])
    return img

def shot_L(t):
    img = earth_glass(t, 35.3, 43.6, (ll(34, 16) * 6.2, Z * 0.0, Z, 44), (ll(38, 34) * 5.8, Z * 0.0, Z, 44), sm((t - 36.0) / 2.0))
    return img, 'lin', {}

def shot_E2(t):
    return F3.shot_E2(t + (22.4 - 43.1))

def shot_L2(t):
    img = earth_glass(t, 71.6, 87.0, (ll(36, 18) * 6.0, Z * 0.0, Z, 44), (ll(40, 40) * 7.6, Z * 0.0, Z, 42), sm((t - 72.4) / 1.6))
    return img, 'lin', {}

SHOT_FN = {'RT': shot_RT, 'E1': shot_E1, 'SK': shot_SK, 'G': shot_G, 'SY': shot_SY, 'MO': shot_MO, 'L': shot_L, 'E2': shot_E2,
           'DO': shot_DO, 'RT2': lambda t: shot_RT(t, 1), 'GA': shot_GA, 'L2': shot_L2}
SHOTS = [('RT', 0.0, 6.6), ('E1', 6.2, 10.4), ('SK', 10.0, 16.6), ('G', 16.3, 25.2), ('SY', 24.9, 29.4), ('MO', 29.0, 35.6),
         ('L', 35.3, 43.4), ('E2', 43.0, 46.7), ('DO', 46.3, 53.6), ('RT2', 53.3, 61.3), ('GA', 60.9, 72.0), ('L2', 71.6, DUR + 1)]

def render_disp(name, t):
    img, kind, lab = SHOT_FN[name](t)
    return (img if kind == 'disp' else F3.post(img)), lab

def draw(i):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2]]
    out, lab = None, {}
    for n, (name, a, b) in enumerate(act):
        im, lb = render_disp(name, t)
        if out is None: out, lab = im, dict(lb, shot=name)
        else:
            prev_end = act[n - 1][2]
            k = sm((t - a) / max(1e-3, prev_end - a))
            out = out * (1 - k) + im * k
            if k > 0.5: lab = dict(lb, shot=name)
    if out is None: out = np.zeros((H, W, 3), np.float32)
    out = np.clip(out, 0, 1) + (np.random.default_rng(i).random((H, W, 1), np.float32) - 0.5) / 255.0
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
    return i, F1.clean(lab)

def init():
    cv2.setNumThreads(1)

if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    os.makedirs(FR, exist_ok=True)
    lp = os.path.join(WK, 'labels.json')
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    todo = list(range(int(round(t0 * FPS)), int(round(t1 * FPS))))
    with Pool(workers, initializer=init) as p:
        for n, (i, lab) in enumerate(p.imap(draw, todo, chunksize=4)):
            labels[str(i)] = lab
            if n % 300 == 0: print(n, '/', len(todo), flush=True)
    json.dump(labels, open(lp, 'w'))
    print('done', len(todo))

# «Гіпотеза зоопарку» (парадокс Фермі, ч. 4) — every frame, on the engine of part 3 (fermi3/render.py: the Earth of
# «Магнітні бурі», the real sky ESO/S. Brunier in sky3.py, the Galaxy picture NASA/JPL-Caltech/R. Hurt, post()).
# Video time = voice (voice_raw.mp3) + 0.3 s. One big realistic object per shot, the camera always moving, dissolves.
#   RT  a radio telescope under the Milky Way at night (a silhouette: a 26 m dish like Ozma's at Green Bank, 1960)
#   MO  the Moon close in front, the small Earth behind it — the view of someone watching from beyond the Moon
#   DO  the real sky, and faint on it the ribs of a planetarium dome (Baxter's planetarium hypothesis — an illustration)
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
FPS, DUR, W, H = 30, 86.0, 1080, 1920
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
def shot_RT(t):
    u = ease(t / 6.4)
    cam = GCam(np.array([-6.0 + 5.0 * u, 0.0 + 10.0 * u, 1.7]), np.array([0.08, 1.0, 0.36 + 0.03 * u]), 62)
    # the sky for the same view direction: the Milky Way's heart rises behind the dish (local frame -> equatorial)
    gc = S3.vec(266.4, -29.0); ncp = np.array([0.0, 0.0, 1.0])
    E_ = nrm(np.cross(ncp, gc)); N_ = np.cross(gc, E_)
    def loc2eq(v):                                                 # local (x east, y north, z up) -> sky
        return nrm(v[0] * E_ * 0.9 + v[1] * gc + v[2] * (N_ * 0.95 + gc * 0.2))
    scam = S3.Cam(loc2eq(cam.f), loc2eq(cam.u), 62)
    img = S3.sky(scam, glow=0.42)
    # airglow and a far town's light low over the horizon, so the silhouettes stand out
    m1, m2, yh = ground_mask(cam)
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    img += np.exp(-np.clip(yh - yy, 0, None) / 260.0) * np.array([0.010, 0.012, 0.016]) + np.exp(-np.clip(yh - yy, 0, None) / 90.0) * np.array([0.020, 0.013, 0.008])
    tm = telescope_mask(cam, base=RT_BASE)
    # the silhouettes: near-black, the far ridge a touch of haze
    yy2 = np.arange(H, dtype=np.float32)[:, None, None]
    land = np.exp(-np.clip(yy2 - yh, 0, None) / 140.0) * 0.6 + 0.4                      # a hint of sky light on the near land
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

SHOT_FN = {'RT': shot_RT, 'MO': shot_MO, 'DO': shot_DO}
SHOTS = [('RT', 0.0, 6.6), ('MO', 28.0, 34.5), ('DO', 46.0, 53.5)]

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

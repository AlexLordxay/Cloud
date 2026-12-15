# «Темний ліс» (парадокс Фермі, ч. 5) — every frame. The opening night forest is ray traced by the «Бетельгейзе» ground
# engine (forest.py); the space shots use the engine of parts 3–4 (the Earth of «Магнітні бурі», the real sky ESO/S.
# Brunier, the Galaxy NASA/JPL-Caltech/R. Hurt). Video time = voice (voice_raw.mp3) + 0.3 s.
#   python3 render.py [workers] [from_s] [to_s]   -> work/fermi5/frames/f_%05d.jpg, work/fermi5/labels.json
import importlib.util, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
F4 = _load('fermi4_render', os.path.join(TOOLS, 'scenes', 'fermi4', 'render.py'))
F3, S3, MS, NW, F1 = F4.F3, F4.S3, F4.MS, F4.NW, F4.F1
ll, nrm, sm, lerp, ease = F3.ll, F3.nrm, F3.sm, F3.lerp, F3.ease
WK = os.path.join(TOOLS, 'work', 'fermi5'); FR = os.path.join(WK, 'frames')
sys.path.insert(0, HERE)
import forest as FG
FPS, DUR, W, H = 30, 106.0, 1080, 1920
Z = np.array([0.0, 0.0, 1.0])

# ------------------------------------------------------------------------------------------------ AR: the Arecibo message
ARECIBO = ll(18.34, -66.75)

def m13(img, cx, cy, R, k=1.0, seed=13):
    """a globular cluster like M13: a few thousand old stars packed towards the centre (an illustration)"""
    if k <= 0: return
    rng = np.random.default_rng(seed)
    n = 3500
    r = R * np.sqrt(rng.random(n)) ** 2.2 * 1.25; a = rng.uniform(0, 2 * math.pi, n)
    xs, ys = cx + r * np.cos(a), cy + r * np.sin(a)
    b = rng.pareto(2.2, n) * 0.06 + 0.02
    col = np.stack([np.ones(n), 0.88 + 0.06 * rng.random(n), 0.70 + 0.15 * rng.random(n)], -1)
    lay = S3.splat((xs, ys, b[:, None] * col))
    img += (cv2.GaussianBlur(lay, (0, 0), 0.8) * 1.0 + cv2.GaussianBlur(lay, (0, 0), 4.0) * 0.5) * k
    NW.glow(img, cx, cy, R * 0.55, (1.0, 0.9, 0.72), 0.35 * k)

SUN_AR = nrm(ll(-8.0, -30.0))
M13_XY = (650.0, 700.0)              # below the big numbers up top
def beam(img, x0, y0, x1, y1, t, t0, k=1.0):
    """the radio message: a narrow beam from the dish towards M13, three minutes of pulses running along it (illustration)"""
    if k <= 0: return
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    along = (xx - x0) * ux + (yy - y0) * uy; across = -(xx - x0) * uy + (yy - y0) * ux
    ends = np.clip(along / 40.0, 0, 1) * np.clip((L - along) / 60.0, 0, 1)          # soft at both ends
    front = (t - t0) * 520.0                                     # how far the beam has got (px)
    lit = np.clip((front - along) / 40.0, 0, 1) * ends
    w = 1.6 + along * 0.004
    core = np.exp(-(across / w) ** 2) * lit
    halo = np.exp(-(across / (w * 3.5)) ** 2) * lit * 0.16
    # packets of signal running out along it
    ph = (along - (t - t0) * 520.0) / 46.0
    pk = 0.45 + 0.55 * np.clip(np.sin(ph * 2 * math.pi), 0, 1) ** 3
    fade = 0.35 + 0.65 * np.exp(-along / (L * 0.8))
    img += ((core * 1.1 * pk + halo) * fade * k)[..., None] * np.array([0.55, 0.82, 1.0], np.float32)
    tip = min(front, L)
    NW.glow(img, x0 + ux * tip, y0 + uy * tip, 10, (0.6, 0.85, 1.0), 1.6 * k * (front < L * 1.02))

def shot_AR(t, t0=46.0, t1=56.5):
    u = (t - t0) / (t1 - t0)
    p = nrm(ARECIBO - Z * 0.25) * lerp(2.35, 2.75, ease(u))         # from south of Puerto Rico, looking north-up past it
    g = ARECIBO * 0.55 + Z * 0.85
    bg = F3.sky_bg(S3.vec(250, 38), 50, glow=0.26)           # Hercules, where M13 is
    img, cam, (f, r, uu, k) = F3.earth(t, p, g, Z, 50, SUN_AR, bg=bg)
    m13(img, M13_XY[0], M13_XY[1], 64, k=sm((t - t0 - 1.0) / 1.2))
    x, y, z = cam.proj(np.array([ARECIBO * 1.001]))
    ax, ay = float(x[0]), float(y[0])
    NW.glow(img, ax, ay, 4, (0.7, 0.9, 1.0), 1.2 * sm((t - 48.4) / 0.4))
    beam(img, ax, ay, M13_XY[0], M13_XY[1], t, 48.6, k=sm((t - 48.6) / 0.3))
    return img, 'lin', {'arecibo': [ax, ay], 'm13': list(M13_XY)}

# ------------------------------------------------------------------------------------------------ the forest (plates)
_P = {}
def plate(name):
    if name not in _P:
        d = dict(np.load(os.path.join(WK, f'plate_{name}.npz')))
        _P[name] = d
    return _P[name]

def wscale(a, s, dx=0.0, dy=0.0, interp=cv2.INTER_LINEAR):
    """a plate (1.3× the frame, same focal length) -> the frame, scaled by s about the centre, shifted by dx, dy"""
    Hp, Wp = a.shape[:2]
    A = np.float32([[s, 0, W / 2 - s * Wp / 2 + dx], [0, s, H / 2 - s * Hp / 2 + dy]])
    return cv2.warpAffine(a, A, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

def forest_dolly(dz, fire_k, t, dy=0.0):
    """the corridor after moving dz metres forward: three depth layers, each scaled by d / (d − dz)"""
    full, mid, far = plate('fo_full'), plate('fo_mid'), plate('fo_far')
    sc = lambda d: d / (d - dz)
    s_far, s_mid, s_near = sc(80.0), sc(32.0), sc(16.0)
    img = wscale(far['img'], s_far, dy=dy)
    def layer(P, lo, hi, s):
        d = P['depth']; sky = P['mask']
        a = np.clip((hi - d) / (hi - lo), 0, 1) * (1 - sky) * (d > 0)
        im = wscale(P['img'], s, dy=dy); al = wscale(a.astype(np.float32), s, dy=dy)
        return im, al
    im, al = layer(mid, 38.0, 48.0, s_mid); img = img * (1 - al[..., None]) + im * al[..., None]
    im, al = layer(full, 18.0, 24.0, s_near); img = img * (1 - al[..., None]) + im * al[..., None]
    # the fire far down the way (it sits in the middle layer)
    if fire_k > 0:
        Pf = full
        fp = forest_fire_xy()
        if fp is not None:
            fx = W / 2 + (fp[0] - full['img'].shape[1] / 2) * s_mid; fy = H / 2 + (fp[1] - full['img'].shape[0] / 2) * s_mid + dy
            occl = float(al[int(min(H - 1, max(0, fy))), int(min(W - 1, max(0, fx)))])
            fl = fire_k * (0.85 + 0.15 * math.sin(t * 13.0) * math.sin(t * 7.3 + 1.0)) * (1 - occl)
            FG.glare(img, fx, fy, 220.0 * fl, (1.0, 0.55, 0.22), H, spikes=False, scale=0.75)
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            g = np.exp(-(((xx - fx) / 130.0) ** 2 + ((yy - fy - 14.0) / 36.0) ** 2))
            img += (g * 0.045 * fl)[..., None] * np.array([1.0, 0.55, 0.25], np.float32)
    return img

_FX = {}
def forest_fire_xy():
    if 'xy' not in _FX:
        pl = plate('fo_full'); Hp, Wp = pl['img'].shape[:2]
        P = FG.fire_pos() - pl['pos']; dist = float(np.linalg.norm(P))
        x, y, ok = FG.project(np.atleast_2d(P / dist), pl['fw'], pl['rt'], pl['up'], math.radians(float(pl['fov'])), Wp, Hp)
        _FX['xy'] = (float(x[0]), float(y[0])) if ok[0] else None
    return _FX['xy']

def shot_FO(t):
    u = ease(min(1.0, t / 11.2))
    fire = 1.0 - sm((t - 9.62) / 0.16)
    ember = 0.25 * (1 - sm((t - 9.8) / 0.9)) * (t > 9.7)
    img = forest_dolly(4.2 * u, fire + ember, t, dy=-10 * u)
    return FG.display(img), 'disp', {}

def shot_UP(t, t0=10.6, t1=18.7):
    u = ease((t - t0) / (t1 - t0))
    pl = plate('up'); im = pl['img']; Hp, Wp = im.shape[:2]
    ang = 3.0 - 6.0 * u; s = 1.0 + 0.10 * u
    A = cv2.getRotationMatrix2D((Wp / 2, Hp / 2), ang, s)
    A[0, 2] += W / 2 - Wp / 2; A[1, 2] += H / 2 - Hp / 2
    out = cv2.warpAffine(im, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return FG.display(out), 'disp', {}

def shot_FR(t, t0=75.4, t1=81.2):
    u = ease((t - t0) / (t1 - t0))
    img = forest_dolly(1.0 + 2.5 * u, 0.0, t)
    return FG.display(img * 0.9), 'disp', {}

# ------------------------------------------------------------------------------------------------ the sky and the Galaxy
def shot_SY(t, t0=18.3, t1=23.1):
    u = ease((t - t0) / (t1 - t0))
    f = MS.NW.slerp(S3.vec(112, -6), S3.vec(122, 3), u)
    cam = S3.Cam(f, (0, 0, 1), lerp(86, 72, u))
    img = S3.sky(cam, glow=0.32)
    F3.systems_on(img, cam, k=sm((t - t0 - 0.2) / 1.0), t=t)
    return img, 'lin', {}

def shot_GR(t, t0=22.8, t1=27.7):
    """civilisations spreading over the Galaxy (an illustration): more and more points light up"""
    u = (t - t0) / (t1 - t0)
    k = lerp(0.0096, 0.0108, ease(u)); cx, cy = F4.GC_W[0], F4.GC_W[1] + 1500
    img, lab = F4.galaxy(t, k, cx, cy)
    xs, ys, ph = F4.disc_points(320, 5)
    sx = W / 2 + (xs - cx) * k; sy = H / 2 + (ys - cy) * k
    for j in range(len(xs)):
        a = sm((t - t0 - 0.2 - ph[j] * 3.6) / 0.5) * (0.6 + 0.4 * math.sin(t * 1.5 + ph[j] * 30))
        if a > 0: NW.glow(img, float(sx[j]), float(sy[j]), 2.4, (1.0, 0.85, 0.6), 0.85 * a)
    return F1.tone(img, 1.0), 'disp', {}

def shot_SG(t, t0=27.4, t1=36.1):
    """two stars on the real sky, a signal crawling from one to the other (an illustration)"""
    u = ease((t - t0) / (t1 - t0))
    cam = S3.Cam(MS.NW.slerp(S3.vec(200, -58), S3.vec(206, -54), u), (0, 0, 1), lerp(70, 62, u))   # Centaurus
    img = S3.sky(cam, glow=0.30)
    ax, ay = 250, 1350; bx, by = 820, 560
    NW.glow(img, ax, ay, 26, (1.0, 0.93, 0.8), 3.0); NW.glow(img, ax, ay, 5, (1.0, 1.0, 0.95), 6.0)
    NW.glow(img, bx, by, 18, (1.0, 0.62, 0.42), 2.2); NW.glow(img, bx, by, 4, (1.0, 0.8, 0.7), 4.0)
    d = min(1.0, max(0.0, (t - t0 - 0.6) / 7.5))
    if d > 0:
        px, py = ax + (bx - ax) * d, ay + (by - ay) * d
        trail = [(ax + (bx - ax) * q, ay + (by - ay) * q) for q in np.linspace(max(0, d - 0.25), d, 30)]
        MS.draw_lines(img, [(trail, 0.6)], (0.55, 0.82, 1.0), width=2, k=0.7, blur=2)
        NW.glow(img, px, py, 7, (0.6, 0.86, 1.0), 2.2 * (1 - 0.3 * d))
    return img, 'lin', {'a': [ax, ay], 'b': [bx, by]}

def shot_RK(t, t0=35.8, t1=41.0):
    return F4.shot_E1(6.2 + (t - t0) * (4.4 / (t1 - t0)))

VIOL5 = None
def shot_ST(t, t0=40.6, t1=46.4):
    """the Galaxy full of quiet points; one gives itself away (rings of signal), then a flash, and it is gone"""
    u = (t - t0) / (t1 - t0)
    k = lerp(0.0098, 0.0125, ease(u)); cx, cy = F4.GC_W[0] + 3000 * ease(u), F4.GC_W[1] + 6000 * ease(u)
    img, lab = F4.galaxy(t, k, cx, cy)
    xs, ys, ph = F4.disc_points(260, 31)
    sx = W / 2 + (xs - cx) * k; sy = H / 2 + (ys - cy) * k
    kk, cx2, cy2 = lerp(0.0098, 0.0125, ease((44.9 - t0) / (t1 - t0))), F4.GC_W[0] + 3000 * ease((44.9 - t0) / (t1 - t0)), F4.GC_W[1] + 6000 * ease((44.9 - t0) / (t1 - t0))
    v = int(np.argmin(np.hypot(W / 2 + (xs - cx2) * kk - 640, H / 2 + (ys - cy2) * kk - 760)))
    for j in range(len(xs)):
        if j == v: continue
        a = (0.5 + 0.5 * math.sin(t * 1.3 + ph[j] * 50)) * 0.75
        NW.glow(img, float(sx[j]), float(sy[j]), 2.4, (1.0, 0.85, 0.6), a)
    vx, vy = float(sx[v]), float(sy[v])
    seen = t - 43.5; hit = t - 44.98
    if hit < 0:
        NW.glow(img, vx, vy, 2.4 + 3 * sm(seen / 0.4) * (seen > 0), (1.0, 0.85, 0.6), 0.8 + 1.8 * sm(seen / 0.4) * (seen > 0))
        if seen > 0:
            segs = []
            for q in range(3):
                dd = seen - q * 0.45
                if dd <= 0: continue
                rr = 20 + dd * 220; al = max(0.0, 1 - dd / 1.6)
                segs.append(([(vx + rr * math.cos(a_), vy + rr * math.sin(a_) * 0.8) for a_ in np.linspace(0, 2 * math.pi, 140)], al))
            MS.draw_lines(img, segs, (0.9, 0.85, 0.7), width=1, k=0.5, blur=2)
    else:
        fl = math.exp(-hit / 0.35)
        NW.glow(img, vx, vy, 8 + 40 * (1 - fl), (1.0, 0.95, 0.9), 6.0 * fl)
        NW.glow(img, vx, vy, 120 * (1 - fl) + 20, (1.0, 0.6, 0.4), 1.2 * fl)
    return F1.tone(img, 1.0), 'disp', {'viol': [vx, vy]}

M13_GAL = (15000.0, -9000.0)        # M13 (l 59°, b +41°, 23 000 ly) seen on the Galaxy's plane — a projection
def shot_GM(t, t0=56.2, t1=59.8):
    u = (t - t0) / (t1 - t0)
    k = lerp(0.0150, 0.0132, ease(u)); cx, cy = 7000.0, -6000.0
    img, lab = F4.galaxy(t, k, cx, cy)
    bx, by = lab['bubble'][:2]
    mx, my = W / 2 + (M13_GAL[0] - cx) * k, H / 2 + (M13_GAL[1] - cy) * k
    m13(img, mx, my, 14, k=1.0)
    a = sm((t - t0 - 0.3) / 0.6)
    MS.draw_lines(img, [([(bx + (mx - bx) * q, by + (my - by) * q) for q in np.linspace(0, 1, 60)], 0.5)], (0.55, 0.82, 1.0), width=1, k=0.5 * a)
    NW.glow(img, bx, by, 6, (0.55, 0.85, 1.0), 1.6)
    return F1.tone(img, 1.0), 'disp', {'sun': [bx, by], 'm13': [mx, my]}

# ------------------------------------------------------------------------------------------------ the Earth
def shot_HK(t, t0=59.5, t1=64.7):
    return F3.shot_E2(22.4 + (t - t0) * (4.6 / (t1 - t0)))

SUN_ATL = nrm(ll(10.0, -35.0))
def shot_AT(t, t0=64.4, t1=69.5):
    """the Atlantic between the Old and the New World (Columbus)"""
    u = ease((t - t0) / (t1 - t0))
    p = ll(26 + 2 * u, -48 + 6 * u) * lerp(2.9, 2.7, u)
    img, cam, _ = F3.earth(t, p, Z * 0.0, Z, 46, SUN_ATL, bg=F3.sky_bg(S3.vec(100, 4), 46, glow=0.24))
    return img, 'lin', {}

def shot_NT(t, t0=69.3, t1=75.7):
    """the night side: a civilisation's lights are hard to hide"""
    u = ease((t - t0) / (t1 - t0))
    p = ll(40 - 3 * u, -100 + 12 * u) * lerp(2.2, 2.5, u)
    img, cam, _ = F3.earth(t, p, Z * 0.0, Z, 50, nrm(ll(-8.0, 80.0)), bg=F3.sky_bg(S3.vec(70, 20), 50, glow=0.24))
    return img, 'lin', {}

SUN_PAC = nrm(ll(8.0, -105.0))
def shot_OC(t, t0=80.8, t1=90.7):
    """the Pacific from orbit: all the oceans — and the one bath we have scooped out of them"""
    u = ease((t - t0) / (t1 - t0))
    p = ll(2 - 6 * u, -160 + 10 * u) * lerp(3.0, 3.6, u)
    img, cam, _ = F3.earth(t, p, Z * 0.0, Z, 46, SUN_PAC, bg=F3.sky_bg(S3.vec(320, -20), 46, glow=0.22))
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ the series, quickly
def shot_RCm(t):          # «Великий фільтр»: Mars
    img = F3.sky_bg(S3.vec(150, 10), 60, glow=0.24)
    u = (t - 90.5) / 1.5
    F3.body(img, 540, 1000, 560 + 40 * u, 'mars', 6, 70 + 8 * u, (-0.8, 0.35, 0.45), gain=1.55, limb=(0.95, 0.62, 0.42))
    return img, 'lin', {}
def shot_RCe(t):          # «Рідкісна Земля»: the Earth from beyond the Moon
    return F4.shot_MO(28.0 + (t - 91.9) * 3.0)
def shot_RCz(t):          # «зоопарк»: the Earth in its glass
    return F4.shot_L(39.0 + (t - 93.5) * 2.0)
def shot_RCf(t):          # «темний ліс»
    img = forest_dolly(2.5 + (t - 94.5) * 0.8, 0.0, t)
    return FG.display(img * 0.85), 'disp', {}

def shot_END(t, t0=95.5):
    return F4.shot_RT(53.3 + (t - t0) * 0.75, 1)

SHOT_FN = {'FO': shot_FO, 'UP': shot_UP, 'SY': shot_SY, 'GR': shot_GR, 'SG': shot_SG, 'RK': shot_RK, 'ST': shot_ST,
           'AR': shot_AR, 'GM': shot_GM, 'HK': shot_HK, 'AT': shot_AT, 'NT': shot_NT, 'FR': shot_FR, 'OC': shot_OC,
           'RCm': shot_RCm, 'RCe': shot_RCe, 'RCz': shot_RCz, 'RCf': shot_RCf, 'END': shot_END}
SHOTS = [('FO', 0.0, 11.1), ('UP', 10.6, 18.7), ('SY', 18.3, 23.2), ('GR', 22.8, 27.8), ('SG', 27.4, 36.1), ('RK', 35.8, 41.0),
         ('ST', 40.6, 46.4), ('AR', 46.0, 56.6), ('GM', 56.2, 59.9), ('HK', 59.5, 64.8), ('AT', 64.4, 69.6), ('NT', 69.3, 75.8),
         ('FR', 75.4, 81.2), ('OC', 80.8, 90.8), ('RCm', 90.5, 92.1), ('RCe', 91.9, 93.8), ('RCz', 93.5, 94.8), ('RCf', 94.5, 95.9),
         ('END', 95.5, DUR + 1)]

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

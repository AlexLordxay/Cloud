# «Рідкісна Земля» (парадокс Фермі, ч. 3) — every frame, made the way the videos before this series were: the Earth from
# the «Магнітні бурі» engine (magnetic_storms/render.py: nuclear_winter's Blue/Black Marble maps, atmosphere, night
# lights, clouds; the magnetosphere), the real sky (ESO/S. Brunier panorama, sky3.py), one big object at a time, the camera
# always moving, shots dissolving. Video time = voice (voice_all.mp3) + 0.3 s.
#   A   0–5.2    the real sky with the known planetary systems (Open Exoplanet Catalogue)
#   W   4.8–8.4  three worlds close up, none like the Earth (illustrations)
#   E1  8.1–18.7 the Earth: we fly in and slowly round it
#   M   18.6–22.6 the sky again, the systems glowing faintly green: simple life may be everywhere
#   E2  22.4–26.9 over the night side towards the sunrise on the limb
#   G   26.5–32.3 the Galaxy (NASA/JPL-Caltech/R. Hurt): the habitable annulus (estimate), supernovae in the middle
#   D   32.0–35.4 the inner Solar System from above: the zone of liquid water (Kasting 1993), not to scale
#   P   35.0–38.3 the Earth with the real plate boundaries (Bird 2003)
#   F   37.9–41.6 the magnetosphere: dipole lines, the bow shock, the solar wind
#   J   41.2–46.5 Jupiter; comets swung away by it
#   H   46.2–62.7 the Earth and the Moon, the axis ~23°; then no Moon: the axis tumbles, ice and drought take turns
#   R   62.4–67.7 the six conditions again, quickly; then the Earth at sunrise
#   K   67.3–81.7 the Earth far away; the real sky: Kepler's field; Jupiter, the comets either way
#   L   81.4–98.5 the Earth at night; a faint glass round it (next: the zoo hypothesis)
#   python3 render.py [workers] [from_s] [to_s]   -> work/fermi3/frames/f_%05d.jpg, work/fermi3/labels.json
import importlib.util, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
MS = _load('ms_render', os.path.join(TOOLS, 'scenes', 'magnetic_storms', 'render.py'))
F1 = _load('fermi1_render', os.path.join(TOOLS, 'scenes', 'fermi', 'render.py'))     # only for the Galaxy picture view
import sky3 as S3

NW, R = MS.NW, MS.R
ll, nrm, sm, lerp = MS.ll, MS.nrm, MS.sm, MS.lerp
WK = os.path.join(TOOLS, 'work', 'fermi3'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 98.5, 1080, 1920
TEX = os.path.abspath(os.path.join(TOOLS, '..', '..', 'planetarium', 'textures'))
Z = np.array([0.0, 0.0, 1.0])

def ease(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)

# ------------------------------------------------------------------------------------------------ small helpers
_T = {}
def tex(name):
    if name not in _T:
        p = os.path.join(TEX, name + '.jpg')
        im = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255.0
        if im.shape[1] > 4096: im = cv2.resize(im, (4096, 2048), interpolation=cv2.INTER_AREA)
        _T[name] = im ** 2.2
    return _T[name]

def sample(T, lon, lat):
    h, w = T.shape[:2]
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * w - 0.5; v = (0.5 - lat / math.pi) * h - 0.5
    return cv2.remap(T, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

def rot(lat0, lon0):
    a, b = math.radians(lat0), math.radians(lon0)
    zc = np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)])
    xc = np.array([-math.sin(b), math.cos(b), 0.0]); yc = np.cross(zc, xc)
    return np.stack([xc, yc, zc], 1)

def body(img, cx, cy, R_, name, lat0, lon0, sun, k=1.0, tint=(1, 1, 1), gain=1.6, emit_night=None, limb=None):
    """a textured, lit sphere (screen centre, radius in px) over img (linear). sun: light direction in screen terms
    (x right, y up, z to the viewer). emit_night: a colour glowing on the night side (a hot world)."""
    if R_ < 1.5 or k <= 0: return
    T = tex(name)
    pad = int(R_ * 0.1) + 3
    x0, x1 = max(0, int(cx - R_) - pad), min(W, int(cx + R_) + pad); y0, y1 = max(0, int(cy - R_) - pad), min(H, int(cy + R_) + pad)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R_; Y = -(yy + 0.5 - cy) / R_; r2 = X * X + Y * Y; r = np.sqrt(r2)
    a = np.clip((1 - r) * R_ + 0.5, 0, 1); Zs = np.sqrt(np.clip(1 - r2, 0, 1))
    M = rot(lat0, lon0)
    bx = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Zs; by = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Zs; bz = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Zs
    lat = np.arcsin(np.clip(bz, -1, 1)); lon = np.arctan2(by, bx)
    alb = sample(T, lon, lat) * np.asarray(tint, np.float32)
    L = np.asarray(sun, float); L = L / np.linalg.norm(L)
    mu = X * L[0] + Y * L[1] + Zs * L[2]
    lit = np.clip(mu * 1.05 + 0.03, 0, 1) ** 0.85 * (0.55 + 0.45 * Zs ** 0.35)       # a little limb darkening
    col = alb * (lit[..., None] * gain)
    if emit_night is not None:
        g = alb.mean(-1, keepdims=True)
        col += (np.clip(-mu * 3 + 0.2, 0, 1)[..., None] * (0.15 + 0.85 * (1 - g / (g.max() + 1e-6)) ** 3)) * np.asarray(emit_night)
    if limb is not None:
        col += ((1 - Zs) ** 3 * np.clip(mu + 0.3, 0, 1))[..., None] * np.asarray(limb) * 0.5
    ins = (r < 1)[..., None]
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - (a * (r < 1) * k)[..., None]) + col * a[..., None] * ins * k
    if limb is not None:
        rim = np.exp(-np.clip(r - 1, 0, None) * 50) * (r >= 0.995) * np.clip(X * L[0] + Y * L[1] + 0.4, 0, 1)
        reg += (rim * 0.35 * k)[..., None] * np.asarray(limb)

def lines(img, segs, col, width=2, k=1.0, blur=0):
    """segs: list of ([(x, y), ...], alpha)"""
    MS.draw_lines(img, segs, col, width=width, k=k, blur=blur)

def keyed(t, keys):
    return MS.keyed(t, keys)

def earth(t, p, g, up, fov, sun, bg=None, **st):
    """an Earth view from the «Магнітні бурі» engine with nuclear_winter's state (snow, crops, …) — linear image, camera"""
    f = nrm(g - p); r = nrm(np.cross(f, up)); u = np.cross(r, f)
    k = (H / 2) / math.tan(math.radians(fov) / 2)
    if bg is None: bg = MS.stars_bg(k=0.6) ** 1.6 * 0.6
    S = dict(MS.ST0); S.update(st)
    img, hit, P = NW.earth(p, f, r, u, k, t, sun, S, [], bg)
    return img, R.Cam(p, g, fov=fov, up=up), (f, r, u, k)

def sky_bg(fwd, fov, up=(0, 0, 1), glow=0.30, stars=1.0):
    return S3.sky(S3.Cam(fwd, up, fov), glow=glow, stars=stars)

def systems_on(img, cam, k=1.0, col=(0.45, 0.85, 1.0), t=0.0, seed_phase=0.0):
    """the known systems as soft points; each point's light is splatted (steady under a moving camera), a slow shimmer"""
    V, n, names = S3.systems()
    x, y, ok = cam.project(V)
    ph = np.arange(len(V)) * 0.618
    b = (0.55 + 0.45 * np.sin(t * 1.6 + ph[ok] * 6.283 + seed_phase)) * (1.5 + 0.4 * np.minimum(n[ok], 4)) ** 2 * math.pi
    lay = S3.splat((x[ok], y[ok], b))
    img += (cv2.GaussianBlur(lay, (0, 0), 1.1) * 0.55 + cv2.GaussianBlur(lay, (0, 0), 6.0) * 0.30)[..., None] * np.asarray(col) * k

# ------------------------------------------------------------------------------------------------ A: the sky of known worlds
def sky_cam_A(t):
    u = ease(t / 5.2)
    f = MS.NW.slerp(S3.vec(96, 2), S3.vec(108, 12), u)
    return S3.Cam(f, (0, 0, 1), lerp(100, 84, u))

def shot_A(t):
    cam = sky_cam_A(t)
    img = S3.sky(cam, glow=0.32)
    systems_on(img, cam, k=sm((t + 0.4) / 1.2), t=t)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ W: three worlds
WORLDS = [  # (texture, tint, night glow, limb colour, label)
    ('jupiter', (1.25, 0.72, 0.48), (0.9, 0.22, 0.05), (1.0, 0.55, 0.3), 'гарячий гігант'),
    ('europa', (0.92, 0.98, 1.08), None, (0.7, 0.85, 1.0), 'крижаний світ'),
    ('mercury', (0.75, 0.62, 0.52), (1.0, 0.35, 0.08), None, 'розпечена скеля'),
]
W_T = [4.9, 6.05, 7.05]
W_LEN = [1.15, 1.0, 1.05]
def shot_W(t):
    """one sky; each world comes out of the dark and goes back before the next (no double exposure)"""
    u_all = (t - 4.8) / 3.6
    img = sky_bg(S3.vec(70 + 8 * u_all, 4 + 3 * u_all), 60)
    lab = {}
    for j in range(3):
        a = W_T[j]; b = a + W_LEN[j]
        wk = sm((t - a) / 0.28) * (1 - sm((t - (b - 0.28)) / 0.28))
        if wk <= 0: continue
        name, tint, glow_c, limb, label = WORLDS[j]
        u = (t - a) / W_LEN[j]
        R_ = 760 + 70 * u
        cx, cy = (300 + 50 * u, 780 - 40 * u, 980 - 50 * u)[j], (1380, 1300, 1420)[j]
        sun = [(-0.65, 0.55, 0.5), (0.7, 0.45, 0.55), (-0.3, 0.75, 0.6)][j]
        body(img, cx, cy, R_, name, 10 - 6 * j, 30 + 20 * u + 90 * j, sun, k=wk, tint=tint, gain=1.5, emit_night=glow_c, limb=limb)
        lab['world'] = [j, float(wk)]
    return img, 'lin', lab

# ------------------------------------------------------------------------------------------------ E1, E2: the Earth
SUN_E = ll(8.0, -55.0)                         # evening over Europe: the terminator crosses Ukraine
def shot_E1(t):
    keys = [(8.1, ll(18, 38) * 18.0, Z * 0.0, Z, 38), (11.2, ll(26, 26) * 5.4, Z * 0.30, Z, 40),
            (18.8, ll(32, 14) * 4.6, Z * 0.30, Z, 40)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_E)
    return img, 'lin', {}

def shot_M(t):
    u = (t - 18.6) / 4.0
    f = MS.NW.slerp(S3.vec(262, -28), S3.vec(254, -22), ease(u))
    cam = S3.Cam(f, (0, 0, 1), lerp(88, 80, u))
    img = S3.sky(cam, glow=0.34)
    # an illustration: faint green glints scattered where the stars are — simple life may be everywhere
    V, br, col = S3.stars_dirs()
    sel = np.arange(0, len(V), 23)
    x, y, ok = cam.project(V[sel])
    ph = sel * 0.37
    ka = sm((t - 18.9) / 1.2) * (1 - sm((t - 22.2) / 0.6))
    bb = np.maximum(0.0, np.sin(t * 1.3 + ph[ok])) ** 2 * 7.0
    lay = S3.splat((x[ok], y[ok], bb))
    img += (cv2.GaussianBlur(lay, (0, 0), 1.0) * 1.0 + cv2.GaussianBlur(lay, (0, 0), 5.0) * 0.6)[..., None] * np.array([0.3, 1.0, 0.5]) * ka
    return img, 'lin', {}

SUN_RISE = ll(8.0, 118.0)
def shot_E2(t):
    keys = [(22.4, ll(42, -12) * 1.42, ll(50, 48) * 0.92, Z, 58), (27.0, ll(45, 6) * 1.34, ll(52, 62) * 0.92, Z, 56)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_RISE)
    x, y, z = cam.proj(np.array([p + SUN_RISE * 60]))
    k = sm((t - 23.6) / 2.4)
    if z[0] > 0 and k > 0:
        NW.glow(img, float(x[0]), float(y[0]), 40 + 90 * k, (1.0, 0.85, 0.6), 1.6 * k)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ G: the Galaxy
GC_W = (0.0, -26000.0)
def shot_G(t):
    u = (t - 26.5) / 5.8
    k = lerp(0.0098, 0.0110, ease(u)); cx, cy = 0.0, -22500.0
    img, lab = F1.space_view(t, k, cx, cy, 100, 0.0, gal_alpha=0.85)
    img *= 0.9
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wx = (xx - W / 2) / k + cx; wy = (yy - H / 2) / k + cy
    d = np.hypot(wx - GC_W[0], wy - GC_W[1])
    za = sm((t - 27.4) / 1.0)
    band = np.clip((d - 22800) / 1500, 0, 1) * np.clip((29400 - d) / 1500, 0, 1)
    img += (band * 0.05 * za)[..., None] * np.array([0.35, 1.0, 0.5])
    da = sm((t - 28.6) / 1.0)
    rng = np.random.default_rng(77)
    for j in range(36):
        t0 = 28.5 + rng.uniform(0, 4.0); rr = rng.uniform(0, 1) ** 1.5 * 13000; a = rng.uniform(0, 2 * math.pi)
        dt = t - t0
        if 0 < dt < 1.0:
            sx = W / 2 + (GC_W[0] + rr * math.cos(a) - cx) * k; sy = H / 2 + (GC_W[1] + rr * math.sin(a) * 0.8 - cy) * k
            NW.glow(img, sx, sy, 3 + dt * 16, (1.0, 0.85, 0.7), (1 - dt) * 1.2 * da)
    bx, by = lab['bubble'][:2]
    NW.glow(img, bx, by, 6, (0.5, 0.85, 1.0), 1.2)
    return F1.tone(img, 1.0), 'disp', {'sun': [bx, by]}

# ------------------------------------------------------------------------------------------------ D: liquid water
def sun_disk(img, cx, cy, R_, t):
    T = tex('sun')
    x0, x1 = max(0, int(cx - R_ * 5)), min(W, int(cx + R_ * 5)); y0, y1 = max(0, int(cy - R_ * 5)), min(H, int(cy + R_ * 5))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R_; Y = -(yy + 0.5 - cy) / R_; r = np.sqrt(X * X + Y * Y)
    Zs = np.sqrt(np.clip(1 - r * r, 0, 1))
    lon = np.arctan2(X, np.maximum(Zs, 1e-3)) + t * 0.02; lat = np.arcsin(np.clip(Y, -1, 1))
    g = sample(T, lon, lat).mean(-1); g = g / (g.mean() + 1e-6)
    a = np.clip((1 - r) * R_ + 0.5, 0, 1)
    col = ((0.6 + 0.4 * g) * (0.45 + 0.55 * Zs ** 0.5))[..., None] * np.array([1.0, 0.72, 0.38]) * 4.0
    out = np.clip(r - 1, 0, None)
    cor = (np.exp(-out / 0.10) * 1.2 + np.exp(-out / 0.6) * 0.25) * np.clip((5 - r) / 2, 0, 1)
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - a[..., None]) + col * a[..., None] + (cor * (r >= 0.98))[..., None] * np.array([1.0, 0.7, 0.4])

def shot_D(t):
    u = (t - 32.0) / 3.4
    img = sky_bg(S3.vec(200, 60), 70, glow=0.22)
    sc = lerp(305, 335, ease(u)); cx, cy, sq = 540, 960, 0.5
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - cx, (yy - cy) / sq) / sc
    za = sm((t - 32.4) / 0.7)
    band = np.clip((d - 0.95) / 0.05, 0, 1) * np.clip((1.37 - d) / 0.05, 0, 1)
    img += (band * 0.045 * za)[..., None] * np.array([0.25, 0.9, 0.45])
    segs = []
    for a_au in (0.723, 1.0, 1.524):
        ang = np.linspace(0, 2 * math.pi, 241)
        segs.append(([(cx + a_au * sc * math.cos(q), cy + a_au * sc * sq * math.sin(q)) for q in ang], 0.35))
    lines(img, segs, (0.55, 0.6, 0.75), width=1, k=0.6)
    lab = {}
    plan = [('venus_atmosphere', 0.723, 30, 1.6, -0.094, 'venus'), ('earth_day', 1.0, 34, 1.0, -0.451, 'earth'), ('mars', 1.524, 23, 0.53, -1.17, 'mars')]
    behind, front = [], []
    for name, a_au, R_, w, ph, key in plan:
        ang = ph + t * 0.06 * w
        px, py = cx + a_au * sc * math.cos(ang), cy + a_au * sc * sq * math.sin(ang)
        (front if math.sin(ang) > 0 else behind).append((name, px, py, R_, key))
        lab[key] = [px, py, R_]
    for grp in (behind, None, front):
        if grp is None: sun_disk(img, cx, cy, 55, t); continue
        for name, px, py, R_, key in grp:
            body(img, px, py, R_, name, 10, t * 12, ((cx - px), -(cy - py), 50.0), gain=1.6,
                 limb=(0.4, 0.6, 1.0) if key == 'earth' else ((1.0, 0.85, 0.6) if key == 'venus' else None))
    lab['zone'] = [za]
    return img, 'lin', lab

# ------------------------------------------------------------------------------------------------ P: plates
def plates():
    if 'plates' not in _T:
        gj = json.load(open(os.path.join(HERE, 'assets', 'PB2002_boundaries.json')))
        out = []
        for f in gj['features']:
            g = f['geometry']
            for p_ in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]):
                a = np.array(p_, float)
                out.append(np.array([ll(la, lo) for lo, la in a]) * 1.003)
        _T['plates'] = out
    return _T['plates']

def shot_P(t):
    keys = [(35.0, ll(8, -38) * 4.0, Z * 0.0, Z, 44), (38.4, ll(14, -14) * 3.8, Z * 0.0, Z, 44)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, ll(12, -30))
    pa = sm((t - 35.4) / 0.9)
    if pa > 0:
        segs = []
        for P in plates():
            MS.polyline(img, cam, p, P, None, a=1.0, layer=segs)
        lines(img, segs, (1.0, 0.45, 0.14), width=2, k=1.4 * pa * (0.85 + 0.15 * math.sin(t * 3)), blur=3)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ F: the magnetic field
def shot_F(t):
    s = MS.SUN; m = MS.MAG; side = nrm(np.cross(s, m))
    keys = [(37.9, (s * 0.35 + side * 0.95) * 17 + m * 2.0, s * 2.0 + m * 0.5, m, 50),
            (41.7, (s * 0.55 + side * 0.85) * 15 + m * 2.8, s * 1.5 + m * 0.6, m, 48)]
    p, g, up, fov = keyed(t, keys)
    A = MS.oval(th0=21, kg=0.9, kr=0.25)
    img, cam, _ = MS.earth_view(t, p, g, up, fov, MS.SUN, A, star_pan=(t * 2, t), step=2)
    M = dict(sun=s, mag=m, comp=0.25, tail=0.9, r0=8, rbs=11, lines_a=sm((t - 38.1) / 0.8) * 0.9,
             bow_a=sm((t - 38.4) / 0.8) * 0.6, wind_a=sm((t - 38.2) / 0.8), wind_speed=9, capture=0.4)
    MS.magnetosphere(img, cam, p, t, M)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ J: Jupiter and comets
JX, JY, JR = 760, 1050, 520
def comet_paths(variant='out'):
    key = 'comets_' + variant
    if key not in _T:
        GM = 1.2e8
        out = []
        if variant == 'out':
            starts = ((-120, 240, JY - 700), (-150, 1650, JY + 720), (-160, 520, JY - 640), (-100, 1880, JY + 800), (-140, 60, JY - 800))
            jx, jy, jr = JX, JY, JR
        else:
            jx, jy, jr = 640, 980, 260
            starts = ((-150, 300, 980 - 420), (-160, 1700, 980 + 380))
            GM = 4.0e7
        for (sx, sy, ty) in starts:
            p_ = np.array([sx, sy], float); d0 = np.array([jx, ty]) - p_; v = d0 / np.linalg.norm(d0) * 650; pts = []
            for i in range(2400):
                d = np.array([jx, jy]) - p_; r = np.linalg.norm(d)
                if r < jr * 1.05: break
                v += GM * d / r ** 3 * 0.004; p_ = p_ + v * 0.004
                if i % 2 == 0: pts.append(p_.copy())
            out.append(np.array(pts))
        _T[key] = out
    return _T[key]

def comet(img, pts, i, k=1.0, col=(0.8, 0.92, 1.0)):
    i = int(min(i, len(pts) - 1))
    if i < 3: return
    j0 = max(0, i - 80)
    seg = [(float(pts[j, 0]), float(pts[j, 1])) for j in range(j0, i + 1)]
    # a fading trail: drawn in pieces, fainter further back
    for q in range(4):
        a_, b_ = int(len(seg) * q / 4), int(len(seg) * (q + 1) / 4) + 1
        lines(img, [(seg[a_:b_], 0.3 + 0.55 * q)], col, width=2, k=k * 1.6, blur=3)
    hx, hy = seg[-1]
    NW.glow(img, hx, hy, 9, col, 2.5 * k); NW.glow(img, hx, hy, 2.6, (1, 1, 1), 4.0 * k)
    # the ion tail: straight away from the Sun (the Sun far to the left)
    lines(img, [([(hx, hy), (hx + 90, hy - 8)], 0.35)], (0.55, 0.75, 1.0), width=1, k=k, blur=3)

def shot_J(t):
    img = sky_bg(S3.vec(95, 15), 60, glow=0.26)
    body(img, JX, JY, JR, 'jupiter', 4, (t - 41) * 6, (-0.85, 0.3, 0.45), gain=1.5, limb=(0.6, 0.55, 0.45))
    for j, pts in enumerate(comet_paths('out')):
        t0 = 41.6 + j * 0.62
        if t > t0: comet(img, pts, (t - t0) * 140)
    return img, 'lin', {'jup': [JX, JY, JR]}

# ------------------------------------------------------------------------------------------------ H: the Moon and the axis
TILT = [(53.9, 23.4), (55.0, 41), (56.0, 14), (57.2, 63), (58.3, 80), (59.3, 36), (60.3, 6), (61.3, 57), (62.7, 33)]
def tilt(t):
    if t < 53.9: return 23.4 + 0.8 * math.sin(t * 1.1)
    for (t0, v0), (t1, v1) in zip(TILT, TILT[1:]):
        if t <= t1: return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return TILT[-1][1]

def climate(t):
    env = sm((t - 59.8) / 0.6)
    c = math.sin((t - 59.8) * 2.3)
    return max(0.0, c) * env, max(0.0, -c) * env

def climate_overlay(img, p, f, r, u, k, sun, ice, heat):
    """ice caps creeping towards the equator (ice 0..1), or a hot dry look (heat 0..1), on the Earth's disc"""
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    X = (xs + 0.5 - W / 2) / k; Y = -(ys + 0.5 - H / 2) / k
    d = f[None, None] + X[..., None] * r + Y[..., None] * u
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    b = d @ p; c = p @ p - 1; disc = b * b - c
    hit = disc > 0
    tt = -b - np.sqrt(np.maximum(disc, 0))
    P = p + tt[..., None] * d
    lat = np.degrees(np.arcsin(np.clip(P[..., 2], -1, 1)))
    lit = np.clip(P @ sun, 0, 1) ** 0.8
    if ice > 0:
        edge = 90 - 58 * ice
        wob = 4 * np.sin(np.radians(np.degrees(np.arctan2(P[..., 1], P[..., 0])) * 5))
        m = np.clip((np.abs(lat) + wob - edge) / 5, 0, 1) * hit
        icec = np.array([0.95, 1.0, 1.08]) * (0.08 + 1.25 * lit[..., None])
        img[:] = img * (1 - m[..., None] * 0.9) + icec * m[..., None] * 0.9
    if heat > 0:
        m = hit * heat
        g = img.mean(-1, keepdims=True)
        warm = g * np.array([1.35, 1.0, 0.62])
        img[:] = img * (1 - m[..., None] * 0.55) + warm * m[..., None] * 0.55

def shot_H(t):
    lon_c = -5 + (t - 46.2) * 3.0
    th = math.radians(tilt(t))
    p = ll(16, lon_c) * 6.4
    f = nrm(-p); rr = nrm(np.cross(f, Z))
    up = Z * math.cos(th) + rr * math.sin(th)              # the camera rolls: the axis leans by th in the picture
    sun = nrm(-np.cross(f, Z) * 0.85 - f * 0.45 + Z * 0.0)   # light from the left, a little from the front
    ice, heat = climate(t)
    bg = sky_bg(S3.vec(250, -20), 46, glow=0.26)
    img, cam, (f_, r_, u_, k_) = earth(t, p, Z * 0.0, up, 46, sun, bg=bg, crops=heat, lights_out=0.0)
    if ice > 0 or heat > 0: climate_overlay(img, p, f_, r_, u_, k_, sun, ice, heat)
    # the axis through the poles, and a dashed vertical for reference
    ax = np.array([Z * s_ for s_ in np.linspace(-1.42, 1.42, 90)])
    segs = []
    MS.polyline(img, cam, p, ax, None, a=1.0, layer=segs)
    lines(img, segs, (1.0, 0.85, 0.55), width=2, k=1.2, blur=2)
    cx, cy = W / 2, H / 2
    dash = []
    for s_ in np.arange(-720, 720, 30):
        if abs(s_) > 470: dash.append(([(cx, cy + s_), (cx, cy + s_ + 14)], 0.5))
    lines(img, dash, (0.75, 0.8, 0.9), width=1, k=0.7)
    lab = {'tilt': [math.degrees(th)], 'clim': [ice, heat]}
    # the Moon: a sprite on a tilted orbit round the picture's centre, hidden behind the Earth on the far side
    mk = 1 - sm((t - 53.9) / 1.0)
    if mk > 0:
        ang = (t - 46.2) * 0.10 + 0.05
        mx, my = cx + 500 * math.cos(ang), cy + 200 * math.sin(ang)
        Rm = 70 * (1 + 0.08 * math.sin(ang))
        earth_r = cam.k * math.tan(math.asin(1 / 6.4))
        if not (math.sin(ang) < 0 and math.hypot(mx - cx, my - cy) < earth_r + Rm):
            body(img, mx, my, Rm, 'moon', 0, 0, (-0.85, 0.1, 0.5), k=mk, gain=1.7)
        lab['moon'] = [mx, my, Rm, mk]
    return img, 'lin', lab

# ------------------------------------------------------------------------------------------------ R: all of them again
RECAP = [('P', 37.0), ('H', 50.0), ('J', 44.0), ('F', 40.0), ('D', 34.0), ('G', 29.5)]
def recap_frame(j):
    key = ('recap', j)
    if key not in _T:
        name, ts = RECAP[j]
        img, kind, _ = SHOT_FN[name](ts)
        _T[key] = img if kind == 'disp' else post(img)
    return _T[key]

def shot_R(t):
    if t < 65.35:
        u = (t - 62.45) / 0.48
        j = max(0, min(5, int(u)))
        z = 1.0 + 0.06 * (u - j)
        im = recap_frame(j)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        im = cv2.warpAffine(im.astype(np.float32), M, (W, H), borderMode=cv2.BORDER_REFLECT)
        if j < 5 and u - j > 0.5:                               # a soft dissolve into the next (half of each slot)
            nx = cv2.warpAffine(recap_frame(j + 1).astype(np.float32), cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.0), (W, H))
            w = sm((u - j - 0.5) / 0.5); im = im * (1 - w) + nx * w
        return im, 'disp', {}
    keys = [(65.2, ll(40, 0) * 1.5, ll(48, 55) * 0.92, Z, 58), (67.8, ll(43, 12) * 1.42, ll(50, 66) * 0.92, Z, 56)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_RISE)
    x, y, z = cam.proj(np.array([p + SUN_RISE * 60]))
    k = sm((t - 65.5) / 1.2)
    if z[0] > 0 and k > 0: NW.glow(img, float(x[0]), float(y[0]), 60 + 70 * k, (1.0, 0.85, 0.6), 2.0 * k)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ K: the objection
KEPLER = S3.vec(290.67, 44.5)
def shot_K(t):
    if t < 69.7:
        keys = [(67.3, ll(30, 20) * 9.0, Z * 0.0, Z, 40), (69.8, ll(32, 24) * 26.0, Z * 0.0, Z, 36)]
        p, g, up, fov = keyed(t, keys)
        img, cam, _ = earth(t, p, g, up, fov, SUN_E)
        return img, 'lin', {}
    if t < 78.4:
        u = ease((t - 69.7) / 6.5)
        f = MS.NW.slerp(S3.vec(300, 22), KEPLER, u)
        cam = S3.Cam(f, (0, 0, 1), lerp(95, 42, u))
        img = S3.sky(cam, glow=0.32)
        systems_on(img, cam, k=1.0, t=t)
        return img, 'lin', {'kepler': [float(sm((t - 74.0) / 0.8))]}
    img = sky_bg(S3.vec(60, 12), 55, glow=0.26)
    body(img, 640, 980, 260, 'jupiter', 4, t * 6, (-0.85, 0.3, 0.45), gain=1.5, limb=(0.6, 0.55, 0.45))
    for j, pts in enumerate(comet_paths('in')):
        t0 = 78.5 + j * 0.45
        if t > t0: comet(img, pts, (t - t0) * 150, col=(0.8, 0.92, 1.0) if j == 0 else (1.0, 0.7, 0.55))
    return img, 'lin', {'jup2': [640, 980, 260]}

# ------------------------------------------------------------------------------------------------ L: us
SUN_NIGHT = ll(-6.0, -115.0)
def shot_L(t):
    keys = [(81.4, ll(36, 18) * 3.9, Z * 0.0, Z, 44), (98.5, ll(40, 42) * 3.5, Z * 0.0, Z, 44)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_NIGHT)
    ga = sm((t - 88.0) / 2.5)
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
    return img, 'lin', {}

def post(img):
    """the «Магнітні бурі» finish without its horizontal lens streak: a soft bloom (three sizes), a vignette, the tone curve"""
    from scipy.ndimage import gaussian_filter
    img = np.nan_to_num(img, nan=0.0, posinf=12.0, neginf=0.0)
    bright = np.clip(img - 1.1, 0, 12).astype(np.float32)
    if bright.max() > 0:
        small = bright.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
        acc = np.zeros_like(small)
        for r_, k_ in ((1.5, 0.8), (6, 0.5), (20, 0.35)):
            acc += gaussian_filter(small, (r_, r_, 0)) * k_
        img = img + np.repeat(np.repeat(acc, 4, 0), 4, 1)
    yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - 0.35 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    return NW.tonemap(img * vig[..., None])

SHOT_FN = {'A': shot_A, 'W': shot_W, 'E1': shot_E1, 'M': shot_M, 'E2': shot_E2, 'G': shot_G, 'D': shot_D, 'P': shot_P,
           'F': shot_F, 'J': shot_J, 'H': shot_H, 'R': shot_R, 'K': shot_K, 'L': shot_L}
SHOTS = [('A', 0.0, 5.2), ('W', 4.8, 8.3), ('E1', 8.1, 18.9), ('M', 18.6, 22.7), ('E2', 22.4, 26.9), ('G', 26.5, 32.3),
         ('D', 32.0, 35.4), ('P', 35.0, 38.4), ('F', 37.9, 41.7), ('J', 41.2, 46.5), ('H', 46.2, 62.8), ('R', 62.4, 67.8),
         ('K', 67.3, 81.8), ('L', 81.4, DUR + 1)]

def render_disp(name, t):
    img, kind, lab = SHOT_FN[name](t)
    return (img if kind == 'disp' else post(img)), lab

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

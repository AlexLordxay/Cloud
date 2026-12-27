# «Твій політ до народження» — космос навколо кулі й складання кадрів. З videos/tools:
#   python3 film.py env                    карти відблисків для сцен
#   python3 film.py test t1 t2 …           пробні кадри (без кулі, якщо її ще не пораховано) -> work/birthvideo/test
#   python3 film.py range t0 t1            кадри -> work/birthvideo/frames
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, math, json, numpy as np, cv2, astronomy as A, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', '..'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import rig as G, eng as E, nycomp as C, saturn as SA, aurora as AU, nycam as N, village_xy, maternity_xy as MX
from rig import sm, ease, nrm, spline
sp = importlib.util.spec_from_file_location('r26', os.path.join(HERE, '..', 'year2026', 'render.py')); R26 = importlib.util.module_from_spec(sp); sp.loader.exec_module(R26)
WK = 'work/birthvideo'; F3 = np.float32; X_ = {}; LAB = {}; CFG = G.CFG; T0 = A.Time.Make(*CFG['utc']); vec = lambda v: np.array([v.x, v.y, v.z]); CA = np.ascontiguousarray
def memo(k, f):
    if k not in X_: X_[k] = f()
    return X_[k]
def lp(a, b, u): return a + (b - a) * u
def rigcam(): p = math.radians(G.PITCH); return E.cam_dir((0, 0, 0), (0, math.cos(p), math.sin(p)), (0, 0, 1), G.FOV)
def load(p):
    import OpenEXR
    ch = OpenEXR.File(p, separate_channels=True).channels(); a = np.stack([np.asarray(ch[k].pixels, F3) for k in 'RGBA'], -1); a[..., :3] = np.clip(np.nan_to_num(a[..., :3]), 0, 14); a[..., 3] = np.clip(np.nan_to_num(a[..., 3]), 0, 1); return a if a.shape[:2] == (E.H, E.W) else np.maximum(cv2.resize(a, (E.W, E.H), interpolation=cv2.INTER_CUBIC), 0)
FLAT = CA(np.tile(F3([0, 0, 1]), (4, 4, 1)))
def fbm_map(h, w, sd, oct_, ax=1.0):
    r = np.random.default_rng(sd); a = np.zeros((h, w), F3)
    for k in oct_: n = 2 ** k; q = r.standard_normal((n + 1, max(2, int(2 * n * ax)) + 0)).astype(F3); q = np.concatenate([q, q[:, :1]], 1); a += cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC) * .72 ** (k - oct_[0])
    return a / a.std()
def tex(name):
    """карта планети з дрібними деталями, щоб зблизька не розмивалася"""
    def f():
        a = cv2.imread(os.path.join(SA.TX, name + '.jpg'))[..., ::-1].astype(F3) / 255; h, w = 4096, 8192; a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1); g = dict(jupiter=2.7, neptune=1.9, mars=2.0, io=2.2, europa=2.2, triton=2.0).get(name, 2.2); lat = np.linspace(1, -1, h, dtype=F3)[:, None]
        if name == 'neptune': b = fbm_map(h, w, 3, range(5, 11), .14); s = fbm_map(h, w, 9, range(4, 11), .10); cl = np.clip((s - 1.35) / 1.4, 0, 1) ** 1.3 * np.exp(-((np.abs(lat) - .42) / .22) ** 2); a = a * (1 + .055 * b)[..., None]; a = a ** g; a += (cl * .55)[..., None] * F3((.75, .88, 1)); return CA(a.clip(0, 1.2))
        if name == 'jupiter': b = fbm_map(h, w, 5, range(6, 12), .22); a = a * (1 + .060 * b)[..., None]
        if name == 'mars': b = fbm_map(h, w, 7, range(7, 12)); a = a * (1 + .075 * b)[..., None]; a = a * .80 + a.mean(2, keepdims=True) * .20 * F3((1.12, 1.0, .88))
        if name in ('io', 'europa', 'triton'): a = a * (1 + .06 * fbm_map(h, w, 8, range(7, 12)))[..., None]
        return CA(a.clip(0, 1) ** g)
    return memo('tx_' + name, f)
def rays(c): W, H = E.W, E.H; yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; d = c[1].astype(F3) + X[..., None] * c[2].astype(F3) + Y[..., None] * c[3].astype(F3); return d / np.linalg.norm(d, axis=-1, keepdims=True)
def planet(img, c, P, R, sun, name, axis=(0, 0, 1), spin=0.0, gain=1.3, atm=None, nor=None, rel=1.0, e=None, shine=0.0, limb=.55):
    P = np.asarray(P, float); z = nrm(axis); x = nrm(np.cross(z, (.31, .9, .1))); Q = E.rz(-spin) @ np.stack([x, np.cross(z, x), z]); b4 = img.copy(); R26.k_moon(img, *[CA(np.asarray(v, float)) for v in (c[0] - P, c[1], c[2], c[3])], c[4], float(R), CA(Q), tex(name) if isinstance(name, str) else name, FLAT if nor is None else nor, CA(nrm(sun)), CA(nrm(e) if e is not None else np.zeros(3)), gain, shine, rel); D = rays(c); tp = D @ (P - c[0]).astype(F3); b = np.sqrt(np.maximum((P - c[0]) @ (P - c[0]) - tp * tp, 0)) / R; on = (tp > 0); n = (D * tp[..., None] - (P - c[0]).astype(F3)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; lit = np.clip(n @ nrm(sun).astype(F3) * 1.1 + .22, 0, 1)
    mu = np.sqrt(np.clip(1 - b * b, 0, 1)); k = np.where(on & (b < 1), limb + (1 - limb) * np.minimum(1, mu * 1.5) ** .8, 1)[..., None]; dif = img - b4; img[:] = np.where((on & (b < .9995))[..., None], img * k, img)
    if atm: col, Hs, g1, g2 = atm; img += (np.where(on, np.where(b >= 1, np.exp(-(b - 1) / Hs) * g1, np.exp(-(1 - b) / (Hs * 5)) * g2), 0) * lit)[..., None].astype(F3) * F3(col)
    return img
# ---------------------------------------------------------------- спільний космос
def sky(img, c, t, gain=1.0, band=1.7):
    """справжнє зоряне небо, що повільно повертається"""
    a = .012 * t; R = E.rz(2.05 + a) @ N_rotx(1.02) @ E.rz(-.35); E.sky(img, tuple(R @ np.asarray(v) for v in c[:4]) + (c[4],), gain=gain, band=band); img *= F3((.88, .96, 1.20)); return img
def N_rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def dust(img, c, t, g=1.0, n=520, sp_=2.1):
    """космічний пил летить повз — відчуття швидкості"""
    r = np.random.default_rng(77); B = np.array([26., 46., 30.]); p0 = r.uniform(0, 1, (n, 3)) * B; _, d = G.orb(t); q = np.array([memo('dq%d' % int(k), lambda k=k: G.orb(k / 30)[1]) for k in range(0)]) if 0 else None; v = d * G.SPEED * sp_; p = (p0 + v * t) % B - np.array([13, -1.5, 15]); a = p; b = p - v * .034; k = c[4]; pr = lambda X: np.stack([E.W / 2 + k * (X @ c[2]) / (X @ c[1]), E.H / 2 - k * (X @ c[3]) / (X @ c[1])], 1); ok = ((a @ c[1]) > .8) & ((b @ c[1]) > .8); a, b = a[ok], b[ok]; z = a @ c[1]; A2, B2 = pr(a), pr(b); s = np.abs(A2 - B2).max(1) < 900; w = np.clip(z / 3, 0, 1) * np.clip((46 - z) / 14, 0, 1) * r.uniform(.25, 1, n)[ok] * g
    E.k_lines(img, CA(A2[s]), CA(B2[s]), np.clip(11 / z[s], .6, 2.6), .42 * w[s], .10 * w[s], CA((F3((.80, .88, 1)) * np.ones((s.sum(), 1))).astype(float)))
def bg_hook(c, t): return sky(np.zeros((E.H, E.W, 3), F3), c, t, 1.25, 2.1)
def drift(t, t0, P, V): return np.array(P, float) + np.array(V, float) * (t - t0)
def bg_neptune(c, t):
    img = sky(np.zeros((E.H, E.W, 3), F3), c, t, .8, 1.4); u = t - 15.9; P = drift(u, 0, (-.62, 2.95, .42), (.21, .30, .10)); sun = nrm((.75, -.95, .42)); planet(img, c, P, 1.0, sun, 'neptune', (.42, -.25, .87), .6 + .05 * u, 1.35, ((.22, .48, 1.0), .011, .85, .30), limb=.42)
    Q = P + np.array([1.55, .9, .62]) + np.array([-.05, 0, .01]) * u; planet(img, c, Q, .085, sun, 'triton', (0, .2, 1), .3, 1.2); return img
SUN_S = nrm((.93, .02, .27))
def bg_saturn(c, t):
    if not hasattr(SA.saturn, 'b'):
        b = cv2.imread(SA.TX + '/saturn.jpg')[..., ::-1].astype(F3) / 255; SA.saturn.b = CA((b * (1 + .035 * fbm_map(*b.shape[:2], 4, range(6, 11), .12))[..., None]).clip(0, 1) ** 2.4); r = cv2.imread(SA.TX + '/saturn_ring.png', -1).astype(F3) / 255; r = r[16]; n = 16384; x = (np.arange(n) + .5) / n * len(r) - .5; R = np.stack([np.interp(x, np.arange(len(r)), r[:, k]) for k in range(4)], 1); g = np.random.default_rng(2); z = sum(np.interp(np.arange(n), np.linspace(0, n, m), g.normal(0, 1, m)) * w for m, w in ((400, .5), (1100, .7), (3000, .8))); R[:, 3] = np.clip(R[:, 3] * 1.75 * (1 + .10 * z), 0, .985); R[:, :3] *= .85 * (1 + .10 * z)[:, None]; SA.saturn.r = R.astype(F3)
    img = sky(np.zeros((E.H, E.W, 3), F3), c, t, .7, 1.2); u = t - 21.6; ac, aa = SA.saturn(np.zeros_like(img), c, np.array([-.66 + .035 * u, 2.05 + .055 * u, -.055]), 1.0, nrm((.004, 0, 1.0)), SUN_S, 14 + 1.1 * u); ac, aa = np.nan_to_num(ac, nan=0, posinf=0, neginf=0), np.nan_to_num(aa); return img * (1 - aa) + ac * F3((.66, .60, .50))
def bg_jupiter(c, t):
    img = sky(np.zeros((E.H, E.W, 3), F3), c, t, .8, 1.3); u = t - 27.7; P = drift(u, 0, (-.30, 1.86, .72), (.085, .13, .035)); sun = nrm((-.80, -.95, .10)); planet(img, c, P, 1.0, sun, 'jupiter', (.16, -.10, 1), 3.05 - .055 * u, 1.18, ((1.0, .72, .46), .006, .35, .10), limb=.40)
    Q = np.array([.62 + .10 * u, 1.35 + .02 * u, -.30 + .012 * u]); planet(img, c, Q, .052, sun, 'io', (0, .1, 1), 1.0 + .1 * u, 1.35); return img
def bg_mars(c, t):
    img = sky(np.zeros((E.H, E.W, 3), F3), c, t, .9, 1.6); u = t - 32.8; P = drift(u, 0, (-.62, 1.22, -.92), (.020, .035, -.012)); sun = nrm((.95, .25, .30)); nm = memo('mn', lambda: CA(cv2.imread(os.path.join(SA.TX, 'mars_normal.jpg'))[..., ::-1].astype(F3) / 127.5 - 1)); planet(img, c, P, 1.0, sun, 'mars', nrm((.55, .35, .76)), 1.55 + .055 * u, 1.05, ((1.0, .62, .42), .010, .55, .16), nm, 2.3, limb=.62); return img
SUN_M = nrm((-.90, .28, .31))
def bg_moon(c, t):
    img = sky(np.zeros((E.H, E.W, 3), F3), c, t, .9, 1.7); u = t - 37.7; TM = T0; g = math.radians(A.SiderealTime(TM) * 15); P = np.array([-1.45 + .20 * u, 9.0, 1.75 - .05 * u]); R = 1.02; sc = E.RE / R; f = nrm(P); sun_e = E.rz(-g) @ nrm(vec(A.GeoVector(A.Body.Sun, TM, True)))      # Земля серпиком: Сонце з того ж боку, що й для кратерів
    tgt = E.rz(-g) @ nrm(vec(A.GeoVector(A.Body.Moon, TM, True))); a0 = -f; b0 = nrm(np.cross(np.cross(a0, SUN_M), a0)); a1 = tgt; b1 = nrm(np.cross(np.cross(a1, sun_e), a1)); M = np.stack([a1, b1, np.cross(a1, b1)], 1) @ np.stack([a0, b0, np.cross(a0, b0)], 0); o = -(M @ P) * sc; c2 = (o, M @ c[1], M @ c[2], M @ c[3], c[4]); ea = np.zeros_like(img); D = rays(c); tp = D @ P.astype(F3); hit = (np.sqrt(np.maximum(P @ P - tp * tp, 0)) / R); E.earth(ea, c2, np.zeros(3), 0.0, M @ SUN_M, night_k=5.0, expo=.40, cloud_k=.9, glow_k=.8, ml=.004, det=.4); m = np.clip((1.0 - hit) * 220 + .5, 0, 1)[..., None]; hz = np.where(hit > 1, np.exp(-(hit - 1) / .02), 0) * np.clip(((D * tp[..., None] - P.astype(F3)) @ SUN_M.astype(F3)) / R + .3, 0, 1); return img * (1 - m) + ea + (hz * .5)[..., None] * F3((.18, .45, 1.0))
def earth_cam(t):
    u = ease((t - 39.6) / 8.2); la, lo = CFG['lat'], CFG['lon']; h = 2900 * (330 / 2900) ** (u * .80); return AU.cam_ll(la - 14.5 + 8.6 * u, lo - 5.5 + 3.6 * u, h, la + 4.8 - 3.2 * u, lo + 1.7 - 1.0 * u, 0, G.FOV)
def earth_c2(c, t): cE = earth_cam(t); b = rigcam(); M = np.outer(cE[2], b[2]) + np.outer(cE[1], b[1]) + np.outer(cE[3], b[3]); return (np.asarray(cE[0]), M @ c[1], M @ c[2], M @ c[3], c[4])
def bg_earth(c, t):
    g = math.radians(A.SiderealTime(T0) * 15); sun = E.rz(-g) @ nrm(vec(A.GeoVector(A.Body.Sun, T0, True))); c2 = earth_c2(c, t); H, W = E.H, E.W; img = np.zeros((H, W, 3), F3); Rg = E.rz(g); E.sky(img, tuple(Rg @ np.asarray(q) for q in c2[:4]) + (c2[4],), gain=.9, band=1.4); img *= F3((.85, .95, 1.2)); DAY = memo('daylit', lambda: float(sun @ nrm(np.ravel(AU.ll(CFG['lat'], CFG['lon'], 1.0))[:3])) > .05)
    if DAY: import winter; winter.use(E); E.earth(img, c2, np.zeros(3), 0.0, sun, night_k=1.0, expo=.20, cloud_k=.60, air_k=.34, glow_k=.8, ml=.010, det=.5); img *= F3((.93, .99, 1.12))
    else: E.earth(img, c2, np.zeros(3), 0.0, sun, night_k=7.0, expo=.42, cloud_k=.20, glow_k=.8, ml=.018, det=.4)
    o = c2[0]
    D = rays(c2); b = D @ o.astype(F3); hm = np.sqrt(np.maximum(float(o @ o) - b * b, 0)) - E.RE; f = b < 0; img += (np.where(f & (hm > 0), np.exp(-hm / 20), np.where(f, np.exp(np.maximum(hm, -900) / 80) * .8, 0)) * .60)[..., None].astype(F3) * F3((.10, .32, .95)); a = sm((t - 40.6) / 1.4); E.thread(img, c2, AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0), (1.5 if DAY else .5) * a, sig=1.3 if DAY else 1.0, occ=[(np.zeros(3), E.RE)], halo=.13); return img
BG = dict(hook=bg_hook, neptune=bg_neptune, saturn=bg_saturn, jupiter=bg_jupiter, mars=bg_mars, moon=bg_moon, earth=bg_earth); MID = dict(hook=1.5, neptune=15.6, saturn=21.6, jupiter=27.6, mars=32.6, moon=37.5, earth=43.0); SUNS = dict(neptune=(.75, -.95, .42), saturn=SUN_S, jupiter=(-.80, -.95, .10), mars=(.95, .25, .30), moon=SUN_M)
# ---------------------------------------------------------------- карта: де стояли планети того дня
NM = ['Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune']; UK = ['Меркурій', 'Венера', 'Земля', 'Марс', 'Юпітер', 'Сатурн', 'Уран', 'Нептун']; RO = [1.05, 1.62, 2.25, 2.88, 3.72, 4.66, 5.45, 6.15]; RP = [.15, .23, .25, .20, .60, .48, .35, .34]
def angles(day=0.0):
    EQ = np.array(A.Rotation_EQJ_ECL().rot).T; q = T0.AddDays(day); r = {}
    for n in NM: v = EQ @ vec(A.HelioVector(getattr(A.Body, n), q)); r[n] = math.atan2(v[1], v[0])
    return r
def path3(K, s):
    from scipy.interpolate import CubicSpline
    K = np.array(K); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1) ** .62)]); q = CubicSpline(d, K)(np.linspace(0, d[-1], 1200)); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); return np.stack([np.interp(s * l[-1], l, q[:, i]) for i in range(3)], 1)
def roi(c, x, y, h, fn):
    """порахувати fn(камера) лише у віконці ±h пікселів навколо (x, y)"""
    W, H = E.W, E.H; x0, y0 = int(x - h), int(y - h); n = int(2 * h); dx, dy = x0 + n / 2 - W / 2, y0 + n / 2 - H / 2; c2 = (c[0], c[1] + c[2] * dx / c[4] - c[3] * dy / c[4], c[2], c[3], c[4]); E.W = E.H = n
    try: r = fn(c2, n)
    finally: E.W, E.H = W, H
    a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + n), min(H, y0 + n); return (slice(b0, b1), slice(a0, a1)), (slice(b0 - y0, b1 - y0), slice(a0 - x0, a1 - x0)), r
def cloudbg():
    H, W = E.H, E.W; yy, xx = np.mgrid[:H, :W].astype(F3); n = lambda s: (lambda a: a / a.std())(sum(cv2.resize(np.random.default_rng(s + k).standard_normal((3 * 2 ** k * 16 // 9 + 2, 3 * 2 ** k + 2)).astype(F3), (W, H), interpolation=cv2.INTER_CUBIC) * .56 ** k for k in range(6))); a, b = n(5), n(28); return (np.clip(.4 + .42 * a, 0, 1.6) ** 2)[..., None] * F3((.0045, .0080, .025)) + (np.clip(.2 + .5 * b, 0, 2) ** 2)[..., None] * F3((.012, .0035, .022))
def mapshot(t):
    u = (t - 3.75) / 9.9; H, W = E.H, E.W; img = memo('cl', cloudbg).copy(); L = angles(-260 * (1 - ease((t - 3.75) / 3.6))); a0 = -math.pi / 2 - angles()['Earth'] + lp(.75, .06, ease(u)); el = math.radians(lp(14, 50, ease((t - 3.75) / 6.6))); D = lp(6.6, 26.0, ease((t - 3.75) / 6.4) ** .85) * (1 - .05 * sm((t - 9.4) / 4)); o = np.array([0, -D * math.cos(el), D * math.sin(el)]); c = E.cam_dir(o, nrm(-o + np.array([0, 0, -.9])), (0, 0, 1), 43); sk = np.zeros_like(img); E.sky(sk, tuple(E.rz(1.2) @ N_rotx(-.9) @ np.asarray(v) for v in c[:4]) + (c[4],), gain=.9, band=1.5); img = img + sk * F3((.85, .95, 1.2)); th = np.linspace(0, 2 * math.pi, 900); yy, xx = np.mgrid[:H, :W].astype(F3)
    for i, r in enumerate(RO): lag = (L[NM[i]] + a0 - th) % (2 * math.pi); E.thread(img, c, np.stack([r * np.cos(th), r * np.sin(th), 0 * th], 1), .13 + 1.0 * np.exp(-lag / .8), col=(1, .74, .36) if i != 2 else (.55, .85, 1), sig=1.0 if i != 2 else 1.35, halo=.09)
    x, y, z = E.project(c, np.zeros(3)); zz = 25 / D; gl = np.zeros_like(img); E.sun_glare(gl, float(x[0]), float(y[0]), 17 * zz ** .7, gain=.80, disc=13, size=.50 * zz ** .5, rays=1.4, col=(1, .74, .36)); img += gl; pos = {n: np.array([RO[i] * math.cos(L[n] + a0), RO[i] * math.sin(L[n] + a0), 0]) for i, n in enumerate(NM)}; FN = dict(Mercury='mercury', Venus='venus_atmosphere', Earth='earth_day', Mars='mars', Jupiter='jupiter', Saturn='saturn', Uranus='uranus', Neptune='neptune')
    for i in sorted(range(8), key=lambda i: -np.linalg.norm(pos[NM[i]] - o)):
        n = NM[i]; p = pos[n]; x, y, z = E.project(c, p); r = RP[i] * c[4] / float(np.linalg.norm(p - o)); sd = -nrm(p) + nrm(o - p) * .55 + np.array([0, 0, .2])
        hf = r * (2.3 if n == 'Saturn' else 1.35) + 8
        if float(z[0]) <= 0 or not (-hf < x[0] < W + hf and -hf < y[0] < H + hf): continue
        if n == 'Saturn':
            bg_saturn_tex(); S1, S2, (ac, aa) = roi(c, float(x[0]), float(y[0]), hf, lambda c2, m_: SA.saturn(np.zeros((m_, m_, 3), F3), c2, p, RP[i] * .78, nrm((.38, .20, .90)), nrm(sd + nrm(o - p) * .6), 1 + t * .3))
            if S1[0].stop > S1[0].start and S1[1].stop > S1[1].start: ac, aa = np.nan_to_num(ac)[S2], np.nan_to_num(aa)[S2]; img[S1] = img[S1] * (1 - aa) + ac * 1.2
        else:
            tx = memo('mt_' + n, lambda n=n: CA((cv2.imread(os.path.join(SA.TX, FN[n] + '.jpg'))[..., ::-1].astype(F3) / 255) ** 2.3)); S1, S2, q = roi(c, float(x[0]), float(y[0]), hf, lambda c2, m_: planet(np.zeros((m_, m_, 3), F3), c2, p, RP[i], sd, tx, (.15, -.1, 1) if n != 'Uranus' else (1, -.3, .1), .8 + i + t * .25, 1.45 if n != 'Venus' else 1.0, dict(Earth=((.3, .6, 1), .03, .5, .1), Neptune=((.3, .5, 1), .03, .4, .1), Uranus=((.5, .9, 1), .03, .3, .05), Venus=((1, .85, .6), .03, .3, .05)).get(n)))
            if S1[0].stop > S1[0].start and S1[1].stop > S1[1].start: m = np.clip(r - np.hypot(xx[S1] + .5 - x[0], yy[S1] + .5 - y[0]) + .5, 0, 1)[..., None]; img[S1] = img[S1] * (1 - m) + q[S2]
        if float(z[0]) > 0: LAB['m_' + n] = (float(x[0]), float(y[0]), r * (1.0 if n != 'Saturn' else 1.1))
    s = np.linspace(0, 1, 300); K = [pos['Neptune'] * 1.9 + np.array([0, 0, 1.6]), pos['Neptune'] * .96 + np.array([0, 0, .32]), pos['Saturn'] * 1.07 + np.array([0, 0, .30]), pos['Jupiter'] * .86 + np.array([.2, -.5, .75]), np.array([-.55, -3.75, .55]), pos['Mars'] * 1.03 + np.array([.1, -.1, .26]), pos['Earth'] + np.array([0, 0, .02])]      # шлях світла повз планети до Землі
    k = ease((t - 9.6) / 3.7)
    if k > 0: P = path3(K, s); w = np.clip((k - s) * 60, 0, 1) * (.35 + .9 * np.exp(-np.maximum(k - s, 0) / .10)); E.thread(img, c, P, 1.5 * w, col=(1, .80, .46), sig=1.8, halo=.18); h = P[min(299, int(k * 299))]; x, y, z = E.project(c, h); C.star(img, float(x[0]), float(y[0]), 1.35 + .1 * math.sin(t * 9), (1, .80, .50), .9)
    return img
def bg_saturn_tex():
    if not hasattr(SA.saturn, 'b'): bg_saturn(rigcam(), 21.6)
# ---------------------------------------------------------------- фінал
def hcam(t): return E.cam_dir(G.HO, G.house_look(t) - G.HO, (0, 0, 1), G.house_fov(t))
def pano(a, s, c): h, w = a.shape[:2]; k = s[4] * h / E.H; D = rays(c); z = np.maximum(D @ s[1].astype(F3), .05); return cv2.remap(a, (w / 2 + k * (D @ s[2].astype(F3)) / z - .5).astype(F3), (h / 2 - k * (D @ s[3].astype(F3)) / z - .5).astype(F3), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
STILLCAM = lambda: E.cam_dir(G.HO, G.HL + np.array([0, 0, -.6]) - G.HO, (0, 0, 1), 61.5); T_ST = 52.3; T_DK = 47.65
def house(t):
    c = hcam(t); H, W = E.H, E.W; u = CFG['utc']; R = memo('RH', lambda: N.hor2eq(185, tuple(u), CFG['lat'], CFG['lon'])); s = (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4]); img = np.zeros((H, W, 3), F3); E.sky(img, s, gain=1.0, band=1.3); yy, xx = np.mgrid[:H, :W].astype(F3); vv = (yy / H)[..., None]; img += F3((.005, .010, .028)) * (1 - vv) + F3((.030, .042, .075)) * vv; p, d, r0, g = G.house_orb(t); w = G.win(t); fl = G.flash(t); a = None
    pth = f'{WK}/exr/house/f_{round(t * 30):05d}.exr'
    if t < T_ST + .4 and os.path.exists(pth):
        a = load(pth); q_ = f'{WK}/exr/horb/f_{round(t * 30):05d}.exr'
        if os.path.exists(q_): h_ = load(q_); x, y, z = E.project(c, p); dd = np.hypot(xx + .5 - float(x[0]), yy + .5 - float(y[0])) / (c[4] * r0 / float(z[0])); k = (1 - np.clip((dd - .54) / .12, 0, 1))[..., None]; a = a * (1 - k) + h_ * k
    if t > T_ST - .4 and os.path.exists(f'{WK}/house_still.exr'): b = memo('hst', lambda: raw(f'{WK}/house_still.exr')); b = pano(b, STILLCAM(), c); k = sm((t - T_ST + .4) / .8); a = b if a is None else a * (1 - k) + b * k
    if 51.1 < t < 51.8 and a is not None and g > .005:      # куля розчиняється у світлі вікна: замість темної лінзи — саме вікно, підігнане за кольором
        x, y, z = E.project(c, p); dd = np.hypot(xx + .5 - float(x[0]), yy + .5 - float(y[0])) / (c[4] * r0 / float(z[0])); b = pano(memo('hst', lambda: raw(f'{WK}/house_still.exr')), STILLCAM(), c).copy(); o_ = (dd > 1.15) & (dd < 1.5) & (np.abs(xx - float(x[0])) < 60)
        b[..., :3] = np.clip(b[..., :3] * (a[o_][:, :3].mean(0) / np.maximum(b[o_][:, :3].mean(0), 1e-3)), 0, 14); k = ((1 - np.clip((dd - .95) / .35, 0, 1)) * sm((t - 51.12) / .2))[..., None].astype(F3); a = a * (1 - k) + b * k
    if t < T_DK + .4: b = memo('hdk', lambda: raw(f'{WK}/house_dark.exr')); b = pano(b, STILLCAM(), c); k = sm((t - T_DK + .4) / .8); a = b if a is None else b * (1 - k) + a * k
    if a is not None: v_ = np.maximum(a[..., :3], 0); L_ = v_.max(2, keepdims=True); v_ = v_ * (np.where(L_ > .55, .55 + .80 * (1 - np.exp(-(L_ - .55) / 2.6)), L_) / np.maximum(L_, 1e-6)); img = img * (1 - np.clip(a[..., 3:], 0, 1)) + v_
    for q, r, k, col in ((p, r0, .13 * g, (1, .60, .24)), (MX.L[0], .30, .10, (1, .58, .24)), (MX.L[1], .30, .10, (1, .58, .24)), (MX.L[2], .30, .10, (1, .58, .24)), (G.WINP + np.array([0, -.3, 0]), 1.25, (.050 + .010 * math.sin(t * 1.7)) * w + 1.3 * fl, (1, .64, .30))):
        if k <= 0: continue
        x, y, z = E.project(c, np.array(q, float)); Rr = c[4] * r / float(z[0]); dd = np.hypot(xx - float(x[0]), yy - float(y[0])) / Rr; img += (np.where(dd > 1, k * np.exp(-(dd - 1) / .35) + k * .32 * np.exp(-(dd - 1) / 2.6), k * (.05 if q is p else 1.32)))[..., None].astype(F3) * F3(col)
    if t > 51.3:      # золоті іскри повертаються в небо
        r = np.random.default_rng(6); n = 420; tb = 51.4 + r.uniform(0, 8.5, n) ** 1.0; q = t - tb; ok = q > 0; q = q[ok]; ang = r.uniform(0, 6.28, n)[ok]; sp0 = r.uniform(.25, 1.1, n)[ok]; X = np.stack([.9 * np.cos(ang) * (1 - np.exp(-q)) * sp0 * 1.6 + .22 * np.sin(q * 1.3 + ang * 3) * q ** .7, -.6 - np.abs(np.sin(ang)) * 1.7 * (1 - np.exp(-q * .8)), .55 * sp0 * q + .05 * q * q + .5 * np.sin(ang)], 1) + G.WINP; x, y, z = E.project(c, X); br = np.clip(q / .4, 0, 1) * np.exp(-q / 3.2) * (.6 + .4 * np.sin(t * 7 + ang * 9)); E.points(img, x, y, np.clip(46 / z, .9, 3.4) * sp0 ** .5, (br * 1.6)[:, None] * F3((1, .66, .30)))
    r = np.random.default_rng(8); n = 1700; Y = 1.6 + 27 * r.random(n) ** 1.3; X = (r.uniform(0, 1, n) * 2 * Y * .55 + .35 * t * (1 + .3 * np.sin(np.arange(n))) + .25 * np.sin(t * .9 + np.arange(n))) % (2 * Y * .55) - Y * .55; Z = 1.7 - Y * .42 + (r.uniform(0, 1, n) * 1.5 * Y - .95 * t * r.uniform(.8, 1.2, n)) % (1.5 * Y); P = np.stack([X, Y, Z], 1); x, y, z = E.project(c, P); l = .035 + sum(k / (q_ + ((P - np.array(p_)) ** 2).sum(1)) for p_, k, q_ in ((p, 3.2 * g, 3.0), (MX.L[0], 1.0, 1.5), (MX.L[1], 1.0, 1.5), (MX.L[2], 1.0, 1.5), (G.WINP - np.array([0, 1, 0]), 2.6 * w, 2.0))); E.points(img, x, y, np.clip(9.0 / Y, .75, 5.0), (np.clip(l, 0, .9) * np.clip(Y / 5, .25, 1))[:, None] * F3((1, .86, .70)))
    if g > .02: x, y, z = E.project(c, p); LAB['orb'] = (float(x[0]), float(y[0]))
    return E.post(img, seed=int(t * 30), grain=.006, expo=1.25 + .25 * fl, bloom=.55 + .8 * fl, thr=.85, sat=1.08, vig=.30)
def raw(p):
    import OpenEXR
    ch = OpenEXR.File(p, separate_channels=True).channels(); return np.stack([np.clip(np.nan_to_num(np.asarray(ch[k].pixels, F3)), 0, 14) for k in 'RGBA'], -1)
# ---------------------------------------------------------------- кадр
def space(name, t):
    c = rigcam(); img = BG[name](c, t); dust(img, c, t, dict(moon=.5, saturn=.55, earth=.6).get(name, 1.0) * (sm((t - .2) / 1) if name == 'hook' else 1)); pth = f'{WK}/exr/{name}/f_{round(t * 30):05d}.exr'
    if name == 'earth': c2 = earth_c2(c, t); x, y, z = E.project(c2, AU.ll(CFG['lat'], CFG['lon'], 1.0)); k = sm((t - 42.3) / 1.0); LAB['city'] = (float(x[0]), float(y[0])); C.star(img, *LAB['city'], (1.6 + .12 * math.sin(t * 6)) * k + .01, F3((1, .74, .36)) * k, .8 * k)
    if os.path.exists(pth):
        a = load(pth)
        if name == 'moon':      # глибші тіні в кратерах і темніший передній план; кулю не чіпаємо
            p, d = G.orb(t); x, y, z = E.project(c, p); yy, xx = np.mgrid[:E.H, :E.W].astype(F3); dd = np.hypot(xx - float(x[0]), yy - float(y[0])) / (c[4] / float(np.linalg.norm(p))); v = a[..., :3].max(2); vs = cv2.GaussianBlur(v, (0, 0), 1.2); hz = cv2.GaussianBlur(np.where(a[..., 3] > .97, 1, 0).astype(F3), (0, 0), 2); m = np.clip((dd - 1.08) / .25, 0, 1) * hz * np.clip((yy - 1080) / 60, 0, 1); q = np.clip(np.clip(vs / .40, .02, 1.6) ** .95, .10, 1.10) * (1 - .38 * np.clip((yy - 1350) / 570, 0, 1) ** 1.2); a = np.concatenate([a[..., :3] * (1 + (q - 1) * m)[..., None], a[..., 3:]], -1).astype(F3)
        img = img * (1 - a[..., 3:]) + a[..., :3]
    p, d = G.orb(t); x, y, z = E.project(c, p); x, y = float(x[0]), float(y[0]); R = c[4] / float(np.linalg.norm(p)); yy, xx = np.mgrid[:E.H, :E.W].astype(F3); dd = np.hypot(xx - x, yy - y) / R; img += (np.where(dd > 1, .13 * np.exp(-(dd - 1) / .16) + .045 * np.exp(-(dd - 1) / .8), .004))[..., None].astype(F3) * F3((1, .60, .24))
    if R < 34: C.star(img, x, y, 1.1 + 1.2 * sm((R - 6) / 30), F3((1, .78, .46)) * (1 - sm((R - 22) / 12)), .8 * (1 - sm((R - 22) / 12)))
    return E.post(img, seed=int(t * 30), grain=.006, expo=1.12, bloom=.42, thr=1.0, sat=1.10, vig=.26)
def shot(name, t):
    if name == 'map': return E.post(mapshot(t), seed=int(t * 30), grain=.006, expo=1.15, bloom=.50, thr=.85, sat=1.12, vig=.26)
    return house(t) if name == 'house' else space(name, t)
def frame(t):
    LAB.clear(); S = G.SHOTS[:-1]; i = max(k for k, s in enumerate(S) if s[1] <= t)
    for j in (i, i + 1):
        if 0 < j < len(S) and abs(t - S[j][1]) < G.XF[S[j][0]]: x = G.XF[S[j][0]]; w = sm((t - S[j][1] + x) / (2 * x)); a = shot(S[j - 1][0], t); return a * (1 - w) + shot(S[j][0], t) * w
    return shot(S[i][0], t)
def env():
    import OpenEXR
    n = 640; E.W = E.H = C.W = C.H = n; hh, ww = 1024, 2048; v, u = np.mgrid[:hh, :ww].astype(F3); lat = (.5 - (v + .5) / hh) * math.pi; ph = (.5 - (u + .5) / ww) * 2 * math.pi; D = np.stack([np.cos(ph) * np.cos(lat), np.sin(ph) * np.cos(lat), np.sin(lat)], -1)
    for name in BG:
        out = np.zeros((hh, ww, 3), F3); bz = np.full((hh, ww), -1.0, F3)
        for f, up in (((1, 0, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)), ((0, 0, 1), (0, -1, 0)), ((0, 0, -1), (0, 1, 0))): c = E.cam_dir((0, 0, 0), f, up, 91); im = np.nan_to_num(BG[name](c, MID[name])); z = D @ c[1]; s = z > bz; zz = np.maximum(z, .1); q = cv2.remap(im, (n / 2 + c[4] * (D @ c[2]) / zz - .5).astype(F3), (n / 2 - c[4] * (D @ c[3]) / zz - .5).astype(F3), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); out[s] = q[s]; bz[s] = z[s]
        if name in SUNS: out += (np.clip((D @ nrm(SUNS[name]) - .9990) / .0006, 0, 1) * 700)[..., None].astype(F3) * F3((1, .95, .86))
        if name == 'hook': out += (np.clip((D @ nrm((.8, -.7, .5)) - .9985) / .0008, 0, 1) * 160)[..., None].astype(F3) * F3((.8, .9, 1))
        o_ = np.clip(out, 0, 700).astype(F3); OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {k: CA(o_[..., i]) for i, k in enumerate('RGB')}).write(f'{WK}/env_{name}.exr'); print('env', name, flush=True)
def write(p, a, q): cv2.imwrite(p + '.tmp.jpg', E.to_u8(a)[..., ::-1], [1, q]); os.replace(p + '.tmp.jpg', p)
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'env': env()
    elif a[1] == 'range':
        os.makedirs(WK + '/frames', exist_ok=True); os.makedirs(WK + '/lab', exist_ok=True)
        for f in range(round(float(a[2]) * 30), round(float(a[3]) * 30)):
            p = f'{WK}/frames/f_{f:05d}.jpg'
            if os.path.exists(p): continue
            import cut12; im = cut12.frame(sys.modules['__main__'], f / 30); json.dump(LAB, open(f'{WK}/lab/{f:05d}.json', 'w')); write(p, im, 96)
        print('ok', a[2:])
    else:
        import time; os.makedirs(WK + '/test', exist_ok=True)
        for q in a[2:]: t0 = time.time(); import cut12; im = cut12.frame(sys.modules['__main__'], round(float(q) * 30) / 30); write(f'{WK}/test/{float(q):05.1f}.jpg', im, 92); print(q, round(time.time() - t0, 1), flush=True)

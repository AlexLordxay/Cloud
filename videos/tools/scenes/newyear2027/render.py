# «Небо новорічної ночі» — усі кадри: 3D із Blender + справжнє небо Києва. З videos/tools:
#   python3 scenes/newyear2027/render.py t1 t2 …            проби -> work/newyear2027/test/
#   python3 scenes/newyear2027/render.py range t0 t1        кадри -> work/newyear2027/frames (готові пропускаються)
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, math, json, numpy as np, cv2, astronomy as A, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'year2026'), ('..', 'events2026', 'd3'), ('.',))]
import eng as E, nycam as N, nycomp as C, saturn as SA, sirius as SI
from eng import W, H, sm
from village_xy import CH
WK = os.path.join(HERE, '..', '..', 'work', 'newyear2027'); F3 = np.float32; X_ = {}; LAB = {}
sp = importlib.util.spec_from_file_location('r26', os.path.join(HERE, '..', 'year2026', 'render.py')); R26 = importlib.util.module_from_spec(sp); sp.loader.exec_module(R26)
UT0 = (2026, 12, 31, 22, 0, 0)
def cam(q): return E.cam_dir(*[np.array(v, float) for v in q[:3]], q[3])
def rot(R, c): return (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4])
def memo(k, f):
    if k not in X_: X_[k] = f()
    return X_[k]
def still(n): return memo('st_' + n, lambda: C_exr(os.path.join(WK, 'still', n + '.exr')))
def C_exr(p):
    import OpenEXR
    ch = OpenEXR.File(p, separate_channels=True).channels(); a = np.stack([np.asarray(ch[k].pixels, F3) for k in 'RGBA'], -1); a[..., :3] = np.clip(a[..., :3], 0, 60); a[..., 3] = np.clip(a[..., 3], 0, 1); return a
def pano(n, cam_n, c):
    """нерухомий краєвид, видимий камерою c (лише поворот і масштаб)"""
    a = still(n); h, w = a.shape[:2]; s = cam(N.STILL[cam_n]); k = s[4] * h / H; yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]
    d = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; dot = lambda v: d[0] * v[0] + d[1] * v[1] + d[2] * v[2]; z = dot(s[1]); z = np.where(z > .05, z, 1e-3); return cv2.remap(a, (w / 2 + k * dot(s[2]) / z - .5).astype(F3), (h / 2 - k * dot(s[3]) / z - .5).astype(F3), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
def under(img, a, g=1.0): return img * (1 - np.clip(a[..., 3:], 0, 1)) + np.maximum(a[..., :3], 0) * g
def frost(img, t, n=240, g=1.0, col=(.8, .9, 1)):
    r = np.random.default_rng(3); dp = r.uniform(.3, 2, n); E.points(img, (r.uniform(0, W, n) + 9 * np.sin(t + r.uniform(0, 6, n)) + t * 8 * dp) % W, (r.uniform(0, H, n) + t * 38 * dp) % H, .8 + 1.1 * dp, (r.uniform(.02, .12, n) * g)[:, None] * F3(col))
def lin(p, g=2.2): return np.ascontiguousarray((cv2.imread(p)[..., ::-1].astype(F3) / 255) ** g)
SIR = (101.287, -16.716); M42 = (83.79054, -5.41398)
BR = ((88.793, 7.407, .82, (1, .62, .34)), (78.634, -8.202, .88, (.66, .82, 1)), (84.053, -1.202, .55, (.65, .8, 1)), (85.190, -1.943, .55, (.65, .8, 1)), (83.002, -.299, .52, (.65, .8, 1)), (81.283, 6.350, .55, (.68, .82, 1)), (86.939, -9.670, .52, (.65, .8, 1)), (114.825, 5.225, .8, (1, .95, .85)), (104.656, -28.972, .6, (.65, .8, 1)), (107.098, -26.393, .5, (1, .95, .8)), (68.980, 16.509, .8, (1, .66, .38)), (116.329, 28.026, .75, (1, .8, .6)), (152.093, 11.967, .6, (.75, .85, 1)), (201.298, -11.161, .7, (.65, .8, 1)))
def altitude(c): yy = np.arange(H, dtype=F3); q = -(yy + .5 - H / 2) / c[4]; return np.degrees(np.arcsin(np.clip((c[1][2] + q * c[3][2]) / np.sqrt(1 + q * q), -1, 1)))[:, None, None].astype(F3)
def night(c, R, gain=1.0, stars=1.0, haze=1.0, bright=1.0, fovk=None):
    """нічне небо: Чумацький Шлях, зорі, ослаблення й світіння повітря біля обрію"""
    s = rot(R, c); img = np.zeros((H, W, 3), F3); fov = math.degrees(2 * math.atan(H / 2 / c[4])); E.sky(img, s, gain=1.05 * gain, band=1.5 * sm((fov - 5) / 22), stars=stars)
    al = altitude(c); e = np.exp(-np.clip(al, 0, 90) / 13); img = img * np.clip(al / 14, .12, 1) ** .6 + (F3((.0035, .0075, .021)) * (1 - e) + F3((.020, .040, .078)) * e) * haze
    if bright > 0:
        for ra, de, sz, col in BR:
            x, y, z = E.project(s, s[0] + E.radec(ra, de) * 1e6)
            if z[0] > 0 and -200 < x[0] < W + 200 and -200 < y[0] < H + 200: C.star(img, float(x[0]), float(y[0]), sz * min(1.7, (58 / fov) ** .3), F3(col) * bright, .5)
    return img, s
def at(s, ra, de): x, y, z = E.project(s, s[0] + E.radec(ra, de) * 1e6); return float(x[0]), float(y[0]), float(z[0])
def post(img, t, **k): kw = dict(expo=1.25, bloom=.55, thr=.75, sat=1.12, vig=.25, grain=.007); kw.update(k); return E.post(img, seed=int(t * 30), **kw)
def lp(a, b, u): return a + (b - a) * u
# ------------------------------------------------------------------ мерехтіння
SYNC = ((18.45, (.22, .5, 2.4)), (19.35, (2.3, .30, .22)), (20.25, (.25, 2.0, .45)))        # «синім… червоним… зеленим»
def flick(t):
    v = C.twinkle(t); w = 0
    for t0, c in SYNC: g = math.exp(-((t - t0) / .36) ** 4); v = v * (1 - g) + np.array(c) * (1 + .15 * math.sin(t * 40)) * g
    return v
def fast(t):
    r = np.random.default_rng(5); q = np.array([sum(np.sin(t * f + p) for f, p in zip(r.uniform(18, 70, 4), r.uniform(0, 6.3, 4))) / 2.0 for _ in range(3)]); v = np.clip(.62 + .75 * q, .03, 2.0); return v / (.35 + .65 * v.max(0)) * 1.15
def path(t):
    """камера кружляє — зоря малює стрічку (так фотографують мерехтіння)"""
    a = sm((t - 16.7) / .9) * (1 - sm((t - 20.55) / .7)); q = (t - 16.7) * 2.5; return 540 + a * 345 * np.sin(q * 1.0), 905 - a * 330 * np.sin(q * 1.62 + .3) * (1 + .15 * math.sin(q * .4))
def sir_star(img, x, y, t, s, burst=1.0): v = flick(t); C.star(img, x, y, s * (1 + .10 * burst * math.sin(t * 9) * math.sin(t * 5.3)), F3((.62, .80, 1.0)) * F3(v))
def smokes(img, c, t):
    for i, q in enumerate(CH[:7]): img = C.smoke(img, c, q, t, i)
    return img
# ------------------------------------------------------------------ 1. село й Сіріус
def camA(t):
    if t < 11.5: return 14.0 + .5 * sm((t - 7.4) / 4), 0.0, 60 - 3.0 * sm((t - 7.4) / 4.1)
    u = N.ease((t - 11.5) / 3.1); f = 57 * (11.0 / 57) ** u; k = (f - 11.0) / 46.0; return 22.80 + (14.5 - 22.80) * k, -10.76 * (1 - k), f
def village(t):
    R = memo('R0', N.hor2eq)
    if t < N.HOOK: q = N.cam_vil(t); c = cam(q)
    else: p, y, f = camA(t); c = cam(N.pitch(p, f, N.cam_vil(N.HOOK)[0], y))
    fov = math.degrees(2 * math.atan(H / 2 / c[4])); img, s = night(c, R); x, y, z = at(s, *SIR); u = sm((40 - fov) / 29)
    a = sm((t - 16.7) / .9) * (1 - sm((t - 20.55) / .7))
    if t > 13.8:      # сам Сіріус із карти неба прибираємо: його малюємо окремо
        yp, xp = np.ogrid[:H, :W]; m = np.exp(-(((xp - x) ** 2 + (yp - y) ** 2) / 80.0 ** 2) ** 2)[..., None].astype(F3) * sm((t - 13.8) / .5); ref = np.median(img[int(y) - 90:int(y) + 90, int(x) - 90:int(x) + 90].reshape(-1, 3), 0); img = img * (1 - m) + ref * m; img *= 1 - .45 * a
    if t > 16.6:
        n = 1500; tt = t - np.linspace(0, 2.7, n); P = np.array([path(v) for v in tt]); V = fast(tt); g = (np.linspace(1, 0, n) ** 1.15) * a; d = np.hypot(*(P[1:] - P[:-1]).T); d = np.append(d, d[-1]); V = (V * .82 + V.mean(0) * .18) * (.35 + .9 * np.clip(V.max(0), 0, 1.2) ** 2) * g * d
        for sg, k in ((2.2, .44), (10.0, .020)): E.points(img, P[:, 0], P[:, 1], sg, (V * k).T)
        x, y = path(t)
    if z > 0: sir_star(img, x, y, t, lp(2.0, 4.3, u) * (1 - .45 * a), 1 + 1.2 * (t < 5))
    if fov > 14:
        g = None
        if t < N.HOOK + .25:
            p = os.path.join(WK, 'exr', 'vil', f'f_{min(round(t * 30), round(N.HOOK * 30)):05d}.exr'); g = C.exr(p)
        if t >= N.HOOK - .02: b = pano('panoA', 'panoA', c); w = sm((t - N.HOOK) / .22); g = b if g is None else g * (1 - w) + b * w
        img = under(img, g); img = smokes(img, c, t)
    frost(img, t, g=sm((fov - 14) / 20)); LAB['sir'] = (x, y); LAB['south'] = at_local(c, 180 - N.A0, 5.2); return post(img, t)
def at_local(c, yaw, alt): a, y = math.radians(alt), math.radians(yaw); x, yy, z = E.project(c, c[0] + 1e6 * np.array([math.sin(y) * math.cos(a), math.cos(y) * math.cos(a), math.sin(a)])); return float(x[0]), float(yy[0])
# ------------------------------------------------------------------ 2. повітря розкладає світло
import aurora as AU
def prism(t):
    u = (t - 20.9) / 4.0; img = np.zeros((H, W, 3), F3); T = A.Time.Make(*UT0); g = math.radians(A.SiderealTime(T) * 15); v = A.GeoVector(A.Body.Sun, T, True); sun = E.rz(-g) @ E.nrm([v.x, v.y, v.z]); c = AU.cam_ll(46.3 + .4 * u, 42.0 - .6 * u, 300 - 12 * u, 49.35, 30.9, 85, 50 - 2 * u); Rg = E.rz(g); E.sky(img, rot(Rg, c), gain=.8)
    E.earth(img, c, np.zeros(3), 0.0, sun, night_k=7.0, expo=.42, cloud_k=.12, glow_k=.6, ml=.016, det=.4)
    yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; d = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; n = np.sqrt(sum(q * q for q in d)); b = sum(d[i] / n * c[0][i] for i in range(3)); r2 = float(c[0] @ c[0]); hm = np.sqrt(np.maximum(r2 - b * b, 0)) - E.RE; L = np.where((b < 0) & (hm > 0), np.exp(-hm / 19.0), np.where(b < 0, 1.0 * np.exp(np.maximum(hm, -400) / 60), np.exp(-(math.sqrt(r2) - E.RE) / 15) * .4)); img += (L * .55)[..., None] * F3((.10, .30, .85)); bd = AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0); E.thread(img, c, bd, .75, sig=1.1, occ=[(np.zeros(3), E.RE)], halo=.14)
    K_ = AU.ll(50.45, 30.52, 0); up = E.nrm(K_); ea = E.nrm(np.cross([0, 0, 1.0], up)); no = np.cross(up, ea); al = math.radians(22.9); dr = -no * math.cos(al) + up * math.sin(al); Q = K_ + dr * 200; occ = [(np.zeros(3), E.RE)]; p = 1.0
    far = Q + dr * np.linspace(1500, 0, 160)[:, None]; hd = sm((t - 20.9) / .55); w = np.clip((np.linspace(0, 1, 160) < hd) * 1.0, 0, 1); pu = 1 + .8 * np.sin(np.linspace(0, 60, 160) - t * 16) ** 8; E.thread(img, c, far, 1.5 * w * pu, col=(.85, .93, 1), sig=2.6, halo=.22)
    hd2 = sm((t - 21.35) / 1.1)
    for i, col in enumerate(((.35, .22, 1), (.12, .42, 1), (.10, .95, 1), (.15, 1, .25), (1, .92, .12), (1, .42, .06), (1, .08, .05))):
        G = K_ + no * (i - 3) * 24.0; G = G / np.linalg.norm(G) * (E.RE + .5); v = np.linspace(0, 1, 120); P = Q[None] * (1 - v[:, None]) + G[None] * v[:, None] + up * (12 * np.sin(np.pi * v))[:, None]; w = np.clip((hd2 * 1.1 - v) * 12, 0, 1) * (.45 + .55 * np.sin(v * 22 - t * 9 + i) ** 2); E.thread(img, c, P, 1.35 * w, col=col, sig=2.3, halo=.20)
        x, y, z = E.project(c, G); k = sm((t - 22.2) / .6) * (.75 + .25 * math.sin(t * 13 + i * 2)); E.points(img, x, y, 7.0, F3(col) * 1.1 * k); E.points(img, x, y, 24.0, F3(col) * .16 * k)
    x, y, z = E.project(c, Q); C.star(img, float(x[0]), float(y[0]), .55 * hd2, (.8, .9, 1), .4); x, y, z = E.project(c, K_); LAB['kyiv'] = (float(x[0]), float(y[0])); return post(img, t, expo=1.15, bloom=.6, sat=1.15)
# ------------------------------------------------------------------ 3. від Сіріуса до нас: 2018 -> 2027
def sirius(t):
    u = max(0.0, min(1.0, (t - 25.3) / 4.0)); e = u ** 1.25; R = 780 * (1 + .02 * (t - 24.5)) * (1.6 / 780) ** e; k = R / 780; cx = lp(1010, 540, sm((t - 25.0) / 2.3)); cy = lp(1330, 900, sm((t - 25.0) / 2.3)); img = np.zeros((H, W, 3), F3); o = E.cam_dir((0, 0, 0), E.radec(SIR[0], SIR[1]), (0, 0, 1), 58, .5); E.sky(img, o, gain=.75, band=1.3); img *= F3((.86, .95, 1.22))
    if u > 0:      # зорі, повз які летить світло
        r = np.random.default_rng(9); n = 700; P = r.uniform(-1, 1, (n, 2)) * np.array([.8, 1.4]); z0 = r.uniform(0, 1, n); sp_ = math.sin(math.pi * min(1, u * 1.02)) ** .8; z = .08 + 1.6 * ((z0 + e * 2.2) % 1); z2 = z - .05 * sp_ - .002; f = np.clip((1.6 - z) / .5, 0, 1) * np.clip((z - .08) / .1, 0, 1) * sp_; q = 1100.0; a = np.stack([540 + q * P[:, 0] / z, 900 + q * P[:, 1] / z], 1); b = np.stack([540 + q * P[:, 0] / z2, 900 + q * P[:, 1] / z2], 1); ok = np.abs(b).max(1) < 4000; cc = F3((.75, .87, 1)) * r.uniform(.4, 1, (n, 1)); E.k_lines(img, a[ok].astype(float), b[ok].astype(float), (np.clip(.7 / z, .7, 2.6))[ok].astype(float), (.8 * f)[ok].astype(float), (.25 * f)[ok].astype(float), cc[ok].astype(float))
    if R > 7: tmp = np.zeros_like(img); SI.k_star(tmp, cx, cy, R, t); yy, xx = np.ogrid[:H, :W]; m = np.clip((R - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)) + .5, 0, 1)[..., None].astype(F3); img = img * (1 - m) + tmp
    s = sm((60 - R) / 50)
    if s > 0: C.star(img, cx, cy, 3.4 * s, (.70, .87, 1.0), s)
    bx, by = cx - 760 * k, cy - 775 * k; f = sm((k - .03) / .12)
    if f > 0: C.star(img, bx, by, 1.55 * max(.4, k ** .35), F3((.82, .91, 1.0)) * f, f)
    return post(img, t, expo=1.15, bloom=.45, thr=.95, vig=.2)
# ------------------------------------------------------------------ 4. Оріон -> туманність
def lum_pyr():
    from PIL import Image; Image.MAX_IMAGE_PIXELS = None; L = []
    for n in (18000, 6000, 2000):
        p = os.path.join(WK, f'm42_{n}.npy')
        if not os.path.exists(p): im = np.asarray(Image.open(os.path.join(WK, 'm42.jpg')).convert('RGB') if n == 18000 else Image.fromarray(L[-1]).resize((n, n), Image.LANCZOS)); np.save(p + '.tmp.npy', im); os.replace(p + '.tmp.npy', p)
        L.append(np.load(p, mmap_mode='r'))
    d = cv2.GaussianBlur((np.asarray(L[2]).astype(F3) / 255).mean(2), (0, 0), 45); d2 = cv2.GaussianBlur((np.asarray(L[2]).astype(F3) / 255).mean(2), (0, 0), 12); return L, (d * .7 + d2 * .3)
def nebula(img, s, fov, push, w):
    L, dep = memo('m42', lum_pyr); yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / s[4]; Y = -(yy + .5 - H / 2) / s[4]; f0 = E.radec(*M42); ea = E.nrm(np.cross([0, 0, 1.0], f0)); no = np.cross(f0, ea); d = [s[1][i] + X * s[2][i] + Y * s[3][i] for i in range(3)]; dot = lambda v: d[0] * v[0] + d[1] * v[1] + d[2] * v[2]; z = dot(f0); S = math.radians(30.03 / 60); a = .5 - dot(ea) / z / S; b = .5 - dot(no) / z / S; ok = (z > .5)
    ax, by = .447, .452                      # Трапеція — центр наближення
    if push > 0: h = cv2.remap(dep, (np.clip(a, 0, 1) * 1999).astype(F3), (np.clip(b, 0, 1) * 1999).astype(F3), cv2.INTER_LINEAR); q = 1 + push * (h - .33) * 1.1; a = ax + (a - ax) * q; b = by + (b - by) * q
    ppd = s[4] * S; i = 0 if ppd > 7000 else 1 if ppd > 2200 else 2; T = L[i]; n = T.shape[0]; e = np.clip(np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)) / .07, 0, 1) * np.clip((.60 - np.hypot(a - .5, b - .5)) / .24, 0, 1) * ok; e = e * e * (3 - 2 * e)
    if e.max() <= 0: return img
    v = e > 0; x0, x1 = int(np.clip(a[v].min() * n - 3, 0, n - 2)), int(np.clip(a[v].max() * n + 4, 2, n)); y0, y1 = int(np.clip(b[v].min() * n - 3, 0, n - 2)), int(np.clip(b[v].max() * n + 4, 2, n)); sub = np.asarray(T[y0:y1, x0:x1]); st = 1
    while max(sub.shape[:2]) > 16000: sub = sub[::2, ::2]; st *= 2
    c = cv2.remap(sub, ((a * n - .5 - x0) / st).astype(F3), ((b * n - .5 - y0) / st).astype(F3), cv2.INTER_AREA if ppd < 1500 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(F3) / 255; c = np.maximum(c - .018, 0) ** 2.15 * 1.10; e = (e * w)[..., None]; return img * (1 - e * np.clip(c.mean(2, keepdims=True) * 6, 0, 1)) + c * e
OL = (((88.793, 7.407), (81.283, 6.350)), ((88.793, 7.407), (85.190, -1.943)), ((81.283, 6.350), (83.002, -.299)), ((83.002, -.299), (84.053, -1.202)), ((84.053, -1.202), (85.190, -1.943)), ((85.190, -1.943), (86.939, -9.670)), ((83.002, -.299), (78.634, -8.202)), ((86.939, -9.670), (78.634, -8.202)))
def arc(a, b, n=60, cut=.0): p, q = E.radec(*a), E.radec(*b); v = np.linspace(cut, 1 - cut, n)[:, None]; P = p * (1 - v) + q * v; return P / np.linalg.norm(P, axis=1, keepdims=True) * 1e6
def orion(t):
    R = memo('R0', N.hor2eq); m = R.T @ E.radec(*M42); my, mp = math.degrees(math.atan2(m[0], m[1])), math.degrees(math.asin(m[2])); u = N.ease((t - 35.6) / 4.6); F0 = 57 - 2.0 * sm((t - 29.5) / 6); F1 = .43; f = F0 * (F1 / F0) ** u; v = max(0.0, (t - 39.4) / 3.6); f *= 1 - .34 * v ** 1.3 if v > 0 else 1; k = min(1.0, max(0, (f - .43) / (55 - .43))) ** 1.3; p0, y0 = 25.0 + 1.5 * sm((t - 29.5) / 6), -1.5; tz = -.018 * sm((t - 39.0) / 4); p, y = mp + .02 + (p0 - mp) * k, my + tz + (y0 - my) * k; c = cam(N.pitch(p, f, N.cam_vil(N.HOOK)[0], y))
    br = sm((f - 2.0) / 14); img, s = night(c, R, haze=sm((f - .8) / 10) * .9 + .1, stars=sm((f - .8) / 4), bright=br)
    img = nebula(img, s, f, .20 * sm((t - 38.6) / 4.4), sm((30 - f) / 24))
    x, y, z = at(s, *SIR)
    if z > 0 and br > 0: sir_star(img, x, y, t, 2.0 * br)
    q = sm((t - 30.4) / 1.4) * (1 - sm((t - 35.5) / .7)); o0 = s[0]
    if q > 0:
        for i, (a, b) in enumerate(OL): g = np.clip((sm((t - 30.4 - i * .10) / .8) * 1.05 - np.linspace(0, 1, 60)) * 14, 0, 1); belt = i in (3, 4); E.thread(img, s, o0 + arc(a, b, cut=.06), g * q * (.34 + (.9 * sm((t - 32.0) / .5) if belt else 0)), col=(.55, .76, 1), sig=1.3 + .5 * belt, halo=.10)
        g = sm((t - 33.0) / 1.5); P = arc((83.002, -.299), SIR, 240, .012); v = np.linspace(0, 1, 240); w = np.clip((g * 1.03 - v) * 20, 0, 1) * (.38 + .9 * np.exp(-((v - (t * .75 % 1.25)) / .05) ** 2)) * q * (v > .16); E.thread(img, s, o0 + P, w * 1.1, col=(1, .78, .40), sig=1.5, halo=.14)
    if f > 8: g = pano('panoA', 'panoA', c); img = under(img, g)
    frost(img, t, g=sm((f - 14) / 20)); LAB['neb'] = f; LAB['sir'] = (x, y); return post(img, t, expo=1.25, sat=1.12 + .04 * u, bloom=.5 - .15 * u)
# ------------------------------------------------------------------ 5. Юпітер і Марс
AF = 111.0
def forest(t):
    R = memo('RF', lambda: N.hor2eq(AF)); T = memo('TF', lambda: A.Time.Make(*UT0)); ob = A.Observer(50.45, 30.52, 170); zf = N.ease((t - 44.9) / 2.0); D = memo('pl', lambda: {b: (lambda e: E.radec(e.ra * 15, e.dec))(A.Equator(getattr(A.Body, b), T, ob, False, True)) for b in ('Jupiter', 'Mars')})
    f = 61 - 4 * sm((t - 42) / 4); f = f * (22 / 57) ** zf; p = lp(23.0 + 2 * sm((t - 42) / 4), 31.6, zf); y = -.3 * zf; c = cam(N.pitch(p, f, (0, 0, 1.7), y)); img, s = night(c, R, gain=1 - .35 * zf); P = {}
    for b, r0, r1, end, col in (('Jupiter', 2.2, 255, (742, 610), (1, .93, .80)), ('Mars', 1.7, 176, (330, 1235), (1, .52, .26))):
        x, yy, z = E.project(s, s[0] + D[b] * 1e6); x, yy = float(x[0]), float(yy[0]); g = N.ease((t - 45.1) / 2.1); r = r0 * (r1 / r0) ** g * (1 + .012 * (t - 47)); x, yy = lp(x, end[0], g), lp(yy, end[1], g); P[b] = (x, yy, r); q = 1 - sm((r - 14) / 40)
        if q > 0: C.star(img, x, yy, (2.0 if b == 'Jupiter' else 1.5) * (1 + .6 * sm((r - 3) / 20)), F3(col) * (.9 + .1 * math.sin(t * 2)) * q, .8 * q)
        if r > 5:
            k = c[4]; Dz = 1000.0; Cc = c[0] + c[1] * Dz + c[2] * (x - W / 2) * Dz / k - c[3] * (yy - H / 2) * Dz / k; n = E.nrm(Cc - c[0]); ph = math.radians(7 if b == 'Jupiter' else 31); sd = -n * math.cos(ph) + (-c[2] * .75 - c[3] * .66) * math.sin(ph); q2 = sm((r - 5) / 25)
            ax = R.T @ (lambda v: np.array([v.x, v.y, v.z]))(A.RotationAxis(getattr(A.Body, b), T).north); zf_ = ax; Q = np.stack([E.nrm(np.cross(zf_, [0.3, 1, .1])), np.zeros(3), zf_]); Q[1] = np.cross(Q[2], Q[0]); nm = 'jupiter' if b == 'Jupiter' else 'mars'; tex = memo('t_' + nm, lambda: lin(os.path.join(SA.TX, nm + '.jpg'), 2.9 if b == 'Jupiter' else 2.1)); flat = memo('flat', lambda: np.ascontiguousarray(np.tile(F3([0, 0, 1]), (4, 4, 1)))); nor = memo('n_' + nm, lambda: np.ascontiguousarray(cv2.imread(os.path.join(SA.TX, 'mars_normal.jpg'))[..., ::-1].astype(F3) / 127.5 - 1)) if b == 'Mars' else flat
            sp_ = -(.10 if b == 'Jupiter' else .06) * (t - 46) + (1.0 if b == 'Jupiter' else 2.4); Q = E.rz(-sp_) @ Q; tmp = img.copy(); Rr = r * Dz / k * float(np.linalg.norm(Cc - c[0])) / Dz * .999; R26.k_moon(tmp, np.ascontiguousarray(c[0] - Cc), *[np.ascontiguousarray(v) for v in (c[1], c[2], c[3])], k, Rr, np.ascontiguousarray(Q), tex, nor, np.ascontiguousarray(E.nrm(sd)), np.zeros(3), 1.35 if b == 'Jupiter' else 1.35, 0.0, 1.3); yl, xl = np.ogrid[:H, :W]; mu = np.sqrt(np.clip(1 - ((xl + .5 - x) ** 2 + (yl + .5 - yy) ** 2) / (r * r), 0, 1)).astype(F3)[..., None]; tmp = np.where(mu > 0, tmp * (.30 + .74 * mu ** .6), tmp); img = img * (1 - q2) + tmp * q2
            yy_, xx_ = np.ogrid[:H, :W]; dd = np.sqrt((xx_ + .5 - x) ** 2 + (yy_ + .5 - yy) ** 2) / r; img += (np.where(dd > 1, np.exp(-(dd - 1) / .018) * .05 + np.exp(-(dd - 1) / .35) * .025, 0) * q2)[..., None].astype(F3) * F3((1, .9, .75) if b == 'Jupiter' else (1, .62, .42))
            if b == 'Jupiter' and r > 30:      # чотири супутники — справжні місця на цю мить
                J = A.JupiterMoons(T)
                for m, cl, sz in ((J.io, (1, .9, .55), 1.0), (J.europa, (.95, .93, .88), .9), (J.ganymede, (.82, .78, .72), 1.3), (J.callisto, (.6, .57, .53), 1.2)):
                    v = R.T @ np.array([m.x, m.y, m.z]) * 149597870.7 / 71492; mx, my, mz = x + (v @ c[2]) * r, yy - (v @ c[3]) * r, v @ n
                    if -40 < mx < W + 40 and -40 < my < H + 40 and (mz < 0 or math.hypot(mx - x, my - yy) > r): rr = r * .026 * sz; E.points(img, [mx], [my], max(.9, rr * .62), F3(cl) * 1.25 * q2)
    if zf < .999: a = pano('forest', 'forest', c); img = under(img, a, 1.1)
    frost(img, t, g=1 - zf); LAB['jup'] = P['Jupiter']; LAB['mars'] = P['Mars']; return post(img, t, bloom=.5)
# ------------------------------------------------------------------ 6. Сатурн сідає
def sat_sprite():
    p = os.path.join(WK, 'saturn_sprite.npy')
    if os.path.exists(p): return np.load(p)
    ax, sun, los = SA.axes(); c = E.cam_dir((0, 0, 0), (0, 1, 0), (0, 0, 1), 15.0); a, b = SA.saturn(np.zeros((H, W, 3), F3), c, np.array([0, 100.0, 0]), 2.75, ax, sun, 0); s = np.concatenate([a, b], -1).astype(F3); np.save(p + '.tmp.npy', s); os.replace(p + '.tmp.npy', p); return s
def saturn(t):
    v = (t - 49.7) / 7.0; c = cam(SA.cam(2.5)[:3] + (15.0 - .7 * v,)); zk = c[4] / cam(SA.cam(2.5)[:3] + (15.0,))[4]; R = memo('RS', lambda: N.hor2eq(SA.AZ, SA.UT)); img = np.zeros((H, W, 3), F3); E.sky(img, rot(R, c), gain=2.2, band=0); yy = np.linspace(0, 1, H, dtype=F3)[:, None, None]; u = max(0, min(1, (t - 50.0) / 6.0)); u = u * (.55 + .45 * u); X, Y = 330 + 770 * u, 850 + 770 * u * .824; up = 1 - sm((Y - 960) / 330)
    img = img * (1 - .5 * yy) + F3((.004, .008, .022)) * (1 - yy) + F3((.050, .052, .070)) * yy ** 2 * (.45 + .55 * up); s = cv2.warpAffine(memo('sat', sat_sprite), F3([[zk, 0, X - W / 2 * zk], [0, zk, Y - H / 2 * zk]]), (W, H), flags=cv2.INTER_LINEAR); y2 = np.clip((yy - .30) / .35, 0, 1); tint = F3((1.0, .90, .74)) * (1 - y2) + F3((1.0, .66, .38)) * y2; a = s[..., :3] * tint; img = img * (1 - s[..., 3:]) + a * 1.45
    g = cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 42); img += cv2.resize(g, (W, H)) * .30; A_, B_ = pano('saturn_a', 'saturn', c), pano('saturn_b', 'saturn', c); A_ = A_.copy(); A_[..., :3] += B_[..., :3] * (.10 + .95 * up) * F3((1, 1 - .12 * (1 - up), 1 - .3 * (1 - up))); img = under(img, A_); frost(img, t, 200, 1.3, (1, .9, .8)); LAB['sat'] = (X, Y); return post(img, t, expo=1.2, bloom=.35, thr=.8, sat=1.08, vig=.22)
# ------------------------------------------------------------------ 7. сходить Місяць
def moonrise(t):
    v = (t - 56.7) / 4.0; q = N.STILL['moon']; c = cam(q[:3] + (2.9 - .12 * v,)); T = memo('TM', lambda: A.Time.Make(2026, 12, 31, 23, 57, 0)); R = memo('RM', lambda: N.hor2eq(113.8, (2026, 12, 31, 23, 57, 0))); img = np.zeros((H, W, 3), F3); E.sky(img, rot(R, c), gain=3.0, band=0); yy = np.linspace(0, 1, H, dtype=F3)[:, None, None]; img = img + F3((.004, .008, .020)) * (1 - yy) + F3((.030, .034, .050)) * yy; u = max(0, min(1.08, (t - 56.7) / 3.7)); X, Y = lp(395, 690, u), lp(1010, 655, u); up = sm((980 - Y) / 280)
    m = memo('mv', lambda: (lambda g, h: (R.T @ E.nrm([g.x, g.y, g.z]), R.T @ E.nrm([h.x - g.x, h.y - g.y, h.z - g.z]), 1737.4 / (math.sqrt(g.x ** 2 + g.y ** 2 + g.z ** 2) * 149597870.7), R.T @ (lambda n: np.array([n.x, n.y, n.z]))(A.RotationAxis(A.Body.Moon, T).north)))(A.GeoVector(A.Body.Moon, T, True), A.GeoVector(A.Body.Sun, T, True)))
    d, sd, ar, no = m; k = c[4]; Cc = c[1] * 100 + c[2] * (X - W / 2) * 100 / k - c[3] * (Y - H / 2) * 100 / k; n = E.nrm(Cc); x = -d; z = E.nrm(no - x * (no @ x)); yv = np.cross(z, x); Q = np.stack([x, yv, z])       # справжні північ і бік освітлення
    # повернути систему Місяця з його справжнього напряму на показане місце (частки градуса)
    tex = memo('mt', lambda: lin(os.path.join(WK, '..', 'moon', 'color8k.png'), 1.7)); nm = memo('mn', moon_normals); Rr = math.sin(ar) * float(np.linalg.norm(Cc)); tmp = np.zeros_like(img); R26.k_moon(tmp, np.ascontiguousarray(-Cc), *[np.ascontiguousarray(w) for w in (c[1], c[2], c[3])], k, Rr, np.ascontiguousarray(Q), tex, nm, np.ascontiguousarray(E.nrm(sd)), np.ascontiguousarray(-n), 2.3, .013, 1.0); r = math.tan(ar) * k; yp, xp = np.ogrid[:H, :W]; dd = np.sqrt((xp + .5 - X) ** 2 + (yp + .5 - Y) ** 2).astype(F3); disc = np.clip(r - dd + .5, 0, 1)[..., None]; al = np.clip((1250 - np.arange(H, dtype=F3)) / 750, 0, 1)[:, None, None]; tint = F3((1.0, .62, .34)) * (1 - al) + F3((1.0, .88, .70)) * al; img = img * (1 - disc) + tmp * tint * disc
    g = cv2.GaussianBlur(cv2.resize(tmp * tint, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 30); img += cv2.resize(g, (W, H)) * .55; A_, B_ = pano('moon_a', 'moon', c).copy(), pano('moon_b', 'moon', c); A_[..., :3] += B_[..., :3] * .9 * up; img = under(img, A_); frost(img, t, 160, 1.0); LAB['moon'] = (X, Y); return post(img, t, expo=1.25, bloom=.5, thr=.8)
def moon_normals():
    d = np.load(os.path.join(WK, '..', 'moon', 'ldem16.npy'), mmap_mode='r'); a = cv2.resize(np.asarray(d, F3), (4096, 2048), interpolation=cv2.INTER_AREA); st = 1737400 * math.pi / 2048; la = np.radians(90 - (np.arange(2048) + .5) / 2048 * 180)[:, None]; gx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2 / (st * np.maximum(np.cos(la), .1)); gy = -(np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2 / st; n = np.stack([-gx * 1.6, -gy * 1.6, np.ones_like(gx)], -1).astype(F3); return np.ascontiguousarray(n / np.linalg.norm(n, axis=-1, keepdims=True))
# ------------------------------------------------------------------ 8. Венера й світанок
AC = 139.0
def clock(t): return lp(4 * 60 + 38, 7 * 60 + 2, sm((t - 60.0) / 7.8) * .55 + .45 * min(1, max(0, (t - 60.0) / 7.6)))
def venus(t):
    M = clock(t); T = A.Time.Make(2027, 1, 1, 0, 0, 0).AddDays((M - 120) / 1440); R0 = N.hor2eq(AC, (2027, 1, 1, 2, 0, 0)); an = 2 * math.pi * 1.0027379 * (M - 240) / 1440; ob = A.Observer(50.45, 30.52, 170); u = (t - 60) / 8.5; c = cam(N.pitch(13.5 + 1.0 * sm(u), 60 - 3.5 * sm(u), (0, 0, 2.0)))
    pn = np.array(A.Rotation_EQD_EQJ(T).rot).T @ np.array([0, 0, 1.0]); R = E.rot_axis(pn, an) @ R0; su = A.Equator(A.Body.Sun, T, ob, True, True); hs = A.Horizon(T, ob, su.ra, su.dec, A.Refraction.Airless); d = sm((hs.altitude + 19) / 10.5); img, s = night(c, R, gain=1 - .55 * d, bright=1 - .4 * d)
    yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; v = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; n = np.sqrt(sum(q * q for q in v)); al = np.degrees(np.arcsin(np.clip(v[2] / n, -1, 1))); az = np.degrees(np.arctan2(v[0], v[1])) + AC; da = az - hs.azimuth; h = np.clip(al, 0, 90); az_ = np.exp(-(da / 62) ** 2); cl = E.lut_ if 0 else None
    img += (d ** 1.7 * (np.exp(-h / 22)[..., None] * F3((.050, .105, .26)) + F3((.010, .026, .085)) + (np.exp(-h / 5.0) * az_)[..., None] * F3((1.05, .40, .13)) + (np.exp(-((h - 9.5) / 6.5) ** 2) * az_)[..., None] * F3((.25, .105, .12)))).astype(F3)
    for b in ('Moon', 'Venus'):
        e = A.Equator(getattr(A.Body, b), T, ob, True, True); hz = A.Horizon(T, ob, e.ra, e.dec, A.Refraction.Normal); x, y = at_local(c, hz.azimuth - AC, hz.altitude); LAB[b.lower()] = (x, y)
        if b == 'Venus': k = sm((hz.altitude - 1.5) / 4); C.star(img, x, y, (1.75 + .07 * math.sin(t * 7)) * (.6 + .4 * k), F3((1, .93 - .12 * (1 - k), .82 - .3 * (1 - k))) * (.55 + .5 * k), 1.0)
        elif -80 < x < W + 80 and y < H:
            su_ = at_local(c, hs.azimuth - AC, hs.altitude); g = A.GeoVector(A.Body.Moon, T, True); h_ = A.GeoVector(A.Body.Sun, T, True); L = (R.T @ E.nrm([h_.x - g.x, h_.y - g.y, h_.z - g.z])); k = c[4]; Cc = c[1] * 100 + c[2] * (x - W / 2) * 100 / k - c[3] * (y - H / 2) * 100 / k; r = 15.5; Rr = r * 100 / k * .5; nn = E.nrm(Cc); Q = np.stack([-nn, np.cross(E.nrm(np.array([0, 0, 1.0]) - nn * nn[2]), -nn), E.nrm(np.array([0, 0, 1.0]) - nn * nn[2])]); tmp = np.zeros_like(img); R26.k_moon(tmp, np.ascontiguousarray(-Cc), *[np.ascontiguousarray(w) for w in (c[1], c[2], c[3])], k, Rr * float(np.linalg.norm(Cc)) / 100, np.ascontiguousarray(Q), memo('mt', lambda: lin(os.path.join(WK, '..', 'moon', 'color8k.png'), 1.7)), memo('flat', lambda: np.ascontiguousarray(np.tile(F3([0, 0, 1]), (4, 4, 1)))), np.ascontiguousarray(E.nrm(L)), np.ascontiguousarray(-nn), 7.0, .02, 1.0); g = cv2.GaussianBlur(tmp, (0, 0), 22); g2 = cv2.GaussianBlur(tmp, (0, 0), 70); img += tmp * F3((1, .95, .86)) + g * .9 + g2 * 1.6
    A_, B_ = pano('church_a', 'church', c).copy(), pano('church_b', 'church', c); A_[..., :3] = A_[..., :3] * (1 - .15 * d) + B_[..., :3] * d ** 1.5 * 1.25; img = under(img, A_); frost(img, t, 200, 1 - .3 * d); LAB['clock'] = M; return post(img, t, expo=1.2, bloom=.5)
# ------------------------------------------------------------------ 9. фінал: загадайте бажання
def final(t):
    u = N.ease((t - 68.2) / 7.5); q = N.cam_vil(0); c = cam(N.pitch(lp(15.5, 33, u), 60 + 3 * u, q[0], -1.5 * u)); img, s = night(c, memo('R0', N.hor2eq)); x, y, z = at(s, *SIR); sir_star(img, x, y, t, 2.0)
    for t0, a, b, g in ((70.0, (99.0, 4.5), (91.5, -17.0), 1.0),):          # метеор між Сіріусом і Оріоном
        k = (t - t0) / .95
        if 0 < k < 1.6: n = 200; v = np.linspace(0, 1, n); P = arc(a, b, n); hd = min(1.0, k); w = np.clip((hd - v) * 60, 0, 1) * np.exp(-np.maximum(hd - v, 0) / .22) * (1 - sm((k - .9) / .7)); E.thread(img, s, s[0] + P, 3.4 * w * np.sin(np.pi * np.clip(v * .9 + .1, 0, 1)) ** .5, col=np.stack([.55 + .45 * v, .95 - .15 * v, .85 - .35 * v], 1), sig=1.9, halo=.18)
        if 0 < k < 1: x, y, z = E.project(s, s[0] + arc(a, b, 200)[int(k * 199)]); C.star(img, float(x[0]), float(y[0]), 1.5 * math.sin(math.pi * k) ** .5, (.9, 1, .9), .3)
    img = under(img, pano('panoB', 'panoB', c)); img = smokes(img, c, t + 20); frost(img, t); return post(img, t)
S = [(0, village), (20.95, prism), (24.75, sirius), (29.6, orion), (42.25, forest), (49.75, saturn), (56.75, moonrise), (60.15, venus), (68.25, final), (78.6, None)]; XF = .38
def frame(t):
    LAB.clear(); i = max(k for k, s in enumerate(S[:-1]) if s[0] <= t)
    for j in (i, i + 1):
        if 0 < j < len(S) - 1 and abs(t - S[j][0]) < XF: a = S[j - 1][1](t); b = S[j][1](t); w = sm((t - S[j][0] + XF) / (2 * XF)); return a * (1 - w) + b * w
    return S[i][1](t)
def write(p, a, q): cv2.imwrite(p + '.tmp.jpg', E.to_u8(a)[..., ::-1], [1, q]); os.replace(p + '.tmp.jpg', p)
if __name__ == '__main__':
    if sys.argv[1] == 'range':
        d = os.path.join(WK, 'frames'); os.makedirs(d, exist_ok=True); os.makedirs(WK + '/lab', exist_ok=True)
        for f in range(round(float(sys.argv[2]) * 30), round(float(sys.argv[3]) * 30)):
            p = os.path.join(d, f'f_{f:05d}.jpg')
            if os.path.exists(p): continue
            a = frame(f / 30); json.dump(LAB, open(f'{WK}/lab/{f:05d}.json', 'w')); write(p, a, 96)
        print('ok', sys.argv[2:])
    else:
        import time; os.makedirs(WK + '/test', exist_ok=True)
        for a in sys.argv[1:]: t0 = time.time(); im = frame(float(a)); write(f'{WK}/test/{float(a):05.1f}.jpg', im, 92); print(a, round(time.time() - t0, 1), {k: v if not isinstance(v, tuple) else tuple(round(q) for q in v) for k, v in LAB.items()}, flush=True)

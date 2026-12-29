# Затемнення зблизька: корона (corona.npy), Місяць зі справжнім обрисом (LOLA) і попелястим світлом, протуберанці, «чотки Бейлі», діамантове кільце
import os, sys, math, numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'year2026'), ('..', 'events2026', 'd3'), ('.',))]
import eng as E
from scipy.ndimage import map_coordinates
from eng import W, H, sm
F3 = np.float32; K = os.path.join(HERE, '..', '..', 'work', 'samesize'); MW = os.path.join(HERE, '..', '..', 'work', 'moon'); S = {}; RM = 9.0
def memo(k, f):
    if k not in S: S[k] = f()
    return S[k]
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def limb():
    """обрис Місяця: висота краю (частка радіуса) за кутом 0…2π, лібрація 0"""
    def g():
        d = np.load(os.path.join(MW, 'ldem16.npy'), mmap_mode='r'); h, w = d.shape; a = np.linspace(0, 2 * np.pi, 7200, endpoint=False); o = np.full(7200, -9e3)
        for e in np.radians(np.linspace(-6, 6, 25)):      # найвище вздовж променя зору біля краю
            x, y, z = np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.full_like(a, np.sin(e)); lat = np.arcsin(y); lon = np.arctan2(x, z); v = d[np.clip(((np.pi / 2 - lat) / np.pi * h).astype(int), 0, h - 1), ((lon + np.pi) / (2 * np.pi) * w).astype(int) % w].astype(float); o = np.maximum(o, (1737.4e3 + v) * np.cos(e) - 1737.4e3)
        return ((o - o.mean()) / 1737.4e3).astype(F3)
    return memo('limb', g)
def moonface(n=2200):
    """видимий бік (ортографічно), лінійно; для попелястого світла"""
    def g():
        t = cv2.imread(os.path.join(MW, 'color16k.jpg')); t = cv2.resize(t, (8192, 4096), interpolation=cv2.INTER_AREA)[..., ::-1].astype(F3) / 255; y, x = np.mgrid[:n, :n].astype(F3); x = (x + .5) / n * 2 - 1; y = 1 - (y + .5) / n * 2; q = x * x + y * y; z = np.sqrt(np.clip(1 - q, 0, 1)); lat = np.arcsin(np.clip(y, -1, 1)); lon = np.arctan2(x, np.maximum(z, 1e-4)); return cv2.remap(t, ((lon + np.pi) / (2 * np.pi) * 8192).astype(F3), ((np.pi / 2 - lat) / np.pi * 4096).astype(F3), cv2.INTER_CUBIC) ** 2.0
    return memo('face', g)
PROM = ((18, 6, .055, 1), (203, 9, .075, 2), (228, 4, .035, 3), (331, 7, .05, 4), (96, 5, .03, 5))      # протуберанці: кут°, ширина°, висота (R Сонця)
def eclipse(cx, cy, rs, ratio=1.045, dx=0.0, dy=0.0, cor=1.0, rot=0.0, shine=.012, photo=1.0, chrom=1.0, bg=None, face=True, spread=1.0, seed=0, contrast=1.0, mrot=0.0):
    """cx, cy — центр Сонця (пікс.), rs — його радіус; ratio — Місяць/Сонце; dx, dy — зсув центра Місяця (у радіусах Сонця); cor — яскравість корони; photo — яскравість фотосфери"""
    img = np.zeros((H, W, 3), F3) if bg is None else bg; yy, xx = np.mgrid[:H, :W].astype(F3); x = (xx + .5 - cx) / rs; y = -(yy + .5 - cy) / rs; r = np.sqrt(x * x + y * y); th = np.arctan2(y, x); mx, my = x - dx, y - dy; rm = np.sqrt(mx * mx + my * my); tm = np.arctan2(my, mx); L = limb(); ed = ratio * (1 + L[((tm - mrot) / (2 * np.pi) * 7200).astype(int) % 7200]); out = np.clip((rm - ed) * rs + .5, 0, 1)      # 1 — не закрито Місяцем
    if cor > 0:
        M = memo('cor', lambda: np.load(os.path.join(K, 'corona.npy'))); NT, NR = M.shape; P = memo('corw', lambda: np.concatenate([M, M[:8]], 0)); a = ((-(th - rot)) % (2 * np.pi)) / (2 * np.pi) * NT; b = np.log(np.maximum(r / spread + (1 - 1 / spread), 1.0)) / math.log(RM) * (NR - 1); s = cv2.remap(P, b.astype(F3), a.astype(F3), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); q = np.maximum(r, 1.0); fall = 1.05 * q ** -11.0 + .36 * q ** -4.4 + .034 * q ** -2.1; v = fall * np.exp(s * contrast * 1.12) * cor * out; t = np.clip(v, 0, 1)[..., None]; img += v[..., None] * (F3((.86, .93, 1.06)) * (1 - t) + F3((1.0, .985, .95)) * t)
    if chrom > 0:      # хромосфера: тонкий рожевий край; протуберанці — полум'яні арки
        rr = r - 1; c = np.exp(-np.maximum(rr, 0) / .0065) * (rr > -.01); deg = np.degrees(th - rot) % 360; pr = np.zeros_like(r)
        for i, (a0, w0, h0, sd) in enumerate(PROM):
            d = (deg - a0 + 180) % 360 - 180; m = (np.abs(d) < w0 * 2.2) & (rr > -.012) & (rr < h0 * 1.7)
            if not m.any(): continue
            u = d[m] / w0; z = rr[m] / h0; rg = memo(('pn', sd), lambda: cv2.GaussianBlur(np.random.default_rng(sd).random((160, 160)).astype(F3), (0, 0), 2.2)); nn = map_coordinates(rg, [(z * 34 + 20 + seed * .02) % 159, (u * 22 + z * 9 + 60) % 159], order=1); nn = (nn - .5) * 7; top = 1 - .55 * u * u + .55 * nn; arch = np.exp(-((z - .75 * np.sqrt(np.clip(1 - (u / 1.1) ** 2, 0, 1))) / (.20 + .10 * nn)) ** 2) * (np.abs(u) < 1.1); pr[m] += (np.clip((top - z) / .5, 0, 1) * np.exp(-np.abs(u) * 1.1) * .55 * np.clip(.6 + nn, 0, 2) + arch * np.clip(.7 + nn, 0, 2)) * (z > -.1)
        img += ((c * .9 + pr * 1.25) * out * chrom)[..., None] * F3((1.0, .20, .30))
    if photo > 0:
        lim = np.clip((1 - r) * rs + .5, 0, 1); mu = np.sqrt(np.clip(1 - np.minimum(r, 1) ** 2, 0, 1)); img += (lim * out * (.45 + .55 * mu) * photo)[..., None] * F3((1.0, .97, .90))
    if face and shine > 0: n = 2200; f = moonface(); ins = 1 - out; sc = n / 2 / ratio; ca, sa = math.cos(mrot), math.sin(mrot); u, v = mx * ca + my * sa, -mx * sa + my * ca; t = cv2.remap(f, (n / 2 + u * sc).astype(F3), (n / 2 - v * sc).astype(F3), cv2.INTER_AREA if rs < 300 else cv2.INTER_LINEAR); img[:] = img * out[..., None] + t * (ins * shine)[..., None] * F3((.80, .92, 1.12))
    else: img *= out[..., None]
    return img
def glare(img, x, y, L, size=1.0):
    """сяйво дуже яскравої точки: м'який спад і кілька тонких нерівних променів, як у справжній камері"""
    yy, xx = np.ogrid[:H, :W]; dx, dy = (xx + .5 - x).astype(F3), (yy + .5 - y).astype(F3); d = np.sqrt(dx * dx + dy * dy) / size; a = np.arctan2(dy, dx); r = np.random.default_rng(3); st = np.zeros_like(d)
    for k in range(15): a0, w, l = r.uniform(-3.14, 3.14), r.uniform(.004, .012), r.uniform(.3, 1.0); q = np.abs((a - a0 + np.pi) % (2 * np.pi) - np.pi); st += l * np.exp(-(q / (w + 1.2 / (d + 8))) ** 2) * np.exp(-d / (170 * l + 60))
    g = 1.3 / (1 + (d / 14) ** 2.3) + .13 / (1 + (d / 52) ** 2.2) + .0045 / (1 + (d / 300) ** 1.9) + st * .017; img += (g * L)[..., None] * F3((1.0, .96, .88))
def pk(t, ks): from scipy.interpolate import PchipInterpolator; a = np.array(ks, float); return float(PchipInterpolator(a[:, 0], a[:, 1])(np.clip(t, a[0, 0], a[-1, 0])))
def hook(t):
    """0…4: діамантове кільце гасне, розкривається корона; наприкінці — наїзд на Місяць"""
    z = math.exp(pk(t, ((-.5, 0), (2.7, .07), (3.35, .24), (4.3, 1.15)))); rs = 292 * z; cx, cy = W / 2, H * .475 - 12 * z; k = pk(t, ((-.2, 0), (1.15, 1), (5, 1))); dx, dy = -.0385 * (1 - k) - .002, -.0235 * (1 - k); cor = pk(t, ((-.3, .42), (.5, .80), (1.5, 1.12), (4, 1.12))); img = np.zeros((H, W, 3), F3); r = np.random.default_rng(2); n = 220; q = r.uniform(0, W, n), r.uniform(0, H, n); E.points(img, q[0], q[1], r.choice([.6, .8, 1.1], n, p=[.7, .24, .06]), (r.pareto(1.7, n) * .03).clip(0, .5)[:, None] * F3((.95, .97, 1)))
    eclipse(cx, cy, rs, ratio=1.040, dx=dx, dy=dy, cor=cor, rot=.02 * t, photo=60 * (t < 1.4), chrom=1.0, shine=.018 + .05 * ease((t - 2.4) / 1.6), bg=img, contrast=1.0, mrot=0.0); L = 5.4 * max(0.0, 1 - max(t, 0) / .95) ** 1.6
    if L > .01: a = math.atan2(-dy, -dx); glare(img, cx + rs * .992 * math.cos(a), cy - rs * .992 * math.sin(a), L, 1.35)
    return E.post(img, seed=int(t * 30), expo=1.22, bloom=.30, thr=1.1, sat=1.05, vig=.22, grain=.006), {}
def ring(t):
    """36,4…41,8: Місяць далі — Місяць менший: замість корони лишається сонячне кільце"""
    my = pk(t, ((36.2, 0), (36.9, 0), (39.15, 600), (40.6, 1050), (42, 1120))); ratio = 1.040 - .040 * my / 600; rs = 300 * (1 + .012 * (t - 36.4)); cx, cy = W / 2, H * .47; o = float(np.clip((1.0055 - ratio) / .0125, 0, 1)); o = o * o * (3 - 2 * o); img = np.zeros((H, W, 3), F3); r = np.random.default_rng(6); n = 220; E.points(img, r.uniform(0, W, n), r.uniform(0, H, n), .7, (r.pareto(1.7, n) * .03).clip(0, .5)[:, None] * (1 - .9 * o) * F3((.95, .97, 1)))
    eclipse(cx, cy, rs, ratio=ratio, cor=1.10 * (1 - o) ** 1.5, rot=1.2, photo=1.0 + 2.6 * o, chrom=(1 - o), shine=.018, bg=img)
    if o > 0: yy, xx = np.ogrid[:H, :W]; d = np.abs(np.sqrt((xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2) - rs * (1 + ratio) / 2).astype(F3); img += ((.16 / (1 + (d / 16) ** 1.9) + .030 / (1 + (d / 90) ** 2)) * o)[..., None] * F3((1, .88, .68))
    return E.post(img, seed=int(t * 30), expo=1.18, bloom=.28, thr=1.1, sat=1.06, vig=.22, grain=.006), {'my': my}
if __name__ == '__main__':
    a = []
    for kw in (dict(ratio=1.045), dict(ratio=1.03, dx=-.030, dy=-.020, photo=60), dict(ratio=.93, photo=6, cor=.0)):
        i = eclipse(W / 2, H * .46, 285, **kw); 
        if kw.get('dx'): glare(i, W / 2 + 285 * .83, H * .46 - 285 * .55, 6)
        a.append(cv2.resize(E.to_u8(E.post(i, expo=1.25, bloom=.35, thr=1.2, sat=1.05, vig=.2, grain=.005))[..., ::-1], None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1], np.hstack(a), [1, 93])

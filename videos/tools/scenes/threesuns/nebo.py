# Небо зимового ранку з гало (halo.py), краєвид із Blender, імла за глибиною й висотою, іскри «діамантового пилу»
import os, sys, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'lastsunset'), ('..', 'newyear2027'), ('..', 'quadrantids'), ('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import eng as E, tcam as T
from eng import W, H, sm, nrm
from scipy.interpolate import PchipInterpolator
F3 = np.float32; K = os.path.join(HERE, '..', '..', 'work', 'threesuns'); S = {}
def memo(k, f):
    if k not in S: S[k] = f()
    return S[k]
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def pk(t, ks): a = np.array(ks, float); return float(PchipInterpolator(a[:, 0], a[:, 1])(np.clip(t, a[0, 0], a[-1, 0])))
def cam(yaw, p, fov, roll=0.0): return E.cam_dir((0, 0, 0), T.d(yaw, p), (0, 0, 1), fov, roll)
def rays(c): yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; d = np.stack([c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)], -1); n = np.sqrt((d * d).sum(-1)); return (d / n[..., None]).astype(F3), n.astype(F3)
def sky_tab(el, h0=1.46, km=.55):
    def g(): import zakhid as ZK; EL = np.radians(np.linspace(-4, 90, 377)); AZ = np.radians(np.linspace(0, 120, 241)); o = np.zeros((377, 241, 3), F3); ZK.k_sky(o, EL, AZ, ZK.V.TT(), math.radians(el), h0, km); return o
    return memo(('sky', el), g)
def noise(n=512, seed=4): return memo(('nz', seed), lambda: (lambda a: ((a - a.mean()) / a.std()).astype(F3))(sum(cv2.resize(np.random.default_rng(seed + k).random((2 ** (k + 2), 2 ** (k + 2))).astype(F3), (n, n), interpolation=cv2.INTER_CUBIC) * .55 ** k for k in range(6))))
def tri(a, n=511): a = np.mod(a, 2 * n); return (n - np.abs(a - n)).astype(F3)
def halo_map(el, w):
    """суміш кристалів: ваги plate, wide, rand, col"""
    def g(): q = np.load(os.path.join(K, f'halo_{el:g}.npz')); ax = np.abs((np.arange(1800) + .5) / 10 - 90); tl = (.16 + .84 / (1 + (np.maximum(ax - 23.6, 0) / 4.2) ** 2))[None, :, None]; B = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); m = sum(B(q[k], s) * v * (tl * 1.30 if k in ('plate', 'wide') else 1) for k, v, s in zip(('plate', 'wide', 'rand', 'col'), w, (3.4, 3.4, 5.0, 4.0))); l = m.mean(-1, keepdims=True); return np.maximum(l + (m - l) * .62, 0).astype(F3)
    return memo(('halo', el, w), g)
def halo(az, el, M): return cv2.remap(M, ((az + 90) * 10 - .5).astype(F3), ((el + 30) * 10 - .5).astype(F3), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
WT = (2.1, 5.8, .95, .42)
def angles(D, ys): return ((np.degrees(np.arctan2(D[..., 0], D[..., 1])) - ys + 180) % 360 - 180).astype(F3), np.degrees(np.arcsin(np.clip(D[..., 2], -1, 1))).astype(F3)
def heaven(c, t, D, el=T.EL, ys=T.YS, hk=1.0, sunk=1.0, sky=4.6, wt=WT, sat=1.30, warm=0.0):
    """чисте небо + гало; повертає небо, карту гало (окремо) й кут до Сонця"""
    az, e = angles(D, ys); tb = sky_tab(el); s = cv2.remap(tb, np.abs(az) * 2, (e + 4) * 4, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * sky; l = s.mean(-1, keepdims=True); s = np.maximum(l + (s - l) * sat, 0) * F3((1.10, .955, 1.06)); s = s * (1 + F3((.16, -.07, .02)) * np.exp(-np.clip(e - 1, 0, 90) / 6)[..., None]); an = np.degrees(np.arccos(np.clip(D @ T.d(ys, el).astype(F3), -1, 1)))
    s = s * (1 + warm * (F3((.62, -.10, -.02)) * np.exp(-np.clip(e, 0, 90) / 13)[..., None] + F3((.10, -.10, .10))))
    N = noise(); p = cv2.remap(N, tri(az * 3.1 + 6 * t + 300), tri(e * 9.0 + 200), cv2.INTER_LINEAR); p = np.clip(1 + .20 * p, .45, 1.7); h = halo(az, e, halo_map(el, wt)) * (p * hk * 150)[..., None]; h *= np.clip((an - 1.2) / 3.0, 0, 1)[..., None]
    veil = np.exp(-np.clip(e, 0, 90) / 14)[..., None]; s = s * 1.0 + veil * F3((.10, .085, .075)) * (.4 + 1.6 * np.exp(-an / 26))[..., None]
    g = 30 * np.exp(-(an / .50) ** 4) + 5.0 / (1 + (an / .85) ** 2.3) + .62 / (1 + (an / 3.0) ** 2.0) + .10 / (1 + (an / 11) ** 2.4); return s, h, g[..., None] * F3((1.0, .90, .74)) * sunk, an
def plate(name, c, D, n):
    def g():
        from look import rgba, chans
        p = lambda q: os.path.join(K, os.environ.get('LO', ''), f'{name}_{q}.exr'); a = np.nan_to_num(rgba(p('sky'))[0]).astype(F3); b = np.nan_to_num(rgba(p('sun'))[0][..., :3]).astype(F3); d = next(v for k_, v in chans(p('sky')).items() if 'Depth' in k_); return a, b, np.minimum(np.nan_to_num(d, posinf=1e6), 1e6).astype(F3)
    a, b, d = memo(('pl', name), g); PL = getattr(T, {'dol': 'PL'}.get(name, name.upper())); ph, pw = a.shape[:2]; h = cam(PL[0], PL[1], PL[2]); k = (ph / 2) / math.tan(math.radians(PL[2] / 2)); z = D @ h[1].astype(F3); zz = np.maximum(z, 1e-3); u = ((D @ h[2].astype(F3)) / zz * k + pw / 2 - .5).astype(F3); v = (-(D @ h[3].astype(F3)) / zz * k + ph / 2 - .5).astype(F3); it = cv2.INTER_CUBIC if c[4] > k * .8 else cv2.INTER_AREA; rm = lambda q, i: cv2.remap(q, u, np.minimum(v, ph - 2), i, borderMode=cv2.BORDER_CONSTANT); A = rm(a, it); return A[..., :3], rm(b, it), np.clip(A[..., 3:], 0, 1) * (z > 0)[..., None], rm(d, cv2.INTER_NEAREST) / np.maximum(z, 1e-3)
def land(c, t, el=T.EL, ys=T.YS, hk=1.0, name='dol', sunc=(1.0, .80, .56), skyc=(.30, .44, .74), sung=1.45, skyg=.62, fog=1.0, glint=1.0, D=None, cz=T.CZ, z0=-70.0, Hs=60.0, vis=26000.0, **kw):
    if D is None: D, n = rays(c)
    s, h, g, an = heaven(c, t, D, el, ys, hk, **kw); A, B, al, d = plate(name, c, D, None); m = al[..., 0] > .5; ds = np.where(m, d, 1e6).astype(F3)
    lit = np.maximum(A, 0) * F3(skyc) * skyg + np.maximum(B, 0) * F3(sunc) * sung
    # імла: проста за відстанню + шар туману в долині (густішає донизу), світиться проти Сонця
    zc = cz; dz = D[..., 2]; zp = zc + dz * ds; ro = .0016 * fog; x_ = np.clip(dz * ds / Hs, -7, 60); x_ = np.where(np.abs(x_) < 1e-3, 1e-3, x_); od = np.clip(ro * ds * math.exp(-(zc - z0) / Hs) * (1 - np.exp(-x_)) / x_, 0, 9) + ds / vis; N = noise(seed=9); q = cv2.remap(N, tri(D[..., 0] / np.maximum(D[..., 1], .1) * 330 + 3 * t + 200), tri(dz * 1500 + 600), cv2.INTER_LINEAR); od = od * np.clip(1 + .30 * q, .4, 2); tr = np.exp(-od)[..., None]
    fc = F3((.36, .47, .66)) * .62 + F3((1.0, .80, .58)) * (1.35 * np.exp(-an / 11) + .35 * np.exp(-an / 34))[..., None]; gr = lit * tr + fc * (1 - tr); hh = h * (1 - np.exp(-ds / 420))[..., None] * .55; gr = gr + hh + g * (1 - np.exp(-ds / 900))[..., None] * .30
    img = (s + h + g) * (1 - al) + gr * al + g * .10 * al
    if glint: sparks(img, c, t, el, ys, ds, glint, kw.get('wt', WT))
    return img, D, al, an
def sparks(img, c, t, el, ys, ds, k=1.0, wt=WT, n=15000, seed=5):
    """крижинки поруч із камерою: спалахують там, де повертають до нас Сонце, — у несправжніх Сонцях і на колі"""
    def g(): r = np.random.default_rng(seed); return r.random((n, 3)), r.uniform(.5, 3.2, n), r.uniform(0, 6.283, n), r.pareto(1.6, n) + .25, r.normal(0, 1, (n, 2))
    P, w, ph, b, dr = memo(('sp', seed, n), g); L = 44.0; X = np.stack([(P[:, 0] * L + (.55 + .15 * dr[:, 0]) * t) % L - L / 2, (P[:, 1] * L + .10 * dr[:, 1] * t) % L + .8, (P[:, 2] * L * .8 - .34 * t) % (L * .8) - 3.0], 1); yw = math.radians(ys); X = np.stack([X[:, 0] * math.cos(yw) + X[:, 1] * math.sin(yw), -X[:, 0] * math.sin(yw) + X[:, 1] * math.cos(yw), X[:, 2]], 1)
    x, y, z = E.project(c, X); ok = (z > .4) & (x > 0) & (x < W - 1) & (y > 0) & (y < H - 1); X, x, y, z, b_, w_, p_ = X[ok], x[ok], y[ok], z[ok], b[ok], w[ok], ph[ok]; r = np.linalg.norm(X, axis=1); vis = ds[y.astype(int), x.astype(int)] > r; D = (X / r[:, None]).astype(F3); az, e = angles(D, ys); h = halo(az[None], e[None], halo_map(el, wt))[0] * 150; m = h.mean(1); a = np.degrees(np.arccos(np.clip(D @ T.d(ys, el).astype(F3), -1, 1))); col = np.clip(h / np.maximum(m, 1e-6)[:, None], .25, 2.2) ** 1.3
    tw = np.clip(np.sin(t * w_ * 3.1 + p_), 0, 1) ** 26; l = tw * b_ * (np.minimum(m, 2.5) ** .75 * 2.4 + .055 + .9 * np.exp(-a / 6)) * k * vis / (1 + r / 26); sg = np.clip(.55 + 1.5 / r + .30 * np.minimum(l, 2), .5, 2.4); E.points(img, x, y, sg, col * np.minimum(l, 6)[:, None]); q = np.nonzero(l > 1.6)[0]
    for i in q[:14]: ray(img, float(x[i]), float(y[i]), min(1.2, l[i] * .22), col[i], .30 + .11 * min(3, l[i]))
def ray(img, x, y, L, col, s):
    R = int(26 * s) + 3; x0, x1, y0, y1 = int(max(0, x - R)), int(min(W, x + R)), int(max(0, y - R)), int(min(H, y + R))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F3); dx, dy = xx + .5 - x, yy + .5 - y; r = 0
    for a, l, w in ((8, 9, 1), (98, 9, 1), (53, 4, .5), (143, 4, .5)): q = math.radians(a); u = dx * math.cos(q) + dy * math.sin(q); v = -dx * math.sin(q) + dy * math.cos(q); r = r + w * np.exp(-np.abs(u) / (l * s)) * np.exp(-(v / (.8 * s)) ** 2)
    img[y0:y1, x0:x1] += (r * L)[..., None] * F3(col)
def post(img, t, **k): q = dict(expo=.86, bloom=.34, thr=.95, sat=1.10, vig=.22, grain=.006); q.update(k); return E.post(img, seed=int(t * 30), **q)
if __name__ == '__main__':
    import time; a = []
    for q in sys.argv[2:]:
        v = [float(z) for z in q.split(',')]; t0 = time.time(); c = cam(*v[:3]); i, *_ = land(c, 1.0 + (v[3] if len(v) > 3 else 0)); print(q, round(time.time() - t0, 1), flush=True); a.append(cv2.resize(E.to_u8(post(i, 1.0))[..., ::-1], (540, 960), interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1], np.hstack(a), [1, 93])

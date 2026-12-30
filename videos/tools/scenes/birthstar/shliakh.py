# Шлях світла: 43 світлові роки від Капелли до Землі серед справжніх зір (відстані — Гіппаркос), далі — нічна Україна; і Сонце: 8 хв 20 с до світанку
import os, sys, math, json, numpy as np, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'lastsunset'), ('..', 'samesize'), ('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import eng as E, zori as Z
from eng import W, H, sm, nrm
from zori import memo, ease, pk, spark, F3
LY = 9.4607e12; AU_ = 1.496e8; UT = (2027, 1, 9, 20, 0, 0)
def cat():
    """справжні зорі, видимі оком: положення (св. р.), абсолютна величина, колір"""
    def g():
        q = np.load(os.path.join(HERE, 'hip3d.npz')); return q['p'].astype(float), q['M'].astype(float), q['c'].astype(float)
    return memo('cat', g)
def bodies():
    def g():
        t = A.Time.Make(*UT); gst = math.radians(A.SiderealTime(t) * 15); ob = A.Observer(48.5, 31, 0); f = lambda b: (lambda q: (E.radec(q.ra * 15, q.dec), q.dist))(A.Equator(b, t, ob, True, True)); return gst, f(A.Body.Sun), f(A.Body.Moon)
    return memo('bod', g)
CAPD = E.radec(79.172, 45.998); D0 = 42.8
def near_():
    """дрібні червоні карлики обабіч шляху — ілюстрація руху"""
    g = np.random.default_rng(21); n = 15000; s = g.uniform(-.5, D0 + 8, n); r = .12 + 6.5 * g.random(n) ** .62; a = g.uniform(0, 6.283, n); e1 = nrm(np.cross(CAPD, [0, 0, 1.0])); e2 = np.cross(CAPD, e1); return CAPD * s[:, None] + (r * np.cos(a))[:, None] * e1 + (r * np.sin(a))[:, None] * e2, g.pareto(1.5, n) + .3, g.random(n)
def dist(t):      # св. роки до Землі
    return pk(t, ((3.5, 42.6), (4.2, 41.5), (5.2, 32.0), (6.2, 19.0), (7.1, 7.0), (7.75, .9), (8.15, 2e-2), (8.55, 1.2e-5), (9.05, 4.4e4 / LY), (9.6, 1.55e4 / LY), (10.2, 9.8e3 / LY), (10.9, 8.5e3 / LY)), True) if t > 7.1 else pk(t, ((3.5, 42.6), (4.2, 41.4), (5.2, 32.0), (6.2, 19.0), (7.1, 7.0), (7.4, 3.6)))
def stars(img, c, D, dD, k):
    P, M, C = cat(); o = CAPD * D; f, r, u, kk = c[1:]
    def pr(X): z = X @ f; return W / 2 + kk * (X @ r) / z, H / 2 - kk * (X @ u) / z, z
    v = P - o; d = np.linalg.norm(v, axis=1); x, y, z = pr(v); ok = (z > 0) & (x > -30) & (x < W + 30) & (y > -30) & (y < H + 30) & (d > .02); m = M[ok] + 5 * np.log10(d[ok] / 32.616); l = np.minimum(10 ** (-.4 * (m - 2.7)), 60); sg = .72 + .34 * np.minimum(l, 14) ** .45; E.points(img, x[ok], y[ok], sg, C[ok] * np.minimum(l, 10)[:, None] * .95 * k)
    for i in np.nonzero(l > 14)[0][:14]: j = np.nonzero(ok)[0][i]; spark(img, float(x[j]), float(y[j]), min(1.4, .35 + l[i] / 60) * k, C[j], min(2.2, .8 + l[i] / 40))
    Q, B, h = memo('near', near_); a = Q - o; b = Q - CAPD * (D + dD); x, y, z = pr(a); X, Y, Zz = pr(b); ok = (z > .03) & (Zz > .03) & (x > -200) & (x < W + 200) & (y > -200) & (y < H + 200) & (z < 16); zz = z[ok]; l = np.clip(B[ok] * .42 / zz ** 1.2, 0, 2.6) * np.clip((16 - zz) / 6, 0, 1) * np.clip(zz / .25, .1, 1); L = np.hypot(X[ok] - x[ok], Y[ok] - y[ok]); cl = np.stack([np.ones(len(zz)), .66 + .30 * h[ok], .42 + .58 * h[ok]], 1); w = l * k / (1 + L / 22); n = len(zz)
    if n: A_ = np.stack([x[ok], y[ok]], 1); B_ = np.stack([X[ok], Y[ok]], 1); s_ = np.maximum(L, .01); B_ = A_ + (B_ - A_) * np.minimum(1, 130 / s_)[:, None]; B_ = np.where(L[:, None] < .8, A_ + np.array([.8, 0]), B_); E.k_lines(img, A_.astype(float), B_.astype(float), np.clip(.62 + .18 / zz, .62, 1.7), w, w * .25, cl)
def flight(t):
    D = dist(t); dD = max(0.0, dist(t - .020) - D); gst, (sd, sr), (md, mr) = bodies(); km = D * LY; UA = E.rz(gst) @ (lambda a, o: np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)]))(math.radians(48.6), math.radians(31.4)); q = ease((t - 8.5) / 1.6); v = nrm(CAPD * (1 - q) + nrm(UA - .05 * np.array([0, 0, 1.0])) * q); o = v * km; up = nrm(np.array([0, 0, 1.0]) - v * v[2]); f = -v; off = pk(t, ((3.5, .0), (8.4, .0), (9.2, .0), (10.9, .0))); f = nrm(f + up * off); c = E.cam_dir(o, f, up, pk(t, ((3.5, 60), (7.6, 66), (8.6, 48), (10.9, 44))), .35 * math.cos((t - 3.5) * .28) - .35 * math.cos(5.4 * .28) * ease((t - 6) / 3)); img = np.zeros((H, W, 3), F3); E.k_sky(img, *[np.ascontiguousarray(np.asarray(a, float)) for a in c[1:4]], float(c[4]), E.M('sky'), 1.5)
    k = 1 - .55 * ease((t - 8.6) / .8); cs = c; stars(img, cs, D, dD, k)
    S = sd * sr * AU_; s = nrm(S - o); ds = float(np.linalg.norm(S - o)); x, y, z = [float(a[0]) for a in E.project(c, S)]
    if z > 0 and km > 2e5:
        l = pk(math.log10(max(ds, 1e6)), ((7.5, 2.2), (9, 2.0), (12, 1.5), (13.4, .75), (14.7, .0))); sz = pk(math.log10(max(ds, 1e6)), ((7.5, 3.6), (9, 3.0), (12, 2.0), (13.5, 1.2), (14.7, .8))); spark(img, x, y, l, (1, .95, .84), sz)
    if km < 4e7:
        re = c[4] * 6371 / km
        if re < 3: x, y, z = [float(a[0]) for a in E.project(c, np.zeros(3))]; spark(img, x, y, .9 * (1 - .7 * float(sm((re - .8) / 2.2))), (.62, .78, 1.0), 1.0)
        if re > .8: b = img.copy(); E.earth(b, c, np.zeros(3), gst, s, expo=.62, night_k=4.6, cloud_k=.22, air_k=.8, ml=.004); w = float(sm((re - .8) / 2.2)); img = img * (1 - w) + b * w
        if km < 6e4: P = memo('ua', lambda: (lambda a: (lambda la, lo: np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1) * 6374)(np.radians(a[:, 1]), np.radians(a[:, 0])))(__import__('aurora').UA)) @ E.rz(gst).T; E.thread(img, c, P, .50 * ease((t - 9.35) / .7), col=np.array([1.0, .86, .62]), sig=1.1, occ=[(np.zeros(3), 6365.0)])
    return Z.post(img, t, expo=1.12, bloom=.32, vig=.30), {'D': D, 'age': 1 - D / D0}
# ---------------------------------------------------------------- 30,95…36,55: світло від Сонця до світанку над Україною, 8 хв 20 с
def sun(t):
    """камера летить разом зі світлом: поверхня Сонця -> усе Сонце -> яскрава зоря далеко позаду"""
    import kosmos as KO; u = pk(t, ((30.6, math.log(1.20)), (31.2, math.log(1.23)), (31.9, math.log(1.62)), (32.6, math.log(6.0)), (33.2, math.log(40)), (33.9, math.log(150)))); d = math.exp(u) * KO.RS; el = math.radians(-6); tl = pk(t, ((30.6, .92), (31.3, .88), (32.0, .52), (32.7, .05), (34, 0))); o = d * np.array([.25, -math.cos(el), math.sin(el)]) / np.linalg.norm([.25, -math.cos(el), math.sin(el)]); f = nrm(-o); up = nrm(np.array([0, 0, 1.0]) - f * f[2]); c = E.cam_dir(o, f + up * tl - np.cross(f, up) * .18 * tl, up, pk(t, ((30.6, 60), (32.4, 52), (34, 48))), -.12); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.6, band=.7); rp = c[4] * math.tan(math.asin(min(.9999, KO.RS / d))); w = float(sm((rp - 3) / 40)); b = np.zeros_like(img)
    if rp > 2: KO.sun(b, c, (0, 0, 0), t, 1.12, warm=.62); m = np.clip(b.max(-1) * 9, 0, 1); img = img * (1 - m[..., None]) + b; Z.glow(img, m, max(rp, 5), .95 * w, (1, .74, .42), .15)
    x, y, z = [float(a[0]) for a in E.project(c, np.zeros(3))]
    if w < 1: E.sun_glare(img, x, y, rp, gain=1.0 * (1 - w), disc=40 * (1 - w), col=(1, .94, .84), rays=.10, size=1.6)
    return Z.post(img, t, bloom=.30), {}
def dawn(t):
    """Сонце виходить з-за краю Землі над Україною"""
    import evening as V, aurora as AU; u = (t - 33.3) / 3.5; ut = 24 * 9 + 3.68 + 1.75 * (.2 * u + .8 * ease(u ** .85)); la, lo = 49.6 - .5 * u, 25.5 + 1.8 * u; o = AU.ll(la, lo, 420 - 25 * u); z = nrm(o); a = math.radians(la); l = math.radians(lo); e = np.array([-math.sin(l), math.cos(l), 0]); n = np.cross(z, e); az = math.radians(110 - 3 * u); pt = math.radians(-19.0 - 1.5 * u); f = (e * math.sin(az) + n * math.cos(az)) * math.cos(pt) + z * math.sin(pt); c = E.cam_dir(o, f, z, 56, .06 - .05 * u)
    img, c, s, m = V.shot(c, ut, t, night_k=1.6, lights=.9, stars=.45); r = V.sun(img, c, s, m, .85, 1.15); return E.post(img, seed=int(t * 30), expo=1.15, bloom=.34, thr=.95, sat=1.10, vig=.28, grain=.006), {'sun': r and [float(q) for q in r]}
if __name__ == '__main__':
    import time; a = []
    for q in sys.argv[2:]:
        n, t = q.split(':'); t0 = time.time(); i = globals()[n](float(t))[0]; print(q, round(time.time() - t0, 1), 'с', flush=True); i = cv2.resize(E.to_u8(i)[..., ::-1].copy(), (432, 768), interpolation=cv2.INTER_AREA); cv2.putText(i, q, (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
    n = 5; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])

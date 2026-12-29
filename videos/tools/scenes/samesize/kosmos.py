# Сцени в космосі: 400 Місяців поперек Сонця; політ Земля -> Місяць -> Сонце в масштабі; схід Землі над Місяцем
import os, sys, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'sun_imagine'), ('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import eng as E, luna as L, ecl as EC
from ecl import memo, ease, F3
from eng import W, H, sm, nrm
RS, AU_, DM, RE = 696000.0, 149.6e6, 384400.0, 6371.0
from scipy.interpolate import PchipInterpolator
def pk(t, ks, log=False): a = np.array(ks, float); v = np.log(a[:, 1]) if log else a[:, 1]; y = float(PchipInterpolator(a[:, 0], v)(np.clip(t, a[0, 0], a[-1, 0]))); return math.exp(y) if log else y
def spots():
    def g():
        r = np.random.default_rng(8); o = []
        for lat, lon, n, s in ((14, -22, 7, 1.0), (-17, 26, 6, .85), (9, 48, 4, .6), (-11, -50, 5, .7), (21, 8, 3, .4)):
            for i in range(n): a, b = math.radians(lat + r.normal(0, 1.6) * (i > 0)), math.radians(lon + r.normal(0, 3.4) * (i > 0)); q = s * (1.0 if i == 0 else r.uniform(.2, .6)); o.append((math.cos(a) * math.sin(b), -math.cos(a) * math.cos(b), math.sin(a), .012 * q, .027 * q, r.uniform(0, 50)))
        return np.array(o)
    return memo('spots', g)
def sun(img, c, P, t, gain=1.0, warm=0.0, **_):
    import foto; o, f, r, u, k = c; o = (np.asarray(o, float) - np.asarray(P, float)) / RS; foto.k_foto(img, *[np.ascontiguousarray(np.asarray(v, float)) for v in (o, f, r, u)], float(k), spots(), t * .55, float(gain), float(warm))
def post(img, t, **k): q = dict(expo=1.05, bloom=.28, thr=1.0, sat=1.06, vig=.28, grain=.006); q.update(k); return E.post(img, seed=int(t * 30), **q)
# ---------------------------------------------------------------- 400 Місяців (3,9…7,8)
def moons(t):
    """камера відходить від одного Місяця: уздовж ряду, потім назад — видно все Сонце"""
    d = pk(t, ((3.6, 7.6e3), (4.4, 1.0e4), (5.1, 3.6e4), (5.85, 2.3e5), (6.6, 6.5e6), (7.2, 1.85e7), (8.2, 2.15e7)), True); fov = pk(t, ((3.6, 44), (5.6, 40), (6.6, 12.5), (7.2, 6.9), (8.2, 6.3)), True); yaw = math.radians(pk(t, ((3.6, -52), (4.6, -44), (5.9, -9), (6.9, 0), (8.2, 0)))); el = math.radians(pk(t, ((3.6, 7), (5.4, 9), (6.9, 0), (8.2, 0)))); Y0 = -RS * 1.012; T = np.array([0, Y0, 0.0]); o = T + d * np.array([math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)]); c = E.cam_dir(o, T - o, (0, 0, 1), fov); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.35, band=.4)
    near = float(E.sm((d - 3e4) / 2e6)); sun(img, c, (0, 0, 0), t, 1.02 + .18 * near, warm=.5); sp = 2 * L.RM * (1 - .034 * E.sm((d - 3e5) / 1.2e7)); i = np.arange(400) - 199.5 + .5 * (1 - E.sm((d - 3e4) / 5e5)); P = np.stack([i * sp, np.full(400, Y0), np.zeros(400)], 1); x, y, z = E.project(c, P); rp = L.RM * c[4] / np.maximum(z, 1); lt = nrm(o - T + np.array([-.55, -.1, .55]) * d) ; big = np.nonzero((z > L.RM) & (rp > 7) & (x > -rp * 1.6) & (x < W + rp * 1.6) & (np.abs(y - H / 2) < H / 2 + rp * 1.6))[0]
    for q in big[np.argsort(-z[big])]: L.luna(img, c, P[q], lt, nrm(np.array([.25, -1, .1])), gain=1.02, amb=.035)
    sm_ = np.nonzero((z > L.RM) & (rp <= 7) & (x > -9) & (x < W + 9))[0]
    if len(sm_):      # дрібні — кульки, що закривають Сонце
        yy, xx = np.mgrid[:H, :W]; y0, y1 = int(max(0, y[sm_].min() - 12)), int(min(H, y[sm_].max() + 13)); A = np.zeros((y1 - y0, W), F3); B = np.zeros_like(A)
        for q in sm_:
            r = max(float(rp[q]), .75); a0, a1 = int(max(0, x[q] - r - 2)), int(min(W, x[q] + r + 3)); sx = xx[y0:y1, a0:a1] + .5 - x[q]; sy = yy[y0:y1, a0:a1] + .5 - y[q]; dd = np.sqrt(sx * sx + sy * sy); al = np.clip(r - dd + .5, 0, 1) * min(1.0, (rp[q] / .75) ** 1); sh = .20 + .16 * np.clip(-(sx + sy) / r, -1, 1); m = A[:, a0:a1]; B[:, a0:a1] = B[:, a0:a1] * (1 - al) + sh * al; A[:, a0:a1] = m * (1 - al) + al
        img[y0:y1] = img[y0:y1] * (1 - A[..., None]) + B[..., None] * F3((.92, .95, 1.0))
    LAB = {'m0': [float(x[199]), float(y[199]), float(rp[199])], 'row': [float(x[0]), float(x[-1]), float(y[0])]}; return post(img, t, bloom=.20, expo=1.0), LAB
# ---------------------------------------------------------------- політ до Сонця в масштабі (7,6…11,7)
def flight(t):
    x = 3000 * math.sinh(pk(t, [(a_, math.asinh(v / 3000)) for a_, v in ((7.2, -3.6e4), (7.9, -1.5e4), (8.35, 2.2e4), (8.8, 1.9e5), (9.2, 3.74e5), (9.45, 4.5e5), (9.8, 5e6), (10.2, 6.5e7), (10.6, 1.30e8), (11.0, 1.448e8), (11.4, 1.474e8), (12.2, 1.4776e8))])); off = np.array([0, -1.0, .32]) * pk(t, ((7.2, 1.18e4), (8.0, 1.02e4), (8.8, 7e3), (9.2, 5.2e3), (9.7, 3e3), (11, 0))); o = np.array([x, 0, 0]) + off; f = nrm(np.array([1.0, pk(t, ((7.2, .13), (8.2, .06), (9.25, .17), (9.9, .0), (12, 0))), pk(t, ((7.2, -.03), (8.6, -.03), (9.25, -.03), (9.9, 0), (12, 0)))])); c = E.cam_dir(o, f, (0, 0, 1), 54, pk(t, ((7.2, .16), (9.2, -.12), (10.4, 0), (12, .03)))); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.6, band=.8); P = np.array([AU_, 0, 0]); dS = np.linalg.norm(P - o); ang = RS / dS; s = np.array([1.0, 0, 0]); w = float(E.sm((ang - .010) / .09))
    if ang > .010: tmp = np.zeros_like(img); sun(tmp, c, P, t, 1.12 + 1.6 * (1 - w), warm=.6); m = np.clip(tmp.max(-1, keepdims=True) * 9, 0, 1); img = img * (1 - m) + tmp * m
    g = 1 - w; X = E.project(c, P); vis = 1.0; M = np.array([DM, 0, 0])
    for Q_, R_ in ((M, L.RM), (np.zeros(3), RE)):
        q = Q_ - o; tc = float(q @ nrm(P - o))
        if tc > 0: im = np.linalg.norm(q - nrm(P - o) * tc); vis = min(vis, float(E.sm((im - R_ * .97) / (R_ * .10))))
    if X[2][0] > 0: E.sun_glare(img, float(X[0][0]), float(X[1][0]), c[4] * math.tan(ang), gain=(.95 * g + .025 * w) * vis, disc=30 * vis * g, col=(1.0, .95, .86), rays=.08 * g, size=1.0 + 2.2 * w)
    if x < 2.2e5: E.earth(img, c, np.zeros(3), 1.0, nrm(np.array([1.0, -.55, -.10])), expo=.50, night_k=3.0, cloud_k=.8, ml=.008)
    if DM - 3.4e5 < x < DM + 5e4: L.luna(img, c, M, nrm(np.array([1.0, -1.25, .45])), nrm(-M), gain=1.25, shine=.03)
    return post(img, t, bloom=.24), {'mult': float(max(x, 1) / DM), 'dist': float(x)}
# ---------------------------------------------------------------- Земля над краєм Місяця (30,3…36,6)
def earthrise(t):
    u = (t - 30.0) / 6.8; alt = 520 + 420 * ease(u); R = L.RM + alt; el = 3.0 + 1.0 * u; ph = math.radians(90 + math.degrees(math.acos(L.RM / R)) - el); b = math.radians(-24 + 9 * u); ea = np.array([1.0, 0, 0]); o = R * np.array([math.cos(ph), math.sin(ph) * math.cos(b), math.sin(ph) * math.sin(b)]); Er = ea * DM * (1 + .10 * u); z = nrm(o); f0 = nrm(Er - o); up = nrm(z - f0 * (z @ f0)); f = nrm(f0 - up * math.tan(math.radians(5.4 - .6 * u))); c = E.cam_dir(o, f, z, 25.0 - 2.0 * u, .05 - .07 * u); sd_ = nrm(np.cross(f0, z)); s = nrm(sd_ * .92 + z * .235 - f0 * .12); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.45, band=.6); E.earth(img, c, Er, 2.6, s, expo=.60, night_k=1.2, cloud_k=.8, ml=.004); L.luna(img, c, (0, 0, 0), s, ea, gain=1.25, shine=.006)
    e = E.project(c, Er); return post(img, t, bloom=.14), {'earth': [float(e[0][0]), float(e[1][0])]}
if __name__ == '__main__':
    import time; a = []
    for q in sys.argv[2:]:
        n, t = q.split(':'); t0 = time.time(); m, n = n.rsplit('.', 1) if '.' in n else ('kosmos', n); i = getattr(__import__(m), n)(float(t))[0]; print(q, round(time.time() - t0, 1), 'с'); a.append(cv2.resize(E.to_u8(i)[..., ::-1].copy(), (486, 864), interpolation=cv2.INTER_AREA))
    n = 4; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])

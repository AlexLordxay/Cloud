# Поверхня чужої зорі: сплюснутий еліпсоїд, що швидко обертається (полюси гарячіші — фон Цейпель), гранули потрібного розміру, потемніння до краю, колір за температурою
import os, sys, math, numpy as np, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'samesize'), ('..', 'sun_imagine'), ('..', 'year2026'), ('.',))]
from sunk import vn3, fbm3
from foto import cell, st
F3 = np.float32
def bb_table():
    """лінійний sRGB чорного тіла 2000…12000 К із кроком 50 К, найяскравіший канал = 1"""
    lam = np.arange(380, 781, 5.0) * 1e-9; g = lambda m, s1, s2: np.exp(-.5 * ((lam * 1e9 - m) / np.where(lam * 1e9 < m, s1, s2)) ** 2)
    X = 1.056 * g(599.8, 37.9, 31.0) + .362 * g(442.0, 16.0, 26.7) - .065 * g(501.1, 20.4, 26.2); Y = .821 * g(568.8, 46.9, 40.5) + .286 * g(530.9, 16.3, 31.1); Z = 1.217 * g(437.0, 11.8, 36.0) + .681 * g(459.0, 26.0, 13.8); M = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]); o = []
    for T in np.arange(2000, 12001, 50.0): B = lam ** -5 / (np.exp(1.4388e-2 / (lam * T)) - 1); c = np.maximum(M @ np.array([(B * q).sum() for q in (X, Y, Z)]), 0); o.append(c / c.max())
    return np.array(o)
BB = bb_table()
@nb.njit(fastmath=True)
def grs(px, py, pz, fp, tm, G, gc, big):
    """яскравість гранул; G — скільки їх на радіус; здалеку — рівно, з м'якими великими плямами"""
    x = px * G; y = py * G; z = pz * G; gk = st(1.4, 4.5, 1.0 / (fp * G)); m = fbm3(px * 5 + 3, py * 5, pz * 5 + tm * .03, 5) - .5; m2 = fbm3(px * 17 + 3, py * 17, pz * 17 + tm * .05, 4) - .5; far = 1.0 + big * (m * 1.1 + m2 * .6)
    if gk <= 0 or gc <= 0: return far
    a = fbm3(x * .85, y * .85, z * .85 + tm * .08, 3) - .5; b = fbm3(x * .85 + 31, y * .85, z * .85, 3) - .5; c = fbm3(x * .85, y * .85 + 17, z * .85 + 5, 3) - .5; f1, f2, q = cell(x + a * 1.5, y + b * 1.5, z + c * 1.5, tm); e = f2 - f1; w = .18 + .24 * vn3(x * 1.7, y * 1.7, z * 1.7 + 9); lane = st(.0, w, e); core = 1 - st(.05, .75, f1); fk = st(6.0, 22.0, 1.0 / (fp * G)); s1, s2, q2 = cell(x * 2.6 + b * 2.0, y * 2.6 + c * 2.0, z * 2.6 + a * 2.0, tm * 1.3); sub = st(.0, .35, s2 - s1); fi = fbm3(x * 7 + a * 5, y * 7 + b * 5, z * 7 + tm * .25, 5) - .5
    big_ = fbm3(x * .16 + 7, y * .16, z * .16 + tm * .02, 4) - .5; soft = st(.0, w * 3.2, e); v = .36 + .24 * lane + soft * (.22 + .34 * q + .24 * core) * (1 - .20 * fk * (1 - sub)) + fi * .42 * (.35 + .65 * fk) * (.55 + .45 * soft) + big_ * .55; return max(.10, far * (1 + gc * gk * (v - .84)))
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_star(out, o, f, r, u, k, ax, q, Tp, beta, w2, G, gc, big, tm, spin, gain, ld, Tref, bb, wr, sat, pw):
    """o — камера в екваторіальних радіусах зорі, центр у нулі; ax — вісь; q — полярний/екваторіальний радіус; w2 — (ω/ω критичне)²; wr — множник колірного нахилу (темні місця червоніші)"""
    Hh, Ww = out.shape[0], out.shape[1]; e1x = ax[1]; e1y = -ax[0]; e1z = 0.0; n = math.sqrt(e1x * e1x + e1y * e1y)
    if n < 1e-6: e1x = 1.0; e1y = 0.0; n = 1.0
    e1x /= n; e1y /= n; e2x = ax[1] * e1z - ax[2] * e1y; e2y = ax[2] * e1x - ax[0] * e1z; e2z = ax[0] * e1y - ax[1] * e1x; cs = math.cos(spin); sn = math.sin(spin)
    oa = o[0] * e1x + o[1] * e1y + o[2] * e1z; ob = o[0] * e2x + o[1] * e2y + o[2] * e2z; oc = (o[0] * ax[0] + o[1] * ax[1] + o[2] * ax[2]) / q; c2 = oa * oa + ob * ob + oc * oc; gp = 1.0 / (q * q)
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; nn = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= nn; dy /= nn; dz /= nn
            da = dx * e1x + dy * e1y + dz * e1z; db = dx * e2x + dy * e2y + dz * e2z; dc = (dx * ax[0] + dy * ax[1] + dz * ax[2]) / q; dl = math.sqrt(da * da + db * db + dc * dc); da /= dl; db /= dl; dc /= dl; b = oa * da + ob * db + oc * dc
            if b >= 0: continue
            im = math.sqrt(max(0.0, c2 - b * b)); fp0 = -b / k / nn; cov = min(1.0, max(0.0, (1.0 - im) / max(fp0, 1e-12) + .5))
            if cov <= 0: continue
            t = -b - math.sqrt(max(0.0, 1.0 - min(im, .9999999) ** 2)); x = oa + da * t; y = ob + db * t; z = oc + dc * t; m = math.sqrt(x * x + y * y + z * z); x /= m; y /= m; z /= m
            nx = x; ny = y; nz = z / q; nm = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= nm; ny /= nm; nz /= nm; vx = da * dl; vy = db * dl; vz = dc * dl * q; mu = max(.02, -(nx * vx + ny * vy + nz * vz)); fp = t / k / nn / math.sqrt(max(mu, .06)) / dl
            rh = math.sqrt(x * x + y * y + z * z * q * q); s2 = (x * x + y * y) / (rh * rh); cth = z * q / rh; gr = -1.0 / (rh * rh) + w2 * rh * s2; gt = w2 * rh * math.sqrt(s2) * cth; g = math.sqrt(gr * gr + gt * gt); T = Tp * (g / gp) ** beta
            xs = x * cs + y * sn; ys = -x * sn + y * cs; v = grs(xs, ys, z * q, fp, tm, G, gc, big); lim = 1 - ld + ld * mu ** .8; Te = T * (1 + wr * (v * lim - 1)); L = gain * (T / Tref) ** 4 * max(v, .02) ** pw * lim; se = sat * (1 + 1.1 * max(0.0, 1.05 - v * (.55 + .45 * lim))); p = min(198.999, max(0.0, (Te - 2000.0) / 50.0)); i0 = int(p); p -= i0
            for h in range(3): out[j, i, h] = out[j, i, h] * (1 - cov) + L * (bb[i0, h] * (1 - p) + bb[i0 + 1, h] * p) ** se * cov
def star(img, c, P, R, t, T=5800., q=1.0, beta=.0, w2=0.0, axis=(0, 0, 1), G=300., gc=1.0, big=.12, spin=0.0, gain=1.0, ld=.62, Tref=None, wr=.10, sat=1.4, pw=1.5):
    o, f, r, u, k = c; o = (np.asarray(o, float) - np.asarray(P, float)) / R; ax = np.asarray(axis, float); ax = ax / np.linalg.norm(ax); a = lambda v: np.ascontiguousarray(np.asarray(v, float)); k_star(img, a(o), a(f), a(r), a(u), float(k), a(ax), float(q), float(T), float(beta), float(w2), float(G), float(gc), float(big), float(t), float(spin), float(gain), float(ld), float(Tref or T), BB, float(wr), float(sat), float(pw))

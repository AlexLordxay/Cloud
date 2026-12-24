# The Milky Way as a volume (kpc): NASA/JPL-Caltech/R. Hurt's map (PIA10748) gives the plan — old stars, young arms, dust —
# and here it gets its thickness: a thin disc, a thinner layer of dust that dims and reddens what is behind it, the bar and the
# bulge standing out of the plane, fractal detail, hundreds of thousands of star points with parallax. Ray-marched.
# Frame "map": the centre at 0, the Sun at (0, -8.2, 0), z = the galactic north. It turns clockwise seen from the north.
import math
import numpy as np
import numba as nb
import cv2
from eng import W, H, PX, M, project, points, smooth, vn2, nrm

R0 = 8.2; HALF = 17.45                        # the Sun's distance from the centre; half the picture, kpc
SUNG = np.array([0.0, -R0, 0.0208])
# J2000 equatorial -> galactic
EQ2GAL = np.array([[-0.0548755604, -0.8734370902, -0.4838350155], [0.4941094279, -0.4448296300, 0.7469822445], [-0.8676661490, -0.1980763734, 0.4559837762]])
GAL2MAP = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
EQ2MAP = GAL2MAP @ EQ2GAL

@nb.njit(inline='always', fastmath=True)
def b1(a, x, y):
    h, w = a.shape[0], a.shape[1]
    x = min(max(x * w - 0.5, 0.0), w - 1.001); y = min(max(y * h - 0.5, 0.0), h - 1.001)
    i = int(x); j = int(y); fx = x - i; fy = y - j
    return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy
@nb.njit(inline='always', fastmath=True)
def b3(a, x, y):
    h, w = a.shape[0], a.shape[1]
    x = min(max(x * w - 0.5, 0.0), w - 1.001); y = min(max(y * h - 0.5, 0.0), h - 1.001)
    i = int(x); j = int(y); fx = x - i; fy = y - j
    p = (1 - fx) * (1 - fy); q = fx * (1 - fy); r = (1 - fx) * fy; s = fx * fy
    return (a[j, i, 0] * p + a[j, i + 1, 0] * q + a[j + 1, i, 0] * r + a[j + 1, i + 1, 0] * s,
            a[j, i, 1] * p + a[j, i + 1, 1] * q + a[j + 1, i, 1] * r + a[j + 1, i + 1, 1] * s,
            a[j, i, 2] * p + a[j, i + 1, 2] * q + a[j + 1, i, 2] * r + a[j + 1, i + 1, 2] * s)

@nb.njit(inline='always', fastmath=True)
def n3(a, x, y, z):
    n = a.shape[0]
    x = x * n; y = y * n; z = z * n
    i = int(math.floor(x)); j = int(math.floor(y)); k = int(math.floor(z)); fx = x - i; fy = y - j; fz = z - k
    i %= n; j %= n; k %= n; i1 = (i + 1) % n; j1 = (j + 1) % n; k1 = (k + 1) % n
    p = (a[i, j, k] * (1 - fz) + a[i, j, k1] * fz) * (1 - fy) + (a[i, j1, k] * (1 - fz) + a[i, j1, k1] * fz) * fy
    q = (a[i1, j, k] * (1 - fz) + a[i1, j, k1] * fz) * (1 - fy) + (a[i1, j1, k] * (1 - fz) + a[i1, j1, k1] * fz) * fy
    return p * (1 - fx) + q * fx

@nb.njit(inline='always', fastmath=True)
def nm(ms, L, x, y, z):
    """the noise from the mip level L (0 = the finest)"""
    L = min(max(L, 0.0), len(ms) - 1.001); i = int(L); f = L - i
    a = n3(ms[i], x, y, z)
    if f < 0.05: return a
    return a * (1 - f) + n3(ms[i + 1], x, y, z) * f

def _nmips(n):
    from eng import _M
    if n + '#' not in _M:
        a = np.array(M(n)); out = [np.ascontiguousarray(a)]
        for q in range(4):
            m = a.shape[0] // 2; a = a.reshape(m, 2, m, 2, m, 2).mean((1, 3, 5)); out.append(np.ascontiguousarray(a))
        _M[n + '#'] = tuple(out)
    return _M[n + '#']

@nb.njit(parallel=True, fastmath=True)
def k_gal(out, o, f, r, u, k, arms, armsb, smo, dust, env, N3, RD, gain, tau, jit):
    Hh, Ww = out.shape[0], out.shape[1]
    ZM = 3.2; RM = 17.0
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            # the slab |z| < ZM and the cylinder
            t0 = 0.0; t1 = 1e9
            if abs(dz) > 1e-9:
                a = (-ZM - o[2]) / dz; b = (ZM - o[2]) / dz
                if a > b: a, b = b, a
                t0 = max(t0, a); t1 = min(t1, b)
            elif abs(o[2]) > ZM: continue
            A = dx * dx + dy * dy; B = o[0] * dx + o[1] * dy; C = o[0] * o[0] + o[1] * o[1] - RM * RM
            if A > 1e-12:
                D = B * B - A * C
                if D <= 0: continue
                D = math.sqrt(D); t0 = max(t0, (-B - D) / A); t1 = min(t1, (-B + D) / A)
            if t1 <= t0: continue
            h = math.sin(i * 12.9898 + j * 78.233 + jit * 37.7) * 43758.5453; h -= math.floor(h)
            t = t0; T0 = 1.0; T1 = 1.0; T2 = 1.0; c0 = 0.0; c1 = 0.0; c2 = 0.0
            first = True
            for s in range(260):
                z = o[2] + dz * t
                ds = 0.028 + 0.22 * max(0.0, abs(z) - 0.05) + 0.012 * (t - 0.0) * min(1.0, 0.25 / (abs(dz) + 0.02)) * (1.0 if t < 8 else 8.0 / t)
                if first: ds *= h + 0.02; first = False
                tm = t + ds * 0.5
                if tm >= t1: break
                x = o[0] + dx * tm; y = o[1] + dy * tm; z = o[2] + dz * tm
                az = abs(z)
                uu = 0.5 + x / (2 * HALF); vv = 0.5 - y / (2 * HALF)
                rr = math.sqrt(x * x + y * y)
                if 0 < uu < 1 and 0 < vv < 1:
                    e0 = 0.0; e1 = 0.0; e2 = 0.0; ext = 0.0
                    # old stars: the disc and the bulge (thicker near the centre)
                    bul = math.exp(-(rr / 2.0) ** 2)
                    hs = 0.30 + 0.55 * bul + 0.012 * rr
                    ws = math.exp(-az / hs) / (2 * hs)
                    if ws > 1e-4:
                        s0, s1_, s2 = b3(smo, uu, vv)
                        # the picture's haze is milky blue: pull it to the colour of old stars, keep it dim outside the bar
                        l = (s0 + s1_ + s2) / 3
                        # deepen the contrast between the arms and the gaps; the outskirts fade
                        kd = 0.50 * (1 - bul) * min(1.0, (l / 0.16) ** 0.8) + 1.25 * bul
                        e0 += ws * kd * (l * 1.02 + s0 * 0.20); e1 += ws * kd * (l * 0.84 + s1_ * 0.08); e2 += ws * kd * (l * 0.55 + s2 * 0.12)
                    if az < 0.75:
                        w8 = smooth(3.0, 13.0, t)
                        q0, q1, q2 = b3(arms, uu, vv)
                        if w8 < 1:
                            p0, p1, p2 = b3(armsb, uu, vv)
                            q0 = q0 * w8 + p0 * (1 - w8); q1 = q1 * w8 + p1 * (1 - w8); q2 = q2 * w8 + p2 * (1 - w8)
                        ev = b1(env, uu, vv)
                        lf = math.log2(max(tm / k * 160.0, 1e-3))              # footprint in cells of a noise of 1 tile per kpc
                        N1 = nm(N3, lf - 2.25, x * 0.21, y * 0.21, z * 0.55) * 0.65 + nm(N3, lf + 0.07, x * 1.05 + 0.3, y * 1.05, z * 2.3) * 0.35
                        ha = 0.055
                        wa = math.exp(-(az / ha) ** 1.3) / (2 * ha)
                        cl = 0.25 + 5.5 * max(0.0, N1 - 0.42)
                        e0 += wa * (q0 * 1.15 + ev * 0.012 * cl) * cl; e1 += wa * (q1 * 1.30 + ev * 0.022 * cl) * cl; e2 += wa * (q2 * 2.05 + ev * 0.045 * cl) * cl
                        hd = 0.070
                        wd = math.exp(-(az / hd) ** 1.5) / (2 * hd)
                        if wd > 1e-3:
                            # filaments, drawn out along the turn of the disc
                            lr = math.log(rr + 0.3); th = math.atan2(y, x) + lr * 3.4
                            fil = nm(RD, lf - 2.0, lr * 1.10, th * 0.95493 * 0.5, z * 1.7) * 0.55 + nm(RD, lf - 1.25, x * 0.42 + 0.7, y * 0.42, z * 1.5) * 0.45
                            fil = fil * (0.45 + 1.1 * nm(N3, lf - 0.15, x * 0.9, y * 0.9, z * 2.5))
                            fil = max(0.0, fil - 0.22) * 2.6; fil = fil * fil
                            dd = b1(dust, uu, vv)
                            ext = wd * (dd * (0.55 + 1.6 * fil) + (0.14 + 1.05 * ev) * fil * smooth(1.0, 3.0, rr) * smooth(16.0, 11.0, rr)) * tau
                    a0 = ext * 0.80; a1 = ext * 1.12; a2 = ext * 1.60
                    c0 += T0 * e0 * ds; c1 += T1 * e1 * ds; c2 += T2 * e2 * ds
                    T0 *= math.exp(-a0 * ds); T1 *= math.exp(-a1 * ds); T2 *= math.exp(-a2 * ds)
                t += ds
                if T0 < 0.01: break
            out[j, i, 0] = out[j, i, 0] * T0 + c0 * gain; out[j, i, 1] = out[j, i, 1] * T1 + c1 * gain; out[j, i, 2] = out[j, i, 2] * T2 + c2 * gain

def volume(img, c, gain=1.0, tau=1.0, scale=0.5, jit=0, soft=0.0, hide=0.0):
    """adds the galaxy (camera in the map frame, kpc); marched at scale of the frame"""
    o, f, r, u, k = c
    w, h = int(W * scale), int(H * scale)
    a = np.zeros((h, w, 3), np.float32); a[:] = 0
    g = [np.ascontiguousarray(v) for v in (o, f, r, u)]
    k_gal(a, g[0], g[1], g[2], g[3], k * scale, M('gal_arms'), M('gal_armsb'), M('gal_smooth'), M('gal_dust'), M('gal_env'), _nmips('noise3'), _nmips('ridge3'), gain, tau, jit)
    if soft > 0.2: a = cv2.GaussianBlur(a, (0, 0), soft * PX)
    if scale != 1: a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
    a = np.maximum(a, 0)
    if hide > 0: img *= 1 / (1 + hide * a.mean(-1, keepdims=True))        # the far galaxies do not shine through the disc
    img += a

_P = {}
def particles(n=420000, seed=3):
    if 'x' not in _P:
        rng = np.random.default_rng(seed)
        env = np.asarray(M('gal_env')); arms = np.asarray(M('gal_arms')); smo = np.asarray(M('gal_smooth')); S = env.shape[0]
        def pick(w, m):
            p = w.ravel() / w.sum(); q = rng.choice(p.size, m, p=p); s = w.shape[0]
            x = ((q % s) + rng.random(m)) / s; y = ((q // s) + rng.random(m)) / s
            return (x - 0.5) * 2 * HALF, (0.5 - y) * 2 * HALF
        e2 = cv2.resize(arms.mean(-1), (1200, 1200), interpolation=cv2.INTER_AREA)
        nb_, nd, nh = int(n * 0.52), int(n * 0.42), int(n * 0.06)
        x1, y1 = pick(np.clip(e2, 0, 0.5) ** 1.2, nb_); z1 = rng.laplace(0, 0.055, nb_)
        x2, y2 = pick(smo.mean(-1), nd); r2 = np.hypot(x2, y2); z2 = rng.laplace(0, 1, nd) * (0.26 + 0.55 * np.exp(-(r2 / 2.0) ** 2))
        pk = np.clip(arms[..., 0] - arms[..., 1] * 1.05, 0, 1); pk = cv2.resize(pk, (1200, 1200), interpolation=cv2.INTER_AREA)
        x3, y3 = pick(pk ** 1.3, nh); z3 = rng.laplace(0, 0.04, nh)
        X = np.stack([np.concatenate([x1, x2, x3]), np.concatenate([y1, y2, y3]), np.concatenate([z1, z2, z3])], 1)
        lum = np.concatenate([rng.pareto(1.7, nb_) * 0.6 + 0.25, rng.pareto(2.2, nd) * 0.35 + 0.15, rng.pareto(1.9, nh) * 0.8 + 0.4])
        lum = np.minimum(lum, 30)
        t = rng.random(nb_)[:, None]; cb = np.array([0.55, 0.72, 1.0]) * (1 - t) + np.array([0.92, 0.95, 1.0]) * t
        t = rng.random(nd)[:, None]; cd = np.array([1.0, 0.70, 0.42]) * (1 - t) + np.array([1.0, 0.93, 0.80]) * t
        ch = np.tile(np.array([1.0, 0.30, 0.42]), (nh, 1))
        _P['x'] = X; _P['l'] = lum; _P['c'] = np.concatenate([cb, cd, ch])
        # the neighbourhood of the Sun at every scale from 1 pc to 1.5 kpc (so that the way out always has parallax)
        m = 46000; R = np.exp(rng.uniform(math.log(0.0012), math.log(1.6), m)); v = rng.standard_normal((m, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
        v[:, 2] *= np.clip(0.35 / R, 0.12, 1.0)
        _P['lx'] = SUNG + v * R[:, None]; _P['lr'] = R; _P['ll'] = np.minimum(rng.pareto(1.5, m) * 0.7 + 0.2, 25)
        t = rng.random(m)[:, None]
        _P['lc'] = np.where(rng.random(m)[:, None] < 0.5, np.array([0.65, 0.78, 1.0]) * (1 - t) + np.array([1, 1, 1.0]) * t, np.array([1.0, 0.72, 0.45]) * (1 - t) + np.array([1, 0.95, 0.85]) * t)
    return _P

def stars(img, c, gain=1.0, local=1.0, fade=None):
    p = particles(); o = np.asarray(c[0], float)
    def draw(X, L, C, g, maxf):
        x, y, z = project(c, X)
        s = (z > 1e-5) & (x > -30) & (x < W + 30) & (y > -30) & (y < H + 30)
        if not s.any(): return
        d2 = ((X[s] - o) ** 2).sum(1)
        fl = np.minimum(L[s] / d2 * g, maxf)
        q = fl > 0.004
        sg = (0.62 + 0.38 * np.minimum(fl[q], 8) ** 0.42) * max(PX, 0.6)
        points(img, x[s][q], y[s][q], sg, C[s][q] * fl[q][:, None])
    if gain > 0: draw(p['x'], p['l'], p['c'], gain, 6.0)
    if local > 0: draw(p['lx'], p['ll'] * p['lr'] ** 2, p['lc'], local, 7.0)

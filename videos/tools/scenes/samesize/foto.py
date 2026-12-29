# Поверхня Сонця (фотосфера) зблизька й здалеку: гранули ~1250 км (кипіння), темні прожилки, плями, потемніння до краю. Радіус Сонця = 1
import os, sys, math, numpy as np, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'sun_imagine'), ('.',))]
import sunk
from sunk import vn3, fbm3, photo
@nb.njit(inline='always', fastmath=True)
def hh(x, y, z, s): n = (int(x) * 374761393 + int(y) * 668265263 + int(z) * 1440662683 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.0
@nb.njit(inline='always', fastmath=True)
def cell(x, y, z, tm):
    xi = math.floor(x); yi = math.floor(y); zi = math.floor(z); f1 = 9.0; f2 = 9.0; idv = 0.0
    for dz in range(-1, 2):
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                cx = xi + dx; cy = yi + dy; cz = zi + dz; r1 = hh(cx, cy, cz, 1); r2 = hh(cx, cy, cz, 2); r3 = hh(cx, cy, cz, 3); px = cx + .5 + .46 * math.sin(tm * (.5 + r2) + r1 * 6.283) ; py = cy + .5 + .46 * math.sin(tm * (.4 + r3) + r2 * 6.283); pz = cz + .5 + .46 * math.sin(tm * (.6 + r1) + r3 * 6.283); d = (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2 - .10 * r1
                if d < f1: f2 = f1; f1 = d; idv = hh(cx, cy, cz, 4)
                elif d < f2: f2 = d
    return math.sqrt(max(f1, 0.0)), math.sqrt(max(f2, 0.0)), idv
@nb.njit(inline='always', fastmath=True)
def st(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
@nb.njit(fastmath=True)
def gran(px, py, pz, fp, tm):
    """яскравість гранул 0,25…1,25; здалеку — рівна поверхня з ледь помітною крупою"""
    G = 555.0; x = px * G; y = py * G; z = pz * G; gk = st(1.6, 5.0, 1.0 / (fp * G)); m = fbm3(px * 60, py * 60, pz * 60 + tm * .02, 4) - .5; far = 1.0 + m * .22 + (vn3(px * 330, py * 330, pz * 330 + tm * .1) - .5) * .12 * st(.5, 1.6, 1.0 / (fp * G))
    if gk <= 0: return far
    a = fbm3(x * .85, y * .85, z * .85 + tm * .08, 3) - .5; b = fbm3(x * .85 + 31, y * .85, z * .85, 3) - .5; c = fbm3(x * .85, y * .85 + 17, z * .85 + 5, 3) - .5; f1, f2, q = cell(x + a * 1.5, y + b * 1.5, z + c * 1.5, tm); e = f2 - f1; w = .15 + .20 * vn3(x * 1.7, y * 1.7, z * 1.7 + 9); lane = st(.0, w, e); core = 1 - st(.05, .75, f1); fk = st(6.0, 22.0, 1.0 / (fp * G)); s1, s2, q2 = cell(x * 2.6 + b * 2.0, y * 2.6 + c * 2.0, z * 2.6 + a * 2.0, tm * 1.3); sub = st(.0, .35, s2 - s1); fi = fbm3(x * 7 + a * 5, y * 7 + b * 5, z * 7 + tm * .25, 4) - .5
    v = .30 + lane * (.52 + .24 * q + .18 * core) * (1 - .16 * fk * (1 - sub)) + fi * .22 * fk * (.4 + .6 * lane) + .10 * m; return far * (1 - gk) + v * 1.10 * gk
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_foto(out, o, f, r, u, k, spots, tm, gain, warm):
    Hh, Ww = out.shape[0], out.shape[1]; c2 = o[0] * o[0] + o[1] * o[1] + o[2] * o[2]
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n; b = o[0] * dx + o[1] * dy + o[2] * dz
            if b >= 0: continue
            im = math.sqrt(max(0.0, c2 - b * b)); fp0 = -b / k / n; cov = min(1.0, max(0.0, (1.0 - im) / max(fp0, 1e-12) + .5))
            if cov <= 0: continue
            t = -b - math.sqrt(max(0.0, 1.0 - min(im, .9999999) ** 2)); x = o[0] + dx * t; y = o[1] + dy * t; z = o[2] + dz * t; q = math.sqrt(x * x + y * y + z * z); x /= q; y /= q; z /= q; mu = max(.02, -(x * dx + y * dy + z * dz)); fp = t / k / n / math.sqrt(max(mu, .06)); p0, p1, p2 = photo(x, y, z, 1.0, max(fp, .004), tm, spots, spots.shape[0], 0.0, 1.0); v = gran(x, y, z, fp, tm); e = 1 - mu; fac = st(.52, .72, fbm3(x * 42 + 3, y * 42, z * 42, 4)) * e * e * .35; ld = 1 - .62 * e - .14 * e * e; v = max(.02, v + fac) * ld; v2 = v * v
            c0 = (v ** .80) * gain; c1 = (v ** 1.25) * gain * (.70 - .10 * warm); c2_ = v2 * gain * (.36 - .14 * warm); out[j, i, 0] = out[j, i, 0] * (1 - cov) + c0 * p0 * cov; out[j, i, 1] = out[j, i, 1] * (1 - cov) + c1 * p1 * cov; out[j, i, 2] = out[j, i, 2] * (1 - cov) + c2_ * p2 * cov

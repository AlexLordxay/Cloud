# Місяць зблизька: справжній рельєф LOLA (463 м) із довгими тінями й кольором LROC. Одиниці — кілометри, центр Місяця — у P
import os, sys, math, numpy as np, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'year2026'), ('.',))]
import eng as E
K = os.path.join(HERE, '..', '..', 'work', 'samesize'); RM = 1737.4; S = {}
def mips(n):
    if n not in S: S[n] = tuple(np.load(os.path.join(K, f'{n}{i}.npy'), mmap_mode='r') for i in range(6))
    return S[n]
@nb.njit(inline='always', fastmath=True)
def uv(h, w, lat, lon): x = (lon / (2 * math.pi) + .5) % 1.0 * w - .5; y = min(max((.5 - lat / math.pi) * h - .5, 0.0), h - 1.001); x0 = int(math.floor(x)); y0 = int(y); return y0, x0 % w, (x0 + 1) % w, y - y0, x - x0
@nb.njit(inline='always', fastmath=True)
def h1(M, lat, lon): y, a, b, v, u = uv(M.shape[0], M.shape[1], lat, lon); return (M[y, a] * (1 - u) + M[y, b] * u) * (1 - v) + (M[y + 1, a] * (1 - u) + M[y + 1, b] * u) * v
@nb.njit(inline='always', fastmath=True)
def hm(ms, L, lat, lon):
    L = min(max(L, 0.0), 4.999); i = int(L); f = L - i; return (h1(ms[i], lat, lon) * (1 - f) + h1(ms[i + 1], lat, lon) * f) * .001
@nb.njit(inline='always', fastmath=True)
def c3(M, lat, lon):
    y, a, b, v, u = uv(M.shape[0], M.shape[1], lat, lon); w0 = (1 - u) * (1 - v); w1 = u * (1 - v); w2 = (1 - u) * v; w3 = u * v; p = M[y, a]; q = M[y, b]; r = M[y + 1, a]; s = M[y + 1, b]
    return p[0] * w0 + q[0] * w1 + r[0] * w2 + s[0] * w3, p[1] * w0 + q[1] * w1 + r[1] * w2 + s[1] * w3, p[2] * w0 + q[2] * w1 + r[2] * w2 + s[2] * w3
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_luna(out, o, f, r, u, k, Q, s, e, HM, CM, gain, amb, shine, x0, x1, y0, y1):
    Hh, Ww = out.shape[0], out.shape[1]; R = 1737.4; c2 = o[0] * o[0] + o[1] * o[1] + o[2] * o[2]; sb0 = Q[0, 0] * s[0] + Q[0, 1] * s[1] + Q[0, 2] * s[2]; sb1 = Q[1, 0] * s[0] + Q[1, 1] * s[1] + Q[1, 2] * s[2]; sb2 = Q[2, 0] * s[0] + Q[2, 1] * s[1] + Q[2, 2] * s[2]; eb0 = Q[0, 0] * e[0] + Q[0, 1] * e[1] + Q[0, 2] * e[2]; eb1 = Q[1, 0] * e[0] + Q[1, 1] * e[1] + Q[1, 2] * e[2]; eb2 = Q[2, 0] * e[0] + Q[2, 1] * e[1] + Q[2, 2] * e[2]
    for j in nb.prange(y0, y1):
        for i in range(x0, x1):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n; b = o[0] * dx + o[1] * dy + o[2] * dz
            if b > 0: continue
            im = math.sqrt(max(0.0, c2 - b * b)); fp = -b / k / n
            if im > R + 12 + fp: continue
            # марш по рельєфу біля краю, інакше — уточнення перетину
            hit = False; t = 0.0; lat = lon = hh = 0.0; cov = 1.0
            RT = R + 11.0; D = b * b - (c2 - RT * RT)
            if D <= 0: continue
            ta = max(0.0, -b - math.sqrt(D)); D0 = b * b - (c2 - (R - 9.0) ** 2); tb = -b - math.sqrt(D0) if D0 > 0 else -b + math.sqrt(D); ns = 60 if im > R - 60 else 12; pd = 0.0; pt = ta
            for m in range(ns + 1):
                t = ta + (tb - ta) * m / ns; x = o[0] + dx * t; y = o[1] + dy * t; z = o[2] + dz * t; q = math.sqrt(x * x + y * y + z * z); bx = (Q[0, 0] * x + Q[0, 1] * y + Q[0, 2] * z) / q; by = (Q[1, 0] * x + Q[1, 1] * y + Q[1, 2] * z) / q; bz = (Q[2, 0] * x + Q[2, 1] * y + Q[2, 2] * z) / q; lat = math.asin(min(1.0, max(-1.0, bz))); lon = math.atan2(by, bx); hh = hm(HM, math.log2(max(fp / .4738, 1.0)), lat, lon); d = q - R - hh
                if d < 0:
                    if m > 0:
                        w = pd / (pd - d); lo = pt; hi = t
                        for _ in range(5):
                            t = lo + (hi - lo) * .5; x = o[0] + dx * t; y = o[1] + dy * t; z = o[2] + dz * t; q = math.sqrt(x * x + y * y + z * z); bx = (Q[0, 0] * x + Q[0, 1] * y + Q[0, 2] * z) / q; by = (Q[1, 0] * x + Q[1, 1] * y + Q[1, 2] * z) / q; bz = (Q[2, 0] * x + Q[2, 1] * y + Q[2, 2] * z) / q; lat = math.asin(min(1.0, max(-1.0, bz))); lon = math.atan2(by, bx); hh = hm(HM, math.log2(max(fp / .4738, 1.0)), lat, lon)
                            if q - R - hh < 0: hi = t
                            else: lo = t
                    hit = True; break
                pd = d; pt = t
            if not hit: continue
            if fp > 3: cov = min(1.0, max(0.0, (R - im) / fp + .5))
            mu = max(.06, -(x * dx + y * dy + z * dz) / q); fg = fp / math.sqrt(mu); L = math.log2(max(fg / .4738, .7)); Lc = math.log2(max(fg / .6663, .5)); a0, a1, a2 = c3(CM[min(5, max(0, int(Lc + .5)))], lat, lon); a0 = (a0 / 255) ** 2.0; a1 = (a1 / 255) ** 2.0; a2 = (a2 / 255) ** 2.0
            ex = -math.sin(lon); ey = math.cos(lon); nx = -math.sin(lat) * math.cos(lon); ny = -math.sin(lat) * math.sin(lon); nz = math.cos(lat); cs = max(.05, math.cos(lat)); g = max(fg, .47) / R; dn = (hm(HM, L, lat + g, lon) - hm(HM, L, lat - g, lon)) / (2 * g * R); de = (hm(HM, L, lat, lon + g / cs) - hm(HM, L, lat, lon - g / cs)) / (2 * g * R)
            if fg < .9: det = min(1.0, (.9 - fg) / .5); de += (E.vn2(lon * 9000 * cs, lat * 9000) - .5) * .22 * det + (E.vn2(lon * 21000 * cs + 7, lat * 21000) - .5) * .20 * det; dn += (E.vn2(lon * 9000 * cs + 31, lat * 9000 + 5) - .5) * .22 * det + (E.vn2(lon * 21000 * cs + 3, lat * 21000 + 9) - .5) * .20 * det
            wx = bx - de * ex - dn * nx; wy = by - de * ey - dn * ny; wz = bz - dn * nz; m_ = math.sqrt(wx * wx + wy * wy + wz * wz); mu0 = (wx * sb0 + wy * sb1 + wz * sb2) / m_; g0 = bx * sb0 + by * sb1 + bz * sb2; li = 0.0
            if mu0 > 0 and g0 > -.05:
                se = sb0 * ex + sb1 * ey; sn = sb0 * nx + sb1 * ny + sb2 * nz; sl = math.sqrt(se * se + sn * sn) + 1e-6; el = math.atan2(g0, sl); sh = 1.0
                for w_ in range(14):
                    dd = max(.6, fg * 1.2) * 1.42 ** w_
                    if dd > 420: break
                    hz = hm(HM, max(L, math.log2(max(dd * .10 / .4738, 1.0))), lat + sn / sl * dd / R, lon + se / sl * dd / R / cs) - dd * dd / (2 * R); sh = min(sh, 1 - min(1.0, max(0.0, (hz - hh - dd * math.tan(el)) / (.03 + dd * .008) + .5)))
                    if sh <= 0: break
                li = (mu0 / (max(g0, .02) + mu + .02) * .9 + mu0 * .45) * sh
            es = max(0.0, (wx * eb0 + wy * eb1 + wz * eb2) / m_) * shine + amb * (.55 + .45 * mu)
            v0 = a0 * (li * gain + es * .8); v1 = a1 * (li * gain + es * .95); v2 = a2 * (li * gain + es * 1.2); out[j, i, 0] = out[j, i, 0] * (1 - cov) + v0 * cov; out[j, i, 1] = out[j, i, 1] * (1 - cov) + v1 * cov; out[j, i, 2] = out[j, i, 2] * (1 - cov) + v2 * cov
def luna(img, c, P, sdir, earth, gain=1.6, amb=0.0, shine=.012, R=None):
    """видимий бік (довгота 0) — у напрямку earth; координати в км (R — підмінити масштаб: радіус у одиницях світу)"""
    sc = RM / R if R else 1.0; o, f, r, u, k = c; o = (np.asarray(o, float) - np.asarray(P, float)) * sc; x = E.nrm(earth); z = E.nrm(np.array([0, 0, 1.0]) - x * x[2]); y = np.cross(z, x); Q = np.stack([x, y, z]); H, W = img.shape[:2]; a = lambda v: np.ascontiguousarray(np.asarray(v, float)); dc = -o; zc = float(dc @ f); L = float(np.linalg.norm(o))
    if L > RM + 15 and zc > 0: rp = k * math.tan(math.asin(min(.999, (RM + 12) / L))) * 1.25 / max(.2, zc / L) + 3; px, py = W / 2 + k * float(dc @ r) / zc, H / 2 - k * float(dc @ u) / zc; x0, x1, y0, y1 = [int(v) for v in (max(0, px - rp), min(W, px + rp + 1), max(0, py - rp), min(H, py + rp + 1))]
    else: x0, x1, y0, y1 = 0, W, 0, H
    if x1 <= x0 or y1 <= y0: return
    k_luna(img, a(o), a(f), a(r), a(u), float(k), a(Q), a(E.nrm(sdir)), a(x), mips('mh'), mips('mc'), float(gain), float(amb), float(shine), x0, x1, y0, y1)

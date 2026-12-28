# Море туману: справжній об'єм (промінь крізь шар хмар із рухомим шумом), світиться від зір і боліда. Глибина й маска далекого — з Blender (Depth, Mist)
import math, numpy as np, numba as nb, cv2
F3 = np.float32
@nb.njit(inline='always', fastmath=True)
def hs(i, j, k): h = (i * 374761393 + j * 668265263 + k * 1440662683) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff) / 65535.0
@nb.njit(inline='always', fastmath=True)
def vn(x, y, z):
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); a, b, c = x - i, y - j, z - k; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c)
    p = (hs(i, j, k) * (1 - a) + hs(i + 1, j, k) * a) * (1 - b) + (hs(i, j + 1, k) * (1 - a) + hs(i + 1, j + 1, k) * a) * b
    q = (hs(i, j, k + 1) * (1 - a) + hs(i + 1, j, k + 1) * a) * (1 - b) + (hs(i, j + 1, k + 1) * (1 - a) + hs(i + 1, j + 1, k + 1) * a) * b; return p * (1 - c) + q * c
@nb.njit(inline='always', fastmath=True)
def dens(x, y, z, t, o):
    """щільність: клубистий верх між −95 і −20 м, хвилі пливуть за вітром"""
    X = x + 5.5 * t; Y = y - 2.2 * t; big = vn(X / 620 + 3, Y / 900, 1.5); m = vn(X / 210, Y / 260 + 7, z / 160 + .012 * t); top = -94 + 44 * big + 62 * abs(2 * m - 1) ** .8 * (.4 + big)
    d = (top - z) / 16.0
    if d < -1.2: return 0.0
    n = 0.0; a = .5; q = 1.0
    for k in range(o): n += a * (vn(X / 74 * q + 11 * k, Y / 74 * q, z / 38 * q + .05 * t * q) - .5); a *= .55; q *= 2.13
    return min(1.0, max(0.0, d + 2.1 * n))
@nb.njit(parallel=True, fastmath=True)
def march(out, O, f, r, u, k, W, H, depth, t, Ld, amb, sun, step0):
    h, w = depth.shape; s = W / w
    for j in nb.prange(h):
        for i in range(w):
            X = ((i + .5) * s - W / 2) / k; Y = -((j + .5) * s - H / 2) / k; dx, dy, dz = f[0] + X * r[0] + Y * u[0], f[1] + X * r[1] + Y * u[1], f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); far = depth[j, i] * n; dx /= n; dy /= n; dz /= n
            if dz > -.0012: continue
            a = max(260.0, (O[2] + 6.0) / -dz); b = min(far, (O[2] + 150.0) / -dz, 15000.0)
            if b <= a: continue
            T = 1.0; c0 = c1 = c2 = 0.0; q = a + hs(i, j, 5) * step0 * .8 * (a / 900 + .35); cs = dx * Ld[0] + dy * Ld[1] + dz * Ld[2]; ph = .55 + 1.1 * max(cs, 0.0) ** 4
            for _ in range(70):
                if q > b or T < .015: break
                st = step0 * (q / 900 + .35); x, y, z = O[0] + dx * q, O[1] + dy * q, O[2] + dz * q; d = dens(x, y, z, t, 4 if q < 3500 else 3)
                if d > .004:
                    up = dens(x, y, z + 15.0, t, 2); lt = dens(x + Ld[0] * 22, y + Ld[1] * 22, z + Ld[2] * 22, t, 2); al = 1 - math.exp(-d * st * .030); sh = .16 + .84 * math.exp(-2.3 * up); sl = math.exp(-2.1 * lt) * ph + .10; e = T * al; hz = 1 - math.exp(-q / 11000.0)
                    c0 += e * ((amb[0] * sh + sun[0] * sl) * (1 - hz) + .016 * hz); c1 += e * ((amb[1] * sh + sun[1] * sl) * (1 - hz) + .031 * hz); c2 += e * ((amb[2] * sh + sun[2] * sl) * (1 - hz) + .062 * hz); T *= 1 - al
                q += st
            out[j, i, 0] = c0; out[j, i, 1] = c1; out[j, i, 2] = c2; out[j, i, 3] = 1 - T
def fog(img, c, depth, mask, t, Ld, k_sun, amb=(.040, .062, .108), sun=(.34, .50, .54)):
    """img — уже складений кадр (небо + Blender); mask — частка далеких пікселів (згладжена); накладає туман"""
    H, W = img.shape[:2]; h, w = H // 2, W // 2; D = cv2.dilate(np.where(depth > 1e9, 1e6, depth).astype(F3), np.ones((3, 3))); D = cv2.resize(D, (w, h), interpolation=cv2.INTER_NEAREST); o = np.zeros((h, w, 4), F3)
    march(o, *[np.ascontiguousarray(np.asarray(v, float)) for v in c[:4]], float(c[4]), W, H, D.astype(np.float64), float(t), np.asarray(Ld, float), np.array(amb), np.array(sun) * k_sun, 26.0)
    o = cv2.resize(cv2.GaussianBlur(o, (0, 0), .8), (W, H), interpolation=cv2.INTER_CUBIC); m = np.clip(mask, 0, 1)[..., None]; a = np.clip(o[..., 3:], 0, 1) * m; return img * (1 - a) + np.maximum(o[..., :3], 0) * m

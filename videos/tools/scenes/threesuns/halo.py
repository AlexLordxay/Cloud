# Гало з першопринципів: сотні мільйонів променів Сонця крізь шестикутні крижані призми (Снелл + Френель, дисперсія льоду) -> карта неба
#   python3 scenes/threesuns/halo.py <висота Сонця°> [млн променів]  -> work/threesuns/halo_<висота>.npz: plate (пластинки плазом), wide (пластинки, що гойдаються), rand (безладні), col (лежачі стовпчики)
import os, sys, math, numpy as np, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'threesuns')
RES = 10; AZ = 90; E0, E1 = -30, 90      # комірок на градус; азимут −90…90, висота −30…90
def spectrum():
    """довжини хвиль 400…700 нм: показник заломлення льоду (Warren 1984, наближення Коші) і лінійний sRGB, нормований до білого"""
    lam = np.linspace(400, 700, 31); n = 1.2991 + 3.19e-3 / (lam / 1000) ** 2; n = n + (1.3110 - np.interp(589, lam, n)); g = lambda m, s1, s2: np.exp(-.5 * ((lam - m) / np.where(lam < m, s1, s2)) ** 2)
    X = 1.056 * g(599.8, 37.9, 31.0) + .362 * g(442.0, 16.0, 26.7) - .065 * g(501.1, 20.4, 26.2); Y = .821 * g(568.8, 46.9, 40.5) + .286 * g(530.9, 16.3, 31.1); Z = 1.217 * g(437.0, 11.8, 36.0) + .681 * g(459.0, 26.0, 13.8); M = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]]); c = (M @ np.stack([X, Y, Z])).T; return n, c / c.mean(0)
@nb.njit(inline='always', fastmath=True)
def fres(ci, ct, n1, n2): a = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct); b = (n1 * ct - n2 * ci) / (n1 * ct + n2 * ci); return .5 * (a * a + b * b)
@nb.njit(parallel=True, fastmath=True)
def trace(N, mode, sel, tilt, asp0, asp1, nn, col, seed):
    nt = nb.get_num_threads(); w = 2 * AZ * RES; h = (E1 - E0) * RES; A = np.zeros((nt, h, w, 3), np.float32); L = len(nn); P = math.pi; r3 = math.sqrt(3.0) / 2
    for th in nb.prange(nt):
        np.random.seed(seed * 1000 + th); nx = np.zeros(8); ny = np.zeros(8); nz = np.zeros(8); d = np.zeros(8); ar = np.zeros(8)
        for i in range(6): nx[i] = math.cos(i * P / 3 + P / 6); ny[i] = math.sin(i * P / 3 + P / 6); d[i] = r3
        nz[6] = 1.0; nz[7] = -1.0
        for _ in range(N // nt):
            H = asp0 + (asp1 - asp0) * np.random.random(); d[6] = d[7] = H / 2
            for i in range(6): ar[i] = H
            ar[6] = ar[7] = 3 * r3
            # орієнтація осі c: пластинки — майже вертикальна, стовпчики — майже горизонтальна, rand — будь-яка
            if mode == 2: cz = 2 * np.random.random() - 1; sz = math.sqrt(max(0.0, 1 - cz * cz))
            else: t = np.random.normal() * tilt; b = t if mode == 0 else P / 2 + t; cz = math.cos(b); sz = math.sin(b)
            p = 2 * P * np.random.random(); q = 2 * P * np.random.random(); cx = sz * math.cos(p); cy = sz * math.sin(p); ax = -math.sin(p); ay = math.cos(p); bx = cy * 0.0 - cz * ay; by = cz * ax; bz = cx * ay - cy * ax; cq = math.cos(q); sq = math.sin(q); ex = ax * cq + bx * sq; ey = ay * cq + by * sq; ez = bz * sq; fx = -ax * sq + bx * cq; fy = -ay * sq + by * cq; fz = bz * cq      # e, f, c — осі кристала у світі
            # Сонце: диск 0,53°
            rr = .00465 * math.sqrt(np.random.random()); ph = 2 * P * np.random.random(); se = sel + rr * math.sin(ph); sa = rr * math.cos(ph) / math.cos(sel); kx = -math.cos(se) * math.sin(sa); ky = -math.cos(se) * math.cos(sa); kz = -math.sin(se); u = kx * ex + ky * ey + kz * ez; v = kx * fx + ky * fy + kz * fz; o = kx * cx + ky * cy + kz * cz
            tot = 0.0
            for i in range(8): c = -(u * nx[i] + v * ny[i] + o * nz[i]); tot += ar[i] * c if c > 0 else 0.0
            z = np.random.random() * tot; g = 0
            for i in range(8):
                c = -(u * nx[i] + v * ny[i] + o * nz[i])
                if c > 0:
                    z -= ar[i] * c; g = i
                    if z <= 0: break
            if g < 6: s1 = np.random.random() - .5; x = nx[g] * r3 - ny[g] * s1; y = ny[g] * r3 + nx[g] * s1; zz = (np.random.random() - .5) * H
            else:
                while True:
                    x = 2 * np.random.random() - 1; y = 2 * np.random.random() - 1; ok = True
                    for i in range(6): ok = ok and x * nx[i] + y * ny[i] <= r3
                    if ok: break
                zz = nz[g] * H / 2
            li = np.random.randint(0, L); n = nn[li]; ci = -(u * nx[g] + v * ny[g] + o * nz[g]); ct = math.sqrt(1 - (1 - ci * ci) / (n * n))
            if np.random.random() < fres(ci, ct, 1.0, n): u += 2 * ci * nx[g]; v += 2 * ci * ny[g]; o += 2 * ci * nz[g]; out = True
            else:
                e = 1 / n; f = e * ci - ct; u = e * u + f * nx[g]; v = e * v + f * ny[g]; o = e * o + f * nz[g]; out = False
                for _b in range(14):
                    tm = 1e9; g = 0
                    for i in range(8):
                        dn = u * nx[i] + v * ny[i] + o * nz[i]
                        if dn > 1e-9:
                            t = (d[i] - (x * nx[i] + y * ny[i] + zz * nz[i])) / dn
                            if t < tm: tm = t; g = i
                    x += u * tm; y += v * tm; zz += o * tm; ci = u * nx[g] + v * ny[g] + o * nz[g]; s2 = (1 - ci * ci) * n * n
                    if s2 < 1:
                        ct = math.sqrt(1 - s2)
                        if np.random.random() >= fres(ci, ct, n, 1.0): f = ct - n * ci; u = n * u + f * nx[g]; v = n * v + f * ny[g]; o = n * o + f * nz[g]; out = True; break
                    u -= 2 * ci * nx[g]; v -= 2 * ci * ny[g]; o -= 2 * ci * nz[g]
            if not out: continue
            vx = -(u * ex + v * fx + o * cx); vy = -(u * ey + v * fy + o * cy); vz = -(u * ez + v * fz + o * cz); el = math.degrees(math.asin(max(-1.0, min(1.0, vz)))); az = math.degrees(math.atan2(vx, vy)); i = int((az + AZ) * RES); j = int((el - E0) * RES)
            if 0 <= i < w and 0 <= j < h:
                for c_ in range(3): A[th, j, i, c_] += col[li, c_]
    B = np.zeros((h, w, 3), np.float32)
    for th in range(nt): B += A[th]
    return B
def run(sel, M=120):
    from scipy.ndimage import gaussian_filter
    n, c = spectrum(); o = {}; el = (np.arange((E1 - E0) * RES) + .5) / RES + E0
    for k, md, tl, a0, a1, f in (('plate', 0, math.radians(1.3), .12, .35, 1.0), ('wide', 0, math.radians(5.5), .12, .35, 1.0), ('rand', 2, 0, 1.2, 3.0, 1.6), ('col', 1, math.radians(.9), 1.6, 3.2, 1.2)):
        N = int(M * 1e6 * f); B = trace(N, md, math.radians(sel), tl, a0, a1, n, c, 7) / N; B = .5 * (B + B[:, ::-1]); B /= np.maximum(np.cos(np.radians(el)), .02)[:, None, None]; s = 1.6 if k == 'rand' else 1.0; o[k] = gaussian_filter(B, (s, s, 0)) * RES * RES; print(k, 'макс', o[k].max(), flush=True)
    np.savez_compressed(os.path.join(K, f'halo_{sel:g}.npz'), **{k: v.astype(np.float32) for k, v in o.items()}); return o
if __name__ == '__main__': os.makedirs(K, exist_ok=True); run(float(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 120)

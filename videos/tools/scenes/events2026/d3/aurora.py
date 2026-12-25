# 3D: полярне сяйво над Україною — Земля з рушія year2026/eng.py (NASA Blue/Black Marble) + об'ємні завіси сяйва (зелене 95–200 км,
# червоне 200–400 км, промені вздовж силових ліній магнітного поля) і кордон України світною ниткою.
import math, os, sys, json
import numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'year2026'))
import eng as E
from eng import RE, W, H, PX, keys, nrm, sm, ramp, lerp
import astronomy as A
LA0, LA1, LO0, LO1, NLA, NLO = 45.0, 78.0, -25.0, 95.0, 1500, 2400
UA = np.array(json.load(open(os.path.join(HERE, 'ukraine.json'))))
CITY = {'Київ': (50.45, 30.52), 'Львів': (49.84, 24.03), 'Харків': (49.99, 36.23), 'Одеса': (46.48, 30.73), 'Дніпро': (48.46, 35.04), 'Сімферополь': (44.95, 34.10)}
def ll(lat, lon, h=0.0):
    a, o = np.radians(lat), np.radians(lon); r = RE + h
    return np.stack([r * np.cos(a) * np.cos(o), r * np.cos(a) * np.sin(o), r * np.sin(a)], -1)

@nb.njit(parallel=True, fastmath=True)
def k_map(G, D, t):
    """footprint map of the curtains (G) and of the diffuse glow (D)"""
    n, m = G.shape
    L0 = (54.6, 56.6, 59.0, 62.2, 65.5); AM = (1.0, 0.75, 1.15, 0.8, 0.6)
    for i in nb.prange(n):
        lat = LA0 + (LA1 - LA0) * (i + 0.5) / n
        for j in range(m):
            lon = LO0 + (LO1 - LO0) * (j + 0.5) / m
            g = 0.0; d = 0.0
            wx = (E.fbm2(lon * 0.20 + 3.0 + t * 0.03, lat * 0.35 - t * 0.05, 3) - 0.5) * 9.0     # великі завитки
            wy = (E.fbm2(lon * 0.13 - 7.0 - t * 0.04, lat * 0.22 + 2.0, 3) - 0.5) * 5.0
            for q in range(5):
                x = lon + wx
                c = L0[q] + 0.035 * (lon - 31.0) + wy + (E.vn2(x * 0.45 + q * 17.0 + t * 0.16, q * 3.3) - 0.5) * 1.5 + (E.vn2(x * 1.9 + q * 9.0 - t * 0.35, q * 5.1 + t * 0.08) - 0.5) * 0.36
                s = lat - c
                if s < -0.6 or s > 3.5: continue
                pt = E.smooth(0.28, 0.72, E.vn2(x * 0.22 + q * 31.0 + t * 0.13, t * 0.10 + q))
                ry = 0.35 + 0.65 * E.vn2(x * 7.0 - t * 1.1, q * 2.0 + t * 0.3) ** 1.6 + 0.35 * E.vn2(x * 21.0 + t * 1.7, q * 4.0) ** 3
                w = 0.065
                g += AM[q] * pt * ry * (math.exp(-(s / w) ** 2) + (0.10 * math.exp(-s / 0.55) if s > 0 else 0.0))
                d += AM[q] * (0.35 + 0.65 * pt) * math.exp(-((s - 0.2) / 1.1) ** 2)
            G[i, j] = g; D[i, j] = d

@nb.njit(inline='always', fastmath=True)
def smp(M, a, b):
    n, m = M.shape
    if a < 0 or b < 0 or a >= n - 1.001 or b >= m - 1.001: return 0.0
    i = int(a); j = int(b); u = a - i; v = b - j
    return (M[i, j] * (1 - v) + M[i, j + 1] * v) * (1 - u) + (M[i + 1, j] * (1 - v) + M[i + 1, j + 1] * v) * u

@nb.njit(parallel=True, fastmath=True)
def k_aur(out, o, f, r, u, k, G, D, step, kg, kr, sd):
    Hh, Ww = out.shape[0], out.shape[1]; n, m = G.shape; RT = RE + 430.0; RB = RE + 92.0
    c2 = o[0] * o[0] + o[1] * o[1] + o[2] * o[2]
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]
            q = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= q; dy /= q; dz /= q
            b = o[0] * dx + o[1] * dy + o[2] * dz; dt = b * b - (c2 - RT * RT)
            if dt <= 0: continue
            t0 = max(0.0, -b - math.sqrt(dt)); t1 = -b + math.sqrt(dt)
            if t1 <= 0: continue
            db = b * b - (c2 - RB * RB); skip0 = 1e18; skip1 = -1.0
            dg = b * b - (c2 - RE * RE)
            if db > 0:
                skip0 = -b - math.sqrt(db); skip1 = -b + math.sqrt(db)
                if dg > 0 and -b - math.sqrt(dg) > 0: t1 = min(t1, skip0)     # далі — земля
            t = t0 + step * E.hsh(i * 0.37 + sd, j * 0.73)
            R_ = 0.0; G_ = 0.0; B_ = 0.0
            while t < t1:
                if t > skip0 and t < skip1: t = skip1; continue
                x = o[0] + dx * t; y = o[1] + dy * t; z = o[2] + dz * t
                rr = math.sqrt(x * x + y * y + z * z); h = rr - RE
                lat = math.degrees(math.asin(z / rr)) + (h - 110.0) * 0.0036        # нахил силових ліній (~68°)
                lon = math.degrees(math.atan2(y, x))
                a = (lat - LA0) / (LA1 - LA0) * n - 0.5; c = (lon - LO0) / (LO1 - LO0) * m - 0.5
                st = step * (0.6 + min(2.2, max(0.0, h - 130.0) / 70.0))
                if h < 260.0:
                    g = smp(G, a, c)
                    if g > 0.002:
                        pg = E.smooth(94.0, 108.0, h) * math.exp(-max(0.0, h - 112.0) / 30.0)
                        pp = math.exp(-((h - 97.0) / 4.5) ** 2) * g
                        G_ += g * pg * st * 1.0; R_ += g * (pg * 0.16 + pp * 0.55) * st; B_ += g * (pg * 0.40 + pp * 0.55) * st
                        ph = E.smooth(135.0, 190.0, h) * math.exp(-max(0.0, h - 190.0) / 45.0)      # пурпурні верхівки променів
                        R_ += g * ph * 0.40 * st; B_ += g * ph * 0.34 * st
                if h > 150.0:
                    d = smp(D, a, c)
                    if d > 0.002:
                        pr = E.smooth(150.0, 245.0, h) * math.exp(-max(0.0, h - 250.0) / 75.0) * d
                        R_ += pr * kr * st; G_ += pr * kr * 0.05 * st; B_ += pr * kr * 0.075 * st
                t += st
            out[j, i, 0] = R_ * kg; out[j, i, 1] = G_ * kg; out[j, i, 2] = B_ * kg

def aurora(img, c, t, gain=1.0, red=0.085, step=5.0, q=2):
    G = np.zeros((NLA, NLO), np.float32); D = np.zeros_like(G); k_map(G, D, float(t))
    o, f, r, u, k = c; a = np.zeros((H // q, W // q, 3), np.float32); v = lambda x: np.ascontiguousarray(x).astype(np.float64)
    k_aur(a, v(o), v(f), v(r), v(u), k / q, G, D, step, 0.0125 * gain, red, 0.0)
    a = cv2.GaussianBlur(a, (0, 0), 0.9); img += cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC).clip(0)
    return D

TM = A.Time.Make(2026, 1, 19, 21, 40, 0)
def sun_dir():
    g = math.radians(A.SiderealTime(TM) * 15); s = A.GeoVector(A.Body.Sun, TM, True); v = nrm([s.x, s.y, s.z]); return E.rz(-g) @ v, g
def cam_ll(lat, lon, h, tlat, tlon, th, fov, roll=0.0):
    o = ll(lat, lon, h); return E.cam(o, ll(tlat, tlon, th), nrm(o), fov, roll)
def frame(c, ta, border=0.0, gain=1.0, expo=1.0, seed=0, night=3.0, ml=0.018, cloud=0.35):
    img = np.zeros((H, W, 3), np.float32); s, g = sun_dir()
    R = E.rz(g); cs = (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4]); E.sky(img, cs, gain=0.55)
    E.earth(img, c, np.zeros(3), 0.0, s, night_k=night, expo=0.42, cloud_k=cloud, glow_k=0.5, ml=ml, det=0.4)
    aurora(img, c, ta, gain)
    lab = {}
    if border > 0:
        P = ll(UA[:, 1], UA[:, 0], 3.0); E.thread(img, c, P, 1.15 * border, sig=1.15, occ=[(np.zeros(3), RE)], halo=0.16)
    for n, (la, lo) in CITY.items():
        x, y, z = E.project(c, ll(la, lo, 2.0)); lab[n] = (float(x[0]), float(y[0]))
    return E.post(img, expo, bloom=0.55, thr=0.75, seed=seed, grain=0.008), lab
if __name__ == '__main__':
    import time
    os.makedirs('/tmp/claude-0/s/203927811242/scratchpad/o', exist_ok=True)
    for n, (c, kw) in {'a': (cam_ll(37.5, 31.5, 520, 53.5, 31.0, 0, 62), dict(border=1.0)), 'b': (cam_ll(44.0, 27.0, 380, 56.5, 33.0, 60, 66), dict(border=0.0))}.items():
        t0 = time.time(); y, l = frame(c, 3.0, **kw); cv2.imwrite(f'/tmp/claude-0/s/203927811242/scratchpad/o/{n}.jpg', E.to_u8(y)[..., ::-1]); print(n, time.time() - t0, l)
        t0 = time.time(); frame(c, 3.0, **kw); print(time.time() - t0)

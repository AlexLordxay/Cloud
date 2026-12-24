# «Скільки Земля пролетіла за 2026 рік» — the engine: camera, the real sky, the Earth (scattering air, clouds with relief and
# shadows, the Sun's glint on the ocean, city lights, airglow; mip-mapped maps, blur along longitude for the time-lapse),
# glowing 3D threads (exact gaussian line integrals, hidden behind the globe), points, the Sun's glare, post.
# World axes: equatorial J2000 (z = the north pole). Lengths: the caller's. Everything in linear light until post().
import math, os
import numpy as np
import numba as nb
import cv2

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(TOOLS, 'work', 'year2026')
RES = float(os.environ.get('RES', '1'))
W, H, FPS = int(1080 * RES), int(1920 * RES), 30
PX = W / 1080.0
RE = 6371.0; RA_ = RE + 80.0; RMOON = 1737.4

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ramp(t, a, b): return sm((t - a) / (b - a))
def lerp(a, b, k): return a + (b - a) * k
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def ease(x):
    x = min(1.0, max(0.0, x))
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def smoother(x):
    x = min(1.0, max(0.0, x)); return x * x * x * (x * (6 * x - 15) + 10)
def slerp(a, b, k):
    a = nrm(a); b = nrm(b); om = math.acos(max(-1.0, min(1.0, float(a @ b))))
    if om < 1e-6: return a
    return nrm((math.sin((1 - k) * om) * a + math.sin(k * om) * b) / math.sin(om))
def keys(t, ks):
    """smooth interpolation through (t, value) keys (monotone cubic by smoothstep pieces joined with Catmull-Rom slopes)"""
    ts = [k[0] for k in ks]; vs = [np.asarray(k[1], float) for k in ks]
    if t <= ts[0]: return vs[0]
    if t >= ts[-1]: return vs[-1]
    i = max(j for j in range(len(ts)) if ts[j] <= t)
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h
    def sl(j):
        if j == 0 or j == len(ts) - 1: return np.zeros_like(vs[0])
        return (vs[j + 1] - vs[j - 1]) / (ts[j + 1] - ts[j - 1])
    m0, m1 = sl(i) * h, sl(i + 1) * h
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * vs[i + 1] + (u3 - u2) * m1
def rot_axis(axis, ang):
    a = nrm(axis); c, s = math.cos(ang), math.sin(ang)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K
def rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def radec(ra, de):
    a, d = math.radians(ra), math.radians(de); return np.array([math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d)])

def cam(o, target, up, fov, roll=0.0): return cam_dir(o, np.asarray(target, float) - np.asarray(o, float), up, fov, roll)
def cam_dir(o, f, up, fov, roll=0.0):
    f = nrm(f); r = nrm(np.cross(f, up)); u = np.cross(r, f)
    if roll:
        c, s = math.cos(roll), math.sin(roll); r, u = r * c + u * s, -r * s + u * c
    return (np.asarray(o, float), f, r, u, (H / 2) / math.tan(math.radians(fov) / 2))
def project(c, X):
    o, f, r, u, k = c
    X = np.atleast_2d(np.asarray(X, float)) - o
    z = X @ f; zz = np.where(np.abs(z) < 1e-12, 1e-12, z)
    return W / 2 + k * (X @ r) / zz, H / 2 - k * (X @ u) / zz, z

# ---------------------------------------------------------------- the maps
_M = {}
def M(n):
    if n not in _M: _M[n] = np.load(os.path.join(WORK, n + '.npy'), mmap_mode='r')
    return _M[n]
def mips(n, k):
    key = n + '*'
    if key not in _M: _M[key] = tuple(np.load(os.path.join(WORK, f'{n}{i}.npy'), mmap_mode='r') for i in range(k))
    return _M[key]

@nb.njit(inline='always', fastmath=True)
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

@nb.njit(fastmath=True)
def make_lut(br0, br1, br2, bm):
    NH, NM = 128, 256
    T = np.zeros((NH, NM, 3), np.float32)
    for a in range(NH):
        h = (a / (NH - 1)) ** 2 * 80.0; r = RE + h
        for b in range(NM):
            mu = -1.0 + 2.0 * b / (NM - 1)
            L = -r * mu + math.sqrt(max(r * r * (mu * mu - 1) + RA_ * RA_, 0.0))
            if mu < 0 and r * r * (mu * mu - 1) + RE * RE >= 0: continue
            n = 64; dl = L / n; odr = 0.0; odm = 0.0
            for s in range(n):
                tt = (s + 0.5) * dl; hh = math.sqrt(r * r + tt * tt + 2 * r * tt * mu) - RE
                odr += math.exp(-hh / 8.0) * dl; odm += math.exp(-hh / 1.2) * dl
            T[a, b, 0] = math.exp(-(br0 * odr + bm * odm)); T[a, b, 1] = math.exp(-(br1 * odr + bm * odm)); T[a, b, 2] = math.exp(-(br2 * odr + bm * odm))
    return T
BR0, BR1, BR2, BMIE = 5.8e-3, 13.5e-3, 33.1e-3, 5e-3
def lut_():
    if 'T' not in _M: _M['T'] = make_lut(BR0, BR1, BR2, BMIE * 1.1)
    return _M['T']

@nb.njit(inline='always', fastmath=True)
def lut(T, h, mu, c):
    a = math.sqrt(min(1.0, max(0.0, h / 80.0))) * 127; b = (min(1.0, max(-1.0, mu)) + 1.0) * 0.5 * 255
    a0 = min(int(a), 126); b0 = min(int(b), 254); fa = a - a0; fb = b - b0
    return (T[a0, b0, c] * (1 - fb) + T[a0, b0 + 1, c] * fb) * (1 - fa) + (T[a0 + 1, b0, c] * (1 - fb) + T[a0 + 1, b0 + 1, c] * fb) * fa

@nb.njit(inline='always', fastmath=True)
def s3(img, u, v):
    h, w = img.shape[0], img.shape[1]
    x = (u - math.floor(u)) * w - 0.5; y = min(max(v * h - 0.5, 0.0), h - 1.001)
    x0 = int(math.floor(x)); y0 = int(y); fx = x - x0; fy = y - y0
    x0 = x0 % w; x1 = (x0 + 1) % w; y1 = min(y0 + 1, h - 1)
    a = (1 - fx) * (1 - fy); b = fx * (1 - fy); c = (1 - fx) * fy; d = fx * fy
    return (img[y0, x0, 0] * a + img[y0, x1, 0] * b + img[y1, x0, 0] * c + img[y1, x1, 0] * d,
            img[y0, x0, 1] * a + img[y0, x1, 1] * b + img[y1, x0, 1] * c + img[y1, x1, 1] * d,
            img[y0, x0, 2] * a + img[y0, x1, 2] * b + img[y1, x0, 2] * c + img[y1, x1, 2] * d)

@nb.njit(inline='always', fastmath=True)
def s1(img, u, v):
    h, w = img.shape[0], img.shape[1]
    x = (u - math.floor(u)) * w - 0.5; y = min(max(v * h - 0.5, 0.0), h - 1.001)
    x0 = int(math.floor(x)); y0 = int(y); fx = x - x0; fy = y - y0
    x0 = x0 % w; x1 = (x0 + 1) % w; y1 = min(y0 + 1, h - 1)
    return (img[y0, x0] * (1 - fx) + img[y0, x1] * fx) * (1 - fy) + (img[y1, x0] * (1 - fx) + img[y1, x1] * fx) * fy

@nb.njit(inline='always', fastmath=True)
def m3(ms, L, u, v):
    L = min(max(L, 0.0), len(ms) - 1.001); i = int(L); f = L - i
    a = s3(ms[i], u, v)
    if f < 0.02: return a
    b = s3(ms[i + 1], u, v)
    return (a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f, a[2] * (1 - f) + b[2] * f)

@nb.njit(inline='always', fastmath=True)
def m1(ms, L, u, v):
    L = min(max(L, 0.0), len(ms) - 1.001); i = int(L); f = L - i
    a = s1(ms[i], u, v)
    if f < 0.02: return a
    return a * (1 - f) + s1(ms[i + 1], u, v) * f

@nb.njit(inline='always', fastmath=True)
def hsh(x, y):
    s = math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return s - math.floor(s)
@nb.njit(inline='always', fastmath=True)
def vn2(x, y):
    xi = math.floor(x); yi = math.floor(y); fx = x - xi; fy = y - yi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    return (hsh(xi, yi) * (1 - fx) + hsh(xi + 1, yi) * fx) * (1 - fy) + (hsh(xi, yi + 1) * (1 - fx) + hsh(xi + 1, yi + 1) * fx) * fy
@nb.njit(fastmath=True)
def fbm2(x, y, o):
    s = 0.0; a = 0.5; t = 0.0
    for i in range(o):
        s += a * vn2(x, y); t += a; x, y = x * 1.62 + y * 1.21 + 3.1, y * 1.62 - x * 1.21 - 1.7; a *= 0.5
    return s / t

@nb.njit(inline='always', fastmath=True)
def cloud(ms, L, lat, lon, det, fp):
    c = m1(ms, L, (lon + math.pi) / (2 * math.pi), (math.pi / 2 - lat) / math.pi) / 255.0
    if det > 0.0 and c > 0.02:
        x = math.degrees(lon) * math.cos(lat); y = math.degrees(lat)
        d = fbm2(x * 2.6, y * 2.6, 5) - 0.5
        c = c + d * det * smooth(0.02, 0.35, c) * (1.25 - c)
    return min(1.0, max(0.0, c))

@nb.njit(parallel=True, fastmath=True)
def k_earth(out, o, f, r, u, k, s, T, day, night, clouds, sun_k, cloud_k, night_k, expo, air_k, glow_k, taps, dlon, det, spec_k, amb_k, ml):
    """the Earth at the origin (Earth-fixed frame, km); what is in out already is the space behind, dimmed by the air"""
    Hh, Ww = out.shape[0], out.shape[1]
    sx, sy, sz = s[0], s[1], s[2]
    g = 0.78; g2 = g * g
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            b = o[0] * dx + o[1] * dy + o[2] * dz; c2 = o[0] * o[0] + o[1] * o[1] + o[2] * o[2]
            RG = RE + 98.0
            dgw = b * b - (c2 - RG * RG)
            if dgw <= 0 or -b + math.sqrt(dgw) <= 0: continue
            r_ = 0.0; g_ = 0.0; b_ = 0.0; T0 = 1.0; T1 = 1.0; T2 = 1.0
            dg = b * b - (c2 - RE * RE)
            tg = -b - math.sqrt(dg) if dg > 0 else -1.0
            hit = tg > 0
            da = b * b - (c2 - RA_ * RA_)
            # airglow: a thin shell at 88–97 km, seen on the night side
            if glow_k > 0:
                RI = RE + 88.0; di = b * b - (c2 - RI * RI)
                hi = math.sqrt(dgw); lo = math.sqrt(di) if di > 0 else 0.0
                a0 = -b - hi; a1 = -b - lo; a2 = -b + lo; a3 = -b + hi
                path = max(0.0, a1 - max(0.0, a0))
                if not hit: path += max(0.0, a3 - max(0.0, a2))
                tm = max(0.0, 0.5 * (a0 + a1)); qx = o[0] + dx * tm; qy = o[1] + dy * tm; qz = o[2] + dz * tm
                nm = smooth(0.05, -0.18, (qx * sx + qy * sy + qz * sz) / math.sqrt(qx * qx + qy * qy + qz * qz))
                w = path * glow_k * nm * 1e-4
                r_ += w * 0.55; g_ += w * 1.0; b_ += w * 0.42
            if da > 0:
                t0 = max(0.0, -b - math.sqrt(da)); t1 = -b + math.sqrt(da)
                if hit: t1 = tg
                if t1 > t0:
                    mus = dx * sx + dy * sy + dz * sz
                    pr = 0.0596831 * (1 + mus * mus)
                    pm = 0.119366 * (1 - g2) * (1 + mus * mus) / ((2 + g2) * (1 + g2 - 2 * g * mus) ** 1.5)
                    N = 20; seg = (t1 - t0) / N
                    odr = 0.0; odm = 0.0; a0 = 0.0; a1 = 0.0; a2 = 0.0; q0 = 0.0; q1 = 0.0; q2 = 0.0
                    for q in range(N):
                        tt = t0 + (q + 0.5) * seg
                        qx = o[0] + dx * tt; qy = o[1] + dy * tt; qz = o[2] + dz * tt
                        rq = math.sqrt(qx * qx + qy * qy + qz * qz); hq = rq - RE
                        dr = math.exp(-hq / 8.0) * seg; dm = math.exp(-hq / 1.2) * seg
                        odr += dr * 0.5; odm += dm * 0.5
                        ms = (qx * sx + qy * sy + qz * sz) / rq
                        e0 = math.exp(-(BR0 * odr + BMIE * 1.1 * odm)); e1 = math.exp(-(BR1 * odr + BMIE * 1.1 * odm)); e2 = math.exp(-(BR2 * odr + BMIE * 1.1 * odm))
                        l0 = lut(T, hq, ms, 0); l1 = lut(T, hq, ms, 1); l2 = lut(T, hq, ms, 2)
                        a0 += dr * e0 * l0; a1 += dr * e1 * l1; a2 += dr * e2 * l2
                        q0 += dm * e0 * l0; q1 += dm * e1 * l1; q2 += dm * e2 * l2
                        odr += dr * 0.5; odm += dm * 0.5
                    T0 = math.exp(-(BR0 * odr + BMIE * 1.1 * odm)); T1 = math.exp(-(BR1 * odr + BMIE * 1.1 * odm)); T2 = math.exp(-(BR2 * odr + BMIE * 1.1 * odm))
                    r_ += sun_k * air_k * (a0 * BR0 * pr * 1.25 + q0 * BMIE * pm)
                    g_ += sun_k * air_k * (a1 * BR1 * pr * 1.25 + q1 * BMIE * pm)
                    b_ += sun_k * air_k * (a2 * BR2 * pr * 1.25 + q2 * BMIE * pm)
            if hit:
                nx = (o[0] + dx * tg) / RE; ny = (o[1] + dy * tg) / RE; nz = (o[2] + dz * tg) / RE
                lat = math.asin(min(1.0, max(-1.0, nz))); lon0 = math.atan2(ny, nx)
                vn = max(0.04, -(nx * dx + ny * dy + nz * dz))
                fp = tg / k / n / math.sqrt(vn)
                L = math.log2(max(fp / 2.443, 0.25)); Lc = L - 1.0
                mun = nx * sx + ny * sy + nz * sz
                ts0 = lut(T, 0.0, mun, 0); ts1 = lut(T, 0.0, mun, 1); ts2 = lut(T, 0.0, mun, 2)
                lam = max(0.0, mun)
                amb = amb_k * smooth(-0.12, 0.25, mun)
                dk = smooth(0.06, -0.14, mun)
                # the Sun along the ground: clouds' relief and shadows
                cl_ = math.cos(lat)
                ex = -math.sin(lon0); ey = math.cos(lon0)
                se = sx * ex + sy * ey
                sn_ = -sx * math.sin(lat) * math.cos(lon0) - sy * math.sin(lat) * math.sin(lon0) + sz * cl_
                sl = math.sqrt(se * se + sn_ * sn_) + 1e-6
                rel = 6.0 / max(lam, 0.18) / RE                      # a cloud top ~6 km up throws its shadow this far
                olat = sn_ / sl * rel; olon = se / sl * rel / max(cl_, 0.05)
                jt = hsh(i * 0.731, j * 0.417) if taps > 1 else 0.5
                A0 = 0.0; A1 = 0.0; A2 = 0.0; NL = 0.0; ma = ml * dk
                dd = det * smooth(40.0, 6.0, fp)
                for q in range(taps):
                    lon = lon0 + ((q + jt) / taps - 0.5) * dlon
                    uu = (lon + math.pi) / (2 * math.pi); vv = (math.pi / 2 - lat) / math.pi
                    dr_, dg_, db_ = m3(day, L, uu, vv)
                    dr_ /= 255.0; dg_ /= 255.0; db_ /= 255.0
                    water = smooth(0.0, 0.10, db_ - dr_ * 1.15) * smooth(-0.02, 0.05, db_ - dg_)
                    dr_ = dr_ ** 2.2; dg_ = dg_ ** 2.2; db_ = db_ ** 2.2
                    lum = 0.3 * dr_ + 0.6 * dg_ + 0.1 * db_
                    # the sea seen from space is nearly black-blue; the land is muted (Apollo/EPIC photographs)
                    dr_ = (lum + (dr_ - lum) * 0.88) * (1 - water) + (0.004 + dr_ * 0.30) * water
                    dg_ = (lum + (dg_ - lum) * 0.82) * (1 - water) + (0.011 + dg_ * 0.27) * water
                    db_ = (lum + (db_ - lum) * 0.90) * (1 - water) + (0.030 + db_ * 0.21) * water
                    cc = 0.0; sh = 1.0; relk = 1.0
                    if cloud_k > 0:
                        c0 = cloud(clouds, Lc, lat, lon, dd, fp)
                        cc = smooth(0.10, 0.95, c0) * cloud_k
                        if lam > 0:
                            c1 = cloud(clouds, Lc, lat + olat, lon + olon, 0.0, fp)
                            sh = 1.0 - 0.55 * smooth(0.15, 0.9, c1) * cloud_k
                            relk = min(1.25, max(0.55, 1.0 + (c0 - c1) * 1.1))
                    # glint of the Sun on the water
                    sp = 0.0
                    if water > 0.01 and lam > 0 and spec_k > 0:
                        hx = sx - dx; hy = sy - dy; hz = sz - dz; hn = math.sqrt(hx * hx + hy * hy + hz * hz)
                        nh = max(0.0, (nx * hx + ny * hy + nz * hz) / hn)
                        fr = 0.02 + 0.98 * (1.0 - vn) ** 5
                        sp = (math.exp(-(1 - nh) * 42.0) * 0.16 + math.exp(-(1 - nh) * 260.0) * 0.30) * (0.35 + fr * 3.0) * spec_k * water * sh
                    A0 += (dr_ * (1 - cc)) * (lam * ts0 * sh + amb * 0.55 + ma * 0.62) + 0.86 * cc * (lam * ts0 * relk + amb * 0.7 + ma * 0.62) + sp * ts0 * (1 - cc)
                    A1 += (dg_ * (1 - cc)) * (lam * ts1 * sh + amb * 0.75 + ma * 0.80) + 0.87 * cc * (lam * ts1 * relk + amb * 0.85 + ma * 0.80) + sp * ts1 * (1 - cc)
                    A2 += (db_ * (1 - cc)) * (lam * ts2 * sh + amb * 1.0 + ma * 1.15) + 0.90 * cc * (lam * ts2 * relk + amb * 1.0 + ma * 1.15) + sp * ts2 * (1 - cc)
                    if night_k > 0 and dk > 0:
                        NL += m1(night, L + 0.3, uu, vv) / 65535.0 * (1 - cc * 0.75)
                A0 /= taps; A1 /= taps; A2 /= taps; NL = NL / taps * night_k * dk
                w = min(1.0, NL / max(1e-6, night_k) * 2.2)            # the bright centres whiter
                r_ += A0 * sun_k * T0 + NL * 1.0 * T0
                g_ += A1 * sun_k * T1 + NL * (0.60 + 0.22 * w) * T1
                b_ += A2 * sun_k * T2 + NL * (0.28 + 0.34 * w) * T2
                out[j, i, 0] = r_ * expo * 0.97; out[j, i, 1] = g_ * expo; out[j, i, 2] = b_ * expo * 1.12
            else:
                out[j, i, 0] = out[j, i, 0] * T0 + r_ * expo; out[j, i, 1] = out[j, i, 1] * T1 + g_ * expo; out[j, i, 2] = out[j, i, 2] * T2 + b_ * expo

def earth(img, c, E, gst, s, sun_k=18.0, cloud_k=0.85, night_k=2.2, expo=0.30, air_k=0.75, glow_k=1.0, spin=0.0, taps=1, det=0.5, spec=1.0, amb=0.10, km=1.0, ml=0.010):
    """the Earth's centre at E (world, equatorial), turned by gst (rad), the Sun towards s; spin: rad turned during the exposure; km: km per world unit"""
    R = rz(-gst)
    o, f, r, u, k = c
    a = lambda v: np.ascontiguousarray(R @ np.asarray(v, float))
    k_earth(img, a((np.asarray(o) - np.asarray(E)) * km), a(f), a(r), a(u), k, a(s), lut_(), mips('day', 8), mips('night', 8), mips('cloud', 7),
            sun_k, cloud_k, night_k, expo, air_k, glow_k, int(taps), float(spin), det, spec, amb, ml)

# ---------------------------------------------------------------- the sky
@nb.njit(parallel=True, fastmath=True)
def k_sky(out, f, r, u, k, sky, gain):
    Hh, Ww = out.shape[0], out.shape[1]
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            ra = math.atan2(dy, dx); de = math.asin(min(1.0, max(-1.0, dz / n)))
            a, b, c = s3(sky, 0.5 - ra / (2 * math.pi), 0.5 - de / math.pi)
            out[j, i, 0] += a * gain; out[j, i, 1] += b * gain; out[j, i, 2] += c * gain

@nb.njit(parallel=True, fastmath=True)
def k_points(out, x, y, sig, cr, cg, cb):
    """additive gaussians (peak = colour)"""
    Hh, Ww = out.shape[0], out.shape[1]
    NB = 24
    for q in nb.prange(NB):
        ya = Hh * q // NB; yb = Hh * (q + 1) // NB
        for n in range(x.size):
            s = sig[n]; pad = 3.2 * s + 1
            if y[n] + pad < ya or y[n] - pad > yb or x[n] + pad < 0 or x[n] - pad > Ww: continue
            x0 = max(0, int(x[n] - pad)); x1 = min(Ww, int(x[n] + pad) + 1); y0 = max(ya, int(y[n] - pad)); y1 = min(yb, int(y[n] + pad) + 1)
            i2 = 0.5 / (s * s)
            for j in range(y0, y1):
                dy = j + 0.5 - y[n]; ey = math.exp(-dy * dy * i2)
                for i in range(x0, x1):
                    dx = i + 0.5 - x[n]; w = ey * math.exp(-dx * dx * i2)
                    out[j, i, 0] += w * cr[n]; out[j, i, 1] += w * cg[n]; out[j, i, 2] += w * cb[n]

def points(img, x, y, sig, rgb):
    x = np.asarray(x, np.float64); n = x.size
    if n == 0: return
    y = np.asarray(y, np.float64); sig = np.broadcast_to(np.asarray(sig, np.float64), (n,)).copy()
    rgb = np.broadcast_to(np.asarray(rgb, np.float64), (n, 3)).copy()
    k_points(img, x, y, np.maximum(sig, 0.45), rgb[:, 0].copy(), rgb[:, 1].copy(), rgb[:, 2].copy())

_C = {}
def catalog():
    if 'v' not in _C:
        import json
        d = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))
        v = []; m = []; bv = []
        for q in d['features']:
            ra, de = q['geometry']['coordinates']; v.append(radec(ra, de)); m.append(q['properties']['mag'])
            try: bv.append(float(q['properties'].get('bv') or 0.6))
            except Exception: bv.append(0.6)
        _C['v'] = np.array(v); _C['m'] = np.array(m)
        b = np.clip(np.array(bv), -0.3, 2.0)
        _C['c'] = np.stack([np.clip(0.75 + 0.35 * b, 0.6, 1.0), np.clip(0.86 - 0.06 * b, 0.6, 0.95), np.clip(1.15 - 0.45 * b, 0.35, 1.0)], 1)
    return _C['v'], _C['m'], _C['c']

def sky(img, c, gain=1.0, stars=1.0, band=1.0):
    """the real sky: the faint stars and the Milky Way from NASA's Deep Star Maps, the naked-eye stars from the Yale catalogue"""
    o, f, r, u, k = c
    if band > 0: k_sky(img, np.ascontiguousarray(f), np.ascontiguousarray(r), np.ascontiguousarray(u), k, M('sky'), gain * band * 1.6)
    if stars > 0:
        v, m, col = catalog()
        z = v @ f; ok = z > 0.05
        x = W / 2 + k * (v[ok] @ r) / z[ok]; y = H / 2 - k * (v[ok] @ u) / z[ok]
        s = (x > -20) & (x < W + 20) & (y > -20) & (y < H + 20)
        lum = 10 ** (-0.4 * (m[ok][s] - 2.6)) * gain * stars
        sg = (0.72 + 0.30 * np.minimum(lum, 6.0) ** 0.4) * max(PX, 0.6)
        points(img, x[s], y[s], sg, col[ok][s] * np.minimum(lum, 9.0)[:, None] * 0.9)

# ---------------------------------------------------------------- the threads
@nb.njit(parallel=True, fastmath=True)
def k_lines(out, a, b, sig, wa, wb, col):
    """segments a[n]->b[n] (px), gaussian profile sig[n]; brightness wa->wb along; the ends integrate exactly, so joints don't show"""
    Hh, Ww = out.shape[0], out.shape[1]
    NB = 32; q2 = math.sqrt(2.0)
    for q in nb.prange(NB):
        ya = Hh * q // NB; yb = Hh * (q + 1) // NB
        for n in range(a.shape[0]):
            s = sig[n]; pad = 3.0 * s + 1
            ax = a[n, 0]; ay = a[n, 1]; bx = b[n, 0]; by = b[n, 1]
            lo = min(ay, by) - pad; hi = max(ay, by) + pad
            if hi < ya or lo > yb: continue
            lx = min(ax, bx) - pad; hx = max(ax, bx) + pad
            if hx < 0 or lx > Ww: continue
            dx = bx - ax; dy = by - ay; L = math.sqrt(dx * dx + dy * dy)
            if L < 1e-9: continue
            dx /= L; dy /= L
            i2 = 0.5 / (s * s); se = 1.0 / (q2 * s)
            for j in range(max(ya, int(lo)), min(yb, int(hi) + 1)):
                py = j + 0.5 - ay
                # the part of this row near the segment
                x0 = lx; x1 = hx
                if abs(dy) > 0.05:
                    xc = ax + dx * (py / dy); e = pad / abs(dy)
                    x0 = max(x0, xc - e); x1 = min(x1, xc + e)
                for i in range(max(0, int(x0)), min(Ww, int(x1) + 1)):
                    px = i + 0.5 - ax
                    d = px * dy - py * dx; e2 = d * d * i2
                    if e2 > 6.0: continue
                    t = px * dx + py * dy
                    w = 0.5 * (math.erf((L - t) * se) + math.erf(t * se))
                    if w <= 0.001: continue
                    kk = min(1.0, max(0.0, t / L))
                    w *= math.exp(-e2) * (wa[n] * (1 - kk) + wb[n] * kk)
                    out[j, i, 0] += w * col[n, 0]; out[j, i, 1] += w * col[n, 1]; out[j, i, 2] += w * col[n, 2]

GOLD = np.array([1.0, 0.66, 0.26])
def thread(img, c, P, w, col=GOLD, sig=1.0, occ=None, world=None, near=1e-6, halo=0.0, minw=0.55, maxs=40.0):
    """a glowing thread through the 3D points P (N, 3), brightness w (N or scalar); sig px, or world = its radius in world units;
    occ: [(centre, radius), …] spheres that hide it; halo: a wide soft glow under it"""
    o, f, r, u, k = c
    P = np.asarray(P, float); n = len(P)
    if n < 2: return
    w = np.broadcast_to(np.asarray(w, float), (n,)).copy()
    X = P - o; z = X @ f
    vis = np.ones(n)
    for (C, R) in (occ or []):
        Q = np.asarray(C, float) - o; L2 = np.maximum((X * X).sum(1), 1e-30); tc = np.clip((X @ Q) / L2, 0, 1)
        d = np.linalg.norm(X * tc[:, None] - Q, axis=1)
        vis *= np.where(tc < 1.0, np.clip((d / R - 0.999) * 400, 0, 1), 1.0)
    w = w * vis
    ok = (z[:-1] > near) & (z[1:] > near) & ((w[:-1] > 1e-4) | (w[1:] > 1e-4))
    if not ok.any(): return
    zz = np.where(z > near, z, 1.0)
    x = W / 2 + k * (X @ r) / zz; y = H / 2 - k * (X @ u) / zz
    a = np.stack([x[:-1], y[:-1]], 1)[ok]; b = np.stack([x[1:], y[1:]], 1)[ok]
    wa, wb = w[:-1][ok], w[1:][ok]
    if world is not None:
        s = world * k / (0.5 * (z[:-1] + z[1:]))[ok]
        att = np.minimum(1.0, s / (minw * PX)); s = np.clip(s, minw * PX, maxs * PX); wa = wa * att; wb = wb * att
    else: s = np.full(len(a), sig * PX)
    m = np.isfinite(a).all(1) & np.isfinite(b).all(1) & (np.abs(a).max(1) < 1e6) & (np.abs(b).max(1) < 1e6)
    a, b, s, wa, wb = a[m], b[m], s[m], wa[m], wb[m]
    if not len(a): return
    cc = np.broadcast_to(np.asarray(col, float), (len(a), 3)).copy() if np.ndim(col) == 1 else np.asarray(col, float)[:-1][ok][m].copy()
    k_lines(img, np.ascontiguousarray(a), np.ascontiguousarray(b), np.ascontiguousarray(s), np.ascontiguousarray(wa), np.ascontiguousarray(wb), cc)
    if halo > 0:
        k_lines(img, np.ascontiguousarray(a), np.ascontiguousarray(b), np.ascontiguousarray(s * 5.5), np.ascontiguousarray(wa * halo), np.ascontiguousarray(wb * halo), cc)

# ---------------------------------------------------------------- the Sun: disc + photographic glare
def sun_glare(img, x, y, rp, gain=1.0, disc=60.0, col=(1.0, 0.93, 0.82), rays=1.0, size=1.0):
    """at screen (x, y), disc radius rp px"""
    yy, xx = np.ogrid[0:H, 0:W]
    dx = (xx + 0.5 - x).astype(np.float32); dy = (yy + 0.5 - y).astype(np.float32)
    d = np.sqrt(dx * dx + dy * dy) / PX; rr = max(rp / PX, 0.4)
    v = np.clip((rr + 0.6 - d), 0, 1) * disc
    c = np.array(col, np.float32)
    g1 = 1.0 / (1 + (d / (rr * 0.9 + 5 * size)) ** 2.6) * 1.6 + 0.10 / (1 + (d / (70 * size)) ** 2.0) + 0.014 / (1 + (d / (260 * size)) ** 2.4)
    th = np.arctan2(dy, dx)
    st = 0.5 + 0.5 * np.cos(th * 6 + 0.5); st = 0.55 * st ** 40 + 0.45 * (0.5 + 0.5 * np.cos(th * 11 + 1.3)) ** 14 * (0.5 + 0.5 * np.cos(th * 3 + 0.4)) + 0.30 * (0.5 + 0.5 * np.cos(th * 23 + 2.1)) ** 6 * (0.5 + 0.5 * np.cos(th * 5 + 2.0))
    ray = st * np.exp(-d / (95 * size)) * 0.12 * rays
    img += ((v + (g1 + ray) * gain)[..., None] * c).astype(np.float32) + ((0.05 / (1 + (d / (130 * size)) ** 2.4) * gain)[..., None] * np.array([1.0, 0.55, 0.25], np.float32)).astype(np.float32)

# ---------------------------------------------------------------- post
def aces(v): return np.clip((v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14), 0, 1)
def post(img, expo=1.0, bloom=0.5, thr=0.8, vig=0.24, sat=1.08, grain=0.010, seed=0, black=0.0):
    x = np.nan_to_num(img, nan=0.0, posinf=80.0, neginf=0.0).astype(np.float32) * expo
    b = np.minimum(np.maximum(x - thr, 0), 40)
    if b.max() > 0:
        s = cv2.resize(b, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        acc = np.zeros_like(s)
        for sg, wt in ((1.6, 0.42), (5, 0.30), (16, 0.20), (48, 0.14)):
            acc += cv2.GaussianBlur(s, (0, 0), max(0.5, sg * PX)) * wt
        x = x + cv2.resize(acc, (W, H), interpolation=cv2.INTER_LINEAR) * bloom
    yy, xx = np.ogrid[0:H, 0:W]
    v = 1 - vig * ((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2) * 2
    x = x * v[..., None].astype(np.float32)
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    y = x * (aces(lum) / np.maximum(lum, 1e-6))[..., None] * 0.6 + aces(x) * 0.4
    l = y.mean(axis=2, keepdims=True)
    y = np.clip(l + (y - l) * sat - black, 0, 1) ** (1 / 2.2)
    if grain > 0:
        rng = np.random.default_rng(seed)
        n = rng.standard_normal((H, W), np.float32)
        y = y + (n * grain * (0.35 + 0.65 * np.clip(1 - y.mean(2), 0, 1)))[..., None]
    return np.clip(y, 0, 1)
def to_u8(a): return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

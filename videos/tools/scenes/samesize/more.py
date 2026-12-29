# Фінал: повне затемнення 2.08.2027 над Гібралтарською протокою, Тарифа (Іспанія), 08:47 UT. Висоти світил — справжні; гори — силует за рельєфом SRTM; море — розрахунок
import os, sys, math, gzip, urllib.request, numpy as np, numba as nb, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'year2026'), ('.',))]
import ecl as EC, foto
from ecl import E, W, H, F3, K, memo, ease
from kosmos import pk, post, nrm
LA, LO, AZ0 = 36.006, -5.604, 95.2; UT = (2027, 8, 2, 8, 47, 20); HC = 14.0
def tile(n):
    p = os.path.join(K, 'dem', n + '.hgt')
    if not os.path.exists(p): open(p, 'wb').write(gzip.decompress(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/skadi/{n[:3]}/{n}.hgt.gz', timeout=120).read()))
    return np.fromfile(p, '>i2').reshape(3601, 3601).astype(F3)
def ridge():
    """профіль гір на обрії: азимут (−30…30° від осі) -> висота, градуси, і відстань"""
    def g():
        T = {(a, o): tile(f'N{a}W00{o}') for a in (35, 36) for o in (5, 6)}; az = np.radians(np.linspace(-30, 30, 2400)); D = np.arange(1500, 70000, 60.0); el = np.full(2400, -9.0); ds = np.zeros(2400)
        for d in D:
            b = az + math.radians(AZ0); la = LA + d * np.cos(b) / 111200; lo = LO + d * np.sin(b) / (111320 * math.cos(math.radians(LA))); h = np.zeros(2400)
            for (a, o), t in T.items(): m = (np.floor(la) == a) & (np.floor(lo) == -o); h[m] = t[np.clip(((a + 1 - la[m]) * 3600).astype(int), 0, 3600), np.clip(((lo[m] + o) * 3600).astype(int), 0, 3600)]
            e = np.degrees(np.arctan2(h - HC - d * d / 14.6e6, d)); m = (e > el) & (h > 3); el[m] = e[m]; ds[m] = d
        return el, ds
    return memo('ridge', g)
@nb.njit(inline='always', fastmath=True)
def sky(dx, dy, dz, s, tot):
    """небо в місячній тіні: темне вгорі, заграва довкола всього обрію"""
    el = math.degrees(math.asin(min(1.0, max(0.0, dz)))); az = math.degrees(math.atan2(dx, dy)); g = math.exp(-el / 3.6) * (.85 + .30 * math.sin(az * .05 + .7)); m = math.exp(-el / 10.0); u = math.exp(-el / 34.0); cs = dx * s[0] + dy * s[1] + dz * s[2]; a = math.degrees(math.acos(min(1.0, cs))); h = .012 / (1 + (a / 5.0) ** 1.7); return .62 * g + .070 * m + .0095 * u + .0035 + h * .9, .285 * g + .052 * m + .0145 * u + .0060 + h * .95, .082 * g + .066 * m + .0330 * u + .0145 + h
@nb.njit(inline='always', fastmath=True)
def wave(x, y, t, fp):
    """похил хвиль (gx, gy); дрібні хвилі зникають удалині"""
    gx = gy = 0.0
    for i, (L, A_, c, a) in enumerate(((46.0, .050, 7.5, -.55), (21.0, .055, 5.2, .30), (9.5, .060, 3.6, -.15), (4.2, .062, 2.5, .75), (1.9, .060, 1.7, -.95), (.85, .055, 1.2, .2))):
        w = min(1.0, max(0.0, (L / (fp * 2.2) - .6) / 1.6))
        if w <= 0: continue
        ca, sa = math.cos(a), math.sin(a); u = (x * ca + y * sa) / L - c * t / L; v = (-x * sa + y * ca) / (L * 2.6); e = .06; n0 = foto.vn3(u * 2.2 + 7 * i, v * 2.2, .22 * t * c / L + i); n1 = foto.vn3((u + e) * 2.2 + 7 * i, v * 2.2, .22 * t * c / L + i); n2 = foto.vn3(u * 2.2 + 7 * i, (v + e) * 2.2, .22 * t * c / L + i); du = (n1 - n0) / e * A_ * w; dv = (n2 - n0) / e * A_ * w / 2.6; gx += du * ca - dv * sa; gy += du * sa + dv * ca
    return gx, gy
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_more(out, f, r, u, k, s, t, hc, tot):
    Hh, Ww = out.shape[0], out.shape[1]
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            if dz > -.0021: a, b, c = sky(dx, dy, max(dz, 0.0), s, tot); out[j, i, 0] += a; out[j, i, 1] += b; out[j, i, 2] += c; continue
            d = hc / -dz; x = dx * d; y = dy * d; fp = d / k / math.sqrt(-dz + .02); S0 = S1 = S2 = 0.0
            for q in range(3):
                gx, gy = wave(x + (q - 1) * fp * .4, y, t, fp); m = 1 / math.sqrt(1 + gx * gx + gy * gy); nx = -gx * m; ny = -gy * m; nz = m; c0 = -(dx * nx + dy * ny + dz * nz)
                if c0 < .02: c0 = .02
                rx = dx + 2 * c0 * nx; ry = dy + 2 * c0 * ny; rz = abs(dz + 2 * c0 * nz); fr = .02 + .98 * (1 - c0) ** 5; fr = min(fr, .82); a, b, c = sky(rx, ry, rz, s, tot); cs = rx * s[0] + ry * s[1] + rz * s[2]; gl = math.exp(-(1 - cs) * 190.0) * .30 + math.exp(-(1 - cs) * 26.0) * .035; S0 += a * fr + gl * fr * 1.0 + .0030 * (1 - fr); S1 += b * fr + gl * fr * 1.04 + .0062 * (1 - fr); S2 += c * fr + gl * fr * 1.10 + .0105 * (1 - fr)
            h = math.exp(-d / 9000.0); a, b, c = sky(dx, dy, .004, s, tot); out[j, i, 0] += S0 / 3 * h + a * (1 - h) * .55; out[j, i, 1] += S1 / 3 * h + b * (1 - h) * .55; out[j, i, 2] += S2 / 3 * h + c * (1 - h) * .55
def loc(az, el): a, e = math.radians(az - AZ0), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
def eph():
    def g():
        t = A.Time.Make(*UT); ob = A.Observer(LA, LO, 20); h = lambda b: (lambda q: A.Horizon(t, ob, q.ra, q.dec, A.Refraction.Normal))(A.Equator(b, t, ob, True, True)); return {n: loc(h(b).azimuth, h(b).altitude) for n, b in (('sun', A.Body.Sun), ('venus', A.Body.Venus), ('mercury', A.Body.Mercury), ('jupiter', A.Body.Jupiter))}
    return memo('eph', g)
def rot():
    def g():
        import nycam as N; return N.hor2eq(AZ0, UT, LA, LO)
    return memo('hor', g)
def folk(img, c, t):
    """скеля з кількома людьми — силуети"""
    q = 4; k = c[4]; al = np.zeros((H * q, W * q), np.uint8); r = np.random.default_rng(7); D = 62.0; g_ = memo('rock', lambda: [np.random.default_rng(3 + i).normal(0, 1, 400) for i in range(5)]); nz = lambda X: sum(a_ * float(np.interp(X * f_ + 200, np.arange(400), v_)) for a_, f_, v_ in zip((.55, .34, .20, .11, .05), (.35, .8, 1.9, 4.3, 9.0), g_)); hz = lambda X: -HC + 8.0 + 1.5 * math.exp(-((X + 6.8) / 5.2) ** 4) - .030 * (X + 7) ** 2 * (1 if X > -7 else .16) - 1.6 * max(0.0, X + .5) ** .8 + nz(X) * (.22 if -11.6 < X < -2.4 else .9)
    def P(X, Z): x, y, z = E.project(c, np.array([X, D, Z])); return int(round(float(x[0]) * q)), int(round(float(y[0]) * q))
    xs = np.linspace(-30, 14, 900); poly = np.array([P(x, hz(x)) for x in xs] + [P(14, -60), P(-30, -60)]); cv2.fillPoly(al, [poly.reshape(-1, 1, 2)], 255, cv2.LINE_AA); pm = k / D * q
    def ln(a, b, w): cv2.line(al, P(*a), P(*b), 255, max(1, int(round(w * pm))), cv2.LINE_AA)
    for X, h, arm, ph in ((-10.4, 1.74, 0, .1), (-9.5, 1.62, 0, 1.4), (-7.6, 1.80, 1, 2.2), (-6.4, 1.15, 2, 3.1), (-5.6, 1.70, 0, 4.0), (-3.2, 1.77, 3, 5.2)):
        g = hz(X) - .05; sw = .02 * math.sin(t * 1.3 + ph); hp, sh, hd = g + h * .49, g + h * .81, g + h * .925; w = h / 1.75
        ln((X - .11 * w, g), (X - .06 * w, hp), .15 * w); ln((X + .13 * w, g), (X + .06 * w, hp), .15 * w); cv2.fillPoly(al, [np.array([P(X - .19 * w + sw, sh), P(X + .19 * w + sw, sh), P(X + .15 * w, hp - .05), P(X - .15 * w, hp - .05)]).reshape(-1, 1, 2)], 255, cv2.LINE_AA); ln((X + sw, sh), (X + sw, sh + .09 * w), .12 * w); cv2.ellipse(al, P(X + sw * 1.2 - .01, hd + .01), (max(1, int(.092 * w * pm)), max(1, int(.118 * w * pm))), 0, 0, 360, 255, -1, cv2.LINE_AA)
        for sd in (-1, 1):
            up = (arm == 1 and sd == 1) or (arm == 2 and sd == -1) or arm == 3
            if up and arm == 3: e_ = (X + sd * .30 * w, sh - .16 * w); h_ = (X + sd * .10 * w, hd + .02 * w)
            elif up: e_ = (X + sd * .30 * w, sh + .10 * w); h_ = (X + sd * .42 * w, sh + .42 * w)
            else: e_ = (X + sd * .25 * w, sh - .28 * w); h_ = (X + sd * .22 * w, sh - .55 * w)
            ln((X + sd * .18 * w + sw, sh - .04), e_, .10 * w); ln(e_, h_, .085 * w)
    m = cv2.resize(al, (W, H), interpolation=cv2.INTER_AREA).astype(F3)[..., None] / 255; img[:] = img * (1 - m) + F3((.0042, .0044, .0062)) * m
def more(t):
    """47,7…55: від корони зблизька — до моря, людей і всього неба"""
    fov = pk(t, ((47.3, 5.2), (48.0, 6.0), (49.6, 34), (50.8, 58), (52.5, 62), (56, 63)), True); w = pk(t, ((47.3, 0), (48.1, .02), (50.6, .97), (52, 1), (56, 1))); e = eph(); s = e['sun']; el0 = math.degrees(math.asin(s[2])); pt = el0 * (1 - w) + 17.0 * w - .02 * (t - 50) * w + (1 - w) * .0; c = E.cam_dir((0, 0, 0), loc(AZ0 + 1.2 * w, pt), (0, 0, 1), fov); img = np.zeros((H, W, 3), F3); a = lambda v: np.ascontiguousarray(np.asarray(v, float)); st = np.zeros_like(img); R = rot(); E.sky(st, (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4]), gain=.30, band=0.0); yy = np.arange(H); elr = np.degrees(np.arcsin(np.clip((c[1][2] - (yy + .5 - H / 2) / c[4] * c[3][2]) / np.sqrt(1 + ((yy + .5 - H / 2) / c[4]) ** 2), -1, 1))); img += st * np.clip((elr - 12) / 22, 0, 1)[:, None, None].astype(F3); k_more(img, a(c[1]), a(c[2]), a(c[3]), float(c[4]), a(s), float(t), HC, 1.0)
    # гори на тому березі
    if fov > 20:
        el, ds = ridge(); y, x = np.mgrid[:H, :W].astype(F3); X = (x + .5 - W / 2) / c[4]; Y = -(y + .5 - H / 2) / c[4]; d = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; n = np.sqrt(sum(v * v for v in d)); az = np.degrees(np.arctan2(d[0], d[1])); ep = np.degrees(np.arcsin(d[2] / n)); xi = ((az + 30) / 60 * 2399).astype(F3); top = np.interp(xi, np.arange(2400), el); dd = np.interp(xi, np.arange(2400), ds); m = np.clip((top - ep) * c[4] * math.pi / 180 + .5, 0, 1) * np.clip((ep + .12) * c[4] * math.pi / 180 + .5, 0, 1) * (top > -.10); hz = 1 - np.exp(-dd / 42000); col = F3((.007, .009, .016)) * (1 - hz[..., None]) + F3((.17, .092, .050)) * hz[..., None]; img = img * (1 - m[..., None]) + col * m[..., None]
    X = E.project(c, s * 1e6); cx, cy = float(X[0][0]), float(X[1][0]); px = c[4] * math.tan(math.radians(.2636)); big = .5 + .5 * (1 - w)
    EC.eclipse(cx, cy, px, ratio=1.038, dx=.004, dy=.006, cor=1.0 + .5 * w, photo=0, chrom=.8, shine=.020 * (1 - w) + .004, bg=img, rot=-.5)
    for n_, sz, b in (('venus', 1.9, 1.6), ('mercury', 1.2, .55), ('jupiter', 1.25, .60)):
        q = E.project(c, e[n_] * 1e6)
        if q[2][0] > 0 and -20 < q[0][0] < W + 20 and -20 < q[1][0] < H + 20: E.points(img, [q[0][0]] * 2, [q[1][0]] * 2, [sz * .8, sz * 3.2], np.array([[1, .97, .90], [.045, .043, .04]]) * b)
    if fov > 30: folk(img, c, t)
    return post(img, t, bloom=.20, expo=1.18, sat=1.08, vig=.24), {'venus': [float(v) for v in (E.project(c, e['venus'] * 1e6)[0][0], E.project(c, e['venus'] * 1e6)[1][0])], 'mercury': [float(v) for v in (E.project(c, e['mercury'] * 1e6)[0][0], E.project(c, e['mercury'] * 1e6)[1][0])], 'sun': [cx, cy, px]}

# ЗГЕНЕРОВАНО gen_tin.py — не правити
# Вечір біжить Україною: Земля зблизька (карти 463 м/піксель, справжній рельєф із тінями, хмари з підсвіткою, повітря, вогні міст окремими точками)
#   python3 scenes/lastsunset/evening.py out.jpg lat lon alt az pitch fov HH MM [roll]
import os, sys, math, numpy as np, numba as nb, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import eng as E, aurora as AU
from eng import RE, W, H, smooth, hsh, fbm2, BR0, BR1, BR2, BMIE
F3 = np.float32; K = os.path.join(HERE, '..', '..', 'work', 'samesize'); MM = {}; RT = RE + 80.0; BM = BMIE * 1.1
LO0, LO1, LA0, LA1 = 0.0, 60.0, 0.0, 50.0
def mips(n, k=7):
    if n not in MM: MM[n] = tuple(np.load(os.path.join(K, f't_{n}{i}.npy'), mmap_mode='r') for i in range(k))
    return MM[n]
@nb.njit(fastmath=True, cache=True)
def make_T():
    NH, NM = 96, 512; T = np.zeros((NH, NM, 3), np.float32)      # прозорість до Сонця: дрібний крок біля горизонту, заломлення +0,57°
    for a in range(NH):
        r = RE + (a / (NH - 1)) ** 2 * 80.0
        for b in range(NM):
            mu = -.20 + 1.2 * (b / (NM - 1)) ** 2; L = -r * mu + math.sqrt(max(r * r * (mu * mu - 1) + RT * RT, 0.0)); dg = r * r * (mu * mu - 1) + RE * RE; vis = 1.0
            if mu < 0 and dg >= 0: vis = max(0.0, 1.0 - (math.asin(min(1.0, -mu)) - math.acos(min(1.0, RE / r))) / .0100)      # диск ховається поступово
            if vis <= 0: continue
            n = 80; dl = L / n; o0 = 0.0; o1 = 0.0
            for s in range(n): tt = (s + .5) * dl; hh = max(0.0, math.sqrt(r * r + tt * tt + 2 * r * tt * mu) - RE); o0 += math.exp(-hh / 8.0) * dl; o1 += math.exp(-hh / 1.2) * dl
            T[a, b, 0] = vis * math.exp(-(BR0 * o0 + BM * o1)); T[a, b, 1] = vis * math.exp(-(BR1 * o0 + BM * o1)); T[a, b, 2] = vis * math.exp(-(BR2 * o0 + BM * o1))
    return T
def TT():
    if 'T' not in MM: MM['T'] = make_T()
    return MM['T']
@nb.njit(inline='always', fastmath=True)
def lut(T, h, mu):
    mu = mu + .0100; a = math.sqrt(min(1.0, max(0.0, h / 80.0))) * 95; b = math.sqrt(min(1.0, max(0.0, (mu + .20) / 1.2))) * 511; i = min(int(a), 94); j = min(int(b), 510); u = a - i; v = b - j; p = (1 - u) * (1 - v); q = (1 - u) * v; r = u * (1 - v); s = u * v
    return T[i, j, 0] * p + T[i, j + 1, 0] * q + T[i + 1, j, 0] * r + T[i + 1, j + 1, 0] * s, T[i, j, 1] * p + T[i, j + 1, 1] * q + T[i + 1, j, 1] * r + T[i + 1, j + 1, 1] * s, T[i, j, 2] * p + T[i, j + 1, 2] * q + T[i + 1, j, 2] * r + T[i + 1, j + 1, 2] * s
@nb.njit(inline='always', fastmath=True)
def ix(sh0, sh1, lat, lon):
    x = min(max((lon - LO0) / (LO1 - LO0) * sh1 - .5, 0.0), sh1 - 1.001); y = min(max((LA1 - lat) / (LA1 - LA0) * sh0 - .5, 0.0), sh0 - 1.001); return int(y), int(x), y - int(y), x - int(x)
@nb.njit(inline='always', fastmath=True)
def g1(M, lat, lon): i, j, u, v = ix(M.shape[0], M.shape[1], lat, lon); return (M[i, j] * (1 - v) + M[i, j + 1] * v) * (1 - u) + (M[i + 1, j] * (1 - v) + M[i + 1, j + 1] * v) * u
@nb.njit(inline='always', fastmath=True)
def m1(ms, L, lat, lon):
    L = min(max(L, 0.0), 5.999); i = int(L); f = L - i; return g1(ms[i], lat, lon) * (1 - f) + g1(ms[i + 1], lat, lon) * f
@nb.njit(inline='always', fastmath=True)
def g4(M, lat, lon):
    i, j, u, v = ix(M.shape[0], M.shape[1], lat, lon); a = (1 - u) * (1 - v); b = (1 - u) * v; c = u * (1 - v); d = u * v; p = M[i, j]; q = M[i, j + 1]; r = M[i + 1, j]; s = M[i + 1, j + 1]
    return p[0] * a + q[0] * b + r[0] * c + s[0] * d, p[1] * a + q[1] * b + r[1] * c + s[1] * d, p[2] * a + q[2] * b + r[2] * c + s[2] * d, p[3] * a + q[3] * b + r[3] * c + s[3] * d
@nb.njit(inline='always', fastmath=True)
def m4(ms, L, lat, lon):
    L = min(max(L, 0.0), 5.999); i = int(L); f = L - i; a = g4(ms[i], lat, lon); b = g4(ms[i + 1], lat, lon); return a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f, a[2] * (1 - f) + b[2] * f, a[3] * (1 - f) + b[3] * f
@nb.njit(inline='always', fastmath=True)
def cl(C, lat, lon, det, fp):
    """густина хмар 0…1: карта + дрібні клуби"""
    c = g1(C, lat, lon)
    if c > .015 and det > 0:
        x = lon * math.cos(math.radians(lat)); d = fbm2(x * 3.1, lat * 3.1, 3) - .5
        if fp < 3.0: d += (fbm2(x * 17.0 + 5.0, lat * 17.0, 4) - .5) * .75
        c += d * det * smooth(.0, .3, c) * (1.25 - c) * 1.3
    return min(1.0, max(0.0, c))
@nb.njit(inline='always', fastmath=True)
def ecl(x, y, z, me):
    """частка сонячного світла в точці (1 — без затемнення, 0 — повна тінь); me — Місяць, вісь тіні, відстань Сонце–Місяць"""
    dx = x - me[0]; dy = y - me[1]; dz = z - me[2]; L = dx * me[3] + dy * me[4] + dz * me[5]
    if L < 0: return 1.0
    rx = dx - L * me[3]; ry = dy - L * me[4]; rz = dz - L * me[5]; rho = math.sqrt(rx * rx + ry * ry + rz * rz); ru = 1737.4 - L * (695700.0 - 1737.4) / me[6]; rp = 1737.4 + L * (695700.0 + 1737.4) / me[6]; q = (rho - ru) / (rp - ru)
    if q >= 1: return 1.0
    if q <= 0: return .0004
    return max(.0004, 1 - (2 / math.pi) * (math.acos(q) - q * math.sqrt(1 - q * q)))
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_ground(out, o, f, r, u, k, s, T, land, hgt, glow, C, sun_k, expo, air_k, night_k, cloud_k, tw_k, ml, fog_k, me):
    Hh, Ww = out.shape[0], out.shape[1]; sx, sy, sz = s[0], s[1], s[2]; g = .78; g2 = g * g; c2 = o[0] * o[0] + o[1] * o[1] + o[2] * o[2]; D = 180 / math.pi; HC = 6.5
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n; b = o[0] * dx + o[1] * dy + o[2] * dz
            da = b * b - (c2 - RT * RT)
            if da <= 0: continue
            t0 = max(0.0, -b - math.sqrt(da)); t1 = -b + math.sqrt(da)
            if t1 <= 0: continue
            dg = b * b - (c2 - RE * RE); hit = dg > 0 and -b - math.sqrt(dg) > 0; tg = 0.0; lat = lon = hh = 0.0
            if hit:
                tg = -b - math.sqrt(dg)
                for _ in range(4):      # рельєф: точка перетину зі справжньою висотою
                    px = o[0] + dx * tg; py = o[1] + dy * tg; pz = o[2] + dz * tg; lat = math.asin(pz / math.sqrt(px * px + py * py + pz * pz)) * D; lon = math.atan2(py, px) * D; hh = m1(hgt, math.log2(max(tg / k / .926, 1.0)), lat, lon) * .001; q = RE + hh; dq = b * b - (c2 - q * q)
                    if dq <= 0: break
                    tg = -b - math.sqrt(dq)
                t1 = tg
            mus = dx * sx + dy * sy + dz * sz; pr = .0596831 * (1 + mus * mus); pm = .119366 * (1 - g2) * (1 + mus * mus) / ((2 + g2) * (1 + g2 - 2 * g * mus) ** 1.5)
            N = 26; o0 = o1 = 0.0; a0 = a1 = a2 = q0 = q1 = q2 = 0.0; tp = t0; tn = max(t0, min(t1, -b)) if not hit else t1      # кроки густіші до землі
            for m in range(N):
                w = (m + 1) / N; te = t0 + (t1 - t0) * (1 - (1 - w) ** 1.6 if hit else w); seg = te - tp; tt = .5 * (te + tp); tp = te
                qx = o[0] + dx * tt; qy = o[1] + dy * tt; qz = o[2] + dz * tt; rq = math.sqrt(qx * qx + qy * qy + qz * qz); hq = max(0.0, rq - RE); d0 = math.exp(-hq / 8.0) * seg; d1 = math.exp(-hq / 1.2) * seg * fog_k; o0 += d0 * .5; o1 += d1 * .5; ms = (qx * sx + qy * sy + qz * sz) / rq
                e0 = math.exp(-(BR0 * o0 + BM * o1)); e1 = math.exp(-(BR1 * o0 + BM * o1)); e2 = math.exp(-(BR2 * o0 + BM * o1)); l0, l1, l2 = lut(T, hq, ms); ef = ecl(qx, qy, qz, me); l0 *= ef; l1 *= ef; l2 *= ef
                tw = (.04 + .96 * ef) * tw_k * math.exp(min(0.0, ms + .02) * 26.0) * smooth(.25, -.02, ms); l0 += tw * .30; l1 += tw * .50; l2 += tw * .95      # розсіяне світло сутінок
                a0 += d0 * e0 * l0; a1 += d0 * e1 * l1; a2 += d0 * e2 * l2; q0 += d1 * e0 * l0; q1 += d1 * e1 * l1; q2 += d1 * e2 * l2; o0 += d0 * .5; o1 += d1 * .5
            T0 = math.exp(-(BR0 * o0 + BM * o1)); T1 = math.exp(-(BR1 * o0 + BM * o1)); T2 = math.exp(-(BR2 * o0 + BM * o1))
            R = sun_k * air_k * (a0 * BR0 * pr * 1.25 + q0 * BMIE * pm); G = sun_k * air_k * (a1 * BR1 * pr * 1.25 + q1 * BMIE * pm); B = sun_k * air_k * (a2 * BR2 * pr * 1.25 + q2 * BMIE * pm); A0 = A1 = A2 = 0.0; cc = 0.0
            if hit:
                px = o[0] + dx * tg; py = o[1] + dy * tg; pz = o[2] + dz * tg; rr = math.sqrt(px * px + py * py + pz * pz); nx = px / rr; ny = py / rr; nz = pz / rr; la = lat / D; lo = lon / D; vn = max(.05, -(nx * dx + ny * dy + nz * dz)); fp = tg / k / n / math.sqrt(vn); L = math.log2(max(fp / .926, .5)) - .25
                ex = -math.sin(lo); ey = math.cos(lo); wx = -math.sin(la) * math.cos(lo); wy = -math.sin(la) * math.sin(lo); wz = math.cos(la); mu = nx * sx + ny * sy + nz * sz; se = sx * ex + sy * ey; sn = sx * wx + sy * wy + sz * wz; sl = math.sqrt(se * se + sn * sn) + 1e-6; cs = max(.2, math.cos(la))
                l0, l1, l2 = lut(T, hh, mu); eg = ecl(px, py, pz, me); l0 *= eg; l1 *= eg; l2 *= eg; alb = m4(land, L, lat, lon); wat = smooth(90.0, 170.0, alb[3]); r_ = (alb[0] / 255) ** 2.2; g_ = (alb[1] / 255) ** 2.2; b_ = (alb[2] / 255) ** 2.2
                e = max(fp, 1.4) * 1.2 / 111.2; gh = (m1(hgt, L, lat + e, lon) - m1(hgt, L, lat - e, lon)) / (2 * e * 111200.0); ge = (m1(hgt, L, lat, lon + e / cs) - m1(hgt, L, lat, lon - e / cs)) / (2 * e * 111200.0); tn_ = max(mu, .0) + .0; ndl = (mu - (se * ge + sn * gh) * 1.6) / math.sqrt(1 + 2.56 * (ge * ge + gh * gh)); sh = 1.0
                if l0 > .003 and wat < .5 and hh > .02:      # довга тінь від гір
                    el = math.asin(max(-.02, min(1.0, mu + .012)));
                    for q in range(12):
                        dd = (.7 + fp) * 1.45 ** q; hz = m1(hgt, max(L, math.log2(max(dd * .15 / .926, 1.0))), lat + sn / sl * dd / 111.2, lon + se / sl * dd / 111.2 / cs) * .001 - dd * dd / (2 * RE); dh = hz - hh - dd * math.tan(el); sh = min(sh, 1.0 - smooth(-.02, .10 + dd * .010, dh))
                        if sh < .02: break
                lam = max(0.0, ndl + .012) * sh; am = tw_k * math.exp(min(0.0, mu + .015) * 24.0) * .10 * (1 + 1.6 * smooth(0.0, .25, mu)); slp = max(0.0, 1 + (-(se * ge + sn * gh) * 2.2)); am *= min(1.6, max(.5, slp)) * (.03 + .97 * eg)
                cx = 0.0
                if cloud_k > 0:
                    dc = b * b - (c2 - (RE + HC) ** 2); tc = -b - math.sqrt(dc)
                    if tc > 0 and tc < tg + 1:
                        kx = o[0] + dx * tc; ky = o[1] + dy * tc; kz = o[2] + dz * tc; ca = math.asin(kz / (RE + HC)) * D; co = math.atan2(ky, kx) * D; c0 = cl(C, ca, co, 1.0, fp); cc = smooth(.08, .80, c0) * cloud_k
                        if cc > .003:
                            mc = (kx * sx + ky * sy + kz * sz) / (RE + HC); h0, h1, h2 = lut(T, HC, mc); ek = ecl(kx, ky, kz, me); h0 *= ek; h1 *= ek; h2 *= ek; w1 = .055; c1 = cl(C, ca + sn / sl * w1, co + se / sl * w1 / cs, 1.0, fp); w2 = .16; c3 = cl(C, ca + sn / sl * w2, co + se / sl * w2 / cs, .0, fp); rel = min(1.9, max(.12, .62 + (c0 - c1) * 2.6 + (c0 - c3) * .9)); lc = (.10 + .9 * max(0.0, mc + .045) + .10 * smooth(-.045, .03, mc)) * rel; ac = (.03 + .97 * ek) * tw_k * math.exp(min(0.0, mc + .03) * 24.0) * .13
                            fw = 1 + .9 * max(0.0, mus) ** 6 * (1 - cc); A0 += cc * (.84 * lc * fw * h0 + ac * .62); A1 += cc * (.84 * lc * fw * h1 + ac * .74); A2 += cc * (.86 * lc * fw * h2 + ac * 1.10)
                    if l0 > .003: sd = HC / max(.05, math.tan(math.asin(max(.02, min(1.0, mu + .012))))); sd = min(sd, 160.0); cx = smooth(.12, .85, cl(C, lat + sn / sl * sd / 111.2, lon + se / sl * sd / 111.2 / cs, .4, fp)) * cloud_k
                lam *= 1 - .75 * cx; sp = 0.0
                if wat > .02 and l0 > .002:      # сонячна доріжка на морі
                    hx = sx - dx; hy = sy - dy; hz = sz - dz; hn = math.sqrt(hx * hx + hy * hy + hz * hz); nh = max(0.0, (nx * hx + ny * hy + nz * hz) / hn); rp = .85 + .3 * hsh(math.floor(lon * 900), math.floor(lat * 1300)); fr = .02 + .98 * (1 - vn) ** 5; sp = (math.exp(-(1 - nh) * 60.0) * .20 + math.exp(-(1 - nh) * 420.0) * .55) * (.25 + 2.6 * fr) * rp * (1 - .8 * cx) * wat
                fs = (.02 + .30 * (1 - vn) ** 4) * wat      # небо у воді
                A0 += (1 - cc) * (r_ * (lam * l0 + am * .66) + sp * l0 + fs * am * 1.3); A1 += (1 - cc) * (g_ * (lam * l1 + am * .80) + sp * l1 + fs * am * 1.6); A2 += (1 - cc) * (b_ * (lam * l2 + am * 1.15) + sp * l2 + fs * am * 2.6)
                mo = ml * smooth(.02, -.12, mu); A0 += (1 - cc) * r_ * mo * .55 + cc * mo * .40; A1 += (1 - cc) * g_ * mo * .78 + cc * mo * .55; A2 += (1 - cc) * b_ * mo * 1.2 + cc * mo * .85
                dk = smooth(-.006, -.052, mu)
                if night_k > 0 and dk > 0: v = m1(glow, L + .6, lat, lon) / 65535.0 * night_k * dk * (1 - .7 * cc); A0 += v / sun_k; A1 += v * .62 / sun_k; A2 += v * .28 / sun_k
                R += A0 * sun_k * T0; G += A1 * sun_k * T1; B += A2 * sun_k * T2; out[j, i, 0] = R * expo; out[j, i, 1] = G * expo; out[j, i, 2] = B * expo * 1.08; out[j, i, 3] = cc
            else: out[j, i, 0] = out[j, i, 0] * T0 + R * expo; out[j, i, 1] = out[j, i, 1] * T1 + G * expo; out[j, i, 2] = out[j, i, 2] * T2 + B * expo * 1.08; out[j, i, 3] = T1 - 2.0      # < -1: тут небо
def sun_dir(ut):
    """напрям на Сонце в земних осях (x — Гринвіч); ut — години UT 31.12.2026 (можна > 24)"""
    t = A.Time.Make(2026, 12, 31, 0, 0, 0).AddDays(ut / 24); q = A.Equator(A.Body.Sun, t, A.Observer(48.5, 31, 0), True, True); g = math.radians(A.SiderealTime(t) * 15); return E.rz(-g) @ E.radec(q.ra * 15, q.dec), g
def sun_alt(lat, lon, s): return np.degrees(np.arcsin(np.clip((AU.ll(lat, lon) / RE) @ s, -1, 1)))
def view(lat, lon, alt, az, pitch, fov, roll=0.0):
    p = AU.ll(lat, lon, alt); a, o = math.radians(lat), math.radians(lon); e = np.array([-math.sin(o), math.cos(o), 0]); n = np.array([-math.sin(a) * math.cos(o), -math.sin(a) * math.sin(o), math.cos(a)]); z = p / np.linalg.norm(p); q, w = math.radians(az), math.radians(pitch); return E.cam_dir(p, (e * math.sin(q) + n * math.cos(q)) * math.cos(w) + z * math.sin(w), z, fov, roll)
def clouds():
    if 'C' not in MM: MM['C'] = np.load(os.path.join(K, 't_cld.npy'))
    return MM['C']
def pts():
    if 'P' not in MM: p = np.load(os.path.join(K, 'pts.npy')); r = np.random.default_rng(3); o = AU.ll(p[:, 0].astype(float), p[:, 1].astype(float), .15).astype(F3); w = r.random(len(p)); col = np.stack([np.ones(len(p)), .50 + .36 * w ** 1.6, .16 + .62 * w ** 2.6], 1).astype(F3); MM['P'] = (o, p[:, 2], p[:, 3], col, p[:, :2])
    return MM['P']
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_city(P, L, th, o, f, r, u, k, s, Ww, Hh, out, t):
    nn = P.shape[0]; o2 = RE * RE * .999
    for i in nb.prange(nn):
        out[i, 3] = 0.0; px = float(P[i, 0]); py = float(P[i, 1]); pz = float(P[i, 2])
        if px * o[0] + py * o[1] + pz * o[2] < o2: continue
        dx = px - o[0]; dy = py - o[1]; dz = pz - o[2]; z = dx * f[0] + dy * f[1] + dz * f[2]
        if z < 30: continue
        x = Ww / 2 + k * (dx * r[0] + dy * r[1] + dz * r[2]) / z; y = Hh / 2 - k * (dx * u[0] + dy * u[1] + dz * u[2]) / z
        if x < -4 or x > Ww + 4 or y < -4 or y > Hh + 4: continue
        al = math.degrees(math.asin(max(-1.0, min(1.0, (px * s[0] + py * s[1] + pz * s[2]) / RE)))) + .83; on = min(1.0, max(0.0, (-al - .35 - 2.6 * th[i] ** 1.4) / .5)) * (.55 + .45 * min(1.0, max(0.0, -al / 7)))
        if on < .01: continue
        q = z / k; n = -(px * f[0] + py * f[1] + pz * f[2]) / RE; sg = min(2.2, max(.62, .10 / q)); tw = 1 + .22 * math.sin(t * (5 + 9 * th[i]) + th[i] * 90); a = L[i] * (.926 / q) ** 2 * (.35 + .65 * min(1.0, max(0.0, n))) * on * tw / (sg * sg) * math.exp(-z * .00028); out[i, 0] = x; out[i, 1] = y; out[i, 2] = sg; out[i, 3] = a
def city(img, c, s, gain, t=0.0, cc=None):
    """кожен вогник засвічується, коли в його місці Сонце опустилося на 0,3…4° під горизонт"""
    P, L, th, col, q = pts(); o = MM.setdefault('po', np.empty((len(P), 4), F3)); k_city(P, L, th, *[np.asarray(v, float) for v in c[:4]], float(c[4]), np.asarray(s, float), W, H, o, float(t)); v = np.nonzero(o[:, 3] * gain > .003)[0]
    if not len(v): return
    x, y, sg, a = o[v].T; a = a * gain
    if cc is not None: a = a * (1 - .8 * np.clip(cc[np.clip(y, 0, H - 1).astype(int), np.clip(x, 0, W - 1).astype(int)], 0, 1))
    b = np.zeros((H, W, 3), F3); E.points(b, x, y, sg, col[v] * a[:, None]); m = b.max(-1, keepdims=True); img += b / (1 + .38 * m)
def shot(c, ut, me, t=0.0, **kw):
    """кадр камери c (земні осі, км) о ut год. UT 31.12.2026"""
    q = dict(sun_k=20.0, expo=.52, air_k=.85, night_k=2.0, cloud_k=.92, tw_k=.075, ml=.0016, fog_k=.8, lights=1.0, stars=.35); q.update(kw); lights, stars = q.pop('lights'), q.pop('stars'); s, g = me[7]; img = np.zeros((H, W, 4), F3)
    if stars > 0: sk = np.zeros((H, W, 3), F3); Rz = E.rz(g); E.sky(sk, (Rz @ c[0], Rz @ c[1], Rz @ c[2], Rz @ c[3], c[4]), gain=stars, band=.6); img[..., :3] = sk
    a = lambda v: np.ascontiguousarray(np.asarray(v, float)); k_ground(img, a(c[0]), a(c[1]), a(c[2]), a(c[3]), float(c[4]), a(s), TT(), mips('land'), mips('hgt'), mips('glow'), clouds(), *[float(q[n]) for n in ('sun_k', 'expo', 'air_k', 'night_k', 'cloud_k', 'tw_k', 'ml', 'fog_k')], a(me[:7])); m = img[..., 3]; o = np.ascontiguousarray(img[..., :3]); return o, c, s, m
def frame(lat, lon, alt, az, pitch, fov, ut, roll=0.0, t=0.0, **kw): return shot(view(lat, lon, alt, az, pitch, fov, roll), ut, t, **kw)
def sun(img, c, s, m, gain=1.0, size=1.0):
    """диск Сонця зі сплюснутістю й природним сяйвом; ховається за край Землі"""
    x, y, z = [float(v[0]) for v in E.project(c, c[0] + s * 1e6)]
    if z <= 0: return None
    b = float(c[0] @ s); hm = math.sqrt(max(float(c[0] @ c[0]) - b * b, 0)) - RE if b < 0 else 1e3; vis = min(1.0, max(0.0, (hm + 8) / 30)); T = np.array(lut(TT(), max(0.0, float(np.linalg.norm(c[0])) - RE), b / float(np.linalg.norm(c[0])))) if hm < 90 else np.ones(3); red = np.clip(1 - hm / 70, 0, 1)
    if -700 < x < W + 700 and -900 < y < H + 700 and vis > 0: E.sun_glare(img, x, y, math.radians(.2666) * c[4], gain=gain * vis, disc=40 * vis, col=tuple(np.array([1, .93 - .33 * red, .82 - .62 * red])), rays=.10, size=size)
    return x, y, vis
if __name__ == '__main__':
    import time; v = [float(q) for q in sys.argv[2:]]; t0 = time.time(); img, c, s, m = frame(*v[:6], v[6] - 2 + v[7] / 60, v[8] if len(v) > 8 else 0.0); sun(img, c, s, m); print('кадр', round(time.time() - t0, 1), 'с'); cv2.imwrite(sys.argv[1], cv2.resize(E.to_u8(E.post(img, expo=1.1, bloom=.45, thr=.85, sat=1.08, vig=.28, grain=.006))[..., ::-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), [1, 92])

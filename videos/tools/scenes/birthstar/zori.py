# П'ять зір: справжнє сузір'я -> політ до зорі -> зоря зблизька. Одиниця довжини — радіус зорі, осі J2000
import os, sys, json, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'samesize'), ('..', 'year2026'), ('.',))]
import zk, eng as E, numba as nb
from eng import W, H, sm, nrm
from scipy.interpolate import PchipInterpolator
F3 = np.float32; S = {}; RSUN = 1.0
def memo(k, f):
    if k not in S: S[k] = f()
    return S[k]
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def pk(t, ks, log=False): a = np.array(ks, float); v = np.log(a[:, 1]) if log else a[:, 1]; y = float(PchipInterpolator(a[:, 0], v)(np.clip(t, a[0, 0], a[-1, 0]))); return math.exp(y) if log else y
def post(img, t, **k): q = dict(expo=1.05, bloom=.34, thr=.95, sat=1.06, vig=.28, grain=.006); q.update(k); return E.post(img, seed=int(t * 30), **q)
def lines(name):
    def g():
        d = json.load(open(os.path.join(E.TOOLS, 'data', 'sky', 'constellations.lines.json'))); f = next(q for q in d['features'] if q['id'] == name); A = []; B = []
        for l in f['geometry']['coordinates']:
            v = [E.radec(*p) for p in l]
            for a, b in zip(v[:-1], v[1:]): a_, b_ = a + (b - a) * .07, b - (b - a) * .07; A.append(nrm(a_)); B.append(nrm(b_))
        return np.array(A), np.array(B)
    return memo(('l', name), g)
def figure(img, c, name, k):
    A, B = lines(name); x, y, z = E.project(c, c[0] + A * 1e9); X, Y, Z = E.project(c, c[0] + B * 1e9); ok = (z > 0) & (Z > 0)
    if k > .003 and ok.any(): n = int(ok.sum()); E.k_lines(img, np.stack([x, y], 1)[ok].astype(float), np.stack([X, Y], 1)[ok].astype(float), np.full(n, .95), np.full(n, k), np.full(n, k), np.tile([.62, .78, 1.0], (n, 1)))
def spark(img, x, y, L, col, size=1.0):
    """далека яскрава зоря: ядро, м'який ореол, ледь помітні промені"""
    if not (-300 < x < W + 300 and -300 < y < H + 300) or L <= 0: return
    yy, xx = np.ogrid[:H, :W]; dx, dy = (xx + .5 - x).astype(F3), (yy + .5 - y).astype(F3); d2 = dx * dx + dy * dy; d = np.sqrt(d2) + .01; g = 9 * np.exp(-d2 / (2 * (1.7 * size) ** 2)) + .45 / (1 + (d / (8 * size)) ** 2.3) + .040 / (1 + (d / (52 * size)) ** 2.2); r = 0
    for a, l, w in ((8, 26, 1), (98, 26, 1), (53, 11, .5), (143, 11, .5)): q = math.radians(a); u = dx * math.cos(q) + dy * math.sin(q); v = -dx * math.sin(q) + dy * math.cos(q); r = r + w * np.exp(-np.abs(u) / (l * size)) * np.exp(-(v / (1.0 * size)) ** 2)
    img += ((g + .30 * r) * L)[..., None] * F3(col)
def halo(img, x, y, rp, L, col, w=.16):
    """сяйво довкола круглого диска: світло розсіюється в об'єктиві"""
    yy, xx = np.ogrid[:H, :W]; d = np.maximum(np.sqrt((xx + .5 - x).astype(F3) ** 2 + (yy + .5 - y).astype(F3) ** 2) - rp, 0); img += ((.26 / (1 + (d / (rp * w * .35)) ** 1.8) + .055 / (1 + (d / (rp * w * 2.4)) ** 2)) * L * np.where(d > 0, 1, .07))[..., None] * F3(col)
def glow(img, m, rp, L, col, w=.16):
    """те саме для будь-якої форми: m — маска зорі"""
    q = 4; P = 60; s = cv2.resize(m, (W // q, H // q), interpolation=cv2.INTER_AREA); 
    if not (s >= .5).any() or L <= 0: return
    s = cv2.copyMakeBorder(s, P, P, P, P, cv2.BORDER_REPLICATE); d = cv2.distanceTransform((s < .5).astype(np.uint8), cv2.DIST_L2, 5)[P:-P, P:-P] * q; d = cv2.resize(cv2.GaussianBlur(d, (0, 0), 1.2), (W, H), interpolation=cv2.INTER_LINEAR); rp = min(rp, 700); di = cv2.distanceTransform((s >= .5).astype(np.uint8), cv2.DIST_L2, 5)[P:-P, P:-P] * q; di = cv2.resize(cv2.GaussianBlur(di, (0, 0), 1.2), (W, H), interpolation=cv2.INTER_LINEAR); ins = .05 + .95 * np.exp(-di / max(2.0, rp * .035)); img += ((.26 / (1 + (d / (rp * w * .35)) ** 1.8) + .055 / (1 + (d / (rp * w * 2.4)) ** 2)) * L * ins)[..., None] * F3(col)
def approach(t, sp):
    """камера, відстань (радіусів зорі), видимий радіус (пікс.)"""
    ta, tn, tb = sp['T']; n = E.radec(*sp['rd']); up = nrm(np.array([0, 0, 1.0]) - n * n[2]); rt = np.cross(n, up); a0 = sp.get('roll', 0.0); d = pk(t, ((ta - .3, 3e8), (tn - .50, 4e6), (tn - .20, 9e2), (tn + .06, 42), (tn + .28, sp['d'][0] * 2.0), (tn + .55, sp['d'][0]), (tb + .3, sp['d'][1])), True)
    w = ease((t - tn + .35) / .8); yaw = math.radians(pk(t, ((tn - .3, sp['yaw'][0]), (tb + .3, sp['yaw'][1])))) * w; el = math.radians(pk(t, ((tn - .3, sp['el'][0]), (tb + .3, sp['el'][1])))) * w; v = (n * math.cos(yaw) + rt * math.sin(yaw)) * math.cos(el) - up * math.sin(el)
    o = -d * v; fov = pk(t, ((ta - .3, sp.get('fov0', 46)), (tn - .1, 30), (tn + .5, sp['fov']), (tb + .3, sp['fov']))); q = 1 - ease((t - ta) / (tn - ta)); ox, oy = sp['off']; lx, ly = sp['look']; f = v; r_ = nrm(np.cross(f, up)); u_ = np.cross(r_, f); g = math.tan(math.radians(fov / 2)); f = nrm(f + r_ * g * (ox * q + lx * w) + u_ * g * (oy * q + ly * w)); c = E.cam_dir(o, f, up, fov, a0); rp = c[4] * math.tan(math.asin(min(.999, 1 / d))); return c, d, rp, w, n, up, rt
def zoria(t, sp):
    ta, tn, tb = sp['T']; c, d, rp, w, n, up, rt = approach(t, sp); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=1.25 - .85 * w, band=.9 - .45 * w); fa = ease((t - ta + .15) / .5) * (1 - ease((t - tn + .55) / .4)); figure(img, c, sp['con'], .34 * fa); x, y, z = [float(v[0]) for v in E.project(c, np.zeros(3))]; L = {'n': [x, y, rp], 'fig': fa}
    if 'pre' in sp: sp['pre'](img, c, t, sp, L)
    kd = float(sm((rp - .8) / 1.6))
    if kd < 1 or rp < 128: g = 1 - float(sm((rp - 4) / 122)); spark(img, x, y, (.8 + 1.5 * ease((t - ta) / (tn - ta))) * g, sp['col'], 1.0 + 1.3 * ease((t - ta) / (tn - ta)) + min(4.5, rp * .10))
    if rp > .8: b = np.zeros_like(img); zk.star(b, c, (0, 0, 0), 1.0, t, **sp['star'](t)); m = np.clip(b.max(-1) * 40, 0, 1); b *= 1 + 5 * (1 - float(sm((rp - 5) / 34))); img = img * (1 - (m * kd)[..., None]) + b * kd; L['m'] = m
    if rp > 5: glow(img, m, rp, sp.get('hk', 1.0) * float(sm((rp - 5) / 40)), sp['col'])
    if 'add' in sp: img = sp['add'](img, c, t, sp, L)
    L.pop('m', None); return post(img, t, **sp.get('post', {})), L
# ---------------------------------------------------------------- 17: Альтаїр — сплюснута зоря, що обертається менш ніж за 10 годин
ALT = dict(T=(10.55, 12.45, 15.0), rd=(297.696, 8.868), con='Aql', d=(4.9, 6.1), yaw=(-26, 24), el=(8, 14), fov=38, off=(-.10, -.10), look=(0, .13), col=(.80, .88, 1.0), hr=.95, hk=1.0, post=dict(bloom=.42),
           star=lambda t: dict(T=9300, q=.80, beta=.30, w2=.62, axis=memo('ax', lambda: nrm(np.array([.42, .10, .90]))), G=62, gc=.62, big=.42, spin=.55 * t, gain=7.6, ld=.78, wr=.10, sat=1.7, pw=2.0))
def altair(t): return zoria(t, ALT)
# ---------------------------------------------------------------- 25: Вега — видно з полюса; довкола широкий диск пилу (80–170 а. о.)
AUV = 78.8
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_disc(out, o, f, r, u, k, ax, t, gain):
    from_ = 0
    Hh, Ww = out.shape[0], out.shape[1]; h = o[0] * ax[0] + o[1] * ax[1] + o[2] * ax[2]; e1x = ax[1]; e1y = -ax[0]; n = math.sqrt(e1x * e1x + e1y * e1y); e1x /= n; e1y /= n; e2x = -ax[2] * e1y; e2y = ax[2] * e1x; e2z = ax[0] * e1y - ax[1] * e1x
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; q = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= q; dy /= q; dz /= q; cz = dx * ax[0] + dy * ax[1] + dz * ax[2]
            if h * cz >= 0: continue
            s = -h / cz; px = o[0] + dx * s; py = o[1] + dy * s; pz = o[2] + dz * s; a = px * e1x + py * e1y; b = px * e2x + py * e2y + pz * e2z; R = math.sqrt(a * a + b * b)
            if R > 330 or R < 1e-3: continue
            an = math.atan2(b, a); fp = s / k / max(.08, abs(cz)); belt = math.exp(-((R - 112) / 34) ** 2) if R < 112 else math.exp(-((R - 112) / 62) ** 2); inn = math.exp(-((R - 26) / 20) ** 2) * .85; gap = 1 - .42 * math.exp(-((R - 62) / 9) ** 2); rho = (belt + inn + .22 * math.exp(-R / 95)) * gap
            nz = zk.fbm3(a * .055, b * .055, 3.0, 5) - .5; rg = zk.fbm3(R * .30, 7.0 + .35 * math.cos(an), .6 * math.sin(an), 4) - .5; fine = (zk.fbm3(a * .5, b * .5, 9.0, 4) - .5) * min(1.0, max(0.0, 1.6 - fp * .9)); rho *= 1 + .16 * nz + .42 * rg + .16 * fine
            mu = (dx * px + dy * py + dz * pz) / max(R, 1e-6); g = .55; ph = .45 + .75 * (1 - g * g) / (1 + g * g + 2 * g * mu) ** 1.5; v = gain * max(0.0, rho) * ph * (45.0 / (R + 22)) ** 1.25 / max(.24, abs(cz)) ** .7; w = min(1.0, max(0.0, (330 - R) / 90)) * (R / (R + 9.0)) ** 1.5 ; v *= w
            out[j, i, 0] += v * (.90 + .10 * inn); out[j, i, 1] += v * .86; out[j, i, 2] += v * (.86 - .14 * inn)
def dust(img, c, t, sp, L):
    k = float(sm((np.linalg.norm(c[0]) - 60) / 900))
    if k <= 0 or t < sp['T'][1] + .3: return
    ax = memo('vax', lambda: nrm(-E.radec(*sp['rd']) + .10 * np.array([.3, .5, .2]))); a = lambda v: np.ascontiguousarray(np.asarray(v, float)); k_disc(img, a(c[0] / AUV), a(c[1]), a(c[2]), a(c[3]), float(c[4]), ax, t, .150 * k)
    # окремі пилинки й крижинки поруч із камерою
    g = memo('gr', lambda: np.random.default_rng(4)); P = memo('gp', lambda: (lambda n: (np.sqrt(g.uniform(20 ** 2, 260 ** 2, n)), g.uniform(0, 6.283, n), g.normal(0, 7, n), g.random(n)))(26000)); e1 = nrm(np.cross(ax, [0, 0, 1.0])); e2 = np.cross(ax, e1); X = (P[0] * np.cos(P[1]))[:, None] * e1 + (P[0] * np.sin(P[1]))[:, None] * e2 + P[2][:, None] * ax; x, y, z = E.project(c, X * AUV); ok = (z > 0) & (x > 0) & (x < W) & (y > 0) & (y < H); zz = z[ok] / AUV; l = np.clip(1.3 / zz ** 1.15, 0, .8) * (.25 + P[3][ok] ** 3) * k * np.clip((zz - 1.0) / 4, 0, 1); E.points(img, x[ok], y[ok], .55 + np.clip(9 / zz, 0, 1.3), l[:, None] * F3((1, .90, .78)))
VEG = dict(T=(15.0, 16.62, 19.05), rd=(279.235, 38.784), con='Lyr', d=(4.5, 4.5), yaw=(0, 0), el=(0, 0), fov=44, off=(.02, .02), look=(0, .12), fov0=34, col=(.74, .84, 1.0), hk=1.2, pre=dust, post=dict(bloom=.42),
           star=lambda t: dict(T=10000, q=.89, beta=.23, w2=.38, axis=memo('vax2', lambda: nrm(-E.radec(279.235, 38.784) + .10 * np.array([.3, .5, .2]))), G=70, gc=.62, big=.42, spin=.5 * t, gain=3.4, ld=.86, wr=.14, sat=1.9, pw=2.2))
def vega(t):
    global approach; ap = approach; tn, tb = VEG['T'][1:]
    if t < tn + .55: return zoria(t, VEG)
    def far(t, sp):      # відходимо від зорі назад і вбік: відкривається диск пилу
        c0, d0, rp0, w0, n, up, rt = ap(tn + .55, sp); fv0 = math.degrees(2 * math.atan(H / 2 / c0[4])); d = pk(t, ((tn + .55, d0), (tn + .95, 6.6), (tn + 1.38, 6e2), (tn + 1.78, 1.15e4), (tb + .35, 1.75e4)), True); a = math.radians(pk(t, ((tn + .55, 0), (tn + 1.05, 14), (tn + 1.75, 58), (tb + .35, 66)))); v = nrm(n * math.cos(a) - up * math.sin(a)); b = math.radians(14) * ease((t - tn - .55) / 1.3); v = E.rot_axis(up, b) @ v; upp = nrm(up * math.cos(a) + n * math.sin(a)); fov = pk(t, ((tn + .55, fv0), (tn + 1.75, 52), (tb + .35, 50))); q0 = ease((t - tn - .55) / 1.2); f = nrm(v + upp * (math.tan(math.radians(fov / 2)) * (.12 * w0 * (1 - q0) + .03 * q0))); c = E.cam_dir(-d * v, f, upp, fov, .22 * ease((t - tn - .55) / 1.25)); return c, d, c[4] * math.tan(math.asin(min(.999, 1 / d))), 1.0, n, up, rt
    approach = far
    try: return zoria(t, VEG)
    finally: approach = ap
# ---------------------------------------------------------------- 34: Поллукс — помаранчевий велетень; поруч, імовірно, планета
def ball(img, c, P, R, s, col, t, bands=True, lit=1.0, rim=(1, .62, .36)):
    """планета-велетень: серп, смуги, світлий обідок атмосфери"""
    x, y, z = [float(v[0]) for v in E.project(c, P)]; rp = c[4] * R / z; m = int(rp * 1.25) + 4; x0, x1, y0, y1 = max(0, int(x - m)), min(W, int(x + m)), max(0, int(y - m)), min(H, int(y + m))
    if x1 <= x0 or y1 <= y0: return x, y, rp
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(F3); u = (xx + .5 - x) / rp; v = -(yy + .5 - y) / rp; q = u * u + v * v; r = np.sqrt(q); nz = np.sqrt(np.clip(1 - q, 0, 1)); N = c[2][None, None] * u[..., None] + c[3][None, None] * v[..., None] - c[1][None, None] * nz[..., None]; mu = (N @ s); a = np.clip((1 - r) * rp + .5, 0, 1); la = N @ nrm(c[3] * .94 + c[2] * .34); lo = u * .94 - v * .34
    b = 1 + .16 * np.sin(la * 17 + .5 * np.sin(la * 5)) + .10 * np.sin(la * 41 + 1.3 * np.sin(lo * 7 + la * 9)) + .05 * np.sin(la * 83 + 2 * np.sin(lo * 13)); d = np.clip((mu + .10) / 1.1, 0, 1) ** 1.15 * b * lit; T = F3(col)[None, None] * d[..., None]; rm = np.exp(-((1 - r) * rp / max(1.2, rp * .012)) ** 2) * np.clip(.55 + mu * 1.6, 0, 1) * a; atm = np.exp(-np.clip(r - 1, 0, 9) * 55) * (1 - a) * np.clip(.60 + 1.4 * (u * (s @ c[2]) + v * (s @ c[3])) / np.maximum(r, .1), 0, 1.6)
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., None]) + T * a[..., None] + (rm * .55 + atm * .30)[..., None] * F3(rim) * lit; return x, y, rp
def planet(img, c, t, sp, L):
    ta, tn, tb = sp['T']
    if t > tn - .1: u = (t - tn) / (tb - tn); f, r, u_ = c[1], c[2], c[3]; D = 1.55; P = c[0] + f * D + r * D * math.tan(math.radians(sp['fov'] / 2)) * (.62 - .50 * u) + u_ * D * math.tan(math.radians(sp['fov'] / 2)) * (-.50 + .07 * u); L['p'] = list(ball(img, c, P, .060, nrm(-P), (1.15, .78, .50), t, lit=1.5))
    return img
POL = dict(T=(19.05, 20.78, 22.7), rd=(116.329, 28.026), con='Gem', d=(5.2, 4.7), yaw=(-12, 10), el=(0, 6), fov=42, off=(-.10, -.12), look=(.12, .11), col=(1, .72, .46), hk=1.1, add=planet,
           star=lambda t: dict(T=4865, G=52, gc=1., big=.34, spin=.05 * t, gain=1.75, ld=.86, wr=.13, sat=2.3, pw=1.8))
def pollux(t): return zoria(t, POL)
# ---------------------------------------------------------------- 37: Арктур — у 25 разів ширший за Сонце
def sunny(img, c, t, sp, L):
    ta, tn, tb = sp['T']
    if t > tn - .1: g = math.tan(math.radians(sp['fov'] / 2)); D = 2.0; P = c[0] + c[1] * D + c[2] * D * g * (-.37) + c[3] * D * g * (.33); z = np.linalg.norm(c[0]); R = D / z / 25.4 * 1.0; x, y, _ = [float(v[0]) for v in E.project(c, P)]; rp = c[4] * R / D; b = np.zeros_like(img); zk.star(b, c, P, R, t, T=5772, G=555, gc=1, big=.05, gain=2.6, ld=.6, sat=1.1); yy, xx = np.ogrid[:H, :W]; m = np.clip(rp - np.sqrt((xx + .5 - x) ** 2 + (yy + .5 - y) ** 2) + .5, 0, 1)[..., None].astype(F3); img = img * (1 - m) + b * m; halo(img, x, y, rp, .8, (1, .9, .72), .5); L['sun'] = [x, y, rp]
    return img
ARC = dict(T=(22.7, 23.95, 26.0), rd=(213.915, 19.182), con='Boo', d=(3.5, 3.15), yaw=(10, -8), el=(-4, 4), fov=44, off=(.0, .14), look=(-.24, .34), col=(1, .62, .34), hk=1.15, add=sunny,
           star=lambda t: dict(T=4290, G=20, gc=1., big=.30, spin=.03 * t, gain=1.7, ld=.84, wr=.13, sat=1.95, pw=1.65))
def arcturus(t): return zoria(t, ARC)
# ---------------------------------------------------------------- 43: Капелла — дві жовті зорі поруч (12 і 9 радіусів Сонця, 0,74 а. о. між ними)
def second(img, c, t, sp, L):
    ta, tn, tb = sp['T']; n = E.radec(*sp['rd'])
    if L['n'][2] < 6: return img
    up = nrm(np.array([0, 0, 1.0]) - n * n[2]); rt = np.cross(n, up); P = 13.3 * nrm(n * .80 + rt * .30 + up * .52); R = 8.83 / 11.98; x, y, z = [float(v[0]) for v in E.project(c, P)]; rp = c[4] * R / z; b = np.zeros_like(img); zk.star(b, c, P, R, t, T=5600, G=100, gc=1., big=.28, gain=1.75, ld=.84, sat=1.8, pw=1.7); x0, y0, r0 = L['n']; yy, xx = np.ogrid[:H, :W]; m = np.clip(np.sqrt((xx + .5 - x0) ** 2 + (yy + .5 - y0) ** 2) - r0 + .5, 0, 1).astype(F3)[..., None]; a = np.clip(rp - np.sqrt((xx + .5 - x) ** 2 + (yy + .5 - y) ** 2) + .5, 0, 1).astype(F3)[..., None] * m; k = float(sm((r0 - 6) / 60)); img = img * (1 - a * k) + b * a * k; h = np.zeros_like(img); halo(h, x, y, rp, k, (1, .86, .62)); img += h * m; L['b'] = [x, y, rp]; return img
CAP = dict(T=(26.0, 27.32, 28.95), rd=(79.172, 45.998), con='Aur', d=(4.3, 3.7), yaw=(-6, 12), el=(2, -3), fov=50, off=(.0, -.16), look=(.42, .58), col=(1, .80, .54), hk=1.1, add=second,
           star=lambda t: dict(T=4970, G=80, gc=1., big=.32, spin=.05 * t, gain=1.8, ld=.84, wr=.12, sat=2.0, pw=1.8))
def capella(t): return zoria(t, CAP)
if __name__ == '__main__':
    import time; a = []
    for q in sys.argv[2:]:
        n, t = q.split(':'); t0 = time.time(); i = globals()[n](float(t))[0]; print(q, round(time.time() - t0, 1), 'с', flush=True); i = cv2.resize(E.to_u8(i)[..., ::-1].copy(), (432, 768), interpolation=cv2.INTER_AREA); cv2.putText(i, q, (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
    n = 5; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])

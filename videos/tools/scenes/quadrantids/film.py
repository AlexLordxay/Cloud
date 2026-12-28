# «Квадрантиди»: увесь фільм по секундах голосу. З videos/tools:
#   python3 scenes/quadrantids/film.py t1 t2 …          проби -> work/quadrantids/test/
#   python3 scenes/quadrantids/film.py range t0 t1      кадри -> work/quadrantids/frames (готові пропускаються)
import os, sys, math, json, numpy as np, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qcomp as K, qcam as Q, qfog as FG, qchart as CH
from qcomp import E, N, C, AU, W, H, F3, sm, rot, cam, big, memo, heaven, streak, met_path, frost
from look import rgba, layers
WK = K.K; LAB = {}; nrm = E.nrm
def lp(a, b, u): return a + (b - a) * u
def post(img, t, **k): kw = dict(expo=1.12, bloom=.5, thr=.85, sat=1.08, vig=.30, grain=.007); kw.update(k); return E.post(img, seed=int(t * 30), **kw)
def keys(t, ks, log=False): v = Q._k(t, [(a, math.log(b) if log else b) for a, b in ks]); return math.exp(v) if log else float(v)
def splat(x, y, w, sg, h=H // 2, ww=W // 2):
    """багато дрібних точок -> гладкий об'ємний серпанок"""
    a = np.histogram2d(y / 2, x / 2, bins=(h, ww), range=((0, h), (0, ww)), weights=w)[0].astype(F3); return cv2.resize(sum(cv2.GaussianBlur(a, (0, 0), s) * g for s, g in sg), (W, H), interpolation=cv2.INTER_LINEAR)
# ------------------------------------------------------------------ 1. болід (0…10,3)
def hook(t):
    img = K.hook(t); c = cam(Q.cam_hook(t)); sc = rot(memo('R', lambda: N.hor2eq(Q.A0, Q.UT, Q.LAT, Q.LON)), c); LAB['hov'] = [float(v) for v in K.at(c, Q.ldir(-4.2, 5.3))[:2]]; LAB['ven'] = [float(v) for v in K.at(sc, memo('V', lambda: K.body(A.Body.Venus)))[:2]]; return img
# ------------------------------------------------------------------ 2. сузір'я, якого нема (10,05…22)
def ch(n): return memo('ch_' + n, lambda: np.load(os.path.join(CH.OUT, n + '.npy')).astype(F3))
def cam_chart(t):
    ra, de = keys(t, ((9.5, 216), (13.2, 230.5), (17, 233.2), (22.5, 233.2))), keys(t, ((9.5, 47), (13.2, 50.6), (17, 51.0), (22.5, 51.6))); return E.cam_dir((0, 0, 0), E.radec(ra, de), (0, 0, 1), keys(t, ((9.5, 62), (12.6, 41), (17.4, 34.5), (22.5, 33.0))), keys(t, ((9.5, -.20), (13.5, -.02), (17.5, .06), (22.5, .03))))
def onmap(c):
    yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; d = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; dot = lambda v: d[0] * F3(v[0]) + d[1] * F3(v[1]) + d[2] * F3(v[2]); z = dot(CH.f0); return ((dot(CH.r0) / z + CH.XW) * CH.PXU - .5).astype(F3), ((CH.YH - dot(CH.u0) / z) * CH.PXU - .5).astype(F3)
def wear(): return memo('wear', lambda: CH.noise(CH.CH, CH.CW, 70, 77, 5) * .55 + .45 * np.clip((np.mgrid[:CH.CH, :CH.CW][1] / CH.PXU - CH.XW + .16) / .34, 0, 1).astype(F3))      # порядок зникання: зліва направо, з клаптями
def tw(p): return 17.70 + 1.9 * np.clip((p - .18) / .62, 0, 1)
def chart(t):
    c = cam_chart(t); mx, my = onmap(c); smp = lambda n: cv2.remap(ch(n), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    day = sm((t - 13.05) / 1.15) * (1 - sm((t - 18.75) / 1.35)); img = np.zeros((H, W, 3), F3); s = 0
    if day < 1:
        E.sky(img, c, gain=1.15, band=1.3); img += F3((.0022, .0045, .012))
        for ra, de, sz, col in ((213.915, 19.182, .95, (1, .74, .46)), (279.235, 38.784, .95, (.75, .86, 1)), (206.885, 49.313, .62, (.72, .84, 1)), (200.981, 54.925, .60, (.8, .88, 1)), (193.507, 55.960, .62, (.85, .92, 1)), (165.93, 61.75, .62, (1, .82, .6)), (222.676, 74.155, .55, (1, .78, .55)), (233.672, 26.715, .55, (.88, .94, 1)), (269.152, 51.489, .5, (1, .8, .58))):
            x, y, z = K.at(c, E.radec(ra, de))
            if z > 0 and -60 < x < W + 60 and -60 < y < H + 60: C.star(img, x, y, sz * .85, F3(col), .25)
    if 10.7 < t < 14.4:      # латунний інструмент серед справжніх зір
        g = sm((t - 10.75) / 1.5); q, a = smp('qrgb'), smp('qal'); w = cv2.remap(wear(), mx, my, cv2.INTER_LINEAR); a = a * np.clip((g * 1.25 - w) * 6, 0, 1) * .96; yy, xx = np.mgrid[:H, :W].astype(F3); sw = np.exp(-(((xx * .8 + yy * .35) / W - lp(-.1, 1.5, (t - 10.7) / 3.4)) / .22) ** 2); img = img * (1 - a[..., None]) + q * (a * (.95 + 1.5 * sw))[..., None] * F3((1.0, .97, .95)) * 1.15
    if day > 0:
        p, ink, nm, gd, qt, qi = [smp(n) for n in ('paper', 'ink', 'name', 'gold', 'qtint', 'qink')]
        if t > 17.6: w = cv2.remap(wear(), mx, my, cv2.INTER_LINEAR); k = np.clip((tw(w) - t) / .10 + .5, 0, 1); qt, qi = qt * k, qi * k * 1.0; qi = np.maximum(qi, 0) + .035 * smp('qink') * (1 - k)      # лишається ледь помітний відбиток
        pg = p * (1 - gd[..., None] * (1 - F3((.93, .66, .24)))); pg = pg * (1 - qt[..., None] * (1 - F3((.88, .62, .27)))); pg = pg * (1 - np.clip(np.maximum(ink, np.maximum(qi, nm)), 0, 1)[..., None] * F3((.86, .91, .95)))
        yy, xx = np.mgrid[:H, :W].astype(F3); fl = 1 + .018 * math.sin(t * 7.3) + .014 * math.sin(t * 12.7 + 1); lx, ly = W * .30, H * .38; r2 = ((xx - lx) / 980) ** 2 + ((yy - ly) / 1180) ** 2; light = (1.16 / (1 + r2 * 1.25) + .10) * fl      # свічка ліворуч
        pg = (np.clip(pg, 0, 1) ** 2.0) * light[..., None] * F3((1.12, .93, .70)) * 1.12; img = img * (1 - day) + pg * day
    if 17.6 < t < 22.6: dust_name(img, c, t)
    LAB['quad'] = [float(v) for v in K.at(c, E.radec(233.5, 45.0))[:2]]; return post(img, t, expo=1.1, bloom=.40, thr=.95, vig=.34)
def word():
    """цілі для порошин: літери «КВАДРАНТИДИ»"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(E.TOOLS, 'fonts', 'Unbounded.ttf'), 104); f.set_variation_by_axes([600]); g = Image.new('L', (W, 260), 0); d = ImageDraw.Draw(g); s = 'КВАДРАНТИДИ'
    while d.textlength(s, font=f) > 940: f = ImageFont.truetype(os.path.join(E.TOOLS, 'fonts', 'Unbounded.ttf'), f.size - 2); f.set_variation_by_axes([600])
    d.text((W / 2, 130), s, font=f, fill=255, anchor='mm'); a = np.asarray(g); y, x = np.nonzero(a > 120); r = np.random.default_rng(5); i = r.integers(0, len(x), 60000); return np.stack([x[i] + r.random(60000), y[i] + r.random(60000) + 800], 1)
def dust_name(img, c, t):
    P = memo('dustP', lambda: np.load(os.path.join(CH.OUT, 'dust.npy')).astype(float)); n = len(P); w = memo('dustW', lambda: wear()[np.clip(((CH.YH - P[:, 1]) * CH.PXU).astype(int), 0, CH.CH - 1), np.clip(((P[:, 0] + CH.XW) * CH.PXU).astype(int), 0, CH.CW - 1)]); r = np.random.default_rng(9); t0 = tw(w) + r.normal(0, .05, n); T = memo('word', word)
    if 'ord' not in K.MEM: v = CH.f0 + P[:, :1] * CH.r0 + P[:, 1:] * CH.u0; o = np.argsort(np.argsort(P[:, 0] + .02 * r.normal(0, 1, n))); K.MEM['ord'] = np.argsort(T[:, 0])[o]      # ліві порошини — до лівих літер
    T = T[K.MEM['ord']]; V = CH.f0 + P[:, :1] * CH.r0 + P[:, 1:] * CH.u0; x, y, _ = E.project(c, V); a = np.clip(t - t0, 0, 9); ph = r.uniform(0, 6.28, (n, 4)); sp = r.uniform(.4, 1.5, n)
    dx = a * (26 + 46 * sp) + 44 * np.sin(a * 1.7 + ph[:, 0] + y / 160) * a ** .8 * .8; dy = -a * 34 * sp + 40 * np.sin(a * 1.4 + ph[:, 1] + x / 170) * a ** .8 + 26 * np.sin(a * 3.1 + ph[:, 2]) * np.minimum(a, 1); u = np.clip((t - 19.05 - .55 * r.random(n) - .35 * T[:, 0] / W) / 1.15, 0, 1); u = u * u * u * (u * (6 * u - 15) + 10); X = (x + dx) * (1 - u) + (T[:, 0]) * u + 30 * np.sin(math.pi * u) * np.sin(ph[:, 3]); Y = (y + dy) * (1 - u) + T[:, 1] * u + 42 * np.sin(math.pi * u) * np.cos(ph[:, 3])
    al = np.clip((t - t0) / .10, 0, 1); tw_ = .55 + .45 * np.sin(t * r.uniform(4, 11, n) + ph[:, 0]); T = T + r.normal(0, 1.5, (n, 2)); g = al * (.30 - .06 * u) * tw_ * (1 + 5.0 * u * (r.random(n) < .03)) * (1 - sm((t - 21.75) / .5)); k = al > 0; col = F3((1, .74, .38)) * (1 - .3 * r.random((n, 1))) + F3((0, .16, .42)) * (r.random((n, 1)) ** 3); E.points(img, X[k], Y[k], r.choice([.55, .8, 1.5], n, p=[.78, .19, .03])[k], (g[:, None] * col)[k])
# ------------------------------------------------------------------ 3. астероїд -> комета (21,8…30,4)
LS = nrm((-.74, -.50, .50))
def ast(t):
    q = Q.cam_ast(t); c = cam(q); R = memo('Ra', lambda: np.stack([E.radec(292, 22), np.cross(E.radec(292, 22), nrm(np.cross(E.radec(292, 22), [.2, .1, 1.0]))), nrm(np.cross(E.radec(292, 22), [.2, .1, 1.0]))], 1)[:, [1, 0, 2]]); img = np.zeros((H, W, 3), F3); E.sky(img, rot(R, c), gain=.85, band=1.25)
    f = min(max(int(round(t * 30)), int(Q.A_T0 * 30)), int(Q.A_T1 * 30)); a = big(rgba(os.path.join(WK, 'exr', 'ast', f'f_{f:05d}.exr'))[0]); al = np.clip(a[..., 3:], 0, 1); g = sm((t - 27.55) / 2.1); rock = np.maximum(a[..., :3], 0) * F3((1.04, 1.0, .95)) * 3.0; fr = 0
    if g > 0: bk, fr = coma(c, t, g); img = img * (1 - .25 * g) + bk
    img = img * (1 - al) + rock * (1 + .18 * g) + fr; r = np.random.default_rng(5); n = 2600; P = r.uniform(-1, 1, (n, 3)) * 9; P[:, 0] += (t - 21) * .12; x, y, z = E.project(c, P); k = z > .35; E.points(img, x[k], y[k], np.clip(1.5 / z[k], .55, 5.0), (np.clip(.05 + .10 / z[k], 0, .16) * r.uniform(.2, 1, n)[k])[:, None] * F3((1, .90, .74)) * (.6 + 1.2 * g))
    x, y, z = E.project(c, np.zeros((1, 3))); d = float(z[0]); LAB['ast'] = [float(x[0]), float(y[0]), c[4] * 1.38 / d]; return post(img, t, expo=1.05, bloom=.30, thr=1.0, sat=1.04)
def coma(c, t, g):
    """кома й хвіст: пил вилітає на сонячний бік і завертає від Сонця (фонтанна модель), струмені, іонний хвіст"""
    r = np.random.default_rng(31); n = 420000; s = (r.random(n) + t * .10) % 1; J = np.array([nrm(np.array(LS) + r.normal(0, .75, 3)) for _ in range(9)]); j = r.integers(0, 9, n); D = np.where(r.random((n, 1)) < .62, J[j] * 11.0, np.array(LS) * .9) + r.normal(0, 1, (n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); D *= np.where((D @ LS) < 0, -1, 1)[:, None]
    v, b = r.uniform(2.0, 4.6, n), r.uniform(4, 26, n) ** 1.0; P = D * np.array([1.3, .95, .9]) + D * (v * s * g ** .7)[:, None] - np.array(LS) * (b * s * s * g)[:, None]; x, y, z = E.project(c, P); k = (z > .6) & (x > -10) & (x < W + 10) & (y > -10) & (y < H + 10); w = (1 - s) ** 1.1 * np.minimum(1, s * 9) / (1 + 2.0 * s) * 14.0 / z ** 1.6; zc = float(E.project(c, np.zeros((1, 3)))[2][0]); F_ = k & (z < zc - .2); B = k & ~(z < zc - .2); S = ((1.0, .30), (3.5, .36), (12, .36)); m = g ** 1.2 * .72
    bk = splat(x[B], y[B], w[B] * m, S)[..., None] * F3((1, .90, .74)); fr = splat(x[F_], y[F_], w[F_] * m * .55, S)[..., None] * F3((1, .92, .80)); n2 = 90000; L = r.random(n2) ** .8 * 34 * g; st = r.integers(0, 26, n2); rs = np.random.default_rng(77); off = rs.normal(0, .55, (26, 3)); P = -np.array(LS) * L[:, None] + off[st] * (1 + .035 * L)[:, None] + r.normal(0, .10, (n2, 3)) + np.sin(L * .5 - t * 3 + st)[:, None] * .06; x, y, z = E.project(c, P); k = z > .6; bk = bk + splat(x[k], y[k], (np.exp(-L / 16) * 16 / z ** 1.6)[k] * g ** 1.4 * .85, ((2.2, .5), (8, .5)))[..., None] * F3((.28, .55, 1.0))
    x, y, z = E.project(c, np.zeros((1, 3))); yy, xx = np.ogrid[:H, :W]; rr = np.sqrt((xx - x[0]) ** 2 + (yy - y[0]) ** 2).astype(F3) / (c[4] / z[0]); bk = bk + ((.040 / (1 + (rr / 1.5) ** 2.1)) * g)[..., None] * F3((.62, .95, .80)); return bk, fr + ((.010 / (1 + (rr / 1.7) ** 2.4)) * g)[..., None] * F3((.75, .95, .84))
# ------------------------------------------------------------------ 4. орбіта: пил уздовж шляху, Земля летить крізь нього (30,1…36,9)
EPS = math.radians(23.4393); REQ = np.array([[1, 0, 0], [0, math.cos(EPS), -math.sin(EPS)], [0, math.sin(EPS), math.cos(EPS)]])
QO, EO, IO, OM, WO = .979, .684, math.radians(71.9), math.radians(283.15), math.radians(171.2); PO = QO * (1 + EO)      # середня орбіта потоку
def orbit3(nu, dr=0.0):
    r_ = PO / (1 + EO * np.cos(nu)) + dr; u = nu + WO; return (np.stack([r_ * (np.cos(OM) * np.cos(u) - np.sin(OM) * np.sin(u) * np.cos(IO)), r_ * (np.sin(OM) * np.cos(u) + np.cos(OM) * np.sin(u) * np.cos(IO)), r_ * np.sin(u) * np.sin(IO)], -1)) @ REQ.T
def circ(L, a=.9833): return np.stack([a * np.cos(L), a * np.sin(L), 0 * L], -1) @ REQ.T
NODE = OM + math.pi; NU_N = math.pi - WO
def nut(t): return keys(t, ((29.4, math.radians(-78)), (30.4, math.radians(-54)), (32.0, math.radians(-4)), (33.4, math.radians(46)), (35.0, math.radians(95))))      # комета вздовж орбіти
def lone(t): return NODE - math.radians(keys(t, ((29.4, 64), (33.2, 27), (35.3, 4.2), (36.9, .35), (37.6, .20))))      # Земля наближається до вузла
W_N = nrm(orbit3(np.array([NU_N + .001]))[0] - orbit3(np.array([NU_N - .001]))[0]); P_N = nrm(circ(np.array([NODE]))[0]); Z_E = REQ @ np.array([0, 0, 1.0])
def outside(p, w, z): return nrm(p * .66 + nrm(np.cross(p, w)) * .52 + z * .34)      # погляд ззовні, крізь потік у бік Сонця
def cam_orb(t):
    e = circ(np.array([lone(t)]))[0]; u = sm((t - 32.6) / 3.0); d0 = nrm(P_N * .60 + nrm(np.cross(P_N, W_N)) * .74 + Z_E * .30); d = nrm(d0 * (1 - u) + outside(P_N, W_N, Z_E) * u); D = keys(t, ((29.4, 3.1), (32.4, 2.35), (34.4, .95), (35.7, .27), (36.9, .070), (37.6, .056)), True); tg = P_N * .60 * (1 - u) + e * u; tg = tg - nrm(np.cross(-d, Z_E)) * .16 * (1 - u); return E.cam_dir(tg + d * D, -d, Z_E, 46, 0.0)
def orb(t):
    c = cam_orb(t); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.70, band=1.1); L = np.linspace(0, 2 * math.pi, 720)
    for a, g in ((.7233, .10), (1.5237, .10)): E.thread(img, c, circ(L, a), g, col=(.62, .74, 1), sig=.8)
    le = lone(t); E.thread(img, c, circ(le - np.linspace(0, 5.6, 900)), .60 * np.linspace(1, .12, 900) ** 1.4, col=(.40, .62, 1), sig=1.0, halo=.06)
    x, y, z = E.project(c, np.zeros((1, 3)))
    if z[0] > .05 and -900 < x[0] < W + 900 and -900 < y[0] < H + 900: E.sun_glare(img, float(x[0]), float(y[0]), max(3.5, c[4] * .0085 / float(z[0])), gain=.55, disc=26, size=.50)
    r = memo('orbR', lambda: (lambda q: (np.sign(q[0]) * np.abs(q[0]) ** 1.05 * 2.0, q[1], q[2], q[3]))((np.random.default_rng(12).uniform(-1, 1, 520000), np.random.default_rng(13).normal(0, 1, (520000, 3)), np.random.default_rng(14).random(520000), np.random.default_rng(15).random(520000)))); n = 520000
    hd = nut(t); nq = r[0] + (t * .010) % .02; front = np.clip((hd - nq) / .03, 0, 1); full = sm((t - 33.0) / 1.6); g = np.maximum(front, full); age = np.clip(hd - nq, 0, 2) + full; core = r[2] < .55; wd = np.where(core, .0032, .013) * (.35 + .9 * np.minimum(1.0, age)); P = orbit3(nq) + r[1] * wd[:, None]; x, y, z = E.project(c, P); k = (z > .003) & (g > .01) & (x > -5) & (x < W + 5) & (y > -5) & (y < H + 5); den = .75 + .35 * np.sin(nq * 11) * np.sin(nq * 29 + 1); w = (g * den * r[3] ** 2 * (1 + 1.6 * np.exp(-np.clip(hd - nq, 0, 9) / .25) * front * (1 - full)))[k]; zz = z[k]
    D_ = float(np.median(zz)) if len(zz) else 1.0; fl = np.clip((1.9 / zz) ** 1.45, .3, 60); nb_ = float(np.clip(1.2 / D_, 1, 9)); img += splat(x[k], y[k], w * fl * .060, ((.8, .42), (3.0 * nb_ ** .5, .30), (9 * nb_ ** .8, .28)))[..., None] * F3((1, .74, .42)); q = np.flatnonzero(k)[::int(np.clip(11 / nb_, 1, 11))]; E.points(img, x[q], y[q], np.clip(.05 / z[q], .5, 2.0), (g[q] * r[3][q] ** 4 * .55)[:, None] * F3((1, .82, .55)))
    cg = 1 - sm((t - 33.7) / .8)
    if cg > 0:
        p = orbit3(np.array([hd]))[0]; s = nrm(p); v = nrm(orbit3(np.array([hd + .01]))[0] - p); x, y, z = E.project(c, p); act = cg * float(np.clip(1.5 / (p @ p), 0, 1.5)); m = 320; q = np.linspace(0, 1, m); rr = np.random.default_rng(4)
        nt = 150000; u_ = rr.random(nt) ** .85; gas = rr.random(nt) < .30; a = np.where(gas, rr.normal(0, .035, nt), rr.normal(0, .13, nt)); b_ = np.where(gas, 0, rr.uniform(.05, .62, nt)); Lq = np.where(gas, .85, .66); st = np.where(gas, .75 + .5 * np.sin(a * 420 + 2) * np.sin(u_ * 14 - t * 5), 1.0); T_ = p + s * (u_ * Lq)[:, None] - v * (u_ ** 2 * b_ * Lq)[:, None] + np.cross(s, v) * (u_ * a * .8)[:, None] + v * (u_ * a * .35)[:, None] + rr.normal(0, .0035, (nt, 3)); X, Y, Z = E.project(c, T_); ok = Z > .02; wq = act * (1 - u_) ** 1.5 * st * .050
        for m_, col in ((gas & ok, (.36, .62, 1.0)), (~gas & ok, (1, .88, .70))): img += splat(X[m_], Y[m_], wq[m_], ((1.0, .35), (3.2, .40), (10, .35)))[..., None] * F3(col)
        yy, xx = np.ogrid[:H, :W]; e2 = np.sqrt((xx - x[0]) ** 2 + (yy - y[0]) ** 2).astype(F3); img += ((1.3 / (1 + (e2 / 7) ** 2.4) + .16 / (1 + (e2 / 40) ** 2.0)) * act)[..., None] * F3((.80, 1.0, .90)); LAB['comet'] = [float(x[0]), float(y[0]), cg]
    p = circ(np.array([le]))[0]; x, y, z = E.project(c, p); E.points(img, x, y, 3.4, F3((.42, .70, 1)) * 1.4); E.points(img, x, y, 13, F3((.25, .50, 1)) * .16); LAB['earth'] = [float(x[0]), float(y[0]), float(z[0])]; return post(img, t, expo=1.15, bloom=.45)
# ------------------------------------------------------------------ 5. потік зблизька -> Україна о 05:26 (36,6…48,9); світ — осі Землі, км
UT0 = (2027, 1, 4, 3, 26, 0)
def frame0():
    T = A.Time.Make(*UT0); g = math.radians(A.SiderealTime(T) * 15); R = E.rz(-g); v = A.GeoVector(A.Body.Sun, T, True); sun = R @ nrm([v.x, v.y, v.z]); ve = R @ nrm(circ(np.array([NODE + .001]))[0] - circ(np.array([NODE - .001]))[0]); return g, sun, ve, R @ W_N, R @ E.radec(*Q.RAD), R @ Z_E
def hrs(t): return -9.0 * (1 - Q.ease((t - 36.5) / 4.6))      # години до піку: 20:26 -> 05:26
def cam_near(t):
    g, sun, ve, w, rad, zE = memo('f0', frame0); d0 = outside(-sun, w, zE); u1 = nrm(AU.ll(47.0, 34.0, 0)); u2 = nrm(AU.ll(41.0, 30.0, 0)); a = sm((t - 40.3) / 2.4); b = sm((t - 45.0) / 3.6); m1 = nrm(u1 * .92 + sun * .22); d = E.slerp(d0, m1, a) if t < 45.0 else E.slerp(m1, u2, b)
    D = keys(t, ((36.0, 1.05e7), (36.9, 9.4e6), (38.6, 7.6e6), (40.0, 4.6e6), (41.0, 7.5e5), (42.4, 4.8e4), (44.0, 2.35e4), (46.2, 1.32e4), (49.2, 8.4e3)), True); up = nrm(zE * (1 - a) + np.array([0, 0, 1.0]) * a); tg = AU.ll(49.0, 31.4, 0) * (sm((t - 43.0) / 3.0) * .92); o = d * D; return E.cam_dir(o, nrm(tg - o), up, 46, 0.0), D
def near(t):
    g, sun, ve, w, rad, zE = memo('f0', frame0); c, D = cam_near(t); img = np.zeros((H, W, 3), F3); E.sky(img, rot(E.rz(g), c), gain=.72, band=1.1); far = 1 - sm((math.log(5.0e5) - math.log(D)) / 1.6); Rp = c[4] * E.RE / D
    if far > 0:      # масштаб мільйонів км: справжня ширина ядра потоку (Земля перетинає його за ~8 год)
        n = 520000; r = memo('nearR', lambda: (np.random.default_rng(6).normal(0, 1, n), np.random.default_rng(7).normal(0, 1, n), np.random.default_rng(8).random(n), np.random.default_rng(9).random(n))); a = r[0] * .36e6; b = r[1] * 1.2e6; h = ((r[2] + (t - 36) * .016) % 1 - .5) * 2.4e7; cr = nrm(np.cross(w, ve)); P = ve * (a - hrs(t) * 1.07e5)[:, None] + cr * b[:, None] + w * h[:, None]; x, y, z = E.project(c, P); cl = .5 + 1.0 * np.interp(a, np.linspace(-1.3e6, 1.3e6, 60), np.random.default_rng(3).random(60)); k = (z > 3e4) & (x > -5) & (x < W + 5) & (y > -5) & (y < H + 5); m = (cl * r[3] ** 2)[k] * far; zz = z[k]
        img += splat(x[k], y[k], m * np.clip((7e6 / zz) ** 1.3, .2, 14) * .215, ((.9, .40), (5, .28), (26, .42)))[..., None] * F3((1, .77, .47)); q = np.flatnonzero(k)[::13]; E.points(img, x[q], y[q], np.clip(4.2e6 / z[q], .5, 2.6), (m[::13] ** 2.2 * 3.2)[:, None] * F3((1, .82, .55)))
    if Rp > 1.2: E.earth(img, c, np.zeros(3), 0.0, sun, expo=.33, night_k=lp(4.5, 7.0, sm((t - 43) / 3)), cloud_k=.42, ml=.013, det=.45, glow_k=.8)
    if D > 4e5: x, y, _ = E.project(c, np.zeros((1, 3))); E.points(img, x, y, max(2.6, Rp), F3((.34, .60, 1)) * 1.1 * sm((D - 4e5) / 8e5)); E.points(img, x, y, 4.2 * max(3, Rp), F3((.20, .42, 1)) * .13 * sm((D - 4e5) / 8e5)); LAB['earthp'] = [float(x[0]), float(y[0]), Rp]
    nr = 1 - far
    if nr > .01:      # пил біля Землі: дрібні золотаві іскри, що летять від радіанта
        r = np.random.default_rng(6); e1 = nrm(np.cross(rad, sun)); e2 = np.cross(rad, e1); n = 90000; S = max(1.6e4, min(D * 1.3, 6e4)); h = ((r.random(n) - t * .085) % 1 - .42) * 2.2 * S; a = r.normal(0, .55, n) * S; b = r.normal(0, .55, n) * S; P = rad * h[:, None] + e1 * a[:, None] + e2 * b[:, None]; dd = P - c[0]; z = dd @ c[1]; pr = P @ rad; per = np.sqrt(np.maximum((P ** 2).sum(1) - pr ** 2, 0)); L_ = np.linalg.norm(dd, axis=1); b0 = (dd / L_[:, None]) @ c[0]; dc = b0 ** 2 - (c[0] @ c[0] - (E.RE + 60) ** 2); occ = (dc > 0) & (-b0 - np.sqrt(np.maximum(dc, 0)) < L_); x, y, _ = E.project(c, P); k = (z > 700) & ~occ & ~((per < E.RE + 70) & (pr < 0)) & ((P ** 2).sum(1) > (E.RE + 95) ** 2) & (x > -40) & (x < W + 40) & (y > -40) & (y < H + 40); x, y, z, P = x[k], y[k], z[k], P[k]; q = r.random(n)[k] ** 4; ns = np.clip(S * .42 / z, .5, 4.5); br = nr * (.035 + .50 * q) * np.clip(z / (S * .28), .10, 1) * (1 - .55 * sm((t - 45) / 3)); x2, y2, _ = E.project(c, P - rad * (S * (.0035 + .007 * q))[:, None]); E.k_lines(img, np.stack([x, y], 1), np.stack([x2, y2], 1), np.clip(.55 * ns, .5, 2.4), br * .06, br, np.tile([1.0, .78, .48], (len(x), 1)) * (.75 + .25 * r.random((len(x), 1))))
        # метеори в атмосфері: короткі спалахи на нічному боці
        V = memo('flV', lambda: (lambda v: v / np.linalg.norm(v, axis=1, keepdims=True))(np.random.default_rng(8).normal(size=(2600, 3)))); ok = (V @ rad > .12) & (V @ sun < .06); V = V[ok]; ph = (np.random.default_rng(8).random(len(V)) * 5 - t * 1.0) % 5; on = ph > 4.55; V, a_ = V[on], (ph[on] - 4.55) / .45; P0 = V * (E.RE + 100); vis = np.einsum('ij,ij->i', P0, c[0] - P0) > 0; P0, a_ = P0[vis], a_[vis]
        if len(P0): x, y, _ = E.project(c, P0); x1, y1, _ = E.project(c, P0 - rad * 130); s_ = np.sin(math.pi * a_) * nr * sm((3.2e4 - D) / 1.5e4 + .55); E.k_lines(img, np.stack([x, y], 1), np.stack([x1, y1], 1), np.full(len(x), .8), s_ * .05, s_ * 1.5, np.tile([.78, 1.0, .92], (len(x), 1)))
    ub = sm((t - 42.4) / 1.4)
    if ub > 0: bd = AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0); E.thread(img, c, bd, ub * .95 * (1 - sm((t - 47.55) / .75)), sig=1.25, occ=[(np.zeros(3), E.RE)], halo=.14); x, y, _ = E.project(c, AU.ll(50.45, 30.52, 0)); LAB['kyiv'] = [float(x[0]), float(y[0]), ub]
    LAB['hrs'] = hrs(t)
    if D < 6e4: K.airglow(img, c, .35)
    return post(img, t, expo=1.14, bloom=.5)
# ------------------------------------------------------------------ 6. вид з орбіти: метеори під нами (48,6…56,2)
OM_ = ((50.05, 49.6, 27.2, .42, .30), (51.35, 47.2, 35.2, .46, .42), (52.75, 51.8, 33.8, .40, .28), (53.75, 46.4, 28.0, .44, .36))
def orbit(t):
    g, sun, ve, w, rad, zE = memo('f0', frame0); u = (t - 48.6) / 8.0; c = AU.cam_ll(40.3 + .75 * u, 27.0 + 1.5 * u, 412, 52.6 + .3 * u, 33.0 + .8 * u, 0, 58 - 3 * u, .10); img = np.zeros((H, W, 3), F3); E.sky(img, rot(E.rz(g), c), gain=.95, band=1.4); E.earth(img, c, np.zeros(3), 0.0, sun, night_k=6.5, expo=.42, cloud_k=.30, glow_k=.62, ml=.010, det=.4); K.airglow(img, c)
    bd = AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0); E.thread(img, c, bd, .30 * sm((t - 49.2) / .7) * (1 - sm((t - 51.0) / 1.5)), sig=1.1, occ=[(np.zeros(3), E.RE)], halo=.10)
    def met(t0, la, lo, dur, k, Lk=74, last=False):
        q = (t - t0) / dur
        if not 0 < q < 2.6: return
        P1 = AU.ll(la, lo, 82.0); n = 900; h = min(1.0, q); v = np.linspace(max(0, h - .7), h, n); P = P1 + rad * (1 - v)[:, None] * Lk; x, y, _ = E.project(c, P); d = np.hypot(np.diff(x), np.diff(y)).mean() + 1e-6; r = np.random.default_rng(int(la * 10)); s = np.linspace(0, 1, n); lc = v ** 1.5 * s ** 1.4 * (1 + .22 * np.interp(v, np.linspace(0, 1, 34), r.normal(0, 1, 34))) * (1 if q < 1 else math.exp(-(q - 1) * 3.2)) * k; col = np.stack([.42 + .58 * v ** 2, .95 + .05 * v, .62 + .36 * v ** 1.5], 1)
        for s_, m in ((1.0, 3.0), (2.6, .42), (8, .030), (30, .0032), (90, .0006)): E.points(img, x, y, s_ * (.55 + .45 * v), (col * F3((.7, 1, .9)) if s_ > 5 else col) * (lc * m * d)[:, None])
        if last: f = k * math.exp(-((q - .93) / .16) ** 2); p, q_ = x[-1:], y[-1:]; yy, xx = np.ogrid[:H, :W]; e = np.sqrt((xx - p[0]) ** 2 + (yy - q_[0]) ** 2).astype(F3); img[:] += ((.55 / (1 + (e / 26) ** 2.2) + .035 / (1 + (e / 240) ** 2)) * f)[..., None] * F3((.75, 1.0, .96)); LAB['flash'] = [float(p[0]), float(q_[0])]
    for m in OM_: met(*m)
    met(55.12, 48.9, 31.6, .62, 1.25, 96, True); return post(img, t, expo=1.2, bloom=.45, thr=.9, grain=.010)
# ------------------------------------------------------------------ 7. справжнє фото з МКС (55,9…58,5)
def photo(t):
    im = memo('iss', lambda: np.clip(cv2.imread(os.path.join(WK, 'iss028e024847.jpg'))[..., ::-1].astype(F3) / 255, 0, 1)); h, w = im.shape[:2]; mx, my = w * .5553, h * .482; u = Q.ease((t - 55.6) / 3.4); s = lp(1920 / h * 1.55, 1920 / h * 1.06, u); X, Y = lp(535, 480, u), lp(985, 930, u); x0 = mx - X / s; y0 = my - Y / s; y0 = min(max(y0, 0), h - H / s); x0 = min(max(x0, 0), w - W / s); M = F3([[s, 0, -x0 * s], [0, s, -y0 * s]]); a = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); LAB['pm'] = [float((mx - x0) * s), float((my - y0) * s)]; return np.clip(a, 0, 1) ** .92
# ------------------------------------------------------------------ 8. світло у вікнах гасне, камера підіймається до зір (58,2…)
FM = ((58.95, 640, 430, 9, .75, 1.8, .50), (60.2, 250, 640, 7, .5, 1.4, .36), (62.35, 820, 520, 9, .7, 1.7, .48), (63.4, 380, 330, 8, .6, 1.5, .42), (64.55, 700, 860, 10, .8, 1.8, .50), (65.5, 200, 760, 7, .5, 1.4, .38), (66.6, 860, 300, 9, .7, 1.7, .46), (67.35, 520, 640, 17, 1.6, 2.9, .72), (68.5, 260, 420, 9, .7, 1.7, .46), (69.0, 880, 900, 10, .9, 1.9, .46), (69.65, 610, 300, 13, 1.2, 2.3, .56), (70.4, 330, 880, 8, .6, 1.5, .42), (71.5, 820, 560, 10, .8, 1.8, .50), (72.7, 300, 480, 9, .7, 1.6, .46))
def pano(n, c):
    a, d, m = memo('st_' + n, lambda: (lambda q: (np.concatenate([q[0], q[2][..., None]], -1), q[1], None))(layers(os.path.join(WK, 'still', n + '.exr')))); h, w = a.shape[:2]; s = cam(Q.pitch(21, 84, Q.FIN)); k = s[4] * h / H; yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; q = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; dot = lambda v: q[0] * F3(v[0]) + q[1] * F3(v[1]) + q[2] * F3(v[2]); z0 = dot(s[1]); z = np.where(z0 > .05, z0, 1e-3); mx, my = (w / 2 + k * dot(s[2]) / z - .5).astype(F3), (h / 2 - k * dot(s[3]) / z - .5).astype(F3); b = np.concatenate([cv2.remap(np.ascontiguousarray(a[..., :4]), mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)), cv2.remap(np.ascontiguousarray(a[..., 4]), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1)[..., None]], -1); e = cv2.remap(np.where(d > 1e9, 1e6, d).astype(F3), mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=1e6); return b, e * z0, np.where(b[..., 3] < .01, 1, np.clip(b[..., 4], 0, 1))
def final(t):
    c = cam(Q.cam_fin(t)); off = sm((t - 61.55) / .16); ad = sm((t - 61.7) / 3.6); img, s = heaven(c, gain=lp(.80, 1.95, ad), glow=lp(1.05, .86, ad))      # очі звикають — зір більшає
    K.meteors(img, c, t, FM, lambda q: cam(Q.cam_fin(q))); a, d, m = pano('a', c); b = pano('d', c)[0]; g = a * (1 - off) + b * off; al = np.clip(g[..., 3:4], 0, 1); img = img * (1 - al) + np.maximum(g[..., :3], 0) * lp(1.0, 1.10, ad); img = FG.fog(img, c, d, m, t + 3, (0, .8, .6), 0.0)
    if c[1][2] < .5: img = C.smoke(img, c, (-7.30, 38.9, 4.1), t, 3)
    frost(img, t); return post(img, t, expo=1.22, sat=1.12, vig=.28)
S = [(0, hook), (10.05, chart), (22.0, ast), (30.15, orb), (36.75, near), (48.75, orbit), (56.05, photo), (58.45, final), (74.6, None)]; XF = {10.05: .45, 22.0: .40, 30.15: .50, 36.75: .45, 48.75: .50, 56.05: .22, 58.45: .40}
def frame(t):
    LAB.clear(); i = max(k for k, s in enumerate(S[:-1]) if s[0] <= t)
    for j in (i, i + 1):
        if 0 < j < len(S) - 1 and abs(t - S[j][0]) < XF[S[j][0]]: x = XF[S[j][0]]; a = S[j - 1][1](t); L = dict(LAB); b = S[j][1](t); LAB.update(L); w = sm((t - S[j][0] + x) / (2 * x)); return a * (1 - w) + b * w
    return S[i][1](t)
def write(p, a, q): cv2.imwrite(p + '.tmp.jpg', E.to_u8(a)[..., ::-1], [1, q]); os.replace(p + '.tmp.jpg', p)
if __name__ == '__main__':
    if sys.argv[1] == 'range':
        d = os.path.join(WK, 'frames'); os.makedirs(d, exist_ok=True); os.makedirs(WK + '/lab', exist_ok=True)
        for f in range(round(float(sys.argv[2]) * 30), round(float(sys.argv[3]) * 30)):
            p = os.path.join(d, f'f_{f:05d}.jpg')
            if os.path.exists(p): continue
            a = frame(f / 30); json.dump(LAB, open(f'{WK}/lab/{f:05d}.json', 'w')); write(p, a, 96)
        print('ok', sys.argv[2:])
    else:
        import time; os.makedirs(WK + '/test', exist_ok=True); o = []
        for a in sys.argv[1:]: t0 = time.time(); im = frame(float(a)); write(f'{WK}/test/{float(a):05.2f}.jpg', im, 92); o.append(cv2.resize(E.to_u8(im)[..., ::-1], (540, 960), interpolation=cv2.INTER_AREA)); print(a, round(time.time() - t0, 1), LAB, flush=True)
        cv2.imwrite(f'{WK}/sheet.jpg', np.hstack(o))

# «Квадрантиди»: збирання кадрів. З videos/tools: python3 scenes/quadrantids/qcomp.py <bolide|eh1|stream|orbit> out.jpg [параметр]
import os, sys, math, numpy as np, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import eng as E, qcam as Q, nycam as N, nycomp as C, aurora as AU
from look import rgba
from eng import W, H, sm
F3 = np.float32; K = os.path.join(HERE, '..', '..', 'work', 'quadrantids')
def load(n): a = rgba(os.path.join(K, n))[0]; a = np.nan_to_num(a); return a if a.shape[:2] == (H, W) else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC if a.shape[0] < H else cv2.INTER_AREA)
def cam(q): return E.cam_dir(*[np.array(v, float) for v in q[:3]], q[3])
def rot(R, c): return (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4])
def at(s, v): x, y, z = E.project(s, s[0] + v * 1e6); return float(x[0]), float(y[0]), float(z[0])
def body(b, ut=Q.UT): t = A.Time.Make(*ut); q = A.Equator(b, t, A.Observer(Q.LAT, Q.LON, 1500), False, True); return E.radec(q.ra * 15, q.dec)
BR = ((213.915, 19.182, .80, (1, .74, .46)), (201.298, -11.161, .55, (.65, .8, 1)), (177.265, 14.572, .40, (.8, .88, 1)), (247.352, -26.432, .55, (1, .6, .4)), (233.672, 26.715, .42, (.85, .92, 1)), (152.093, 11.967, .45, (.75, .85, 1)), (279.235, 38.784, .75, (.75, .86, 1)))
def altitude(c): yy = np.arange(H, dtype=F3); q = -(yy + .5 - H / 2) / c[4]; return np.degrees(np.arcsin(np.clip((c[1][2] + q * c[3][2]) / np.sqrt(1 + q * q), -1, 1)))[:, None, None].astype(F3)
def meteor(img, s, p0, p1, k=1.0, w=2.4, head=1.0, seed=1):
    """метеор між напрямками p0 -> p1: зелений слід кисню, біло-блакитна голова, нерівна яскравість"""
    n = 900; u = np.linspace(0, 1, n); v = p0[None] * (1 - u)[:, None] + p1[None] * u[:, None]; v /= np.linalg.norm(v, axis=1, keepdims=True); x, y, z = E.project(s, s[0] + v * 1e6); ok = z > 0
    if not ok.all(): return
    r = np.random.default_rng(seed); fl = 1 + .25 * np.interp(u, np.linspace(0, 1, 40), r.normal(0, 1, 40)); g = u ** 1.5 * np.clip(fl, .4, 2) * np.clip(u / .06, 0, 1); d = np.hypot(x[-1] - x[0], y[-1] - y[0]) / n; col = np.stack([.38 + .62 * u ** 2.2, .86 + .14 * u, .62 + .38 * u ** 1.3], 1)
    for sg, q in ((w * .34, 1.25), (w * .95, .16), (w * 3.4, .016), (w * 14, .0022)): E.points(img, x, y, np.maximum(.5, sg * (.35 + .65 * u)), col * (g * q * k * 2.2 * d / max(.6, sg) ** 1 * .9)[:, None])
    if head:      # голова боліда: витягнута крапля, без променів
        m = 260; q = np.linspace(0, 1, m); i = (n - 1 - q ** 1.4 * n * .16).astype(int); hs = w * head * (.72 * (1 - q) ** .8 + .22); E.points(img, x[i], y[i], hs, (F3((.95, 1.0, .96)) * (.30 * (1 - q)[:, None] ** 1.3)) * k); C.star(img, float(x[-1]), float(y[-1]), w * .42 * head, (.80, 1.0, .97), .06 if w > 4 else .3)
        if w > 4: g_ = np.random.default_rng(seed); t_ = g_.random(70); j = (n - 1 - t_ ** 1.6 * n * .30).astype(int); E.points(img, x[j] + g_.normal(0, 9, 70) * t_, y[j] + g_.normal(0, 9, 70) * t_, g_.uniform(.6, 1.7, 70), F3((1, .62, .25)) * g_.uniform(.3, 1.8, 70)[:, None])
    return float(x[-1]), float(y[-1])
def away(rad, pa, d):
    """точка на відстані d° від радіанта в напрямку pa°"""
    n = E.nrm(np.array([0, 0, 1.0]) - rad * rad[2]); e = np.cross(n, rad); a, q = math.radians(d), math.radians(pa); return rad * math.cos(a) + (n * math.cos(q) + e * math.sin(q)) * math.sin(a)
def toward(rad, v): n = E.nrm(np.array([0, 0, 1.0]) - rad * rad[2]); e = np.cross(n, rad); return math.degrees(math.atan2(v @ e, v @ n)), math.degrees(math.acos(np.clip(v @ rad, -1, 1)))
import qfog as FG
from look import layers
def big(a, it=cv2.INTER_CUBIC): return a if a.shape[:2] == (H, W) else cv2.resize(a, (W, H), interpolation=it)
MEM = {}
def memo(k, f):
    if k not in MEM: MEM[k] = f()
    return MEM[k]
def heaven(c, gain=1.0, stars=1.0, glow=1.0):
    """справжнє небо 4.01.2027, 05:40, Карпати: зорі, Чумацький Шлях, Венера, світіння повітря"""
    s = rot(memo('R', lambda: N.hor2eq(Q.A0, Q.UT, Q.LAT, Q.LON)), c); img = np.zeros((H, W, 3), F3); E.sky(img, s, gain=1.0 * gain, band=1.5, stars=stars); al = altitude(c); e = np.exp(-np.clip(al, 0, 90) / 11); img = img * np.clip(al / 13, .10, 1) ** .6 + (F3((.0030, .0075, .0205)) * (1 - e) + F3((.026, .043, .074)) * e) * glow; fv = 62 / math.degrees(2 * math.atan(H / 2 / c[4]))
    for ra, de, sz, col in BR:
        x, y, z = at(s, E.radec(ra, de))
        if z > 0 and -100 < x < W + 100 and -100 < y < H: C.star(img, x, y, sz * .8 * fv, F3(col) * gain, .22)
    x, y, z = at(s, memo('V', lambda: body(A.Body.Venus)))
    if z > 0: C.star(img, x, y, 1.12 * fv, (1, .95, .84), .30)
    return img, s
def streak(img, c, a, b, u, k, w, fade=1.0, seed=1):
    """метеор у місцевих осях: голова в точці u шляху a->b, слід гасне позаду"""
    n = 700; v = np.linspace(max(0.0, u - .75), u, n); P = a[None] * (1 - v)[:, None] + b[None] * v[:, None]; P /= np.linalg.norm(P, axis=1, keepdims=True); x, y, z = E.project(c, c[0] + P * 1e6)
    if z.min() <= 0: return None
    q = np.linspace(0, 1, n); r = np.random.default_rng(seed); lc = .75 + .25 * np.interp(v, np.linspace(0, 1, 46), r.random(46)); g = q ** 2.6 * lc * np.clip(v / .05, 0, 1); d = np.hypot(x[-1] - x[0], y[-1] - y[0]) / n; col = np.stack([.40 + .60 * q ** 3, .88 + .12 * q, .64 + .36 * q ** 2], 1)
    for sg, m in ((w * .34, 1.25), (w * .95, .16), (w * 3.4, .016), (w * 14, .0022)): E.points(img, x, y, np.maximum(.5, sg * (.30 + .70 * q)), col * (g * m * k * fade * 2.0 * d / max(.6, sg))[:, None])
    return float(x[-1]), float(y[-1])
def rad_local(): R = memo('R', lambda: N.hor2eq(Q.A0, Q.UT, Q.LAT, Q.LON)); return R.T @ E.radec(*Q.RAD)
def met_path(c, X, Y, L):
    """шлях метеора, що закінчується в точці екрана (X, Y) камери c; рух — точно від радіанта; L — довжина, градуси"""
    e = E.nrm(c[1] + c[2] * (X - W / 2) / c[4] - c[3] * (Y - H / 2) / c[4]); r = rad_local(); ax = E.nrm(np.cross(r, e)); return E.rot_axis(ax, -math.radians(L)) @ e, e
HM = ((2.75, 300, 520, 8, .55, 1.5, .42), (4.05, 830, 330, 9, .70, 1.8, .50), (5.75, 560, 760, 7, .45, 1.3, .36), (6.7, 170, 300, 9, .60, 1.6, .45), (8.05, 700, 560, 13, 1.15, 2.4, .62), (9.35, 380, 210, 8, .5, 1.4, .4))
def meteors(img, c, t, M, cam_at):
    for i, (t0, X, Y, L, k, w, dur) in enumerate(M):
        u = (t - t0) / dur
        if 0 < u < 1.9: a, b = memo(('m', i, t0), lambda: met_path(cam_at(t0 + dur / 2), X, Y, L)); streak(img, c, a, b, min(1.0, u), k, w, 1.0 if u < 1 else math.exp(-(u - 1) * 4.5), i)
def frost(img, t, n=70, g=1.0):
    """кілька блискіток інею в повітрі біля самої камери — дрібні, ледь помітні"""
    r = np.random.default_rng(3); dp = r.uniform(.3, 1.6, n); tw = .4 + .6 * np.sin(t * r.uniform(2, 6, n) + r.uniform(0, 6, n)) ** 2; E.points(img, (r.uniform(0, W, n) + t * 9 * dp) % W, H * .62 + (r.uniform(0, H * .38, n) + t * 20 * dp) % (H * .38), .5 + .35 * dp, (r.uniform(.02, .09, n) * tw * g)[:, None] * F3((.85, .94, 1)))
def hook(t):
    """гачок: болід над Говерлою, далі — перші Квадрантиди"""
    c = cam(Q.cam_hook(t)); img, s = heaven(c); f = min(int(round(t * 30)), int(Q.HOOK * 30)); a, d, m = layers(os.path.join(K, 'exr', 'hook', f'f_{f:05d}.exr')); lum = Q.bol_lum(t); meteors(img, c, t, HM, lambda q: cam(Q.cam_hook(q))); p = None
    if t < 4.2:
        u = Q.bol_u(t); A0_, B0_ = Q.ldir(*Q.B0), Q.ldir(*Q.B1); p = streak(img, c, A0_, B0_, u, 2.1 * min(1.0, max(.0, lum * 1.3)) if t < 1.7 else 0.0, 4.6, 1.0, 5) if t < 1.75 else None
        # слід, що світиться ще кілька секунд і повільно викривляється вітром
        if t > .15: n = 420; v = np.linspace(.12, min(u, .985), n); P = A0_[None] * (1 - v)[:, None] + B0_[None] * v[:, None]; P += np.stack([np.sin(v * 21 + 1) * .5 + np.sin(v * 47), np.zeros(n), np.cos(v * 17)], 1) * .0022 * max(0, t - .8) ** 1.3; P /= np.linalg.norm(P, axis=1, keepdims=True); x, y, _ = E.project(c, c[0] + P * 1e6); g = np.exp(-np.maximum(0, t - .3 - 1.6 * (v - .12)) / 1.05) * np.sin(math.pi * np.clip(v * 1.05, 0, 1)) ** .7 * (1 + .5 * np.sin(v * 63) * np.sin(v * 29)); E.points(img, x, y, 2.2 + 2.6 * max(0, t - .6), g[:, None] * F3((.10, .42, .27)) * .10 / (1 + 1.1 * max(0, t - .6)))
        if p and lum > 0:
            yy, xx = np.ogrid[:H, :W]; q = np.sqrt((xx - p[0]) ** 2 + (yy - p[1]) ** 2).astype(F3); img += ((.15 / (1 + (q / 80) ** 1.9) + .011 / (1 + (q / 900) ** 2)) * lum)[..., None] * F3((.55, .95, .95)); mm = 200; w = np.linspace(0, 1, mm); x2, y2 = E.project(c, c[0] + np.array([E.nrm(A0_ * (1 - (u - .055 * z)) + B0_ * (u - .055 * z)) for z in w]) * 1e6)[:2]; E.points(img, x2, y2, 4.4 * (.75 * (1 - w) ** .8 + .20) * (.7 + .5 * lum), F3((.97, 1.0, .97)) * (.34 * (1 - w)[:, None] ** 1.3) * min(1.6, 1.5 * lum)); C.star(img, p[0], p[1], 1.5 * (.6 + .5 * lum), F3((.85, 1.0, .97)) * lum, .05)
            r = np.random.default_rng(int(t * 30)); j = r.random(26) ** 1.6; E.points(img, np.interp(j, w, x2) + r.normal(0, 7, 26) * j, np.interp(j, w, y2) + r.normal(0, 7, 26) * j, r.uniform(.6, 1.6, 26), F3((1, .66, .32)) * (r.uniform(.2, 1.4, 26) * lum)[:, None])
    a, d, m = big(a), big(d, cv2.INTER_NEAREST), big(m, cv2.INTER_LINEAR); al = np.clip(a[..., 3:], 0, 1); img = img * (1 - al) + np.maximum(a[..., :3], 0); img = FG.fog(img, c, d, m, t, Q.bol_pos(min(t, 1.75)), lum); img = C.smoke(img, c, (-7.30, 38.9, 4.1), t, 3); frost(img, t); return E.post(img, seed=int(t * 30), expo=1.22, bloom=.5, thr=.85, sat=1.12, vig=.28, grain=.007)
def space(ra, de, fov, gain=.8, roll=.4, band=1.3): img = np.zeros((H, W, 3), F3); o = E.cam_dir((0, 0, 0), E.radec(ra, de), (0, 0, 1), fov, roll); E.sky(img, o, gain=gain, band=band); return img, o
def eh1(near=0):
    """астероїд: чисте небо, тонкий пил у сонячному світлі (художньо)"""
    img, o = space(300, 30, 58, .62, .7, .9); a = load('eh1b_near.exr' if near else 'eh1b_far.exr'); al = np.clip(a[..., 3:], 0, 1); img *= .55 if near else .85; img = img * (1 - al) + np.maximum(a[..., :3], 0) * F3((1.04, 1.0, .95)) * (2.7 if near else 3.5)
    r = np.random.default_rng(5); n = 420; E.points(img, r.uniform(0, W, n), r.uniform(0, H, n), r.choice([.7, 1.0, 1.7], n, p=[.7, .24, .06]), r.uniform(.03, .22, n)[:, None] * F3((1, .90, .76))); return E.post(img, expo=1.05, bloom=.22, thr=1.0, sat=1.02, vig=.32, grain=.007)
def stream(_=0):
    T = A.Time.Make(2027, 1, 4, 3, 26, 0); g = math.radians(A.SiderealTime(T) * 15); v = A.GeoVector(A.Body.Sun, T, True); sun = E.nrm([v.x, v.y, v.z]); Rg = E.rz(g); up = Rg @ E.nrm(AU.ll(50, 30, 0)); rad = E.radec(*Q.RAD); side = E.nrm(np.cross(rad, sun)); ea = E.nrm(np.cross([0, 0, 1.0], up)); o = E.nrm(up * .93 + ea * .42 - np.array([0, 0, .10])) * 25500
    c = E.cam_dir(o, -o + np.cross(E.nrm(-o), [0, 0, 1.0]) * 0 + np.array([0, 0, 2300.0]), (0, 0, 1), 54, .06); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.8, band=1.3); E.earth(img, c, np.zeros(3), g, sun, expo=.30, night_k=7.0, cloud_k=.45, ml=.014); bd = (Rg @ AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0).T).T; E.thread(img, c, bd, 1.0, sig=1.25, occ=[(np.zeros(3), E.RE)], halo=.16)
    r = np.random.default_rng(6); e1 = side; e2 = np.cross(rad, side); n = 210000; h = r.uniform(-42000, 62000, n); a = r.normal(0, 1, n) * 11000; b = r.normal(0, 1, n) * 9000; cl = .35 + 1.3 * np.interp(a, np.linspace(-40000, 40000, 90), r.random(90)); P = rad * h[:, None] + e1 * a[:, None] + e2 * b[:, None]; d = P - c[0]; z = d @ c[1]; ok = z > 900; P, z, cl = P[ok], z[ok], cl[ok]; x, y, _ = E.project(c, P); rE = np.linalg.norm(P, axis=1); bq = (P @ rad); per = np.sqrt(np.maximum(rE ** 2 - bq ** 2, 0)); hit = (rE < E.RE + 90) | ((per < E.RE) & (bq < 0))      # за Землею потоку нема: вона його перехопила
    dn = E.nrm(-c[0]); t = np.einsum('ij,ij->i', P - c[0], np.repeat(c[0][None], len(P), 0)); D = P - c[0]; L = np.linalg.norm(D, axis=1); D = D / L[:, None]; b0 = D @ c[0]; disc = b0 ** 2 - (c[0] @ c[0] - (E.RE + 60) ** 2); occ = (disc > 0) & (-b0 - np.sqrt(np.maximum(disc, 0)) < L); k = ~(hit | occ) & (x > -60) & (x < W + 60) & (y > -60) & (y < H + 60); x, y, z, cl = x[k], y[k], z[k], cl[k]; P = P[k]
    near = np.clip(26000 / z, .5, 9); q = r.random(len(x)) ** 3; br = .62 * cl * (.05 + .55 * q) * np.clip(z / 9000, .15, 1); P2 = P + rad * (110 + 330 * q)[:, None]; x2, y2, _ = E.project(c, P2); col = F3((1, .74, .42)) * (1 - .35 * r.random((len(x), 1))) + F3((0, .06, .25)) * r.random((len(x), 1)); E.k_lines(img, np.stack([x, y], 1).astype(float), np.stack([x2, y2], 1).astype(float), np.clip(.55 * near, .55, 4.0).astype(float), br.astype(float), (br * .05).astype(float), col.astype(float))
    # спалахи в атмосфері на тому боці, звідки летить потік
    n = 340; V = r.normal(size=(n, 3)); V /= np.linalg.norm(V, axis=1, keepdims=True); V = V[(V @ rad > .15) & (V @ sun < .10)]; P0 = V * (E.RE + 105); P1 = P0 - rad * r.uniform(60, 260, len(V))[:, None]; vis = np.einsum('ij,ij->i', P0, c[0] - P0) > 0; x, y, _ = E.project(c, P0[vis]); x1, y1, _ = E.project(c, P1[vis]); m = vis.sum(); E.k_lines(img, np.stack([x, y], 1), np.stack([x1, y1], 1), np.full(m, .9), np.full(m, .15), np.full(m, 2.4), np.tile([.55, 1.0, .9], (m, 1)).astype(float)); E.points(img, x1, y1, 2.2, F3((.5, 1, .9)) * .35)
    return E.post(img, expo=1.15, bloom=.55, thr=.85, sat=1.12, vig=.3, grain=.006)
def airglow(img, c, k=1.0):
    """світіння повітря (~95 км): зелена дуга над темним краєм Землі"""
    yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; d = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; n = np.sqrt(sum(q * q for q in d)); b = sum(d[i] / n * c[0][i] for i in range(3)); hm = np.sqrt(np.maximum(float(c[0] @ c[0]) - b * b, 0)) - E.RE
    f = np.where(b < 0, 1.0, 0.0); L1 = f * np.exp(-((hm - 93) / np.where(hm > 93, 6, 13)) ** 2); L2 = f * np.clip(np.where(hm > 0, np.exp(-hm / 60), np.exp(hm / 25)), 0, 1); img += (L1[..., None] * F3((.050, .085, .022)) + L2[..., None] * F3((.004, .010, .016))) * k
def orbit(u=1.0):
    """метеор, як його бачать з орбіти: унизу нічна Україна, над краєм Землі — світіння повітря"""
    T = A.Time.Make(2027, 1, 4, 1, 30, 0); g = math.radians(A.SiderealTime(T) * 15); v = A.GeoVector(A.Body.Sun, T, True); sun = E.rz(-g) @ E.nrm([v.x, v.y, v.z]); c = AU.cam_ll(40.3, 27.6, 410, 53.0, 33.6, 0, 58, .10); img = np.zeros((H, W, 3), F3); E.sky(img, rot(E.rz(g), c), gain=.95, band=1.4); E.earth(img, c, np.zeros(3), 0.0, sun, night_k=6.5, expo=.42, cloud_k=.30, glow_k=.5, ml=.010, det=.4); airglow(img, c)
    rad = E.rz(-g) @ E.radec(*Q.RAD); P1 = AU.ll(48.35, 31.2, 82.0); n = 900; w = np.linspace(0, 1, n); P = P1 + rad * (1 - w)[:, None] * 74; P = P[w <= u]; w = w[w <= u]; x, y, _ = E.project(c, P); r = np.random.default_rng(5); lc = w ** 1.6 * np.clip(1.15 - .5 * np.clip((w - .93) / .07, 0, 1), 0, 2) * (1 + .22 * np.interp(w, np.linspace(0, 1, 34), r.normal(0, 1, 34))); d = np.hypot(np.diff(x), np.diff(y)).mean(); col = np.stack([.42 + .58 * w ** 2, .95 + .05 * w, .62 + .36 * w ** 1.5], 1)
    for s_, q in ((1.0, 3.0), (2.6, .42), (8, .030), (30, .0030), (90, .0005)): E.points(img, x, y, s_ * (.55 + .45 * w), (col * F3((.7, 1, .9)) if s_ > 5 else col) * (lc * q * d / 1.0)[:, None])
    return E.post(img, expo=1.2, bloom=.45, thr=.9, sat=1.08, vig=.3, grain=.010)
if __name__ == '__main__': cv2.imwrite(sys.argv[2], E.to_u8(globals()[sys.argv[1]](*[float(v) for v in sys.argv[3:]]))[..., ::-1], [1, 94])

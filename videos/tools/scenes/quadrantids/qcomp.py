# «Квадрантиди»: збирання кадрів. З videos/tools: python3 scenes/quadrantids/qcomp.py <bolide|eh1|stream|grain> out.jpg [параметр]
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
BR = ((213.915, 19.182, .95, (1, .74, .46)), (201.298, -11.161, .72, (.65, .8, 1)), (177.265, 14.572, .5, (.8, .88, 1)), (247.352, -26.432, .7, (1, .6, .4)), (233.672, 26.715, .5, (.85, .92, 1)), (152.093, 11.967, .6, (.75, .85, 1)))
def altitude(c): yy = np.arange(H, dtype=F3); q = -(yy + .5 - H / 2) / c[4]; return np.degrees(np.arcsin(np.clip((c[1][2] + q * c[3][2]) / np.sqrt(1 + q * q), -1, 1)))[:, None, None].astype(F3)
def meteor(img, s, p0, p1, k=1.0, w=2.4, head=1.0, seed=1):
    """метеор між напрямками p0 -> p1: зелений слід кисню, біло-блакитна голова, нерівна яскравість"""
    n = 900; u = np.linspace(0, 1, n); v = p0[None] * (1 - u)[:, None] + p1[None] * u[:, None]; v /= np.linalg.norm(v, axis=1, keepdims=True); x, y, z = E.project(s, s[0] + v * 1e6); ok = z > 0
    if not ok.all(): return
    r = np.random.default_rng(seed); fl = 1 + .25 * np.interp(u, np.linspace(0, 1, 40), r.normal(0, 1, 40)); g = u ** 1.5 * np.clip(fl, .4, 2) * np.clip(u / .06, 0, 1); d = np.hypot(x[-1] - x[0], y[-1] - y[0]) / n; col = np.stack([.10 + .85 * u ** 4, .80 + .20 * u ** 2, .48 + .50 * u ** 1.4], 1)
    for sg, q in ((w * .55, 1.0), (w * 1.7, .20), (w * 6, .035), (w * 22, .0065)): E.points(img, x, y, np.maximum(.5, sg * (.35 + .65 * u)), col * (g * q * k * 2.2 * d / max(.6, sg) ** 1 * .9)[:, None])
    if head:      # голова боліда: витягнута крапля, без променів
        m = 260; q = np.linspace(0, 1, m); i = (n - 1 - q ** 1.4 * n * .16).astype(int); hs = w * head * (.72 * (1 - q) ** .8 + .22); E.points(img, x[i], y[i], hs, (F3((.95, 1.0, .96)) * (.30 * (1 - q)[:, None] ** 1.3)) * k); C.star(img, float(x[-1]), float(y[-1]), w * .42 * head, (.80, 1.0, .97), .06 if w > 4 else .3)
        if w > 4: g_ = np.random.default_rng(seed); t_ = g_.random(70); j = (n - 1 - t_ ** 1.6 * n * .30).astype(int); E.points(img, x[j] + g_.normal(0, 9, 70) * t_, y[j] + g_.normal(0, 9, 70) * t_, g_.uniform(.6, 1.7, 70), F3((1, .62, .25)) * g_.uniform(.3, 1.8, 70)[:, None])
    return float(x[-1]), float(y[-1])
def away(rad, pa, d):
    """точка на відстані d° від радіанта в напрямку pa°"""
    n = E.nrm(np.array([0, 0, 1.0]) - rad * rad[2]); e = np.cross(n, rad); a, q = math.radians(d), math.radians(pa); return rad * math.cos(a) + (n * math.cos(q) + e * math.sin(q)) * math.sin(a)
def toward(rad, v): n = E.nrm(np.array([0, 0, 1.0]) - rad * rad[2]); e = np.cross(n, rad); return math.degrees(math.atan2(v @ e, v @ n)), math.degrees(math.acos(np.clip(v @ rad, -1, 1)))
def bolide(flash=1.0):
    c = cam(Q.VIEW); R = N.hor2eq(Q.A0, Q.UT, Q.LAT, Q.LON); s = rot(R, c); img = np.zeros((H, W, 3), F3); E.sky(img, s, gain=1.05, band=1.5); al = altitude(c); e = np.exp(-np.clip(al, 0, 90) / 12); img = img * np.clip(al / 13, .10, 1) ** .6 + F3((.0035, .0085, .022)) * (1 - e) + F3((.030, .050, .085)) * e
    for ra, de, sz, col in BR:
        x, y, z = at(s, E.radec(ra, de))
        if z > 0 and -100 < x < W + 100 and -100 < y < H: C.star(img, x, y, sz, col, .5)
    x, y, z = at(s, body(A.Body.Venus)); print('Венера', x, y); C.star(img, x, y, 1.55, (1, .95, .84), .6)
    rad = E.radec(*Q.RAD); ray = lambda X, Y: E.nrm(s[1] + s[2] * (X - W / 2) / s[4] - s[3] * (Y - H / 2) / s[4]); r = np.random.default_rng(12)
    for X, Y, L, k, w in ((180, 210, 7, .55, 1.5), (905, 640, 5, .40, 1.2), (330, 640, 4, .30, 1.1)): pa, d = toward(rad, ray(X, Y)); meteor(img, s, away(rad, pa, d - L), away(rad, pa, d), k, w, .35, int(X))
    if flash > 0:
        pa, d = toward(rad, ray(770, 860)); p = meteor(img, s, away(rad, pa, d - 27), away(rad, pa, d), 2.3 * flash, 5.2, 1.55, 5); yy, xx = np.ogrid[:H, :W]; q = np.sqrt((xx - p[0]) ** 2 + (yy - p[1]) ** 2).astype(F3); img += ((.13 / (1 + (q / 95) ** 1.8) + .009) * flash)[..., None] * F3((.45, .95, .95))
    a, b = load('ridge/a.exr'), load('ridge/b.exr'); al_ = np.clip(a[..., 3:], 0, 1); g = np.maximum(a[..., :3], 0) * 1.0 + np.maximum(b[..., :3], 0) * F3((.80, 1.0, 1.02)) * .62 * flash; img = img * (1 - al_) + g
    q = np.random.default_rng(3); n = 260; dp = q.uniform(.3, 2, n); E.points(img, q.uniform(0, W, n), q.uniform(H * .35, H, n), .8 + 1.0 * dp, q.uniform(.02, .10, n)[:, None] * F3((.8, .95, 1)) * (1 + 2 * flash))
    return E.post(img, expo=1.25, bloom=.6, thr=.8, sat=1.14, vig=.28, grain=.007)
def space(ra, de, fov, gain=.8, roll=.4, band=1.3): img = np.zeros((H, W, 3), F3); o = E.cam_dir((0, 0, 0), E.radec(ra, de), (0, 0, 1), fov, roll); E.sky(img, o, gain=gain, band=band); return img, o
def eh1(_=0):
    img, o = space(300, 30, 58, .85, .7); a = load('eh1.exr'); al = np.clip(a[..., 3:], 0, 1); yy, xx = np.mgrid[:H, :W].astype(F3); r = np.random.default_rng(5)
    # рідкий пил, що досі тягнеться за тілом (художньо)
    n = 5200; q = r.random(n) ** .6; X = 600 + 1000 * q * .55 + r.normal(0, 60 + 260 * q); Y = 900 - 1000 * q * .72 + r.normal(0, 60 + 240 * q); lay = np.zeros((H, W, 3), F3); E.points(lay, X, Y, r.choice([.7, 1.0, 1.6, 2.6], n, p=[.6, .28, .09, .03]), (r.uniform(.03, .30, n) * (1 - .6 * q))[:, None] * F3((1, .86, .66))); d = np.exp(-(((xx - 600) * .79 + (yy - 900) * .61) / 330) ** 2) * np.clip(((xx - 600) * .61 - (yy - 900) * .79) / 500 + .2, 0, 1) * .020; img = img + lay + d[..., None] * F3((1, .85, .65))
    img = img * (1 - al) + np.maximum(a[..., :3], 0) * F3((1.05, 1.0, .94)) * 5.6; m = 1100; q = r.random(m) ** .8; f = np.zeros((H, W, 3), F3); E.points(f, r.uniform(0, W, m), r.uniform(0, H, m), r.choice([.8, 1.4, 3.0, 6.0], m, p=[.62, .27, .09, .02]), (r.uniform(.03, .22, m))[:, None] * F3((1, .88, .70))); return E.post(img + f * .8, expo=1.1, bloom=.45, thr=.9, sat=1.08, vig=.35, grain=.006)
def stream(_=0):
    T = A.Time.Make(2027, 1, 4, 3, 26, 0); g = math.radians(A.SiderealTime(T) * 15); v = A.GeoVector(A.Body.Sun, T, True); sun = E.nrm([v.x, v.y, v.z]); Rg = E.rz(g); up = Rg @ E.nrm(AU.ll(50, 30, 0)); rad = E.radec(*Q.RAD); side = E.nrm(np.cross(rad, sun)); ea = E.nrm(np.cross([0, 0, 1.0], up)); o = E.nrm(up * .93 + ea * .42 - np.array([0, 0, .10])) * 25500
    c = E.cam_dir(o, -o + np.cross(E.nrm(-o), [0, 0, 1.0]) * 0 + np.array([0, 0, 2300.0]), (0, 0, 1), 54, .06); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.8, band=1.3); E.earth(img, c, np.zeros(3), g, sun, expo=.30, night_k=7.0, cloud_k=.45, ml=.014); bd = (Rg @ AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0).T).T; E.thread(img, c, bd, 1.0, sig=1.25, occ=[(np.zeros(3), E.RE)], halo=.16)
    r = np.random.default_rng(6); e1 = side; e2 = np.cross(rad, side); n = 210000; h = r.uniform(-42000, 62000, n); a = r.normal(0, 1, n) * 11000; b = r.normal(0, 1, n) * 9000; cl = .35 + 1.3 * np.interp(a, np.linspace(-40000, 40000, 90), r.random(90)); P = rad * h[:, None] + e1 * a[:, None] + e2 * b[:, None]; d = P - c[0]; z = d @ c[1]; ok = z > 900; P, z, cl = P[ok], z[ok], cl[ok]; x, y, _ = E.project(c, P); rE = np.linalg.norm(P, axis=1); bq = (P @ rad); per = np.sqrt(np.maximum(rE ** 2 - bq ** 2, 0)); hit = (rE < E.RE + 90) | ((per < E.RE) & (bq < 0))      # за Землею потоку нема: вона його перехопила
    dn = E.nrm(-c[0]); t = np.einsum('ij,ij->i', P - c[0], np.repeat(c[0][None], len(P), 0)); D = P - c[0]; L = np.linalg.norm(D, axis=1); D = D / L[:, None]; b0 = D @ c[0]; disc = b0 ** 2 - (c[0] @ c[0] - (E.RE + 60) ** 2); occ = (disc > 0) & (-b0 - np.sqrt(np.maximum(disc, 0)) < L); k = ~(hit | occ) & (x > -60) & (x < W + 60) & (y > -60) & (y < H + 60); x, y, z, cl = x[k], y[k], z[k], cl[k]; P = P[k]
    near = np.clip(26000 / z, .5, 9); q = r.random(len(x)) ** 3; br = .62 * cl * (.05 + .55 * q) * np.clip(z / 9000, .15, 1); P2 = P + rad * (110 + 330 * q)[:, None]; x2, y2, _ = E.project(c, P2); col = F3((1, .74, .42)) * (1 - .35 * r.random((len(x), 1))) + F3((0, .06, .25)) * r.random((len(x), 1)); E.k_lines(img, np.stack([x, y], 1).astype(float), np.stack([x2, y2], 1).astype(float), np.clip(.55 * near, .55, 4.0).astype(float), br.astype(float), (br * .05).astype(float), col.astype(float))
    # спалахи в атмосфері на тому боці, звідки летить потік
    n = 340; V = r.normal(size=(n, 3)); V /= np.linalg.norm(V, axis=1, keepdims=True); V = V[(V @ rad > .15) & (V @ sun < .10)]; P0 = V * (E.RE + 105); P1 = P0 - rad * r.uniform(60, 260, len(V))[:, None]; vis = np.einsum('ij,ij->i', P0, c[0] - P0) > 0; x, y, _ = E.project(c, P0[vis]); x1, y1, _ = E.project(c, P1[vis]); m = vis.sum(); E.k_lines(img, np.stack([x, y], 1), np.stack([x1, y1], 1), np.full(m, .9), np.full(m, .15), np.full(m, 2.4), np.tile([.55, 1.0, .9], (m, 1)).astype(float)); E.points(img, x1, y1, 2.2, F3((.5, 1, .9)) * .35)
    return E.post(img, expo=1.15, bloom=.55, thr=.85, sat=1.12, vig=.3, grain=.006)
def grain(_=0):
    from grain import DIR
    c = AU.cam_ll(42.5, 27.5, 230, 52.5, 33.5, 60, 60, .16); T = A.Time.Make(*Q.UT); g = math.radians(A.SiderealTime(T) * 15); v = A.GeoVector(A.Body.Sun, T, True); sun = E.rz(-g) @ E.nrm([v.x, v.y, v.z]); img = np.zeros((H, W, 3), F3); E.sky(img, rot(E.rz(g), c), gain=.9, band=1.3); E.earth(img, c, np.zeros(3), 0.0, sun, night_k=8.0, expo=.42, cloud_k=.12, glow_k=.8, ml=.016, det=.4); img = cv2.GaussianBlur(img, (0, 0), 1.6)
    a = load('grain.exr'); al = np.clip(a[..., 3:], 0, 1); ys, xs = np.nonzero(al[..., 0] > .5); cx, cy = xs.mean(), ys.mean(); R = math.sqrt(len(xs) / math.pi); d = E.nrm([DIR[0], -DIR[2]]); yy, xx = np.mgrid[:H, :W].astype(F3); u = ((xx - cx) * d[0] + (yy - cy) * d[1]) / R; w = (-(xx - cx) * d[1] + (yy - cy) * d[0]) / R; r = np.random.default_rng(4)
    def nz(sx, sy, seed):      # волокна вздовж хвоста
        o = 0
        for k in range(5): g_ = np.random.default_rng(seed + k).random((64, 64)).astype(F3); g_ = np.tile(g_, (2, 2)); o = o + cv2.remap(g_, ((u * sx * 1.9 ** k + 7) % 64).astype(F3), ((w * sy * 1.9 ** k + 20) % 64).astype(F3), cv2.INTER_CUBIC) * .55 ** k
        return o / 2.1
    t = np.maximum(-u, 0); wid = .95 + .33 * t; body_ = np.exp(-np.abs(w / wid) ** 2.6) * (u < 1) ; f = nz(.35, 2.6, 1); f2 = nz(.8, 6, 9); tail = body_ * np.exp(-t / 3.6) * np.clip((f - .40) * 3.0, 0, 1.6) * (.5 + f2) * np.clip(1.0 - u * .9, 0, 1); core = np.exp(-(w / (.55 + .10 * t)) ** 2) * np.exp(-t / 1.7) * (u < .4)
    q = np.sqrt((u + .32) ** 2 + (w * .93) ** 2); sh = (np.exp(-((q - 1.42) / np.where(q > 1.42, .035, .30)) ** 2) * .42 + np.exp(-((q - 1.42) / .10) ** 2) * .10) * np.clip((u + .75) / 1.6, 0, 1) ** 2.0 * (.6 + .8 * nz(1.4, 1.4, 31)); ha = 1 / (1 + (q / 1.25) ** 3.6) * .20
    img = img * (1 - np.clip(tail * .5 + core * .4, 0, .8))[..., None] + tail[..., None] * F3((.10, .85, .52)) * 1.0 + (tail * f2)[..., None] * F3((.95, .42, .16)) * .9 + core[..., None] * F3((1, .72, .42)) * .85 + ha[..., None] * F3((.25, .85, .80)) + sh[..., None] * F3((.55, .95, 1.0)) * 1.5
    img = img * (1 - al) + np.maximum(a[..., :3], 0) * al + (sh * .3 + ha * .10)[..., None] * F3((.5, 1, .95)) * al; n = 420; tt = 1.1 + r.random(n) ** 1.4 * 9; ww = r.normal(0, 1, n) * (.55 + .30 * tt); X = cx + R * (-tt * d[0] - ww * d[1]); Y = cy + R * (-tt * d[1] + ww * d[0]); ln = r.uniform(8, 60, n); k_ = r.uniform(.3, 2.2, n) * np.exp(-tt / 5); E.k_lines(img, np.stack([X, Y], 1), np.stack([X + ln * d[0], Y + ln * d[1]], 1), r.uniform(.6, 2.2, n), k_ * .05, k_, np.tile([1.0, .55, .20], (n, 1)))
    return E.post(img, expo=1.1, bloom=.6, thr=.9, sat=1.12, vig=.28, grain=.007)
if __name__ == '__main__': cv2.imwrite(sys.argv[2], E.to_u8(globals()[sys.argv[1]](*[float(v) for v in sys.argv[3:]]))[..., ::-1], [1, 94])

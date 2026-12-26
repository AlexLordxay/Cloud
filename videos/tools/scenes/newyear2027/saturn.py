# Сатурн сідає за хребет о 23:59 (Київ): справжній нахил кілець і поворот до обрію; розмір збільшено. python3 saturn.py ridge out.exr [spp] [res] | comp in.exr out.jpg [t]
import os, sys, math, numpy as np; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'year2026'), ('..', 'events2026', 'd3'), ('.',))]
import nycam as N
AZ = 272.3; UT = (2026, 12, 31, 21, 55, 0); FOV = 15.0; TX = os.path.join(HERE, '../../../../planetarium/textures')
def cam(t): p = math.radians(4.6 + .25 * t / 5); return (0, 0, 0.0), (0, math.cos(p), math.sin(p)), (0, 0, 1), FOV - .25 * t
def axes():
    """вісь Сатурна, Сонце й напрям на Сатурн у місцевих осях"""
    import astronomy as A
    t = A.Time.Make(*UT); R = N.hor2eq(AZ, UT).T; n = lambda v: (lambda q: q / np.linalg.norm(q))(np.array([v.x, v.y, v.z])); g = A.GeoVector(A.Body.Saturn, t, True); h = A.HelioVector(A.Body.Saturn, t); return R @ n(A.RotationAxis(A.Body.Saturn, t).north), R @ -n(h), R @ n(g)
def ridge(out, spp, res):
    import bpy, bl, village as V
    bl.init(spp, res); m = V.mats(); g = np.random.default_rng(11); D = 420.0
    def hz(x, y): u = (y - D) / 60; return 11 + 9 * np.sin(x / 47 + .6) - .055 * x + 13 * (V.fbm(x / 60 + 5, y / 60, 5, 3) - .5) - 12 * np.abs(u) ** 1.5
    X, Y = np.meshgrid(np.linspace(-95, 95, 900), np.linspace(D - 170, D + 60, 700), indexing='ij'); bl.mesh('r', np.stack([X, Y, hz(X, Y)], -1).reshape(-1, 3), bl.grid_faces(900, 700), None, True, m.snow)
    T = [V.spruce(60 + k, m.green, m.snow, m.trunk, 10.0, .95) for k in range(5)]; [setattr(o, 'location', (0, -900, 0)) for o in T]
    for i in range(620):
        y = D - 120 + 150 * g.random() ** .7; x = g.uniform(-62, 62)
        if V.fbm(np.float64(x / 25 + 3), np.float64(y / 25), 3, 9) < .43 or (y > D - 25 and -21 < x < 19): continue
        V.inst(T[g.integers(5)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), g.uniform(.55, 1.5), g.uniform(0, 6.28))
    for x, s in ((-24, 1.5), (-20.5, 1.0), (21, 1.35), (17.5, .8), (4.5, .55)): V.inst(T[g.integers(5)], (x, D, float(hz(np.float64(x), np.float64(D))) - .2), s, g.uniform(0, 6.28))
    bl.bg(.10, .18, .40, .34); bl.sun((-.1, .93, .22), .55, (1, .74, .46), 6); bl.sun((-.4, -.5, .8), .22, (.55, .72, 1), 20); bl.setcam(*cam(2.5)); bl.S.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
def saturn(img, c, C, R, ax, sun, t):
    """стиснута куля + кільця з картою, взаємні тіні; 3×3 підпікселі"""
    import cv2; from eng import W, H
    if not hasattr(saturn, 'b'):
        saturn.b = (cv2.imread(TX + '/saturn.jpg')[..., ::-1].astype(np.float32) / 255) ** 2.2; r = cv2.imread(TX + '/saturn_ring.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; r = r if r.shape[1] > r.shape[0] else r.transpose(1, 0, 2); saturn.r = r[r.shape[0] // 2]
    rt = saturn.r; n = len(rt); xp = (np.arange(n) + .5) / n; o, f, r_, u, k = c; ex = np.cross(ax, [0, 0, 1.0]); ex /= np.linalg.norm(ex); ey = np.cross(ax, ex); B = np.stack([ex, ey, ax]); s = B @ sun; q = .902; acc = np.zeros_like(img); aa = np.zeros(img.shape[:2] + (1,), np.float32); SS = 3
    def ring(rr):
        z = (rr - 1.235) / (2.27 - 1.235); ok = (z > 0) & (z < 1); return [np.where(ok, np.interp(z, xp, rt[:, j]), 0) for j in range(4)]
    for a in range(SS * SS):
        yy, xx = np.mgrid[:H, :W].astype(np.float32); X = (xx + (a % SS + .5) / SS - W / 2) / k; Y = -(yy + (a // SS + .5) / SS - H / 2) / k; d = f + X[..., None] * r_ + Y[..., None] * u; d /= np.linalg.norm(d, axis=-1, keepdims=True); d = d @ B.T; e = B @ (np.asarray(o, float) - C) / R
        S = np.array([1, 1, 1 / q]); dd = d * S; ee = e * S; A_ = (dd * dd).sum(-1); b = (dd * ee).sum(-1); D = b * b - A_ * ((ee * ee).sum() - 1); hit = D > 0; tb = np.where(hit, (-b - np.sqrt(np.maximum(D, 0))) / A_, 1e9); P = e + d * tb[..., None]; nn = P * S * S; nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9
        mu = np.clip((nn * s).sum(-1), 0, 1); mv = np.clip(-(nn * d).sum(-1), 0, 1); la = np.arcsin(np.clip(P[..., 2] / q, -1, 1)); lo = np.arctan2(P[..., 1], P[..., 0]) + t * .05; T = cv2.remap(saturn.b, ((lo / 6.28318 % 1) * saturn.b.shape[1]).astype(np.float32), ((.5 - la / math.pi) * saturn.b.shape[0]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        ts = np.where(P[..., 2] * s[2] < 0, -P[..., 2] / s[2], 0); Q = P + s * ts[..., None]; sh = 1 - .85 * np.where(ts > 0, ring(np.hypot(Q[..., 0], Q[..., 1]))[3], 0); ball = T * (mu ** .75 * (.55 + .45 * mv) * sh)[..., None] * 1.35 * hit[..., None]
        tr = -e[2] / d[..., 2]; P2 = e + d * tr[..., None]; rr = np.hypot(P2[..., 0], P2[..., 1]); cr, cg, cb, ca = ring(rr); b2 = ((P2 * S) * (s * S)).sum(-1); s2 = ((s * S) ** 2).sum(); D2 = b2 * b2 - s2 * (((P2 * S) ** 2).sum(-1) - 1); shd = np.where((D2 > 0) & (b2 < 0), .03, 1.0); rc = np.stack([cr, cg, cb], -1) ** 1.9 * shd[..., None] * 1.15; front = (tr < tb) & (tr > 0); ca = np.where(tr > 0, ca, 0)
        ra = (ca * np.where(front, 1, ~hit))[..., None]; acc += ball * (1 - ra) + rc * ra; aa += np.maximum(hit[..., None], ra)
    acc /= SS * SS; aa /= SS * SS; return acc, aa
def comp(ex, t=2.5, drop=0.0):
    import cv2, eng as E, nycomp as C; from eng import W, H
    c = E.cam_dir(*[np.array(v, float) for v in cam(t)[:3]], cam(t)[3]); R = N.hor2eq(AZ, UT); s = (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4]); img = np.zeros((H, W, 3), np.float32); E.sky(img, s, gain=2.2, band=0); yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; img = img * (1 - .5 * yy) + np.float32((.004, .008, .022)) * (1 - yy) + np.float32((.050, .052, .070)) * yy ** 2
    ax, sun, los = axes(); P = np.array([-.1, 100.0, 6.15 - drop]); a, A_ = saturn(img, c, P, 2.75, ax, sun, t); y2 = np.clip((yy - .30) / .35, 0, 1); tint = np.float32((1.0, .90, .74)) * (1 - y2) + np.float32((1.0, .66, .38)) * y2; img = img * (1 - A_) + a * tint * 1.45
    g = cv2.GaussianBlur(cv2.resize(a * tint, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 42); img += cv2.resize(g, (W, H)) * .30; e = C.exr(ex); A2 = np.clip(e[..., 3:], 0, 1); img = img * (1 - A2) + e[..., :3]
    r = np.random.default_rng(3); n = 200; dp = r.uniform(.3, 2, n); E.points(img, (r.uniform(0, W, n) + t * 8 * dp) % W, (r.uniform(0, H, n) + t * 38 * dp) % H, .8 + 1.2 * dp, (r.uniform(.03, .16, n))[:, None] * np.float32((1, .9, .8))); return E.post(img, seed=int(t * 30), grain=.007, expo=1.2, bloom=.35, thr=.8, sat=1.08, vig=.22)
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'ridge': ridge(a[2], int(a[3]), int(a[4]))
    else: import cv2, eng as E; ax, sun, los = axes(); print('нахил кілець до нас', math.degrees(math.asin(-ax @ los)), 'вісь', ax); cv2.imwrite(a[3], E.to_u8(comp(a[2]))[..., ::-1], [1, 93])

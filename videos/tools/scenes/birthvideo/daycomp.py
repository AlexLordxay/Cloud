# Денне небо 12:00 і те саме небо «без повітря»: справжні зорі, планети й Молочний Шлях над Чернівцями в мить народження
import math, os, numba, numpy as np, cv2, astronomy as A, rig as G
from rig import nrm, sm, ease
F3 = np.float32; CFG = G.CFG; T = A.Time.Make(*CFG['utc']); OB = A.Observer(CFG['lat'], CFG['lon'], 250); _f = {}
def altaz(b): e = A.Equator(getattr(A.Body, b), T, OB, True, True); h = A.Horizon(T, OB, e.ra, e.dec, A.Refraction.Normal); return h.azimuth, h.altitude
def star(ra, de): h = A.Horizon(T, OB, ra, de, A.Refraction.Normal); return h.azimuth, h.altitude
def loc(az, al, look): a, h = math.radians(az - look), math.radians(al); return np.array([math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)])
def fbm(n, sd):
    if (n, sd) not in _f: g = np.random.default_rng(sd); _f[n, sd] = (lambda a: ((a - a.mean()) / a.std()).astype(F3))(sum(cv2.resize(g.standard_normal((3 * 2 ** k, 3 * 2 ** k)).astype(F3), (n, n), interpolation=cv2.INTER_CUBIC) * .58 ** k for k in range(8)))
    return _f[n, sd]
def day(D, look, t=0.0, clouds=1.0):
    """яскравість денного неба для напрямків D (x — праворуч, y — уперед, z — угору)"""
    s = loc(*altaz('Sun'), look).astype(F3); z = np.clip(D[..., 2], 0.0, 1); g = np.arccos(np.clip(D @ s, -1, 1)); h = z ** .52; c0, c1 = F3((.56, .70, .88)), F3((.055, .165, .47)); L = c0 * (1 - h)[..., None] + c1 * h[..., None]; L = L + (np.exp(-g / .32) * .34)[..., None] * F3((1, .93, .80)) + (np.exp(-g / .075) * 1.1)[..., None] * F3((1, .93, .80)) + (np.exp(-((g / .017) ** 2)) * 26)[..., None] * F3((1, .95, .84)) + (np.exp(-z / .06) * .16)[..., None] * F3((1, .86, .70))
    if clouds:      # тонкі перисті хмари
        q = np.maximum(D[..., 2], .06); u, v = D[..., 0] / q * .11 + .004 * t, D[..., 1] / q * .11; n = 2048; m = lambda a, sx, sy: cv2.remap(a, ((u * sx) % 1 * (n - 1)).astype(F3), ((v * sy) % 1 * (n - 1)).astype(F3), cv2.INTER_LINEAR); w = np.clip(m(fbm(n, 4), 1.0, .42) * .55 + m(fbm(n, 9), 2.6, .9) * .34 - .28, 0, 1.6); w = np.clip(w, 0, 1) ** 1.3 * np.clip((D[..., 2] - .04) / .15, 0, 1) * .62 * clouds; L = L * (1 - w)[..., None] + (w * (.92 + 1.1 * np.exp(-g / .25)))[..., None] * F3((1, .98, .95))
    return L.astype(F3)
AQ = dict(ze=(19.0902, 13.863), ga=(19.7710, 10.613), al=(19.8464, 8.868), be=(19.9219, 6.407), de=(19.4250, 3.115), la=(19.1041, -4.883), et=(19.8745, 1.006), th=(20.1884, -.821)); SG = dict(de=(18.3499, -29.828), ep=(18.4029, -34.385), la=(18.4661, -25.422), ph=(18.7609, -26.991), si=(18.9211, -26.297), ta=(19.1157, -27.670), ze=(19.0435, -29.880), ga=(18.0968, -30.424)); CP = dict(al=(20.3009, -12.545), be=(20.3502, -14.781), ps=(20.7681, -25.271), om=(20.8637, -26.919), ze=(21.4444, -22.411), de=(21.7840, -16.127), ga=(21.6682, -16.662), io=(21.3708, -16.835), th=(21.0991, -17.233))
FIG = {'Орел': (AQ, 'ze-ga ga-al al-be al-de de-ze de-la de-et et-th'), 'Стрілець': (SG, 'ga-de de-ep ep-ga de-la la-ph ph-de ph-si si-ta ta-ze ze-ph ze-ep'), 'Козоріг': (CP, 'al-be be-ps ps-om om-ze ze-de de-ga ga-io io-th th-be')}
PL = dict(Mercury='Меркурій', Venus='Венера', Uranus='Уран', Neptune='Нептун')
def citycam(E, al=None, fov=None):
    import city as CT; al = math.radians(CT.ALT if al is None else al); return E.cam_dir((0, 0, 0), (0, math.cos(al), math.sin(al)), (0, 0, 1), fov or CT.FOV)
def city(F, k, t=0.0, lines=1.0, LAB=None, look=176.0, al=None, fov=None):
    """k: 0 — звичайний день, 1 — небо «без повітря»"""
    E, C, N = F.E, F.C, F.N; c = citycam(E, al, fov); D = F.rays(c); img = day(D, look, t) * .80 * (1 - k) ** 2.2; R = N.hor2eq(look, tuple(CFG['utc']), CFG['lat'], CFG['lon'])
    if k > 0:
        s = np.zeros_like(img); E.sky(s, tuple(R @ np.asarray(v) for v in c[:4]) + (c[4],), gain=1.25, band=3.0); img = img + s * k ** 1.5 + F3((.004, .008, .022)) * k
        P = loc(*altaz('Sun'), look) * 50; x, y, z = E.project(c, P); g = np.zeros_like(img); E.sun_glare(g, float(x[0]), float(y[0]), 9, gain=.75, disc=40, size=.75, rays=1.5, col=(1, .90, .72)); img += g * k
        if lines:
            for n, (S, L) in FIG.items():
                for ab in L.split(): a, b = (loc(*star(*S[q]), look) * 50 for q in ab.split('-')); d = nrm(b - a); a, b = a + d * .7, b - d * .7; E.thread(img, c, np.linspace(a, b, 30), .42 * lines * k, col=(.50, .74, 1), sig=1.0, halo=.10)
                q = np.mean([loc(*star(*v), look) for v in S.values()], 0) * 50; X = E.project(c, q)
                if LAB is not None: LAB['c_' + n] = (float(X[0][0]), float(X[1][0]), lines * k)
        for b, uk in PL.items():
            X = E.project(c, loc(*altaz(b), look) * 50)
            if b in ('Venus', 'Mercury'): C.star(img, float(X[0][0]), float(X[1][0]), 1.9 if b == 'Venus' else 1.1, (1, .96, .86), k)
            if LAB is not None: LAB['p_' + uk] = (float(X[0][0]), float(X[1][0]), k)
        if LAB is not None: X = E.project(c, P); LAB['p_Сонце'] = (float(X[0][0]), float(X[1][0]), k); X = E.project(c, loc(*star(19.8464, 8.868), look) * 50); LAB['s_Альтаїр'] = (float(X[0][0]), float(X[1][0]), k)
    a = np.maximum(F.pano(F.memo('dcity', lambda: F.raw(F.WK + '/day_city.exr')), citycam(E), c), 0); al = np.clip(a[..., 3:], 0, 1); f = a[..., :3] * .85; nt = f.mean(2, keepdims=True) * F3((.045, .062, .105)) + f * .012; f = f * (1 - k) ** 1.6 + nt * k; return img * (1 - al) + f
def house(F, t, LAB, look=232.0):
    """12:00: будинок у синій тіні, сонячний сніг; куля падає у вікно (t — стара шкала, вікно о 51,35)"""
    E, G_ = F.E, G; c = F.hcam(t); H, W = E.H, E.W; still = F.STILLCAM(); D = F.rays(c); w, fl = G.win(t), G.flash(t); P = lambda n: np.maximum(F.pano(F.memo('dh_' + n, lambda: F.raw(f'{F.WK}/day_{n}.exr')), still, c), 0); a = P('house'); al = np.clip(a[..., 3:], 0, 1); f = a[..., :3] * .80 * F3((1.02, .99, .95)); yy, xx = np.mgrid[:H, :W].astype(F3); p, d, r0, g = G.house_orb(t)
    if w > 0 or fl > .01: f = f + P('house_win')[..., :3] * (1.05 * w + 2.1 * fl)
    import day3d_keys as K
    if K.OK[0] - .4 < t < K.OK[-1] and g > .01:      # світло кулі на стінах і снігу
        i = max(0, min(len(K.OK) - 2, sum(q <= t for q in K.OK) - 1)); u = sm((t - K.OK[i]) / (K.OK[i + 1] - K.OK[i])) if t > K.OK[0] else 0; A_, B_ = (P(f'ol_{K.OK[q]:.1f}')[..., :3] for q in (i, i + 1)); f = f + (A_ * (1 - u) + B_ * u) * g * .85 * min(1, max(0, (t - 46.8) / .8))
    L_ = f.max(2, keepdims=True); f = f * (np.where(L_ > .80, .80 + .55 * (1 - np.exp(-(L_ - .80) / 1.8)), L_) / np.maximum(L_, 1e-6)); img = day(D, look, t) * .80 * (1 - al) + f
    q = f'{F.WK}/exr/horb/f_{round(t * 30):05d}.exr'
    if g > .01 and t < 51.6 and os.path.exists(q): b = F.load(q); k = 1 - sm((t - 51.12) / .22); img = img * (1 - b[..., 3:] * k) + b[..., :3] * k
    for Q, r, k, col in ((p, r0, .15 * g, (1, .62, .27)), (G.WINP + np.array([0, -.3, 0]), 1.25, (.085 + .012 * math.sin(t * 1.7)) * w + 1.05 * fl, (1, .66, .32))):
        if k > 0: x, y, z = E.project(c, np.array(Q, float)); Rr = c[4] * r / float(z[0]); dd = np.hypot(xx - float(x[0]), yy - float(y[0])) / Rr; img = img + (np.where(dd > 1, k * np.exp(-(dd - 1) / .35) + k * .34 * np.exp(-(dd - 1) / 2.6), k * (.05 if Q is p else 1.34)))[..., None].astype(F3) * F3(col)
    if t > 51.3:      # золоті іскри повертаються в небо
        r = np.random.default_rng(6); n = 520; tb = 51.4 + r.uniform(0, 9.0, n); q = t - tb; ok = q > 0; q = q[ok]; an = r.uniform(0, 6.28, n)[ok]; s0 = r.uniform(.25, 1.1, n)[ok]; X = np.stack([.9 * np.cos(an) * (1 - np.exp(-q)) * s0 * 1.6 + .22 * np.sin(q * 1.3 + an * 3) * q ** .7, -.6 - np.abs(np.sin(an)) * 1.7 * (1 - np.exp(-q * .8)), .55 * s0 * q + .05 * q * q + .5 * np.sin(an)], 1) + G.WINP; x, y, z = E.project(c, X); br = np.clip(q / .4, 0, 1) * np.exp(-q / 3.4) * (.6 + .4 * np.sin(t * 7 + an * 9)); E.points(img, x, y, np.clip(54 / z, 1.0, 3.8) * s0 ** .5, (br * 2.4)[:, None] * F3((1, .70, .32)))
    r = np.random.default_rng(8); n = 620; Y = 2.0 + 26 * r.random(n) ** 1.2; X = (r.uniform(0, 1, n) * 1.2 * Y + .22 * t + .2 * np.sin(t * .8 + np.arange(n))) % (1.2 * Y) - .6 * Y; Z = 1.7 - Y * .30 + (r.uniform(0, 1, n) * 1.15 * Y - .32 * t * r.uniform(.6, 1.3, n)) % (1.15 * Y); x, y, z = E.project(c, np.stack([X, Y, Z], 1)); tw = np.clip(np.sin(t * r.uniform(2, 6, n) + r.uniform(0, 6.28, n)), 0, 1) ** 6; E.points(img, x, y, np.clip(7.0 / Y, .7, 2.6), (tw * .75)[:, None] * F3((1, .97, .90)))      # «діамантовий пил»: крижинки в морозному повітрі
    if g > .02: x, y, z = E.project(c, p); LAB['orb'] = (float(x[0]), float(y[0]))
    return E.post(img.astype(F3), seed=int(t * 30), grain=.006, expo=1.0 + .18 * fl, bloom=.45 + .7 * fl, thr=.95, sat=1.06, vig=.26)
# ---------------------------------------------------------------- новий фінал: під'їзд до вікна (кадри проєктуються з ключових рендерів за глибиною)
WX, WZ = 0.0, 1.2 + 4.1 + 2.15      # середина вікна, що світиться
def _key(F, kind, k):
    import OpenEXR; f = OpenEXR.File(f'{F.WK}/exr/dkey/{kind}_{k}.exr', separate_channels=True); C = {n: np.asarray(c.pixels, F3) for p in f.parts for n, c in p.channels.items()}; rgb = np.stack([C['ViewLayer.Combined.' + q] for q in 'RGBA'], -1); rgb = np.clip(np.nan_to_num(rgb), 0, 14); Zk = np.clip(np.nan_to_num(C['ViewLayer.Depth.Z']), .1, 900); h, w = Zk.shape; ck = _cam(F, G.DKEYS[k], 1.06); o, f, r, u = (np.asarray(v, float) for v in ck[:4]); s = ck[4] * h / F.E.H; X, Y = np.meshgrid((np.arange(w) + .5 - w / 2) / s, -(np.arange(h) + .5 - h / 2) / s); D = f + X[..., None] * r + Y[..., None] * u; z = (30.35 - o[1]) / D[..., 1]; P = o + D * z[..., None]; q = (30.0 - .05 - o[1]) / D[..., 1]; Q = o + D * q[..., None]; ins = (np.abs(Q[..., 0] - WX) < .62) & (Q[..., 2] > WZ - 1.115) & (Q[..., 2] < WZ + 1.115); m = Zk.astype(F3)
    for _ in range(4): m = cv2.medianBlur(m, 5)
    Zk = np.where(ins, m, Zk).astype(F3)      # за склом глибину згладжуємо медіаною: мороз і тюль роблять її рваною
    return np.ascontiguousarray(rgb), np.ascontiguousarray(Zk)
def _cam(F, t, m=1.0): o, l, fv = G.dolly(t); return F.E.cam_dir(o, l - o, (0, 0, 1), fv * m)
@numba.njit(cache=True, fastmath=True)
def _mesh(Z, wk, hk, sk, ok, fk, rk, uk, o, f, r, u, foc, W, H, cut):
    """карта глибини ключового рендера -> тривимірна сітка, намальована очима нової камери: для кожного пікселя — звідки брати колір (mx, my) і глибина; розриви глибини не розтягуємо"""
    mx = np.full((H, W), np.float32(-1)); my = np.full((H, W), np.float32(-1)); zb = np.full((H, W), np.float32(1e9)); hx = np.full((H, W), np.float32(-1)); hy = np.full((H, W), np.float32(-1)); hz = np.full((H, W), np.float32(-1))
    sx = np.empty((2, wk)); sy = np.empty((2, wk)); sz = np.empty((2, wk)); d0 = ok - o; vx = np.empty(3); vy = np.empty(3); vz = np.empty(3); tx = np.empty(3); ty = np.empty(3); kz = np.empty(3)
    for i in range(hk):
        a = i & 1; Y = -(i + .5 - hk / 2) / sk
        for j in range(wk):
            X = (j + .5 - wk / 2) / sk; q = Z[i, j]; px = d0[0] + q * (fk[0] + X * rk[0] + Y * uk[0]); py = d0[1] + q * (fk[1] + X * rk[1] + Y * uk[1]); pz = d0[2] + q * (fk[2] + X * rk[2] + Y * uk[2]); z = px * f[0] + py * f[1] + pz * f[2]; sz[a, j] = z
            if z > .05: sx[a, j] = W / 2 + foc * (px * r[0] + py * r[1] + pz * r[2]) / z - .5; sy[a, j] = H / 2 - foc * (px * u[0] + py * u[1] + pz * u[2]) / z - .5
        if i == 0: continue
        b = 1 - a
        for j in range(1, wk):
            for n in range(2):
                for m in range(3):
                    if m == 0: c, e = (b, j) if n else (b, j - 1)
                    elif m == 1: c, e = (a, j) if n else (b, j)
                    else: c, e = (a, j - 1)
                    vx[m] = sx[c, e]; vy[m] = sy[c, e]; vz[m] = sz[c, e]; tx[m] = e; ty[m] = i if c == a else i - 1; kz[m] = Z[i if c == a else i - 1, e]
                lo = min(kz[0], kz[1], kz[2]); hi = max(kz[0], kz[1], kz[2])
                if min(vz[0], vz[1], vz[2]) <= .05: continue
                x0 = max(0, int(math.ceil(min(vx[0], vx[1], vx[2])))); x1 = min(W - 1, int(math.floor(max(vx[0], vx[1], vx[2])))); y0 = max(0, int(math.ceil(min(vy[0], vy[1], vy[2])))); y1 = min(H - 1, int(math.floor(max(vy[0], vy[1], vy[2]))))
                if x0 > x1 or y0 > y1: continue
                A = (vx[1] - vx[0]) * (vy[2] - vy[0]) - (vx[2] - vx[0]) * (vy[1] - vy[0])
                if abs(A) < 1e-9: continue
                bad = hi - lo > cut * lo; far = 0 if kz[0] == hi else (1 if kz[1] == hi else 2)
                if A < 0 and not bad: continue      # виворіт — поверхня, якої звідси не видно
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        w1 = ((x - vx[0]) * (vy[2] - vy[0]) - (vx[2] - vx[0]) * (y - vy[0])) / A; w2 = ((vx[1] - vx[0]) * (y - vy[0]) - (x - vx[0]) * (vy[1] - vy[0])) / A; w0 = 1 - w1 - w2
                        if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                        if bad:
                            if hi > hz[y, x]: hz[y, x] = hi; hx[y, x] = tx[far]; hy[y, x] = ty[far]
                            continue
                        z = w0 * vz[0] + w1 * vz[1] + w2 * vz[2]
                        if z < zb[y, x]: zb[y, x] = z; mx[y, x] = w0 * tx[0] + w1 * tx[1] + w2 * tx[2]; my[y, x] = w0 * ty[0] + w1 * ty[1] + w2 * ty[2]
    return mx, my, zb, hx, hy
def warp(F, c, k):
    """ключовий рендер k очима камери c -> колір, кімната, глибина, покриття (1 — справді видно, .5 — латка тлом, 0 — поза кадром)"""
    E = F.E; day_, Zk = F.memo(f'kd{k}', lambda: _key(F, 'day', k)); room = F.memo(f'kr{k}', lambda: (lambda q: q if q.shape[:2] == Zk.shape else np.ascontiguousarray(cv2.resize(q, Zk.shape[::-1], interpolation=cv2.INTER_CUBIC)))(_key(F, 'room', k)[0])); h, w = Zk.shape; ck = _cam(F, G.DKEYS[k], 1.06); V = lambda q: np.ascontiguousarray(np.asarray(q, np.float64))
    mx, my, z, hx, hy = _mesh(Zk, w, h, float(ck[4] * h / E.H), *[V(q) for q in ck[:4]], *[V(q) for q in c[:4]], float(c[4]), E.W, E.H, .035); cov = np.where(mx >= 0, 1.0, np.where(hx >= 0, .5, 0)).astype(F3); mx = np.where(mx >= 0, mx, hx).astype(F3); my = np.where(my >= 0, my, hy).astype(F3); g = lambda q: np.maximum(cv2.remap(q, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0); return g(day_), g(room), z, cov
def approach(F, t):
    K = [G.DKEYS[q] for q in G.KL]; c = _cam(F, t); i = max(0, min(len(K) - 2, sum(q <= t for q in K) - 1)); u = min(1.0, max(0.0, (t - K[i]) / (K[i + 1] - K[i])))
    for k in list(F.X_):
        if isinstance(k, str) and k[:2] in ('kd', 'kr') and int(k[2:]) not in (G.KL[i], G.KL[i + 1]): del F.X_[k]
    if u > .998: B = warp(F, c, G.KL[i + 1]); return c, B[0], B[1]
    A = warp(F, c, G.KL[i])
    if u < .002: return c, A[0], A[1]
    B = warp(F, c, G.KL[i + 1]); za, zb = A[2], B[2]; both = (A[3] == 1) & (B[3] == 1); dz = np.clip((np.abs(za - zb) / np.minimum(za, zb) - .02) / .02, 0, 1); nb = np.where(zb < za, 1.0, 0.0); e = float(sm((abs(u - .5) - .40) / .1)); nb = nb * (1 - e) + (u > .5) * e      # де глибини різні — ближча поверхня
    w = np.where(both, u * (1 - dz) + nb * dz, np.where(A[3] > B[3], 0.0, np.where(B[3] > A[3], 1.0, u))); w = cv2.GaussianBlur(w.astype(F3), (0, 0), .7); w = np.where(A[3] == 0, 1.0, np.where(B[3] == 0, 0.0, w))[..., None].astype(F3); return c, A[0] * (1 - w) + B[0] * w, A[1] * (1 - w) + B[1] * w
def window(F, c, t, f):
    """вставити вікно, пораховане чесно (кожен другий кадр); сусідні рендери вирівняно по площині вікна й усереднено — без мерехтіння шуму"""
    n = round(min(t, G.DOL[1]) * 30); P = lambda k: f'{F.WK}/exr/dwin/f_{k:05d}.exr'; rk = G.roomk(n / 30); ks = {k: (5 - abs(k - n)) * math.exp(-(abs(G.roomk(k / 30) - rk) / (.05 * rk + .01)) ** 2) + 1e-6 for k in range(n - 4, n + 5) if os.path.exists(P(k))}; sw = sum(ks.values())
    if not ks: return f
    D = F.rays(c); o = np.asarray(c[0], float); q = (29.90 - o[1]) / D[..., 1]; X = o[0] + D[..., 0] * q; Zq = o[2] + D[..., 2] * q; a = 0
    for k in ks:
        b = F.load(P(k))
        if k != n:
            ck = _cam(F, k / 30); V = np.stack([X, np.full_like(X, 29.90), Zq], -1) - np.asarray(ck[0], float); z = V @ np.asarray(ck[1], float); b = cv2.remap(b, (ck[4] * (V @ np.asarray(ck[2], float)) / z + F.E.W / 2 - .5).astype(F3), (F.E.H / 2 - .5 - ck[4] * (V @ np.asarray(ck[3], float)) / z).astype(F3), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        a = a + np.maximum(b, 0) * (ks[k] / sw)
    m = np.clip((.70 - np.abs(X - WX)) / .03, 0, 1) * np.clip((Zq - (WZ - 1.17)) / .03, 0, 1) * np.clip((WZ + 1.21 - Zq) / .03, 0, 1); m = (m * np.clip(a[..., 3], 0, 1))[..., None]; return f * (1 - m) + a[..., :3] * .80 * F3((1.02, .99, .95)) * m
def house2(F, t, LAB, look=232.0):
    """12:00: куля падає у вікно, спалах — і камера повільно під'їжджає до вікна, за яким засвітилося життя"""
    E = F.E; H, W = E.H, E.W; w, fl = G.win(t), G.flash(t); yy, xx = np.mgrid[:H, :W].astype(F3); p, d, r0, g = G.house_orb(t); c = _cam(F, t); TINT = F3((1.02, .99, .95)); D = F.rays(c); f = al = None; mixk = sm((t - 51.34) / .28)
    if mixk < 1:
        still = F.STILLCAM(); P = lambda n: np.maximum(F.pano(F.memo('dh_' + n, lambda: F.raw(f'{F.WK}/day_{n}.exr')), still, c), 0); a = P('house'); al = np.clip(a[..., 3:], 0, 1); f = a[..., :3] * .80 * TINT
        if w > 0 or fl > .01: f = f + P('house_win')[..., :3] * (1.05 * w + 2.1 * fl)
        import day3d_keys as K
        if K.OK[0] - .4 < t < K.OK[-1] and g > .01: i = max(0, min(len(K.OK) - 2, sum(q <= t for q in K.OK) - 1)); u = sm((t - K.OK[i]) / (K.OK[i + 1] - K.OK[i])); A_, B_ = (P(f'ol_{K.OK[q]:.1f}')[..., :3] for q in (i, i + 1)); f = f + (A_ * (1 - u) + B_ * u) * g * .85
    if mixk > 0:
        _, a, rm = approach(F, max(t, G.DOL[0])); al2 = np.clip(a[..., 3:], 0, 1); f2 = a[..., :3] * .80 * TINT + rm[..., :3] * G.roomk(t); f2 = window(F, c, max(t, G.DOL[0]), f2); f = f2 if f is None else f * (1 - mixk) + f2 * mixk; al = al2 if al is None else al * (1 - mixk) + al2 * mixk
    L_ = f.max(2, keepdims=True); f = f * (np.where(L_ > .80, .80 + .55 * (1 - np.exp(-(L_ - .80) / 1.8)), L_) / np.maximum(L_, 1e-6)); img = day(D, look, t) * .80 * (1 - al) + f; q = f'{F.WK}/exr/horb/f_{round(t * 30):05d}.exr'
    if g > .01 and t < 51.6 and os.path.exists(q): b = F.load(q); k = 1 - sm((t - 51.12) / .22); img = img * (1 - b[..., 3:] * k) + b[..., :3] * k
    near = sm((t - 52.5) / 5.0)
    for Q, r, k, col in ((p, r0, .15 * g, (1, .62, .27)), (G.WINP + np.array([0, -.3, 0]), 1.25, (.085 * (1 - .20 * near) + .010 * math.sin(t * 1.7)) * w + 1.05 * fl, (1, .66, .32))):
        if k > 0: x, y, z = E.project(c, np.array(Q, float)); Rr = c[4] * r / float(z[0]); dd = np.hypot(xx - float(x[0]), yy - float(y[0])) / Rr; img = img + (np.where(dd > 1, k * np.exp(-(dd - 1) / .35) + k * .34 * np.exp(-(dd - 1) / 2.6), k * (.05 if Q is p else 1.34)))[..., None].astype(F3) * F3(col)
    if t > 51.3: r = np.random.default_rng(6); n = 520; tb = 51.4 + r.uniform(0, 9.0, n); q = t - tb; ok = q > 0; q = q[ok]; an = r.uniform(0, 6.28, n)[ok]; s0 = r.uniform(.25, 1.1, n)[ok]; X = np.stack([.9 * np.cos(an) * (1 - np.exp(-q)) * s0 * 1.6 + .22 * np.sin(q * 1.3 + an * 3) * q ** .7, -.6 - np.abs(np.sin(an)) * 1.7 * (1 - np.exp(-q * .8)), .55 * s0 * q + .05 * q * q + .5 * np.sin(an)], 1) + G.WINP; x, y, z = E.project(c, X); br = np.clip(q / .4, 0, 1) * np.exp(-q / 3.4) * (.6 + .4 * np.sin(t * 7 + an * 9)); E.points(img, x, y, np.clip(34 / z, 1.0, 2.5) * s0 ** .5, (br * 2.2 * (1 - .45 * sm((t - 52.5) / 5.0)))[:, None] * F3((1, .70, .32)))
    r = np.random.default_rng(8); n = 620; Y = 2.0 + 26 * r.random(n) ** 1.2; X = (r.uniform(0, 1, n) * 1.2 * Y + .22 * t + .2 * np.sin(t * .8 + np.arange(n))) % (1.2 * Y) - .6 * Y; Zz = 1.7 - Y * .30 + (r.uniform(0, 1, n) * 1.15 * Y - .32 * t * r.uniform(.6, 1.3, n)) % (1.15 * Y); x, y, z = E.project(_cam(F, 51.0), np.stack([X, Y, Zz], 1)); tw = np.clip(np.sin(t * r.uniform(2, 6, n) + r.uniform(0, 6.28, n)), 0, 1) ** 6; E.points(img, x, y, np.clip(7.0 / Y, .7, 2.6), (tw * .75 * (1 - .4 * near))[:, None] * F3((1, .97, .90)))
    dk = sm((t - 53.3) / 1.4); gr = np.clip((yy - 1180) / 420, 0, 1); gr = gr * gr * (3 - 2 * gr); img = img * (1 - .66 * dk * gr)[..., None]      # темніший низ — під напис
    return E.post(img.astype(F3), seed=int(t * 30), grain=.006, expo=1.0 + .18 * fl, bloom=.45 + .7 * fl, thr=.95, sat=1.06, vig=.26)

# Денне небо 12:00 і те саме небо «без повітря»: справжні зорі, планети й Молочний Шлях над Чернівцями в мить народження
import math, os, numpy as np, cv2, astronomy as A, rig as G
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

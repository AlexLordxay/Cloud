# Перша сцена: Сонце сідає за Говерлу — наїзд назад від диска на всю ширину кадру до всіх Карпат. Складання шарів Blender + повітря
import os, sys, math, numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'quadrantids'), ('.',))]
import evening as V, zcam as Z
from evening import E, W, H, F3, K, RE, RT, BR0, BR1, BR2, BMIE, BM
from look import chans, rgba
from zcam import sst, LEV, CAM0
S = {}
def palette(x, ks):
    """плавна (без зламів) крива кольору за кутом від Сонця"""
    k = ('pal',) + tuple(map(tuple, ks))
    if k not in S: from scipy.interpolate import PchipInterpolator; from scipy.ndimage import gaussian_filter1d; u = np.linspace(0, ks[0][-1], 1200); S[k] = (u, [gaussian_filter1d(PchipInterpolator(ks[0], c)(u), 70, mode='nearest') for c in ks[1:]])
    u, T = S[k]; return np.stack([np.interp(x, u, c) for c in T], -1).astype(F3)
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
# ---------------------------------------------------------------- небо й диск
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_sky(out, EL, AZ, T, el_s, h0, km):
    s1 = math.cos(el_s); s2 = math.sin(el_s); g = .80; g2 = g * g; r0 = RE + h0
    for j in nb.prange(len(EL)):
        for i in range(len(AZ)):
            e = EL[j]; a = AZ[i]; dy = math.cos(e) * math.cos(a); dz = math.sin(e); mus = dy * s1 + dz * s2; pr = .0596831 * (1 + mus * mus); pm = .119366 * (1 - g2) * (1 + mus * mus) / ((2 + g2) * (1 + g2 - 2 * g * mus) ** 1.5); b = r0 * dz; L = -b + math.sqrt(max(b * b - r0 * r0 + RT * RT, 0.0)); dg = b * b - r0 * r0 + RE * RE
            if dz < 0 and dg > 0: L = -b - math.sqrt(dg)
            o0 = o1 = 0.0; a0 = a1 = a2 = q0 = q1 = q2 = 0.0; p = 0.0; N = 120
            for m in range(N):
                q = ((m + 1) / N) ** 1.8 * L; sg = q - p; t = .5 * (p + q); p = q; rr = math.sqrt(r0 * r0 + t * t + 2 * b * t); hq = max(0.0, rr - RE); d0 = math.exp(-hq / 8.0) * sg; d1 = math.exp(-hq / 1.2) * sg * km; o0 += d0 * .5; o1 += d1 * .5; ms = (r0 * s2 + t * mus) / rr; l0, l1, l2 = V.lut(T, hq, ms); e0 = math.exp(-(BR0 * o0 + BM * o1)); e1 = math.exp(-(BR1 * o0 + BM * o1)); e2 = math.exp(-(BR2 * o0 + BM * o1)); ml = .20      # друге розсіювання — приблизно
                a0 += d0 * e0 * (l0 + ml * .05); a1 += d0 * e1 * (l1 + ml * .075); a2 += d0 * e2 * (l2 + ml * .10); q0 += d1 * e0 * l0; q1 += d1 * e1 * l1; q2 += d1 * e2 * l2; o0 += d0 * .5; o1 += d1 * .5
            out[j, i, 0] = a0 * BR0 * pr * 1.25 + q0 * BMIE * pm; out[j, i, 1] = a1 * BR1 * pr * 1.25 + q1 * BMIE * pm; out[j, i, 2] = a2 * BR2 * pr * 1.25 + q2 * BMIE * pm
def sky_tab(el, km=.9):
    k = round(el, 3)
    if ('sky', k) not in S:
        for q in [q for q in S if isinstance(q, tuple) and q[0] == 'sky'][:-2]: S.pop(q)
        EL = np.radians(np.linspace(-1.5, 14, 312)); AZ = np.radians(np.linspace(0, 9, 180)); o = np.zeros((312, 180, 3), F3); k_sky(o, EL, AZ, V.TT(), math.radians(k), CAM0[2] / 1000, km); S[('sky', k)] = o
    return S[('sky', k)]
# ---------------------------------------------------------------- повітря між нами й горами: імла, туман у долинах, тінь від гір
@nb.njit(fastmath=True, cache=True)
def shade(D, tn):
    o = D.copy(); n, m = D.shape
    for i in range(n):
        for j in range(m - 2, -1, -1): o[i, j] = max(D[i, j], o[i, j + 1] - 25.0 * tn)
    return o
import qfog as FG
@nb.njit(inline='always', fastmath=True)
def bil(M, x, y):
    a = min(max((x + 24000.0) / 25.0, 0.0), M.shape[0] - 1.01); b = min(max((y + 1000.0) / 25.0, 0.0), M.shape[1] - 1.01); i = int(a); j = int(b); u = a - i; v = b - j; return (M[i, j] * (1 - v) + M[i, j + 1] * v) * (1 - u) + (M[i + 1, j] * (1 - v) + M[i + 1, j + 1] * v) * u
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_air(out, f, r, u, k, W_, H_, dep, SH, t, c, mie, sunc, ambc, hz, fgk, cz=1403.0, ft=1130.0, fa=460.0):
    h, w = dep.shape; s = W_ / w
    for j in nb.prange(h):
        for i in range(w):
            X = ((i + .5) * s - W_ / 2) / k; Y = -((j + .5) * s - H_ / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); far = dep[j, i] * n; dx /= n; dy /= n; dz /= n; L = min(far, 44000.0); cs = dy * c[1] + dz * c[2]; g = .86; ph = .22 + .78 * (1 - g) ** 2 / (1 + g * g - 2 * g * cs) ** 1.2 * 1.0; g = .55; pf = .30 + .70 * ((1 - g) ** 2 / (1 + g * g - 2 * g * cs)) ** 1.2
            T0 = T1 = T2 = 1.0; a0 = a1 = a2 = 0.0; N = 84; p = 60.0; jt = FG.hs(i, j, 7)
            for m in range(N):
                q = 60.0 + (L - 60.0) * ((m + 1) / N) ** 1.35; sg = q - p; tt = p + sg * (.25 + .5 * jt); p = q
                if sg <= 0: break
                x = dx * tt; y = dy * tt; z = dz * tt; zz = z + (x * x + y * y) / 14646000.0 + cz; d = hz * math.exp(-max(0.0, zz - 700.0) / 900.0)
                fg = 0.0
                if fgk > 0 and zz < ft + .7 * fa:      # туман лежить у долинах, верх нерівний
                    nn = .55 * FG.vn(x / 900.0 + .010 * t, y / 1300.0, zz / 260.0) + .30 * FG.vn(x / 300.0 + .03 * t, y / 420.0, zz / 110.0 + 5) + .15 * FG.vn(x / 95.0 + .08 * t, y / 130.0, zz / 45.0); top = ft + fa * (nn - .30); fg = max(0.0, min(1.0, (top - zz) / 90.0)) * fgk
                sh = bil(SH, x, y); li = min(1.0, max(0.0, (z - sh + 25.0) / (50.0 + .004 * tt))); li = li * li * (3 - 2 * li)
                e = d * sg; ef = fg * sg; x0 = math.exp(-(e * .80 + ef)); x1 = math.exp(-(e * 1.05 + ef)); x2 = math.exp(-(e * 1.45 + ef)); w0 = e / (e + ef + 1e-12); PH = ph * w0 + pf * (1 - w0) * 1.0
                a0 += T0 * (1 - x0) * (sunc[0] * li * PH * mie + ambc[0]); a1 += T1 * (1 - x1) * (sunc[1] * li * PH * mie + ambc[1]); a2 += T2 * (1 - x2) * (sunc[2] * li * PH * mie + ambc[2]); T0 *= x0; T1 *= x1; T2 *= x2
            out[j, i, 0] = a0; out[j, i, 1] = a1; out[j, i, 2] = a2; out[j, i, 3] = T0; out[j, i, 4] = T1; out[j, i, 5] = T2
def lay(l):
    if ('l', l) not in S:
        for q in [q for q in S if isinstance(q, tuple) and q[0] == 'l' and abs(q[1] - l) > 1]: S.pop(q)
        a = rgba(os.path.join(K, 'still', f'{l}_sky.exr'))[0]; b = rgba(os.path.join(K, 'still', f'{l}_sun.exr'))[0]; d = next(v for n, v in chans(os.path.join(K, 'still', f'{l}_sky.exr')).items() if 'Depth' in n); S[('l', l)] = (np.nan_to_num(np.concatenate([a, b[..., :3]], -1)).astype(F3), np.minimum(np.nan_to_num(d, posinf=1e6), 1e6).astype(F3))
    return S[('l', l)]
def cam(p, fov, yaw=0.0): p, y = math.radians(p), math.radians(yaw); return E.cam_dir((0, 0, 0), np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)]), (0, 0, 1), fov)
def warp(l, c):
    """шар рівня l у камеру c (та сама точка — чисте перепроєктування)"""
    a, d = lay(l); h, w = d.shape; cl = cam(Z.pitch_at(LEV[l]), LEV[l] * 1.14); k = (h / 2) / math.tan(math.radians(LEV[l] * 1.14) / 2); yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; q = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; z = sum(q[i] * cl[1][i] for i in range(3)); mx = (w / 2 + k * sum(q[i] * cl[2][i] for i in range(3)) / z - .5).astype(F3); my = (h / 2 - k * sum(q[i] * cl[3][i] for i in range(3)) / z - .5).astype(F3)
    r = k / c[4]; it = cv2.INTER_CUBIC if r < 1.05 else cv2.INTER_LINEAR; A = a if r < 1.25 else None
    if A is None:      # зменшення — спершу згладити
        key = ('b', l, round(r * 4)); 
        if key not in S: S[key] = cv2.merge([cv2.GaussianBlur(a[..., i], (0, 0), .42 * r) for i in range(7)])
        A = S[key]
    o = cv2.merge([cv2.remap(A[..., i].copy(), mx, my, it, borderMode=cv2.BORDER_REPLICATE) for i in range(7)]); return o, cv2.remap(d, mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
# ---------------------------------------------------------------- рух
T_HOLD, T_END = 1.35, 5.1
def fov_at(t):
    u = max(0.0, min(1.0, (t - T_HOLD) / (T_END - T_HOLD))); v = u * u * (3 - 2 * u) * .55 + ease(u) * .45; return math.exp(math.log(1.05) + math.log(LEV[-1] / 1.05) * v) * (1 + .018 * min(t, 6.5))
def sun_el(t): return Z.peak_el() + .150 - .020 * t
def dens_plume(t, X, Y, seed=0):
    """снігова курява: X — метри вздовж вітру, Y — метри над гребенем"""
    v = 17.0; q = 0; a = .5
    for o, (sx, sy) in enumerate(((90, 26), (38, 11), (15, 5), (6, 2.4))): q = q + a * Z.fbm((X - v * t * (1 + .1 * o)) / sx + 40 * seed + 7 * o, Y / sy + .35 * t + 3 * o, 3, 90 + o); a *= .6
    return q / 1.0
def people(t, c, h=1.0):
    """маленькі постаті на вершині та прапор — силуетом, із чотириразовим згладжуванням"""
    s = Z.summit(); px = c[4] / math.hypot(s[1], s[0])      # пікселів на метр
    if px < .9: return None
    x0, y0 = [float(v[0]) for v in E.project(c, np.array(s))[:2]]; q = 6; R = (int(x0) - 260, int(y0) - 170, 520, 230); m = np.zeros((R[3] * q, R[2] * q, 3), np.uint8); al = np.zeros((R[3] * q, R[2] * q), np.uint8); P = lambda x, z: (int(round((x0 + x * px - R[0]) * q)), int(round((y0 - z * px - R[1]) * q)))
    gr = lambda x: float(Z.terr(np.array([s[0] + x]), np.array([s[1]]), 9)[0]) - s[2]
    def ln(a, b, wd): cv2.line(al, P(*a), P(*b), 255, max(1, int(round(wd * px * q))), cv2.LINE_AA)
    def man(x, ht, arms, ph, st=.0):
        g = gr(x) - .12; sw = .03 * math.sin(t * 1.7 + ph); hip, sh, hd = g + ht * .50, g + ht * .82, g + ht * .935; ln((x - .13, g), (x - .05 + sw * .3, hip), .17); ln((x + .15, g), (x + .05 + sw * .3, hip), .17); ln((x + sw * .3, hip), (x + sw, sh - .06), .42); ln((x - .14 + sw, sh - .05), (x + .14 + sw, sh - .05), .20); cv2.circle(al, P(x + sw * 1.2, hd), int(.125 * ht / 1.75 * px * q) + 1, 255, -1, cv2.LINE_AA)
        for sd, (ea, eh) in zip((-1, 1), arms): el = (x + sd * .30 + sw, sh + eh * .24); ln((x + sd * .20 + sw, sh - .06), el, .12); ln(el, (x + sd * (.30 + ea) + sw, sh + eh * .58 + .03 * math.sin(t * 2.6 + ph + sd)), .10)
    man(-6.2, 1.78, ((.05, -1.0), (.08, -.9)), 0); man(-5.2, 1.66, ((.02, -.9), (.10, -1.0)), 1.3); man(-.9, 1.82, ((.16, 1.15), (.18, 1.2)), 2.2); man(2.3, 1.70, ((.05, -1.0), (.04, -.9)), 3.9); man(3.15, 1.25, ((.04, -.9), (.10, 1.0)), 5.0)
    g = gr(6.4); ln((6.4, g - .2), (6.4, g + 6.0), .10); n = 26; u = np.linspace(0, 1, n); wv = .30 * u ** .8 * np.sin(u * 7.5 - t * 7.0) + .12 * u * np.sin(u * 15 - t * 11); X = 6.4 + 3.3 * u * (1 - .04 * np.cos(t * 5)); 
    for k, col in ((0, (.02, .10, .46)), (1, (1.0, .56, .03))):
        a_ = np.array([P(X[i], g + 5.95 - 1.05 * k + wv[i] * .8 - .22 * u[i]) for i in range(n)]); b_ = np.array([P(X[i], g + 5.95 - 1.05 * (k + 1) + wv[i] * .8 - .22 * u[i]) for i in range(n)]); po = np.concatenate([a_, b_[::-1]]).reshape(-1, 1, 2); cv2.fillPoly(al, [po], 235, cv2.LINE_AA); cv2.fillPoly(m, [po], tuple(int(255 * v) for v in col), cv2.LINE_AA)
    f = lambda z: cv2.resize(z, (R[2], R[3]), interpolation=cv2.INTER_AREA).astype(F3) / 255; return R, f(al), f(m)
def frame(t, dbg=None):
    fv = fov_at(t); pt = Z.pitch_at(min(fv, LEV[-1])); c = cam(pt, fv); L = 0
    while L < len(LEV) - 1 and LEV[L] * 1.02 < fv: L += 1
    a, d = warp(L, c); lo = LEV[L - 1] if L else 0
    if L and fv < lo * 1.22:      # м'який перехід між рівнями
        b, db = warp(L - 1, c); w = float(sst(1.22, 1.05, fv / lo)); yy, xx = np.mgrid[:H, :W]; e = np.clip(np.minimum(np.minimum(xx, W - xx) / (W * .5), np.minimum(yy, H - yy) / (H * .5)) * 3.0 - .35 + w, 0, 1)[..., None].astype(F3) * w; a = a * (1 - e) + b * e; d = np.where(e[..., 0] > .5, db, d)
    es = sun_el(t); sd = np.array([0, math.cos(math.radians(es)), math.sin(math.radians(es))]); al = np.clip(a[..., 3:4], 0, 1); yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; q = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; n = np.sqrt(sum(v * v for v in q)); elp = np.degrees(np.arcsin(q[2] / n)); azp = np.degrees(np.arctan2(q[0], q[1]))
    tb = sky_tab(round(es, 2)); sk = cv2.remap(tb, (np.abs(azp) / 9 * 179).astype(F3), ((elp + 1.5) / 15.5 * 311).astype(F3), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * 3.4 * F3((1.0, .86, .74))
    ex = float(np.interp(math.log(fv), (math.log(1.05), math.log(4), math.log(15)), (.50, .85, 1.75))); an = np.sqrt(azp ** 2 + ((elp - es) * .85) ** 2); lm = sk @ F3((.30, .58, .12)); up_ = np.clip((elp - .8) / 11, 0, 1); pal = palette      # колір — як на знімках ясного зимового заходу
    sk = lm[..., None] * pal(an, ((0, .5, 1.6, 4.0, 7.5, 11.5), (1.38, 1.36, 1.32, 1.22, .98, .72), (.56, .52, .48, .60, .82, .96), (.13, .11, .13, .34, .86, 1.50))); sk = sk * float(np.interp(math.log(fv), (0, math.log(15)), (.88, 1.42))) * (1 + .55 * float(sst(4, 15, fv)) * np.clip((an - 3) / 8, 0, 1))[..., None]
    # диск: сплюснутий заломленням, темніший до краю, тремтить у теплому повітрі
    r0 = .2666; px = c[4] * math.pi / 180; g = max(0.0, 1 - fv / 6); wb = (np.interp(yy[:, 0], np.arange(-60, H + 60, 9), cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, ((H + 120) // 9 + 1, 400)).astype(F3), (0, 0), 1.6)[:, int(t * 26) % 380][:len(np.arange(-60, H + 60, 9))]))[:, None] * 2.4 * g / px; de = (elp - es) / .955; da = azp + wb; rr = np.sqrt(da * da + de * de) / r0; ed = 1.3 / (r0 * px); dk = np.clip((1 - rr) / ed + .5, 0, 1); mu = np.sqrt(np.clip(1 - np.minimum(rr, 1) ** 2, 0, 1)); T = np.array([V.lut(V.TT(), CAM0[2] / 1000, math.sin(math.radians(es + v))) for v in (-.27, .27)], F3); v = np.clip((de / r0 + 1) / 2, 0, 1)[..., None]; colr = T[0] * (1 - v) + T[1] * v; colr = colr / colr[..., :1]; q_ = (mu ** .75)[..., None] * (.30 + .70 * v); disc = dk[..., None] * (F3((1, .36, .07)) * (1 - q_) + F3((1, .80, .40)) * q_) * (.62 + 1.55 * mu[..., None] ** .7 * (.45 + .55 * v))
    # тонкі смуги хмар біля обрію
    bn = Z.fbm(azp * 1.1 + .012 * t + 3, elp * 21.0 + 1.2 * np.sin(azp * 1.3), 5, 31); bd = sst(.56, .80, bn) * sst(1.2, 1.6, elp) * sst(5.5, 2.7, elp) * .85; sk = sk * (1 - .38 * bd[..., None]) + (bd * .10)[..., None] * F3((1, .42, .15)); img = sk + disc * (1 - F3((.55, .72, .85)) * bd[..., None])
    if fv < 9: # курява за вершиною й над гребенем
        dy_ = 19676.0; mpp = dy_ / c[4]; top = np.argmax(al[..., 0] > .5, 0).astype(F3); top = cv2.GaussianBlur(top[None], (0, 0), max(1.0, 3 / mpp * .3))[0]; hgt = (top[None] - yy) * mpp; XX = (xx - W / 2) * mpp; pl = dens_plume(t, XX, hgt - .10 * XX); crest = .35 + .65 * Z.fbm(XX[0] / 60 - .10 * t, np.zeros(W) + .3 * t, 3, 44); den = np.clip((pl - .44) * 3.6, 0, 1) * np.exp(-np.maximum(hgt, 0) / (9 + 26 * crest[None] ** 2)) * sst(-14, 1, hgt) * crest[None] * float(sst(9, 5, fv)); pd = den[..., None]
    else: pd = None
    amb = F3((.085, .112, .180)) * ex; snl = F3((1.0, .50, .17)) * 1.5; body = a[..., :3] * amb + np.maximum(a[..., 4:7], 0) * snl; rim = np.clip(cv2.GaussianBlur(1 - al[..., 0], (0, 0), max(1.2, 1.6 * c[4] / 105000)) * 2, 0, 1) * np.exp(-np.maximum(rr * r0 - .20, 0) / .5) * al[..., 0]; body = body + rim[..., None] * F3((1.0, .50, .18)) * .55; img = img * (1 - al) + body
    if pd is not None: gl = np.exp(-(np.maximum(rr * r0 - .05, 0) / .42) ** 1.2)[..., None]; img = img * (1 - pd * F3((.42, .52, .66))) + pd * (F3((1.0, .60, .24)) * (.10 + 1.15 * gl) + F3((.04, .045, .06)))
    pe = people(t, c)
    if pe is not None: R, ma, mc = pe; y0, y1, x0, x1 = max(0, R[1]), min(H, R[1] + R[3]), max(0, R[0]), min(W, R[0] + R[2]); w = ma[y0 - R[1]:y1 - R[1], x0 - R[0]:x1 - R[0], None] * (1 - al[y0:y1, x0:x1] * .0); fl = mc[y0 - R[1]:y1 - R[1], x0 - R[0]:x1 - R[0]]; dkb = 1 - np.clip(fl.max(-1, keepdims=True) * 4, 0, 1); img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - w) + w * (F3((.035, .026, .030)) * dkb + fl * .85)
    # повітря
    if 'D' not in S: x = np.arange(-24000, 24001, 25.)[:, None]; y = np.arange(-1000, 46001, 25.)[None]; Z.DEM_(); S['D'] = (Z.M['z'] - (x * x + y * y) / 14646000.0 - CAM0[2]).astype(np.float64)
    SH = shade(S['D'], math.tan(math.radians(es + .10))); h2, w2 = H // 2, W // 2; dd = cv2.resize(np.where(al[..., 0] > .5, d, 1e6).astype(F3), (w2, h2), interpolation=cv2.INTER_NEAREST).astype(np.float64); o = np.zeros((h2, w2, 6), F3); k_air(o, *[np.ascontiguousarray(np.asarray(v_, float)) for v_ in c[1:4]], float(c[4]), W, H, dd, SH, t * 6.0, sd, .50, np.array([1.0, .47, .15]) * 1.55, np.array([.040, .052, .080]) * ex, 3.2e-5, 1.1e-3, 1403.0, 1130.0, 460.0)
    # межі гір: імлу беремо зі «своєї» глибини
    m2 = (dd < 9e5).astype(F3)[..., None]; bl_ = lambda z: cv2.GaussianBlur(z, (0, 0), 1.2); wm = bl_(m2)[..., None] if bl_(m2).ndim == 2 else bl_(m2); up = lambda z: cv2.resize(z, (W, H), interpolation=cv2.INTER_LINEAR); on = cv2.merge([bl_(o[..., i] * m2[..., 0]) for i in range(6)]) / np.maximum(wm, 1e-3); of = cv2.merge([bl_(o[..., i] * (1 - m2[..., 0])) for i in range(6)]) / np.maximum(1 - wm, 1e-3); O = up(on) * al + up(of) * (1 - al); sky_w = 1 - al * 1.0; img = img * (O[..., 3:] * al + (1 - al)) + O[..., :3] * al * float(np.interp(math.log(fv), (0, math.log(4), math.log(15)), (.42, .75, 1.25))) + O[..., :3] * sky_w * .06
    gw = .055 / (1 + (rr * r0 / (.10 + .012 * fv)) ** 2.0); img += gw[..., None] * F3((1, .56, .20)) * (.6 if fv < 3 else 1.0)
    return E.post(img, seed=int(t * 30), expo=1.0, bloom=.34, thr=.95, sat=1.06, vig=.26, grain=.006)
if __name__ == '__main__':
    a = []
    for t in map(float, sys.argv[2:]): i = E.to_u8(frame(t))[..., ::-1]; cv2.imwrite(sys.argv[1].replace('.jpg', f'_{t:.1f}.jpg'), i, [1, 93]); a.append(cv2.resize(i, None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1], np.hstack(a), [1, 92])

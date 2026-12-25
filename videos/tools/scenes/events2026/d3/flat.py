# Сцени без Blender: затемнення над морем (Іспанія), Венера з Юпітером, повня над Карпатами. Викликаються з comp.py.
import os, sys, math, ast, numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'year2026'))
import eng as E, cams as K, astronomy as A
from eng import W, H, sm, ramp, nrm
PH = os.path.join(HERE, '..', 'photos'); TX = os.path.join(HERE, '../../../../../planetarium/textures'); WK = os.path.join(HERE, '..', '..', '..', 'work', 'events2026')
def lin(p, g=2.2): return np.ascontiguousarray((cv2.imread(p)[..., ::-1].astype(np.float32) / 255) ** g)
_ = {}
# ================================================================ море: 12 серпня, Сонце 3,4° над обрієм (кути справжні)
SALT = 3.55
@nb.njit(inline='always', fastmath=True)
def isl(az):
    """силует скелястого острова (кут висоти, градуси)"""
    x = (az - 2.25) / 1.75
    if x < -1.15 or x > 1.6: return 0.0
    a = max(0.0, 1 - abs(x) ** 1.25) * 1.75 if x < 0 else max(0.0, 1 - (x / 1.45) ** 1.6) * 1.75
    a *= .80 + .38 * E.fbm2(x * 3.1 + 4.0, 1.7, 5); a += .28 * max(0.0, 1 - abs(x - .78) / .30); c = E.vn2(x * 26, 3.0) * .05 + E.vn2(x * 70, 9.0) * .022
    return max(0.0, a + (c if a > .06 else 0.0) - .02)
@nb.njit(inline='always', fastmath=True)
def sea_sky(az, al, d, day):
    """колір неба (градуси від Сонця по азимуту, висота над обрієм); d 0…1 — темрява затемнення"""
    h = max(al, 0.0); q = math.sqrt(az * az + (al - SALT) ** 2)
    e = math.exp(-h / 3.2); e2 = math.exp(-h / 9.0); gl = math.exp(-q / 2.3); g2 = math.exp(-q / 7.0)
    r = day * (.30 * e2 + 1.05 * e + 1.5 * gl + .55 * g2) ; g = day * (.26 + .20 * e2 + .42 * e + .85 * gl + .26 * g2); b = day * (.46 + .06 * e2 + .02 * e + .34 * gl + .10 * g2)
    k = d; w = math.exp(-h / 1.15); w2 = math.exp(-h / 3.6)
    r += k * (.0032 + .30 * w + .050 * w2); g += k * (.0058 + .118 * w + .030 * w2); b += k * (.021 + .030 * w + .034 * w2)
    return r, g, b
@nb.njit(inline='always', fastmath=True)
def sea_bg(az, al, d, day):
    t = isl(az)
    if al < t:
        x = E.fbm2(az * 9.0 + al * 3.0, al * 14.0, 5); f = al / max(t, .05); hz = .055 + .03 * (1 - f)
        r, g, b = sea_sky(az, al * .4, d, day); s = .012 + .05 * max(0.0, x - .45) * (1.2 - .4 * f)
        r = r * hz + day * s * 1.6 + d * .0012; g = g * hz + day * s * 1.05 + d * .0016; b = b * hz + day * s * .8 + d * .0040
        if d > .3 and al < .10:        # вогники біля води
            c = E.hsh(math.floor(az * 42.0), 7.0)
            if c > .86: ax = (az * 42.0) - math.floor(az * 42.0) - .5; ay = (al - .045) * 42.0; w = math.exp(-(ax * ax + ay * ay) * 16) * (d - .3) * 2.2; r += w * 1.3; g += w * .72; b += w * .28
        return r, g, b
    return sea_sky(az, al, d, day)
@nb.njit(parallel=True, fastmath=True)
def k_sea(out, fov, cy, caz, d, day, t, sun, cor):
    Hh, Ww = out.shape[0], out.shape[1]; pd = fov / Hh; hc = 26.0
    for j in nb.prange(Hh):
        for i in range(Ww):
            r_ = g_ = b_ = 0.0; NS = 2 if cy - (j + .5 - Hh / 2) * pd > .02 else 6
            for q in range(NS):
                az = caz + (i + (q % 2) * .5 + .25 - Ww / 2) * pd; al = cy - (j + (q + .5) / NS - Hh / 2) * pd
                if al > 0: r, g, b = sea_bg(az, al, d, day)
                else:
                    de = max(-al, .03) * .0174533; D = hc / de; X = D * az * .0174533; fz = D * D / hc * pd * .0174533          # розмір пікселя вздовж променя
                    sz = 0.0; sx = 0.0; un = 0.0
                    for n in range(6):
                        L = (46.0, 23.0, 11.0, 5.2, 2.4, 1.1)[n]; a = (.030, .034, .042, .050, .055, .055)[n]; v = math.sqrt(1.56 * L) / L; w = math.exp(-(fz * .5 / L) ** 2)
                        un += a * a * (1 - w * w) * .5
                        if w > .02: sz += w * a * 2.0 * (E.vn2(X / L * .8 + n * 7.0 + t * .1 * v, D / L * 1.5 + t * v * 1.4 + n * 3.0) - .5); sx += w * a * 2.0 * (E.vn2(X / L * 1.3 + 31.0 * n - t * .3 * v, D / L * 1.1 + t * v) - .5)
                    sg = math.sqrt(un) + .012; u1 = (E.hsh(i * 1.31 + q * 17.7, j * .77 + math.floor(t * 12.0) * 3.1) - .5) * 2.2
                    re = de + 2 * abs(sz + u1 * sg * .9) ; F = .02 + .98 * (1 - min(1.0, math.sin(de + abs(sz) * .7))) ** 5
                    r, g, b = sea_bg(az + sx * 40.0, re * 57.3, d, day); r = r * F + .004 * day; g = g * F + (.018 * day + .0008 * d); b = b * F + (.030 * day + .0022 * d)
                    sa = SALT * .0174533; tz = (sa - de) * .5 - sz; tx = az * .0174533 / (sa + de) * .5 * 1.0 - sx; s2 = sg * sg + .0011; gl = math.exp(-(tz * tz) / (2 * s2 * 2.0) - (tx * tx) / (2 * s2 * 1.6)); sp = .35 + 1.9 * E.vn2(X / 1.4 + t * 1.3, D / max(1.2, fz * 1.4) + t * 3.0) ** 3
                    r += gl * sp * (sun * 1.0 + cor * .050); g += gl * sp * (sun * .66 + cor * .046); b += gl * sp * (sun * .34 + cor * .048)
                r_ += r; g_ += g; b_ += b
            out[j, i, 0] = r_ / NS; out[j, i, 1] = g_ / NS; out[j, i, 2] = b_ / NS
def sea(f):
    t = f / K.FPS; tot = 46.95; d = sm((t - 45.9) / 1.15); day = (1 - sm((t - 45.4) / 1.5)) ** 1.6 * .46 + .0012; z = sm((t - 47.75) / 1.75)
    fov = 13.0 * (1.545 / 13.0) ** z; cy = (2.35 * (1 - z ** .55) + SALT * z ** .55) if z > 0 else 2.35; img = np.zeros((H, W, 3), np.float32); s = max(0.0, 1 - sm((t - 45.0) / 1.95)); k_sea(img, fov, cy, .0, d, day, t, 9.0 * s ** 1.2 + .02, sm((t - tot) / .4))
    x, y = W / 2, H / 2 - (SALT - cy) * H / fov; r = .267 * H / fov
    if 'cor' not in _: a = lin(os.path.join(PH, '06_corona_spain.jpg')); _['cbg'] = np.median(a[:40].reshape(-1, 3), 0); _['cor'] = a
    k = sm((t - tot + .12) / .35)
    if k > 0:
        q = r / 270.0; M = np.float32([[q, 0, x - 962 * q], [0, q, y - 967 * q]]); c = cv2.warpAffine(_['cor'], M, (W, H), flags=cv2.INTER_AREA if q < .5 else cv2.INTER_CUBIC, borderValue=tuple(map(float, _['cbg'])))
        yy, xx = np.mgrid[:H, :W].astype(np.float32); m = np.hypot(xx - x, yy - y) / r; disc = np.clip((1.0 - m) * r + .5, 0, 1)[..., None]; add = np.clip(c - _['cbg'], 0, None) * np.clip((3.45 - m) / .5, 0, 1)[..., None]
        img = img * (1 - disc * k * .985) + add * k * (2.0 - .55 * z)
    if s > .002 or abs(t - tot) < .3:    # Сонце: яскравий серпик, потім «діамант»
        g = np.zeros_like(img); dm = math.exp(-((t - tot + .02) / .13) ** 2); a = 2.3; E.sun_glare(g, x + math.cos(a) * r * .9 * (1 - s), y - math.sin(a) * r * .9 * (1 - s), r * (.92 * s ** .5) + 1.0, gain=1.5 * s + 2.4 * dm, disc=26 * s + 30 * dm, size=.9 * s + .7 * dm + .05, rays=1.3); img += g
    return img, dict(expo=1.0, bloom=.40, thr=.95, sat=1.10, vig=.18)
# ================================================================ Венера й Юпітер: зблизька, а тоді — дві зорі вечірнього неба (точно на місці фото)
END = dict(V=(378.2, 419.0), J=(673.7, 1499.4))
def planets(f):
    t = f / K.FPS; sys.modules.get('render'); import importlib.util
    if 'R' not in _:
        sp = importlib.util.spec_from_file_location('r26', os.path.join(HERE, '..', '..', 'year2026', 'render.py')); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); _['R'] = m
        v = lin(os.path.join(TX, 'venus_atmosphere.jpg'), 1.0); l = v.mean(2, keepdims=True); l2 = np.clip((l - l.mean()) * 1.5 + .80, .25, 1.05); m._X['venusc'] = np.ascontiguousarray((l2 * np.float32((1.0, .93, .78))) ** 1.7); m._X['flat'] = np.ascontiguousarray(np.tile(np.float32([0, 0, 1]), (4, 4, 1)))
    R = _['R']; img = np.zeros((H, W, 3), np.float32); c0 = E.cam_dir((0, 0, 0), (0, 1, 0), (0, 0, 1), 24.0); tw = sm((t - 41.6) / 1.5)
    E.sky(img, (c0[0], K.rotz(1.2 + .012 * (t - 38)) @ c0[1], K.rotz(1.2 + .012 * (t - 38)) @ c0[2], c0[3], c0[4]), gain=.45 * (1 - tw))
    u = .10 * sm((t - 38.0) / 3.0) + .90 * sm((t - 40.3) / 2.75) ** 1.1; b = lambda a, z: a * (z / a) ** u
    def P(p0, p1, r0, r1, name, sun, spin, gain, tilt=0.0):
        r = b(r0, r1); w = 1 - (r - r1) / (r0 - r1); x = p0[0] + (p1[0] - p0[0]) * w; y = p0[1] + (p1[1] - p0[1]) * w; Dz = 100.0; k = c0[4]; Rr = r * Dz / k; C = np.array([(x - W / 2) * Dz / k, Dz, -(y - H / 2) * Dz / k]); n = nrm(C); Rr = Rr * float(np.linalg.norm(C)) / Dz * .999
        cc = c0; q = K.roty(tilt); cx = tuple(q @ np.asarray(v) for v in cc[:4]) + (cc[4],); R.ball(img, cx, q @ C, Rr, q @ nrm(sun), name, gain, spin); return x, y, r
    if u < .995:
        vx, vy, vr = P((250, 420), END['V'], 640, 4.2, 'venusc', (-.80, -.45, .30), .05 * t, 1.25, .1)
        jx, jy, jr = P((820, 1420), END['J'], 250, 3.0, 'jupiter', (-.62, -.70, .22), .16 * t, 1.35, -.05)
        for q, (n, a, rr) in enumerate((('io', 2.8, .026), ('europa', 4.5, .022), ('ganymede', 7.2, .037), ('callisto', 12.6, .034))):
            ph = (.5, 2.5, -.35, 2.95)[q] + t * (.10, .06, .035, .02)[q]; x, y = jx + math.cos(ph) * a * jr * .62, jy - math.sin(ph) * a * jr * .10
            if jr * rr > 1.2: P((x, y), (x, y), jr * rr * 1.5, jr * rr * 1.5 - 1e-3, n, (-.62, -.70, .22), 1.0, 1.4)
            else: E.points(img, [x], [y], .8, (.7, .65, .55))
        if vr > 12:     # тонка атмосфера Венери
            yy, xx = np.mgrid[:H, :W].astype(np.float32); d = np.hypot(xx - vx, yy - vy) / vr; l = np.clip(-(xx - vx) / vr * .80 / d + (vy - yy) / vr * .3 / d + .25, 0, 1); img += (np.exp(-np.maximum(d - 1, 0) / .012) * (d > .995) * l * .55)[..., None] * np.float32((1.0, .92, .74))
    else: vx, vy = END['V']; jx, jy = END['J']; vr = jr = 4
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; xx = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    img = img * (1 - .0 * tw) + tw * (np.float32((.022, .080, .170)) * (1 - xx) + np.float32((.060, .070, .150)) * xx)
    p = sm((u - .80) / .2)
    if p > 0:
        for x, y, s, cl in ((vx, vy, 1.0, (1, .96, .88)), (jx, jy, .55, (1, .92, .80))): g = np.zeros_like(img); E.sun_glare(g, x, y, 2.6 * s, gain=.42 * s * p, disc=5 * p, size=.16, rays=.5, col=cl); img += g
    return img, dict(expo=1.0, bloom=.4, thr=.9, sat=1.06)
# ================================================================ повня 24 грудня: сходить за карпатським хребтом (телеоб'єктив, кути справжні)
def land():
    src = open(os.path.join(HERE, '..', '..', 'firststar', 'land.py')).read(); tr = ast.parse(src); from PIL import Image, ImageDraw
    ns = dict(np=np, math=math, Image=Image, ImageDraw=ImageDraw); exec(compile(ast.Module([n for n in tr.body if isinstance(n, ast.FunctionDef) and n.name == 'spruce_sprite'], []), 'land', 'exec'), ns)
    rng = np.random.default_rng(8); sp = [ns['spruce_sprite'](s, 900) for s in range(6)]; LH, LW = 1500, 1500; x = np.arange(LW)
    def ridge(b, a, s): return b + a * sum(np.interp(x, np.linspace(0, LW, n), np.random.default_rng(s + n).normal(0, 1, n)) / n ** .9 for n in (4, 9, 20, 47)) 
    L = []
    for q, (base, amp, n, hs, sd) in enumerate(((560, 90, 150, (70, 130), 3), (690, 75, 60, (170, 300), 11), (930, 60, 16, (380, 620), 23))):
        y = ridge(base, amp, sd); A_ = np.zeros((LH, LW), np.float32); S_ = np.zeros_like(A_); yy = np.arange(LH)[:, None]; g = np.clip(yy - y[None], 0, 1).astype(np.float32); 
        dr = cv2.resize(cv2.GaussianBlur(rng.normal(0, 1, (LH // 3, LW // 24)).astype(np.float32), (0, 0), 2.0), (LW, LH), interpolation=cv2.INTER_CUBIC); dr /= dr.std(); fin = cv2.GaussianBlur(rng.normal(0, 1, (LH, LW)).astype(np.float32), (0, 0), 1.0)
        A_ = g.copy(); S_ = g * (.60 + .035 * dr + .05 * fin + .30 * np.exp(-np.clip(yy - y[None], 0, None) / 34.0)); Sh = np.zeros_like(A_)
        xs = np.sort(rng.uniform(-40, LW + 40, n)) if q < 2 else np.concatenate([rng.uniform(-60, 330, 7), rng.uniform(1120, LW + 40, 8)])
        T_ = []
        for cx in rng.permutation(xs):
            if q == 1 and 690 < cx < 1010: continue
            h = rng.uniform(*hs); a, s = sp[rng.integers(6)]; hh, ww = int(h), int(h * a.shape[1] / a.shape[0]); a2 = cv2.resize(a, (ww, hh), interpolation=cv2.INTER_AREA); s2 = cv2.resize(s, (ww, hh), interpolation=cv2.INTER_AREA)
            x0 = int(cx - ww / 2); y0 = int(np.interp(np.clip(cx, 0, LW - 1), x, y) + 8 - hh); xa, xb = max(0, x0), min(LW, x0 + ww); ya, yb = max(0, y0), min(LH, y0 + hh)
            if xb <= xa or yb <= ya: continue
            fl = cv2.resize(a2[::-1], (ww, int(hh * 1.5))); by = y0 + hh - 8; kx = (cx - 850) / 900.0; Ms = np.float32([[1, kx, x0], [0, 1, by]]); sh_ = cv2.warpAffine(fl, Ms, (LW, LH)); Sh = np.maximum(Sh, sh_)      # тінь від Місяця — до нас
            aa = a2[ya - y0:yb - y0, xa - x0:xb - x0]; ss = s2[ya - y0:yb - y0, xa - x0:xb - x0]; A_[ya:yb, xa:xb] = np.maximum(A_[ya:yb, xa:xb], aa); T_.append((ya, yb, xa, xb, aa, ss))
        Sh = cv2.GaussianBlur(Sh, (0, 0), 2.2 + q); S_ = S_ * (1 - .62 * np.clip(Sh, 0, 1))
        for ya, yb, xa, xb, aa, ss in T_: S_[ya:yb, xa:xb] = S_[ya:yb, xa:xb] * (1 - aa) + ss * .55
        L.append((A_, S_, y))
    return L
MR, MC = 444.0, (540.0, 962.0)
def moonrise(f):
    t = f / K.FPS; img = np.zeros((H, W, 3), np.float32); u = sm((t - 61.0) / 3.7); my = 1690 - (1690 - MC[1]) * u; dy = 110 * u       # камера йде вгору за Місяцем
    if 'mt' not in _: _['mt'] = lin(os.path.join(WK, '..', 'moon', 'color8k.png'), 1.5); _['land'] = land(); c = cv2.imread(os.path.join(WK, 'church.png'), cv2.IMREAD_UNCHANGED); _['ch'] = c[..., [2, 1, 0, 3]].astype(np.float32) / (65535 if c.dtype == np.uint16 else 255); ry = np.linspace(0, 1, c.shape[0])[:, None]; _['ch'][..., 3] *= np.clip((.925 - ry) / .075, 0, 1)
    yy, xx = np.mgrid[:H, :W].astype(np.float32); hz = np.clip((yy - dy) / H, -.3, 1.2)
    img += (np.float32((.006, .013, .040)) * (1 - hz[..., None]) + np.float32((.026, .040, .088)) * hz[..., None]); rng = np.random.default_rng(4); n = 420
    E.points(img, rng.uniform(0, W, n), rng.uniform(-500, 1500, n) + dy, rng.uniform(.6, 1.1, n), rng.uniform(.03, .5, n)[:, None] ** 2 * np.float32((1, .98, .95)))
    dx = (xx + .5 - MC[0]) / MR; dv = -(yy + .5 - my) / MR; q = np.hypot(dx, dv); img += (.16 * np.exp(-np.maximum(q - 1, 0) / .16) + .055 * np.exp(-np.maximum(q - 1, 0) / .7))[..., None] * np.float32((1.0, .80, .56))
    z = np.sqrt(np.clip(1 - q * q, 0, 1)); a = math.radians(78); X = dx * math.cos(a) + dv * math.sin(a); Y = -dx * math.sin(a) + dv * math.cos(a)      # північ Місяця повернута, як на фото
    lb, la = math.radians(-1.5), math.radians(2.0); Y2 = Y * math.cos(la) + z * math.sin(la); Z2 = z * math.cos(la) - Y * math.sin(la); lat = np.arcsin(np.clip(Y2, -1, 1)); lon = np.arctan2(X, Z2) + lb; T = _['mt']; th, tw = T.shape[:2]
    mm = cv2.remap(T, ((lon / (2 * pi) + .5) * tw).astype(np.float32), ((.5 - lat / pi) * th).astype(np.float32), cv2.INTER_AREA); e = np.clip((1 - q) * MR + .5, 0, 1)[..., None]; low = np.clip((yy - dy - 700) / 1000, 0, 1)[..., None] * (1 - u) + .12 * (1 - u); col = np.float32((1.0, .98, .94)) * (1 - low) + np.float32((1.0, .66, .34)) * low
    img = img * (1 - e) + mm * e * col * 1.62 * (.80 + .20 * z[..., None])
    base = 640 + dy
    for k, ((A_, S_, _y), par, cs, sn) in enumerate(zip(_['land'], (.92, 1.0, 1.16), ((.030, .040, .070), (.014, .020, .038), (.006, .009, .018)), ((.105, .150, .265), (.080, .122, .235), (.040, .064, .135)))):
        oy = base + (0, 20, -60)[k] + (par - 1) * 900 * (u - .3); ox = -210 + (par - 1) * -160 * (u - .5); M = np.float32([[1, 0, ox], [0, 1, oy]]); a_ = cv2.warpAffine(A_, M, (W, H), borderMode=cv2.BORDER_CONSTANT, flags=cv2.INTER_LINEAR); s_ = cv2.warpAffine(S_, M, (W, H), flags=cv2.INTER_LINEAR); bot = np.clip(yy - (oy + 1495), 0, 1); a_ = np.maximum(a_, bot)
        if k == 1 and _['ch'] is not None:
            c = _['ch']; hh = 500; ww = int(hh * c.shape[1] / c.shape[0]); c2 = cv2.resize(c, (ww, hh), interpolation=cv2.INTER_AREA); cx = 640 + ox * 0 + (par - 1) * 0; M2 = np.float32([[1, 0, 560 - ww / 2 + 80], [0, 1, oy + float(np.interp(850, np.arange(1500), _y)) + 62 - hh]]); ch = cv2.warpAffine(c2, M2, (W, H)); al = ch[..., 3:]; img = img * (1 - al) + (ch[..., :3] ** 2.2) * al * np.float32((1.0, 1.0, 1.0))
        rim = np.clip(a_ - cv2.warpAffine(a_, np.float32([[1, 0, 0], [0, 1, 2.2]]), (W, H)), 0, 1) * np.exp(-((xx - MC[0]) / 560) ** 2); img = img * (1 - a_[..., None]) + a_[..., None] * (np.float32(cs) + s_[..., None] * np.float32(sn)) + rim[..., None] * np.float32((.42, .36, .30)) * (.22, .30, .12)[k]
    r2 = np.random.default_rng(21); n = 260; dpt = r2.uniform(.35, 2.2, n) ; X_ = (r2.uniform(0, W * 1.3, n) + (t - 61) * 26 * dpt + 14 * np.sin(t * 1.3 + r2.uniform(0, 6, n))) % (W * 1.3) - 100; Y_ = (r2.uniform(0, H * 1.2, n) + (t - 61) * 95 * dpt + dy * .6) % (H * 1.2) - 80; near = np.exp(-(np.hypot(X_ - MC[0], Y_ - my) / 700) ** 2)
    E.points(img, X_, Y_, 1.0 + 1.5 * dpt, ((.05 + .16 * near) / dpt)[:, None] * np.float32((1, .95, .9)))
    return img, dict(expo=1.0, bloom=.42, thr=.80, sat=1.06, vig=.2)
from math import pi

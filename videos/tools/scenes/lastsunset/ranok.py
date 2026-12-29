# Остання сцена: перший схід 2027-го з вершини Говерли — море туману, хребет до Піпа Івана, прапор. Складання шарів Blender + небо, туман, повітря
import os, sys, math, numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import zakhid as ZK, dcam as D, evening as V, qfog as FG
from zakhid import E, W, H, F3, K, sst, rgba, chans, bil
S = {}; ELS = (-.6, .5, 1.8)
@nb.njit(inline='always', fastmath=True)
def fden(x, y, z, t, o):
    """море туману: верх ~1500 м, хвилі й клуби пливуть"""
    X = x + 14.0 * t; Y = y - 6.0 * t; b = FG.vn(X / 2600 + 3, Y / 3400, .004 * t + 1.5); m = FG.vn(X / 780, Y / 950 + 7, .010 * t); q = FG.vn(X / 270 + 2, Y / 310, z / 260 + .02 * t); top = -575.0 + 190.0 * (b - .5) + 150.0 * abs(2 * m - 1) ** .85 * (.45 + b) + 55.0 * abs(2 * q - 1); d = (top - z) / 46.0
    if d < -1.6: return 0.0
    n = 0.0; a = .5; f = 1.0
    for k in range(o): n += a * (FG.vn(X / 120 * f + 11 * k, Y / 120 * f, z / 80 * f + .05 * t * f) - .5); a *= .55; f *= 2.17
    return min(1.0, max(0.0, d + 1.9 * n))
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_sea(out, f, r, u, k, W_, H_, dep, SH, t, c, sun, amb, hzc, hzd):
    h, w = dep.shape; s = W_ / w
    for j in nb.prange(h):
        for i in range(w):
            X = ((i + .5) * s - W_ / 2) / k; Y = -((j + .5) * s - H_ / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); far = dep[j, i] * n; dx /= n; dy /= n; dz /= n
            if dz > -.0095: continue
            a = -400.0 / dz; b = min(far, 60000.0)
            if b <= a: continue
            cs = dx * c[0] + dy * c[1] + dz * c[2]; ph = .60 + 1.5 * max(cs, 0.0) ** 10; T = 1.0; c0 = c1 = c2 = 0.0; q = a + FG.hs(i, j, 5) * max(30.0, a * .010)
            for _ in range(170):
                if q > b or T < .02: break
                st = max(26.0, q * .0085); x = dx * q; y = dy * q; z = dz * q; zf = z + (x * x + y * y) / 14646000.0; d = fden(x, y, zf, t, 4 if q < 9000 else 3)
                if d > .004:
                    up = fden(x, y, zf + 48.0, t, 2); l1 = fden(x + c[0] * 130, y + c[1] * 130, zf + c[2] * 130 + 6, t, 2); l2 = fden(x + c[0] * 420, y + c[1] * 420, zf + c[2] * 420 + 14, t, 1); sh = bil(SH, x, y); li = min(1.0, max(0.0, (z - sh + 40.0) / 80.0)); al = 1 - math.exp(-d * st * .016); sl = math.exp(-1.7 * l1 - 1.2 * l2) * ph * li; am = .28 + .72 * math.exp(-1.9 * up); hz = 1 - math.exp(-q / hzd); e = T * al
                    c0 += e * ((amb[0] * am + sun[0] * sl) * (1 - hz) + hzc[0] * hz); c1 += e * ((amb[1] * am + sun[1] * sl) * (1 - hz) + hzc[1] * hz); c2 += e * ((amb[2] * am + sun[2] * sl) * (1 - hz) + hzc[2] * hz); T *= 1 - al
                q += st
            out[j, i, 0] = c0; out[j, i, 1] = c1; out[j, i, 2] = c2; out[j, i, 3] = 1 - T
def still():
    if 'st' not in S:
        p = lambda n: os.path.join(K, 'still', f'd_{n}.exr'); a = rgba(p('sky'))[0]; d = next(v for n, v in chans(p('sky')).items() if 'Depth' in n); S['st'] = [np.nan_to_num(a).astype(F3)] + [np.nan_to_num(rgba(p(f'sun{i}'))[0][..., :3]).astype(F3) for i in range(3)] + [np.minimum(np.nan_to_num(d, posinf=1e6), 1e6).astype(F3)]
    return S['st']
def warp(c):
    from svit_still import STILL; st = still(); h, w = st[0].shape[:2]; k = (h / 2) / math.tan(math.radians(STILL[2]) / 2); cl = E.cam_dir((0, 0, 0), vec(STILL[0], STILL[1]), (0, 0, 1), 60); yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; q = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; z = sum(q[i] * cl[1][i] for i in range(3)); mx = (w / 2 + k * sum(q[i] * cl[2][i] for i in range(3)) / z - .5).astype(F3); my = (h / 2 - k * sum(q[i] * cl[3][i] for i in range(3)) / z - .5).astype(F3); rm = lambda a, it=cv2.INTER_CUBIC: cv2.remap(a, mx, my, it, borderMode=cv2.BORDER_REPLICATE); return rm(st[0]), [rm(v) for v in st[1:4]], rm(st[4], cv2.INTER_NEAREST), q
def vec(yaw, p): p, y = math.radians(p), math.radians(yaw); return np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)])
def table(e):
    k = round(e, 2)
    if S.get('tk') != k: EL = np.radians(np.linspace(-6, 30, 288)); AZ = np.radians(np.linspace(0, 30, 160)); o = np.zeros((288, 160, 3), F3); ZK.k_sky(o, EL, AZ, V.TT(), math.radians(k), D.CZ / 1000, .8); S['tk'] = k; S['tb'] = o
    return S['tb']
def frame(t, flag=True):
    yaw, pt, fv = D.cam_d(t); c = E.cam_dir((0, 0, 0), vec(yaw, pt), (0, 0, 1), fv); a, sn, d, q = warp(c); al = np.clip(a[..., 3:4], 0, 1); e = D.el(t); sd = vec(0, e); n = np.sqrt(sum(v * v for v in q)); elp = np.degrees(np.arcsin(q[2] / n)); azp = np.degrees(np.arctan2(q[0], q[1])); tb = table(e); lm = cv2.remap(tb, (np.abs(azp) / 30 * 159).astype(F3), ((elp + 6) / 36 * 287).astype(F3), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) @ F3((.30, .58, .12)); up = float(np.clip((e + 1.2) / 3.4, 0, 1)); on = float(sst(-1.08, -.42, e))
    an = np.sqrt(azp ** 2 + ((elp - e) * 1.15) ** 2); pal = ZK.palette; hue = pal(an, ((0, 2.0, 6.0, 13.0, 22.0, 34.0), (1.30, 1.28, 1.18, .98, .70, .50), (.62, .60, .64, .74, .86, .92), (.20, .22, .38, .82, 1.30, 1.62))); sk = lm[..., None] * hue * (5.2 + 1.2 * (1 - up)) * (1 + .9 * np.clip((an - 5) / 18, 0, 1))[..., None]; bl = np.clip((elp + 2) / 26, 0, 1)[..., None]; sk = sk + (F3((.150, .105, .130)) * (1 - bl) + F3((.040, .080, .185)) * bl) * (.55 + .45 * up)
    bn = ZK.Z.fbm(azp * .16 + .010 * t + 3, elp * 1.5 + .9 * np.sin(azp * .10), 6, 31); b2 = ZK.Z.fbm(azp * .7 + .02 * t, elp * 3.4 + 2, 5, 37); cd = sst(.50, .80, bn * .72 + b2 * .28) * sst(1.0, 4.5, elp) * sst(24, 9, elp); lit = np.exp(-an / 15)[..., None]; sk = sk * (1 - .45 * cd[..., None]) + cd[..., None] * (F3((1.25, .50, .24)) * lit * (.28 + .60 * on) + F3((.10, .085, .125)) * .8)      # пера хмар, підсвічені знизу
    r0 = .2666; px = c[4] * math.pi / 180; rr = np.sqrt(azp ** 2 + ((elp - e) / .92) ** 2) / r0; dk = np.clip((1 - rr) / (1.2 / (r0 * px)) + .5, 0, 1); T = np.array(V.lut(V.TT(), D.CZ / 1000, math.sin(math.radians(e)))); T = T / max(T[0], 1e-4); sc = F3((1.0, .34 + .30 * up, .09 + .26 * up)); img = sk + dk[..., None] * F3((1.0, .62 + .18 * up, .26 + .28 * up)) * (5.0 + 9.0 * up)
    # поверхня: небо + Сонце (прохід, інтерпольований за висотою)
    w = np.interp(e, ELS, (0, 1, 2)); i0 = min(int(w), 1); f = w - i0; sp = sn[i0] * (1 - f) + sn[i0 + 1] * f; amb = F3((.155, .165, .245)) * (.62 + .38 * up) + F3((.060, .025, .010)) * on; img = img * (1 - al) + a[..., :3] * amb + np.maximum(sp, 0) * sc * 2.5 * on
    if 'D' not in S: x = np.arange(-24000, 24001, 25.)[:, None]; y = np.arange(-1000, 46001, 25.)[None]; D.dem(); S['D'] = (D.M['z'] - (x * x + y * y) / 14646000.0 - D.CZ).astype(np.float64)
    SH = ZK.shade(S['D'], math.tan(math.radians(e + .15))); h2, w2 = H // 2, W // 2; dd = cv2.resize(np.where(al[..., 0] > .5, d, 1e6).astype(F3), (w2, h2), interpolation=cv2.INTER_NEAREST).astype(np.float64); vc = [np.ascontiguousarray(np.asarray(v, float)) for v in c[1:4]]
    hz = np.array([.62, .34, .25]) * (.35 + .65 * on) * .8; o = np.zeros((h2, w2, 4), F3); k_sea(o, *vc, float(c[4]), W, H, dd, SH, t * 4.0, sd, sc.astype(float) * 1.35 * on, np.array([.150, .155, .225]) * (.62 + .38 * up), hz, 26000.0); m2 = (dd < 9e5).astype(F3); bl_ = lambda z, s=.9: cv2.GaussianBlur(z, (0, 0), s); upz = lambda z: cv2.resize(z, (W, H), interpolation=cv2.INTER_CUBIC); wm = bl_(m2); g1 = cv2.merge([bl_(o[..., i] * m2) for i in range(4)]) / np.maximum(wm, 1e-3)[..., None]; g0 = cv2.merge([bl_(o[..., i] * (1 - m2)) for i in range(4)]) / np.maximum(1 - wm, 1e-3)[..., None]; O = upz(g1) * al + upz(g0) * (1 - al); near = np.where(d < 260, 0.0, 1.0)[..., None].astype(F3) if True else 1; O = O * (1 - al * (1 - near)); img = img * (1 - np.clip(O[..., 3:], 0, 1)) + np.maximum(O[..., :3], 0)
    o = np.zeros((h2, w2, 6), F3); ZK.k_air(o, *vc, float(c[4]), W, H, dd, SH, t, sd, .50, sc.astype(float) * 1.5 * on, np.array([.055, .058, .085]), 2.2e-5, 0.0, D.CZ, 0.0, 1.0); g1 = cv2.merge([bl_(o[..., i] * m2, 1.2) for i in range(6)]) / np.maximum(bl_(m2, 1.2), 1e-3)[..., None]; A = upz(g1); img = img * (A[..., 3:] * al + 1 - al) + np.maximum(A[..., :3], 0) * al
    dg = rr * r0; img += (on * (1.05 / (1 + (dg / .55) ** 2.1) + .11 / (1 + (dg / 2.4) ** 2.0) + .035 / (1 + (dg / 9.0) ** 2.2)))[..., None] * F3((1, .60 + .10 * up, .28 + .16 * up))
    # іскри інею на снігу ближче до камери
    if on > 0: r = np.random.default_rng(9); m = 900; sx, sy = r.uniform(0, W, m), H * .50 + r.random(m) ** .8 * H * .5; tw = np.clip(np.sin(t * r.uniform(1.5, 5, m) + r.uniform(0, 6.28, m)), 0, 1) ** 14; ix, iy = sx.astype(int), np.minimum(sy.astype(int), H - 1); vis = (al[iy, ix, 0] > .9) & (d[iy, ix] < 90) & (sp[iy, ix].mean(-1) > .02); E.points(img, sx[vis], sy[vis], .75, (tw * r.uniform(.3, 1.6, m) * on)[vis][:, None] * F3((1, .80, .52)))
    p = os.path.join(K, 'exr', 'flag', f'f_{int(round(t * 30)):05d}.exr')
    if flag and os.path.exists(p):
        ch = chans(p); b = np.nan_to_num(rgba(p)[0]).astype(F3); fd = np.nan_to_num(next(v for n, v in ch.items() if 'Depth' in n), posinf=1e6); fa = np.clip(b[..., 3:], 0, 1); g = cv2.erode(np.where(d > 1e5, 1e5, d).astype(F3), np.ones((3, 3), np.uint8)); hid = ((fd > g + .10) & (fd < 1e4) & (np.mgrid[:H, :W][0] > H * .62)).astype(F3); fa = fa * (1 - hid[..., None]); img = img * (1 - fa) + np.maximum(b[..., :3], 0) * F3((.80, .82, .86)) * fa + fa * F3((.030, .022, .020)) * (.4 + on)      # древко ховається в сніг
    return E.post(img, seed=int(t * 30), expo=1.0, bloom=.30, thr=1.0, sat=1.08, vig=.26, grain=.006)
if __name__ == '__main__':
    a = []
    for t in map(float, sys.argv[2:]): i = E.to_u8(frame(t))[..., ::-1]; cv2.imwrite(sys.argv[1].replace('.jpg', f'_{t:.1f}.jpg'), i, [1, 93]); a.append(cv2.resize(i, None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))
    cv2.imwrite(sys.argv[1], np.hstack(a), [1, 92])

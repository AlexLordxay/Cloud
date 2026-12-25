# Збирання 3D-кадрів: EXR із Blender + справжнє небо, Земля, відблиски, тон -> work/events2026/d3/<shot>/f_%05d.jpg
#   python3 comp.py <shot> t0 t1 [out.jpg для одного кадру]   (з videos/tools)
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, math, numpy as np, cv2
from math import pi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', 'year2026'))
import eng as E, cams as K
from eng import W, H, nrm, sm, ramp
WK = os.path.join(HERE, '..', '..', '..', 'work', 'events2026')
def exr(shot, f):
    import OpenEXR
    ch = OpenEXR.File(os.path.join(WK, 'exr', shot, f'f_{f:05d}.exr'), separate_channels=True).channels(); a = np.stack([np.asarray(ch[k].pixels, np.float32) for k in 'RGBA'], -1)
    return a if a.shape[:2] == (H, W) else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
def over(img, a, gain=1.0): return img * (1 - np.clip(a[..., 3:], 0, 1)) + np.maximum(a[..., :3], 0) * gain
def skyrot(c, R): return (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4])
def cam_(shot, t): o, f, u, v = K.CAM[shot](t); return E.cam_dir(o, f, u, v)
def orion(f):
    t = f / K.FPS; c = cam_('orion', t); img = np.zeros((H, W, 3), np.float32); Q = K.ORION
    E.sky(img, skyrot(c, K.rotx(1.1) @ K.rotz(2.2)), gain=.35)
    D = 406000.0; R = K.orient(20, -30, 0, -Q['earth'], (0.2, 0, 1)).T        # Земля — серпик у справжньому масштабі, видно Атлантику
    c2 = (R @ (-Q['earth'] * D * .74), R @ c[1], R @ c[2], R @ c[3], c[4])
    E.earth(img, c2, np.zeros(3), 0.0, R @ Q['sun'], expo=.24, night_k=0.0, cloud_k=1.0, glow_k=0.0, ml=0.0)
    return over(img, exr('orion', f)), dict(expo=1.35, bloom=.45, thr=1.0)
def voy(f):
    t = f / K.FPS; c = cam_('voy', t); img = np.zeros((H, W, 3), np.float32); E.sky(img, skyrot(c, K.rotz(1.9) @ K.rotx(.9)), gain=1.0, band=1.25)
    a = exr('voy', f); x, y, z = E.project(c, c[0] + K.VS * 1e6)
    if z[0] > 0:
        g = np.zeros_like(img); E.sun_glare(g, float(x[0]), float(y[0]), 1.6, gain=.55, disc=30, size=.62, rays=1.1); xi, yi = int(np.clip(x[0], 0, W - 1)), int(np.clip(y[0], 0, H - 1)); v = 1 - float(a[max(0, yi - 2):yi + 3, max(0, xi - 2):xi + 3, 3].mean()); img = over(img, a) + g * v
    else: img = over(img, a)
    return img, dict(expo=1.3, bloom=.55, thr=.9)
import numba as nb
@nb.njit(parallel=True, fastmath=True)
def k_sun(out, f, r, u, k, d, ang, tex, spin, gain):
    """диск Сонця: грануляція з карти, потемніння до краю, хромосфера й внутрішня корона"""
    Hh, Ww = out.shape[0], out.shape[1]; ex = np.array([d[1], -d[0], 0.0]); ex /= math.sqrt((ex * ex).sum()); ez = np.cross(ex, d); ca = math.sin(ang)
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            c = dx * d[0] + dy * d[1] + dz * d[2]
            if c < .8: continue
            a = (dx * ex[0] + dy * ex[1] + dz * ex[2]) / ca; b = (dx * ez[0] + dy * ez[1] + dz * ez[2]) / ca; q = math.sqrt(a * a + b * b)
            if q < 1.012:
                mu = math.sqrt(max(0.0, 1 - q * q)); lon = math.atan2(a, max(mu, 1e-3)); lat = math.asin(max(-1.0, min(1.0, b)))
                t0, t1, t2 = E.s3(tex, .5 + (lon + spin) / 6.2832 * 1.0, .5 - lat / 3.14159); ld = .32 + .68 * mu ** .55; e = E.smooth(1.012, .996, q)
                out[j, i, 0] += e * gain * ld * (.35 + 1.1 * t0) * 1.0; out[j, i, 1] += e * gain * ld ** 1.25 * (.18 + 1.0 * t1) * .74; out[j, i, 2] += e * gain * ld ** 1.7 * (.06 + .8 * t2) * .42
            if q > .985:
                th = math.atan2(b, a); w = E.fbm2(th * 9 + 5, spin * 3 + q * 2.0, 4); g = math.exp(-(q - 1) / (.018 + .05 * w * w)) * .8 + .16 * math.exp(-(q - 1) / .22) + .05 * math.exp(-(q - 1) / .8)
                out[j, i, 0] += g * gain * 1.0; out[j, i, 1] += g * gain * .46; out[j, i, 2] += g * gain * .16
def ring(f):
    t = f / K.FPS; c = cam_('ring', t); img = np.zeros((H, W, 3), np.float32); E.sky(img, skyrot(c, K.rotz(.6)), gain=.25)
    if 'st' not in E._M: E._M['st'] = np.ascontiguousarray((cv2.imread(os.path.join(HERE, '../../../../../planetarium/textures/sun.jpg'))[..., ::-1].astype(np.float32) / 255) ** 2.2)
    ang = math.asin(1 / K.RD) / .957
    k_sun(img, np.ascontiguousarray(c[1]), np.ascontiguousarray(c[2]), np.ascontiguousarray(c[3]), c[4], K.RSUN, ang, E._M['st'], t * .01, 2.6)
    return over(img, exr('ring', f)), dict(expo=1.0, bloom=.42, thr=.9, sat=1.10)
def earth_ring(img, x, y, r, tot, seed=0, t=0.0):
    """нічна Земля проти Сонця: тонке червоне кільце всіх світанків і заходів; tot 0…1 — наскільки Сонце сховане"""
    yy, xx = np.mgrid[:H, :W].astype(np.float32); dx = xx + .5 - x; dy = yy + .5 - y; q = np.hypot(dx, dy) / r; th = np.arctan2(dy, dx); e = np.clip((1 - q) * r + .5, 0, 1)[..., None]
    img *= 1 - e
    n = 1 + .22 * np.sin(th * 3 + 1.0) + .16 * np.sin(th * 7 - 2.0) + .10 * np.sin(th * 17 + .6); top = .55 + .45 * np.cos(th + 2.35)     # яскравіше там, куди сховалося Сонце
    w = np.maximum(q - 1, 0); inn = np.exp(-np.maximum(1 - q, 0) / .010)
    g = np.where(q >= 1, np.exp(-w / .020), inn) * n * (.75 + .9 * top); o = np.where(q >= 1, np.exp(-w / .055), 0) * n * top; far = np.where(q >= 1, np.exp(-w / .55), .10) * (.5 + top)
    img += g[..., None] * np.float32((5.2, 1.15, .22)) + o[..., None] * np.float32((1.0, .42, .20)) * .9 + far[..., None] * np.float32((.20, .055, .022)); return img
def lunar(f):
    t = f / K.FPS; c = cam_('lunar', t); img = np.zeros((H, W, 3), np.float32); E.sky(img, skyrot(c, K.rotx(.5)), gain=.8)
    x, y, z = E.project(c, c[0] + K.EARTH_D * 1e6); x, y = float(x[0]), float(y[0]); r = math.tan(math.radians(.95)) * c[4] * 2.35; tot = sm((t - 21.2) / 1.9)
    earth_ring(img, x, y, r, tot, t=t); a = exr('lunar', f)
    s = (1 - tot); warm = np.float32((1.0, .80, .60)) * 1.3 * s ** 1.5 + np.float32((1.0, .175, .060)) * (.92 + .22 * tot); img = img * (1 - np.clip(a[..., 3:], 0, 1)) + a[..., :3] * warm
    if s > .003:     # Сонце зникає за краєм Землі
        aa = 2.35; sx, sy = x - math.cos(aa) * r * (1.02 - .12 * tot), y - math.sin(aa) * r * (1.02 - .12 * tot); g = np.zeros_like(img); E.sun_glare(g, sx, sy, 5 * s, gain=2.4 * s ** .8, disc=50 * s, size=1.25 * s ** .5 + .1, rays=1.6); img += g
    return img, dict(expo=1.0, bloom=.75, thr=.8, sat=1.05)
import flat, aurora as AU
def aurA(f):
    t = f / K.FPS; u = t / 6.4; la = 46.2 + 3.4 * u; c = AU.cam_ll(la, 28.0 + 3.0 * u, 300 + 60 * u, la + 10.6, 32.0 + 1.5 * u, 150 - 40 * u, 64, math.radians(5 - 7 * u)); return AU.frame(c, 2.0 + t * 1.15, 0.0, 1.55, 1.12, seed=f, night=7.0, ml=.016, cloud=.12)[0], None
def aurB_cam(t):
    u = sm((t - 9.2) / 5.2); return AU.cam_ll(41.5 - 8.8 * u, 31.1, 430 + 900 * u, 54.5 - 3.2 * u, 31.1, 0, 58 + 2 * u)
def aurB(f):
    t = f / K.FPS; return AU.frame(aurB_cam(t), 13.0 + (t - 9.2) * 1.15, sm((t - 10.0) / 1.2), 1.5, 1.12, seed=f, night=7.0, ml=.016, cloud=.12)[0], None
SH = {'aurA': aurA, 'aurB': aurB, 'orion': orion, 'voy': voy, 'ring': ring, 'lunar': lunar, 'sea': flat.sea, 'planets': flat.planets, 'moonrise': flat.moonrise}
def go(shot, f):
    img, kw = SH[shot](f)
    if kw is None: return img
    return E.post(img, seed=f, grain=.007, **kw)
if __name__ == '__main__':
    s, t0, t1 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    if len(sys.argv) > 4: cv2.imwrite(sys.argv[4], E.to_u8(go(s, round(t0 * K.FPS)))[..., ::-1], [1, 93])
    else:
        d = os.path.join(WK, 'd3', s); os.makedirs(d, exist_ok=True)
        for f in range(round(t0 * K.FPS), round(t1 * K.FPS) + 1):      # готові кадри пропускаємо
            p = os.path.join(d, f'f_{f:05d}.jpg')
            if not os.path.exists(p): cv2.imwrite(p + '.tmp.jpg', E.to_u8(go(s, f))[..., ::-1], [1, 97]); os.replace(p + '.tmp.jpg', p)
        print(s, 'ok', flush=True)

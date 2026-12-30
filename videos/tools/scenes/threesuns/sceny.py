# «Три Сонця на небі»: сцени фільму (час — секунди відео)
import os, sys, math, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nebo as N, tcam as T, ruka_pts as RP
from nebo import E, W, H, F3, K, memo, ease, pk, cam, land, post, sm
def scr(c, yaw, el): x, y, z = E.project(c, T.d(yaw, el)[None]); return [round(float(x[0]), 1), round(float(y[0]), 1)] if z[0] > 0 else None
DG = 22.55      # азимутальна відстань несправжнього Сонця при висоті 11° (з розрахунку)
def labs(c, ys=T.YS, el=T.EL, dg=DG): return {'sun': scr(c, ys, el), 'L': scr(c, ys - dg, el), 'R': scr(c, ys + dg, el)}
def smoke(img, c, D, t, pos, tint=(.80, .72, .68)):
    """дим із комина: струмінь, що звивається, рветься на клуби й тане; густина — рухомий шум"""
    x, y, z = [float(v[0]) for v in E.project(c, np.array([pos]))]; k = c[4] / z
    if not (-9 * k < x < W + 9 * k): return img
    q = 2; yy, xx = np.mgrid[:H // q, :W // q].astype(F3); h = (y - yy * q) / k; X = (xx * q - x) / k; hh = np.maximum(h, 0); Nz = N.noise(seed=21); s = lambda u, v: cv2.remap(Nz, N.tri(u * 40 + 700), N.tri(v * 40 + 900), cv2.INTER_LINEAR); w1 = s(hh * .10 + 3, hh * .16 - .33 * t); mid = .95 * hh ** 1.12 * .34 + .62 * np.minimum(1, hh / 5) * w1 + .20 * np.minimum(1, hh / 2) * s(hh * .5 + 9, hh * .5 - 1.0 * t); wd = .24 + .150 * hh ** .95; e = np.exp(-((X - mid) / wd) ** 2); n = s(X * .42 + 5, hh * .34 - .62 * t) + .6 * s(X * 1.1, hh * .85 - 1.4 * t + 4); d = e * np.clip(.95 + .75 * n, 0, 3) * np.exp(-hh / 4.0) * np.clip(h / .25 + .5, 0, 1) * np.clip((14 - hh) / 6, 0, 1) * 1.15 / (1 + .10 * hh); d = cv2.resize(d.astype(F3), (W, H), interpolation=cv2.INTER_LINEAR)
    a = (1 - np.exp(-1.15 * d))[..., None]; return img * (1 - a) + a * F3(tint) * (.78 + .30 * np.clip(d, 0, 1.5))[..., None]
CH = (3.60, 37.87, 1.52)      # верх комина відносно камери (hz хати + 7,1 м)
def valley(t, yaw, p, fov, roll=0.0, **k): c = cam(yaw, p, fov, roll); img, D, al, an = land(c, t, **k); return smoke(img, c, D, t, CH), c, D, al, an
# ---------------------------------------------------------------- 0…6,0: три Сонця над засніженою хатою
def hook(t):
    u = ease((t + .5) / 7.5); img, c, D, al, an = valley(t, T.YS, 13.2 + .8 * u, 88.0 - 3.0 * u, hk=1.0, glint=1.25); return post(img, t), labs(c)
# ---------------------------------------------------------------- 6,0…12,3: справжнє — несправжні — лід
def real(t):
    yaw = pk(t, ((5.6, 0), (7.9, 0), (9.5, 22.0), (11.0, 23.5), (12.6, 23.8))); fov = pk(t, ((5.6, 85.2), (6.15, 85.0), (7.9, 56), (9.6, 34), (11.0, 28), (12.6, 15))); p = pk(t, ((5.6, 13.98), (6.15, 13.98), (7.9, 11.8), (10, 11.2), (12.6, 11.6))); img, c, D, al, an = valley(t, T.YS + yaw, p, fov, glint=1.3 + 1.6 * ease((t - 10.6) / 1.6)); return post(img, t), labs(c)
# ---------------------------------------------------------------- 12,3…25,2: крижинки зблизька
def macro(n, t):
    import OpenEXR; p = os.path.join(K, 'exr', n, f'f_{int(round(t * 30)):05d}.exr'); c = OpenEXR.File(p, separate_channels=True).channels(); a = np.nan_to_num(np.stack([np.asarray(c[k].pixels, F3) for k in 'RGB'], -1)); a = a if a.shape[:2] == (H, W) else np.maximum(cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC), 0); return np.minimum(a, 60)
def pyl_post(a, t): return post(np.minimum(a * 1.18, 40), t, bloom=.42)
def pyl(t):
    """на переході несправжнє Сонце стоїть там само, де й у попередньому кадрі, далі камера плавно відступає"""
    a = macro('pyl', t); v = 1 - ease((t - 12.45) / 1.7)
    if v > 0:
        import kcam as KC; q = KC.cam('pyl', t); c = E.cam_dir((0, 0, 0), np.array(q[1]), (0, 0, 1), q[2]); x, y, _ = E.project(c, np.array(T.d(22.6, 11.0))[None]); R = labs(cam(T.YS + pk(t, ((5.6, 0), (7.9, 0), (9.5, 22.0), (11.0, 23.5), (12.6, 23.8))), pk(t, ((5.6, 13.98), (6.15, 13.98), (7.9, 11.8), (10, 11.2), (12.6, 11.6))), pk(t, ((5.6, 85.2), (6.15, 85.0), (7.9, 56), (9.6, 34), (11.0, 28), (12.6, 15)))))['R']; x, y = float(x[0]), float(y[0]); X, Y = x + (R[0] - x) * v, y + (R[1] - y) * v; s = max(1.0, X / x, Y / y, (W - X) / (W - x), (H - Y) / (H - y)); a = np.maximum(cv2.warpAffine(a, np.float32([[s, 0, X - s * x], [0, s, Y - s * y]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0)
    return pyl_post(a, t), {}
def odna(t):
    import kcam as KC; from promin import beam; img = macro('odna', t) * 1.9; q = KC.cam('odna', t); c = E.cam_dir(np.array(q[0]), np.array(q[1]), (0, 0, 1), q[2]); L = beam(img, c, t); return post(img, t, expo=1.0, bloom=.50, thr=.8, vig=.30, sat=1.12), L
# ---------------------------------------------------------------- 25,2…37,1: на одній висоті; 22° — розчепірена долоня
def hand(img, p, A, B, light, sunc, skyc, sway=(0, 0)):
    """пластина руки: точка A (великий палець або середина долоні) та B (мізинець) — на потрібні місця екрана"""
    def g():
        from look import rgba
        q = lambda n: os.path.join(K, os.environ.get('LO', ''), f'ruk{p}_{n}.exr'); a = np.nan_to_num(rgba(q('sky'))[0]).astype(F3); return a, np.nan_to_num(rgba(q('sun'))[0][..., :3]).astype(F3)
    a, b = memo(('hand', p), g); h, w = a.shape[:2]; k = (h / 2) / math.tan(math.radians(T.RUK / 2)) / 62.0; px = lambda v: complex(w / 2 + v[0] * k, h / 2 - v[1] * k); P, Q = [px(v) for v in RP.PTS[p]]; A, B = complex(*A) + complex(*sway), complex(*B) + complex(*sway); m = (B - A) / (Q - P); o = A - m * P; M = np.float32([[m.real, -m.imag, o.real], [m.imag, m.real, o.imag]]); f = cv2.INTER_AREA if abs(m) < .7 else cv2.INTER_CUBIC; S = cv2.warpAffine(a, M, (W, H), flags=f); R = cv2.warpAffine(b, M, (W, H), flags=f); al = np.clip(S[..., 3:], 0, 1); return img * (1 - al) + (np.maximum(S[..., :3], 0) * F3(skyc) + np.maximum(R, 0) * F3(sunc)) * light * np.minimum(1, al * 1.0), al
def level(t):
    """25,2…29,6: повільний наїзд; титри малюють лінію висоти"""
    u = ease((t - 24.9) / 5.0); img, c, D, al, an = valley(t, T.YS, 13.6 - 1.0 * u, 86.0 - 2.5 * u, glint=1.1); return post(img, t), labs(c)
def span(t):
    yaw = T.YS + pk(t, ((29.2, 0), (29.7, .1), (31.4, 9.5), (37.4, 11.0))); fov = pk(t, ((29.2, 83.6), (29.7, 83.2), (31.4, 62), (37.4, 56))); img, c, D, al, an = valley(t, yaw, pk(t, ((29.2, 12.65), (29.7, 12.6), (37.4, 11))), fov, glint=1.0); L = labs(c); u = 1 - ease((t - 29.75) / 1.15); v = ease((t - 36.75) / .5); d = (420 * u + 260 * v + 5 * math.sin(t * 1.7), 900 * u ** 1.0 + 900 * v + 5 * math.sin(t * 1.3 + 1)); img, a = hand(img, 1, L['sun'], L['R'], 1.0, (3.4, 2.4, 1.5), (.25, .33, .50), d); return post(img, t), L
# ---------------------------------------------------------------- 37,1…46,7: літопис і Київ 1102 року
def book(t):
    import OpenEXR
    def g(n): c = OpenEXR.File(os.path.join(K, os.environ.get('LO', ''), f'kny_{n}.exr'), separate_channels=True).channels(); return np.nan_to_num(np.stack([np.asarray(c[k].pixels, F3) for k in 'RGB'], -1))
    a, b = memo('kc', lambda: g('cand')), memo('ka', lambda: g('amb')); h, w = a.shape[:2]; fl = 1 + .09 * math.sin(t * 9.1) + .06 * math.sin(t * 14.7 + 1) + .05 * math.sin(t * 5.3 + 2) + .04 * math.sin(t * 23); u = ease((t - 36.6) / 5.0); s = pk(t, ((36.8, 1.02), (41.3, 1.42))) * H / h * 1.0; cx = pk(t, ((36.8, .47), (41.3, .52))) * w; cy = pk(t, ((36.8, .50), (41.3, .455))) * h; r = math.radians(pk(t, ((36.8, 1.4), (41.3, -1.2)))); M = np.float32([[s * math.cos(r), -s * math.sin(r), 0], [s * math.sin(r), s * math.cos(r), 0]]); M[:, 2] = np.float32((W / 2, H * .50)) - M[:, :2] @ np.float32((cx, cy)); wr = lambda q: np.maximum(cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0); img = wr(np.minimum(a, 30)) * 3.3 * fl + wr(b) * .55; return post(img, t, expo=1.0, bloom=.34, thr=1.0, sat=.96, vig=.42), {}
def kyiv(t):
    u = ease((t - 40.6) / 7.0); c = cam(T.KS + 1.0 - 1.0 * u, 11.0 + 2.6 * u, 85.0 - 3.0 * u); img, D, al, an = land(c, t, T.EL, T.KS, name='kyi', cz=T.KZ, z0=-16.0, Hs=9.0, fog=1.0, vis=9000.0, glint=1.15, hk=1.15, wt=(1.7, 4.2, 2.3, 1.15), sunc=(1.0, .78, .54), skyc=(.32, .43, .70)); return post(img, t), labs(c, T.KS)
# ---------------------------------------------------------------- 46,7…54: перед заходом; спершу затулити Сонце рукою
def dusk(t):
    q = ease((t - 50.55) / 1.1); yaw = T.PS + pk(t, ((46.4, -1.2), (50.4, .6), (54.4, 0))); c = cam(yaw, pk(t, ((46.4, 9.5), (50.6, 8.0), (54.4, 7.6))), pk(t, ((46.4, 84), (50.6, 80), (54.4, 78)))); hid = ease((t - 51.1) / .35) * (1 - ease((t - 53.75) / .35)); img, D, al, an = land(c, t, T.PE, T.PS, name='pah', cz=T.PZ, z0=-60.0, fog=1.0, glint=1.1, sunk=1 - .90 * hid, hk=1.0 + .30 * hid, sunc=(1.0, .60, .30), skyc=(.30, .38, .66), sung=1.7, skyg=.56, warm=1.0, wt=(1.7, 4.6, 1.1, .45)); L = labs(c, T.PS, T.PE, 22.3); v = ease((t - 53.7) / .6); d = (300 * (1 - q) + 260 * v + 5 * math.sin(t * 1.6), 1150 * (1 - q) + 1100 * v + 5 * math.sin(t * 1.2)); s = math.tan(math.radians(DG)) * c[4] * .47
    if q > 0 and v < 1: img, a = hand(img, 2, L['sun'], (L['sun'][0] + s * .10, L['sun'][1] - s), 1.0, (3.4, 2.0, 1.0), (.23, .27, .43), d); img += (hid * a * np.exp(-(an / 6.0) ** 2)[..., None]) * F3((.055, .030, .014))
    L['hid'] = hid; return post(img, t, expo=.95), L
# ---------------------------------------------------------------- 54…60,6: знову долина; картка
def fin(t): u = ease((t - 53.8) / 7.0); img, c, D, al, an = valley(t, T.YS, 15.0 + 1.2 * u, 84.0 + 3.0 * u, glint=1.25); return post(img, t), labs(c)
if __name__ == '__main__':
    import time; a = []
    for q in sys.argv[2:]:
        n, t = q.split(':'); t0 = time.time(); i = globals()[n](float(t))[0]; print(q, round(time.time() - t0, 1), 'с', flush=True); i = cv2.resize(E.to_u8(i)[..., ::-1].copy(), (432, 768), interpolation=cv2.INTER_AREA); cv2.putText(i, q, (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
    n = 5; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])

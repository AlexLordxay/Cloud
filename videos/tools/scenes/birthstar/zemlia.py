# Небо над Карпатами (пластина Blender + справжні зорі), перші кадри (Сіріус зблизька -> зоря над горами), Капелла над головою, фінал із віком зір
import os, sys, math, json, numpy as np, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'quadrantids'), ('..', 'samesize'), ('..', 'year2026'), ('.',))]
import eng as E, zk, bcam as Q, zori as Z
from eng import W, H, sm, nrm
from zori import memo, ease, pk, spark, glow, F3
K = os.path.join(HERE, '..', '..', 'work', 'birthstar')
def hor2eq():
    t = A.Time.Make(*Q.UT); R = np.array(A.Rotation_HOR_EQJ(t, A.Observer(Q.LAT, Q.LON, 1460)).rot).T; a = math.radians(Q.A0); b = a + math.pi / 2; return R @ np.stack([[math.cos(b), -math.sin(b), 0], [math.cos(a), -math.sin(a), 0], [0, 0, 1.0]], 1)
def R(): return memo('R', hor2eq)
def rot(c, m=None): m = R() if m is None else m; return (m @ c[0], m @ c[1], m @ c[2], m @ c[3], c[4])
def cam(az, alt, fov, roll=0.0): return E.cam_dir((0, 0, 0), Q.dirv(az, alt), (0, 0, 1), fov, roll)
def alt_(c): yy = np.arange(H, dtype=F3); q = -(yy + .5 - H / 2) / c[4]; return np.degrees(np.arcsin(np.clip((c[1][2] + q * c[3][2]) / np.sqrt(1 + q * q), -1, 1)))[:, None, None].astype(F3)
# яскраві зорі: (α, δ, розмір, колір)
BR = {'Сіріус': (101.287, -16.716, 1.75, (.66, .82, 1)), 'Капелла': (79.172, 45.998, 1.05, (1, .90, .70)), 'Рігель': (78.634, -8.202, .95, (.66, .82, 1)), 'Проціон': (114.825, 5.225, .92, (1, .96, .88)), 'Бетельгейзе': (88.793, 7.407, .92, (1, .62, .36)), 'Альдебаран': (68.980, 16.509, .84, (1, .68, .42)), 'Поллукс': (116.329, 28.026, .80, (1, .78, .54)), 'Кастор': (113.650, 31.888, .72, (.80, .90, 1)), 'Регул': (152.093, 11.967, .70, (.72, .84, 1)),
      'Ельнат': (81.573, 28.608, .60, (.68, .82, 1)), 'Менкалінан': (89.882, 44.947, .56, (.85, .92, 1)), 'Альхена': (99.428, 16.399, .56, (.82, .90, 1)), 'Белатрикс': (81.283, 6.350, .60, (.66, .80, 1)), 'Альнілам': (84.053, -1.202, .58, (.66, .80, 1)), 'Альнітак': (85.190, -1.943, .56, (.66, .80, 1)), 'Мінтака': (83.002, -.299, .52, (.66, .80, 1)), 'Саїф': (86.939, -9.670, .54, (.66, .80, 1)), 'Мірцам': (95.675, -17.956, .54, (.66, .80, 1)), 'Адара': (104.656, -28.972, .60, (.66, .80, 1)), 'Везен': (107.098, -26.393, .54, (1, .94, .82))}
def twinkle(t, k=1.0, sd=7):
    r = np.random.default_rng(sd); return np.clip(np.array([1 + .5 * k * sum(math.sin(t * f + p) for f, p in zip(r.uniform(9, 30, 4), r.uniform(0, 6.3, 4))) / 2.0 for _ in range(3)]), .3, 2.0)
def heaven(c, t, gain=1.0, glow_=1.0, big=None):
    """справжнє небо 9.01.2027, 22:00, Карпати"""
    s = rot(c); img = np.zeros((H, W, 3), F3); E.sky(img, s, gain=1.05 * gain, band=1.5); al = alt_(c); e = np.exp(-np.clip(al, 0, 90) / 11); img = img * np.clip(al / 13, .10, 1) ** .6 + (F3((.0030, .0075, .0205)) * (1 - e) + F3((.026, .043, .074)) * e) * glow_; fv = 62 / math.degrees(2 * math.atan(H / 2 / c[4])); L = {}
    for i, (n, (ra, de, sz, col)) in enumerate(BR.items()):
        x, y, z = [float(v[0]) for v in E.project(s, s[0] + E.radec(ra, de) * 1e9)]
        if z > 0: spark(img, x, y, .85 * min(1.6, sz ** .6) * gain, np.array(col) * twinkle(t, (.26 if n == 'Сіріус' else .14), 7 + i), sz * .95 * fv ** .6); L[n] = [x, y]
    for b, n in ((A.Body.Jupiter, 'Юпітер'), (A.Body.Mars, 'Марс')):
        v = memo(n, lambda: (lambda q: E.radec(q.ra * 15, q.dec))(A.Equator(b, A.Time.Make(*Q.UT), A.Observer(Q.LAT, Q.LON, 1460), False, True))); x, y, z = [float(q[0]) for q in E.project(s, s[0] + v * 1e9)]
        if z > 0: spark(img, x, y, 1.0, (1, .92, .78) if n == 'Юпітер' else (1, .62, .38), 1.3 if n == 'Юпітер' else .9); L[n] = [x, y]
    return img, L
def plate(img, c, k=1.0, gain=1.0):
    """пластина з Blender, перенесена в поточну камеру"""
    def g():
        from look import layers
        a, d, m = layers(os.path.join(K, 'hill.exr')); a = np.nan_to_num(a).astype(F3); b = np.nan_to_num(layers(os.path.join(K, 'hill2.exr'))[0]).astype(F3); h, w = a.shape[:2]; yy, xx = np.mgrid[:h, :w]; x0, x1, y0, y1 = Q.BOX; q = np.minimum(np.minimum(xx - x0 * w, x1 * w - xx), np.minimum(yy - (1 - y1) * h, (1 - y0) * h - yy)); q = np.clip((q - 6) / 50, 0, 1)[..., None].astype(F3); a = a * (1 - q) + b * q; return a, E.cam_dir((0, 0, 0), Q.HILL[1], (0, 0, 1), Q.HILL[3])
    a, h = memo('plate', g); ph, pw = a.shape[:2]; kp = (ph / 2) / math.tan(math.radians(Q.HILL[3] / 2)); yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / c[4]; Y = -(yy + .5 - H / 2) / c[4]; D = [c[1][i] + X * c[2][i] + Y * c[3][i] for i in range(3)]; z = sum(D[i] * h[1][i] for i in range(3)); u = sum(D[i] * h[2][i] for i in range(3)) / np.maximum(z, 1e-3) * kp + pw / 2 - .5; v = -sum(D[i] * h[3][i] for i in range(3)) / np.maximum(z, 1e-3) * kp + ph / 2 - .5
    p = cv2.remap(a, u.astype(F3), np.minimum(v, ph - 1.5).astype(F3), cv2.INTER_CUBIC if c[4] > kp * .8 else cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)); al = np.clip(p[..., 3:], 0, 1) * (z > 0)[..., None] * k; return img * (1 - al) + np.maximum(p[..., :3], 0) * k * gain * (z > 0)[..., None]
def frost(img, t, n=80, g=1.0): r = np.random.default_rng(3); dp = r.uniform(.3, 1.6, n); tw = .4 + .6 * np.sin(t * r.uniform(2, 6, n) + r.uniform(0, 6, n)) ** 2; E.points(img, (r.uniform(0, W, n) + t * 9 * dp) % W, H * .60 + (r.uniform(0, H * .40, n) + t * 20 * dp) % (H * .40), .5 + .35 * dp, (r.uniform(.02, .09, n) * tw * g)[:, None] * F3((.85, .94, 1)))
def post(img, t, **k): q = dict(expo=1.22, bloom=.30, thr=.95, sat=1.06, vig=.28, grain=.007); q.update(k); return E.post(img, seed=int(t * 30), **q)
# ---------------------------------------------------------------- 0…3,95: поверхня Сіріуса -> відліт на 8,6 світлового року -> зоря над горами, двоє дивляться на неї
def hook(t):
    n = E.radec(*BR['Сіріус'][:2]); m = R(); land = cam(pk(t, ((-1, 149.5), (4.4, 148.5))), pk(t, ((-1, 14.6), (2.2, 14.6), (4.4, 12.6))), pk(t, ((-1, 56), (4.4, 52)))); s = rot(land); w = ease((t - .75) / 1.5); d = pk(t, ((-.4, 1.30), (.0, 1.33), (.65, 1.48), (1.1, 2.0), (1.5, 5.5), (1.95, 90), (2.45, 1.2e4), (3.0, 3e8), (5, 3e9)), True)
    up = s[3]; rt = s[2]; tilt = pk(t, ((-.4, .60), (.6, .55), (1.1, .42), (1.7, 0), (3, 0))); f0 = nrm(n + up * tilt + rt * .16 * (tilt / .6)); f = nrm(f0 * (1 - w) + s[1] * w); fov = pk(t, ((-.4, 62), (.8, 62), (2.0, 56), (4.4, 52))); fov = fov if t < 2.2 else math.degrees(2 * math.atan(H / 2 / land[4])); c = E.cam_dir(-d * n, f, up, fov, .16 * (1 - w)); rp = c[4] * math.tan(math.asin(min(.9999, 1 / d))); img = np.zeros((H, W, 3), F3); g = float(sm((t - 2.35) / .55))
    if g < 1:
        E.sky(img, c, gain=.55 + .45 * w, band=.5 + .6 * w); x, y, z = [float(v[0]) for v in E.project(c, np.zeros(3))]; kd = float(sm((rp - .8) / 1.6))
        if rp < 60 and z > 0: spark(img, x, y, 2.4 * (1 - float(sm((rp - 8) / 50))), (.70, .85, 1), 2.3 + min(4, rp * .1))
        if rp > .8:
            b = np.zeros_like(img); zk.star(b, c, (0, 0, 0), 1.0, t * 1.4 + 2, T=9940, G=150, gc=.85, big=.42, spin=.02 * t, gain=2.5, ld=.90, wr=.13, sat=1.75, pw=2.1); ms = np.clip(b.max(-1) * 40, 0, 1); b *= 1 + 5 * (1 - float(sm((rp - 5) / 34))); img = img * (1 - (ms * kd)[..., None]) + b * kd; glow(img, ms, max(rp, 5), 1.15 * float(sm((rp - 5) / 40)), (.46, .68, 1), .16)
        # Сіріус B — білий карлик завбільшки з Землю, яскрава іскра поруч
        P = 26 * nrm(n * .72 + up * .80 + rt * -.30); x, y, z = [float(v[0]) for v in E.project(c, P)]
        if z > 0 and t < 1.9: spark(img, x, y, 1.1 * (1 - float(sm((t - 1.2) / .6))), (.80, .90, 1), 1.5)
        img = Z.E.post(img, seed=int(t * 30), expo=1.05, bloom=.40, thr=.95, sat=1.06, vig=.26, grain=.006)
    L = {}
    if g > 0:
        q, L = heaven(land, t, glow_=1.0); q = plate(q, land); frost(q, t); q = post(q, t); img = q if g >= 1 else np.clip(img ** 2.2 * (1 - g) + q ** 2.2 * g, 0, 1) ** (1 / 2.2)
    L['g'] = g; return img, L
# ---------------------------------------------------------------- 28,95…30,95: від людей угору — Капелла майже над головою
def over(t):
    u = ease((t - 28.9) / 1.75); az = 141 - 6 * u; c = cam(az, 17 + 51 * u, 58 + 6 * u, 0.0); img, L = heaven(c, t); Z.figure(img, rot(c), 'Aur', .30 * ease((t - 29.7) / .6)); img = plate(img, c); return post(img, t), L
# ---------------------------------------------------------------- 36,55…45: небо, де біля зір стоїть їхній вік
AGES = (('Сіріус', 0), ('Проціон', 0), ('Поллукс', 0), ('Кастор', 0))
def ages():
    """зорі до 100 світлових років у полі зору: (вік, напрямок, зоряна величина)"""
    def g(): q = np.load(os.path.join(HERE, 'hip3d.npz')); d = np.linalg.norm(q['p'], axis=1); k = np.nonzero((d < 101) & (q['m'] < 5.3))[0]; return [(float(d[i]), (q['p'][i] / d[i]).astype(float), float(q['m'][i]), int(q['hip'][i])) for i in k]
    return memo('ages', g)
def fin(t):
    u = ease((t - 36.3) / 4.6); c = cam(138.6 - 2.4 * u, 26.6 + 2.4 * u, 77 + 2.0 * u); img, L = heaven(c, t); img = plate(img, c); frost(img, t); s = rot(c); o = []
    for d, v, m, h in ages():
        x, y, z = [float(q[0]) for q in E.project(s, s[0] + v * 1e9)]
        if z > 0 and 30 < x < W - 30 and 60 < y < H * .64: o.append([round(d, 2), round(x, 1), round(y, 1), round(m, 2), h])
    L['ages'] = o; return post(img, t, expo=1.22), L
if __name__ == '__main__':
    import time; a = []
    for q in sys.argv[2:]:
        n, t = q.split(':'); t0 = time.time(); i = globals()[n](float(t))[0]; print(q, round(time.time() - t0, 1), 'с', flush=True); i = cv2.resize(E.to_u8(i)[..., ::-1].copy(), (432, 768), interpolation=cv2.INTER_AREA); cv2.putText(i, q, (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
    n = 5; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 91])

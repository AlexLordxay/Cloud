# «Останній захід Сонця 2026»: увесь фільм по секундах голосу. З videos/tools:
#   python3 scenes/lastsunset/film.py t1 t2 …        проби -> work/lastsunset/test/
#   python3 scenes/lastsunset/film.py range t0 t1    кадри -> work/lastsunset/frames (готові пропускаються)
import os, sys, math, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import evening as V
from evening import E, AU, W, H, F3, K
from scipy.interpolate import PchipInterpolator, CubicSpline
LAB = {}; MEM = {}; nrm = E.nrm; sm = E.sm
CITY = {'Луганськ': (48.574, 39.307), 'Харків': (49.993, 36.231), 'Дніпро': (48.464, 35.046), 'Київ': (50.450, 30.523), 'Сімферополь': (44.948, 34.104), 'Одеса': (46.482, 30.723), 'Львів': (49.840, 24.030), 'Ужгород': (48.621, 22.288)}
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def pk(t, ks): a = np.array(ks, float); return PchipInterpolator(a[:, 0], a[:, 1:])(np.clip(t, a[0, 0], a[-1, 0]))
def cs(t, ks): a = np.array(ks, float); return CubicSpline(a[:, 0], a[:, 1:], bc_type='clamped')(np.clip(t, a[0, 0], a[-1, 0]))
# ------------------------------------------------------------------ політ за вечором (6,1…37,6)
UTK = ((5.6, 13.44), (8.6, 13.64), (12.0, 13.675), (16.5, 13.745), (19.4, 13.945), (22.4, 14.100), (25.0, 14.235), (27.9, 14.370), (30.7, 14.585), (34.4, 14.785), (35.6, 14.88), (38.6, 15.60))      # год. UT: захід у місті — на його імені
CAM = ((5.0, 51.6, 51.2, 1180), (8.9, 51.6, 48.6, 900), (13.0, 52.6, 46.4, 600), (17.2, 52.9, 44.4, 580), (20.3, 52.7, 42.4, 600), (23.2, 52.5, 40.5, 620), (25.9, 52.0, 39.4, 640), (28.7, 51.8, 37.8, 640), (31.5, 51.7, 35.3, 600), (34.6, 51.4, 33.4, 590), (39.6, 51.0, 31.6, 720))
TGT = ((5.0, 47.8, 34.6), (7.4, 47.9, 35.9), (10.6, 48.5, 37.2), (13.6, 49.5, 36.6), (16.0, 49.75, 35.7), (18.75, 49.75, 35.3), (18.8, 48.3, 34.4), (21.75, 48.3, 34.0), (21.8, 50.0, 30.1), (24.25, 49.8, 30.3), (24.3, 45.0, 33.2), (27.05, 45.1, 33.0), (27.1, 46.4, 29.8), (29.95, 46.5, 29.4), (30.0, 49.5, 23.6), (32.95, 49.4, 23.2), (33.0, 48.5, 21.6), (40.0, 48.3, 21.0))
FOV = ((5.0, 52), (8.9, 50), (13.0, 56), (17.2, 52), (23.2, 51), (31.5, 50), (35.0, 50), (39.0, 54))
def smooth_track(ks, sg=.62): from scipy.ndimage import gaussian_filter1d; a = np.array(ks, float); T = np.arange(a[0, 0], a[-1, 0], 1 / 60); return T, np.stack([gaussian_filter1d(np.interp(T, a[:, 0], a[:, i]), sg * 60, mode='nearest') for i in range(1, a.shape[1])], 1)
def tgt(t): T, g = MEM.setdefault('tg', smooth_track(TGT)); return np.array([np.interp(t, T, g[:, i]) for i in range(2)])
def cam_fly(t):
    p = cs(t, CAM); g = tgt(t); o = AU.ll(p[0], p[1], p[2]); z = nrm(o); f = nrm(AU.ll(g[0], g[1]) - o); f = nrm(f + z * .27 * ease((t - 34.6) / 3.4)); d = .2; g1, g2 = tgt(t - d), tgt(t + d); f1, f2 = nrm(AU.ll(*g1) - o), nrm(AU.ll(*g2) - o); yaw = float(np.dot(np.cross(f1, f2), z)) / (2 * d); return E.cam_dir(o, f, z, float(cs(t, FOV)[0]), -.32 * yaw)
def fly(t):
    ut = float(pk(t, UTK)[0]); img, c, s, m = V.shot(cam_fly(t), ut, t); V.sun(img, c, s, m, .8); bd = float(np.interp(t, (6.2, 7.4, 11.5, 13.5), (0, 1, 1, 0)))
    if bd > 0: P = MEM.setdefault('ua', AU.ll(AU.UA[:, 1], AU.UA[:, 0], 1.0)); E.thread(img, c, P, .55 * bd, col=np.array([1.0, .86, .62]), sig=1.05, occ=[(np.zeros(3), E.RE - 6)])
    for n, (a, b) in CITY.items():
        P = AU.ll(a, b, .2); x, y, z = E.project(c, P); vis = float((c[0] - P) @ P) > 0
        if vis and z[0] > 0: LAB[n] = [float(x[0]) * 1080 / W, float(y[0]) * 1920 / H, float(V.sun_alt(a, b, s))]
    LAB['ut'] = ut; return E.post(img, seed=int(t * 30), expo=1.12, bloom=.20, thr=1.0, sat=1.10, vig=.28, grain=.006)
# ------------------------------------------------------------------ світанок з орбіти (37,1…40,6): Сонце виходить з-за краю Землі, ранок іде зі сходу
def dawn_orbit(t):
    u = (t - 36.8) / 4.0; ut = 24 + 3.62 + 1.78 * (.25 * u + .75 * ease(u ** .9)); la, lo = 50.4 - .5 * u, 23.6 + 1.6 * u; o = AU.ll(la, lo, 470 - 30 * u); z = nrm(o); a = math.radians(la); l = math.radians(lo); e = np.array([-math.sin(l), math.cos(l), 0]); n = np.cross(z, e); az = math.radians(119 - 4 * u); pt = math.radians(-20.5 - 2.0 * u); f = (e * math.sin(az) + n * math.cos(az)) * math.cos(pt) + z * math.sin(pt); c = E.cam_dir(o, f, z, 58, -.05 + .05 * u)
    img, c, s, m = V.shot(c, ut, t, night_k=1.6, lights=.85, stars=.45); r = V.sun(img, c, s, m, .85, 1.15); LAB['ut'] = ut; LAB['sun'] = r and [float(v) for v in r]; return E.post(img, seed=int(t * 30), expo=1.15, bloom=.34, thr=.95, sat=1.10, vig=.28, grain=.006)
def sunset(t): import zakhid; return zakhid.frame(t)
def dawn(t): import ranok; return ranok.frame(t)
XF = .5
S = [(-1, 5.75, sunset), (5.75, 37.05, fly), (37.05, 40.35, dawn_orbit), (40.35, 60, dawn)]      # межі — середини переходів
def frame(t):
    LAB.clear()
    for i, (a, b, f) in enumerate(S):
        if a <= t < b:
            for j, e in ((i - 1, a), (i + 1, b)):
                if 0 <= j < len(S) and abs(t - e) < XF / 2: w = sm((t - e) / XF + .5); p, q = (S[j][2], f) if j < i else (f, S[j][2]); x = p(t) ** 2.2; y = q(t) ** 2.2; return np.clip(x * (1 - w) + y * w, 0, 1) ** (1 / 2.2)
            return f(t)
def write(t, d, q=95):
    img = E.to_u8(frame(t))[..., ::-1]; f = int(round(t * 30)); os.makedirs(d, exist_ok=True); cv2.imwrite(os.path.join(d, f'f_{f:05d}.jpg'), img, [1, q]); L = os.path.join(K, 'lab'); os.makedirs(L, exist_ok=True); json.dump(LAB, open(os.path.join(L, f'{f:05d}.json'), 'w'), ensure_ascii=False); return img
if __name__ == '__main__':
    if sys.argv[1] == 'sheet':      # контактний аркуш: sheet out.jpg t…
        a = []
        for t in map(float, sys.argv[3:]):
            i = cv2.resize(E.to_u8(frame(t))[..., ::-1].copy(), (324, 576), interpolation=cv2.INTER_AREA)
            for n in CITY:
                if n in LAB: x, y, al = LAB[n]; q = (int(x * .3), int(y * .3)); cv2.circle(i, q, 4, (80, 255, 255) if al < -.83 else (80, 80, 255), 1); cv2.putText(i, {'Луганськ': 'Lu', 'Харків': 'Kha', 'Дніпро': 'Dn', 'Київ': 'Ky', 'Сімферополь': 'Si', 'Одеса': 'Od', 'Львів': 'Lv', 'Ужгород': 'Uz'}[n], (q[0] + 6, q[1]), 0, .4, (255, 255, 255), 1)
            cv2.putText(i, f"{t:.1f} {LAB.get('ut', 0) + 2:.2f}", (6, 16), 0, .45, (255, 255, 255), 1); a.append(i)
        n = 6; a += [np.zeros_like(a[0])] * (-len(a) % n); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(a[k:k + n]) for k in range(0, len(a), n)]), [1, 90])
    elif sys.argv[1] == 'range':
        d = os.path.join(K, 'frames')
        for f in range(int(round(float(sys.argv[2]) * 30)), int(round(float(sys.argv[3]) * 30))):
            if not os.path.exists(os.path.join(d, f'f_{f:05d}.jpg')): write(f / 30, d)
        print('ok', *sys.argv[2:])
    else: [write(float(t), os.path.join(K, 'test')) for t in sys.argv[1:]]

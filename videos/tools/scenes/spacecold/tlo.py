# Земля з орбіти для кожної сцени (рушій lastsunset/evening.py): view(shot, t) — камера й час; bg(shot, t) — кадр; env(shot, t) — відблиски довкола. Час t — секунди відео
#   python3 scenes/spacecold/tlo.py env   |  tlo.py <shot> <t> <out.jpg>   |  tlo.py range <shot> t0 t1 -> work/spacecold/bg/<shot>/f_%05d.npy
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'spacecold'); F3 = np.float32; LS = os.path.join(HERE, '..', 'lastsunset'); sys.path.insert(0, LS); os.makedirs(K, exist_ok=True)
def _soft():
    """той самий рушій Землі, але з м'якими краями хмар (evening_s.py у work/)"""
    p = os.path.join(K, 'evening_s.py'); s = open(os.path.join(LS, 'evening.py')).read().replace('os.path.dirname(os.path.abspath(__file__))', repr(os.path.abspath(LS)), 1)
    for a, b in (('cl(C, ca, co, 1.0, fp)', 'cl(C, ca, co, .42, fp)'), ('co + se / sl * w1 / cs, 1.0, fp)', 'co + se / sl * w1 / cs, .42, fp)'), ('cc = smooth(.08, .80, c0)', 'cc = smooth(.05, 1.0, c0)')): assert s.count(a) == 1, a; s = s.replace(a, b)
    a = "np.load(os.path.join(K, 'cld.npy'))"; assert s.count(a) == 1; s = s.replace(a, 'cv2.GaussianBlur(' + a + ', (0, 0), 2.6)')
    if not os.path.exists(p) or open(p).read() != s: open(p, 'w').write(s)
    sys.path.insert(0, K)
_soft()
def ez(x): x = min(1.0, max(0.0, x)); return x * x * x * (x * (6 * x - 15) + 10)
# lat, lon, висота, азимут, нахил, поле зору, крен, UT
VIEW = {
    'gachok': lambda t: (50.2, 24.5 + .05 * t, 430, 119 - 2.0 * ez((t - 3) / 7), -14.5 + 5.5 * ez((t - 3.2) / 7), 50, -.10 + .05 * ez((t - 3) / 7), 28.70 + .0022 * t),
    'shlem': lambda t: (46.5, 27.0 + .06 * (t - 10), 430, 20, -9, 50, .06, 10.4),
    'noch': lambda t: (43.6, 29.5 + .25 * (t - 35), 620, 12, -27, 50, .05, 10.8 + 7.6 * min(1, max(0, (t - 35.3) / 5.6))),
    'podykh': lambda t: (46.5, 29.0, 430, 2, -11, 50, -.05, 14.20),
    'vody': lambda t: (46.2, 21.0 + .28 * (t - 60), 430, 62, -17.5, 50, .09, 7.9),
    'termos': lambda t: (48.6, 23.0 + .10 * (t - 19), 430, 100, -13.5, 50, -.13, 28.80)}
KW = {'gachok': dict(night_k=1.9, lights=1.1, stars=.55), 'termos': dict(night_k=1.9, lights=1.1, stars=.5), 'noch': dict(night_k=2.0, lights=1.15, stars=.35), 'shlem': dict(stars=.10), 'podykh': dict(stars=.12, night_k=1.0), 'vody': dict(stars=.06)}
def cam(shot, t):
    import evening_s as V; v = VIEW[shot](t); c = V.view(*v[:7]); s, _ = V.sun_dir(v[7]); n = lambda q: np.asarray(q, float) / np.linalg.norm(q); f, r, u = n(c[1]), n(c[2]), n(c[3]); return c, v[7], np.array([s @ r, s @ f, s @ u]), s
def bg(shot, t):
    import evening_s as V; c, ut, S, s = cam(shot, t); img, c, s, m = V.shot(c, ut, t, **KW[shot]); r = V.sun(img, c, s, m, 1.0, 1.1); return img
def dirs(N, M): a = (np.arange(M) + .5) / M * 2 * np.pi - np.pi; e = np.pi / 2 - (np.arange(N) + .5) / N * np.pi; A, B = np.meshgrid(a, e); return np.stack([np.sin(A) * np.cos(B), np.cos(A) * np.cos(B), np.sin(B)], -1)
def env(shot, t, name=None):
    import evening_s as V, cv2; c, ut, S, s = cam(shot, t); N = 768; EN = np.zeros((N, 2 * N, 3), F3); D = dirs(N, 2 * N); n = lambda q: np.asarray(q, float) / np.linalg.norm(q); o, f, rt, u = np.asarray(c[0], float), n(c[1]), n(c[2]), n(c[3]); Q = 1024
    for ax in range(3):
        for sg in (1, -1):
            q = np.zeros(3); q[ax] = sg; up = np.array([0, 0, 1.]) if ax != 2 else np.array([0, 1., 0]); ri = np.cross(q, up); up = np.cross(ri, q); w = lambda v: rt * v[0] + f * v[1] + u * v[2]; im = np.zeros((Q, Q, 4), F3); g = lambda v: np.ascontiguousarray(np.asarray(v, float))
            V.k_ground(im, g(o), g(w(q)), g(w(ri)), g(w(up)), Q / 2, g(s), V.TT(), V.mips('land'), V.mips('hgt'), V.mips('glow'), V.clouds(), 20.0, .52, .85, 2.2, .92, .075, .0016, .8)
            z = D @ q; M = z >= np.abs(D).max(-1) - 1e-9; zz = np.where(M, z, 1); x = np.clip((D @ ri) / zz * Q / 2 + Q / 2, 0, Q - 1).astype(int); y = np.clip(Q / 2 - (D @ up) / zz * Q / 2, 0, Q - 1).astype(int); EN[M] = im[y, x, :3][M]
    np.savez(os.path.join(K, f'env_{name or shot}.npz'), env=np.clip(EN, 0, 30)); cv2.imwrite(os.path.join(K, f'env_{name or shot}.jpg'), np.clip(EN[..., ::-1], 0, 1) ** .45 * 255)
if __name__ == '__main__':
    import cv2, time
    if sys.argv[1] == 'env': [env(n, t, k) for n, t, k in (('gachok', 0, None), ('shlem', 11, None), ('noch', 35.5, 'noch'), ('noch', 40.8, 'noch2'), ('podykh', 44, None), ('vody', 63, None), ('termos', 21, None))]
    elif sys.argv[1] == 'range':
        d = os.path.join(K, 'bg', sys.argv[2]); os.makedirs(d, exist_ok=True)
        for f in range(round(float(sys.argv[3]) * 30), round(float(sys.argv[4]) * 30)):
            p = os.path.join(d, f'f_{f:05d}.npy')
            if not os.path.exists(p): np.save(p + '.tmp.npy', bg(sys.argv[2], f / 30).astype(np.float16)); os.replace(p + '.tmp.npy', p)
        print('ok')
    else:
        import evening_s as V; E = V.E; q = time.time(); a = bg(sys.argv[1], float(sys.argv[2])); print('кадр', round(time.time() - q, 1), cam(sys.argv[1], float(sys.argv[2]))[2]); cv2.imwrite(sys.argv[3], cv2.resize(E.to_u8(E.post(a, expo=1.15, bloom=.3, thr=.95, sat=1.08, vig=.25, grain=0))[..., ::-1], None, fx=.3, fy=.3, interpolation=cv2.INTER_AREA))

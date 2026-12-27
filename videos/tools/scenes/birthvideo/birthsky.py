# Небо й повітря останнього кадру: справжні зорі над Чернівцями 6.01.1999 21:00 (погляд на південь), сніг, сяйво ліхтарів
import math, numpy as np, eng as E, nycam as N, nycomp as C, maternity as M
F3 = np.float32
def cam(q): return E.cam_dir(q[0], q[1], (0, 0, 1), q[4])
def sky(q):
    c = cam(q); R = N.hor2eq(185, (1999, 1, 6, 19, 0, 0), 48.29, 25.94); s = (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4]); img = np.zeros((E.H, E.W, 3), F3); E.sky(img, s, gain=.9, band=1.2); yy = np.linspace(0, 1, E.H, dtype=F3)[:, None, None]; return img + F3((.005, .010, .028)) * (1 - yy) + F3((.030, .042, .075)) * yy
def fx(img, q):
    c = cam(q); H, W = E.H, E.W; yy, xx = np.mgrid[:H, :W].astype(F3)
    for p, r, g, col in ((M.ORB, 1.12, .13, (1, .60, .24)), ((-5.4, 19.5, 4.15), .30, .10, (1, .58, .24)), ((5.4, 19.5, 4.15), .30, .10, (1, .58, .24)), ((-5.2, 9.5, 4.15), .30, .10, (1, .58, .24)), ((0, M.WY - .3, 1.2 + M.FH + 2.15), .9, .10, (1, .62, .28))):
        x, y, z = E.project(c, np.array(p, float)); R = c[4] * r / float(z[0]); d = np.hypot(xx - float(x[0]), yy - float(y[0])) / R; img = img + (np.where(d > 1, g * np.exp(-(d - 1) / .35) + g * .32 * np.exp(-(d - 1) / 2.6), 0))[..., None].astype(F3) * F3(col)
    r = np.random.default_rng(8); n = 1500; Y = 1.6 + 27 * r.random(n) ** 1.3; X = r.uniform(-1, 1, n) * Y * .42; Z = 1.7 + Y * r.uniform(-.35, .9, n); x, y, z = E.project(c, np.stack([X, Y, Z], 1)); P = np.stack([X, Y, Z], 1); l = .035 + sum(k / (a + ((P - np.array(p)) ** 2).sum(1)) for p, k, a in ((M.ORB, 3.2, 3.0), ((-5.4, 19.5, 4.1), 1.0, 1.5), ((5.4, 19.5, 4.1), 1.0, 1.5), ((-5.2, 9.5, 4.1), 1.0, 1.5))); E.points(img, x, y, np.clip(9.0 / Y, .75, 5.0), (np.clip(l, 0, .9) * np.clip(Y / 5, .25, 1))[:, None] * F3((1, .86, .70))); return img

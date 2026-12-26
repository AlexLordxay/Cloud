# Сіріус зблизька: біло-блакитна зоря A (1,7 радіуса Сонця, ~9900 K) і білий карлик B. Ілюстрація. python3 sirius.py out.jpg [t]
import os, sys, math, numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'year2026'), ('..', 'events2026', 'd3'), ('.',))]
import eng as E, nycomp as C
from eng import W, H
@nb.njit(parallel=True, fastmath=True)
def k_star(out, cx, cy, R, t):
    """поверхня: тонкі комірки з викривленням потоку, потемніння до краю; корона з променями"""
    Hh, Ww = out.shape[0], out.shape[1]
    for j in nb.prange(Hh):
        for i in range(Ww):
            x = (i + .5 - cx) / R; y = (cy - j - .5) / R; q = math.sqrt(x * x + y * y)
            if q < 1.004:
                z = math.sqrt(max(0.0, 1 - q * q)); lo = math.atan2(x, max(z, 1e-3)) + t * .02; la = math.asin(max(-1.0, min(1.0, y))); u = lo * 16; v = la * 16
                a = E.fbm2(u + 3, v + t * .05, 5); b = E.fbm2(u * 1.3 - 9, v * 1.3 + 7 - t * .04, 5); w = E.fbm2(u * 2.1 + 3.4 * a, v * 2.1 + 3.4 * b, 6); f = E.fbm2(u * 9 + 5 * b, v * 9 + 5 * a + t * .3, 4); c = .72 + .55 * (w - .42) + .42 * (f - .5); c = max(.35, c); ld = .30 + .70 * z ** .55; e = E.smooth(1.004, .994, q); L = c * ld * e * .95
                out[j, i, 0] += L * (.50 + .55 * c) * .92; out[j, i, 1] += L * (.72 + .35 * c) * 1.02; out[j, i, 2] += L * 1.45
            if q > .985:
                th = math.atan2(y, x); n = E.fbm2(math.cos(th) * 5 + 9 + t * .04, math.sin(th) * 5 + q * .7 - t * .10, 5); n2 = E.fbm2(math.cos(th) * 26 + 40, math.sin(th) * 26 + q * 1.5 - t * .2, 4); d = max(0.0, q - 1); g = .95 * math.exp(-d / .012) + .42 * math.exp(-d / (.05 + .28 * n * n)) * (.45 + 1.1 * n2) + .13 * math.exp(-d / .45) * (.5 + n)
                out[j, i, 0] += g * .34; out[j, i, 1] += g * .62; out[j, i, 2] += g * 1.25
def frame(t=2.5):
    img = np.zeros((H, W, 3), np.float32); o = E.cam_dir((0, 0, 0), E.radec(101.287 + 150, 20 + t * .3), (0, 0, 1), 50); E.sky(img, o, gain=.55, band=1.2); u = t / 5; k_star(img, 1010 - 60 * u, 1330 - 20 * u, 760.0 + 30 * u, t); C.star(img, 262 + 10 * u, 560 - 8 * u, 1.55, (.82, .91, 1.0)); return E.post(img, seed=int(t * 30), grain=.006, expo=1.15, bloom=.45, thr=.95, sat=1.12, vig=.2)
if __name__ == '__main__': cv2.imwrite(sys.argv[1], E.to_u8(frame(float(sys.argv[2]) if len(sys.argv) > 2 else 2.5))[..., ::-1], [1, 93])

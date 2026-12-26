# Збирання кадрів «Неба новорічної ночі»: Blender (EXR) + справжнє небо + мерехтіння Сіріуса, дим, іній у повітрі
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import sys, math, colorsys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'year2026'), ('..', 'events2026', 'd3'), ('.',))]
import eng as E, nycam as N
from eng import W, H, sm
def exr(p):
    import OpenEXR
    ch = OpenEXR.File(p, separate_channels=True).channels(); a = np.stack([np.asarray(ch[k].pixels, np.float32) for k in 'RGBA'], -1); return a if a.shape[:2] == (H, W) else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
def star(img, x, y, s, col, rays=1.0):
    """яскрава зоря як на фото: ядро, ореол, тонкі промені"""
    yy, xx = np.ogrid[:H, :W]; dx = (xx + .5 - x).astype(np.float32); dy = (yy + .5 - y).astype(np.float32); d2 = dx * dx + dy * dy; d = np.sqrt(d2) + .01; c = np.float32(col)
    g = 9 * np.exp(-d2 / (2 * (1.9 * s) ** 2)); h = .50 / (1 + (d / (9 * s)) ** 2.3) + .055 / (1 + (d / (55 * s)) ** 2.2); r = np.zeros_like(d)
    for a, L, w in ((0, 34, 1), (90, 34, 1), (45, 15, .5), (135, 15, .5)):
        q = math.radians(a + 8); u = dx * math.cos(q) + dy * math.sin(q); v = -dx * math.sin(q) + dy * math.cos(q); r += w * np.exp(-np.abs(u) / (L * s)) * np.exp(-(v / (1.15 * s)) ** 2)
    img += g[..., None] * (.6 + .4 * c) + (h * (.45 + .55 * c.mean()) + 0)[..., None] * c + (r * .8 * rays)[..., None] * c
def twinkle(t, k=1.0):
    """мерехтіння Сіріуса: різні кольори спалахують не одночасно (дисперсія в повітрі)"""
    r = np.random.default_rng(7); v = []
    for ch in range(3): v.append(1 + .55 * k * sum(math.sin(t * f + p) for f, p in zip(r.uniform(9, 34, 4), r.uniform(0, 6.3, 4))) / 2.0)
    return np.clip(np.array(v), .22, 2.2)
def smoke(img, c, pos, t, seed):
    """дим із комина: м'які клуби, що тануть угорі"""
    x, y, z = E.project(c, np.array(pos)); x, y = float(x[0]), float(y[0]); k = c[4] / float(z[0]); lay = np.zeros((H // 2, W // 2), np.float32); r = np.random.default_rng(seed); n = 46; age0 = r.uniform(0, 1, n)
    for i in range(n):
        q = (age0[i] + t / 9.0) % 1.0; h = 15.0 * q; dx = 3.2 * q ** 1.6 + .9 * q * math.sin(q * 7 + seed + t * .3) + r.normal(0, .35) * q; s = (.20 + 1.15 * q) * k / 2; cx, cy = (x + dx * k) / 2, (y - h * k) / 2; R = int(3 * s) + 2; x0, x1, y0, y1 = int(max(0, cx - R)), int(min(W // 2, cx + R)), int(max(0, cy - R)), int(min(H // 2, cy + R))
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]; lay[y0:y1, x0:x1] += .34 * (1 - q) ** 1.5 * min(1, q * 9 + .25) * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * s * s))
    a = (1 - np.exp(-cv2.resize(lay, (W, H))))[..., None]; g = np.exp(-np.maximum(0, y - np.arange(H)) / (4.0 * k))[:, None, None].astype(np.float32); return img * (1 - a) + a * (np.float32((.034, .048, .085)) + g * np.float32((.06, .036, .020)))
def village(p, t, tw=1.0):
    c = E.cam_dir(*[np.array(v, float) for v in N.cam_vil(t)[:3]], N.cam_vil(t)[3]); R = N.hor2eq(); s = (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4]); img = np.zeros((H, W, 3), np.float32); E.sky(img, s, gain=1.05, band=1.5)
    yy = np.arange(H); xx = np.arange(W); al = np.degrees(np.arcsin(np.clip((c[1][2] + (-(yy + .5 - H / 2) / c[4]) * c[3][2]) / np.sqrt(1 + ((yy + .5 - H / 2) / c[4]) ** 2), -1, 1)))[:, None, None].astype(np.float32); ext = np.clip(al / 14, .12, 1) ** .6; e = np.exp(-np.clip(al, 0, 90) / 13)
    img = img * ext + (np.float32((.0035, .0075, .021)) * (1 - e) + np.float32((.020, .040, .078)) * e)
    v = E.radec(101.287, -16.716); x, y, z = E.project(s, s[0] + v * 1e6); star(img, float(x[0]), float(y[0]), 1.9, (.62, .80, 1.0) * twinkle(t, tw))
    for ra, de, sz, col in ((88.793, 7.407, .82, (1, .62, .34)), (78.634, -8.202, .88, (.66, .82, 1)), (83.858, -5.910, .35, (1, .6, .8)), (84.053, -1.202, .55, (.65, .8, 1)), (85.190, -1.943, .55, (.65, .8, 1)), (83.002, -.299, .52, (.65, .8, 1)), (81.283, 6.350, .55, (.68, .82, 1)), (86.939, -9.670, .52, (.65, .8, 1)), (114.825, 5.225, .8, (1, .95, .85)), (104.656, -28.972, .6, (.65, .8, 1)), (107.098, -26.393, .5, (1, .95, .8))):
        x, y, z = E.project(s, s[0] + E.radec(ra, de) * 1e6)
        if z[0] > 0: star(img, float(x[0]), float(y[0]), sz, col, .5)
    a = exr(p); A = np.clip(a[..., 3:], 0, 1); img = img * (1 - A) + np.maximum(a[..., :3], 0) * 1.0
    from village_xy import CH
    for i, q in enumerate(CH[:6]): img = smoke(img, c, q, t, i)
    r = np.random.default_rng(3); n = 240; dp = r.uniform(.3, 2, n); E.points(img, (r.uniform(0, W, n) + 9 * np.sin(t + r.uniform(0, 6, n)) + t * 8 * dp) % W, (r.uniform(0, H, n) + t * 38 * dp) % H, .8 + 1.1 * dp, (r.uniform(.02, .12, n))[:, None] * np.float32((.8, .9, 1)))      # паморозь
    return E.post(img, seed=int(t * 30), grain=.007, expo=1.25, bloom=.55, thr=.75, sat=1.12, vig=.25)
if __name__ == '__main__': cv2.imwrite(sys.argv[2], E.to_u8(village(sys.argv[1], float(sys.argv[3])))[..., ::-1], [1, 93])

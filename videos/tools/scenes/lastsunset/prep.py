# «Останній захід Сонця 2026»: карти регіону 0…60° сх. д., 30…70° пн. ш. (463 м/піксель) -> work/lastsunset/{day,night,hgt}{0..6}.npy
#   NASA Blue Marble (грудень) і Black Marble 2016 — плитка C1; висоти — Terrain Tiles (terrarium, AWS), z=8
import os, sys, math, io, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
import subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'lastsunset'); M = os.path.join(K, 'maps')
LO0, LO1, LA0, LA1, PD = 0, 60, 30, 70, 240
def sv(n, a): np.save(os.path.join(K, n + '.npy'), np.ascontiguousarray(a)); print(n, a.shape, a.dtype, flush=True)
def half(a): return cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA)
def crop(f, fl): os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 40); a = cv2.imread(os.path.join(M, f), fl); return a[(90 - LA1) * PD:(90 - LA0) * PD, LO0 * PD:LO1 * PD]
def day():
    a = crop('day_C1.jpg', cv2.IMREAD_COLOR)[..., ::-1]
    for l in range(7): sv(f'day{l}', a); a = half(a)
def night():
    n = crop('night_C1.jpg', cv2.IMREAD_COLOR).astype(np.float32).max(-1) / 255; n = np.clip(n - .06, 0, 1) / .94; a = n ** 2.2
    for l in range(7): sv(f'night{l}', (np.clip(a, 0, 1) * 65535).astype(np.uint16)); a = half(a)
def tile(q):
    z, x, y = q; p = os.path.join(M, 't', f'{z}_{x}_{y}.png')
    for i in range(8):
        if os.path.exists(p) and cv2.imread(p) is not None: return q
        subprocess.run(['curl', '-s', '--retry', '3', '--retry-all-errors', '-o', p, f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'])
    raise SystemExit(f'нема плитки {q}')
def hgt(z=8):
    os.makedirs(os.path.join(M, 't'), exist_ok=True); n = 2 ** z; X = lambda lo: (lo + 180) / 360 * n; Y = lambda la: (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n
    x0, x1, y0, y1 = int(X(LO0)), int(X(LO1 - 1e-6)), int(Y(LA1)), int(Y(LA0)); T = [(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]; print(len(T), 'плиток', flush=True)
    with ThreadPoolExecutor(12) as e: list(e.map(tile, T))
    big = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
    for z, x, y in T: a = cv2.imread(os.path.join(M, 't', f'{z}_{x}_{y}.png'))[..., ::-1].astype(np.float32); big[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    w, h = (LO1 - LO0) * PD, (LA1 - LA0) * PD; lo = LO0 + (np.arange(w) + .5) / PD; la = LA1 - (np.arange(h) + .5) / PD
    mx = ((lo + 180) / 360 * n - x0) * 256 - .5; my = ((1 - np.arcsinh(np.tan(np.radians(la))) / np.pi) / 2 * n - y0) * 256 - .5
    o = np.empty((h, w), np.float32)
    for j in range(0, h, 1200): jj = slice(j, min(h, j + 1200)); o[jj] = cv2.remap(big, np.broadcast_to(mx[None], (len(la[jj]), w)).astype(np.float32), np.broadcast_to(my[jj, None], (len(la[jj]), w)).astype(np.float32), cv2.INTER_CUBIC)
    a = np.maximum(o, 0)
    for l in range(7): sv(f'hgt{l}', a.astype(np.float32)); a = half(a)
def sn_h(h): return (h - 700) / 700      # у горах — сніг вище ~900 м
def land_(f, n, hg):
    mx, mn = f.max(-1), f.min(-1); sat = (mx - mn) / np.maximum(mx, 1); h, w = mx.shape
    wat = ((f[..., 2] > f[..., 0] * 1.25) & (f[..., 2] >= f[..., 1] * .98) & (sat > .25)) | ((f[..., 1] > f[..., 0] * 1.35) & (f[..., 0] < 45) & (f[..., 1] < 75) & (f[..., 2] > f[..., 0] * .9)); wat |= (hg < 1.5) & (f[..., 1] > f[..., 0] * 1.12) & (f[..., 1] > f[..., 2] * .9) & (sat > .22); wat = cv2.medianBlur(wat.astype(np.uint8) * 255, 3)
    sn = np.clip((mn - 85) / 80, 0, 1) * (wat < 128); d4 = lambda z, sg, k=8: cv2.resize(cv2.GaussianBlur(cv2.resize(z, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA), (0, 0), sg), (w, h), interpolation=cv2.INTER_CUBIC)
    wd = d4((wat < 128).astype(np.float32), 5) + .02; cov = np.clip(d4(sn.astype(np.float32), 5) / wd, 0, 1); cov = np.clip(cov * 1.05 + .55 * (np.clip(sn_h(hg), 0, 1)), 0, 1); m = np.clip((cov + (n - .5) * 2.6 * np.sqrt(np.clip(cov * (1.15 - cov), 0, 1)) - .30) / .42, 0, 1); m = m * m * (3 - 2 * m) * (wat < 128)      # сніг: рвані природні межі
    q = ((1 - np.clip(sn * 3, 0, 1)) * (wat < 128) + 1e-3).astype(np.float32); gs = lambda z: cv2.resize(cv2.GaussianBlur(cv2.resize(z, None, fx=.1, fy=.1, interpolation=cv2.INTER_AREA), (0, 0), 4), (w, h), interpolation=cv2.INTER_LINEAR)
    soil = gs(f * q[..., None]) / gs(q)[..., None]; bare = f * q[..., None] + soil * (1 - q[..., None]); bl = np.clip(bare.mean(-1) / 62, .35, 1.25); wh = ((.62 + .36 * np.minimum(bl, 1.05)) * (.90 + .34 * (n - .5)))[..., None] * np.array([226, 231, 238], np.float32)
    o = bare * (1 - m[..., None]) + wh * m[..., None]; o = np.where((wat > 127)[..., None], np.minimum(f, np.array([16, 38, 62], np.float32)), o); return np.concatenate([np.clip(o, 0, 255), wat[..., None].astype(np.float32)], -1).astype(np.uint8)
def land():
    """поверхня без смуг супутникових проходів: RGB + вода в 4-му каналі -> land{l}.npy (смугами — щоб вистачило пам'яті)"""
    a = np.load(os.path.join(K, 'day0.npy'), mmap_mode='r'); hg = np.load(os.path.join(K, 'hgt0.npy'), mmap_mode='r'); h, w = a.shape[:2]; r = np.random.default_rng(2); N = [(r.random((x, int(x * 1.5))).astype(np.float32), g) for x, g in ((40, .22), (130, .22), (420, .20), (1400, .19), (4200, .17))]; out = np.empty((h, w, 4), np.uint8)
    for j in range(0, h, 1200):
        a0, a1 = max(0, j - 160), min(h, j + 1360); yy = (np.arange(a0, a1) + .5) / h; n = 0
        for g, k in N: gh, gw = g.shape; n = n + k * cv2.remap(g, np.broadcast_to(((np.arange(w) + .5) / w * gw - .5)[None].astype(np.float32), (a1 - a0, w)).copy(), np.broadcast_to((yy * gh - .5)[:, None].astype(np.float32), (a1 - a0, w)).copy(), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        o = land_(np.asarray(a[a0:a1]).astype(np.float32), n, np.asarray(hg[a0:a1])); out[j:min(h, j + 1200)] = o[j - a0:j - a0 + min(1200, h - j)]
    for l in range(7): sv(f'land{l}', out); out = half(out)
def lights():
    """міські вогні — окремими точками: місце (lat, lon), сила; випадково всередині пікселя карти"""
    a = np.load(os.path.join(K, 'maps', 'n0.npy')) if os.path.exists(os.path.join(K, 'maps', 'n0.npy')) else crop('night_C1.jpg', cv2.IMREAD_COLOR).astype(np.float32); r_ = np.random.default_rng(1); v = a.max(-1) / 255; bg = cv2.GaussianBlur(v, (0, 0), 40); v = np.clip(v - .30, 0, 1) / .70; h, w = v.shape
    out = []; core = cv2.GaussianBlur(v, (0, 0), 7); wide = cv2.GaussianBlur(v, (0, 0), 18)      # центр яскравіший за околиці
    def nz(f): G = r_.random((int(h * f), int(w * f))).astype(np.float32); return cv2.resize(cv2.GaussianBlur(G, (0, 0), 1.0), (w, h), interpolation=cv2.INTER_CUBIC) - .5
    vein = np.zeros_like(v)
    for f, g in ((.30, 1.0), (.16, 1.0), (.42, .7)): vein = np.maximum(vein, g * np.exp(-(nz(f) / .022) ** 2))      # магістралі
    big = np.clip(core * 1.6, 0, 1)
    for q in range(3):
        pr = v * (1 - big) + big * v * (.045 + .62 * vein ** 1.4); j, i = np.nonzero(r_.random(v.shape) < np.clip(pr * (1, .5, .5)[q], 0, 1)); L = v[j, i] * r_.lognormal(-.6, .95, len(j)) * (.30 + 1.1 * core[j, i] ** 1.3 + 2.2 * wide[j, i] ** 2); out.append(np.stack([LA1 - (j + r_.random(len(j))) / PD, LO0 + (i + r_.random(len(i))) / PD, L, r_.random(len(j))], 1).astype(np.float32))
    o = np.concatenate(out); k = (o[:, 1] > 8) & (o[:, 1] < 52) & (o[:, 0] > 36); o = o[k]; sv('pts', o); v2 = cv2.GaussianBlur(v ** 1.5, (0, 0), 1.0)
    for l in range(7): sv(f'glow{l}', (np.clip(v2, 0, 1) * 65535).astype(np.uint16)); v2 = half(v2)
def cld():
    """умовні хмари: фронти, «баранці» й тонкі пера, витягнуті вітром; над містами — просвіти"""
    h, w = 3000, 4500; r = np.random.default_rng(11); yy, xx = np.mgrid[:h, :w].astype(np.float32); lon = LO0 + (xx + .5) / 75; lat = LA1 - (yy + .5) / 75; X = lon * np.cos(np.radians(lat)); Y = lat
    def ns(x, y, o=6, g=.52):
        t = 0; a = 1; q = 0
        for k in range(o): G = r.random((256, 256)).astype(np.float32); t = t + a * cv2.remap(G, (x * 2 ** k) % 256, (y * 2 ** k) % 256, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP); q += a; a *= g
        return t / q
    u, v = ns(X * .10, Y * .10, 4) - .5, ns(X * .10 + 9, Y * .10 + 4, 4) - .5; x, y = X + 6 * u, Y + 6 * v; a, b = -x * .50 + y * .866, x * .866 + y * .50      # вісь вітру пд.-зх. -> пн.-сх.
    big = ns(a * .17, b * .27, 5); mid = ns(a * .95 + 3, b * 1.35, 7, .60); cells = np.abs(2 * ns(X * 2.6 + 4 * u, Y * 2.6 + 4 * v, 4, .55) - 1); ci = ns(a * .7 + 7, b * 4.0, 6, .62)
    d = np.clip((big - .52) * 5.2 + (mid - .5) * 3.0, 0, 1) ** 1.1 * (.55 + .8 * cells) + np.clip((ci - .56) * 2.6, 0, .4) * np.clip((big - .40) * 6, 0, 1) * .8
    C = ((50.45, 30.52, 1.5), (49.84, 24.03, 1.1), (49.99, 36.23, 1.2), (46.48, 30.73, 1.2), (48.46, 35.04, 1.2), (44.95, 34.10, 1.3), (48.62, 22.29, 1.0), (48.57, 39.31, 1.2)); k = np.ones_like(d)
    for la, lo, q in C: k *= 1 - .93 * np.exp(-(((lat - la) ** 2 + ((lon - lo) * .66) ** 2) / (q * .85) ** 2) ** .9)
    ua = np.exp(-(((lon - 31) / 9.5) ** 2 + ((lat - 48.4) / 3.6) ** 2) ** 2); d = d * k * (1 - .62 * ua); sv('cld', (np.clip(d, 0, 1)).astype(np.float32)); cv2.imwrite(os.path.join(K, 'cld.jpg'), cv2.resize(np.clip(d, 0, 1) * 255, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA))
if __name__ == '__main__': [globals()[n]() for n in sys.argv[1:]]

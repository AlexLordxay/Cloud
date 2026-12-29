# Африка й Середземномор'я для сцени з тінню 2.08.2027: 0…60° сх. д., 0…50° пн. ш., 926 м/піксель (NASA Blue Marble, Terrain Tiles) -> work/samesize/t_{land,hgt,glow}{0..6}.npy, t_cld.npy
import os, sys, math, numpy as np, cv2; os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 40)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lastsunset')); import prep as P
K = os.path.join(HERE, '..', '..', 'work', 'samesize'); LS = P.M; LO0, LO1, LA0, LA1, PD = 0, 60, 0, 50, 120; F3 = np.float32
from concurrent.futures import ThreadPoolExecutor
def sv(n, a):
    for l in range(7): np.save(os.path.join(K, f't_{n}{l}.npy'), np.ascontiguousarray(a)); a = P.half(a)
def land(h):
    a = cv2.imread(os.path.join(LS, 'day_C1.jpg'))[(90 - LA1) * 240:(90 - LA0) * 240, LO0 * 240:LO1 * 240]; a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)[..., ::-1].astype(F3); w = ((a[..., 2] > a[..., 0] * 1.12) & (a[..., 2] > a[..., 1] * .92) & (h < 25)).astype(np.uint8) * 255; w = cv2.medianBlur(w, 5); a = np.where((w > 127)[..., None], np.minimum(a, F3((14, 36, 60))), a); sv('land', np.concatenate([np.clip(a, 0, 255), w[..., None].astype(F3)], -1).astype(np.uint8))
def hgt(z=7):
    n = 2 ** z; X = lambda lo: (lo + 180) / 360 * n; Y = lambda la: (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n; x0, x1, y0, y1 = int(X(LO0)), int(X(LO1 - 1e-6)), int(Y(LA1)), int(Y(LA0 + 1e-6)); T = [(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
    with ThreadPoolExecutor(12) as e: list(e.map(P.tile, T))
    b = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), F3)
    for _, x, y in T: a = cv2.imread(os.path.join(LS, 't', f'{z}_{x}_{y}.png'))[..., ::-1].astype(F3); b[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    w, h = (LO1 - LO0) * PD, (LA1 - LA0) * PD; lo = LO0 + (np.arange(w) + .5) / PD; la = LA1 - (np.arange(h) + .5) / PD; mx = ((lo + 180) / 360 * n - x0) * 256 - .5; my = ((1 - np.arcsinh(np.tan(np.radians(la))) / np.pi) / 2 * n - y0) * 256 - .5; o = cv2.remap(b, np.broadcast_to(mx[None], (h, w)).astype(F3), np.broadcast_to(my[:, None], (h, w)).astype(F3), cv2.INTER_CUBIC); return np.maximum(o, 0)
def cld():
    h, w = 2500, 3000; r = np.random.default_rng(5); yy, xx = np.mgrid[:h, :w].astype(F3); lon = LO0 + (xx + .5) / 50; lat = LA1 - (yy + .5) / 50; X = lon * np.cos(np.radians(lat)); Y = lat
    def ns(x, y, o=6, g=.55):
        t = 0; a = 1; q = 0
        for k in range(o): G = r.random((256, 256)).astype(F3); t = t + a * cv2.remap(G, (x * 2 ** k) % 256, (y * 2 ** k) % 256, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP); q += a; a *= g
        return t / q
    u, v = ns(X * .10, Y * .10, 4) - .5, ns(X * .10 + 9, Y * .10 + 4, 4) - .5; x, y = X + 6 * u, Y + 6 * v; d = np.clip((ns(x * .16, y * .22, 5) - .52) * 5 + (ns(x * .9, y * 1.1, 7, .6) - .5) * 3, 0, 1); tr = np.exp(-((lat - 6) / 6.5) ** 2); nm = np.exp(-((lat - 47) / 6) ** 2); d = d * np.clip(1.15 * tr + .8 * nm + .13, 0, 1); d[:, :1] = 0; np.save(os.path.join(K, 't_cld.npy'), np.clip(d, 0, 1).astype(F3))
if __name__ == '__main__': h = hgt(); land(h); sv('hgt', h.astype(F3)); sv('glow', np.zeros((6000, 7200), np.uint16)); cld(); print('карти готові')

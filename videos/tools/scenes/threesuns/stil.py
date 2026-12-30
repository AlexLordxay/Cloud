# Старий дубовий стіл під літописом: дошки по 22 см із річними кільцями, порами й потертостями. python3 scenes/threesuns/stil.py -> work/threesuns/stil.png, stil_h.png (x −70…70, y −40…70 см)
import os, numpy as np, cv2
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC
K = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'threesuns'); F3 = np.float32
X0, X1, Y0, Y1, PX = -70, 70, -40, 70, 32
def noise(g, x, y): n = 256; t = g.random((n, n)).astype(F3); return MC(t, [y % n, x % n], order=1, mode='grid-wrap')
def fbm(g, x, y, o=4): return sum(noise(g, x * 2 ** i + 7 * i, y * 2 ** i + 3 * i) * .5 ** i for i in range(o)) / sum(.5 ** i for i in range(o)) - .5
def plank(i, x, y):
    """дошка з колоди: кільця навколо серцевини, що лежить трохи нижче площини; x — уздовж"""
    g = np.random.default_rng(40 + i); yc = g.uniform(4, 18); dep = g.uniform(2.0, 7.0); w = 2.6 * fbm(g, x / 34, y / 30, 3); slope = g.uniform(-.045, .045); r = np.hypot(y - yc + w + .25 * fbm(g, x / 5, y / 2, 3), dep + slope * x + 1.6 * fbm(g, x / 45, y / 60, 2)); r = r + .5 * fbm(g, r * 0 + r / 1.7, r * 0 + 3.3, 2); p = r / g.uniform(.30, .42)
    f = p % 1.0; ring = f ** 2.2 * np.clip((1 - f) / .10, 0, 1); early = np.clip(1 - f / .35, 0, 1); amp = .55 + .9 * noise(g, np.floor(p) * 3.7, np.floor(p) * 0 + 5)
    fib = fbm(g, x / 1.6, y / .045, 3); fib2 = fbm(g, x / 6.0, y / .16, 3); pore = np.clip(noise(g, x / .45, y / .032) - .80, 0, 1) * 5 * (.15 + early); tone = g.uniform(.86, 1.14); blot = fbm(g, x / 14, y / 7, 4)
    v = tone * (1 + .55 * blot) * (1 - .34 * ring * amp) * (1 + .50 * fib + .45 * fib2) * (1 - .55 * np.clip(pore, 0, 1)); h = -.5 * ring * amp * 0 + .30 * early * -1 + .5 * fib - 1.4 * np.clip(pore, 0, 1); hue = g.uniform(-.04, .04); return v, h, hue
def main():
    w, h = (X1 - X0) * PX, (Y1 - Y0) * PX; y = (Y1 - (np.arange(h) + .5) / PX).astype(F3); x = (X0 + (np.arange(w) + .5) / PX).astype(F3); C = np.zeros((h, w, 3), F3); B = np.zeros((h, w), F3); j = np.floor((y + 15) / 22).astype(int)
    for i in np.unique(j):
        q = np.where(j == i)[0]; yy, xx = np.meshgrid(y[q] + 15 - 22 * i, x, indexing='ij'); v, b, hue = plank(i, xx + 31 * i, yy); edge = np.minimum(yy, 22 - yy); g = np.random.default_rng(90 + i); wear = np.clip(1 - edge / (.35 + .5 * noise(g, xx / 3, xx * 0 + i)), 0, 1); v = v * (1 - .45 * wear) * (1 - .9 * np.exp(-(edge / .10) ** 2)); C[q] = np.clip(v, .05, 2.2)[..., None] * np.float32((.078 * (1 + hue), .040, .0195 * (1 - hue))); B[q] = b - 1.2 * wear
    g = np.random.default_rng(7); yy, xx = np.meshgrid(y, x, indexing='ij'); d = np.clip(fbm(g, (xx * .83 + yy * .56) / 13 + 9, (yy * .83 - xx * .56) / 11, 6) * 1.5, 0, 1); C *= (1 - .32 * d)[..., None]
    scr = np.zeros((h, w), np.uint8)      # подряпини
    for _ in range(70): a = g.normal(0, .5); L = g.uniform(40, 500); p = np.array([g.uniform(0, w), g.uniform(0, h)]); cv2.line(scr, tuple(int(k) for k in p), tuple(int(k) for k in p + L * np.array([np.cos(a), np.sin(a)])), int(g.uniform(60, 200)), 1, cv2.LINE_AA)
    s = G(scr.astype(F3) / 255, .8); C *= (1 - .35 * s)[..., None]; B -= 1.0 * s; srgb = lambda c: np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    cv2.imwrite(os.path.join(K, 'stil.png'), (np.clip(srgb(C), 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]); cv2.imwrite(os.path.join(K, 'stil_h.png'), np.clip(150 + 60 * G(B, .6), 0, 255).astype(np.uint8))
if __name__ == '__main__': main()

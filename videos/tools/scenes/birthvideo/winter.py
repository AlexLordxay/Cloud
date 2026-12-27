# Зимова Європа для денної Землі: карта «Blue Marble» (літня) → січень: бура земля, сніг на півночі й сході (умовно) -> work/birthvideo/dayw*.npy
import os, numpy as np, cv2
SRC, OUT = 'work/year2026/day%d.npy', 'work/birthvideo/dayw%d.npy'; F = np.float32
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def make():
    if os.path.exists(OUT % 7): return
    a = np.load(SRC % 0, mmap_mode='r'); h, w = a.shape[:2]; out = np.array(a); y0, y1 = 0, int(h * (90 - 24) / 180); g = np.random.default_rng(3); sm = sum(cv2.resize(g.standard_normal((6 * 2 ** k, 12 * 2 ** k)).astype(F), (4096, 2048), interpolation=cv2.INTER_CUBIC) * .62 ** k for k in range(8)); sm = (sm - sm.mean()) / sm.std()
    for y in range(y0, y1, 512):
        ye = min(y + 512, y1); c = a[y:ye].astype(F); lat = (90 - (np.arange(y, ye) + .5) / h * 180)[:, None].astype(F); m = cv2.remap(sm, np.broadcast_to(np.arange(w, dtype=F)[None] * 4096 / w, (ye - y, w)).copy(), np.broadcast_to(np.arange(y, ye, dtype=F)[:, None] * 2048 / h, (ye - y, w)).copy(), cv2.INTER_LINEAR); L = c @ F((.30, .59, .11)); land = ss(-6, 10, np.maximum(c[..., 0], c[..., 1]) - c[..., 2] * .92); dark = ss(75, 35, L)      # темні ліси гір — теж сніг між ними
        k = ss(33, 46, lat) * land; br = np.stack([L * 1.02 + 10, L * .92 + 7, L * .76 + 4], -1) * .86; c1 = c * (1 - k)[..., None] + br * k[..., None]; s = ss(45.0, 52.5, lat + 2.6 * m + 2.2 * dark) * (.80 - .22 * dark) * land; sn = np.stack([L * .22 + 178, L * .22 + 186, L * .22 + 198], -1); c1 = c1 * (1 - s)[..., None] + sn * s[..., None]; out[y:ye] = np.clip(c1, 0, 255).astype(np.uint8)
    np.save(OUT % 0, out)
    for i in range(1, 8): out = cv2.resize(out, (out.shape[1] // 2, out.shape[0] // 2), interpolation=cv2.INTER_AREA); np.save(OUT % i, out)
def use(E): make(); E._M['day*'] = tuple(np.load(OUT % i, mmap_mode='r') for i in range(8))
if __name__ == '__main__': make(); print('ok')

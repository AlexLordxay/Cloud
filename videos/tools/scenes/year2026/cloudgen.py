# Clouds, 8192 x 4096: the real weather of the site's 1024 px cloud map (cyclones, fronts, the tropical belt) refined with
# flow-warped fractal detail (fibres along the fronts, broken cumulus over the oceans). -> work/year2026/cloud{0..6}.npy
import os, sys
import numpy as np, cv2
from prep import TEX, sv, half
W, H = 8192, 4096
rng = np.random.default_rng(5)
def noise(cells):
    """periodic in x smooth noise, cells across the equator"""
    n = max(4, cells); m = max(3, cells // 2)
    g = rng.standard_normal((m + 3, n)).astype(np.float32)
    g = np.concatenate([g[:, -3:], g, g[:, :3]], 1)
    s = W / n
    xx = (np.arange(W, dtype=np.float32) + 0.5) / s + 3 - 0.5; yy = (np.arange(H, dtype=np.float32) + 0.5) / s + 1 - 0.5
    mx, my = np.meshgrid(xx, yy)
    return cv2.remap(g, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def fbm(cells, octv, gain=0.55):
    v = np.zeros((H, W), np.float32); a = 1.0; t = 0.0
    for i in range(octv): v += noise(int(cells * 2.03 ** i)) * a; t += a * a; a *= gain
    return v / np.sqrt(t)
def warp(img, dx, dy):
    xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    return cv2.remap(img, (xx + dx).astype(np.float32), (yy + dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
base = cv2.imread(os.path.join(TEX, 'earth_clouds.png'), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
b = np.concatenate([base[:, -8:], base, base[:, :8]], 1)
b = cv2.resize(b, ((1024 + 16) * 8, H), interpolation=cv2.INTER_CUBIC)[:, 64:64 + W]
b = cv2.GaussianBlur(b, (0, 0), 5)
# a flow field: large swirls push the detail along the fronts
p1 = fbm(24, 4)
gy, gx = np.gradient(p1); s = np.hypot(gx, gy).std()
u, v = -gy / s, gx / s                                                  # divergence-free
gyb, gxb = np.gradient(cv2.GaussianBlur(b, (0, 0), 14)); sb = np.hypot(gxb, gyb).std() + 1e-6
u = u * 0.7 - gyb / sb * 1.0; v = v * 0.7 + gxb / sb * 1.0            # and along the real cloud edges
m = np.hypot(u, v); u /= np.maximum(m, 1.0); v /= np.maximum(m, 1.0)
det = fbm(260, 6, 0.62)
for i in range(7): det = 0.45 * det + 0.55 * warp(det, u * 9.0 * 1.35 ** i, v * 9.0 * 1.35 ** i)      # line-integral streaks
det /= det.std()
fine = fbm(700, 4, 0.6)
b2 = warp(b, u * 16 + fbm(120, 4) * 9, v * 16 + fbm(120, 4) * 9)
lat = np.linspace(90, -90, H, dtype=np.float32)[:, None]; al = np.abs(lat)
gauss = lambda x, m, w: np.exp(-((x - m) / w) ** 2)
# how cloudy each belt is: the storm tracks, the equator, dry subtropics (with stratocumulus decks to the east of the oceans)
belt = 0.55 * gauss(al, 56, 17) + 0.42 * gauss(lat, 6, 9) + 0.10 * gauss(al, 24, 9) + 0.10
big = fbm(9, 3, 0.6); mid = warp(fbm(34, 5, 0.6), u * 60, v * 60)
cover = np.clip(belt + 0.20 * big + 0.24 * mid, 0, 1)                         # large systems
sheet = np.clip((cover - 0.42) * 2.3, 0, 1)
st = np.clip(0.5 + 0.42 * det + 0.18 * fine, 0, 1.3)                             # streaks within
extra = np.clip(sheet * (0.12 + 1.05 * st ** 1.4), 0, 1)
# popcorn cumulus: cells in a noisy field, in the warm belts
clus = np.clip(fbm(60, 4, 0.6) * 0.5 + 0.45 + (cover - 0.4) * 0.9, 0, 1) ** 1.5           # they flock together
cells = np.clip(fbm(1100, 4, 0.75) * 0.42 + 0.06 + 0.22 * det, 0, 1) * clus * np.clip((70 - al) / 15, 0, 1) * 0.95
real = np.clip((b2 * (1.05 + 0.32 * det * (1.15 - b2)) + 0.09 * fine * np.clip(b2 * 3, 0, 1) - 0.05) / 0.88, 0, 1)
c = 1 - (1 - real) * (1 - 0.80 * extra) * (1 - np.clip(cells, 0, 0.85))
c = np.clip(c, 0, 1)
# the polar caps: the map is stretched there — clouds from a 3D noise on the sphere instead
from scipy.ndimage import map_coordinates
N3 = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'year2026', 'noise3.npy')); n = N3.shape[0]
lam = np.linspace(-np.pi, np.pi, W // 2, endpoint=False, dtype=np.float32)[None]
for rows in (slice(0, 800), slice(H - 800, H)):
    la = np.radians(lat[rows]); X = np.stack(np.broadcast_arrays(np.cos(la) * np.cos(lam), np.cos(la) * np.sin(lam), np.sin(la))).astype(np.float32)
    v = 0
    for f, a in ((0.45, 0.55), (1.3, 0.30), (3.7, 0.15)): v = v + a * map_coordinates(N3, (X * f + 3.3) * n % n, order=1, mode='grid-wrap')
    q = np.clip((v - 0.44) * 4.2, 0, 1); q = cv2.resize(q.astype(np.float32), (W, q.shape[0]), interpolation=cv2.INTER_LINEAR)
    k = np.clip((al[rows] - 60) / 14, 0, 1); k = k * k * (3 - 2 * k)
    c[rows] = c[rows] * (1 - k) + q * k
o = (c * 255).astype(np.uint8)
for l in range(7): sv(f'cloud{l}', o); o = half(o)

# Real galaxies cut out of the Hubble Ultra Deep Field (scenes/big_bang/assets/hudf.jpg, NASA/ESA/S. Beckwith/HUDF Team,
# CC BY 4.0) and NGC 1232 (ESO, CC BY 4.0): -> work/year2026/gals.npz (linear light, soft edges)
import os
import numpy as np, cv2
from prep import TOOLS, WORK
A = os.path.join(TOOLS, 'scenes', 'big_bang', 'assets')
im = cv2.imread(os.path.join(A, 'hudf.jpg'))[..., ::-1].astype(np.float32) / 255
lin = im ** 2.2
lum = cv2.GaussianBlur(lin.mean(-1), (0, 0), 2.0)
m = (lum > 0.020).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, ce = cv2.connectedComponentsWithStats(m)
idx = [i for i in range(1, n) if 700 < st[i, cv2.CC_STAT_AREA] < 60000]
idx.sort(key=lambda i: -st[i, cv2.CC_STAT_AREA])
out = {}; k = 0
for i in idx:
    x, y, w, h, a = st[i]
    if w > 520 or h > 520: continue
    fill = a / (w * h)
    if fill < 0.32: continue                                  # diffraction spikes, blends
    s = int(max(w, h) * 1.35); cx, cy = x + w // 2, y + h // 2
    x0, y0 = cx - s // 2, cy - s // 2
    if x0 < 0 or y0 < 0 or x0 + s > im.shape[1] or y0 + s > im.shape[0]: continue
    c = lin[y0:y0 + s, x0:x0 + s].copy()
    keep = (lab[y0:y0 + s, x0:x0 + s] == i).astype(np.float32)
    keep = cv2.GaussianBlur(cv2.dilate(keep, np.ones((9, 9), np.uint8)), (0, 0), max(2.0, s * 0.03))
    c = np.maximum(c - 0.006, 0) * keep[..., None]
    pk = np.percentile(c.max(-1), 99.5)
    if pk < 0.05: continue
    out[f's{k}'] = (c / pk).astype(np.float32); k += 1
    if k >= 90: break
g = cv2.imread(os.path.join(A, 'spiral_galaxy.jpg'))[..., ::-1].astype(np.float32) / 255
s = min(g.shape[:2]); g = g[(g.shape[0] - s) // 2:, (g.shape[1] - s) // 2:][:s, :s]
g = cv2.resize(g, (900, 900), interpolation=cv2.INTER_AREA) ** 2.2
yy, xx = (np.mgrid[0:900, 0:900] + 0.5 - 450) / 450; r = np.hypot(xx, yy)
g = np.maximum(g - np.percentile(g, 12), 0) * np.clip((0.98 - r) / 0.35, 0, 1)[..., None] ** 1.5
out['ngc1232'] = (g / np.percentile(g.max(-1), 99.7)).astype(np.float32)
np.savez(os.path.join(WORK, 'gals.npz'), n=k, **out)
print(k, 'galaxies')
T = 150; sh = np.zeros((T * 6, T * 15, 3), np.float32)
for i in range(min(k, 90)): sh[(i // 15) * T:(i // 15 + 1) * T, (i % 15) * T:(i % 15 + 1) * T] = cv2.resize(out[f's{i}'], (T, T), interpolation=cv2.INTER_AREA)
cv2.imwrite('/tmp/claude-0/s/535369080198/scratchpad/gals.jpg', (np.clip(sh, 0, 1) ** (1 / 2.2) * 255)[..., ::-1].astype(np.uint8))

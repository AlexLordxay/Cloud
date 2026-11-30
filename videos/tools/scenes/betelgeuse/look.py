# quick look at a plate: python3 look.py <name> <sn intensity> <expo> [out]
import sys
from common import *
name, I, expo = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
d = np.load(f'{WK}/plate_{name}.npz')
A, B, mask = d['A'], d['B'], d['mask']; H, W = mask.shape
img = A + I * B
fov = math.radians(float(d['fov']))
hide = (BETEL,) if I > 0.05 else ()
draw_stars(img, mask, d['M'], d['fw'], d['rt'], d['up'], fov, gain=8.0 * W / 1080, hide=hide, faint=I < 0.05, mag_limit=4.6 if I > 0.05 else 9.0)
if I > 0.05:
    x, y, ok = project(d['L'][None], d['fw'], d['rt'], d['up'], fov, W, H)
    glare(img, x[0], y[0], 2500.0 * I * (W / 1080) ** 2, (0.92, 0.96, 1.0), H, scale=W / 1080)
y_ = grain(tonemap(img, expo=expo), 0.008)
save(y_, sys.argv[4] if len(sys.argv) > 4 else f'{WK}/look_{name}.jpg')

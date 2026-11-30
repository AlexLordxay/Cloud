import sys, time
from scenes_ground import *
W, H, ss = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
M = enu_basis(lst_deg(2027, 1, 12, 19.0))
L = to_enu(M, BETEL_V)
fw, rt, up = look_dir(dir_az(121, 16))
import scenes_ground as SG
SG.PATH[2] = math.radians(-75 - 34)
fov = 74
img, mask, depth = ground_frame([0, 0, 1.3], fw, rt, up, fov, 64, 64, 1, M, L, 0.9, 0.7, mw=0.12, trees=rotated(TREES, -34))
t0 = time.time()
img, mask, depth = ground_frame([0, 0, 1.3], fw, rt, up, fov, W, H, ss, M, L, 0.9, 0.7, mw=0.12, trees=rotated(TREES, -34))
print('render', time.time() - t0)
draw_stars(img, mask, M, fw, rt, up, math.radians(fov), gain=8.0 * (W / 1080), hide=(BETEL,), faint=False, mag_limit=4.6)
x, y, ok = project(L[None], fw, rt, up, math.radians(fov), W, H)
glare(img, x[0], y[0], float(sys.argv[5]) * (W / 1080) ** 2, (0.92, 0.96, 1.0), H, scale=W / 1080)
y_ = tonemap(img, expo=float(sys.argv[4]), sat=1.0)
y_ = grain(y_, 0.010)
save(y_, f'{WK}/test_hook_{W}.jpg'); print('saved')

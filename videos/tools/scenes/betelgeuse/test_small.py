# close look at the small spruces of the hook plate (a crop region rendered alone)
import sys
from scenes_ground import *
import scenes_ground as SG
M = enu_basis(lst_deg(2027, 1, 12, 19.0)); L = to_enu(M, BETEL_V)
fw, rt, up = look_dir(dir_az(121, 19))
SG.PATH[2] = math.radians(-24)
W, H, ss = 1242, 2208, 1
A, B, mask, depth = passes([0, 0, 1.3], fw, rt, up, 74, W, H, ss, M, L, rotated(TREES, -34), scale=1.1) if False else passes([0, 0, 1.3], fw, rt, up, 74, W, H, ss, M, L, rotated(TREES, -34), scatter=1.1)
img = A + B
y = tonemap(img, expo=1.45)
save(y[1150:1750, 600:1242], f'{WK}/small.jpg')

import sys, time
from common import *
import star as ST
W, H, ss = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
dist = float(sys.argv[4]); flash = float(sys.argv[5]); grow = float(sys.argv[6]); expo = float(sys.argv[7])
cam = np.array([0.3, -dist, 0.5]); fw = nrm(-cam); rt = nrm(np.cross(fw, [0, 0, 1])); up = np.cross(rt, fw)
P = np.array([1.0, 1.0, float(sys.argv[8]), 4.0, 10.0, flash, grow, 1.0, 1.0, 1.0, 1.0])
out = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
t0 = time.time(); ST.render(cam, fw, rt, up, math.radians(50), W, H, ss, P, out, al); print('t', time.time() - t0)
save(grain(tonemap(bloom(out, 0.10, (4, 16, 50)), expo, presat=1.35), 0.006), f'{WK}/test_star.jpg')

import sys
from common import *
import star as ST
W, H = 540, 960
cam = np.array([0.3, -float(sys.argv[1]), 0.5]); fw = nrm(-cam); rt = nrm(np.cross(fw, [0, 0, 1])); up = np.cross(rt, fw)
E = np.array([float(sys.argv[2]), 1.0, float(sys.argv[3]), 1.0, float(sys.argv[4]), 0.18])
out = np.zeros((H, W, 3), np.float32)
ST.ejecta(cam, fw, rt, up, math.radians(50), W, H, E, out)
save(grain(tonemap(bloom(out, 0.12, (4, 16, 50)), float(sys.argv[5]), presat=1.3), 0.006), f'{WK}/test_ej.jpg')

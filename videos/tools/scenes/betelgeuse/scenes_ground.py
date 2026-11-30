# «Бетельгейзе» — the clearing: trees, forest edge, footpath, and a helper that renders one ground frame.
import math, time
import numpy as np
from common import *
import ground as G

rng = np.random.default_rng(3)
def _trees():
    T = []
    # (az deg, dist m, height m)
    for az, d, h in [(128, 34, 13.5), (137, 46, 16.0), (176, 28, 11.0), (183, 40, 14.5), (191, 33, 9.0), (146, 70, 17.0),
                     (162, 95, 19.0), (205, 26, 12.5), (116, 22, 10.5), (222, 18, 9.5), (101, 15, 8.0), (152, 21, 3.2),
                     (170, 17, 2.2), (196, 52, 15.5), (140, 24, 4.5), (151, 38, 15.0), (158, 44, 12.0), (147, 55, 18.0)]:
        a = math.radians(az)
        x, y = math.sin(a) * d, math.cos(a) * d
        T.append([x, y, -0.25, h, 0.24 * h + 0.4, rng.uniform(0, 100), 1.1])
    return np.array(T, np.float64)
TREES = _trees()
FP = np.array([[118.0, 50.0, 0, 0, 51.0], [260.0, 80.0, 0, 0, 77.0]])
PATH = np.array([-0.6, 0.4, math.radians(-75), 1.0])     # starts by the camera, heads off to the south-east

def ground_frame(cam, fw, rt, up, fov, W, H, ss, M, light_dir, light_I, sn_scatter, day=False, sun=None,
                 mw=1.0, amb=(0.010, 0.016, 0.034), lp_az=320.0, lp=0.010, tm=0.0, lc=(1.0, 1.0, 1.0), trees=TREES, base=1.0):
    L = nrm(light_dir)
    S = np.zeros(13)
    S[0:3] = L; S[3] = light_I; S[4] = 1.0 if day else 0.0
    if sun is not None: S[5:8] = nrm(sun)
    S[8] = mw; S[9] = math.radians(lp_az); S[10] = lp; S[11] = sn_scatter; S[12] = base
    LC = np.array(lc, float) * light_I
    AMB = np.array(amb, float)
    out = np.zeros((H, W, 3), np.float32); mask = np.zeros((H, W), np.float32); depth = np.zeros((H, W), np.float32)
    MW = MWMAP if MWMAP is not None else np.zeros((4, 4, 3), np.float32)
    G.render(np.asarray(cam, float), fw, rt, up, math.radians(fov), W, H, ss, trees, FP, S, LC, AMB,
             np.ascontiguousarray(MW.astype(np.float32)), np.ascontiguousarray(M), PATH, tm, out, mask, depth)
    return out, mask, depth

def rotated(T, deg):
    # turn the clearing round the camera (clockwise seen from above by deg of azimuth)
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    R = T.copy(); x, y = T[:, 0].copy(), T[:, 1].copy()
    R[:, 0] = x * c + y * s; R[:, 1] = -x * s + y * c
    return R

def passes(cam, fw, rt, up, fov, W, H, ss, M, light_dir, trees, mw=0.12, amb=(0.010, 0.016, 0.034), lc=(0.92, 0.96, 1.0), scatter=0.7):
    # A: the night without the supernova (sky, ambient, Milky Way); B: the supernova's light alone, per unit intensity
    A, mask, depth = ground_frame(cam, fw, rt, up, fov, W, H, ss, M, light_dir, 0.0, 0.0, mw=mw, amb=amb, trees=trees)
    B, _m, _d = ground_frame(cam, fw, rt, up, fov, W, H, ss, M, light_dir, 1.0, scatter, mw=0.0, amb=(0, 0, 0), lc=lc, trees=trees, base=0.0)
    return A, B, mask, depth

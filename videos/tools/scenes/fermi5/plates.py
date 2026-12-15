# «Темний ліс» — the forest plates (ray traced once, then flown through in frames by layered parallax):
#   fo_full / fo_mid / fo_far — the corridor from the start of the dolly with all trees / only trees beyond 22 m / beyond 45 m
#   (each: linear image, sky mask, depth), 1.3× the frame with the same focal length, so the frames can move inside it;
#   up — looking up past the spruce tops into the Milky Way.
#   python3 plates.py [names]   -> work/fermi5/plate_<name>.npz
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest as F
import scenes_ground as SG
WK = os.path.join(F.TOOLS, 'work', 'fermi5'); os.makedirs(WK, exist_ok=True)
K = 1.3
PW, PH = int(round(F.W * K / 2) * 2), int(round(F.H * K / 2) * 2)
FOV0 = 64.0
FOVP = math.degrees(2 * math.atan(math.tan(math.radians(FOV0) / 2) * K))

def along(T):
    fa = math.radians(F.AZ0)
    return T[:, 0] * math.sin(fa) + T[:, 1] * math.cos(fa)

def corridor(name, min_along):
    pos, fw, rt, up = F.camera(0.0)
    T = F.TREES[along(F.TREES) > min_along] if min_along else F.TREES
    SG.PATH[:] = [0.0, 0.0, math.radians(90.0 - F.AZ0 + 4.0), 1.0]
    out, mask, depth = SG.ground_frame(pos, fw, rt, up, FOVP, PW, PH, 1, F.M, (0, 0, 1), 0.0, 0.0, mw=0.0,
                                       amb=(0.010, 0.012, 0.018), lp_az=200.0, lp=0.012, trees=T)
    F.add_sky(out, mask, fw, up, FOVP, PW, PH)
    np.savez_compressed(os.path.join(WK, f'plate_{name}.npz'), img=out.astype(np.float32), mask=mask, depth=depth,
                        pos=pos, fw=fw, rt=rt, up=up, fov=FOVP)

def up_plate():
    pos, fw, rt, up = F.camera_up(13.0)
    SG.PATH[:] = [0.0, 0.0, math.radians(90.0 - F.AZ0 + 4.0), 1.0]
    fov = math.degrees(2 * math.atan(math.tan(math.radians(72.0) / 2) * K))
    out, mask, depth = SG.ground_frame(pos, fw, rt, up, fov, PW, PH, 1, F.M, (0, 0, 1), 0.0, 0.0, mw=0.0,
                                       amb=(0.010, 0.012, 0.018), lp_az=200.0, lp=0.012, trees=F.TREES)
    F.add_sky(out, mask, fw, up, fov, PW, PH)
    np.savez_compressed(os.path.join(WK, 'plate_up.npz'), img=out.astype(np.float32), mask=mask, depth=depth, fov=fov)

if __name__ == '__main__':
    names = sys.argv[1].split(',') if len(sys.argv) > 1 else ['fo_full', 'fo_mid', 'fo_far', 'up']
    for n in names:
        t0 = time.time()
        if n == 'up': up_plate()
        else: corridor(n, {'fo_full': 0, 'fo_mid': 22.0, 'fo_far': 45.0}[n])
        print(n, PW, PH, round(time.time() - t0), 's', flush=True)

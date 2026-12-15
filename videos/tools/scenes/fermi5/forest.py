# «Темний ліс» (парадокс Фермі, ч. 5) — the night forest of the opening, ray traced by the «Бетельгейзе» ground engine
# (betelgeuse/ground.py: snow heightfield, spruces as volumes, a far forest curtain, the sky with the Milky Way from the
# ESO/S. Brunier panorama and the real stars, Yale BSC). A dense spruce wood on a December night in central Ukraine, no
# Moon; we glide slowly along a snowy gap between the trunks; far ahead between the trees a small warm light — a fire —
# and then it goes out.
#   frame(t) -> linear HDR image (H, W, 3), sky mask, and the light's screen position (or None)
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
BG = os.path.join(TOOLS, 'scenes', 'betelgeuse'); sys.path.insert(0, BG)
from common import MWMAP, enu_basis, lst_deg, dir_az, look_dir, nrm, project, draw_stars, splat, glare, tonemap
import scenes_ground as SG
import importlib.util as _ilu
_sp = _ilu.spec_from_file_location('sky3_f5', os.path.join(TOOLS, 'scenes', 'fermi3', 'sky3.py'))
S3 = _ilu.module_from_spec(_sp); _sp.loader.exec_module(S3)

W, H = 1080, 1920
DATE = (2026, 12, 15, 20.5)                 # 20:30 on 15 December: Cygnus setting in the north-west, the Milky Way up to Cassiopeia
M = enu_basis(lst_deg(*DATE))
AZ0 = 305.0                                 # the way through the wood (north-west)

def _trees(seed=7):
    rng = np.random.default_rng(seed)
    fa = math.radians(AZ0); f = np.array([math.sin(fa), math.cos(fa)]); r = np.array([math.cos(fa), -math.sin(fa)])
    T = []
    def add(along, side, h):
        x, y = f * along + r * side
        T.append([x, y, -0.25, h, 0.22 * h + 0.4, rng.uniform(0, 100), 1.1])
    # the gap we glide along: trees on both sides, thinning into the distance; a few in the gap far off
    for k in range(64):
        along = rng.uniform(9.0, 120.0)
        side = rng.choice([-1, 1]) * (3.0 + rng.gamma(2.0, 2.6) + along * 0.03)
        add(along, side, rng.uniform(10.0, 21.0))
    # two trees framing the way, near but not in our face; a few standing in the gap far off
    for along, side, h in ((13.0, -4.6, 17.0), (15.0, 4.8, 15.5), (30.0, 6.0, 18.0), (58.0, -5.5, 16.0), (90.0, 6.5, 19.0)):
        add(along, side, h)
    return np.array(T, np.float64)
TREES = _trees()
FIRE = None
def fire_pos():
    fa = math.radians(AZ0); f = np.array([math.sin(fa), math.cos(fa), 0.0]); r = np.array([math.cos(fa), -math.sin(fa), 0.0])
    return f * 34.0 - r * 0.4 + np.array([0, 0, 0.45])

def add_sky(out, mask, fw, up, fov, W_, H_):
    """the real sky (ESO/S. Brunier panorama + sharp stars, sky3) where the sky shows between the trees"""
    cam = S3.Cam(fw @ M, up @ M, fov)
    if (W_, H_) != (S3.W, S3.H): S3.W, S3.H = W_, H_
    sk = S3.sky(cam, glow=0.30, stars=0.9)
    out += sk * mask[..., None] * 0.55

def camera(t, t0=0.0, t1=7.0):
    u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
    fa = math.radians(AZ0); f = np.array([math.sin(fa), math.cos(fa), 0.0]); r = np.array([math.cos(fa), -math.sin(fa), 0.0])
    pos = f * (1.5 + 4.5 * u) + r * (0.2 * math.sin(u * 2.0)) + np.array([0, 0, 1.30 + 0.04 * math.sin(u * 5.0)])
    fw, rt, up = look_dir(dir_az(AZ0 + 2.0 - 3.0 * u, 15.0 + 2.0 * u), roll=-0.6 + 0.8 * u)
    return pos, fw, rt, up

def frame(t, fire_k=1.0, W_=W, H_=H, ss=1, fov=64.0, t0=0.0, t1=7.0):
    pos, fw, rt, up = camera(t, t0, t1)
    SG.PATH[:] = [0.0, 0.0, math.radians(90.0 - AZ0 + 4.0), 1.0]
    out, mask, depth = SG.ground_frame(pos, fw, rt, up, fov, W_, H_, ss, M, (0, 0, 1), 0.0, 0.0, mw=0.0,
                                       amb=(0.010, 0.012, 0.018), lp_az=200.0, lp=0.012, trees=TREES)
    add_sky(out, mask, fw, up, fov, W_, H_)
    fx = None
    if fire_k > 0:
        P = fire_pos()
        d = P - pos; dist = float(np.linalg.norm(d))
        x, y, ok = project(np.atleast_2d(d / dist), fw, rt, up, math.radians(fov), W_, H_)
        if ok[0] and 0 <= x[0] < W_ and 0 <= y[0] < H_:
            xi, yi = int(x[0]), int(y[0])
            seen = float(depth[yi, xi]) > dist - 1.0 or float(depth[yi, xi]) <= 0
            if seen:
                fl = fire_k * (0.85 + 0.15 * math.sin(t * 13.0) * math.sin(t * 7.3 + 1.0))
                glare(out, float(x[0]), float(y[0]), 160.0 * fl * (W_ / 1080.0) ** 2, (1.0, 0.55, 0.22), H_, spikes=False, scale=0.7 * W_ / 1080.0)
                # its warm glow on the snow round it, behind the trunks (a soft ellipse below the flame)
                yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32)
                sc = W_ / 1080.0
                g = np.exp(-(((xx - x[0]) / (120.0 * sc)) ** 2 + ((yy - y[0] - 14.0 * sc) / (34.0 * sc)) ** 2)) * (depth > dist - 8.0)
                out += (g * 0.030 * fl)[..., None] * np.array([1.0, 0.55, 0.25], np.float32)
                fx = (float(x[0]), float(y[0]))
    return out, mask, fx

def display(img, expo=1.6):
    return tonemap(img, expo=expo, sat=0.88)

def camera_up(t, t0=10.0, t1=17.5):
    """from the gap, looking up past the spruce tops into the Milky Way; the view turns slowly"""
    u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
    fa = math.radians(AZ0); f = np.array([math.sin(fa), math.cos(fa), 0.0])
    pos = f * 14.0 + np.array([0, 0, 1.6])
    fw, rt, up = look_dir(dir_az(AZ0 - 6.0 + 10.0 * u, 46.0 + 10.0 * u), roll=4.0 - 8.0 * u)
    return pos, fw, rt, up

def frame_up(t, W_=W, H_=H, ss=1, fov=72.0):
    pos, fw, rt, up = camera_up(t)
    SG.PATH[:] = [0.0, 0.0, math.radians(90.0 - AZ0 + 4.0), 1.0]
    out, mask, depth = SG.ground_frame(pos, fw, rt, up, fov, W_, H_, ss, M, (0, 0, 1), 0.0, 0.0, mw=0.0,
                                       amb=(0.010, 0.012, 0.018), lp_az=200.0, lp=0.012, trees=TREES)
    add_sky(out, mask, fw, up, fov, W_, H_)
    return out, mask

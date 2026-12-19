# «Колядка» — the space part, drawn with the engine of «Історія Землі» (earth_history/eh.py: the photographic Earth with
# a single-scattering atmosphere, the dust disk, the magma Earth) and the Moon of «Суперповня» (NASA LRO maps), 9:16.
#   «Та й нам ся стане чорна земленька» (51.8–60.4 s): the dust disk around the young Sun, the Earth gathering in it,
#       the molten Earth, its crust cooling dark;
#   «Ясне небо, світле сонечко» (60.0–68.7 s): the Sun rises over the Earth's limb, the air lights up blue, day comes;
#   «Ясен місячик, дрібні звіздочки» (68.3–77.0 s): the full Moon among the stars.
#   python3 scenes/koliadka/space.py stills 52,56,59,61,64,67,70,74 | frames <shot> [workers]
#   -> work/koliadka/space/<shot>/f_<global frame>.jpg (video frame index, 30 fps), display-referred
import math, os, sys
os.environ['EH_RES'] = '1080x1920'
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'earth_history')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'supermoon'))
import numpy as np
from PIL import Image
from eh import *                        # noqa: F401,F403 (W, H, RE, cm, space, globe, body, finish, glow, ...)
import acts as EA
import earthk
OUTD = os.path.join(TOOLS, 'work', 'koliadka', 'space')
FPS = 30
SHOTS = {'dust': (51.3, 60.6), 'sunrise': (59.8, 68.9), 'moon': (68.1, 77.2)}

# ------------------------------------------------------------------ «чорна земленька»
def mcam(t):
    """the young Earth whole in the tall frame, the camera closing in a little"""
    k = sm((t - 4.6) / 4.2)
    return cm.cam([0, -RE * lerp(6.4, 5.2, k), RE * lerp(0.9, 0.5, k)], [RE * lerp(0.1, 0.0, k), 0, 0], [0, 0, 1], 34.0)
def magma_img(t):
    tm = 16 + (t - 4.6) * 1.6; c = mcam(t)
    img = space(c, 0.5, 0.25); alb, emi = magma_maps(0.0)
    body(img, c, rays(c), (0, 0, 0), RE, alb, emi, L=nrm([-0.9, -0.35, 0.25]), spin=tm * 0.05, ambient=0.004, atm=(1.4, 0.45, 0.12))
    EA.meteors(img, c, tm, 1.0)
    return img
def dust(T):
    t = T - 51.8                                     # 0 … 8.6
    if t < 5.6:                                      # the disk: from far out down to the forming Earth (the act's 2…13.5)
        tb = 2.0 + t / 5.6 * 11.5
        img, _ = EA.disk_frame(tb); b = 0.6
        if t > 4.6:
            k = sm((t - 4.6) / 1.0); m = magma_img(t)
            img = img * (1 - k) + m * k; b = lerp(0.6, 0.45, k)
        return finish(img, bloom=b)
    # the molten Earth, then the crust: the glow dies back to a few cracks — the black earth
    tm = 16 + (t - 4.6) * 1.6
    c = mcam(t)
    img = space(c, 0.5, 0.25)
    alb, emi = magma_maps(0.0)
    D = rays(c)
    cool = sm((t - 6.0) / 2.4)
    body(img, c, D, (0, 0, 0), RE, alb * lerp(1.0, 0.55, cool), emi, L=nrm([-0.9, -0.35, 0.25]), spin=tm * 0.05,
         ambient=0.004, atm=(1.4 * (1 - .6 * cool), 0.45, 0.12 + .2 * cool), emi_k=lerp(1.0, 0.12, cool))
    EA.meteors(img, c, tm, 1.0 - .8 * cool)
    return finish(img, bloom=0.45)

# ------------------------------------------------------------------ «Ясне небо, світле сонечко»
def sunrise(T):
    """from the night side over Ukraine the Sun comes up over the limb: first the thin blue arc of the air, the red
    and gold band, the disc itself; the camera drifts so the day spreads over the clouds"""
    t = T - 60.0                                      # 0 … 8.7
    home = (48.5, 31.0)
    k = sm((t + .3) / 9.2)
    up = ll(*home)
    east = np.array([-math.sin(math.radians(home[1])), math.cos(math.radians(home[1])), 0.0]); north = np.cross(up, east)
    alt = lerp(2600.0, 3400.0, k)
    o = up * (RE + alt) - east * lerp(3200.0, 2600.0, k) + north * lerp(-400.0, 300.0, k)
    oz0 = nrm(o); hz0 = nrm(east - oz0 * (east @ oz0)); dip0 = math.radians(math.acos(RE / np.linalg.norm(o)) * 180 / math.pi)
    look = hz0 * math.cos(dip0 - math.radians(lerp(9.0, 13.0, k))) - oz0 * math.sin(dip0 - math.radians(lerp(9.0, 13.0, k)))
    c = cm.cam(o, o + look * 1000.0, oz0, lerp(56.0, 50.0, k))
    img = space(c, 0.55, 0.25)
    # the Sun: low beyond the limb to the east, rising (the angle above the horizon seen from the camera)
    f = c[1]
    # the Sun beyond the limb to the east: its elevation above the limb as seen from the camera (the limb lies
    # `dip` below the camera's horizontal), from just hidden to well up, so the day comes over the clouds
    oz = nrm(o); hzd = nrm(east - oz * (east @ oz)); dip = math.degrees(math.acos(RE / np.linalg.norm(o)))
    rise = -dip + lerp(-1.6, 22.0, sm((t - .3) / 8.4) ** 1.4)
    sun = nrm(hzd * math.cos(math.radians(rise)) + oz * math.sin(math.radians(rise)) + north * .08)
    earthk.earth(img, c, sun, sun_k=18.0, disc_k=3.0, disc_rad=math.radians(0.27), cloud_k=0.6, night_k=1.6 * (1 - sm((t - 2) / 4)),
                 fields=0.0, home=home, expo=0.85, air_k=1.15)
    # the flare as the disc clears the limb
    x, y, z = cm.project(c, o + sun * 1e8)
    if z[0] > 0:
        dmin = np.linalg.norm(o - (o @ sun) * sun) if (o @ sun) < 0 else 1e9      # how far the line of sight to the Sun clears the Earth
        burst = sm((dmin - RE - 20.0) / 140.0) * (1 - .6 * sm((t - 3.5) / 3))
        glow(img, x[0], y[0], [(18, 1.6 * burst), (90, .35 * burst), (380, .06 * burst)], (1.0, .86, .64))
    return finish(img, expo=1.0, bloom=0.55)

# ------------------------------------------------------------------ «Ясен місячик, дрібні звіздочки»
def moon(T):
    import moon as MN
    t = T - 68.3                                      # 0 … 8.7
    c = cm.cam(np.zeros(3), np.array([0.0, 1.0, 0.12 + .05 * sm(t / 9)]), np.array([0, 0, 1.0]), lerp(46.0, 40.0, sm(t / 9)))
    img = space(c, 0.6, 0.3) * lerp(.5, 1.0, sm((t - 1) / 5))
    R = lerp(330.0, 380.0, sm(t / 9)); cx = W * .5 + lerp(40, -30, sm(t / 9)); cy = H * lerp(.40, .37, sm(t / 9))
    m, a = MN.render(W, H, cx, cy, R, lat0=1.5, lon0=lerp(-4.0, 3.0, sm(t / 9)), phase=2.0, sun_dir=0.0, relief=0.7, gain=1.0)
    k = sm((t + .2) / 2.2)
    img = img * (1 - a[..., None] * k) + m * 1.25 * k
    glow(img, cx, cy, [(R * .9 / SCALE, .05 * k), (R * 2.2 / SCALE, .012 * k)], (.85, .9, 1.0))
    return finish(img, expo=1.0, bloom=0.35)

FN = {'dust': dust, 'sunrise': sunrise, 'moon': moon}
def shot_at(T):
    for n, (a, b) in SHOTS.items():
        if a <= T < b: return n
    return 'moon'

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stills':
        d = os.path.join(OUTD, 'stills'); os.makedirs(d, exist_ok=True)
        for T in [float(x) for x in sys.argv[2].split(',')]:
            Image.fromarray(FN[shot_at(T)](T)).save(os.path.join(d, f's_{T:05.1f}.jpg'), quality=90); print('still', T, flush=True)
    else:
        name = sys.argv[2]; nw = int(sys.argv[3]) if len(sys.argv) > 3 else 2
        a, b = SHOTS[name]; d = os.path.join(OUTD, name); os.makedirs(d, exist_ok=True)
        def job(i):
            p = os.path.join(d, f'f_{i:05d}.jpg')
            if not os.path.exists(p): Image.fromarray(FN[name](i / FPS)).save(p, quality=94)
            return i
        from multiprocessing import Pool
        with Pool(nw) as pool:
            for n, i in enumerate(pool.imap(job, range(int(a * FPS), int(b * FPS)), chunksize=2)):
                if n % 30 == 0: print(name, i, flush=True)

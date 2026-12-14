# «Великий фільтр» (парадокс Фермі, ч. 2) — every frame, redone (14.12) the way part 3 and the videos before the series
# were made: real Mars, Mercury and the Earth (fermi3/render.py: body(), the «Магнітні бурі» Earth with Blue/Black
# Marble), the real sky (ESO/S. Brunier, sky3.py) with the known planetary systems, the Galaxy picture, and the seven
# steps as big 3D pictures filling the frame (icons3d.py) — no windows, no ladders, no schemes. One big object a shot,
# the camera always moving, shots dissolving. Video time = voice (voice_all.mp3) + 0.3 s.
#   MA  0–11.2    Mars, close and huge, turning; Jezero crater (Perseverance looks for ancient life there)
#   GX  10.9–16.1 the Galaxy (NASA/JPL-Caltech/R. Hurt), us in it
#   SY  15.8–21.4 the real sky with the known planetary systems: thousands of worlds, silence
#   DM  21.0–24.9 «dead matter»: Mercury in hard light
#   CN  24.6–28.7 «a star-faring civilisation»: the Earth at night, the cities
#   FL  28.4–31.8 the systems again, nearly all going out one by one (an illustration of the filter)
#   S1…S7 31.5–47.0 the steps: the Sun and an ocean planet; RNA; a bacterium; a eukaryotic cell; Volvox; neurons;
#                  leaving the Earth
#   RC  46.7–50.4 the seven again, quickly
#   B1  50.1–56.6 simple cells, very early (bacteria)          E1 56.3–62.4 the complex cell
#   EA  62.1–68.4 today's living Earth (every plant and animal comes from that one cell)
#   AL  68.1–72.4 «and maybe we are alone»: pulling far back from the night Earth
#   M2  72.1–77.1 Mars again: if life began there too
#   NO  76.8–82.4 the sky, no one: towards the Milky Way's heart
#   EN  82.1–97   the Earth at night, the question; the end card
#   python3 render.py [workers] [from_s] [to_s]   -> work/fermi2/frames/f_%05d.jpg, work/fermi2/labels.json
import importlib.util, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
F3 = _load('fermi3_render', os.path.join(TOOLS, 'scenes', 'fermi3', 'render.py'))
MS, F1, S3, NW = F3.MS, F3.F1, F3.S3, F3.NW
ll, nrm, sm, lerp, ease, Z = F3.ll, F3.nrm, F3.sm, F3.lerp, F3.ease, F3.Z
body, earth, sky_bg, keyed, post, systems_on = F3.body, F3.earth, F3.sky_bg, F3.keyed, F3.post, F3.systems_on

WK = os.path.join(TOOLS, 'work', 'fermi2'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 97.0, 1080, 1920
_C = {}

# ------------------------------------------------------------------------------------------------ Mars
JEZERO = (18.38, 77.58)              # Jezero crater, Perseverance's landing site (NASA)

def surf_xy(lat, lon, cx, cy, R_, lat0, lon0):
    """where a point on a body() sphere lands on the screen, and whether it faces us"""
    M = F3.rot(lat0, lon0)
    b = np.array([math.cos(math.radians(lat)) * math.cos(math.radians(lon)), math.cos(math.radians(lat)) * math.sin(math.radians(lon)),
                  math.sin(math.radians(lat))])
    v = M.T @ b
    return cx + v[0] * R_, cy - v[1] * R_, v[2]

def mars_view(t, a, b, R0, R1, c0, c1, ll0, ll1, sun, sky_dir, sky_fov):
    u = ease((t - a) / (b - a))
    img = sky_bg(S3.vec(*sky_dir), sky_fov, glow=0.26)
    R_ = lerp(R0, R1, u); cx, cy = lerp(c0[0], c1[0], u), lerp(c0[1], c1[1], u)
    lat0, lon0 = lerp(ll0[0], ll1[0], u), lerp(ll0[1], ll1[1], u)
    body(img, cx, cy, R_, 'mars', lat0, lon0, sun, gain=1.55, limb=(0.95, 0.62, 0.42))
    x, y, z = surf_xy(*JEZERO, cx, cy, R_, lat0, lon0)
    lab = {}
    if z > 0.25 and 0 < x < W and 0 < y < H:
        lab['jez'] = [float(x), float(y), float(min(1.0, (z - 0.25) * 4))]
    return img, lab

def shot_MA(t):
    # huge, filling the width, the night side on the right; we drift closer while it turns Jezero towards the light
    img, lab = mars_view(t, 0.0, 11.2, 880, 1060, (500, 1330), (470, 1380), (14, 52), (16, 70),
                         (-0.84, 0.40, 0.36), (150, 10), 70)
    if 'jez' in lab:
        x, y, a = lab['jez']
        k = a * sm((t - 2.4) / 0.8)
        NW.glow(img, x, y, 3.0, (0.85, 1.0, 0.85), 1.3 * k)
        lab['jez'][2] = k
    return img, 'lin', lab

def shot_M2(t):
    # Mars again, smaller and to the left, lit from the right this time
    img, lab = mars_view(t, 72.1, 77.1, 520, 600, (470, 1080), (520, 1060), (10, 98), (12, 84),
                         (0.70, 0.35, 0.62), (95, -5), 64)
    if 'jez' in lab:
        x, y, a = lab['jez']
        k = a * sm((t - 72.8) / 0.8)
        NW.glow(img, x, y, 2.6, (0.85, 1.0, 0.85), 1.2 * k)
        lab['jez'][2] = k
    return img, 'lin', lab

# ------------------------------------------------------------------------------------------------ the Galaxy
def shot_GX(t):
    u = (t - 10.9) / 5.2
    k = lerp(0.0090, 0.0106, ease(u)); cx, cy = 0.0, -21000.0
    img, lab = F1.space_view(t, k, cx, cy, 100, 0.0, gal_alpha=0.9, rot=lerp(-6, -2, ease(u)))
    img *= 0.9
    bx, by = lab['bubble'][:2]
    NW.glow(img, bx, by, 6, (0.5, 0.85, 1.0), 1.2)
    return F1.tone(img, 1.0), 'disp', {'sun': [bx, by]}

# ------------------------------------------------------------------------------------------------ the sky of worlds
def sky_cam(t, a, b, f0, f1, fov0, fov1):
    u = ease((t - a) / (b - a))
    return S3.Cam(MS.NW.slerp(S3.vec(*f0), S3.vec(*f1), u), (0, 0, 1), lerp(fov0, fov1, u))

def shot_SY(t):
    cam = sky_cam(t, 15.8, 21.4, (255, -14), (266, -24), 92, 80)
    img = S3.sky(cam, glow=0.34)
    systems_on(img, cam, k=sm((t - 16.0) / 1.2), t=t)
    return img, 'lin', {}

def systems_fading(img, cam, t, t_out0, t_out1, keep=0.02, col=(0.45, 0.85, 1.0)):
    """the known systems; each goes out at its own moment between t_out0 and t_out1, but for a very few"""
    V, n, names = S3.systems()
    x, y, ok = cam.project(V)
    rng = np.random.default_rng(5)
    t_off = rng.uniform(t_out0, t_out1, len(V)); stay = rng.random(len(V)) < keep
    ph = np.arange(len(V)) * 0.618
    life = np.where(stay, 1.0, 1 - np.clip((t - t_off) / 0.35, 0, 1))
    b = (0.55 + 0.45 * np.sin(t * 1.6 + ph * 6.283)) * (1.5 + 0.4 * np.minimum(n, 4)) ** 2 * math.pi * life
    lay = S3.splat((x[ok], y[ok], b[ok]))
    img += (cv2.GaussianBlur(lay, (0, 0), 1.1) * 0.55 + cv2.GaussianBlur(lay, (0, 0), 6.0) * 0.30)[..., None] * np.asarray(col)

def shot_FL(t):
    cam = sky_cam(t, 28.4, 31.8, (112, 8), (122, 16), 100, 86)
    img = S3.sky(cam, glow=0.32)
    systems_fading(img, cam, t, 28.9, 31.2)
    return img, 'lin', {}

def shot_NO(t):
    cam = sky_cam(t, 76.8, 82.4, (250, -16), (266, -29), 96, 60)
    return S3.sky(cam, glow=0.36), 'lin', {}

# ------------------------------------------------------------------------------------------------ dead matter
def shot_DM(t):
    u = ease((t - 21.0) / 3.9)
    img = sky_bg(S3.vec(40, 20), 60, glow=0.22)
    body(img, lerp(640, 600, u), lerp(1150, 1110, u), lerp(980, 1060, u), 'mercury', 8, lerp(-40, -28, u), (0.80, 0.42, 0.45),
         gain=1.75, tint=(0.95, 0.92, 0.90))
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ the Earth
SUN_NIGHT = ll(-6.0, -115.0)
def shot_CN(t):
    keys = [(24.6, ll(36, -4) * 2.35, ll(47, 26) * 0.9, Z, 48), (28.8, ll(40, 10) * 2.15, ll(50, 38) * 0.9, Z, 48)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_NIGHT)
    return img, 'lin', {}

def shot_S1(t):
    # a star and a world with water: the Pacific in sunlight, the Sun itself just off the limb
    # the Pacific in sunlight from the right (the glint on the water), the Sun's glare at the frame's right edge
    sun = ll(4, -112)
    keys = [(31.5, ll(-12, -186) * 4.6, Z * 0.0, Z, 44), (35.0, ll(-8, -176) * 4.2, Z * 0.0, Z, 44)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, sun)
    return img, 'lin', {}

def shot_S7(t):
    # leaving: we fly away from the Earth into the dark
    keys = [(43.6, ll(30, 22) * 3.4, Z * 0.0, Z, 44), (47.2, ll(26, 14) * 12.0, Z * 0.0, Z, 44)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, ll(4, -10))
    return img, 'lin', {}

def shot_EA(t):
    keys = [(62.1, ll(14, 4) * 4.3, Z * 0.0, Z, 44), (68.4, ll(18, 18) * 3.8, Z * 0.0, Z, 44)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, ll(6, 4))
    return img, 'lin', {}

def shot_AL(t):
    keys = [(68.1, ll(40, 18) * 3.2, Z * 0.0, Z, 44), (72.5, ll(44, 26) * 34.0, Z * 0.0, Z, 40)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_NIGHT)
    return img, 'lin', {}

def shot_EN(t):
    keys = [(82.1, ll(44, 22) * 3.4, Z * 0.0, Z, 44), (97.0, ll(48, 36) * 3.0, Z * 0.0, Z, 44)]
    p, g, up, fov = keyed(t, keys)
    img, cam, _ = earth(t, p, g, up, fov, SUN_NIGHT)
    return img, 'lin', {}

# ------------------------------------------------------------------------------------------------ the 3D step pictures
# icons3d: 1 RNA, 2 bacterium, 3 eukaryote, 4 Volvox, 5 neurons (each a square picture with its own backdrop). Here they
# fill the frame: the square in the middle, its backdrop carried up and down out of focus.
SQ = 1260; X0 = (SQ - W) // 2; Y0 = (H - SQ) // 2
def portrait(sqimg):
    """a square display image (SQ) -> the full frame: its middle 1080 px, and above and below it the picture's own
    backdrop carried on — the colour of its top and bottom edges, darker further out, with a few soft out-of-focus specks"""
    sq = sqimg[:, X0:X0 + W].astype(np.float32)
    full = np.zeros((H, W, 3), np.float32); full[Y0:Y0 + SQ] = sq
    y = np.arange(H, dtype=np.float32)
    for edge, rows, sl in ((sq[:24], np.arange(0, Y0 + 200), slice(0, Y0)), (sq[-24:], np.arange(Y0 + SQ - 200, H), slice(Y0 + SQ, H))):
        c = np.median(edge.reshape(-1, 3), 0)
        far = np.minimum(y[sl], H - y[sl]) / Y0                       # 0 at the frame's edge, 1 at the square
        full[sl] = c * (0.62 + 0.38 * far)[:, None, None]
    rng = np.random.default_rng(3)
    for _ in range(14):                                                 # specks like the picture's own bokeh
        yy = rng.choice([rng.uniform(20, Y0 - 20), rng.uniform(Y0 + SQ + 20, H - 20)]); xx = rng.uniform(0, W); r = rng.uniform(18, 60)
        cv2.circle(full, (int(xx), int(yy)), int(r), tuple(float(v) for v in np.clip(full[int(yy), int(xx)] * 1.35 + 0.01, 0, 1)), -1, cv2.LINE_AA)
    soft = cv2.GaussianBlur(full, (0, 0), 14)
    w = np.clip(np.minimum(y - Y0, Y0 + SQ - y) / 150.0, 0, 1)        # the square fades into its carried-on backdrop
    edge_soft = cv2.GaussianBlur(full, (0, 0), 40)
    return full * w[:, None, None] + np.where(((y < Y0) | (y >= Y0 + SQ))[:, None, None], soft, edge_soft) * (1 - w[:, None, None])

def micro(i, tl, z=1.0):
    import icons3d, r3d
    im = r3d.tone(icons3d.ICONS[i](tl, SQ))
    out = portrait(im)
    if abs(z - 1.0) > 1e-4:
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        out = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return out

def micro_shot(i, a, b, z0=1.0, z1=1.08, t_off=2.0):
    def fn(t):
        return micro(i, t - a + t_off, lerp(z0, z1, ease((t - a) / (b - a)))), 'disp', {}
    return fn

STEP_T = [33.16, 35.25, 37.78, 39.48, 41.01, 42.93, 44.05]     # video time each step is named (the 7th: «вихід до інших зір»)
shot_S2 = micro_shot(1, 34.8, 37.7)
shot_S3 = micro_shot(2, 37.4, 39.4)
shot_S4 = micro_shot(3, 39.1, 40.9)
shot_S5 = micro_shot(4, 40.6, 42.8)
shot_S6 = micro_shot(5, 42.5, 44.0)
shot_B1 = micro_shot(2, 50.1, 56.6, 1.10, 1.22, t_off=9.0)
shot_E1 = micro_shot(3, 56.3, 62.4, 1.0, 1.30, t_off=7.0)

# ------------------------------------------------------------------------------------------------ the seven again
RECAP = [('S1', 34.0), ('S2', 36.5), ('S3', 38.6), ('S4', 40.2), ('S5', 42.0), ('S6', 43.5), ('S7', 45.5)]
def recap_frame(j):
    key = ('recap', j)
    if key not in _C:
        name, ts = RECAP[j]
        img, kind, _ = SHOT_FN[name](ts)
        _C[key] = img if kind == 'disp' else post(img)
    return _C[key]

def shot_RC(t):
    u = (t - 46.75) / 0.5
    j = max(0, min(6, int(u)))
    z = 1.0 + 0.05 * (u - j)
    im = cv2.warpAffine(recap_frame(j).astype(np.float32), cv2.getRotationMatrix2D((W / 2, H / 2), 0, z), (W, H), borderMode=cv2.BORDER_REFLECT)
    if j < 6 and u - j > 0.55:
        w = sm((u - j - 0.55) / 0.45); im = im * (1 - w) + recap_frame(j + 1) * w
    return im, 'disp', {'step': [j]}

# ------------------------------------------------------------------------------------------------ the frame
SHOT_FN = {'MA': shot_MA, 'GX': shot_GX, 'SY': shot_SY, 'DM': shot_DM, 'CN': shot_CN, 'FL': shot_FL, 'S1': shot_S1,
           'S2': shot_S2, 'S3': shot_S3, 'S4': shot_S4, 'S5': shot_S5, 'S6': shot_S6, 'S7': shot_S7, 'RC': shot_RC,
           'B1': shot_B1, 'E1': shot_E1, 'EA': shot_EA, 'AL': shot_AL, 'M2': shot_M2, 'NO': shot_NO, 'EN': shot_EN}
SHOTS = [('MA', 0.0, 11.2), ('GX', 10.9, 16.1), ('SY', 15.8, 21.4), ('DM', 21.0, 24.9), ('CN', 24.6, 28.7), ('FL', 28.4, 31.8),
         ('S1', 31.5, 35.0), ('S2', 34.8, 37.7), ('S3', 37.4, 39.4), ('S4', 39.1, 40.9), ('S5', 40.6, 42.8), ('S6', 42.5, 44.0),
         ('S7', 43.6, 47.0), ('RC', 46.7, 50.4), ('B1', 50.1, 56.6), ('E1', 56.3, 62.4), ('EA', 62.1, 68.4), ('AL', 68.1, 72.4),
         ('M2', 72.1, 77.1), ('NO', 76.8, 82.4), ('EN', 82.1, DUR + 1)]

def render_disp(name, t):
    img, kind, lab = SHOT_FN[name](t)
    return (img if kind == 'disp' else post(img)), lab

def draw(i, path=None):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2]]
    out, lab = None, {}
    for n, (name, a, b) in enumerate(act):
        im, lb = render_disp(name, t)
        if out is None: out, lab = im, dict(lb, shot=name)
        else:
            prev_end = act[n - 1][2]
            k = sm((t - a) / max(1e-3, prev_end - a))
            out = out * (1 - k) + im * k
            if k > 0.5: lab = dict(lb, shot=name)
    out = np.clip(out, 0, 1) + (np.random.default_rng(i).random((H, W, 1), np.float32) - 0.5) / 255.0
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path or os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
    return i, F1.clean(lab)

def init():
    cv2.setNumThreads(1)

if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    os.makedirs(FR, exist_ok=True)
    lp = os.path.join(WK, 'labels.json')
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    todo = list(range(int(round(t0 * FPS)), int(round(t1 * FPS))))
    with Pool(workers, initializer=init) as p:
        for n, (i, lab) in enumerate(p.imap(draw, todo, chunksize=4)):
            labels[str(i)] = lab
            if n % 300 == 0: print(n, '/', len(todo), flush=True)
    json.dump(labels, open(lp, 'w'))
    print('done', len(todo))

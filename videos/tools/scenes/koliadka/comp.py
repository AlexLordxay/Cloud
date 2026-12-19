# «Колядка» — the compositor: every frame of the video from the Blender plates (work/koliadka/bl), the panorama of
# Chornohora, the real sky (the ESO Milky Way + catalogue stars, placed for Chornohora 24.12, 19:00), and moving layers
# made here (ripples, mist, stars fading, sparks). Linear light until the last step, then a filmic curve and grain.
# Video time = the song (song_raw.mp3) from 0; the shots follow its nine lines.
#   python3 scenes/koliadka/comp.py stills 3,12,20 | frames [t0 t1] [workers]   -> work/koliadka/comp/...
import json, math, os, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'koliadka'); BL = os.path.join(WK, 'bl'); OUTD = os.path.join(WK, 'comp')
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'fermi3')); sys.path.insert(0, os.path.join(HERE, 'bl'))
import sky3 as S3
W, H, FPS = 1080, 1920, 30
LINES = [1.0, 10.0, 18.0, 26.7, 34.6, 43.0, 51.8, 60.0, 68.3, 76.4]      # the song's nine lines (s), and its end
_C = {}

def sm(a, b, x): x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

# ------------------------------------------------------------------ the sky over Chornohora
def sky_info():
    if 'sky' not in _C:
        info = json.load(open(os.path.join(WK, 'assets', 'sky.json')))
        M = np.array(info['eq2enu'])
        stars = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))['features']
        V = S3.vec(np.array([f['geometry']['coordinates'][0] for f in stars]), np.array([f['geometry']['coordinates'][1] for f in stars]))
        mag = np.array([f['properties']['mag'] for f in stars])
        bv = []
        for f in stars:
            try: bv.append(float(f['properties']['bv']))
            except Exception: bv.append(.6)
        bv = np.clip(np.array(bv), -.4, 2.0); t = (bv + .4) / 2.4
        col = np.stack([.7 + .5 * t, .82 + .1 * (1 - abs(t - .4)), 1.15 - .75 * t], 1)
        _C['sky'] = (M, V, 10 ** (-.4 * (mag - 1.0)), col)
    return _C['sky']

def local_to_eq(v, az=286.0):
    """Blender/local direction (x right, y forward towards azimuth az, z up) -> equatorial J2000"""
    M = sky_info()[0]; a = math.radians(az)
    F = np.array([math.sin(a), math.cos(a), 0.]); Rt = np.array([math.cos(a), -math.sin(a), 0.])
    enu = v[..., 0:1] * Rt + v[..., 1:2] * F + v[..., 2:3] * np.array([0, 0, 1.])
    return enu @ M                                             # (M rows: e, n, u in equatorial) -> eq = M^T enu

def sky_view(f, u, fov, k=1.0, glow=.36, starsk=1.0):
    """the real sky for a camera looking along local f with up u: the Milky Way glow + random faint stars (sky3) + the
    catalogue's bright stars, extinction near the horizon"""
    cam = S3.Cam(local_to_eq(np.asarray(f, float)), local_to_eq(np.asarray(u, float)), fov)
    img = S3.sky(cam, k=1.0, glow=glow, stars=starsk * .8)
    M, V, flux, col = sky_info()
    x, y, ok = cam.project(V)
    lay = S3.splat((x[ok], y[ok], (flux[ok, None] * col[ok] * 1.4 * starsk)))
    img = img + cv2.GaussianBlur(lay, (0, 0), .8) + cv2.GaussianBlur(lay, (0, 0), 3.5) * .15 + cv2.GaussianBlur(lay, (0, 0), 14) * .03
    return img * k

# ------------------------------------------------------------------ cameras and the panorama
def cam_basis(yaw, pitch, roll=0.0):
    f = np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)])
    r = nrm(np.cross(f, [0, 0, 1.])); u = np.cross(r, f)
    c, s = math.cos(roll), math.sin(roll)
    return f, r * c + u * s, u * c - r * s

def rays(f, r, u, fov, w=W, h=H):
    ty = math.tan(math.radians(fov) / 2); tx = ty * w / h
    X, Y = np.meshgrid(((np.arange(w) + .5) / w * 2 - 1) * tx, (1 - (np.arange(h) + .5) / h * 2) * ty)
    return f + X[..., None] * r + Y[..., None] * u

def pano():
    if 'pano' not in _C:
        import exr
        p = os.path.join(BL, 'snow_pano.npy')
        if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(os.path.join(BL, 'snow_pano.exr')):
            os.system(f'python3 {os.path.join(HERE, "bl", "exr.py")} {os.path.join(BL, "snow_pano.exr")} {p}')
        _C['pano'] = (np.load(p), json.load(open(os.path.join(BL, 'snow_pano.json'))))
    return _C['pano']

def land_view(f, r, u, fov):
    P, info = pano(); ph, pw = P.shape[:2]
    d = rays(f, r, u, fov)
    lon = np.degrees(np.arctan2(d[..., 0], d[..., 1])); lat = np.degrees(np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1])))
    mx = ((lon - info['lon'][0]) / (info['lon'][1] - info['lon'][0]) * pw - .5).astype(np.float32)
    my = ((info['lat'][1] - lat) / (info['lat'][1] - info['lat'][0]) * ph - .5).astype(np.float32)
    return cv2.remap(P, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

# ------------------------------------------------------------------ shots (linear RGB, H×W×3)
LAND_GAIN = 17.0
def shot_snow(t):
    """0–18 s: the polonyna; the gaze lifts from the prints to the Milky Way (walking: a step's bob); from 10 s («тоді
    не було неба, ні землі») the stars go out one by one and the land sinks into darkness"""
    k = sm(.8, 8.6, t)
    pitch = math.radians(lerp(-24, 16, k)); yaw = math.radians(-1.5 + 1.2 * math.sin(t * .3))
    step = math.sin(t / .82 * math.pi)
    pitch += math.radians(.35 * abs(step) * (1 - sm(7, 9, t))); roll = math.radians(.25 * step * (1 - sm(7, 9, t)))
    fov = lerp(70, 64, sm(0, 9, t))
    f, r, u = cam_basis(yaw, pitch, roll)
    L = land_view(f, r, u, fov)
    fade_land = 1 - sm(11.0, 16.5, t)
    sky = sky_view(f, u, fov, k=1.0)
    if t > 10.0:                                                  # the stars go out, the brightest last
        _, V, flux, _c = sky_info()
        sky *= 1 - sm(10.5, 16.0, t)
    img = L[..., :3] * LAND_GAIN * fade_land + (1 - L[..., 3:4]) * sky
    return img

# ------------------------------------------------------------------ plates from Blender (display-referred, AgX)
def plate(name):
    if name not in _C:
        im = cv2.imread(os.path.join(BL, f'plate_{name}.png'), cv2.IMREAD_UNCHANGED)
        _C[name] = (im[..., [2, 1, 0]].astype(np.float32) / 255.0) if im.dtype == np.uint8 else (im[..., [2, 1, 0]].astype(np.float32) / 65535.0)
    return _C[name]

def flow_noise(shape, t, scale, speed, seed):
    """a smooth 2D noise field that drifts (for ripples and mist): blurred random grids, scrolled"""
    key = ('fn', shape, scale, seed)
    if key not in _C:
        r = np.random.default_rng(seed); h, w = shape
        g = r.standard_normal((int(h / scale) + 8, int(w / scale) + 8)).astype(np.float32)
        _C[key] = cv2.resize(cv2.GaussianBlur(g, (0, 0), 1.2), None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    g = _C[key]; h, w = shape
    oy = int(t * speed[1]) % (g.shape[0] - h); ox = int(t * speed[0]) % (g.shape[1] - w)
    return g[oy:oy + h, ox:ox + w]

def crop_zoom(P, z, cx=.5, cy=.5):
    """the plate scaled so the frame shows 1/z of its height, centred at (cx, cy) of the plate"""
    ph, pw = P.shape[:2]
    s = (ph / z) / H                                                  # plate pixels per frame pixel
    X, Y = np.meshgrid((np.arange(W) - W / 2) * s + cx * pw, (np.arange(H) - H / 2) * s + cy * ph)
    return X.astype(np.float32), Y.astype(np.float32)

def shot_sea(t):
    """18–26.7 s «Лиш синє море, зелений явір»: out of the dark the sea, then the tree; a slow push in; the water
    moves (its reflections sway, glints come and go), veils of mist drift low over it"""
    P = plate('wide'); ph, pw = P.shape[:2]
    z = lerp(1.09, 1.22, sm(16.5, 27.5, t))
    mx, my = crop_zoom(P, z, .49, .475 - .015 * sm(16.5, 27.5, t))
    hz = .635 * ph                                                   # the horizon row in the plate
    below = np.clip((my - hz) / (ph - hz), 0, 1)
    n1 = flow_noise((H, W), t, 22, (9, 4), 1); n2 = flow_noise((H, W), t, 7, (-14, 6), 2)
    amp = below ** 1.3 * (6 + 10 * below)
    img = cv2.remap(P, mx + (n1 * .9 + n2 * .5) * amp, my + (n2 * .4) * amp * .35, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    # glints that come and go on the water
    gl = np.clip(flow_noise((H, W), t * 3, 3, (40, 25), 3) - 2.2, 0, None) * (below > .02) * below ** .5
    img = img + gl[..., None] * np.array([.55, .6, .7]) * .6
    # mist drifting over the water and the rock
    m = np.clip(flow_noise((H, W), t, 90, (6, 0), 4) * .5 + .5, 0, 1)
    rows = (my - hz) / ((ph / z) / H)                                 # frame rows from the horizon
    band = np.exp(-(rows / 220.0) ** 2) * .35 + np.exp(-((rows - 300) / 400.0) ** 2) * .15
    img = img + (m * band)[..., None] * np.array([.10, .13, .18]) * .55
    k = sm(17.2, 20.2, t)                                             # out of the darkness
    return img * k

def shot_doves(t):
    """26.7–34.6 s «На тім яворі три голубоньки»: the doves on their limb against the crown lit from behind; they
    breathe and turn; the leaves stir; a slow push in"""
    P = plate('doves'); ph, pw = P.shape[:2]
    z = lerp(1.0, 1.1, sm(26.0, 35.0, t))
    mx, my = crop_zoom(P, z, .5, .52)
    n = flow_noise((H, W), t, 30, (5, 3), 7)
    bg = cv2.remap(P, mx + n * 1.2, my + n * .8, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    f = int(round((t - 26.7) * FPS)); fn = os.path.join(BL, 'doves_anim', f'f_{max(0, min(239, f)):04d}.png')
    if os.path.exists(fn):
        D = cv2.imread(fn, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        D = cv2.remap(D, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        a = D[..., 3:4]; bg = bg * (1 - a) + D[..., [2, 1, 0]]      # premultiplied? Blender PNG is straight alpha
    return bg

SHOTS = [(0.0, 18.4, shot_snow, 'lin'), (17.0, 27.2, shot_sea, 'disp'), (26.2, 35.0, shot_doves, 'disp')]

def grade(img, t):
    yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - .3 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    out = S3.aces(img * vig[..., None], 1.0)
    rng = np.random.default_rng(int(t * 1000))
    out = out + (rng.random((H, W, 1)) - .5) * .022
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)

def to_disp(img, kind, t):
    if kind == 'disp': return np.clip(img, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - .3 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    return S3.aces(img * vig[..., None], 1.0)

def frame(t):
    act = [s for s in SHOTS if s[0] <= t < s[1]] or [SHOTS[-1]]
    out = None
    for n, (a, b, fn, kind) in enumerate(act):
        im = to_disp(fn(t), kind, t)
        if out is None: out = im
        else:
            k = sm(a, act[n - 1][1], t); out = out * (1 - k) + im * k
    rng = np.random.default_rng(int(t * 1000))
    out = out + (rng.random((H, W, 1)) - .5) * .022
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stills':
        os.makedirs(os.path.join(OUTD, 'stills'), exist_ok=True)
        for t in [float(x) for x in sys.argv[2].split(',')]:
            cv2.imwrite(os.path.join(OUTD, 'stills', f'c_{t:05.1f}.jpg'), frame(t)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93]); print('still', t, flush=True)
    else:
        from multiprocessing import Pool
        t0, t1 = float(sys.argv[2]), float(sys.argv[3]); nw = int(sys.argv[4]) if len(sys.argv) > 4 else 4
        os.makedirs(os.path.join(OUTD, 'frames'), exist_ok=True)
        def job(i):
            fn = os.path.join(OUTD, 'frames', f'f_{i:05d}.jpg')
            if not os.path.exists(fn): cv2.imwrite(fn, frame(i / FPS)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94])
            return i
        with Pool(nw) as p:
            for n, i in enumerate(p.imap(job, range(int(t0 * FPS), int(t1 * FPS)), chunksize=4)):
                if n % 60 == 0: print('frame', i, flush=True)

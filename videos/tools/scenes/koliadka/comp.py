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

# ------------------------------------------------------------------ moving water (replaces the still water of the plates)
def wave_set():
    """a sea of small directional waves (deep-water dispersion), from a few metres down to capillary ripples"""
    if 'waves' not in _C:
        rng = np.random.default_rng(5); n = 30
        lam = np.exp(np.linspace(math.log(.09), math.log(6.5), n)); k = 2 * math.pi / lam
        th = 1.15 + rng.normal(0, .6, n)
        steep = np.interp(lam, [.09, .5, 2.0, 6.5], [.042, .040, .032, .022])        # a calm night sea
        amp = steep / k
        _C['waves'] = (k * np.cos(th), k * np.sin(th), np.sqrt(9.81 * k), amp, rng.uniform(0, 2 * math.pi, n), lam)
    return _C['waves']

def water(o, d, wmask, env, t, px_ang, deep=(.004, .012, .024)):
    """the water surface z = 0 seen along rays d (H, W, 3) from o, where wmask > 0: the waves' normals (filtered by the
    pixel's footprint so nothing flickers), the reflection looked up in env(dirs, blur) and Fresnel over the dark water"""
    out = np.zeros(d.shape, np.float32); sel = wmask > .002
    if not sel.any(): return out
    dd = d[sel]; dz = np.minimum(dd[:, 2], -1e-4)
    s = -o[2] / dz; Px = o[0] + dd[:, 0] * s; Py = o[1] + dd[:, 1] * s
    foot = s * px_ang / np.maximum(-dz, .03)                          # the pixel's size on the water (m)
    kx, ky, om, amp, ph, lam = wave_set()
    gx = np.zeros(len(dd), np.float32); gy = np.zeros(len(dd), np.float32); kept = np.zeros(len(dd), np.float32); tot = 0.0
    for i in range(len(lam)):
        att = np.clip((lam[i] / foot - 4.0) / 4.0, 0, 1).astype(np.float32)
        a = amp[i] * att; arg = kx[i] * Px + ky[i] * Py - om[i] * t + ph[i]
        sn = np.sin(arg).astype(np.float32)
        gx -= a * kx[i] * sn; gy -= a * ky[i] * sn
        v = (amp[i] * (kx[i] ** 2 + ky[i] ** 2) ** .5) ** 2; kept += v * att ** 2; tot += v
    n = np.stack([-gx, -gy, np.ones_like(gx)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    cosv = np.clip(-(dd * n).sum(1), 0, 1)
    r = dd + 2 * cosv[:, None] * n; r[:, 2] = np.maximum(r[:, 2], .004)
    blur = np.clip(1 - kept / tot, 0, 1)                              # the ripples too small to draw: a glossy blur instead
    E = env(r, blur)
    F = .02 + .98 * (1 - cosv) ** 5
    col = (E ** 2.2) * F[:, None] + np.array(deep, np.float32) ** 2.2 * (1 - F[:, None])
    out[sel] = col ** (1 / 2.2)
    return cv2.GaussianBlur(out, (0, 0), .6)

def plate_cam(loc, target, fov_v, P):
    """the Blender camera of a plate (sensor fit vertical): its basis and its projection of directions to plate pixels"""
    o = np.array(loc, float); f = nrm(np.array(target) - o); r = nrm(np.cross(f, [0, 0, 1.])); u = np.cross(r, f)
    ph, pw = P.shape[:2]; ty = math.tan(math.radians(fov_v) / 2); tx = ty * pw / ph
    def to_px(v):
        z = v @ f; z = np.where(np.abs(z) < 1e-6, 1e-6, z)
        return (((v @ r) / z / tx + 1) / 2 * pw - .5).astype(np.float32), ((1 - (v @ u) / z / ty) / 2 * ph - .5).astype(np.float32)
    def ray(mx, my):
        X = ((mx + .5) / pw * 2 - 1) * tx; Y = (1 - (my + .5) / ph * 2) * ty
        dv = f + X[..., None] * r + Y[..., None] * u
        return dv / np.linalg.norm(dv, axis=-1, keepdims=True)
    return o, to_px, ray, 2 * ty / ph

def sample_env(img, blurred, mx, my, blur):
    """look up img at (mx, my) (float32 1-D), mixing in a blurred copy by `blur`"""
    n = len(mx); w = 1024; pad = (-n) % w                              # (remap wants a 2-D map of modest size)
    X = np.concatenate([mx, np.zeros(pad, np.float32)]).reshape(-1, w); Y = np.concatenate([my, np.zeros(pad, np.float32)]).reshape(-1, w)
    a = cv2.remap(img, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).reshape(-1, 3)[:n]
    b = cv2.remap(blurred, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).reshape(-1, 3)[:n]
    return a * (1 - blur[:, None]) + b * blur[:, None]

def wmask(name):
    key = ('mask', name)
    if key not in _C:
        m = cv2.imread(os.path.join(BL, f'mask_{name}.png'), cv2.IMREAD_UNCHANGED)
        _C[key] = (m[..., 3].astype(np.float32) / 255.0) if m is not None else None
    return _C[key]

def shore(mask_p, horizon_row):
    """a thin line of lapping water along the rock (plate coordinates): distance from the rock in px"""
    rock = ((mask_p < .5) & (np.arange(mask_p.shape[0])[:, None] > horizon_row + 3)).astype(np.uint8)
    return cv2.distanceTransform(1 - rock, cv2.DIST_L2, 3).astype(np.float32)

def shot_sea(t):
    """18–26.7 s «Лиш синє море, зелений явір»: out of the dark the sea, then the tree; a slow push in; the water
    moves (small waves travel, the tree and the glow tremble in it, the water laps at the rock), mist drifts low"""
    P = plate('wide'); ph, pw = P.shape[:2]
    z = lerp(1.24, 1.36, sm(16.5, 27.5, t))
    mx, my = crop_zoom(P, z, .49, .515 - .012 * sm(16.5, 27.5, t))          # the islet above the caption
    img = cv2.remap(P, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    M = wmask('wide')
    if M is not None:
        if 'wide_env' not in _C:
            Pm = M[..., None]; envp = P * (1 - Pm) + cv2.GaussianBlur(P, (0, 0), 25) * Pm * .6     # the water itself out of its own reflection
            hz = int(np.argmax(M.mean(1) > .5))
            _C['wide_env'] = (envp, cv2.GaussianBlur(envp, (0, 0), 7), shore(M, hz), hz)
        envp, envb, sh, hz = _C['wide_env']
        o, to_px, ray, pang = plate_cam((-5.5, -55.0, 2.5), (0.0, 0.0, 9.0), 50, P)
        m = cv2.remap(M, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        def env(r, blur):
            ex, ey = to_px(r); return sample_env(envp, envb, ex, ey, blur)
        Wt = water(o, ray(mx, my), m, env, t, pang)
        # lapping at the rock: a soft light line that breathes
        dsh = cv2.remap(sh, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        lap = np.exp(-dsh / 4.0) * (.5 + .5 * np.sin(t * 2.2 + flow_noise((H, W), t, 30, (3, 1), 21) * 3)) * (dsh < 40)
        Wt = Wt + (lap * .10)[..., None] * np.array([.7, .78, .9])
        img = img * (1 - m[..., None]) + Wt * m[..., None]
    # mist drifting over the water and the rock
    hzr = .628 * ph
    mm = np.clip(flow_noise((H, W), t, 90, (6, 0), 4) * .5 + .5, 0, 1)
    rows = (my - hzr) / ((ph / z) / H)
    band = np.exp(-(rows / 220.0) ** 2) * .35 + np.exp(-((rows - 300) / 400.0) ** 2) * .15
    img = img + (mm * band)[..., None] * np.array([.10, .13, .18]) * .55
    k = sm(17.2, 20.2, t)
    return img * k

def shot_doves(t):
    """26.7–34.6 s «На тім яворі три голубоньки»: the doves on their limb against the crown lit from behind; they
    breathe and turn; the leaves stir; a slow push in"""
    P = plate('doves'); ph, pw = P.shape[:2]
    z = lerp(1.0, 1.1, sm(26.0, 35.0, t))
    mx, my = crop_zoom(P, z, .5, .52)
    n = flow_noise((H, W), t, 30, (5, 3), 7)
    bg = cv2.remap(P, mx + n * 1.2, my + n * .8, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    D = doves_layer(t)
    if D is not None:
        D = cv2.remap(D, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        a = np.clip(D[..., 3:4], 0, 1)
        # a soft contact shadow under each dove on the limb (the key light is in front, a little above)
        sh = cv2.GaussianBlur(np.roll(np.roll(a[..., 0], 14, 0), 6, 1), (0, 0), 9) * .5
        bg = bg * (1 - sh[..., None])
        bg = bg * (1 - a) + D[..., [2, 1, 0]] * np.array([.84, .88, .96]) * a   # straight alpha; into the night
    return bg

def doves_layer(t):
    """the animated doves (rendered every other frame, 0–238 from 26.7 s): the two nearest frames blended"""
    x = min(238.0, max(0.0, round((t - 26.7) * FPS, 4))); f0 = int(x // 2) * 2; f1 = min(238, f0 + 2); k = (x - f0) / 2.0
    out = None
    for f, w in ((f0, 1 - k), (f1, k)):
        fn = os.path.join(BL, 'doves_anim', f'f_{f:04d}.png')
        if not os.path.exists(fn): continue
        D = cv2.imread(fn, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        if out is None: out, wt = D * w, w
        else: out, wt = out + D * w, wt + w
    return None if out is None else out / wt

# ------------------------------------------------------------------ «Спустімо ж ми ся на дно до моря» (34.6–43.4)
def pano_view(P, info, cam, f, r, u, fov, mode=cv2.INTER_CUBIC):
    """a view out of an equirectangular Blender panorama (forward +y, up +z) for a camera at the panorama's point"""
    ph, pw = P.shape[:2]; d = rays(f, r, u, fov)
    lon = np.degrees(np.arctan2(d[..., 0], d[..., 1])); lat = np.degrees(np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1])))
    mx = ((lon - info['lon'][0]) / (info['lon'][1] - info['lon'][0]) * pw - .5).astype(np.float32)
    my = ((info['lat'][1] - lat) / (info['lat'][1] - info['lat'][0]) * ph - .5).astype(np.float32)
    return mx, my, lat

def project(X, o, f, r, u, fov):
    """world points (N, 3) -> frame pixels (x, y) and depth along f"""
    v = np.atleast_2d(X) - o; z = v @ f
    ty = math.tan(math.radians(fov) / 2); tx = ty * W / H
    with np.errstate(divide='ignore', invalid='ignore'):
        X_ = (v @ r) / z; Y_ = (v @ u) / z
    return ((X_ / tx + 1) / 2 * W - .5), ((1 - Y_ / ty) / 2 * H - .5), z

def fly_info():
    if 'flyinfo' not in _C:
        import flypath as FP
        FP.SPOTS = [np.array(p) for p in ((-10.16, -4.7, 9.24), (-10.45, -4.86, 9.17), (-10.77, -4.97, 9.15))]   # as sea.py logged
        info = json.load(open(os.path.join(BL, 'fly_pano.json')))
        P = plate('fly'); info_p = dict(info, ppd=P.shape[1] / (info['lon'][1] - info['lon'][0]))
        # the camera follows the doves: aim at those still in the air (ahead of them a little), smoothed both ways
        # (each dove's weight fades out smoothly before it dives, so the aim never jumps; then a slow follow)
        ts = np.arange(0, 9.0, 1 / FPS); aim = []
        home = np.mean(FP.ENTRY, 0) + np.array([0, 2.5, .3])
        for t in ts:
            acc, wsum = home * .12, .12
            for k in range(3):
                p = FP.state(k, t); w = 1 - sm(FP.DIVE[k] - .9, FP.DIVE[k] + .1, t)
                acc = acc + (p[0] + p[1] * .25) * w; wsum += w
            aim.append(acc / wsum)
        aim = np.array(aim); from scipy.ndimage import gaussian_filter1d
        aim = gaussian_filter1d(gaussian_filter1d(aim, 14, axis=0, mode='nearest'), 10, axis=0, mode='nearest')
        _C['flyinfo'] = (FP, info_p, ts, aim)
    return _C['flyinfo']

def splash_layer(t, o, f, r, u, fov, FP):
    """where each dove goes in: a burst of droplets thrown up and falling back, a puff of spray, rings spreading"""
    lay = np.zeros((H, W, 3), np.float32)
    for k, (E, td) in enumerate(zip(FP.ENTRY, FP.DIVE)):
        a = t - td
        if a < 0 or a > 4.5: continue
        rng = np.random.default_rng(40 + k); n = 700
        az = rng.uniform(0, 2 * math.pi, n); sp = rng.uniform(.6, 3.6, n) ** 1.1; el = rng.uniform(.9, 1.45, n)
        v0 = np.stack([np.cos(az) * np.cos(el) * sp, np.sin(az) * np.cos(el) * sp, np.sin(el) * sp * 1.25], 1)
        tt = np.clip(a - rng.uniform(0, .12, n), 0, None)[:, None]
        X = E + v0 * tt + np.array([0, 0, -4.9]) * tt ** 2
        alive = (X[:, 2] > -.02) & (a < 1.6)
        if alive.any():
            px, py, z = project(X[alive], o, f, r, u, fov); ok = (z > .3) & (px > 0) & (px < W - 1) & (py > 0) & (py < H - 1)
            fl = np.exp(-a * 1.2) * 1.6
            np.add.at(lay, (py[ok].astype(int), px[ok].astype(int)), np.array([.85, .92, 1.0]) * fl)
        # the white flash of broken water, then the rings
        px, py, z = project(E[None] + np.array([[0, 0, .15]]), o, f, r, u, fov)
        if z[0] > 0:
            g = np.exp(-a * 5.0) * .45
            cv2.circle(lay, (int(px[0]), int(py[0])), int(12 * 6 / z[0]), (.8 * g, .88 * g, 1.0 * g), -1, cv2.LINE_AA)
        rings = np.zeros((H, W, 3), np.float32)
        for i in range(2):
            rr = .12 + .55 * max(0.0, a - .22 * i) ** .85
            th = np.linspace(0, 2 * math.pi, 160); ring = E + np.stack([np.cos(th) * rr, np.sin(th) * rr, np.zeros_like(th) + .01], 1)
            px, py, z = project(ring, o, f, r, u, fov)
            if (z <= .2).any(): continue
            al = math.exp(-a / 1.1) * (.2 - .07 * i)
            cv2.polylines(rings, [np.stack([px, py], 1).astype(np.int32)], True, (.7 * al, .8 * al, .95 * al), 3, cv2.LINE_AA)
        lay += cv2.GaussianBlur(rings, (0, 0), 2.2)
    return cv2.GaussianBlur(lay, (0, 0), 1.1) + cv2.GaussianBlur(lay, (0, 0), 6) * .4

def fly_frame(i):
    fn = os.path.join(BL, 'fly_anim', f'f_{max(0, min(250, i)):04d}.png')
    if not os.path.exists(fn): return None
    return cv2.imread(fn, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0

def shot_fly(t):
    """34.6–43.4 s: they take off from the limb, glide down over the water towards the low camera and dive in, one
    after another; the rings spread over the dark water"""
    FP, info, ts, aim = fly_info(); lt = t - 34.6
    o = np.array(info['cam'])
    x = float(np.clip(lt * FPS, 0, len(aim) - 1.001)); i0 = int(x)       # (interpolated: int() of a float time drops frames)
    a = aim[i0] + (aim[i0 + 1] - aim[i0]) * (x - i0)
    d = nrm(a - o); yaw = math.atan2(d[0], d[1]); pitch = math.asin(d[2])
    pitch = lerp(pitch, math.radians(-14), sm(6.6, 7.6, lt))            # after the last dive: down onto the rings,
    pitch = lerp(pitch, math.radians(-38), sm(7.4, 8.8, lt) ** 1.5)     # and down, as if following them in
    fov = lerp(27, 60, sm(.8, 6.0, lt))
    f, r, u = cam_basis(yaw, pitch)
    P = plate('fly'); mx, my, lat = pano_view(P, info, o, f, r, u, fov)
    img = cv2.remap(P, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    # the doves (16 px/deg, the same panorama): two neighbouring frames for a little motion blur
    x = round(lt * FPS, 4); D = None                                     # (rendered every other frame: blend the two nearest)
    f0 = int(x // 2) * 2; kf = (x - f0) / 2.0
    for fi, w in ((f0, 1 - kf), (f0 + 2, kf)):
        Fr = fly_frame(fi)
        if Fr is None: continue
        D = Fr * w if D is None else D + Fr * w
    ph, pw = P.shape[:2]
    if D is not None:
        sc = D.shape[1] / pw
        Dm = cv2.remap(D, (mx * sc + (sc - 1) * .5).astype(np.float32), (my * sc + (sc - 1) * .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        al = np.clip(Dm[..., 3:4], 0, 1); img = img * (1 - al) + Dm[..., [2, 1, 0]] * al
    M = wmask('flybg')
    if M is not None:
        if 'fly_env' not in _C:
            hz = int(round(info['lat'][1] / (info['lat'][1] - info['lat'][0]) * ph))
            Pm = cv2.resize(M, (pw, ph))[..., None]
            envp = P * (1 - Pm) + cv2.GaussianBlur(P, (0, 0), 25) * Pm * .6
            _C['fly_env'] = (envp, hz, shore(cv2.resize(M, (pw, ph)), hz))
        envp, hz, sh = _C['fly_env']
        env_t = envp
        if D is not None:                                               # the doves are mirrored too
            Dp = cv2.resize(D, (pw, ph), interpolation=cv2.INTER_LINEAR); a2 = np.clip(Dp[..., 3:4], 0, 1)
            env_t = envp * (1 - a2) + Dp[..., [2, 1, 0]] * a2
        envb = cv2.GaussianBlur(env_t, (0, 0), 7)
        m = cv2.remap(cv2.resize(M, (pw, ph)) if M.shape[:2] != (ph, pw) else M, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        def env(rv, blur):
            lon = np.degrees(np.arctan2(rv[:, 0], rv[:, 1])); la = np.degrees(np.arctan2(rv[:, 2], np.hypot(rv[:, 0], rv[:, 1])))
            ex = ((lon - info['lon'][0]) / (info['lon'][1] - info['lon'][0]) * pw - .5).astype(np.float32)
            ey = ((info['lat'][1] - la) / (info['lat'][1] - info['lat'][0]) * ph - .5).astype(np.float32)
            return sample_env(env_t, envb, ex, ey, blur)
        Wt = water(o, rays(f, r, u, fov), m, env, t, 2 * math.tan(math.radians(fov) / 2) / H)
        dsh = cv2.remap(sh, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        lap = np.exp(-dsh / 3.0) * (.5 + .5 * np.sin(t * 2.2 + flow_noise((H, W), t, 30, (3, 1), 22) * 3)) * (dsh < 30)
        Wt = Wt + (lap * .09)[..., None] * np.array([.7, .78, .9])
        if D is not None: m = m * (1 - al[..., 0])                    # a dove in front of the water stays in front
        img = img * (1 - m[..., None]) + Wt * m[..., None]
    img = img + splash_layer(lt, o, f, r, u, fov, FP)
    return img

def horizon_row(info, f, r, u, fov):
    """the frame row of the horizon (lat 0) in the middle column"""
    ty = math.tan(math.radians(fov) / 2)
    # the horizontal direction under the camera's forward: solve d·z = 0 along the middle column
    Y = -f[2] / u[2] if abs(u[2]) > 1e-6 else 0.0
    return (1 - Y / ty) / 2 * H

# ------------------------------------------------------------------ «Дістаньмо собі дрібного піску» (43.0–52.3)
def sprite(k):
    key = ('spr', k)
    if key not in _C:
        im = cv2.imread(os.path.join(BL, f'dove_sprite_{k}.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
        _C[key] = im
    return _C[key]

def put_sprite(img, spr, cx, cy, size, ang, tint, alpha=1.0):
    """a dove sprite (RGBA) centred at (cx, cy), `size` px wide, rotated by ang degrees, tinted, over img"""
    h, w = spr.shape[:2]; s = size / w
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, s); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    lay = cv2.warpAffine(spr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    a = np.clip(lay[..., 3:4], 0, 1) * alpha
    col = lay[..., [2, 1, 0]] * np.array(tint)
    return img * (1 - a) + col * a

def bubbles(lay, t, src, rate, seed, rise=160.0, spread=40.0, life=2.4, size=(2, 7), col=(.75, .9, 1.0)):
    """bubbles shed from a moving source src(t) -> (x, y): they wobble up and fade"""
    rng = np.random.default_rng(seed); n = int(rate * 9)
    t0 = rng.uniform(-1, 8, n); sz = rng.uniform(*size, n); ph = rng.uniform(0, 6.3, n); dx = rng.normal(0, spread, n)
    for i in range(n):
        a = t - t0[i]
        if not (0 < a < life): continue
        x0, y0 = src(t0[i])
        if x0 is None: continue
        x = x0 + dx[i] * (a / life) ** .5 + 6 * math.sin(a * 7 + ph[i]); y = y0 - rise * a * (1 + .3 * sz[i] / size[1])
        g = (1 - a / life) * .9
        cv2.circle(lay, (int(x), int(y)), int(sz[i]), (col[0] * g * .5, col[1] * g * .5, col[2] * g * .5), 1, cv2.LINE_AA)
        cv2.circle(lay, (int(x - sz[i] * .35), int(y - sz[i] * .35)), max(1, int(sz[i] * .3)), (g, g, g), -1, cv2.LINE_AA)

def god_rays(t, src, spread=1.0, seed=5):
    """shafts of light down through the water from a point above the frame"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = np.arctan2(xx - src[0], yy - src[1]); dist = np.hypot(xx - src[0], yy - src[1])
    key = ('gr', seed)
    if key not in _C:
        _C[key] = np.random.default_rng(seed).standard_normal(4096).astype(np.float32)
    g = _C[key]; q = (ang / spread * 60 + 2048) % 4000
    v = 0
    for octv, sp, amp in ((1, .35, 1.0), (2.7, -.6, .6), (6.1, .9, .35)):
        qq = (q * octv + t * sp * 10) % 4000; i0 = qq.astype(int); fr = qq - i0
        v = v + amp * (g[i0] * (1 - fr) + g[(i0 + 1) % 4096] * fr)
    v = np.clip(v * .5 + .25, 0, None) ** 2
    return v * np.exp(-dist / 1500.0)

def under_plate():
    if 'under' not in _C:
        p = os.path.join(BL, 'plate_under.png')
        if not os.path.exists(p): p = os.path.join(BL, 'sea_under.png')
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED)[..., [2, 1, 0]].astype(np.float32) / 255.0
        _C['under'] = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC) if im.shape[1] != W else im
    return _C['under']

def gold_sand(t, seed=21):
    """grains of the sand lifted off the bottom by the doves, catching the light golden; they swirl up and multiply
    into a whirl of motes that becomes the dust of the young Solar System"""
    lay = np.zeros((H, W, 3), np.float32); u = t - 43.0
    if u < 5.4: return lay
    rng = np.random.default_rng(seed); n = 9000
    born = 5.4 + rng.uniform(0, 3.4, n) ** 1.2; x0 = W / 2 + rng.normal(0, 150, n); y0 = H * .78 + rng.normal(0, 40, n)
    ph = rng.uniform(0, 6.283, n); rad = rng.uniform(60, 520, n); sp = rng.uniform(.25, .9, n); br = rng.uniform(.3, 1.0, n) ** 2
    a = np.clip(u - born, 0, None); live = (u > born)
    whirl = sm(6.5, 9.0, u)
    th = ph + a * sp * (1.2 + 1.5 * whirl)
    x = x0 * (1 - whirl) + (W / 2 + np.cos(th) * rad * (.4 + whirl)) * whirl + np.cos(th) * 30 * (1 - whirl)
    y = y0 - a * 120 * (1 - whirl) + (H * .5 + np.sin(th) * rad * .45 * (.4 + whirl)) * whirl * 1 - y0 * whirl * 0
    y = y * (1 - whirl) + (H * .52 + np.sin(th) * rad * .42 * (.5 + whirl)) * whirl
    ok = live & (x > 1) & (x < W - 2) & (y > 1) & (y < H - 2)
    tw = .6 + .4 * np.sin(u * 9 + ph * 3)
    g = (br * tw * np.clip(a / .4, 0, 1))[ok][:, None] * np.array([1.0, .78, .38]) * (1.4 + 2.5 * whirl)
    np.add.at(lay, (y[ok].astype(int), x[ok].astype(int)), g)
    return cv2.GaussianBlur(lay, (0, 0), 1.1) * 1.6 + cv2.GaussianBlur(lay, (0, 0), 7) * 2.5 + cv2.GaussianBlur(lay, (0, 0), 30) * 3

def shot_under(t):
    """43.0–52.3 s: under the sea — first looking up at the silver surface, the doves come down through the light
    shafts trailing bubbles; the view sinks to the rippled sand; they touch the bottom and the grains fly up gold"""
    u = t - 43.0
    tilt = sm(3.4, 5.6, u)                                            # 0 = looking up at the surface, 1 = at the bottom
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    deep = np.array([.004, .03, .05]); light = np.array([.06, .25, .30])
    up = deep + (light - deep) * (1 - yy) ** 1.6
    # the bright window of the surface, rippling
    n1 = flow_noise((H, W), t, 40, (12, 5), 31); n2 = flow_noise((H, W), t * 1.7, 12, (-20, 9), 32)
    xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    win = np.clip(1 - ((xx * 1.1) ** 2 + ((yy[..., 0] - .02) * 2.4) ** 2) + n1 * .06, 0, 1) ** 2
    caust = cv2.GaussianBlur(np.clip(1 - np.abs(n2 * 2.2), 0, 1) ** 6, (0, 0), 2.0)
    up = up + (win * (.3 + .32 * caust))[..., None] * np.array([.55, .8, .9])
    up = up + (god_rays(t, (W * .5, -300), 1.0, 33) * (1 - yy[..., 0]) ** .8)[..., None] * np.array([.12, .3, .34])
    # the bottom (Blender plate) with moving caustic light
    B = under_plate()
    shift = lerp(H * .55, 0, tilt)                                     # tilting down: the bottom rises into the frame
    bot = cv2.warpAffine(B, np.float32([[1, 0, 0], [0, 1, shift]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) if shift > .5 else B
    cb = cv2.GaussianBlur(np.clip(1 - np.abs(flow_noise((H, W), t * 1.3, 24, (16, -7), 34) * 2.0), 0, 1) ** 7, (0, 0), 1.5)
    rows = np.clip((yy[..., 0] - .45) / .5, 0, 1)
    bot = bot * (1 + (cb * rows * .25)[..., None] * np.array([.6, .85, .8])) + (god_rays(t, (W * .45, -900), .8, 35) * .5)[..., None] * np.array([.05, .13, .15])
    img = up * (1 - tilt) + bot * tilt
    # the doves: down through the water, then gliding to the sand
    lay = np.zeros((H, W, 3), np.float32)
    starts = (0.0, .35, .7)
    for k in range(3):
        a = u - starts[k]
        def pos(tau, k=k):
            aa = tau - starts[k]
            if aa < 0: return None, None
            # in the up-view: from the window down and towards us; in the bottom view: down to the sand
            x = W * (.32 + .18 * k) + 60 * math.sin(aa * 1.1 + k)
            yv = lerp(H * .08, H * .62, sm(0, 3.6, aa)); yb = lerp(H * .12, H * .74 - 30 * k, sm(3.0, 6.2, aa))
            return x, lerp(yv, yb, sm(3.4, 5.6, tau))
        x, y = pos(u)
        if x is None: continue
        size = lerp(150, 330, sm(0, 3.6, a)) * lerp(1, .62, tilt)
        ang = lerp(-70 + 25 * k, -15 + 10 * k, sm(3.5, 6.0, u))
        spr = sprite(1 if k != 1 else 2)
        hz = lerp(1.0, .75, sm(0, 3.6, a))
        img = put_sprite(img, spr, x, y, size, ang, (.7 * hz, .9 * hz, 1.0 * hz), alpha=.92 * (1 - sm(50.2, 51.2, t)))
        bubbles(lay, u, pos, 55, 50 + k, rise=170, spread=35)
    if u < 1.6:                                                       # going in: a rush of bubbles past the lens
        rngb = np.random.default_rng(77); nb = 260
        bx = rngb.uniform(0, W, nb); by0 = rngb.uniform(H * .3, H * 1.3, nb); bs = rngb.uniform(3, 22, nb); bv = rngb.uniform(700, 1700, nb)
        for i in range(nb):
            y = by0[i] - bv[i] * u; g = (1 - u / 1.6) * .8
            if -30 < y < H + 30:
                cv2.circle(lay, (int(bx[i] + 14 * math.sin(u * 9 + i)), int(y)), int(bs[i]), (.5 * g, .7 * g, .8 * g), 2, cv2.LINE_AA)
    img = img + cv2.GaussianBlur(lay, (0, 0), .8)
    # sand stirred up and the golden grains
    puff = sm(5.4, 6.2, u) * (1 - sm(7.5, 9.0, u))
    img = img + (np.exp(-((yy[..., 0] - .76) / .07) ** 2) * np.exp(-(xx / .5) ** 2) * puff)[..., None] * np.array([.12, .14, .12])
    img = img + gold_sand(t)
    img = img * sm(43.0, 43.6, t)
    return img

# ------------------------------------------------------------------ the space part (space.py renders it)
def space_shot(name):
    def fn(t):
        p = os.path.join(WK, 'space', name, f'f_{int(round(t * FPS)):05d}.jpg')
        if not os.path.exists(p): return np.zeros((H, W, 3), np.float32)
        return cv2.imread(p)[..., ::-1].astype(np.float32) / 255.0
    fn.__name__ = 'space_' + name
    return fn

# ------------------------------------------------------------------ back home (76.4–89): the polonyna under the stars
def shot_end(t):
    """the Carpathians again, as at the start: the Milky Way over Chornohora, the gaze slowly coming down to the
    ridge and the warm window of the koliba; a meteor"""
    k = sm(76.4, 86.0, t)
    pitch = math.radians(lerp(24, 6, k)); yaw = math.radians(lerp(2.0, -6.0, k)); fov = lerp(62, 58, k)
    f, r, u = cam_basis(yaw, pitch)
    L = land_view(f, r, u, fov)
    sky = sky_view(f, u, fov, k=1.0)
    # a meteor (the Ursids are still about on Christmas Eve)
    a = (t - 80.2) / .55
    if 0 < a < 1.4:
        lay = np.zeros((H, W, 3), np.float32)
        p0 = np.array([W * .78, H * .12]); p1 = np.array([W * .42, H * .33])
        for j in range(40):
            s = min(a, 1.0) * (j / 39); q = p0 + (p1 - p0) * s; g = (s / max(a, 1e-3)) ** 3 * (1 - max(0, a - 1) / .4)
            cv2.circle(lay, (int(q[0]), int(q[1])), 2, (g, g, g * 1.1), -1, cv2.LINE_AA)
        sky = sky + cv2.GaussianBlur(lay, (0, 0), 1.2) * .9
    img = L[..., :3] * LAND_GAIN + (1 - L[..., 3:4]) * sky
    return img * sm(76.6, 78.2, t) * (1 - sm(88.2, 89.0, t))

SHOTS = [(0.0, 18.4, shot_snow, 'lin'), (17.0, 27.2, shot_sea, 'disp'), (26.2, 35.0, shot_doves, 'disp'),
         (34.6, 43.4, shot_fly, 'disp'), (43.0, 52.3, shot_under, 'disp'), (51.3, 60.6, space_shot('dust'), 'disp'),
         (59.8, 68.9, space_shot('sunrise'), 'disp'), (68.1, 77.2, space_shot('moon'), 'disp'), (76.4, 89.0, shot_end, 'lin')]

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

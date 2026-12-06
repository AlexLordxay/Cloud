# «Швидкість світла» — every frame (1080x1920, 30 fps). One continuous flight with the light, no hard cuts
# (the shots overlap ~0.4 s and dissolve while the camera moves). Video seconds = voice + 0.3.
#   SUN     0–13.9   the site's Sun close → pull back: the Sun up, the Earth down → the Sun vanishes,
#                    the last light runs to the Earth (8:20) → the Earth goes dark → the Sun is back
#   WAVE    13.6–31.2 flying with the light: the wave leaves the Sun, wide, close at speed past Venus, on to the Earth
#   EARTH   30.9–36.4 a beam circles the Earth 7.5 times in one second
#   JUPITER 36.1–57.0 Io slides into Jupiter's shadow → zoom out to the Sun, the Earth's orbit near/far: the delay
#   MOON    56.7–60.5 a pulse from the Moon to the Earth: 1.3 s
#   MARS    60.2–67.0 Mars, a signal to the blue dot of the Earth: 3–22 min
#   VOYAGER 66.8–74.9 Voyager 1 far out, the Sun a bright star, its signal: one day
#   STARS   74.5–85.7 the real stars, Orion, down to Betelgeuse (a red supergiant)
#   M31     85.3–94.9 the Andromeda galaxy
#   NIGHT   94.5–108  the night sky over the reservoir («Найраніший захід»), the Milky Way
#   python3 render.py [workers] [frame …]  |  python3 render.py still t1 t2 …
import math, os, sys, json
import numpy as np
from PIL import Image, ImageDraw
from multiprocessing import Pool
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'winter_sun'))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sunset'))
from common import sm, ramp, lerp, lerpv, nrm, ease, ll, cam, cam_dir, project, sky as starsky, rot_axis, W, H, FPS
import sunk
import earthw as E
import bodies as B
import importlib.util
_spec = importlib.util.spec_from_file_location('ws_render', os.path.join(TOOLS, 'scenes', 'winter_sun', 'render.py'))
WS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(WS)

WORK = os.path.join(TOOLS, 'work', 'lightspeed'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']
GAL = WS.GAL
SPOTS = WS.SPOTS
glow_lines, glow_dot, proj1, proj_many = WS.glow_lines, WS.glow_dot, WS.proj1, WS.proj_many

def kmin(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b: return va + (vb - va) * (t - a) / (b - a)
    return keys[-1][1]

def slerp(a, b, k):
    a = nrm(a); b = nrm(b)
    om = math.acos(max(-1.0, min(1.0, float(a @ b))))
    if om < 1e-6: return a
    return nrm((math.sin((1 - k) * om) * a + math.sin(k * om) * b) / math.sin(om))

# ---------------------------------------------------------------- post (as in «Найраніший захід»)
def aces(v):
    a, b, c, d, f = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((v * (a * v + b)) / (v * (c * v + d) + f), 0, 1)

def post(img, expo=1.0, bloom_k=0.6, vig=0.22, sat_k=1.1, thr=1.0):
    x = np.nan_to_num(img, nan=0.0, posinf=50.0).astype(np.float32) * expo
    b = np.clip(x - thr, 0, 60)
    if b.max() > 0:
        s = b.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
        acc = gaussian_filter(s, (2, 2, 0)) * 0.5 + gaussian_filter(s, (8, 8, 0)) * 0.35 + gaussian_filter(s, (30, 30, 0)) * 0.3
        x = x + np.repeat(np.repeat(acc, 4, 0), 4, 1) * bloom_k
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - vig * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    x = x * v[..., None]
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    y = x * (aces(lum) / np.maximum(lum, 1e-6))[..., None] * 0.7 + aces(x) * 0.3
    l = y.mean(axis=2, keepdims=True)
    y = np.clip(l + (y - l) * sat_k, 0, 1) ** (1 / 2.2)
    return np.clip(y, 0, 1)

def to_u8(a): return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

import sitesun as SS
_SUN = {}
def _sun_assets():
    if not _SUN:
        a = np.asarray(Image.open(os.path.join(B.TEX, 'sun.jpg')).convert('RGB'), np.float32) / 255.0   # sRGB, as the site samples it
        _SUN['tex'] = np.ascontiguousarray(a); _SUN['spots'] = SS.spots(); _SUN['proms'] = SS.prominences()
    return _SUN

def sun_at(img, c, centre, R, t, gain=1.0, rot=None, tint=(1.0, 1.0, 1.0), prom=1.0):
    """a fiery Sun: the site's sun texture glowing (limb-darkened, turning), a corona and prominences at the limb"""
    o, f, r, u, k = c
    centre = np.asarray(centre, float)
    D = np.linalg.norm(np.asarray(o, float) - centre)
    rp = k * R / math.sqrt(max(1e-9, D * D - R * R))           # radius on screen, px
    x, y, z = proj1(c, centre)
    if z <= 0: return
    # corona: soft glow + rays
    tc = np.array(tint, np.float32)
    glow_dot(img, x, y, rp * 1.0, (1.0 * tc[0], 0.55 * tc[1], 0.22 * tc[2]), gain=0.30 * gain, halo=1.10)
    glow_dot(img, x, y, rp * 1.0, (1.0 * tc[0], 0.6 * tc[1], 0.3 * tc[2]), gain=0.025 * gain, halo=1.45)
    z_ = zb()
    rot = np.eye(3) if rot is None else rot
    B.body(img, z_, c, centre, R, rot, 'sun', np.array([0, 0, 1.0]), gain=1.25 * gain, amb=1.0, lit_k=0.0, limb=0.55,
           tint=(tint[0], tint[1] * 0.92, tint[2] * 0.85))
    # prominences: glowing loops standing on the limb (screen-space arcs, they breathe a little)
    if prom > 0 and rp > 40:
        rng = np.random.default_rng(11)
        for q in range(9):
            a0 = rng.uniform(0, 2 * math.pi); span = rng.uniform(0.04, 0.12); hgt = rng.uniform(0.03, 0.09) * (1 + 0.1 * math.sin(t * 0.7 + q))
            pts = []
            for s_ in np.linspace(0, 1, 40):
                a = a0 + span * (s_ - 0.5)
                rr = rp * (1.0 + hgt * math.sin(math.pi * s_) ** 0.8)
                pts.append([x + rr * math.cos(a), y + rr * math.sin(a)])
            for dd in (-0.004, 0.0, 0.004):
                pp = [[x + (p_[0] - x) * (1 + dd), y + (p_[1] - y) * (1 + dd)] for p_ in pts]
                glow_lines(img, np.array(pp), (1.0 * tc[0], 0.40 * tc[1], 0.14 * tc[2]), w=max(1.5, rp * 0.0045), gain=0.9 * gain * prom, halo=0.7)


# Betelgeuse as in the «Бетельгейзе» video (scenes/betelgeuse/star.py)
sys.path.append(os.path.join(TOOLS, 'scenes', 'betelgeuse'))
import star as BST
def betel_img(c, t):
    o, f, r, u, k = c
    fov = 2 * math.atan((H / 2) / k)
    P = np.array([1.0, 1.0, 0.0, 4.0, 10 + t * 0.6, 0.0, 0.0, 0.9, 1.0, 1.0, 2.0, 0.0, 0.0, 0.0, 1.0])
    out = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
    BST.render(np.asarray(o, np.float64), np.asarray(f, np.float64), np.asarray(r, np.float64), np.asarray(u, np.float64), fov, W, H, 1, P, out, al)
    out = out + 0.7 * (out - gaussian_filter(out, (1.6, 1.6, 0))) * al[..., None]
    return np.maximum(out, 0)

def photon(img, c, A, Bp, u, t, size=1.0, alpha=1.0, packet=0.22, seed=0):
    """a light pulse from A to Bp at fraction u: a short electromagnetic wave packet (gold E, blue B, twisting),
    a trail of sparks that fade behind it, and a bright head with a four-ray star"""
    if alpha <= 0: return
    A = np.asarray(A, float); Bp = np.asarray(Bp, float)
    d = Bp - A; L = np.linalg.norm(d); e = d / L
    # two axes across the path
    q = np.array([0, 0, 1.0]) if abs(e[2]) < 0.9 else np.array([1.0, 0, 0])
    p1 = nrm(np.cross(e, q)); p2 = np.cross(e, p1)
    amp = 0.035 * L * size
    s0 = max(0.0, u - packet); s1 = min(1.0, u)
    if s1 <= s0: return
    ss = np.linspace(s0, s1, 160)
    env = np.sin(np.clip((ss - s0) / max(1e-6, (u - (u - packet))), 0, 1) * math.pi) ** 1.5
    ph = ss * L / (0.06 * L) * 2 * math.pi - t * 14.0
    base = A[None] + np.outer(ss, d)
    Ew = base + np.outer(env * amp * np.sin(ph), p1)
    Bw = base + np.outer(env * amp * np.sin(ph), p2)
    glow_lines(img, proj_many(c, Ew), (1.0, 0.80, 0.42), w=2.2 * size, gain=0.9 * alpha, halo=0.8)
    glow_lines(img, proj_many(c, Bw), (0.45, 0.75, 1.0), w=2.0 * size, gain=0.8 * alpha, halo=0.8)
    glow_lines(img, proj_many(c, base), (1.0, 0.95, 0.85), w=1.0, gain=0.35 * alpha, halo=0.5)
    # sparks left behind, drifting and fading
    rng = np.random.default_rng(seed)
    n = 70
    sp = rng.uniform(0.0, 1.0, n) * min(u, 0.6)
    off = rng.normal(0, 1, (n, 2)) * amp * 0.9
    for k_ in range(n):
        sk = u - sp[k_]
        if sk < 0: continue
        age = sp[k_] / 0.6
        P = A + d * sk + p1 * off[k_, 0] * (0.4 + age) + p2 * off[k_, 1] * (0.4 + age)
        x, y, z = proj1(c, P)
        if z <= 0: continue
        tw = 0.6 + 0.4 * math.sin(t * 9.0 + k_)
        glow_dot(img, x, y, 1.6 * size, (1.0, 0.85, 0.6) if k_ % 3 else (0.6, 0.8, 1.0), gain=0.9 * alpha * (1 - age) ** 2 * tw, halo=2.0)
    # the head: a hot core and a four-ray star
    hx, hy, hz = proj1(c, A + d * min(1.0, u))
    if hz > 0:
        glow_dot(img, hx, hy, 4.5 * size, (1.0, 0.96, 0.88), gain=1.4 * alpha, halo=2.6)
        rl = 46.0 * size * (0.85 + 0.15 * math.sin(t * 11.0))
        for ang in (0.35, 0.35 + math.pi / 2):
            ca, sa = math.cos(ang), math.sin(ang)
            glow_lines(img, np.array([[hx - ca * rl, hy - sa * rl], [hx + ca * rl, hy + sa * rl]]), (1.0, 0.9, 0.75), w=1.2, gain=0.5 * alpha, halo=0.6)

def zb(): return np.full((H, W), 1e30, np.float64)


# ---------------------------------------------------------------- the site's Sun, all the way to 31 s
# The Sun in SUN and WAVE is the site's own (recorded with rec.js: scenes lightspeed_fly / lightspeed_flyb (the same
# flight with the Sun hidden, for its vanishing) / lightspeed_wave). The cameras are made here and written to each
# scene's cams.json (python3 render.py cams), so the recorded Sun and the drawings on top (the Earth, the light,
# the wave, Venus) are seen through the very same camera. Our coords: the Sun at 0, radius 1; site = (x, z, -y) * R.
FLY = {k: os.path.join(TOOLS, 'work', k, 'frames') for k in ('lightspeed_fly', 'lightspeed_flyb', 'lightspeed_wave')}
UPZ = np.array([0.0, 0.0, 1.0])
def site_img(name, t):
    i = int(round(t * FPS))
    return np.asarray(Image.open(os.path.join(FLY[name], f'f_{i:05d}.jpg')).convert('RGB'), np.float32) / 255.0

def over(site, img, alpha=None, **kw):
    """the drawings (linear HDR, black background) graded as everywhere else, then laid over the recorded picture
    (screen); alpha: where a body covers the recorded sky"""
    o = post(img, **kw)
    if alpha is not None: site = site * (1 - alpha[..., None])
    return 1 - (1 - site) * (1 - o)

def body_alpha(z):
    return gaussian_filter((z < 1e29).astype(np.float32), 0.6)

def _odir(az, el):                      # the camera's direction from the Sun
    return np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])

def _down(f, a):                        # turn a view direction down by a (no roll: up stays z)
    r = nrm(np.cross(f, UPZ)); u = np.cross(r, f)
    return nrm(f * math.cos(a) - u * math.sin(a))

# ---------------------------------------------------------------- SUN: close → pull back → vanish → the last light → back
# 0–8.4 the camera of the first shot (az −18→−8°, el 8→4°, 6.2→5.3 R); then it backs straight away, tipping down a
# little: the Sun rises to the top, the Earth comes in below (half lit: the camera looks across the Sun–Earth line).
AZ1, EL1 = math.radians(-8.0), math.radians(4.0)
D2 = 41.5                                   # the camera's distance at the end of the pull-back (R)
PITCH2 = math.atan(530 / (960 / math.tan(math.radians(22.5))))     # the Sun at y≈430
TH_E = PITCH2 + math.atan(160 / (960 / math.tan(math.radians(22.5))))   # the Earth at y≈1120
_o2 = D2 * _odir(AZ1, EL1)
EARTH_P = _o2 + D2 * math.cos(TH_E) * _down(nrm(-_o2), TH_E)          # 12 R from the Sun, at a right angle
EARTH_R = 1.7
T_VANISH, T_ARRIVE, T_BACK = 10.2, 13.2, 13.45

def sun_pose(t):
    if t <= 8.4:
        e = ease(max(0.0, t / 8.4))
        o = lerp(6.2, 5.3, e) * _odir(math.radians(lerp(-18, -8, e)), math.radians(lerp(8, 4, e)))
        return o, np.zeros(3), UPZ, 45.0
    k = ease(min(1.0, (t - 8.4) / 1.8))
    d = 5.3 * (D2 / 5.3) ** k + 0.3 * max(0.0, t - 10.2)
    o = d * _odir(AZ1, EL1)
    return o, o + _down(nrm(-o), PITCH2 * k) * 10.0, UPZ, 45.0

def sun_cam(t):
    o, tg, up, fov = sun_pose(t); return cam(o, tg, up, fov)

def shot_sun(t):
    c = sun_cam(t)
    site = site_img('lightspeed_fly', t)
    # the Sun goes out (the recorded flight without it) and comes back
    sg = (1 - ramp(t, T_VANISH, T_VANISH + 0.25)) + ramp(t, T_BACK, T_BACK + 0.5)
    if sg < 0.999:
        b = site_img('lightspeed_flyb', t) ** 2.2
        site = (b + (site ** 2.2 - b) * min(1.0, sg)) ** (1 / 2.2)
    img = np.zeros((H, W, 3), np.float32)
    lab = {'shot': 'sun'}
    xs, ys, _ = proj1(c, np.zeros(3)); lab['sun'] = [xs, ys]
    fl = math.exp(-((t - T_VANISH) / 0.18) ** 2)
    if fl > 0.01: glow_dot(img, xs, ys, 30.0, (1.0, 0.85, 0.6), gain=2.2 * fl, halo=4.0)
    al = None
    if t > 8.6:
        z = zb()
        dark = ramp(t, T_ARRIVE - 0.05, T_ARRIVE + 0.35)          # (the Sun's back, but its light is 8 min away)
        rotE = B.rot_z(t * 0.4 + 2.2) @ B.rot_x(math.radians(23.4))
        B.body(img, z, c, EARTH_P, EARTH_R, rotE, 'earth_day_2k', nrm(-EARTH_P), gain=1.6, amb=0.01, atm=(0.35, 0.6, 1.0),
               atm_k=1.2, lit_k=1.0 - 0.97 * dark)
        al = body_alpha(z)
        xe, ye, _ = proj1(c, EARTH_P)
        D = np.linalg.norm(c[0] - EARTH_P); lab['earth'] = [xe, ye, c[4] * EARTH_R / D]
        # the last light: a ring running out from the Sun, reaching the Earth at T_ARRIVE
        if T_VANISH < t < T_ARRIVE + 0.6:
            fr = (t - T_VANISH) / (T_ARRIVE - T_VANISH)
            rr = fr * math.hypot(xe - xs, ye - ys)
            pts = np.array([[xs + rr * math.cos(a), ys + rr * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 361)])
            glow_lines(img, pts, (1.0, 0.85, 0.55), w=1.8, gain=0.75 * (1 - ramp(t, T_ARRIVE, T_ARRIVE + 0.6)), halo=1.4)
            lab['front'] = float(min(1.0, fr))
    return over(site, img, al, expo=1.0, bloom_k=0.35, thr=1.6), lab

# ---------------------------------------------------------------- WAVE: flying with the light (13.6–31.2)
#   13.6 the packet leaves the Sun, coming at us; the camera swings round it (E gold, B blue)
#   17.6 pull out wide: a thread of light in the empty dark, the Sun falling behind
#   20.8 close beside it at full speed, the dust streaks; Venus rushes past behind the wave
#   27.6 the camera falls behind, the light runs on to a blue dot — the Earth
_ST = {}
def tube_stars():
    if 'p' not in _ST:
        rng = np.random.default_rng(5)
        n = 3200
        p = np.stack([rng.uniform(-40, 260, n), rng.normal(0, 10, n), rng.normal(0, 10, n)], 1)
        p[np.hypot(p[:, 1], p[:, 2]) < 2.0, 1] += 5.0
        _ST['p'] = p; _ST['m'] = rng.uniform(0.2, 1.0, n) ** 3
    return _ST['p'], _ST['m']

T_W0, T_W1 = 13.6, 31.2
WV = 6.0
def wave_x(t): return 1.2 + WV * (t - T_W0)

def look_two(o, A, Bq, w, ang, fov):
    """a pose at o that sees A and Bq: aimed at the point w of the way from A to Bq and rolled so that A→Bq runs at
    ang degrees on screen (counter-clockwise from 'right')"""
    o = np.asarray(o, float); A = np.asarray(A, float); Bq = np.asarray(Bq, float)
    f = nrm(A + (Bq - A) * w - o)
    r = nrm(np.cross(f, UPZ)); u = np.cross(r, f)
    def scr(Q):
        d = Q - o; z = d @ f; return np.array([d @ r / z, d @ u / z])
    v = scr(Bq) - scr(A)
    th = math.atan2(v[1], v[0]) - math.radians(ang)
    return o, f, -r * math.sin(th) + u * math.cos(th), fov

def _mix(p, q, k):
    if k <= 0: return p
    if k >= 1: return q
    return (p[0] + (q[0] - p[0]) * k, nrm(p[1] + (q[1] - p[1]) * k), nrm(p[2] + (q[2] - p[2]) * k), p[3] + (q[3] - p[3]) * k)

def _P(t): return np.array([wave_x(t), 0.0, 0.0])
def _head(t): return _P(t) + np.array([3.6, 0.0, 0.0])
def axis_pose(o, xa, ang, fov):
    """aimed at the path at x = xa, rolled so that the light's direction runs at ang degrees on screen (−90: down)"""
    return look_two(o, np.array([xa - 0.5, 0, 0]), np.array([xa + 0.5, 0, 0]), 0.5, ang, fov)
def _orb(x, rho, ph):
    ph = math.radians(ph); return np.array([x, rho * math.cos(ph), rho * math.sin(ph)])
# The light runs DOWN the screen all through (the Sun at the top, as in the shot before; the Earth at the bottom):
# the camera's up is −x, with a little roll for life.
def rolled(o, tg, roll):
    f = nrm(tg - o); r = nrm(np.cross(f, -XAX)); u = np.cross(r, f)
    a = math.radians(roll)
    return o, f, -r * math.sin(a) + u * math.cos(a)
XAX = np.array([1.0, 0.0, 0.0])
def pose_a(t):                          # the packet leaves the Sun, coming at us; we swing out to its side
    e = sm((t - 13.6) / 3.8)
    X = wave_x(t)
    o = _orb(X + lerp(10.0, 1.0, e), lerp(2.4, 12.0, e ** 1.2), lerp(215.0, 195.0, e))
    return rolled(o, np.array([X + lerp(-1.0, 4.5, e ** 0.7), 0, 0]), lerp(-6.0, 6.0, e)) + (52.0,)
def pose_b(t):                          # wide: a thread of light in the dark, the Sun far behind it, up
    e = sm((t - 17.4) / 3.6)
    X = wave_x(t)
    o = _orb(X * 0.5 + lerp(-3.0, 3.0, e), lerp(88.0, 80.0, e), lerp(196.0, 186.0, e))
    return rolled(o, np.array([(X + 3.6) * 0.71, 0, 0]), lerp(8.0, -6.0, e)) + (50.0,)
def pose_c(t):                          # close beside it at full speed, circling round it a little
    e = sm((t - 21.0) / 6.6)
    X = wave_x(t)
    o = _orb(X + lerp(-1.0, 1.5, e), 5.2, lerp(205.0, 160.0, e))
    return rolled(o, np.array([X + 2.8, 0, 0]), lerp(-12.0, 10.0, e)) + (54.0,)
T_D = 27.6
def _cam_x(t):
    """where the camera is along the path: with the packet until T_D, then falling behind (speed → 15 %)"""
    if t <= T_D: return wave_x(t)
    s = t - T_D; T = 2.0
    x = min(s, T) / T
    a = T * (x ** 3 - 0.5 * x ** 4)                        # ∫ smoothstep
    return wave_x(T_D) + WV * (s - 0.85 * (a + max(0.0, s - T)))
EARTH_W = np.array([wave_x(T_W1) + 7.0, 0.0, 0.0])
def pose_d(t):                          # the camera slows and pulls away; the light runs on, down to the Earth
    k = sm((t - T_D) / 2.4)
    o = _orb(_cam_x(t) + lerp(1.5, 8.0, k), lerp(5.2, 34.0, k), 160.0)
    k2 = sm((t - T_D) / 3.2)
    return rolled(o, np.array([lerp(wave_x(t) + 2.8, EARTH_W[0] - 4.0, k2), 0, 0]), lerp(10.0, 4.0, k)) + (lerp(54.0, 48.0, k),)

# The wave's own frame (x along the path) sits in the Sun shot's frame by WQ (p_sun = WQ @ p_wave): the path leaves the
# Sun down the screen and towards the camera of the Sun shot, and the wave shot starts from that very camera (the two
# recordings then match through the dissolve, the Sun in the same place), diving in to the wave.
def _wq():
    o, tg, up, fov = sun_pose(T_W0); f = nrm(tg - o); r = nrm(np.cross(f, up)); u = np.cross(r, f)
    ex = nrm(-f * 0.75 - u * 0.65)
    ez = nrm(UPZ - (UPZ @ ex) * ex); ey = np.cross(ez, ex)
    return np.stack([ex, ey, ez], 1)
WQ = _wq()
def _start_pose():
    o, tg, up, fov = sun_pose(T_W0)
    return WQ.T @ o, WQ.T @ nrm(tg - o), WQ.T @ nrm(up), fov

def _cr(p0, p1, p2, p3, u):             # Catmull-Rom
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
def _akeys():
    o0, f0, u0, fov0 = _start_pose(); P0 = _P(T_W0)
    ks = [(T_W0, o0 - P0, o0 + f0 * np.linalg.norm(o0) - P0, 0.0, fov0)]
    #      t     camera (rel. to the packet)   aim (rel.)            roll  fov
    for t, x, rho, ph, ax, roll, fov in ((14.7, 12.0, 4.0, 215.0, 0.0, -6.0, 50.0), (15.7, 8.0, 6.5, 210.0, 2.4, -2.0, 51.0),
                                         (16.6, 4.0, 9.5, 200.0, 3.8, 3.0, 52.0), (17.4, 1.0, 12.0, 195.0, 4.5, 6.0, 52.0)):
        ks.append((t, _orb(x, rho, ph), np.array([ax, 0.0, 0.0]), roll, fov))
    return ks
AKEYS = None
def _dive(t):
    """the Sun shot's camera dives in to the packet as it leaves the Sun, then swings out to its side"""
    global AKEYS
    if AKEYS is None: AKEYS = _akeys()
    ts = [k[0] for k in AKEYS]
    tt = min(max(t, ts[0]), ts[-1])
    i = max(0, min(len(ts) - 2, int(np.searchsorted(ts, tt, 'right')) - 1))
    u = (tt - ts[i]) / (ts[i + 1] - ts[i])
    g = lambda n, j: np.asarray(AKEYS[min(max(n, 0), len(AKEYS) - 1)][j], float)
    orel = _cr(g(i - 1, 1), g(i, 1), g(i + 1, 1), g(i + 2, 1), u)
    trel = _cr(g(i - 1, 2), g(i, 2), g(i + 1, 2), g(i + 2, 2), u)
    roll = lerp(AKEYS[i][3], AKEYS[i + 1][3], u); fov = lerp(AKEYS[i][4], AKEYS[i + 1][4], u)
    P = _P(t); o = P + orel; tg = P + trel
    o_, f, up = rolled(o, tg, roll)
    k0 = sm((t - T_W0) / 1.1)               # the start's own up (the Sun shot's) turning into the path's
    if k0 < 1:
        u0 = _start_pose()[2]
        up = nrm(u0 + (up - u0) * k0)
        r = nrm(np.cross(f, up)); up = np.cross(r, f)
    return o, f, up, fov

def wave_pose(t):
    p = _dive(t)
    p = _mix(p, pose_b(t), sm((t - 16.9) / 1.7))
    p = _mix(p, pose_c(t), sm((t - 20.3) / 1.8))
    p = _mix(p, pose_d(t), sm((t - T_D) / 0.8))
    o, f, up, fov = p
    return o, o + f * 10.0, up, float(fov)

def wave_cam(t):
    o, tg, up, fov = wave_pose(t); return cam(o, tg, up, fov)

def _behind(t, x, y, dist):
    """the point at dist along the ray through screen (x, y) of the wave camera at t"""
    o, f, r, u, k = wave_cam(t)
    return o + dist * nrm(f + (x - W / 2) / k * r - (y - H / 2) / k * u)
VENUS_P = _behind(23.6, 800, 1150, 30.0); VENUS_R = 4.6

def wave_lines(img, c, t, X, a_in, near=1.0):
    xs = np.linspace(X - 9.0, X + 5.0, 560)
    env = np.exp(-((xs - (X - 2.0)) / 5.0) ** 4) * (xs > 1.05)
    ph = (xs - X) * 2 * math.pi / 1.6 - t * 9.0
    Ez = np.stack([xs, np.zeros_like(xs), 0.85 * env * np.sin(ph)], 1)
    By = np.stack([xs, 0.85 * env * np.sin(ph), np.zeros_like(xs)], 1)
    axis = np.stack([xs, np.zeros_like(xs), np.zeros_like(xs)], 1)
    w = 1.2 + 2.2 * near
    glow_lines(img, proj_many(c, axis), (1.0, 1.0, 1.0), w=1.2, gain=0.35 * a_in, halo=0.6)
    glow_lines(img, proj_many(c, Ez), (1.0, 0.78, 0.40), w=w, gain=0.85 * a_in, halo=0.9)
    glow_lines(img, proj_many(c, By), (0.45, 0.75, 1.0), w=w, gain=0.8 * a_in, halo=0.9)
    hx, hy, hz = proj1(c, np.array([X + 3.6, 0.0, 0.0]))
    if hz > 0: glow_dot(img, hx, hy, 3.0 + 3.0 * near, (1.0, 0.95, 0.85), gain=1.5 * a_in, halo=3.0)
    return hx, hy

def shot_wave(t):
    c = wave_cam(t); cp = wave_cam(t - 1 / 30.0 * 2.5)
    site = site_img('lightspeed_wave', t)
    img = np.zeros((H, W, 3), np.float32)
    lab = {'shot': 'wave'}
    # Venus, far side of the path (the wave passes in front of it)
    z = zb()
    if 20.5 < t < 27.0:
        rotV = B.rot_z(0.3) @ B.rot_x(math.radians(177.0))
        B.body(img, z, c, VENUS_P, VENUS_R, rotV, 'venus_atmosphere', nrm(-VENUS_P), gain=1.15, amb=0.004,
               atm=(1.0, 0.85, 0.6), atm_k=0.9)
        xv, yv, zv = proj1(c, VENUS_P)
        if zv > 0: lab['venus'] = [xv, yv, c[4] * VENUS_R / np.linalg.norm(c[0] - VENUS_P)]
    al = body_alpha(z)
    # the dust streaking past (longer the faster we go)
    P, M = tube_stars()
    a = proj_many(c, P); b = proj_many(cp, P)
    lay = Image.new('L', (W, H), 0); d = ImageDraw.Draw(lay)
    ok = np.isfinite(a).all(1) & np.isfinite(b).all(1)
    zc = (P - c[0]) @ c[1]
    for i in np.where(ok & (zc > 0.5))[0]:
        x0, y0 = a[i]; x1, y1 = b[i]
        if -50 < x0 < W + 50 and -50 < y0 < H + 50 and abs(x1 - x0) < 700 and abs(y1 - y0) < 700:
            d.line((x0, y0, x1, y1), fill=int(110 + 145 * M[i]), width=2 if M[i] > 0.5 else 1)
    st = np.asarray(lay, np.float32)[..., None] / 255.0 * np.array([0.75, 0.85, 1.0], np.float32) * 0.55
    img += st * (1 - al[..., None])
    # the Earth ahead at the end: a blue dot growing
    if t > T_D - 0.5:
        xe, ye, ze = proj1(c, EARTH_W)
        if ze > 0:
            ea = ramp(t, T_D - 0.5, T_D + 1.0)
            glow_dot(img, xe, ye, 3.0 + 2.0 * ramp(t, T_D, T_W1), (0.35, 0.6, 1.0), gain=1.3 * ea, halo=2.5)
            lab['earthdot'] = [xe, ye]
    X = wave_x(t)
    a_in = ramp(t, T_W0 + 0.1, T_W0 + 0.9)
    near = 1.0 - ramp(t, 17.6, 19.0) * (1 - ramp(t, 20.9, 22.2)) - 0.5 * ramp(t, T_D + 0.5, T_W1)
    hx, hy = wave_lines(img, c, t, X, a_in, near)
    lab['head'] = [hx, hy]
    return over(site, img, al, expo=1.0, bloom_k=0.6), lab

def cams_json():
    """the cameras for the recorded flights (site coords are made in fly.js)"""
    def put(name, pose, t0, t1):
        i0, i1 = int(round(t0 * FPS)), int(round(t1 * FPS))
        cams = []
        for i in range(i0, i1 + 1):
            o, tg, up, fov = pose(i / FPS)
            if name == 'lightspeed_wave': o, tg, up = WQ @ o, WQ @ tg, WQ @ up
            cams.append([round(float(v), 6) for v in (*o, *tg, *up)] + [fov])
        p = os.path.join(TOOLS, 'scenes', name, 'cams.json')
        json.dump({'i0': i0, 'cams': cams}, open(p, 'w'))
        print(name, i0, i1)
    put('lightspeed_fly', sun_pose, 0.0, 14.1)
    put('lightspeed_flyb', sun_pose, 0.0, 14.1)
    put('lightspeed_wave', wave_pose, 13.5, 31.4)

# ---------------------------------------------------------------- EARTH: 7.5 times round in one second
T_E0, T_E1 = 30.9, 36.4
def shot_earth(t):
    k = (t - T_E0) / (T_E1 - T_E0)
    s = nrm(ll(10.0, -20.0))                              # the Sun over the Atlantic: Europe and Africa by day
    v = nrm(ll(lerp(32.0, 26.0, k), lerp(8.0, 22.0, k)))
    d = lerp(4.4, 3.9, ease(k)) * E.RE
    c = cam(v * d, np.zeros(3), [0, 0, 1.0], 44)
    img = np.zeros((H, W, 3), np.float32)
    starsky(img, c, GAL, 0.6, stars=1.0, band=0.3)
    E.earth(img, c, s, sun_k=18.0, disc_k=0.0, cloud_k=0.6, night_k=1.2, snow=0.6, expo=0.30, air_k=0.75)
    # the beam: a great circle tilted to the view, 300 km up; 7.5 laps between 31.7 and 35.3
    run = min(1.0, max(0.0, (t - 31.7) / 3.6))
    laps = 7.5 * run
    ax = nrm(np.cross(v, [0, 0, 1.0]) * 0.35 + np.array([0, 0, 1.0]))
    e1 = nrm(np.cross(ax, [1.0, 0, 0])); e2 = np.cross(ax, e1)
    Rr = E.RE + 450.0
    head = 2 * math.pi * laps
    tail = np.linspace(head - 2 * math.pi * 0.85, head, 220)
    pts = np.array([Rr * (math.cos(a) * e1 + math.sin(a) * e2) for a in tail])
    # hide the parts behind the globe
    o = c[0]
    vis = []
    for P in pts:
        dvec = P - o; L = np.linalg.norm(dvec); dd = dvec / L
        b = o @ dd; cc = o @ o - E.RE ** 2; disc = b * b - cc
        hid = disc > 0 and 0 < (-b - math.sqrt(disc)) < L
        vis.append(not hid)
    scr = proj_many(c, pts)
    scr[~np.array(vis)] = np.nan
    if run > 0:
        for m in range(0, len(scr) - 1, 6):
            fade = (m / len(scr)) ** 1.5
            glow_lines(img, scr[m:m + 7], (1.0, 0.9, 0.6), w=3.0, gain=1.8 * fade, halo=1.4)
        if vis[-1]:
            glow_dot(img, scr[-1][0], scr[-1][1], 8.0, (1.0, 0.95, 0.8), gain=4.0, halo=4.0)
    return WS.post(img, 1.0, grade=True), {'shot': 'earth', 'laps': laps}

# ---------------------------------------------------------------- JUPITER: Io into the shadow → Rømer's picture
T_J0, T_J1 = 36.1, 57.0
IO_A = 5.9; IO_R = 0.2
AU_RJ = 2092.5                                       # 1 au in Jupiter radii
SUN_J = np.array([-5.2 * AU_RJ, 0.0, 0.0])
def io_pos(t):
    th = math.radians(kmin(t, [(T_J0, -32.0), (49.0, -10.5), (53.5, -2.0), (T_J1, 6.0)]))
    return np.array([IO_A * math.cos(th), IO_A * math.sin(th), 0.25]), th

def jup_cam(t):
    k = (t - T_J0)
    # close: beside Jupiter, Io coming round towards the shadow; then zoom out (52.8 → 56.6) to the top view
    o1 = np.array([-8.5 + 0.05 * k, -10.5 + 0.08 * k, 2.6]); t1 = np.array([2.4, 0.0, 0.0]); u1 = np.array([-1.0, 0, 0.0])
    z = ease(min(1.0, max(0.0, (t - 52.6) / 2.6)))
    if z <= 0: return cam(o1, t1, u1, 48)
    t2 = np.array([-2.6 * AU_RJ, 0.0, 0.0])
    D1 = np.linalg.norm(o1 - t1); D2 = 2.9e4
    tg = t1 + (t2 - t1) * (z ** 2.2)
    dirv = slerp(o1 - t1, np.array([0.0, -0.05, 1.0]), min(1.0, z * 1.3))
    D = math.exp(lerp(math.log(D1), math.log(D2), z))
    up = nrm(slerp(np.array([-1.0, 0, 0.0001]), np.array([1.0, 0.02, 0]), min(1.0, z * 1.3)))
    return cam(tg + dirv * D, tg, up, lerp(48, 50, z))

def shot_jupiter(t):
    c = jup_cam(t)
    img = np.zeros((H, W, 3), np.float32)
    starsky(img, c, GAL, 0.6, stars=1.0, band=0.3)
    s = np.array([-1.0, 0.0, 0.0])
    z = zb()
    lab = {'shot': 'jup'}
    far = np.linalg.norm(c[0]) > 200
    # the Sun (far left; seen in the wide view)
    if far:
        xs, ys, zs = proj1(c, SUN_J)
        glow_dot(img, xs, ys, 9.0, (1.0, 0.85, 0.55), gain=5.0, halo=5.0); lab['sun'] = [xs, ys]
        # the orbits of the Earth and Jupiter
        a_o = ramp(t, 53.4, 54.2)
        ring = lambda R: np.array([SUN_J + R * np.array([math.cos(q), math.sin(q), 0]) for q in np.linspace(0, 2 * math.pi, 361)])
        glow_lines(img, proj_many(c, ring(AU_RJ)), (0.5, 0.75, 1.0), w=1.6, gain=0.6 * a_o, halo=0.7)
        glow_lines(img, proj_many(c, ring(5.2 * AU_RJ)), (1.0, 0.8, 0.55), w=1.4, gain=0.4 * a_o, halo=0.6)
        # the Earth near Jupiter and far from it (the other side of the orbit), the two light paths
        a_p = ramp(t, 54.0, 54.8)
        En = SUN_J + AU_RJ * np.array([1.0, 0.0, 0]); Ef = SUN_J + AU_RJ * np.array([math.cos(math.radians(170)), math.sin(math.radians(170)), 0])
        for X, col, nm in ((En, (0.5, 0.8, 1.0), 'near'), (Ef, (0.5, 0.8, 1.0), 'far')):
            x, y, _ = proj1(c, X); glow_dot(img, x, y, 7.0, col, gain=2.5 * a_o, halo=2.0); lab[nm] = [x, y]
            seg = proj_many(c, np.array([X * q for q in np.linspace(0.0, 1.0, 60)]))   # from Jupiter (origin) to X
            glow_lines(img, seg, (1.0, 0.9, 0.6), w=1.8, gain=0.9 * a_p, halo=0.8, dash=18.0)
        xj, yj, _ = proj1(c, np.zeros(3)); glow_dot(img, xj, yj, 6.0, (1.0, 0.8, 0.55), gain=2.0 * ramp(t, 53.5, 54.5), halo=2.0)
        lab['jup'] = [xj, yj]
    # Jupiter and Io
    rotJ = B.rot_z(t * 0.25 + 1.0) @ B.rot_x(math.radians(3.1))
    B.body(img, z, c, np.zeros(3), 1.0, rotJ, 'jupiter_2k', s, gain=1.5, amb=0.004, flat=0.065)
    P, th = io_pos(t)
    # Io in Jupiter's shadow (a cylinder along +x behind the planet, soft edge)
    inside = P[0] > 0 and abs(P[1]) < 1.0 + IO_R and abs(P[2]) < 1.0 + IO_R
    sh = 1.0
    if P[0] > 0:
        rr = math.hypot(P[1], P[2] / (1 - 0.065))
        sh = min(1.0, max(0.0, (rr - (1.0 - IO_R)) / (2 * IO_R)))
    B.body(img, z, c, P, IO_R, B.rot_z(th + 2.0), 'io', s, gain=1.6, amb=0.002, lit_k=sh)
    x, y, _ = proj1(c, P); lab['io'] = [x, y, sh]
    # the shadow, drawn faintly (two edges behind the planet), only in the close view
    if not far:
        a_s = ramp(t, 44.5, 45.5) * (1 - ramp(t, 52.8, 53.6))
        for yy_ in (-1.0, 1.0):
            seg = proj_many(c, np.array([[x_, yy_, 0.0] for x_ in np.linspace(0.3, 9.0, 60)]))
            glow_lines(img, seg, (0.6, 0.7, 1.0), w=1.4, gain=0.35 * a_s, halo=0.5, dash=16.0)
        xs_, ys_, _ = proj1(c, np.array([6.5, -1.3, 0.0])); lab['shadow'] = [xs_, ys_, a_s]
    return post(img, 1.0, bloom_k=0.5, sat_k=1.1), lab

# ---------------------------------------------------------------- MOON: 1.3 s
T_M0, T_M1 = 56.7, 60.5
def shot_moon(t):
    k = (t - T_M0) / (T_M1 - T_M0)
    Em = np.zeros(3); Mo = np.array([12.0, 2.5, 1.6])
    s = nrm(np.array([0.4, -1.0, 0.25]))
    c = cam(np.array([lerp(4.0, 5.0, k), -20.0, lerp(3.2, 2.6, k)]), np.array([4.5, 1.2, 0.8]), [-1.0, 0, 0], 50)
    img = np.zeros((H, W, 3), np.float32)
    starsky(img, c, GAL, 0.6, stars=1.0, band=0.3)
    z = zb()
    B.body(img, z, c, Em, 1.0, B.rot_z(t * 0.3 + 2.4) @ B.rot_x(math.radians(23.4)), 'earth_day_2k', s, gain=1.6, amb=0.01, atm=(0.35, 0.6, 1.0), atm_k=1.2)
    B.body(img, z, c, Mo, 0.45, B.rot_z(-1.2), 'moon_2k', s, gain=1.5, amb=0.003)
    # the pulse from the Moon to the Earth: 57.9 → 59.2 (1.3 s)
    u = (t - 57.9) / 1.3
    lab = {'shot': 'moon', 'u': u}
    A = Mo + nrm(Em - Mo) * 0.3; Bp = Em + nrm(Mo - Em) * 1.05
    if 0 <= u <= 1.25:
        photon(img, c, A, Bp, min(1.0, u), t, size=1.2, alpha=1 - ramp(u, 1.0, 1.25), packet=0.3, seed=3)
        if u >= 1.0:   # the flash as it arrives
            x_, y_, _ = proj1(c, Bp); glow_dot(img, x_, y_, 10.0, (1.0, 0.92, 0.75), gain=1.2 * (1 - ramp(u, 1.0, 1.25)), halo=3.0)
    x, y, _ = proj1(c, Mo); lab['moon'] = [x, y]
    x, y, _ = proj1(c, Em); lab['earth'] = [x, y]
    return post(img, 1.0, bloom_k=0.55, sat_k=1.1), lab

# ---------------------------------------------------------------- MARS: 3–22 min
T_MA0, T_MA1 = 60.2, 67.0
def shot_mars(t):
    k = (t - T_MA0) / (T_MA1 - T_MA0)
    s = nrm(np.array([-1.0, -0.35, 0.3]))
    c = cam(np.array([lerp(-1.2, 0.2, ease(k)), lerp(-3.6, -3.2, k), lerp(0.9, 0.6, k)]), np.array([0.6, 0.0, 0.25]), [0, 0, 1.0], 50)
    img = np.zeros((H, W, 3), np.float32)
    starsky(img, c, GAL, 0.6, stars=1.0, band=0.3)
    z = zb()
    B.body(img, z, c, np.zeros(3), 1.0, B.rot_z(t * 0.05 + 3.6) @ B.rot_x(math.radians(25.2)), 'mars_2k', s, gain=1.7, amb=0.004,
           atm=(1.0, 0.55, 0.4), atm_k=0.5)
    # the Earth: a blue dot far away, up right; the signal running to it (dashed, moving dashes)
    Ed = np.array([30.0, 8.0, 40.0])
    xe, ye, _ = proj1(c, Ed); glow_dot(img, xe, ye, 4.0, (0.55, 0.8, 1.0), gain=3.0, halo=3.0)
    site = nrm(np.array([0.55, -0.6, 0.58]))
    a = ramp(t, 61.0, 61.8)
    for q in range(10):
        u0 = ((t * 0.35 + q / 10) % 1.0)
        seg = proj_many(c, np.array([site * 1.01 + (Ed - site) * v for v in np.linspace(u0, min(1.0, u0 + 0.04), 6)]))
        glow_lines(img, seg, (1.0, 0.9, 0.65), w=2.2, gain=1.3 * a, halo=1.0)
    xs, ys, _ = proj1(c, site * 1.01)
    glow_dot(img, xs, ys, 3.0, (1.0, 0.95, 0.8), gain=2.5 * a, halo=3.0)
    return post(img, 1.0, bloom_k=0.5, sat_k=1.12), {'shot': 'mars', 'earth': [xe, ye], 'site': [xs, ys]}

# ---------------------------------------------------------------- VOYAGER: one light-day
T_V0, T_V1 = 66.8, 74.9
def voyager_parts():
    """Voyager 1 in metres, dish facing -x (towards the Sun/Earth): (kind, points)"""
    parts = []
    # the dish: a shallow paraboloid, 3.66 m across, as a ring of points + the rim
    parts.append(('dish', [(-0.9 + 0.12 * (r / 1.83) ** 2, r * math.cos(a), r * math.sin(a)) for r in (1.83,) for a in np.linspace(0, 2 * math.pi, 64)]))
    # the bus: a decagon 1.8 m across, 0.5 m tall, behind the dish
    parts.append(('bus', [(-0.2 + d, 0.9 * math.cos(a), 0.9 * math.sin(a)) for d in (0.0, 0.5) for a in np.linspace(0, 2 * math.pi, 11)]))
    # the magnetometer boom (13 m), the RTG boom (3 RTGs), the science boom
    parts.append(('line', [(0.2, 0.0, -0.3), (0.6, 0.0, -13.0)]))
    parts.append(('line', [(0.2, -0.4, 0.4), (0.4, -3.2, 2.2)]))
    parts.append(('line', [(0.2, 0.5, 0.2), (0.5, 2.6, -1.2)]))
    parts.append(('rtg', [(0.4 - 0.0, -2.0 - 0.45 * q, 1.4 + 0.3 * q) for q in range(3)]))
    parts.append(('box', [(0.5, 2.6, -1.2)]))
    return parts

def shot_voyager(t):
    k = (t - T_V0) / (T_V1 - T_V0)
    sundir = np.array([-1.0, 0.02, 0.05])
    c = cam(np.array([lerp(7.0, 9.5, ease(k)), lerp(-8.5, -11.0, ease(k)), lerp(3.5, 4.5, k)]), np.array([-1.5, 0.0, -2.0]), [0, 0, 1.0], 48)
    img = np.zeros((H, W, 3), np.float32)
    starsky(img, c, rot_axis([0.9, 0.1, 0.4], 0.8) @ GAL, 0.8, stars=1.2, band=0.4)
    # the Sun: just the brightest star now, far behind the dish
    xs, ys, _ = proj1(c, sundir * 1e6)
    glow_dot(img, xs, ys, 3.0, (1.0, 0.9, 0.75), gain=4.0, halo=3.0)
    # the probe, drawn as shaded shapes
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    light = (230, 230, 225)
    for kind, pts in voyager_parts():
        P = np.array(pts, float)
        scr = proj_many(c, P)
        if kind == 'dish':
            d.polygon([tuple(p) for p in scr], fill=(200, 200, 205, 255), outline=(250, 250, 250, 255))
            cen = proj1(c, np.array([-0.85, 0, 0])); d.ellipse((cen[0] - 6, cen[1] - 6, cen[0] + 6, cen[1] + 6), fill=(120, 120, 125, 255))
        elif kind == 'bus':
            d.polygon([tuple(p) for p in scr[11:]], fill=(70, 66, 60, 255)); d.polygon([tuple(p) for p in scr[:11]], fill=(110, 100, 80, 255))
        elif kind == 'line':
            d.line([tuple(p) for p in scr], fill=(150, 150, 150, 255), width=3)
        elif kind == 'rtg':
            for p in scr: d.ellipse((p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9), fill=(60, 60, 62, 255), outline=(140, 140, 140, 255))
        elif kind == 'box':
            p = scr[0]; d.rectangle((p[0] - 12, p[1] - 9, p[0] + 12, p[1] + 9), fill=(90, 90, 95, 255))
    a = np.asarray(lay, np.float32) / 255.0
    img = img * (1 - a[..., 3:4]) + (a[..., :3] ** 2.2) * a[..., 3:4] * 0.9
    # the signal: rings leaving the dish towards the Sun
    ga = ramp(t, 67.5, 68.3)
    for q in range(6):
        u = ((t * 0.5 + q / 6) % 1.0)
        Pc = np.array([-1.0, 0, 0]) + sundir * u * 14.0
        ring = np.array([Pc + 1.9 * np.array([0, math.cos(a_), math.sin(a_)]) * (1 + u * 0.4) for a_ in np.linspace(0, 2 * math.pi, 49)])
        glow_lines(img, proj_many(c, ring), (1.0, 0.85, 0.55), w=1.6, gain=0.8 * ga * (1 - u), halo=0.8)
    return post(img, 1.0, bloom_k=0.5), {'shot': 'voyager', 'sun': [xs, ys]}

# ---------------------------------------------------------------- STARS: the real sky, Orion, Betelgeuse
_SC = {}
def catalog():
    if 'v' not in _SC:
        d = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'stars.6.json')))
        v = []; m = []; bv = []
        for f_ in d['features']:
            ra, de = f_['geometry']['coordinates']
            ra = math.radians(ra); de = math.radians(de)
            v.append([math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)])
            m.append(f_['properties']['mag'])
            try: bv.append(float(f_['properties'].get('bv') or 0.6))
            except Exception: bv.append(0.6)
        _SC['v'] = np.array(v); _SC['m'] = np.array(m); _SC['bv'] = np.array(bv)
    return _SC['v'], _SC['m'], _SC['bv']

def bv_rgb(bv):
    bv = np.clip(bv, -0.3, 2.0)
    r = np.clip(0.75 + 0.35 * bv, 0.6, 1.0); g = np.clip(0.85 - 0.05 * bv, 0.6, 0.95); b = np.clip(1.15 - 0.45 * bv, 0.35, 1.0)
    return np.stack([r, g, b], 1)

def draw_catalog(img, c, gain=1.0, size=1.0):
    v, m, bv = catalog()
    o, f, r, u, k = c
    z = v @ f; ok = z > 0.05
    x = W / 2 + k * (v[ok] @ r) / z[ok]; y = H / 2 - k * (v[ok] @ u) / z[ok]
    mm = m[ok]; col = bv_rgb(bv[ok])
    lum = 10 ** (-0.4 * (mm - 2.2)) * gain
    sel = (x > -20) & (x < W + 20) & (y > -20) & (y < H + 20)
    for xi, yi, li, ci in zip(x[sel], y[sel], lum[sel], col[sel]):
        rr = size * (1.2 + 1.1 * min(4.0, li) ** 0.5)
        glow_dot(img, xi, yi, max(1.1, rr * 0.7), ci, gain=min(li, 8.0) * 1.5 + 0.25, halo=2.4)

BETEL = np.array([math.cos(math.radians(7.407)) * math.cos(math.radians(88.79)), math.cos(math.radians(7.407)) * math.sin(math.radians(88.79)), math.sin(math.radians(7.407))])
ORION_C = nrm(np.array([math.cos(math.radians(-1.0)) * math.cos(math.radians(83.8)), math.cos(math.radians(-1.0)) * math.sin(math.radians(83.8)), math.sin(math.radians(-1.0))]))
T_S0, T_S1 = 74.5, 85.7
def shot_stars(t):
    k = (t - T_S0) / (T_S1 - T_S0)
    # turn to Orion, then fly at Betelgeuse: the star grows into a red supergiant
    look = slerp(nrm(ORION_C + np.array([0.3, -0.5, 0.2])), ORION_C, ease(min(1.0, (t - T_S0) / 3.0)))
    look = slerp(look, BETEL, ease(min(1.0, max(0.0, (t - 77.6) / 2.2))))
    fov = math.exp(lerp(math.log(46.0), math.log(46.0), 0))
    c = cam_dir(np.zeros(3), look, [0, 0, 1.0], fov)
    img = np.zeros((H, W, 3), np.float32)
    starsky(img, c, GAL, 0.5, stars=0.0, band=0.35)
    fade_c = 1 - ramp(t, 80.2, 81.6)
    draw_catalog(img, c, gain=1.0 * fade_c + 0.0001)
    lab = {'shot': 'stars'}
    # Orion's lines
    if fade_c > 0:
        pts = [(88.79, 7.41), (81.28, 6.35), (83.0, -0.30), (84.05, -1.20), (85.19, -1.94), (86.94, -9.67), (78.63, -8.20)]
        def V(ra, de):
            ra = math.radians(ra); de = math.radians(de); return np.array([math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)])
        P = [V(*p) for p in pts]
        segs = [(0, 1), (0, 4), (1, 2), (4, 5), (2, 6), (2, 3), (3, 4)]
        al = ramp(t, 75.6, 76.6) * fade_c
        for a_, b_ in segs:
            glow_lines(img, proj_many(c, np.array([P[a_], P[b_]])), (0.6, 0.75, 1.0), w=1.4, gain=0.35 * al, halo=0.5)
        x, y, z_ = proj1(c, BETEL); lab['betel'] = [x, y]
    # Betelgeuse up close: a red supergiant (the Sun's surface code, reddened, big cells)
    g = ramp(t, 80.0, 81.8)
    if g > 0:
        dd = math.exp(lerp(math.log(9.0), math.log(2.6), ease(min(1.0, (t - 80.0) / 5.5))))
        o = -BETEL * dd
        c2 = cam(o, np.zeros(3), [0, 0, 1.0], 46)
        im2 = betel_img(c2, t) * 0.55 / 1.0
        img = img * (1 - g) + im2 * g
        lab['giant'] = g
    return post(img, 1.0, bloom_k=0.35, sat_k=1.15, thr=1.6), lab

# ---------------------------------------------------------------- M31: the Andromeda galaxy
T_A0, T_A1 = 85.3, 94.9
_M31 = {}
def shot_m31(t):
    """the real Andromeda: the photo by Lviatour (CC BY-SA 4.0, Wikimedia Commons; scenes/big_bang/assets/andromeda.jpg),
    turned so the disc runs steeply across the tall frame, a slow push in and turn"""
    if 'im' not in _M31:
        _M31['im'] = Image.open(os.path.join(TOOLS, 'scenes', 'big_bang', 'assets', 'andromeda.jpg')).convert('RGB')
    im = _M31['im']
    k = ease((t - T_A0) / (T_A1 - T_A0))
    w = lerp(1250.0, 1100.0, k); h = w * H / W
    ph = math.radians(lerp(-38.0, -34.0, k))
    cx, cy = 1880.0, 1262.0
    ca, sa = math.cos(ph), math.sin(ph)
    # output (x, y) -> source: centre + u * (cos, -sin) + v * (sin, cos)   (the frame turned by ph)
    sx = w / W; sy = h / H
    a_ = ca * sx; b_ = sa * sy; c_ = cx - a_ * W / 2 - b_ * H / 2
    d_ = -sa * sx; e_ = ca * sy; f_ = cy - d_ * W / 2 - e_ * H / 2
    out = im.transform((W, H), Image.AFFINE, (a_, b_, c_, d_, e_, f_), resample=Image.BICUBIC)
    a = np.asarray(out, np.float32) / 255.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.22 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2
    return np.clip(a * v[..., None], 0, 1), {'shot': 'm31'}

# ---------------------------------------------------------------- NIGHT: the sky over the reservoir
T_N0 = 94.5
def shot_night(t):
    import land as LD, town as TN
    if 'town' not in _ST:
        tt, tid, m = TN.load(); _ST['town'] = (tt, tid, (m['az0'], m['el1'], m['res']))
    tt, tid, meta = _ST['town']
    k = (t - T_N0) / (DUR - T_N0)
    camg = (lerp(205.0, 214.0, ease(k)), lerp(23.0, 21.0, ease(k)), 56.0)
    img, ex = LD.render(camg, -32.0, 20.0, t, town=tt, tid=tid, town_meta=meta, clouds_cov=(0.0, 0.0), wind_t=t,
                        snow=0.5, ripple=0.01, lights_on=0.75, lamp_k=0.14, reeds=1.0, skym=True)
    sky_mask = ex['skym']
    # the stars and the Milky Way over the sky part
    yaw, pitch = math.radians(camg[0]), math.radians(camg[1])
    f = np.array([math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)])
    c = cam_dir(np.zeros(3), f, [0, 0, 1.0], camg[2])
    st = np.zeros((H, W, 3), np.float32)
    starsky(st, c, rot_axis([0.5, 0.2, 1.0], 1.1), 1.0, stars=3.2, band=0.0)
    band = np.zeros((H, W, 3), np.float32)
    starsky(band, c, rot_axis([0.5, 0.2, 1.0], 1.1), 1.0, stars=0.0, band=0.6)
    # the Milky Way with a deep black point (no milky veil): only its bright structure stays, a little warmer in the core
    lumb = band.mean(axis=2, keepdims=True)
    floor = np.percentile(lumb, 68)
    band = np.clip(band - floor, 0, None) * 0.4 * np.array([1.05, 1.0, 1.1], np.float32)
    # a faint town glow along the horizon (it separates the dark shore from the sky)
    yy = np.arange(H, dtype=np.float32)[:, None]
    hz_y = H / 2 + c[4] * math.tan(math.radians(camg[1]))
    glow = np.exp(-np.clip(hz_y - yy, 0, None) / 160.0)[..., None] * np.array([0.06, 0.035, 0.02], np.float32)
    img = img * 2.5 + (st + band + glow) * sky_mask[..., None]
    return post(img, 1.0, bloom_k=0.6, sat_k=1.05), {'shot': 'night'}

# ---------------------------------------------------------------- the timeline
SHOTS = [(0.0, 13.9, shot_sun), (13.6, 31.2, shot_wave), (30.9, 36.4, shot_earth), (36.1, 57.0, shot_jupiter),
         (56.7, 60.5, shot_moon), (60.2, 67.0, shot_mars), (66.8, 74.9, shot_voyager), (74.5, 85.7, shot_stars),
         (85.3, 94.9, shot_m31), (94.5, DUR + 1, shot_night)]

def frame(t):
    act = [(a, b, f) for a, b, f in SHOTS if a <= t <= b]
    out = None; lab = {}
    for a, b, f in act:
        im, lb = f(t)
        if out is None: out = im; lab = lb
        else:
            prev_end = max(bb for aa, bb, ff in act if ff is not f and aa < a)
            kk = sm((t - a) / max(1e-3, prev_end - a))
            out = out * (1 - kk) + im * kk
            if kk > 0.5: lab = lb
    if out is None: out = np.zeros((H, W, 3), np.float32)
    return Image.fromarray(to_u8(out)), lab

def job(i):
    p = os.path.join(OUT, f'f_{i:05d}.jpg')
    if os.path.exists(p): return i, None
    im, lab = frame(i / FPS)
    im.save(p + '.tmp.jpg', quality=94); os.replace(p + '.tmp.jpg', p)
    return i, lab

def jsonable(d):
    out = {}
    for k_, v in d.items():
        if isinstance(v, (list, tuple, np.ndarray)): out[k_] = [float(x) for x in v]
        elif isinstance(v, (int, float, np.floating)): out[k_] = float(v)
        else: out[k_] = v
    return out

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'cams':
        cams_json(); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        sp = os.environ.get('STILL_DIR', '/tmp')
        for a in sys.argv[2:]:
            im, lab = frame(float(a)); im.save(os.path.join(sp, f'st_{a}.jpg'), quality=90); print(a, jsonable(lab), flush=True)
        sys.exit()
    n = int(DUR * FPS)
    todo = [int(a) for a in sys.argv[2:]] if len(sys.argv) > 2 else [i for i in range(n) if not os.path.exists(os.path.join(OUT, f'f_{i:05d}.jpg'))]
    LP = os.path.join(WORK, 'labels.json')
    labs = json.load(open(LP)) if os.path.exists(LP) else {}
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 2) as pool:
        for cnt, (i, lab) in enumerate(pool.imap_unordered(job, todo, chunksize=1)):
            if lab is not None: labs[str(i)] = jsonable(lab)
            if cnt % 30 == 0:
                print('frame', cnt, '/', len(todo), flush=True)
                json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w'))
    print('frames done', n)

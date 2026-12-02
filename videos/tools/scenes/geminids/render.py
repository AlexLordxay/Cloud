# «Гемініди» — every frame (1080x1920, 30 fps). Shots (video seconds = the voice's own time; cuts sit in its pauses):
#   A HOOK    0–7.3     the frozen Carpathian lake at 22:30, 13 Dec: meteors over the mountains, mirrored in the ice
#   B RADIANT 7.25–12.65 looking up at 00:30: Gemini, the radiant, the meteors fanning out of it
#   C COMET   12.65–16.1 «not a comet»: an icy comet with its tails (the usual parent of a meteor shower)
#   D ROCK    16.0–21.4  Phaethon: a 5.8-km rock (top-shaped), lit by the Sun
#   E ORBIT   21.35–27.6 its orbit: in to 0.14 AU, inside Mercury's (to scale)
#   F HOT     27.5–30.1  at perihelion: the rock glows (~750 °C), its cracks open, grit flies off
#   G RIVER   30.0–37.8  the dust river along the whole orbit; the Earth crossing it in mid-December
#   H AIR     37.75–48.05 from orbit over the night side: grains burning ~100 km up at 35 km/s (airglow, city lights)
#   I SODIUM  48.0–56.1  Phaethon today: no dust, only a faint sodium tail — a mystery
#   J PROBE   56.05–58.95 the Japanese probe DESTINY+ (JAXA) by the rock
#   K MOON    58.9–64.75 19:00: the thin Moon low in the south-west over the mountains, the hut's window
#   L SHOW    64.7–75.75 a time-lapse to after midnight: Gemini high up, meteors from the radiant (trails traced back)
#   M EYES    75.7–81.25 the eyes getting used to the dark: the stars come out over 20 minutes
#   N END     81.2–89    the lake, a last burst of meteors; the question; the end card
#   python3 render.py [workers] [frame …]  |  python3 render.py still t1 t2 …
import math, os, sys, json
import numpy as np
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'apophis'))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'winter_sun'))
sys.path.insert(0, HERE)
import common as CM
from common import sm, ramp, lerp, nrm, ease, ll, cam, cam_dir, project, rot_axis, to_u8, W, H, FPS
from fx import glow_lines, glow_dot, proj_many, post
import sky as SK

WORK = os.path.join(TOOLS, 'work', 'geminids'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']
GAL = rot_axis([0.3, 1.0, 0.2], 2.2)

def proj1(c, X):
    x, y, z = project(c, np.asarray(X, float)[None])
    return float(x[0]), float(y[0]), float(z[0])

def bstars(img, c, gain=1.0):
    CM.sky(img, c, GAL, gain, stars=1.0, band=0.0)

def grade_ground(img, expo):
    """tone the ground scenes (they are lit by starlight: very dark linear values)"""
    return SK.tonemap(img, expo=expo, sat=1.05)

# ---------------------------------------------------------------- the meteor sets (story clock = video seconds)
# meteors that cross each frame (generated for the camera of the plate), not spread over the whole sky
MET_A = SK.make_meteors_view(55, -1.0, 7.4, 1, 'lake', 22.5, bright=1.3, ytop=380.0, ybot=0.37)
MET_B = SK.make_meteors_view(40, 7.0, 12.7, 2, 'high', 24.5, bright=1.2, ybot=0.80)
MET_L = SK.make_meteors_view(90, 64.5, 75.9, 3, 'high', 24.0, bright=1.2, ybot=0.80)
MET_M = SK.make_meteors_view(12, 75.6, 81.3, 4, 'lake', 23.0, bright=1.0, ytop=380.0, ybot=0.37)
MET_N = SK.make_meteors_view(50, 80.8, 89.5, 5, 'lake', 23.2, bright=1.3, ytop=380.0, ybot=0.37)
# a bright fireball already crossing the first frame: below the title, heading down to the left over the mountains
_fb = SK.Meteor(); _fb.t = -0.35; _fb.L = math.radians(30); _fb.dur = 1.6
_fb.d0, _fb.pa = SK.find_meteor('lake', 22.5, 0.35 / 1.6, (720.0, 560.0), (-1.0, 0.8), _fb.L, ytop=400.0)
_fb.I = 10 ** (-0.4 * (-4.5 - 1.0)); _fb.col = (0.85, 1.0, 0.88); _fb.train = True
MET_A.append(_fb)

def ground_shot(name, hour, t, mets, expo=1.9, zoom=1.0, **kw):
    img, camg = SK.scene(name, hour, t, mets, **kw)
    if zoom != 1.0:
        import cv2
        s = zoom; Mx = np.array([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]], np.float32)
        img = cv2.warpAffine(img, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return img, camg

def finish(img, expo):
    y = grade_ground(img, expo)
    return np.clip(y, 0, 1)

# ---------------------------------------------------------------- A HOOK
def shot_hook(t):
    img, (M, fw, rt, up, fov) = ground_shot('lake', 22.5 + t * 0.01, t, MET_A, zoom=1.0 + 0.05 * ease(t / 7.3), win=0.0)
    return finish(img, 2.4), {'shot': 'hook'}

# ---------------------------------------------------------------- B RADIANT
def radiant_lab(M, fw, rt, up, fov, lab):
    E = SK.to_enu(M, SK.RADIANT)
    x, y, ok = SK.proj(E[None], fw, rt, up, fov)
    lab['radiant'] = [float(x[0]), float(y[0])]

def gemini_lines(img, M, fw, rt, up, fov, a):
    if a <= 0: return
    for seg in SK.LINES.get('Gem', []):
        V = np.array(seg) @ M.T
        x, y, ok = SK.proj(V, fw, rt, up, fov)
        pts = np.stack([x, y], 1); pts[~ok] = np.nan
        glow_lines(img, pts, (0.55, 0.70, 1.0), w=1.6, gain=0.012 * a, halo=0.8)

def shot_radiant(t):
    k = (t - 7.25) / 5.4
    img, (M, fw, rt, up, fov) = ground_shot('high', 24.5 + 0.08 * k, t, MET_B, win=0.0, zoom=1.0 + 0.04 * k, back=0.0)
    gemini_lines(img, M, fw, rt, up, fov, ramp(t, 8.0, 9.0))
    lab = {'shot': 'radiant'}; radiant_lab(M, fw, rt, up, fov, lab)
    return finish(img, 2.1), lab


# ================================================================ space
import phaethon as PH
import earth2 as E2
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine'))
import sunk
SPOTS = np.array([list(ll(a_, b_)) + [ru, rp, sd] for a_, b_, ru, rp, sd in
                  [(14.0, 20.0, 0.012, 0.03, 1.0), (-9.0, -35.0, 0.009, 0.022, 3.0), (18.0, 120.0, 0.006, 0.014, 6.0)]])
UNIT_KM = 0.016                                  # one Phaethon-model unit (radius ~170) ≈ 16 m: 5.8 km across
RSUN_KM = 695700.0
def sun_disc(img, c_u, sun_dir, dist_rsun, gain=2.4, t=0.0):
    """the Sun seen from a camera near the rock: the Sun at dist_rsun solar radii along sun_dir"""
    o, f, r, u, k = c_u
    oc = -np.asarray(sun_dir, float) * dist_rsun        # the camera relative to the Sun, in solar radii
    sunk.k_sun(img, oc[0], oc[1], oc[2], f[0], f[1], f[2], r[0], r[1], r[2], u[0], u[1], u[2], k, np.eye(3), SPOTS,
               t * 0.3, gain, 0.45, 0.0, 0.0, 1.0, 1.0, 0.97, 0.90, 1.0, 0.88, 0.70)

def spin_p(t):
    return PH.rot(0.3 + 0.10 * t, 0.5, 0.2 + 0.03 * t)        # Phaethon turns in 3.6 h; sped up

# ---------------------------------------------------------------- C COMET (not this one)
# a procedural comet (per pixel): the green coma, the broad curved dust tail with striae, the straight blue ion tail
# with streaming filaments. Screen frame: the Sun off frame to the upper right, the tails pointing down-left.
_NZ = {}
def noise_tex(seed=5, n=512):
    if seed not in _NZ:
        import cv2
        rng = np.random.default_rng(seed); acc = np.zeros((n, n), np.float32)
        for sc, amp in ((6, 1.0), (12, 0.6), (24, 0.4), (48, 0.25), (96, 0.15), (192, 0.08)):
            m = rng.random((sc, sc)).astype(np.float32); m = np.vstack([m, m[:1]]); m = np.hstack([m, m[:, :1]])
            acc += cv2.resize(m, (n + n // sc, n + n // sc), interpolation=cv2.INTER_CUBIC)[:n, :n] * amp
        acc -= acc.min(); acc /= acc.max(); _NZ[seed] = acc
    return _NZ[seed]

def tex(T, u, v):
    h, w = T.shape
    x = (u % 1.0) * w; y = (v % 1.0) * h
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    x0 %= w; y0 %= h; x1 = (x0 + 1) % w; y1 = (y0 + 1) % h
    return (T[y0, x0] * (1 - fx) + T[y0, x1] * fx) * (1 - fy) + (T[y1, x0] * (1 - fx) + T[y1, x1] * fx) * fy

_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
def shot_comet(t):
    k = (t - 12.6) / 3.5
    c = cam([0, 0, 0], [0, 1, 0], [0, 0, 1.0], 40.0)
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 0.8)
    nx, ny = lerp(800.0, 784.0, k), lerp(540.0, 552.0, k)
    zm = 1.0 + 0.10 * ease(k)
    dx = (_XX - nx) / zm; dy = (_YY - ny) / zm
    r = np.sqrt(dx * dx + dy * dy) + 1e-3
    N1 = noise_tex(5); N2 = noise_tex(7)
    # the dust tail: curved (lagging behind), broad, striated (rays fanning from the nucleus)
    ax = nrm([-0.56, 0.83]); px_ = np.array([ax[1], -ax[0]])
    s = dx * ax[0] + dy * ax[1]; w = dx * px_[0] + dy * px_[1]
    sp = np.maximum(s, 0.0)
    cen = 0.00020 * sp * sp + 0.06 * sp
    sig = 10.0 + 0.24 * sp
    th = (w - cen) / (sp + 25.0)
    stri = 0.45 + 0.9 * tex(N1, th * 1.6 + 0.3, sp / 5200.0 - t * 0.004) ** 1.6
    dust = np.exp(-((w - cen) / sig) ** 2) * np.exp(-sp / 1300.0) * (1 - np.exp(-sp / 50.0)) * (s > 0) * stri
    # the ion tail: straight away from the Sun (a few degrees off the dust), narrow, streaming filaments
    ai = nrm([-0.20, 0.98]); pi_ = np.array([ai[1], -ai[0]])
    si = dx * ai[0] + dy * ai[1]; wi = dx * pi_[0] + dy * pi_[1]
    sip = np.maximum(si, 0.0)
    sgi = 5.0 + 0.055 * sip
    kink = 18.0 * (tex(N2, sip / 2600.0 - t * 0.06, 0.37) - 0.5) * (sip / 600.0)
    fil = tex(N2, (wi - kink) / (sgi * 9.0) + 0.5, sip / 3800.0 - t * 0.07)
    ion = np.exp(-((wi - kink) / (sgi * 2.0)) ** 2) * (0.25 + 1.6 * fil ** 3) * np.exp(-sip / 1700.0) * (1 - np.exp(-sip / 35.0)) * (si > 0)
    # the coma: green-cyan (C2), brighter on the sunward side
    sun_side = np.clip(-(dx * ax[0] + dy * ax[1]) / (r + 1e-3), -1, 1)
    coma = 2.2 * np.exp(-r / 24.0) + 0.45 * np.exp(-r / 80.0) * (1 + 0.35 * sun_side) + 0.035 * np.exp(-r / 260.0)
    img += dust[..., None] * np.array([1.0, 0.88, 0.70], np.float32) * 0.55
    img += ion[..., None] * np.array([0.30, 0.58, 1.0], np.float32) * 0.60
    img += coma[..., None] * np.array([0.62, 1.0, 0.82], np.float32) * 0.55
    glow_dot(img, nx, ny, 2.2, (1.0, 1.0, 1.0), gain=4.0, halo=2.5)
    return post(img, 1.0, thr=1.0, bk=0.55, vig=0.25), {'shot': 'comet', 'nuc': [nx, ny], 'ion': [nx + ai[0] * 900 * zm, ny + ai[1] * 900 * zm], 'dust': [nx + (ax[0] * 700 + px_[0] * 140) * zm, ny + (ax[1] * 700 + px_[1] * 140) * zm]}

# ---------------------------------------------------------------- D ROCK: Phaethon
SUN_D = nrm([0.94, -0.14, 0.32])        # the Sun's direction (world): the phase ~90°, half lit, long shadows
def shot_rock(t):
    k = (t - 16.0) / 5.4
    o = np.array([0.0, -lerp(1050.0, 820.0, ease(k)), lerp(140.0, 90.0, k)]); o = rot_axis([0, 0, 1.0], lerp(-0.35, -0.15, k)) @ o
    c = cam(o, [0, 0, -10.0], [0, 0, 1.0], 40.0)
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 1.0)
    dep = np.full((H, W), 1e30)
    PH.rock(img, dep, c, spin_p(t), np.zeros(3), SUN_D, nrm(c[0]), sun_k=1.3, earth_k=0.05, ss=2, heat=0.0)
    x, y, z = proj1(c, np.zeros(3))
    return post(img, 1.0, thr=1.3, bk=0.4, grade=True), {'shot': 'rock', 'rock': [x, y, c[4] * 170.0 / z]}

# ---------------------------------------------------------------- E ORBIT / G RIVER: the orbits to scale (AU)
# Phaethon (JPL SBDB): a 1.2714 AU, e 0.8898, i 22.26°, Ω 265.2°, ω 322.2° → q 0.140 AU, Q 2.40 AU, 1.43 yr.
# The planets where they are on 14 Dec 2026 (PyEphem): Mercury 228.8°/0.452 AU, Venus 112.6°/0.719, the Earth 82.0°.
A_P, E_P, I_P, OM_P, W_P = 1.2714, 0.8898, math.radians(22.26), math.radians(265.2), math.radians(322.2)
def orb_xyz(nu, a=A_P, e=E_P, inc=I_P, om=OM_P, w=W_P):
    r = a * (1 - e * e) / (1 + e * np.cos(nu))
    u_ = nu + w
    x = r * (np.cos(om) * np.cos(u_) - np.sin(om) * np.sin(u_) * np.cos(inc))
    y = r * (np.sin(om) * np.cos(u_) + np.cos(om) * np.sin(u_) * np.cos(inc))
    z = r * np.sin(u_) * np.sin(inc)
    return np.stack([x, y, z], -1)
def kepler_nu(M, e=E_P):
    M = np.asarray(M, float); Ea = M.copy()
    for _ in range(40): Ea = Ea - (Ea - e * np.sin(Ea) - M) / (1 - e * np.cos(Ea))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
def nu_to_M(nu, e=E_P):
    Ea = 2 * math.atan(math.sqrt((1 - e) / (1 + e)) * math.tan(nu / 2)); return Ea - e * math.sin(Ea)
NUS = np.linspace(-math.pi, math.pi, 1441)
P_ORB = orb_xyz(NUS)
D2 = math.radians
PLANETS = [  # name, a, e, i, Ω, ω, (hlon, r) on 14 Dec 2026, colour
    ('mercury', 0.3871, 0.2056, D2(7.00), D2(48.33), D2(29.12), (228.8, 0.452), (0.80, 0.78, 0.75)),
    ('venus', 0.7233, 0.0068, D2(3.39), D2(76.68), D2(54.88), (112.6, 0.719), (1.0, 0.88, 0.62)),
    ('earth', 1.0000, 0.0167, 0.0, 0.0, D2(102.94), (82.0, 0.985), (0.42, 0.68, 1.0))]
PL_ORB = {nm: orb_xyz(NUS, a, e, i, om, w) for nm, a, e, i, om, w, _, _ in PLANETS}
PL_POS = {nm: np.array([r * math.cos(D2(L)), r * math.sin(D2(L)), 0.0]) for nm, a, e, i, om, w, (L, r), _ in PLANETS}
EARTH_L = D2(82.0)
NU_X = -math.acos((A_P * (1 - E_P ** 2) - 1.0) / E_P)        # inbound, where the orbit is 1 AU from the Sun
M_X = nu_to_M(NU_X)
_rd = np.random.default_rng(9)
def _dust(n, Mc, Ms):
    M = Mc + (_rd.random(n) * 2 * math.pi - math.pi if Ms is None else _rd.normal(0, Ms, n))
    de = _rd.normal(0, 0.004, n); e = E_P + de
    nu = kepler_nu(M, e)
    return orb_xyz(nu, A_P + _rd.normal(0, 0.025, n), e, I_P + _rd.normal(0, 0.006, n), OM_P + _rd.normal(0, 0.004, n), W_P + _rd.normal(0, 0.010, n))
DUST_ALL = _dust(60000, 0.0, None); DUST_ALL_PH = _rd.random(60000)
DUST_LOC = _dust(420000, M_X, 0.035); DUST_LOC_PH = _rd.random(420000)
_XC = orb_xyz(np.array([NU_X]))[0]
DUST_LOC[:, 2] -= _XC[2] * np.exp(-np.sum((DUST_LOC[:, :2] - _XC[:2]) ** 2, 1) / 0.08)    # the stream's core through the Earth's orbit (MOID ~0.02 AU)
DUST_LOC[:, 2] += _rd.normal(0, 0.006, len(DUST_LOC))

def orbit_cam(t, t0, t1, d0, d1, el0, el1, az0, az1, tgt0=(0, 0, 0), tgt1=(0, 0, 0), fov=50.0):
    k = ease(min(1.0, max(0.0, (t - t0) / (t1 - t0))))
    d = d0 * (d1 / d0) ** k; el = math.radians(lerp(el0, el1, k)); az = math.radians(lerp(az0, az1, k))
    tg = np.array(tgt0) * (1 - k) + np.array(tgt1) * k
    o = tg + np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]) * d
    return cam(o, tg, [0, 0, 1.0], fov)

def splat(buf, xy, wts):
    ok = np.isfinite(xy[:, 0]) & (xy[:, 0] >= 0) & (xy[:, 0] < W - 1) & (xy[:, 1] >= 0) & (xy[:, 1] < H - 1)
    x = xy[ok, 0]; y = xy[ok, 1]; w_ = wts[ok]
    x0 = x.astype(np.int64); y0 = y.astype(np.int64); fx = x - x0; fy = y - y0
    for ddx, ddy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(buf, (y0 + ddy, x0 + ddx), w_ * ww)

def orbit_base(c, lab, planets=1.0, phaethon=1.0, sun_g=1.0):
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 0.8)
    x, y, z = proj1(c, np.zeros(3))
    glow_dot(img, x, y, 7.0, (1.0, 0.86, 0.6), gain=3.5 * sun_g, halo=6.0)
    lab['sun'] = [x, y]
    for nm, a, e, i, om, w, _, col in PLANETS:
        if planets <= 0: break
        glow_lines(img, proj_many(c, PL_ORB[nm]), col, w=1.3, gain=0.40 * planets, halo=0.6)
        X = PL_POS[nm]; px, py, pz = proj1(c, X)
        glow_dot(img, px, py, 3.2 if nm != 'mercury' else 2.6, col, gain=2.2 * planets, halo=3.0)
        lab[nm] = [px, py]
    if phaethon > 0:
        glow_lines(img, proj_many(c, P_ORB), (1.0, 0.62, 0.30), w=1.7, gain=0.70 * phaethon, halo=0.8)
    return img

def ph_M(t):
    # falling in from ~2 AU: the mean anomaly runs evenly (so it speeds up near the Sun, Kepler), then eases into the
    # perihelion at ~27.0 s (slow motion for the «750 °C»)
    x = (t - 21.6) / 4.7
    if x <= 0.85: f = x
    else:
        u_ = min(x - 0.85, 0.3); f = 0.85 + u_ - u_ * u_ / 0.6
    return -1.62 * (1.0 - f)

def ph_pos(t):
    return orb_xyz(kepler_nu(np.array([ph_M(t)])))[0]

def shot_orbit(t):
    lab = {'shot': 'orbit'}
    P = ph_pos(t); r_ = float(np.linalg.norm(P))
    P_s = 0.5 * (ph_pos(t - 0.25) + ph_pos(t + 0.25))
    kk = ramp(t, 21.35, 27.6)
    d = 1.15 + 1.55 * float(np.linalg.norm(P_s))
    el = math.radians(lerp(64.0, 50.0, kk)); az = math.radians(lerp(227.0, 212.0, kk))
    tg = P_s * 0.42
    o = tg + np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]) * d
    c = cam(o, tg, [0, 0, 1.0], 50.0)
    img = orbit_base(c, lab, planets=ramp(t, 21.35, 22.0), phaethon=ramp(t, 21.4, 22.2))
    tr = orb_xyz(kepler_nu(np.linspace(ph_M(t - 0.8), ph_M(t), 40)))
    hot = min(1.0, max(0.0, (0.6 - r_) / 0.42))
    col = (1.0, 0.82 - 0.42 * hot, 0.62 - 0.5 * hot)
    glow_lines(img, proj_many(c, tr), col, w=1.8, gain=0.8 + 1.6 * hot, halo=1.0)
    x, y, z = proj1(c, P)
    glow_dot(img, x, y, 3.2 + 2.5 * hot, col, gain=2.5 + 5.0 * hot, halo=3.5 + 2.5 * hot)
    lab['ph'] = [x, y]; lab['r'] = r_
    lab['peri'] = list(proj1(c, orb_xyz(np.array([0.0]))[0])[:2])
    return post(img, 1.0, thr=1.3, bk=0.45), lab

def shot_river(t):
    lab = {'shot': 'river'}
    EX = PL_POS['earth']
    X_ = orb_xyz(np.array([NU_X]))[0]
    XE = X_ * 0.5 + EX * 0.5; XE[2] = 0.0
    if t < 33.6: c = orbit_cam(t, 30.0, 33.6, 4.6, 3.9, 62.0, 58.0, 227.0, 216.0, (0.0, 0.0, 0.0), tuple(XE * 0.15))
    else: c = orbit_cam(t, 33.6, 37.5, 3.9, 0.17, 58.0, 13.0, 216.0, 150.0, tuple(XE * 0.15), tuple(XE))
    img = orbit_base(c, lab, planets=1.0, phaethon=(1.0 - 0.75 * ramp(t, 31.0, 33.5)) * (1.0 - ramp(t, 34.5, 36.0)))
    # the dust appears along the orbit (30.3–34.4), then the local stream thickens as we fly in
    grow = ramp(t, 30.3, 34.4)
    buf = np.zeros((H, W), np.float32)
    sel = DUST_ALL_PH < grow
    splat(buf, proj_many(c, DUST_ALL[sel]), np.full(sel.sum(), 1.0, np.float32))
    loc = ramp(t, 33.0, 35.5)
    if loc > 0:
        splat(buf, proj_many(c, DUST_LOC), np.full(len(DUST_LOC), 0.17 * loc, np.float32))
    import cv2
    tw = 0.8 + 0.2 * math.sin(t * 5)
    dens = buf * 0.22 + cv2.GaussianBlur(buf, (0, 0), 1.6) * 1.0 + cv2.GaussianBlur(buf, (0, 0), 7.0) * 3.0 + cv2.GaussianBlur(buf, (0, 0), 22.0) * 7.0
    img += np.minimum(dens, 6.0)[..., None] * np.array([1.0, 0.74, 0.46], np.float32) * 0.5 * tw
    # the Earth moving along its orbit into the stream (35.0 → 37.6)
    la = EARTH_L + lerp(-0.05, 0.0, ease(ramp(t, 34.6, 37.8)))
    EXt = 0.985 * np.array([math.cos(la), math.sin(la), 0.0])
    x, y, z = proj1(c, EXt)
    big = ramp(t, 34.0, 37.5)
    glow_dot(img, x, y, 3.5 + 7.0 * big, (0.45, 0.72, 1.0), gain=2.4, halo=3.0)
    lab['earth_now'] = [x, y]
    return post(img, 1.0, thr=1.3, bk=0.5), lab

# ---------------------------------------------------------------- F HOT: at perihelion, backlit
# 0.14 AU from the Sun (30 solar radii: the disc 3.8° wide). The Sun slides out from behind the rock's limb; the thin
# lit crescent, the cracks glowing dull red along the terminator, hot grit thrown off and lit from behind.
_rf = np.random.default_rng(31)
FRAG = np.c_[_rf.normal(size=(520, 3)), _rf.random(520), _rf.random(520)]
def hot_view(t):
    k = ramp(t, 27.5, 30.1)
    o = np.array([0.0, -lerp(840.0, 780.0, k), -30.0])
    c = cam(o, [lerp(-30.0, -10.0, k), 0, lerp(150.0, 135.0, k)], [0, 0, 1.0], 46.0)
    d0 = nrm(-o); dirw = nrm(c[2] * 0.55 + c[3] * 0.83)
    ang = math.radians(lerp(12.6, 15.2, ease(k)))
    return c, nrm(d0 * math.cos(ang) + dirw * math.sin(ang))

def shot_hot(t):
    c, sund = hot_view(t)
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 0.15)
    sun_disc(img, c, sund, 30.0, gain=2.6, t=t)
    xs, ys, zs = proj1(c, c[0] + sund * 1e5)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt((xx - xs) ** 2 + (yy - ys) ** 2)
    img += (np.exp(-rr / 240.0) * 0.14 + np.exp(-rr / 800.0) * 0.018)[..., None] * np.array([1.0, 0.80, 0.55], np.float32)
    dep = np.full((H, W), 1e30)
    PH.rock(img, dep, c, spin_p(t), np.zeros(3), sund, -sund, sun_k=1.8, earth_k=0.015, ss=2, heat=0.8 + 0.2 * ramp(t, 27.6, 28.4))
    # grit thrown off the hot day side: glowing, cooling, and lit from behind (forward scattering)
    for row in FRAG:
        n_ = nrm(row[:3]); s_, ph_ = row[3], row[4]
        if n_ @ sund < -0.1: continue
        st = (t - 27.7 - ph_ * 1.9)
        if st < 0: continue
        P = n_ * (180.0 + st * (30.0 + 70.0 * s_)) + sund * (-st * st * 6.0)
        x, y, z = proj1(c, P)
        if z <= 0 or not (0 <= x < W and 0 <= y < H) or dep[int(y), int(x)] < z: continue
        heat = math.exp(-st / 0.9)
        fwd = 0.4 + 2.0 * max(0.0, nrm(P - c[0]) @ sund) ** 6
        glow_dot(img, x, y, 0.7 + 1.0 * s_, (1.0, 0.42 + 0.45 * (1 - heat), 0.12 + 0.55 * (1 - heat)), gain=(0.5 + 1.4 * heat) * fwd, halo=2.0)
    x, y, z = proj1(c, np.zeros(3))
    return post(img, 1.0, thr=1.1, bk=0.6, grade=True), {'shot': 'hot', 'rock': [x, y], 'sun': [xs, ys]}

# ---------------------------------------------------------------- H AIR: from orbit over the night side
# 420 km above the Black Sea at 21:00 UTC (23:00 in Ukraine): the radiant ~45° up in the east, so the grains come in
# slanting. Each grain lights up at 105–120 km and burns out at 75–95 km (IMO: the Geminids end low, they are dense).
# Brightness: a steep power law (mostly faint, a few bright ones with a lingering green trace).
RE = 6371.0
UTC_AIR = 21.0
SUN_N = nrm(ll(-23.2, -(UTC_AIR - 12.0) * 15.0 - 1.2))
def gem_dir_ecef(utc_h):
    # the Geminid radiant (RA 112.3°, Dec +32.6°) as a direction in the Earth-fixed frame; 14 Dec 2026 0h UT = JD 2461388.5
    jd = 2461387.5 + utc_h / 24.0                  # 13 Dec, utc_h hours
    T = jd - 2451545.0
    gmst = math.radians((280.46061837 + 360.98564736629 * T) % 360)
    ra, de = math.radians(112.3) - gmst, math.radians(32.6)
    return np.array([math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)])
RAD_E = gem_dir_ecef(UTC_AIR)
_ra_ = np.random.default_rng(41)
AIRM = []
for i in range(190):
    lat = 48.6 + _ra_.normal() * 2.4; lon = 32.5 + _ra_.normal() * 3.4
    AIRM.append((ll(lat, lon), 37.9 + _ra_.random() * 9.9, 0.3 + 0.5 * _ra_.random(), _ra_.random() ** 3.2, _ra_.random(), 0,
                 105.0 + 15.0 * _ra_.random(), 76.0 + 18.0 * _ra_.random()))
# two bright ones in the middle of the frame, for the labels (35 km/s · ~100 km up)
AIRM.append((ll(49.7, 31.6), 42.3, 1.6, 1.0, 0.3, 1, 118.0, 80.0)); AIRM.append((ll(50.5, 33.8), 45.0, 1.8, 1.0, 0.3, 2, 120.0, 82.0))

def shot_air(t):
    k = (t - 37.75) / 10.3
    base = ll(43.0, 30.0); east = nrm(np.cross([0, 0, 1.0], base)); north = np.cross(base, east)
    o = base * (RE + 420.0) + east * lerp(-60.0, 60.0, k)
    look = nrm(north * 0.84 + east * 0.22 - base * lerp(0.52, 0.46, k))
    c = cam_dir(o, look, base, 52.0)
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 0.8)
    E2.earth(img, c, SUN_N, cloud_k=0.55, night_k=2.6, rim_k=0.22, airglow=0.05)
    lab = {'shot': 'air'}
    v = -RAD_E
    for P0, t0, dur, br, col, tag, htop, hbot in AIRM:
        age = t - t0
        if age < 0 or age > dur + 1.2: continue
        top = P0 * (RE + htop)
        pts = []
        for s_ in np.linspace(0, 160.0, 64):
            X = top + v * s_
            if np.linalg.norm(X) - RE < hbot: break
            pts.append(X)
        if len(pts) < 4: continue
        pts = np.array(pts)
        kk = min(1.0, age / dur)
        n = max(2, int(kk * len(pts)))
        xy = proj_many(c, pts[:n])
        fade = 1.0 if age < dur else math.exp(-(age - dur) / 0.18)
        g = (0.25 + 2.4 * br) * fade
        cc = (0.78, 1.0, 0.82) if col < 0.6 else (1.0, 0.93, 0.78)
        # a tapered streak: bright at the head, fading back along the path
        for a_, b_, gg in ((n - 16, n - 10, 0.12), (n - 10, n - 5, 0.35), (n - 5, n, 1.0)):
            seg = xy[max(0, a_):max(0, b_) + 1]
            if len(seg) >= 2: glow_lines(img, seg, cc, w=0.9, gain=g * gg, halo=0.55)
        if br > 0.35:
            tr = math.exp(-max(0.0, age - dur) / 0.9) if age > dur * 0.5 else 1.0
            glow_lines(img, xy, (0.45, 0.95, 0.55), w=0.8, gain=0.10 * br * tr, halo=0.7)
        if age < dur and np.all(np.isfinite(xy[-1])):
            glow_dot(img, xy[-1][0], xy[-1][1], 1.2 + 0.8 * br, (1.0, 1.0, 0.95), gain=0.8 + 2.6 * br, halo=2.2)
        if tag and age < dur + 0.6 and np.all(np.isfinite(xy[-1])):
            lab['feat%d' % tag] = [float(xy[-1][0]), float(xy[-1][1])]
    return post(img, 1.0, thr=1.0, bk=0.55, grade=True), lab

# ---------------------------------------------------------------- I SODIUM / J PROBE
# Phaethon today (SOHO, Zhang et al. 2023): near the Sun its tail is sodium vapour, not dust — a faint orange-yellow
# streak (the sodium D line) straight away from the Sun. The rock upper right, lit from behind-right; the tail across.
SUN_NA = nrm([0.75, 0.35, 0.55])
def shot_sodium(t):
    k = (t - 48.0) / 8.1
    o = np.array([lerp(0.0, 120.0, k), 0.0, lerp(0.0, 40.0, k)])
    R0 = np.array([330.0, lerp(3900.0, 3500.0, ease(k)), 600.0])
    c = cam_dir(o, nrm(R0 - o + np.array([-330.0, 0.0, -600.0])), [0, 0, 1.0], 42.0)
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 0.8)
    # the Sun's glare from beyond the upper right corner
    xs, ys, _ = proj1(c, o + SUN_NA * 1e6)
    rr = np.sqrt((_XX - xs) ** 2 + (_YY - ys) ** 2)
    img += (np.exp(-rr / 500.0) * 0.20 + np.exp(-rr / 1400.0) * 0.03)[..., None] * np.array([1.0, 0.85, 0.65], np.float32)
    xr, yr, zr = proj1(c, R0)
    xt, yt, _ = proj1(c, R0 - SUN_NA * 3000.0)
    ax = nrm([xt - xr, yt - yr]); px_ = np.array([ax[1], -ax[0]])
    dx = _XX - xr; dy = _YY - yr
    s = dx * ax[0] + dy * ax[1]; w = dx * px_[0] + dy * px_[1]
    sp = np.maximum(s, 0.0)
    sig = 4.0 + 0.028 * sp
    N2 = noise_tex(7)
    fil = tex(N2, w / (sig * 8.0) + 0.5, sp / 4200.0 - t * 0.05)
    na = np.exp(-(w / (sig * 1.6)) ** 2) * (0.35 + 1.2 * fil ** 3) * np.exp(-sp / 1100.0) * (1 - np.exp(-sp / 140.0)) * (s > 0)
    img += na[..., None] * np.array([1.0, 0.62, 0.14], np.float32) * 0.13 * ramp(t, 49.3, 51.0)
    dep = np.full((H, W), 1e30)
    PH.rock(img, dep, c, spin_p(t), R0, SUN_NA, -SUN_NA, sun_k=1.4, earth_k=0.02, ss=2, heat=0.2)
    return post(img, 1.0, thr=1.2, bk=0.5, grade=True), {'shot': 'sodium', 'rock': [xr, yr, c[4] * 180.0 / zr],
            'tail': [xr + ax[0] * 520, yr + ax[1] * 520]}

# J: DESTINY+ (JAXA; launch planned for 2028, the Phaethon flyby ~2030 at ~500 km): the probe in front, the rock beyond
import probe as PR
SUN_PR = nrm([0.80, 0.20, 0.56])
def shot_probe(t):
    k = (t - 56.05) / 2.9
    c = cam([0, -lerp(2600.0, 2350.0, k), 300.0], [150.0, 0, 120.0], [0, 0, 1.0], 44.0)
    img = np.zeros((H, W, 3), np.float32)
    bstars(img, c, 0.8)
    dep2 = np.full((H, W), 1e30)
    PH.rock(img, dep2, c, spin_p(t), np.zeros(3), SUN_PR, -SUN_PR, sun_k=1.5, earth_k=0.02, ss=2, heat=0.0)
    # the probe (metres) close in front, lower left, flying towards the rock
    cm = (np.zeros(3), c[1], c[2], c[3], c[4])
    ppos = c[1] * lerp(21.0, 24.0, ease(k)) + c[2] * lerp(-3.2, -2.6, k) + c[3] * lerp(-3.6, -3.0, k)
    Rp = rot_axis([0, 0, 1.0], lerp(0.95, 0.80, k)) @ rot_axis([1.0, 0, 0], 0.25)
    dep = np.full((H, W), 1e30)
    PR.draw(img, dep, cm, 1, Rp, ppos, SUN_PR, -SUN_PR, sun_k=1.7, earth_k=0.05, ss=2)
    x, y, z = proj1(cm, ppos)
    return post(img, 1.0, thr=1.2, bk=0.45, grade=True), {'shot': 'probe', 'probe': [x, y]}

# ---------------------------------------------------------------- K MOON / L SHOW / M EYES / N END (the lake)
def moon_cres(img, msk, x, y, r, phi, illum=0.17, earthshine=0.02):
    """the crescent Moon at (x, y), radius r px; the Sun towards screen angle phi (radians, y up); illum: the lit
    fraction. Maria from a smooth noise; earthshine on the night side; a soft halo (whole frame, no box); hidden by the
    mountains (msk: 1 = sky)."""
    dx = (_XX - x) / r; dy = -(_YY - y) / r
    rr = np.sqrt(dx * dx + dy * dy)
    inside = rr < 1.0
    nz = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    ca = 2 * illum - 1.0; sa = math.sqrt(max(0.0, 1 - ca * ca))
    S = (sa * math.cos(phi), sa * math.sin(phi), ca)
    ndl = np.clip(dx * S[0] + dy * S[1] + nz * S[2], 0, 1)
    mar = tex(noise_tex(9), dx * 0.18 + 0.3, dy * 0.18 + 0.6)
    alb = 0.75 + 0.45 * (mar - 0.5) * 2.0
    lit = (ndl ** 0.75) * alb * 7.0 * inside
    es = earthshine * alb * (0.6 + 0.4 * nz) * inside
    edge = np.clip((1.0 - rr) * r, 0, 1)                    # anti-aliased limb
    col = np.array([1.0, 0.95, 0.86], np.float32)
    body = (lit + es) * edge
    halo = illum * 0.55 * np.exp(-np.maximum(rr - 1, 0) / 1.1) + 0.035 * np.exp(-np.maximum(rr - 1, 0) / 6.0)     # also over the disc
    m = msk.astype(np.float32)
    halo = np.where(inside & (m > 0.5), halo * 0.3, halo)
    img += (body * m)[..., None] * col + (halo * (0.25 + 0.75 * m))[..., None] * np.array([0.85, 0.88, 0.95], np.float32)

def moon_altaz(h):
    # PyEphem, 13 Dec 2026, 48.2° N 24.5° E: 19:00 → 10.8° at az 225.2, 19:40 → 6.0° at 233.2 (sets ≈ 20:31)
    return 225.19 + 12.0 * (h - 19.0), 10.84 - 7.2 * (h - 19.0)

_CHIM = {}
def chimney_px(fw, rt, up, fov, cam):
    """the hut's chimney top on screen (and its distance): from land.py's hut placement"""
    if 'p' not in _CHIM:
        import land
        HG = min(float(land.ground_z(land.HUTX + a_, land.HUTY + b_)) for a_ in (-4, 0, 4) for b_ in (-4, 0, 4)) - 0.4
        c, s = math.cos(land.HUTA), math.sin(land.HUTA)
        lx, ly = 1.8, 0.9
        _CHIM['p'] = np.array([land.HUTX + lx * c - ly * s, land.HUTY + lx * s + ly * c, HG + 6.6])
    P = _CHIM['p'] - np.asarray(cam, float)
    dist = float(np.linalg.norm(P))
    x, y, ok = SK.proj((P / dist)[None], fw, rt, up, fov)
    return float(x[0]), float(y[0]), dist

_SMK = np.random.default_rng(71).random((90, 3))
def smoke(img, x0, y0, dist, fov, t):
    """a thin plume of wood smoke: puffs rising, widening, drifting with a light breeze to the left, faint at night"""
    kpx = (H / 2) / math.tan(fov / 2)
    m = kpx / dist                                       # px per metre at the hut
    for a_, b_, c_ in _SMK:
        age = ((t * 0.22 + a_) % 1.0)                    # 0 → 1 over ~4.5 s per puff
        hgt = age * 16.0                                 # metres risen
        x = x0 - (hgt * 0.55 + 1.5 * hgt * hgt / 16.0) * m + (b_ - 0.5) * 1.2 * m * (0.3 + age)
        y = y0 - hgt * m
        r = (0.35 + 2.2 * age) * m
        g = 0.0026 * (1.0 - age) ** 1.5 * (0.6 + 0.8 * c_)
        glow_dot(img, x, y, r * 1.2, (0.72, 0.76, 0.86), gain=g, halo=2.0)

def shot_moon(t):
    k = ramp(t, 58.9, 64.75)
    hour = 19.0 + 0.62 * k
    img, (M, fw, rt, up, fov) = ground_shot('moon', hour, t, (), win=0.03, moon=0.035, mw=0.0, night=2.0, lim=6.5)
    az, alt = moon_altaz(hour)
    V = SK.dir_enu(az, alt)
    x, y, ok = SK.proj(V[None], fw, rt, up, fov)
    lab = {'shot': 'moon', 'hour': hour}
    p_ = SK.plate('moon')
    cx_, cy_, cd_ = chimney_px(fw, rt, up, fov, p_['cam'])
    if 0 < cx_ < W and 0 < cy_ < H: smoke(img, cx_, cy_, cd_, fov, t)
    if ok[0]:
        kpx = (H / 2) / math.tan(fov / 2)
        r = kpx * math.tan(math.radians(0.26)) * 2.6          # drawn 2.6x its true size
        moon_cres(img, SK.plate('moon')['mask'], float(x[0]), float(y[0]), r, math.radians(-49.0), illum=0.17)
        lab['moon'] = [float(x[0]), float(y[0])]
    return finish(img, 2.0), lab

def show_hour(t):
    # a time-lapse 21:30 → 00:30 while the date is said, then real time after midnight
    return lerp(21.5, 24.5, ease(ramp(t, 64.9, 70.2))) + 0.35 * ramp(t, 70.2, 75.75)

def shot_show(t):
    k = (t - 64.7) / 11.05
    hour = show_hour(t)
    img, (M, fw, rt, up, fov) = ground_shot('high', hour, t, MET_L, win=0.0, zoom=1.0 + 0.04 * k)
    gemini_lines(img, M, fw, rt, up, fov, ramp(t, 70.6, 71.6))
    if t > 72.6:
        SK.draw_meteors(img, SK.plate('high')['mask'], MET_L, t, M, fw, rt, up, fov, gain=0.0, show_back=ramp(t, 72.6, 73.8))
    lab = {'shot': 'show', 'hour': hour}; radiant_lab(M, fw, rt, up, fov, lab)
    return finish(img, 2.1), lab

def shot_eyes(t):
    # first the town's glow fades («подалі від міських вогнів»), then the eyes adapt: the stars come out over 20 min
    town = 1.0 - ramp(t, 76.3, 78.0)
    k = ramp(t, 78.0, 80.9)
    img, _ = ground_shot('lake', 23.0, t, MET_M, win=0.0, star_gain=0.25 + 0.75 * k, lim=3.0 + 4.2 * k, mw=k,
                         night=0.9 + 1.7 * k + 0.8 * town, town=town)
    return finish(img, 2.1), {'shot': 'eyes', 'mins': 20.0 * k}

def shot_end(t):
    img, _ = ground_shot('lake', 23.2, t, MET_N, win=0.0, zoom=1.0 + 0.03 * ramp(t, 81.2, 89.0))
    return finish(img, 2.4), {'shot': 'end'}

SHOTS = [(0.0, 7.3, shot_hook), (7.25, 12.65, shot_radiant), (12.6, 16.1, shot_comet), (16.0, 21.4, shot_rock),
         (21.35, 27.6, shot_orbit), (27.5, 30.1, shot_hot), (30.0, 37.8, shot_river), (37.75, 48.05, shot_air),
         (48.0, 56.1, shot_sodium), (56.05, 58.95, shot_probe), (58.9, 64.75, shot_moon), (64.7, 75.75, shot_show),
         (75.7, 81.25, shot_eyes), (81.2, DUR + 1, shot_end)]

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
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        sp = os.environ.get('STILL_DIR', '/tmp')
        for a in sys.argv[2:]:
            im, lab = frame(float(a)); im.save(os.path.join(sp, f'g_{a}.jpg'), quality=90); print(a, jsonable(lab), flush=True)
        sys.exit()
    n = int(DUR * FPS)
    todo = [int(a) for a in sys.argv[2:]] if len(sys.argv) > 2 else [i for i in range(n) if not os.path.exists(os.path.join(OUT, f'f_{i:05d}.jpg'))]
    LP = os.environ.get('GEM_LABELS', os.path.join(WORK, 'labels.json'))      # a second job writes its own file (merged later)
    labs = json.load(open(LP)) if os.path.exists(LP) else {}
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 1) as pool:
        for cnt, (i, lab) in enumerate(pool.imap_unordered(job, todo, chunksize=1)):
            if lab is not None: labs[str(i)] = jsonable(lab)
            if cnt % 30 == 0:
                print('frame', cnt, '/', len(todo), flush=True)
                json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w'))
    print('frames done', n)

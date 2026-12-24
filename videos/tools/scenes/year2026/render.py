# «Скільки ми пролетіли за 2026 рік» — every frame, 1080x1920, 30 fps. Real directions and proportions wherever they show:
#   FLYBY   the camera rests in the cosmos (relative to the relic light) and the Earth flies past it: 1 Nov 2026, 01:30 UT,
#           the true direction of our motion (RA 168°, Dec -7°, Planck 2018), the true Sun, city lights of Ukraine below
#   WIND    the Earth turns; the path of Ukraine winds round it like a thread: 365 turns
#   MOON    along the thread to the Moon: twelve times there and back
#   ORBIT   beside the Earth round the Sun, real positions for every day of 2026 (Astronomy Engine), then the whole orbit
#   GALAXY  out of the Solar System, out of the Milky Way (gal3d.py, a volume), one turn of the Sun round the centre
#   COSMOS  the Milky Way among other galaxies (Hubble Ultra Deep Field cut-outs)
#   SYSTEM  the Sun and the planets flying together (the stretch along the path compressed)
#   VOID    New Year 2026 over Ukraine: the Earth leaves, then the Sun; the place stays empty
#   DAWN    low orbit: the first sunrise of 2027
#   python3 render.py [workers] [frame …]  |  python3 render.py still t1 t2 …  (RES=0.5 for quick looks)
import json, math, os, sys
import numpy as np
import cv2
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from eng import *
import eng
import numba as nb
import astronomy as A

CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']; T = CFG['times']
OUT = os.path.join(WORK, 'frames' if RES == 1 else 'frames_s'); KMAU = 149597870.7
VDIR = radec(167.942, -6.944)                                   # our motion relative to the relic light (Planck 2018)
ECLN = np.array([0.0, -math.sin(math.radians(23.4393)), math.cos(math.radians(23.4393))])   # the ecliptic's north
UA = (48.9, 31.2)

def at(y, m, d, h=0.0): return A.Time.Make(y, m, d, 0, 0, 0).AddDays(h / 24.0)
def geo(body, t):
    v = A.GeoVector(body, t, True); return np.array([v.x, v.y, v.z])
def gst(t): return math.radians(A.SiderealTime(t) * 15.0)

# ---------------------------------------------------------------- the Moon: LROC colour + relief
_X = {}
def moon_maps():
    if 'm' not in _X:
        T_ = os.path.abspath(os.path.join(eng.TOOLS, '../../planetarium/textures'))
        a = cv2.imread(os.path.join(T_, 'moon.jpg'))[..., ::-1].astype(np.float32) / 255
        n = cv2.imread(os.path.join(T_, 'moon_normal.jpg'))[..., ::-1].astype(np.float32) / 127.5 - 1.0
        _X['m'] = np.ascontiguousarray(a ** 2.0); _X['n'] = np.ascontiguousarray(n)
    return _X['m'], _X['n']

@nb.njit(parallel=True, fastmath=True)
def k_moon(out, o, f, r, u, k, R, Q, tex, nor, s, e, gain, shine, rel):
    """a sphere of radius R at the origin; Q: world -> body; s: to the Sun; e: to the Earth (earthshine)"""
    Hh, Ww = out.shape[0], out.shape[1]
    c = o[0] * o[0] + o[1] * o[1] + o[2] * o[2] - R * R
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            b = o[0] * dx + o[1] * dy + o[2] * dz
            if b > 0: continue
            D = b * b - c
            imp = math.sqrt(max(0.0, c + R * R - b * b)); fp = -b / k
            cov = min(1.0, max(0.0, (R - imp) / fp + 0.5))
            if cov <= 0: continue
            t = -b - math.sqrt(max(D, 0.0))
            x = (o[0] + dx * t); y = (o[1] + dy * t); z = (o[2] + dz * t); m = math.sqrt(x * x + y * y + z * z); x /= m; y /= m; z /= m
            bx = Q[0, 0] * x + Q[0, 1] * y + Q[0, 2] * z; by = Q[1, 0] * x + Q[1, 1] * y + Q[1, 2] * z; bz = Q[2, 0] * x + Q[2, 1] * y + Q[2, 2] * z
            lon = math.atan2(by, bx); lat = math.asin(min(1.0, max(-1.0, bz)))
            uu = 0.5 + lon / (2 * math.pi); vv = 0.5 - lat / math.pi
            a0, a1, a2 = s3(tex, uu, vv); n0, n1, n2 = s3(nor, uu, vv)
            # tangent frame (body): east, north, up
            ex = -math.sin(lon); ey = math.cos(lon); nx = -math.sin(lat) * math.cos(lon); ny = -math.sin(lat) * math.sin(lon); nz = math.cos(lat)
            n0 *= rel; n1 *= rel
            qx = bx * n2 + ex * n0 + nx * n1; qy = by * n2 + ey * n0 + ny * n1; qz = bz * n2 + nz * n1
            m = math.sqrt(qx * qx + qy * qy + qz * qz); qx /= m; qy /= m; qz /= m
            wx = Q[0, 0] * qx + Q[1, 0] * qy + Q[2, 0] * qz; wy = Q[0, 1] * qx + Q[1, 1] * qy + Q[2, 1] * qz; wz = Q[0, 2] * qx + Q[1, 2] * qy + Q[2, 2] * qz
            mu0 = wx * s[0] + wy * s[1] + wz * s[2]; g0 = x * s[0] + y * s[1] + z * s[2]
            mu = max(0.05, -(x * dx + y * dy + z * dz))
            li = 0.0
            if mu0 > 0:
                li = mu0 / (max(g0, 0.02) + mu) * 1.5 * smooth(-0.03, 0.06, g0) * 0.6 + mu0 * smooth(-0.03, 0.05, g0) * 0.4
            es = max(0.0, x * e[0] + y * e[1] + z * e[2]) * shine
            out[j, i, 0] = out[j, i, 0] * (1 - cov) + (a0 * li * gain + a0 * es * 0.8) * cov
            out[j, i, 1] = out[j, i, 1] * (1 - cov) + (a1 * li * gain + a1 * es * 0.95) * cov
            out[j, i, 2] = out[j, i, 2] * (1 - cov) + (a2 * li * gain + a2 * es * 1.2) * cov

def moon(img, c, P, sdir, towards_earth, R, gain=1.5, shine=0.01, rel=1.4):
    """the near side (lon 0) faces towards_earth"""
    x = nrm(towards_earth); z = nrm(np.array([0, 0, 1.0]) - x * x[2]); y = np.cross(z, x)
    Q = np.ascontiguousarray(np.stack([x, y, z]))
    a, n = moon_maps(); o, f, r, u, k = c
    k_moon(img, np.ascontiguousarray(np.asarray(o) - P), np.ascontiguousarray(f), np.ascontiguousarray(r), np.ascontiguousarray(u), k, float(R), Q, a, n,
           np.ascontiguousarray(nrm(sdir)), np.ascontiguousarray(x), gain, shine, rel)

def ball(img, c, P, R, sdir, name, gain=1.4, spin=0.0):
    if name not in _X:
        a = cv2.imread(os.path.join(os.path.abspath(os.path.join(eng.TOOLS, '../../planetarium/textures')), name + '.jpg'))[..., ::-1].astype(np.float32) / 255
        _X[name] = np.ascontiguousarray(a ** 2.2); _X['flat'] = np.ascontiguousarray(np.tile(np.float32([0, 0, 1]), (4, 4, 1)))
    Q = np.ascontiguousarray(rz(-spin)); o, f, r, u, k = c; z3 = np.zeros(3)
    k_moon(img, np.ascontiguousarray(np.asarray(o) - P), np.ascontiguousarray(f), np.ascontiguousarray(r), np.ascontiguousarray(u), k, float(R), Q, _X[name], _X['flat'], np.ascontiguousarray(nrm(sdir)), z3, gain, 0.0, 1.0)

def lab_of(c, **pts):
    out = {}
    for n, X in pts.items():
        x, y, z = project(c, X)
        if z[0] > 0: out[n] = [float(x[0]) / PX, float(y[0]) / PX]
    return out

def sun_at(img, c, pos=None, dirv=None, ang=None, gain=1.0, disc=60.0, occ=None, **kw):
    """the Sun at pos (or in the direction dirv) of angular radius ang; occ (centre, R): hidden behind a globe"""
    o, f, r, u, k = c
    d = nrm(np.asarray(pos, float) - o) if pos is not None else nrm(dirv)
    z = float(d @ f)
    if z < 0.05: return None
    x = W / 2 + k * float(d @ r) / z; y = H / 2 - k * float(d @ u) / z
    vis = 1.0
    if occ is not None:
        Q = np.asarray(occ[0], float) - o; t = float(Q @ d)
        if t > 0:
            imp = np.linalg.norm(Q - d * t); vis = sm((math.asin(min(1.0, imp / np.linalg.norm(Q))) - math.asin(min(1.0, occ[1] / np.linalg.norm(Q)))) / (2 * ang) + 0.5)
    if vis > 0: sun_glare(img, x, y, k * math.tan(ang), gain * vis, disc * vis, **kw)
    return x, y, vis

ASUN = math.radians(0.2666)
EARTH = dict(sun_k=7.0, air_k=1.2, cloud_k=0.92)

# ================================================================ FLYBY
A_T = at(2026, 11, 1, 1.5); A_S = nrm(geo(A.Body.Sun, A_T)); A_G = gst(A_T); A_M = geo(A.Body.Moon, A_T) * KMAU / RE
_w = nrm(np.cross(VDIR, [0, 0, 1])); _w = _w if _w @ A_S < 0 else -_w
OFF = nrm(_w * 0.72 + nrm(np.array([0, 0, 1.0]) - VDIR * VDIR[2]) * 0.694)
A_TP, A_TAU, A_A, A_B = 2.95, 0.93, 0.275, 1.31
def a_x(t): return A_A * math.sinh((t - A_TP) / A_TAU)
def cam_a(t):
    x = a_x(t); a = math.atan2(A_B, -x)
    a = a - math.radians(27.0) * math.exp(-((t - 2.45) / 0.72) ** 2) - math.radians(2.5) * math.exp(-t / 0.8)
    f = -math.cos(a) * VDIR - math.sin(a) * OFF
    lat = np.cross(VDIR, OFF)
    r = -lat; u = np.cross(r, f)
    roll = 0.10 * math.sin((t - 1.0) * 0.55)
    c, s = math.cos(roll), math.sin(roll); r, u = r * c + u * s, -r * s + u * c
    fov = lerp(58.0, 46.0, ease((t - 3.6) / 3.5))
    return (np.zeros(3), nrm(f), nrm(r), nrm(u), (H / 2) / math.tan(math.radians(fov) / 2))
def shot_a(t):
    c = cam_a(t); E = VDIR * a_x(t) - OFF * A_B
    img = np.zeros((H, W, 3), np.float32)
    sky(img, c, 0.55)
    # the path behind it
    xs = a_x(t) - np.concatenate([[0], np.geomspace(0.02, 60, 260)]); P = VDIR[None] * xs[:, None] - OFF * A_B
    th = ramp(t, 2.6, 4.2)
    far = np.linalg.norm(P, axis=1)
    E_ = lambda: earth(img, c, E, A_G, A_S, km=RE, night_k=4.2, ml=0.024, det=0.0 if W < 1000 * RES else 0.5, **EARTH)
    if a_x(t) > 0:
        E_()
        z = np.maximum(P @ c[1], 0.05); off = c[4] / PX * A_B * (1 / z - 1 / max(0.2, float(E @ c[1])))        # px from the globe's centre: fade before the title
        cut = 1 - np.clip((off - 180) / 260, 0, 1); cut = cut * cut * (3 - 2 * cut)
        thread(img, c, P, 0.8 * th * cut * np.clip((far - 1.2) / 3.0, 0, 1) * np.exp(-(a_x(t) - xs) / (4 + a_x(t) * 0.9)), sig=1.15, halo=0.10, occ=[(E, 0.999)])
    else: E_()
    M_ = E + A_M
    x, y, z = project(c, M_)
    if z[0] > 0: moon(img, c, M_, A_S, -A_M, RMOON / RE, gain=1.3)
    k = ramp(t, 5.2, 7.0)                                        # tiny in the distance: a blue spark
    if k > 0:
        x, y, z = project(c, E); points(img, x, y, 1.6 * PX, np.array([[0.45, 0.65, 1.0]]) * 1.4 * k); points(img, x, y, 7 * PX, np.array([[0.45, 0.65, 1.0]]) * 0.10 * k)
    return img, lab_of(c, earth=E), dict(expo=1.0)

# ================================================================ WIND: the path of Ukraine wound round the Earth
B_0, B_1 = 9.35, 15.75
def b_turns(t):
    """turns wound: slowly at first, then 365 by the end"""
    x = min(1.0, max(0.0, (t - B_0) / (B_1 - 0.35 - B_0)))
    a = 0.55 * (t - B_0) if t > B_0 else 0.0
    return min(365.0, max(0.0, a * sm(x * 6) + 365.0 * x ** 4.2))
def b_spin(t):
    """the globe turns with it, but no faster than the eye can follow"""
    return 2 * math.pi * 0.33 * (max(0.0, t - B_0 + 0.6) - 0.6 * (1 - math.exp(-max(0.0, t - B_0 + 0.6) / 0.6)))
B_S = nrm(radec(38.0, -8.0)); B_UA0 = math.radians(92.0)            # the Sun; the inertial longitude of Ukraine at the start
B_GAL0 = 3.35
def b_ring(n, k_open):
    """the thread after n turns (ECI, Earth radii), k_open: how far the turns lie apart"""
    if n <= 0: return None
    m = int(max(30, min(26000, n * (110 if n < 60 else 72)))); q = np.linspace(0, n, m)
    la = math.radians(UA[0]); rho = 1.012 + k_open * 0.62 * (q / 365.0) ** 0.8
    return q, la, rho
def vnoise(x, seed):
    g = np.random.default_rng(seed).random(4096); x = np.asarray(x, float) + 7.0
    i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f); return g[i % 4096] * (1 - f) + g[(i + 1) % 4096] * f
def cam_b(t):
    k = ease((t - T['wind'] + 0.5) / 7.0)
    d = lerp(3.9, 4.35, k); az = lerp(86.0, 100.0, k); el = lerp(22.0, 33.0, k)
    e2 = ease((t - 15.2) / 0.9)
    return cam(radec(az, el) * d, [0, 0, lerp(0.16, 0.36, k)], nrm([0.12, 0.22, 1.0]), 50.0)
def thread_b(img, c, t, fade=1.0, head=True):
    n = b_turns(t); 
    if n <= 0: return None
    sp = b_spin(t); q, la, rho = b_ring(n, sm((t - 11.2) / 3.5))
    th = B_UA0 + sp - 2 * math.pi * (n - q)                        # the head is Ukraine itself
    P = np.stack([rho * math.cos(la) * np.cos(th), rho * math.cos(la) * np.sin(th), math.sin(la) * (1 + (rho - 1) * 0.10)], 1)
    # the newest turn is the inner one: it peels outwards
    r2 = 1.012 + sm((t - 11.2) / 3.5) * 0.58 * ((n - q) / 365.0) ** 0.9
    P = np.stack([r2 * math.cos(la) * np.cos(th), r2 * math.cos(la) * np.sin(th), math.sin(la) * (1 + (r2 - 1) * 0.10)], 1)
    age = n - q
    # grooves: some turns catch the light, others hardly show; a little weave out of the plane
    br = vnoise(q / 1.7, 1) * vnoise(q / 7.0, 2) * vnoise(q / 23.0, 5)
    P[:, 2] += 0.020 * (vnoise(q / 5.0, 3) - 0.5) * np.cos(th + 6.0 * vnoise(q / 40.0, 4)) * min(1.0, n / 30.0)
    k_ = min(1.0, n / 60.0)
    w = (1 - k_) * (0.95 / (1 + n / 5.0) + 0.10) + k_ * (0.012 + 0.62 * br)
    w = w * (0.60 + 0.55 * np.maximum(0, np.cos(th - 2.2 - t * 0.9)) ** 3) + 1.5 * np.exp(-age * 7.0) * (1 if n < 40 else 0.5)
    hot = np.exp(-age / (6.0 + n * 0.10))[:, None]                      # fresh turns are pale gold, old ones amber
    col = np.array([1.0, 0.76, 0.42]) * hot + np.array([1.0, 0.52, 0.16]) * (1 - hot)
    thread(img, c, P, w * fade, col=col, sig=0.80 if n > 8 else 1.25, occ=[(np.zeros(3), 1.0)], halo=0.04 if n > 40 else 0.12)
    H_ = P[-1]
    return H_
def shot_b(t, fade=1.0):
    c = cam_b(t); img = np.zeros((H, W, 3), np.float32)
    sky(img, c, 0.5)
    g = B_UA0 + b_spin(t) - math.radians(UA[1])
    rate = (b_spin(t + 1 / 60) - b_spin(t - 1 / 60))
    earth(img, c, [0, 0, 0], g, B_S, km=RE, spin=rate * 0.6, taps=1 + int(11 * min(1, rate / 0.05)), **EARTH)
    Hd = thread_b(img, c, t, fade)
    U = np.array([math.cos(math.radians(UA[0])) * math.cos(B_UA0 + b_spin(t)), math.cos(math.radians(UA[0])) * math.sin(B_UA0 + b_spin(t)), math.sin(math.radians(UA[0]))]) * 1.006
    vis = float(nrm(U) @ (c[0] - U)) > 0
    k = ramp(t, 8.9, 9.3) * (1 - ramp(t, 12.2, 13.2))
    if vis and k > 0:
        x, y, z = project(c, U); points(img, x, y, 3.0 * PX, GOLD[None] * 4 * k); points(img, x, y, 13 * PX, GOLD[None] * 0.35 * k)
    return img, dict(lab_of(c, ua=U), turns=b_turns(t)), dict(expo=1.0)

# ================================================================ MOON: 12 times there and back
M_0, M_1 = T['moon'], T['orbit'] + 0.4
M_DIR = nrm(radec(146.0, 14.0)); M_D = 60.3; M_P = M_DIR * M_D; RMO = RMOON / RE
M_X = nrm(np.cross(M_DIR, [0, 0, 1])); M_Y = np.cross(M_X, M_DIR)
M_S = B_S
def m_strands():
    if 'ms' not in _X:
        rng = np.random.default_rng(4); L = []
        s = np.concatenate([np.linspace(0, 0.05, 40)[:-1], np.linspace(0.05, 0.93, 160), np.linspace(0.93, 1.0, 60)[1:]])
        for j in range(24):
            a = 2 * math.pi * j / 24 + rng.uniform(-0.1, 0.1); rr = rng.uniform(0.55, 1.15)
            sp = np.sin(np.pi * s) ** 0.75 * rr
            a0 = a + 0.9 * s
            base = M_DIR[None] * (1.0 + (M_D - 1.0 - RMO) * s)[:, None]
            near = (1 - sm_(s / 0.10)) * 0.30 + (sm_((s - 0.93) / 0.07)) * 0.10
            L.append(base + (M_X[None] * np.cos(a0)[:, None] + M_Y[None] * np.sin(a0)[:, None]) * (sp + near)[:, None])
        _X['ms'] = (s, L)
    return _X['ms']
def sm_(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def m_prog(t): return smoother((t - M_0 - 0.10) / 2.55)
def cam_m(t):
    p = m_prog(t)
    s = lerp(-4.6 / M_D, 1 - 0.95 / M_D, p)                            # along the line, from behind the Earth to the Moon
    side = 1.0 * math.exp(-((s * M_D - 0.3) / 2.6) ** 2) + 0.50 + 0.36 * ramp(p, 0.90, 1.0)
    o = M_DIR * (s * M_D) + M_X * side * 0.80 + M_Y * side * 0.62
    aim = M_P + (M_X * -0.10 + M_Y * -0.12) * ramp(p, 0.9, 1.0)
    drift = max(0.0, t - M_0 - 2.2)
    o = o + M_X * 0.085 * drift - M_Y * 0.03 * drift
    return cam(o, aim, nrm(M_Y + 0.25 * M_X * math.sin(p * 3)), lerp(58.0, 50.0, ramp(p, 0.8, 1.0)))
def shot_m(t):
    c = cam_m(t); img = np.zeros((H, W, 3), np.float32)
    sky(img, c, 0.55)
    if float((np.zeros(3) - c[0]) @ c[1]) > -1.2: earth(img, c, [0, 0, 0], B_UA0 + b_spin(t) - math.radians(UA[1]), M_S, km=RE, **EARTH)
    if t < 17.1: thread_b(img, c, t, 1 - ramp(t, 15.95, 17.0))
    moon(img, c, M_P, M_S, -M_DIR, RMO, gain=1.45, shine=0.012)
    s, L = m_strands(); occ = [(np.zeros(3), 1.0), (M_P, RMO)]
    grow = smoother((t - M_0) / 1.5); near = np.linalg.norm(c[0]) 
    for j, P in enumerate(L):
        d = np.linalg.norm(P - c[0], axis=1)
        w = 0.34 * (sm_((grow * 1.15 - s) / 0.10)) * np.clip((d - 0.10) / 0.5, 0, 1)
        ph = (t * 1.25 + j * 0.37) % 1.0; ph = ph if j % 2 == 0 else 1 - ph            # light running there and back
        w = w * (0.60 + 9.0 * np.exp(-((s - ph) / 0.010) ** 2) + 1.2 * np.exp(-np.abs(s - ph) / 0.05))
        thread(img, c, P, w, world=0.0024, occ=occ, minw=0.62, maxs=2.1, halo=0.055)
    return img, lab_of(c, moon=M_P), dict(expo=1.0)

# ================================================================ ORBIT
C_0, C_1 = T['orbit'], T['galaxy'] + 0.6
YDAYS = 365.0; C_T0 = at(2026, 1, 1, -2.0)                              # Kyiv's New Year (UTC+2)
def orbit_tab():
    if 'orb' not in _X:
        d = np.arange(0, 366.01, 0.5)
        P = np.array([[*(lambda v: (v.x, v.y, v.z))(A.HelioVector(A.Body.Earth, C_T0.AddDays(float(q))))] for q in d])
        _X['orb'] = (d, P)
        for n, b in (('mercury', A.Body.Mercury), ('venus', A.Body.Venus), ('mars', A.Body.Mars)):
            per = dict(mercury=88.0, venus=224.7, mars=687.0)[n]; q = np.linspace(0, per, 240)
            _X['orb_' + n] = np.array([[*(lambda v: (v.x, v.y, v.z))(A.HelioVector(b, C_T0.AddDays(float(z))))] for z in q])
            _X['pos_' + n] = np.array([[*(lambda v: (v.x, v.y, v.z))(A.HelioVector(b, C_T0.AddDays(float(z))))] for z in d])
    return _X['orb']
def earth_at(day):
    d, P = orbit_tab(); return np.array([np.interp(day, d, P[:, i]) for i in range(3)])
def c_day(t):
    """days of 2026: gently away, evenly, home exactly at «мільйонів»"""
    return min(YDAYS, float(keys(t, [(C_0 - 0.4, 0.0), (22.0, 34.0), (23.6, 92.0), (25.4, 205.0), (27.2, 325.0), (28.32, YDAYS)])))
def cam_c(t):
    day = c_day(t); E = earth_at(day); ra = nrm(E); ta = nrm(np.cross(ECLN, ra))
    k = smoother((t - 21.5) / 4.9)                                       # from beside the Earth to above the whole orbit
    ln = lerp(math.log(6.6 * RE / KMAU), math.log(4.25), k); L = math.exp(ln)
    near = nrm(ra * 0.94 - ta * lerp(0.16, 0.05, ramp(t, C_0, 22.5)) + ECLN * 0.35)
    e0 = earth_at(0.0); r0 = nrm(e0); t0 = nrm(np.cross(ECLN, r0))
    far = nrm(ECLN * 0.90 - r0 * 0.44 + t0 * 0.10)
    lg = lambda x, y: sm((ln - math.log(x)) / (math.log(y) - math.log(x)))
    dirv = slerp(near, far, lg(0.35, 4.25))                              # the Sun stays ahead until the orbit opens
    o = E * (1 - lg(0.5, 3.2)) + dirv * L
    fsun = nrm(-o); fE = nrm(E - o)
    fw = nrm(slerp(fE, fsun, lerp(0.50, 1.0, lg(0.25, 1.8))))
    up = nrm(slerp(ECLN, nrm(r0 * 1.0 + ECLN * 0.2), sm((ln - math.log(0.35)) / (math.log(4.0) - math.log(0.35)))))
    return cam_dir(o, fw, up, lerp(54.0, 46.0, k)), E, day, k
def draw_system(img, c, day, a_thread=1.0, a_orb=1.0, dots=1.0, tail=None):
    d, P = orbit_tab(); m = d <= day
    Q = np.concatenate([P[m], earth_at(day)[None]]); dd = np.concatenate([d[m], [day]])
    age = day - dd
    w = a_thread * (0.42 + 1.1 * np.exp(-age / 25.0))
    # near the camera the thread is a soft ribbon, not a rope
    dist = np.linalg.norm(Q - c[0], axis=1)
    w = w * np.clip(dist / 3e-5, 0, 1)
    near_ = 1 - sm((math.log10(max(np.linalg.norm(c[0] - Q[-1]), 1e-6)) + 3.2) / 1.6)
    if len(Q) > 2: thread(img, c, Q, w * (1 - 0.45 * near_), sig=1.45 - 0.45 * near_, halo=0.12)
    for n, col in (('mercury', (0.75, 0.70, 0.66)), ('venus', (1.0, 0.88, 0.66)), ('mars', (1.0, 0.52, 0.32))):
        if a_orb > 0: thread(img, c, _X['orb_' + n], 0.045 * a_orb, col=np.array([0.55, 0.68, 1.0]), sig=0.8)
        X = np.array([np.interp(day, d, _X['pos_' + n][:, i]) for i in range(3)])
        x, y, z = project(c, X)
        if z[0] > 0 and dots > 0: points(img, x, y, 1.9 * PX, np.array([col]) * 2.2 * dots); points(img, x, y, 6 * PX, np.array([col]) * 0.12 * dots)
def shot_c(t):
    c, E, day, k = cam_c(t); img = np.zeros((H, W, 3), np.float32)
    f0, f1 = cam_c(t - 0.3 / FPS)[0], cam_c(t + 0.3 / FPS)[0]            # the sky sweeps behind: blur it alone
    n = int(min(14, max(1, math.degrees(math.acos(min(1.0, float(f0[1] @ f1[1])))) * 30 * PX / 2.0)))
    for q in range(n): sky(img, cam_c(t + ((q + 0.5) / n - 0.5) * 0.6 / FPS)[0], lerp(0.6, 0.5, k) / n)
    d = np.linalg.norm(c[0]); L = np.linalg.norm(c[0] - E)
    lit = nrm(-E); T_ = C_T0.AddDays(day)
    draw_system(img, c, day, a_orb=ramp(k, 0.55, 0.9), dots=ramp(k, 0.35, 0.7))
    sun_at(img, c, pos=np.zeros(3), ang=0.00465 / d, gain=lerp(1.5, 0.62, k), disc=60, occ=(E, RE / KMAU), size=lerp(1.25, 0.8, k))
    if L < 0.02:
        # the globe turns too: a day is 1/40 s here, so it is shown turning slowly
        earth(img, c, E, 0.4 + (t - C_0) * 0.35, lit, km=KMAU, night_k=4.2, ml=0.034, **EARTH)
    g = ramp(L, 0.0015, 0.012)
    if g > 0:
        x, y, z = project(c, E); points(img, x, y, 2.6 * PX, np.array([[0.50, 0.72, 1.0]]) * 5 * g); points(img, x, y, 10 * PX, np.array([[0.40, 0.62, 1.0]]) * 0.35 * g)
    # home again: the circle closes
    fl = math.exp(-((t - 28.32) / 0.22) ** 2)
    if fl > 0.02:
        x, y, z = project(c, earth_at(0.0)); points(img, x, y, 26 * PX, GOLD[None] * 0.9 * fl); points(img, x, y, 5 * PX, np.array([[1, .85, .6]]) * 4 * fl)
    return img, dict(lab_of(c, earth=E, sun=np.zeros(3)), day=day, k=k), dict(expo=1.0)

# ================================================================ GALAXY
import gal3d as G
def set_res(k):
    """k of the full frame for the sub-frames of strong motion blur"""
    me = sys.modules[__name__]
    for m in (eng, G, me): m.W, m.H = int(round(1080 * RES * k)), int(round(1920 * RES * k)); m.PX = m.W / 1080.0
D_0, D_1 = 28.3, T['cosmos'] + 0.5
AU_KPC = 4.84814e-9
def d_dist(t):
    """the camera's distance from the Sun, kpc"""
    l = float(keys(t, [(D_0, math.log10(4.25 * AU_KPC)), (29.25, -6.1), (30.0, -3.2), (30.65, -1.25), (31.15, -0.35), (32.0, 0.62), (34.4, math.log10(36.0))]))
    return 10 ** l
D_MOV = [(0, 0)]
def d_turn(t): return smoother((t - 34.35) / 4.35)                         # one turn round the centre
def cam_d(t):
    c0, E, day, k = cam_c(D_0); q0 = nrm(G.EQ2MAP @ c0[0]); u0 = G.EQ2MAP @ c0[3]
    L = d_dist(t); l = math.log10(L)
    k = sm((l + 6.0) / 7.2)
    # first out along the plane, away from the centre — the Milky Way lies behind the Sun; then up, over the disc
    qm = nrm([0.10, -1.0, 0.16]); q1 = nrm([0.10, -0.62, 0.90])
    q = slerp(slerp(q0, qm, sm((l + 7.4) / 3.6)), q1, sm((l + 1.3) / 2.6))
    o = G.SUNG + q * L
    aim = lerp(0, 1, sm((l - 0.0) / 1.45)); tg = G.SUNG * (1 - aim) + np.array([0, -1.0, 0]) * aim
    u1 = np.array([0.0, 1.0, 0.35]); up = nrm(slerp(slerp(u0, [0.05, 0.12, 1.0], sm((l + 7.4) / 3.6)), u1, sm((l + 0.6) / 2.0)))
    # afterwards a slow drift round and lower: the depth of the disc shows
    a = 0.42 * smoother((t - 33.0) / 7.0)
    R = rz(-a); o = R @ o; tg = R @ tg; up = R @ up
    o = o * np.array([1, 1, lerp(1, 0.72, smoother((t - 33.4) / 6.5))])
    return cam(o, tg, up, lerp(46.0, 50.0, k)), L
def gal_gain(L):
    l = math.log10(max(L, 1e-9)); return float(np.interp(l, [-1.2, -0.4, 0.1, 0.9, 1.4], [0.12, 0.26, 0.42, 0.66, 1.05]))
def field():
    if 'field' not in _X:
        z = np.load(os.path.join(WORK, 'gals.npz')); n = int(z['n']); skip = {9, 33, 56, 62, 5, 7, 20, 22}
        S = [z[f's{i}'] for i in range(n) if i not in skip]; rng = np.random.default_rng(21)
        N = 3400; v = rng.standard_normal((N, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
        R = 900.0 * rng.uniform(0.02, 1.0, N) ** (1 / 2.4) + 420
        _X['field'] = dict(S=S, X=v * R[:, None], d=rng.lognormal(math.log(11.0), 0.45, N), i=rng.integers(0, len(S), N), g=rng.lognormal(-0.2, 0.45, N), rot=rng.integers(0, 4, N), ngc=z['ngc1232'])
    return _X['field']
def draw_field(img, c, gain, shift=np.zeros(3)):
    F = field(); X = F['X'] - shift; x, y, z = project(c, X); d = c[4] * F['d'] / np.maximum(z, 1e-3)
    ok = (z > 60) & (x > -d) & (x < W + d) & (y > -d) & (y < H + d)
    fade = np.clip((z - 60) / 180, 0, 1)
    small = ok & (d < 5 * PX)
    if small.any():
        cl = np.array([F['S'][i].reshape(-1, 3).mean(0) / max(1e-6, F['S'][i].mean((0, 1)).max()) for i in range(len(F['S']))]) if 'mc' not in F else F['mc']; F['mc'] = cl
        points(img, x[small], y[small], np.maximum(d[small] * 0.22, 0.7 * PX), cl[F['i'][small]] * (F['g'][small] * gain * 0.55 * np.minimum(1, (d[small] / PX / 3.0) ** 1.5))[:, None])
    for q in np.where(ok & ~small)[0]:
        n = max(3, int(d[q])); s = F['S'][F['i'][q]]; s = np.rot90(s, F['rot'][q])
        sp = cv2.resize(s, (n, n), interpolation=cv2.INTER_AREA if n < s.shape[0] else cv2.INTER_CUBIC)
        x0, y0 = x[q] - n / 2, y[q] - n / 2; ix, iy = int(math.floor(x0)), int(math.floor(y0))
        sp = cv2.warpAffine(np.ascontiguousarray(sp), np.float32([[1, 0, x0 - ix], [0, 1, y0 - iy]]), (n + 1, n + 1))
        xa, ya, xb, yb = max(0, ix), max(0, iy), min(W, ix + n + 1), min(H, iy + n + 1)
        if xb > xa and yb > ya: img[ya:yb, xa:xb] += np.maximum(sp[ya - iy:yb - iy, xa - ix:xb - ix], 0) * (F['g'][q] * gain * fade[q] * 0.8)
def shot_d(t):
    c, L = cam_d(t); img = np.zeros((H, W, 3), np.float32); l = math.log10(L)
    inside = 1 - ramp(l, -1.5, -0.7)
    ce = (c[0], G.EQ2MAP.T @ c[1], G.EQ2MAP.T @ c[2], G.EQ2MAP.T @ c[3], c[4])
    if inside > 0: sky(img, ce, 0.85 * inside, stars=1 - ramp(l, -3.6, -2.2))
    fg = ramp(l, 1.2, 1.55)
    if fg > 0: draw_field(img, c, 0.55 * fg)
    psi = 2 * math.pi * d_turn(t)                                         # clockwise from the north
    R = rz(psi); cr = (R @ c[0], R @ c[1], R @ c[2], R @ c[3], c[4])        # the camera in the turning disc
    vg = ramp(l, -1.6, -0.8)
    if vg > 0: G.volume(img, cr, gal_gain(L) * vg, 2.2, scale=0.6, soft=float(np.interp(l, [-0.4, 0.5, 1.0], [2.4, 1.2, 0.0])), hide=16.0 * fg)
    G.stars(img, cr, gain=ramp(l, -1.6, -0.5) * float(np.interp(l, [-1, 0, 1.0, 1.55], [0.02, 0.05, 0.35, 0.9])), local=0.16 * ramp(l, -6.4, -4.4) * (1 - ramp(l, -0.6, 0.7)))
    sun = rz(-psi) @ G.SUNG
    # the Solar System shrinking to a spark
    if L < 3e-6:
        AUc = lambda X: G.SUNG + (G.EQ2MAP @ X.T).T * AU_KPC
        k = 1 - ramp(l, -7.6, -6.2)
        cs = (G.EQ2MAP.T @ (c[0] - G.SUNG) / AU_KPC, ce[1], ce[2], ce[3], c[4])
        draw_system(img, cs, YDAYS, a_thread=k, a_orb=k, dots=k)
        x, y, z = project(cs, earth_at(YDAYS)); points(img, x, y, 2.6 * PX, np.array([[0.50, 0.72, 1.0]]) * 5 * k); points(img, x, y, 10 * PX, np.array([[0.40, 0.62, 1.0]]) * 0.35 * k)
    x, y, z = project(c, sun)
    a = float(np.interp(l, [-8.5, -6.5, -4, -1, 1.5], [0.62, 0.34, 0.16, 0.10, 0.10]))
    if z[0] > 0: sun_glare(img, float(x[0]), float(y[0]), 0.5, a, 9.0, size=float(np.interp(l, [-8.5, -5, 1.5], [0.8, 0.55, 0.45])), rays=0.6)
    # its road round the centre
    kr = ramp(t, 33.6, 34.4)
    if kr > 0:
        n = 500; full = np.linspace(0, 2 * math.pi, n); ang = -math.pi / 2 - full
        ring = np.stack([G.R0 * np.cos(ang), G.R0 * np.sin(ang), np.full(n, 0.03)], 1)
        w = np.where(full <= psi + 1e-6, 0.95 * np.exp(-(psi - full) / 5.5) + 0.30, 0.0) * kr
        thread(img, c, ring, w, sig=1.5, halo=0.14)
        thread(img, c, ring, 0.05 * kr, sig=0.9)
    return img, dict(lab_of(c, sun=sun), turn=d_turn(t), l=l), dict(expo=1.0)

# ================================================================ COSMOS
E_0, E_1 = T['cosmos'], T['system'] + 0.4
GV = nrm(G.EQ2MAP @ radec(166.0, -27.0))                                     # where the Local Group is heading (l 276, b +30)
def shot_e(t):
    c0, _ = cam_d(E_0); k = smoother((t - E_0) / (E_1 - E_0 + 0.6))
    s = max(0.0, t - E_0 + 0.3)
    o0 = c0[0]; D0 = np.linalg.norm(o0)
    side = nrm(np.cross(GV, [0, 0, 1.0]))
    q = slerp(o0, nrm(-GV * 0.62 + side * 0.55 + np.array([0, 0, 0.48])), k * 0.85); D = math.exp(lerp(math.log(D0), math.log(104.0), k))
    up = nrm(slerp(c0[3], [0.1, 0.2, 1.0], k))
    tg = GV * 13.0 * k
    c = cam(q * D, tg, up, lerp(50.0, 47.0, k))
    img = np.zeros((H, W, 3), np.float32)
    fl = GV * (26.0 * s + 16.0 * s * s)                                     # the field streams by: we move
    draw_field(img, c, 0.55, shift=fl)
    # its road
    x = np.linspace(0, 1, 260); P = -GV[None] * (x[:, None] * min(420.0, 5 + 70.0 * s * s))
    G.volume(img, c, 1.05, 2.2, scale=0.6, hide=16.0)
    G.stars(img, c, gain=float(np.interp(D, [36, 104], [0.9, 2.2])), local=0)
    thread(img, c, P, 0.75 * ramp(t, E_0 + 0.3, E_0 + 1.2) * (1 - x) ** 1.3 * np.clip(x * 30, 0, 1), sig=1.6, halo=0.16)
    psi = 0; sun = G.SUNG
    x_, y_, z_ = project(c, sun)
    kf = 1 - ramp(t, E_0 + 0.2, E_0 + 1.6)
    if kf > 0:
        sun_glare(img, float(x_[0]), float(y_[0]), 0.5, 0.10 * kf, 9.0 * kf, size=0.45, rays=0.6)
        n = 500; full = np.linspace(0, 2 * math.pi, n); ang = -math.pi / 2 - full
        thread(img, c, np.stack([G.R0 * np.cos(ang), G.R0 * np.sin(ang), np.full(n, 0.03)], 1), (0.95 * np.exp(-(2 * math.pi - full) / 5.5) + 0.35) * kf, sig=1.5, halo=0.14)
    return img, lab_of(c, gal=np.zeros(3)), dict(expo=1.0)

# ================================================================ SYSTEM: the Sun and the planets fly together
S_0, S_1 = T['system'], T['void'] + 0.4
S_PITCH = 15.0                                                            # AU along the path per year (really 78)
PLAN = [('mercury', 0.387, 88.0, (0.78, 0.72, 0.68), 2.0), ('venus', 0.723, 224.7, (1.0, 0.86, 0.62), 2.7), ('earth', 1.0, 365.25, (0.45, 0.70, 1.0), 3.2), ('mars', 1.524, 687.0, (1.0, 0.48, 0.28), 2.3)]
def dust():
    if 'du' not in _X:
        rng = np.random.default_rng(8); n = 900
        _X['du'] = (rng.uniform(-1, 1, (n, 3)) * np.array([7.0, 7.0, 7.0]), rng.pareto(2.0, n) * 0.25 + 0.12)
    return _X['du']
def shot_s(t):
    s = t - S_0; yr = 0.30 * s + 0.012 * s * s                               # years flown
    k = smoother((t - S_0 + 0.3) / 5.8)
    ecx = nrm(VDIR - ECLN * (VDIR @ ECLN)); ecy = np.cross(ECLN, ecx)
    sunp = VDIR * S_PITCH * yr
    # from behind and above, round the side, to the front
    az = math.radians(lerp(158.0, 24.0, k)); el = math.radians(lerp(17.0, 24.0, k)); D = lerp(4.9, 4.3, sm(k * 1.2))
    q = (ecx * math.cos(az) + ecy * math.sin(az)) * math.cos(el) + ECLN * math.sin(el)
    o = sunp + q * D
    c = cam(o, sunp + VDIR * lerp(0.9, -0.9, k), nrm(ECLN + 0.25 * ecy * math.sin(k * 2)), 57.0)
    img = np.zeros((H, W, 3), np.float32); sky(img, c, 1.0)
    X, b = dust(); Y = (X - sunp - q * 0 + 7.0) % 14.0 - 7.0; Y = Y + sunp                       # dust we fly through
    v = VDIR * S_PITCH * (0.30 + 0.024 * s) * (1 / 30.0) * 0.8
    x0, y0, z0 = project(c, Y); x1, y1, z1 = project(c, Y - v)
    m = (z0 > 0.4) & (z1 > 0.4); w = b[m] * np.clip((z0[m] - 0.4) / 1.5, 0, 1) * np.clip((9 - z0[m]) / 5, 0, 1) * 0.28
    if m.any():
        a_ = np.ascontiguousarray(np.stack([x0[m], y0[m]], 1)); b_ = np.ascontiguousarray(np.stack([x1[m], y1[m]], 1) + 0.6)
        k_lines(img, a_, b_, np.full(m.sum(), 0.75 * PX), w, w * 0.2, np.tile(np.array([0.75, 0.85, 1.0]), (int(m.sum()), 1)))
    back = np.linspace(0, 2.6, 900)
    thread(img, c, sunp - VDIR[None] * (S_PITCH * back)[:, None], 0.50 * np.exp(-back / 1.0), col=np.array([1.0, 0.86, 0.55]), sig=1.25, halo=0.10)
    d0 = 700.0
    items = []
    for n, a, per, col, sz in PLAN:
        ph0 = dict(mercury=2.0, venus=4.1, earth=0.0, mars=1.2)[n]
        ph = ph0 + 2 * math.pi * (yr - back) * 365.25 / per
        P = (ecx[None] * np.cos(ph)[:, None] + ecy[None] * np.sin(ph)[:, None]) * a + sunp - VDIR[None] * (S_PITCH * back)[:, None]
        e = n == 'earth'
        thread(img, c, P, (1.0 if e else 0.34) * np.exp(-back / (1.2 if e else 0.8)), col=GOLD if e else np.array(col), sig=1.2 if e else 0.9, halo=0.12 if e else 0.05)
        items.append((n, P[0], col, sz))
        ring = np.linspace(0, 2 * math.pi, 220); thread(img, c, (ecx[None] * np.cos(ring)[:, None] + ecy[None] * np.sin(ring)[:, None]) * a + sunp, 0.035, col=np.array([0.6, 0.7, 1.0]), sig=0.8)
    sun_at(img, c, pos=sunp, ang=0.070 / np.linalg.norm(o - sunp), gain=0.50, disc=30, size=0.75)
    for n, X_, col, sz in sorted(items, key=lambda q: -np.linalg.norm(q[1] - o)):
        R = dict(mercury=0.040, venus=0.078, earth=0.085, mars=0.052)[n]; sd = nrm(sunp - X_)
        if (X_ - o) @ c[1] < 0.3: continue
        if n == 'earth': earth(img, c, X_, 0.6 + s * 1.2, sd, km=RE / R, night_k=2.0, sun_k=9.0, air_k=1.3, cloud_k=0.9, det=0.0)
        else: ball(img, c, X_, R, sd, dict(mercury='mercury', venus='venus_atmosphere', mars='mars')[n], gain=1.7, spin=s)
    E = [X_ for n, X_, _, _ in items if n == 'earth'][0]
    return img, lab_of(c, earth=E, sun=sunp), dict(expo=1.0)

# ================================================================ VOID: the place where we met the New Year
F_0, F_1 = T['void'], T['dawn'] + 0.4
F_T = at(2026, 1, 1, -2.0); F_S = nrm(geo(A.Body.Sun, F_T)); F_G = gst(F_T)
F_U = nrm(rz(F_G) @ np.array([math.cos(math.radians(44.0)) * math.cos(math.radians(29.0)), math.cos(math.radians(44.0)) * math.sin(math.radians(29.0)), math.sin(math.radians(44.0))]))
F_GO = 52.35
def f_x(t): return 0.035 * (math.exp((t - F_GO) / 0.235) - math.exp(-F_GO * 0 - 2.0 / 0.235)) if t > F_GO - 2 else 0.0
def cam_f(t):
    k = (t - F_0) / (F_1 - F_0)
    d = lerp(3.55, 3.25, sm(k * 1.5))
    o = F_U * d
    side = nrm(np.cross([0, 0, 1.0], F_U)); o = o + side * lerp(-0.10, 0.10, k)
    return cam(o, F_U * 0.0 + np.array([0, 0, 0.05]), [0, 0, 1.0], 56.0)
def shot_f(t):
    c = cam_f(t); img = np.zeros((H, W, 3), np.float32)
    x = f_x(t); E = VDIR * x
    gone = ramp(t, 53.0, 54.6)
    sky(img, c, lerp(0.62, 1.05, gone))
    AUR = KMAU / RE
    Sp = F_S * AUR + VDIR * x                                              # the Sun leaves with it
    ds = np.linalg.norm(Sp - c[0]) / AUR
    dim = 1.0 / ds ** 1.35
    sun_at(img, c, pos=Sp, ang=ASUN / ds, gain=0.95 * min(1.2, dim), disc=60 * min(1, dim * 4), occ=(E, 1.0), size=max(0.35, 1.05 * min(1.0, dim ** 0.5)))
    if x < 400: earth(img, c, E, F_G + (t - F_0) * 0.004, F_S, km=RE, night_k=3.6, ml=0.020, **EARTH)
    # the thread it leaves in space
    if x > 0.3:
        q = np.concatenate([[0], np.geomspace(0.01, min(x, 3e3), 300)]); q = x - np.minimum(q, x)
        P = VDIR[None] * np.concatenate([np.linspace(0, min(x, 60.0), 260)])[:, None]
        a = np.linalg.norm(P, axis=1)
        w = 0.85 * ramp(t, F_GO + 0.35, F_GO + 0.9) * (1 - ramp(t, 53.9, 56.2)) * np.exp(-a / 22.0) * np.clip((a - 0.05) / 1.6, 0, 1)
        thread(img, c, P, w, sig=1.5, halo=0.14, occ=[(E, 1.0)])
    return img, dict(lab_of(c, place=np.zeros(3)), x=x), dict(expo=1.0)

# ================================================================ DAWN 2027
G_0 = T['dawn']
def shot_g(t):
    k = (t - G_0) / (DUR - G_0)
    lat, lon, alt = 49.3, lerp(29.0, 31.5, k), 430.0
    a, b = math.radians(lat), math.radians(lon)
    up = np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)]); east = np.array([-math.sin(b), math.cos(b), 0.0]); north = np.cross(up, east)
    az = math.radians(128.0); hd = nrm(north * math.cos(az) + east * math.sin(az))
    dip = math.degrees(math.acos(RE / (RE + alt)))
    e = math.radians(-dip + lerp(-1.9, 2.9, sm((k + 0.02) / 0.62)))
    s = nrm(hd * math.cos(e) + up * math.sin(e))
    o = up * (RE + alt)
    p = math.radians(lerp(-18.0, -16.0, sm(k)))
    f = hd * math.cos(p) + up * math.sin(p)
    c = cam_dir(o, f, up, 58.0, roll=math.radians(lerp(-5.0, -2.0, sm(k))))
    img = np.zeros((H, W, 3), np.float32); sky(img, c, 0.8 * (1 - 0.6 * ramp(k, 0.2, 0.6)))
    # the disc: hidden by the ground, reddened by the air (the renderer dims what is behind)
    disc = np.zeros_like(img); vis = 0.0
    sp = float(s @ f)
    x = W / 2 + c[4] * float(s @ c[2]) / sp; y = H / 2 - c[4] * float(s @ c[3]) / sp
    h = math.degrees(e) + dip
    yy, xx = np.ogrid[0:H, 0:W]; d = np.hypot(xx + 0.5 - x, yy + 0.5 - y); rp = c[4] * ASUN
    img += (np.clip(rp + 0.6 - d, 0, 1) * 60.0)[..., None].astype(np.float32) * np.array([1.0, 0.94, 0.85], np.float32)
    earth(img, c, [0, 0, 0], 0.0, s, night_k=1.5, det=0.8, sun_k=11.0, air_k=1.25, cloud_k=0.75, glow_k=1.3)
    v = sm((h + 0.30) / 0.75)
    if v > 0:
        warm = np.array([1.0, lerp(0.62, 0.92, sm(h / 2.5)), lerp(0.30, 0.80, sm(h / 2.5))])
        sun_glare(img, x, y - 0.2 * rp, rp * 0.6, 1.25 * v, 0.0, col=tuple(warm), size=1.35, rays=1.4)
    return img, {'sunh': h}, dict(expo=1.0)

# ================================================================ the timeline
#        from          to              shot     sub-frames(t)
SHOTS = [(0.0, T['wind'] + 0.45, shot_a), (T['wind'] - 0.05, T['moon'] + 0.30, shot_b), (T['moon'] - 0.10, T['orbit'] + 0.45, shot_m), (T['orbit'], 28.7, shot_c),
         (28.3, T['cosmos'] + 0.4, shot_d), (T['cosmos'], T['system'] + 0.45, shot_e), (T['system'], T['void'] + 0.45, shot_s), (T['void'], T['dawn'] + 0.7, shot_f), (T['dawn'], DUR + 1, shot_g)]
def nsub(f, t):
    """how many sub-frames the shutter takes (motion blur) where things move fast"""
    if f is shot_a:
        # how far the ground runs across the frame while the shutter is open
        t0, t1 = t - 0.21 / FPS, t + 0.21 / FPS; ce = lambda q: (cam_a(q), VDIR * a_x(q) - OFF * A_B)
        (c, E), (c0, E0), (c1, E1) = ce(t), ce(t0), ce(t1); mv = 0.0
        for X in (-0.8, 0, 0.8):
            for Y in (-0.9, -0.5, 0, 0.5, 0.9):
                d = nrm(c[1] + X * (W / 2) / c[4] * c[2] + Y * (H / 2) / c[4] * c[3]); b_ = float(d @ E); D = b_ * b_ - (E @ E - 1)
                if D <= 0 or b_ < 0: continue
                P = d * (b_ - math.sqrt(D)) - E
                x0, y0, _ = project(c0, P + E0); x1, y1, _ = project(c1, P + E1); mv = max(mv, float(np.hypot(x1 - x0, y1 - y0)[0]) / PX)
        return int(min(26, max(1, mv / 2.6)))
    if f is shot_m and M_0 + 0.32 < t < M_0 + 0.8: return 14
    if f is shot_m: return 6 if M_0 + 0.8 < t < M_0 + 2.2 else 1
    if f is shot_f:
        if f_x(t) > 9: return 1
        return int(min(16, max(1, (f_x(t + 0.25 / FPS) - f_x(t - 0.25 / FPS)) / 3.2 * 1800 / 4)))
    if f is shot_s: return 1
    return 1
def linear(f, t):
    n = nsub(f, t)
    if n == 1: return f(t)
    acc = None; half = n >= 7
    if half: set_res(0.6)
    try:
        for q in range(n):
            im, lb, p = f(t + ((q + 0.5) / n - 0.5) * 0.42 / FPS)
            acc = im if acc is None else acc + im
            if q == n // 2: L, Pp = lb, p
    finally: set_res(1)
    acc = acc / n
    if half: acc = np.maximum(cv2.resize(acc, (W, H), interpolation=cv2.INTER_CUBIC), 0)
    return acc, L, Pp
def frame(t, seed=0):
    act = [(a, b, f) for a, b, f in SHOTS if a <= t < b]
    out = None; lab = {}
    for a, b, f in act:
        im, lb, p = linear(f, t); lb = dict(lb); lb['shot_' + f.__name__[-1]] = 1.0
        if out is None: out, lab = im, lb; end = b
        else:
            kk = sm((t - a) / max(1e-3, end - a)); out = out * (1 - kk) + im * kk
            lab = {**lab, **lb} if kk > 0.5 else {**lb, **lab}; lab['mix'] = kk
    return post(out, seed=seed), lab

def job(i):
    p = os.path.join(OUT, f'f_{i:05d}.jpg')
    if os.path.exists(p): return i, None
    y, lab = frame(i / FPS, seed=i)
    cv2.imwrite(p + '.tmp.jpg', to_u8(y)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95]); os.replace(p + '.tmp.jpg', p)
    return i, lab
def jsonable(d): return {k: ([float(x) for x in v] if isinstance(v, (list, tuple, np.ndarray)) else float(v)) for k, v in d.items() if v is not None}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        import time
        sp = os.environ.get('STILL_DIR', '/tmp'); ims = []
        for a in sys.argv[2:]:
            t0 = time.time(); y, lab = frame(float(a)); ims.append(to_u8(y)[..., ::-1]); print(a, '%.1fs' % (time.time() - t0), jsonable(lab), flush=True)
        if os.environ.get('SHEET'):
            w = int(os.environ.get('SW', '400')); cv2.imwrite(os.path.join(sp, os.environ['SHEET']), np.hstack([cv2.resize(m, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for m in ims]), [cv2.IMWRITE_JPEG_QUALITY, 92])
        else:
            for a, m in zip(sys.argv[2:], ims): cv2.imwrite(os.path.join(sp, f'st_{a}.jpg'), m, [cv2.IMWRITE_JPEG_QUALITY, 92])
        sys.exit()
    n = int(round(DUR * FPS)); args = sys.argv[1:]
    nw = int(args[0]) if args else 2
    todo = [int(a) for a in args[1:]] if len(args) > 1 else [i for i in range(n) if not os.path.exists(os.path.join(OUT, f'f_{i:05d}.jpg'))]
    LP = os.path.join(WORK, 'labels.json'); labs = json.load(open(LP)) if os.path.exists(LP) else {}
    with Pool(nw) as pool:
        for cnt, (i, lab) in enumerate(pool.imap_unordered(job, todo, chunksize=1)):
            if lab is not None: labs[str(i)] = jsonable(lab)
            if cnt % 30 == 0: print('frame', cnt, '/', len(todo), flush=True); json.dump(labs, open(LP, 'w'))
    json.dump(labs, open(LP, 'w')); print('frames done', n)

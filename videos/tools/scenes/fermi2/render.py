# «Парадокс Фермі», ч. 2 «Великий фільтр» — every frame (before the captions). Video time = voice + 0.3 s.
#   M  0–11.3   Mars, close and big: a scan line draws a grid over it, a green ping in Jezero crater (an imagined find),
#               the picture turns alarm-red («погана новина»), Bostrom; «Чому?» — Mars falls away
#   G  11–16.3  the Galaxy (NASA/JPL-Caltech/R. Hurt): sonar rings from us, nobody answers
#   F  16–31.4  sparks of life rise from dead matter towards a star-faring civilisation; a red mesh appears across their
#               way and almost all burst on it; one gets through; «Великий фільтр»
#   S  31.4–50.8 the seven steps, each large in a round window (icons3d.py, cached), then into a staircase of windows;
#               a red barrier searching along the stairs
#   T  50.8–72.6 the 4.5-billion-year line: simple cells early, a long nothing, one flash — the complex cell; the
#               barrier on it; us at the top, alone
#   R  72.6–83   Mars again: if life is there too, steps 1–3 are easy; the barrier moves above «розум»; ghosts of
#               civilisations burst on it
#   E  83–97     the Earth at night, the question; the end card
#   python3 render.py [workers] [from_s] [to_s] -> work/fermi2/frames, work/fermi2/labels.json
import importlib.util, json, math, os, sys
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'fermi'))
import earth as EA
_spec = importlib.util.spec_from_file_location('fermi1', os.path.join(TOOLS, 'scenes', 'fermi', 'render.py'))
F1 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(F1)
from icons_cache import STEP_T, OUT as ICON_DIR

WK = os.path.join(TOOLS, 'work', 'fermi2'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 97.0, 1080, 1920
sm, ease, lerp, win, tone = F1.sm, F1.ease, F1.lerp, F1.win, F1.tone

def lin(img): return np.clip(img, 0, 1) ** 2.2         # display -> roughly linear (for icons)

# ------------------------------------------------------------------------------------------------ helpers
_A = {}
def mars_tex():
    if 'mars' not in _A:
        _A['mars'] = np.asarray(Image.open(os.path.join(EA.TEX, 'mars.jpg')).convert('RGB'), np.float32) / 255.0
    return _A['mars']

def mars(img, cx, cy, R, lat0, lon0, sun=(-0.8, 0.30, 0.40), k=1.0):
    """Mars as a lit sphere (linear RGB added over img), returns the rotation for points on it"""
    T = mars_tex()
    pad = int(R * 0.08) + 3
    x0, x1 = max(0, int(cx - R) - pad), min(W, int(cx + R) + pad); y0, y1 = max(0, int(cy - R) - pad), min(H, int(cy + R) + pad)
    M = EA.rot(lat0, lon0)
    if x1 <= x0 or y1 <= y0: return M
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R; r2 = X * X + Y * Y; r = np.sqrt(r2)
    a = np.clip((1 - r) * R + 0.5, 0, 1); Z = np.sqrt(np.clip(1 - r2, 0, 1))
    bx = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Z; by = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Z; bz = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Z
    lat = np.arcsin(np.clip(bz, -1, 1)); lon = np.arctan2(by, bx)
    alb = EA.sample(T, lon, lat) ** 2.2
    L = np.array(sun, float); L /= np.linalg.norm(L)
    mu = X * L[0] + Y * L[1] + Z * L[2]
    lit = np.clip(mu * 1.1 + 0.05, 0, 1) ** 0.9
    col = alb * lit[..., None] * 2.3
    limb = (1 - Z) ** 2.5
    col += (limb * np.clip(mu + 0.3, 0, 1))[..., None] * np.array([0.9, 0.55, 0.40]) * 0.25
    ins = (r < 1)[..., None]
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - (a * (r < 1))[..., None]) + col * a[..., None] * ins * k
    rim = np.exp(-np.clip(r - 1, 0, None) * 60) * (r >= 0.995) * np.clip(X * L[0] + Y * L[1] + 0.4, 0, 1)
    reg += (rim * 0.25 * k)[..., None] * np.array([1.0, 0.6, 0.45])
    return M

def on_sphere(M, lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    b = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    return float(M[:, 0] @ b), float(M[:, 1] @ b), float(M[:, 2] @ b)

def glow(img, x, y, r, col, k=1.0, core=0.0):
    x0, x1 = max(0, int(x - r * 4)), min(W, int(x + r * 4) + 1); y0, y1 = max(0, int(y - r * 4)), min(H, int(y + r * 4) + 1)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    g = np.exp(-d2 / (2 * r * r)) * k
    if core: g = g + np.exp(-d2 / (2 * (r * 0.15) ** 2)) * core
    img[y0:y1, x0:x1] += g[..., None] * np.asarray(col, np.float32)

def ring(img, x, y, r, col, k=1.0, w=2.0):
    lay = np.zeros((H, W), np.float32)
    cv2.circle(lay, (int(x * 8), int(y * 8)), int(r * 8), 1.0, max(1, int(w)), cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(lay, (0, 0), 1.0) + cv2.GaussianBlur(lay, (0, 0), 6) * 0.8)[..., None] * np.asarray(col) * k

def hexf(u, v, s):
    """distance to the edges of a hexagonal grid of cell size s at plane coords (u, v): 0 on an edge"""
    pu, pv = u / s, v / s
    sy = 1.7320508
    c1u = np.floor(pu) + 0.5; c1v = np.floor(pv / sy) + 0.5
    c2u = np.floor(pu - 0.5) + 0.5; c2v = np.floor((pv - 1.0) / sy) + 0.5
    h1u, h1v = pu - c1u, pv - c1v * sy
    h2u, h2v = pu - (c2u + 0.5), pv - (c2v + 0.5) * sy
    n1 = h1u * h1u + h1v * h1v < h2u * h2u + h2v * h2v
    lu = np.abs(np.where(n1, h1u, h2u)); lv = np.abs(np.where(n1, h1v, h2v))
    return np.clip(0.5 - np.maximum(lu * 0.5 + lv * sy * 0.5, lu), 0, None) * s

def barrier(img, p0, p1, wid, t, k=1.0, impacts=()):
    """a red glowing membrane strip from p0 to p1 (screen px), hex mesh inside, a bright edge line, ripples at impacts
    (list of (x, y, t0))"""
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; n = np.array([-d[1], d[0]])
    pad = wid + 60
    x0 = int(max(0, min(p0[0], p1[0]) - pad)); x1 = int(min(W, max(p0[0], p1[0]) + pad))
    y0 = int(max(0, min(p0[1], p1[1]) - pad)); y1 = int(min(H, max(p0[1], p1[1]) + pad))
    if x1 <= x0 or y1 <= y0 or k <= 0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    rx, ry = xx - p0[0], yy - p0[1]
    u = rx * d[0] + ry * d[1]; v = rx * n[0] + ry * n[1]
    along = np.clip(np.minimum(u, L - u) / (L * 0.18), 0, 1) ** 0.7 * (u > 0) * (u < L)
    band = np.exp(-(v / (wid * 0.5)) ** 4) * along
    e = hexf(u + t * 6, v, wid * 0.22)
    mesh = np.exp(-e / 1.6) * band
    core = np.exp(-(v / 2.2) ** 2) * along
    halo = np.exp(-np.abs(v) / (wid * 0.9)) * along
    rip = np.zeros_like(u)
    for (ix, iy, t0) in impacts:
        dt = t - t0
        if 0 <= dt < 1.2:
            dd = np.hypot(xx - ix, yy - iy)
            rip += np.exp(-((dd - dt * 160) / 14) ** 2) * (1 - dt / 1.2) * band * 2.5
    fl = 0.85 + 0.15 * math.sin(t * 7.0)
    lay = (mesh * 0.55 + core * 0.9 + halo * 0.10 + rip) * fl * k
    img[y0:y1, x0:x1] += lay[..., None] * np.array([1.0, 0.16, 0.08], np.float32)

@lru_cache(maxsize=64)
def icon(kind, i, n):
    p = os.path.join(ICON_DIR, f'{kind}_{i}_{n:05d}.png')
    if not os.path.exists(p): return None
    return np.asarray(Image.open(p).convert('RGB'), np.float32) / 255.0

def icon_at(i, t, big=True):
    """the picture of step i at video time t (big frames while it is shown large, else the small ones)"""
    if big:
        im = icon('big', i, int(round(t * FPS)))
        if im is not None: return im
    for dn in (0, -1, 1, -2, 2, -5, 5, -10, 10):
        im = icon('sm', i, int(round(t * 10)) + dn)
        if im is not None: return im
    im = icon('big', i, int(round(t * FPS)))
    return im if im is not None else np.zeros((240, 240, 3), np.float32)

RIM = {0: (1.0, 0.70, 0.35), 1: (0.45, 0.70, 1.0), 2: (0.35, 1.0, 0.75), 3: (0.75, 0.6, 1.0), 4: (0.45, 1.0, 0.45),
       5: (1.0, 0.6, 0.35), 6: (0.5, 0.75, 1.0)}

def porthole(img, pic, cx, cy, r, alpha=1.0, rim=(0.6, 0.7, 0.9), glow_k=0.0, scale_pic=1.0):
    """a round window: the picture (display RGB) inside, a metallic rim, an outer glow; img is linear"""
    if alpha <= 0 or r < 2: return
    w = max(3.0, r * 0.045)
    R = r + w + r * 0.45 + 50
    x0, x1 = max(0, int(cx - R)), min(W, int(cx + R) + 1); y0, y1 = max(0, int(cy - R)), min(H, int(cy + R) + 1)
    if x1 <= x0 or y1 <= y0: return
    n = int(round(2 * r * scale_pic))
    p = cv2.resize(pic, (n, n), interpolation=cv2.INTER_AREA if n < pic.shape[0] else cv2.INTER_CUBIC)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    d = np.hypot(dx, dy)
    m = np.clip(r - d + 0.5, 0, 1)
    # sample the picture
    u = (dx + n / 2).astype(np.float32); v = (dy + n / 2).astype(np.float32)
    pic_s = cv2.remap(p, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    pic_l = lin(pic_s) * (1 - 0.45 * np.exp(-(r - d) / (r * 0.06)))[..., None]       # an inner shadow at the edge
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - (m * alpha)[..., None]) + pic_l * (m * alpha)[..., None]
    # the rim: a metal ring lit from the upper left
    rm = np.clip(np.minimum(d - r + 0.5, r + w - d + 0.5), 0, 1)
    ang = np.arctan2(dy, dx)
    sh = 0.25 + 0.75 * (0.5 + 0.5 * np.cos(ang + 2.3)) ** 2
    prof = np.clip(1 - np.abs((d - r - w / 2) / (w / 2)), 0, 1) ** 0.6
    metal = (0.10 + 0.9 * sh * prof)[..., None] * np.array([0.85, 0.88, 0.95]) + np.asarray(rim) * 0.12
    reg[:] = reg * (1 - (rm * alpha)[..., None]) + metal * (rm * alpha)[..., None]
    if glow_k > 0:
        g = np.exp(-np.clip(d - r - w, 0, None) / (r * 0.07 + 6)) * (d > r + w * 0.5)
        reg += (g * glow_k * alpha)[..., None] * np.asarray(rim) * 0.35

def bg_space(seed=7, k=1.0, col=(0.004, 0.006, 0.016)):
    return F1.stars_bg(seed, 800, 0.55 * k).copy() + np.array(col, np.float32)

# ------------------------------------------------------------------------------------------------ M: Mars
JEZ = (18.38, 77.58)               # Jezero crater (lat, lon E)
def mars_view(t):
    """the opening view of Mars at time t: centre, radius, lat0, lon0"""
    z = ease(t / 10.4)
    R = lerp(760, 1020, z)
    cx, cy = 540 + 120 * z, 1250 - 40 * z
    lat0, lon0 = lerp(8, 14, z), lerp(52, 66, z) + t * 0.6
    if t > 10.3:                                   # «Чому?»: it falls away
        f = ease((t - 10.3) / 1.1)
        R = R * (1 - 0.82 * f); cx = lerp(cx, 540, f); cy = lerp(cy, 960, f)
    return cx, cy, R, lat0, lon0

def shot_M(t, u):
    img = bg_space(3)
    cx, cy, R, lat0, lon0 = mars_view(t)
    M = mars(img, cx, cy, R, lat0, lon0)
    lab = {}
    # the scan: a band sweeping down the disc, leaving a faint grid
    scan = (t - 0.4) / 2.6
    red = sm((t - 4.9) / 0.8) * (1 - sm((t - 10.0) / 1.0))
    gridc = np.array([0.3, 0.9, 1.0]) * (1 - red) + np.array([1.0, 0.25, 0.15]) * red
    ga = sm(scan * 3) * (1 - sm((t - 9.6) / 1.2)) * 0.5
    if ga > 0 and R > 50:
        lay = np.zeros((H, W), np.float32)
        ys_lim = cy - R + 2 * R * min(1.0, max(0.0, scan))
        for la in range(-80, 90, 10):
            pts = []
            for lo in np.linspace(-180, 180, 181):
                x, y, z = on_sphere(M, la, lo)
                pts.append((cx + x * R, cy - y * R, z))
            for (xa, ya, za), (xb, yb, zb) in zip(pts, pts[1:]):
                if za > 0.02 and zb > 0.02 and ya < ys_lim and yb < ys_lim:
                    cv2.line(lay, (int(xa * 8), int(ya * 8)), (int(xb * 8), int(yb * 8)), float(0.3 + 0.7 * za), 1, cv2.LINE_AA, 3)
        for lo in range(-180, 180, 15):
            pts = []
            for la in np.linspace(-85, 85, 69):
                x, y, z = on_sphere(M, la, lo)
                pts.append((cx + x * R, cy - y * R, z))
            for (xa, ya, za), (xb, yb, zb) in zip(pts, pts[1:]):
                if za > 0.02 and zb > 0.02 and ya < ys_lim and yb < ys_lim:
                    cv2.line(lay, (int(xa * 8), int(ya * 8)), (int(xb * 8), int(yb * 8)), float(0.3 + 0.7 * za), 1, cv2.LINE_AA, 3)
        img += (cv2.GaussianBlur(lay, (0, 0), 0.7) * ga)[..., None] * gridc * 0.5
        if 0 < scan < 1.05:
            yy = np.arange(H, dtype=np.float32)[:, None]
            band = np.exp(-((yy - ys_lim) / 10) ** 2) + np.exp(-np.clip(ys_lim - yy, 0, None) / 90) * (yy < ys_lim) * 0.25
            xx = np.arange(W, dtype=np.float32)[None, :]
            inside = np.clip(R - np.hypot(xx - cx, yy - cy), 0, 1)
            img += (band * inside * 0.35 * (1 - sm((scan - 0.9) / 0.15)))[..., None] * gridc
    # the ping in Jezero (an imagined find)
    x, y, z = on_sphere(M, *JEZ)
    jx, jy = cx + x * R, cy - y * R
    if z > 0 and t > 2.5:
        pa = sm((t - 2.5) / 0.3) * (1 - sm((t - 10.6) / 0.4))
        glow(img, jx, jy, 10, (0.3, 1.0, 0.4), 1.2 * pa, core=3.0 * pa)
        for k in range(3):
            q = ((t - 2.5) * 0.8 + k / 3) % 1.0
            ring(img, jx, jy, 12 + q * R * 0.16, (0.3, 1.0, 0.4), (1 - q) * 0.7 * pa, w=2)
        lab['jez'] = [jx, jy, pa]
    # alarm: the picture turns red, a pulse at the edges like a heartbeat
    if red > 0:
        beat = sum(math.exp(-((t - b) / 0.10) ** 2) for b in (5.2, 5.45, 6.4, 6.65, 7.6, 7.85))
        img = img * (1 - red * (0.35 - 0.12 * beat) * np.array([0.0, 1.0, 1.0]))      # less green and blue: redder, darker
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        vig = np.clip(np.hypot((xx - 540) / 540, (yy - 960) / 960) - 0.85, 0, None) ** 1.2
        img = img * (1 - np.clip(vig * 1.2 * red, 0, 0.8))[..., None]
        img += (vig * (0.06 + 0.14 * beat) * red)[..., None] * np.array([1.0, 0.06, 0.03])
    lab['mars'] = [cx, cy, R]
    return tone(img, 1.0), lab

# ------------------------------------------------------------------------------------------------ G: the Galaxy
def shot_G(t, u):
    k = lerp(0.0094, 0.0118, ease(u))
    img, lab = F1.space_view(t, k, 0.0, -21000.0 + 600 * u, 100, 0.0, gal_alpha=0.8, rot=4 * u)
    bx, by = lab['bubble'][:2]
    for j in range(3):
        q = ((t - 11.6) / 2.4 + j / 3) % 1.0
        if t > 11.6:
            ring(img, bx, by, 8 + q * 520, (0.35, 0.75, 1.0), (1 - q) ** 1.5 * 0.35, w=2)
    glow(img, bx, by, 6, (0.4, 0.8, 1.0), 0.8, core=2.0)
    return tone(img * 0.8, 1.0), dict(sun=[bx, by])

# ------------------------------------------------------------------------------------------------ F: the filter
CAM = np.array([0.0, 0.85, 3.2]); FOC = 1000.0
def _cam():
    f = -CAM / np.linalg.norm(CAM); r = np.cross(f, [0, 1.0, 0]); r /= np.linalg.norm(r); up = np.cross(r, f)
    return f, r, up
CF, CR, CU = _cam()
def proj3(P):
    d = P - CAM
    z = d @ CF; x = d @ CR; y = d @ CU
    return W / 2 + x / z * FOC, 960 - y / z * FOC, z

def particles():
    if 'parts' not in _A:
        rng = np.random.default_rng(23)
        n = 420
        t0 = rng.uniform(14.0, 31.0, n); a = rng.uniform(0, 2 * math.pi, n); rr = rng.uniform(0, 1.25, n) ** 0.7
        sp = rng.uniform(0.75, 1.05, n)
        surv = np.zeros(n, bool)
        # one survivor, chosen to cross near the middle
        surv[np.argmin(np.abs(t0 + 2.6 / sp - 26.2) + rr * 0.6)] = True
        _A['parts'] = (t0, np.cos(a) * rr, np.sin(a) * rr - 0.2, sp, surv, rng.uniform(0.6, 1.0, n))
    return _A['parts']

MEM_ON = 22.2                         # the membrane appears; from then on sparks burst on it
def shot_F(t, u):
    img = bg_space(9, 0.8, (0.002, 0.003, 0.010))
    # the top: a warm glow of a star-faring civilisation; the bottom: dust (dead matter)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cl = _A.get('civ')
    if cl is None:
        rng = np.random.default_rng(31); cl = np.zeros((H, W), np.float32)
        for _ in range(140):
            x, y = 540 + rng.normal() * 170, 470 + rng.normal() * 45; b = rng.uniform(0, 1) ** 3
            cv2.circle(cl, (int(x * 8), int(y * 8)), int((1.2 + 2.5 * b) * 8), float(0.25 + 0.9 * b), -1, cv2.LINE_AA, 3)
        cl = cv2.GaussianBlur(cl, (0, 0), 0.8) + cv2.GaussianBlur(cl, (0, 0), 10) * 0.6; _A['civ'] = cl
    img += cl[..., None] * np.array([1.0, 0.82, 0.55]) * 0.5
    ma = sm((t - MEM_ON) / 1.4)
    flare = 1 + 1.4 * sm((t - 28.7) / 0.5) * (1 - sm((t - 30.6) / 0.8))
    t0, px, pz, sp, surv, br = particles()
    impacts = []
    lay = np.zeros((H, W), np.float32); gold = np.zeros((H, W), np.float32)
    for i in range(len(t0)):
        dt = t - t0[i]
        if dt < 0: continue
        y = -2.6 + dt * sp[i]
        tc = t0[i] + 2.6 / sp[i]                       # when it reaches the membrane
        dies = (not surv[i]) and tc > MEM_ON + 0.4
        if dies and y > 0:
            if t - tc < 1.2: impacts.append((px[i], pz[i], tc))
            continue
        if y > 3.0: continue
        X, Y, Z = proj3(np.array([px[i], y, pz[i]]))
        if not (0 < X < W and 0 < Y < H): continue
        life = sm((y + 2.6) / 1.2) * (1 - sm((y - 1.4) / 0.9))     # grey dust coming alive; it fades into the civilisation
        s = 3.0 + 2.5 * life
        tgt = gold if surv[i] and y > 0 else lay
        fade = 1 - sm((y - 1.4) / 0.9)
        cv2.circle(tgt, (int(X * 8), int(Y * 8)), int(s * 8 * (1.6 if surv[i] else 1.0)), float(br[i] * (0.35 + 0.65 * life) * fade), -1, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(lay, (0, 0), 1.0) + cv2.GaussianBlur(lay, (0, 0), 7) * 0.9)[..., None] * np.array([0.30, 0.95, 0.80]) * 0.6
    img += (cv2.GaussianBlur(gold, (0, 0), 1.2) * 1.5 + cv2.GaussianBlur(gold, (0, 0), 14) * 2.0)[..., None] * np.array([1.0, 0.8, 0.4])
    # the membrane: a disc in the plane y = 0 with a hex mesh, ripples where sparks burst
    if ma > 0:
        dirs_x = (xx - W / 2) / FOC; dirs_y = -(yy - 960) / FOC
        D = CF[None, None] + dirs_x[..., None] * CR + dirs_y[..., None] * CU
        sdist = -CAM[1] / np.minimum(D[..., 1], -1e-6)
        P = CAM + D * sdist[..., None]
        rr = np.hypot(P[..., 0], P[..., 2] + 0.2)
        disc = np.clip((1.55 - rr) / 0.35, 0, 1) * (D[..., 1] < 0)
        e = hexf(P[..., 0] + 0.02 * t, P[..., 2], 0.11)
        dist = np.clip(sdist / 3.2, 0.5, 2)
        mesh = np.exp(-e / (0.007 * dist)) * disc
        rip = np.zeros_like(rr)
        for (ix, iz, tc) in impacts:
            dtt = t - tc
            dd = np.hypot(P[..., 0] - ix, P[..., 2] - iz)
            rip += np.exp(-((dd - dtt * 0.6) / 0.03) ** 2) * (1 - dtt / 1.2) * disc
        lay2 = (mesh * 0.75 + disc * 0.06 + rip * 1.0) * ma * flare
        img += lay2[..., None] * np.array([1.0, 0.15, 0.07])
        for (ix, iz, tc) in impacts:                     # the bursts: a flash and sparks
            dtt = t - tc
            X, Y, Z = proj3(np.array([ix, 0.0, iz]))
            glow(img, X, Y, 6 + dtt * 30, (1.0, 0.35, 0.15), max(0.0, 1 - dtt / 0.5) * 0.9 * ma, core=max(0.0, 1 - dtt / 0.25) * 2)
    return tone(img, 1.0), dict(mem=ma)

# ------------------------------------------------------------------------------------------------ S: the steps
SLOT_R = 92
def slot(k):
    return 160 + k * 127, 1580 - k * 148
BIG_C, BIG_R = (540, 850), 340

def step_state(t):
    """per step: where it is (centre/flying/in its slot), its scale; and which step is named now"""
    out = []
    for i in range(7):
        a = STEP_T[i] - 0.35
        leave = (STEP_T[i + 1] - 0.62) if i < 6 else 46.55
        if t < a: out.append(None); continue
        if t < leave:
            e = 1 - (1 - min(1.0, (t - a) / 0.45)) ** 3
            out.append(('big', BIG_C[0], BIG_C[1], BIG_R * (0.55 + 0.45 * e), e)); continue
        f = ease((t - leave) / 0.55)
        sx, sy = slot(i)
        if f < 1:
            # a curved flight into the slot
            mx, my = lerp(BIG_C[0], sx, f), lerp(BIG_C[1], sy, f) - 120 * math.sin(math.pi * f)
            out.append(('fly', mx, my, lerp(BIG_R, SLOT_R, f), 1.0))
        else:
            out.append(('slot', sx, sy, SLOT_R, 1.0))
    return out

def ladder_path(img, upto, k=1.0, col=(0.35, 0.55, 0.9)):
    """the line through the slots, drawn up to step upto (float)"""
    lay = np.zeros((H, W), np.float32)
    for i in range(6):
        f = min(1.0, max(0.0, upto - i))
        if f <= 0: break
        (x0, y0), (x1, y1) = slot(i), slot(i + 1)
        cv2.line(lay, (int(x0 * 8), int(y0 * 8)), (int((x0 + (x1 - x0) * f) * 8), int((y0 + (y1 - y0) * f) * 8)), 1.0, 2, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(lay, (0, 0), 1.0) * 0.5 + cv2.GaussianBlur(lay, (0, 0), 8) * 0.6)[..., None] * np.asarray(col) * k

def shot_S(t, u):
    img = bg_space(13, 0.9, (0.003, 0.004, 0.012))
    st = step_state(t)
    done = sum(1 for s in st if s and s[0] == 'slot')
    ladder_path(img, max(0, done - 1) + (0.0), 0.9)
    lab = {'slots': []}
    bigs = []
    # empty windows waiting for their steps
    ea = sm((t - 31.6) / 0.6)
    for i, s in enumerate(st):
        if s is None or s[0] != 'slot':
            sx, sy = slot(i)
            ring(img, sx, sy, SLOT_R, (0.35, 0.45, 0.7), 0.25 * ea, w=2)
    for i, s in enumerate(st):
        if s is None: continue
        kind, x, y, r, e = s
        if kind == 'slot':
            porthole(img, icon_at(i, t, big=False), x, y, r, 1.0, RIM[i], glow_k=0.6)
            lab['slots'].append([i, x, y, r, 1.0])
        else:
            bigs.append((i, kind, x, y, r, e))
    # the barrier, searching up and down the stairs (46.8 - 50.6)
    ba = sm((t - 46.9) / 0.5) * (1 - sm((t - 50.3) / 0.5))
    if ba > 0:
        q = 2.6 + 2.2 * math.sin((t - 46.9) * 1.25) + 0.6 * math.sin((t - 46.9) * 3.1)
        i0 = int(min(5, max(0, math.floor(q)))); f = q - i0
        (x0, y0), (x1, y1) = slot(i0), slot(i0 + 1)
        cx, cy = lerp(x0, x1, f), lerp(y0, y1, f)
        d = np.array([x1 - x0, y1 - y0], float); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
        barrier(img, (cx - n[0] * 190, cy - n[1] * 190), (cx + n[0] * 190, cy + n[1] * 190), 46, t, ba)
        lab['bar'] = [cx, cy, ba]
    for i, kind, x, y, r, e in bigs:
        if kind == 'big':
            # a soft dark disc behind it so the ladder doesn't show through the glow
            porthole(img, icon_at(i, t, big=True), x, y, r, min(1.0, e * 1.6), RIM[i], glow_k=0.45)
            lab['name'] = [i, e if t < ((STEP_T[i + 1] - 0.62) if i < 6 else 46.55) - 0.15 else 0.0]
        else:
            porthole(img, icon_at(i, t, big=True), x, y, r, 1.0, RIM[i], glow_k=0.5)
    # hide the labels of the windows a large picture now covers
    for i, kind, x, y, r, e in bigs:
        for sl in lab['slots']:
            k_, sx, sy, sr, a = sl
            lx = sx + sr + 120 if k_ <= 3 else sx - sr - 120
            if math.hypot(lx - x, sy - y) < r + 60 or math.hypot(sx - x, sy - y) < r + sr:
                sl[4] = a * (1 - min(1.0, e if kind == 'big' else 1.0))
    return tone(img, 1.0), lab

# ------------------------------------------------------------------------------------------------ T: the timeline
AX_X, Y_NOW, Y_OLD = 200, 560, 1700
def gy(ga): return Y_NOW + (Y_OLD - Y_NOW) * ga / 4.5

def shot_T(t, u):
    img = bg_space(17, 0.7, (0.003, 0.004, 0.010))
    lab = {}
    # the head of the line: grows from 4.5 to 3.5, waits, crawls to ~1.9 by 61.6, then up to now after 68.6
    if t < 53.0: head = lerp(4.5, 3.5, ease((t - 50.9) / 1.8))
    elif t < 57.0: head = 3.5
    elif t < 61.7: head = lerp(3.5, 1.9, (t - 57.0) / 4.7)
    elif t < 68.6: head = 1.9
    else: head = lerp(1.9, 0.0, ease((t - 68.6) / 1.3))
    ta = sm((t - 50.85) / 0.4)
    # the whole line, faint, from the start: the bright part grows over it
    lay = np.zeros((H, W), np.float32)
    cv2.line(lay, (AX_X * 8, int(gy(4.5) * 8)), (AX_X * 8, int(gy(0) * 8)), 1.0, 2, cv2.LINE_AA, 3)
    for ga in (4.5, 4, 3, 2, 1, 0):
        cv2.line(lay, ((AX_X - 12) * 8, int(gy(ga) * 8)), ((AX_X + 12) * 8, int(gy(ga) * 8)), 1.0, 2, cv2.LINE_AA, 3)
    img += cv2.GaussianBlur(lay, (0, 0), 0.8)[..., None] * np.array([0.35, 0.40, 0.55]) * 0.35 * ta
    lay = np.zeros((H, W), np.float32)
    cv2.line(lay, (AX_X * 8, int(gy(4.5) * 8)), (AX_X * 8, int(gy(head) * 8)), 1.0, 3, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(lay, (0, 0), 1.0) * 0.6 + cv2.GaussianBlur(lay, (0, 0), 8) * 0.4)[..., None] * np.array([0.6, 0.7, 0.95]) * ta
    for ga in (4.5, 4, 3, 2, 1, 0):
        if ga >= head - 0.01:
            cv2.line(img, (AX_X - 14, int(gy(ga))), (AX_X + 14, int(gy(ga))), (0.25, 0.28, 0.35), 2, cv2.LINE_AA)
    glow(img, AX_X, gy(head), 9, (0.7, 0.85, 1.0), 0.8 * ta, core=2.0 * ta)
    # life: from 3.5 on, a green glow along the line with tiny dots (simple cells everywhere)
    if head <= 3.5:
        gl = np.zeros((H, W), np.float32)
        cv2.line(gl, (AX_X * 8, int(gy(3.5) * 8)), (AX_X * 8, int(gy(max(head, 0)) * 8)), 1.0, 7, cv2.LINE_AA, 3)
        rng = np.random.default_rng(4)
        for k in range(160):
            ga = rng.uniform(max(head, 0), 3.5)
            x = AX_X + 26 + rng.uniform(0, 1) ** 2 * 120
            cv2.circle(gl, (int(x * 8), int(gy(ga) * 8)), int(rng.uniform(1.0, 2.5) * 8), 0.5 * float(0.4 + 0.6 * math.sin(t * 2 + k) ** 2), -1, cv2.LINE_AA, 3)
        img += (cv2.GaussianBlur(gl, (0, 0), 1.0) * 0.5 + cv2.GaussianBlur(gl, (0, 0), 10) * 0.5)[..., None] * np.array([0.3, 1.0, 0.5]) * 0.6
    # the simple cells' window
    a1 = sm((t - 52.6) / 0.4)
    if a1 > 0:
        y1 = gy(3.5)
        ring(img, AX_X, y1, 14 + 120 * sm((t - 52.6) / 0.8), (0.3, 1.0, 0.6), (1 - sm((t - 52.6) / 0.8)) * 1.2, w=3)
        porthole(img, icon_at(2, t, big=False), 470, y1, 120 * (0.6 + 0.4 * a1), a1, RIM[2], glow_k=0.6)
        lab['p1'] = [470, y1, a1]
    # the long wait: a bracket 3.5 -> 1.9 with the count of years
    wa = sm((t - 57.2) / 0.5) * (1 - sm((t - 63.4) / 0.5))
    if wa > 0:
        lay = np.zeros((H, W), np.float32)
        yb0, yb1 = gy(3.5) - 130, gy(max(head, 1.9)) + 10
        if yb1 < yb0:
            cv2.line(lay, (760 * 8, int(yb0 * 8)), (760 * 8, int(yb1 * 8)), 1.0, 2, cv2.LINE_AA, 3)
            cv2.line(lay, (740 * 8, int(yb0 * 8)), (780 * 8, int(yb0 * 8)), 1.0, 2, cv2.LINE_AA, 3)
        img += cv2.GaussianBlur(lay, (0, 0), 0.8)[..., None] * np.array([0.6, 0.65, 0.8]) * wa * 0.7
        lab['wait'] = [760, (yb0 + yb1) / 2, wa, min(1.0, (3.5 - max(head, 1.9)) / 1.6)]
    # one flash: the complex cell
    a2 = sm((t - 61.7) / 0.35)
    if a2 > 0:
        y2 = gy(1.9)
        f = (t - 61.7)
        glow(img, AX_X, y2, 30, (1.0, 0.9, 0.7), max(0.0, 1.5 - f * 1.5), core=max(0.0, 3 - f * 4))
        ring(img, AX_X, y2, 14 + 180 * sm(f / 0.9), (1.0, 0.85, 0.6), (1 - sm(f / 0.9)) * 1.4, w=3)
        porthole(img, icon_at(3, t, big=False), 470, y2 - 10, 150 * (0.6 + 0.4 * a2), a2, RIM[3], glow_k=0.9)
        lab['p2'] = [470, y2 - 10, a2]
    # the filter on it
    fa = sm((t - 66.2) / 0.6)
    if fa > 0:
        yb = gy(1.9) + 175
        barrier(img, (60, yb), (1020, yb), 54, t, fa * (1 + 0.8 * math.exp(-((t - 66.6) / 0.3) ** 2)))
        lab['filt'] = [900, yb, fa]
    # us at the top
    ea = sm((t - 69.5) / 0.6)
    if ea > 0:
        e, a = EA.render(W, H, AX_X + 6, Y_NOW - 10, 52, lat0=35, lon0=30 + t * 3, sun=(-0.5, 0.4, 0.75), lights=0.6)
        img = img * (1 - a[..., None] * ea) + e * ea
        lab['us'] = [AX_X + 6, Y_NOW - 10, ea]
    # alone: the rest dims a little at the very end
    lab['axis'] = [AX_X, ta, head]
    return tone(img, 1.0), lab

# ------------------------------------------------------------------------------------------------ R: recap with Mars
def shot_R(t, u):
    img = bg_space(13, 0.9, (0.003, 0.004, 0.012))
    lab = {'slots': []}
    app = sm((t - 72.5) / 0.6)
    ladder_path(img, 6.0, 0.9 * app)
    # Mars, top left, with its green ping
    mx, my, mR = 250, 640, 120 * (0.7 + 0.3 * app)
    M = mars(img, mx, my, mR, 12, 70 + t * 2, sun=(-0.5, 0.4, 0.75), k=app)
    x, y, z = on_sphere(M, *JEZ)
    jx, jy = mx + x * mR, my - y * mR
    if z > 0:
        glow(img, jx, jy, 5, (0.3, 1.0, 0.4), 1.0 * app, core=2.0 * app)
        q = ((t - 72.5) * 0.8) % 1.0
        ring(img, jx, jy, 6 + q * 50, (0.3, 1.0, 0.4), (1 - q) * 0.6 * app, w=2)
    lab['mars'] = [mx, my, mR, app]
    easy = sm((t - 73.6) / 0.5)
    # a green link from Mars to the first three steps
    if easy > 0:
        lay = np.zeros((H, W), np.float32)
        for k in range(3):
            sx, sy = slot(k)
            cv2.line(lay, (int(mx * 8), int((my + mR) * 8)), (int(sx * 8), int((sy - SLOT_R) * 8)), 1.0, 1, cv2.LINE_AA, 3)
        img += (cv2.GaussianBlur(lay, (0, 0), 1.0) * 0.4 + cv2.GaussianBlur(lay, (0, 0), 6) * 0.3)[..., None] * np.array([0.3, 1.0, 0.45]) * easy * (1 - 0.6 * sm((t - 77.0) / 0.6))
    for i in range(7):
        sx, sy = slot(i)
        a = sm((t - 72.5 - i * 0.07) / 0.5)
        g = easy if i < 3 else 0.0
        rim = tuple(np.asarray(RIM[i]) * (1 - g) + np.array([0.3, 1.0, 0.45]) * g)
        porthole(img, icon_at(i, t, big=False), sx, sy, SLOT_R, a, rim, glow_k=0.6 + 1.2 * g)
        lab['slots'].append([i, sx, sy, SLOT_R, a, g])
    # the barrier ahead: between «розум» (5) and the stars (6); ghosts burst on it
    ba = sm((t - 77.1) / 0.6)
    (x5, y5), (x6, y6) = slot(5), slot(6)
    cx, cy = (x5 + x6) / 2, (y5 + y6) / 2
    d = np.array([x6 - x5, y6 - y5], float); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
    impacts = []
    gl = np.zeros((H, W), np.float32)
    for g_ in range(6):
        t0 = 79.9 + g_ * 0.35
        q = (t - t0) / 1.5
        if q < 0: continue
        pos = q * 5.5                              # along the stairs from step 0
        if pos >= 5.5:
            if t - (t0 + 1.5) < 1.2: impacts.append((cx, cy, t0 + 1.5))
            continue
        i0 = int(pos); f = pos - i0
        (ax, ay), (bx, by) = slot(i0), slot(i0 + 1)
        px, py = lerp(ax, bx, f) + 30 * math.sin(g_ * 2.1), lerp(ay, by, f) + 20 * math.cos(g_ * 1.3)
        cv2.circle(gl, (int(px * 8), int(py * 8)), 7 * 8, 1.0, -1, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(gl, (0, 0), 2) * 0.5 + cv2.GaussianBlur(gl, (0, 0), 12) * 0.8)[..., None] * np.array([0.7, 0.85, 1.0]) * 0.5
    if ba > 0:
        barrier(img, (cx - n[0] * 220, cy - n[1] * 220), (cx + n[0] * 220, cy + n[1] * 220), 34, t, ba, impacts)
        for (ix, iy, t0) in impacts:
            dt = t - t0
            glow(img, ix, iy, 10 + dt * 40, (1.0, 0.4, 0.2), max(0.0, 1 - dt / 0.5), core=max(0.0, 1 - dt / 0.3) * 2)
        lab['bar'] = [cx, cy, ba]
    return tone(img, 1.0), lab

# ------------------------------------------------------------------------------------------------ E: the Earth at night
def shot_E(t, u):
    img = bg_space(19, 1.0)
    R = lerp(560, 600, ease(u))
    e, a = EA.render(W, H, 540, 1380, R, lat0=40, lon0=-38 + t * 0.8, sun=(0.55, 0.25, -0.8), cloud_shift=t * 0.002, lights=1.2)
    img = img * (1 - a[..., None]) + e
    return tone(img, 1.0), {}

SHOTS = [('M', 0.0, 11.4, shot_M), ('G', 11.0, 16.4, shot_G), ('F', 16.0, 31.6, shot_F), ('S', 31.2, 50.9, shot_S),
         ('T', 50.5, 72.8, shot_T), ('R', 72.3, 83.2, shot_R), ('E', 82.7, DUR + 1, shot_E)]

def draw(i):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2]]
    outs = []
    for name, a, b, fn in act:
        img, lab = fn(t, (t - a) / (b - a))
        outs.append((name, a, b, img, lab))
    if len(outs) == 1:
        img = outs[0][3]; lab = dict(outs[0][4], shot=outs[0][0])
    else:
        (n0, a0, b0, i0, l0), (n1, a1, b1, i1, l1) = outs[0], outs[1]
        w = sm((t - a1) / (b0 - a1))
        img = i0 * (1 - w) + i1 * w
        lab = dict(l1 if w > 0.5 else l0, shot=n1 if w > 0.5 else n0, mix=w)
    img = img + (np.random.default_rng(i).random((H, W, 1), np.float32) - 0.5) / 255.0
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
    return i, F1.clean(lab)

def init():
    cv2.setNumThreads(1)

if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    os.makedirs(FR, exist_ok=True)
    lp = os.path.join(WK, 'labels.json')
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    todo = list(range(int(round(t0 * FPS)), int(round(t1 * FPS)), step))
    with Pool(workers, initializer=init) as p:
        for n, (i, lab) in enumerate(p.imap(draw, todo, chunksize=4)):
            labels[str(i)] = lab
            if n % 300 == 0: print(n, '/', len(todo), flush=True)
    json.dump(labels, open(lp, 'w'))
    print('done', len(todo))

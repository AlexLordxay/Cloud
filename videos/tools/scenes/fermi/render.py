# «Парадокс Фермі», ч. 1 — every frame (before the captions).
#   A  the Earth at night sending out radio; flying out — the bubble of our signals grows 1920 -> 2026 to ~100 ly among
#      the nearest stars; out again — the bubble is a speck in the Milky Way (NASA/JPL-Caltech/R. Hurt illustration)
#   B  Enrico Fermi (photo: US DOE, public domain), 1950, Los Alamos: «Ну і де всі?»
#   C  the Galaxy: 200–400 billion stars, billions of habitable planets (sparks), 13 billion years; a wave of settlers
#      spreading over it in a few million years (illustration); then nobody — «парадокс Фермі»
#   D  the Wow! signal: the radio waterfall, a narrow line; the printout (Big Ear / NAAPO, public domain); 6EQUJ5 as
#      bars over the 72 seconds; and then silence
#   E  where is everybody: the Great Filter, a rare Earth, the zoo, the dark forest (illustrations)
#   F  the four answers as the next parts; the Earth calling into the dark; the question
#   python3 render.py [workers] [from_s] [to_s] -> work/fermi/frames, work/fermi/labels.json
import json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'supermoon'))
import earth as EA
import moon as MO
import scenery as SC

WK = os.path.join(TOOLS, 'work', 'fermi'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 85.5, 1080, 1920

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease(x): x = min(1.0, max(0.0, x)); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, x): return a + (b - a) * x
def win(t, a, b, d=0.5): return sm((t - a) / d) * (1 - sm((t - b + d) / d))

def tone(x, e=1.0):
    y = x * e; y = y / (1 + y * 0.35)
    return np.clip(y, 0, 1) ** (1 / 2.2)

_A = {}
def asset(name):
    if name not in _A:
        if name == 'galaxy':
            im = Image.open(os.path.join(TOOLS, 'scenes', 'real_motion', 'assets', 'milkyway_pia10748.jpg')).convert('RGB')
            _A[name] = (np.asarray(im, np.float32) / 255.0) ** 2.2
        elif name == 'fermi':
            im = Image.open(os.path.join(HERE, 'assets', 'Enrico_Fermi_1943-49.jpg')).convert('L')
            _A[name] = (np.asarray(im, np.float32) / 255.0) ** 2.2
        elif name == 'wow':
            im = Image.open(os.path.join(HERE, 'assets', 'Wow_signal.jpg')).convert('RGB')
            _A[name] = (np.asarray(im, np.float32) / 255.0) ** 2.2
    return _A[name]

def stars_bg(seed=3, n=1100, k=1.0):
    key = ('stars', seed, n)
    if key not in _A:
        rng = np.random.default_rng(seed)
        lay = np.zeros((H, W, 3), np.float32)
        for _ in range(n):
            x, y = rng.uniform(0, W), rng.uniform(0, H); b = rng.uniform(0, 1) ** 6
            c = np.array([0.8, 0.88, 1.0]) if rng.random() < 0.6 else np.array([1.0, 0.86, 0.68])
            cv2.circle(lay, (int(x * 8), int(y * 8)), int(5 + 9 * b), tuple(float(v) for v in c * (0.005 + 0.15 * b)), -1, cv2.LINE_AA, 3)
        _A[key] = cv2.GaussianBlur(lay, (0, 0), 0.7) + np.array([0.0005, 0.0008, 0.0020], np.float32)
    return _A[key] * k

def glow(img, x, y, r, col, k=1.0, core=0.0):
    yy, xx = np.ogrid[0:H, 0:W]
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    g = np.exp(-d2 / (2 * r * r)) * k
    if core: g = g + np.exp(-d2 / (2 * (r * 0.15) ** 2)) * core
    img += g[..., None] * np.asarray(col, np.float32)

def paste_earth(img, cx, cy, R, t, **kw):
    e, a = EA.render(W, H, cx, cy, R, **kw)
    img[:] = img * (1 - a[..., None]) + e

def rings(img, cx, cy, R0, t, period=0.9, span=3.0, col=(0.35, 0.7, 1.0), k=1.0):
    """radio waves leaving the planet: thin glowing shells growing and fading"""
    lay = np.zeros((H, W), np.float32)
    n = int(span / period) + 2
    for i in range(n):
        f = ((t / period) - i) % n / n * (span / period) / (span / period)
        ph = ((t + i * period) % span) / span
        r = R0 * (1.02 + 2.6 * ph)
        a = (1 - ph) ** 1.5 * k
        cv2.circle(lay, (int(cx * 8), int(cy * 8)), int(r * 8), float(a), 2, cv2.LINE_AA, 3)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.2) * 0.7 + cv2.GaussianBlur(lay, (0, 0), 6) * 1.2
    img += lay[..., None] * np.asarray(col, np.float32) * 0.35

# ---------------------------------------------------------------- the local stars and the galaxy, one zoom
# world coordinates: light years, the Sun at (0, 0), the galaxy's centre at (0, -26000) (up the screen)
G_PX = 23.0                                    # ly per source px in PIA10748 (the Sun 26 000 ly from the centre)
SUN_SRC = (0.5 * 4800, 0.735 * 4800)
def local_stars():
    if 'local' not in _A:
        rng = np.random.default_rng(12)
        n = 9000
        r = 10 ** rng.uniform(0.6, 3.9, n)                      # 4..8000 ly: stars at every zoom on the way out
        th = rng.uniform(0, 2 * math.pi, n)
        P = np.stack([r * np.cos(th), r * np.sin(th) * (1.0 - 0.45 * (r > 1500))], 1)
        mag = rng.uniform(0, 1, n) ** 4
        col = np.where(rng.random(n)[:, None] < 0.55, np.array([[1.0, 0.85, 0.65]]), np.array([[0.8, 0.88, 1.0]]))
        _A['local'] = (P, mag, col)
    return _A['local']

GC_SRC = (SUN_SRC[0], SUN_SRC[1] - 26000 / G_PX)                # the galaxy's centre in the picture
def to_screen(P, k, cx, cy, rot=0.0):
    """world points (ly, the Sun at 0) -> screen, the galaxy turned by rot degrees about its centre"""
    px = P[:, 0] / G_PX + SUN_SRC[0] - GC_SRC[0]; py = P[:, 1] / G_PX + SUN_SRC[1] - GC_SRC[1]
    c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    qx, qy = c * px - s_ * py + GC_SRC[0], s_ * px + c * py + GC_SRC[1]
    vx, vy = cx / G_PX + SUN_SRC[0], cy / G_PX + SUN_SRC[1]
    sc = k * G_PX
    return W / 2 + (qx - vx) * sc, H / 2 + (qy - vy) * sc

def space_view(t, k, cx, cy, bubble_ly, bub_alpha=1.0, gal_alpha=None, label=True, rot=0.0):
    """k: px per ly; (cx, cy): the view's centre in ly; the radio bubble of radius bubble_ly round the Sun"""
    img = stars_bg(5, 700, 0.7).copy()
    # the galaxy picture (fades in as we go out, only once it isn't blown up past ~1.6x)
    ga = sm((math.log(0.07) - math.log(k)) / 0.9) if gal_alpha is None else gal_alpha
    if ga > 0:
        G = asset('galaxy')
        s = k * G_PX                                           # output px per source px
        X = (np.arange(W, dtype=np.float32) - W / 2) / s + cx / G_PX + SUN_SRC[0]
        Y = (np.arange(H, dtype=np.float32) - H / 2) / s + cy / G_PX + SUN_SRC[1]
        mx, my = np.meshgrid(X, Y)
        if rot:
            c, s_ = math.cos(math.radians(-rot)), math.sin(math.radians(-rot))
            dx, dy = mx - GC_SRC[0], my - GC_SRC[1]
            mx, my = c * dx - s_ * dy + GC_SRC[0], s_ * dx + c * dy + GC_SRC[1]
        src = G if s >= 0.6 else cv2.GaussianBlur(G, (0, 0), 0.5 / s)
        gi = cv2.remap(src, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        gi = gi * (gi / (gi + 0.06)) ** 0.5                      # deeper darks between the arms (less milky)
        img = img * (1 - ga * 0.6) + gi * ga * 0.85
    # the local stars (fade out as we go out)
    la = sm((math.log(k) - math.log(0.02)) / 1.0)
    if la > 0:
        P, mag, col = local_stars()
        lay = np.zeros((H, W, 3), np.float32)
        xs = W / 2 + (P[:, 0] - cx) * k; ys = H / 2 + (P[:, 1] - cy) * k
        rr = np.hypot(P[:, 0], P[:, 1])
        # each star shows while its distance on the screen is sensible (not a smear in the middle, not off the frame)
        vis = np.clip(rr * k / 25.0, 0, 1) * np.clip((2500 - rr * k) / 1500, 0, 1) * np.clip(rr * k / 450.0, 0.12, 1.0)   # no false cluster in the middle
        ok = (xs > -10) & (xs < W + 10) & (ys > -10) & (ys < H + 10) & (vis > 0.02)
        for x, y, m, c, v in zip(xs[ok], ys[ok], mag[ok], col[ok], vis[ok]):
            cv2.circle(lay, (int(x * 8), int(y * 8)), int(6 + 14 * m), tuple(float(q) for q in c * (0.03 + 0.5 * m) * v), -1, cv2.LINE_AA, 3)
        lay = cv2.GaussianBlur(lay, (0, 0), 0.8) + cv2.GaussianBlur(lay, (0, 0), 4) * 0.5
        img += lay * la
    # the bubble of our radio signals
    bxs, bys = to_screen(np.zeros((1, 2)), k, cx, cy, rot); bx, by = float(bxs[0]), float(bys[0])
    rb = bubble_ly * k
    if bub_alpha > 0:
        if rb > 3:
            yy, xx = np.ogrid[0:H, 0:W]
            d = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2) / rb
            shell = np.exp(-((d - 1) / 0.015) ** 2) * 0.5 + np.clip(1 - d, 0, 1) ** 0.5 * 0.05 * (d < 1)
            shell += np.exp(-np.clip(d - 1, 0, None) / 0.05) * 0.06
            img += (shell * bub_alpha)[..., None] * np.array([0.25, 0.6, 1.0], np.float32)
        glow(img, bx, by, max(4.0, min(rb, 30)), (0.3, 0.65, 1.0), 0.5 * bub_alpha, core=2.0 * bub_alpha)
    return img, dict(bubble=[bx, by, rb], k=k)

# ---------------------------------------------------------------- A: the radio bubble
def shot_A(t, u):
    lab = {}
    if t < 5.6:
        img = stars_bg(3, 1100, 1.0).copy()
        z = 1.0 + 0.10 * ease(t / 5.6)
        R = 400 * z * (1 - 0.92 * sm((t - 4.9) / 0.9) ** 1.5)
        cx, cy = 540, 960
        rings(img, cx, cy, R, t, period=0.55, span=2.2, k=1.0)
        paste_earth(img, cx, cy, R, t, lat0=38, lon0=24 + t * 1.2, sun=(0.9, 0.25, -0.25), cloud_shift=t * 0.004)
        out = tone(img, 1.0)
        if t > 4.9:
            sv, _ = space_view(t, 600.0, 0, 0, 0.6, 1.0)
            out = out * (1 - sm((t - 4.9) / 0.7)) + tone(sv) * sm((t - 4.9) / 0.7)
        return out, dict(earth=[cx, cy, R], year=1920)
    # the bubble grows: 1920 -> 2026 while we fly out; then out to the whole galaxy
    yr = 1920 + 106 * ease((t - 5.4) / 3.4)
    bub = (yr - 1920) * 1.0
    if t < 9.0:
        k = math.exp(lerp(math.log(9.0), math.log(3.6), ease((t - 5.0) / 4.0)))
        cx, cy = 0.0, 0.0
    else:
        x = ease((t - 9.0) / 3.2)
        k = math.exp(lerp(math.log(3.6), math.log(0.0105), x))
        cx, cy = 0.0, lerp(0, -21000, ease((t - 10.0) / 2.2))
    img, lab = space_view(t, k, cx, cy, bub)
    lab['year'] = yr
    return tone(img, 1.0), lab

# ---------------------------------------------------------------- B: Fermi
def shot_B(t, u):
    img = np.zeros((H, W, 3), np.float32)
    F = asset('fermi'); fh, fw = F.shape
    z = 1.0 + 0.10 * ease(u)
    s = (H * 0.78 / fh) * z
    cx, cy = fw * 0.5, fh * 0.42
    X = (np.arange(W, dtype=np.float32) - W / 2) / s + cx
    Y = (np.arange(H, dtype=np.float32) - H * 0.44) / s + cy
    mx, my = np.meshgrid(X, Y)
    p = cv2.remap(F, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    inside = cv2.remap(np.ones_like(F), mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    # soft edges, a warm sepia, a vignette; behind: the faint Galaxy
    yy, xx = np.ogrid[0:H, 0:W]
    v = np.clip(1.25 - (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.44) / (H * 0.42)) ** 2), 0, 1)
    edge = cv2.GaussianBlur(inside, (0, 0), 30) * v
    sep = p[..., None] * np.array([1.0, 0.92, 0.80], np.float32) * 0.9
    bg, _ = space_view(t, 0.0105, 0, -21000, 100, 0.0, gal_alpha=0.6)
    img = bg * 0.5 * (1 - edge[..., None]) + sep * edge[..., None]
    q = sm((t - 18.4) / 0.6)                                    # «Ну і де всі?» — the photo dims
    img *= (1 - 0.55 * q)
    return tone(img, 1.0), {}

# ---------------------------------------------------------------- C: the Galaxy, the planets, the settlers
def galaxy_points(n, seed):
    key = ('gpts', n, seed)
    if key not in _A:
        G = asset('galaxy'); lum = cv2.resize(G.mean(axis=2), (600, 600), interpolation=cv2.INTER_AREA)
        p = (lum ** 1.3).ravel(); p /= p.sum()
        rng = np.random.default_rng(seed)
        idx = rng.choice(p.size, n, p=p)
        ys, xs = np.divmod(idx, 600)
        X = (xs + rng.uniform(0, 1, n)) * 8 - SUN_SRC[0]; Y = (ys + rng.uniform(0, 1, n)) * 8 - SUN_SRC[1]
        _A[key] = np.stack([X * G_PX, Y * G_PX], 1)            # light years, the Sun at 0
    return _A[key]

def settle_net():
    if 'net' not in _A:
        P = galaxy_points(1400, 8)
        start = int(np.argmin((P[:, 0] + 30000) ** 2 + (P[:, 1] + 30000) ** 2))   # a star out in a far arm
        # spread by nearest neighbours (a Prim-like growth): each new world settled from the nearest settled one
        n = len(P); done = np.zeros(n, bool); done[start] = True
        dist = np.hypot(*(P - P[start]).T); par = np.full(n, start); tt = np.zeros(n)
        order = [start]
        for _ in range(n - 1):
            d = np.where(done, np.inf, dist); j = int(np.argmin(d))
            done[j] = True; order.append(j); tt[j] = tt[par[j]] + d[j]
            nd = np.hypot(*(P - P[j]).T); upd = (~done) & (nd < dist)
            dist[upd] = nd[upd]; par[upd] = j
        tt = tt / tt.max()
        _A['net'] = (P, par, tt, start)
    return _A['net']

GAL_K = 0.0105; GAL_C = (0.0, -21000.0)
def shot_C(t, u):
    rotd = (t - 20.0) * 0.45                                    # a slow turn
    k = GAL_K * (1 + 0.04 * ease(u))
    img, lab = space_view(t, k, GAL_C[0], GAL_C[1], 100, 0.0, gal_alpha=1.0, rot=rotd)
    def scr(P):
        return to_screen(P, k, GAL_C[0], GAL_C[1], rotd)
    # billions of habitable planets: sparks appearing over the disc
    a1 = win(t, 23.2, 27.6, 0.6)
    if a1 > 0:
        P = galaxy_points(1600, 4); xs, ys = scr(P)
        rng = np.random.default_rng(2); ph = rng.uniform(0, 1, len(P))
        on = np.clip((t - 23.2 - ph * 2.2) / 0.4, 0, 1)
        lay = np.zeros((H, W), np.float32)
        for x, y, o, p_ in zip(xs, ys, on, ph):
            if o <= 0: continue
            b = o * (0.6 + 0.4 * math.sin(t * 5 + p_ * 30))
            cv2.circle(lay, (int(x * 8), int(y * 8)), 22, float(b), -1, cv2.LINE_AA, 3)
        lay = cv2.GaussianBlur(lay, (0, 0), 1.0) + cv2.GaussianBlur(lay, (0, 0), 6) * 1.2
        img += (lay * a1)[..., None] * np.array([0.25, 1.0, 0.55], np.float32) * 1.4
    # the settlers: a wave from one far star over the whole Galaxy
    a2 = win(t, 29.6, 34.6, 0.6)
    if a2 > 0:
        P, par, tt, s0 = settle_net(); xs, ys = scr(P)
        f = ease((t - 30.0) / 3.6) * 1.02
        lay = np.zeros((H, W), np.float32); nodes = np.zeros((H, W), np.float32)
        for j in range(len(P)):
            if tt[j] > f or j == s0: continue
            i = par[j]
            g = min(1.0, (f - tt[j]) / 0.05)
            x0, y0 = xs[i], ys[i]; x1, y1 = xs[j], ys[j]
            cv2.line(lay, (int(x0 * 8), int(y0 * 8)), (int((x0 + (x1 - x0) * g) * 8), int((y0 + (y1 - y0) * g) * 8)), 0.9, 2, cv2.LINE_AA, 3)
            if g >= 1: cv2.circle(nodes, (int(x1 * 8), int(y1 * 8)), 18, 1.0, -1, cv2.LINE_AA, 3)
        cv2.circle(nodes, (int(xs[s0] * 8), int(ys[s0] * 8)), 30, 1.0, -1, cv2.LINE_AA, 3)
        lay = cv2.GaussianBlur(lay, (0, 0), 0.7) + cv2.GaussianBlur(nodes, (0, 0), 1.2) + cv2.GaussianBlur(nodes, (0, 0), 6) * 0.6
        img += (lay * a2)[..., None] * np.array([1.0, 0.72, 0.35], np.float32) * 1.3
        lab['settle'] = f
    # «Але ми не бачимо нікого»: the Galaxy dims, quiet
    q = sm((t - 34.4) / 1.4)
    img *= (1 - 0.45 * q)
    bxs, bys = scr(np.zeros((1, 2))); bx, by = float(bxs[0]), float(bys[0])
    if 34.4 < t < 38.8:
        glow(img, bx, by, 5, (0.3, 0.65, 1.0), 0.6 * sm((t - 34.6) / 0.6), core=2.5 * sm((t - 34.6) / 0.6))
        lab['sun'] = [bx, by]
    return tone(img, 1.0), lab

# ---------------------------------------------------------------- D: Wow!
def waterfall(t, line_t=41.3):
    """a radio waterfall: noise scrolling down, frequency across; a narrow line appears at line_t"""
    rng = np.random.default_rng(int(t * 30))
    rows = 160
    key = 'wf'
    if key not in _A:
        r0 = np.random.default_rng(1)
        _A[key] = r0.random((4000, 120)).astype(np.float32)
    base = _A[key]
    off = int(t * 60) % (base.shape[0] - rows)
    noise = base[off:off + rows].copy()
    # the line: a narrow channel, strongest for a moment (the 72-s pass), at column 74
    ts = t - (np.arange(rows)[::-1] / 60.0)                      # the time of each row (newest at the top)
    amp = np.clip(np.exp(-((ts - (line_t + 1.4)) / 0.9) ** 2), 0, 1) * (ts > line_t)
    noise[:, 73:76] += amp[:, None] * np.array([0.8, 2.2, 0.8])[None, :]
    return cv2.GaussianBlur(noise, (0, 0), 0.6)

def shot_D(t, u):
    img = np.zeros((H, W, 3), np.float32) + np.array([0.002, 0.003, 0.006], np.float32)
    lab = {}
    if t < 45.9:
        wf = cv2.resize(waterfall(t), (W, H), interpolation=cv2.INTER_LINEAR)
        yy = np.linspace(0, 1, H)[:, None]
        fadev = np.clip(np.minimum(yy / 0.18, (1 - yy) / 0.25), 0, 1)
        noise = np.clip(wf, 0, 1.2) ** 2.2
        c = np.stack([noise * 0.012, noise * 0.030, noise * 0.065], -1) * fadev[..., None]
        line = np.clip(wf - 1.15, 0, None)
        c += (cv2.GaussianBlur(line, (0, 0), 2) * 0.35 + line * 0.25)[..., None] * np.array([0.35, 1.0, 0.45], np.float32) * fadev[..., None]
        img += c * win(t, 38.6, 47.0, 0.6)
        lab['wf'] = [0, H]
        out = tone(img, 1.0)
    else:
        out = tone(img, 1.0)
    # the printout: slides in, the camera closes on the circled 6EQUJ5
    a = sm((t - 45.6) / 0.8) * (1 - sm((t - 50.2) / 0.6))
    if a > 0:
        Wp = asset('wow'); ph, pw = Wp.shape[:2]
        z = lerp(1.0, 2.2, ease((t - 45.8) / 4.0))
        s = W / pw * 1.0 * z
        tx, ty = lerp(pw * 0.5, pw * 0.45, ease((t - 45.8) / 4.0)), lerp(ph * 0.5, ph * 0.40, ease((t - 45.8) / 4.0))
        X = (np.arange(W, dtype=np.float32) - W / 2) / s + tx; Y = (np.arange(H, dtype=np.float32) - H / 2) / s + ty
        mx, my = np.meshgrid(X, Y)
        p = cv2.remap(Wp, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        ins = cv2.remap(np.ones(Wp.shape[:2], np.float32), mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        ins = cv2.GaussianBlur(ins, (0, 0), 6)
        pt = tone(p * 0.9, 1.0)
        out = out * (1 - (ins * a)[..., None]) + pt * (ins * a)[..., None]
    # the bars: 6 E Q U J 5 — the intensity over the 72 seconds (each character = 12 s)
    b = sm((t - 50.0) / 0.6)
    if b > 0:
        lay = np.zeros((H, W, 3), np.float32)
        vals = [6, 14, 26, 30, 19, 5]
        f = ease((t - 50.3) / 2.6)
        x0, x1, yb = 150, 930, 1250
        n_on = f * 6
        for i, v in enumerate(vals):
            g = np.clip(n_on - i, 0, 1)
            if g <= 0: continue
            xa = x0 + (x1 - x0) * i / 6 + 14; xb = x0 + (x1 - x0) * (i + 1) / 6 - 14
            top = yb - v / 30 * 520 * g
            cv2.rectangle(lay, (int(xa), int(top)), (int(xb), yb), (0.12, 0.55, 0.30), -1, cv2.LINE_AA)
        # after the pass: the flat line runs on — silence
        g2 = sm((t - 52.6) / 1.2)
        cv2.line(lay, (x1, yb), (int(x1 + (W - x1) * g2), yb), (0.10, 0.35, 0.20), 3, cv2.LINE_AA)
        cv2.line(lay, (x0 - 20, yb), (x1, yb), (0.10, 0.35, 0.20), 3, cv2.LINE_AA)
        lay = lay + cv2.GaussianBlur(lay, (0, 0), 12) * 0.6
        bg = np.zeros((H, W, 3), np.float32) + np.array([0.002, 0.003, 0.006], np.float32)
        out = out * (1 - b) + tone(bg + lay * 1.5, 1.0) * b
        lab['bars'] = dict(x0=x0, x1=x1, yb=yb, f=f)
    return out, lab

# ---------------------------------------------------------------- E: the answers
def shot_E0(t, u):
    img, lab = space_view(t, GAL_K, GAL_C[0], GAL_C[1], 100, 0.0, gal_alpha=0.75)
    return tone(img * 0.7, 1.0), {}

def shot_filter(t, u):
    """the Great Filter: sparks of life falling through five barriers; at each, most go out; one barrier glows red"""
    img = stars_bg(7, 500, 0.5).copy()
    lay = np.zeros((H, W), np.float32); bars = np.zeros((H, W, 3), np.float32)
    ys = [520, 760, 1000, 1240, 1480]
    for i, y in enumerate(ys):
        col = (0.9, 0.25, 0.18) if i == 3 else (0.25, 0.35, 0.55)
        w_ = 380 - i * 40
        cv2.line(bars, (540 - w_, y), (540 + w_, y), col, 4, cv2.LINE_AA)
    rng = np.random.default_rng(9)
    n = 260
    x0 = rng.uniform(220, 860, n); t0 = rng.uniform(0, 4.5, n); surv = rng.uniform(0, 1, n)
    passes = np.searchsorted(np.cumprod([0.55, 0.45, 0.35, 0.10, 0.5]) [::-1] * 0 + 0, 0)   # (unused)
    keep = [0.55, 0.45, 0.35, 0.08, 0.5]
    for x, a0, s in zip(x0, t0, surv):
        tt = t - 55.4 - a0
        if tt < 0: continue
        y = 300 + tt * 260
        # how far it gets: it dies at the first barrier it fails
        lim = 2000; p = 1.0
        for i, yb in enumerate(ys):
            p *= keep[i]
            if s > p: lim = yb; break
        if y > lim + 40: continue
        fade = 1.0 if y < lim else max(0.0, 1 - (y - lim) / 40)
        xx = x + (540 - x) * min(1, (y - 300) / 1500) * 0.6
        cv2.circle(lay, (int(xx * 8), int(y * 8)), 26, float(fade), -1, cv2.LINE_AA, 3)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.2) + cv2.GaussianBlur(lay, (0, 0), 6) * 0.7
    img += lay[..., None] * np.array([0.35, 0.85, 1.0], np.float32) * 0.5
    img += bars * 0.5 + cv2.GaussianBlur(bars, (0, 0), 10) * 0.6
    return tone(img, 1.0), dict(filter_ys=ys)

def shot_rare(t, u):
    """a rare Earth: the Earth with its big Moon, the Sun's light from the side"""
    img = stars_bg(11, 900, 0.8).copy()
    R = 330 * (1 + 0.05 * ease(u))
    paste_earth(img, 600, 980, R, t, lat0=20, lon0=-20 + t * 2.0, sun=(-0.85, 0.2, 0.5), cloud_shift=t * 0.003, lights=0.6)
    m, a = MO.render(W, H, 210, 560, R * 0.27, phase=55, sun_dir=180, relief=1.5, gain=1.8)
    img[:] = img * (1 - a[..., None]) + m
    return tone(img, 1.0), {}

def shot_zoo(t, u):
    """the zoo: the Earth under a glass dome; faint lights of watchers round it in the dark"""
    img = stars_bg(13, 500, 0.4).copy()
    R = 250
    cx, cy = 540, 1050
    paste_earth(img, cx, cy, R, t, lat0=25, lon0=40 + t * 2.0, sun=(0.6, 0.4, 0.7), cloud_shift=t * 0.003, lights=0.8)
    # the glass: a big sphere, a rim, two soft reflections
    yy, xx = np.ogrid[0:H, 0:W]
    RG = 430
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / RG
    rim = np.exp(-((d - 1) / 0.012) ** 2) * 0.35 + np.clip(d, 0, 1) ** 8 * 0.05 * (d < 1)
    refl = np.exp(-(((xx - (cx - 200)) / 90.0) ** 2 + ((yy - (cy - 230)) / 150.0) ** 2)) * 0.06
    img += (rim + refl)[..., None] * np.array([0.6, 0.8, 1.0], np.float32)
    # the watchers: dim pairs of lights far round
    rng = np.random.default_rng(5)
    for i in range(9):
        a_ = rng.uniform(0, 2 * math.pi); rr = rng.uniform(620, 900)
        x, y = cx + rr * math.cos(a_), cy + rr * math.sin(a_) * 0.9
        on = sm((t - 63.8 - i * 0.25) / 0.5) * (0.6 + 0.4 * math.sin(t * 2 + i))
        if 0 < x < W and 0 < y < H:
            glow(img, x - 6, y, 3, (1.0, 0.75, 0.35), 0.0, core=0.0)
            for dx in (-7, 7):
                glow(img, x + dx, y, 2.2, (1.0, 0.8, 0.4), 0.8 * on, core=0.0)
    return tone(img, 1.0), {}

def shot_forest(t, u):
    """the dark forest: a winter forest at night under the stars; the stars go out one by one; one small light below"""
    y = np.linspace(0, 1, H)[:, None, None]
    img = (np.array([0.0025, 0.004, 0.012]) * (1 - y) + np.array([0.012, 0.014, 0.026]) * y).astype(np.float32) * np.ones((1, W, 1), np.float32)
    rng = np.random.default_rng(17)
    lay = np.zeros((H, W, 3), np.float32)
    n = 420
    xs = rng.uniform(0, W, n); ys = rng.uniform(0, 1250, n); b = rng.uniform(0, 1, n) ** 3; off = rng.uniform(67.4, 72.0, n)
    for x, yy_, bb, o in zip(xs, ys, b, off):
        a = 1 - sm((t - o) / 0.4) * (0.85 if bb < 0.6 else 0.6)
        cv2.circle(lay, (int(x * 8), int(yy_ * 8)), int(5 + 10 * bb), (0.9 * a * (0.03 + 0.4 * bb), 0.92 * a * (0.03 + 0.4 * bb), a * (0.03 + 0.4 * bb)), -1, cv2.LINE_AA, 3)
    img += cv2.GaussianBlur(lay, (0, 0), 0.8) + cv2.GaussianBlur(lay, (0, 0), 4) * 0.4
    SC.compose(img, 1420, 33, (0.014, 0.016, 0.030), scale=3.0, snow_k=0.45)
    # one small warm light in the dark below the trees (us)
    glow(img, 640, 1470, 14, (1.0, 0.7, 0.35), 0.5 * (0.85 + 0.15 * math.sin(t * 7)), core=1.6)
    return tone(img, 1.2), {}

def shot_grid(t, u):
    """the four answers side by side (stills of their shots), the next parts"""
    key = 'gridtiles'
    if key not in _A:
        tiles = []
        for fn, tt in ((shot_filter, 58.2), (shot_rare, 62.2), (shot_zoo, 65.5), (shot_forest, 70.0)):
            im, _ = fn(tt, 0.5)
            tiles.append(cv2.resize(im[160:1760], (460, 682), interpolation=cv2.INTER_AREA))
        _A[key] = tiles
    out = np.zeros((H, W, 3), np.float32) + 0.02
    pos = [(60, 440), (560, 440), (60, 1150), (560, 1150)]
    for i, ((x, y), tile) in enumerate(zip(pos, _A[key])):
        a = sm((t - 73.0 - i * 0.25) / 0.5)
        out[y:y + 682, x:x + 460] = out[y:y + 682, x:x + 460] * (1 - a) + tile * a
    return out, dict(tiles=pos)

def shot_F(t, u):
    img = stars_bg(3, 1100, 0.8).copy()
    R = 300 * (1 - 0.15 * ease(u))
    cx, cy = 540, 1000
    rings(img, cx, cy, R, t, period=0.6, span=3.0, k=0.9)
    paste_earth(img, cx, cy, R, t, lat0=38, lon0=24 + t * 1.2, sun=(0.9, 0.25, -0.25), cloud_shift=t * 0.004)
    return tone(img, 1.0), {}

SHOTS = [('A', 0.0, 12.9, shot_A), ('B', 12.4, 20.3, shot_B), ('C', 19.9, 38.9, shot_C), ('D', 38.5, 54.4, shot_D),
         ('E0', 54.0, 55.9, shot_E0), ('filter', 55.5, 61.1, shot_filter), ('rare', 60.7, 63.8, shot_rare),
         ('zoo', 63.4, 67.0, shot_zoo), ('forest', 66.6, 73.3, shot_forest), ('grid', 72.9, 76.9, shot_grid),
         ('F', 76.5, DUR, shot_F)]

def draw(i):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2] or (s[0] == 'F' and t >= s[1])]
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
    return i, clean(lab)

def clean(v):
    if isinstance(v, dict): return {k: clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)): return [clean(x) for x in v]
    if isinstance(v, (bool, np.bool_)): return bool(v)
    if isinstance(v, (int, float, np.floating, np.integer)): return float(v)
    return v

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

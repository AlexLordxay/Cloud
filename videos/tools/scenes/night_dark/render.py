# «Чому вночі небо чорне» — every frame (1080x1920, 30 fps). Video time = the voice's own time + 0.2 s.
# Shots overlap by ~0.4 s and dissolve into each other (no dips to black). Each shot returns a display image (0..1)
# and labels for captions.py (screen positions of things it names).
#   A HOOK     0–5.45     flying through a field of galaxies (procedural): «мільярди галактик, у кожній мільярди зір»
#   B LAND1    4.85–9.45  the Carpathian lake at night (geminids plate): «То чому ж уночі небо чорне?»
#   C KEPLER   9.0–17.55  the real sky (ESO panorama), turning into an old engraved star atlas; the years roll back to 1610
#   D FOREST   17.2–22.55 an endless birch forest at night (ray caster); the top-down map: every sightline ends in a trunk
#   E SHELLS   22.1–30.95 the same map in space: stars everywhere; every sightline ends in a star
#   F GLOW     30.55–39.2 the lake again, the sky fills with suns edge to edge (as it would be): Olbers' paradox
#   G AGE      38.8–44.75 the suns go out; a beginning: the universe grows from a point, the cosmic web (13.8 bn years)
#   H HORIZON  44.35–48.85 top-down: the light from the far galaxies hasn't reached us yet
#   I REDSHIFT 48.45–57.2 the universe stretches: a light wave from a galaxy to the Earth reddens and goes invisible
#   J LAND2    56.8–60.75 the lake: «небо насправді не чорне»
#   K MICRO    60.35–66.6 the sky in microwaves: a smooth glow everywhere, then its faint pattern (WMAP map, NASA)
#   L WMAP     66.2–69.4  the whole-sky map on a sphere: the afterglow of the Big Bang
#   M HORN     69.0–75.75 the horn antenna at Holmdel, 1964 (drawn): Penzias and Wilson; Nobel 1978
#   N TV       75.35–84.45 an old TV between channels: the snow; ~1 % of it is the Big Bang's echo
#   O OUTRO    84.05–95.6 from the snow to the stars, back over the lake; the question; the end card
#   python3 render.py [workers] [frame …]  |  python3 render.py still t1 t2 …
import math, os, sys, json
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'sun_imagine')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'apophis'))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'geminids')); sys.path.insert(0, HERE)
import common as CM
from common import sm, lerp, nrm, ease, cam_dir, project, rot_axis, W, H, FPS
from fx import glow_lines, glow_dot, post
import sky as SK
import gal as GL
import forest as FO

WORK = os.path.join(TOOLS, 'work', 'night_dark'); OUT = os.path.join(WORK, 'frames')
CFG = json.load(open(os.path.join(HERE, 'scene.json'))); DUR = CFG['duration']

def ramp(t, a, b): return sm((t - a) / (b - a)) if b != a else float(t >= a)
def win(t, a, b, d=0.4): return min(ramp(t, a - d, a), 1 - ramp(t, b, b + d))

def tone(img, expo=1.0, sat=1.0, bloom=0.4, thr=1.0, vig=0.18):
    y = post(img, expo=expo, thr=thr, bk=bloom, vig=vig)
    if sat != 1.0:
        l = y.mean(axis=2, keepdims=True); y = np.clip(l + (y - l) * sat, 0, 1)
    return np.clip(y, 0, 1)

def blend_disp(a, b, k):
    return a * (1 - k) + b * k

def fill_circle(img, x, y, r, col, a=1.0):
    pad = int(r + 3)
    x0, x1 = max(0, int(x - pad)), min(img.shape[1], int(x + pad + 1)); y0, y1 = max(0, int(y - pad)), min(img.shape[0], int(y + pad + 1))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    m = np.clip(r + 0.5 - np.hypot(xx - x, yy - y), 0, 1) * a
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m[..., None]) + np.asarray(col, np.float32) * m[..., None]

def ring(img, x, y, r, col, w=2.0, gain=1.0):
    n = max(24, int(r * 0.6))
    a = np.linspace(0, 2 * math.pi, n + 1)
    glow_lines(img, np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1), col, w=w, gain=gain, halo=0.8)

# ======================================================================= A HOOK: the galaxies
_FIELD = {}
def field():
    if 'f' not in _FIELD:
        _FIELD['f'] = GL.Field(seed=11, N=5200, depth=900.0)
        hero = GL.sprite('spiral', 4242, 640)
        _FIELD['hero'] = GL.orient(hero, 25.0, math.radians(38))
        _FIELD['hero2'] = GL.orient(GL.sprite('spiral', 777, 384), 120.0, math.radians(62))
    return _FIELD['f']

def draw_sprite(img, sp, x, y, d, gain):
    n = max(3, int(d))
    spr = cv2.resize(sp, (n, n), interpolation=cv2.INTER_AREA if n < sp.shape[0] else cv2.INTER_LINEAR)
    x0 = int(round(x - n / 2)); y0 = int(round(y - n / 2))
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + n), min(H, y0 + n)
    if xb > xa and yb > ya: img[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0] * gain

def shot_hook(t):
    F = field()
    f = (H / 2) / math.tan(math.radians(35))
    img = np.zeros((H, W, 3), np.float32)
    zc = 14.0 * t
    F.draw(img, zc, f, roll=math.radians(2.5 * t), gain=1.0)
    # two big galaxies close by: the hero (lower right, slipping past) and a tilted one up left
    for sp, P, size, g in ((_FIELD['hero'], (16.0, 26.0, 150.0), 92.0, 0.75), (_FIELD['hero2'], (-40.0, -70.0, 260.0), 60.0, 0.6)):
        z = P[2] - zc
        c, s = math.cos(math.radians(2.5 * t)), math.sin(math.radians(2.5 * t))
        x = W / 2 + f * (P[0] * c - P[1] * s) / z; y = H / 2 + f * (P[0] * s + P[1] * c) / z
        draw_sprite(img, sp, x, y, f * size / z, g)
    return tone(img, expo=1.25, bloom=0.35, thr=0.9, vig=0.25), {'shot': 'hook'}

# ======================================================================= land shots (the Chornohora lake plate)
def land(t, hour, zoom=1.0, star_gain=1.0, mw=1.0, expo=2.4, shift=(0.0, 0.0)):
    img, camg = SK.scene('lake', hour, t, (), win=1.0, star_gain=star_gain, mw=mw)
    if zoom != 1.0 or shift != (0.0, 0.0):
        s = zoom; Mx = np.array([[s, 0, W / 2 * (1 - s) + shift[0]], [0, s, H / 2 * (1 - s) + shift[1]]], np.float32)
        img = cv2.warpAffine(img, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return img, camg

def land_tone(img, expo=2.4):
    return np.clip(SK.tonemap(img, expo=expo, sat=1.05), 0, 1)

def shot_land1(t):
    img, _ = land(t, 22.4, zoom=1.0 + 0.06 * ease((t - 4.85) / 4.6), star_gain=1.8, mw=1.8)
    return land_tone(img, 2.4), {'shot': 'land'}

def shot_land2(t):
    img, _ = land(t, 23.0, zoom=1.04 + 0.05 * ease((t - 56.8) / 4.0), star_gain=1.8, mw=1.8)
    return land_tone(img, 2.4), {'shot': 'land'}

# ======================================================================= C KEPLER: the real sky becomes an old atlas
GRID_COL = np.array([0.95, 0.78, 0.52], np.float32)
def shot_kepler(t):
    u = (t - 9.0) / 8.55
    f_ = nrm(np.array([math.cos(0.4 + 0.25 * u), math.sin(0.4 + 0.25 * u), 0.35 - 0.1 * u]))
    c = cam_dir(np.zeros(3), f_, np.array([0.0, 0.0, 1.0]), 62.0 - 6.0 * u, roll=math.radians(-8 + 10 * u))
    img = np.zeros((H, W, 3), np.float32)
    M = rot_axis([0.2, 0.3, 1.0], 0.9)
    CM.sky(img, c, M, gain=1.5, stars=1.2, band=0.45)
    # the engraving: RA/Dec circles of the old atlas, in ink the colour of old paper
    old = ramp(t, 9.6, 13.8)
    if old > 0:
        o, fw, rt, up, k = c
        lines = []
        for dec in range(-60, 90, 15):
            a = np.radians(np.linspace(0, 360, 241)); d = math.radians(dec)
            P = np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.full_like(a, math.sin(d))], 1) @ M.T
            lines.append(P)
        for ra in range(0, 360, 15):
            d = np.radians(np.linspace(-80, 80, 161)); a = math.radians(ra)
            P = np.stack([np.cos(d) * math.cos(a), np.cos(d) * math.sin(a), np.sin(d)], 1) @ M.T
            lines.append(P)
        for P in lines:
            z = P @ fw
            x = W / 2 + k * (P @ rt) / np.maximum(z, 1e-3); y = H / 2 - k * (P @ up) / np.maximum(z, 1e-3)
            pts = np.stack([x, y], 1); pts[z < 0.05] = np.nan
            glow_lines(img, pts, GRID_COL * 0.10 * old, w=1.6, gain=1.0, halo=0.6)
    y = tone(img, expo=1.3, bloom=0.3, thr=1.0)
    y = np.clip((y - 0.05) / 0.95, 0, 1) ** 1.15          # a deep black point: no haze
    # the colour drains to sepia as the years roll back
    sep = ramp(t, 10.0, 14.0) * 0.85
    if sep > 0:
        l = y.mean(axis=2, keepdims=True)
        tint = np.clip(l * np.array([1.10, 0.90, 0.66], np.float32), 0, 1)
        y = y * (1 - sep) + tint * sep
    return y, {'shot': 'kepler'}

# ======================================================================= D FOREST
MAP_C0 = (540.0, 560.0); MAP_R0 = 300.0
def forest_cam(t):
    u = t - 17.2
    return 0.0, -4.0 + 0.7 * u, math.radians(7.0 - 1.6 * u)

def map_panel(img, cx, cy, R, alpha, trunks, eye, yaw, scale, rays, hits, col_ray, col_hit, dot_col, dot_r):
    """a round top-down map: dark disc, things as dots, sightlines from the centre to their first hit"""
    if alpha <= 0: return
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy)
    m = np.clip((R - d) / 3.0, 0, 1) * alpha
    img *= (1 - 0.78 * m)[..., None]
    ring(img, cx, cy, R, np.array([0.55, 0.62, 0.80]) * 0.5 * alpha, w=2.0)
    c, s = math.cos(yaw), math.sin(yaw)
    for (x, y, r) in trunks:
        dx, dy = x - eye[0], y - eye[1]
        sx = cx + (dx * c - dy * s) * scale; sy = cy - (dx * s + dy * c) * scale
        if math.hypot(sx - cx, sy - cy) < R - 6:
            fill_circle(img, sx, sy, max(dot_r, r * scale), dot_col * alpha, 1.0)
    for a, L, hit in zip(rays, hits, hits):
        pass

def shot_forest(t):
    cx, cy, yaw = forest_cam(t)
    img = FO.render(cx, cy, yaw, moon_i=0.55, amb_i=0.03, haze_d=16.0, star_gain=1.2, t=t)
    lab = {'shot': 'forest'}
    y = tone(img, expo=1.7, bloom=0.35, thr=0.7, vig=0.26, sat=1.35)
    y = np.clip((y - 0.03) / 0.97, 0, 1)
    al = ramp(t, 19.2, 19.8)
    if al > 0:
        y = forest_map(y, t, al, cx, cy, yaw, MAP_C0, MAP_R0)
    return y, lab

def forest_map(y, t, al, cx, cy, yaw, C, R):
    """the top-down map over the frame (display space): trunks as white dots, sightlines in all directions"""
    img = y.copy()
    scale = R / 26.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - C[0], yy - C[1])
    m = np.clip((R - d) / 3.0, 0, 1) * al
    img = img * (1 - 0.82 * m)[..., None] + np.array([0.02, 0.03, 0.06], np.float32) * (0.82 * m)[..., None]
    pts = FO.trees_near(cx, cy, 27.0)
    c, s = math.cos(yaw), math.sin(yaw)
    for (x, yv, r) in pts:
        dx, dy = x - cx, yv - cy
        # map: forward (the camera's yaw) points up
        sx = C[0] + (dx * c - dy * s) * scale; sy = C[1] - (dx * s + dy * c) * scale
        if math.hypot(sx - C[0], sy - C[1]) < R - 5:
            fill_circle(img, sx, sy, max(3.2, r * scale * 1.6), np.array([0.86, 0.88, 0.92]), al)
    # sightlines: they grow from the eye and stop at the first trunk
    n = 96
    hits = FO.map_hits(cx, cy, n, 26.0)
    grow = ramp(t, 19.5, 21.3)
    hdr = np.zeros_like(img)
    for k in range(n):
        a = 2 * math.pi * k / n
        L = min(hits[k], 26.0 * grow * 1.15)
        ex, ey = math.sin(a) * L, math.cos(a) * L
        # world angle a (from north) -> map, forward up
        mx = C[0] + (ex * c - ey * s) * scale; my = C[1] - (ex * s + ey * c) * scale
        glow_lines(hdr, np.array([[C[0], C[1]], [mx, my]]), np.array([1.0, 0.72, 0.30]) * 0.55 * al, w=1.6, halo=0.7)
        if L >= hits[k] - 1e-6 and hits[k] < 26.0:
            glow_dot(hdr, mx, my, 3.2, np.array([1.0, 0.55, 0.2]), gain=1.2 * al, halo=2.2)
    glow_dot(hdr, C[0], C[1], 6.0, np.array([0.6, 0.85, 1.0]), gain=1.3 * al, halo=2.5)
    img = img + 1 - np.exp(-hdr * 1.6)
    ring_img = np.zeros_like(img); ring(ring_img, C[0], C[1], R, np.array([0.7, 0.78, 1.0]) * 0.6 * al, w=2.0)
    return np.clip(img + ring_img, 0, 1)

# ======================================================================= E SHELLS: the same map, in space
_ST = {}
def space_stars():
    if 's' not in _ST:
        rng = np.random.default_rng(21)
        N = 7400; R = 1150.0
        r = R * np.sqrt(rng.random(N)); a = rng.uniform(0, 2 * math.pi, N)
        P = np.stack([r * np.cos(a), r * np.sin(a)], 1)
        P = P[np.hypot(P[:, 0], P[:, 1]) > 3.0]
        rad = rng.uniform(0.9, 1.5, len(P))
        bv = rng.normal(0.6, 0.45, len(P))
        import bcommon as BC
        col = np.array([BC.bv_rgb(b) for b in bv])
        _ST['s'] = (P, rad, col)
    return _ST['s']

def first_hits(P, rad, n, maxd):
    ang = 2 * math.pi * np.arange(n) / n
    D = np.stack([np.sin(ang), np.cos(ang)], 1)
    b = D @ P.T                                    # (n, N): distance along the ray to the closest approach
    perp2 = (P ** 2).sum(1)[None] - b ** 2
    ok = (b > 0) & (perp2 < rad[None] ** 2)
    t = np.where(ok, b - np.sqrt(np.maximum(rad[None] ** 2 - perp2, 0)), np.inf)
    j = np.argmin(t, 1); tt = t[np.arange(n), j]
    return np.minimum(tt, maxd), np.where(np.isfinite(tt), j, -1)

def shot_shells(t):
    P, rad, col = space_stars()
    img = np.zeros((H, W, 3), np.float32)
    # the map grows from the forest's inset to the whole frame, then zooms out
    k = ramp(t, 22.1, 23.4)
    C = (540.0, lerp(MAP_C0[1], 900.0, k))
    sc0 = MAP_R0 / 26.0
    scale = math.exp(lerp(math.log(sc0), math.log(1.25), ramp(t, 22.8, 30.0)))
    x = C[0] + P[:, 0] * scale; y = C[1] - P[:, 1] * scale
    vis = (x > -20) & (x < W + 20) & (y > -20) & (y < H + 20)
    n = 180
    hits, who = first_hits(P, rad, n, 1e4)
    grow = ramp(t, 23.6, 29.6)
    reach = 900.0 * grow ** 1.6
    lit = np.zeros(len(P), bool)
    hdr = np.zeros_like(img)
    for i in range(n):
        a = 2 * math.pi * i / n
        L = min(hits[i], reach)
        ex, ey = math.sin(a) * L, math.cos(a) * L
        glow_lines(hdr, np.array([[C[0], C[1]], [C[0] + ex * scale, C[1] - ey * scale]]), np.array([1.0, 0.72, 0.30]) * 0.30, w=1.3, halo=0.7)
        if who[i] >= 0 and hits[i] <= reach: lit[who[i]] = True
    # stars: points, a little bigger when lit (a sightline ended there)
    idx = np.where(vis)[0]
    for j in idx:
        r = max(1.3, min(5.0, rad[j] * scale * 0.6))
        g = 1.0 + (2.2 if lit[j] else 0.0)
        glow_dot(img, x[j], y[j], r, col[j], gain=0.55 * g, halo=1.8 if lit[j] else 1.2)
    glow_dot(img, C[0], C[1], 6.0, np.array([0.6, 0.85, 1.0]), gain=1.4, halo=2.5)
    img += hdr
    y_ = tone(img, expo=1.3, bloom=0.3, thr=1.0, vig=0.2)
    return y_, {'shot': 'shells', 'eye': [C[0], C[1]]}

# ======================================================================= F GLOW: the sky full of suns
from numba import njit

WARM_C = np.array([1.0, 0.90, 0.68]); WARM_L = np.array([1.0, 0.42, 0.10])

@njit(cache=True)
def paint_discs(out, x, y, r, col, n, gain):
    Hh, Ww = out.shape[0], out.shape[1]
    for i in range(n):
        xi, yi, ri = x[i], y[i], r[i]
        x0 = max(0, int(xi - ri - 1)); x1 = min(Ww, int(xi + ri + 2)); y0 = max(0, int(yi - ri - 1)); y1 = min(Hh, int(yi + ri + 2))
        for py in range(y0, y1):
            for px in range(x0, x1):
                dd = math.sqrt((px + 0.5 - xi) ** 2 + (py + 0.5 - yi) ** 2) / ri
                if dd >= 1.0 + 1.0 / ri: continue
                cov = min(1.0, max(0.0, (1 - dd) * ri))
                mu = math.sqrt(max(0.0, 1 - dd * dd))
                ld = (0.30 + 0.70 * mu) * gain
                m6 = mu ** 0.6
                for c in range(3):
                    cc = 0.3 * col[i, c] + 0.7 * (WARM_C[c] + (WARM_L[c] - WARM_C[c]) * (1 - m6))
                    out[py, px, c] = out[py, px, c] * (1 - cov) + ld * cc * cov

_DISCS = {}
def granulation():
    """the Sun's surface texture: bright convection cells, dark lanes (worley noise), 2 scales"""
    if 'g' not in _DISCS:
        from scipy.spatial import cKDTree
        rng = np.random.default_rng(33)
        gh, gw = 700, 560
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        Q = np.stack([xx.ravel(), yy.ravel()], 1)
        out = np.zeros(gh * gw, np.float32)
        for n, wgt in ((1400, 1.0), (5200, 0.45)):
            S = rng.uniform(0, 1, (n, 2)) * [gw, gh]
            # tile it so the cells wrap
            T = np.concatenate([S + [dx * gw, dy * gh] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
            d, _ = cKDTree(T).query(Q, k=2)
            out += wgt * np.clip((d[:, 1] - d[:, 0]) / (np.sqrt(gw * gh / n) * 0.55), 0, 1) ** 0.7
        g = out.reshape(gh, gw); g = (g - g.min()) / (g.max() - g.min())
        g = cv2.GaussianBlur(g, (0, 0), 1.6)
        _DISCS['g'] = np.clip(cv2.resize(g, (W, int(gh * W / gw)), interpolation=cv2.INTER_LINEAR), 0, 1)
        # the stars that fill the sky first: points, ever more of them (far ones first: faint and many)
        N = 90000
        _DISCS['sx'] = rng.uniform(0, W, N).astype(np.float32); _DISCS['sy'] = rng.uniform(0, 1300, N).astype(np.float32)
        bv = np.clip(rng.normal(0.55, 0.45, N), -0.3, 1.9)
        import bcommon as BC
        _DISCS['sc'] = np.array([BC.bv_rgb(b) for b in bv[:4000]] * (N // 4000 + 1))[:N].astype(np.float32)
        _DISCS['sb'] = rng.lognormal(0, 0.6, N).astype(np.float32)
    return _DISCS['g']

def sun_sky(t, mask):
    """the sky filling with stars until it is one blazing surface, like the Sun's (HDR, screen space)"""
    g = granulation()
    out = np.zeros((H, W, 3), np.float32)
    fill = ramp(t, 30.85, 32.9)
    n = int(90000 * fill ** 2.2)
    if n > 0:
        sx, sy, sc, sb = _DISCS['sx'][:n], _DISCS['sy'][:n], _DISCS['sc'][:n], _DISCS['sb'][:n]
        splat_points(out, sx, sy, (sc * sb[:, None] * 1.2).astype(np.float32))
        out = out + cv2.GaussianBlur(out, (0, 0), 2.5) * 2.5
    k = ramp(t, 31.9, 33.3)
    if k > 0:
        drift = (t - 31.9) * 6.0
        gg = np.roll(g, int(drift), axis=0)[:H] if g.shape[0] >= H else cv2.resize(g, (W, H))
        gg = gg[:H]
        lanes = np.array([0.55, 0.16, 0.02], np.float32); cells = np.array([1.25, 0.78, 0.30], np.float32)
        surf = lanes + (cells - lanes) * (gg[..., None] ** 1.3)
        out = out * (1 - k) + surf * k * 1.6
    return out * mask[..., None]

def shot_glow(t):
    p = SK.plate('lake')
    img, camg = SK.scene('lake', 22.6, t, (), win=1.0, star_gain=1.8, mw=1.8)
    e = ramp(t, 38.95, 40.35)                         # «Розгадка»: the suns go out, the night comes back
    k = ramp(t, 31.0, 33.4) * (1 - e)
    msk = p['mask'][..., None]
    sky = sun_sky(t, p['mask']) * (1 - e) ** 1.5
    # the ground lit warm by a burning sky (kept dim: a glow, not a white-out)
    gl = p['A'] * np.array([1.0, 0.45, 0.16], np.float32) * 8.0 * k
    ground = img * (1 - 0.7 * k) + gl
    y = land_tone(ground * (1 - msk) + img * msk * (1 - k), 2.4)
    ys = tone(sky, expo=0.75, bloom=0.5, thr=1.3, vig=0.0, sat=1.2)
    cover = np.clip(sky.max(2, keepdims=True) * 6, 0, 1) * msk
    y = y * (1 - cover) + ys * cover
    # the black ice mirrors them, darker
    lake = p['lake'][..., None]
    if k > 0:
        fw_, up_ = p['fw'], p['up']
        hz = int(H / 2 + (H / 2) / math.tan(math.radians(float(p['fov'])) / 2) * math.tan(math.asin(fw_[2])))   # the horizon row: the mirror's axis
        src = np.clip(2 * hz - np.arange(H), 0, H - 1)
        sh = ys[src] * cover[src]
        y = y * (1 - lake * 0.55 * k) + cv2.GaussianBlur(sh, (0, 0), 2.0) * lake * 0.45 * k
    y *= 1 - 0.22 * win(t, 35.1, 38.5)
    # under the title: the top of the burning sky darker, so the name reads
    tw = win(t, 35.0, 38.6)
    if tw > 0:
        g = np.clip(1 - np.abs(np.arange(H) - 360.0) / 260.0, 0, 1) ** 1.2
        y *= (1 - 0.55 * tw * g)[:, None, None]
    return np.clip(y, 0, 1), {'shot': 'glow'}

# ======================================================================= G AGE: a beginning; the cosmic web
_WEB = {}
def web():
    if 'w' not in _WEB:
        rng = np.random.default_rng(41)
        S = rng.uniform(-1, 1, (260, 3)); S = S[np.linalg.norm(S, axis=1) < 1.0]
        Q = rng.uniform(-1, 1, (420000, 3)); Q = Q[np.linalg.norm(Q, axis=1) < 1.0]
        from scipy.spatial import cKDTree
        d, _ = cKDTree(S).query(Q, k=3)
        face = d[:, 1] - d[:, 0]; edge = d[:, 2] - d[:, 0]
        w = np.exp(-(edge / 0.035) ** 2) * 1.0 + np.exp(-(face / 0.02) ** 2) * 0.25
        keep = rng.random(len(Q)) < w
        P = Q[keep][:90000]
        dens = np.exp(-(edge[keep][:90000] / 0.02) ** 2)
        col = np.where(dens[:, None] > 0.5, np.array([1.0, 0.80, 0.55]), np.array([0.55, 0.70, 1.0]))
        _WEB['w'] = (P.astype(np.float32), col.astype(np.float32), dens.astype(np.float32))
    return _WEB['w']

def splat_points(img, x, y, val):
    ok = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
    x, y, val = x[ok], y[ok], val[ok]
    xi = x.astype(np.int64); yi = y.astype(np.int64); fx = (x - xi)[:, None]; fy = (y - yi)[:, None]
    for dx, dy, wgt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(img, (yi + dy, xi + dx), val * wgt)

def shot_age(t):
    img = np.zeros((H, W, 3), np.float32)
    lab = {'shot': 'age'}
    t0 = 40.55
    if t < t0:
        return np.zeros((H, W, 3), np.float32), lab
    u = t - t0
    P, col, dens = web()
    a = 1.0 - math.exp(-u / 1.4)                       # the scale factor (eased)
    R = 0.02 + 1.0 * a
    ang = 0.35 + 0.12 * u
    Rm = rot_axis([0.3, 1.0, 0.1], ang)
    Q = (P @ Rm.T) * R
    zc = 3.2
    f = (H / 2) / math.tan(math.radians(40))
    z = zc - Q[:, 2]
    x = W / 2 + f * Q[:, 0] / z; y = H / 2 + 60 - f * Q[:, 1] / z
    # brightness: hot and dense at first, then cooling into the web
    hot = math.exp(-u / 0.9)
    v = (col * (0.10 + 0.35 * dens[:, None]) * (1.0 + 1.5 * hot)) / max(0.35, R) ** 1.0 * 0.35
    v = v * np.array([1.0, 0.85 + 0.15 * (1 - hot), 0.7 + 0.3 * (1 - hot)], np.float32)
    splat_points(img, x, y, v.astype(np.float32))
    # the first moment: a warm glow at the centre (bounded — no white flash)
    g = math.exp(-u / 0.5)
    glow_dot(img, W / 2, H / 2 + 60, 30 + 220 * a, np.array([1.0, 0.55, 0.22]), gain=0.35 * g, halo=1.6)
    img = cv2.GaussianBlur(img, (0, 0), 1.0) * 1.6 + img * 0.4
    return tone(img, expo=1.1, bloom=0.5, thr=0.7), lab

def shot_age_lead(t):
    """39.0–40.55: the suns go out, far ones first (the light of an eternal universe never came)"""
    return None

# ======================================================================= H HORIZON: the light hasn't arrived yet
_GX = {}
def galaxies2d():
    if 'g' not in _GX:
        rng = np.random.default_rng(51)
        N = 1400; R = 900.0
        r = R * np.sqrt(rng.random(N)); a = rng.uniform(0, 2 * math.pi, N)
        P = np.stack([r * np.cos(a), r * np.sin(a)], 1)
        P = P[r > 40]
        sz = rng.uniform(2.0, 5.5, len(P))
        col = np.where(rng.random(len(P))[:, None] < 0.6, np.array([0.75, 0.85, 1.0]), np.array([1.0, 0.85, 0.62]))
        ph = rng.uniform(0, 1, len(P))
        _GX['g'] = (P, sz, col, ph)
    return _GX['g']

def shot_horizon(t):
    P, sz, col, ph = galaxies2d()
    img = np.zeros((H, W, 3), np.float32)
    u = (t - 44.35) / 4.5
    scale = lerp(1.15, 0.72, ease(u))
    C = (540.0, 900.0)
    Rh = 380.0                                        # how far light has come in 13.8 bn years (on this map)
    d = np.hypot(P[:, 0], P[:, 1])
    inside = d < Rh
    x = C[0] + P[:, 0] * scale; y = C[1] - P[:, 1] * scale
    for i in range(len(P)):
        if not (-10 < x[i] < W + 10 and -10 < y[i] < H + 10): continue
        if inside[i]:
            glow_dot(img, x[i], y[i], sz[i] * 0.55, col[i], gain=0.9, halo=1.8)
        else:
            glow_dot(img, x[i], y[i], sz[i] * 0.45, col[i] * 0.22, gain=0.6, halo=1.0)
            # its light, still on the way to us: a short dash creeping inward
            k = (ph[i] + (t - 44.35) * 0.35) % 1.0
            L = d[i] - Rh
            p0 = P[i] * (1 - (k * L) / d[i]); p1 = P[i] * (1 - (min(L, k * L + 22)) / d[i])
            glow_lines(img, np.array([[C[0] + p0[0] * scale, C[1] - p0[1] * scale], [C[0] + p1[0] * scale, C[1] - p1[1] * scale]]),
                       col[i] * 0.28, w=1.4, halo=0.6)
    # the horizon: the edge of what we can see
    ring(img, C[0], C[1], Rh * scale, np.array([1.0, 0.72, 0.35]) * 0.6, w=2.4)
    glow_dot(img, C[0], C[1], 7.0, np.array([0.45, 0.75, 1.0]), gain=1.6, halo=2.5)
    return tone(img, expo=1.3, bloom=0.3, thr=1.0), {'shot': 'horizon', 'ring': [C[0], C[1] - Rh * scale], 'earth': [C[0], C[1]], 'rh': Rh * scale}

# ======================================================================= I REDSHIFT
def wl_rgb(nm):
    """a wavelength (nm) to a display colour; beyond 700 nm it fades to a dim dark red (invisible)"""
    stops = [(400, (0.45, 0.25, 1.0)), (450, (0.25, 0.45, 1.0)), (490, (0.15, 0.85, 1.0)), (520, (0.30, 1.0, 0.45)),
             (570, (1.0, 0.95, 0.25)), (600, (1.0, 0.65, 0.15)), (650, (1.0, 0.25, 0.12)), (700, (0.75, 0.06, 0.06)),
             (780, (0.25, 0.02, 0.02))]
    if nm <= stops[0][0]: return np.array(stops[0][1])
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if nm <= b:
            k = (nm - a) / (b - a); return np.array(ca) * (1 - k) + np.array(cb) * k
    return np.array(stops[-1][1]) * max(0.0, 1 - (nm - 780) / 300)

SPEC_Y = 520; SPEC_X0, SPEC_X1 = 120, 960
def nm_to_x(nm): return SPEC_X0 + (nm - 380) / (1000 - 380) * (SPEC_X1 - SPEC_X0)

def shot_redshift(t):
    img = np.zeros((H, W, 3), np.float32)
    u = ramp(t, 49.3, 56.0)
    # background: galaxies drifting apart (the scale factor grows)
    P, sz, col, ph = galaxies2d()
    a = 1.0 + 0.9 * ramp(t, 48.6, 56.5)
    C = (540.0, 1000.0)
    x = C[0] + P[:, 0] * 0.9 * a; y = C[1] - P[:, 1] * 0.9 * a
    for i in range(0, len(P), 2):
        if -10 < x[i] < W + 10 and -10 < y[i] < H + 10:
            glow_dot(img, x[i], y[i], sz[i] * 0.4, col[i] * 0.35, gain=0.5, halo=1.0)
    # the far galaxy (top) and the Earth (bottom)
    sp = field() and _FIELD['hero2']
    draw_sprite(img, _FIELD['hero'], 540, 720, 230, 0.32)
    gy0, gy1 = 810.0, 1470.0
    glow_dot(img, 540, gy1 + 40, 22, np.array([0.35, 0.6, 1.0]), gain=1.0, halo=1.6)  # the Earth
    # the wave: a packet travelling down, its wavelength stretching from blue to red to beyond
    nm = 440.0 * (1.0 + 1.25 * u)
    head = lerp(gy0, gy1, u)
    lam_px = 38.0 * nm / 440.0
    ys = np.linspace(gy0 - 10, head, 500)
    amp = 46.0
    env = np.clip((ys - gy0) / 90.0, 0, 1) * np.clip((head - ys) / 40.0 + 0.2, 0, 1)
    xs = 540 + amp * np.sin(2 * math.pi * (ys - head) / lam_px) * env
    c = wl_rgb(nm)
    vis = max(0.0, min(1.0, (790 - nm) / 90.0))
    ok_ = env > 0.02
    glow_lines(img, np.stack([xs[ok_], ys[ok_]], 1), c * (0.22 + 0.5 * vis), w=3.5, gain=1.0, halo=0.7, dash=0.0 if vis > 0.3 else 14.0)
    # the spectrum bar: visible light, then the invisible infrared
    for nmv in np.arange(380, 1000, 3.0):
        xv = nm_to_x(nmv)
        cc = wl_rgb(nmv) * (1.0 if nmv < 700 else 0.35)
        img[SPEC_Y - 10:SPEC_Y + 10, int(xv):int(xv) + 4] += cc.astype(np.float32) * 0.9
    mx = nm_to_x(min(nm, 995))
    glow_lines(img, np.array([[mx, SPEC_Y - 34], [mx, SPEC_Y + 34]]), np.array([1.0, 1.0, 1.0]) * 0.9, w=3.0, halo=0.8)
    return tone(img, expo=1.3, bloom=0.35, thr=0.9), {'shot': 'redshift', 'nm': nm, 'marker': [mx, SPEC_Y]}

# ======================================================================= K MICRO: the sky in microwaves (WMAP)
_WM = {}
def wmap():
    if 'm' not in _WM:
        im = np.asarray(Image.open(os.path.join(HERE, 'assets', 'wmap_9yr.png')).convert('RGBA'), np.float32) / 255
        _WM['m'] = im
        _WM['avg'] = (im[..., :3] * im[..., 3:]).sum((0, 1)) / im[..., 3].sum()
    return _WM['m']

# galactic -> equatorial (J2000)
_RG = np.array([[-0.0548755604, -0.8734370902, -0.4838350155],
                [0.4941094279, -0.4448296300, 0.7469822445],
                [-0.8676661490, -0.1980763734, 0.4559837762]])

def wmap_lookup(Deq):
    """unit vectors (equatorial) -> WMAP map colour (RGB 0..1), Mollweide map in galactic coordinates"""
    m = wmap(); h, w = m.shape[:2]
    G = Deq @ _RG                                     # equatorial -> galactic (RG rows: galactic axes in equatorial)
    l = np.arctan2(G[..., 1], G[..., 0]); b = np.arcsin(np.clip(G[..., 2], -1, 1))
    th = b.copy()
    for _ in range(8):
        th = th - (2 * th + np.sin(2 * th) - math.pi * np.sin(b)) / (2 + 2 * np.cos(2 * th) + 1e-9)
    # the map is drawn with longitude increasing to the left (astronomical convention), l=0 at the centre
    X = -2 * math.sqrt(2) / math.pi * l * np.cos(th); Y = math.sqrt(2) * np.sin(th)
    px = (X / (2 * math.sqrt(2)) * 0.5 + 0.5) * (w - 1); py = (0.5 - Y / (2 * math.sqrt(2))) * (h - 1)
    px = np.clip(px, 2, w - 3).astype(np.float32); py = np.clip(py, 2, h - 3).astype(np.float32)
    x0 = np.floor(px).astype(np.int64); y0 = np.floor(py).astype(np.int64); fx = (px - x0)[..., None]; fy = (py - y0)[..., None]
    c = m[..., :3]
    return (c[y0, x0] * (1 - fx) * (1 - fy) + c[y0, x0 + 1] * fx * (1 - fy) + c[y0 + 1, x0] * (1 - fx) * fy + c[y0 + 1, x0 + 1] * fx * fy).astype(np.float32)

def shot_micro(t):
    p = SK.plate('lake')
    hour = 23.1
    img, (M, fw, rt, up, fov) = SK.scene('lake', hour, t, (), win=1.0)
    msk = p['mask']
    D = SK.pixel_dirs(fw, rt, up, fov)
    Deq = D @ M
    k_on = ramp(t, 60.6, 62.4)                       # «воно світиться — рівномірно, звідусіль»
    k_det = ramp(t, 63.9, 65.6)                       # «тільки в мікрохвилях»: the pattern comes into focus
    y = land_tone(img, 2.4)
    if k_on > 0:
        if 'sky' not in _WM:
            _WM['sky'] = wmap_lookup(Deq)
            _WM['avg_sky'] = cv2.GaussianBlur(_WM['sky'], (0, 0), 220)
        det = _WM['sky']; avg = _WM['avg_sky']
        mw = avg * (1 - k_det) + det * k_det
        mw = mw * 0.62                                 # kept below white: a glow, not a white-out
        a = (msk * k_on)[..., None]
        y = y * (1 - a * 0.92) + mw * a
        # the lake mirrors it, darker
        lake = p['lake'][..., None]
        if lake.max() > 0.01:
            Dr = p['refl']; Dreq = Dr @ M
            if 'skyr' not in _WM:
                _WM['skyr'] = wmap_lookup(Dreq); _WM['avg_skyr'] = cv2.GaussianBlur(_WM['skyr'], (0, 0), 220)
            mr = (_WM['avg_skyr'] * (1 - k_det) + _WM['skyr'] * k_det) * 0.30
            y = y * (1 - lake * k_on * 0.6) + mr * lake * k_on
    return np.clip(y, 0, 1), {'shot': 'micro'}

# ======================================================================= L WMAP: the map on a sphere
def shot_wmap(t):
    img = np.zeros((H, W, 3), np.float32)
    c = cam_dir(np.zeros(3), nrm([1.0, 0.2, 0.1]), np.array([0.0, 0.0, 1.0]), 60.0)
    CM.sky(img, c, np.eye(3), gain=0.6, stars=1.0, band=0.25)
    y = tone(img, expo=1.2, bloom=0.2)
    # the sphere: radius in px, slowly turning
    cx, cy, R = 540.0, 980.0, 400.0 + 25.0 * (t - 66.2)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    nx = (xx - cx) / R; ny = (cy - yy) / R
    r2 = nx * nx + ny * ny
    inside = r2 < 1.0
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    ang = 0.6 + 0.22 * (t - 66.2)
    Rm = rot_axis([0.15, 1.0, 0.1], ang)
    V = np.stack([nx, ny, nz], -1)[inside] @ Rm
    col = wmap_lookup(V[:, [2, 0, 1]].astype(np.float64))
    shade = (0.55 + 0.45 * nz[inside])[:, None]
    out = y.copy()
    rim = np.clip((1 - np.sqrt(r2[inside])) * R / 2.0, 0, 1)[:, None]
    out[inside] = out[inside] * (1 - rim) + (col * shade * 0.92) * rim
    # a soft glow around it
    d = np.sqrt(r2)
    halo = np.clip(np.exp(-(d - 1) * 9) * 0.10, 0, 0.1) * (d > 1)
    out += (halo[..., None] * np.array([0.3, 0.6, 1.0], np.float32))
    return np.clip(out, 0, 1), {'shot': 'wmap'}

# ======================================================================= M HORN: Holmdel (NASA photo, public domain)
_HP = {}
def horn_photo():
    if 'p' not in _HP:
        g = np.asarray(Image.open(os.path.join(HERE, 'assets', 'holmdel_horn_nasa.jpg')).convert('L'), np.float32) / 255
        g = np.clip((g - 0.04) / 0.96, 0, 1) ** 1.35            # deeper blacks, the grey sky a little darker
        _HP['p'] = g
    return _HP['p']

def shot_horn(t):
    g = horn_photo(); ph, pw = g.shape
    u = ease(ramp(t, 69.0, 75.75))
    # a slow move: from the horn's mouth (right) to the cab and the people (left of centre), pushing in a little
    s = (H / ph) * lerp(1.04, 1.22, u)
    cx = lerp(0.70, 0.47, u) * pw; cy = lerp(0.47, 0.52, u) * ph
    M = np.array([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]], np.float32)
    img = cv2.warpAffine(g, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    rng = np.random.default_rng(int(t * 30))
    img = np.clip(img + rng.normal(0, 0.018, img.shape).astype(np.float32), 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.45 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2.2
    img = img * vig
    tint = np.stack([img * 1.04, img * 0.96, img * 0.84], -1)
    # the top darker, under the labels
    g = np.clip(1 - (np.arange(H) - 200.0) / 360.0, 0, 1)
    tint *= (1 - 0.55 * g)[:, None, None]
    return np.clip(tint, 0, 1), {'shot': 'horn'}

# ======================================================================= N TV: the snow between channels
_TVS = {}
def tv_static(t, w, h, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((h // 2 + 1, w // 2 + 1)).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_NEAREST)
    n = n ** 1.4
    # horizontal streaks, scanlines and a slow rolling band
    sl = 0.82 + 0.18 * (np.arange(h) % 4 < 2)[:, None]
    band = 1.0 + 0.12 * np.sin((np.arange(h)[:, None] / h * 2 * math.pi) * 1.0 + t * 1.7)
    return np.clip(n * sl * band, 0, 1)

def shot_tv(t):
    u = ramp(t, 75.4, 80.6)
    # the room: dark walls, a cabinet TV on a stand; the camera pushes in until the screen fills the frame
    zoom = math.exp(lerp(0.0, math.log(3.4), u))
    out = np.zeros((H, W, 3), np.float32)
    # screen geometry at zoom 1 (centre, half-size), px
    scx, scy = 540.0, 900.0; shw, shh = 300.0, 230.0
    def X(x): return W / 2 + (x - scx) * zoom
    def Y(y): return H / 2 - 60 * (1 - u) + (y - scy) * zoom
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    # wall + floor, faintly lit by the screen
    sx, sy = X(scx), Y(scy)
    dist = np.hypot((xx - sx) / zoom, (yy - sy) / zoom)
    flick = 0.9 + 0.1 * math.sin(t * 23.0) * math.sin(t * 7.3)
    lightk = 0.10 * flick / (1 + (dist / 420.0) ** 2)
    out[:] = np.array([0.020, 0.022, 0.030], np.float32)
    out += lightk[..., None] * np.array([0.55, 0.62, 0.75], np.float32)
    floor = yy > Y(1330)
    out[floor] *= 0.6
    # the cabinet: rounded wooden box
    from PIL import ImageDraw
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bx0, by0, bx1, by1 = X(scx - 420), Y(scy - 320), X(scx + 420), Y(scy + 330)
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=40 * zoom, fill=(58, 34, 20, 255))
    d.rounded_rectangle((bx0 + 14 * zoom, by0 + 14 * zoom, bx1 - 14 * zoom, by1 - 14 * zoom), radius=30 * zoom, fill=(70, 42, 25, 255))
    # the control panel on the right of the screen? (old sets: below) — knobs below the screen
    d.rounded_rectangle((X(scx - 340), Y(scy - 270), X(scx + 340), Y(scy + 250)), radius=36 * zoom, fill=(22, 22, 24, 255))
    for kx in (-220, -120, 200):
        d.ellipse((X(scx + kx - 24), Y(scy + 278), X(scx + kx + 24), Y(scy + 326)), fill=(40, 40, 42, 255))
    # legs / stand
    d.polygon([(X(scx - 330), Y(scy + 330)), (X(scx - 300), Y(scy + 330)), (X(scx - 360), Y(1330 + 140)), (X(scx - 390), Y(1330 + 140))], fill=(40, 24, 14, 255))
    d.polygon([(X(scx + 300), Y(scy + 330)), (X(scx + 330), Y(scy + 330)), (X(scx + 390), Y(1330 + 140)), (X(scx + 360), Y(1330 + 140))], fill=(40, 24, 14, 255))
    L = np.asarray(lay, np.float32) / 255
    # wood grain and a rounded, lit-from-the-front look
    grain = (0.85 + 0.15 * np.sin((yy / zoom) * 0.09 + np.sin((xx / zoom) * 0.013) * 3.0))[..., None]
    bev = np.clip(1.15 - 0.5 * (np.abs(xx - sx) / (420 * zoom)) ** 4 - 0.4 * (np.abs(yy - sy) / (330 * zoom)) ** 4, 0.4, 1.2)[..., None]
    L[..., :3] *= grain * bev
    lit = 0.35 + 0.65 * np.clip(1.4 - np.hypot((xx - sx) / zoom, (yy - sy) / zoom) / 700.0, 0, 1)
    out = out * (1 - L[..., 3:4]) + L[..., :3] * L[..., 3:4] * lit[..., None] * 0.55
    # the screen: curved CRT glass with static
    ex = (xx - sx) / (shw * zoom); ey = (yy - sy) / (shh * zoom)
    sq = np.abs(ex) ** 5 + np.abs(ey) ** 5
    scr = sq < 1.0
    ys_, xs_ = np.where(scr)
    if len(xs_):
        y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
        fr = int(t * 30)
        # the noise is drawn at the screen's own resolution (coarse: the old set's dots), then scaled up
        nw, nh = 320, 240
        st = tv_static(t, nw, nh, 1000 + fr)
        stc = cv2.resize(st, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
        v = stc * (0.78 - 0.25 * np.clip(sq[y0:y1, x0:x1] - 0.6, 0, 1))
        col = np.stack([v * 0.94, v * 0.97, v * 1.0], -1)
        # ~1 % of the dots: the echo of the Big Bang, shown in orange
        hk = ramp(t, 81.6, 82.4)
        if hk > 0:
            rng = np.random.default_rng(5000 + fr)
            pick = (rng.random((nh, nw)) < 0.01).astype(np.float32)
            pick = np.maximum(pick, np.roll(pick, 1, 1))
            pick = cv2.resize(pick, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
            org = np.array([1.0, 0.55, 0.15], np.float32)
            col = col * (1 - (pick * hk)[..., None]) * (1 - 0.45 * hk) + (pick * hk)[..., None] * org * 1.0
        m = scr[y0:y1, x0:x1][..., None].astype(np.float32)
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - m) + col * m
    # glass reflection highlight
    hl = np.exp(-(((xx - X(scx - 150)) / (120 * zoom)) ** 2 + ((yy - Y(scy - 150)) / (60 * zoom)) ** 2)) * 0.05
    out += hl[..., None] * scr[..., None]
    # a little darker at the bottom, under the captions
    out *= (1 - 0.45 * np.clip((yy - 1480) / 260.0, 0, 1))[..., None]
    return np.clip(out, 0, 1), {'shot': 'tv', 'screen': [float(sx), float(sy)]}

# ======================================================================= O OUTRO: from the snow to the stars, the lake
def shot_outro(t):
    # zoomed into the sky at first (the stars like the snow's dots), pulling back to the whole lake
    z = math.exp(lerp(math.log(2.6), 0.0, ease(ramp(t, 84.1, 88.4))))
    img, _ = land(t, 23.4, zoom=z, shift=(0.0, 990.0 * (z - 1)), star_gain=1.8, mw=1.8)
    return land_tone(img, 2.4), {'shot': 'outro'}

# ======================================================================= the timeline
SHOTS = [
    (shot_hook, 0.0, 5.45),
    (shot_land1, 4.85, 9.45),
    (shot_kepler, 9.0, 17.55),
    (shot_forest, 17.2, 22.55),
    (shot_shells, 22.1, 30.95),
    (shot_glow, 30.55, 40.8),
    (shot_age, 40.4, 44.75),
    (shot_horizon, 44.35, 48.85),
    (shot_redshift, 48.45, 57.2),
    (shot_land2, 56.8, 60.75),
    (shot_micro, 60.35, 66.6),
    (shot_wmap, 66.2, 69.4),
    (shot_horn, 69.0, 75.75),
    (shot_tv, 75.35, 84.45),
    (shot_outro, 84.05, 99.0),
]

def frame(t):
    act = [(fn, a, b) for fn, a, b in SHOTS if a <= t < b]
    out = None; lab = {}
    for fn, a, b in act:
        y, l = fn(t)
        if out is None: out = y; lab = l; continue
        # dissolve: the later shot fades in over the overlap
        prev_end = min(bb for ff, aa, bb in act if ff is not fn)
        k = sm((t - a) / max(1e-3, prev_end - a))
        out = blend_disp(out, y, k)
        if k > 0.5: lab = l
    return np.clip(out, 0, 1), lab

def save(i):
    t = i / FPS
    p = os.path.join(OUT, f'f_{i:05d}.jpg')
    if os.path.exists(p) and os.path.exists(os.path.join(OUT, f'l_{i:05d}.json')): return
    y, lab = frame(t)
    Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(p, quality=93)
    json.dump(lab, open(os.path.join(OUT, f'l_{i:05d}.json'), 'w'))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        for a in sys.argv[2:]:
            t = float(a); y, lab = frame(t)
            Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(os.path.join(WORK, f'still_{t:06.2f}.jpg'), quality=92)
            print(t, lab)
        sys.exit()
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    frames = [int(a) for a in sys.argv[2:]] or list(range(int(DUR * FPS)))
    with Pool(nw) as p:
        for k, _ in enumerate(p.imap_unordered(save, frames, chunksize=4)):
            if k % 100 == 0: print(k, '/', len(frames), flush=True)
    # one labels.json for captions.py
    labs = {}
    for i in range(int(DUR * FPS)):
        q = os.path.join(OUT, f'l_{i:05d}.json')
        if os.path.exists(q): labs[str(i)] = json.load(open(q))
    json.dump(labs, open(os.path.join(WORK, 'labels.json'), 'w'))
    print('done')

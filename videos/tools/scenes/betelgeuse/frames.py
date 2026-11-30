# «Бетельгейзе» — every frame, shot by shot (1080 × 1920, 30 fps), from the ground plates (plate.py) and the
# star renderers (star.py), with the real sky drawn on top (common.py).
#   python3 frames.py [from to]            frames already made are kept; labels -> labels_<from>.json
#   python3 frames.py stills 0.5,9,15      -> work/betelgeuse/still_<t>.jpg
# Voice (scene.json, video time): 0.15 hook · 2.50 «навіть удень» · 5.08 «Це Бетельгейзе» · 6.70 «плече Оріона» ·
# 8.04 size · 13.53 collapse, flash · 18.79 months by day, shadows by night · 24.00 fades · 25.30 no shoulder ·
# 28.36 safe · 29.95 500 ly · 32.87 when · 33.63 100 000 years · 36.77 this winter · 39.67 upper left of Orion ·
# 44.58 question; end card 46.8.
import json, math, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import *
import star as ST

W, H, FPS, DUR = 1080, 1920, 30, 50.0
OUT = os.path.join(WK, 'frames'); os.makedirs(OUT, exist_ok=True)
LABELS = {}

def cl(x): return min(1.0, max(0.0, x))
def sm(x): x = cl(x); return x * x * (3 - 2 * x)
def ease(x): x = cl(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def lerp(a, b, k): return a + (b - a) * k

# ------------------------------------------------------------------ ground plates
_PL = {}
def plate(name):
    if name not in _PL:
        d = dict(np.load(f'{WK}/plate_{name}.npz'))
        d['Hp'], d['Wp'] = d['mask'].shape
        _PL[name] = d
    return _PL[name]

def warp(arr, Mx):
    return cv2.warpAffine(arr, Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def ground(name, zoom=1.0, cx=0.5, cy=0.5, I=0.0, Im=0.0, expo=1.4, stars=1.0, betel='normal', orion=0.0,
           marker=0.0, shoulder_gone=0.0, glare_k=1.0, label_key=None, sat=1.0, bmag=None):
    """a frame from a plate: zoom about (cx, cy) (fractions of the plate), supernova intensity I (0 = Betelgeuse as
    it is now), Moon light Im; betel: 'normal' | 'sn' | 'gone'; orion: alpha of the constellation figure"""
    p = plate(name); Wp, Hp = p['Wp'], p['Hp']
    s = (W / Wp) * zoom
    Mx = np.array([[s, 0, W / 2 - cx * Wp * s], [0, s, H / 2 - cy * Hp * s]], np.float32)
    img = warp(p['A'], Mx)
    if I > 0: img = img + I * warp(p['B'], Mx)
    if Im > 0 and 'C' in p: img = img + Im * warp(p['C'], Mx)
    mask = warp(p['mask'], Mx)
    fov = math.radians(float(p['fov']))
    M = p['M']; fw, rt, up = p['fw'], p['rt'], p['up']
    def to_out(V):
        x, y, ok = project(np.atleast_2d(V), fw, rt, up, fov, Wp, Hp)
        return x * s + Mx[0, 2], y * s + Mx[1, 2], ok
    day = 'sun' in p and 'C' not in p and 'moon' not in p
    # stars: the brighter the sky (supernova, Moon, day), the fewer
    if not day and stars > 0:
        sky_b = I + 0.8 * Im
        lim = 6.6 - 2.2 * min(1.0, sky_b ** 0.5)
        hide = (BETEL,) if betel != 'normal' else ()
        star_layer(img, mask, M, to_out, gain=9.0 * stars * (zoom ** 0.3), lim=lim, faint=sky_b < 0.15, hide=hide, bmag=bmag,
                   bfade=1.0 - shoulder_gone)
    # the constellation figure
    if orion > 0: orion_figure(img, mask, M, to_out, orion, shoulder_gone)
    bx, by, _ = to_out(to_enu(M, BETEL_V))
    bx, by = float(bx[0]), float(by[0])
    if marker > 0: ring(img, bx, by, 46 * min(1.6, zoom ** 0.5), marker, (1.0, 0.62, 0.35))
    if shoulder_gone > 0 and orion > 0: ring(img, bx, by, 30, orion * shoulder_gone * 0.8, (0.7, 0.75, 0.85), dashed=True)
    # the Moon
    if 'moon' in p and Im > 0:
        mx, my, _ = to_out(p['moon'])
        moon_disc(img, float(mx[0]), float(my[0]), 0.26 * D2R / math.tan(fov / 2) * (Hp / 2) * s, p['moon'], p['sun'], fw, rt, up, Im)
        glare(img, float(mx[0]), float(my[0]), 520.0 * Im, (1.0, 0.95, 0.86), H, spikes=False, scale=2.6)
    if betel == 'sn' and I > 0:
        if day:
            glare(img, bx, by, 1100.0 * I * glare_k, (1.0, 1.0, 1.0), H, spikes=True, scale=1.0)
        else:
            glare(img, bx, by, 2600.0 * I * glare_k, (0.90, 0.95, 1.0), H, scale=1.15)
    if label_key:
        LABELS.setdefault(label_key, {})
    out = tonemap(img, expo=expo, sat=sat)
    return out, (bx, by), to_out

def star_layer(img, mask, M, to_out, gain, lim, faint, hide, bfade=1.0, bmag=None):
    for V, mag, col, isf in ((STAR_V, STAR_M, STAR_C, False), (FAINT_V, FAINT_M, FAINT_C, True)):
        if isf and not faint: continue
        E = V @ M.T
        alt = E[:, 2]
        X = 1.0 / np.maximum(alt + 0.025 * np.exp(-alt / 0.04), 0.02)
        m = mag + 0.22 * (X - 1)
        if bmag is not None and not isf: m = m.copy(); m[BETEL] = bmag + 0.22 * (X[BETEL] - 1)
        fl = gain * 10 ** (-0.4 * (m - 1.0)) * np.clip((lim - m) / 0.8, 0, 1)
        if not isf:
            for i in hide: fl[i] = 0.0
            fl[BETEL] *= bfade
        x, y, ok = to_out(E)
        ok = ok & (alt > -0.01) & (fl > 1e-4)
        # brighter stars look bigger (as in a photo): size classes by flux relative to a 2nd-magnitude star
        rel = fl / (gain * 10 ** (-0.4 * (2.0 - 1.0)))
        for lo, hi, sg in ((0, 0.4, 0.85), (0.4, 1.5, 1.4), (1.5, 5, 2.2), (5, 1e9, 3.2)):
            c_ = ok & (rel >= lo) & (rel < hi)
            if c_.any(): splat(img, x[c_], y[c_], fl[c_] * (sg / 0.85) ** 1.5, col[c_], sg, mask)
        b = ok & (rel > 0.8)
        if b.any(): splat(img, x[b], y[b], fl[b] * 0.5, col[b], 5.0, mask)
        if b.any(): splat(img, x[b], y[b], fl[b] * 0.25, col[b], 14.0, mask)

def _gc(a, b, n=24):
    w = math.acos(max(-1.0, min(1.0, float(a @ b))))
    if w < 1e-6: return [a]
    return [(math.sin((1 - k) * w) * a + math.sin(k * w) * b) / math.sin(w) for k in np.linspace(0, 1, n)]

def _hip(h): return STAR_V[int(np.where(STAR_ID == h)[0][0])]
# Orion's hourglass: shoulders (Betelgeuse, Bellatrix) and head (Meissa), the belt, the knees (Saiph, Rigel)
_BET, _BEL, _MEI, _MIN, _ALM, _ALK, _SAI, _RIG = (_hip(h) for h in (27989, 25336, 26207, 25930, 26311, 26727, 27366, 24436))
ORI_SEGS = [[_BET, _MEI, _BEL], [_BET, _ALK, _ALM, _MIN, _BEL], [_ALK, _SAI], [_MIN, _RIG]]

def orion_figure(img, mask, M, to_out, alpha, gone):
    lay = np.zeros((H, W), np.float32)
    lay2 = np.zeros((H, W), np.float32)
    for seg in ORI_SEGS:
        for a, b in zip(seg, seg[1:]):
            to_b = float(a @ BETEL_V) > 0.99999 or float(b @ BETEL_V) > 0.99999
            pts = np.array(_gc(a, b))
            x, y, ok = to_out(pts @ M.T)
            if not ok.all(): continue
            P = np.stack([x, y], 1)
            # shorten the line ends so the stars stay clear
            d = np.cumsum(np.r_[0, np.hypot(*np.diff(P, axis=0).T)]); L = d[-1]
            if L < 40: continue
            keep = (d > 16) & (d < L - 16)
            Q = (P[keep] * 4).astype(np.int32)
            tgt = lay2 if (to_b and gone > 0) else lay
            cv2.polylines(tgt, [Q], False, 1.0, thickness=2, lineType=cv2.LINE_AA, shift=2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.6)
    a = alpha * 0.42
    img += (lay * mask * a)[..., None] * np.array([0.55, 0.70, 1.0], np.float32) * 0.35
    if gone > 0:
        lay2 = cv2.GaussianBlur(lay2, (0, 0), 0.6)
        img += (lay2 * mask * a * (1 - 0.7 * gone))[..., None] * np.array([0.55, 0.70, 1.0], np.float32) * 0.35

def ring(img, x, y, r, alpha, col, dashed=False):
    lay = np.zeros((H, W), np.float32)
    if dashed:
        for k in range(16):
            a0 = k * 22.5; cv2.ellipse(lay, (int(x * 4), int(y * 4)), (int(r * 4), int(r * 4)), 0, a0, a0 + 12, 1.0, 2 * 4 // 2, cv2.LINE_AA, 2)
    else:
        cv2.circle(lay, (int(x * 4), int(y * 4)), int(r * 4), 1.0, 3, cv2.LINE_AA, 2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.7)
    img += (lay * alpha * 0.35)[..., None] * np.array(col, np.float32)

_MOONTEX = None
def moon_disc(img, x, y, r, mv, sv, fw, rt, up, I):
    # the Moon's disc: texture, lit from the Sun's direction (phase), at radius r px
    global _MOONTEX
    if _MOONTEX is None:
        _MOONTEX = np.asarray(Image.open(os.path.join(TOOLS, '..', '..', 'planetarium', 'textures', 'moon_2k.jpg')).convert('L'), np.float32) / 255
    R = int(math.ceil(r + 2))
    xs = np.arange(int(x) - R, int(x) + R + 1); ys = np.arange(int(y) - R, int(y) + R + 1)
    X, Y = np.meshgrid(xs + 0.5 - x, ys + 0.5 - y)
    rr = np.sqrt(X * X + Y * Y) / r
    inside = np.clip((1.0 - rr) * r + 0.5, 0, 1)
    nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    # surface normal in the camera frame (x right, y up, z toward the viewer) -> world
    nx, ny = X / r, -Y / r
    N = nx[..., None] * rt + ny[..., None] * up - nz[..., None] * fw
    sun_dir = nrm(sv - mv * 0.00257)                      # the Sun is far; to first order the same direction
    lam = np.clip(N @ sun_dir, 0, 1)
    # texture: longitude/latitude of the normal in a frame facing the Earth
    u = 0.5 + np.arctan2(nx, nz) / (2 * math.pi); v = 0.5 - np.arcsin(np.clip(ny, -1, 1)) / math.pi
    th, tw = _MOONTEX.shape
    tex = _MOONTEX[np.clip((v * th).astype(int), 0, th - 1), np.clip((u * tw).astype(int), 0, tw - 1)]
    val = lam ** 0.8 * (0.55 + 0.9 * tex) * inside * 18.0 * I
    y0, x0 = int(y) - R, int(x) - R
    ys0, xs0 = max(0, y0), max(0, x0); ys1, xs1 = min(H, y0 + 2 * R + 1), min(W, x0 + 2 * R + 1)
    if ys1 <= ys0 or xs1 <= xs0: return
    sub = val[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    img[ys0:ys1, xs0:xs1] = img[ys0:ys1, xs0:xs1] * (1 - inside[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0, None] * 0.9) + sub[..., None] * np.array([1.0, 0.96, 0.90], np.float32)

_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1.0 - 0.28 * (((_xx - W / 2) / (W * 0.75)) ** 2 + ((_yy - H * 0.45) / (H * 0.62)) ** 2) ** 1.4).clip(0.55, 1.0)
VIG = (VIG * (1.0 - 0.22 * np.clip((_yy - H * 0.68) / (H * 0.32), 0, 1) ** 1.5))[..., None]
def finish(y, t):
    return grain(y * VIG, 0.010, seed=int(t * FPS))

# ------------------------------------------------------------------ shots (video time t)
# plate 'hook' geometry helpers: where Betelgeuse / Orion sit on the plate (fractions), for zoom targets
def _plate_point(name, V):
    p = plate(name)
    x, y, ok = project(np.atleast_2d(to_enu(p['M'], V)), p['fw'], p['rt'], p['up'], math.radians(float(p['fov'])), p['Wp'], p['Hp'])
    return float(x[0]) / p['Wp'], float(y[0]) / p['Hp']

def _ori_centre():
    # the middle of Orion's belt (Alnilam, HIP 26311)
    i = int(np.where(STAR_ID == 26311)[0][0]); return STAR_V[i]

def shot_hook(t):
    # 0–2.45: the supernova blazes over the clearing; a slow push in
    k = t / 2.45
    y, b, _ = ground('hook', zoom=1.0 + 0.035 * ease(k), cx=0.5, cy=0.47, I=1.0, betel='sn', expo=1.45)
    return y

def shot_day(t):
    # 2.45–4.9: «навіть удень» — a bright point in the blue March sky, the Sun low behind us
    k = (t - 2.45) / 2.45
    y, b, _ = ground('day', zoom=1.02 + 0.04 * ease(k), cx=0.5, cy=0.46, I=1.0, betel='sn', expo=0.85, sat=1.05)
    return y

def shot_orion(t):
    # 4.9–7.85: the normal sky, Betelgeuse as it is now; zoom toward Orion, the figure draws in, Betelgeuse ringed
    k = (t - 4.9) / 2.95
    bx, by = _plate_point('hook', BETEL_V); ox, oy = _plate_point('hook', _ori_centre())
    cx = lerp(0.5, (bx + ox) / 2, ease(k)); cy = lerp(0.47, (by + oy) / 2, ease(k))
    y, b, _ = ground('hook', zoom=1.0 + 0.9 * ease(k), cx=cx, cy=cy, I=0.0, betel='normal', expo=1.6,
                     orion=sm((t - 5.3) / 0.8), marker=sm((t - 6.6) / 0.5))
    LABELS[str(round(t * FPS))] = {'betel': [b[0], b[1], sm((t - 5.1) / 0.5)], 'orion': [None, None, sm((t - 6.7) / 0.5)]}
    return y

def shot_moon(t):
    # 16.3–18.65: the supernova and the Moon side by side, both lighting the treetops
    k = (t - 16.3) / 2.35
    y, b, to_out = ground('moon', zoom=1.0 + 0.03 * k, cx=0.5, cy=0.5, I=1.0, Im=1.0, betel='sn', expo=1.25, glare_k=0.6)
    p = plate('moon'); mx, my, _ = to_out(p['moon'])
    LABELS[str(round(t * FPS))] = {'sn': [b[0], b[1], sm((t - 16.6) / 0.4)], 'moon': [float(mx[0]), float(my[0]), sm((t - 16.8) / 0.4)]}
    return y

def shot_day2(t):
    # 18.65–21.0: «кілька місяців — удень»: the day plate, a slow pan
    k = (t - 18.65) / 2.35
    y, b, _ = ground('day', zoom=1.12, cx=lerp(0.47, 0.53, k), cy=0.44, I=1.0, betel='sn', expo=0.85, sat=1.05)
    return y

def shot_shadows(t):
    # 21.0–24.0: «а вночі від неї падатимуть тіні»: from a drone, the lacy shadows across the snow
    k = (t - 21.0) / 3.0
    y, b, _ = ground('shadows', zoom=1.0 + 0.06 * ease(k), cx=0.5, cy=lerp(0.52, 0.48, k), I=1.0, betel='sn', expo=1.45)
    return y

def shot_fade(t):
    # 24.0–28.2: it fades over months (the land darkens, the shadows go), Betelgeuse's place is left empty;
    # the figure of Orion appears without its shoulder
    k = (t - 24.0) / 4.2
    f = cl((t - 24.1) / 2.6)
    I = (1.0 - f) ** 2.2
    gone = sm((t - 26.2) / 0.8)
    y, b, _ = ground('hook', zoom=1.10 + 0.12 * ease(k), cx=0.55, cy=0.43, I=I, betel='sn' if I > 0.002 else 'gone',
                     expo=1.45 + 0.25 * f, orion=sm((t - 25.2) / 0.8), shoulder_gone=gone, glare_k=1.0)
    LABELS[str(round(t * FPS))] = {'gone': [b[0], b[1], sm((t - 26.5) / 0.5)]}
    return y

def shot_now(t):
    # 36.6–43.6: this winter's evening: Orion as it is, Betelgeuse ringed «у лівому верхньому куті»
    k = (t - 36.6) / 7.0
    bx, by = _plate_point('now', BETEL_V); ox, oy = _plate_point('now', _ori_centre())
    y, b, _ = ground('now', zoom=1.0 + 0.55 * ease(k), cx=lerp(0.5, (bx + ox) / 2, ease(k)), cy=lerp(0.47, (by + oy) / 2 + 0.03, ease(k)),
                     I=0.0, betel='normal', expo=1.6, orion=sm((t - 38.8) / 0.8), marker=sm((t - 39.9) / 0.5))
    LABELS[str(round(t * FPS))] = {'betel': [b[0], b[1], sm((t - 40.0) / 0.5)]}
    return y

def shot_flare(t):
    # 43.6–50: the end — it flares up right now: the clearing lights up, shadows race out
    f = sm((t - 43.75) / 0.9)
    k = (t - 43.6) / 6.4
    y, b, _ = ground('hook', zoom=1.0 + 0.03 * ease(k), cx=0.5, cy=0.47, I=f, betel='sn' if f > 0.003 else 'normal', expo=1.5 - 0.05 * f,
                     glare_k=1.0 + 0.6 * max(0.0, 1.0 - abs(t - 44.4) / 0.4))
    return y

# ------------------------------------------------------------------ the star (3-D)
RB_AU = 764 * 0.00465047          # Betelgeuse's radius ≈ 764 R☉ (Joyce et al. 2020) ≈ 3.55 AU
ORBITS = [('mercury', 0.387, (0.75, 0.75, 0.75)), ('venus', 0.723, (1.0, 0.9, 0.7)), ('earth', 1.0, (0.45, 0.7, 1.0)),
          ('mars', 1.524, (1.0, 0.55, 0.4)), ('jupiter', 5.203, (1.0, 0.85, 0.65))]

def star_cam(d, az, el, tgt=(0, 0, 0)):
    a, e = math.radians(az), math.radians(el)
    cam = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]) * d + np.asarray(tgt, float)
    fw = nrm(np.asarray(tgt, float) - cam); rt = nrm(np.cross(fw, [0, 0, 1])); up = np.cross(rt, fw)
    return cam, fw, rt, up

STAR_ART = 2.0
STAR_EXPO = 0.55
def star_img(cam, fw, rt, up, fov, R, tm, flash=0.0, grow=0.0, bright=1.0, stars=1.0, dust=0.0, ss=1, sme=0.0, sme_dir=(0, 0, 1)):
    P = np.array([R, bright, dust, 4.0, tm, flash, grow, stars, 1.0, 1.0, STAR_ART, sme, sme_dir[0], sme_dir[1], sme_dir[2]])
    out = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
    ST.render(cam, fw, rt, up, math.radians(fov), W, H, ss, P, out, al)
    # crisper surface detail (a gentle unsharp mask on the disc)
    out = out + 0.7 * (out - cv2.GaussianBlur(out, (0, 0), 1.6)) * al[..., None]
    return np.maximum(out, 0), al

def proj3(cam, fw, rt, up, fov, P):
    d = np.atleast_2d(P) - cam; z = d @ fw
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    return W / 2 + (d @ rt) / np.maximum(z, 1e-6) * f, H / 2 - (d @ up) / np.maximum(z, 1e-6) * f, z

def shot_size(t):
    # 7.85–13.3: up to Betelgeuse, then back out: at the Sun's place it would reach past the orbit of Mars
    a = cl((t - 7.85) / 1.5); b = cl((t - 9.3) / 3.8)
    d = RB_AU * (lerp(3.2, 2.25, ease(a)) if t < 9.3 else lerp(2.25, 6.4, ease(b)))
    cam, fw, rt, up = star_cam(d, 18 + 10 * (t - 7.85) / 5.45, lerp(12, 48, ease(b)))
    fov = 50
    img, al = star_img(cam, fw, rt, up, fov, RB_AU, 10 + t * 0.6, bright=1.0, stars=0.9)
    img = bloom(img, 0.06, (6, 24, 70))
    # the orbits: in the ecliptic plane round the star's centre; hidden behind the star, faint (x-ray) inside it
    oa = sm((t - 9.9) / 0.8)
    lab = {}
    if oa > 0:
        lay = np.zeros((H, W, 3), np.float32)
        for i, (nm, a_, col) in enumerate(ORBITS):
            th = np.linspace(0, 2 * math.pi, 721)
            P = np.stack([a_ * np.cos(th), a_ * np.sin(th), np.zeros_like(th)], 1)
            x, y, z = proj3(cam, fw, rt, up, fov, P)
            # occluded by the star? (ray camera -> point meets the sphere first)
            dv = P - cam; L = np.linalg.norm(dv, axis=1); dn = dv / L[:, None]
            bq = dn @ cam; cq = cam @ cam - RB_AU ** 2; disc = bq * bq - cq
            th_hit = -bq - np.sqrt(np.maximum(disc, 0))
            behind = (disc > 0) & (th_hit < L) & (th_hit > 0)
            inside = a_ < RB_AU
            vis = np.where(behind, 0.85 if inside else 0.0, 1.0)
            if inside:
                # dashed
                vis = vis * ((np.arange(len(th)) // 5) % 2 == 0)
            al_i = oa * sm((t - 9.9 - 0.25 * i) / 0.6)
            for j in range(len(th) - 1):
                if vis[j] <= 0 or z[j] <= 0: continue
                cv2.line(lay, (int(x[j] * 4), int(y[j] * 4)), (int(x[j + 1] * 4), int(y[j + 1] * 4)),
                         tuple(float(c) * vis[j] * al_i for c in col), 2, cv2.LINE_AA, 2)
            # the label at the orbit's nearest point to the camera, front side
            k = int(np.argmin(np.where(z > 0, np.hypot(x - W / 2, y - H * 0.80), 1e9)))
            lab[nm] = [float(x[k]), float(y[k]), al_i]
        img = img * (1 - 0.45 * oa) + cv2.GaussianBlur(lay, (0, 0), 0.7) * 1.6
        sx_, sy_, _z = proj3(cam, fw, rt, up, fov, np.zeros(3))
        glare(img, float(sx_[0]), float(sy_[0]), 6.0 * oa, (1.0, 0.95, 0.8), H, spikes=False, scale=0.5)
        lab['sun'] = [float(sx_[0]), float(sy_[0]), oa]
    LABELS[str(round(t * FPS))] = lab
    y = tonemap(img, expo=0.62, presat=1.35)
    return y

EJ_EXPO = 0.3
def shot_boom(t):
    # 13.3–16.3: the core collapses (nothing shows yet), then the shock breaks out — a flash — and the star is
    # torn apart: the ejecta expand, hot inside, Rayleigh–Taylor fingers at the edge
    R = 1.0
    if t < 14.25:
        k = (t - 13.3) / 0.95
        cam, fw, rt, up = star_cam(lerp(2.6, 2.35, k), 30 + 6 * k, 10)
        img, al = star_img(cam, fw, rt, up, 50, R, 40 + t * 0.6, bright=1.0 - 0.06 * math.sin(k * 20) * k, stars=0.9)
        img = bloom(img, 0.06, (6, 24, 70))
        return tonemap(img, expo=0.62, presat=1.35)
    if t < 14.75:
        k = (t - 14.25) / 0.5
        fl = sm(k * 1.6)
        cam, fw, rt, up = star_cam(2.35 + 0.3 * k, 36, 10)
        img, al = star_img(cam, fw, rt, up, 50, R, 40 + t * 0.6, flash=fl, grow=0.05 * k, bright=1.0, stars=0.9)
        boost = ((13000 / 3600) ** 4) ** fl
        img = bloom(img / boost * (1 + 5 * fl), 0.16, (6, 24, 90))
        return tonemap(img, expo=0.62 + 1.5 * fl, presat=1.2)
    k = (t - 14.75) / 1.55
    cam, fw, rt, up = star_cam(lerp(3.0, 8.8, ease(k)), 36 + 10 * k, 10 + 6 * k)
    E = np.array([lerp(1.05, 2.9, 1 - (1 - k) ** 1.6), 1.0, 0.3 + 0.8 * k, 1.0, 1.5 * (1 - k) ** 2 + 0.15, 0.18])
    out = np.zeros((H // 2, W // 2, 3), np.float32)
    ST.ejecta(cam, fw, rt, up, math.radians(50), W // 2, H // 2, E, out)
    out = cv2.resize(out, (W, H), interpolation=cv2.INTER_CUBIC)
    out = bloom(out, 0.14, (5, 20, 70))
    white = max(0.0, 1.0 - k * 5.0) ** 2
    y = tonemap(out, expo=EJ_EXPO * (1 + 1.5 * white), presat=1.5)
    return np.clip(y + white * 0.6, 0, 1)

def shot_alive(t):
    # 32.6–36.6: Betelgeuse today — still alive, slowly churning; «найімовірніше, через сотню тисяч років»
    k = (t - 32.6) / 4.0
    cam, fw, rt, up = star_cam(lerp(3.4, 2.9, ease(k)), 200 + 12 * k, 14)
    img, al = star_img(cam, fw, rt, up, 50, 1.0, 80 + t * 1.2, bright=1.0, stars=0.9)
    img = bloom(img, 0.10, (6, 30, 120))
    return tonemap(img, expo=STAR_EXPO, presat=1.25)

# ------------------------------------------------------------------ how far: 548 light years
_rng = np.random.default_rng(21)
FIELD = _rng.uniform(-900, 900, (14000, 3)) * np.array([1.0, 1.0, 0.8]) + np.array([0, 0, 274])
FIELD_B = _rng.pareto(1.8, len(FIELD)) * 0.5 + 0.2
FIELD_C = np.array([bv_rgb(x) for x in _rng.normal(0.7, 0.4, len(FIELD))])
BPOS = np.array([0.0, 0.0, 548.0])

def shot_far(t):
    # 28.2–32.6: the Sun and Betelgeuse 548 light years apart; the zone where a supernova would harm life
    # (~50 light years) is a small sphere far from us
    k = (t - 28.2) / 4.4
    tgt = np.array([0, 0, lerp(268, 292, ease(k))])
    cam, fw, rt, up = star_cam(lerp(700, 820, ease(k)), lerp(-26, -12, k), lerp(8, 4, k), tgt)
    fov = 55
    img = np.zeros((H, W, 3), np.float32)
    x, y, z = proj3(cam, fw, rt, up, fov, FIELD)
    ok = z > 1
    fl = FIELD_B / np.maximum(z / 500, 0.3) ** 2 * 0.9
    splat(img, x[ok], y[ok], fl[ok], FIELD_C[ok], 0.8)
    # the Milky Way's glow behind (soft band)
    yy = np.arange(H, dtype=np.float32)[:, None]; xx = np.arange(W, dtype=np.float32)[None, :]
    band = np.exp(-((yy - (H * 0.35 + 0.25 * (xx - W / 2))) / 260) ** 2) * 0.010
    img += band[..., None] * np.array([0.8, 0.8, 1.0], np.float32)
    # the Sun
    sx, sy, sz = proj3(cam, fw, rt, up, fov, np.zeros(3))
    glare(img, float(sx[0]), float(sy[0]), 160.0, (1.0, 0.92, 0.75), H, spikes=True, scale=0.8)
    # the supernova remnant at Betelgeuse's place, and the danger sphere (50 ly)
    bx, by, bz = proj3(cam, fw, rt, up, fov, BPOS)
    f = (H / 2) / math.tan(math.radians(fov) / 2)
    rpx = 50.0 / float(bz[0]) * f
    yy2, xx2 = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt((xx2 - bx[0]) ** 2 + (yy2 - by[0]) ** 2) / rpx
    inside = rr < 1
    shell = np.where(inside, 1.0 / np.sqrt(np.maximum(1 - rr ** 2, 0.02)), 0.0) * 0.010 + np.exp(-((rr - 1) / 0.012) ** 2) * 0.05
    a_z = sm((t - 28.7) / 0.7)
    img += (shell * a_z)[..., None] * np.array([1.0, 0.45, 0.35], np.float32)
    glare(img, float(bx[0]), float(by[0]), 120.0, (0.95, 0.85, 1.0), H, spikes=False, scale=0.9)
    neb = np.exp(-rr ** 2 / 0.02) * 0.05
    img += neb[..., None] * np.array([0.6, 0.7, 1.0], np.float32)
    # the line between
    la = sm((t - 29.9) / 0.8)
    if la > 0:
        lay = np.zeros((H, W), np.float32)
        n = 60; pts = []
        for i in range(n + 1):
            P = BPOS * i / n
            px, py, pz = proj3(cam, fw, rt, up, fov, P); pts.append((px[0], py[0]))
        pts = np.array(pts)
        # shorten at both ends
        seg = pts[3:-int(n * 0.11)]
        cv2.polylines(lay, [(seg * 4).astype(np.int32)], False, 1.0, 2, cv2.LINE_AA, 2)
        lay = cv2.GaussianBlur(lay, (0, 0), 0.7)
        img += (lay * la * 0.5)[..., None] * np.array([1.0, 0.85, 0.6], np.float32)
    mid = BPOS * 0.5
    mx, my, _ = proj3(cam, fw, rt, up, fov, mid)
    LABELS[str(round(t * FPS))] = {'sunlab': [float(sx[0]), float(sy[0]), sm((t - 28.5) / 0.5)],
                                   'zone': [float(bx[0]), float(by[0] - rpx), a_z], 'dist': [float(mx[0]), float(my[0]), la]}
    return tonemap(img, expo=1.6, presat=1.2)

# ------------------------------------------------------------------ the timeline (long version, 82.55 s)
# Voice blocks (build_voice.py): 0.15 hook · 5.26 Betelgeuse, size · 13.68 the Great Dimming · 28.14 the companion ·
# 32.50 collapse, flash · 37.84 neutrinos · 44.08 by day, shadows, fades · 53.68 neutron star · 61.06 safe, when,
# this winter · 77.24 question.  Old (short-version) shots are reused with a time shift.
class Sh:
    # a shot from the short version, shifted by dt seconds; its labels are re-keyed to the new frame
    def __init__(s, fn, dt=0.0): s.fn, s.dt = fn, dt
    def __call__(s, t):
        global LABELS
        saved = LABELS; LABELS = {}
        try:
            y = s.fn(t - s.dt)
        finally:
            tmp = LABELS; LABELS = saved
        for v in tmp.values(): LABELS[str(round(t * FPS))] = v
        return y

def _late(name):
    # shots defined in shots2.py (imported lazily to avoid a cycle)
    def f(t):
        import shots2
        return getattr(shots2, name)(t)
    return f

# 30.11: the neutron-star line grew by 155 frames («…Чайна ложка її речовини важила б мільярд тонн — про це в нас є
# окреме відео»): the neutron-star shot is longer and everything after it is 5.1667 s later (frames renumbered).
NSX = 155 / 30.0
DUR = 82.55 + NSX
SHOTS = [(0.0, 2.45, Sh(shot_hook)), (2.45, 5.0, Sh(shot_day)), (5.0, 8.03, Sh(shot_orion, 0.18)),
         (8.03, 13.5, Sh(shot_size, 0.18)),
         (13.5, 20.9, Sh(_late('shot_dim_sky'))), (20.9, 27.9, Sh(_late('shot_dim_star'))),
         (27.9, 32.27, Sh(_late('shot_companion'))),
         (32.27, 35.27, Sh(shot_boom, 18.97)), (35.27, 37.7, Sh(shot_moon, 18.97)),
         (37.7, 43.94, Sh(_late('shot_neutrino'))),
         (43.94, 46.29, Sh(shot_day2, 25.29)), (46.29, 49.29, Sh(shot_shadows, 25.29)), (49.29, 53.49, Sh(shot_fade, 25.29)),
         (53.49, 60.9 + NSX, Sh(_late('shot_neutron'))),
         (60.9 + NSX, 65.3 + NSX, Sh(shot_far, 32.70 + NSX)), (65.3 + NSX, 69.3 + NSX, Sh(shot_alive, 32.70 + NSX)),
         (69.3 + NSX, 76.3 + NSX, Sh(shot_now, 32.70 + NSX)), (76.3 + NSX, DUR, Sh(shot_flare, 32.70 + NSX))]
XF = 0.25          # crossfade at most cuts
NO_XF = {7}        # not out of the explosion

def frame_at(t):
    for i, (a, b, fn) in enumerate(SHOTS):
        if a <= t < b:
            y = fn(t)
            if i + 1 < len(SHOTS) and t > b - XF and i not in NO_XF:
                nx = SHOTS[i + 1][2]
                k = (t - (b - XF)) / XF
                y = y * (1 - k) + nx(b + 0.001) * k
            return finish(y, t)
    return finish(SHOTS[-1][2](DUR - 0.01), t)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        for ts in sys.argv[2].split(','):
            t = float(ts); save(frame_at(t), f'{WK}/still_{ts}.jpg'); print('still', ts)
        sys.exit()
    f0 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    f1 = int(sys.argv[2]) if len(sys.argv) > 2 else int(round(DUR * FPS))
    for i in range(f0, f1):
        fn = os.path.join(OUT, f'f_{i:05d}.jpg')
        if os.path.exists(fn): continue
        save(frame_at(i / FPS), fn)
        if i % 30 == 0: print('frame', i, flush=True)
    json.dump(LABELS, open(os.path.join(WK, f'labels_{f0}.json'), 'w'))

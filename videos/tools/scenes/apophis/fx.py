# Shared drawing helpers (copied from winter_sun/render.py): keyframes, glowing lines and dots, projection, post.
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'sun_imagine'))
from common import sm, lerp, lerpv, project, bloom, tonemap, vignette, W, H

# ---------------------------------------------------------------- helpers
def keys(t, ks):
    if t <= ks[0][0]: return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            k = sm((t - t0) / (t1 - t0))
            return lerpv(v0, v1, k) if isinstance(v0, np.ndarray) else lerp(v0, v1, k)
    return ks[-1][1]

def logkeys(t, ks):
    if t <= ks[0][0]: return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            return math.exp(lerp(math.log(v0), math.log(v1), sm((t - t0) / (t1 - t0))))
    return ks[-1][1]

def glow_lines(img, pts, col, w=2.0, gain=1.0, halo=1.0, dash=0.0, closed=False):
    """antialiased glowing polyline into the HDR image; pts: (N, 2) screen px (NaN breaks the line); dash: px period"""
    pts = np.asarray(pts, float)
    segs = list(zip(pts[:-1], pts[1:])) + ([(pts[-1], pts[0])] if closed else [])
    col = np.asarray(col, np.float32)
    run = 0.0
    sig = max(2.0, w * 2.2) * halo
    for p0, p1 in segs:
        if not (np.all(np.isfinite(p0)) and np.all(np.isfinite(p1))): continue
        L = float(np.hypot(*(p1 - p0)))
        if L < 1e-6: continue
        if dash > 0:
            ph0 = run % dash; run += L
            # cut the segment into the "on" halves of the dash period
            pieces = []; s = -ph0
            while s < L:
                a, b = max(0.0, s), min(L, s + dash * 0.55)
                if b > a: pieces.append((p0 + (p1 - p0) * a / L, p0 + (p1 - p0) * b / L))
                s += dash
        else:
            pieces = [(p0, p1)]
        for a, b in pieces:
            pad = sig * 3 + w
            x0 = int(max(0, math.floor(min(a[0], b[0]) - pad))); x1 = int(min(W, math.ceil(max(a[0], b[0]) + pad)))
            y0 = int(max(0, math.floor(min(a[1], b[1]) - pad))); y1 = int(min(H, math.ceil(max(a[1], b[1]) + pad)))
            if x1 <= x0 or y1 <= y0: continue
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
            d = b - a; LL = float(d @ d)
            tt = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / max(LL, 1e-9), 0, 1)
            dist = np.hypot(xx - (a[0] + tt * d[0]), yy - (a[1] + tt * d[1]))
            core = np.clip(w / 2 + 0.5 - dist, 0, 1)
            gl = np.exp(-dist ** 2 / (2 * sig * sig)) * 0.35 * halo
            v = np.maximum(core, gl) * gain
            reg = img[y0:y1, x0:x1]
            reg += (v[..., None] * col)

def glow_dot(img, x, y, r, col, gain=1.0, halo=3.0):
    pad = int(r * halo * 3 + 4)
    x0, x1 = max(0, int(x - pad)), min(W, int(x + pad)); y0, y1 = max(0, int(y - pad)), min(H, int(y + pad))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    d = np.hypot(xx - x, yy - y)
    v = np.clip(r + 0.5 - d, 0, 1) + 0.5 * np.exp(-(d / (r * halo)) ** 2)
    img[y0:y1, x0:x1] += v[..., None] * np.asarray(col, np.float32) * gain

def proj1(c, X):
    x, y, z = project(c, np.asarray(X, float)[None])
    return float(x[0]), float(y[0]), float(z[0])

def proj_many(c, P):
    x, y, z = project(c, P)
    out = np.stack([x, y], 1)
    out[z <= 1e-9] = np.nan
    return out

# ---------------------------------------------------------------- the orbit (ecliptic frame, million km)
A_AU = 149.598; ECC = 0.01671
EPS = math.radians(23.44)
L_PERI = math.radians(102.9)                 # the Earth's heliocentric longitude at perihelion (3 Jan)
AX = np.array([0.0, math.sin(EPS), math.cos(EPS)])   # the north pole direction (ecliptic frame)
R_SUN = 0.6957; R_EARTH = 0.006371           # million km

SAT, CURVE = 1.12, 1.05
def post(img, expo=1.0, thr=1.1, bk=0.5, vig=0.22, grade=False):
    img = np.nan_to_num(img, nan=0.0, posinf=20.0, neginf=0.0)
    img = bloom_smooth(img, thr, bk, 1.0)
    y = tonemap(vignette(img, vig), expo)
    if grade:
        # the globe: richer, darker in the mid-tones
        l = y.mean(axis=2, keepdims=True)
        y = np.clip(l + (y - l) * SAT, 0, 1) ** CURVE
    return y

# ---------------------------------------------------------------- ORBIT: the real orbit


def bloom_smooth(img, thr=1.0, k=0.6, wide=1.0):
    """common.bloom, but the glow is scaled back up smoothly (bilinear) instead of in 4x4 blocks"""
    from scipy.ndimage import gaussian_filter, zoom
    b = np.clip(img - thr, 0, 40).astype(np.float32)
    if b.max() <= 0: return img
    s = b.reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3))
    acc = (gaussian_filter(s, (2, 2, 0)) * 0.6 + gaussian_filter(s, (7, 7, 0)) * 0.45 +
           gaussian_filter(s, (22, 22, 0)) * 0.35 * wide + gaussian_filter(s, (60, 60, 0)) * 0.25 * wide)
    up = zoom(acc, (4, 4, 1), order=1)
    return img + up[:H, :W] * k

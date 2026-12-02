# «Апофіс» — the Earth the way the author liked it in «Бетельгейзе» (shots2.shot_neutrino): a bright, saturated globe,
# soft real clouds (NASA cloud map, smoothly upsampled — no thresholding, so no blocky patches), city lights on the night
# side, a glowing blue limb. Here with the 16k Blue Marble map (work/sun_imagine/day.npy) for more detail, and in the
# Earth-fixed frame (km) of render.py.  earth(img, c_km, sun) adds the Earth into img (linear HDR).
import math, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
TEX = os.path.abspath(os.path.join(TOOLS, '../../planetarium/textures'))
RE = 6371.0
_T = {}
def _tex():
    if not _T:
        S = os.path.join(TOOLS, 'work', 'sun_imagine')
        _T['day'] = np.load(os.path.join(S, 'day.npy'), mmap_mode='r')          # 16384 x 8192 RGB
        _T['night'] = np.load(os.path.join(S, 'night.npy'), mmap_mode='r')      # 16384 x 8192 L
        cl = Image.open(os.path.join(TEX, 'earth_clouds.png')).convert('L').resize((4096, 2048), Image.LANCZOS)
        _T['clouds'] = np.asarray(cl, np.float32) / 255.0
    return _T

def _samp(img, u, v, order=1):
    """bilinear lookup by fancy indexing (works on the uint8 memory-mapped maps without loading them)"""
    h, w = img.shape[0], img.shape[1]
    x = (u % 1.0) * w - 0.5; y = np.clip(v * h - 0.5, 0, h - 1.001)
    x0 = np.floor(x).astype(np.int64); y0 = y.astype(np.int64); fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    x0 %= w; x1 = (x0 + 1) % w; y1 = np.minimum(y0 + 1, h - 1)
    if img.ndim == 3: fx = fx[:, None]; fy = fy[:, None]
    a = img[y0, x0].astype(np.float32); b = img[y0, x1].astype(np.float32)
    c = img[y1, x0].astype(np.float32); d = img[y1, x1].astype(np.float32)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def earth(img, c, sun, cloud_k=0.85, night_k=1.0, gain=1.0, rim_k=1.0, airglow=0.0):
    o, f, r, u, k = c
    o = np.asarray(o, float); sun = np.asarray(sun, float)
    H, W = img.shape[:2]
    # the Earth's disc on screen (with the limb glow), to trace only there
    d = -o; z = d @ f
    if z <= 0: return
    cx = W / 2 + k * (d @ r) / z; cy = H / 2 - k * (d @ u) / z
    # the bounding box of the limb (+ glow): project a ring of points around the planet's silhouette
    D = np.linalg.norm(o); w_ = -o / D
    e1 = np.cross(w_, [0.0, 0.0, 1.0]); e1 = e1 / (np.linalg.norm(e1) + 1e-12); e2 = np.cross(w_, e1)
    Rl = RE * 1.13; dl = (D * D - RE * RE) / D
    pts = []
    for a_ in np.linspace(0, 2 * math.pi, 72, endpoint=False):
        Q = o + w_ * dl + (e1 * math.cos(a_) + e2 * math.sin(a_)) * Rl
        q = Q - o; zq = q @ f
        if zq <= 1e-6: pts = None; break
        pts.append((W / 2 + k * (q @ r) / zq, H / 2 - k * (q @ u) / zq))
    if pts is None:
        x0, x1, y0, y1 = 0, W, 0, H
    else:
        P_ = np.array(pts)
        x0, x1 = int(max(0, P_[:, 0].min() - 8)), int(min(W, P_[:, 0].max() + 8))
        y0, y1 = int(max(0, P_[:, 1].min() - 8)), int(min(H, P_[:, 1].max() + 8))
    if x1 <= x0 or y1 <= y0: return
    T = _tex()
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - W / 2) / k; Y = -(yy + 0.5 - H / 2) / k
    Dv = f[None, None] + X[..., None] * r[None, None] + Y[..., None] * u[None, None]
    Dv /= np.linalg.norm(Dv, axis=2, keepdims=True)
    b = Dv @ o; cc = o @ o - RE * RE; disc = b * b - cc
    hit = disc > 0
    tt = -b - np.sqrt(np.maximum(disc, 0))
    out = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
    if hit.any():
        P = (o[None] + Dv[hit] * tt[hit][:, None]) / RE
        lat = np.arcsin(np.clip(P[:, 2], -1, 1)); lon = np.arctan2(P[:, 1], P[:, 0])
        uu = (lon + math.pi) / (2 * math.pi); vv = (math.pi / 2 - lat) / math.pi
        day = (_samp(T['day'], uu, vv) / 255.0) ** 2.2
        ngt = (_samp(T['night'], uu, vv) / 255.0) ** 2.2
        cld = np.clip(_samp(T['clouds'], uu, vv) * 1.05, 0, 1) * cloud_k
        ndl = P @ sun
        lit = np.clip(ndl * 1.2 + 0.08, 0, 1)
        # a soft, warm terminator band
        warm = np.exp(-((ndl - 0.03) / 0.12) ** 2)
        surf = day * (1 - cld[:, None] * 0.85) + cld[:, None] * 0.95
        col = surf * lit[:, None] * 1.6
        col *= (1 + warm[:, None] * np.array([0.25, 0.05, -0.15]))
        # the air: bluish haze growing towards the limb on the day side
        mu = np.clip(-(Dv[hit] * P).sum(1), 0, 1)
        haze = (1 - mu) ** 3
        col = col * (1 - 0.35 * haze[:, None]) + (haze * lit)[:, None] * np.array([0.25, 0.45, 0.95]) * 0.9
        nl = ngt[:, None] * np.clip(-ndl * 4, 0, 1)[:, None] * (1 - cld)[:, None] * np.array([1.6, 1.25, 0.7]) * 0.9 * night_k
        out[hit] = (col + nl) * gain
    # the limb glow (on the lit side brighter)
    imp = np.sqrt(np.maximum(o @ o - b * b, 0)) / RE
    rim = np.exp(-np.abs(imp - 1.0) / 0.018) * np.clip((Dv @ sun) * 0.5 + 0.6, 0.1, 1.0)
    rim2 = np.exp(-np.maximum(imp - 1.0, 0) / 0.05) * (imp > 1.0) * np.clip((Dv @ sun) * 0.5 + 0.5, 0.0, 1.0)
    fade = np.clip((1.10 - imp) / 0.05, 0, 1)
    rim = rim * fade; rim2 = rim2 * fade
    glow = (rim * 0.55 + rim2 * 0.25) * rim_k
    reg = img[y0:y1, x0:x1]
    reg[hit] = 0.0                    # the planet hides the stars behind it
    reg += out + glow[..., None] * np.array([0.35, 0.6, 1.0], np.float32)
    if airglow > 0:
        # the night airglow: a thin green shell ~95 km up, seen edge-on above the limb
        hk = (imp - 1.0) * RE
        ag = airglow * np.exp(-((hk - 95.0) / 9.0) ** 2) * (imp > 1.0)
        ag += airglow * 0.35 * np.exp(-((hk - 250.0) / 40.0) ** 2) * (imp > 1.0) * 0.4      # a fainter red layer higher up
        reg += ag[..., None].astype(np.float32) * np.array([0.30, 1.0, 0.40], np.float32)

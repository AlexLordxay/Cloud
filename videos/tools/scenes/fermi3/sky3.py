# «Рідкісна Земля» — the real sky as the background, the way the earlier videos had it (trappist_e): the Milky Way
# panorama (ESO/S. Brunier, CC BY 4.0, data/sky/eso0932a.jpg, galactic coordinates) as a quiet glow, sharp stars on it
# (more of them where the Milky Way is), deep black, an ACES tone curve. A camera is a direction in equatorial
# coordinates (J2000), an up vector and a vertical field of view; the picture is a perspective (gnomonic) view.
# Also: the known planetary systems (Open Exoplanet Catalogue, MIT) as points on that sky.
import gzip, math, os
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
W, H = 1080, 1920
EQ2GAL = np.array([[-0.0548755604, -0.8734370902, -0.4838350155],
                   [0.4941094279, -0.4448296300, 0.7469822445],
                   [-0.8676661490, -0.1980763734, 0.4559837762]])
_C = {}

def vec(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)

def photo():
    if 'ph' not in _C:
        Image.MAX_IMAGE_PIXELS = None
        ph = np.asarray(Image.open(os.path.join(TOOLS, 'data', 'sky', 'eso0932a.jpg')).convert('RGB'), np.float32) / 255
        _C['ph'] = cv2.GaussianBlur(ph, (0, 0), 2.2)          # the photo's grain is finer than we sample: filter it first (no swimming)
    return _C['ph']

def sample_gal(G):
    """sample the panorama along galactic unit vectors G (..., 3)"""
    P = photo(); ph, pw = P.shape[:2]
    b = np.degrees(np.arcsin(np.clip(G[..., 2], -1, 1))); l = np.degrees(np.arctan2(G[..., 1], G[..., 0]))
    fx = ((0.5 - l / 360) * pw) % pw; fy = np.clip((90 - b) / 180 * ph, 0, ph - 1)
    shp = fx.shape
    if fx.ndim == 1 or max(shp) > 30000:                  # remap wants a 2D map under 32767 on each side
        n = fx.size; w = 1000; m = -(-n // w)
        fx = np.pad(fx.ravel(), (0, m * w - n)).reshape(m, w); fy = np.pad(fy.ravel(), (0, m * w - n)).reshape(m, w)
        out = cv2.remap(P, fx.astype(np.float32), fy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        return out.reshape(-1, 3)[:n].reshape(shp + (3,))
    return cv2.remap(P, fx.astype(np.float32), fy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

class Cam:
    def __init__(self, fwd, up=(0, 0, 1), fov=80.0):
        f = np.asarray(fwd, float); f /= np.linalg.norm(f)
        r = np.cross(f, np.asarray(up, float)); r /= np.linalg.norm(r); u = np.cross(r, f)
        self.f, self.r, self.u = f, r, u
        self.ty = math.tan(math.radians(fov) / 2); self.tx = self.ty * W / H
    def rays(self, w, h):
        X, Y = np.meshgrid(((np.arange(w) + 0.5) / w * 2 - 1) * self.tx, (1 - (np.arange(h) + 0.5) / h * 2) * self.ty)
        d = self.f + X[..., None] * self.r + Y[..., None] * self.u
        return d / np.linalg.norm(d, axis=-1, keepdims=True)
    def project(self, V):
        """unit vectors (n, 3) -> screen x, y and a mask of the ones in front"""
        z = V @ self.f; ok = z > 1e-3
        x = (V @ self.r) / np.where(ok, z, 1) / self.tx; y = (V @ self.u) / np.where(ok, z, 1) / self.ty
        return (x + 1) / 2 * W, (1 - y) / 2 * H, ok & (np.abs(x) < 1.1) & (np.abs(y) < 1.1)

def stars_dirs():
    if 'st' not in _C:
        r = np.random.default_rng(5)
        n = 160000
        V = r.normal(size=(n, 3)); V /= np.linalg.norm(V, axis=1, keepdims=True)          # equatorial
        lum = sample_gal(V @ EQ2GAL.T).mean(-1)
        keep = r.random(n) < 0.10 + 1.6 * lum
        V = V[keep]
        br = np.clip(r.pareto(1.5, len(V)) * 0.05 + 0.015, 0, 4.0)
        t = r.normal(0, 0.18, len(V)); col = np.stack([1 + t, np.ones_like(t), 1 - t], -1)
        _C['st'] = (V, br, col)
    return _C['st']

def sky(cam, k=1.0, glow=0.38, stars=1.0):
    """linear RGB (H, W, 3): the Milky Way glow and sharp stars for this camera. Steady under a moving camera: the photo
    is sampled at half resolution and smoothed (its grain must not swim), and every star is splatted bilinearly with its
    whole light (no sub-pixel circles that pop between pixels), then given one fixed soft profile."""
    q = 2
    d = cam.rays(W // q, H // q)
    sm = sample_gal(d @ EQ2GAL.T)
    sm = cv2.GaussianBlur(sm, (0, 0), 1.6)
    sm = cv2.resize(sm, (W, H), interpolation=cv2.INTER_CUBIC)
    img = (np.clip(sm, 0, 1) ** 1.6) * glow
    V, br, col = stars_dirs()
    x, y, ok = cam.project(V)
    xs, ys, b, c = x[ok] - 0.5, y[ok] - 0.5, br[ok], col[ok]
    fov_k = min(1.0, 0.75 / cam.ty)
    rr = (0.55 + 0.9 * np.minimum(b, 1.5)) * fov_k
    flux = (b * stars * 2.2 * math.pi * rr * rr)[:, None] * c           # the light the old disc carried
    lay = np.zeros((H + 2, W + 2, 3), np.float32)
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int); fx = (xs - x0)[:, None]; fy = (ys - y0)[:, None]
    keep = (x0 >= 0) & (x0 < W) & (y0 >= 0) & (y0 < H)
    x0, y0, fx, fy, flux = x0[keep], y0[keep], fx[keep], fy[keep], flux[keep]
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(lay, (y0 + dy, x0 + dx), flux * w)
    lay = lay[:H, :W]
    img = img + cv2.GaussianBlur(lay, (0, 0), 0.9) + cv2.GaussianBlur(lay, (0, 0), 3.0) * 0.12
    return img * k

def splat(points, H_=None, W_=None):
    """points: (x, y, flux (n,) or (n,3)) -> an (H, W[, 3]) layer, each point's light shared bilinearly between 4 pixels"""
    xs, ys, f = points
    H_ = H_ or H; W_ = W_ or W
    f = np.asarray(f, np.float32); xs = np.asarray(xs) - 0.5; ys = np.asarray(ys) - 0.5
    shp = (H_ + 2, W_ + 2) + f.shape[1:]
    lay = np.zeros(shp, np.float32)
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int); fx = xs - x0; fy = ys - y0
    keep = (x0 >= 0) & (x0 < W_) & (y0 >= 0) & (y0 < H_)
    x0, y0, fx, fy, f = x0[keep], y0[keep], fx[keep], fy[keep], f[keep]
    ex = (slice(None),) + (None,) * (f.ndim - 1)
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(lay, (y0 + dy, x0 + dx), f * w[ex])
    return lay[:H_, :W_]

def aces(x, e=1.0):
    x = x * e
    a, b, c, d, f = 2.51, 0.03, 2.43, 0.59, 0.14
    y = np.clip((x * (a * x + b)) / (x * (c * x + d) + f), 0, 1)
    return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055)

def systems():
    """the known planetary systems (Open Exoplanet Catalogue): equatorial unit vectors, number of planets, names"""
    if 'oec' not in _C:
        import xml.etree.ElementTree as ET
        r = ET.fromstring(gzip.open(os.path.join(HERE, 'assets', 'oec_systems.xml.gz')).read())
        V, n, names = [], [], []
        for s in r.findall('system'):
            ra, de = s.findtext('rightascension'), s.findtext('declination')
            if not ra or not de: continue
            pl = s.findall('.//planet')
            if not pl: continue
            h, m, sec = [float(v) for v in ra.split()]
            dd = de.split(); sg = -1 if dd[0].startswith('-') else 1
            dec = sg * (abs(float(dd[0])) + float(dd[1]) / 60 + float(dd[2]) / 3600)
            V.append(vec(15 * (h + m / 60 + sec / 3600), dec)); n.append(len(pl)); names.append(s.findtext('name'))
        _C['oec'] = (np.array(V), np.array(n), names)
    return _C['oec']

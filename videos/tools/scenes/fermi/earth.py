# «Парадокс Фермі» — the Earth as a sphere: the day side (planetarium/textures/earth_day.jpg, Solar System Scope,
# CC BY 4.0, from NASA data), the night side with the city lights, the clouds, a glint off the sea, a thin blue
# atmosphere on the limb. Orthographic, north up.
#   render(W, H, cx, cy, R, lat0, lon0, sun=(x, y, z) in the camera frame) -> (linear RGB, alpha)
import math, os
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
TEX = os.path.join(ROOT, 'planetarium', 'textures')
_T = {}

def tex():
    if not _T:
        _T['day'] = np.asarray(Image.open(os.path.join(TEX, 'earth_day.jpg')).convert('RGB'), np.float32) / 255.0
        _T['night'] = np.asarray(Image.open(os.path.join(TEX, 'earth_night.jpg')).convert('RGB'), np.float32) / 255.0
        _T['cloud'] = np.asarray(Image.open(os.path.join(TEX, 'earth_clouds.png')).convert('L'), np.float32) / 255.0
        _T['spec'] = np.asarray(Image.open(os.path.join(TEX, 'earth_specular.jpg')).convert('L'), np.float32) / 255.0
    return _T

def rot(lat0, lon0):
    a, b = math.radians(lat0), math.radians(lon0)
    zc = np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)])
    xc = np.array([-math.sin(b), math.cos(b), 0.0])
    yc = np.cross(zc, xc)
    return np.stack([xc, yc, zc], 1)

def sample(img, lon, lat):
    h, w = img.shape[:2]
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * w - 0.5; v = (0.5 - lat / math.pi) * h - 0.5
    return cv2.remap(img, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

def render(W, H, cx, cy, R, lat0=30.0, lon0=20.0, sun=(0.8, 0.3, 0.5), cloud_shift=0.0, lights=1.0, day=1.0):
    T = tex()
    img = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), np.float32)
    pad = int(R * 0.12) + 3
    x0, x1 = max(0, int(cx - R) - pad), min(W, int(cx + R) + pad); y0, y1 = max(0, int(cy - R) - pad), min(H, int(cy + R) + pad)
    if x1 <= x0 or y1 <= y0: return img, alpha
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R
    r2 = X * X + Y * Y; r = np.sqrt(r2)
    a = np.clip((1 - r) * R + 0.5, 0, 1)
    Z = np.sqrt(np.clip(1 - r2, 0, 1))
    M = rot(lat0, lon0)
    bx = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Z; by = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Z; bz = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Z
    lat = np.arcsin(np.clip(bz, -1, 1)); lon = np.arctan2(by, bx)
    L = np.array(sun, float); L /= np.linalg.norm(L)
    mu0 = X * L[0] + Y * L[1] + Z * L[2]
    dayf = np.clip(mu0 * 4 + 0.15, 0, 1)                       # a soft terminator
    alb = sample(T['day'], lon, lat) ** 2.2
    cl = sample(T['cloud'], lon + cloud_shift, lat)
    sp = sample(T['spec'], lon, lat)
    lit = np.clip(mu0, 0, 1)
    col = alb * (1 - cl[..., None] * 0.85) + cl[..., None] * 0.85
    # the glint of the Sun off the sea
    Hh = L + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)
    nh = np.clip(X * Hh[0] + Y * Hh[1] + Z * Hh[2], 0, 1)
    glint = sp * (1 - cl) * nh ** 60 * 0.6
    dayc = col * (lit * 1.6)[..., None] * day + (glint * lit)[..., None] * np.array([1.0, 0.95, 0.85], np.float32)
    nightl = sample(T['night'], lon, lat) ** 2.2 * (1 - cl[..., None] * 0.7) * np.array([1.0, 0.78, 0.45], np.float32) * 1.6 * lights
    out = dayc + nightl * (1 - dayf)[..., None]
    # the atmosphere: blue haze towards the limb on the day side, a thin glowing rim
    limb = (1 - Z) ** 3
    out += (limb * np.clip(mu0 + 0.25, 0, 1))[..., None] * np.array([0.25, 0.45, 1.0], np.float32) * 0.6
    ins = r < 1.0
    img[y0:y1, x0:x1] = out * (a * ins)[..., None]
    rim = np.exp(-np.clip(r - 1, 0, None) * R / (R * 0.025 + 1.5)) * (r >= 0.985)
    tw = np.clip((X * L[0] + Y * L[1]) / np.maximum(r, 1e-3) + 0.35, 0, 1)
    img[y0:y1, x0:x1] += (rim * tw * 0.35)[..., None] * np.array([0.35, 0.6, 1.0], np.float32)
    alpha[y0:y1, x0:x1] = a * ins
    return img, alpha

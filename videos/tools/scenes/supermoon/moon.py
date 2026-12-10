# «Суперповня» — the Moon as a real sphere from NASA's CGI Moon Kit (LRO): the LROC WAC colour map (8k) and the
# LOLA elevation (16 px/degree) for the relief. Seen orthographically (it is 357 000 km away), north up.
#   render(W, H, cx, cy, R, lat0, lon0, sun) -> (linear RGB, alpha)
#     cx, cy, R: the disc's centre and radius on the screen (px); lat0, lon0: the point under the observer (deg);
#     sun: the phase angle (deg; 0 = full) and its direction on the screen (deg, 0 = from the right).
# The relief: the slope from the elevation tilts the normals (exaggerated by `relief`); the brightness follows
# Lommel–Seeliger (the Moon's flat look at full) blended with a little Lambert.
import math, os
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
NASA = os.path.join(TOOLS, 'work', 'supermoon', 'nasa')
_C = {}

def maps():
    if 'col' not in _C:
        Image.MAX_IMAGE_PIXELS = None
        col = np.asarray(Image.open(os.path.join(NASA, 'lroc_color_poles_8k.tif')).convert('RGB'))
        _C['col'] = col                                          # uint8, 8192 x 4096, lon -180..180 left to right
        dem = np.asarray(Image.open(os.path.join(NASA, 'ldem_16_uint.tif')), np.float32) * 0.5   # metres (offset)
        h, w = dem.shape
        # slopes (dimensionless): east and north, metres per metre on a 1737.4-km sphere
        Rm = 1737400.0
        dlon = 2 * math.pi / w; dlat = math.pi / h
        lat = (0.5 - (np.arange(h) + 0.5) / h) * math.pi
        gx = (np.roll(dem, -1, 1) - np.roll(dem, 1, 1)) / (2 * dlon * Rm * np.maximum(np.cos(lat), 0.05)[:, None])
        gy = np.zeros_like(dem); gy[1:-1] = (dem[:-2] - dem[2:]) / (2 * dlat * Rm)
        _C['gx'] = gx.astype(np.float32); _C['gy'] = gy.astype(np.float32)
    return _C['col'], _C['gx'], _C['gy']

def rot(lat0, lon0):
    """camera frame (x right, y up, z towards the viewer) -> body frame (x to lon 0 on the equator, y to lon 90E, z north)"""
    a, b = math.radians(lat0), math.radians(lon0)
    # the camera's z points at (lat0, lon0); up is the projected north; right = east
    zc = np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)])
    xc = np.array([-math.sin(b), math.cos(b), 0.0])
    yc = np.cross(zc, xc)
    return np.stack([xc, yc, zc], 1)                             # columns: camera axes in the body frame

def render(W, H, cx, cy, R, lat0=0.0, lon0=0.0, phase=2.0, sun_dir=0.0, relief=2.0, gain=1.0):
    col, gx, gy = maps()
    th, tw = col.shape[:2]
    # only the disc's bounding box
    x0, x1 = max(0, int(cx - R) - 1), min(W, int(cx + R) + 2); y0, y1 = max(0, int(cy - R) - 1), min(H, int(cy + R) + 2)
    img = np.zeros((H, W, 3), np.float32); alpha = np.zeros((H, W), np.float32)
    if x1 <= x0 or y1 <= y0: return img, alpha
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R
    r2 = X * X + Y * Y
    a = np.clip((1 - np.sqrt(r2)) * R + 0.5, 0, 1)
    ins = r2 < 1.0
    Z = np.sqrt(np.clip(1 - r2, 0, 1))
    M = rot(lat0, lon0)
    bx = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Z
    by = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Z
    bz = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Z
    lat = np.arcsin(np.clip(bz, -1, 1)); lon = np.arctan2(by, bx)
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * tw - 0.5
    v = (0.5 - lat / math.pi) * th - 0.5
    c = cv2.remap(col, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) / 255.0
    gh, gw = gx.shape
    ug = ((lon / (2 * math.pi) + 0.5) % 1.0) * gw - 0.5; vg = (0.5 - lat / math.pi) * gh - 0.5
    sx = cv2.remap(gx, ug.astype(np.float32), vg.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    sy = cv2.remap(gy, ug.astype(np.float32), vg.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    # the local east and north (body frame), the normal tilted by the slopes
    ex, ey = -np.sin(lon), np.cos(lon)
    nx_, ny_, nz_ = -np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)
    k = relief * np.clip(Z * 3.0, 0, 1)                         # no relief right at the limb (no sparkle there)
    Nx = bx - k * (sx * ex + sy * nx_); Ny = by - k * (sx * ey + sy * ny_); Nz = bz - k * (sy * nz_)
    nn = np.sqrt(Nx * Nx + Ny * Ny + Nz * Nz) + 1e-9; Nx /= nn; Ny /= nn; Nz /= nn
    # back to the camera frame
    cxn = M[0, 0] * Nx + M[1, 0] * Ny + M[2, 0] * Nz
    cyn = M[0, 1] * Nx + M[1, 1] * Ny + M[2, 1] * Nz
    czn = M[0, 2] * Nx + M[1, 2] * Ny + M[2, 2] * Nz
    p = math.radians(phase); d = math.radians(sun_dir)
    L = (math.sin(p) * math.cos(d), math.sin(p) * math.sin(d), math.cos(p))
    mu0 = np.clip(cxn * L[0] + cyn * L[1] + czn * L[2], 0, None)
    mu = np.clip(czn, 0.02, None)
    mu0s = np.clip(X * L[0] + Y * L[1] + Z * L[2], 0, None)       # the smooth sphere's own (for the terminator)
    ls = 2 * mu0 / (mu0 + mu + 1e-6)
    shade = ls * 0.8 + mu0 * 0.35
    shade *= np.clip(mu0s * 25, 0, 1) ** 0.5                     # a soft terminator
    lin = (c ** 2.2) * shade[..., None] * gain
    img[y0:y1, x0:x1] = lin * (a * ins)[..., None]
    alpha[y0:y1, x0:x1] = a * ins
    return img, alpha

def to_screen(lat, lon, cx, cy, R, lat0, lon0):
    """a point on the Moon -> screen (x, y, visible)"""
    M = rot(lat0, lon0)
    a, b = math.radians(lat), math.radians(lon)
    P = np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)])
    c = M.T @ P
    return cx + c[0] * R, cy - c[1] * R, c[2] > 0.05

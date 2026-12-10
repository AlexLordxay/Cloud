# «Великий фільтр» — a small 3D renderer for the step pictures: scenes made of many spheres (atoms, cells, chains of
# spheres for tubes and rods), drawn with a z-buffer (numba), then lit in numpy: a warm key light, a cool fill, a sky
# ambient, Blinn highlights, a Fresnel rim, screen-space ambient occlusion, bump from smooth 3D noise, emission, glass-
# like shells (Fresnel transparency) for membranes, depth of field and bloom. Everything in linear RGB.
import math
import numpy as np
import cv2
from numba import njit

D_CAM = 6.0                       # the camera distance (scene units; objects fit in about [-1, 1])
FILL = 0.42                       # a unit of the scene = FILL * S px at z = 0

# material columns: emit, spec, shin, rim, bump, bfreq, alpha-like extra (unused), tag
NM = 8
def mat(emit=0.0, spec=0.35, shin=40.0, rim=0.35, bump=0.0, bfreq=8.0, tag=0.0):
    return (emit, spec, shin, rim, bump, bfreq, 0.0, tag)

def rotm(ax=0.0, ay=0.0, az=0.0):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry

class Scene:
    """spheres in the object frame; R, T place the object in the camera frame (x right, y up, z towards us)"""
    def __init__(self):
        self.P, self.r, self.c, self.m = [], [], [], []
    def add(self, P, r, c, m):
        P = np.atleast_2d(np.asarray(P, np.float64)); n = len(P)
        self.P.append(P); self.r.append(np.broadcast_to(np.asarray(r, np.float64), (n,)).copy())
        c = np.asarray(c, np.float64); self.c.append(np.broadcast_to(c, (n, 3)).copy() if c.ndim == 1 else c)
        m = np.asarray(m, np.float64); self.m.append(np.broadcast_to(m, (n, NM)).copy() if m.ndim == 1 else m)
    def tube(self, pts, rads, col, m, step=0.4, colfn=None):
        """a tube along a polyline: spheres every step * radius"""
        pts = np.asarray(pts, np.float64); rads = np.broadcast_to(np.asarray(rads, np.float64), (len(pts),))
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
        if L <= 0: return
        out = []; q = 0.0
        while q <= L:
            out.append(q); q += max(np.interp(q, s, rads) * step, 1e-4)
        out = np.array(out)
        P = np.stack([np.interp(out, s, pts[:, k]) for k in range(3)], 1); R = np.interp(out, s, rads)
        C = np.broadcast_to(np.asarray(col, np.float64), (len(out), 3)).copy()
        if colfn is not None: C = colfn(out / L, C)
        self.add(P, R, C, m)
    def box(self, c, axes, half, col, m, grid=(0, 0)):
        """an oriented box: centre c, axes (3 unit vectors as rows), half sizes; grid = (nu, nv) cells drawn on it"""
        if not hasattr(self, 'B'): self.B = []
        self.B.append((np.asarray(c, float), np.asarray(axes, float), np.asarray(half, float), np.asarray(col, float),
                       np.asarray(m, float), np.asarray(grid, float)))
    def arrays(self):
        if not self.P: return np.zeros((0, 3)), np.zeros(0), np.zeros((0, 3)), np.zeros((0, NM))
        return np.concatenate(self.P), np.concatenate(self.r), np.concatenate(self.c), np.concatenate(self.m)

def project(P, S):
    sc = D_CAM / np.maximum(D_CAM - P[:, 2], 0.05)
    return S / 2 + P[:, 0] * sc * S * FILL, S / 2 - P[:, 1] * sc * S * FILL, sc * S * FILL

@njit(cache=True)
def _splat(S, cx, cy, cz, rp, rw, wx, wy, wz, col, mt, zb, nb, cb, mb, pb):
    for k in range(cx.shape[0]):
        r = rp[k]
        if r < 0.6: r = 0.6
        x0 = max(0, int(cx[k] - r - 1)); x1 = min(S, int(cx[k] + r + 2))
        y0 = max(0, int(cy[k] - r - 1)); y1 = min(S, int(cy[k] + r + 2))
        for y in range(y0, y1):
            dy = (y + 0.5 - cy[k]) / r
            for x in range(x0, x1):
                dx = (x + 0.5 - cx[k]) / r
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    nz = math.sqrt(1.0 - d2)
                    z = cz[k] + nz * rw[k]
                    if z > zb[y, x]:
                        zb[y, x] = z
                        nb[y, x, 0] = dx; nb[y, x, 1] = -dy; nb[y, x, 2] = nz
                        for j in range(3): cb[y, x, j] = col[k, j]
                        for j in range(mt.shape[1]): mb[y, x, j] = mt[k, j]
                        pb[y, x, 0] = wx[k] + dx * rw[k]; pb[y, x, 1] = wy[k] - dy * rw[k]; pb[y, x, 2] = wz[k] + nz * rw[k]

@njit(cache=True)
def _boxes(S, FILLV, D, C, A, Hh, col, mt, grid, zb, nb, cb, mb, pb):
    for k in range(C.shape[0]):
        # the screen box from the 8 corners
        x0 = 1e9; x1 = -1e9; y0 = 1e9; y1 = -1e9
        for i in range(8):
            p0 = C[k, 0]; p1 = C[k, 1]; p2 = C[k, 2]
            for j in range(3):
                sg = 1.0 if (i >> j) & 1 else -1.0
                p0 += sg * Hh[k, j] * A[k, j, 0]; p1 += sg * Hh[k, j] * A[k, j, 1]; p2 += sg * Hh[k, j] * A[k, j, 2]
            scl = D / max(D - p2, 0.05)
            sx = S / 2 + p0 * scl * S * FILLV; sy = S / 2 - p1 * scl * S * FILLV
            x0 = min(x0, sx); x1 = max(x1, sx); y0 = min(y0, sy); y1 = max(y1, sy)
        ix0 = max(0, int(x0) - 1); ix1 = min(S, int(x1) + 2); iy0 = max(0, int(y0) - 1); iy1 = min(S, int(y1) + 2)
        # the ray origin and the box in its own frame
        ox = -C[k, 0]; oy = -C[k, 1]; oz = D - C[k, 2]
        lo = np.empty(3)
        for j in range(3): lo[j] = A[k, j, 0] * ox + A[k, j, 1] * oy + A[k, j, 2] * oz
        for y in range(iy0, iy1):
            Y = -(y + 0.5 - S / 2) / (S * FILLV)
            for x in range(ix0, ix1):
                X = (x + 0.5 - S / 2) / (S * FILLV)
                tn = -1e9; tf = 1e9; face = 0; fs = 1.0
                ok = True
                for j in range(3):
                    dj = A[k, j, 0] * X + A[k, j, 1] * Y + A[k, j, 2] * (-D)
                    if abs(dj) < 1e-12:
                        if abs(lo[j]) > Hh[k, j]: ok = False
                        continue
                    ta = (-Hh[k, j] - lo[j]) / dj; tb = (Hh[k, j] - lo[j]) / dj
                    sgn = -1.0
                    if ta > tb:
                        ta, tb = tb, ta; sgn = 1.0
                    if ta > tn:
                        tn = ta; face = j; fs = sgn
                    if tb < tf: tf = tb
                if not ok or tn > tf or tn <= 0: continue
                z = D - tn * D
                if z > zb[y, x]:
                    zb[y, x] = z
                    for i in range(3): nb[y, x, i] = fs * A[k, face, i]
                    g = 1.0
                    if grid[k, 0] > 0:
                        # cells on the box: dark gaps between the panels
                        u1 = (face + 1) % 3; u2 = (face + 2) % 3
                        lu = (lo[u1] + tn * (A[k, u1, 0] * X + A[k, u1, 1] * Y - A[k, u1, 2] * D)) / (2 * Hh[k, u1]) + 0.5
                        lv = (lo[u2] + tn * (A[k, u2, 0] * X + A[k, u2, 1] * Y - A[k, u2, 2] * D)) / (2 * Hh[k, u2]) + 0.5
                        fu = (lu * grid[k, 0]) % 1.0; fv = (lv * grid[k, 1]) % 1.0
                        if fu < 0.08 or fv < 0.08: g = 0.35
                    for i in range(3): cb[y, x, i] = col[k, i] * g
                    for i in range(mt.shape[1]): mb[y, x, i] = mt[k, i]
                    pb[y, x, 0] = tn * X; pb[y, x, 1] = tn * Y; pb[y, x, 2] = z

class Buf:
    def __init__(self, S):
        self.S = S
        self.z = np.full((S, S), -1e9); self.n = np.zeros((S, S, 3)); self.c = np.zeros((S, S, 3))
        self.m = np.zeros((S, S, NM)); self.p = np.zeros((S, S, 3))

def draw(buf, scene, R=None, T=(0, 0, 0)):
    """splat a scene (object frame) rotated by R and moved by T; returns R for the bump lookup"""
    P, r, c, m = scene.arrays()
    R = np.eye(3) if R is None else R
    if getattr(scene, 'B', None):
        Bc = np.array([b[0] for b in scene.B]) @ R.T + np.asarray(T, float)
        Ax = np.array([b[1] / np.linalg.norm(b[1], axis=1, keepdims=True) for b in scene.B]) @ R.T
        _boxes(buf.S, FILL, D_CAM, Bc, np.ascontiguousarray(Ax), np.array([b[2] for b in scene.B]) * getattr(scene, 'scale', 1.0),
               np.array([b[3] for b in scene.B]), np.array([b[4] for b in scene.B]), np.array([b[5] for b in scene.B]),
               buf.z, buf.n, buf.c, buf.m, buf.p)
    buf.R = R; buf.T = np.asarray(T, float)
    if len(P) == 0: return
    Pc = P @ R.T + np.asarray(T, float)
    sx, sy, k = project(Pc, buf.S)
    # keep the object-frame hit point for the bump: splat the object coords of the centre, radius in object units
    _splat(buf.S, sx, sy, Pc[:, 2], r * k, r, Pc[:, 0], Pc[:, 1], Pc[:, 2], c, m, buf.z, buf.n, buf.c, buf.m, buf.p)
    buf.R = R; buf.T = np.asarray(T, float)

# smooth 3D noise: a sum of sines in random directions (cheap, has an analytic gradient)
_rng = np.random.default_rng(5)
_K = _rng.normal(size=(14, 3)); _K /= np.linalg.norm(_K, axis=1, keepdims=True)
_K *= _rng.uniform(0.6, 2.2, (14, 1)); _PH = _rng.uniform(0, 6.3, 14); _AM = 1.0 / np.linalg.norm(_K, axis=1) ** 1.3
def noise_grad(p, f):
    """value and gradient of the noise at points p (..., 3) with frequency f"""
    v = np.zeros(p.shape[:-1]); g = np.zeros(p.shape)
    for k, ph, a in zip(_K, _PH, _AM):
        arg = (p @ k) * f + ph
        v += a * np.sin(arg); g += (a * np.cos(arg) * f)[..., None] * k
    return v / 4.0, g / 4.0

def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

KEY = norm(np.array([-0.45, 0.65, 0.62])); KEYC = np.array([1.0, 0.95, 0.88])
FILLL = norm(np.array([0.75, -0.25, 0.35])); FILLC = np.array([0.30, 0.42, 0.70])

def shade(buf, key=KEY, keyc=KEYC, fill=FILLL, fillc=FILLC, amb=0.10, rimc=(0.55, 0.75, 1.0), ao_k=1.0, unit_ao=0.08):
    """light the buffer: returns linear RGB, a coverage mask and the depth"""
    S = buf.S; hit = buf.z > -1e8
    N = buf.n.copy(); M = buf.m; C = buf.c
    # bump: perturb the normal with the noise gradient taken in the object frame
    bm = M[..., 4] > 0
    if bm.any():
        R = getattr(buf, 'R', np.eye(3)); T = getattr(buf, 'T', np.zeros(3))
        po = (buf.p[bm] - T) @ R                         # back to the object frame
        _, g = noise_grad(po, M[bm][:, 5])
        _, g2 = noise_grad(po * 1.7 + 3.1, M[bm][:, 5] * 2.9)
        g = (g + g2 * 0.5) @ R.T
        n0 = N[bm]; g = g - (g * n0).sum(1, keepdims=True) * n0
        N[bm] = norm(n0 - g * M[bm][:, 4:5])
    V = np.array([0, 0, 1.0])
    ndl = np.clip(N @ key, 0, 1); ndf = np.clip(N @ fill, 0, 1)
    sky = amb * (0.65 + 0.35 * N[..., 1])
    # ambient occlusion from the depth buffer: a pixel lower than its blurred neighbourhood is in a crevice
    z = np.where(hit, buf.z, np.nan)
    zmin = np.nanmin(z) if hit.any() else 0
    zf = np.where(hit, buf.z, zmin).astype(np.float32)
    ao = np.ones((S, S))
    for sig, w in ((S * 0.006, 0.6), (S * 0.02, 0.4)):
        bz = cv2.GaussianBlur(zf, (0, 0), sig)
        ao -= w * np.clip((bz - zf) / unit_ao, 0, 1) * ao_k
    ao = np.clip(ao, 0.25, 1)
    diff = C * ((ndl[..., None] * keyc) + (ndf[..., None] * fillc) + sky[..., None]) * ao[..., None]
    Hh = norm(key + V)
    spec = (np.clip(N @ Hh, 0, 1) ** np.maximum(M[..., 2], 1)) * M[..., 1]
    fres = (1 - np.clip(N[..., 2], 0, 1)) ** 3 * M[..., 3]
    col = diff + spec[..., None] * keyc + fres[..., None] * np.asarray(rimc) * (0.5 + 0.5 * ao[..., None]) + C * M[..., 0:1]
    col = np.where(hit[..., None], col, 0)
    return col, hit.astype(np.float64), buf.z

def shell(img, depth, S, c3, R, tint=(0.8, 0.9, 1.0), a0=0.08, a1=0.85, spec=1.0, bump=0.0, t=0.0, wob=0.0):
    """a glassy membrane: a sphere of radius R (scene units) at c3 in the camera frame. Things behind its front surface
    are seen through it (tinted, a little dimmed); the edge gets more opaque (Fresnel), a bright highlight on top."""
    sc = D_CAM / (D_CAM - c3[2]); cx = S / 2 + c3[0] * sc * S * FILL; cy = S / 2 - c3[1] * sc * S * FILL; rp = R * sc * S * FILL
    yy, xx = np.mgrid[0:S, 0:S]
    dx = (xx + 0.5 - cx) / rp; dy = -(yy + 0.5 - cy) / rp
    ang = np.arctan2(dy, dx)
    rr = np.sqrt(dx * dx + dy * dy) / (1 + wob * (np.sin(ang * 5 + t * 0.7) * 0.6 + np.sin(ang * 3 - t * 0.5) * 0.4))
    ins = rr < 1
    nz = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    N = np.stack([dx, dy, nz], -1) / np.maximum(np.sqrt(dx * dx + dy * dy + nz * nz), 1e-9)[..., None]
    if bump:
        _, g = noise_grad(N * 3, 3.0)
        N = norm(N - g * bump)
    zfront = c3[2] + nz * R
    behind = (depth < zfront) | (depth < -1e8)
    fr = (1 - np.clip(N[..., 2], 0, 1)) ** 2.2
    a = np.clip(a0 + a1 * fr, 0, 0.95) * ins
    edge = np.clip((1 - rr) * rp, 0, 1)
    a = a * edge
    Hh = norm(KEY + np.array([0, 0, 1.0]))
    sp = (np.clip(N @ Hh, 0, 1) ** 80 * 1.6 + np.clip(N @ Hh, 0, 1) ** 12 * 0.12) * spec * ins * edge
    lam = np.clip(N @ KEY, 0, 1) * 0.5 + 0.5
    tint = np.asarray(tint)
    out = img.copy()
    k = (behind & ins)[..., None]
    see = img * (1 - a[..., None] * 0.55) * (tint * 0.35 + 0.65)
    out = np.where(k, see + (a * lam)[..., None] * tint * 0.55 + sp[..., None], out)
    return out, ins & (edge > 0), zfront

def dof(img, depth, focus, k, maxs):
    """blend between blurred copies by the circle of confusion"""
    coc = np.clip(np.abs(depth - focus) * k, 0, maxs)
    levels = [0.0, maxs * 0.25, maxs * 0.55, maxs]
    ims = [img] + [cv2.GaussianBlur(img.astype(np.float32), (0, 0), max(s, 0.3)) for s in levels[1:]]
    out = np.zeros_like(img)
    for i in range(len(levels) - 1):
        a, b = levels[i], levels[i + 1]
        w = np.clip((coc - a) / (b - a), 0, 1)
        sel = (coc >= a) & (coc <= b)
        out = np.where(sel[..., None], ims[i] * (1 - w[..., None]) + ims[i + 1] * w[..., None], out)
    out = np.where((coc > levels[-1])[..., None], ims[-1], out)
    return out

def bloom(img, S, k=0.5, th=0.9):
    br = np.clip(img - th, 0, None).astype(np.float32)
    return img + (cv2.GaussianBlur(br, (0, 0), S * 0.006) * 0.6 + cv2.GaussianBlur(br, (0, 0), S * 0.025) * 0.4) * k

def bokeh(S, seed, n, col, size=(0.02, 0.07), k=0.08):
    rng = np.random.default_rng(seed)
    lay = np.zeros((S, S, 3), np.float32)
    for _ in range(n):
        x, y = rng.uniform(0, S), rng.uniform(0, S); r = S * rng.uniform(*size)
        c = np.asarray(col) * rng.uniform(0.3, 1.0) * k
        cv2.circle(lay, (int(x * 4), int(y * 4)), int(r * 4), tuple(float(v) for v in c), -1, cv2.LINE_AA, 2)
    return cv2.GaussianBlur(lay, (0, 0), S * 0.004)

def stars(S, seed, n, k=1.0):
    rng = np.random.default_rng(seed)
    lay = np.zeros((S, S, 3), np.float32)
    for _ in range(n):
        x, y = rng.uniform(0, S), rng.uniform(0, S); b = rng.uniform(0, 1) ** 5
        c = np.array([0.8, 0.88, 1.0]) if rng.random() < 0.6 else np.array([1.0, 0.86, 0.68])
        cv2.circle(lay, (int(x * 8), int(y * 8)), int((0.5 + 1.6 * b) * 8 * S / 1600), tuple(float(v) for v in c * (0.05 + 1.2 * b) * k), -1, cv2.LINE_AA, 3)
    return lay

def gradient(S, top, bottom, centre=None, ck=0.0):
    yy, xx = np.mgrid[0:S, 0:S] / S
    g = np.asarray(top)[None, None] * (1 - yy[..., None]) + np.asarray(bottom)[None, None] * yy[..., None]
    if centre is not None:
        d = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2)
        g = g + np.exp(-d * d / 0.08)[..., None] * np.asarray(centre) * ck
    return g

def tone(x, e=1.0):
    y = x * e; y = y / (1 + y * 0.35)
    return np.clip(y, 0, 1) ** (1 / 2.2)

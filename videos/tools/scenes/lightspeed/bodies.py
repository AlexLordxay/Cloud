# «Швидкість світла» — textured spheres (the Moon, Mars, Jupiter, Io, the Earth for the far shots), a procedural
# galaxy (Andromeda), glowing lines and dots. Camera tuples come from sun_imagine/common.cam: (o, f, r, u, k).
import math, os
import numpy as np
import numba as nb
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
TEX = os.path.abspath(os.path.join(TOOLS, '../../planetarium/textures'))
W, H = 1080, 1920

_T = {}
def tex(name):
    if name not in _T:
        a = np.asarray(Image.open(os.path.join(TEX, name + '.jpg')).convert('RGB'), np.float32) / 255.0
        _T[name] = np.ascontiguousarray(a ** 2.2)
    return _T[name]

@nb.njit(inline='always')
def samp(img, u, v):
    h, w = img.shape[0], img.shape[1]
    x = (u % 1.0) * w - 0.5; y = min(max(v * h - 0.5, 0.0), h - 1.001)
    x0 = int(math.floor(x)); y0 = int(y); fx = x - x0; fy = y - y0
    x0 %= w; x1 = (x0 + 1) % w; y1 = min(y0 + 1, h - 1)
    r = (img[y0, x0, 0] * (1 - fx) + img[y0, x1, 0] * fx) * (1 - fy) + (img[y1, x0, 0] * (1 - fx) + img[y1, x1, 0] * fx) * fy
    g = (img[y0, x0, 1] * (1 - fx) + img[y0, x1, 1] * fx) * (1 - fy) + (img[y1, x0, 1] * (1 - fx) + img[y1, x1, 1] * fx) * fy
    b = (img[y0, x0, 2] * (1 - fx) + img[y0, x1, 2] * fx) * (1 - fy) + (img[y1, x0, 2] * (1 - fx) + img[y1, x1, 2] * fx) * fy
    return r, g, b

@nb.njit(parallel=True, fastmath=True)
def k_body(out, zbuf, ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz, k, cx, cy, cz, R, rot, img, sx, sy, sz,
           gain, amb, atm_r, atm_g, atm_b, atm_k, lit_k, flat, limb, tr_k, tg_k, tb_k):
    """a textured sphere (centre c, radius R, body->world rot) lit from direction s (towards the light).
    Writes over out where it is nearer than zbuf. atm: a thin limb glow (Mars, the Earth). flat: oblateness (Jupiter)."""
    Hh, Ww = out.shape[0], out.shape[1]
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + 0.5 - Ww / 2) / k; Y = -(j + 0.5 - Hh / 2) / k
            dx = fx + X * rx + Y * ux; dy = fy + X * ry + Y * uy; dz = fz + X * rz + Y * uz
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            # into the body frame, squash the polar axis (z) for oblateness
            px = ox - cx; py = oy - cy; pz = oz - cz
            bx = rot[0, 0] * px + rot[1, 0] * py + rot[2, 0] * pz
            by = rot[0, 1] * px + rot[1, 1] * py + rot[2, 1] * pz
            bz = (rot[0, 2] * px + rot[1, 2] * py + rot[2, 2] * pz) / (1.0 - flat)
            vx = rot[0, 0] * dx + rot[1, 0] * dy + rot[2, 0] * dz
            vy = rot[0, 1] * dx + rot[1, 1] * dy + rot[2, 1] * dz
            vz = (rot[0, 2] * dx + rot[1, 2] * dy + rot[2, 2] * dz) / (1.0 - flat)
            a = vx * vx + vy * vy + vz * vz
            b = bx * vx + by * vy + bz * vz
            c = bx * bx + by * by + bz * bz - R * R
            disc = b * b - a * c
            dist_c = max(1e-9, -b / a)
            fp = dist_c * math.sqrt(a) / k                        # world size of a pixel near the body
            # the limb glow outside the disc
            if disc <= 0:
                if atm_k > 0:
                    # closest approach of the ray to the centre
                    t0 = -b / a
                    if t0 > 0:
                        qx = bx + vx * t0; qy = by + vy * t0; qz = bz + vz * t0
                        dd = math.sqrt(qx * qx + qy * qy + qz * qz) / R - 1.0
                        if dd < 0.06:
                            # lit side only
                            nl = (qx * (rot[0, 0] * sx + rot[1, 0] * sy + rot[2, 0] * sz) + qy * (rot[0, 1] * sx + rot[1, 1] * sy + rot[2, 1] * sz) +
                                  qz * (rot[0, 2] * sx + rot[1, 2] * sy + rot[2, 2] * sz)) / (R * (1 + dd))
                            gl = math.exp(-dd / 0.012) * atm_k * max(0.0, nl + 0.25) * lit_k
                            out[j, i, 0] += atm_r * gl; out[j, i, 1] += atm_g * gl; out[j, i, 2] += atm_b * gl
                continue
            t = (-b - math.sqrt(disc)) / a
            if t <= 0: continue
            # anti-aliased edge: how far inside the disc (in pixels)
            edge = min(1.0, math.sqrt(disc) / a / max(fp, 1e-12) * 0.9)
            depth = t * math.sqrt(a)
            if depth >= zbuf[j, i]: continue
            hx = bx + vx * t; hy = by + vy * t; hz = bz + vz * t
            hn = math.sqrt(hx * hx + hy * hy + hz * hz); hx /= hn; hy /= hn; hz /= hn
            lon = math.atan2(hy, hx); lat = math.asin(max(-1.0, min(1.0, hz)))
            tr, tg, tb = samp(img, 0.5 + lon / (2 * math.pi), 0.5 - lat / math.pi)
            # the normal back in world: light
            nx = rot[0, 0] * hx + rot[0, 1] * hy + rot[0, 2] * hz
            ny = rot[1, 0] * hx + rot[1, 1] * hy + rot[1, 2] * hz
            nz = rot[2, 0] * hx + rot[2, 1] * hy + rot[2, 2] * hz
            nd = nx * sx + ny * sy + nz * sz
            lam = max(0.0, nd)
            soft = min(1.0, max(0.0, (nd + 0.04) / 0.12))          # a soft terminator
            mu = max(0.0, -(nx * dx + ny * dy + nz * dz))
            li = (lam ** 0.9 * soft * lit_k + amb) * gain * (1.0 - limb * (1.0 - mu ** 0.5))
            tr *= tr_k; tg *= tg_k; tb *= tb_k
            # the limb: a touch of atmosphere / darkening
            rim = (1.0 - mu) ** 3
            r_ = tr * li + atm_r * rim * atm_k * 0.6 * soft * lit_k
            g_ = tg * li + atm_g * rim * atm_k * 0.6 * soft * lit_k
            b_ = tb * li + atm_b * rim * atm_k * 0.6 * soft * lit_k
            out[j, i, 0] = out[j, i, 0] * (1 - edge) + r_ * edge
            out[j, i, 1] = out[j, i, 1] * (1 - edge) + g_ * edge
            out[j, i, 2] = out[j, i, 2] * (1 - edge) + b_ * edge
            if edge > 0.5: zbuf[j, i] = depth

def body(img, zbuf, c, centre, R, rot, name, sdir, gain=1.0, amb=0.0, atm=(0, 0, 0), atm_k=0.0, lit_k=1.0, flat=0.0, limb=0.0, tint=(1, 1, 1)):
    o, f, r, u, k = c
    k_body(img, zbuf, o[0], o[1], o[2], f[0], f[1], f[2], r[0], r[1], r[2], u[0], u[1], u[2], k,
           float(centre[0]), float(centre[1]), float(centre[2]), float(R), np.ascontiguousarray(rot, np.float64), tex(name),
           float(sdir[0]), float(sdir[1]), float(sdir[2]), float(gain), float(amb), float(atm[0]), float(atm[1]), float(atm[2]),
           float(atm_k), float(lit_k), float(flat), float(limb), float(tint[0]), float(tint[1]), float(tint[2]))

def rot_z(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rot_x(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])

# ---------------------------------------------------------------- the Andromeda galaxy: a procedural sprite
_G = {}
def galaxy(n=1400, seed=4):
    """face-on spiral galaxy, linear RGB (n x n): a yellow bulge, blue arms with HII knots, dark dust lanes"""
    if 'g' in _G: return _G['g']
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (xx - n / 2) / (n / 2); y = (yy - n / 2) / (n / 2)
    r = np.sqrt(x * x + y * y) + 1e-6; th = np.arctan2(y, x)
    from scipy.ndimage import gaussian_filter, zoom
    def noise(sc, s):
        g = rng.random((max(2, int(n / sc)), max(2, int(n / sc)))).astype(np.float32)
        return gaussian_filter(zoom(g, n / g.shape[0], order=1), s)
    # two-armed log spiral
    pitch = 0.32
    ph = th - np.log(r + 0.03) / pitch
    arms = (0.5 + 0.5 * np.cos(2 * ph)) ** 3
    disk = np.exp(-r / 0.28)
    bulge = np.exp(-(r / 0.09) ** 1.2) * 2.2
    n1 = noise(6, 2); n2 = noise(30, 1)
    dust = np.clip((0.5 + 0.5 * np.cos(2 * ph + 0.6)) ** 6 * (n1 * 1.3) * np.exp(-r / 0.5) * (r > 0.08), 0, 1)
    # star-forming knots and the grain of stars: many tiny soft points along the arms (no flat patches)
    kn = np.zeros((n, n), np.float32); grain = np.zeros((n, n), np.float32)
    m = 9000
    rr = rng.exponential(0.32, m) + 0.08; rr = rr[rr < 0.92]; m = rr.size
    arm = rng.integers(0, 2, m)
    thk = np.log(rr + 0.03) / pitch + arm * math.pi + rng.normal(0, 0.18, m)
    xs = (rr * np.cos(thk)) * (n / 2) + n / 2; ys = (rr * np.sin(thk)) * (n / 2) + n / 2
    ok = (xs >= 0) & (xs < n) & (ys >= 0) & (ys < n)
    np.add.at(kn, (ys[ok].astype(int), xs[ok].astype(int)), rng.uniform(0.3, 1.0, ok.sum()).astype(np.float32))
    m2 = 60000
    rr2 = rng.exponential(0.25, m2); rr2 = rr2[rr2 < 0.92]; m2 = rr2.size; th2 = rng.uniform(0, 2 * math.pi, m2)
    xs2 = rr2 * np.cos(th2) * (n / 2) + n / 2; ys2 = rr2 * np.sin(th2) * (n / 2) + n / 2
    np.add.at(grain, (ys2.astype(int), xs2.astype(int)), rng.uniform(0.1, 0.5, m2).astype(np.float32))
    knots = gaussian_filter(kn, 1.3) * 6.0
    grain = gaussian_filter(grain, 0.9) * 1.2
    lum = disk * (0.35 + 0.9 * arms * (0.6 + 0.6 * n1)) * (1 - 0.75 * dust) + bulge + grain * disk * 0.8
    R_ = lum * 1.0 + bulge * 0.4 + knots * 0.5
    G_ = lum * 0.92 + bulge * 0.25 + knots * 0.55
    B_ = lum * (0.85 + 0.6 * arms * np.clip(r * 2, 0, 1)) + knots * 1.2
    g = np.stack([R_, G_, B_], -1).astype(np.float32) * (r < 1.0)[..., None] * np.clip((1.0 - r) * 4, 0, 1)[..., None]
    # stars of the halo
    g = gaussian_filter(g, (1.5, 1.5, 0))
    _G['g'] = g / g.max()
    return _G['g']

def paste_galaxy(img, cx, cy, size, tilt, ang, gain):
    """a tilted galaxy (tilt: 1 face-on … 0.2 edge-on) centred at (cx, cy), size px across, rotated ang rad"""
    g = galaxy()
    n = g.shape[0]
    pad = int(size * 0.6) + 2
    x0, x1 = max(0, int(cx - pad)), min(W, int(cx + pad)); y0, y1 = max(0, int(cy - pad)), min(H, int(cy + pad))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = xx - cx; dy = yy - cy
    ca, sa = math.cos(ang), math.sin(ang)
    u = (dx * ca + dy * sa) / (size / 2); v = (-dx * sa + dy * ca) / (size / 2) / tilt
    from scipy.ndimage import map_coordinates
    px = np.clip((u + 1) * n / 2 - 0.5, 0, n - 1); py = np.clip((v + 1) * n / 2 - 0.5, 0, n - 1)
    inside = (np.abs(u) < 1) & (np.abs(v) < 1)
    samp = np.stack([map_coordinates(g[..., ch], [py, px], order=1) for ch in range(3)], -1)
    img[y0:y1, x0:x1] += samp * inside[..., None] * gain

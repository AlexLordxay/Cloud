# «Чому вночі небо чорне» — the endless birch forest at night (numba ray caster). Units: metres; x east, y north.
# Trunks stand on a jittered grid (one per cell or none), white birch bark with black marks, snow on the ground,
# moonlight from the side (trunk shadows on the snow), dark-blue night haze with distance, stars above the far trunks.
#   render(cx, cy, yaw, eye, W, H, vfov) -> HDR float32 (H, W, 3)
#   map_hits(cx, cy, n_rays, maxd) -> hit distances along rays in all directions (for the top-down map)
import math
import numpy as np
from numba import njit, prange

CELL = 2.6
P_TREE = 0.78
CLEAR_X = 1.1           # a clear path along x≈0 (the camera walks north along it)
MOON = np.array([math.cos(math.radians(32)) * math.sin(math.radians(250)),
                 math.cos(math.radians(32)) * math.cos(math.radians(250)), math.sin(math.radians(32))])

@njit(fastmath=True, inline='always', cache=True)
def h2(i, j, s):
    n = (i * 73856093) ^ (j * 19349663) ^ (s * 83492791)
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / 16777216.0

@njit(fastmath=True, inline='always', cache=True)
def tree(i, j):
    """(present, x, y, radius, height) of the trunk in cell (i, j)"""
    if h2(i, j, 1) > 0.78: return False, 0.0, 0.0, 0.0, 0.0
    x = (i + 0.15 + 0.7 * h2(i, j, 2)) * 2.6
    y = (j + 0.15 + 0.7 * h2(i, j, 3)) * 2.6
    if abs(x) < 1.0 and -6.0 < y < 14.0: return False, 0.0, 0.0, 0.0, 0.0
    r = 0.09 + 0.14 * h2(i, j, 4) ** 1.5
    hgt = 11.0 + 9.0 * h2(i, j, 5)
    return True, x, y, r, hgt

@njit(fastmath=True, cache=True)
def cast(ox, oy, dx, dy, maxd):
    """nearest trunk along a 2D ray: (t, cell i, cell j, hit x, hit y) or t = -1"""
    best = 1e9; bi = 0; bj = 0; bx = 0.0; by = 0.0
    i = int(math.floor(ox / 2.6)); j = int(math.floor(oy / 2.6))
    sx = 1 if dx > 0 else -1; sy = 1 if dy > 0 else -1
    tdx = abs(2.6 / dx) if dx != 0 else 1e9; tdy = abs(2.6 / dy) if dy != 0 else 1e9
    nx = ((i + (1 if dx > 0 else 0)) * 2.6 - ox) / dx if dx != 0 else 1e9
    ny = ((j + (1 if dy > 0 else 0)) * 2.6 - oy) / dy if dy != 0 else 1e9
    tcur = 0.0
    for _ in range(400):
        # check this cell and its neighbours (a trunk's circle may poke into the next cell)
        for di in range(-1, 2):
            for dj in range(-1, 2):
                ok, x, y, r, hg = tree(i + di, j + dj)
                if not ok: continue
                fx = ox - x; fy = oy - y
                b = fx * dx + fy * dy; c = fx * fx + fy * fy - r * r
                disc = b * b - c
                if disc < 0: continue
                t = -b - math.sqrt(disc)
                if t > 0.05 and t < best:
                    best = t; bi = i + di; bj = j + dj; bx = ox + dx * t; by = oy + dy * t
        if best < tcur: break
        if nx < ny:
            tcur = nx; nx += tdx; i += sx
        else:
            tcur = ny; ny += tdy; j += sy
        if tcur > maxd: break
    if best > maxd: return -1.0, 0, 0, 0.0, 0.0
    return best, bi, bj, bx, by

@njit(fastmath=True, inline='always', cache=True)
def vnoise(x, y, s):
    i = math.floor(x); j = math.floor(y); fx = x - i; fy = y - j
    ux = fx * fx * (3 - 2 * fx); uy = fy * fy * (3 - 2 * fy)
    ii = int(i); jj = int(j)
    a = h2(ii, jj, s); b = h2(ii + 1, jj, s); c = h2(ii, jj + 1, s); d = h2(ii + 1, jj + 1, s)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy

@njit(fastmath=True, cache=True)
def bark(ci, cj, ang, h):
    """birch bark albedo: white with black horizontal dashes (lenticels) and dark patches lower down"""
    a = 0.78
    # horizontal dashes: short bands around part of the trunk
    band = vnoise(ang * 0.5 + ci * 7.1, h * 11.0 + cj * 3.3, 11)
    seg = vnoise(ang * 2.2, h * 1.5 + ci, 12)
    if band > 0.82 and seg > 0.40: a = 0.07
    elif band > 0.76 and seg > 0.52: a = 0.22
    # big dark scars
    sc = vnoise(ang * 0.9 + cj, h * 0.8 + ci * 1.7, 13)
    if sc > 0.86: a = min(a, 0.12)
    # the base of an old birch is dark and rough
    if h < 1.2:
        k = (1.2 - h) / 1.2
        rough = vnoise(ang * 4.0, h * 6.0, 14)
        a = a * (1 - k * 0.8) + 0.06 * k * rough
    return a

@njit(fastmath=True, cache=True)
def shadow(px, py, mx, my, mz, maxd):
    """is the snow at (px, py) in a trunk's shadow (moon direction mx, my, mz)?"""
    l = math.sqrt(mx * mx + my * my)
    dx = mx / l; dy = my / l
    t, ci, cj, hx, hy = cast(px, py, dx, dy, maxd)
    if t < 0: return 1.0
    ok, x, y, r, hg = tree(ci, cj)
    # the shadow reaches only as far as the trunk is tall
    if t * mz / l > hg: return 1.0
    return 0.18

@njit(parallel=True, fastmath=True, cache=True)
def render_k(out, cx, cy, yaw, eye, f, mx, my, mz, moon_i, amb_i, haze_d, star_gain, seed_t):
    H, W = out.shape[0], out.shape[1]
    fwx = math.sin(yaw); fwy = math.cos(yaw)
    rtx = math.cos(yaw); rty = -math.sin(yaw)
    fogc0, fogc1, fogc2 = 0.006, 0.009, 0.020
    for col in prange(W):
        u = (col + 0.5 - W / 2) / f
        dx = fwx + rtx * u; dy = fwy + rty * u
        L = math.sqrt(dx * dx + dy * dy)
        tn, ci, cj, hx, hy = cast(cx, cy, dx / L, dy / L, 160.0)
        t = tn / L if tn > 0 else -1.0
        ok, tx, ty, tr, thg = tree(ci, cj)
        if t < 0: ok = False
        # the trunk's surface normal at the hit, its lighting (lambert + a little wrap), its angle for the bark
        nx = (hx - tx) / tr if ok else 0.0; ny = (hy - ty) / tr if ok else 0.0
        lam = max(0.0, nx * mx + ny * my) / math.sqrt(mx * mx + my * my) * math.sqrt(mx * mx + my * my)
        ang = math.atan2(ny, nx) * tr * 6.0 if ok else 0.0
        for row in range(H):
            v = (H / 2 - (row + 0.5)) / f
            r0 = 0.0; g0 = 0.0; b0 = 0.0; z = 1e9
            hit_trunk = False
            if ok:
                hgt = eye + v * t
                if hgt >= 0.0 and hgt <= thg:
                    hit_trunk = True; z = t
                    a = bark(ci, cj, ang, hgt)
                    # the trunk thins near the top: fade into the night above
                    li = moon_i * (lam * 0.85 + 0.15) + amb_i
                    r0 = a * li * 0.92; g0 = a * li * 0.97; b0 = a * li * 1.08
            if not hit_trunk:
                if v < 0:
                    zg = eye / (-v)
                    if ok and zg > t: zg = t
                    px = cx + dx * zg; py = cy + dy * zg
                    z = zg
                    sn = 0.62 + 0.12 * vnoise(px * 0.7, py * 0.7, 21) + 0.06 * vnoise(px * 4.0, py * 4.0, 22)
                    sh = shadow(px, py, mx, my, mz, 30.0) if zg < 60 else 0.6
                    li = moon_i * mz * sh + amb_i * 0.8
                    # sparkles in the snow
                    sp = h2(int(px * 40.0), int(py * 40.0), 31)
                    glint = 0.0
                    if sp > 0.9993 and zg < 12: glint = 3.0 * (1 - zg / 12)
                    r0 = sn * li * 0.88 + glint; g0 = sn * li * 0.95 + glint; b0 = sn * li * 1.12 + glint
                else:
                    # the sky between and above the far trunks: deep blue, stars
                    alt = v
                    r0 = 0.010 + 0.010 * math.exp(-alt * 6.0); g0 = 0.014 + 0.012 * math.exp(-alt * 6.0); b0 = 0.032 + 0.020 * math.exp(-alt * 6.0)
                    sx = int((math.atan2(dx, dy) + yaw * 0.0) * 900.0); sy = int(alt * 900.0)
                    hs_ = h2(sx, sy, 41)
                    if hs_ > 0.9975:
                        m = (hs_ - 0.9975) / 0.0025
                        tw = 0.75 + 0.25 * math.sin(seed_t * 3.0 + hs_ * 1000.0)
                        s = star_gain * m * m * 1.6 * tw
                        r0 += s * 0.95; g0 += s * 0.97; b0 += s
                    z = 1e9
            # night haze: dark blue, never milky
            k = math.exp(-z / haze_d) if z < 1e8 else 0.0
            if z < 1e8:
                r0 = r0 * k + fogc0 * (1 - k); g0 = g0 * k + fogc1 * (1 - k); b0 = b0 * k + fogc2 * (1 - k)
            out[row, col, 0] = r0; out[row, col, 1] = g0; out[row, col, 2] = b0

def render(cx, cy, yaw, eye=1.65, W=1080, H=1920, vfov=72.0, moon_i=1.0, amb_i=0.05, haze_d=26.0, star_gain=1.0, t=0.0):
    out = np.zeros((H, W, 3), np.float32)
    f = (H / 2) / math.tan(math.radians(vfov) / 2)
    render_k(out, cx, cy, yaw, eye, f, MOON[0], MOON[1], MOON[2], moon_i, amb_i, haze_d, star_gain, t)
    return out

@njit(cache=True)
def map_hits(cx, cy, n, maxd):
    out = np.empty(n)
    for k in range(n):
        a = 2 * math.pi * k / n
        t, ci, cj, hx, hy = cast(cx, cy, math.sin(a), math.cos(a), maxd)
        out[k] = t if t > 0 else maxd
    return out

def trees_near(cx, cy, R):
    pts = []
    i0, i1 = int(math.floor((cx - R) / CELL)) - 1, int(math.floor((cx + R) / CELL)) + 1
    j0, j1 = int(math.floor((cy - R) / CELL)) - 1, int(math.floor((cy + R) / CELL)) + 1
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            ok, x, y, r, h = tree(i, j)
            if ok and (x - cx) ** 2 + (y - cy) ** 2 < R * R: pts.append((x, y, r))
    return np.array(pts)

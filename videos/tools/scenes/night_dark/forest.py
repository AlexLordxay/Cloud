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

@njit(fastmath=True, cache=True)
def gather(ox, oy, dx, dy, maxd, reach, ct, ci_, cj_, K):
    """trunks whose crown (radius `reach`) crosses the 2D ray, nearest first (closest-approach distance); count"""
    n = 0
    i = int(math.floor(ox / 2.6)); j = int(math.floor(oy / 2.6))
    sx = 1 if dx > 0 else -1; sy = 1 if dy > 0 else -1
    tdx = abs(2.6 / dx) if dx != 0 else 1e9; tdy = abs(2.6 / dy) if dy != 0 else 1e9
    nx = ((i + (1 if dx > 0 else 0)) * 2.6 - ox) / dx if dx != 0 else 1e9
    ny = ((j + (1 if dy > 0 else 0)) * 2.6 - oy) / dy if dy != 0 else 1e9
    tcur = 0.0
    for _ in range(600):
        for di in range(-1, 2):
            for dj in range(-1, 2):
                ii = i + di; jj = j + dj
                ok, x, y, r, hg = tree(ii, jj)
                if not ok: continue
                b = (x - ox) * dx + (y - oy) * dy
                if b < 0.3: continue
                p = abs((x - ox) * (-dy) + (y - oy) * dx)
                if p > reach: continue
                dup = False
                for k in range(n):
                    if ci_[k] == ii and cj_[k] == jj: dup = True
                if dup: continue
                if n < K:
                    ct[n] = b; ci_[n] = ii; cj_[n] = jj; n += 1
                else:
                    far = 0
                    for k in range(1, K):
                        if ct[k] > ct[far]: far = k
                    if b < ct[far]:
                        ct[far] = b; ci_[far] = ii; cj_[far] = jj
        if n >= K and tcur > 40.0: break
        if nx < ny:
            tcur = nx; nx += tdx; i += sx
        else:
            tcur = ny; ny += tdy; j += sy
        if tcur > maxd: break
    for a in range(1, n):
        k = a
        while k > 0 and ct[k] < ct[k - 1]:
            ct[k], ct[k - 1] = ct[k - 1], ct[k]
            ci_[k], ci_[k - 1] = ci_[k - 1], ci_[k]
            cj_[k], cj_[k - 1] = cj_[k - 1], cj_[k]
            k -= 1
    return n

@njit(fastmath=True, inline='always', cache=True)
def ridge(x, y, s):
    return 1.0 - abs(vnoise(x, y, s) * 2.0 - 1.0)

@njit(fastmath=True, cache=True)
def bark2(ci, cj, a, h, r0):
    """birch bark albedo: chalk white, thin black lenticels across the trunk, dark scars, a dark cracked base"""
    alb = 0.80 + 0.06 * vnoise(a * 3.0, h * 2.0, 50)
    u = a * r0 * 6.0
    band = vnoise(u * 0.7 + ci * 5.3, h * 16.0 + cj * 2.1, 51)
    seg = vnoise(u * 2.4 + cj, h * 2.2 + ci, 52)
    if band > 0.84 and seg > 0.38: alb = 0.10
    elif band > 0.80 and seg > 0.50: alb = 0.30
    sc = vnoise(u * 1.1 + cj * 3.0, h * 0.9 + ci * 1.7, 53)
    if sc > 0.87: alb = min(alb, 0.09 + 0.1 * (1.0 - (sc - 0.87) / 0.13))
    base = 1.6 + 1.2 * h2(ci, cj, 54)
    if h < base:
        k = (1.0 - h / base) ** 0.8
        fur = ridge(u * 3.0, h * 1.5, 55)
        dark = 0.05 + 0.10 * fur ** 3
        if vnoise(u * 1.3, h * 3.0, 56) < 0.55 + 0.45 * k: alb = alb * (1 - k) + dark * k
    return alb

@njit(parallel=True, fastmath=True, cache=True)
def render2_k(out, cx, cy, yaw, eye, f, mx, my, mz, moon_i, amb_i, haze_d, star_gain, seed_t, mrow, mcol, mrad):
    H, W = out.shape[0], out.shape[1]
    fwx = math.sin(yaw); fwy = math.cos(yaw)
    rtx = math.cos(yaw); rty = -math.sin(yaw)
    mh = math.sqrt(mx * mx + my * my)
    mhx = mx / mh; mhy = my / mh
    K = 12
    for col in prange(W):
        u = (col + 0.5 - W / 2) / f
        ddx = fwx + rtx * u; ddy = fwy + rty * u
        L = math.sqrt(ddx * ddx + ddy * ddy)
        dx = ddx / L; dy = ddy / L
        ct = np.empty(K); ci_ = np.empty(K, np.int64); cj_ = np.empty(K, np.int64)
        n = gather(cx, cy, dx, dy, 140.0, 2.8, ct, ci_, cj_, K)
        cosm = dx * mhx + dy * mhy
        gm = max(0.0, cosm) ** 6
        fr = 0.0036 + 0.007 * gm; fgc = 0.0056 + 0.009 * gm; fb = 0.0142 + 0.014 * gm
        for row in range(H):
            v = (H / 2 - (row + 0.5)) / f
            T = 1.0; r_ = 0.0; g_ = 0.0; b_ = 0.0
            zg = eye / (-v) if v < 0 else 1e9
            for k in range(n):
                z = ct[k] / L
                if z > zg: break
                ok, tx, ty, r0, hgt = tree(ci_[k], cj_[k])
                h = eye + v * z
                lx = (h2(ci_[k], cj_[k], 60) - 0.5) * 0.05; ly = (h2(ci_[k], cj_[k], 61) - 0.5) * 0.05
                ph = h2(ci_[k], cj_[k], 62) * 6.28
                bend = 0.10 * math.sin(h * 0.32 + ph)
                ccx = tx + lx * h + bend * 0.7; ccy = ty + ly * h + bend * 0.7
                dp = (ccx - cx) * (-dy) + (ccy - cy) * dx
                rr = r0 * (1.0 - 0.55 * min(1.0, max(0.0, h / hgt)))
                fog = math.exp(-z / haze_d)
                if h >= 0.0 and h <= hgt and abs(dp) < rr:
                    s = -dp / rr
                    c0 = math.sqrt(max(0.0, 1.0 - s * s))
                    nx_ = s * (-dy) - c0 * dx; ny_ = s * dx - c0 * dy
                    ndl = nx_ * mx + ny_ * my
                    lam = max(0.0, ndl)
                    rim = math.sqrt(lam) * (1.0 - c0) ** 2 * 2.2
                    sh = 1.0
                    if lam > 0: sh = shadow(tx + nx_ * rr * 1.5, ty + ny_ * rr * 1.5, mx, my, mz, 25.0)
                    a = math.asin(max(-1.0, min(1.0, s))) + h2(ci_[k], cj_[k], 63) * 6.28
                    alb = bark2(ci_[k], cj_[k], a, h, r0)
                    bounce = 0.35 * math.exp(-h / 2.5)
                    li = moon_i * (lam + rim) * sh
                    am = amb_i * (2.2 + bounce * 9.0)
                    cr = alb * (li * 0.90 + am * 0.70); cg = alb * (li * 0.96 + am * 0.82); cb = alb * (li * 1.06 + am * 1.25)
                    r_ += T * (cr * fog + fr * (1 - fog)); g_ += T * (cg * fog + fgc * (1 - fog)); b_ += T * (cb * fog + fb * (1 - fog))
                    T = 0.0
                    break
                c0h = 0.42 * hgt
                if h > c0h and h < hgt + 1.0:
                    q = (h - c0h) / (hgt + 1.0 - c0h)
                    cw = 0.5 + 2.1 * math.sin(math.pi * min(1.0, q * 0.85 + 0.1)) * (0.7 + 0.5 * h2(ci_[k], cj_[k], 64))
                    if abs(dp) < cw:
                        e = 1.0 - abs(dp) / cw
                        # twigs: a fine lace (branch lines going out and down from the trunk), denser near it
                        # weeping birch: thin twigs hanging down in long strands, a few branches slanting out of the trunk
                        sg = 1.0 if dp > 0 else -1.0
                        tw = ridge(dp * 8.0 + ci_[k] * 3.1, h * 0.45 + dp * 0.3, 70) ** 28
                        tw += 0.7 * ridge(dp * 17.0 + cj_[k] * 1.7, h * 0.8 - dp * 0.5, 71) ** 30
                        tw += 0.9 * ridge(abs(dp) * 2.2 - h * 1.1 + ci_[k], dp * 0.2, 72) ** 40 * (0.3 + 0.7 * e)
                        a_ = min(0.6, tw * 1.1 * (0.15 + 0.85 * e ** 0.8) * (0.5 + 0.5 * (1 - q)))
                        if a_ > 0.01:
                            tl = 0.004 + moon_i * 0.05 * max(0.0, cosm) ** 6 * e
                            cr = tl * 0.8; cg = tl * 0.9; cb = tl * 1.2
                            r_ += T * a_ * (cr * fog + fr * (1 - fog)); g_ += T * a_ * (cg * fog + fgc * (1 - fog)); b_ += T * a_ * (cb * fog + fb * (1 - fog))
                            T *= (1 - a_)
                            if T < 0.02: break
            if T > 0.0:
                if v < 0:
                    px = cx + ddx * zg; py = cy + ddy * zg
                    e0 = vnoise(px * 0.35, py * 0.35, 80); ex = vnoise(px * 0.35 + 0.05, py * 0.35, 80); ey = vnoise(px * 0.35, py * 0.35 + 0.05, 80)
                    gx = (ex - e0) * 6.0; gy = (ey - e0) * 6.0
                    nz = 1.0 / math.sqrt(1 + gx * gx + gy * gy)
                    ndl = (-gx * mx - gy * my + mz) * nz
                    sh = shadow(px, py, mx, my, mz, 30.0) if zg < 70 else 0.7
                    if zg < 25:
                        sh = (sh + shadow(px + 0.22, py + 0.09, mx, my, mz, 30.0) + shadow(px - 0.18, py + 0.15, mx, my, mz, 30.0)) / 3.0
                    ao = 1.0
                    i0 = int(math.floor(px / 2.6)); j0 = int(math.floor(py / 2.6))
                    for di in range(-1, 2):
                        for dj in range(-1, 2):
                            ok2, x2, y2, r2, h22 = tree(i0 + di, j0 + dj)
                            if ok2:
                                dd = math.sqrt((px - x2) ** 2 + (py - y2) ** 2)
                                ao = min(ao, 0.45 + 0.55 * min(1.0, max(0.0, (dd - r2) / 0.7)))
                    sn = 0.74 + 0.10 * vnoise(px * 1.2, py * 1.2, 81) + 0.06 * vnoise(px * 6.0, py * 6.0, 83)
                    li = moon_i * max(0.0, ndl) * sh + amb_i * 1.1
                    glint = 0.0
                    sp = h2(int(px * 60.0), int(py * 60.0), 82)
                    if sh > 0.5 and sp > 0.9992 and zg < 9: glint = 2.5 * (1 - zg / 9)
                    cr = sn * li * 0.86 * ao + glint; cg = sn * li * 0.94 * ao + glint; cb = sn * li * 1.14 * ao + glint
                    fog = math.exp(-zg / haze_d)
                    r_ += T * (cr * fog + fr * (1 - fog)); g_ += T * (cg * fog + fgc * (1 - fog)); b_ += T * (cb * fog + fb * (1 - fog))
                else:
                    alt = v
                    gl = max(0.0, cosm) ** 4 * math.exp(-abs(alt - mz) * 3.0)
                    cr = 0.0030 + 0.0006 * math.exp(-alt * 5.0) + 0.04 * gl; cg = 0.0048 + 0.0008 * math.exp(-alt * 5.0) + 0.045 * gl
                    cb = 0.0125 + 0.0018 * math.exp(-alt * 5.0) + 0.06 * gl
                    sx = int(math.atan2(dx, dy) * 900.0); sy = int(alt * 900.0)
                    hs_ = h2(sx, sy, 41)
                    if hs_ > 0.9978:
                        m = (hs_ - 0.9978) / 0.0022
                        tw_ = 0.75 + 0.25 * math.sin(seed_t * 3.0 + hs_ * 1000.0)
                        st = star_gain * m * m * 1.4 * tw_ * (1 - min(1.0, gl * 3))
                        cr += st * 0.95; cg += st * 0.97; cb += st
                    dm = math.sqrt((row - mrow) ** 2 + (col - mcol) ** 2)
                    if dm < mrad:
                        mm = math.sqrt(1 - (dm / mrad) ** 2)
                        mt = 4.0 * (0.75 + 0.25 * mm) * (0.92 + 0.08 * vnoise(col * 0.15, row * 0.15, 90))
                        cr = mt * 0.98; cg = mt * 0.97; cb = mt * 0.92
                    else:
                        halo = math.exp(-(dm - mrad) / 26.0) * 0.35 + math.exp(-(dm - mrad) / 160.0) * 0.06
                        cr += halo * 0.75; cg += halo * 0.85; cb += halo * 1.0
                    r_ += T * cr; g_ += T * cg; b_ += T * cb
            out[row, col, 0] = r_; out[row, col, 1] = g_; out[row, col, 2] = b_

MOON_AZ, MOON_ALT = 21.0, 15.0

def render(cx, cy, yaw, eye=1.65, W=1080, H=1920, vfov=72.0, moon_i=1.0, amb_i=0.05, haze_d=26.0, star_gain=1.0, t=0.0):
    out = np.zeros((H, W, 3), np.float32)
    f = (H / 2) / math.tan(math.radians(vfov) / 2)
    a, e = math.radians(MOON_AZ), math.radians(MOON_ALT)
    md = np.array([math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)])
    fw = np.array([math.sin(yaw), math.cos(yaw)]); rt = np.array([math.cos(yaw), -math.sin(yaw)])
    zf = md[0] * fw[0] + md[1] * fw[1]
    if zf > 0.05:
        mcol = W / 2 + f * (md[0] * rt[0] + md[1] * rt[1]) / zf; mrow = H / 2 - f * md[2] / zf
    else:
        mcol, mrow = -9999.0, -9999.0
    render2_k(out, cx, cy, yaw, eye, f, md[0], md[1], md[2], moon_i, amb_i, haze_d, star_gain, t, mrow, mcol, 13.0)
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

# «Гемініди» — the probe DESTINY+ (JAXA), ray-marched like Phaethon (numba). After apophis/objs.py (the satellite).
import math
import numpy as np
import numba as nb
from phaethon import vn3

@nb.njit(inline='always')
def _box2(u, v, s):
    qx = abs(u) - s; qy = abs(v) - s
    return math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2) + min(max(qx, qy), 0.0)

@nb.njit(inline='always')
def _box3(x, y, z, a, b, c):
    qx = abs(x) - a; qy = abs(y) - b; qz = abs(z) - c
    return (math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2) + min(max(qx, max(qy, qz)), 0.0))

@nb.njit(inline='always')
def _cyl(x, y, z, r, z0, z1):
    d = math.sqrt(x * x + y * y) - r
    e = max(z0 - z, z - z1)
    return math.sqrt(max(d, 0.0) ** 2 + max(e, 0.0) ** 2) + min(max(d, e), 0.0)

@nb.njit(inline='always')
def _cap(x, y, z, cx, cy, cz, ax, ay, az, rad, R, th):
    """a shallow spherical dish: centre of the dish at c, opening towards axis a, aperture radius rad, sphere radius R"""
    px = x - cx; py = y - cy; pz = z - cz
    h = px * ax + py * ay + pz * az
    rx_ = px - ax * h; ry_ = py - ay * h; rz_ = pz - az * h
    rr = math.sqrt(rx_ * rx_ + ry_ * ry_ + rz_ * rz_)
    sph = abs(math.sqrt((px - ax * R) ** 2 + (py - ay * R) ** 2 + (pz - az * R) ** 2) - R) - th
    sag = R - math.sqrt(max(R * R - rad * rad, 0.0))
    return max(sph, max(rr - rad, max(-h - 0.05, h - sag - 0.05)))

@nb.njit(inline='always')
def _seg(x, y, z, ax_, ay_, az_, bx, by, bz, r):
    """a rod from a to b"""
    px = x - ax_; py = y - ay_; pz = z - az_; dx = bx - ax_; dy = by - ay_; dz = bz - az_
    t = max(0.0, min(1.0, (px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz)))
    qx = px - dx * t; qy = py - dy * t; qz = pz - dz * t
    return math.sqrt(qx * qx + qy * qy + qz * qz) - r

@nb.njit(inline='always')
def destiny(x, y, z):
    """(distance, material) for DESTINY+ (JAXA; artist's model after the published drawings): a ~1.5-m gold-foil box,
    two long solar wings (4 panels each, along +-y), a high-gain dish on top (+z), the tracking camera (a barrel with a
    mirror head) on the front (-x), the dust analyser on the top deck, ion engines at the back (+x).
    materials: 1 gold MLI foil, 2 solar cells, 3 white, 4 silver, 5 dark"""
    bus = _box3(x, y, z, 0.75, 0.70, 0.80)
    d = bus; m = 1
    if bus < 0.3:
        cr = 0.020 * (vn3(x * 3.3, y * 3.3 + 2.0, z * 3.3) - 0.5) + 0.009 * (vn3(x * 9.0 + 5.0, y * 9.0, z * 9.0) - 0.5)
        if abs(y) > 0.66 and abs(x) < 0.6 and abs(z) < 0.66:
            m = 4; d = bus
        else:
            d = bus - cr
    ay = abs(y)
    boom = _box3(x, ay - 1.05, z, 0.05, 0.36, 0.05)
    if boom < d: d = boom; m = 5
    if ay > 1.3:
        q = (ay - 1.4) / 1.72
        i = max(0.0, min(3.0, math.floor(q)))
        yc = 1.4 + (i + 0.5) * 1.72 - 0.04
        pan = _box3(x, ay - yc, z, 0.02, 0.82, 0.62)
        if pan < d: d = pan; m = 2
        hg = _box3(x, ay - (1.4 + 1.72 * max(1.0, min(3.0, math.floor(q + 0.5))) - 0.04), z, 0.04, 0.06, 0.45)
        if hg < d: d = hg; m = 5
    dish = _cap(x, y, z, 0.15, -0.15, 1.25, 0.0, 0.0, 1.0, 0.48, 1.1, 0.025)
    if dish < d: d = dish; m = 3
    mast = _seg(x, y, z, 0.15, -0.15, 0.8, 0.15, -0.15, 1.25, 0.05)
    if mast < d: d = mast; m = 5
    cam_ = _cyl(y - 0.25, z + 0.1, -x, 0.2, 0.7, 1.25)
    if cam_ < d: d = cam_; m = 5
    head = _box3(x + 1.38, y - 0.25, z + 0.1, 0.14, 0.24, 0.24)
    if head < d: d = head; m = 4
    dda = _cyl(x + 0.35, y - 0.35, z, 0.22, 0.75, 1.05)
    if dda < d: d = dda; m = 3
    for sy in (-0.3, 0.3):
        for sz in (-0.3, 0.3):
            ie = _cyl(y - sy, z - sz, x, 0.11, 0.7, 0.86)
            if ie < d: d = ie; m = 5
    return d, m

@nb.njit(inline='always')
def scene(kind, x, y, z):
    return destiny(x, y, z)

@nb.njit(parallel=True, fastmath=True, cache=True)
def k_obj(out, depth, kind, ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz, k, R, px0, py0, pz0, sx, sy, sz,
          ex, ey, ez, sun_k, earth_k, BC, BR, x0, x1, y0, y1, ss, eps):
    for j in nb.prange(y0, y1):
        for i in range(x0, x1):
            accr = 0.0; accg = 0.0; accb = 0.0; cov = 0.0; dmin = 1e30
            for sj in range(ss):
                for si in range(ss):
                    X = (i + (si + 0.5) / ss - out.shape[1] / 2) / k; Y = -(j + (sj + 0.5) / ss - out.shape[0] / 2) / k
                    dx = fx + X * rx + Y * ux; dy = fy + X * ry + Y * uy; dz = fz + X * rz + Y * uz
                    n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
                    lx = ox - px0; ly = oy - py0; lz = oz - pz0
                    bx = R[0, 0] * lx + R[1, 0] * ly + R[2, 0] * lz
                    by = R[0, 1] * lx + R[1, 1] * ly + R[2, 1] * lz
                    bz = R[0, 2] * lx + R[1, 2] * ly + R[2, 2] * lz
                    vx = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz
                    vy = R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz
                    vz = R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz
                    # bounding sphere around BC
                    cx_ = bx - BC[0]; cy_ = by - BC[1]; cz_ = bz - BC[2]
                    b = cx_ * vx + cy_ * vy + cz_ * vz; c = cx_ * cx_ + cy_ * cy_ + cz_ * cz_ - BR * BR
                    disc = b * b - c
                    if disc <= 0: continue
                    sq = math.sqrt(disc); t = max(0.0, -b - sq); tmax = -b + sq
                    hit = False; mat = 0
                    for it in range(220):
                        qx = bx + vx * t; qy = by + vy * t; qz = bz + vz * t
                        dd, mat = scene(kind, qx, qy, qz)
                        if dd < eps * (1.0 + 0.002 * t):
                            hit = True; break
                        t += dd * 0.9
                        if t > tmax: break
                    if not hit or t > depth[j, i]: continue
                    dmin = min(dmin, t)
                    qx = bx + vx * t; qy = by + vy * t; qz = bz + vz * t
                    e = eps * 2.0
                    nx = scene(kind, qx + e, qy, qz)[0] - scene(kind, qx - e, qy, qz)[0]
                    ny = scene(kind, qx, qy + e, qz)[0] - scene(kind, qx, qy - e, qz)[0]
                    nz = scene(kind, qx, qy, qz + e)[0] - scene(kind, qx, qy, qz - e)[0]
                    nn = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12; nx /= nn; ny /= nn; nz /= nn
                    lsx = R[0, 0] * sx + R[1, 0] * sy + R[2, 0] * sz
                    lsy = R[0, 1] * sx + R[1, 1] * sy + R[2, 1] * sz
                    lsz = R[0, 2] * sx + R[1, 2] * sy + R[2, 2] * sz
                    mu0 = nx * lsx + ny * lsy + nz * lsz
                    sh = 0.0
                    if mu0 > 0:
                        sh = 1.0; st = eps * 6.0
                        for it2 in range(90):
                            hd = scene(kind, qx + nx * eps * 3 + lsx * st, qy + ny * eps * 3 + lsy * st, qz + nz * eps * 3 + lsz * st)[0]
                            if hd < eps * 0.5: sh = 0.0; break
                            sh = min(sh, 10.0 * hd / st)
                            st += max(hd, eps)
                            if st > BR * 2.0: break
                    # ambient occlusion
                    ao = 0.0
                    for a_ in range(1, 4):
                        hh = eps * 8.0 * a_ * a_
                        ao += (hh - scene(kind, qx + nx * hh, qy + ny * hh, qz + nz * hh)[0]) / hh / a_
                    ao = max(0.25, 1.0 - 0.45 * ao)
                    # materials
                    if mat == 0:
                        ar, ag, ab = 0.30, 0.21, 0.15; spec = 0.06; pw = 20.0
                    elif mat == 1:
                        tv = vn3(qx * 2.3, qy * 2.3, qz * 2.3)
                        ar, ag, ab = 0.80 + 0.15 * tv, 0.52 + 0.18 * tv, 0.16 + 0.12 * tv; spec = 0.8; pw = 45.0
                    elif mat == 4:
                        ar, ag, ab = 0.20, 0.21, 0.23; spec = 1.6; pw = 120.0
                    elif mat == 5:
                        ar, ag, ab = 0.10, 0.10, 0.11; spec = 0.2; pw = 30.0
                    elif mat == 2:
                        # cells with a light grid
                        gy = (abs(qy) * 6.0) % 1.0; gz = (qz * 6.0 + 30.0) % 1.0
                        line = 1.0 if (gy < 0.07 or gz < 0.07) else 0.0
                        ar = 0.012 + 0.035 * line; ag = 0.022 + 0.04 * line; ab = 0.065 + 0.05 * line; spec = 0.45; pw = 150.0
                    else:
                        ar, ag, ab = 0.82, 0.82, 0.80; spec = 0.25; pw = 40.0
                    # specular (Blinn) towards the camera
                    hx = lsx - vx; hy = lsy - vy; hz = lsz - vz
                    hn = math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-12
                    sp = max(0.0, (nx * hx + ny * hy + nz * hz) / hn) ** pw * spec * 6.0
                    lit = max(mu0, 0.0) * sh
                    lex = R[0, 0] * ex + R[1, 0] * ey + R[2, 0] * ez
                    ley = R[0, 1] * ex + R[1, 1] * ey + R[2, 1] * ez
                    lez = R[0, 2] * ex + R[1, 2] * ey + R[2, 2] * ez
                    me = (max(0.0, nx * lex + ny * ley + nz * lez) * 0.6 + 0.12) * ao
                    accr += ar * (lit * sun_k * ao + me * earth_k * 0.55) + sp * lit * sun_k * (ar if mat == 1 else 1.0)
                    accg += ag * (lit * sun_k * ao + me * earth_k * 0.75) + sp * lit * sun_k * (ag if mat == 1 else 1.0)
                    accb += ab * (lit * sun_k * ao + me * earth_k * 1.10) + sp * lit * sun_k * (ab if mat == 1 else 1.0)
                    cov += 1.0
            if cov > 0:
                w = cov / (ss * ss)
                out[j, i, 0] = out[j, i, 0] * (1 - w) + accr / (ss * ss)
                out[j, i, 1] = out[j, i, 1] * (1 - w) + accg / (ss * ss)
                out[j, i, 2] = out[j, i, 2] * (1 - w) + accb / (ss * ss)
                depth[j, i] = dmin

BOUNDS = {1: (np.array([0.0, 0.0, 0.0]), 8.6, 0.004)}

def draw(img, depth, c, kind, R, p0, sun, earth_dir, sun_k=1.3, earth_k=0.35, ss=2):
    o, f, r, u, k = c
    Hh, Ww = img.shape[:2]
    BC, BR, eps = BOUNDS[kind]
    cw = np.asarray(p0, float) + np.asarray(R) @ BC
    d = cw - o; z = d @ f
    if z <= 0: return
    cx = Ww / 2 + k * (d @ r) / z; cy = Hh / 2 - k * (d @ u) / z
    rad = k * BR / max(z - BR, 1.0) + 4
    x0, x1 = int(max(0, cx - rad)), int(min(Ww, cx + rad)); y0, y1 = int(max(0, cy - rad)), int(min(Hh, cy + rad))
    if x1 <= x0 or y1 <= y0: return
    s = np.asarray(sun, float); e = np.asarray(earth_dir, float)
    k_obj(img, depth, kind, o[0], o[1], o[2], f[0], f[1], f[2], r[0], r[1], r[2], u[0], u[1], u[2], k,
          np.ascontiguousarray(R, np.float64), float(p0[0]), float(p0[1]), float(p0[2]), s[0], s[1], s[2], e[0], e[1], e[2],
          sun_k, earth_k, BC, BR, x0, x1, y0, y1, ss, eps)

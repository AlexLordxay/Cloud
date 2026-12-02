# «Апофіс» — two man-made things for scale, ray-marched like the rock (numba):
#   TOWER  the Eiffel Tower (330 m): four lattice legs curving into one shaft, three platforms, the top and the antenna;
#          bronze-brown paint. Origin at the middle of its base, z up. (Shape after the published dimensions: base 125 m
#          square, platforms at 57, 115 and 276 m.)
#   SAT    a geostationary communications satellite (~30 m across): a gold-foil box, two long solar wings (dark blue
#          cells with a grid), a white dish, struts. Origin at the body's centre; wings along ±y, dish towards +x.
# k_obj draws one of them (kind 0/1) into out where it is nearer than depth: diffuse + specular sunlight with
# ray-marched shadows, ambient occlusion, a bluish earthshine fill.
import math
import numpy as np
import numba as nb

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
def tower(x, y, z):
    """(distance, material): 0 = iron"""
    ax = abs(x); ay = abs(y)
    d = 1e9
    if z < 282.0:
        zc = max(z, 0.0)
        w = 62.5 * math.exp(-zc / 92.0) + 1.0                  # leg centre from the axis (each of x and y)
        s = 7.8 * math.exp(-zc / 150.0) + 1.0                  # leg half-thickness
        u = ax - w; v = ay - w
        leg = _box2(u, v, s)
        # a lattice: a hollow square tube with window bays (corner posts and cross bars stay)
        tube = max(leg, -_box2(u, v, s - 0.9))
        P = max(4.0, s * 1.5)
        zl = z - P * math.floor(z / P) - P * 0.5
        win = max(abs(zl) - (P * 0.5 - 0.8), min(abs(u), abs(v)) - (s - 1.0))
        lat = max(tube, -win)
        # the diagonal braces in each bay (an X on each face)
        fc = u if abs(u) < abs(v) else v
        lat = min(lat, max(leg, abs(abs(zl) - (P * 0.5) * abs(fc) / max(s, 1e-3)) - 0.35))
        d = min(d, max(lat, -z) * 0.6)
        # the big arches between the legs at the bottom: a strip on each face along a circle of 39 m
        M = max(ax, ay); mm = min(ax, ay)
        arch = max(abs(math.sqrt(mm * mm + z * z) - 39.0) - 1.3, abs(M - w) - 1.0)
        arch = max(arch, -z)
        d = min(d, arch * 0.7)
    # platforms
    d = min(d, _box3(x, y, z - 57.0, 36.0, 36.0, 2.2))
    d = min(d, _box3(x, y, z - 115.5, 21.0, 21.0, 1.6))
    d = min(d, _box3(x, y, z - 277.0, 9.0, 9.0, 2.0))
    # the top: lantern and antenna
    d = min(d, _cyl(x, y, z, 3.0, 277.0, 296.0))
    d = min(d, _cyl(x, y, z, 1.0, 296.0, 330.0))
    return d, 0

@nb.njit(inline='always')
def sat(x, y, z):
    """(distance, material): 1 gold foil, 2 solar cells, 3 white (dish, struts)"""
    # body, slightly crumpled foil
    body = _box3(x, y, z, 1.3, 1.1, 1.6) - 0.016 * (math.sin(x * 6.1 + z * 3.7 + 2.0 * math.sin(y * 3.1 + z)) * math.sin(y * 5.3 - z * 4.4 + 2.0 * math.sin(x * 2.3 - y)))
    d = body; m = 1
    # the wings: from |y| 2.2 to 15, 2.6 wide, thin
    yw = abs(y) - 8.6
    wing = _box3(x, yw, z, 0.03, 6.4, 1.35)
    if wing < d: d = wing; m = 2
    # yokes
    yk = _box3(x, abs(y) - 1.65, z, 0.06, 0.6, 0.06)
    if yk < d: d = yk; m = 3
    # the dish: a shallow spherical shell facing +x, 2.6 m across
    cx = 1.3 + 2.6
    rs = math.sqrt((x - cx - 2.2) ** 2 + y * y + z * z) - 3.0
    shell = max(abs(rs) - 0.04, max(max(-(x - 1.6), x - 3.6), math.sqrt(y * y + z * z) - 1.3))
    if shell < d: d = shell; m = 3
    # the feed on a strut
    fd = _cyl(y, z, x, 0.05, 1.3, 3.1)
    if fd < d: d = fd; m = 3
    # a second, smaller dish on top
    sm = max(abs(math.sqrt((x - 0.9) ** 2 + y * y + (z - 1.6 - 1.4) ** 2) - 1.3) - 0.03, max(z - 2.15, math.sqrt((x - 0.9) ** 2 + y * y) - 0.7))
    sm = max(sm, 1.7 - z)
    if sm < d: d = sm; m = 3
    return d, m

@nb.njit(inline='always')
def scene(kind, x, y, z):
    if kind == 0:
        return tower(x, y, z)
    return sat(x, y, z)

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
                        ar, ag, ab = 0.85, 0.62, 0.25; spec = 0.9; pw = 30.0
                    elif mat == 2:
                        # cells with a light grid
                        gy = (abs(qy) * 2.0) % 1.0; gz = (qz * 2.0 + 10.0) % 1.0
                        line = 1.0 if (gy < 0.06 or gz < 0.06) else 0.0
                        ar = 0.02 + 0.16 * line; ag = 0.035 + 0.16 * line; ab = 0.10 + 0.15 * line; spec = 0.12; pw = 80.0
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

BOUNDS = {0: (np.array([0.0, 0.0, 165.0]), 185.0, 0.08), 1: (np.array([0.0, 0.0, 0.0]), 16.5, 0.008)}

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

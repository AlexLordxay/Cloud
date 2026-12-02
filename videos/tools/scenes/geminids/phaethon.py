# «Геміниди» — Phaethon (from apophis/rock.py): a rounder, top-shaped body with an equatorial ridge;
# hot near the Sun: the dayside and its cracks glow (emission, heat 0…1). Based on «Апофіс» — the asteroid itself (numba ray-marcher). A two-lobed rubble pile like the radar shape of Apophis
# (~340 m long overall here ~390 m tip to tip with boulders): two ellipsoids blended, large-scale lumps, ~45 craters
# with raised rims, boulder fields and fine regolith grain. Lit by the Sun (Lommel–Seeliger + Lambert, ray-marched
# shadows) plus a faint bluish earthshine. Units: metres, asteroid body frame; the caller gives a rotation matrix.
import math
import numpy as np
import numba as nb

@nb.njit(inline='always')
def _h3(x, y, z):
    n = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791)
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return (n & 0xFFFFFF) / 16777216.0

@nb.njit(inline='always')
def vn3(x, y, z):
    xi = math.floor(x); yi = math.floor(y); zi = math.floor(z)
    fx = x - xi; fy = y - yi; fz = z - zi
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz)
    a = int(xi); b = int(yi); c = int(zi)
    v000 = _h3(a, b, c); v100 = _h3(a + 1, b, c); v010 = _h3(a, b + 1, c); v110 = _h3(a + 1, b + 1, c)
    v001 = _h3(a, b, c + 1); v101 = _h3(a + 1, b, c + 1); v011 = _h3(a, b + 1, c + 1); v111 = _h3(a + 1, b + 1, c + 1)
    x00 = v000 + (v100 - v000) * fx; x10 = v010 + (v110 - v010) * fx
    x01 = v001 + (v101 - v001) * fx; x11 = v011 + (v111 - v011) * fx
    y0 = x00 + (x10 - x00) * fy; y1 = x01 + (x11 - x01) * fy
    return y0 + (y1 - y0) * fz

@nb.njit(inline='always')
def fbm3(x, y, z, o):
    s = 0.0; a = 0.5; t = 0.0
    for i in range(o):
        s += a * vn3(x, y, z); t += a
        x, y, z = x * 2.03 + 1.7, y * 2.03 - 3.1, z * 2.03 + 0.9
        a *= 0.5
    return s / t

@nb.njit(inline='always')
def ell(px, py, pz, cx, cy, cz, rx, ry, rz):
    qx = (px - cx) / rx; qy = (py - cy) / ry; qz = (pz - cz) / rz
    k0 = math.sqrt(qx * qx + qy * qy + qz * qz)
    return (k0 - 1.0) * min(rx, min(ry, rz))

@nb.njit(inline='always')
def smin(a, b, k):
    h = max(0.0, min(1.0, 0.5 + 0.5 * (b - a) / k))
    return b + (a - b) * h - k * h * (1 - h)

@nb.njit(inline='always')
def boulders(px, py, pz, G, prob, r0, r1, salt):
    """how far p is inside the nearest block (rr - distance to its centre, > 0 inside): used as a bump, so a block
    rises from the ground only where the ground passes near its centre (half-buried, never floating). One block per
    cell, centre in the middle 40 % of the cell, radius <= 0.3 G: only the 2 x 2 x 2 nearest cells matter."""
    gx = px / G - 0.5; gy = py / G - 0.5; gz = pz / G - 0.5
    cx = int(math.floor(gx)); cy = int(math.floor(gy)); cz = int(math.floor(gz))
    best = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                ix = cx + a; iy = cy + b; iz = cz + c
                if _h3(ix * 3 + salt, iy, iz) > prob:
                    continue
                ox = (ix + 0.3 + 0.4 * _h3(ix, iy + 17 * salt, iz)) * G
                oy = (iy + 0.3 + 0.4 * _h3(ix + 5, iy, iz + salt)) * G
                oz = (iz + 0.3 + 0.4 * _h3(ix, iy + 9, iz - salt)) * G
                rr = r0 + (r1 - r0) * _h3(ix - 7, iy + salt, iz + 3) ** 2
                qx = (px - ox); qy = (py - oy) * 1.2; qz = (pz - oz) * 1.05
                # half round, half box (Chebyshev): blocky, faceted rocks
                dd = rr - (0.5 * math.sqrt(qx * qx + qy * qy + qz * qz) + 0.5 * 1.18 * max(abs(qx + 0.4 * qy), max(abs(qy - 0.3 * qz), abs(qz + 0.35 * qx))))
                if dd > -rr * 0.3:
                    dd += rr * 0.30 * (vn3(px / (rr * 0.6), py / (rr * 0.6), pz / (rr * 0.6)) - 0.5)
                best = max(best, dd)
    return best

@nb.njit(fastmath=True, cache=True)
def sdf(px, py, pz, CR, fine):
    # a spinning-top shape: an oblate body with an equatorial ridge (radius ~180 units; 1 unit ≈ 16 m)
    rq = math.sqrt(px * px + py * py)
    d = math.sqrt((rq / 180.0) ** 2 + (pz / 158.0) ** 2) * 165.0 - 165.0
    d -= 16.0 * math.exp(-(pz / 38.0) ** 2) * min(1.0, rq / 120.0)
    # big lumps
    d -= 30.0 * (fbm3(px / 120.0, py / 120.0, pz / 120.0, 4) - 0.5)
    if d > 60.0:
        return d
    # craters (centre direction, radius, depth)
    r = math.sqrt(px * px + py * py + pz * pz) + 1e-6
    qx = px / r; qy = py / r; qz = pz / r
    bowl = 0.0; rim = 0.0
    for c in range(CR.shape[0]):
        dx = qx - CR[c, 0]; dy = qy - CR[c, 1]; dz = qz - CR[c, 2]
        dist = math.sqrt(dx * dx + dy * dy + dz * dz) * 140.0
        rc = CR[c, 3]
        x = dist / rc
        if x < 1.7:
            dep = CR[c, 4]
            if x < 1.0:
                bowl = min(bowl, dep * (x * x - 1.0))
            rim = max(rim, dep * 0.28 * math.exp(-((x - 1.0) / 0.25) ** 2))
    d -= bowl + rim
    if fine and d < 18.0:
        # boulders: real blocks (one random sphere-ish rock per 16-m cell, then 6-m pebbles), blended into the ground
        # rubbly mid-scale relief (ridged): terraces and slumps
        rn = fbm3(px / 22.0 + 7.0, py / 22.0, pz / 22.0, 3)
        d -= 9.0 * (0.5 - abs(rn - 0.5)) - 2.0
        d -= 1.0 * boulders(px, py, pz, 52.0, 0.35, 7.0, 15.0, 5)
        d -= 0.9 * boulders(px, py, pz, 34.0, 0.5, 4.0, 10.0, 3)
        d -= 1.0 * boulders(px, py, pz, 14.0, 0.85, 2.0, 4.2, 1)
        if d < 4.0:
            d -= 0.8 * boulders(px, py, pz, 6.5, 0.6, 0.6, 1.9, 2)
        if d < 2.5:
            d -= 0.8 * boulders(px, py, pz, 4.2, 0.6, 0.35, 1.2, 4)
        d -= 0.9 * (fbm3(px / 1.6, py / 1.6, pz / 1.6, 3) - 0.5)
        d -= 0.35 * (fbm3(px / 0.45, py / 0.45, pz / 0.45, 2) - 0.5)
    return d

@nb.njit(inline='always')
def albedo(px, py, pz):
    n = fbm3(px / 60.0 + 4.0, py / 60.0, pz / 60.0, 3)
    m = vn3(px / 7.0, py / 7.0 + 2.0, pz / 7.0)
    sp = vn3(px / 1.1 + 3.0, py / 1.1, pz / 1.1)
    a = 0.72 + 0.70 * (n - 0.5) + 0.30 * (m - 0.5) + 0.22 * (sp - 0.5)
    # Sq-type: grey with a faint warm (reddish-brown) tint; space weathering darker on the old surfaces
    return a * 0.47, a * 0.42, a * 0.37

@nb.njit(parallel=True, fastmath=True, cache=True)
def k_rock(out, depth, ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz, k, R, px0, py0, pz0, sx, sy, sz,
           ex, ey, ez, earth_k, sun_k, CR, x0, x1, y0, y1, ss, heat):
    """renders the rock into out (H x W x 3) where it is closer than depth (km→ metres given by caller).
    Camera (o, f, r, u, k) in world metres; the rock's centre at p0, body→world rotation R (3x3); Sun direction s and
    Earth direction e in the world frame. Only the box x0..x1, y0..y1 is traced, with ss x ss samples per pixel."""
    BR = 260.0
    for j in nb.prange(y0, y1):
        for i in range(x0, x1):
            accr = 0.0; accg = 0.0; accb = 0.0; cov = 0.0; dmin = 1e30
            for sj in range(ss):
                for si in range(ss):
                    X = (i + (si + 0.5) / ss - out.shape[1] / 2) / k; Y = -(j + (sj + 0.5) / ss - out.shape[0] / 2) / k
                    dx = fx + X * rx + Y * ux; dy = fy + X * ry + Y * uy; dz = fz + X * rz + Y * uz
                    n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
                    # into the body frame
                    lx = ox - px0; ly = oy - py0; lz = oz - pz0
                    bx = R[0, 0] * lx + R[1, 0] * ly + R[2, 0] * lz
                    by = R[0, 1] * lx + R[1, 1] * ly + R[2, 1] * lz
                    bz = R[0, 2] * lx + R[1, 2] * ly + R[2, 2] * lz
                    vx = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz
                    vy = R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz
                    vz = R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz
                    b = bx * vx + by * vy + bz * vz; c = bx * bx + by * by + bz * bz - BR * BR
                    disc = b * b - c
                    if disc <= 0:
                        continue
                    sq = math.sqrt(disc); t = max(0.0, -b - sq); tmax = -b + sq
                    hit = False
                    for it in range(160):
                        qx = bx + vx * t; qy = by + vy * t; qz = bz + vz * t
                        dd = sdf(qx, qy, qz, CR, True)
                        if dd < 0.004 * t + 0.05:
                            hit = True; break
                        t += dd * (0.9 if dd > 8.0 else 0.7)
                        if t > tmax:
                            break
                    if not hit:
                        continue
                    if t * 1.0 > depth[j, i]:
                        continue
                    dmin = min(dmin, t)
                    qx = bx + vx * t; qy = by + vy * t; qz = bz + vz * t
                    e = 0.25 + 0.0005 * t
                    nx = sdf(qx + e, qy, qz, CR, True) - sdf(qx - e, qy, qz, CR, True)
                    ny = sdf(qx, qy + e, qz, CR, True) - sdf(qx, qy - e, qz, CR, True)
                    nz = sdf(qx, qy, qz + e, CR, True) - sdf(qx, qy, qz - e, CR, True)
                    nn = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx /= nn; ny /= nn; nz /= nn
                    # ambient occlusion: how buried the point is (crevices, crater floors, between blocks)
                    ao = 0.0
                    for a_ in range(1, 4):
                        hh = 1.2 * a_ * a_
                        ao += (hh - sdf(qx + nx * hh, qy + ny * hh, qz + nz * hh, CR, True)) / hh / a_
                    ao = max(0.3, 1.0 - 0.5 * ao)
                    # light directions into the body frame
                    lsx = R[0, 0] * sx + R[1, 0] * sy + R[2, 0] * sz
                    lsy = R[0, 1] * sx + R[1, 1] * sy + R[2, 1] * sz
                    lsz = R[0, 2] * sx + R[1, 2] * sy + R[2, 2] * sz
                    mu0 = nx * lsx + ny * lsy + nz * lsz
                    mu = -(nx * vx + ny * vy + nz * vz)
                    lit = 0.0
                    if mu0 > 0:
                        # shadow ray
                        sh = 1.0; st = 0.6
                        for it2 in range(70):
                            hx = qx + nx * 0.3 + lsx * st; hy = qy + ny * 0.3 + lsy * st; hz = qz + nz * 0.3 + lsz * st
                            hd = sdf(hx, hy, hz, CR, st < 40.0)
                            if hd < 0.02:
                                sh = 0.0; break
                            sh = min(sh, 9.0 * hd / st)
                            st += max(hd * 0.8, 0.3)
                            if st > 450.0:
                                break
                        ls = mu0 / (mu0 + max(mu, 0.05))
                        lit = (0.25 * ls * 2.0 + 0.75 * mu0) * max(0.0, sh)
                    lex = R[0, 0] * ex + R[1, 0] * ey + R[2, 0] * ez
                    ley = R[0, 1] * ex + R[1, 1] * ey + R[2, 1] * ez
                    lez = R[0, 2] * ex + R[1, 2] * ey + R[2, 2] * ez
                    me = max(0.0, nx * lex + ny * ley + nz * lez) * 0.6 + 0.10
                    ar, ag, ab = albedo(qx, qy, qz)
                    lit *= 0.55 + 0.45 * ao; me *= ao
                    em = 0.0
                    if heat > 0:
                        # ~750 °C on the sunlit side: a dull red glow that only shows in the thermal cracks (opening in
                        # patches), and next to nothing on the cold night side
                        warm = max(0.0, min(1.0, (mu0 + 0.45) / 0.6)) ** 1.5      # the day side and the just-set evening band
                        pm = max(0.0, min(1.0, (fbm3(qx / 70.0 + 1.0, qy / 70.0, qz / 70.0, 2) - 0.42) * 4.0))
                        crk = math.exp(-abs(fbm3(qx / 26.0 + 3.0, qy / 26.0, qz / 26.0, 3) - 0.5) * 95.0)
                        crk2 = math.exp(-abs(fbm3(qx / 9.0, qy / 9.0 + 7.0, qz / 9.0, 2) - 0.5) * 75.0) * pm
                        em = heat * (0.05 * warm + (1.5 * crk * (0.2 + 0.8 * pm) + 0.9 * crk2) * warm) * (0.4 + 0.6 * ao)
                    accr += ar * (lit * sun_k + me * earth_k * 0.55) + em * 1.0
                    accg += ag * (lit * sun_k + me * earth_k * 0.75) + em * 0.30
                    accb += ab * (lit * sun_k + me * earth_k * 1.10) + em * 0.06
                    cov += 1.0
            if cov > 0:
                w = cov / (ss * ss)
                out[j, i, 0] = out[j, i, 0] * (1 - w) + accr / (ss * ss)
                out[j, i, 1] = out[j, i, 1] * (1 - w) + accg / (ss * ss)
                out[j, i, 2] = out[j, i, 2] * (1 - w) + accb / (ss * ss)
                depth[j, i] = dmin

def craters(seed=11, n=110):
    rng = np.random.default_rng(seed)
    C = np.zeros((n, 5))
    for c in range(n):
        v = rng.normal(size=3); v /= np.linalg.norm(v)
        rc = 62.0 * rng.random() ** 3.2 + 5.0
        C[c] = (v[0], v[1], v[2], rc, rc * (0.20 + 0.10 * rng.random()))
    return C

CR = craters()

def rot(yaw, pitch, roll):
    cy, sy = math.cos(yaw), math.sin(yaw); cp, sp = math.cos(pitch), math.sin(pitch); cr, sr = math.cos(roll), math.sin(roll)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    return Rz @ Ry @ Rx

def rock(img, depth, c, R, p0, sun, earth_dir, sun_k=1.3, earth_k=0.35, ss=2, box=None, heat=0.0):
    """c: camera in metres; p0: rock centre (m); depth: per-pixel distance limit (m), updated where the rock is drawn"""
    o, f, r, u, k = c
    Hh, Ww = img.shape[:2]
    if box is None:
        # project the bounding sphere
        d = np.asarray(p0, float) - o; z = d @ f
        cx = Ww / 2 + k * (d @ r) / z; cy = Hh / 2 - k * (d @ u) / z
        rad = k * 270.0 / max(z, 1.0) + 4
        box = (int(max(0, cx - rad)), int(min(Ww, cx + rad)), int(max(0, cy - rad)), int(min(Hh, cy + rad)))
    x0, x1, y0, y1 = box
    if x1 <= x0 or y1 <= y0:
        return
    s = np.asarray(sun, float); e = np.asarray(earth_dir, float)
    k_rock(img, depth, o[0], o[1], o[2], f[0], f[1], f[2], r[0], r[1], r[2], u[0], u[1], u[2], k,
           np.ascontiguousarray(R, np.float64), float(p0[0]), float(p0[1]), float(p0[2]), s[0], s[1], s[2],
           e[0], e[1], e[2], earth_k, sun_k, CR, x0, x1, y0, y1, ss, float(heat))

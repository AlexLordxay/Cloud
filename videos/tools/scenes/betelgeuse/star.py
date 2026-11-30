# «Бетельгейзе» — the star up close (numba, CPU). Units: the star's radius R (any unit; the scene passes it).
#   A red supergiant (Teff ≈ 3 600 K): a few giant convection cells across the disc (as in 3-D radiation-hydrodynamics
#   models of red supergiants: Freytag, Chiavassa), smaller granules inside them, dark lanes, strong limb darkening and
#   a reddened, fuzzy limb (the extended molecular layer), and clumpy dust further out (the dust Betelgeuse sheds;
#   the Great Dimming of 2019–20 was such a cloud) lit by the star. For the supernova: `flash` heats the surface to
#   white-blue (shock breakout), `grow` expands the ejecta with Rayleigh–Taylor fingers, the dust lights up.
import math
import numpy as np
from numba import njit, prange

@njit(fastmath=True, inline='always', cache=True, error_model='numpy')
def h3(i, j, k, s):
    v = math.sin(i * 127.1 + j * 311.7 + k * 191.3 + s * 74.7) * 43758.5453
    return v - math.floor(v)

@njit(fastmath=True, inline='always', cache=True, error_model='numpy')
def vn3(x, y, z, s):
    i = math.floor(x); j = math.floor(y); k = math.floor(z); fx = x - i; fy = y - j; fz = z - k
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz)
    a = (h3(i, j, k, s) * (1 - fx) + h3(i + 1, j, k, s) * fx) * (1 - fy) + (h3(i, j + 1, k, s) * (1 - fx) + h3(i + 1, j + 1, k, s) * fx) * fy
    b = (h3(i, j, k + 1, s) * (1 - fx) + h3(i + 1, j, k + 1, s) * fx) * (1 - fy) + (h3(i, j + 1, k + 1, s) * (1 - fx) + h3(i + 1, j + 1, k + 1, s) * fx) * fy
    return a * (1 - fz) + b * fz

@njit(fastmath=True, cache=True, error_model='numpy')
def fbm(x, y, z, o, s):
    n = 0.0; a = 0.5; t = 0.0
    for i in range(o):
        n += a * vn3(x, y, z, s + i * 7.0); t += a
        x = x * 2.07 + 1.3; y = y * 2.07 - 0.7; z = z * 2.07 + 0.2; a *= 0.5
    return n / t

@njit(fastmath=True, cache=True, error_model='numpy')
def worley(x, y, z, s):
    # distance to the nearest and second-nearest feature point (cells), with jittered points
    i0 = math.floor(x); j0 = math.floor(y); k0 = math.floor(z)
    d1 = 9.0; d2 = 9.0
    for k in range(k0 - 1, k0 + 2):
        for j in range(j0 - 1, j0 + 2):
            for i in range(i0 - 1, i0 + 2):
                px = i + h3(i, j, k, s); py = j + h3(i, j, k, s + 1.0); pz = k + h3(i, j, k, s + 2.0)
                d = (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2
                if d < d1: d2 = d1; d1 = d
                elif d < d2: d2 = d
    return math.sqrt(d1), math.sqrt(d2)

@njit(fastmath=True, cache=True, error_model='numpy')
def bb(T):
    # blackbody colour (linear sRGB, normalised to the brightest channel) — fit for 1 000–40 000 K
    t = T / 100.0
    if t <= 66:
        r = 1.0
        g = (99.47 * math.log(t) - 161.12) / 255.0
        b = 0.0 if t <= 19 else (138.52 * math.log(t - 10) - 305.04) / 255.0
    else:
        r = 329.70 * (t - 60) ** -0.1332 / 255.0
        g = 288.12 * (t - 60) ** -0.0755 / 255.0
        b = 1.0
    r = min(max(r, 0.0), 1.0) ** 2.2; g = min(max(g, 0.0), 1.0) ** 2.2; b = min(max(b, 0.0), 1.0) ** 2.2
    return r, g, b

@njit(fastmath=True, cache=True, error_model='numpy')
def surface(nx, ny, nz, P):
    # temperature at a surface point (unit normal) — P[4] time, P[5] flash, P[6] grow
    tm = P[4]
    # slow rotation
    a = tm * 0.02; c = math.cos(a); s = math.sin(a)
    x = nx * c + nz * s; z = -nx * s + nz * c; y = ny
    # giant convection cells (a dozen across the disc), warped; bright rising plumes in their middles, dark lanes
    w = fbm(x * 1.2 + tm * 0.01, y * 1.2, z * 1.2, 4, 3.0) - 0.5
    d1, d2 = worley(x * 1.35 + w * 1.4, y * 1.35 + w * 1.4, z * 1.35 - w * 1.4 + tm * 0.004, 11.0)
    lane = min(1.0, (d2 - d1) * 1.7); lane = lane * lane * (3 - 2 * lane)
    plume = math.exp(-d1 * d1 * 5.0)
    # medium cells inside the giant ones (granules), their own dark lanes
    w2 = fbm(x * 3.0, y * 3.0 + 2.0, z * 3.0, 3, 13.0) - 0.5
    e1, e2 = worley(x * 4.2 + w2 * 2.5, y * 4.2 - w2 * 2.5, z * 4.2 + w2 * 2.0 + tm * 0.01, 17.0)
    lane2 = min(1.0, (e2 - e1) * 2.5); lane2 = lane2 * (2 - lane2)
    # turbulent filaments and fine texture
    q = fbm(x * 5.0 + w * 2.0, y * 5.0, z * 5.0 + tm * 0.02, 5, 21.0)
    rid = 1.0 - abs(2.0 * q - 1.0)
    f = fbm(x * 22.0, y * 22.0, z * 22.0 + tm * 0.03, 5, 31.0)
    # one or two huge hot spots (as seen by ALMA / VLTI)
    hot = max(0.0, fbm(x * 0.7 + 5.0, y * 0.7, z * 0.7, 2, 41.0) - 0.55) * 2.5
    T = 3450.0 * (0.70 + 0.21 * lane + 0.05 * lane2 + 0.18 * plume + 0.12 * (rid - 0.5) + 0.11 * (f - 0.5) + 0.11 * hot)
    return T


@njit(fastmath=True, cache=True, error_model='numpy')
def tfbm(x, y, z, o, s):
    # turbulence: sum of |noise| — flame-like, wispy
    n = 0.0; a = 0.5; t = 0.0
    for i in range(o):
        n += a * abs(2.0 * vn3(x, y, z, s + i * 7.0) - 1.0); t += a
        x = x * 2.13 + 1.3; y = y * 2.13 - 0.7; z = z * 2.13 + 0.2; a *= 0.55
    return n / t

@njit(fastmath=True, cache=True, error_model='numpy')
def surface_art(nx, ny, nz, P):
    tm = P[4]
    a = tm * 0.02; c = math.cos(a); s = math.sin(a)
    x = nx * c + nz * s; z = -nx * s + nz * c; y = ny
    w = fbm(x * 1.5, y * 1.5, z * 1.5 + tm * 0.01, 4, 3.0) - 0.5
    d1, d2 = worley(x * 1.35 + w * 1.4, y * 1.35 + w * 1.4, z * 1.35 - w * 1.4, 11.0)
    lane = min(1.0, (d2 - d1) * 1.7)
    # fiery mottling: warped turbulence at several scales
    wx = fbm(x * 4.0, y * 4.0, z * 4.0 + tm * 0.02, 3, 5.0) - 0.5
    t1 = tfbm(x * 7.0 + wx * 1.6, y * 7.0 - wx * 1.6, z * 7.0 + wx, 6, 23.0)
    t2 = tfbm(x * 26.0 + wx * 3.0, y * 26.0, z * 26.0 - wx * 3.0 + tm * 0.05, 4, 29.0)
    g1, g2 = worley(x * 38.0 + wx * 4.0, y * 38.0, z * 38.0, 37.0)
    gran = min(1.0, (g2 - g1) * 2.0)
    hot = max(0.0, fbm(x * 1.4 + 5.0, y * 1.4, z * 1.4, 3, 41.0) - 0.60) * 4.0
    blot = fbm(x * 2.3 + wx, y * 2.3, z * 2.3 - wx, 4, 47.0) - 0.5
    v = 0.16 + 0.26 * (1.0 - t1) + 0.14 * (1.0 - t2) + 0.035 * gran + 0.10 * lane + 0.42 * blot + 0.55 * hot * (0.4 + 0.9 * (1.0 - t2) ** 2)
    return min(1.15, max(0.0, v))

@njit(fastmath=True, cache=True, error_model='numpy')
def palette(v):
    # deep red -> red-orange -> orange -> yellow -> white-hot
    if v < 0.35:
        k = v / 0.35; return 0.20 + 0.70 * k, 0.015 + 0.13 * k, 0.0 + 0.015 * k
    if v < 0.6:
        k = (v - 0.35) / 0.25; return 0.90 + 0.10 * k, 0.145 + 0.25 * k, 0.015 + 0.04 * k
    if v < 0.82:
        k = (v - 0.6) / 0.22; return 1.0, 0.395 + 0.33 * k, 0.055 + 0.20 * k
    k = min(1.0, (v - 0.82) / 0.25); return 1.0, 0.725 + 0.25 * k, 0.255 + 0.62 * k


@njit(fastmath=True, cache=True, error_model='numpy')
def surface_mix(nx, ny, nz, P):
    # the real structure (a dozen giant convection cells with hot rising plumes and dark lanes, a couple of huge
    # hot spots) with a turbulent, detailed texture on top
    tm = P[4]
    a = tm * 0.02; c = math.cos(a); s = math.sin(a)
    x = nx * c + nz * s; z = -nx * s + nz * c; y = ny
    w = fbm(x * 1.2 + tm * 0.01, y * 1.2, z * 1.2, 4, 3.0) - 0.5
    d1, d2 = worley(x * 1.35 + w * 1.4, y * 1.35 + w * 1.4, z * 1.35 - w * 1.4 + tm * 0.004, 11.0)
    lane = min(1.0, (d2 - d1) * 1.9); lane = lane * lane * (3 - 2 * lane)
    plume = math.exp(-d1 * d1 * 5.0)
    wx = fbm(x * 4.0, y * 4.0, z * 4.0 + tm * 0.02, 3, 5.0) - 0.5
    t1 = tfbm(x * 6.0 + wx * 1.6, y * 6.0 - wx * 1.6, z * 6.0 + wx, 6, 23.0)
    t2 = tfbm(x * 20.0 + wx * 3.0, y * 20.0, z * 20.0 - wx * 3.0 + tm * 0.05, 4, 29.0)
    hot = max(0.0, fbm(x * 1.1 + 5.0, y * 1.1, z * 1.1, 3, 41.0) - 0.58) * 3.6
    v = 0.12 + 0.30 * lane + 0.20 * plume + 0.16 * (1.0 - t1) + 0.09 * (1.0 - t2) + 0.45 * hot * (0.5 + 0.7 * (1.0 - t2))
    return min(1.15, max(0.0, v))

@njit(fastmath=True, cache=True, error_model='numpy')
def palette2(v):
    # orange: deep red-orange lanes -> orange -> yellow -> white-hot (a 3 600 K star seen up close)
    if v < 0.35:
        k = v / 0.35; return 0.30 + 0.62 * k, 0.04 + 0.22 * k, 0.0 + 0.03 * k
    if v < 0.6:
        k = (v - 0.35) / 0.25; return 0.92 + 0.08 * k, 0.26 + 0.24 * k, 0.03 + 0.09 * k
    if v < 0.85:
        k = (v - 0.6) / 0.25; return 1.0, 0.50 + 0.28 * k, 0.12 + 0.26 * k
    k = min(1.0, (v - 0.85) / 0.22); return 1.0, 0.78 + 0.18 * k, 0.38 + 0.45 * k

@njit(parallel=True, fastmath=True, cache=True, error_model='numpy')
def render(cam, fw, rt, up, fov, W, H, ss, P, out, alpha):
    # P: [0] R, [1] brightness, [2] dust gain, [3] dust radius (in R), [4] time, [5] flash 0..1, [6] grow 0..,
    #    [7] background stars gain, [8] limb glow gain
    R0 = P[0]; flash = P[5]; grow = P[6]
    R = R0 * (1.0 + grow)
    f = (H / 2) / math.tan(fov / 2)
    st = 1
    for c in (37, 41, 43, 47, 53, 59, 61, 67):
        if H % c != 0:
            st = c; break
    for ii in prange(H):
        py_ = (ii * st) % H
        for px_ in range(W):
            ar = 0.0; ag = 0.0; ab = 0.0; aa = 0.0
            for sj in range(ss):
                for si in range(ss):
                    sx = (px_ + (si + 0.5) / ss - W / 2) / f; sy = -(py_ + (sj + 0.5) / ss - H / 2) / f
                    dx = fw[0] + rt[0] * sx + up[0] * sy; dy = fw[1] + rt[1] * sx + up[1] * sy; dz = fw[2] + rt[2] * sx + up[2] * sy
                    nl = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= nl; dy /= nl; dz /= nl
                    ox = cam[0]; oy = cam[1]; oz = cam[2]
                    b = ox * dx + oy * dy + oz * dz
                    c0 = ox * ox + oy * oy + oz * oz
                    tca = -b
                    d2 = c0 - b * b                              # squared impact parameter
                    imp = math.sqrt(max(d2, 0.0))
                    r = 0.0; g = 0.0; bl = 0.0; opa = 0.0
                    # ---- the photosphere
                    thit = 1e30
                    if tca > 0 and d2 < R * R:
                        thit = tca - math.sqrt(R * R - d2)
                        hx = ox + dx * thit; hy = oy + dy * thit; hz = oz + dz * thit
                        nx = hx / R; ny = hy / R; nz = hz / R
                        mu = max(0.0, -(nx * dx + ny * dy + nz * dz))
                        artq = P[10] > 0.5 and flash <= 0.0 and grow <= 0.0
                        T = 3600.0 if artq else surface(nx, ny, nz, P)
                        # relief: hot plumes bulge, lanes sink — shade by the slope of T toward a virtual light
                        ex_ = 0.012
                        tx_ = up[1] * nz - up[2] * ny; ty_ = up[2] * nx - up[0] * nz; tz_ = up[0] * ny - up[1] * nx
                        tl_ = math.sqrt(tx_ * tx_ + ty_ * ty_ + tz_ * tz_) + 1e-9; tx_ /= tl_; ty_ /= tl_; tz_ /= tl_
                        bx_ = ny * tz_ - nz * ty_; by_ = nz * tx_ - nx * tz_; bz_ = nx * ty_ - ny * tx_
                        ux_ = (-0.6 * tx_ + 0.8 * bx_); uy_ = (-0.6 * ty_ + 0.8 * by_); uz_ = (-0.6 * tz_ + 0.8 * bz_)
                        qx = nx + ux_ * ex_; qy = ny + uy_ * ex_; qz = nz + uz_ * ex_
                        ql = math.sqrt(qx * qx + qy * qy + qz * qz)
                        relief = 1.0
                        if not artq:
                            T2 = surface(qx / ql, qy / ql, qz / ql, P)
                            qx = nx + ux_ * 0.07; qy = ny + uy_ * 0.07; qz = nz + uz_ * 0.07
                            ql = math.sqrt(qx * qx + qy * qy + qz * qz)
                            T3 = surface(qx / ql, qy / ql, qz / ql, P)
                            relief = max(0.45, min(1.6, 1.0 + ((T2 - T) * 6.0 + (T3 - T) * 1.4) / 3450.0 * P[9]))
                        if grow > 0.0:
                            # ejecta: Rayleigh–Taylor fingers, hot, thinning as they expand
                            q = fbm(nx * 5.0 + grow, ny * 5.0, nz * 5.0 - grow, 4, 51.0)
                            T = T * (1.0 - min(1.0, grow * 3.0)) + (9000.0 + 9000.0 * q) * min(1.0, grow * 3.0)
                        T = T * (1.0 - flash) + (13000.0 + 6000.0 * fbm(nx * 4.0, ny * 4.0, nz * 4.0, 3, 61.0)) * flash
                        cr, cg, cb = bb(T)
                        artm = P[10] > 0.5 and flash <= 0.0 and grow <= 0.0
                        if artm and P[10] > 1.5:
                            va = surface_mix(nx, ny, nz, P)
                            qx = nx + ux_ * 0.009; qy = ny + uy_ * 0.009; qz = nz + uz_ * 0.009
                            ql = math.sqrt(qx * qx + qy * qy + qz * qz)
                            vb = surface_mix(qx / ql, qy / ql, qz / ql, P)
                            va2 = va * (1.0 + (vb - va) * 3.0)
                            va2 = va2 * (0.55 + 0.45 * mu ** 0.6)
                            cr, cg, cb = palette2(va2)
                        elif artm:
                            va = surface_art(nx, ny, nz, P)
                            qx = nx + ux_ * 0.009; qy = ny + uy_ * 0.009; qz = nz + uz_ * 0.009
                            ql = math.sqrt(qx * qx + qy * qy + qz * qz)
                            vb = surface_art(qx / ql, qy / ql, qz / ql, P)
                            va2 = va * (1.0 + (vb - va) * 3.5)
                            va2 = va2 * (0.80 + 0.20 * mu ** 0.5 + 0.38 * (1.0 - mu) ** 4)
                            cr, cg, cb = palette(va2)
                        # limb darkening (strong in red supergiants), redder toward the limb
                        ld = 0.06 + 0.94 * mu ** 1.1
                        I = P[1] * (T / 3600.0) ** 4 * ld * relief
                        if artm:
                            I = P[1] * (0.22 + 1.7 * va2 * va2) * (0.75 + 0.25 * relief)
                        rr = 1.0; gg = 0.42 + 0.58 * mu ** 0.8; bbb = 0.22 + 0.78 * mu ** 0.8
                        if flash > 0: gg = gg * (1 - flash) + flash; bbb = bbb * (1 - flash) + flash
                        if artm:
                            rr = 1.0; gg = 1.0; bbb = 1.0
                        r = cr * I * rr; g = cg * I * gg; bl = cb * I * bbb; opa = 1.0
                    # ---- the extended atmosphere (a soft reddish halo just outside the limb)
                    if tca > 0 or c0 < (2 * R) ** 2:
                        if thit > 1e29:
                            x_ = (imp - R) / R
                            if x_ > 0:
                                # plasma wisps that vary round the edge: a ragged, glowing limb
                                px0 = ox + dx * tca; py0 = oy + dy * tca; pz0 = oz + dz * tca
                                pl0 = math.sqrt(px0 * px0 + py0 * py0 + pz0 * pz0) + 1e-9
                                wq = fbm(px0 / pl0 * 6.0, py0 / pl0 * 6.0, pz0 / pl0 * 6.0 + P[4] * 0.01, 4, 91.0)
                                wq2 = fbm(px0 / pl0 * 18.0, py0 / pl0 * 18.0, pz0 / pl0 * 18.0, 3, 93.0)
                                reach = 0.03 + 0.10 * max(0.0, wq - 0.45) * 3.0 + 0.03 * wq2
                                wisp = math.exp(-x_ / reach) * (0.5 + 0.8 * max(0.0, wq2 - 0.4))
                                gl = P[8] * (math.exp(-x_ / 0.02) * 0.45 + wisp * 0.45 + math.exp(-x_ / 0.16) * 0.18 + math.exp(-x_ / 0.4) * 0.03)
                                if P[10] > 1.5:
                                    reach2 = 0.045 + 0.30 * max(0.0, wq - 0.48) ** 1.3 * 3.0 + 0.04 * wq2
                                    plumes = math.exp(-x_ / reach2) * (0.35 + 0.9 * max(0.0, wq2 - 0.35))
                                    gl = P[8] * (math.exp(-x_ / 0.025) * 0.55 + plumes * 0.55 + math.exp(-x_ / 0.18) * 0.20 + math.exp(-x_ / 0.5) * 0.05)
                                elif P[10] > 0.5:
                                    # angle round the limb in the image plane
                                    ang = math.atan2(sy, sx)
                                    fur = vn3(ang * 120.0, x_ * 6.0, P[4] * 0.3, 95.0) * 0.6 + vn3(ang * 300.0, x_ * 14.0, 0.0, 96.0) * 0.4
                                    flen = 0.014 + 0.05 * fur ** 3 + 0.13 * max(0.0, wq - 0.5) * 2.0
                                    tongue = math.exp(-x_ / flen) * (0.4 + 1.4 * fur ** 2)
                                    gl = gl * 0.6 + P[8] * tongue * 0.9
                                gl *= (1.0 + 6.0 * flash)
                                rr = 1.0; gg = 0.35 + 0.5 * flash; bbb = 0.12 + 0.8 * flash
                                if P[10] > 1.5 and flash <= 0.0:
                                    gg = 0.20 + 0.30 * min(1.0, gl / max(P[8], 1e-6)) ** 2; bbb = 0.02 + 0.12 * min(1.0, gl / max(P[8], 1e-6)) ** 3
                                elif P[10] > 0.5 and flash <= 0.0:
                                    gg = 0.22 + 0.5 * min(1.0, gl / max(P[8], 1e-6)) ** 2; bbb = 0.03 + 0.25 * min(1.0, gl / max(P[8], 1e-6)) ** 3
                                r += gl * rr * P[1]; g += gl * gg * P[1]; bl += gl * bbb * P[1]
                                opa = max(opa, min(1.0, gl))
                    # ---- dust: clumps between 1.3 R and P[3] R, lit by the star (in front of the disc too)
                    if P[2] > 0:
                        Rd = P[3] * R0
                        if d2 < Rd * Rd:
                            sq = math.sqrt(Rd * Rd - d2)
                            t0 = max(tca - sq, 0.0); t1 = min(tca + sq, thit)
                            if t1 > t0:
                                n = 48
                                dt = (t1 - t0) / n
                                tr = 1.0; sr = 0.0; sg = 0.0; sb = 0.0
                                for k in range(n):
                                    t = t0 + (k + h3(px_, py_, k, 3.0) * 0.9) * dt
                                    x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
                                    rr2 = math.sqrt(x * x + y * y + z * z) / R0
                                    if rr2 < 1.25: continue
                                    # clumpy dust: an fbm made sparse, more toward one side (the plume)
                                    q = fbm(x / R0 * 1.7, y / R0 * 1.7, z / R0 * 1.7 + P[4] * 0.003, 5, 71.0)
                                    plume = 0.6 + 0.4 * (x * 0.3 + y * 0.8 + z * 0.5) / (rr2 * R0)
                                    dens = max(0.0, q - 0.64) * 40.0 * plume * math.exp(-(rr2 - 1.25) / (P[3] * 0.35))
                                    if dens <= 0: continue
                                    # starlight scattered toward us: phase (forward), 1/r^2
                                    cth = -(x * dx + y * dy + z * dz) / (rr2 * R0)   # cos between radial out and toward camera
                                    ph = 0.25 + 1.2 * (1 - 0.36) / (1 + 0.36 - 1.2 * cth) ** 1.5
                                    lum = (1.0 + 40.0 * flash) / (rr2 * rr2)
                                    a = 1.0 - math.exp(-dens * dt / R0 * 3.0)
                                    cr_ = 1.0 * (1 - flash) + 0.9 * flash; cg_ = 0.42 * (1 - flash) + 0.92 * flash; cb_ = 0.22 * (1 - flash) + 1.0 * flash
                                    w_ = tr * a * lum * ph * P[2]
                                    sr += w_ * cr_; sg += w_ * cg_; sb += w_ * cb_
                                    tr *= 1.0 - a * 0.85
                                    if tr < 0.02: break
                                r = r * tr + sr * P[1]; g = g * tr + sg * P[1]; bl = bl * tr + sb * P[1]
                                opa = max(opa, 1.0 - tr)
                    # ---- the 2019 surface mass ejection: hot gas rising off the surface (P[11] phase 0..0.5),
                    #      cooling into a dark dust cloud in front of the southern part of the disc (0.4..1)
                    if P.shape[0] > 14 and P[11] > 0:
                        ph = P[11]
                        cr0 = R0 * (1.0 + 0.5 * ph)
                        Cx = P[12] * cr0; Cy = P[13] * cr0; Cz = P[14] * cr0
                        rb = R0 * (0.30 + 0.42 * ph)
                        fx = ox - Cx; fy = oy - Cy; fz = oz - Cz
                        b2 = fx * dx + fy * dy + fz * dz; c2 = fx * fx + fy * fy + fz * fz - rb * rb
                        disc = b2 * b2 - c2
                        if disc > 0:
                            sq = math.sqrt(disc); t0 = max(-b2 - sq, 0.0); t1 = min(-b2 + sq, thit)
                            if t1 > t0:
                                n = 40; dt = (t1 - t0) / n; tr = 1.0; er = 0.0; eg = 0.0; eb = 0.0
                                hotk = max(0.0, 1.0 - ph * 1.9)
                                dk = min(1.0, max(0.0, (ph - 0.30) / 0.5)); dk = dk * dk * (3 - 2 * dk)
                                for k in range(n):
                                    t = t0 + (k + h3(px_, py_, k, 7.0)) * dt
                                    x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
                                    q = ((x - Cx) ** 2 + (y - Cy) ** 2 + (z - Cz) ** 2) / (rb * rb)
                                    if q > 1.0: continue
                                    nn = fbm(x / R0 * 3.0 + ph * 0.7, y / R0 * 3.0, z / R0 * 3.0, 5, 101.0)
                                    dens = max(0.0, (1.0 - q) ** 1.3 * (nn - 0.33) * 3.2)
                                    if dens <= 0: continue
                                    a = 1.0 - math.exp(-dens * dt / R0 * (1.5 + 14.0 * dk))
                                    rr2 = math.sqrt(x * x + y * y + z * z) / R0
                                    lit = 0.35 / (rr2 * rr2)
                                    em = hotk * dens * 2.2 * dt / R0
                                    er += tr * (a * dk * lit * 0.60 + em * 1.00)
                                    eg += tr * (a * dk * lit * 0.34 + em * 0.62)
                                    eb += tr * (a * dk * lit * 0.18 + em * 0.28)
                                    tr *= 1.0 - a
                                    if tr < 0.02: break
                                r = r * tr + er * P[1]; g = g * tr + eg * P[1]; bl = bl * tr + eb * P[1]
                                opa = max(opa, 1.0 - tr)
                    # ---- background stars
                    if opa < 1.0 and P[7] > 0:
                        lon = math.atan2(dy, dx); lat = math.asin(max(-1.0, min(1.0, dz)))
                        cs = 0.6 * math.pi / 180 * (fov / 1.0)
                        ci = math.floor(lon / cs); cj = math.floor(lat / cs)
                        sr = 0.0; sg = 0.0; sb = 0.0
                        pix = 1.0 / f
                        for oj in range(-1, 2):
                            for oi in range(-1, 2):
                                i = ci + oi; j = cj + oj
                                if h3(i, j, 0, 41.0) < 0.35:
                                    sl = (i + h3(i, j, 0, 42.0)) * cs; sb_ = (j + h3(i, j, 0, 43.0)) * cs
                                    dl = (lon - sl) * math.cos(lat); db = lat - sb_
                                    q = (dl * dl + db * db) / (pix * pix * 0.6)
                                    if q < 9.0:
                                        m = (0.02 + h3(i, j, 0, 44.0)) ** -1.2 * 0.012
                                        k_ = m * math.exp(-q); tt = h3(i, j, 0, 45.0)
                                        sr += k_ * (0.8 + 0.4 * tt); sg += k_ * 0.9; sb += k_ * (1.2 - 0.4 * tt)
                        r += sr * P[7] * (1 - opa); g += sg * P[7] * (1 - opa); bl += sb * P[7] * (1 - opa)
                    ar += r; ag += g; ab += bl; aa += opa
            k = 1.0 / (ss * ss)
            out[py_, px_, 0] = ar * k; out[py_, px_, 1] = ag * k; out[py_, px_, 2] = ab * k
            alpha[py_, px_] = aa * k

@njit(parallel=True, fastmath=True, cache=True, error_model='numpy')
def ejecta(cam, fw, rt, up, fov, W, H, E, out):
    # the expanding supernova: an emitting, partly opaque volume out to E[0] (the shock), hot and bright inside,
    # cooler and redder at the edge, broken into Rayleigh–Taylor fingers and clumps (as in 3-D models and in
    # young remnants like Cas A). E: [0] outer radius, [1] brightness, [2] age phase (noise evolution),
    # [3] stars gain, [4] core flash, [5] shell thickness fraction
    Ro = E[0]
    f = (H / 2) / math.tan(fov / 2)
    st = 1
    for c in (37, 41, 43, 47, 53, 59, 61, 67):
        if H % c != 0:
            st = c; break
    for ii in prange(H):
        py_ = (ii * st) % H
        for px_ in range(W):
            sx = (px_ + 0.5 - W / 2) / f; sy = -(py_ + 0.5 - H / 2) / f
            dx = fw[0] + rt[0] * sx + up[0] * sy; dy = fw[1] + rt[1] * sx + up[1] * sy; dz = fw[2] + rt[2] * sx + up[2] * sy
            nl = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= nl; dy /= nl; dz /= nl
            ox = cam[0]; oy = cam[1]; oz = cam[2]
            b = ox * dx + oy * dy + oz * dz; c0 = ox * ox + oy * oy + oz * oz
            tca = -b; d2 = c0 - b * b
            r = 0.0; g = 0.0; bl = 0.0; tr = 1.0
            R2 = (Ro * 1.25) ** 2
            if tca > 0 and d2 < R2:
                sq = math.sqrt(R2 - d2)
                t0 = max(tca - sq, 0.0); t1 = tca + sq
                n = 72; dt = (t1 - t0) / n
                jit = h3(px_, py_, 0, 5.0)
                for k in range(n):
                    t = t0 + (k + jit) * dt
                    x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
                    rr = math.sqrt(x * x + y * y + z * z)
                    u = rr / Ro
                    if u > 1.25: continue
                    nx = x / (rr + 1e-9); ny = y / (rr + 1e-9); nz = z / (rr + 1e-9)
                    # fingers: noise on the direction (stretched radially), the edge pushed in and out
                    q = fbm(nx * 3.0 + E[2], ny * 3.0, nz * 3.0 - E[2] * 0.5, 4, 81.0)
                    q2 = fbm(nx * 9.0 + u * 2.0, ny * 9.0 - E[2], nz * 9.0 + u * 1.5, 3, 91.0)
                    edge = 0.82 + 0.30 * (q - 0.5) * 2.0
                    if u > edge + 0.06: continue
                    shell = math.exp(-((u - edge * 0.85) / (E[5] * edge)) ** 2)
                    fil = max(0.0, q2 - 0.42) * 4.0
                    dens = (0.10 + 2.2 * shell * (0.15 + fil * fil)) * (1.0 if u < edge else max(0.0, 1.0 - (u - edge) / 0.06))
                    # colour: blue-white hot inside, yellow, then orange-red at the shock front (cooling, H-alpha)
                    if u < 0.5:
                        k_ = u / 0.5; cr = 0.70 + 0.30 * k_; cg = 0.82 + 0.06 * k_; cb = 1.00 - 0.40 * k_
                    else:
                        k_ = min(1.0, (u - 0.5) / 0.5); cr = 1.0; cg = 0.88 - 0.58 * k_; cb = 0.60 - 0.48 * k_
                    em = E[1] * (0.35 * (1.0 - u) ** 2 * dens + 2.4 * shell * fil * fil * (0.6 + 0.4 * q))
                    a = 1.0 - math.exp(-dens * dt / Ro * 1.2)
                    r += tr * em * cr * dt / Ro; g += tr * em * cg * dt / Ro; bl += tr * em * cb * dt / Ro
                    tr *= 1.0 - a * 0.12
                    if tr < 0.02: break
            # the bright centre (the light of the explosion itself, softening as it expands)
            if E[4] > 0:
                imp = math.sqrt(max(d2, 0.0)) / Ro
                cf = E[4] * (math.exp(-imp * imp / 0.02) + 0.3 * math.exp(-imp / 0.25))
                r += cf * 0.85; g += cf * 0.92; bl += cf * 1.0
            # background stars
            if tr > 0.02 and E[3] > 0:
                lon = math.atan2(dy, dx); lat = math.asin(max(-1.0, min(1.0, dz)))
                cs = 0.6 * math.pi / 180 * fov
                ci = math.floor(lon / cs); cj = math.floor(lat / cs)
                pix = 1.0 / f
                for oj in range(-1, 2):
                    for oi in range(-1, 2):
                        i = ci + oi; j = cj + oj
                        if h3(i, j, 0, 41.0) < 0.35:
                            sl = (i + h3(i, j, 0, 42.0)) * cs; sb_ = (j + h3(i, j, 0, 43.0)) * cs
                            dl = (lon - sl) * math.cos(lat); db = lat - sb_
                            q = (dl * dl + db * db) / (pix * pix * 0.6)
                            if q < 9.0:
                                m = (0.02 + h3(i, j, 0, 44.0)) ** -1.2 * 0.012
                                k_ = m * math.exp(-q) * E[3] * tr; tt = h3(i, j, 0, 45.0)
                                r += k_ * (0.8 + 0.4 * tt); g += k_ * 0.9; bl += k_ * (1.2 - 0.4 * tt)
            out[py_, px_, 0] = r; out[py_, px_, 1] = g; out[py_, px_, 2] = bl

@njit(parallel=True, fastmath=True, cache=True, error_model='numpy')
def nebula(cam, fw, rt, up, fov, W, H, N, out):
    # a young supernova remnant (centuries old, like the Crab Nebula): a shell of thin glowing filaments (hydrogen
    # red, with orange and pink), a soft blue glow inside (synchrotron light powered by the pulsar). N: [0] shell
    # radius, [1] brightness, [2] noise phase, [3] stars gain
    Rs = N[0]
    f = (H / 2) / math.tan(fov / 2)
    st = 1
    for c in (37, 41, 43, 47, 53, 59, 61, 67):
        if H % c != 0:
            st = c; break
    for ii in prange(H):
        py_ = (ii * st) % H
        for px_ in range(W):
            sx = (px_ + 0.5 - W / 2) / f; sy = -(py_ + 0.5 - H / 2) / f
            dx = fw[0] + rt[0] * sx + up[0] * sy; dy = fw[1] + rt[1] * sx + up[1] * sy; dz = fw[2] + rt[2] * sx + up[2] * sy
            nl = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= nl; dy /= nl; dz /= nl
            ox = cam[0]; oy = cam[1]; oz = cam[2]
            b = ox * dx + oy * dy + oz * dz; c0 = ox * ox + oy * oy + oz * oz
            tca = -b; d2 = c0 - b * b
            r = 0.0; g = 0.0; bl = 0.0
            R2 = (Rs * 1.35) ** 2
            if tca > 0 and d2 < R2:
                sq = math.sqrt(R2 - d2); t0 = max(tca - sq, 0.0); t1 = tca + sq
                n = 80; dt = (t1 - t0) / n
                jit = h3(px_, py_, 1, 9.0)
                for k in range(n):
                    t = t0 + (k + jit) * dt
                    x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
                    rr = math.sqrt(x * x + y * y + z * z) / Rs
                    if rr > 1.35: continue
                    # filaments: ridged noise, sharpened; mostly in a thick shell
                    wq = fbm(x / Rs * 1.5, y / Rs * 1.5 + N[2], z / Rs * 1.5, 3, 117.0) - 0.5
                    q = fbm(x / Rs * 4.2 + wq * 1.2 + N[2], y / Rs * 4.2 - wq, z / Rs * 4.2 + wq, 5, 111.0)
                    rid = 1.0 - abs(2.0 * q - 1.0)
                    fil = rid ** 14
                    q2 = fbm(x / Rs * 6.0, y / Rs * 6.0 + N[2], z / Rs * 6.0, 3, 113.0)
                    shell = math.exp(-((rr - 0.88) / 0.20) ** 2)
                    e_f = fil * shell * (0.6 + 0.8 * q2) * 14.0
                    # colours: red H-alpha, some orange/pink
                    cr = 1.0; cg = 0.16 + 0.30 * q2; cb = 0.10 + 0.22 * (1.0 - q2)
                    # the inner blue synchrotron glow
                    e_s = math.exp(-rr * rr * 3.0) * 0.5 * (0.7 + 0.6 * q)
                    r += (e_f * cr + e_s * 0.35) * dt / Rs; g += (e_f * cg + e_s * 0.55) * dt / Rs; bl += (e_f * cb + e_s * 1.0) * dt / Rs
            r *= N[1]; g *= N[1]; bl *= N[1]
            if N[3] > 0:
                lon = math.atan2(dy, dx); lat = math.asin(max(-1.0, min(1.0, dz)))
                cs = 0.6 * math.pi / 180 * fov
                ci = math.floor(lon / cs); cj = math.floor(lat / cs)
                pix = 1.0 / f
                for oj in range(-1, 2):
                    for oi in range(-1, 2):
                        i = ci + oi; j = cj + oj
                        if h3(i, j, 0, 41.0) < 0.35:
                            sl = (i + h3(i, j, 0, 42.0)) * cs; sb_ = (j + h3(i, j, 0, 43.0)) * cs
                            dl = (lon - sl) * math.cos(lat); db = lat - sb_
                            q = (dl * dl + db * db) / (pix * pix * 0.6)
                            if q < 9.0:
                                m = (0.02 + h3(i, j, 0, 44.0)) ** -1.2 * 0.012
                                k_ = m * math.exp(-q) * N[3]; tt = h3(i, j, 0, 45.0)
                                r += k_ * (0.8 + 0.4 * tt); g += k_ * 0.9; bl += k_ * (1.2 - 0.4 * tt)
            out[py_, px_, 0] = r; out[py_, px_, 1] = g; out[py_, px_, 2] = bl

# «Бетельгейзе» — the ground scenes (numba, CPU ray tracing). Units: metres; x east, y north, z up.
#   A snowy clearing in a spruce forest at night or by day: a heightfield of snow (gentle drifts, wind ripples, glints),
#   a few near spruces as volumes (tiers of drooping branches, needle clumps, snow on the branches; soft lacy shadows
#   on the snow), the forest edge further off as a jagged 2.5-D curtain (two layers, haze), and the sky: a night sky
#   with airglow, the glow of a far town, the light of the supernova (or the Moon) scattered round it, the Milky Way
#   (ESO photo, equatorial map). Stars are added afterwards in screen space (frames.py), behind the returned
#   sky-visibility mask.
#   render(...) -> HDR float32 image (H, W, 3) and sky mask (H, W)
import math
import numpy as np
from numba import njit, prange


@njit(fastmath=True, inline='always', cache=True, error_model='numpy')
def hs(i, j, s):
    v = math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return v - math.floor(v)

@njit(fastmath=True, inline='always', cache=True, error_model='numpy')
def vn(x, y, s):
    i = math.floor(x); j = math.floor(y); fx = x - i; fy = y - j
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    return (hs(i, j, s) * (1 - fx) + hs(i + 1, j, s) * fx) * (1 - fy) + (hs(i, j + 1, s) * (1 - fx) + hs(i + 1, j + 1, s) * fx) * fy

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

@njit(fastmath=True, inline='always', cache=True, error_model='numpy')
def tex3(T, u, v):
    # bilinear, u wraps, v clamps (0..1)
    h, w = T.shape[0], T.shape[1]
    x = (u - math.floor(u)) * w - 0.5; y = min(max(v, 0.0), 1.0) * (h - 1)
    i = int(math.floor(x)); j = int(y); fx = x - i; fy = y - j
    i0 = i % w; i1 = (i + 1) % w; j1 = min(j + 1, h - 1)
    r = (T[j, i0, 0] * (1 - fx) + T[j, i1, 0] * fx) * (1 - fy) + (T[j1, i0, 0] * (1 - fx) + T[j1, i1, 0] * fx) * fy
    g = (T[j, i0, 1] * (1 - fx) + T[j, i1, 1] * fx) * (1 - fy) + (T[j1, i0, 1] * (1 - fx) + T[j1, i1, 1] * fx) * fy
    b = (T[j, i0, 2] * (1 - fx) + T[j, i1, 2] * fx) * (1 - fy) + (T[j1, i0, 2] * (1 - fx) + T[j1, i1, 2] * fx) * fy
    return r, g, b

# ---------------------------------------------------------------- snow

@njit(fastmath=True, cache=True, error_model='numpy')
def snow_h(x, y, P):
    # P[0..3]: tracks (a footpath) — x0, y0, direction angle, on/off
    h = 0.42 * (vn(x * 0.021, y * 0.021, 3.0) - 0.5) + 0.16 * (vn(x * 0.083, y * 0.083, 4.0) - 0.5)
    h += 0.05 * (vn(x * 0.31, y * 0.31, 5.0) - 0.5) + 0.22 * (vn(x * 0.13 + 0.3 * y * 0.13, y * 0.09, 15.0) - 0.5) ** 2 * 4.0
    # wind ripples (sastrugi): elongated, along x', modulated
    u = x * 0.94 + y * 0.34; v = -x * 0.34 + y * 0.94
    m = vn(x * 0.12, y * 0.12, 6.0)
    h += 0.006 * m * m * math.sin(v * 7.0 + 6.0 * vn(u * 0.35, v * 0.35, 7.0)) + 0.008 * (vn(x * 2.3, y * 2.3, 8.0) - 0.5)
    if P[3] > 0.5:
        # a trodden path: a shallow groove with footprints
        ca = math.cos(P[2]); sa = math.sin(P[2])
        dx = x - P[0]; dy = y - P[1]
        a = dx * ca + dy * sa; b = -dx * sa + dy * ca
        if a > 0.0:
            b -= 0.9 * math.sin(a * 0.06) + 0.4 * math.sin(a * 0.17 + 1.0)
            g = math.exp(-(b * b) / 0.09)
            # footprints: alternate left/right every 0.38 m
            k = math.floor(a / 0.38); fa = a / 0.38 - k
            side = 0.11 if (k % 2) == 0 else -0.11
            fb = (b - side) / 0.07; fl = (fa - 0.5) / 0.32
            fp = max(0.0, 1.0 - fb * fb - fl * fl); fp = fp * fp * (3.0 - 2.0 * fp)
            h -= 0.04 * g + 0.035 * fp * (0.6 + 0.4 * hs(k, 1.0, 9.0))
    return h

# ---------------------------------------------------------------- spruces
# T[i]: x, y, z0, height, base radius, seed

@njit(fastmath=True, cache=True, error_model='numpy')
def spruce_d(T, i, px, py, pz):
    # needle density (1/m) and snow (-1 trunk) at a point. A Norway spruce: whorls of branches (5–7, random angles),
    # rising near the top and drooping lower down, each carrying a hanging spray of twigs (ragged, with gaps),
    # snow lying on the upper side of the branches.
    tx = T[i, 0]; ty = T[i, 1]; tz = T[i, 2]; Ht = T[i, 3]; Rb = T[i, 4]; sd = T[i, 5]
    z = pz - tz
    if z < 0.0 or z > Ht + 0.2:
        return 0.0, 0.0
    dx = px - tx; dy = py - ty
    r = math.sqrt(dx * dx + dy * dy)
    h = z / Ht
    rt = 0.010 * Ht * (1.0 - h) + 0.025
    if r < rt and h < 0.985:
        return 80.0, -1.0
    if r > Rb * 1.1:
        return 0.0, 0.0
    phi = math.atan2(dy, dx)
    # branch geometry scales with the tree (a 2-m sapling has small, fine branches, not a blob)
    scl = min(1.0, Rb / 3.3) ** 0.8
    scl = max(scl, 0.22)
    sp = 0.022 * Ht + 0.16 if Ht > 6.0 else 0.10 + 0.030 * Ht
    kz = math.floor((Ht - z) / sp)
    best = 0.0; snow = 0.0
    for k in range(kz - 1, kz + 4):
        if k < 0: continue
        zk = Ht - (k + 0.25) * sp - 0.55 * sp * (hs(k, sd, 5.0) - 0.5)
        if zk < 0.04 * Ht: continue
        hk = zk / Ht
        Lb = Rb * (1.0 - hk) ** 0.9 * (0.70 + 0.5 * hs(k, sd, 6.0))
        if hk > 0.94: Lb *= 0.5
        if r > Lb * 1.08: continue
        u = r / max(Lb, 0.05)
        slope = 0.55 * hk - 0.22                 # ascending at the top, drooping below
        zb = zk + r * slope - 0.30 * Lb * u * u + 0.10 * scl * (vn(phi * 4.0 + k * 1.7, r * 1.5 / scl, sd + 2.0) - 0.5)
        dz = z - zb
        top = 0.12 * scl
        hang = (0.05 + 0.50 * u ** 1.1 * (1.0 - 0.6 * hk) * (0.6 + 0.8 * vn(phi * 6.0, k * 2.3, sd + 4.0))) * scl
        if dz > top or dz < -hang - 0.05 * scl: continue
        nb = 4.0 + math.floor(hs(k, sd, 7.0) * 4.0)
        a = (phi / (2 * math.pi) + 0.5) * nb + hs(k, sd, 8.0) * 7.0 + 0.25 * (vn(k * 3.1, u * 2.0, sd) - 0.5)
        fa = a - math.floor(a) - 0.5
        lat = abs(fa) * 2 * math.pi * r / nb
        w = (0.07 + 0.42 * u ** 0.8 * (0.8 + 0.4 * hs(math.floor(a), k + sd, 9.0))) * (0.45 + 0.55 * scl)
        if lat > w: continue
        # clumps of twigs (finer on small trees)
        fq = 1.0 / scl
        n = vn3(px * 4.5 * fq, py * 4.5 * fq, pz * 4.5 * fq, sd) * 0.5 + vn3(px * 13.0 * fq, py * 13.0 * fq, pz * 13.0 * fq, sd + 3.0) * 0.3 + vn3(px * 34.0 * fq, py * 34.0 * fq, pz * 34.0 * fq, sd + 5.0) * 0.2
        e = 1.0 - lat / w
        if dz > 0.0:
            vt = 1.0 - dz / top
        else:
            vt = 1.0 + dz / (hang + 0.05 * scl)
        d = e * vt * (n - 0.30) * 3.0
        if d > 0:
            dd = 20.0 / max(scl, 0.35) * min(1.0, d * 1.3)
            if dd > best:
                best = dd
                # snow on top of the branch (upper part of the spray), lumpy, more toward the middle
                sn = 0.0
                if dz > 0.035 * scl and u > 0.12 and slope < 0.3:
                    sn = (vn3(px * 6.0 * fq, py * 6.0 * fq, pz * 6.0 * fq, sd + 9.0) * 0.7 + vn3(px * 17.0 * fq, py * 17.0 * fq, pz * 17.0 * fq, sd + 10.0) * 0.3 - 0.50) * 3.5 * min(1.0, e * 2.0)
                snow = min(1.0, max(0.0, sn)) * T[i, 6]
    return best, snow

@njit(fastmath=True, inline='always', cache=True, error_model='numpy')
def cyl_hit(ox, oy, oz, dx, dy, dz, cx, cy, z0, z1, R):
    # ray vs vertical cylinder (x, y centre, z0..z1): t entry, t exit (or -1)
    fx = ox - cx; fy = oy - cy
    a = dx * dx + dy * dy
    b = fx * dx + fy * dy
    c = fx * fx + fy * fy - R * R
    t0 = -1e30; t1 = 1e30
    if a < 1e-12:
        if c > 0: return -1.0, -1.0
    else:
        disc = b * b - a * c
        if disc < 0: return -1.0, -1.0
        sq = math.sqrt(disc)
        t0 = (-b - sq) / a; t1 = (-b + sq) / a
    if abs(dz) > 1e-9:
        za = (z0 - oz) / dz; zb = (z1 - oz) / dz
        if za > zb: za, zb = zb, za
        t0 = max(t0, za); t1 = min(t1, zb)
    elif oz < z0 or oz > z1:
        return -1.0, -1.0
    if t1 < max(t0, 0.0): return -1.0, -1.0
    return max(t0, 0.0), t1

@njit(fastmath=True, cache=True, error_model='numpy')
def tree_trans(T, ox, oy, oz, dx, dy, dz, tmax, skip):
    # transmittance along a (light) ray through all trees
    tr = 1.0
    for i in range(T.shape[0]):
        if i == skip: continue
        t0, t1 = cyl_hit(ox, oy, oz, dx, dy, dz, T[i, 0], T[i, 1], T[i, 2], T[i, 2] + T[i, 3], T[i, 4] * 1.25)
        if t0 < 0 or t0 > tmax: continue
        t1 = min(t1, tmax)
        n = 14
        dt = (t1 - t0) / n
        od = 0.0
        for k in range(n):
            t = t0 + (k + 0.5) * dt
            d, s = spruce_d(T, i, ox + dx * t, oy + dy * t, oz + dz * t)
            od += d * dt
        tr *= math.exp(-od * 0.8)
        if tr < 0.01: return 0.0
    return tr

# ---------------------------------------------------------------- forest edge (2.5-D curtain)
# F: [dist0, dist amp, az0, az1, layer seed]; the curtain at radius D(az) around the origin

@njit(fastmath=True, cache=True, error_model='numpy')
def forest_top(s, seed):
    # the top of the treeline at arc position s (metres): jagged spruce tips every ~3.6 m
    k0 = math.floor(s / 4.6)
    best = 3.0 + 2.0 * vn(s * 0.05, 0.0, seed)          # undergrowth / lower canopy
    for k in range(k0 - 2, k0 + 3):
        c = (k + hs(k, seed, 1.0)) * 4.6
        Ht = 10.0 + 14.0 * hs(k, seed, 2.0) ** 1.5 + 7.0 * vn(k * 0.11, 1.0, seed)
        w = 2.4 + 2.2 * hs(k, seed, 3.0)
        d = abs(s - c)
        # a spruce silhouette: narrow spire, tiers that jut out
        zt = Ht * (1.0 - d / w)
        if zt > 0:
            jag = 0.85 + 0.25 * math.sin((Ht - zt) * 3.0 + hs(k, seed, 4.0) * 6.0) + 0.25 * (vn(s * 2.0, zt * 1.2, seed) - 0.5)
            zt = Ht - (Ht - zt) / max(0.4, jag)
            zt = min(zt, Ht)
            if zt > best: best = zt
    return best

# ---------------------------------------------------------------- sky

@njit(fastmath=True, cache=True, error_model='numpy')
def sky_rad(dx, dy, dz, S, MW, M):
    # S: [Lx, Ly, Lz, light intensity, day (0/1), sun x, y, z, mw gain, lp az, lp gain, moon/sn scatter gain]
    alt = max(dz, -0.02)
    r = 0.0; g = 0.0; b = 0.0
    if S[4] > 0.5:
        # a clear winter day: Rayleigh-blue, paler toward the horizon, brighter toward the Sun
        sx = S[5]; sy = S[6]; sz = S[7]
        c = dx * sx + dy * sy + dz * sz
        hz = math.exp(-max(alt, 0.0) / 0.12)
        r = 0.20 + 0.42 * hz; g = 0.36 + 0.42 * hz; b = 0.78 + 0.25 * hz
        mie = 0.15 * (1 - 0.8 * 0.8) / (1 + 0.64 - 1.6 * c) ** 1.5
        r += mie * 1.0; g += mie * 0.95; b += mie * 0.85
        k = 1.0 + 0.5 * c * c
        return r * k * 1.3, g * k * 1.3, b * k * 1.3
    # night: a dark sky, airglow and the town glow near the horizon
    hz = math.exp(-alt / 0.10)
    bg = S[12]
    r = (0.0030 + 0.010 * hz) * bg; g = (0.0042 + 0.012 * hz) * bg; b = (0.0080 + 0.013 * hz) * bg
    az = math.atan2(dx, dy)
    da = az - S[9]
    da = (da + math.pi) % (2 * math.pi) - math.pi
    lp = S[10] * bg * math.exp(-alt / 0.07) * math.exp(-da * da / 0.5)
    r += lp * 1.0; g += lp * 0.55; b += lp * 0.28
    # light of the supernova / Moon scattered in the air: Rayleigh (blue, broad) and a Mie aureole
    Lx = S[0]; Ly = S[1]; Lz = S[2]; I = S[11]
    if I > 0:
        c = dx * Lx + dy * Ly + dz * Lz
        am = 1.0 / (max(alt, 0.0) + 0.12)                # more air toward the horizon
        ray = (1 + c * c) * 0.010 * min(am, 6.0)
        mie = 0.0012 * (1 - 0.8 * 0.8) / (1 + 0.64 - 1.6 * c) ** 1.5 * min(am, 4.0) * 0.5
        r += I * (ray * 0.38 + mie * 1.0); g += I * (ray * 0.62 + mie * 1.0); b += I * (ray * 1.0 + mie * 1.0)
    # the Milky Way (equatorial map): ENU -> equatorial with M (rows: ENU basis in equatorial coords)
    if S[8] > 0:
        ex = M[0, 0] * dx + M[1, 0] * dy + M[2, 0] * dz
        ey = M[0, 1] * dx + M[1, 1] * dy + M[2, 1] * dz
        ez = M[0, 2] * dx + M[1, 2] * dy + M[2, 2] * dz
        ra = math.atan2(ey, ex); de = math.asin(max(-1.0, min(1.0, ez)))
        mr, mg, mb = tex3(MW, ra / (2 * math.pi), 0.5 - de / math.pi)
        ext = math.exp(-0.25 / (max(alt, 0.0) + 0.08))
        r += mr * S[8] * ext; g += mg * S[8] * ext; b += mb * S[8] * ext
    return r, g, b

# ---------------------------------------------------------------- the frame

@njit(parallel=True, fastmath=True, cache=True, error_model='numpy')
def render(cam, fw, rt, up, fov, W, H, ss, T, FP, S, LC, AMB, MW, M, P, tm, out, mask, depth):
    # LC: light colour × intensity on a surface facing it; AMB: sky ambient colour
    f = (H / 2) / math.tan(fov / 2)
    Lx = S[0]; Ly = S[1]; Lz = S[2]
    st = 1
    for c in (37, 41, 43, 47, 53, 59, 61, 67):
        if H % c != 0:
            st = c; break
    for ii in prange(H):
        py_ = (ii * st) % H
        for px_ in range(W):
            ar = 0.0; ag = 0.0; ab = 0.0; am = 0.0; dmin = 1e9
            for sj in range(ss):
                for si in range(ss):
                    jx = (si + 0.5) / ss - 0.5; jy = (sj + 0.5) / ss - 0.5
                    sx = (px_ + 0.5 + jx - W / 2) / f; sy = -(py_ + 0.5 + jy - H / 2) / f
                    dx = fw[0] + rt[0] * sx + up[0] * sy
                    dy = fw[1] + rt[1] * sx + up[1] * sy
                    dz = fw[2] + rt[2] * sx + up[2] * sy
                    nl = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= nl; dy /= nl; dz /= nl
                    ox = cam[0]; oy = cam[1]; oz = cam[2]
                    # ---- background: ground, forest curtain or sky
                    tg = 1e9
                    if dz < 0.02:
                        # heightfield march
                        t = 0.0
                        if oz > 0.6 and dz < 0:
                            t = (oz - 0.6) / (-dz)
                        hit = False
                        tp = t
                        for k in range(160):
                            x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
                            hh = snow_h(x, y, P)
                            if z < hh:
                                # refine
                                a = tp; bb = t
                                for _ in range(6):
                                    mm = 0.5 * (a + bb)
                                    if oz + dz * mm < snow_h(ox + dx * mm, oy + dy * mm, P): bb = mm
                                    else: a = mm
                                tg = 0.5 * (a + bb); hit = True
                                break
                            tp = t
                            t += max(0.03, (z - hh) * 0.6, t * 0.012)
                            if t > 900.0: break
                        if not hit: tg = 1e9
                    # forest curtain: two layers
                    tf = 1e9; fcol = 0
                    hd = math.sqrt(dx * dx + dy * dy)
                    if hd > 1e-4:
                        az = math.atan2(dx, dy)
                        for layer in range(2):
                            D = FP[layer, 0] + FP[layer, 1] * (vn(az * 3.0, 0.0, FP[layer, 4]) - 0.5)
                            # distance from the camera to the curtain along the horizontal direction (camera near origin)
                            t = D / hd
                            zz = oz + dz * t
                            s = az * D
                            top = forest_top(s, FP[layer, 4]) - 0.3
                            if zz < top and t < tf:
                                tf = t; fcol = layer + 1
                                break
                    tb = min(tg, tf)
                    cr = 0.0; cg = 0.0; cb = 0.0; skyv = 0.0
                    if tg < tf and tg < 1e8:
                        x = ox + dx * tg; y = oy + dy * tg; z = oz + dz * tg
                        e = 0.01 + tg * 0.0008
                        hx = (snow_h(x + e, y, P) - snow_h(x - e, y, P)) / (2 * e)
                        hy = (snow_h(x, y + e, P) - snow_h(x, y - e, P)) / (2 * e)
                        nx = -hx; ny = -hy; nz = 1.0; nn = math.sqrt(nx * nx + ny * ny + 1); nx /= nn; ny /= nn; nz /= nn
                        ndl = nx * Lx + ny * Ly + nz * Lz
                        sh = 0.0
                        if ndl > 0:
                            sh = tree_trans(T, x, y, z + 0.02, Lx, Ly, Lz, 200.0, -1)
                        alb = 0.88
                        # snow: diffuse (a little wrapped: subsurface), glints from ice facets
                        dif = max(0.0, ndl * 0.9 + 0.1) * sh
                        cr = alb * (LC[0] * dif + AMB[0] * (0.55 + 0.45 * nz))
                        cg = alb * (LC[1] * dif + AMB[1] * (0.55 + 0.45 * nz))
                        cb = alb * (LC[2] * dif + AMB[2] * (0.55 + 0.45 * nz)) * 1.04
                        # blue in the shade (subsurface scattering through snow)
                        shd = 1.0 - sh
                        cr *= 1.0 - 0.10 * shd; cb *= 1.0 + 0.10 * shd
                        if sh > 0.2 and tg < 40.0:
                            gx = math.floor(x * 70.0); gy = math.floor(y * 70.0)
                            if hs(gx, gy, 11.0 + tm * 0.0) > 0.985:
                                # a facet: random normal near up; mirror toward the camera?
                                fnx = (hs(gx, gy, 12.0) - 0.5) * 0.9; fny = (hs(gx, gy, 13.0) - 0.5) * 0.9; fnz = 1.0
                                fl = math.sqrt(fnx * fnx + fny * fny + 1); fnx /= fl; fny /= fl; fnz /= fl
                                hx_ = Lx - dx; hy_ = Ly - dy; hz_ = Lz - dz; hl = math.sqrt(hx_ * hx_ + hy_ * hy_ + hz_ * hz_)
                                cs = (hx_ * fnx + hy_ * fny + hz_ * fnz) / hl
                                if cs > 0.985:
                                    gl = (cs - 0.985) / 0.015 * 14.0 * sh / (1.0 + tg * 0.15)
                                    cr += LC[0] * gl; cg += LC[1] * gl; cb += LC[2] * gl
                    elif tf < 1e8:
                        # forest wall: dark needles, a little snow, rim of light on the side facing the light
                        x = ox + dx * tf; y = oy + dy * tf; z = oz + dz * tf
                        n = vn(x * 0.7 + y * 0.7, z * 0.9, 21.0)
                        snw = 1.0 if vn(x * 4.1 + y * 4.1, z * 5.3, 22.0) * 0.7 + vn(x * 11.0 + y * 11.0, z * 13.0, 23.0) * 0.3 > 0.76 else 0.0
                        alb = 0.035 + 0.02 * n
                        rr = alb * 0.55; gg = alb * 0.75; bbv = alb * 0.55
                        if snw > 0: rr = 0.35; gg = 0.37; bbv = 0.40
                        lit = 0.25 * max(0.0, Lz) + 0.15
                        cr = rr * (LC[0] * lit + AMB[0] * 0.5); cg = gg * (LC[1] * lit + AMB[1] * 0.5); cb = bbv * (LC[2] * lit + AMB[2] * 0.5)
                        # aerial haze toward the horizon sky
                        hr, hg, hb = sky_rad(dx, dy, 0.0, S, MW, M)
                        hzk = 1.0 - math.exp(-tf / (2600.0 if S[4] < 0.5 else 1400.0)) + (0.12 if fcol == 2 else 0.0)
                        cr = cr * (1 - hzk) + hr * hzk; cg = cg * (1 - hzk) + hg * hzk; cb = cb * (1 - hzk) + hb * hzk
                    else:
                        cr, cg, cb = sky_rad(dx, dy, dz, S, MW, M)
                        skyv = 1.0
                    # ---- near spruces in front of the background: front-to-back volume march
                    trn = 1.0
                    # gather hits (up to 16)
                    tin = np.empty(16); tout = np.empty(16); idx = np.empty(16, np.int64); nh = 0
                    for i in range(T.shape[0]):
                        t0, t1 = cyl_hit(ox, oy, oz, dx, dy, dz, T[i, 0], T[i, 1], T[i, 2], T[i, 2] + T[i, 3], T[i, 4] * 1.25)
                        if t0 >= 0 and t0 < tb and nh < 16:
                            # insertion sort by entry
                            j = nh
                            while j > 0 and tin[j - 1] > t0:
                                tin[j] = tin[j - 1]; tout[j] = tout[j - 1]; idx[j] = idx[j - 1]; j -= 1
                            tin[j] = t0; tout[j] = min(t1, tb); idx[j] = i; nh += 1
                    vr = 0.0; vg = 0.0; vb = 0.0
                    for hidx in range(nh):
                        i = idx[hidx]
                        t0 = tin[hidx]; t1 = tout[hidx]
                        L = t1 - t0
                        n = int(min(90.0, max(12.0, L / 0.035)))
                        dt = L / n
                        jit = hs(px_ * 1.0 + si, py_ * 1.0 + sj, 31.0)
                        for k in range(n):
                            t = t0 + (k + jit) * dt
                            x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
                            d, snf = spruce_d(T, i, x, y, z)
                            if d <= 0: continue
                            a = 1.0 - math.exp(-d * dt)
                            # light reaching this point: through this tree (short march) and others
                            tl = 1.0
                            if Lz > -0.2:
                                od = 0.0
                                for q in range(7):
                                    s = 0.08 + q * q * 0.06
                                    dd, _s = spruce_d(T, i, x + Lx * s, y + Ly * s, z + Lz * s)
                                    od += dd * (0.06 * (2 * q + 1))
                                tl = math.exp(-od * 0.9)
                                if trn > 0.3: tl *= tree_trans(T, x, y, z, Lx, Ly, Lz, 100.0, i)
                            hgt = (z - T[i, 2]) / T[i, 3]
                            ao = 0.35 + 0.65 * min(1.0, hgt + 0.2)
                            if snf < 0:
                                # trunk
                                ar_ = 0.06; ag_ = 0.045; ab_ = 0.035; ph = 0.6
                            elif snf > 0:
                                ar_ = 0.85; ag_ = 0.87; ab_ = 0.92; ph = max(0.0, Lz) * 1.2 + 0.1
                            else:
                                ar_ = 0.028; ag_ = 0.045; ab_ = 0.030; ph = 0.8
                            cr_ = ar_ * (LC[0] * tl * ph + AMB[0] * ao * (0.9 if snf > 0 else 0.5))
                            cg_ = ag_ * (LC[1] * tl * ph + AMB[1] * ao * (0.9 if snf > 0 else 0.5))
                            cb_ = ab_ * (LC[2] * tl * ph + AMB[2] * ao * (0.9 if snf > 0 else 0.5))
                            vr += trn * a * cr_; vg += trn * a * cg_; vb += trn * a * cb_
                            trn *= 1.0 - a
                            if trn < 0.004: break
                        if trn < 0.004: break
                    cr = vr + trn * cr; cg = vg + trn * cg; cb = vb + trn * cb
                    ar += cr; ag += cg; ab += cb; am += skyv * trn
                    dmin = min(dmin, tb if trn > 0.5 else tin[0] if nh > 0 else tb)
            k = 1.0 / (ss * ss)
            out[py_, px_, 0] = ar * k; out[py_, px_, 1] = ag * k; out[py_, px_, 2] = ab * k
            mask[py_, px_] = am * k
            depth[py_, px_] = dmin

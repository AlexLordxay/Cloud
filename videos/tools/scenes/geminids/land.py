# «Гемініди» — the ground: a Chornohora cirque lake at night (numba ray-marching). Units: metres; x east, y north, z up.
#   A frozen mountain lake in front (black ice with snow drifts, cracks; it mirrors the sky), a snowy shore with rocks,
#   a small wooden hut (колиба) on the right shore with a warm window, and ridge after ridge of snowy mountains behind,
#   dark spruce forest on their lower slopes (as texture), haze between the ridges.
# Light passes (linear, mixed per frame): A — the night sky's ambient light (+ starlight), C — the Moon (unit),
# Wn — the hut's window light (unit). Also: sky mask, lake mask (where the ice mirrors), depth.
#   python3 land.py <name> <W> <H> <ss>      -> work/geminids/plate_<name>.npz
import math, os, sys, time
import numpy as np
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'geminids'); os.makedirs(WK, exist_ok=True)

@njit(fastmath=True, inline='always', cache=True)
def hs(i, j, s):
    v = math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return v - math.floor(v)

@njit(fastmath=True, inline='always', cache=True)
def vn(x, y, s):
    i = math.floor(x); j = math.floor(y); fx = x - i; fy = y - j
    ux = fx * fx * (3 - 2 * fx); uy = fy * fy * (3 - 2 * fy)
    return (hs(i, j, s) * (1 - ux) + hs(i + 1, j, s) * ux) * (1 - uy) + (hs(i, j + 1, s) * (1 - ux) + hs(i + 1, j + 1, s) * ux) * uy

@njit(fastmath=True, inline='always', cache=True)
def ridged(x, y, octs, s):
    v = 0.0; a = 0.5; w = 1.0; tot = 0.0
    for o in range(octs):
        n = 1.0 - abs(vn(x, y, s + o) * 2 - 1)
        n = n * n * w
        w = min(1.0, n * 1.6)
        v += n * a; tot += a
        x, y = x * 2.03 + 0.31 * y, y * 2.03 - 0.31 * x
        a *= 0.5
    return v / tot

@njit(fastmath=True, inline='always', cache=True)
def fbm(x, y, octs, s):
    v = 0.0; a = 0.5; tot = 0.0
    for o in range(octs):
        v += vn(x, y, s + o) * a; tot += a
        x, y = x * 2.07 + 0.2 * y, y * 2.07 - 0.2 * x
        a *= 0.5
    return v / tot

# Chornohora (the Ukrainian Carpathians) around a frozen cirque lake, like Nesamovyte under Turkul: no Alpine spikes —
# broad rounded massifs (polonynas under snow) with a steeper rocky cirque wall facing the lake, a twin-topped
# Turkul-like dome behind the lake (NE), a Tomnatyk-like peak to the east, the main ridge far behind, a long ridge in
# the south-west (the Moon sets behind it). Heights in metres above the lake (the lake itself ~1750 m a.s.l.).
@njit(fastmath=True, inline='always', cache=True)
def dome(x, y, cx, cy, H, su, sv_near, sv_far, ang, nx_, ny_):
    """a rounded massif: elliptical, long axis at angle ang; steeper on the side facing (nx_, ny_)"""
    dx = x - cx; dy = y - cy
    ca = math.cos(ang); sa = math.sin(ang)
    u = dx * ca + dy * sa; v = -dx * sa + dy * ca
    side = dx * nx_ + dy * ny_
    wn = 0.5 + 0.5 * math.tanh(side / 300.0)          # a smooth change of steepness (no cliff along the switch)
    sv = sv_far + (sv_near - sv_far) * wn
    r2 = (u / su) ** 2 + (v / sv) ** 2
    return H * math.exp(-r2)

@njit(fastmath=True, inline='always', cache=True)
def ridge_line(x, y, nx_, ny_, d0, H, W, along, s):
    """a long ridge: the line at distance d0 along normal (nx_, ny_); its crest height varies along it"""
    dp = x * nx_ + y * ny_ - d0
    al = -x * ny_ + y * nx_
    crest = H * (0.62 + 0.55 * fbm(al / along + 3.0, 0.5 + s, 3, 90 + s))
    return crest * math.exp(-(dp / W) ** 2)

@njit(fastmath=True, inline='always', cache=True)
def height(x, y, detail):
    d = math.sqrt(x * x + y * y)
    h = 0.0
    # Turkul-like: a broad massif NE behind the lake, twin-topped, its steep cirque side towards us (south-west)
    h = max(h, dome(x, y, 1100.0, 470.0, 430.0, 820.0, 300.0, 1000.0, -0.62, -0.72, -0.69))
    h = max(h, dome(x, y, 820.0, 980.0, 330.0, 560.0, 280.0, 700.0, -0.4, -0.66, -0.75))
    # Tomnatyk-like: higher, to the east, a narrower top
    h = max(h, dome(x, y, 2150.0, 190.0, 500.0, 620.0, 420.0, 700.0, 0.5, -0.99, -0.09))
    # a peak on the south-west ridge: the Moon sinks behind its left shoulder
    h = max(h, dome(x, y, -2858.0, -1650.0, 560.0, 700.0, 880.0, 800.0, 0.5, 0.87, 0.50))
    # the main Chornohora ridge far behind (NE–E–SE, ~5 km), rounded, summits and saddles along it
    h = max(h, ridge_line(x, y, 0.80, 0.60, 5000.0, 600.0, 1500.0, 2600.0, 1))
    # the south-east (beyond Tomnatyk) and the long ridge in the south-west (~3.5 km; the Moon sets behind it)
    h = max(h, ridge_line(x, y, 0.45, -0.89, 3200.0, 430.0, 1100.0, 1900.0, 4))
    h = max(h, ridge_line(x, y, -0.755, -0.656, 3500.0, 470.0, 900.0, 1500.0, 2))
    h = max(h, ridge_line(x, y, -0.60, 0.80, 3000.0, 300.0, 900.0, 1800.0, 3))
    # the cirque: a hollow scooped out of the near flank (its headwall steep, the lake below it)
    cb = math.exp(-(((x - 700.0) * 0.8 + (y - 380.0) * 0.6) / 380.0) ** 2 - ((-(x - 700.0) * 0.6 + (y - 380.0) * 0.8) / 480.0) ** 2)
    h -= 160.0 * cb * min(1.0, max(0.0, h / 160.0))
    # rolling ground (the polonyna under snow): gentle near the lake, larger far away; never below the lake
    roll = fbm(x / 650.0, y / 650.0, 2 + detail, 3)
    h += roll * (14.0 + 50.0 * min(1.0, max(0.0, (d - 900.0) / 2500.0)))
    if detail > 1:
        # glacial benches on the slopes and stone tors on the upper ones (Turkul's outcrops)
        st = ridged(x / 260.0 + 1.3, y / 260.0, 2 + detail // 2, 17)
        h += 12.0 * st * min(1.0, h / 140.0)
        if h > 240.0:
            tor = ridged(x / 120.0 + 5.0, y / 120.0, 3, 47)
            h += 26.0 * max(0.0, tor - 0.55) * min(1.0, (h - 240.0) / 90.0)
    # the lake: a basin centred 300 m ahead (north-east), ~840 x 340 m
    lx = x - 230.0; ly = y - 200.0
    lu = lx * 0.766 + ly * 0.643; lv = lx * 0.643 - ly * 0.766       # along / across the lake (its axis to the NE)
    lr = math.sqrt((lu / 420.0) ** 2 + (lv / 170.0) ** 2) * 330.0
    h -= 26.0 * max(0.0, 1.0 - (lr / 330.0) ** 2)
    h += 3.0 + 4.0 * fbm(x / 45.0, y / 45.0, 2, 7)
    # small detail
    if detail > 2:
        h += (fbm(x / 13.0, y / 13.0, 3, 21) - 0.5) * 2.2 * max(0.2, min(1.0, 600.0 / (d + 1.0)))
        # boulders on the near shore, snow-capped
        if lr > 345.0 and d < 260.0:
            rk = vn(x / 2.6, y / 2.6, 81)
            h += max(0.0, rk - 0.68) * 7.0 * max(0.0, 1.0 - d / 260.0)
    return h

# the hut (колиба): ~70 m away to the south-west, seen three-quarters; a log house 7 x 5 m, 3 m walls with the log
# ends crossing at the corners, a steep gable roof under thick snow, a stone chimney, a warm window and a door
HUTX, HUTY, HUTA = -76.5, -79.2, 2.85
@njit(fastmath=True, inline='always', cache=True)
def hut(px, py, pz, gz):
    c = math.cos(HUTA); s = math.sin(HUTA)
    x = (px - HUTX) * c + (py - HUTY) * s; y = -(px - HUTX) * s + (py - HUTY) * c; z = pz - gz
    # walls: rounded logs (32 cm), grooves between the courses
    zl = max(0.0, z) / 0.32; f = zl - math.floor(zl)
    qx = abs(x) - 3.5; qy = abs(y) - 2.5; qz = abs(z - 1.5) - 1.5
    wall = math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2) + min(max(qx, max(qy, qz)), 0.0)
    wall += 0.045 * (1.0 - math.sin(math.pi * f))
    # the log ends crossing at the four corners (alternating courses)
    if z > 0 and z < 3.0 and abs(abs(x) - 3.5) < 0.6 and abs(abs(y) - 2.5) < 0.6:
        n = math.floor(zl); zc = (n + 0.5) * 0.32
        ax_ = abs(x) - 3.5; ay_ = abs(y) - 2.5
        if n % 2 == 0:
            e = math.sqrt(ay_ * ay_ + (z - zc) ** 2) - 0.16
            e = max(e, max(ax_ - 0.38, -ax_ - 0.2))
        else:
            e = math.sqrt(ax_ * ax_ + (z - zc) ** 2) - 0.16
            e = max(e, max(ay_ - 0.38, -ay_ - 0.2))
        wall = min(wall, e)
    # roof: a steep prism, ridge along x at z = 5.6, eaves out to |y| 3.3, gables out to |x| 4.1; a thick rounded
    # snow layer on top
    roof = max(abs(x) - 4.1, max((abs(y) * 0.70 + (z - 5.6) * 0.72), max(2.7 - z, abs(y) - 3.35)))
    roof = max(roof, -(abs(y) * 0.70 + (z - 5.25) * 0.72))
    snow = max(abs(x) - 4.15, max((abs(y) * 0.70 + (z - 5.85) * 0.72), max(abs(y) - 3.42, -(abs(y) * 0.70 + (z - 5.55) * 0.72)))) - 0.05
    d = wall; m = 0
    if roof < d: d = roof; m = 1
    if snow < d: d = snow; m = 2
    # the chimney (stone), with a snow cap
    ch = max(max(abs(x - 1.8) - 0.38, abs(y - 0.9) - 0.38), max(3.5 - z, z - 6.5))
    if ch < d: d = ch; m = 3
    return d, m, x, y, z

@njit(fastmath=True, cache=True)
def ground_z(x, y):
    return height(x, y, 4)

@njit(fastmath=True, cache=True)
def trace(ox, oy, oz, dx, dy, dz, tmax, HG):
    """march the heightfield; returns t (or -1), kind: 0 ground, 1 lake, 2 hut wall, 3 hut roof"""
    t = 0.5
    lake_z = 0.0
    # the lake plane
    tl = -1.0
    if dz < 0:
        tl = (lake_z - oz) / dz
    for it in range(3000):
        px = ox + dx * t; py = oy + dy * t; pz = oz + dz * t
        det = 4 if t < 1500.0 else 2
        h = height(px, py, det)
        # the hut (only near it)
        if abs(px - HUTX) < 12 and abs(py - HUTY) < 12:
            gz = HG
            dh, mh, _, _, _ = hut(px, py, pz, gz)
            if dh < 0.02:
                return t, 2 + mh
            stp = min(dh, max(0.05, (pz - h) * 0.4))
            t += max(stp, 0.02)
            continue
        if pz < h:
            # refine
            a = t - max(0.5, t * 0.004) * 2.0; b = t
            for k in range(8):
                mmid = 0.5 * (a + b)
                qx = ox + dx * mmid; qy = oy + dy * mmid; qz = oz + dz * mmid
                if qz < height(qx, qy, det): b = mmid
                else: a = mmid
            t = b
            if tl > 0 and tl < t and lake_z > height(ox + dx * tl, oy + dy * tl, det):
                return tl, 1
            return t, 0
        if tl > 0 and t > tl and lake_z > height(ox + dx * tl, oy + dy * tl, det):
            return tl, 1
        # small steps close to the surface (grazing rays over a crest must not jump it: no stripes on the skyline)
        t += max(0.25 + t * 0.0004, (pz - h) * 0.35)
        if t > tmax:
            return -1.0, -1
    return -1.0, -1

@njit(fastmath=True, inline='always', cache=True)
def normal(x, y, e):
    hx = height(x + e, y, 4) - height(x - e, y, 4)
    hy = height(x, y + e, 4) - height(x, y - e, 4)
    nx = -hx; ny = -hy; nz = 2 * e
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    return nx / n, ny / n, nz / n

@njit(fastmath=True, inline='always', cache=True)
def shadow(px, py, pz, lx, ly, lz, HG):
    t = 1.0
    for it in range(160):
        qx = px + lx * t; qy = py + ly * t; qz = pz + lz * t
        if qz < height(qx, qy, 2) - 0.5:
            return 0.0
        if abs(qx - HUTX) < 8 and abs(qy - HUTY) < 8:
            dh, mh, _, _, _ = hut(qx, qy, qz, HG)
            if dh < 0.05: return 0.0
        t += max(1.0, t * 0.03)
        if t > 20000 or qz > 3500: break
    return 1.0

@njit(fastmath=True, cache=True)
def shade(px, py, pz, nx, ny, nz, ar, ag, ab, fog, moon, HG, kind, res):
    """night ambient (A), moonlight (C, unit) and the hut window's light (W, unit) for a surface point"""
    amb = 0.55 + 0.45 * nz
    res[0] = (ar * amb * 0.010) * (1 - fog) + fog * 0.0045
    res[1] = (ag * amb * 0.013) * (1 - fog) + fog * 0.0055
    res[2] = (ab * amb * 0.022) * (1 - fog) + fog * 0.0085
    res[3] = 0.0; res[4] = 0.0; res[5] = 0.0; res[6] = 0.0; res[7] = 0.0; res[8] = 0.0
    mu = nx * moon[0] + ny * moon[1] + nz * moon[2]
    if moon[2] > -0.05:
        if mu > 0:
            sh = shadow(px + nx * 0.5, py + ny * 0.5, pz + nz * 0.5, moon[0], moon[1], moon[2], HG)
            res[3] = ar * mu * sh * (1 - fog); res[4] = ag * mu * sh * (1 - fog); res[5] = ab * mu * sh * (1 - fog)
        res[3] += fog * 0.08 * 0.9; res[4] += fog * 0.08 * 0.95; res[5] += fog * 0.08
    if kind < 2:
        ddx = px - (HUTX + 2.6 * math.sin(HUTA)); ddy = py - (HUTY - 2.6 * math.cos(HUTA)); ddz = pz - (HG + 1.5)
        dd = math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz) + 0.5
        if dd < 45.0:
            face = max(0.0, (ddx * math.sin(HUTA) - ddy * math.cos(HUTA)) / dd)
            lw = face * 6.0 / (dd * dd)
            res[6] = ar * lw; res[7] = ag * lw * 0.62; res[8] = ab * lw * 0.30

@njit(fastmath=True, cache=True)
def surf(px, py, pz, t, kind, fog, moon, HG, res):
    """the colour of a ground/hut point (not ice) into res (A, C, W)"""
    win = 0.0
    if kind >= 2:
        dh, mh, hx, hy, hz = hut(px, py, pz, HG)
        e = 0.02
        nx = hut(px + e, py, pz, HG)[0] - hut(px - e, py, pz, HG)[0]
        ny = hut(px, py + e, pz, HG)[0] - hut(px, py - e, pz, HG)[0]
        nz = hut(px, py, pz + e, HG)[0] - hut(px, py, pz - e, HG)[0]
        nn = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9; nx /= nn; ny /= nn; nz /= nn
        if kind == 4:
            ar, ag, ab = 0.80, 0.83, 0.90                                   # snow on the roof
        elif kind == 3:
            ar, ag, ab = 0.07, 0.05, 0.04                                   # the roof boards (eaves, gables)
        elif kind == 5:
            st = vn(hx * 5.0 + hz * 3.0, hz * 5.0 + hy * 3.0, 77)         # the stone chimney, snow on top
            ar, ag, ab = 0.20 + 0.10 * st, 0.19 + 0.09 * st, 0.18 + 0.08 * st
            if nz > 0.6: ar, ag, ab = 0.80, 0.83, 0.90
        else:
            # logs: each course its own tone, wood grain along it, dark grooves between
            zl = max(0.0, hz) / 0.32; crs = math.floor(zl); f = zl - crs
            tone = 0.75 + 0.5 * hs(crs, 3.0, 13.0)
            along = hx if abs(hy) > 2.4 else hy
            grain = 0.85 + 0.15 * vn(along * 1.5, crs * 7.0 + f * 4.0, 23)
            rnd = 0.35 + 0.65 * math.sin(math.pi * f)
            ar, ag, ab = 0.17 * tone * grain * rnd, 0.105 * tone * grain * rnd, 0.06 * tone * grain * rnd
            front = hy < -2.4
            if front and abs(hx - 0.9) < 0.62 and abs(hz - 1.6) < 0.46:
                # the window: warm light, a cross frame, a curtain on one side
                fr = 1.0 if (abs(hx - 0.9) < 0.045 or abs(hz - 1.6) < 0.04 or abs(hx - 0.9) > 0.57 or abs(hz - 1.6) > 0.41) else 0.0
                cur = 0.55 if hx < 0.55 else 1.0
                win = (1.0 - fr) * cur
                if fr > 0: ar, ag, ab = 0.09, 0.06, 0.04
            if front and abs(hx + 1.9) < 0.5 and hz < 2.0:
                ar *= 0.55; ag *= 0.55; ab *= 0.55                          # the door (planks)
                if abs(hx + 1.9) > 0.45 or hz > 1.95: ar, ag, ab = 0.05, 0.035, 0.025
    else:
        e = max(0.3, t * 0.002)
        nx, ny, nz = normal(px, py, e)
        # snow lies wherever it can; rock shows on the steep cirque walls in ribs and bands (snow in the gullies)
        hn = math.sqrt(nx * nx + ny * ny) + 1e-6
        cu = (-ny * px + nx * py) / hn                       # across the slope (along the contour)
        gul = fbm(cu / 22.0, pz / 70.0, 4, 33)                # streaks running down the fall line
        steep = min(1.0, max(0.0, (0.88 - nz) / 0.18))
        rock = steep * min(1.0, max(0.0, (gul - 0.5) * 3.5)) * 0.85 * (0.35 + 0.65 * math.exp(-t / 2500.0))
        # seen edge-on (near a skyline) the streaks would crowd into a comb: fade them there
        pl = math.sqrt(px * px + py * py + (pz - 2.0) ** 2) + 1e-6
        facing = -(nx * px + ny * py + nz * (pz - 2.0)) / pl
        rock *= min(1.0, max(0.0, (facing - 0.05) * 5.0))
        if pz > 230.0:
            rock = max(rock, min(1.0, max(0.0, (ridged(px / 120.0 + 5.0, py / 120.0, 3, 47) - 0.62) * 4.0)) * 0.8)
        # dwarf pine (жереп) on the lower slopes: dark mottled patches, half buried in snow
        pine = 0.0
        if pz < 240.0 and pz > 5.0 and t > 40.0:
            pm = fbm(px / 85.0, py / 85.0, 4, 51)
            pine = min(1.0, max(0.0, (pm - 0.53) * 4.0)) * min(1.0, max(0.0, (240.0 - pz) / 70.0)) * (1.0 - steep)
            pine *= 0.45 + 0.55 * vn(px / 2.2, py / 2.2, 61)
        sn = 1.0 - max(rock, pine)
        ar = 0.82 * sn + 0.11 * rock + 0.020 * pine
        ag = 0.85 * sn + 0.105 * rock + 0.028 * pine
        ab = 0.92 * sn + 0.10 * rock + 0.024 * pine
    shade(px, py, pz, nx, ny, nz, ar, ag, ab, fog, moon, HG, kind, res)
    if win > 0:
        res[6] += 2.6 * win; res[7] += 1.35 * win; res[8] += 0.40 * win

@njit(parallel=True, fastmath=True, cache=True)
def render(cam, fw, rt, up, fov, W, H, ss, moon, HG, A, C, Wn, mask, lake, depth, refl):
    k = (H / 2) / math.tan(fov / 2)
    for j in prange(H):
        for i in range(W):
            acc = np.zeros(9); res = np.zeros(9); msk = 0.0; lk = 0.0; dp = 0.0
            rx_ = 0.0; ry_ = 0.0; rz_ = 0.0
            for sj in range(ss):
                for si in range(ss):
                    X = (i + (si + 0.5) / ss - W / 2) / k; Y = -(j + (sj + 0.5) / ss - H / 2) / k
                    dx = fw[0] + X * rt[0] + Y * up[0]; dy = fw[1] + X * rt[1] + Y * up[1]; dz = fw[2] + X * rt[2] + Y * up[2]
                    n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
                    t, kind = trace(cam[0], cam[1], cam[2], dx, dy, dz, 40000.0, HG)
                    if t < 0:
                        msk += 1.0
                        continue
                    px = cam[0] + dx * t; py = cam[1] + dy * t; pz = cam[2] + dz * t
                    dp += t
                    # haze: more with distance (blue-grey night air)
                    fog = 1.0 - math.exp(-t / 9000.0)
                    if kind == 1:
                        # black ice with wind-swept snow streaks and cracks; a mirror: trace the reflected ray —
                        # the mountains, the shore and the hut are mirrored here; where it sees the sky the frame adds
                        # the reflected sky (lake mask)
                        sn = fbm(px / 55.0 + py / 160.0, py / 14.0, 4, 31)
                        drift = min(1.0, max(0.0, (sn - 0.53) * 5.0))
                        crack = math.exp(-abs(fbm(px / 7.0, py / 7.0, 3, 41) - 0.5) * 90.0)
                        alb = 0.03 + 0.72 * drift + 0.22 * crack * (1 - drift)
                        r_ = (1.0 - drift) * (0.62 - 0.3 * crack)
                        shade(px, py, pz, 0.0, 0.0, 1.0, alb * 0.85, alb * 0.92, alb, fog, moon, HG, kind, res)
                        for c in range(9): acc[c] += res[c]
                        t2, k2 = trace(px, py, pz + 0.02, dx, dy, -dz, 30000.0, HG)
                        if t2 > 0:
                            qx = px + dx * t2; qy = py + dy * t2; qz = pz - dz * t2
                            fog2 = 1.0 - math.exp(-(t + t2) / 9000.0)
                            surf(qx, qy, qz, t2, k2, fog2, moon, HG, res)
                            for c in range(9): acc[c] += res[c] * r_
                        else:
                            lk += r_
                            rx_ += dx; ry_ += dy; rz_ += -dz
                    else:
                        surf(px, py, pz, t, kind, fog, moon, HG, res)
                        for c in range(9): acc[c] += res[c]
            n = ss * ss
            for c in range(3):
                A[j, i, c] = acc[c] / n; C[j, i, c] = acc[3 + c] / n; Wn[j, i, c] = acc[6 + c] / n
            mask[j, i] = msk / n; lake[j, i] = lk / n
            depth[j, i] = dp / max(1.0, n - msk)
            nn = math.sqrt(rx_ * rx_ + ry_ * ry_ + rz_ * rz_)
            if nn > 0:
                refl[j, i, 0] = rx_ / nn; refl[j, i, 1] = ry_ / nn; refl[j, i, 2] = rz_ / nn

def look(az, pitch, roll=0.0):
    a, p = math.radians(az), math.radians(pitch)
    fw = np.array([math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p)])
    rt = np.array([math.cos(a), -math.sin(a), 0.0]); up = np.cross(rt, fw)
    if roll:
        r = math.radians(roll); rt, up = rt * math.cos(r) + up * math.sin(r), -rt * math.sin(r) + up * math.cos(r)
    return fw, rt, up

PLATES = {
    # the hook and the shower: low over the shore, looking east-north-east over the lake to the mountains
    'lake': dict(cam=(0.0, 0.0, 1.8), az=69, pitch=19, fov=74),
    # dusk with the thin Moon setting in the south-west, looking west-south-west
    'dusk': dict(cam=(0.0, 0.0, 1.8), az=226, pitch=9, fov=66),
    # the main show: looking up higher (the radiant high in the south-east after midnight)
    'high': dict(cam=(0.0, 0.0, 1.8), az=117, pitch=40, fov=84),
    # the thin Moon sinking behind the ridge in the south-west (a long lens: the mountains loom)
    'moon': dict(cam=(0.0, 0.0, 1.8), az=228, pitch=8, fov=36),
}

if __name__ == '__main__':
    name, W, H, ss = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    p = PLATES[name]
    fw, rt, up = look(p['az'], p['pitch'])
    moon = np.array(p.get('moon', (0.0, 0.0, -1.0)), float)
    if name in ('dusk', 'moon'):
        a, e = (math.radians(225.2), math.radians(10.9)) if name == 'dusk' else (math.radians(227.4), math.radians(9.0))
        moon = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    HG = min(float(ground_z(HUTX + a_, HUTY + b_)) for a_ in (-4, 0, 4) for b_ in (-4, 0, 4)) - 0.4
    cam = np.array(p['cam'], float); cam[2] += max(0.0, float(ground_z(cam[0], cam[1])))
    A = np.zeros((H, W, 3), np.float32); C = np.zeros_like(A); Wn = np.zeros_like(A)
    mask = np.zeros((H, W), np.float32); lake = np.zeros_like(mask); depth = np.zeros_like(mask); refl = np.zeros((H, W, 3), np.float32)
    t0 = time.time()
    render(cam, fw, rt, up, math.radians(p['fov']), W, H, ss, moon, HG, A, C, Wn, mask, lake, depth, refl)
    np.savez_compressed(os.path.join(WK, f'plate_{name}.npz'), A=A, C=C, Wn=Wn, mask=mask, lake=lake, depth=depth, refl=refl,
                        fw=fw, rt=rt, up=up, fov=p['fov'], moon=moon, cam=cam)
    print(name, W, H, ss, 'done', round(time.time() - t0), 's')

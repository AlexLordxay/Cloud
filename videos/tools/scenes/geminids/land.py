# «Геміниди» — the ground: a Carpathian valley at night (numba ray-marching). Units: metres; x east, y north, z up.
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

# the valley: the lake is the low ground in front of the camera (to the north-east); mountains rise beyond ~1.2 km
@njit(fastmath=True, inline='always', cache=True)
def height(x, y, detail):
    d = math.sqrt(x * x + y * y)
    # mountains: ridged noise, taller with distance, with a main crest line ~6–9 km out
    m = ridged(x / 5200.0 + 3.1, y / 5200.0 - 1.7, 3 + detail, 11)
    big = 1550.0 * m * m
    rise = min(1.0, max(0.0, (d - 900.0) / 4200.0))
    rise = rise * rise * (3 - 2 * rise)
    h = big * rise + 260.0 * rise
    # foothills and the near shore: gentle rolling ground, a lake basin in front
    hills = (fbm(x / 900.0, y / 900.0, 2 + detail, 3) - 0.45) * 140.0 * min(1.0, d / 700.0)
    h += hills
    # the lake: a basin centred 380 m ahead (north-east), ~300 m across
    lx = x - 230.0; ly = y - 200.0
    lu = lx * 0.766 + ly * 0.643; lv = lx * 0.643 - ly * 0.766       # along / across the lake (its axis to the NE)
    lr = math.sqrt((lu / 420.0) ** 2 + (lv / 170.0) ** 2) * 330.0
    h -= 26.0 * max(0.0, 1.0 - (lr / 330.0) ** 2)
    # the near shore under the camera: a low bank
    h += 3.0 + 4.0 * fbm(x / 45.0, y / 45.0, 2, 7) - 6.0 * max(0.0, 1.0 - (lr / 330.0) ** 2) * 0.0
    # small detail
    if detail > 2:
        h += (fbm(x / 13.0, y / 13.0, 3, 21) - 0.5) * 2.2 * max(0.2, min(1.0, 600.0 / (d + 1.0)))
        # boulders on the near shore, snow-capped
        if lr > 345.0 and d < 260.0:
            rk = vn(x / 2.6, y / 2.6, 81)
            h += max(0.0, rk - 0.68) * 7.0 * max(0.0, 1.0 - d / 260.0)
    return h

# the hut (колиба): on the right shore, ~95 m away; a log box 7 x 5 m, 3 m walls, a gable roof with snow
HUTX, HUTY, HUTA = -80.0, -90.0, 2.42
@njit(fastmath=True, inline='always', cache=True)
def hut(px, py, pz, gz):
    c = math.cos(HUTA); s = math.sin(HUTA)
    x = (px - HUTX) * c + (py - HUTY) * s; y = -(px - HUTX) * s + (py - HUTY) * c; z = pz - gz
    # walls
    qx = abs(x) - 3.5; qy = abs(y) - 2.5; qz = abs(z - 1.5) - 1.5
    wall = math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2) + min(max(qx, max(qy, qz)), 0.0)
    # roof: a prism over x, ridge along x at z = 5.3, eaves out to |y| 3.3 at z = 2.8
    roof = max(abs(x) - 4.1, max((abs(y) * 0.76 + (z - 5.3) * 0.65), max(2.6 - z, abs(y) - 3.4)))
    roof = max(roof, -(abs(y) * 0.76 + (z - 5.0) * 0.65))
    d = min(wall, roof)
    m = 0 if wall < roof else 1
    # a chimney
    ch = max(max(abs(x - 1.8) - 0.35, abs(y - 0.8) - 0.35), max(3.5 - z, z - 6.4))
    if ch < d: d = ch; m = 0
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
    for it in range(700):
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
        t += max(0.5, (pz - h) * 0.35, t * 0.004)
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
        if kind == 3:
            if nz > 0.3:
                ar, ag, ab = 0.78, 0.80, 0.84
            else:
                ar, ag, ab = 0.08, 0.06, 0.05
        else:
            band = 0.5 + 0.5 * math.sin(hz * 2 * math.pi / 0.32)
            ar, ag, ab = 0.10 + 0.05 * band, 0.07 + 0.03 * band, 0.045 + 0.02 * band
            if hy < -2.45 and abs(hx - 0.6) < 0.6 and abs(hz - 1.55) < 0.45:
                cross = 1.0 if (abs(hx - 0.6) < 0.05 or abs(hz - 1.55) < 0.04) else 0.0
                win = 1.0 - 0.8 * cross
    else:
        e = max(0.3, t * 0.002)
        nx, ny, nz = normal(px, py, e)
        slope = nz
        snow = min(1.0, max(0.0, (slope - 0.55) * 4.0))
        forest = 0.0
        if t > 700.0:
            fz = min(1.0, max(0.0, (1350.0 - pz) / 300.0)) * min(1.0, max(0.0, (pz - 60.0) / 80.0))
            fm = fbm(px / 160.0, py / 160.0, 4, 51)
            forest = fz * min(1.0, max(0.0, (fm - 0.38) * 3.5)) * min(1.0, max(0.0, (slope - 0.35) * 3.0))
            sp = vn(px / 6.0, py / 6.0, 61)
            forest *= 0.75 + 0.25 * sp
        rock = 1.0 - snow
        ar = 0.82 * snow + 0.10 * rock; ag = 0.85 * snow + 0.10 * rock; ab = 0.92 * snow + 0.11 * rock
        ar = ar * (1 - forest) + 0.025 * forest; ag = ag * (1 - forest) + 0.03 * forest; ab = ab * (1 - forest) + 0.028 * forest
    shade(px, py, pz, nx, ny, nz, ar, ag, ab, fog, moon, HG, kind, res)
    if win > 0:
        res[6] += 9.0 * win; res[7] += 5.2 * win; res[8] += 1.8 * win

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
    'lake': dict(cam=(0.0, 0.0, 1.8), az=70, pitch=24, fov=74),
    # dusk with the thin Moon setting in the south-west, looking west-south-west
    'dusk': dict(cam=(0.0, 0.0, 1.8), az=226, pitch=9, fov=66),
    # the main show: looking up higher (the radiant high in the south-east after midnight)
    'high': dict(cam=(0.0, 0.0, 1.8), az=117, pitch=40, fov=84),
    # the thin Moon sinking behind the ridge in the south-west (a long lens: the mountains loom)
    'moon': dict(cam=(0.0, 0.0, 1.8), az=229, pitch=10, fov=36),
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

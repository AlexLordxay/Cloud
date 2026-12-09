# «Перша зоря Святвечора» — the village in 3D (numba ray marching / sphere tracing). Units: metres; x east, y north, z up.
# A snowy Ukrainian village at dusk on 24 Dec, looking east-north-east: white-washed хати (walls with a призьба,
# a tall hip roof of thatch under thick snow, small windows in carved frames, warm light inside, a chimney),
# a wattle fence (тин), a well sweep (журавель), snow-laden firs, bare cherry trees, a wooden church on a far hill,
# forested ridges on the horizon. Light passes (linear, mixed per frame in render.py):
#   A — the twilight sky (blue from above, a faint warm glow from the west, behind the camera)
#   C — the rising Moon (unit, low in the north-east; long shadows)
#   W0..W2 — window light, three groups (each flickers on its own)
#   E — the windows' own glow (emissive), M — material (0 sky, 1 snow, 2 wall, 3 wood/thatch, 4 fir, 5 glass), depth.
#   python3 land.py <plate> <W> <H> <ss>   -> work/christmas/plate_<plate>.npz
import math, os, sys, time
import numpy as np
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'christmas'); os.makedirs(WK, exist_ok=True)

# ---------------------------------------------------------------- noise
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
def fbm(x, y, octs, s):
    v = 0.0; a = 0.5; tot = 0.0
    for o in range(octs):
        v += vn(x, y, s + o) * a; tot += a
        x, y = x * 2.07 + 0.2 * y, y * 2.07 - 0.2 * x
        a *= 0.5
    return v / tot

# ---------------------------------------------------------------- terrain
@njit(fastmath=True, inline='always', cache=True)
def belts(x, y):
    """field windbreaks (лісосмуги): rows of trees across the fields 0.8–1.6 km away, with gaps; 0..1"""
    sf = x * 0.8829 + y * 0.4695; sl = -x * 0.4695 + y * 0.8829
    k = 0.0
    for c, w in ((820.0, 9.0),):
        dd = abs(sf - c - 25.0 * math.sin(sl / 260.0 + c))
        if dd < w:
            g = vn(sl / 60.0, c, 31)
            if g > 0.3:
                k = max(k, (1.0 - (dd / w) ** 2) * min(1.0, (g - 0.3) * 5.0))
    return k

# The camera stands at the top of a gentle slope (≈ 6 m above the village street); the village lies in a broad
# shallow valley ahead (east-north-east); beyond it fields rise to forested ridges 1.5–4 km away; a church on a knoll.
@njit(fastmath=True, inline='always', cache=True)
def forest(x, y):
    """the forest behind the church: a broad wooded hill 1–2.5 km away across the east; 0..1 (ragged edges)"""
    d = math.sqrt(x * x + y * y)
    if d < 900.0: return 0.0
    az = math.degrees(math.atan2(x, y))
    w = min(1.0, max(0.0, (az - 22.0) / 10.0)) * min(1.0, max(0.0, (104.0 - az) / 10.0))
    k = min(1.0, max(0.0, (d - 980.0) / 120.0)) * w
    # a ragged forest edge and a few clearings
    e = fbm(x / 90.0, y / 90.0, 3, 61)
    k *= min(1.0, max(0.0, (e - 0.30) * 4.0))
    return k * k * (3 - 2 * k)

@njit(fastmath=True, inline='always', cache=True)
def height(x, y, detail):
    d = math.sqrt(x * x + y * y)
    # the slope down from the camera into the valley, then fields rising again far off
    # the camera stands on the edge of a terrace; the ground drops in front of it (concave: all the village in view)
    sf = x * 0.8829 + y * 0.4695                       # the distance forward (towards azimuth 62°)
    h = 9.0 * math.exp(-max(0.0, sf - 4.0) / 12.0) - 1.5 * (1 - math.exp(-(d / 300.0) ** 2))
    q = min(1.0, max(0.0, (d - 700.0) / 1600.0)); h += 18.0 * q * q * (3 - 2 * q) * (0.8 + 0.4 * fbm(x / 900.0, y / 900.0, 2, 3))
    # the wooded hill behind the church: the ground rises gently, the forest's crowns stand on it (spiky spruce tips)
    if d > 800.0:
        r = fbm(x / 700.0, y / 700.0, 3, 11)
        hq = min(1.0, max(0.0, (d - 800.0) / 600.0))
        h += 26.0 * hq * hq * (3 - 2 * hq) * (0.75 + 0.5 * r)
        fk = forest(x, y)
        if fk > 0:
            crowns = 18.0 + 4.0 * vn(x / 9.0, y / 9.0, 19)
            if detail > 1:
                crowns += 3.5 * (vn(x / 3.2, y / 3.2, 23) - 0.5) + 2.0 * (vn(x / 1.4, y / 1.4, 29) - 0.5)
            h += fk * crowns
    # the windbreaks' crowns (soft, ragged tops)
    bk = belts(x, y)
    if bk > 0:
        h += bk * (11.0 + 4.0 * vn(x / 4.0, y / 4.0, 37))
    # the church knoll
    kx = x - CHX; ky = y - CHY
    h += 16.0 * math.exp(-(kx * kx + ky * ky) / (2 * 75.0 ** 2))
    # gentle drifts
    h += 1.4 * (fbm(x / 60.0, y / 60.0, 3, 5) - 0.5)
    if detail > 2:
        h += 0.25 * (fbm(x / 6.0, y / 6.0, 3, 7) - 0.5) * min(1.0, 120.0 / (d + 1.0))
    return h

# ---------------------------------------------------------------- the хати
# (x, y, rotation, half-length, half-depth, wall height, window group); the front (with windows) faces -v (to the camera)
HOUSES = np.array([
    [31.0, 16.0, 0.0, 0.0, 0.0, 0.0, 0.0],
], np.float64)   # filled below

def house_list():
    rows = []
    def add(az, dist, face_az, A=4.6, B=2.8, Hw=2.45, g=0):
        a = math.radians(az); x = dist * math.sin(a); y = dist * math.cos(a)
        rows.append([x, y, math.radians(face_az), A, B, Hw, g])
    # face_az: the direction the front wall looks to (the camera is at azimuth ~240° seen from the village)
    add(71.0, 46.0, 245.0, 4.8, 2.9, 2.5, 0)      # the hero хата, right of centre
    add(47.0, 66.0, 230.0, 4.4, 2.7, 2.4, 1)
    add(60.0, 112.0, 250.0, 4.5, 2.8, 2.4, 2)
    add(78.0, 150.0, 260.0, 4.2, 2.7, 2.4, 1)
    add(40.0, 185.0, 225.0, 4.6, 2.8, 2.4, 0)
    add(66.0, 240.0, 240.0, 4.4, 2.7, 2.4, 2)
    add(52.0, 300.0, 235.0, 4.5, 2.8, 2.4, 1)
    add(83.0, 330.0, 255.0, 4.3, 2.7, 2.4, 0)
    add(45.0, 400.0, 230.0, 4.4, 2.7, 2.4, 2)
    add(72.0, 430.0, 250.0, 4.5, 2.8, 2.4, 1)
    for k, (az, dist) in enumerate([(49, 500), (63, 520), (77, 560), (55, 610), (69, 660), (44, 700), (80, 720), (60, 760)]):
        add(az, dist, 240.0 + (k % 3) * 8.0, 4.3, 2.7, 2.3, k % 3)
    return np.array(rows, np.float64)

HOUSES = house_list()
NH = HOUSES.shape[0]
CHX, CHY = 470.0 * math.sin(math.radians(56.0)), 470.0 * math.cos(math.radians(56.0))   # the church

@njit(fastmath=True, inline='always', cache=True)
def box(x, y, z, a, b, c):
    qx = abs(x) - a; qy = abs(y) - b; qz = abs(z) - c
    return math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2) + min(max(qx, max(qy, qz)), 0.0)

@njit(fastmath=True, inline='always', cache=True)
def hata(px, py, pz, hx, hy, rot, A, B, Hw, gz):
    """one хата: returns (distance, material, u, v, z) — u along the front, v across (front at v = -B), z above gz"""
    c = math.cos(rot); s = math.sin(rot)
    dx = px - hx; dy = py - hy
    # local axes: v points from the front to the back (the front faces the direction rot)
    v = -(dx * math.sin(rot) + dy * math.cos(rot))
    u = dx * math.cos(rot) - dy * math.sin(rot)
    z = pz - gz
    # walls (white-wash, a little uneven)
    wall = box(u, v, z - Hw * 0.5, A, B, Hw * 0.5) - 0.015 * vn(u * 3.0, z * 3.0 + v, 5)
    # the призьба: a low clay bench round the walls
    pr = box(u, v, z - 0.22, A + 0.38, B + 0.38, 0.22)
    d = wall; m = 2
    if pr < d: d = pr; m = 6
    # the roof: a tall hip roof (thatch); slope k; overhang ov; its underside 0.3 m thick at the eaves
    k = 1.05; ov = 0.6; sq = math.sqrt(1 + k * k)
    ff = ((abs(v) - (B + ov)) * k + (z - Hw)) / sq
    fe = ((abs(u) - (A + ov)) * k + (z - Hw)) / sq
    roof = max(max(ff, fe), (Hw - 0.32) - z)
    if roof < d: d = roof; m = 3
    # thick snow on it, pillowy, a little overhanging the eaves
    sn = max(max(ff - 0.36, fe - 0.36), (Hw - 0.12) - z) - 0.05 * vn(u * 1.3, v * 1.3 + z, 9)
    if sn < d: d = sn; m = 1
    # the chimney on the ridge, white-washed, a snow cap
    ridge = Hw + (B + ov) * k
    ch = box(u - 1.3, v - 0.3, z - (ridge + 0.1), 0.28, 0.28, 0.9)
    if ch < d: d = ch; m = 2
    cap = box(u - 1.3, v - 0.3, z - (ridge + 1.05), 0.36, 0.36, 0.07) - 0.04
    if cap < d: d = cap; m = 1
    # windows: carved frames (лиштви) and snowy sills, standing a little proud of the front wall
    for i in range(3):
        wu = -A + A * 2 * (i + 1) / 4.0 + (0.35 if i == 1 else 0.0)
        if i == 1: wu = -A * 0.55      # the door sits right of it
        fr = box(u - wu, v + B + 0.04, z - 1.45, 0.48, 0.06, 0.55)
        fr = max(fr, -box(u - wu, v + B + 0.04, z - 1.45, 0.36, 0.2, 0.43))
        if fr < d: d = fr; m = 7
        sill = box(u - wu, v + B + 0.12, z - 0.86, 0.52, 0.14, 0.04) - 0.02
        if sill < d: d = sill; m = 1
    # the door (planks), a step of snow before it
    door = box(u - A * 0.22, v + B + 0.02, z - 1.0, 0.45, 0.05, 1.0)
    if door < d: d = door; m = 3
    return d, m, u, v, z

@njit(fastmath=True, inline='always', cache=True)
def window_at(u, v, z, A, B):
    """inside a window's glass on the front wall? -> (1, cross-bar mask, curtain) else 0"""
    if v > -B + 0.08: return 0.0, 0.0, 0.0
    for i in range(3):
        wu = -A + A * 2 * (i + 1) / 4.0
        if i == 1: wu = -A * 0.55
        du = u - wu; dz = z - 1.45
        if abs(du) < 0.36 and abs(dz) < 0.43:
            bar = 1.0 if (abs(du) < 0.03 or abs(dz - 0.12) < 0.03) else 0.0
            cur = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(du * 60.0)) if dz > 0.22 else 1.0   # a lace curtain on top
            return 1.0, bar, cur
    return 0.0, 0.0, 0.0

# ---------------------------------------------------------------- firs, bare trees, fence, well, church
FIRS = None
def fir_list():
    """spruces of different ages and shapes: x, y, height, width factor, lean x, lean y, seed, tiers"""
    rng = np.random.default_rng(21)
    rows = []
    def add(az, dist, h):
        a = math.radians(az + rng.uniform(-1.5, 1.5)); d = dist * rng.uniform(0.95, 1.05)
        rows.append([d * math.sin(a), d * math.cos(a), h * rng.uniform(0.85, 1.15), rng.uniform(0.75, 1.25),
                     rng.normal(0, 0.035), rng.normal(0, 0.035), rng.uniform(0, 100), rng.integers(6, 11)])
    # small groups and single trees; young ones among the old
    for az, dist, h in [(49, 40, 8.5), (52, 45, 6.0), (47, 47, 3.5), (84, 62, 9.0), (86, 66, 4.5), (36, 95, 8.0),
                        (69, 150, 9.5), (71, 154, 6.5), (56, 132, 7.0), (90, 200, 10.0), (44, 250, 8.5), (47, 255, 5.5),
                        (75, 280, 9.0), (40, 19, 6.5), (93, 30, 7.5), (88, 110, 8.0), (61, 205, 7.5), (80, 230, 6.0),
                        (58, 330, 8.5), (66, 360, 9.0), (38, 140, 6.0), (95, 160, 7.0)]:
        add(az, dist, h)
    return np.array(rows, np.float64)
FIRS = fir_list(); NF = FIRS.shape[0]

@njit(fastmath=True, inline='always', cache=True)
def fir(px, py, pz, fx, fy, Hf, wf, lx, ly, seed, ntier, gz):
    """a spruce with its own shape: uneven drooping tiers, ragged branch tips, a gap here and there, a slight lean"""
    z = pz - gz
    x = px - fx - lx * max(z, 0.0); y = py - fy - ly * max(z, 0.0)
    r = math.sqrt(x * x + y * y)
    if z > Hf + 0.5 or z < -0.2: return max(abs(z - Hf * 0.5) - Hf * 0.5 - 0.3, r - Hf * 0.3 * wf)
    d = 1e9
    tiers = int(ntier)
    ang = math.atan2(y, x)
    for i in range(tiers):
        f = i / (tiers - 1.0)
        jit = hs(i, 3.0, seed)
        top = Hf * (1.0 - 0.84 * f) - Hf * 0.03 * (jit - 0.5)
        bot = top - Hf * (0.24 + 0.12 * hs(i, 5.0, seed))
        R = Hf * (0.06 + 0.24 * f) * wf * (0.8 + 0.4 * hs(i, 7.0, seed))
        if z > top + 0.2 or z < bot - 0.4: continue
        q = (top - z) / (top - bot)
        q = min(max(q, 0.0), 1.15)
        # ragged, lopsided branch tips (each tier its own pattern); a thinner side on some tiers
        ph = hs(i, 9.0, seed) * 6.28
        rag = 0.16 * math.sin(ang * (5.0 + 4.0 * hs(i, 11.0, seed)) + ph + z * 1.7) + 0.08 * math.sin(ang * 13.0 - z * 3.3 + ph)
        lop = 0.18 * math.cos(ang - ph) * hs(i, 13.0, seed)
        rr = R * q * (1.0 + rag + lop)
        dd = (r - rr) * 0.75
        if z < bot: dd = max(dd, (bot - z) - 0.12)
        d = min(d, dd)
    trunk = max(r - 0.035 * Hf, max(-z, z - Hf * 0.3))
    return min(d, trunk)

# bare cherry/apple trees: capsules from python
def tree_caps():
    rng = np.random.default_rng(8)
    caps = []; bounds = []
    def grow(p, dirv, L, r, depth, out):
        q = p + dirv * L
        out.append([*p, *q, r])
        if depth == 0 or r < 0.006: return
        n = 2 if depth > 2 else 3
        for k in range(n):
            ax = rng.normal(size=3); ax -= dirv * (ax @ dirv); ax /= np.linalg.norm(ax) + 1e-9
            ang = rng.uniform(0.35, 0.75)
            nd = dirv * math.cos(ang) + ax * math.sin(ang); nd[2] = nd[2] * 0.9 + 0.12; nd /= np.linalg.norm(nd)
            grow(q, nd, L * rng.uniform(0.62, 0.78), r * 0.62, depth - 1, out)
    for az, dist, h in [(77, 26.0, 5.0), (63, 52.0, 4.5), (51, 80.0, 5.0), (73, 98.0, 4.0), (35, 40.0, 4.5)]:
        a = math.radians(az); base = np.array([dist * math.sin(a), dist * math.cos(a), 0.0])
        out = []
        grow(base, np.array([0.05, 0.02, 1.0]) / 1.0013, h * 0.36, 0.13, 7, out)
        out = np.array(out); caps.append(out)
        lo = np.minimum(out[:, :3].min(0), out[:, 3:6].min(0)) - 0.3; hi = np.maximum(out[:, :3].max(0), out[:, 3:6].max(0)) + 0.3
        bounds.append([*lo, *hi, len(out)])
    allc = np.concatenate(caps, 0)
    return allc, np.array(bounds)
TCAPS, TBOUNDS = tree_caps()
NT = TBOUNDS.shape[0]

@njit(fastmath=True, inline='always', cache=True)
def capsule(px, py, pz, ax, ay, az, bx, by, bz, r):
    pax = px - ax; pay = py - ay; paz = pz - az; bax = bx - ax; bay = by - ay; baz = bz - az
    h = (pax * bax + pay * bay + paz * baz) / (bax * bax + bay * bay + baz * baz)
    h = min(max(h, 0.0), 1.0)
    dx = pax - bax * h; dy = pay - bay * h; dz = paz - baz * h
    return math.sqrt(dx * dx + dy * dy + dz * dz) - r

# the wattle fence (тин): along a line in front of the camera on the left
FEN_A = (16.0 * math.sin(math.radians(46.0)), 16.0 * math.cos(math.radians(46.0))); FEN_B = (19.0 * math.sin(math.radians(72.0)), 19.0 * math.cos(math.radians(72.0)))
@njit(fastmath=True, inline='always', cache=True)
def fence(px, py, pz, gz):
    ax, ay = FEN_A; bx, by = FEN_B
    ex = bx - ax; ey = by - ay; L = math.sqrt(ex * ex + ey * ey); ex /= L; ey /= L
    s = (px - ax) * ex + (py - ay) * ey; w = -(px - ax) * ey + (py - ay) * ex
    z = pz - gz
    if s < -0.3 or s > L + 0.3 or abs(w) > 0.6 or z > 1.6: return 0.6, 0
    sc = min(max(s, 0.0), L)
    # stakes every 0.55 m
    k = math.floor(sc / 0.55 + 0.5) * 0.55
    st = math.sqrt((s - k) ** 2 + w * w) - 0.035
    st = max(st, z - 1.25 - 0.05 * math.sin(k * 7.0))
    # woven rods: they pass in front of / behind the stakes alternately
    d = st
    for i in range(9):
        zz = 0.18 + i * 0.115
        ww = 0.045 * math.sin(s / 0.55 * math.pi + i * math.pi)
        rod = math.sqrt((w - ww) ** 2 + (z - zz) ** 2) - 0.022
        rod = max(rod, max(-s, s - L))
        d = min(d, rod)
    # snow along the top
    sn = math.sqrt(w * w * 1.4 + (z - 1.19) ** 2) - 0.06
    sn = max(sn, max(-s, s - L))
    if sn < d: return sn, 1
    return d, 3

WELL = (28.0 * math.sin(math.radians(53.0)), 28.0 * math.cos(math.radians(53.0)))
@njit(fastmath=True, inline='always', cache=True)
def well(px, py, pz, gz):
    x = px - WELL[0]; y = py - WELL[1]; z = pz - gz
    if x * x + y * y > 64.0 or z > 7.5: return 3.0, 0
    # the log well box with a snow lid
    bx = box(x - 2.6, y, z - 0.45, 0.55, 0.55, 0.45)
    d = bx; m = 3
    lid = box(x - 2.6, y, z - 0.95, 0.62, 0.62, 0.06) - 0.04
    if lid < d: d = lid; m = 1
    # the forked post
    post = capsule(x, y, z, 0.0, 0.0, 0.0, 0.0, 0.0, 3.4, 0.09)
    if post < d: d = post; m = 3
    # the long pole on the pivot: the butt end low behind, the tip high over the well
    pole = capsule(x, y, z, -2.0, 0.0, 2.2, 3.3, 0.0, 5.6, 0.06)
    if pole < d: d = pole; m = 3
    # the rope and the bucket hanging from the tip down to the well
    rope = capsule(x, y, z, 3.3, 0.0, 5.6, 2.7, 0.0, 1.6, 0.012)
    if rope < d: d = rope; m = 3
    buck = box(x - 2.7, y, z - 1.45, 0.14, 0.14, 0.16) - 0.02
    if buck < d: d = buck; m = 3
    return d, m

@njit(fastmath=True, inline='always', cache=True)
def church(px, py, pz, gz):
    x = px - CHX; y = py - CHY; z = pz - gz
    if x * x + y * y > 900.0 or z > 32.0: return max(math.sqrt(x * x + y * y) - 28.0, z - 32.0), 0
    nave = box(x, y, z - 4.0, 7.0, 4.0, 4.0)
    d = nave; m = 2
    # the nave's roof (gable) under snow
    rf = max(abs(y) * 0.8 + (z - 11.0) * 0.6, max(abs(x) - 7.4, 7.6 - z))
    if rf < d: d = rf; m = 1
    # the bell tower in front (west) and its onion dome with a cross
    tw = box(x + 9.5, y, z - 8.0, 2.4, 2.4, 8.0)
    if tw < d: d = tw; m = 2
    dx = x + 9.5; dz = z - 18.3
    rr = math.sqrt(dx * dx + y * y)
    onion = math.sqrt(rr * rr + (dz * 0.85) ** 2) - 2.5 + max(0.0, dz) * 0.35
    onion = max(onion, -dz - 1.6)
    if onion < d: d = onion; m = 8
    spire = capsule(x, y, z, -9.5, 0.0, 19.5, -9.5, 0.0, 24.2, 0.12)
    if spire < d: d = spire; m = 8
    cross = min(capsule(x, y, z, -9.5, -0.9, 23.2, -9.5, 0.9, 23.2, 0.08), capsule(x, y, z, -9.5, -0.6, 22.4, -9.5, 0.6, 22.4, 0.06))
    if cross < d: d = cross; m = 8
    # the central dome over the nave
    dz2 = z - 13.0; rr2 = math.sqrt(x * x + y * y)
    o2 = math.sqrt(rr2 * rr2 + (dz2 * 0.85) ** 2) - 2.0 + max(0.0, dz2) * 0.35
    o2 = max(o2, -dz2 - 1.0)
    if o2 < d: d = o2; m = 8
    return d, m

def road_pts():
    def p(az, d): a = math.radians(az); return [d * math.sin(a), d * math.cos(a)]
    road = [p(30, 30), p(48, 60), p(58, 95), p(60, 140), p(66, 200), p(62, 270), p(58, 350), p(63, 450), p(60, 560)]
    path = [p(62, 12), p(66, 25), p(70, 38)]
    return np.array(road, np.float64), np.array(path, np.float64)
ROAD, PATH = road_pts()

@njit(fastmath=True, inline='always', cache=True)
def seg_dist(x, y, P):
    best = 1e9
    for i in range(P.shape[0] - 1):
        ax = P[i, 0]; ay = P[i, 1]; bx = P[i + 1, 0]; by = P[i + 1, 1]
        ex = bx - ax; ey = by - ay
        h = ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey)
        h = min(max(h, 0.0), 1.0)
        d = math.sqrt((x - ax - ex * h) ** 2 + (y - ay - ey * h) ** 2)
        if d < best: best = d
    return best

# ---------------------------------------------------------------- the scene
@njit(fastmath=True, cache=True)
def gz_at(x, y):
    return height(x, y, 2)

@njit(fastmath=True, cache=True)
def scene(px, py, pz, H_, F_, TC, TB, HG, FG, CG):
    """nearest object (not the ground): distance and material"""
    d = 1e9; m = 0
    for i in range(H_.shape[0]):
        hx = H_[i, 0]; hy = H_[i, 1]
        if abs(px - hx) < 12.0 and abs(py - hy) < 12.0 and pz < HG[i] + 11.0:
            dh, mh, u, v, z = hata(px, py, pz, hx, hy, H_[i, 2], H_[i, 3], H_[i, 4], H_[i, 5], HG[i])
            if dh < d: d = dh; m = mh
        else:
            dd = math.sqrt((px - hx) ** 2 + (py - hy) ** 2) - 9.0
            if dd < d: d = dd; m = 0
    for i in range(F_.shape[0]):
        fx = F_[i, 0]; fy = F_[i, 1]; hf = F_[i, 2]
        rr = math.sqrt((px - fx) ** 2 + (py - fy) ** 2)
        if rr < hf * 0.45 + 1.0:
            df = fir(px, py, pz, fx, fy, hf, F_[i, 3], F_[i, 4], F_[i, 5], F_[i, 6], F_[i, 7], FG[i])
            if df < d: d = df; m = 4
        else:
            dd = rr - hf * 0.35
            if dd < d: d = dd; m = 0
    off = 0
    for i in range(TB.shape[0]):
        n = int(TB[i, 6])
        if px > TB[i, 0] and py > TB[i, 1] and px < TB[i, 3] and py < TB[i, 4]:
            gzt = gz_at(TC[off, 0], TC[off, 1])
            for j in range(off, off + n):
                dc = capsule(px, py, pz - gzt, TC[j, 0], TC[j, 1], TC[j, 2], TC[j, 3], TC[j, 4], TC[j, 5], TC[j, 6])
                if dc < d: d = dc; m = 9
        else:
            cx = min(max(px, TB[i, 0]), TB[i, 3]); cy = min(max(py, TB[i, 1]), TB[i, 4])
            dd = math.sqrt((px - cx) ** 2 + (py - cy) ** 2) + 0.05
            if dd < d: d = dd; m = 0
        off += n
    df, mf = fence(px, py, pz, gz_at(px, py))
    if df < d: d = df; m = mf
    dw, mw = well(px, py, pz, gz_at(WELL[0], WELL[1]))
    if dw < d: d = dw; m = mw
    dc, mc = church(px, py, pz, CG)
    if dc < d: d = dc; m = mc
    return d, m

@njit(fastmath=True, cache=True)
def trace(ox, oy, oz, dx, dy, dz, tmax, H_, F_, TC, TB, HG, FG, CG):
    t = 0.3
    for it in range(5000):
        px = ox + dx * t; py = oy + dy * t; pz = oz + dz * t
        det = 3 if t < 600.0 else 2
        h = height(px, py, det)
        if pz < h:
            a = t - max(0.2, t * 0.004) * 2.0; b = t
            for k in range(10):
                mm = 0.5 * (a + b)
                if oz + dz * mm < height(ox + dx * mm, oy + dy * mm, det): b = mm
                else: a = mm
            return b, 1
        ds, ms = scene(px, py, pz, H_, F_, TC, TB, HG, FG, CG) if t < 1300.0 else (1e9, 0)
        if ds < 0.003 + t * 0.0004 and ms > 0:
            return t, 10 + ms
        stp = min(ds if ds < 1e8 else 1e9, max(0.15 + t * (0.002 if t < 1200.0 else 0.0045), (pz - h) * 0.4))
        t += max(stp, 0.004 + t * 0.0002)
        if t > tmax or pz > 400.0: return -1.0, -1
    return -1.0, -1

@njit(fastmath=True, inline='always', cache=True)
def ground_normal(x, y, e):
    hx = height(x + e, y, 3) - height(x - e, y, 3)
    hy = height(x, y + e, 3) - height(x, y - e, 3)
    nx = -hx; ny = -hy; nz = 2 * e
    n = math.sqrt(nx * nx + ny * ny + nz * nz)
    return nx / n, ny / n, nz / n

@njit(fastmath=True, cache=True)
def soft_shadow(px, py, pz, lx, ly, lz, maxt, H_, F_, TC, TB, HG, FG, CG):
    t = 0.15; res = 1.0
    for it in range(90):
        qx = px + lx * t; qy = py + ly * t; qz = pz + lz * t
        h = height(qx, qy, 2)
        if qz < h: return 0.0
        ds, ms = scene(qx, qy, qz, H_, F_, TC, TB, HG, FG, CG)
        if ms > 0:
            if ds < 0.002: return 0.0
            res = min(res, 10.0 * ds / t)
        t += max(0.08, min(ds, 4.0 + t * 0.05))
        if t > maxt: break
    return max(0.0, min(1.0, res))

@njit(fastmath=True, cache=True)
def ao(px, py, pz, nx, ny, nz, H_, F_, TC, TB, HG, FG, CG):
    occ = 0.0; w = 1.0
    for i in range(1, 6):
        hh = 0.18 * i
        qx = px + nx * hh; qy = py + ny * hh; qz = pz + nz * hh
        ds, ms = scene(qx, qy, qz, H_, F_, TC, TB, HG, FG, CG)
        if ms == 0: ds = 1e3
        dg = qz - height(qx, qy, 3)
        occ += (hh - min(ds, dg)) * w; w *= 0.7
    return max(0.0, min(1.0, 1.0 - 1.6 * occ))

@njit(parallel=True, fastmath=True, cache=True)
def render(cam, fw, rt, up, fov, W, H, ss, moon, west, H_, F_, TC, TB, HG, FG, CG, WL, RD, PT,
           A, C, W0, W1, W2, E, M, S, depth):
    k = (H / 2) / math.tan(fov / 2)
    for j in prange(H):
        for i in range(W):
            acc = np.zeros(18); dp = 0.0; nsky = 0; mat = 0.0
            for sj in range(ss):
                for si in range(ss):
                    X = (i + (si + 0.5) / ss - W / 2) / k; Y = -(j + (sj + 0.5) / ss - H / 2) / k
                    dx = fw[0] + X * rt[0] + Y * up[0]; dy = fw[1] + X * rt[1] + Y * up[1]; dz = fw[2] + X * rt[2] + Y * up[2]
                    n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
                    t, kind = trace(cam[0], cam[1], cam[2], dx, dy, dz, 6000.0, H_, F_, TC, TB, HG, FG, CG)
                    if t < 0:
                        nsky += 1; continue
                    px = cam[0] + dx * t; py = cam[1] + dy * t; pz = cam[2] + dz * t
                    dp += t
                    # normal and material
                    if kind == 1:
                        nx, ny, nz = ground_normal(px, py, max(0.05, t * 0.002)); mt = 1
                    else:
                        e = max(0.003, t * 0.0005)
                        d0 = scene(px + e, py, pz, H_, F_, TC, TB, HG, FG, CG)[0] - scene(px - e, py, pz, H_, F_, TC, TB, HG, FG, CG)[0]
                        d1 = scene(px, py + e, pz, H_, F_, TC, TB, HG, FG, CG)[0] - scene(px, py - e, pz, H_, F_, TC, TB, HG, FG, CG)[0]
                        d2 = scene(px, py, pz + e, H_, F_, TC, TB, HG, FG, CG)[0] - scene(px, py, pz - e, H_, F_, TC, TB, HG, FG, CG)[0]
                        nn = math.sqrt(d0 * d0 + d1 * d1 + d2 * d2) + 1e-12
                        nx = d0 / nn; ny = d1 / nn; nz = d2 / nn
                        mt = kind - 10
                    # albedo
                    win = 0.0; bar = 0.0; cur = 1.0; grp = 0
                    if mt == 1:            # snow
                        ar, ag, ab = 0.86, 0.89, 0.95
                        if kind == 1 and t > 600.0:
                            bk = belts(px, py)
                            if bk > 0.05:
                                kb = min(1.0, bk * 2.0) * (0.7 + 0.3 * vn(px / 2.5, py / 2.5, 43))
                                ar = ar * (1 - kb) + 0.06 * kb; ag = ag * (1 - kb) + 0.05 * kb; ab = ab * (1 - kb) + 0.05 * kb
                        if kind == 1 and t > 800.0:
                            # the forest: dark crowns with snow caught in them
                            fk = forest(px, py)
                            if fk > 0.02:
                                kk = min(1.0, fk * 1.6) * (0.72 + 0.28 * vn(px / 3.0, py / 3.0, 29))
                                ar = ar * (1 - kk) + 0.05 * kk; ag = ag * (1 - kk) + 0.06 * kk; ab = ab * (1 - kk) + 0.07 * kk
                        if kind == 1:
                            # wind drifts and sastrugi; the trodden road with two ruts; the path to the hero хата
                            dr = fbm(px / 3.0 + py / 9.0, py / 3.0, 3, 41)
                            f = 0.93 + 0.07 * dr
                            rd = seg_dist(px, py, RD)
                            if rd < 2.2:
                                rut = math.exp(-((rd - 0.8) / 0.18) ** 2)
                                f *= 0.86 - 0.18 * rut + 0.05 * vn(px * 4.0, py * 4.0, 7)
                            pd = seg_dist(px, py, PT)
                            if pd < 0.7:
                                fp = vn(px * 3.3, py * 3.3, 11)
                                f *= 0.84 - 0.12 * max(0.0, fp - 0.55) * 4.0
                            ar *= f; ag *= f; ab *= f
                    elif mt == 2:          # white-wash
                        ar, ag, ab = 0.86, 0.86, 0.84
                        # windows on the front walls
                        for h in range(H_.shape[0]):
                            hx = H_[h, 0]; hy = H_[h, 1]
                            if abs(px - hx) < 8.0 and abs(py - hy) < 8.0:
                                rot = H_[h, 2]
                                u = (px - hx) * math.cos(rot) - (py - hy) * math.sin(rot)
                                v = -((px - hx) * math.sin(rot) + (py - hy) * math.cos(rot))
                                wv, bb, cc = window_at(u, v, pz - HG[h], H_[h, 3], H_[h, 4])
                                if wv > 0:
                                    win = 1.0; bar = bb; cur = cc; grp = int(H_[h, 6])
                        if (px - CHX) ** 2 + (py - CHY) ** 2 < 900.0:
                            ar, ag, ab = 0.30, 0.25, 0.20      # the church's dark timber
                            # tall narrow windows lit warm on the walls facing the camera (the evening service)
                            if nx * (-CHX) + ny * (-CHY) > 0.3 * math.sqrt(CHX * CHX + CHY * CHY):
                                lz = pz - CG
                                along = px * 0.5 - py * 0.866 if abs(nx) < 0.7 else py
                                fr = (along * 0.55) % 1.0
                                if (lz > 3.0 and lz < 6.0 and abs(fr - 0.5) < 0.16) or (lz > 9.5 and lz < 12.5 and abs(fr - 0.5) < 0.12):
                                    win = 1.0; bar = 0.0; cur = 0.8; grp = 0
                    elif mt == 3:          # thatch, wood
                        ar, ag, ab = 0.16, 0.11, 0.07
                    elif mt == 4:          # spruce needles; snow on what faces up
                        ar, ag, ab = 0.035, 0.055, 0.04
                        if nz > 0.25 + 0.3 * vn(px * 3.0, py * 3.0 + pz * 2.0, 3): ar, ag, ab = 0.78, 0.82, 0.90
                    elif mt == 6:          # the призьба (clay), snow on top
                        ar, ag, ab = 0.30, 0.20, 0.14
                        if nz > 0.6: ar, ag, ab = 0.84, 0.87, 0.93
                    elif mt == 7:          # carved window frames, painted blue
                        ar, ag, ab = 0.16, 0.30, 0.55
                        if nz > 0.7: ar, ag, ab = 0.84, 0.87, 0.93
                    elif mt == 8:          # the church's domes (dark shingles), snow on top
                        ar, ag, ab = 0.10, 0.10, 0.11
                        if nz > 0.55: ar, ag, ab = 0.80, 0.84, 0.92
                    else:                  # bare branches; a line of snow on top
                        ar, ag, ab = 0.06, 0.045, 0.035
                        if nz > 0.55: ar, ag, ab = 0.70, 0.74, 0.82
                    if ar > 0.69 and ab > 0.8: mat += 1.0
                    if win > 0:
                        # the glass: warm room light behind lace; dark glazing bars
                        g = (1.0 - bar) * cur
                        acc[15] += 1.0 * g; acc[16] += 0.50 * g; acc[17] += 0.16 * g
                        ar, ag, ab = 0.02, 0.02, 0.02
                    # ambient: the twilight sky (blue from above), a faint warm glow from the west, + AO
                    oc = ao(px, py, pz, nx, ny, nz, H_, F_, TC, TB, HG, FG, CG) if t < 400.0 else 1.0
                    sky = (0.55 + 0.45 * nz) * oc
                    wg = max(0.0, nx * west[0] + ny * west[1] + nz * west[2]) * oc
                    acc[0] += ar * (0.020 * sky + 0.022 * wg); acc[1] += ag * (0.026 * sky + 0.015 * wg); acc[2] += ab * (0.046 * sky + 0.016 * wg)
                    # the Moon (unit), shadowed
                    mu = nx * moon[0] + ny * moon[1] + nz * moon[2]
                    if mu > 0 and t < 1500.0:
                        sh = soft_shadow(px + nx * 0.05, py + ny * 0.05, pz + nz * 0.05, moon[0], moon[1], moon[2], 300.0, H_, F_, TC, TB, HG, FG, CG)
                        acc[3] += ar * mu * sh; acc[4] += ag * mu * sh; acc[5] += ab * mu * sh
                    # the windows' light: a point light just outside each lit window
                    if t < 700.0:
                        for h in range(WL.shape[0]):
                            lx = WL[h, 0] - px; ly = WL[h, 1] - py; lz = WL[h, 2] - pz
                            d2 = lx * lx + ly * ly + lz * lz
                            if d2 > 900.0: continue
                            dd = math.sqrt(d2) + 1e-6; lx /= dd; ly /= dd; lz /= dd
                            lam = nx * lx + ny * ly + nz * lz
                            if lam <= 0: continue
                            # the window faces out along (WL[3], WL[4]): light goes forward, not sideways
                            cone = max(0.0, -(lx * WL[h, 3] + ly * WL[h, 4]))
                            if cone <= 0: continue
                            sh = soft_shadow(px + nx * 0.04, py + ny * 0.04, pz + nz * 0.04, lx, ly, lz, dd - 0.15, H_, F_, TC, TB, HG, FG, CG) if dd > 0.6 else 1.0
                            I = lam * cone * sh / (d2 + 0.4)
                            g = int(WL[h, 5])
                            acc[6 + 3 * g] += ar * I; acc[7 + 3 * g] += ag * I; acc[8 + 3 * g] += ab * I
            ns = ss * ss
            for c in range(3):
                A[j, i, c] = acc[c] / ns; C[j, i, c] = acc[3 + c] / ns
                W0[j, i, c] = acc[6 + c] / ns; W1[j, i, c] = acc[9 + c] / ns; W2[j, i, c] = acc[12 + c] / ns
                E[j, i, c] = acc[15 + c] / ns
            M[j, i] = nsky / ns
            S[j, i] = mat / ns
            depth[j, i] = dp / max(1, ns - nsky)


def look(az, pitch, roll=0.0):
    a, p = math.radians(az), math.radians(pitch)
    fw = np.array([math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p)])
    rt = np.array([math.cos(a), -math.sin(a), 0.0]); up = np.cross(rt, fw)
    if roll:
        r = math.radians(roll); rt, up = rt * math.cos(r) + up * math.sin(r), -rt * math.sin(r) + up * math.cos(r)
    return fw, rt, up

def dirv(az, alt):
    a, e = math.radians(az), math.radians(alt)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])

PLATES = {
    # the main view: from the top of the slope over the village to the east-north-east (Capella high, the Moon rising)
    'village': dict(cam=(0.0, 0.0, 1.7), az=62.0, pitch=4.0, fov=64.0),
}

def ground_heights():
    HG = np.array([min(float(height(h[0] + a_, h[1] + b_, 3)) for a_ in (-5, 0, 5) for b_ in (-5, 0, 5)) - 0.15 for h in HOUSES])
    FG = np.array([float(height(f[0], f[1], 3)) - 0.1 for f in FIRS])
    CG = float(height(CHX, CHY, 2)) - 0.5
    return HG, FG, CG

def window_lights(HG):
    rows = []
    for h, g in zip(HOUSES, HG):
        x, y, rot, A, B, Hw, grp = h
        fx, fy = math.sin(rot), math.cos(rot)
        for i in range(3):
            wu = -A + A * 2 * (i + 1) / 4.0
            if i == 1: wu = -A * 0.55
            # local (u, v=-B-0.3) -> world
            v = -B - 0.35
            px = x + wu * math.cos(rot) + (-v) * math.sin(rot)
            py = y - wu * math.sin(rot) + (-v) * math.cos(rot)
            rows.append([px, py, g + 1.45, fx, fy, grp])
    return np.array(rows, np.float64)

def window_quads(HG):
    """every window's glass in world space: (house, i) -> centre, u-axis (along the wall), up, outward normal"""
    out = []
    for h, g in zip(HOUSES, HG):
        x, y, rot, A, B, Hw, grp = h
        for i in range(3):
            wu = -A + A * 2 * (i + 1) / 4.0
            if i == 1: wu = -A * 0.55
            v = -B - 0.002
            cx = x + wu * math.cos(rot) - v * math.sin(rot); cy = y - wu * math.sin(rot) - v * math.cos(rot)
            out.append([cx, cy, g + 1.45, math.cos(rot), -math.sin(rot), math.sin(rot), math.cos(rot)])
    return np.array(out)

def chimneys(HG):
    out = []
    for h, g in zip(HOUSES, HG):
        x, y, rot, A, B, Hw, grp = h
        ridge = Hw + (B + 0.6) * 1.05
        u, v = 1.3, 0.3                                   # the chimney in house coordinates (see hata)
        out.append([x + u * math.cos(rot) - v * math.sin(rot), y - u * math.sin(rot) - v * math.cos(rot), g + ridge + 1.15])
    return np.array(out)

if __name__ == '__main__':
    name, W, H, ss = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    p = PLATES[name]
    fw, rt, up = look(p['az'], p['pitch'])
    moon = dirv(54.5, 3.6)                 # the Moon at ~16:45, Kyiv, 24.12.2026 (astronomy-engine)
    west = dirv(232.0, 8.0)                # the glow over the sunset, behind the camera
    HG, FG, CG = ground_heights()
    WL = window_lights(HG)
    cam = np.array(p['cam'], float); cam[2] += float(height(cam[0], cam[1], 3))
    A = np.zeros((H, W, 3), np.float32); C = np.zeros_like(A); W0 = np.zeros_like(A); W1 = np.zeros_like(A); W2 = np.zeros_like(A); E = np.zeros_like(A)
    M = np.zeros((H, W), np.float32); S = np.zeros_like(M); depth = np.zeros_like(M)
    t0 = time.time()
    render(cam, fw, rt, up, math.radians(p['fov']), W, H, ss, moon, west, HOUSES, FIRS, TCAPS, TBOUNDS, HG, FG, CG, WL, ROAD, PATH,
           A, C, W0, W1, W2, E, M, S, depth)
    np.savez_compressed(os.path.join(WK, f'plate_{name}.npz'), A=A, C=C, W0=W0, W1=W1, W2=W2, E=E, M=M, S=S, depth=depth,
                        fw=fw, rt=rt, up=up, fov=p['fov'], moon=moon, cam=cam, W=W, H=H, chim=chimneys(HG), wins=window_quads(HG))
    print(name, W, H, ss, 'done', round(time.time() - t0), 's')

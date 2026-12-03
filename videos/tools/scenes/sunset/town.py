# The far bank for «Найраніший захід»: a sprite in the observer's angular frame (az, el), built once.
#   town.npy  float16 H x W x 4: premultiplied linear albedo + alpha
#   tid.npy   uint16 H x W: light ids (kind = id % 8: 0-4 a window, 5 the floodlit church, 6 the mast's red light, 7 a street lamp)
#   meta.json {az0, el1, res}: az at column 0, el at row 0 (deg), deg per texel
# Drawn with PIL at 2x in metres along the bank (x) and metres above the water (z), then averaged down.
#   python3 town.py
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import land as L

D = L.D_BANK * 1000.0            # m
HO = L.H_OBS * 1000.0
RES = 0.0045                      # deg per texel
AZ0, AZ1 = 118.0, 268.0
Z_LO, Z_HI = -1.0, 62.0           # metres above the water
SS = 2                            # supersampling
rng = np.random.default_rng(7)

def el_of(z): return math.degrees(math.atan((z - HO) / D))
EL1, EL0 = el_of(Z_HI), el_of(Z_LO)
NW = int((AZ1 - AZ0) / RES); NH = int((EL1 - EL0) / RES) + 2
MPX = math.radians(RES) * D       # metres per texel (along the bank)

def X(az): return (az - AZ0) / RES * SS          # px of an azimuth
def Y(z): return (EL1 - el_of(z)) / RES * SS     # px of a height
def XM(az, m): return X(az) + m / MPX * SS       # an azimuth plus metres

# ---------------------------------------------------------------- colours (linear albedo)
def lin(c): return tuple((v / 255.0) ** 2.2 for v in c)
PANEL = [lin(c) for c in ((168, 160, 150), (150, 150, 152), (182, 170, 150), (140, 146, 156), (200, 190, 175))]
WALL = [lin(c) for c in ((225, 215, 190), (205, 205, 200), (230, 200, 150), (180, 200, 215), (215, 185, 160))]
ROOF = [lin(c) for c in ((110, 50, 40), (70, 80, 90), (60, 90, 70), (120, 110, 100), (90, 60, 50))]
SNOW = lin((235, 240, 248))
GLASS = lin((24, 28, 34))
TREE = lin((48, 40, 34))
GOLD = lin((205, 160, 70))
DARK = lin((40, 40, 44))

class Canvas:
    def __init__(self, x0, x1):
        self.x0 = int(x0); self.w = int(x1 - x0) + 1
        self.col = Image.new('RGB', (self.w, NH * SS), (0, 0, 0))
        self.a = Image.new('L', (self.w, NH * SS), 0)
        self.i = Image.new('I', (self.w, NH * SS), 0)
        self.dc = ImageDraw.Draw(self.col); self.da = ImageDraw.Draw(self.a); self.di = ImageDraw.Draw(self.i)

    def poly(self, pts, c, lid=None, ids_only=False):
        p = [(x - self.x0, y) for x, y in pts]
        if not ids_only:
            self.dc.polygon(p, fill=tuple(int(v * 255) for v in c)); self.da.polygon(p, fill=255)
        if lid is not None: self.di.polygon(p, fill=int(lid))

    def rect(self, x0, y0, x1, y1, c, lid=None, ids_only=False):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c, lid, ids_only)

    def line(self, pts, c, w):
        p = [(x - self.x0, y) for x, y in pts]
        self.dc.line(p, fill=tuple(int(v * 255) for v in c), width=max(1, int(round(w)))); self.da.line(p, fill=255, width=max(1, int(round(w))))

    def ellipse(self, box, c, lid=None):
        b = (box[0] - self.x0, box[1], box[2] - self.x0, box[3])
        self.dc.ellipse(b, fill=tuple(int(v * 255) for v in c)); self.da.ellipse(b, fill=255)
        if lid is not None: self.di.ellipse(b, fill=int(lid))

def new_id(kind):
    return int(rng.integers(1, 8000)) * 8 + kind

PXM = SS / MPX       # px per metre horizontally
def zpx(m): return m * SS / (math.radians(RES) * D)   # px per metre vertically (same scale)

# ---------------------------------------------------------------- objects
def panel_block(cv, x, w, floors, col, snow=0.5):
    """a Soviet panel block: x = left px, w metres"""
    h = floors * 2.8 + 1.0; base = 1.5
    x1 = x + w * PXM
    cv.rect(x, Y(base + h), x1, Y(base), col)
    # roof: a parapet, machine rooms, antennas
    cv.rect(x, Y(base + h + 0.6), x1, Y(base + h), lin((90, 90, 92)))
    for k in range(int(w // 24) + 1):
        mx = x + (6 + 24 * k) * PXM
        if mx + 4 * PXM < x1: cv.rect(mx, Y(base + h + 3.0), mx + 4 * PXM, Y(base + h), lin((120, 118, 115)))
    for k in range(int(rng.integers(1, 4))):
        ax = x + rng.uniform(2, w - 2) * PXM
        cv.line([(ax, Y(base + h)), (ax, Y(base + h + rng.uniform(2.5, 4.5)))], DARK, 1.2 * SS / 2)
        cv.line([(ax - 0.8 * PXM, Y(base + h + 3.0)), (ax + 0.8 * PXM, Y(base + h + 3.0))], DARK, 1)
    # windows (3 m pitch, 2.8 m floors) and the balconies
    n = int(w / 3.0)
    off = (w - n * 3.0) / 2
    for f in range(floors):
        z0 = base + 0.9 + f * 2.8
        for k in range(n):
            wx = x + (off + k * 3.0 + 0.8) * PXM
            lid = new_id(int(rng.integers(0, 5)))
            cv.rect(wx, Y(z0 + 1.45), wx + 1.4 * PXM, Y(z0), GLASS, lid)
        # a balcony strip every few windows
        if f > 0:
            for k in range(0, n, 4):
                bx = x + (off + k * 3.0 + 0.2) * PXM
                cv.rect(bx, Y(z0 + 0.1), bx + 2.6 * PXM, Y(z0 - 0.9), tuple(v * 0.8 for v in col))
    # the entrances
    for k in range(0, n, 6):
        ex = x + (off + k * 3.0 + 0.6) * PXM
        cv.rect(ex, Y(base + 2.2), ex + 1.8 * PXM, Y(base), lin((60, 55, 50)), new_id(0) if rng.random() < 0.7 else None)

def house(cv, x, w, col, roof, snow):
    """a one-storey village house with a gable roof, a chimney (returned), a window or two"""
    wall_h = rng.uniform(2.8, 3.4); base = rng.uniform(2.0, 4.5)
    rh = w * rng.uniform(0.32, 0.45)
    x1 = x + w * PXM
    cv.rect(x, Y(base + wall_h), x1, Y(base), col)
    ov = 0.5 * PXM
    pts = [(x - ov, Y(base + wall_h)), ((x + x1) / 2, Y(base + wall_h + rh)), (x1 + ov, Y(base + wall_h))]
    cv.poly(pts, roof)
    if snow > 0.3:
        # snow on the roof: a lighter band along the slope
        s = 0.55
        cv.poly([pts[0], pts[1], pts[2], ((x1 + ov) - (x1 - x) * s * 0.1, Y(base + wall_h + rh * 0.25)), (x - ov + (x1 - x) * 0.05, Y(base + wall_h + rh * 0.25))],
                tuple(a * 0.35 + b * 0.65 for a, b in zip(roof, SNOW)))
    cx = x + w * rng.uniform(0.6, 0.78) * PXM
    cv.rect(cx, Y(base + wall_h + rh * 0.9), cx + 0.7 * PXM, Y(base + wall_h + rh * 0.2), lin((120, 70, 60)))
    for k in range(1 if w < 8 else 2):
        wx = x + (1.5 + k * (w - 3.8)) * PXM
        cv.rect(wx, Y(base + 2.3), wx + 1.1 * PXM, Y(base + 1.0), GLASS, new_id(int(rng.integers(0, 3))))
    return (cx + 0.35 * PXM, base + wall_h + rh * 0.9)

def bare_tree(cv, x, base, h, kind='oak'):
    """a leafless tree: recursive branches (an oak spreads, a poplar goes up)"""
    def br(x0, z0, ang, ln, wd, depth):
        x1 = x0 + math.sin(ang) * ln * PXM; z1 = z0 + math.cos(ang) * ln
        cv.line([(x0, Y(z0)), (x1, Y(z1))], TREE, max(1.0, wd * PXM))
        if depth == 0 or ln < 0.4: return
        n = 2 if kind == 'poplar' else int(rng.integers(2, 4))
        for i in range(n):
            if kind == 'poplar':
                a = ang + rng.normal(0, 0.18) + (0.15 if i else -0.15)
                k = rng.uniform(0.72, 0.86)
            elif kind == 'willow':
                a = ang + rng.uniform(-0.9, 0.9) + (0.35 if depth < 3 else 0)
                k = rng.uniform(0.62, 0.8)
            else:
                a = ang + rng.uniform(-0.75, 0.75)
                k = rng.uniform(0.6, 0.78)
            br(x1, z1, a, ln * k, wd * 0.62, depth - 1)
    trunk = h * (0.38 if kind != 'poplar' else 0.25)
    br(x, base, rng.normal(0, 0.05), trunk, h * 0.035, 7 if kind != 'poplar' else 8)

def church(cv, x, big=True):
    """an Ukrainian baroque church: the nave, the drum with a pear dome and a cross, a bell tower; floodlit at night"""
    s = 1.0 if big else 0.6
    base = 3.0
    w = 22 * s
    def M(m): return x + m * PXM
    c = lin((235, 228, 210))
    cv.rect(M(0), Y(base + 12 * s), M(w), Y(base), c)
    cv.poly([(M(-0.5), Y(base + 12 * s)), (M(w / 2), Y(base + 16 * s)), (M(w + 0.5), Y(base + 12 * s))], lin((70, 95, 80)))
    # the central drum, the dome (pear), the lantern, the cross
    dc = w / 2
    cv.rect(M(dc - 3.5 * s), Y(base + 22 * s), M(dc + 3.5 * s), Y(base + 12 * s), c)
    for k in range(3):
        wx = M(dc - 2.4 * s + k * 1.8 * s)
        cv.rect(wx, Y(base + 20.5 * s), wx + 0.8 * s * PXM, Y(base + 15.5 * s), GLASS, new_id(0))
    def dome(cx, z0, r, hgt, lid):
        pts = []
        for i in range(41):
            u = i / 40
            # pear: wide bottom, waist, onion top to a point
            prof = math.sin(math.pi * u) ** 0.8 * (1.0 + 0.25 * math.sin(math.pi * u * 0.9)) * (1 - 0.35 * u ** 3)
            pts.append((cx + (2 * u - 1) * 0 + 0, 0))
        poly = []
        n = 48
        for i in range(n + 1):
            v = i / n                         # 0 bottom → 1 top
            rr = r * (math.sin(math.pi * min(1.0, v * 1.15)) ** 0.7 * (1.12 - 0.5 * v) if v < 0.87 else r * 0.06 * (1 - (v - 0.87) / 0.13))
            poly.append((cx + rr * PXM, Y(z0 + v * hgt)))
        for i in range(n, -1, -1):
            v = i / n
            rr = r * (math.sin(math.pi * min(1.0, v * 1.15)) ** 0.7 * (1.12 - 0.5 * v) if v < 0.87 else r * 0.06 * (1 - (v - 0.87) / 0.13))
            poly.append((cx - rr * PXM, Y(z0 + v * hgt)))
        cv.poly(poly, GOLD, lid)
        top = z0 + hgt
        cv.line([(cx, Y(top)), (cx, Y(top + 2.6 * s))], GOLD, max(1, 0.3 * PXM))
        cv.line([(cx - 0.8 * s * PXM, Y(top + 1.9 * s)), (cx + 0.8 * s * PXM, Y(top + 1.9 * s))], GOLD, max(1, 0.25 * PXM))
        return top + 2.6 * s
    fl = new_id(5)
    dome(M(dc), base + 22 * s, 4.2 * s, 9.5 * s, fl)
    # two small domes on the corners
    for cxm in (2.5 * s, w - 2.5 * s):
        cv.rect(M(cxm - 1.6 * s), Y(base + 15 * s), M(cxm + 1.6 * s), Y(base + 12 * s), c)
        dome(M(cxm), base + 15 * s, 1.9 * s, 4.5 * s, fl)
    # the bell tower on the left, a little apart
    bx = -9 * s
    cv.rect(M(bx), Y(base + 18 * s), M(bx + 5 * s), Y(base), c)
    cv.rect(M(bx + 1.2 * s), Y(base + 16.5 * s), M(bx + 3.8 * s), Y(base + 12.5 * s), lin((30, 30, 34)))
    dome(M(bx + 2.5 * s), base + 18 * s, 2.6 * s, 6.5 * s, fl)

def water_tower(cv, x):
    base = 3.0
    def M(m): return x + m * PXM
    cv.rect(M(-1.2), Y(base + 18), M(1.2), Y(base), lin((150, 110, 90)))
    cv.poly([(M(-1.2), Y(base + 18)), (M(-4.2), Y(base + 20)), (M(4.2), Y(base + 20)), (M(1.2), Y(base + 18))], lin((120, 120, 120)))
    cv.rect(M(-4.2), Y(base + 25), M(4.2), Y(base + 20), lin((130, 130, 128)))
    cv.poly([(M(-4.4), Y(base + 25)), (M(0), Y(base + 27.5)), (M(4.4), Y(base + 25))], lin((90, 90, 90)))

def mast(cv, x, h=48.0):
    base = 3.0
    def M(m): return x + m * PXM
    w0, w1 = 3.0, 0.6
    for sgn in (-1, 1):
        cv.line([(M(sgn * w0 / 2), Y(base)), (M(sgn * w1 / 2), Y(base + h))], lin((90, 90, 95)), max(1, 0.25 * PXM))
    n = 14
    for i in range(n):
        z0 = base + h * i / n; z1 = base + h * (i + 1) / n
        a0 = w0 + (w1 - w0) * i / n; a1 = w0 + (w1 - w0) * (i + 1) / n
        cv.line([(M(-a0 / 2), Y(z0)), (M(a1 / 2), Y(z1))], lin((90, 90, 95)), 1)
        cv.line([(M(a0 / 2), Y(z0)), (M(-a1 / 2), Y(z1))], lin((90, 90, 95)), 1)
    # antenna panels near the top, the red lights (top and middle)
    cv.rect(M(-1.0), Y(base + h - 1.5), M(1.0), Y(base + h - 4.5), lin((180, 180, 180)))
    for z in (base + h + 0.4, base + h * 0.5):
        r = 0.7
        cv.ellipse((M(-r), Y(z + r), M(r), Y(z - r)), lin((120, 30, 30)), new_id(6))

def street_lamps(cv, az0, az1, step=32.0):
    x = X(az0)
    while x < X(az1):
        base = 2.5
        cv.line([(x, Y(base)), (x, Y(base + 8))], DARK, max(1, 0.18 * PXM))
        cv.line([(x, Y(base + 8)), (x + 1.2 * PXM, Y(base + 8.3))], DARK, max(1, 0.15 * PXM))
        r = 0.45
        cv.ellipse((x + 1.2 * PXM - r * PXM, Y(base + 8.2 + r), x + 1.2 * PXM + r * PXM, Y(base + 8.2 - r)), lin((200, 190, 160)), new_id(7))
        x += step * PXM * rng.uniform(0.85, 1.15)

def pylon(cv, x, h=26.0):
    base = 3.0
    def M(m): return x + m * PXM
    c = lin((80, 80, 85))
    cv.line([(M(-2.5), Y(base)), (M(-0.6), Y(base + h))], c, max(1, 0.2 * PXM))
    cv.line([(M(2.5), Y(base)), (M(0.6), Y(base + h))], c, max(1, 0.2 * PXM))
    for z, w in ((base + h * 0.72, 7.0), (base + h * 0.9, 5.0)):
        cv.line([(M(-w), Y(z)), (M(w), Y(z))], c, max(1, 0.25 * PXM))
    for i in range(8):
        z0 = base + h * i / 8; z1 = base + h * (i + 1) / 8
        a0 = 2.5 - 1.9 * i / 8; a1 = 2.5 - 1.9 * (i + 1) / 8
        cv.line([(M(-a0), Y(z0)), (M(a1), Y(z1))], c, 1)
    return [(M(-7.0), base + h * 0.72), (M(7.0), base + h * 0.72), (M(-5.0), base + h * 0.9), (M(5.0), base + h * 0.9)]

def wires(cv, a, b, sag=2.0):
    pts = []
    for i in range(41):
        u = i / 40
        pts.append((a[0] + (b[0] - a[0]) * u, Y(a[1] + (b[1] - a[1]) * u - sag * 4 * u * (1 - u))))
    cv.line(pts, DARK, 1)

def bank_line(cv, az0, az1, h0=2.0):
    """the bank itself: a low strip of land (with a little relief) under everything"""
    xs = np.arange(X(az0), X(az1), 8)
    top = [(x, Y(h0 + 1.2 * math.sin(x * 0.0013) + 0.8 * math.sin(x * 0.0071))) for x in xs]
    cv.poly(top + [(xs[-1], Y(-1.0)), (xs[0], Y(-1.0))], lin((52, 50, 46)))

def treeline(cv, az0, az1, density=0.25, hmin=6, hmax=16, kinds=('oak', 'willow', 'poplar')):
    x = X(az0)
    while x < X(az1):
        k = kinds[int(rng.integers(0, len(kinds)))]
        h = rng.uniform(hmin, hmax) * (1.5 if k == 'poplar' else 1.0)
        bare_tree(cv, x, rng.uniform(2.0, 4.0), h, k)
        x += rng.uniform(3, 12) / density * PXM * 0.25

# ---------------------------------------------------------------- the layout
def build():
    cv = Canvas(0, NW * SS)
    smokes = []
    # the bank under everything, except where the water runs to the horizon
    gap0, gap1 = L.GAP_AZ - L.GAP_W, L.GAP_AZ + L.GAP_W
    bank_line(cv, AZ0, gap0); bank_line(cv, gap1, AZ1)
    # trees behind the houses (drawn first)
    treeline(cv, 140.0, 196.0, 0.22, 7, 15)
    treeline(cv, 236.0, 262.0, 0.28, 7, 16)
    treeline(cv, 198.0, 229.0, 0.12, 8, 14, ('oak', 'poplar'))
    # a second row behind (hazier, smaller): blocks and trees
    x = X(204.0)
    while x < X(228.0):
        w = rng.uniform(25, 55)
        panel_block(cv, x, w, int(rng.choice([9, 12, 16])), tuple(v * 0.7 + 0.12 for v in PANEL[int(rng.integers(0, len(PANEL)))]))
        x += (w + rng.uniform(15, 60)) * PXM
    treeline(cv, 203.0, 228.5, 0.35, 8, 15)
    # the town (left of the sunset point): panel blocks of 5, 9 and 12 floors, a church near the gap
    x = X(203.0)
    while x < X(229.4):
        r = rng.random()
        if r < 0.45:
            fl = int(rng.choice([5, 9, 9, 12]))
            w = rng.uniform(28, 64)
            panel_block(cv, x, w, fl, PANEL[int(rng.integers(0, len(PANEL)))])
            x += (w + rng.uniform(3, 14)) * PXM
        elif r < 0.75:
            w = rng.uniform(7, 11)
            smokes.append(house(cv, x, w, WALL[int(rng.integers(0, len(WALL)))], ROOF[int(rng.integers(0, len(ROOF)))], 0.6))
            x += (w + rng.uniform(4, 10)) * PXM
        else:
            bare_tree(cv, x, 3.0, rng.uniform(9, 17), str(rng.choice(['oak', 'poplar', 'willow'])))
            x += rng.uniform(5, 10) * PXM
    water_tower(cv, X(212.5))
    # low trees and a few houses between the church and the channel (the Sun goes down behind them)
    x = X(230.6)
    while x < X(gap0 - 0.05):
        if rng.random() < 0.35:
            w = rng.uniform(6.5, 9); smokes.append(house(cv, x, w, WALL[int(rng.integers(0, len(WALL)))], ROOF[int(rng.integers(0, len(ROOF)))], 0.6))
            x += (w + rng.uniform(4, 9)) * PXM
        else:
            bare_tree(cv, x, 2.5, rng.uniform(5, 9), str(rng.choice(['oak', 'willow'])))
            x += rng.uniform(3, 7) * PXM
    church(cv, X(229.6), big=True)
    street_lamps(cv, 203.0, gap0 - 0.2, 30.0)
    # the village right of the gap: houses, gardens, poplars, a small church, the mast, a power line
    x = X(gap1 + 0.05)
    while x < X(262.0):
        if rng.random() < 0.6:
            w = rng.uniform(6.5, 10)
            smokes.append(house(cv, x, w, WALL[int(rng.integers(0, len(WALL)))], ROOF[int(rng.integers(0, len(ROOF)))], 0.6))
            x += (w + rng.uniform(8, 22)) * PXM
        else:
            bare_tree(cv, x, 3.0, rng.uniform(8, 18), str(rng.choice(['oak', 'poplar', 'willow'])))
            x += rng.uniform(4, 9) * PXM
    church(cv, X(246.5), big=False)
    mast(cv, X(240.2))
    street_lamps(cv, gap1 + 0.3, 255.0, 45.0)
    tops = [pylon(cv, X(a)) for a in np.arange(248.0, 266.0, 3.2)]
    for p, q in zip(tops, tops[1:]):
        for i in range(4): wires(cv, p[i], q[i], 2.5)
    # the south: villages along the bank (the noon shot), a pier
    x = X(150.0)
    while x < X(198.0):
        if rng.random() < 0.45:
            w = rng.uniform(6.5, 10)
            smokes.append(house(cv, x, w, WALL[int(rng.integers(0, len(WALL)))], ROOF[int(rng.integers(0, len(ROOF)))], 0.6))
            x += (w + rng.uniform(10, 40)) * PXM
        else:
            bare_tree(cv, x, 3.0, rng.uniform(8, 18), str(rng.choice(['oak', 'poplar', 'willow'])))
            x += rng.uniform(6, 20) * PXM
    church(cv, X(176.0), big=False)
    street_lamps(cv, 165.0, 190.0, 50.0)
    # the south-east (the sunrise): a village and trees, but nothing where the Sun comes up (az ~127)
    x = X(129.2)
    while x < X(150.0):
        if rng.random() < 0.4:
            w = rng.uniform(6.5, 10)
            smokes.append(house(cv, x, w, WALL[int(rng.integers(0, len(WALL)))], ROOF[int(rng.integers(0, len(ROOF)))], 0.6))
            x += (w + rng.uniform(10, 30)) * PXM
        else:
            bare_tree(cv, x, 3.0, rng.uniform(8, 18), str(rng.choice(['oak', 'poplar', 'willow'])))
            x += rng.uniform(6, 16) * PXM
    treeline(cv, 119.0, 126.4, 0.2, 6, 14)
    # ---- down to 1x
    col = np.asarray(cv.col, np.float32) / 255.0
    a = np.asarray(cv.a, np.float32) / 255.0
    ids = np.asarray(cv.i, np.int64)
    h2, w2 = a.shape
    h1, w1 = h2 // SS, w2 // SS
    col = col[:h1 * SS, :w1 * SS]; a = a[:h1 * SS, :w1 * SS]
    pm = (col * a[..., None]).reshape(h1, SS, w1, SS, 3).mean((1, 3))
    al = a.reshape(h1, SS, w1, SS).mean((1, 3))
    tid = ids[:h1 * SS:SS, :w1 * SS:SS].astype(np.uint16)
    # the lights: keep an id where any of the 2x2 had it
    for dy in range(SS):
        for dx in range(SS):
            sub = ids[dy:h1 * SS:SS, dx:w1 * SS:SS].astype(np.uint16)
            tid = np.where(tid == 0, sub, tid)
    out = np.concatenate([pm, al[..., None]], 2).astype(np.float16)
    os.makedirs(L.WORK, exist_ok=True)
    np.save(os.path.join(L.WORK, 'town.npy'), out)
    np.save(os.path.join(L.WORK, 'tid.npy'), tid)
    sm = [(AZ0 + (sx / SS) * RES, sz) for sx, sz in smokes]
    json.dump(dict(az0=AZ0, el1=EL1, res=RES, smokes=sm), open(os.path.join(L.WORK, 'town.json'), 'w'))
    prev = Image.fromarray((np.clip(pm / np.maximum(al[..., None], 1e-3), 0, 1) ** (1 / 2.2) * 255 * al[..., None] + 0).astype(np.uint8))
    return out.shape

def load():
    t = np.load(os.path.join(L.WORK, 'town.npy')).astype(np.float32)
    tid = np.load(os.path.join(L.WORK, 'tid.npy'))
    m = json.load(open(os.path.join(L.WORK, 'town.json')))
    return t, tid, m

if __name__ == '__main__':
    print(build())

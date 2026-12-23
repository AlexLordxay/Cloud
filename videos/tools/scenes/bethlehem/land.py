# «Віфлеємська зоря» — the land round the camera as a 360° panorama (the camera only turns): a terraced hillside east of
# old Bethlehem (31.70° N, 35.20° E), seen from 1.6 m.
#   west (the hook, the 2 BC conjunction): a slope of olive terraces falls to a valley; on the next ridge, 0.7–1.2 km off,
#     the little town — flat-roofed stone houses, lamp-lit doors and windows; cypresses; the Judean hills behind, hazier
#   east (the comet, 5 BC, before dawn): the hills fall away to the Dead Sea rift; the mountains of Moab far off
# Saves work/bethlehem/pano.npz: A (land alpha), KIND (1 ground, 2 tree, 3 house, 4 far hills), DIST (m), NZ (light from the
# sky), CAP (sunlit/skylit tops: lighter stone edges, leaf tops), LIT (warm lamp light), plus the grid.
#   python3 land.py
import math, os
import numpy as np
import cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'bethlehem'); os.makedirs(WK, exist_ok=True)
RES = 0.025
AZ0, AZSPAN = 0.0, 360.0
ALT0, ALT1 = -24.0, 16.0
PW, PH = int(AZSPAN / RES), int((ALT1 - ALT0) / RES)
EYE = 1.6
def col_of(az): return ((az - AZ0) % 360.0) / RES
def row_of(alt): return (ALT1 - alt) / RES
def lerp_(a, b, k): return a + (b - a) * min(1.0, max(0.0, k))

# ---------------------------------------------------------------- sprites (drawn big, scaled down)
def olive_sprite(seed, Hs=900):
    """an old olive tree: a short gnarled trunk splitting in two or three, a broad ragged crown of leaf clusters"""
    r = np.random.default_rng(seed)
    Ws = int(Hs * 1.25)
    A = Image.new('L', (Ws, Hs), 0); T = Image.new('L', (Ws, Hs), 0)
    da, dt = ImageDraw.Draw(A), ImageDraw.Draw(T)
    cx = Ws / 2
    # trunk: two or three twisted stems
    for k in range(int(r.integers(2, 4))):
        x0 = cx + r.uniform(-Ws * 0.03, Ws * 0.03); pts = []
        x1 = cx + r.uniform(-Ws * 0.22, Ws * 0.22)
        for s in np.linspace(0, 1, 12):
            pts.append((x0 + (x1 - x0) * s + math.sin(s * 7 + k) * Ws * 0.015, Hs * (1 - s * 0.55)))
        for a_, b_ in zip(pts, pts[1:]):
            da.line([a_, b_], fill=255, width=max(2, int(Ws * (0.035 - 0.02 * (a_[1] < Hs * 0.6)))))
    # crown: many leaf clusters inside a lumpy dome
    cy = Hs * 0.38
    lobes = [(cx + r.uniform(-0.3, 0.3) * Ws, cy + r.uniform(-0.12, 0.1) * Hs, r.uniform(0.16, 0.26) * Ws) for _ in range(7)]
    for k in range(5200):
        lx, ly, lr = lobes[k % len(lobes)]
        ang = r.uniform(0, 2 * math.pi); rad = math.sqrt(r.uniform(0, 1)) ** 0.8
        x = lx + math.cos(ang) * rad * lr; y = ly + math.sin(ang) * rad * lr * 0.62
        s = Ws * r.uniform(0.004, 0.011)
        da.ellipse([x - s, y - s * 0.55, x + s, y + s * 0.55], fill=255)
        if math.sin(ang) < -0.35 and rad > 0.55 and r.random() < 0.35:     # the upper rim catches the sky light
            dt.ellipse([x - s, y - s * 0.55, x + s, y + s * 0.55], fill=int(r.uniform(60, 150)))
    # holes in the crown (olive crowns are open)
    for k in range(60):
        x = cx + r.uniform(-0.38, 0.38) * Ws; y = cy + r.uniform(-0.2, 0.22) * Hs; s = Ws * r.uniform(0.01, 0.025)
        da.ellipse([x - s, y - s * 0.6, x + s, y + s * 0.6], fill=0)
    a = np.asarray(A, np.float32) / 255; t = np.asarray(T, np.float32) / 255
    return a, t * a

def cypress_sprite(seed, Hs=1200):
    r = np.random.default_rng(seed)
    Ws = int(Hs * 0.22)
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    h = 1 - yy / Hs; x = (xx - Ws / 2) / (Ws / 2)
    prof = np.where(h < 0.06, 0.12, np.sin(np.clip((h - 0.02) / 0.98, 0, 1) * math.pi) ** 0.55 * (1 - h) ** 0.25)
    rag = 1 + 0.16 * np.sin(yy * 0.11 + np.sin(yy * 0.023) * 3) * np.sin(yy * 0.37 + xx * 0.2)
    a = (np.abs(x) < prof * rag).astype(np.float32)
    t = a * np.clip(-x, 0, 1) * 0.6                              # one side lighter
    return cv2.GaussianBlur(a, (0, 0), 1.0), cv2.GaussianBlur(t, (0, 0), 1.0)

def shrub_sprite(seed, Hs=200):
    """a low rounded shrub or a boulder: a lumpy dome"""
    r = np.random.default_rng(seed + 50)
    Ws = int(Hs * r.uniform(1.6, 2.4))
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    h = 1 - yy / Hs; x = (xx - Ws / 2) / (Ws / 2)
    prof = np.sqrt(np.clip(1 - x * x, 0, 1)) * (1 + 0.18 * np.sin(xx * 0.31 + seed) * np.sin(xx * 0.13))
    a = (h < prof).astype(np.float32)
    t = a * np.clip(h / np.maximum(prof, 1e-3) - 0.6, 0, 1) * 0.5
    return cv2.GaussianBlur(a, (0, 0), 1.0), cv2.GaussianBlur(t, (0, 0), 1.0)

def sheep_sprite(seed, Hs=120):
    """a sheep side-on: a woolly oval body, a small head, thin legs"""
    r = np.random.default_rng(seed + 90)
    Ws = int(Hs * 1.7)
    A = Image.new('L', (Ws, Hs), 0); d = ImageDraw.Draw(A)
    bw, bh = Ws * 0.62, Hs * 0.48; bx, by = Ws * 0.18, Hs * 0.18
    for k in range(40):
        x = bx + r.uniform(0, bw); y = by + r.uniform(0, bh); rr = Hs * r.uniform(0.08, 0.14)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    hx = Ws * (0.86 if r.random() < 0.5 else 0.10); d.ellipse([hx - Hs * 0.1, Hs * 0.22, hx + Hs * 0.1, Hs * 0.44], fill=200)
    for lx in (0.28, 0.4, 0.62, 0.74):
        d.line([(Ws * lx, by + bh), (Ws * lx, Hs * 0.98)], fill=180, width=max(1, int(Hs * 0.04)))
    a = np.asarray(A, np.float32) / 255
    return a, a * 0.6

def stone_sprite(seed, Hs=160):
    r = np.random.default_rng(seed + 130)
    Ws = int(Hs * r.uniform(1.2, 1.9))
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    x = (xx - Ws / 2) / (Ws / 2); h = 1 - yy / Hs
    prof = np.clip(1 - np.abs(x) ** r.uniform(1.6, 3.0), 0, 1) ** 0.5 * (1 + 0.08 * np.sin(xx * 0.4 + seed))
    a = (h < prof).astype(np.float32)
    t = a * np.clip(h / np.maximum(prof, 1e-3) - 0.55, 0, 1) * 0.9
    return cv2.GaussianBlur(a, (0, 0), 0.8), cv2.GaussianBlur(t, (0, 0), 0.8)

def house_sprite(seed, Hs=500):
    """a flat-roofed stone house seen from the east: the face towards us, a darker side, a parapet, small openings;
    returns alpha, tops (lighter stone), lamp light (doors/windows lit in some)"""
    r = np.random.default_rng(seed)
    w_front = r.uniform(1.0, 1.7); w_side = r.uniform(0.25, 0.6); hgt = 1.0
    Ws = int(Hs * (w_front + w_side) / hgt * 1.02)
    A = np.zeros((Hs, Ws), np.float32); T = np.zeros_like(A); L = np.zeros_like(A)
    fw = int(Hs * w_front / hgt); sw = Ws - fw
    A[int(Hs * 0.05):, :fw] = 1.0                                  # the face
    for x in range(sw):                                            # the side, in perspective (a slight slope)
        y0 = int(Hs * (0.05 + 0.08 * x / max(1, sw)))
        A[y0:, fw + x] = 1.0
    T[int(Hs * 0.05):int(Hs * 0.10), :fw] = 0.8                    # the lit parapet
    T[int(Hs * 0.10):, :fw] += 0.18                                # the face a little lighter than the side
    if r.random() < 0.35:                                          # a dome or a second storey
        cx = r.uniform(0.3, 0.7) * fw; rr = Hs * r.uniform(0.18, 0.28)
        yy, xx = np.ogrid[0:Hs, 0:Ws]
        dome = ((xx - cx) ** 2 + (yy - Hs * 0.05) ** 2 < rr * rr) & (yy < Hs * 0.05)
        A[dome] = 1.0; T[dome] = 0.35
    # openings: a door and a few windows; some of them lit
    for k in range(int(r.integers(1, 4))):
        ww = int(Hs * r.uniform(0.06, 0.10)); wh = int(Hs * r.uniform(0.09, 0.14))
        x0 = int(r.uniform(0.1, 0.85) * fw); y0 = int(r.uniform(0.3, 0.55) * Hs)
        lit = r.random() < 0.55
        A[y0:y0 + wh, x0:x0 + ww] = 1.0; T[y0:y0 + wh, x0:x0 + ww] = 0.0
        if lit: L[y0:y0 + wh, x0:x0 + ww] = r.uniform(0.5, 1.0)
    dw = int(Hs * 0.13); dx = int(r.uniform(0.15, 0.7) * fw)
    if r.random() < 0.6: L[int(Hs * 0.68):, dx:dx + dw] = r.uniform(0.3, 0.9)
    return cv2.GaussianBlur(A, (0, 0), 0.8), cv2.GaussianBlur(T, (0, 0), 0.8) * A, L

# ---------------------------------------------------------------- the panorama
def build():
    r = np.random.default_rng(1225)
    A = np.zeros((PH, PW), np.float32); DIST = np.full((PH, PW), 1e5, np.float32)
    KIND = np.zeros((PH, PW), np.uint8); CAP = np.zeros((PH, PW), np.float32); LIT = np.zeros((PH, PW), np.float32)
    NZ = np.ones((PH, PW), np.float32)
    alt_rows = ALT1 - (np.arange(PH) + 0.5) * RES
    az_cols = (AZ0 + (np.arange(PW) + 0.5) * RES) % 360
    azr = np.radians(az_cols)

    def wave(k, a, b, ph):
        return sum(np.sin(azr * (a + i * b) + ph + i * 1.7) / (i + 1) for i in range(k))

    def layer(top_alt, dist, kind, nz=0.8, tex=0.0, cap_band=0.0):
        """fill everything under the silhouette top_alt (per column) that is not nearer already"""
        m = alt_rows[:, None] < top_alt[None, :]
        m &= DIST > dist[None, :] if np.ndim(dist) else DIST > dist
        dd = np.broadcast_to(dist[None, :] if np.ndim(dist) else dist, A.shape)
        A[m] = 1.0; KIND[m] = kind; DIST[m] = dd[m]
        NZ[m] = nz
        if cap_band > 0:
            edge = np.clip(1 - (top_alt[None, :] - alt_rows[:, None]) / cap_band, 0, 1) * m
            CAP[:] = np.maximum(CAP, edge * 0.5)

    def h2alt(h, d): return np.degrees(np.arctan((h - EYE) / d))

    # far: the mountains of Moab across the rift (east), the Judean hills (west) — 25–40 km
    far_d = np.where(np.cos(azr - math.radians(95)) > 0, 38000.0, 22000.0)
    far_h = np.where(np.cos(azr - math.radians(95)) > 0, 1050 + 140 * wave(5, 2, 3.1, 0.4), 420 + 90 * wave(6, 3, 2.7, 1.1)) - 200
    layer(h2alt(far_h, far_d) - np.degrees(far_d / 6.371e6 / 2), far_d, 4, 0.7)
    # mid hills, 4–9 km (low in the east: the land falls to the rift)
    mid_d = 6500 + 2000 * wave(3, 1, 2.0, 0.2)
    mid_h = np.where(np.cos(azr - math.radians(95)) > 0.3, -60 + 50 * wave(4, 3, 2.3, 2.0), 90 + 45 * wave(5, 2, 3.3, 0.7))
    layer(h2alt(mid_h, mid_d), mid_d, 4, 0.75)
    # the town ridge (west, az 245–310): 0.7–1.3 km, ~35–55 m above the eye
    wmask = np.cos(azr - math.radians(278))
    ridge_d = np.where(wmask > 0.55, 900 + 250 * np.sin(azr * 5 + 0.3), 1800.0)
    ridge_h = np.where(wmask > 0.55, 38 + 9 * wave(4, 4, 3.0, 0.9) + 12 * np.clip((wmask - 0.55) / 0.45, 0, 1), 20 + 10 * wave(4, 3, 3.7, 0.1))
    layer(h2alt(ridge_h, ridge_d), ridge_d, 1, 0.85)
    # the near slope: the ground in front falls away (the valley between us and the town); terraces as bands
    near_d = np.where(wmask > 0.3, 160.0, 260.0)
    near_h = np.where(wmask > 0.3, -14 + 3 * wave(3, 5, 4.0, 0.4), -6 + 4 * wave(3, 4, 4.4, 1.3))
    layer(h2alt(near_h, near_d), near_d, 1, 0.9)
    # the ground right round us
    g = alt_rows < -0.3
    gd = EYE / np.tan(np.radians(np.clip(-alt_rows, 0.3, 89)))
    gm = g[:, None] & (DIST > gd[:, None])
    A[gm] = 1.0; KIND[gm] = 1
    DIST[:] = np.where(gm, gd[:, None], DIST)
    # rocky ground texture (light): small stones and soil patches, stronger close by
    tex = cv2.GaussianBlur(r.random((PH, PW)).astype(np.float32), (0, 0), 1.2)
    big = cv2.resize(cv2.GaussianBlur(r.random((PH // 16, PW // 16)).astype(np.float32), (0, 0), 1.5), (PW, PH))
    NZ[:] = np.where(KIND == 1, np.clip(0.78 + 0.35 * (tex - 0.5) * np.exp(-DIST / 60) + 0.25 * (big - 0.5), 0.4, 1.1), NZ)
    # terrace walls on the near slope: thin lighter lines of stone (horizontal bands of the slope)
    for k in range(0):                                               # (terrace lines dropped: they read as a stripe)
        dk = 40 + k * 22
        alt_k = -math.degrees(math.atan(EYE / dk)) + 0.25 * np.sin(azr * (3 + k) + k)
        rr_ = np.clip(row_of(alt_k).astype(int), 0, PH - 3)
        on = (KIND[rr_, np.arange(PW)] == 1) & (np.cos(azr - math.radians(278)) > -0.2) & (np.sin(azr * (40 + k * 7) + k) > -0.3)
        CAP[rr_[on], np.arange(PW)[on]] = 0.16; CAP[rr_[on] + 1, np.arange(PW)[on]] = 0.08

    def paste(a, cap, lit, az, foot_alt, top_alt, dist, kind, wfac=1.0):
        hp = (top_alt - foot_alt) / RES
        if hp < 2: return
        wp = max(2, int(hp * a.shape[1] / a.shape[0] * wfac)); hp = int(hp)
        aa = cv2.resize(a, (wp, hp), interpolation=cv2.INTER_AREA)
        cc = cv2.resize(cap, (wp, hp), interpolation=cv2.INTER_AREA)
        ll = cv2.resize(lit, (wp, hp), interpolation=cv2.INTER_AREA) if lit is not None else None
        cx = col_of(az); y1 = row_of(foot_alt)
        x0 = int(round(cx - wp / 2)); y0 = int(round(y1 - hp))
        X0, X1 = max(0, x0), min(PW, x0 + wp); Y0, Y1 = max(0, y0), min(PH, y0 + hp)
        if X1 <= X0 or Y1 <= Y0: return
        sa = aa[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; sc = cc[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        reg = (slice(Y0, Y1), slice(X0, X1))
        A[reg] = sa + A[reg] * (1 - sa)
        CAP[reg] = sc + CAP[reg] * (1 - sa)
        if ll is not None: LIT[reg] = ll[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] + LIT[reg] * (1 - sa)
        else: LIT[reg] = LIT[reg] * (1 - sa)
        m = sa > 0.35
        DIST[reg] = np.where(m, dist, DIST[reg]); KIND[reg] = np.where(m, kind, KIND[reg]); NZ[reg] = np.where(m, 0.8, NZ[reg])

    olives = [olive_sprite(s) for s in range(6)]
    cypr = [cypress_sprite(s) for s in range(4)]
    houses = [house_sprite(s) for s in range(24)]
    shrubs = [shrub_sprite(s) for s in range(8)]
    sheep = [sheep_sprite(s) for s in range(6)]
    stones = [stone_sprite(s) for s in range(10)]
    items = []
    # the town on the ridge (west): houses packed along the crest, climbing the slope, a few cypresses between
    rid = lambda az: (float(np.interp(az, az_cols, ridge_d)), float(np.interp(az, az_cols, ridge_h)))
    for k in range(95):
        az = r.uniform(262, 294) + r.normal(0, 1.5)
        d0, h0 = rid(az % 360)
        d = d0 * r.uniform(0.82, 1.0); hh = h0 - r.uniform(0, 14) * (1 - (d - d0 * 0.82) / (d0 * 0.18 + 1e-3))
        size = r.uniform(5.0, 9.0)
        items.append(('house', az, d, hh, size))
    for k in range(18):
        az = r.uniform(258, 298); d0, h0 = rid(az % 360)
        items.append(('cypress', az, d0 * r.uniform(0.85, 1.0), h0 - r.uniform(0, 8), r.uniform(9, 15)))
    # olive terraces on the near slope and round us (all directions; denser to the west)
    def clear_view(az, d):
        # keep the town and the sky over it free (west), and the Moon/comet side open enough (east)
        w = math.cos(math.radians(az - 278)); e = math.cos(math.radians(az - 100))
        if w > 0.93 and d < 400: return False
        if e > 0.97 and d < 150: return False
        return True
    n = 0
    while n < 230:
        az = r.uniform(0, 360) if r.random() < 0.5 else r.uniform(225, 335)
        d = r.uniform(25, 260) if r.random() < 0.75 else r.uniform(260, 650)
        if not clear_view(az, d): continue
        items.append(('olive', az, d, None, r.uniform(3.5, 6.5))); n += 1
    for az, d, h in ((246.0, 70, 13.0), (249.5, 95, 11.0), (311.0, 85, 12.5), (64.0, 60, 11.0), (131.0, 75, 12.0)):
        items.append(('cypress', az, d, None, h))
    for az, d, h in ((262.5, 55, 5.5), (265.5, 80, 4.8), (259.0, 40, 6.0), (293.0, 60, 5.2), (296.5, 45, 6.2), (290.5, 95, 4.5)):
        items.append(('olive', az, d, None, h))                     # framing the town and the star
    for k in range(1400):                                            # low shrubs (thorny burnet, sage) and boulders
        az = r.uniform(0, 360); d = 28 + (r.random() ** 1.5) * 900
        items.append(('shrub', az, d, None, r.uniform(0.35, 0.9)))
    for k in range(520):                                             # the far slope below the town: olive groves on terraces
        az = r.uniform(252, 304); d0, h0 = rid(az % 360)
        f = r.uniform(0.12, 0.92); d = lerp_(170, d0 * 0.95, f)
        hb = lerp_(-14, h0 - 4, f ** 0.8)
        items.append(('olive', az, d, hb, r.uniform(3.5, 6.0)))
    FIRE = (286.5, 118.0)                                             # the shepherds' fire (az, distance) on the slope
    # the shepherds' flock round the fire
    for k in range(22):
        items.append(('sheep', FIRE[0] + r.uniform(-4.5, 2.5), FIRE[1] + r.uniform(-10, 22), None, r.uniform(0.6, 0.8)))
    # a dry-stone terrace wall across the foreground
    path = [(232.0, 36.0), (248.0, 26.0), (262.0, 21.0), (276.0, 20.0), (290.0, 23.0), (306.0, 30.0), (322.0, 42.0)]
    for (a0, d0), (a1, d1) in zip(path, path[1:]):
        for q in np.linspace(0, 1, 60, endpoint=False):
            items.append(('stone', a0 + (a1 - a0) * q + r.normal(0, 0.15), d0 + (d1 - d0) * q + r.normal(0, 0.3), None, r.uniform(0.35, 0.8)))
    for k in range(260):                                             # loose stones close by
        items.append(('stone', r.uniform(0, 360), 6 + r.random() ** 1.3 * 60, None, r.uniform(0.12, 0.45)))
    items.sort(key=lambda q: -q[2])
    for kind, az, d, base_h, size in items:
        if base_h is None:
            base_h = -d * 0.06 if math.cos(math.radians(az - 278)) > 0.3 else -d * 0.02     # the slope falls to the west
        foot = math.degrees(math.atan((base_h - EYE) / d)); top = math.degrees(math.atan((base_h + size - EYE) / d))
        if kind == 'house':
            a, c, l = houses[r.integers(0, len(houses))]
            paste(a, c, l, az, foot, top, d, 3, r.uniform(0.9, 1.15))
        elif kind == 'olive':
            a, c = olives[r.integers(0, len(olives))]
            paste(a, c, None, az, foot, top, d, 2, r.uniform(0.85, 1.2))
        elif kind == 'sheep':
            a, c = sheep[r.integers(0, len(sheep))]
            paste(a, c, None, az, foot, top, d, 6, r.uniform(0.9, 1.1))
        elif kind == 'stone':
            a, c = stones[r.integers(0, len(stones))]
            paste(a, c, None, az, foot, top, d, 5, r.uniform(0.8, 1.4))
        elif kind == 'shrub':
            a, c = shrubs[r.integers(0, len(shrubs))]
            paste(a, c * 0.35, None, az, foot, top, d, 2 if r.random() < 0.8 else 5, r.uniform(0.8, 1.6))
        else:
            a, c = cypr[r.integers(0, len(cypr))]
            paste(a, c, None, az, foot, top, d, 2, r.uniform(0.8, 1.2))
    fa, fd = FIRE
    fh = -fd * 0.06
    fire_alt = math.degrees(math.atan((fh + 0.3 - EYE) / fd))
    # the fire's light on what stands round it: by angle from the fire as we see it (the land model is a set of layers,
    # so a 3D distance would light the wrong row), wider sideways than up and down, a little more below than above
    daz = ((az_cols[None, :] - fa + 180) % 360 - 180); dal = alt_rows[:, None] - fire_alt
    FL = np.exp(-(daz / 2.6) ** 2 - (dal / np.where(dal > 0, 0.8, 1.3)) ** 2) * (KIND > 0) * (KIND != 4)
    np.save(os.path.join(WK, 'fire.npy'), np.array([fa, fire_alt, fd]))
    np.savez_compressed(os.path.join(WK, 'pano.npz'), FL=FL.astype(np.float16), A=A.astype(np.float16), KIND=KIND, DIST=DIST.astype(np.float32),
                        NZ=NZ.astype(np.float16), CAP=CAP.astype(np.float16), LIT=LIT.astype(np.float16),
                        meta=np.array([AZ0, AZSPAN, ALT0, ALT1, RES]))
    prev = np.clip(A * (0.15 + 0.25 * (KIND == 1) * NZ + 0.5 * CAP + 0.1 * (KIND == 4)) + LIT, 0, 1)
    Image.fromarray((prev * 255).astype(np.uint8)).resize((PW // 4, PH // 4), Image.LANCZOS).save(os.path.join(WK, 'pano_preview.jpg'), quality=85)
    print('pano', PW, PH, len(items), 'items')

if __name__ == '__main__':
    build()

# «Перша зоря на Святвечір» — the land of the SKY shot as a panorama (the camera only turns, so one panorama serves
# every frame): a snowfield near Kyiv seen from 1.6 m, az 240° -> 100° (through the north), alt -22° … +20°.
#   * procedural spruces (drooping tiers of branches, needle fuzz, snow lying on the branches) as sprites, placed in 3D:
#     young spruces in the field, a big group in the west, a forest block in the east-north-east, a forest wall
#     at 0.9–1.6 km all round, and wooded hills at 4–6 km behind it (each farther layer hazier)
#   * the snow: wind drifts (normals for the shading), a trail of footprints out towards the forest, sparkle points
#   * a haystack in the snow; the warm windows of a far village in a gap of the forest (ENE)
# Saves work/firststar/pano.npz: A (land alpha), KIND (1 snow, 2 tree/hill, 3 haystack), DIST (m), NZ, NW (normal · up,
# normal · towards the western glow), CAP (snow on branches), GL (glint points), LIT (village lights), plus the grid.
#   python3 land.py
import math, os
import numpy as np
import cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'firststar'); os.makedirs(WK, exist_ok=True)
RES = 0.025                         # degrees per pixel
AZ0, AZSPAN = 240.0, 220.0          # 240° … 460° (= 100°)
ALT0, ALT1 = -22.0, 20.0
PW, PH = int(AZSPAN / RES), int((ALT1 - ALT0) / RES)
EYE = 1.6
SUN_AZ = 232.0                      # the Sun under the horizon in the south-west (the glow)

def col_of(az): return ((az - AZ0) % 360.0) / RES
def row_of(alt): return (ALT1 - alt) / RES

# ---------------------------------------------------------------- the spruce sprite
def spruce_sprite(seed, Hs=1500):
    """alpha and snow-on-branches (0..1) of one spruce, drawn big and scaled down (anti-aliased); width ~0.5 Hs"""
    r = np.random.default_rng(seed)
    Ws = int(Hs * 0.56)
    A = Image.new('L', (Ws, Hs), 0); Sn = Image.new('L', (Ws, Hs), 0)
    da, ds = ImageDraw.Draw(A), ImageDraw.Draw(Sn)
    cx = Ws / 2
    def Y(h): return Hs * (1 - h)                      # h: 0 at the foot … 1 at the tip
    # the trunk
    da.polygon([(cx - Ws * 0.018, Y(0.0)), (cx + Ws * 0.018, Y(0.0)), (cx + Ws * 0.004, Y(0.97)), (cx - Ws * 0.004, Y(0.97))], fill=255)
    Lmax = Ws * 0.47
    ntier = int(r.integers(30, 40))
    hs = np.sort(np.concatenate([np.linspace(0.07, 0.95, ntier) + r.normal(0, 0.006, ntier)]))[::-1]   # top first, so lower ones overlap
    for h in hs:
        for side in (-1, 1, -0.45, 0.45):
            if abs(side) < 1 and r.random() < 0.5: continue
            L = Lmax * (1 - h) ** 0.86 * r.uniform(0.82, 1.08) * abs(side) ** 0.5 + Ws * 0.015
            droop = r.uniform(0.22, 0.42) * L
            n = 14
            s = np.linspace(0, 1, n)
            xs = cx + np.sign(side) * s * L
            ys = Y(h) + droop * s ** 1.5 - (s > 0.75) * (s - 0.75) * droop * 0.5
            w0 = Ws * 0.022 * (1 - h * 0.4)
            for k in range(n - 1):
                w = max(1, int(w0 * (1 - s[k] * 0.75)))
                da.line([(xs[k], ys[k]), (xs[k + 1], ys[k + 1])], fill=255, width=w)
            # needle clusters hanging from the branch (a ragged lower edge)
            for k in range(int(L / (Ws * 0.012))):
                q = r.uniform(0.05, 1.0)
                x0 = cx + np.sign(side) * q * L; y0 = Y(h) + droop * q ** 1.5
                ln = Ws * r.uniform(0.012, 0.035) * (1 - 0.5 * q)
                ang = math.radians(r.uniform(60, 120))
                da.line([(x0, y0), (x0 + math.cos(ang) * ln * np.sign(side) * 0.4, y0 + math.sin(ang) * ln)], fill=255, width=max(1, int(Ws * 0.006)))
            # snow lying on top of the branch
            for k in range(int(r.integers(1, 5))):
                q = r.uniform(0.15, 0.85)
                x0 = cx + np.sign(side) * q * L; y0 = Y(h) + droop * q ** 1.5
                ew = Ws * r.uniform(0.02, 0.05) * (1 - 0.5 * q); eh = ew * r.uniform(0.25, 0.4)
                ds.ellipse([x0 - ew, y0 - eh * 1.6, x0 + ew, y0 + eh * 0.2], fill=int(r.uniform(150, 255)))
                da.ellipse([x0 - ew, y0 - eh * 1.6, x0 + ew, y0 + eh * 0.2], fill=255)
    # the leader at the tip
    da.line([(cx, Y(0.93)), (cx + r.normal(0, Ws * 0.004), Y(1.0))], fill=255, width=max(2, int(Ws * 0.008)))
    a = np.asarray(A, np.float32) / 255; sn = np.asarray(Sn, np.float32) / 255
    return a, sn * a

def stack_sprite(Hs=800):
    """a haystack (стіг): a tall rounded cone, slightly bulging low down, a pole at the top, snow lying on it"""
    Ws = int(Hs * 0.9)
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    h = 1 - yy / Hs; x = (xx - Ws / 2) / (Ws / 2)
    prof = np.where(h < 0.25, 0.86 + 0.14 * np.sin(h / 0.25 * math.pi / 2), np.clip(1.0 - (h - 0.25) / 0.68, 0, 1) ** 0.75)
    prof = prof * (1 + 0.025 * np.sin(yy * 0.21 + np.sin(xx * 0.05) * 3))
    body = (np.abs(x) < prof) & (h < 0.93)
    pole = (np.abs(x) < 0.014) & (h >= 0.85) & (h < 1.0)
    a = (body | pole).astype(np.float32)
    rng = np.random.default_rng(5)
    edge = 0.62 + 0.07 * np.sin(x * 7.0 + 1.0) + 0.04 * np.sin(x * 23.0) + 0.12 * np.abs(x) ** 1.5
    cap = (body & (h > edge)).astype(np.float32)
    # loose snow patches lower down, and a drift round the foot
    for _ in range(0):
        cxp, cyp = rng.uniform(-0.7, 0.7), rng.uniform(0.15, 0.6)
        m_ = ((x - cxp) / 0.07) ** 2 + ((h - cyp) / 0.025) ** 2 < 1
        cap = np.maximum(cap, (m_ & body).astype(np.float32) * rng.uniform(0.4, 0.9))
    cap = np.maximum(cap, (body & (h < 0.06 + 0.03 * np.sin(x * 11))).astype(np.float32) * 0.9)
    # hay texture in the alpha's own light: vertical streaks (kept in cap as a faint value)
    streak = (0.5 + 0.5 * np.sin(xx * 0.9 + np.sin(yy * 0.05) * 2.0)) * 0.12 * body
    cap = np.maximum(cap, streak)
    return cv2.GaussianBlur(a, (0, 0), 1.0), cv2.GaussianBlur(cap, (0, 0), 2.0)

# ---------------------------------------------------------------- the panorama
def build():
    r = np.random.default_rng(2024)
    A = np.zeros((PH, PW), np.float32); DIST = np.full((PH, PW), 1e5, np.float32)
    KIND = np.zeros((PH, PW), np.uint8); CAP = np.zeros((PH, PW), np.float32)
    alt_rows = ALT1 - (np.arange(PH) + 0.5) * RES
    az_cols = (AZ0 + (np.arange(PW) + 0.5) * RES) % 360
    # ground: everything below the horizon is snow at first
    ground = alt_rows < 0
    dist_g = np.where(ground, EYE / np.tan(np.radians(np.clip(-alt_rows, 0.01, 89))), 1e5).astype(np.float32)
    A[ground] = 1.0; KIND[ground] = 1; DIST[:] = dist_g[:, None]

    def paste(a, cap, az, foot_alt, top_alt, dist, kind=2, wfac=1.0):
        hp = (top_alt - foot_alt) / RES
        if hp < 2: return
        wp = max(2, int(hp * a.shape[1] / a.shape[0] * wfac))
        hp = int(hp)
        aa = cv2.resize(a, (wp, hp), interpolation=cv2.INTER_AREA)
        cc = cv2.resize(cap, (wp, hp), interpolation=cv2.INTER_AREA)
        cx = col_of(az); y1 = row_of(foot_alt)
        x0 = int(round(cx - wp / 2)); y0 = int(round(y1 - hp))
        X0, X1 = max(0, x0), min(PW, x0 + wp); Y0, Y1 = max(0, y0), min(PH, y0 + hp)
        if X1 <= X0 or Y1 <= Y0: return
        sa = aa[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; sc = cc[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        reg = (slice(Y0, Y1), slice(X0, X1))
        A[reg] = sa + A[reg] * (1 - sa)
        CAP[reg] = sc + CAP[reg] * (1 - sa)
        m = sa > 0.35
        DIST[reg] = np.where(m, dist, DIST[reg])
        KIND[reg] = np.where(m, kind, KIND[reg])

    sprites = [spruce_sprite(s) for s in range(8)]
    def tree(az, dist, hm, wfac=1.0, idx=None):
        a, c = sprites[r.integers(0, len(sprites)) if idx is None else idx]
        foot = -math.degrees(math.atan(EYE / dist)); top = math.degrees(math.atan((hm - EYE) / dist))
        paste(a, c, az, foot, top, dist, 2, wfac * r.uniform(0.85, 1.15))

    trees = []
    # far wooded hills (4–6 km): a ridge, its top a fringe of tiny spruce tips
    hill = np.zeros(PW, np.float32)
    for k in range(6): hill += np.sin(np.radians(az_cols) * (2 + k * 3.1) + k * 1.7) * (0.35 / (k + 1))
    hill_top = 1.25 + 1.5 * hill + 0.06 * np.abs(np.sin(az_cols * 140.0) * np.sin(az_cols * 61.0 + 0.4))
    hm = alt_rows[:, None] < hill_top[None, :]
    up = hm & (alt_rows[:, None] >= -0.02)
    A[up] = 1.0; KIND[up] = 2; DIST[up] = 5000.0
    # the forest wall at 0.9–1.6 km, all round except a gap towards the village (ENE)
    for row in range(6):
        d = 900 + row * 120 + r.uniform(-40, 40)
        n = int(2 * math.pi * d * (AZSPAN / 360) / 5.5)
        for az in np.sort((AZ0 + r.uniform(0, AZSPAN, n)) % 360):
            if 84 < az < 99 and d < 1500: continue
            trees.append((az, d * r.uniform(0.97, 1.03), r.uniform(15, 27)))
    # a forest block in the ENE (its edge from 380 m to 180 m), clear of the Moon's rising point (az ~50°)
    for k in range(700):
        az = r.uniform(62, 83); edge = lerp_(380, 180, (az - 62) / 21)
        trees.append((az, edge + r.uniform(0, 90), r.uniform(17, 26)))
    # a group of big spruces in the west (frames Vega), and one on the right of that view
    for az, d, h in ((258.0, 55, 15.5), (262.5, 70, 13.0), (255.0, 82, 16.0), (265.5, 95, 11.0), (251.0, 60, 14.0), (297.0, 85, 12.0), (300.5, 110, 9.0)):
        trees.append((az, d, h))
    for az, d, h in ((33.5, 46, 3.4), (35.2, 52, 2.6), (31.0, 61, 4.2), (66.0, 38, 2.2)):   # by the trail
        trees.append((az, d, h))
    for k in range(40):                                                        # young spruces in the field
        az = (AZ0 + r.uniform(0, AZSPAN)) % 360
        if 38 < az < 62: continue                                              # keep the Moon's spot clear
        trees.append((az, r.uniform(18, 140), r.uniform(1.4, 3.8)))
    trees.sort(key=lambda q: -q[1])
    for az, d, h in trees: tree(az, d, h)
    # the haystack (NNE)
    sa, sc = stack_sprite()
    if False: paste(sa, sc, 36.5, -math.degrees(math.atan(EYE / d)), math.degrees(math.atan((4.6 - EYE) / d)), d, 3, 1.0)
    # the snow: drifts (normals) on the ground plane
    gd = DIST
    a = np.radians(az_cols)[None, :]
    gx = gd * np.sin(a); gy = gd * np.cos(a)
    hx = (np.cos(gx * 0.11 + np.sin(gy * 0.07) * 2.0) * 0.11 * 0.5 + np.cos(gx * 0.9 + gy * 0.6) * 0.9 * 0.05 + np.cos(gx * 0.05 + gy * 0.23) * 0.05 * 0.3)
    hy = (np.cos(gy * 0.23 + gx * 0.05) * 0.23 * 0.3 + np.cos(gx * 0.9 + gy * 0.6) * 0.6 * 0.05 + np.cos(gx * 0.11 + np.sin(gy * 0.07) * 2.0) * np.cos(gy * 0.07) * 0.07 * 2.0 * 0.11 * 0.5)
    amp = 1.4 * np.exp(-gd / 32.0)                     # the relief fades with distance (no aliasing far off)
    nx, ny, nz = -hx * amp, -hy * amp, np.ones_like(hx)
    # the footprints: a trail from the camera out towards the forest at az 40°
    ta = math.radians(40.0); tx, ty = math.sin(ta), math.cos(ta)
    s = gx * tx + gy * ty; lat = gx * ty - gy * tx
    step = 0.72
    k = np.round(s / step); side = np.where(k % 2 == 0, 1.0, -1.0)
    ds = s - k * step; dl = lat - side * 0.14 - 0.25 * np.sin(s * 0.06)
    foot = ((ds / 0.17) ** 2 + (dl / 0.065) ** 2) < 1.0
    foot &= (s > 1.5) & (s < 400) & (KIND == 1) & False                 # no trail (author, 21.12)
    rim = (((ds / 0.22) ** 2 + (dl / 0.09) ** 2) < 1.0) & ~foot & (s > 1.5) & (s < 400) & (KIND == 1) & False
    near_ = np.exp(-gd / 90.0)
    nx = np.where(foot, nx - 0.35 * np.sign(ds) * near_, nx)
    AO = np.where(foot, 1 - 0.45 * near_ - 0.15, 1.0) * np.where(rim, 1 + 0.08 * near_, 1.0)
    nn = np.sqrt(nx * nx + ny * ny + nz * nz)
    NZ = (nz / nn).astype(np.float32)
    wa = math.radians(SUN_AZ)
    NW = (np.clip((nx * math.sin(wa) + ny * math.cos(wa)) / nn, 0, 1) * np.where(foot, 0.3, 1.0)).astype(np.float32)
    # glints: rare bright points in the near snow
    GL = ((r.random((PH, PW)) > 0.996) & (KIND == 1) & (gd < 40)).astype(np.float32) * r.uniform(0.3, 1.0, (PH, PW)).astype(np.float32)
    # the far village: warm windows in the gap (ENE), at 2.6 km
    LIT = np.zeros((PH, PW), np.float32)
    for k in range(14):
        az = r.uniform(86.0, 97.0); alt = r.uniform(0.04, 0.32)
        cv2.circle(LIT, (int(col_of(az)), int(row_of(alt))), 1, float(r.uniform(0.4, 1.0)), -1)
    np.savez_compressed(os.path.join(WK, 'pano.npz'), A=A.astype(np.float16), KIND=KIND, DIST=DIST.astype(np.float32),
                        NZ=NZ.astype(np.float16), NW=NW.astype(np.float16), CAP=CAP.astype(np.float16), GL=GL.astype(np.float16),
                        LIT=LIT.astype(np.float16), AO=AO.astype(np.float16), meta=np.array([AZ0, AZSPAN, ALT0, ALT1, RES]))
    prev = np.clip(A * (0.2 + 0.6 * (KIND == 1) * NZ ** 3 + 0.5 * CAP) + LIT, 0, 1)
    Image.fromarray((prev * 255).astype(np.uint8)).resize((PW // 4, PH // 4), Image.LANCZOS).save(os.path.join(WK, 'pano_preview.jpg'), quality=85)
    print('pano', PW, PH, len(trees), 'trees')

def lerp_(a, b, k): return a + (b - a) * min(1.0, max(0.0, k))

if __name__ == '__main__':
    build()

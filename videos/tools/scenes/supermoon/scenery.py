# «Суперповня» — the winter scenery for the drawn shots: bare deciduous trees and spruces grown procedurally
# (tapered trunks with a root flare, branches springing all along their parents at varied angles and thinning out
# into many fine twigs; spruces with drooping, ragged, snow-laden tiers), set in rows at several distances (the far
# rows paler and bluer in the haze), on snow with drifts and a mound of snow round every trunk.
# Masks are drawn 3x supersampled and averaged down, so every branch is smooth and tapered.
import math
import numpy as np
import cv2

SS = 3

class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.m = np.zeros((H * SS, W * SS), np.float32)
        self.snow = np.zeros((H * SS, W * SS), np.float32)
    def seg(self, p0, p1, r0, r1, val=1.0, target=None):
        """a tapered segment (a quad with round joints), radii in px"""
        t = self.m if target is None else target
        p0 = np.asarray(p0, float) * SS; p1 = np.asarray(p1, float) * SS
        d = p1 - p0; L = math.hypot(*d) + 1e-9; n = np.array([-d[1], d[0]]) / L
        r0 *= SS; r1 *= SS
        if max(r0, r1) < 0.7:
            cv2.line(t, tuple(np.int32(p0 * 4)), tuple(np.int32(p1 * 4)), val * max(0.25, (r0 + r1)), 1, cv2.LINE_AA, 2)
            return
        q = np.array([p0 + n * r0, p1 + n * r1, p1 - n * r1, p0 - n * r0])
        cv2.fillConvexPoly(t, np.int32(q * 4), val, cv2.LINE_AA, 2)
        if r1 > 0.8: cv2.circle(t, tuple(np.int32(p1 * 4)), int(r1 * 4), val, -1, cv2.LINE_AA, 2)
    def get(self):
        m = cv2.resize(self.m, (self.W, self.H), interpolation=cv2.INTER_AREA)
        s = cv2.resize(self.snow, (self.W, self.H), interpolation=cv2.INTER_AREA)
        return np.clip(m, 0, 1), np.clip(s, 0, 1)

def bare_tree(cv, x, y, h, rng, kind='oak'):
    """one deciduous tree h px tall standing at (x, y), grown like one: a single trunk, clean below, that forks at
    about half its height into two or three main limbs spreading out; each limb throws side branches outwards along
    its length and goes on as a thinner leader; the branches thin out into many fine twigs.
    kind: 'oak' (wide, crooked crown) or 'birch' (slender, the twigs hanging)"""
    w0 = h * (0.040 if kind == 'oak' else 0.026)
    jit = 0.07 if kind == 'oak' else 0.04
    def limb(p, ang, L, r0, r1, depth):
        """draw one limb as jittered tapered segments; -> its points and radii"""
        nseg = max(2, int(L / max(5.0, h * 0.025)))
        pts = [np.array(p, float)]; a = ang
        for i in range(nseg):
            a += rng.normal(0, jit * (1 + depth * 0.5))
            if kind == 'birch' and depth >= 3: a += 0.12 * math.copysign(1, a) * (i / nseg)
            pts.append(pts[-1] + np.array([math.sin(a), -math.cos(a)]) * (L / nseg))
        rs = [r0 + (r1 - r0) * i / nseg for i in range(nseg + 1)]
        for i in range(nseg):
            cv.seg(pts[i], pts[i + 1], rs[i], rs[i + 1])
        return pts, rs
    def grow(p, ang, L, r0, depth):
        r1 = r0 * (0.45 if depth < 3 else 0.30)
        pts, rs = limb(p, ang, L, r0, r1, depth)
        if depth >= 6 or r0 < 0.2: return
        n = {1: 5, 2: 5, 3: 4, 4: 4, 5: 3}[depth]
        side = 1 if rng.random() < 0.5 else -1
        ss = np.sort(rng.uniform(0.25, 0.9, n))
        for s_ in ss:
            i = min(len(pts) - 1, max(1, int(round(s_ * (len(pts) - 1)))))
            d = pts[i] - pts[i - 1]; ba = math.atan2(d[0], -d[1])
            # side branches go outwards: away from the limb, never back along it
            na = ba + side * rng.uniform(0.55, 1.05)
            side = -side
            grow(pts[i], na, L * (1 - s_ * 0.5) * rng.uniform(0.40, 0.62), rs[i] * rng.uniform(0.50, 0.68), depth + 1)
        # the leader goes on from the tip, thinner, keeping roughly the limb's direction
        d = pts[-1] - pts[-2]; ba = math.atan2(d[0], -d[1])
        grow(pts[-1], ba + rng.normal(0, 0.18), L * rng.uniform(0.42, 0.55), rs[-1], depth + 1)
    lean = rng.normal(0, 0.05)
    base = np.array([x, y], float)
    for s_ in (-1, 1):                                       # the root flare, half under the snow
        cv.seg(base + np.array([0, -w0 * 1.2]), base + np.array([s_ * w0 * 1.3, w0 * 0.1]), w0 * 0.75, w0 * 0.25)
    trunk_h = h * (0.42 if kind == 'oak' else 0.55)
    tpts, trs = limb(base, lean, trunk_h, w0, w0 * 0.72, 0)
    top = tpts[-1]
    # one short stub low on the trunk (an old cut branch), for character
    if kind == 'oak' and rng.random() < 0.7:
        i = len(tpts) // 2; sd = 1 if rng.random() < 0.5 else -1
        limb(tpts[i], lean + sd * 1.0, h * 0.05, trs[i] * 0.35, trs[i] * 0.2, 3)
    # the fork: two or three main limbs spreading out
    nm = 3 if kind == 'oak' else 2
    angs = sorted(rng.uniform(0.30, 0.75) * np.array([-1, 1, 0][:nm]) + rng.normal(0, 0.06, nm))
    for k, a in enumerate(angs):
        Lm = h * (0.50 if abs(a) < 0.2 else 0.46) * rng.uniform(0.85, 1.05)
        grow(top, lean + a, Lm, w0 * (0.62 if abs(a) < 0.2 else 0.55), 1)

def spruce(cv, x, y, h, rng):
    """a spruce h px tall: a dense crown of overlapping drooping tiers (each a solid skirt with a ragged, tufted lower
    edge), a thin spire at the top; a little snow along the upper edge of the tiers"""
    wmax = h * rng.uniform(0.21, 0.28)
    cv.seg((x, y + 2), (x, y - h), h * 0.020, h * 0.003)
    nt = int(14 + h / 9)
    for i in range(nt):
        f = i / (nt - 1)                                     # 0 at the bottom .. 1 at the top
        yy = y - h * (0.05 + 0.93 * f)
        L = (wmax * (1 - f) ** 0.95 + h * 0.012) * rng.uniform(0.85, 1.12)
        th = h * (0.05 + 0.03 * (1 - f))                     # how far the skirt hangs below its root
        for s in (-1, 1):
            sag = L * rng.uniform(0.35, 0.55)
            up = [(x, yy - th * 0.2)]
            for k in range(1, 7):
                g = k / 6
                up.append((x + s * L * g, yy + sag * g ** 1.6 - th * 0.15 * (1 - g)))
            low = []
            nk = max(4, int(L / 2.5))
            for k in range(nk, -1, -1):
                g = k / nk
                base = np.array([x + s * L * g, yy + sag * g ** 1.6 + th * (0.35 + 0.65 * (1 - g))])
                base[1] += rng.uniform(-0.25, 1.0) * th * 0.45 * (0.4 + g)     # ragged tufts
                low.append(tuple(base))
            poly = np.array(up + low) * SS
            cv2.fillPoly(cv.m, [np.int32(poly * 4)], 1.0, cv2.LINE_AA, 2)
            # a little snow on the outer part of every third tier's upper edge (not a stripe across the whole tree)
            if i % 4 == 0:
                sn = np.array(up[4:-1]) * SS
                cv2.polylines(cv.snow, [np.int32(sn * 4)], False, 1.0, max(1, int(min(h * 0.005, 3.0) * SS)), cv2.LINE_AA, 2)

def ground_profile(W, hy, seed):
    rng = np.random.default_rng(seed)
    xs = np.arange(W, dtype=np.float32)
    ph = rng.uniform(0, 6, 3)
    return hy + 16 * np.sin(xs / 230.0 + ph[0]) + 7 * np.sin(xs / 81.0 + ph[1]) + 3 * np.sin(xs / 29.0 + ph[2])

_CACHE = {}
def build(W, H, hy, seed, extra=None, scale=1.0):
    """rows of trees (far to near): -> list of (mask, snow, haze 0..1), the near ground profile"""
    key = (W, H, hy, seed, extra, scale)
    if key in _CACHE: return _CACHE[key]
    rng = np.random.default_rng(seed)
    rows = []
    for depth, (dy, hmin, hmax, n, haze) in enumerate(((-34, 22, 40, 120, 0.78), (-24, 40, 75, 36, 0.60), (-10, 75, 130, 18, 0.36), (6, 130, 200, 8, 0.14))):
        cv = Canvas(W, H)
        prof = ground_profile(W, hy + dy, seed + depth)
        xs = np.sort(rng.uniform(-40, W + 40, n))
        for x in xs:
            if extra and haze < 0.7 and abs(x - extra[0]) < extra[2] * 0.30: continue      # nothing right behind the near tree
            gy = float(prof[int(np.clip(x, 0, W - 1))]) + 4
            h = rng.uniform(hmin, hmax) * scale
            if rng.random() < 0.45: spruce(cv, x, gy, h * 1.1, rng)
            else: bare_tree(cv, x, gy, h, rng, 'birch' if rng.random() < 0.35 else 'oak')
        m, s = cv.get()
        rows.append((m, s, haze, prof))
    near = None
    if extra:
        cv = Canvas(W, H)
        ex, ey, eh, kind, eseed = extra
        bare_tree(cv, ex, ey, eh, np.random.default_rng(eseed), kind)
        near = cv.get()
    _CACHE[key] = (rows, ground_profile(W, hy + 10, seed + 7), near)
    return _CACHE[key]

def compose(img, hy, seed, sky_low, moon=None, extra=None, scale=1.0, snow_k=1.0):
    """lay the scenery over a linear sky image. sky_low: the sky's colour near the horizon (the haze);
    moon: (x, y, R) to let its glow bleed over the branches in front of it"""
    H, W = img.shape[:2]
    rows, gprof, near_tree = build(W, H, hy, seed, extra, scale)
    sky_low = np.asarray(sky_low, np.float32)
    dark = np.array([0.0025, 0.0028, 0.0045], np.float32)
    snowcol = np.array([0.030, 0.034, 0.052], np.float32) * snow_k
    yy = np.arange(H, dtype=np.float32)[:, None]
    for k, (m, s, haze, prof) in enumerate(rows):
        if prof is not None:
            # this row's own strip of snowy ground behind the trees (hazy like them)
            g = (yy > prof[None, :]).astype(np.float32)
            g = cv2.GaussianBlur(g, (0, 0), 0.7)
            gcol = snowcol * (1 - haze) + sky_low * haze * 1.1
            img[:] = img * (1 - g[..., None]) + gcol * g[..., None]
        col = dark * (1 - haze) + sky_low * haze * 0.85
        scol = snowcol * 0.55 * (1 - haze) + sky_low * haze * 0.95
        img[:] = img * (1 - m[..., None]) + col * m[..., None]
        img[:] = img * (1 - (s * m)[..., None] * 0.4) + scol * (s * m)[..., None] * 0.4
    # the near snow: a soft gradient, drifts catching the light, a mound round each near trunk
    g = (yy > gprof[None, :]).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), 1.0)
    rng = np.random.default_rng(seed + 3)
    tex = cv2.resize(rng.random((H // 24 + 2, W // 24 + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    depthf = np.clip((yy - gprof[None, :]) / 500.0, 0, 1)
    near = snowcol * (1.10 - 0.45 * depthf[..., None]) * (0.95 + 0.10 * tex[..., None])
    drift = np.zeros((H, W), np.float32)
    for k in range(3):
        y0 = float(gprof.mean()) + 90 + k * 150 + rng.uniform(-30, 30)
        xs = np.arange(W); yl = y0 + 40 * np.sin(xs / rng.uniform(300, 500) + rng.uniform(0, 6)) + 0.12 * (xs - W / 2) * rng.uniform(-1, 1)
        for x in range(0, W, 3): cv2.circle(drift, (x, int(yl[x])), 3, 1.0, -1)
    drift = cv2.GaussianBlur(drift, (0, 0), 9.0)
    near = near + drift[..., None] * snowcol * 0.12
    img[:] = img * (1 - g[..., None]) + near * g[..., None]
    if extra:
        ex, ey, eh = extra[:3]
        # the near tree's shadow: the Moon is behind it, so it runs down the snow towards us, a little to the left
        sh = np.zeros((H, W), np.float32)
        tip = (ex - 150, H + 60)
        cv2.fillConvexPoly(sh, np.int32(np.array([[ex - eh * 0.03, ey], [ex + eh * 0.03, ey], [tip[0] + 60, tip[1]], [tip[0] - 60, tip[1]]]) * 8), 1.0, cv2.LINE_AA, 3)
        cv2.ellipse(sh, (int((ex - 110) * 8), int((H - 60) * 8)), (int(eh * 0.30 * 8), int(eh * 0.12 * 8)), -15, 0, 360, 0.55, -1, cv2.LINE_AA, 3)
        sh = cv2.GaussianBlur(sh, (0, 0), 14.0)
        img[:] = img * (1 - 0.5 * (sh * g)[..., None])
        m, s_ = near_tree
        img[:] = img * (1 - m[..., None]) + dark * m[..., None]
        img[:] = img * (1 - (s_ * m)[..., None] * 0.6) + snowcol * 0.6 * (s_ * m)[..., None] * 0.6
        # snow heaped round the foot of the trunk (the colour of the snow there, a shade lighter on its crest)
        mound = np.zeros((H, W), np.float32)
        cv2.ellipse(mound, (int(ex * 8), int((ey + 8) * 8)), (int(eh * 0.085 * 8), int(eh * 0.030 * 8)), 0, 180, 360, 1.0, -1, cv2.LINE_AA, 3)
        mound = cv2.GaussianBlur(mound, (0, 0), 3.0)
        here = snowcol * (1.10 - 0.45 * min(1.0, max(0.0, (ey - float(gprof[int(ex)])) / 500.0))) * 1.06
        img[:] = img * (1 - mound[..., None]) + here * mound[..., None]
    if moon is not None:
        # the Moon's glow bleeds over whatever stands in front of it (the backlit edges light up)
        mx, my, R = moon
        d = np.sqrt((np.arange(W)[None, :] - mx) ** 2 + (yy - my) ** 2) / R
        glow = np.exp(-np.clip(d - 0.9, 0, None) / 0.18) * 0.05 + np.exp(-np.clip(d - 0.9, 0, None) / 0.7) * 0.012
        img += glow[..., None] * np.array([1.0, 0.6, 0.32], np.float32)

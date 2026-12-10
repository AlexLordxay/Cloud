# «Великий фільтр» — the seven steps as detailed little pictures (linear RGB layers with their own glow), drawn in a
# box of size s px centred at (x, y): a star with a planet, an RNA strand, a simple cell, a complex cell, a ball of
# cells, a brain, a ship leaving for the stars. Each draw(...) returns an RGB layer (H, W, 3) to add.
import math
import numpy as np
import cv2

SS = 4                                                      # sub-pixel bits for cv2 (x16)

def P(v): return int(round(v * 16))

def _new(H, W): return np.zeros((H, W, 3), np.float32)

def _glow(lay, k=0.8, r=10):
    return lay + cv2.GaussianBlur(lay, (0, 0), r) * k

def star_planet(H, W, x, y, s, t, on=1.0):
    lay = _new(H, W)
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    lay += (np.clip(s * 0.22 - d, 0, 1) * 1.6)[..., None] * np.array([1.0, 0.85, 0.5], np.float32)
    lay += (np.exp(-d / (s * 0.18)) * 0.5)[..., None] * np.array([1.0, 0.7, 0.35], np.float32)
    # the orbit and the little blue planet going round
    cv2.ellipse(lay, (P(x), P(y)), (P(s * 0.42), P(s * 0.16)), -15, 0, 360, (0.10, 0.16, 0.30), 2, cv2.LINE_AA, SS)
    a = t * 0.9
    px = x + s * 0.42 * math.cos(a) * math.cos(math.radians(-15)) - s * 0.16 * math.sin(a) * math.sin(math.radians(-15))
    py = y + s * 0.42 * math.cos(a) * math.sin(math.radians(-15)) + s * 0.16 * math.sin(a) * math.cos(math.radians(-15))
    cv2.circle(lay, (P(px), P(py)), P(s * 0.055), (0.15, 0.45, 1.0), -1, cv2.LINE_AA, SS)
    return lay * on

def rna(H, W, x, y, s, t, on=1.0):
    """a single strand twisting (the backbone), its bases sticking out in four colours"""
    lay = _new(H, W)
    cols = [(1.0, 0.35, 0.3), (0.3, 0.8, 1.0), (1.0, 0.85, 0.3), (0.4, 1.0, 0.5)]
    n = 60
    pts = []
    for i in range(n):
        f = i / (n - 1)
        yy_ = y - s * 0.45 + s * 0.9 * f
        xx_ = x + s * 0.22 * math.sin(f * 4 * math.pi + t * 1.5)
        pts.append((xx_, yy_))
    for i in range(0, n - 1):
        z = math.cos((i / (n - 1)) * 4 * math.pi + t * 1.5)
        c = 0.35 + 0.35 * (z + 1)
        cv2.line(lay, (P(pts[i][0]), P(pts[i][1])), (P(pts[i + 1][0]), P(pts[i + 1][1])), (0.8 * c, 0.8 * c, 0.95 * c), 3, cv2.LINE_AA, SS)
    for i in range(2, n - 2, 4):
        z = math.cos((i / (n - 1)) * 4 * math.pi + t * 1.5)
        x0, y0 = pts[i]; L = s * 0.16 * (0.6 + 0.4 * abs(z))
        c = np.array(cols[(i // 4) % 4]) * (0.4 + 0.3 * (z + 1))
        cv2.line(lay, (P(x0), P(y0)), (P(x0 + L * (1 if z > 0 else -1)), P(y0)), tuple(float(v) for v in c), 3, cv2.LINE_AA, SS)
        cv2.circle(lay, (P(x0 + L * (1 if z > 0 else -1)), P(y0)), P(4), tuple(float(v) for v in c), -1, cv2.LINE_AA, SS)
    return _glow(lay, 0.5, 6) * on

def simple_cell(H, W, x, y, s, t, on=1.0):
    """a rod-shaped prokaryote: a double membrane, a tangled DNA loop, ribosome dots, a whipping flagellum"""
    lay = _new(H, W)
    ang = 20 + 5 * math.sin(t * 0.8)
    cv2.ellipse(lay, (P(x), P(y)), (P(s * 0.36), P(s * 0.17)), ang, 0, 360, (0.05, 0.22, 0.12), -1, cv2.LINE_AA, SS)
    cv2.ellipse(lay, (P(x), P(y)), (P(s * 0.36), P(s * 0.17)), ang, 0, 360, (0.25, 0.9, 0.5), 3, cv2.LINE_AA, SS)
    cv2.ellipse(lay, (P(x), P(y)), (P(s * 0.33), P(s * 0.145)), ang, 0, 360, (0.12, 0.45, 0.25), 2, cv2.LINE_AA, SS)
    rng = np.random.default_rng(3)
    pts = [(x + s * 0.18 * math.cos(q) * math.cos(math.radians(ang)) - s * 0.07 * math.sin(q * 3) * math.sin(math.radians(ang)),
            y + s * 0.18 * math.cos(q) * math.sin(math.radians(ang)) + s * 0.07 * math.sin(q * 3) * math.cos(math.radians(ang))) for q in np.linspace(0, 2 * math.pi, 40)]
    cv2.polylines(lay, [np.int32(np.array(pts) * 16)], True, (0.6, 0.9, 1.0), 2, cv2.LINE_AA, SS)
    for _ in range(26):
        a_ = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, 1) ** 0.5
        dx = s * 0.28 * rr * math.cos(a_); dy = s * 0.11 * rr * math.sin(a_)
        c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        cv2.circle(lay, (P(x + dx * c - dy * s_), P(y + dx * s_ + dy * c)), P(2.2), (0.5, 0.95, 0.6), -1, cv2.LINE_AA, SS)
    # flagellum from the rear end
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    bx, by = x - s * 0.36 * c, y - s * 0.36 * s_
    fl = [(bx - s * 0.35 * f * c + s * 0.05 * math.sin(f * 12 - t * 8) * s_, by - s * 0.35 * f * s_ - s * 0.05 * math.sin(f * 12 - t * 8) * c) for f in np.linspace(0, 1, 30)]
    cv2.polylines(lay, [np.int32(np.array(fl) * 16)], False, (0.25, 0.8, 0.45), 2, cv2.LINE_AA, SS)
    return _glow(lay, 0.6, 7) * on

def complex_cell(H, W, x, y, s, t, on=1.0):
    """a eukaryote: a large membrane, a nucleus with a nucleolus, folded ER round it, mitochondria with cristae"""
    lay = _new(H, W)
    R = s * 0.40
    pts = [(x + R * (1 + 0.04 * math.sin(q * 5 + t)) * math.cos(q), y + R * (1 + 0.04 * math.sin(q * 5 + t)) * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 90)]
    cv2.fillPoly(lay, [np.int32(np.array(pts) * 16)], (0.10, 0.06, 0.14), cv2.LINE_AA, SS)
    cv2.polylines(lay, [np.int32(np.array(pts) * 16)], True, (0.85, 0.55, 1.0), 3, cv2.LINE_AA, SS)
    # the nucleus
    nx_, ny_ = x - s * 0.04, y + s * 0.02
    cv2.circle(lay, (P(nx_), P(ny_)), P(s * 0.15), (0.30, 0.12, 0.45), -1, cv2.LINE_AA, SS)
    cv2.circle(lay, (P(nx_), P(ny_)), P(s * 0.15), (0.9, 0.6, 1.0), 2, cv2.LINE_AA, SS)
    cv2.circle(lay, (P(nx_ + s * 0.03), P(ny_ - s * 0.02)), P(s * 0.05), (0.7, 0.35, 0.9), -1, cv2.LINE_AA, SS)
    # ER: folded arcs round the nucleus
    for k in range(4):
        r = s * (0.19 + 0.028 * k)
        cv2.ellipse(lay, (P(nx_), P(ny_)), (P(r), P(r * 0.95)), 0, 200 + k * 8, 330 - k * 6, (0.35, 0.5, 0.95), 2, cv2.LINE_AA, SS)
    # mitochondria: orange capsules with wavy inner folds
    for (dx, dy, a) in ((0.22, -0.18, 30), (0.24, 0.16, -20), (-0.22, 0.22, 60), (-0.2, -0.2, -40)):
        cx_, cy_ = x + s * dx, y + s * dy
        cv2.ellipse(lay, (P(cx_), P(cy_)), (P(s * 0.075), P(s * 0.035)), a, 0, 360, (0.45, 0.18, 0.04), -1, cv2.LINE_AA, SS)
        cv2.ellipse(lay, (P(cx_), P(cy_)), (P(s * 0.075), P(s * 0.035)), a, 0, 360, (1.0, 0.6, 0.2), 2, cv2.LINE_AA, SS)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        wv = [(cx_ + s * 0.06 * f * ca - s * 0.018 * math.sin(f * 14) * sa, cy_ + s * 0.06 * f * sa + s * 0.018 * math.sin(f * 14) * ca) for f in np.linspace(-1, 1, 20)]
        cv2.polylines(lay, [np.int32(np.array(wv) * 16)], False, (1.0, 0.75, 0.35), 1, cv2.LINE_AA, SS)
    return _glow(lay, 0.6, 8) * on

def multicell(H, W, x, y, s, t, on=1.0):
    """a ball of cells (like Volvox): many small green cells on a sphere, shaded, a few daughter balls inside"""
    lay = _new(H, W)
    R = s * 0.38
    rng = np.random.default_rng(5)
    n = 160
    v = rng.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
    a = t * 0.4
    rx = v[:, 0] * math.cos(a) + v[:, 2] * math.sin(a); rz = -v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)
    order = np.argsort(rz)
    cv2.circle(lay, (P(x), P(y)), P(R), (0.03, 0.08, 0.04), -1, cv2.LINE_AA, SS)
    for (dx, dy, r) in ((0.10, 0.05, 0.12), (-0.12, -0.06, 0.09), (0.02, -0.15, 0.08)):
        cv2.circle(lay, (P(x + s * dx), P(y + s * dy)), P(s * r), (0.10, 0.35, 0.12), -1, cv2.LINE_AA, SS)
    for i in order:
        z = rz[i]; sh = 0.35 + 0.65 * (z + 1) / 2
        cv2.circle(lay, (P(x + R * rx[i]), P(y + R * v[i, 1])), P(s * 0.028 * (0.7 + 0.3 * (z + 1) / 2)), (0.25 * sh, 0.95 * sh, 0.35 * sh), -1, cv2.LINE_AA, SS)
    return _glow(lay, 0.5, 6) * on

def brain(H, W, x, y, s, t, on=1.0):
    """a brain seen from the side: the cerebrum with the frontal lobe forward, the temporal lobe below, folds running
    along it in wavy bands, the striped cerebellum at the back, the brain stem; sparks of thought running through"""
    lay = _new(H, W)
    def shape(k, wob=0.0, ph=0.0):
        out = []
        for q in np.linspace(0, 2 * math.pi, 120, endpoint=False):
            # a rounded cerebrum, wider at the front (left), flatter underneath with the temporal lobe bulging
            rx = 0.40 + 0.04 * math.cos(q)
            ry = 0.27 + (0.03 if math.sin(q) > 0 else 0.0)
            bump = 0.05 * math.exp(-((q - 2.3) / 0.35) ** 2)       # the temporal lobe (lower front)
            r = 1 + wob * math.sin(q * 11 + ph)
            out.append((x + s * (rx + bump * 0.3) * k * r * math.cos(q), y + s * (ry + bump) * k * r * math.sin(q) - s * 0.03))
        return np.array(out)
    outer = shape(1.0)
    cv2.fillPoly(lay, [np.int32(outer * 16)], (0.14, 0.05, 0.11), cv2.LINE_AA, SS)
    # the cerebellum and the stem (back, below)
    cv2.ellipse(lay, (P(x + s * 0.24), P(y + s * 0.24)), (P(s * 0.14), P(s * 0.085)), -10, 0, 360, (0.12, 0.05, 0.10), -1, cv2.LINE_AA, SS)
    for k in range(4):
        cv2.ellipse(lay, (P(x + s * 0.24), P(y + s * 0.24)), (P(s * (0.13 - 0.025 * k)), P(s * (0.075 - 0.014 * k))), -10, 190, 350, (0.75, 0.40, 0.58), 2, cv2.LINE_AA, SS)
    cv2.line(lay, (P(x + s * 0.10), P(y + s * 0.22)), (P(x + s * 0.13), P(y + s * 0.42)), (0.75, 0.40, 0.58), 6, cv2.LINE_AA, SS)
    # folds: wavy bands following the outline inward
    for k, ph in ((0.82, 0.3), (0.64, 1.7), (0.46, 0.9), (0.28, 2.4)):
        cv2.polylines(lay, [np.int32(shape(k, 0.06, ph) * 16)], True, (0.85, 0.42, 0.65), 2, cv2.LINE_AA, SS)
    # the central and lateral grooves
    cv2.polylines(lay, [np.int32(np.array([(x + s * (0.02 + 0.03 * math.sin(f * 6)), y - s * 0.30 + s * 0.30 * f) for f in np.linspace(0, 1, 20)]) * 16)], False, (1.0, 0.6, 0.8), 2, cv2.LINE_AA, SS)
    cv2.polylines(lay, [np.int32(np.array([(x - s * 0.22 + s * 0.40 * f, y + s * 0.05 - s * 0.10 * f + s * 0.02 * math.sin(f * 9)) for f in np.linspace(0, 1, 24)]) * 16)], False, (1.0, 0.6, 0.8), 2, cv2.LINE_AA, SS)
    cv2.polylines(lay, [np.int32(outer * 16)], True, (1.0, 0.62, 0.82), 3, cv2.LINE_AA, SS)
    for k in range(8):                                       # sparks of thought
        f = ((t * 0.7 + k / 8) % 1.0)
        a_ = k * 0.8
        px, py = x - s * 0.05 + s * 0.30 * math.cos(a_) * f, y - s * 0.05 + s * 0.18 * math.sin(a_) * f
        cv2.circle(lay, (P(px), P(py)), P(3), (1.0, 0.95, 0.7), -1, cv2.LINE_AA, SS)
    return _glow(lay, 0.6, 8) * on

def ship(H, W, x, y, s, t, on=1.0):
    """leaving for the stars: a small bright ship climbing away with a long trail, stars ahead"""
    lay = _new(H, W)
    rng = np.random.default_rng(11)
    for _ in range(18):
        cv2.circle(lay, (P(x + s * rng.uniform(-0.45, 0.45)), P(y + s * rng.uniform(-0.45, 0.1))), P(rng.uniform(1, 2.5)), (0.8, 0.85, 1.0), -1, cv2.LINE_AA, SS)
    f = (t * 0.25) % 1.0
    hx, hy = x - s * 0.3 + s * 0.55 * f, y + s * 0.35 - s * 0.6 * f
    tr = [(hx - s * 0.35 * g, hy + s * 0.38 * g) for g in np.linspace(0, 1, 20)]
    for i in range(len(tr) - 1):
        c = (1 - i / len(tr)) ** 1.5
        cv2.line(lay, (P(tr[i][0]), P(tr[i][1])), (P(tr[i + 1][0]), P(tr[i + 1][1])), (0.4 * c, 0.75 * c, 1.0 * c), 3, cv2.LINE_AA, SS)
    cv2.circle(lay, (P(hx), P(hy)), P(5), (1.0, 1.0, 1.0), -1, cv2.LINE_AA, SS)
    return _glow(lay, 0.8, 8) * on

ICONS = [star_planet, rna, simple_cell, complex_cell, multicell, brain, ship]
NAMES = ['зоря і планета з водою', 'молекули, що копіюють себе', 'найпростіші клітини', 'складні клітини',
         'багатоклітинне життя', 'розум', 'вихід до інших зір']

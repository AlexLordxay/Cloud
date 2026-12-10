# «Перша зоря Святвечора» — the boy at the window, seen from outside through the glass: a silhouette in profile
# against the warm room, looking up at the sky, one palm pressed flat on the pane.
# Drawn from smooth curves (Catmull-Rom through hand-placed points) with a child's proportions: a big round skull,
# a small upturned nose, full lips, a soft chin, a short neck, a rolled sweater collar; short hair with a fuzzy edge
# of strands; a small hand (palm, four fingers, a thumb), the sleeve of the sweater.
# Everything in "head units" (crown to chin ~0.86), x forward (towards the glass's +u), y down; placed on the glass in
# metres (u across, z up) and rasterised into the window texture (S px per metre).
import math
import numpy as np
import cv2

# the head and the body, clockwise from the crown, facing +x
OUTLINE = [
    (0.00, 0.00), (0.14, 0.015), (0.26, 0.06), (0.345, 0.14), (0.39, 0.24), (0.405, 0.33), (0.41, 0.40),
    (0.395, 0.46), (0.405, 0.50), (0.43, 0.55), (0.458, 0.595), (0.468, 0.615), (0.46, 0.635), (0.44, 0.643),
    (0.425, 0.647), (0.428, 0.665), (0.443, 0.684), (0.428, 0.700), (0.438, 0.716), (0.428, 0.734), (0.408, 0.752),
    (0.413, 0.78), (0.40, 0.815), (0.37, 0.84), (0.31, 0.855), (0.22, 0.862), (0.155, 0.877), (0.125, 0.92),
    (0.117, 0.985), (0.13, 1.02), (0.20, 1.035), (0.24, 1.075), (0.275, 1.18), (0.31, 1.35), (0.33, 1.60),
    (0.34, 2.20), (0.34, 3.40), (-0.78, 3.40), (-0.76, 2.20), (-0.73, 1.55), (-0.66, 1.30), (-0.56, 1.15),
    (-0.42, 1.07), (-0.30, 1.03), (-0.262, 0.98), (-0.255, 0.92), (-0.27, 0.86), (-0.33, 0.78), (-0.40, 0.66),
    (-0.445, 0.52), (-0.452, 0.38), (-0.42, 0.24), (-0.34, 0.12), (-0.22, 0.04), (-0.10, 0.005)]
# the hair: from the forehead over the crown down to the nape (an open run of the skull's outline)
HAIR_FROM, HAIR_TO = (0.335, 0.125), (-0.29, 0.84)

def catmull(pts, n=12, closed=True):
    P = np.asarray(pts, float)
    m = len(P); out = []
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        if not closed:
            p0 = P[max(i - 1, 0)]; p3 = P[min(i + 2, m - 1)]
        for s in np.linspace(0, 1, n, endpoint=False):
            s2, s3 = s * s, s * s * s
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s2 + (-p0 + 3 * p1 - 3 * p2 + p3) * s3))
    if not closed: out.append(P[-1])
    return np.array(out)

def _tilt(P, ang, pivot=(0.0, 0.95)):
    """raise the chin: the head turns about the neck; the neck bends gradually, the body stays"""
    px, py = pivot
    w = np.clip((1.06 - P[:, 1]) / 0.16, 0, 1)                   # 1 on the head, 0 below the collar
    a = -ang * w
    c, s = np.cos(a), np.sin(a)
    dx, dy = P[:, 0] - px, P[:, 1] - py
    return np.stack([px + c * dx - s * dy, py + s * dx + c * dy], 1)

def boy(Tw, Th, S, t, hu=-0.24, hz=0.055, size=0.19, tilt=11.0):
    """-> dict of masks in the texture (Th x Tw, 0..1): body, hair (fine strands), hand, pads (where the hand presses
    the glass), fingers' edge (for the light through them); and the mouth's place on the glass (u, z)"""
    SS = 8                                                        # cv2 sub-pixel bits: 3 -> 1/8 px
    ang = math.radians(tilt + 1.2 * math.sin(t * 0.55))
    breath = 0.006 * math.sin(t * 1.3)

    def to_tex(P):
        u = hu + P[:, 0] * size; z = hz - P[:, 1] * size
        return np.int32(np.stack([(u + 0.36) * S * SS, (0.43 - z) * S * SS], 1))

    body = np.zeros((Th, Tw), np.float32)
    P = catmull(OUTLINE, 10)
    P[:, 0] += np.where(P[:, 1] > 1.1, breath * (P[:, 0] > 0), 0.0)   # the chest rises a little with each breath
    P = _tilt(P, ang)
    cv2.fillPoly(body, [to_tex(P)], 1.0, cv2.LINE_AA, 3)

    # hair: a little volume over the skull, then strands combed back and down, a short fringe over the forehead
    hair = np.zeros((Th, Tw), np.float32)
    skull = catmull(OUTLINE, 10)
    i0 = int(np.argmin(np.hypot(skull[:, 0] - HAIR_FROM[0], skull[:, 1] - HAIR_FROM[1])))
    i1 = int(np.argmin(np.hypot(skull[:, 0] - HAIR_TO[0], skull[:, 1] - HAIR_TO[1])))
    # from the nape up the back of the skull, over the crown, to the forehead (the outline wraps past index 0)
    run = np.concatenate([skull[i1:], skull[:i0 + 1]])
    head_c = np.array([0.0, 0.45])
    rng = np.random.default_rng(7)
    vol = []
    for k in range(len(run)):
        a = run[max(k - 1, 0)]; b = run[min(k + 1, len(run) - 1)]
        tx, ty = b - a; L = math.hypot(tx, ty) + 1e-9
        nx, ny = -ty / L, tx / L
        if (run[k] - head_c) @ np.array([nx, ny]) < 0: nx, ny = -nx, -ny      # outward
        f = 1 - k / (len(run) - 1)                                 # 1 at the nape .. 0 at the forehead
        thick = (0.034 + 0.010 * math.sin(f * 37.0) + 0.007 * math.sin(f * 91.0 + 1.3)) * math.sin(math.pi * min(1.0, max(0.0, (f - 0.02) * 1.08))) ** 0.6 + 0.006
        vol.append(run[k] + np.array([nx, ny]) * thick)
    vol = np.array(vol)
    inner = run + (head_c - run) / np.linalg.norm(head_c - run, axis=1, keepdims=True) * 0.03    # overlap the skull: no seam
    cap = np.concatenate([vol, inner[::-1]])
    cv2.fillPoly(hair, [to_tex(_tilt(cap, ang))], 1.0, cv2.LINE_AA, 3)
    strands = []
    for k in range(0, len(vol), 1):
        for _ in range(3):
            a = vol[max(k - 1, 0)]; b = vol[min(k + 1, len(vol) - 1)]
            tx, ty = b - a; L = math.hypot(tx, ty) + 1e-9
            nx, ny = -ty / L, tx / L
            if (vol[k] - head_c) @ np.array([nx, ny]) < 0: nx, ny = -nx, -ny
            f = 1 - k / (len(vol) - 1)
            if f < 0.10:                                           # the fringe: forward and down over the forehead
                d = np.array([0.55, 0.85]) + rng.normal(0, 0.15, 2)
                ln = rng.uniform(0.025, 0.06)
            elif 0.30 < f < 0.42 and rng.random() < 0.5:           # a cowlick at the crown, standing up
                d = np.array([nx, ny]) + np.array([-0.3, 0.0]) + rng.normal(0, 0.25, 2)
                ln = rng.uniform(0.02, 0.055)
            else:                                                  # combed back and down, standing off a little
                d = np.array([-0.75, 0.40]) * 0.6 + np.array([nx, ny]) * 0.6 + rng.normal(0, 0.15, 2)
                ln = rng.uniform(0.012, 0.042) * (0.5 if f > 0.9 else 1.0)
            d = d / np.linalg.norm(d)
            p0 = vol[k] - np.array([nx, ny]) * 0.008
            bend = rng.normal(0, 0.25)
            pts = [p0]
            for j in range(1, 5):
                s = j / 4
                dd = np.array([d[0] * math.cos(bend * s) - d[1] * math.sin(bend * s), d[0] * math.sin(bend * s) + d[1] * math.cos(bend * s)])
                pts.append(pts[-1] + dd * ln / 4)
            strands.append(np.array(pts))
    for st in strands:
        q = to_tex(_tilt(st, ang))
        cv2.polylines(hair, [q], False, 1.0, max(1, int(0.0016 * S)), cv2.LINE_AA, 3)

    # the hand: palm towards us, flat on the glass a little ahead of the face, fingers up and slightly apart.
    # One outline round the fingers (they grow out of the palm, webbing between), the thumb from the ball of the
    # thumb; in "palm widths" (1 = ~5.5 cm), x towards the face's side flipped so the thumb points at the face.
    HAND = [(-0.38, -0.55), (-0.50, -0.25), (-0.56, -0.05), (-0.70, 0.12), (-0.86, 0.30), (-0.95, 0.45), (-0.93, 0.55),
            (-0.85, 0.57), (-0.76, 0.47), (-0.62, 0.33), (-0.50, 0.28), (-0.50, 0.48), (-0.52, 0.80), (-0.53, 1.03),
            (-0.49, 1.13), (-0.41, 1.14), (-0.36, 1.04), (-0.33, 0.74), (-0.28, 0.58), (-0.24, 0.80), (-0.23, 1.14),
            (-0.18, 1.25), (-0.09, 1.25), (-0.05, 1.13), (-0.05, 0.78), (0.01, 0.59), (0.05, 0.80), (0.08, 1.08),
            (0.13, 1.18), (0.21, 1.17), (0.24, 1.06), (0.22, 0.73), (0.27, 0.55), (0.32, 0.70), (0.38, 0.90),
            (0.43, 0.99), (0.50, 0.97), (0.52, 0.86), (0.49, 0.62), (0.50, 0.30), (0.48, 0.00), (0.42, -0.30), (0.33, -0.55)]
    hand = np.zeros((Th, Tw), np.float32)
    hw = 0.055 / size                                              # a palm width in head units
    # the arm: the elbow low in front of the chest, the forearm straight up and forward to the glass, the hand going
    # on in its line with the wrist only a little bent back (a palm pressed on a pane) — no kink
    E = np.array([0.40, 1.36]); phi = math.radians(24.0); Lf = 0.80
    fd = np.array([math.sin(phi), -math.cos(phi)])                 # along the forearm, elbow -> wrist
    W = E + fd * Lf
    lean = math.radians(11.0)                                      # the hand's own tilt forward (wrist bend ~13°)
    def hand_xy(x, y):
        X, Y = -x, -y                                              # mirror (thumb to the face) and y down
        return np.array([X * math.cos(lean) - Y * math.sin(lean), X * math.sin(lean) + Y * math.cos(lean)]) * hw
    hc = W - hand_xy(-0.02, -0.55)                                 # the bottom of the palm sits on the wrist
    H = catmull(HAND, 8)
    Hp = np.array([hc + hand_xy(x, y) for x, y in H])
    cv2.fillPoly(hand, [to_tex(Hp)], 1.0, cv2.LINE_AA, 3)
    # the forearm (the sweater's sleeve up to just short of the wrist), tapering smoothly; the upper arm back to
    # the shoulder (mostly over the body); round at the elbow
    nrm = np.array([-fd[1], fd[0]])
    ww, we = 0.19, 0.30
    fore = [W + fd * 0.10 + nrm * ww / 2, W - fd * 0.05 + nrm * ww / 2, W - fd * 0.30 + nrm * (ww / 2 + 0.025),
            E + fd * 0.12 + nrm * we / 2]
    fore += [E + nrm * we / 2 * math.cos(q) - fd * we / 2 * math.sin(q) for q in np.linspace(0, math.pi, 9)[1:-1]]
    fore += [E + fd * 0.12 - nrm * we / 2, W - fd * 0.30 - nrm * (ww / 2 + 0.025), W - fd * 0.05 - nrm * ww / 2,
             W + fd * 0.10 - nrm * ww / 2]
    sleeve = np.zeros((Th, Tw), np.float32)
    cv2.fillPoly(sleeve, [to_tex(np.array(fore))], 1.0, cv2.LINE_AA, 3)
    S_ = np.array([0.02, 1.14])
    ud = (E - S_) / np.linalg.norm(E - S_); un = np.array([-ud[1], ud[0]])
    upper = [S_ + un * 0.17, E + un * 0.15, E - un * 0.15, S_ - un * 0.17]
    cv2.fillPoly(sleeve, [to_tex(np.array(upper))], 1.0, cv2.LINE_AA, 3)
    cv2.circle(sleeve, tuple(int(v) for v in to_tex(np.array([E]))[0]), int(0.15 * size * S * 8), 1.0, -1, cv2.LINE_AA, 3)

    # soft: the boy is a hand's breadth behind the frosted glass; the pressed hand is sharp
    body = np.maximum(body, sleeve)
    body = cv2.GaussianBlur(body, (0, 0), 1.3)
    hair = cv2.GaussianBlur(hair, (0, 0), 0.7)
    handb = cv2.GaussianBlur(hand, (0, 0), 0.6)
    # where the palm and the finger pads press on the glass
    k = max(3, int(0.006 * S)) | 1
    pads = cv2.GaussianBlur(cv2.erode(hand, np.ones((k, k), np.uint8)), (0, 0), 1.2)
    edge = np.clip(handb - cv2.GaussianBlur(cv2.erode(hand, np.ones((k, k), np.uint8)), (0, 0), 1.5), 0, 1)
    mouth = (hu + (0.445 * math.cos(ang) + 0.69 * math.sin(ang) * 0.0) * size, hz - 0.69 * size)
    pm = _tilt(np.array([[0.445, 0.69]]), ang)[0]
    mouth = (hu + pm[0] * size, hz - pm[1] * size)
    edge = edge * np.clip(1 - cv2.GaussianBlur(sleeve, (0, 0), 3.0) * 1.5, 0, 1)
    return dict(body=np.clip(body, 0, 1), hair=np.clip(hair, 0, 1), hand=np.clip(handb, 0, 1), pads=pads, edge=edge, mouth=mouth)

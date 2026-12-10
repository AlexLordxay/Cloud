# «Великий фільтр» — the seven steps as detailed 3D pictures (r3d.py). Each icon(t, S) returns a square linear-RGB
# image S x S with its own background (it is shown in a round window). t is seconds of the icon's own clock.
#   1 a star (the Sun's texture, granulation, corona) and an ocean planet (fermi/earth.py)
#   2 RNA, ball-and-stick: a strand being copied, nucleotides docking one by one, glowing hydrogen bonds
#   3 a bacterium (rod, bumpy SEM-like surface, pili, helical flagella), two more out of focus behind
#   4 a eukaryotic cell: a glassy membrane, the nucleus with pores and the nucleolus, mitochondria with cristae, ER with
#     ribosomes, the Golgi stack, vesicles
#   5 Volvox: a glassy ball of hundreds of green cells with daughter colonies inside
#   6 neurons with branching dendrites and an axon, impulses running along them
#   7 leaving for the stars: the Earth's limb from orbit, a ship with a ring habitat climbing away, its trail
import math, os, sys
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fermi'))
import r3d
from r3d import Scene, Buf, mat, rotm, draw, shade, shell, dof, bloom, bokeh, stars, gradient
import earth as EA

TEX = EA.TEX
_C = {}

def ss_down(img, S): return cv2.resize(img.astype(np.float32), (S, S), interpolation=cv2.INTER_AREA)

# ---------------------------------------------------------------------------------------------------- 1 star + planet
def sun_tex():
    if 'sun' not in _C:
        im = np.asarray(Image.open(os.path.join(TEX, 'sun.jpg')).convert('L'), np.float32) / 255.0
        _C['sun'] = (im - im.mean()) / (im.std() + 1e-6)
    return _C['sun']

def star_planet(t, S=800):
    S2 = S * 2
    img = gradient(S2, (0.002, 0.003, 0.008), (0.004, 0.003, 0.006)) + stars(S2, 21, 500, 0.6)
    yy, xx = np.mgrid[0:S2, 0:S2].astype(np.float64)
    # the star, upper left
    cx, cy, R = S2 * 0.34, S2 * 0.36, S2 * 0.24
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R; r2 = X * X + Y * Y; r = np.sqrt(r2)
    Z = np.sqrt(np.clip(1 - r2, 0, 1))
    lon = np.arctan2(X, Z) + t * 0.03; lat = np.arcsin(np.clip(Y, -1, 1))
    T = sun_tex(); h, w = T.shape
    u = ((lon / (2 * math.pi) + 0.5) % 1.0) * w; v = (0.5 - lat / math.pi) * h
    g = cv2.remap(T, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    # fine granulation on top of the texture
    gn, _ = r3d.noise_grad(np.stack([X, Y, Z], -1) * 1.0, 38.0)
    limb = 0.35 + 0.65 * Z ** 0.55
    surf = (1.0 + 0.18 * g + 0.10 * gn) * limb
    col = np.array([1.0, 0.62, 0.26])
    a = np.clip((1 - r) * R + 0.5, 0, 1)
    surf = (1.0 + 0.30 * g + 0.16 * gn) * limb
    star = surf[..., None] * col * 1.6 + (Z ** 4)[..., None] * np.array([0.5, 0.35, 0.15]) * 0.5
    # corona: a soft glow with streamers
    ang = np.arctan2(Y, X)
    st = 0.6 + 0.4 * (np.sin(ang * 7 + 0.5) * 0.5 + np.sin(ang * 13 + 2.0) * 0.3 + np.sin(ang * 23 + t * 0.2) * 0.2)
    out = np.clip(r - 1, 0, None)
    cor = (np.exp(-out / 0.04) * 0.6 + np.exp(-out / 0.22) * 0.22 * st + np.exp(-out / 0.8) * 0.03)
    img = img * (1 - a[..., None]) + star * a[..., None] + (cor * (r >= 0.98))[..., None] * np.array([1.0, 0.66, 0.36])
    # the orbit, a thin ellipse round the star, its far half behind the star
    orb = np.zeros((S2, S2), np.float32)
    ex, ey, tilt = R * 3.05, R * 0.62, -24
    cv2.ellipse(orb, (int(cx * 8), int(cy * 8)), (int(ex * 8), int(ey * 8)), tilt, 0, 360, 1.0, max(1, S2 // 700), cv2.LINE_AA, 3)
    behind = (yy < cy + (xx - cx) * math.tan(math.radians(tilt))) & (r < 1.02)
    orb = orb * (~behind)
    img += cv2.GaussianBlur(orb, (0, 0), 1.0)[..., None] * np.array([0.35, 0.45, 0.65]) * 0.35
    # the planet on its orbit, lower right
    th = math.radians(48 + 2 * math.sin(t * 0.3))
    px = cx + ex * math.cos(th) * math.cos(math.radians(tilt)) - ey * math.sin(th) * math.sin(math.radians(tilt))
    py = cy + ex * math.cos(th) * math.sin(math.radians(tilt)) + ey * math.sin(th) * math.cos(math.radians(tilt))
    pR = S2 * 0.11
    d = np.array([cx - px, -(cy - py), pR * 1.6]); d /= np.linalg.norm(d)
    e, ea = EA.render(S2, S2, px, py, pR, lat0=18, lon0=-150 + t * 6, sun=tuple(d), cloud_shift=t * 0.004, lights=0.5)
    img = img * (1 - ea[..., None]) + e * 1.15
    img = bloom(img, S2, 0.35, 1.3)
    return ss_down(img, S)

# ---------------------------------------------------------------------------------------------------- 2 RNA
CPK = dict(C=(0.42, 0.42, 0.44), N=(0.18, 0.32, 1.0), O=(1.0, 0.12, 0.08), P=(1.0, 0.50, 0.05))
RAD = dict(C=0.040, N=0.038, O=0.036, P=0.055)

def nucleotide(sc, theta, y, side, purine, rP=0.52, ins=1.0, off=0.0):
    """one nucleotide: phosphate, ribose ring, a base ring (or two for a purine) pointing to the axis.
    side = +1 template, -1 the copy; off pushes it outward (flying in)"""
    am = mat(spec=0.55, shin=60, rim=0.45)
    def at(rad, ang, yy):
        rad = rad + off
        return np.array([rad * math.cos(ang), yy, rad * math.sin(ang)])
    atoms = []; bonds = []
    P = at(rP, theta, y + 0.05 * side); atoms += [(P, 'P')]
    O1 = at(rP + 0.07, theta + 0.10, y + 0.08 * side); O2 = at(rP + 0.05, theta - 0.12, y + 0.0)
    atoms += [(O1, 'O'), (O2, 'O')]; bonds += [(P, O1), (P, O2)]
    # ribose: a pentagon
    sc0 = at(0.40, theta + 0.28 * side, y - 0.02 * side)
    ring = []
    for k in range(5):
        a = k * 2 * math.pi / 5
        v = np.array([math.cos(theta + 0.28 * side), 0, math.sin(theta + 0.28 * side)])
        w = np.array([0, 1.0, 0])
        ring.append(sc0 + 0.065 * (math.cos(a) * v + math.sin(a) * w))
    for k in range(5):
        atoms.append((ring[k], 'O' if k == 2 else 'C')); bonds.append((ring[k], ring[(k + 1) % 5]))
    bonds.append((P, ring[0]))
    # the base: a hexagon in the horizontal plane, nearer the axis
    bang = theta + 0.55 * side
    bc = np.array([0.20 * math.cos(bang), y - 0.03 * side, 0.20 * math.sin(bang)]) * (1 + off / 0.5)
    rad_dir = np.array([math.cos(bang), 0, math.sin(bang)]); tan = np.array([-math.sin(bang), 0, math.cos(bang)])
    hexa = [bc + 0.07 * (math.cos(k * math.pi / 3) * rad_dir + math.sin(k * math.pi / 3) * tan) for k in range(6)]
    for k in range(6):
        atoms.append((hexa[k], 'N' if k in (1, 4) else 'C')); bonds.append((hexa[k], hexa[(k + 1) % 6]))
    bonds.append((ring[4], hexa[0]))
    tip = hexa[3]
    if purine:
        c5 = bc - rad_dir * 0.11
        pent = [hexa[5], hexa[0]] + [c5 + 0.05 * (math.cos(a) * tan + math.sin(a) * rad_dir * 0.6) for a in (-1.2, 1.2)]
        atoms += [(pent[2], 'N'), (pent[3], 'C')]
        bonds += [(hexa[0], pent[3]), (pent[3], pent[2]), (pent[2], hexa[5])]
    ox = hexa[2] - rad_dir * 0.0 + (hexa[2] - bc) * 0.7; atoms.append((ox, 'O')); bonds.append((hexa[2], ox))
    for p_, e in atoms:
        sc.add(p_, RAD[e] * ins, CPK[e], am)
    for a_, b_ in bonds:
        sc.tube([a_, b_], 0.013 * ins, (0.75, 0.75, 0.78), mat(spec=0.4, shin=40, rim=0.2), step=0.6)
    return dict(tip=tip, P=P, ring=ring)

def rna(t, S=800, prog=None):
    S2 = S * 2
    bg = gradient(S2, (0.010, 0.006, 0.030), (0.002, 0.010, 0.022), (0.05, 0.03, 0.12), 1.0) + bokeh(S2, 4, 26, (0.3, 0.5, 1.0), k=0.05)
    sc = Scene(); glow = []
    n = 12; h = 0.15; w = math.radians(33)
    prog = min(1.0, max(0.12, (t - 1.2) * 0.36)) if prog is None else prog
    for i in range(n):
        y = (i - (n - 1) / 2) * h
        th = i * w
        A = nucleotide(sc, th, y, +1, i % 3 != 1)
        f = prog * n - (n - 1 - i)                    # the copy grows from the top down
        if f > 0:
            k = min(1.0, f)
            off = (1 - k) ** 2 * 0.9
            B = nucleotide(sc, th + math.pi + 0.95, y, -1, i % 3 == 1, off=off, ins=0.6 + 0.4 * k)
            if k >= 1.0:
                glow.append((A['tip'], B['tip']))
    # backbone links between successive phosphates/sugars (template)
    R = rotm(0.25, t * 0.35, 0.18)
    buf = Buf(S2); draw(buf, sc, R)
    col, hit, z = shade(buf, amb=0.16, unit_ao=0.05)
    img = np.where(hit[..., None] > 0, col, bg)
    # hydrogen bonds: glowing dashed links between the paired bases
    lay = np.zeros((S2, S2, 3), np.float32)
    for a_, b_ in glow:
        P = np.stack([a_, b_]) @ R.T
        x, y_, _ = r3d.project(P, S2)
        for q in np.linspace(0.15, 0.85, 4):
            px, py = x[0] + (x[1] - x[0]) * q, y_[0] + (y_[1] - y_[0]) * q
            cv2.circle(lay, (int(px * 8), int(py * 8)), int(S2 * 0.0035 * 8), (0.4, 1.0, 0.9), -1, cv2.LINE_AA, 3)
    img = img + lay * 1.6 + cv2.GaussianBlur(lay, (0, 0), S2 * 0.006) * 1.2
    img = dof(img, np.where(hit > 0, z, -1.5), 0.25, S2 * 0.004, S2 * 0.006)
    img = bloom(img, S2, 0.4, 1.0)
    return ss_down(img, S)

# ---------------------------------------------------------------------------------------------------- 3 bacterium
def rod(sc, L, rad, t, col, seed, pili=150, flag=3, detail=1.0):
    body = mat(spec=0.22, shin=16, rim=0.8, bump=0.07, bfreq=22.0)
    xs = np.arange(-L / 2, L / 2 + 1e-9, rad * 0.06)
    sc.add(np.stack([xs, xs * 0, xs * 0], 1), rad, col, body)
    rng = np.random.default_rng(seed)
    pc = np.asarray(col) * 0.6 + 0.4
    for _ in range(int(pili * detail)):
        x = rng.uniform(-L / 2 - rad * 0.6, L / 2 + rad * 0.6); a = rng.uniform(0, 2 * math.pi)
        cxp = np.clip(x, -L / 2, L / 2)
        nrm = np.array([x - cxp, math.cos(a), math.sin(a)]); nrm /= np.linalg.norm(nrm)
        base = np.array([cxp, 0, 0]) + nrm * rad * 0.96
        ln = rad * rng.uniform(0.35, 0.8); bend = rng.normal(size=3) * 0.3
        pts = [base + (nrm + bend * q * q) * ln * q for q in np.linspace(0, 1, 6)]
        sc.tube(pts, rad * 0.025, pc, mat(spec=0.2, shin=20, rim=0.8), step=0.7)
    for k in range(flag):
        a0 = rng.uniform(0, 2 * math.pi)
        start = np.array([-L / 2 - rad * 0.7, 0.35 * rad * math.cos(a0), 0.35 * rad * math.sin(a0)])
        dirv = np.array([-1.0, 0.25 * math.cos(a0), 0.25 * math.sin(a0)]); dirv /= np.linalg.norm(dirv)
        up = np.cross(dirv, [0, 0, 1.0]); up /= np.linalg.norm(up); sd = np.cross(dirv, up)
        q = np.linspace(0, 1, 160); ln = L * 1.5
        ph = q * 2 * math.pi * 3.2 - t * 9 + a0
        amp = rad * 0.28 * np.clip(q * 5, 0, 1)
        pts = start + np.outer(q * ln, dirv) + np.outer(amp * np.cos(ph), up) + np.outer(amp * np.sin(ph), sd)
        sc.tube(pts, rad * 0.035, pc, mat(spec=0.3, shin=30, rim=0.9), step=0.6)

def bacterium(t, S=800):
    S2 = S * 2
    bg = gradient(S2, (0.004, 0.012, 0.020), (0.001, 0.006, 0.012), (0.02, 0.06, 0.08), 1.0) + bokeh(S2, 9, 30, (0.2, 0.8, 0.7), k=0.04)
    buf = Buf(S2)
    for (L, rad, col, seed, Rm, T, det) in (
            (0.9, 0.17, (0.20, 0.55, 0.42), 31, rotm(0.6, 1.2 + t * 0.05, 0.9), (0.95, 0.75, -2.2), 0.4),
            (0.8, 0.16, (0.22, 0.50, 0.45), 32, rotm(-0.3, 0.4 + t * 0.04, -0.6), (-0.85, -0.95, -1.6), 0.4)):
        s_ = Scene(); rod(s_, L, rad, t, col, seed, pili=90, flag=2, detail=det); draw(buf, s_, Rm, T)
    sc = Scene(); rod(sc, 1.05, 0.25, t, (0.24, 0.78, 0.50), 30)
    draw(buf, sc, rotm(t * 0.25, 0.35, 0.42), (0.12, -0.02, 0.2))
    col, hit, z = shade(buf, amb=0.10, rimc=(0.75, 1.0, 0.9), unit_ao=0.04)
    img = np.where(hit[..., None] > 0, col, bg)
    img = dof(img, np.where(hit > 0, z, -3.0), 0.30, S2 * 0.0018, S2 * 0.012)
    img = bloom(img, S2, 0.3, 1.0)
    return ss_down(img, S)

# ---------------------------------------------------------------------------------------------------- 4 eukaryote
def eukaryote(t, S=800):
    S2 = S * 2
    bg = gradient(S2, (0.004, 0.006, 0.022), (0.002, 0.003, 0.012), (0.03, 0.05, 0.12), 1.0) + bokeh(S2, 12, 22, (0.4, 0.6, 1.0), k=0.04)
    rng = np.random.default_rng(41)
    sc = Scene()
    nuc_c = np.array([-0.12, 0.10, -0.05]); nuc_R = 0.33
    # chromatin inside the nucleus and the nucleolus
    for _ in range(70):
        v = rng.normal(size=3); v /= np.linalg.norm(v)
        sc.add(nuc_c + v * nuc_R * rng.uniform(0.2, 0.8), rng.uniform(0.025, 0.05), (0.35, 0.18, 0.55), mat(spec=0.2, rim=0.3))
    sc.add(nuc_c + np.array([0.06, 0.05, 0.05]), 0.12, (0.45, 0.12, 0.40), mat(spec=0.4, shin=30, rim=0.5, bump=0.5, bfreq=14))
    # mitochondria: capsules with cross bands (cristae)
    def cristae(u, C): return C * (0.75 + 0.25 * np.cos(u * 2 * math.pi * 7))[:, None]
    for k in range(9):
        while True:
            c = rng.uniform(-0.62, 0.62, 3)
            if np.linalg.norm(c) < 0.66 and np.linalg.norm(c - nuc_c) > nuc_R + 0.12: break
        d = rng.normal(size=3); d /= np.linalg.norm(d); ln = rng.uniform(0.12, 0.2)
        bend = rng.normal(size=3) * 0.03
        pts = [c - d * ln + bend * 0, c + bend, c + d * ln]
        sc.tube(pts, 0.048, (0.95, 0.38, 0.22), mat(spec=0.5, shin=40, rim=0.6, bump=0.25, bfreq=20), step=0.25, colfn=cristae)
    # rough ER: wavy tubes wrapped round the nucleus, dotted with ribosomes
    for k in range(6):
        a0 = k * 1.05; rr = nuc_R + 0.07 + 0.035 * (k % 3)
        q = np.linspace(0, 2.2, 60)
        tilt = 0.5 * math.sin(k * 1.7)
        pts = np.stack([rr * np.cos(a0 + q), 0.08 * np.sin(q * 5 + k) + tilt * rr * np.sin(a0 + q) * 0.6, rr * np.sin(a0 + q)], 1) + nuc_c
        sc.tube(pts, 0.016, (0.30, 0.60, 0.95), mat(spec=0.5, shin=40, rim=0.5), step=0.5)
        for p_ in pts[::3]:
            sc.add(p_ + rng.normal(size=3) * 0.012, 0.009, (0.15, 0.12, 0.30), mat(spec=0.2))
    # the Golgi stack: curved flat cisternae, side by side
    gc = np.array([0.40, -0.30, 0.18])
    for k in range(5):
        q = np.linspace(-0.9, 0.9, 40)
        rr = 0.20 + k * 0.035
        pts = np.stack([gc[0] + rr * np.cos(q) - 0.2, gc[1] + rr * np.sin(q) * 0.9, gc[2] + 0.02 * k + q * 0], 1)
        sc.tube(pts, 0.017 * (1 - 0.1 * k), (1.0, 0.80, 0.25), mat(spec=0.6, shin=60, rim=0.5), step=0.4)
    # vesicles, a few lysosomes
    for _ in range(26):
        while True:
            c = rng.uniform(-0.7, 0.7, 3)
            if np.linalg.norm(c) < 0.74 and np.linalg.norm(c - nuc_c) > nuc_R + 0.06: break
        pink = rng.random() < 0.5
        sc.add(c, rng.uniform(0.018, 0.04), (1.0, 0.45, 0.70) if pink else (0.95, 0.90, 0.45), mat(spec=0.8, shin=80, rim=0.6, emit=0.15))
    R = rotm(0.15, t * 0.18, 0.05)
    buf = Buf(S2); draw(buf, sc, R)
    col, hit, z = shade(buf, amb=0.18, unit_ao=0.04)
    img = np.where(hit[..., None] > 0, col, 0.0)
    depth = np.where(hit > 0, z, -1e9)
    # the nuclear envelope (with pores: a dotted bump) then the cell membrane
    nc = R @ nuc_c
    img, ins_n, zf_n = shell(img, depth, S2, nc, nuc_R, tint=(0.70, 0.55, 1.0), a0=0.30, a1=0.7, spec=0.25, bump=0.25)
    depth = np.where(ins_n & (depth < zf_n), zf_n, depth)
    cyto = np.zeros_like(img)
    img2, ins_c, zf_c = shell(img, depth, S2, np.array([0, 0, 0.0]), 0.86, tint=(0.70, 0.88, 1.0), a0=0.06, a1=0.9, spec=0.6, bump=0.12, t=t, wob=0.015)
    # cytoplasm: a faint blue haze inside the cell, the background outside
    img = np.where(ins_c[..., None], img2 + np.array([0.010, 0.020, 0.040]), bg)
    depth = np.where(ins_c & (depth < zf_c), zf_c * 0.0 + depth, depth)
    img = dof(img, np.where(depth > -1e8, depth, -0.5), 0.3, S2 * 0.003, S2 * 0.004)
    img = bloom(img, S2, 0.4, 1.0)
    return ss_down(img, S)

# ---------------------------------------------------------------------------------------------------- 5 Volvox
def fib(n):
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)

def volvox(t, S=800):
    S2 = S * 2
    bg = gradient(S2, (0.004, 0.014, 0.010), (0.001, 0.006, 0.006), (0.02, 0.07, 0.04), 1.0) + bokeh(S2, 15, 40, (0.5, 1.0, 0.6), k=0.04)
    rng = np.random.default_rng(51)
    sc = Scene()
    Rb = 0.82
    v = fib(1400); v = v + rng.normal(size=v.shape) * 0.006; v /= np.linalg.norm(v, axis=1, keepdims=True)
    g = rng.uniform(0.75, 1.1, (len(v), 1))
    sc.add(v * Rb, 0.0135, np.array([0.30, 0.85, 0.25]) * g, mat(spec=0.6, shin=50, rim=0.5, emit=0.12))
    # daughter colonies inside
    for k, (c, r_) in enumerate((((0.25, 0.22, 0.05), 0.19), ((-0.28, 0.10, -0.20), 0.17), ((0.02, -0.32, 0.18), 0.18),
                                  ((-0.10, 0.35, -0.10), 0.14), ((0.35, -0.12, -0.30), 0.15), ((-0.30, -0.25, 0.10), 0.13))):
        vv = fib(260)
        sc.add(np.asarray(c) + vv * r_, 0.012 * r_ / 0.18 + 0.004, np.array([0.10, 0.50, 0.08]) * rng.uniform(0.8, 1.1), mat(spec=0.5, shin=40, rim=0.5, emit=0.1))
    R = rotm(0.35, t * 0.22, 0.15)
    buf = Buf(S2); draw(buf, sc, R)
    col, hit, z = shade(buf, amb=0.16, rimc=(0.7, 1.0, 0.6), unit_ao=0.03)
    img = np.where(hit[..., None] > 0, col, 0.0)
    depth = np.where(hit > 0, z, -1e9)
    # the daughters sit in their own glassy spheres
    for c, r_ in (((0.25, 0.22, 0.05), 0.19), ((-0.28, 0.10, -0.20), 0.17), ((0.02, -0.32, 0.18), 0.18),
                  ((-0.10, 0.35, -0.10), 0.14), ((0.35, -0.12, -0.30), 0.15), ((-0.30, -0.25, 0.10), 0.13)):
        img, ins_d, zf_d = shell(img, depth, S2, R @ np.asarray(c), r_ * 1.08, tint=(0.6, 1.0, 0.6), a0=0.05, a1=0.6, spec=0.5)
    img2, ins, zf = shell(img, depth, S2, np.zeros(3), Rb * 0.985, tint=(0.75, 1.0, 0.8), a0=0.04, a1=0.7, spec=0.45, bump=0.05)
    img = np.where(ins[..., None], img2 + np.array([0.004, 0.012, 0.006]), np.where(hit[..., None] > 0, img, bg))
    img = dof(img, np.where(depth > -1e8, depth, -0.6), 0.55, S2 * 0.003, S2 * 0.004)
    img = bloom(img, S2, 0.4, 1.0)
    return ss_down(img, S)

# ---------------------------------------------------------------------------------------------------- 6 neurons
def grow(rng, start, d, length, r0, r1, depth, paths, segs=16):
    pts = [start]; p = np.array(start, float); d = d / np.linalg.norm(d)
    for k in range(segs):
        d = d + rng.normal(size=3) * 0.16; d /= np.linalg.norm(d)
        p = p + d * length / segs; pts.append(p.copy())
    rads = np.linspace(r0, r1, len(pts))
    paths.append((np.array(pts), rads))
    if depth > 0:
        for j in rng.choice(np.arange(3, segs), 2, replace=False):
            nd = d + rng.normal(size=3) * 0.9
            grow(rng, pts[j], nd, length * 0.6, rads[j] * 0.8, r1 * 0.7, depth - 1, paths, segs=12)

def neuron(rng, c, axon_to=None):
    paths = []
    for k in range(6):
        d = rng.normal(size=3)
        grow(rng, c, d, rng.uniform(0.45, 0.75), 0.040, 0.008, 2, paths)
    if axon_to is not None:
        a = np.asarray(axon_to) - c
        pts = [c + a * q + np.array([0.05 * math.sin(q * 7), 0.04 * math.sin(q * 5 + 1), 0.05 * math.cos(q * 6)]) for q in np.linspace(0, 1, 30)]
        paths.append((np.array(pts), np.linspace(0.036, 0.016, 30)))
    return paths

def brain(t, S=800):
    S2 = S * 2
    bg = gradient(S2, (0.010, 0.004, 0.022), (0.003, 0.002, 0.012), (0.05, 0.02, 0.10), 1.0) + bokeh(S2, 17, 30, (0.6, 0.4, 1.0), k=0.05)
    rng = np.random.default_rng(61)
    somas = [np.array([-0.40, 0.25, 0.10]), np.array([0.40, -0.28, -0.05]), np.array([0.25, 0.62, -0.7]), np.array([-0.35, -0.62, -0.5])]
    allp = []
    sc = Scene()
    nm = mat(spec=0.55, shin=35, rim=0.5, emit=0.10, bump=0.05, bfreq=18)
    gold = (1.0, 0.55, 0.22)
    for i, c in enumerate(somas):
        paths = neuron(rng, c, somas[(i + 1) % len(somas)] if i < 2 else None)
        allp += [(p, r, i) for p, r in paths]
        for p, r in paths: sc.tube(p, r, gold, nm, step=0.45)
        sc.add(c, 0.11, gold, mat(spec=0.6, shin=40, rim=0.9, emit=0.12, bump=0.5, bfreq=12))
    # impulses: bright beads running along the paths towards the soma (axons: away from it)
    imp = Scene(); pulses = []
    for j, (p, r, i) in enumerate(allp):
        if len(p) < 6: continue
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
        if len(p) < 20 and j % 3: continue
        for k in range(1 if len(p) < 20 else 2):
            u = ((t * 0.45 + j * 0.137 + k * 0.5) % 1.6) / 1.6 * 1.0
            if u > 1: continue
            q = s[-1] * (u if len(p) >= 30 else 1 - u)
            pos = np.array([np.interp(q, s, p[:, a]) for a in range(3)])
            pulses.append(pos)
            imp.add(pos, 0.014, (0.5, 0.9, 1.0), mat(emit=3.0, spec=0, rim=0))
    R = rotm(0.10, t * 0.15, 0.0)
    buf = Buf(S2); draw(buf, sc, R); draw(buf, imp, R)
    col, hit, z = shade(buf, amb=0.10, keyc=np.array([1.0, 0.85, 0.75]), rimc=(1.0, 0.6, 0.5), unit_ao=0.04)
    img = np.where(hit[..., None] > 0, col, bg)
    # each impulse also lights a halo
    lay = np.zeros((S2, S2, 3), np.float32)
    if pulses:
        P = np.array(pulses) @ R.T; x, y, k = r3d.project(P, S2)
        for xx_, yy_ in zip(x, y):
            cv2.circle(lay, (int(xx_ * 8), int(yy_ * 8)), int(S2 * 0.008 * 8), (0.3, 0.7, 1.0), -1, cv2.LINE_AA, 3)
    img = img + cv2.GaussianBlur(lay, (0, 0), S2 * 0.008) * 0.6
    img = dof(img, np.where(hit > 0, z, -1.2), 0.05, S2 * 0.003, S2 * 0.008)
    img = bloom(img, S2, 0.35, 1.2)
    return ss_down(img, S)

# ---------------------------------------------------------------------------------------------------- 7 ship
def ship_scene(t, k=1.0):
    """a long ship: a command module in front, a spinning habitat ring, a truss spine with modules, gold-foil tanks,
    solar wings and white radiators, three engine bells at the back. x points forward. k scales it."""
    sc = Scene()
    W_ = (0.86, 0.87, 0.90); GREY_ = (0.55, 0.56, 0.60); DARK = (0.18, 0.19, 0.22); GOLD = (0.95, 0.68, 0.22)
    hull = mat(spec=0.8, shin=80, rim=0.45); metal = mat(spec=1.1, shin=140, rim=0.4); foil = mat(spec=1.4, shin=60, rim=0.5, bump=0.35, bfreq=30)
    def tube(pts, r, c, m, step=0.3): sc.tube(np.asarray(pts, float) * k, np.asarray(r, float) * k, c, m, step=step)
    def box(c, ax, h, col, m, grid=(0, 0)): sc.box(np.asarray(c, float) * k, ax, np.asarray(h, float) * k, col, m, grid)
    X, Y, Z = np.eye(3)
    # the command module: a rounded nose, a band of windows
    q = np.linspace(0.50, 0.70, 20)
    tube(np.stack([q, q * 0, q * 0], 1), 0.075 * np.sqrt(np.clip(1 - ((q - 0.50) / 0.21) ** 2, 0.02, 1)), W_, hull)
    a = np.linspace(0, 2 * math.pi, 18, endpoint=False)
    sc.add(np.stack([np.full_like(a, 0.60), 0.072 * np.cos(a), 0.072 * np.sin(a)], 1) * k, 0.007 * k, (1.0, 0.85, 0.55), mat(emit=4.0))
    # the forward module and the docking collar
    tube([[0.18, 0, 0], [0.50, 0, 0]], 0.075, W_, hull)
    for xx in (0.22, 0.34, 0.46):
        tube([[xx - 0.006, 0, 0], [xx + 0.006, 0, 0]], 0.081, GREY_, metal, step=0.2)
    # the habitat ring, spinning about the ship's axis, on six spokes
    sp = t * 0.4
    a = np.linspace(0, 2 * math.pi, 220) + sp
    ring = np.stack([np.full_like(a, 0.28), 0.30 * np.cos(a), 0.30 * np.sin(a)], 1)
    sc.add(ring * k, 0.034 * k, W_, hull)
    sc.add((ring * [1, 1.115, 1.115] + [0, 0, 0])[::2] * k, 0.010 * k, GREY_, metal)          # an outer rail
    win = ring[::6] * [1, 1.0, 1.0] + [0.034, 0, 0]
    sc.add(win * k, 0.0075 * k, (1.0, 0.82, 0.5), mat(emit=4.5))
    for j in range(6):
        b = sp + j * math.pi / 3
        tube([[0.28, 0.08 * math.cos(b), 0.08 * math.sin(b)], [0.28, 0.29 * math.cos(b), 0.29 * math.sin(b)]], 0.012, GREY_, metal, step=0.5)
    tube([[0.24, 0, 0], [0.32, 0, 0]], 0.09, GREY_, metal, step=0.25)                                  # the hub
    # the truss spine: four rails and cross braces (thin boxes)
    for dy, dz in ((0.035, 0.035), (-0.035, 0.035), (0.035, -0.035), (-0.035, -0.035)):
        box([-0.10, dy, dz], [X, Y, Z], [0.30, 0.006, 0.006], GREY_, metal)
    for xx in np.linspace(-0.38, 0.18, 9):
        box([xx, 0, 0.035], [X, Y, Z], [0.005, 0.038, 0.004], GREY_, metal)
        box([xx, 0, -0.035], [X, Y, Z], [0.005, 0.038, 0.004], GREY_, metal)
        box([xx, 0.035, 0], [X, Y, Z], [0.005, 0.004, 0.038], GREY_, metal)
        box([xx, -0.035, 0], [X, Y, Z], [0.005, 0.004, 0.038], GREY_, metal)
    # a cargo module with greebles
    tube([[0.00, 0, 0], [0.14, 0, 0]], 0.062, W_, hull)
    rng = np.random.default_rng(7)
    for _ in range(14):
        b = rng.uniform(0, 2 * math.pi); xx = rng.uniform(0.01, 0.13)
        n_ = np.array([0, math.cos(b), math.sin(b)]); tg = np.cross(X, n_)
        box(np.array([xx, 0, 0]) + n_ * 0.066, [X, n_, tg], [rng.uniform(0.006, 0.016), 0.006, rng.uniform(0.006, 0.014)], DARK if rng.random() < 0.5 else GREY_, metal)
    # gold-foil propellant tanks round the spine
    for j in range(4):
        b = math.pi / 4 + j * math.pi / 2
        for xx in (-0.26, -0.17):
            sc.add(np.array([xx, 0.085 * math.cos(b), 0.085 * math.sin(b)]) * k, 0.052 * k, GOLD, foil)
    # solar wings: two long panels on each side, cells drawn as a grid, on a boom
    for sgn in (1, -1):
        tube([[-0.05, 0, 0], [-0.05, sgn * 0.62, 0]], 0.008, GREY_, metal, step=0.5)
        for j, off in enumerate((0.18, 0.43)):
            box([-0.05, sgn * (off + 0.02), 0], [X, Y, Z], [0.085, 0.115, 0.004], (0.06, 0.10, 0.28), mat(spec=1.4, shin=160, rim=0.25), grid=(6, 10))
    # radiators: white fins, perpendicular to the wings
    for sgn in (1, -1):
        for xx in (-0.30, -0.18):
            box([xx, 0, sgn * 0.20], [X, Y, Z], [0.05, 0.003, 0.14], (0.92, 0.93, 0.95), mat(spec=0.6, shin=40, rim=0.3), grid=(1, 8))
    # the engine block and three bells
    tube([[-0.46, 0, 0], [-0.36, 0, 0]], 0.07, GREY_, metal, step=0.25)
    for j in range(3):
        b = j * 2 * math.pi / 3 + 0.5
        c0 = np.array([-0.46, 0.04 * math.cos(b), 0.04 * math.sin(b)])
        qq = np.linspace(0, 1, 12)
        tube(c0 + np.outer(qq, [-0.13, 0, 0]), 0.018 + 0.030 * qq ** 1.4, (0.30, 0.28, 0.27), mat(spec=1.2, shin=90, rim=0.6), step=0.3)
    # running lights: red to port, green to starboard, white strobe at the nose
    blink = 1.0 if (t * 1.1) % 1.0 < 0.18 else 0.15
    sc.add(np.array([-0.05, 0.64, 0]) * k, 0.010 * k, (1.0, 0.15, 0.1), mat(emit=8.0 * blink))
    sc.add(np.array([-0.05, -0.64, 0]) * k, 0.010 * k, (0.2, 1.0, 0.3), mat(emit=8.0 * blink))
    sc.add(np.array([0.71, 0, 0]) * k, 0.008 * k, (1.0, 1.0, 1.0), mat(emit=10.0 * (1.0 if (t * 0.9 + 0.5) % 1.0 < 0.1 else 0.1)))
    return sc

def ship(t, S=800):
    S2 = S * 2
    img = stars(S2, 33, 650, 0.9) + gradient(S2, (0.001, 0.002, 0.006), (0.002, 0.004, 0.012))
    # the Earth's limb from orbit, the Sun just behind it on the right
    e, ea = EA.render(S2, S2, S2 * 0.40, S2 * 1.72, S2 * 1.05, lat0=10, lon0=40 + t * 0.6, sun=(0.75, 0.55, -0.35), cloud_shift=t * 0.002, lights=1.0)
    img = img * (1 - ea[..., None]) + e
    # the trail: from low over the limb up to the ship, a soft blue line
    u = (t * 0.06) % 1.0
    hx, hy = S2 * (0.60 - 0.04 * u), S2 * (0.36 - 0.04 * u)
    tr = np.zeros((S2, S2), np.float32)
    pts = [(S2 * (0.98 - 0.38 * q) + S2 * 0.10 * math.sin(q * 2.2), S2 * (0.82 - 0.46 * q) - S2 * 0.08 * q * (1 - q)) for q in np.linspace(0, 1, 80)]
    pts = np.array(pts); pts[:, 0] += hx - pts[-1, 0]; pts[:, 1] += hy - pts[-1, 1]
    for i in range(len(pts) - 1):
        w = (i / len(pts)) ** 1.5
        cv2.line(tr, (int(pts[i, 0] * 8), int(pts[i, 1] * 8)), (int(pts[i + 1, 0] * 8), int(pts[i + 1, 1] * 8)), float(w), max(1, S2 // 500), cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(tr, (0, 0), 1.2) * 0.8 + cv2.GaussianBlur(tr, (0, 0), S2 * 0.01) * 0.8)[..., None] * np.array([0.35, 0.65, 1.0])
    # the ship, pointing up-left along the trail
    d = pts[-1] - pts[-6]; ang = math.atan2(-d[1], d[0])
    R = rotm(0.0, 0.0, ang) @ rotm(0.0, -0.75, 0.0) @ rotm(0.5 + t * 0.04, 0.0, 0.0)
    T = ((hx - S2 / 2) / (S2 * r3d.FILL), -(hy - S2 / 2) / (S2 * r3d.FILL), 0.0)
    buf = Buf(S2); draw(buf, ship_scene(t, 0.62), R, T)
    col, hit, z = shade(buf, key=r3d.norm(np.array([0.7, -0.1, 0.5])), keyc=np.array([1.3, 1.2, 1.1]),
                        fill=r3d.norm(np.array([0, -1.0, 0.3])), fillc=np.array([0.15, 0.25, 0.45]), amb=0.05, unit_ao=0.02)
    img = np.where(hit[..., None] > 0, col, img)
    # the engine glow behind it
    back = np.array([[-0.62 * 0.62, 0, 0]]) @ R.T + np.asarray(T); bx, by, _ = r3d.project(back, S2)
    g = np.zeros((S2, S2), np.float32)
    cv2.circle(g, (int(bx[0] * 8), int(by[0] * 8)), int(S2 * 0.012 * 8), 1.0, -1, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(g, (0, 0), S2 * 0.004) * 3 + cv2.GaussianBlur(g, (0, 0), S2 * 0.02) * 1.0)[..., None] * np.array([0.5, 0.8, 1.0])
    img = bloom(img, S2, 0.6, 1.0)
    return ss_down(img, S)

ICONS = [star_planet, rna, bacterium, eukaryote, volvox, brain, ship]
NAMES = ['зоря і планета з водою', 'молекули, що копіюють себе', 'прості клітини', 'складні клітини',
         'багатоклітинне життя', 'розум', 'вихід до інших зір']

if __name__ == '__main__':
    import time
    which = [int(a) for a in sys.argv[1:]] or list(range(7))
    out = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'work', 'fermi2'); os.makedirs(out, exist_ok=True)
    for i in which:
        t0 = time.time()
        im = ICONS[i](2.0, 800)
        Image.fromarray((r3d.tone(im) * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, f'icon{i + 1}.jpg'), quality=92)
        print(i + 1, NAMES[i], f'{time.time() - t0:.1f}s', flush=True)

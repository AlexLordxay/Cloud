# «Парадокс Фермі», ч. 3 «Рідкісна Земля» — every frame (before the captions). Video time = voice (voice_all.mp3) + 0.3 s.
#   A  0–10.9   a flight through a field of thousands of worlds (illustration: real Solar System textures, recoloured);
#               a reticle hops from planet to planet — not like the Earth; then the Earth alone
#   B  10.6–26.8 the Earth; Ward & Brownlee 2000; back out among the planets, a faint green glow on many (microbes may be
#               everywhere); the chain of six windows appears at the bottom
#   C  26.5–32.3 the Galaxy (NASA/JPL-Caltech/R. Hurt): the habitable annulus 7–9 kpc (estimate), supernovae in the crowded
#               middle, us on the quiet edge
#   D  32–35.3  the inner Solar System from above: the zone of liquid water 0.95–1.37 AU (Kasting 1993), Venus, Earth, Mars
#   E  35–38.2  the Earth with the real plate boundaries (Bird 2003)
#   F  37.9–41.5 the magnetic field: dipole lines, the solar wind turned aside at the bow shock, aurorae (not to scale)
#   G  41.2–46.4 Jupiter, comets swung away by its gravity (a small simulation)
#   H  46.1–53.5 the Earth and the Moon, the axis at ~23°
#   I  53.2–62.6 without the Moon: the axis tumbles (up to ~80°, Laskar 1993), ice and heat take turns
#   J  62.3–67.6 the six windows round the Earth: rare — all of them together
#   K  67.3–81.6 Kepler: a rocky planet in the habitable zone round about every 2nd–3rd Sun-like star; Jupiter's role in doubt
#   L  81.3–98.5 the Earth among the worlds; a faint glass sphere round it (next: the zoo hypothesis)
# The chain of six windows (the conditions) is drawn over shots B–I by hud(); its pictures are crops of the shots themselves.
#   python3 render.py [workers] [from_s] [to_s] -> work/fermi3/frames, work/fermi3/labels.json
import importlib.util, json, math, os, sys
import numpy as np
import cv2
from PIL import Image
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'fermi2')); sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'fermi'))
_spec = importlib.util.spec_from_file_location('fermi2r', os.path.join(TOOLS, 'scenes', 'fermi2', 'render.py'))
F2 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(F2)
F1, EA = F2.F1, F2.EA
glow, porthole, hexf = F2.glow, F2.porthole, F2.hexf
sm, ease, lerp, tone = F1.sm, F1.ease, F1.lerp, F1.tone

WK = os.path.join(TOOLS, 'work', 'fermi3'); FR = os.path.join(WK, 'frames')
FPS, DUR, W, H = 30, 98.5, 1080, 1920
TEXD = EA.TEX

def smooth(keys, t):
    """cosine interpolation through (t, value) keys"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1: return lerp(v0, v1, ease((t - t0) / (t1 - t0)))
    return keys[-1][1]

# ------------------------------------------------------------------------------------------------ textures, bodies
_T = {}
def tex(name):
    if name not in _T:
        p = os.path.join(TEXD, name + '.jpg')
        if not os.path.exists(p): p = os.path.join(TEXD, name + '.png')
        im = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255.0
        if im.shape[1] > 2048: im = cv2.resize(im, (2048, 1024), interpolation=cv2.INTER_AREA)
        _T[name] = im ** 2.2
    return _T[name]

def mean_col(name):
    k = 'mean_' + name
    if k not in _T: _T[k] = tex(name).reshape(-1, 3).mean(0)
    return _T[k]

def body(img, cx, cy, R, name, lat0, lon0, sun, k=1.0, tint=(1, 1, 1), gain=2.2, atm=None, emit=0.0):
    """a textured, lit sphere over img (linear RGB)"""
    if R < 1.5 or k <= 0: return
    T = tex(name)
    pad = int(R * 0.1) + 3
    x0, x1 = max(0, int(cx - R) - pad), min(W, int(cx + R) + pad); y0, y1 = max(0, int(cy - R) - pad), min(H, int(cy + R) + pad)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R; r2 = X * X + Y * Y; r = np.sqrt(r2)
    a = np.clip((1 - r) * R + 0.5, 0, 1); Z = np.sqrt(np.clip(1 - r2, 0, 1))
    M = EA.rot(lat0, lon0)
    bx = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Z; by = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Z; bz = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Z
    lat = np.arcsin(np.clip(bz, -1, 1)); lon = np.arctan2(by, bx)
    alb = EA.sample(T, lon, lat) * np.asarray(tint, np.float32)
    L = np.asarray(sun, float); L = L / np.linalg.norm(L)
    mu = X * L[0] + Y * L[1] + Z * L[2]
    lit = np.clip(mu * 1.05 + 0.04, 0, 1) ** 0.9
    col = alb * (lit[..., None] * gain + emit)
    if atm is not None:
        limb = (1 - Z) ** 2.5
        col += (limb * np.clip(mu + 0.3, 0, 1))[..., None] * np.asarray(atm) * 0.35
    ins = (r < 1)[..., None]
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - (a * (r < 1) * k)[..., None]) + col * a[..., None] * ins * k
    if atm is not None:
        rim = np.exp(-np.clip(r - 1, 0, None) * 40) * (r >= 0.995) * np.clip(X * L[0] + Y * L[1] + 0.4, 0, 1)
        reg += (rim * 0.3 * k)[..., None] * np.asarray(atm)

def earth(img, cx, cy, R, lat0, lon0, sun, k=1.0, ice=0.0, heat=0.0, lights=0.6, clouds=1.0):
    """the Earth (earth.py) with optional ice (0..1: polar caps grow) and heat (0..1: browner, fewer clouds)"""
    if R < 1.5 or k <= 0: return
    if ice <= 0 and heat <= 0 and clouds >= 1:
        e, a = EA.render(W, H, cx, cy, R, lat0=lat0, lon0=lon0, sun=sun, lights=lights)
        img[:] = img * (1 - a[..., None] * k) + e * k
        return
    T = EA.tex()
    pad = int(R * 0.12) + 3
    x0, x1 = max(0, int(cx - R) - pad), min(W, int(cx + R) + pad); y0, y1 = max(0, int(cy - R) - pad), min(H, int(cy + R) + pad)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R; r2 = X * X + Y * Y; r = np.sqrt(r2)
    a = np.clip((1 - r) * R + 0.5, 0, 1); Z = np.sqrt(np.clip(1 - r2, 0, 1))
    M = EA.rot(lat0, lon0)
    bx = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Z; by = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Z; bz = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Z
    lat = np.arcsin(np.clip(bz, -1, 1)); lon = np.arctan2(by, bx)
    L = np.array(sun, float); L /= np.linalg.norm(L)
    mu0 = X * L[0] + Y * L[1] + Z * L[2]
    dayf = np.clip(mu0 * 4 + 0.15, 0, 1)
    alb = EA.sample(T['day'], lon, lat) ** 2.2
    cl = EA.sample(T['cloud'], lon, lat) * clouds * (1 - 0.75 * heat)
    sp = EA.sample(T['spec'], lon, lat)
    if heat > 0:
        g = alb.mean(-1, keepdims=True)
        dry = np.array([0.42, 0.28, 0.14]) * (0.6 + 1.2 * g / (g.mean() + 1e-6))
        alb = alb * (1 - 0.75 * heat) + dry * 0.75 * heat
        sp = sp * (1 - 0.6 * heat)
    if ice > 0:
        edge = 90 - 62 * ice                                     # the ice reaches down to this latitude
        noise = EA.sample(T['cloud'], lon * 1.7 + 1.0, lat) * 8
        icem = np.clip((np.abs(np.degrees(lat)) + noise - edge) / 4.0, 0, 1)[..., None]
        alb = alb * (1 - icem) + np.array([0.80, 0.86, 0.92]) * icem
        sp = sp * (1 - icem[..., 0])
    lit = np.clip(mu0, 0, 1)
    col = alb * (1 - cl[..., None] * 0.85) + cl[..., None] * 0.85
    Hh = L + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)
    nh = np.clip(X * Hh[0] + Y * Hh[1] + Z * Hh[2], 0, 1)
    glint = sp * (1 - cl) * nh ** 60 * 0.6
    dayc = col * (lit * 1.6)[..., None] + (glint * lit)[..., None] * np.array([1.0, 0.95, 0.85], np.float32)
    nightl = EA.sample(T['night'], lon, lat) ** 2.2 * (1 - cl[..., None] * 0.7) * np.array([1.0, 0.78, 0.45], np.float32) * 1.6 * lights * (1 - heat)
    out = dayc + nightl * (1 - dayf)[..., None]
    limb = (1 - Z) ** 3
    out += (limb * np.clip(mu0 + 0.25, 0, 1))[..., None] * np.array([0.25, 0.45, 1.0], np.float32) * 0.6
    ins = r < 1.0
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - (a * ins * k)[..., None]) + out * (a * ins * k)[..., None]
    rim = np.exp(-np.clip(r - 1, 0, None) * R / (R * 0.025 + 1.5)) * (r >= 0.985)
    tw = np.clip((X * L[0] + Y * L[1]) / np.maximum(r, 1e-3) + 0.35, 0, 1)
    reg += (rim * tw * 0.35 * k)[..., None] * np.array([0.35, 0.6, 1.0], np.float32)

def on_sphere(lat0, lon0, lat, lon):
    return F2.on_sphere(EA.rot(lat0, lon0), lat, lon)

def sun_disk(img, cx, cy, R, t, k=1.0):
    T = tex('sun')
    x0, x1 = max(0, int(cx - R * 6)), min(W, int(cx + R * 6)); y0, y1 = max(0, int(cy - R * 6)), min(H, int(cy + R * 6))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    X = (xx + 0.5 - cx) / R; Y = -(yy + 0.5 - cy) / R; r2 = X * X + Y * Y; r = np.sqrt(r2)
    Z = np.sqrt(np.clip(1 - r2, 0, 1))
    lon = np.arctan2(X, np.maximum(Z, 1e-3)) + t * 0.02; lat = np.arcsin(np.clip(Y, -1, 1))
    g = EA.sample(T, lon, lat).mean(-1)
    g = g / (g.mean() + 1e-6)
    a = np.clip((1 - r) * R + 0.5, 0, 1)
    surf = (0.55 + 0.45 * g) * (0.4 + 0.6 * Z ** 0.5)
    col = surf[..., None] * np.array([1.0, 0.70, 0.35]) * 3.0
    out = np.clip(r - 1, 0, None)
    cor = (np.exp(-out / 0.12) * 0.8 + np.exp(-out / 0.8) * 0.18 + np.exp(-out / 2.0) * 0.05) * np.clip((6 - r) / 2.5, 0, 1)
    reg = img[y0:y1, x0:x1]
    reg[:] = reg * (1 - a[..., None] * k) + col * a[..., None] * k + (cor * (r >= 0.98) * k)[..., None] * np.array([1.0, 0.7, 0.4])

def stars(seed=3, k=1.0):
    return F1.stars_bg(seed, 900, 0.6 * k).copy() + np.array([0.0015, 0.002, 0.005], np.float32)

def soft_dots(img, pts, col, r_core=1.2, r_glow=8.0, k=1.0):
    """many small glows in one pass: pts = list of (x, y, radius_px, brightness)"""
    lay = np.zeros((H, W), np.float32)
    for x, y, r, b in pts:
        if -50 < x < W + 50 and -50 < y < H + 50:
            cv2.circle(lay, (int(x * 8), int(y * 8)), max(1, int(r * 8)), float(b), -1, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(lay, (0, 0), r_core) + cv2.GaussianBlur(lay, (0, 0), r_glow) * 0.7)[..., None] * np.asarray(col) * k

def lines_layer(segs, width=2, blur=(1.0, 6.0), ks=(1.0, 0.8)):
    """segs: list of ((x0, y0), (x1, y1), brightness) -> a glowing layer (H, W)"""
    lay = np.zeros((H, W), np.float32)
    for (xa, ya), (xb, yb), b in segs:
        cv2.line(lay, (int(xa * 8), int(ya * 8)), (int(xb * 8), int(yb * 8)), float(b), width, cv2.LINE_AA, 3)
    return cv2.GaussianBlur(lay, (0, 0), blur[0]) * ks[0] + cv2.GaussianBlur(lay, (0, 0), blur[1]) * ks[1]

# ------------------------------------------------------------------------------------------------ A/B/L: the field of worlds
TEXS = ['jupiter_2k', 'saturn_2k', 'neptune', 'uranus', 'mars_2k', 'mercury_2k', 'venus_atmosphere_2k', 'moon_2k', 'io', 'europa',
        'ganymede', 'callisto', 'titan_surface', 'triton', 'pluto', 'ceres', 'eris', 'haumea', 'makemake', 'rhea', 'oberon', 'titania', 'charon']
FOC = 950.0
def field():
    if 'field' not in _T:
        rng = np.random.default_rng(42)
        n = 420
        P = np.stack([rng.uniform(-70, 70, n), rng.uniform(-120, 120, n), rng.uniform(8, 420, n)], 1)
        r = 10 ** rng.uniform(-0.3, 0.5, n)
        tx = rng.integers(0, len(TEXS), n)
        tint = np.clip(rng.normal(1.0, 0.07, (n, 3)), 0.8, 1.2) * rng.uniform(0.8, 1.1, (n, 1))
        lat0 = rng.uniform(-35, 35, n); lon0 = rng.uniform(0, 360, n); spin = rng.uniform(2, 9, n) * rng.choice([-1, 1], n)
        sun = np.array([-0.75, 0.35, 0.45]) + rng.normal(size=(n, 3)) * 0.3; sun /= np.linalg.norm(sun, axis=1, keepdims=True)
        life = rng.random(n) < 0.4
        # a few big worlds close to the camera's path, for the first seconds
        hero = [(-9.0, -14.0, 16.0, 5.0, 'jupiter_2k'), (8.5, 13.0, 30.0, 3.0, 'neptune'), (-3.0, 5.0, 62.0, 2.6, 'mars_2k'),
                (11.0, -9.0, 44.0, 3.4, 'saturn_2k'), (-12.0, 7.0, 58.0, 3.0, 'europa'), (6.0, -16.0, 75.0, 3.5, 'uranus')]
        for (x, y, z, rr, name) in hero:
            P = np.vstack([P, [x, y, z]]); r = np.append(r, rr); tx = np.append(tx, TEXS.index(name))
            tint = np.vstack([tint, [1, 1, 1]]); lat0 = np.append(lat0, 15); lon0 = np.append(lon0, rng.uniform(0, 360))
            spin = np.append(spin, 4); sun = np.vstack([sun, np.array([-0.75, 0.35, 0.45]) / 0.89]); life = np.append(life, False)
        _T['field'] = (P, r, tx, tint, lat0, lon0, spin, sun, life)
    return _T['field']

def field_proj(cz):
    P, r = field()[:2]
    dz = P[:, 2] - cz
    ok = dz > 1.5
    X = W / 2 + P[:, 0] / np.where(ok, dz, 1) * FOC; Y = H / 2 - P[:, 1] / np.where(ok, dz, 1) * FOC
    R = r / np.where(ok, dz, 1) * FOC
    return X, Y, R, dz, ok

def draw_field(img, t, cz, k=1.0, life=0.0, skip=()):
    P, r, tx, tint, lat0, lon0, spin, sun, lf = field()
    X, Y, R, dz, ok = field_proj(cz)
    order = np.argsort(-dz)
    dots, lifed = [], []
    for i in order:
        if not ok[i] or i in skip: continue
        x, y, rr = X[i], Y[i], R[i]
        if x < -rr - 20 or x > W + rr + 20 or y < -rr - 20 or y > H + rr + 20: continue
        near = sm((dz[i] - 2.0) / 5.0)                      # fade out the ones the camera passes
        if rr < 2.0:
            c = mean_col(TEXS[tx[i]]) * tint[i]
            dots.append((x, y, max(0.6, rr), float(c.mean() * 3.0 * near)))
        else:
            body(img, x, y, rr, TEXS[tx[i]], lat0[i], lon0[i] + t * spin[i], sun[i], k=near * k, tint=tint[i])
        if life > 0 and lf[i] and rr > 1.2:
            lifed.append((x, y, rr * 1.02 + 1, 0.30 * near * (0.7 + 0.3 * math.sin(t * 2 + i))))
    if dots: soft_dots(img, dots, (1.0, 0.95, 0.9), 0.8, 3.0, 0.9 * k)
    if lifed and life > 0:
        lay = np.zeros((H, W), np.float32)
        for x, y, rr, b in lifed:
            cv2.circle(lay, (int(x * 8), int(y * 8)), int(rr * 8), float(b), max(1, int(rr * 0.05)), cv2.LINE_AA, 3)
        img += (cv2.GaussianBlur(lay, (0, 0), 1.5) + cv2.GaussianBlur(lay, (0, 0), 5) * 0.6)[..., None] * np.array([0.25, 1.0, 0.45]) * life * k

def HERO_IDS():
    n = len(field()[0]); return set(range(n - 6, n))

def cam_z(t):
    return 3.2 * min(t, 10.9) + (0 if t < 10.9 else 0.6 * (t - 10.9))

HOPS = [5.05, 5.77, 6.49, 7.21]
def hop_target(th):
    """the planet the reticle jumps to at time th: the biggest one well inside the frame, not picked before"""
    X, Y, R, dz, ok = field_proj(cam_z(th))
    sel = ok & (R > 55) & (R < 240) & (np.abs(X - 540) < 380) & (np.abs(Y - 960) < 650)
    idx = np.where(sel)[0]
    used = [hop_target(h) for h in HOPS if h < th] if th > HOPS[0] else []
    idx = [i for i in idx[np.argsort(-R[idx])] if i not in used]
    return int(idx[0]) if idx else -1

_HOP = {}
def shot_A(t, u):
    img = stars(3)
    cz = cam_z(t)
    ea = sm((t - 8.1) / 1.6)
    draw_field(img, t, cz, k=1.0 - 0.65 * ea)
    lab = {}
    j = int((t - HOPS[0]) / 0.72)
    if 0 <= j < len(HOPS) and t < 7.94:
        if j not in _HOP: _HOP[j] = hop_target(HOPS[j])
        i = _HOP[j]
        if i >= 0:
            X, Y, R, dz, ok = field_proj(cz)
            lab['ret'] = [float(X[i]), float(Y[i]), float(R[i]), float(sm((t - HOPS[j]) / 0.15) * (1 - sm((t - HOPS[j] - 0.6) / 0.12)))]
    if ea > 0:
        R = lerp(30, 300, ease((t - 8.1) / 2.8))
        glow(img, 540, 960, R * 1.1, (0.25, 0.45, 1.0), 0.04 * ea)
        earth(img, 540, 960, R, 20, 10 + t * 2, (-0.6, 0.35, 0.7), k=ea)
    return img, lab

def shot_B(t, u):
    img = stars(3)
    cz = cam_z(t)
    back = ease((t - 18.7) / 1.8)
    lifek = sm((t - 19.2) / 1.0) * (1 - sm((t - 22.9) / 1.2))
    draw_field(img, t, cz, k=0.35 + 0.6 * back, life=lifek, skip=HERO_IDS())
    R = lerp(lerp(300, 430, ease((t - 10.6) / 8.0)), 95, back)
    cy = lerp(1000, 900, back)
    hk = sm((t - 23.0) / 1.0)
    glow(img, 540, cy, R * 1.15, (0.25, 0.5, 1.0), 0.04 + 0.10 * hk)
    earth(img, 540, cy, R, 20, 10 + t * 2, (-0.6, 0.35, 0.7))
    return img, {'earth': [540, cy, R]}

# ------------------------------------------------------------------------------------------------ C: the Galaxy
GC_W = (0.0, -26000.0)                                   # the Galaxy's centre in world ly (the Sun at 0, 0)
def galaxy_view(t, u):
    k = lerp(0.0098, 0.0108, ease(u)); cx, cy = 0.0, -22500.0
    img, lab = F1.space_view(t, k, cx, cy, 100, 0.0, gal_alpha=0.85)
    return img, k, cx, cy, lab

def shot_C(t, u):
    img, k, cx, cy, lab = galaxy_view(t, u)
    img *= 0.85
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wx = (xx - W / 2) / k + cx; wy = (yy - H / 2) / k + cy
    d = np.hypot(wx - GC_W[0], wy - GC_W[1])
    za = sm((t - 27.3) / 0.8)
    band = np.clip((d - 22800) / 900, 0, 1) * np.clip((29400 - d) / 900, 0, 1)
    edge = np.exp(-((d - 22800) / 250) ** 2) + np.exp(-((d - 29400) / 250) ** 2)
    img += ((band * 0.035 + edge * 0.10) * za)[..., None] * np.array([0.3, 1.0, 0.45])
    # the crowded middle: a red haze and supernovae going off
    da = sm((t - 28.6) / 0.8)
    img += (np.exp(-d / 5500) * 0.10 * da * (0.85 + 0.15 * math.sin(t * 3)))[..., None] * np.array([1.0, 0.25, 0.12])
    rng = np.random.default_rng(77)
    for j in range(40):
        t0 = 28.4 + rng.uniform(0, 4.2); rr = rng.uniform(0, 1) ** 1.5 * 14000; a = rng.uniform(0, 2 * math.pi)
        dt = t - t0
        if 0 < dt < 0.9:
            sx = W / 2 + (GC_W[0] + rr * math.cos(a) - cx) * k; sy = H / 2 + (GC_W[1] + rr * math.sin(a) * 0.8 - cy) * k
            glow(img, sx, sy, 4 + dt * 18, (1.0, 0.85, 0.7), (1 - dt / 0.9) * 0.9, core=(1 - dt / 0.9) * 2.5)
    bx, by = lab['bubble'][:2]
    glow(img, bx, by, 7, (0.5, 0.85, 1.0), 0.9, core=2.5)
    q = ((t - 27.0) / 1.6) % 1.0
    F2.ring(img, bx, by, 8 + q * 60, (0.5, 0.85, 1.0), (1 - q) * 0.6, w=2)
    lx = W / 2 + (GC_W[0] + 26100 * math.cos(-0.35) - cx) * k; ly = H / 2 + (GC_W[1] + 26100 * math.sin(-0.35) - cy) * k
    return img, {'sun': [bx, by], 'zone': [lx, ly, za], 'core': [W / 2 + (GC_W[0] - cx) * k, H / 2 + (GC_W[1] - cy) * k, da]}

# ------------------------------------------------------------------------------------------------ D: liquid water
def shot_D(t, u):
    img = stars(5)
    sc = lerp(300, 340, ease(u)); cx, cy, sq = 540, 960, 0.5
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot(xx - cx, (yy - cy) / sq) / sc
    za = sm((t - 32.5) / 0.7)
    band = np.clip((d - 0.95) / 0.04, 0, 1) * np.clip((1.37 - d) / 0.04, 0, 1)
    edge = np.exp(-((d - 0.95) / 0.008) ** 2) + np.exp(-((d - 1.37) / 0.008) ** 2)
    img += ((band * 0.028 + edge * 0.12) * za)[..., None] * np.array([0.3, 1.0, 0.5])
    img += (np.clip((0.95 - d) / 0.6, 0, 1) * (d > 0.1) * 0.025 * za)[..., None] * np.array([1.0, 0.45, 0.2])
    segs = []
    for a_au in (0.723, 1.0, 1.524):
        ang = np.linspace(0, 2 * math.pi, 241)
        px = cx + a_au * sc * np.cos(ang); py = cy + a_au * sc * sq * np.sin(ang)
        segs += [((px[i], py[i]), (px[i + 1], py[i + 1]), 0.35) for i in range(240)]
    img += lines_layer(segs, 1, (0.8, 3.0), (0.6, 0.3))[..., None] * np.array([0.55, 0.6, 0.75])
    lab = {}
    plan = [('venus_atmosphere_2k', 0.723, 26, 1.6, -0.094, 'venus'), ('earth', 1.0, 30, 1.0, -0.451, 'earth'), ('mars_2k', 1.524, 20, 0.53, -1.17, 'mars')]
    behind, front = [], []
    for name, a_au, R, w, ph, key in plan:
        ang = ph + t * 0.06 * w
        px, py = cx + a_au * sc * math.cos(ang), cy + a_au * sc * sq * math.sin(ang)
        (front if math.sin(ang) > 0 else behind).append((name, px, py, R, key))
        lab[key] = [px, py, R]
    sund = (lambda px, py: ((cx - px), -(cy - py), 60.0))
    for name, px, py, R, key in behind:
        if name == 'earth': earth(img, px, py, R, 15, t * 20, sund(px, py))
        else: body(img, px, py, R, name, 10, t * 10, sund(px, py), atm=(1.0, 0.8, 0.5) if key == 'venus' else (1.0, 0.6, 0.45))
    sun_disk(img, cx, cy, 52, t)
    for name, px, py, R, key in front:
        if name == 'earth': earth(img, px, py, R, 15, t * 20, sund(px, py))
        else: body(img, px, py, R, name, 10, t * 10, sund(px, py), atm=(1.0, 0.8, 0.5) if key == 'venus' else (1.0, 0.6, 0.45))
    lab['zone'] = [cx + 1.16 * sc * math.cos(-0.9), cy + 1.16 * sc * sq * math.sin(-0.9), za]
    return img, lab

# ------------------------------------------------------------------------------------------------ E: plate tectonics
def plates():
    if 'plates' not in _T:
        gj = json.load(open(os.path.join(HERE, 'assets', 'PB2002_boundaries.json')))
        lines = []
        for f in gj['features']:
            g = f['geometry']
            parts = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
            for p in parts:
                a = np.radians(np.array(p, float))
                lines.append(np.stack([np.cos(a[:, 1]) * np.cos(a[:, 0]), np.cos(a[:, 1]) * np.sin(a[:, 0]), np.sin(a[:, 1])], 1))
        _T['plates'] = lines
    return _T['plates']

def shot_E(t, u):
    img = stars(7)
    R = lerp(430, 470, ease(u)); cx, cy = 540, 980
    lat0, lon0 = 18, -25 + (t - 35.0) * 6
    earth(img, cx, cy, R, lat0, lon0, (-0.5, 0.4, 0.75))
    M = EA.rot(lat0, lon0)
    pa = sm((t - 35.4) / 0.8)
    segs = []
    for ln in plates():
        X = ln @ M[:, 0]; Y = ln @ M[:, 1]; Z = ln @ M[:, 2]
        for i in range(len(ln) - 1):
            if Z[i] > 0.02 and Z[i + 1] > 0.02:
                segs.append(((cx + X[i] * R, cy - Y[i] * R), (cx + X[i + 1] * R, cy - Y[i + 1] * R), 0.35 + 0.65 * min(Z[i], Z[i + 1])))
    if pa > 0 and segs:
        fl = 0.85 + 0.15 * math.sin(t * 4)
        img += lines_layer(segs, 2, (0.9, 5.0), (0.9, 0.7))[..., None] * np.array([1.0, 0.42, 0.12]) * pa * fl
    return img, {'earth': [cx, cy, R]}

# ------------------------------------------------------------------------------------------------ F: the magnetic field
def shot_F(t, u):
    img = stars(9, 0.8)
    cx, cy, R = 640, 1000, 170
    za = sm((t - 38.2) / 0.7)
    back, front = [], []
    ph0 = t * 0.15
    for L in (1.8, 2.6, 3.6, 4.8):
        for j in range(8):
            phi = ph0 + j * math.pi / 4
            lam = np.linspace(-1.35, 1.35, 140)
            rr = L * np.cos(lam) ** 2
            keep = rr >= 1.0
            x = rr * np.cos(lam) * math.cos(phi); y = rr * np.sin(lam); z = rr * np.cos(lam) * math.sin(phi)
            x = np.where(x < 0, x * 0.72, x * (1 + 0.10 * rr ** 1.5))          # squeezed by the solar wind, stretched into a tail
            for i in range(len(lam) - 1):
                if not (keep[i] and keep[i + 1]): continue
                seg = ((cx + x[i] * R, cy - y[i] * R), (cx + x[i + 1] * R, cy - y[i + 1] * R), 0.25 + 0.35 * (z[i] > 0))
                (front if z[i] >= 0 else back).append(seg)
    col = np.array([0.35, 0.65, 1.0])
    img += lines_layer(back, 1, (0.8, 4.0), (0.6, 0.4))[..., None] * col * za * 0.6
    earth(img, cx, cy, R, 8, (t - 38) * 10 + 20, (-1.0, 0.1, 0.35))
    img += lines_layer(front, 1, (0.8, 4.0), (0.6, 0.4))[..., None] * col * za
    # aurorae round the poles
    au = za * (0.8 + 0.2 * math.sin(t * 5))
    for s in (1, -1):
        lay = np.zeros((H, W), np.float32)
        cv2.ellipse(lay, (int(cx * 8), int((cy - s * R * 0.90) * 8)), (int(R * 0.40 * 8), int(R * 0.07 * 8)), 0, 0 if s > 0 else 180, 180 if s > 0 else 360, 1.0, 2, cv2.LINE_AA, 3)
        img += (cv2.GaussianBlur(lay, (0, 0), 3) * 0.6 + cv2.GaussianBlur(lay, (0, 0), 12) * 0.9)[..., None] * np.array([0.2, 1.0, 0.45]) * au * 0.6
    # the solar wind from the left: particles with short trails, turned aside at the bow shock (not to scale)
    wa = sm((t - 38.0) / 0.6)
    rng = np.random.default_rng(5)
    segs = []
    xs0 = -3.6                                           # the nose of the bow shock (Earth radii)
    def path(y0, xw):
        xsh = xs0 + 0.09 * y0 * y0
        if xw <= xsh: return xw, y0
        sg = 1 if y0 >= 0 else -1
        return xw, y0 + sg * (xw - xsh) * (0.35 + 0.5 / (1 + abs(y0)))
    for j in range(480):
        y0 = rng.uniform(-6.5, 6.5); ph = rng.uniform(0, 1); sp = rng.uniform(0.7, 1.0); b = rng.uniform(0.15, 0.45)
        s_ = (t * 0.35 * sp + ph) % 1.0
        xw = -7.0 + s_ * 12.0
        x1, y1 = path(y0, xw); x2, y2 = path(y0, xw - 0.14)
        if math.hypot(x1, y1) < 1.6: continue
        fade = sm(s_ * 6) * (1 - sm((s_ - 0.8) / 0.2))
        segs.append(((cx + x2 * R, cy - y2 * R), (cx + x1 * R, cy - y1 * R), b * fade))
    img += lines_layer(segs, 1, (1.0, 3.5), (0.8, 0.35))[..., None] * np.array([1.0, 0.82, 0.5]) * wa
    shock = []
    yv = np.linspace(-6.5, 6.5, 120)
    xv = xs0 + 0.09 * yv * yv
    for i in range(119):
        shock.append(((cx + xv[i] * R, cy - yv[i] * R), (cx + xv[i + 1] * R, cy - yv[i + 1] * R), 0.3))
    img += lines_layer(shock, 2, (3.0, 16.0), (0.25, 0.6))[..., None] * np.array([1.0, 0.7, 0.4]) * wa * 0.45
    return img, {'earth': [cx, cy, R]}

# ------------------------------------------------------------------------------------------------ G: Jupiter and comets
JX, JY, JR = 760, 1050, 520
def comet_paths():
    if 'comets' not in _T:
        GM = 1.2e8
        out = []
        for (sx, sy, ty) in ((-120, 240, JY - 700), (-150, 1650, JY + 720), (-160, 520, JY - 640), (-100, 1880, JY + 800), (-140, 60, JY - 800)):
            p = np.array([sx, sy], float); d0 = np.array([JX, ty]) - p; v = d0 / np.linalg.norm(d0) * 650; pts = []
            for i in range(2000):
                d = np.array([JX, JY]) - p; r = np.linalg.norm(d)
                if r < JR * 1.05: break
                v += GM * d / r ** 3 * 0.004; p = p + v * 0.004
                if i % 2 == 0: pts.append(p.copy())
            out.append(np.array(pts))
        _T['comets'] = out
    return _T['comets']

def comet(img, pts, i, k=1.0, col=(0.75, 0.9, 1.0)):
    i = int(min(i, len(pts) - 1))
    if i < 2: return
    segs = []
    j0 = max(0, i - 60)
    for j in range(j0, i):
        segs.append(((pts[j, 0], pts[j, 1]), (pts[j + 1, 0], pts[j + 1, 1]), ((j - j0) / max(1, i - j0)) ** 2))
    img += lines_layer(segs, 2, (1.0, 6.0), (0.7, 0.6))[..., None] * np.asarray(col) * k
    glow(img, pts[i, 0], pts[i, 1], 5, col, 1.0 * k, core=3.0 * k)

def shot_G(t, u):
    img = stars(11)
    body(img, JX, JY, JR, 'jupiter', 5, (t - 41) * 6, (-0.75, 0.35, 0.55), gain=2.4)
    for j, pts in enumerate(comet_paths()):
        t0 = 41.6 + j * 0.65
        if t > t0: comet(img, pts, (t - t0) * 125 * 1.1)
    return img, {'jup': [JX, JY, JR]}

# ------------------------------------------------------------------------------------------------ H/I: the Moon and the axis
TILT = [(53.9, 23.4), (55.0, 41), (56.0, 14), (57.2, 63), (58.3, 80), (59.3, 36), (60.3, 6), (61.3, 57), (62.6, 33)]
def tilt(t):
    if t < 53.9: return 23.4 + 1.0 * math.sin(t * 1.1)
    return smooth(TILT, t)

def climate(t):
    env = sm((t - 59.6) / 0.6) * (1 - sm((t - 62.4) / 0.4))
    c = math.sin((t - 59.6) * 2.3)
    return max(0.0, c) * env, max(0.0, -c) * env

def axis_earth(img, t, cx, cy, R, k=1.0):
    th = tilt(t)
    ice, heat = climate(t)
    tmp = np.zeros_like(img)
    earth(tmp, cx, cy, R, 0, (t - 46) * 12, (-0.75, 0.25, 0.62), ice=ice, heat=heat)
    Mr = cv2.getRotationMatrix2D((cx, cy), -th, 1.0)
    tmp = cv2.warpAffine(tmp.astype(np.float32), Mr, (W, H))
    m = np.clip(R + 0.5 - np.hypot(*np.mgrid[0:H, 0:W][::-1].astype(np.float32) - np.array([cx, cy])[:, None, None]), 0, 1)
    img[:] = img * (1 - m[..., None] * k) + tmp * k
    # the axis, the vertical and the arc between them
    a = math.radians(th); dx, dy = math.sin(a), -math.cos(a)
    L = R + 150
    segs = [((cx - dx * L, cy - dy * L), (cx - dx * R * 1.0, cy - dy * R * 1.0), 0.9), ((cx + dx * R, cy + dy * R), (cx + dx * L, cy + dy * L), 0.9)]
    img += lines_layer(segs, 3, (1.0, 5.0), (0.8, 0.5))[..., None] * np.array([1.0, 0.85, 0.55]) * k
    ref = []
    for s in np.arange(-L, L, 22):
        if abs(s) > R: ref.append(((cx, cy + s), (cx, cy + s + 11), 0.4))
    img += lines_layer(ref, 1, (0.8, 2.0), (0.8, 0.2))[..., None] * np.array([0.7, 0.75, 0.85]) * k
    lay = np.zeros((H, W), np.float32)
    cv2.ellipse(lay, (int(cx * 8), int(cy * 8)), (int((R + 95) * 8), int((R + 95) * 8)), -90, 0, th, 1.0, 2, cv2.LINE_AA, 3)
    img += (cv2.GaussianBlur(lay, (0, 0), 1.0) + cv2.GaussianBlur(lay, (0, 0), 5) * 0.5)[..., None] * np.array([1.0, 0.85, 0.55]) * k
    lab_a = math.radians(th / 2)
    return th, (cx + math.sin(lab_a) * (R + 150), cy - math.cos(lab_a) * (R + 150))

def moon(img, t, cx, cy, k):
    ang = (t - 46.0) * 0.25 + 0.25
    mx, my = cx + 470 * math.cos(ang), cy + 150 * math.sin(ang)
    R = 78 * (1 + 0.08 * math.sin(ang))
    body(img, mx, my, R, 'moon_2k', 0, 0, (-0.75, 0.25, 0.62), k=k, gain=2.0)
    return math.sin(ang) < 0, (mx, my, R)

def shot_HI(t, u):
    img = stars(13)
    cx, cy, R = 540, 980, 300
    mk = 1 - sm((t - 53.9) / 1.0)
    lab = {}
    if mk > 0:
        ang = (t - 46.0) * 0.25 + 0.25
        if math.sin(ang) < 0:
            _, m = moon(img, t, cx, cy, mk); lab['moon'] = list(m)
    th, lp = axis_earth(img, t, cx, cy, R, 1.0)
    if mk > 0:
        ang = (t - 46.0) * 0.25 + 0.25
        if math.sin(ang) >= 0:
            _, m = moon(img, t, cx, cy, mk); lab['moon'] = list(m)
    lab['tilt'] = [th, lp[0], lp[1]]
    lab['clim'] = list(climate(t))
    return img, lab

# ------------------------------------------------------------------------------------------------ J: all together
def shot_J(t, u):
    img = stars(15)
    lab = {}
    gk = sm((t - 65.5) / 0.6)
    glow(img, 540, 960, 210, (0.3, 0.55, 1.0), 0.03 + 0.10 * gk)
    earth(img, 540, 960, 170, 20, 10 + t * 3, (-0.6, 0.35, 0.7), k=0.55 + 0.45 * gk)
    return img, lab

# ------------------------------------------------------------------------------------------------ K: Kepler and the doubt
def kstars():
    if 'kst' not in _T:
        rng = np.random.default_rng(9)
        pts = []
        while len(pts) < 30:
            p = (rng.uniform(110, 970), rng.uniform(560, 1640))
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 150 for q in pts): pts.append(p)
        has = rng.random(len(pts)) < 0.42
        _T['kst'] = (np.array(pts), has, rng.uniform(0, 6.3, len(pts)), rng.uniform(0.7, 1.3, len(pts)))
    return _T['kst']

def shot_K(t, u):
    img = stars(17, 0.8)
    lab = {}
    if t < 78.4:
        P, has, ph, sz = kstars()
        sa = sm((t - 69.4) / 0.8)
        pts = [(x, y, 6.0 * s, 1.0 * sa) for (x, y), s in zip(P, sz)]
        soft_dots(img, pts, (1.0, 0.85, 0.6), 1.4, 12.0, 2.4)
        order = np.argsort(P[:, 1] * 3 + P[:, 0])
        n_has = 0; shown = 0
        for rank, i in enumerate(order):
            ta = 70.4 + rank * 0.2
            if t < ta: continue
            shown += 1
            if not has[i]: continue
            n_has += 1
            oa = sm((t - ta) / 0.4)
            x, y = P[i]
            lay = np.zeros((H, W), np.float32)
            cv2.ellipse(lay, (int(x * 8), int(y * 8)), (int(46 * 8), int(16 * 8)), -12, 0, 360, 1.0, 1, cv2.LINE_AA, 3)
            img += (cv2.GaussianBlur(lay, (0, 0), 0.8) + cv2.GaussianBlur(lay, (0, 0), 4) * 0.5)[..., None] * np.array([0.3, 1.0, 0.5]) * oa * 0.8
            a = ph[i] + t * 1.2
            ox, oy = 46 * math.cos(a), 16 * math.sin(a)
            c, s_ = math.cos(math.radians(-12)), math.sin(math.radians(-12))
            px, py = x + ox * c - oy * s_, y + ox * s_ + oy * c
            if math.sin(a) > 0 or True:
                glow(img, px, py, 3.5, (0.35, 0.8, 1.0), 1.0 * oa, core=1.5 * oa)
        lab['count'] = [n_has, shown]
    else:
        ja = sm((t - 78.2) / 0.6)
        jx, jy, jr = 540, 1000, 150
        body(img, jx, jy, jr, 'jupiter_2k', 5, t * 6, (-0.75, 0.35, 0.55), k=ja, gain=2.4, atm=(0.9, 0.8, 0.6))
        # two paths drawn as arrows: one flung away, one thrown inwards
        for sgn, col, key in ((1, (0.45, 0.8, 1.0), 'out'), (-1, (1.0, 0.45, 0.3), 'in')):
            q = np.linspace(0, 1, 60)
            xs = jx - 480 + q * 420 + sgn * 0 ; ys = jy - sgn * 300 + sgn * q * 120
            # bend round the planet and leave
            ang0 = math.atan2(ys[-1] - jy, xs[-1] - jx)
            arc = np.linspace(0, sgn * 1.6, 30)
            rr = math.hypot(xs[-1] - jx, ys[-1] - jy)
            ax_ = jx + rr * np.cos(ang0 + arc); ay_ = jy + rr * np.sin(ang0 + arc)
            ex = ax_[-1] + np.linspace(0, 1, 30) * (300 if sgn > 0 else -360) * math.cos(ang0 + arc[-1] + sgn * 0.6)
            ey = ay_[-1] + np.linspace(0, 1, 30) * (300 if sgn > 0 else -360) * math.sin(ang0 + arc[-1] + sgn * 0.6)
            px_ = np.concatenate([xs, ax_, ex]); py_ = np.concatenate([ys, ay_, ey])
            f = sm((t - 78.6 - (0 if sgn > 0 else 0.6)) / 1.4)
            n = int(len(px_) * f)
            segs = [((px_[i], py_[i]), (px_[i + 1], py_[i + 1]), 0.8 if (i // 3) % 2 == 0 else 0.0) for i in range(max(0, n - 1))]
            img += lines_layer(segs, 2, (0.9, 4.0), (0.9, 0.4))[..., None] * np.asarray(col) * ja
            if n > 1: lab[key] = [float(px_[n - 1]), float(py_[n - 1]), f]
        lab['jup'] = [jx, jy, jr, ja]
    return img, lab

# ------------------------------------------------------------------------------------------------ L: us, and a glass round us
def shot_L(t, u):
    img = stars(3)
    draw_field(img, t, 60 + (t - 81.3) * 0.8, k=0.45, skip=HERO_IDS())
    R = lerp(230, 270, ease(u)); cx, cy = 540, 1000
    glow(img, cx, cy, R * 1.15, (0.25, 0.5, 1.0), 0.05)
    earth(img, cx, cy, R, 22, 30 + t * 2, (-0.6, 0.35, 0.7))
    ga = sm((t - 88.0) / 2.2)
    if ga > 0:
        Rg = R * 1.75
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot(xx - cx, yy - cy) / Rg
        ins = d < 1
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        fr = (1 - nz) ** 2.5 * ins
        e = hexf(xx - cx, yy - cy, Rg * 0.16)
        mesh = np.exp(-e / 1.2) * ins * (0.25 + 0.75 * fr)
        hl = np.exp(-(((xx - (cx - Rg * 0.45)) / (Rg * 0.22)) ** 2 + ((yy - (cy - Rg * 0.5)) / (Rg * 0.12)) ** 2))
        img = img * (1 - 0.15 * ga * ins[..., None]) + ((fr * 0.25 + mesh * 0.10 + hl * 0.35 * ins) * ga)[..., None] * np.array([0.7, 0.85, 1.0])
    return img, {}

# ------------------------------------------------------------------------------------------------ the chain of windows
CHAIN_T = [26.93, 32.40, 35.51, 38.37, 41.69, 46.53]
def chain_pos(k, t):
    x0, y0 = 540 + (k - 2.5) * 168, 1650
    f = ease((t - 62.35 - k * 0.06) / 1.2)
    if f <= 0: return x0, y0, 64
    a = math.radians(-90 + k * 60)
    return lerp(x0, 540 + 360 * math.cos(a), f), lerp(y0, 960 + 360 * math.sin(a), f), lerp(64, 96, f)

SNAP = {0: ('C', 29.5, (540, 860), 530), 1: ('D', 34.0, (540, 960), 530), 2: ('E', 37.0, (540, 980), 470),
        3: ('F', 40.0, (560, 1000), 430), 4: ('G', 44.0, (640, 960), 420), 5: ('H', 50.0, (640, 980), 480)}
def snapshot(k):
    key = ('snap', k)
    if key not in _T:
        name, ts, (sx, sy), half = SNAP[k]
        fn = dict(SHOTS_BY)[name]
        a, b = [(s[1], s[2]) for s in SHOTS if s[0] == name][0]
        img, _ = fn(ts, (ts - a) / (b - a))
        crop = tone(img)[int(sy - half):int(sy + half), int(sx - half):int(sx + half)]
        _T[key] = cv2.resize(crop.astype(np.float32), (240, 240), interpolation=cv2.INTER_AREA)
    return _T[key]

def hud(img, t, lab):
    vis = sm((t - 22.8) / 0.8) * (1 - sm((t - 67.4) / 0.6))
    if vis <= 0: return
    together = sm((t - 65.55) / 0.5) * (1 - sm((t - 67.4) / 0.6))
    pos = [chain_pos(k, t) for k in range(6)]
    # the links between the windows (fade once they leave the row)
    rowk = 1 - sm((t - 62.35) / 0.5)
    segs = []
    for k in range(5):
        (x0, y0, r0), (x1, y1, r1) = pos[k], pos[k + 1]
        lit = 1.0 if t > CHAIN_T[k + 1] else 0.35
        for j in range(3):
            f = (j + 1) / 4
            xm = lerp(x0 + r0, x1 - r1, f); segs.append(((xm - 9, y0), (xm + 9, y0), lit))
    if rowk > 0:
        img += lines_layer(segs, 3, (1.0, 4.0), (0.8, 0.4))[..., None] * np.array([0.8, 0.75, 0.6]) * vis * rowk
    if together > 0:
        segs = []
        for x, y, r in pos:
            d = math.hypot(x - 540, y - 960); ux, uy = (540 - x) / d, (960 - y) / d
            segs.append(((x + ux * r, y + uy * r), (540 - ux * 185, 960 - uy * 185), 1.0))   # from the window's rim to the Earth's limb
        img += lines_layer(segs, 2, (1.0, 8.0), (0.7, 0.8))[..., None] * np.array([1.0, 0.8, 0.45]) * together * 0.8
    lab['chain'] = []
    for k in range(6):
        x, y, r = pos[k]
        fill = sm((t - CHAIN_T[k]) / 0.4)
        F2.ring(img, x, y, r, (0.5, 0.6, 0.8), 0.35 * vis * (1 - fill), w=2)
        if fill > 0:
            flash = math.exp(-((t - CHAIN_T[k] - 0.2) / 0.25) ** 2)
            porthole(img, snapshot(k), x, y, r, fill * vis, (1.0, 0.85, 0.5), glow_k=0.6 + 1.5 * flash + 1.0 * together)
        lab['chain'].append([k, x, y, r, fill * vis])

SHOTS = [('A', 0.0, 10.9, shot_A), ('B', 10.6, 26.8, shot_B), ('C', 26.5, 32.3, shot_C), ('D', 32.0, 35.3, shot_D),
         ('E', 35.0, 38.2, shot_E), ('F', 37.9, 41.5, shot_F), ('G', 41.2, 46.4, shot_G), ('H', 46.1, 62.6, shot_HI),
         ('J', 62.3, 67.6, shot_J), ('K', 67.3, 81.6, shot_K), ('L', 81.3, DUR + 1, shot_L)]
SHOTS_BY = [(s[0], s[3]) for s in SHOTS]

def draw(i):
    t = i / FPS
    act = [s for s in SHOTS if s[1] <= t < s[2]]
    outs = []
    for name, a, b, fn in act:
        img, lab = fn(t, (t - a) / (b - a))
        outs.append((name, a, b, img, lab))
    if len(outs) == 1:
        img = outs[0][3]; lab = dict(outs[0][4], shot=outs[0][0])
    else:
        (n0, a0, b0, i0, l0), (n1, a1, b1, i1, l1) = outs[0], outs[1]
        w = sm((t - a1) / (b0 - a1))
        img = tone(i0) * (1 - w) + tone(i1) * w
        img = np.clip(img, 0, 1) ** 2.2                 # back to linear, roughly, for the hud
        lab = dict(l1 if w > 0.5 else l0, shot=n1 if w > 0.5 else n0, mix=w)
        img = _untone(img)
    hud(img, t, lab)
    out = tone(img)
    out = out + (np.random.default_rng(i).random((H, W, 1), np.float32) - 0.5) / 255.0
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
    return i, F1.clean(lab)

def _untone(lin_ish):
    """invert tone(): display^2.2 = y/(1+0.35y)  ->  y = d/(1-0.35d)"""
    d = np.clip(lin_ish, 0, 0.999)
    return d / np.maximum(1 - 0.35 * d, 1e-3)

def init():
    cv2.setNumThreads(1)

if __name__ == '__main__':
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    t1 = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    os.makedirs(FR, exist_ok=True)
    lp = os.path.join(WK, 'labels.json')
    labels = json.load(open(lp)) if os.path.exists(lp) else {}
    todo = list(range(int(round(t0 * FPS)), int(round(t1 * FPS)), step))
    with Pool(workers, initializer=init) as p:
        for n, (i, lab) in enumerate(p.imap(draw, todo, chunksize=4)):
            labels[str(i)] = lab
            if n % 300 == 0: print(n, '/', len(todo), flush=True)
    json.dump(labels, open(lp, 'w'))
    print('done', len(todo))

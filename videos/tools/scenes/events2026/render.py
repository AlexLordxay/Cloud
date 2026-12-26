# «2026-й у небі: 8 подій року» — рух камери по СПРАВЖНІХ фото (лише кадрування, масштаб, тон; нічого не домальовано).
#   python3 scenes/events2026/render.py [t1 t2 …]   (з videos/tools; з часами — лише ці кадри) -> work/events2026/frames, labels.json
import os, sys, json, numpy as np, cv2
from multiprocessing import Pool
cv2.setNumThreads(1)
HERE = os.path.dirname(os.path.abspath(__file__)); PH = os.path.join(HERE, 'photos'); WK = 'work/events2026'
TR = int(os.environ.get('TR', 1)); FR = os.environ.get('FR', 'frames')
W, H, FPS = 1080, 1920, 30; DUR = json.load(open(os.path.join(HERE, 'scene.json')))['duration']
def rd(n): return cv2.imread(os.path.join(PH, n))
def tile(im, cx, cy, r, f0=1.22, f1=1.45):   # диск на чорному: м'який край, щоб межа знімка не читалась
    y, x = np.mgrid[:im.shape[0], :im.shape[1]]; d = np.hypot(x - cx, y - cy) / r
    return (im * np.clip((f1 - d) / (f1 - f0), 0, 1)[..., None]).astype(np.uint8)
def pyr(im):
    o = [im]
    while min(o[-1].shape[:2]) > 500: o.append(cv2.resize(o[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    return o
def load():
    I = {}
    I['aur'] = rd('01_aurora_iss.jpg'); I['aur2'] = rd('01_aurora_purple.jpg'); I['p2'] = rd('02_ring_proba2.png'); I['ring'] = rd('02_ring_concordia.jpg')
    ph = rd('03_moon_phases.jpg'); q = [(0, 0, 807, 771, 508), (1500, 0, 765, 763, 510), (0, 1507, 748, 818, 512), (1500, 1507, 763, 824, 514)]
    for k, (x, y, cx, cy, r) in enumerate(q): I[f'ph{k}'] = tile(ph[y:y + 1500, x:x + 1500], cx, cy, r, 1.1, 1.4)
    I['red'] = rd('03_moon_red.jpg'); I['launch'] = rd('04_launch.jpg'); I['es'] = rd('04_earthset.jpg')
    I['jv'] = np.ascontiguousarray(np.rot90(rd('05_venus_jupiter.jpg'))); I['jv2'] = rd('05_venus_jupiter.jpg'); I['cor'] = rd('06_corona_spain.jpg'); j = rd('06_diamond_ring.jpg')
    for k in range(3): I[f'dr{k}'] = j[k * 1920:(k + 1) * 1920]
    I['pbd'] = rd('07_pale_blue_dot.jpg'); I['moon'] = rd('08_full_moon.jpg')
    return I
Q = [(807, 771, 508), (765, 763, 510), (748, 818, 512), (763, 824, 514)]
# (t0, t1, знімок, (cx, cy, висота вікна) початок, те саме кінець, гамма, яскравість, нова подія?)
# Знімки з «3» на початку — готові 3D-кадри (d3/comp.py), решта — справжні фото; на стиках об'єкти суміщено
S = [(0.0, 5.75, '3aurA', None, None, 1, 1, 0), (5.75, 9.75, 'aur2', (2300, 2150, 3500), (2650, 2330, 2850), .62, 1.25, 1), (9.75, 13.85, '3aurB', None, None, 1, 1, 0),
     (13.85, 17.45, '3ring', None, None, 1, 1, 1), (17.45, 21.45, 'ring', (1652, 1695, 2300), (1652, 1695, 1880), 1, 1.05, 0),
     (21.45, 24.6, '3lunar', None, None, 1, 1, 1)]
c = [24.6, 25.4, 26.1, 26.9]
for k in range(1, 4):
    x, y, r = Q[k]; z = lambda t, r=r: r * 1920 / (385 + 9 * (t - 21.45))
    S.append((c[k - 1], c[k], f'ph{k}', (x, y, z(c[k - 1])), (x, y, z(c[k])), .92, 1.1, 0))
S += [(26.9, 28.4, 'red', (0, 0, 1), (0, 0, 1), .9, 1.1, 0),
      (28.4, 31.4, 'launch', (2010, 1805, 3600), (1990, 1560, 3090), .95, 1.03, 1), (31.4, 35.3, '3orion', None, None, 1, 1, 0), (35.3, 38.4, 'es', (2560, 1856, 3712), (2560, 1950, 3000), .85, 1.05, 0),
      (38.4, 43.2, '3planets', None, None, 1, 1, 1), (43.2, 45.8, 'jv', (1280, 1890, 3620), (1265, 1890, 3420), 1.05, 1, 0),
      (45.8, 49.6, '3sea', None, None, 1, 1, 1), (49.6, 51.2, 'cor', (962, 967, 1535), (962, 967, 1420), .95, 1, 0),
      (51.2, 52.1, 'dr1', (953, 962, 1690), (953, 962, 1630), .9, 1.1, 0), (52.1, 53.0, 'dr2', (953, 965, 1630), (953, 965, 1560), .9, 1.1, 0),
      (53.0, 58.2, '3voy', None, None, 1, 1, 1), (58.2, 61.8, 'pbd', None, None, 1, 1.05, 0),
      (61.8, 64.5, '3moonrise', None, None, 1, 1, 1), (64.5, 67.0, 'moon', (518, 510, 1851), (518, 510, 1690), .95, 1.08, 0)]
GRID = [('aur', 3900, 1700, 3000), ('ring', 1652, 1695, 1500), ('ph3', 763, 824, 1300), ('es', 2560, 1950, 2500), ('jv2', 1920, 1280, 1750), ('cor', 962, 967, 1000), ('pbd', None, None, 700), ('moon', 518, 510, 1010)]
def locate(I):
    global DOT, VEN, JUP
    def pk(im, x0, y0, x1, y1):
        g = cv2.GaussianBlur(im[y0:y1, x0:x1].max(2).astype(np.float32), (0, 0), 3); y, x = np.unravel_index(g.argmax(), g.shape); return x0 + int(x), y0 + int(y)
    DOT = pk(I['pbd'].astype(np.float32) - cv2.blur(I['pbd'], (61, 61)), 2900, 2450, 3300, 2950); VEN = pk(I['jv'], 600, 500, 1400, 1300); JUP = pk(I['jv'], 1200, 2500, 1900, 3300)
    g = cv2.GaussianBlur(I['red'][..., 2], (0, 0), 3) > 60; n, _, st, ce = cv2.connectedComponentsWithStats(g.astype(np.uint8)); b = 1 + st[1:, 4].argmax()
    x, y, w, h = st[b][:4]; rc = (x + w / 2, y + h / 2, max(w, h) / 2)
    for i, s in enumerate(S):
        if s[2] == 'pbd': S[i] = s[:3] + ((DOT[0] - 350, DOT[1], 5150), (DOT[0], DOT[1], 900)) + s[5:]
        if s[2] == 'red': S[i] = s[:3] + ((rc[0], rc[1], rc[2] * 1920 / 430), (rc[0], rc[1], rc[2] * 1920 / 455)) + s[5:]
    return rc
def view(name, cx, cy, vh, gam=1, gain=1, w=W, h=H):
    im = P[name][0]; s = h / vh; l = 0
    if name not in PAD:   # не виходити за край знімка
        hh, ww = im.shape[:2]; vh = min(vh, hh, ww * h / w); s = h / vh; vw = w / s; cx = min(max(cx, vw / 2), ww - vw / 2); cy = min(max(cy, vh / 2), hh - vh / 2)
    while s * 2 ** (l + 1) <= 1.0 and l + 1 < len(P[name]): l += 1
    k = 2 ** l; src = P[name][l]; z = s * k; off = (k - 1) / 2 / k
    M = np.float32([[z, 0, w / 2 - z * (cx / k - off)], [0, z, h / 2 - z * (cy / k - off)]])
    o = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=PAD.get(name, (0, 0, 0)))
    return (255 * np.clip(np.clip(o / 255., 0, 1) ** gam * gain, 0, 1)).astype(np.float32), (cx, cy, s)
def shot(i, t, zoom=1.0):
    if S[i][2][0] == '3':
        f = os.path.join(WK, 'd3', S[i][2][1:], f'f_{round(t * FPS):05d}.jpg'); im = cv2.imread(f)
        if im is None: raise FileNotFoundError(f)
        return im.astype(np.float32), (W / 2, H / 2, 1.0)
    a, b, n, p, q, g, k, _ = S[i]; u = (t - a) / (b - a); e = .75 * u + .25 * (u * u * (3 - 2 * u)) if 0 <= u <= 1 else u
    if n == 'pbd': e = np.clip(u * 1.12, 0, 1) ** 1.15
    vh = p[2] * (q[2] / p[2]) ** e; m = e if abs(q[2] / p[2] - 1) < .02 else (vh - p[2]) / (q[2] - p[2])   # центр іде разом із масштабом
    x, y = p[0] + (q[0] - p[0]) * m, p[1] + (q[1] - p[1]) * m
    if n == 'cor':     # фото корони йде точно за наїздом 3D-камери (d3/flat.py: sea), далі росте само
        z = sm((t - 47.75) / 1.75); fov = 13.0 * (1.545 / 13.0) ** z; r = .267 * H / fov * (1 + .075 * sm((t - 49.3) / 2.2) * 1.0); cy = (2.35 * (1 - z ** .55) + 3.55 * z ** .55) if z > 0 else 2.35; vh = 270.0 * H / r; x, y = 962, 967 + (3.55 - cy) * H / fov * vh / H
    if n == 'moon':    # і фото повні — за Місяцем, що сходить (d3/flat.py: moonrise)
        u3 = sm((t - 61.0) / 3.7); my = 1690 - (1690 - 962.0) * u3; r = 444.0 * (1 + .10 * sm((t - 64.2) / 3.4)); vh = 428.0 * H / r; x, y = 518, 510 - (my - H / 2) * vh / H
    return view(n, x, y, vh / zoom, g, k)
def sm(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
GX, GY, GW, GH, GG = 42, 452, 490, 268, 16          # сітка фіналу: край, верх, розмір плитки, проміжок (captions.py малює рамку там само)
SEL0, SELD = 67.75, .36                              # рамка: початок і час на кожне фото
def grid(t):
    o = np.zeros((H, W, 3), np.float32); o[:] = (14, 8, 5); u = t - 67.0; sel = (t - SEL0) / SELD
    L = [max(0, min(sm((sel - k + .25) / .3), sm((k + 1.2 - sel) / .3))) if k < 7 else sm((sel - 6.75) / .3) for k in range(8)]
    for k in sorted(range(8), key=lambda k: L[k]):
        n, x, y, vh = GRID[k]; e = 1 + .07 * L[k]; w, h = int(GW * e / 2) * 2, int(GH * e / 2) * 2
        if n == 'pbd': x, y = DOT
        im, _ = view(n, x, y, vh * (1.1 - .08 * L[k]), {'aur': .72, 'es': .85, 'ph3': .9}.get(n, 1), 1.08, w, h); al = sm((u - .06 * k) / .3)
        X = GX + (k % 2) * (GW + GG) - (w - GW) // 2; Y = GY + (k // 2) * (GH + GG) - (h - GH) // 2
        o[Y:Y + h, X:X + w] = o[Y:Y + h, X:X + w] * (1 - al) + im * al * (.62 + .43 * L[k])
    return o
def render(f):
    t = f / FPS; lab = {}
    if t >= 67.0: o = grid(t)
    else:
        i = next(k for k, s in enumerate(S) if s[0] <= t < s[1]); o, (cx, cy, s) = shot(i, t)
        for name, (x, y) in {'jv': (('Венера', VEN), ('Юпітер', JUP)), 'pbd': (('Земля', DOT),)}.get(S[i][2], ()): lab[name] = [W / 2 + (x - cx) * s, H / 2 + (y - cy) * s]
    for i in range(1, len(S) + 1):   # переходи: i — новий знімок (len(S) — сітка фіналу)
        c = S[i][0] if i < len(S) else 67.0; ev = i == len(S) or S[i][7]; D = (.55 if TR == 1 else .5 if TR == 2 else .5) if ev else .5 if '3orion' in (S[i][2],) else min(.8, .48 * min(S[i - 1][1] - S[i - 1][0], S[i][1] - S[i][0]))   # усередині факту: довге непомітне перетікання
        if abs(t - c) >= D: continue
        A = shot(i - 1, t)[0]; B = (shot(i, t)[0] if i < len(S) else grid(t)); u = (t - c + D) / (2 * D)
        if not ev or TR == 1: w = sm(u); o = A * (1 - w) + B * w                      # плавне розчинення
        elif TR == 2: o = A * sm(1 - u / .5) if u < .5 else B * sm((u - .5) / .5)        # через темряву
        else:                                                                         # смуга світла веде за собою новий кадр
            y, x = np.mgrid[:H, :W].astype(np.float32); d = (x + .35 * y) / (W + .35 * H); q = -.25 + 1.5 * (.5 * u + .5 * sm(u)); w = np.clip((q - d) / .22 + .5, 0, 1); w = (w * w * (3 - 2 * w))[..., None]
            g = np.exp(-((q - d) / .10) ** 2)[..., None] * np.sin(np.pi * u) ** .7; o = A * (1 - w) + B * w + g * np.float32((95, 150, 205)) * .75
        break
    p = os.path.join(WK, FR, f'f_{f:05d}.jpg'); cv2.imwrite(p, np.clip(o, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95]); return f, lab
def init():
    global P, PAD
    I = load(); PAD = {}
    rc = locate(I)
    def ed(im): return tuple(float(v) for v in np.median(np.vstack([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3)]), 0))
    r = I['red']; bg = np.array(ed(r)); y, x = np.mgrid[:r.shape[0], :r.shape[1]]; e = np.clip(np.minimum(np.minimum(x, r.shape[1] - 1 - x), np.minimum(y, r.shape[0] - 1 - y)) / 90., 0, 1)[..., None]
    I['red'] = (r * e + bg * (1 - e)).astype(np.uint8); PAD['red'] = tuple(bg)
    I['moon'] = tile(I['moon'], 518, 510, 428, 1.02, 1.17); m = I['p2']; I['p2'] = tile(m, 512, 512, 512, .78, .9)
    for n in ('moon', 'p2', 'ph0', 'ph1', 'ph2', 'ph3'): PAD[n] = (0, 0, 0)
    PAD['cor'] = ed(I['cor'])
    P = {k: pyr(v) for k, v in I.items()}
if __name__ == '__main__':
    os.makedirs(WK + '/' + FR, exist_ok=True); init(); print('dot', DOT, 'venus', VEN, 'jupiter', JUP, flush=True)
    F = (list(range(int(float(sys.argv[2]) * FPS), int(DUR * FPS))) if sys.argv[1:2] == ['from'] else list(range(int(float(sys.argv[2]) * FPS), int(float(sys.argv[3]) * FPS))) if sys.argv[1:2] == ['range'] else [int(float(a) * FPS) for a in sys.argv[1:]]) or list(range(int(DUR * FPS)))
    with Pool(4) as p: R = p.map(render, F, chunksize=8)     # fork: знімки спільні
    if len(sys.argv) == 1 or not os.path.exists(WK + '/labels.json'): json.dump({f: l for f, l in R if l}, open(WK + '/labels.json', 'w'))
    else: L = json.load(open(WK + '/labels.json')); L.update({str(f): l for f, l in R if l}); json.dump(L, open(WK + '/labels.json', 'w'))
    print('rendered', len(R))

# Плакат «Космос у мить твого народження»: Земля з орбіти в ту хвилину (справжні день і ніч, місто світиться), над нею — планети
# на справжніх напрямках від Сонця (відстані й розміри умовні), фаза Місяця. З videos/tools:
#   python3 scenes/birthposter/poster.py out.jpg "6 січня 1999" 1999-01-06T19:00 "Вижниця" 48.25 25.19 "21:00" [ширина]
import os, sys, math, json, numpy as np, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('..', 'year2026'), ('..', '..'))]
OUT, TITLE, UT, CITY, LAT, LON, HM = sys.argv[1:8]; LAT, LON = float(LAT), float(LON); WW = int(sys.argv[8]) if len(sys.argv) > 8 else 1600
import eng as E; E.W, E.H = WW, WW * 3 // 2; E.PX = E.W / 1080.0
import nycomp as C, saturn as SA, aurora as AU, importlib.util
from PIL import Image, ImageDraw, ImageFilter
sp = importlib.util.spec_from_file_location('r26', os.path.join(HERE, '..', 'year2026', 'render.py')); R26 = importlib.util.module_from_spec(sp); sp.loader.exec_module(R26)
W, H, U = E.W, E.H, E.W / 1600.0; F3 = np.float32; T = A.Time.Parse(UT + ':00Z'); vec = lambda v: np.array([v.x, v.y, v.z]); tex = lambda n, g=2.2: np.ascontiguousarray((cv2.imread(os.path.join(SA.TX, n))[..., ::-1].astype(F3) / 255) ** g); FLAT = np.ascontiguousarray(np.tile(F3([0, 0, 1]), (4, 4, 1)))
def shift(c, dx, dy, img): return cv2.warpAffine(img, F3([[1, 0, dx], [0, 1, dy]]), (W, H))
def ball(img, c, P, R, sun, t, spin=0.0, gain=1.4, axis=(0, 0, 1), amb=.0):
    z = E.nrm(axis); x = E.nrm(np.cross(z, [.3, 1, .1])); Q = E.rz(-spin) @ np.stack([x, np.cross(z, x), z]); R26.k_moon(img, *[np.ascontiguousarray(np.asarray(v, float)) for v in (c[0] - P, c[1], c[2], c[3])], c[4], float(R), np.ascontiguousarray(Q), t, FLAT, np.ascontiguousarray(E.nrm(sun)), np.ascontiguousarray(E.nrm(c[0] - P)), gain, amb, 1.0)
# ---------------------------------------------------------------- тло: справжні зорі за Землею
g = math.radians(A.SiderealTime(T) * 15); sun = E.rz(-g) @ E.nrm(vec(A.GeoVector(A.Body.Sun, T, True)))
cE = AU.cam_ll(LAT - 17.5, LON - 1.5, 1500, LAT + 13.5, LON + .8, 0, 74); img = np.zeros((H, W, 3), F3)
s = E.rz(g); cs = tuple(s @ np.asarray(v) for v in cE[:4]) + (cE[4],); E.sky(img, cs, gain=.85, band=1.5); bgd = img * F3((.80, .92, 1.30)); yy, xx = np.mgrid[:H, :W].astype(F3)
def cloud(sd, o_=6):
    r = np.random.default_rng(sd); a = np.zeros((H, W), F3)
    for k in range(o_): n_ = 3 * 2 ** k; a += cv2.resize(r.standard_normal((n_ * 3 // 2 + 2, n_ + 2)).astype(F3), (W, H), interpolation=cv2.INTER_CUBIC) * .56 ** k
    a = (a - a.mean()) / a.std(); return a
n1, n2, n3 = cloud(5), cloud(8), cloud(13); wx = np.clip(.5 + .42 * n1, 0, 1.6) ** 2; v_ = np.exp(-((yy / H - .38 + .05 * n3) / .34) ** 2)
bgd += (wx * v_)[..., None] * F3((.010, .017, .054)) + (np.clip(.3 + .5 * n2, 0, 2) ** 2 * v_)[..., None] * F3((.027, .008, .049)) + (np.clip(.1 + .5 * n1 * n2, 0, 2) * v_)[..., None] * F3((.003, .019, .031)) + F3((.0035, .0055, .017)); r_ = np.random.default_rng(3); m_ = 2600; E.points(bgd, r_.uniform(0, W, m_), r_.uniform(0, .74 * H, m_), .55 * E.PX * r_.uniform(.7, 1.3, m_), (r_.uniform(.05, .9, m_) ** 3)[:, None] * F3((.8, .9, 1)))
# ---------------------------------------------------------------- Земля
earth = bgd * 0; E.earth(earth, cE, np.zeros(3), 0.0, sun, night_k=6.5, expo=.42, cloud_k=.20, glow_k=.8, ml=.016, det=.4)
DY = .255 * H; earth = shift(None, 0, DY, earth); K = AU.ll(LAT, LON, 2.0); x, y, z = E.project(cE, K); cx, cy = float(x[0]), float(y[0]) + DY
tmp = np.zeros_like(earth); ua = AU.ll(AU.UA[:, 1], AU.UA[:, 0], 3.0); E.thread(tmp, cE, ua, .42, sig=.8, occ=[(np.zeros(3), E.RE)], halo=.12); earth += shift(None, 0, DY, tmp)
yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx + .5 - W / 2) / cE[4]; Y = -(yy + .5 - DY - H / 2) / cE[4]; d = [cE[1][i] + X * cE[2][i] + Y * cE[3][i] for i in range(3)]; n = np.sqrt(sum(q * q for q in d)); b = sum(d[i] / n * cE[0][i] for i in range(3)); r2 = float(cE[0] @ cE[0]); hm = np.sqrt(np.maximum(r2 - b * b, 0)) - E.RE; on = np.clip(1 - hm / 4, 0, 1)[..., None]
rim = np.where(hm > 0, np.exp(-hm / 26.0), np.exp(np.maximum(hm, -900) / 95) * .75); az = np.clip((xx / W - .5) * 1.1, -1, 1); img = bgd * (1 - on) + earth + (rim * .62)[..., None] * F3((.10, .32, .95)) + (np.exp(-np.maximum(hm, 0) / 9) * (hm > -30) * .16)[..., None] * F3((.55, .8, 1))
# ---------------------------------------------------------------- планети: справжні напрямки від Сонця, кола-орбіти, Земля — найближче до нас
EQ = np.array(A.Rotation_EQJ_ECL().rot).T; NM = ['Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune']; UK = ['Меркурій', 'Венера', 'Земля', 'Марс', 'Юпітер', 'Сатурн', 'Уран', 'Нептун']
L = {}
for q in NM: v = EQ @ vec(A.HelioVector(getattr(A.Body, q), T)); L[q] = math.atan2(v[1], v[0])
print({k: round(math.degrees(v) % 360, 1) for k, v in L.items()}, 'фаза', round(100 * A.Illumination(A.Body.Moon, T).phase_fraction), 'Сонце над містом', round(A.Horizon(T, A.Observer(LAT, LON, 300), *(lambda e: (e.ra, e.dec))(A.Equator(A.Body.Sun, T, A.Observer(LAT, LON, 300), True, True)), A.Refraction.Airless).altitude))
RO = [1.05, 1.62, 2.25, 2.88, 3.72, 4.66, 5.45, 6.15]; RP = [.155, .225, .245, .195, .56, .47, .33, .32]; el = math.radians(39); D = 25.0; o = np.array([0, -D * math.cos(el), D * math.sin(el)]); c = E.cam_dir(o, -o, (0, 0, 1), 43.5); a0 = -math.pi / 2 - L['Earth']; SY = -.128 * H
sysm = np.zeros_like(img); cov = np.zeros((H, W, 1), F3); th = np.linspace(0, 2 * math.pi, 900)
for i, r in enumerate(RO): w = .30 + .55 * np.clip(np.cos(th - (L[NM[i]] + a0) + .0), 0, 1) ** 3; lag = (L[NM[i]] + a0 - th) % (2 * math.pi); w = .20 + 1.15 * np.exp(-lag / .85); E.thread(sysm, c, np.stack([r * np.cos(th), r * np.sin(th), 0 * th], 1), w, col=(1, .74, .36) if i != 2 else (.55, .85, 1), sig=.95 if i != 2 else 1.3, halo=.10)
x, y, z = E.project(c, np.zeros(3)); sx, sy = float(x[0]), float(y[0]); gl = np.zeros_like(img); E.sun_glare(gl, sx, sy, 26 * U, gain=.95, disc=16, size=.62, rays=1.5, col=(1, .74, .36)); sysm += gl; P = {}
order = sorted(range(8), key=lambda i: -np.linalg.norm(np.array([RO[i] * math.cos(L[NM[i]] + a0), RO[i] * math.sin(L[NM[i]] + a0), 0]) - o))
FN = dict(Mercury='mercury.jpg', Venus='venus_atmosphere.jpg', Earth='earth_day.jpg', Mars='mars.jpg', Jupiter='jupiter.jpg', Saturn='saturn.jpg', Uranus='uranus.jpg', Neptune='neptune.jpg')
for i in order:
    q = NM[i]; a = L[q] + a0; p = np.array([RO[i] * math.cos(a), RO[i] * math.sin(a), 0.0]); x, y, z = E.project(c, p); r = RP[i] * c[4] / float(np.linalg.norm(p - o)); P[q] = (float(x[0]), float(y[0]) + SY, r); sd = -E.nrm(p) + E.nrm(o - p) * .75 + np.array([0, 0, .25])
    if q == 'Saturn':
        ax = E.nrm((.38, .20, .90)); ac, aa = SA.saturn(np.zeros_like(img), c, p, RP[i] * .74, ax, E.nrm(sd + E.nrm(o - p) * .9), 1.0); sysm = sysm * (1 - aa) + ac * 1.35; cov = np.maximum(cov, aa)
    else:
        m = np.zeros_like(img) - 1; ball(m, c, p, RP[i], sd, tex(FN[q], 2.6 if q == 'Jupiter' else 2.1), .8 + i, 1.55 if q != 'Venus' else 1.05, (.15, -.1, 1) if q != 'Uranus' else (1, -.3, .1), .05); m2 = np.clip(r - np.hypot(xx + .5 - x[0], yy + .5 - y[0]) + .5, 0, 1)[..., None]; sysm = sysm * (1 - m2) + np.maximum(m, 0) * m2; cov = np.maximum(cov, m2); hl = np.hypot(xx + .5 - x[0], yy + .5 - y[0]) / r; sysm += (np.where(hl > 1, np.exp(-(hl - 1) / .22), 0) * .07)[..., None].astype(F3) * F3({'Mars': (1, .5, .3), 'Earth': (.35, .65, 1), 'Neptune': (.3, .5, 1), 'Uranus': (.5, .9, 1)}.get(q, (1, .85, .6)))
sysm = shift(None, 0, SY, sysm); cov = shift(None, 0, SY, cov)[..., None]; img = img * (1 - cov) + sysm
# ---------------------------------------------------------------- нитка: Земля серед планет -> твоє місто
ex, ey, er = P['Earth']; v = np.linspace(0, 1, 200); px = ex + (cx - ex) * v + 26 * U * np.sin(np.pi * v); py = ey + er + 52 * U + (cy - ey - er - 52 * U) * v; a = np.stack([px, py], 1); w = .22 + .55 * v ** 2
E.k_lines(img, a[:-1].copy(), a[1:].copy(), np.full(199, 1.15 * E.PX), w[:-1].copy(), w[1:].copy(), np.tile([1.0, .78, .42], (199, 1))); E.k_lines(img, a[:-1].copy(), a[1:].copy(), np.full(199, 8.0 * E.PX), w[:-1] * .10, w[1:] * .10, np.tile([1.0, .70, .32], (199, 1)))
C.star(img, cx, cy, 1.9 * U * 1.25, (1, .80, .45), .8)
# ---------------------------------------------------------------- Місяць: справжня фаза, як із України
mx, my, mr = .845 * W, .645 * H, 78 * U; ob = A.Observer(LAT, LON, 300); gm, gs = vec(A.GeoVector(A.Body.Moon, T, True)), vec(A.GeoVector(A.Body.Sun, T, True)); mc = E.cam_dir((0, 0, 0), E.nrm(gm), (0, 0, 1), 20); Pm = E.nrm(gm) * 100; m = np.zeros_like(img); xax = -E.nrm(gm); no = vec(A.RotationAxis(A.Body.Moon, T).north); zz = E.nrm(no - xax * (no @ xax)); Q = np.stack([xax, np.cross(zz, xax), zz]); mt = np.ascontiguousarray((cv2.imread('work/moon/color8k.png')[..., ::-1].astype(F3) / 255) ** 1.7)
R26.k_moon(m, *[np.ascontiguousarray(np.asarray(q, float)) for q in (-Pm, mc[1], mc[2], mc[3])], mc[4], mr * 100 / mc[4], np.ascontiguousarray(Q), mt, FLAT, np.ascontiguousarray(E.nrm(gs - gm)), np.ascontiguousarray(xax), 2.2, .02, 1.0); m = shift(None, mx - W / 2, my - H / 2, m); dm = np.hypot(xx + .5 - mx, yy + .5 - my); q = np.clip(mr - dm + .5, 0, 1)[..., None]; img = img * (1 - q) + m * F3((1, .95, .86)) * q + (np.exp(-np.maximum(dm - mr, 0) / (60 * U)) * .07 * (dm > mr))[..., None] * F3((1, .9, .75))
# ---------------------------------------------------------------- низ у темряву, обробка, написи
fd = np.clip((yy / H - .825) / .075, 0, 1)[..., None]; img = img * (1 - .965 * fd * fd * (3 - 2 * fd)); o8 = E.to_u8(E.post(img, seed=3, expo=1.2, bloom=.55, thr=.8, sat=1.12, vig=.30, grain=.006)); im = Image.fromarray(o8).convert('RGBA')
import compose as CP
GOLD = (243, 200, 128)
def text(s, f, x, y, col, al=1.0, sh=True, track=0, anchor='mm'):
    w_ = sum(f.getlength(ch) + track for ch in s) - track; lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(lay); x0 = x - (w_ / 2 if anchor[0] == 'm' else 0)
    if track:
        for ch in s: dr.text((x0, y), ch, font=f, fill=col + (int(255 * al),), anchor='lm'); x0 += f.getlength(ch) + track
    else: dr.text((x, y), s, font=f, fill=col + (int(255 * al),), anchor=anchor)
    if sh: k = Image.new('RGBA', im.size, (2, 4, 12, 255)); k.putalpha(lay.getchannel('A').filter(ImageFilter.GaussianBlur(9 * U))); im.alpha_composite(k); im.alpha_composite(k)
    im.alpha_composite(lay); return w_
Fn = lambda n, s, w: CP.font(n, int(s * U), w)
# заголовок із золотим переливом
f = Fn('CormorantItalic.ttf', 212, 700); lay = Image.new('L', im.size, 0); ImageDraw.Draw(lay).text((W / 2, .080 * H), TITLE, font=f, fill=255, anchor='mm'); gr = np.zeros((H, W, 3), np.uint8); u = np.clip((xx / W - .12) / .76, 0, 1)[..., None]; A1, A2, A3 = F3((255, 214, 140)), F3((255, 240, 212)), F3((150, 196, 255)); gr[:] = np.where(u < .5, A1 + (A2 - A1) * u * 2, A2 + (A3 - A2) * (u - .5) * 2)
k = Image.new('RGBA', im.size, (2, 4, 12, 255)); k.putalpha(lay.filter(ImageFilter.GaussianBlur(16 * U))); im.alpha_composite(k); G = Image.fromarray(gr).convert('RGBA'); G.putalpha(lay); im.alpha_composite(G)
text('КОСМОС У МИТЬ ТВОГО НАРОДЖЕННЯ', Fn('Commissioner.ttf', 33, 500), W / 2, .149 * H, (214, 224, 242), .95, True, 9 * U)
fl = Fn('Commissioner.ttf', 27, 500)
BX = [(P[q][0] - P[q][2] * (1.7 if q == 'Saturn' else 1.05), P[q][1] - P[q][2] * 1.05, P[q][0] + P[q][2] * (1.7 if q == 'Saturn' else 1.05), P[q][1] + P[q][2] * 1.05) for q in NM] + [(sx - 60 * U, sy + SY - 60 * U, sx + 60 * U, sy + SY + 60 * U)]
for i, (q, nme) in enumerate(zip(NM, UK)):      # підпис там, де він нікого не зачіпає
    x, y, r = P[q]; w_ = fl.getlength(nme) / 2; rr = r * (1.7 if q == 'Saturn' else 1); best = None
    for lx, ly in ((x, y + r + 25 * U), (x, y - r - 25 * U), (x + rr + w_ + 14 * U, y), (x - rr - w_ - 14 * U, y)):
        b_ = (lx - w_ - 6 * U, ly - 17 * U, lx + w_ + 6 * U, ly + 17 * U); ov = sum(max(0, min(b_[2], o_[2]) - max(b_[0], o_[0])) * max(0, min(b_[3], o_[3]) - max(b_[1], o_[1])) for k_, o_ in enumerate(BX) if k_ != i) + (1e6 if b_[0] < 20 * U or b_[2] > W - 20 * U else 0)
        if best is None or ov < best[0] - 1: best = (ov, lx, ly, b_)
    BX.append(best[3]); text(nme, fl, best[1], best[2], (255, 255, 255) if q != 'Earth' else (150, 210, 255), .95)
text('Місяць', fl, mx, my + mr + 27 * U, (255, 255, 255), .9); text(CITY, Fn('Commissioner.ttf', 40, 600), cx + 34 * U, cy - 22 * U, (255, 226, 170), 1, True, 0, 'lm')
text(f'{CITY}  ·  {HM}', Fn('Unbounded.ttf', 40, 500), W / 2, .905 * H, (255, 236, 200)); la = f'{LAT:.2f}°'.replace('.', ','); lo = f'{LON:.2f}°'.replace('.', ','); text(f'{la} пн. ш.   {lo} сх. д.', Fn('Commissioner.ttf', 29, 400), W / 2, .930 * H, (176, 190, 216))
text('Планети стояли саме так. Уся ця мить — лише твоя.', Fn('CormorantItalic.ttf', 50, 600), W / 2, .957 * H, (232, 236, 246)); text('Небозвід · положення планет і фаза Місяця — розрахунок, розміри й відстані умовні · карти: NASA', Fn('Commissioner.ttf', 19, 400), W / 2, .983 * H, (130, 142, 166), 1, False)
im.convert('RGB').save(OUT, quality=94, dpi=(300, 300))

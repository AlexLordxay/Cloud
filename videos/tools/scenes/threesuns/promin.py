# Хід променя крізь крижану призму 60° (Снелл, n(λ) льоду): біле світло входить в одну бічну грань, з іншої виходить відхилене на 22° і розкладене на кольори
import math, numpy as np, cv2
import kcam as KC, halo as HL
from nebo import E, W, H, F3, memo, ease, sm
YS = 13.0; AMP = 4.0      # кольори розведено в 4 рази сильніше, ніж насправді — щоб було видно
def paths(t):
    """у площині пластинки: [(вхід, вихід, напрям назовні, колір)]"""
    (px, py, pz), r, a = KC.odna(t); s = np.array([math.sin(math.radians(YS)), math.cos(math.radians(YS))]); k = -s; rot = a[2]; ap = math.cos(math.pi / 6); n1 = np.array([math.cos(rot + 2 * math.pi / 3), math.sin(rot + 2 * math.pi / 3)]); n2 = np.array([math.cos(rot + 4 * math.pi / 3), math.sin(rot + 4 * math.pi / 3)]); lam, col = HL.spectrum(); t1 = np.array([n1[1], -n1[0]]); o = []; ci = -(k @ n1); nm = float(np.interp(550, np.linspace(400, 700, 31), lam))
    for w in np.linspace(-.10, .10, 21):
        A = n1 * ap + t1 * w; g = math.exp(-(w / .046) ** 2)
        for j in range(1, 30, 2):
            n = nm + (lam[j] - nm) * AMP; e = 1 / n; ct = math.sqrt(1 - (1 - ci * ci) * e * e); u = e * k + (e * ci - ct) * n1; tm = (ap - A @ n2) / (u @ n2); B = A + u * tm; c2 = u @ n2; q = 1 - (1 - c2 * c2) * n * n
            if q <= 0 or abs(B @ np.array([-n2[1], n2[0]])) > .5: continue
            o.append((A, B, n * u + (math.sqrt(q) - n * c2) * n2, col[j] * g, j, g))
    return o, k, np.array([px, py]), pz
def beam(img, c, t):
    """об'ємний пучок: м'який переріз, сяйво, порошинки, що пливуть у світлі; кожен колір іде своїм шляхом"""
    o, k, C, z = paths(t); fr = np.random.default_rng(1); A_, B_, w1, w2, col, sg = [], [], [], [], [], []; i0 = ease((t - 21.45) / .85); i1 = ease((t - 22.15) / .45); i2 = ease((t - 22.45) / 1.0); L = {}; P = lambda v, h=0.0: np.array([C[0] + v[0], C[1] + v[1], z + h]); px = c[4] / 5.6
    def seg(a, b, wa, wb, cl, s, h):
        x, y, d = E.project(c, np.stack([P(a, h), P(b, h)]))
        if d.min() > .05: A_.append((x[0], y[0])); B_.append((x[1], y[1])); w1.append(wa); w2.append(wb); col.append(cl); sg.append(s)
    for h, gh in ((-.06, .6), (0, 1.0), (.06, .6)):
        seen = set()
        for a, b, u, cl, j, g in o:
            key = round(float(a[0]) * 1e4)
            if key not in seen and i0 > 0:
                seen.add(key); s0 = a - k * 6.0; n = 6
                for q in range(n):
                    v0, v1 = q / n, (q + 1) / n
                    if v0 < i0: f = lambda v: .30 + .70 * v ** 1.5; seg(s0 + (a - s0) * v0, s0 + (a - s0) * min(v1, i0), .040 * g * gh * f(v0), .040 * g * gh * f(v1), (1.0, .90, .74), px * .020, h)
            if i1 > 0: seg(a, a + (b - a) * i1, .0025 * gh, .0025 * gh, tuple(.35 * g + .65 * np.clip(cl, 0, 2.4)), px * .018, h)
            if i2 > 0:
                Q = 6.0; n = 5
                for q in range(n):
                    v0, v1 = q / n, (q + 1) / n
                    if v0 < i2: f = lambda v: (1 - .55 * v); seg(b + u * Q * v0, b + u * Q * min(v1, i2), .0088 * gh * f(v0), .0088 * gh * f(v1), tuple(np.clip(cl, 0, 3.2)), px * (.020 + .008 * v0), h)
    if A_:
        y = np.zeros_like(img); E.k_lines(y, np.array(A_, float), np.array(B_, float), np.array(sg, float), np.array(w1, float), np.array(w2, float), np.array(col, float)); y = np.maximum(y, 0); m = y.mean(-1, keepdims=True); y = y * .86 + m * .14
        nz = memo(('nzb',), lambda: cv2.resize(__import__('nebo').noise(seed=21), (1400, 2300), interpolation=cv2.INTER_CUBIC)); ox, oy = int(60 + 26 * (t - 20)), int(300 - 34 * (t - 20)); d = np.clip(1 + .20 * nz[oy:oy + H, ox:ox + W], .35, 1.7)[..., None]; y = y * d
        g1 = cv2.GaussianBlur(y, (0, 0), 13); s4 = cv2.resize(y, (W // 6, H // 6), interpolation=cv2.INTER_AREA); g2 = cv2.resize(cv2.GaussianBlur(s4, (0, 0), 12), (W, H), interpolation=cv2.INTER_LINEAR); img += y * .80 + g1 * .42 + g2 * .30
        # порошинки льоду спалахують лише там, де їх торкається світло
        gg = np.random.default_rng(77); n = 900; X = (gg.random(n) * (W + 200) + (t - 20) * gg.uniform(-18, 26, n)) % (W + 200) - 100; Y = (gg.random(n) * (H + 200) + (t - 20) * gg.uniform(12, 44, n)) % (H + 200) - 100; ok = (X > 2) & (X < W - 3) & (Y > 2) & (Y < H - 3); X, Y = X[ok], Y[ok]; tw = np.clip(np.sin(t * gg.uniform(3, 9, n)[ok] + gg.uniform(0, 6.28, n)[ok]), 0, 1) ** 3; lv = g1[Y.astype(int), X.astype(int)]; sz = gg.uniform(.9, 2.3, n)[ok]; wt = tw * 5.0
        for i in np.where(lv.sum(-1) * wt > .06)[0]:
            r = int(sz[i] * 3) + 2; x0, y0 = int(X[i]), int(Y[i]); ya, yb, xa, xb = max(0, y0 - r), min(H, y0 + r + 1), max(0, x0 - r), min(W, x0 + r + 1); yy, xx = np.mgrid[ya:yb, xa:xb]; img[ya:yb, xa:xb] += (np.exp(-((xx - X[i]) ** 2 + (yy - Y[i]) ** 2) / (2 * sz[i] ** 2)) * wt[i])[..., None].astype(F3) * lv[i]
    return angle(c, t)
def angle(c, t):
    """куди пішов би промінь без льоду — для кута 22°"""
    o, k, C, z = paths(t); P = lambda v: np.array([C[0] + v[0], C[1] + v[1], z]); L = {}
    m = [q for q in o if q[4] == 15]
    if m:
        a, b, u, cl, j, g = m[len(m) // 2]; x, y, d = E.project(c, np.stack([P(b), P(b + k * .54), P(b + u * .54), P(b + (k + u) / np.linalg.norm(k + u) * .40)])); L = {'pB': [round(float(v), 1) for v in (x[0], y[0])], 'pK': [round(float(v), 1) for v in (x[1], y[1])], 'pU': [round(float(v), 1) for v in (x[2], y[2])], 'pM': [round(float(v), 1) for v in (x[3], y[3])], 'ang': round(math.degrees(math.acos(np.clip(k @ u, -1, 1))), 2)}
        ar = [b + np.array([math.cos(q), math.sin(q)]) * .40 for q in np.linspace(math.atan2(k[1], k[0]), math.atan2(k[1], k[0]) + ((math.atan2(u[1], u[0]) - math.atan2(k[1], k[0]) + math.pi) % (2 * math.pi) - math.pi), 25)]; X, Y, _ = E.project(c, np.stack([P(v) for v in ar])); L['arc'] = [[round(float(p), 1), round(float(q), 1)] for p, q in zip(X, Y)]
    return L

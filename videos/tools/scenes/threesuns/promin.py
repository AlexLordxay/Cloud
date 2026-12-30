# Хід променя крізь крижану призму 60° (Снелл, n(λ) льоду): біле світло входить в одну бічну грань, з іншої виходить відхилене на 22° і розкладене на кольори
import math, numpy as np
import kcam as KC, halo as HL
from nebo import E, W, H, F3, memo, ease, sm
YS = 13.0; AMP = 5.0      # кольори розведено в 5 разів сильніше, ніж насправді — щоб було видно
def paths(t):
    """у площині пластинки: [(вхід, вихід, напрям назовні, колір)]"""
    (px, py, pz), r, a = KC.odna(t); s = np.array([math.sin(math.radians(YS)), math.cos(math.radians(YS))]); k = -s; rot = a[2]; ap = math.cos(math.pi / 6); n1 = np.array([math.cos(rot + 2 * math.pi / 3), math.sin(rot + 2 * math.pi / 3)]); n2 = np.array([math.cos(rot + 4 * math.pi / 3), math.sin(rot + 4 * math.pi / 3)]); lam, col = HL.spectrum(); t1 = np.array([n1[1], -n1[0]]); o = []; ci = -(k @ n1); nm = float(np.interp(550, np.linspace(400, 700, 31), lam))
    for w in np.linspace(-.055, .055, 9):
        A = n1 * ap + t1 * w
        for j in range(1, 30, 2):
            n = nm + (lam[j] - nm) * AMP; e = 1 / n; ct = math.sqrt(1 - (1 - ci * ci) * e * e); u = e * k + (e * ci - ct) * n1; tm = (ap - A @ n2) / (u @ n2); B = A + u * tm; c2 = u @ n2; q = 1 - (1 - c2 * c2) * n * n
            if q <= 0 or abs(B @ np.array([-n2[1], n2[0]])) > .5: continue
            o.append((A, B, n * u + (math.sqrt(q) - n * c2) * n2, col[j], j))
    return o, k, np.array([px, py]), pz
def beam(img, c, t):
    o, k, C, z = paths(t); P = lambda v: np.array([C[0] + v[0], C[1] + v[1], z]); fr = np.random.default_rng(1); A_, B_, w1, w2, col, sg = [], [], [], [], [], []; i0 = ease((t - 21.55) / .75); i1 = ease((t - 22.15) / .45); i2 = ease((t - 22.45) / .9); L = {}
    def seg(a, b, wa, wb, cl, s=1.15):
        x, y, d = E.project(c, np.stack([P(a), P(b)]))
        if d.min() > .05: A_.append((x[0], y[0])); B_.append((x[1], y[1])); w1.append(wa); w2.append(wb); col.append(cl); sg.append(s)
    seen = set(); tw = 1 + .06 * math.sin(t * 7)
    for a, b, u, cl, j in o:
        key = round(float(a[0]) * 1e4)
        if key not in seen and i0 > 0: seen.add(key); s = a - k * 7.0; e = s + (a - s) * i0; seg(s, e, .045 * tw, .15 * tw, (1.0, .95, .86), 5.5)
        if i1 > 0: e = a + (b - a) * i1; seg(a, e, .0105, .0105, tuple(.5 + .5 * np.clip(cl, 0, 2.4)), 5.5)
        if i2 > 0: q = 7.5; e = b + u * q * i2; seg(b, e, .026 * tw, .012 * tw, tuple(np.clip(cl, 0, 3.2)), 6.5)
    if A_: E.k_lines(img, np.array(A_, float), np.array(B_, float), np.array(sg, float), np.array(w1, float), np.array(w2, float), np.array(col, float))
    # куди пішов би промінь без льоду — для кута 22°
    m = [q for q in o if q[4] == 15]
    if m:
        a, b, u, cl, j = m[len(m) // 2]; x, y, d = E.project(c, np.stack([P(b), P(b + k * 1.55), P(b + u * 1.55), P(b + (k + u) / np.linalg.norm(k + u) * 1.72)])); L = {'pB': [round(float(v), 1) for v in (x[0], y[0])], 'pK': [round(float(v), 1) for v in (x[1], y[1])], 'pU': [round(float(v), 1) for v in (x[2], y[2])], 'pM': [round(float(v), 1) for v in (x[3], y[3])], 'ang': round(math.degrees(math.acos(np.clip(k @ u, -1, 1))), 2)}
        ar = [b + np.array([math.cos(q), math.sin(q)]) * 1.45 for q in np.linspace(math.atan2(k[1], k[0]), math.atan2(k[1], k[0]) + ((math.atan2(u[1], u[0]) - math.atan2(k[1], k[0]) + math.pi) % (2 * math.pi) - math.pi), 25)]; X, Y, _ = E.project(c, np.stack([P(v) for v in ar])); L['arc'] = [[round(float(p), 1), round(float(q), 1)] for p, q in zip(X, Y)]
    return L

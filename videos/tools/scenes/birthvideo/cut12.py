# Монтаж версії «12:00» (76 с): час відео T → сцена. Сцени з кулею (neptune…earth) лишилися на своїй старій шкалі t = T − 6; будинок — t = T − 14
import math, os, numpy as np, cv2, rig as G, sysmap, daycomp as DC
from rig import sm, ease, nrm
DUR = 76.0; V = [('hook', 0.0), ('sys', 4.15), ('neptune', 19.45), ('saturn', 24.3), ('jupiter', 31.1), ('mars', 36.3), ('moon', 41.3), ('earth', 46.1), ('city', 52.6), ('house', 60.6), ('end', DUR)]
XF = dict(G.XF, sys=.40, city=.50, house=.50); D1, D2, M0, C0 = 6.0, 14.0, 113 / 30, 52.6; F3 = np.float32      # усі зсуви — цілі кадри, інакше рух смикається
def te(T): return min(47.1, max(39.7, 39.4 + T - C0))      # яка мить польоту кулі показана над містом
def lp(a, b, u): return a + (b - a) * u
def orbsprite(F, img, te, X, Y, s, g=1.0):
    """готова куля зі сцени «Земля» — малою, у потрібному місці кадру"""
    E = F.E; p = f'{F.WK}/exr/earth/f_{round(te * 30):05d}.exr'
    if g <= .003 or not os.path.exists(p): return img
    a = F.load(p); c = F.rigcam(); q, _ = G.orb(te); x, y, z = E.project(c, q); x, y = float(x[0]), float(y[0]); a = cv2.GaussianBlur(a, (0, 0), max(.01, .38 / s)) if s < .8 else a; b = cv2.warpAffine(a, np.float32([[s, 0, X - s * x], [0, s, Y - s * y]]), (E.W, E.H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR); R = c[4] / float(np.linalg.norm(q)) * s; yy, xx = np.mgrid[:E.H, :E.W].astype(F3); d = np.hypot(xx - X, yy - Y) / R; gl = np.where(d > 1, .15 * np.exp(-(d - 1) / .30) + .06 * np.exp(-(d - 1) / 1.6), 0)
    return img * (1 - b[..., 3:] * g) + b[..., :3] * g + (gl * g)[..., None].astype(F3) * F3((1, .62, .27))
def city(F, T, LAB):
    E = F.E; u = T - C0; k = sm((u - 1.5) / 1.9) * (1 - sm((u - 7.0) / 1.25)); e = ease((u + .5) / 9.0); img = DC.city(F, k, u, sm((u - 2.6) / .9), LAB, al=lp(15.0, 13.2, e), fov=lp(71.0, 64.0, e)); w = np.clip((u + .1) / 7.7, 0, 1); q = w ** 1.35; X, Y = lp(1010, 655, q) + 46 * math.sin(math.pi * q), lp(70, 1345, q ** 1.12); g = 1 - sm((u - 7.0) / .7); img = orbsprite(F, img, te(T), X, Y, lp(.52, .10, q ** .8), g)
    return E.post(img.astype(F3), seed=int(T * 30), grain=.006, expo=1.0 + .25 * k, bloom=.45, thr=.95, sat=1.10, vig=.25)
def shot(F, n, T, LAB):
    if n == 'hook': return F.shot('hook', T)
    if n == 'sys': return sysmap.shot(F, T - M0, LAB)
    if n == 'city': return city(F, T, LAB)
    if n == 'house': return DC.house(F, T - D2, LAB)
    return F.shot(n, T - D1)
def frame(F, T):
    L = F.LAB; L.clear(); S = V[:-1]; i = max(k for k, s in enumerate(S) if s[1] <= T)
    for j in (i, i + 1):
        if 0 < j < len(S) and abs(T - S[j][1]) < XF[S[j][0]]: x = XF[S[j][0]]; w = sm((T - S[j][1] + x) / (2 * x)); a = shot(F, S[j - 1][0], T, L); return a * (1 - w) + shot(F, S[j][0], T, L) * w
    return shot(F, S[i][0], T, L)
def need(T):
    """які файли 3D потрібні цьому кадру"""
    W = 'work/birthvideo'; r = []; S = V[:-1]; N = [S[k][0] for k in range(len(S)) if S[k][1] - XF.get(S[k][0], 0) - .001 <= T <= V[k + 1][1] + XF.get(V[k + 1][0], 0) + .001]
    for n in N:
        if n == 'sys':
            m = T - M0
            if m <= sysmap.Y.SA: r.append(f'{W}/exr/sys/a_{round(m * 30):05d}.exr')
            if m >= sysmap.Y.SB: r.append(f'{W}/exr/sys/b_{round(m * 30):05d}.exr')
        elif n == 'city': r += [f'{W}/day_city.ok', f'{W}/exr/earth/f_{round(te(T) * 30):05d}.exr']
        elif n == 'house': t = T - D2; r += [f'{W}/day_house.ok'] + ([f'{W}/exr/horb/f_{round(t * 30):05d}.exr'] if 47.19 < t < 51.55 else [])
        else: r.append(f'{W}/exr/{n}/f_{round((T - (0 if n == "hook" else D1)) * 30):05d}.exr')
    return r

# Складання «Сонячна система того дня»: справжнє зоряне небо, орбіти, Сонце, планети з Blender (sys3d.py), шлях світла. m — секунди сцени
import os, math, numpy as np, sysrig as Y, cv2
def shot(F, m, LAB):
    if m < Y.SB: return one(F, m, LAB, 'a')
    if m > Y.SA: return one(F, m, LAB, 'b')
    la, lb = {}, {}; k = Y.sm((m - Y.SB) / (Y.SA - Y.SB)); r = one(F, m, la, 'a') * (1 - k) + one(F, m, lb, 'b') * k; LAB.update(la if k < .5 else lb); LAB['fade'] = abs(2 * k - 1); return r
def one(F, m, LAB, seg):
    E, C, G = F.E, F.C, F.G; F3 = np.float32; H, W = E.H, E.W; o, f = Y.cam(m, seg); c = E.cam_dir(o, f, (0, 0, 1), Y.FOVM); p = Y.pos(m); img = np.zeros((H, W, 3), F3); R = Y._EQ.T; E.sky(img, tuple(R @ np.asarray(v) for v in c[:4]) + (c[4],), gain=1.05, band=2.3); img *= F3((.86, .95, 1.22)); occ = [(p[n], Y.RP[n]) for n in Y.NM] + [(np.zeros(3), Y.RS)]; th = np.linspace(0, 2 * math.pi, 1400)
    for n in Y.NM:      # орбіти: яскравий слід за планетою
        r = Y.RO[n]; a = math.atan2(p[n][1], p[n][0]); lag = (a - th) % (2 * math.pi); col = dict(Earth=(.42, .78, 1), Neptune=(.40, .58, 1), Uranus=(.50, .88, .95), Mars=(1, .52, .30)).get(n, (1, .76, .42)); E.thread(img, c, np.stack([r * np.cos(th), r * np.sin(th), 0 * th], 1), .20 + 1.35 * np.exp(-lag / .85), col=col, sig=1.05, halo=.10, occ=occ)
    x, y, z = E.project(c, np.zeros(3)); rp = Y.RS * c[4] / float(np.linalg.norm(o))
    q = f'{F.WK}/exr/sys/{seg}_{round(m * 30):05d}.exr'
    if os.path.exists(q): a = F.load(q); al = a[..., 3:]; img = img * (1 - al) + a[..., :3]
    if float(z[0]) > 0: gl = np.zeros_like(img); E.sun_glare(gl, float(x[0]), float(y[0]), rp, gain=.95 * min(1, 55 / rp) ** .75, disc=0.0, size=max(.6, min(1.0, 60 / rp)), rays=1.2, col=(1, .74, .38)); img += gl
    if m > 11.4 and seg == 'b':      # шлях світла: від Нептуна повз планети до Землі
        k = Y.ease((m - 11.4) / 4.4); N_ = p['Neptune']; up = np.array([0, 0, 1.0]); K = [N_ * 1.5 + up * 1.2, N_ * 1.0 + up * .55, np.array([7.6, -2.0, 1.3]), p['Saturn'] * 1.05 + up * .85, p['Jupiter'] * .92 + up * .95, np.array([2.2, 1.6, .95]), p['Mars'] * .98 + up * .42, p['Earth'] + up * .05]; P = F.path3(K, np.linspace(0, 1, 420)); s = np.linspace(0, 1, 420); w = np.clip((k - s) * 60, 0, 1) * (.45 + 1.1 * np.exp(-np.maximum(k - s, 0) / .10)); E.thread(img, c, P, 1.7 * w, col=(1, .82, .50), sig=1.9, halo=.20, occ=occ); h = P[min(419, int(k * 419))]; X = E.project(c, h); C.star(img, float(X[0][0]), float(X[1][0]), 1.5 + .12 * math.sin(m * 9), (1, .82, .54), 1.0)
    places(E, m, LAB, seg)
    return E.post(img, seed=int(m * 30), grain=.006, expo=1.12, bloom=.50, thr=.9, sat=1.12, vig=.28)
def places(E, m, LAB, seg):
    """де підписи: x, y, радіус у пікселях, видимість (0 — тіло сховалося за Сонцем чи ближчою планетою)"""
    o, f = Y.cam(m, seg); c = E.cam_dir(o, f, (0, 0, 1), Y.FOVM); p = dict(Y.pos(m), Sun=np.zeros(3)); R = dict(Y.RP, Sun=Y.RS); B = {}
    for n in p:
        X = E.project(c, p[n])
        if float(X[2][0]) > 0: d = float(np.linalg.norm(p[n] - o)); B[n] = (float(X[0][0]), float(X[1][0]), R[n] * c[4] / d, d)
    for n, (x, y, r, d) in B.items():
        v = 1.0
        for q, (x2, y2, r2, d2) in B.items():
            if d2 < d - .01: v = min(v, max(0.0, min(1.0, (math.hypot(x - x2, y - y2) - r2 + r * .5) / max(r * .7, 1))))
        LAB['m_' + n] = (x, y, r * (1.15 if n == 'Saturn' else 1.0), v)
def labels(E, m):
    if m < Y.SB: L = {}; places(E, m, L, 'a'); return L
    if m > Y.SA: L = {}; places(E, m, L, 'b'); return L
    k = Y.sm((m - Y.SB) / (Y.SA - Y.SB)); L = {}; places(E, m, L, 'a' if k < .5 else 'b'); L['fade'] = abs(2 * k - 1); return L

# Сатурн і Пандора: супутник-«картоплина» (104 × 81 × 64 км, рельєф за виглядом зі знімків Cassini); розміри на небі — справжні
import os, sys, math, numpy as np, numba as nb, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
from ecl import E, W, H, sm, F3, K, memo, ease
from kosmos import pk, post, nrm
import foto
AX = np.array([52.0, 40.5, 32.0])
def craters():
    def g():
        r = np.random.default_rng(21); o = [(-.55, -.60, .58, .46, .17), (.35, -.80, .10, .34, .13), (.80, -.35, -.35, .30, .12), (-.10, -.55, -.75, .28, .11), (-.90, -.25, -.10, .30, .12), (.55, -.45, .70, .24, .10)]; n = 0
        while len(o) < 90:
            v = nrm(r.normal(size=3)); a = .055 * r.pareto(1.7) + .045
            if a > .26: continue
            o.append((*v, a, a * r.uniform(.22, .40)))
        q = np.array(o); q[:, :3] /= np.linalg.norm(q[:, :3], axis=1, keepdims=True); return q
    return memo('crat', g)
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_map(M, C):
    """радіус (км) за широтою й довготою: гладке крижане тіло, великі пологі кратери, трохи дрібних"""
    h_, w_ = M.shape
    for j in nb.prange(h_):
        la = math.pi / 2 - (j + .5) / h_ * math.pi; cl = math.cos(la); z = math.sin(la)
        for i in range(w_):
            lo = (i + .5) / w_ * 2 * math.pi - math.pi; x = cl * math.cos(lo); y = cl * math.sin(lo); b = 1 / math.sqrt((x / 52.0) ** 2 + (y / 40.5) ** 2 + (z / 32.0) ** 2); h = .10 * (foto.fbm3(x * 1.5 + 4, y * 1.5, z * 1.5, 3) - .5) * 2
            for q_ in range(C.shape[0]):
                d = x * C[q_, 0] + y * C[q_, 1] + z * C[q_, 2]; a = C[q_, 3]
                if d < math.cos(min(3.1, a * 1.8)): continue
                q = math.acos(min(1.0, d)) / a; q = q * (1 + .16 * (foto.fbm3(x * 5 / a * .3 + q_, y * 5 / a * .3, z * 5 / a * .3, 2) - .5) * 2)
                if q < 1: h -= C[q_, 4] * (1 - q * q) ** 1.35 * .85
                h += C[q_, 4] * .14 * math.exp(-((q - 1.06) / .17) ** 2)
            h += .010 * (foto.fbm3(x * 8, y * 8, z * 8 + 3, 4) - .5) * 2 + .0022 * (foto.fbm3(x * 40, y * 40, z * 40, 3) - .5) * 2; M[j, i] = b * (1 + h)
def rmap():
    def g(): M = np.zeros((1536, 3072), F3); k_map(M, craters()); return M
    return memo('rmap', g)
@nb.njit(inline='always', fastmath=True)
def rad(x, y, z, M, det):
    h_, w_ = M.shape; v = (.5 - math.asin(min(1.0, max(-1.0, z))) / math.pi) * h_ - .5; u = (math.atan2(y, x) / (2 * math.pi) + .5) * w_ - .5; v = min(max(v, 0.0), h_ - 1.001); j = int(v); i = int(math.floor(u)); fv = v - j; fu = u - i; i0 = i % w_; i1 = (i + 1) % w_; return (M[j, i0] * (1 - fu) + M[j, i1] * fu) * (1 - fv) + (M[j + 1, i0] * (1 - fu) + M[j + 1, i1] * fu) * fv
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_pan(out, al, o, f, r, u, k, Q, s, C, gain, amb, sat, satk):
    Hh, Ww = al.shape; B = 60.0; c2 = o[0] ** 2 + o[1] ** 2 + o[2] ** 2
    for j in nb.prange(Hh):
        for i in range(Ww):
            X = (i + .5 - Ww / 2) / k; Y = -(j + .5 - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n; b = o[0] * dx + o[1] * dy + o[2] * dz; D = b * b - c2 + B * B
            if b >= 0 or D <= 0: continue
            t = -b - math.sqrt(D); te = -b + math.sqrt(D); fp = -b / k; mn = 1e9; hit = False; st_ = 0.0
            for m in range(170):
                x = o[0] + dx * t; y = o[1] + dy * t; z = o[2] + dz * t; q = math.sqrt(x * x + y * y + z * z); a0 = (Q[0, 0] * x + Q[0, 1] * y + Q[0, 2] * z) / q; a1 = (Q[1, 0] * x + Q[1, 1] * y + Q[1, 2] * z) / q; a2 = (Q[2, 0] * x + Q[2, 1] * y + Q[2, 2] * z) / q; d = q - rad(a0, a1, a2, C, 0); mn = min(mn, d)
                if d < 0:
                    lo = t - st_; hi = t
                    for _ in range(7):
                        t = .5 * (lo + hi); x = o[0] + dx * t; y = o[1] + dy * t; z = o[2] + dz * t; q = math.sqrt(x * x + y * y + z * z); a0 = (Q[0, 0] * x + Q[0, 1] * y + Q[0, 2] * z) / q; a1 = (Q[1, 0] * x + Q[1, 1] * y + Q[1, 2] * z) / q; a2 = (Q[2, 0] * x + Q[2, 1] * y + Q[2, 2] * z) / q
                        if q - rad(a0, a1, a2, C, 0) < 0: hi = t
                        else: lo = t
                    hit = True; break
                st_ = max(d * .6, fp * 1.2); t += st_
                if t > te: break
            if not hit:
                if mn < fp: al[j, i] = max(0.0, 1 - mn / fp) * .6
                continue
            al[j, i] = 1.0
            if gain <= 0: continue
            e = max(fp * .9, .11); N0 = N1 = N2 = 0.0; g0 = q - rad(a0, a1, a2, C, 1); bx = a0 * q; by = a1 * q; bz = a2 * q
            x1 = bx + e; m1 = math.sqrt(x1 * x1 + by * by + bz * bz); N0 = m1 - rad(x1 / m1, by / m1, bz / m1, C, 1) - g0; y1 = by + e; m1 = math.sqrt(bx * bx + y1 * y1 + bz * bz); N1 = m1 - rad(bx / m1, y1 / m1, bz / m1, C, 1) - g0; z1 = bz + e; m1 = math.sqrt(bx * bx + by * by + z1 * z1); N2 = m1 - rad(bx / m1, by / m1, z1 / m1, C, 1) - g0; nn = math.sqrt(N0 * N0 + N1 * N1 + N2 * N2) + 1e-9; N0 /= nn; N1 /= nn; N2 /= nn
            s0 = Q[0, 0] * s[0] + Q[0, 1] * s[1] + Q[0, 2] * s[2]; s1 = Q[1, 0] * s[0] + Q[1, 1] * s[1] + Q[1, 2] * s[2]; s2 = Q[2, 0] * s[0] + Q[2, 1] * s[1] + Q[2, 2] * s[2]; v0 = -(Q[0, 0] * dx + Q[0, 1] * dy + Q[0, 2] * dz); v1 = -(Q[1, 0] * dx + Q[1, 1] * dy + Q[1, 2] * dz); v2 = -(Q[2, 0] * dx + Q[2, 1] * dy + Q[2, 2] * dz); mu0 = N0 * s0 + N1 * s1 + N2 * s2; mu = max(.05, N0 * v0 + N1 * v1 + N2 * v2); li = 0.0
            if mu0 > 0:
                sh = 1.0; tt = .8
                for m in range(26):
                    x = bx + s0 * tt; y = by + s1 * tt; z = bz + s2 * tt; q = math.sqrt(x * x + y * y + z * z)
                    if q > B: break
                    d = q - rad(x / q, y / q, z / q, C, 0); sh = min(sh, max(0.0, .5 + d / (.03 * tt + .10)))
                    if sh <= 0: break
                    tt += max(.8, d * .6)
                li = (mu0 / (mu0 + mu) * 1.15 + mu0 * .35) * sh
            q0 = Q[0, 0] * sat[0] + Q[0, 1] * sat[1] + Q[0, 2] * sat[2]; q1 = Q[1, 0] * sat[0] + Q[1, 1] * sat[1] + Q[1, 2] * sat[2]; q2 = Q[2, 0] * sat[0] + Q[2, 1] * sat[1] + Q[2, 2] * sat[2]; sa = max(0.0, .25 + .75 * (N0 * q0 + N1 * q1 + N2 * q2)) * satk; al_ = .74 + .16 * (foto.fbm3(a0 * 3.2, a1 * 3.2, a2 * 3.2, 4) - .5) * 2
            out[j, i, 0] = al_ * (li * gain + sa + amb); out[j, i, 1] = al_ * (li * gain * .965 + sa * .86 + amb); out[j, i, 2] = al_ * (li * gain * .905 + sa * .62 + amb * 1.05)
def pan(img, c, P, Q, s, gain=1.0, amb=.004, sat=(1, 0, 0), satk=.0):
    o, f, r, u, k = c; a = lambda v: np.ascontiguousarray(np.asarray(v, float)); b = np.zeros((H, W, 3), F3); al = np.zeros((H, W), F3); k_pan(b, al, a(np.asarray(o, float) - np.asarray(P, float)), a(f), a(r), a(u), float(k), a(Q), a(nrm(s)), rmap(), float(gain), float(amb), a(nrm(sat)), float(satk)); al = al[..., None]; img[:] = img * (1 - al) + b * np.minimum(al, 1)
def orient(yaw, pitch, roll): return (E.rot_axis([1, 0, 0], roll) @ E.rot_axis([0, 1, 0], pitch) @ E.rz(yaw))
TX = os.path.join(HERE, '..', '..', '..', '..', 'planetarium', 'textures')
def stex():
    def g():
        b = (cv2.imread(os.path.join(TX, 'saturn.jpg'))[..., ::-1].astype(F3) / 255) ** 2.2; r = cv2.imread(os.path.join(TX, 'saturn_ring.png'), cv2.IMREAD_UNCHANGED).astype(F3) / 255; r = r if r.shape[1] > r.shape[0] else r.transpose(1, 0, 2); r = r[r.shape[0] // 2]; n = 6000; x = np.linspace(0, len(r) - 1, n); q = np.stack([np.interp(x, np.arange(len(r)), r[:, i]) for i in range(4)], 1); g_ = np.random.default_rng(2); f = sum(a * np.interp(x, np.linspace(0, len(r), m), g_.normal(0, 1, m)) for a, m in ((.05, 220), (.06, 700), (.05, 2200))); l_ = q[:, :3].mean(1, keepdims=True); q[:, :3] = (l_ + (q[:, :3] - l_) * .12) * F3((1.05, .98, .87)); q[:, :3] *= np.clip(1 + f, .5, 1.5)[:, None]; q[:, 3] = np.clip(q[:, 3] * (1 + .6 * f), 0, 1); return np.ascontiguousarray(b), np.ascontiguousarray(q.astype(F3))
    return memo('stex', g)
@nb.njit(inline='always', fastmath=True)
def ring_at(r, R4, c):
    z = (r - 1.235) / (2.27 - 1.235) * (R4.shape[0] - 1)
    if z <= 0 or z >= R4.shape[0] - 1: return 0.0
    i = int(z); f = z - i; return R4[i, c] * (1 - f) + R4[i + 1, c] * f
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_sat(out, o, f, r, u, k, s, T, R4, gain, amb, spin):
    Hh, Ww = out.shape[0], out.shape[1]; q = .902; iq = 1 / q; th, tw = T.shape[0], T.shape[1]; cc = o[0] ** 2 + o[1] ** 2 + (o[2] * iq) ** 2 - 1; SS = 3
    for j in nb.prange(Hh):
        for i in range(Ww):
            S0 = S1 = S2 = SA = 0.0
            for a in range(SS):
                X = (i + (a + .5) / SS - Ww / 2) / k; Y = -(j + ((a * 2) % SS + .5) / SS - Hh / 2) / k; dx = f[0] + X * r[0] + Y * u[0]; dy = f[1] + X * r[1] + Y * u[1]; dz = f[2] + X * r[2] + Y * u[2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n; ez = dz * iq; A = dx * dx + dy * dy + ez * ez; b = o[0] * dx + o[1] * dy + o[2] * iq * ez; D = b * b - A * cc; tb = 1e9; c0 = c1 = c2 = al = 0.0
                if D > 0 and -b > 0:
                    tb = (-b - math.sqrt(D)) / A; x = o[0] + dx * tb; y = o[1] + dy * tb; z = o[2] + dz * tb; nz = z * iq * iq; m = math.sqrt(x * x + y * y + nz * nz); n0 = x / m; n1 = y / m; n2 = nz / m; mu = n0 * s[0] + n1 * s[1] + n2 * s[2]; mv = max(0.0, -(n0 * dx + n1 * dy + n2 * dz)); la = math.asin(min(1.0, max(-1.0, z * iq))); lo = (math.atan2(y, x) + spin) / (2 * math.pi); v = min(max((.5 - la / math.pi) * th - .5, 0.0), th - 1.001); w = (lo % 1.0) * tw - .5; j0 = int(v); i0 = int(math.floor(w)); fv = v - j0; fw = w - i0; ia = i0 % tw; ib = (i0 + 1) % tw; li = max(0.0, mu) ** .75 * (.55 + .45 * mv) * min(1.0, max(0.0, mu * 14 + .5))
                    if z * s[2] < 0 and li > 0: ts = -z / s[2]; li *= 1 - .88 * ring_at(math.hypot(x + s[0] * ts, y + s[1] * ts), R4, 3)
                    li = li * gain + amb * (.3 + .7 * mv); c0 = ((T[j0, ia, 0] * (1 - fw) + T[j0, ib, 0] * fw) * (1 - fv) + (T[j0 + 1, ia, 0] * (1 - fw) + T[j0 + 1, ib, 0] * fw) * fv) * li; c1 = ((T[j0, ia, 1] * (1 - fw) + T[j0, ib, 1] * fw) * (1 - fv) + (T[j0 + 1, ia, 1] * (1 - fw) + T[j0 + 1, ib, 1] * fw) * fv) * li; c2 = ((T[j0, ia, 2] * (1 - fw) + T[j0, ib, 2] * fw) * (1 - fv) + (T[j0 + 1, ia, 2] * (1 - fw) + T[j0 + 1, ib, 2] * fw) * fv) * li; al = 1.0
                if abs(dz) > 1e-9:
                    tr = -o[2] / dz
                    if 0 < tr < tb:
                        x = o[0] + dx * tr; y = o[1] + dy * tr; R_ = math.hypot(x, y); ra = ring_at(R_, R4, 3)
                        if ra > .002:
                            b2 = x * s[0] + y * s[1]; s2 = s[0] ** 2 + s[1] ** 2 + (s[2] * iq) ** 2; D2 = b2 * b2 - s2 * (x * x + y * y - 1); sh = .04 if (D2 > 0 and b2 < 0) else 1.0; pth = min(1.0, ra * (1 + .25 / max(abs(dz), .06))); e = gain * sh * .80; c0 = c0 * (1 - pth) + ring_at(R_, R4, 0) ** 1.9 * e * pth; c1 = c1 * (1 - pth) + ring_at(R_, R4, 1) ** 1.9 * e * pth; c2 = c2 * (1 - pth) + ring_at(R_, R4, 2) ** 1.9 * e * pth; al = al * (1 - pth) + pth
                S0 += c0; S1 += c1; S2 += c2; SA += al
            if SA > 0: SA /= SS; out[j, i, 0] = out[j, i, 0] * (1 - SA) + S0 / SS; out[j, i, 1] = out[j, i, 1] * (1 - SA) + S1 / SS; out[j, i, 2] = out[j, i, 2] * (1 - SA) + S2 / SS
def saturn(img, c, s, gain=1.0, amb=.0, spin=0.0): T, R4 = stex(); a = lambda v: np.ascontiguousarray(np.asarray(v, float)); k_sat(img, a(np.asarray(c[0], float) / RSAT), a(c[1]), a(c[2]), a(c[3]), float(c[4]), a(nrm(s)), T, R4, float(gain), float(amb), float(spin))
RP, RSAT = 141720.0, 60268.0
def near(t):
    """Пандора перед Сатурном, кільця майже з ребра (24,3…26,8)"""
    u = (t - 24.2) / 2.8; P = np.array([RP, 0, 0]); o = P + np.array([236 - 40 * ease(u), -34 - 20 * u, 40 + 8 * u]); g = P + np.array([0, 27 - 10 * u, 47.0 - 8 * u]); s = nrm(np.array([.60, -.74, .30])); c = E.cam_dir(o, g - o, (0, .10, 1), 50); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.45, band=.5)
    saturn(img, (c[0] + np.array([0, 0, 9000.0]), *c[1:]), s, 1.0, .0, t * .02 + 1.0); pan(img, c, P, orient(.5 + .22 * u, .12, .20), s, gain=.62, amb=.004, sat=(-1, 0, .0), satk=.05); x, y, z = E.project(c, P); return post(img, t, bloom=.14), {'pan': [float(x[0]), float(y[0])]}
def transit(t):
    """телефото з верхівок хмар Сатурна: Пандора перед Сонцем (26,8…28,4). Одиниця — кут; Сонце 3,35′, Пандора 3,42′ × 2,70′"""
    D = RP - RSAT; rs = math.tan(math.radians(3.35 / 60 / 2)) * D; u = (t - 26.55) / 2.05; fov = 2 * math.degrees(math.atan(rs * 3.05 * (1 - .05 * u) / D)); c = E.cam_dir((0, 0, 0), (1, 0, 0), (0, 0, 1), fov); img = np.zeros((H, W, 3), F3); yy, xx = np.mgrid[:H, :W].astype(F3); px = c[4] * rs / D; x = (xx + .5 - W / 2) / px; y = -(yy + .5 - H / 2) / px; r = np.sqrt(x * x + y * y); mu = np.sqrt(np.clip(1 - np.minimum(r, 1) ** 2, 0, 1)); dk = np.clip((1 - r) * px + .5, 0, 1); q = ease(u * 1.05); Y = (1 - q) * 118 - 1.5 * u; Z = -(1 - q) * 26
    # Сонце — та сама фотосфера, лише здалеку
    s2 = memo('ss', lambda: _sun(px)); X_ = ((x + 1.02) / 2.04 * (s2.shape[1] - 1)).astype(F3); Y_ = ((1.02 - y) / 2.04 * (s2.shape[0] - 1)).astype(F3); img = cv2.remap(s2, X_, Y_, cv2.INTER_LINEAR, borderValue=0).astype(F3) * dk[..., None]; P = np.array([D, Y, Z]); al0 = np.zeros((H, W, 3), F3); Qm = orient(0.0, .0, .30); b = np.zeros((H, W, 3), F3); al = np.zeros((H, W), F3); a = lambda v: np.ascontiguousarray(np.asarray(v, float)); k_pan(b, al, a(-P), a(c[1]), a(c[2]), a(c[3]), float(c[4]), a(Qm), a((1.0, 0, 0)), rmap(), 0.0, 0.0, a((1.0, 0, 0)), 0.0); img *= (1 - al)[..., None]; d = np.maximum(r - 1, 0); vis = float((dk * (1 - al)).sum() / dk.sum()); img += (vis * .10 / (1 + (d / .13) ** 1.8))[..., None] * F3((1, .74, .42)) * (1 - al[..., None] * .75); img += b
    return post(img, t, bloom=.22), {'sil': [float(W / 2 - c[4] * Y / D), float(H / 2 - c[4] * Z / D)], 'px': px}
def _sun(px):
    from kosmos import sun, RS; import eng; c = E.cam_dir((0, -RS * 60, 0), (0, 1, 0), (0, 0, 1), 1.0); k = 700 / (1 / math.sqrt(60 ** 2 - 1)); c = (*c[:4], k); im = np.zeros((1500, 1500, 3), F3); 
    import foto as F; from kosmos import spots; F.k_foto(im, *[np.ascontiguousarray(np.asarray(v, float)) for v in (np.array([0, -60.0, 0]), c[1], c[2], c[3])], float(k), spots(), 3.0, 1.15, .45); m = int(1500 / 2 - 700 * 1.02); return im[m:1500 - m, m:1500 - m]
def close(t):
    """зблизька: повільний оберт, світло збоку (28,4…30,4)"""
    u = (t - 28.2) / 2.4; o = np.array([0, -262 + 34 * ease(u), 14.0]); c = E.cam_dir(o, -o + np.array([0, 0, -6.0]), (0, .0, 1), 40, .16); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.55, band=.8); s = nrm(np.array([-.72, -.60, .42])); pan(img, c, (0, 0, 0), orient(.10 + .34 * u, .20, .55), s, gain=.66, amb=.003, sat=(1, .4, -.2), satk=.035); return post(img, t, bloom=.12), {}

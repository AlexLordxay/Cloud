# Тінь Місяця біжить Африкою 2.08.2027 (справжній шлях) і затемнення, як його видно з орбіти
import os, sys, math, numpy as np, cv2, astronomy as A
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('..', 'year2026'), ('.',))]
import tin_k as T, ecl as EC, aurora as AU
from ecl import E, W, H, F3, sm, ease, memo
from kosmos import pk, post, nrm
def shadow(ut, day=(2027, 8, 2)):
    """Місяць і вісь тіні в земних осях (км); ut — години UT"""
    t = A.Time.Make(*day, 0, 0, 0).AddDays(ut / 24); R = A.Rotation_EQJ_EQD(t); v = lambda b: (lambda q: np.array([q.x, q.y, q.z]) * A.KM_PER_AU)(A.RotateVector(R, A.GeoVector(b, t, True))); g = math.radians(A.SiderealTime(t) * 15); M, S = E.rz(-g) @ v(A.Body.Moon), E.rz(-g) @ v(A.Body.Sun); d = M - S; D = float(np.linalg.norm(d)); a = d / D; return (*M, *a, D, (nrm(S), g))
def axis_ll(me):
    """де вісь тіні торкається Землі"""
    M, a = np.array(me[:3]), np.array(me[3:6]); b = M @ a; q = b * b - (M @ M - 6371.0 ** 2)
    if q < 0: return None
    P = M + a * (-b - math.sqrt(q)); return math.degrees(math.asin(P[2] / 6371)), math.degrees(math.atan2(P[1], P[0]))
def run(t):
    """41,7…48,0: камера над Африкою, тінь біжить від Середземного моря до Луксора"""
    ut = pk(t, ((41.2, 8.93), (43.5, 9.35), (47.4, 10.02), (48.6, 10.16))); me = shadow(ut); u = (t - 41.4) / 6.6; la, lo, h = pk(t, ((41.2, 13.5), (48.4, 11.0))), pk(t, ((41.2, 16.0), (48.4, 32.5))), pk(t, ((41.2, 2350), (48.4, 1450))); o = AU.ll(la, lo, h); z = nrm(o); tl = pk(t, ((41.2, 13.0), (48.4, 32.0))); G = AU.ll(pk(t, ((41.2, 30.0), (48.4, 23.2))), tl, 0); c = E.cam_dir(o, G - o, z, 52, .06 - .10 * u); img, c, s, m = T.shot(c, ut, me, t, sun_k=20.0, expo=.205, cloud_k=.9, tw_k=.10, ml=0.0, night_k=0.0, stars=.25, air_k=.8); L = axis_ll(me); lab = {'ut': ut}
    if L: x, y, zz = E.project(c, AU.ll(*L, 0)); lab['axis'] = [float(x[0]), float(y[0])]
    for n, q in (('Луксор', (25.69, 32.64)), ('Київ', (50.45, 30.52))): x, y, zz = E.project(c, AU.ll(*q, 0)); lab[n] = [float(x[0]), float(y[0])]
    return post(img, t, bloom=.16, expo=1.05, sat=1.10), lab
def orbit(t):
    """11,6…17,2: телефото з орбіти — Місяць наповзає на Сонце над краєм Землі"""
    sys.path.insert(0, os.path.join(HERE, '..', 'lastsunset')); import evening as V
    x = pk(t, ((11.2, -2.55), (12.4, -2.16), (13.5, -2.07), (15.75, -.03), (16.0, -.012), (17.6, .010))); y0 = .22 * x; sep = math.hypot(x, y0); f = max(.0, 1 - (2 / math.pi) * (math.acos(min(1, sep / 2.03)) - min(1, sep / 2.03) * math.sqrt(1 - min(1, sep / 2.03) ** 2))) if sep > .04 else 0.0; f *= float(E.sm((f - .0251) / .085)); tot = float(E.sm((.25 - sep) / .215)); ut = 28.452 + .010 * (t - 11.6); s, g = V.sun_dir(ut); lat, lon = 49.0, 21.5; o = AU.ll(lat, lon, 440); z = nrm(o); hs = nrm(s - z * (s @ z)); se = math.degrees(math.asin(s @ z)); fov = pk(t, ((11.2, 6.4), (17.6, 4.9))); side = nrm(np.cross(s, z)); up = nrm(np.cross(side, s)); d = nrm(s - up * math.tan(math.radians(fov * pk(t, ((11.2, .085), (17.6, .055)))))); c = E.cam_dir(o, d, z, fov, .05); lk = .055 + .945 * f ** .9; img, c, s, m = V.shot(c, ut, t, sun_k=20.0 * lk, tw_k=.075 * (.25 + .75 * lk), night_k=0.0, lights=0.0, stars=0.0, expo=.52)
    st = np.zeros((H, W, 3), F3); Rz = E.rz(g); E.sky(st, (Rz @ c[0], Rz @ c[1], Rz @ c[2], Rz @ c[3], c[4]), gain=.16 + .5 * tot, band=0.0); r_ = np.random.default_rng(12); n_ = 260; E.points(st, r_.uniform(0, W, n_), r_.uniform(0, H, n_), r_.choice([.62, .8, 1.05], n_, p=[.72, .22, .06]), (r_.pareto(1.6, n_) * .035 * (.35 + tot)).clip(0, .7)[:, None] * np.stack([r_.uniform(.8, 1, n_), r_.uniform(.85, 1, n_), r_.uniform(.8, 1.05, n_)], 1)); img += st * np.where(m < -.5, np.clip(m + 2, 0, 1) ** 2, 0)[..., None]
    X = E.project(c, c[0] + s * 1e6); px = c[4] * math.tan(math.radians(.2666)); cx, cy = float(X[0][0]), float(X[1][0]); EC.eclipse(cx, cy, px, ratio=1.035, dx=x, dy=y0, cor=1.0 * tot, photo=(4.2 if tot < 1 else 0) * (1.0 if sep > .036 else 0), chrom=tot, shine=.030, bg=img, rot=.4, spread=1.0)
    if f > .004: a = math.atan2(-y0, -x); q = min(1.0, (1 - f) * 1.15); EC.glare(img, cx + px * .985 * q * q * math.cos(a), cy - px * .985 * q * q * math.sin(a), .55 * f ** .55, 1.5)
    return post(img, t, bloom=.26, expo=1.12), {'sun': [cx, cy, px], 'moon': [cx + x * px, cy - y0 * px, px * 1.035], 'tot': tot, 'se': se}

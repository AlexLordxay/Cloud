# Світанок на вершині Говерли, 1.01.2027: рельєф, камера, Сонце (без Blender). Вісь +y — азимут 126° (схід Сонця)
import os, math, numpy as np
from scipy.ndimage import map_coordinates, spline_filter
from zcam import sst, fbm, vnoise, WK
M = {}; UP = 5.6; POLE = (2.45, 13.6); PH = 6.7
def dem():
    if 'c' not in M: z = np.load(os.path.join(WK, 'dem', 'dawn.npy')).astype(np.float64); M['z'] = z; M['c'] = spline_filter(z, order=3); M['g'] = float(z[960, 40])
    return M['c']
def steps():
    """сліди, що ведуть до прапора"""
    if 's' not in M:
        r = np.random.default_rng(4); o = []
        for x0, y0, x1, y1, w in ((-10, 34, 1.9, 14.4, 2.0), (-8.4, 36, 1.4, 13.2, -1.6), (8, 31, 3.1, 14.6, 1.2), (1.8, 13.2, .0, 16.5, .6), (3.4, 13.0, 4.2, 16.0, -.7)):
            L = math.hypot(x1 - x0, y1 - y0); n = int(L / .64)
            for i in range(n): u = i / n; nx, ny = -(y1 - y0) / L, (x1 - x0) / L; b = w * math.sin(u * math.pi); s = .15 * (-1) ** i; o.append((x0 + (x1 - x0) * u + nx * (b + s) + r.normal(0, .05), y0 + (y1 - y0) * u + ny * (b + s) + r.normal(0, .05), math.atan2(y1 - y0, x1 - x0) + r.normal(0, .15)))
        M['s'] = o
    return M['s']
def terr(x, y, o=6):
    x, y = np.asarray(x, float), np.asarray(y, float); z = map_coordinates(dem(), [((x + 24000) / 25).ravel(), ((y + 1000) / 25).ravel()], order=3, mode='nearest', prefilter=False).reshape(x.shape); r = np.hypot(x, y); q = sst(140, 700, r); d = 0
    for L, A, i in ((330, 20, 1), (110, 9.0, 2), (38, 3.2, 3), (13, 1.0, 4)): n = np.abs(2 * fbm(x / L + 3 * i, y / L * .8, 3, 70 + i) - 1); d = d + A * (n - .30)
    k = 1 - sst(260, 900, r); a, b = x * .82 + y * .57, -x * .57 + y * .82      # надуви: застругі вздовж вітру
    n1 = np.abs(2 * fbm(a / 7.5 + .6 * fbm(b / 5, a / 9, 2, 8), b / 2.6, 3, 41) - 1); n2 = np.abs(2 * fbm(a / 2.3 + 5, b / .75, 3, 43) - 1); d2 = .85 * (fbm(x / 17, y / 17, 3, 45) - .5) + .30 * (n1 ** 1.4 - .3) + .085 * (n2 - .3) + .020 * (fbm(x / .32, y / .32, 2, 47) - .5)
    z = z + q * d + k * d2 - (x * x + y * y) / 14646000.0
    z = z + .34 * np.exp(-((x - POLE[0]) ** 2 + (y - POLE[1]) ** 2) / .55 ** 2) + .10 * np.exp(-((x - POLE[0] - .7) ** 2 / .5 + (y - POLE[1] + .5) ** 2 / .25))      # надув біля древка
    if r.min() < 45:
        for sx, sy, an in steps():
            i = np.nonzero(((x - sx) ** 2 + (y - sy) ** 2 < .25).ravel())[0]
            if len(i): dx, dy = x.ravel()[i] - sx, y.ravel()[i] - sy; c, s = math.cos(an), math.sin(an); u, v = dx * c + dy * s, -dx * s + dy * c; e = (u / .17) ** 2 + (v / .085) ** 2; z.ravel()[i] += -.11 * np.exp(-e ** 1.6) + .030 * np.exp(-((np.sqrt(e) - 1.45) / .30) ** 2)
    return z - M['g'] - UP
CZ = 2045.1 + UP
T0, T1 = 39.6, 49.8
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def cam_d(t): u = (t - T0) / (T1 - T0); v = .5 * u + .5 * ease(u); return 5.4 - .9 * v, -6.2 + 2.6 * v, 57 - 5.0 * v      # yaw, pitch, fov
def el(t): return float(np.interp(t, (39.6, 40.4, 41.1, 43.2, 49.8), (-1.45, -1.12, -.78, .15, 2.35)))      # Сонце виходить із-за моря туману (обрій −0,8° з висоти 2061 м)
def flag(t, nu=220, nv=120, L=1.95, B=1.28):
    """полотнище 1,95 × 1,28 м: складки біжать навскіс від верхнього кута біля древка, вільний край тріпоче й провисає; довжина тканини зберігається"""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); g = 1 + .22 * math.sin(t * .83) + .12 * math.sin(t * 1.9 + 1); A = np.clip(u / .10, 0, 1) ** .8 * (.35 + .75 * u) * g
    p = 13.5 * u * (1 - .10 * u) - 4.6 * v * (1 - .55 * u) - 6.6 * t; q = 22.0 * u + 5.5 * v - 9.4 * t + 1.7 * np.sin(2.6 * t + 3 * v)
    w = A * (.088 * np.sin(p + .55 * np.sin(.5 * p + 1.1 * t)) + .030 * np.sin(q) * (.4 + .6 * u) + .016 * np.sin(1.9 * q + 2.2 * v + 1)) + .10 * u * math.sin(1.1 * t) + .012 * (fbm(u * 9 + .35 * t, v * 4 - u * 3, 3, 61) - .5) * np.clip(u * 6, 0, 1)
    ds = L / (nu - 1); dw = np.diff(w, axis=0, prepend=w[:1]); dx = np.sqrt(np.maximum(ds * ds - dw * dw, (.25 * ds) ** 2)); dx[0] = 0; dr = np.gradient(.30 * u ** 1.55 * (1.0 - .25 * math.sin(1.4 * t)) * (1 + .18 * v), axis=0); dx = np.sqrt(np.maximum(dx * dx - dr * dr * .6, (.2 * ds) ** 2)); dx[0] = 0; x = np.cumsum(dx, 0)
    zz = -v * B * (1 - .035 * np.cos(p) * u) - .30 * L * .5 * u ** 1.55 * (1.0 - .25 * math.sin(1.4 * t)) * (1 + .18 * v) + .020 * A * np.sin(q); yaw = math.radians(-20 + 6 * math.sin(t * .6)); return np.stack([x * math.cos(yaw) - w * math.sin(yaw), x * math.sin(yaw) + w * math.cos(yaw), zz], -1)

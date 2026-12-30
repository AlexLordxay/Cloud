# Крижинки зблизька: рух кристалів і камери. Одиниця — «радіус» великої пластинки (~0,5 мм насправді)
import math, numpy as np
from scipy.interpolate import PchipInterpolator
NP = 420; _g = np.random.default_rng(23); B = np.array([15.0, 34.0, 15.0])
_P = _g.random((900, 3)); _R = .16 + .55 * _g.random(900) ** 1.6; _S = _g.uniform(.10, .34, 900); _W = _g.uniform(.6, 1.7, (900, 2)); _F = _g.uniform(0, 6.283, (900, 3)); _T = np.radians(_g.uniform(2.0, 11.0, (900, 2)))
def pk(t, ks): a = np.array(ks, float); return float(PchipInterpolator(a[:, 0], a[:, 1])(np.clip(t, a[0, 0], a[-1, 0])))
def crystal(i, t):
    p = _P[i] * B; p = np.array([p[0] + .10 * t, p[1] + .06 * math.sin(t * .5 + _F[i, 0]), p[2] - _S[i] * t]) % B - B / 2; p[1] += B[1] / 2 + 1.2; a = (_T[i, 0] * math.sin(_W[i, 0] * t + _F[i, 0]), _T[i, 1] * math.sin(_W[i, 1] * t + _F[i, 1]), _F[i, 2] + .25 * t * math.sin(_F[i, 2])); return tuple(p), float(_R[i]), a
def d(yaw, p): p, y = math.radians(p), math.radians(yaw); return np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)])
def odna(t): return (0.0, 6.0, 0.0), 1.0, (math.radians(1.5 * math.sin(t * 1.1)), math.radians(1.2 * math.sin(t * .9 + 1)), math.radians(-2.1))
def cam(n, t):
    """місце, напрям, поле зору, фокус, діафрагма, поворот неба"""
    if n == 'pyl':
        y = pk(t, ((11.4, -2.0), (14.5, 1.6), (17.5, 6.2), (20.8, 11.5))); z = pk(t, ((11.4, 1.0), (15, 2.0), (18, 2.4), (20.8, 2.6))); return (pk(t, ((11.4, .3), (20.8, -.6))), y, z), tuple(d(pk(t, ((11.4, 21), (13.2, 19), (17.5, 11), (20.8, 9))), pk(t, ((11.4, 7), (14, 2), (17, -4), (20.8, -13))))), 40.0, 5.0, .85, -103.0
    a = math.radians(pk(t, ((20.0, -34), (22.4, -12), (25.6, 4)))); e = math.radians(pk(t, ((20.0, 30), (22.4, 47), (25.6, 54)))); R = pk(t, ((20.0, 4.6), (22.0, 5.4), (25.6, 6.0))); o = np.array([0, 6.0, 0]) + R * np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); f = np.array([0, 6.0, -.12]) - o; return tuple(o), tuple(f / np.linalg.norm(f)), 38.0, float(np.linalg.norm(f)), .55, -90.0

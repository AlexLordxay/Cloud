# «Останній захід»: спільне для першої сцени — рельєф, камера наїзду, Сонце (без Blender)
import os, math, numpy as np
from scipy.ndimage import map_coordinates, spline_filter
HERE = os.path.dirname(os.path.abspath(__file__)); WK = os.path.join(HERE, '..', '..', 'work', 'lastsunset'); M = {}
def sst(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def vnoise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - xi, y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    def h(a, b): n = (a * 374761393 + b * 668265263 + seed * 1440662683) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy
def fbm(x, y, o=5, seed=0): return sum(vnoise(x * 2 ** k, y * 2 ** k, seed + k) * .5 ** k for k in range(o)) / 2
def DEM_():
    if 'c' not in M: z = np.load(os.path.join(WK, 'dem', 'z.npy')).astype(np.float64); M['z'] = z; M['c'] = spline_filter(z, order=3)
    return M['c']
CAM0 = (0.0, 0.0, 1389.3 + 14.0); HOV = (-25.0, 19675.0)
def terr(x, y, o=6):
    """висота відносно камери (з кривиною Землі й заломленням) + дрібний рельєф: балки, скелі, надуви"""
    x, y = np.asarray(x, float), np.asarray(y, float); z = map_coordinates(DEM_(), [((x + 24000) / 25).ravel(), ((y + 1000) / 25).ravel()], order=3, mode='nearest', prefilter=False).reshape(x.shape); q = sst(300, 900, y); r = np.hypot(x - HOV[0], y - HOV[1]); s = .35 + .65 * sst(40, 420, r); d = 0
    for L, A, i in ((330, 15, 1), (110, 6.5, 2), (38, 2.4, 3), (13, .8, 4), (4.5, .26, 5), (1.6, .09, 6))[:max(1, o - 2)]: n = np.abs(2 * fbm(x / L + 3 * i, y / L * .8, 3, 70 + i) - 1); d = d + A * (n - .30) * (1 if L < 20 else s)
    return z + q * d - (x * x + y * y) / 14646000.0 - CAM0[2]
LEV = (1.05, 2.1, 4.2, 8.0, 15.0)
def summit():
    if 's' not in M: X, Y = np.meshgrid(np.linspace(-200, 150, 351), np.linspace(19480, 19900, 211), indexing='ij'); Z = terr(X, Y, 9); e = Z / Y; i = np.unravel_index(e.argmax(), e.shape); M['s'] = (float(X[i]), float(Y[i]), float(Z[i]))
    return M['s']
def peak_el(): s = summit(); return math.degrees(math.atan2(s[2], math.hypot(s[0], s[1])))
def pitch_at(f):
    """вершина в кадрі: на початку нижче центра (y≈1200), наприкінці вище (y≈900)"""
    u = float(sst(math.log(1.05), math.log(LEV[-1]), math.log(f))); y = 1200 * (1 - u) + 900 * u; return peak_el() + math.degrees(math.atan((y - 960) / 960 * math.tan(math.radians(f / 2))))
SUN_EL = math.radians(2.02)
if __name__ == '__main__': print('вершина', summit(), peak_el(), [round(pitch_at(f), 3) for f in LEV])

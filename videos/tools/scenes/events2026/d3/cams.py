# Камери й розташування 3D-сцен (спільні для Blender і eng.py). Час — на шкалі відео.
import math
import numpy as np
FPS = 30
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k
def look(o, t, up, fov): o = np.asarray(o, float); return o, nrm(np.asarray(t, float) - o), np.asarray(up, float), fov
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
CAM = {}
def orient(lat, lon, az, n, t):
    """матриця: точка (lat, lon) кулі дивиться вздовж n, а напрям азимуту az (0 — північ) у ній — вздовж t"""
    a, o, z = map(math.radians, (lat, lon, az)); up = np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)]); no = np.array([-math.sin(a) * math.cos(o), -math.sin(a) * math.sin(o), math.cos(a)]); ea = np.cross(no, up)
    d = no * math.cos(z) + ea * math.sin(z); L = np.stack([up, d, np.cross(up, d)], 1); n = nrm(n); t = nrm(np.asarray(t) - n * (np.asarray(t) @ n)); return np.stack([n, t, np.cross(n, t)], 1) @ L.T
# ---- «Оріон» над Місяцем: метри біля корабля; Місяць — куля 3000, видима під справжнім кутом (6,5 тис. км над поверхнею)
def _c(t):
    u = (t - 31.0) / 5.0; a = math.radians(-92 + 4.5 * u); d = 66 - 17 * u; return look((d * math.cos(a), d * math.sin(a), 3.5 - 1.0 * u), (.5 - 1.2 * u, 0, .6 - 1.9 * u), (0, 0, 1), 20)
CAM['orion'] = _c
def _pose(t):
    u = (t - 31.0) / 5.0; R = rotz(math.radians(-62 + 14 * u)) @ rotx(math.radians(70 - 10 * u)) @ rotz(math.radians(20 + 20 * u)); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = R @ np.array([0, 0, .6]); return M
_o, _f, _u, _ = _c(33.5); _r = nrm(np.cross(_f, _u)); _up = np.cross(_r, _f); _a = math.radians(12.6)
ORION = dict(sun=nrm(-.86 * _r + .30 * _up + .16 * _f), mr=3000.0, mc=tuple(_o + 14300 * (_f * math.cos(_a) - _up * math.sin(_a))), pose=_pose, site=(-22.0, -98.0), earth=nrm(_f - _r * .060 + _up * .072), mrot=orient(-22, -98, 100, _up, -_f))
# ---- «Вояджер-1»: антена дивиться на Сонце; камера пролітає повз
VS = nrm((.30, .86, .20))
def _vp(t):
    u = (t - 52.0) / 7.0; z = VS; x = nrm(np.cross((0, 0, 1), z)); y = np.cross(z, x); B = np.stack([x, y, z], 1); M = np.eye(4); M[:3, :3] = B @ rotz(math.radians(200 + 26 * u)); return M
VOY = dict(sun=VS, pose=_vp)
def _cv(t):
    x = min(1.0, max(0.0, (t - 52.3) / 5.9)); a = math.radians(121 + 110.5 * (1 - (1 - x) ** 1.5) + 1.6 * (t - 52.3)); d = 21 - 6.0 * sm(x); s_ = 1.0 * sm((x - .45) / .55); o = np.array([d * math.cos(a), d * math.sin(a), -2.6 + 1.7 * x])
    r = nrm(np.cross(-o, (0, 0, 1))); return look(o, np.array([.1, 0, 1.3]) - r * s_, (0, 0, 1), 44)      # наприкінці в кадр зліва входить Сонце — яскрава зоря
CAM['voy'] = _cv
# ---- затемнення 3 березня, вид із Місяця: Земля закриває Сонце. Км, осі Місяця; камера за 150 км над поверхнею, дивиться на схід
def mll(lat, lon, h=0.0): a, o = math.radians(lat), math.radians(lon); return (1737.4 + h) * np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)])
_ec = mll(-15, -104, 0) / 1737.4; _ee = np.array([-math.sin(math.radians(-104)), math.cos(math.radians(-104)), 0.0]); _en = np.cross(_ec, _ee)
EARTH_D = nrm(_ee * math.cos(math.radians(-12.6)) + _ec * math.sin(math.radians(-12.6)) + _en * .012)
def _cl(t):
    u = (t - 20.9) / 4.2; o = mll(-15.0 + .5 * u, -105.2 + 2.6 * u, 150 - 16 * u); f = _ee * math.cos(math.radians(-16.9)) + _ec * math.sin(math.radians(-16.9)); return o, nrm(f), _ec, 31 - 2.5 * u
CAM['lunar'] = _cl
# ---- кільцеподібне 17 лютого: Місяць наповзає на середину Сонця; Місяць — куля радіуса 1 у початку координат
RSUN = nrm((0.0, 1.0, 0.0)); RD = 7.62
def _cr(t):
    th = math.radians(24.0) * (1 - sm((t - 13.2) / 3.9)) ; d = RD * (1 - .34 * (1 - sm((t - 13.2) / 4.0))); o = np.array([-math.sin(th) * d, -math.cos(th) * d, -.10 * d * math.sin(th)]); return look(o, o + nrm(nrm(-o) * (1 - .30 * math.sin(th)) + RSUN * .30 * math.sin(th)), (0, 0, 1), 40)
CAM['ring'] = _cr

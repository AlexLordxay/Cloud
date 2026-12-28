# «Квадрантиди»: камера й справжнє небо. Під Петросом (48,187° пн. ш., 24,425° сх. д.), 4.01.2027, 05:40 за Києвом
import math, numpy as np
A0 = 122.0; LAT, LON = 48.1866, 24.4250; UT = (2027, 1, 4, 3, 40, 0); RAD = (230.1, 49.7)      # азимут осі +y; радіант (J2000)
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def pitch(p, fov, o=(0, 0, 0), yaw=0.0): p, y = math.radians(p), math.radians(yaw); return tuple(o), (math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)), (0, 0, 1), fov
HOOK = 10.6
def cam_hook(t):
    """гачок 0…10,6 с: камера повільно підіймається й пливе вперед стежкою"""
    u = max(0.0, t) / HOOK; v = .55 * u + .45 * ease(u); return pitch(14.2 - 1.6 * v, 62, (1.0 - 3.0 * v, -1.5 + 6.5 * v, 3.1 + 3.4 * v), 0.0)
FIN = (-2.0, 5.0, 6.5)                                    # місце камери у фіналі (далі — лише повороти)
def cam_fin(t):
    """фінал 58,3…: від хатини вгору до неба"""
    u = ease((t - 59.6) / 9.5); return pitch(12.6 + 21.5 * u, 62 + 4 * u, FIN, 0.0)
# болід: місцеві напрямки (азимут від осі +y, висота), рух 0,0 -> 1,75 с
B0, B1 = (-13.5, 44.0), (9.5, 15.5); BT = 1.75
def ldir(yaw, alt): a, y = math.radians(alt), math.radians(yaw); return np.array([math.sin(y) * math.cos(a), math.cos(y) * math.cos(a), math.sin(a)])
def bol_u(t): return .30 + .70 * min(1.0, max(0.0, t / BT))
def bol_pos(t): a, b = ldir(*B0), ldir(*B1); u = bol_u(t); v = a * (1 - u) + b * u; return v / np.linalg.norm(v)
def bol_lum(t):
    """яскравість: наростає, кінцевий спалах о 1,55 с, гасне"""
    if t < 0: return 0.0
    g = .42 + .34 * (t / 1.3) ** 1.5 if t < 1.3 else .76; g += .75 * math.exp(-((t - 1.52) / .12) ** 2) + .10 * math.sin(t * 31) * math.sin(t * 17); return max(0.0, g * (1.0 if t < 1.6 else math.exp(-(t - 1.6) / .13)))
# астероїд 21,6…30,7 с: наближення, проліт над поверхнею, відхід (комета «оживає»)
def _k(t, ks):
    """плавна крива через ключі (монотонний кубічний сплайн)"""
    from scipy.interpolate import PchipInterpolator; a = np.array(ks, float); return PchipInterpolator(a[:, 0], a[:, 1])(np.clip(t, a[0, 0], a[-1, 0]))
A_T0, A_T1 = 21.6, 30.8
def cam_ast(t):
    lr = _k(t, ((20.6, math.log(12.5)), (22.0, math.log(8.6)), (24.0, math.log(5.2)), (25.9, math.log(3.05)), (27.2, math.log(4.0)), (28.8, math.log(8.6)), (30.9, math.log(15.5)))); az = math.radians(_k(t, ((20.6, -30), (23, -20), (25.9, 4), (28.5, 30), (30.9, 46)))); el = math.radians(_k(t, ((20.6, 3), (23.5, 9), (25.9, 20), (28, 13), (30.9, 4)))); r = math.exp(lr)
    o = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)]) * r; g = np.array([_k(t, ((20.6, 0), (24, -.20), (25.9, -.35), (28, 0), (31, 0))), _k(t, ((20.6, 0), (25.9, -.55), (28, 0), (31, 0))), _k(t, ((20.6, -.35), (24, -.05), (25.9, .10), (28, -.25), (31, -.9)))]); f = g - o; return tuple(o), tuple(f / np.linalg.norm(f)), (.30, 0, 1), 44.0

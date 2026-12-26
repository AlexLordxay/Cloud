# Камери «Неба новорічної ночі» й справжнє небо: Київ, 1.01.2027 00:00
import math, numpy as np
A0 = 190.0          # азимут осі +y
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def cam_vil(t):
    """гачок: камера піднімається від села до Сіріуса й Оріона"""
    u = sm(t / 6.0); p = math.radians(9.5 + 5.0 * u); return (0.0, -4.0 + 5 * u, 2.6 + 3.2 * u), (0, math.cos(p), math.sin(p)), (0, 0, 1), 58.0
def hor2eq(a0=A0, ut=(2026, 12, 31, 22, 0, 0), lat=50.45, lon=30.52):
    """матриця: місцеві осі (праворуч, уперед, угору) -> J2000"""
    import astronomy as A
    t = A.Time.Make(*ut); R = np.array(A.Rotation_HOR_EQJ(t, A.Observer(lat, lon, 170)).rot).T; a = math.radians(a0); b = a + math.pi / 2
    return R @ np.stack([[math.cos(b), -math.sin(b), 0], [math.cos(a), -math.sin(a), 0], [0, 0, 1.0]], 1)

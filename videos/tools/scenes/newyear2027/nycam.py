# Камери «Неба новорічної ночі» й справжнє небо: Київ, 1.01.2027 00:00
import math, numpy as np
A0 = 190.0          # азимут осі +y
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
HOOK = 7.4
def cam_vil(t):
    """гачок 0…HOOK: від ялинки назад і вгору над село; далі камера стоїть (лише повороти — з панорами)"""
    u = .10 * min(1.0, max(0.0, t / HOOK)) + .90 * ease((t + .5) / (HOOK + .5)); u0 = .90 * ease(.5 / (HOOK + .5)); u = (u - u0) / (1 - u0); p = math.radians(17.5 - 3.5 * u)
    return (-1.6 + 1.6 * u, 25.0 - 27.0 * u, -1.4 + 9.9 * u + 1.6 * math.sin(math.pi * u)), (0, math.cos(p), math.sin(p)), (0, 0, 1), 60.0
def pitch(p, fov, o=(0, 0, 0), yaw=0.0): p, y = math.radians(p), math.radians(yaw); return tuple(o), (math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)), (0, 0, 1), fov
# нерухомі краєвиди (EXR, 1350×2400): камера й азимут осі +y
STILL = dict(panoA=pitch(14, 78, cam_vil(HOOK)[0]), panoB=pitch(22, 88, cam_vil(0)[0]), saturn=pitch(4.6, 15.0), west=pitch(4.6, 15.0), moon=pitch(1.62, 2.9), forest=pitch(25, 66, (0, 0, 1.7)), church=pitch(12.5, 60, (0, 0, 2.0)))
def hor2eq(a0=A0, ut=(2026, 12, 31, 22, 0, 0), lat=50.45, lon=30.52):
    """матриця: місцеві осі (праворуч, уперед, угору) -> J2000"""
    import astronomy as A
    t = A.Time.Make(*ut); R = np.array(A.Rotation_HOR_EQJ(t, A.Observer(lat, lon, 170)).rot).T; a = math.radians(a0); b = a + math.pi / 2
    return R @ np.stack([[math.cos(b), -math.sin(b), 0], [math.cos(a), -math.sin(a), 0], [0, 0, 1.0]], 1)

# «Квадрантиди»: камера й справжнє небо. Карпати (Чорногора, 48,1° пн. ш., 24,5° сх. д.), 4.01.2027, 05:40 за Києвом
import math, numpy as np
A0 = 128.0; LAT, LON = 48.1, 24.5; UT = (2027, 1, 4, 3, 40, 0); RAD = (230.1, 49.7)      # азимут осі +y; радіант (епоха J2000)
def pitch(p, fov, o=(0, 0, 0), yaw=0.0): p, y = math.radians(p), math.radians(yaw); return tuple(o), (math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)), (0, 0, 1), fov
VIEW = pitch(13.5, 62, (0, 0, 4.6))

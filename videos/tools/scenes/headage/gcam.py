import math, numpy as np
from icam import pk
SUN = (.62, -.50, .60)
def cam(t):
    a = math.radians(pk(t, ((34.2, 34), (42.6, 62)))); e = math.radians(pk(t, ((34.2, 16), (36, 30), (38.5, 55), (42.6, 64)))); d = pk(t, ((34.2, 5.4), (36, 7.2), (38.5, 9.8), (42.6, 12.4))); o = d * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); g = np.array([0, pk(t, ((34.2, .5), (37, 0))), pk(t, ((34.2, -.3), (37, -1.2), (42.6, -2.0)))]); f = g - o; return tuple(o), tuple(f / np.linalg.norm(f)), (0, 0, 1), 46.0

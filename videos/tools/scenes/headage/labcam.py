# камера лабораторії (та сама, що у lab.py) — для підписів
import numpy as np
from icam import pk
Z0 = .182; DZ = .33; XA, XB = -.165, .175
def cam(t): x = pk(t, ((14.4, -.30), (16.6, -.22), (21.1, .10))); d = pk(t, ((14.4, .74), (16.6, 1.38), (21.1, 1.72))); z = pk(t, ((14.4, .25), (16.6, .40), (21.1, .58))); g = np.array([pk(t, ((14.4, XA), (16.4, .0), (21.1, .0))), 0, pk(t, ((14.4, Z0), (16.6, .32), (21.1, .335)))]); o = np.array([x, -d, z]); f = g - o; return tuple(o), tuple(f / np.linalg.norm(f)), (0, 0, 1), 44.0, float(np.linalg.norm(f))

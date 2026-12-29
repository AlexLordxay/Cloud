# перевірка польоту без рендера: де на екрані названі міста й як швидко рухається картинка
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film as F, numpy as np
import evening as V
from evening import E, AU
WIN = {'Луганськ': (6.9, 10.6), 'Харків': (16.05, 18.9), 'Дніпро': (18.9, 21.9), 'Київ': (22.0, 24.4), 'Сімферополь': (24.5, 27.3), 'Одеса': (27.4, 30.1), 'Львів': (30.2, 32.9), 'Ужгород': (33.1, 36.6)}
def pos(t, n): c = F.cam_fly(t); x, y, z = E.project(c, AU.ll(*F.CITY[n], .2)); return x[0], y[0], z[0]
for n, (a, b) in WIN.items():
    r = [pos(t, n) for t in np.linspace(a, b, 5)]; T = np.linspace(a, b, 200); al = [float(V.sun_alt(*F.CITY[n], V.sun_dir(float(F.pk(t, F.UTK)[0]))[0])) for t in T]; i = int(np.argmax(np.array(al) < -.833)); print(f'{n:12s}', [f'{x:.0f},{y:.0f}' for x, y, _ in r], 'захід о t =', round(T[i], 2), 'UT', round(float(F.pk(T[i], F.UTK)[0]), 3))
g = lambda t: np.array([[E.project(c, P)[0][0], E.project(c, P)[1][0]] for c in [F.cam_fly(t)] for P in (AU.ll(49, 31, 0), AU.ll(48, 27, 0), AU.ll(47, 34, 0))])
T = np.arange(6, 38.5, 1 / 30); D = np.array([g(t) for t in T]); v = np.linalg.norm(np.diff(D, axis=0), axis=2).max(1); print('рух, пікс/кадр по секундах:', [round(float(v[k:k + 30].max()), 1) for k in range(0, len(v), 30)]); a = np.abs(np.diff(v)); print('найбільший стрибок швидкості', round(float(a.max()), 2), 'о', round(float(T[a.argmax()]), 2))

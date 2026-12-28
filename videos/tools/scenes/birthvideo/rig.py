# Час і рух «Твого польоту»: розклад сцен, шлях кулі відносно камери, напрям шлейфу. Час — на шкалі відео.
import math, json, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, 'config.json'))); FPS = 30; DUR = 62.0; FOV = 46.0; PITCH = -1.6
SHOTS = [('hook', 0.0), ('map', 4.15), ('neptune', 13.45), ('saturn', 18.3), ('jupiter', 25.1), ('mars', 30.3), ('moon', 35.3), ('earth', 40.1), ('house', 46.6), ('end', DUR)]
XF = dict(map=.40, neptune=.38, saturn=.42, jupiter=.42, mars=.42, moon=.42, earth=.42, house=.50)       # пів тривалості розчинення перед сценою
START = dict(SHOTS)
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def ease(x): x = min(1.0, max(0.0, x)); return x ** 3 * (x * (6 * x - 15) + 10)
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def span(s): k = [q[0] for q in SHOTS].index(s); a = SHOTS[k][1] - XF.get(s, 0); n = SHOTS[k + 1]; return max(0, a), min(DUR, n[1] + XF.get(n[0], 0))
def spline(t, K):
    """плавна крива через ключі (t, …) — Catmull–Rom"""
    T = [k[0] for k in K]; V = np.array([k[1:] for k in K], float)
    if t <= T[0]: return V[0]
    if t >= T[-1]: return V[-1]
    i = max(j for j in range(len(T)) if T[j] <= t); h = T[i + 1] - T[i]; u = (t - T[i]) / h; m = lambda j: np.zeros_like(V[0]) if j in (0, len(T) - 1) else (V[j + 1] - V[j - 1]) / (T[j + 1] - T[j - 1])
    a, b, c, d = 2 * u ** 3 - 3 * u * u + 1, u ** 3 - 2 * u * u + u, -2 * u ** 3 + 3 * u * u, u ** 3 - u * u; return a * V[i] + b * h * m(i) + c * V[i + 1] + d * h * m(i + 1)
# куля в осях камери: x — праворуч, y — уперед, z — угору (радіус кулі = 1)
P = [(0.0, .06, 4.7, -.20), (1.6, .0, 5.0, -.22), (3.0, -.05, 6.4, -.30), (3.9, .3, 17, .6), (4.7, 2.2, 60, 6.5)]
P2 = [(12.9, -9, 95, 17), (13.7, -2.2, 38, 4.4), (14.7, -.25, 12.2, -.55), (16.4, .30, 10.6, -1.0), (18.3, .05, 10.6, -1.45), (21.5, -.35, 10.2, -1.62), (25.1, .10, 10.8, -1.35), (27.7, .45, 10.6, -1.2), (30.3, .05, 10.8, -1.1), (32.8, -.40, 10.3, -1.25), (35.3, -.05, 11.2, -.9), (37.7, .40, 11.4, -.55), (40.1, .30, 11.0, -.35), (42.5, .55, 10.4, .10), (45.0, .40, 11.6, -.25), (46.6, -.25, 15.5, -1.3), (47.4, -.6, 21, -2.5)]
TL = [(0, .72, .55, .55), (3.0, .60, .60, .55), (4.7, -.35, -.90, -.10), (12.9, -.10, .95, .18), (14.7, .62, .85, .32), (18.3, .66, .92, .22), (21.5, .62, .95, .20), (25.1, .70, .85, .34), (30.3, .60, .80, .45), (35.3, .86, .55, .34), (37.7, .92, .42, .34), (40.1, .62, .62, .62), (42.5, .44, .62, .80), (47.4, .40, .35, 1.0)]
def orb(t):
    p = spline(t, P if t < 8 else P2); w = .05 * np.array([math.sin(t * 1.9), 0, math.sin(t * 2.6 + 1)]) * (1 if 1 < p[1] < 14 else 0); return p + w, nrm(spline(t, TL))
SPEED = 6.4                                   # одиниць за секунду — усе навколо летить уздовж шлейфу
# ---------------------------------------------------------------- фінал: камера стоїть, куля спускається до вікна
HO, HL = np.array([0, 0, 1.7]), np.array([0, 30, 7.4]); WINP = np.array([0.0, 29.75, 7.45]); T_IN = 51.35
HP = [(46.0, 10.5, 23.0, 30.0), (47.2, 8.2, 20.5, 22.5), (48.4, 4.0, 16.0, 12.0), (49.4, 1.55, 14.6, 7.7), (50.2, .75, 16.2, 7.0), (50.85, .12, 22.5, 7.1), (51.35, 0, 29.4, 7.45), (52, 0, 30.2, 7.45)]
def house_orb(t):
    p = spline(t, HP); v = spline(t + .03, HP) - spline(t - .03, HP); d = nrm(-v + np.array([.02, 0, .035])) if t < 49.6 else None; k = sm((t - 49.0) / 1.0); d0 = nrm((.62, .10, 1.0)); d = nrm((d if d is not None else d0) * (1 - k) + nrm((.45, -.55, .75)) * k); return p, d, 1.12 * (1 - .52 * sm((t - 50.3) / 1.05)), 1 - sm((t - 51.2) / .32)
def house_fov(t): return 58.0 - 11.0 * ease((t - 50.6) / 11.0)
def house_look(t): u = ease((t - 50.6) / 11.0); return HL + np.array([0, 0, -.95]) * u
def win(t): return sm((t - 51.15) / .75)
def flash(t): return math.exp(-((t - 51.42) / .17) ** 2) + .35 * math.exp(-max(0, t - 51.42) / .9) * sm((t - 51.18) / .5)
# денний фінал: після спалаху камера їде над снігом до самого вікна (t — шкала сцени «будинок»)
DOL = (51.5, 59.65, np.array([0.0, 16.6, 6.35]), WINP + np.array([0, 0, -.42]), 44.0)
def dolly(t):
    a, b, P1, L1, f1 = DOL; x = min(1.0, max(0.0, (t - a) / (b - a))); q = x * x * (3 - 2 * x); q = q * .75 + (1 - (1 - x) ** 3) * x * .25; o = HO + (P1 - HO) * np.array([q, q, q ** 1.15]); l = HL + (L1 - HL) * min(1.0, q * 1.25) ** 1.0; return o, l, 58.0 + (f1 - 58.0) * q
def _dk(n=9):      # ключові точки: рівні кроки за масштабом вікна в кадрі
    T = np.linspace(DOL[0], DOL[1], 400); m = np.array([-math.log(np.linalg.norm(WINP - dolly(t)[0]) * math.tan(math.radians(dolly(t)[2]) / 2)) for t in T]); return [float(np.interp(q, m, T)) for q in np.linspace(m[0], m[-1], n)]
DKEYS = _dk()
KL = [k for k in range(9) if os.path.exists(f"work/birthvideo/exr/dkey/room_{k}.exr")] or list(range(9))      # ключові точки, які пораховано
def roomk(t): return 2.9 * max(win(t), sm((t - 51.3) / .5)) + 5.0 * flash(t)      # яскравість кімнати в готовому кадрі

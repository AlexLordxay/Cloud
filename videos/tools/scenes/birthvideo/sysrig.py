# Сонячна система того дня: напрямки на планети — справжні (Astronomy Engine), відстані й розміри стиснуті. Спільні позиції й камера для Blender (sys3d.py) і складання (sysmap.py).
import math, numpy as np, astronomy as A
from rig import CFG, nrm, ease, sm, spline
NM = ['Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune']; UK = dict(zip(NM, ['Меркурій', 'Венера', 'Земля', 'Марс', 'Юпітер', 'Сатурн', 'Уран', 'Нептун']))
RO = dict(zip(NM, [1.25, 1.95, 2.8, 3.5, 5.2, 6.6, 7.9, 9.1])); RP = dict(zip(NM, [.13, .22, .25, .19, .75, .58, .44, .43])); RS = .52; DUR = 16.0
T0 = A.Time.Make(*CFG['utc']); _EQ = np.array(A.Rotation_EQJ_ECL().rot).T
def lon(n, day=0.0): v = A.HelioVector(getattr(A.Body, n), T0.AddDays(day)); v = _EQ @ np.array([v.x, v.y, v.z]); return math.atan2(v[1], v[0])
L0 = {n: lon(n) for n in NM}
def pos(m): return {n: RO[n] * np.array([math.cos(L0[n]), math.sin(L0[n]), 0]) for n in NM}
# камера: (час, x, y, z, куди дивитися x, y, z) — уздовж кілець Сатурна → Юпітер → Уран і Нептун удалині → Венера, Сонце → Земля → угору, уся система
C = [(0.0, 2.75, 5.15, .62, 5.75, 3.35, -.05), (1.7, 2.75, 3.75, .55, 5.6, 2.75, .0), (3.4, 2.75, 1.75, .48, 5.25, .22, .02), (5.1, 2.50, -.85, .62, 5.05, -6.9, .0), (6.7, 1.35, -3.05, .72, .78, -.62, .0), (8.1, -1.45, -2.75, .80, -.20, .35, .0), (9.7, -2.75, .75, .72, -.62, 2.45, .02), (11.9, -9.6, 2.0, 6.2, .5, .35, -.2), (13.4, -14.6, 3.2, 10.4, 1.1, -.42, -.35), (16.0, -15.2, 2.6, 10.8, 1.1, -.45, -.35)]
FOVM = 56.0
def cam(m): k = spline(m, C); o = k[:3]; return o, nrm(k[3:] - o)

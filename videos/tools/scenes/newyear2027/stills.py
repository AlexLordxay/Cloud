# Нерухомі краєвиди (для поворотів камери вистачає одного кадру): python3 scenes/newyear2027/stills.py <panoA|panoB|saturn|moon|forest|church> [spp] [res%]
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'events2026', 'd3'))
import bpy, bl, village as V, nycam as N
from mathutils import Matrix
OUT = os.path.join(bl.TOOLS, 'work', 'newyear2027', 'still'); os.makedirs(OUT, exist_ok=True)
def go(name, suffix=''):
    r = bl.S.render; r.resolution_x, r.resolution_y = 1350, 2400; bl.S.camera.data.clip_end = 1e5; bl.setcam(*N.STILL[name]); r.filepath = os.path.join(OUT, name + suffix + '.exr'); bpy.ops.render.render(write_still=True)
def world(spp, res): bl.init(spp, res); bl.S.cycles.max_bounces = 4; bl.S.cycles.sample_clamp_indirect = 3.0; return V.mats()
def trees(m, n=5, h=10.0, snow=.95, s0=60): T = [V.spruce(s0 + k, m.green, m.snow, m.trunk, h, snow) for k in range(n)]; [setattr(o, 'location', (0, -9000, 0)) for o in T]; return T
def terrain(m, hz, x0, x1, y0, y1, nx, ny): X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); return bl.mesh('t', np.stack([X, Y, hz(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
def passes(name, A, B):
    """два світла окремо: небо (_a) і світило чи світанок (_b)"""
    A(); go(name, '_a'); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; V_ = [m for m in bpy.data.materials if m.name.startswith('win')]
    for m in V_: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
    B(); go(name, '_b')
def saturn(spp, res):
    m = world(spp, res); g = np.random.default_rng(11); D = 420.0
    def hz(x, y): u = (y - D) / 60; return 11 + 9 * np.sin(x / 47 + .6) - .055 * x + 13 * (V.fbm(x / 60 + 5, y / 60, 5, 3) - .5) - 12 * np.abs(u) ** 1.5
    terrain(m, hz, -95, 95, D - 170, D + 60, 900, 700); T = trees(m)
    for i in range(620):
        y = D - 120 + 150 * g.random() ** .7; x = g.uniform(-62, 62)
        if V.fbm(np.float64(x / 25 + 3), np.float64(y / 25), 3, 9) < .43 or (y > D - 25 and -21 < x < 19): continue
        V.inst(T[g.integers(5)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), g.uniform(.55, 1.5), g.uniform(0, 6.28))
    for x, s in ((-24, 1.5), (-20.5, 1.0), (21, 1.35), (17.5, .8), (4.5, .55)): V.inst(T[g.integers(5)], (x, D, float(hz(np.float64(x), np.float64(D))) - .2), s, g.uniform(0, 6.28))
    passes('saturn', lambda: (bl.bg(.10, .18, .40, .34), bl.sun((-.4, -.5, .8), .22, (.55, .72, 1), 20)), lambda: (bl.bg(0, 0, 0, 0), bl.sun((-.1, .93, .22), .55, (1, .74, .46), 6)))
def west(spp, res):
    """захід о 23:59: той самий хребет, на схилі хатина з вогником; світить лише зоряне небо"""
    m = world(spp, res); g = np.random.default_rng(11); D = 420.0; HX, HY = -7.5, 377.0
    def hz(x, y): u = (y - D) / 60; return 11 + 9 * np.sin(x / 47 + .6) - .055 * x + 13 * (V.fbm(x / 60 + 5, y / 60, 5, 3) - .5) - 12 * np.abs(u) ** 1.5
    terrain(m, hz, -95, 95, D - 170, D + 60, 900, 700); T = trees(m); h0 = V.height; V.height = lambda x, y: hz(np.float64(x), np.float64(y)); V.house(m, HX, HY, .22, 1.0, (1, 1, 2), 3); V.height = h0
    for i in range(620):
        y = D - 120 + 150 * g.random() ** .7; x = g.uniform(-62, 62)
        if V.fbm(np.float64(x / 25 + 3), np.float64(y / 25), 3, 9) < .43 or (y > D - 25 and -21 < x < 19) or (abs(x - HX) < 9 and HY - 34 < y < HY + 9): continue
        V.inst(T[g.integers(5)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), g.uniform(.55, 1.5), g.uniform(0, 6.28))
    for x, y, s in ((-24, D, 1.5), (-20.5, D, 1.0), (21, D, 1.35), (17.5, D, .8), (-15.5, HY + 6, .75), (.8, HY + 9, .5)): V.inst(T[g.integers(5)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), s, g.uniform(0, 6.28))
    bl.bg(.10, .18, .40, .34); bl.sun((-.4, -.5, .8), .22, (.55, .72, 1), 20); print('CH', HX, HY, float(hz(np.float64(HX), np.float64(HY)))); go('west')
def moon(spp, res):
    """телеоб'єктив: хребет за 1,5 км, Місяць у справжньому кутовому розмірі"""
    m = world(spp, res); g = np.random.default_rng(23); D = 1500.0
    def hz(x, y): return 34 + 5.0 * np.sin(x / 13 + 2.2) + 11 * (V.fbm(x / 26 + 8, y / 26, 5, 4) - .5) - ((y - D) / 26) ** 2 * np.where(y > D, 1, 2.0)
    terrain(m, hz, -40, 40, D - 135, D + 40, 800, 1200); T = trees(m, 6, 10.0, .95, 80)
    for i in range(640):
        y = D - 118 + 122 * g.random() ** .8; x = g.uniform(-32, 32)
        if y > D - 14 and -9 < x < 7.5: continue
        if V.fbm(np.float64(x / 12 + 3), np.float64(y / 12), 3, 19) < .45: continue
        V.inst(T[g.integers(6)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), g.uniform(.5, 1.25), g.uniform(0, 6.28))
    for x, s in ((-10.5, 1.2), (-13.0, .85), (9.0, 1.05), (12.2, 1.35), (-2.0, .42)): V.inst(T[g.integers(6)], (x, D - .5, float(hz(np.float64(x), np.float64(D))) - .2), s, g.uniform(0, 6.28))
    passes('moon', lambda: (bl.bg(.10, .18, .40, .30), bl.sun((-.4, -.5, .8), .20, (.55, .72, 1), 20)), lambda: (bl.bg(0, 0, 0, 0), bl.sun((.0, .95, .16), .6, (1, .72, .44), 2)))
def forest(spp, res):
    m = world(spp, res); g = np.random.default_rng(31)
    def hz(x, y): return .9 * (V.fbm(x / 9, y / 9, 4) - .5) + .07 * np.abs(x) - .01 * y + 24 * V.sst(90, 420, y) * V.fbm(x / 90 + 2, y / 120, 4, 3)
    terrain(m, hz, -60, 60, -4, 120, 700, 800); terrain(m, hz, -400, 400, 119, 700, 400, 400); T = trees(m, 6, 14.0, .95, 40); HT = [V.fir(140 + k, m.green, m.snow, m.trunk, 14.0, .9, 1.15) for k in range(3)]; [setattr(o, 'location', (0, -9000, 0)) for o in HT]
    for i in range(460):
        y = 6 + 200 * g.random() ** 1.3; x = math.copysign(g.uniform(5.2, 24) + .20 * y, g.random() - .5); V.inst(HT[i % 3] if y < 45 else T[g.integers(6)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), g.uniform(.6, 1.35), g.uniform(0, 6.28))
    for i in range(500): y = g.uniform(130, 460); x = g.uniform(-200, 200); V.inst(T[g.integers(6)], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), g.uniform(.7, 1.3), g.uniform(0, 6.28))
    for x, y, s in ((-6.6, 13, 1.15), (6.9, 14.5, 1.3), (-8.8, 20, 1.45), (9.4, 23, 1.2), (3.2, 19, .22), (-3.4, 16, .17)): V.inst(HT[int(y) % 3], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), s, g.uniform(0, 6.28))
    bl.bg(.10, .18, .40, .34); bl.sun((-.35, -.45, .82), .30, (.55, .72, 1.0), 18); go('forest')
def church(spp, res):
    m = world(spp, res); g = np.random.default_rng(37); base = set(bpy.data.objects)
    src = [l for l in open(os.path.join(HERE, '..', 'events2026', 'd3', 'church.py')).read().split('\n') if not l.startswith(('import bpy', 'import os', 'from math', 'bl.init', 'bl.sun', 'bl.setcam', 'g = np', 'for x in (-.85'))]
    exec(compile('import math\n' + '\n'.join(src), 'church', 'exec'), dict(bl=bl, np=np, math=math, bpy=bpy)); new = [o for o in bpy.data.objects if o not in base]
    def hz(x, y): return -2.2 * V.sst(0, 26, y) + 4.4 * np.exp(-((x + 1.0) / 17) ** 2 - ((y - 52) / 15) ** 2) + .8 * (V.fbm(x / 10, y / 10, 4) - .5) - 24 * V.sst(66, 210, y) + V.sst(230, 1500, y) * (18 + 120 * V.fbm(x / 420 + 1.3, y / 700 + 4, 5, 2))
    zc = float(hz(np.float64(-1.0), np.float64(52.0))); R = bpy.data.objects.new('ch', None); bl.S.collection.objects.link(R)
    for o in new:
        if o.parent is None: o.parent = R
    R.location = (-1.0, 52, zc + .35); R.rotation_euler = (0, 0, math.radians(24)); R.scale = (1.12,) * 3
    def hz2(X, Y):
        pc = .4 + 1.5 * np.sin(Y / 8.0) + .02 * Y; Z = hz(X, Y); f = 1 - V.sst(45, 50, Y); p = np.abs(X - pc); Z = Z - .22 * np.exp(-(p / .62) ** 4) * f + .08 * np.exp(-((p - .95) / .28) ** 2) * f + .16 * (V.fbm(X / 1.7, Y / 2.6, 3, 5) - .5) * V.sst(.6, 1.6, p)
        for k in range(105): yy = 2 + k * .43; xx = .4 + 1.5 * math.sin(yy / 8) + .02 * yy + (.15 if k % 2 else -.15); Z -= .12 * np.exp(-((X - xx) / .10) ** 4 - ((Y - yy) / .18) ** 4)
        return Z
    terrain(m, hz2, -22, 22, -5, 50, 1000, 1200); terrain(m, hz, -60, -21.9, -5, 80, 300, 500); terrain(m, hz, 21.9, 60, -5, 80, 300, 500); terrain(m, hz, -22, 22, 49.9, 80, 300, 250); terrain(m, hz, -200, 200, 79.5, 400, 400, 400); terrain(m, hz, -1500, 1500, 398, 3000, 600, 500); T = trees(m, 6, 11.0, .95, 90); HT = [V.fir(150 + k, m.green, m.snow, m.trunk, 11.0, .9) for k in range(3)]; [setattr(o, 'location', (0, -9000, 0)) for o in HT]
    px = lambda y: .4 + 1.5 * np.sin(y / 8.0) + .02 * y
    for sd in (-1, 1):
        P_ = [(float(px(v)) + sd * (2.2 + .16 * (v - 6)), v) for v in np.arange(10.5, 40, 1.7)]; P_ = [(a, b, float(hz(np.float64(a), np.float64(b)))) for a, b in P_]
        for i, (a, b, c) in enumerate(P_):
            bl.cyl('p', (a, b, c - .3), (a + g.normal(0, .04), b, c + 1.05), .06, m.plank, 8); bl.box('ps', (.19, .19, .15), (a, b, c + 1.12), m.snow, None, .06)
            if i: q = P_[i - 1]; [bl.cyl('r', (q[0], q[1], q[2] + h_), (a, b, c + h_), .042, m.plank, 8) for h_ in (.40, .80)]; bl.cyl('rs', (q[0], q[1], q[2] + .86), (a, b, c + .86), .052, m.snow, 8)
    for x, y, s in ((-13.5, 44, .95), (-16.5, 50, 1.25), (-19, 41, .8), (14.5, 47, 1.05), (17.5, 54, 1.3), (21, 45, .85), (-11, 33, .35), (10.5, 31, .28), (-9.8, 19, .5), (9.2, 17, .42)): V.inst(HT[int(y) % 3], (x, y, float(hz(np.float64(x), np.float64(y))) - .2), s, g.uniform(0, 6.28))
    N_ = 9000; y = 230 + 1500 * g.random(N_) ** 1.4; x = g.uniform(-1, 1, N_) * (60 + .42 * y); k = V.fbm(x / 120 + 4, y / 120, 3, 7) > .47
    for a, b, c in zip(x[k], y[k], hz(x[k], y[k])): V.inst(T[g.integers(6)], (a, b, c - .3), g.uniform(.8, 1.8), g.uniform(0, 6.28))
    def lamps():
        for x in (-.85, .85, -4.9, 4.9): l = bpy.data.lights.new('l', 'POINT'); l.energy = 50; l.color = (1, .5, .16); l.shadow_soft_size = .3; o = bpy.data.objects.new('l', l); bl.S.collection.objects.link(o); o.location = R.matrix_basis @ __import__('mathutils').Vector((x, -4.3 if abs(x) < 2 else -3.1, 1.6))
    passes('church', lambda: (bl.bg(.10, .18, .40, .30), bl.sun((-.4, -.5, .8), .22, (.55, .72, 1), 20), lamps()), lambda: (bl.bg(.50, .44, .62, .20), bl.sun((-.55, .80, .16), .55, (1, .52, .34), 16)))
def panoA(spp, res): V.scene(spp, res); go('panoA')
def panoB(spp, res): V.scene(spp, res); go('panoB')
if __name__ == '__main__': a = sys.argv; globals()[a[1]](int(a[2]) if len(a) > 2 else 64, int(a[3]) if len(a) > 3 else 100)

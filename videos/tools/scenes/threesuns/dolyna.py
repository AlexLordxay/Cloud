# Зимовий ранок під Говерлою (Blender/Cycles; рельєф справжній). З videos/tools:
#   python3 scenes/threesuns/dolyna.py <spp> <res%> [sky|sun]  -> work/threesuns/dol_{sky,sun}.exr  (світло неба й Сонця окремо, білі)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'quadrantids'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, ridge as R, tcam as T
sst, fbm = V.sst, V.fbm; K = os.path.join(HERE, '..', '..', 'work', 'threesuns')
def hz(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); return R.hz(x, y) + .9 * np.exp(-((x - T.HX) / 7) ** 2 - ((y - T.HY) / 7) ** 2)
def px(y): return .6 + 2.2 * np.sin(y / 10.0 + .2) + .055 * y
def near(X, Y):
    Z0 = Z = hz(X, Y); dr = np.sin((X * .55 + Y * .83) * 1.15 + 3.0 * fbm(X / 6, Y / 6, 3, 12)); Z = Z + .07 * dr * sst(2, 8, Y + np.abs(X)) + .16 * (fbm(X / 1.9, Y / 2.7, 4, 5) - .5) + .030 * (fbm(X / .35, Y / .6, 3, 15) - .5)
    p = np.abs(X - px(Y)); Z -= .24 * np.exp(-(p / .50) ** 4); Z += .08 * np.exp(-((p - .80) / .25) ** 2)
    for k in range(76): yy = .8 + k * .45; xx = float(px(yy)) + (.14 if k % 2 else -.14); Z -= .12 * np.exp(-((X - xx) / .10) ** 4 - ((Y - yy) / .18) ** 4)
    return Z0 + (Z - Z0) * sst(39.5, 33, Y) * sst(17.5, 13.5, np.abs(X - 2))
def scene(spp, res):
    bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 20; S.cycles.sample_clamp_indirect = 3.0; r = S.render; r.resolution_x, r.resolution_y = T.PL[3], T.PL[4]; S.camera.data.clip_end = 1e5; m = V.mats(); V.height = hz; g = np.random.default_rng(17)
    m.green.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.085, .115, .110, 1)      # глиця в інеї
    for x0, x1, y0, y1, nx, ny, f in ((-16, 20, -3, 40, 1500, 1800, near), (-130, 130, 39.8, 330, 800, 900, hz), (-130, -15.9, -3, 40.2, 300, 200, hz), (19.9, 130, -3, 40.2, 300, 200, hz)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    src = open(R.__file__).read(); a = src.index("    ys = 325 + 25500"); b = src.index("    V.height = hz; V.house"); code = src[a:b].replace('(240 + .52 * Y)', '(240 + 1.15 * Y)').replace('1200', '2000'); exec('if 1:\n' + code, {**vars(R), 'm': m, 'hz': R.hz}); far = bpy.data.materials['far']; out = next(n for n in far.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'); far.node_tree.links.new(far.node_tree.nodes['Principled BSDF'].outputs[0], out.inputs[0])      # імлу додаємо при складанні
    V.house(m, T.HX, T.HY, .35, .95, (0, 0, 0), 3); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; [setattr(q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 0) for q in bpy.data.materials if q.node_tree and q.name.startswith('win')]
    HT = [V.fir(210 + k, m.green, m.snow, m.trunk, 11.0, (.97, .92, .97)[k], 1.1) for k in range(3)]; TT = [V.spruce(220 + k, m.green, m.snow, m.trunk, 11.0, .97) for k in range(5)]; [setattr(q, 'location', (0, -9000, 0)) for q in HT + TT]
    for i, (x, y, s) in enumerate(((-9.4, 15.5, 1.05), (-12.4, 21, 1.35), (-8.2, 26, .74), (-15.5, 30, 1.3), (18.8, 13.5, 1.2), (22.5, 18.5, 1.45), (17.2, 23, .8), (26, 27, 1.3), (-5.4, 34, .50), (13.2, 33, .55), (-6.8, 12.0, .16), (8.4, 9.5, .15), (10.8, 38, .72), (-9.5, 41, .8))): V.inst(HT[i % 3], (x, y, float(hz(x, y)) - .12), s, g.uniform(0, 6.28))
    n = 0
    while n < 3600:
        y = 46 + 640 * g.random() ** 1.2; x = g.uniform(-.8, 1.2) * (28 + .85 * y); z = float(hz(x, y)); yw = math.degrees(math.atan2(x, y))
        if fbm(np.float64(x / 34 + 3), np.float64(y / 40), 3, 9) < .46 or z < R.FOG - 90 or (y < 340 and abs(yw - T.YS) < 9): n += .2; continue
        V.inst(TT[g.integers(5)], (x, y, z - .3), g.uniform(.6, 1.5), g.uniform(0, 6.28)); n += 1
    P = [(-3.4 - .10 * v, v) for v in np.arange(5.5, 26, 1.7)]; P = [(a, b, float(hz(a, b))) for a, b in P]
    for i, (a, b, c) in enumerate(P):
        bl.cyl('p', (a, b, c - .3), (a + g.normal(0, .05), b, c + 1.0), .06, m.plank, 8); bl.box('ps', (.2, .2, .16), (a, b, c + 1.07), m.snow, None, .06)
        if i: q = P[i - 1]; [bl.cyl('r', (q[0], q[1], q[2] + h_), (a, b, c + h_), .042, m.plank, 8) for h_ in (.36, .76)]; bl.cyl('rs', (q[0], q[1], q[2] + .82), (a, b, c + .82), .055, m.snow, 8)
if __name__ == '__main__':
    os.makedirs(K, exist_ok=True); scene(int(sys.argv[1]), int(sys.argv[2])); R.passes(); bl.setcam((0, 0, float(hz(0, 0)) + T.CZ), tuple(T.d(T.PL[0], T.PL[1])), (0, 0, 1), T.PL[2])
    for n in sys.argv[3:] or ('sun', 'sky'):
        s = None
        if n == 'sky': bl.bg(1, 1, 1, 1.0)
        else: bl.bg(0, 0, 0, 0.0); s = bl.sun(tuple(T.d(T.YS, T.EL)), math.pi, (1, 1, 1), .6)
        R.shot(os.path.join(K, f'dol_{n}.exr')); s and bpy.data.objects.remove(s); print('OK', n, flush=True)

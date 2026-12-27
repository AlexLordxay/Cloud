# Умовне засніжене місто на пагорбах (вид на південь): щільна забудова, дахи в снігу, церква, ліс на обрії. Не точна копія Чернівців.
import math, numpy as np, bpy, bl, village as V
from mathutils import Vector
ALT, FOV = 15.0, 72.0; CAM = ((0, 0, 34.0), (0, math.cos(math.radians(ALT)), math.sin(math.radians(ALT))), (0, 0, 1), FOV)
COL = [(.60, .44, .22), (.55, .40, .32), (.52, .50, .44), (.44, .49, .42), (.58, .36, .26), (.50, .47, .52), (.62, .56, .42), (.38, .42, .47)]
def ground(x, y): y = np.asarray(y, float); return 8 * np.exp(-((y - 150) / 90) ** 2) * (.6 + .4 * np.sin(x / 47.0)) - 10 * V.sst(260, 520, y) + 95 * V.sst(1300, 3300, y) * (.55 + .45 * np.sin(x / 830.0 + 1.3) * np.sin(x / 390.0)) + 6 * (V.fbm(x / 160.0, y / 160.0, 4, 2) - .5)
def block(k, g, M):
    """один будинок: корпус, карниз, вікна з рамами, засніжений дах, комини — злиті в один об'єкт"""
    w, d, fl = g.uniform(9, 19), g.uniform(9, 12), int(g.integers(2, 4)); h = 1.1 + fl * 3.5; P = []; wall, trim, glass, snow, stone, frame = M; wm = wall[k % len(wall)]; B = lambda s, c, m, b=0.0: P.append(bl.box('b', s, c, m, None, b)); B((w, d, h), (0, 0, h / 2), wm); B((w + .5, d + .5, .45), (0, 0, h - .1), trim); B((w + .75, d + .75, .16), (0, 0, h + .2), snow); B((w + .16, d + .16, .28), (0, 0, 4.4), trim); B((w + .2, d + .2, .9), (0, 0, .4), stone)
    n = max(3, int(w / 2.7))
    for f in range(fl):
        for sd, L, ax in ((-1, w, 0), (1, w, 0), (-1, d, 1), (1, d, 1)):
            m = n if ax == 0 else max(2, int(d / 3.0))
            for i in range(m):
                u = (i + .5) / m * L - L / 2; z = 2.5 + f * 3.5; o = (d if ax == 0 else w) / 2; c = lambda e, dz=0, du=0: ((u + du, sd * (o + e), z + dz) if ax == 0 else (sd * (o + e), u + du, z + dz)); s = lambda a, t, b: (a, t, b) if ax == 0 else (t, a, b); B(s(1.05, .05, 1.8), c(.02), glass); B(s(1.45, .14, .16), c(.05, 1.02), trim); B(s(1.45, .24, .12), c(.08, -1.0), snow); B(s(.07, .10, 1.8), c(.05), frame); B(s(1.05, .10, .07), c(.05, .35), frame)
                for e in (-.56, .56): B(s(.12, .12, 1.95), c(.05, 0, e), trim)
    rz = g.uniform(3.2, 5.2); r = V.hipped(w / 2 + .5, d / 2 + .5, h + .3, h + .3 + rz, w / 2 - g.uniform(2, 4), snow, .22, .10); P.append(r)
    for _ in range(int(g.integers(1, 4))): x = g.uniform(-w / 3, w / 3); yy = g.uniform(-1.6, 1.6); B((.7, .7, 2.2), (x, yy, h + rz + .2), stone); B((.86, .86, .24), (x, yy, h + rz + 1.4), snow, .08)
    if g.random() < .6:
        for x in np.linspace(-w / 3.4, w / 3.4, int(g.integers(1, 4))): B((1.3, 1.8, 1.5), (x, -d / 2 + 1.5, h + 1.5), wm); B((.8, .08, .9), (x, -d / 2 + .57, h + 1.5), glass); B((1.6, 2.0, .3), (x, -d / 2 + 1.45, h + 2.35), snow, .1)
    with bpy.context.temp_override(active_object=P[0], selected_editable_objects=P, selected_objects=P):
        for o in P:
            for md in list(o.modifiers): bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply({'object': o}, modifier=md.name) if 0 else None
    return P
def build():
    S = bl.S; g = np.random.default_rng(8); m = V.mats(); wall = []
    for i, c in enumerate(COL):
        a = bl.mat('w%d' % i, c, .9); b = a.node_tree.nodes['Principled BSDF']; tc = bl.node(a, 'ShaderNodeTexCoord'); nz = bl.node(a, 'ShaderNodeTexNoise', Scale=.6, Detail=9.0, Roughness=.7); bl.link(a, tc.outputs['Object'], nz.inputs['Vector']); mr = bl.node(a, 'ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .62; mr.inputs[4].default_value = 1.12; bl.link(a, nz.outputs[0], mr.inputs[0]); sc = bl.node(a, 'ShaderNodeVectorMath', operation='SCALE'); sc.inputs[0].default_value = c; bl.link(a, mr.outputs[0], sc.inputs['Scale']); bl.link(a, sc.outputs[0], b.inputs['Base Color']); wall.append(a)
    M = (wall, bl.mat('tr', (.60, .56, .48), .8), bl.mat('gl', (.02, .028, .04), .06), m.snow, m.stone, bl.mat('fr', (.55, .53, .48), .6)); T = []
    for k in range(9):      # типи будинків: колекції, далі — екземпляри
        co = bpy.data.collections.new('t%d' % k); P = block(k, g, M)
        for o in P:
            for c in list(o.users_collection): c.objects.unlink(o)
            co.objects.link(o)
        T.append(co)
    def put(co, x, y, r, s=1.0): e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = co; S.collection.objects.link(e); e.location = (x, y, float(ground(x, y)) - .4); e.rotation_euler = (0, 0, r); e.scale = (s,) * 3
    n = 0; pts = [(-13, 118)]      # місце церкви
    for y0 in np.arange(46, 470, 19.0):
        x = -(22 + .52 * y0) + g.uniform(0, 9); rr = .10 * math.sin(y0 / 60)
        while x < 24 + .52 * y0:
            if min(math.hypot(x - a, y0 - b) for a, b in pts) > 17 and g.random() < .93: put(T[g.integers(9)], x, y0 + g.uniform(-3, 3), rr + g.normal(0, .05) + (math.pi / 2 if g.random() < .16 else 0), g.uniform(.88, 1.12)); n += 1
            x += g.uniform(15, 21)
    # церква: восьмерик, три бані, хрести
    zx, X0, Y0 = float(ground(*pts[0])), *pts[0]; wh = bl.mat('wh', (.66, .62, .54), .85); gd = bl.mat('gold', (.80, .52, .16), .24, 1.0); dm = bl.mat('dome', (.10, .22, .20), .38, .6)
    bl.box('c1', (13, 20, 13), (X0, Y0 + 4, zx + 6), wh, None, .1); bl.box('c2', (14, 21, .5), (X0, Y0 + 4, zx + 12.7), M[1]); r = V.hipped(7.2, 10.7, zx + 13, zx + 16.5, 1.0, m.snow, .2, .08); r.location = (X0, Y0 + 4, 0)
    for dx, dy, R, H_, zz in ((0, 4, 3.6, 8.0, 15.0), (0, -7.5, 2.5, 13.0, 11.0), (-4.6, 10, 1.6, 4.5, 14.6), (4.6, 10, 1.6, 4.5, 14.6)):
        c = (X0 + dx, Y0 + dy); z = zx + zz; bl.lathe('dr', [(0, 0), (R, 0), (R, H_), (R * 1.12, H_ + .15), (R * 1.12, H_ + .5), (0, H_ + .5)], 24, wh).location = (*c, z); [bl.box('dw', (.55 * R / 2.4, .3, H_ * .5), (c[0] + math.sin(a) * R * .985, c[1] - math.cos(a) * R * .985, z + H_ * .52), M[2]).__setattr__('rotation_euler', (0, 0, a)) for a in np.arange(8) * math.pi / 4]
        q = [(0, 0), (R * 1.02, 0), (R * 1.20, R * .45), (R * 1.16, R * .85), (R * .85, R * 1.35), (R * .42, R * 1.75), (R * .16, R * 2.1), (R * .13, R * 2.5), (0, R * 2.5)]; bl.lathe('dm', q, 40, dm).location = (*c, z + H_ + .5); sn = [(R * .02, R * 2.12), (R * .20, R * 2.10), (R * .47, R * 1.76), (R * .80, R * 1.46), (R * .55, R * 1.72), (0, R * 2.14)]; bl.lathe('ds', sn, 40, m.snow).location = (*c, z + H_ + .52); bl.lathe('b', [(0, 0), (.22 * R / 2, .1), (.3 * R / 2, .35), (.2 * R / 2, .6), (0, .7)], 16, gd).location = (*c, z + H_ + .4 + R * 2.5)
        zc = z + H_ + .9 + R * 2.5; k = R / 2.4; bl.box('x1', (.13 * k, .13 * k, 2.5 * k), (*c, zc + 1.2 * k), gd); bl.box('x2', (1.3 * k, .13 * k, .14 * k), (*c, zc + 1.55 * k), gd); bl.box('x3', (.7 * k, .13 * k, .12 * k), (*c, zc + 2.0 * k), gd)
    # рельєф і ліс
    for x0, x1, y0, y1, nx, ny, p in ((-330, 330, 4, 560, 500, 420, 1), (-2600, 2600, 555, 3600, 520, 460, 1.5)): X, Y = np.meshgrid(np.linspace(x0, x1, nx), y0 + (y1 - y0) * np.linspace(0, 1, ny) ** p, indexing='ij'); bl.mesh('ter', np.stack([X, Y, ground(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    F_ = [V.spruce(20 + k, m.green, m.snow, m.trunk, 10.0, .95) for k in range(3)] + [V.fir(90, m.green, m.snow, m.trunk, 10.0, .9)]; [setattr(o, 'location', (0, -900, 0)) for o in F_]
    N = 9000; y = 560 + 2700 * g.random(N) ** 1.25; x = g.uniform(-1, 1, N) * (60 + .46 * y); k = V.fbm(x / 170 + 4, y / 170, 3, 7) > .47; [V.inst(F_[int(g.integers(3))], (a, b, c - .5), g.uniform(1.1, 2.4), g.uniform(0, 6.28)) for a, b, c in zip(x[k], y[k], ground(x[k], y[k]))]
    for i in range(170): yy = g.uniform(34, 460); xx = g.uniform(-1, 1) * (20 + .5 * yy); V.inst(F_[3], (xx, yy + 9, float(ground(xx, yy + 9)) - .3), g.uniform(.45, .95), g.uniform(0, 6.28))

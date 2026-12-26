# «Небо новорічної ночі»: карпатське село опівночі (Blender/Cycles). Місцеві осі: +y — уперед (азимут A0), +x — праворуч, z — угору, метри.
#   python3 scenes/newyear2027/village.py out.exr [t] [spp] [res%]   (з videos/tools)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'events2026', 'd3'))
import bpy, bl
from mathutils import Vector, Matrix
from nycam import cam_vil
TAU = 2 * math.pi
def vnoise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - xi, y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    def h(a, b): v = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453; return v - np.floor(v)
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy
def fbm(x, y, o=5, seed=0): return sum(vnoise(x * 2 ** k, y * 2 ** k, seed + k) * .5 ** k for k in range(o)) / 2
def path_x(y): return 1.5 + 5.5 * np.sin(y / 23.0) + 2.0 * np.sin(y / 9.0 + 1)
def sst(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = y
    z = -8.5 * sst(2, 62, r) + 3.0 * (fbm(x / 38 + 9, y / 38, 4) - .5) + .35 * (fbm(x / 3.1, y / 3.1, 3, 5) - .5)            # схил до долини
    z += 30 * sst(130, 330, r + .25 * np.abs(x)) + 15 * sst(18, 120, np.abs(x - 2) + .0 * y) * sst(20, 110, r)
    z += sst(250, 1000, r) * (30 + 95 * fbm(x / 420 + 3, y / 700 + 1, 5, 2)) + sst(1000, 2600, r) * (30 + 330 * fbm(x / 900 + 7, y / 1500, 6, 8))
    p = np.abs(x - path_x(y)); z -= .32 * np.exp(-(p / .85) ** 4) * sst(150, 110, y); z += .10 * np.exp(-((p - 1.25) / .35) ** 2) * sst(150, 110, y)
    return z
def snow_mat():
    m = bl.mat('snow', (.82, .87, .95), .55); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = 0; b.inputs['Specular IOR Level'].default_value = .35
    tc = bl.node(m, 'ShaderNodeTexCoord'); n1 = bl.node(m, 'ShaderNodeTexNoise', Scale=.9, Detail=8.0); n2 = bl.node(m, 'ShaderNodeTexNoise', Scale=26.0, Detail=3.0); bl.link(m, tc.outputs['Object'], n1.inputs['Vector']); bl.link(m, tc.outputs['Object'], n2.inputs['Vector'])
    p1 = bl.node(m, 'ShaderNodeBump', Strength=.55, Distance=.35); p2 = bl.node(m, 'ShaderNodeBump', Strength=.35, Distance=.03); bl.link(m, n1.outputs[0], p1.inputs['Height']); bl.link(m, n2.outputs[0], p2.inputs['Height']); bl.link(m, p1.outputs[0], p2.inputs['Normal']); bl.link(m, p2.outputs[0], b.inputs['Normal']); return m
def emis(name, col, k):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.02, .02, .02, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = k; return m
def spruce(seed, mg, ms, mt, h=10.0, snow=.62):
    """ялина: стовбур, кільця пониклих гілок із хвойними лапами, шапки снігу"""
    g = np.random.default_rng(seed); V, F, M = [], [], []
    def tri(a, b, c, m): i = len(V); V.extend((a, b, c)); F.append((i, i + 1, i + 2)); M.append(m)
    nw = 40; z0 = .7
    for w in range(nw):
        q = w / (nw - 1); z = z0 + (h - z0 - .25) * q ** .92; R = (h * .275) * (1 - q) ** .82 + .10; nb = int(13 - 6 * q); of = g.uniform(0, TAU)
        for k in range(nb):
            a = of + TAU * k / nb + g.normal(0, .22); z = z0 + (h - z0 - .25) * min(1, max(0, q + g.uniform(-.6, .6) / nw)) ** .92; L = R * g.uniform(.62, 1.18); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); dr = g.uniform(.26, .66) * (1 - .55 * q); n = max(5, int(L * 7.5))
            def P(u): return d * L * u + np.array([0, 0, z - dr * L * u + .30 * dr * L * u ** 3])
            sn = g.random() < snow + .2 * q; wd0 = .30 * L + .10
            for i in range(n):
                u = (i + .4) / n; p = P(u); wd = wd0 * (1 - u) ** .55 * (.35 + 1.3 * min(u, .5)) + .05; fw = d * wd * .75
                for sd in (-1, 1):
                    e = p + s * sd * wd * g.uniform(.8, 1.15) + fw + np.array([0, 0, -.16 * wd - g.uniform(0, .07)]); t = d * .055 * (1 + L * .25); tri(p - t, p + t, e, 0); m_ = p * .5 + e * .5; tri(m_ - t, m_ + t, m_ + np.array([0, 0, -g.uniform(.08, .20)]) + fw * .3, 0)
                    if sn and u > .12: up = np.array([0, 0, .035 + .02 * L]); t2 = t * 2.6; e2 = p + (e - p) * .95; tri(p - t2 + up, p + t2 + up, e2 + up * .7, 1); tri(p + t2 + up, P(min(1, u + 1.0 / n)) + up, e2 + up * .7, 1)
    for k in range(7): a0, a1 = TAU * k / 7, TAU * (k + 1) / 7; r = .018 * h; i = len(V); V.extend(((r * math.cos(a0), r * math.sin(a0), -.6), (r * math.cos(a1), r * math.sin(a1), -.6), (0, 0, h))); F.append((i, i + 1, i + 2)); M.append(2)
    me_o = bl.mesh('spr', V, F, None, False, mg); me_o.data.materials.append(ms); me_o.data.materials.append(mt); me_o.data.polygons.foreach_set('material_index', np.array(M, np.int32)); return me_o
def fir(seed, mg, ms, mt, h=10.0, snow=.8, dens=1.0):
    """ялина зблизька: гілка -> бічні пагони -> хвоїнки; сніг лежить нерівними подушками (numpy, ~0,3 млн трикутників)"""
    g = np.random.default_rng(seed); T, M = [], []; nw = int(38 * dens); z0 = .55
    def add(a, b, c, m): T.append(np.stack([a, b, c], 1)); M.append(np.full(len(a), m, np.int32))
    for w in range(nw):
        q = w / (nw - 1); R = (h * .27) * (1 - q) ** .84 + .12; nb = int(14 - 6 * q); of = g.uniform(0, TAU)
        for k in range(nb):
            a = of + TAU * k / nb + g.normal(0, .2); z = z0 + (h - z0 - .3) * min(1, max(0, q + g.uniform(-.6, .6) / nw)) ** .92; L = R * g.uniform(.66, 1.16); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); dr = g.uniform(.28, .62) * (1 - .6 * q); up = np.array([0, 0, 1.0])
            P = lambda u: d * (L * u)[:, None] + up * (z - dr * L * u + .42 * dr * L * u ** 3)[:, None]
            n = max(8, int(L * 15)); u = np.repeat((np.arange(n) + g.random(n) * .7) / n, 2); sd = np.tile([-1.0, 1.0], n); wd = ((.34 * L + .08) * (1 - u) ** .7 * np.minimum(1, .35 + 2.2 * u) + .06) * g.uniform(.75, 1.15, 2 * n); A = P(u); D = d * .62 + s * sd[:, None] - up * (.22 + .30 * g.random((2 * n, 1))); D /= np.linalg.norm(D, axis=1, keepdims=True); E_ = A + D * wd[:, None]
            m = 9; v = np.repeat(np.linspace(.08, 1, m)[None], 2 * n, 0).ravel(); A2 = np.repeat(A, m, 0); D2 = np.repeat(D, m, 0); B = A2 + D2 * (np.repeat(wd, m) * v)[:, None]; ln = .062 + .012 * L
            sx = np.cross(D2, up); sx /= np.linalg.norm(sx, axis=1, keepdims=True); t_ = D2 * .011
            for sg in (-1, 1): N_ = B + sx * (sg * ln * g.uniform(.75, 1.2, len(B)))[:, None] + D2 * ln * .75 - up * (ln * g.uniform(-.15, .55, len(B)))[:, None]; add(B - t_, B + t_, N_, 0)
            w2 = np.cross(D, up); w2 /= np.linalg.norm(w2, axis=1, keepdims=True); add(A - w2 * .006, A + w2 * .006, E_, 2)
            if g.random() < snow + .15:       # сніг: подушка вздовж гілки та мазки на пагонах
                c = g.random(2 * n) < snow; hh = up * (.030 + .016 * L); W2 = (.030 + .10 * wd * g.uniform(.6, 1.4, 2 * n))[:, None]; a_, e_, w_ = A[c] + hh, A[c] + D[c] * (wd[c] * g.uniform(.55, .95, c.sum()))[:, None] + hh * .8, (w2 * W2)[c]; mid = a_ * .45 + e_ * .55 + hh * .45; add(a_ - w_ * .7, a_ + w_ * .7, mid + w_, 1); add(a_ - w_ * .7, mid + w_, mid - w_, 1); add(mid - w_, mid + w_, e_, 1)
                uu = np.linspace(.12, .97, max(5, int(L * 7))); C = P(uu) + hh * 1.35; ww = s * ((.05 + .05 * L) * (1 - uu) ** .5 * g.uniform(.7, 1.3, len(uu)) + .015)[:, None]; add(C[:-1] - ww[:-1], C[:-1] + ww[:-1], C[1:] + ww[1:], 1); add(C[:-1] - ww[:-1], C[1:] + ww[1:], C[1:] - ww[1:], 1)
    for k in range(9): a0, a1 = TAU * k / 9, TAU * (k + 1) / 9; r = .017 * h; add(np.array([[r * math.cos(a0), r * math.sin(a0), -.6]]), np.array([[r * math.cos(a1), r * math.sin(a1), -.6]]), np.array([[0, 0, h]]), 2)
    V = np.concatenate(T).reshape(-1, 3); o = bl.mesh('fir', V, np.arange(len(V)).reshape(-1, 3), None, False, mg); o.data.materials.append(ms); o.data.materials.append(mt); o.data.polygons.foreach_set('material_index', np.concatenate(M)); return o
def inst(src, loc, s, rot):
    o = bpy.data.objects.new('i', src.data); bl.S.collection.objects.link(o); o.location = loc; o.scale = (s, s, s * 1.0); o.rotation_euler = (0, 0, rot); return o
class Mats: pass
def mats():
    m = Mats(); m.snow = snow_mat(); m.win = emis('win', (1, .50, .15), 5.0); m.win2 = emis('win2', (1, .62, .28), 3.0)
    def tex(name, col, rough, scale, dirz, dist, bump):
        a = bl.mat(name, col, rough); wv = bl.node(a, 'ShaderNodeTexWave', Scale=scale, Distortion=dist, Detail=3.0); wv.bands_direction = dirz; bl.link(a, bl.node(a, 'ShaderNodeTexCoord').outputs['Object'], wv.inputs[0]); bp = bl.node(a, 'ShaderNodeBump', Strength=1.0, Distance=bump); bl.link(a, wv.outputs[1], bp.inputs['Height']); b = a.node_tree.nodes['Principled BSDF']; bl.link(a, bp.outputs[0], b.inputs['Normal'])
        mx = bl.node(a, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = .75; mx.inputs[6].default_value = (*col, 1); bl.link(a, wv.outputs[0], mx.inputs[7]); bl.link(a, mx.outputs[2], b.inputs['Base Color']); return a
    m.log = tex('log', (.20, .105, .052), .75, 1.35, 'Z', .5, .10); m.shin = tex('shin', (.075, .05, .038), .85, 2.4, 'Z', 1.5, .05); m.plank = tex('plank', (.15, .085, .045), .8, 2.6, 'X', .6, .03); m.stone = bl.mat('stone', (.22, .20, .19), .9); m.frame = bl.mat('frame', (.55, .50, .42), .6)
    m.green = bl.mat('needle', (.020, .048, .026), .8); m.trunk = bl.mat('trunk', (.05, .032, .022), .9); return m
def hipped(w, d, z0, z1, rx, m, bev=0.0, puff=0.0):
    V = [(-w, -d, z0), (w, -d, z0), (w, d, z0), (-w, d, z0), (-rx, 0, z1), (rx, 0, z1), (-w, -d, z0 - .12 - puff), (w, -d, z0 - .12 - puff), (w, d, z0 - .12 - puff), (-w, d, z0 - .12 - puff)]
    me = bpy.data.meshes.new('roof'); me.from_pydata(V, [], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (6, 7, 1, 0), (7, 8, 2, 1), (8, 9, 3, 2), (9, 6, 0, 3), (9, 8, 7, 6)]); o = bpy.data.objects.new('roof', me); bl.S.collection.objects.link(o); me.materials.append(m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 5; s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = s.render_levels = 4; tx = bpy.data.textures.new('c', 'CLOUDS'); tx.noise_scale = 1.1; dm = o.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = .22; dm.mid_level = .4
        for p in me.polygons: p.use_smooth = True
    return o
def house(m, x, y, rot, s=1.0, lit=(1, 1, 1), seed=0):
    root = bpy.data.objects.new('h', None); bl.S.collection.objects.link(root); z = float(height(x, y)); root.location = (x, y, z + .15); root.rotation_euler = (0, 0, rot); root.scale = (s, s, s); g = np.random.default_rng(seed)
    def P(o): o.parent = root; return o
    P(bl.box('base', (8.4, 5.4, 1.6), (0, 0, -.5), m.stone)); P(bl.box('w', (8.0, 5.0, 2.7), (0, 0, 1.6), m.log))
    for k in range(9):                                       # вінці зрубу з випусками на кутах
        zz = .42 + k * .30
        for sy in (-1, 1): P(bl.cyl('lg', (-4.35, sy * 2.5, zz), (4.35, sy * 2.5, zz), .165, m.log, 10))
        for sx in (-1, 1): P(bl.cyl('lg', (sx * 4.0, -2.85, zz + .15), (sx * 4.0, 2.85, zz + .15), .165, m.log, 10))
    P(hipped(5.1, 3.6, 2.95, 6.1, 1.9, m.shin)); P(hipped(5.02, 3.52, 3.22, 6.42, 1.95, m.snow, .20, .05))
    def window(xx, yy, w, h, face, on):
        a = (w, .06, h) if face == 'y' else (.06, w, h); q = np.array([0, -1, 0]) if face == 'y' else np.array([np.sign(xx), 0, 0]); c = np.array([xx, yy, 1.75])
        P(bl.box('g', a, c + q * .20, (m.win if on == 1 else m.win2) if on else m.stone))
        for u, ww, hh in ((-w / 2, .10, h + .2), (w / 2, .10, h + .2), (0, .045, h)): P(bl.box('f', (ww, .12, hh) if face == 'y' else (.12, ww, hh), c + q * .23 + (np.array([u, 0, 0]) if face == 'y' else np.array([0, u, 0])), m.frame))
        for v, tt in ((-h / 2, .12), (h / 2, .12), (h * .16, .045)): P(bl.box('f', (w + .2, .13, tt) if face == 'y' else (.13, w + .2, tt), c + q * .23 + np.array([0, 0, v]), m.frame))
        P(bl.box('sn', (w + .3, .22, .09) if face == 'y' else (.22, w + .3, .09), c + q * .30 + np.array([0, 0, -h / 2 + .10]), m.snow, None, .04))
    window(-2.5, -2.5, 1.0, 1.15, 'y', lit[0]); window(2.4, -2.5, 1.0, 1.15, 'y', lit[1])
    for sx in (-1, 1): window(sx * 4.0, -.6, .95, 1.1, 'x', lit[2])
    P(bl.box('door', (1.0, .1, 2.0), (0, -2.72, 1.3), m.plank)); P(bl.box('df', (1.2, .08, .14), (0, -2.76, 2.36), m.frame))
    for sx in (-1.1, 1.1): P(bl.cyl('po', (sx, -4.0, .1), (sx, -4.0, 2.6), .08, m.plank, 10))      # ґанок
    pr = hipped(1.6, 1.0, 2.55, 3.35, .6, m.shin); pr.location = (0, -3.4, 0); P(pr); pr = hipped(1.56, .96, 2.72, 3.55, .62, m.snow, .12, .03); pr.location = (0, -3.4, 0); P(pr); P(bl.box('step', (2.4, 1.6, .3), (0, -3.5, .1), m.snow, None, .1))
    P(bl.box('ch', (.62, .62, 1.7), (1.3, .5, 6.1), m.stone)); P(bl.box('chs', (.78, .78, .24), (1.3, .5, 7.02), m.snow, None, .1))
    l = bpy.data.lights.new('l', 'POINT'); l.energy = 130 * s; l.color = (1, .52, .18); l.shadow_soft_size = .15; o = bpy.data.objects.new('l', l); bl.S.collection.objects.link(o); o.location = (0, -3.5, 2.3); P(o)      # ліхтар над ґанком
    for wx in (-2.5, 2.4):
        l = bpy.data.lights.new('wl', 'AREA'); l.energy = 60 * s; l.color = (1, .50, .16); l.size = 1.0; o = bpy.data.objects.new('wl', l); bl.S.collection.objects.link(o); o.location = (wx, -2.95, 1.75); o.rotation_euler = (math.radians(62), 0, 0); P(o)
    P(bl.box('lamp', (.14, .14, .2), (0, -3.5, 2.42), m.win)); return root
HOUSES = [(-9.5, 47, .30, 1.0, (1, 1, 2)), (11.5, 60, -.42, 1.05, (1, 0, 1)), (-21, 76, .55, 1.0, (2, 1, 1)), (3.0, 92, .10, 1.0, (1, 2, 1)), (24, 95, -.5, 1.1, (0, 1, 1)), (-10, 118, .2, 1.0, (1, 1, 1)), (15, 128, -.2, 1.0, (2, 1, 0)), (-31, 124, .6, 1.0, (1, 0, 1)), (37, 140, -.6, 1.1, (1, 1, 1)), (-3, 155, 0, 1.0, (1, 1, 2)), (-22, 168, .3, 1.0, (0, 1, 1)), (25, 175, -.3, 1.0, (1, 1, 1)), (8, 200, .1, 1.0, (1, 1, 1)), (-38, 195, .5, 1.0, (1, 1, 1))]
XT = (1.2, 41.0)                          # новорічна ялинка
def scene(spp=48, res=100):
    bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 4; m = mats(); g = np.random.default_rng(5); S.cycles.sample_clamp_indirect = 3.0
    for (x0, x1, y0, y1, nx, ny) in ((-34, 34, -8, 62, 850, 875), (-110, 110, 61.8, 330, 640, 760), (-1400, 1400, 328, 3000, 700, 620)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), y0 + (y1 - y0) * np.linspace(0, 1, ny) ** (1 if y1 < 400 else 1.6), indexing='ij'); Z = height(X, Y)
        if y1 < 400: Z += .025 * (fbm(X * 2.2, Y * 2.2, 3, 3) - .5)
        if y0 < 0:      # сліди на стежці
            for k in range(130): yy = -2 + k * .42; xx = float(path_x(yy)) + (.17 if k % 2 else -.17); Z -= .13 * np.exp(-((X - xx) / .10) ** 4 - ((Y - yy) / .19) ** 4)
        bl.mesh('ter', np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    for k, (x, y, r, s, lit) in enumerate(HOUSES): house(m, x, y, r, s, lit, k)
    T = [spruce(20 + k, m.green, m.snow, m.trunk, 10.0, (.85, .95, 1.0, .9)[k]) for k in range(4)]; [setattr(o, 'location', (0, -900, 0)) for o in T]
    HT = [fir(70 + k, m.green, m.snow, m.trunk, 10.0, (.55, .9, .9)[k]) for k in range(3)]; [setattr(o, 'location', (0, -900, 0)) for o in HT]
    def far(x, y, d): return all(math.hypot(x - h[0], y - h[1]) > d for h in HOUSES)
    n = 0
    while n < 95:                         # ялини в селі й обабіч
        y = g.uniform(14, 215); x = g.normal(0, 1) * 14 + math.copysign(g.uniform(7, 26) + .10 * y, g.random() - .5)
        if far(x, y, 9.5) and abs(x - float(path_x(y))) > 5 and math.hypot(x - XT[0], y - XT[1]) > 8 and not (y < 40 and abs(x) < 8) : inst(HT[1 + n % 2] if y < 62 else T[g.integers(4)], (x, y, float(height(x, y)) - .1), g.uniform(.55, 1.35), g.uniform(0, TAU)); n += 1
    for x, y, s in ((-8.6, 17, 1.25), (-12.5, 23, 1.5), (9.6, 19, 1.15), (13.5, 25, 1.55), (-7.4, 11.5, .55), (7.6, 12.5, .62)): inst(HT[1 + int(y) % 2], (x, y, float(height(x, y)) - .1), s, g.uniform(0, TAU))
    N = 15000; y = 215 + 1750 * g.random(N) ** 1.5; x = g.uniform(-1, 1, N) * (40 + .42 * y); k = (fbm(x / 130 + 4, y / 130, 3, 7) > .455) | (y < 330); x, y = x[k], y[k]; z = height(x, y)      # ліс на схилах
    for a, b, c in zip(x, y, z): inst(T[g.integers(4)], (a, b, c - .3), g.uniform(.9, 2.2), g.uniform(0, TAU))
    # ялинка з вогниками
    zt = float(height(*XT)); inst(HT[0], (*XT, zt), .92, 1.0); cols = [emis('b%d' % i, c, 16) for i, c in enumerate(((1, .52, .14), (1, .10, .05), (.10, .45, 1), (.12, 1, .25), (1, .62, .22)))]
    sp = [bl.lathe('bulb', [(0, -.055), (.04, -.035), (.055, 0), (.04, .035), (0, .055)], 10, c) for c in cols]; bl.BULBS = cols; [setattr(o, 'location', (0, -900, 0)) for o in sp]
    for i in range(330): q = (i + .5) / 330; h_ = 1.0 + 7.9 * q ** .95; r = 2.42 * (1 - q) ** .82 + .14; a = i * .36 + .3 * math.sin(i); inst(sp[i % 5], (XT[0] + r * math.cos(a), XT[1] + r * math.sin(a), zt + h_ - .28 * r), 1.0, 0)
    st = bl.mesh('star', [(0, -.07, 0), (0, .07, 0)] + [((.46 if k % 2 == 0 else .19) * math.sin(k * math.pi / 5), 0, (.46 if k % 2 == 0 else .19) * math.cos(k * math.pi / 5)) for k in range(10)], [(0, 2 + k, 2 + (k + 1) % 10) for k in range(10)] + [(1, 2 + (k + 1) % 10, 2 + k) for k in range(10)], None, False, emis('st', (1, .72, .25), 6)); st.location = (XT[0], XT[1], zt + 9.55)
    for h_, e in ((1.6, 170), (4.6, 110)): l = bpy.data.lights.new('x', 'POINT'); l.energy = e; l.color = (1, .55, .25); l.shadow_soft_size = 1.3; o = bpy.data.objects.new('x', l); S.collection.objects.link(o); o.location = (XT[0], XT[1] - 3.0, zt + h_)
    # тин уздовж стежки
    for sd in (-1, 1):
        ys = np.arange(9, 38, 1.75); pts = [(float(path_x(v)) + sd * 3.3, v) for v in ys]; pts = [(a, b, float(height(a, b))) for a, b in pts]
        for i, (a, b, c) in enumerate(pts):
            bl.cyl('p', (a, b, c - .3), (a + g.normal(0, .03), b, c + 1.12), .065, m.plank, 8); bl.box('ps', (.19, .19, .15), (a, b, c + 1.18), m.snow, None, .06)
            if i: q = pts[i - 1]; [bl.cyl('r', (q[0], q[1], q[2] + hh), (a, b, c + hh), .045, m.plank, 8) for hh in (.42, .85)]; bl.cyl('rs', (q[0], q[1], q[2] + .915), (a, b, c + .915), .055, m.snow, 8)
    bl.bg(.10, .18, .40, .30); bl.sun((-.35, -.45, .82), .24, (.55, .72, 1.0), 18)          # світло зоряного неба
def hook(t0, t1, spp, res):
    """кадри руху камери -> work/newyear2027/exr/vil/f_%05d.exr (готові пропускаються)"""
    d = os.path.join(bl.TOOLS, 'work', 'newyear2027', 'exr', 'vil'); os.makedirs(d, exist_ok=True); fr = [f for f in range(int(round(t0 * 30)), int(round(t1 * 30)) + 1) if not os.path.exists(os.path.join(d, f'f_{f:05d}.exr'))]
    if not fr: return
    scene(spp, res)
    for f in fr:
        t = f / 30; bl.setcam(*cam_vil(t))
        for i, m in enumerate(bl.BULBS): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 16 * (.62 + .55 * math.sin(t * 3.1 + i * 1.257) ** 2)
        p = os.path.join(d, f'f_{f:05d}'); bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p + '.exr')
if __name__ == '__main__': a = sys.argv; hook(float(a[1]), float(a[2]), int(a[3]), int(a[4]))

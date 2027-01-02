# МКС (процедурна, за справжніми розмірами: ферма 94 м, 8 крил батарей по 34×12 м) — окремо від Землі, прозоре тло (Blender/Cycles)
#   iss.py test <t…> <spp> <res%> | run <t0> <t1> <spp> <res%> -> exr/iss ; світ: +z — від Землі, +y — напрям польоту, метри
import os, sys, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(H, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, icam as I
K = os.path.join(H, '..', '..', 'work', 'headage')
def foil(n, c, r, sc, st=.35, mt=.0): m = bl.mat(n, c, r, mt); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=sc, Detail=5.0); tc = bl.node(m, 'ShaderNodeTexCoord'); bl.link(m, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(m, 'ShaderNodeBump', Strength=st, Distance=.05); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Normal']); return m
def build():
    R = bpy.data.objects.new('iss', None); bl.S.collection.objects.link(R); g = np.random.default_rng(6); P = lambda o: (setattr(o, 'parent', R), o)[1]
    wh = foil('wh', (.78, .78, .76), .55, 2.2, .30); gr = bl.mat('gr', (.34, .35, .37), .45, .5); dk = bl.mat('dk', (.03, .03, .035), .4); gold = foil('gold', (.80, .52, .18), .30, 9., .6, .9); rad = bl.mat('rad', (.86, .87, .88), .35); tan = foil('tan', (.52, .47, .38), .7, 3., .4)
    br = bl.node(wh, 'ShaderNodeTexBrick', Scale=1.0); br.inputs['Brick Width'].default_value = 1.3; br.inputs['Row Height'].default_value = .9; br.inputs['Mortar Size'].default_value = .018; br.inputs['Color1'].default_value = (.80, .80, .78, 1); br.inputs['Color2'].default_value = (.64, .65, .66, 1); br.inputs['Mortar'].default_value = (.22, .22, .23, 1); tc = bl.node(wh, 'ShaderNodeTexCoord'); bl.link(wh, tc.outputs['Object'], br.inputs['Vector']); bl.link(wh, br.outputs['Color'], wh.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    def mod(a, b, r, m=wh, caps=True):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); o = bl.lathe('m', [(0, 0), (r * .55, 0), (r * .62, .10), (r * .96, .55), (r, .70), (r, L - .70), (r * .96, L - .55), (r * .62, L - .10), (r * .55, L), (0, L)], 48, m); o.location = a; from mathutils import Vector; o.rotation_euler = Vector(b - a).to_track_quat('Z', 'Y').to_euler(); P(o)
        u = (b - a) / L; side = np.cross(u, (0, 0, 1)); side = side / np.linalg.norm(side) if np.linalg.norm(side) > .1 else np.array([1., 0, 0]); up = np.cross(side, u)
        for s in np.linspace(.9, L - .9, max(2, int(L / 2.2))): q = bl.lathe('rg', [(r, -.05), (r + .06, -.05), (r + .06, .05), (r, .05)], 48, gr); q.location = a + u * s; q.rotation_euler = o.rotation_euler; P(q)
        for _ in range(int(L * 2.2)): th = g.uniform(0, 6.28); s = g.uniform(.9, L - .9); n = side * math.cos(th) + up * math.sin(th); q = bl.box('eq', tuple(g.uniform(.15, .55, 3)), tuple(a + u * s + n * (r + .06)), (gr, wh, gold, dk)[g.choice(4, p=(.4, .4, .08, .12))], None, .02); q.rotation_euler = (0, 0, g.uniform(0, 3)); P(q)
        for th in (.6, 2.5): n = side * math.cos(th) + up * math.sin(th); P(bl.cyl('hr', a + u * .9 + n * (r + .22), b - u * .9 + n * (r + .22), .025, gold, 8))
    # модулі вздовж польоту (+y): Harmony, Destiny, Unity, Зоря, Звєзда; Columbus і Kibo по боках, Tranquility з «Куполом»
    mod((0, 15.5, -3.6), (0, 22.5, -3.6), 2.2); mod((0, 6.6, -3.6), (0, 15.2, -3.6), 2.15); mod((0, .6, -3.6), (0, 6.3, -3.6), 2.2); mod((0, -12.3, -3.6), (0, .3, -3.6), 2.0, tan); mod((0, -25.4, -3.6), (0, -12.6, -3.6), 2.05, tan); mod((2.3, 19, -3.6), (9.2, 19, -3.6), 2.2); mod((-13.6, 19, -3.6), (-2.3, 19, -3.6), 2.2); mod((-8.0, 19, -1.3), (-8.0, 19, 2.8), 2.1); mod((-2.3, 3.2, -3.6), (-9.0, 3.2, -3.6), 2.2); mod((2.3, 3.2, -3.6), (7.8, 3.2, -3.6), 2.1); mod((0, -8, -5.7), (0, -8, -12.5), 1.25, tan); mod((0, -20, -1.6), (0, -20, 2.5), 1.3, tan)
    bl.S.collection; q = bl.lathe('cup', [(0, -1.55), (.42, -1.5), (.95, -.85), (1.45, -.1), (1.45, .2)], 12, gr, False); q.location = (-6.6, 3.2, -6.1); P(q); q = bl.lathe('cg', [(0, -1.58), (.38, -1.52), (.90, -.84)], 6, bl.mat('gl', (.01, .015, .03), .04)); q.location = (-6.6, 3.2, -6.1); P(q)
    P(bl.box('kp', (11, .5, .2), (-16.5, 19.5, -4.6), wh)); P(bl.box('kp2', (5.2, 5, .35), (-17.2, 19, -4.9), gr, None, .05))
    for s in (1, -1): P(bl.box('sp', (.3, 2.2, 9), (s * 5.5, -18, -3.6), gr)) if 0 else None
    cell = bl.mat('cell', (.02, .03, .09), .20, .25); b = cell.node_tree.nodes['Principled BSDF']; tc = bl.node(cell, 'ShaderNodeTexCoord'); bk = bl.node(cell, 'ShaderNodeTexBrick', Scale=1.0); bk.offset = 0; bk.inputs['Brick Width'].default_value = .62; bk.inputs['Row Height'].default_value = .42; bk.inputs['Mortar Size'].default_value = .018; bk.inputs['Color1'].default_value = (.018, .030, .085, 1); bk.inputs['Color2'].default_value = (.026, .036, .105, 1); bk.inputs['Mortar'].default_value = (.34, .25, .12, 1); bl.link(cell, tc.outputs['Object'], bk.inputs['Vector']); bl.link(cell, bk.outputs['Color'], b.inputs['Base Color']); b.inputs['Coat Weight'].default_value = .15; back = bl.mat('bk', (.44, .25, .09), .6)
    # ферма вздовж x: чотири пояси, розкоси, обладнання
    def truss(x0, x1, y, z, w=2.1, h=1.9):
        C = [(y + a * w, z + c * h) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; [P(bl.cyl('tl', (x0, *q), (x1, *q), .14, wh, 8)) for q in C]; n = max(1, int(round((x1 - x0) / 3.6)))
        for i in range(n):
            a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            for k in range(4): u, v = C[k], C[(k + 1) % 4]; P(bl.cyl('td', (a, *u), (c, *v), .07, gr, 6)); P(bl.cyl('tv', (a, *u), (a, *v), .09, wh, 6))
            for _ in range(5): P(bl.box('te', (g.uniform(.6, 1.9), g.uniform(.5, 1.6), g.uniform(.4, 1.4)), (g.uniform(a + .6, c - .6), y + g.choice((-1, 1)) * g.uniform(.3, 1.7), z + g.uniform(-1.3, 1.3)), (wh, gr, gold, tan)[g.choice(4, p=(.5, .25, .1, .15))], None, .04))
    truss(-47, 47, 4.5, 1.2); W = []
    for sx in (-1, 1):
        for x in (31.5, 44.5):
            w = bpy.data.objects.new('wing', None); bl.S.collection.objects.link(w); w.parent = R; w.location = (sx * x, 4.5, 1.2); W.append(w)
            for sy in (-1, 1):
                P2 = lambda o: setattr(o, 'parent', w); P2(bl.cyl('mast', (0, sy * 1.5, 0), (0, sy * 37.5, 0), .16, gr, 8)); P2(bl.box('bb', (9.4, .5, .5), (0, sy * 3.1, 0), wh, None, .05)); P2(bl.box('bt', (9.4, .35, .3), (0, sy * 37.0, 0), wh, None, .03))
                for q in (-1, 1): o = bl.box('bl', (4.45, 33.4, .03), (q * 2.45, sy * 20.0, 0), cell); P2(o); o = bl.box('bbk', (4.43, 33.38, .02), (q * 2.45, sy * 20.0, -.035), back); P2(o)
                for yy in np.linspace(5, 35, 11): P2(bl.box('bs', (9.2, .05, .06), (0, sy * yy, .02), gr))
    for sx, x in ((-1, 9), (1, 9), (-1, 14.5), (1, 14.5)):      # радіатори
        for i in range(6): o = bl.box('rd', (3.3, 2.55, .06), (sx * x, -.2 - 2.72 * (i + .5), .4 + (.14 if i % 2 else -.14)), rad); o.rotation_euler = (math.radians(6 if i % 2 else -6), 0, 0); P(o)
        P(bl.cyl('rb', (sx * x, 2.5, .6), (sx * x, -16.8, .4), .09, gr, 8))
    A = [(6, 6.8, 2.2), (8.5, 9.5, 7.5), (3.5, 17, 9.0), (2.5, 22, 4.5)]; [P(bl.cyl('arm', A[i], A[i + 1], .19, wh, 12)) for i in range(3)]; [P(bl.lathe('j', [(0, .34), (.28, .30), (.34, 0), (.28, -.30), (0, -.34)], 20, gr)).__setattr__('location', q) for q in A]
    for y, c in ((26.5, 1), (-29.5, -1)):      # кораблі біля портів
        o = bl.lathe('crew', [(0, 3.2), (.9, 3.1), (1.35, 2.5), (1.95, .6), (1.98, -1.2), (1.85, -4.6), (0, -4.6)] if c > 0 else [(0, 3.4), (.8, 3.3), (1.15, 2.2), (1.1, 1.6), (1.1, .0), (1.35, -.6), (1.35, -3.2), (0, -3.2)], 48, wh if c > 0 else tan); o.location = (0, y, -3.6); o.rotation_euler = (math.radians(90 * (1 if c > 0 else -1)), 0, 0); P(o)
        if c < 0: [P(bl.box('sw', (4.2, 1.3, .04), (s * 3.3, y - 2.2 * 0 - 1.5, -3.6), cell)) for s in (-1, 1)]
    return R, W
def bake():
    """модифікатори й шрифти — у готові сітки, щоб нічого не перераховувалося щокадру"""
    dg = bpy.context.evaluated_depsgraph_get(); N = []
    for o in [o for o in bl.S.objects if (o.type == 'MESH' and o.modifiers) or o.type == 'FONT']: N.append((o, bpy.data.meshes.new_from_object(o.evaluated_get(dg))))
    for o, me in N:
        if o.type == 'MESH': o.modifiers.clear(); o.data = me
        else: q = bpy.data.objects.new('num', me); bl.S.collection.objects.link(q); q.parent = o.parent; q.location = o.location; q.rotation_euler = o.rotation_euler; bpy.data.objects.remove(o)
def pose(t, R, W):
    o, f, u, fv = I.cam(t); bl.setcam(o, f, u, fv)
    for w in W: w.rotation_euler = (0, math.radians(I.BETA), 0)
def init(spp, res):
    bl.init(spp, res); c = bl.S.cycles; c.max_bounces = 4; c.adaptive_threshold = .05; bl.S.camera.data.clip_start = .1; bl.S.camera.data.clip_end = 1e5; bl.sun(I.SUN, 5.6, (1, .96, .90), .53); bl.bg(.10, .16, .30, .10); e = bl.sun((.05, .1, -1), .85, (.42, .62, 1.0), 120); q = build(); bake(); return q
def shoot(p): bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p)
if __name__ == '__main__':
    a = sys.argv; U = init(int(a[-2]), int(a[-1]))
    if a[1] == 'test': [(pose(float(t), *U), shoot(os.path.join(K, f'iss_{t}.exr'))) for t in a[2:-2]]
    else: D = os.path.join(K, 'exr', 'iss'); os.makedirs(D, exist_ok=True); [(pose(f / 30, *U), shoot(f'{D}/f_{f:05d}.exr')) for f in range(round(float(a[2]) * 30), round(float(a[3]) * 30) + 1, 2) if not os.path.exists(f'{D}/f_{f:05d}.exr')]

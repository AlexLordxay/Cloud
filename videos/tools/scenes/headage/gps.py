# Супутник GPS (за схемою Block IIR: корпус ~1,9 м, антени до Землі, два крила батарей) — прозоре тло. gps.py test <t…> spp res | run t0 t1 spp res -> exr/gps ; +z — від Землі, метри
import os, sys, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(H, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, iss, gcam as I
def build():
    R = bpy.data.objects.new('gps', None); bl.S.collection.objects.link(R); P = lambda o: (setattr(o, 'parent', R), o)[1]; g = np.random.default_rng(3)
    gold = iss.foil('gold', (.86, .56, .20), .24, 5.5, 1.0, .95); gold.node_tree.nodes['Bump'].inputs['Distance'].default_value = .09; wh = iss.foil('wh', (.80, .80, .78), .4, 3., .15); gr = bl.mat('gr', (.36, .37, .39), .35, .8); dk = bl.mat('dk', (.02, .02, .022), .35); osr = bl.mat('osr', (.80, .84, .90), .08, .85)
    P(bl.box('body', (1.52, 1.93, 1.91), (0, 0, 0), gold, None, .03)); P(bl.box('nad', (1.66, 2.05, .06), (0, 0, -.98), wh, None, .015)); P(bl.box('top', (1.50, 1.91, .05), (0, 0, .965), gold, None, .015))
    for q in range(9): w, h_, d = g.uniform(.14, .42), g.uniform(.14, .40), g.uniform(.05, .20); P(bl.box('tq', (w, h_, d), (-.50 + .5 * (q % 3) + g.uniform(-.06, .06), -.62 + .62 * (q // 3) + g.uniform(-.06, .06), .99 + d / 2), (wh, gr, gold, dk)[q % 4], None, .012))
    for sx, sy in ((-.45, .30), (.22, -.30)): P(bl.cyl('st', (sx, sy, 1.0), (sx + .10, sy - .05, 1.34), .085, wh, 32, .115)); P(bl.cyl('sg', (sx + .1, sy - .05, 1.335), (sx + .102, sy - .051, 1.342), .10, dk, 32))
    for a0, b0 in (((-.72, -.9), (.72, -.9)), ((-.72, .9), (.72, .9)), ((-.72, -.9), (-.72, .9)), ((.72, -.9), (.72, .9))): P(bl.cyl('ed', (*a0, 1.0), (*b0, 1.0), .018, gr, 8))
    for s in (-1, 1):
        for i in range(3):
            for j in range(4): P(bl.box('o', (.018, .40, .36), (s * .775, -.66 + .44 * i + .22, -.62 + .41 * j), osr, None, .004))
    for k, (x, y) in enumerate([(.20 * math.cos(a), .20 * math.sin(a)) for a in np.radians((45, 135, 225, 315))] + [(.52 * math.cos(a), .52 * math.sin(a)) for a in np.radians(np.arange(8) * 45 + 22)]):      # 12 спіральних антен
        P(bl.cyl('hl', (x, y, -1.0), (x, y, -1.62), .075, wh, 24, .060)); P(bl.cyl('hc', (x, y, -1.62), (x, y, -1.64), .06, gr, 24)); a = np.linspace(0, 16 * math.pi, 260); V = np.stack([x + .082 * np.cos(a), y + .082 * np.sin(a), -1.03 - .56 * a / a[-1]], -1); w = np.array([0, 0, .006]); o = bl.mesh('wi', np.concatenate([V - w, V + w]), [(i, i + 1, 261 + i, 260 + i) for i in range(259)], None, True, bl.mat('cu', (.72, .38, .16), .3, 1.0) if k == 0 else bpy.data.materials['cu']); o.parent = R
    for s in (-1, 1): P(bl.cyl('ua', (.6 * s, .8, -1.0), (.6 * s, .8, -2.05), .022, gr, 10)); P(bl.cyl('ub', (.6 * s, -.8, -1.0), (.6 * s, -.8, -2.05), .022, gr, 10)); P(bl.lathe('th', [(.05, 0), (.10, .16), (.09, .16), (.03, .02)], 24, gr)).__setattr__('location', (.5 * s, .7, .98))
    cell = bl.mat('cell', (.02, .03, .09), .18, .3); b = cell.node_tree.nodes['Principled BSDF']; tc = bl.node(cell, 'ShaderNodeTexCoord'); bk = bl.node(cell, 'ShaderNodeTexBrick', Scale=1.0); bk.offset = 0; bk.inputs['Brick Width'].default_value = .085; bk.inputs['Row Height'].default_value = .060; bk.inputs['Mortar Size'].default_value = .0024; bk.inputs['Color1'].default_value = (.018, .030, .095, 1); bk.inputs['Color2'].default_value = (.028, .040, .125, 1); bk.inputs['Mortar'].default_value = (.42, .40, .36, 1); bl.link(cell, tc.outputs['Object'], bk.inputs['Vector']); bl.link(cell, bk.outputs['Color'], b.inputs['Base Color']); b.inputs['Coat Weight'].default_value = .3
    W = bpy.data.objects.new('w', None); bl.S.collection.objects.link(W); W.parent = R
    for s in (-1, 1):
        o = bl.cyl('arm', (0, s * .96, 0), (0, s * 1.9, 0), .05, gr, 14); o.parent = W
        for i in range(2): y = s * (1.95 + 1.02 + 2.10 * i); o = bl.box('p', (1.86, 2.04, .04), (0, y, 0), cell, W, .008); o = bl.box('pb', (1.84, 2.02, .02), (0, y, -.032), wh, W); [bl.box('fr', (.035, 2.06, .06), (q * .945, y, 0), gr, W) for q in (-1, 1)]; o = bl.box('hi', (1.6, .05, .05), (0, y - s * 1.045, 0), gr, W)
    return R, W
def pose(t, R, W): o, f, u, fv = I.cam(t); bl.setcam(o, f, u, fv); W.rotation_euler = (0, math.radians(34), 0); R.rotation_euler = (0, 0, math.radians(1.2 * (t - 38)))
def init(spp, res): bl.init(spp, res); bl.S.cycles.max_bounces = 5; bl.sun(I.SUN, 5.4, (1, .96, .90), .53); bl.bg(.14, .18, .28, .22); bl.sun((.0, .1, -1), .22, (.45, .65, 1.0), 40); q = build(); iss.bake(); return q
if __name__ == '__main__':
    a = sys.argv; U = init(int(a[-2]), int(a[-1])); K = iss.K
    if a[1] == 'test': [(pose(float(t), *U), iss.shoot(os.path.join(K, f'gps_{t}.exr'))) for t in a[2:-2]]
    else: D = os.path.join(K, 'exr', 'gps'); os.makedirs(D, exist_ok=True); [(pose(f / 30, *U), iss.shoot(f'{D}/f_{f:05d}.exr')) for f in range(round(float(a[2]) * 30), round(float(a[3]) * 30) + 1, 2) if not os.path.exists(f'{D}/f_{f:05d}.exr')]

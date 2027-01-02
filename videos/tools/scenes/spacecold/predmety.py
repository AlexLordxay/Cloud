# Предмети (Blender/Cycles). З videos/tools: python3 scenes/spacecold/predmety.py termos|kraplia|ruka <spp> <res%> t0 t1 крок -> work/spacecold/exr/<сцена>/f_%05d.exr
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'birthstar'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('..', 'threesuns'), ('.',))]
import tlo; from tlo import K, F3, ez; import bl, bpy; from mathutils import Euler, Vector
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def area(p, t_, e, s, col, glossy=True): l = bpy.data.lights.new('f', 'AREA'); l.energy = e; l.size = s; l.color = col; o = bpy.data.objects.new('f', l); o.location = p; bl.S.collection.objects.link(o); o.rotation_euler = (Vector(p) - Vector(t_)).to_track_quat('Z', 'Y').to_euler(); o.visible_glossy = glossy; return o
def termos():
    from kosmo3d import world
    S = bl.S; S.cycles.max_bounces = 6; bl.setcam((0, 0, 0), (0, 1, 0), (0, 0, 1), 50); Sv = tlo.cam('termos', 21)[2]; W = S.world.node_tree; a = world(np.load(os.path.join(K, 'env_termos.npz'))['env'], 1, Sv, 1); W.links.new(a.outputs[0], W.nodes['Background'].inputs[0]); W.nodes['Background'].inputs[1].default_value = 2.6; bl.sun(tuple(float(v) for v in Sv), 40, (1, .80, .58), .53); area((-1.6, -.2, 1.0), (0, 1, 0), 26, 1.6, (.62, .78, 1)); area((1.4, .3, -1.2), (0, 1, 0), 8, 1.2, (.5, .65, 1))
    st = bl.mat('steel', (.62, .63, .65), .20, 1.0); b = st.node_tree.nodes['Principled BSDF']; tc = bl.node(st, 'ShaderNodeTexCoord'); mp = bl.node(st, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (8, 8, 900); bl.link(st, tc.outputs['Object'], mp.inputs[0]); nz = bl.node(st, 'ShaderNodeTexNoise', Scale=1.0, Detail=5.0); bl.link(st, mp.outputs[0], nz.inputs['Vector']); mr = bl.node(st, 'ShaderNodeMapRange'); mr.inputs[3].default_value = .14; mr.inputs[4].default_value = .34; bl.link(st, nz.outputs[0], mr.inputs[0]); bl.link(st, mr.outputs[0], b.inputs['Roughness']); bp = bl.node(st, 'ShaderNodeBump', Strength=.10, Distance=.001); bl.link(st, nz.outputs[0], bp.inputs['Height']); big = bl.node(st, 'ShaderNodeTexNoise', Scale=22.0, Detail=2.0); bl.link(st, tc.outputs['Object'], big.inputs['Vector']); b2 = bl.node(st, 'ShaderNodeBump', Strength=.16, Distance=.004); bl.link(st, big.outputs[0], b2.inputs['Height']); bl.link(st, b2.outputs[0], bp.inputs['Normal']); bl.link(st, bp.outputs[0], b.inputs['Normal'])
    grn = bl.mat('hammer', (.022, .060, .045), .34, .25); b = grn.node_tree.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .10; vo = bl.node(grn, 'ShaderNodeTexVoronoi', Scale=230.0); tc = bl.node(grn, 'ShaderNodeTexCoord'); bl.link(grn, tc.outputs['Object'], vo.inputs['Vector']); bp = bl.node(grn, 'ShaderNodeBump', Strength=.28, Distance=.0016); bl.link(grn, vo.outputs[0], bp.inputs['Height']); bl.link(grn, bp.outputs[0], b.inputs['Normal']); bl.link(grn, bp.outputs[0], b.inputs['Coat Normal']); blk = bl.mat('blk', (.015, .015, .016), .45)
    R = bpy.data.objects.new('t', None); S.collection.objects.link(R); O = []
    O.append(bl.lathe('base', [(0, -.150), (.040, -.150), (.0435, -.147), (.0440, -.140), (.0440, -.128), (.0432, -.126)], 128, st)); O.append(bl.lathe('body', [(.0430, -.126), (.0436, -.1245), (.0436, .050), (.0425, .060), (.0390, .072), (.0345, .080), (.0335, .083)], 160, grn)); O.append(bl.lathe('neck', [(.0340, .0825), (.0352, .084), (.0352, .090), (.0340, .0915)], 128, blk)); O.append(bl.lathe('cup', [(.0362, .0915), (.0372, .0930), (.0375, .096), (.0358, .148), (.0345, .153), (.0305, .1555), (0, .1560)], 160, st)); O.append(bl.lathe('ring', [(.0376, .0955), (.0388, .0962), (.0388, .0995), (.0375, .1002)], 128, st))
    u = np.linspace(0, 1, 60); P = np.stack([np.zeros(60), -.0436 - .030 * np.sin(u * np.pi) ** .45, -.085 + .115 * u], -1); a = np.arange(16) / 16 * 2 * np.pi; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); B = np.array([1., 0, 0]); N = np.cross(T, B); V = P[:, None] + .0085 * np.cos(a)[None, :, None] * B + .0034 * np.sin(a)[None, :, None] * N[:, None]; O.append(bl.mesh('h', V.reshape(-1, 3), bl.grid_faces(60, 16, True), None, True, blk)); [setattr(o, 'parent', R) for o in O]; R.rotation_mode = 'XYZ'
    def upd(t): u = t - 19; R.location = (-.018 + .006 * u, .60 - .020 * u, .012 + .004 * math.sin(u)); R.rotation_euler = Euler((math.radians(-14 - 3 * u), math.radians(24 - 5.0 * u), math.radians(60 + 17 * u)))
    return upd
def kraplia():
    """краплі води кришталево чисті; без тиску закипають: бульбашки ростуть, виходять нагору й лускають"""
    from skimage.measure import marching_cubes
    S = bl.S; S.cycles.max_bounces = 12; S.cycles.transmission_bounces = 12; S.render.film_transparent = False; bl.setcam((0, -3.1, 1.12), (0, .958, -.245), (0, 0, 1), 40); d = S.camera.data; d.dof.use_dof = True; d.dof.focus_distance = 2.75; d.dof.aperture_fstop = .9; d.sensor_height = 24
    bl.bg(.010, .014, .022, 1); area((-2.6, 2.6, 2.2), (0, 0, .2), 240, 1.4, (.55, .76, 1)); area((2.9, 1.4, 1.6), (0, 0, .2), 190, .9, (1, .66, .38)); area((0, -2.0, 4.5), (0, 0, 0), 55, 2.2, (.9, .95, 1))
    bk = bl.mat('bk', (0, 0, 0), 1); tc = bl.node(bk, 'ShaderNodeTexCoord'); sp = bl.node(bk, 'ShaderNodeSeparateXYZ'); bl.link(bk, tc.outputs['Object'], sp.inputs[0]); rp = bl.node(bk, 'ShaderNodeValToRGB'); mr = bl.node(bk, 'ShaderNodeMapRange'); mr.inputs[1].default_value = 0; mr.inputs[2].default_value = 7; bl.link(bk, sp.outputs[2], mr.inputs[0]); bl.link(bk, mr.outputs[0], rp.inputs[0]); E = rp.color_ramp.elements; E[0].color = (.030, .040, .058, 1); E[1].color = (.012, .020, .040, 1); q = E.new(.22); q.color = (.20, .40, .62, 1); q = E.new(.50); q.color = (.060, .12, .22, 1); b = bk.node_tree.nodes['Principled BSDF']; bl.link(bk, rp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0; bl.mesh('bk', [(-16, 9, -.2), (16, 9, -.2), (16, 9, 12), (-16, 9, 12)], [(0, 1, 2, 3)], None, False, bk)
    g = np.random.default_rng(4); m = bl.mat('plate', (.030, .034, .042), .30, .2); b = m.node_tree.nodes['Principled BSDF']; tc = bl.node(m, 'ShaderNodeTexCoord'); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=2.4, Detail=12.0, Roughness=.65); bl.link(m, tc.outputs['Object'], nz.inputs['Vector']); mr = bl.node(m, 'ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .16; mr.inputs[4].default_value = .5; bl.link(m, nz.outputs[0], mr.inputs[0]); bl.link(m, mr.outputs[0], b.inputs['Roughness']); bp = bl.node(m, 'ShaderNodeBump', Strength=.10, Distance=.02); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], b.inputs['Normal']); bl.box('pl', (30, 30, .2), (0, 8, -.1), m)
    w = bl.mat('water', (1, 1, 1), 0.0); b = w.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.333; w2 = bl.mat('air', (1, 1, 1), 0.0); b = w2.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1 / 1.333
    D = [(0, 0, .80, .52), (-1.10, .95, .46, .31), (1.12, .62, .52, .34), (.62, -.72, .26, .18), (-.72, -.62, .30, .20), (-.1, 1.9, .55, .36), (1.7, 1.9, .6, .4), (-1.9, 2.2, .5, .33)] + [(float(x), float(y), float(r), float(r * .66)) for x, y, r in zip(g.uniform(-1.7, 1.7, 26), g.uniform(-1.1, 2.6, 26), g.uniform(.03, .10, 26))]
    def ok(x, y, r): return all(math.hypot(x - q[0], y - q[1]) > r + q[2] + .03 for q in D[:8])
    D = D[:8] + [q for q in D[8:] if ok(*q[:3])]; BB = []
    for k in range(8):
        R_, h = D[k][2], D[k][3]
        for i in range(int(95 * R_ / .8) + 10): a = g.uniform(0, 6.28); q = math.sqrt(g.random()) * .80; BB.append((k, q * R_ * math.cos(a), q * R_ * math.sin(a), g.uniform(55.1, 58.3), g.uniform(.07, .20) * R_ * (1.45 if g.random() < .15 else 1), g.uniform(.35, .75)))
    small = [bl.mesh('s', *sph(D[k][2], D[k][3]), None, True, w) for k in range(8, len(D))]; [setattr(o, 'location', (D[k][0], D[k][1], 0)) for o, k in zip(small, range(8, len(D)))]; live = []; us, fs = ball()
    def upd(t):
        [bpy.data.objects.remove(o) for o in live]; live.clear(); act = sm((t - 55.0) / 1.0)
        for k in range(8):
            x0, y0, R_, h = D[k]; n = 84 if k < 5 else 48; st = 2.6 * R_ / n; ax = np.arange(n + 1) * st - 1.3 * R_; az = np.arange(int(1.7 * h / st) + 2) * st - st * 1.01; X, Y, Z = np.meshgrid(ax, ax, az, indexing='ij'); wob = .02 * act * (np.sin(7 * X / R_ + 23 * t) + np.sin(8 * Y / R_ - 27 * t + k)); q = np.sqrt((X / R_) ** 2 + (Y / R_) ** 2 + ((Z + .25 * h) / (1.25 * h)) ** 2); F = (q - 1 - wob * .5) * R_ * .6; hole = []
            for (kk, bx, by, tb, r1, life) in BB:
                if kk != k or not tb < t < tb + life: continue
                u = (t - tb) / life; r = r1 * (.25 + .75 * u) ; top = 1.25 * h * math.sqrt(max(0.05, 1 - (bx * bx + by * by) / R_ ** 2)) - .25 * h; z = r * .9 + (top - r * .55) * sm(u * 1.15)
                if u < .72: hole.append((bx, by, min(z, top - r * 1.10), r))
                else: d_ = np.sqrt((X - bx) ** 2 + (Y - by) ** 2 + (Z - (top - r * .35)) ** 2) - r * 1.12; hh = np.clip(.5 + .5 * (F - d_) / (.5 * r), 0, 1); F = F * (1 - hh) + d_ * hh - .5 * r * hh * (1 - hh); hole.append((bx, by, top - r * .35, r))
            F = np.maximum(F, -Z); v, f, _, _ = marching_cubes(F.astype(np.float32), 0.0, spacing=(st,) * 3); v = v + np.array([ax[0], ax[0], az[0]]); o = bl.mesh('w', v, f[:, ::-1], None, True, w); o.location = (x0, y0, 0.002); live.append(o)
            for (bx, by, z, r) in hole:
                if z - r < .01: z = r + .012
                o = bl.mesh('b', us * r, fs, None, True, w2); o.location = (x0 + bx, y0 + by, z); live.append(o)
    return upd
def ball(n=24, m=16): a = np.linspace(0, 2 * np.pi, n, endpoint=False); e = np.linspace(-np.pi / 2, np.pi / 2, m); E_, A = np.meshgrid(e, a, indexing='ij'); return np.stack([np.cos(E_) * np.cos(A), np.cos(E_) * np.sin(A), np.sin(E_)], -1).reshape(-1, 3), bl.grid_faces(m, n, True)[:, ::-1]
def sph(R_, h): v, f = ball(32, 20); v = v * np.array([R_, R_, 1.25 * h]) - np.array([0, 0, .25 * h]); v[:, 2] = np.maximum(v[:, 2], .002); return v, f
def ruka():
    """гола кисть (SDF): у файл ідуть лише форма й світло; колір тепла — у sceny.py. Канали: R — освітлення, G — погляд/нормаль, B — висота вздовж руки, A — маска"""
    import ruka as RU; from folk import mesh as sdf, cap, smin, N as Noise; from ruka_pts import FIN
    S = bl.S; n = Noise(8); F_ = FIN[2]
    def f(P):
        x, y, z = P; d = cap(P, (-1.7, 0, -1.9), (-1.75, 0, 3.0), 1.95, 1.9, (1, .58, 1)); d = smin(d, cap(P, (1.35, 0, -2.0), (1.75, 0, 2.6), 1.95, 1.8, (1, .56, 1)), 1.1); d = smin(d, cap(P, (0, .2, -30), (0, 0, -3.0), 3.9, 2.30, (1, .76, 1)), 1.6)
        for i, (J, r) in enumerate(F_):
            Y = (.25, .20, .30, .55) if i == 0 else (0, .10, .45, 1.05); g = None
            for k in range(3): c = cap(P, (J[k][0], Y[k], J[k][1]), (J[k + 1][0], Y[k + 1], J[k + 1][1]), r[k] * .84, r[k + 1] * (.84 if k < 2 else .78), (1, .94, 1)); g = c if g is None else smin(g, c, .30)
            d = smin(d, g, 1.0 if i == 0 else .50)
            for k in (1, 2): d = d + .05 * np.exp(-((x - J[k][0]) ** 2 + (z - J[k][1]) ** 2) / .10) * np.sin(z * 17)
            if i: a, b = J[2], J[3]; q = (a[0] + (b[0] - a[0]) * .78, a[1] + (b[1] - a[1]) * .78); d = d + .055 * np.exp(-((((x - q[0]) / .48) ** 2 + ((z - q[1]) / .58) ** 2) ** 3)) * (y < .9)      # нігті
        return d + .020 * n(P, (.9, .9, 1.1))
    v, t = sdf(f, (-9.5, -4.2, -27.0), (8.0, 4.6, 15.0), .080); o = bl.mesh('h', v, t, None, True, bl.mat('sh', (.8, .8, .8), .6)); m = o.data.materials[0]; N = m.node_tree; L = N.links.new; lw = bl.node(m, 'ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; tc = bl.node(m, 'ShaderNodeTexCoord'); sp = bl.node(m, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0]); mr = bl.node(m, 'ShaderNodeMapRange'); mr.inputs[1].default_value = -14; mr.inputs[2].default_value = 14; L(sp.outputs[2], mr.inputs[0]); ao = bl.node(m, 'ShaderNodeAmbientOcclusion', samples=8); ao.inputs['Distance'].default_value = 2.2; cb = bl.node(m, 'ShaderNodeCombineColor'); L(ao.outputs['AO'], cb.inputs[0]); L(lw.outputs['Facing'], cb.inputs[1]); L(mr.outputs[0], cb.inputs[2]); e = bl.node(m, 'ShaderNodeEmission'); L(cb.outputs[0], e.inputs[0]); L(e.outputs[0], N.nodes['Material Output'].inputs[0]); S.view_settings.view_transform = 'Raw'; S.cycles.max_bounces = 0; bl.setcam((0, -46.0, -.2), (0, 1, 0), (0, 0, 1), 46); o.rotation_mode = 'XYZ'
    def upd(t): o.rotation_euler = Euler((math.radians(-7 + 3 * math.sin(t * .6)), 0, math.radians(-24 + 4.6 * (t - 23.8))))
    return upd
if __name__ == '__main__':
    n, spp, res, t0, t1, st = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]); bl.init(spp, res); bl.S.render.use_persistent_data = n == 'termos'; upd = globals()[n](); d = os.path.join(K, 'exr', 'test_' + n if os.environ.get('TEST') else n); os.makedirs(d, exist_ok=True)
    for f in range(round(t0 * 30), round(t1 * 30) + 1, st):
        p = os.path.join(d, f'f_{f:05d}.exr')
        if os.path.exists(p) and not os.environ.get('TEST'): continue
        upd(f / 30); bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p)
    print('PRED_OK', n, flush=True)

# Вершина над морем хмар на світанку: людина, стовп і два однакові годинники — біля чобота й біля голови (Blender/Cycles)
#   vershyna.py test <t> <out> <spp> <res%> | run <t0> <t1> <spp> <res%> -> work/headage/exr/ver/f_%05d.exr | plate <t> <out> <spp> <res%>
import os, sys, math, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(H, *p)) for p in (('..', 'birthstar'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, folk, hodynnyk as HD
from scipy.interpolate import PchipInterpolator
K = os.path.join(H, '..', '..', 'work', 'headage'); fbm = V.fbm
def pk(t, ks): a = np.array(ks, float); return float(PchipInterpolator(a[:, 0], a[:, 1])(np.clip(t, a[0, 0], a[-1, 0])))
PX, PY = .50, -.02; RC = .105; ZL, ZU = .235, 1.665
def ground(x, y):
    r = np.hypot(x * .8, y); z = -np.where(r < 3, .012 * r ** 2, .108 + .075 * (r - 3) + .010 * (r - 3) ** 2) + .16 * (fbm(x / 2.4 + 9, y / 2.4, 4) - .5) * np.clip(r / 2, .25, 1) + .030 * (fbm(x / .35, y / .35 + 4, 4) - .5) - .03
    z = z + 1.1 * np.clip(r - 6, 0, 20) / 20 * (fbm(x / 6, y / 6 + 30, 4) - .5) * 4
    for fx, fy, a in ((-.13, -.55, .1), (.12, -.95, .05), (-.11, -1.4, .0), (.15, -1.85, -.05), (-.06, -2.3, -.1), (.20, -2.75, -.15), (.0, -3.2, -.2)): c, s = math.cos(a), math.sin(a); u, v = (x - fx) * c - (y - fy) * s, (x - fx) * s + (y - fy) * c; w_ = .052 - .010 * np.cos((v + .03) * 22); q = ((np.abs(u) / w_) ** 2.6 + (np.abs(v) / .145) ** 3.2) ** (1 / 2.8); k = np.clip((1.16 - q) / .32, 0, 1); z = z - .052 * k * k * (3 - 2 * k) * (1 + .12 * np.sin(v * 190)) + .010 * np.exp(-((q - 1.32) / .16) ** 2)
    return z
def env():
    a = np.load(os.path.join(K, 'env.npy')); h, w = a.shape[:2]; im = bpy.data.images.new('env', w, h, float_buffer=True, alpha=False); q = np.ones((h, w, 4), np.float32); q[..., :3] = a[::-1]; im.pixels.foreach_set(q.ravel()); N = bl.S.world.node_tree; t = N.nodes.new('ShaderNodeTexEnvironment'); t.image = im; t.interpolation = 'Cubic'; tc = N.nodes.new('ShaderNodeTexCoord'); mp = N.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(-90 - 7)); N.links.new(tc.outputs['Generated'], mp.inputs[0]); N.links.new(mp.outputs[0], t.inputs[0]); N.links.new(t.outputs[0], N.nodes['Background'].inputs[0]); N.nodes['Background'].inputs[1].default_value = 1.0
def cloth(n, c, sc=90.): m = bl.mat(n, c, .85); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .5; b.inputs['Sheen Roughness'].default_value = .4; nz = bl.node(m, 'ShaderNodeTexNoise', Scale=sc, Detail=4.0); bp = bl.node(m, 'ShaderNodeBump', Strength=.25, Distance=.006); tc = bl.node(m, 'ShaderNodeTexCoord'); bl.link(m, tc.outputs['Object'], nz.inputs['Vector']); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], b.inputs['Normal']); return m
def hazy(m, D=14000., col=(.66, .47, .43)):
    """повітряна імла для далеких гір"""
    N = m.node_tree; o = N.nodes['Material Output']; s = o.inputs[0].links[0].from_socket; cd = N.nodes.new('ShaderNodeCameraData'); mt = N.nodes.new('ShaderNodeMath'); mt.operation = 'DIVIDE'; mt.inputs[1].default_value = -D; ex = N.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; N.links.new(cd.outputs['View Distance'], mt.inputs[0]); N.links.new(mt.outputs[0], ex.inputs[0]); em = N.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); mx = N.nodes.new('ShaderNodeMixShader'); N.links.new(ex.outputs[0], mx.inputs[0]); N.links.new(em.outputs[0], mx.inputs[1]); N.links.new(s, mx.inputs[2]); N.links.new(mx.outputs[0], o.inputs[0])
def bake():
    """модифікатори й шрифти — у готові сітки, щоб нічого не перераховувалося щокадру"""
    dg = bpy.context.evaluated_depsgraph_get(); N = []
    for o in [o for o in bl.S.objects if (o.type == 'MESH' and o.modifiers) or o.type == 'FONT']: N.append((o, bpy.data.meshes.new_from_object(o.evaluated_get(dg))))
    for o, me in N:
        if o.type == 'MESH': o.modifiers.clear(); o.data = me
        else: q = bpy.data.objects.new('num', me); bl.S.collection.objects.link(q); q.parent = o.parent; q.location = o.location; q.rotation_euler = o.rotation_euler; bpy.data.objects.remove(o)
def scene(spp, res):
    bl.init(spp, res); S = bl.S; c = S.cycles; c.adaptive_threshold = .06; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 4; c.transparent_max_bounces = 8; c.sample_clamp_indirect = 4.0; S.render.film_transparent = False; S.render.image_settings.color_mode = 'RGB'; S.camera.data.clip_start = .01; S.camera.data.clip_end = 2e5; env(); snow = V.snow_mat(); g = np.random.default_rng(4)
    def grid(x0, x1, y0, y1, nx, ny, f, m, px=1): X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); return bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m)
    grid(-2.4, 2.4, -4.5, 3.0, 1400, 2000, ground, snow); far = lambda x, y: ground(x, y) - .02 - .25 * ((np.abs(x) < 2.25) & (y > -4.35) & (y < 2.85)); grid(-30, 30, -12, 34, 700, 560, far, snow)
    # море хмар і вершини, що стирчать з нього
    cm = bl.mat('cloud', (.90, .90, .92), 1.0); cm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0; cb = cm.node_tree.nodes['Principled BSDF']; cb.inputs['Emission Color'].default_value = (1, .66, .50, 1); cb.inputs['Emission Strength'].default_value = .10; hazy(cm, 20000., (1.05, .66, .44))
    def sea(r, a): x, y = r * np.sin(a), r * np.cos(a); b = fbm(x / 900, y / 900 + 50, 5, 3); d = fbm(x / 190 + 7, y / 190, 5, 5); return x, y, -330 + 95 * (b - .5) * 2 + 60 * (1 - np.abs(2 * d - 1)) ** 1.5 + 22 * (fbm(x / 45, y / 45, 4, 8) - .5)
    R, A = np.meshgrid(np.geomspace(260, 60000, 900), np.radians(np.linspace(-34, 34, 800)), indexing='ij'); x, y, z = sea(R, A); bl.mesh('sea', np.stack([x, y, z - R ** 2 / 1.5e7], -1).reshape(-1, 3), bl.grid_faces(900, 800), None, True, cm)
    sm = bl.mat('fsnow', (.80, .84, .92), .8); hazy(sm)
    def peaks(x, y): q = 1 - np.abs(2 * fbm(x / 2600 + 3.3, y / 2600 + 8, 6, 11) - 1); q2 = 1 - np.abs(2 * fbm(x / 700 + 1, y / 700, 5, 12) - 1); d = np.hypot(x, y); return -900 + (1500 * q ** 2.2 + 330 * q ** 1.5 * q2) * np.clip((d - 2200) / 3000, 0, 1) * (1 - .80 * np.exp(-((np.degrees(np.arctan2(x, y)) + 6) / 13) ** 2)) - d ** 2 / 1.5e7
    R, A = np.meshgrid(np.geomspace(2200, 30000, 700), np.radians(np.linspace(-34, 34, 900)), indexing='ij'); x, y = R * np.sin(A), R * np.cos(A); bl.mesh('pk', np.stack([x, y, peaks(x, y)], -1).reshape(-1, 3), bl.grid_faces(700, 900), None, True, sm)
    # людина
    C = {n: cloth(n, q) for n, q in (('coat', (.16, .035, .022)), ('hood', (.13, .028, .018)), ('pants', (.020, .022, .028)), ('boots', (.050, .032, .018)), ('head', (.30, .17, .12)), ('hat', (.030, .045, .085)), ('pack', (.045, .060, .045)), ('glove', (.020, .018, .020)))}; a = math.radians(-4); z0 = float(ground(np.array([0.]), np.array([0.]))[0]) - .02
    for k, (v, t) in folk.adult(.0036).items(): q = v * 1.80; cs, sn = math.cos(a), math.sin(a); bl.mesh(k, np.stack([q[:, 0] * cs + q[:, 1] * sn, -q[:, 0] * sn + q[:, 1] * cs, z0 + q[:, 2]], 1), t, None, True, C[k])
    # стовп: сіре вивітрене дерево, сніг на маківці, два годинники
    wd = bl.mat('old', (.20, .15, .11), .8); tc = bl.node(wd, 'ShaderNodeTexCoord'); mp = bl.node(wd, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (38, 38, 1.6); nz = bl.node(wd, 'ShaderNodeTexNoise', Scale=1.0, Detail=8.0, Roughness=.65); rp = bl.node(wd, 'ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .32; rp.color_ramp.elements[0].color = (.035, .024, .016, 1); rp.color_ramp.elements[1].position = .68; rp.color_ramp.elements[1].color = (.30, .225, .165, 1); bp = bl.node(wd, 'ShaderNodeBump', Strength=.7, Distance=.006); bl.link(wd, tc.outputs['Object'], mp.inputs[0]); bl.link(wd, mp.outputs[0], nz.inputs['Vector']); bl.link(wd, nz.outputs[0], rp.inputs[0]); bl.link(wd, rp.outputs[0], wd.node_tree.nodes['Principled BSDF'].inputs['Base Color']); bl.link(wd, nz.outputs[0], bp.inputs['Height']); bl.link(wd, bp.outputs[0], wd.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    o = bl.box('post', (.105, .105, 2.35), (PX, PY + .09, .80), wd, None, .012); bl.lathe('capsnow', [(0, .085), (.03, .08), (.062, .055), (.074, .018), (.066, -.005), (0, -.005)], 48, snow).location = (PX, PY + .09, 1.975)
    U = []
    for z, s0 in ((ZL, 0.0), (ZU, 0.0)): r, u = HD.make(10, 9); r.scale = (RC,) * 3; r.location = (PX, PY, z); U.append((u, s0))
    sd = (math.sin(math.radians(-7)), math.cos(math.radians(-7)), math.tan(math.radians(3.2))); bl.sun(sd, 5.0, (1, .62, .32), .6); bl.sun((.5, -1, .55), .55, (1, .80, .66), 50)      # Сонце й м'який відсвіт неба за спиною
    for m_ in (cm, sm): m_.cycles.emission_sampling = 'NONE'
    bake(); bl.S.world.cycles.sampling_method = 'NONE'; return U
def cam(t):
    z = pk(t, ((0, .255), (.75, .30), (2.35, 1.63), (3.2, 1.66), (6.4, 1.52), (15, 1.60))); d = pk(t, ((0, .46), (.8, .54), (1.6, 1.15), (2.5, 1.25), (3.3, 1.75), (6.4, 5.0), (15, 5.9))); x = pk(t, ((0, PX - .01), (.9, PX - .03), (2.5, .30), (3.4, .28), (6.4, .22), (15, .20))); yaw = pk(t, ((0, 3), (.9, 0), (2.5, 1), (6.4, -1.0), (15, -1.0))); p = pk(t, ((0, 1), (1.4, 1), (2.5, 0), (4, -2), (6.4, -3.2), (15, -3.4)))
    y, q = math.radians(yaw), math.radians(p); return (x, PY - .05 - d, z), (math.sin(y) * math.cos(q), math.cos(y) * math.cos(q), math.sin(q)), 45.0, d
def pose(t, U):
    o, f, fv, d = cam(t); bl.setcam(o, f, (0, 0, 1), fv); q = bl.S.camera.data; q.dof.use_dof = True; q.dof.focus_distance = d; q.dof.aperture_fstop = pk(t, ((0, 2.2), (2.5, 1.2), (3.4, .9), (6.4, .6))); [u(23.0 + t + s0) for u, s0 in U]
def shoot(p): bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p)
if __name__ == '__main__':
    a = sys.argv
    if a[1] in ('test', 'plate'): U = scene(int(a[-2]), int(a[-1])); [(pose(float(t), U), shoot(os.path.join(K, f'{a[1]}_{t}.exr'))) for t in a[2:-2]]
    else:
        D = os.path.join(K, 'exr', 'ver'); os.makedirs(D, exist_ok=True); fr = [f for f in range(round(float(a[2]) * 30), round(float(a[3]) * 30) + 1, int(a[6]) if len(a) > 6 else 1) if not os.path.exists(f'{D}/f_{f:05d}.exr')]
        if fr: U = scene(int(a[4]), int(a[5])); [(pose(f / 30, U), shoot(f'{D}/f_{f:05d}.exr')) for f in fr]

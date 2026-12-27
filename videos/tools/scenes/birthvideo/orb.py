# «Душа» — 3D-куля світла (Blender/Cycles): скляна оболонка з тонкою плівкою, усередині фото, світляні нитки, іскри й шлейф.
import math, os, numpy as np, bpy, bl
from mathutils import Vector, Matrix
def emi(name, col, k):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = k; o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m
def fadeemi(name, c0, c1, k):
    """нитка, що тане вздовж довжини (координата U кривої)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; uv = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); L(uv.outputs['UV'], sx.inputs[0]); cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1); L(sx.outputs[0], cr.inputs[0])
    p = N('ShaderNodeMath'); p.operation = 'SUBTRACT'; p.inputs[0].default_value = 1; L(sx.outputs[0], p.inputs[1]); q = N('ShaderNodeMath'); q.operation = 'POWER'; L(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = 2.3; s = N('ShaderNodeMath'); s.operation = 'MULTIPLY'; L(q.outputs[0], s.inputs[0]); s.inputs[1].default_value = k
    e = N('ShaderNodeEmission'); L(cr.outputs[0], e.inputs[0]); L(s.outputs[0], e.inputs[1]); t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(q.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], o.inputs[0]); return m
def curves(name, paths, radii, mat, parent=None, res=2):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = res; cu.use_fill_caps = True
    for P, r in zip(paths, radii):
        s = cu.splines.new('POLY'); s.points.add(len(P) - 1); s.points.foreach_set('co', np.concatenate([P, np.ones((len(P), 1))], 1).astype(np.float32).ravel()); s.points.foreach_set('radius', np.asarray(r, np.float32))
    cu.materials.append(mat); o = bpy.data.objects.new(name, cu); bl.S.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def wob(t, seed, f=1.0):
    r = np.random.default_rng(seed); return sum(np.sin(np.outer(t * f * (1 + .9 * k), np.ones(3)) + r.uniform(0, 6.3, 3)) * r.uniform(.5, 1, 3) / (1 + k) for k in range(4))
def orb(photo, loc, cam, R=1.0, tail=(-1, 1, .3), light=900.0, L=11.0, bright=1.0, seed=3, trail=True):
    """cam — місце камери (фото дивиться на неї); tail — напрям шлейфу"""
    root = bpy.data.objects.new('orb', None); bl.S.collection.objects.link(root); root.location = loc; root.scale = (R,) * 3; g = np.random.default_rng(seed); f = (Vector(cam) - Vector(loc)).normalized(); rt = Vector((0, 0, 1)).cross(f).normalized(); up = f.cross(rt); B = np.array([list(rt), list(up), list(f)]).T
    # скло
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=80, radius=1.0); s = bpy.context.object; s.parent = root; [setattr(p, 'use_smooth', True) for p in s.data.polygons]; m = bl.mat('glass', (1, .985, .96), .0); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.09
    for k, v in (('Thin Film Thickness', 430.0), ('Thin Film IOR', 1.38), ('Coat Weight', 1.0), ('Coat Roughness', .01), ('Coat IOR', 1.55)):
        if k in b.inputs: b.inputs[k].default_value = v
    s.data.materials.append(m)
    # фото: опукла «лінза» всередині, краї тануть
    n, a = 48, 96; rr = np.linspace(0, 1, n); th = np.linspace(0, 2 * math.pi, a, endpoint=False); RR, TT = np.meshgrid(rr, th, indexing='ij'); rad = .80; X, Y = RR * np.cos(TT) * rad, RR * np.sin(TT) * rad; Z = .30 * np.sqrt(np.clip(1 - (RR * .92) ** 2, 0, 1)) - .02; V = np.stack([X, Y, Z], -1).reshape(-1, 3) @ B.T; UV = np.stack([.5 + .5 * RR * np.cos(TT), .5 + .5 * RR * np.sin(TT)], -1).reshape(-1, 2)
    pm = bpy.data.materials.new('photo'); pm.use_nodes = True; nt = pm.node_tree; nt.nodes.clear(); N = nt.nodes.new; Lk = nt.links.new; im = N('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.abspath(photo)); uv = N('ShaderNodeTexCoord'); Lk(uv.outputs['UV'], im.inputs[0]); vm = N('ShaderNodeVectorMath'); vm.operation = 'DISTANCE'; Lk(uv.outputs['UV'], vm.inputs[0]); vm.inputs[1].default_value = (.5, .5, 0); mr = N('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = .32; mr.inputs[2].default_value = .495; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0; Lk(vm.outputs['Value'], mr.inputs[0])
    e = N('ShaderNodeEmission'); Lk(im.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.05 * bright; t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); Lk(mr.outputs[0], mx.inputs[0]); Lk(t.outputs[0], mx.inputs[1]); Lk(e.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); Lk(mx.outputs[0], o.inputs[0]); bl.mesh('photo', V, bl.grid_faces(n, a, True), UV, True, pm).parent = root
    # світляні нитки всередині оболонки: обтікають фото
    for q, (cnt, col, k, r0) in enumerate(((44, (1, .55, .17), 2.6, .0034), (24, (1, .80, .48), 5.0, .0022), (12, (.40, .66, 1), 2.6, .0026))):
        P_, Rd = [], []
        for i in range(cnt):
            u = np.linspace(0, 1, 90); ax = g.normal(0, 1, 3) * (1, 1, 1.7); ax /= np.linalg.norm(ax); e1 = np.cross(ax, g.normal(0, 1, 3)); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); arc = g.uniform(1.6, 4.6); lat = g.uniform(.0, .75); w = wob(u * 5, int(g.integers(1e9))) * .085; A_ = arc * u; D = (np.cos(A_)[:, None] * e1 + np.sin(A_)[:, None] * e2) * math.sqrt(1 - lat * lat) + ax * lat + w; D /= np.linalg.norm(D, axis=1, keepdims=True); rh = g.uniform(.80, .965) + .02 * np.sin(u * 9 + i); vis = np.clip((np.hypot(D[:, 0], D[:, 1]) - .70) / .18, 0, 1); vis = np.where(D[:, 2] > 0, vis * vis * (3 - 2 * vis), .8); D = D @ B.T
            P_.append(D * rh[:, None]); Rd.append(r0 * g.uniform(.5, 1.5) * np.sin(math.pi * u) ** .7 * vis + 6e-5)
        curves(f'fil{q}', P_, Rd, emi(f'fil{q}', col, k * bright), root)
    # іскри
    sm = [bl.lathe('sp', [(0, -1), (.7, -.7), (1, 0), (.7, .7), (0, 1)], 8, emi(f'sp{q}', c, k * bright)) for q, (c, k) in enumerate((((1, .66, .28), 9), ((1, .90, .74), 14), ((.55, .78, 1), 8)))]; [setattr(o, 'location', (0, -9000, 0)) for o in sm]; td = np.asarray(tail, float); td /= np.linalg.norm(td)
    def spark(p, sz): o = bpy.data.objects.new('s', sm[g.integers(3)].data); bl.S.collection.objects.link(o); o.parent = root; o.location = p; o.scale = (sz,) * 3
    for i in range(260): d = g.normal(0, 1, 3); d /= np.linalg.norm(d); spark(d * (1.02 + g.exponential(.16)), .0035 * g.uniform(.5, 2.2))
    if trail:      # шлейф: сотні ниток, що закручуються й тануть
        e1 = np.cross(td, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(td, e1)
        for q, (cnt, c0, c1, k, r0) in enumerate(((130, (1, .58, .20), (1, .20, .03), 1.15, .0042), (85, (1, .82, .52), (1, .42, .10), 2.4, .0024), (40, (.50, .72, 1), (.16, .26, 1), 1.5, .0032))):
            P_, Rd = [], []
            for i in range(cnt):
                u = np.linspace(0, 1, 120); ln = L * g.uniform(.12, 1) ** 1.3; a0 = g.uniform(0, 6.283); r1 = g.uniform(.35, .98); tw = g.uniform(1.2, 2.6); rad = r1 * (1 - .80 * u ** .6) + .10 * u + .70 * u ** 1.5; an = a0 + tw * u * 2.2; back = math.sqrt(max(0, 1 - r1 * r1)) * .9; w = wob(u * 6, int(g.integers(1e9))) * (.02 + .16 * u)[:, None]; P = td * (back + ln * u)[:, None] + e1 * (rad * np.cos(an))[:, None] + e2 * (rad * np.sin(an))[:, None] + w + np.array([0, 0, .10]) * (ln * u * u)[:, None] * .5; P_.append(P); Rd.append(r0 * g.uniform(.5, 1.6) * (1 - u) ** .8 + 2e-4)
            curves(f'tr{q}', P_, Rd, fadeemi(f'tr{q}', c0, c1, k * bright), root)
        for i in range(1500): u = g.random() ** 1.5; r_ = (.95 - .6 * u ** .5 + .6 * u) * abs(g.normal(0, .6)); an = g.uniform(0, 6.283); spark(td * (.6 + L * 1.05 * u) + e1 * r_ * math.cos(an) + e2 * r_ * math.sin(an) + np.array([0, 0, .05 * L * u * u]), .0048 * g.uniform(.3, 2.2) * (1 - .75 * u))
    if light: l = bpy.data.lights.new('orb', 'POINT'); l.energy = light * R * R; l.color = (1, .66, .32); l.shadow_soft_size = .9 * R; o = bpy.data.objects.new('orbl', l); bl.S.collection.objects.link(o); o.location = loc; o.visible_camera = o.visible_transmission = o.visible_glossy = False; s.visible_shadow = False
    return root
def world_img(path, k=1.0):
    im = bpy.data.images.load(os.path.abspath(path)); im.colorspace_settings.name = 'Non-Color'; nt = bl.S.world.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = im; nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = k

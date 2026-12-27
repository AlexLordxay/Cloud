# «Душа» — жива 3D-куля світла для відео: скло з тонкою плівкою, фото, нитки світла, шлейф і іскри; усе рухається з часом.
import math, os, numpy as np, bpy, bl
from mathutils import Vector, Matrix
import orb as O
def nz(t, sd): return np.sin(t * sd[..., 0] + sd[..., 1]) * .6 + np.sin(t * sd[..., 0] * 1.93 + sd[..., 2]) * .4
s_op = .82
def strandmat(name, c0, c1, k, power, flow):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    def math_(op, a, b=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    h = N('ShaderNodeHairInfo'); u, rnd = h.outputs['Intercept'], h.outputs['Random']; cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1); L(u, cr.inputs[0]); fd = math_('POWER', math_('SUBTRACT', 1.0, u), power) if power else None
    tv = N('ShaderNodeValue'); tv.name = 'TIME'; tn = N('ShaderNodeTexNoise'); tn.noise_dimensions = '1D'; tn.inputs['Scale'].default_value = 1.0; tn.inputs['Detail'].default_value = 2.0; L(math_('SUBTRACT', math_('ADD', math_('MULTIPLY', u, flow), math_('MULTIPLY', rnd, 91.0)), tv.outputs[0]), tn.inputs['W']); pu = math_('ADD', .30, math_('MULTIPLY', math_('POWER', math_('MULTIPLY', tn.outputs[0], 1.75), 4.0), 1.1))
    gain = N('ShaderNodeValue'); gain.name = 'GAIN'; gain.outputs[0].default_value = 1; s = math_('MULTIPLY', math_('MULTIPLY', pu, k), gain.outputs[0]); s = math_('MULTIPLY', s, fd) if fd else s
    e = N('ShaderNodeEmission'); L(cr.outputs[0], e.inputs[0]); L(s, e.inputs[1]); t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(math_('MULTIPLY', fd, .9) if fd else math_('ADD', s_op, 0.0), mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], o.inputs[0]); return m
class Strands:
    def __init__(s, name, n, m, mat, parent):
        s.n, s.m = n, m; hc = bpy.data.hair_curves.new(name); hc.add_curves([m] * n); s.hc = hc; hc.materials.append(mat); s.ob = bpy.data.objects.new(name, hc); bl.S.collection.objects.link(s.ob); s.ob.parent = parent
        if 'radius' not in hc.attributes: hc.attributes.new('radius', 'FLOAT', 'POINT')
    def set(s, P, R): s.hc.position_data.foreach_set('vector', P.astype(np.float32).ravel()); s.hc.attributes['radius'].data.foreach_set('value', np.broadcast_to(R, P.shape[:2]).astype(np.float32).ravel()); s.hc.update_tag()
class Sparks:
    OV = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); OF = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    def __init__(s, name, n, mat, parent): s.n = n; F = (s.OF[None] + 6 * np.arange(n)[:, None, None]).reshape(-1, 3); s.ob = bl.mesh(name, np.zeros((6 * n, 3)), F, None, False, mat); s.ob.parent = parent
    def set(s, P, sz): V = (P[:, None] + s.OV[None] * sz[:, None, None]).reshape(-1, 3); s.ob.data.vertices.foreach_set('co', V.astype(np.float32).ravel()); s.ob.data.update()
class Orb:
    def __init__(s, photo, light=0.0, L=14.0, seed=3, bright=1.0):
        g = np.random.default_rng(seed); s.L = L; s.root = bpy.data.objects.new('orb', None); bl.S.collection.objects.link(s.root); s.bright = bright; s.mats = []; s.soul = None; back = not photo      # без фото всередині — душа (soul.py)
        if back: import soul as SO; photo = SO.cosmos()
        bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=1.0); gl = bpy.context.object; gl.parent = s.root; [setattr(p, 'use_smooth', True) for p in gl.data.polygons]; m = bl.mat('glass', (1, .985, .96), .0); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.09
        for k, v in (('Thin Film Thickness', 430.0), ('Thin Film IOR', 1.38), ('Coat Weight', 1.0), ('Coat Roughness', .01), ('Coat IOR', 1.55)):
            if k in b.inputs: b.inputs[k].default_value = v
        gl.data.materials.append(m); gl.visible_shadow = False
        # фото — опукла лінза, край тане; своя вісь, щоб завжди дивилася на глядача
        n, a = 48, 96; RR, TT = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 2 * math.pi, a, endpoint=False), indexing='ij'); V = np.stack([RR * np.cos(TT) * .80, RR * np.sin(TT) * .80, (-.30 - .12 * (1 - RR ** 2) if back else .30 * np.sqrt(np.clip(1 - (RR * .92) ** 2, 0, 1)) - .02)], -1).reshape(-1, 3); UV = np.stack([.5 + .5 * RR * np.cos(TT), .5 + .5 * RR * np.sin(TT)], -1).reshape(-1, 2)
        pm = bpy.data.materials.new('photo'); pm.use_nodes = True; nt = pm.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new; im = N('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.abspath(photo)); uv = N('ShaderNodeTexCoord'); K(uv.outputs['UV'], im.inputs[0]); vm = N('ShaderNodeVectorMath'); vm.operation = 'DISTANCE'; K(uv.outputs['UV'], vm.inputs[0]); vm.inputs[1].default_value = (.5, .5, 0); mr = N('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = .33; mr.inputs[2].default_value = .495; mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0; K(vm.outputs['Value'], mr.inputs[0])
        e = N('ShaderNodeEmission'); K(im.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.08 * bright; s.photo_e = e.inputs[1]; t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); K(mr.outputs[0], mx.inputs[0]); K(t.outputs[0], mx.inputs[1]); K(e.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); K(mx.outputs[0], o.inputs[0]); s.ph = bl.mesh('photo', V, bl.grid_faces(n, a, True), UV, True, pm); s.ph.parent = s.root
        if back: s.soul = SO.Soul(s.root)
        # нитки в оболонці
        s.fil = []
        for q, (cnt, c0, c1, k, r0) in enumerate(((58, (1, .55, .17), (1, .40, .10), 3.4, .0036), (30, (1, .82, .50), (1, .66, .30), 6.5, .0024), (16, (.40, .66, 1), (.60, .55, 1), 3.4, .0028))):
            ax = g.normal(0, 1, (cnt, 3)) * (1, 1, 1.7); ax /= np.linalg.norm(ax, axis=1, keepdims=True); e1 = np.cross(ax, g.normal(0, 1, (cnt, 3))); e1 /= np.linalg.norm(e1, axis=1, keepdims=True); mt = strandmat(f'fil{q}', c0, c1, k * bright, 0, 6.0); s.mats.append((mt, 1.1)); s.fil.append(dict(S=Strands(f'fil{q}', cnt, 90, mt, s.root), ax=ax, e1=e1, e2=np.cross(ax, e1), arc=g.uniform(1.6, 4.4, cnt), lat=g.uniform(0, .75, cnt), w=g.uniform(-.9, .9, cnt) + np.sign(g.normal(0, 1, cnt)) * .25, r=r0 * g.uniform(.5, 1.5, cnt), rh=g.uniform(.80, .965, cnt), sd=np.stack([g.uniform(2, 8, (cnt, 3)), g.uniform(0, 6.28, (cnt, 3)), g.uniform(0, 6.28, (cnt, 3))], -1)))
        # шлейф
        s.tr = []
        for q, (cnt, c0, c1, k, r0) in enumerate(((210, (1, .58, .20), (1, .20, .03), 1.35, .0040), (140, (1, .82, .52), (1, .42, .10), 2.8, .0023), (70, (.50, .72, 1), (.16, .26, 1), 1.8, .0030))):
            mt = strandmat(f'tr{q}', c0, c1, k * bright, 2.1, 9.0); s.mats.append((mt, 3.2)); s.tr.append(dict(S=Strands(f'tr{q}', cnt, 120, mt, s.root), ln=g.uniform(.12, 1, cnt) ** 1.3, a0=g.uniform(0, 6.283, cnt), r1=g.uniform(.30, .985, cnt), tw=g.uniform(1.2, 2.6, cnt), r=r0 * g.uniform(.5, 1.6, cnt), sd=np.stack([g.uniform(4, 11, (cnt, 3)), g.uniform(0, 6.28, (cnt, 3)), g.uniform(0, 6.28, (cnt, 3))], -1)))
        # іскри: коло кулі й у шлейфі
        s.sp = []
        for q, (cnt, c, k) in enumerate(((900, (1, .62, .24), 10), (620, (1, .88, .70), 16), (420, (.52, .76, 1), 9))): s.sp.append(dict(S=Sparks(f'sp{q}', cnt, O.emi(f'sp{q}', c, k * bright), s.root), ph=g.random(cnt), T=g.uniform(1.6, 4.2, cnt), an=g.uniform(0, 6.283, cnt), rr=np.abs(g.normal(0, .6, cnt)), sz=.0050 * g.uniform(.25, 1.0, cnt) ** 1.6 * 2.2, near=g.random(cnt) < .17, d=(lambda v: v / np.linalg.norm(v, axis=1, keepdims=True))(g.normal(0, 1, (cnt, 3))), k=g.exponential(.16, cnt)))
        s.lt = None
        if light: l = bpy.data.lights.new('orb', 'POINT'); l.color = (1, .66, .32); l.shadow_soft_size = .9; s.lt = bpy.data.objects.new('orbl', l); bl.S.collection.objects.link(s.lt); s.lt.visible_camera = s.lt.visible_transmission = s.lt.visible_glossy = False; s.light = light
    def update(s, t, loc, cam, tail, R=1.0, gain=1.0, light=1.0, tailk=1.0):
        s.root.location = loc; s.root.scale = (R,) * 3; f = (Vector(cam) - Vector(loc)).normalized(); rt = Vector((0, 0, 1)).cross(f).normalized(); up = f.cross(rt); sw = .10 * math.sin(t * 1.1); f2 = (f + rt * sw + up * .05 * math.sin(t * 1.7 + 1)).normalized(); rt2 = Vector((0, 0, 1)).cross(f2).normalized(); up2 = f2.cross(rt2); ro = .045 * math.sin(t * .9); rr_, uu_ = rt2 * math.cos(ro) + up2 * math.sin(ro), up2 * math.cos(ro) - rt2 * math.sin(ro); MF = Matrix([[rr_[i], uu_[i], f2[i], 0] for i in range(3)] + [[0, 0, 0, 1]]); s.ph.matrix_local = MF; B = np.array([list(rt), list(up), list(f)]).T
        for mt, sp in s.mats: n = mt.node_tree.nodes; n['TIME'].outputs[0].default_value = t * sp; n['GAIN'].outputs[0].default_value = gain
        s.photo_e.default_value = 1.08 * s.bright * min(1.6, gain)
        if s.soul: s.soul.update(t, MF, min(1.3, gain))
        u = np.linspace(0, 1, 90)[None]
        for q in s.fil:
            A = q['arc'][:, None] * u + (q['w'] * t)[:, None]; w = nz(u[..., None] * 1.0, q['sd'][:, None, :, :]) * .13 + .05 * np.sin(t * 1.3 + q['sd'][:, None, :, 1]); lat = q['lat'][:, None, None]; D = (np.cos(A)[..., None] * q['e1'][:, None] + np.sin(A)[..., None] * q['e2'][:, None]) * np.sqrt(1 - lat * lat) + q['ax'][:, None] * lat + w; D /= np.linalg.norm(D, axis=-1, keepdims=True); vis = np.clip((np.hypot(D[..., 0], D[..., 1]) - .70) / .18, 0, 1); vis = np.where(D[..., 2] > 0, vis * vis * (3 - 2 * vis), .8); rh = q['rh'][:, None] + .02 * np.sin(u * 9 + q['sd'][:, 0, 1][:, None]); q['S'].set((D @ B.T) * rh[..., None], q['r'][:, None] * np.sin(math.pi * u) ** .7 * vis + 6e-5)
        td = np.asarray(tail, float); td /= np.linalg.norm(td); e1 = np.cross(td, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(td, e1); u = np.linspace(0, 1, 120)[None]
        for q in s.tr:
            ln = (s.L * q['ln'] * tailk * (1 + .10 * np.sin(t * 2.1 + q['a0'])))[:, None]; r1 = q['r1'][:, None]; rad = r1 * (1 - .80 * u ** .6) + .10 * u + .70 * u ** 1.5; an = q['a0'][:, None] + q['tw'][:, None] * u * 2.2 - t * .55; back = np.sqrt(np.clip(1 - r1 * r1, 0, 1)) * .9; w = nz(u[..., None] - t * .22, q['sd'][:, None, :, :]) * (.02 + .20 * u)[..., None]; P = td * (back + ln * u)[..., None] + e1 * (rad * np.cos(an))[..., None] + e2 * (rad * np.sin(an))[..., None] + w; q['S'].set(P, q['r'][:, None] * (1 - u) ** .8 * np.clip(u / .03, .25, 1) + 1e-4)
        for q in s.sp:
            u = (q['ph'] + t / q['T']) % 1.0; k = u ** 1.4; r_ = (.95 - .6 * k ** .5 + .75 * k) * q['rr'] * 1.1; an = q['an'] - t * .7 + 2 * k; P = td * (.55 + s.L * 1.05 * k * tailk)[:, None] + e1 * (r_ * np.cos(an))[:, None] + e2 * (r_ * np.sin(an))[:, None]; c, sn = math.cos(t * .5), math.sin(t * .5); d = q['d'] * np.array([1, 1, 1.0]); d = np.stack([d[:, 0] * c - d[:, 1] * sn, d[:, 0] * sn + d[:, 1] * c, d[:, 2]], 1); P = np.where(q['near'][:, None], d * (1.03 + q['k'] * (1 + .4 * np.sin(t * 2 + q['an'])))[:, None], P); fz = np.where(q['near'], .7 + .3 * np.sin(t * 5 + q['an'] * 3), np.sin(np.pi * np.clip(u, 0, 1)) ** .5 * (1 - .7 * k)); q['S'].set(P, q['sz'] * np.clip(fz, .02, 1) * min(1.0, gain + .2))
        if s.lt: s.lt.location = loc; s.lt.data.energy = s.light * light * R * R

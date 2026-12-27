# Blender-частина «Твого польоту»: куля, крига кілець, рельєф Місяця, будинок. З videos/tools:
#   python3 b3d.py <hook|neptune|saturn|jupiter|mars|moon|earth|house> [t0 t1] [spp] [%]   -> work/birthvideo/exr/<сцена>/f_%05d.exr (готові пропускаються)
#   python3 b3d.py still [spp] [%]          нерухомий будинок із засвіченим вікном
import os, sys, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, orb as O, orb3, rig as G
from rig import nrm, sm
from mathutils import Matrix, Vector
WK = 'work/birthvideo'; a = sys.argv; name = a[1]
def setup(spp, res): bl.init(spp, res); S = bl.S; c = S.cycles; c.max_bounces = 10; c.transmission_bounces = 8; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 5; c.sample_clamp_direct = 0; big = name in ('still', 'dark'); c.denoising_quality = 'HIGH' if big else 'BALANCED' if name in ('house', 'moon', 'saturn') else 'FAST'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL' if big or name in ('house', 'moon', 'saturn') else 'RGB'; c.denoising_prefilter = 'ACCURATE' if big else 'NONE'; return S
def ice():
    """крижані брили кілець: точки з екземплярами (Geometry Nodes), щокадру летять уздовж шлейфу й повертаються по колу"""
    g = np.random.default_rng(7); m = bl.mat('ice', (.70, .70, .72), .45); b = m.node_tree.nodes['Principled BSDF']; n = bl.node(m, 'ShaderNodeTexNoise', Scale=2.6, Detail=10.0, Roughness=.62); bl.link(m, bl.node(m, 'ShaderNodeTexCoord').outputs['Object'], n.inputs['Vector']); bp = bl.node(m, 'ShaderNodeBump', Strength=.8, Distance=.25); bl.link(m, n.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], b.inputs['Normal']); cr = bl.node(m, 'ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .30; cr.color_ramp.elements[1].position = .62; cr.color_ramp.elements[0].color = (.34, .30, .27, 1); cr.color_ramp.elements[1].color = (.80, .80, .82, 1); bl.link(m, n.outputs[0], cr.inputs[0]); bl.link(m, cr.outputs[0], b.inputs['Base Color'])
    col = bpy.data.collections.new('src'); 
    for k in range(9):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5 if k < 5 else 4, radius=1); q = bpy.context.object; V = np.array([v.co for v in q.data.vertices]); w = np.zeros(len(V))
        for j in range(11): d = nrm(g.normal(0, 1, 3)); w = np.minimum(w, -(np.maximum(V @ d - g.uniform(.42, .85), 0)) * .95)
        for fr, am in ((2.1, .12), (4.7, .055), (10.0, .026)): A = g.normal(0, fr, (3, 3)); w += am * np.sin(V @ A + g.uniform(0, 6, 3)).sum(1) / 1.7
        V = V * (1 + w)[:, None] * g.uniform(.62, 1.15, 3); q.data.vertices.foreach_set('co', V.astype(np.float32).ravel()); q.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in q.data.polygons]; bpy.context.scene.collection.objects.unlink(q); col.objects.link(q)
    N = 60000; ph = g.random((N, 2)); z = -3.62 + g.normal(0, .15, N); sz = np.clip(g.lognormal(-3.15, .80, N), .012, .42); rot = g.uniform(0, 6.28, (N, 3)); sp = g.normal(0, .5, (N, 3)); ix = g.integers(0, 9, N); me = bpy.data.meshes.new('pts'); me.from_pydata([(0, 0, 0)] * N, [], []); o = bpy.data.objects.new('pts', me); bl.S.collection.objects.link(o)
    for nm, ty, v in (('sz', 'FLOAT', sz), ('ix', 'INT', ix)): me.attributes.new(nm, ty, 'POINT').data.foreach_set('value', v.astype(np.float32 if ty == 'FLOAT' else np.int32))
    me.attributes.new('rt', 'FLOAT_VECTOR', 'POINT'); gn = bpy.data.node_groups.new('g', 'GeometryNodeTree'); gn.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); gn.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); Nn = gn.nodes.new; L = gn.links.new; gi, go = Nn('NodeGroupInput'), Nn('NodeGroupOutput'); iop = Nn('GeometryNodeInstanceOnPoints'); ci = Nn('GeometryNodeCollectionInfo'); ci.inputs[0].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    def at(nm, ty): q = Nn('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs[0].default_value = nm; return q.outputs[0]
    L(gi.outputs[0], iop.inputs['Points']); L(ci.outputs[0], iop.inputs['Instance']); iop.inputs['Pick Instance'].default_value = True; L(at('ix', 'INT'), iop.inputs['Instance Index']); L(at('sz', 'FLOAT'), iop.inputs['Scale']); e2r = Nn('FunctionNodeEulerToRotation'); L(at('rt', 'FLOAT_VECTOR'), e2r.inputs[0]); L(e2r.outputs[0], iop.inputs['Rotation']); L(iop.outputs[0], go.inputs[0]); md = o.modifiers.new('g', 'NODES'); md.node_group = gn; X0, X1, Y0, Y1 = -40., 40., -7., 78.
    def upd(t):
        _, d = G.orb(21.6); v = nrm((d[0], d[1], 0)) * G.SPEED; x = (ph[:, 0] * (X1 - X0) + v[0] * t) % (X1 - X0) + X0; y = (ph[:, 1] * (Y1 - Y0) + v[1] * t) % (Y1 - Y0) + Y0; p, _ = G.orb(t); k = np.clip((Y1 - y) / 10, 0, 1) * np.clip((y - Y0) / 1.0, 0, 1); near = np.hypot(x - p[0], y - p[1]) < 1.7; zz = z - np.where(near, np.clip(sz - .10, 0, 1) * 1.6, 0); me.vertices.foreach_set('co', np.stack([x, y, zz], 1).astype(np.float32).ravel()); me.attributes['rt'].data.foreach_set('vector', (rot + sp * t).astype(np.float32).ravel()); me.attributes['sz'].data.foreach_set('value', (sz * k * (1 + np.maximum(y, 0) / 110)).astype(np.float32)); me.update()
    bl.sun(nrm((.93, .02, .27)), 2.3, (1, .96, .91), .06); return upd
def moon():
    """рельєф Місяця (LOLA, 64 точки на градус) + дрібні кратери; поверхня летить під кулею"""
    from scipy.ndimage import map_coordinates
    R = 300.0; GZ = -3.25; YC = 10.0; dm = np.load('work/moon/ldem64.npy', mmap_mode='r'); h, w = dm.shape; site = (-40.0, -4.0); _, d = G.orb(37.7); v = nrm((d[0], d[1], 0)); q = np.array([-v[1], v[0], 0]); la, lo = map(math.radians, site); up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]); no = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)]); ea = np.cross(no, up); M = np.outer(ea, (1, 0, 0)) + np.outer(no, (0, 1, 0)) + np.outer(up, (0, 0, 1))
    n1, n2 = 2500, 1500; s = np.linspace(-52, 58, n1) if 0 else np.linspace(-66, 62, n1); c = np.linspace(-36, 52, n2); Sg, Cg = np.meshgrid(s / R, c / R, indexing='ij'); D = np.cos(Cg)[..., None] * (np.sin(Sg)[..., None] * v + np.cos(Sg)[..., None] * np.array([0, 0, 1.0])) + np.sin(Cg)[..., None] * q; W = D @ M.T; lat = np.degrees(np.arcsin(np.clip(W[..., 2], -1, 1))); lon = np.degrees(np.arctan2(W[..., 1], W[..., 0])); y = (90 - lat) / 180 * h - .5; x = (lon + 180) / 360 * w - .5; y0, y1, x0, x1 = int(y.min()) - 4, int(y.max()) + 5, int(x.min()) - 4, int(x.max()) + 5; sub = np.asarray(dm[y0:y1, x0:x1], np.float32); z = map_coordinates(sub, [y - y0, x - x0], order=3, mode='nearest'); z = z - np.median(z); H_ = z / 1737400.0 * R * 1.25
    g = np.random.default_rng(3); ds, dc = s[1] - s[0], c[1] - c[0]        # дрібні кратери, яких не видно в даних
    for i in range(5200):
        r = .10 * (1 - g.random()) ** -.62; r = min(r, .75); cs, cc = g.uniform(s[0], s[-1]), g.uniform(c[0], c[-1]); i0, i1 = int((cs - 2.2 * r - s[0]) / ds), int((cs + 2.2 * r - s[0]) / ds) + 2; j0, j1 = int((cc - 2.2 * r - c[0]) / dc), int((cc + 2.2 * r - c[0]) / dc) + 2; i0, j0 = max(i0, 0), max(j0, 0); i1, j1 = min(i1, n1), min(j1, n2)
        if i1 - i0 < 3 or j1 - j0 < 3: continue
        rr = np.hypot(s[i0:i1, None] - cs, c[None, j0:j1] - cc) / r; dp = r * g.uniform(.10, .24); H_[i0:i1, j0:j1] += np.where(rr < 1, dp * (rr ** 2.6 - 1) + dp * .28, dp * .28 * np.exp(-(rr - 1) / .28))
    V = D * (R + H_)[..., None]; UV = np.stack([(lon + 180) / 360, (lat + 90) / 180], -1).reshape(-1, 2); mt = bl.moon_mat('color16k.jpg', .92, 5.5); o = bl.mesh('moon', V.reshape(-1, 3), bl.grid_faces(n1, n2), UV, True, mt); bl.sun(nrm((-.90, .28, .31)), 3.4, (1, .97, .92), .53); bl.bg(.3, .45, .9, .010); k = float(np.interp(0, s, H_[:, int((0 - c[0]) / dc)])); ax = Vector(np.cross((0, 0, 1), v))
    def upd(t): th = (t - 37.7) * G.SPEED * .92 / R; o.matrix_world = Matrix.Translation((0, YC, GZ - R)) @ Matrix.Rotation(th, 4, ax)
    return upd
def roi(S, q, r, fov, vis=True):      # рахувати лише лінзу з фото
    from bpy_extras.object_utils import world_to_camera_view as W2C; bpy.context.view_layer.update(); x, y, z = W2C(S, S.camera, Vector(tuple(q))); hy = (.72 if G.CFG['photo'] else .99) * r / z / (2 * math.tan(math.radians(fov) / 2)); hx = hy * 1920 / 1080; b = (max(0, x - hx), min(1, x + hx), max(0, y - hy), min(1, y + hy))
    if not vis or z <= 0 or b[1] - b[0] < .01 or b[3] - b[2] < .01: return False
    R = S.render; R.use_border = True; R.use_crop_to_border = False; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = b; return True
def main():
    if name in ('still', 'dark'): rng = [G.T_IN + 3.5 if name == 'still' else 46.0]; spp, res = (int(a[2]) if len(a) > 2 else 64), (int(a[3]) if len(a) > 3 else 100)
    else:
        t0, t1 = (float(a[2]), float(a[3])) if len(a) > 3 else G.span(name); spp, res = int(a[4]) if len(a) > 4 else 12, int(a[5]) if len(a) > 5 else 72; t0, t1 = (47.2, 52.75) if name == 'house' and t1 - t0 > 1 else (47.2, 51.6) if name == 'horb' else (t0, t1); d = f'{WK}/exr/{name}' + ('_roi' if 'roi' in a else ''); os.makedirs(d, exist_ok=True); rng = [f for f in range(math.floor(t0 * 30), math.ceil(t1 * 30) + 1) if not os.path.exists(f'{d}/f_{f:05d}.exr')]
        if 'rev' in a: rng = rng[::-1]
    if not rng: return
    S = setup(spp, res); upd = None; hs = name in ('house', 'horb', 'still', 'dark'); p = math.radians(G.PITCH)
    if name == 'horb': pass      # лише куля з новим фото, без будинку: швидко міняти людину (film.py вставляє її в house)
    elif hs: import maternity as MT; MT.build((G.HO, None), False); H = MT.H
    else:
        if 'clean' not in a: O.world_img(f'{WK}/env_{name}.exr', 1.0)
        bl.setcam((0, 0, 0), (0, math.cos(p), math.sin(p)), (0, 0, 1), G.FOV)
        cl = 'clean' in a      # лише куля, без криги/поверхні й без її лампи: у лінзі немає зернистих відблисків
        if name == 'saturn' and not cl: upd = ice()
        if name == 'moon' and not cl: upd = moon()
    orb3.s_op = .82 if name == 'hook' else 1.0
    orb = orb3.Orb(G.CFG['photo'], light={'saturn': 2300.0, 'moon': 260.0, 'house': 950.0}.get(name, 0.0) * ('clean' not in a), L=15.0 if not hs else 13.0) if name not in ('still', 'dark') else None
    for f in rng:
        t = f / 30 if name not in ('still', 'dark') else f; out = f'{WK}/house_{name}.exr' if name in ('still', 'dark') else f'{d}/f_{f:05d}.exr'
        if os.path.exists(out) and name not in ('still', 'dark'): continue
        if hs:
            fl, w = G.flash(t), G.win(t)
            if name != 'horb': H['lit'].default_value = 5.5 * w + 16 * fl; [setattr(q, 'default_value', 1.7 * w + 4 * fl) for q in H['cur']]; H['wl'].energy = 420 * w + 1500 * fl
            if name in ('still', 'dark'): S.render.resolution_x, S.render.resolution_y = 1350, 2400; q = G.HL + np.array([0, 0, -.6]) - G.HO; bl.setcam(tuple(G.HO), tuple(q), (0, 0, 1), 61.5)
            else: bl.setcam(tuple(G.HO), tuple(G.house_look(t) - G.HO), (0, 0, 1), G.house_fov(t)); q, dr, r, g = G.house_orb(t); orb.root.hide_render = False; vis = g > .01; [setattr(c_, 'hide_render', not vis) for c_ in orb.root.children]; orb.update(t, tuple(q), tuple(G.HO), dr, r, max(g, .02), g, 1 - .35 * sm((t - 50.4) / .9))
            if name == 'horb' and 'full' not in a and not roi(S, q, r, G.house_fov(t), vis): continue
        else: q, dr = G.orb(t); orb.update(t, tuple(q), (0, 0, 0), dr, 1.0, 1.0, 1.0, 1.0)
        if 'roi' in a and not roi(S, q, 1.0, G.FOV): continue
        if upd: upd(t)
        S.render.filepath = os.path.abspath(out[:-4] + f'.part{os.getpid()}.exr'); bpy.ops.render.render(write_still=True); os.replace(out[:-4] + f'.part{os.getpid()}.exr', out)
main()

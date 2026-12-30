# Крижані пластинки «діамантового пилу» зблизька (Blender/Cycles, лід n = 1,31). З videos/tools:
#   kryha.py pyl <t0> <t1> <spp> <res%> [крок]   політ серед пластинок, 11,9…20,6 с -> work/threesuns/exr/pyl/f_%05d.exr
#   kryha.py odna <t0> <t1> <spp> <res%> [крок]  одна пластинка-призма, 20,2…25,3 с  -> exr/odna
#   kryha.py test <pyl|odna> <t> <out.exr> <spp> <res%>
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl
from mathutils import Vector, Euler
import kcam as C
K = os.path.join(HERE, '..', '..', 'work', 'threesuns')
def env(n='odna'):
    a = np.load(os.path.join(K, 'env_p.npy' if n == 'pyl' else 'env_o.npy')); h, w = a.shape[:2]; im = bpy.data.images.new('env', w, h, float_buffer=True, alpha=False); q = np.ones((h, w, 4), np.float32); q[..., :3] = a[::-1]; im.pixels.foreach_set(q.ravel()); N = bl.S.world.node_tree; t = N.nodes.new('ShaderNodeTexEnvironment'); t.image = im; t.interpolation = 'Cubic'; N.links.new(t.outputs[0], N.nodes['Background'].inputs[0]); N.nodes['Background'].inputs[1].default_value = 1.0
    tc = N.nodes.new('ShaderNodeTexCoord'); mp = N.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, 0); N.links.new(tc.outputs['Generated'], mp.inputs[0]); N.links.new(mp.outputs[0], t.inputs[0]); return mp
def ice():
    m = bpy.data.materials.new('ice'); m.use_nodes = True; N = m.node_tree; [N.nodes.remove(n) for n in list(N.nodes) if n.type == 'BSDF_PRINCIPLED']; g = N.nodes.new('ShaderNodeBsdfGlass'); g.inputs['IOR'].default_value = 1.31; g.inputs['Roughness'].default_value = 0.0; g.inputs['Color'].default_value = (.965, .985, 1, 1); N.links.new(g.outputs[0], N.nodes['Material Output'].inputs[0]); return m
def plate(seed, m, th=.16, k=1.0):
    """шестикутна пластинка: фаски, рубчики-сектори й кільця росту (справжні пластинки мають такий малюнок), радіус 1"""
    g = np.random.default_rng(seed); nr, na = 46, 6 * 28; e = 1 + g.normal(0, .012, 6); R = np.linspace(0, 1, nr) ** .92; a = np.arange(na) / na * 2 * math.pi; hx = math.cos(math.pi / 6) / np.cos((a + math.pi / 6) % (math.pi / 3) - math.pi / 6); sec = (a // (math.pi / 3)).astype(int); loc = np.abs((a + 1e-9) % (math.pi / 3) - math.pi / 6) / (math.pi / 6)      # 0 — середина грані, 1 — вершина
    hx = hx * (e[sec] * .5 + e[(sec + 1) % 6] * .5); rings = np.sort(g.uniform(.18, .92, g.integers(3, 6))); w = g.uniform(.006, .016, len(rings)); hr = g.choice((-1, 1), len(rings)) * g.uniform(.5, 1, len(rings)) * .040
    r = R[:, None]; z = sum(h * (1 / (1 + np.exp(-(r - q) / s))) for q, s, h in zip(rings, w, hr)); rib = np.exp(-((1 - loc[None]) * r * 5.2) ** 2) * .042 * np.clip(r * 3, 0, 1) * np.clip((.985 - r) * 12, 0, 1); br = g.uniform(.45, .8); veins = .022 * np.exp(-((loc[None] - .5 * r / br) * 9) ** 2) * (r > .3) * np.clip((.97 - r) * 12, 0, 1); dome = .014 * np.cos(r * 9 + g.uniform(0, 6)); rib, veins, z, dome = rib * k, veins * k, z * k, dome * k; top = th / 2 + z + rib + veins + dome; bev = np.clip((1 - r) / .022, 0, 1); top = top * (1 - (1 - bev) ** 2 * .22)
    X = r * hx[None] * np.cos(a)[None]; Y = r * hx[None] * np.sin(a)[None]; V = [np.stack([X, Y, top], -1).reshape(-1, 3), np.stack([X, Y, -(th / 2) * np.ones_like(X) * (1 - (1 - bev) ** 2 * .22) - .35 * (rib + veins)], -1).reshape(-1, 3)]; F = []; n0 = nr * na
    i, j = np.mgrid[0:nr - 1, 0:na]; q = np.stack([i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j], -1).reshape(-1, 4); F.append(q[:, ::-1]); F.append(q + n0); j = np.arange(na); o = (nr - 1) * na; F.append(np.stack([o + j, n0 + o + j, n0 + o + (j + 1) % na, o + (j + 1) % na], -1)[:, ::-1]); V = np.concatenate(V); F = np.concatenate(F)
    ob = bl.mesh('ice', V, F, None, True, m); b = ob.modifiers.new('w', 'WELD'); b.merge_threshold = 1e-5; s = ob.modifiers.new('e', 'EDGE_SPLIT'); s.split_angle = math.radians(35); return ob
def setup(spp, res, n='odna'):
    bl.init(spp, res); S = bl.S; c = S.cycles; c.max_bounces = 14; c.transmission_bounces = 14; c.glossy_bounces = 8; c.sample_clamp_indirect = 40.0; c.sample_clamp_direct = 0.0; c.adaptive_threshold = .02; S.render.film_transparent = False; S.camera.data.clip_start = .001; S.camera.data.clip_end = 1e4; r = S.render; r.resolution_x, r.resolution_y = 1080, 1920; r.image_settings.color_mode = 'RGB'; c.sample_clamp_indirect = 40.0 if n == 'odna' else 400.0; return env(n)
def motion(o, i, t):
    """плавне падіння плазом із легким похитуванням"""
    p, r, a = C.crystal(i, t); o.location = p; o.rotation_euler = Euler(a, 'XYZ'); o.scale = (r, r, r)
def pose(n, t, O, mp):
    if n == 'pyl': [motion(o, i, t) for i, o in enumerate(O)]
    else: p, r, a = C.odna(t); O[0].location = p; O[0].rotation_euler = Euler(a, 'XYZ'); O[0].scale = (r, r, r); [motion(o, i + 400, t * .6) for i, o in enumerate(O[1:])]
    q = C.cam(n, t); bl.setcam(q[0], q[1], (0, 0, 1), q[2]); d = bl.S.camera.data; d.dof.use_dof = True; d.dof.focus_distance = q[3]; d.dof.aperture_fstop = q[4]; d.dof.aperture_blades = 0; mp.inputs['Rotation'].default_value = (0, 0, math.radians(q[5]))
def build(n):
    m = ice(); src = [plate(s, m, .13 + .05 * (s % 3)) if n == 'odna' else plate(s, m, .085 + .03 * (s % 3), .42) for s in range(7)]; [setattr(o, 'location', (0, -9000, 0)) for o in src]; N = C.NP if n == 'pyl' else 60; O = []
    if n == 'odna': O.append(plate(3, m, .20))
    for i in range(N): o = bpy.data.objects.new('i', src[i % 7].data); bl.S.collection.objects.link(o); [o.modifiers.new(q.name, q.type) for q in src[0].modifiers]; o.modifiers[0].merge_threshold = 1e-5; o.modifiers[1].split_angle = math.radians(35); O.append(o)
    return O
if __name__ == '__main__':
    a = sys.argv; test = a[1] == 'test'; n = a[2] if test else a[1]; fr = [int(round(float(a[3]) * 30))] if test else list(range(int(round(float(a[2]) * 30)), int(round(float(a[3]) * 30)) + 1, int(a[6]) if len(a) > 6 else 1)); D = os.path.join(K, 'exr', n); os.makedirs(D, exist_ok=True); P = {f: a[4] if test else os.path.join(D, f'f_{f:05d}.exr') for f in fr}; fr = [f for f in fr if test or not os.path.exists(P[f])]
    if fr:
        mp = setup(int(a[5] if test else a[4]), int(a[6] if test else a[5]), n); O = build(n)
        for f in fr: pose(n, f / 30, O, mp); bl.S.render.filepath = P[f] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(P[f] + '.part.exr', P[f])

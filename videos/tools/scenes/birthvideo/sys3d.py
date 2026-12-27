# Планети, Сонце, кільця й пояс астероїдів у Blender: python3 scenes/birthvideo/sys3d.py <a|b> m0 m1 spp res%  [крок]  -> work/birthvideo/exr/sys/<a|b>_%05d.exr (номер = m·30)
import os, sys, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, sysrig as Y
from mathutils import Vector, Matrix
TX = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'planetarium', 'textures')); FN = dict(Mercury='mercury', Venus='venus_atmosphere', Earth='earth_day', Mars='mars', Jupiter='jupiter', Saturn='saturn', Uranus='uranus', Neptune='neptune')
AX = dict(Mercury=(0, 0, 1), Venus=(.03, 0, 1), Earth=(0, -.40, .92), Mars=(.35, -.25, .9), Jupiter=(.03, .04, 1), Saturn=(.42, .16, .89), Uranus=(.97, .15, .14), Neptune=(.40, -.25, .88))
ATM = dict(Earth=((.30, .58, 1), 1.5), Venus=((1, .82, .52), .9), Mars=((1, .55, .32), .5), Neptune=((.25, .48, 1), .9), Uranus=((.45, .85, 1), .8)); SP = {}
def img(p, nc=False): i = bpy.data.images.load(os.path.join(TX, p)); i.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return i
def sphere(name, R, n=128): bpy.ops.mesh.primitive_uv_sphere_add(segments=n * 2, ring_count=n, radius=R); o = bpy.context.object; o.name = name; [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
def mat(n):
    m = bl.mat('m' + n, rough=.85); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .15 if n != 'Earth' else .35; t = bl.node(m, 'ShaderNodeTexImage', interpolation='Cubic'); t.image = img(FN[n] + '.jpg'); src = t.outputs[0]
    if n in ('Mercury', 'Mars'): nt = bl.node(m, 'ShaderNodeTexImage'); nt.image = img(FN[n] + '_normal.jpg', True); nm = bl.node(m, 'ShaderNodeNormalMap', Strength=1.6); bl.link(m, nt.outputs[0], nm.inputs['Color']); bl.link(m, nm.outputs[0], b.inputs['Normal'])
    if n in ('Uranus', 'Neptune', 'Jupiter', 'Saturn'):      # м'які смуги й дрібна турбулентність, якої не видно в малій карті
        tc = bl.node(m, 'ShaderNodeTexCoord'); mp = bl.node(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, 2.2, 15 if n != 'Uranus' else 6); bl.link(m, tc.outputs['Object'], mp.inputs[0]); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=1.6 / Y.RP[n], Detail=9.0, Roughness=.62, Distortion=.6); bl.link(m, mp.outputs[0], nz.inputs['Vector']); cr = bl.node(m, 'ShaderNodeMapRange'); cr.inputs[1].default_value = .25; cr.inputs[2].default_value = .75; k = {'Uranus': .10, 'Neptune': .30, 'Jupiter': .16, 'Saturn': .12}[n]; cr.inputs[3].default_value = 1 - k; cr.inputs[4].default_value = 1 + k; bl.link(m, nz.outputs[0], cr.inputs[0]); mx = bl.node(m, 'ShaderNodeVectorMath', operation='SCALE'); bl.link(m, src, mx.inputs[0]); bl.link(m, cr.outputs[0], mx.inputs['Scale']); src = mx.outputs[0]
    if n == 'Earth':
        c = bl.node(m, 'ShaderNodeTexImage', interpolation='Cubic'); c.image = img('earth_clouds.png', True); mx = bl.node(m, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[7].default_value = (1, 1, 1, 1); bl.link(m, c.outputs[0], mx.inputs[0]); bl.link(m, src, mx.inputs[6]); src = mx.outputs[2]
        nl = bl.node(m, 'ShaderNodeTexImage'); nl.image = img('earth_night.jpg'); bl.link(m, nl.outputs[0], b.inputs['Emission Color']); H = b.inputs['Emission Strength']; H.default_value = 0.0
    g = bl.node(m, 'ShaderNodeGamma'); g.inputs[1].default_value = dict(Neptune=1.35, Uranus=1.35, Saturn=2.0, Jupiter=1.7, Venus=1.2).get(n, 1.12); bl.link(m, src, g.inputs[0]); bl.link(m, g.outputs[0], b.inputs['Base Color']); return m
def shell(n, R):
    """тонке сяйво атмосфери — лише на денному боці"""
    col, k = ATM[n]; o = sphere('a' + n, R * 1.028, 64); m = bpy.data.materials.new('a' + n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; g = N('ShaderNodeNewGeometry'); sv = N('ShaderNodeCombineXYZ'); sv.name = 'SUN'; d = N('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L(g.outputs['Normal'], d.inputs[0]); L(sv.outputs[0], d.inputs[1]); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = -.25; mr.inputs[2].default_value = .55; L(d.outputs['Value'], mr.inputs[0]); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; f = lw.outputs['Facing']
    cv = N('ShaderNodeValToRGB'); e = cv.color_ramp.elements; e[0].position = .30; e[0].color = (0, 0, 0, 1); e[1].position = .80; e[1].color = (1, 1, 1, 1); q = cv.color_ramp.elements.new(1.0); q.color = (0, 0, 0, 1); L(f, cv.inputs[0]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(cv.outputs[0], mu.inputs[0]); L(mr.outputs[0], mu.inputs[1]); m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L(mu.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = .55; bf = N('ShaderNodeMath'); bf.operation = 'SUBTRACT'; bf.inputs[0].default_value = 1; L(g.outputs['Backfacing'], bf.inputs[1]); m3 = N('ShaderNodeMath'); m3.operation = 'MULTIPLY'; L(m2.outputs[0], m3.inputs[0]); L(bf.outputs[0], m3.inputs[1]); m2 = m3; em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = k; t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(m2.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); ou = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], ou.inputs[0]); o.data.materials.append(m); o.visible_shadow = False; return o, sv
def build():
    S = bl.S; P = {}
    for n in Y.NM:
        e = bpy.data.objects.new('e' + n, None); S.collection.objects.link(e); o = sphere(n, Y.RP[n]); o.data.materials.append(mat(n)); o.parent = e; P[n] = (e, o); e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = Vector(AX[n]).normalized().to_track_quat('Z', 'Y')
        if n in ATM: a, sv = shell(n, Y.RP[n]); a.parent = e; SP[n] = sv
    # кільця Сатурна
    R = Y.RP['Saturn']; nr, na = 60, 256; rr = np.linspace(1.24, 2.27, nr) * R; an = np.linspace(0, 2 * math.pi, na, endpoint=False); V = np.stack([np.outer(rr, np.cos(an)), np.outer(rr, np.sin(an)), np.zeros((nr, na))], -1).reshape(-1, 3); UV = np.stack([np.repeat(np.linspace(0, 1, nr), na), np.full(nr * na, .5)], -1); m = bl.mat('ring', rough=.9); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = 0; t = bl.node(m, 'ShaderNodeTexImage', interpolation='Cubic', extension='EXTEND'); t.image = img('saturn_ring.png'); bl.link(m, t.outputs[0], b.inputs['Base Color']); bl.link(m, t.outputs[1], b.inputs['Alpha']); bl.link(m, t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .10; b.inputs['Subsurface Weight'].default_value = 0; q = bl.mesh('ring', V, bl.grid_faces(nr, na, True), UV, True, m); q.parent = P['Saturn'][0]
    # Місяць біля Землі
    mo = sphere('Moon', .062, 48); mm = bl.mat('mm', rough=1); t = bl.node(mm, 'ShaderNodeTexImage'); t.image = img('moon_2k.jpg'); bl.link(mm, t.outputs[0], mm.node_tree.nodes['Principled BSDF'].inputs['Base Color']); mo.data.materials.append(mm); P['Moon'] = mo
    # пояс астероїдів
    g = np.random.default_rng(23); rock = []
    for k in range(5):
        o = sphere('r%d' % k, 1.0, 40); v = np.array([q.co for q in o.data.vertices]); w = np.ones(len(v))
        for j in range(46): d = g.normal(0, 1, 3); d /= np.linalg.norm(d); fq = 1.5 * 1.09 ** j; w += .16 * (1.5 / fq) ** .85 * np.sin(v @ d * fq + g.uniform(0, 6))
        for _ in range(7): d = g.normal(0, 1, 3); d /= np.linalg.norm(d); w -= .10 * np.exp(-((np.arccos(np.clip(v @ d, -1, 1)) / g.uniform(.18, .5)) ** 4))
        o.data.vertices.foreach_set('co', (v * w[:, None] * g.uniform(.6, 1.2, 3)).astype(np.float32).ravel()); rm = bl.mat('rk%d' % k, (.24, .20, .17), 1.0); rm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .1; o.data.materials.append(rm); o.location = (0, 0, -500); rock.append(o)
    for i in range(2600): r = g.normal(4.32, .17); a = g.uniform(0, 2 * math.pi); q = bpy.data.objects.new('k', rock[i % 5].data); S.collection.objects.link(q); q.location = (r * math.cos(a), r * math.sin(a), g.normal(0, .055)); q.rotation_euler = g.uniform(0, 6, 3); s = 0.0045 * (1 - g.random()) ** -.42; q.scale = (min(s, .019),) * 3
    # Сонце: світить усім однаково (щоб далекі планети було видно)
    su = sphere('Sun', Y.RS); sm_ = bpy.data.materials.new('sun'); sm_.use_nodes = True; nt = sm_.node_tree; nt.nodes.clear(); N = nt.nodes.new; t = N('ShaderNodeTexImage'); t.image = img('sun.jpg'); e = N('ShaderNodeEmission'); e.inputs[1].default_value = 1.15; nt.links.new(t.outputs[0], e.inputs[0]); o = N('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); su.data.materials.append(sm_); su.visible_shadow = False; su.visible_diffuse = False; P['Sun'] = su
    l = bpy.data.lights.new('sl', 'POINT'); l.energy = 100; l.shadow_soft_size = Y.RS * .6; l.color = (1, .955, .88); l.use_nodes = True; nt = l.node_tree; em = next(x for x in nt.nodes if x.type == 'EMISSION'); f = nt.nodes.new('ShaderNodeLightFalloff'); f.inputs[0].default_value = 1.0; nt.links.new(f.outputs['Constant'], em.inputs['Strength']); o = bpy.data.objects.new('sl', l); S.collection.objects.link(o); P['L'] = l; bl.bg(.42, .47, .62, .085); return P
def main():
    a = sys.argv; sg = a[1]; a = a[1:]; m0, m1, spp, res = float(a[1]), float(a[2]), int(a[3]), int(a[4]); st = int(a[5]) if len(a) > 5 else 1; d = 'work/birthvideo/exr/sys'; os.makedirs(d, exist_ok=True); fr = [f for f in range(round(m0 * 30), round(m1 * 30) + 1, st) if not os.path.exists(f'{d}/{sg}_{f:05d}.exr') or 'force' in a]
    if not fr: return
    bl.init(spp, res); c = bl.S.cycles; c.max_bounces = 3; c.transparent_max_bounces = 12; c.denoising_prefilter = 'FAST'; P = build()
    for f in fr:
        m = f / 30; p = Y.pos(m); o, fw = Y.cam(m, sg); bl.setcam(tuple(o), tuple(fw), (0, 0, 1), Y.FOVM)
        for n in Y.NM:
            e, b = P[n]; e.location = p[n]; b.rotation_euler = (0, 0, {'Jupiter': 2.1, 'Earth': 2.6, 'Mars': 1.0}.get(n, .5) + m * {'Jupiter': .16, 'Saturn': .14, 'Earth': .10}.get(n, .06))
            if n in SP: v = Y.nrm(-p[n]); [setattr(SP[n].inputs[i], 'default_value', float(v[i])) for i in range(3)]
        an = 2.2 + m * .06; P['Moon'].location = p['Earth'] + np.array([.52 * math.cos(an), .52 * math.sin(an), .05]); P['Sun'].rotation_euler = (0, 0, m * .05)
        q = f'{d}/{sg}_{f:05d}'; bl.S.render.filepath = os.path.abspath(q + f'.part{os.getpid()}.exr'); bpy.ops.render.render(write_still=True); os.replace(q + f'.part{os.getpid()}.exr', q + '.exr')
if __name__ == '__main__': main()

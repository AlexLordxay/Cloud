# Космонавт каналу в Blender: load('work/spacecold/a0.json', frost=0…1) -> порожній об'єкт-корінь. three (x, y вгору, −z обличчям) -> Blender (x, −z, y): обличчям до +y
import json, base64, os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'events2026', 'd3'))
import bpy, bl
def rest(m): return bl.node(m, 'ShaderNodeAttribute', attribute_name='rest').outputs['Vector']
PARTS = []; VIS = {}; POSE = {}
def pose(path, u):
    """поза між зразками через 1 с (плавно)"""
    if 'f' not in POSE: n = sum(p[3] for p in PARTS); POSE['f'] = np.memmap(path.replace('.json', '.f32'), np.float32, 'r').reshape(-1, n, 3)
    F = POSE['f']; i = min(max(int(u), 0), len(F) - 2); w = min(max(u - i, 0), 1); P = [F[min(max(i + k, 0), len(F) - 1)] for k in (-1, 0, 1, 2)]; A = np.asarray(P[1] + .5 * w * (P[2] - P[0] + w * (2 * P[0] - 5 * P[1] + 4 * P[2] - P[3] + w * (3 * (P[1] - P[2]) + P[3] - P[0]))), np.float32)
    for o, fi, of, n in PARTS: V = A[of:of + n][fi]; o.data.vertices.foreach_set('co', np.stack([V[:, 0], -V[:, 2], V[:, 1]], -1).ravel()); o.data.update()

def load(path, frost=0.0):
    R = json.load(open(path)); d = os.path.join(os.path.dirname(path), 'tex'); os.makedirs(d, exist_ok=True); IM = []
    for i, t in enumerate(R['tex']): p = os.path.abspath(os.path.join(d, f't{i}.png')); open(p, 'wb').write(base64.b64decode(t['url'].split(',')[1])); IM.append(p)
    def img(m, i, data=False):
        t = R['tex'][i]; n = bl.node(m, 'ShaderNodeTexImage', interpolation='Cubic'); n.image = bpy.data.images.load(IM[i], check_existing=True)
        if data: n.image = n.image.copy(); n.image.colorspace_settings.name = 'Non-Color'
        u = bl.node(m, 'ShaderNodeUVMap'); mp = bl.node(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (*t['rep'], 1); mp.inputs['Location'].default_value = (*t['off'], 0); bl.link(m, u.outputs[0], mp.inputs[0]); bl.link(m, mp.outputs[0], n.inputs[0]); return n
    VV = [np.array(q['V'], np.float32).reshape(-1, 3) for q in R['mesh'] if 25 in q['mats']][0]; VV = np.stack([VV[:, 0], -VV[:, 2], VV[:, 1]], -1); VIS.update(lo=VV.min(0), hi=VV.max(0), c=(VV.min(0) + VV.max(0)) / 2)
    MT = []
    for i, q in enumerate(R['mats']):
        m = bl.mat(f'a{i}', q['color'], max(q['rough'] or .5, .05), q['metal'] or 0); N = m.node_tree; b = N.nodes['Principled BSDF']; cloth = q['rough'] > .8 and q['metal'] < .1
        src = None
        if q['map'] >= 0:
            n = img(m, q['map']); x = bl.node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = 1; bl.link(m, n.outputs[0], x.inputs[6]); x.inputs[7].default_value = (*q['color'], 1); src = x.outputs[2]; bl.link(m, src, b.inputs['Base Color'])
        nrm = None
        if q['bump'] >= 0: n = img(m, q['bump'], True); p = bl.node(m, 'ShaderNodeBump', Strength=.6, Distance=.006); bl.link(m, n.outputs[0], p.inputs['Height']); nrm = p
        if cloth:      # тканина: плетиво й дрібні складки
            tc = bl.node(m, 'ShaderNodeTexCoord'); z = bl.node(m, 'ShaderNodeTexNoise', Scale=34.0, Detail=8.0, Roughness=.62); bl.link(m, rest(m), z.inputs['Vector']); p = bl.node(m, 'ShaderNodeBump', Strength=.55, Distance=.012); bl.link(m, z.outputs[0], p.inputs['Height'])
            if nrm: bl.link(m, nrm.outputs[0], p.inputs['Normal'])
            nrm = p; b.inputs['Sheen Weight'].default_value = .25; b.inputs['Specular IOR Level'].default_value = .25
        if nrm: bl.link(m, nrm.outputs[0], b.inputs['Normal'])
        if max(q['em']) > .01: b.inputs['Emission Color'].default_value = (*q['em'], 1); b.inputs['Emission Strength'].default_value = q['ei'] * 1.5; q.get('emap', -1) >= 0 and bl.link(m, img(m, q['emap']).outputs[0], b.inputs['Emission Color'])
        if q['type'] == 'MeshPhysicalMaterial' and not q['metal'] : b.inputs['Coat Weight'].default_value = .5
        if frost and (i in (24, 25) or cloth): rime(m, b, frost, 'visor' if i == 25 else 'shell' if i == 24 else 'cloth', nrm)
        MT.append(m)
    root = bpy.data.objects.new('astro', None); bl.S.collection.objects.link(root)
    off = 0; PARTS.clear()
    for k, q in enumerate(R['mesh']):
        V = np.array(q['V'], np.float32).reshape(-1, 3); V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], -1); F = np.array(q['F'], np.int32).reshape(-1, 3)
        if q['det'] < 0: F = F[:, ::-1]
        UV = np.array(q['UV'], np.float32).reshape(-1, 2) if q['UV'] else None; n0 = len(V); UU = UV
        if UV is None or len(UV) == n0:      # зшити однакові вершини, щоб не було видно граней (UV — по кутах)
            key = np.round(V * 2e4).astype(np.int64); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); F2 = inv[F]; ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 0] != F2[:, 2]); F0, F2 = F[ok], F2[ok]
            o = bl.mesh(f'm{k}', V[fi], F2, None, True, None)
            if UV is not None: l = o.data.uv_layers.new(name='uv'); l.data.foreach_set('uv', UV[F0.ravel()].ravel())
        else: ok = np.ones(len(F), bool); o = bl.mesh(f'm{k}', V, F, UV, True)
        [o.data.materials.append(MT[i]) for i in q['mats']]
        if q['groups']:
            mi = np.zeros(len(F), np.int32)
            for g in q['groups']: mi[g['start'] // 3:(g['start'] + g['count']) // 3] = g['materialIndex']
            o.data.polygons.foreach_set('material_index', mi[ok])
        e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(38); o.parent = root; o['mat'] = q['mats'][0]; PARTS.append([o, fi if (UV is None or len(UV) == n0) else np.arange(n0), off, n0]); off += n0; w = V[PARTS[-1][1]]; at = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', w.ravel())
    return root
def rime(m, b, k, kind, nrm):
    """іній (художній образ): голки й пластівці, гущі там, де поверхня ховається від камери"""
    N = m.node_tree; tc = bl.node(m, 'ShaderNodeTexCoord'); L = lambda a, c: N.links.new(a, c)
    def noise(s, d=10.0, r=.62, dist=0.0): n = bl.node(m, 'ShaderNodeTexNoise', Scale=s, Detail=d, Roughness=r, Distortion=dist); L(rest(m), n.inputs['Vector']); return n.outputs[0]
    def mth(op, a, c): n = bl.node(m, 'ShaderNodeMath', operation=op); [(L(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v)) for i, v in enumerate((a, c))]; return n.outputs[0]
    lw = bl.node(m, 'ShaderNodeLayerWeight'); lw.inputs[0].default_value = .42 if kind == 'visor' else .3; edge = lw.outputs['Facing']
    if kind == 'visor':      # наростає від країв скла до середини
        mp = bl.node(m, 'ShaderNodeMapRange', data_type='FLOAT_VECTOR'); L(rest(m), mp.inputs['Vector']); mp.inputs[7].default_value = tuple(VIS['lo']); mp.inputs[8].default_value = tuple(VIS['hi']); sp = bl.node(m, 'ShaderNodeSeparateXYZ'); L(mp.outputs['Vector'], sp.inputs[0]); ab = lambda v: mth('ABSOLUTE', mth('SUBTRACT', v, .5), 0.0); edge = mth('POWER', mth('MULTIPLY', mth('MAXIMUM', ab(sp.outputs[0]), ab(sp.outputs[2])), 2.0), 2.2)
    big = noise(9.0, 6.0); fine = noise(70.0, 12.0, .72, 1.6); cr = bl.node(m, 'ShaderNodeTexVoronoi', Scale=260.0); cr.feature = 'F1'; L(rest(m), cr.inputs['Vector'])
    w = {'visor': (1.15, .62, .55), 'shell': (.55, .70, .8), 'cloth': (.35, .55, .75)}[kind]
    s = mth('ADD', mth('ADD', mth('MULTIPLY', edge, w[0]), mth('MULTIPLY', big, w[1])), mth('MULTIPLY', fine, w[2])); r = bl.node(m, 'ShaderNodeMapRange'); L(s, r.inputs[0]); lo = {'visor': 1.12, 'shell': .93, 'cloth': .86}[kind] - .25 * (k - .5); r.inputs[1].default_value = lo; r.inputs[2].default_value = lo + .22; r.name = 'FROST'; r['lo'] = lo + .25 * (k - .5); f = r.outputs[0]
    ice = bl.node(m, 'ShaderNodeBsdfPrincipled'); ice.inputs['Base Color'].default_value = (.86, .92, .98, 1); ice.inputs['Roughness'].default_value = .38; ice.inputs['Subsurface Weight'].default_value = .0; ice.inputs['Specular IOR Level'].default_value = .8
    h = mth('ADD', mth('MULTIPLY', fine, .8), mth('MULTIPLY', cr.outputs['Distance'], .7)); p = bl.node(m, 'ShaderNodeBump', Strength=.9, Distance=.006); L(h, p.inputs['Height']); L(p.outputs[0], ice.inputs['Normal'])
    mx = bl.node(m, 'ShaderNodeMixShader'); L(f, mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(ice.outputs[0], mx.inputs[2]); L(mx.outputs[0], N.nodes['Material Output'].inputs[0])
def frost(k):
    """рівень інею 0…1 на ходу (матеріали мають бути зроблені з frost > 0)"""
    for m in bpy.data.materials:
        n = m.node_tree and m.node_tree.nodes.get('FROST')
        if n: lo = n['lo'] - .25 * (k - .5) + (1.5 * (.25 - k) if k < .25 else 0); n.inputs[1].default_value = lo; n.inputs[2].default_value = lo + .22

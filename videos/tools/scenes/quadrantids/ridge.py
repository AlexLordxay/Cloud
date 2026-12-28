# Карпати під Говерлою (Blender/Cycles; рельєф справжній — demprep.py). З videos/tools:
#   ridge.py still <тека> <spp> <res%>           фінальний краєвид: a — зорі й вікна, d — без світла у вікнах
#   ridge.py anim <t0> <t1> <spp> <res%> [крок]  кадри гачка -> work/quadrantids/exr/hook/f_%05d.exr (готові пропускаються)
#   ridge.py test <t> <out.exr> <spp> <res%>     один кадр гачка
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, qcam as Q
from scipy.ndimage import map_coordinates
WK = os.path.join(HERE, '..', '..', 'work', 'quadrantids'); DEM = np.load(os.path.join(WK, 'dem', 'z.npy'))
sst, fbm = V.sst, V.fbm; HX, HY = -8.2, 38.0; FOG = -96.0
def px(y): return 1.6 + 2.6 * np.sin(y / 11.0 + .4) - .09 * y
def hz(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y)
    z = -3.4 * sst(3, 40, y) + 1.6 * (fbm(x / 13 + 4, y / 13, 4) - .5) + .9 * np.exp(-((x + 8.2) / 8) ** 2 - ((y - 38) / 8) ** 2)
    z -= 330 * sst(44, 520, y + .10 * np.abs(x)) ** .95; z += sst(60, 260, y) * 26 * (fbm(x / 90 + 2, y / 90, 5, 4) - .5)
    d = sst(1500, 3600, y); f = fbm(x / 1500 + 3.1, y / 1700 + 5.2, 6, 8); rd = 1 - np.abs(2 * fbm(x / 2600 + 1.7, y / 2100 + 2.4, 5, 21) - 1)
    dz = map_coordinates(DEM, [((x + 16000) / 25).ravel(), ((y + 500) / 25).ravel()], order=1, mode='nearest').reshape(x.shape) - 1462.0 - r * r / 12742000.0; w = sst(330, 900, y)
    z = z * (1 - w) + dz * w
    return z
def near(X, Y):
    Z0 = Z = hz(X, Y); dr = np.sin((X * .55 + Y * .83) * 1.15 + 3.0 * fbm(X / 6, Y / 6, 3, 12)); Z += .055 * dr * sst(4, 10, Y + np.abs(X)) + .10 * (fbm(X / 1.9, Y / 2.7, 4, 5) - .5)      # надуви від вітру
    p = np.abs(X - px(Y)); Z -= .26 * np.exp(-(p / .55) ** 4); Z += .08 * np.exp(-((p - .85) / .25) ** 2)
    for k in range(78): yy = 1.5 + k * .42; xx = float(px(yy)) + (.15 if k % 2 else -.15); Z -= .13 * np.exp(-((X - xx) / .10) ** 4 - ((Y - yy) / .18) ** 4)
    return Z0 + (Z - Z0) * sst(39.5, 33, Y) * sst(15.7, 12.5, np.abs(X))
def haze(m, D=11000.0):
    """повітряна перспектива: далекі схили тануть у синьому серпанку"""
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket; cd = bl.node(m, 'ShaderNodeCameraData'); e = bl.node(m, 'ShaderNodeMath', operation='DIVIDE'); e.inputs[1].default_value = -D; bl.link(m, cd.outputs['View Distance'], e.inputs[0]); x = bl.node(m, 'ShaderNodeMath', operation='EXPONENT'); bl.link(m, e.outputs[0], x.inputs[0])
    em = bl.node(m, 'ShaderNodeEmission'); em.name = 'haze'; em.inputs[0].default_value = (.016, .031, .062, 1); mx = bl.node(m, 'ShaderNodeMixShader'); bl.link(m, x.outputs[0], mx.inputs[0]); bl.link(m, em.outputs[0], mx.inputs[1]); bl.link(m, src, mx.inputs[2]); bl.link(m, mx.outputs[0], out.inputs[0])
def scene(spp, res):
    bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 20; S.cycles.sample_clamp_indirect = 3.0; m = V.mats(); g = np.random.default_rng(17); r = S.render; r.resolution_x, r.resolution_y = 1350, 2400; S.camera.data.clip_end = 1e5
    for x0, x1, y0, y1, nx, ny, p, f in ((-16, 16, -3, 40, 1000, 1300, 1, near), (-90, 90, 39.8, 330, 600, 900, 1, hz), (-90, -15.9, -3, 40.2, 260, 200, 1, hz), (15.9, 90, -3, 40.2, 260, 200, 1, hz)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    ys = 325 + 25500 * np.linspace(0, 1, 1900) ** 1.55; Y = np.repeat(ys[None], 1200, 0); X = np.linspace(-1, 1, 1200)[:, None] * (240 + .52 * Y); Z = hz(X, Y); q = sst(500, 1500, Y)
    Z = Z + q * (26 * (np.abs(2 * fbm(X / 330, Y / 330, 5, 71) - 1) - .45) + 9 * (fbm(X / 70, Y / 70, 4, 73) - .5)); gx = np.gradient(Z, axis=0) / np.gradient(X, axis=0); gy = np.gradient(Z, axis=1) / np.gradient(Y, axis=1); sl = np.hypot(gx, gy); alt = Z + 1462
    N = fbm(X / 420 + 7, Y / 420, 6, 51); wood = sst(1590, 1470, alt + 190 * (N - .5)) * (.70 + .30 * sst(.40, .50, fbm(X / 48, Y / 48, 3, 53))) * .93; rock = sst(.62, .95, sl + .5 * (fbm(X / 60, Y / 60, 4, 57) - .5)) * (1 - wood) * .75
    far = V.snow_mat(); far.name = 'far'; pb = far.node_tree.nodes['Principled BSDF']; [bpy.data.materials['far'].node_tree.links.remove(l) for l in list(pb.inputs['Normal'].links)]
    def at(n): return bl.node(far, 'ShaderNodeAttribute', attribute_name=n).outputs['Fac']
    c1 = bl.node(far, 'ShaderNodeMix', data_type='RGBA'); c1.inputs[6].default_value = (.80, .86, .95, 1); c1.inputs[7].default_value = (.17, .17, .18, 1); bl.link(far, at('r'), c1.inputs[0]); c2 = bl.node(far, 'ShaderNodeMix', data_type='RGBA'); bl.link(far, c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (.030, .045, .050, 1); bl.link(far, at('w'), c2.inputs[0]); bl.link(far, c2.outputs[2], pb.inputs['Base Color'])
    tc = bl.node(far, 'ShaderNodeTexCoord'); nz = bl.node(far, 'ShaderNodeTexNoise', Scale=.05, Detail=6.0, Roughness=.65); bl.link(far, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(far, 'ShaderNodeBump', Strength=.55, Distance=14.0); bl.link(far, nz.outputs[0], bp.inputs['Height']); bl.link(far, bp.outputs[0], pb.inputs['Normal'])
    o = bl.mesh('far', np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid_faces(1200, 1900), None, True, far); haze(far); ao = bl.node(far, 'ShaderNodeOutputAOV'); ao.aov_name = 'farmask'; ao.inputs['Value'].default_value = 1.0
    for n_, v_ in (('w', wood), ('r', rock)): t = o.data.attributes.new(n_, 'FLOAT', 'POINT'); t.data.foreach_set('value', v_.astype(np.float32).ravel())
    V.height = hz; V.house(m, HX, HY, .42, .92, (1, 1, 1), 3)
    m.win.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.0; m.win.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .60, .25, 1); m.win2.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.0
    HT = [V.fir(210 + k, m.green, m.snow, m.trunk, 11.0, (.97, .92, .97)[k], 1.1) for k in range(3)]; T = [V.spruce(220 + k, m.green, m.snow, m.trunk, 11.0, .97) for k in range(5)]; [setattr(q, 'location', (0, -9000, 0)) for q in HT + T]
    for i, (x, y, s) in enumerate(((10.4, 17.5, 1.0), (11.6, 23, 1.30), (8.4, 27, .66), (-9.0, 15, .74), (-12.8, 22, 1.25), (-15.8, 36, 1.2), (4.2, 36, .34), (12.5, 30, 1.2), (-4.2, 12.5, .16), (4.4, 10.5, .20), (8.9, 40, .8))): V.inst(HT[i % 3], (x, y, float(hz(x, y)) - .12), s, g.uniform(0, 6.28))
    n = 0
    while n < 2600:
        y = 42 + 560 * g.random() ** 1.2; x = g.uniform(-1, 1) * (26 + .55 * y); z = float(hz(x, y))
        if fbm(np.float64(x / 34 + 3), np.float64(y / 40), 3, 9) < .47 or z < FOG - 14 or ((y < 330 and abs(x - .02 * y) < 7 + .13 * y)): n += .2; continue
        V.inst(T[g.integers(5)], (x, y, z - .3), g.uniform(.6, 1.55), g.uniform(0, 6.28)); n += 1
    # тин
    for sd in (-1,):
        P = [(-5.2 - .15 * v, v) for v in np.arange(6.5, 25, 1.7)]; P = [(a, b, float(hz(a, b))) for a, b in P]
        for i, (a, b, c) in enumerate(P):
            bl.cyl('p', (a, b, c - .3), (a + g.normal(0, .05), b, c + 1.0), .06, m.plank, 8); bl.box('ps', (.2, .2, .16), (a, b, c + 1.07), m.snow, None, .06)
            if i: q = P[i - 1]; [bl.cyl('r', (q[0], q[1], q[2] + h_), (a, b, c + h_), .042, m.plank, 8) for h_ in (.36, .76)]; bl.cyl('rs', (q[0], q[1], q[2] + .82), (a, b, c + .82), .055, m.snow, 8)
def dark():
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']
    for m in bpy.data.materials:
        if m.node_tree and 'haze' in m.node_tree.nodes: m.node_tree.nodes['haze'].inputs[0].default_value = (.03, .05, .06, 1)
        if m.name.startswith('win'): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
def stars(): bl.bg(.10, .18, .40, .30); return bl.sun((-.4, -.5, .8), .20, (.55, .72, 1), 20)
def passes(): vl = bl.S.view_layers[0]; vl.use_pass_z = True; av = vl.aovs.add(); av.name = 'farmask'; av.type = 'VALUE'; r = bl.S.render; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
def shot(p): bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p)
def bolide(l, t):
    k = Q.bol_lum(t); l.data.energy = 2.9 * k; from mathutils import Vector; l.rotation_euler = Vector(Q.bol_pos(t)).to_track_quat('Z', 'Y').to_euler()
if __name__ == '__main__':
    a = sys.argv; md = a[1]
    if md == 'still':
        d = a[2]; os.makedirs(d, exist_ok=True); scene(int(a[3]), int(a[4])); passes(); bl.setcam(*Q.pitch(21, 84, Q.FIN)); stars(); shot(os.path.join(d, 'a.exr')); dark(); stars(); shot(os.path.join(d, 'd.exr'))
    else:
        fr = [int(round(float(a[2]) * 30))] if md == 'test' else list(range(int(round(float(a[2]) * 30)), int(round(float(a[3]) * 30)) + 1, int(a[6]) if len(a) > 6 else 1)); D = os.path.join(WK, 'exr', 'hook'); os.makedirs(D, exist_ok=True); P = {f: (a[3] if md == 'test' else os.path.join(D, f'f_{f:05d}.exr')) for f in fr}; fr = [f for f in fr if md == 'test' or not os.path.exists(P[f])]
        if fr:
            scene(int(a[4]), int(a[5])); passes(); bl.S.render.resolution_x, bl.S.render.resolution_y = 1080, 1920; stars(); lb = bl.sun((0, 1, .5), 0.0, (.66, .93, 1.0), 1.4)
            for f in fr: bl.setcam(*Q.cam_hook(f / 30)); bolide(lb, f / 30); shot(P[f])

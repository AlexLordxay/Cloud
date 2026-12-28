# Карпатський хребет над морем туману (Blender/Cycles): python3 scenes/quadrantids/ridge.py <тека> <spp> <res%> [a|b]
#   a — зоряне світло й вікно колиби, b — світло боліда (окремо, щоб спалах керувався під час збирання)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, qcam as Q
sst, fbm = V.sst, V.fbm; HX, HY = -8.2, 38.0; FOG = -62.0
def px(y): return 1.6 + 2.6 * np.sin(y / 11.0 + .4) - .09 * y
def hz(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y)
    z = -3.4 * sst(3, 40, y) + 1.6 * (fbm(x / 13 + 4, y / 13, 4) - .5) + .9 * np.exp(-((x + 8.2) / 8) ** 2 - ((y - 38) / 8) ** 2)
    z -= 330 * sst(44, 520, y + .10 * np.abs(x)) ** .95; z += sst(60, 260, y) * 26 * (fbm(x / 90 + 2, y / 90, 5, 4) - .5)
    d = sst(1500, 3600, y); f = fbm(x / 1500 + 3.1, y / 1700 + 5.2, 6, 8); rd = 1 - np.abs(2 * fbm(x / 2600 + 1.7, y / 2100 + 2.4, 5, 21) - 1)
    z += d * (130 + 420 * f + 900 * (rd ** 3 - .42)) + sst(6500, 11000, y) * (640 + 1100 * (fbm(x / 3100 + 9, y / 2600, 6, 31) - .42))
    return z
def near(X, Y):
    Z = hz(X, Y); dr = np.sin((X * .55 + Y * .83) * 1.15 + 3.0 * fbm(X / 6, Y / 6, 3, 12)); Z += .055 * dr * sst(4, 10, Y + np.abs(X)) + .10 * (fbm(X / 1.9, Y / 2.7, 4, 5) - .5)      # надуви від вітру
    p = np.abs(X - px(Y)); Z -= .26 * np.exp(-(p / .55) ** 4); Z += .08 * np.exp(-((p - .85) / .25) ** 2)
    for k in range(78): yy = 1.5 + k * .42; xx = float(px(yy)) + (.15 if k % 2 else -.15); Z -= .13 * np.exp(-((X - xx) / .10) ** 4 - ((Y - yy) / .18) ** 4)
    return Z
def fog():
    ys = 130 + 15000 * np.linspace(0, 1, 520) ** 2.0; xs = np.linspace(-1, 1, 460); Y = np.repeat(ys[None], 460, 0); X = xs[:, None] * (260 + .75 * Y)
    wx = 160 * fbm(X / 400, Y / 500, 3, 61); q = fbm((X + wx) / 210, (Y + wx) / 420 + 3, 6, 41); Z = FOG + (50 * (np.abs(2 * q - 1) ** 1.1 - .25) + 45 * (fbm((X + wx) / 520, (Y + wx) / 1000 + 3, 3, 47) - .5)) * sst(130, 600, Y) + 12 * (fbm(X / 55, Y / 95, 5, 43) - .5); a = sst(-6, 60, Z - hz(X, Y)) * .97
    m = bl.mat('fog', (.86, .90, .97), 1.0); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = 0; at = bl.node(m, 'ShaderNodeAttribute', attribute_name='a'); bl.link(m, at.outputs['Fac'], b.inputs['Alpha'])
    o = bl.mesh('fog', np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid_faces(460, 520), None, True, m); haze(m, 7000.0); t = o.data.attributes.new('a', 'FLOAT', 'POINT'); t.data.foreach_set('value', a.astype(np.float32).ravel()); o.visible_shadow = False
def haze(m, D=4600.0):
    """повітряна перспектива: далекі схили тануть у синьому серпанку"""
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket; cd = bl.node(m, 'ShaderNodeCameraData'); e = bl.node(m, 'ShaderNodeMath', operation='DIVIDE'); e.inputs[1].default_value = -D; bl.link(m, cd.outputs['View Distance'], e.inputs[0]); x = bl.node(m, 'ShaderNodeMath', operation='EXPONENT'); bl.link(m, e.outputs[0], x.inputs[0])
    em = bl.node(m, 'ShaderNodeEmission'); em.name = 'haze'; em.inputs[0].default_value = (.016, .031, .062, 1); mx = bl.node(m, 'ShaderNodeMixShader'); bl.link(m, x.outputs[0], mx.inputs[0]); bl.link(m, em.outputs[0], mx.inputs[1]); bl.link(m, src, mx.inputs[2]); bl.link(m, mx.outputs[0], out.inputs[0])
def scene(spp, res):
    bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 8; S.cycles.sample_clamp_indirect = 3.0; m = V.mats(); g = np.random.default_rng(17); r = S.render; r.resolution_x, r.resolution_y = 1350, 2400; S.camera.data.clip_end = 1e5
    for x0, x1, y0, y1, nx, ny, p, f in ((-16, 16, -3, 40, 1000, 1300, 1, near), (-90, 90, 39.8, 330, 600, 900, 1, hz), (-90, -15.9, -3, 40.2, 260, 200, 1, hz), (15.9, 90, -3, 40.2, 260, 200, 1, hz)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    ys = 325 + 14500 * np.linspace(0, 1, 1700) ** 1.35; Y = np.repeat(ys[None], 1100, 0); X = np.linspace(-1, 1, 1100)[:, None] * (240 + .72 * Y); far = V.snow_mat(); far.name = 'far'; pb = far.node_tree.nodes['Principled BSDF']
    N = fbm(X / 420 + 7, Y / 420, 7, 51) + .10 * (fbm(X / 45, Y / 45, 3, 53) - .5); Z = hz(X, Y); wood = sst(.44, .49, N + .0004 * (90 - Z)) * sst(330, 180, Z + 160 * (N - .5)) * .90; col = bl.node(far, 'ShaderNodeMix', data_type='RGBA'); col.inputs[6].default_value = (.80, .86, .95, 1); col.inputs[7].default_value = (.055, .075, .085, 1); at = bl.node(far, 'ShaderNodeAttribute', attribute_name='w'); bl.link(far, at.outputs['Fac'], col.inputs[0]); bl.link(far, col.outputs[2], pb.inputs['Base Color'])
    o = bl.mesh('far', np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid_faces(1100, 1700), None, True, far); haze(far); t = o.data.attributes.new('w', 'FLOAT', 'POINT'); t.data.foreach_set('value', wood.astype(np.float32).ravel()); fog()
    V.height = hz; V.house(m, HX, HY, .42, .92, (1, 1, 1), 3)
    HT = [V.fir(210 + k, m.green, m.snow, m.trunk, 11.0, (.97, .92, .97)[k], 1.1) for k in range(3)]; T = [V.spruce(220 + k, m.green, m.snow, m.trunk, 11.0, .97) for k in range(5)]; [setattr(q, 'location', (0, -9000, 0)) for q in HT + T]
    for i, (x, y, s) in enumerate(((7.4, 14.5, 1.12), (9.8, 20, 1.38), (6.9, 26, .62), (-9.0, 15, .74), (-12.8, 22, 1.25), (-15.8, 36, 1.2), (4.2, 36, .34), (12.5, 30, 1.2), (-4.2, 12.5, .16), (4.4, 10.5, .20), (8.9, 40, .8))): V.inst(HT[i % 3], (x, y, float(hz(x, y)) - .12), s, g.uniform(0, 6.28))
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
def shot(p): bpy.context.view_layer.use_pass_mist = True; bl.S.world.mist_settings.start = 0; bl.S.world.mist_settings.depth = 12000; bl.S.world.mist_settings.falloff = 'LINEAR'; r = bl.S.render; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.filepath = p; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    d, spp, res = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); os.makedirs(d, exist_ok=True); scene(spp, res); bl.setcam(*Q.VIEW)
    bl.bg(.10, .18, .40, .30); bl.sun((-.4, -.5, .8), .20, (.55, .72, 1), 20); shot(os.path.join(d, 'a.exr')); dark()
    bl.bg(.05, .10, .16, .12); bl.sun((.10, .80, .52), 2.6, (.62, .92, 1.0), 4.5); shot(os.path.join(d, 'b.exr')); print('HUT', HX, HY, float(hz(HX, HY)))

# Механічний годинник із відкритим механізмом (радіус корпусу 1, лицем до −y, верх +z). make(h, m) -> (корінь, upd(сек, хв_загалом))
import math, numpy as np, bpy, bl
def gear(name, r, n, w, m, spokes=5, hole=.16, tooth=.055, hub=.24):
    """шестерня в площині xz, товщина w уздовж y: зубці, обід, спиці"""
    k = n * 8; a = np.arange(k) / k * 2 * math.pi; ph = (np.arange(k) % 8) / 8; pr = np.interp(ph, [0, .18, .32, .55, .69, 1], [0, 0, 1, 1, 0, 0]); ro = r * (1 - tooth) + r * tooth * 1.6 * pr; ri = np.full(k, r * .76)
    def ring(o, i, d=w): c, s = np.cos(a), np.sin(a); V = np.concatenate([np.stack([q * c, np.full(k, y), q * s], -1) for q, y in ((o, -d / 2), (i, -d / 2), (i, d / 2), (o, d / 2))]); j = np.arange(k); j2 = (j + 1) % k; F = np.concatenate([np.stack([p * k + j, ((p + 1) % 4) * k + j, ((p + 1) % 4) * k + j2, p * k + j2], -1) for p in range(4)]); return V, F
    V, F = ring(ro, ri); V2, F2 = ring(np.full(k, r * hub), np.full(k, r * hole * .5)); VV, FF = [V, V2], [F, F2 + len(V)]; o = len(V) + len(V2)
    for s in range(spokes):
        q = s / spokes * 2 * math.pi; t = np.array([math.cos(q), 0, math.sin(q)]); nn = np.array([-math.sin(q), 0, math.cos(q)]); P = []
        for rr, hw in ((r * hub * .8, .055 * r), (r * .80, .036 * r)): P += [t * rr + nn * hw * sx + np.array([0, sy * w * .42, 0]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        VV.append(np.array(P)); FF.append(np.array([(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]) + o); o += 8
    ob = bl.mesh(name, np.concatenate(VV), np.concatenate(FF), None, False, m); b = ob.modifiers.new('b', 'BEVEL'); b.width = .006 * r + .001; b.segments = 1; b.limit_method = 'ANGLE'; return ob
M = None
def mats():
    global M
    if M and M['tag'] in bpy.data.materials: return M
    def metal(n, c, r, sc=60.): m = bl.mat(n, c, r, 1.0); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=sc, Detail=4.0); tc = bl.node(m, 'ShaderNodeTexCoord'); mp = bl.node(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14); bl.link(m, tc.outputs['Object'], mp.inputs[0]); bl.link(m, mp.outputs[0], nz.inputs['Vector']); bp = bl.node(m, 'ShaderNodeBump', Strength=.035, Distance=.01); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Normal']); return m
    M = dict(tag='brass', brass=metal('brass', (.80, .53, .20), .24), steel=metal('steel', (.62, .63, .66), .22), blue=bl.mat('blued', (.030, .065, .30), .18, 1.0), dial=bl.mat('dial', (.80, .76, .66), .42), ink=bl.mat('ink', (.012, .012, .016), .4), ruby=bl.mat('ruby', (.50, .010, .030), .06, 0.0, **{'Transmission Weight': .5, 'Coat Weight': 1.0}), plate=metal('plate', (.50, .34, .15), .38, 22.)); return M
def hand(L, w, m, y, tail=.18, root=None):
    V = [(-w * .5, 0, -tail * L), (w * .5, 0, -tail * L), (w * .9, 0, L * .62), (w * .22, 0, L), (-w * .22, 0, L), (-w * .9, 0, L * .62)]; V = [(x, yy, z) for yy in (y - .008, y + .008) for x, _, z in V]; F = [(0, 1, 2, 5), (5, 2, 3, 4), (6, 11, 8, 7), (11, 10, 9, 8)] + [(i, i + 6, (i + 1) % 6 + 6, (i + 1) % 6) for i in range(6)]; o = bl.mesh('hand', V, F, None, False, m); o.parent = root; return o
def make(h0=10, m0=9):
    m = mats(); R = bpy.data.objects.new('clk', None); bl.S.collection.objects.link(R); A = []
    def lay(o, x=0, y=0, z=0): o.parent = R; o.location = (x, y, z); return o
    def ly(name, prof, mt, n=128, **k): o = bl.lathe(name, prof, n, mt); o.rotation_euler = (math.radians(90), 0, 0); return lay(o, **k)      # вісь уздовж −y
    ly('bez', [(.90, .10), (.93, .17), (1.0, .18), (1.05, .13), (1.07, .02), (1.07, -.20), (1.0, -.27), (.0, -.28)], m['brass'], 192); ly('pl', [(0, -.16), (.93, -.16), (.93, -.24)], m['plate'], 128); ly('dl', [(.66, .045), (.665, .055), (.90, .055), (.905, .04)], m['dial'], 192); ly('dr', [(.645, .03), (.645, .062), (.662, .064), (.668, .05)], m['brass'], 192)
    for i in range(60):
        q = math.radians(6 * i); L = .055 if i % 5 == 0 else .030; o = bl.box('tk', (.016 if i % 5 == 0 else .007, .004, L), (0, 0, 0), m['ink']); o.rotation_euler = (0, q, 0); lay(o, math.sin(q) * (.885 - L / 2), -.0575, math.cos(q) * (.885 - L / 2))
    for i, s in enumerate(('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        c = bpy.data.curves.new('num', 'FONT'); c.body = s; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.size = .145; c.extrude = .003; c.space_character = .92; c.offset = .004; o = bpy.data.objects.new('num', c); bl.S.collection.objects.link(o); c.materials.append(m['ink']); q = math.radians(30 * i); o.rotation_euler = (math.radians(90), q, 0); lay(o, math.sin(q) * .752, -.058, math.cos(q) * .752)
    G = [(.33, 60, 0, .02, -.02, 'brass', 1 / 60, 0), (.25, 48, .33, .20, -.07, 'brass', -1 / 40, .1), (.20, 40, -.30, .27, -.05, 'brass', 1 / 22, .3), (.155, 30, .05, .42, -.10, 'steel', -1 / 9, .2), (.27, 52, -.26, -.24, -.08, 'brass', -1 / 75, .4), (.125, 24, .18, -.36, -.03, 'steel', 1 / 6, .0), (.22, 44, .36, -.16, -.11, 'brass', 1 / 30, .25)]
    for r, n, x, z, y, mt, w, p in G:
        o = lay(gear('g', r, n, .035, m[mt], 5 if r > .2 else 4), x, y, z); A.append((o, w, p)); ly('ax', [(0, .03), (.022, .03), (.026, 0), (.026, -.12)], m['steel'], 20, x=x, y=y, z=z); ly('rb', [(0, .012), (.022, .012), (.036, .0), (.038, -.02)], m['ruby'], 24, x=x + .0, y=y - .028, z=z)
    bal = lay(gear('bal', .21, 90, .03, m['brass'], 3, .2, .012, .16), -.02, -.025, -.40); hs = []      # баланс і спіраль
    a = np.linspace(0, 12 * math.pi, 500); r = .03 + .012 * a / math.pi / 1.05; C = np.stack([r * np.cos(a), 0 * a, r * np.sin(a)], -1); wd = .0035; V = np.concatenate([C + np.array([0, -.012, 0]), C + np.array([0, .012, 0])]); F = [(i, i + 1, 501 + i, 500 + i) for i in range(499)]; sp = bl.mesh('hs', V, F, None, True, m['blue']); md = sp.modifiers.new('s', 'SOLIDIFY'); md.thickness = wd * 2; lay(sp, -.02, -.055, -.40)
    br = bl.box('bridge', (.30, .035, .085), (0, 0, 0), m['steel'], None, .012); br.rotation_euler = (0, math.radians(38), 0); lay(br, .30, -.088, -.02 + .22); 
    for x, z in ((.19, .30), (.41, .10)): ly('scr', [(0, .016), (.022, .016), (.028, .006), (.028, 0)], m['blue'], 20, x=x, y=-.104, z=z)
    H, Mi, Se = hand(.50, .052, m['blue'], -.135, .16, R), hand(.80, .040, m['blue'], -.150, .16, R), hand(.84, .012, m['blue'], -.165, .28, R); ly('cap', [(0, .19), (.035, .188), (.05, .175), (.05, .12)], m['brass'], 32)
    ly('glass', [(0, .20), (.5, .195), (.80, .175), (.915, .14)], glass(), 96)
    cr = bl.cyl('crown', (0, 0, 1.05), (0, 0, 1.20), .10, m['brass'], 28); cr.location.y = .05; cr.parent = R; rg = bl.S.collection
    def upd(t, s0=0.0):
        """t — секунди від початку; секундна стрілка йде вісьмома малими кроками за секунду, як у справжньому годиннику"""
        s = math.floor((t + s0) * 8) / 8; T = h0 * 3600 + m0 * 60 + s
        Se.rotation_euler = (0, math.radians(s * 6 % 360), 0); Mi.rotation_euler = (0, math.radians(T / 10 % 360), 0); H.rotation_euler = (0, math.radians(T / 120 % 360), 0)
        for o, w, p in A: o.rotation_euler = (0, (s * w * 6 + p), 0)
        q = 2.1 * math.sin((t + s0) * 2 * math.pi * 2); bal.rotation_euler = (0, q, 0); k = 1 + .05 * math.sin((t + s0) * 4 * math.pi); sp.scale = (k, 1, k)
    upd(0); return R, upd
def glass():
    g = bpy.data.materials.get('wglass')
    if g: return g
    g = bpy.data.materials.new('wglass'); g.use_nodes = True; N = g.node_tree; N.nodes.remove(N.nodes['Principled BSDF']); t = N.nodes.new('ShaderNodeBsdfTransparent'); s = N.nodes.new('ShaderNodeBsdfGlossy'); s.inputs['Roughness'].default_value = .03; f = N.nodes.new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.35; mx = N.nodes.new('ShaderNodeMixShader'); N.links.new(f.outputs[0], mx.inputs[0]); N.links.new(t.outputs[0], mx.inputs[1]); N.links.new(s.outputs[0], mx.inputs[2]); N.links.new(mx.outputs[0], N.nodes['Material Output'].inputs[0]); return g

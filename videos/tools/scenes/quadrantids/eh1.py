# Астероїд 2003 EH1 — згасла комета (Blender): python3 scenes/quadrantids/eh1.py out.exr spp res%   (форма й рельєф — художні)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl
def n3(P, seed):
    i = np.floor(P).astype(np.int64); f = P - i; f = f * f * f * (f * (f * 6 - 15) + 10); o = 0
    def h(a): v = np.sin(a[:, 0] * 127.1 + a[:, 1] * 311.7 + a[:, 2] * 74.7 + seed * 19.19) * 43758.5453; return v - np.floor(v)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + h(i + np.array([a, b, c])) * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return o
def fb(P, o, s): return sum(n3(P * 2.03 ** k, s + k) * .5 ** k for k in range(o)) / 2
def rock(P, seed=3, nc=150, det=9):
    """радіальна форма: дві злиплі брили, кратери, уступи"""
    g = np.random.default_rng(seed); r = 1 + .55 * (fb(P * .9 + 5, 3, seed) - .5); r *= 1 - .20 * np.exp(-((P[:, 0] - .10) / .24) ** 2); C = g.normal(size=(nc, 3)); C /= np.linalg.norm(C, axis=1, keepdims=True); R = .035 * (g.random(nc) ** -.62); R = np.minimum(R, .40)
    for c, a in zip(C, R): d = np.arccos(np.clip(P @ c, -1, 1)) / a; r += a * np.where(d < 1, .30 * (d ** 2.4 - 1), 0) + a * .085 * np.exp(-((d - 1.05) / .20) ** 2)
    w = fb(P * 3.1 + 2, 4, seed + 9); r += .060 * np.abs(2 * w - 1) + .055 * (fb(P * 7.3, det, seed + 20) - .5); return r
def ico(n):      # сітка куб-сфера
    u = np.tan(np.linspace(-1, 1, n) * math.pi / 4); A, B = np.meshgrid(u, u, indexing='ij'); o = np.ones_like(A); V, F = [], []
    for k, (x, y, z) in enumerate(((o, A, B), (-o, B, A), (B, o, A), (A, -o, B), (A, B, o), (B, A, -o))): p = np.stack([x, y, z], -1).reshape(-1, 3); V.append(p / np.linalg.norm(p, axis=1, keepdims=True)); F.append(bl.grid_faces(n, n) + k * n * n)
    return np.concatenate(V), np.concatenate(F)
def build(n=1100):
    P, F = ico(n); r = rock(P); V = P * r[:, None] * np.array([1.38, .92, .84]); m = bl.mat('rock', (.05, .046, .043), .95); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .15
    tc = bl.node(m, 'ShaderNodeTexCoord'); a = bl.node(m, 'ShaderNodeTexNoise', Scale=2.6, Detail=10.0, Roughness=.65); bl.link(m, tc.outputs['Object'], a.inputs['Vector']); cr = bl.node(m, 'ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .34; cr.color_ramp.elements[0].color = (.035, .031, .029, 1); cr.color_ramp.elements[1].position = .70; cr.color_ramp.elements[1].color = (.135, .118, .102, 1); bl.link(m, a.outputs[0], cr.inputs[0]); bl.link(m, cr.outputs[0], b.inputs['Base Color'])
    n1 = bl.node(m, 'ShaderNodeTexNoise', Scale=38.0, Detail=12.0, Roughness=.72); vo = bl.node(m, 'ShaderNodeTexVoronoi', Scale=34.0); bl.link(m, tc.outputs['Object'], n1.inputs['Vector']); bl.link(m, tc.outputs['Object'], vo.inputs['Vector']); b1 = bl.node(m, 'ShaderNodeBump', Strength=.9, Distance=.022); b2 = bl.node(m, 'ShaderNodeBump', Strength=.5, Distance=.012); bl.link(m, n1.outputs[0], b1.inputs['Height']); bl.link(m, vo.outputs[0], b2.inputs['Height']); bl.link(m, b1.outputs[0], b2.inputs['Normal']); bl.link(m, b2.outputs[0], b.inputs['Normal'])
    o = bl.mesh('eh1', V, F, None, True, m)
    # брили на поверхні
    Pb, Fb = ico(26); src = []
    for k in range(5): q = Pb * (1 + .9 * (fb(Pb * 1.5 + k * 3, 4, 60 + k) - .5) + .3 * (fb(Pb * 5 + k, 3, 80 + k) - .5))[:, None]; s = bl.mesh('b', q, Fb, None, False, m); s.location = (0, 900, 0); src.append(s)
    g = np.random.default_rng(4); idx = g.integers(0, len(V), 5200)
    for i in idx:
        q = bpy.data.objects.new('i', src[g.integers(5)].data); bl.S.collection.objects.link(q); s = min(.05, .0045 * g.random() ** -.62); q.location = V[i] * (1 + .15 * s); q.scale = (s, s * g.uniform(.7, 1), s * g.uniform(.6, 1)); q.rotation_euler = g.uniform(0, 6.28, 3)
    return o, V
if __name__ == '__main__':
    bl.init(int(sys.argv[2]), int(sys.argv[3])); o, V = build(); o.rotation_euler = (0, 0, 0); bl.sun((-.78, -.16, .42), 7.5, (1, .95, .88), .5); bl.sun((.7, .5, -.5), .10, (.45, .6, 1), 40); bl.setcam((.10, -6.3, .45), (0, 1, -.125), (.30, 0, 1), 47); bl.S.render.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)

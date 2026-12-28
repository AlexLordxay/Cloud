# Порошинка потоку (~1–3 мм) під час входу в атмосферу: пористе тіло, передній бік розжарений. grain.py out.exr spp res%
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl; from eh1 import ico, fb
DIR = np.array([.60, -.28, -.75]); DIR = DIR / np.linalg.norm(DIR)      # напрям польоту (камера дивиться вздовж +y)
def build(n=700):
    P, F = ico(n); w = fb(P * 2.1 + 3, 3, 5) - .5; r = 1 + .75 * w + .30 * (fb(P * 5.2, 4, 15) - .5); g = np.random.default_rng(8); C = g.normal(size=(150, 3)); C /= np.linalg.norm(C, axis=1, keepdims=True)
    for c, a in zip(C, g.uniform(.05, .22, 150)): d = np.arccos(np.clip(P @ c, -1, 1)) / a; r -= .55 * a * np.exp(-d ** 4)      # пори
    r += .07 * (fb(P * 17, 5, 30) - .5); V = P * r[:, None] * np.array([1.15, .95, .9]); f = np.clip((P @ DIR + .12 + .55 * (fb(P * 4.3, 5, 77) - .5)) / .95, 0, 1) ** 1.7
    m = bl.mat('g', (.055, .045, .04), .85); b = m.node_tree.nodes['Principled BSDF']; at = bl.node(m, 'ShaderNodeAttribute', attribute_name='h'); tc = bl.node(m, 'ShaderNodeTexCoord'); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=11.0, Detail=11.0, Roughness=.7); bl.link(m, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(m, 'ShaderNodeBump', Strength=.9, Distance=.05); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], b.inputs['Normal'])
    mul = bl.node(m, 'ShaderNodeMath', operation='MULTIPLY'); mr = bl.node(m, 'ShaderNodeMapRange'); mr.inputs[1].default_value = .32; mr.inputs[2].default_value = .68; mr.inputs[3].default_value = .35; mr.inputs[4].default_value = 1.35; bl.link(m, nz.outputs[0], mr.inputs[0]); bl.link(m, at.outputs['Fac'], mul.inputs[0]); bl.link(m, mr.outputs[0], mul.inputs[1])
    cr = bl.node(m, 'ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .05; e[0].color = (0, 0, 0, 1); e[1].position = 1; e[1].color = (1, .86, .62, 1)
    for p, c in ((.22, (.16, .010, .001, 1)), (.45, (.75, .10, .008, 1)), (.70, (1, .42, .08, 1))): q = e.new(p); q.color = c
    bl.link(m, mul.outputs[0], cr.inputs[0]); bl.link(m, cr.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.7
    o = bl.mesh('grain', V, F, None, True, m); t = o.data.attributes.new('h', 'FLOAT', 'POINT'); t.data.foreach_set('value', f.astype(np.float32)); return o
if __name__ == '__main__':
    bl.init(int(sys.argv[2]), int(sys.argv[3])); build(); bl.bg(.10, .16, .30, .25); bl.sun((-.5, .75, .5), 1.6, (.45, .62, 1), 12); bl.sun(tuple(DIR), 2.4, (.55, .95, .85), 60); bl.setcam((-.55, -9.2, .95), (0, 1, 0), (0, 0, 1), 44); bl.S.render.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)

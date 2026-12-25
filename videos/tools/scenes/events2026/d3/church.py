# Дерев'яна карпатська церква (3D, Blender) — силует перед Місяцем: python3 church.py -> work/events2026/church.png
import os, sys, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, numpy as np, bl
from mathutils import Vector
bl.init(96, 100); S = bl.S; S.render.resolution_x, S.render.resolution_y = 1000, 1150; S.view_settings.view_transform = 'Standard'; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
wood = bl.mat('wood', (.075, .042, .024), .8); b = wood.node_tree.nodes['Principled BSDF']; tc = bl.node(wood, 'ShaderNodeTexCoord'); wv = bl.node(wood, 'ShaderNodeTexWave', Scale=1.9, Distortion=.6); wv.bands_direction = 'Z'; bl.link(wood, tc.outputs['Object'], wv.inputs[0]); bp = bl.node(wood, 'ShaderNodeBump', Strength=.9, Distance=.12); bl.link(wood, wv.outputs[1], bp.inputs['Height']); bl.link(wood, bp.outputs[0], b.inputs['Normal'])
shin = bl.mat('shingle', (.045, .032, .026), .85); br = bl.node(shin, 'ShaderNodeTexBrick', Scale=3.0); bl.link(shin, bl.node(shin, 'ShaderNodeTexCoord').outputs['Object'], br.inputs[0]); bq = bl.node(shin, 'ShaderNodeBump', Strength=.7, Distance=.06); bl.link(shin, br.outputs['Fac'], bq.inputs['Height']); bl.link(shin, bq.outputs[0], shin.node_tree.nodes['Principled BSDF'].inputs['Normal'])
snow = bl.mat('snow', (.86, .90, .97), .7); n = bl.node(snow, 'ShaderNodeTexNoise', Scale=2.2, Detail=6.0); bn = bl.node(snow, 'ShaderNodeBump', Strength=.35, Distance=.15); bl.link(snow, n.outputs[0], bn.inputs['Height']); bl.link(snow, bn.outputs[0], snow.node_tree.nodes['Principled BSDF'].inputs['Normal'])
gold = bl.mat('gold', (.75, .52, .18), .3, .9); win = bpy.data.materials.new('win'); win.use_nodes = True; w = win.node_tree.nodes['Principled BSDF']; w.inputs['Emission Color'].default_value = (1, .50, .13, 1); w.inputs['Emission Strength'].default_value = 3.4; w.inputs['Base Color'].default_value = (0, 0, 0, 1)
def prism(r0, r1, z0, z1, m, c=(0, 0), n=8, rot=math.pi / 8):
    a = np.arange(n) / n * 2 * math.pi + rot; V = [(c[0] + r * math.cos(q), c[1] + r * math.sin(q), z) for r, z in ((r0, z0), (r1, z1)) for q in a]; F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; return bl.mesh('p', V, F, None, False, m)
def roof(r0, r1, z0, z1, c=(0, 0), n=8, rot=math.pi / 8, th=.16):    # ґонтовий намет і шар снігу на ньому
    prism(r0, r1, z0, z1, shin, c, n, rot); k = .93; prism(r0 * k + .02, r1 + (r0 - r1) * .10, z0 + (z1 - z0) * .07 + th, z1 - (z1 - z0) * .06 + th, snow, c, n, rot); prism(r0, 0.01, z0, z0 - .02, shin, c, n, rot)
def cupola(c, z, s):
    bl.lathe('drum', [(0, 0), (.42 * s, 0), (.40 * s, .55 * s), (0, .55 * s)], 16, wood).location = (*c, z); o = bl.lathe('onion', [(.36 * s, 0), (.62 * s, .22 * s), (.70 * s, .48 * s), (.56 * s, .80 * s), (.26 * s, 1.08 * s), (.08 * s, 1.38 * s), (0, 1.55 * s)], 32, shin); o.location = (*c, z + .5 * s)
    q = bl.lathe('cap', [(0, 1.60 * s), (.10 * s, 1.40 * s), (.30 * s, 1.10 * s), (.52 * s, .88 * s), (.50 * s, .84 * s)], 32, snow); q.location = (*c, z + .53 * s); h = z + 2.0 * s
    bl.box('c1', (.07, .07, 1.25 * s), (*c, h + .55 * s), gold); bl.box('c2', (.62 * s, .07, .07), (*c, h + .78 * s), gold); bl.box('c3', (.34 * s, .07, .06), (*c, h + 1.0 * s), gold)
C = [((0, 0), 3.1, 1.0), ((-4.9, 0), 2.2, .72), ((4.9, 0), 2.2, .72)]        # центральний зруб і два бічні
for (c, r, k) in C:
    prism(r * 1.02, r, -1.2, 3.2 * k + .6, wood, c, 4, math.pi / 4) if k < 1 else prism(r, r * .98, -.6, 4.2, wood, c)
    z = 3.2 * k + .6 if k < 1 else 4.2; n, rt = (4, math.pi / 4) if k < 1 else (8, math.pi / 8)
    roof(r * 1.38, r * .62, z - .25, z + 2.1 * k, c, n, rt); prism(r * .58, r * .56, z + 2.0 * k, z + 3.5 * k, wood, c); roof(r * .86, .20 * k, z + 3.35 * k, z + 6.1 * k, c); cupola(c, z + 5.9 * k, .95 * k)
prism(3.6, 3.4, 1.9, 2.0, shin, (0, 0)); roof(4.5, 3.0, 1.75, 2.75)                     # опасання
for x, z, ww, hh in ((-.85, 3.35, .42, .62), (.85, 3.35, .42, .62), (-4.9, 1.7, .5, .8), (4.9, 1.7, .5, .8), (0, 7.0, .40, .55)):
    y = -2.98 if abs(x) < 1 and z < 5 else (-1.62 if abs(x) > 1 else -1.72); bl.box('w', (ww, .08, hh), (x, y, z), win); bl.box('m', (.05, .10, hh), (x, y - .02, z), wood); bl.box('m', (ww, .10, .05), (x, y - .02, z + .08), wood)
bl.box('door', (1.1, .12, 1.7), (0, -2.95, .85), win); bl.box('d2', (.08, .14, 1.7), (0, -2.98, .85), wood)
g = np.random.default_rng(2); nx = 90; X, Y = np.meshgrid(np.linspace(-14, 14, nx), np.linspace(-9, 9, nx), indexing='ij'); Z = -.012 * X ** 2 - .02 * Y ** 2 + .16 * np.sin(X * .7) * np.cos(Y * .5); bl.mesh('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid_faces(nx, nx), None, True, snow)
bl.sun((.12, .95, .30), 2.6, (1, .84, .62), 2.0); bl.bg(.16, .24, .46, .26)
for x in (-.85, .85, 0, -4.9, 4.9): l = bpy.data.lights.new('l', 'POINT'); l.energy = 26; l.color = (1, .5, .16); l.shadow_soft_size = .4; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = (x, -4.1 if abs(x) < 2 else -2.9, 1.5)
bl.setcam((0, -160, 9.0), (0, 1, -.022), (0, 0, 1), 6.1); S.render.filepath = os.path.join(bl.TOOLS, 'work', 'events2026', 'church.png'); bpy.ops.render.render(write_still=True)

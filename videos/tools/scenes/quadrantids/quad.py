# Стінний Квадрант — латунний інструмент (Blender), обриси за картою Боде 1801 р.: python3 scenes/quadrantids/quad.py out.exr spp   (вісь у — вниз від вершини, радіус дуги 1)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'events2026', 'd3'))
import bpy, bl
HALF = 47.0; VIEW = (0.0, -.50, 1.66)      # центр кадру (x, y) і висота кадру в одиницях радіуса
def pol(r, a): a = math.radians(a); return np.array([r * math.sin(a), -r * math.cos(a)])
def brass():
    m = bl.mat('brass', (.60, .36, .11), .34, 1.0); b = m.node_tree.nodes['Principled BSDF']; tc = bl.node(m, 'ShaderNodeTexCoord'); n = bl.node(m, 'ShaderNodeTexNoise', Scale=6.0, Detail=9.0, Roughness=.66); bl.link(m, tc.outputs['Object'], n.inputs['Vector']); r = bl.node(m, 'ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .34; e[0].color = (.20, .105, .035, 1); e[1].position = .62; e[1].color = (.66, .41, .14, 1); bl.link(m, n.outputs[0], r.inputs[0]); bl.link(m, r.outputs[0], b.inputs['Base Color'])
    n2 = bl.node(m, 'ShaderNodeTexNoise', Scale=60.0, Detail=5.0); mr = bl.node(m, 'ShaderNodeMapRange'); mr.inputs[3].default_value = .24; mr.inputs[4].default_value = .56; bl.link(m, n2.outputs[0], mr.inputs[0]); bl.link(m, mr.outputs[0], b.inputs['Roughness']); bp = bl.node(m, 'ShaderNodeBump', Strength=.25, Distance=.004); bl.link(m, n2.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], b.inputs['Normal']); return m
def beam(a, b, w, h, z, m, bev=.006):
    a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); o = bl.box('b', (L, w, h), (0, 0, 0), m, None, bev); c = (a + b) / 2; o.location = (c[0], c[1], z); o.rotation_euler = (0, 0, math.atan2(*(b - a)[::-1])); return o
def arc(r0, r1, a0, a1, z0, z1, m, n=160):
    V = []; F = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1)): p = pol(r, a); V.append((p[0], p[1], z))
    for i in range(n):
        for k in range(4): q, w = i * 4 + k, i * 4 + (k + 1) % 4; F.append((q, w, w + 4, q + 4))
    F += [(0, 1, 2, 3), (4 * n + 3, 4 * n + 2, 4 * n + 1, 4 * n)]; o = bl.mesh('arc', V, F, None, False, m); b = o.modifiers.new('b', 'BEVEL'); b.width = .004; b.segments = 2; b.limit_method = 'ANGLE'; return o
def build():
    m = brass(); dk = bl.mat('dk', (.02, .012, .006), .6); bolt = bl.mat('bolt', (.50, .30, .10), .25, 1.0); A = lambda r, s: pol(r, s * HALF)
    for s in (-1, 1): beam(A(-.01, s), A(1.0, s), .052, .05, 0, m)
    arc(.945, 1.012, -HALF - 3.2, HALF + 3.2, -.02, .035, m); arc(.958, .962, -HALF, HALF, .034, .0365, dk); arc(.984, .987, -HALF, HALF, .034, .0365, dk)
    for k in range(91):      # поділки 0…90°
        a = -HALF + 2 * HALF * k / 90; L = .024 if k % 10 == 0 else .015 if k % 5 == 0 else .009; p, q = pol(.987, a), pol(.987 + L, a); beam(p, q, .0016 if k % 10 else .0026, .003, .0355, dk, 0)
    w, h, z = .026, .030, -.004; y1, y2 = .40, .70; X = lambda y: y * math.tan(math.radians(HALF)); LIM = lambda x: -math.sqrt(.95 ** 2 - x * x); P = lambda x, y: (x, -y)
    beam(P(-X(y1), y1), P(X(y1), y1), w, h, z, m); beam(P(-X(y2), y2), P(X(y2), y2), w, h, z, m)
    N = [(-X(y1), y1), (0, y1), (X(y1), y1), (-X(y1), y2), (0, y2), (X(y1), y2), (-X(y2), y2), (X(y2), y2)]
    for x in (-X(y1), 0, X(y1)): beam(P(x, y1), (x, LIM(x)), w, h, z, m)
    for a, b in ((N[0], N[4]), (N[1], N[3]), (N[1], N[5]), (N[2], N[4]), ((-X(.22), .22), N[1]), ((X(.22), .22), N[1]), ((-X(.56), .56), N[3]), ((X(.56), .56), N[5])): beam(P(*a), P(*b), w * .86, h, z - .002, m)
    for x, y in (N[3], N[4], N[5]):
        for d in (-1, 1): x2 = x + d * .20; beam(P(x, y), (x2, LIM(x2)), w * .86, h, z - .002, m)
    for x, y in N[:6] + [(-X(.22), .22), (X(.22), .22), (-X(.56), .56), (X(.56), .56)]: o = bl.lathe('n', [(0, .022), (.012, .021), (.021, .012), (.023, 0)], 28, bolt); o.location = (x, -y, .012)
    # зорова труба на осі
    a = -9.0; p, q = pol(-.075, a), pol(1.07, a); bl.cyl('t', (*p, .075), (*q, .075), .021, m, 36); [bl.cyl('r', (*pol(r, a), .075), (*pol(r + d, a), .075), rr, m, 36) for r, d, rr in ((-.095, .05, .029), (.12, .018, .026), (.52, .018, .026), (.90, .018, .026), (1.03, .07, .027))]
    beam(pol(-.02, a), pol(1.0, a), .030, .018, .045, m); o = bl.lathe('ax', [(0, .115), (.018, .113), (.034, .098), (.036, .03), (.046, .026), (.048, 0)], 40, bolt); o.location = (0, 0, .02)
if __name__ == '__main__':
    bl.init(int(sys.argv[2]), 100); S = bl.S; S.render.resolution_x = S.render.resolution_y = 1800; S.cycles.max_bounces = 6; build()
    def area(loc, e, size, col):
        from mathutils import Vector
        l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new('a', l); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(loc) - Vector((0, -.5, 0))).to_track_quat('Z', 'Y').to_euler()
    area((-1.6, 1.0, 1.5), 34, .8, (1, .80, .55)); area((1.7, -1.4, .9), 9, .7, (.55, .72, 1)); area((.2, .9, 2.4), 12, 1.6, (1, .9, .75)); bl.bg(.20, .16, .12, .25)
    c = S.camera; c.data.type = 'ORTHO'; c.data.ortho_scale = VIEW[2]; c.location = (VIEW[0], VIEW[1], 6); c.rotation_euler = (0, 0, 0); S.render.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)

# Світанок 1.01.2027 на Говерлі (Blender/Cycles). З videos/tools:
#   svitanok.py still <spp> <res%> [проходи…]  нерухомий краєвид: d_sky.exr, d_sun{0,1,2}.exr (Сонце на −0,6°, 0,5°, 1,8°)
#   svitanok.py flag <t0> <t1> <spp> <res%>    прапор, що майорить: exr/flag/f_%05d.exr
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, gory as G, dcam as D
from zcam import fbm, sst
WK = G.WK; G.terr = D.terr; G.CAM0 = (0, 0, D.CZ); ELS = (-.6, .5, 1.8)
def pole(m):
    g = float(D.terr(np.array([D.POLE[0]]), np.array([D.POLE[1]]))[0]); wood = bl.mat('pole', (.32, .24, .17), .6); x, y = D.POLE; bl.cyl('p', (x, y, g - .5), (x, y, g + D.PH), .040, wood, 20, .030); bl.lathe('k', [(0, .10), (.045, .06), (.050, .0), (.030, -.05), (0, -.06)], 24, bl.mat('knob', (.75, .55, .22), .3, .9)).location = (x, y, g + D.PH + .05)
    return g
def scene(spp, res, full=True):
    bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 5; r = S.render; S.camera.data.clip_start = .5; S.camera.data.clip_end = 2e5; D.dem(); D.M['g']; m = G.mats(bl, V)
    if full:
        r.resolution_x, r.resolution_y = 1350, 2400; far = m.far; [setattr(n.inputs[7], 'default_value', (.17, .19, .20, 1)) for n in far.node_tree.nodes if n.type == 'MIX' and n.inputs[7].default_value[0] < .1]; [setattr(n.inputs['Scale'], 'default_value', .9) for n in far.node_tree.nodes if n.type == 'TEX_NOISE']; [setattr(n.inputs['Distance'], 'default_value', .55) for n in far.node_tree.nodes if n.type == 'BUMP']
        G.ground(bl, m, 0, 0, 0, 1500, 7.5 * (45500 / 7.5) ** np.linspace(0, 1, 3300), (16, .50))
    return m, pole(m)
def light(e): return bl.sun((0, math.cos(math.radians(e)), math.sin(math.radians(e))), math.pi, (1, 1, 1), .53)
def shoot(p): bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p); print('готово', p, flush=True)
def campose(t, k=1.0): yaw, pt, fv = D.cam_d(t); return G.cam(pt, fv * k, yaw)
from svit_still import STILL
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'still':
        scene(int(a[2]), int(a[3])); G.passes(bl); bl.setcam(*G.cam(STILL[1], STILL[2], STILL[0])); O = os.path.join(WK, os.environ.get('OUTD', 'still')); os.makedirs(O, exist_ok=True); s = None
        for n in a[4:] or ('sky', 'sun0', 'sun1', 'sun2'):
            p = os.path.join(O, f'd_{n}.exr')
            if os.path.exists(p): continue
            if s: bpy.data.objects.remove(s); s = None
            if n == 'sky': bl.bg(1, 1, 1, 1.0)
            else: bl.bg(0, 0, 0, 0.0); s = light(ELS[int(n[3])])
            shoot(p)
    else:
        f0, f1 = int(round(float(a[2]) * 30)), int(round(float(a[3]) * 30)); O = os.path.join(WK, 'exr', os.environ.get('OUTF', 'flag')); os.makedirs(O, exist_ok=True); m, g = scene(int(a[4]), int(a[5]), False); r = bl.S.render; r.resolution_x, r.resolution_y = 1080, 1920; G.passes(bl); cl = bpy.data.materials.new('cloth'); cl.use_nodes = True; N = cl.node_tree; out = N.nodes['Material Output']; [N.nodes.remove(n) for n in list(N.nodes) if n.type == 'BSDF_PRINCIPLED']
        uv = N.nodes.new('ShaderNodeUVMap'); sp = N.nodes.new('ShaderNodeSeparateXYZ'); N.links.new(uv.outputs[0], sp.inputs[0]); rp = N.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[1].color = (.012, .072, .36, 1); rp.color_ramp.elements[0].position = .497; rp.color_ramp.elements[0].color = (.82, .60, .030, 1); rp.color_ramp.elements[1].position = .503; N.links.new(sp.outputs[1], rp.inputs[0]); wv = N.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 220.0; tc = N.nodes.new('ShaderNodeTexCoord'); N.links.new(uv.outputs[0], wv.inputs['Vector']); bp = N.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .01; N.links.new(wv.outputs[0], bp.inputs['Height'])
        di = N.nodes.new('ShaderNodeBsdfDiffuse'); tr = N.nodes.new('ShaderNodeBsdfTranslucent'); mx = N.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .58; hb = N.nodes.new('ShaderNodeValToRGB'); hb.color_ramp.elements[0].position = .018; hb.color_ramp.elements[1].position = .021; N.links.new(sp.outputs[0], hb.inputs[0]); mc = N.nodes.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.inputs[6].default_value = (.62, .60, .55, 1); N.links.new(hb.outputs[0], mc.inputs[0]); N.links.new(rp.outputs[0], mc.inputs[7]); [N.links.new(mc.outputs[2], q.inputs['Color']) for q in (di, tr)]; [N.links.new(bp.outputs[0], q.inputs['Normal']) for q in (di, tr)]; N.links.new(di.outputs[0], mx.inputs[1]); N.links.new(tr.outputs[0], mx.inputs[2]); N.links.new(mx.outputs[0], out.inputs[0])
        nu, nv = 220, 120; UV = np.stack(np.meshgrid(np.linspace(0, 1, nu), 1 - np.linspace(0, 1, nv), indexing='ij'), -1).reshape(-1, 2); o = bl.mesh('flag', D.flag(0.0).reshape(-1, 3), bl.grid_faces(nu, nv), UV, True, cl); o.location = (D.POLE[0] + .04, D.POLE[1], g + D.PH - .10); s = bl.sun((0, 1, .01), 1.0, (1, 1, 1), .53); from mathutils import Vector; bl.bg(.30, .36, .50, .42); r.use_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .48, 1.0, .08, .80
        for f in range(f0, f1 + 1, int(a[6]) if len(a) > 6 else 1):
            p = os.path.join(O, f'f_{f:05d}.exr')
            if os.path.exists(p): continue
            t = f / 30; e = D.el(t); o.data.vertices.foreach_set('co', D.flag(t).reshape(-1, 3).astype(np.float32).ravel()); o.data.update(); s.rotation_euler = Vector((0, math.cos(math.radians(e)), math.sin(math.radians(e)))).to_track_quat('Z', 'Y').to_euler(); q = float(np.clip((e + 1.08) / .6, 0, 1)); s.data.energy = 5.2 * q; w = float(np.clip((e + .8) / 3.0, 0, 1)); s.data.color = (1, .50 + .24 * w, .22 + .24 * w); bl.setcam(*campose(t)); bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p)

# Рухомий космонавт (Blender/Cycles), прозоре тло. З videos/tools:
#   python3 scenes/spacecold/kosmo3d.py <сцена> <spp> <res%> t0 t1 крок   -> work/spacecold/exr/<сцена>/f_%05d.exr (готові пропускаються);   TEST=1 … -> exr/test/
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import tlo; from tlo import K, F3, ez
import astro as Q, bl, bpy; from mathutils import Euler, Vector, Matrix
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
# центр скла шолома в кадрі (x, віддаль, z), поворот, іній
def gachok(t):
    w = ez((t - 2.9) / 7.0); d = math.exp(math.log(2.10) + (math.log(52.0) - math.log(2.10)) * w) + .10 * sm(t / 3); k = d / 2.10; sx, sy = (.15 * (1 - w) + .02 * w), (.055 * (1 - w) + .115 * w); return (sx * d / 2.1 * 1.0, d, sy * d * (1 if w > 0 else 1)), (-6 + 3 * math.sin(t * .35), -4 - 7 * w + 2 * math.sin(t * .28), 138 + 2.2 * t + 20 * w), .6
SH = {
    'gachok': dict(pos=gachok, sun=60, col=(1, .80, .58), env='gachok', ek=2.2, fill=24, glare=1, pose=lambda t: t + .5),
    'shlem': dict(pos=lambda t: ((.005, .62 - .05 * sm((t - 10) / 2.6), -.005), (-13 + 1.0 * math.sin(t), 2, 184 + 3 * (t - 11.2)), .52), sun=5.5, col=(1, .96, .90), env='shlem', ek=.62, fill=0, glare=0, pose=lambda t: t - 9),
    'noch': dict(pos=lambda t: ((.16, 2.15 - .12 * sm((t - 35) / 6), .03), (-5 + 2 * math.sin(t * .5), -5, 152 + 3.0 * (t - 35)), ez((t - 36.0) / 4.6) * 1.05), sun=10, col=(1, .94, .86), env='noch', env2='noch2', ek=1.0, fill=15, glare=0, pose=lambda t: t - 34),
    'podykh': dict(pos=lambda t: ((0, .50 - .05 * sm((t - 41) / 6), -.004), (-9, 1.5 * math.sin(t * .6), 180 + 1.2 * (t - 44)), .50), sun=12, col=(1, .78, .55), env='podykh', ek=1.3, fill=9, glare=0, pose=lambda t: t - 40),
    'vody': dict(pos=lambda t: ((.03, 2.30 - .16 * sm((t - 60) / 7), .27), (-3 + 1.5 * math.sin(t * .5), 3, 196 - 3.4 * (t - 60)), 0), sun=9, col=(1, .96, .90), env='vody', ek=.55, fill=10, glare=0, pose=lambda t: t - 59)}
def world(z, ek, S_=None, glare=0):
    S = bl.S; EN = z * 1.0; h, w, _ = EN.shape
    if glare: an = np.degrees(np.arccos(np.clip(tlo.dirs(h, w) @ S_, -1, 1)))[..., None]; EN = EN + (2.6 * np.exp(-an / 9) + .34 * np.exp(-an / 34)) * F3((1, .66, .34))
    im = bpy.data.images.new('env', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; px = np.ones((h, w, 4), F3); px[..., :3] = EN[::-1]; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); N = S.world.node_tree; t = N.nodes.new('ShaderNodeTexEnvironment'); t.image = im; tc = N.nodes.new('ShaderNodeTexCoord'); mp = N.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(-90)); N.links.new(tc.outputs['Generated'], mp.inputs[0]); N.links.new(mp.outputs[0], t.inputs[0]); return t
def breath():
    """пляма від подиху зсередини скла: BREATH — розмір 0…1"""
    m = bpy.data.materials['a25']; N = m.node_tree; L = N.links.new; out = N.nodes['Material Output']; src = out.inputs[0].links[0].from_socket; mp = bl.node(m, 'ShaderNodeMapRange', data_type='FLOAT_VECTOR'); L(Q.rest(m), mp.inputs['Vector']); mp.inputs[7].default_value = tuple(Q.VIS['lo']); mp.inputs[8].default_value = tuple(Q.VIS['hi']); sp = bl.node(m, 'ShaderNodeSeparateXYZ'); L(mp.outputs['Vector'], sp.inputs[0])
    def mth(op, a, c=0.0): n = bl.node(m, 'ShaderNodeMath', operation=op); [(L(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v)) for i, v in enumerate((a, c))]; return n.outputs[0]
    dx = mth('MULTIPLY', mth('SUBTRACT', sp.outputs[0], .5), 1.0); dz = mth('MULTIPLY', mth('SUBTRACT', sp.outputs[2], .30), 1.35); r = mth('SQRT', mth('ADD', mth('MULTIPLY', dx, dx), mth('MULTIPLY', dz, dz))); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=16.0, Detail=8.0, Roughness=.6); L(Q.rest(m), nz.inputs['Vector']); r = mth('ADD', r, mth('MULTIPLY', mth('SUBTRACT', nz.outputs[0], .5), .16)); mr = bl.node(m, 'ShaderNodeMapRange'); mr.name = 'BREATH'; L(r, mr.inputs[0]); mr.inputs[1].default_value = .30; mr.inputs[2].default_value = .10
    fg = bl.node(m, 'ShaderNodeBsdfPrincipled'); fg.inputs['Base Color'].default_value = (.60, .66, .72, 1); fg.inputs['Roughness'].default_value = .75; mx = bl.node(m, 'ShaderNodeMixShader'); L(mth('MULTIPLY', mr.outputs[0], .78), mx.inputs[0]); L(src, mx.inputs[1]); L(fg.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
def tubes():
    """скафандр стає прозорим за хвилею згори донизу (WAVE), під ним — костюм охолодження з трубками води"""
    from scipy.spatial import cKDTree
    wv = []
    for m in [x for x in bpy.data.materials if x.name.startswith('a') and x.name[1:].isdigit() and int(x.name[1:]) not in (24, 25, 27, 28, 29)]:      # шолом лишається
        N = m.node_tree; L = N.links.new; out = N.nodes['Material Output']; src = out.inputs[0].links[0].from_socket; sp = bl.node(m, 'ShaderNodeSeparateXYZ'); L(Q.rest(m), sp.inputs[0]); mr = bl.node(m, 'ShaderNodeMapRange'); mr.name = 'WAVE'; L(sp.outputs[2], mr.inputs[0]); mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 1; lw = bl.node(m, 'ShaderNodeLayerWeight'); lw.inputs[0].default_value = .22; q = bl.node(m, 'ShaderNodeMapRange'); L(lw.outputs['Facing'], q.inputs[0]); q.inputs[3].default_value = .93; q.inputs[4].default_value = .42; k = bl.node(m, 'ShaderNodeMath', operation='MULTIPLY'); L(mr.outputs[0], k.inputs[0]); L(q.outputs[0], k.inputs[1]); tr = bl.node(m, 'ShaderNodeBsdfTransparent'); mx = bl.node(m, 'ShaderNodeMixShader'); L(k.outputs[0], mx.inputs[0]); L(src, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
PODS = None
def main(shot, spp, res, t0, t1, step):
    C = SH[shot]; bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 24; S.cycles.adaptive_threshold = .05; S.cycles.sample_clamp_indirect = 4; bl.setcam((0, 0, 0), (0, 1, 0), (0, 0, 1), 50); js = os.path.join(K, 'a1.json' if shot in ('gachok', 'noch') else 'a2.json'); R = Q.load(js, .6 if shot != 'vody' else 0); R.rotation_mode = 'XYZ'
    cam0 = tlo.cam(shot, t0)[2]; e1 = np.load(os.path.join(K, f"env_{C['env']}.npz"))['env']; W = S.world.node_tree; a = world(e1, 1, tlo.cam(shot, (t0 + t1) / 2)[2], C['glare']); mix = W.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; W.links.new(a.outputs[0], mix.inputs[6]); mix.inputs[0].default_value = 0
    if 'env2' in C: b = world(np.load(os.path.join(K, f"env_{C['env2']}.npz"))['env'], 1); W.links.new(b.outputs[0], mix.inputs[7])
    W.links.new(mix.outputs[2], W.nodes['Background'].inputs[0]); W.nodes['Background'].inputs[1].default_value = C['ek']; sun = bl.sun((0, 0, 1), C['sun'], C['col'], .53)
    def area(p, t_, e, s, col):
        if e <= 0: return
        l = bpy.data.lights.new('f', 'AREA'); l.energy = e; l.size = s; l.color = col; o = bpy.data.objects.new('f', l); o.location = p; S.collection.objects.link(o); o.rotation_euler = (Vector(p) - Vector(t_)).to_track_quat('Z', 'Y').to_euler(); o.visible_glossy = False; return o
    f1 = area((-2.2, -.6, 1.2), (0, 2, 0), C['fill'], 1.6, (.62, .78, 1)); f2 = area((1.6, .2, -2.2), (0, 2, 0), C['fill'] / 2, 2.5, (.45, .62, 1))
    if shot == 'podykh': breath()
    if shot == 'vody': import kostium; kostium.build(R, js); tubes()
    d = os.path.join(K, 'exr', 'test' if os.environ.get('TEST') else shot); os.makedirs(d, exist_ok=True); f = round(t0 * 30)
    while f <= round(t1 * 30):
        p = os.path.join(d, f'f_{f:05d}.exr'); t = f / 30; f += step
        if os.path.exists(p) and not os.environ.get('TEST'): continue
        P, rot, fr = C['pos'](t); E_ = Euler([math.radians(v) for v in rot]); Q.pose(js, C['pose'](t)); R.rotation_euler = E_; R.location = Vector(P) - E_.to_matrix() @ Vector([float(v) for v in Q.VIS['c']])
        if shot != 'vody': Q.frost(fr)
        Sv = tlo.cam(shot, t)[2]; sun.rotation_euler = Vector([float(v) for v in Sv]).to_track_quat('Z', 'Y').to_euler(); day = 1.0
        if shot == 'noch': al = 90 - math.degrees(math.acos(max(-1, min(1, float(Sv @ np.array([0, -math.sin(math.radians(-27)), math.cos(math.radians(-27))])))))); day = sm((al + 21) / 14); mix.inputs[0].default_value = 1 - sm((al + 14) / 18); sun.data.energy = C['sun'] * day; sun.data.color = (1, .94 - .25 * (1 - day), .86 - .45 * (1 - day)); W.nodes['Background'].inputs[1].default_value = .55 + 1.6 * (1 - sm((al + 14) / 18))
        if shot == 'gachok' and f1: k = max(1, P[1] / 2.2); f1.data.energy = C['fill'] * k * k; f2.data.energy = C['fill'] / 2 * k * k; f1.location = Vector((-2.2, -.6, 1.2)) + Vector((P[0], P[1] - 2.1, P[2])) ; f2.location = Vector((1.6, .2, -2.2)) + Vector((P[0], P[1] - 2.1, P[2])); f1.data.energy = C['fill']; f2.data.energy = C['fill'] / 2
        if shot == 'podykh': b = math.exp(-max(0, t - 43.0) / .9) if t > 43.0 else .55 + .45 * math.sin((t - 41) * 2.6 - .6); n = bpy.data.materials['a25'].node_tree.nodes['BREATH']; n.inputs[1].default_value = .02 + .33 * b; n.inputs[2].default_value = -.16 + .28 * b
        if shot == 'vody':
            z = 1.0 - 2.15 * ez((t - 61.1) / 2.6)
            for m in bpy.data.materials:
                n = m.node_tree and m.node_tree.nodes.get('WAVE')
                if n: n.inputs[1].default_value = z; n.inputs[2].default_value = z + .10
            kostium.flow(t)
        S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p)
    print('KOSMO_OK', shot, flush=True)
if __name__ == '__main__': a = sys.argv; main(a[1], int(a[2]), int(a[3]), float(a[4]), float(a[5]), int(a[6]))

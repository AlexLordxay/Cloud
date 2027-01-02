# Пульт 1960-х із телемонітором (Blender/Cycles): на екрані — справжній кадр запису NASA 14.12.1966, стрілка тиску падає
# python3 pult.py <кадр.png> <вихід.png> <spp> <res%> [тиск 0…1]      1 одиниця = 10 см
import bpy, sys, math, random, os
from PIL import Image, ImageFilter, ImageDraw, ImageFont
import numpy as np
src, out, spp, res = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); P = float(sys.argv[5]) if len(sys.argv) > 5 else .22
T = os.path.dirname(os.path.abspath(out)); HERE = os.path.dirname(os.path.abspath(__file__)); rnd = random.Random(4)
# --- картинка екрана: 4:3 довкола людини, плавне збільшення, рядки розгортки
im = Image.open(src).convert('L'); w, h = im.size; cw = int(h * 4 / 3); x0 = min(w - cw, int(w * .235)); im = im.crop((x0, 2, x0 + cw, h - 2)).resize((1600, 1200), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
a = np.asarray(im, np.float32) / 255; a = np.clip((a - .06) / .9, 0, 1) ** 1.25; yy = np.arange(1200)[:, None]; a *= .80 + .20 * np.cos(yy * 2 * math.pi / 4.0) ; a += np.random.default_rng(1).normal(0, .018, a.shape)
c = np.stack([a * .86, a * .97, a * 1.0], -1); Image.fromarray((np.clip(c, 0, 1) * 255).astype('uint8')).save(T + '/scr.png')
# --- циферблат
D = Image.new('RGB', (1000, 1000), (226, 220, 200)); d = ImageDraw.Draw(D); F = ImageFont.load_default(size=78)
ang = lambda q: math.radians(225 - 270 * q)
for i in range(41):
    q = i / 40; b = i % 10 == 0; r0 = 350 if b else 385; d.line([500 + r0 * math.cos(ang(q)), 500 - r0 * math.sin(ang(q)), 500 + 430 * math.cos(ang(q)), 500 - 430 * math.sin(ang(q))], fill=(25, 24, 22), width=12 if b else 5)
    if b: d.text((500 + 280 * math.cos(ang(q)), 500 - 280 * math.sin(ang(q))), str(i // 10), font=F, fill=(25, 24, 22), anchor='mm')
d.text((500, 700), 'PSI', font=F, fill=(25, 24, 22), anchor='mm'); D.save(T + '/dial.png')
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; C = S.collection
def mat(n, col, rough=.5, metal=0, emit=None, e=0, tex=None, bump=0, glass=False, scale=8):
    m = bpy.data.materials.new(n); m.use_nodes = True; N = m.node_tree; b = N.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    if glass: I['Transmission Weight'].default_value = 1; I['IOR'].default_value = 1.45
    if emit: I['Emission Color'].default_value = (*emit, 1); I['Emission Strength'].default_value = e
    if tex:
        t = N.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(tex); N.links.new(t.outputs[0], I['Base Color'])
        if e: N.links.new(t.outputs[0], I['Emission Color']); I['Emission Strength'].default_value = e
    if bump:   # фарба з подряпинами й пилом
        z = N.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 90; q = N.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value = bump; q.inputs['Distance'].default_value = .02; N.links.new(z.outputs[0], q.inputs['Height']); N.links.new(q.outputs[0], I['Normal'])
        y = N.nodes.new('ShaderNodeTexNoise'); y.inputs['Scale'].default_value = scale * .25; y.inputs['Detail'].default_value = 12; r = N.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .35; r.inputs[2].default_value = .7; r.inputs[3].default_value = rough - .14; r.inputs[4].default_value = rough + .2; N.links.new(y.outputs[0], r.inputs[0]); N.links.new(r.outputs[0], I['Roughness'])
    return m
def add(o, m, bev=0, seg=4):
    o.data.materials.append(m)
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = seg; q.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    return o
def box(s, p, m, bev=.03, seg=4): bpy.ops.mesh.primitive_cube_add(size=1, location=p); o = bpy.context.object; o.scale = s; bpy.ops.object.transform_apply(location=False, rotation=False); return add(o, m, bev, seg)
def cyl(r, l, p, m, bev=.02, v=64): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=l, location=p, rotation=(math.pi / 2, 0, 0), vertices=v); return add(bpy.context.object, m, bev)
def hole(o, cut): q = o.modifiers.new('h', 'BOOLEAN'); q.object = cut; q.solver = 'EXACT'; o.modifiers.move(len(o.modifiers) - 1, 0); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='h'); bpy.data.objects.remove(cut)
grey = mat('g', (.20, .235, .225), .42, .1, bump=.10); dark = mat('d', (.03, .032, .033), .45, bump=.08); steel = mat('s', (.55, .55, .53), .28, 1); blk = mat('k', (.012, .012, .013), .32); rubber = mat('r', (.02, .02, .02), .7); cream = mat('c', (.62, .58, .47), .5)
def screws(w, h, z):
    for x in (-w / 2 + .2, w / 2 - .2):
        for q in (z - h / 2 + .2, z + h / 2 - .2):
            cyl(.085, .07, (x, -.17, q), steel, .02); s = box((.13, .03, .022), (x, -.208, q), blk, 0); s.rotation_euler[1] = rnd.uniform(0, 3)
def panel(h, z, m=grey, W=7.6): o = box((W, .3, h - .05), (0, 0, z), m, .035); screws(W, h, z); return o
for x in (-4.05, 4.05): box((.45, 1.2, 30), (x, .1, 0), dark, .05)
box((40, .4, 40), (0, 3, 0), dark, 0)
# монітор
mp = panel(6.0, 0); cut = box((5.7, 2, 4.4), (0, 0, .25), grey, .45, 10); hole(mp, cut)
K_ = 24
def rr(w, h, r):      # заокруглений прямокутник
    return [(sx * (w / 2 - r) + r * math.cos(a0 + k / K_ * math.pi / 2), sz * (h / 2 - r) + r * math.sin(a0 + k / K_ * math.pi / 2)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)) for k in range(K_ + 1)]
L_ = [(6.15, 4.85, .35, .1), (6.15, 4.85, .35, -.30), (6.05, 4.75, .33, -.40), (5.75, 4.45, .45, -.42), (5.6, 4.3, .5, -.36), (5.35, 4.02, .5, .30), (5.3, 3.97, .5, .8)]; V = [(x, y, z + .25) for w, h, r, y in L_ for x, z in rr(w, h, r)]; m_ = 4 * (K_ + 1)
me = bpy.data.meshes.new('fr'); me.from_pydata(V, [], [(a * m_ + k, a * m_ + (k + 1) % m_, (a + 1) * m_ + (k + 1) % m_, (a + 1) * m_ + k) for a in range(len(L_) - 1) for k in range(m_)]); o = bpy.data.objects.new('fr', me); C.objects.link(o); add(o, blk)
n = 60; V = []; U = []     # опуклий екран
for i in range(n + 1):
    for j in range(n + 1):
        u, v = i / n * 2 - 1, j / n * 2 - 1; V.append((u * 2.85, .22 + .30 * (u * u + .6 * v * v), .25 + v * 2.15)); U.append((i / n, j / n))
Fc = [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)]
me = bpy.data.meshes.new('scr'); me.from_pydata(V, [], Fc); uv = me.uv_layers.new()
for l in me.loops: uv.data[l.index].uv = U[l.vertex_index]
o = bpy.data.objects.new('scr', me); C.objects.link(o); ms = mat('scr', (0, 0, 0), .07, e=1.45, tex=T + '/scr.png'); add(o, ms); ms.node_tree.links.remove(ms.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0])
ms.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.01, .012, .012, 1)
for i in range(5):
    x = -2.4 + i * 1.2; cyl(.27, .12, (x, -.2, -2.55), steel, .03); cyl(.22, .42, (x, -.36, -2.55), blk, .05, 24); k = box((.035, .02, .17), (x, -.58, -2.47), cream, 0); k.rotation_euler[1] = rnd.uniform(-1, 1)
# прилади згори
panel(3.9, 5.0)
ND = {}
def dial(x, z, r, q):
    cyl(r * 1.12, .30, (x, -.2, z), blk, .07, 96); bpy.ops.mesh.primitive_plane_add(size=2 * r, location=(x, -.365, z), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.data.materials.append(dm)
    bpy.ops.mesh.primitive_torus_add(major_radius=r * 1.03, minor_radius=r * .075, location=(x, -.40, z), rotation=(math.pi / 2, 0, 0), major_segments=96, minor_segments=20); add(bpy.context.object, steel)
    A = math.radians(225 - 270 * q); e = ND[len(ND)] = box((r * 1.0, .018, .05 * r), (x + .3 * r * math.cos(A), -.41, z + .3 * r * math.sin(A)), red, 0); e.rotation_euler[1] = -A; cyl(.09 * r, .06, (x, -.42, z), blk, .01)
dt = Image.open(T + '/dial.png'); mk = Image.new('L', dt.size, 0); ImageDraw.Draw(mk).ellipse((4, 4, 996, 996), fill=255); dt.putalpha(mk); dt.save(T + '/dial.png')
dm = mat('dial', (1, 1, 1), .6, tex=T + '/dial.png'); t = [q for q in dm.node_tree.nodes if q.type == 'TEX_IMAGE'][0]; dm.node_tree.links.new(t.outputs[1], dm.node_tree.nodes['Principled BSDF'].inputs['Alpha'])
red = mat('red', (.45, .02, .012), .4)
dial(-1.95, 5.0, 1.35, P); dial(1.35, 5.55, .78, .62); dial(3.0 - .05, 5.55, .62, .35)
for i in range(4):
    x = .75 + i * .78; lit = i == 0; cyl(.2, .16, (x, -.2, 3.9), steel, .03); bpy.ops.mesh.primitive_uv_sphere_add(radius=.155, location=(x, -.27, 3.9), segments=40, ring_count=24); add(bpy.context.object, mat('l%d' % i, (.5, .05, .02) if i < 2 else (.35, .25, .05), .2, emit=(1, .10, .03) if lit else None, e=9 if lit else 0))
# тумблери знизу
panel(3.4, -4.8)
for r in range(2):
    for i in range(7):
        x = -2.9 + i * .97; z = -4.1 - r * 1.35; cyl(.16, .12, (x, -.2, z), steel, .02, 6); up = rnd.random() > .35; bpy.ops.mesh.primitive_cone_add(radius1=.05, radius2=.085, depth=.5, location=(x, -.42, z + (.12 if up else -.12)), rotation=(math.pi / 2 + (-.5 if up else .5), 0, 0)); add(bpy.context.object, steel, .02); box((.5, .02, .13), (x, -.158, z + .45), blk, .01)
panel(4, 9.0, dark); panel(5, -9.1, dark)
def light(p, t, e, s, c):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new('l', l); o.location = p; C.objects.link(o); v = bpy.context.evaluated_depsgraph_get(); import mathutils; o.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler()
light((-9, -7, 11), (0, 0, 3), 2600, 3.0, (1, .80, .56)); light((10, -5, 1), (0, 0, 0), 800, 5, (.55, .72, 1))
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = (.02, .025, .03, 1)
import mathutils
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); C.objects.link(cam); S.camera = cam; p, t = mathutils.Vector((-2.7, -17.5, 2.3)), mathutils.Vector((0, 0, .95)); cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.lens = 46; cd.dof.use_dof = True; cd.dof.focus_distance = (t - p).length; cd.dof.aperture_fstop = .35
ANIM = len(sys.argv) > 8      # … <тиск> <t0> <t1> <крок>: кадри сцени з падінням тиску -> вихід = тека
def needle(k, x, z, r, q): A = math.radians(225 - 270 * q); e = ND[k]; e.location = (x + .3 * r * math.cos(A), e.location[1], z + .3 * r * math.sin(A)); e.rotation_euler[1] = -A
def sm_(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 6; S.render.resolution_x, S.render.resolution_y = 1080, 1920; S.render.resolution_percentage = res; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.cycles.adaptive_threshold = .04
if not ANIM: S.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
else:
    sys.path.insert(0, os.path.join(HERE, '..', 'events2026', 'd3')); S.view_settings.view_transform = 'Raw'; S.view_settings.look = 'None'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'; S.render.use_persistent_data = True; lamp = [bpy.data.materials[f'l{i}'].node_tree.nodes['Principled BSDF'] for i in range(4)]; os.makedirs(out, exist_ok=True)
    for f in range(round(float(sys.argv[6]) * 30), round(float(sys.argv[7]) * 30) + 1, int(sys.argv[8])):
        fp = os.path.join(out, f'f_{f:05d}.exr'); u = f / 30
        if os.path.exists(fp): continue
        w = sm_((u - 50.0) / 5.6); pr = 3.8 if u < 51.3 else .1 + 3.7 * math.exp(-((u - 51.3) / .75) ** 1.5); needle(0, -1.95, 5.0, 1.35, pr / 4); needle(1, 1.35, 5.55, .78, .62 - .05 * sm_((u - 51.5) / 2)); on = u > 51.9 and (u * 2.2) % 1 < .55
        for i, n in enumerate(lamp): n.inputs['Emission Color'].default_value = (1, .10, .03, 1) if i < 2 else (1, .55, .08, 1); n.inputs['Emission Strength'].default_value = (5 if i < 2 and on else 2.0 if i == 2 and u < 51.9 else 0)
        p = mathutils.Vector((-2.7, -17.5, 2.5)).lerp(mathutils.Vector((-.5, -11.6, .55)), w); t = mathutils.Vector((0, 0, 1.6)).lerp(mathutils.Vector((0, 0, .45)), w); cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (t - p).length; S.render.filepath = fp + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(fp + '.part.exr', fp)
    print('PULT_OK')

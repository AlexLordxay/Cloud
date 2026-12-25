# 3D-сцени в Blender/Cycles: python3 bl.py <shot> <t0> <t1> [крок кадрів] [spp]   (з videos/tools) -> work/events2026/exr/<shot>/f_%05d.exr
# Світ — ті самі осі й камера, що в рушії eng.py: небо, Земля, відблиски додаються потім (comp.py).
import bpy, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cams import CAM, FPS
TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..')); MW = os.path.join(TOOLS, 'work', 'moon'); OUT = os.path.join(TOOLS, 'work', 'events2026', 'exr')
S = None
def init(spp=24, res=100, hi=True):
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; r = S.render; r.engine = 'CYCLES'; c = S.cycles
    c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.caustics_reflective = False; c.caustics_refractive = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, res; r.film_transparent = True; r.use_persistent_data = True; r.threads_mode = 'AUTO'
    S.view_settings.view_transform = 'Raw'; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'
    cd = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cd); S.collection.objects.link(co); S.camera = co; cd.sensor_fit = 'VERTICAL'; cd.clip_start = 0.01; cd.clip_end = 1e7
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; bg(0, 0, 0)
def bg(r, g, b, k=1.0): n = S.world.node_tree.nodes['Background']; n.inputs[0].default_value = (r, g, b, 1); n.inputs[1].default_value = k
def setcam(o, f, u, fov):
    f = Vector(f).normalized(); r = f.cross(Vector(u)).normalized(); up = r.cross(f)
    S.camera.matrix_world = Matrix(((r.x, up.x, -f.x, o[0]), (r.y, up.y, -f.y, o[1]), (r.z, up.z, -f.z, o[2]), (0, 0, 0, 1))); S.camera.data.angle_y = math.radians(fov)
def sun(d, e=4.0, col=(1, .97, .92), ang=0.53):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = e; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new('sun', l); S.collection.objects.link(o)
    o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); return o
def mat(name, base=(.8, .8, .8), rough=.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m
def node(m, t, **kw):
    n = m.node_tree.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def link(m, a, b): m.node_tree.links.new(a, b)
def mesh(name, V, F, UV=None, smooth=True, m=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); n, k = F.shape
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(n * k); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * k, k, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(n, k, np.int32))
    if UV is not None: l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', np.asarray(UV, np.float32)[F.ravel()].ravel())
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.full(n, smooth)); o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    if m: me.materials.append(m)
    return o
def grid_faces(a, b, wrap=False):
    i, j = np.mgrid[0:a - 1, 0:(b if wrap else b - 1)]; j2 = (j + 1) % b if wrap else j + 1
    return np.stack([i * b + j, (i + 1) * b + j, (i + 1) * b + j2, i * b + j2], -1).reshape(-1, 4)
def moon_mat(tex='color8k.png', gain=1.0, bump=0.0):
    m = mat('moon', rough=1.0); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = 0.0
    im = bpy.data.images.load(os.path.join(MW, tex)); t = node(m, 'ShaderNodeTexImage', interpolation='Cubic'); t.image = im; g = node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); g.inputs[0].default_value = 1; link(m, t.outputs[0], g.inputs[6]); g.inputs[7].default_value = (gain, gain, gain, 1); link(m, g.outputs[2], b.inputs['Base Color'])
    if bump:
        nz = node(m, 'ShaderNodeTexNoise', Scale=bump, Detail=9.0, Roughness=.62); tc = node(m, 'ShaderNodeTexCoord'); link(m, tc.outputs['Object'], nz.inputs['Vector']); bp = node(m, 'ShaderNodeBump', Strength=.45, Distance=1.6); link(m, nz.outputs[0], bp.inputs['Height']); link(m, bp.outputs[0], b.inputs['Normal'])
    return m
def moon(R=1.0, lat=(-90, 90), lon=(-180, 180), n=(1000, 2000), dem='ldem16', ex=1.0, m=None):
    """Місяць із рельєфом LOLA (радіус R); вісь z — північ, довгота 0 — уздовж +x"""
    d = np.load(os.path.join(MW, dem + '.npy'), mmap_mode='r'); h, w = d.shape; wrap = lon[1] - lon[0] >= 360
    la = np.linspace(lat[1], lat[0], n[0]); lo = np.linspace(lon[0], lon[1], n[1])
    from scipy.ndimage import map_coordinates
    y = (90 - la) / 180 * h - .5; x = (lo + 180) / 360 * w - .5; s = h / 180
    y0, y1 = int(max(0, y.min() - 3)), int(min(h, y.max() + 4)); X = np.arange(int(x.min() - 3), int(x.max() + 4)); sub = np.asarray(d[y0:y1])[:, X % w]
    f = max(1, int((lat[1] - lat[0]) * s / n[0] + .4))
    if f > 1: import cv2; sub = cv2.GaussianBlur(sub, (0, 0), f * .5)
    YY, XX = np.meshgrid(np.clip(y - y0, 0, sub.shape[0] - 1), x - X[0], indexing='ij'); z = map_coordinates(sub, [YY, XX], order=1, mode='nearest')
    r = R * (1 + ex * z / 1737400.0); A, O = np.meshgrid(np.radians(la), np.radians(lo), indexing='ij')
    V = np.stack([r * np.cos(A) * np.cos(O), r * np.cos(A) * np.sin(O), r * np.sin(A)], -1).reshape(-1, 3); UV = np.stack([(np.degrees(O) + 180) / 360, (np.degrees(A) + 90) / 180], -1).reshape(-1, 2)
    return mesh('moon', V, grid_faces(*n), UV, True, m or moon_mat())
def lathe(name, prof, n=96, m=None, smooth=True, z0=0.0):
    p = np.asarray(prof, float); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([p[:, 0:1] * np.cos(a), p[:, 0:1] * np.sin(a), np.repeat(p[:, 1:2] + z0, n, 1)], -1).reshape(-1, 3); o = mesh(name, V, grid_faces(len(p), n, True)[:, ::-1], None, smooth, m)
    mod = o.modifiers.new('e', 'EDGE_SPLIT'); mod.split_angle = math.radians(32); return o
def box(name, size, loc=(0, 0, 0), m=None, parent=None, bev=0.0):
    x, y, z = [s / 2 for s in size]; V = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, V, F, None, False, m); o.location = loc
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2
    if parent: o.parent = parent
    return o
def cyl(name, a, b, r, m=None, n=16, r2=None):
    a, b = Vector(a), Vector(b); L = (b - a).length; r2 = r if r2 is None else r2; o = lathe(name, [(0, 0), (r, 0), (r2, L), (0, L)], n, m); o.location = a; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); return o

# ---------------------------------------------------------------- «Оріон»: командний модуль + європейський службовий модуль, 4 крила батарей
def orion():
    root = bpy.data.objects.new('orion', None); S.collection.objects.link(root); parts = []
    def P(o): o.parent = root; parts.append(o); return o
    # сріблясті теплозахисні плитки: сітка швів + легкі відмінності тону
    tile = mat('tile', (.62, .62, .63), .32, .75); b = tile.node_tree.nodes['Principled BSDF']
    tc = node(tile, 'ShaderNodeTexCoord'); sp = node(tile, 'ShaderNodeSeparateXYZ'); link(tile, tc.outputs['Object'], sp.inputs[0]); at = node(tile, 'ShaderNodeMath', operation='ARCTAN2'); link(tile, sp.outputs[1], at.inputs[0]); link(tile, sp.outputs[0], at.inputs[1])
    mu = node(tile, 'ShaderNodeMath', operation='MULTIPLY'); mu.inputs[1].default_value = 1.6; link(tile, at.outputs[0], mu.inputs[0]); cb = node(tile, 'ShaderNodeCombineXYZ'); link(tile, mu.outputs[0], cb.inputs[0]); link(tile, sp.outputs[2], cb.inputs[1])
    br = node(tile, 'ShaderNodeTexBrick', Scale=4.2); br.inputs['Mortar Size'].default_value = .012; br.inputs['Color1'].default_value = (.70, .70, .72, 1); br.inputs['Color2'].default_value = (.46, .46, .48, 1); br.inputs['Mortar'].default_value = (.05, .05, .055, 1); br.offset = .5
    link(tile, cb.outputs[0], br.inputs['Vector']); link(tile, br.outputs['Color'], b.inputs['Base Color']); bp = node(tile, 'ShaderNodeBump', Strength=.6, Distance=.02); link(tile, br.outputs['Fac'], bp.inputs['Height']); bp.invert = True; link(tile, bp.outputs[0], b.inputs['Normal'])
    white = mat('white', (.80, .80, .78), .45); grey = mat('grey', (.30, .30, .32), .5, .3); dark = mat('dark', (.02, .02, .022), .35, .2); foil = mat('foil', (.75, .72, .66), .28, .9); nz = node(foil, 'ShaderNodeTexNoise', Scale=7.0, Detail=5.0); bf = node(foil, 'ShaderNodeBump', Strength=.45, Distance=.05); link(foil, nz.outputs[0], bf.inputs['Height']); link(foil, bf.outputs[0], foil.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    glass = mat('glass', (.01, .012, .02), .05, .0); noz = mat('nozzle', (.22, .19, .17), .38, .85); red = mat('red', (.55, .03, .02), .5)
    # командний модуль: конус 32,5°, основа 5,03 м
    P(lathe('cm', [(0, 3.30), (.72, 3.30), (.78, 3.22), (.80, 2.92), (.98, 2.86), (2.42, .55), (2.515, .34), (2.50, .16), (2.40, .02), (0, .0)], 160, tile))
    P(lathe('dock', [(0, 3.62), (.46, 3.62), (.52, 3.56), (.52, 3.40), (.70, 3.36), (.74, 3.28)], 64, white)); P(lathe('hatch', [(0, 3.66), (.36, 3.65), (.38, 3.60)], 48, grey))
    for a in (62, 90, 118, -90): # вікна й люк на конусі
        for (zz, wd, hh, mm) in (((1.75, .34, .30, glass),) if a != -90 else ((1.45, .95, 1.15, grey), (1.72, .26, .24, glass))):
            r = 2.42 - (zz - .55) * (2.42 - .98) / (2.86 - .55); th = math.radians(a); n = Vector((math.cos(th) * .848, math.sin(th) * .848, .53)); o = box('win', (wd, hh, .05), (0, 0, 0), mm, None, .03); o.location = Vector((math.cos(th) * r, math.sin(th) * r, zz)) + n * (.012 if mm is grey else .035); o.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); P(o)
    # перехідник і службовий модуль
    P(lathe('cma', [(2.46, .02), (2.50, -.06), (2.50, -.62), (2.30, -.72)], 128, white)); P(lathe('esm', [(2.30, -.72), (2.06, -.80), (2.05, -3.35), (1.95, -3.45), (1.2, -3.5), (0, -3.5)], 128, white))
    for k in range(6): # радіатори
        a = math.radians(60 * k + 30); o = box('rad', (.05, 1.96, 1.95), (0, 0, 0), white, None, .02); o.location = (math.cos(a) * 1.99, math.sin(a) * 1.99, -1.95); o.rotation_euler = (0, 0, a); P(o)
    for z in (-.86, -1.0, -3.0): P(lathe('band', [(2.075, z), (2.09, z - .02), (2.09, z - .07), (2.075, z - .09)], 128, grey))
    P(lathe('back', [(1.98, -3.46), (1.2, -3.62), (.55, -3.66), (0, -3.66)], 96, foil))
    P(lathe('noz', [(.20, -3.6), (.24, -3.8), (.42, -4.15), (.58, -4.6), (.66, -5.05), (.64, -5.05), (.54, -4.6), (.38, -4.15), (.16, -3.8), (0, -3.8)], 96, noz))
    for k in range(4):
        for s in (-1, 1): a = math.radians(90 * k + 45 + s * 9); P(cyl('aux', (math.cos(a) * 1.45, math.sin(a) * 1.45, -3.5), (math.cos(a) * 1.5, math.sin(a) * 1.5, -3.95), .05, noz, 20, .16))
        a = math.radians(90 * k); 
        for zz in (-1.35, -2.75): o = box('rcs', (.18, .34, .30), (math.cos(a) * 2.12, math.sin(a) * 2.12, zz), grey, None, .03); o.rotation_euler = (0, 0, a); P(o); [P(cyl('rn', Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, zz)), Vector((math.cos(a) * 2.2 - math.sin(a) * .22 * s, math.sin(a) * 2.2 + math.cos(a) * .22 * s, zz - .05)), .02, noz, 12, .055)) for s in (-1, 1)]
    # сонячні батареї: крило 7 м, три панелі, темно-сині комірки в срібній сітці
    cell = mat('cell', (.012, .022, .075), .18, .35); b = cell.node_tree.nodes['Principled BSDF']; tc = node(cell, 'ShaderNodeTexCoord'); bk = node(cell, 'ShaderNodeTexBrick', Scale=1.0); bk.offset = 0.0; bk.inputs['Brick Width'].default_value = .125; bk.inputs['Row Height'].default_value = .085; bk.inputs['Mortar Size'].default_value = .0045
    bk.inputs['Color1'].default_value = (.030, .060, .24, 1); bk.inputs['Color2'].default_value = (.045, .085, .31, 1); bk.inputs['Mortar'].default_value = (.42, .40, .36, 1); link(cell, tc.outputs['Object'], bk.inputs['Vector']); link(cell, bk.outputs['Color'], b.inputs['Base Color']); b.inputs['Coat Weight'].default_value = .6; b.inputs['Coat Roughness'].default_value = .06
    back = mat('sback', (.55, .50, .42), .6)
    for k in range(4):
        w = bpy.data.objects.new('wing', None); S.collection.objects.link(w); w.parent = root; a = math.radians(90 * k + 45); w.location = (math.cos(a) * 2.0, math.sin(a) * 2.0, -3.05); w.rotation_euler = (0, math.radians(8), a)   # крило вздовж +x, трохи назад
        w.rotation_mode = 'ZYX'; w.rotation_euler = (math.radians(0), math.radians(10), a)
        o = cyl('arm', (0, 0, 0), (1.6, 0, 0), .07, grey, 12); o.parent = w
        for q in range(3):
            x = 1.35 + q * 1.93 + .93; box('pan', (1.86, 1.98, .035), (x, 0, 0), cell, w, .008); box('pb', (1.84, 1.96, .02), (x, 0, -.03), back, w)
            for s in (-1, 1): box('fr', (1.90, .035, .06), (x, s * 1.0, -.005), foil, w)
            if q: box('hin', (.06, 1.7, .07), (x - .965, 0, -.01), foil, w)
        box('cam', (.10, .12, .12), (7.2, 0, 0), white, w, .02)
    return root

def place(o, R, c): o.matrix_world = Matrix([list(R[k]) + [c[k]] for k in range(3)] + [[0, 0, 0, 1]])
def scene_orion(spp, res):
    init(spp, res); from cams import ORION as Q; sun(Q['sun'], 5.2); bg(.05, .06, .09, .30)
    o = orion(); la, lo = Q['site']; m = moon(Q['mr'], (la - 42, la + 42), (lo - 42, lo + 95), (1300, 2100), 'ldem64', 1.15, moon_mat('color16k.jpg', .34, .9)); place(m, Q['mrot'], Q['mc'])
    fill = sun((.35, -.8, -.5), .10, (.8, .85, 1), 60)           # відсвіт Місяця на корпусі
    def upd(t): o.matrix_world = Matrix([list(r) for r in Q['pose'](t)])
    return upd
def scene_voy(spp, res):
    init(spp, res); from cams import VOY as Q; sun(Q['sun'], 9.0, (1, .95, .88), .05); bg(.16, .20, .32, .55); sun(-Q['sun'] + np.array([.2, .5, .7]), .22, (.55, .7, 1), 40)
    bpy.ops.import_scene.gltf(filepath=os.path.join(TOOLS, 'work', 'events2026', 'voyager.glb')); R = bpy.data.objects.new('v', None); S.collection.objects.link(R)
    for o in list(bpy.data.objects):
        if o.parent is None and o is not R and o.type in ('MESH', 'EMPTY'): o.parent = R
        if o.type == 'MESH' and o.name.startswith('_root'): o.hide_render = True
    for m in bpy.data.materials:
        b = m.node_tree and m.node_tree.nodes.get('Principled BSDF')
        if b and 'tex_02' in m.name: b.inputs['Roughness'].default_value = .45
    def upd(t): R.matrix_world = Matrix([list(r) for r in Q['pose'](t)])
    return upd
def scene_lunar(spp, res):
    init(spp, res); import cams as K; S.camera.data.clip_start = 1; sun(K.nrm(K.EARTH_D + .20 * K._ec), 4.5, (1, 1, 1), 1.2); bg(.5, .6, 1, .006)
    moon(1737.4, (-40, 10), (-108, -74), (2100, 1500), 'ldem64', 1.35, moon_mat('color16k.jpg', .8, .18)); return lambda t: None
def scene_ring(spp, res):
    init(spp, res); import cams as K; sun(K.RSUN, 5.0); bg(.4, .55, 1, .035); m = moon(1.0, n=(1500, 3000), dem='ldem16', ex=1.5, m=moon_mat('color8k.png', .7)); m.rotation_euler = (0, 0, math.radians(-90)); return lambda t: None
SC = {'orion': scene_orion, 'voy': scene_voy, 'lunar': scene_lunar, 'ring': scene_ring}
def run(shot, t0, t1, step=1, spp=24, res=100):
    upd = SC[shot](spp, res); d = os.path.join(OUT, shot); os.makedirs(d, exist_ok=True)
    for f in range(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1, step):
        p = os.path.join(d, f'f_{f:05d}.exr')
        if os.path.exists(p) and not os.environ.get('FORCE'): continue
        t = f / FPS; setcam(*CAM[shot](t)); upd(t); S.render.filepath = p; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    a = sys.argv; run(a[1], float(a[2]), float(a[3]), int(a[4]) if len(a) > 4 else 1, int(a[5]) if len(a) > 5 else 24, int(a[6]) if len(a) > 6 else 100)

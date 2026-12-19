# «Колядка» in Blender/Cycles, shot 1 — «Ой, як було з нащада світа»: a snowy polonyna in Chornohora on a winter night.
# Deep powder with a trail of boot prints leading to a knoll of old snow-laden spruces, a koliba with a warm window,
# the valley in haze, a forested ridge and the main ridge beyond. Rendered as a partial equirectangular panorama from
# one standpoint with a transparent sky, so the move (the gaze lifting from the prints to the sky) is cut from it in
# post without parallax, and the real sky goes in behind. Same land as web/shot_snow.js. Blender: x right, y forward
# (towards azimuth 286°), z up; metres.
#   python3 scenes/koliadka/bl/snow.py [spp] [px_per_deg]   -> work/koliadka/bl/snow_pano.png (RGBA) + snow_pano.json
import json, math, os, sys, time
import numpy as np
import bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(TOOLS, 'work', 'koliadka', 'bl'); os.makedirs(OUT, exist_ok=True)
SPP = int(sys.argv[1]) if len(sys.argv) > 1 else 64
PPD = float(sys.argv[2]) if len(sys.argv) > 2 else 12          # pixels per degree of the panorama
LON, LAT = (-38, 38), (-58, 72)                                  # the panorama's extent (degrees; 0,0 = straight ahead)
R = np.random.default_rng(11)
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene

# ======================================================================== the land (as in shot_snow.js)
def fract(x): return x - np.floor(x)
def hash12(x, y):
    a, b, c = fract(x * .1031), fract(y * .1031), fract(x * .1031)
    d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33)
    return fract((a + d + b + d) * (c + d))
def vnoise(x, y):
    ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hash12(ix, iy), hash12(ix + 1, iy), hash12(ix, iy + 1), hash12(ix + 1, iy + 1)
    return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy
def fbm(x, y, o=5):
    v, a = 0, .5
    for _ in range(o): v = v + a * vnoise(x, y); x, y = 1.6 * x - 1.2 * y, 1.2 * x + 1.6 * y; a *= .5
    return v
def ridged(x, y, o=6):
    v, a, w, tot = 0, .5, 1, 0
    for _ in range(o):
        n = 1 - np.abs(vnoise(x, y) * 2 - 1); n = n * n * w; w = np.minimum(1, n * 1.6)
        v = v + n * a; tot += a; x, y = 1.6 * x - 1.2 * y + 3.1, 1.2 * x + 1.6 * y - 1.7; a *= .5
    return v / tot
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mtn(x, y, s, seed):
    wx, wy = x / s, y / s; w = fbm(wx * .7 + seed, wy * .7 - seed, 3) - .5
    return ridged(wx + w * .7 + seed * 3.1, wy + w * .7 - seed * 1.7, 8)
def base(x, d):
    """height at x (right) and d (forward); the three.js z is -d"""
    z = -d; ax = np.abs(x)
    h = -0.03 * np.maximum(d, 0)
    h = h + 8 * np.exp(-((x - 14) ** 2 + (d - 215) ** 2) / (2 * 60 * 60))
    h = h + 2.4 * (fbm(x / 70 + 3.1, z / 70 - 1.3, 4) - .5) + .3 * (fbm(x / 9, z / 9, 3) - .5)
    h = h + 0.0002 * np.minimum(x * x, 170 * 170) * (1 - sm(300, 900, d))
    h = h + sm(140, 520, ax) * (1 - sm(700, 1400, d)) * (30 + 60 * mtn(x, z, 320, 2.2))
    h = h - 580 * sm(280, 1300, d)
    h = h + sm(1300, 2300, d) * (1 - sm(3300, 4500, d)) * (430 + 240 * mtn(x, z, 900, 1.3))
    mb, mf = mtn(x, z, 2600, 4.7), fbm(x / 1500 + 2.2, z / 1500 - 5.1, 5)
    h = h + sm(3000, 5200, d) * (900 + 700 * mb + 520 * mf)
    h = h + sm(10000, 16000, d) * (700 + 900 * mtn(x, z, 4200, 9.2) + 300 * fbm(x / 3000, z / 3000, 4))
    return h
def trailX(d): return .35 + 9 * sm(5, 190, d) + 1.2 * np.sin(d * .045) * sm(0, 30, d)
def prints(x, d):
    """boot prints in deep powder and the furrow between them: depth below the surface (m)"""
    step = .78; k0 = np.floor(d / step); dep = np.zeros_like(x)
    for j in (-1, 0, 1):
        k = k0 + j; dk = k * step; side = np.where(np.mod(k, 2) > .5, 1., -1.)
        tx = trailX(dk); tdx = (trailX(dk + .5) - tx) / .5; nl = np.hypot(tdx, 1)
        tgx, tgd = tdx / nl, 1 / nl; px, pd = tgd, -tgx                       # tangent (x, d) and its perpendicular
        cx = tx + px * side * .15 + (hash12(k, 3) - .5) * .07; cd = dk + pd * side * .15 + (hash12(k, 7) - .5) * .06
        qx, qd = x - cx, d - cd; lx = qx * px + qd * pd; ly = qx * tgx + qd * tgd
        e = np.hypot(lx / (.105 + .015 * np.sign(ly)), ly / .17)
        hole = 1 - sm(.72, 1.0, e); rim = sm(.9, 1.08, e) * (1 - sm(1.08, 1.7, e))
        crumb = vnoise(lx * 28 + k * 3.1, ly * 28) * .6 + vnoise(lx * 70, ly * 70 + k) * .4
        dd = .27 * hole * (.8 + .2 * crumb) - .05 * rim * (.3 + 1.2 * crumb) - .02 * (1 - hole) * sm(.5, 1, crumb) * (1 - sm(1.2, 1.9, e))
        dep = np.where(np.abs(dd) > np.abs(dep), dd, dep)
    off = np.abs(x - trailX(d) + .06 * (vnoise(d * 2.1, 5) - .5)) * (1 + .5 * (vnoise(d * 1.3, 9) - .5))
    fur = (1 - sm(.06, .3, off)) * (.07 + .04 * vnoise(d * 3, 1)) - sm(.22, .34, off) * (1 - sm(.34, .6, off)) * .02 * vnoise(d * 6, x * 6)
    dep = np.maximum(dep, fur)
    return dep * (1 - sm(50, 92, d)) * (d > -3)

def treeline(x, d): return 360 + 230 * fbm(x / 700 + 5.3, d / 700 - 2.1, 3)
def forest_mask(x, d, z, nz):
    """where the spruce forest stands on the far slopes (0..1): far enough away, below the tree line (which frays
    into single trees), not on the steep rocky slopes, and with clearings"""
    m = sm(1700, 2600, d) * (1 - sm(-60, 25, z - treeline(x, d))) * sm(.5, .66, nz)
    clear = sm(.6, .74, fbm(x / 260 + 1.7, d / 260 + 8.3, 4)) * (.75 + .25 * vnoise(x / 40, d / 40))
    return m * (1 - clear)

EYE_D = 4.0
EYE = np.array([float(trailX(EYE_D)) - .5, EYE_D, 0.]); EYE[2] = float(base(np.array(EYE[0]), np.array(EYE_D))) + 1.62

GRID = {}
def terrain():
    NR, NA, R0, R1, A = 1700, 1300, .25, 60000, math.radians(58)
    r = R0 * (R1 / R0) ** (np.arange(NR) / (NR - 1)); a = np.linspace(-A, A, NA)
    rr, aa = np.meshgrid(r, a, indexing='ij')
    x = EYE[0] + rr * np.sin(aa); d = EYE[1] - 2.5 + rr * np.cos(aa)
    z = base(x, d) - prints(x, d)
    V = np.stack([x, d, z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(NR - 1), np.arange(NA - 1), indexing='ij'); q = (i * NA + j).ravel()
    F = np.stack([q, q + 1, q + NA + 1, q + NA], 1)
    me = bpy.data.meshes.new('land'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(F), 4, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    me.update(calc_edges=True); me.validate(clean_customdata=False)
    # the slope from the polar grid (radial and across), for the forest mask
    dzr = np.gradient(z, axis=0) / np.gradient(rr, axis=0); dza = np.gradient(z, axis=1) / (np.gradient(aa, axis=1) * rr)
    nz = 1 / np.sqrt(1 + dzr ** 2 + dza ** 2)
    fa = me.attributes.new('forest', 'FLOAT', 'POINT'); fa.data.foreach_set('value', forest_mask(x, d, z, nz).astype(np.float32).ravel())
    o = bpy.data.objects.new('Land', me); SC.collection.objects.link(o)
    GRID.update(r=r, a=a, x=x, d=d, z=z)
    log('land', len(V), 'verts')
    return o

# ======================================================================== materials
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return m, nt, N(nt, 'ShaderNodeOutputMaterial')

def snow_material():
    m, nt, out = newmat('Snow'); L = nt.links.new
    bs = N(nt, 'ShaderNodeBsdfPrincipled', Roughness=.45)
    bs.inputs['Base Color'].default_value = (.82, .86, .93, 1)
    bs.inputs['Subsurface Weight'].default_value = .5; bs.inputs['Subsurface Radius'].default_value = (.05, .08, .14); bs.inputs['Subsurface Scale'].default_value = .2
    tc = N(nt, 'ShaderNodeTexCoord'); geo = N(nt, 'ShaderNodeNewGeometry')
    # wind-carved surface: soft sastrugi and fine grain
    n1 = N(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=8.0, Roughness=.6); L(tc.outputs['Object'], n1.inputs['Vector'])
    n2 = N(nt, 'ShaderNodeTexNoise', Scale=140.0, Detail=3.0); L(tc.outputs['Object'], n2.inputs['Vector'])
    h = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(n2.outputs['Fac'], h.inputs[0]); h.inputs[1].default_value = .12; L(n1.outputs['Fac'], h.inputs[2])
    bump = N(nt, 'ShaderNodeBump', Strength=.35, Distance=.02); L(h.outputs[0], bump.inputs['Height'])
    # far away: spruce forest below the tree line, rock on the steepest slopes
    sepP = N(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sepP.inputs['Vector'])
    sepN = N(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sepN.inputs['Vector'])
    far = N(nt, 'ShaderNodeMapRange', **{'From Min': 600.0, 'From Max': 2200.0}); L(sepP.outputs['Y'], far.inputs['Value'])
    fat = N(nt, 'ShaderNodeAttribute', attribute_name='forest')
    fo3 = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(fat.outputs['Fac'], fo3.inputs[0]); fo3.inputs[1].default_value = .8
    fcol = N(nt, 'ShaderNodeMix', data_type='RGBA'); fcol.inputs['Factor'].default_value = 0; fcol.inputs[6].default_value = (.36, .4, .47, 1)   # trodden, shaded snow under the trees
    rk = N(nt, 'ShaderNodeMapRange', **{'From Min': .72, 'From Max': .55}); L(sepN.outputs['Z'], rk.inputs['Value'])
    rk2 = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(rk.outputs['Result'], rk2.inputs[0]); L(far.outputs['Result'], rk2.inputs[1])
    c1 = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(rk2.outputs[0], c1.inputs['Factor']); c1.inputs[6].default_value = (.82, .86, .93, 1); c1.inputs[7].default_value = (.06, .062, .07, 1)
    c2 = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(fo3.outputs[0], c2.inputs['Factor']); L(c1.outputs[2], c2.inputs[6]); L(fcol.outputs[2], c2.inputs[7])
    L(c2.outputs[2], bs.inputs['Base Color'])
    # glitter: single crystals catching the light, close by
    vg = N(nt, 'ShaderNodeTexVoronoi', feature='F1', Scale=900.0); L(tc.outputs['Object'], vg.inputs['Vector'])
    gm = N(nt, 'ShaderNodeMapRange', **{'From Min': .985, 'From Max': 1.0}); L(vg.outputs['Color'], gm.inputs['Value'])
    near = N(nt, 'ShaderNodeMapRange', **{'From Min': 22.0, 'From Max': 6.0}); L(sepP.outputs['Y'], near.inputs['Value'])
    gl = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(gm.outputs['Result'], gl.inputs[0]); L(near.outputs['Result'], gl.inputs[1])
    L(gl.outputs[0], bs.inputs['Coat Weight']); bs.inputs['Coat Roughness'].default_value = .02
    L(bump.outputs['Normal'], bs.inputs['Normal']); L(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

# ======================================================================== spruces
def needle_image():
    """a spray of spruce twigs with needles, RGBA, drawn with numpy"""
    W, H = 256, 512; img = np.zeros((H, W, 4), np.float32)
    def line(x0, y0, x1, y1, w, col):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 2
        for t in np.linspace(0, 1, n):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            xi, yi = int(x), int(y)
            for dx in range(-int(w), int(w) + 1):
                for dy in range(-int(w), int(w) + 1):
                    if 0 <= xi + dx < W and 0 <= yi + dy < H and dx * dx + dy * dy <= w * w:
                        img[yi + dy, xi + dx] = col
    r = np.random.default_rng(5)
    stems = [(128, 510, 128, 6)]
    for y in range(470, 40, -40):
        for s in (-1, 1):
            L = (55 + r.random() * 40) * min(1, (y + 60) / 400); stems.append((128, y, 128 + s * L, y - L * .7))
    for x0, y0, x1, y1 in stems:
        line(x0, y0, x1, y1, 1.6, (.06, .045, .03, 1))
        for _ in range(110):
            t = r.random(); x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            a = r.random() * 2 * math.pi; l = 7 + r.random() * 9; c = .02 + r.random() * .05
            line(x, y, x + math.cos(a) * l, y + math.sin(a) * l - 2, .9, (c * .55, c * 1.15, c * .8, 1))
    im = bpy.data.images.new('needles', W, H, alpha=True); im.pixels = img[::-1].ravel(); im.pack()
    return im

def spruce_mesh(seed):
    r = np.random.default_rng(seed); P, UV, F = [], [], []
    whorls = 34
    for w in range(whorls):
        k = w / (whorls - 1); y = .07 + k * .88
        L = (1 - k) ** .95 * .34 + .03; nb = max(4, int(round(8 - k * 3 + r.random() * 2)))
        for b in range(nb):
            for layer in (0, 1):
                ang = (b + layer * .5) / nb * 2 * math.pi + r.random() * .5 + w * 2.399
                LL = L * (.72 if layer else 1) * (.85 + r.random() * .3); ca, sa = math.cos(ang), math.sin(ang)
                droop = .2 + r.random() * .12; tilt = (r.random() - .5) * .4 + (.3 if layer else -.1)
                base_i = len(P)
                for i in range(7):
                    s = i / 6; rr = s * LL
                    yy = y - LL * droop * s ** 1.5 + LL * .07 * sm(.65, 1, s) + (.012 if layer else 0)
                    cx, cz = ca * rr, sa * rr; wid = LL * .55 * math.sin(math.pi * min(.98, .12 + s * .88)) ** .6 + .006
                    sx, sz = -sa, ca
                    P.append((cx - sx * wid / 2, cz - sz * wid / 2, yy - tilt * wid / 2)); UV.append((0, s))
                    P.append((cx + sx * wid / 2, cz + sz * wid / 2, yy + tilt * wid / 2)); UV.append((1, s))
                    if i: F.append((base_i + 2 * i - 2, base_i + 2 * i - 1, base_i + 2 * i + 1, base_i + 2 * i))
    me = bpy.data.meshes.new(f'spruce{seed}'); me.from_pydata(P, [], F)
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array([UV[v] for p in me.polygons for v in p.vertices], np.float32).ravel())
    bm = bmesh.new(); bm.from_mesh(me)
    tr = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.02, radius2=.004, depth=.92)
    for v in tr['verts']: v.co.z += .46
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

def spruce_material(img):
    m, nt, out = newmat('Spruce'); L = nt.links.new
    tex = N(nt, 'ShaderNodeTexImage', image=img); uv = N(nt, 'ShaderNodeUVMap')
    L(uv.outputs['UV'], tex.inputs['Vector'])
    geo = N(nt, 'ShaderNodeNewGeometry'); sepN = N(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sepN.inputs['Vector'])
    tc = N(nt, 'ShaderNodeTexCoord'); lump = N(nt, 'ShaderNodeTexNoise', Scale=45.0, Detail=4.0); L(tc.outputs['Object'], lump.inputs['Vector'])
    up = N(nt, 'ShaderNodeMapRange', **{'From Min': .05, 'From Max': .55}); L(sepN.outputs['Z'], up.inputs['Value'])
    lm = N(nt, 'ShaderNodeMapRange', **{'From Min': .42, 'From Max': .6}); L(lump.outputs['Fac'], lm.inputs['Value'])
    snow = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(up.outputs['Result'], snow.inputs[0]); L(lm.outputs['Result'], snow.inputs[1])
    # snow lies on the sprays and hides the gaps between the needles there
    al = N(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(tex.outputs['Alpha'], al.inputs[0]); L(snow.outputs[0], al.inputs[1])
    col = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(snow.outputs[0], col.inputs['Factor']); L(tex.outputs['Color'], col.inputs[6]); col.inputs[7].default_value = (.8, .84, .92, 1)
    bs = N(nt, 'ShaderNodeBsdfPrincipled', Roughness=.6); L(col.outputs[2], bs.inputs['Base Color']); L(al.outputs[0], bs.inputs['Alpha'])
    bs.inputs['Subsurface Weight'].default_value = .2
    L(snow.outputs[0], bs.inputs['Subsurface Weight'])
    L(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def plant(spruces, mat):
    me_far = bpy.data.meshes.new('farspruce'); bm = bmesh.new()
    for i in range(8):
        k = i / 7; c = bmesh.ops.create_cone(bm, cap_ends=False, segments=10, radius1=(1 - k) * .3 + .02, radius2=0, depth=.22 * (1 - k * .5))
        for v in c['verts']: v.co.z += .1 + k * .8 + .11 * (1 - k * .5); a = math.atan2(v.co.y, v.co.x); f = 1 + .25 * math.sin(a * 6 + i)
        for v in c['verts']: v.co.x *= 1 + .25 * math.sin(math.atan2(v.co.y, v.co.x) * 6 + i); v.co.y *= 1 + .25 * math.sin(math.atan2(v.co.y, v.co.x) * 6 + i)
    bm.to_mesh(me_far); bm.free()
    fm, nt, out = newmat('FarSpruce'); bs = N(nt, 'ShaderNodeBsdfPrincipled', Roughness=.7)
    geo = N(nt, 'ShaderNodeNewGeometry'); sepN = N(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sepN.inputs['Vector'])
    up = N(nt, 'ShaderNodeMapRange', **{'From Min': .3, 'From Max': .8}); nt.links.new(sepN.outputs['Z'], up.inputs['Value'])
    col = N(nt, 'ShaderNodeMix', data_type='RGBA'); nt.links.new(up.outputs['Result'], col.inputs['Factor']); col.inputs[6].default_value = (.012, .02, .015, 1); col.inputs[7].default_value = (.7, .75, .83, 1)
    nt.links.new(col.outputs[2], bs.inputs['Base Color']); nt.links.new(bs.outputs['BSDF'], out.inputs['Surface']); me_far.materials.append(fm)
    r = np.random.default_rng(11); n = 0
    def put(me, x, d, h):
        nonlocal n
        o = bpy.data.objects.new(f'tree{n}', me); SC.collection.objects.link(o); n += 1
        o.location = (x, d, float(base(np.array(x), np.array(d))) - .25); o.scale = (h * (.75 + r.random() * .3),) * 2 + (h,); o.rotation_euler = (0, 0, r.random() * 6.28)
    for i in range(13): put(spruces[i % 3], 14 + (r.random() - .5) * 70, 178 + r.random() * 80, 12 + r.random() * 14)
    for i in range(22):
        s = -1 if r.random() < .5 else 1; put(spruces[i % 3], s * (28 + r.random() * 150), 20 + r.random() * 260, 5 + r.random() * 12)
    for i in range(2600):
        s = -1 if r.random() < .5 else 1; d = 240 + r.random() * 900; x = s * (140 + r.random() * 900) + (r.random() - .5) * 120
        if abs(x) < 120 + d * .25 and d < 700: continue
        put(me_far, x, d, 9 + r.random() * 15)
    log('trees', n)

def far_forest():
    """the spruce forest on the far slopes, tree by tree: a few hundred thousand instances of three spire shapes,
    only where the forest mask says and only those whose tops can be seen from the standpoint"""
    protos = []
    for v in range(3):
        rv = np.random.default_rng(40 + v); me = bpy.data.meshes.new(f'forestspruce{v}'); bm = bmesh.new()
        tiers = 10 + v; slim = (.2, .17, .24)[v]
        for i in range(tiers):
            k = i / (tiers - 1); rad = (1 - k) ** 1.1 * slim + .012
            c = bmesh.ops.create_cone(bm, cap_ends=False, segments=9, radius1=rad, radius2=0, depth=.15 * (1 - .45 * k) + .04)
            ph = rv.random() * 6.28
            for vv in c['verts']:
                ang = math.atan2(vv.co.y, vv.co.x); f = 1 + .3 * math.sin(ang * 5 + ph) * (vv.co.z < 0)
                vv.co.x *= f; vv.co.y *= f; vv.co.z += .06 + k * .86
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f'ForestProto{v}', me); SC.collection.objects.link(o); o.hide_render = True; o.hide_viewport = True
        protos.append(o)
    fm, nt, out = newmat('ForestSpruce'); L = nt.links.new; bs = N(nt, 'ShaderNodeBsdfPrincipled', Roughness=.7)
    geo = N(nt, 'ShaderNodeNewGeometry'); sepN = N(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sepN.inputs['Vector'])
    up = N(nt, 'ShaderNodeMapRange', **{'From Min': .05, 'From Max': .45}); L(sepN.outputs['Z'], up.inputs['Value'])
    nz = N(nt, 'ShaderNodeTexNoise', Scale=1.6, Detail=2.0); L(geo.outputs['Position'], nz.inputs['Vector'])
    oi = N(nt, 'ShaderNodeObjectInfo')                                   # each tree holds a different load of snow
    lo = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(oi.outputs['Random'], lo.inputs[0]); lo.inputs[1].default_value = -.3; lo.inputs[2].default_value = .45
    nm = N(nt, 'ShaderNodeMapRange'); L(nz.outputs['Fac'], nm.inputs['Value']); L(lo.outputs[0], nm.inputs['From Min'])
    hi = N(nt, 'ShaderNodeMath', operation='ADD'); L(lo.outputs[0], hi.inputs[0]); hi.inputs[1].default_value = .22; L(hi.outputs[0], nm.inputs['From Max'])
    sn = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(up.outputs['Result'], sn.inputs[0]); L(nm.outputs['Result'], sn.inputs[1])
    col = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(sn.outputs[0], col.inputs['Factor']); col.inputs[6].default_value = (.018, .028, .024, 1); col.inputs[7].default_value = (.72, .77, .86, 1)
    L(col.outputs[2], bs.inputs['Base Color']); L(bs.outputs['BSDF'], out.inputs['Surface'])
    # candidates: uniform over the ground in a wedge ahead
    rr = np.random.default_rng(23); R0, R1, A = 1600., 9500., math.radians(43); dens = 1 / 22.
    n = int(A * (R1 ** 2 - R0 ** 2) * dens)
    r = np.sqrt(rr.uniform(R0 ** 2, R1 ** 2, n)); a = rr.uniform(-A, A, n)
    x = EYE[0] + r * np.sin(a); d = EYE[1] + r * np.cos(a); z = base(x, d)
    h = rr.uniform(15, 27, n)
    # horizon test against the terrain grid (polar around nearly the same point): the highest elevation angle of the
    # ground nearer along the same bearing; a tree is kept if its top clears it
    G = GRID; gx, gd, gz = G['x'], G['d'], G['z']
    ge = np.arctan2(gz - EYE[2], np.hypot(gx - EYE[0], gd - EYE[1]))
    hor = np.maximum.accumulate(ge, axis=0)
    ia = np.clip(np.searchsorted(G['a'], a), 0, len(G['a']) - 1); ir = np.clip(np.searchsorted(G['r'], r) - 3, 0, len(G['r']) - 1)
    top = np.arctan2(z + h - EYE[2], r)
    keep = top > hor[ir, ia] - math.radians(.03)
    x, d, z, h, r = x[keep], d[keep], z[keep], h[keep], r[keep]
    e = 3.0; nzv = 1 / np.sqrt(1 + ((base(x + e, d) - z) / e) ** 2 + ((base(x, d + e) - z) / e) ** 2)
    m = forest_mask(x, d, z, nzv); keep = rr.random(len(x)) < m
    x, d, z, h = x[keep], d[keep], z[keep], h[keep]
    h *= .45 + .55 * (1 - sm(-140, 10, z - treeline(x, d)))            # smaller, stunted trees towards the tree line
    log('forest', len(x), 'trees of', n, 'candidates')
    root = bpy.data.objects.new('Forest', None); SC.collection.objects.link(root)
    k = rr.integers(0, 3, len(x))
    for v in range(3):
        s = k == v; w = h[s] * rr.uniform(.85, 1.2, s.sum())
        pts = np.stack([x[s], d[s], z[s] - .6], 1); rots = np.stack([rr.normal(0, .03, s.sum()), rr.normal(0, .03, s.sum()), rr.uniform(0, 6.28, s.sum())], 1)
        _instancer(f'forest{v}', pts, rots, np.stack([w, w, h[s]], 1), protos[v], root, fm)

def _instancer(name, pts, rots, scls, proto, parent, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', np.asarray(pts, np.float32).ravel())
    a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(rots, np.float32).ravel())
    b = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT'); b.data.foreach_set('vector', np.asarray(scls, np.float32).ravel())
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); o.parent = parent
    gm = o.modifiers.new('inst', 'NODES'); ng = bpy.data.node_groups.new(name + 'GN', 'GeometryNodeTree'); gm.node_group = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    ob = ng.nodes.new('GeometryNodeObjectInfo'); ob.inputs['Object'].default_value = proto
    na = ng.nodes.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'rot'
    ns = ng.nodes.new('GeometryNodeInputNamedAttribute'); ns.data_type = 'FLOAT_VECTOR'; ns.inputs['Name'].default_value = 'scl'
    e2r = ng.nodes.new('FunctionNodeEulerToRotation'); io = ng.nodes.new('GeometryNodeInstanceOnPoints')
    smat = ng.nodes.new('GeometryNodeSetMaterial'); smat.inputs['Material'].default_value = mat
    ng.links.new(gi.outputs[0], io.inputs['Points']); ng.links.new(ob.outputs['Geometry'], io.inputs['Instance'])
    ng.links.new(na.outputs['Attribute'], e2r.inputs[0]); ng.links.new(e2r.outputs[0], io.inputs['Rotation'])
    ng.links.new(ns.outputs['Attribute'], io.inputs['Scale']); ng.links.new(io.outputs['Instances'], smat.inputs['Geometry'])
    ng.links.new(smat.outputs['Geometry'], go.inputs[0])
    return o

def koliba():
    hx, hd = -48, 275; hz = float(base(np.array(hx), np.array(hd)))
    wood, nt, out = newmat('Wood'); bs = N(nt, 'ShaderNodeBsdfPrincipled', Roughness=.8); bs.inputs['Base Color'].default_value = (.05, .035, .025, 1)
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(hx, hd, hz + 1.4)); h = bpy.context.active_object; h.scale = (7, 5, 3.2); h.rotation_euler = (0, 0, .4); h.data.materials.append(wood)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=5.8, depth=3.4, location=(hx, hd, hz + 4.6)); rf = bpy.context.active_object; rf.rotation_euler = (0, 0, .4 + math.pi / 4); rf.scale = (1, .8, 1)
    rf.data.materials.append(bpy.data.materials['Snow'])
    wm, nt, out = newmat('Window'); em = N(nt, 'ShaderNodeEmission', Strength=6.0); em.inputs['Color'].default_value = (1, .55, .22, 1); nt.links.new(em.outputs[0], out.inputs['Surface'])
    for dx in (-1.4, 1.4):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(hx + dx * math.cos(.4), hd - 2.52 - dx * math.sin(.4) * 0, hz + 1.6)); w = bpy.context.active_object
        w.scale = (.8, .6, 1); w.rotation_euler = (math.pi / 2, 0, .4); w.data.materials.append(wm)
    pl = bpy.data.lights.new('hearth', 'POINT'); pl.energy = 900; pl.color = (1, .55, .25); pl.shadow_soft_size = .3
    po = bpy.data.objects.new('Hearth', pl); SC.collection.objects.link(po); po.location = (hx, hd - 3.6, hz + 1.6)

# ======================================================================== light, camera, render
def world():
    w = bpy.data.worlds.new('night'); SC.world = w; w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = N(nt, 'ShaderNodeOutputWorld'); bg = N(nt, 'ShaderNodeBackground', Strength=1.0)
    tc = N(nt, 'ShaderNodeTexCoord'); sep = N(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    g = N(nt, 'ShaderNodeMapRange', **{'From Min': 0.0, 'From Max': .5, 'To Min': 1.0, 'To Max': .45}); nt.links.new(sep.outputs['Z'], g.inputs['Value'])
    col = N(nt, 'ShaderNodeMix', data_type='RGBA'); col.blend_type = 'MULTIPLY'; col.inputs['Factor'].default_value = 1
    col.inputs[6].default_value = (.0055, .0085, .0145, 1); nt.links.new(g.outputs['Result'], col.inputs[7])
    nt.links.new(col.outputs[2], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs['Surface'])
    sl = bpy.data.lights.new('glow', 'SUN'); sl.energy = .028; sl.angle = math.radians(8); sl.color = (.75, .85, 1.0)
    so = bpy.data.objects.new('Glow', sl); SC.collection.objects.link(so)
    from mathutils import Vector
    so.rotation_euler = Vector((.80, -.52, -.30)).to_track_quat('-Z', 'Y').to_euler()     # from the left and behind, low

def camera():
    cd = bpy.data.cameras.new('pano'); cd.type = 'PANO'
    cd.panorama_type = 'EQUIRECTANGULAR'
    cd.longitude_min, cd.longitude_max = math.radians(LON[0]), math.radians(LON[1])
    cd.latitude_min, cd.latitude_max = math.radians(LAT[0]), math.radians(LAT[1])
    cd.clip_start = .05; cd.clip_end = 80000
    co = bpy.data.objects.new('Cam', cd); SC.collection.objects.link(co); SC.camera = co
    co.location = tuple(EYE)
    # Blender's panoramic camera looks along its local -z; point it straight ahead (+y), up = +z
    co.rotation_euler = (math.pi / 2, 0, 0)
    return co

def settings():
    SC.render.engine = 'CYCLES'; cy = SC.cycles
    cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transparent_max_bounces = 16
    SC.render.resolution_x = int((LON[1] - LON[0]) * PPD); SC.render.resolution_y = int((LAT[1] - LAT[0]) * PPD); SC.render.resolution_percentage = 100
    SC.render.film_transparent = True; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'
    SC.render.image_settings.color_depth = '16'
    SC.view_settings.view_transform = 'Standard'; SC.view_settings.exposure = 0      # linear-ish out; the grade is in post
    SC.render.image_settings.file_format = 'OPEN_EXR'; SC.render.image_settings.color_depth = '32'

land = terrain(); land.data.materials.append(snow_material())
img = needle_image(); smat = spruce_material(img)
spr = [spruce_mesh(s) for s in (1, 2, 3)]
for me in spr: me.materials.append(smat)
plant(spr, smat); far_forest(); koliba(); world(); camera(); settings()
if os.environ.get('BORDER'):
    b = [float(v) for v in os.environ['BORDER'].split(',')]
    SC.render.use_border = True; SC.render.use_crop_to_border = True
    SC.render.border_min_x, SC.render.border_max_x, SC.render.border_min_y, SC.render.border_max_y = b
NAME = os.environ.get('OUTNAME', 'snow_pano')
SC.render.filepath = os.path.join(OUT, NAME + '.exr')
json.dump({'eye': EYE.tolist(), 'lon': LON, 'lat': LAT, 'ppd': PPD, 'az': 286}, open(os.path.join(OUT, NAME + '.json'), 'w'))
log('rendering', SC.render.resolution_x, 'x', SC.render.resolution_y, SPP, 'spp')
bpy.ops.render.render(write_still=True)
log('done')

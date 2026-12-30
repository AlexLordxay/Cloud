# Земні краєвиди «Зорі твого дня народження» (Blender/Cycles), осі й рельєф — як у «Квадрантид» (+y — азимут 122°, справжній рельєф під Говерлою)
#   python3 scenes/birthstar/pole.py hill <spp> <res%> [part]   -> work/birthstar/hill.exr   двоє дивляться на зорі, ліхтар на снігу
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'quadrantids'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, ridge as R
from mathutils import Vector
from bcam import HILL, BOX, PX_, PY_, dirv
sst, fbm = V.sst, V.fbm; K = os.path.join(HERE, '..', '..', 'work', 'birthstar')
def hum(x, y): return 1.75 * np.exp(-(((x - PX_ - .3) / 6.5) ** 2 + ((y - PY_ - 1.0) / 5.0) ** 2) ** 1.25)
def hz(x, y): x, y = np.asarray(x, float), np.asarray(y, float); return R.hz(x, y) + hum(x, y)
def steps(X, Y, Z, seed=3):
    """сліди від камери до людей"""
    g = np.random.default_rng(seed); n = 26
    for k in range(n):
        u = (k + .5) / n; cx = .9 + (PX_ - .9) * u + .5 * math.sin(u * 5); cy = 1.0 + (PY_ - 1.0) * u; dx, dy = PX_ - .9, PY_ - 1; L = math.hypot(dx, dy); dx /= L; dy /= L
        for off, s in ((.17, 1.0), (.72, .72)):
            sd = off + (.13 if k % 2 else -.13) * s; x0 = cx + dy * sd + g.normal(0, .03); y0 = cy - dx * sd + g.normal(0, .05); a = (X - x0) * dx + (Y - y0) * dy; b = (X - x0) * dy - (Y - y0) * dx; q = (np.abs(a) / (.17 * s)) ** 3 + (np.abs(b) / (.075 * s)) ** 3; Z -= .13 * s * np.exp(-q); Z += .035 * s * np.exp(-((np.sqrt((a / .24) ** 2 + (b / .15) ** 2) - s) / .22) ** 2)
    return Z
def near(X, Y):
    Z = hz(X, Y); dr = np.sin((X * .55 + Y * .83) * 1.15 + 3.0 * fbm(X / 6, Y / 6, 3, 12)); w = sst(39.5, 33, Y) * sst(17.5, 13.5, np.abs(X - 2)); return steps(X, Y, Z + w * (.05 * dr + .11 * (fbm(X / 1.9, Y / 2.7, 4, 5) - .5) + .035 * (fbm(X / .5, Y / .8, 3, 15) - .5)))
def cloth(name, col): m = bl.mat(name, col, .95); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .15; nz = bl.node(m, 'ShaderNodeTexNoise', Scale=26.0, Detail=5.0); tc = bl.node(m, 'ShaderNodeTexCoord'); bl.link(m, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(m, 'ShaderNodeBump', Strength=.5, Distance=.02); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], b.inputs['Normal']); return m
def point(p, e, col, r=.04): l = bpy.data.lights.new('p', 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = r; o = bpy.data.objects.new('p', l); o.location = p; bl.S.collection.objects.link(o)
def lantern(x, y, m):
    z = float(near(np.array([[x]]), np.array([[y]]))[0, 0]); iron = bl.mat('iron', (.05, .045, .04), .5, .8); gl = bl.mat('fl', (1, .6, .3), .5); b = gl.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, .58, .22, 1); b.inputs['Emission Strength'].default_value = 14.0
    bl.cyl('b', (x, y, z - .02), (x, y, z + .05), .075, iron, 20); bl.cyl('t', (x, y, z + .27), (x, y, z + .31), .070, iron, 20); bl.cyl('c', (x, y, z + .31), (x, y, z + .37), .035, iron, 16); bl.cyl('f', (x, y, z + .10), (x, y, z + .17), .012, gl, 10); [bl.cyl('w', (x + .062 * math.cos(a), y + .062 * math.sin(a), z + .04), (x + .062 * math.cos(a), y + .062 * math.sin(a), z + .28), .004, iron, 6) for a in np.arange(6) * math.pi / 3]; point((x, y, z + .19), 12.0, (1, .60, .27), .03)
def people(m):
    """двоє дивляться на зорі (folk.py) і ліхтар поруч"""
    import folk; yw = math.atan2(PX_, PY_) + math.radians(5); M = {n: cloth(n, c) for n, c in (('navy', (.016, .022, .036)), ('hoodc', (.012, .016, .026)), ('pant', (.012, .012, .015)), ('boot', (.020, .015, .011)), ('wool', (.075, .030, .024)), ('skin', (.10, .06, .045)), ('pack', (.040, .046, .030)), ('suit', (.120, .034, .022)), ('fur', (.12, .10, .08)), ('mitt', (.035, .030, .045)))}
    W = {'coat': 'navy', 'hood': 'hoodc', 'pants': 'pant', 'boots': 'boot', 'head': 'skin', 'hat': 'wool', 'pack': 'pack', 'glove': 'boot', 'suit': 'suit', 'fur': 'fur', 'mitt': 'mitt'}
    for D, x, y, h, a in ((folk.adult(), PX_, PY_, 1.80, yw), (folk.child(), PX_ + .600, PY_ - .06, 1.20, yw - .06)):
        z = float(near(np.array([[x]]), np.array([[y]]))[0, 0]) - .045; c, s = math.cos(a), math.sin(a)
        for k, (v, t) in D.items(): q = v * h; bl.mesh(k, np.stack([x + q[:, 0] * c + q[:, 1] * s, y - q[:, 0] * s + q[:, 1] * c, z + q[:, 2]], 1), t, None, True, M['suit' if (k == 'hood' and h < 1.5) else W[k]])
    lantern(PX_ - .85, PY_ - .55, m)
def base(spp, res, w, h):
    bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 6; S.cycles.transparent_max_bounces = 20; S.cycles.sample_clamp_indirect = 3.0; r = S.render; r.resolution_x, r.resolution_y = w, h; S.camera.data.clip_end = 1e5; m = V.mats(); V.height = hz; return m
def firs(m, n=3): T = [V.fir(210 + k, m.green, m.snow, m.trunk, 11.0, (.97, .92, .97, .95)[k], 1.1) for k in range(n)]; [setattr(q, 'location', (0, -9000, 0)) for q in T]; return T
def hill(spp, res):
    m = base(spp, res, 2800, 1700); g = np.random.default_rng(17)
    for x0, x1, y0, y1, nx, ny, f in ((-16, 20, -3, 40, 1500, 1700, near), (-110, 110, 39.8, 330, 700, 900, hz), (-110, -15.9, -3, 40.2, 300, 200, hz), (19.9, 110, -3, 40.2, 300, 200, hz)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    src = open(R.__file__).read(); a = src.index("    ys = 325 + 25500"); b = src.index("    V.height = hz; V.house"); code = src[a:b].replace('(240 + .52 * Y)', '(240 + 1.15 * Y)').replace('1200', '2000'); exec('if 1:\n' + code, {**vars(R), 'm': m, 'hz': R.hz})      # далекі гори — той самий справжній рельєф
    HT = firs(m); T = [V.spruce(220 + k, m.green, m.snow, m.trunk, 11.0, .97) for k in range(5)]; [setattr(q, 'location', (0, -9000, 0)) for q in T]
    for i, (x, y, s) in enumerate(((-7.6, 13.5, .92), (-10.6, 19, 1.35), (-6.2, 24, .55), (-14, 26, 1.3), (24.5, 21, 1.25), (20.5, 28, .85), (28, 30, 1.4), (-3.8, 31, .36), (-18, 17, 1.2), (31, 22, 1.1))): V.inst(HT[i % 3], (x, y, float(hz(x, y)) - .12), s, g.uniform(0, 6.28))
    n = 0
    while n < 3000:
        y = 48 + 620 * g.random() ** 1.2; x = g.uniform(-.75, 1.25) * (26 + .8 * y); z = float(hz(x, y))
        yw = math.degrees(math.atan2(x, y))
        if fbm(np.float64(x / 34 + 3), np.float64(y / 40), 3, 9) < .47 or z < R.FOG - 60 or (y < 460 and 5 - .015 * y < yw < 31 + .01 * y): n += .2; continue
        V.inst(T[g.integers(5)], (x, y, z - .3), g.uniform(.6, 1.45), g.uniform(0, 6.28)); n += 1
    people(m)
    R.stars(); R.passes(); o, f, u, fv = HILL; bl.setcam((o[0], o[1], float(hz(o[0], o[1])) + o[2]), f, u, fv); part = len(sys.argv) > 4      # четвертий параметр — лише ділянка з людьми -> hill2.exr
    if part: r = bl.S.render; r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = BOX
    R.shot(os.path.join(K, 'hill2.exr' if part else 'hill.exr'))
if __name__ == '__main__': os.makedirs(K, exist_ok=True); globals()[sys.argv[1]](int(sys.argv[2]), int(sys.argv[3])); print('OK', sys.argv[1:])

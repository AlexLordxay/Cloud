# Чорногора на заході 31.12.2026 (Blender/Cycles; рельєф справжній — demprep.py). З videos/tools:
#   gory.py zoom <spp> <res%> [рівні…]     рівні наїзду (одна точка, різні поля зору): <рівень>_{sky,sun}.exr -> work/lastsunset/still
# Вісь +y — на Говерлу; світло двома окремими проходами: небо (sky) і Сонце (sun) — колір, імла й тіні в повітрі додаються у збиранні
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
from scipy.ndimage import map_coordinates, spline_filter
from zcam import DEM_, terr, sst, fbm, CAM0, LEV, pitch_at, SUN_EL
WK = os.path.join(HERE, '..', '..', 'work', 'lastsunset')
def mats(bl, V):
    import bpy; m = V.mats(); far = V.snow_mat(); far.name = 'far'; pb = far.node_tree.nodes['Principled BSDF']; [far.node_tree.links.remove(l) for l in list(pb.inputs['Normal'].links)]
    def at(n): return bl.node(far, 'ShaderNodeAttribute', attribute_name=n).outputs['Fac']
    c1 = bl.node(far, 'ShaderNodeMix', data_type='RGBA'); c1.inputs[6].default_value = (.80, .85, .92, 1); c1.inputs[7].default_value = (.15, .145, .14, 1); bl.link(far, at('r'), c1.inputs[0]); c2 = bl.node(far, 'ShaderNodeMix', data_type='RGBA'); bl.link(far, c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (.060, .075, .070, 1); bl.link(far, at('w'), c2.inputs[0]); bl.link(far, c2.outputs[2], pb.inputs['Base Color'])
    tc = bl.node(far, 'ShaderNodeTexCoord'); nz = bl.node(far, 'ShaderNodeTexNoise', Scale=.22, Detail=8.0, Roughness=.62); bl.link(far, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(far, 'ShaderNodeBump', Strength=.5, Distance=2.2); bl.link(far, nz.outputs[0], bp.inputs['Height']); bl.link(far, bp.outputs[0], pb.inputs['Normal']); m.far = far; return m
def attrs(X, Y, Z):
    gx = np.gradient(Z, axis=0) / np.gradient(X, axis=0); gy = np.gradient(Z, axis=1) / np.gradient(Y, axis=1); sl = np.hypot(gx, gy); alt = Z + CAM0[2] + (X * X + Y * Y) / 14646000.0
    N = fbm(X / 420 + 7, Y / 420, 6, 51); wood = sst(1640, 1530, alt + 200 * (N - .5)) * sst(.30, .42, fbm(X / 260 + 3, Y / 260, 5, 53)); ax = np.arctan2(gy, gx); rd = np.abs(2 * fbm(X / 21 + .4 * np.sin(ax), Y / 34, 5, 57) - 1); fine = fbm(X / 5.5, Y / 8, 4, 59); rock = sst(.10, .30, sl - .52 + .55 * (.34 - rd) + .55 * (fine - .5)) * (1 - wood) * .72; return wood, rock
def ground(bl, m, x0, x1, ny, nx, rows, cone=None, hole=None):
    """сітка рельєфу; cone — ширина росте з відстанню; hole — вирізати внутрішню детальнішу латку"""
    Y = np.repeat(rows[None], nx, 0); u = np.linspace(-1, 1, nx)[:, None]; X = u * (cone[0] + cone[1] * Y) if cone else (x0 + x1) / 2 + u * (x1 - x0) / 2 * np.ones_like(Y); Z = terr(X, Y, 6 if cone else 9); w, r = attrs(X, Y, Z); F = bl.grid_faces(nx, len(rows))
    if hole: c = lambda A: A.reshape(-1)[F].mean(1); cx, cy = c(X), c(Y); F = F[~((cx > hole[0]) & (cx < hole[1]) & (cy > hole[2]) & (cy < hole[3]))]
    o = bl.mesh('g', np.stack([X, Y, Z], -1).reshape(-1, 3), F, None, True, m.far)
    for n_, v_ in (('w', w), ('r', r)): t = o.data.attributes.new(n_, 'FLOAT', 'POINT'); t.data.foreach_set('value', v_.astype(np.float32).ravel())
def seen(az, el_max_dist=30000):
    """видимі з камери ділянки: для кожного азимута — відстані, де схил над усіма ближчими"""
    D = 400 * (el_max_dist / 400) ** np.linspace(0, 1, 2600); X = np.sin(az)[:, None] * D; Y = np.cos(az)[:, None] * D; Z = terr(X, Y, 3); e = (Z + 22) / D; mx = np.maximum.accumulate(e, 1); return D, e >= np.concatenate([np.full((len(az), 1), -9), mx[:, :-1]], 1) - .0004
def trees(bl, V, m, half=.105, seed=5):
    import bpy; g = np.random.default_rng(seed); az = np.linspace(-half, half, 700); D, ok = seen(az); T = [V.spruce(220 + k, m.green, m.snow, m.trunk, 17.0, .42 + .10 * k) for k in range(5)]
    n = 3600000; r = np.sqrt(g.uniform(500 ** 2, 19600 ** 2, n)); a = g.uniform(-half, half, n); i = np.clip(np.searchsorted(D, r) - 1, 0, len(D) - 1); j = np.round((a + half) / (2 * half) * 699).astype(int); v = ok[j, i] | ok[j, np.minimum(i + 1, len(D) - 1)]; x, y = (r * np.sin(a))[v], (r * np.cos(a))[v]; Z = terr(x, y, 4); e = 6.0; gx = (terr(x + e, y, 4) - terr(x - e, y, 4)) / (2 * e); gy = (terr(x, y + e, 4) - terr(x, y - e, 4)) / (2 * e); alt = Z + CAM0[2] + (x * x + y * y) / 14646000.0
    N = fbm(x / 420 + 7, y / 420, 6, 51); wd = sst(1640, 1530, alt + 200 * (N - .5)) * sst(.30, .42, fbm(x / 260 + 3, y / 260, 5, 53)); area = (19600 ** 2 - 500 ** 2) * half / n; k = g.random(len(x)) < wd * area / 58.0 * np.where(y > 9000, .75, 1); x, y, Z, alt = x[k], y[k], Z[k], alt[k]; s = g.uniform(.55, 1.25, len(x)) * (1 - .45 * sst(1450, 1640, alt)); print('ялин:', len(x), flush=True)
    for q in range(5):      # кожна грань носія — одна ялина (масштаб = розмір грані)
        t = np.nonzero(np.arange(len(x)) % 5 == q)[0]; th = g.uniform(0, 6.283, len(t)); P = np.stack([x[t], y[t], Z[t] - .4], 1); h = s[t][:, None] * .5; c1 = np.stack([np.cos(th), np.sin(th), th * 0], 1) * h; c2 = np.stack([-np.sin(th), np.cos(th), th * 0], 1) * h; Q = np.stack([P - c1 - c2, P + c1 - c2, P + c1 + c2, P - c1 + c2], 1).reshape(-1, 3); o = bl.mesh('car', Q, np.arange(len(Q)).reshape(-1, 4), None, False, None); o.instance_type = 'FACES'; o.use_instance_faces_scale = True; o.show_instancer_for_render = False; T[q].parent = o; T[q].location = (0, 0, 0)
def scene(spp, res):
    import bpy, bl, village as V; bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 4; S.cycles.transparent_max_bounces = 8; r = S.render; r.resolution_x, r.resolution_y = 1350, 2400; S.camera.data.clip_start = 5; S.camera.data.clip_end = 2e5; m = mats(bl, V)
    P0, P1 = (-250, 200, 19350, 20050), (-900, 850, 17600, 21400)
    ground(bl, m, 0, 0, 0, 1500, 420 * (45500 / 420) ** np.linspace(0, 1, 3300), (60, .112), (P1[0] + 12, P1[1] - 12, P1[2] + 25, P1[3] - 25)); ground(bl, m, P1[0], P1[1], 0, 900, np.linspace(P1[2], P1[3], 1100), None, (P0[0] + 6, P0[1] - 6, P0[2] + 12, P0[3] - 12)); ground(bl, m, P0[0], P0[1], 0, 1000, np.linspace(P0[2], P0[3], 800)); trees(bl, V, m); return bl
def passes(bl): vl = bl.S.view_layers[0]; vl.use_pass_z = True; r = bl.S.render; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
def cam(p, fov, yaw=0.0): p, y = math.radians(p), math.radians(yaw); return (0, 0, 0), (math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)), (0, 0, 1), fov
if __name__ == '__main__':
    import bpy; a = sys.argv; bl = scene(int(a[2]), int(a[3])); passes(bl); D = os.path.join(WK, 'still'); os.makedirs(D, exist_ok=True); L = [int(q) for q in a[4:]] or range(len(LEV)); s = bl.sun((0, math.cos(SUN_EL), math.sin(SUN_EL)), 0.0, (1, 1, 1), .53)
    for l in L:
        bl.setcam(*cam(pitch_at(LEV[l]), LEV[l] * 1.14))
        for n in ('sky', 'sun'):
            p = os.path.join(D, f'{l}_{n}.exr')
            if os.path.exists(p) and not os.environ.get('FORCE'): continue
            if n == 'sky': bl.bg(1, 1, 1, 1.0); s.data.energy = 0.0
            else: bl.bg(0, 0, 0, 0.0); s.data.energy = math.pi
            bl.S.render.filepath = p + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.part.exr', p); print('готово', p, flush=True)

# Київ, лютий 1102 року: Софійський собор (одинадцятого століття — тринадцять низьких шоломоподібних бань), зруби, частокіл, чернець дивиться на небо. Blender/Cycles
#   python3 scenes/threesuns/kyiv.py <spp> <res%> [sky|sun] -> work/threesuns/kyi_{sky,sun}.exr
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'birthstar'), ('..', 'quadrantids'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, village as V, ridge as R, tcam as T
from folk import mesh as sdf, cap, ell, smin, N as Noise, folds
sst, fbm = V.sst, V.fbm; K = os.path.join(HERE, '..', '..', 'work', 'threesuns'); CX, CY = 0.0, 172.0
def hz(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); z = 1.1 * (fbm(x / 21 + 4, y / 21, 4) - .5) + 2.6 * sst(60, 150, y) + .6 * np.exp(-((x + 3.2) / 3.5) ** 2 - ((y - 9.5) / 3.5) ** 2) - 14 * sst(215, 420, y) + sst(420, 1500, y) * 46 * (fbm(x / 420 + 1, y / 520, 5, 6) - .25); return z
def px(y): return .9 + 1.3 * np.sin(y / 12.0) + .0 * y
def near(X, Y):
    Z0 = Z = hz(X, Y); Z = Z + .06 * np.sin((X * .6 + Y * .8) * 1.2 + 3 * fbm(X / 6, Y / 6, 3, 12)) + .13 * (fbm(X / 1.9, Y / 2.7, 4, 5) - .5) + .03 * (fbm(X / .35, Y / .6, 3, 15) - .5); p = np.abs(X - px(Y)); Z -= .26 * np.exp(-(p / 1.15) ** 6); Z += .10 * np.exp(-((p - 1.55) / .3) ** 2)
    for s in (-.55, .55): Z -= .09 * np.exp(-((X - px(Y) - s) / .09) ** 4)      # колія від саней
    for k in range(15): yy = 1.0 + k * .60; u = yy / 9.5; xx = .2 - 3.35 * u ** 1.4 + (.15 if k % 2 else -.15); Z -= .13 * np.exp(-(np.abs(X - xx) / .092) ** 2.6 - (np.abs(Y - yy + .25 * (X - xx)) / .165) ** 3)
    return Z0 + (Z - Z0) * sst(29.6, 22, Y) * sst(13.9, 11, np.abs(X))
def dome(m, x, y, z0, r, h, win=8):
    """барабан із вікнами, шолом бані, хрест"""
    bl.cyl('d', (x, y, z0), (x, y, z0 + h), r, m.wall, 40); bl.cyl('k', (x, y, z0 + h - .10 * r), (x, y, z0 + h + .16 * r), r * 1.13, m.wall, 40)
    for i in range(win): a = 2 * math.pi * (i + .5) / win; c = (x + r * 1.005 * math.cos(a), y + r * 1.005 * math.sin(a)); o = bl.box('w', (.10 * r, r * .24, h * .58), (c[0], c[1], z0 + h * .52), m.dark); o.rotation_euler = (0, 0, a)
    p = [(0, 1.06), (.05, 1.02), (.22, .93), (.45, .80), (.72, .55), (.93, .26), (1.05, .04), (1.09, -.02), (1.02, -.05)]; o = bl.lathe('b', [(a * r * 1.05, b * r * 1.05) for a, b in p][::-1], 48, m.lead); o.location = (x, y, z0 + h + .14 * r); q = [(0, 1.10), (.06, 1.06), (.24, .97), (.47, .84), (.70, .60), (.82, .43), (.80, .40)]; o = bl.lathe('s', [(a * r * 1.05, b * r * 1.055) for a, b in q][::-1], 48, m.snow); o.location = (x, y, z0 + h + .15 * r)
    t = z0 + h + .14 * r + 1.06 * r; s = max(.55, r * .42); bl.cyl('c', (x, y, t - .2), (x, y, t + 1.9 * s), .055 * s + .02, m.gold, 8); bl.box('c', (1.05 * s, .10 * s, .10 * s), (x, y, t + 1.25 * s), m.gold); bl.box('c', (.10 * s, .11 * s, 1.35 * s), (x, y, t + 1.25 * s), m.gold)
def sofia(m):
    g = float(hz(CX, CY)); B = lambda sx, sy, h, x=0, y=0, z=0: bl.box('w', (sx, sy, h), (CX + x, CY + y, g + z + h / 2 - .5), m.wall)
    def bay(x, w, y, z, h):      # закомара: напівкругле завершення прясла
        o = bl.cyl('z', (CX + x, CY + y + .22, g + z), (CX + x, CY + y + 3.5, g + z), w / 2, m.wall, 48); bl.cyl('zr', (CX + x, CY + y + .30, g + z), (CX + x, CY + y + 3.5, g + z), w / 2 * 1.02, m.dark2, 48); bl.cyl('zs', (CX + x, CY + y + .34, g + z + .12), (CX + x, CY + y + 3.5, g + z + .12), w / 2 * 1.05, m.snow, 40); bl.box('wn', (w * .19, .3, h * .34), (CX + x, CY + y + .12, g + z - h * .26), m.dark); bl.cyl('wa', (CX + x, CY + y - .03, g + z - h * .09), (CX + x, CY + y + .4, g + z - h * .09), w * .095, m.dark, 20); [bl.box('pl', (w * .10, .5, z + .6), (CX + x + s * w * .53, CY + y + .10, g + z / 2 - .2), m.wall) for s in (-1, 1)]
    B(37, 26, 13.2, 0, 6); [bay(x, 6.6, -7.0, 12.8, 9.0) for x in (-14.6, -7.6, 7.6, 14.6)]; bay(0, 8.2, -7.2, 14.0, 10.0); B(8.4, 26, 14.4, 0, 6); B(54, 34, 6.4, 0, 6); [bay(x, 5.0, -11.2, 6.0, 5.0) for x in np.linspace(-23.6, 23.6, 9)]; bl.box('sn', (54.6, 34.4, .35), (CX, CY + 6, g + 6.1), m.snow); bl.box('sn', (37.5, 26.4, .4), (CX, CY + 6, g + 12.9), m.snow)
    dome(m, CX, CY + 4, g + 13.6, 3.9, 6.6, 12)
    for x in (-8.0, 8.0): dome(m, CX + x, CY - .5, g + 12.4, 2.25, 4.9); dome(m, CX + x, CY + 11, g + 12.4, 2.2, 4.9)
    for x in (-14.6, 14.6): dome(m, CX + x, CY - 3.0, g + 12.2, 1.75, 3.5); dome(m, CX + x, CY + 6, g + 12.2, 1.75, 3.5); dome(m, CX + x, CY + 14, g + 12.2, 1.7, 3.4)
    for x in (-24.6, 24.6): B(7.2, 7.2, 12.6, x, -5.2); dome(m, CX + x, CY - 5.2, g + 11.8, 2.5, 2.6)      # сходові вежі
def monk(m, x, y, h, yaw):
    """чернець: ряса до землі, клобук, руки складені"""
    n = Noise(4)
    def robe(P):
        z = P[2]; d = cap(P, (0, 0, .06), (0, 0, .60), .172, .118, (1.05, .92, 1)); d = smin(d, cap(P, (0, 0, .60), (0, 0, .74), .120, .108, (1.08, .80, 1)), .04); d = smin(d, cap(P, (-.082, 0, .775), (.082, 0, .775), .052, .052), .05)
        for s in (1, -1): d = smin(d, smin(cap(P, (s * .112, 0, .765), (s * .150, .02, .610), .050, .058), cap(P, (s * .150, .02, .610), (s * .055, .115, .575), .060, .046), .02), .025)
        a = np.arctan2(P[0], P[1]); f = np.clip((.62 - z) / .55, 0, 1); return np.maximum(d + .010 * f * np.sin(a * 13 + 2.2 * n(P, (6, 6, 5), 2)) + folds(P, n, .0035, (14, 14, 12)), -.01 - z)
    def hood(P): d = smin(ell(P, (0, -.012, .905), (.072, .078, .088)), cap(P, (-.055, -.035, .80), (.055, -.035, .80), .050, .050), .05); return np.maximum(d, P[1] - .060 - .25 * (P[2] - .9)) + folds(P, n, .003, (22, 22, 14))
    z = float(near(np.array([[x]]), np.array([[y]]))[0, 0]) - .05; c, s = math.cos(yaw), math.sin(yaw)
    for f, lo, hi, mt in ((robe, (-.26, -.24, -.02), (.26, .24, .88), m.cloth), (hood, (-.13, -.15, .72), (.13, .12, 1.01), m.cloth)): v, t = sdf(f, lo, hi, .0062); q = v * h; bl.mesh('monk', np.stack([x + q[:, 0] * c + q[:, 1] * s, y - q[:, 0] * s + q[:, 1] * c, z + q[:, 2]], 1), t, None, True, mt)
    bl.cyl('st', (x + .42, y + .10, z), (x + .30, y + .16, z + 1.42 * h / 1.8), .022, m.plank, 10)
def scene(spp, res):
    bl.init(spp, res); S = bl.S; c = S.cycles; c.max_bounces = 6; c.sample_clamp_indirect = 3.0; r = S.render; r.resolution_x, r.resolution_y = T.KYI[3], T.KYI[4]; S.camera.data.clip_end = 1e5; m = V.mats(); V.height = hz; g = np.random.default_rng(11); m.green.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.085, .115, .110, 1)
    m.wall = bl.mat('wall', (.60, .47, .38), .9); nz = bl.node(m.wall, 'ShaderNodeTexNoise', Scale=.55, Detail=9.0, Roughness=.7); tc = bl.node(m.wall, 'ShaderNodeTexCoord'); bl.link(m.wall, tc.outputs['Object'], nz.inputs['Vector']); mx = bl.node(m.wall, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = (.19, .115, .085, 1); mx.inputs[7].default_value = (.36, .27, .215, 1); bl.link(m.wall, nz.outputs[0], mx.inputs[0]); bl.link(m.wall, mx.outputs[2], m.wall.node_tree.nodes['Principled BSDF'].inputs['Base Color']); bp = bl.node(m.wall, 'ShaderNodeBump', Strength=.6, Distance=.12); bl.link(m.wall, nz.outputs[0], bp.inputs['Height']); bl.link(m.wall, bp.outputs[0], m.wall.node_tree.nodes['Principled BSDF'].inputs['Normal'])
    m.lead = bl.mat('lead', (.16, .17, .19), .45, .7); m.gold = bl.mat('gold', (.80, .52, .16), .30, 1.0); m.dark2 = bl.mat('dark2', (.12, .075, .055), .9); m.dark = bl.mat('dark', (.018, .016, .016), .6); m.cloth = bl.mat('robe', (.022, .018, .016), .95)
    for x0, x1, y0, y1, nx, ny, f in ((-14, 14, -2, 30, 1400, 1500, near), (-220, 220, 29.8, 420, 900, 900, hz), (-60, -13.9, -2, 30.2, 260, 200, hz), (13.9, 60, -2, 30.2, 260, 200, hz), (-1600, 1600, 418, 3200, 500, 500, hz)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    sofia(m); k = 0
    for x, y, rt, s in ((-17, 42, .30, .85), (17.5, 39, -.35, .85), (-28, 60, .5, .95), (27, 58, -.45, .95), (-20, 82, .2, .9), (22, 84, -.25, .9), (-37, 88, .5, 1), (40, 92, -.4, 1), (-12.5, 104, .15, .85), (14, 108, -.1, .85), (-34, 122, .3, 1), (37, 126, -.3, 1), (-52, 112, .4, 1), (56, 118, -.4, 1)): V.house(m, x, y, rt, s, (0, 0, 0), k); k += 1
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; [setattr(q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 0) for q in bpy.data.materials if q.node_tree and q.name.startswith('win')]
    for sd in (-1, 1):      # частокіл уздовж вулиці
        for i in range(120): y = 11 + i * .34 + g.normal(0, .02); x = sd * (6.2 + .020 * y + .5 * math.sin(y / 7)) + (.9 if sd > 0 else -.4); z = float(hz(x, y)); h = 1.9 + g.normal(0, .10); r0 = .145 + g.normal(0, .012); bl.cyl('p', (x, y, z - .3), (x + g.normal(0, .02), y, z + h), r0, m.plank, 9); bl.cyl('pt', (x, y, z + h), (x, y, z + h + .30), r0, m.plank, 9, .012); bl.cyl('ps', (x, y, z + h + .10), (x, y, z + h + .36), r0 * .90, m.snow, 9, .03)
    TT = [V.spruce(220 + q, m.green, m.snow, m.trunk, 11.0, .97) for q in range(4)]; [setattr(q, 'location', (0, -9000, 0)) for q in TT]
    for i in range(1500): y = 430 + 1500 * g.random(); x = g.uniform(-1, 1) * (y * .9); V.inst(TT[i % 4], (x, y, float(hz(x, y)) - .3), g.uniform(.8, 1.7), g.uniform(0, 6.28))
    for i in range(26): sd = g.choice((-1, 1)); y = g.uniform(60, 210); x = sd * (62 + 60 * g.random()); V.inst(TT[i % 4], (x, y, float(hz(x, y)) - .3), g.uniform(.9, 1.5), g.uniform(0, 6.28))
    monk(m, -3.0, 9.6, 1.78, math.radians(8))
if __name__ == '__main__':
    os.makedirs(K, exist_ok=True); scene(int(sys.argv[1]), int(sys.argv[2])); R.passes(); bl.setcam((0, 0, float(hz(0, 0)) + T.KZ), tuple(T.d(T.KYI[0], T.KYI[1])), (0, 0, 1), T.KYI[2])
    for n in sys.argv[3:] or ('sun', 'sky'):
        s = None
        if n == 'sky': bl.bg(1, 1, 1, 1.0)
        else: bl.bg(0, 0, 0, 0.0); s = bl.sun(tuple(T.d(T.KS, T.EL)), math.pi, (1, 1, 1), .6)
        R.shot(os.path.join(K, os.environ.get('LO', ''), f'kyi_{n}.exr')); s and bpy.data.objects.remove(s); print('OK', n, flush=True)

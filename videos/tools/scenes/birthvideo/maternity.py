# Умовний «будинок, де народжуються»: старовинний міський дім у снігу, усі вікна темні, одне засвічується від кулі світла.
import math, numpy as np, bpy, bl, orb as O, village as V
from mathutils import Vector
WY = 30.0; FH = 4.1; ORB = (1.75, 19.0, 8.55); WIN = (0, 1)     # площина фасаду; вікно, що горить: стовпчик 0, поверх 1
H = {}
def build(cam, orb=True, hero=False):
    S = bl.S; g = np.random.default_rng(12); m = V.mats(); snow = m.snow; o = cam[0]
    def plaster(name, col, sc, st, dist):
        a = bl.mat(name, col, .85); b = a.node_tree.nodes['Principled BSDF']; tc = bl.node(a, 'ShaderNodeTexCoord'); n1 = bl.node(a, 'ShaderNodeTexNoise', Scale=.55, Detail=9.0, Roughness=.68); n2 = bl.node(a, 'ShaderNodeTexNoise', Scale=sc, Detail=8.0, Roughness=.6); [bl.link(a, tc.outputs['Object'], q.inputs['Vector']) for q in (n1, n2)]; cr = bl.node(a, 'ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .32; cr.color_ramp.elements[1].position = .62; cr.color_ramp.elements[0].color = (*[c * .52 for c in col], 1); cr.color_ramp.elements[1].color = (*col, 1); bl.link(a, n1.outputs[0], cr.inputs[0]); bl.link(a, cr.outputs[0], b.inputs['Base Color']); bp = bl.node(a, 'ShaderNodeBump', Strength=st, Distance=dist); bl.link(a, n2.outputs[0], bp.inputs['Height']); bl.link(a, bp.outputs[0], b.inputs['Normal']); return a
    wall = plaster('wall', (.62, .43, .20), 14, .35, .02); trim = plaster('trim', (.66, .61, .52), 20, .3, .015); base = plaster('base', (.34, .30, .26), 6, .7, .05); roof = m.shin; wood = bl.mat('wfr', (.50, .47, .42), .5); dk = bl.mat('glass', (.012, .016, .026), .04); dk.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .8; iron = bl.mat('iron', (.015, .015, .017), .45, .7); stone = plaster('stone', (.26, .25, .25), 8, .6, .03)
    B = lambda n, s, c, mt, bev=0.0: bl.box(n, s, c, mt, None, bev)
    cols = np.array([-9.9, -6.6, -3.3, 0, 3.3, 6.6, 9.9]) + 0.0; Z0 = 1.2
    body = B('body', (24, 9, Z0 + 3 * FH + .4), (0, WY + 4.6, (Z0 + 3 * FH + .4) / 2), wall); B('plinth', (24.3, 9.3, 1.2), (0, WY + 4.6, .6), base, .04)
    for k in range(9): B('rust', (24.12, .16, .40), (0, WY + .04, Z0 + .26 + k * .45), trim if 0 else wall, .035)                       # руст першого поверху
    def cornice(z, h, d):
        for q, (dz, dd, hh) in enumerate(((0, .35, .34), (.30, .62, .26), (.55, 1.0, .20))): B('cor', (24 + 2 * dd * d, .5 + dd * d, hh * h), (0, WY - dd * d * .5 + .2, z + dz * h), trim, .025)
        B('cs', (24 + 2 * d, .3 + d, .12), (0, WY - d * .5 + .1, z + .74 * h), snow, .05)
    cornice(Z0 + FH + .05, .75, .45); cornice(Z0 + 3 * FH + .25, 1.15, .85)
    for i in range(33): B('dent', (.26, .30, .30), (-11.6 + i * .725, WY - .35, Z0 + 3 * FH + .12), trim, .02)
    for x in (-11.6, -8.25, 8.25, 11.6): B('pil', (.72, .22, 2 * FH - .5), (x, WY - .06, Z0 + 2 * FH + .12), trim, .03); B('cap', (.95, .34, .34), (x, WY - .10, Z0 + 3 * FH - .22), trim, .05); B('pb', (.92, .32, .32), (x, WY - .10, Z0 + FH + .82), trim, .04)
    lit = bl.mat('litwin', (.012, .016, .026), .04); lb = lit.node_tree.nodes['Principled BSDF']; lb.inputs['Specular IOR Level'].default_value = .8; lb.inputs['Emission Color'].default_value = (1, .60, .24, 1); lb.inputs['Emission Strength'].default_value = 5.5; H['lit'] = lb.inputs['Emission Strength']; H['cur'] = []
    def window(i, f):
        x = cols[i]; w, h = (1.35, 2.35) if f else (1.3, 2.0); zc = Z0 + f * FH + (2.15 if f else 1.85); on = (i - 3, f) == WIN; y = WY
        if not (on and hero): B('gl', (w, .05, h), (x, y - .02, zc), lit if on else dk)
        if on and hero: import heroroom; heroroom.build(x, y, zc, w, h, H, body, trim, snow)
        if on and not hero:      # штори й тепла лампа всередині
            for sd in (-1, 1): 
                n = 26; u = np.linspace(0, 1, n); xs = x + sd * (w / 2 - .02 - u * .36); ys = y - .06 - .035 * np.sin(u * 28); Vv = np.array([(a_, b_, z_) for z_ in (zc - h / 2, zc + h / 2) for a_, b_ in zip(xs, ys)]); Fv = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]; cm = bl.mat('curt', (.8, .5, .26), .9); cm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .42, .12, 1); cm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1.7; H['cur'].append(cm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']); bl.mesh('cu', Vv, Fv, None, True, cm)
        for sx in (-1, 1): B('fr', (.11, .12, h + .13), (x + sx * w / 2, y - .10, zc), wood); 
        for zz, tt in ((-h / 2, .13), (h / 2, .13), (h * .20, .07)): B('fr', (w - .11, .115, tt), (x, y - .10, zc + zz), wood)
        for sx in (0,): B('fr', (.075, .11, h), (x + sx, y - .10, zc), wood)
        for sx in (-1, 1): B('sur', (.26, .22, h + .3), (x + sx * (w / 2 + .20), y - .10, zc + .05), trim, .025)
        B('sill', (w + .85, .46, .15), (x, y - .22, zc - h / 2 - .12), trim, .03); B('ss', (w + .75, .40, .13), (x, y - .23, zc - h / 2 + .02), snow, .05)
        B('lin', (w + .85, .34, .30), (x, y - .16, zc + h / 2 + .24), trim, .03)
        if f == 1:      # трикутний сандрик
            yy = (y - .42, y + .05); P = [(x - w / 2 - .55, a_, zc + h / 2 + .42) for a_ in yy] + [(x + w / 2 + .55, a_, zc + h / 2 + .42) for a_ in yy] + [(x, a_, zc + h / 2 + 1.02) for a_ in yy]; bl.mesh('ped', P, [(0, 2, 4), (1, 5, 3)], None, False, trim); bl.mesh('ped2', P, [(0, 4, 5, 1), (4, 2, 3, 5), (2, 0, 1, 3)], None, False, trim)
            for sd in (-1, 1): q = B('ps', (1.18, .52, .11), (x + sd * (w / 4 + .28), y - .20, zc + h / 2 + .80), snow, .045); q.rotation_euler = (0, sd * math.atan2(.60, w / 2 + .55), 0)
        else: B('ls', (w + .8, .32, .10), (x, y - .17, zc + h / 2 + .43), snow, .04)
    for i in range(7):
        for f in range(3):
            if f == 0 and i == 3: continue
            window(i, f)
    # портал і сходи
    B('dr', (1.9, .12, 3.1), (0, WY - .06, Z0 + 1.45), m.plank, .02); [B('dp', (.70, .06, .95), (sx * .46, WY - .14, Z0 + zz), m.plank, .05) for sx in (-1, 1) for zz in (.70, 1.85)]; B('dm', (.08, .16, 3.0), (0, WY - .10, Z0 + 1.45), wood)
    for sx in (-1, 1): bl.lathe('colm', [(0, 0), (.34, 0), (.34, .16), (.25, .24), (.235, 1.6), (.21, 2.95), (.30, 3.05), (.34, 3.2), (0, 3.2)], 40, trim).location = (sx * 1.55, WY - .75, Z0)
    B('arch', (4.2, 1.25, .42), (0, WY - .55, Z0 + 3.42), trim, .04); B('as', (4.2, 1.25, .17), (0, WY - .55, Z0 + 3.71), snow, .07)
    for k in range(6): B('st', (4.4 + k * .5, .42, .2), (0, WY - 1.35 - k * .40, Z0 - .1 - k * .2), stone, .015); B('sts', (4.3 + k * .5, .34, .06), (0, WY - 1.36 - k * .40, Z0 + .02 - k * .2), snow, .025)
    # дах із мансардними вікнами, комини, сніг
    zt = Z0 + 3 * FH + 1.25; rf = V.hipped(12.7, 5.3, zt, zt + 4.4, 8.6, roof); rf.location = (0, WY + 4.6, 0); rs = V.hipped(12.6, 5.2, zt + .28, zt + 4.75, 8.7, snow, .22, .05); rs.location = (0, WY + 4.6, 0)
    for x in (-6.6, 0, 6.6): B('do', (1.7, 2.4, 1.9), (x, WY + 1.7, zt + 1.35), wall); B('dg', (.95, .1, 1.15), (x, WY + .47, zt + 1.35), dk); [B('df', a_, (x + dx, WY + .42, zt + 1.35 + dz), wood) for a_, dx, dz in (((.09, .1, 1.2), -.5, 0), ((.09, .1, 1.2), .5, 0), ((1.1, .1, .09), 0, .6), ((1.1, .1, .09), 0, -.6), ((.06, .1, 1.2), 0, 0))]; q = V.hipped(1.12, 1.5, zt + 2.28, zt + 3.05, .3, snow, .12, .03); q.location = (x, WY + 1.7, 0)
    for x in (-9, -3.6, 4.4, 9.2): B('ch', (.8, .8, 2.4), (x, WY + 5.2, zt + 4.2), base, .03); B('chs', (.95, .95, .26), (x, WY + 5.2, zt + 5.5), snow, .1)
    for x in (-12.05, 12.05): bl.cyl('gut', (x, WY - .18, .4), (x, WY - .18, zt - .4), .075, iron, 12)
    # сусідні будинки — темні
    for sx, h_, w_ in ((-1, 11.5, 14), (1, 13.0, 14)):
        X = sx * (12.3 + w_ / 2); B('nb', (w_, 9, h_), (X, WY + 5.2, h_ / 2), base if sx < 0 else plaster('nbw', (.36, .33, .33), 12, .3, .02)); B('ns', (w_ + .7, 9.6, .5), (X, WY + 5.2, h_ + .2), snow, .2)
        for i in range(4):
            for f in range(3): xx = X - w_ / 2 + 1.9 + i * 3.4; B('ng', (1.2, .06, 2.0), (xx, WY + .68, 2.7 + f * 3.7), dk); B('nt', (1.7, .26, .16), (xx, WY + .60, 1.6 + f * 3.7), snow, .05); [B('nf', (.1, .12, 2.1), (xx + k * .6, WY + .64, 2.7 + f * 3.7), wood) for k in (-1, 0, 1)]
    # площа: замети, стежка, сліди
    def hz(x, y): p = np.abs(x - .5 * np.sin(y / 5)); z = .16 * (V.fbm(x / 3.1, y / 3.1, 5, 3) - .5) + .05 * (V.fbm(x * 1.7, y * 1.7, 3, 9) - .5); z = z + .42 * np.exp(-((p - 2.3) / .8) ** 2) * V.sst(3, 7, y) - .12 * np.exp(-(p / 1.35) ** 6); return z + .5 * V.sst(WY - 3.2, WY - 1.2, y) * V.sst(3.6, 5.5, np.abs(x))
    X, Y = np.meshgrid(np.linspace(-16, 16, 1100), np.linspace(1, WY + .5, 1050), indexing='ij'); Z = hz(X, Y)
    for k in range(62): yy = 2.4 + k * .40; xx = .5 * math.sin(yy / 5) + (.15 if k % 2 else -.15); Z -= .075 * np.exp(-((X - xx) / .085) ** 4 - ((Y - yy) / .16) ** 4)
    bl.mesh('gr', np.stack([X, Y, Z], -1).reshape(-1, 3), bl.grid_faces(1100, 1050), None, True, snow)
    # ліхтарі
    lamp = O.emi('lamp', (1, .62, .28), 30)
    for sx, y in ((-1, 19.5), (1, 19.5), (-1, 9.5)):
        x = sx * 5.4 - (0 if y > 15 else -.2); bl.lathe('post', [(0, 0), (.24, 0), (.24, .3), (.14, .5), (.09, .8), (.065, 3.6), (.10, 3.7), (.05, 3.85), (0, 3.85)], 24, iron).location = (x, y, 0); bl.lathe('lgl', [(0, 0), (.13, 0), (.21, .52), (0, .52)], 6, lamp).location = (x, y, 3.9); bl.lathe('lcap', [(.30, .52), (.20, .68), (.05, .88), (0, .95)], 6, iron).location = (x, y, 3.9); bl.lathe('ls', [(.29, .57), (.19, .75), (0, .80)], 6, snow).location = (x, y, 3.9)
        l = bpy.data.lights.new('l', 'POINT'); l.energy = 190; l.color = (1, .58, .26); l.shadow_soft_size = .18; q = bpy.data.objects.new('l', l); S.collection.objects.link(q); q.location = (x, y - .45, 4.15)
    HT = [V.fir(170 + k, m.green, m.snow, m.trunk, 9.0, .95) for k in range(2)]; [setattr(q, 'location', (0, -900, 0)) for q in HT]
    for x, y, s_, k in ((-9.4, 24.0, .95, 0), (9.6, 24.5, 1.08, 1), (-7.4, 13.0, .52, 1), (8.0, 14.5, .62, 0)): V.inst(HT[k], (x, y, -.1), s_, g.uniform(0, 6))
    # світло: ніч, вікно на сніг, куля
    bl.bg(.10, .17, .38, .20); bl.sun((-.4, -.5, .8), .16, (.55, .72, 1.0), 18)
    x, zc = cols[3 + WIN[0]], Z0 + WIN[1] * FH + 2.15; l = bpy.data.lights.new('wl', 'AREA'); l.energy = 420; l.color = (1, .58, .25); l.shape = 'RECTANGLE'; l.size = 1.2; l.size_y = 2.1; q = bpy.data.objects.new('wl', l); S.collection.objects.link(q); q.location = (x, WY - .5, zc); q.rotation_euler = (math.radians(68), 0, 0); q.visible_camera = False; H['wl'] = l
    if orb: O.orb('work/birthvideo/photo.png', ORB, tuple(o), 1.12, (.60, .22, 1.0), 900.0, 13.0)

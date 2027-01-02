# Гаряче горнятко в хуртовині під Говерлою. З videos/tools: python3 scenes/spacecold/karpaty.py render <spp> <res%> | comp <вихід.jpg> [t]
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'quadrantids'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('..', 'threesuns'), ('..', 'year2026'))]
K = os.path.join(HERE, '..', '..', 'work', 'spacecold'); F3 = np.float32; PX, PY = -.10, 1.35; FOV = 46.0
def render(spp, res, night=False):
    OUT, NPZ = ('nich.exr', 'nich.npz') if night else ('kar.exr', 'kar.npz')
    import bpy, bl, dolyna as D, village as V, ridge as R, tcam as T
    D.scene(spp, res); S = bl.S; S.render.resolution_x, S.render.resolution_y = 1080, 1920; S.cycles.max_bounces = 8; S.cycles.transmission_bounces = 6; fbm = V.fbm; g = np.random.default_rng(5); z0 = float(D.hz(0, 0)) + 1.05; L = bl.link
    wood = bl.mat('tbl', (.20, .135, .085), .78); b = wood.node_tree.nodes['Principled BSDF']; tc = bl.node(wood, 'ShaderNodeTexCoord'); mp = bl.node(wood, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, 34, 34); L(wood, tc.outputs['Object'], mp.inputs[0]); nz = bl.node(wood, 'ShaderNodeTexNoise', Scale=1.0, Detail=10.0, Roughness=.65, Distortion=.6); L(wood, mp.outputs[0], nz.inputs['Vector']); rp = bl.node(wood, 'ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position = .32; e[0].color = (.045, .028, .018, 1); e[1].position = .68; e[1].color = (.33, .24, .165, 1); L(wood, nz.outputs[0], rp.inputs[0]); L(wood, rp.outputs[0], b.inputs['Base Color']); bp = bl.node(wood, 'ShaderNodeBump', Strength=.8, Distance=.006); L(wood, nz.outputs[0], bp.inputs['Height']); L(wood, bp.outputs[0], b.inputs['Normal'])
    fr = bl.node(wood, 'ShaderNodeTexNoise', Scale=60.0, Detail=12.0, Roughness=.75); L(wood, tc.outputs['Object'], fr.inputs['Vector']); fb = bl.node(wood, 'ShaderNodeTexNoise', Scale=5.0, Detail=4.0); L(wood, tc.outputs['Object'], fb.inputs['Vector']); ad = bl.node(wood, 'ShaderNodeMath', operation='ADD'); L(wood, fr.outputs[0], ad.inputs[0]); L(wood, fb.outputs[0], ad.inputs[1]); mr = bl.node(wood, 'ShaderNodeMapRange'); mr.inputs[1].default_value = 1.02; mr.inputs[2].default_value = 1.20; L(wood, ad.outputs[0], mr.inputs[0]); mx = bl.node(wood, 'ShaderNodeMix', data_type='RGBA'); L(wood, mr.outputs[0], mx.inputs[0]); L(wood, rp.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.80, .86, .94, 1); L(wood, mx.outputs[2], b.inputs['Base Color'])
    for i in range(4): o = bl.box('pl', (3.2, .205, .05), (PX, PY - .33 + .215 * i, z0 - .025 + g.normal(0, .003)), wood, None, .008); o.rotation_euler = (g.normal(0, .006), 0, g.normal(0, .004))      # дошки стола
    sn = V.snow_mat(); sn.name = 'sn2'
    for q in sn.node_tree.nodes:
        if q.type == 'TEX_NOISE': q.inputs['Scale'].default_value *= 9
        if q.type == 'BUMP': q.inputs['Distance'].default_value *= .09
    b = sn.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = .35; b.inputs['Subsurface Radius'].default_value = (.5, .8, 1.0); b.inputs['Subsurface Scale'].default_value = .012
    X, Y = np.meshgrid(np.linspace(-1.6, 1.4, 1000), np.linspace(-.445, .43, 420), indexing='ij'); r = np.hypot(X - .0, Y); n1 = fbm(X * 3 + 4, Y * 4 + 2, 5, 3); n2 = fbm(X * 26, Y * 30, 4, 8)      # сніг на столі, навколо горнятка — розталий круг
    n3 = fbm(X * 95, Y * 95, 4, 18); n4 = fbm(X * 9, Y * 12, 5, 28); h = .034 * V.sst(.12, .50, r + .34 * (n1 - .5) + .16 * (n4 - .5)) * (.45 + 1.2 * n1) + .016 * (n4 - .5) + .009 * (n2 - .5) + .0045 * (n3 - .5) - .0045; ed = np.minimum(Y + .445, .43 - Y); h = h * V.sst(0, .05, ed + .02 * (n1 - .5)); h -= .004; bl.mesh('ts', np.stack([X + PX, Y + PY, h + z0 + .002], -1).reshape(-1, 3), bl.grid_faces(1000, 420), None, True, sn)
    # емальоване горнятко 9 см
    en = bl.mat('enamel', (.78, .80, .80), .16, 0.0); q = en.node_tree.nodes['Principled BSDF']; q.inputs['Coat Weight'].default_value = .6; q.inputs['Coat Roughness'].default_value = .05; nv = bl.mat('rim', (.012, .022, .085), .18); q = nv.node_tree.nodes['Principled BSDF']; q.inputs['Coat Weight'].default_value = .6
    s = 1.15; H_, R_ = .088 * s, .045 * s; pr = [(0, .002), (R_ * .86, .002), (R_ * .95, .005), (R_ * .99, .012), (R_, .024)] + [(R_, z) for z in np.linspace(.03, H_ - .004, 10)] + [(R_ + .0012, H_ - .002), (R_ + .0010, H_ + .0008), (R_ - .0006, H_ + .0008), (R_ - .002, H_ - .003), (R_ - .0022, H_ * .5), (R_ - .0022, .010), (0, .008)]; cup = bl.lathe('cup', [(a, z) for a, z in pr], 160, en); cup.location = (PX, PY, z0 + .002)
    a = np.linspace(0, 2 * np.pi, 160, endpoint=False); ph = np.linspace(0, 2 * np.pi, 20, endpoint=False); A, P = np.meshgrid(a, ph, indexing='ij')
    for zz, rr, ra in ((H_, R_, .0022), (.004, R_ * .93, .0016)): o = bl.mesh('rim', np.stack([(rr + ra * np.cos(P)) * np.cos(A), (rr + ra * np.cos(P)) * np.sin(A), zz + ra * np.sin(P)], -1).reshape(-1, 3), np.array([[i * 20 + j, ((i + 1) % 160) * 20 + j, ((i + 1) % 160) * 20 + (j + 1) % 20, i * 20 + (j + 1) % 20] for i in range(160) for j in range(20)]), None, True, nv); o.location = cup.location
    u = np.linspace(0, 1, 90); th = np.pi * (.5 - u); cx = R_ - .002 + .034 * s * np.cos(th) ** .8; cz = H_ * .52 + .030 * s * np.sin(th); aa = math.radians(-22); C = np.stack([cx * math.cos(aa), cx * math.sin(aa), cz], -1); Tn = np.gradient(C, axis=0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True); B = np.array([-math.sin(aa), math.cos(aa), 0]); Nn = np.cross(Tn, B); W_ = np.stack([C + .0062 * math.cos(p) * B + .0026 * math.sin(p) * Nn for p in ph], 1); o = bl.mesh('hnd', W_.reshape(-1, 3), bl.grid_faces(90, 20, True), None, True, nv); o.location = cup.location
    tea = bl.mat('tea', (.20, .045, .008), .03); q = tea.node_tree.nodes['Principled BSDF']; q.inputs['Transmission Weight'].default_value = .5; q.inputs['IOR'].default_value = 1.33; o = bl.lathe('tea', [(R_ - .0021, H_ - .0115), (R_ - .004, H_ - .0125), (0, H_ - .0125)], 96, tea); o.location = cup.location
    gr = [(PX + .30 * math.cos(v) * g.uniform(.4, 1.6), PY - .02 + .22 * math.sin(v) * g.uniform(.4, 1.5)) for v in g.uniform(0, 6.28, 420)]      # сніжинки й грудочки на дошках
    for x, y in gr:
        if math.hypot(x - PX, y - PY) < .07: continue
        r_ = g.lognormal(-7.25, .55); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r_, location=(x, y, z0 + r_ * .5)); o = bpy.context.object; o.data.materials.append(sn); o.scale = (1, g.uniform(.6, 1.2), g.uniform(.5, .9))
    if night:      # зорі й місячне світло, тепло з вікон хатини
        bl.bg(.10, .18, .40, .16); bl.sun((-.55, -.35, .62), .42, (.60, .76, 1), 1.2)
        for q_ in bpy.data.materials:
            if q_.node_tree and q_.name.startswith('win'): b = q_.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, .55, .20, 1); b.inputs['Emission Strength'].default_value = 5.0
        for dx, dy in ((-1.8, -5.0), (1.6, -5.2)): l = bpy.data.lights.new('wl', 'POINT'); l.energy = 260; l.color = (1, .55, .22); l.shadow_soft_size = .8; o = bpy.data.objects.new('wl', l); o.location = (T.HX + dx, T.HY + dy, float(D.hz(T.HX + dx, T.HY + dy)) + 1.6); S.collection.objects.link(o)
        l = bpy.data.lights.new('wl', 'AREA'); l.energy = 1.1; l.size = .5; l.color = (1, .60, .28); o = bpy.data.objects.new('wl', l); o.location = (.95, .55, z0 + .55); S.collection.objects.link(o); import mathutils; o.rotation_euler = (o.location - mathutils.Vector((PX, PY, z0))).to_track_quat('Z', 'Y').to_euler()
    else: bl.bg(.34, .50, .80, .50); bl.sun(tuple(T.d(T.YS + 17, 9.0)), 7.0, (1, .66, .36), 1.0)
    R.passes(); cz_ = z0 + .185; f = np.array([PX + .035, PY, z0 + .125]) - np.array([.02, .60, cz_]); f /= np.linalg.norm(f); bl.setcam((.02, .60, cz_), tuple(f), (0, 0, 1), FOV); d = S.camera.data; d.dof.use_dof = True; d.dof.focus_distance = .74; d.dof.aperture_fstop = 5.6; d.sensor_height = 24; d.clip_start = .02; np.savez(os.path.join(K, NPZ), o=(.02, .60, cz_), f=f, cup=(PX, PY, z0 + .002 + H_), sun=T.d(T.YS + 17, 9.0), R=R_); R.shot(os.path.join(K, OUT))
_C = {}
def _g(seed):
    if seed not in _C: _C[seed] = np.random.default_rng(seed).random((256, 256)).astype(F3)
    return _C[seed]
def nz(x, y, o=6, seed=1, gn=.55):
    import cv2; s = 0; A = 1; n = 0
    for i in range(o): s = s + A * cv2.remap(_g(seed + i), np.mod(x * 2 ** i, 256).astype(F3), np.mod(y * 2 ** i, 256).astype(F3), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP); n += A; A *= gn
    return s / n
W, H = 1080, 1920
def plate(name):
    if name not in _C:
        import cv2; from look import rgba, chans; p = os.path.join(K, name + '.exr'); a = np.nan_to_num(rgba(p)[0]).astype(F3); d = next(v for k_, v in chans(p).items() if 'Depth' in k_); d = np.minimum(np.nan_to_num(d, posinf=1e4), 1e4).astype(F3); d = np.where(d < 4, d, np.exp(cv2.GaussianBlur(cv2.medianBlur(np.log(np.maximum(d, 4)), 5), (0, 0), a.shape[0] / 640))).astype(F3); _C[name] = a, d, dict(np.load(os.path.join(K, name + '.npz')))
    return _C[name]
def orion(f, r, u, ut=16.6, day=14):
    """справжнє небо над Говерлою 14.01.2027 о 18:36: камера в екваторіальних осях"""
    import eng as E, astronomy as A; la, lo, a0 = math.radians(48.1866), math.radians(24.4250), math.radians(122.0); t = A.Time.Make(2027, 1, day, 0, 0, 0).AddDays(ut / 24); g = math.radians(A.SiderealTime(t) * 15) + lo; e = np.array([-math.sin(g), math.cos(g), 0]); z = np.array([math.cos(la) * math.cos(g), math.cos(la) * math.sin(g), math.sin(la)]); n = np.cross(z, e); X = e * math.cos(a0) * -1 * -1 + 0 * n; X = e * math.cos(a0) - n * math.sin(a0); Y = e * math.sin(a0) + n * math.cos(a0); R = np.stack([X, Y, z], 1); return [R @ v for v in (f, r, u)]
def kadr(t, night=False, zoom=1.0):
    """лінійне зображення кадру; t — секунди"""
    import cv2, eng as E
    A_, D_, q = plate('nich' if night else 'kar'); h0, w0 = A_.shape[:2]; s = W / w0 * zoom; M = np.array([[s, 0, W / 2 - s * w0 / 2], [0, s, H / 2 - s * h0 / 2]], F3); a = cv2.warpAffine(A_, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); d = cv2.warpAffine(D_, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    f = q['f']; r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); k = (H / 2) / math.tan(math.radians(FOV / 2)) * zoom; yy, xx = np.mgrid[:H, :W].astype(F3); pj = lambda P: (lambda v: (W / 2 + k * (v @ r) / (v @ f), H / 2 - k * (v @ u) / (v @ f), v @ f))(np.asarray(P, float) - q['o'])
    X = (xx - W / 2) / k; Y = -(yy - H / 2) / k; D = f[None, None] + X[..., None] * r + Y[..., None] * u; D = (D / np.linalg.norm(D, axis=-1, keepdims=True)).astype(F3); an = np.degrees(np.arccos(np.clip(D @ q['sun'].astype(F3), -1, 1)))[..., None]; e = np.degrees(np.arcsin(D[..., 2]))[..., None]; al = np.clip(a[..., 3:], 0, 1)
    if night:
        sk = np.zeros((H, W, 3), F3); ef, er, eu = orion(f, r, u); E.sky(sk, (np.zeros(3), ef, er, eu, k), gain=.80, band=.7); sk = sk * np.clip(.35 + e / 12, .3, 1) + F3((.010, .016, .034)) * (1 + 1.4 * np.exp(-np.clip(e, 0, 90) / 7)); im = a[..., :3] + sk * (1 - al); tr = np.exp(-d / 5200)[..., None]; im = np.where(d[..., None] < 3, im, im * tr * al + im * (1 - al) + F3((.012, .019, .038)) * (1 - tr) * al)
    else:
        fog = F3((.30, .41, .60)) * (.80 - .32 * np.clip(e / 30, 0, 1)) + F3((1.0, .66, .38)) * (1.25 * np.exp(-(an / 11)) + .50 * np.exp(-(an / 30))); gust = nz(xx / 260 - 2.6 * t, yy / 110 + xx / 900, 6, 11); od = (d / 1.15e2) ** .62 * (.20 + 1.05 * gust); od = np.where(d < 4, 0, od); tr = np.exp(-od)[..., None]; im = a[..., :3] * tr * al + fog * (1 - tr * al)
    # пара
    cx, cy, cz = pj(q['cup']); R = q['R'] * k / cz; sx = (xx - cx) / R; sy = (cy - yy) / R; h = np.clip(sy + .15, 0, None); wind = (.05 * h + .012 * h ** 2) if night else (.10 * h + .30 * h ** 1.75) * (1 + .16 * math.sin(t * 2.1) + .10 * math.sin(t * 3.7)); rise = 1.1 * t if night else 2.6 * t; sl = 1.2 * t if night else 2.4 * t; w1 = nz(sx * 1.1 - (0 if night else sl), sy * 1.0 - rise, 4, 31) - .5; w2 = nz(sx * 1.1 + 50 - (0 if night else sl), sy + 20 - rise, 4, 41) - .5; x = sx - wind + w1 * (.5 + 1.5 * h ** .8) * (.8 if night else 1); y = sy + w2 * np.minimum(h, 2); wd = .72 + (.20 if night else .42) * h; c = np.clip(1 - np.abs(x / wd) ** 2.2, 0, 1) ** 1.3
    st = nz(x * 2.1 / (1 + .25 * h) + 9, y * .75 - rise * 1.2, 6, 51, .58); rg = 1 - np.abs(2 * nz(x * 1.5 / (1 + .2 * h) + 90, y * .60 - rise * 1.2, 5, 61, .55) - 1); st = np.clip((st - .40) * 2.6, 0, 1) * .55 + np.clip((rg - .66) * 3.0, 0, 1) ** 1.5 * .50; rim = np.clip((sy + np.sqrt(np.clip(1 - sx ** 2, 0, 1)) * .22 + .02) / .25, 0, 1); S_ = (c * st * np.exp(-h / (3.6 if night else 4.6)) * rim * (.62 if night else 1.05)).astype(F3); S_ = np.clip(cv2.GaussianBlur(S_, (0, 0), 2.4), 0, .92); S_ = S_ * np.clip(1 - h / 7, 0, 1) + cv2.GaussianBlur(S_, (0, 0), 9) * np.clip(h / 7, 0, 1); S_ = S_.astype(F3)[..., None]
    col = (F3((.16, .17, .22)) + F3((.20, .11, .05)) * np.clip((xx - cx) / R * .5 + .6, 0, 1)[..., None]) if night else F3((.80, .86, .95)) * .95 + F3((1, .70, .42)) * (.9 * np.exp(-an / 24)); im = im * (1 - S_ * .80) + col * S_ * 1.12
    near = np.zeros((H, W), F3); g = np.random.default_rng(9)      # сніг: сніжинки летять за вітром; уночі — кілька повільних іскор
    for n, lo, hi, sg, ln, br in (((90, 3, 20, .9, 1.2, .5), (26, 1, 2, 1.8, 1.5, .35)) if night else ((2600, 6, 30, .8, 9, .55), (900, 2, 6, 1.3, 20, .60), (170, .9, 2, 2.6, 44, .55), (16, .3, .6, 8, 120, .42))):
        L = np.zeros((H, W), F3); WW, HH = W + 300, H + 200; x0 = g.uniform(0, WW, n); y0 = g.uniform(0, HH, n); z = g.uniform(lo, hi, n); l = ln * g.uniform(.5, 1.4, n); aa = np.radians((80 if night else 17) + g.normal(0, 7, n)); b = br * g.uniform(.3, 1, n); v = l * (22 if night else 42); ph = g.uniform(0, 6.28, n); x0 = (x0 + v * np.cos(aa) * t) % WW - 150; y0 = (y0 + v * np.sin(aa) * t + (0 if night else 14 * np.sin(t * 2.4 + ph))) % HH - 100; x1 = x0 + l * np.cos(aa); y1 = y0 + l * np.sin(aa); xm = np.clip(x0, 0, W - 1).astype(int); ym = np.clip(y0, 0, H - 1).astype(int); ok = (d[ym, xm] >= z) | (z <= .9)
        for i in np.nonzero(ok)[0]: cv2.line(L, (int(x0[i] * 8), int(y0[i] * 8)), (int(x1[i] * 8), int(y1[i] * 8)), float(b[i]), max(1, int(sg * 1.5)), cv2.LINE_AA, 3)
        near = 1 - (1 - near) * (1 - np.clip(cv2.GaussianBlur(L, (0, 0), sg), 0, 1))
    im = im + near[..., None] * (F3((.10, .13, .20)) if night else F3((.72, .80, .92)) * .55 + F3((1, .72, .45)) * 1.1 * np.exp(-an / 20)); return im.astype(F3)
def comp(out, t=0.0, night=False):
    import cv2, eng as E; cv2.imwrite(out, E.to_u8(E.post(kadr(t, night), seed=2, expo=1.9 if night else 1.0, bloom=.26, thr=1.0, sat=1.12, vig=.24, grain=.006))[..., ::-1], [1, 94])
if __name__ == '__main__': render(int(sys.argv[2]), int(sys.argv[3]), len(sys.argv) > 4) if sys.argv[1] == 'render' else comp(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.0, len(sys.argv) > 4)

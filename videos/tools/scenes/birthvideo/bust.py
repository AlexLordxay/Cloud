# Заглушка замість фото: людина зі спини дивиться на теплі вогні (3D, волосся — справжні пасма) -> work/birthvideo/photo.png. На замовлення сюди йде фото людини.
#   python3 scenes/birthvideo/bust.py [spp] [px]     одиниці — сантиметри; людина дивиться в +y, камера позаду
import os, sys, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, orb as O
from mathutils import Vector
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
SPP, PX = int(sys.argv[1]) if len(sys.argv) > 1 else 200, int(sys.argv[2]) if len(sys.argv) > 2 else 1024
bl.init(SPP, 100); S = bl.S; S.render.resolution_x = S.render.resolution_y = PX; S.render.film_transparent = False; g = np.random.default_rng(5); c = S.cycles; c.max_bounces = 10; c.transmission_bounces = 6
LO, HI, H = np.array([-27., -17., -46.]), np.array([27., 17., 14.]), .24; ax = [np.arange(LO[i], HI[i], H) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(np.float32)
yaw, pit, rol = math.radians(-24), math.radians(7), math.radians(4); cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit), math.cos(rol), math.sin(rol)
RH = (np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])).astype(np.float32); PV = np.array([0, -1.5, -9.0], np.float32)      # голова повернута й трохи піднята
Q = (P - PV) @ RH + PV
def ell(p, c, r, R=None): q = p - np.float32(c); q = q @ np.float32(R) if R is not None else q; r = np.float32(r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(p, a, b, r0, r1): a, b = np.float32(a), np.float32(b); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def rz(a): c_, s_ = math.cos(a), math.sin(a); return np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]])
def rx(a): c_, s_ = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c_, -s_], [0, s_, c_]])
# голова: череп, потилиця, щелепа, вилиці
hd = su(ell(Q, (0, .6, 1.6), (7.3, 9.1, 8.3)), ell(Q, (0, -2.6, .4), (6.8, 6.9, 6.8)), 2.5); hd = su(hd, ell(Q, (0, 4.2, -5.2), (5.5, 4.9, 7.4)), 3.0); hd = su(hd, cap(Q, (0, 7.6, -11.0), (0, 7.4, -11.2), 1.9, 1.9), 2.2)
for s in (-1, 1): hd = su(hd, cap(Q, (s * 5.9, .8, -5.0), (s * 4.6, 3.8, -9.6), 1.6, 1.4), 2.0)
scalp = hd.copy()
# вуха: чаша з завитком
for s in (-1, 1):
    R = rz(s * .42) @ rx(-.22); e = ell(Q, (s * 7.75, .1, -2.4), (.62, 1.75, 3.15), R); cup = ell(Q, (s * 8.35, .45, -2.2), (.72, 1.15, 2.3), R); e = -su(-e, cup, .35); hd = su(hd, e, .55)
nk = cap(P, (0, .2, -6), (0, -1.6, -17), 4.95, 5.4); body = su(hd, nk, 2.6)
for s in (-1, 1): body = su(body, cap(P, (s * 1.5, -2.6, -12.5), (s * 15.0, -1.6, -20.6), 3.9, 4.0), 4.5)
# светр: плечі, спина, високий комір із складками
cl = cap(P, (-16.5, -1, -23.2), (16.5, -1, -23.2), 5.6, 5.6)
for s in (-1, 1): cl = su(cl, cap(P, (s * 1.8, -2.4, -14.8), (s * 15.5, -1.4, -20.6), 4.8, 5.2), 4.0); cl = su(cl, cap(P, (s * 18.6, -1, -24.5), (s * 21.5, 0, -46), 5.8, 5.0), 3.0)
cl = su(cl, ell(P, (0, -1.0, -38), (18.5, 11.0, 19)), 4.0)
n3 = lambda sd, k: (lambda a: a / a.std())(gaussian_filter(np.random.default_rng(sd).standard_normal(P.shape[:3]).astype(np.float32), k)); fold = n3(1, (11, 8, 5)); cl += .28 * fold
rr = np.hypot(P[..., 0], P[..., 1] + 1.4); zc = P[..., 2] + 11.4 - .13 * (P[..., 1] + 1.4)
col = np.hypot(np.maximum(np.abs(rr - 6.7 + .10 * zc) - .35, 0), np.maximum(np.abs(zc) - 1.7, 0)) - .85 + .16 * fold; ro = np.hypot(rr - 7.2 + .1 * fold, (zc + 1.6)) - 1.35 ; col = su(col, ro, .5); cl = su(cl, col, .8)
def surf(F, nm, m): V, T, _, _ = marching_cubes(F, level=0, spacing=(H, H, H)); V = V + LO; o = bl.mesh(nm, V, T[:, ::-1], None, True, None); o.data.materials.append(m); return V, T
sk = bl.mat('skin', (.42, .20, .125), .52); b = sk.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = .9; b.inputs['Subsurface Radius'].default_value = (1.0, .28, .12); b.inputs['Subsurface Scale'].default_value = .9
nz = bl.node(sk, 'ShaderNodeTexNoise', Scale=5.0, Detail=6.0); tc = bl.node(sk, 'ShaderNodeTexCoord'); bl.link(sk, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(sk, 'ShaderNodeBump', Strength=.10, Distance=.05); bl.link(sk, nz.outputs[0], bp.inputs['Height']); bl.link(sk, bp.outputs[0], b.inputs['Normal'])
surf(np.maximum(body, -(P[..., 2] + 11.9)), 'body', sk)      # під коміром тіла не видно
kn = bl.mat('knit', (.050, .058, .085), .95); b = kn.node_tree.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .5; b.inputs['Sheen Roughness'].default_value = .5
tc = bl.node(kn, 'ShaderNodeTexCoord'); w1 = bl.node(kn, 'ShaderNodeTexWave', Scale=1.35, Distortion=1.2, Detail=2.0); w1.bands_direction = 'X'; bl.link(kn, tc.outputs['Object'], w1.inputs['Vector']); w2 = bl.node(kn, 'ShaderNodeTexWave', Scale=1.9, Distortion=1.5, Detail=2.0); w2.bands_direction = 'Z'; bl.link(kn, tc.outputs['Object'], w2.inputs['Vector']); mu = bl.node(kn, 'ShaderNodeMath', operation='MULTIPLY'); bl.link(kn, w1.outputs['Fac'], mu.inputs[0]); bl.link(kn, w2.outputs['Fac'], mu.inputs[1]); bp = bl.node(kn, 'ShaderNodeBump', Strength=.7, Distance=.12); bl.link(kn, mu.outputs[0], bp.inputs['Height']); bl.link(kn, bp.outputs[0], b.inputs['Normal'])
Vc, Tc = surf(cl, 'knit', kn)
# волосся
gr = np.stack(np.gradient(scalp, H), -1); SD = lambda p: map_coordinates(scalp, ((p - LO) / H).T, order=1, mode='nearest')
def GR(p): q = ((p - LO) / H).T; n = np.stack([map_coordinates(gr[..., i], q, order=1, mode='nearest') for i in range(3)], -1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
Vh, Th, _, _ = marching_cubes(scalp, level=0, spacing=(H, H, H)); Vh = Vh + LO; ce = Vh[Th].mean(1); ar = np.linalg.norm(np.cross(Vh[Th[:, 1]] - Vh[Th[:, 0]], Vh[Th[:, 2]] - Vh[Th[:, 0]]), axis=1); L_ = (ce - PV) @ RH + PV
lim = np.where(L_[:, 1] < -2, -8.6 + .03 * L_[:, 0] ** 2, np.where(L_[:, 1] < 3.2, -8.6 + (L_[:, 1] + 2) / 5.2 * 9.6, 1.0 + (L_[:, 1] - 3.2) * .9)); ok = L_[:, 2] > lim; pr = ar * ok; pr /= pr.sum()
sc = bl.mat('scalp', (.010, .005, .003), 1.0); sc.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0; F_ = Th[ok]; Vs = Vh + GR(Vh) * .10; bl.mesh('scalp', Vs, F_[:, ::-1], None, True, sc)
def roots(n): i = g.choice(len(Th), n, p=pr); u = g.random((n, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); a, b_, c_ = Vh[Th[i, 0]], Vh[Th[i, 1]], Vh[Th[i, 2]]; return a + (b_ - a) * u[:, :1] + (c_ - a) * u[:, 1:]
NG, NS, M = 3000, 130000, 16; Rg = roots(NG); wh = PV + RH @ (np.array([1.2, 2.6, 9.4]) - PV); dn = RH @ np.array([0, -.12, -1.0])
nf = np.random.default_rng(9); K1, F1 = nf.normal(0, .42, (6, 3)), nf.uniform(0, 6.28, (6, 3)); field = lambda p: np.sin(p @ K1.T[:, :6] + F1[:, 0])[:, :3] * .6 + np.sin(p @ (K1.T[:, ::-1] * 1.9) + F1[:, 1])[:, :3] * .4
def grow(R0):
    L0 = (R0 - PV) @ RH + PV; ln = np.interp(L0[:, 2], [-9, -6, -1, 5, 10], [1.6, 3.2, 5.4, 7.2, 7.8]) * g.uniform(.72, 1.18, len(R0)); p = R0.copy(); out = [p.copy()]; jit = g.normal(0, .30, (len(R0), 3)); lift = g.uniform(.55, 1.25, len(R0))[:, None] * np.interp(L0[:, 2], [-9, -4, 6, 10], [.35, .65, 1.1, 1.25])[:, None]
    for k in range(1, M):
        u = k / (M - 1); n = GR(p); f = p - wh; f -= n * (f * n).sum(1, keepdims=True); f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), .8); d = f * .9 + dn * (.35 + .9 * u) + n * lift * (1.5 * math.exp(-3.4 * u) - .10) + field(p * .8) * .75 + jit; d /= np.linalg.norm(d, axis=1, keepdims=True); p = p + d * (ln / (M - 1))[:, None]; s = SD(p); hmin = .10 + .85 * u * lift[:, 0]; p = p + GR(p) * np.maximum(hmin - s, 0)[:, None]; out.append(p.copy())
    return np.stack(out, 1)
G_ = grow(Rg); Rs = roots(NS); ig = cKDTree(Rg).query(Rs, k=3)[1][np.arange(NS), g.choice(3, NS, p=(.62, .25, .13))]; u = np.linspace(0, 1, M)[None, :, None]; off = (Rs - Rg[ig])[:, None]
curl = np.sin(u * g.uniform(3, 9, (NS, 1, 3)) + g.uniform(0, 6.28, (NS, 1, 3))) * g.gamma(1.6, .07, (NS, 1, 1)) * u; cut = g.uniform(.72, 1.0, (NS, 1, 1)); ui = u * cut * (M - 1); i0 = np.minimum(ui.astype(int), M - 2)[..., 0]; fr = ui - i0[..., None]; GG = G_[ig]; ii = np.arange(NS)[:, None]; HP = GG[ii, i0] * (1 - fr) + GG[ii, i0 + 1] * fr + off * (1 - .62 * u ** 1.1) + curl
fly = g.random(NS) < .035; HP[fly] += (GR(Rs[fly])[:, None] * g.uniform(.5, 2.4, (fly.sum(), 1, 1)) + g.normal(0, .5, (fly.sum(), 1, 3))) * u ** 1.6
def strands(nm, A, r, m):
    n, k = A.shape[:2]; hc = bpy.data.hair_curves.new(nm); hc.add_curves([k] * n); hc.materials.append(m); o = bpy.data.objects.new(nm, hc); S.collection.objects.link(o); hc.position_data.foreach_set('vector', A.astype(np.float32).ravel())
    if 'radius' not in hc.attributes: hc.attributes.new('radius', 'FLOAT', 'POINT')
    hc.attributes['radius'].data.foreach_set('value', np.broadcast_to(r, (n, k)).astype(np.float32).ravel()); hc.update_tag()
hm = bpy.data.materials.new('hair'); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear(); h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.model = 'CHIANG'; h.parametrization = 'MELANIN'; h.inputs['Melanin'].default_value = .78; h.inputs['Melanin Redness'].default_value = .55; h.inputs['Roughness'].default_value = .28; h.inputs['Radial Roughness'].default_value = .35; h.inputs['Random Color'].default_value = .35; o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(h.outputs[0], o_.inputs[0])
strands('hair', HP, .0085 * (1 - .65 * u[0, :, 0] ** 2)[None] * g.uniform(.7, 1.2, (NS, 1)), hm)
# пух на светрі
a = np.linalg.norm(np.cross(Vc[Tc[:, 1]] - Vc[Tc[:, 0]], Vc[Tc[:, 2]] - Vc[Tc[:, 0]]), axis=1); i = g.choice(len(Tc), 60000, p=a / a.sum()); r0 = Vc[Tc[i]].mean(1) + g.normal(0, .08, (60000, 3)); fn = -np.cross(Vc[Tc[i, 1]] - Vc[Tc[i, 0]], Vc[Tc[i, 2]] - Vc[Tc[i, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9); gc = np.stack(np.gradient(cl, H), -1); q = ((r0 - LO) / H).T; gn = np.stack([map_coordinates(gc[..., k], q, order=1, mode='nearest') for k in range(3)], -1); fn = gn / np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-6); v = np.linspace(0, 1, 5)[None, :, None]; tg = g.normal(0, 1, (60000, 3)); FP = r0[:, None] + (fn[:, None] * v * .35 + tg[:, None] * v ** 2 * .22) * g.gamma(2, .5, (60000, 1, 1)); fm = bl.mat('fuzz', (.10, .11, .15), .9); strands('fuzz', FP, .006, fm)
# теплі вогні далеко попереду, поза фокусом
for i in range(420): x, z, y = g.uniform(-95, 95), g.uniform(-75, 85), g.uniform(70, 190); c_ = ((1, .45, .10), (1, .70, .35), (1, .30, .06), (.55, .72, 1))[g.choice(4, p=(.36, .36, .2, .08))]; bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.05 * g.uniform(.5, 1.5), location=(x, y, z)); bpy.context.object.data.materials.append(O.emi('b', c_, g.uniform(3, 24)))
def area(loc, e, col_, sz): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col_; l.size = sz; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = loc; q.rotation_euler = (Vector((0, 0, -4)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); q.visible_camera = False
area((-34, 34, 24), 95000, (1, .56, .22), 16); area((36, 30, 14), 76000, (1, .63, .30), 14); area((4, 40, 44), 60000, (1, .72, .42), 18); area((-24, -52, 22), 2600, (1, .80, .62), 30); area((34, -44, 6), 1500, (.55, .70, 1), 30)
bl.bg(.030, .012, .005, 1.0); CZ = -3.6; bl.setcam((0, -92, CZ + 2), (0, 1, -.0217), (0, 0, 1), 31.0); cd = S.camera.data; cd.dof.use_dof = True; cd.dof.focus_distance = 88; cd.dof.aperture_fstop = .0145 * 1.0; S.camera.data.clip_end = 1e4
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = .0; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.color_depth = '8'; S.render.filepath = os.path.abspath('work/birthvideo/bust.png'); bpy.ops.render.render(write_still=True)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
p = Image.open('work/birthvideo/bust.png').convert('RGB').resize((1024, 1024), Image.LANCZOS); yy, xx = np.mgrid[:1024, :1024]; w_ = np.exp(-(((xx - 533) / 26) ** 2 + ((yy - 268) / 40) ** 2) ** 2); p = Image.fromarray((np.asarray(p) * (1 - .72 * w_[..., None])).astype(np.uint8)); f = ImageFont.truetype('fonts/Commissioner.ttf', 62); k = Image.new('L', p.size, 0); ImageDraw.Draw(k).text((512, 860), 'ваше фото', font=f, fill=255, anchor='mm'); p.paste((20, 9, 4), (0, 0), k.filter(ImageFilter.GaussianBlur(8))); p.paste((255, 238, 212), (0, 0), k); p.save('work/birthvideo/photo.png')

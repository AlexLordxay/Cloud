# Заглушка замість фото: гладкий 3D-бюст (манекен) проти теплих вогнів -> work/birthvideo/photo.png. На замовлення сюди йде фото людини.
import os, sys, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, orb as O
from mathutils import Matrix
bl.init(160, 100); S = bl.S; S.render.resolution_x = S.render.resolution_y = 1024; S.render.film_transparent = False; g = np.random.default_rng(5)
from skimage.measure import marching_cubes
n = 190; ax = [np.linspace(-2.6, 2.6, n), np.linspace(-1.6, 1.6, 120), np.linspace(-3.4, 1.5, n)]; X, Y, Z = np.meshgrid(*ax, indexing='ij'); ell = lambda c, r: (lambda q: (q - 1) * min(r))(np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2))
def cap(a, b, r0, r1): a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / (d @ d), 0, 1); return np.sqrt((X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2 + (Z - a[2] - t * d[2]) ** 2) - (r0 + (r1 - r0) * t)
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
F_ = su(ell((0, .05, .42), (.735, .90, .82)), ell((0, -.10, -.18), (.575, .66, .66)), .22); F_ = su(F_, ell((0, .12, .58), (.80, .95, .78)), .10)      # голова, щелепа, волосся
for sx in (-1, 1): F_ = su(F_, ell((sx * .745, .08, .10), (.085, .17, .235)), .05)
F_ = su(F_, cap((0, .10, -.55), (0, .16, -1.45), .46, .52), .16)
for sx in (-1, 1): F_ = su(F_, cap((0, .16, -1.55), (sx * 1.50, .14, -2.02), .50, .46), .30); F_ = su(F_, cap((sx * 1.52, .14, -2.05), (sx * 1.72, .10, -3.4), .47, .42), .12)
F_ = su(F_, ell((0, .12, -2.9), (1.62, .72, 1.35)), .25); V, T, _, _ = marching_cubes(F_, level=0, spacing=tuple(q[1] - q[0] for q in ax)); V = (V + np.array([q[0] for q in ax])) * .74 + np.array([0, 0, .62]); o = bl.mesh('bust', V, T[:, ::-1], None, True, None)
m = bl.mat('skin', (.10, .055, .035), .62); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (.4, .15, .06); b.inputs['Coat Weight'].default_value = .06; b.inputs['Coat Roughness'].default_value = .25; o.data.materials.append(m)
for i in range(520):      # теплі вогні далеко позаду, поза фокусом
    x, z, y = g.uniform(-9, 9), g.uniform(-7, 8), g.uniform(6, 17); c = ((1, .45, .10), (1, .70, .35), (1, .30, .06))[g.integers(3)]; bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.10 * g.uniform(.6, 1.5), location=(x, y, z)); bpy.context.object.data.materials.append(O.emi('b', c, g.uniform(3, 26)))
def area(loc, e, col, sz): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.color = col; l.size = sz; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = loc; from mathutils import Vector; q.rotation_euler = (Vector((0, 0, .3)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((-3.4, 2.6, 2.4), 640, (1, .55, .20), 1.6); area((3.4, 2.4, 1.6), 520, (1, .62, .28), 1.3); area((-2.4, -4.4, 1.9), 13, (1, .80, .62), 2.6); area((2.8, -4.0, .4), 7, (.55, .70, 1), 2.6)
bl.bg(.030, .012, .005, 1.0); bl.setcam((0, -7.2, .42), (0, 1, -.022), (0, 0, 1), 26.5); cd = S.camera.data; cd.dof.use_dof = True; cd.dof.focus_distance = 6.7; cd.dof.aperture_fstop = .22
S.view_settings.view_transform = 'Standard'; S.view_settings.look = 'None'; S.view_settings.exposure = .0; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.color_depth = '8'; S.render.filepath = os.path.abspath('work/birthvideo/bust.png'); bpy.ops.render.render(write_still=True)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
p = Image.open('work/birthvideo/bust.png').convert('RGB'); f = ImageFont.truetype('fonts/Commissioner.ttf', 62); k = Image.new('L', p.size, 0); ImageDraw.Draw(k).text((512, 860), 'ваше фото', font=f, fill=255, anchor='mm'); p.paste((20, 9, 4), (0, 0), k.filter(ImageFilter.GaussianBlur(8))); p.paste((255, 238, 212), (0, 0), k); p.save('work/birthvideo/photo.png')

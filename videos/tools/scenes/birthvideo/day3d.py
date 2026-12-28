# Денні кадри в Блендері (12:00, Сонце 19° над обрієм): python3 scenes/birthvideo/day3d.py house|city spp res% [win]  -> work/birthvideo/day_<...>.exr
import os, sys, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('..', 'newyear2027'), ('.',))]
import bpy, bl, rig as G, astronomy as A
from mathutils import Vector
CFG = G.CFG; T = A.Time.Make(*CFG['utc']); OB = A.Observer(CFG['lat'], CFG['lon'], 250); _e = A.Equator(A.Body.Sun, T, OB, True, True); SUN = A.Horizon(T, OB, _e.ra, _e.dec, A.Refraction.Normal)
def sundir(look): a, h = math.radians(SUN.azimuth - look), math.radians(SUN.altitude); return np.array([math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), math.sin(h)])
AZ = dict(house=232.0, city=176.0)      # куди дивиться камера (азимут)
def daylight(look, k=1.0, ks=1.0):
    d = sundir(look); w = bl.S.world; nt = w.node_tree; sk = nt.nodes.new('ShaderNodeTexSky'); bgn = nt.nodes['Background']
    try: sk.sky_type = 'MULTIPLE_SCATTERING'
    except Exception: pass
    sk.sun_disc = False; sk.sun_elevation = math.asin(d[2]); sk.sun_rotation = math.atan2(d[0], d[1]); nt.links.new(sk.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = .30 * k; bl.sun(tuple(d), 5.2 * ks, (1, .86, .68), .53)
OK = (47.2, 47.8, 48.4, 48.9, 49.4, 49.9, 50.4, 50.8, 51.1, 51.4)
def main():
    a = sys.argv; name, spp, res = a[1], int(a[2]), int(a[3]); win = 'win' in a; ol = 'ol' in a; bl.init(spp, res); S = bl.S; c = S.cycles; c.max_bounces = 8; c.diffuse_bounces = 4; c.denoising_quality = 'HIGH'; S.render.resolution_x, S.render.resolution_y = 1350, 2400
    if name == 'house':
        import maternity as MT; MT.build((G.HO, None), False, 'dolly' in a or 'dwin' in a); H = MT.H
        for o in list(S.collection.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        for m in bpy.data.materials:
            if m.name.startswith('lamp'): [setattr(n.inputs[1], 'default_value', .22 if not (win or ol) else .0) for n in m.node_tree.nodes if n.type == 'EMISSION']
        H['lit'].default_value = 0; [setattr(q, 'default_value', 0) for q in H['cur']]
        if win: H['lit'].default_value = 9; [setattr(q, 'default_value', 3) for q in H['cur']]; l = bpy.data.lights.new('wl', 'AREA'); l.energy = 420; l.color = (1, .62, .28); l.size = 1.3; q = bpy.data.objects.new('wl', l); S.collection.objects.link(q); q.location = (0, 29.5, 7.45); q.rotation_euler = Vector((0, -1, -.15)).to_track_quat('-Z', 'Y').to_euler(); q.visible_camera = False
        elif ol: bl.bg(0, 0, 0, 0); H['lit'].default_value = 0
        else: daylight(AZ['house'], .50, 1.0)
        q = G.HL + np.array([0, 0, -.6]) - G.HO; bl.setcam(tuple(G.HO), tuple(q), (0, 0, 1), 61.5)
    if 'dwin' in a:      # саме вікно з кімнатою — чесно для кожного кадру: day3d.py house spp 100 dwin t0 t1 [rev]
        import heroroom as HR; from bpy_extras.object_utils import world_to_camera_view as W2C; i = a.index('dwin'); d = 'work/birthvideo/exr/dwin'; os.makedirs(d, exist_ok=True); r = S.render; r.resolution_x, r.resolution_y = 1080, 1920; r.use_border = True; r.use_crop_to_border = False; c.max_bounces = 6; c.diffuse_bounces = 3; c.transparent_max_bounces = 16; c.denoising_quality = 'BALANCED'; l = bpy.data.lights.new('sp', 'AREA'); l.color = (1, .62, .28); l.size = 1.3; q = bpy.data.objects.new('sp', l); S.collection.objects.link(q); q.location = (0, 29.5, 7.45); q.rotation_euler = Vector((0, -1, -.15)).to_track_quat('-Z', 'Y').to_euler(); q.visible_camera = False; fr = range(round(float(a[i + 1]) * 30), round(float(a[i + 2]) * 30) + 1)
        fr = [f for f in fr if f % 2 == 0 or f in (fr[0], fr[-1])]      # кожен другий кадр; проміжні складає daycomp.window
        for f in (reversed(fr) if 'rev' in a else fr):
            o_ = f'{d}/f_{f:05d}'; t = f / 30
            if os.path.exists(o_ + '.exr'): continue
            HR.power(H, G.roomk(t) / .80); l.energy = 170 * G.roomk(t) / .80; o, lk, fv = G.dolly(t); bl.setcam(tuple(o), tuple(lk - o), (0, 0, 1), fv); bpy.context.view_layer.update(); q = [W2C(S, S.camera, Vector((x, 29.9, z))) for x in (-.74, .74) for z in (6.2, 8.7)]; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = min(v.x for v in q), max(v.x for v in q), min(v.y for v in q), max(v.y for v in q); S.cycles.seed = f; r.filepath = os.path.abspath(o_ + f'.part{os.getpid()}.exr'); bpy.ops.render.render(write_still=True); os.replace(o_ + f'.part{os.getpid()}.exr', o_ + '.exr')
        return
    if 'dolly' in a:      # під'їзд до вікна — ключові точки шляху (кольори + глибина), між ними dolly.py проєктує кадри: day3d.py house spp res% dolly day|room k…
        import heroroom as HR; kind = a[a.index('dolly') + 1]; ks = [int(q) for q in a[a.index('dolly') + 2:]]; d = 'work/birthvideo/exr/dkey'; os.makedirs(d, exist_ok=True); S.render.resolution_x, S.render.resolution_y = 1240, 2200; c.max_bounces = 6; c.diffuse_bounces = 3; c.transparent_max_bounces = 16; HR.power(H, 1.0 if kind == 'room' else 0.0)
        if kind == 'room': l = bpy.data.lights.new('sp', 'AREA'); l.energy = 170; l.color = (1, .62, .28); l.size = 1.3; q = bpy.data.objects.new('sp', l); S.collection.objects.link(q); q.location = (0, 29.5, 7.45); q.rotation_euler = Vector((0, -1, -.15)).to_track_quat('-Z', 'Y').to_euler(); q.visible_camera = False
        if kind == 'room': S.world.node_tree.links.clear(); bl.bg(0, 0, 0, 0); [bpy.data.objects.remove(o) for o in list(S.collection.objects) if o.type == 'LIGHT' and o.data.type == 'SUN']
        vl = bpy.context.view_layer; vl.use_pass_z = True; r = S.render; r.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(r.image_settings, 'media_type') else r.image_settings.file_format; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'; r.image_settings.exr_codec = 'ZIP'
        for k in ks: t = G.DKEYS[k]; o, lk, fv = G.dolly(t); bl.setcam(tuple(o), tuple(lk - o), (0, 0, 1), fv * 1.06); r.filepath = os.path.abspath(f'{d}/{kind}_{k}.exr'); bpy.ops.render.render(write_still=True)
        return
    if ol:      # світло самої кулі на фасаді й снігу — у ключових точках її шляху; між ними змішуємо (світло додається)
        l = bpy.data.lights.new('ob', 'POINT'); l.color = (1, .66, .32); l.shadow_soft_size = .9; q = bpy.data.objects.new('ob', l); S.collection.objects.link(q); q.visible_camera = False
        for t in OK: p, d, r0, g = G.house_orb(t); q.location = tuple(p); l.energy = 950 * r0 * r0; S.render.filepath = os.path.abspath(f'work/birthvideo/day_ol_{t:.1f}.exr'); bpy.ops.render.render(write_still=True)
        return
    if name == 'city':
        import city as CT; CT.build(); daylight(AZ['city'], .62, 1.0); bl.setcam(*CT.CAM)
    S.render.filepath = os.path.abspath(f'work/birthvideo/day_{name}{"_win" if win else ""}.exr'); bpy.ops.render.render(write_still=True)
if __name__ == '__main__': main()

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
        import maternity as MT; MT.build((G.HO, None), False); H = MT.H
        for o in list(S.collection.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        for m in bpy.data.materials:
            if m.name.startswith('lamp'): [setattr(n.inputs[1], 'default_value', .22 if not (win or ol) else .0) for n in m.node_tree.nodes if n.type == 'EMISSION']
        H['lit'].default_value = 0; [setattr(q, 'default_value', 0) for q in H['cur']]
        if win: H['lit'].default_value = 9; [setattr(q, 'default_value', 3) for q in H['cur']]; l = bpy.data.lights.new('wl', 'AREA'); l.energy = 420; l.color = (1, .62, .28); l.size = 1.3; q = bpy.data.objects.new('wl', l); S.collection.objects.link(q); q.location = (0, 29.5, 7.45); q.rotation_euler = Vector((0, -1, -.15)).to_track_quat('-Z', 'Y').to_euler(); q.visible_camera = False
        elif ol: bl.bg(0, 0, 0, 0); H['lit'].default_value = 0
        else: daylight(AZ['house'], .50, 1.0)
        q = G.HL + np.array([0, 0, -.6]) - G.HO; bl.setcam(tuple(G.HO), tuple(q), (0, 0, 1), 61.5)
    if ol:      # світло самої кулі на фасаді й снігу — у ключових точках її шляху; між ними змішуємо (світло додається)
        l = bpy.data.lights.new('ob', 'POINT'); l.color = (1, .66, .32); l.shadow_soft_size = .9; q = bpy.data.objects.new('ob', l); S.collection.objects.link(q); q.visible_camera = False
        for t in OK: p, d, r0, g = G.house_orb(t); q.location = tuple(p); l.energy = 950 * r0 * r0; S.render.filepath = os.path.abspath(f'work/birthvideo/day_ol_{t:.1f}.exr'); bpy.ops.render.render(write_still=True)
        return
    if name == 'city':
        import city as CT; CT.build(); daylight(AZ['city'], .62, 1.0); bl.setcam(*CT.CAM)
    S.render.filepath = os.path.abspath(f'work/birthvideo/day_{name}{"_win" if win else ""}.exr'); bpy.ops.render.render(write_still=True)
if __name__ == '__main__': main()

# «Колядка» — the doves under the water (for the comp): the same detailed dove as on the limb (dove.py), wings folded,
# diving head first, lit from the surface above and a little from the sand below; three views, transparent.
#   python3 scenes/koliadka/bl/dive_sprites.py   -> work/koliadka/bl/dove_sprite_<k>.png (512×512 RGBA)
import math, os, sys
import numpy as np
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'work', 'koliadka', 'bl'))
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
import dove as DV
from mathutils import Vector, Euler
o = DV.build('Diver'); DV.place(o, (0, 0, -.097), (0, 1, 0), 0.0)
DV.pose(o, head=(0, .25, 0), blink=0, tail=.05)
for p in bpy.data.objects:                                    # the feet tucked away
    pass
w = bpy.data.worlds.new('w'); SC.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.02, .07, .09, 1)
def light(name, kind, d, energy, col, angle=5):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = col; l.angle = math.radians(angle)
    ob = bpy.data.objects.new(name, l); SC.collection.objects.link(ob); ob.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
light('surface', 'SUN', (.2, .1, -1), 3.0, (.75, .95, 1.0), 12)
light('sand', 'SUN', (0, 0, 1), .5, (.55, .8, .7), 40)
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = .6
co = bpy.data.objects.new('C', cd); SC.collection.objects.link(co); SC.camera = co
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_denoising = True
SC.render.resolution_x = SC.render.resolution_y = 512; SC.render.film_transparent = True
SC.render.image_settings.color_mode = 'RGBA'; SC.view_settings.view_transform = 'AgX'
# the dove dives head first: its body pitched down; three views of it
views = [((-.25, .15, 1.0), -1.15), ((1.0, -.1, .2), -1.05), ((-1.0, -.35, .25), -.95)]
for k, (cam_dir, pitch) in enumerate(views):
    o.rotation_euler = (pitch, 0, 0)
    d = Vector(cam_dir).normalized(); co.location = d * 1.5
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = os.path.join(OUT, f'dove_sprite_{k}.png'); bpy.ops.render.render(write_still=True); print('sprite', k, flush=True)

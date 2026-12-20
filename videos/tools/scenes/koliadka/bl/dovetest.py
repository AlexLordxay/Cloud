# a quick look at one dove (dove.py) as in the close-up: key light from the front-left, the glow behind
#   python3 scenes/koliadka/bl/dovetest.py out.png [yaw pitch roll blink]
import math, os, sys
import numpy as np
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
import dove as DV
o = DV.build('Dove0'); DV.place(o, (0, 0, 0), (1, 0, 0), 0.0)
a = [float(x) for x in sys.argv[2:6]] if len(sys.argv) > 5 else [0, 0, 0, 0]
DV.pose(o, head=(a[0], a[1], a[2]), blink=a[3])
if os.environ.get('NOSUB') == '1':
    for ob in bpy.data.objects:
        for m in ob.modifiers:
            if m.type == 'SUBSURF': m.show_render = False
if os.environ.get('NOEYES') == '1':
    for ob in bpy.data.objects:
        if 'Eye' in ob.name or 'Ring' in ob.name: ob.hide_render = True
# a branch under the feet
bpy.ops.mesh.primitive_cylinder_add(radius=.05, depth=1.2, location=(0, 0, -.05), rotation=(0, math.pi / 2, 0))
br = bpy.context.active_object; m = bpy.data.materials.new('br'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.08, .07, .06, 1); br.data.materials.append(m)
w = bpy.data.worlds.new('w'); SC.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.01, .015, .025, 1)
def light(name, kind, loc, energy, size, col):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = col
    if kind == 'AREA': l.shape = 'DISK'; l.size = size
    ob = bpy.data.objects.new(name, l); SC.collection.objects.link(ob); ob.location = loc
    from mathutils import Vector
    ob.rotation_euler = (Vector((0, 0, .1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('key', 'AREA', (-.4, -1.2, .9), 60, 1.0, (.78, .86, 1.0))
light('rim', 'AREA', (.3, 2.0, .8), 400, 2.0, (1.0, .96, .88))
cd = bpy.data.cameras.new('c'); cd.lens = 85; co = bpy.data.objects.new('C', cd); SC.collection.objects.link(co); SC.camera = co
co.location = (.35, -1.7, .3)
from mathutils import Vector
co.rotation_euler = (Vector((0, 0, .1)) - Vector(co.location)).to_track_quat('-Z', 'Y').to_euler()
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.resolution_x = SC.render.resolution_y = 700; SC.view_settings.view_transform = 'AgX'
SC.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)

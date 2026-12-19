# «Колядка» in Blender/Cycles — «Дістаньмо собі дрібного піску»: under the sea. A seabed of rippled fine sand with a
# few stones, deep blue-green water as a volume, the light from above falling in shafts through a moving surface (a
# caustic mask over the water: cheap, and it gives both the shafts in the water and the dappling on the sand).
#   python3 scenes/koliadka/bl/under.py plate [spp] [pct]   -> work/koliadka/bl/plate_under.png
#   python3 scenes/koliadka/bl/under.py sprites             -> work/koliadka/bl/dove_sprite_<k>.png (diving doves, RGBA)
import math, os, sys, time
import numpy as np
import bpy, bmesh
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(TOOLS, 'work', 'koliadka', 'bl'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
MODE = sys.argv[1] if len(sys.argv) > 1 else 'plate'
SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 64
PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 100
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def newmat(name, vol=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return m, nt, N(nt, 'ShaderNodeOutputMaterial')
def track(o, target):
    from mathutils import Vector
    o.rotation_euler = (Vector(target) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()

def seabed():
    n, L = 700, 70.0
    x = np.linspace(-L / 2, L / 2, n); X, Y = np.meshgrid(x, x + 20)
    r = np.random.default_rng(3)
    # sand ripples (wave-formed, ~0.45 m apart, bending), low dunes, a few hollows
    wx = X + 1.2 * np.sin(Y * .31 + 1.3) + .7 * np.sin(Y * .73 + X * .2); wy = Y + 1.6 * np.sin(X * .23) + .8 * np.sin(X * .61 + Y * .17)
    rip = np.sin((wy * .92 + wx * .38) * 2 * math.pi / .5) * (.6 + .4 * np.sin(X * .13 + Y * .07))
    Z = .04 * np.sign(rip) * np.abs(rip) ** 1.6 + .35 * np.sin(X * .11 + 1) * np.sin(Y * .09) + .2 * np.sin(Y * .05 + X * .02)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing='ij'); q = (i * n + j).ravel()
    F = np.stack([q, q + 1, q + n + 1, q + n], 1)
    me = bpy.data.meshes.new('bed'); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('Seabed', me); SC.collection.objects.link(o)
    m, nt, out = newmat('Sand'); L_ = nt.links.new
    tc = N(nt, 'ShaderNodeTexCoord'); no = N(nt, 'ShaderNodeTexNoise', Scale=60.0, Detail=10.0); L_(tc.outputs['Object'], no.inputs['Vector'])
    no2 = N(nt, 'ShaderNodeTexNoise', Scale=1.5, Detail=4.0); L_(tc.outputs['Object'], no2.inputs['Vector'])
    ramp = N(nt, 'ShaderNodeValToRGB'); L_(no2.outputs['Fac'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (.36, .32, .24, 1); ramp.color_ramp.elements[1].color = (.6, .54, .42, 1)
    bump = N(nt, 'ShaderNodeBump', Strength=.25, Distance=.01); L_(no.outputs['Fac'], bump.inputs['Height'])
    bs = N(nt, 'ShaderNodeBsdfPrincipled', Roughness=.9); L_(ramp.outputs['Color'], bs.inputs['Base Color']); L_(bump.outputs['Normal'], bs.inputs['Normal'])
    L_(bs.outputs['BSDF'], out.inputs['Surface']); me.materials.append(m)
    # stones
    sm_, nt2, out2 = newmat('Stone'); b2 = N(nt2, 'ShaderNodeBsdfPrincipled', Roughness=.8); b2.inputs['Base Color'].default_value = (.08, .085, .08, 1)
    nt2.links.new(b2.outputs['BSDF'], out2.inputs['Surface'])
    for k in range(18):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(r.uniform(-20, 20), r.uniform(6, 40), -.1))
        s = bpy.context.active_object; s.scale = (r.uniform(.3, 1.4), r.uniform(.3, 1.2), r.uniform(.2, .6)); s.rotation_euler = (0, 0, r.uniform(0, 6))
        t = bpy.data.textures.new(f'st{k}', 'CLOUDS'); t.noise_scale = .4; d = s.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = .25
        bpy.ops.object.shade_smooth(); s.data.materials.append(sm_)

def water():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 20, 6)); o = bpy.context.active_object; o.name = 'Water'; o.scale = (120, 120, 12.6)
    m, nt, out = newmat('WaterVol'); pv = N(nt, 'ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (.35, .7, .85, 1); pv.inputs['Density'].default_value = .09; pv.inputs['Anisotropy'].default_value = .85
    pv.inputs['Absorption Color'].default_value = (.05, .3, .42, 1)
    nt.links.new(pv.outputs[0], out.inputs['Volume']); o.data.materials.append(m)
    # the caustic mask just under the surface: a sheet with soft holes, so the light comes down in moving shafts
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 20, 12.1)); c = bpy.context.active_object; c.name = 'Caustics'; c.scale = (120, 120, 1)
    m, nt, out = newmat('CausticMask'); L_ = nt.links.new
    geo = N(nt, 'ShaderNodeNewGeometry'); wn = N(nt, 'ShaderNodeTexNoise', Scale=.25, Detail=2.0)
    L_(geo.outputs['Position'], wn.inputs['Vector'])
    wv = N(nt, 'ShaderNodeVectorMath', operation='MULTIPLY_ADD'); L_(wn.outputs['Color'], wv.inputs[0]); wv.inputs[1].default_value = (.9, .9, .9); L_(geo.outputs['Position'], wv.inputs[2])
    vo = N(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', Scale=1.1); L_(wv.outputs[0], vo.inputs['Vector'])
    mr = N(nt, 'ShaderNodeMapRange', **{'From Min': .0, 'From Max': .06}); L_(vo.outputs['Distance'], mr.inputs['Value'])
    tr = N(nt, 'ShaderNodeBsdfTransparent'); blk = N(nt, 'ShaderNodeBsdfDiffuse'); blk.inputs['Color'].default_value = (0, 0, 0, 1)
    # the light gets through mostly along the voronoi edges (the bright caustic lines), little elsewhere
    k = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L_(mr.outputs['Result'], k.inputs[0]); k.inputs[1].default_value = .35; k.inputs[2].default_value = .5
    mx = N(nt, 'ShaderNodeMixShader'); L_(k.outputs[0], mx.inputs['Fac']); L_(tr.outputs[0], mx.inputs[1]); L_(blk.outputs[0], mx.inputs[2])
    L_(mx.outputs[0], out.inputs['Surface']); c.data.materials.append(m)
    c.visible_camera = False

def lights():
    w = bpy.data.worlds.new('w'); SC.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.004, .014, .022, 1); bg.inputs['Strength'].default_value = 1.0
    sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 16.0; sl.angle = math.radians(1.5); sl.color = (.9, .95, 1.0)
    so = bpy.data.objects.new('Sun', sl); SC.collection.objects.link(so); so.rotation_euler = (math.radians(28), math.radians(-14), 0)

def settings(w=1080, h=1920):
    SC.render.engine = 'CYCLES'; cy = SC.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.volume_step_rate = 2; cy.volume_bounces = 1; cy.max_bounces = 6
    cy.transparent_max_bounces = 8
    SC.render.resolution_x, SC.render.resolution_y = w, h; SC.render.resolution_percentage = PCT
    SC.view_settings.view_transform = 'AgX'

if MODE == 'plate':
    seabed(); water(); lights()
    cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(58); cd.clip_end = 400
    co = bpy.data.objects.new('Cam', cd); SC.collection.objects.link(co); SC.camera = co
    co.location = (0, 0, 5.5); track(co, (0, 24, 1.2))
    settings(); SC.render.filepath = os.path.join(OUT, 'sea_under.png')
    log('render plate'); bpy.ops.render.render(write_still=True); log('done')
else:
    import flight as FL, dove as DV
    DV._mat_plumage() if 'Plumage' not in bpy.data.materials else None
    w = bpy.data.worlds.new('w'); SC.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.05, .12, .16, 1)
    sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 4.0; so = bpy.data.objects.new('Sun', sl); SC.collection.objects.link(so); so.rotation_euler = (math.radians(15), 0, 0)
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = .7
    co = bpy.data.objects.new('Cam', cd); SC.collection.objects.link(co); SC.camera = co
    settings(512, 512); SC.render.film_transparent = True; SC.render.image_settings.color_mode = 'RGBA'; SC.render.resolution_percentage = 100
    d = FL.Flyer('Diver', 0)
    for k, (flap, sweep, fold, view) in enumerate(((.0, .2, 1.0, (0, -.3, 1.2)), (.15, .3, .85, (.6, -.2, 1.0)), (.0, .1, 1.0, (-.5, -.6, .9)))):
        d.pose(flap, sweep, fold); d.place((0, 0, 0), (0, .6, -1), 0)
        co.location = view; track(co, (0, 0, 0))
        SC.render.filepath = os.path.join(OUT, f'dove_sprite_{k}.png'); bpy.ops.render.render(write_still=True); log('sprite', k)

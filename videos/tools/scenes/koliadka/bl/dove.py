# «Колядка» — a white dove for Blender/Cycles: one smooth signed-distance shape (breast, body, rump, neck, head, beak,
# folded wings with their long primaries over the tail, the tail, legs and toes), meshed by marching cubes on a 2.5 mm
# grid, with plumage in the shading (scaled contour feathers on breast and back, rows of coverts and flight feathers on
# the wing, a soft sheen and a little light through the feathers), dark wet eyes, a pink beak with a pale cere, pink feet.
# Dove space: x right, y up, z forward (metres); placed into Blender (z up) by place().
import math, os
import numpy as np
import bpy
from skimage.measure import marching_cubes

def _ell(X, Y, Z, c, r):
    a, b, cc = (X - c[0]) / r[0], (Y - c[1]) / r[1], (Z - c[2]) / r[2]
    k0 = np.sqrt(a * a + b * b + cc * cc); k1 = np.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (cc / r[2]) ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def _cap(X, Y, Z, a, b, r):
    px, py, pz = X - a[0], Y - a[1], Z - a[2]; e = np.array(b) - np.array(a)
    h = np.clip((px * e[0] + py * e[1] + pz * e[2]) / (e @ e), 0, 1)
    return np.sqrt((px - e[0] * h) ** 2 + (py - e[1] * h) ** 2 + (pz - e[2] * h) ** 2) - r
def _smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25

PIVOT = np.array([0, .07, .094])                          # the neck joint (dove space): the head turns about it

def sdf_head(X, Y, Z):
    """the head with the upper neck and the beak (it moves on its own)"""
    d = _ell(X, Y, Z, (0, .1, .117), (.026, .028, .032))
    d = _smin(d, _cap(X, Y, Z, (0, .052, .085), (0, .09, .107), .0285), .02)
    d = _smin(d, _cap(X, Y, Z, (0, .096, .14), (0, .092, .162), .0055), .006)
    d = _smin(d, _ell(X, Y, Z, (0, .101, .141), (.0062, .0045, .006)), .004)         # the cere: a soft swelling over the beak's base
    return d

def sdf_body(X, Y, Z):
    return sdf(X, Y, Z, head=False)

def sdf(X, Y, Z, head=True):
    d = _ell(X, Y, Z, (0, 0, -.012), (.064, .07, .142))
    d = _smin(d, _ell(X, Y, Z, (0, -.004, .052), (.063, .066, .074)), .03)          # breast
    d = _smin(d, _ell(X, Y, Z, (0, .014, -.1), (.04, .038, .09)), .03)              # rump
    if head:
        d = _smin(d, _cap(X, Y, Z, (0, .03, .074), (0, .088, .106), .029), .026)    # neck
        d = _smin(d, _ell(X, Y, Z, (0, .1, .117), (.026, .028, .032)), .018)        # head
        d = _smin(d, _cap(X, Y, Z, (0, .096, .14), (0, .092, .162), .0055), .006)   # beak
    else:
        d = _smin(d, _cap(X, Y, Z, (0, .03, .074), (0, .074, .097), .0295), .026)   # the neck up to the joint
    for s in (-1, 1):
        d = _smin(d, _ell(X, Y, Z, (s * .046, .04, -.035), (.018, .046, .116)), .028)     # folded wing (a soft join, no crease)
        d = _smin(d, _ell(X, Y, Z, (s * .029, .041, -.165), (.015, .011, .075)), .018)    # primaries over the tail
        d = _smin(d, _cap(X, Y, Z, (s * .02, -.055, .018), (s * .021, -.094, .026), .0048), .006)   # leg
        for t in (-.45, 0, .45):
            d = _smin(d, _cap(X, Y, Z, (s * .021, -.095, .026), (s * .021 + math.sin(t) * .023, -.098, .026 + math.cos(t) * .023), .0031), .003)
        d = _smin(d, _cap(X, Y, Z, (s * .021, -.095, .026), (s * .02, -.098, .011), .0028), .003)           # the hind toe
    d = _smin(d, _ell(X, Y, Z, (0, .02, -.205), (.031, .0085, .088)), .02)              # tail
    return d

def _mat_plumage():
    m = bpy.data.materials.new('Plumage'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    N = lambda t, **k: _n(nt, t, **k); L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (.88, .88, .86, 1); bs.inputs['Roughness'].default_value = .7
    bs.inputs['Subsurface Weight'].default_value = .3; bs.inputs['Subsurface Radius'].default_value = (.012, .010, .008)
    bs.inputs['Sheen Weight'].default_value = .45; bs.inputs['Sheen Roughness'].default_value = .4
    tc = N('ShaderNodeTexCoord')
    # contour feathers: small overlapping rounded scales over breast, back and head
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (150, 110, 150); L(tc.outputs['Object'], mp.inputs['Vector'])
    vo = N('ShaderNodeTexVoronoi', feature='SMOOTH_F1'); vo.inputs['Randomness'].default_value = .8; L(mp.outputs['Vector'], vo.inputs['Vector'])
    # the wing: rows of coverts and long flight feathers, only on the folded wings (object |x| > 3.2 cm, above the belly)
    sepw = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sepw.inputs['Vector'])
    ax = N('ShaderNodeMath', operation='ABSOLUTE'); L(sepw.outputs['X'], ax.inputs[0])
    wmask = N('ShaderNodeMapRange'); wmask.inputs['From Min'].default_value = .03; wmask.inputs['From Max'].default_value = .042; L(ax.outputs[0], wmask.inputs['Value'])
    wmask2 = N('ShaderNodeMapRange'); wmask2.inputs['From Min'].default_value = .0; wmask2.inputs['From Max'].default_value = .025; L(sepw.outputs['Z'], wmask2.inputs['Value'])
    wm = N('ShaderNodeMath', operation='MULTIPLY'); L(wmask.outputs['Result'], wm.inputs[0]); L(wmask2.outputs['Result'], wm.inputs[1])
    wv = N('ShaderNodeTexWave', wave_type='BANDS'); wv.inputs['Scale'].default_value = 34; wv.inputs['Distortion'].default_value = 1.2
    wv.bands_direction = 'Y'; wv.wave_profile = 'SAW'; L(tc.outputs['Object'], wv.inputs['Vector'])
    wr = N('ShaderNodeMath', operation='MULTIPLY'); L(wv.outputs['Fac'], wr.inputs[0]); L(wm.outputs[0], wr.inputs[1])
    body = N('ShaderNodeMath', operation='MULTIPLY'); L(vo.outputs['Distance'], body.inputs[0]); body.inputs[1].default_value = .6
    fine = N('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 1400; fine.inputs['Detail'].default_value = 3; L(tc.outputs['Object'], fine.inputs['Vector'])
    mx = N('ShaderNodeMath', operation='ADD'); L(body.outputs[0], mx.inputs[0]); L(wr.outputs[0], mx.inputs[1])
    mx2 = N('ShaderNodeMath', operation='MULTIPLY_ADD'); L(fine.outputs['Fac'], mx2.inputs[0]); mx2.inputs[1].default_value = .25; L(mx.outputs[0], mx2.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = .16; bump.inputs['Distance'].default_value = .0012
    L(mx2.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], bs.inputs['Normal'])
    # greyer, slightly darker tips of tail and primaries
    sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs['Vector'])
    tip = N('ShaderNodeMapRange'); tip.inputs['From Min'].default_value = -.13; tip.inputs['From Max'].default_value = -.24
    L(sep.outputs['Y'], tip.inputs['Value'])          # object Y = the dove's backwards axis after place() (forward is +Y)
    col = N('ShaderNodeMix', data_type='RGBA'); L(tip.outputs['Result'], col.inputs['Factor'])
    col.inputs[6].default_value = (.86, .86, .84, 1); col.inputs[7].default_value = (.70, .71, .72, 1); L(col.outputs[2], bs.inputs['Base Color'])
    L(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def _n(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n

def _simple(name, col, rough, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = col; bs.inputs['Roughness'].default_value = rough
    if coat: bs.inputs['Coat Weight'].default_value = coat; bs.inputs['Coat Roughness'].default_value = .02
    return m

def _mesh_sdf(name, fn, box, h, offset=np.zeros(3)):
    (x0, x1), (y0, y1), (z0, z1) = box
    xs = np.arange(x0, x1 + h, h); ys = np.arange(y0, y1 + h, h); zs = np.arange(z0, z1 + h, h)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    v, f, _, _ = marching_cubes(fn(X, Y, Z), 0.0, spacing=(h, h, h), gradient_direction='ascent')
    v += np.array([xs[0], ys[0], zs[0]])
    # dove space (x right, y up, z forward) -> Blender (x right, y forward, z up), keeping the handedness: (-x, z, y)
    vb = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1) - offset
    me = bpy.data.meshes.new(name); me.from_pydata(vb.tolist(), [], f.tolist()); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me

PARTS = {}
def build(name='Dove', h=.0018):
    """the dove: the body (with its plumage, wings, tail) and the head on its own, turning about the neck joint;
    eyes with a lens and a ring of bare skin, which can blink"""
    plum = bpy.data.materials.get('Plumage') or _mat_plumage()
    beakm = bpy.data.materials.get('BeakFeet') or _simple('BeakFeet', (.55, .27, .27, 1), .45)
    cerem = bpy.data.materials.get('Cere') or _simple('Cere', (.85, .82, .8, 1), .6)
    me = _mesh_sdf(name, sdf_body, ((-.1, .1), (-.12, .13), (-.32, .14)), h)
    me.materials.append(plum); me.materials.append(beakm); me.materials.append(cerem)
    cen = np.zeros((len(me.polygons), 3)); me.polygons.foreach_get('center', cen.ravel())
    idx = np.zeros(len(cen), int); idx[cen[:, 2] < -.074] = 1                     # the feet
    me.polygons.foreach_set('material_index', idx)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    # (no subdivision modifier: in Cycles it cost ~4 GB a dove; the marching-cubes grid is fine enough instead)
    # the head, finer, about the neck joint
    pv = np.array([-PIVOT[0], PIVOT[2], PIVOT[1]])
    hm = _mesh_sdf(name + 'Head', sdf_head, ((-.04, .04), (.045, .135), (.06, .175)), .0011, offset=pv)
    hm.materials.append(plum); hm.materials.append(beakm); hm.materials.append(cerem)
    cen = np.zeros((len(hm.polygons), 3)); hm.polygons.foreach_get('center', cen.ravel()); cen += pv
    idx = np.zeros(len(cen), int)
    beak = (cen[:, 1] > .149) & (cen[:, 2] > .084) & (cen[:, 2] < .1)
    cere = (cen[:, 1] > .134) & (cen[:, 1] <= .149) & (cen[:, 2] > .095) & (cen[:, 2] < .109)
    idx[beak] = 1; idx[cere] = 2; hm.polygons.foreach_set('material_index', idx)
    ho = bpy.data.objects.new(name + 'Head', hm); bpy.context.scene.collection.objects.link(ho)
    ho.parent = o; ho.location = tuple(pv)
    # eyes: a dark iris under a clear wet lens, in a ring of pale bare skin
    em = bpy.data.materials.get('Eye') or _mat_eye()
    rm = bpy.data.materials.get('EyeRing') or _simple('EyeRing', (.62, .55, .52, 1), .5)
    eyes = []
    for sd in (-1, 1):
        c = np.array([-sd * .0232, .127, .104]) - pv
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0064, segments=24, ring_count=16, location=tuple(c))
        e = bpy.context.active_object; e.name = f'{name}Eye{sd}'; e.data.materials.append(em); bpy.ops.object.shade_smooth()
        e.parent = ho; e.location = tuple(c)
        e.rotation_euler = (0, 0, 0)
        bpy.ops.mesh.primitive_torus_add(major_radius=.0068, minor_radius=.0013, major_segments=28, minor_segments=8, location=tuple(c))
        r = bpy.context.active_object; r.name = f'{name}Ring{sd}'; r.data.materials.append(rm); bpy.ops.object.shade_smooth()
        r.rotation_euler = (0, math.pi / 2, 0); r.parent = ho; r.location = tuple(c + np.array([-sd * .0012, 0, 0]))
        eyes.append(e)
    PARTS[name] = dict(head=ho, eyes=eyes)
    plumage(o, seed=hash(name) % 1000)
    return o

def _mat_eye():
    """a dark brown iris, almost black, under a clear lens that shows the light"""
    m = bpy.data.materials.new('Eye'); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (.03, .014, .007, 1); bs.inputs['Roughness'].default_value = .35
    bs.inputs['Coat Weight'].default_value = 1.0; bs.inputs['Coat Roughness'].default_value = .01; bs.inputs['Coat IOR'].default_value = 1.4
    return m

def pose(o, head=(0.0, 0.0, 0.0), blink=0.0, tail=0.0, fluff=0.0):
    """head: (yaw, pitch, roll) radians about the neck joint; blink 0..1; tail lift (radians); fluff 0..1 (feathers up)"""
    P = PARTS[o.name]
    P['head'].rotation_euler = (head[1], head[2], head[0])
    for e in P['eyes']: e.scale = (1, 1, max(.04, 1 - blink))
    if 'tail' in P: P['tail'].rotation_euler = (tail, 0, 0)
    if 'feathers' in P: P['feathers'].scale = (1 + .05 * fluff,) * 3

def _uv(me, fn):
    uvl = me.uv_layers.new(name='UVMap')
    co = np.zeros((len(me.vertices), 3)); me.vertices.foreach_get('co', co.ravel())
    li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    uv = np.array([fn(co[i]) for i in li], np.float32); uvl.data.foreach_set('uv', uv.ravel())

def _mat_feather():
    """a feather card: white vane with fine barbs running out from the shaft at an angle, the shaft a fine ridge,
    light coming through it from behind"""
    m = bpy.data.materials.new('FeatherCard'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    N = lambda t, **k: _n(nt, t, **k); L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled')
    bs.inputs['Roughness'].default_value = .62; bs.inputs['Subsurface Weight'].default_value = .4
    bs.inputs['Subsurface Radius'].default_value = (.01, .009, .007); bs.inputs['Sheen Weight'].default_value = .6; bs.inputs['Sheen Roughness'].default_value = .35
    uv = N('ShaderNodeUVMap'); sep = N('ShaderNodeSeparateXYZ'); L(uv.outputs['UV'], sep.inputs['Vector'])
    du = N('ShaderNodeMath', operation='SUBTRACT'); L(sep.outputs['X'], du.inputs[0]); du.inputs[1].default_value = .5
    au = N('ShaderNodeMath', operation='ABSOLUTE'); L(du.outputs[0], au.inputs[0])
    # barbs: lines at ~40° to the shaft, mirrored on the two vanes
    bar = N('ShaderNodeMath', operation='MULTIPLY_ADD'); L(au.outputs[0], bar.inputs[0]); bar.inputs[1].default_value = 1.2; L(sep.outputs['Y'], bar.inputs[2])
    sc = N('ShaderNodeMath', operation='MULTIPLY'); L(bar.outputs[0], sc.inputs[0]); sc.inputs[1].default_value = 95.0
    sn = N('ShaderNodeMath', operation='SINE'); L(sc.outputs[0], sn.inputs[0])
    shaft = N('ShaderNodeMapRange'); shaft.inputs['From Min'].default_value = .035; shaft.inputs['From Max'].default_value = .0; L(au.outputs[0], shaft.inputs['Value'])
    hgt = N('ShaderNodeMath', operation='MULTIPLY_ADD'); L(sn.outputs[0], hgt.inputs[0]); hgt.inputs[1].default_value = .12; L(shaft.outputs['Result'], hgt.inputs[2])
    # the outer edge a little thinner (lighter where the light comes through)
    edge = N('ShaderNodeMapRange'); edge.inputs['From Min'].default_value = .3; edge.inputs['From Max'].default_value = .5; L(au.outputs[0], edge.inputs['Value'])
    col = N('ShaderNodeMix', data_type='RGBA'); L(edge.outputs['Result'], col.inputs['Factor']); col.inputs[6].default_value = (.86, .86, .84, 1); col.inputs[7].default_value = (.93, .93, .92, 1)
    L(col.outputs[2], bs.inputs['Base Color'])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = .35; bump.inputs['Distance'].default_value = .0006
    L(hgt.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], bs.inputs['Normal'])
    L(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def _feather_proto():
    """a small contour feather: a cupped, rounded blade, its base at the origin, pointing along +y"""
    import bmesh
    bm = bmesh.new(); n = 14
    base = bm.verts.new((0, 0, 0)); ring = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n                     # the rounded tip and the two sides
        x = .5 * math.sin(a); y = .35 + .65 * math.cos(a) ** .7 if abs(a) < math.pi / 2 else .35
        ring.append(bm.verts.new((x * .55, y, -.06 * (x * x) * 4)))
    left = bm.verts.new((-.27, .12, -.02)); right = bm.verts.new((.27, .12, -.02))
    pts = [left] + ring[::-1] + [right]
    for i in range(len(pts) - 1): bm.faces.new((base, pts[i + 1], pts[i]))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    me = bpy.data.meshes.new('feather'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    _uv(me, lambda c: (c[0] / .55 + .5, c[1]))
    o = bpy.data.objects.new('FeatherProto', me); bpy.context.scene.collection.objects.link(o)
    o.hide_render = True; o.hide_viewport = True
    return o

def _blade_proto():
    """a long flight feather: a narrow, slightly curved vane with a rounded tip"""
    import bmesh
    bm = bmesh.new(); vs = []
    for i in range(13):
        t = i / 12; w = .5 * (math.sin(math.pi * min(1, .1 + t * .95)) ** .45) * (.75 if t > .5 else 1)
        z = -.04 * t * t
        vs.append((bm.verts.new((-w * .14 - .01, t, z)), bm.verts.new((w * .1 + .01, t, z + .004))))
    for i in range(12): bm.faces.new((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0]))
    me = bpy.data.meshes.new('blade'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    _uv(me, lambda c: (c[0] / .3 + .5, c[1]))
    o = bpy.data.objects.new('BladeProto', me); bpy.context.scene.collection.objects.link(o)
    o.hide_render = True; o.hide_viewport = True
    return o

_PROTO = {}
def _instancer(name, pts, rots, scls, proto, parent, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', np.asarray(pts, np.float32).ravel())
    a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.asarray(rots, np.float32).ravel())
    b = me.attributes.new('scl', 'FLOAT_VECTOR', 'POINT'); b.data.foreach_set('vector', np.asarray(scls, np.float32).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    gm = o.modifiers.new('inst', 'NODES'); ng = bpy.data.node_groups.new(name + 'GN', 'GeometryNodeTree'); gm.node_group = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    ob = ng.nodes.new('GeometryNodeObjectInfo'); ob.inputs['Object'].default_value = proto
    na = ng.nodes.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'rot'
    ns = ng.nodes.new('GeometryNodeInputNamedAttribute'); ns.data_type = 'FLOAT_VECTOR'; ns.inputs['Name'].default_value = 'scl'
    e2r = ng.nodes.new('FunctionNodeEulerToRotation'); io = ng.nodes.new('GeometryNodeInstanceOnPoints')
    sm = ng.nodes.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = mat
    ng.links.new(gi.outputs[0], io.inputs['Points']); ng.links.new(ob.outputs['Geometry'], io.inputs['Instance'])
    ng.links.new(na.outputs['Attribute'], e2r.inputs[0]); ng.links.new(e2r.outputs[0], io.inputs['Rotation'])
    ng.links.new(ns.outputs['Attribute'], io.inputs['Scale']); ng.links.new(io.outputs['Instances'], sm.inputs['Geometry'])
    ng.links.new(sm.outputs['Geometry'], go.inputs[0])
    return o

def _frame_euler(Y, Zn):
    """Euler XYZ of the frame whose +y is Y and +z is (close to) Zn"""
    from mathutils import Matrix, Vector
    Y = Y / np.linalg.norm(Y); X = np.cross(Y, Zn); X /= np.linalg.norm(X) + 1e-9; Z = np.cross(X, Y)
    return tuple(Matrix([tuple(X), tuple(Y), tuple(Z)]).transposed().to_euler('XYZ'))

def plumage(o, seed=0):
    """cover the dove's body with overlapping contour feathers, the wings with coverts, and give it its flight feathers
    and tail as separate blades; all children of o, in o's space (forward +y, up +z)"""
    rng = np.random.default_rng(seed)
    if 'f' not in _PROTO: _PROTO['f'] = _feather_proto(); _PROTO['b'] = _blade_proto()
    me = o.data; V = np.zeros((len(me.vertices), 3)); me.vertices.foreach_get('co', V.ravel())
    F = np.array([p.vertices[:] for p in me.polygons]); A = V[F]
    area = .5 * np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1)
    def sdf_b(Pb):                                   # Blender space -> dove space for the SDF
        return sdf(-Pb[:, 0], Pb[:, 2], Pb[:, 1])
    def normal_b(Pb, e=.0008):
        g = np.stack([(sdf_b(Pb + d) - sdf_b(Pb - d)) / (2 * e) for d in (np.array([e, 0, 0]), np.array([0, e, 0]), np.array([0, 0, e]))], 1)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
    N = 6500
    fi = rng.choice(len(F), N, p=area / area.sum()); u = rng.random((N, 2)); m = u.sum(1) > 1; u[m] = 1 - u[m]
    Pp = A[fi, 0] + (A[fi, 1] - A[fi, 0]) * u[:, :1] + (A[fi, 2] - A[fi, 0]) * u[:, 1:]
    Nn = normal_b(Pp)
    x, y, z = -Pp[:, 0], Pp[:, 2], Pp[:, 1]                                   # dove coordinates
    neck = (z > .06) & (y > .015) & (y < .07)                                  # small feathers on the neck, over the joint
    keep = (y > -.07) & ((y < .062) | neck) & (~((z > .06) & (y > .015)) | neck) & ~((np.abs(x) > .028) & (np.abs(x) < .06) & (z > .015) & (y > .01) & ~neck)
    wing = (np.abs(x) > .033) & (y > .005) & (z < .08)
    pts, rots, scls = [], [], []
    back = np.array([0, -1., 0])
    for p, n, w in zip(Pp[keep], Nn[keep], wing[keep]):
        t = back - n * (back @ n)
        if np.linalg.norm(t) < .2: t = np.array([0, 0, -1.]) - n * n[2]
        t /= np.linalg.norm(t)
        L = rng.uniform(.032, .046) if w else rng.uniform(.026, .036) * (.55 if p[2] > .06 else 1)    # smaller up the neck
        lift = math.radians(rng.uniform(.2, 1.0) if w else rng.uniform(.3, 1.4))
        Y = t * math.cos(lift) + n * math.sin(lift)
        pts.append(p - t * L * .45 + n * .0009); rots.append(_frame_euler(Y, n)); scls.append((L * rng.uniform(.9, 1.15), L, L))
    fm = bpy.data.materials.get('FeatherCard') or _mat_feather()
    if os.environ.get('NOFEATHERS') != '1': PARTS.setdefault(o.name, {})['feathers'] = _instancer(o.name + 'Feathers', pts, rots, scls, _PROTO['f'], o, fm)
    # the folded wing's flight feathers: secondaries along its lower edge, tertials over the back; primaries (7 a side)
    # over the tail; the tail (12) on its own pivot so it can flick
    bp, br, bs = [], [], []
    def on_surface(sd, yd, zd):
        """the point on the dove's side (sd = ±1) at height yd, forward zd (dove space), and its normal (Blender)"""
        lo, hi = 0.0, .12
        for _ in range(30):
            mid = (lo + hi) / 2
            if sdf(np.array([sd * mid]), np.array([yd]), np.array([zd]))[0] < 0: lo = mid
            else: hi = mid
        Pb = np.array([[-sd * hi, zd, yd]]); return Pb[0], normal_b(Pb)[0]
    cp_, cr_, cs_ = [], [], []
    for s in (-1, 1):
        # the folded wing in rows, laid on its surface like shingles: median and greater coverts, then the secondaries
        for (yd, z0, z1, n_, L0, wd) in ((.050, .062, -.035, 8, .042, .028), (.034, .058, -.05, 8, .056, .03), (.017, .05, -.075, 7, .09, .031)):
            for i in range(n_):
                zd = z0 + (z1 - z0) * i / (n_ - 1)
                root, nn = on_surface(s, yd + rng.normal(0, .0015), zd)
                t = np.array([0, -1., -.22]); t = t - nn * (t @ nn); t /= np.linalg.norm(t)
                lift = math.radians(1.2); Y = t * math.cos(lift) + nn * math.sin(lift)
                if L0 < .08: cp_.append(root + nn * .0012 - t * L0 * .3); cr_.append(_frame_euler(Y, nn)); cs_.append((wd * 1.2, L0 * rng.uniform(.95, 1.05), L0))
                else: bp.append(root + nn * .0012 - t * .006); br.append(_frame_euler(Y, nn)); bs.append((wd, L0 * rng.uniform(.95, 1.05), .02))
        for i in range(3):
            root = np.array([-s * (.036 + i * .006), -.005 - i * .017, .066 - i * .004])
            Y = np.array([-s * .02, -1, -.16]); n = np.array([-s * .45, 0, .9])
            bp.append(root); br.append(_frame_euler(Y, n)); bs.append((.03, .075, .02))
    for s in (-1, 1):
        for i in range(7):
            root = np.array([-(s * (.05 - i * .0025)), -.025 - i * .014, .05 - i * .003])    # Blender coords (x mirrored)
            Y = np.array([s * .05 + i * s * .006, -1, -.12 - i * .01]); n = np.array([-s * .6, 0, .8])
            bp.append(root); br.append(_frame_euler(Y, n)); bs.append((.018, .13 - i * .008, .02))
    tp, tr, ts = [], [], []; troot = np.array([0, -.125, .022])
    for i in range(12):
        a = (i - 5.5) * .07
        root = np.array([math.sin(a) * .012, -.125, .022 + abs(i - 5.5) * .0006])
        Y = np.array([math.sin(a) * .55, -1, -.18]); tp.append(root - troot); tr.append(_frame_euler(Y, np.array([0, 0, 1.]))); ts.append((.03, .11 + .01 * math.cos(a * 4), .02))
    if os.environ.get('NOBLADES') != '1':
        _instancer(o.name + 'Blades', bp, br, bs, _PROTO['b'], o, fm)
        _instancer(o.name + 'Coverts', cp_, cr_, cs_, _PROTO['f'], o, fm)
        piv = bpy.data.objects.new(o.name + 'TailPivot', None); bpy.context.scene.collection.objects.link(piv); piv.parent = o; piv.location = tuple(troot)
        _instancer(o.name + 'Tail', tp, tr, ts, _PROTO['b'], piv, fm)
        PARTS[o.name]['tail'] = piv

def place(o, pos, forward, yaw=0.0, scale=1.0):
    """put the dove (built facing +y) at pos (its feet), facing along `forward` (projected flat) turned by yaw"""
    f = np.array(forward, float); f[2] = 0; f /= np.linalg.norm(f) + 1e-9
    a = math.atan2(-f[0], f[1]) + yaw
    o.location = (pos[0], pos[1], pos[2] + .097 * scale); o.rotation_euler = (0, 0, a); o.scale = (scale,) * 3

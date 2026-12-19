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

def sdf(X, Y, Z):
    d = _ell(X, Y, Z, (0, 0, -.012), (.064, .07, .142))
    d = _smin(d, _ell(X, Y, Z, (0, -.004, .052), (.063, .066, .074)), .03)          # breast
    d = _smin(d, _ell(X, Y, Z, (0, .014, -.1), (.04, .038, .09)), .03)              # rump
    d = _smin(d, _cap(X, Y, Z, (0, .03, .074), (0, .088, .106), .029), .026)        # neck
    d = _smin(d, _ell(X, Y, Z, (0, .1, .117), (.026, .028, .032)), .018)            # head
    d = _smin(d, _cap(X, Y, Z, (0, .096, .14), (0, .092, .162), .0055), .006)       # beak
    for s in (-1, 1):
        d = _smin(d, _ell(X, Y, Z, (s * .046, .04, -.035), (.018, .046, .116)), .028)     # folded wing (a soft join, no crease)
        d = _smin(d, _ell(X, Y, Z, (s * .029, .041, -.165), (.015, .011, .075)), .018)    # primaries over the tail
        d = _smin(d, _cap(X, Y, Z, (s * .02, -.055, .018), (s * .021, -.094, .026), .0048), .006)   # leg
        for t in (-.4, 0, .4):
            d = _smin(d, _cap(X, Y, Z, (s * .021, -.095, .026), (s * .021 + math.sin(t) * .022, -.097, .026 + math.cos(t) * .022), .0032), .003)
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

def build(name='Dove', h=.0025):
    xs = np.arange(-.1, .1 + h, h); ys = np.arange(-.12, .16 + h, h); zs = np.arange(-.32, .2 + h, h)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    D = sdf(X, Y, Z)
    v, f, nrm, _ = marching_cubes(D, 0.0, spacing=(h, h, h), gradient_direction='ascent')
    v += np.array([xs[0], ys[0], zs[0]])
    # dove space (x right, y up, z forward) -> Blender (x right, y forward, z up), keeping the handedness: (-x, z, y)
    vb = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(vb.tolist(), [], f.tolist()); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(_mat_plumage()); me.materials.append(_simple('BeakFeet', (.55, .27, .27, 1), .45)); me.materials.append(_simple('Cere', (.85, .82, .8, 1), .6))
    # material per face: beak, feet (and the cere at the base of the beak)
    cen = np.zeros((len(me.polygons), 3)); me.polygons.foreach_get('center', cen.ravel())
    idx = np.zeros(len(cen), int)
    beak = (cen[:, 1] > .147) & (cen[:, 2] > .084) & (cen[:, 2] < .105)
    cere = (cen[:, 1] > .139) & (cen[:, 1] <= .147) & (cen[:, 2] > .093) & (cen[:, 2] < .106)
    feet = cen[:, 2] < -.074
    idx[beak | feet] = 1; idx[cere] = 2
    me.polygons.foreach_set('material_index', idx)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    # eyes: dark, wet
    em = _simple('Eye', (.012, .008, .006, 1), .05, coat=1.0)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0058, segments=20, ring_count=12, location=(-s * .0228, .127, .104))
        e = bpy.context.active_object; e.data.materials.append(em); bpy.ops.object.shade_smooth(); e.parent = o
    plumage(o, seed=hash(name) % 1000)
    return o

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
    N = 9500
    fi = rng.choice(len(F), N, p=area / area.sum()); u = rng.random((N, 2)); m = u.sum(1) > 1; u[m] = 1 - u[m]
    Pp = A[fi, 0] + (A[fi, 1] - A[fi, 0]) * u[:, :1] + (A[fi, 2] - A[fi, 0]) * u[:, 1:]
    Nn = normal_b(Pp)
    x, y, z = -Pp[:, 0], Pp[:, 2], Pp[:, 1]                                   # dove coordinates
    keep = (y > -.07) & (y < .062) & ~((z > .06) & (y > .015)) & ~((np.abs(x) > .028) & (np.abs(x) < .06) & (z > .015) & (y > .01))   # head, neck, breast top and shoulders smooth                                             # head and neck stay smooth (their feathers are tiny)
    wing = (np.abs(x) > .033) & (y > .005) & (z < .08)
    pts, rots, scls = [], [], []
    back = np.array([0, -1., 0])
    for p, n, w in zip(Pp[keep], Nn[keep], wing[keep]):
        t = back - n * (back @ n)
        if np.linalg.norm(t) < .2: t = np.array([0, 0, -1.]) - n * n[2]
        t /= np.linalg.norm(t)
        L = rng.uniform(.026, .04) if w else rng.uniform(.02, .03) * (.7 if p[2] > .085 else 1)      # small on the head
        lift = math.radians(rng.uniform(.5, 3) if w else rng.uniform(1.5, 5))
        Y = t * math.cos(lift) + n * math.sin(lift)
        pts.append(p - t * L * .45 + n * .0009); rots.append(_frame_euler(Y, n)); scls.append((L * rng.uniform(.9, 1.15), L, L))
    _instancer(o.name + 'Feathers', pts, rots, scls, _PROTO['f'], o, o.data.materials[0])
    # primaries (7 a side) over the tail, and the tail (12)
    bp, br, bs = [], [], []
    for s in (-1, 1):
        for i in range(7):
            root = np.array([-(s * (.05 - i * .0025)), -.025 - i * .014, .05 - i * .003])    # Blender coords (x mirrored)
            Y = np.array([s * .05 + i * s * .006, -1, -.12 - i * .01]); n = np.array([-s * .6, 0, .8])
            bp.append(root); br.append(_frame_euler(Y, n)); bs.append((.018, .13 - i * .008, .02))
    for i in range(12):
        a = (i - 5.5) * .07
        root = np.array([math.sin(a) * .012, -.125, .022 + abs(i - 5.5) * .0006])
        Y = np.array([math.sin(a) * .55, -1, -.18]); bp.append(root); br.append(_frame_euler(Y, np.array([0, 0, 1.]))); bs.append((.03, .11 + .01 * math.cos(a * 4), .02))
    if os.environ.get('NOBLADES') != '1': _instancer(o.name + 'Blades', bp, br, bs, _PROTO['b'], o, o.data.materials[0])

def place(o, pos, forward, yaw=0.0, scale=1.0):
    """put the dove (built facing +y) at pos (its feet), facing along `forward` (projected flat) turned by yaw"""
    f = np.array(forward, float); f[2] = 0; f /= np.linalg.norm(f) + 1e-9
    a = math.atan2(-f[0], f[1]) + yaw
    o.location = (pos[0], pos[1], pos[2] + .097 * scale); o.rotation_euler = (0, 0, a); o.scale = (scale,) * 3

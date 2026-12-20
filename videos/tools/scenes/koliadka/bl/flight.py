# «Колядка» — a white dove in flight for Blender/Cycles: the body (as dove.py, without the folded wings; the tail
# fanned, the feet tucked), and two-part wings (arm and hand) that flap — each a cambered planform under rows of
# coverts, with twelve secondaries and ten primaries as separate feathers. Dove space as dove.py: built facing +y.
#   import flight; d = flight.Flyer('F0'); d.pose(t=..., flap=..., sweep=..., fold=...); d.place(pos, vel, bank)
import math
import numpy as np
import bpy
import dove as DV
from skimage.measure import marching_cubes

def body_sdf(X, Y, Z):
    E, C, S = DV._ell, DV._cap, DV._smin
    d = E(X, Y, Z, (0, 0, -.012), (.06, .066, .142))
    d = S(d, E(X, Y, Z, (0, -.004, .052), (.06, .063, .074)), .03)
    d = S(d, E(X, Y, Z, (0, .012, -.1), (.038, .034, .09)), .03)
    d = S(d, C(X, Y, Z, (0, .03, .074), (0, .07, .118), .028), .026)                 # the neck, stretched forward
    d = S(d, E(X, Y, Z, (0, .083, .128), (.026, .027, .032)), .018)
    d = S(d, C(X, Y, Z, (0, .079, .151), (0, .075, .173), .0055), .006)
    for s in (-1, 1):                                                                 # shoulders (the wings join here)
        d = S(d, E(X, Y, Z, (s * .05, .035, .03), (.022, .028, .045)), .02)
    d = S(d, E(X, Y, Z, (0, .01, -.215), (.05, .007, .085)), .02)                    # the tail, fanned
    return d

def build_body(name, h=.0019):
    xs = np.arange(-.1, .1 + h, h); ys = np.arange(-.1, .14 + h, h); zs = np.arange(-.33, .21 + h, h)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    v, f, _, _ = marching_cubes(body_sdf(X, Y, Z), 0.0, spacing=(h, h, h), gradient_direction='ascent')
    v += np.array([xs[0], ys[0], zs[0]]); vb = np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(vb.tolist(), [], f.tolist()); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    plum = bpy.data.materials.get('Plumage') or DV._mat_plumage()
    beakm = bpy.data.materials.get('BeakFeet') or DV._simple('BeakFeet', (.55, .27, .27, 1), .45)
    me.materials.append(plum); me.materials.append(beakm)
    cen = np.zeros((len(me.polygons), 3)); me.polygons.foreach_get('center', cen.ravel())
    idx = ((cen[:, 1] > .158) & (cen[:, 2] > .066) & (cen[:, 2] < .086)).astype(int)
    me.polygons.foreach_set('material_index', idx)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    # (no subdivision modifier: in Cycles it cost ~4 GB a bird; the finer grid instead)
    em = bpy.data.materials.get('Eye') or DV._simple('Eye', (.012, .008, .006, 1), .05, coat=1.0)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0056, segments=18, ring_count=10, location=(-s * .0228, .138, .089))
        e = bpy.context.active_object; e.data.materials.append(em); bpy.ops.object.shade_smooth(); e.parent = o
    return o

def wing_part(name, outline, side, camber=.008):
    """a thin cambered planform; outline in right-wing coordinates (x outwards along the span, y forward, z up);
    side = +1 the right wing (Blender +x), -1 the left (mirrored)"""
    import bmesh
    bm = bmesh.new(); c = np.mean(outline, 0)
    cv = bm.verts.new((side * c[0], c[1], camber))
    vs = [bm.verts.new((side * x, y, camber * max(0, 1 - ((y - c[1]) / .07) ** 2))) for x, y in outline]
    for i in range(len(vs)):
        tri = (cv, vs[i], vs[(i + 1) % len(vs)]) if side > 0 else (cv, vs[(i + 1) % len(vs)], vs[i])
        bm.faces.new(tri)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(bpy.data.materials['Plumage'])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

class Flyer:
    """one dove in flight: body + right/left arm + hand, with feathers; pose() and place() each frame"""
    def __init__(self, name, seed=0):
        self.body = build_body(name); self.body.rotation_mode = 'XYZ'
        r = np.random.default_rng(seed)
        if 'b' not in DV._PROTO: DV._PROTO['f'] = DV._feather_proto(); DV._PROTO['b'] = DV._blade_proto()
        PL = bpy.data.materials['Plumage']; self.parts = {}
        for s in (1, -1):
            arm = wing_part(f'{name}Arm{s}', [(0, .03), (.06, .045), (.13, .04), (.13, -.03), (.07, -.06), (0, -.05)], s)
            hand = wing_part(f'{name}Hand{s}', [(0, .04), (.07, .02), (.15, -.015), (.16, -.04), (.08, -.05), (0, -.03)], s, camber=.005)
            m = lambda v: np.array([s * v[0], v[1], v[2]])
            bp, br, bs_ = [], [], []
            for i in range(12):                                   # secondaries along the arm's trailing edge
                bp.append(m((.005 + i * .0105, -.035, 0))); br.append(DV._frame_euler(m((.08 * i / 11, -1, -.02)), np.array([0, 0, 1.]))); bs_.append((.15, .09 + .01 * math.sin(i * .5), .02))
            DV._instancer(f'{name}Sec{s}', bp, br, bs_, DV._PROTO['b'], arm, PL)
            bp, br, bs_ = [], [], []
            for i in range(10):                                   # primaries: a closed fan, back and out, the outer ones longest
                a = .55 + i * .075
                bp.append(m((.015 + i * .0135, -.012 + i * .002, .002 + i * .0003))); br.append(DV._frame_euler(m((math.sin(a), -math.cos(a), 0)), np.array([0, 0, 1.]))); bs_.append((.21, .12 + .007 * i, .02))
            DV._instancer(f'{name}Pri{s}', bp, br, bs_, DV._PROTO['b'], hand, PL)
            cp, cr, cs = [], [], []
            for k in range(170):                                  # coverts over the arm and the wrist
                x, y = r.uniform(0, .15), r.uniform(-.04, .04)
                cp.append(m((x, y, .009))); cr.append(DV._frame_euler(m((.05, -1, -.05)), np.array([0, 0, 1.]))); L = r.uniform(.022, .036); cs.append((L * .9, L, L))
            DV._instancer(f'{name}Cov{s}', cp, cr, cs, DV._PROTO['f'], arm, PL)
            cp, cr, cs = [], [], []
            for k in range(90):                                   # coverts over the hand
                x, y = r.uniform(0, .1), r.uniform(-.03, .03)
                cp.append(m((x, y, .007))); cr.append(DV._frame_euler(m((.35, -1, -.05)), np.array([0, 0, 1.]))); L = r.uniform(.025, .04); cs.append((L * .9, L, L))
            DV._instancer(f'{name}HCov{s}', cp, cr, cs, DV._PROTO['f'], hand, PL)
            arm.parent = self.body; hand.parent = arm
            arm.location = (s * .052, .03, .045); hand.location = (s * .13, 0, 0)
            arm.rotation_mode = hand.rotation_mode = 'XYZ'
            self.parts[s] = (arm, hand)
        tp, tr, ts = [], [], []
        for i in range(12):                                       # the tail: twelve feathers, fanned
            a = (i - 5.5) * .075
            tp.append((math.sin(a) * .012, -.14, .012)); tr.append(DV._frame_euler(np.array([math.sin(a), -math.cos(a), -.05]), np.array([0, 0, 1.]))); ts.append((.24, .125, .02))
        DV._instancer(f'{name}Tail', tp, tr, ts, DV._PROTO['b'], self.body, PL)

    def pose(self, flap=0.0, sweep=0.0, fold=0.0):
        """flap: wingtips up (+) / down (−) at the shoulder (radians); sweep: swept back (radians); fold 0..1: tucked
        along the body for the dive"""
        for s, (arm, hand) in self.parts.items():
            up = flap * (1 - fold) + .04 * fold
            back = sweep + 1.15 * fold
            arm.rotation_euler = (0, -s * up, -s * back)
            hand.rotation_euler = (0, s * .35 * flap * (1 - fold), -s * 2.2 * fold)

    def place(self, pos, vel, bank=0.0, scale=1.0):
        v = np.asarray(vel, float); sp = np.linalg.norm(v) + 1e-9
        yaw = math.atan2(-v[0], v[1]); pitch = math.asin(max(-1, min(1, v[2] / sp)))
        self.body.rotation_mode = 'YXZ'          # yaw, then pitch about the bird's own wing axis, then its roll (ZXY tipped the nose up when flying at us)
        self.body.location = tuple(pos); self.body.rotation_euler = (pitch, bank, yaw); self.body.scale = (scale,) * 3

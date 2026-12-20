# «Колядка» in Blender/Cycles — «Лиш синє море, зелений явір, на тім яворі три голубоньки».
# A great old sycamore (явір, Acer pseudoplatanus) grown by space colonisation (its limbs seek the light of an envelope
# of attractor points, as real crowns fill their space), radii by the pipe model, bark with plates and moss; ~200k
# five-lobed leaves instanced by geometry nodes, lit through; a rock in an Ocean-modifier sea; a volume of mist lit from
# behind the tree (the light before the Sun), so beams fall through the crown. Blender: z up, the camera looks along +y.
#   python3 scenes/koliadka/bl/sea.py wide|doves [samples] [percent]   -> work/koliadka/bl/sea_<shot>.png
import math, os, sys, time
import numpy as np
from scipy.spatial import cKDTree
import bpy

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(TOOLS, 'work', 'koliadka', 'bl'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
SHOT = sys.argv[1] if len(sys.argv) > 1 else 'wide'
SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 128
PCT = int(sys.argv[3]) if len(sys.argv) > 3 else 100
R = np.random.default_rng(3)
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene

def node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs and not isinstance(v, bpy.types.NodeSocket): n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def link(nt, a, b): nt.links.new(a, b)
def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = node(nt, 'ShaderNodeOutputMaterial'); return m, nt, out
def add_obj(name, data):
    o = bpy.data.objects.new(name, data); SC.collection.objects.link(o); return o

# ======================================================================== the tree: space colonisation
LIMBSET = set()
def sm_(a, b, x): x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
def grow_tree():
    # the crown's envelope: a broad dome, smooth with a gentle unevenness; its underside an upturned bowl, lowest at the
    # rim where the lower limbs reach out and droop — no flat cuts anywhere
    n = 17000
    u = R.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True)
    rr = R.random(n) ** .35
    C, RAD = np.array([0.3, 0.2, 11.4]), np.array([12.2, 11.6, 7.2])
    A = C + u * RAD * rr[:, None]
    # a soft, low-frequency unevenness of the surface (a few broad bulges)
    th = np.arctan2(A[:, 1] - C[1], A[:, 0] - C[0]); ph = (A[:, 2] - C[2]) / RAD[2]
    bul = .06 * np.sin(2 * th + .7) + .05 * np.sin(3 * th - 1.1 + 1.5 * ph) + .04 * np.cos(th + 2 * ph)
    A = C + (A - C) * (1 + bul)[:, None]
    rho = np.hypot(A[:, 0] - C[0], A[:, 1] - C[1]) / 12.0
    floor = 7.6 - 3.4 * np.clip(rho, 0, 1.2) ** 2 + .5 * np.sin(th * 3 + 1)            # the underside: high in the middle, low at the rim
    A = A[A[:, 2] > floor]
    # the trunk, leaning a little
    nodes = [np.array([0., 0., 1.6])]; parent = [-1]
    for i in range(1, 13):
        nodes.append(nodes[-1] + np.array([.035, .02, .4])); parent.append(i - 1)
    # the scaffold: the trunk forks into five great limbs, curving out and up (what the crown then grows from)
    top = len(nodes) - 1
    for k in range(5):
        ang = k / 5 * 2 * math.pi + R.uniform(-.3, .3) + .5
        out = np.array([math.cos(ang), math.sin(ang), 0.]); p = nodes[top].copy(); last = top
        L = R.uniform(4.0, 5.5)
        for j in range(int(L / .35)):
            f = j / (L / .35)
            d = out * (.85 - .3 * f) + np.array([0, 0, .55 + .45 * f]); d += R.normal(0, .12, 3); d /= np.linalg.norm(d)
            p = p + d * .35; nodes.append(p.copy()); parent.append(last); last = len(nodes) - 1
    # the doves' limb: it leaves the trunk with the others, rises through the crown, and comes out of the leaves just at
    # the crown's rim, 9 m up — where the three doves sit near its end (towards the left and a little towards us)
    LIMB0 = len(nodes); last = 10; base_p = nodes[10].copy()
    dh = np.array([-.86, -.44, 0.]); dh /= np.linalg.norm(dh); side = np.array([-dh[1], dh[0], 0.])
    global LIMB, BARE, LIMB_R
    LIMB_R = []
    rr = 0.0
    while rr < 12.7:
        rr += .34
        z = base_p[2] + 3.7 * (1 - (1 - min(rr, 8.5) / 8.5) ** 2) - .3 * sm_(10.8, 12.7, rr)   # rising from the trunk at once (no kink); the same from 8.5 m on
        p = base_p + dh * rr + side * .5 * math.sin(rr * .35) + np.array([0, 0, z - base_p[2]]) + R.normal(0, .02, 3)
        nodes.append(p); parent.append(last); last = len(nodes) - 1; LIMB_R.append(rr)
    LIMB = list(range(LIMB0, len(nodes)))
    LIMBSET.update(LIMB)
    BARE = set(k for k, r_ in zip(LIMB, LIMB_R) if 10.6 < r_)          # nothing sprouts where the doves sit
    D, DI, DK = .3, 2.6, .55
    alive = np.ones(len(A), bool)
    for it in range(220):
        P = np.array(nodes); tree = cKDTree(P)
        idx = np.where(alive)[0]
        if len(idx) == 0: break
        d, j = tree.query(A[idx], distance_upper_bound=DI)
        ok = np.isfinite(d)
        if not ok.any(): break
        acc = {}
        for a, nn in zip(idx[ok], j[ok]):
            v = A[a] - P[nn]; v /= np.linalg.norm(v)
            acc.setdefault(nn, []).append(v)
        grown = 0
        for nn, vs in acc.items():
            if nn in BARE: continue
            v = np.sum(vs, 0); v /= np.linalg.norm(v) + 1e-9
            v = v + np.array([0, 0, .06]) + R.normal(0, .16, 3); v /= np.linalg.norm(v)
            q = P[nn] + v * D
            nodes.append(q); parent.append(nn); grown += 1
        P = np.array(nodes); kill = cKDTree(P).query_ball_point(A[idx], DK)
        for a, k in zip(idx, kill):
            if k: alive[a] = False
        if grown == 0: break
    P = np.array(nodes); par = np.array(parent)
    # the pipe model: radius² of a node = sum over its children
    kids = [[] for _ in range(len(P))]
    for i, p in enumerate(par):
        if p >= 0: kids[p].append(i)
    rad = np.zeros(len(P)); TIP = .019
    for i in range(len(P) - 1, -1, -1):
        rad[i] = TIP if not kids[i] else sum(rad[k] ** 2.3 for k in kids[i]) ** (1 / 2.3)
    rad[:13] = np.maximum(rad[:13], np.linspace(1.05, .78, 13))
    for j, k in enumerate(LIMB): rad[k] = max(rad[k], .2 + (.06 - .2) * (j / (len(LIMB) - 1)) ** .8)    # the doves' limb stays a limb
    log('tree nodes', len(P), 'tips', sum(1 for k in kids if not k), 'trunk r', round(rad[0], 2))
    return P, par, kids, rad

def tree_objects(P, par, kids, rad, block=None):
    # chains: from each start follow the thickest child; the others start new chains (sharing the fork point)
    cu = bpy.data.curves.new('treecurve', 'CURVE'); cu.dimensions = '3D'
    cu.bevel_mode = 'ROUND'; cu.bevel_depth = 1.0; cu.bevel_resolution = 3; cu.resolution_u = 3; cu.use_fill_caps = True
    starts = [0]; chains = 0
    while starts:
        s = starts.pop(); chain = [s] if par[s] < 0 else [par[s], s]
        cur = s
        while kids[cur]:
            ks = sorted(kids[cur], key=lambda k: -rad[k])
            starts.extend(ks[1:]); cur = ks[0]; chain.append(cur)
        if len(chain) < 2: continue
        if block is not None and not any(k in LIMBSET for k in chain) and any(block(P[k]) for k in chain): continue
        sp = cu.splines.new('NURBS'); sp.points.add(len(chain) - 1)
        for i, nd in enumerate(chain):
            p = P[nd]; sp.points[i].co = (p[0], p[1], p[2], 1)
            r = rad[nd] if i > 0 or par[s] < 0 else rad[chain[1]] * 1.05
            sp.points[i].radius = r
        sp.order_u = 3 if len(chain) > 2 else 2; sp.use_endpoint_u = True
        chains += 1
    log('chains', chains)
    o = add_obj('Tree', cu)
    trunk(P, rad)
    foot = roots()
    return o, foot

def roots():
    """where the trunk meets the rock: a flared foot with buttresses, and the roots — thick ones snaking over the stone,
    splitting, some going down the ledges towards the water (curves following the rock's surface)"""
    rr = np.random.default_rng(77)
    nR = 9; ang = np.sort((np.arange(nR) / nR * 2 * math.pi + rr.normal(0, .22, nR)) % (2 * math.pi))
    # the foot: rings round the trunk, pushed out into lobes over the roots
    NZ, NT = 30, 96; z0 = float(rock_field(np.array(0.), np.array(0.))) - .5
    th = np.linspace(0, 2 * math.pi, NT, endpoint=False); verts = []
    for iz in range(NZ):
        z = z0 + iz / (NZ - 1) * 1.9; e = math.exp(-(z - z0) / .5)
        tr = 1.05 - .27 * (z - 1.6) / 4.8 - .1                      # just inside the trunk at the top, so no seam shows
        lobe = np.zeros(NT)
        for a in ang:
            dth = (th - a + math.pi) % (2 * math.pi) - math.pi; lobe += np.exp(-(dth / .2) ** 2)
        rad_ = tr + (.95 * (.35 + lobe) + .1) * e + .03 * np.sin(th * 13 + iz * .7) * (.3 + e)
        xs_, ys_ = np.cos(th) * rad_, np.sin(th) * rad_
        zz = np.full(NT, z)
        if iz < 4:                                                   # the lowest rings sink into the stone wherever it falls away
            hz = rock_field(xs_, ys_); zz = np.minimum(zz, hz - .3 + .12 * iz)
        for k in range(NT): verts.append((xs_[k], ys_[k], zz[k]))
    faces = [(iz * NT + k, iz * NT + (k + 1) % NT, (iz + 1) * NT + (k + 1) % NT, (iz + 1) * NT + k) for iz in range(NZ - 1) for k in range(NT)]
    me = bpy.data.meshes.new('foot'); me.from_pydata(verts, [], faces)
    for pl in me.polygons: pl.use_smooth = True
    foot = add_obj('TreeFoot', me)
    # the roots: walk out from each lobe over the surface
    cu = bpy.data.curves.new('roots', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 3
    cu.resolution_u = 3; cu.use_fill_caps = True
    def walk(x, y, a, r0, L, depth):
        pts = []; s_ = 0.0; da = 0.0
        if depth == 0:                                             # a big root grows out of the foot itself, no open end
            ux, uy = math.cos(a), math.sin(a); h0 = float(rock_field(np.array(0.), np.array(0.)))
            for f_, dz, kr in ((.35, 1.1, 1.5), (.62, .7, 1.35), (.9, .35, 1.15)):
                hz0 = float(rock_field(np.array(ux * f_ * 1.15), np.array(uy * f_ * 1.15)))
                pts.append((x * f_, y * f_, max(hz0, h0 - .2) + dz * r0 * 1.6, r0 * kr))
        while s_ < L:
            u = s_ / L; rad_ = r0 * (1 - u) ** 1.25 + .025
            hz = float(rock_field(np.array(x), np.array(y)))
            if hz < .18: break                                     # at the water
            pts.append((x, y, hz + rad_ * .35, rad_))
            da = da * .8 + rr.normal(0, .16); a += da * .5
            st = .14; x += math.cos(a) * st; y += math.sin(a) * st; s_ += st
            if depth < 2 and rr.random() < .045 and u > .12 and u < .7:
                walk(x, y, a + rr.choice([-1, 1]) * rr.uniform(.5, 1.0), rad_ * .6, (L - s_) * rr.uniform(.5, .9), depth + 1)
        if len(pts) > 2:
            sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
            for p_, (px, py, pz, pr) in zip(sp.points, pts): p_.co = (px, py, pz, 1.0); p_.radius = pr
    for a in ang:
        r0 = rr.uniform(.26, .42)
        walk(math.cos(a) * 1.15, math.sin(a) * 1.15, a + rr.normal(0, .15), r0, rr.uniform(3.0, 7.5), 0)
    for _ in range(10):                                            # thin roots between the big ones
        a = rr.uniform(0, 2 * math.pi); walk(math.cos(a) * 1.25, math.sin(a) * 1.25, a, rr.uniform(.06, .12), rr.uniform(1.5, 3.5), 2)
    ro = add_obj('Roots', cu)
    log('roots', len(cu.splines), 'curves')
    return foot

def trunk(P, rad):
    """the trunk as a mesh over the curve's plain tube: an uneven, fluted bole with lumps and a burl, a little twist,
    swelling where the limbs fork off; deep, furrowed bark with lichen and moss low down"""
    rr = np.random.default_rng(91)
    C = np.array([P[i] for i in range(13)]); R0 = np.array([rad[i] for i in range(13)])
    seg = np.cumsum([0] + [np.linalg.norm(C[i + 1] - C[i]) for i in range(12)])
    NS, NT = 90, 112; L = seg[-1]
    ss = np.linspace(-.35, L - .15, NS); th = np.linspace(0, 2 * math.pi, NT, endpoint=False)
    verts = []
    burls = [(rr.uniform(0, 6.28), rr.uniform(1.2, L - 1.0), rr.uniform(.05, .09)) for _ in range(3)]      # low, broad
    for s_ in ss:
        c = np.array([np.interp(s_, seg, C[:, j]) for j in range(3)]); r = np.interp(s_, seg, R0)
        if s_ < 0: c = C[0] + (C[1] - C[0]) / np.linalg.norm(C[1] - C[0]) * s_
        t = C[min(12, int(np.searchsorted(seg, max(s_, 0))) )] - C[max(0, int(np.searchsorted(seg, max(s_, 0))) - 1)]
        t = t / (np.linalg.norm(t) + 1e-9) if np.linalg.norm(t) > 1e-6 else np.array([0, 0, 1.])
        n = np.cross(t, [1., 0, 0]); n /= np.linalg.norm(n); b = np.cross(t, n)
        twist = .12 * s_
        fl = .065 * np.sin(7 * th + twist * 7) + .035 * np.sin(13 * th - 1.3 * s_) + .02 * np.sin(23 * th + 2.1 * s_)
        lump = .05 * _vn(np.cos(th) * 2 + 5, s_ * .8 + np.sin(th) * 2, 3) - .025
        bur = sum(a * np.exp(-((((th - t0 + math.pi) % (2 * math.pi)) - math.pi) / .7) ** 2 - ((s_ - z0) / .6) ** 2) for t0, z0, a in burls)
        top = np.clip((s_ - (L - .9)) / .75, 0, 1)                        # sinks into the fork, no open end
        rr_ = r * ((1.07 + fl + lump + bur) * (1 - top) + .9 * top)
        for k in range(NT):
            d = n * math.cos(th[k]) + b * math.sin(th[k]); verts.append(tuple(c + d * rr_[k]))
    faces = [(i * NT + k, i * NT + (k + 1) % NT, (i + 1) * NT + (k + 1) % NT, (i + 1) * NT + k) for i in range(NS - 1) for k in range(NT)]
    me = bpy.data.meshes.new('trunk'); me.from_pydata(verts, [], faces)
    for pl in me.polygons: pl.use_smooth = True
    o = add_obj('Trunk', me); o.data.materials.append(trunk_bark())
    log('trunk', len(verts), 'verts')
    return o

def trunk_bark():
    m, nt, out = material('TrunkBark'); L = lambda a, b: link(nt, a, b)
    tc = node(nt, 'ShaderNodeTexCoord'); geo = node(nt, 'ShaderNodeNewGeometry')
    dn = node(nt, 'ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 3.0; dn.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], dn.inputs['Vector'])
    dv = node(nt, 'ShaderNodeVectorMath', operation='MULTIPLY_ADD'); L(dn.outputs['Color'], dv.inputs[0]); dv.inputs[1].default_value = (.25, .25, .25); L(tc.outputs['Object'], dv.inputs[2])
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5.5, 5.5, 1.5); L(dv.outputs[0], mp.inputs['Vector'])
    vo = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 2.6; L(mp.outputs['Vector'], vo.inputs['Vector'])
    fur = node(nt, 'ShaderNodeMapRange'); fur.inputs['From Min'].default_value = .0; fur.inputs['From Max'].default_value = .07; L(vo.outputs['Distance'], fur.inputs['Value'])
    fine = node(nt, 'ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 38; fine.inputs['Detail'].default_value = 6; L(tc.outputs['Object'], fine.inputs['Vector'])
    big = node(nt, 'ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 1.4; big.inputs['Detail'].default_value = 3; L(tc.outputs['Object'], big.inputs['Vector'])
    pc = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(big.outputs['Fac'], pc.inputs['Factor']); pc.inputs[6].default_value = (.09, .082, .072, 1); pc.inputs[7].default_value = (.2, .185, .165, 1)
    col = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(fur.outputs['Result'], col.inputs['Factor']); col.inputs[6].default_value = (.012, .011, .01, 1); L(pc.outputs[2], col.inputs[7])
    # lichen: pale grey-green patches on the plates
    lv = node(nt, 'ShaderNodeTexVoronoi', feature='F1'); lv.inputs['Scale'].default_value = 7; L(tc.outputs['Object'], lv.inputs['Vector'])
    lsep = node(nt, 'ShaderNodeSeparateColor'); L(lv.outputs['Color'], lsep.inputs['Color'])
    lm = node(nt, 'ShaderNodeMapRange'); lm.inputs['From Min'].default_value = .9; lm.inputs['From Max'].default_value = .93; L(lsep.outputs['Red'], lm.inputs['Value'])
    lmm = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(lm.outputs['Result'], lmm.inputs[0]); L(fur.outputs['Result'], lmm.inputs[1])
    c2 = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(lmm.outputs[0], c2.inputs['Factor']); L(col.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (.36, .39, .32, 1)
    # moss low down, on one side
    sepP = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sepP.inputs['Vector'])
    sepN = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sepN.inputs['Vector'])
    low = node(nt, 'ShaderNodeMapRange'); low.inputs['From Min'].default_value = 3.6; low.inputs['From Max'].default_value = 2.2; L(sepP.outputs['Z'], low.inputs['Value'])
    side = node(nt, 'ShaderNodeMapRange'); side.inputs['From Min'].default_value = -.1; side.inputs['From Max'].default_value = .6; L(sepN.outputs['X'], side.inputs['Value'])
    mn = node(nt, 'ShaderNodeTexNoise'); mn.inputs['Scale'].default_value = 4; mn.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], mn.inputs['Vector'])
    mnm = node(nt, 'ShaderNodeMapRange'); mnm.inputs['From Min'].default_value = .42; mnm.inputs['From Max'].default_value = .58; L(mn.outputs['Fac'], mnm.inputs['Value'])
    mo = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(low.outputs['Result'], mo.inputs[0]); L(side.outputs['Result'], mo.inputs[1])
    mo2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(mo.outputs[0], mo2.inputs[0]); L(mnm.outputs['Result'], mo2.inputs[1])
    c3 = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(mo2.outputs[0], c3.inputs['Factor']); L(c2.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = (.03, .065, .018, 1)
    hb = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(fine.outputs['Fac'], hb.inputs[0]); hb.inputs[1].default_value = .15; L(fur.outputs['Result'], hb.inputs[2])
    bump = node(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = .07; L(hb.outputs[0], bump.inputs['Height'])
    bs = node(nt, 'ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = .9
    L(c3.outputs[2], bs.inputs['Base Color']); L(bump.outputs['Normal'], bs.inputs['Normal']); L(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def bark_material():
    m, nt, out = material('Bark')
    tc = node(nt, 'ShaderNodeTexCoord')
    sc = node(nt, 'ShaderNodeMapping'); sc.inputs['Scale'].default_value = (7.0, 7.0, 2.6); link(nt, tc.outputs['Object'], sc.inputs['Vector'])
    vor = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vor.inputs['Scale'].default_value = 3.2; link(nt, sc.outputs['Vector'], vor.inputs['Vector'])
    noi = node(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 14; noi.inputs['Detail'].default_value = 10; link(nt, tc.outputs['Object'], noi.inputs['Vector'])
    plates = node(nt, 'ShaderNodeMapRange'); plates.inputs['From Min'].default_value = 0; plates.inputs['From Max'].default_value = .035
    link(nt, vor.outputs['Distance'], plates.inputs['Value'])
    ramp = node(nt, 'ShaderNodeValToRGB'); link(nt, noi.outputs['Fac'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (.045, .040, .035, 1); ramp.color_ramp.elements[1].color = (.20, .19, .17, 1)
    mix = node(nt, 'ShaderNodeMix', data_type='RGBA'); mix.inputs['Factor'].default_value = 1
    pf = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); link(nt, plates.outputs['Result'], pf.inputs[0]); pf.inputs[1].default_value = .0; pf.inputs[2].default_value = 1.
    link(nt, pf.outputs[0], mix.inputs['Factor']); mix.inputs[6].default_value = (.07, .065, .058, 1); link(nt, ramp.outputs['Color'], mix.inputs[7])
    # moss on the upper sides
    geo = node(nt, 'ShaderNodeNewGeometry'); sep = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, geo.outputs['Normal'], sep.inputs['Vector'])
    mossf = node(nt, 'ShaderNodeMapRange'); mossf.inputs['From Min'].default_value = .35; mossf.inputs['From Max'].default_value = .9; link(nt, sep.outputs['Z'], mossf.inputs['Value'])
    mn = node(nt, 'ShaderNodeTexNoise'); mn.inputs['Scale'].default_value = 6; link(nt, tc.outputs['Object'], mn.inputs['Vector'])
    mm = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); link(nt, mossf.outputs['Result'], mm.inputs[0]); link(nt, mn.outputs['Fac'], mm.inputs[1])
    mix2 = node(nt, 'ShaderNodeMix', data_type='RGBA'); link(nt, mm.outputs['Value'], mix2.inputs['Factor']); link(nt, mix.outputs[2], mix2.inputs[6]); mix2.inputs[7].default_value = (.03, .07, .02, 1)
    bump = node(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .45; bump.inputs['Distance'].default_value = .012
    add = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); link(nt, plates.outputs['Result'], add.inputs[0]); add.inputs[1].default_value = .08; link(nt, noi.outputs['Fac'], add.inputs[2])
    link(nt, add.outputs['Value'], bump.inputs['Height'])
    bs = node(nt, 'ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value = .85
    link(nt, mix2.outputs[2], bs.inputs['Base Color']); link(nt, bump.outputs['Normal'], bs.inputs['Normal']); link(nt, bs.outputs['BSDF'], out.inputs['Surface'])
    return m

# ======================================================================== leaves
def leaf_proto():
    # a sycamore leaf: five broad lobes with shallow sinuses and fine teeth, cupped a little, folded along the midrib
    import bmesh
    lobes = [(-1.3, .62), (-.66, .92), (0, 1), (.66, .92), (1.3, .62)]
    pts = []
    for i in range(160):
        a = -1.62 + 3.24 * i / 159
        r = .5
        for la, lr in lobes: r = max(r, lr * (1 - .5 * min(1, abs(a - la) / .42) ** 1.6))
        r *= 1 + .025 * math.sin(i * 2.3)
        pts.append((math.sin(a) * r * .075, math.cos(a) * r * .09 + .01))
    bm = bmesh.new()
    c = bm.verts.new((0, .012, 0)); vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    for i in range(len(vs) - 1): bm.faces.new((c, vs[i], vs[i + 1]))
    bm.faces.new((c, vs[-1], vs[0]))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        x, y, _ = v.co; v.co.z = .25 * (x * x + y * y) / .09 * .09 + .12 * abs(x) - .02 * y
    # the stalk
    pet = bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=.0018, radius2=.0014, depth=.06)
    for v in pet['verts']: v.co.y -= .03 - .012; v.co.z, v.co.y = v.co.y * 0, v.co.z + (-.018)
    me = bpy.data.meshes.new('leaf'); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = add_obj('LeafProto', me); o.hide_render = True; o.hide_viewport = True
    m, nt, out = material('Leaf')
    info = node(nt, 'ShaderNodeObjectInfo')
    ramp = node(nt, 'ShaderNodeValToRGB'); link(nt, info.outputs['Random'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].color = (.035, .11, .014, 1); ramp.color_ramp.elements[1].color = (.15, .27, .035, 1)
    tc = node(nt, 'ShaderNodeTexCoord'); vein = node(nt, 'ShaderNodeTexWave', wave_type='RINGS'); vein.inputs['Scale'].default_value = 60
    link(nt, tc.outputs['Object'], vein.inputs['Vector'])
    dif = node(nt, 'ShaderNodeBsdfDiffuse'); link(nt, ramp.outputs['Color'], dif.inputs['Color'])
    tr = node(nt, 'ShaderNodeBsdfTranslucent')
    trc = node(nt, 'ShaderNodeMix', data_type='RGBA'); trc.inputs['Factor'].default_value = 1; link(nt, ramp.outputs['Color'], trc.inputs[6]); trc.inputs[7].default_value = (.45, .85, .12, 1)
    trc.blend_type = 'MULTIPLY'; trc.inputs['Factor'].default_value = .6
    link(nt, trc.outputs[2], tr.inputs['Color'])
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .5
    m1 = node(nt, 'ShaderNodeMixShader'); m1.inputs['Fac'].default_value = .62; link(nt, dif.outputs[0], m1.inputs[1]); link(nt, tr.outputs[0], m1.inputs[2])
    m2 = node(nt, 'ShaderNodeMixShader'); m2.inputs['Fac'].default_value = .035; link(nt, m1.outputs[0], m2.inputs[1]); link(nt, gl.outputs[0], m2.inputs[2])
    link(nt, m2.outputs[0], out.inputs['Surface'])
    me.materials.append(m)
    return o

def leaves(P, par, kids, rad, proto, skip=None):
    # leaves in sprays at the ends of the twigs: each spray a flattened bunch facing outwards and up, its leaves
    # overlapping like shingles; inner twigs carry smaller sprays — the crown becomes a dense, lumpy mass
    pos, rot, scl = [], [], []
    CEN = np.array([0, 0, 10.5])
    for i in range(len(P)):
        if rad[i] > .07 or P[i][2] < 4.2: continue
        tip = not kids[i]
        nS = 2 if tip else (1 if rad[i] < .04 else (1 if R.random() < .5 else 0))
        for _ in range(nS):
            out = P[i] - CEN; out /= np.linalg.norm(out)
            c = P[i] + out * R.uniform(.05, .35) + R.normal(0, .12, 3)
            # the spray's frame: its face looks outwards-and-up
            f = out * .7 + np.array([0, 0, .55]) + R.normal(0, .25, 3); f /= np.linalg.norm(f)
            a1 = np.cross(f, [0, 0, 1.]); a1 = a1 / (np.linalg.norm(a1) + 1e-9) if np.linalg.norm(a1) > 1e-3 else np.array([1., 0, 0])
            a2 = np.cross(f, a1)
            n = R.integers(26, 44) if tip else R.integers(14, 26)
            size = R.uniform(.38, .62) * (1 if tip else .8)
            for _ in range(n):
                u, v = R.normal(0, size * .5), R.normal(0, size * .5)
                q = c + a1 * u + a2 * v + f * (R.normal(0, .06) - .12 * (u * u + v * v) / size)
                if skip is not None and skip(q): continue
                pos.append(q)
                # each leaf faces roughly along f, tilted at random; yaw from the spray's frame
                yaw = math.atan2(f[1], f[0]) + R.normal(0, .7)
                pitch = math.acos(max(-1, min(1, f[2]))) * .8 + R.normal(0, .35)
                rot.append((pitch, R.normal(0, .35), yaw - math.pi / 2))
                scl.append(R.uniform(1.0, 1.75))
    pos = np.array(pos); log('leaves', len(pos))
    me = bpy.data.meshes.new('leafpts'); me.vertices.add(len(pos)); me.vertices.foreach_set('co', pos.ravel())
    a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.array(rot).ravel())
    b = me.attributes.new('scl', 'FLOAT', 'POINT'); b.data.foreach_set('value', np.array(scl))
    o = add_obj('Leaves', me)
    gm = o.modifiers.new('inst', 'NODES'); ng = bpy.data.node_groups.new('leafinst', 'GeometryNodeTree'); gm.node_group = ng
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
    ob = ng.nodes.new('GeometryNodeObjectInfo'); ob.inputs['Object'].default_value = proto
    na = ng.nodes.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = 'rot'
    ns = ng.nodes.new('GeometryNodeInputNamedAttribute'); ns.data_type = 'FLOAT'; ns.inputs['Name'].default_value = 'scl'
    e2r = ng.nodes.new('FunctionNodeEulerToRotation')
    io = ng.nodes.new('GeometryNodeInstanceOnPoints')
    ng.links.new(gi.outputs[0], io.inputs['Points']); ng.links.new(ob.outputs['Geometry'], io.inputs['Instance'])
    ng.links.new(na.outputs['Attribute'], e2r.inputs[0]); ng.links.new(e2r.outputs[0], io.inputs['Rotation'])
    ng.links.new(ns.outputs['Attribute'], io.inputs['Scale']); ng.links.new(io.outputs['Instances'], go.inputs[0])
    return o

# ======================================================================== rock, sea, mist, light
def _vn(x, y, seed):
    """value noise (numpy), smooth, ~1 feature per unit"""
    r = np.random.default_rng(seed); g = r.random((64, 64))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def G(i, j): return g[i % 64, j % 64]
    return (G(xi, yi) * (1 - fx) + G(xi + 1, yi) * fx) * (1 - fy) + (G(xi, yi + 1) * (1 - fx) + G(xi + 1, yi + 1) * fx) * fy
def _fbm(x, y, seed, oct=5):
    v, a, f = 0, .5, 1.0
    for o in range(oct): v = v + a * _vn(x * f + 17 * o, y * f - 9 * o, seed + o); a *= .5; f *= 2.03
    return v
def _ridged(x, y, seed, oct=5):
    v, a, f = 0, .5, 1.0
    for o in range(oct): v = v + a * (1 - np.abs(2 * _vn(x * f + 5 * o, y * f + 3 * o, seed + 10 + o) - 1)) ** 2; a *= .5; f *= 2.1
    return v

def rock_field(X, Y, A_=8.0, B_=7.0):
    """the islet's surface height at (X, Y) (numpy arrays)"""
    th = np.arctan2(Y / B_, X / A_)
    out = 1 + .10 * (_fbm(np.cos(th) * 1.6 + 3, np.sin(th) * 1.6 + 3, 2, 4) - .5) * 2 + .05 * np.sin(3 * th + 1.3)
    rho = np.hypot(X / A_, Y / B_) / out
    def sm_(e0, e1, x): x = np.clip((x - e0) / (e1 - e0), 0, 1); return x * x * (3 - 2 * x)
    # a rounded, uneven mound: higher to the back, a crag on the left shoulder, lumps and ledges on the slopes
    tilt = .25 * (Y / B_) - .1 * (X / A_)
    h = (2.3 + tilt) * (1 - sm_(.04, 1.02, rho)) ** .9
    crag = 1.1 * np.exp(-(((X + 3.6) / 1.9) ** 2 + ((Y - .8) / 1.5) ** 2)) + .6 * np.exp(-(((X - 2.8) / 1.6) ** 2 + ((Y - 2.4) / 1.4) ** 2))
    h = h + crag * (1 - sm_(.75, 1.0, rho))
    mid = sm_(.18, .5, rho) * (1 - sm_(.88, 1.06, rho))
    h = h + (_ridged(X * .55, Y * .55, 7) - .42) * (.25 + .5 * mid) + (_fbm(X * 1.6, Y * 1.6, 8, 4) - .5) * .22
    h = h + .05 * np.sin(h * 7.0 + _fbm(X * .5, Y * .5, 11, 3) * 5) * mid                       # faint strata
    h = h + (_fbm(X * 5, Y * 5, 9, 3) - .5) * .04
    h = np.where(rho > 1.0, h - 1.3 * sm_(1.0, 1.25, rho), h)                                    # on under the water
    return h

def rock():
    """the islet: a low granite crag from a height field — a mossy dome on top, cliffs broken into ledges and strata,
    cracks, a dark wet band and weed at the waterline, boulders and stones round the shore, the slope going on under
    the water"""
    rr = np.random.default_rng(41)
    A_, B_ = 8.0, 7.0; N = 460
    xs = np.linspace(-10.5, 10.5, N); X, Y = np.meshgrid(xs, xs * (B_ / A_) + .0)
    h = rock_field(X, Y)
    V = np.stack([X, Y, h], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(N - 1), np.arange(N - 1), indexing='ij'); q = (i * N + j).ravel()
    F = np.stack([q, q + 1, q + N + 1, q + N], 1)
    keep = (np.hypot(V[F[:, 0], 0] / A_, V[F[:, 0], 1] / B_) < 1.32)
    F = F[keep]
    me = bpy.data.meshes.new('rock'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(F), 4, np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update(calc_edges=True); me.validate(clean_customdata=False)
    o = add_obj('Rock', me)
    m = rock_material(); o.data.materials.append(m)
    # boulders and stones round the shore, half in the water
    for n in range(30):
        a = rr.uniform(0, 2 * math.pi); rad = rr.uniform(.93, 1.16)
        x, y = math.cos(a) * A_ * rad * (1 + .1 * math.sin(3 * a)), math.sin(a) * B_ * rad
        sz = rr.uniform(.25, 1.1) * (1.25 if rad < 1.02 else .8)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(x, y, rr.uniform(-.35, .05) * sz))
        b = bpy.context.active_object; b.name = f'Boulder{n}'; b.scale = (sz * rr.uniform(.9, 1.5), sz * rr.uniform(.8, 1.2), sz * rr.uniform(.45, .8))
        b.rotation_euler = (rr.uniform(-.3, .3), rr.uniform(-.3, .3), rr.uniform(0, 6.3))
        for tex, kind, st, ns in ((f'bv{n}', 'VORONOI', .22, .55), (f'bc{n}', 'CLOUDS', .08, .25)):
            t = bpy.data.textures.new(tex, kind); t.noise_scale = ns
            d = b.modifiers.new(tex, 'DISPLACE'); d.texture = t; d.strength = st; d.texture_coords = 'LOCAL'
        bpy.ops.object.shade_smooth(); b.data.materials.append(m)
    log('rock', len(V), 'verts, 30 boulders')
    return o

def rock_material():
    m, nt, out = material('Rock'); L = lambda a, b: link(nt, a, b)
    tc = node(nt, 'ShaderNodeTexCoord'); geo = node(nt, 'ShaderNodeNewGeometry')
    sepN = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sepN.inputs['Vector'])
    sepP = node(nt, 'ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sepP.inputs['Vector'])
    # granite: speckled grey-brown, with darker and lighter patches
    n1 = node(nt, 'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.2; n1.inputs['Detail'].default_value = 8; L(geo.outputs['Position'], n1.inputs['Vector'])
    n2 = node(nt, 'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40; n2.inputs['Detail'].default_value = 4; L(geo.outputs['Position'], n2.inputs['Vector'])
    r1 = node(nt, 'ShaderNodeValToRGB'); L(n1.outputs['Fac'], r1.inputs['Fac'])
    r1.color_ramp.elements[0].color = (.045, .042, .040, 1); r1.color_ramp.elements[1].color = (.15, .14, .125, 1)
    sp = node(nt, 'ShaderNodeMapRange'); sp.inputs['From Min'].default_value = .55; sp.inputs['From Max'].default_value = .7; L(n2.outputs['Fac'], sp.inputs['Value'])
    base = node(nt, 'ShaderNodeMix', data_type='RGBA'); base.blend_type = 'MULTIPLY'; L(sp.outputs['Result'], base.inputs['Factor'])
    L(r1.outputs['Color'], base.inputs[6]); base.inputs[7].default_value = (.55, .55, .55, 1)
    # cracks: the edges of a voronoi, dark and sunk (bump)
    wv = node(nt, 'ShaderNodeVectorMath', operation='MULTIPLY_ADD'); L(n1.outputs['Color'], wv.inputs[0]); wv.inputs[1].default_value = (.9, .9, .9); L(geo.outputs['Position'], wv.inputs[2])
    vo = node(nt, 'ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = .55; L(wv.outputs[0], vo.inputs['Vector'])
    cr = node(nt, 'ShaderNodeMapRange'); cr.inputs['From Min'].default_value = .0; cr.inputs['From Max'].default_value = .016; L(vo.outputs['Distance'], cr.inputs['Value'])
    crk = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(cr.outputs['Result'], crk.inputs['Factor']); crk.inputs[6].default_value = (.025, .024, .024, 1); L(base.outputs[2], crk.inputs[7])
    # moss on the flat top, thicker in hollows; lichen spots
    up = node(nt, 'ShaderNodeMapRange'); up.inputs['From Min'].default_value = .72; up.inputs['From Max'].default_value = .93; L(sepN.outputs['Z'], up.inputs['Value'])
    hi = node(nt, 'ShaderNodeMapRange'); hi.inputs['From Min'].default_value = .9; hi.inputs['From Max'].default_value = 1.5; L(sepP.outputs['Z'], hi.inputs['Value'])
    mn = node(nt, 'ShaderNodeTexNoise'); mn.inputs['Scale'].default_value = 2.2; mn.inputs['Detail'].default_value = 10; L(geo.outputs['Position'], mn.inputs['Vector'])
    mm = node(nt, 'ShaderNodeMapRange'); mm.inputs['From Min'].default_value = .38; mm.inputs['From Max'].default_value = .55; L(mn.outputs['Fac'], mm.inputs['Value'])
    mo1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(up.outputs['Result'], mo1.inputs[0]); L(hi.outputs['Result'], mo1.inputs[1])
    mo = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(mo1.outputs[0], mo.inputs[0]); L(mm.outputs['Result'], mo.inputs[1])
    mcol = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(n2.outputs['Fac'], mcol.inputs['Factor']); mcol.inputs[6].default_value = (.018, .04, .01, 1); mcol.inputs[7].default_value = (.05, .075, .02, 1)
    c2 = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(mo.outputs[0], c2.inputs['Factor']); L(crk.outputs[2], c2.inputs[6]); L(mcol.outputs[2], c2.inputs[7])
    # the waterline: wet and dark up to ~0.45 m, weed just above the water
    wet = node(nt, 'ShaderNodeMapRange'); wet.inputs['From Min'].default_value = .5; wet.inputs['From Max'].default_value = .15; L(sepP.outputs['Z'], wet.inputs['Value'])
    wn = node(nt, 'ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 3.0; L(geo.outputs['Position'], wn.inputs['Vector'])
    wadd = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(wet.outputs['Result'], wadd.inputs[0]); L(wn.outputs['Fac'], wadd.inputs[1]); wadd.use_clamp = True
    wet2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(wadd.outputs[0], wet2.inputs[0]); wet2.inputs[1].default_value = 1.2; L(wet.outputs['Result'], wet2.inputs[2]); wet2.use_clamp = True
    dark = node(nt, 'ShaderNodeMix', data_type='RGBA'); dark.blend_type = 'MULTIPLY'; L(wet2.outputs[0], dark.inputs['Factor']); L(c2.outputs[2], dark.inputs[6]); dark.inputs[7].default_value = (.35, .36, .38, 1)
    weed = node(nt, 'ShaderNodeMapRange'); weed.inputs['From Min'].default_value = .2; weed.inputs['From Max'].default_value = .02; L(sepP.outputs['Z'], weed.inputs['Value'])
    c3 = node(nt, 'ShaderNodeMix', data_type='RGBA'); L(weed.outputs['Result'], c3.inputs['Factor']); L(dark.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = (.012, .018, .008, 1)
    rough = node(nt, 'ShaderNodeMapRange'); rough.inputs['To Min'].default_value = .85; rough.inputs['To Max'].default_value = .4; L(wet2.outputs[0], rough.inputs['Value'])
    # bump: cracks, the grain, the lumps
    hb = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(n2.outputs['Fac'], hb.inputs[0]); hb.inputs[1].default_value = .5; L(cr.outputs['Result'], hb.inputs[2])
    bump = node(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .55; bump.inputs['Distance'].default_value = .05; L(hb.outputs[0], bump.inputs['Height'])
    bs = node(nt, 'ShaderNodeBsdfPrincipled'); L(c3.outputs[2], bs.inputs['Base Color']); L(rough.outputs['Result'], bs.inputs['Roughness'])
    L(bump.outputs['Normal'], bs.inputs['Normal']); L(bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def water_material():
    m, nt, out = material('Water')
    bs = node(nt, 'ShaderNodeBsdfPrincipled'); bs.inputs['Base Color'].default_value = (.002, .008, .02, 1)
    bs.inputs['Roughness'].default_value = .015; bs.inputs['IOR'].default_value = 1.33
    tc = node(nt, 'ShaderNodeTexCoord'); noi = node(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 11; noi.inputs['Detail'].default_value = 14; noi.inputs['Roughness'].default_value = .66
    link(nt, tc.outputs['Object'], noi.inputs['Vector'])
    bump = node(nt, 'ShaderNodeBump'); bump.inputs['Strength'].default_value = .3; bump.inputs['Distance'].default_value = .02; link(nt, noi.outputs['Fac'], bump.inputs['Height'])
    link(nt, bump.outputs['Normal'], bs.inputs['Normal']); link(nt, bs.outputs['BSDF'], out.inputs['Surface'])
    return m

def sea():
    wm = water_material()
    if os.environ.get('NOOCEAN') == '1':                    # (the doves' close-ups: the sea is only in the plate)
        bpy.ops.mesh.primitive_plane_add(size=40000, location=(0, 0, -.05)); far = bpy.context.active_object; far.name = 'FarSea'
        far.data.materials.append(wm); return far
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = 'Ocean'
    oc = o.modifiers.new('ocean', 'OCEAN')
    oc.geometry_mode = 'GENERATE'; oc.resolution = 16; oc.spatial_size = 60; oc.repeat_x = 8; oc.repeat_y = 8
    oc.wave_scale = .22; oc.choppiness = .7; oc.wind_velocity = 5.0; oc.wave_alignment = .3; oc.time = 3.0; oc.random_seed = 7
    o.location = (-240, -240, 0)
    bpy.ops.object.shade_smooth(); o.data.materials.append(wm)
    bpy.ops.mesh.primitive_plane_add(size=40000, location=(0, 0, -.05))     # the open sea to the horizon
    far = bpy.context.active_object; far.name = 'FarSea'; far.data.materials.append(wm)
    return o

def world_and_light(cam_loc, look):
    w = bpy.data.worlds.new('night'); SC.world = w; w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = node(nt, 'ShaderNodeOutputWorld')
    tc = node(nt, 'ShaderNodeTexCoord')
    L = np.array([.16, 1, .56]); L /= np.linalg.norm(L)                       # towards the glow: behind the tree, a little up
    Lw = np.array([.05, 1, .27]); Lw /= np.linalg.norm(Lw)                     # the sky's glow: right behind the crown
    dp = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); link(nt, tc.outputs['Generated'], dp.inputs[0]); dp.inputs[1].default_value = tuple(Lw)
    # Generated for the world = the view direction
    p1 = node(nt, 'ShaderNodeMath', operation='POWER'); link(nt, dp.outputs['Value'], p1.inputs[0]); p1.inputs[1].default_value = 70
    p2 = node(nt, 'ShaderNodeMath', operation='POWER'); link(nt, dp.outputs['Value'], p2.inputs[0]); p2.inputs[1].default_value = 9
    sep = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Generated'], sep.inputs['Vector'])
    hz = node(nt, 'ShaderNodeMapRange'); hz.inputs['From Min'].default_value = 0; hz.inputs['From Max'].default_value = .45; hz.inputs['To Min'].default_value = 1; hz.inputs['To Max'].default_value = .03
    link(nt, sep.outputs['Z'], hz.inputs['Value'])
    c1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); link(nt, p1.outputs[0], c1.inputs[0]); c1.inputs[1].default_value = 1.6
    c2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); link(nt, p2.outputs[0], c2.inputs[0]); c2.inputs[1].default_value = .012; link(nt, c1.outputs[0], c2.inputs[2])
    c3 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); link(nt, hz.outputs['Result'], c3.inputs[0]); c3.inputs[1].default_value = .0045; link(nt, c2.outputs[0], c3.inputs[2])
    col = node(nt, 'ShaderNodeMix', data_type='RGBA'); col.blend_type = 'MULTIPLY'; col.inputs['Factor'].default_value = 1
    col.inputs[6].default_value = (1, 1, 1, 1); col.inputs[7].default_value = (.32, .48, 1.0, 1)
    bg = node(nt, 'ShaderNodeBackground'); link(nt, col.outputs[2], bg.inputs['Color']); link(nt, c3.outputs[0], bg.inputs['Strength'])
    link(nt, bg.outputs[0], out.inputs['Surface'])
    # the glow: a large soft light far behind the tree, and a faint cool light from above
    al = bpy.data.lights.new('glow', 'AREA'); al.shape = 'DISK'; al.size = 12; al.energy = 3.2e5; al.color = (1.0, .96, .88)
    alo = add_obj('Glow', al); alo.location = tuple(L * 140 + np.array([0, 0, 2])); alo.rotation_euler = direction_to_euler(-L)
    sl = bpy.data.lights.new('above', 'SUN'); sl.energy = .95; sl.angle = .5; sl.color = (.7, .8, 1.0)
    slo = add_obj('Above', sl); slo.rotation_euler = direction_to_euler(np.array([.35, .75, -.56]))

def direction_to_euler(d):
    from mathutils import Vector
    return Vector(tuple(d)).to_track_quat('-Z', 'Y').to_euler()

def mist():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 25, 6))
    o = bpy.context.active_object; o.name = 'Mist'; o.scale = (180, 200, 14)
    m, nt, out = material('Mist')
    tc = node(nt, 'ShaderNodeTexCoord'); noi = node(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 3.5; noi.inputs['Detail'].default_value = 4
    link(nt, tc.outputs['Object'], noi.inputs['Vector'])
    sep = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Object'], sep.inputs['Vector'])
    hf = node(nt, 'ShaderNodeMapRange'); hf.inputs['From Min'].default_value = -.5; hf.inputs['From Max'].default_value = .05; hf.inputs['To Min'].default_value = 1.0; hf.inputs['To Max'].default_value = .15
    link(nt, sep.outputs['Z'], hf.inputs['Value'])
    nm = node(nt, 'ShaderNodeMapRange'); nm.inputs['From Min'].default_value = .35; nm.inputs['From Max'].default_value = .75; nm.inputs['To Min'].default_value = .35; nm.inputs['To Max'].default_value = 1.4
    link(nt, noi.outputs['Fac'], nm.inputs['Value'])
    d = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); link(nt, hf.outputs['Result'], d.inputs[0]); link(nt, nm.outputs['Result'], d.inputs[1])
    d2 = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); link(nt, d.outputs[0], d2.inputs[0]); d2.inputs[1].default_value = .0004
    pv = node(nt, 'ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (.42, .58, 1, 1); pv.inputs['Anisotropy'].default_value = .62
    link(nt, d2.outputs[0], pv.inputs['Density']); link(nt, pv.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m)
    return o

# ======================================================================== the shot
def camera(loc, target, fov_v, fstop=None, focus=None):
    cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(fov_v); cd.clip_start = .05; cd.clip_end = 30000
    co = add_obj('Camera', cd); co.location = loc
    co.rotation_euler = direction_to_euler(np.array(target) - np.array(loc)); SC.camera = co
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = focus
    return co

def settings():
    SC.render.engine = 'CYCLES'; cy = SC.cycles
    cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 4; cy.volume_bounces = 0; cy.transparent_max_bounces = 8
    cy.volume_step_rate = 4; cy.volume_max_steps = 256
    SC.render.resolution_x, SC.render.resolution_y = 1080, 1920; SC.render.resolution_percentage = PCT
    SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast' if 'AgX - Base Contrast' in [i.identifier for i in SC.view_settings.bl_rna.properties['look'].enum_items] else 'None'
    SC.view_settings.exposure = 0.0
    SC.render.image_settings.file_format = 'PNG'

def dove_limb(P, kids, rad):
    # a limb for the doves: fairly thick, nearly level, on the side towards the camera, 5–8.5 m up
    best = None
    for i in range(len(P)):
        if not (.07 < rad[i] < .15 and 5.0 < P[i][2] < 8.5 and P[i][1] < -2.5 and kids[i]): continue
        path = [i]
        while len(path) < 9 and kids[path[-1]]:
            path.append(max(kids[path[-1]], key=lambda k: rad[k]))
        if len(path) < 9: continue
        d = P[path[-1]] - P[path[0]]; L = np.linalg.norm(d)
        if abs(d[2]) / L > .3: continue
        score = -abs(d[2]) / L + (P[i][2] - 5) * .05 - abs(rad[i] - .1) * 3
        if best is None or score > best[0]: best = (score, path)
    return best[1]

P, par, kids, rad = grow_tree()
skip = None
DOVES = SHOT.startswith('doves')
if True:                                              # the doves' spots on their limb (the flight starts here too)
    import dove as DV
    path = [k for k, r_ in zip(LIMB, LIMB_R) if 10.9 < r_ < 12.6]
    pts = [P[k] + np.array([0, 0, rad[k] * .92]) for k in path]
    # three spots ~0.42 m apart along the limb's top
    seg = np.cumsum([0] + [np.linalg.norm(pts[k + 1] - pts[k]) for k in range(len(pts) - 1)])
    spots = [np.array([np.interp(s, seg, [q[j] for q in pts]) for j in range(3)]) for s in (seg[-1] * .5 - .34, seg[-1] * .5, seg[-1] * .5 + .34)]
    bdir = pts[-1] - pts[0]; bdir[2] = 0; bdir /= np.linalg.norm(bdir)
    perp = np.cross(bdir, [0, 0, 1.]); perp = perp if perp[1] < 0 else -perp      # the camera in front, the glow behind the doves
    mid = spots[1]
    cam_loc = mid + perp * 2.6 + bdir * .1 + np.array([0, 0, -.5])
    look = mid + np.array([0, 0, .28])
    def skip(q, a=cam_loc, b=look):
        if not DOVES: return any(np.linalg.norm(q - s) < .3 for s in spots)
        e = b - a; h = np.clip(np.dot(q - a, e) / np.dot(e, e), 0, 1.2)
        if np.linalg.norm(q - (a + e * h)) < .55 + .5 * h: return True
        return any(np.linalg.norm(q - s) < .4 for s in spots)
    log('dove limb', path[0], 'spots', [tuple(np.round(s, 2)) for s in spots])
block = None
if DOVES:
    def block(q, a=cam_loc, b=look):
        e = b - a; h = np.dot(q - a, e) / np.dot(e, e)
        return 0 < h < 1.6 and np.linalg.norm(q - (a + e * h)) < .45 + .35 * h and not any(np.linalg.norm(q - s) < .25 for s in spots)
MASK = os.environ.get('MASK') == '1'                    # only the water's outline (for the moving water in the comp)
if SHOT != 'flyanim' and not MASK:
    if SHOT == 'dovesanim':
        # the doves alone: of the tree only their limb (it catches their shadows and hides the far toes)
        cu = bpy.data.curves.new('limb', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 4; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); chain = [par[LIMB[0]]] + LIMB; sp.points.add(len(chain) - 1)
        for p_, k in zip(sp.points, chain): p_.co = (*P[k], 1.0); p_.radius = rad[k]
        tree = add_obj('Tree', cu)
    else:
        tree, foot = tree_objects(P, par, kids, rad, block)
        bm = bark_material(); tree.data.materials.append(bm); foot.data.materials.append(bm); bpy.data.objects['Roots'].data.materials.append(bm)
        proto = leaf_proto(); leaves(P, par, kids, rad, proto, skip)
rock(); sea()
if os.environ.get('NOMIST') != '1' and SHOT != 'flyanim' and not MASK: mist()
FLY = SHOT.startswith('fly')
if FLY:
    import flypath as FP
    if 'spots' in globals(): FP.SPOTS = [np.array(x) for x in spots]
    PANO = dict(lon=(-42, 42), lat=(-38, 62), ppd=float(os.environ.get('PPD', '24')))
    cd = bpy.data.cameras.new('pano'); cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'
    cd.longitude_min, cd.longitude_max = math.radians(PANO['lon'][0]), math.radians(PANO['lon'][1])
    cd.latitude_min, cd.latitude_max = math.radians(PANO['lat'][0]), math.radians(PANO['lat'][1]); cd.clip_start = .05; cd.clip_end = 30000
    cam = add_obj('Camera', cd); cam.location = tuple(FP.CAM); cam.rotation_euler = (math.pi / 2, 0, 0); SC.camera = cam
    import json as _j; _j.dump({'cam': FP.CAM.tolist(), **PANO}, open(os.path.join(OUT, 'fly_pano.json'), 'w'))
elif SHOT == 'wide':
    cam = camera((-5.5, -55.0, 2.5), (0.0, 0.0, 9.0), 50)
else:
    DOVE_OBJ = []
    if SHOT != 'dovesbg':
        for k, (s, yaw) in enumerate(zip(spots, (1.0, -.25, 2.5))):
            o = DV.build(f'Dove{k}'); DV.place(o, s, bdir, yaw, 1.0); DOVE_OBJ.append((o, s, yaw))
    cam = camera(tuple(cam_loc), tuple(look), 38, fstop=1.8, focus=float(np.linalg.norm(look - cam_loc)))
    kl = bpy.data.lights.new('key', 'AREA'); kl.shape = 'DISK'; kl.size = 2.5; kl.energy = 110; kl.color = (.78, .86, 1.0)
    klo = add_obj('Key', kl); kpos = cam_loc + np.array([-1.2, -.6, 1.8]) + perp * .5; klo.location = tuple(kpos)
    klo.rotation_euler = direction_to_euler(mid - kpos)
world_and_light(None, None)
settings()
if FLY:
    SC.render.resolution_x = int((PANO['lon'][1] - PANO['lon'][0]) * PANO['ppd']); SC.render.resolution_y = int((PANO['lat'][1] - PANO['lat'][0]) * PANO['ppd'])
    SC.render.resolution_percentage = 100

def sm(a, b, x): x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
HEADKEYS = [   # (t, yaw, pitch, roll) of each dove's head: held still, then a quick pigeon jerk to the next
    [(0, 0, 0, 0), (.6, .35, .05, .05), (1.5, .1, -.05, 0), (2.3, -.4, 0, -.1), (3.4, -.15, .1, 0), (4.6, .3, -.1, .15),
     (5.6, .05, .25, 0), (6.6, -.15, .4, .05), (7.5, 0, .32, 0)],
    [(0, 0, 0, 0), (1.0, -.3, 0, 0), (2.2, -.1, -.32, .4), (3.4, .2, -.18, .2), (4.2, 0, .05, 0), (5.4, .4, .1, -.1),
     (6.4, .15, .35, 0), (7.3, -.1, .42, .05)],
    [(0, 0, 0, 0), (.9, .45, .2, .25), (1.7, .55, .3, .3), (2.5, .2, 0, 0), (3.2, -.25, -.1, -.1), (4.4, .1, .05, .1),
     (5.8, -.3, .3, 0), (6.8, 0, .42, 0)]]
BLINKS = [(1.9, 5.2), (.8, 3.9, 6.9), (2.7, 6.1, 7.8)]
FLICKS = [(4.0,), (), (2.0, 7.0)]

def dove_life(k, t):
    """the three doves alive over the 8 s of «на тім яворі три голубоньки»: breathing, quick head turns and cocks of
    the head, blinks, a tail flick, one fluffs its feathers; at the end all look down at the sea and crouch to fly.
    Returns (body yaw, body pitch, body z, breath scale, head (yaw, pitch, roll), blink, tail, fluff)"""
    ks = HEADKEYS[k]; hv = np.array(ks[0][1:], float)
    for (ta, *va), (tb, *vb) in zip(ks, ks[1:]):                   # the jerk: ~0.13 s, a touch of overshoot
        if t < tb: break
        u = (t - tb) / .13
        e = 1.0 if u >= 1 else (u * u * (3 - 2 * u)) * (1 + .12 * math.sin(math.pi * u))
        hv = np.array(va, float) + (np.array(vb, float) - np.array(va, float)) * min(e, 1.12)
    hv = hv + .012 * np.array([math.sin(t * 1.7 + k), math.sin(t * 2.3 + 2 * k), math.sin(t * 1.1 + k)])
    blink = max([max(0.0, 1 - abs(t - b) / .07) for b in BLINKS[k]] + [0.0])
    tail = sum(.22 * max(0.0, 1 - (t - f) / .35) * min(1.0, (t - f) / .05) for f in FLICKS[k] if t > f)
    fluff = (sm(4.3, 4.6, t) * (1 - sm(4.9, 5.7, t))) if k == 1 else 0.0
    if k == 0: by = -.35 * sm(2.0, 3.1, t) + .3 * sm(6.0, 7.1, t)
    elif k == 1: by = .08 * math.sin(t * .7)
    else: by = -.35 * sm(3.4, 4.6, t)
    crouch = sm(7.4, 8.3, t)
    return by, .14 * crouch, -.012 * crouch, 1 + .016 * math.sin(2 * math.pi * .6 * t + k * 2.1), tuple(hv), blink, tail, fluff

if SHOT == 'dovesanim':
    # the doves alone: everything else is a holdout (it still lights and shades them), the film transparent
    for o in SC.objects:
        if o.type in ('MESH', 'CURVE') and not o.name.startswith('Dove') and o.parent is None: o.is_holdout = True
    for o in SC.objects:                              # the limb catches the doves' shadows (no leaves, so nothing else)
        if o.name == 'Tree': o.is_holdout = False; o.is_shadow_catcher = True
    for o in SC.objects:
        if o.name == 'Mist': o.hide_render = True
    SC.render.film_transparent = True; SC.render.image_settings.color_mode = 'RGBA'
    SC.render.use_persistent_data = True
    SC.cycles.max_bounces = 4; SC.cycles.adaptive_threshold = .04          # (quicker: only the doves, 240 frames)
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.subsurface_method = 'BURLEY'
    if os.environ.get('BORDER'):                     # only the band where the doves are (the rest stays transparent)
        b = [float(v) for v in os.environ['BORDER'].split(',')]
        SC.render.use_border = True; SC.render.use_crop_to_border = False
        SC.render.border_min_x, SC.render.border_max_x, SC.render.border_min_y, SC.render.border_max_y = b
    f0, f1 = (int(x) for x in os.environ.get('FRAMES', '0:240').split(':')); stp = int(os.environ.get('STEP', '1'))
    od = os.path.join(OUT, 'doves_anim'); os.makedirs(od, exist_ok=True)
    for f in range(f0, f1, stp):
        fn = os.path.join(od, f'f_{f:04d}.png')
        if os.path.exists(fn): continue
        t = f / 30
        for k, (o, s0, yaw0) in enumerate(DOVE_OBJ):
            by, bp_, bz, sz, hv, bl, tl, fl = dove_life(k, t)
            DV.place(o, s0 + np.array([0, 0, bz]), bdir, yaw0 + by, 1.0)
            o.rotation_euler = (bp_, 0, o.rotation_euler[2]); o.scale = (1, 1, 1)     # (no breathing in scale: it read as swelling)
            DV.pose(o, head=hv, blink=bl, tail=tl, fluff=0.0)
        SC.render.filepath = fn; bpy.ops.render.render(write_still=True); log('frame', f)
elif SHOT == 'flyanim':
    import flight as FL
    for o in SC.objects:
        if o.type in ('MESH', 'CURVE') and o.parent is None: o.is_holdout = True
    SC.render.film_transparent = True; SC.render.image_settings.color_mode = 'RGBA'; SC.render.use_persistent_data = True
    flyers = [FL.Flyer(f'Fly{k}', k) for k in range(3)]
    f0, f1 = (int(x) for x in os.environ.get('FRAMES', '0:252').split(':')); stp = int(os.environ.get('STEP', '1'))
    od = os.path.join(OUT, 'fly_anim'); os.makedirs(od, exist_ok=True)
    for f in range(f0, f1, stp):
        fn = os.path.join(od, f'f_{f:04d}.png')
        if os.path.exists(fn): continue
        t = f / 30
        for k, fl in enumerate(flyers):
            pos, vel, bank, flap, sweep, fold, vis = FP.state(k, t)
            fl.pose(flap, sweep, fold); fl.place(pos, vel, bank)
            for o in [fl.body] + list(fl.body.children_recursive): o.hide_render = not vis
        SC.render.filepath = fn; bpy.ops.render.render(write_still=True); log('frame', f)
elif MASK:
    wmk, nt, out = material('MaskWhite'); em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; link(nt, em.outputs[0], out.inputs['Surface'])
    for o in SC.objects:
        if o.type != 'MESH': continue
        if o.name in ('Ocean', 'FarSea'): o.data.materials.clear(); o.data.materials.append(wmk)
        else: o.is_holdout = True
    SC.render.film_transparent = True; SC.render.image_settings.color_mode = 'RGBA'; SC.cycles.samples = 8; SC.cycles.use_denoising = False
    SC.render.filepath = os.path.join(OUT, f'mask_{SHOT}.png'); bpy.ops.render.render(write_still=True); log('done mask', SHOT)
else:
    if os.environ.get('FALSECOL') == '1':                     # (debugging: each part of the tree in its own flat colour)
        cols = {'Tree': (1, 0, 0), 'Trunk': (0, 1, 0), 'Roots': (0, 0, 1), 'TreeFoot': (1, 1, 0), 'Rock': (.4, .4, .4)}
        for nm, c in cols.items():
            mm, nt_, out_ = material('FC' + nm); em = node(nt_, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*c, 1); link(nt_, em.outputs[0], out_.inputs['Surface'])
            o_ = bpy.data.objects.get(nm)
            if o_ is not None: o_.data.materials.clear(); o_.data.materials.append(mm)
        for o_ in SC.objects:
            if o_.name.startswith(('leaf', 'Leaf', 'Mist')): o_.hide_render = True
        SC.cycles.samples = 4; SC.cycles.use_denoising = False
    if os.environ.get('HIDE'):                                 # (debugging: leave some objects out)
        for nm in os.environ['HIDE'].split(','):
            for o in SC.objects:
                if o.name.startswith(nm): o.hide_render = True
    if os.environ.get('BORDER'):
        b = [float(v) for v in os.environ['BORDER'].split(',')]
        SC.render.use_border = True; SC.render.use_crop_to_border = True
        SC.render.border_min_x, SC.render.border_max_x, SC.render.border_min_y, SC.render.border_max_y = b
    SC.render.filepath = os.path.join(OUT, f'sea_{SHOT}.png')
    log('rendering', SHOT, SPP, 'spp', PCT, '%')
    bpy.ops.render.render(write_still=True)
    log('done', SC.render.filepath)

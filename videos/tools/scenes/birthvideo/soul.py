# «Душа» в кулі: напівпрозора людська постать, зіткана зі світла (3D): сяйво по краях, нитки вздовж тіла, серце, волосся й шлейф, що тануть у світлі.
#   Soul(root).update(t, M) — M: матриця «обличчям до глядача» (x — праворуч, y — угору, z — до глядача), одиниця — радіус кулі
import math, os, numpy as np, bpy, bl
from mathutils import Matrix
from scipy.ndimage import map_coordinates, gaussian_filter
from skimage.measure import marching_cubes
import orb3
F = np.float32; H = .62; K = .0092; Z0 = 113.0       # крок сітки (см), масштаб, висота центра
LO, HI = np.array([-66., -26., 8.]), np.array([66., 26., 178.])
def ell(p, c, r): q = p - F(c); r = F(r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(p, a, b, r0, r1): a, b = F(a), F(b); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def sdf():
    p_ = os.path.join('work', 'birthvideo', 'soul_sdf.npy')
    ax = [np.arange(LO[i], HI[i], H) for i in range(3)]
    if os.path.exists(p_) and os.path.getmtime(p_) > os.path.getmtime(__file__): return np.load(p_)
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype(F); q = P - F((0, 0, 148)); c, s = math.cos(-.16), math.sin(-.16); q = np.stack([q[..., 0], q[..., 1] * c - q[..., 2] * s, q[..., 1] * s + q[..., 2] * c], -1)      # голова трохи піднята; −y — обличчя
    # голова
    f = su(ell(q, (0, 1.2, 13.4), (7.3, 9.1, 8.6)), ell(q, (0, -3.4, 6.8), (5.6, 5.6, 7.6)), 3.0); f = su(f, cap(q, (0, -7.4, 1.2), (0, -7.2, 1.0), 1.7, 1.7), 2.4)
    for sx in (-1, 1): f = su(f, cap(q, (sx * 5.7, .6, 6.6), (sx * 3.9, -4.4, 2.2), 1.5, 1.3), 2.0); f = -su(-f, ell(q, (sx * 3.1, -9.6, 11.4), (2.0, 1.7, 1.25)), 1.2); f = su(f, ell(q, (sx * 7.4, 1.4, 9.4), (.75, 1.9, 3.1)), .6)
    f = su(f, cap(q, (0, -8.7, 11.8), (0, -10.6, 7.6), .55, 1.0), 1.1); f = su(f, ell(q, (0, -8.6, 4.6), (2.3, 1.1, .75)), .8)
    # шия, тулуб
    f = su(f, cap(P, (0, 1.2, 151), (0, 2.0, 139), 5.0, 5.8), 2.6); t = su(ell(P, (0, .5, 126), (15.2, 10.2, 15.5)), ell(P, (0, 0, 106), (12.6, 8.6, 15)), 7.0); t = su(t, ell(P, (0, 1.2, 91), (14.6, 10.0, 11.5)), 7.0)
    for sx in (-1, 1):
        t = su(t, cap(P, (sx * 2, 2, 142.5), (sx * 17.2, 1.0, 138.0), 4.6, 5.4), 4.5); t = su(t, ell(P, (sx * 6.8, -6.8, 128), (7.0, 4.2, 5.4)), 4.0); t = su(t, ell(P, (sx * 7.4, 6.2, 87), (7.6, 6.6, 8.0)), 4.0)
        # руки розкриті, долоні вперед
        A, B_, C_ = np.array([sx * 18.2, .8, 137.5]), np.array([sx * 33.0, 3.5, 114.5]), np.array([sx * 46.0, -5.0, 95.5]); t = su(t, cap(P, A, B_, 5.2, 3.9), 3.0); t = su(t, ell(P, A * .55 + B_ * .45 + (0, -1, 0), (4.8, 4.8, 7.5)), 3.0); t = su(t, cap(P, B_, C_, 4.1, 2.6), 2.0); u = (C_ - B_) / np.linalg.norm(C_ - B_); hv = np.array([u[0] * .92, u[1] - .10, u[2]]); hv /= np.linalg.norm(hv); side = np.cross(hv, (0, -1, 0)); side /= np.linalg.norm(side); pc = C_ + hv * 5.0; t = su(t, cap(P, C_, pc + hv * 3.5, 2.3, 2.5), 1.4)
        for j, (o, ln, sp, r) in enumerate(((-2.7, 7.6, -.20, .78), (-.95, 8.8, -.06, .82), (.85, 8.4, .07, .80), (2.5, 6.9, .20, .70))): b0 = pc + hv * 3.6 + side * o * .95; d = hv + side * sp + np.array([0, -.10 - .04 * j, 0]); d /= np.linalg.norm(d); m = b0 + d * ln * .55; d2 = d + np.array([0, -.28, 0]); d2 /= np.linalg.norm(d2); t = su(t, cap(P, b0, m, r + .12, r), .6); t = su(t, cap(P, m, m + d2 * ln * .45, r, r * .82), .3)
        b0 = C_ + hv * 1.8 + side * -2.0; t = su(t, cap(P, b0, b0 + hv * 4.6 - side * 3.6 + (0, -1.4, 0), 1.05, .8), .9)
        # ноги: ліва трохи зігнута — постать летить
        bend = 1.0 if sx > 0 else .25; hp, kn, an = np.array([sx * 7.8, .5, 88]), np.array([sx * 7.0, -7.5 * bend - 1, 49 + 2 * bend]), np.array([sx * 4.6, 7.0 * bend + 1.5, 14.0 + 3 * bend]); t = su(t, cap(P, hp, kn, 8.4, 5.2), 4.5); t = su(t, cap(P, kn, an, 5.0, 2.9), 2.5); t = su(t, ell(P, kn * .68 + an * .32 + (0, 1.8, 0), (4.5, 4.8, 9.0)), 3.0); t = su(t, cap(P, an, an + (sx * .6, -4.0, -11), 2.7, 1.5), 1.8)
    f = su(f, t, 3.0).astype(F); np.save(p_, f); return f
def bodymat():
    m = bpy.data.materials.new('soul'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    def ma(op, a, b=None, c=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0]); z = sp.outputs['Y']      # висота в кулі
    lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; fa = lw.outputs['Facing']; tv = N('ShaderNodeValue'); tv.name = 'TIME'; ns = N('ShaderNodeTexNoise'); ns.noise_dimensions = '4D'; ns.inputs['Scale'].default_value = 7.0; ns.inputs['Detail'].default_value = 5.0; ns.inputs['Roughness'].default_value = .62; L(tc.outputs['Object'], ns.inputs['Vector']); L(ma('MULTIPLY', tv.outputs[0], .35), ns.inputs['W'])
    veil = ma('POWER', ma('MULTIPLY', ns.outputs[0], 1.55), 3.0); rim = ma('POWER', fa, 2.4); mr = N('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L(z, mr.inputs[0]); mr.inputs[1].default_value = -.46; mr.inputs[2].default_value = .0; fade = mr.outputs[0]
    dv = N('ShaderNodeVectorMath'); dv.operation = 'DISTANCE'; L(tc.outputs['Object'], dv.inputs[0]); dv.inputs[1].default_value = (.012, .135, .05); hr = ma('MULTIPLY', ma('EXPONENT', ma('MULTIPLY', dv.outputs['Value'], -13.0)), 4.2)      # серце світить крізь груди
    s = ma('ADD', ma('MULTIPLY', rim, 1.55), ma('ADD', ma('MULTIPLY', veil, .42), hr)); s = ma('ADD', s, .10); al = ma('MULTIPLY', ma('MINIMUM', ma('ADD', ma('MULTIPLY', rim, .85), ma('ADD', ma('MULTIPLY', veil, .30), ma('ADD', ma('MULTIPLY', hr, .32), .16))), 1.0), fade); geo = N('ShaderNodeNewGeometry'); al = ma('MULTIPLY', al, ma('SUBTRACT', 1.0, geo.outputs['Backfacing']))
    cm = N('ShaderNodeMix'); cm.data_type = 'RGBA'; L(ma('MINIMUM', ma('MULTIPLY', hr, .9), 1.0), cm.inputs[0]); cm.inputs[6].default_value = (.50, .74, 1, 1); cm.inputs[7].default_value = (1, .80, .50, 1); e = N('ShaderNodeEmission'); L(cm.outputs[2], e.inputs[0]); g = N('ShaderNodeValue'); g.name = 'GAIN'; g.outputs[0].default_value = 1; L(ma('MULTIPLY', s, g.outputs[0]), e.inputs[1]); t = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L(al, mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); o = N('ShaderNodeOutputMaterial'); L(mx.outputs[0], o.inputs[0]); return m
class Soul:
    def __init__(s, root, seed=5):
        g = np.random.default_rng(seed); f = sdf(); s.o = bpy.data.objects.new('soulroot', None); bl.S.collection.objects.link(s.o); s.o.parent = root; V, T, _, _ = marching_cubes(gaussian_filter(f, .8), level=0, spacing=(H,) * 3); V = V + LO; tk = lambda p: np.stack([p[..., 0] * K, (p[..., 2] - Z0) * K, -p[..., 1] * K], -1); s.mat = bodymat(); s.body = bl.mesh('soulbody', tk(V), T[:, ::-1], None, True, s.mat); s.body.parent = s.o; s.mats = [(s.mat, 1.0)]
        gr = np.stack(np.gradient(f, H), -1); q = lambda p: ((p - LO) / H).T; SD = lambda p: map_coordinates(f, q(p), order=1, mode='nearest')
        def GR(p): n = np.stack([map_coordinates(gr[..., i], q(p), order=1, mode='nearest') for i in range(3)], -1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        ce = V[T].mean(1); ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); s.st = []
        # нитки вздовж тіла: ледь закручений потік знизу вгору
        for k, (n, c0, c1, e, r) in enumerate(((430, (.36, .66, 1), (.78, .91, 1), 1.9, .00105), (150, (1, .72, .38), (1, .88, .62), 2.2, .0010))):
            pr = ar * (ce[:, 1] < 6) * np.clip((ce[:, 2] - 62) / 40, .02, 1) * np.where((ce[:, 2] > 146) & (ce[:, 1] < 1), .04, np.where(ce[:, 2] > 146, .4, 1)); p = ce[g.choice(len(ce), n, p=pr / pr.sum())]; L_ = g.uniform(18, 70, n); out = []; ph = g.normal(0, .22, n) + 1.7 * k
            for j in range(40):
                out.append(p.copy()); nn = GR(p); d = np.stack([np.sin(p[:, 2] * .050 + p[:, 0] * .05 + ph) * .50 + .14 * np.sin(p[:, 2] * .13 + p[:, 0] * .16 + ph * 2), np.cos(p[:, 2] * .055 + ph) * .3, np.ones(n)], 1); d -= nn * (d * nn).sum(1, keepdims=True); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-3); p = p + d * (L_ / 39)[:, None]; p = p + GR(p) * (.35 - SD(p))[:, None]
            mt = orb3.strandmat(f'soulf{k}', c0, c1, e, 0, 3.0); S_ = orb3.Strands(f'soulf{k}', n, 40, mt, s.o); u = np.linspace(0, 1, 40)[None]; A = tk(np.stack(out, 1)); fd = np.clip((A[..., 1] + .46) / .42, 0, 1) ** 1.3; S_.set(A, r * np.sin(math.pi * u) ** .6 * g.uniform(.5, 1.5, (n, 1)) * fd + 2e-5); s.mats.append((mt, .9))
        # волосся, що пливе вгору, і шлейф, у який переходять ноги
        def hair(n, m): i = g.choice(np.where((ce[:, 2] > 158) & (ce[:, 1] > -5.5 + (ce[:, 2] < 163) * 6))[0], n); return tk(ce[i])
        s.h = dict(n=420, R=hair(420, 0), L=.14 + .40 * g.random(420) ** 1.5, p=g.normal(0, .55, (420, 3)), a=g.normal(0, .06, (420, 2))); mt = orb3.strandmat('soulh', (.62, .82, 1), (.36, .60, 1), 1.5, 1.5, 2.0); s.h['S'] = orb3.Strands('soulh', 420, 36, mt, s.o); s.mats.append((mt, 1.0))
        n = 300; i = g.choice(np.where((ce[:, 2] > 58) & (ce[:, 2] < 100) & (np.abs(ce[:, 0]) < 20))[0], n); s.w = dict(n=n, R=tk(ce[i]), L=g.uniform(.25, .75, n), p=g.uniform(0, 6.28, (n, 3)), a=g.normal(0, 1, (n, 2)), r=g.uniform(.4, 1.5, n)); mt = orb3.strandmat('soulw', (.55, .78, 1), (1, .72, .40), 2.0, 1.1, 3.0); s.w['S'] = orb3.Strands('soulw', n, 44, mt, s.o); s.mats.append((mt, 1.6))
        import orb as O
        n = 420; s.sp = dict(S=orb3.Sparks('soulsp', n, O.emi('soulsp', (.78, .90, 1), 9), s.o), ph=g.random(n), T=g.uniform(3, 7, n), an=g.uniform(0, 6.28, n), r=g.uniform(.05, .52, n), z=g.uniform(-.6, .2, n), sz=.0032 * g.uniform(.3, 1.2, n)); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.011, location=(0, 0, 0)); s.hc = bpy.context.object; s.hc.parent = s.o; s.hc.location = (.012, .135, .075); s.hc.data.materials.append(O.emi('heart', (1, .84, .58), 9))
    def update(s, t, M, gain=1.0):
        s.o.matrix_local = M @ Matrix.Translation((0, .015 * math.sin(t * 1.25), 0)) @ Matrix.Rotation(.20 * math.sin(t * .55 + .4), 4, 'Y') @ Matrix.Rotation(.035 * math.sin(t * .8), 4, 'Z')
        for m, sp in s.mats: nd = m.node_tree.nodes; nd['TIME'].outputs[0].default_value = t * sp; nd['GAIN'].outputs[0].default_value = gain
        h = s.h; u = np.linspace(0, 1, 36)[None]; w = lambda p, k, v: np.sin(u * k - t * v + p[:, None]); L_ = h['L'][:, None]; R = h['R']; c0 = np.array([0, .455, 0]); O_ = R - c0; O_ = O_ / np.maximum(np.linalg.norm(O_, axis=1, keepdims=True), 1e-6); lift = .045 * (1 - np.exp(-u * 5)); fl = u ** 1.15      # від голови — назовні, далі за вітром (за шлейфом кулі)
        A = np.stack([R[:, 0:1] + O_[:, 0:1] * lift + L_ * fl * (.50 + .30 * u + h['a'][:, 0:1]) + .050 * u * w(h['p'][:, 0], 5.6, 1.9), R[:, 1:2] + O_[:, 1:2] * lift + L_ * fl * (.62 - .46 * u + h['a'][:, 1:2]) + .055 * u * w(h['p'][:, 1], 6.4, 1.6), R[:, 2:3] + O_[:, 2:3] * lift * .8 - L_ * fl * .45], -1); h['S'].set(A, .00085 * (1 - u) ** .8 + 2e-5)
        h = s.w; u = np.linspace(0, 1, 44)[None]; R = h['R']; ye = -.60 - .20 * h['L'][:, None]; q = (1 - u) ** 1.25; sw = np.sin(2.6 * u - t * .9 + .5) * u ** 1.3; A = np.stack([R[:, 0:1] * q + .13 * sw + .16 * u ** 2.2 + .022 * u * h['a'][:, 0:1] + .014 * np.sin(math.pi * u) * np.sin(u * 8 - t * 2 + h['p'][:, 0:1] * .3), R[:, 1:2] + (ye - R[:, 1:2]) * u ** .9, R[:, 2:3] * q - .20 * u ** 1.4 + .03 * u * h['a'][:, 1:2]], -1); h['S'].set(A, .0011 * h['r'][:, None] * np.sin(math.pi * np.clip(u * .96 + .04, 0, 1)) ** .7 + 2e-5)      # шлейф із ніг: сходиться в одну стрічку світла
        h = s.sp; a = (h['ph'] + t / h['T']) % 1; an = h['an'] + .5 * t * .4; rr = h['r'] * (1 - .35 * a); h['S'].set(np.stack([rr * np.cos(an), h['z'] + .62 * a, rr * np.sin(an) * .6], 1), h['sz'] * np.sin(math.pi * a)); s.hc.scale = (1 + .10 * math.sin(t * 5.2),) * 3
def cosmos():
    """маленький всесвіт за постаттю: темна туманність і зорі -> work/birthvideo/cosmos.png"""
    import cv2; o = os.path.join('work', 'birthvideo', 'cosmos.png'); n = 1024; g = np.random.default_rng(11); yy, xx = np.mgrid[:n, :n] / n - .5; r = np.hypot(xx, yy); fb = lambda s: (lambda a: a / a.std())(sum(cv2.resize(np.random.default_rng(s + k).standard_normal((3 * 2 ** k + 2,) * 2).astype(F), (n, n), interpolation=cv2.INTER_CUBIC) * .6 ** k for k in range(7)))
    a, b = np.clip(.5 + .42 * fb(3), 0, 2) ** 2, np.clip(.3 + .5 * fb(40), 0, 2) ** 2; im = a[..., None] * np.array([.010, .022, .075]) + b[..., None] * np.array([.045, .012, .060]) + (np.exp(-(r / .20) ** 2) * .055)[..., None] * np.array([.35, .62, 1.0]) + np.array([.002, .003, .010])
    st = np.zeros((n, n), F); i = g.integers(0, n, (900, 2)); st[i[:, 0], i[:, 1]] = g.pareto(1.6, 900) * .5 + .15; st = cv2.GaussianBlur(np.clip(st, 0, 9), (0, 0), 1.1) * 4; im = im + st[..., None] * np.array([.8, .9, 1.0]); cv2.imwrite(o, (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]); return o

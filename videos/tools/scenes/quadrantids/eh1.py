# Астероїд 2003 EH1 — згасла комета (Blender): python3 scenes/quadrantids/eh1.py out.exr spp res% [far|near] [n]   (форма й рельєф — художні; зразок вигляду — знімки Бенну й Рюгу)
import os, sys, math, numpy as np, numba as nb
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'events2026', 'd3'), ('.',))]
import bpy, bl
@nb.njit(inline='always', fastmath=True)
def hs(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 16)) * 2246822519) & 0xffffffff; return ((h ^ (h >> 15)) & 0xffffff) / 16777215.0
@nb.njit(inline='always', fastmath=True)
def vn(x, y, z, s):
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); a, b, c = x - i, y - j, z - k; a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10); c = c * c * c * (c * (c * 6 - 15) + 10)
    def_ = 0.0
    for p in range(2):
        for q in range(2):
            for r in range(2): def_ += hs(i + p, j + q, k + r, s) * (a if p else 1 - a) * (b if q else 1 - b) * (c if r else 1 - c)
    return def_
@nb.njit(inline='always', fastmath=True)
def fbm(x, y, z, o, s, g=.5):
    v = 0.0; a = 1.0; t = 0.0
    for k in range(o): v += a * vn(x, y, z, s + k * 7); t += a; a *= g; x, y, z = x * 1.62 + z * 1.21 + 3.1, y * 2.02 + 1.7, z * 1.62 - x * 1.21 + 9.2
    return v / t
@nb.njit(inline='always', fastmath=True)
def sst(a, b, x): x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)
@nb.njit(parallel=True, fastmath=True)
def shape(P, C, A, D, R, M):
    """радіус R і маска осипу M: загальна форма -> кратери (зі стертими валами) -> урвища -> брукована дрібнота; у низинах — гладенький пил"""
    for n in nb.prange(len(P)):
        x, y, z = P[n]; w1 = fbm(x * 1.4, y * 1.4, z * 1.4, 4, 11) - .5; w2 = fbm(x * 1.4 + 5, y * 1.4, z * 1.4, 4, 12) - .5; X, Y, Z = x + .5 * w1, y + .5 * w2, z + .4 * (w1 - w2)
        r = 1 + .36 * (fbm(X * 1.05 + 4, Y * 1.05, Z * 1.05, 3, 3) - .5) - .13 * math.exp(-((X - .22) / .26) ** 2) * sst(-.9, .5, z)
        cr = 0.0
        for k in range(len(A)):
            c = x * C[k, 0] + y * C[k, 1] + z * C[k, 2]
            if c < math.cos(min(3.1, 1.7 * A[k])): continue
            d = math.acos(min(1.0, c)) / A[k] * (1 + .30 * (vn(x * 3 / A[k] ** .5, y * 3 / A[k] ** .5, z * 3 / A[k] ** .5, k) - .5)); cr += A[k] * D[k] * ((-(1 - d ** 2.2) if d < 1 else 0.0) + .26 * math.exp(-((d - 1.04) / .24) ** 2))
        r += cr; q = fbm(X * 2.6 + 1, Y * 2.6, Z * 2.6, 5, 31); rg = 1 - abs(2 * q - 1); cl = fbm(X * 3.7, Y * 3.7 + 2, Z * 3.7, 6, 51, .55); st = cl * 9; fr = st - math.floor(st); ter = (math.floor(st) + sst(.30, .70, fr)) / 9      # уступи
        r += .085 * (rg ** 2.5 - .35) + .11 * (.45 * cl + .55 * ter - .5); m = sst(.50, .36, fbm(X * 2.1 + 8, Y * 2.1, Z * 2.1, 4, 71) + .9 * cr); M[n] = m      # m=1 — пилова рівнина
        rough = 1 - .82 * m; f1 = fbm(x * 11, y * 11, z * 11, 6, 91, .56) - .5; f2 = abs(2 * fbm(x * 23, y * 23, z * 23, 5, 101, .55) - 1); f3 = fbm(x * 70, y * 70, z * 70, 5, 121, .6) - .5
        R[n] = r + rough * (.062 * f1 - .016 * f2) + (.35 + .65 * rough) * .0085 * f3
def ico(n):
    u = np.tan(np.linspace(-1, 1, n) * math.pi / 4); A, B = np.meshgrid(u, u, indexing='ij'); o = np.ones_like(A); V, F = [], []
    for k, (x, y, z) in enumerate(((o, A, B), (-o, B, A), (B, o, A), (A, -o, B), (A, B, o), (B, A, -o))): p = np.stack([x, y, z], -1).reshape(-1, 3); V.append(p / np.linalg.norm(p, axis=1, keepdims=True)); F.append(bl.grid_faces(n, n) + k * n * n)
    return np.concatenate(V), np.concatenate(F)
@nb.njit(parallel=True)
def fbv(P, f, o, s):
    r = np.empty(len(P))
    for i in nb.prange(len(P)): r[i] = fbm(P[i, 0] * f, P[i, 1] * f, P[i, 2] * f, o, s, .55)
    return r
AX = np.array([1.38, 1.02, 1.00])
def rock_mat(name, k=1.0):
    m = bl.mat(name, (.05, .046, .043), .96); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .12; tc = bl.node(m, 'ShaderNodeTexCoord'); vec = tc.outputs['Object']; L = lambda a, c: bl.link(m, a, c)
    def noise(s, d, r): n = bl.node(m, 'ShaderNodeTexNoise', Scale=s, Detail=d, Roughness=r); L(vec, n.inputs['Vector']); return n.outputs[0]
    cr = bl.node(m, 'ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .30; e[0].color = (.030, .028, .027, 1); e[1].position = .72; e[1].color = (.088, .078, .068, 1); q = e.new(.52); q.color = (.052, .047, .043, 1); L(noise(3.4 * k, 12.0, .68), cr.inputs[0])
    oi = bl.node(m, 'ShaderNodeObjectInfo'); mr = bl.node(m, 'ShaderNodeMapRange'); mr.inputs[3].default_value = .62; mr.inputs[4].default_value = 1.75; L(oi.outputs['Random'], mr.inputs[0]); hv = bl.node(m, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); hv.inputs[0].default_value = 1; L(cr.outputs[0], hv.inputs[6])
    if name == 'b': L(mr.outputs[0], hv.inputs[7])
    else: hv.inputs[7].default_value = (1, 1, 1, 1)
    L(hv.outputs[2], b.inputs['Base Color']); h1 = bl.node(m, 'ShaderNodeBump', Strength=.85, Distance=.010 if name == 'r' else .10); L(noise(55.0 * k if name == 'r' else 4.0, 13.0, .74), h1.inputs['Height']); h2 = bl.node(m, 'ShaderNodeBump', Strength=.7, Distance=.0035 if name == 'r' else .035); L(noise(260.0 if name == 'r' else 17.0, 8.0, .7), h2.inputs['Height']); L(h1.outputs[0], h2.inputs['Normal']); L(h2.outputs[0], b.inputs['Normal']); return m
def build(n=1300, nb_=70000):
    g = np.random.default_rng(12); P, F = ico(n); K = 520; C = g.normal(size=(K, 3)); C /= np.linalg.norm(C, axis=1, keepdims=True); A = np.minimum(.020 * g.random(K) ** -.60, .24); D = g.uniform(.10, .30, K) * np.where(A > .25, .75, 1); big = ((-.30, -.90, .34, .27, .30), (.50, -.84, .02, .20, .30), (.22, -.66, .70, .15, .28), (-.74, -.62, -.18, .14, .28), (.06, -.95, -.30, .115, .28), (.75, -.55, .36, .10, .28))
    for k, (x, y, z, a, d) in enumerate(big): C[k] = np.array([x, y, z]) / math.sqrt(x * x + y * y + z * z); A[k] = a; D[k] = d
    R = np.empty(len(P)); M = np.empty(len(P)); shape(P, C, A, D, R, M)
    R = .12 + .88 * R; tp = 1 - .15 * P[:, :1] - .05 * P[:, :1] ** 2; V = P * R[:, None] * AX * np.concatenate([np.ones_like(tp), tp, tp], 1); m = rock_mat('r'); o = bl.mesh('eh1', V, F, None, True, m); mb = rock_mat('b'); Pb, Fb = ico(18); src = []
    for k in range(16):      # кутасті брили: площини сколу + нерівності
        q = Pb * (1 + .55 * (fbv(Pb + k * 7.0, 1.3, 3, 60 + k) - .5))[:, None]
        for _ in range(12): nn = g.normal(size=3); nn /= np.linalg.norm(nn); q = q - np.maximum(q @ nn - g.uniform(.50, .82), 0)[:, None] * nn
        q = q * (1 + .16 * (fbv(Pb + k * 3.0, 5.0, 4, 90 + k) - .5))[:, None]; s = bl.mesh('b', q, Fb, None, False, mb); s.location = (0, 900, 0); src.append(s.data)
    dens = (.10 + .90 * fbv(P[::7], 4.0, 4, 301) ** 2 * 2.2) * (1 - .55 * M[::7]); idx = np.arange(len(P))[::7]; pick = g.choice(idx, nb_, p=dens / dens.sum()); S = np.minimum(.0034 * (1 - g.random(nb_)) ** -.47, .070); nrm_ = P[pick] / AX; nrm_ /= np.linalg.norm(nrm_, axis=1, keepdims=True); col = bl.S.collection.objects
    for i, s, nn in zip(pick, S, nrm_):
        if V[i][1] > .75 and s < .02: continue      # невидимий бік
        q = bpy.data.objects.new('i', src[g.integers(16)]); col.link(q); sq = g.uniform(.55, .95); q.location = V[i] + nn * s * g.uniform(-.28, .22); q.scale = (s, s * g.uniform(.65, 1), s * sq); q.rotation_euler = g.uniform(0, 6.28, 3)
    return o, V
def light(): bl.sun((-.74, -.50, .50), 9.0, (1, .955, .89), .5); bl.sun((.75, -.30, -.5), .10, (.50, .64, 1), 60)
VIEW = dict(far=((.10, -7.9, .55), (0, 1, -.105), (.42, 0, 1), 43), near=((-1.05, -2.55, 1.30), (.42, 1, -.52), (.10, 0, 1), 52))
if __name__ == '__main__':
    if sys.argv[1] == 'anim':      # eh1.py anim t0 t1 spp res% [крок] -> work/quadrantids/exr/ast/f_%05d.exr
        import qcam as Q; a = sys.argv; D = os.path.join(HERE, '..', '..', 'work', 'quadrantids', 'exr', 'ast'); os.makedirs(D, exist_ok=True); P = lambda f: os.path.join(os.path.abspath(D), f'f_{f:05d}.exr'); fr = [f for f in range(int(round(float(a[2]) * 30)), int(round(float(a[3]) * 30)) + 1, int(a[6]) if len(a) > 6 else 1) if not os.path.exists(P(f))]
        if fr:
            bl.init(int(a[4]), int(a[5])); build(1400); light()
            for f in fr: bl.setcam(*Q.cam_ast(f / 30)); bl.S.render.filepath = P(f) + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(P(f) + '.part.exr', P(f))
    else:
        v = sys.argv[4] if len(sys.argv) > 4 else 'far'; bl.init(int(sys.argv[2]), int(sys.argv[3])); build(int(sys.argv[5]) if len(sys.argv) > 5 else 1300); light(); base = os.path.abspath(sys.argv[1])
        for k in v.split(','): bl.setcam(*VIEW[k]); bl.S.render.filepath = base.replace('.exr', f'_{k}.exr'); bpy.ops.render.render(write_still=True)

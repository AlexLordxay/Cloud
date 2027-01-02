# Костюм охолодження: біле трико під скафандром і тонкі трубки з холодною водою (умовна 3D-схема). Тіло — згладжене об'ємне поле довкола суглобів моделі
import os, sys, json, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'birthstar'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'))]
import bpy, bl
from folk import mesh as sdf, smin
def joints(js): J = json.load(open(js.replace('.json', '_j.json'))); return {k: np.array([v[0], -v[2], v[1]]) for k, v in J.items()}
def build(root, js):
    J = joints(js); cap = []
    def c(a, b, ra, rb): cap.append((np.array(a, float), np.array(b, float), ra, rb))
    sL, sR, hL, hR = J['shoulderL'], J['shoulderR'], J['hipL'], J['hipR']; mid = (sL + sR) / 2; hip = (hL + hR) / 2; up = mid - hip
    for a, b in ((.70, .30),): c(hip + up * .28 + (sL - sR) * .0, mid - up * .16, .128, .150)
    c(hip + (hL - hip) * .35, hip + (hR - hip) * .35, .118, .118); c(hip + up * .10, hip + up * .4, .122, .120); c(mid + (sL - mid) * .55 - up * .10, mid + (sR - mid) * .55 - up * .10, .112, .112); c(mid, mid + up * .22, .062, .056)
    limbs = []
    for s in 'LR':
        a, e, w = J['shoulder' + s], J['elbow' + s], J['wrist' + s]; c(mid + (a - mid) * .7 - up * .05, a, .075, .070); c(a, e, .062, .048); c(e, w, .047, .034); limbs.append(([a, e, w], [.062, .048, .034], 6.0))
        a, e, w = J['hip' + s], J['knee' + s], J['ankle' + s]; c(a, e, .092, .062); c(e, w, .060, .042); limbs.append(([a, e, w], [.092, .061, .042], 7.0))
    def f(P):
        d = None
        for a, b, ra, rb in cap:
            ab = b - a; L = float(ab @ ab) + 1e-9; h = np.clip(sum((P[i] - a[i]) * ab[i] for i in range(3)) / L, 0, 1); q = np.sqrt(sum((P[i] - a[i] - ab[i] * h) ** 2 for i in range(3))) - (ra + (rb - ra) * h); d = q if d is None else smin(d, q, .055)
        return d
    A = np.array([x for a, b, _, _ in cap for x in (a, b)]); v, t = sdf(f, A.min(0) - .17, A.max(0) + .17, .009); m = bl.mat('triko', (.66, .69, .74), .85); nz = bl.node(m, 'ShaderNodeTexNoise', Scale=420.0, Detail=3.0); tc = bl.node(m, 'ShaderNodeTexCoord'); bl.link(m, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(m, 'ShaderNodeBump', Strength=.35, Distance=.002); bl.link(m, nz.outputs[0], bp.inputs['Height']); bl.link(m, bp.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Normal']); o = bl.mesh('body_in', v, t, None, True, m); o.parent = root
    # трубки: змійка навколо рук і ніг, уздовж тулуба — паралельні петлі; кожну точку притягнуто до поверхні тіла
    def snap(Q, off=.0035):
        Q = np.array(Q, float)
        for _ in range(7):
            e = 1e-3; P = [Q[:, i] for i in range(3)]; d = f(P); G = np.stack([(f([P[j] + (e if j == i else 0) for j in range(3)]) - d) / e for i in range(3)], 1); G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-9; Q = Q - G * (d - off)[:, None]
        return Q
    T = []
    for (pts, rad, turns) in limbs:
        a, e, w = pts; u = np.linspace(.03, .97, 900); C = np.where(u[:, None] < .5, a + (e - a) * (u[:, None] * 2), e + (w - e) * (u[:, None] * 2 - 1)); ax = w - a; ax /= np.linalg.norm(ax); x = np.cross(ax, (0, 0, 1.) if abs(ax[2]) < .8 else (0, 1., 0)); x /= np.linalg.norm(x); y = np.cross(ax, x)
        for ph in (0, math.pi): an = ph + u * turns * 2 * math.pi; T.append(snap(C + .12 * (np.cos(an)[:, None] * x + np.sin(an)[:, None] * y)))
    ex = (sL - sR); ex /= np.linalg.norm(ex); uz = up / np.linalg.norm(up); ey = np.cross(uz, ex); H = np.linalg.norm(up)
    for side in (1, -1):
        for lr in (1, -1):
            n = 7; P = []
            for i in range(n):
                xx = lr * (.014 + i * .0195); z = np.linspace(.02, .90 - .05 * (i > 4), 60); z = z if i % 2 == 0 else z[::-1]; P += [hip + uz * H * q + ex * xx + ey * side * .22 for q in z]
            P = np.array(P); k = np.linspace(0, 1, 9); k = np.exp(-np.linspace(-2, 2, 9) ** 2); k /= k.sum(); P = np.stack([np.convolve(np.pad(P[:, i], 4, 'edge'), k, 'valid') for i in range(3)], 1); T.append(snap(P))
    w = bl.mat('voda', (.02, .30, .75), .12); b = w.node_tree.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = .7; at = bl.node(w, 'ShaderNodeAttribute', attribute_name='s'); ad = bl.node(w, 'ShaderNodeMath', operation='ADD'); ad.name = 'FLOW'; bl.link(w, at.outputs['Fac'], ad.inputs[0]); wv = bl.node(w, 'ShaderNodeMath', operation='SINE'); ml = bl.node(w, 'ShaderNodeMath', operation='MULTIPLY'); ml.inputs[1].default_value = 62.0; bl.link(w, ad.outputs[0], ml.inputs[0]); bl.link(w, ml.outputs[0], wv.inputs[0]); mr = bl.node(w, 'ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[3].default_value = .0; mr.inputs[4].default_value = 1; bl.link(w, wv.outputs[0], mr.inputs[0]); mx = bl.node(w, 'ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = (.01, .16, .55, 1); mx.inputs[7].default_value = (.10, .55, .95, 1); bl.link(w, mr.outputs[0], mx.inputs[0]); bl.link(w, mx.outputs[2], b.inputs['Base Color']); bl.link(w, mx.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .22
    for P in T:
        g = np.gradient(P, axis=0); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9; n0 = np.cross(g, (.3, .5, .81)); n0 /= np.linalg.norm(n0, axis=1, keepdims=True) + 1e-9; b0 = np.cross(g, n0); a = np.arange(8) / 8 * 2 * np.pi; V = P[:, None] + .0046 * (np.cos(a)[None, :, None] * n0[:, None] + np.sin(a)[None, :, None] * b0[:, None]); o = bl.mesh('tr', V.reshape(-1, 3), bl.grid_faces(len(P), 8, True), None, True, w); at = o.data.attributes.new('s', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.repeat(s, 8).astype(np.float32)); o.parent = root
def flow(t): bpy.data.materials['voda'].node_tree.nodes['FLOW'].inputs[1].default_value = -.16 * t

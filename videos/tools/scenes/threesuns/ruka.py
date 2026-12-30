# Рука в плетеній рукавичці проти Сонця: 1) пальці розчепірено — 22° від великого пальця до мізинця; 2) долоня затуляє Сонце. SDF -> сітка -> Cycles
#   python3 scenes/threesuns/ruka.py <spp> <res%> -> work/threesuns/ruk{1,2}_{sky,sun}.exr (прозоре тло)
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'birthstar'), ('..', 'newyear2027'), ('..', 'quadrantids'), ('..', 'events2026', 'd3'), ('.',))]
import bpy, bl, ridge as R, tcam as T
from folk import mesh as sdf, cap, ell, smin, N as Noise, folds
K = os.path.join(HERE, '..', '..', 'work', 'threesuns')
# права рука тильним боком до нас; x — праворуч, z — угору, y — від нас; сантиметри
def fingers(p):
    if p == 1: A = (-88, 118, 97, 79, 47); L = (6.6, 7.4, 8.0, 7.6, 6.2); return [((-3.9, 0, -1.6), 156, 7.6, 1.36), ((-2.75, 0, 4.1), 112, 7.7, 1.16), ((-.75, 0, 4.7), 95, 8.4, 1.20), ((1.4, 0, 4.2), 76, 7.8, 1.15), ((3.2, 0, 2.8), 45, 7.4, 1.02)]
    return [((-3.6, .5, -1.8), 118, 6.4, 1.34), ((-2.75, 0, 4.2), 96, 7.6, 1.15), ((-.85, 0, 4.7), 91, 8.3, 1.18), ((1.10, 0, 4.3), 87, 7.7, 1.13), ((2.95, 0, 3.2), 81, 6.4, 1.0)]
def hand(p):
    n = Noise(8)
    def f(P):
        x, y, z = P; d = cap(P, (-1.7, 0, -1.9), (-1.75, 0, 3.0), 2.2, 2.15, (1, .56, 1)); d = smin(d, cap(P, (1.35, 0, -2.0), (1.75, 0, 2.6), 2.2, 2.05, (1, .54, 1)), 1.1); d = smin(d, cap(P, (0, .1, -5.2), (0, 0, -2.6), 2.75, 2.7, (1, .72, 1)), 1.2)
        for (b, a, L, r) in fingers(p):
            u = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))]); b = np.array(b); q = b + u * L * .46 + np.array([0, .30, 0]); e = b + u * L + np.array([0, 1.25, 0]); g = smin(cap(P, b, q, r * 1.02, r * .97, (1, .92, 1)), cap(P, q, e, r * .97, r * .84, (1, .92, 1)), .25); d = smin(d, g, .80)
        nw = np.sin(x * 2 * math.pi / .34) * np.sin(z * 2 * math.pi / .27 + .9 * np.sin(x * 2 * math.pi / .34)); d = d - .050 * nw + .070 * n(P, (.7, .7, .9)) + .17 * np.clip(np.abs(n(P, (.35, .35, .6), 1)) - .9, -.6, 1); return np.maximum(d, -6.3 - z)
    return f
def cuff(P): x, y, z = P; r = np.sqrt((x / 1.0) ** 2 + (y / .74) ** 2); d = np.maximum(r - (3.05 + .10 * np.clip(-z - 6, 0, 4)), np.abs(z + 8.0) - 2.6); d = np.maximum(d, -(r - 2.2)); a = np.arctan2(x, y / .74); return d * .85 - .09 * np.sin(a * 34)
def sleeve(P):
    n = Noise(5); x, y, z = P; q = np.abs(np.sin((z + 10.2) * math.pi / 4.6 + .25 * n(P, (.12, .12, .08), 2))); r = np.sqrt((x / 1.0) ** 2 + (y / .80) ** 2); d = np.maximum(r - (4.3 + .075 * np.clip(-z - 10, 0, 40) + .55 * q ** .55), z + 9.8); return np.maximum(d, -(r - 3.4)) * .8 + folds(P, n, .10, (.45, .45, .8))
def mats():
    w = bl.mat('knit', (.060, .062, .072), .95); nz = bl.node(w, 'ShaderNodeTexNoise', Scale=5.0, Detail=8.0, Roughness=.8); tc = bl.node(w, 'ShaderNodeTexCoord'); bl.link(w, tc.outputs['Object'], nz.inputs['Vector']); bp = bl.node(w, 'ShaderNodeBump', Strength=.7, Distance=.10); bl.link(w, nz.outputs[0], bp.inputs['Height']); bl.link(w, bp.outputs[0], w.node_tree.nodes['Principled BSDF'].inputs['Normal']); b = w.node_tree.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value = .8; b.inputs['Sheen Roughness'].default_value = .45; j = bl.mat('jac', (.045, .060, .050), .62); return w, j
def fuzz(m, V_, F_, n=60000, seed=2):
    """ворс вовни: коротенькі волоски, що світяться проти Сонця"""
    g = np.random.default_rng(seed); i = g.integers(0, len(F_), n); a, b, c = V_[F_[i, 0]], V_[F_[i, 1]], V_[F_[i, 2]]; N_ = np.cross(b - a, c - a); N_ /= np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-9); p = (a + b + c) / 3; d = N_ + g.normal(0, .75, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); L = g.uniform(.10, .42, n)[:, None]; s = np.cross(d, g.normal(0, 1, (n, 3))); s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9); w = .011; V = np.stack([p - s * w, p + s * w, p + d * L], 1).reshape(-1, 3); return bl.mesh('fz', V, np.arange(3 * n).reshape(-1, 3), None, False, m)
if __name__ == '__main__':
    os.makedirs(K, exist_ok=True); spp, res = int(sys.argv[1]), int(sys.argv[2]); bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 5; r = S.render; r.resolution_x, r.resolution_y = 1400, 3400; w, j = mats(); R.passes()
    sl = sdf(sleeve, (-10, -8.5, -47), (10, 8.5, -9.5), .17); cf = sdf(cuff, (-4.2, -3.4, -10.9), (4.2, 3.4, -5.1), .060)
    for p in (1, 2):
        O = []; v, t = sdf(hand(p), (-12.5, -2.6, -6.6), (11.5, 3.4, 15.4), .060); O += [bl.mesh('h', v, t, None, True, w), fuzz(w, v, t), bl.mesh('c', cf[0], cf[1], None, True, w), fuzz(w, cf[0], cf[1], 7000, 3), bl.mesh('s', sl[0], sl[1], None, True, j)]; bl.setcam((0, -62.0, 0), (0, 1, 0), (0, 0, 1), T.RUK)
        for q in ('sun', 'sky'):
            s = None
            if q == 'sky': bl.bg(1, 1, 1, 1.0)
            else: bl.bg(0, 0, 0, 0.0); s = bl.sun((-.18 if p == 1 else 0.0, 1.0, .02), math.pi, (1, 1, 1), 2.0)
            R.shot(os.path.join(K, os.environ.get('LO', ''), f'ruk{p}_{q}.exr')); s and bpy.data.objects.remove(s)
        [bpy.data.objects.remove(o) for o in O]; print('OK', p, flush=True)

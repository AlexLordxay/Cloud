# Двоє людей у зимовому одязі (вид зі спини): тіла — поля відстаней (SDF) із м'яким злиттям, складки й стібки пуховика -> сітка (marching cubes)
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates, gaussian_filter
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def cap(P, a, b, ra, rb, s=(1, 1, 1)):
    s = np.array(s); a, b = np.array(a) / s, np.array(b) / s; p = P / s[:, None, None, None]; d = b - a; t = np.clip(sum((p[i] - a[i]) * d[i] for i in range(3)) / max(d @ d, 1e-12), 0, 1); return (np.sqrt(sum((p[i] - a[i] - d[i] * t) ** 2 for i in range(3))) - (ra + (rb - ra) * t)) * s.min()
def ell(P, c, r): r = np.array(r); q = np.sqrt(sum(((P[i] - c[i]) / r[i]) ** 2 for i in range(3))); return (q - 1) * r.min() * .9
def box(P, c, h, r): q = [np.abs(P[i] - c[i]) - h[i] + r for i in range(3)]; return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
class N:
    def __init__(s, seed): s.g = [gaussian_filter(np.random.default_rng(seed + i).standard_normal((48,) * 3), 1.0, mode='wrap') for i in range(3)]; s.g = [v / v.std() for v in s.g]
    def __call__(s, P, f, i=0): return map_coordinates(s.g[i], [(P[j] * f[j]).ravel() % 47 for j in range(3)], order=1, mode='wrap').reshape(P[0].shape)
def mesh(f, lo, hi, st): ax = [np.arange(l, h + st, st) for l, h in zip(lo, hi)]; P = np.stack(np.meshgrid(*ax, indexing='ij')); v, t, _, _ = marching_cubes(f(P).astype(np.float32), 0.0, spacing=(st,) * 3); return v + np.array(lo), t[:, ::-1]
def folds(P, n, a, f=(20, 20, 46)): return a * (np.abs(n(P, f)) - .8) + a * .5 * n(P, (60, 60, 90), 1)
def adult(st=.0045):
    """1 — зріст; x — праворуч, y — уперед, z — угору"""
    n = N(3); O = {}
    def coat(P):
        x, y, z = P; t = cap(P, (.004, 0, .50), (0, 0, .73), .112, .108, (1.06, .74, 1)); t = smin(t, cap(P, (-.082, -.004, .768), (.082, -.004, .768), .052, .052, (1, .95, 1)), .05); t = smin(t, cap(P, (-.04, .0, .815), (.04, .0, .815), .046, .046), .035)
        q = np.abs(np.sin(z * np.pi / .043 + .35 * n(P, (9, 9, 5), 2))); t -= .0075 * q ** .5 - .004; ar = 1e3
        for sd, el, wr in ((1, (.158, -.022, .632), (.147, .028, .497)), (-1, (-.160, -.018, .634), (-.158, .022, .497))): a = smin(cap(P, (sd * .116, -.004, .775), el, .046, .040), cap(P, el, wr, .040, .034), .02); a -= .0055 * np.abs(np.sin((z + .35 * np.abs(x)) * np.pi / .037)) ** .5 - .003; ar = np.minimum(ar, a)
        t = smin(t, ar, .016) + folds(P, n, .0022); t = np.maximum(t, .452 + .010 * np.sin(x * 21 + 1) - z); return t
    def hood(P): x, y, z = P; return smin(cap(P, (-.050, -.052, .822), (.050, -.052, .822), .036, .036), cap(P, (0, -.070, .800), (0, -.066, .775), .044, .026), .03) + folds(P, n, .0024, (30, 30, 30))
    def pants(P):
        d = 1e3
        for sd, kn, an in ((1, (.062, .024, .262), (.066, .004, .062)), (-1, (-.056, .004, .262), (-.062, -.012, .062))): d = np.minimum(d, smin(cap(P, (sd * .047, 0, .47), kn, .060, .046), cap(P, kn, an, .046, .043), .02))
        k = np.exp(-((P[2] - .085) / .05) ** 2) + .6 * np.exp(-((P[2] - .26) / .05) ** 2) + .25; return d + folds(P, n, .0048, (16, 16, 58)) * k
    def boots(P): d = 1e3; [None for _ in ()]; a = smin(cap(P, (.066, -.004, .075), (.067, -.010, .030), .040, .040), cap(P, (.067, -.010, .026), (.076, .078, .020), .036, .030), .015); b = smin(cap(P, (-.062, -.020, .075), (-.063, -.024, .030), .040, .040), cap(P, (-.063, -.024, .026), (-.078, .062, .020), .036, .030), .015); return np.maximum(np.minimum(a, b), -.004 - P[2])
    def head(P): return ell(P, (0, .004, .902), (.049, .058, .064))
    def hat(P):
        x, y, z = P; e = ell(P, (0, -.006, .925), (.056, .064, .074)); y2, z2 = y + .006, z - .925; pl = .40 * y2 + .91 * z2 + .020; e = np.maximum(e, -pl); a = np.arctan2(x, y2); rib = .0011 * np.sin(a * 52); rim = np.maximum(ell(P, (0, -.006, .925), (.0605, .0685, .078)), np.abs(pl - .016) - .016); return np.minimum(e, rim) + rib
    def pack(P):
        b = box(P, (.004, -.118, .655), (.080, .048, .112), .040); b = smin(b, box(P, (.004, -.166, .612), (.058, .022, .055), .020), .008); l = box(P, (.004, -.116, .757), (.076, .050, .024), .022); b = np.minimum(b, l); s = 1e3
        for sd in (1, -1): s = np.minimum(s, box(P, (.004 + sd * .046, -.168, .66), (.007, .005, .11), .003)); s = np.minimum(s, box(P, (sd * .088, -.118, .60), (.016, .030, .050), .014))
        s = np.minimum(s, cap(P, (-.020, -.090, .790), (.020, -.090, .790), .006, .006)); return np.minimum(b + folds(P, n, .0032, (18, 18, 24)), s)
    def glove(P): return np.minimum(smin(cap(P, (.147, .030, .492), (.146, .040, .452), .025, .023), cap(P, (.140, .045, .470), (.128, .055, .455), .011, .009), .01), smin(cap(P, (-.158, .024, .492), (-.158, .036, .450), .025, .023), cap(P, (-.150, .04, .470), (-.140, .05, .455), .011, .009), .01))
    B = {'coat': (coat, (-.25, -.14, .42), (.25, .14, .90)), 'hood': (hood, (-.12, -.16, .72), (.12, .04, .88)), 'pants': (pants, (-.16, -.12, .0), (.16, .12, .53)), 'boots': (boots, (-.16, -.12, -.01), (.16, .16, .14)), 'head': (head, (-.08, -.08, .82), (.08, .09, .98)), 'hat': (hat, (-.09, -.10, .84), (.09, .09, 1.03)), 'pack': (pack, (-.13, -.21, .51), (.13, -.04, .82)), 'glove': (glove, (-.21, -.03, .40), (.20, .10, .53))}
    return {k: mesh(f, a, b, st * (.55 if k in ('hat', 'glove', 'pack') else 1)) for k, (f, a, b) in B.items()}
def child(st=.0060):
    """дитина в комбінезоні з каптуром, правою рукою показує на небо, лівою тримається за дорослого"""
    n = N(9); AR = ((.128, .002, .735), (.196, .075, .800), (.236, .190, .930)); AL = ((-.122, 0, .728), (-.196, -.006, .640), (-.262, .012, .655))
    def suit(P):
        x, y, z = P; t = cap(P, (0, 0, .50), (0, 0, .67), .135, .122, (1.0, .82, 1)); t = smin(t, cap(P, (-.075, 0, .715), (.075, 0, .715), .062, .062), .06); q = np.abs(np.sin(z * np.pi / .066)); t -= .008 * q ** .5 - .004; w = np.exp(-((z - .475) / .014) ** 2) * .012; t += w
        for A, r in ((AR, (.058, .050, .043)), (AL, (.056, .049, .043))): t = smin(t, smin(cap(P, A[0], A[1], r[0], r[1]), cap(P, A[1], A[2], r[1], r[2]), .025), .022)
        for sd, kn, an in ((1, (.076, .010, .225), (.082, -.006, .070)), (-1, (-.070, .022, .225), (-.076, .010, .070))): t = smin(t, smin(cap(P, (sd * .060, 0, .43), kn, .086, .064), cap(P, kn, an, .064, .060), .03), .022)
        return t + folds(P, n, .0044, (14, 14, 40))
    def hood(P):
        x, y, z = P; d = smin(ell(P, (0, -.018, .888), (.098, .104, .108)), cap(P, (-.04, -.055, .775), (.04, -.055, .775), .052, .052), .05); return np.maximum(d, y - .055 - .35 * (z - .89)) + folds(P, n, .0034, (16, 16, 16))
    def pom(P): return ell(P, (0, .010, .885), (.074, .080, .086))
    def boots(P): a = smin(cap(P, (.082, -.008, .085), (.083, -.012, .036), .062, .056), cap(P, (.083, -.012, .034), (.092, .080, .030), .050, .043), .02); b = smin(cap(P, (-.076, .006, .085), (-.077, .002, .036), .062, .056), cap(P, (-.077, .002, .034), (-.090, .092, .030), .050, .043), .02); return np.maximum(np.minimum(a, b), -.004 - P[2])
    def mitt(P): a = smin(cap(P, AR[2], (.250, .232, .975), .036, .030), cap(P, (.226, .215, .950), (.210, .238, .972), .015, .012), .01); a = np.minimum(a, cap(P, (.250, .232, .975), (.262, .262, 1.008), .015, .011)); return np.minimum(a, cap(P, AL[2], (-.300, .018, .672), .036, .032))
    B = {'suit': (suit, (-.33, -.17, .03), (.31, .26, .99)), 'hood': (hood, (-.15, -.16, .68), (.15, .13, 1.03)), 'head': (pom, (-.10, -.10, .78), (.10, .11, .99)), 'boots': (boots, (-.17, -.10, -.01), (.17, .16, .17)), 'mitt': (mitt, (-.36, -.04, .60), (.30, .31, 1.04))}
    return {k: mesh(f, a, b, st * (.6 if k in ('mitt',) else 1)) for k, (f, a, b) in B.items()}

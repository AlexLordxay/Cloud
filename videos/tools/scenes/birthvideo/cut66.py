# Коротший монтаж (66,7 с з карткою): складається з готових кадрів версії 76 с (work/birthvideo/frames76) + нові стики й новий фінал.
#   python3 scenes/birthvideo/cut66.py f0 f1        кадри f0…f1-1 -> work/birthvideo/frames, lab
import json, math, os, sys, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rig as G
from rig import sm, ease
W = 'work/birthvideo'; F3 = np.float32
# сцена, перший кадр, зсув: кадр сцени (стара шкала t·30) = f − зсув
S = [('hook', 0, 0), ('sys', 124.5, 0), ('neptune', 583, 123), ('saturn', 670, 105), ('jupiter', 832, 57), ('mars', 928, -3), ('moon', 1015, -48), ('earth', 1108, -149), ('city', 1249, -329), ('house', 1489, 91), ('end', 2001, 0)]
XF = dict(sys=12, neptune=11.4, saturn=12.6, jupiter=12.6, mars=12.6, moon=12.6, earth=12.6, city=15, house=15); PL = ('neptune', 'saturn', 'jupiter', 'mars', 'moon', 'earth'); Z = 1.06; CARD, END = 1881, 2001
_k = 960 / math.tan(math.radians(G.FOV) / 2); _p = math.radians(G.PITCH); _f, _u = np.array([0, math.cos(_p), math.sin(_p)]), np.array([0, -math.sin(_p), math.cos(_p)])
def orbpx(tf): q, _ = G.orb(tf / 30); z = q @ _f; return np.array([540 + _k * q[0] / z, 960 - _k * (q @ _u) / z]), _k / z
OLD = {n: (G.START[n] * 30, G.SHOTS[[s[0] for s in G.SHOTS].index(n) + 1]) for n in PL}
def pure(n, tf): a, nx = OLD[n]; b = (43.0 if 0 else nx[1]) * 30; return a + G.XF[n] * 30 + 1.5 < tf < b - (G.XF.get(nx[0], .5)) * 30 - 2
def jpg(f): a = cv2.imread(f'{W}/frames76/f_{f:05d}.jpg'); assert a is not None, f; return a[..., ::-1].astype(F3) / 255
def lab(f): p = f'{W}/lab76/{f:05d}.json'; return json.load(open(p)) if os.path.exists(p) else {}
def place(i, f):
    """зсув і масштаб сцени-планети: біля стиків куля обох сцен сходиться в одну точку"""
    n, a, s = S[i]; p, r = orbpx(f - s); m, R = p, r
    for j, sg in ((i, -1), (i + 1, 1)):      # стик на початку / наприкінці
        fc = S[j][1]; o = S[i + sg]
        if o[0] not in PL or abs(f - fc) > 34: continue
        q, r2 = orbpx(f - o[2]); w = sm((f - fc + 34) / 68); w = w if sg > 0 else 1 - w; m = p + (q - p) * w; R = r + (r2 - r) * w
    k = R / r; A = np.array([[k * Z, 0, 540 + Z * (m[0] - k * p[0] - 540)], [0, k * Z, 960 + Z * (m[1] - k * p[1] - 960)]], F3); return A
def shot(F, i, f, L):
    import sysmap, cut12 as K, daycomp as DC
    n, a, s = S[i]; tf = f - s
    if n in ('hook', 'sys'):
        if f < 571: L.update(lab(f)); return jpg(f)
        return sysmap.shot(F, f / 30 - K.M0, L)
    if n in PL:
        F.LAB.clear()
        if pure(n, tf): im = jpg(tf + 180); l = lab(tf + 180)
        else: im = F.shot(n, tf / 30); l = dict(F.LAB)
        A = place(i, f)
        if 'city' in l: x, y = l['city']; L['city'] = (float(A[0, 0] * x + A[0, 2]), float(A[1, 1] * y + A[1, 2]))
        return cv2.warpAffine(np.ascontiguousarray(im), A, (1080, 1920), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if n == 'city':
        if 1594 <= tf <= 1802: L.update(lab(tf)); return jpg(tf)
        return K.city(F, tf / 30, L)
    t = tf / 30
    return DC.house2(F, t, L)
def frame(F, f):
    L = {}; i = max(k for k, s in enumerate(S[:-1]) if s[1] <= f)
    for j in (i, i + 1):
        if 0 < j < len(S) - 1 and abs(f - S[j][1]) < XF[S[j][0]] and f >= 571: x = XF[S[j][0]]; w = sm((f - S[j][1] + x) / (2 * x)); a = shot(F, j - 1, f, L); im = a * (1 - w) + shot(F, j, f, L) * w; return im, L
    return shot(F, i, f, L), L
if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2]); sys.argv = ['x', 'none']; import film as F; os.makedirs(W + '/frames', exist_ok=True); os.makedirs(W + '/lab', exist_ok=True)
    for f in range(a, b):
        p = f'{W}/frames/f_{f:05d}.jpg'
        if os.path.exists(p): continue
        im, L = frame(F, f); json.dump(L, open(f'{W}/lab/{f:05d}.json', 'w')); F.write(p, im, 96)
    print('ok', a, b)

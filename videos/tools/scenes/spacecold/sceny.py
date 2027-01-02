# Сцени відео «Справжній холод у космосі»: кожна функція (t, с) -> (готовий кадр 0…1, підписи)
import os, sys, math, glob, bisect, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'quadrantids'), ('.',))]
import tlo, karpaty as KP; from tlo import K, F3, ez; import eng as E; from eng import W, H; from look import rgba
MEM = {}; LST = {}; nz = KP.nz
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def post(im, t, **kw): q = dict(seed=int(t * 30), expo=1.1, bloom=.30, thr=.95, sat=1.08, vig=.25, grain=.006); q.update(kw); return E.post(im.astype(F3), **q)
def exr(p):
    if p not in MEM:
        if len(MEM) > 6: MEM.pop(next(iter(MEM)))
        MEM[p] = cv2.resize(np.nan_to_num(rgba(p)[0]).astype(F3), (W, H), interpolation=cv2.INTER_CUBIC)
    return MEM[p]
_d = None; FL = {}
def keys(shot, t):
    """кадр між двома рендерами: рух добудовується оптичним потоком"""
    global _d
    if shot not in LST: LST[shot] = sorted(int(os.path.basename(p)[2:7]) for p in glob.glob(os.path.join(K, 'exr', shot, 'f_?????.exr')))
    L = LST[shot]; f = min(max(t * 30, L[0]), L[-1]); i = max(0, bisect.bisect_right(L, f + 1e-6) - 1); a = L[i]; P = lambda n: os.path.join(K, 'exr', shot, f'f_{n:05d}.exr')
    if abs(f - a) < .02 or i + 1 >= len(L): return exr(P(a))
    b = L[i + 1]; w = (f - a) / (b - a); A, B = exr(P(a)), exr(P(b)); k = (shot, a)
    if k not in FL:
        FL.clear(); g = lambda q: cv2.resize((np.clip(q[..., :3].mean(-1) + (.22 * (1 - np.clip(q[..., 3], 0, 1)) if shot not in ('pult', 'kraplia') else 0), 0, 1.4) / 1.4) ** .5 * 255, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.uint8); _d = _d or cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); u, v = g(A), g(B); FL[k] = [cv2.GaussianBlur(cv2.resize(_d.calc(x, y, None), (W, H)) * 2, (0, 0), 2) for x, y in ((u, v), (v, u))]
    fa, fb = FL[k]; yy, xx = np.mgrid[:H, :W].astype(F3); r = lambda q, fl, s: cv2.remap(q, xx - fl[..., 0] * s, yy - fl[..., 1] * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return r(A, fa, w) * (1 - w) + r(B, fb, 1 - w) * w
def zem(shot, t):
    L = LST.setdefault('bg' + shot, sorted(int(os.path.basename(p)[2:7]) for p in glob.glob(os.path.join(K, 'bg', shot, 'f_?????.npy')))); f = round(t * 30)
    if not L: return tlo.bg(shot, t)
    return np.load(os.path.join(K, 'bg', shot, f'f_{min(max(f, L[0]), L[-1]):05d}.npy')).astype(F3)
def na(bg, a): al = np.clip(a[..., 3:], 0, 1); return bg * (1 - al) + a[..., :3]
def den(im, k=.5): im = im * k; return im / (1 + .30 * im)
def gachok(t): return post(na(zem('gachok', t), keys('gachok', t)), t, expo=1.16, bloom=.34, vig=.22), {}
def shlem(t): return post(na(den(zem('shlem', t)), keys('shlem', t) * F3((.86, .86, .86, 1))), t, thr=1.0), {}
def noch(t): return post(na(den(zem('noch', t), .5 + .5 * sm((t - 37.2) / 1.2)), keys('noch', t)), t, expo=1.08 + .25 * sm((t - 38) / 2)), {}
def podykh(t):
    im = na(den(zem('podykh', 40.85), .7), keys('podykh', t)); k = ez((t - 44.3) / 2.5); yy, xx = np.mgrid[:H, :W].astype(F3); r = np.hypot((xx - W / 2) / 700, (yy - H * .47) / 1100)      # «непритомніє»: зір звужується й темніє
    if k > 0: im = cv2.GaussianBlur(im.astype(F3), (0, 0), .3 + 9 * k); im = im * (np.clip(1 - (r - (1.25 - 1.05 * k)) / .45, 0, 1) ** 1.5 * (1 - .55 * k) * k + 1 - k)[..., None] if k < 1 else im * .25 * np.clip(1 - (r - .2) / .45, 0, 1)[..., None] ** 1.5
    return post(im, t), {}
def vody(t): return post(na(den(zem('vody', t)), keys('vody', t)), t, expo=1.06), {}
def termos(t): return post(na(zem('termos', t), keys('termos', t)), t, expo=1.22, bloom=.34), {}
def khurt(t): return post(KP.kadr(t, False, 1.0 + .07 * sm((t - 12.3) / 6.8)), t, expo=1.0, bloom=.26, thr=1.0, sat=1.12, vig=.24), {}
def nich(t): return post(KP.kadr(t, True, 1.075 - .07 * sm((t - 67) / 7.2)), t, expo=1.9, bloom=.26, thr=1.0, sat=1.10, vig=.24), {}
def pult(t):
    a = keys('pult', t)[..., :3]; return post(a * (1 + .02 * math.sin(t * 47) * math.sin(t * 31)), t, expo=1.06, bloom=.20, thr=1.05, sat=1.02, vig=.34), {}
def kraplia(t):
    a = keys('kraplia', t)[..., :3]; yy, xx = np.mgrid[:H, :W].astype(F3); x, y = xx / 210, (H - yy) / 210; act = sm((t - 55.3) / 1.2); n = nz(x * .8 + .4 * nz(x, y - 1.6 * t, 3, 71), y * .55 - 2.3 * t, 6, 81, .56); m = np.exp(-((xx - W / 2) / (330 + .35 * (H - yy))) ** 2) * np.clip((1290 - yy) / 260, 0, 1) * np.clip((yy + 250) / 900, 0, 1); S = cv2.GaussianBlur((np.clip((n - .47) * 3.2, 0, 1) * m * act * .50).astype(F3), (0, 0), 3)[..., None]; a = a * (1 - .7 * S) + F3((.55, .68, .82)) * S; return post(a, t, expo=1.0, bloom=.26, sat=1.05), {}
# ------------------------------------------------------------------ справжні фото NASA з об'ємом
def poly(P, h, w, blur): m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.array([(x * w, y * h) for x, y in P], np.int32)], 255); return cv2.GaussianBlur(m.astype(F3) / 255, (0, 0), blur)
def foto(name, x0, wd, polys, grad):
    if name not in MEM_F:
        a = cv2.imread(os.path.join(K, 'nasa', name + '.jpg'))[..., ::-1]; h, w = a.shape[:2]; a = a[:, int(x0 * w):int((x0 + wd) * w)]; a = cv2.resize(a, (1512, 2688), interpolation=cv2.INTER_AREA).astype(F3) / 255; h, w = 2688, 1512; yy = np.linspace(0, 1, h)[:, None]; D = np.repeat((grad[0] + grad[1] * np.clip((yy - .5) / .5, 0, 1) ** 1.5).astype(F3), w, 1)
        for P, z, b in polys: m = poly([((x - x0) / wd, y) for x, y in P], h, w, b); D = D * (1 - m) + z * m
        MEM_F[name] = a, D.astype(F3)
    return MEM_F[name]
MEM_F = {}
def ob(F, u, cx, cy, z0, z1, ax, ay, amp):
    """камера підлітає й зміщується: ближчі частини фото рухаються більше"""
    a, D = F; h, w = D.shape; z = z0 + (z1 - z0) * u; yy, xx = np.mgrid[:H, :W].astype(F3); X = (xx - W / 2) / W; Y = (yy - H / 2) / W; sx, sy = X, Y
    for _ in range(4): px = (cx + sx / z) * w; py = (cy * h / w + sy / z) * w; d = cv2.remap(D, px.astype(F3), py.astype(F3), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - .4; q = 1 + amp * 1.6 * d * (u - .5); sx = X / q - ax * amp * d * (u - .5); sy = Y / q - ay * amp * d * (u - .5)
    return cv2.remap(a, px.astype(F3), py.astype(F3), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def foto1(t):
    F = foto('S68-55391', .185, .572, [([(.60, 0), (1, 0), (1, 1), (.60, 1)], .30, 60), ([(.545, .02), (.60, .02), (.60, .99), (.545, .99)], .62, 14), ([(0, .53), (.50, .50), (.50, .58), (.40, .62), (.40, 1), (0, 1)], .66, 30), ([(.375, .33), (.44, .325), (.475, .38), (.52, .42), (.545, .55), (.52, .84), (.40, .84), (.385, .60), (.315, .56), (.325, .45), (.37, .40)], .88, 12)], (.05, .25)); u = (t - 47.0) / 3.4; im = np.clip(ob(F, u, .47, .52, 1.08, 1.34, .9, .2, .11), 0, 1) ** 2.2 * 1.5; return post(im, t, expo=1.0, bloom=.22, thr=.9, sat=1.05, vig=.34, grain=.010), {}
def foto2(t):
    F = foto('S69-33799', .03, .83, [([(.0, .24), (.18, .22), (.18, 1), (0, 1)], .62, 24), ([(.60, .18), (1, .14), (1, .95), (.60, .80)], .60, 18), ([(.19, .33), (.30, .32), (.34, .45), (.36, .62), (.34, .88), (.24, .88), (.19, .62)], .85, 12), ([(.42, .33), (.54, .33), (.62, .50), (.73, .66), (.66, .72), (.56, .68), (.57, .83), (.46, .83), (.44, .55)], .90, 12)], (.16, .55)); u = (t - 57.9) / 2.3; im = np.clip(ob(F, u, .47, .52, 1.06, 1.22, -.8, .1, .10), 0, 1) ** 2.2 * 1.35; return post(im * F3((1.03, 1.0, .95)), t, expo=1.0, bloom=.20, thr=.85, sat=1.0, vig=.32, grain=.012), {}
# ------------------------------------------------------------------ тепло: дві однакові руки очима тепловізора
PAL = np.array([(0, 0, 0), (.030, .008, .075), (.14, .015, .28), (.40, .03, .36), (.72, .09, .22), (.95, .28, .05), (1.0, .58, .06), (1.0, .86, .32), (1.0, .99, .88)], F3)
def pal(T): x = np.clip(T, 0, 1) * (len(PAL) - 1); i = np.minimum(x.astype(int), len(PAL) - 2); w = (x - i)[..., None]; return (PAL[i] * (1 - w) + PAL[i + 1] * w) ** 1.5 * 1.25
def teplo(t):
    a = keys('ruka', t); al = np.clip(a[..., 3], 0, 1); q = a[..., :3] / np.maximum(al, .05)[..., None]; yy, xx = np.mgrid[:H, :W].astype(F3); base = .99 - .52 * np.clip(q[..., 1], 0, 1) ** 1.25 - .34 * np.clip((q[..., 2] - .52) / .48, 0, 1) ** 1.3 - .25 * (1 - np.clip(q[..., 0], 0, 1)) * -.5 + .10 * (nz(xx / 150, yy / 150, 4, 21) - .5); s = ez((t - 27.35) / 1.1)
    def half(cool, ox, sc, amb=0.0):
        M = np.array([[sc, 0, W / 2 + ox - sc * W / 2], [0, sc, 985 - sc * 930]], F3); w = lambda z: cv2.warpAffine(z.astype(F3), M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0); return w(al), w((amb + (base - amb) * cool) * al)
    sc = 1.10 - .16 * s; kos = math.exp(-.050 * max(0, t - 28.4)); mor = math.exp(-.185 * max(0, t - 28.4))
    def bgd(c): return c + .035 * (nz(xx / 70, yy / 70, 3, 24) - .5)
    ar, Tr = half(kos, 270 * s, sc); glow = cv2.GaussianBlur(Tr, (0, 0), 34) * .17; R = pal(np.maximum(Tr + bgd(.045) * (1 - ar), glow + bgd(.045) * (1 - ar)))
    if s > 0:
        al_, Tl = half(mor, -270, sc, .17); sh = np.zeros_like(Tl)      # вітер зриває тепло праворуч-донизу
        for k in range(1, 9): sh = np.maximum(sh, cv2.warpAffine(Tl, np.array([[1, 0, 26 * k], [0, 1, 6 * k]], F3), (W, H)) * .74 ** k)
        sh = cv2.GaussianBlur(sh, (0, 0), 7) * np.clip((nz(xx / 210 - 5.2 * t, yy / 46 - 1.0 * t, 5, 44) - .34) * 2.6, 0, 1) * .62; cold = bgd(.155) + .10 * (nz(xx / 240 - 4.5 * t, yy / 80 - .8 * t, 5, 47) - .5); L = pal(np.maximum(Tl + cold * (1 - al_), sh * (1 - al_) + cold * (1 - al_))); sn = np.zeros((H, W), F3); g = np.random.default_rng(3); n = 420; l = g.uniform(8, 42, n); x = (g.uniform(0, 800, n) + l * 46 * t) % 800 - 60; y = (g.uniform(0, H + 100, n) + l * 12 * t) % (H + 100) - 50
        for i in range(n): cv2.line(sn, (int(x[i]), int(y[i])), (int(x[i] + l[i]), int(y[i] + l[i] * .26)), float(g.uniform(.2, .8)), 2 if l[i] > 28 else 1, cv2.LINE_AA)
        L = L * (1 - .7 * cv2.GaussianBlur(sn, (0, 0), 1)[..., None]) + F3((.02, .006, .06)) * cv2.GaussianBlur(sn, (0, 0), 1)[..., None]; e = W / 2 * s; m = np.clip((e - xx) / 1.5 + .5, 0, 1)[..., None]; im = L * m + R * (1 - m); im = im * (1 - np.exp(-((xx - e) / 2.6) ** 2) * (s > .01) * .9)[..., None]
    else: im = R
    return post(im, t, expo=1.0, bloom=.16, thr=.95, sat=1.0, vig=.20, grain=.014), {}

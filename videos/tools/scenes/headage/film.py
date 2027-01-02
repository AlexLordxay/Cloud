# «Твоя голова старша за ноги» — складання кадрів: film.py range t0 t1 -> work/headage/frames | film.py t1 t2 … -> work/headage/test
import os, sys, json, math, numpy as np, cv2
H_ = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(H_, *p)) for p in (('..', 'quadrantids'), ('..', 'threesuns'), ('.',))]
import OpenEXR, nebo as N, icam, gcam; from nebo import E, W, H, F3, memo, ease
from PIL import Image, ImageDraw, ImageFont
K = os.path.join(H_, '..', '..', 'work', 'headage'); XF = .40; sm = lambda a, b, t: ease((t - a) / (b - a))
def rd(p, al=False):
    c = OpenEXR.File(p, separate_channels=True).channels(); a = np.nan_to_num(np.stack([np.asarray(c[k].pixels, F3) for k in ('RGBA' if al else 'RGB')], -1)); return np.maximum(a, 0)
def fit(a, h=H): return a if a.shape[0] == h else np.maximum(cv2.resize(a, (W, h), interpolation=cv2.INTER_CUBIC), 0)
def seq(n, t, al=False):
    """кадр рендера; непарні — за оптичним потоком із двох сусідніх"""
    p = lambda f: os.path.join(K, 'exr', n, f'f_{f:05d}.exr'); f = int(round(t * 30))
    if os.path.exists(p(f)): return fit(rd(p(f), al))
    f0 = next(q for q in range(f - 1, f - 4, -1) if os.path.exists(p(q))); f1 = next((q for q in range(f + 1, f + 4) if os.path.exists(p(q))), None)
    if f1 is None: return fit(rd(p(f0), al))
    k = (f - f0) / (f1 - f0)
    a, b = np.minimum(rd(p(f0), al), 40), np.minimum(rd(p(f1), al), 40); g = lambda q: (np.clip(q[..., :3].mean(-1) / (1 + q[..., :3].mean(-1)) * 1.3, 0, 1) ** .45 * 255).astype(np.uint8); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); ga, gb = g(a), g(b); fw, bw = d.calc(ga, gb, None), d.calc(gb, ga, None); h, w = ga.shape; X, Y = np.meshgrid(np.arange(w, dtype=F3), np.arange(h, dtype=F3)); rm = lambda q, fl, k: cv2.remap(q, X - k * fl[..., 0], Y - k * fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return fit(np.maximum((1 - k) * rm(a, fw, k) + k * rm(b, bw, 1 - k), 0))
def prj(c, P): x, y, _ = E.project(c, np.array(P, float)); return [[round(float(a), 1), round(float(b), 1)] for a, b in zip(x, y)]
def vcam(t): import vcam as V; o, f, fv = V.cam(t); return E.cam_dir(o, f, (0, 0, 1), fv)
CL = [(.50, -.05, .235), (.50, -.05, 1.665)]
def grade(a, t, **k): return N.post(np.minimum(a, 40), t, **k)
def iskry(img, t, v=1.0):
    """іскри снігу в повітрі"""
    g = np.random.default_rng(5); n = 130; z = g.uniform(.4, 1.6, n); x = (g.random(n) * 1300 + (t - 6) * 34 * z + 26 * np.sin(t * g.uniform(.4, 1.1, n) + g.uniform(0, 6, n))) % 1300 - 110; y = (g.random(n) * 2100 + (t - 6) * 46 * z) % 2100 - 90; tw = .35 + .65 * np.clip(np.sin(t * g.uniform(2, 6, n) + g.uniform(0, 6, n)), 0, 1) ** 2; E.points(img, x, y, 1.1 * z + .5, (tw * z * 5 * v)[:, None] * np.array([1.0, .78, .55])); return img
def ver(t): a = np.ascontiguousarray(np.minimum(seq('ver', t), 40)).astype(F3); return grade(iskry(a, t, float(sm(2.6, 6.0, t))) if t > 2.6 else a, t), {'cl': prj(vcam(t), CL)}
def plate(t, s0, s1, t0, t1, cy=.50):
    """повільний рух по великій пластині вершини (камера t = 15)"""
    a = memo('pl', lambda: rd(os.path.join(K, 'plate_15.exr'))); h, w = a.shape[:2]; u = ease((t - t0) / (t1 - t0)) if t1 > t0 else 0; s = s0 + (s1 - s0) * u; k = s * H / h; M = F3([[k, 0, W / 2 - k * w * .5], [0, k, H * cy - k * h * cy]]); img = np.maximum(cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC if k > .8 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE), 0); q = prj(vcam(15.0), CL); q = [[W / 2 + (x - W / 2) * s, H * cy + (y - H * cy) * s] for x, y in q]
    return iskry(img, t), {'cl': q}
def lab(t):
    import labcam as LC; o, f, u, fv, d = LC.cam(t); return grade(seq('lab', t), t, expo=1.02), {'io': prj(E.cam_dir(o, f, u, fv), [(LC.XA, -.16, LC.Z0), (LC.XB, -.16, LC.Z0 + LC.DZ)])}
def orb(lat, lon, az):
    """осі польоту в екваторіальних координатах: x — праворуч від руху, y — рух, z — угору"""
    la, lo, a = map(math.radians, (lat, lon, az)); z = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]); e = np.array([-math.sin(lo), math.cos(lo), 0]); n = np.cross(z, e); y = math.sin(a) * e + math.cos(a) * n; return np.cross(y, z), y, z
def space(n, t, R, alt, lat, lon, az, w, kw):
    X, Y, Z = orb(lat, lon, az); q = math.radians(w * t); Z2 = Z * math.cos(q) + Y * math.sin(q); Y2 = Y * math.cos(q) - Z * math.sin(q); M = np.stack([X, Y2, Z2], 1); o, f, u, fv = R.cam(t); c0 = E.cam_dir(o, f, u, fv); c = ((M @ c0[0]) * 1e-3 + Z2 * (6371 + alt), M @ c0[1], M @ c0[2], M @ c0[3], c0[4]); s = M @ E.nrm(np.array(R.SUN)); img = np.zeros((H, W, 3), F3); E.sky(img, c, gain=.55); E.earth(img, c, np.zeros(3), 0.0, s, **kw); return img, c
def over(img, a): al = np.clip(a[..., 3:], 0, 1); return np.ascontiguousarray(img * (1 - al) + np.minimum(a[..., :3], 30))
def iss(t): img, c = space('iss', t, icam, 420, 41, 8, 62, .065 * 1.0, dict(expo=.19, cloud_k=.8, det=.8, air_k=.8)); return grade(over(img, seq('iss', t, True)), t, expo=.98), {}
def gps(t): img, c = space('gps', t, gcam, 20200, 30, 28, 35, .05, dict(expo=.24, cloud_k=.85, air_k=.9)); return grade(over(img, seq('gps', t, True)), t, expo=1.0), {}
# ---------------------------------------------------------------- екран навігатора
SW, SH = 700, 1514; FN = lambda s, w=600: __import__('compose').font('Commissioner.ttf', s, w)
def road():
    u = np.linspace(0, 1, 500); y = 2600 - 3600 * u; x = 350 + 150 * np.sin(u * 7.5) + 60 * np.sin(u * 17 + 1); return np.stack([x, y], 1)
def base():
    im = Image.new('RGB', (1500, 3800), (31, 37, 47)); d = ImageDraw.Draw(im); g = np.random.default_rng(12); o = np.array([400, 1100]); n = N.noise(seed=33); m = cv2.resize(n, (1500, 3800), interpolation=cv2.INTER_CUBIC); a = np.array(im).astype(F3); a[m > .35] = (34, 52, 47); a[m < -1.25] = (28, 52, 82); im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(26): p = g.uniform((0, 0), (1500, 3800)); q = p + g.normal(0, 620, 2); r = (p + q) / 2 + g.normal(0, 130, 2); v = np.linspace(0, 1, 40)[:, None]; c = (1 - v) ** 2 * p + 2 * v * (1 - v) * r + v * v * q; d.line([tuple(z) for z in c], fill=(58, 66, 80), width=int(g.choice((7, 11, 16))), joint='curve')
    P = [tuple(z) for z in road() + o]; d.line(P, fill=(20, 24, 32), width=50, joint='curve'); d.line(P, fill=(96, 106, 124), width=42, joint='curve'); return im, o
def screen(t):
    im, o = memo('map', base); R = memo('rd', road); k = (t - 42.0) * 17 + 190; i = int(k); P = R[i] + (R[i + 1] - R[i]) * (k - i); e = sm(43.0, 46.6, t) * (1 - sm(46.75, 47.7, t)); D = np.array([330.0, 190.0]) * e; C = P + D * .55; x0, y0 = C + o - (SW / 2, SH * .58); q = im.crop((int(x0), int(y0), int(x0) + SW, int(y0) + SH)).convert('RGBA'); S = 2; l = Image.new('RGBA', q.size, (0, 0, 0, 0)); d = ImageDraw.Draw(l); rt = [tuple(z + o - (int(x0), int(y0))) for z in R[max(0, i):]]; d.line(rt, fill=(86, 156, 255, 255), width=24, joint='curve'); q.alpha_composite(l)
    pr, ps = P + o - (int(x0), int(y0)), P + D + o - (int(x0), int(y0)); l = Image.new('RGBA', q.size, (0, 0, 0, 0)); d = ImageDraw.Draw(l); rr = 46 + 170 * e; d.ellipse([ps[0] - rr, ps[1] - rr, ps[0] + rr, ps[1] + rr], fill=(120, 180, 255, 46), outline=(150, 200, 255, 130), width=3)
    if e > .03: d.ellipse([pr[0] - 15, pr[1] - 15, pr[0] + 15, pr[1] + 15], outline=(255, 255, 255, int(220 * min(1, e * 4))), width=5)
    v = R[i + 3] - R[i]; a = math.atan2(v[1], v[0]); pts = [(ps[0] + r * math.cos(a + b), ps[1] + r * math.sin(a + b)) for r, b in ((46, 0), (40, 2.5), (18, math.pi), (40, -2.5))]; d.ellipse([ps[0] - 52, ps[1] - 52, ps[0] + 52, ps[1] + 52], fill=(18, 24, 36, 235)); d.polygon(pts, fill=(255, 255, 255, 255)); q.alpha_composite(l); d = ImageDraw.Draw(q); bad = e > .12; col = (196, 72, 52) if bad else (30, 116, 82); d.rounded_rectangle([26, 92, SW - 26, 262], 34, fill=col + (255,)); km = 11 * e
    d.text((SW / 2, 150), 'Ви з’їхали з маршруту' if bad else 'Прямо 4 км', font=FN(50, 700), fill='white', anchor='mm'); d.text((SW / 2, 214), f'похибка {km:.1f} км'.replace('.', ',') if bad else 'маршрут точний', font=FN(36, 500), fill=(255, 255, 255), anchor='mm'); d.text((60, 46), '16:42', font=FN(34, 600), fill='white', anchor='lm'); d.rounded_rectangle([SW - 112, 32, SW - 56, 60], 8, outline='white', width=3); d.rectangle([SW - 106, 38, SW - 74, 54], fill='white'); d.rounded_rectangle([0, SH - 210, SW, SH + 40], 44, fill=(22, 27, 36, 255)); d.text((60, SH - 128), '38 хв', font=FN(60, 700), fill=(120, 220, 160), anchor='lm'); d.text((60, SH - 66), '42 км · 17:20', font=FN(36, 500), fill=(200, 208, 220), anchor='lm'); return np.asarray(q.convert('RGB'), F3) / 255
def avto(t):
    a = memo('av', lambda: rd(os.path.join(K, 'avto.exr'))).copy(); h, w = a.shape[:2]; C = np.array(json.load(open(os.path.join(K, 'ekran.json')))) * (w, h); s = screen(t) ** 2.2; M = cv2.getPerspectiveTransform(F3([[0, 0], [SW, 0], [SW, SH], [0, SH]]), F3(C)); m0 = np.zeros((SH, SW), F3); cv2.rectangle(m0, (40, 0), (SW - 40, SH), 1, -1); cv2.rectangle(m0, (0, 40), (SW, SH - 40), 1, -1); [cv2.circle(m0, q, 40, 1, -1) for q in ((40, 40), (SW - 40, 40), (40, SH - 40), (SW - 40, SH - 40))]; kk = max(1, int(round(SW / np.linalg.norm(C[1] - C[0])))); s = cv2.GaussianBlur(s, (0, 0), .45 * SW / np.linalg.norm(C[1] - C[0])) if SW > np.linalg.norm(C[1] - C[0]) else s; q = cv2.warpPerspective(s, M, (w, h), flags=cv2.INTER_LINEAR); m = cv2.warpPerspective(m0, M, (w, h), flags=cv2.INTER_LINEAR)[..., None]; a = a * (1 - m) + (q * 1.15 + .010) * m; u = ease((t - 41.6) / 8.2); z = (1.0 + .09 * u) * H / h; cx, cy = C.mean(0); bx, by = 3.0 * math.sin(t * 5.1) + 1.6 * math.sin(t * 11.3), 3.4 * math.sin(t * 6.7 + 1) + 1.5 * math.sin(t * 13.9); X = W / 2 + (cx - w / 2) * H / h * (1 - .8 * u) + bx; Y = H * .485 + (cy - h / 2) * H / h * (1 - .2 * u) + by; A = F3([[z, 0, X - z * cx], [0, z, Y - z * cy]]); return grade(np.maximum(cv2.warpAffine(a, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0), t, expo=1.05), {}
def fin(t): a, L = plate(t, 1.02, 1.17, 49.0, 57.6); return grade(a, t), L
S = [(0, 14.95, ver), (14.95, 20.72, lab), (20.72, 34.75, iss), (34.75, 42.1, gps), (42.1, 49.35, avto), (49.35, 99, fin)]
def frame(t):
    for i, (a, b, f) in enumerate(S):
        if a <= t < b:
            for j, e in ((i - 1, a), (i + 1, b)):
                if 0 <= j < len(S) and abs(t - e) < XF / 2:
                    w = float(ease((t - e) / XF + .5)); (p, l1), (q, l2) = (S[j][2](t), f(t)) if j < i else (f(t), S[j][2](t)); return np.clip(p ** 2.2 * (1 - w) + q ** 2.2 * w, 0, 1) ** (1 / 2.2), {**l1, **l2}
            return f(t)
def write(t, d, q=95): i, L = frame(t); i = E.to_u8(i)[..., ::-1]; f = int(round(t * 30)); os.makedirs(d, exist_ok=True); l = os.path.join(K, 'lab'); os.makedirs(l, exist_ok=True); json.dump(L, open(os.path.join(l, f'{f:05d}.json'), 'w')); cv2.imwrite(os.path.join(d, f'f_{f:05d}.jpg'), i, [1, q])
if __name__ == '__main__':
    sys.path.insert(0, os.path.join(H_, '..', '..'))
    if sys.argv[1] == 'range':
        for f in range(round(float(sys.argv[2]) * 30), round(float(sys.argv[3]) * 30)):
            if not os.path.exists(os.path.join(K, 'frames', f'f_{f:05d}.jpg')): write(f / 30, os.path.join(K, 'frames'))
        print('ok', *sys.argv[2:])
    else: [write(float(t), os.path.join(K, 'test')) for t in sys.argv[1:]]

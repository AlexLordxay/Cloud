# Старовинна карта неба, де зорі стоять точно на справжніх місцях (каталог), а Стінний Квадрант накреслено «гравюрою» з 3D-моделі. Реконструкція за атласом Й. Боде, 1801
#   python3 scenes/quadrantids/qchart.py  -> work/quadrantids/chart/*.npy (раз, ~1 хв) + перегляд chart.jpg
import os, sys, math, json, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'newyear2027'), ('..', 'year2026'), ('.',))]
import eng as E
from look import rgba
from PIL import Image, ImageDraw, ImageFont
F3 = np.float32; TOOLS = E.TOOLS; WK = os.path.join(TOOLS, 'work', 'quadrantids'); OUT = os.path.join(WK, 'chart')
C0 = (231.5, 50.0); f0 = E.radec(*C0); r0 = E.nrm(np.cross(f0, [0, 0, 1.0])); u0 = np.cross(r0, f0); PXU = 3000.0; XW, YH = .50, .80; CW, CH = int(2 * XW * PXU), int(2 * YH * PXU)      # полотно в дотичній площині
def tan(v): v = np.atleast_2d(v); z = v @ f0; return np.stack([v @ r0 / z, v @ u0 / z], 1)
def px(p): p = np.atleast_2d(p); return np.stack([(p[:, 0] + XW) * PXU, (YH - p[:, 1]) * PXU], 1)
APEX, LEFT, RIGHT = [tan(E.radec(*q))[0] for q in ((235.2, 57.3), (243.0, 48.4), (223.2, 51.7))]
def quad_sim():
    """подібність: координати моделі Квадранта (вершина 0, дуга ±47°, радіус 1) -> дотична площина"""
    a = math.radians(47); M = np.array([[0, 0], [-math.sin(a), -math.cos(a)], [math.sin(a), -math.cos(a)]]); T = np.array([APEX, LEFT, RIGHT]); m, t = M.mean(0), T.mean(0); A, B = M - m, T - t; c = (A * B).sum() / (A ** 2).sum(); s = (A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]).sum() / (A ** 2).sum(); R = np.array([[c, -s], [s, c]]); return R, t - R @ m
def quad_affine():
    """піксель рендеру quad.exr -> піксель полотна"""
    from quad_view import VIEW, HALF
    R, t = quad_sim(); n = 1800; k = VIEW[2] / n; f = lambda x, y: px(R @ np.array([VIEW[0] + (x - n / 2) * k, VIEW[1] - (y - n / 2) * k]) + t)[0]; p = [(0, 0), (n, 0), (0, n)]; return cv2.getAffineTransform(F3(p), F3([f(*q) for q in p]))
def font(sz, w=700, n='CormorantItalic.ttf'):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', n), sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def noise(h, w, s, seed, o=5):
    r = np.random.default_rng(seed); a = np.zeros((h, w), F3); g = 1.0; t = 0
    for k in range(o): q = max(2, int(s / 2 ** k)); a += g * cv2.resize(r.random((h // q + 3, w // q + 3)).astype(F3), (w, h), interpolation=cv2.INTER_CUBIC); t += g; g *= .55
    return a / t
def main():
    os.makedirs(OUT, exist_ok=True); r = np.random.default_rng(1801); ink = np.zeros((CH, CW), F3); pil = Image.new('L', (CW, CH), 0); d = ImageDraw.Draw(pil)
    def poly(P, w, dash=0, al=255, wob=.7, dr=d):
        q = px(P); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = int(s[-1] / 6) + 2; t = np.linspace(0, s[-1], n); x, y = np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1]); j = np.convolve(r.normal(0, 1, n + 20), np.ones(21) / 21, 'valid') * wob * 2; x, y = x + j[:n], y + j[:n][::-1]
        for i in range(n - 1):
            if dash and (t[i] % (2 * dash)) > dash: continue
            if -50 < x[i] < CW + 50 and -50 < y[i] < CH + 50: dr.line((x[i], y[i], x[i + 1], y[i + 1]), fill=al, width=w)
    for de in range(0, 90, 10): poly(tan(np.array([E.radec(a, de) for a in np.arange(140, 325, 1.0)])), 2, 0, 150)
    for h in range(10, 22): poly(tan(np.array([E.radec(h * 15, a) for a in np.arange(5, 88, 1.0)])), 2, 0, 150)
    L = json.load(open(os.path.join(TOOLS, 'data', 'sky', 'constellations.lines.json')))
    for f in L['features']:
        if f['id'] in ('Boo', 'Dra', 'Her', 'UMa', 'CrB', 'CVn', 'UMi'):
            for seg in f['geometry']['coordinates']:
                v = np.array([E.radec(*q) for q in seg])
                if (v @ f0).min() > .3: poly(tan(v), 2, 11, 185)
    v, m, _ = E.catalog(); ok = v @ f0 > .4; P = px(tan(v[ok])); mg = m[ok]; gold = np.zeros((CH, CW), F3)
    for (x, y), q in zip(P, mg):      # гравійовані зорі
        if not (20 < x < CW - 20 and 20 < y < CH - 20): continue
        R = 5.0 + 4.6 * max(0, 5.6 - q); a0 = r.uniform(0, 6.3); n = 8 if q < 3.7 else 6
        if q < 3.7:
            p = [(x + R * (1 if k % 2 == 0 else .42) * math.cos(a0 + k * math.pi / n), y + R * (1 if k % 2 == 0 else .42) * math.sin(a0 + k * math.pi / n)) for k in range(2 * n)]; g_ = Image.new('L', (int(2 * R) + 8,) * 2, 0); dg = ImageDraw.Draw(g_); ox, oy = int(x - R - 4), int(y - R - 4); dg.polygon([(a - ox, b - oy) for a, b in p], fill=255); s = np.asarray(g_, F3) / 255; h_, w_ = s.shape
            if ox > 0 and oy > 0 and ox + w_ < CW and oy + h_ < CH: gold[oy:oy + h_, ox:ox + w_] = np.maximum(gold[oy:oy + h_, ox:ox + w_], s)
            d.polygon(p, outline=255); d.line(p + p[:1], fill=255, width=3)
        else:
            for k in range(n // 2): a = a0 + k * math.pi / (n // 2); d.line((x - R * math.cos(a), y - R * math.sin(a), x + R * math.cos(a), y + R * math.sin(a)), fill=235, width=3 if q < 4.8 else 2)
    def text(s, ra, de, sz, rot, sp=0, al=235, hollow=False):
        c = px(tan(E.radec(ra, de)))[0]; f = font(sz); w = sum(f.getlength(ch) + sp for ch in s); g = Image.new('L', (int(w) + 80, int(sz * 1.6)), 0); dg = ImageDraw.Draw(g); x = 40
        for ch in s:
            if hollow: dg.text((x, sz * .15), ch, font=f, fill=110, stroke_width=3, stroke_fill=al)
            else: dg.text((x, sz * .15), ch, font=f, fill=al)
            x += f.getlength(ch) + sp
        if hollow:      # тінь штрихами всередині літер, як у граверів
            a = np.asarray(g).copy(); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]; a = np.where((a > 60) & (a < 170), np.where((yy + xx) % 7 < 3, 235, 25), a).astype(np.uint8); g = Image.fromarray(a)
        g = g.rotate(rot, expand=True, resample=Image.BICUBIC); pil.paste(255, (int(c[0] - g.width / 2), int(c[1] - g.height / 2)), g)
    text('BOOTES', 219.5, 38.6, 150, 8, 26, hollow=True); text('Draco', 246, 62.2, 170, -18); text('HERCULES', 252, 38.5, 120, -14, 18, hollow=True); text('Ursa Major', 203.5, 58.5, 130, 24); text('Corona Borealis', 236.0, 31.0, 92, -2); text('Ursa Minor', 230, 74.5, 110, -4); text('Canes Venatici', 198, 40, 96, 16)
    base = np.asarray(pil, F3) / 255
    # напис під дугою Квадранта
    Rq, tq = quad_sim(); ql = Image.new('L', (CW, CH), 0); f = font(100); S = 'QUADRANS  MURALIS'; w = [f.getlength(c) + 13 for c in S]; tot = sum(w); rad = 1.135 * np.linalg.norm(Rq[:, 0]) * PXU; a = -tot / 2 / rad
    for ch, wd in zip(S, w):
        th = a + wd / 2 / rad; p = px(Rq @ (np.array([math.sin(th), -math.cos(th)]) * 1.135) + tq)[0]; g = Image.new('L', (200, 200), 0); ImageDraw.Draw(g).text((100, 100), ch, font=f, fill=245, anchor='mm'); g = g.rotate(math.degrees(th + math.atan2(Rq[1, 0], Rq[0, 0])), resample=Image.BICUBIC); ql.paste(255, (int(p[0] - 100), int(p[1] - 100)), g); a += wd / rad
    name = np.asarray(ql, F3) / 255
    # гравюра Квадранта: штрихування за освітленням 3D-моделі
    M = quad_affine(); q = rgba(os.path.join(WK, 'quad.exr'))[0]; q = np.nan_to_num(q); q = cv2.warpAffine(q, M, (CW, CH), flags=cv2.INTER_AREA, borderValue=(0, 0, 0, 0)); al = np.clip(q[..., 3], 0, 1); lum = q[..., :3] @ F3((.3, .59, .11)); lum = np.clip(lum / .21, 0, 1) ** .6; yy, xx = np.mgrid[:CH, :CW].astype(F3); D = (1 - lum) * 1.25 - .12
    def hatch(ang, per, off=0): p = ((xx * math.cos(ang) + yy * math.sin(ang)) / per + off) % 1; return np.abs(p - .5) * 2
    H_ = np.clip((D - hatch(.62, 7.0)) * 3.2, 0, 1); H_ = np.maximum(H_, np.clip((D - .42 - hatch(-.55, 7.5)) * 3.2, 0, 1)); g8 = cv2.GaussianBlur(lum * al + (1 - al) * 1.4, (0, 0), 1.0); ed = np.clip(np.hypot(cv2.Sobel(g8, cv2.CV_32F, 1, 0), cv2.Sobel(g8, cv2.CV_32F, 0, 1)) * .55 - .12, 0, 1); qi = np.clip(np.maximum(H_ * al, ed), 0, 1); mask = cv2.erode(al, np.ones((3, 3))); base = base * (1 - .75 * mask)
    # чорнило трохи розпливлося у волокна
    fib = noise(CH, CW, 9, 5, 3); bl_ = lambda a: np.clip(cv2.GaussianBlur(a, (0, 0), 1.05) * 1.18 * (.72 + .5 * fib), 0, 1)
    ink = bl_(base); qink = bl_(qi); nm = bl_(name)
    # папір: волокна, жовтизна, плями, згини, тиснення
    p1, p2, p3 = noise(CH, CW, 1400, 11, 6), noise(CH, CW, 260, 12, 6), noise(CH, CW, 6, 13, 3); tone = .80 + .22 * (p1 - .5) + .16 * (p2 - .5) + .085 * (p3 - .5); fox = np.zeros((CH, CW), F3)
    for _ in range(260): x, y, s_ = r.uniform(0, CW), r.uniform(0, CH), r.exponential(9) + 3; x0, y0 = int(x - 4 * s_), int(y - 4 * s_); x1, y1 = int(x + 4 * s_), int(y + 4 * s_); x0, y0 = max(x0, 0), max(y0, 0); g = np.exp(-(((xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2) / (2 * s_ * s_))); fox[y0:y1, x0:x1] += g * r.uniform(.03, .22)
    fold = sum(np.exp(-np.abs(xx - fx - 14 * (p2 - .5)) / 5) * .13 - np.exp(-np.abs(xx - fx - 9) / 14) * .05 for fx in (CW * .305,)) + sum(np.exp(-np.abs(yy - fy - 14 * (p2 - .5)) / 5) * .13 - np.exp(-np.abs(yy - fy - 9) / 14) * .05 for fy in (CH * .36, CH * .655)); tone = tone - fold
    paper = np.stack([tone * .93, tone * .80 - .05 * (p1 - .5), tone * .575 - .10 * (p1 - .5)], -1); paper = paper * (1 - np.clip(fox, 0, .6)[..., None] * F3((.25, .42, .60))); wash = noise(CH, CW, 90, 21, 4)
    qt = np.clip(cv2.GaussianBlur(al, (0, 0), 1.6), 0, 1) * (.62 + .5 * wash); gd = cv2.GaussianBlur(gold, (0, 0), 1.0) * (.75 + .35 * wash)
    for n_, a_ in dict(paper=np.clip(paper, 0, 1), ink=ink, qink=qink, name=nm, qtint=np.clip(qt, 0, 1), gold=gd, qrgb=q[..., :3] * al[..., None], qal=al).items(): np.save(os.path.join(OUT, n_ + '.npy'), a_.astype(np.float16))
    # пил: точки самого Квадранта
    ii = np.flatnonzero((qi * .7 + al * .3).ravel() > .30); s = r.choice(ii, 60000); np.save(os.path.join(OUT, 'dust.npy'), np.stack([(s % CW + r.random(60000)) / PXU - XW, YH - (s // CW + r.random(60000)) / PXU], 1).astype(F3))
    page = paper * (1 - ink[..., None] * F3((.86, .90, .93))); page = page * (1 - qt[..., None] * (1 - F3((.86, .58, .22)))); page = page * (1 - np.maximum(qink, nm)[..., None] * F3((.84, .90, .94))); cv2.imwrite(os.path.join(WK, 'chart.jpg'), (np.clip(page, 0, 1) * 255).astype(np.uint8)[..., ::-1], [1, 92]); print('карта', page.shape)
if __name__ == '__main__': main()

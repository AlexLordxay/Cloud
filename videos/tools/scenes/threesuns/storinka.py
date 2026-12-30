# Сторінка літопису: пергамен, устав (шрифт Shafarik, OFL), малюнок Сонця з трьома дугами на полі -> work/threesuns/page.png, page_h.png (рельєф)
import os, math, numpy as np, cv2; from PIL import Image, ImageDraw, ImageFont, ImageFilter; from fontTools.ttLib import TTFont
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'threesuns'); W, H = 2400, 3300; g = np.random.default_rng(6)
TXT = "В се же лѣто бысть знаменье в лунѣ · м҃ца февралѧ въ е҃ дн҃ь · того же м҃ца въ з҃ дн҃ь бысть знаменье въ слн҃ци · ѡгородилосѧ бѧше слн҃це въ три дугы · и быша другыꙗ дугы хребты к собѣ · и сиꙗ видѧще знаменьꙗ бл҃говѣрнии чл҃вци · со въздыханьемь молѧхусѧ къ б҃у и со слезами · дабы б҃ъ обратилъ знаменьꙗ си на добро · знаменьꙗ бо бывають ово на добро · ово ли на зло ·"
def fonts(s): return [(ImageFont.truetype(os.path.join(HERE, 'fonts', f'shafarik-{q}.ttf'), s), set(TTFont(os.path.join(HERE, 'fonts', f'shafarik-{q}.ttf')).getBestCmap())) for q in ('cyrillic', 'cyrillic-ext', 'extra', 'latin')]
F = fonts(118); FB = fonts(330)
def pick(ch, F): return next(f for f, c in F if ord(ch) in c)
def wide(w, F=F): return sum(pick(c, F).getlength(c) for c in w)
ink = Image.new('L', (W, H), 0); red = Image.new('L', (W, H), 0); X0, X1, Y0, DY = 330, 2120, 330, 186
def put(im, x, y, s, F, jit=1.6):
    for ch in s:
        f = pick(ch, F); w = f.getlength(ch); t = Image.new('L', (420, 520), 0); ImageDraw.Draw(t).text((60, 60), ch, font=f, fill=int(g.uniform(205, 255))); t = t.rotate(g.normal(0, .5), Image.BICUBIC); im.paste(Image.fromarray(np.maximum(np.array(im.crop((int(x) - 60, int(y) - 60, int(x) + 360, int(y) + 460))), np.array(t))), (int(x) - 60, int(y + g.normal(0, jit)) - 60)); x += w + g.normal(0, .8)
    return x
put(red, X0 - 20, Y0 - 90, 'В', FB); words = TXT[2:].split(' '); x, y, ln = X0 + 240, Y0, 0; row = []; SK = (1360, 2120, 1240, 2010)      # місце під малюнок
def limits(ln): y = Y0 + ln * DY; a = X0 + (240 if ln < 2 else 0); b = SK[0] - 40 if SK[2] - 60 < y + 60 < SK[3] - 40 else X1; return a, b
def flush(row, ln, last=False):
    a, b = limits(ln); tw = sum(wide(w) for w in row); sp = (b - a - tw) / max(1, len(row) - 1); sp = min(sp, 62) if last else min(sp, 78); x = a
    for w in row: x = put(ink, x, Y0 + ln * DY, w, F) + sp
for w in words:
    a, b = limits(ln)
    if row and sum(wide(q) for q in row) + wide(w) + 30 * len(row) > b - a: flush(row, ln); ln += 1; row = []
    row.append(w)
flush(row, ln, True); print('рядків', ln + 1)
# малюнок: Сонце з променями й обличчям? — ні, просто Сонце, коло й три дуги, проведені від руки
sk = Image.new('L', (W, H), 0); D = ImageDraw.Draw(sk); cx, cy = 1735, 1690
def curve(P, w, im=D):
    P = np.array(P); n = len(P); wob = cv2.GaussianBlur(g.normal(0, 1, (n, 1)).astype(np.float32), (0, 0), sigmaX=1, sigmaY=14)[:, 0]; wob = wob / max(wob.std(), 1e-6) * 1.5; q = np.gradient(P, axis=0); nrm = np.stack([-q[:, 1], q[:, 0]], 1); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6); P = P + nrm * wob[:, None]; ww = w * (1 + .30 * np.sin(np.linspace(0, 7, n) + g.uniform(0, 6)))
    for (a, b), r in zip(P, ww): im.ellipse((a - r, b - r, a + r, b + r), fill=235)
def arc(x, y, r, a0, a1, w, im=D): t = np.radians(np.linspace(a0, a1, int(r * abs(a1 - a0) / 57 * 1.2) + 8)); curve(np.stack([x + r * np.cos(t), y - r * np.sin(t)], 1), w, im)
DR = ImageDraw.Draw(red); arc(cx, cy, 62, 0, 362, 5.0, DR); [curve(np.stack([cx + np.linspace(78, 118 if k % 2 else 142, 60) * math.cos(a), cy - np.linspace(78, 118 if k % 2 else 142, 60) * math.sin(a)], 1), 3.6, DR) for k, a in enumerate(np.arange(16) * math.pi / 8)]
arc(cx, cy, 215, 14, 166, 5.2); arc(cx, cy, 262, 20, 160, 4.4); arc(cx, cy, 306, 26, 154, 5.0); arc(cx, cy - 640, 330, 236, 304, 4.6); arc(cx - 700, cy, 300, -22, 22, 4.4) if False else None; [arc(cx + s * 292, cy, 26, 0, 361, 4.4) for s in (-1, 1)]
A = lambda i: np.asarray(i, np.float32) / 255; I = np.maximum(A(ink), A(sk)); Rr = A(red)
def fb(n, s): return sum(cv2.resize(g.standard_normal((max(2, int(H / (s / 2 ** k))), max(2, int(W / (s / 2 ** k))))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * .5 ** k for k in range(n))
a, b, c = fb(5, 900), fb(5, 160), fb(3, 14); y, x = np.mgrid[:H, :W].astype(np.float32); ed = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / 420; base = np.float32((.80, .665, .455)) * (1 + .055 * a + .035 * b + .022 * c)[..., None]; base = base * (1 - .42 * np.exp(-ed * 2.4 - .35 * a))[..., None] * np.float32((1, .985, .96)); st = np.clip(fb(4, 520) - 1.35, 0, 1)[..., None]; base = base * (1 - .30 * st * np.float32((.6, .9, 1.2)))
for k in range(60): yy = Y0 + 118 + (k // 2) * DY; base[int(min(H - 2, yy)):int(min(H - 1, yy + 2)), X0 - 60:X1 + 60] *= .965
fade = np.clip(.86 + .10 * fb(4, 260) + .05 * c, .72, 1)[..., None]; inkc = np.float32((.115, .062, .030)); redc = np.float32((.50, .085, .040)); k1 = cv2.GaussianBlur(I, (0, 0), .9)[..., None] * fade; k2 = cv2.GaussianBlur(Rr, (0, 0), .9)[..., None] * fade; o = base * (1 - k1) + inkc * k1; o = o * (1 - k2) + redc * k2; cv2.imwrite(os.path.join(K, 'page.png'), (np.clip(o, 0, 1)[..., ::-1] ** (1 / 2.2) * 255).astype(np.uint8)); cv2.imwrite(os.path.join(K, 'page_h.png'), (np.clip(.5 + .10 * b + .05 * c + .05 * (I + Rr), 0, 1) * 255).astype(np.uint8))

# «2026-й у небі: 8 подій року» — титри. Часи — на шкалі відео (голос розкладено в scene.json частинами).
import json, math, os
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
DURATION = 75.2
HOOK_SIZE = 64; HOOK_Y = 1330
CAPTIONS = [
    (-1.0, 3.45, 'hook', '8 небесних подій\n2026 року'),
    (3.6, 5.6, 'hook', 'Скільки з них\nбачили ви?'),
    (6.3, 9.7, 1490, 'Після спалаху на Сонці небо\nзапалало полярним сяйвом'),
    (9.95, 13.55, 1490, 'Його побачили навіть в Україні'),
    (14.6, 17.55, 1490, 'Місяць закрив середину Сонця —'),
    (17.75, 21.2, 1490, 'і над Антарктидою засяяло\nвогняне кільце'),
    (22.2, 24.95, 1490, 'Земля накрила Місяць\nсвоєю тінню'),
    (25.1, 28.15, 1490, 'І майже на годину\nвін став червоним'),
    (29.3, 33.3, 1490, 'Люди знову полетіли до Місяця —\nуперше за понад 50 років'),
    (33.5, 38.1, 1490, 'І опинилися від Землі далі,\nніж будь-хто до них'),
    (39.3, 43.3, 1080, 'На вечірньому небі зустрілися\nдві найяскравіші планети'),
    (43.5, 45.5, 1080, 'Венера і Юпітер'),
    (46.5, 50.0, 1490, 'В Іспанії посеред вечора\nнастала ніч'),
    (50.2, 52.75, 1490, 'Місяць повністю закрив Сонце'),
    (54.3, 57.75, 1490, '«Вояджер-1» віддалився від нас\nна світлову добу'),
    (57.95, 61.5, 1490, 'Навіть світло летить\nдо нього 24 години'),
    (63.15, 66.75, 1550, 'У ніч на Святвечір зійшла\nнайбільша повня року'),
]
NAMES = []; SUBS = []
# (від, до, місяць, підпис, висота назви)
EV = [(5.85, 13.75, 0, 'Січень', 'Полярне сяйво · 19–20 січня', 330), (13.95, 21.35, 1, 'Лютий', 'Кільцеподібне затемнення · 17 лютого', 330),
      (21.55, 28.3, 2, 'Березень', 'Повне місячне затемнення · 3 березня', 330), (28.5, 31.4, 3, 'Квітень', 'Старт «Артеміди-2» · 1 квітня', 1290),
      (31.6, 38.3, 3, 'Квітень', '≈ 406 800 км від Землі · 6 квітня', 330), (38.5, 45.7, 4, 'Червень', 'Зближення планет · 9 червня', 860),
      (45.9, 52.9, 5, 'Серпень', 'Повне сонячне затемнення · 12 серпня', 330), (53.1, 61.7, 6, 'Листопад', '≈ 26 мільярдів км · 18 листопада', 330),
      (61.9, 66.9, 7, 'Грудень', 'Повня · 24 грудня, 356 700 км', 330)]
SCRIM = [(28.4, 31.5, 1000, .68), (31.7, 38.4, 1330, .35), (45.6, 47.0, 1330, .35)]   # темніший низ під титрами
TOPS = [(21.45, 24.6, .45), (45.8, 47.0, .35)]
V3 = '3D-візуалізація'
CREDITS = [(3.7, 5.6, V3 + ' · Земля: NASA'), (5.9, 9.6, 'Фото: NASA, з борту МКС, 19 січня 2026'), (9.9, 13.7, V3 + ' · Земля: NASA Black Marble'),
           (14.0, 17.3, V3 + ' · рельєф Місяця: NASA/LRO'), (17.6, 21.3, 'Фото: ESA/IPEV/PNRA–A. Traverso · станція «Конкордія»'),
           (21.6, 24.4, V3 + ': затемнення, як його видно з Місяця · Землю збільшено'), (24.7, 26.8, 'Фото: NASA/Eric Bordelon'), (27.0, 28.3, 'Фото: NASA/Michael DeMocker'), (28.5, 31.3, 'Фото: NASA/Bill Ingalls'),
           (31.5, 35.1, V3 + ' · «Оріон» над Місяцем · рельєф: NASA/LRO'), (35.4, 38.3, 'Фото: NASA, екіпаж «Артеміди-2»'), (38.5, 43.1, V3 + ' · розміри й відстані умовні'), (43.3, 45.7, 'Фото: Kevin M. Gill, CC BY 4.0 · 8 червня 2026, кадр повернуто'),
           (45.9, 49.5, V3 + ' · корона: фото V. Andrienko, CC BY 4.0'), (49.7, 51.1, 'Фото: Volodymyr Andrienko, CC BY 4.0 · Вальядолід, Іспанія'), (51.3, 52.9, 'Фото: G. Edward Johnson, CC BY 4.0 · 12 серпня 2026'),
           (53.1, 58.0, V3 + ' · модель «Вояджера»: NASA'), (58.3, 61.7, 'Фото: NASA/JPL-Caltech · Земля очима «Вояджера-1», 1990'),
           (61.9, 64.4, V3 + ' · карта Місяця: NASA/LRO'), (64.7, 66.9, 'Фото: Giuseppe Donatiello · 23 грудня 2026'),
           (67.2, 71.0, 'Фото: NASA · ESA · A. Traverso · K. Gill · V. Andrienko · G. Donatiello')]
CUTS = []; FADE_IN = 0; CAP_FADE = 0.3
SUBSCRIBE_AT = 35.9; SUBSCRIBE_Y = 1230
END_CARD = 71.2; END_TITLE = 'Щасливого\n2027-го!'; NEXT_TEASE = 'Не проґав наступне відео'
_LP = os.path.join(HERE, '..', '..', 'work', 'events2026', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUNV = json.load(open(os.path.join(HERE, 'sun_voy.json')))
GOLD = (243, 185, 100); GREY = (214, 220, 232)
def _f(t, a, b, d=0.35): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def DRAW(img, t, C):
    for a, b, y0, g in SCRIM + [(x, y, None, g) for x, y, g in TOPS]:
        al = _f(t, a, b, .25) * g
        if al <= 0: continue
        c = Image.new('L', (1, 1920)); c.putdata([int(255 * al * (min(1, max(0, (y - y0) / 480)) if y0 is not None else max(0, 1 - max(0, y - 330) / 260))) for y in range(1920)])
        sc = Image.new('RGBA', img.size, (4, 6, 14, 255)); sc.putalpha(c.resize(img.size)); img.alpha_composite(sc)
        if y0 is None: C['draw_logo'](img, 64, 170, .92, t)
    for a, b, n, m, s, y in EV:
        al = _f(t, a, b)
        if al <= 0: continue
        dy = int(26 * (1 - min(1, (t - a) / .45)) ** 2)
        C['draw_block'](img, m, C['f_name'], y + dy, al, fill=GOLD); C['draw_block'](img, s, C['f_end3'], y + 84 + dy, al, fill=GREY)
    if 5.85 < t < 66.9:   # вісім крапок: котра подія
        n = max((e[2] for e in EV if e[0] <= t), default=0); al = _f(t, 5.85, 66.9); lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i in range(8):
            x = 540 + (i - 3.5) * 34; r = 8 if i == n else 5
            d.ellipse((x - r, 246 - r, x + r, 246 + r), fill=(GOLD if i <= n else (165, 172, 188)) + (int((255 if i <= n else 150) * al),))
        img.alpha_composite(lay)
    L = LAB.get(str(int(round(t * 30))), {})
    al = _f(t, 43.4, 45.6) if t < 50 else _f(t, 58.9, 61.6)
    if L and al > 0:
        for nm, (x, y) in L.items():
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); f = C['f_end2']
            if nm == 'Земля': d.ellipse((x - 46, y - 46, x + 46, y + 46), outline=GOLD + (int(230 * al),), width=3)
            d.text((x + 62, y), nm, font=f, fill=(255, 255, 255, int(255 * al)), anchor='lm')
            sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((x + 62, y + 2), nm, font=f, fill=(0, 0, 0, int(200 * al)), anchor='lm')
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(lay)
    p = SUNV.get(str(int(round(t * 30)))); al = _f(t, 57.45, 58.5, .3)
    if p and al > 0:   # Сонце очима «Вояджера»
        lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((p[0], p[1] - 78), 'Сонце', font=C['f_end2'], fill=(255, 255, 255, int(255 * al)), anchor='mm'); img.alpha_composite(lay)
    if 67.2 < t < 71.6:   # фінал: питання і рамка, що обирає фото по черзі
        global _FQ
        if '_FQ' not in globals(): _FQ = C['font']('Unbounded.ttf', 58, 600)
        C['draw_block'](img, 'А яка подія\nзапам’яталася вам?', _FQ, 332, _f(t, 67.3, 71.5), spacing=16)
        GX, GY, GW, GH, GG, S0, SD = 42, 452, 490, 268, 16, 67.75, .36
        sel = (t - S0) / SD; al = _f(t, S0 - .15, 71.5, .2)
        if al > 0:
            k = max(0, min(7, int(sel))); v = max(0.0, min(1.0, (sel - k) / .32)) if 0 < k + 1 and sel < 8 else 1.0; v = v * v * (3 - 2 * v)
            p0, p1 = [(GX + (q % 2) * (GW + GG), GY + (q // 2) * (GH + GG)) for q in (max(0, k - 1), k)]
            x, y = p0[0] + (p1[0] - p0[0]) * v, p0[1] + (p1[1] - p0[1]) * v; m = 13
            box = (x - m, y - m, x + GW + m, y + GH + m); g = Image.new('RGBA', img.size, (0, 0, 0, 0))
            ImageDraw.Draw(g).rounded_rectangle(box, radius=20, outline=GOLD + (int(255 * al),), width=16); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).rounded_rectangle(box, radius=20, outline=(255, 214, 130, int(255 * al)), width=8); img.alpha_composite(lay)

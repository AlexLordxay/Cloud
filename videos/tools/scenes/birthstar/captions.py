# «Зоря твого дня народження» — титри (час — на шкалі відео; частини голосу — scene.json)
import json, os, math, types
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'birthstar', 'lab')
DURATION = 45.4; HOOK_SIZE = 60; HOOK_Y = 335; FADE_IN = 0; CAP_FADE = .24
CAPTIONS = [
    (.05, 3.75, 'hook', 'Зоря твого\nдня народження'), (.15, 3.75, 1590, 'Одна із зір на небі\nсвітить для тебе особисто'), (4.15, 6.75, 1590, 'Її світло вирушило в дорогу\nв день,'), (6.8, 8.05, 1590, 'коли ти народився,'), (8.1, 10.35, 1590, 'і долетіло саме зараз'),
    (10.75, 12.4, 1590, 'Якщо тобі сімнадцять —'), (12.46, 14.8, 1590, 'це Альтаїр у сузір’ї Орла'), (15.2, 16.55, 1590, 'Двадцять п’ять —'), (16.6, 18.85, 1590, 'Вега, зоря літнього неба'), (19.25, 20.7, 1590, 'Тридцять чотири —'), (20.76, 22.5, 1590, 'Поллукс у Близнятах'),
    (22.9, 23.9, 1590, 'Тридцять сім —'), (23.95, 25.8, 1590, 'помаранчевий Арктур'), (26.2, 27.3, 1590, 'Сорок три —'), (27.36, 28.15, 1590, 'Капелла,'), (28.2, 30.7, 1590, 'що взимку сяє\nмайже над головою'),
    (31.1, 33.95, 1590, 'А світло Сонця,\nяке гріє тебе зараз,'), (34.0, 36.4, 1590, 'вийшло всього\nвісім хвилин тому'),
]
NAMES = []; SUBS = []; CUTS = []; QUESTION = (36.85, 40.95, 'Напиши свій вік у коментарях —\nя знайду твою зорю')
HD = [(12.5, 14.85, 'Альтаїр', '16,7 світлового року · приплюснутий:\nобертається менш ніж за 10 годин'), (16.68, 18.9, 'Вега', '25 світлових років · довкола — диск пилу'), (20.85, 22.55, 'Поллукс', '34 світлові роки · у 9 разів ширший за Сонце'), (24.05, 25.85, 'Арктур', '37 світлових років · у 25 разів ширший за Сонце'), (27.42, 28.85, 'Капелла', '43 світлові роки · дві жовті зорі поруч')]
AGE = [(10.85, 12.42, '17 років'), (15.25, 16.6, '25 років'), (19.3, 20.76, '34 роки'), (22.95, 23.97, '37 років'), (26.25, 27.35, '43 роки')]
WAY = [(4.35, 5.25, 'День народження'), (5.25, 6.1, 'Перші кроки'), (6.1, 6.95, 'Перший клас'), (6.95, 7.85, 'Випускний'), (8.35, 10.4, 'Сьогодні')]
NOTES = [(2.7, 3.8, 'Небо — розрахунок: Карпати, 9.01.2027, 22:00 · Сіріус зблизька — ілюстрація'), (4.4, 10.3, 'Яскраві зорі й відстані справжні (Hipparcos), дрібні — ілюстрація\nНебо й Земля: NASA'), (12.7, 15.0, '3D-ілюстрація: форма й температура — за вимірами'), (17.6, 19.0, '3D-ілюстрація за знімками «Габбла» й «Вебба»'), (21.0, 22.6, '3D-ілюстрація · планета — ймовірна'), (24.2, 25.9, '3D-ілюстрація: розміри справжні'), (27.5, 28.9, '3D-ілюстрація: розміри й відстань справжні'), (29.4, 30.8, 'Небо — розрахунок: 9.01.2027, 22:00'), (31.2, 36.4, '3D-візуалізація · Земля: NASA Blue Marble, Black Marble'), (37.2, 41.0, 'Скільки світлових років до зорі — стільки й тобі років · небо 9.01.2027, 22:00')]
CREDITS = []; LOGO_OFF = []; BRIGHT = [(2.5, 3.9, .5), (9.0, 10.7, .8), (31.0, 32.5, 1.0), (36.6, 41.1, .5)]; NAMED = {32349: 'Сіріус', 37279: 'Проціон', 37826: 'Поллукс', 36850: 'Кастор'}; SKIP = {23835, 36366, 29800, 38382, 35350, 33202}
SUBSCRIBE_AT = 13.2; SUBSCRIBE_Y = 1330
END_CARD = 41.35; END_TITLE = 'Скільки тобі років?'; NEXT_TEASE = 'Напиши свій вік'
GOLD = (243, 185, 100); GREY = (216, 222, 234); WHITE = (255, 255, 255)
def _f(t, a, b, d=.32): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t):
    p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def _txt(img, x, y, s, font, fill, al, anchor='mm'):
    if al <= 0 or not -80 < x < 1160 or not 0 < y < 1920: return
    for bl, col in ((12, (0, 0, 0, int(210 * al))), (3, (0, 0, 0, int(190 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x, y + (2 if bl else 0)), s, font=font, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
def _years(n): return f'{n} ' + ('рік' if n % 10 == 1 and n % 100 != 11 else 'роки' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'років')
def DRAW(img, t, C):
    B = C['draw_block']; L = _lab(t)
    k = max([_f(t, a, b, .5) * g for a, b, g in BRIGHT] + [0])
    if k > 0: import numpy as np; y = np.arange(1920) / 1920.0; m = np.clip((y - .78) / .2, 0, 1) ** 1.3 * .55 + np.clip((.13 - y) / .13, 0, 1) * .30; img.alpha_composite(Image.merge('RGBA', [Image.new('L', img.size, v) for v in (8, 9, 14)] + [Image.fromarray(np.repeat((m * k * 255).astype(np.uint8)[:, None], img.size[0], 1))]))
    for a, b, s in NOTES: al = _f(t, a, b, .4); B(img, s, C['f_small'], 1830, al * .92, fill=(214, 220, 232))
    for a, b, s in AGE: al = _f(t, a, b, .22); B(img, s, C['f_tick'], 345, al, fill=GOLD)
    for a, b, m, s in HD: al = _f(t, a, b); B(img, m, C['f_name'], 318, al, fill=GOLD); B(img, s, C['f_end3'], 402 if '\n' not in s else 418, al, fill=WHITE)
    for a, b, s in WAY: al = _f(t, a, b, .24); B(img, s, C['f_name'], 330, al, fill=GOLD)
    al = _f(t, 4.35, 8.3); B(img, 'Світло твоєї зорі летить до Землі', C['f_end3'], 412, al, fill=WHITE)
    al = _f(t, 8.4, 10.4); B(img, 'Світло твоєї зорі долетіло', C['f_end3'], 412, al, fill=WHITE)
    if 'sun' in L and 24.2 < t < 25.95 and L['sun']: al = _f(t, 24.35, 25.85); x, y, r = L['sun']; _txt(img, x, y + r + 34, 'Сонце', C['f_end3'], WHITE, al)
    al = _f(t, 31.05, 36.4)
    if al > 0: q = min(1.0, max(0.0, (t - 31.15) / 3.75)); s = int(500 * q * q * (3 - 2 * q)); B(img, f'{s // 60} хв {s % 60:02d} с', C['f_tick'], 335, al, fill=WHITE if t < 32.3 else GOLD); B(img, 'світло летить від Сонця до Землі' if s < 500 else 'і воно вже тут', C['f_end3'], 430, al, fill=WHITE)
    if 'ages' in L:
        for d, x, y, m, h in sorted(L['ages'], key=lambda q: q[3]):
            if h in SKIP or 560 < y < 800 and False: continue
            i = sum(1 for q in L['ages'] if q[3] < m and q[4] not in SKIP); al = _f(t, 37.15 + .13 * i, 41.45, .35); n = int(round(d)); big = h in NAMED
            if al <= 0: continue
            if big: _txt(img, x + (28 if x < 760 else -28), y - 4, _years(n), C['f_cap'], GOLD, al, 'lm' if x < 760 else 'rm'); _txt(img, x + (28 if x < 760 else -28), y + 40, NAMED[h], C['f_small'], WHITE, al * .9, 'lm' if x < 760 else 'rm')
            else: _txt(img, x + (16 if x < 940 else -16), y, str(n), C['f_end3'], WHITE, al * .92, 'lm' if x < 940 else 'rm')
    a, b, s = QUESTION; al = _f(t, a, b, .35); al > 0 and B(img, s, C['f_cap'], 1650, al, spacing=14)

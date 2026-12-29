# «Останній захід Сонця 2026» — титри (час — на шкалі відео = шкала voice_fixed.mp3). Час заходу — times.py (дві бібліотеки, збіг до секунди)
import json, os, math
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'lastsunset', 'lab')
DURATION = 49.5; HOOK_SIZE = 60; HOOK_Y = 335; FADE_IN = 0; CAP_FADE = .28
CAPTIONS = [
    (.12, 3.8, 'hook', 'Останній захід Сонця\n2026 року'), (4.2, 5.95, 1590, 'О котрій він у вашому місті?'),
    (6.35, 8.5, 1590, 'Першим попрощається Луганськ'), (10.9, 12.85, 1590, 'І вечір помчить на захід —'), (12.93, 15.75, 1590, 'швидше за тисячу кілометрів\nза годину'),
    (37.15, 39.38, 1590, 'А вже після сьомої ранку зійде'), (39.5, 42.0, 1590, 'перше Сонце 2027-го'),
]
NAMES = []; SUBS = []; CUTS = []
QUESTION = (42.75, 45.25, 'За що ви вдячні\nцьому року?')
# місто: (час, показати від, до) — підпис стоїть біля справжнього місця міста
CITY = {'Луганськ': ('15:37', 8.55, 11.5), 'Харків': ('15:43', 16.05, 18.95), 'Дніпро': ('15:54', 18.95, 21.95), 'Київ': ('16:03', 22.0, 24.45), 'Сімферополь': ('16:12', 24.55, 27.35), 'Одеса': ('16:19', 27.45, 30.15), 'Львів': ('16:32', 30.25, 33.05), 'Ужгород': ('16:44', 34.1, 36.95)}
HD = [(12.95, 15.8, '≈ 1100 км/год', 'з такою швидкістю вечір біжить Україною')]
CREDITS = [(3.85, 5.8, 'Справжній рельєф (SRTM) і розрахунок: 31 грудня о 16:19\nСонце стане точно за Говерлою · до вершини 19,7 км'), (6.4, 15.8, '3D-візуалізація · поверхня й вогні міст (2016) — дані NASA\nхмари — умовні'),
           (16.2, 21.9, '31 грудня 2026 · час київський · захід — верхній край Сонця на рівному обрії'), (37.3, 40.2, 'Орбіта · ранок 1 січня 2027 · прискорено'), (40.7, 45.0, 'Говерла, схід Сонця 1 січня · 3D за справжнім рельєфом (SRTM)')]
SUBSCRIBE_AT = 37.5; SUBSCRIBE_Y = 1330
END_CARD = 45.45; END_TITLE = 'Дякуємо,\n2026-й!'; NEXT_TEASE = 'Надішліть тому, кому вдячні'
GOLD = (243, 185, 100); GREY = (216, 222, 234)
def _f(t, a, b, d=.32): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t):
    p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def _txt(img, xy, s, font, fill, al, anchor):
    for bl, col in ((34, (0, 0, 0, int(235 * al))), (16, (0, 0, 0, int(215 * al))), (3, (0, 0, 0, int(190 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((xy[0], xy[1] + (2 if bl else 0)), s, font=font, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
def DRAW(img, t, C):
    B = C['draw_block']
    for a, b, m, s in HD: al = _f(t, a, b); B(img, m, C['f_name'], 330, al, fill=GOLD); B(img, s, C['f_end3'], 412, al, fill=GREY)
    L = _lab(t) if 6 < t < 38 else {}
    for n, (tm, a, b) in CITY.items():
        al = _f(t, a, b)
        if al <= 0 or n not in L: continue
        x, y = L[n][:2]; w = ImageDraw.Draw(img).textlength(n, font=C['f_cap']) / 2; X = min(max(x, 175 + 30), 1080 - 175 - 60); X = min(max(X, w + 60), 1080 - w - 130); Y = min(y, 1290); u = _f(t, a, b, .45); l = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(l)      # тонка лінія від міста до підпису
        dn = n in ('Львів', 'Ужгород')      # над ними світлі хмари — підпис унизу, на темному боці
        if -20 < x < 1100: y0 = (Y + 30 + 62 * u) if dn else (Y - 30 - 62 * u); d.line([(x, y + (12 if dn else -12)), (X, y0)], fill=(255, 255, 255, int(170 * al)), width=2); d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 255, int(215 * al)), width=2); img.alpha_composite(l)
        yt, yn = (Y + 184, Y + 240) if dn else (Y - 158, Y - 106); _txt(img, (X, yt), tm, C['f_tick'], GOLD, al, 'ms'); _txt(img, (X, yn), n, C['f_cap'], (255, 255, 255), al, 'ms')
    a, b, s = QUESTION; al = _f(t, a, b, .35); al and B(img, s, C['hook_font'](__import__('types').SimpleNamespace(HOOK_SIZE=60)), 335, al, spacing=18)

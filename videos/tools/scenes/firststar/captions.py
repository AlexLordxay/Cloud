# «Перша зоря на Святвечір: о котрій у вашому місті» — captions and labels over the frames (render.py writes the screen
# positions to work/firststar/labels.json). Voice at +0.4 s (scene.json). compose.py draws all this at 1080 x 1920.
import json, os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = json.load(open(os.path.join(HERE, 'scene.json')))
CITIES = json.load(open(os.path.join(HERE, 'cities.json')))
DURATION = SCENE['duration']
HOOK_SIZE = 70
HOOK_Y = 1300
CAPTIONS = [
    (-1.0, 6.25, 'hook', 'Перша зоря\nна Святвечір'),
    (1.57, 6.25, 1560, 'У Луганську — на годину\nраніше, ніж в Ужгороді'),
    (6.73, 8.75, 'cap', 'Ніч приходить зі сходу'),
    (9.10, 14.55, 'cap', 'Межа дня й ночі мчить Україною —\nпонад 1000 км/год'),
    (15.32, 19.53, 1520, 'Першу зорю видно, коли Сонце\nна 5° під обрієм'),
    (19.79, 22.35, 1520, '≈ пів години після заходу'),
    (22.86, 27.21, 1520, 'Шукайте на північному сході,\nвисоко над повним Місяцем'),
    (27.84, 29.9, 1520, 'Це Капелла'),
    (30.10, 33.0, 1520, 'А на заході — Вега'),
    (33.3, 35.9, 'cap', 'О котрій перша зоря\nу вашому місті?'),
]
NAMES = []
SUBS = []
CREDITS = [(0.2, 15.3, 'Земля: NASA Blue Marble, Black Marble · положення Сонця — розрахунок на 24.12.2026'),
           (15.3, 32.6, 'Небо 24.12.2026 — розрахунок (зорі, Місяць) · пейзаж — 3D-ілюстрація'),
           (32.6, 64.0, 'Час появи першої зорі: Сонце на 5° під обрієм, ясне небо · розрахунок')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 12.0
SUBSCRIBE_Y = 500
END_CARD = 64.2
END_TITLE = 'Перша зоря\nна Святвечір'
NEXT_TEASE = 'Не проґав наступне відео'

NAME = {'luhansk': 'Луганськ', 'kharkiv': 'Харків', 'donetsk': 'Донецьк', 'sumy': 'Суми', 'dnipro': 'Дніпро',
        'zaporizhzhia': 'Запоріжжя', 'chernihiv': 'Чернігів', 'kyiv': 'Київ', 'simferopol': 'Сімферополь',
        'kherson': 'Херсон', 'odesa': 'Одеса', 'vinnytsia': 'Вінниця', 'rivne': 'Рівне', 'lviv': 'Львів', 'vyzhnytsia': 'Вижниця', 'uzhhorod': 'Ужгород'}
SPOKEN = {'luhansk', 'kharkiv', 'dnipro', 'kyiv', 'odesa', 'lviv', 'uzhhorod'}
# where the label sits round the dot in the MAP shot (dx, dy, anchor), and in the overview (smaller)
SIDE = {'luhansk': 'l', 'donetsk': 'b', 'zaporizhzhia': 'b', 'dnipro': 'l', 'sumy': 't', 'chernihiv': 't', 'kyiv': 'l',
        'simferopol': 'b', 'kherson': 'r', 'odesa': 'l', 'vinnytsia': 'b', 'rivne': 't', 'lviv': 't', 'vyzhnytsia': 'r', 'uzhhorod': 'b', 'kharkiv': 'r'}
_LP = os.path.join(HERE, '..', '..', 'work', 'firststar', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
T = SCENE['times']

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0, spacing=6):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(235 * alpha)), anchor=anchor, align='center', spacing=spacing)
    sh = sh.filter(ImageFilter.GaussianBlur(7)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=spacing)
    img.alpha_composite(lay)

def _dot(img, x, y, alpha, r=7, col=(255, 236, 200)):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6), fill=col + (int(55 * alpha),))
    d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * alpha),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def clock(t):
    ks = SCENE['clock']
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b: return va + (vb - va) * (t - a) / (b - a)
    return ks[-1][1]

def pop_time(minute):
    """when the MAP clock reaches a minute (the label's appearance)"""
    ks = SCENE['clock']
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if va <= minute <= vb: return a + (b - a) * (minute - va) / max(1e-6, vb - va)
    return ks[-1][0]

def hhmm(m):
    m = int(m); return f'{m // 60:02d}:{m % 60:02d}'

def _label(img, x, y, name, tm, side, f_n, f_t, al, gold, r=7):
    _dot(img, x, y, al, r)
    off = 22 + r
    tcol = SUN_C if gold else (255, 255, 255)
    if side == 'r':
        _text(img, (x + off, y - 18), name, f_n, (235, 240, 250), anchor='lm', alpha=al)
        _text(img, (x + off, y + 20), tm, f_t, tcol, anchor='lm', alpha=al)
    elif side == 'l':
        _text(img, (x - off, y - 18), name, f_n, (235, 240, 250), anchor='rm', alpha=al)
        _text(img, (x - off, y + 20), tm, f_t, tcol, anchor='rm', alpha=al)
    elif side == 't':
        _text(img, (x, y - off - 46), name, f_n, (235, 240, 250), anchor='mm', alpha=al)
        _text(img, (x, y - off - 10), tm, f_t, tcol, anchor='mm', alpha=al)
    else:
        _text(img, (x, y + off + 8), name, f_n, (235, 240, 250), anchor='mm', alpha=al)
        _text(img, (x, y + off + 44), tm, f_t, tcol, anchor='mm', alpha=al)

def DRAW(img, t, H_):
    f_clk = H_['font']('Unbounded.ttf', 76, 600)
    f_sub = H_['font']('Commissioner.ttf', 34, 500)
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_n = H_['font']('Commissioner.ttf', 34, 600)
    f_t = H_['font']('Unbounded.ttf', 36, 600)
    f_n2 = H_['font']('Commissioner.ttf', 26, 600)
    f_t2 = H_['font']('Unbounded.ttf', 27, 600)
    L = _lab(t)
    # the hook: Luhansk and Uzhhorod
    al = _fade(t, 1.4, 6.3)
    for key, side in (('luhansk', 'l'), ('uzhhorod', 'r')):
        p = L.get('c_' + key)
        if al > 0 and p:
            _dot(img, p[0], p[1], al)
            _text(img, (p[0] + (-30 if side == 'l' else 30), p[1] - 40), NAME[key], f_mid, (255, 255, 255), anchor='rm' if side == 'l' else 'lm', alpha=al)
    # the sweep: the clock
    al = _fade(t, 6.6, 15.1)
    if al > 0 and 'clock' in L:
        _text(img, (540, 330), hhmm(L['clock']), f_clk, SUN_C, alpha=al)
        _text(img, (540, 410), '24 грудня · за Києвом', f_sub, (205, 212, 228), alpha=al)
    # the sky: the clock (Kyiv), the Moon, Capella, Vega
    al = _fade(t, 15.4, 30.4)
    if al > 0 and 'clock' in L and 'sun_alt' in L:
        _text(img, (540, 330), hhmm(L['clock']), f_clk, SUN_C, alpha=al)
        _text(img, (540, 410), 'Київ · Сонце ' + f"{L.get('sun_alt', 0):.0f}°".replace('-', '−'), f_sub, (205, 212, 228), alpha=al)
    p = L.get('moon'); al = _fade(t, 22.9, 29.2)
    if al > 0 and p:
        _text(img, (p[0], p[1] - 58), 'повний Місяць', f_n, (255, 226, 190), alpha=al)
    p = L.get('capella'); al = _fade(t, 27.7, 31.0)
    if al > 0 and p:
        _text(img, (p[0] + 48, p[1]), 'Капелла', f_mid, (255, 255, 255), anchor='lm', alpha=al)
    p = L.get('vega'); al = _fade(t, 31.4, 33.2)
    if al > 0 and p:
        _text(img, (p[0] + 48, p[1]), 'Вега', f_mid, (255, 255, 255), anchor='lm', alpha=al)
    # the map: the clock and the cities as their first star comes out
    if T['map'] - 0.3 < t < DURATION:
        mclk = clock(t)
        al = _fade(t, T['map'] + 0.9, T['all'] + 0.3)
        if al > 0:
            _text(img, (540, 330), hhmm(mclk), f_clk, SUN_C, alpha=al)
            _text(img, (540, 410), '24 грудня · перша зоря', f_sub, (205, 212, 228), alpha=al)
        out_k = _fade(t, T['map'] - 1.0, T['all'] + 0.6)
        for key, (la, lo, mn) in CITIES.items():
            p = L.get('c_' + key)
            if not p: continue
            tp = pop_time(mn)
            if t < tp: continue
            al = min(1.0, (t - tp) / 0.35) * out_k
            if al > 0: _label(img, p[0], p[1], NAME[key], hhmm(mn), SIDE[key], f_n, f_t, al, key in SPOKEN)
        # the overview: a table of all 15 (easy to screenshot)
        tk = _fade(t, T['all'] + 0.3, END_CARD + 0.2, 0.6)
        if tk > 0:
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.rounded_rectangle((60, 560, 1020, 1330), radius=36, fill=(8, 12, 24, int(185 * tk)), outline=(255, 255, 255, int(40 * tk)), width=2)
            img.alpha_composite(lay)
            _text(img, (540, 625), 'Перша зоря · 24 грудня', H_['font']('Unbounded.ttf', 40, 600), SUN_C, alpha=tk)
            rows = sorted(CITIES.items(), key=lambda kv: kv[1][2])
            f_rn = H_['font']('Commissioner.ttf', 36, 600); f_rt = H_['font']('Unbounded.ttf', 34, 600)
            for i, (key, (la, lo, mn)) in enumerate(rows):
                col, row = i // 8, i % 8
                x0 = 110 if col == 0 else 580; y = 712 + row * 76
                ld = ImageDraw.Draw(img)
                _text(img, (x0, y), NAME[key], f_rn, (235, 240, 250), anchor='lm', alpha=tk)
                _text(img, (x0 + 370, y), hhmm(mn), f_rt, SUN_C if key in SPOKEN else (255, 255, 255), anchor='rm', alpha=tk)
    # the call to comment
    al = _fade(t, T['all'] + 0.4, END_CARD)
    if al > 0:
        _text(img, (540, 1500), 'Не знайшли своє місто?', H_['font']('Unbounded.ttf', 48, 600), (255, 255, 255), alpha=al)
        _text(img, (540, 1570), 'Напишіть у коментарях — підкажемо час', f_mid, (235, 240, 250), alpha=al)
    al = _fade(t, 61.4, END_CARD)
    if al > 0:
        _text(img, (540, 1650), 'Збережіть, щоб не пропустити', f_sub, SUN_C, alpha=al)

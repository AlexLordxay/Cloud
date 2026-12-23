# «Віфлеємська зоря: що бачили волхви?» — captions and labels (render.py writes the screen positions to
# work/bethlehem/labels.json). Voice at +0.4 s. compose.py draws all this at 1080 x 1920.
import json, os
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = json.load(open(os.path.join(HERE, 'scene.json')))
DURATION = SCENE['duration']; T = SCENE['times']
HOOK_SIZE = 70
HOOK_Y = 1330
CAPTIONS = [
    (-1.0, 2.15, 'hook', 'Яку зорю бачили\nволхви?'),
    (2.67, 8.10, 'cap', 'Астрономи прокрутили небо\nна 2000 років назад'),
    (8.61, 10.72, 'cap', 'Перший кандидат —\nЮпітер і Сатурн'),
    (11.26, 17.22, 'cap', '7 р. до н. е.: зійшлися тричі —\nу травні, жовтні й грудні'),
    (17.54, 20.99, 'cap', 'Так вважав ще Кеплер'),
    (21.54, 23.25, 'cap', 'Другий — «зоря-мітла»'),
    (23.71, 30.80, 'cap', '5 р. до н. е.: китайські астрономи\nпонад 70 днів бачили нову зорю'),
    (31.34, 33.35, 'cap', 'комета чи спалах нової'),
    (33.87, 35.72, 'cap', 'Третій — найефектніший'),
    (36.19, 44.40, 'cap', '17 червня 2 р. до н. е.:\nВенера і Юпітер — за 2′ одна від одної'),
    (44.55, 47.43, 'cap', 'Для ока — одна сліпуча зоря'),
    (47.98, 49.67, 'cap', 'Яка гіпотеза вам ближча?'),
    (50.16, 52.30, 'cap', 'Христос народився!'),
]
NAMES = []
SUBS = []
CREDITS = [(0.2, 8.5, 'Небо над Віфлеємом 17.06.2 р. до н. е. — розрахунок · пейзаж — 3D-ілюстрація'),
           (8.5, 21.5, 'Юпітер і Сатурн у 7 р. до н. е. — розрахунок (Astronomy Engine) · зорі: Yale BSC'),
           (21.5, 33.9, 'Комета — художня візуалізація · запис у «Хань шу», 5 р. до н. е.'),
           (33.9, 52.5, 'Венера і Юпітер 17.06.2 р. до н. е. — розрахунок · пейзаж — 3D-ілюстрація')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 14.0
SUBSCRIBE_Y = 500
END_CARD = 52.6
END_TITLE = 'Віфлеємська\nзоря'
NEXT_TEASE = 'Не проґав наступне відео'
_LP = os.path.join(HERE, '..', '..', 'work', 'bethlehem', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
MONTHS = ['січень', 'лютий', 'березень', 'квітень', 'травень', 'червень', 'липень', 'серпень', 'вересень', 'жовтень', 'листопад', 'грудень']
MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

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

def _month_of(day):
    """JS: days from 10 Apr (Gregorian) of 7 BC -> the Julian month name (Julian = Gregorian + 2 days then)"""
    d = 31 + 28 + 31 + 9 + day + 2
    m = 0
    while d >= MDAYS[m % 12] and m < 11: d -= MDAYS[m % 12]; m += 1
    return MONTHS[m]

def DRAW(img, t, H_):
    f_big = H_['font']('Unbounded.ttf', 76, 600)
    f_sub = H_['font']('Commissioner.ttf', 34, 500)
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 500)
    L = _lab(t)
    # the time machine: the year running back
    al = _fade(t, T['spin'] + 0.1, T['js'] + 0.2)
    if al > 0 and 'year' in L:
        y = int(round(L['year']))
        txt = f'{y}' if y >= 1 else f'{1 - y} р. до н. е.'
        _text(img, (540, 330), txt, f_big, SUN_C, alpha=al)
    # Jupiter and Saturn: names, the month, the closeness
    al = _fade(t, T['js'] + 0.2, T['comet'] - 0.1)
    if al > 0:
        for key, nm in (('jupiter', 'Юпітер'), ('saturn', 'Сатурн')):
            p = L.get(key)
            if p: _text(img, (p[0] + 46, p[1] - 4), nm, f_mid, (255, 255, 255), anchor='lm', alpha=al)
        if 'day' in L:
            _text(img, (540, 330), '7 р. до н. е.', f_big, SUN_C, alpha=al)
            _text(img, (540, 410), _month_of(L['day']), f_sub, (215, 222, 236), alpha=al)
        if L.get('sep', 9) < 1.12:
            _text(img, (540, 480), 'лише 1° — дві ширини Місяця', f_sm, (255, 236, 200), alpha=al * min(1.0, (1.12 - L['sep']) / 0.06))
    # the comet
    p = L.get('comet'); al = _fade(t, T['comet'] + 0.6, T['zoom'] - 0.2)
    if al > 0 and p: _text(img, (p[0] - 20, p[1] + 60), '«зоря-мітла»', f_mid, (255, 255, 255), anchor='lm', alpha=al)
    # the telescope: the two discs; then, wide, the one «star»
    fov = L.get('fov')
    if fov is not None and T['zoom'] - 0.2 < t < T['end']:
        al = _fade(t, T['zoom'] + 0.4, T['reveal'] + 1.0) * (1.0 if fov < 2.0 else 0.0)
        for key, nm in (('jupiter', 'Юпітер'), ('venus', 'Венера')):
            p = L.get(key)
            if al > 0 and p: _text(img, (p[0] + 90, p[1]), nm, f_mid, (255, 255, 255), anchor='lm', alpha=al)
        if al > 0: _text(img, (540, 330), 'у телескоп', f_sub, (215, 222, 236), alpha=al)
        al2 = _fade(t, T['reveal'] + 3.6, T['end'] + 0.3)
        pv = L.get('venus')
        if al2 > 0 and pv and fov > 30: _text(img, (pv[0] + 56, pv[1]), 'Венера + Юпітер', f_mid, (255, 255, 255), anchor='lm', alpha=al2)

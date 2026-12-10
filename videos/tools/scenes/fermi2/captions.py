# «Парадокс Фермі», ч. 2 «Великий фільтр» — captions and labels over the frames (render.py).
# Voice: voice_all.mp3 (new opening + the main read + «мабуть, ще попереду»), video time = its own + 0.3 s.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 97.0
HOOK_SIZE = 64
HOOK_Y = 380
CAPTIONS = [
    (-1.0, 4.85, 'hook', 'Життя на Марсі —\nпогана новина?'),
    (5.00, 7.95, 'cap', 'дуже погана новина\nдля людства'),
    (10.50, 11.60, 'hook', 'Чому?'),
    (11.46, 15.70, 1560, 'Галактика величезна і стара —\nале ми не бачимо нікого'),
    (21.17, 28.40, 1560, 'на шляху до зір є крок,\nкрізь який майже ніхто не проходить'),
    (46.90, 50.40, 1760, 'хоча б один крок\nмає бути майже неможливим'),
    (50.90, 56.40, 400, 'на Землі прості клітини\nз’явилися дуже рано'),
    (56.80, 63.30, 400, 'а складна — лише через\n1,5–2 млрд років'),
    (63.80, 65.75, 400, 'і, схоже, лише один раз'),
    (66.27, 68.15, 400, 'можливо, це і є фільтр'),
    (68.62, 71.90, 400, 'тоді ми вже по той бік —\nі, можливо, ми одні'),
    (72.50, 76.85, 400, 'якщо життя є й на Марсі —\nперші кроки легкі'),
    (77.17, 79.95, 400, 'тоді фільтр, мабуть,\nще попереду'),
    (80.18, 82.50, 400, 'і досі його не пройшов ніхто'),
    (82.85, 86.30, 'hook', 'То де ми зараз —\nза фільтром\nчи перед ним?'),
    (86.79, 87.95, 640, 'Пишіть, що думаєте'),
    (88.27, 92.50, 640, 'Далі: наскільки рідкісна\nнаша Земля'),
]
NAMES = [(8.01, 10.40, 'Нік Бостром'), (16.17, 20.90, 'Робін Генсон')]
SUBS = [(8.01, 10.40, 'філософ · 2008'), (16.17, 20.90, 'економіст · 1996')]
CREDITS = [(0.0, 11.0, 'Марс: Solar System Scope (CC BY 4.0, дані NASA) · знахідка — ілюстрація'),
           (11.2, 16.0, 'Галактика: NASA/JPL-Caltech/R. Hurt (ілюстрація)'),
           (16.3, 31.2, 'Ілюстрація'),
           (31.5, 50.6, 'Ілюстрації · Сонце й Земля: Solar System Scope (CC BY 4.0)'),
           (50.9, 72.3, 'Оцінки: життя — понад 3,5 млрд р. тому, еукаріоти — ~1,8–2 млрд р. тому'),
           (72.6, 82.6, 'Ілюстрація · Марс: Solar System Scope (CC BY 4.0)'),
           (83.0, 92.4, 'Земля: Solar System Scope (CC BY 4.0, дані NASA)')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 23.5
SUBSCRIBE_Y = 330
END_CARD = 92.6
END_TITLE = 'Парадокс Фермі\nчастина 2'
NEXT_TEASE = 'Далі: «Рідкісна Земля»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi2', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)
BLUE = (150, 200, 255)
GREEN = (140, 240, 170)
RED = (255, 120, 100)
STEP_NAMES = ['Зоря і планета з водою', 'Молекули, що копіюють себе', 'Найпростіші клітини', 'Складні клітини',
              'Багатоклітинне життя', 'Розум', 'Вихід до інших зір']
SHORT = ['зоря й планета', 'самовідтворення', 'прості клітини', 'складні клітини', 'багатоклітинні', 'розум', 'вихід до зір']

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0, blur=8):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor, align='center', spacing=8)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=8)
    img.alpha_composite(lay)

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def _slot_labels(img, L, f_sm, green_easy=False):
    for s in L.get('slots', []):
        i, x, y, r, a = s[:5]; i = int(i)
        g = s[5] if len(s) > 5 else 0.0
        col = tuple(int(GREY[j] * (1 - g) + GREEN[j] * g) for j in range(3))
        if i <= 3: _text(img, (x + r + 18, y), SHORT[i], f_sm, col, anchor='lm', alpha=a, blur=5)
        else: _text(img, (x - r - 18, y), SHORT[i], f_sm, col, anchor='rm', alpha=a, blur=5)

def DRAW(img, t, H_):
    f_lab = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 31, 600)
    f_name = H_['font']('Commissioner.ttf', 54, 700)
    f_big = H_['font']('Unbounded.ttf', 84, 600)
    f_mid = H_['font']('Unbounded.ttf', 58, 600)
    L = _lab(t); shot = L.get('shot')
    if shot == 'M' and 'jez' in L:
        x, y, a = L['jez']
        a *= _fade(t, 2.6, 10.3, 0.4)
        side, anc = (50, 'lm') if x < 640 else (-50, 'rm')
        _text(img, (x + side, y - 8), 'кратер Єзеро', f_lab, GREEN, anchor=anc, alpha=a, blur=6)
        _text(img, (x + side, y + 36), 'уявна знахідка', f_sm, GREY, anchor=anc, alpha=a, blur=6)
    if shot == 'G' and 'sun' in L:
        x, y = L['sun']; _text(img, (x + 34, y), 'ми', f_sm, BLUE, anchor='lm', alpha=_fade(t, 11.7, 15.9, 0.4), blur=6)
    if shot == 'F':
        _text(img, (540, 1720), 'мертва речовина', f_sm, GREY, alpha=_fade(t, 21.3, 28.4, 0.4), blur=6)
        _text(img, (540, 585), 'зоряна цивілізація', f_sm, SUN_C, alpha=_fade(t, 21.3, 28.4, 0.4), blur=6)
        al = _fade(t, 28.63, 31.5, 0.35)
        _text(img, (540, 700), 'Великий фільтр', f_mid, RED, alpha=al)
    if shot == 'S':
        _text(img, (540, 420), 'Ось ці кроки', f_mid, (245, 245, 250), alpha=_fade(t, 31.5, 32.95, 0.3))
        if 'name' in L:
            i, a = L['name']; i = int(i)
            _text(img, (540, 330), f'{i + 1}', f_mid, SUN_C, alpha=a)
            _text(img, (540, 425), STEP_NAMES[i], f_name, (245, 245, 250), alpha=a)
        _slot_labels(img, L, f_sm)
        if 'bar' in L:
            x, y, a = L['bar']; _text(img, (x + 120, y - 120), 'фільтр?', f_lab, RED, alpha=a, blur=6)
    if shot == 'T':
        ax, ta, head = L.get('axis', [200, 0, 4.5])
        for ga, s in ((4.5, '4,5'), (4, '4'), (3, '3'), (2, '2'), (1, '1'), (0, '0')):
            y = 560 + (1700 - 560) * ga / 4.5
            _text(img, (ax - 30, y), s, f_sm, GREY, anchor='rm', alpha=ta * (0.9 if ga >= head - 0.01 else 0.4), blur=5)
        _text(img, (ax + 40, 560), 'сьогодні', f_sm, GREY, anchor='lm', alpha=ta * 0.6 * (1 - _fade(t, 69.3, 99, 0.5)), blur=5)
        _text(img, (ax, 1760), 'млрд років тому', f_sm, GREY, alpha=_fade(t, 50.9, 72.4, 0.4) * 0.9, blur=5)
        if 'p1' in L:
            x, y, a = L['p1']
            _text(img, (x + 140, y - 22), 'прості клітини', f_lab, GREEN, anchor='lm', alpha=a, blur=6)
            _text(img, (x + 140, y + 24), 'понад 3,5 млрд років тому', f_sm, GREY, anchor='lm', alpha=a, blur=6)
        if 'wait' in L:
            x, y, a, f = L['wait']
            _text(img, (x + 22, y - 20), '1,5–2 млрд', f_sm, SUN_C, anchor='lm', alpha=a * min(1.0, f * 3), blur=5)
            _text(img, (x + 22, y + 20), 'років', f_sm, SUN_C, anchor='lm', alpha=a * min(1.0, f * 3), blur=5)
        if 'p2' in L:
            x, y, a = L['p2']
            _text(img, (x + 170, y - 22), 'складна клітина', f_lab, (210, 190, 255), anchor='lm', alpha=a, blur=6)
            _text(img, (x + 170, y + 24), '~2 млрд років тому', f_sm, GREY, anchor='lm', alpha=a, blur=6)
            _text(img, (x + 170, y + 80), 'один раз', f_sm, SUN_C, anchor='lm', alpha=a * _fade(t, 63.9, 72.4, 0.4), blur=6)
        if 'filt' in L:
            x, y, a = L['filt']; _text(img, (x, y + 58), 'фільтр?', f_lab, RED, alpha=a, blur=6)
        if 'us' in L:
            x, y, a = L['us']; _text(img, (x + 75, y), 'ми', f_lab, BLUE, anchor='lm', alpha=a, blur=6)
    if shot == 'R':
        if 'mars' in L:
            x, y, r, a = L['mars']; _text(img, (x, y + r + 40), 'Марс', f_sm, (255, 170, 130), alpha=a, blur=6)
        _slot_labels(img, L, f_sm)
        if 'bar' in L:
            x, y, a = L['bar']
            _text(img, (960, 560), 'фільтр', f_lab, RED, alpha=a, blur=6)
        sl = [s for s in L.get('slots', []) if int(s[0]) == 5]
        if sl and t > 77.2:
            _, x, y, r, a = sl[0][:5]
            _text(img, (x - r - 18, y + 42), 'ми тут', f_sm, BLUE, anchor='rm', alpha=_fade(t, 77.4, 82.6, 0.4), blur=5)

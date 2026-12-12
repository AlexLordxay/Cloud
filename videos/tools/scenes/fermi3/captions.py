# «Парадокс Фермі», ч. 3 «Рідкісна Земля» — captions and labels over the frames (render.py).
# Voice: voice_all.mp3 (the read + a new last sentence), video time = its own + 0.3 s.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 98.5
HOOK_SIZE = 64
HOOK_Y = 380
CAPTIONS = [
    (-1.0, 4.60, 'hook', 'Понад 6 000 планет\nбіля інших зір'),
    (5.05, 7.94, 'hook', 'і жодної справді\nсхожої на Землю'),
    (8.45, 10.44, 'cap', 'Можливо, це не випадковість'),
    (18.96, 22.30, 1450, 'прості мікроби — можливо, всюди'),
    (22.65, 26.42, 1450, 'а складному життю потрібен\nцілий ланцюжок везінь'),
    (60.15, 62.34, 1450, 'і клімат шалено змінювався б'),
    (62.80, 65.23, 1500, 'кожна умова окремо — не рідкість'),
    (65.57, 67.27, 1500, 'рідкість — усі разом'),
    (67.79, 69.39, 'hook', 'Але є й заперечення'),
    (69.81, 78.11, 400, 'за даними «Кеплера» кам’яниста планета\nу зоні життя — приблизно в кожної 2–3\nзорі, схожої на Сонце'),
    (78.50, 81.35, 400, 'а роль Юпітера-щита\nдосі під сумнівом'),
    (81.84, 85.41, 'hook', 'Щасливий виняток —\nчи одні з мільярдів?'),
    (85.84, 86.98, 1600, 'Пишіть, що думаєте'),
    (87.40, 93.60, 1600, 'Далі: гіпотеза «зоопарку» —\nа раптом за нами спостерігають?'),
]
NAMES = [(10.88, 18.41, 'Рідкісна Земля'),
         (26.93, 32.03, 'Тиха околиця'), (32.40, 35.10, 'Рідка вода'), (35.51, 38.01, 'Тектоніка плит'),
         (38.37, 41.27, 'Магнітне поле'), (41.69, 46.08, 'Юпітер'), (46.53, 53.40, 'Великий Місяць'), (53.71, 59.80, 'Без Місяця')]
SUBS = [(10.88, 18.41, 'гіпотеза П. Ворда і Д. Браунлі · 2000'),
        (26.93, 32.03, 'Галактики — подалі від наднових'), (32.40, 35.10, 'правильна відстань від зорі'),
        (35.51, 38.01, 'земний «термостат»'), (38.37, 41.27, 'щит від сонячного вітру'),
        (41.69, 46.08, 'можливо, відкидав частину комет'), (46.53, 53.40, 'тримає нахил осі біля 23°'),
        (53.71, 59.80, 'вісь могла б хитатися до ~80° (розрахунок)')]
CREDITS = [(0.0, 10.6, 'Планети — ілюстрація (текстури Solar System Scope, CC BY 4.0)'),
           (10.7, 26.4, 'Земля: Solar System Scope (CC BY 4.0, дані NASA) · планети — ілюстрація'),
           (26.6, 32.0, 'Галактика: NASA/JPL-Caltech/R. Hurt · зона — оцінка Lineweaver et al., 2004'),
           (32.2, 35.1, 'Не в масштабі · зона рідкої води — оцінка Kasting et al., 1993'),
           (35.3, 38.0, 'Межі плит: P. Bird, 2003; Nordpil (ODC-By)'),
           (38.2, 41.3, 'Ілюстрація, не в масштабі'),
           (41.5, 46.1, 'Юпітер: Solar System Scope (CC BY 4.0) · траєкторії — модель'),
           (46.3, 62.2, 'Не в масштабі · нахил без Місяця — Laskar et al., Nature, 1993'),
           (62.5, 67.3, 'Ілюстрація'),
           (67.5, 78.2, 'Оцінка: Bryson et al., 2021 (дані «Кеплера») · ілюстрація'),
           (78.3, 81.4, 'Ілюстрація'),
           (81.6, 93.6, 'Земля: Solar System Scope (CC BY 4.0, дані NASA) · ілюстрація')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 23.0
SUBSCRIBE_Y = 330
END_CARD = 93.8
END_TITLE = 'Парадокс Фермі\nчастина 3'
NEXT_TEASE = 'Далі: гіпотеза «зоопарку»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi3', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)
BLUE = (150, 200, 255)
GREEN = (140, 240, 170)
RED = (255, 130, 110)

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

def _brackets(img, x, y, r, col, alpha):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    s = r * 1.25 + 12; L = max(14, s * 0.35); c = col + (int(235 * alpha),)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = x + sx * s, y + sy * s
            d.line([(x0, y0), (x0 - sx * L, y0)], fill=c, width=3); d.line([(x0, y0), (x0, y0 - sy * L)], fill=c, width=3)
    g = lay.filter(ImageFilter.GaussianBlur(4)); img.alpha_composite(g); img.alpha_composite(lay)

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def DRAW(img, t, H_):
    f_lab = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 31, 600)
    f_big = H_['font']('Unbounded.ttf', 84, 600)
    L = _lab(t); shot = L.get('shot')
    if shot == 'A' and 'ret' in L:
        x, y, r, a = L['ret']
        _brackets(img, x, y, r, (255, 140, 120), a)
        _text(img, (x, y + r * 1.25 + 44), 'не схожа', f_sm, RED, alpha=a, blur=6)
    if shot == 'C':
        if 'sun' in L:
            x, y = L['sun']; _text(img, (x + 34, y), 'ми', f_sm, BLUE, anchor='lm', alpha=_fade(t, 27.0, 32.2, 0.4), blur=6)
        if 'zone' in L:
            x, y, a = L['zone']; _text(img, (min(x, 900), y), 'зона життя\n(оцінка)', f_sm, GREEN, alpha=a * _fade(t, 27.0, 32.2, 0.4), blur=6)
        if 'core' in L:
            x, y, a = L['core']; _text(img, (x, y - 120), 'тісно й небезпечно', f_sm, RED, alpha=a * _fade(t, 28.6, 32.2, 0.4), blur=6)
    if shot == 'D':
        al = _fade(t, 32.5, 35.3, 0.4)
        for key, s, col, dy in (('venus', 'Венера —\nнадто гаряче', (255, 190, 140), -62), ('earth', 'Земля', BLUE, -55),
                                ('mars', 'Марс —\nнадто холодно', (255, 160, 130), 62)):
            if key in L:
                x, y, r = L[key]; _text(img, (min(max(x, 140), 940), y + dy), s, f_sm, col, alpha=al, blur=6)
        if 'zone' in L:
            x, y, a = L['zone']; _text(img, (540, 1215), 'зона рідкої води (оцінка)', f_sm, GREEN, alpha=a * al, blur=6)
    if shot == 'H' and 'tilt' in L:
        th, x, y = L['tilt']
        _text(img, (x + 40, y - 10), f'{th:.0f}°', f_lab, SUN_C, anchor='lm', alpha=_fade(t, 49.3, 62.5, 0.4), blur=6)
        if 'moon' in L and t < 54.0:
            mx, my, mr = L['moon']; _text(img, (mx, my + mr + 34), 'Місяць', f_sm, GREY, alpha=_fade(t, 46.6, 53.9, 0.4), blur=6)
        ice, heat = L.get('clim', [0, 0])
        if ice > 0.3: _text(img, (540, 1380), 'лід', f_lab, (200, 230, 255), alpha=min(1.0, (ice - 0.3) * 3), blur=6)
        if heat > 0.3: _text(img, (540, 1380), 'спека', f_lab, (255, 170, 110), alpha=min(1.0, (heat - 0.3) * 3), blur=6)
    if shot == 'K':
        if 'count' in L and t > 70.6:
            n, m = L['count']
            _text(img, (540, 1740), f'з планетою в зоні життя: {int(n)} з {int(m)} зір', f_sm, GREEN, alpha=_fade(t, 70.6, 78.2, 0.4), blur=6)
        if 'out' in L:
            x, y, f = L['out']; _text(img, (min(x, 900), y - 40), 'відкидає?', f_sm, BLUE, alpha=min(1.0, f * 2), blur=6)
        if 'in' in L:
            x, y, f = L['in']; _text(img, (max(x, 200), y + 40), 'чи кидає до нас?', f_sm, RED, alpha=min(1.0, f * 2), blur=6)

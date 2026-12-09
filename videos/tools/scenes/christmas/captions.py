# «Перша зоря Святвечора» — captions and labels over the frames (frames.py).
# Voice (scene.json parts): video time = the read's own time + 0.3 s; before the last question a 2-s pause (76.45 s).
# Phrase times measured on the voice (ffmpeg silencedetect, -32 dB, 0.09 s). Labels on the sky follow the positions
# frames.py wrote to work/christmas/labels.json (the bands, Capella, the stars of the illustration, the Bethlehem guesses).
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 83.0
HOOK_SIZE = 66
HOOK_Y = 470
CAPTIONS = [
    (-1.0, 4.30, 'hook', 'Яка вона —\nперша зоря\nСвятвечора?'),
    (4.42, 7.55, 'cap', 'Цього Святвечора — найбільша\nповня 2026 року'),
    (8.15, 12.84, 'cap', 'До вечері сідають, коли\nзасвітиться перша зоря'),
    (13.38, 15.80, 'cap', 'Гляньте на схід'),
    (16.17, 19.88, 'cap', 'Темно-синя смуга —\nтінь нашої Землі'),
    (20.33, 26.04, 'cap', 'Рожева над нею — пояс Венери:\nпроміння Сонця, яке вже зайшло'),
    (26.70, 29.25, 'cap', 'Перша зоря на сході'),
    (32.00, 33.84, 'cap', 'Насправді це чотири зорі'),
    (34.24, 39.10, 'cap', 'Дві жовті гігантки — у 12 і 9 разів\nбільші за Сонце'),
    (39.54, 40.95, 'cap', 'і два червоні карлики'),
    (41.40, 44.55, 'cap', 'Її світло летіло до нас\nмайже 43 роки'),
    (45.13, 48.65, 'cap', 'Воно вирушило в дорогу\nна початку 1984-го'),
    (49.07, 50.70, 'cap', 'коли наші батьки\nсамі були дітьми'),
    (51.23, 56.25, 'cap', 'Схід повні — о 16:05,\nна північному сході'),
    (56.70, 60.45, 'cap', 'Цього дня Місяць найближче\nдо Землі за весь рік'),
    (61.01, 63.75, 'cap', 'Найбільша повня 2026 року'),
    (64.30, 66.10, 'cap', 'А яку зорю бачили волхви?'),
    (66.52, 68.40, 'cap', 'Астрономи досі сперечаються'),
    (76.45, 79.50, 'hook', 'Хто у вашій\nродині першим\nпобачить зорю?'),
]
NAMES = [(29.66, 31.55, 'Капелла')]
SUBS = [(29.66, 31.55, '42,9 світлового року від нас')]
CREDITS = [(0.0, 31.6, 'Село — 3D-ілюстрація · небо Києва 24.12.2026 — розрахунок'),
           (31.9, 41.3, 'Ілюстрація: розміри зір і Сонця — в масштабі, відстані — ні'),
           (41.5, 51.0, 'Село — 3D-ілюстрація · небо — розрахунок'),
           (51.1, 64.2, 'Місяць 24.12.2026 о 16:50 — розрахунок · 3D-ілюстрація'),
           (66.6, 74.3, 'Ілюстрація гіпотез про Віфлеємську зорю'),
           (74.5, 79.6, 'Село — 3D-ілюстрація')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 66.7
SUBSCRIBE_Y = 330
END_CARD = 79.8
END_TITLE = 'Перша зоря\nСвятвечора'
NEXT_TEASE = 'Напишіть у коментарях'
# the years flying by while the child at the window waits (the light left Capella early in 1984)
TICKER = [(45.4, 48.6, 1984, 2026, 45.0, 50.9)]

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'christmas', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)
PINK = (238, 186, 214)
BLUE = (170, 192, 240)

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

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

def _band(img, y, text, fnt, col, alpha, k):
    """a label laid along a band of the sky: thin lines growing out to both sides of the words"""
    if alpha <= 0: return
    d0 = ImageDraw.Draw(Image.new('L', (1, 1))); b = d0.textbbox((540, y), text, font=fnt, anchor='mm')
    half = (b[2] - b[0]) / 2 + 22
    L = 300 * _out(k)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sgn in (-1, 1):
        x0 = 540 + sgn * half; x1 = x0 + sgn * L
        d.line((x0, y, x1, y), fill=col + (int(200 * alpha),), width=3)
    img.alpha_composite(lay)
    _text(img, (540, y), text, fnt, col, alpha=alpha, blur=6)

def _ring(img, x, y, r, col, alpha, width=3):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(220 * alpha),), width=width)
    img.alpha_composite(lay)

def DRAW(img, t, H_):
    f_lab = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 600)
    f_cnt = H_['font']('Unbounded.ttf', 84, 600)
    L = _lab(t)
    shot = L.get('shot')
    # the Earth's shadow and the Belt of Venus: labels along the bands as they're named
    if shot == 'bands':
        if 'shadow' in L:
            y = L['shadow'][1] + 34
            _band(img, y, 'тінь Землі', f_lab, BLUE, _fade(t, 16.3, 26.5, 0.5), (t - 16.3) / 0.9)
        if 'belt' in L:
            y = L['belt'][1] - 6
            _band(img, y, 'пояс Венери', f_lab, PINK, _fade(t, 20.5, 26.5, 0.5), (t - 20.5) / 0.9)
    # Capella: a ring round the first star as it lights up
    if shot == 'first' and 'capella' in L:
        x, y = L['capella']
        al = _fade(t, 27.0, 30.6, 0.5) * min(1.0, max(0.0, (y - 300) / 150))
        _ring(img, x, y, 46 + 6 * math.sin(t * 2.0), SUN_C, al * 0.85)
        if al > 0: _text(img, (x, y + 92), 'перша зоря', f_sm, SUN_C, alpha=al, blur=6)
    # the four stars of Capella (the illustration)
    if shot == 'capella':
        for key, txt, a, col in (('Aa', 'Капелла Aa\n×12 Сонця', 35.6, SUN_C), ('Ab', 'Капелла Ab\n×9 Сонця', 36.9, (250, 226, 170))):
            if key in L:
                x, y, r = L[key]
                _text(img, (x, y + r + 70), txt, f_sm, col, alpha=_fade(t, a, 41.2, 0.4), blur=6)
        if 'sun' in L:
            x, y, r = L['sun']
            _text(img, (x, y + r + 40), 'Сонце', f_sm, GREY, alpha=_fade(t, 37.9, 41.2, 0.4), blur=6)
        if 'dwarfs' in L:
            x, y, k = L['dwarfs']
            _text(img, (x - 10, y + 62), 'червоні\nкарлики', f_sm, (255, 150, 120), alpha=_fade(t, 39.5, 41.2, 0.4) * k, blur=6)
    # the light's way down: a counter of years as it runs
    if shot == 'ray':
        al = _fade(t, 41.5, 45.0, 0.4)
        if al > 0:
            v = int(round(43 * _out((t - 41.5) / 2.9)))
            word = 'рік' if v % 10 == 1 and v % 100 != 11 else ('роки' if 2 <= v % 10 <= 4 and not 12 <= v % 100 <= 14 else 'років')
            _text(img, (760, 560), f'{v}', f_cnt, SUN_C, alpha=al)
            _text(img, (760, 640), f'{word} у дорозі', f_sm, GREY, alpha=al, blur=6)
    # the Moon: how near it is
    if shot == 'moon':
        al = _fade(t, 57.2, 63.9, 0.5)
        if al > 0:
            v = int(round(356729 * _out((t - 57.2) / 1.8)))
            _text(img, (540, 1150), f'{v:,}'.replace(',', ' ') + ' км', f_cnt, (240, 235, 225), alpha=al)
            _text(img, (540, 1235), 'від Землі в мить повні', f_sm, GREY, alpha=al, blur=6)
    # what did the Magi see: the guesses, named as they appear
    if shot == 'magi':
        for key, txt, a, b in (('conj', 'Юпітер і Сатурн\n7 р. до н. е.', 68.9, 70.9), ('comet', 'комета?', 71.1, 71.95), ('nova', 'нова зоря?', 72.0, 74.0)):
            if key in L:
                x, y, k = L[key]
                _text(img, (x, y + 110), txt, f_lab, (240, 236, 226), alpha=_fade(t, a, b, 0.3) * k, blur=6)

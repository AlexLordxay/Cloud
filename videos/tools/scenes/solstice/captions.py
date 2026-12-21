# «Найдовша ніч року» — captions over the frames (render.py writes the screen positions to work/solstice/labels.json).
# Voice: the whole read at +0.6 s (scene.json). compose.py draws all this at 1080 x 1920.
import json, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 56.5
HOOK_SIZE = 66
HOOK_Y = 1560
CAPTIONS = [
    (-1.0, 3.35, 'hook', 'Найдовша ніч року'),
    (3.64, 8.45, 'cap', 'Сьогодні о 22:50 —\nзимове сонцестояння'),
    (8.84, 15.05, 'cap', 'Вісь Землі нахилена:\nпівніч відвернута від Сонця'),
    (15.40, 20.75, 'cap', 'За полярним колом —\nполярна ніч'),
    (21.20, 26.55, 'cap', 'Найкоротший день в Україні —\nу Чернігові: 7 год 50 хв'),
    (26.89, 28.85, 'cap', 'Київ: 8 год'),
    (29.15, 31.80, 'cap', 'Південь Криму: 8 год 50 хв'),
    (32.23, 37.25, 'cap', 'Найраніший захід Сонця\nвже минув — 12 грудня'),
    (37.58, 39.40, 'cap', 'Вечори вже довшають'),
    (39.68, 42.95, 'cap', 'А ранки темнішатимуть\nдо Нового року'),
    (43.34, 48.70, 'cap', 'Відтепер день лише прибуває:\nдо кінця січня — +1 год 14 хв'),
    (49.13, 50.60, 'cap', 'З поверненням світла!'),
    (51.13, 53.80, 'cap', 'А ви вже чекаєте на весну?'),
]
NAMES = []
SUBS = []
CREDITS = [(0.2, 43.0, 'Земля: NASA Blue Marble, Black Marble · положення Сонця — розрахунок на 21.12.2026'),
           (43.0, 54.0, 'Художня візуалізація · Земля: NASA Blue Marble, Black Marble')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 17.0
END_CARD = 54.0
END_TITLE = 'Найдовша\nніч року'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'solstice', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor, align='center', spacing=8)
    sh = sh.filter(ImageFilter.GaussianBlur(8)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=8)
    img.alpha_composite(lay)

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def _clampx(x, w=170):
    return min(1080 - w, max(w, x))

def _dot(img, x, y, alpha):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=(255, 225, 160, int(60 * alpha)))
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(255, 240, 210, int(255 * alpha)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))

def DRAW(img, t, H_):
    f_mid = H_['font']('Commissioner.ttf', 42, 600)
    f_clk = H_['font']('Unbounded.ttf', 50, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 500)
    L = _lab(t)
    for key, name, a, b in (('chernihiv', 'Чернігів', 22.0, 26.6), ('kyiv', 'Київ', 26.6, 29.0), ('crimea', 'Ялта', 29.0, 31.9)):
        al = _fade(t, a, b)
        if al > 0 and L.get(key):
            x, y = L[key]
            if 40 < x < 1040 and 300 < y < 1300:
                _dot(img, x, y, al)
                _text(img, (_clampx(x, 150), y - 52), name, f_mid, (255, 255, 255), alpha=al)
    # the dusk: Kyiv
    al = _fade(t, 32.6, 42.9)
    if al > 0 and L.get('kyiv'):
        x, y = L['kyiv']
        if 40 < x < 1040 and 300 < y < 1300:
            _dot(img, x, y, al * 0.9)
            _text(img, (_clampx(x, 150), y - 52), 'Київ', f_mid, (255, 255, 255), alpha=al)

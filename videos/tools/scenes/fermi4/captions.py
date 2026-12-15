# «Гіпотеза зоопарку» (парадокс Фермі, ч. 4) — captions over render.py's frames, as in part 3 (and the videos before the
# series): a caption for each phrase, the big numbers up top, small names on things. Voice: voice_raw.mp3 from 0.3 s.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 87.0
HOOK_SIZE = 66
HOOK_Y = 1450
CAPTIONS = [
    (-1.0, 5.55, 'hook', 'Понад 60 років\nми слухаємо небо —\nі чуємо тишу'),
    (6.10, 9.72, 'cap', 'А раптом ця тиша —\nне випадковість, а правило?'),
    (10.25, 16.24, 'cap', 'Радіоастроном Джон Болл\nзапропонував гіпотезу зоопарку'),
    (16.67, 24.96, 'cap', 'Більшість схожих на Землю\nпланет у Всесвіті — старші за нашу'),
    (25.37, 28.81, 'cap', 'Тож сусіди можуть випереджати\nнас на мільйони років'),
    (29.18, 32.96, 'cap', 'Вони могли б давно нас помітити —\nі вирішити не втручатися'),
    (33.44, 38.93, 'cap', '«Найкращий зоопарк — той, де звірі\nнавіть не знають про доглядачів»'),
    (39.41, 42.95, 'cap', 'Може, нас не чіпають, щоб не\nзламати нашу власну історію'),
    (43.44, 45.97, 'cap', 'А може, чекають,\nдоки ми доростемо'),
    (46.40, 49.34, 'cap', 'Є й крайня версія —\nгіпотеза планетарію'),
    (49.79, 52.72, 'cap', 'Усе небо, яке ми бачимо, —\nлише декорація'),
    (53.11, 58.39, 'cap', 'Сам Болл визнав: якщо вони\nне хочуть, щоб їх знайшли, —\nми їх і не знайдемо'),
    (58.80, 60.93, 'cap', 'Тож довести цю гіпотезу\nнеможливо'),
    (61.41, 62.97, 'cap', 'І в неї є слабке місце'),
    (63.41, 69.24, 'cap', 'Правило мали б мільйони років\nвиконувати всі цивілізації\nГалактики — без жодного винятку'),
    (69.67, 71.68, 'cap', 'Вистачило б одного порушника'),
    (72.19, 75.23, 'cap', 'То ми одні — чи живемо\nв чужому заповіднику?'),
    (75.70, 76.81, 'cap', 'Пишіть, що думаєте'),
    (77.22, 82.10, 'cap', 'Далі — найтемніша відповідь:\n«темний ліс»'),
]
NAMES = []
SUBS = []
CREDITS = [(0.0, 6.3, 'Небо: ESO/S. Brunier (CC BY 4.0) · радіотелескоп — художня візуалізація'),
           (6.5, 10.2, 'Земля: NASA Blue Marble / Black Marble'),
           (10.4, 16.4, 'Небо: ESO/S. Brunier (CC BY 4.0)'),
           (16.6, 25.0, 'Галактика: NASA/JPL-Caltech/R. Hurt · точки — ілюстрація · оцінка: Lineweaver, 2001'),
           (25.2, 29.2, 'Небо: ESO/S. Brunier · системи: Open Exoplanet Catalogue'),
           (29.3, 35.4, 'Місяць і Земля: дані NASA · художня візуалізація'),
           (35.6, 46.4, 'Земля: NASA Blue Marble / Black Marble · художня візуалізація'),
           (46.6, 53.3, 'Небо: ESO/S. Brunier · купол — ілюстрація (гіпотеза Бакстера, 2001)'),
           (53.6, 61.0, 'Небо: ESO/S. Brunier · радіотелескоп — художня візуалізація'),
           (61.2, 71.8, 'Галактика: NASA/JPL-Caltech/R. Hurt · цивілізації — ілюстрація'),
           (72.0, 82.2, 'Земля: NASA Blue Marble / Black Marble · художня візуалізація')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 25.5
END_CARD = 82.3
END_TITLE = 'Гіпотеза зоопарку'
NEXT_TEASE = 'Далі: «темний ліс»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi4', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
GOLD = (243, 185, 100)
SOFT = (200, 208, 224)
GREYL = (200, 208, 224)
BLUE = (150, 200, 255)

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

def _fit(H_, file, size, wght, s, maxw):
    while size > 20:
        f = H_['font'](file, size, wght)
        if max(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(l, font=f) for l in s.split('\n')) <= maxw: return f
        size -= 4
    return H_['font'](file, size, wght)

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor, align='center', spacing=8)
    sh = sh.filter(ImageFilter.GaussianBlur(8)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.multiline_text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor, align='center', spacing=8); img.alpha_composite(lay)

def _lab(t):
    return LAB.get(str(min(int(round(t * 30)), int(DURATION * 30) - 1)), {})

def DRAW(img, t, H_):
    W, H = img.size
    f_sm = H_['font']('Commissioner.ttf', 34, 500)
    L = _lab(t); shot = L.get('shot')
    block, f_tick, f_lab, SUN = H_['draw_block'], H_['f_tick'], H_['f_end3'], H_['SUN']     # the numbers as in the earlier videos
    def top(a, b, big, small, col=SUN):
        al = H_['ease'](_fade(t, a, b, 0.35))
        if al > 0:
            block(img, big, f_tick, 330, al, fill=col)
            if small: block(img, small, f_lab, 430 if '\n' not in small else 450, al, fill=GREYL)
    top(0.3, 5.55, '1960', 'перший пошук сигналів —\nпроєкт «Озма», Френк Дрейк')
    top(10.25, 16.24, '1973', 'гіпотеза «зоопарку»\nДжон Болл')
    top(16.67, 24.96, '≈ 1,8 млрд', 'років — на стільки в середньому\nвони старші за Землю (оцінка)')
    if shot == 'G' and 'sun' in L:
        x, y = L['sun']; _text(img, (x + 36, y), 'ми', f_sm, BLUE, anchor='lm', alpha=_fade(t, 17.0, 25.0))
    top(46.40, 52.72, '2001', 'гіпотеза планетарію\nСтівен Бакстер')
    if shot == 'MO' and t < 35.4:
        al = _fade(t, 29.6, 35.2)
        _text(img, (W / 2, 1180), 'Земля', f_sm, SOFT, alpha=al * 0.9)

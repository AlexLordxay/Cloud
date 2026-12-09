# «Твій місяць народження», ч. 1 (січень–червень) — captions and titles over the frames.
# Voice (scene.json parts): video time = the read's own time + 0.3 s; before the last question a 2-s pause.
# Phrase times measured on the voice (ffmpeg silencedetect, -40 dB, 0.25 s). Shots dissolve; titles of a month
# come in with its name in the voice. Up top: a strip of the months (the current one lit), the month's name, the phenomenon.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 77.0
HOOK_SIZE = 64
HOOK_Y = 420
CAPTIONS = [
    (-1.0, 4.05, 'hook', 'Знайди свій місяць\nнародження —\nі своє диво в небі!'),
    (5.47, 11.46, 'cap', 'Земля найближче до Сонця —\nна 5 млн км ближче, ніж улітку'),
    (11.86, 13.62, 'cap', 'А ще — Квадрантиди:'),
    (13.87, 16.98, 'cap', 'зорепад, пік якого триває\nлише кілька годин'),
    (18.41, 22.68, 'cap', 'Після сутінків на заході —\nледь помітна світла піраміда'),
    (23.07, 24.28, 'cap', 'зодіакальне світло'),
    (24.58, 27.34, 'cap', 'Це Сонце підсвічує\nпил між планетами'),
    (29.93, 34.32, 'cap', 'Магнітні бурі в цю пору вдвічі\nчастіші, ніж улітку чи взимку'),
    (34.63, 36.33, 'cap', 'сезон полярних сяйв'),
    (37.59, 40.47, 'cap', 'Ліриди — найдавніший\nвідомий зорепад'),
    (40.72, 44.47, 'cap', 'Китайці записали його\n2700 років тому:'),
    (44.98, 46.77, 'cap', '«зорі падали, мов дощ»'),
    (47.96, 50.67, 'cap', 'Ета-Акваріди —\nпил комети Галлея'),
    (50.94, 54.98, 'cap', 'Сама комета повернеться\nлише у 2061 році'),
    (56.27, 61.27, 'cap', 'Сріблясті хмари — найвищі на Землі:\n~80 км над нами'),
    (61.71, 64.80, 'cap', 'Сонце вже зайшло,\nа їх іще освітлює'),
    (65.22, 67.36, 1690, 'Липень — грудень —\nу другій частині'),
    (67.74, 69.6, 1690, 'Підпишись, щоб не пропустити'),
    (71.44, 73.2, 'hook', 'А який\nтвій місяць?'),
]
# the months: (from, to, index); the phenomenon line under the name: (from, to, text)
MONTH_T = [(4.45, 17.4, 0), (17.45, 27.7, 1), (27.8, 36.6, 2), (36.7, 47.0, 3), (47.15, 55.3, 4), (55.45, 65.1, 5)]
PHEN = [(4.45, 11.7, 'Перигелій'), (11.8, 17.4, 'Квадрантиди'), (17.45, 27.7, 'Зодіакальне світло'),
        (27.8, 29.85, 'Рівнодення'), (29.9, 36.6, 'Сезон полярних сяйв'), (36.7, 47.0, 'Ліриди'),
        (47.15, 55.3, 'Ета-Акваріди'), (55.45, 65.1, 'Сріблясті хмари')]
STRIP = ['СІЧ', 'ЛЮТ', 'БЕР', 'КВІ', 'ТРА', 'ЧЕР']
MONTHS = ['Січень', 'Лютий', 'Березень', 'Квітень', 'Травень', 'Червень']
CREDITS = [(4.6, 11.9, 'Сонце: NASA/SDO (AIA 304 Å)'),
           (12.0, 17.4, 'Художня візуалізація'),
           (17.5, 24.4, 'Зодіакальне світло, Паранал, Чилі: ESO/Y. Beletsky (CC BY 4.0)'),
           (24.5, 27.7, 'Зодіакальне світло, Юта, 1.03.2021: NASA/JPL-Caltech'),
           (27.8, 36.6, 'Полярні сяйва з МКС: NASA'),
           (36.7, 47.0, 'Метеор Лірид з МКС, 22.04.2012: NASA'),
           (47.15, 55.3, 'Комета Галлея, 1986: NASA/W. Liller'),
           (55.45, 61.4, 'Сріблясті хмари над Києвом: Alexey laa (CC BY-SA 4.0)'),
           (61.6, 65.1, 'Сріблясті хмари з МКС: NASA')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 67.6
SUBSCRIBE_Y = 330
END_CARD = 73.6
END_TITLE = 'Твій місяць\nнародження'
NEXT_TEASE = 'Далі: липень — грудень'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'birth_month1', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)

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

def _out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

# counters: (from, to, count from, count to, kind, label, colour); kind: 'km' 152.1 -> 147.1, 'year', 'int', 'x'
COUNTERS = [
    (5.6, 11.4, 152.1, 147.1, 'mkm', 'відстань до Сонця', (255, 255, 255)),
    (30.0, 34.3, 1.0, 2.0, 'x', 'магнітних бур біля рівнодень', SUN_C),
    (40.75, 46.7, 2026, -687, 'year', 'перший запис про Ліриди', SUN_C),
    (51.0, 54.95, 2026, 2061, 'year', 'комета Галлея повернеться', SUN_C),
    (57.8, 61.25, 0, 80, 'km', 'висота сріблястих хмар', (235, 245, 255)),
]
COUNT_Y = 1215

def _count_text(kind, v):
    if kind == 'mkm': return f'{v:.1f}'.replace('.', ',') + ' млн км'
    if kind == 'km': return f'≈ {int(round(v))} км'
    if kind == 'x': return f'×{v:.1f}'.replace('.0', '').replace('.', ',')
    if kind == 'year':
        y = int(round(v))
        return f'{-y} р. до н. е.' if y <= 0 else f'{y} р.'
    return str(int(round(v)))

def _shimmer_text(img, xy, s, fnt, fill, alpha, k):
    # the month's name with a light running across it once (k: 0..1 the band's way, outside it: plain text)
    _text(img, xy, s, fnt, fill, alpha=alpha)
    if not 0 < k < 1 or alpha <= 0: return
    d0 = ImageDraw.Draw(Image.new('L', (1, 1))); b = d0.textbbox(xy, s, font=fnt, anchor='mm')
    m = Image.new('L', img.size, 0); ImageDraw.Draw(m).text(xy, s, font=fnt, fill=255, anchor='mm')
    w = b[2] - b[0]; cx = b[0] - 80 + (w + 160) * k
    band = Image.new('L', img.size, 0); bd = ImageDraw.Draw(band)
    for i in range(-60, 61, 4):
        v = int(255 * (1 - abs(i) / 60) ** 1.5 * alpha * 0.85)
        bd.polygon([(cx + i - 30, b[1] - 10), (cx + i + 4 - 30, b[1] - 10), (cx + i + 4 + 30, b[3] + 10), (cx + i + 30, b[3] + 10)], fill=v)
    from PIL import ImageChops
    a = ImageChops.multiply(m, band)
    lay = Image.new('RGBA', img.size, (255, 248, 228, 0)); lay.putalpha(a)
    img.alpha_composite(lay)

def DRAW(img, t, H_):
    f_strip = H_['font']('Commissioner.ttf', 30, 700)
    f_month = H_['font']('Unbounded.ttf', 92, 600)
    f_phen = H_['font']('Commissioner.ttf', 42, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 600)
    cur = None
    for a, b, k in MONTH_T:
        if a - 0.5 <= t < b + 0.5: cur = (a, b, k)
    # the strip of months: shows while a month is on
    sa = _fade(t, MONTH_T[0][0], MONTH_T[-1][1], 0.6)
    if sa > 0:
        n = len(STRIP); x0, dx, y = 540 - 2.5 * 150, 150, 262
        for i, s in enumerate(STRIP):
            on = 0.0
            for a, b, k in MONTH_T:
                if k == i: on = max(on, _fade(t, a, b, 0.35))
            done = any(k == i and t >= b for a, b, k in MONTH_T)
            col = tuple(int(c0 + (c1 - c0) * on) for c0, c1 in zip((150, 158, 178) if not done else (205, 212, 228), SUN_C))
            _text(img, (x0 + i * dx, y), s, f_strip, col, alpha=sa * (0.55 + 0.45 * max(on, 0.6 if done else 0)), blur=6)
            if on > 0:
                d = ImageDraw.Draw(img)
                d.rounded_rectangle((x0 + i * dx - 30 * on, y + 24, x0 + i * dx + 30 * on, y + 29), radius=3, fill=SUN_C + (int(255 * on * sa),))
    # the month's name: rises into place as it's said
    if cur:
        a, b, k = cur
        al = _fade(t, a, b, 0.35)
        if al > 0:
            rise = 30 * (1 - _out((t - a) / 0.6))
            _shimmer_text(img, (540, 372 + rise), MONTHS[k], f_month, SUN_C, al, (t - a - 0.35) / 0.8)
    for a, b, s in PHEN:
        al = _fade(t, a, b, 0.35)
        if al > 0:
            rise = 18 * (1 - _out((t - a - 0.15) / 0.6))
            _text(img, (540, 470 + rise), s, f_phen, (240, 242, 248), alpha=al * min(1.0, max(0.0, (t - a - 0.1) / 0.35)))
    # counters (eased: fast, then settling on the value)
    f_cnt = H_['font']('Unbounded.ttf', 80, 600)
    for a, b, v0, v1, kind, label, col in COUNTERS:
        al = _fade(t, a, b, 0.35)
        if al <= 0: continue
        x = _out((t - a) / max(0.8, (b - a) * 0.55))
        v = v0 + (v1 - v0) * x
        if kind == 'x' and x < 1: v = 1.0 + round((v - 1.0) * 10) / 10
        _text(img, (540, COUNT_Y + 18 * (1 - _out((t - a) / 0.5))), _count_text(kind, v), f_cnt, col, alpha=al)
        _text(img, (540, COUNT_Y + 78), label, f_sm, GREY, alpha=al, blur=6)
    # April: ring round the meteor on the ISS photo
    L = _lab(t)
    if L.get('shot') == 'apr' and L.get('lyrid'):
        x, y = L['lyrid']
        al = _fade(t, 38.2, 46.9, 0.6)
        if al > 0:
            r = 70 + 6 * math.sin(t * 2.2)
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.ellipse((x - r, y - r, x + r, y + r), outline=SUN_C + (int(220 * al),), width=4)
            img.alpha_composite(lay)
            _text(img, (x, y - r - 34), 'метеор Лірид', f_sm, SUN_C, alpha=al, blur=6)

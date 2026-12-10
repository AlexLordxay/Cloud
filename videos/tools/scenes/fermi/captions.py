# «Парадокс Фермі», ч. 1 — captions and labels over the frames (render.py).
# Voice: one read (voice_raw.mp3), video time = its own + 0.3 s; phrase times from silencedetect (-32 dB, 0.12 s).
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 85.5
HOOK_SIZE = 64
HOOK_Y = 400
CAPTIONS = [
    (-1.0, 4.85, 'hook', 'Чому інопланетяни\nмовчать?'),
    (5.29, 8.70, 'cap', 'Наші сигнали пролетіли лише\n~100 світлових років'),
    (9.08, 12.15, 'cap', 'а Галактика — майже\n90 000 світлових років'),
    (20.25, 26.65, 'cap', '200–400 млрд зір і, за оцінками,\nмільярди придатних для життя планет'),
    (27.37, 29.75, 'cap', 'Галактиці понад 13 млрд років'),
    (30.03, 33.65, 'cap', 'навіть повільні кораблі заселили б її\nза кілька мільйонів років'),
    (34.27, 36.20, 'cap', 'Але ми не бачимо нікого'),
    (38.87, 40.80, 'cap', 'Одного разу здалося, що почули'),
    (45.75, 49.70, 'cap', 'Астроном написав на роздруківці:\n«Wow!»'),
    (50.17, 52.35, 'cap', 'Сигнал тривав 72 секунди'),
    (52.75, 54.00, 'cap', 'і більше не повторився'),
    (54.45, 55.40, 'cap', 'То де ж усі?'),
    (73.28, 76.30, 'cap', 'Кожну відповідь розберемо\nв наступних частинах'),
    (76.83, 81.00, 'hook', 'Ми одні —\nчи нас просто\nще не почули?'),
]
NAMES = [(13.29, 18.30, 'Енріко Фермі'), (36.59, 38.60, 'Парадокс Фермі')]
SUBS = [(13.29, 18.30, '1950 · Лос-Аламос, США')]
CREDITS = [(0.0, 5.3, 'Земля: текстури Solar System Scope (CC BY 4.0, дані NASA)'),
           (5.4, 12.3, 'Ілюстрація · Галактика: NASA/JPL-Caltech/R. Hurt'),
           (12.5, 19.8, 'Фото: Міністерство енергетики США (суспільне надбання)'),
           (20.0, 38.6, 'Галактика: NASA/JPL-Caltech/R. Hurt · заселення — ілюстрація'),
           (38.7, 45.6, 'Ілюстрація радіоспектра'),
           (45.7, 50.1, 'Роздруківка: Big Ear Radio Observatory / NAAPO (суспільне надбання)'),
           (50.2, 54.2, 'Інтенсивність сигналу «6EQUJ5» за 72 с'),
           (55.5, 73.2, 'Ілюстрації гіпотез')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 62.0
SUBSCRIBE_Y = 330
END_CARD = 81.3
END_TITLE = 'Парадокс Фермі\nчастина 1'
NEXT_TEASE = 'Далі: «Великий фільтр»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)
BLUE = (150, 200, 255)
GREEN = (140, 240, 170)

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

def DRAW(img, t, H_):
    f_lab = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 600)
    f_big = H_['font']('Unbounded.ttf', 84, 600)
    f_mid = H_['font']('Unbounded.ttf', 58, 600)
    L = _lab(t); shot = L.get('shot')
    # A: the year our radio bubble has reached, its size
    if shot == 'A' and 'year' in L and t > 5.2:
        al = _fade(t, 5.3, 9.6, 0.4)
        _text(img, (540, 520), str(int(L['year'])), f_big, BLUE, alpha=al)
        _text(img, (540, 610), 'наші радіосигнали летять від Землі', f_sm, GREY, alpha=al, blur=6)
        if 'bubble' in L:
            bx, by, rb = L['bubble']
            a2 = _fade(t, 7.6, 10.2, 0.4)
            if rb > 60: _text(img, (bx, by + rb + 50), '~100 світлових років', f_lab, BLUE, alpha=a2, blur=6)
            a3 = _fade(t, 11.0, 12.4, 0.4)
            _text(img, (bx, by + 60), 'ми тут', f_sm, BLUE, alpha=a3, blur=6)
    # C: the numbers, the age, the settlers, the Sun in the quiet
    if shot == 'C':
        _text(img, (540, 330), '200–400 млрд', f_big, SUN_C, alpha=_fade(t, 20.4, 23.3, 0.4))
        _text(img, (540, 420), 'зір у Галактиці', f_lab, GREY, alpha=_fade(t, 20.4, 23.3, 0.4), blur=6)
        _text(img, (540, 330), 'мільярди', f_big, GREEN, alpha=_fade(t, 23.6, 26.9, 0.4))
        _text(img, (540, 420), 'планет у зоні життя (оцінка)', f_lab, GREY, alpha=_fade(t, 23.6, 26.9, 0.4), blur=6)
        _text(img, (540, 330), '13+ млрд років', f_big, SUN_C, alpha=_fade(t, 27.4, 29.9, 0.4))
        if 'settle' in L:
            al = _fade(t, 30.1, 34.4, 0.4)
            yrs = L['settle'] * 5.0
            _text(img, (540, 330), f'{min(yrs, 5.0):.1f}'.replace('.', ',') + ' млн років', f_big, SUN_C, alpha=al)
            _text(img, (540, 420), 'хвиля поселенців (ілюстрація)', f_lab, GREY, alpha=al, blur=6)
        if 'sun' in L:
            x, y = L['sun']; _text(img, (x, y + 55), 'ми', f_sm, BLUE, alpha=_fade(t, 34.8, 38.6, 0.4), blur=6)
    # D: the date, the printout's code, the bars
    if shot == 'D':
        al = _fade(t, 41.3, 45.6, 0.4)
        _text(img, (540, 340), '15 серпня 1977', f_mid, (235, 240, 250), alpha=al)
        _text(img, (540, 420), 'радіотелескоп «Велике вухо», США', f_sm, GREY, alpha=al, blur=6)
        _text(img, (720, 1000), 'вузький\nсигнал', f_sm, GREEN, alpha=_fade(t, 42.4, 45.6, 0.4), blur=6)
        if 'bars' in L:
            b = L['bars']; al = _fade(t, 50.2, 54.4, 0.4)
            x0, x1, yb = b['x0'], b['x1'], b['yb']
            for i, ch in enumerate('6EQUJ5'):
                xc = x0 + (x1 - x0) * (i + 0.5) / 6
                _text(img, (xc, yb + 45), ch, f_lab, GREEN, alpha=al * min(1.0, max(0.0, b['f'] * 6 - i)), blur=5)
            _text(img, (x0, yb + 105), '0 с', f_sm, GREY, alpha=al, blur=5)
            _text(img, (x1, yb + 105), '72 с', f_sm, GREY, alpha=al, blur=5)
            _text(img, (540, 520), '«6EQUJ5»', f_mid, GREEN, alpha=al)
            _text(img, (540, 600), 'як змінювалась сила сигналу', f_sm, GREY, alpha=al, blur=6)
    # E: the four answers
    for a, b, num, name in ((55.6, 61.0, '1', 'Великий фільтр'), (61.0, 63.7, '2', 'Рідкісна Земля'),
                            (63.7, 66.9, '3', 'Гіпотеза «зоопарку»'), (66.9, 73.2, '4', '«Темний ліс»')):
        al = _fade(t, a, b, 0.35)
        if al > 0:
            _text(img, (540, 300), num, f_big, SUN_C, alpha=al)
            _text(img, (540, 400), name, f_mid, (245, 245, 250), alpha=al)
    if shot == 'filter':
        al = _fade(t, 56.2, 61.0, 0.4)
        for y, s in zip(L.get('filter_ys', []), ('життя', 'складні клітини', 'розум', 'технології', 'вихід до зір')):
            _text(img, (930, y - 26), s, f_sm, (255, 130, 110) if s == 'технології' else GREY, alpha=al, anchor='rm', blur=5)
    if shot == 'forest':
        _text(img, (640, 1540), 'ми', f_sm, SUN_C, alpha=_fade(t, 68.0, 73.0, 0.4), blur=6)
    if shot == 'grid':
        al = _fade(t, 73.2, 76.8, 0.4)
        for (x, y), s in zip(L.get('tiles', []), ('ч. 2 · Великий фільтр', 'ч. 3 · Рідкісна Земля', 'ч. 4 · «Зоопарк»', 'ч. 5 · «Темний ліс»')):
            _text(img, (x + 230, y + 682 - 40), s, f_sm, (245, 245, 250), alpha=al, blur=6)

# «Бетельгейзе» — captions and labels over the frames (frames.py, 1080 × 1920), timed to the voice
# (scene.json: one take, the question moved 1.43 s later for a 2-s pause).
import json, os
from PIL import Image, ImageDraw, ImageFilter

NSX = 155 / 30.0        # the neutron-star line grew by 5.17 s (30.11): everything after 60.9 s moves
DURATION = 82.55 + NSX
HOOK_SIZE = 74
HOOK_Y = 430

def _sh(t):
    # short-version time -> long-version time (the blocks moved by the added lines, see build_voice.py)
    if t < 4.9: return t
    if t < 13.3: return t + 0.18
    if t < 18.6: return t + 18.97
    if t < 28.2: return t + 25.29
    if t < 44.0: return t + 32.70
    return t + 32.665

_OLD_CAPS = [
    (-1.0, 2.35, 'hook', 'Одного дня\nця зоря вибухне'),
    (2.50, 4.75, 'cap', 'і її буде видно навіть удень'),
    (5.08, 7.75, 'cap', 'Це Бетельгейзе — плече Оріона'),
    (8.04, 13.10, 1590, 'Вона така велетенська, що на місці Сонця\nсягнула б за орбіту Марса'),
    (13.53, 16.15, 'cap', 'Коли її ядро завалиться,'),
    (16.30, 18.50, 'cap', 'спалах буде майже таким\nяскравим, як Місяць'),
    (18.79, 20.95, 'cap', 'Кілька місяців вона світитиме вдень,'),
    (21.05, 23.55, 'cap', 'а вночі від неї падатимуть тіні'),
    (24.00, 28.00, 'cap', 'Потім згасне — і Оріон\nназавжди залишиться без плеча'),
    (28.36, 32.40, 'cap', 'Для Землі це безпечно:\nдо неї понад 500 світлових років'),
    (32.87, 36.40, 'cap', 'Коли? Найімовірніше,\nчерез сотню тисяч років'),
    (36.77, 39.40, 'cap', 'Але цієї зими її видно щовечора —'),
    (39.67, 42.70, 'cap', 'червона зоря в лівому\nверхньому куті Оріона'),
    (44.575, 46.70, 'cap', 'Ти б хотів побачити цей вибух?'),
]
CAPTIONS = [(a if a < 0 else _sh(a), _sh(b), k, s) for a, b, k, s in _OLD_CAPS] + [
    (13.68, 19.05, 'cap', 'Наприкінці 2019 року вона\nраптом потьмяніла майже втричі —'),
    (19.15, 20.85, 'cap', 'і світ чекав вибуху'),
    (21.41, 24.80, 'cap', 'Але виявилося, що зоря викинула\nшматок своєї поверхні,'),
    (24.85, 27.64, 'cap', 'і з нього утворилася хмара пилу'),
    (28.14, 32.00, 'cap', 'Торік у неї знайшли маленьку\nзорю-супутницю — Сіварху'),
    (37.84, 40.30, 'cap', 'Але першими до нас долетять нейтрино —'),
    (40.45, 43.58, 'cap', 'детектори вловлять їх\nза кілька годин до спалаху'),
]
_OLD_NAMES = [(5.15, 7.75, 'Бетельгейзе', 'червоний надгігант · α Оріона'),
              (9.5, 13.1, '≈ 760 радіусів Сонця', 'якби вона стояла на місці Сонця'),
              (14.95, 16.15, 'Наднова', 'ударна хвиля розриває зорю'),
              (24.15, 26.9, 'За кілька років', 'вона потьмяніє в мільйони разів'),
              (33.6, 36.4, '~100 000 років', 'стільки, за оцінками, їй лишилося'),
              (36.9, 39.4, 'Грудень — березень', 'увечері — на сході та півдні')]
_NEW_NAMES = [(13.9, 20.8, 'Велике потьмяніння', 'грудень 2019 — лютий 2020'),
              (21.5, 27.5, 'Викид речовини', 'у кілька разів масивніший за Місяць'),
              (28.3, 32.0, 'Сіварха', '~1,5 маси Сонця · відкрита у 2025'),
              (38.0, 43.5, 'Нейтрино', 'проходять крізь усю Землю'),
              (53.8, 59.7, 'Нейтронна зоря', '≈ 20 км · ~1,4 маси Сонця · за більшістю моделей')]
NAMES = [(_sh(a), _sh(b), n) for a, b, n, s in _OLD_NAMES] + [(a, b, n) for a, b, n, s in _NEW_NAMES]
SUBS = [(_sh(a), _sh(b), s) for a, b, n, s in _OLD_NAMES] + [(a, b, s) for a, b, n, s in _NEW_NAMES]
_OLD_CRED = [(0.2, 7.7, 'Небо — за каталогом зір (BSC/Hipparcos), центр України · художня візуалізація'),
             (7.9, 13.1, 'Розмір і стадія: Joyce et al., ApJ 2020 · художня візуалізація'),
             (13.3, 16.2, 'Колапс ядра й вибух — художня візуалізація'),
             (16.3, 18.6, 'Блиск наднової ≈ −10…−12 зор. вел. (оцінка) · Місяць 16.02.2027 · ілюстрація'),
             (18.7, 28.1, 'Блиск наднової ≈ −10…−12 зор. вел. (оцінка) · ілюстрація'),
             (28.3, 36.5, 'Відстань ≈ 548 св. р., ~100 тис. років: Joyce et al., 2020'),
             (36.7, 43.4, 'Небо 12.01.2027, 22:00 · Чумацький Шлях: ESO/S. Brunier (CC BY 4.0)')]
CREDITS = [(_sh(a), _sh(b), s) for a, b, s in _OLD_CRED] + [
    (13.6, 20.8, 'Блиск 2019–2020: AAVSO · небо — каталог BSC/Hipparcos'),
    (20.9, 27.8, 'Викид і пил: Dupree et al., ApJ 2022; NASA/ESA Hubble · ілюстрація'),
    (27.9, 32.2, 'Супутниця: Howell et al., Gemini North, 2025 · ілюстрація'),
    (37.8, 43.8, 'Нейтрино від наднової 1987A прийшли за ~3 год до світла · ілюстрація'),
    (53.5, 66.0, 'Художня візуалізація · відео «Ложка нейтронної зорі» — 25.11.2026')]
def _L(t):
    return t + NSX if t >= 60.85 else t
CAPTIONS = [(_L(a) if a >= 0 else a, _L(b), k, s) for a, b, k, s in CAPTIONS]
NAMES = [(_L(a), _L(b), n) for a, b, n in NAMES]
SUBS = [(_L(a), _L(b), n) for a, b, n in SUBS]
CAPTIONS += [
    (53.68, 56.30, 'cap', "На її місці з'явиться\nнейтронна зоря —"),
    (56.40, 59.60, 'cap', 'завбільшки з місто,\nале важча за Сонце'),
    (59.85, 64.05, 'cap', 'Чайна ложка її речовини\nважила б мільярд тонн —'),
    (64.15, 65.85, 'cap', 'про це в нас є окреме відео'),
]
# credits: one per shot, kept inside its shot (no small print running over into the next picture)
_CUTS = [0.0, 2.45, 5.0, 8.03, 13.5, 20.9, 27.9, 32.27, 35.27, 37.7, 43.94, 46.29, 49.29, 53.49, 60.9 + NSX, 65.3 + NSX,
         69.3 + NSX, 76.3 + NSX, 79.5 + NSX]
_CRED = ['Небо — за каталогом зір (BSC/Hipparcos), центр України · художня візуалізація',
         'Небо 5.03.2027, 16:00 · художня візуалізація',
         'Небо 12.01.2027, 19:00 · зорі: BSC/Hipparcos',
         'Розмір і стадія: Joyce et al., ApJ 2020 · художня візуалізація',
         'Блиск 2019–2020: AAVSO · небо — каталог BSC/Hipparcos',
         'Викид і пил: Dupree et al., ApJ 2022; NASA/ESA Hubble · ілюстрація',
         'Супутниця: Howell et al., Gemini North, 2025 · ілюстрація',
         'Колапс ядра й вибух — художня візуалізація',
         'Блиск наднової ≈ −10…−12 зор. вел. (оцінка) · Місяць 16.02.2027',
         'Нейтрино від наднової 1987A прийшли за ~3 год до світла · ілюстрація',
         'Блиск наднової ≈ −10…−12 зор. вел. (оцінка) · ілюстрація',
         'Блиск наднової ≈ −10…−12 зор. вел. (оцінка) · ілюстрація',
         'Згасання: від −11 до +6 зор. вел. за кілька років (оцінка)',
         'Художня візуалізація · відео «Ложка нейтронної зорі» — 25.11.2026',
         'Відстань ≈ 548 св. р.: Joyce et al., 2020 · небезпечна межа ~50 св. р.',
         '~100 тис. років до вибуху: Joyce et al., 2020 · ілюстрація',
         'Небо 12.01.2027, 22:00 · Чумацький Шлях: ESO/S. Brunier (CC BY 4.0)',
         'Художня візуалізація']
CREDITS = [(_CUTS[i] + 0.15, _CUTS[i + 1] - 0.1, s) for i, s in enumerate(_CRED)]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 44.3
END_CARD = 79.5 + NSX
END_TITLE = 'Бетельгейзе'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'betelgeuse', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
GOLD = (255, 210, 120)
LABEL_TEXT = {'betel': 'Бетельгейзе', 'sn': 'наднова', 'moon': 'Місяць', 'earth': 'Земля', 'mars': 'Марс',
              'jupiter': 'Юпітер', 'sun': 'Сонце', 'sunlab': 'Сонце', 'zone': 'небезпечна зона ~50 св. р.',
              'dist': '548 світлових років', 'gone': 'тут була Бетельгейзе', 'bel': 'Беллатрикс', 'siw': 'Сіварха', 'sk': 'Super-Kamiokande', 'ic': 'IceCube', 'lngs': 'Гран-Сассо', 'ns': 'нейтронна зоря', 'date': ''}
# offsets from the point (px) and anchor
LABEL_POS = {'betel': (60, -10, 'lm'), 'sn': (70, 0, 'lm'), 'moon': (50, 0, 'lm'), 'earth': (0, -26, 'mm'),
             'mars': (0, 44, 'mm'), 'jupiter': (0, 40, 'mm'), 'sun': (0, -34, 'mm'), 'sunlab': (40, 0, 'lm'),
             'zone': (0, -40, 'mm'), 'dist': (24, 0, 'lm'), 'gone': (50, 0, 'lm'), 'bel': (40, 0, 'lm'), 'siw': (34, -6, 'lm'), 'sk': (22, 0, 'lm'), 'ic': (22, 0, 'lm'), 'lngs': (22, 0, 'lm'), 'ns': (0, 60, 'mm'), 'date': (0, 0, 'mm')}

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(7)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor); img.alpha_composite(lay)

CARD = (61.9, 66.0)
_COVER = None
def _card(img, t, H_):
    global _COVER
    a, b = CARD
    if not (a <= t <= b): return
    if _COVER is None:
        cv = Image.open(os.path.join(HERE, '..', '..', '..', 'neutron_spoon_cover.jpg')).convert('RGB')
        w = 360; h = int(cv.height * w / cv.width)
        cv = cv.resize((w, h), Image.LANCZOS).convert('RGBA')
        m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=255)
        cv.putalpha(m); _COVER = cv
    W, H = img.size
    k = min(1.0, (t - a) / 0.45); k = 1 - (1 - k) ** 3
    out = min(1.0, max(0.0, (b - t) / 0.35))
    w, h = _COVER.size
    x = int(W - 50 - w + (1 - k) * (w + 120)); y = int(H * 0.17)
    al = out
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x + 6, y + 14, x + w + 6, y + h + 14), 28, fill=(0, 0, 0, int(170 * al)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    cv = _COVER.copy()
    if al < 1: cv.putalpha(Image.eval(cv.getchannel('A'), lambda v: int(v * al)))
    img.alpha_composite(cv, (x, y))
    ImageDraw.Draw(img).rounded_rectangle((x, y, x + w - 1, y + h - 1), 28, outline=(255, 210, 120, int(230 * al)), width=4)
    f = H_['font']('Commissioner.ttf', 38, 700)
    _text(img, (x + w / 2, y + h + 46), 'Відео — у профілі', f, GOLD, anchor='mm', alpha=al)

def DRAW(img, t, H_):
    W, H = img.size
    _card(img, t, H_)
    f_lab = H_['font']('Commissioner.ttf', 36, 600)
    lab = LAB.get(str(round(t * 30)), {})
    for k, v in lab.items():
        if k not in LABEL_TEXT or v[0] is None or v[2] <= 0.01: continue
        if k in ('mercury', 'venus'): continue
        dx, dy, an = LABEL_POS[k]
        x, y = v[0] + dx, v[1] + dy
        if an == 'lm' and x > W - 330: x, an = v[0] - dx, 'rm'
        col = GOLD if k in ('betel', 'sn', 'dist') else (225, 232, 245)
        txt = v[3] if len(v) > 3 and isinstance(v[3], str) else LABEL_TEXT[k]
        _text(img, (x, y), txt, f_lab, col, anchor=an, alpha=min(1.0, v[2]))

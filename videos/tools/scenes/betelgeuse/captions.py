# «Бетельгейзе» — captions and labels over the frames (frames.py, 1080 × 1920), timed to the voice
# (scene.json: one take, the question moved 1.43 s later for a 2-s pause).
import json, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 50.0
HOOK_SIZE = 74
HOOK_Y = 430
CAPTIONS = [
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
NAMES = [(5.15, 7.75, 'Бетельгейзе'), (9.5, 13.1, '≈ 760 радіусів Сонця'), (14.95, 16.15, 'Наднова'),
         (24.15, 26.9, 'За кілька років'), (33.6, 36.4, '~100 000 років'), (36.9, 39.4, 'Грудень — березень')]
SUBS = [(5.15, 7.75, 'червоний надгігант · α Оріона'), (9.5, 13.1, 'якби вона стояла на місці Сонця'),
        (14.95, 16.15, 'ударна хвиля розриває зорю'), (24.15, 26.9, 'вона потьмяніє в мільйони разів'),
        (33.6, 36.4, 'стільки, за оцінками, їй лишилося'), (36.9, 39.4, 'увечері — на сході та півдні')]
CREDITS = [(0.2, 7.7, 'Небо — за каталогом зір (BSC/Hipparcos), центр України · художня візуалізація'),
           (7.9, 13.1, 'Розмір і стадія: Joyce et al., ApJ 2020 · художня візуалізація'),
           (13.3, 16.2, 'Колапс ядра й вибух — художня візуалізація'),
           (16.3, 28.1, 'Блиск наднової ≈ −10…−12 зор. вел. (оцінка) · Місяць 16.02.2027 · ілюстрація'),
           (28.3, 36.5, 'Відстань ≈ 548 св. р., ~100 тис. років: Joyce et al., 2020'),
           (36.7, 43.4, 'Небо 12.01.2027, 22:00 · Чумацький Шлях: ESO/S. Brunier (CC BY 4.0)')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 19.0
END_CARD = 46.8
END_TITLE = 'Бетельгейзе'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'betelgeuse', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
GOLD = (255, 210, 120)
LABEL_TEXT = {'betel': 'Бетельгейзе', 'sn': 'наднова', 'moon': 'Місяць', 'earth': 'Земля', 'mars': 'Марс',
              'jupiter': 'Юпітер', 'sun': 'Сонце', 'sunlab': 'Сонце', 'zone': 'небезпечна зона ~50 св. р.',
              'dist': '548 світлових років', 'gone': 'тут була Бетельгейзе'}
# offsets from the point (px) and anchor
LABEL_POS = {'betel': (60, -10, 'lm'), 'sn': (70, 0, 'lm'), 'moon': (50, 0, 'lm'), 'earth': (0, -26, 'mm'),
             'mars': (0, 44, 'mm'), 'jupiter': (0, 40, 'mm'), 'sun': (0, -34, 'mm'), 'sunlab': (40, 0, 'lm'),
             'zone': (0, -40, 'mm'), 'dist': (24, 0, 'lm'), 'gone': (50, 0, 'lm')}

def _text(img, xy, s, fnt, fill, anchor='mm', alpha=1.0):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0], xy[1] + 3), s, font=fnt, fill=(0, 0, 0, int(230 * alpha)), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(7)); img.alpha_composite(sh); img.alpha_composite(sh)
    d.text(xy, s, font=fnt, fill=fill + (int(255 * alpha),), anchor=anchor); img.alpha_composite(lay)

def DRAW(img, t, H_):
    W, H = img.size
    f_lab = H_['font']('Commissioner.ttf', 36, 600)
    lab = LAB.get(str(round(t * 30)), {})
    for k, v in lab.items():
        if k not in LABEL_TEXT or v[0] is None or v[2] <= 0.01: continue
        if k in ('mercury', 'venus'): continue
        dx, dy, an = LABEL_POS[k]
        x, y = v[0] + dx, v[1] + dy
        if an == 'lm' and x > W - 330: x, an = v[0] - dx, 'rm'
        col = GOLD if k in ('betel', 'sn', 'dist') else (225, 232, 245)
        _text(img, (x, y), LABEL_TEXT[k], f_lab, col, anchor=an, alpha=min(1.0, v[2]))

# «Великий фільтр» (парадокс Фермі, ч. 2) — captions over render.py's frames, redone (14.12) the way part 3 and the
# earlier videos have them: a caption for each phrase, the big numbers up top (f_tick, the sun colour) with a quiet line
# under them, small names on things, credits at the bottom. Voice: voice_all.mp3 from 0.3 s.
import json, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 97.0
HOOK_SIZE = 64
HOOK_Y = 300
CAPTIONS = [
    (-1.0, 4.68, 'hook', 'Життя на Марсі —\nпогана новина?'),
    (5.00, 7.81, 'cap', 'Це буде дуже погана\nновина для людства'),
    (8.01, 10.04, 'cap', 'Так писав філософ Нік Бостром'),
    (10.45, 11.30, 'cap', 'Чому?'),
    (11.46, 15.48, 'cap', 'Галактика величезна і стара,\nале ми не бачимо нікого'),
    (16.17, 20.65, 'cap', 'У 1996 році економіст\nРобін Генсон припустив:'),
    (21.17, 28.27, 'cap', 'на шляху від мертвої речовини\nдо зоряної цивілізації є крок,\nкрізь який майже ніхто не проходить'),
    (28.63, 30.93, 'cap', 'Він назвав його\nВеликим фільтром'),
    (31.58, 32.70, 'cap', 'Ось ці кроки'),
    (33.16, 34.95, 'cap', 'Зоря і планета з водою'),
    (35.25, 37.50, 'cap', 'Молекули, що копіюють себе'),
    (37.78, 39.25, 'cap', 'Найпростіші клітини'),
    (39.48, 40.80, 'cap', 'Складні клітини'),
    (41.01, 42.70, 'cap', 'Багатоклітинне життя'),
    (42.93, 43.65, 'cap', 'Розум'),
    (43.75, 46.45, 'cap', 'І нарешті —\nвихід до інших зір'),
    (46.83, 49.73, 'cap', 'Хоча б один із них має бути\nмайже неможливим'),
    (50.54, 56.06, 'cap', 'На Землі прості клітини\nз’явилися дуже рано'),
    (56.49, 63.02, 'cap', 'А складна клітина, від якої походять\nусі рослини й тварини, — лише через\nпівтора-два мільярди років'),
    (63.50, 65.41, 'cap', 'І, схоже, лише один раз'),
    (65.97, 67.84, 'cap', 'Можливо, це і є фільтр'),
    (68.32, 71.52, 'cap', 'Тоді ми вже по той бік —\nі, можливо, ми одні'),
    (72.21, 76.52, 'cap', 'Але якщо життя зародилося\nще й на Марсі — перші кроки легкі'),
    (76.87, 79.61, 'cap', 'А значить, фільтр, мабуть,\nще попереду'),
    (79.88, 81.88, 'cap', 'І досі його не пройшов ніхто'),
    (82.57, 85.89, 'cap', 'То де ми зараз — уже за фільтром\nчи тільки перед ним?'),
    (86.49, 87.52, 'cap', 'Пишіть, що думаєте'),
    (87.97, 92.30, 'cap', 'Далі — наскільки\nрідкісна наша Земля'),
]
NAMES = []
SUBS = []
CREDITS = [(0.0, 11.0, 'Марс: Solar System Scope (CC BY 4.0, дані NASA) · небо: ESO/S. Brunier (CC BY 4.0)'),
           (11.2, 15.9, 'Галактика: NASA/JPL-Caltech/R. Hurt (ілюстрація)'),
           (16.1, 21.2, 'Небо: ESO/S. Brunier (CC BY 4.0) · системи: Open Exoplanet Catalogue'),
           (21.3, 24.7, 'Меркурій: Solar System Scope (CC BY 4.0, дані NASA)'),
           (24.9, 28.5, 'Земля вночі: NASA Black Marble'),
           (28.7, 31.6, 'Небо: ESO/S. Brunier · згасання систем — ілюстрація'),
           (31.8, 34.8, 'Земля: NASA Blue Marble · візуалізація: Небозвід'),
           (35.0, 43.8, 'Художня 3D-візуалізація: Небозвід'),
           (44.0, 46.6, 'Земля: NASA Blue Marble / Black Marble'),
           (46.9, 50.2, 'Художня візуалізація: Небозвід'),
           (50.4, 62.2, 'Художня 3D-візуалізація · дати — наукові оцінки'),
           (62.4, 68.2, 'Земля: NASA Blue Marble'),
           (68.4, 72.2, 'Земля: NASA Blue Marble / Black Marble'),
           (72.4, 76.9, 'Марс: Solar System Scope (CC BY 4.0, дані NASA)'),
           (77.1, 82.2, 'Небо: ESO/S. Brunier (CC BY 4.0)'),
           (82.4, 92.4, 'Земля: NASA Blue Marble / Black Marble')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 23.5
END_CARD = 92.6
END_TITLE = 'Великий фільтр'
NEXT_TEASE = 'Далі: «Рідкісна Земля»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi2', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
GREYL = (200, 208, 224)
SOFT = (200, 208, 224)
BLUE = (150, 200, 255)
GREEN = (170, 240, 190)
STEP_T = [33.16, 35.25, 37.78, 39.48, 41.01, 42.93, 43.75, 46.45]

def _fade(t, a, b, d=0.4):
    x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)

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
    f_xs = H_['font']('Commissioner.ttf', 28, 500)
    L = _lab(t); shot = L.get('shot')
    block, f_tick, f_lab, SUN = H_['draw_block'], H_['f_tick'], H_['f_end3'], H_['SUN']
    def top(a, b, big, small, col=SUN):
        al = H_['ease'](_fade(t, a, b, 0.35))
        if al > 0:
            block(img, big, f_tick, 330, al, fill=col)
            if small: block(img, small, f_lab, 430 if '\n' not in small else 450, al, fill=GREYL)
    top(8.01, 10.40, '2008', 'Нік Бостром, філософ')
    top(11.46, 15.70, '100 000', 'світлових років — поперечник Галактики')
    top(16.17, 20.90, '1996', 'гіпотеза «Великого фільтра»\nРобін Генсон, економіст')
    for i in range(7):                                     # the steps: 1…7
        top(STEP_T[i], STEP_T[i + 1] - 0.05 if i < 6 else 46.45, str(i + 1), 'крок із 7')
    top(50.54, 56.20, '3,5 млрд', 'років тому — перші клітини (оцінка)')
    top(56.49, 63.20, '1,5–2 млрд', 'років — до першої складної клітини')
    top(63.50, 68.00, '1 раз', 'усі складні клітини мають\nодного спільного предка')
    top(76.87, 82.20, '0', 'підтверджених сигналів\nвід інших цивілізацій')
    if shot in ('MA', 'M2') and 'jez' in L:
        x, y, a = L['jez']
        a *= _fade(t, 2.6, 10.6) if shot == 'MA' else _fade(t, 72.6, 76.9)
        left = x > W * 0.55
        dx, anc = (-34, 'rm') if left else (34, 'lm')
        _text(img, (x + dx, y - 58), 'кратер Єзеро', f_sm, GREEN, anchor=anc, alpha=a)      # above the dot: the caption is below
        _text(img, (x + dx, y - 18), 'тут шукає сліди життя Perseverance', f_xs, SOFT, anchor=anc, alpha=a)
    if shot == 'GX' and 'sun' in L:
        x, y = L['sun']; _text(img, (x + 34, y), 'ми', f_sm, BLUE, anchor='lm', alpha=_fade(t, 11.7, 15.9))

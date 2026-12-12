# «Рідкісна Земля» (парадокс Фермі, ч. 3) — captions over render.py's frames, the way the earlier videos had them
# (magnetic_storms, earth_rings): a caption for each phrase, the big numbers up top, small names on things.
# Voice: voice_all.mp3 from 0.3 s.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 98.5
HOOK_SIZE = 66
HOOK_Y = 1450
CAPTIONS = [
    (-1.0, 4.60, 'hook', 'Чому серед них\nнемає другої Землі?'),
    (5.05, 7.94, 'cap', 'І жодної — справді\nсхожої на Землю'),
    (8.45, 10.44, 'cap', 'Можливо, це не випадковість'),
    (10.88, 18.41, 'cap', 'Палеонтолог Пітер Ворд\nі астроном Дональд Браунлі\nназвали це гіпотезою рідкісної Землі'),
    (18.96, 22.30, 'cap', 'Прості мікроби, кажуть вони,\nможуть бути всюди'),
    (22.65, 26.42, 'cap', 'А складному життю потрібен\nцілий ланцюжок везінь'),
    (26.93, 32.03, 'cap', 'Спокійна зоря на тихій околиці\nГалактики — подалі від наднових'),
    (32.40, 35.10, 'cap', 'Відстань, на якій вода\nлишається рідкою'),
    (35.51, 38.01, 'cap', 'Тектоніка плит —\nземний термостат'),
    (38.37, 41.27, 'cap', 'Магнітне поле —\nщит від сонячного вітру'),
    (41.69, 46.08, 'cap', 'І гігант Юпітер, який, можливо,\nвідкидав частину комет'),
    (46.53, 49.12, 'cap', 'А ще — незвично\nвеликий Місяць'),
    (49.45, 53.23, 'cap', 'Він тримає нахил земної осі\nбіля 23 градусів'),
    (53.71, 59.71, 'cap', 'Без нього, за розрахунками,\nвісь могла б хаотично хитатися —\nаж до 80 градусів'),
    (60.15, 62.34, 'cap', 'І клімат шалено змінювався б'),
    (62.80, 65.23, 'cap', 'Кожна умова окремо —\nне рідкість'),
    (65.57, 67.27, 'cap', 'Рідкість — усі разом'),
    (67.79, 69.39, 'cap', 'Але є й заперечення'),
    (69.81, 78.11, 'cap', 'За даними «Кеплера», кам’яниста\nпланета в зоні життя є приблизно\nв кожної 2–3 зорі, схожої на Сонце'),
    (78.50, 81.35, 'cap', 'А роль Юпітера-щита\nдосі під сумнівом'),
    (81.84, 85.41, 'cap', 'То хто ми — щасливий виняток\nчи одні з мільярдів?'),
    (85.84, 86.98, 'cap', 'Пишіть, що думаєте'),
    (87.40, 93.60, 'cap', 'Далі — гіпотеза «зоопарку»:\nа раптом за нами просто спостерігають?'),
]
NAMES = []
SUBS = []
CREDITS = [(0.0, 4.7, 'Справжнє небо: ESO/S. Brunier (CC BY 4.0) · системи: Open Exoplanet Catalogue'),
           (4.9, 8.2, 'Художня візуалізація: такі світи вже знайдено'),
           (8.3, 18.6, 'Візуалізація: Небозвід · Земля: NASA Blue Marble / Black Marble'),
           (18.8, 22.5, 'Небо: ESO/S. Brunier (CC BY 4.0) · вогники життя — ілюстрація'),
           (22.7, 26.6, 'Земля: NASA Blue Marble / Black Marble'),
           (26.8, 32.1, 'Галактика: NASA/JPL-Caltech/R. Hurt · зона життя — оцінка (Lineweaver, 2004)'),
           (32.3, 35.2, 'Не в масштабі · зона рідкої води — оцінка (Kasting, 1993)'),
           (35.3, 38.1, 'Межі плит: P. Bird, 2003 · Земля: NASA Blue Marble'),
           (38.3, 41.4, 'Лінії магнітного поля: модель диполя · візуалізація'),
           (41.6, 46.3, 'Юпітер: Solar System Scope (CC BY 4.0, дані NASA) · траєкторії — модель'),
           (46.5, 62.5, 'Не в масштабі · нахил без Місяця: Laskar et al., 1993'),
           (65.5, 67.6, 'Земля: NASA Blue Marble / Black Marble'),
           (67.8, 78.2, 'Небо: ESO/S. Brunier · системи: Open Exoplanet Catalogue · оцінка: Bryson et al., 2021'),
           (78.4, 81.6, 'Художня візуалізація'),
           (81.8, 93.5, 'Земля: NASA Blue Marble / Black Marble · художня візуалізація')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 23.0
END_CARD = 93.8
END_TITLE = 'Рідкісна Земля'
NEXT_TEASE = 'Далі: гіпотеза «зоопарку»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi3', 'labels.json')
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
    f_big = H_['font']('Unbounded.ttf', 96, 600)
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 34, 500)
    L = _lab(t); shot = L.get('shot')
    block, f_tick, f_lab, SUN = H_['draw_block'], H_['f_tick'], H_['f_end3'], H_['SUN']     # the numbers as in the earlier videos
    def top(a, b, big, small, col=SUN):
        al = H_['ease'](_fade(t, a, b, 0.35))
        if al > 0:
            block(img, big, f_tick, 330, al, fill=col)
            if small: block(img, small, f_lab, 430 if '\n' not in small else 450, al, fill=GREYL)
    top(0.0, 4.6, '6 000+', 'планет біля інших зір уже знайдено')
    if shot == 'W' and 'world' in L:
        j, a = L['world']
        block(img, ('гарячий гігант', 'крижаний світ', 'розпечена скеля')[int(j)], f_lab, 330, min(1.0, a), fill=GREYL)
    top(10.88, 18.41, '2000', 'гіпотеза «рідкісної Землі»\nП. Ворд і Д. Браунлі')
    top(26.93, 32.03, '26 000', 'світлових років — від нас\nдо центру Галактики')
    if shot == 'G' and 'sun' in L:
        x, y = L['sun']; _text(img, (x + 36, y), 'ми', f_sm, BLUE, anchor='lm', alpha=_fade(t, 27.2, 32.1))
    top(32.40, 35.10, '150 млн км', 'від Землі до Сонця')
    if shot == 'D':
        al = _fade(t, 32.5, 35.2)
        for key, s, dy in (('venus', 'Венера', -52), ('earth', 'Земля', -56), ('mars', 'Марс', 46)):
            if key in L:
                x, y, r = L[key]; _text(img, (min(max(x, 90), W - 90), y + dy), s, f_sm, SOFT, alpha=al)
    top(41.69, 46.08, '×318', 'настільки Юпітер масивніший за Землю')
    top(46.53, 53.40, '23,4°', 'нахил земної осі')
    if shot == 'H' and 'moon' in L and t < 54.0:
        mx, my, mr, mk = L['moon']; _text(img, (mx, my + mr + 34), 'Місяць', f_sm, SOFT, alpha=mk * _fade(t, 46.6, 53.9))
    if shot == 'H' and 'tilt' in L and t > 53.6:
        al = _fade(t, 53.71, 62.4)
        th = L['tilt'][0]
        block(img, f'{th:.0f}°', f_tick, 330, al, fill=(255, 196, 150))
        block(img, 'нахил осі без Місяця (розрахунок)', f_lab, 430, al, fill=GREYL)
        ice, heat = L.get('clim', [0, 0])
        if ice > 0.3: _text(img, (W / 2, 520), 'льодовиковий період', f_mid, (190, 225, 255), alpha=min(1.0, (ice - 0.3) * 3) * al)
        if heat > 0.3: _text(img, (W / 2, 520), 'посуха й спека', f_mid, (255, 180, 120), alpha=min(1.0, (heat - 0.3) * 3) * al)
    top(69.81, 78.11, '1 з 2–3', 'сонцеподібних зір — з кам’янистою\nпланетою в зоні життя (оцінка)')
    if shot == 'K' and 'kepler' in L:
        a = L['kepler'][0]; _text(img, (W / 2, 1180), 'поле зору телескопа «Кеплер»', f_sm, BLUE, alpha=a * _fade(t, 74.0, 78.3))

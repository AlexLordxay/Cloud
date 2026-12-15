# «Темний ліс» (парадокс Фермі, ч. 5) — captions over render.py's frames, as in parts 3–4: a caption for each phrase,
# the big numbers up top, small names on things. Voice: voice_raw.mp3 from 0.3 s (phrase map: silencedetect + syllables).
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 106.0
HOOK_SIZE = 66
HOOK_Y = 1650
CAPTIONS = [
    (-1.0, 4.43, 'hook', 'Уявіть нічний ліс.\nТиша. Нікого не видно.'),
    (4.67, 10.20, 1650, 'Але між деревами крадуться мисливці —\nі кожен, хто видасть себе, загине'),
    (10.81, 17.84, 'cap', 'Так пояснив мовчання Всесвіту\nфантаст Лю Цисінь у романі «Темний ліс»'),
    (18.38, 21.95, 'cap', 'Перше: головне для будь-якої\nцивілізації — вижити'),
    (22.47, 27.07, 'cap', 'Друге: цивілізації ростуть,\nа речовини у Всесвіті не більшає'),
    (27.45, 29.78, 'cap', 'Сигнал між зорями летить роками'),
    (30.12, 35.60, 'cap', 'Ви не знаєте, чи сусіди добрі, — і не знаєте,\nким вони стануть, поки послання в дорозі'),
    (36.04, 40.60, 'cap', 'Ми самі менш ніж за 200 років\nпройшли шлях від вітрильників до ракет'),
    (40.88, 43.07, 'cap', 'Тож найбезпечніше — мовчати'),
    (43.48, 45.66, 'cap', 'А помітив когось — бий першим'),
    (46.27, 48.14, 'cap', 'А ми вже подали голос'),
    (48.65, 56.16, 'cap', 'Радіотелескоп Аресібо відправив\nпослання до зоряного скупчення M13'),
    (56.43, 59.40, 'cap', 'Летіти йому — понад 20 000 років'),
    (59.80, 61.50, 'cap', 'Стівен Гокінг застерігав:'),
    (61.74, 68.72, 'cap', 'зустріч із розвиненішими прибульцями\nможе скінчитися для нас, як прибуття\nКолумба — для корінних американців'),
    (69.40, 71.91, 'cap', 'Але й у цієї гіпотези є слабкі місця'),
    (72.30, 75.29, 'cap', 'Сховати розвинену цивілізацію\nдуже важко'),
    (75.64, 80.63, 1650, 'А сама ідея, можливо, переносить\nна прибульців наші, людські страхи'),
    (81.25, 83.86, 'cap', 'І головне: ми шукали зовсім мало'),
    (84.23, 90.26, 'cap', 'За оцінкою астрономів — наче зачерпнули\nодну велику ванну води з усіх океанів Землі'),
    (90.74, 91.90, 'cap', 'Великий фільтр'),
    (92.00, 93.34, 'cap', 'Рідкісна Земля'),
    (93.62, 94.33, 'cap', 'Зоопарк'),
    (94.65, 95.41, 'cap', 'Темний ліс'),
    (95.92, 97.96, 'cap', 'Яка відповідь ваша? Пишіть'),
    (98.21, 101.15, 'cap', 'Серія завершується —\nа пошук триває'),
]
NAMES = []
SUBS = []
CREDITS = [(0.0, 10.9, 'Ліс — художня візуалізація · небо: ESO/S. Brunier (CC BY 4.0), зорі: Yale BSC'),
           (11.0, 18.5, 'Небо: ESO/S. Brunier (CC BY 4.0) · художня візуалізація'),
           (18.6, 23.0, 'Небо: ESO/S. Brunier · системи: Open Exoplanet Catalogue'),
           (23.1, 27.5, 'Галактика: NASA/JPL-Caltech/R. Hurt · цивілізації — ілюстрація'),
           (27.7, 35.9, 'Небо: ESO/S. Brunier · сигнал — ілюстрація'),
           (36.1, 40.8, 'Земля: NASA Blue Marble / Black Marble'),
           (40.9, 46.2, 'Галактика: NASA/JPL-Caltech/R. Hurt · ілюстрація'),
           (46.3, 56.4, 'Земля: NASA Blue Marble · M13 і промінь — ілюстрація'),
           (56.5, 59.7, 'Галактика: NASA/JPL-Caltech/R. Hurt · M13 — проєкція на площину Галактики'),
           (59.8, 75.6, 'Земля: NASA Blue Marble / Black Marble'),
           (75.7, 81.0, 'Ліс — художня візуалізація'),
           (81.1, 90.5, 'Земля: NASA Blue Marble · оцінка: Wright et al., 2018'),
           (90.6, 95.8, 'Кадри з попередніх частин серії'),
           (95.9, 101.2, 'Небо: ESO/S. Brunier · радіотелескоп — художня візуалізація')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 26.0
END_CARD = 101.4
END_TITLE = 'Темний ліс'
NEXT_TEASE = 'Кінець серії «Парадокс Фермі»'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'fermi5', 'labels.json')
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
    top(10.81, 17.84, '2008', 'роман «Темний ліс»\nЛю Цисінь')
    top(27.45, 35.60, '4,2 роки', 'летить світло навіть\nдо найближчої зорі')
    top(48.65, 56.16, '1974', 'послання Аресібо:\n1 679 біт, менш ніж 3 хвилини')
    if shot == 'AR' and 'arecibo' in L:
        al = _fade(t, 48.4, 56.3)
        x, y = L['arecibo']; _text(img, (x + 30, y + 6), 'Аресібо', f_sm, BLUE, anchor='lm', alpha=al)
        x, y = L['m13']; _text(img, (x + 70, y), 'M13', f_sm, SOFT, anchor='lm', alpha=_fade(t, 47.3, 56.3))
    top(56.43, 59.40, '> 20 000', 'років летітиме послання до M13')
    if shot == 'GM' and 'sun' in L:
        al = _fade(t, 56.5, 59.8)
        x, y = L['sun']; _text(img, (x - 30, y + 4), 'ми', f_sm, BLUE, anchor='rm', alpha=al)
        x, y = L['m13']; _text(img, (x + 30, y), 'M13', f_sm, SOFT, anchor='lm', alpha=al)
    top(61.74, 68.72, '2010', 'Стівен Гокінг')
    top(84.23, 90.26, '1 ванна', 'з усіх океанів Землі — стільки\nнеба ми обшукали (оцінка)')

# «Чому вночі небо чорне» — captions and drawings over the frames (render.py writes labels to work/night_dark/labels.json).
# Voice (scene.json parts): video time = the read's own time + 0.2 s. Phrase times measured on the voice (pauses +
# syllable rate). Shots dissolve into each other; no caption runs across a dissolve.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 95.6
HOOK_SIZE = 66
HOOK_Y = 300
CAP_LOW = 1720            # under the redshift's wave
CAPTIONS = [
    (-1.0, 2.5, 'hook', 'У Всесвіті —\nмільярди галактик'),
    (2.68, 4.85, 'hook', 'і в кожній —\nмільярди зір'),
    (5.15, 7.05, 'hook', 'То чому ж уночі\nнебо чорне?'),
    (7.5, 9.12, 'cap', 'Здається, дитяче питання'),
    (9.28, 13.78, 'cap', 'Але над ним 400 років\nламали голови найкращі астрономи'),
    (14.15, 16.95, 'cap', 'ще Кеплер у 1610 році'),
    (17.45, 18.95, 'cap', 'Уявіть безкраїй ліс'),
    (19.33, 21.85, 'cap', 'Куди не глянь —\nпогляд упреться в дерево'),
    (22.38, 23.4, 'cap', 'Так само і з небом:'),
    (23.75, 27.42, 'cap', 'якби Всесвіт був безмежний,\nвічний і повний зір,'),
    (27.52, 30.42, 'cap', 'куди не глянь — погляд\nупирався б у зорю'),
    (30.8, 32.98, 'cap', 'І все небо сяяло б, як Сонце'),
    (33.22, 34.68, 'cap', 'І вдень, і вночі'),
    (38.95, 40.5, 'cap', 'Розгадка: Всесвіт не вічний'),
    (44.58, 48.3, 1560, 'Світло від найдальших зір\nще не встигло до нас долетіти'),
    (48.62, 50.42, CAP_LOW, 'А Всесвіт ще й розширюється'),
    (50.55, 53.32, CAP_LOW, 'і світло далеких галактик\nрозтягується'),
    (53.45, 56.58, CAP_LOW, 'червоніє й стає невидимим\nдля наших очей'),
    (57.0, 58.15, 'hook', 'Але найдивніше:'),
    (58.42, 60.2, 'hook', 'небо насправді\nне чорне'),
    (60.55, 63.62, 'cap', 'Воно світиться —\nрівномірно, звідусіль'),
    (63.85, 66.12, 'cap', 'тільки в мікрохвилях,\nяких ми не бачимо'),
    (66.42, 68.85, 1600, 'Це залишкове світло\nВеликого вибуху'),
    (69.12, 72.98, 'cap', 'Його випадково знайшли\nв 1964 році'),
    (73.08, 75.12, 'cap', 'і дали за це\nНобелівську премію'),
    (75.5, 76.72, 1640, 'І ви його бачили'),
    (77.0, 79.12, 1640, 'Близько 1 % «снігу»'),
    (79.22, 81.38, 1640, 'на екрані старого телевізора\nміж каналами'),
    (81.5, 83.62, 1640, 'це відлуння\nВеликого вибуху'),
    (83.98, 85.28, 'cap', 'Тож темрява вночі —'),
    (85.4, 88.6, 'cap', 'це доказ того,\nщо Всесвіт мав початок'),
    (88.95, 91.6, 'hook', 'А ви пам’ятаєте той\nтелевізійний «сніг»?'),
]
NAMES = [(14.15, 16.95, 'Йоганн Кеплер'), (35.05, 38.6, 'Парадокс Ольберса')]
SUBS = [(14.15, 16.95, 'перше питання — 1610 рік'), (35.05, 38.6, 'названо на честь Генріха Ольберса, 1823')]
TICKER = [(9.5, 13.4, 2026, 1610, 9.25, 13.95)]
CREDITS = [(0.2, 4.85, 'Художня візуалізація галактик'),
           (5.15, 9.1, 'Чорногора вночі — художня візуалізація'),
           (9.28, 16.95, 'Небо: ESO/S. Brunier (CC BY 4.0) · сітка старого атласу — художньо'),
           (17.45, 21.9, 'Художньо · на карті: погляд у кожен бік до першого стовбура'),
           (22.38, 30.42, 'Схема: якби Всесвіт був безмежний і вічний'),
           (30.8, 38.6, 'Таким було б небо за умов парадоксу — художньо'),
           (38.95, 44.2, 'Космічна павутина — художня схема · вік Всесвіту: Planck, 2018'),
           (44.58, 48.3, 'Схема, не в масштабі'),
           (48.62, 56.58, 'Космологічне червоне зміщення — схема'),
           (57.0, 60.2, 'Чорногора вночі — художня візуалізація'),
           (60.55, 66.12, 'Небо в мікрохвилях: карта WMAP (NASA), контраст посилено'),
           (66.42, 68.85, 'Реліктове випромінювання: WMAP, 9 років спостережень (NASA)'),
           (69.12, 75.12, 'Рупорна антена Bell Labs, Голмдел, США · фото: NASA'),
           (75.5, 83.62, 'Художня візуалізація'),
           (83.98, 91.6, 'Чорногора вночі — художня візуалізація')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 49.3
END_CARD = 91.9
END_TITLE = 'Чому вночі\nнебо чорне'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'night_dark', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
ORANGE = (255, 170, 95)
ICE = (175, 205, 255)
GREY = (205, 212, 228)
RED = (255, 110, 90)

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

def _ease_out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def DRAW(img, t, H_):
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 500)
    f_big = H_['font']('Unbounded.ttf', 84, 600)
    f_huge = H_['font']('Unbounded.ttf', 120, 600)
    L = _lab(t)
    sh = L.get('shot')
    # G: the age of the universe, counting up
    al = _fade(t, 40.8, 44.2)
    if al > 0:
        v = int(13_800_000_000 * _ease_out((t - 40.9) / 2.4))
        s = f'{v:,}'.replace(',', ' ')
        _text(img, (540, 318), s, f_big, SUN_C, alpha=al)
        _text(img, (540, 412), 'років', f_mid, GREY, alpha=al)
    # H: the Earth and the edge of what we can see
    if sh == 'horizon':
        al = _fade(t, 44.7, 48.3)
        e = L.get('earth'); rg = L.get('ring')
        if e: _text(img, (e[0], e[1] + 44), 'Земля', f_sm, ICE, alpha=al)
        if rg: _text(img, (rg[0], rg[1] - 40), 'звідси світло вже долетіло', f_sm, ORANGE, alpha=al)
        if rg and e: _text(img, (rg[0], 2 * e[1] - rg[1] + 56), 'а звідти — ще в дорозі', f_sm, GREY, alpha=_fade(t, 45.6, 48.3))
    # I: the spectrum bar and the wave's colour
    if sh == 'redshift':
        al = _fade(t, 48.7, 56.6)
        _text(img, (300, 460), 'видиме світло', f_sm, GREY, alpha=al)
        _text(img, (790, 460), 'інфрачервоне', f_sm, (200, 120, 110), alpha=al)
        _text(img, (540, 862), 'далека галактика', f_sm, GREY, alpha=_fade(t, 48.7, 51.5))
        _text(img, (540, 1568), 'Земля', f_sm, ICE, alpha=al)
        nm = L.get('nm')
        if nm and nm > 760:
            _text(img, (540, 600), 'невидиме для ока', f_mid, RED, alpha=_fade(t, 54.6, 56.6))
    # K: the microwave sky
    al = _fade(t, 63.95, 66.1)
    if al > 0 and sh == 'micro':
        _text(img, (540, 318), 'якби очі бачили мікрохвилі', f_mid, (235, 240, 250), alpha=al)
    # M: Holmdel, the Nobel prize
    if sh == 'horn':
        _text(img, (540, 318), 'Голмдел, США · 1964', f_big if False else f_mid, (250, 240, 220), alpha=_fade(t, 69.3, 72.9))
        al = _fade(t, 73.15, 75.25)
        _text(img, (540, 300), 'Нобелівська премія з фізики, 1978', f_mid, SUN_C, alpha=al)
        _text(img, (540, 360), 'Арно Пензіас і Роберт Вілсон', f_sm, (250, 240, 220), alpha=al)
    # N: one per cent of the snow
    al = _fade(t, 81.6, 83.7)
    if al > 0 and sh == 'tv':
        _text(img, (540, 330), '≈ 1 %', f_huge, ORANGE, alpha=al)

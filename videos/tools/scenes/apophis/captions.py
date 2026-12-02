# «Апофіс» — captions and drawings over the frames (render.py writes screen positions to work/apophis/labels.json).
# Voice (scene.json parts): the read at +0.3 s; the closing question moved to start at ~75.9 s (a 2-s pause before it).
# No caption runs across a cut (the shot changes: 5.3 · 14.0 · 21.9 · 31.4 · 39.8 · 45.8 · 54.3 · 65.8 · 68.2 · 74.2).
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 82.0
HOOK_SIZE = 64
HOOK_Y = 470
CAPTIONS = [
    (-1.0, 7.0, 'hook', 'Він пролетить\nближче за супутники'),
    (7.42, 10.3, 'cap', 'Ближче, ніж супутники зв\u2019язку'),
    (10.55, 13.25, 'cap', 'лише 32 000 км від поверхні'),
    (13.37, 16.67, 'cap', 'Удесятеро ближче, ніж Місяць'),
    (17.02, 18.85, 'cap', 'Його назвали Апофіс'),
    (18.99, 21.25, 'cap', 'на честь єгипетського\nбога хаосу'),
    (21.66, 24.05, 'cap', 'Відкрили 2004 року'),
    (24.17, 29.2, 'cap', 'У грудні ймовірність удару\nсягнула 2,7 %'),
    (29.72, 31.1, 'cap', 'Тоді це був рекорд'),
    (31.63, 33.8, 'cap', 'Що, якби він влучив?'),
    (34.3, 36.95, 'cap', 'Енергія — понад 1000 мегатонн'),
    (37.26, 39.45, 'cap', 'Це десятки тисяч Хіросім'),
    (39.83, 43.45, 'cap', 'Більшість будівель упала б\nу радіусі 15 км'),
    (43.87, 45.22, 'cap', 'ціле велике місто'),
    (45.69, 47.66, 'cap', 'Але вчені все перерахували'),
    (47.92, 51.65, 'cap', 'удару не буде ні 2029-го,\nні 2068-го'),
    (52.15, 53.7, 'cap', 'щонайменше 100 років'),
    (54.2, 56.36, 'cap', 'Натомість буде видовище'),
    (56.66, 61.98, 'cap', 'Увечері 13 квітня Апофіс\nпропливе над Україною'),
    (62.25, 65.2, 'cap', 'і його буде видно\nбез телескопа'),
    (65.56, 67.92, 'cap', 'Земне тяжіння\nзмінить його орбіту'),
    (68.13, 71.35, 'cap', 'а поруч летітимуть\nдва зонди'),
    (71.55, 73.6, 'cap', 'від NASA і Європейського\nкосмічного агентства'),
    (75.64, 77.6, 'cap', 'Ти вийдеш подивитися\nна Апофіс?'),
]
NAMES = [(17.1, 21.2, 'АПОФІС')]
SUBS = [(17.3, 21.2, 'астероїд 99942 · ~340 м')]
CREDITS = [(0.2, 7.0, 'Художня візуалізація · Земля: NASA Blue Marble, Black Marble'),
           (7.4, 16.6, 'Траєкторія — за даними NASA/JPL; масштаб відстаней справжній'),
           (17.1, 21.2, 'Форма астероїда — художня (за радарними даними він двоцілий)'),
           (31.7, 45.2, 'Умовний сценарій: удару не буде · енергія й радіус — The Planetary Society'),
           (54.2, 65.1, 'Небо над Україною 13.04.2029 — розрахунок JPL Horizons'),
           (65.6, 73.5, 'Орбіти — ESA; зонди OSIRIS-APEX (NASA) і Ramses (ESA)')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 22.2
END_CARD = 78.4
END_TITLE = 'Апофіс\n13.04.2029'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'apophis', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
ORANGE = (255, 170, 95)
ICE = (175, 205, 255)
GREEN = (140, 230, 160)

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

def _clampx(x, w=180):
    return min(1080 - w, max(w, x))

# the Eiffel Tower outline (unit height, x from the axis), drawn as a thin line at the rock's true scale
_EIF = [(-0.5, 0.0), (-0.36, 0.0), (-0.28, 0.06), (-0.22, 0.12), (-0.16, 0.06), (-0.08, 0.0), (0.08, 0.0), (0.16, 0.06),
        (0.22, 0.12), (0.28, 0.06), (0.36, 0.0), (0.5, 0.0), (0.33, 0.17), (0.215, 0.20), (0.19, 0.30), (0.12, 0.36),
        (0.09, 0.39), (0.07, 0.58), (0.045, 0.62), (0.03, 0.88), (0.012, 0.93), (0.006, 1.0), (-0.006, 1.0), (-0.012, 0.93),
        (-0.03, 0.88), (-0.045, 0.62), (-0.07, 0.58), (-0.09, 0.39), (-0.12, 0.36), (-0.19, 0.30), (-0.215, 0.20), (-0.33, 0.17), (-0.5, 0.0)]

def _poly(img, pts, col, w, alpha):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line(pts, fill=col + (int(255 * alpha),), width=w, joint='curve')
    gl = lay.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(gl); img.alpha_composite(lay)

def DRAW(img, t, H_):
    f_mid = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 500)
    f_num = H_['font']('Unbounded.ttf', 46, 600)
    f_big = H_['font']('Unbounded.ttf', 120, 600)
    L = _lab(t)
    # HOOK: the Eiffel Tower (rendered in 3D beside the rock, the same scale): names under both
    al = _fade(t, 5.0, 7.0)
    if al > 0 and L.get('tower'):
        x, y = L['tower']
        _text(img, (_clampx(x, 200), min(1770.0, y + 50)), 'Ейфелева вежа · 330 м', f_sm, (235, 240, 255), alpha=al)
        _text(img, (_clampx(L['rock'][0] + 60), min(1700.0, L['rock'][1] + 300)), 'Апофіс · ~340 м', f_sm, ORANGE, alpha=al)
    # SAT: the satellite beside us, Apophis below us
    al = _fade(t, 7.5, 13.2)
    if al > 0 and L.get('sat'):
        x, y = L['sat']
        _text(img, (250, 640), 'супутник зв\u2019язку\n35 786 км над Землею', f_sm, ICE, alpha=al)
    al = _fade(t, 8.8, 13.2)
    if al > 0 and L.get('apo') and L.get('shot') == 'sat':
        x, y = L['apo']
        if 60 < x < 1020 and 250 < y < 1700:
            _text(img, (_clampx(x + 150, 200), y + 10), 'Апофіс · 32 000 км', f_sm, ORANGE, alpha=al)
    al = _fade(t, 13.5, 16.6)
    if al > 0 and L.get('apo') and L.get('shot') == 'far':
        x, y = L['apo']; _text(img, (max(110, x - 120), y - 40), 'Апофіс', f_sm, ORANGE, alpha=al)
    al = _fade(t, 14.4, 16.6)
    if al > 0 and L.get('moon'):
        x, y = L['moon']; _text(img, (_clampx(x, 200), y - 52), 'Місяць · 384 400 км', f_sm, (230, 230, 235), alpha=al)
    if al > 0 and L.get('earth') and L.get('shot') == 'far':
        x, y, r = L['earth']; _text(img, (_clampx(x, 200), y + 70), 'Земля', f_sm, ICE, alpha=al)
    # FOUND: the probability climbing (Dec 2004: 2.7 %)
    al = _fade(t, 21.8, 31.05)
    if al > 0:
        p = 2.7 * min(1.0, max(0.0, (t - 24.3) / 4.5)) ** 1.6
        _text(img, (540, 700), f'{p:.1f} %'.replace('.', ','), f_big, ORANGE, alpha=al)
        _text(img, (540, 800), 'ймовірність удару у 2029 (грудень 2004)', f_sm, (225, 228, 236), alpha=al)
        if L.get('dot'):
            x, y = L['dot']
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse((x - 34, y - 34, x + 34, y + 34), outline=ORANGE + (int(220 * al),), width=3)
            img.alpha_composite(lay)
    al = _fade(t, 29.8, 31.05)
    if al > 0: _text(img, (540, 880), 'рекорд на той час', f_mid, (255, 255, 255), alpha=al)
    # WHATIF: «умовно» and the energy
    al = _fade(t, 31.7, 36.9)
    if al > 0: _text(img, (540, 330), 'ЯКБИ…', f_num, (255, 215, 190), alpha=al)
    al = _fade(t, 34.4, 36.9)
    if al > 0: _text(img, (540, 430), '> 1000 Мт', f_num, ORANGE, alpha=al)
    # the 15-km ring
    al = _fade(t, 40.0, 45.2)
    if al > 0 and L.get('edge'):
        x, y = L['edge']; _text(img, (min(980, x + 80), y), '15 км', f_num, ORANGE, alpha=al)
    # SAFE: the years, ticked off
    for i, (txt, a) in enumerate((('2029 — мимо', 48.6), ('2036 — мимо', 49.6), ('2068 — мимо', 50.6), ('100+ років — безпечно', 52.2))):
        al = _fade(t, a, 53.65)
        if al > 0: _text(img, (540, 330 + 72 * i), txt, f_mid, GREEN, alpha=al)
    # SKY: the clock, the direction
    al = _fade(t, 54.2, 65.1)
    if al > 0 and L.get('h') is not None:
        h = L['h']; hh = int(h) % 24; mm = int((h - int(h)) * 60)
        _text(img, (540, 330), f'13 квітня 2029 · {hh:02d}:{mm:02d}', f_num, SUN_C, alpha=al)
        _text(img, (540, 410), 'небо над Україною · дивимось на південь', f_sm, (215, 222, 236), alpha=al)
        if L.get('apo'):
            x, y = L['apo']
            # only while the dot itself is on screen (fading out near the edges)
            ein = min(x - 30.0, 1050.0 - x, y - 120.0, (L.get('ground', 1700.0) - 20.0) - y) / 90.0
            ein = max(0.0, min(1.0, ein))
            if ein > 0: _text(img, (min(1000.0, max(80.0, x)), y - 54), 'Апофіс', f_sm, (255, 235, 210), alpha=al * ein)
        if L.get('ground'):
            _text(img, (540, min(1700.0, L['ground'] + 120)), 'найвище — бл. 23:45, на 35° над обрієм', f_sm, (215, 222, 236), alpha=al * _fade(t, 58.0, 65.1))
    # ORBIT: before / after
    al = _fade(t, 65.6, 67.85)
    if al > 0:
        k = L.get('k', 0.0)
        _text(img, (540, 360), 'оберт навколо Сонця: ' + ('~0,9 року' if k < 0.5 else 'було 0,9 року, стане ~1,2'), f_mid, ORANGE, alpha=al)
        if L.get('earth'):
            x, y = L['earth']; _text(img, (_clampx(x, 120), y + 44), 'Земля', f_sm, ICE, alpha=al)
    # PROBES
    al = _fade(t, 68.6, 73.6)
    for key, name in (('p1', 'OSIRIS-APEX · NASA'), ('p2', 'Ramses · ESA')):
        if al > 0 and L.get(key):
            x, y = L[key]; _text(img, (_clampx(x, 200), y - (46 if y < 1100 else 100)), name, f_sm, (255, 225, 170), alpha=al)

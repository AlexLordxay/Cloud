# «Швидкість світла» — captions and drawings (render.py writes screen positions to work/lightspeed/labels.json).
# Voice: one piece from 0.3 s. Phrase edges from the pauses. No caption runs across a dissolve
# (13.6–13.9 · 30.9–31.2 · 36.1–36.4 · 56.7–57.0 · 60.2–60.5 · 66.8–67.0 · 74.5–74.9 · 85.3–85.7 · 94.5–94.9).
import json, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 108.0
HOOK_SIZE = 62
HOOK_Y = 1460
CAPTIONS = [
    (-1.0, 3.85, 'hook', 'Ви ніколи не бачили\nСонце таким,\nяке воно зараз'),
    (4.1, 7.9, 'cap', 'Його світло летить до нас\n8 хв 20 с'),
    (8.2, 12.85, 'cap', 'Якби Сонце зникло —\n8 хвилин ми б нічого не помітили'),
    (14.0, 17.5, 'cap', 'Світло — це хвилі'),
    (17.85, 20.5, 'cap', 'вони летять навіть\nкрізь порожнечу космосу'),
    (20.9, 24.0, 'cap', 'з найбільшою\nможливою швидкістю'),
    (24.25, 27.3, 'cap', 'майже 300 000 км\nза секунду'),
    (27.7, 30.85, 'cap', 'Швидше не може рухатися\nніщо у Всесвіті'),
    (31.3, 35.7, 'cap', 'За 1 секунду світло облетіло б\nЗемлю 7,5 раза'),
    (36.5, 41.5, 1700, 'Уперше цю швидкість оцінили\n350 років тому — дивлячись на Юпітер'),
    (41.85, 44.2, 1700, 'Данський астроном Оле Ремер\nпомітив:'),
    (44.45, 48.6, 1700, 'супутник Іо ховається в тінь\nто раніше, то пізніше'),
    (48.8, 53.0, 1700, 'залежно від того, наближається\nдо нього Земля чи віддаляється'),
    (53.45, 56.6, 1700, 'Світлу просто треба\nбільше часу, щоб долетіти'),
    (57.25, 60.15, 'cap', 'Від Місяця — 1,3 секунди'),
    (60.6, 64.2, 'cap', 'Сигнал від марсохода —\nвід 3 до 22 хвилин'),
    (64.45, 66.7, 'cap', 'керувати ним «наживо»\nнеможливо'),
    (67.2, 70.6, 'cap', '«Вояджер-1» цієї осені відлетів\nна відстань світлової доби'),
    (70.8, 74.3, 'cap', 'його сигнал іде до Землі\nцілу добу'),
    (75.0, 77.35, 'cap', 'Що далі дивишся —\nто глибше в минуле'),
    (77.85, 81.6, 'cap', 'Світло Бетельгейзе вирушило\nпонад 500 років тому'),
    (81.85, 85.25, 'cap', 'приблизно тоді, коли вперше\nзгадали козаків'),
    (85.8, 90.25, 'cap', 'Світло Андромеди летить\n2,5 мільйона років'),
    (90.8, 94.3, 'cap', 'Коли воно вирушило,\nлюдей нашого виду ще не було'),
    (95.0, 99.65, 'cap', 'Тож уночі ви бачите не те небо,\nяке є, а те, яке було'),
    (100.2, 104.0, 'hook', 'А куди б ви полетіли\nпершим зі швидкістю\nсвітла?'),
]
CREDITS = [(0.3, 7.9, 'Сонце — з 3D-планетарію «Небозвід» · nebozvid.com.ua'),
           (8.5, 13.5, 'Сонце — «Небозвід» · масштаби умовні, Земля збільшена'),
           (14.0, 21.4, 'Електромагнітна хвиля — схема · Сонце — «Небозвід»'),
           (21.8, 30.8, 'Схема · Венера — текстура NASA · розміри й відстані умовні'),
           (31.3, 35.8, 'Земля: NASA Blue Marble'),
           (36.5, 56.6, 'Юпітер, Іо — текстури NASA · розміри Іо й тіні збільшено'),
           (57.2, 66.7, 'Місяць, Марс — текстури NASA · відстані стиснуто'),
           (67.2, 74.3, 'Вояджер-1 — схематична модель · 18.11.2026 — 1 світлова доба (NASA)'),
           (75.0, 80.3, 'Зорі — каталог Hipparcos · Бетельгейзе ≈ 500–650 св. років'),
           (80.6, 85.2, 'Бетельгейзе зблизька — художня візуалізація (як у відео «Бетельгейзе»)'),
           (85.8, 94.3, 'Андромеда (M31) — фото: Lviatour, CC BY-SA 4.0 (Wikimedia Commons)'),
           (95.0, 99.6, 'Художня візуалізація')]
CUTS = []
FADE_IN = 0
SUBSCRIBE_AT = 36.6
SUBSCRIBE_Y = 300
END_CARD = 104.2
END_TITLE = 'Швидкість світла\n299 792 км/с'
NEXT_TEASE = 'Не проґав наступне відео'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'lightspeed', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GOLD = (255, 205, 120)
ICE = (175, 205, 255)
WHITE = (255, 255, 255)
GREY = (200, 208, 224)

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

def _on(p, m=60):
    return p is not None and m < p[0] < 1080 - m and m < p[1] < 1920 - m

def _cl(x, w=170): return min(1080 - w, max(w, x))

def _big(img, H_, txt, sub, a, y=330, col=SUN_C, size=96):
    if a <= 0: return
    _text(img, (540, y), txt, H_['font']('Unbounded.ttf', size, 600), col, alpha=a)
    if sub: _text(img, (540, y + 80), sub, H_['font']('Commissioner.ttf', 36, 600), GREY, alpha=a)

def DRAW(img, t, H_):
    L = _lab(t); sh = L.get('shot')
    f_sm = H_['font']('Commissioner.ttf', 34, 600)
    # ---- 8:20, then the countdown while the Sun is gone
    a = _fade(t, 4.1, 8.7, 0.4)
    _big(img, H_, '8:20', 'хвилин : секунд — від Сонця до Землі', a)
    if 10.1 < t < 13.9:
        u = min(1.0, max(0.0, (t - 10.2) / 3.0))
        s = int(round(u * 500))
        _big(img, H_, f'{s // 60}:{s % 60:02d}', 'Сонця вже немає — а Земля ще освітлена' if u < 1 else 'світло скінчилося', _fade(t, 10.1, 13.55, 0.3),
             col=(255, 150, 110) if u >= 1 else SUN_C)
    if sh == 'sun' and _on(L.get('earth')) and 9.6 < t < 13.8:
        x, y, r = L['earth']; _text(img, (x, y + r + 42), 'Земля', f_sm, WHITE, alpha=_fade(t, 9.6, 13.8, 0.4))
    # ---- the speed
    a = _fade(t, 24.3, 28.0, 0.4)
    _big(img, H_, '299 792', 'кілометрів за секунду', a, size=104)
    if sh == 'wave' and 14.2 < t < 30.8:
        a = max(_fade(t, 14.3, 17.2, 0.4), _fade(t, 22.0, 24.0, 0.4))
        _text(img, (835, 470), 'електричне поле', f_sm, GOLD, alpha=a)
        _text(img, (835, 520), 'магнітне поле', f_sm, ICE, alpha=a)
        if L.get('venus') and 21.6 < t < 25.6:
            x, y, r = L['venus']
            lx, ly = x + 0.71 * r + 50, y - 0.71 * r - 40
            _text(img, (min(lx, 1000), ly), 'Венера', f_sm, (255, 225, 170), alpha=_fade(t, 21.9, 23.4, 0.35))
        if _on(L.get('earthdot')) and t > 29.4 and L['earthdot'][1] < 1290:
            x, y = L['earthdot']; _text(img, (x, y + 48), 'Земля', f_sm, WHITE, alpha=_fade(t, 29.5, 31.0, 0.4))
    # ---- 7.5 laps
    if sh == 'earth':
        laps = L.get('laps', 0.0)
        _big(img, H_, f'{laps:.1f}'.replace('.', ',') + '×', 'обертів навколо Землі за 1 секунду', _fade(t, 31.4, 36.2, 0.3))
    # ---- Jupiter, Io, the shadow; Rømer's picture
    if sh == 'jup':
        a = _fade(t, 36.6, 52.8, 0.5)
        if _on(L.get('io')) and a > 0:
            x, y = L['io'][:2]; _text(img, (_cl(x + 120), y), 'Іо', f_sm, WHITE, alpha=a)
        if L.get('shadow') and L['shadow'][2] > 0.05 and _on(L['shadow'][:2]):
            x, y = L['shadow'][:2]; _text(img, (_cl(x + 150), y), 'тінь\nЮпітера', f_sm, ICE, alpha=a * L['shadow'][2])
        _big(img, H_, '1676', 'Оле Ремер, Паризька обсерваторія', _fade(t, 41.9, 44.2, 0.3))
        a2 = _fade(t, 54.2, 56.7, 0.3)
        if a2 > 0:
            for k_, txt, col in (('near', 'Земля ближче —\nзатемнення раніше', ICE), ('far', 'Земля далі —\nна ~17 хв пізніше', GOLD)):
                if _on(L.get(k_), 20):
                    x, y = L[k_]; _text(img, (_cl(x + (230 if k_ == 'near' else -230), 230), y + (0 if k_ == 'near' else 40)), txt, f_sm, col, alpha=a2)
            if _on(L.get('sun'), 20):
                x, y = L['sun']; _text(img, (x + 120, y + 10), 'Сонце', f_sm, SUN_C, alpha=a2)
            if _on(L.get('jup'), 20):
                x, y = L['jup']; _text(img, (x + 140, y), 'Юпітер', f_sm, GOLD, alpha=a2)
    # ---- the Moon, Mars, Voyager
    if sh == 'moon':
        u = L.get('u', 0.0)
        v = max(0.0, min(1.3, u * 1.3))
        _big(img, H_, f'{v:.1f} с'.replace('.', ','), 'від Місяця до Землі', _fade(t, 57.3, 60.3, 0.3))
    if sh == 'mars':
        _big(img, H_, '3–22 хв', 'від Марса до Землі — залежно від відстані', _fade(t, 60.6, 66.8, 0.3), size=88)
        if _on(L.get('site')):
            x, y = L['site']; _text(img, (_cl(x - 150), y + 40), 'марсохід', f_sm, WHITE, alpha=_fade(t, 61.2, 66.7, 0.4))
    if sh == 'voyager':
        _big(img, H_, '1 доба', '≈ 25,9 млрд км від Землі', _fade(t, 67.3, 74.4, 0.3))
        if _on(L.get('sun'), 30):
            x, y = L['sun']; _text(img, (_cl(x), y + 50), 'Сонце', f_sm, SUN_C, alpha=_fade(t, 68.0, 74.3, 0.4))
    # ---- the past
    if sh == 'stars':
        if _on(L.get('betel')) and t < 80.6:
            x, y = L['betel']; _text(img, (_cl(x + 160, 200), y - 10), 'Бетельгейзе', f_sm, (255, 170, 120), alpha=_fade(t, 75.6, 80.6, 0.4))
        _big(img, H_, '≈ 1489', 'тоді вирушило її світло', _fade(t, 80.4, 85.3, 0.4))
    if sh == 'm31':
        _big(img, H_, '2 500 000', 'років летить це світло', _fade(t, 85.9, 94.4, 0.4), size=92)

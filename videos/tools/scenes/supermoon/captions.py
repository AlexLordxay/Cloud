# «Суперповня 24 грудня» — captions and labels over the frames (render.py).
# Voice: one read (voice_raw.mp3), video time = its own + 0.3 s; phrase times from ffmpeg silencedetect (-32 dB, 0.12 s).
# Labels follow the positions render.py wrote to work/supermoon/labels.json.
import json, math, os
from PIL import Image, ImageDraw, ImageFilter

DURATION = 76.0
HOOK_SIZE = 66
HOOK_Y = 420
CAPTIONS = [
    (-1.0, 3.35, 'hook', 'Найбільша повня\n2026 року'),
    (6.45, 10.65, 'cap', 'Той самий Місяць —\nпросто значно ближче'),
    (11.10, 13.90, 'cap', 'Орбіта Місяця — еліпс'),
    (22.27, 23.85, 'cap', 'Найближча повня року'),
    (24.33, 26.00, 'cap', 'Розгляньмо зблизька'),
    (26.38, 30.20, 'cap', 'Моря — застиглі поля\nдавньої лави'),
    (30.59, 36.75, 'cap', 'Море Спокою: тут 1969 року\nсів «Аполлон-11»'),
    (37.23, 39.65, 'cap', 'Кратер Тихо'),
    (40.00, 42.10, 'cap', 'Йому лише ~108 млн років'),
    (42.40, 45.70, 'cap', 'Промені — до 1500 км'),
    (46.18, 48.65, 'cap', 'Удвічі більша?'),
    (49.08, 52.95, 'cap', 'Ні: лише на 14 % більша'),
    (53.26, 55.10, 'cap', 'і майже на третину яскравіша'),
    (55.41, 60.40, 'cap', 'Велетенською біля обрію її робить\nнаш мозок — ілюзія Місяця'),
    (60.87, 66.50, 'cap', 'Київ: 24 грудня о 16:05,\nна північному сході'),
    (66.79, 71.60, 'cap', 'Сфотографуйте її — і покажіть\nнам у коментарях'),
]
CREDITS = [(0.0, 10.6, 'Місяць: карти NASA/GSFC/ASU (LRO) · розміри дисків — у справжній пропорції'),
           (10.7, 24.0, 'Схема, не в масштабі · відстані — розрахунок (Astronomy Engine)'),
           (24.1, 45.8, 'Візуалізація за картами NASA LRO (LROC, LOLA) · рельєф підсилено'),
           (45.9, 55.2, 'Розміри дисків — у справжній пропорції'),
           (55.3, 71.8, 'Ілюстрація')]
CUTS = []
FADE_IN = 0
CAP_FADE = 0.3
SUBSCRIBE_AT = 56.0
SUBSCRIBE_Y = 330
END_CARD = 72.0
END_TITLE = 'Суперповня\n24 грудня'
NEXT_TEASE = 'Покажіть ваше фото в коментарях'

HERE = os.path.dirname(os.path.abspath(__file__))
_LP = os.path.join(HERE, '..', '..', 'work', 'supermoon', 'labels.json')
LAB = json.load(open(_LP)) if os.path.exists(_LP) else {}
SUN_C = (243, 185, 100)
GREY = (205, 212, 228)
RED = (255, 130, 110)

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

def _ring(img, x, y, r, col, alpha, width=3):
    if alpha <= 0: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(230 * alpha),), width=width)
    img.alpha_composite(lay)

def _km(v): return f'{int(round(v)):,}'.replace(',', ' ') + ' км'

def DRAW(img, t, H_):
    f_lab = H_['font']('Commissioner.ttf', 40, 600)
    f_sm = H_['font']('Commissioner.ttf', 32, 600)
    f_big = H_['font']('Unbounded.ttf', 60, 600)
    f_cnt = H_['font']('Unbounded.ttf', 84, 600)
    L = _lab(t); shot = L.get('shot')
    if shot in ('two', 'myth') and 'may' in L:
        xm, ym, rm = L['may']; xd, yd, rd = L['dec']
        a1 = _fade(t, 0.33, 10.7, 0.4) if shot == 'two' else _fade(t, 45.7, 55.3, 0.4)
        a2 = _fade(t, 3.54, 10.7, 0.4) if shot == 'two' else a1
        _text(img, (xm, ym + rd + 70), '31 травня', f_lab, GREY, alpha=a1, blur=6)
        _text(img, (xm, ym + rd + 120), _km(406126), f_sm, GREY, alpha=a1, blur=6)
        _text(img, (xd, yd + rd + 70), '24 грудня', f_lab, SUN_C, alpha=a2, blur=6)
        _text(img, (xd, yd + rd + 120), _km(356729), f_sm, SUN_C, alpha=a2, blur=6)
        if shot == 'myth':
            if 'twice' in L:
                x, y, r, k = L['twice']
                _text(img, (x, y - r - 40), '×2 ?', f_big, RED, alpha=k)
            a3 = _fade(t, 49.6, 55.3, 0.4)
            _text(img, (540, 560), '+14 % у діаметрі', f_big, SUN_C, alpha=a3)
            _text(img, (540, 650), '≈ +30 % світла', f_lab, (250, 236, 200), alpha=_fade(t, 53.3, 55.3, 0.35), blur=6)
    if shot == 'orbit':
        al = _fade(t, 10.9, 24.0, 0.5)
        ex, ey = L['earth']; _text(img, (ex, ey + 70), 'Земля', f_sm, (150, 190, 255), alpha=al, blur=6)
        ax, ay = L['apo']; _text(img, (ax + 10, ay - 60), 'апогей', f_sm, GREY, alpha=al, blur=6)
        px, py = L['peri']; _text(img, (px - 10, py - 60), 'перигей', f_sm, SUN_C, alpha=al, blur=6)
        a2 = _fade(t, 14.2, 24.0, 0.4)
        _text(img, (540, 380), _km(L['dist']), f_cnt, SUN_C if L['k'] > 0.98 else (240, 240, 245), alpha=a2)
        _text(img, (540, 465), 'від Землі в мить повні', f_sm, GREY, alpha=a2, blur=6)
    if shot == 'close':
        for name, a, b in (('Море Ясності', 26.6, 30.4), ('Море Дощів', 27.0, 30.4), ('Океан Бур', 27.4, 30.4),
                           ('Море Спокою', 27.8, 36.9), ('Тихо', 37.6, 45.7)):
            if name in L:
                x, y = L[name]
                _text(img, (x, y), name, f_lab if name != 'Тихо' else f_big, (255, 255, 255) if name != 'Тихо' else SUN_C,
                      alpha=_fade(t, a, b, 0.35), blur=7)
        if 'Аполлон-11' in L:
            x, y = L['Аполлон-11']; al = _fade(t, 33.2, 36.9, 0.4)
            _ring(img, x, y, 26 + 3 * math.sin(t * 3), SUN_C, al, 4)
            _text(img, (x, y + 70), 'Аполлон-11\n20.07.1969', f_sm, SUN_C, alpha=al, blur=6)
    if shot == 'illusion':
        al = _fade(t, 55.6, 60.5, 0.4)
        x, y, r = L['low']; _text(img, (x, y - r - 50), 'біля обрію', f_sm, (255, 200, 150), alpha=al, blur=6)
        x2, y2, r2 = L['high']; _text(img, (x2, y2 + r2 + 50), 'високо в небі', f_sm, GREY, alpha=al, blur=6)
        _text(img, (540, 900), 'однаковий розмір', f_lab, (255, 255, 255), alpha=_fade(t, 57.2, 60.5, 0.4), blur=6)
    if shot == 'where':
        al = _fade(t, 60.6, 66.7, 0.4)
        _text(img, (540, 470), '16:05', f_cnt, SUN_C, alpha=al)
        _text(img, (540, 560), '24 грудня · Київ', f_lab, GREY, alpha=al, blur=6)
        for x, az in L.get('ticks', []):
            name = {0: 'Пн', 45: 'ПнСх', 90: 'Сх'}[int(az)]
            _text(img, (x, L['hy'] + 90), name, f_lab, (230, 230, 240), alpha=al, blur=6)

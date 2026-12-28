# «Твій політ до народження» — написи. Години біля планет — справжні: стільки світло летить звідти до Землі того дня.
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'birthvideo', 'lab'); CFG = json.load(open(os.path.join(HERE, 'config.json')))
import astronomy as A
_T = A.Time.Make(*CFG['utc']); _q = lambda b: (lambda v: math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2) * 499.004784)(A.GeoVector(getattr(A.Body, b), _T, False)); SEC = {b: _q(b) for b in ('Neptune', 'Saturn', 'Jupiter', 'Mars', 'Moon')}; _b = (CFG['utc'][3] + CFG['tz_h']) * 3600 + CFG['utc'][4] * 60
def hm(s): s = (_b - s) % 86400; return f'{int(s // 3600):02d}:{int(s // 60 % 60):02d}'
def dur(s): m = int(s / 60 + .5); return f'{s:.1f}'.replace('.', ',') + ' секунди' if s < 60 else (f'{m // 60} год ' if m >= 60 else '') + f'{m % 60} хв'
BORN = hm(0); DURATION = 66.7; HOOK_SIZE = 66; HOOK_Y = 1610; CITY5 = dict(Чернівці='Чернівцями').get(CFG['city'], 'містом')
CAPTIONS = [(-1.0, 1.95, 'hook', 'Це — ти'), (2.1, 4.30, 'hook', 'За кілька годин\nдо народження'),
    (5.0, 10.6, 1690, 'Того дня планети\nстояли саме так'), (15.3, 18.3, 1690, 'І крізь них летіло\nтвоє світло'),
    (20.0, 22.15, 1560, 'Повз синій Нептун'), (22.7, 24.75, 1600, 'Понад кільцями Сатурна,'), (24.85, 27.75, 1600, 'де кожна крижинка\nна мить ставала золотою'),
    (28.1, 30.9, 1560, 'Повз Юпітер —\nнайбільшу з планет'), (31.4, 33.6, 1560, 'Повз червоний Марс'),
    (34.15, 36.8, 1600, 'Останній поворот — Місяць'), (37.3, 41.2, 1560, 'Кінцева зупинка:\nпланета Земля'),
    (43.08, 46.78, 1690, f'Опівдні над {CITY5}\nстояли саме ці зорі'), (46.93, 49.48, 1690, 'Просто їх ховало\nденне світло'),
    (50.68, 53.23, 1590, f'Рівно о {BORN}\nв одному вікні'), (53.38, 56.1, 1590, 'засвітилося світло')]
NAMES = []; SUBS = []; CUTS = []; FADE_IN = 0; CAP_FADE = .3; END_CARD = 62.7; END_TITLE = 'Які зорі стояли\nнад тобою?'; NEXT_TEASE = 'Напиши дату й місто'
ST = [(19.9, 22.15, 'Neptune', 'Нептун'), (22.7, 27.5, 'Saturn', 'Сатурн'), (28.1, 30.7, 'Jupiter', 'Юпітер'), (31.3, 33.6, 'Mars', 'Марс'), (34.2, 36.7, 'Moon', 'Місяць')]
UK = dict(Mercury='Меркурій', Venus='Венера', Earth='Земля', Mars='Марс', Jupiter='Юпітер', Saturn='Сатурн', Uranus='Уран', Neptune='Нептун')
CREDITS = [(5.2, 9.2, '3D-візуалізація · напрямки на планети — розрахунок, розміри й відстані умовні'), (22.9, 27.3, 'Час — за швидкістю світла: рівно стільки воно летить звідси до Землі'), (34.2, 36.7, 'Рельєф Місяця: NASA/LRO'), (37.3, 41.1, 'Земля: NASA Blue Marble · зима — візуалізація'), (44.2, 48.6, 'Небо — розрахунок на ту мить · місто умовне · зорі: NASA/GSFC SVS')]
GOLD = (243, 185, 100); GREY = (218, 224, 236)
def _f(t, a, b, d=.4): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t):
    p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def tag(img, f, x, y, s, al, fill=(255, 255, 255), anchor='mm'):
    if al <= 0 or not -80 < x < 1160: return
    for bl, col in ((6, (0, 0, 0, int(225 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x, y + (2 if bl else 0)), s, font=f, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
_F = {}
def DRAW(img, t, C):
    if not _F: _F.update(s=C['font']('Commissioner.ttf', 30, 600), c=C['font']('Commissioner.ttf', 46, 700), n=C['font']('Commissioner.ttf', 50, 700), q=C['font']('Commissioner.ttf', 33, 500), d=C['font']('Unbounded.ttf', 78, 600), e=C['font']('Unbounded.ttf', 58, 600), v=C['font']('Unbounded.ttf', 66, 700))
    L = _lab(t); B = C['draw_block']
    al = _f(t, 11.6, 19.2, .7); B(img, CFG['date'], _F['d'], 330, al, fill=GOLD)
    if 4.3 < t < 19.6:      # проліт системою: назви біля планет
        fd = L.get('fade', 1.0) * _f(t, 4.5, 19.3, .5)
        for n, u in list(UK.items()) + [('Sun', 'Сонце')]:
            q = L.get('m_' + n)
            if not q: continue
            x, y, r = q[:3]; fv = q[3] if len(q) > 3 else 1.0
            if n == 'Sun': fv *= max(0, min(1, (r - 110) / 40))
            g = _f(r, 45, 1e9, 75); sz = int(round(30 + 16 * g)); ly = y + r + 28 + 16 * g; hw = 62 + 28 * g; _F.setdefault(sz, C['font']('Commissioner.ttf', sz, int(600 + 100 * g))); ins = min(max(0, min(1, (x - hw + 10) / 40)), max(0, min(1, (1080 - hw - x + 10) / 40))); k = fd * fv * ins * max(0, min(1, (1610 - ly) / 60)) * max(0, min(1, (r - 7) / 5))
            for q2, v2 in L.items():      # підпис не лягає на інше тіло
                if q2[:2] == 'm_' and q2 != 'm_' + n: k *= max(0, min(1, (math.hypot(x - v2[0], ly - v2[1]) - v2[2] - 6) / 26))
            tag(img, _F[sz], x, ly, u, k, (170, 215, 255) if n == 'Earth' else (255, 240, 214))
    for a, b, n, u in ST: al = _f(t, a, b); B(img, hm(SEC[n]), C['f_tick'], 330, al, fill=GOLD); B(img, u, _F['n'], 428, al); B(img, f'світлу до Землі — {dur(SEC[n])}', _F['q'], 488, al, fill=GREY)
    if 'city' in L: x, y = L['city']; tag(img, _F['c'], x + 34, y - 36, CFG['city'], _f(t, 39.3, 41.5), (255, 226, 170), 'lm')
    if 42.3 < t < 49.95:      # зорі над містом
        al = _f(t, 42.73, 49.43, .6); B(img, BORN, C['f_tick'], 330, al, fill=GOLD); B(img, 'Небо над Чернівцями' if CFG['city'] == 'Чернівці' else 'Небо над містом', _F['n'], 432, al); k2 = _f(t, 44.03, 48.93, .5); B(img, 'без денного світла', _F['q'], 492, k2, fill=GREY)
        for q, v in L.items():
            if q[:2] == 'p_' and q[2:] not in ('Уран', 'Нептун'): tag(img, _F['s'], min(max(v[0], 100), 960), v[1] + 70, q[2:], v[2] * k2, (255, 240, 214))
            if q[:2] == 'c_' and 60 < v[0] < 1020 and v[1] > 600: tag(img, _F['s'], v[0] - 40, v[1] + 205, q[2:], v[2] * k2, (150, 200, 255))
    out = max(0.0, min(1.0, (END_CARD + .15 - t) / .45))
    if t > 50.0: al = _f(t, 50.13, 57.2, .7); B(img, BORN, C['f_tick'], 330, al, fill=GOLD); B(img, f"{CFG['date']} · {CFG['city']}", _F['n'], 432, al)
    if 56.6 < t < END_CARD + .3:      # фінальний напис і ім'я
        B(img, 'І у Всесвіті стало', _F['e'], 1400, _f(t, 56.95, 90, .8) * out, spacing=20); B(img, 'на одну прекрасну\nлюдину більше', _F['e'], 1528, _f(t, 58.4, 90, .9) * out, spacing=24)
        if CFG.get('name'): B(img, f"Вітаємо, {CFG['name']}!", _F['v'], 1725, _f(t, 60.2, 90, .9) * out, fill=GOLD)

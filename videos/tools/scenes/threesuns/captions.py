# «Три Сонця на небі» — титри (час — на шкалі відео; голос voice_raw.mp3 без зсуву)
import json, os, math, types
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'threesuns', 'lab')
DURATION = 60.6; HOOK_SIZE = 66; HOOK_Y = 335; FADE_IN = 0; CAP_FADE = .24
CAPTIONS = [
    (.05, 5.9, 'hook', 'Три Сонця\nна небі'), (.12, 4.15, 1590, 'Морозного ранку ви можете\nпобачити на небі три Сонця'), (4.4, 5.95, 1590, 'І це не обман зору'), (6.05, 8.1, 1590, 'Справжнє — посередині'), (8.2, 11.05, 1590, 'А обабіч сяють два несправжні'), (11.2, 12.65, 1590, 'Їх малює лід'),
    (12.9, 16.8, 1590, 'У сильний мороз у повітрі\nвисять крижані кристалики:'), (16.88, 20.4, 1590, 'тонкі шестикутні пластинки\nзавбільшки з піщинку'), (20.5, 22.0, 1590, 'Вони падають плазом'), (22.05, 25.0, 1590, 'і заломлюють сонячне світло,\nначе призми'),
    (25.1, 29.6, 1590, 'Тому несправжні Сонця стоять\nна одній висоті зі справжнім'), (29.8, 32.35, 1590, 'Простягніть руку\nй розчепірте пальці:'), (32.45, 37.1, 1590, 'від великого пальця до мізинця —\nприблизно така між ними відстань'),
    (37.45, 40.7, 1590, 'Понад 900 років тому\nлітописець записав:'), (41.05, 43.85, 1590, 'сонце огородилося трьома дугами'), (43.95, 46.65, 1590, 'І гадав, на добро це\nчи на зло'),
    (46.8, 51.0, 1590, 'Шукайте їх уранці або\nперед заходом, коли Сонце низько'), (51.1, 53.8, 1590, 'Тільки спершу\nзатуліть його рукою'),
]
NAMES = []; SUBS = []; CUTS = []; QUESTION = (54.1, 56.75, 'А де ви бачили\nтаке диво?')
HD = [(12.95, 16.6, 'Діамантовий пил', 'крижинки зблизька, збільшено в сотні разів'), (22.9, 25.05, '22°', 'на стільки лід повертає промінь'), (25.35, 29.5, 'Одна висота', 'і однакова відстань обабіч — близько 22°'), (33.0, 37.0, '≈ 22°', 'розчепірена долоня витягнутої руки'), (37.6, 40.95, '7 лютого 1102 року', 'так записано в «Повісті минулих літ»'), (41.2, 46.5, 'Три дуги над Києвом', 'коло 22°, верхня дуга й несправжні Сонця'), (47.0, 50.8, 'Уранці й надвечір', 'у сильний мороз або крізь тонкі високі хмари')]
NOTES = [(2.6, 5.9, 'Гало — фізичний розрахунок сотень мільйонів променів крізь лід · краєвид — 3D'), (6.2, 12.2, 'Гало — фізичний розрахунок · краєвид — 3D-візуалізація, рельєф справжній'), (13.2, 21.9, '3D-візуалізація'), (22.2, 25.0, '3D-візуалізація · кольори розведено сильніше, ніж насправді'), (25.4, 37.0, 'Гало — фізичний розрахунок · краєвид — 3D-візуалізація'), (37.6, 40.9, 'Ілюстрація рукопису за текстом літопису'), (41.2, 46.6, '3D-реконструкція, умовна · гало — розрахунок'), (47.0, 53.7, 'Гало — фізичний розрахунок для низького Сонця · краєвид — 3D-візуалізація')]
CREDITS = []; BRIGHT = [(-1, 12.2, 1.0), (24.9, 37.0, 1.0), (41.0, 46.6, 1.0), (46.7, 58.0, .8)]; LOGO_OFF = []
SUBSCRIBE_AT = 17.4; SUBSCRIBE_Y = 1330
END_CARD = 56.9; END_TITLE = 'Шукайте три Сонця\nв морозний ранок'; NEXT_TEASE = 'Збережіть, щоб не забути'
GOLD = (243, 185, 100); GREY = (216, 222, 234); WHITE = (255, 255, 255)
def _f(t, a, b, d=.32): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t):
    p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def _txt(img, x, y, s, font, fill, al, anchor='mm'):
    if al <= 0 or not -80 < x < 1160 or not 0 < y < 1920: return
    for bl, col in ((12, (0, 0, 0, int(210 * al))), (3, (0, 0, 0, int(190 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x, y + (2 if bl else 0)), s, font=font, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
def _line(img, P, al, w=3, dash=0, col=WHITE):
    if al <= 0: return
    q = Image.new('RGBA', img.size, (0, 0, 0, 0)); D = ImageDraw.Draw(q); c = col + (int(235 * al),)
    if dash:
        for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
            L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / dash))
            for i in range(n): u, v = i / n, (i + .55) / n; D.line([(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u), (x0 + (x1 - x0) * v, y0 + (y1 - y0) * v)], fill=c, width=w)
    else: D.line([tuple(p) for p in P], fill=c, width=w, joint='curve')
    s = Image.new('RGBA', img.size, (0, 0, 0, 0)); s.putalpha(q.getchannel('A').filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .7))); img.alpha_composite(s); img.alpha_composite(q)
def DRAW(img, t, C):
    B = C['draw_block']; L = _lab(t); k = max([_f(t, a, b, .5) * g for a, b, g in BRIGHT] + [0])
    if k > 0: import numpy as np; y = np.arange(1920) / 1920.0; m = np.clip((y - .70) / .22, 0, 1) ** 1.2 * .34 + np.clip((.26 - y) / .26, 0, 1) * .20; img.alpha_composite(Image.merge('RGBA', [Image.new('L', img.size, v) for v in (10, 16, 30)] + [Image.fromarray(np.repeat((m * k * 255).astype(np.uint8)[:, None], img.size[0], 1))]))
    for a, b, s in NOTES: al = _f(t, a, b, .4); B(img, s, C['f_small'], 1830, al * .92, fill=(222, 228, 238))
    for a, b, m, s in HD: al = _f(t, a, b); B(img, m, C['f_name'], 318, al, fill=GOLD); B(img, s, C['f_end3'], 402, al, fill=WHITE)
    if L.get('sun') and 7.2 < t < 9.1: al = _f(t, 7.3, 9.0); _txt(img, L['sun'][0], L['sun'][1] - 150, 'справжнє', C['f_cap'], WHITE, al)
    if L.get('R') and 9.2 < t < 11.4: al = _f(t, 9.4, 11.3); _txt(img, min(860, max(220, L['R'][0])), L['R'][1] - 330, 'несправжнє', C['f_cap'], WHITE, al)
    if 25.5 < t < 29.6 and L.get('L') and L.get('R'):
        al = _f(t, 25.7, 29.45); g = min(1.0, max(0.0, (t - 25.8) / 1.1)); g = g * g * (3 - 2 * g); s, l, r = L['sun'], L['L'], L['R']; y0 = s[1]; _line(img, [(s[0] - (s[0] - l[0]) * g, y0 + (l[1] - y0) * g), (s[0], y0), (s[0] + (r[0] - s[0]) * g, y0 + (r[1] - y0) * g)], al, 3, 22)
        if g > .95: a2 = al * _f(t, 26.8, 29.5); _txt(img, (s[0] + l[0]) / 2, y0 - 46, '22°', C['f_cap'], WHITE, a2); _txt(img, (s[0] + r[0]) / 2, y0 - 46, '22°', C['f_cap'], WHITE, a2)
    if 'pB' in L:
        al = _f(t, 23.1, 25.1)
        if al > 0: _line(img, [L['pB'], L['pK']], al * .8, 3, 18); _line(img, L['arc'], al, 3); x, y = L['pM']; _txt(img, min(1000, max(80, x)), min(1500, y), '22°', C['f_cap'], WHITE, al)
    a, b, s = QUESTION; al = _f(t, a, b, .35); al > 0 and B(img, s, C['hook_font'](types.SimpleNamespace(HOOK_SIZE=62)), 480, al, spacing=18)

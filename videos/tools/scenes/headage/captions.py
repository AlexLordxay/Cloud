# «Твоя голова старша за ноги» — титри (голос voice.mp3 + 0,1 с)
import json, os, math, types
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); LB = os.path.join(HERE, '..', '..', 'work', 'headage', 'lab')
DURATION = 57.2; HOOK_SIZE = 62; HOOK_Y = 335; FADE_IN = 0; CAP_FADE = .22
CAPTIONS = [(.05, 2.95, 'hook', 'Твоя голова старша\nза твої ноги'), (3.15, 5.95, 1590, 'Чим далі від Землі,\nтим швидше йде час —'), (6.3, 8.3, 1590, 'так працює гравітація'), (8.4, 11.0, 1590, 'Тож голова старіє\nтрохи швидше, ніж ноги:'), (11.2, 14.55, 1590, 'за все життя — на кілька\nдесятимільйонних секунди'),
    (15.0, 20.35, 1590, 'Це виміряли атомними годинниками,\nпіднявши один лише на 33 сантиметри'), (20.8, 24.7, 1590, 'А космонавт на МКС, навпаки,\nстаріє повільніше за тебе'), (25.05, 28.2, 1590, 'Станція мчить зі швидкістю\n8 кілометрів за секунду,'), (28.3, 34.2, 1590, 'і за пів року він стає молодшим\nза тебе на кілька тисячних секунди'),
    (34.85, 36.05, 1590, 'Здається дрібницею?'), (36.35, 41.85, 1590, 'Годинники супутників GPS щодня\nпоспішають на 38 мільйонних секунди'), (42.25, 46.55, 1590, 'Якби їх не підводили, навігатор\nщодня помилявся б на кілометри'), (47.1, 49.0, 1590, 'Ейнштейн у тебе в кишені')]
NAMES = []; SUBS = []; CUTS = []; QUESTION = (49.5, 52.95, 'Кого з друзів тепер\nназиватимеш «старим»?')
HD = [(6.5, 10.95, 'Вище — швидше', 'що далі від Землі, то швидше йде годинник'), (11.3, 14.6, '≈ 0,0000004 с', 'на стільки голова старша за ноги за 80 років'), (16.9, 20.4, '33 см', 'дослід NIST, США, 2010 рік'), (25.1, 28.2, '≈ 8 км/с', 'швидкість станції на орбіті'), (29.6, 34.3, '≈ 0,005 с', 'на стільки молодший космонавт за пів року'), (36.5, 41.8, '+38 мкс щодня', 'так поспішає годинник на висоті 20 200 км'), (42.9, 46.5, '≈ 11 км за добу', 'похибка без поправки Ейнштейна')]
NOTES = [(3.3, 14.5, '3D-візуалізація'), (15.2, 20.4, '3D-реконструкція, умовна'), (21.0, 34.4, '3D-візуалізація · Земля: NASA Blue Marble'), (35.0, 41.8, '3D-візуалізація · Земля: NASA Blue Marble'), (42.4, 49.0, '3D-візуалізація · карта умовна')]
CREDITS = []; LOGO_OFF = []; SUBSCRIBE_AT = 30.4; SUBSCRIBE_Y = 1330; BRIGHT = [(-1, 14.9, .8), (20.8, 34.7, .9), (34.8, 42.0, .6), (49.3, 58, .8)]
END_CARD = 53.1; END_TITLE = 'Твоя голова старша\nза твої ноги'; NEXT_TEASE = 'Надішли другові'
GOLD = (243, 185, 100); WHITE = (255, 255, 255)
def _f(t, a, b, d=.32): x = max(0.0, min(1.0, (t - a) / d, (b - t) / d)); return x * x * (3 - 2 * x)
def _lab(t): p = os.path.join(LB, f'{int(round(t * 30)):05d}.json'); return json.load(open(p)) if os.path.exists(p) else {}
def _txt(img, x, y, s, font, al, anchor='mm', fill=WHITE):
    if al <= 0: return
    for bl, col in ((12, (0, 0, 0, int(210 * al))), (3, (0, 0, 0, int(190 * al))), (0, fill + (int(255 * al),))): l = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((x, y + (2 if bl else 0)), s, font=font, fill=col, anchor=anchor); img.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
def _line(img, P, al, w=3):
    if al <= 0: return
    q = Image.new('RGBA', img.size, (0, 0, 0, 0)); ImageDraw.Draw(q).line([tuple(p) for p in P], fill=WHITE + (int(235 * al),), width=w); s = Image.new('RGBA', img.size, (0, 0, 0, 0)); s.putalpha(q.getchannel('A').filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .7))); img.alpha_composite(s); img.alpha_composite(q)
def DRAW(img, t, C):
    B = C['draw_block']; L = _lab(t); k = max([_f(t, a, b, .5) * g for a, b, g in BRIGHT] + [0])
    if k > 0: import numpy as np; y = np.arange(1920) / 1920.0; m = np.clip((y - .70) / .22, 0, 1) ** 1.2 * .42 + np.clip((.26 - y) / .26, 0, 1) * .22; img.alpha_composite(Image.merge('RGBA', [Image.new('L', img.size, v) for v in (8, 10, 18)] + [Image.fromarray(np.repeat((m * k * 255).astype(np.uint8)[:, None], img.size[0], 1))]))
    g = _f(t, 37.2, 42.0, 1.2)
    if g > 0: import numpy as np; y = np.arange(1920); m = np.clip((470 - y) / 130, 0, 1) * np.clip(y / 60, 0, 1) * .58; img.alpha_composite(Image.merge('RGBA', [Image.new('L', img.size, v) for v in (6, 8, 16)] + [Image.fromarray(np.repeat((m * g * 255).astype(np.uint8)[:, None], img.size[0], 1))]))
    for a, b, s in NOTES: al = _f(t, a, b, .4); B(img, s, C['f_small'], 1830, al * .92, fill=(222, 228, 238))
    for a, b, m, s in HD: al = _f(t, a, b); B(img, m, C['f_name'], 318, al, fill=GOLD); B(img, s, C['f_end3'], 402, al, fill=WHITE)
    if 'cl' in L and t < 14.8:
        al = _f(t, 6.9, 14.5); (x0, y0), (x1, y1) = L['cl']; _txt(img, x1 + 74, y1, 'швидше', C['f_cap'], al, 'lm'); _txt(img, min(x0 + 74, 808), y0, 'повільніше', C['f_cap'], al, 'lm')
    if 'io' in L:
        al = _f(t, 17.0, 20.4); (xa, ya), (xb, yb) = L['io']; x = xa + 150; _line(img, [(xa + 60, ya), (x + 22, ya)], al); _line(img, [(x - 22, yb), (xb - 120, yb)], al); _line(img, [(x, ya), (x, yb)], al); _txt(img, x - 18, (ya + yb) / 2 - 10, '33 см', C['f_cap'], al, 'rm')
    a, b, s = QUESTION; al = _f(t, a, b, .35); al > 0 and B(img, s, C['hook_font'](types.SimpleNamespace(HOOK_SIZE=56)), 400, al, spacing=18)

# Обкладинка: три Сонця над морозною долиною + назва -> videos/threesuns_cover.jpg.  cover.py [кут огляду]
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', '..'); sys.path.insert(0, T); sys.path.insert(0, HERE); import compose as C
from PIL import Image, ImageDraw, ImageFilter
import sceny as S; from nebo import E
import numpy as np
fov = float(sys.argv[1]) if len(sys.argv) > 1 else 97.0; a = S.post(S.valley(0.6, S.T.YS, 13.4, fov, hk=1.2, glint=1.25)[0], 0.6); y = np.arange(1920) / 1920.0; a = a * (1 - .62 * np.clip((y - .70) / .13, 0, 1) ** 1.3)[:, None, None]; im = Image.fromarray(E.to_u8(a)).convert('RGBA')
def text(s, y, f, col):
    for bl, c in ((22, (12, 22, 44, 200)), (6, (12, 22, 44, 190)), (0, col + (255,))): l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).multiline_text((540, y), s, font=f, fill=c, spacing=20, anchor='ma', align='center'); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
text('Три Сонця\nна небі', 210, C.font('Unbounded.ttf', 104, 700), (255, 255, 255)); text('Це не обман зору', 1590, C.font('Unbounded.ttf', 58, 600), C.SUN)
im.convert('RGB').save(os.path.join(T, '..', 'threesuns_cover.jpg'), quality=94)

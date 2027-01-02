# Обкладинка -> videos/headage_cover.jpg (написи — у середніх 3:4, щоб сітка профілю нічого не обрізала)
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', '..'); sys.path.insert(0, T); sys.path.insert(0, HERE); import compose as C, film as F, numpy as np
from PIL import Image, ImageDraw, ImageFilter
a = F.grade(F.plate(8.0, 1.16, 1.16, 0, 1, .56)[0], 8.0); y = np.arange(1920) / 1920.0; a = a * (1 - .34 * np.clip((.36 - y) / .14, 0, 1))[:, None, None] * (1 - .5 * np.clip((y - .70) / .10, 0, 1))[:, None, None]; im = Image.fromarray(F.E.to_u8(a)).convert('RGBA')
def text(s, y, f, col):
    for bl, c in ((20, (10, 12, 24, 210)), (6, (10, 12, 24, 190)), (0, col + (255,))): l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).multiline_text((540, y), s, font=f, fill=c, spacing=18, anchor='ma', align='center'); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
text('Твоя голова\nстарша за ноги', 330, C.font('Unbounded.ttf', 88, 700), (255, 255, 255)); text('І це виміряли', 1440, C.font('Unbounded.ttf', 54, 600), C.SUN); im.convert('RGB').save(os.path.join(T, '..', 'headage_cover.jpg'), quality=94)

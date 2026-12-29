# Обкладинка: гігантське Сонце за Говерлою + назва -> videos/lastsunset_cover.jpg
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', '..'); sys.path.insert(0, T); import compose as C
from PIL import Image, ImageDraw, ImageFilter
im = Image.open(os.path.join(T, 'work', 'lastsunset', 'frames', 'f_00024.jpg')).convert('RGBA')
def text(s, y, f, col):
    for bl, c in ((16, (0, 0, 0, 190)), (5, (0, 0, 0, 170)), (0, col + (255,))): l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).multiline_text((540, y), s, font=f, fill=c, spacing=20, anchor='ma', align='center'); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
text('Останній захід\nСонця 2026-го', 1300, C.font('Unbounded.ttf', 78, 700), (255, 255, 255)); text('О котрій у вашому місті?', 1530, C.font('Unbounded.ttf', 42, 600), C.SUN)
im.convert('RGB').save(os.path.join(T, '..', 'lastsunset_cover.jpg'), quality=94)

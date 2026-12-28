# Обкладинка: болід над Говерлою (кадр 1,07 с) + назва -> videos/quadrantids_cover.jpg
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', '..'); sys.path.insert(0, T); import compose as C
from PIL import Image, ImageDraw, ImageFilter
im = Image.open(os.path.join(T, 'work', 'quadrantids', 'frames', 'f_00032.jpg')).convert('RGBA')
def text(s, x, y, f, col):
    for bl, c in ((14, (0, 0, 0, 200)), (4, (0, 0, 0, 160)), (0, col + (255,))): l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).multiline_text((x, y), s, font=f, fill=c, spacing=20); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
text('Перший\nзорепад\n2027 року', 72, 640, C.font('Unbounded.ttf', 86, 700), (255, 255, 255)); text('4 січня\n5-та ранку', 76, 1000, C.font('Unbounded.ttf', 48, 600), C.SUN)
im.convert('RGB').save(os.path.join(T, '..', 'quadrantids_cover.jpg'), quality=94)

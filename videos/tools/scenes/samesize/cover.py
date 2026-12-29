# Обкладинка: діамантове кільце й корона + назва -> videos/samesize_cover.jpg
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', '..'); sys.path.insert(0, T); import compose as C
from PIL import Image, ImageDraw, ImageFilter
im = Image.open(os.path.join(T, 'work', 'samesize', 'frames', 'f_00013.jpg')).convert('RGBA')
def text(s, y, f, col):
    for bl, c in ((18, (0, 0, 0, 210)), (5, (0, 0, 0, 190)), (0, col + (255,))): l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).multiline_text((540, y), s, font=f, fill=c, spacing=20, anchor='ma', align='center'); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
text('Збіг, у який\nважко повірити', 1330, C.font('Unbounded.ttf', 76, 700), (255, 255, 255)); text('Чому Місяць точно\nзакриває Сонце', 1555, C.font('Unbounded.ttf', 42, 600), C.SUN)
im.convert('RGB').save(os.path.join(T, '..', 'samesize_cover.jpg'), quality=94)

# Обкладинка: перший кадр + назва -> videos/birthvideo_cover.jpg   (з videos/tools: python3 scenes/birthvideo/cover.py)
import sys, os; sys.path.insert(0, '.')
import compose as C
from PIL import Image, ImageDraw, ImageFilter
im = Image.open('work/birthvideo/frames/f_00000.jpg').convert('RGBA'); g = Image.new('L', (1, 1920)); g.putdata([int(max(0, min(1, (y - 1330) / 330)) * 165) for y in range(1920)]); sh = Image.new('RGBA', im.size, (6, 4, 3, 0)); sh.putalpha(g.resize(im.size)); im.alpha_composite(sh)
C.draw_logo(im, C.LOGO_SIZE if hasattr(C, 'LOGO_SIZE') else 46, 170, 1.0, 1.0)
def t(s, size, y, col, w=800):
    f = C.font('Unbounded.ttf', size, w)
    for bl in (16, 5, 0):
        l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).text((540, y + (3 if bl else 0)), s, font=f, fill=(0, 0, 0, 215) if bl else col, anchor='mm'); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
t('ТВІЙ ПОЛІТ', 104, 1530, (255, 255, 255, 255)); t('до народження', 82, 1645, (255, 201, 110, 255), 700)
im.convert('RGB').save('../birthvideo_cover.jpg', quality=93)

# «Бетельгейзе» — the cover: the clean hook frame (supernova over the clearing) + a title.  -> videos/betelgeuse_cover.jpg
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import frames as F
from common import save
src = os.path.join(F.WK, 'cover_src.jpg')
save(F.frame_at(0.6), src)
im = Image.open(src).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill):
    f = font(size); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=10)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; y = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, y + 4), text, font=f, fill=(0, 0, 0, 235), align='center', spacing=10)
    sh = sh.filter(ImageFilter.GaussianBlur(12)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, y), text, font=f, fill=fill, align='center', spacing=10)
block('БЕТЕЛЬГЕЙЗЕ', 96, 300, (255, 210, 120, 255))
block('ВИБУХНЕ', 120, 430, (255, 255, 255, 255))
block('і її буде видно вдень', 46, 1480, (235, 240, 250, 255))
im.convert('RGB').save(os.path.join(TOOLS, '..', 'betelgeuse_cover.jpg'), quality=92)
print('cover')

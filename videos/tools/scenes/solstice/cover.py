# «Найдовша ніч року» — the cover from a clean frame (no captions): the Sun rising over the limb, the night side with
# city lights below.  -> videos/solstice_cover.jpg
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
FRAME = int(os.environ.get('COVER_FRAME', 1600))
im = Image.open(os.path.join(TOOLS, 'work', 'solstice', 'frames', f'f_{FRAME:05d}.jpg')).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill):
    f = font(size); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 10, 30, 230), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)
block('21 ГРУДНЯ · 22:50', 60, 430, (255, 214, 130, 255))
block('НАЙДОВША\nНІЧ РОКУ', 118, 640, (255, 255, 255, 255))
block('відтепер день прибуває', 50, 1500, (235, 240, 250, 255))
im.convert('RGB').save(os.path.join(VID, 'solstice_cover.jpg'), quality=92)
print('cover', FRAME)

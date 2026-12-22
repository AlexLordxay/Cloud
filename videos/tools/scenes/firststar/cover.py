# «Перша зоря на Святвечір» — the cover from a clean frame: Capella shining right above the rising full Moon over the snowy
# field (no captions in the frame).  -> videos/firststar_cover.jpg
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
FRAME = int(os.environ.get('COVER_FRAME', 870))
im = Image.open(os.path.join(TOOLS, 'work', 'firststar', 'frames', f'f_{FRAME:05d}.jpg')).convert('RGBA')
def font(size, w=700, name='Unbounded.ttf'):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', name), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, f, cy, fill, spacing=14):
    d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=spacing)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 10, 40, 220), align='center', spacing=spacing)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=spacing)
block('24 ГРУДНЯ · СВЯТВЕЧІР', font(54), 730, (255, 214, 130, 255))
block('О КОТРІЙ\nПЕРША ЗОРЯ?', font(102), 900, (255, 255, 255, 255))
block('час для вашого міста', font(52, 600), 1500, (240, 244, 252, 255))
im.convert('RGB').save(os.path.join(VID, 'firststar_cover.jpg'), quality=92)
print('cover', FRAME)

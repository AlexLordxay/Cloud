# «Скільки ми пролетіли за 2026 рік» — the cover from a clean frame (no captions): the Earth in its golden thread
# -> videos/year2026_cover.jpg
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
import math, sys
sys.path.insert(0, HERE)
import render as R
# the last turn of the thread, but with the globe held still and Ukraine in the daylight, facing us
R.b_spin = lambda t: math.radians(float(os.environ.get('UA_AZ', 80)) - 92.0)
y, _ = R.frame(15.42)
im = Image.fromarray(R.to_u8(y)).convert('RGBA')
def font(size, w=700, file='Unbounded.ttf'):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', file), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill, w=700):
    f = font(size, w); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 6, 20, 235), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)
block('СКІЛЬКИ ВИ\nПРОЛЕТІЛИ', 104, 318, (255, 255, 255, 255))
block('за 2026 рік?', 66, 496, (255, 214, 130, 255), 600)
block('11 663 000 000 км', 72, 1660, (255, 214, 130, 255))
im.convert('RGB').save(os.path.join(VID, 'year2026_cover.jpg'), quality=92)
print('cover')

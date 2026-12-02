# «Гемініди» — the cover: the first frame (the fireball over the Carpathian lake, no captions) + the title.
#   python3 cover.py [frame]  ->  videos/geminids_cover.jpg   (needs work/geminids/frames from render.py)
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
im = Image.open(os.path.join(TOOLS, 'work', 'geminids', 'frames', f'f_{n:05d}.jpg')).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill, w=700):
    f = font(size, w); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 8, 25, 235), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)
block('НАЙКРАЩИЙ\nЗОРЕПАД РОКУ', 92, 300, (255, 255, 255, 255))
block('ніч на 14 грудня', 64, 470, (255, 214, 130, 255), 600)
im.convert('RGB').save(os.path.join(VID, 'geminids_cover.jpg'), quality=92)
print('cover')

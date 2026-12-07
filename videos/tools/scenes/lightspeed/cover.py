# «Швидкість світла» — the cover: the Sun from the site planetarium (a raw frame, no captions) + the title straight on the picture
# (no dark bands: Facebook took one for a frame).
#   python3 cover.py [frame]  ->  videos/lightspeed_cover.jpg   (needs work/lightspeed/frames from render.py)
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 150
im = Image.open(os.path.join(TOOLS, 'work', 'lightspeed', 'frames', f'f_{n:05d}.jpg')).convert('RGBA')
Z = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0          # zoom in: the corona fills the frame, no dark edges
if Z > 1:
    w, h = im.size; cw, ch = int(w / Z), int(h / Z)
    im = im.crop(((w - cw) // 2, (h - ch) // 2, (w - cw) // 2 + cw, (h - ch) // 2 + ch)).resize((w, h), Image.LANCZOS)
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
block('ШВИДКІСТЬ\nСВІТЛА', 104, 300, (255, 255, 255, 255))
block('ви бачите Сонце\nтаким, яким воно було\n8 хв 20 с тому', 54, 1560, (255, 214, 130, 255), 600)
im.convert('RGB').save(os.path.join(VID, 'lightspeed_cover.jpg'), quality=92)
print('cover')

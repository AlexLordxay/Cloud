# «Колядка про створення світу» — the cover: a frame of the video itself (comp/frames, before the captions), the title in
# the usual cover style (Unbounded, as supermoon/cover.py), kept inside the middle 1080×1350 that the Instagram grid shows.
#   python3 scenes/koliadka/cover.py [t]   ->  videos/koliadka_cover.jpg
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
T = float(sys.argv[1]) if len(sys.argv) > 1 else 31.0
FR = os.path.join(TOOLS, 'work', 'koliadka', 'comp', 'frames', f'f_{int(round(T * 30)):05d}.jpg')
ST = os.path.join(TOOLS, 'work', 'koliadka', 'comp', 'stills', f'c_{T:05.1f}.jpg')
if os.environ.get('STILL') == '1': FR = ST
im = Image.open(FR).convert('RGB')
im = ImageEnhance.Brightness(im).enhance(1.06).convert('RGBA')
W, H = im.size
# a soft darkening at the top for the title
g = np.zeros((H, W), np.float32); yy = np.arange(H)[:, None] / H
g[:] = np.clip(1 - (yy - .14) / .26, 0, 1) ** 1.6 * .55
sh = Image.fromarray((g * 255).astype(np.uint8)); dark = Image.new('RGBA', im.size, (2, 6, 16, 255)); dark.putalpha(sh)
im.alpha_composite(dark)

def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill, w=700, f=None):
    f = f or font(size, w); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (W - (box[2] - box[0])) / 2 - box[0]
    yy = cy - (box[3] - box[1]) / 2 - box[1]
    s = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(s).multiline_text((x, yy + 4), text, font=f, fill=(0, 8, 25, 235), align='center', spacing=14)
    s = s.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(s); im.alpha_composite(s)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)

block('КОЛЯДКА', 118, 380, (255, 214, 130, 255), 800)
block('ПРО СТВОРЕННЯ\nСВІТУ', 70, 545, (255, 255, 255, 255))
block('Христос рождається!', 50, 1560, (240, 236, 226, 255),
      f=ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'CormorantItalic.ttf'), 64))
out = os.path.join(VID, 'koliadka_cover.jpg')
im.convert('RGB').save(out, quality=93)
print(out)

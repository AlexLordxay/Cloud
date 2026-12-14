# «Парадокс Фермі», ч. 2 «Великий фільтр» — the cover: Mars drawn afresh by the video's own engine (render.py), set low in
# the frame so the title has the sky above it; Jezero (where Perseverance looks for traces of life) marked as in the video.
# Title in the series style (part 1: fermi/cover.py). Text sits inside the middle 1080×1350 that the Instagram grid shows.
#   python3 scenes/fermi2/cover.py  ->  videos/fermi2_cover.jpg
import importlib.util, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location('fermi2_render', os.path.join(HERE, 'render.py'))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)

# Mars low and large, lit from the left as in the opening shot, Jezero turned towards us.
CX, CY, RAD, LL = 560, 1590, 980, (6, 70)
img = R.sky_bg(R.S3.vec(150, 10), 70, glow=0.26)
R.body(img, CX, CY, RAD, 'mars', LL[0], LL[1], (-0.84, 0.40, 0.36), gain=1.55, limb=(0.95, 0.62, 0.42))
jx, jy, jz = R.surf_xy(*R.JEZERO, CX, CY, RAD, *LL)
R.NW.glow(img, jx, jy, 4.5, (0.85, 1.0, 0.85), 2.0)
disp = np.clip(R.post(img), 0, 1)
im = Image.fromarray((disp * 255 + 0.5).astype(np.uint8)).convert('RGBA')
W, H = im.size

def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill, w=700, cx=None, anchor_left=False):
    f = font(size, w); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (W - (box[2] - box[0])) / 2 - box[0] if cx is None else cx
    yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 8, 25, 235), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)

block('ЖИТТЯ НА МАРСІ —', 70, 330, (255, 255, 255, 255))
block('ПОГАНА\nНОВИНА?', 118, 520, (255, 214, 130, 255), 800)
# the crater, small, as labelled in the video
lf = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Commissioner.ttf'), 34)
sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((jx + 30, jy), 'кратер Єзеро', font=lf, fill=(0, 0, 0, 220), anchor='lm')
im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
ImageDraw.Draw(im).text((jx + 30, jy), 'кратер Єзеро', font=lf, fill=(170, 240, 190, 255), anchor='lm')
block('парадокс Фермі · частина 2', 44, 1580, (225, 230, 240, 255), 600)
out = os.path.join(VID, 'fermi2_cover.jpg')
im.convert('RGB').save(out, quality=93)
print(out, 'jezero at', round(jx), round(jy), round(jz, 2))

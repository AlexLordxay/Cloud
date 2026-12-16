# «Парадокс Фермі», ч. 3 «Рідкісна Земля» — the cover: the Earth drawn afresh by the video's own engine (render.py: the
# «Магнітні бурі» Earth, the real ESO sky), large and low so the title has the sky above it; the Moon beside it (the
# video's «великий Місяць»). Title in the series style (fermi/cover.py, fermi2/cover.py); text inside the middle 1080×1350.
#   python3 scenes/fermi3/cover.py  ->  videos/fermi3_cover.jpg
import importlib.util, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location('fermi3_render', os.path.join(HERE, 'render.py'))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
ll, nrm, Z = R.ll, R.nrm, R.Z

# the camera: over the Atlantic, Africa and Europe in view; looking a little above the Earth so it sits low in the frame
D, FOV = 2.9, 52
p = ll(18, 2) * D
f0 = nrm(-p); rgt = nrm(np.cross(f0, Z)); upv = np.cross(rgt, f0)
g = upv * 0.80                                   # look-at point above the centre -> the Earth drops down the picture
sun = nrm(-rgt * 0.80 + f0 * -0.35 + upv * 0.25)  # light from the upper left, a little from the front
bg = R.sky_bg(R.S3.vec(250, -20), FOV, glow=0.26)
img, cam, _ = R.earth(0.0, p, g, Z, FOV, sun, bg=bg)
# the Moon: small, upper right, lit from the same side
R.body(img, 905, 735, 46, 'moon', 0, 0, (-0.85, 0.25, 0.45), gain=1.7)
disp = np.clip(R.post(img), 0, 1)
im = Image.fromarray((disp * 255 + 0.5).astype(np.uint8)).convert('RGBA')
W, H = im.size

def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill, w=700):
    f = font(size, w); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (W - (box[2] - box[0])) / 2 - box[0]
    yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 8, 25, 235), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)

block('6 000 ПЛАНЕТ —', 70, 330, (255, 255, 255, 255))
block('І ЖОДНОЇ\nЗЕМЛІ?', 118, 520, (255, 214, 130, 255), 800)
block('парадокс Фермі · частина 3', 44, 1580, (225, 230, 240, 255), 600)
out = os.path.join(VID, 'fermi3_cover.jpg')
im.convert('RGB').save(out, quality=93)
print(out)

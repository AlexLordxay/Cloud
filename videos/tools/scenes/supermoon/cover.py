# «Суперповня 24 грудня» — the cover: one big full Moon drawn afresh by the video's own engine (moon.py: NASA LRO maps,
# LOLA relief), set low so the title has the dark sky above it. No village/church (author, 12.12). Title in the usual
# cover style (fermi2/cover.py); text inside the middle 1080×1350 that the Instagram grid shows.
#   python3 scenes/supermoon/cover.py  ->  videos/supermoon_cover.jpg
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
import render as RD

CX, CY, RAD = 540, 1170, 400
img = RD.stars()
RD.halo(img, CX, CY, RAD, 1.3)
# the disc at twice the size, then halved: no dark specks of the relief at the limb
import cv2, moon as MO
m2, a2 = MO.render(2 * RD.W, 2 * RD.H, 2 * CX, 2 * CY, 2 * RAD, phase=2.0, relief=1.0, gain=2.0)
m = cv2.resize(m2, (RD.W, RD.H), interpolation=cv2.INTER_AREA); a = cv2.resize(a2, (RD.W, RD.H), interpolation=cv2.INTER_AREA)
img = img * (1 - a[..., None]) + m
disp = RD.tone(img, 1.0)
im = Image.fromarray((np.clip(disp, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')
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

block('24 ГРУДНЯ —', 70, 330, (255, 255, 255, 255))
block('СУПЕРПОВНЯ', 112, 470, (255, 214, 130, 255), 800)
block('найближча повня року', 48, 600, (225, 230, 240, 255), 600)
out = os.path.join(VID, 'supermoon_cover.jpg')
im.convert('RGB').save(out, quality=93)
print(out)

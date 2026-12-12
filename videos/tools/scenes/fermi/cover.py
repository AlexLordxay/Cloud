# «Парадокс Фермі», ч. 1 — the cover: the video's first frame (the night Earth and our radio signals spreading out),
# the burnt-in logo and credit inpainted away, a title in the style of the other covers (geminids, titan).
#   python3 cover.py  ->  videos/fermi_cover.jpg   (assets/cover_bg_frame.png = frame at 5.07 s of videos/fermi.mp4, between captions)
import os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
bg = cv2.imread(os.path.join(HERE, 'assets', 'cover_bg_frame.png'))
g = cv2.cvtColor(bg, cv2.COLOR_BGR2GRAY)
mask = np.zeros(g.shape, np.uint8)
for y0, y1, x0, x1 in ((125, 220, 300, 780), (1795, 1870, 40, 1040)):
    band = g[y0:y1, x0:x1]
    m = (band > np.median(band) + 22).astype(np.uint8) * 255
    mask[y0:y1, x0:x1] = cv2.dilate(m, np.ones((9, 9), np.uint8))
bg = cv2.inpaint(bg, mask, 11, cv2.INPAINT_TELEA)
im = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert('RGBA')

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
block('ЧОМУ\nІНОПЛАНЕТЯНИ', 92, 290, (255, 255, 255, 255))
block('МОВЧАТЬ?', 110, 470, (255, 214, 130, 255), 800)
block('парадокс Фермі · частина 1', 44, 1500, (225, 230, 240, 255), 600)
im.convert('RGB').save(os.path.join(VID, 'fermi_cover.jpg'), quality=93)
print('cover')

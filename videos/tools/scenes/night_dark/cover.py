# «Чому вночі небо чорне» — the cover: the frame where the sky burns like the Sun (Olbers' «what if»), zoomed a little
# (no dark edges), the title on top.   python3 cover.py [frame] [zoom]  ->  videos/night_dark_cover.jpg
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 1025
z = float(sys.argv[2]) if len(sys.argv) > 2 else 1.1
im = Image.open(os.path.join(TOOLS, 'work', 'night_dark', 'frames', f'f_{n:05d}.jpg')).convert('RGB')
w, h = im.size; cw, ch = int(w / z), int(h / z)
# the ground a little darker and warmer, so the burning sky stands out (the plate's sky mask)
import numpy as np
sys.path.insert(0, os.path.join(TOOLS, 'scenes', 'geminids')); import sky as SK
m = SK.plate('lake')['mask'][..., None]
a = np.asarray(im, np.float32) / 255
g = a * np.array([1.0, 0.82, 0.66], np.float32) * 0.8
a = a * m + g * (1 - m)
im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
im = im.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, ch)).resize((w, h), Image.LANCZOS).convert('RGBA')
def font(size, wt=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([wt])
    except Exception: pass
    return f
def block(text, size, cy, fill, wt=700):
    f = font(size, wt); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 5), text, font=f, fill=(40, 10, 0, 240), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(16)); im.alpha_composite(sh); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)
block('ЧОМУ ВНОЧІ\nНЕБО ЧОРНЕ?', 104, 330, (255, 255, 255, 255))
block('якщо зір — мільярди', 60, 530, (255, 244, 225, 255), 600)
im.convert('RGB').save(os.path.join(VID, 'night_dark_cover.jpg'), quality=92)
print('cover')

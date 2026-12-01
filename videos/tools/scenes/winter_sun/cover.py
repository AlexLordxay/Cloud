# «Чому взимку холодно» — the cover from the finished video: snowy Kyiv + the low 16° Sun.
# Bottom half from a clean frame (19.6 s, no caption yet), top half (Sun, 16°, Київ) from 20.8 s.  -> videos/winter_sun_cover.jpg
import os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
MP4 = os.path.join(VID, 'winter_sun.mp4')
def grab(t):
    p = os.path.join(tempfile.gettempdir(), f'ws_cover_{t}.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', MP4, '-frames:v', '1', p], check=True)
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
clean, sun = grab(19.6), grab(20.8)
H = clean.shape[0]; y = np.arange(H)[:, None, None]
m = np.clip((1290 - y) / 60.0, 0, 1)                     # 1 = top (sun frame), 0 = bottom (clean frame), feathered seam
im = Image.fromarray((sun * m + clean * (1 - m)).astype(np.uint8)).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill):
    f = font(size); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 10, 30, 230), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)
block('УЗИМКУ ЗЕМЛЯ\nБЛИЖЧЕ ДО СОНЦЯ', 68, 400, (255, 214, 130, 255))
block('то чому\nхолодно?', 112, 630, (255, 255, 255, 255))
im.convert('RGB').save(os.path.join(VID, 'winter_sun_cover.jpg'), quality=92)
print('cover')

# «Колядка про створення світу» — the cover from the opening shot (author, 24.12: «з першим кадром, а не деревом»): the snowy
# Chornohora under the Milky Way, a moment without lyrics (9.8 s of videos/koliadka.mp4).  -> videos/koliadka_cover.jpg
import os, subprocess
import numpy as np, cv2, imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
W, H = 1080, 1920
# a few neighbouring frames averaged: the camera stands still here, so the video noise goes and the stars stay
raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-loglevel', 'error', '-ss', '9.73', '-i', os.path.join(VID, 'koliadka.mp4'), '-frames:v', '4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32); print('motion', np.abs(v[0] - v[-1]).mean())
a = v[1] / 255.0
yy = (np.arange(H) / H)[:, None, None]
b = a ** 0.80 * 1.22                                                    # the night brighter, for a small thumbnail
l = b.mean(2, keepdims=True); b = l + (b - l) * 1.18
b = b * (1 - 0.30 * np.exp(-((yy - 0.30) / 0.13) ** 2))                 # calmer behind the title
blur = cv2.GaussianBlur(b.astype(np.float32), (0, 0), 1.6); b = np.clip(b + (b - blur) * 0.5, 0, 1)
im = Image.fromarray((b * 255).astype(np.uint8)).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, f, cy, fill):
    d = ImageDraw.Draw(im); box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (W - (box[2] - box[0])) / 2 - box[0]; y = cy - (box[3] - box[1]) / 2 - box[1]
    s = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(s).multiline_text((x, y + 4), text, font=f, fill=(0, 6, 22, 235), align='center', spacing=14)
    s = s.filter(ImageFilter.GaussianBlur(15)); im.alpha_composite(s); im.alpha_composite(s)
    ImageDraw.Draw(im).multiline_text((x, y), text, font=f, fill=fill, align='center', spacing=14)
block('КОЛЯДКА', font(134, 800), 500, (255, 214, 130, 255))
block('ПРО СТВОРЕННЯ\nСВІТУ', font(76), 690, (255, 255, 255, 255))
block('Христос рождається!', ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'CormorantItalic.ttf'), 92), 1500, (255, 248, 232, 255))
im.convert('RGB').save(os.path.join(VID, 'koliadka_cover.jpg'), quality=94); print('cover')

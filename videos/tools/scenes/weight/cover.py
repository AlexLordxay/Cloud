# «Скільки ти важиш на інших планетах?» — the cover: a frame of the finished video (2.0 s: the astronaut on the Moon,
# the Earth behind, «МІСЯЦЬ 11,6 кг» already on it) + the title straight on the picture (no dark bands).
#   python3 cover.py [frame.png]  ->  videos/weight_cover.jpg   (default: takes the frame from videos/weight.mp4)
import os, sys, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/weight_cover_src.png'
if len(sys.argv) < 2:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '2.0', '-i', os.path.join(VID, 'weight.mp4'), '-frames:v', '1', src], check=True)
im = Image.open(src).convert('RGBA')
# the video's small credit line near the bottom: covered with the regolith from just below it (no band)
patch = im.crop((0, 1632, im.width, 1697))
im.paste(patch, (0, 1562))                       # regolith from just below, over the credit line
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, size, cy, fill, w=700):
    f = font(size, w); d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 5), text, font=f, fill=(0, 0, 0, 245), align='center', spacing=14)
    sh = sh.filter(ImageFilter.GaussianBlur(16)); im.alpha_composite(sh); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=14)
block('СКІЛЬКИ\nТИ ВАЖИШ\nНА ІНШИХ\nПЛАНЕТАХ?', 78, 1470, (255, 255, 255, 255))
block('Місяць · Марс · Юпітер · Сонце', 40, 1760, (255, 214, 130, 255), 600)
im.convert('RGB').save(os.path.join(VID, 'weight_cover.jpg'), quality=92)
print('cover')

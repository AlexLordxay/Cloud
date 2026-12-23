# «Перша зоря Святвечора» — the cover from the finished video: the snowy village at dusk, the full Moon rising by the church
# (16.2 s, no caption on screen), the title in the empty sky.  -> videos/christmas_cover.jpg
import os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
T = os.environ.get('COVER_T', '16.2')
p = os.path.join(tempfile.gettempdir(), f'xmas_cover_{T}.png')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', T, '-i', os.path.join(VID, 'christmas.mp4'), '-frames:v', '1', p], check=True)
im = Image.open(p).convert('RGBA')
def font(size, w=700):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'Unbounded.ttf'), size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def block(text, f, cy, fill, spacing=14):
    d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=spacing)
    x = (im.width - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 10, 40, 225), align='center', spacing=spacing)
    sh = sh.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=spacing)
block('24 ГРУДНЯ', font(56), 400, (255, 214, 130, 255))
block('ПЕРША ЗОРЯ\nСВЯТВЕЧОРА', font(100), 570, (255, 255, 255, 255))
block('яка вона цього року?', font(50, 600), 760, (240, 236, 250, 255))
im.convert('RGB').save(os.path.join(VID, 'christmas_cover.jpg'), quality=92)
print('cover', T)

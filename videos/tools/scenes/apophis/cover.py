# «Апофіс» — the cover: a frame of the finished video (6.2 s: the Earth, the asteroid next to the Eiffel Tower to scale),
# cropped below its caption (no dark band: Facebook took one for a frame), a title straight on the picture.
#   python3 cover.py [frame.png]  ->  videos/apophis_cover.jpg   (default: takes the frame from videos/apophis.mp4)
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
src = sys.argv[1] if len(sys.argv) > 1 else '/tmp/apophis_cover_src.png'
if len(sys.argv) < 2:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '6.2', '-i', os.path.join(VID, 'apophis.mp4'), '-frames:v', '1', src], check=True)
im = Image.open(src).convert('RGBA')
W, H = im.size
# no dark band (Facebook took it for a frame): crop below the video's own caption and fill the whole picture
x0 = 200; im = im.crop((x0, 560, x0 + 613, 1650)).resize((W, H), Image.LANCZOS)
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
block('АПОФІС', 120, 330, (255, 255, 255, 255))
block('ближче\nза супутники', 70, 520, (255, 196, 110, 255), 600)
im.convert('RGB').save(os.path.join(VID, 'apophis_cover.jpg'), quality=92)
print('cover')

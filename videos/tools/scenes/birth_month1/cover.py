# «Твій місяць народження» — vertical covers (1080x1920) for both parts: the title, the part, six month tiles from the
# video's own pictures (2 x 3, rounded, the month's name on each), a question at the bottom.
#   python3 scenes/birth_month1/cover.py  -> videos/birth_month1_cover.jpg, videos/birth_month2_cover.jpg
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
VIDEOS = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from compose import font, draw_logo

W, H = 1080, 1920
SUN = (243, 185, 100)

def frame_at(video, t):
    import subprocess, tempfile
    p = os.path.join(tempfile.gettempdir(), f'bmc_{os.path.basename(video)}_{t}.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', video, '-frames:v', '1', p], check=True)
    return Image.open(p).convert('RGB')

def fit(im, w, h, cx=0.5, cy=0.5, zoom=1.0):
    iw, ih = im.size
    s = max(w / iw, h / ih) * zoom
    nw, nh = int(iw * s + 0.5), int(ih * s + 0.5)
    im = im.resize((nw, nh), Image.LANCZOS)
    x0 = int((nw - w) * cx); y0 = int((nh - h) * cy)
    return im.crop((x0, y0, x0 + w, y0 + h))

def cover(tiles, part, months_txt, out):
    bg = Image.new('RGB', (W, H), (6, 8, 16))
    # a soft star field
    rng = np.random.default_rng(4); d = ImageDraw.Draw(bg)
    for _ in range(500):
        x, y = rng.uniform(0, W), rng.uniform(0, H); b = int(60 + 150 * rng.random() ** 4)
        d.point((x, y), fill=(b, b, min(255, b + 20)))
    img = bg.convert('RGBA')
    tw, th, gap, x0, y0 = 470, 330, 24, (W - 2 * 470 - 24) // 2, 600
    f_m = font('Commissioner.ttf', 40, 700)
    for k, (src, name, cx, cy, zoom) in enumerate(tiles):
        col, row = k % 2, k // 2
        x, y = x0 + col * (tw + gap), y0 + row * (th + gap)
        t = fit(src, tw, th, cx, cy, zoom).convert('RGBA')
        # a darkening at the tile's bottom for its name
        grad = Image.new('L', (tw, th), 0); gd = ImageDraw.Draw(grad)
        for i in range(120): gd.line((0, th - i, tw, th - i), fill=int(170 * (1 - i / 120) ** 1.5))
        t = Image.alpha_composite(t, Image.merge('RGBA', (Image.new('L', (tw, th), 0),) * 3 + (grad,)))
        mask = Image.new('L', (tw, th), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, th - 1), 26, fill=255)
        # a faint golden glow round each tile
        glow = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle((x - 3, y - 3, x + tw + 3, y + th + 3), 28, outline=SUN + (140,), width=3)
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4)))
        img.paste(t, (x, y), mask)
        ImageDraw.Draw(img).text((x + 24, y + th - 26), name, font=f_m, fill=(255, 255, 255), anchor='ls')
    dr = ImageDraw.Draw(img)
    # the title (with a soft shadow), the part, the question
    def text(xy, s, f, fill, anchor='mm', spacing=10, shadow=12):
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).multiline_text((xy[0], xy[1] + 4), s, font=f, fill=(0, 0, 0, 230), anchor=anchor, align='center', spacing=spacing)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow)))
        ImageDraw.Draw(img).multiline_text(xy, s, font=f, fill=fill, anchor=anchor, align='center', spacing=spacing)
    text((540, 330), 'ЗНАЙДИ СВІЙ\nМІСЯЦЬ\nНАРОДЖЕННЯ', font('Unbounded.ttf', 92, 700), (255, 255, 255), spacing=8)
    text((540, 540), f'частина {part} · {months_txt}', font('Commissioner.ttf', 48, 700), SUN)
    text((540, 1745), 'А який твій?', font('Unbounded.ttf', 64, 600), (255, 255, 255))
    draw_logo(img, 64, 120, 1.0, 0.0)
    img.convert('RGB').save(out, quality=93)
    print(out)

if __name__ == '__main__':
    A1 = os.path.join(HERE, 'assets'); A2 = os.path.join(TOOLS, 'scenes', 'birth_month2', 'assets')
    I = lambda p: Image.open(p).convert('RGB')
    cover([(I(os.path.join(A1, 'jan_sun_sdo.jpg')), 'Січень', 0.5, 0.5, 1.0),
           (I(os.path.join(A1, 'feb_zodiacal_paranal.jpg')), 'Лютий', 0.5, 0.5, 1.0),
           (I(os.path.join(A1, 'mar_aurora_iss1.jpg')), 'Березень', 0.5, 0.5, 1.0),
           (I(os.path.join(A1, 'apr_lyrid_iss.jpg')), 'Квітень', 0.5, 0.5, 1.0),
           (I(os.path.join(A1, 'may_halley_1986.jpg')), 'Травень', 0.5, 0.5, 1.0),
           (I(os.path.join(A1, 'jun_nlc_iss.jpg')), 'Червень', 0.5, 0.5, 1.0)],
          1, 'січень — червень', os.path.join(VIDEOS, 'birth_month1_cover.jpg'))
    fr = os.path.join(TOOLS, 'work', 'birth_month2', 'frames', 'f_01590.jpg')
    nov = Image.open(fr).convert('RGB') if os.path.exists(fr) else frame_at(os.path.join(VIDEOS, 'birth_month2.mp4'), 53.0)
    cover([(I(os.path.join(A2, 'jul_milkyway_eso.jpg')), 'Липень', 0.5, 0.5, 2.0),
           (I(os.path.join(A2, 'aug_perseids1.jpg')), 'Серпень', 0.5, 0.5, 1.0),
           (I(os.path.join(A2, 'sep_harvest_moon_iss.jpg')), 'Вересень', 0.5, 0.5, 2.2),
           (I(os.path.join(A2, 'oct_orionids.jpg')), 'Жовтень', 0.5, 0.5, 1.0),
           (nov, 'Листопад', 0.5, 0.55, 1.0),
           (I(os.path.join(A2, 'dec_geminid_fireball.jpg')), 'Грудень', 0.5, 0.5, 1.0)],
          2, 'липень — грудень', os.path.join(VIDEOS, 'birth_month2_cover.jpg'))

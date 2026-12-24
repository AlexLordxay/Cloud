# Сторіз на 24.12.2026: «Сьогодні — перша зоря»: справжнє вечірнє небо (Капелла над повним Місяцем, 16:20 → 16:34 за Києвом,
# scenes/firststar/render.py) і час для 26 міст (центр Сонця на −5°, scenes/firststar/posts.md).
#   python3 firststar_today.py          -> firststar_today.png
#   python3 firststar_today.py video    -> firststar_today.mp4 (15 с, наша музика)
import math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', 'tools'); FS = os.path.join(TOOLS, 'scenes', 'firststar')
MODE = sys.argv[1] if len(sys.argv) > 1 else 'png'; sys.argv = ['x']; sys.path.insert(0, FS)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from multiprocessing import Pool
W, H, FPS, DUR = 1080, 1920, 30, 15.0
GOLD = (255, 214, 130); WHITE = (255, 255, 255); SOFT = (226, 232, 246)
def font(size, w, name='Unbounded.ttf'):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', name), size)
    try: f.set_variation_by_axes([w if a['name'] in (b'Weight', 'Weight') else a['default'] for a in f.get_variation_axes()])
    except Exception: pass
    return f
COM = 'Commissioner.ttf'
def times():
    t = re.search(r'Таблиця.*?\n.*?\n(.*?)\n', open(os.path.join(FS, 'posts.md')).read(), re.S).group(1)
    return [(a.strip(), b) for a, b in re.findall(r'([^·]+?) (\d\d:\d\d)', t)]

Y0, ROW, PX0, PX1 = 640, 55, 56, 1024
def panel_mask():
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((PX0, Y0 - 30, PX1, Y0 + 13 * ROW + 22), radius=44, fill=255); return m
def overlay():
    """the static text"""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    def c(y, s, f, col): d.text((W / 2, y), s, font=f, fill=col + (255,), anchor='mm')
    c(262, 'СЬОГОДНІ · СВЯТВЕЧІР', font(46, 600), GOLD); c(352, 'ПЕРША ЗОРЯ', font(100, 700), WHITE)
    T = times(); T.sort(key=lambda q: q[1]); fc, ft = font(38, 500, COM), font(40, 700, COM); fs = font(33, 500, COM)
    for i, (n, t) in enumerate(T):
        col, r = divmod(i, 13); x0, x1 = ((96, 506) if col == 0 else (574, 984)); y = Y0 + r * ROW + ROW / 2 - 4
        d.text((x0, y), n, font=fs if len(n) > 14 else fc, fill=SOFT + (255,), anchor='lm'); d.text((x1, y), t, font=ft, fill=GOLD + (255,), anchor='rm')
        if r < 12: d.line((x0, y + ROW / 2, x1, y + ROW / 2), fill=(255, 255, 255, 26), width=1)
    d.line((540, Y0 - 4, 540, Y0 + 13 * ROW - 4), fill=(255, 255, 255, 46), width=2)
    c(1660, 'Дивіться на північний схід:', font(42, 600, COM), WHITE); c(1714, 'Капелла — просто над повним Місяцем', font(42, 600, COM), WHITE)
    c(1776, 'час київський · за ясного неба', font(30, 500, COM), SOFT)
    sh = Image.new('RGBA', (W, H), (4, 10, 34, 0)); sh.putalpha(lay.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 1.5))))
    # inside the panel the text needs no shadow
    a = np.asarray(sh.getchannel('A')).copy(); a[np.asarray(panel_mask()) > 0] //= 3; sh.putalpha(Image.fromarray(a))
    sh.alpha_composite(lay); return sh

_C = {}
def frame(t):
    import render as R
    if not _C: _C['ov'] = overlay(); _C['m'] = panel_mask()
    m = 16 * 60 + 20 + 14 * (t / DUR); im, lab = R.sky_view(t, m, 51.0, 17.4, 50.0)
    p = lab.get('capella'); k = R.sm(0.35 + t / 1.6); tw = 1 + 0.10 * math.sin(t * 5.1) + 0.07 * math.sin(t * 8.7 + 1)
    im = R.star_glow(im, p, 1.15 * k * tw)
    im = Image.fromarray(R.to_u8(im)).convert('RGBA')
    # glass under the table
    g = im.filter(ImageFilter.GaussianBlur(26)); dark = Image.new('RGBA', im.size, (8, 14, 44, 255)); g = Image.blend(g, dark, 0.62); im.paste(g, (0, 0), _C['m'])
    im = im.convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
    d.rounded_rectangle((PX0, Y0 - 30, PX1, Y0 + 13 * ROW + 22), radius=44, outline=(255, 255, 255, 54), width=2)
    if p: d.text((p[0] + 44, p[1] + 2), 'Капелла', font=font(36, 600, COM), fill=(255, 255, 255, int(235 * k)), anchor='lm')
    im.paste(_C['ov'], (0, 0), _C['ov']); return im
def job(i):
    p = os.path.join(_out(), f'f_{i:05d}.jpg'); frame(i / FPS).save(p, quality=94); return i
def _out(): return os.path.join(TOOLS, 'work', 'story_firststar')

if __name__ == '__main__':
    if MODE == 'png': frame(12.0).save(os.path.join(HERE, 'firststar_today.png')); print('png')
    else:
        os.makedirs(_out(), exist_ok=True); n = int(DUR * FPS)
        with Pool(4) as pool:
            for q, i in enumerate(pool.imap_unordered(job, range(n))):
                if q % 90 == 0: print(q, '/', n, flush=True)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', os.path.join(_out(), 'f_%05d.jpg'), '-i', os.path.join(HERE, '..', 'christmas_music_draft.mp3'),
                        '-filter_complex', f'[1:a]atrim=59.97:{59.97 + DUR},asetpts=PTS-STARTPTS,treble=g=8:f=3500,loudnorm=I=-14:TP=-1.5,afade=t=in:d=0.12,afade=t=out:st={DUR - 2.2}:d=2.2[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart', '-t', str(DUR), os.path.join(HERE, 'firststar_today.mp4')], check=True)
        print('mp4')

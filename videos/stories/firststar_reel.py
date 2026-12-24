# Reels на 24.12.2026 (15 с, з музикою): «Сьогодні — перша зоря». Те саме, що firststar_today.py, але все важливе — поза кнопками
# справа (x < 950) і підписом знизу (y < 1590).   python3 firststar_reel.py [still]  -> firststar_reel.mp4
import math, os, subprocess, sys
MODE = sys.argv[1] if len(sys.argv) > 1 else 'video'; sys.argv = ['x']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import firststar_today as S
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
W, H, FPS, DUR = 1080, 1920, 30, 17.0
Y0, ROW = 548, 52; BOX = (40, Y0 - 28, 952, Y0 + 13 * ROW + 62); CX = (BOX[0] + BOX[2]) // 2
OUT = os.path.join(S.TOOLS, 'work', 'reel_firststar')
def mask():
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(BOX, radius=42, fill=255); return m
def overlay():
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); f, C = S.font, S.COM
    def c(x, y, s, fnt, col): d.text((x, y), s, font=fnt, fill=col + (255,), anchor='mm')
    c(540, 236, 'СЬОГОДНІ · СВЯТВЕЧІР', f(44, 600), S.GOLD); c(540, 322, 'ПЕРША ЗОРЯ', f(98, 700), S.WHITE)
    T = sorted(S.times(), key=lambda q: q[1]); fc, ft, fs = f(36, 500, C), f(38, 700, C), f(31, 500, C)
    for i, (n, t) in enumerate(T):
        k, r = divmod(i, 13); x0, x1 = ((76, 466), (526, 916))[k]; y = Y0 + r * ROW + ROW / 2 - 4
        d.text((x0, y), n, font=fs if len(n) > 14 else fc, fill=S.SOFT + (255,), anchor='lm'); d.text((x1, y), t, font=ft, fill=S.GOLD + (255,), anchor='rm')
        d.line((x0, y + ROW / 2, x1, y + ROW / 2), fill=(255, 255, 255, 26), width=1)
    d.line((CX, Y0, CX, Y0 + 13 * ROW - 8), fill=(255, 255, 255, 46), width=2)
    c(CX, Y0 + 13 * ROW + 26, 'час київський · за ясного неба', f(28, 500, C), S.SOFT)
    c(CX, 1500, 'Шукайте на північному сході:', f(40, 600, C), S.WHITE); c(CX, 1552, 'Капелла — просто над повним Місяцем', f(40, 600, C), S.WHITE)
    a = lay.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 1.5))); a.paste(a.point(lambda v: v // 3), (0, 0), mask())
    sh = Image.new('RGBA', (W, H), (4, 10, 34, 0)); sh.putalpha(a); sh.alpha_composite(lay); return sh
_C = {}
def frame(t):
    import render as R
    if not _C: _C['ov'], _C['m'] = overlay(), mask()
    im, lab = R.sky_view(t, 16 * 60 + 24 + 10 * t / DUR, 51.0, 14.3, 53.5); p = lab.get('capella')
    k = R.sm(0.35 + t / 1.6); im = R.star_glow(im, p, 1.15 * k * (1 + 0.10 * math.sin(t * 5.1) + 0.07 * math.sin(t * 8.7 + 1)))
    im = Image.fromarray(R.to_u8(im))
    im.paste(Image.blend(im.filter(ImageFilter.GaussianBlur(26)), Image.new('RGB', (W, H), (8, 14, 44)), 0.62), (0, 0), _C['m'])
    d = ImageDraw.Draw(im, 'RGBA'); d.rounded_rectangle(BOX, radius=42, outline=(255, 255, 255, 54), width=2)
    if p: d.text((p[0] + 42, p[1] + 2), 'Капелла', font=S.font(35, 600, S.COM), fill=(255, 255, 255, int(235 * k)), anchor='lm')
    im.paste(_C['ov'], (0, 0), _C['ov']); return im
def job(i): frame(i / FPS).save(os.path.join(OUT, f'f_{i:05d}.jpg'), quality=94); return i
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if MODE == 'still': frame(13.0).save(os.path.join(OUT, 'still.png')); sys.exit()
    with Pool(4) as pool: list(pool.imap_unordered(job, range(int(DUR * FPS))))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '30', '-i', os.path.join(OUT, 'f_%05d.jpg'), '-i', os.path.join(S.HERE, '..', 'christmas_music_draft.mp3'), '-filter_complex',
                    f'[1:a]atrim=59.97:{59.97 + DUR},asetpts=PTS-STARTPTS,treble=g=8:f=3500,loudnorm=I=-14:TP=-1.5,afade=t=in:d=0.12,afade=t=out:st={DUR - 2.2}:d=2.2[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-t', str(DUR), os.path.join(S.HERE, 'firststar_reel.mp4')], check=True); print('mp4')

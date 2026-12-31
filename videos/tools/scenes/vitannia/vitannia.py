# Новорічне привітання 31.12.2026 (з videos/tools): post [кадр] -> videos/vitannia_post.jpg (3:4); video -> videos/vitannia_story.mp4 (9:16, 13,8 с); still -> videos/vitannia_story.jpg
# Кадри — наші 3D-сцени без титрів: «Останній захід» (work/lastsunset/frames) і «Небо новорічної ночі» (work/newyear2027/frames)
import os, sys, subprocess, numpy as np, imageio_ffmpeg; sys.path.insert(0, '.'); import compose as C
from PIL import Image, ImageDraw, ImageFilter
from multiprocessing import Pool
SUN_, NY = 'work/lastsunset/frames/f_%05d.jpg', 'work/newyear2027/frames/f_%05d.jpg'; GOLD = (255, 214, 130); WHITE = (255, 255, 255)
D = 13.8; T0, XF = 4.35, 1.1; A0 = 2055      # перехід «захід -> ніч»; перший кадр нічної сцени
F = {k: C.font('Unbounded.ttf', s, w) for k, s, w in (('big', 84, 700), ('mid', 60, 700), ('sub', 46, 600), ('pbig', 88, 700), ('psub', 46, 600))}
sm = lambda a, b, t: (lambda x: x * x * (3 - 2 * x))(max(0.0, min(1.0, (t - a) / (b - a))))
def shade(im, y0, y1, a, col=(6, 10, 24)):
    """м'яке притемнення під написом"""
    y = np.arange(im.size[1]); m = np.clip((y - y0 + 160) / 160, 0, 1) * np.clip((y1 + 200 - y) / 200, 0, 1); q = Image.new('RGBA', im.size, col + (0,)); q.putalpha(Image.fromarray(np.repeat((m * a * 255).astype(np.uint8)[:, None], im.size[0], 1))); im.alpha_composite(q)
def post(n=2146, out='../vitannia_post.jpg'):
    im = Image.open(NY % n).convert('RGBA'); y0 = 480; shade(im, y0 - 200, y0 + 330, .42); C.draw_logo(im, 56, y0 + 66, 1, 0); C.draw_block(im, 'З прийдешнім\nНовим роком!', F['pbig'], y0 + 232, 1, spacing=16); C.draw_block(im, 'Мирного неба й ясних зір', F['psub'], y0 + 385, 1, fill=GOLD); im.crop((0, y0, 1080, y0 + 1440)).convert('RGB').save(out, quality=95)
def night_text(im, t):
    a, b = sm(7.0, 7.9, t), sm(8.9, 9.8, t); shade(im, 300, 720, .40 * a); C.draw_block(im, 'З прийдешнім\nНовим роком!', F['big'], 405, a, spacing=16); C.draw_block(im, 'Мирного неба\nй ясних зір у 2027-му', F['sub'], 610, b, fill=GOLD, spacing=14); C.draw_logo(im, 72, 1480, sm(10.4, 11.3, t), t)
def frame(i):
    t = i / 30; w = sm(T0 - XF / 2, T0 + XF / 2, t); im = None
    if w < 1: im = np.asarray(Image.open(SUN_ % min(i + 6, 170)).convert('RGB'), np.float32)
    if w > 0: q = np.asarray(Image.open(NY % (A0 + max(0, i - int((T0 - XF / 2) * 30)))).convert('RGB'), np.float32); im = q if im is None else (((im / 255) ** 2.2 * (1 - w) + (q / 255) ** 2.2 * w) ** (1 / 2.2)) * 255
    im = Image.fromarray(np.clip(im + .5, 0, 255).astype(np.uint8)).convert('RGBA'); a = sm(.35, .9, t) * (1 - sm(3.35, 3.85, t))
    if a > 0: C.draw_block(im, 'Останнє Сонце\n2026-го…', F['mid'], 400, a, spacing=16)
    if t > 6.9: night_text(im, t)
    return im.convert('RGB')
def work(i): frame(i).save(f'work/vitannia/f_{i:05d}.jpg', quality=95)
if __name__ == '__main__':
    m = sys.argv[1]; os.makedirs('work/vitannia', exist_ok=True)
    if m == 'post': post(*map(int, sys.argv[2:3]))
    if m == 'test': [frame(int(float(t) * 30)).resize((360, 640)).save(f'work/vitannia/t{k}.jpg') for k, t in enumerate(sys.argv[2:])]
    if m == 'still': im = Image.open(NY % 2300).convert('RGBA'); night_text(im, 14.0); im.convert('RGB').save('../vitannia_story.jpg', quality=95)
    if m == 'video':
        with Pool(4) as p: p.map(work, range(int(D * 30)))
        a = 'afade=t=in:d=0.8,afade=t=out:st=12.8:d=1.0,loudnorm=I=-17:TP=-1.5:LRA=11,aresample=48000'; subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-framerate', '30', '-i', 'work/vitannia/f_%05d.jpg', '-ss', str(float(os.environ.get('MS', 65.7))), '-i', 'work/newyear2027/music.wav', '-af', a, '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', str(D), '../vitannia_story.mp4'], check=True)

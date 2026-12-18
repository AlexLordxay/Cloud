# Сторіз «Нас уже 5 000 в Instagram» (18.12.2026; на основі thanks11000_fb_video.py): лічильник 0 → 5 000 із повзунком
# від 5 жовтня до сьогодні, потім «Дякуємо!» і текст; 8,5 с, наша музика (assets/music_11000.m4a). Тло — повний Місяць,
# намальований рушієм «Суперповні» (tools/scenes/supermoon: карти NASA LRO) → assets/moon_bg.png (кешується).
# Картинка-сторіз = останній кадр відео.
#   python3 videos/stories/thanks5000_ig.py  ->  videos/stories/thanks5000_ig.png, thanks5000_ig.mp4
import os, sys, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS, DUR = 1080, 1920, 30, 8.5
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(HERE, '..', 'tools', 'fonts')
OUT = os.path.join(HERE, 'thanks5000_ig.mp4'); PNG = os.path.join(HERE, 'thanks5000_ig.png')
MUSIC = os.path.join(HERE, 'assets', 'music_11000.m4a')

BGP = os.path.join(HERE, 'assets', 'moon_bg.png')
if not os.path.exists(BGP):
    SMD = os.path.join(HERE, '..', 'tools', 'scenes', 'supermoon'); sys.path.insert(0, SMD)
    import render as RD, moon as MO
    CX, CY, RAD = 540, 905, 215
    im0 = RD.stars(); RD.halo(im0, CX, CY, RAD, 1.4)
    m2, a2 = MO.render(2 * W, 2 * H, 2 * CX, 2 * CY, 2 * RAD, phase=2.0, relief=1.0, gain=2.0)   # 2x: a clean limb
    m = cv2.resize(m2, (W, H), interpolation=cv2.INTER_AREA); a = cv2.resize(a2, (W, H), interpolation=cv2.INTER_AREA)
    im0 = im0 * (1 - a[..., None]) + m
    Image.fromarray((np.clip(RD.tone(im0, 1.0), 0, 1) * 255 + 0.5).astype(np.uint8)).save(BGP)
bg = np.asarray(Image.open(BGP).convert('RGB')).astype(np.float32)
yy = np.arange(H)[:, None]
dark = np.clip(1 - yy / 760, 0, 1) * 0.30

def font(name, sz, w):
    f = ImageFont.truetype(os.path.join(FONTS, name), sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
U = lambda sz, w=700: font('Unbounded.ttf', sz, w)
C = lambda sz, w=500: font('Commissioner.ttf', sz, w)
gold, white, soft = (255, 214, 140), (255, 255, 255), (215, 222, 240)
F_TOP, F_NUM, F_FB, F_THX, F_SM = U(64), U(215, 800), U(58), U(84), C(30, 600)

def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def out3(x): x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3

def ctext(img, y, t, f, fill, a=1.0, glow=0, dy=0.0):
    if a <= 0: return
    d = ImageDraw.Draw(img); w = d.textlength(t, font=f); x = (W - w) / 2; y = y + dy
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if glow:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).text((x, y), t, font=f, fill=fill + (int(200 * a),))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(glow)))
    s = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(s).text((x + 3, y + 4), t, font=f, fill=(0, 0, 0, int(230 * a)))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(lay).text((x, y), t, font=f, fill=fill + (int(255 * a),)); img.alpha_composite(lay)

BX0, BX1, BY = 110, 970, 445
MARKS = [(1000, '1 тис.'), (2500, '2,5 тис.'), (5000, '5 тис.')]
TOTAL = 5000
BODY = [("П'ять тисяч людей,", 600, white), ('які разом дивляться на небо', 600, white), None,
        ('Дякуємо, що дивитеся, коментуєте', 500, soft), ('й ділитеся нашими відео.', 500, soft), None,
        ('А 24 грудня —', 600, gold), ('дивимося суперповню разом!', 600, gold)]

def frame(i):
    t = i / FPS
    z = 1.0 + 0.04 * t / DUR                                    # a slow push-in
    M = cv2.getRotationMatrix2D((W / 2, 905), 0, z)
    b = cv2.warpAffine(bg, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    b = b * (1 - dark[..., None])
    img = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).convert('RGBA')
    ctext(img, 90, 'НАС УЖЕ', F_TOP, white, sm(t / 0.5), dy=20 * (1 - out3(t / 0.6)))
    # the count: 0 -> 11 000, easing out, from 0.4 s to 4.4 s
    k = out3((t - 0.4) / 4.0) if t > 0.4 else 0.0
    n = int(round(TOTAL * k))
    pop = math.exp(-((t - 4.45) / 0.18) ** 2)
    num = f'{n:,}'.replace(',', ' ')
    f = U(int(215 * (1 + 0.06 * pop)), 800)
    ctext(img, 180 - 6 * pop, num, f, gold, sm((t - 0.2) / 0.4), glow=int(24 + 30 * pop))
    # the slider: a track, the gold fill with a knob, marks lighting up as they're passed
    la = sm((t - 0.3) / 0.5) * (1 - sm((t - 4.55) / 0.4))
    if la > 0:
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((BX0, BY - 5, BX1, BY + 5), 5, fill=(255, 255, 255, int(55 * la)))
        xk = BX0 + (BX1 - BX0) * k
        d.rounded_rectangle((BX0, BY - 5, max(BX0 + 10, xk), BY + 5), 5, fill=gold + (int(255 * la),))
        for v, s in MARKS:
            x = BX0 + (BX1 - BX0) * v / TOTAL; on = n >= v
            d.ellipse((x - 9, BY - 9, x + 9, BY + 9), fill=(gold if on else (120, 130, 150)) + (int(255 * la),))
            d.text((x, BY + 40), s, font=F_SM, fill=(gold if on else soft) + (int((255 if on else 150) * la),), anchor='mm')
        d.text((BX0, BY - 38), '5 жовтня', font=F_SM, fill=soft + (int(190 * la),), anchor='lm')
        d.text((BX1, BY - 38), 'сьогодні', font=F_SM, fill=soft + (int(190 * la * sm((t - 3.6) / 0.5)),), anchor='rm')
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse((xk - 26, BY - 26, xk + 26, BY + 26), fill=gold + (int(200 * la),))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
        img.alpha_composite(lay)
        ImageDraw.Draw(img).ellipse((xk - 15, BY - 15, xk + 15, BY + 15), fill=(255, 255, 255, int(255 * la)))
    # then «у Facebook — дякуємо!» where the slider was, and the text
    a = sm((t - 4.95) / 0.5)
    ctext(img, 470, 'В INSTAGRAM', F_FB, white, a, dy=20 * (1 - out3((t - 4.95) / 0.6)))
    ctext(img, 545, 'ДЯКУЄМО!', F_THX, white, sm((t - 5.15) / 0.5), dy=20 * (1 - out3((t - 5.15) / 0.6)))
    y = 1230
    for j, bl in enumerate(BODY):
        if bl is None: y += 30; continue
        ctext(img, y, bl[0], C(44, bl[1]), bl[2], sm((t - 5.6 - 0.12 * j) / 0.5)); y += 56
    ctext(img, 1850, 'nebozvid.com.ua', C(34), soft, sm((t - 0.2) / 0.5))
    return np.asarray(img.convert('RGB'))

TMP = OUT + '.v.mp4'
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                      '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', TMP],
                     stdin=subprocess.PIPE)
N = int(DUR * FPS)
for i in range(N):
    fr = frame(i); p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait()
Image.fromarray(fr).save(PNG)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', TMP, '-i', MUSIC, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', OUT], check=True)
os.remove(TMP)
print(PNG); print(OUT)

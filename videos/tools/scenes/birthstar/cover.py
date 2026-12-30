# Обкладинка: двоє під зорею + назва -> videos/birthstar_cover.jpg
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, '..', '..'); sys.path.insert(0, T); sys.path.insert(0, HERE); import compose as C
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import zemlia as Z, eng as E
def shot():
    t = 3.4; c = Z.cam(148.5, 15.5, 50); img, L = Z.heaven(c, t); img = Z.plate(img, c); Z.frost(img, t); return Image.fromarray(E.to_u8(Z.post(img, t, expo=1.42))).convert('RGBA')
im = shot()
def text(s, y, f, col):
    for bl, c in ((18, (0, 0, 0, 210)), (5, (0, 0, 0, 190)), (0, col + (255,))): l = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(l).multiline_text((540, y), s, font=f, fill=c, spacing=20, anchor='ma', align='center'); im.alpha_composite(l.filter(ImageFilter.GaussianBlur(bl)) if bl else l)
text('Зоря твого\nдня народження', 235, C.font('Unbounded.ttf', 80, 700), (255, 255, 255)); text('Скільки тобі років?', 1590, C.font('Unbounded.ttf', 54, 600), C.SUN)
im.convert('RGB').save(os.path.join(T, '..', 'birthstar_cover.jpg'), quality=94)

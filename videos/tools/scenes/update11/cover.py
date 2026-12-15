# «Оновлення 1.1» — the cover: the phone from the video (the calendar on its screen) over the real renders of the site
# (the same full-frame shots as in the video), the title on the dark sky above. Text inside the middle 1080×1350 (IG grid).
#   python3 scenes/update11/cover.py [sun|planets]  ->  videos/update11_cover[_<variant>].jpg
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
import frames as F
VAR = sys.argv[1] if len(sys.argv) > 1 else 'sun'
W, H = F.W, F.H
SCR = F.SCR

def src(clip, i):
    return cv2.imread(os.path.join(SCR, clip, f'f_{i:04d}.jpg')).astype(np.float32) / 255
def place(img, sx, sy, s):
    """img scaled by s, with its point (sx, sy) put at the origin of the warp (returns W×H)"""
    A = np.float32([[s, 0, sx], [0, s, sy]])
    return cv2.warpAffine(img, A, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderValue=(0, 0, 0))
def screen_blend(a, b): return 1 - (1 - a) * (1 - b)

# ---- the sky: the video's Milky Way backdrop
F.init()
bg = cv2.warpAffine(F.BG, np.float32([[1, 0, -110], [0, 1, -200]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * 0.45

if VAR == 'sun':
    # the new Sun with its corona, behind the top of the phone; its rays fan out round the phone
    sun = src('IF_sun', 125)
    # (the small planet beside the Sun in this shot: painted out, it would read as a stray dot)
    # (taken from the mirrored right side of the Sun, which is clean there)
    m = np.zeros(sun.shape[:2], np.float32); cv2.circle(m, (180, 722), 66, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), 14)[..., None]
    sun = sun * (1 - m) + sun[:, ::-1] * m
    # the frame's edges fade out, so no rectangle shows on the sky
    yy, xx = np.mgrid[:sun.shape[0], :sun.shape[1]].astype(np.float32)
    e = np.minimum(np.minimum(xx, sun.shape[1] - 1 - xx), np.minimum(yy, sun.shape[0] - 1 - yy))
    sun *= np.clip(e / 160, 0, 1)[..., None] ** 1.5
    s = 1.12
    sun = place(sun, 540 - 540 * s, 1000 - 930 * s, s)
    bg = screen_blend(bg, sun)
    PY, PS = 700, 0.86
else:
    # Jupiter on the left and Saturn on the right, half behind the phone
    ju = src('IF_jupiter', 38); sa = src('IF_saturn', 70)
    def planet(img, cx, cy, s, tx, ty):
        g = place(img, tx - cx * s, ty - cy * s, s)
        lum = g.max(axis=2); a = np.clip((lum - 0.04) / 0.10, 0, 1)
        a = cv2.GaussianBlur(a, (0, 0), 1.2)[..., None]
        return g, a
    g, a = planet(ju, 407, 1004, 0.95, 205, 1040)
    bg = bg * (1 - a) + g * a
    g, a = planet(sa, 479, 966, 0.9, 905, 1380)
    bg = bg * (1 - a) + g * a
    PY, PS = 700, 0.86

# ---- the phone (as in the video) with the calendar on its screen, scaled and moved down
scr = cv2.resize(src('B', 30), (F.SW, F.SH), interpolation=cv2.INTER_AREA)
layer = np.zeros((H, W, 3), np.float32); layer[F.SY:F.SY + F.SH, F.SX:F.SX + F.SW] = scr
rgb = layer * F.SMASK[..., None] * (1 - F.BODY[..., 3:4]) + F.BODY[..., :3] * F.BODY[..., 3:4]
alpha = np.clip(F.SMASK + F.BODY[..., 3], 0, 1)
top = F.SY - F.BEZ - F.RIM
A = np.float32([[PS, 0, W / 2 * (1 - PS)], [0, PS, PY - top * PS]])
rgb = cv2.warpAffine(rgb, A, (W, H), flags=cv2.INTER_AREA)
alpha = cv2.warpAffine(alpha, A, (W, H), flags=cv2.INTER_AREA)
shadow = cv2.warpAffine(F.SHADOW, A, (W, H), flags=cv2.INTER_LINEAR)
out = bg * (1 - 0.7 * shadow[..., None])
out = out * (1 - alpha[..., None]) + rgb
im = Image.fromarray((np.clip(out[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')

# ---- the title
def font(name, size, w=None):
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', name), size)
    if w:
        try: f.set_variation_by_axes([w])
        except Exception: pass
    return f
def block(text, f, cy, fill, spacing=14, glow=14):
    d = ImageDraw.Draw(im)
    box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=spacing)
    x = (W - (box[2] - box[0])) / 2 - box[0]; yy = cy - (box[3] - box[1]) / 2 - box[1]
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).multiline_text((x, yy + 4), text, font=f, fill=(0, 6, 20, 240), align='center', spacing=spacing)
    sh = sh.filter(ImageFilter.GaussianBlur(glow)); im.alpha_composite(sh); im.alpha_composite(sh)
    ImageDraw.Draw(im).multiline_text((x, yy), text, font=f, fill=fill, align='center', spacing=spacing)

block('Небозвід', font('CormorantItalic.ttf', 74), 330, (255, 214, 130, 255))
block('ОНОВЛЕННЯ 1.1', font('Unbounded.ttf', 92, 800), 452, (255, 255, 255, 255))
block('календар неба · живі планети\nсправжній рельєф Марса', font('Unbounded.ttf', 34, 500), 575, (225, 230, 240, 255), spacing=12)
out_p = os.path.join(VID, 'update11_cover.jpg' if VAR == 'sun' else f'update11_cover_{VAR}.jpg')
im.convert('RGB').save(out_p, quality=93)
print(out_p)

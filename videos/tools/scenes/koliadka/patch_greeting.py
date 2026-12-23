# «Колядка» — the greeting changed after the fact (author, 23.12: it goes out on Святвечір, so «Христос рождається!»,
# not «Христос народився!»). The comp frames are gone, so the finished video and cover are patched: the old text layer is
# rebuilt exactly as titles.py / cover.py drew it, taken back out of each frame (un-compositing where it was see-through,
# inpainting its solid core), and the new text is drawn in the same place, font and fade.
#   python3 scenes/koliadka/patch_greeting.py   -> videos/koliadka.mp4, videos/koliadka_cover.jpg (old ones: *_old.*)
import os, sys, subprocess, shutil, importlib.util
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
spec = importlib.util.spec_from_file_location('titles', os.path.join(HERE, 'titles.py')); TT = importlib.util.module_from_spec(spec)
sys.argv = [sys.argv[0]]; spec.loader.exec_module(TT)
OLD, NEW = 'Христос народився!', 'Христос рождається!'
W, H, FPS = TT.W, TT.H, TT.FPS

def unput(img, lay, k, x, y):
    """take an RGBA layer (composited with its alpha × k at x, y) back out of img (float RGB); returns the core mask"""
    L = np.asarray(lay, np.float32) / 255.0
    a = L[..., 3] * k
    h, w = a.shape
    reg = img[y:y + h, x:x + w]
    core = a > 0.88
    keep = ~core
    inv = (reg - L[..., :3] * 255.0 * a[..., None]) / np.maximum(1e-3, 1 - a[..., None])
    reg[keep] = np.clip(inv[keep], 0, 255)
    mask = np.zeros(img.shape[:2], np.uint8); mask[y:y + h, x:x + w][core] = 255
    return mask

def put(img, lay, k, x, y):
    L = np.asarray(lay, np.float32) / 255.0
    a = (L[..., 3] * k)[..., None]
    h, w = a.shape[:2]
    img[y:y + h, x:x + w] = L[..., :3] * 255.0 * a + img[y:y + h, x:x + w] * (1 - a)

def patch_frame(rgb, t):
    k = TT.fade(t, TT.CARD[0], TT.CARD[1], 1.0)
    if k <= 0: return rgb
    k = TT.sm_(k)
    img = rgb.astype(np.float32)
    old = TT.text_layer(OLD, TT.F_XM, (255, 250, 240, 255), glow=12)
    new = TT.text_layer(NEW, TT.F_XM, (255, 250, 240, 255), glow=12)
    xo, yo = (W - old.width) // 2, int(1030 - old.height / 2)
    m = unput(img, old, k, xo, yo)
    if m.any():
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        img = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), m, 4, cv2.INPAINT_TELEA).astype(np.float32)
    put(img, new, k, (W - new.width) // 2, int(1030 - new.height / 2))
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)

def video():
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    src = os.path.join(VID, 'koliadka.mp4'); old = os.path.join(VID, 'koliadka_old.mp4')
    if not os.path.exists(old): shutil.copy(src, old)
    tmp = os.path.join(VID, 'koliadka.v.mp4')
    dec = subprocess.Popen([ff, '-loglevel', 'error', '-i', old, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    n = W * H * 3; i = 0
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n: break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        enc.stdin.write(patch_frame(fr, i / FPS).tobytes()); i += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    subprocess.run([ff, '-y', '-loglevel', 'error', '-i', tmp, '-i', old, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', src], check=True)
    os.remove(tmp); print('video', i, 'frames')

def cover():
    src = os.path.join(VID, 'koliadka_cover.jpg'); old = os.path.join(VID, 'koliadka_cover_old.jpg')
    if not os.path.exists(old): shutil.copy(src, old)
    img = np.asarray(Image.open(old).convert('RGB'), np.float32)
    f = ImageFont.truetype(os.path.join(TOOLS, 'fonts', 'CormorantItalic.ttf'), 64)
    def layer(text):
        """the block() of cover.py drawn on a transparent canvas: shadow twice, then the text; returns layer and its box"""
        d = ImageDraw.Draw(Image.new('RGBA', (W, H)))
        box = d.multiline_textbbox((0, 0), text, font=f, align='center', spacing=14)
        x = (W - (box[2] - box[0])) / 2 - box[0]; yy = 1560 - (box[3] - box[1]) / 2 - box[1]
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        s = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(s).multiline_text((x, yy + 4), text, font=f, fill=(0, 8, 25, 235), align='center', spacing=14)
        s = s.filter(ImageFilter.GaussianBlur(14)); lay.alpha_composite(s); lay.alpha_composite(s)
        t = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(t).multiline_text((x, yy), text, font=f, fill=(240, 236, 226, 255), align='center', spacing=14)
        lay.alpha_composite(t)
        return lay
    m = unput(img, layer(OLD), 1.0, 0, 0)
    if m.any():
        m = cv2.dilate(m, np.ones((3, 3), np.uint8))
        img = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), m, 4, cv2.INPAINT_TELEA).astype(np.float32)
    put(img, layer(NEW), 1.0, 0, 0)
    Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8)).save(src, quality=93)
    print('cover')

if __name__ == '__main__':
    what = os.environ.get('ONLY', 'both')
    if what in ('both', 'cover'): cover()
    if what in ('both', 'video'): video()

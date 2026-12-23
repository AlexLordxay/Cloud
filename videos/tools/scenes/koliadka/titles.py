# «Колядка» — titles over the comp frames: the carol's lines (Cormorant italic, as if written), the logo, small
# credits; then the video is encoded with the mix (song + wind/steps/sea).
#   python3 scenes/koliadka/titles.py [t0 t1] [name]   -> videos/<name>.mp4 (default: koliadka_preview)
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE)); VID = os.path.dirname(TOOLS)
WK = os.path.join(TOOLS, 'work', 'koliadka'); FR = os.path.join(WK, 'comp', 'frames')
W, H, FPS = 1080, 1920, 30
FONTS = os.path.join(TOOLS, 'fonts')
LYRICS = [  # (start, end, text) — the nine lines of the carol, as they are sung
    (1.0, 9.6, 'Ой, як було з нащада світа,'),
    (10.0, 17.6, 'Тоді не було неба, ні землі,'),
    (18.0, 26.2, 'Лиш синє море, зелений явір,'),
    (26.7, 34.2, 'На тім яворі три голубоньки.'),
    (34.6, 42.6, '— Спустімо ж ми ся на дно до моря,'),
    (43.0, 51.4, 'Дістаньмо собі дрібного піску,'),
    (51.8, 59.6, 'Та й нам ся стане чорна земленька,'),
    (60.0, 67.9, 'Ясне небо, світле сонечко,'),
    (68.3, 76.8, 'Ясен місячик, дрібні звіздочки.'),
]
CREDITS = [(0.0, 18.0, 'Чорногора — художня візуалізація · небо: ESO/S. Brunier (CC BY 4.0), зорі: Yale BSC'),
           (18.0, 51.8, 'Художня візуалізація «Небозводу»'),
           (51.8, 68.3, 'Художня візуалізація · Земля: NASA Blue Marble, Black Marble'),
           (68.3, 77.0, 'Місяць: карти NASA/GSFC/ASU (LRO)'),
           (77.0, 89.0, 'Колядка — народна · спів: ШІ (ElevenLabs Music) · звуки: Epidemic Sound')]
# the ending: the carol's idea and the science side by side, then the card
END = [(77.4, 83.2, 760, ['Наші предки співали,', 'що світ постав із піску.']),
       (79.4, 83.2, 1010, ['Астрономи кажуть: Земля справді', 'зібралася з космічного пилу.'])]
CARD = (83.6, 88.8)

def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)
F_LYR = font('CormorantItalic.ttf', 76); F_LOGO = font('CormorantItalic.ttf', 54); F_CR = font('Commissioner.ttf', 24)
F_END = font('CormorantItalic.ttf', 64); F_BIG = font('CormorantItalic.ttf', 132); F_XM = font('CormorantItalic.ttf', 86)
_cache = {}

def text_layer(text, f, fill, glow=10):
    key = (text, f.size, fill)
    if key not in _cache:
        d = ImageDraw.Draw(Image.new('L', (1, 1))); box = d.textbbox((0, 0), text, font=f)
        w, h = box[2] - box[0] + 80, box[3] - box[1] + 80
        lay = Image.new('RGBA', (w, h), (0, 0, 0, 0)); g = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((40 - box[0], 40 - box[1]), text, font=f, fill=(0, 6, 20, 220))
        g = g.filter(ImageFilter.GaussianBlur(glow)); lay.alpha_composite(g); lay.alpha_composite(g)
        ImageDraw.Draw(lay).text((40 - box[0], 40 - box[1]), text, font=f, fill=fill)
        _cache[key] = lay
    return _cache[key]

def sm_(k): return k * k * (3 - 2 * k)

def fade(t, a, b, d=.55):
    return max(0.0, min(1.0, (t - a) / d, (b - t) / d))

def overlay(img, t):
    im = Image.fromarray(img).convert('RGBA')
    lg = text_layer('Небозвід', F_LOGO, (238, 214, 160, 235), glow=8)
    if not (CARD[0] - .5 < t): im.alpha_composite(lg, ((W - lg.width) // 2, 52))
    for a, b, s in LYRICS:
        k = fade(t, a, b, .7)
        if k <= 0: continue
        lay = text_layer(s, F_LYR, (255, 252, 244, 255))
        if k < 1:
            arr = np.array(lay); arr[..., 3] = (arr[..., 3] * k).astype(np.uint8); lay = Image.fromarray(arr)
        im.alpha_composite(lay, ((W - lay.width) // 2, int(1540 - lay.height / 2 + 8 * (1 - k))))
    def put(lay, k, y):
        if k < 1:
            arr = np.array(lay); arr[..., 3] = (arr[..., 3] * k).astype(np.uint8); lay = Image.fromarray(arr)
        im.alpha_composite(lay, ((W - lay.width) // 2, int(y - lay.height / 2)))
    for a, b, y0, lines in END:
        k = fade(t, a, b, 1.0)
        if k <= 0: continue
        for j, line in enumerate(lines): put(text_layer(line, F_END, (250, 246, 236, 255)), k, y0 + j * 82 + 10 * (1 - k))
    k = fade(t, CARD[0], CARD[1], 1.0)
    if k > 0:
        put(text_layer('Небозвід', F_BIG, (240, 214, 156, 255), glow=14), k, 860)
        put(text_layer('Христос рождається!', F_XM, (255, 250, 240, 255), glow=12), sm_(k), 1030)
    for a, b, s in CREDITS:
        k = fade(t, a, b, .4)
        if k <= 0: continue
        lay = text_layer(s, F_CR, (220, 226, 240, int(150 * k)), glow=4)
        im.alpha_composite(lay, ((W - lay.width) // 2, H - 92))
    return np.asarray(im.convert('RGB'))

if __name__ == '__main__':
    t0 = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0; t1 = float(sys.argv[2]) if len(sys.argv) > 2 else 89.0
    name = sys.argv[3] if len(sys.argv) > 3 else 'koliadka_preview'
    ff = imageio_ffmpeg.get_ffmpeg_exe(); out = os.path.join(VID, f'{name}.mp4'); tmp = out + '.v.mp4'
    p = subprocess.Popen([ff, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for i in range(int(round(t0 * FPS)), int(round(t1 * FPS))):
        fn = os.path.join(FR, f'f_{i:05d}.jpg')
        img = np.asarray(Image.open(fn).convert('RGB')) if os.path.exists(fn) else np.zeros((H, W, 3), np.uint8)
        p.stdin.write(overlay(img, i / FPS).tobytes())
    p.stdin.close(); p.wait()
    subprocess.run([ff, '-y', '-loglevel', 'error', '-i', tmp, '-ss', str(t0), '-t', str(t1 - t0), '-i', os.path.join(WK, 'mix.wav'),
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
    os.remove(tmp); print(out)

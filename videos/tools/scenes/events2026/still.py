# Пробні кадри зі справжніх фото: python3 scenes/events2026/still.py  (з videos/tools). Фото лише кадруємо й тонуємо, не домальовуємо.
import os, sys, numpy as np, cv2
sys.path.insert(0, os.getcwd()); import compose as C
S = 'scenes/events2026/photos/'; W, H = 1080, 1920
def crop(p, cx, cy, zoom=1.0, gamma=1.0, gain=1.0):
    im = cv2.imread(S + p).astype(np.float32) / 255; h, w = im.shape[:2]
    ch = h / zoom; cw = ch * W / H; x0 = np.clip(cx * w - cw / 2, 0, w - cw); y0 = np.clip(cy * h - ch / 2, 0, h - ch)
    im = im[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA if ch > H else cv2.INTER_CUBIC)
    return (np.clip(np.power(np.clip(im, 0, 1), gamma) * gain, 0, 1) * 255).astype(np.uint8)
sc = C.load_scene('events2026'); os.makedirs('work/events2026/frames', exist_ok=True)
for t, a in [(1.0, ('01_aurora_iss.jpg', .43, .42, 1.12, .72, 1.12)), (30.0, ('04_earthset.jpg', .46, .55, 1.0, .85, 1.05)), (46.0, ('06_corona_spain.jpg', .5, .5, 1.0, .95, 1.0))]:
    i = int(t * 30); p = f'work/events2026/frames/f_{i:05d}.png'; cv2.imwrite(p, crop(*a))
    C.frame(sc, i, p).save(f'work/events2026/test_{int(t):02d}.jpg', quality=93)

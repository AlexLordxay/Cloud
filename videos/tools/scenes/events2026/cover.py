# Обкладинка «2026-й у небі» зі справжнього фото сяйва (NASA) -> videos/events2026_cover.jpg   (з videos/tools)
import os, sys, numpy as np, cv2
sys.path.insert(0, 'scenes/events2026'); sys.path.insert(0, '.')
import render as R, compose as C
from PIL import Image, ImageDraw
R.init(); a, _ = R.view('aur', 3550, 2050, 4000, .68, 1.18)
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
C.draw_logo(im, 72, 300, 1, 0)
C.draw_block(im, '8 НЕБЕСНИХ\nПОДІЙ', C.font('Unbounded.ttf', 104, 700), 1010, 1)
C.draw_block(im, '2026 року', C.font('Unbounded.ttf', 78, 700), 1215, 1, fill=(255, 214, 130))
C.draw_block(im, 'Справжні фото', C.font('Commissioner.ttf', 50, 600), 1345, 1)
im.convert('RGB').save('../events2026_cover.jpg', quality=92)

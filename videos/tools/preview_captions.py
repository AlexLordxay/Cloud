# Швидкий перегляд титрів поверх готових кадрів: python3 preview_captions.py <scene> t1 t2 …  -> work/<scene>/preview.jpg
# (де кадру ще нема — темна заглушка; по 5 кадрів у ряд)
import os, sys
import numpy as np; from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import compose as C
name = sys.argv[1]; sc = C.load_scene(name); WK = os.path.join(C.TOOLS, 'work', name); os.makedirs(WK, exist_ok=True); ims = []
for a in sys.argv[2:]:
    i = int(round(float(a) * 30)); p = os.path.join(WK, 'frames', f'f_{i:05d}.jpg')
    if not os.path.exists(p): p = os.path.join(WK, 'blank.jpg'); Image.new('RGB', (1080, 1920), (22, 24, 34)).save(p)
    ims.append(np.asarray(C.frame(sc, i, p).resize((400, 711), Image.LANCZOS)))
n = min(5, len(ims)); rows = [np.hstack(ims[q:q + n] + [np.zeros_like(ims[0])] * (n - len(ims[q:q + n]))) for q in range(0, len(ims), n)]
Image.fromarray(np.vstack(rows)).save(os.path.join(WK, 'preview.jpg'), quality=90); print(os.path.join(WK, 'preview.jpg'))

# «Перша зоря на Святвечір»: gentle temporal smoothing (1-2-1 over three frames) of the opening Earth shot, so the tiny city
# lights don't twinkle as the camera drifts (author, 22.12). The raw frames are kept in work/firststar/raw/ (idempotent).
import os, shutil, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'firststar'); FR = os.path.join(WK, 'frames'); RAW = os.path.join(WK, 'raw')
os.makedirs(RAW, exist_ok=True)
T = json.load(open(os.path.join(HERE, 'scene.json')))['times']
last = int((T['sky'] - 0.8) * 30) - 1                     # the opening shot alone (before the sky dissolves in)
for i in range(0, last + 2):
    src = os.path.join(FR, f'f_{i:05d}.jpg'); dst = os.path.join(RAW, f'f_{i:05d}.jpg')
    if not os.path.exists(dst): shutil.copy(src, dst)
def raw(i): return np.asarray(Image.open(os.path.join(RAW, f'f_{max(0, min(i, last + 1)):05d}.jpg')), np.float32)
for i in range(0, last + 1):
    out = raw(i - 1) * 0.25 + raw(i) * 0.5 + raw(i + 1) * 0.25
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(FR, f'f_{i:05d}.jpg'), quality=94)
print('smoothed', last + 1, 'frames')

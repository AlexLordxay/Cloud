# Trial frames without a full run: TS="0 4.5 30" python3 scenes/birth_month1/stills.py <1|2> -> work/birth_month<N>/stills (+ sheet.jpg)
import sys, os, importlib.util
TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
part = sys.argv[1]; sys.argv = ['render.py', part]
sys.path.insert(0, TOOLS)
spec = importlib.util.spec_from_file_location('R', f'{TOOLS}/scenes/birth_month1/render.py'); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
import compose as C
from PIL import Image
import numpy as np
out = os.path.join(TOOLS, 'work', f'birth_month{part}', 'stills'); os.makedirs(out, exist_ok=True)
sc = C.load_scene(f'birth_month{part}')
ts = [float(a) for a in os.environ['TS'].split()]
ims = []
for t in ts:
    y, lab = R.frame(t)
    p = f'{out}/raw.jpg'; Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(p, quality=95)
    sc.LAB[str(int(round(t * 30)))] = lab
    im = C.frame(sc, int(round(t * 30)), p); im.save(f'{out}/s_{t:05.1f}.jpg', quality=92); ims.append(im)
w = 360
S = Image.new('RGB', (w * len(ims), 640))
for i, im in enumerate(ims): S.paste(im.resize((w, 640), Image.LANCZOS), (i * w, 0))
S.save(f'{out}/sheet.jpg', quality=88)

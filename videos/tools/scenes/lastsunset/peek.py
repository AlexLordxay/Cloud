import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'quadrantids')); from look import rgba
a = []
for p in sys.argv[2:]: i = rgba(p)[0]; v = np.maximum(i[..., :3], 0) * np.clip(i[..., 3:], 0, 1) + (1 - np.clip(i[..., 3:], 0, 1)) * np.array([.9, .5, .3]); v = (np.clip(v, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]; a.append(cv2.resize(v, (450, 800), interpolation=cv2.INTER_AREA))
cv2.imwrite(sys.argv[1], np.hstack(a))

import sys, os, numpy as np, cv2; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'quadrantids')); from look import rgba
for p, o in zip(sys.argv[1::2], sys.argv[2::2]): a = np.nan_to_num(rgba(p)[0]); c = a[..., :3] / (1 + .25 * a[..., :3]); cv2.imwrite(o, np.clip(c[..., ::-1], 0, 1) ** (1 / 2.2) * 255)

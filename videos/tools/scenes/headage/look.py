# look.py out.jpg ширина a.exr b.exr … — швидкий перегляд
import sys, OpenEXR, numpy as np, cv2; sys.path.insert(0, 'scenes/threesuns'); import nebo as N; o = []
for p in sys.argv[3:]: c = OpenEXR.File(p, separate_channels=True).channels(); a = np.maximum(cv2.resize(np.nan_to_num(np.stack([np.asarray(c[k].pixels, np.float32) for k in 'RGB'], -1)), (1080, 1920), interpolation=cv2.INTER_CUBIC), 0); w = int(sys.argv[2]); o.append(cv2.resize(N.E.to_u8(N.post(np.minimum(a, 40), 1.0))[..., ::-1], (w, w * 16 // 9), interpolation=3))
cv2.imwrite(sys.argv[1], np.hstack(o), [1, 90])

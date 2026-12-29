# карти Місяця зі зменшеннями: work/samesize/mh{0..5}.npy (висота, м), mc{0..5}.npy (колір) — LOLA + LROC (NASA)
import os, numpy as np, cv2; HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'samesize'); M = os.path.join(HERE, '..', '..', 'work', 'moon'); os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 40)
half = lambda a: cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA)
a = np.array(np.load(os.path.join(M, 'ldem64.npy'), mmap_mode='r')).astype(np.float32)
for l in range(6): np.save(os.path.join(K, f'mh{l}.npy'), a); a = half(a)
c = cv2.imread(os.path.join(M, 'color16k.jpg'))[..., ::-1]
for l in range(6): np.save(os.path.join(K, f'mc{l}.npy'), np.ascontiguousarray(c)); c = half(c)
print('ok')

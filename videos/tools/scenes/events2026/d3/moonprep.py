# Карти Місяця для Blender: колір (LRO WAC, 16k і 8k, 8 біт) і рельєф (LOLA) — NASA/GSFC SVS CGI Moon Kit (4720)
import numpy as np, tifffile, cv2, os
W='work/moon/'
if not os.path.exists(W+'color8k.png'):
    a=tifffile.imread(W+'color16k.tif'); print(a.shape,a.dtype,a.max())
    b=(a.astype(np.float32)/a.max()*255).clip(0,255).astype(np.uint8)[...,::-1]; cv2.imwrite(W+'color16k.jpg',b,[1,96]); cv2.imwrite(W+'color8k.png',cv2.resize(b,(8192,4096),interpolation=cv2.INTER_AREA)); del a,b
for n in ('ldem16','ldem64'):
    a=tifffile.imread(W+n+'.tif'); print(n,a.shape,a.dtype,a.min(),a.max()); np.save(W+n+'.npy',(a.astype(np.float32)*0.5-10000).astype(np.float32) if a.dtype==np.uint16 else a)   # метри від 1737,4 км

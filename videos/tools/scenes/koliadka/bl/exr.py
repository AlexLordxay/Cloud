# read an OpenEXR (RGBA, linear) through Blender's image loader -> numpy float32 (H, W, 4), top row first
import numpy as np
def read(path):
    import bpy
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()
if __name__ == '__main__':
    import sys; np.save(sys.argv[2], read(sys.argv[1]))

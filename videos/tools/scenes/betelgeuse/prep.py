# «Бетельгейзе» — one-off data: the Milky Way's glow as an equatorial map (from the ESO/S. Brunier panorama, CC BY 4.0,
# galactic coordinates), blurred so its stars don't double the catalogue's.  -> work/betelgeuse/mw_eq.npy (1024 × 2048 × 3)
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
WK = os.path.join(TOOLS, 'work', 'betelgeuse'); os.makedirs(WK, exist_ok=True)
Image.MAX_IMAGE_PIXELS = None
ph = np.asarray(Image.open(os.path.join(TOOLS, 'data', 'sky', 'eso0932a.jpg')).convert('RGB'), np.float32) / 255
ph = ph ** 2.2                                       # to linear
ph = gaussian_filter(ph, (2.5, 2.5, 0))
def vec(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.array([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)])
ngp, gc = vec(192.8595, 27.1283), vec(266.4050, -28.9362); gy = np.cross(ngp, gc)
MW, MH = 2048, 1024
ra = (np.arange(MW) + 0.5) / MW * 360; de = 90 - (np.arange(MH) + 0.5) / MH * 180
RA, DE = np.meshgrid(np.radians(ra), np.radians(de))
V = np.stack([np.cos(DE) * np.cos(RA), np.cos(DE) * np.sin(RA), np.sin(DE)], -1)
b = np.degrees(np.arcsin(np.clip(V @ ngp, -1, 1))); l = np.degrees(np.arctan2(V @ gy, V @ gc))
h, w = ph.shape[:2]
u = (0.5 - l / 360) * w; v = (0.5 - b / 180) * h
from scipy.ndimage import map_coordinates
out = np.stack([map_coordinates(ph[..., c], [v.ravel(), u.ravel() % w], order=1, mode='wrap').reshape(MH, MW) for c in range(3)], -1)
# remove the photo's sky background (its darkest level), keep the glow
out = np.clip(out - np.percentile(out, 8, axis=(0, 1)), 0, None)
np.save(os.path.join(WK, 'mw_eq.npy'), out.astype(np.float32))
print('mw_eq.npy', out.max(), out.mean())

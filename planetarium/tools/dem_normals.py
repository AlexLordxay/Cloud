# Real relief for a planet: a normal map from a global elevation model (DEM), in the site's plate-carrée layout.
#
#   python3 dem_normals.py <dem.tif> <name> <radius km> <exaggeration> [--ref ../textures/<name>_2k.jpg]
#     ->  ../textures/<name>_normal.jpg (4096 × 2048) and ../textures/<name>_normal_2k.jpg (2048 × 1024)
#
# Sources used on the site (USGS Astrogeology, public domain):
#   Mars     Mars_MGS_MOLA_DEM_mosaic_global_463m.tif — MOLA laser altimeter (Mars Global Surveyor), 463 m per pixel
#   Mercury  Mercury_Messenger_USGS_DEM_Global_665m_v2.tif — MESSENGER stereo DEM, 665 m per pixel
#   (https://planetarymaps.usgs.gov/mosaic/…)
# Heights are area-averaged down to 4096 × 2048 (≈ 5 km per pixel on Mars), the slopes worked out on the sphere
# (east–west spacing shrinks with cos(latitude)), multiplied by <exaggeration> (relief is tiny next to a planet's
# radius) and stored like an OpenGL normal map: red = east, green = north, blue = up.
# --ref: the site's colour map; the DEM is shifted in longitude to line up with it (the maps differ in where 0° sits).
import sys, math
import numpy as np, cv2, rasterio

def heights(path, W=4096, H=2048):
    with rasterio.open(path) as d:
        sy = d.height / H
        rows_out = next(m for m in range(1, 65) if abs(sy * m - round(sy * m)) < 1e-6)   # bands that map to whole output rows
        band = int(round(sy * rows_out))
        out = np.zeros((H, W), np.float32)
        nod = d.nodata; scale = d.scales[0] or 1.0; off = d.offsets[0] or 0.0
        y_out = 0
        for y0 in range(0, d.height, band):
            a = d.read(1, window=((y0, min(d.height, y0 + band)), (0, d.width))).astype(np.float32)
            ok = (a != nod).astype(np.float32) if nod is not None else np.ones_like(a)
            a = (a * scale + off) * ok
            n = rows_out
            s = cv2.resize(a, (W, n), interpolation=cv2.INTER_AREA)
            c = cv2.resize(ok, (W, n), interpolation=cv2.INTER_AREA)
            out[y_out:y_out + n] = np.where(c > 0.05, s / np.maximum(c, 1e-6), np.nan)
            y_out += n
        assert y_out == H, (y_out, H)
        left = d.bounds.left
    # fill any gaps from their surroundings
    bad = np.isnan(out)
    if bad.any():
        k = 0
        while np.isnan(out).any() and k < 200:
            m = np.isnan(out); v = np.where(m, 0, out); w = (~m).astype(np.float32)
            vs = cv2.blur(v, (5, 5)); ws = cv2.blur(w, (5, 5))
            out = np.where(m & (ws > 0), vs / np.maximum(ws, 1e-6), out); k += 1
        print('filled gaps:', int(bad.sum()), 'px')
    return out, left

def normals(h, R_m, k):
    H, W = h.shape
    # a light smoothing: the DEMs carry stereo/orbit-track noise at the pixel scale, which the exaggeration would show
    h = cv2.GaussianBlur(np.pad(h, ((0, 0), (8, 8)), mode='wrap'), (0, 0), 0.8)[:, 8:-8]
    lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi
    dx = 2 * math.pi * R_m / W * np.maximum(np.cos(lat), 0.04)[:, None]      # metres per pixel east–west
    dy = math.pi * R_m / H                                                  # metres per pixel north–south
    he = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * dx)                  # east slope (wraps round the globe)
    hp = np.pad(h, ((1, 1), (0, 0)), mode='edge')
    hn = (hp[:-2] - hp[2:]) / (2 * dy)                                       # north slope (row 0 is the north pole)
    n = np.dstack([-k * he, -k * hn, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n

def save(n, path, q):
    img = np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, q])
    print(path, img.shape)

def align(h, ref_path):
    """the longitude shift (in 4096-px columns) that best lines the DEM's shading up with the colour map"""
    ref = cv2.imread(ref_path, cv2.IMREAD_GRAYSCALE).astype(np.float32)
    ref = cv2.resize(ref, (512, 256), interpolation=cv2.INTER_AREA)
    hs = cv2.resize(h, (512, 256), interpolation=cv2.INTER_AREA)
    def edges(a):
        a = a[40:216]                                          # skip the poles
        g = np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0), cv2.Sobel(a, cv2.CV_32F, 0, 1))
        return (g - g.mean()) / (g.std() + 1e-6)
    er, eh = edges(ref), edges(hs)
    best = max(range(512), key=lambda s: float((np.roll(eh, s, 1) * er).mean()))
    scores = sorted(((float((np.roll(eh, s, 1) * er).mean()), s) for s in range(512)), reverse=True)[:3]
    print('alignment: best shift', best, 'of 512 columns; top scores', [(round(a, 3), s) for a, s in scores])
    # refine at 2048 columns around it
    ref2 = cv2.resize(cv2.imread(ref_path, cv2.IMREAD_GRAYSCALE).astype(np.float32), (2048, 1024), interpolation=cv2.INTER_AREA)
    h2 = cv2.resize(h, (2048, 1024), interpolation=cv2.INTER_AREA)
    def edges2(a):
        a = a[160:864]
        g = np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0), cv2.Sobel(a, cv2.CV_32F, 0, 1))
        return (g - g.mean()) / (g.std() + 1e-6)
    e2r, e2h = edges2(ref2), edges2(h2)
    fine = max(range(best * 4 - 12, best * 4 + 13), key=lambda s: float((np.roll(e2h, s, 1) * e2r).mean()))
    print('refined shift', fine, 'of 2048 columns')
    return fine * 2

if __name__ == '__main__':
    dem, name, R_km, k = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    ref = sys.argv[sys.argv.index('--ref') + 1] if '--ref' in sys.argv else None
    h, left = heights(dem)
    print('DEM left edge', left, 'heights', float(np.nanmin(h)), float(np.nanmax(h)))
    if ref:
        h = np.roll(h, align(h, ref), 1)
    np.save(f'/tmp/{name}_h4k.npy', h) if '--keep' in sys.argv else None
    save(normals(h, R_km * 1000, k), f'../textures/{name}_normal.jpg', 90)
    h2 = cv2.resize(h, (2048, 1024), interpolation=cv2.INTER_AREA)
    save(normals(h2, R_km * 1000, k), f'../textures/{name}_normal_2k.jpg', 88)

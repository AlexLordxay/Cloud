# Справжній рельєф Чорногори (SRTM, NASA/USGS, суспільне надбання; AWS Terrain Tiles «skadi») у місцевих осях сцени -> work/quadrantids/dem/z.npy (крок 25 м, x −16…16 км, y −0,5…27 км)
import os, gzip, math, urllib.request, numpy as np
from scipy.ndimage import map_coordinates
LA, LO, A0 = 48.1866, 24.4250, 122.0      # точка огляду під Петросом; азимут осі +y; Говерла — аз. 117,8°, 6,3 км, 5,3° над обрієм
if __name__ == '__main__':
    W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'quadrantids', 'dem'); os.makedirs(W, exist_ok=True)
    def tile(n):
        p = os.path.join(W, n + '.hgt')
        if not os.path.exists(p): open(p, 'wb').write(gzip.decompress(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/skadi/{n[:3]}/{n}.hgt.gz', timeout=120).read()))
        return np.fromfile(p, '>i2').reshape(3601, 3601).astype(np.float32)
    A = np.vstack([np.hstack([tile('N48E024')[:, :-1], tile('N48E025')])[:-1], np.hstack([tile('N47E024')[:, :-1], tile('N47E025')])]); a = math.radians(A0); K = 6371000 * math.pi / 180
    X, Y = np.meshgrid(np.arange(-16000, 16001, 25.), np.arange(-500, 27001, 25.), indexing='ij'); E = X * math.cos(a) + Y * math.sin(a); N = -X * math.sin(a) + Y * math.cos(a)
    np.save(os.path.join(W, 'z.npy'), map_coordinates(A, [((49 - LA - N / K) * 3600).ravel(), ((LO - 24 + E / (K * math.cos(math.radians(LA)))) * 3600).ravel()], order=3, mode='nearest').reshape(X.shape).astype(np.float32)); print('DEM готовий')

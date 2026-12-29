# Справжній рельєф Чорногори (SRTM, NASA/USGS; AWS Terrain Tiles «skadi») у місцевих осях -> work/lastsunset/dem/z.npy (крок 25 м, x −24…24 км, y −1…46 км, висоти — м над морем)
#   Точка огляду 48,2693° пн. ш., 24,7094° сх. д.; вісь +y — азимут 231,9°, на Говерлу (19,7 км). 31.12.2026 о 16:19 там стоїть Сонце.
import os, gzip, math, urllib.request, numpy as np
from scipy.ndimage import map_coordinates
LA, LO, A0 = 48.26931, 24.70937, 231.9; W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'work', 'lastsunset', 'dem')
SITES = {'z': (48.26931, 24.70937, 231.9), 'dawn': (48.1600, 24.5003, 126.0)}      # друга — вершина Говерли; вісь +y — азимут сходу 1.01.2027
def make(name):
    LA, LO, A0 = SITES[name]
    def tile(n):
        p = os.path.join(W, n + '.hgt')
        if not os.path.exists(p): open(p, 'wb').write(gzip.decompress(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/skadi/{n[:3]}/{n}.hgt.gz', timeout=120).read()))
        return np.fromfile(p, '>i2').reshape(3601, 3601).astype(np.float32)
    A = np.vstack([np.hstack([tile(f'N{a}E023')[:, :-1], tile(f'N{a}E024')[:, :-1], tile(f'N{a}E025')])[:-1 if a > 47 else None] for a in (48, 47)]); a = math.radians(A0); K = 6371000 * math.pi / 180
    X, Y = np.meshgrid(np.arange(-24000, 24001, 25.), np.arange(-1000, 46001, 25.), indexing='ij'); E = X * math.cos(a) + Y * math.sin(a); N = -X * math.sin(a) + Y * math.cos(a)
    z = map_coordinates(A, [((49 - LA - N / K) * 3600).ravel(), ((LO - 23 + E / (K * math.cos(math.radians(LA - .06)))) * 3600).ravel()], order=3, mode='nearest').reshape(X.shape).astype(np.float32); np.save(os.path.join(W, name + '.npy'), z); print(name, 'висота в точці', z[960, 40]); i = np.unravel_index(np.where((np.abs(X) < 1500) & (np.abs(Y - 19700) < 1500), z, 0).argmax(), z.shape); print('вершина Говерли: x', X[i], 'y', Y[i], 'z', z[i], '| тут', z[960, 40])
if __name__ == '__main__': [make(n) for n in SITES if not os.path.exists(os.path.join(W, n + '.npy'))]

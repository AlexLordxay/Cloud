import sys, math, numpy as np, numba as nb, cv2
Z = np.load('work/lastsunset/dem/z.npy')
@nb.njit(parallel=True, fastmath=True)
def cast(Z, x0, y0, z0, yaw, pit, fov, w, h):
    o = np.zeros((h, w, 3), np.float32); k = h / 2 / math.tan(fov / 2)
    def H(x, y):
        a = (x + 24000) / 25; b = (y + 1000) / 25
        if a < 0 or b < 0 or a >= Z.shape[0] - 1 or b >= Z.shape[1] - 1: return -1e4
        i = int(a); j = int(b); u = a - i; v = b - j; return (Z[i, j] * (1 - v) + Z[i, j + 1] * v) * (1 - u) + (Z[i + 1, j] * (1 - v) + Z[i + 1, j + 1] * v) * u - (x * x + y * y) / 14646000
    for i in nb.prange(w):
        for j in range(h):
            X = (i + .5 - w / 2) / k; Y = -(j + .5 - h / 2) / k; dx = X; dy = math.cos(pit) - Y * math.sin(pit); dz = math.sin(pit) + Y * math.cos(pit); c, s = math.cos(yaw), math.sin(yaw); dx, dy = dx * c + dy * s, -dx * s + dy * c; n = math.hypot(dx, dy); dx /= n; dy /= n; dz /= n; t = 20.0; hit = False
            while t < 45000:
                zz = z0 + dz * t
                if zz < H(x0 + dx * t, y0 + dy * t): hit = True; break
                t *= 1.004; t += 2
            if hit: x = x0 + dx * t; y = y0 + dy * t; g = (H(x + 30, y) - H(x - 30, y)) / 60; q = (H(x, y + 30) - H(x, y - 30)) / 60; l = max(0.05, (.25 - g * .5 - q * -.3)); f = math.exp(-t / 16000); o[j, i, 0] = l * f + (1 - f) * .8; o[j, i, 1] = l * f + (1 - f) * .75; o[j, i, 2] = l * f + (1 - f) * .7
            else: o[j, i] = np.array([1, .9, .8], np.float32)
    return o
a = []
for x, y, up in ((0, 0, 4), (0, 0, 40), (-250, -80, 4), (300, 0, 4), (0, 150, 4)):
    z = Z[int((x + 24000) / 25), int((y + 1000) / 25)] + up; a.append(cast(Z, x, y, z, 0.0, math.radians(-6), math.radians(60), 360, 640)); print(x, y, z)
cv2.imwrite(sys.argv[1], np.clip(np.hstack(a), 0, 1) * 255)

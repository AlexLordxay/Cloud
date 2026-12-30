# Рівнопроміжна карта неба й снігу для відблисків у крижинках -> work/threesuns/env.npy
import os, sys, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE);
import cv2, nebo as N, tcam as T
w, h = 2048, 1024; lon = (np.arange(w) + .5) / w * 2 * np.pi - np.pi; lat = np.pi / 2 - (np.arange(h) + .5) / h * np.pi; D = np.stack([np.sin(lon)[None] * np.cos(lat)[:, None], np.cos(lon)[None] * np.cos(lat)[:, None], np.repeat(np.sin(lat)[:, None], w, 1)], -1).astype(np.float32)      # центр карти — +y
s, hl, g, an = N.heaven(None, 1.0, D); az, e = N.angles(D, T.YS); up = np.clip((e + .5) / 1.0, 0, 1)[..., None]; r = np.random.default_rng(2)
tr = 3.5 + 5.5 * N.noise(seed=12)[256, (np.arange(w) // 5) % 512].clip(-.6, 1.5)[None] + 2.0 * np.sin(np.arange(w) * .55)[None] ** 8; fr = np.clip((tr - e) / .5, 0, 1)[..., None] * np.clip((e + 6) / 1.5, 0, 1)[..., None] * (np.abs(az) > 7)[..., None]      # темна смуга лісу
# для крижинок зблизька: унизу — тінь долини (темно-синя), над обрієм — небо й Сонце; лід видно за відблисками, як на справжніх макрознімках
dn = np.clip(-e / 90, 0, 1)[..., None]; low = np.float32((.012, .022, .046)) * (1 - .55 * dn) + np.float32((.50, .30, .16)) * (1.3 * np.exp(-np.abs(az) / 30) * np.exp(-np.clip(-e, 0, 90) / 7.0))[..., None] + np.float32((.22, .33, .55)) * np.exp(-np.clip(-e, 0, 90) / 6.0)[..., None]
o = (s * 4.2 + hl * 2.5) * up + low * (1 - up); o = o * (1 - fr) + np.float32((.016, .026, .042)) * fr; sun = 420 * np.exp(-(an / .8) ** 4) + 6 / (1 + (an / 2.2) ** 2.4); o = o + (sun[..., None] * np.float32((1, .86, .66))) * (.02 + .98 * up)
np.save(os.path.join(N.K, 'env.npy'), o.astype(np.float32)); print(o.max(), o.mean())

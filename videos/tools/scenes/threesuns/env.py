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

# друга карта — для польоту крізь діамантовий пил (pyl): та сама долина, що в першій сцені, лише поза фокусом; сніг під ногами притінено, щоб лід було видно
import sceny as S
from nebo import E
q = o * 0; W_ = q[..., :1] * 0; base = s * 1.0 + hl * 1.0; low2 = np.float32((.10, .15, .27)) * np.exp(-np.clip(-np.degrees(lat), 0, 90) / 22.0)[:, None, None]; q0 = base * up + low2 * (1 - up)
for dy in (-42.0, 0.0, 42.0):
    im, c, *_r = S.valley(12.0, T.YS + dy, -4.0, 98.0, glint=0.0); X, Y, z = E.project(c, D.reshape(-1, 3)); X, Y, z = (v.reshape(h, w).astype(np.float32) for v in (X, Y, z)); r_ = cv2.remap(cv2.GaussianBlur(np.minimum(im, 6.0), (0, 0), 4), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); az0 = (np.degrees(lon) - T.YS + 180) % 360 - 180; cov = np.clip((41.0 - np.abs(az0)) / 5, 0, 1)[None] if dy else 1.0
    ww = np.clip((np.minimum(np.minimum(X, 1080 - X), np.minimum(Y, 1920 - Y)) - 4) / 120, 0, 1) * (z > 0) * cov * np.clip((np.degrees(lat)[:, None] + 46) / 6, 0, 1); ww = ww[..., None]; q = q + r_ * ww; W_ = W_ + ww
q = (q + q0 * .02) / (W_ + .02); q = q * np.minimum(W_, 1) + q0 * (1 - np.minimum(W_, 1)); el_ = np.degrees(lat)[:, None, None]; dk = np.clip((-3.0 - el_) / 10.0, 0, 1); q = q * (1 - .80 * dk) * (1 + dk * (np.float32((.62, .90, 1.42)) - 1))
R_ = 6; yy, xx = np.mgrid[-R_:R_ + 1, -R_:R_ + 1]; kr = np.clip(R_ + .5 - np.hypot(yy, xx), 0, 1); kr /= kr.sum(); q = np.maximum(cv2.filter2D(np.concatenate([q[:, -20:], q, q[:, :20]], 1).astype(np.float32), -1, kr.astype(np.float32))[:, 20:-20], 0); q = q + (2600 * np.exp(-(an / .42) ** 4))[..., None] * np.float32((1, .86, .66))
np.save(os.path.join(N.K, 'env_p.npy'), q.astype(np.float32)); print('env_p', q.max(), q.mean()); cv2.imwrite(os.path.join(N.K, 'env_p.jpg'), cv2.resize(E.to_u8(np.clip(q * 1.3 / (1 + q * .5), 0, 1) ** (1 / 2.2))[..., ::-1], (1400, 700), interpolation=3))
# третя — для однієї пластинки зблизька (odna): вона ж, а внизу — розмитий сніг у синій тіні з сонячними плямами
Z_ = np.maximum(-D[..., 2], .2); gx, gy = D[..., 0] / Z_, D[..., 1] / Z_; nz = lambda sd, k: cv2.remap(N.noise(seed=sd), ((gx * k + 255) % 511).astype(np.float32), ((gy * k + 255) % 511).astype(np.float32), cv2.INTER_LINEAR); a1, a2 = nz(8, 62.0), nz(9, 34.0); sn = np.float32((.026, .052, .108)) * (1 + .36 * np.clip(a1, -1.8, 2.2))[..., None] + np.float32((.050, .062, .088)) * (np.clip(a2 + .1, 0, 1.8) ** 1.3)[..., None]; mg = np.clip((-24 - el_) / 14, 0, 1); q3 = q * (1 - .50 * np.clip((-6 - el_) / 14, 0, 1)) * (1 - mg) + cv2.GaussianBlur(sn.astype(np.float32), (0, 0), 7) * mg
np.save(os.path.join(N.K, 'env_o.npy'), q3.astype(np.float32))

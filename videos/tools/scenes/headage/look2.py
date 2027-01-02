import sys; sys.path[:0] = ['scenes/threesuns', 'scenes/quadrantids']; import nebo as N, look, cv2, numpy as np; o = []
for p in sys.argv[2:]:
    a = cv2.resize(np.nan_to_num(look.rgba(p)[0]).astype(np.float32), (1080, 1920)); b = np.float32((.01, .015, .03)) * (1 - a[..., 3:]) + a[..., :3]; o.append(cv2.resize(N.E.to_u8(N.post(np.ascontiguousarray(b), 1.0))[..., ::-1], (540, 960), interpolation=3))
cv2.imwrite(sys.argv[1], np.hstack(o))

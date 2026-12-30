import os, sys, math, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pole as P; from pole import bl, V, R, bpy
P.base(24, 100, 700, 900); m = V.mats(); X, Y = np.meshgrid(np.linspace(-5, 13, 500), np.linspace(1, 19, 500), indexing='ij'); bl.mesh('t', np.stack([X, Y, P.near(X, Y)], -1).reshape(-1, 3), bl.grid_faces(500, 500), None, True, m.snow); P.people(m); R.stars(); bl.bg(.10, .18, .40, .30)
o, f, u, fv = P.HILL; d = P.dirv(122 + math.degrees(math.atan2(P.PX_ + .3, P.PY_)), 6.2); bl.S.render.image_settings.file_format = 'OPEN_EXR'; bl.setcam((0, 0, float(P.hz(0, 0)) + o[2]), tuple(d), u, 15); bl.S.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)

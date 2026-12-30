# Пагорб перед заходом: ті самі двоє, що й у «Зорі твого дня народження», проти Сонця (Blender/Cycles)
#   python3 scenes/threesuns/pahorb.py <spp> <res%> [sky|sun] -> work/threesuns/pah_{sky,sun}.exr
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HERE, *p)) for p in (('..', 'birthstar'), ('..', 'quadrantids'), ('..', 'newyear2027'), ('..', 'events2026', 'd3'), ('.',))]
import pole as P, tcam as T; from pole import bl, V, R, bpy, hz, near
K = os.path.join(HERE, '..', '..', 'work', 'threesuns')
def scene(spp, res):
    m = P.base(spp, res, T.PAH[3], T.PAH[4]); g = np.random.default_rng(17); m.green.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.085, .115, .110, 1)
    for x0, x1, y0, y1, nx, ny, f in ((-16, 20, -3, 40, 1500, 1700, near), (-110, 160, 39.8, 330, 800, 900, hz), (-110, -15.9, -3, 40.2, 300, 200, hz), (19.9, 160, -3, 40.2, 400, 200, hz)):
        X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny), indexing='ij'); bl.mesh('t', np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3), bl.grid_faces(nx, ny), None, True, m.snow)
    src = open(R.__file__).read(); a = src.index("    ys = 325 + 25500"); b = src.index("    V.height = hz; V.house"); code = src[a:b].replace('(240 + .52 * Y)', '(240 + 1.35 * Y)').replace('1200', '2200'); exec('if 1:\n' + code, {**vars(R), 'm': m, 'hz': R.hz}); far = bpy.data.materials['far']; out = next(n for n in far.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'); far.node_tree.links.new(far.node_tree.nodes['Principled BSDF'].outputs[0], out.inputs[0])
    HT = P.firs(m); TT = [V.spruce(220 + k, m.green, m.snow, m.trunk, 11.0, .97) for k in range(5)]; [setattr(q, 'location', (0, -9000, 0)) for q in TT]
    for i, (x, y, s) in enumerate(((-9.6, 13.5, .92), (-13.6, 19, 1.35), (-9.0, 27, .55), (-17, 26, 1.3), (33, 20.5, 1.25), (38, 27, 1.1), (30.5, 15.5, .72), (-3.8, 33, .30), (26.0, 34, .34))): V.inst(HT[i % 3], (x, y, float(hz(x, y)) - .12), s, g.uniform(0, 6.28))
    n = 0
    while n < 3000:
        y = 70 + 640 * g.random() ** 1.1; x = g.uniform(-.75, 1.7) * (26 + .8 * y); z = float(hz(x, y)); top = math.degrees(math.atan2(z + 13 - float(hz(0, 0)) - T.PZ, math.hypot(x, y))); yw = math.degrees(math.atan2(x, y))
        if V.fbm(np.float64(x / 34 + 3), np.float64(y / 40), 3, 9) < .47 or z < R.FOG - 60 or (top > 1.2 and -4 < yw < 52): n += .2; continue
        V.inst(TT[g.integers(5)], (x, y, z - .3), g.uniform(.6, 1.45), g.uniform(0, 6.28)); n += 1
    P.people(m); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; fl = bpy.data.materials.get('fl'); fl and setattr(fl.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 0)
if __name__ == '__main__':
    os.makedirs(K, exist_ok=True); scene(int(sys.argv[1]), int(sys.argv[2])); R.passes(); bl.setcam((0, 0, float(hz(0, 0)) + T.PZ), tuple(T.d(T.PAH[0], T.PAH[1])), (0, 0, 1), T.PAH[2])
    for n in sys.argv[3:] or ('sun', 'sky'):
        s = None
        if n == 'sky': bl.bg(1, 1, 1, 1.0)
        else: bl.bg(0, 0, 0, 0.0); s = bl.sun(tuple(T.d(T.PS, T.PE)), math.pi, (1, 1, 1), .6)
        R.shot(os.path.join(K, os.environ.get('LO', ''), f'pah_{n}.exr')); s and bpy.data.objects.remove(s); print('OK', n, flush=True)

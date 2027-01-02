# Космонавт над нічною Землею на світанку. З videos/tools: python3 scenes/spacecold/orbita.py bg | astro <spp> <res%> | comp <вихід.jpg>
import os, sys, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..', '..', 'work', 'spacecold'); F3 = np.float32; sys.path.insert(0, os.path.join(HERE, '..', 'lastsunset'))
UT, LA, LO, ALT, AZ, PT, FOV, ROLL = 24 + 4.70, 50.2, 24.5, 430, 119, -14.5, 50, -.10      # 1.01.2027, над Львівщиною, погляд на південний схід
def bg():
    import evening as V; from evening import E
    c = V.view(LA, LO, ALT, AZ, PT, FOV, ROLL); img, c, s, m = V.shot(c, UT, 0.0, night_k=1.9, lights=1.1, stars=.55); r = V.sun(img, c, s, m, 1.0, 1.1); o, f, rt, u = [np.asarray(v, float) for v in c[:4]]; n = lambda v: v / np.linalg.norm(v); f, rt, u = n(f), n(rt), n(u); S = np.array([s @ rt, s @ f, s @ u]); print('Сонце', r, S)
    N = 384; EN = np.zeros((N, 2 * N, 3), F3); a = (np.arange(2 * N) + .5) / (2 * N) * 2 * np.pi - np.pi; e = np.pi / 2 - (np.arange(N) + .5) / N * np.pi; A, B = np.meshgrid(a, e); D = np.stack([np.sin(A) * np.cos(B), np.cos(A) * np.cos(B), np.sin(B)], -1)      # у осях камери: x вправо, y вперед, z вгору; центр карти — +y
    for ax in range(3):
        for sg in (1, -1):
            q = np.zeros(3); q[ax] = sg; up = np.array([0, 0, 1.]) if ax != 2 else np.array([0, 1., 0]); ri = np.cross(q, up); up = np.cross(ri, q); w = lambda v: rt * v[0] + f * v[1] + u * v[2]; im = np.zeros((512, 512, 4), F3); g = lambda v: np.ascontiguousarray(np.asarray(v, float))
            V.k_ground(im, g(o), g(w(q)), g(w(ri)), g(w(up)), 256.0, g(s), V.TT(), V.mips('land'), V.mips('hgt'), V.mips('glow'), V.clouds(), 20.0, .52, .85, 1.9, .92, .075, .0016, .8)
            z = D @ q; M = z >= np.abs(D).max(-1) - 1e-9; zz = np.where(M, z, 1); x = np.clip((D @ ri) / zz * 256 + 256, 0, 511).astype(int); y = np.clip(256 - (D @ up) / zz * 256, 0, 511).astype(int); EN[M] = im[y, x, :3][M]
    np.savez(os.path.join(K, 'orb.npz'), img=img.astype(F3), env=np.clip(EN, 0, 30), S=S, fov=FOV); import cv2; cv2.imwrite(os.path.join(K, 'orb_bg.jpg'), E.to_u8(E.post(img.copy(), expo=1.15, bloom=.34, thr=.95, sat=1.1, vig=.25, grain=.0))[..., ::-1]); cv2.imwrite(os.path.join(K, 'orb_env.jpg'), np.clip(EN[..., ::-1], 0, 1) ** .45 * 255)
def dirs(N, M): a = (np.arange(M) + .5) / M * 2 * np.pi - np.pi; e = np.pi / 2 - (np.arange(N) + .5) / N * np.pi; A, B = np.meshgrid(a, e); return np.stack([np.sin(A) * np.cos(B), np.cos(A) * np.cos(B), np.sin(B)], -1)
def astro(spp, res, js='a0.json', pos=(.13, 2.20, -.67), rot=(-6, -4, 138), frost=.6):
    import astro as Q, bl, bpy; from mathutils import Euler
    z = np.load(os.path.join(K, 'orb.npz')); bl.init(spp, res); S = bl.S; S.cycles.max_bounces = 6; bl.setcam((0, 0, 0), (0, 1, 0), (0, 0, 1), float(z['fov'])); a = Q.load(os.path.join(K, js), frost); a.location = pos; a.rotation_mode = 'XYZ'; a.rotation_euler = Euler([math.radians(v) for v in rot])
    h, w, _ = z['env'].shape; im = bpy.data.images.new('env', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; px = np.ones((h, w, 4), F3); an = np.degrees(np.arccos(np.clip(dirs(h, w) @ z['S'], -1, 1)))[..., None]; px[..., :3] = (z['env'] + (2.6 * np.exp(-an / 9) + .34 * np.exp(-an / 34)) * F3((1, .66, .34)))[::-1]      # сяйво Сонця, розсіяне у склі; im.pixels.foreach_set(px.ravel()); N = S.world.node_tree; t = N.nodes.new('ShaderNodeTexEnvironment'); t.image = im; tc = N.nodes.new('ShaderNodeTexCoord'); mp = N.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('ER', -90)))); N.links.new(tc.outputs['Generated'], mp.inputs[0]); N.links.new(mp.outputs[0], t.inputs[0]); N.links.new(t.outputs[0], N.nodes['Background'].inputs[0]); N.nodes['Background'].inputs[1].default_value = 2.2
    bl.sun(tuple(z['S']), 60.0, (1, .80, .58), .53)
    def area(p, t_, e, s, col): l = bpy.data.lights.new('f', 'AREA'); l.energy = e; l.size = s; l.color = col; o = bpy.data.objects.new('f', l); o.location = p; S.collection.objects.link(o); from mathutils import Vector; o.rotation_euler = (Vector(p) - Vector(t_)).to_track_quat('Z', 'Y').to_euler(); o.visible_glossy = False
    area((-2.2, -.6, 1.2), (0, 2.0, 0), 24, 1.6, (.62, .78, 1)); area((1.6, .2, -2.2), (0, 2, 0), 12, 2.5, (.45, .62, 1))      # м'яке підсвічування, як від станції, й відсвіт Землі
    S.render.filepath = os.path.join(K, 'orb_astro.exr'); bpy.ops.render.render(write_still=True)
def comp(out):
    import evening as V, cv2, OpenEXR; from evening import E
    z = np.load(os.path.join(K, 'orb.npz')); ch = OpenEXR.File(os.path.join(K, 'orb_astro.exr')).channels(); a = np.asarray((ch.get('RGBA') or ch[list(ch)[0]]).pixels).astype(F3); a = cv2.resize(a, (V.W, V.H), interpolation=cv2.INTER_CUBIC); im = z['img'] * (1 - np.clip(a[..., 3:], 0, 1)) + a[..., :3]
    cv2.imwrite(out, E.to_u8(E.post(im.astype(F3), seed=1, expo=1.15, bloom=.34, thr=.95, sat=1.08, vig=.25, grain=.006))[..., ::-1], [1, 94])
if __name__ == '__main__': c = sys.argv[1]; bg() if c == 'bg' else astro(int(sys.argv[2]), int(sys.argv[3])) if c == 'astro' else comp(sys.argv[2])

# «Бетельгейзе» — render a ground plate's light passes to work/betelgeuse/plate_<name>.npz
#   python3 plate.py <name> <W> <H> <ss>
# Passes (linear, so a frame can mix them with any brightness): A — the night (or day) without the supernova,
# B — the supernova's light alone per unit intensity, C — the Moon's light alone (plate 'moon').
# Real skies for central Ukraine (50.45° N), PyEphem for the Sun and the Moon.
import sys, time
import ephem
from scenes_ground import *
import scenes_ground as SG

def sky_body(date, which):
    # ENU unit vector of the Sun or the Moon, the Moon's phase (0–1) and position angle helpers
    y, mo, d, h = date
    o = ephem.Observer(); o.lat = str(LAT); o.lon = str(LON)
    o.date = ephem.Date(f'{y}/{mo}/{d}') + (h - 2.0) / 24.0
    b = ephem.Sun(o) if which == 'sun' else ephem.Moon(o)
    alt, az = float(b.alt), float(b.az)
    v = np.array([math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt)])
    return v, (b.phase / 100.0 if which == 'moon' else 1.0)

def _moon_trees():
    T = []
    for az, d, h in [(162, 17, 12.5), (168, 26, 15.0), (191, 16, 11.0), (197, 24, 14.0), (180, 35, 15.5), (156, 30, 16.0), (205, 30, 16.5)]:
        a = math.radians(az); T.append([math.sin(a) * d, math.cos(a) * d, -0.25, h, 0.24 * h + 0.4, 11.0 + az, 1.1])
    return np.array(T, np.float64)

PLATES = {
    # the clearing on 12 Jan 2027, 19:00 (Betelgeuse alt 30°, az 117°); camera low, looking ESE
    'hook': dict(date=(2027, 1, 12, 19.0), cam=[0, 0, 1.3], az=121, pitch=19, fov=74, rot=-34, path=-24),
    # 16 Feb 2027, 20:00: a waxing gibbous Moon (76 %) 20° above Betelgeuse, both high in the south
    'moon': dict(date=(2027, 2, 16, 20.0), cam=[0, 0, 1.3], az=176, pitch=42, fov=66, trees='moon', path=None, moon=True),
    # 5 Mar 2027, 16:00: Betelgeuse 33° up in the ESE, the Sun low in the WSW behind the camera
    'day': dict(date=(2027, 3, 5, 16.0), cam=[0, 0, 1.4], az=123, pitch=14, fov=74, rot=-36, path=-26, day=True),
    # 12 Jan 2027, 22:00: Orion high in the south, upright — Betelgeuse at its upper left ("this winter, every evening")
    'now': dict(date=(2027, 1, 12, 22.0), cam=[0, 0, 1.3], az=172, pitch=27, fov=66, rot=16, path=-80),
    # the same night as 'hook', from a drone 6 m up behind the trees: their shadows across the clearing
    'shadows': dict(date=(2027, 1, 12, 19.0), cam=[-9.0, 2.0, 6.0], az=118, pitch=-17, fov=68, rot=-34, path=-24),
}

if __name__ == '__main__':
    name, W, H, ss = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    p = PLATES[name]
    M = enu_basis(lst_deg(*p['date']))
    L = to_enu(M, BETEL_V)
    fw, rt, up = look_dir(dir_az(p['az'], p['pitch']), p.get('roll', 0.0))
    if p.get('path') is None:
        SG.PATH[3] = 0.0
    else:
        SG.PATH[2] = math.radians(p['path'])
    trees = _moon_trees() if p.get('trees') == 'moon' else rotated(TREES, p['rot'])
    t0 = time.time()
    extra = {}
    if p.get('day'):
        sun, _ = sky_body(p['date'], 'sun')
        A, mask, depth = ground_frame(p['cam'], fw, rt, up, p['fov'], W, H, ss, M, sun, 1.0, 0.0, day=True, sun=sun, mw=0.0,
                                      amb=(0.30, 0.42, 0.70), lc=(1.0, 0.86, 0.70), trees=trees)
        B = np.zeros_like(A); extra['sun'] = sun
    else:
        A, B, mask, depth = passes(p['cam'], fw, rt, up, p['fov'], W, H, ss, M, L, trees, scatter=1.1)
        if p.get('moon'):
            mv, ph = sky_body(p['date'], 'moon'); sv, _ = sky_body(p['date'], 'sun')
            C, _m, _d = ground_frame(p['cam'], fw, rt, up, p['fov'], W, H, ss, M, mv, 1.0, 1.1, mw=0.0, amb=(0, 0, 0),
                                     lc=(1.0, 0.93, 0.84), trees=trees, base=0.0)
            extra.update(C=C, moon=mv, moon_phase=ph, sun=sv)
    np.savez_compressed(f'{WK}/plate_{name}.npz', A=A, B=B, mask=mask, depth=depth, M=M, fw=fw, rt=rt, up=up,
                        fov=p['fov'], L=L, **extra)
    print(name, W, H, ss, 'done', round(time.time() - t0), 's')

# tin_k.py = lastsunset/evening.py з іншими картами (Африка) і місячною тінню в повітрі, на землі й на хмарах
import os; HERE = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(HERE, '..', 'lastsunset', 'evening.py')).read()
def R(a, b, n=1): global s; assert a in s, a; s = s.replace(a, b) if n == 0 else s.replace(a, b, n)
R("LO0, LO1, LA0, LA1 = 0.0, 60.0, 30.0, 70.0", "LO0, LO1, LA0, LA1 = 0.0, 60.0, 0.0, 50.0"); R("'work', 'lastsunset')", "'work', 'samesize')"); R("os.path.join(K, f'{n}{i}.npy')", "os.path.join(K, f't_{n}{i}.npy')"); R(".463", ".926", 0); R("max(fp, .9) * 1.2", "max(fp, 1.4) * 1.2"); R("'cld.npy'", "'t_cld.npy'")
R("@nb.njit(parallel=True, fastmath=True, cache=True)\ndef k_ground(", '''@nb.njit(inline='always', fastmath=True)
def ecl(x, y, z, me):
    """частка сонячного світла в точці (1 — без затемнення, 0 — повна тінь); me — Місяць, вісь тіні, відстань Сонце–Місяць"""
    dx = x - me[0]; dy = y - me[1]; dz = z - me[2]; L = dx * me[3] + dy * me[4] + dz * me[5]
    if L < 0: return 1.0
    rx = dx - L * me[3]; ry = dy - L * me[4]; rz = dz - L * me[5]; rho = math.sqrt(rx * rx + ry * ry + rz * rz); ru = 1737.4 - L * (695700.0 - 1737.4) / me[6]; rp = 1737.4 + L * (695700.0 + 1737.4) / me[6]; q = (rho - ru) / (rp - ru)
    if q >= 1: return 1.0
    if q <= 0: return .0004
    return max(.0004, 1 - (2 / math.pi) * (math.acos(q) - q * math.sqrt(1 - q * q)))
@nb.njit(parallel=True, fastmath=True, cache=True)
def k_ground(''')
R("tw_k, ml, fog_k):", "tw_k, ml, fog_k, me):"); R("l0, l1, l2 = lut(T, hq, ms)", "l0, l1, l2 = lut(T, hq, ms); ef = ecl(qx, qy, qz, me); l0 *= ef; l1 *= ef; l2 *= ef"); R("tw = tw_k * math.exp", "tw = (.04 + .96 * ef) * tw_k * math.exp"); R("l0, l1, l2 = lut(T, hh, mu); alb", "l0, l1, l2 = lut(T, hh, mu); eg = ecl(px, py, pz, me); l0 *= eg; l1 *= eg; l2 *= eg; alb"); R("am *= min(1.6, max(.5, slp))", "am *= min(1.6, max(.5, slp)) * (.03 + .97 * eg)"); R("h0, h1, h2 = lut(T, HC, mc)", "h0, h1, h2 = lut(T, HC, mc); ek = ecl(kx, ky, kz, me); h0 *= ek; h1 *= ek; h2 *= ek"); R("ac = tw_k *", "ac = (.03 + .97 * ek) * tw_k *")
R("def shot(c, ut, t=0.0, **kw):", "def shot(c, ut, me, t=0.0, **kw):"); R("s, g = sun_dir(ut); img = np.zeros((H, W, 4), F3)\n    if stars", "s, g = me[7]; img = np.zeros((H, W, 4), F3)\n    if stars"); R("'ml', 'fog_k')]); m = img[..., 3]", "'ml', 'fog_k')], a(me[:7])); m = img[..., 3]"); R("; city(o, c, s, lights * q['expo'] * 1.7, t, m); return o, c, s, m", "; return o, c, s, m")
s = "# ЗГЕНЕРОВАНО gen_tin.py — не правити\n" + s; open(os.path.join(HERE, 'tin_k.py'), 'w').write(s); print('tin_k.py')

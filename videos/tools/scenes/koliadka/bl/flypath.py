# «Колядка» — the doves' flight for «Спустімо ж ми ся на дно до моря»: from the limb where they sat (sea.py, shot
# 'doves') down to the sea in front of the low camera, and into it. Shared by the Blender render (bl/sea.py 'flyanim')
# and the compositor (splashes, rings). Time t is local to the shot (0 = 34.6 s of the song). Blender coordinates.
import math
import numpy as np

CAM = np.array([-6.0, -24.0, 1.3])                    # the low camera by the water, looking up at the tree
SPOTS = [np.array([-12.8, -6.52, 8.24]), np.array([-13.1, -6.68, 8.28]), np.array([-13.4, -6.84, 8.31])]
ENTRY = [np.array([-8.6, -16.2, 0.0]), np.array([-6.0, -17.4, 0.0]), np.array([-9.9, -18.3, 0.0])]
START = [0.25, 0.55, 0.9]
DIVE = [5.7, 6.2, 6.8]

def sm(a, b, x): x = min(1.0, max(0.0, (x - a) / (b - a))); return x * x * (3 - 2 * x)

def bez(p, u):
    a, b, c, d = p
    return (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * d

def ctrl(k):
    p0 = SPOTS[k] + np.array([0, 0, .1]); e = ENTRY[k]
    return (p0, p0 + np.array([1.2 + .3 * k, -2.0, 1.6 - .3 * k]), e + np.array([-.5 + .35 * k, 2.4, 7.2]), e)   # the end: a steep plunge, ~70°

def state(k, t):
    """(pos, vel, bank, flap, sweep, fold, visible) of dove k at time t"""
    s0, s1 = START[k], DIVE[k]
    if t < s0:
        return SPOTS[k] + np.array([0, 0, .097]), np.array([.3, -1, 0.]), 0.0, 0.0, 0.0, 1.0, True
    if t > s1:                                     # through the surface without stopping (the sea hides it), then gone
        P = ctrl(k); du = .003; ve = (bez(P, 1.0) - bez(P, 1 - du)) / du * (1.6 / (s1 - s0))
        return ENTRY[k] + ve * (t - s1), ve, 0.0, 0.0, .5, 1.0, t < s1 + .35
    # progress along the path: a quick start, a long glide, accelerating into the dive
    x = (t - s0) / (s1 - s0)
    u = min(1.0, x ** 1.6)                                       # (speeding up into the plunge)
    P = ctrl(k)
    pos = bez(P, u)
    du = .003; vel = (bez(P, min(1, u + du)) - bez(P, max(0, u - du))) / (2 * du) * (1 / (s1 - s0))
    # wings: hard beats to take off, then a glide with slow beats, raised to brake, then folded for the dive
    tt = t - s0
    if tt < 1.3: flap = .95 * math.sin(tt * 2 * math.pi * 6.5) + .15
    else:
        beat = .5 * (1 - sm(1.3, 1.8, tt)) + .38 * (.5 + .5 * math.sin(tt * 1.3 + k))
        flap = .25 + beat * math.sin(tt * 2 * math.pi * (3.6 + .4 * k))
    fold = sm(s1 - .85, s1 - .4, t)                               # like a gannet: wings swept right back, then in
    sweep = .15 + .35 * sm(s1 - 1.3, s1 - .7, t)
    bank = .35 * math.sin(tt * .9 + k * 1.7) * (1 - sm(s1 - 1.4, s1 - .8, t))   # level before the plunge, no roll
    return pos, vel, bank, flap, sweep, fold, True

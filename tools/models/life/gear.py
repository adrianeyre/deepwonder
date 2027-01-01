"""Models of issue #362: gear for science and for diving. S maps each one to the function that makes it, and UNIT says which side is 1 long.

Everything here is written in true metres. `kit(...).make(...)` turns it into the size of the other models. The tank, the jacket and the
regulator share one set of axes (the tank stands on 0, 0, 0 and the diver looks to +Y), so that they fit together on the Boat."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body
from life.parts import *

PI = math.pi
S, UNIT = {}, {}
ALONG, UP = (-PI / 2, 0, 0), (0, 0, 0)  # how a turned shape lies: its height towards +Y, or towards +Z
SIDE = (0, PI / 2, 0)  # its height towards +X


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


class Kit(Body):
    """A Body in metres. size: how long the finished model is on its unit side, in metres."""

    def make(self, name, large=False, rough=.55, bump=.35, paint=None, voxel=.004, soft=2, glow=None, relief=None):
        P = np.concatenate([q['P'].reshape(-1, 3) for q in self.hard.parts] + [q['v'] for q in self.pieces]); lo, hi = P.min(0), P.max(0); d = hi - lo
        size = {'x': d[0], 'y': d[1], 'z': d[2], 'max': d.max()}[UNIT[name]]; k = 1 / size; self.k = k
        for q in self.hard.parts: q['P'] = np.asarray(q['P'], float) * k
        for q in self.pieces:
            for e in 'vCwh': q[e] = q[e] * k
        print(f'BOX {name} size {size:.4f} middle {((lo + hi) / 2).round(4).tolist()} sides {d.round(3).tolist()}', flush=True)
        import json, os
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../.cache/gear-box'); os.makedirs(f, exist_ok=True)
        json.dump(dict(size=size, middle=((lo + hi) / 2).tolist(), sides=d.tolist()), open(f'{f}/{name}.json', 'w'))
        return thing(self, name, large, rough, bump, paint, relief, voxel, soft, glow)

    def real(self, f): return lambda p, u, v: f(p / self.k, u, v)  # paint that wants metres


def box(b, c, size, paint, turn=(0, 0, 0), bump=None, bevel=.08, taper=(1, 1), glow=None):
    """Like the box of parts.py, but its flat ends are strips, not fans round one point: the simplifier can lose a fan."""
    x, y, z = np.array(size, float) / 2; r = min(x, y, z) * bevel * 2; M = turned(*turn); c = np.array(c, float)
    ring = [(sx * (x - r) + r * math.cos(a0 + a), sy * (y - r) + r * math.sin(a0 + a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI)) for a in (0, PI / 4, PI / 2)]
    ring = np.array(ring + ring[:1]); rows = []
    for k, h in ((1, -z), (.3, -z + r * .3), (0, -z + r), (0, z - r), (.3, z - r * .3), (1, z)):
        t = (h / z + 1) / 2; rows.append(np.column_stack([ring * (1 - k * r / np.array([x, y])) * (1 + (np.array(taper) - 1) * t), np.full(13, h)]))
    grid(b, np.stack(rows, 1) @ M.T + c, paint, bump, glow)
    for q in (rows[0], rows[-1]): grid(b, np.stack([q[:6], q[11:5:-1]], 1) @ M.T + c, paint, bump, glow, share=.03)
    return b


_grid = grid


def grid(b, P, paint, bump=None, glow=None, share=.05):
    """Like the grid of parts.py, but a round end that is nearly flat is closed with strips from side to side, not with a fan round one point: the simplifier can lose a fan."""
    P = np.asarray(P, float); n, m = P.shape[:2]; lo, hi = 0, m
    flat = lambda pole, rim: np.ptp(P[:, pole], axis=0).max() < 1e-9 and np.ptp(P[[0, -1], rim], axis=0).max() < 1e-9 and np.linalg.norm(P[0, pole] - P[:-1, rim].mean(0)) < .2 * np.linalg.norm(P[:-1, rim] - P[:-1, rim].mean(0), axis=1).max()
    if m > 3 and n > 6 and flat(0, 1): lo = 1
    if m > 3 and n > 6 and flat(m - 1, m - 2): hi = m - 1
    if (lo, hi) == (0, m): return _grid(b, P, paint, bump, glow, share)
    at = lambda f, v0, v1: f and (lambda p, u, v: f(p, u, v0 + v * (v1 - v0)))
    a, e = lo / (m - 1), (hi - 1) / (m - 1); _grid(b, P[:, lo:hi], at(paint, a, e), at(bump, a, e), at(glow, a, e), share)
    for on, rim, v in ((lo > 0, 1, a * .5), (hi < m, m - 2, (e + 1) / 2)):
        if on: q = P[:-1, rim]; k = len(q) // 2 + 1; _grid(b, np.stack([q[:k], q[-np.arange(k) % len(q)]], 1), at(paint, v, v), at(bump, v, v), at(glow, v, v), min(share, .03))
    return b


def _with_grid(f):  # the shapes of parts.py, made with the grid above
    import types
    return types.FunctionType(f.__code__, {**f.__globals__, 'grid': grid}, f.__name__, f.__defaults__, f.__closure__)


lathe, rod, ring = _with_grid(lathe), _with_grid(rod), _with_grid(ring)


# --- shapes -------------------------------------------------------------------------------------------
def smooth(pts, n=40, closed=False):
    """A flowing line through points (Catmull-Rom), for hoses, ropes and wires."""
    q = np.array(pts, float); q = np.concatenate([q[-1:], q, q[:2]]) if closed else np.concatenate([[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]]); m = len(q) - 3; out = []
    for t in np.linspace(0, m, n):
        i = min(int(t), m - 1); u = t - i; a, b, c, d = q[i:i + 4]; out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u**3))
    return np.array(out)


def bent(pts, r=.05, closed=False, n=5):
    """Straight pieces with rounded corners, for frames of pipe."""
    q = np.array(pts, float); m = len(q); out = [] if closed else [q[0]]
    for i in range(m) if closed else range(1, m - 1):
        a, b, c = q[i - 1], q[i], q[(i + 1) % m]; la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b); s = b + (a - b) / la * min(r, la * .45); e = b + (c - b) / lc * min(r, lc * .45)
        for t in np.linspace(0, 1, n): out.append((1 - t)**2 * s + 2 * t * (1 - t) * b + t * t * e)
    if closed: out.append(out[0])
    else: out.append(q[-1])
    return np.array(out)


def pipe(b, C, r, paint, n=8, flat=1., up=None, bump=None, glow=None, wide=None):
    """A round bar, hose or strap along points, with closed ends. r: one radius, or one for each point. flat: how thick it is across `up`, compared with its width. wide: the way that the width of a strap faces, in place of `up`."""
    C = np.asarray(C, float); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; R = np.broadcast_to(np.asarray(r, float), (len(C),)); X = np.zeros_like(C)
    ref = np.array(up, float) if up is not None else np.eye(3)[np.argmin(np.abs(T[0]))]
    for i in range(len(C)):
        x = np.array(wide, float) - T[i] * (T[i] @ np.array(wide, float)) if wide is not None else np.cross(T[i], ref if i == 0 or up is not None else np.cross(X[i - 1], T[i - 1])); l = np.linalg.norm(x)
        X[i] = x / l if l > 1e-6 else X[i - 1]
        if i and X[i] @ X[i - 1] < 0: X[i] *= -1
    Y = np.cross(X, T); a = np.linspace(0, 2 * PI, n + 1); P = C[None] + np.cos(a)[:, None, None] * X[None] * R[None, :, None] + np.sin(a)[:, None, None] * Y[None] * (R * flat)[None, :, None]
    P = np.concatenate([np.broadcast_to(C[:1], (n + 1, 1, 3)), P, np.broadcast_to(C[-1:], (n + 1, 1, 3))], 1); return grid(b, P, paint, bump, glow)


def rods(b, pairs, r, paint, n=8):
    for a, e in pairs: rod(b, a, e, r, paint, n=n)


def flatplate(b, outline, thick, paint, at=(0, 0, 0), turn=(0, 0, 0), bump=None):
    """A flat plate with any outline that can be seen from its middle: [(x, y), ...]."""
    q = np.array(outline + outline[:1], float); c = q[:-1].mean(0); rows = [np.column_stack([c + (q - c) * k, np.full(len(q), z)]) for k, z in ((0, -thick / 2), (.5, -thick / 2), (.985, -thick / 2), (1, -thick * .3), (1, thick * .3), (.985, thick / 2), (.5, thick / 2), (0, thick / 2))]
    return grid(b, np.stack(rows, 1) @ turned(*turn).T + np.array(at, float), paint, bump)


def disc(r, n=24): return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * PI, n, endpoint=False)]


def bottle(b, c, r, h, paint, turn=UP, cap=None, n=20, round_=.35):
    """A closed cylinder with rounded shoulders: a pressure housing. c: the middle of its foot."""
    q = [(0, 0), (r * .8, 0), (r, r * round_), (r, r * round_ + 1e-4), (r, h - r * round_), (r, h - r * round_ + 1e-4), (r * .8, h), (0, h)]; lathe(b, c, q, paint, turn, n)
    if cap:
        for z in (r * .5, h - r * .9): lathe(b, np.array(c, float) + turned(*turn) @ [0, 0, z], [(r * 1.06, 0), (r * 1.08, r * .1), (r * 1.08, r * .3), (r * 1.06, r * .4)], cap, turn, n)


def screw(b, c, R, paint, turn=ALONG, blades=3, hub=.25, pitch=.6, ringed=None, width=.5):
    """A propeller, with a ring round it if `ringed` is a paint. It turns round the axis that `turn` gives."""
    M = turned(*turn); c = np.array(c, float); lathe(b, c, [(0, -R * .25), (R * hub * .7, -R * .2), (R * hub, 0), (R * hub, R * .25), (0, R * .35)], paint, turn, 14)
    for i in range(blades):
        a0 = 2 * PI * i / blades; u = np.linspace(-1, 1, 7)[:, None]; k = np.linspace(hub * .8, .95, 8)[None]; w = width * np.sin(np.clip((k - .02), 0, 1) * PI)**.5 * .75 + .1; tw = pitch * (1.25 - k * .8)
        ang = a0 + u * w * np.cos(tw); z = u * w * np.sin(tw) * k * R; P = np.stack([np.cos(ang) * k * R, np.sin(ang) * k * R, z], -1); d = np.array([0, 0, R * .012]); grid(b, np.concatenate([P + d, P[::-1] - d]) @ M.T + c, paint)
    if ringed: lathe(b, c, [(R, -R * .3), (R * 1.03, -R * .34), (R * 1.12, -R * .1), (R * 1.08, R * .32), (R * 1.0, R * .34), (R, -R * .3)], ringed, turn, 30)


def lamp(b, c, r, h, paint, turn, lit='#fff6dc', n=16):
    """A light that shines along its height."""
    bottle(b, c, r, h, paint, turn, n=n); L = hexc(lit); M = turned(*turn); lathe(b, np.array(c, float) + M @ [0, 0, h], [(r * .82, .0005), (r * .82, r * .12), (r * .5, r * .16), (0, r * .17)], lambda p, u, v: np.broadcast_to(L, p.shape), turn, n, glow=lambda p, u, v: np.broadcast_to(L * .9, p.shape))


def lens(b, c, r, paint, turn, n=18, tint='#0b1820'):
    """A glass port with a dark eye."""
    T = hexc(tint); lathe(b, c, [(r * 1.22, 0), (r * 1.25, r * .1), (r * 1.2, r * .3), (r, r * .32), (r * .98, r * .2)], paint, turn, n)
    lathe(b, c, [(r, r * .18), (r * .8, r * .26), (r * .45, r * .33), (0, r * .36)], lambda p, u, v: mix(np.broadcast_to(T, p.shape), hexc('#6f95a8'), sstep(.55, .72, np.sin(u * 2 * PI + .6)) * sstep(.1, .3, v) * (1 - sstep(.45, .6, v)) * .8), turn, n)


def net(colour, back, across=40, along=60, line=.22):
    """Paint for netting. The gaps cannot be seen through, so they take the colour of the water behind."""
    C, B = hexc(colour), hexc(back)
    def f(p, u, v): g = np.minimum(np.abs((u * across) % 1 - .5), np.abs((v * along) % 1 - .5)) * 2; return mix(np.broadcast_to(C, p.shape), B, sstep(line, line + .15, g)) * (.88 + .24 * fbm(p, 20))[..., None]
    return f


def grown(base, weed='#5d6b3a', line=0., soft=.1, axis=2, scale=9):
    """Paint with weed and slime below a line (in metres, on a Kit): use it with b.real()."""
    W = hexc(weed)
    def f(p, u, v): return mix(base(p, u, v), W * (.7 + .6 * fbm(p, scale * 3, 4))[..., None], sstep(line + soft, line - soft, p[..., axis] + (fbm(p, scale, 7) - .5) * soft * 3) * sstep(.25, .6, fbm(p, scale, 9)))
    return f


STEEL, ALU, BLACK, DARK = '#8d9396', '#b9bfc2', '#17191b', '#2b2f33'
steel, alu, black, dark = dull('#777d80', '#5b5f60', .25, dark=.15), dull('#959b9e', '#747b7e', .25, dark=.12), dull(BLACK, '#2c2f31', .3, dark=.15), dull(DARK, '#41464a', .3, dark=.12)
yellow, orange, white, chrome, rubber = dull('#e3ab10', '#c08f12', .12, dark=.1), dull('#e2571a', '#b8481a', .12, dark=.1), dull('#dfe2df', '#b9beba', .15, dark=.1), dull('#a3a9ac', '#767e82', .3, dark=.1), dull('#141517', '#232527', .3, dark=.2)
rust, zinc, wire = dull('#8a4a2a', '#4f3020', .5, dark=.35), dull('#a9afb0', '#7d8383', .35, dark=.2), dull('#4a4f52', '#2f3335', .4)


# --- science gear ---------------------------------------------------------------------------------------
@life('remotely-operated-vehicle')
def _():
    # A deep-diving science vehicle, 3.2 m long: a pale block of buoyant foam over an open frame, lights on swinging arms, two robot arms and a cable up to the ship.
    b = Kit(); foam = dull('#d9dcd6', '#b4b8b0', .2, dark=.12); red = dull('#c7431f', '#9a3a20', .2)
    box(b, (0, -.12, 2.08), (1.92, 2.75, .62), foam, bevel=.28, taper=(.95, .97)); box(b, (0, -.12, 1.79), (1.93, 2.72, .07), red, bevel=.2)
    for sg in (1, -1):
        box(b, (sg * .8, -.35, 1.42), (.32, 1.7, .75), foam, bevel=.2); lathe(b, (sg * .5, -.65, 2.386), [(.25, 0), (.27, .012), (.23, .02), (.21, 0), (.19, -.1)], dark, UP, 26); screw(b, (sg * .5, -.65, 2.36), .19, black, UP, 4)
        lathe(b, (sg * .5, .55, 2.386), [(.17, 0), (.18, .012), (.15, .02), (0, .01)], dark, UP, 22)
        pipe(b, bent([(sg * .92, 1.2, .06), (sg * .92, -1.35, .06), (sg * .92, -1.35, 1.75)], .12), .045, black, 8); pipe(b, bent([(sg * .92, 1.2, .06), (sg * .92, 1.28, .3), (sg * .92, 1.05, .62)], .1), .045, black, 8)
        rods(b, [((sg * .92, y, .06), (sg * .92, y, 1.75)) for y in (-.7, .2, .85)] + [((sg * .92, -1.35, .62), (sg * .92, 1.05, .62)), ((sg * .92, -1.35, 1.1), (sg * .92, -.7, 1.75)), ((sg * .3, -1.3, .1), (sg * .3, 1.2, .1))], .032, alu)
    rods(b, [((-.92, y, z), (.92, y, z)) for y, z in ((-1.35, .06), (-1.35, .62), (-.7, .62), (.2, .62), (1.05, .62), (1.2, .06), (.85, 1.6), (-1.35, 1.72))], .03, alu); box(b, (0, -.1, .64), (1.78, 2.2, .025), dark)
    # Inside the frame: oil tank, valves, bottles with the electronics, and bundles of hoses.
    for x, y, z, r, h, q in ((-.55, -.95, .85, .15, .95, dark), (-.2, -.95, .85, .13, .9, alu), (.2, -.9, .87, .17, 1., alu), (.58, -.95, .83, .13, .9, chrome), (-.45, -.3, 1.25, .12, .9, chrome), (.4, -.35, 1.25, .13, .85, dark)): bottle(b, (x, y, z), r, h, q, ALONG, cap=black)
    box(b, (-.42, -.95, 1.35), (.5, .5, .42), dark); box(b, (.42, -1., 1.35), (.42, .4, .4), dull('#3d4a57', '#59646e', .3)); box(b, (0, .45, .83), (.8, .4, .32), alu); box(b, (0, -.1, .34), (1.2, .8, .3), dark)
    for i in range(9): x = -.6 + i * .15; pipe(b, smooth([(x, -.6, 1.05), (x * .8, -.1, 1.55 + .06 * (i % 3)), (x * .9, .35, 1.0), (x, .8, .8 + .05 * (i % 2))], 18), .014, [black, dull('#a03a22'), dull('#2a4d7a')][i % 3], 6)
    for sg in (1, -1): screw(b, (sg * .55, -1.55, 1.15), .2, black, (PI / 2, 0, -sg * .5), 4, ringed=dark); rod(b, (sg * .55, -1.3, 1.15), (sg * .55, -1.45, 1.15), .09, dark)
    # The front: cameras, light arms, a drawer for what it collects, and the arms.
    box(b, (0, 1.22, .3), (1.15, .75, .26), dull('#c9ccc8', '#8e938f', .25)); box(b, (0, 1.24, .43), (1.02, .62, .02), black)
    for x in (-.34, 0, .34): bottle(b, (x, 1.42, .43), .1, .16, dull('#d8d9d2'), UP, n=14)
    for x, z, r, h in ((0, 1.32, .13, .42), (-.34, 1.5, .07, .28), (.34, 1.5, .07, .28), (.3, 1.18, .055, .22)): bottle(b, (x, .92, z), r, h, dark, ALONG, cap=chrome); lens(b, (x, .92 + h, z), r * .78, chrome, ALONG)
    rods(b, [((x, .85, z), (x, 1.0, z)) for x, z in ((0, 1.52), (-.34, 1.6), (.34, 1.6), (.3, 1.3))], .03, alu)
    for sg in (1, -1):
        e = np.array([sg * 1.25, 1.55, 1.95]); rod(b, (sg * .8, 1.1, 1.95), e, .035, black)
        for k, (dx, dz) in enumerate(((-.12, .09), (.08, .09), (-.12, -.09), (.08, -.09))): lamp(b, e + [dx * 1. - sg * .02, -.05, dz], .075, .16, black, (-PI / 2 - .1, 0, 0))
        rod(b, e + [-.16, 0, 0], e + [.12, 0, 0], .025, alu); lamp(b, (sg * .72, 1.12, 1.56), .07, .15, black, (-PI / 2 - .15, 0, 0)); rod(b, (sg * .72, 1.0, 1.72), (sg * .72, 1.18, 1.58), .02, alu)
        q = [np.array(v) * [sg, 1, 1] for v in ((.72, .95, .72), (.8, 1.12, 1.02), (.74, 1.5, 1.12), (.5, 1.78, .84), (.42, 1.86, .74))]; ti = dull('#777d80', '#54595b', .3)
        for (p0, p1), r in zip(zip(q, q[1:]), (.085, .065, .05, .035)): rod(b, p0, p1, r, ti, r * .8, 12)
        for v, r in zip(q, (.11, .09, .075, .055)): b.hard.ball(v, r, black, 14, 10)
        for s2 in (1, -1): pipe(b, smooth([q[4], q[4] + [s2 * .06, .04, -.03], q[4] + [s2 * .045, .11, -.08], q[4] + [s2 * .008, .16, -.11]], 10), [.022] * 6 + [.017] * 4, chrome, 6)
        pipe(b, smooth([q[0], q[1] + [0, .04, .14], q[2] + [0, 0, .11], q[3] + [0, .02, .08]], 16), .014, black, 6)
    lathe(b, (0, -.3, 2.38), [(.16, 0), (.16, .1), (.06, .2), (.05, .42)], dark, UP, 18); pipe(b, smooth([(0, -.3, 2.55), (.02, -.32, 3.4), (.09, -.4, 4.4), (.2, -.55, 5.6)], 30), np.linspace(.02, .012, 30), dull('#2a2f35'), 6)
    return b.make('remotely-operated-vehicle', True, .55)


@life('robot-submarine')
def _():
    # A torpedo-shaped robot submarine 4 m long and 66 cm across, with a camera and flash under its nose, sonar strips on its sides, and red tail fins.
    b = Kit(); Y, W = hexc('#e2a80c'), hexc('#1d2226')
    def hull_(p, u, v):
        y = p[..., 1]; c = Y * (.9 + .16 * fbm(p, 3, 2))[..., None]
        for s in (1.45, .62, -.35, -1.1): c = mix(c, W, (np.abs(y - s) < .006) * .85)
        c = mix(c, W * 1.4, ((np.abs(y - .13) < .62) & (np.abs(p[..., 2] + .1) < .045)) * 1.); return mix(c, Y * .62, sstep(.12, .0, np.abs(y - .62)) * sstep(.45, .7, fbm(p, 16, 4)) * .4)
    lathe(b, (0, -2, 0), [(.03, .16), (.075, .2), (.12, .36), (.2, .68), (.28, 1.05), (.325, 1.45), (.33, 1.9), (.33, 2.8), (.33, 3.3), (.32, 3.55), (.285, 3.76), (.215, 3.91), (.11, 3.975), (.04, 3.997), (0, 4.)], b.real(hull_), ALONG, 48)
    lens(b, (0, 1.42, -.315), .1, black, (PI, 0, 0)); 
    for i in range(4):
        for j in range(6): a = -PI / 2 + (j - 2.5) * .2; y = -.98 + i * .11; r = .258 + i * .017; lathe(b, (math.cos(a) * r, y, math.sin(a) * r), [(.034, -.01), (.036, .008), (.028, .014), (0, .016)], white, (0, PI / 2 - a, 0), 10)
    red = dull('#c93a1c', '#9c3320', .15)
    for k in range(4):
        M = turned(0, PI / 4 + k * PI / 2, 0); r0, r1 = .07, .34; q = np.array([(-1.42, .15), (-1.52, r1), (-1.76, r1), (-1.8, r0)]); u = np.linspace(0, 1, 12)[:, None]; t = np.linspace(0, 1, 8)[None]
        fr = q[0] * (1 - t[..., None]) + q[1] * t[..., None]; bk = q[3] * (1 - t[..., None]) + q[2] * t[..., None]; F = fr * (1 - u[..., None]) + bk * u[..., None]; th = .016 * np.sin(np.clip(u * 1.02, 0, 1) * PI)**.6 * np.ones_like(t) + .001; A = np.stack([th, F[..., 0], F[..., 1]], -1); B = A * [-1, 1, 1]
        grid(b, np.concatenate([A, B[::-1]]) @ M.T, red)
    screw(b, (0, -1.9, 0), .2, black, ALONG, 3, .3); rod(b, (0, -.55, .3), (0, -.62, .62), .028, black, .018); lathe(b, (0, -.62, .6), [(0, 0), (.035, .01), (.035, .1), (0, .13)], white, UP, 12)
    for y in (.95, -.62): ring(b, (0, y, .34), .06, .012, chrome, (0, PI / 2, 0), 18, 6, 0, PI * 2)
    lathe(b, (0, .75, .32), [(.06, 0), (.06, .03), (0, .035)], black, UP, 16); box(b, (0, -.25, -.32), (.2, .42, .05), black, bevel=.3)
    return b.make('robot-submarine', False, .4)


@life('ocean-glider')
def _():
    # An underwater glider: a yellow tube 1.5 m long with thin swept wings and a tall tail fin that holds the aerial. It has no propeller.
    b = Kit(); Y, D = hexc('#e8b412'), hexc('#1b2024')
    def hull_(p, u, v):
        y = p[..., 1]; c = Y * (.92 + .12 * fbm(p, 6, 2))[..., None]
        for s in (.5, .12, -.28): c = mix(c, D, (np.abs(y - s) < .004) * .9)
        return mix(c, D, sstep(.735, .74, y) * .9)
    lathe(b, (0, -.75, 0), [(.0, 0.), (.028, .004), (.05, .06), (.075, .16), (.1, .28), (.1065, .36), (.1065, 1.22), (.1, 1.33), (.078, 1.42), (.045, 1.48), (0, 1.5)], b.real(hull_), ALONG, 40)
    for sg in (1, -1):
        A = np.array([(sg * .1, .06, 0), (sg * .1, -.08, 0), (sg * .6, -.4, 0), (sg * .6, -.31, 0)]); sheet(b, A, dull('#24292d', '#3a4045', .2), thick=.004, n=8); box(b, (sg * .105, -.01, 0), (.03, .17, .03), black, bevel=.3)
    fin = [(-.62, .04), (-.7, .19), (-.77, .2), (-.8, .04)]; flatplate(b, [(z, y) for y, z in fin], .014, dull('#e8b412'), turn=(0, -PI / 2, 0), at=(0, 0, 0)); 
    rod(b, (0, -.74, .17), (0, -.98, .3), .011, black, .008); rod(b, (0, -.72, 0), (0, -.82, 0), .02, black); box(b, (.085, -.02, .075), (.1, .26, .05), dark, (0, .75, 0), bevel=.3); lathe(b, (.115, .07, .09), [(.018, 0), (.018, .06), (0, .07)], chrome, ALONG, 12)
    lens(b, (0, .3, -.103), .022, black, (PI, 0, 0)); return b.make('ocean-glider', False, .4)


@life('two-person-submersible')
def _():
    # A small submarine for two people: a clear acrylic ball with a hatch, between two yellow floats, with thrusters, lights and a robot arm.
    b = Kit(); R = .82; c = np.array([0, .32, 1.32]); Y = dull('#e6ae12', '#c4920f', .1, dark=.08)
    def glass(p, u, v):
        d = (p - c) / R; x, y, z = d[..., 0], d[..., 1], d[..., 2]; deep = hexc('#12323c'); s = np.broadcast_to(deep, p.shape) * (1.05 + .75 * np.clip(z, -1, 1))[..., None] + .02
        k = .72 + .28 * np.clip(y, 0, 1); q, h = x / k, z / k  # what is inside, as it looks from the front
        for sg in (1, -1):
            seat = np.maximum(np.abs(q - sg * .32) / .25, np.abs(h + .18) / .44); s = mix(s, hexc('#2d4650'), sstep(1.04, .96, seat)); head = np.hypot((q - sg * .32) / .15, (h - .36) / .12); s = mix(s, hexc('#35505a'), sstep(1.05, .95, head)); s = mix(s, hexc('#0d2128'), sstep(.01, .004, np.abs(np.abs(q - sg * .32) - .13)) * (h > -.55) * (h < .2) * .8)
        desk = (h < -.42) & (h > -.7) & (np.abs(q) < .62); s = mix(s, hexc('#0a1519'), desk * .9)
        for x0, col in ((-.42, '#4fd0c0'), (-.12, '#e8d38a'), (.14, '#7fc8ff'), (.44, '#59d8a0')): s = mix(s, hexc(col), (np.maximum(np.abs(q - x0) / .08, np.abs(h + .5) / .045) < 1) * .75)
        rim = 1 - np.abs(y); s = mix(s, hexc('#7fb9c4'), sstep(.72, 1., rim) * .55); arc = np.hypot(x + .16, z - .2); s = mix(s, hexc('#e3f4f7'), sstep(.035, .0, np.abs(arc - .62)) * sstep(.1, .55, z - x * .6) * .75); return mix(s, hexc('#b8dde4'), sstep(.6, .98, z) * .45)
    b.hard.ball(c, R, b.real(lambda p, u, v: glass(p, u, v)), 56, 36)
    lathe(b, c + [0, 0, R * .9], [(.34, -.03), (.37, 0), (.37, .07), (.33, .1), (.3, .11), (.28, .16), (.16, .2), (0, .21)], Y, UP, 34); ring(b, c + [0, 0, R * .9 + .16], .33, .018, chrome, n=30, m=8); lathe(b, c - [0, 0, R * .98], [(.3, -.09), (.4, -.02), (.42, .06), (.36, .12)], dark, UP, 30)
    ring(b, c - [0, .3, 0], .775, .035, dark, (PI / 2, 0, 0), 44, 8)
    for sg in (1, -1):
        x = sg * 1.02; b.hard.parts and lathe(b, (x, -1.55, .78), [(0, 0), (.1, .02), (.2, .12), (.27, .34), (.29, .7), (.29, 2.3), (.27, 2.62), (.2, 2.86), (.1, 2.97), (0, 3.)], Y, ALONG, 32, flat=1.)
        lathe(b, (x, .15, .78), [(.293, 0), (.297, .01), (.297, .1), (.293, .11)], black, ALONG, 32); bottle(b, (sg * .98, -1.2, 1.28), .12, 1.5, white, ALONG, cap=dark, n=18)
        pipe(b, bent([(x * .92, 1.3, .36), (x * .92, 1.15, .1), (x * .92, -1.3, .1), (x * .92, -1.45, .36)], .15), .04, black, 8); rods(b, [((x * .92, y, .1), (x, y, .6)) for y in (.8, 0, -.8)], .035, black)
        rods(b, [((sg * .3, y, .5), (x, y, .72)) for y in (.55, -.1, -.8)] + [((x, -.6, 1.05), (sg * .45, -.8, 1.7)), ((x, .2, 1.05), (sg * .74, .02, 1.45))], .04, dark)
        screw(b, (sg * 1.0, -1.72, 1.22), .22, black, (PI / 2, 0, 0), 4, ringed=Y); rod(b, (sg * 1.0, -1.5, 1.22), (sg * 1.0, -1.7, 1.22), .07, dark); screw(b, (sg * 1.36, -.1, 1.12), .17, black, UP, 4, ringed=Y); rod(b, (sg * 1.0, -.1, 1.1), (sg * 1.3, -.1, 1.1), .04, dark)
        for dx, dz in ((0, 0), (.17, .0)): lamp(b, (sg * (.72 + dx), 1.0, 1.98 - dx * .9), .07, .15, black, (-PI / 2 - .12, 0, 0))
        rod(b, (sg * .6, .35, 1.97), (sg * .92, 1.05, 1.8), .025, dark); lamp(b, (sg * .7, 1.36, .5), .06, .13, black, ALONG); rod(b, (sg * .7, 1.1, .5), (sg * .95, .9, .7), .025, dark)
    rods(b, [((-1., y, .55), (1., y, .55)) for y in (.95, -.35, -1.25)] + [((-.92, y, .1), (.92, y, .1)) for y in (.9, -1.1)], .035, black)
    box(b, (0, -.95, 1.28), (1.1, .95, .75), Y, bevel=.3, taper=(.8, .85)); box(b, (0, -1.0, .72), (1.25, 1.1, .3), dark, bevel=.15); bottle(b, (-.32, -1.62, .74), .15, 1.2, alu, ALONG, cap=black); bottle(b, (.32, -1.62, .74), .15, 1.2, alu, ALONG, cap=black); rod(b, (0, -1.0, 1.6), (0, -1.05, 2.35), .018, black); lathe(b, (0, -1.05, 2.33), [(0, 0), (.04, .01), (.04, .08), (0, .11)], orange, UP, 12)
    q = [np.array(v) for v in ((.55, .95, .5), (.62, 1.32, .66), (.4, 1.62, .5), (.28, 1.74, .4))]
    for (p0, p1), r in zip(zip(q, q[1:]), (.055, .042, .03)): rod(b, p0, p1, r, alu, r * .8, 10)
    for v, r in zip(q, (.075, .06, .048)): b.hard.ball(v, r, black, 12, 8)
    for s2 in (1, -1): pipe(b, smooth([q[3], q[3] + [s2 * .05, .03, -.02], q[3] + [s2 * .01, .12, -.06]], 8), .014, chrome, 6)
    pipe(b, bent([(-.5, 1.05, .36), (-.5, 1.5, .36), (.12, 1.5, .36), (.12, 1.05, .36)], .06), .018, alu, 6); sheet(b, [(-.5, 1.05, .36), (.12, 1.05, .36), (.12, 1.5, .36), (-.5, 1.5, .36)], net('#9aa1a4', '#1a2226', 14, 10), n=6)
    return b.make('two-person-submersible', True, .3)


@life('deep-sea-lander', 'z')
def _():
    # A lander that falls to the bottom of the deepest trench by itself: three legs with iron weights, a camera that looks down at bait, and glass floats in orange cases.
    b = Kit(); f = dull('#d5d8d4', '#a7aca7', .25); top = 2.15
    for i in range(3):
        a = PI / 2 + i * 2 * PI / 3; d = np.array([math.cos(a), math.sin(a), 0]); e = np.array([-d[1], d[0], 0]); foot = d * .98 + [0, 0, .12]; head = d * .42 + [0, 0, top]
        for s in (.07, -.07): rod(b, foot + e * s, head + e * s, .024, f)
        for t in (.12, .35, .58, .82): q = foot + (head - foot) * t; rod(b, q + e * .07, q - e * .07, .016, f, n=6)
        lathe(b, foot - [0, 0, .12], [(0, 0), (.19, 0), (.2, .02), (.19, .035), (.05, .05), (.04, .16)], zinc, UP, 22)
        box(b, foot + d * .02 + [0, 0, .2], (.16, .16, .24), rust, (0, 0, a)); rod(b, foot + [0, 0, .3], foot + [0, 0, .62], .012, chrome); bottle(b, foot * [.9, .9, 1] + [0, 0, .42], .045, .3, alu, UP, n=12)
        a2 = a + 2 * PI / 3; g = np.array([math.cos(a2), math.sin(a2), 0]); rods(b, [((foot + (head - foot) * t), (g * .98 + [0, 0, .12]) + ((g * .42 + [0, 0, top]) - (g * .98 + [0, 0, .12])) * t) for t in (.3, .62, 1.)], .022, f)
    for i in range(6):
        for z, r, o in ((top + .23, .46, 0.), (top + .62, .3, .5)):
            if o and i > 2: continue
            a = (i / 6 if not o else i / 3 + .17) * 2 * PI; q = np.array([math.cos(a) * r, math.sin(a) * r, z]); col = orange if (i + (o > 0)) % 2 else yellow; hat = [(0, -.2), (.09, -.185), (.16, -.12), (.195, -.03), (.235, -.022), (.235, .022), (.195, .03), (.16, .12), (.09, .185), (0, .2)]
            lathe(b, q, hat, col, UP, 24, bump=lambda p, u, v: np.abs(np.sin(u * 12 * PI))**.5 * .8)
    ring(b, (0, 0, top + .02), .52, .022, f, n=40, m=8); ring(b, (0, 0, top + .43), .42, .018, f, n=36, m=8); rods(b, [((math.cos(a) * .52, math.sin(a) * .52, top), (math.cos(a) * .3, math.sin(a) * .3, top + .85)) for a in np.linspace(0, 2 * PI, 6, endpoint=False) + PI / 6], .014, f, 6)
    rod(b, (0, 0, top), (0, 0, top + 1.02), .02, f); rod(b, (.1, 0, top + .7), (.1, 0, top + 1.75), .01, white); rod(b, (-.1, .05, top + .8), (-.1, .05, top + 1.12), .012, black); lathe(b, (-.1, .05, top + 1.1), [(0, 0), (.035, .01), (.035, .11), (0, .14)], chrome, UP, 12); sheet(b, [(.1, 0, top + 1.42), (.1, -.36, top + 1.46), (.1, -.36, top + 1.72), (.1, 0, top + 1.74)], orange, .03, (1, 0, 0), .002, 10); ring(b, (0, 0, top + 1.08), .06, .014, chrome, (PI / 2, 0, 0), 18, 6)
    # In the middle: the electronics, the camera, lamps and the bait on a bar.
    bottle(b, (-.17, -.1, 1.02), .11, .85, alu, UP, cap=black); bottle(b, (.17, -.1, 1.02), .11, .85, alu, UP, cap=black); bottle(b, (0, .17, 1.1), .09, .7, dark, UP, cap=chrome); box(b, (0, -.02, 1.0), (.62, .5, .03), f)
    bottle(b, (0, .34, 1.02), .075, .36, dark, (PI + .5, 0, 0), cap=chrome); lens(b, np.array([0, .34, 1.02]) + turned(PI + .5, 0, 0) @ [0, 0, .36], .058, chrome, (PI + .5, 0, 0)); rod(b, (0, .3, 1.0), (0, .2, 1.2), .02, f)
    for sg in (1, -1): lamp(b, (sg * .3, .36, 1.02), .055, .16, black, (PI + .55, 0, 0)); rod(b, (sg * .3, .36, 1.0), (sg * .2, .1, 1.02), .015, f); pipe(b, smooth([(sg * .3, .36, 1.06), (sg * .28, .2, 1.3), (sg * .17, -.05, 1.12)], 14), .009, black, 6)
    rod(b, (0, .3, .22), (0, 1.02, .22), .016, f); rod(b, (0, .3, .2), (0, .3, .8), .016, f); rod(b, (0, .3, .78), (0, -.02, 1.0), .016, f); b.hard.tube([(-.13, .82, .24), (0, .8, .26), (.12, .84, .24), (.2, .85, .24)], [(0, .012), (.35, .045), (.7, .03), (.85, .008), (1, .03)], dull('#7d98a5', '#b9c6c9', .4), 12, 24, flat=.7); box(b, (0, .62, .235), (.12, .1, .06), white)
    return b.make('deep-sea-lander', True, .5)


@life('baited-camera')
def _():
    # A baited stereo camera: a galvanised frame, two cameras in housings on a cross bar, and a bait bag on a pole in front of them. The sizes are those of the field manual.
    b = Kit(); w, t = .525, .44
    back, front = [(-w, -.35, .02), (-t, -.175, .54), (t, -.175, .54), (w, -.35, .02)], [(-w, .35, .02), (-t, .175, .54), (t, .175, .54), (w, .35, .02)]
    for q in (back, front): pipe(b, bent(q, .08, closed=True), .0125, zinc, 8)
    rods(b, [((sg * t, -.175, .54), (sg * t, .175, .54)) for sg in (1, -1)] + [((sg * w, -.35, .02), (sg * w, .35, .02)) for sg in (1, -1)], .0125, zinc)
    box(b, (0, .245, .29), (.96, .02, .065), zinc, (-.32, 0, 0)); box(b, (0, .23, .29), (.96, .03, .012), zinc)
    for sg in (1, -1):
        d = np.array([-sg * .1, 1, 0]); d /= np.linalg.norm(d); tn = (-PI / 2, 0, sg * .1); q = np.array([sg * .33, .1, .345]); bottle(b, q, .066, .2, dull('#8f979b', '#6d7478', .2, dark=.1), tn, cap=chrome, n=26); lens(b, q + d * .2, .05, dark, tn, 24); lathe(b, q, [(0, -.004), (.05, -.004), (.05, .001)], black, tn, 20); rod(b, q + d * .1 - [0, 0, .06], q + d * .12 - [0, 0, .075], .02, zinc)
    for x in (-.35, .35): box(b, (x, -.3, .035), (.1, .06, .05), dull('#5a5f63', '#3f4346', .4))
    box(b, (0, .5, .27), (.03, .55, .03), zinc, (-.12, 0, 0)); a, e = np.array([0, .7, .245]), np.array([0, 1.48, .13]); rod(b, a, e, .0135, dull('#d8602a', '#b94f25', .15))
    N = 9
    for i in range(N + 1):  # the mesh bag, as real strands
        s = i / N; y0 = 1.17 + .3 * s; z0 = .245 + (.13 - .245) * (y0 - .7) / .78; rod(b, (.004 * math.sin(i * 2), y0, z0 - .012), (.012 * math.sin(i), y0 + .01, .005), .0032, dull('#c43a2c'), n=5)
        k = z0 = i / N; pipe(b, [(.012, 1.17 + .3 * v, (.245 + (.13 - .245) * (.47 + .3 * v) / .78 - .012) * (1 - k) + .005 * k) for v in np.linspace(0, 1, 6)], .0032, dull('#c43a2c'), 5)
    for y, z, r in ((1.24, .07, .035), (1.32, .055, .04), (1.4, .05, .032)): b.hard.ball((0, y, z), (r * .55, r * 1.25, r), dull('#8c9aa0', '#5d5048', .5), 12, 8)
    pipe(b, smooth([(-t, 0, .55), (-.2, .02, .68), (0, 0, .82), (.2, -.02, .68), (t, 0, .55)], 24), .006, dull('#d77f9c'), 6); pipe(b, smooth([(0, 0, .82), (.01, -.03, 1.0), (.02, -.04, 1.2)], 12), .006, dull('#d77f9c'), 6); lathe(b, (.02, -.04, 1.16), [(0, 0), (.05, .01), (.065, .06), (.05, .11), (0, .12)], white, UP, 16)
    return b.make('baited-camera', False, .5)


@life('water-sampling-rosette', 'z')
def _():
    # A ring of 24 grey water bottles in a white cage, with sensors underneath, hanging on the ship's cable.
    b = Kit(); f = dull('#e3e5e2', '#c0c4c0', .15, dark=.08); R = .74
    for z, r in ((.03, .017), (.52, .015), (1.72, .017)): ring(b, (0, 0, z), R, r, f, n=56, m=8)
    ring(b, (0, 0, .3), .56, .012, f, n=44, m=6)
    for i in range(8): a = i * PI / 4 + .1; d = np.array([math.cos(a), math.sin(a), 0]); rods(b, [(d * R + [0, 0, .03], d * R + [0, 0, 1.72])], .014, f); rod(b, d * R + [0, 0, 1.72], d * .1 + [0, 0, 1.78], .012, f, n=6); rod(b, d * R + [0, 0, .52], d * .12 + [0, 0, .52], .011, f, n=6)
    for i in range(24):
        a = i * PI / 12; r = .6 if i % 2 else .47; q = np.array([math.cos(a) * r, math.sin(a) * r, .6]); g = dull('#5b6166', '#4b5055', .3, dark=.08); lathe(b, q, [(.0, 0), (.05, .004), (.054, .03), (.047, .045), (.055, .06), (.056, .07), (.056, .92), (.055, .93), (.047, .945), (.054, .96), (.05, .986), (0, .99)], g, UP, 14)
        o = np.array([math.cos(a), math.sin(a), 0]); rod(b, q + o * .05 + [0, 0, .12], q + o * .075 + [0, 0, .12], .009, dull('#3f7fc4'), n=6); rod(b, q + o * .058 + [0, 0, -.0], q + o * .058 + [0, 0, .985], .0045, chrome, n=5)
        if i % 2 == 0: rod(b, q + [0, 0, .98], (math.cos(a) * .15, math.sin(a) * .15, 1.66), .0025, white, n=4)
    lathe(b, (0, 0, .54), [(0, 0), (.13, 0), (.13, .95), (.17, .97), (.17, 1.12), (.12, 1.16), (0, 1.17)], dark, UP, 24)
    for k, (x, y, l, r, c) in enumerate(((-.2, -.42, .85, .055, chrome), (.22, -.4, .8, .05, black), (0, -.42, .7, .045, chrome), (-.42, -.3, .55, .04, yellow), (.42, -.28, .55, .045, dark))): bottle(b, (x, y, .16 + .05 * (k % 2)), r, l, c, ALONG, cap=black, n=16)
    for i in range(10): a = i * .63; pipe(b, smooth([(math.cos(a) * .4, math.sin(a) * .4, .2), (math.cos(a + .3) * .3, math.sin(a + .3) * .3, .4), (math.cos(a) * .12, math.sin(a) * .12, .56)], 12), .008, black, 5)
    for i in range(4): a = i * PI / 2; pipe(b, bent([(math.cos(a) * .3, math.sin(a) * .3, 1.76), (math.cos(a) * .08, math.sin(a) * .08, 2.05), (0, 0, 2.12)], .05), .011, chrome, 6)
    lathe(b, (0, 0, 2.08), [(0, 0), (.04, .01), (.04, .16), (.018, .24), (.012, .4)], dark, UP, 14); pipe(b, smooth([(0, 0, 2.4), (.004, .01, 3.2), (.01, .05, 4.1)], 16), np.linspace(.008, .006, 16), wire, 6)
    return b.make('water-sampling-rosette', True, .5)


@life('plankton-net', 'z')
def _():
    # A Juday plankton net for hauling straight up: a small mouth, a canvas collar that widens, then a long cone of fine silk down to a metal bucket.
    b = Kit(); a = lambda i, r, z: np.array([math.cos(i) * r, math.sin(i) * r, z]); T = 1.95; canvas = dull('#c9bd9c', '#a99c7a', .3, scale=14)
    ring(b, (0, 0, T), .1875, .008, dull('#b08a45', '#8a6a35', .3), n=40, m=8); ring(b, (0, 0, T - .42), .27, .008, dull('#b08a45', '#8a6a35', .3), n=44, m=8)
    fold = lambda n, k: (1 + k * np.sin(np.linspace(0, 2 * PI, 73) * n))[:, None]; an = np.linspace(0, 2 * PI, 73)
    def cone(rz, paint, k, n, bump=None): q = np.array(rz, float); r = q[:, 0] * fold(n, k); grid(b, np.stack([np.cos(an)[:, None] * r, np.sin(an)[:, None] * r, np.broadcast_to(q[:, 1], r.shape)], -1), paint, bump, share=.4)
    cone([(.188, T), (.2, T - .06), (.225, T - .18), (.25, T - .31), (.27, T - .42)], canvas, .008, 16)
    cone([(.27, T - .42), (.268, T - .47), (.255, T - .54)], canvas, .006, 16); cone([(.254, T - .54), (.235, T - .66), (.205, T - .84), (.17, T - 1.04), (.13, T - 1.26), (.095, T - 1.45), (.07, T - 1.56)], net('#eef0ea', '#b9c8c6', 110, 90, .3), .012, 11)
    cone([(.071, T - 1.55), (.066, T - 1.6), (.056, T - 1.66)], canvas, .0, 8); brass = dull('#b89150', '#8d6c38', .3); lathe(b, (0, 0, T - 1.88), [(0, 0), (.012, 0), (.014, .045), (.05, .075), (.056, .09), (.056, .22), (.062, .225), (.062, .245), (.05, .25)], brass, UP, 26); rod(b, (.01, 0, T - 1.85), (.06, 0, T - 1.85), .006, brass, n=6)
    for i in (0, 2 * PI / 3, 4 * PI / 3):
        rod(b, a(i, .1875, T), a(i, .27, T - .42), .003, white, n=5); rod(b, a(i + .5, .272, T - .42), a(i + .5, .062, T - 1.65), .003, white, n=5); rod(b, a(i, .1875, T), (0, 0, T + .42), .003, wire, n=5); rod(b, a(i + .5, .06, T - 1.65), (0, 0, T - 2.06), .003, wire, n=5)
    ring(b, (0, 0, T + .44), .022, .005, chrome, (PI / 2, 0, 0), 16, 6); lathe(b, (0, 0, T - 2.28), [(0, 0), (.05, .01), (.055, .05), (.045, .17), (.015, .21), (.008, .24)], dull('#5c6164', '#474b4e', .4), UP, 20); pipe(b, smooth([(0, 0, T + .46), (0, .01, T + 1.1), (.01, .02, T + 1.7)], 12), np.linspace(.005, .004, 12), wire, 5)
    return b.make('plankton-net', False, .8)


@life('hydrophone', 'z')
def _():
    # An underwater microphone on a line that floats hold upright, with the release and the iron anchor below it.
    b = Kit(); lathe(b, (0, 0, 0), [(0, 0), (.36, 0), (.38, .03), (.38, .1), (.33, .13), (.22, .1), (.2, .1), (.12, .2), (.1, .2), (0, .2)], rust, UP, 36); ring(b, (0, 0, .24), .045, .012, rust, (PI / 2, 0, 0), 16, 6)
    for i in range(9): z = .27 + i * .048; ring(b, (0, 0, z), .02, .007, zinc, (PI / 2, 0, PI / 2 * (i % 2)), 12, 5)
    bottle(b, (0, 0, .74), .062, .62, dull('#d9a21a', '#b5871a', .2), UP, cap=black, n=22); lathe(b, (0, 0, 1.36), [(.035, 0), (.035, .05), (.028, .07), (0, .08)], black, UP, 16); box(b, (0, 0, .71), (.09, .05, .07), chrome)
    rope(b, [(.05, 0, 1.3), (.012, 0, 1.55), (0, 0, 1.85)], .009, dull('#d8d4c4', '#a8a48f', .3), 26, 7, 30); bottle(b, (0, 0, 1.98), .085, .78, dull('#dfe2e0', '#b9beb9', .2), UP, cap=chrome, n=26)
    for i in range(3): a = i * 2 * PI / 3; q = lambda r, z: (math.cos(a) * r, math.sin(a) * r, z); pipe(b, bent([q(.02, 1.86), q(.12, 1.95), q(.12, 2.8), q(.1, 3.02), q(.02, 3.1)], .06), .008, chrome, 6)
    for z in (2.08, 2.68): ring(b, (0, 0, z), .12, .008, chrome, n=28, m=6)
    lathe(b, (0, 0, 2.76), [(.04, 0), (.04, .05), (.022, .07), (.022, .2), (.012, .225), (0, .23)], black, UP, 16); rope(b, [(0, 0, 3.1), (.01, 0, 3.3), (0, 0, 3.5)], .009, dull('#d8d4c4', '#a8a48f', .3), 16, 7, 20)
    for z, c in ((3.62, yellow), (3.98, orange)): lathe(b, (0, 0, z), [(0, -.17), (.08, -.155), (.135, -.105), (.165, -.028), (.2, -.02), (.2, .02), (.165, .028), (.135, .105), (.08, .155), (0, .17)], c, UP, 28, bump=lambda p, u, v: np.abs(np.sin(u * 12 * PI))**.5 * .8)
    return b.make('hydrophone', False, .6)


@life('weather-buoy', 'z')
def _():
    # A 3 m discus buoy: a yellow saucer with a black belt, a slanting mast with a wind vane plate, instruments, solar panels and a mooring under it.
    b = Kit(); Y, D = dull('#ecb90f', '#d09c12', .15, dark=.1), dull('#1f2427', '#3b4143', .3); sea = b.real(grown(lambda p, u, v: dull('#23292c', '#3c4346', .3)(p, u, v), '#56663a', -.12, .06, scale=3))
    lathe(b, (0, 0, 0), [(0, .36), (.6, .345), (1.2, .3), (1.42, .28), (1.47, .25), (1.47, .249)], Y, UP, 56); lathe(b, (0, 0, 0), [(1.47, .25), (1.53, .22), (1.54, .12), (1.5, .06), (1.49, .02)], black, UP, 56); lathe(b, (0, 0, 0), [(1.49, .02), (1.42, -.12), (1.42, -.121), (.95, -.42), (.42, -.7), (.3, -.74), (0, -.75)], sea, UP, 56)
    for i in range(4): a = i * PI / 2 + PI / 4; lathe(b, (math.cos(a) * 1.05, math.sin(a) * 1.05, .3), [(.13, 0), (.14, .03), (.12, .05), (0, .055)], Y, UP, 18); ring(b, (math.cos(a) * 1.3, math.sin(a) * 1.3, .3), .06, .012, zinc, (PI / 2, 0, a), 14, 6, 0, PI)
    legs = [(-.55, -.6), (.55, -.6), (0, .75)]; top = np.array([(-.17, -.28, 2.25), (.17, -.28, 2.25), (0, .06, 2.25)])
    for (x, y), t in zip(legs, top): pipe(b, [(x, y, .33), t], .05, Y, 10)
    lv = lambda k: [np.array([x, y, .33]) * (1 - k) + t * k for (x, y), t in zip(legs, top)]
    for k in (.38, .72, 1.): q = lv(k); rods(b, [(q[0], q[1]), (q[1], q[2]), (q[2], q[0])], .025, Y, 8)
    q = lv(.38); w = lv(.72); rods(b, [(q[0], w[1]), (q[1], w[2]), (q[2], w[0])], .016, Y, 6); flatplate(b, disc(.42, 20), .03, Y, (0, -.05, 1.72))
    for a in (PI * 1.5, PI * .17, PI * .83): d = np.array([math.cos(a), math.sin(a), 0]); box(b, d * .5 + [0, -.1, 1.28], (.62, .035, .42), lambda p, u, v: np.broadcast_to(hexc('#15233f'), p.shape) * (.9 + .25 * noise(p, 30))[..., None], (-.35, 0, a - PI / 2 + PI)); 
    sheet(b, [(0, .08, 1.35), (0, 1.0, 1.3), (0, 1.12, 2.35), (0, .08, 2.25)], Y, thick=.012, n=8)
    pipe(b, [(0, -.17, 2.2), (0, -.2, 3.55)], .045, Y, 10); rods(b, [((-.5, -.18, 2.95), (.5, -.18, 2.95)), ((-.34, -.19, 3.4), (.34, -.19, 3.4))], .02, Y, 8)
    for x in (-.34, .34):  # wind sensors: a propeller on a tail
        rod(b, (x, -.19, 3.4), (x, -.19, 3.62), .014, black); rod(b, (x, -.42, 3.66), (x, -.05, 3.66), .026, black, .012); sheet(b, [(x, -.02, 3.56), (x, .13, 3.52), (x, .16, 3.84), (x, .04, 3.78)], black, thick=.004, n=5); screw(b, (x, -.44, 3.66), .09, black, ALONG, 4, .2)
    for x, c in ((-.5, white), (.5, white)): 
        for k in range(6): lathe(b, (x, -.18, 2.98 + k * .035), [(0, 0), (.075, .002), (.075, .012), (0, .02)], c, UP, 16)
    lathe(b, (0, -.2, 3.53), [(.05, 0), (.07, .02), (.07, .16), (.04, .2), (0, .21)], dull('#e8c33a'), UP, 16); lathe(b, (.2, -.1, 2.26), [(.05, 0), (.05, .28), (.03, .33), (0, .34)], white, UP, 14); lathe(b, (-.16, -.12, 2.26), [(.09, 0), (.1, .05), (.06, .11), (0, .13)], white, UP, 16); rod(b, (-.05, .02, 2.2), (-.05, .02, 3.1), .008, black, n=6)
    lathe(b, (.0, -.55, 1.5), [(.05, 0), (.05, .1), (.045, .12)], dull('#c8451f'), UP, 14)
    for a in (0, 2 * PI / 3, 4 * PI / 3): rod(b, (math.cos(a) * .8, math.sin(a) * .8, -.45), (0, 0, -1.5), .035, zinc)
    ring(b, (0, 0, -1.58), .07, .022, zinc, (PI / 2, 0, 0), 16, 6)
    for i in range(16): ring(b, (0, 0, -1.7 - i * .125), .05, .017, zinc, (PI / 2, 0, PI / 2 * (i % 2)), 12, 5)
    pipe(b, smooth([(0, 0, -3.62), (.05, .02, -9), (-.2, .15, -16), (-.1, .5, -25)], 60), np.linspace(.03, .012, 60), dull('#c9c6b4', '#8f9080', .3), 6)  # chain, then rope that goes on down out of sight
    return b.make('weather-buoy', True, .5)


@life('argo-float', 'z')
def _():
    # A profiling float at the surface: a yellow tube 1.1 m long with a black foot, a disc that steadies it, the sensor on top, and a thin aerial.
    b = Kit(); Y, D, E = hexc('#e6b00f'), hexc('#1d2125'), hexc('#c9cfd1')
    def tube(p, u, v): z = p[..., 2]; c = mix(np.broadcast_to(D, p.shape), Y, sstep(.1, .104, z)); c = mix(c, E, sstep(1.02, 1.024, z)); return mix(c, D, (np.abs(z - .62) < .003) * .8) * (.9 + .18 * fbm(p, 6, 2))[..., None]
    lathe(b, (0, 0, 0), [(.05, 0), (.075, .0), (.08, .02), (.08, .1), (.0825, .103), (.0825, 1.02), (.08, 1.024), (.078, 1.05), (.06, 1.09), (.035, 1.11), (0, 1.115)], b.real(tube), UP, 36); lathe(b, (0, 0, .02), [(.05, -.02), (.045, .02), (0, .03)], black, UP, 20)
    lathe(b, (0, 0, .78), [(.083, 0), (.15, .004), (.152, .012), (.15, .02), (.083, .03)], black, UP, 40); ring(b, (0, 0, .8), .084, .006, chrome, n=30, m=6)
    lathe(b, (.028, 0, 1.09), [(.024, 0), (.024, .1), (.019, .12), (.019, .26), (.022, .27), (.022, .3), (0, .31)], dull('#eef0ee', '#cfd4d2', .2), UP, 16); lathe(b, (-.03, 0, 1.08), [(.02, 0), (.02, .06), (.011, .08), (.011, .6), (.017, .62), (.017, .8), (.008, .83), (0, .835)], black, UP, 14); rod(b, (-.03, 0, 1.2), (.028, 0, 1.2), .006, chrome, n=6)
    return b.make('argo-float', False, .4)


@life('channel-buoy', 'z')
def _():
    # A steel buoy for the right-hand side of a channel (IALA Region A): all green, conical, with a green cone point up on top and a green light.
    b = Kit(); G = dull('#0e7a3c', '#2f8f55', .2, scale=5, dark=.14); worn = dull('#0e7a3c', '#7a4a2a', .12, scale=7); low = b.real(grown(lambda p, u, v: dull('#0c5f31', '#3c3a2c', .3)(p, u, v), '#3f4a26', .12, .12, scale=1.6))
    lathe(b, (0, 0, 0), [(0, -.95), (.5, -.93), (.95, -.7), (1.12, -.3), (1.15, .1), (1.15, .42), (1.12, .47)], low, UP, 48); lathe(b, (0, 0, 0), [(1.15, .2), (1.185, .23), (1.185, .3), (1.15, .33)], rubber, UP, 48)
    lathe(b, (0, 0, 0), [(1.12, .47), (1.05, .54), (.9, .57), (.899, .571), (.72, 1.1), (.52, 1.75), (.34, 2.4), (.27, 2.75), (.27, 2.77), (.0, 2.78)], worn, UP, 48)
    for z, r in ((1.1, .735), (1.75, .535), (2.4, .355)): ring(b, (0, 0, z), r, .018, G, n=44, m=6)
    for i in range(12): z = .75 + i * .16; r = .9 - .56 * (z - .57) / 1.83 + .05; k = .15 / r; q = [(math.cos(-PI / 2 + s * k) * (r - .05 * (abs(s) > .9)), math.sin(-PI / 2 + s * k) * (r - .05 * (abs(s) > .9)), z) for s in (-1, -.7, .7, 1)]; pipe(b, q, .014, G, 6)
    for i in range(2): a = i * PI + .3; ring(b, (math.cos(a) * .95, math.sin(a) * .95, .56), .11, .03, zinc, (PI / 2, 0, a), 18, 8, 0, PI)
    for i in range(4): a = i * PI / 2 + PI / 4; rod(b, (math.cos(a) * .24, math.sin(a) * .24, 2.76), (math.cos(a) * .24, math.sin(a) * .24, 3.2), .018, G, n=6); box(b, (math.cos(a) * .3, math.sin(a) * .3, 2.95), (.34, .025, .3), dull('#16243f', '#22355a', .3), (0, 0, a - PI / 2))
    flatplate(b, disc(.33, 24), .03, G, (0, 0, 3.2)); lathe(b, (0, 0, 3.21), [(.11, 0), (.12, .03), (.1, .07), (.095, .09)], dark, UP, 24); L = hexc('#27c46a'); lathe(b, (0, 0, 3.3), [(.095, 0), (.1, .02), (.1, .13), (.08, .17), (0, .19)], lambda p, u, v: L * (.75 + .25 * np.abs(np.sin(v * 18)))[..., None], UP, 24, glow=lambda p, u, v: np.broadcast_to(L * .25, p.shape))
    for i in range(3): a = i * 2 * PI / 3; pipe(b, bent([(math.cos(a) * .3, math.sin(a) * .3, 3.2), (math.cos(a) * .22, math.sin(a) * .22, 3.72), (0, 0, 3.8)], .1), .014, G, 6)
    lathe(b, (0, 0, 3.78), [(0, 0), (.3, .0), (.31, .012), (.16, .34), (.015, .63), (0, .635)], G, UP, 32)
    lathe(b, (0, 0, 0), [(.16, -.9), (.16, -1.9), (.3, -1.92), (.3, -2.1), (0, -2.12)], b.real(grown(lambda p, u, v: rust(p, u, v), '#3f4a26', 0, .1, scale=2)), UP, 24)
    for i in range(12): ring(b, (0, 0, -2.2 - i * .16), .065, .024, rust, (PI / 2, 0, PI / 2 * (i % 2)), 12, 5)
    # The rest of the chain is simpler: flat links, turned a quarter each time, down to a concrete sinker on the seabed.
    for i in range(62): z = -4.12 - i * .16; pipe(b, [(0, 0, z + .1), (0, 0, z - .1)], .075, rust, 5, .42, wide=(1, 0, 0) if i % 2 else (0, 1, 0))
    box(b, (0, 0, -14.3), (1.5, 1.5, .9), b.real(grown(dull('#8b8a80', '#6c6d64', .3, scale=3), '#3f4a26', -13.9, .3, scale=2)), (0, 0, .3), bevel=.06); ring(b, (0, 0, -13.86), .12, .03, rust, (PI / 2, 0, 0), 14, 6)
    return b.make('channel-buoy', True, .55)


@life('seabed-core-sampler', 'z')
def _():
    # A gravity corer that has just dropped into the mud: a stack of lead weights with fins above a long steel barrel, and the ship's wire going up.
    b = Kit(); lead = dull('#6d7276', '#54585b', .4, dark=.2); mud = hexc('#8d7f68')
    def barrel(p, u, v): return mix(dull('#7f868a', '#8a5a3a', .25, scale=20)(p, u, v), mud * (.8 + .4 * fbm(p, 14))[..., None], sstep(1.75, 1.35, p[..., 2] + .5 * fbm(p, 5)))
    lathe(b, (0, 0, 0), [(.052, 0), (.058, .1), (.06, .14), (.06, .15), (.053, .16), (.053, 1.6), (.053, 3.0), (.075, 3.01), (.075, 3.12)], b.real(barrel), UP, 24)
    for z in (1.55,): lathe(b, (0, 0, z), [(.054, 0), (.072, .01), (.072, .13), (.054, .14)], steel, UP, 24)
    for i in range(4): lathe(b, (0, 0, 3.1 + i * .135), [(.06, 0), (.225, .002), (.235, .012), (.235, .115), (.225, .127), (.06, .129)], lead, UP, 36); [rod(b, (math.cos(a) * .15, math.sin(a) * .15, 3.1 + i * .135 + .12), (math.cos(a) * .15, math.sin(a) * .15, 3.1 + i * .135 + .14), .02, steel, n=6) for a in (.5, .5 + PI)]
    lathe(b, (0, 0, 3.63), [(.09, 0), (.09, .03), (.05, .06), (.05, .75), (.06, .76), (.06, .82), (0, .84)], yellow, UP, 22)
    for i in range(4): a = i * PI / 2 + PI / 4; M = turned(0, 0, a); q = np.array([(.045, 0, 3.72), (.27, 0, 3.84), (.27, 0, 4.22), (.045, 0, 4.34)]) @ M.T; sheet(b, q, yellow, thick=.006, n=6)
    ring(b, (0, 0, 4.36), .31, .014, yellow, n=36, m=8); rods(b, [((math.cos(a) * .05, math.sin(a) * .05, 4.36), (math.cos(a) * .31, math.sin(a) * .31, 4.36)) for a in np.arange(4) * PI / 2 + PI / 4], .012, yellow, 6)
    ring(b, (0, 0, 4.53), .06, .016, chrome, (PI / 2, 0, 0), 18, 7); lathe(b, (0, 0, 4.6), [(0, 0), (.035, .01), (.035, .13), (.012, .2)], chrome, UP, 14); pipe(b, smooth([(0, 0, 4.75), (.05, .02, 5.2), (.02, .1, 5.7), (-.05, .1, 6.3)], 22), np.linspace(.01, .007, 22), wire, 6)
    return b.make('seabed-core-sampler', False, .6)


@life('coral-nursery-frame')
def _():
    # A floating nursery table: a panel of aluminium diamond mesh, 2.0 by 1.2 m, held up by a drum of air and down by two concrete blocks, with small corals tied on.
    b = Kit(); al = dull('#a9b0a8', '#6f7d62', .4, scale=12); z0 = 1.35; rng = np.random.default_rng(7); X, Y_ = .6, 1.0
    tilt = lambda x, y: z0 + .025 * math.sin(y * 2) + .012 * x
    pipe(b, bent([(-X, -Y_, tilt(-X, -Y_)), (X, -Y_, tilt(X, -Y_)), (X, Y_, tilt(X, Y_)), (-X, Y_, tilt(-X, Y_))], .03, True), .012, al, 6)
    s = .16  # the diamonds
    for sg in (1, -1):
        for k in np.arange(-X - 2 * Y_, X + 2 * Y_, s):
            pts = [];
            for y in (-Y_, Y_): pts.append((k + sg * (y + Y_) * .6 if sg > 0 else -k + sg * (y + Y_) * .6, y))
            (x0, y0), (x1, y1) = pts; m = (x1 - x0) / (y1 - y0); lo, hi = sorted(((-X - x0) / m + y0, (X - x0) / m + y0)); lo, hi = max(lo, -Y_), min(hi, Y_)
            if hi - lo < .05: continue
            q = [(x0 + m * (y - y0), y, tilt(x0 + m * (y - y0), y)) for y in (lo, hi)]; rod(b, q[0], q[1], .0045, al, n=4)
    cols = [('#9a7a4a', '#e6dcc0'), ('#b58aa8', '#efe2ee'), ('#7f8f4c', '#dfe6b0'), ('#5f7fae', '#d5e2f2'), ('#c49a62', '#f2e6cc'), ('#8c5f4a', '#e4cdb8')]
    for i in range(9):
        for j in range(5):
            x, y = (j - 2) * .235 + rng.normal(0, .025), (i - 4) * .215 + rng.normal(0, .025); c0, c1 = cols[(i // 2 + j) % 6]; base = np.array([x, y, tilt(x, y)]); r = rng.uniform(.05, .095); kind = (i // 2 + j) % 3; A, B = hexc(c0), hexc(c1)
            paint = lambda p, u, v, A=A, B=B: mix(np.broadcast_to(A, p.shape), B, sstep(.75, 1., v)) * (.82 + .36 * noise(p, 120))[..., None]
            if kind == 2:
                a = np.linspace(0, 2 * PI, 11)[:, None]; h = np.linspace(0, 1, 5)[None]; R = r * (.25 + .85 * h**.8) * (1 + .12 * np.sin(a * 5 + i)); grid(b, np.stack([x + np.cos(a) * R * np.minimum(1, (1 - h) * 40 + (h < 1)), y + np.sin(a) * R * np.minimum(1, (1 - h) * 40 + (h < 1)), base[2] + h * r * .55 + 0 * a], -1), paint, bump=lambda p, u, v: noise(p, 120)); grid(b, np.stack([np.concatenate([x + np.cos(a) * R[:, -1:] , 0 * a + x], 1), np.concatenate([y + np.sin(a) * R[:, -1:], 0 * a + y], 1), np.concatenate([0 * a + base[2] + r * .55, 0 * a + base[2] + r * .45], 1)], -1), paint)
            else:
                for k in range(7 if kind else 6): an = k * 2.4 + i; le = rng.uniform(.4, .85) if k else .1; d = np.array([math.cos(an) * le, math.sin(an) * le, 1.]); e = base + d * r * (1.25 if kind == 0 else .85); rod(b, base + [0, 0, -.006], e, r * (.17 if kind == 0 else .26), paint, r * (.09 if kind == 0 else .22), 7)
    for sg in (1, -1):  # a concrete block under each end, with its rope
        y = sg * .82; box(b, (0, y, .1), (.39, .19, .19), dull('#9b988c', '#6d7356', .45, scale=6)); [box(b, (dx, y, .197), (.13, .11, .01), dull('#2c2d28')) for dx in (-.09, .09)]
        for s2 in (1, -1): rope(b, [(s2 * .03, y, .19), (s2 * .3, y + sg * .03, .8), (s2 * .55, y + sg * .1, tilt(s2 * .55, y))], .007, dull('#c9c4ae', '#8a8a66', .4), 60, 6, 24)
    drum = dull('#d9dde0', '#a8b0a0', .3); lathe(b, (-.17, 0, z0 - .16), [(0, 0), (.1, .003), (.125, .02), (.128, .06), (.128, .3), (.125, .33), (.1, .345), (0, .35)], drum, SIDE, 26); [ring(b, (dx, 0, z0 - .16), .131, .005, dull('#2f5f9a'), (0, PI / 2, 0), 24, 5) for dx in (-.08, .1)]
    return b.make('coral-nursery-frame', True, .8)


@life('reef-ball', 'x')
def _():
    # A hollow concrete dome with round holes for fish to swim through, rough, with young corals, sponges and weed on it.
    b = Kit(); H, R = .9, .61; nu, nv = 260, 110; a = np.linspace(0, 2 * PI, nu)[:, None]; t = np.linspace(0, 1, nv)[None]
    el = t * PI / 2 * .97; r = R * np.cos(el)**.62; z = H * np.sin(el)**.95; P = np.stack([np.cos(a) * r, np.sin(a) * r, np.broadcast_to(z, (nu, nv))], -1)
    holes = [((2 * PI * i / 5) + .2, .27, .15) for i in range(5)] + [((2 * PI * i / 6), .56, .11) for i in range(6)] + [((2 * PI * i / 4) + .4, .77, .07) for i in range(4)]; H_ = []
    for an, h, rr in holes: e = math.asin(h**(1 / .95)); q = R * math.cos(e)**.62; H_.append((np.array([math.cos(an) * q, math.sin(an) * q, h * H]), rr))
    H_.append((np.array([0, 0, H]), .25))
    for c, rr in H_:  # put the points nearest to the edge of a hole on it, so that the edge is round
        d = np.linalg.norm(P - c, axis=-1) / rr; near = (np.abs(d - 1) * rr < .0105) & (P[..., 2] > .02); P = np.where(near[..., None], c + (P - c) / np.maximum(d, .1)[..., None], P)
    D = np.min([np.linalg.norm(P - c, axis=-1) / rr for c, rr in H_], 0); wob = .012 * (fbm(P, 7) - .5) * 2; mid = np.array([0, 0, .4]); out = P - mid; k = 1 + wob / R
    dent = sstep(.999, .97, D); P = mid + out * (k - .3 * dent)[..., None]; P[..., 2] = np.maximum(P[..., 2], 0)
    con, wet_, pink, weed = hexc('#a7a08d'), hexc('#6f6a5a'), hexc('#a8707c'), hexc('#6d7440')
    def paint(p, u, v):
        e_ = v * PI / 2 * .97; q = R * np.cos(e_)**.62; s_ = np.stack([np.cos(u * 2 * PI) * q, np.sin(u * 2 * PI) * q, H * np.sin(e_)**.95], -1); d = sstep(1.01, .985, np.min([np.linalg.norm(s_ - c, axis=-1) / rr for c, rr in H_], 0)); n = fbm(p, 9, 3); c = mix(np.broadcast_to(con, p.shape), wet_, sstep(.4, .65, n)); c = mix(c, weed, sstep(.5, .62, fbm(p, 6, 8)) * .75); c = mix(c, pink, sstep(.58, .64, fbm(p, 8, 14)) * .7)
        c = c * (1 - .35 * (1 - sstep(.05, .35, cells(p, 26, 3))))[..., None] * (.8 + .4 * noise(p, 90))[..., None]; return mix(c, hexc('#0c1416'), d)
    grid(b, P, paint, bump=lambda p, u, v: 1 - np.minimum(cells(p, 34), .7) + fbm(p, 60) * .6, share=1.); rng = np.random.default_rng(3)
    for i in range(16):
        for _ in range(40):
            an, h = rng.uniform(0, 2 * PI), rng.uniform(.12, .95); e = math.asin(h**(1 / .95)); q = R * math.cos(e)**.62; c = np.array([math.cos(an) * q, math.sin(an) * q, h * H])
            if min(np.linalg.norm(c - x) / rr for x, rr in H_) > 1.3: break
        o = (c - mid) / np.linalg.norm(c - mid); s = rng.uniform(.03, .06)
        if i % 4 == 0: b.hard.ball(c + o * s * .2, (s * 1.4, s * 1.4, s), lambda p, u, v: hexc('#a98c3e') * (.55 + .7 * cells(p, 70))[..., None], 16, 10)
        elif i % 4 == 1: [rod(b, c, c + (o + rng.normal(0, .45, 3)) * s * 2, s * .22, dull('#8d6b3f', '#c7ad7a', .3), s * .16, 7) for _ in range(6)]
        elif i % 4 == 2: lathe(b, c - o * .01, [(s * .5, 0), (s * .8, s), (s * .75, s * 1.7), (s * .45, s * 1.75), (s * .3, s * 1.0)], dull('#8a4d78', '#a86a90', .4), (0, 0, 0) if o[2] > .5 else (-PI / 2 * .5 * o[1], PI / 2 * .5 * o[0], 0), 14)
        else: [pipe(b, smooth([c, c + o * s + rng.normal(0, .02, 3), c + o * s * 2.2 + [rng.normal(0, .03), rng.normal(0, .03), .04]], 6), np.linspace(.008, .003, 6), dull('#59662f', '#7d8a45', .4), 5) for _ in range(5)]
    return b.make('reef-ball', False, .95, 1.)


# --- dive gear ------------------------------------------------------------------------------------------
@life('scuba-tank', 'z')
def _():
    # An aluminium cylinder of 11 litres, 18.4 cm across, with a rubber boot and a valve: the outlet looks at the diver's back (+Y), and the knob is on the right (+X).
    b = Kit(); Y, A = hexc('#e3a90e'), hexc('#c4cacc')
    def paint(p, u, v): z = p[..., 2]; c = mix(np.broadcast_to(Y, p.shape), A, sstep(.548, .552, z)); return c * (.92 + .14 * fbm(p, 5, 2))[..., None]
    lathe(b, (0, 0, 0), [(.0918, .02), (.092, .06), (.092, .54), (.0905, .57), (.083, .605), (.066, .635), (.043, .655), (.032, .664), (.031, .676), (.0, .6765)], b.real(paint), UP, 48)
    lathe(b, (0, 0, 0), [(0, 0), (.09, 0), (.0975, .006), (.0975, .09), (.0955, .096), (.092, .097)], rubber, UP, 48, bump=lambda p, u, v: np.abs(np.sin(u * 40 * PI))**.4)
    lathe(b, (0, 0, .67), [(.026, 0), (.026, .012), (.021, .014), (.0165, .02), (.0165, .064), (.014, .07), (0, .071)], chrome, UP, 24); box(b, (0, .004, .714), (.031, .034, .042), chrome, bevel=.2); lathe(b, (0, .02, .714), [(.0125, 0), (.0125, .004), (.0095, .005), (.0095, .0035), (.004, .003), (0, .003)], black, ALONG, 18)
    rod(b, (.01, 0, .714), (.045, 0, .714), .0095, chrome); lathe(b, (.04, 0, .714), [(0, 0), (.016, .001), (.019, .006), (.019, .026), (.015, .031), (0, .032)], rubber, SIDE, 24, bump=lambda p, u, v: np.abs(np.sin(u * 8 * PI))**.5)
    return b.make('scuba-tank', False, .35)


@life('buoyancy-jacket', 'z')
def _():
    # A buoyancy jacket as it hangs on a tank: the band round the tank, the back plate, shoulder straps, pockets, and the inflator hose over the left shoulder (-X).
    b = Kit(); cloth, blue = dull('#23272b', '#31363b', .3, scale=20, dark=.25), dull('#1d5f9a', '#174a7a', .3, scale=20, dark=.2)
    b.loft([(0, .135, .1), (0, .137, .3), (0, .137, .46), (0, .133, .585)], [(0, .1), (.2, .165), (.55, .175), (.85, .15), (1, .1)], [(0, .012), (.3, .028), (.7, .026), (1, .014)], 3., up=(0, 1, 0))
    b.loft([(0, .118, .1), (0, .12, .52)], .055, .016, 3.5, up=(0, 1, 0), tag='plate')
    for sg in (1, -1):
        b.loft([(sg * .1, .135, .3), (sg * .185, .165, .29), (sg * .225, .25, .27), (sg * .2, .345, .245), (sg * .115, .4, .225)], [(0, .026), (.3, .032), (.65, .034), (1, .02)], [(0, .17), (.3, .15), (.6, .11), (1, .085)], 3., tag='lobe')
        b.loft([(sg * .205, .305, .235), (sg * .165, .385, .225)], .03, .065, 4., tag='pocket')
        b.loft([(sg * .15, .385, .28), (sg * .15, .39, .38), (sg * .135, .345, .5), (sg * .11, .255, .597), (sg * .095, .17, .6), (sg * .085, .13, .53)], [(0, .055), (.35, .046), (.7, .04), (1, .035)], [(0, .012), (.5, .014), (1, .012)], 3., up=(sg * .2, 1, .1), tag='strap')
    def paint(p, n):
        k = b.k; e, _ = b.near(p, 'pocket'); s, t = b.near(p, 'strap'); l, _ = b.near(p, 'lobe'); c = cloth(p, 0, 0); c = mix(c, blue(p, 0, 0), sstep(1.35, 1.15, s) * sstep(.1, .14, t) * (1 - sstep(.62, .66, t))); c = mix(c, blue(p, 0, 0), sstep(1.3, 1.1, e) * .9)
        z = p[..., 2] / k; return mix(c, hexc('#8e959a'), sstep(.0035, .002, np.abs(z - .2)) * (l < 1.3) * .8)
    web, buckle = dull('#121416', '#26292c', .3), dull('#1a1c1f', '#34383c', .3)
    for z in (.34, .47):
        q = [(math.cos(a) * .0975, math.sin(a) * .0975, z) for a in np.linspace(PI * .5, PI * 2.5, 40)]; pipe(b, q, .025, web, 8, .1, (0, 0, 1)) if False else lathe(b, (0, 0, z), [(.094, -.025), (.0965, -.0245), (.0965, .0245), (.094, .025)], web, UP, 44, bump=lambda p, u, v: noise(p, 300) * .5)
        box(b, (-.03, -.101, z), (.072, .014, .058), buckle, bevel=.25); box(b, (.0, .105, z), (.12, .03, .05), web)
    # Straps with their buckles, metal rings, and the bags' valves.
    pipe(b, smooth([(-.115, .425, .19), (0, .44, .188), (.115, .425, .19)], 12), .019, web, 8, .12, wide=(0, 0, 1)); box(b, (0, .445, .188), (.075, .016, .05), buckle, bevel=.3); pipe(b, smooth([(-.13, .405, .4), (0, .425, .4), (.13, .405, .4)], 12), .0125, web, 8, .16, wide=(0, 0, 1)); box(b, (0, .428, .4), (.05, .013, .032), buckle, bevel=.3)
    for sg in (1, -1): ring(b, (sg * .15, .41, .335), .017, .0028, chrome, (PI / 2, 0, 0), 18, 6); ring(b, (sg * .185, .4, .175), .017, .0028, chrome, (PI / 2, 0, sg * .5), 18, 6); box(b, (sg * .145, .398, .31), (.05, .018, .034), buckle, bevel=.3)
    lathe(b, (.125, .13, .545), [(.024, 0), (.024, .012), (.015, .018), (0, .02)], buckle, (-1.2, .4, 0), 18); rod(b, (.125, .16, .55), (.13, .19, .5), .0025, white, n=5); pipe(b, smooth([(-.05, .13, .575), (-.03, .135, .625), (.03, .135, .625), (.05, .13, .575)], 14), .011, web, 8, .5)
    h = smooth([(-.085, .15, .59), (-.115, .215, .642), (-.15, .31, .585), (-.165, .4, .45), (-.16, .44, .34)], 60); pipe(b, h, .0125 + .0022 * np.sin(np.arange(60) * PI * .9), rubber, 12); lathe(b, (-.085, .145, .575), [(.022, 0), (.022, .012), (.014, .022)], buckle, UP, 16); box(b, (-.16, .447, .305), (.034, .036, .075), buckle, bevel=.3); lathe(b, (-.16, .447, .27), [(.0, -.02), (.012, -.018), (.012, 0)], buckle, UP, 14)
    lathe(b, (-.143, .447, .318), [(.008, 0), (.008, .006), (0, .007)], dull('#c9301e'), SIDE, 12); lathe(b, (-.16, .447, .283), [(.0, 0), (.007, .0), (.007, .022), (0, .023)], dull('#d8d8d2'), ALONG, 12)
    return b.make('buoyancy-jacket', False, .85, .8, paint, .0085, 3)


@life('regulator', 'z')
def _():
    # A regulator as it sits on a tank: the first stage clamped to the valve, the mouthpiece and the yellow spare one over the right shoulder (+X), the gauge and the inflator hose on the left.
    b = Kit(); hose = dull('#16181a', '#26292b', .2); z = .714; q = np.array([0, .038, z])
    yoke = bent([(-.0, .034, z), (-.027, .032, z), (-.027, -.048, z), (.027, -.048, z), (.027, .032, z), (0, .034, z)], .012); pipe(b, yoke, .0095, chrome, 8, .8, (0, 0, 1)); rod(b, (0, -.02, z), (0, -.066, z), .006, chrome); lathe(b, (0, -.062, z), [(0, 0), (.016, -.002), (.018, -.008), (.018, -.02), (.013, -.026), (0, -.027)], black, ALONG, 20)
    lathe(b, q, [(.0, -.014), (.012, -.013), (.0135, 0), (.02, .004), (.0235, .01), (.0235, .03), (.0215, .034), (.0265, .038), (.0265, .066), (.022, .072), (0, .073)], chrome, ALONG, 28); lathe(b, q + [0, .046, 0], [(.0268, 0), (.0275, .002), (.0275, .014), (.0268, .016)], black, ALONG, 28)
    def end(p, d, r=.0065, l=.02): p = np.array(p, float); d = np.array(d, float) / np.linalg.norm(d); rod(b, p, p + d * l, r, chrome)
    def run(pts, r=.0055, paint=hose, n=46): pipe(b, smooth(pts, n), r, paint, 9); end(pts[0], np.array(pts[1]) - pts[0], r * 1.25); end(pts[-1], np.array(pts[-2]) - pts[-1], r * 1.25)
    yel = dull('#e8c21a', '#caa51a', .15); s1, s2 = np.array([.19, .445, .385]), np.array([.175, .455, .16])
    run([(.024, .062, z + .006), (.075, .075, z + .035), (.15, .16, z + .0), (.215, .3, .58), (.245, .4, .46), (.225, .455, .4)]); run([(.024, .088, z - .004), (.085, .12, z + .012), (.18, .2, .62), (.25, .33, .47), (.27, .43, .28), (.215, .465, .17)], .0055, yel, 54)
    run([(-.024, .062, z + .004), (-.06, .08, z + .02), (-.1, .16, .685), (-.14, .27, .62), (-.182, .385, .47), (-.185, .44, .36), (-.168, .455, .29)], .0045); run([(-.022, .09, z - .006), (-.07, .12, z + .0), (-.17, .22, .615), (-.235, .33, .45), (-.235, .42, .27), (-.2, .45, .165)], .0045)
    for s, cover, tilt in ((s1, black, .15), (s2, yel, -.1)):  # a second stage: its cover looks outwards, and the mouthpiece looks back at the diver
        t = (-PI / 2, tilt, 0); lathe(b, s, [(0, -.026), (.022, -.024), (.031, -.014), (.034, 0), (.0345, .01), (.033, .016)], black, ALONG, 26); lathe(b, s + [0, .012, 0], [(.0355, -.002), (.036, .006), (.033, .012), (.024, .015), (.023, .0125), (.012, .0165), (0, .0175)], cover, ALONG, 28, bump=lambda p, u, v: np.abs(np.sin(u * 12 * PI)) * (v < .5) * .8)
        rod(b, s + [.03, -.004, .002], s + [.052, -.004, .006], .0085, chrome); pipe(b, bent([s + [-.026, -.006, -.026], s + [0, -.004, -.044], s + [.026, -.006, -.026]], .02), [.008, .01] + [.012] * 3 + [.01, .008], black, 8, .8); pipe(b, [s + [0, -.02, -.008], s + [0, -.05, -.01]], .013, rubber, 10, .62, (0, 0, 1)); pipe(b, bent([s + [-.024, -.058, -.01], s + [0, -.05, -.01], s + [.024, -.058, -.01]], .012), .011, rubber, 8, .5, (0, 1, 0))
    g = np.array([-.19, .458, .125]); box(b, g, (.058, .024, .1), rubber, (.0, .0, 0), bevel=.35); lathe(b, g + [0, .009, .02], [(.025, 0), (.026, .007), (.023, .009), (.022, .0065)], black, ALONG, 24)
    def dial(p, u, v): a = u * 2 * PI; w = hexc('#eceee8'); c = np.broadcast_to(w, p.shape); c = mix(c, hexc('#c22c1c'), (v < .35) * ((a > PI * 1.05) & (a < PI * 1.35))); return mix(c, hexc('#101214'), ((v < .3) & (np.abs((a * 8 / PI) % 1 - .5) > .42)) | (np.abs(a - PI * .3) < .1 * (1 - v) + .02))
    lathe(b, g + [0, .0155, .02], [(.0225, 0), (.015, .0003), (.006, .0004), (0, .0005)], dial, ALONG, 40)
    return b.make('regulator', False, .4)


@life('dive-computer')
def _():
    # A diver's wrist computer: a rounded case with one button on each side, a pale screen with depth and time, and a rubber strap closed in a loop.
    b = Kit(); z = .062; case = dull('#1c1f23', '#30353a', .2, dark=.1); lathe(b, (0, 0, z), [(0, 0), (.026, 0), (.031, .003), (.0325, .008), (.0315, .0125), (.028, .015), (.0265, .0145)], case, UP, 40); lathe(b, (0, 0, z + .0126), [(.029, 0), (.0305, .001), (.0295, .0035), (.0268, .004)], dull('#8b9195'), UP, 40)
    seg = {'1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', '0': 'abcdef'}
    def screen(p, u, v):
        q = p / b.k; x, y = q[..., 0], q[..., 1]; c = np.broadcast_to(hexc('#a9b7a4'), p.shape); ink = np.zeros(x.shape, bool)
        def digit(ch, cx, cy, w, h):
            t = w * .13; m = np.zeros(x.shape, bool); X, Y = x - cx, y - cy; bar = lambda y0: (np.abs(Y - y0) < t) & (np.abs(X) < w * .38); up = lambda x0, y0: (np.abs(X - x0) < t) & (np.abs(Y - y0) < h * .21)
            for s in seg[ch]: m |= {'a': bar(h / 2), 'g': bar(0), 'd': bar(-h / 2), 'b': up(w / 2, h / 4), 'c': up(w / 2, -h / 4), 'f': up(-w / 2, h / 4), 'e': up(-w / 2, -h / 4)}[s]
            return m
        for ch, cx in (('1', -.0145), ('8', -.005), ('4', .0085)): ink |= digit(ch, cx, .007, .0065, .012)
        ink |= np.hypot(x - .0018, y - .0008) < .0008
        for ch, cx in (('3', -.012), ('2', -.005), ('4', .006), ('5', .013)): ink |= digit(ch, cx, -.0105, .0045, .008)
        ink |= (np.abs(y + .0027) < .0003) & (np.abs(x) < .021); return mix(c, hexc('#141a16'), ink * .92)
    grid(b, np.stack([np.stack([np.cos(a) * r, np.sin(a) * r, np.full_like(a, z + .0155)], -1) for a in [np.linspace(0, 2 * PI, 41)] for r in (.027, .02, .012, .005, 0)], 1), screen, bump=lambda p, u, v: 0 * u)
    for s in (1, -1): rod(b, (s * .03, .004, z + .007), (s * .036, .004, z + .007), .0042, chrome)
    for s in (1, -1): box(b, (0, s * .031, z + .005), (.03, .012, .009), case, (-s * .35, 0, 0), bevel=.3)
    q = smooth([(0, .033, z + .004), (0, .046, z - .012), (0, .046, z - .036), (0, .028, .008), (0, 0, .002), (0, -.028, .008), (0, -.046, z - .036), (0, -.046, z - .012), (0, -.033, z + .004)], 60); pipe(b, q, .0125, rubber, 10, .13, wide=(1, 0, 0), bump=lambda p, u, v: (np.abs((v * 26) % 1 - .5) > .32) * .8)
    box(b, (0, -.043, .018), (.031, .006, .014), chrome, (.35, 0, 0), bevel=.25); ring(b, (0, .035, .012), .0135, .0028, rubber, (PI / 2 - .6, 0, 0), 20, 6); return b.make('dive-computer', False, .4)


@life('mask-and-snorkel', 'z')
def _():
    # A mask with two lenses, a nose pocket and a strap, and a snorkel clipped to the strap on the diver's left (-X). The glass looks to +Y.
    b = Kit(); sil, frame_ = dull('#1a1c1f', '#2b2e32', .25, dark=.1), dull('#1f6fae', '#1a5a8c', .15, dark=.08); n = 72; a = np.linspace(0, 2 * PI, n + 1); W, H = .083, .047
    def rim(k, y, dz=0.): c, s = np.cos(a), np.sin(a); x = np.sign(c) * np.abs(c)**.75 * W * k; z = np.sign(s) * np.abs(s)**.8 * H * k; nose = np.exp(-(x / .021)**2) * (s < 0); z = z + nose * H * .42 * (1 if y > -.02 else .75); return np.stack([x, y + .0 * x - .9 * np.maximum(np.abs(x) - .03, 0)**1.15 * (1.6 if y < -.02 else .9), z + dz], -1)
    grid(b, np.stack([rim(.93, .004), rim(1., .006), rim(1.03, .001), rim(1.02, -.012), rim(.97, -.016)], 1), frame_); grid(b, np.stack([rim(.98, -.012), rim(.94, -.024), rim(.93, -.036), rim(.985, -.05), rim(1.05, -.058), rim(1.07, -.056), rim(.98, -.046)], 1), sil)
    G = hexc('#8fb6bd')
    for sg in (1, -1):
        t = np.linspace(0, 2 * PI, 37)[:, None]; k = np.linspace(1, 0, 6)[None]; c, s = np.cos(t), np.sin(t); x = sg * (.0415 + .034 * np.sign(c) * np.abs(c)**.7 * k); z = (.036 * np.sign(s) * np.abs(s)**.75 + .003 - .012 * (c < 0) * (s < 0) * np.abs(c * s)) * k + .002; y = .0035 - .9 * np.maximum(np.abs(x) - .03, 0)**1.15 * .9; grid(b, np.stack([x, y + 0 * x, z], -1), b.real(lambda p, u, v, s0=sg: mix(mix(np.broadcast_to(hexc('#27414b'), p.shape), G, sstep(-.03, .05, p[..., 2] + p[..., 0] * .3) * .75), hexc('#eef7f8'), (np.abs(p[..., 0] - s0 * .04 + p[..., 2] * .7 - .012) < .0035) * .7)), bump=lambda p, u, v: 0 * u)
        box(b, (sg * .087, -.018, .008), (.01, .024, .026), frame_, (0, 0, -sg * .35), bevel=.3)
    pipe(b, smooth([(-.016, .003, -.03), (0, .017, -.052), (.016, .003, -.03)], 12), [.012, .014, .015, .016, .017, .017, .017, .017, .016, .015, .014, .012], sil, 12, 1.); box(b, (0, .004, .012), (.011, .008, .055), frame_, bevel=.35)
    q = smooth([(-.09, -.022, .008), (-.1, -.07, .012), (-.075, -.14, .03), (0, -.17, .04), (.075, -.14, .03), (.1, -.07, .012), (.09, -.022, .008)], 50); pipe(b, q, [.011 + .012 * math.exp(-((i - 25) / 9)**4) for i in range(50)], sil, 10, .1, wide=(0, 0, 1))
    tube = smooth([(-.112, -.05, .33), (-.113, -.052, .2), (-.112, -.05, .05), (-.11, -.03, -.05), (-.1, .0, -.1), (-.075, .022, -.118), (-.045, .024, -.105)], 80); yel = dull('#dfe3e2', '#c3c9c8', .15, dark=.05); C2 = dull('#e0541c', '#c44a1a', .1)
    pipe(b, tube[:52], .0108, yel, 14); pipe(b, tube[50:], [.0125 + .0012 * math.sin(i * 1.9) for i in range(30)], sil, 14); lathe(b, (-.112, -.05, .3), [(.0112, 0), (.0116, .001), (.0116, .034), (.009, .035)], C2, UP, 18); lathe(b, (-.112, -.05, .045), [(.0112, 0), (.015, .002), (.015, .018), (.0112, .02)], sil, UP, 18); box(b, (-.105, -.052, .014), (.012, .03, .034), sil, bevel=.3); lathe(b, (-.09, .012, -.135), [(0, 0), (.011, .001), (.012, .02)], sil, UP, 14)
    pipe(b, [(-.05, .024, -.108), (-.02, .012, -.098)], .012, sil, 10, .6, (0, 0, 1)); pipe(b, bent([(-.017, .012, -.075), (-.017, .008, -.1), (-.017, .012, -.123)], .02), .009, sil, 8, .5, (1, 0, 0))
    return b.make('mask-and-snorkel', False, .3)


@life('fins')
def _():
    # A pair of open-heel fins on the slatted wooden bench of the Boat, where the smaller gear is laid out too. The bench is 1.7 m long.
    b = Kit(); L, W, T = 1.7, .44, .45; wood_ = lambda k: wood('#b98d5a', grain=1, plank=1., seam=0, across=0)
    for i in range(4): box(b, ((i - 1.5) * .112, 0, T - .0125), (.1, L, .025), wood_(i), bevel=.18)
    for y in (-.68, .68):
        box(b, (0, y, T - .05), (W - .04, .05, .05), wood_(0)); [box(b, (sg * .17, y, (T - .07) / 2), (.05, .06, T - .07), wood_(0), (0, -sg * .06, 0)) for sg in (1, -1)]; box(b, (0, y, .14), (.33, .035, .05), wood_(0))
    box(b, (0, 0, .14), (.05, 1.36, .05), wood_(0))
    blue, blk = dull('#1b5f9c', '#174f82', .2, dark=.12), dull('#17191c', '#2a2d31', .25, dark=.15)
    for sg, dx, yaw in ((1, .108, -.05), (-1, -.108, .04)):
        M = turned(0, 0, yaw); o = np.array([dx, .5, T]); put_ = lambda P: np.asarray(P, float) @ M.T + o; hl = .0
        u = np.linspace(-1, 1, 19)[:, None]; v = np.linspace(0, 1, 15)[None]; w = curve([(0, .058), (.25, .075), (.6, .092), (.9, .1), (1, .101)], v[0])[None]; y = .02 + .4 * v + .018 * (1 - u**2) * v**6 - .012 * np.abs(u)**3 * v; z = .014 + .012 * v**2 + .0 * u; top = np.stack([u * w, y, z + .0035 * np.cos(u * PI * 3.5) * sstep(.05, .3, v)], -1); bot = top - [0, 0, .005]
        paint = lambda p, uu, vv: mix(blue(p, uu, vv), blk(p, uu, vv), np.maximum(sstep(.8, .86, np.abs(((uu * 2) % 1) * 2 - 1)), sstep(.12, .06, vv)))
        grid(b, put_(np.concatenate([top, bot[::-1]])), paint)
        for s2 in (1, -1): pipe(b, put_([(s2 * float(curve([(0, .058), (.25, .075), (.6, .092), (.9, .1), (1, .101)], np.array([t]))[0]), .0 + .4 * t, .016 + .012 * t * t) for t in np.linspace(-.12, .98, 14)]), np.linspace(.013, .006, 14), blk, 8, 1.25)
        # The foot pocket: open at the heel, with the toes under the root of the blade.
        yy = np.linspace(-.2, .06, 14)[None]; an = np.linspace(0, PI, 17)[:, None]; hw = curve([(-.2, .05), (-.1, .054), (0, .052), (.06, .036)], yy[0])[None]; hh = curve([(-.2, .03), (-.12, .075), (-.05, .07), (.02, .045), (.06, .022)], yy[0])[None]
        out = np.stack([np.cos(an) * hw, np.broadcast_to(yy, (17, 14)), .008 + np.sin(an)**.8 * hh], -1); inn = np.stack([np.cos(an) * (hw - .006), np.broadcast_to(yy, (17, 14)), .012 + np.sin(an)**.8 * (hh - .006)], -1); grid(b, put_(np.concatenate([out, inn[::-1], out[:1]])), blk); grid(b, put_(np.stack([out[:, 0], inn[:, 0]], 1)), blk)
        flatplate(b, [tuple(put_([(x, y, 0)])[0][:2]) for x, y in ((-.05, -.245), (.05, -.245), (.056, -.1), (.052, .06), (-.052, .06), (-.056, -.1))], .012, blk, (0, 0, T + .006))
        pipe(b, put_(smooth([(.052, -.175, .035), (.05, -.24, .05), (.03, -.285, .058), (0, -.298, .06), (-.03, -.285, .058), (-.05, -.24, .05), (-.052, -.175, .035)], 30)), .012, rubber, 8, .25, wide=(0, 0, 1)); [box(b, put_([(s2 * .057, -.17, .034)])[0], (.012, .035, .026), dull('#c9ced0'), (0, 0, yaw), bevel=.3) for s2 in (1, -1)]
    return b.make('fins', False, .6)


@life('underwater-camera', 'x')
def _():
    # A camera in an aluminium housing: a glass dome in front, a tray with two grips, and a flash on a jointed arm on each side.
    b = Kit(); body_, blk = dull('#30353b', '#454b52', .2, dark=.1), dull('#17191c', '#2a2d31', .25, dark=.12); zc = .095
    box(b, (0, 0, zc), (.17, .085, .125), body_, bevel=.22); box(b, (0, -.045, zc), (.155, .014, .11), dark, bevel=.2); box(b, (-.012, -.0535, zc + .004), (.075, .004, .055), lambda p, u, v: np.broadcast_to(hexc('#1d3a4a'), p.shape), bevel=.2); box(b, (0, -.005, zc + .072), (.07, .055, .025), body_, bevel=.3)
    for i in range(6): rod(b, (.055, -.052, zc + .04 - i * .016), (.055, -.059, zc + .04 - i * .016), .005, chrome, n=8)
    for x, z in ((.05, .066), (-.055, .066)): lathe(b, (x, 0, zc + z), [(.012, 0), (.012, .012), (.009, .014), (0, .014)], blk, UP, 14)
    lathe(b, (0, .04, zc), [(.058, 0), (.06, .003), (.06, .03), (.071, .036), (.073, .042), (.073, .052), (.069, .054)], blk, ALONG, 36)
    def dome(p, u, v): c = mix(np.broadcast_to(hexc('#0c171d'), p.shape), hexc('#2f5a69'), sstep(.8, .1, v)); c = mix(c, hexc('#05080a'), sstep(.62, .66, v)); return mix(c, hexc('#d5e8ec'), sstep(.06, .0, np.abs(v - .42)) * sstep(.3, .9, np.sin(u * 2 * PI + 5.3)) * .8)
    lathe(b, (0, .092, zc), [(.069, 0), (.063, .018), (.05, .033), (.032, .043), (.015, .0475), (0, .0485)], dome, ALONG, 36, bump=lambda p, u, v: 0 * u)
    box(b, (0, -.005, .022), (.34, .05, .012), blk, bevel=.25); box(b, (0, -.005, .005), (.3, .02, .01), blk)
    for sg in (1, -1):
        x = sg * .15; lathe(b, (x, -.005, .028), [(.012, 0), (.0165, .01), (.0155, .03), (.0175, .05), (.0155, .075), (.0165, .1), (.012, .112), (0, .113)], rubber, UP, 20, bump=lambda p, u, v: np.abs(np.sin(v * 26 * PI)) * .8); pipe(b, bent([(x, -.005, .135), (x, -.005, .15), (x, -.005, .163)], .01), .008, blk, 8)
        j = [np.array(v) for v in ((x, -.005, .165), (sg * .235, -.02, .262), (sg * .262, .045, .19))]
        for v in j: b.hard.ball(v, .0135, blk, 16, 10)
        for u0, v0 in zip(j, j[1:]): d = (v0 - u0) / np.linalg.norm(v0 - u0); rod(b, u0 + d * .012, v0 - d * .012, .0095, dull('#8a9196', '#6d7377', .2), n=12); [box(b, w0, (.04, .013, .034), blk, (0, sg * .85, 0), bevel=.3) for w0 in (u0,)]
        t = (-PI / 2 - .12, 0, sg * .12); s0 = j[2] + [0, -.02, -.035]; bottle(b, s0, .037, .115, blk, t, n=26, round_=.3); lathe(b, s0 + turned(*t) @ [0, 0, .108], [(.039, 0), (.043, .003), (.043, .02), (.038, .022), (.036, .018)], dull('#e06a1c', '#c25a1a', .1), t, 28); lathe(b, s0 + turned(*t) @ [0, 0, .124], [(.0365, 0), (.03, .006), (.018, .011), (0, .013)], lambda p, u, v: np.broadcast_to(hexc('#eef0e6'), p.shape) * (1 - .12 * (np.abs((v * 6) % 1 - .5) > .4))[..., None], t, 28)
        pipe(b, smooth([s0 + [0, -.004, .02], (sg * .25, -.07, .2), (sg * .17, -.05, .21), (sg * .07, .0, zc + .07)], 26), .0035, dull('#22262a'), 6)
    return b.make('underwater-camera', False, .4)


@life('dive-torch')
def _():
    # A diver's hand torch, 22 cm long: a ribbed grip, a wide head with a shiny reflector, a slide switch and a wrist cord.
    b = Kit(); yel, blk = dull('#e2b30f', '#c49a12', .12, dark=.08), dull('#191b1e', '#2b2e32', .25, dark=.12); z = .034
    lathe(b, (0, -.11, z), [(0, 0), (.016, .001), (.021, .006), (.022, .02), (.0215, .022), (.02, .026), (.02, .125), (.022, .13), (.026, .142), (.0325, .16), (.034, .165), (.034, .196), (.0325, .2), (.031, .2)], lambda p, u, v: mix(yel(p, u, v), blk(p, u, v), ((v > .3) & (v < .62)) | (v > .74)), ALONG, 36, bump=lambda p, u, v: (np.abs((v * 60) % 1 - .5) > .28) * ((v > .33) & (v < .6)) * .9)
    lathe(b, (0, .092, z), [(.031, .0), (.0295, -.004), (.021, -.018), (.009, -.028), (.006, -.029)], lambda p, u, v: np.broadcast_to(hexc('#c9d2d6'), p.shape) * (.6 + .5 * np.abs(np.sin(u * 3 * PI + 1)))[..., None], ALONG, 32, bump=lambda p, u, v: 0 * u); lathe(b, (0, .063, z), [(.008, 0), (.007, .005), (0, .007)], lambda p, u, v: np.broadcast_to(hexc('#fff3c8'), p.shape), ALONG, 12, glow=lambda p, u, v: np.broadcast_to(hexc('#5a5038'), p.shape))
    lathe(b, (0, .09, z), [(.0345, -.02), (.0365, -.018), (.0365, .0), (.0345, .003), (.0315, .002)], blk, ALONG, 36, bump=lambda p, u, v: np.abs(np.sin(u * 20 * PI)) * .8); box(b, (0, .022, z + .024), (.016, .034, .01), blk, bevel=.3); box(b, (0, .026, z + .03), (.011, .014, .006), dull('#c43a22'), bevel=.3)
    pipe(b, smooth([(0, -.105, z), (.02, -.13, .02), (.055, -.125, .005), (.075, -.07, .004), (.07, 0, .004), (.05, .03, .004), (.045, -.03, .004), (.05, -.09, .005), (.03, -.13, .012), (0, -.108, z - .006)], 60), .0024, dull('#23272b'), 6); lathe(b, (.066, .012, .005), [(0, -.006), (.006, -.005), (.006, .005), (0, .006)], yel, ALONG, 12)
    return b.make('dive-torch', False, .35)


@life('surface-marker-buoy', 'z')
def _():
    # A diver's orange marker tube, blown up and standing in the water, with its line going down to a finger spool.
    b = Kit(); O = hexc('#ee5a12'); a = np.linspace(0, 2 * PI, 41)[:, None]; t = np.linspace(0, 1, 46); z = -.36 + 1.6 * t; k = np.minimum(1, np.minimum(t, 1 - t) * 9)  # its welded ends are flat
    w, d = .086 + .036 * (1 - k)**1.5, .086 * np.maximum(1 - (1 - k)**2.2, .03); rip = 1 + .025 * (1 - k)[None] * np.sin(a * 9); P = np.stack([np.cos(a) * w * rip, np.sin(a) * d * rip, np.broadcast_to(z, (41, 46))], -1)
    def paint(p, u, v): c = O * (.9 + .2 * fbm(p, 7, 2))[..., None]; c = mix(c, hexc('#dfe3e2'), (np.abs(v - .8) < .028) | (np.abs(v - .7) < .012)); c = mix(c, O * .72, (np.abs(v - .035) < .006) | (np.abs(v - .965) < .006)); return c * (1 - .12 * (np.abs(np.abs(u - .5) - .25) < .006))[..., None]
    grid(b, P, paint, bump=lambda p, u, v: np.abs(np.sin(u * 22 * PI + fbm(p, 6) * 6)) * (np.exp(-(v / .12)**2) + np.exp(-((1 - v) / .12)**2)), share=1.)
    box(b, (0, 0, -.375), (.17, .008, .05), black, bevel=.3); ring(b, (0, 0, -.42), .02, .003, chrome, (PI / 2, 0, 0), 18, 6); lathe(b, (.05, .07, -.2), [(.011, 0), (.012, .012), (.008, .016), (0, .017)], black, ALONG, 14); pipe(b, smooth([(0, 0, -.43), (.004, .004, -1.), (.0, .01, -1.8), (.006, .0, -2.6)], 24), .0022, dull('#f2f2ea'), 6)
    lathe(b, (0, 0, -2.66), [(.018, -.022), (.045, -.022), (.046, -.018), (.024, -.012), (.024, .012), (.046, .018), (.045, .022), (.018, .022), (.018, -.022)], dull('#e9c21a'), SIDE, 32); lathe(b, (0, 0, -2.66), [(.024, -.013), (.036, -.012), (.036, .012), (.024, .013)], dull('#eeeee6', '#cfcfc4', .3), SIDE, 28, bump=lambda p, u, v: np.abs(np.sin(v * 9 * PI)))
    return b.make('surface-marker-buoy', False, .45)


@life('underwater-scooter')
def _():
    # A diver's tow scooter, 75 cm long: a battery body with a round nose, a propeller in a ring behind it, and a handle with a trigger.
    b = Kit(); yel, blk = dull('#e5b010', '#c6960f', .12, dark=.08), dull('#1c1f22', '#30343a', .25, dark=.12); z = .16
    lathe(b, (0, -.16, z), [(.05, 0), (.075, .04), (.093, .1), (.1, .14), (.1, .142), (.1, .38), (.1, .382), (.097, .42), (.08, .47), (.05, .5), (.02, .513), (0, .515)], lambda p, u, v: mix(yel(p, u, v), blk(p, u, v), v < .1), ALONG, 44)
    for y in (-.02, .222): lathe(b, (0, y, z), [(.1, -.006), (.104, -.004), (.104, .004), (.1, .006)], blk, ALONG, 44)
    for s in (1, -1): box(b, (s * .104, .1, z), (.008, .045, .018), chrome, bevel=.25)
    lathe(b, (0, -.36, z), [(.0, -.02), (.03, 0), (.045, .05), (.055, .16), (.055, .22)], blk, ALONG, 24); screw(b, (0, -.27, z), .115, dull('#d8dbd9', '#b5bab8', .2), ALONG, 3, .3, .75); lathe(b, (0, -.27, z), [(.128, -.075), (.133, -.078), (.142, -.03), (.14, .05), (.133, .07), (.128, .068), (.128, -.075)], yel, ALONG, 48)
    for i in range(6): a = i * PI / 3 + PI / 6; c, s = math.cos(a), math.sin(a); rod(b, (c * .05, -.17, z + s * .05), (c * .133, -.21, z + s * .133), .007, blk, n=8)
    pipe(b, bent([(-.075, -.17, z + .115), (-.075, -.2, z + .21), (.075, -.2, z + .21), (.075, -.17, z + .115)], .035), .012, blk, 10); pipe(b, [(-.045, -.2, z + .21), (.045, -.2, z + .21)], .016, rubber, 12, bump=lambda p, u, v: np.abs(np.sin(v * 14 * PI))); box(b, (.02, -.178, z + .2), (.03, .018, .014), dull('#c43a22'), (.4, 0, 0), bevel=.3); box(b, (0, -.165, z + .115), (.19, .05, .022), blk, bevel=.3)
    ring(b, (0, .02, z + .112), .02, .004, chrome, (0, PI / 2, 0), 18, 6); 
    for y in (.14, -.05): box(b, (0, y, .035), (.2, .05, .07), dull('#22262a', '#33383d', .3), bevel=.15, taper=(.55, 1))  # the feet of the rack on deck
    return b.make('underwater-scooter', False, .45)


@life('dive-flag', 'z')
def _():
    # Signal flag A as a stiff board 1 m tall, on a staff: white next to the staff, blue at the free end, which is cut like a swallow's tail. Staff at -X, so it flies towards +X.
    b = Kit(); h, w = 1., 1.2; z0 = 1.05; u = np.linspace(0, 1, 34)[:, None]; v = np.linspace(-1, 1, 33)[None]; end = w - .33 * (1 - np.abs(v)); x = u * end; y = .035 * np.sin(x * 5.2) * (x / w); Z = z0 + h / 2 + v * h / 2 - .02 * x; A = np.stack([x + .02, y, Z + 0 * x], -1); d = np.array([0, .004, 0]); W, B = hexc('#eceeec'), hexc('#1444a0')
    grid(b, np.concatenate([A + d, A[::-1] - d, A[:1] + d]), b.real(lambda p, u, v: mix(np.broadcast_to(W, p.shape), B, sstep(w / 2 + .018, w / 2 + .022, p[..., 0])) * (.93 + .1 * fbm(p, 5, 2))[..., None]), share=1.); pole = dull('#d9dcda', '#b8bdba', .2, dark=.08); rod(b, (0, 0, 0), (0, 0, z0 + h + .1), .018, pole, .015, 14); b.hard.ball((0, 0, z0 + h + .11), .028, dull('#d0a13a'), 16, 10)
    for z in (z0 + .06, z0 + h / 2, z0 + h - .06): lathe(b, (0, 0, z), [(.019, -.012), (.024, -.01), (.024, .01), (.019, .012)], chrome, UP, 16); box(b, (.03, 0, z), (.04, .014, .022), chrome, bevel=.2)
    lathe(b, (0, 0, 0), [(0, 0), (.07, 0), (.072, .008), (.03, .014), (.027, .12), (.02, .125)], zinc, UP, 22); return b.make('dive-flag', False, .7)


@life('dive-slate')
def _():
    # A white plastic slate, 20 by 15 cm, with a pencil on a cord and a diver's notes in pencil: a drawing of a fish, a line of the reef and tally marks.
    b = Kit(); w, h, r = .075, .1, .014; o = [(sx * (w - r) + r * math.cos(a0 + a), sy * (h - r) + r * math.sin(a0 + a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI)) for a in np.linspace(0, PI / 2, 5)]; ink = hexc('#4a4e54')
    def paint(p, u, v):
        q = p / b.k; x, y, z = q[..., 0], q[..., 1], q[..., 2]; c = np.broadcast_to(hexc('#eceeea'), p.shape) * (.95 + .08 * fbm(p, 6))[..., None]; l = np.zeros(x.shape); wob = (noise(p, 24, 3) - .5) * .003; X, Y = x + wob, y + wob; pen = lambda d, t=.0009: sstep(t * 1.5, t * .5, np.abs(d))
        e = np.hypot(X / .036, (Y - .035) / .017); l = np.maximum(l, pen((e - 1) * .017)); tx = (X - .034); l = np.maximum(l, pen(np.abs(Y - .035) - (tx * .8 + .001)) * (tx > 0) * (tx < .018)); l = np.maximum(l, pen(tx - .018 + .003 * np.cos((Y - .035) * 300)) * (np.abs(Y - .035) < .016)); l = np.maximum(l, sstep(.0028, .0018, np.hypot(X + .022, Y - .039)))
        for s in (-.01, .002, .014): l = np.maximum(l, pen(X - s - .15 * (Y - .035)) * (e < .9) * .8)
        l = np.maximum(l, pen(Y + .018 - .008 * np.sin(X * 70) - .004 * np.sin(X * 190)) * (np.abs(X) < .06)); l = np.maximum(l, pen(Y - .066) * (np.abs(X + .01) < .045))
        for i in range(4): l = np.maximum(l, pen(X + .05 - i * .007) * (np.abs(Y + .055) < .009)); l = np.maximum(l, pen(X - .005 - i * .007) * (np.abs(Y + .055) < .009) * (i < 3))
        l = np.maximum(l, pen(Y + .055 - (X + .04) * .7) * (np.abs(X + .04) < .014)); return mix(c, ink, l * .85 * (z > .002))
    flatplate(b, o, .005, paint, (0, 0, .0035)); lathe(b, (-.058, .086, .0035), [(.0055, -.003), (.0068, -.0032), (.0068, .0032), (.0055, .003), (.003, .0028), (0, .0027)], dull('#2a2e32'), UP, 18)
    pc = dull('#e6b416', '#cf9f14', .15); s0, s1 = np.array([.086, -.075, .0045]), np.array([.092, .065, .0045]); d = (s1 - s0) / np.linalg.norm(s1 - s0); rod(b, s0, s1, .0038, pc, n=7); rod(b, s0 - d * .013, s0 + d * .001, .0008, dull('#d8b98a'), .0036, 8); rod(b, s0 - d * .016, s0 - d * .012, .0004, dull('#25272a'), .001, 6)
    pipe(b, smooth([(-.058, .086, .007), (-.03, .108, .004), (.02, .112, .003), (.07, .115, .003), (.105, .1, .003), (.1, .075, .004), (.0918, .058, .0085)], 44), .0014, dull('#2f6fae'), 6); ring(b, (.0915, .056, .0045), .0042, .0013, dull('#2f6fae'), (PI / 2, 0, 0), 14, 6)
    return b.make('dive-slate', False, .55, .2)


@life('weight-belt', 'x')
def _():
    # A diver's weight belt laid out on the deck in a curve: black webbing 5 cm wide, four lead weights with their rounded faces up, and a steel quick-release buckle on the diver's left (-X).
    b = Kit(); th = np.linspace(PI * 1.12, -PI * .1, 70); C = np.stack([np.cos(th) * .36, np.sin(th) * .24, np.full(70, .004)], -1); web = dull('#15171a', '#26292d', .3)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0], 0 * T[:, 0]], -1); up = np.array([0, 0, 1.]); lift = np.zeros(70); at = [14, 25, 44, 55]
    for i in at: lift += .03 * np.exp(-((np.arange(70) - i) / 2.6)**4)
    C = C + up * lift[:, None]; q = [(-.025, -.0013), (.025, -.0013), (.025, .0013), (-.025, .0013), (-.025, -.0013)]; grid(b, np.stack([C + N * x + up * z for x, z in q]), web, bump=lambda p, u, v: np.abs(np.sin(v * 160 * PI)) * .6)
    lead = dull('#777d82', '#5b6065', .45, scale=6, dark=.25)
    for i in at:  # the belt comes up through one slot, crosses the weight, and goes down through the other
        a = math.atan2(T[i, 1], T[i, 0]); c = C[i] * [1, 1, 0]; M = turned(0, 0, a); u = np.linspace(-1, 1, 25)[:, None]; v = np.linspace(-1, 1, 19)[None]; sx = np.sign(u) * np.abs(u)**.5 * .045; sy = np.sign(v) * np.abs(v)**.5 * .034; dome = .031 * (1 - np.abs(u)**5) ** .5 * (1 - np.abs(v)**5)**.5; slot = sstep(1., .72, np.maximum(np.abs(np.abs(sx) - .024) / .006, np.abs(sy) / .028)); Z = np.maximum(dome - slot * .012, .0005)
        grid(b, np.stack([sx + 0 * v, sy + 0 * u, Z], -1) @ M.T + c, lambda p, uu, vv: lead(p, uu, vv), share=.2); 
    C2 = C[0]; a = math.atan2(T[0, 1], T[0, 0]); M = turned(0, 0, a); st = dull('#c3c9cc', '#8f979b', .25, dark=.08); at_ = lambda v: np.array(v) @ M.T + C2 * [1, 1, 0]; pipe(b, bent([at_(v) for v in ((.012, -.033, .006), (.012, .033, .006), (-.045, .033, .006), (-.045, -.033, .006))], .008, True), .0036, st, 8); pipe(b, [at_((-.018, -.033, .006)), at_((-.018, .033, .006))], .003, st, 8); box(b, at_((-.028, 0, .0125)), (.046, .056, .0035), st, (0, -.13, a), bevel=.4); pipe(b, bent([at_((-.05, -.026, .016)), at_((-.062, -.02, .02)), at_((-.062, .02, .02)), at_((-.05, .026, .016))], .01), .003, st, 7)
    return b.make('weight-belt', False, .6)


@life('life-ring', 'z')
def _():
    # A lifebuoy 75 cm across: orange, with four white reflecting bands and a grab line that hangs in four loops, on its bracket. It faces +Y.
    b = Kit(); R, r = .298, .077; O, W = hexc('#ea5414'), hexc('#e9ecec'); a = np.linspace(0, 2 * PI, 97)[:, None]; k = np.linspace(0, 2 * PI, 25)[None]; c, s = np.cos(k), np.sin(k); e = np.sign(c) * np.abs(c)**.8; f = np.sign(s) * np.abs(s)**.8 * .75
    P = np.stack([np.cos(a) * (R + r * e), np.broadcast_to(r * f, (97, 25)), np.sin(a) * (R + r * e)], -1)
    def paint(p, u, v): t = np.abs((u * 4) % 1 - .5) * 2; band = t < .16; c = np.where(band[..., None], W * (.92 + .1 * (np.abs(((v * 40) + (u * 160)) % 1 - .5) > .25))[..., None], O); return c * (.93 + .12 * fbm(p, 6, 2))[..., None] * (1 - .25 * (np.abs(t - .16) < .01))[..., None]
    grid(b, P, paint, share=1.); line, n = dull('#e4e4da', '#c2c2b4', .3), 4
    for i in range(4):
        a0 = PI / 4 + i * PI / 2; m = lambda t, q, y=.03: np.array([math.cos(t) * q, y, math.sin(t) * q]); sag = np.array([0, 0, -.045]); pts = [m(a0 + .1, .372), m(a0 + PI / 8, .395) + sag * .5, m(a0 + PI / 4, .4) + sag, m(a0 + 3 * PI / 8, .395) + sag * .5, m(a0 + PI / 2 - .1, .372)]; rope(b, smooth(pts, 14), .0055, line, 34, 7, 34)
        q = [m(a0 - .1, .372), m(a0, .382), m(a0 + .1, .372)]; pipe(b, smooth(q, 6), .0055, line, 7); q = [(math.cos(t0) * 1, 0, math.sin(t0) * 1) for t0 in (a0,)][0]; d = np.array(q); tt = np.linspace(0, 2 * PI, 25); tn = np.cross(d, [0, 1, 0]); rr = [d * (R + (r + .003) * np.sign(math.cos(x)) * abs(math.cos(x))**.8) + np.array([0, (r + .003) * .75 * np.sign(math.sin(x)) * abs(math.sin(x))**.8, 0]) for x in tt]; grid(b, np.stack([np.array(rr) - tn * .016, np.array(rr) + tn * .016], 1), dull('#c9471a'))
    for x in (-.1, .1): pipe(b, bent([(x, -.075, -.18), (x, -.075, -.395), (x, .03, -.395), (x, .055, -.36)], .03), .008, zinc, 8)
    box(b, (0, -.078, -.26), (.26, .012, .05), zinc); return b.make('life-ring', False, .55)


@life('binoculars', 'x')
def _():
    # Rubber-covered marine binoculars, 7 x 50: wide front lenses, stepped prism bodies, a hinge between them, and rubber eyecups. They lie flat and look to +Y.
    b = Kit(); arm, blk = dull('#22282b', '#343b3f', .25, dark=.15), dull('#121416', '#232629', .25, dark=.12); z = .036; red, cyan = hexc('#4a1f3c'), hexc('#7fb0c9')
    for sg in (1, -1):
        x = sg * .058; lathe(b, (x, .0, z), [(.024, -.004), (.029, .01), (.031, .05), (.034, .062), (.0345, .066), (.0345, .096), (.033, .1), (.0305, .1), (.029, .094)], lambda p, u, v: mix(arm(p, u, v), blk(p, u, v), (v > .62) & (v < .9)), ALONG, 32, bump=lambda p, u, v: np.abs(np.sin(u * 24 * PI)) * ((v > .62) & (v < .9)))
        lathe(b, (x, .093, z), [(.0292, 0), (.02, .0025), (.01, .0035), (0, .004)], lambda p, u, v: mix(mix(np.broadcast_to(hexc('#101820'), p.shape), red, sstep(.7, .2, v) * .6), cyan, sstep(.4, .9, np.sin(u * 2 * PI + 1)) * sstep(.6, .2, v) * .7), ALONG, 28, bump=lambda p, u, v: 0 * u)
        box(b, (sg * .046, -.024, z), (.074, .058, .06), arm, bevel=.22); box(b, (sg * .034, -.052, z), (.05, .012, .05), arm, bevel=.2); lathe(b, (sg * .033, -.056, z), [(.018, 0), (.0195, .003), (.0195, .02), (.016, .023), (.016, .026), (.0205, .03), (.0205, .05), (.019, .053), (.014, .052), (.012, .046)], blk, (PI / 2, 0, 0), 26, bump=lambda p, u, v: np.abs(np.sin(u * 20 * PI)) * (v < .35)); lathe(b, (sg * .033, -.1, z), [(.013, 0), (.006, .002), (0, .0025)], lambda p, u, v: np.broadcast_to(hexc('#1b2a38'), p.shape), (PI / 2, 0, 0), 18, bump=lambda p, u, v: 0 * u)
        ring(b, (sg * .083, -.02, z + .012), .006, .0018, chrome, (PI / 2, 0, 0), 14, 6)
    rod(b, (0, -.05, z + .006), (0, .055, z + .006), .0095, blk, n=18); lathe(b, (0, .05, z + .006), [(0, 0), (.0115, .001), (.0115, .01), (0, .012)], dull('#c9ced1'), ALONG, 18)
    for y, s in ((.032, .012), (-.02, .014)): box(b, (0, y, z + .003), (.06, s, .012), arm, bevel=.3)
    pipe(b, smooth([(-.084, -.022, z + .012), (-.115, -.06, .006), (-.1, -.14, .003), (-.03, -.165, .003), (.04, -.15, .003), (.11, -.13, .003), (.115, -.06, .006), (.084, -.022, z + .012)], 60), [.004 + .005 * math.exp(-((i - 30) / 12)**4) for i in range(60)], dull('#1d2023'), 8, .3, (0, 0, 1)); return b.make('binoculars', False, .5)

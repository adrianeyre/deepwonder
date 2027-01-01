"""Shapes for things that people make: boxes, turned pieces, hulls, planks, rails and ropes, with paint for wood, metal and cloth.

Every shape goes into `b.hard` of a body.Body, so that all parts share one texture at the same fineness. `thing(b, name)` builds it.
Axes are the same as for animals: +Y is the front (the bow), +Z is up, and X is to the right.
"""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from body import Body

PI = math.pi
LIGHT, LARGE = ((8800, 2150, 440), (1024, 512, 128)), ((25000, 6200, 1150), (2048, 1024, 256))


def turned(rx=0., ry=0., rz=0.):
    """Turns round x, then y, then z, in radians."""
    c, s = math.cos, math.sin
    return np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]]) @ np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]]) @ np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]])


def thing(b, name, large=False, rough=.7, bump=1., paint=None, relief=None, voxel=.004, soft=2, glow=None):
    """Builds High, Medium and Low. `large` is for the few things that are as detailed as an animal: say "large" in content/life too."""
    faces, sizes = LARGE if large else LIGHT
    return b.build(name, paint or (lambda p, n: np.full(p.shape, .5)), voxel=voxel, soft=soft, relief=relief, bump=bump, rough=rough, faces=faces, sizes=sizes, glow=glow)


# --- paint ----------------------------------------------------------------------------------------------
def dull(colour, worn=None, much=.35, scale=9, fine=60, dark=.2):
    """Paint or bare material with wear. worn: what shows through where it is worn, such as rust. much: how much of it is worn, 0 to 1."""
    C, W = hexc(colour), hexc(worn or colour)
    def f(p, u, v):
        n = fbm(p, scale, 3) * .75 + fbm(p, scale * 5, 8, 3) * .25; e = 1 - much
        return mix(np.broadcast_to(C, p.shape), W, sstep(e * .72 + .1, e * .72 + .2, n) if worn else 0 * n) * (1 - dark / 2 + dark * fbm(p, fine, 5))[..., None]
    return f


def wood(colour='#7a5a3a', grain=0, plank=.05, seam=.5, across=2, weed=None):
    """Planks. grain: the axis that they run along (0 x, 1 y, 2 z). across: the axis that they are laid side by side. weed: a colour that grows on them."""
    C = hexc(colour)
    def f(p, u, v):
        k = p[..., across] / plank; row = np.floor(k); e = np.abs(k - row - .5) * 2; s = np.array([14., 14., 14.]); s[grain] = 1.6
        tone = noise(np.stack([row * 3.7, row * 1.3, row * 0], -1), 1.); c = C * (.78 + .3 * tone + .28 * (fbm(p * s, 6, 2) - .5))[..., None] * (1 - seam * sstep(.88, .97, e))[..., None]
        return mix(c, hexc(weed), sstep(.5, .66, fbm(p, 8, 6)) * .7) if weed else c
    return f


def bands(paints, axis=2):
    """Different paint at different heights: [(up to here, paint), ...], from the bottom."""
    def f(p, u, v):
        out = np.zeros(p.shape); low = -1e9
        for at, paint in paints: m = (p[..., axis] >= low) & (p[..., axis] < at); out = np.where(m[..., None], paint(p, u, v), out); low = at
        return out
    return f


def planked(plank=.05, across=2, grain=1, deep=.8):
    """The relief that goes with `wood`."""
    def f(p, u, v): k = p[..., across] / plank; s = np.ones(3) * 14.; s[grain] = 1.6; return .5 - deep * .5 * sstep(.86, .98, np.abs(k - np.floor(k) - .5) * 2) + fbm(p * s, 6, 2) * .25
    return f


# --- shapes ---------------------------------------------------------------------------------------------
def grid(b, P, paint, bump=None, glow=None, share=.05):
    """Any surface, as rows of points."""
    b.hard.add(np.asarray(P, float), paint, share, bump, False, glow); return b


def box(b, c, size, paint, turn=(0, 0, 0), bump=None, bevel=.08, taper=(1, 1), glow=None):
    """A box with softened edges. c: its middle. taper: how wide its top is along x and y, compared with its foot."""
    x, y, z = np.array(size, float) / 2; r = min(x, y, z) * bevel * 2; R = turned(*turn); rows = []
    ring = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI)):
        for a in (0, PI / 4, PI / 2): ring.append((sx * (x - r) + r * math.cos(a0 + a), sy * (y - r) + r * math.sin(a0 + a)))
    ring = np.array(ring + ring[:1]); inner = lambda k: ring * (1 - k * r / np.array([x, y]))
    for k, h in ((None, -z), (1, -z), (.3, -z + r * .3), (0, -z + r), (0, z - r), (.3, z - r * .3), (1, z), (None, z)):
        q = np.zeros_like(ring) if k is None else inner(k); t = (h / z + 1) / 2; q = q * (1 + (np.array(taper) - 1) * t); rows.append(np.column_stack([q, np.full(len(q), h)]))
    return grid(b, np.stack(rows, 1) @ R.T + np.array(c, float), paint, bump, glow)


def lathe(b, c, profile, paint, turn=(0, 0, 0), n=28, bump=None, glow=None, start=0., end=2 * PI, flat=1., smooth=0):
    """A turned shape round the z axis: profile is [(radius, height), ...] from the bottom. turn=(pi/2, 0, 0) lays it along y, and (0, pi/2, 0) along x.
    Give a corner twice, a little apart, to keep it sharp. smooth: the number of points of a smooth line through the profile."""
    q = np.array(profile, float)
    if smooth: t = np.linspace(0, 1, len(q)); k = np.linspace(0, 1, smooth); q = np.stack([curve(list(zip(t, q[:, i])), k) for i in (0, 1)], -1)
    a = np.linspace(start, end, n); P = np.stack([np.cos(a)[:, None] * q[:, 0], np.sin(a)[:, None] * q[:, 0] * flat, np.broadcast_to(q[:, 1], (n, len(q)))], -1)
    return grid(b, P @ turned(*turn).T + np.array(c, float), paint, bump, glow)


def rod(b, a, e, r, paint, r2=None, n=10, bump=None):
    """A straight round bar with closed ends."""
    a, e = np.array(a, float), np.array(e, float); d = e - a; l = np.linalg.norm(d); d /= l; x = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); x /= np.linalg.norm(x); y = np.cross(d, x); r2 = r if r2 is None else r2
    ang = np.linspace(0, 2 * PI, n); q = [(0, 0), (r * .85, 0), (r, min(r * .3, l * .1)), (r2, l - min(r2 * .3, l * .1)), (r2 * .85, l), (0, l)]
    return grid(b, np.stack([a + d * h + (np.cos(ang)[:, None] * x + np.sin(ang)[:, None] * y) * k for k, h in q], 1), paint, bump)


def ring(b, c, R, r, paint, turn=(0, 0, 0), n=36, m=10, start=0., end=2 * PI, bump=None):
    """A ring lying flat, such as a tyre, a hoop or a handle (from `start` to `end`)."""
    a = np.linspace(start, end, n)[:, None]; k = np.linspace(0, 2 * PI, m)[None]
    P = np.stack([np.cos(a) * (R + r * np.cos(k)), np.sin(a) * (R + r * np.cos(k)), np.broadcast_to(r * np.sin(k), (n, m))], -1); return grid(b, P @ turned(*turn).T + np.array(c, float), paint, bump)


def rope(b, path, r, paint, turns=60, n=8, nv=60):
    """A laid rope or cable along points."""
    b.hard.tube(path, [(0, r), (1, r)], paint, nu=n, nv=nv); b.hard.parts[-1]['bump'] = lambda p, u, v: np.abs(np.sin((v * turns + u) * PI)) * .9; return b


def sheet(b, corners, paint, belly=0., out=(0, 1, 0), thick=.0015, n=18, bump=None):
    """A sail, flag or plate between four corners (bottom left, bottom right, top right, top left). belly: how far wind or sag pushes its middle along `out`."""
    A, B, C, D = [np.array(q, float) for q in corners]; u = np.linspace(0, 1, n)[:, None, None]; v = np.linspace(0, 1, n)[None, :, None]; out = np.array(out, float) / np.linalg.norm(out)
    P = (A * (1 - u) + B * u) * (1 - v) + (D * (1 - u) + C * u) * v + out * belly * np.sin(u * PI) * np.sin(v * PI)**.7; d = np.cross(B - A, D - A); d /= np.linalg.norm(d) + 1e-9
    return grid(b, np.concatenate([P + d * thick, P[:, ::-1] - d * thick], 1), paint, bump)


def hull(b, stations, paint, inside=None, nv=70, nu=18, wall=.004, bump=None, inner_bump=None, deck=None, deck_paint=None, transom=True):
    """The hull of a boat. stations, from the stern to the bow: (y, half width at the top edge, height of the top edge, height of the keel, fullness), where fullness
    is .5 for a sharp V, 1 for round, and 3 for a nearly flat floor. inside: paint for the inner side of an open boat. deck: how far under the edge a deck lies."""
    q = np.array(stations, float); t = np.linspace(0, 1, len(q)); k = np.linspace(0, 1, nv); y, w, top, keel, full = [curve(list(zip(t, q[:, i])), k) for i in range(5)]; a = np.linspace(-1, 1, nu * 2 + 1)
    def skin(inset):
        W = np.maximum(w - inset, 1e-4); g = np.abs(a)[:, None]; h = g**(1 + full)
        side = np.sign(a)[:, None] * (1 - (1 - g)**(1 + full * .55))
        return np.stack([side * W, np.broadcast_to(y, (len(a), nv)), (keel + inset) + (top - keel - inset) * h], -1)
    P = skin(0); grid(b, P, paint, bump, share=.3)
    if inside: grid(b, skin(wall)[::-1], inside, inner_bump, share=.2); grid(b, np.stack([P[0], skin(wall)[0]]), inside); grid(b, np.stack([P[-1], skin(wall)[-1]]), inside)
    if transom and w[0] > 1e-3: e = P[:, 0]; grid(b, np.stack([e, np.broadcast_to([0, y[0], (top[0] + keel[0]) / 2], e.shape)], 1), paint, bump)
    if deck is not None:
        x = np.linspace(-1, 1, 9)[:, None]; z = top - deck; g = np.clip((z - keel) / (top - keel), 0, 1); half = w * (1 - (1 - g**(1 / (1 + full)))**(1 + full * .55)); grid(b, np.stack([x * half, np.broadcast_to(y, (9, nv)), np.broadcast_to(z, (9, nv)) + .02 * w * (1 - x * x)], -1), deck_paint or paint, None, share=.15)
    return dict(y=y, w=w, top=top, keel=keel)


def rail(b, path, height, paint, posts=.08, r=.002, lines=2):
    """A guard rail with posts along points on a deck."""
    path = np.array(path, float); up = np.array([0, 0, height])
    for i in range(lines):
        for p, q in zip(path, path[1:]): rod(b, p + up * (i + 1) / lines, q + up * (i + 1) / lines, r, paint, n=6)
    for p, q in zip(path, path[1:]):
        n = max(1, round(np.linalg.norm(q - p) / posts))
        for i in range(n + (q is path[-1])): c = p + (q - p) * i / n; rod(b, c, c + up, r, paint, n=6)
    return b

"""Models of issue #361. S maps each one to the function that makes it, and UNIT says which side is 1 long.

Everything here is written in true metres, with the water at z = 0 and the bow towards +Y. `made` turns it into a model that is 1 long.
"""
import math
import bpy
import numpy as np
import lib
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from body import Body as Whole
from life.parts import PI, box, dull, grid, lathe, planked, ring, rod, sheet, thing, turned, wood

S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


FINE = [.01]  # how many metres one point of the texture is across, on the version that is being painted


class Body(Whole):
    """Paints fine lines as wide as the texture can show, so that they fade out on the versions for far away and never turn into steps. Parts that
    are given to `keep` survive on those versions, although they are thin."""
    kept, long = (), 1.

    def keep(self, n=1): self.kept = {*self.kept, *range(len(self.hard.parts) - n, len(self.hard.parts))}; return self

    def colour(self, ob, name, size, *a):
        FINE[0] = self.long * math.sqrt(max(sum(p.area for p in ob.data.polygons), 1e-6) / .6) / size; return super().colour(ob, name, size, *a)

    def trim(self, ob, faces):
        n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        if not self.kept or n <= faces * 1.02: return super().trim(ob, faces)
        from body import get
        part = np.round(get(ob.data, 'field')[:, 0]).astype(int) - 1; g = ob.vertex_groups.new(name='free'); g.add(np.flatnonzero(~np.isin(part, list(self.kept))).tolist(), 1., 'REPLACE')
        for _ in range(3):
            n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            if n <= faces * 1.02: break
            d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = faces / n; d.use_collapse_triangulate = True; d.vertex_group = 'free'; d.vertex_group_factor = 2.; bpy.ops.object.modifier_apply(modifier='d')
        ob.vertex_groups.clear(); return super().trim(ob, faces)


def over(x, at): return np.clip((x - at) / FINE[0] + .5, 0, 1)
def within(x, lo, hi): return np.clip(over(x, lo) - over(x, hi), 0, 1)


def made(b, name, large=False, rough=.6, sharp=38):
    """Builds a model that was written in metres. Edges sharper than `sharp` degrees stay crisp."""
    k = {'x': 0, 'y': 1, 'z': 2}[UNIT[name]]; lo = np.min([q['P'].reshape(-1, 3).min(0) for q in b.hard.parts], 0); hi = np.max([q['P'].reshape(-1, 3).max(0) for q in b.hard.parts], 0); L = float(hi[k] - lo[k]); c = (lo + hi) / 2
    b.long = L
    for q in b.hard.parts:
        q['P'] = (q['P'] - c) / L
        for key in ('paint', 'bump', 'glow'):
            if q[key]: q[key] = lambda p, u, v, f=q[key]: f(p * L + c, u, v)
        if not q['bump']: q['bump'] = lambda p, u, v: np.full(p.shape[:-1], .5)
    ob = thing(b, name, large=large, rough=rough)
    for o in [ob, *lib.lower]: o.data.set_sharp_from_angle(angle=math.radians(sharp))
    return ob


# --- paint, in metres ---------------------------------------------------------------------------------
def rnd(*k): return np.modf(np.abs(np.sin(sum(np.asarray(q, float) * m for q, m in zip(k, (12.9898, 78.233, 37.719, 4.581))) + 3.1) * 43758.5453))[0]


def coat(colour, worn=None, much=.25, size=1., grime=.16):
    """Paint. size: how many metres its patches of wear are across."""
    return dull(colour, worn, much, scale=.5 / size, fine=4 / size, dark=grime)


def ship(top, below='#7c2f27', line='#e6e2d6', at=.35, rust='#7d4a2c', size=1., streak=.45, weed='#4b5a35', stripe=None, under=None):
    """The side of a hull: paint above, a line at the water, and dull red below, with streaks of rust and a green edge. stripe: (from, to, colour)."""
    T, B, W, R, G = [hexc(q) for q in (top, below, line, rust, weed)]
    def f(p, u, v):
        z = p[..., 2]; n = fbm(p, .35 / size, 3); q = p * np.array([1.1, 1.1, .07]) / size
        c = np.broadcast_to(T, p.shape) * (.9 + .2 * n)[..., None]
        if stripe: c = mix(c, hexc(stripe[2]), within(z, stripe[0], stripe[1]))
        run = sstep(.6, .78, fbm(q, 1.5, 9, 3)) * sstep(.42, .6, fbm(p, .5 / size, 4, 3)); c = mix(c, R, run * streak * (z > at)); band = within(z, at * .45, at)
        low = B * (.78 + .4 * fbm(p, .9 / size, 6))[..., None]; low = mix(low, G * .8, sstep(.5, .68, fbm(p, .7 / size, 12)) * .5); low = mix(low, hexc('#b9b3a2') * .8, (1 - sstep(.1, .2, cells(p, 2.2 / size, 5))) * .5 * sstep(.45, .6, fbm(p, .4 / size, 15)))
        c = mix(c, low, 1 - over(z, at * .45)); c = mix(c, W * (.85 + .2 * n)[..., None], band); return mix(c, G, np.exp(-(z / (at * .55))**2) * .45 * sstep(.3, .6, n))
    return f


def glazed(base, z, step, wide, faces='0123', glass='#17242d', edge=None, c=(0, 0), off=0.):
    """Puts windows into the sides of a `bx`. z: (bottom, top). step: from one to the next, along the wall. wide: the width of one. faces: 0 front, 1 left, 2 back, 3 right."""
    lo, hi = z; use = [str(i) in faces for i in range(4)]; C = hexc(glass)
    def f(p, u, v):
        out = base(p, u, v); k = np.clip((u * 4).astype(int), 0, 3); side = (v > .334) & (v < .666) & np.array(use)[k]
        a = np.where(k % 2 == 0, p[..., 0] - c[0], p[..., 1] - c[1]) - off; d = np.abs(a / step - np.floor(a / step) - .5) * step; m = side * within(p[..., 2], lo, hi) * (1 - over(d, wide / 2))
        r = min(.09, (hi - lo) * .12); rim = side * within(p[..., 2], lo - r, hi + r) * (1 - over(d, wide / 2 + r))
        if edge: out = mix(out, hexc(edge), rim)
        shine = .8 + .9 * sstep(lo, hi, p[..., 2]) * (.6 + .5 * noise(p, .5)); return out + (C * shine[..., None] - out) * m[..., None]
    return f


def lines(base, step, axis=2, colour='#000000', wide=.03, much=.35):
    """Thin seams at even distances, such as between plates or boards."""
    def f(p, u, v): k = p[..., axis] / step; return mix(base(p, u, v), hexc(colour), np.clip((wide / 2 - np.abs(k - np.round(k)) * step) / FINE[0] + .5, 0, min(1, wide / FINE[0])) * much)
    return f


# --- shapes, in metres ----------------------------------------------------------------------------------
def bx(b, c, size, paint, turn=(0, 0, 0), taper=(1, 1), bump=None, shift=(0, 0)):
    """A plain box with sharp edges. taper: how wide its top is along x and y, compared with its foot. shift: how far its top is moved."""
    x, y, z = np.array(size, float) / 2; q = np.array([(1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1)], float) * [x, y]
    lo, hi = [np.column_stack([q * s + d, np.full(5, h)]) @ turned(*turn).T + np.array(c, float) for s, d, h in ((1, 0, -z), (np.array(taper), np.array(shift), z))]
    grid(b, np.stack([lo, hi], 1), lambda p, u, v: paint(p, u, 0 * v + .5), bump)
    for e, k in ((lo, 0.), (hi, 1.)): grid(b, e[[[0, 1], [3, 2]]], lambda p, u, v, k=k: paint(p, u, 0 * v + k), bump)
    return b


def bar(b, a, e, r, paint, r2=None, n=7, caps=True):
    """A light straight pole."""
    a, e = np.array(a, float), np.array(e, float); d = e - a; d /= np.linalg.norm(d); x = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); x /= np.linalg.norm(x); y = np.cross(d, x); r2 = r if r2 is None else r2; t = np.linspace(0, 2 * PI, n)
    o = np.cos(t)[:, None] * x + np.sin(t)[:, None] * y; rows = [a + o * r, e + o * r2]
    if caps: rows = [a + o * 0, *rows, e + o * 0]
    return grid(b, np.stack(rows, 1), paint)


def poles(b, points, r, paint, n=6):
    for a, e in zip(points, points[1:]): bar(b, a, e, r, paint, n=n, caps=False)


def pipe(b, path, r, paint, nu=8, nv=24):
    b.hard.tube(path, [(0, r), (1, r)], paint, nu=nu, nv=nv); return b


def cyl(b, c, r, h, paint, r2=None, turn=(0, 0, 0), n=20):
    """A round tank, drum or post that stands on c."""
    return lathe(b, c, [(0, 0), (r, 0), (r if r2 is None else r2, h), (0, h)], paint, turn=turn, n=n)


def railing(b, path, paint, h=1.05, step=2., r=.03, lines=2):
    """Guard rails along points on a deck."""
    path = np.array(path, float); up = np.array([0, 0, h])
    for i in range(lines): poles(b, path + up * (i + 1) / lines, r, paint, n=4)
    for p, q in zip(path, path[1:]):
        n = max(1, round(np.linalg.norm(q - p) / step))
        for i in range(n): c = p + (q - p) * i / n; bar(b, c, c + up, r, paint, n=4, caps=False)
    bar(b, path[-1], path[-1] + up, r, paint, n=4, caps=False)


def edge(h, y0, y1, side, drop=0., inset=.12, n=14):
    """Points along the edge of a hull that `skin` made."""
    y = np.linspace(y0, y1, n); return np.stack([side * np.maximum(np.interp(y, h['y'], h['w']) - inset, 0), y, np.interp(y, h['y'], h['top']) - drop], -1)


def skin(b, stations, paint, inside=None, wall=.03, deck=None, deck_paint=None, nv=60, nu=14, bump=None, inner_bump=None, laps=0, lap=.012, transom=True, camber=.02):
    """A hull. stations, from the stern to the bow: (y, half width of the edge, height of the edge, height of the keel, fullness, how far the bow leans forward at the top).
    fullness: .5 is a sharp V, 1 is round and 3 is boxy. laps: how many overlapping planks a side has."""
    q = np.array([list(s) + [0] * (6 - len(s)) for s in stations], float); t = np.linspace(0, 1, len(q)); k = np.linspace(0, 1, nv); y, w, top, keel, full, lean = [curve(list(zip(t, q[:, i])), k) for i in range(6)]
    def row(g, inset=0., out=0.):
        W = np.maximum(w - inset, .002); s = np.sign(g); g = abs(g); x = 1 - (1 - g)**(1 + full * .55); h = g**(1 + full); return np.stack([s * (x * W + out), y + lean * h, keel + inset + (top - keel - inset) * h], -1)
    if laps:
        g = np.linspace(0, 1, laps + 1)**.8
        for sg in (1, -1):
            P = []
            for i in range(laps):
                m = (g[i] + g[i + 1]) / 2
                for e, o in ((g[i], lap), (m, lap * .55), (g[i + 1], 0)): P.append(row(sg * max(e, 1e-6), 0, o * min(1, i + .3)))
            grid(b, np.stack(P), paint, bump)
    else: grid(b, np.stack([row(g) for g in np.linspace(-1, 1, nu * 2 + 1)]), paint, bump)
    a = np.linspace(-1, 1, nu * 2 + 1); out = np.stack([row(g) for g in a])
    if inside:
        I = np.stack([row(g, wall) for g in a]); grid(b, I[::-1], inside, inner_bump)
        for e in (0, -1): grid(b, np.stack([out[e], I[e]]), inside)
    if transom and w[0] > .01:
        e = out[:, 0]; m = np.stack([0 * e[:, 0], e[:, 1], np.maximum(e[:, 2], 0) * 0 + top[0]], -1); m[:, 0] = e[:, 0]; grid(b, np.stack([e, m], 1), paint, bump)
        if inside: f = m.copy(); e = I[:, 0].copy(); e[:, 1] += wall; f = np.column_stack([e[:, 0], e[:, 1], np.full(len(e), top[0])]); grid(b, np.stack([e, f], 1), inside); grid(b, np.stack([m[[0, -1]], f[[0, -1]]]), inside)
    H = dict(y=y + lean, w=w, top=top, keel=keel)
    if deck is not None:
        x = np.linspace(-1, 1, 7)[:, None]; z = top - deck; g = np.clip((z - keel) / np.maximum(top - keel, 1e-3), 0, 1)**(1 / (1 + full)); half = w * (1 - (1 - g)**(1 + full * .55)); grid(b, np.stack([x * half, np.broadcast_to(y + lean * g**(1 + full), (7, nv)), np.broadcast_to(z, (7, nv)) + camber * w * (1 - x * x)], -1), deck_paint or paint)
    return H


def screw(b, c, R, paint, blades=4, face=-1, hub=None, pitch=.55, chord=.34, axis='y', skew=.25):
    """A propeller. It turns round the y axis (axis='z' lays it flat)."""
    M = np.eye(3) if axis == 'y' else turned(PI / 2, 0, 0); c = np.array(c, float); hub = hub or R * .17; q = [(0, -hub * 1.2), (hub * .8, -hub), (hub, 0), (hub * .75, hub * 1.3), (0, hub * 2)]
    lathe(b, c, q, paint, turn=(PI / 2 * -face, 0, 0) if axis == 'y' else (0, 0, 0), n=14); t = np.linspace(0, 1, 7); s = np.linspace(-1, 1, 6); r = hub * .8 + (R - hub * .8) * t; w = R * chord * np.sqrt(np.clip(1 - (np.abs(t - .62) / .66)**2.4, .02, 1)); tw = np.arctan2(pitch * R * .75, r + R * .12)
    for i in range(blades):
        a = 2 * PI * i / blades; side = s[:, None] * w * np.cos(tw) - skew * R * t**2 * .5; along = s[:, None] * w * np.sin(tw); d = np.stack([np.sqrt(np.maximum(r**2 - side**2 * .3, 0)) * 1., along, side], -1)
        grid(b, d @ turned(0, a, 0).T @ M.T + c, paint)


def blob(b, path, wide, high, paint, nu=18, nv=36, power=2., bump=None, up=(0, 0, 1), ends=True):
    """A smooth lengthwise shape with its own width and height, such as a pod, a cowling or a keel."""
    path = np.array(path, float); k = np.linspace(0, 1, len(path)); t = np.linspace(0, 1, nv); C = np.stack([curve(list(zip(k, path[:, i])), t) for i in range(3)], -1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.cross(T, up); X /= np.linalg.norm(X, axis=1, keepdims=True); Z = np.cross(X, T)
    a = np.linspace(0, 2 * PI, nu); e = 2 / power; x = np.sign(np.sin(a)) * np.abs(np.sin(a))**e; z = np.sign(np.cos(a)) * np.abs(np.cos(a))**e; W, H = [curve(r, t) if isinstance(r, list) else np.full(nv, float(r)) for r in (wide, high)]; P = C[None] + x[:, None, None] * X * W[None, :, None] + z[:, None, None] * Z * H[None, :, None]
    if ends: P = np.concatenate([np.broadcast_to(C[0], (nu, 1, 3)), P, np.broadcast_to(C[-1], (nu, 1, 3))], 1)
    return grid(b, P, paint, bump)


def slab(b, outline, z, paint, thick=.1, axis=2, c=(0, 0, 0)):
    """A flat plate of any rounded outline, such as a deck, a rudder or a fin. outline: points in the two other axes. axis: the way it faces."""
    q = np.array(outline, float); q = np.vstack([q, q[:1]]); m = q[:-1].mean(0); rows = [(0, 0), (1, 0), (1, 1), (0, 1)]; other = [i for i in range(3) if i != axis]; P = np.zeros((len(q), 4, 3))
    for j, (k, h) in enumerate(rows): P[:, j, other] = m + (q - m) * k; P[:, j, axis] = z + (h - .5) * thick
    return grid(b, P + np.array(c, float), paint)


def rocky(b, radius, profile, paint, seed=1, rough=.16, n=56, nv=22, stretch=(1, 1), c=(0, 0, 0), step=0.):
    """Bare rock with a level top. profile: [(part of the radius, height), ...] from the outside, below, to the middle of the top."""
    q = np.array(profile, float); k = np.linspace(0, 1, len(q)); t = np.linspace(0, 1, nv); r = curve(list(zip(k, q[:, 0])), t); z = np.interp(t, k, q[:, 1]); a = np.linspace(0, 2 * PI, n); d = np.stack([np.cos(a), np.sin(a), 0 * a], -1)[:, None]; P = d * r[None, :, None] * radius; P[..., 2] += z; w = np.sin(np.clip(t * 1.25, 0, 1) * PI)**.5
    f = fbm(P + seed * 9, 1.6 / radius, seed, 4) - .5; g = fbm(P + seed * 5, 7 / radius, seed + 3, 3) - .5; P[..., :2] *= (1 + rough * (2.2 * f + 1.1 * g) * np.clip(r * 1.6, 0, 1))[..., None]; P[..., 2] += radius * rough * (f + g * .8) * .7 * np.clip((r - .35) * 3, 0, 1)
    return grid(b, P * [*stretch, 1] + np.array(c, float), paint, lambda p, u, v: fbm(p, 1.3, 4) + fbm(p, 6, 8) * .5)


def stone(colour='#6f6a62', light='#97928a', weed='#3c3a22', snow=None, low=1.4):
    """Rock beside the sea: dark weed where the tide reaches, and lichen above. snow: the height from which it lies on level places."""
    def f(p, u, v):
        n = fbm(p, .35, 3); c = mix(np.broadcast_to(hexc(colour), p.shape), hexc(light), sstep(.35, .7, n)) * (.65 + .7 * fbm(p * np.array([1, 1, 2.6]), 1.1, 7))[..., None]
        c = mix(c, hexc('#a99a55'), sstep(.62, .75, fbm(p, .8, 12)) * .5 * (p[..., 2] > low + .6)); c = mix(c, hexc(weed) * (.6 + .8 * fbm(p, 2.4, 9))[..., None], 1 - sstep(low - .6, low + .5, p[..., 2] + (n - .5) * 2.5))
        if snow is not None: c = mix(c, hexc('#f3f7fa'), sstep(.47, .53, fbm(p, .22, 21) + sstep(snow, snow + 2.5, p[..., 2]) * .08) * (p[..., 2] > snow + (n - .5)))
        return c
    return f


def sail(b, corners, belly, out, cut=8, colour='#ece6d6', n=11, thick=.02, seam=1.1, rows=()):
    """A sail between four corners, with its seams. rows: heights of lines of reef points."""
    C = hexc(colour)
    def f(p, u, v): w = np.abs(v * 2 - 1); k = w * cut; e = np.abs(k - np.round(k)); return C * (.9 + .16 * fbm(p, .9, 3) - .16 * (e < .05) - .1 * (np.abs(u - .5) > .47))[..., None]
    return sheet(b, corners, f, belly=belly, out=out, thick=thick, n=n)


ROPE, STEEL, BLACK, WHITE, GLASS = '#a08d6b', '#8d9396', '#1b1d1f', '#e4e3dd', '#17242d'


# --- small boats ----------------------------------------------------------------------------------------
@life('rowing-boat')
def _():
    # A clinker-built wooden rowing boat 4.1 m long: overlapping planks, three seats, two oars and brass rowlocks.
    b = Body(); oak = wood('#7d5230', grain=1, plank=.2, seam=.1); pale = wood('#d2a263', grain=0, plank=.14, across=1, seam=.5); inner = coat('#6f7f7c', '#5d6a66', .4, .25, .3)
    st = [(-1.9, .43, .43, -.12, 1.5), (-1.3, .64, .35, -.19, 1.5), (-.2, .76, .31, -.22, 1.5), (.8, .63, .37, -.21, 1.2), (1.6, .27, .49, -.15, .8, .04), (1.95, .012, .58, -.02, .6, .12)]
    h = skin(b, st, ship('#e9e6dc', '#7b3029', at=.09, size=.18, streak=.12, line='#e9e6dc'), inner, wall=.02, laps=8, lap=.016, nv=30, nu=9); zat = lambda y: float(np.interp(y, h['y'], h['top'])); wat = lambda y: float(np.interp(y, h['y'], h['w']))
    for sg in (1, -1):
        pipe(b, edge(h, -1.9, 2.05, sg, -.005, -.012, 14), .024, oak, nu=8, nv=40); pipe(b, edge(h, -1.88, 1.95, sg, .02, .035, 14), .014, oak, nu=6, nv=36)
        for y in np.linspace(-1.6, 1.45, 15):  # ribs
            w, t = wat(y), zat(y); g = np.linspace(.12, .97, 7); f = float(np.interp(y, [s[0] for s in st], [s[4] for s in st])); k = float(np.interp(y, h['y'], h['keel'])); pipe(b, np.stack([sg * (w - .03) * (1 - (1 - g)**(1 + f * .55)), 0 * g + y, k + .035 + (t - k - .04) * g**(1 + f)], -1), .011, oak, nu=5, nv=9)
    blob(b, [(0, -1.92, -.17), (0, -.6, -.24), (0, .8, -.23), (0, 1.55, -.17)], .02, .035, coat('#7b3029', '#5a4030', .3, .2), nu=8, nv=16, power=6)
    pipe(b, [(0, 1.5, -.18), (0, 1.86, -.06), (0, 2.02, .18), (0, 2.09, .62)], .022, oak, nu=8, nv=18)
    for y, d in ((-1.52, .5), (-.42, .26), (.62, .26)): w = wat(y) - .035; bx(b, (0, y, zat(y) - .13), (2 * w, d, .035), pale); b.keep(3); [box(b, (sg * (w - .05), y, zat(y) - .07), (.05, .07, .1), oak) for sg in (1, -1)]
    for i in range(3): bx(b, ((i - 1) * .17, -.15, -.125 + .012 * abs(i - 1)), (.14, 1.7, .02), wood('#a5753f', grain=1, plank=.3, seam=.1))
    brass = coat('#b08d45', None, 0, .1)
    for sg in (1, -1):
        for y in (-.05, .98): q = np.array([sg * (wat(y) + .0), y, zat(y) + .02]); bar(b, q, q + [0, 0, .05], .009, brass); ring(b, q + [0, 0, .09], .042, .008, brass, (0, PI / 2, 0), n=16, m=6, start=PI * .7, end=PI * 2.3 - .0)
        o = wood('#d0a468', grain=1, plank=.3, seam=.1); a, e = np.array([sg * .16, 1.6, zat(.62) - .08]), np.array([sg * .22, -.62, zat(-.42) - .08]); bar(b, a, e, .022, o, r2=.026, n=9); d = (e - a) / np.linalg.norm(e - a); blob(b, [e, e + d * .1, e + d * .3, e + d * .62], [(0, .024), (.3, .06), (.7, .075), (1, .07)], [(0, .024), (.3, .012), (1, .007)], o, nu=10, nv=12); bar(b, a - d * .16, a, .017, o, n=8)
    ring(b, (0, 1.98, .5), .035, .007, coat(STEEL), (PI / 2, 0, 0), n=16, m=6); pipe(b, [(0, 1.98, .47), (.06, 1.75, .3), (-.1, 1.5, .12), (.12, 1.3, .06), (.02, 1.15, .06), (-.1, 1.32, .08), (.06, 1.42, .09)], .011, coat(ROPE), nu=6, nv=40)
    box(b, (0, -1.93, .36), (.5, .03, .12), oak); return made(b, 'rowing-boat', rough=.62)


@life('kayak')
def _():
    # A sea kayak 5.2 m long: a white hull, a yellow deck, two hatches, elastic deck lines, a cockpit with a seat, and a two-bladed paddle.
    b = Body(); y = np.linspace(-2.6, 2.6, 110); t = (y + 2.6) / 5.2
    w = curve([(0, .012), (.06, .055), (.2, .17), (.36, .255), (.5, .278), (.64, .25), (.8, .155), (.94, .045), (1, .008)], t); top = curve([(0, .27), (.1, .2), (.3, .155), (.55, .165), (.8, .23), (.94, .315), (1, .36)], t); keel = curve([(0, .13), (.05, -.0), (.16, -.075), (.5, -.1), (.84, -.075), (.94, .02), (1, .22)], t); ridge = curve([(0, .015), (.2, .035), (.38, .03), (.56, .065), (.66, .1), (.8, .07), (1, .012)], t)
    g = np.linspace(-1, 1, 19)[:, None]; k = np.abs(g); P = np.stack([np.sign(g) * w * (1 - (1 - k)**1.75), np.broadcast_to(y, (19, 110)), keel + (top - keel) * (.32 * k + .68 * k**2.6)], -1)
    white = ship('#eeece4', '#eeece4', at=.02, line='#eeece4', size=.2, streak=0, weed='#c9c7b4'); grid(b, P, white)
    x = np.linspace(-1, 1, 31)[:, None]; Z = top + ridge * (1 - np.abs(x)**1.6); X = x * w; cy = -.18; e = np.hypot(X / .205, (y - cy) / .43); inside = e < 1; dark = coat('#26282a', None, 0, .2); Y = coat('#e2a51c', '#d9981a', .4, .3, .08); floor = -.05 + .5 * X**2; Z = np.where(inside, np.maximum(floor, Z - 12 * (1 - e)), Z)
    def deck(p, u, v): m = np.hypot(p[..., 0] / .205, (p[..., 1] - cy) / .43) < .985; s = np.abs(p[..., 0]) > np.interp(p[..., 1], y, w) - .012; c = mix(Y(p, u, v), hexc('#1c1d1f'), s); return np.where(m[..., None], dark(p, u, v), c)
    grid(b, np.stack([X, np.broadcast_to(y, X.shape), Z], -1), deck); up = lambda px, py: float(np.interp(py, y, top) + np.interp(py, y, ridge) * (1 - min(abs(px) / np.interp(py, y, w), 1)**1.6))
    for sg in (1, -1): pipe(b, np.stack([sg * w[2:-2:4], y[2:-2:4], top[2:-2:4]], -1), .008, dark, nu=6, nv=50)
    a = np.linspace(0, 2 * PI, 26); pipe(b, [(.212 * math.cos(q), cy + .44 * math.sin(q), up(.212 * math.cos(q), cy + .44 * math.sin(q)) + .025) for q in a], .016, coat('#141516'), nu=8, nv=52)
    blob(b, [(0, -.42, .0), (0, -.3, -.01), (0, -.12, .0)], .17, .035, coat('#3b3e42'), nu=14, nv=10, power=3); box(b, (0, -.45, .1), (.3, .05, .16), coat('#3b3e42'), turn=(.25, 0, 0), bevel=.4)
    for py, r, l in ((1.25, .13, .19), (-1.35, .14, .22)): q = np.linspace(0, 2 * PI, 27); grid(b, np.array([[(r * k * math.cos(a), py + l * k * math.sin(a), up(r * k * math.cos(a), py + l * k * math.sin(a)) + z) for k, z in ((1.02, -.004), (1.0, .014), (.88, .02), (.84, .013), (.5, .016), (0, .018))] for a in q]), coat('#1d1e20', None, 0, .2))
    cord = coat('#17181a')
    def line(pts, r=.006): pipe(b, [(px, py, up(px, py) + .006) for px, py in pts], r, cord, nu=5, nv=2 + 5 * len(pts))
    for sg in (1, -1): line([(sg * .02, 2.4), (sg * .08, 1.9), (sg * .15, 1.3), (sg * .2, .7), (sg * .23, .45)]); line([(sg * .02, -2.4), (sg * .08, -2.0), (sg * .15, -1.5), (sg * .2, -.95), (sg * .21, -.75)])
    for q in ((.42, .62), (.62, .82), (.82, .62)): line([(-.19, q[0]), (0, (q[0] + q[1]) / 2), (.19, q[1])])
    for q in ((-.78, -.98), (-.98, -.78)): line([(-.18, q[0]), (0, (q[0] + q[1]) / 2), (.18, q[1])])
    for s, py in ((1, 2.5), (-1, -2.5)): z = float(np.interp(py, y, top)); pipe(b, [(0, py, z), (0, py + s * .05, z + .04), (0, py + s * .07, z - .04)], .005, cord, nu=5, nv=8); bar(b, (-.05, py + s * .07, z - .04), (.05, py + s * .07, z - .04), .013, coat('#1b1c1e'), n=8)
    # The paddle lies across the back of the deck, under the elastic cords.
    q0, q1 = np.array([-.62, -.35, .245]), np.array([.62, -1.15, .245]); d = (q1 - q0) / np.linalg.norm(q1 - q0); bar(b, q0 - d * .05, q1 + d * .05, .0155, coat('#202225'), n=9)
    for s, q in ((-1, q0), (1, q1)): blob(b, [q, q + s * d * .06, q + s * d * .25, q + s * d * .46], [(0, .016), (.25, .055), (.6, .088), (.9, .075), (1, .03)], [(0, .015), (.3, .008), (1, .004)], coat('#e9e7df'), nu=12, nv=18)
    slab(b, [(-1.95, -.06), (-1.62, -.075), (-1.76, -.15), (-1.88, -.15)], 0, dark, .012, axis=0); return made(b, 'kayak', rough=.32)


@life('dugout-canoe')
def _():
    # A river canoe hollowed out of one log, 5.4 m long, with a paddle that has a round blade, a bowl for bailing and two loose seats.
    b = Body(); C = hexc('#6d5842')
    def log(p, u, v): q = p * np.array([9, .7, 9]); n = fbm(q, 2.2, 3); c = C * (.6 + .75 * n)[..., None]; crack = (np.abs(fbm(p * np.array([5, .35, 5]), 2, 9, 3) - .5) < .012) * (np.abs(p[..., 1]) < 1.9); c = mix(c, hexc('#a3937c'), sstep(.55, .75, fbm(p, 1.6, 5)) * .45); c = mix(c, C * .3, crack * .8); return mix(c, hexc('#3b3626'), (1 - sstep(-.0, .07, p[..., 2] + .04 * n)) * .6)
    cut = lambda p, u, v: 1 - np.minimum(cells(p * np.array([1.6, .8, 1.6]), 8, 3), .8) * .8 + fbm(p * np.array([9, .7, 9]), 3, 2) * .7
    st = [(-2.35, .13, .27, .07, 1.4, -.25), (-2.0, .23, .245, -.05, 1.6, -.1), (-1., .36, .22, -.13, 1.7), (.2, .385, .215, -.14, 1.7), (1.3, .33, .235, -.12, 1.6), (2.1, .2, .29, -.02, 1.4, .1), (2.45, .09, .33, .12, 1.2, .25)]
    h = skin(b, st, log, log, wall=.032, nv=64, nu=11, bump=cut, inner_bump=cut)
    for s, y0, y1, w0, w1, z0, z1 in ((1, 1.92, 2.74, .22, .07, .275, .33), (-1, -1.9, -2.66, .23, .1, .25, .268)):  # solid ends that a person can stand on
        t = np.linspace(0, 1, 9); y = y0 + (y1 - y0) * t; w = w0 + (w1 - w0) * t**1.3; z = z0 + (z1 - z0) * t; blob(b, np.stack([0 * t, y, z - .035], -1), list(zip(t, w)), .045, log, nu=14, nv=14, power=4, bump=cut)
    for y in (-1.25, .95): w = float(np.interp(y, h['y'], h['w'])); box(b, (0, y, .16), (2 * w - .05, .2, .03), wood('#8d6b47', grain=0, plank=.3, across=1, seam=.1), bevel=.3)
    pale = wood('#a87c4f', grain=1, plank=.4, seam=.05); a, e = np.array([.17, .85, .21]), np.array([.06, -.35, .055]); d = (e - a) / np.linalg.norm(e - a); bar(b, a, e, .017, pale, n=9); bar(b, a - [.07, 0, 0], a + [.07, 0, 0], .018, pale, n=8); blob(b, [e - d * .02, e + d * .1, e + d * .26, e + d * .42, e + d * .5], [(0, .02), (.2, .1), (.5, .15), (.8, .1), (1, .008)], [(0, .017), (.3, .012), (1, .005)], pale, nu=14, nv=20, up=(1, .0, .4))
    lathe(b, (-.1, -.55, -.08), [(.0, 0), (.06, .008), (.1, .05), (.105, .085), (.096, .085), (.088, .05), (.05, .02), (0, .016)], coat('#4a2f1d', '#2a1a10', .4, .1), turn=(.2, .1, 0), n=20)
    bar(b, (-.24, 1.7, .17), (-.2, -1.7, .14), .011, wood('#b8935f', grain=1, plank=.4, seam=0), r2=.014, n=7); pipe(b, [(0, 2.3, .33), (.08, 2.2, .33), (.02, 2.1, .32), (-.09, 2.2, .33), (.03, 2.33, .34), (.13, 2.05, .3), (.1, 1.8, .1)], .009, coat(ROPE), nu=6, nv=40); return made(b, 'dugout-canoe', rough=.85)


@life('sailing-dinghy')
def _():
    # A two-person dinghy 4.8 m long with a mainsail and a jib, side decks, a centreboard and a rudder with a tiller.
    b = Body(); tan = wood('#b57f45', grain=1, plank=.09, across=0, seam=.35); inner = coat('#d9d5c8', None, 0, .3); hullp = ship('#24507c', '#e9e7df', at=.07, line='#e9e7df', size=.2, streak=0, weed='#9a9c84')
    st = [(-2.36, .6, .46, -.02, 1.5), (-1.5, .8, .44, -.1, 1.5), (-.2, .92, .46, -.17, 1.4), (1.0, .7, .53, -.16, 1.0), (1.9, .26, .62, -.06, .75, .05), (2.25, .01, .67, .06, .6, .1)]
    h = skin(b, st, hullp, inner, wall=.03, nv=56, nu=12); Y, W, T = h['y'], h['w'], h['top']; at = lambda y: (float(np.interp(y, Y, W)), float(np.interp(y, Y, T)))
    for sg in (1, -1):  # side decks and the foredeck
        ys = np.linspace(-2.3, .85, 16); P = np.stack([[(sg * at(q)[0], q, at(q)[1] + .012), (sg * (at(q)[0] - .24), q, at(q)[1] - .0), (sg * (at(q)[0] - .24), q, at(q)[1] - .07)] for q in ys], 1); grid(b, P, tan); pipe(b, edge(h, -2.36, 2.3, sg, 0, -.008, 14), .02, wood('#8f5d30', plank=.3, seam=0), nu=7, nv=36)
    ys = np.linspace(.85, 2.32, 12); g = np.linspace(-1, 1, 9)[:, None]; w = np.interp(ys, Y, W); z = np.interp(ys, Y, T); grid(b, np.stack([g * w, np.broadcast_to(ys, (9, 12)), z + .012 + .1 * w * (1 - g * g)], -1), tan); bx(b, (0, .86, .42), (1.2, .03, .3), tan)
    bx(b, (0, -.25, .12), (.09, 1.25, .42), tan); bx(b, (0, -.35, .33), (1.6, .24, .035), tan); bx(b, (0, -1.98, .3), (.86, .5, .3), inner, taper=(1.2, 1))
    for sg in (1, -1): bx(b, (sg * .42, -.8, .27), (.24, 2.1, .03), tan)
    grey = coat('#c9cdd0', None, 0, .3, .08); foil = coat('#c79255', '#a9743c', .4, .2); slab(b, [(-.05, -.1), (-.45, -.1), (-.62, -1.05), (-.32, -1.1)], 0, foil, .035, axis=0); b.keep()
    slab(b, [(-2.4, .4), (-2.52, .4), (-2.72, -.72), (-2.5, -.74), (-2.4, -.1)], 0, foil, .035, axis=0); b.keep(); bar(b, (0, -2.45, .5), (.12, -1.35, .62), .017, foil, n=8); bx(b, (0, -2.46, .4), (.07, .16, .26), foil)
    m0, m1 = np.array([0, .72, .1]), np.array([0, .52, 6.7]); bar(b, m0, m1, .036, grey, r2=.022, n=10); k0, k1 = np.array([0, .68, 1.0]), np.array([.42, -2.05, 1.02]); bar(b, k0, k1, .032, grey, n=9)
    b.keep(2); top = m1 - [0, .02, .1]; tack = k0 + [0, -.05, .06]; clew = k1 + [0, .06, .05]
    C = hexc('#f1eee4')
    def sailing(p, u, v): f = (p[..., 2] - 1) / .95; d = np.abs(f - np.round(f)); return C * (.95 + .08 * fbm(p, 1.2, 3) - .1 * (d < .014))[..., None]
    A, B, D = tack, clew, np.array(top); s = np.linspace(0, 1, 26); r = np.linspace(0, 1, 12); wide = 1 - s + .1 * np.sin(s * PI)**.9 + .02; lead = A + (D - A) * s[:, None]; foot = (B - A) * [1, 1, 0]
    P = lead[None] + r[:, None, None] * (wide[:, None] * foot) + (np.sin(r * PI)**.8)[:, None, None] * (np.sin(np.clip(s * .93 + .06, 0, 1) * PI)**.6)[:, None] * np.array([.3, .04, 0]) + (r[:, None] * s**1.3 * (1 - s))[..., None] * np.array([.9, .1, 0]); n = np.array([.003, 0, 0]); grid(b, np.concatenate([P + n, P[::-1] - n]), sailing)
    j0, j1, j2 = np.array([0, 2.26, .78]), np.array([0, .62, 5.1]), np.array([.42, .55, .95]); s = np.linspace(0, 1, 18)[:, None]; L = j0 + (j1 - j0) * s; E = j2 + (j1 - j2) * s; P = np.stack([L * (1 - q) + E * q + np.sin(q * PI) * np.sin(np.clip(s * .9 + .1, 0, 1) * PI)**.7 * np.array([.2, .06, 0]) for q in r]); grid(b, np.concatenate([P + n, P[::-1] - n]), sailing)
    wire = coat('#7f8588', None, 0); [poles(b, [(sg * .84, .45, .5), (sg * .42, .47, 3.3), (0, .57, 5.2)], .005, wire, 5) for sg in (1, -1)]; bar(b, (-.42, .47, 3.3), (.42, .47, 3.3), .012, grey, n=6); poles(b, [(0, 2.3, .72), (0, .57, 5.2)], .005, wire, 5)
    cord = coat('#c9402f', None, 0); poles(b, [k1 + [-.05, .35, -.03], (0, -1.55, .5)], .008, cord, 5); poles(b, [j2, (.62, -.2, .5)], .007, cord, 5); return made(b, 'sailing-dinghy', large=True, rough=.5)


@life('inflatable-research-boat')
def _():
    # A soft inflatable workboat 5.8 m long, as used in Antarctica: black tubes, a hard floor, an outboard motor, boxes, a net for plankton and an oar.
    b = Body(); rub = coat('#33373a', '#5b5f60', .35, .5, .25); grey = coat('#6e757a', '#8b9194', .4, .5)
    def tube(p, u, v): c = rub(p, u, v); y = p[..., 1]; k = np.abs((y + .15) / 1.32 - np.round((y + .15) / 1.32)) * 1.32; return mix(mix(c, hexc('#4b5053'), k < .035), hexc('#8d2f22') * .9, (np.abs(p[..., 2] - .3) < .035) & (y > -2.9))
    path = [(.76, -2.85, .27), (.77, -1.6, .25), (.77, .3, .25), (.72, 1.5, .3), (.48, 2.2, .42), (0, 2.62, .52), (-.48, 2.2, .42), (-.72, 1.5, .3), (-.77, .3, .25), (-.77, -1.6, .25), (-.76, -2.85, .27)]
    blob(b, path, [(0, .03), (.03, .15), (.07, .25), (.5, .255), (.93, .25), (.97, .15), (1, .03)], [(0, .03), (.03, .15), (.07, .25), (.5, .255), (.93, .25), (.97, .15), (1, .03)], tube, nu=18, nv=110)
    for sg in (1, -1): pipe(b, [(sg * 1.005, -2.3, .2), (sg * 1.015, 0, .2), (sg * .97, 1.4, .26), (sg * .72, 2.12, .37), (sg * .3, 2.68, .5)], .03, coat('#1f2224'), nu=6, nv=40)
    y = np.linspace(-2.35, 2.2, 26); w = np.interp(y, [-2.35, 1.2, 1.9, 2.2], [.62, .62, .42, .2]); g = np.linspace(-1, 1, 9)[:, None]; k = np.interp(y, [-2.35, -.5, 1.2, 2.2], [-.12, -.16, -.12, .22]); grid(b, np.stack([g * w, np.broadcast_to(y, (9, 26)), k + np.abs(g)**1.3 * (.2 - k * .3)], -1), coat('#3e4346', '#6a6f70', .3, .4))
    y = np.linspace(-2.35, 1.75, 12); w = np.interp(y, [-2.35, 1.2, 1.75], [.6, .6, .42]); grid(b, np.stack([g * w, np.broadcast_to(y, (9, 12)), np.interp(y, [-2, 1, 1.75], [.1, .1, .2]) + 0 * g], -1), lines(coat('#8d9396', '#6b7072', .4, .3), .82, 1, wide=.02, much=.8))
    box(b, (0, -2.36, .29), (1.12, .05, .56), wood('#8c6239', grain=0, plank=.5, seam=.05), bevel=.3)
    # The outboard motor
    m = coat('#2b3036', None, 0, .3, .1); blob(b, [(0, -2.98, .82), (0, -2.75, .9), (0, -2.42, .87), (0, -2.24, .82)], [(0, .1), (.25, .2), (.7, .2), (1, .12)], [(0, .12), (.3, .21), (.7, .2), (1, .11)], m, nu=18, nv=16, power=3.2); blob(b, [(0, -2.7, .72), (0, -2.7, .55)], .16, .21, coat('#50575c'), nu=14, nv=4, power=3, up=(0, 1, 0)); blob(b, [(0, -2.68, .66), (0, -2.7, .1), (0, -2.72, -.42)], [(0, .08), (1, .035)], [(0, .14), (.5, .11), (1, .13)], m, nu=12, nv=10, up=(0, 1, 0)); bx(b, (0, -2.74, -.2), (.26, .42, .014), m)
    blob(b, [(0, -2.42, -.47), (0, -2.6, -.47), (0, -2.92, -.47)], [(0, .01), (.4, .06), (1, .045)], [(0, .01), (.4, .06), (1, .045)], m, nu=12, nv=12); slab(b, [(-2.6, -.5), (-2.8, -.5), (-2.8, -.68)], 0, m, .02, axis=0); screw(b, (0, -2.97, -.47), .17, coat('#9aa0a3'), blades=3); bx(b, (0, -2.45, .55), (.22, .16, .26), coat('#50575c')); bar(b, (0, -2.3, .78), (.05, -1.75, .84), .025, m, n=8); bar(b, (.04, -1.9, .82), (.055, -1.66, .85), .035, coat('#111'  '213'), n=8)
    # Work gear: a tank, boxes, a plankton net with its hoop, a coil of rope, two paddles
    tank = coat('#a8321f', None, 0, .3); box(b, (-.3, -1.95, .25), (.34, .52, .28), tank, bevel=.35); cyl(b, (-.3, -1.85, .38), .035, .04, coat('#161718'), n=12); box(b, (.33, -1.3, .29), (.46, .66, .36), coat('#d7d5cb', '#a7a69c', .2, .3), bevel=.12); bx(b, (.33, -1.3, .485), (.49, .69, .05), coat('#c9c7bc')); box(b, (-.28, -.75, .25), (.42, .55, .28), coat('#4f6a3a', None, 0, .3), bevel=.12); bx(b, (-.28, -.75, .4), (.44, .57, .03), coat('#435c31'))
    ring(b, (.12, .1, .41), .28, .013, coat(STEEL), (PI / 2, 0, 0), n=30, m=6); lathe(b, (.12, .1, .41), [(.28, 0), (.22, .3), (.13, .62), (.06, .9), (.05, .92)], coat('#dcd9c8', None, 0, .1), turn=(-PI / 2 - .28, 0, 0), n=22); bar(b, (.12, 1.0, .17), (.12, 1.2, .2), .055, coat('#c9c5b0'), n=12)
    for i in range(4): ring(b, (-.33, .2, .125 + i * .035), .19 - .012 * (i % 2), .02, coat('#d6b84a', None, 0, .1), n=26, m=6)
    for sg in (1, -1): a = np.array([sg * .53, -1.5, .47]); bar(b, a, a + [0, 1.35, 0], .017, wood('#c69a63', plank=.4, seam=0), n=8); blob(b, [a + [0, 1.33, 0], a + [0, 1.5, 0], a + [0, 1.85, .02]], [(0, .02), (.4, .07), (1, .075)], [(0, .017), (1, .006)], coat('#d2ab2f'), nu=10, nv=8)
    rope = coat('#cfcab8', None, 0, .1)
    for sg in (1, -1):
        for i in range(6): y0 = -2.1 + i * .62; e = .0 if i < 5 else .03; pipe(b, [(sg * (.95 - e), y0, .42), (sg * (1.02 - e), y0 + .31, .33), (sg * (.95 - e * 2), y0 + .62, .42)], .01, rope, nu=5, nv=9); cyl(b, (sg * (.93 - e), y0, .4), .045, .035, coat('#22262a'), turn=(0, sg * .9, 0), n=10)
    pipe(b, [(0, 2.8, .6), (.1, 2.5, .8), (0, 1.9, .5), (-.15, 1.4, .25), (.1, 1.2, .24)], .012, rope, nu=6, nv=30); return made(b, 'inflatable-research-boat', large=True, rough=.7)


# --- larger vessels -------------------------------------------------------------------------------------
def raft(b, c, turn=0., r=.32, l=1.15, axis='y'):
    """A life raft in its white canister."""
    lathe(b, np.array(c, float) - (np.array([0, -l / 2, 0]) if axis == 'y' else np.array([l / 2, 0, 0])), [(0, 0), (r * .8, .03), (r, .12), (r, l - .12), (r * .8, l - .03), (0, l)], lines(coat('#e6e5df'), l / 2, 1 if axis == 'y' else 0, '#333333', .05, .6), turn=(PI / 2, 0, 0) if axis == 'y' else (0, PI / 2, 0), n=14)


def radar(b, c, w=1.4, paint=None):
    c = np.array(c, float); p = paint or coat('#e2e2dc'); cyl(b, c, .16, .3, p, n=10); bx(b, c + [0, 0, .38], (w, .16, .14), p)


def buoy(b, c, turn=(0, PI / 2, 0), r=.32):
    ring(b, c, r, r * .27, lambda p, u, v: np.where(((u * 8).astype(int) % 2 == 0)[..., None], hexc('#d2502a'), hexc('#e6e3da')), turn, n=22, m=8)


@life('lifeboat')
def _():
    # An all-weather rescue boat 17 m long: a fast hull with a fender all round, a low closed wheelhouse, a flying bridge, and propellers in tunnels.
    b = Body(); orange = coat('#d8551f', '#c44a1a', .3, 1.2, .1); white = coat('#e9e8e2', None, 0, 1, .1); deckp = coat('#62696d', '#7b8184', .3, .6); steel = coat('#aeb4b6', None, 0, .5)
    st = [(-8.2, 2.55, 1.35, -.75, 2.4), (-5, 2.75, 1.3, -1.0, 1.7), (0, 2.85, 1.45, -1.25, 1.2), (4, 2.45, 1.85, -1.15, .95, .1), (7, 1.2, 2.35, -.65, .7, .4), (8.1, .03, 2.6, -.1, .6, .7)]
    h = skin(b, st, ship('#d8551f', '#23282c', at=.24, line='#e9e8e2', size=.7, streak=.0), nv=70, nu=14, deck=.12, deck_paint=deckp)
    for sg in (1, -1): pipe(b, edge(h, -8.2, 8.75, sg, .1, -.06, 20), .13, coat('#25282b', '#45494b', .3, .5), nu=9, nv=56); railing(b, edge(h, -7.8, -2.4, sg, .12, .25, 5), steel, 1.05, 1.5, .022, 3); railing(b, edge(h, 3.4, 8.5, sg, .1, .2, 9), steel, .95, 1.2, .022, 3)
    pipe(b, [(-2.6, -8.28, 1.22), (0, -8.3, 1.22), (2.6, -8.28, 1.22)], .13, coat('#25282b'), nu=9, nv=12)
    # The wheelhouse and the raised deck in front of it
    P = [(-4.6, 1.75, 1.2, 1.55), (-4.5, 1.8, 3.2, 1.5), (1.0, 1.9, 3.45, 1.5), (2.4, 1.75, 2.45, 1.45), (4.6, 1.35, 2.35, 1.1), (5.6, .8, 2.1, .7)]
    def house(p, u, v):
        c = white(p, u, v); y, z = p[..., 1], p[..., 2]; side = (z > 2.45) & (z < 3.05) & (y > -3.9) & (y < 1.35); k = np.abs((y + 4.1) / 1.05 - np.round((y + 4.1) / 1.05)) * 1.05 > .1; front = (y >= 1.3) & (y < 2.2) & (z > 2.62) & (z < 3.27); f = np.abs(np.abs(p[..., 0]) - .55) > .06; c = mix(c, hexc('#d8551f'), (z < 1.95) & (z > 1.6)); return np.where(((side & k & (np.abs(p[..., 0]) > 1.3)) | (front & f & (np.abs(p[..., 0]) < 1.5)))[..., None], hexc(GLASS) * (1 + .5 * sstep(2.4, 3.1, z))[..., None], c)
    y = np.array([q[0] for q in P]); rows = []
    for j, (yy, w, z, wt) in enumerate(P): g = np.array([(1, .0), (1, 0), (.985, .5), (wt / w, .93), (wt / w * .9, 1), (0, 1.03)]); base = float(np.interp(yy, h['y'], h['top'])) - .15; right = [(w * x, yy, base + (z - base) * f) for x, f in g]; rows.append(right + [(-a, c, d) for a, c, d in right[::-1]])
    R = np.array(rows); t = np.linspace(0, 1, 60); s = np.linspace(0, 1, 6); D = np.zeros((60, 12, 3))
    for i in range(12):
        for a in range(3): D[:, i, a] = np.interp(t, s, R[:, i, a])
    grid(b, np.concatenate([D[:1] * [0, 1, 1], D, D[-1:] * [0, 1, 1]]).transpose(1, 0, 2), house)
    bx(b, (0, -4.66, 2.1), (.8, .06, 1.7), coat('#9da3a6')); box(b, (0, -1.3, 3.62), (2.6, 2.6, .5), orange, bevel=.25); bx(b, (0, .05, 4.05), (2.2, .06, .55), coat(GLASS, None, 0), turn=(-.35, 0, 0)); [box(b, (sg * .6, -1.4, 4.05), (.5, .5, .75), coat('#2b2f33'), bevel=.3) for sg in (1, -1)]
    for sg in (1, -1): poles(b, [(sg * 1.3, -2.8, 3.4), (sg * 1.05, -3.1, 5.6), (sg * .5, -3.15, 5.9), (0, -3.15, 5.95)], .055, white, 8); b.keep(3); bar(b, (sg * .9, -3.1, 5.6), (sg * .95, -3.3, 7.6), .014, coat('#d9d9d2'), n=5)
    bx(b, (0, -3.1, 5.55), (2.2, .5, .08), white); radar(b, (0, -3.05, 5.95), 1.5); bar(b, (0, -3.35, 5.6), (0, -3.35, 7.5), .02, white, n=5); b.keep(); b.hard.ball((.0, -3.35, 7.5), .1, coat('#2a62b5')); b.hard.ball((.75, -3.1, 5.78), .2, white); [cyl(b, (sg * .75, .55, 3.55), .16, .3, steel, turn=(-PI / 2, 0, 0), n=12) for sg in (1, -1)]
    box(b, (0, -6.3, 1.62), (1.9, 2.9, .75), coat('#3a4045', '#5a6064', .2, .5), bevel=.3); blob(b, [(0, -7.6, 2.12), (0, -6.5, 2.15), (0, -5.1, 2.3)], [(0, .6), (.6, .65), (1, .1)], .2, coat('#c5481a'), nu=14, nv=14); bar(b, (1.75, -5.2, 1.2), (1.75, -5.2, 3.3), .1, steel, n=10); bar(b, (1.75, -5.2, 3.3), (.6, -7.2, 4.0), .08, steel, n=9); raft(b, (-1.5, -5.6, 1.6)); [buoy(b, (sg * 1.93, -3.4, 1.95)) for sg in (1, -1)]
    cyl(b, (0, 6.6, 2.15), .22, .35, steel, n=12); bx(b, (0, 7.7, 2.42), (.35, .8, .12), steel)
    dark = coat('#2a2f33', '#4c5144', .4, .5); bronze = coat('#a9803f', '#6f7a55', .3, .3)
    blob(b, [(0, -6.0, -1.0), (0, 0, -1.3), (0, 5.2, -1.1)], .09, .18, dark, nu=8, nv=20, power=4)
    for sg in (1, -1): bar(b, (sg * 1.35, -4.0, -.8), (sg * 1.35, -6.6, -1.05), .05, steel, n=8); screw(b, (sg * 1.35, -6.7, -1.06), .48, bronze, blades=5, chord=.42); slab(b, [(-7.2, -.7), (-7.75, -.7), (-7.7, -1.62), (-7.3, -1.6)], sg * 1.35, dark, .07, axis=0); slab(b, [(-5.2, -.7), (-6.4, -.8), (-6.4, -1.7), (-6.0, -1.72)], sg * 1.35, dark, .09, axis=0); bx(b, (sg * 1.9, -8.25, -.45), (1.1, .5, .05), steel)
    return made(b, 'lifeboat', large=True, rough=.42)


@life('fishing-trawler')
def _():
    # A stern trawler 24 m long: a deep hull, a covered foredeck, the wheelhouse forward, a gantry and a net drum aft, and two steel doors for the net.
    b = Body(); white = coat('#e3e1d8', '#b98a63', .18, 1.5, .15); blue = coat('#1f4f63', None, 0, 1); deckp = coat('#5d5a50', '#7a5134', .35, 1); yel = coat('#c98f28', '#80502b', .2, 1); steel = coat('#7d8386', '#76472b', .3, .6); st = [(-11.4, 3.0, 1.75, -1.4, 2.6), (-9, 3.5, 1.65, -2.5, 1.7), (-3, 3.75, 1.6, -3.2, 1.6), (4, 3.6, 2.3, -3.1, 1.3, .1), (9, 2.1, 3.5, -2.7, .85, .7), (11, .06, 4.2, -1.6, .7, 1.3)]
    side = ship('#1f5068', '#7a2f27', at=.4, size=1.4, streak=.8, line='#dedbd0'); h = skin(b, st, side, nv=80, nu=14, deck=.75, deck_paint=deckp)
    # The high bow and the covered deck
    for sg in (1, -1): e = edge(h, -11.4, 12.2, sg, 0, 0, 30); pipe(b, e, .09, white, nu=7, nv=60); q = edge(h, 2.5, 12.1, sg, .0, .0, 14); up = np.interp(q[:, 1], [2.5, 4, 12.2], [1.1, 1.35, .75]); grid(b, np.stack([q, q + np.stack([0 * up - sg * .0, 0 * up, up], -1)], 1), blue)
    ys = np.linspace(2.5, 12.1, 14); w = np.interp(ys, h['y'], h['w']); z = np.interp(ys, h['y'], h['top']) + np.interp(ys, [2.5, 4, 12.2], [1.1, 1.35, .75]); g = np.linspace(-1, 1, 5)[:, None]; grid(b, np.stack([g * w, np.broadcast_to(ys, (5, 14)), z + .06 * w * (1 - g * g)], -1), deckp); [railing(b, np.stack([sg * (w[5:] - .05), ys[5:], z[5:]], -1)[::2], white, .9, 1.4, .025, 2) for sg in (1, -1)]
    bx(b, (0, 2.5, 2.2), (7.0, .1, 2.8), white)
    # Wheelhouse
    bx(b, (0, 3.6, 4.1), (5.2, 4.6, 2.0), glazed(white, (4.2, 4.6), 1.5, .42, '13', edge='#8f8e86')); bx(b, (0, 4.0, 6.25), (4.5, 3.4, 2.4), glazed(white, (6.35, 7.15), .74, .6, '0123', edge='#33383b'), taper=(1.03, 1.1)); bx(b, (0, 4.05, 7.52), (4.9, 4.1, .16), blue); bx(b, (0, 3.6, 5.13), (5.6, 5.0, .1), white); railing(b, [(-2.7, 1.3, 5.15), (2.7, 1.3, 5.15)], white, 1, 1.3, .025)
    for sg in (1, -1): railing(b, [(sg * 2.7, 1.3, 5.15), (sg * 2.7, 6, 5.15)], white, 1, 1.3, .025); raft(b, (sg * 2.35, 2.0, 5.5)); buoy(b, (sg * 2.68, 3.4, 4.1)); box(b, (sg * 2.95, 6.0, 5.6), (.35, .5, .3), coat('#7c2320'))
    bar(b, (0, 3.4, 7.6), (0, 3.2, 12.2), .13, white, r2=.07, n=8); b.keep(); bar(b, (-1.3, 3.25, 10.2), (1.3, 3.25, 10.2), .04, white); radar(b, (0, 3.75, 9.2), 1.7); bx(b, (0, 3.6, 9.15), (.4, .9, .06), white); [bar(b, (x, 3.25, 10.2), (x, 3.3, 12.8), .015, white, n=5) for x in (-1.2, -.6, .9)]; b.hard.ball((1.25, 3.25, 10.45), .24, white); cyl(b, (1.5, 2.2, 5.2), .38, 2.9, blue, n=16); cyl(b, (1.5, 2.2, 8.1), .16, .5, coat(BLACK), n=10)
    poles(b, [(0, 3.2, 12.1), (0, 12.3, 5.5)], .015, steel, 5)
    # Gantry, net drum, winches and doors
    for sg in (1, -1):
        bar(b, (sg * 2.75, -9.8, .9), (sg * 2.6, -9.8, 6.0), .2, yel, n=9); bar(b, (sg * 2.6, -9.8, 5.8), (sg * 1.9, -6.2, 3.7), .12, yel, n=8); bar(b, (sg * 1.9, -6.2, .9), (sg * 1.9, -6.2, 3.8), .15, yel, n=8); box(b, (sg * 3.18, -11.35, 1.75), (.12, 1.9, 1.35), coat('#77402a', '#9a9488', .35, .5), turn=(.08, 0, 0), bevel=.2); [bx(b, (sg * 3.27, -11.35, 1.45 + .5 * i), (.08, 1.8, .1), steel) for i in range(2)]; ring(b, (sg * 2.2, -10.15, 5.5), .3, .09, steel, (0, PI / 2, 0), n=16, m=6); poles(b, [(sg * 1.5, -2, 1.9), (sg * 2.2, -10.15, 5.75), (sg * 3.1, -11.2, 2.5)], .025, steel, 5); cyl(b, (sg * 1.5 - .75, -1.6, 1.9), .7, 1.5, steel, turn=(0, PI / 2, 0), n=18); cyl(b, (sg * 1.5 - .6, -1.6, 1.9), .55, 1.2, coat('#5b5347'), turn=(0, PI / 2, 0), n=16)
        railing(b, edge(h, -11.2, -2, sg, 0, .05, 5), white, .55, 1.8, .025, 1)
    bar(b, (-2.6, -9.8, 6.0), (2.6, -9.8, 6.0), .2, yel, n=9); bar(b, (-1.9, -6.2, 3.7), (1.9, -6.2, 3.7), .13, yel, n=8)
    net = lambda p, u, v: mix(np.broadcast_to(hexc('#2f7a5a'), p.shape), hexc('#c26a2f'), sstep(.52, .6, fbm(p, 1.1, 3))) * (.5 + .8 * fbm(p, 9, 6))[..., None]
    lathe(b, (-1.5, -8.0, 2.2), [(0, 0), (.35, 0), (.95, .02), (1.06, .5), (.98, 1.1), (1.1, 1.8), (1.0, 2.5), (.95, 2.98), (.35, 3), (0, 3)], net, turn=(0, PI / 2, 0), n=22, bump=lambda p, u, v: fbm(p, 14, 3) * 2); [cyl(b, (x, -8.0, 2.2), 1.28, .07, yel, turn=(0, PI / 2, 0), n=22) for x in (-1.62, 1.55)]; [bx(b, (x, -8, 1.5), (.18, .7, 1.4), yel) for x in (-1.8, 1.8)]
    bx(b, (0, -4.3, 1.35), (2.2, 2.2, .7), steel); bx(b, (0, -4.3, 1.75), (2.4, 2.4, .12), coat('#50575a')); [bx(b, (-2.6, -4.6 + i * .75, 1.2 + .0 * i), (.9, .6, .5), coat(q, None, 0, .5)) for i, q in enumerate(('#c9c6ba', '#386a94', '#c9c6ba', '#b7472e'))]
    blob(b, [(2.5, -4.6, 1.1), (2.5, -3.6, 1.25), (2.5, -2.7, 1.1)], [(0, .3), (.5, .7), (1, .3)], [(0, .2), (.5, .45), (1, .2)], net, nu=12, nv=12)
    anti = coat('#6f2b24', '#56603c', .4, 1); blob(b, [(0, -9.5, -3.2), (0, -3, -3.4), (0, 7.5, -3.2), (0, 9.8, -2.7)], .16, .3, anti, nu=8, nv=24, power=5); slab(b, [(-9.6, -1.2), (-10.9, -1.2), (-11.0, -3.3), (-9.7, -3.4)], 0, anti, .2, axis=0); b.keep(); bx(b, (0, -9.9, -3.4), (.3, 2.2, .16), anti); screw(b, (0, -9.25, -2.3), .95, coat('#a5803f', '#5f6a48', .4, .4), blades=4, chord=.4); lathe(b, (0, -9.7, -2.3), [(1.0, 0), (1.12, .1), (1.16, .5), (1.06, .85), (1.0, .8), (1.0, 0)], anti, turn=(-PI / 2, 0, 0), n=30)
    blob(b, [(-1.1, 11.75, 2.6), (-1.1, 11.6, 1.9)], .1, .12, steel, nu=8, nv=5, up=(0, 1, 0)); return made(b, 'fishing-trawler', large=True, rough=.5)


@life('tall-ship')
def _():
    # A full-rigged training ship: three masts, each with five square sails, with jibs, staysails and a spanker. 67 m along the hull.
    b = Body(); teak = wood('#a4835a', grain=1, plank=.35, across=0, seam=.3); mast = coat('#c69a55', '#a87b3c', .3, 2, .1); white = coat('#e8e6dc', None, 0, 2, .1); black = coat('#24272a', None, 0, 1); gold = coat('#b98d3c', None, 0, 1)
    def side(p, u, v): c = ship('#22282c', '#7c3a2b', at=.5, size=2.5, streak=.12, line='#dad5c6', stripe=(2.0, 3.1, '#e4e1d6'))(p, u, v); k = np.abs(p[..., 1] / 2.6 - np.round(p[..., 1] / 2.6)) * 2.6; m = (k < .38) & (np.abs(p[..., 2] - 2.55) < .36) & (np.abs(p[..., 1]) < 24); return mix(c, hexc('#1c2022'), m * (FINE[0] < .3))
    st = [(-29.5, 2.4, 4.9, 1.3, 1.3, -2.6), (-27, 4.2, 4.6, -3.6, .75, -.8), (-18, 5.4, 4.1, -4.6, .95), (-4, 5.8, 3.8, -4.8, 1.25), (12, 5.5, 4.0, -4.7, 1.05), (22, 3.7, 4.6, -4.4, .75, .5), (28, 1.1, 5.4, -3.3, .6, 1.5), (30, .06, 5.8, -1.4, .55, 2.6)]
    h = skin(b, st, side, nv=90, nu=13, deck=.95, deck_paint=teak); blob(b, [(0, -27.3, -4.0), (0, -5, -5.05), (0, 20, -4.85), (0, 28, -3.5)], .16, .3, coat('#6d3327'), nu=8, nv=24, power=5); slab(b, [(-27.8, 1.2), (-28.7, .8), (-29.3, -4.2), (-27.6, -4.4)], 0, coat('#6d3327', '#4c5535', .4, 1), .28, axis=0)
    for sg in (1, -1): pipe(b, edge(h, -31.5, 32, sg, -.03, .0, 26), .13, wood('#8a5a33', plank=1, seam=0), nu=6, nv=60)
    for y, l, w, z in ((-13, 9, 4.6, 4.9), (3, 7, 4.4, 4.7), (-25, 6, 4.6, 5.5), (20.5, 5, 3.6, 5.2)): bx(b, (0, y, z), (w, l, 2.1), glazed(white, (z - .1, z + .5), 1.5, .6, '13', edge='#8a5a33')); bx(b, (0, y, z + 1.1), (w + .5, l + .5, .12), teak)
    for sg in (1, -1):
        for y in (-8.5, 9.5): blob(b, [(sg * 3.9, y - 3, 5.7), (sg * 3.9, y - 1.4, 5.35), (sg * 3.9, y + 1.4, 5.35), (sg * 3.9, y + 3, 5.7)], [(0, .1), (.25, .75), (.75, .75), (1, .1)], [(0, .2), (.25, .55), (.75, .55), (1, .2)], white, nu=12, nv=16); [bar(b, (sg * 4.6, y + q, 3.5), (sg * 4.0, y + q, 7.2), .08, white, n=6) for q in (-1.8, 1.8)]
    ring(b, (0, -28.2, 5.6), .75, .06, wood('#7a4a28', plank=1, seam=0), (PI / 2, 0, 0), n=22, m=6); bx(b, (0, -28.5, 5.2), (.5, .5, 1.1), teak)
    spr0, spr1 = np.array([0, 28, 5.6]), np.array([0, 41, 9.9]); bar(b, spr0, spr1, .34, mast, r2=.14, n=10); wire = coat('#2a2a28', None, 0); masts = {}
    # Masts, yards and square sails. The wind comes from behind, a little from the left, so the yards are braced round.
    yaw = .32; D = np.array([math.sin(yaw), math.cos(yaw), 0]); X = np.array([math.cos(yaw), -math.sin(yaw), 0]); C = '#ebe4d2'
    for name, y, top, s in (('fore', 17, 44, .95), ('main', -1, 47.5, 1.), ('mizzen', -17, 39.5, .82)):
        rake = lambda z, y=y: np.array([0, y - (z - 4) * .035, z]); masts[name] = rake; bar(b, rake(2.8), rake(4 + (top - 4) * .5), .42 * s, mast, r2=.36 * s, n=10); bar(b, rake(4 + (top - 4) * .46), rake(top), .27 * s, mast, r2=.09, n=8)
        z = np.array([7.2, 15.5, 21.5, 27.5, 33.2, 38.2]); z = 7.4 + (z - 7.2) * (top - 9.5) / (47.5 - 9.5); half = np.array([11.5, 11.4, 10.2, 8.6, 7.0, 5.2]) * s
        if name == 'mizzen': half[0] = half[1]
        for i in range(1, 6):
            c = rake(z[i]) + D * .55; bar(b, c - X * half[i], c, .07, mast, r2=.2 * s, n=7, caps=False); bar(b, c, c + X * half[i], .2 * s, mast, r2=.07, n=7, caps=False)
            if name == 'mizzen' and i == 1: continue
            lo = rake(z[i - 1]) + D * (.75 if i > 1 else 1.4); w0, w1 = half[i - 1] * .95 if i > 1 else half[1] * .93, half[i] * .94; up = np.array([0, 0, .45 if i > 1 else 0.6]); dn = np.array([0, 0, -.18])
            sail(b, [lo - X * w0 + up, lo + X * w0 + up, c + X * w1 + dn, c - X * w1 + dn], 1.9 * (w0 / 10), D, cut=8, colour=C, n=10, thick=.03)
        k = z[1] + .6
        for sg in (1, -1):
            for j in range(4): e = np.array([sg * (float(np.interp(y - 2.6 * s - j * .8, h['y'], h['w'])) + .05), y - 1.0 - j * 1.05, 4.0]); bar(b, e, rake(k) + [sg * .5, 0, 0], .05, wire, n=4, caps=False)
            for j in range(5): f = (j + 1) / 7; a = np.array([sg * (float(np.interp(y - 2, h['y'], h['w'])) + .05), y - 1.0, 4.0]); q = a + [0, -3.15, 0]; t = rake(k) + [sg * .5, 0, 0]; bar(b, a + (t - a) * f, q + (t - q) * f, .03, wire, n=4, caps=False)
            e = np.array([sg * (float(np.interp(y - 5, h['y'], h['w']))), y - 5.2, 4.0]); [bar(b, e, rake(q), .035, wire, n=4, caps=False) for q in (z[3], top - 2)]
        slab(b, [(1.6 * s, y - .9 + 1), (1.6 * s, y - 1.6), (-1.6 * s, y - 1.6), (-1.6 * s, y + .1)], k - .4, teak, .15); b.hard.ball(rake(top) + [0, 0, .1], .18, gold)
    F, M, Z = masts['fore'], masts['main'], masts['mizzen']
    def three(a, e, c, belly, lee=np.array([1., 0, 0])):  # a triangular sail: tack, clew, head
        a, e, c = [np.array(q, float) for q in (a, e, c)]; s = np.linspace(0, 1, 12)[:, None]; r = np.linspace(0, 1, 8); P = np.stack([(a + (c - a) * s) * (1 - q) + (e + (c - e) * s) * q + lee * belly * math.sin(q * PI) * np.sin(np.clip(s * .92 + .06, 0, 1) * PI)**.7 for q in r]); n = np.array([.015, 0, 0]); col = hexc(C)
        grid(b, np.concatenate([P + n, P[::-1] - n]), lambda p, u, v: col * (.9 + .16 * fbm(p, .9, 3) - .14 * (np.abs(p[..., 2] / .95 - np.round(p[..., 2] / .95)) < .04))[..., None])
    along = lambda f: spr0 + (spr1 - spr0) * f
    for f, zt, ce in ((.98, 40, (2.2, 26.5, 9.8)), (.75, 34, (2.2, 24, 9)), (.5, 28, (2.1, 22, 8.4)), (.25, 21.5, (2, 20.2, 7.8))): a, t = along(f), F(zt); bar(b, a, t, .04, wire, n=4, caps=False); three(a + (t - a) * .06, ce, a + (t - a) * .86, 1.1)
    for A, B_, z0, z1, ce in ((F, M, 6.5, 24, (1.6, 1.5, 7.4)), (F, M, 17, 34, (1.4, 1.2, 16.2)), (M, Z, 6.5, 21, (1.5, -15, 7.4)), (M, Z, 16, 30, (1.3, -15, 15.4))): a, t = A(z0) + [0, -.8, 0], B_(z1); bar(b, a, t, .04, wire, n=4, caps=False); three(a + (t - a) * .05, ce, a + (t - a) * .85, .8)
    g0, g1, k0, k1 = Z(16.5) + [0, -.5, 0], np.array([2.4, -28, 22.5]), Z(7.6) + [0, -.5, 0], np.array([3.0, -31, 8.6]); bar(b, g0, g1, .16, mast, r2=.09, n=7); bar(b, k0, k1, .19, mast, r2=.1, n=7); sail(b, [k0 + [0, 0, .3], k1 + [0, .5, .3], g1 + [0, .5, -.3], g0 + [0, 0, -.3]], 1.1, (1, .1, 0), colour=C, cut=8, n=10, thick=.03); three(g0 + [0, -.4, .6], g1 + [0, .4, .3], Z(33), .6)
    for a, e in ((spr1, F(43)), (along(.9), (0, 31.8, 1)), (F(43), M(33)), (M(46.5), Z(28))): bar(b, a, e, .045, wire, n=4, caps=False)
    return made(b, 'tall-ship', large=True, rough=.75)


def vessel_top(b, tiers, white, trim, rail=None):
    """The decks of a ship's superstructure: (y middle, z bottom, wide, long, high, windows or None), from the bottom up."""
    for y, z, w, l, t, win in tiers:
        p = glazed(white, (z + t * .42, z + t * .74), *(win[:2]), win[2], edge=win[3] if len(win) > 3 else None, c=(0, y)) if win else white; bx(b, (0, y, z + t / 2), (w, l, t), lines(p, 99)); bx(b, (0, y, z + t + .06), (w + .9, l + .9, .14), trim)
        if rail: e, f = w / 2 + .35, l / 2 + .35; railing(b, [(-e, y - f, z + t + .1), (e, y - f, z + t + .1), (e, y + f, z + t + .1), (-e, y + f, z + t + .1), (-e, y - f, z + t + .1)], rail, 1.05, 2.6, .035, 2)


def crane(b, c, paint, h=6., reach=12., up=.5, turn=0., r=.55):
    c = np.array(c, float); d = np.array([math.sin(turn), math.cos(turn), 0]); cyl(b, c, r, h, paint, r2=r * .85, n=14); bx(b, c + [0, 0, h + .5], (r * 2.6, r * 3, 1.4), paint, turn=(0, 0, -turn)); a = c + d * r + [0, 0, h + .8]; e = a + d * reach * math.cos(up) + [0, 0, reach * math.sin(up)]; bar(b, a, e, r * .55, paint, r2=r * .28, n=8); bar(b, c + [0, 0, h * .55] + d * r, a + (e - a) * .4, r * .22, coat(STEEL), n=7); bar(b, e, e - [0, 0, 2.2], .05, coat('#333333'), n=5); bx(b, e - [0, 0, 2.4], (.35, .35, .6), coat('#c98f28'))


@life('icebreaker')
def _():
    # A polar icebreaker 98 m long: a round, sloping bow that rides up on the ice, a tall block of decks, a crow's nest, a crane and a helicopter deck.
    b = Body(); white = coat('#e6e3d6', '#c3a27d', .12, 4, .12); trim = coat('#cfccc0'); deckp = coat('#47564d', '#6d5a41', .3, 3); steel = coat('#a8adae'); yel = coat('#c98d25', '#8a5a2c', .2, 2); st = [(-47, 7.6, 6.2, 1.0, 2.8, -1.4), (-43, 9.0, 6.0, -4.0, 2.2, -.4), (-30, 9.7, 5.6, -7.1, 2.4), (0, 9.75, 5.6, -7.2, 2.9), (22, 9.4, 6.4, -7.0, 2.2, .3), (35, 7.4, 8.2, -4.6, 1.5, 1.6), (43, 3.6, 9.6, -1.4, 1.2, 3.4), (46, .15, 10.2, .9, 1.1, 4.8)]
    h = skin(b, st, ship('#1c3f5e', '#5d2620', at=.7, line='#1c3f5e', size=4, streak=.75), nv=90, nu=15, deck=1.0, deck_paint=deckp)
    for sg in (1, -1): pipe(b, edge(h, -47.5, 50.2, sg, 0, 0, 30), .14, white, nu=6, nv=60); railing(b, edge(h, -48, -21, sg, .9, .4, 6), white, 1.05, 3, .035)
    vessel_top(b, [(8, 5.2, 17.4, 40, 3, (2.6, .7, '0123', '#8d8a7e')), (9, 8.3, 16.4, 34, 2.8, (2.6, .7, '0123', '#8d8a7e')), (12, 11.2, 15.4, 26, 2.8, (2.6, .8, '0123', '#8d8a7e')), (14.5, 14.1, 14.2, 18, 2.7, (2.4, .8, '0123', '#8d8a7e'))], white, trim, steel)
    bx(b, (0, 17, 18.55), (22, 7.5, 3.0), glazed(white, (18.6, 19.9), 1.5, 1.28, '0123', edge='#2c3235', c=(0, 17)), taper=(1.0, 1.08)); bx(b, (0, 17, 20.2), (22.6, 8.6, .3), trim)
    bar(b, (0, 13.6, 20), (0, 13, 33), .7, white, r2=.35, n=8); b.keep(); bx(b, (0, 13.6, 25.6), (3.2, 3.0, 2.2), glazed(white, (25.7, 26.5), .9, .75, '0123', edge='#2c3235', c=(0, 13.6))); radar(b, (0, 15.6, 23.2), 3.6); bx(b, (0, 14.8, 23), (1.2, 2.8, .2), white); bar(b, (-4, 13, 29), (4, 13, 29), .12, white); [bar(b, (x, 13, 29), (x, 13, 32.5), .05, white, n=5) for x in (-3.8, -1.8, 2, 3.8)]; b.hard.ball((4.6, 11.0, 21.8), 1.3, white); b.hard.ball((-4.6, 11.0, 21.4), .9, white)
    for sg in (1, -1):
        blob(b, [(sg * 4.2, -5.6, 11.5), (sg * 4.2, -5.6, 16.5), (sg * 4.2, -6.1, 20.2)], 1.5, 2.2, coat('#1c3f5e', None, 0, 2), nu=16, nv=8, power=4, up=(0, 1, 0)); bar(b, (sg * 4.2, -6.1, 20), (sg * 4.2, -6.4, 21.4), .5, coat(BLACK), n=10)
        blob(b, [(sg * 9.2, -4.5, 12.1), (sg * 9.2, -2.5, 11.9), (sg * 9.2, 2, 11.9), (sg * 9.2, 3.8, 12.1)], [(0, .3), (.2, 1.25), (.8, 1.25), (1, .2)], [(0, .5), (.2, 1.3), (.8, 1.25), (1, .4)], coat('#d3601f', None, 0, 1), nu=14, nv=16, power=2.6); [bar(b, (sg * 8.2, y, 8.4), (sg * 9.3, y, 14), .2, white, n=6) for y in (-3, 2.4)]
    bx(b, (0, -16.5, 8.3), (13.5, 9, 6.2), lines(white, 1.1, 0, '#9b988c', .08, .6)); bx(b, (0, -16.5, 11.5), (14, 9.5, .2), trim)  # hangar
    slab(b, [(-8.6, -22), (8.6, -22), (8.6, -42), (5.5, -46), (-5.5, -46), (-8.6, -42)], 7.4, lambda p, u, v: mix(deckp(p, u, v), hexc('#d9d6c8'), (np.abs(np.hypot(p[..., 0], p[..., 1] + 33) - 6.6) < .16) | ((np.abs(np.abs(p[..., 0]) - 1.2) < .22) & (np.abs(p[..., 1] + 33) < 2)) | ((np.abs(p[..., 0]) < 1.2) & (np.abs(p[..., 1] + 33) < .22))), .3); [bar(b, (x, y, 5), (x, y, 7.4), .2, white, n=6) for x in (-7.5, 7.5) for y in (-26, -33, -40)]; [bar(b, (x, y, 7.5), (x, y, 8.4), .06, steel, n=4) for y in np.linspace(-41, -23, 8) for x in (-8.5, 8.5)]
    crane(b, (0, 33.5, 7.2), yel, 5, 14, .32, PI, .8); crane(b, (-6.6, -20.6, 5), yel, 6.5, 11, .55, PI, .6); [bx(b, (x, 38, 8.8), (1.8, 2.2, 1.5), steel) for x in (-2, 2)]; [cyl(b, (x, 41, 8.4), .35, 1, steel, n=10) for x in (-1.8, 1.8)]; bx(b, (0, 30.0, 7.4), (9, 4.4, 1.2), steel)
    [bx(b, (sg * 5.2, -44.5, 5.8), (1.4, 2, 1.4), steel) for sg in (1, -1)]; anti = coat('#5d2620', '#6b6a58', .3, 3); bronze = coat('#a8894f', '#6d6a4a', .3, 1)
    for sg in (1, -1): blob(b, [(sg * 5, -26, -4.3), (sg * 5, -33, -4.5), (sg * 5, -38, -4.6)], [(0, .2), (.3, 1.0), (1, .6)], [(0, .3), (.3, 1.3), (1, .6)], anti, nu=14, nv=14); screw(b, (sg * 5, -38.6, -4.6), 2.05, bronze, blades=4, chord=.42); slab(b, [(-40.4, -2.0), (-43.6, -2.0), (-43.6, -6.6), (-40.6, -6.6)], sg * 5, anti, .45, axis=0)
    return made(b, 'icebreaker', large=True, rough=.5)


@life('research-ship')
def _():
    # An ocean research ship 84 m long: a tall A-frame over the stern for launching a submersible, cranes, laboratories and a long working deck.
    b = Body(); white = coat('#e8e8e2', '#c2a27f', .1, 4, .1); trim = coat('#c9cbc6'); deckp = coat('#4b5a63', '#7b5c40', .25, 3); steel = coat('#9ea5a8'); buff = coat('#d2a24a', '#8a5a2c', .15, 2); st = [(-40.5, 6.9, 3.6, .3, 2.8, -.8), (-36, 7.7, 3.5, -3.0, 2.1), (-20, 8, 3.5, -5.0, 2.3), (5, 8, 3.9, -5.2, 2.5), (20, 7.3, 5.6, -5.1, 1.7, .3), (32, 4.6, 7.4, -4.8, 1.1, 1.0), (38, 1.6, 8.4, -4.0, .85, 2.0), (40, .1, 8.8, -2.6, .8, 3.0)]
    h = skin(b, st, ship('#1d4a7d', '#7a2f28', at=.6, line='#e8e8e2', size=3.5, streak=.5), nv=90, nu=14, deck=.1, deck_paint=deckp); anti = coat('#742d26', '#565c3e', .3, 2)
    for sg in (1, -1): railing(b, edge(h, -40, -8, sg, 0, .3, 8), white, 1.05, 2.6, .035); pipe(b, edge(h, 14, 42.4, sg, -.5, .0, 14), .1, white, nu=6, nv=30); q = edge(h, 16, 42.6, sg, 0, 0, 14); grid(b, np.stack([q, q + [0, 0, 1.0]], 1), coat('#1d4a7d', None, 0, 2))
    vessel_top(b, [(5, 3.7, 13.2, 26, 2.9, (2.7, .6, '0123', '#86877f')), (11, 6.6, 13.6, 24, 2.7, (2.5, .7, '0123', '#86877f')), (14, 9.4, 12.2, 17, 2.6, (2.4, .8, '0123', '#86877f')), (15.5, 12.1, 11, 12, 2.5, (2.2, .8, '0123', '#86877f'))], white, trim, steel)
    bx(b, (0, 16.5, 16.1), (13.5, 7, 2.8), glazed(white, (16.1, 17.2), 1.35, 1.14, '0123', edge='#30363a', c=(0, 16.5)), taper=(1, 1.08)); bx(b, (0, 16.5, 17.65), (14, 8, .24), trim)
    bar(b, (0, 13.5, 17.6), (0, 13, 29.5), .55, white, r2=.25, n=8); b.keep(); bar(b, (-3, 13.2, 25), (3, 13.2, 25), .1, white); radar(b, (0, 15.0, 21.0), 3.2); bx(b, (0, 14.4, 20.9), (1, 2.2, .18), white); radar(b, (0, 14.4, 23.4), 2.2); [bar(b, (x, 13.2, 25), (x, 13.2, 28.6), .045, white, n=5) for x in (-2.8, -1.4, 1.6, 2.8)]; b.hard.ball((3.6, 13.4, 19.2), 1.15, white); b.hard.ball((-3.7, 13.4, 18.9), .85, white)
    for sg in (1, -1): blob(b, [(sg * 3.6, -1.5, 9), (sg * 3.6, -1.7, 14.6)], .9, 1.5, buff, nu=16, nv=6, power=3.5, up=(0, 1, 0)); bar(b, (sg * 3.6, -1.7, 14.4), (sg * 3.6, -1.9, 15.6), .35, coat(BLACK), n=10); blob(b, [(sg * 7.4, 5, 10.8), (sg * 7.4, 6.5, 10.6), (sg * 7.4, 10, 10.6), (sg * 7.4, 11.6, 10.8)], [(0, .2), (.2, 1), (.8, 1), (1, .15)], [(0, .4), (.2, 1), (.8, 1), (1, .3)], coat('#d4642a', None, 0, 1), nu=12, nv=14, power=2.6); [bar(b, (sg * 6.6, y, 7), (sg * 7.4, y, 12.4), .16, white, n=6) for y in (6, 10.4)]
    # The A-frame, the hangar for the submersible, and a small submersible under the frame
    for sg in (1, -1): poles(b, [(sg * 4.1, -37.5, 3.4), (sg * 3.9, -41.6, 13.6)], .5, buff, 10); bar(b, (sg * 4.2, -30.5, 3.6), (sg * 4.0, -39.4, 8.6), .26, steel, n=8); ring(b, (sg * 1.1, -41.6, 12.7), .4, .13, steel, (0, PI / 2, 0), n=14, m=6)
    bar(b, (-4.4, -41.6, 13.6), (4.4, -41.6, 13.6), .6, buff, n=10); [bar(b, (sg * .9, -41.6, 13), (sg * .5, -36.6, 7.6), .04, steel, n=4) for sg in (1, -1)]
    blob(b, [(0, -39.0, 5.4), (0, -38.0, 5.6), (0, -34, 5.6), (0, -32.2, 5.4)], [(0, .3), (.2, 1.15), (.75, 1.2), (1, .9)], [(0, .4), (.2, 1.2), (.75, 1.2), (1, .8)], white, nu=16, nv=18, power=3); bx(b, (0, -35, 7.2), (1.1, 1.5, 1.7), coat('#c9502a')); b.hard.ball((0, -32.1, 5.0), 1.0, coat('#d9dbd6')); b.hard.ball((0, -31.2, 5.0), .24, coat(GLASS, None, 0)); [bar(b, (sg * .9, -38.2, 4.05), (sg * .9, -32.2, 4.05), .18, steel, n=6) for sg in (1, -1)]
    bx(b, (0, -14.6, 6.4), (10, 10.5, 5.4), lines(white, 1.0, 0, '#a3a49c', .07, .5)); bx(b, (0, -19.9, 6.0), (6, .12, 4.4), coat('#727a7e')); bx(b, (0, -14.6, 9.2), (10.6, 11, .2), trim); railing(b, [(-5.2, -20, 9.3), (5.2, -20, 9.3)], steel, 1, 2.2, .035)
    crane(b, (6.2, -24, 3.4), buff, 5.5, 13, .42, PI + .3, .65); crane(b, (-6.3, -8.6, 3.6), buff, 6, 10, .6, PI - .2, .55); [bx(b, (-5.6, y, 4.8), (2.4, 6, 2.5), lines(coat(q, None, 0, 2), .3, 1, wide=.08)) for y, q in ((-24.5, '#d8d7cf'), (-31.2, '#3f6f8d'))]; cyl(b, (3.6, -29, 4.6), 1.1, 2, steel, turn=(0, PI / 2, 0), n=16); [bx(b, (x, 33.5, 7.9), (1.6, 2, 1.3), steel) for x in (-1.6, 1.6)]; bar(b, (0, 36.4, 8), (0, 36.2, 14), .16, white, n=8)
    bulb = blob(b, [(0, 30, -3.9), (0, 37, -3.9), (0, 41.2, -3.6)], [(0, .4), (.6, 1.0), (1, .3)], [(0, .9), (.6, 1.2), (1, .4)], anti, nu=14, nv=16)
    for sg in (1, -1):  # two propellers that turn round to steer
        blob(b, [(sg * 3.6, -33.6, -2), (sg * 3.6, -33.6, -4.2)], [(0, .55), (1, .4)], [(0, .9), (1, .7)], anti, nu=12, nv=6, up=(0, 1, 0)); blob(b, [(sg * 3.6, -31.4, -4.3), (sg * 3.6, -33, -4.3), (sg * 3.6, -35.4, -4.3)], [(0, .1), (.35, .7), (1, .4)], [(0, .1), (.35, .7), (1, .4)], anti, nu=12, nv=12); screw(b, (sg * 3.6, -35.6, -4.3), 1.45, coat('#a8894f', '#6d6a4a', .3, 1), blades=4, chord=.38); slab(b, [(-28, -3.4), (-34, -1.6), (-34, -3.0), (-28.5, -4.8)], sg * 0.0, anti, .3, axis=0) if sg > 0 else None
    return made(b, 'research-ship', large=True, rough=.48)


@life('container-ship')
def _():
    # A feeder container ship 160 m long, with the bridge aft and its boxes stacked in bays, in plain colours without any names.
    b = Body(); white = coat('#e4e3dc', '#c29a72', .12, 5, .12); trim = coat('#c6c7c1'); steel = coat('#8d9396'); deckp = coat('#7a3d2c', '#5c4a3c', .3, 4); st = [(-78, 11.4, 9.4, 1.6, 3.0, -1.5), (-73, 12.4, 9.3, -4.0, 1.9), (-55, 12.6, 9.2, -8.6, 2.0), (-20, 12.6, 9.2, -9.2, 3.6), (30, 12.5, 9.2, -9.2, 3.2), (55, 9.4, 9.8, -9.1, 1.5, .8), (70, 4.4, 12.2, -8.8, .9, 3.2), (75, .2, 13.0, -7.6, .85, 5.2)]
    h = skin(b, st, ship('#1f5a50', '#7d322a', at=1.1, line='#d9d6ca', size=6, streak=.6), nv=90, nu=15, deck=1.1, deck_paint=deckp); anti = coat('#7d322a', '#5d5f45', .3, 4)
    for sg in (1, -1): pipe(b, edge(h, -78, 80, sg, 0, 0, 30), .16, white, nu=6, nv=50); railing(b, edge(h, -78, -66, sg, 0, .3, 3), white, 1.1, 3, .06)
    blob(b, [(0, 62, -6.2), (0, 72, -6.0), (0, 79, -5.0), (0, 81, -4.4)], [(0, .5), (.55, 2.1), (.85, 1.7), (1, .5)], [(0, 2.4), (.55, 2.9), (.85, 2.3), (1, .6)], anti, nu=16, nv=24)
    COL = np.array([hexc(q) for q in ('#8f2f25', '#2b5a86', '#a9562a', '#c9c7bd', '#33634a', '#6b2a2a', '#77838a', '#b88a2e', '#24405f', '#8a4a33', '#5a7f93')])
    def boxes(y0):
        def f(p, u, v):
            i = np.floor(p[..., 0] / 2.46 + 100); j = np.floor((p[..., 2] - 9.6) / 2.6 + 1e-3); c = COL[(rnd(i, j, round(y0)) * len(COL)).astype(int) % len(COL)]; flank = (np.clip((u * 4).astype(int), 0, 3) % 2 == 1) & (v > .334) & (v < .666); cap = (v <= .334) | (v >= .666); i = np.where(flank, np.floor((np.abs(p[..., 0]) - .3) / 2.46) * np.sign(p[..., 0]) + (p[..., 0] < 0) * -1 + 100, i); j = np.where(cap, np.round((p[..., 2] - 9.6) / 2.6) - 1, j); c = COL[(rnd(i, j, round(y0)) * len(COL)).astype(int) % len(COL)]; e = np.minimum(np.where(flank, 9, np.abs(p[..., 0] / 2.46 - np.round(p[..., 0] / 2.46)) * 2.46), np.where(cap, 9, np.abs((p[..., 2] - 9.6) / 2.6 - np.round((p[..., 2] - 9.6) / 2.6)) * 2.6)); rib = .94 + .08 * np.sign(np.sin(p[..., 1] * 9)) * (FINE[0] < .15); c = c * (rib * (.82 + .3 * fbm(p, .4, 3)))[..., None]
            c = mix(c, hexc('#7a4a30'), sstep(.62, .75, fbm(p * np.array([1, 1, .3]), .6, 8)) * .5); return mix(c, np.array([.05, .05, .05]), (1 - over(e, .08)) * min(1, .1 / FINE[0]) * .75)
        return f
    for n, y in enumerate((-44, -31, -18, -5, 8, 21, 34, 46.5, 58)):
        half = min(5, int((np.interp(y + 6, h['y'], h['w']) + .2) / 2.46)); r = rnd(np.arange(-half, half), n * 3); most = 3 if y > 50 else 4 if y > 40 else 5; tall = most - (r > .62) - (r > .9)
        bx(b, (0, y, 9.0), (2 * half * 2.46 + .4, 12.6, 1.3), coat('#5d4a40')); k = 0
        while k < 2 * half:
            m = k
            while m + 1 < 2 * half and tall[m + 1] == tall[k]: m += 1
            x0, x1 = (k - half) * 2.46, (m + 1 - half) * 2.46; bx(b, ((x0 + x1) / 2, y, 9.65 + tall[k] * 1.3), (x1 - x0 - .04, 12.19, tall[k] * 2.6), boxes(y)); k = m + 1
        for x in (-half * 2.46 - .3, half * 2.46 + .3): bx(b, (x, y - 6.45, 11.5), (.35, .3, 5.5), steel)
    vessel_top(b, [(-60, 8.3, 21, 13, 5.6, (2.8, .7, '0123', '#8b8c84')), (-60, 14.0, 17.5, 11.5, 5.6, (2.6, .8, '0123', '#8b8c84')), (-60, 19.7, 16.5, 10.5, 5.4, (2.5, .8, '0123', '#8b8c84'))], white, trim, steel)
    bx(b, (0, -59, 26.8), (25, 8, 3.1), glazed(white, (26.6, 27.9), 1.6, 1.4, '0123', edge='#2f3538', c=(0, -59))); bx(b, (0, -59, 28.5), (25.4, 8.6, .3), trim); bar(b, (0, -60, 28.5), (0, -60, 38), .5, white, r2=.25, n=8); radar(b, (0, -58.8, 33), 4.2); bx(b, (0, -59.2, 32.9), (1.4, 2.2, .2), white); bar(b, (-3, -60, 35), (3, -60, 35), .12, white, n=5)
    bx(b, (0, -70.2, 17.5), (6.5, 6, 18), coat('#1f5a50', None, 0, 4), taper=(.92, .85)); bx(b, (0, -70.2, 27), (5.2, 4.4, 1.4), coat(BLACK)); [cyl(b, (x, -70.2, 27.5), .4, 1.5, coat(BLACK), n=8) for x in (-1.4, 0, 1.4)]
    for sg in (1, -1): blob(b, [(sg * 11.4, -64, 15.7), (sg * 11.4, -62, 15.4), (sg * 11.4, -57.5, 15.4), (sg * 11.4, -55.5, 15.7)], [(0, .3), (.2, 1.4), (.8, 1.4), (1, .2)], [(0, .5), (.2, 1.4), (.8, 1.4), (1, .5)], coat('#d4642a', None, 0, 2), nu=12, nv=14, power=2.6)
    bar(b, (0, 69, 11.5), (0, 68.5, 25), .35, white, r2=.2, n=8); [bx(b, (x, 67, 12.0), (2.4, 3, 1.8), steel) for x in (-2.6, 2.6)]; screw(b, (0, -70.6, -5.6), 3.1, coat('#a8843f', '#6d6a4a', .3, 2), blades=5, chord=.4); slab(b, [(-72.6, -.6), (-77.2, -.6), (-77.0, -9.0), (-73.2, -9.0)], 0, anti, .7, axis=0); blob(b, [(0, -64, -5.4), (0, -70, -5.6)], [(0, 1.6), (1, .7)], [(0, 2.4), (1, .7)], anti, nu=12, nv=6)
    return made(b, 'container-ship', large=True, rough=.5)


@life('catamaran')
def _():
    # A cruising catamaran 13 m long at anchor: two slim hulls, a wide cabin, nets between the bows, a mast with its sail furled, keels and rudders.
    b = Body(); gel = coat('#efeee9', None, 0, 1, .06); grey = coat('#c4c9cb', None, 0, 1, .1); tint = coat('#1c262d', None, 0, 1, .1); alu = coat('#d3d7d8', None, 0, 1, .06); wire = coat('#878d90', None, 0); anti = coat('#24466b', '#4d5a48', .35, .8)
    for sg in (1, -1):
        x0 = sg * 2.85; n0 = len(b.hard.parts); st = [(-6.4, .55, .55, .05, 1.8), (-5.3, .82, 1.2, -.32, 1.6), (-2, .92, 1.6, -.6, 1.3), (2, .85, 1.72, -.6, 1.05), (5, .45, 1.8, -.42, .8, .02), (6.45, .03, 1.84, -.1, .7, .1)]
        def side(p, u, v): c = ship('#efeee9', '#24466b', at=.14, line='#24466b', size=.6, streak=0, weed='#77805f')(p, u, v); y, z = p[..., 1], p[..., 2]; k = np.abs(y / 1.7 - np.round(y / 1.7)) * 1.7; return np.where(((np.abs(z - 1.2) < .13) & (k > .16) & (y > -3.6) & (y < 3.6))[..., None], hexc('#1c262d'), c)
        skin(b, st, side, nv=56, nu=12, deck=.02, deck_paint=gel, camber=.06); blob(b, [(0, .9, -1.0), (0, -1.3, -1.0)], [(0, .02), (.3, .1), (1, .02)], .4, anti, nu=12, nv=10, power=5); slab(b, [(-4.4, -.3), (-4.85, -.3), (-4.8, -1.15), (-4.45, -1.15)], 0, anti, .07, axis=0); blob(b, [(0, -3.4, -.4), (0, -3.45, -.95)], .05, .16, alu, nu=8, nv=4, up=(0, 1, 0)); screw(b, (0, -3.72, -.92), .22, coat('#a8843f'), blades=3); blob(b, [(0, -3.2, -.92), (0, -3.7, -.92)], .06, .07, alu, nu=8, nv=5); [bx(b, (0, -5.85 - .28 * i, .98 - .22 * i), (1.0, .34, .08), grey) for i in range(3)]
        for q in b.hard.parts[n0:]: q['P'] = q['P'] + [x0, 0, 0]
        for q in b.hard.parts[n0:]:
            for key in ('paint',): q[key] = q[key]
        e = np.array([(x0 + sg * .85, -5.4, 1.2), (x0 + sg * .9, -2, 1.6), (x0 + sg * .8, 2, 1.72), (x0 + sg * .42, 5, 1.8), (x0, 6.35, 1.85)]); railing(b, e, wire, .65, 1.6, .014, 2)
    bridge = [(-4.8, 2.5, .95, 1.42), (2.4, 2.5, .95, 1.62)]; bx(b, (0, -1.4, 1.22), (5.2, 6.9, .62), gel); bx(b, (0, -5.0, 1.12), (4.2, .5, .3), gel)
    P = [(-2.6, 2.75, 2.75), (.6, 2.75, 2.85), (2.2, 2.3, 1.72)]; Z0 = 1.5; rows = []
    for y, w, z in ((-2.7, 2.5, 2.9), (0, 2.55, 2.98), (1.3, 2.35, 2.72), (2.6, 1.95, 1.75)): rows.append([(w * a, y, Z0 + (z - Z0) * f) for a, f in ((1, 0), (.97, .3), (.9, .75), (.8, .97), (.4, 1.03), (0, 1.05), (-.4, 1.03), (-.8, .97), (-.9, .75), (-.97, .3), (-1, 0))])
    R = np.array(rows); t = np.linspace(0, 1, 34); D = np.stack([np.stack([curve(list(zip([0, .45, .7, 1], R[:, i, a])), t) if a != 1 else np.interp(t, [0, .45, .7, 1], R[:, i, 1]) for a in range(3)], -1) for i in range(11)])
    def cabin(p, u, v):
        y, z, x = p[..., 1], p[..., 2], np.abs(p[..., 0]); m = (z > 1.95) & (z < 2.6) & (x > 1.9) & (y < 1.0) & (np.abs(y / 1.2 - np.round(y / 1.2)) > .06); f = (y > 1.15) & (y < 2.35) & (z > 1.85) & (np.abs(np.abs(x - .75) - .0) > .06) & (x < 1.95); return np.where((m | f)[..., None], hexc('#1c262d'), gel(p, u, v))
    grid(b, D, cabin); bx(b, (0, -2.72, 2.15), (4.4, .05, 1.3), tint); slab(b, [(-2.4, -5.0), (2.4, -5.0), (2.5, -2.4), (-2.5, -2.4)], 3.12, gel, .1); [bar(b, (sg * 2.2, -4.85, 1.4), (sg * 2.25, -4.85, 3.1), .045, alu, n=8) for sg in (1, -1)]; [bx(b, (sg * 1.75, -4.0, 1.75), (.9, 1.6, .45), coat('#8d969b')) for sg in (1, -1)]; bx(b, (0, -3.8, 1.95), (1.0, .9, .06), wood('#9a6a3b', plank=.3, seam=.1)); bar(b, (0, -3.8, 1.5), (0, -3.8, 1.95), .06, alu); bx(b, (1.55, -2.9, 3.35), (.6, .4, .5), gel); ring(b, (1.55, -3.2, 3.6), .33, .02, tint, (PI / 2 - .3, 0, 0), n=20, m=6)
    net = lambda p, u, v: mix(np.broadcast_to(hexc('#cfd2d0'), p.shape), hexc('#5b6468'), ((np.abs(p[..., 0] / .16 - np.round(p[..., 0] / .16)) > .16) & (np.abs(p[..., 1] / .16 - np.round(p[..., 1] / .16)) > .16)) * .75)
    for sg in (1, -1): slab(b, [(sg * .12, 2.45), (sg * 2.05, 2.45), (sg * 2.4, 5.0), (sg * .12, 5.0)], 1.58, net, .02)
    bx(b, (0, 3.7, 1.6), (.26, 2.8, .1), gel); bar(b, (-2.75, 5.05, 1.68), (2.75, 5.05, 1.68), .075, alu, n=9); bar(b, (0, 5.05, 1.68), (0, 6.6, 1.78), .06, alu, n=8)
    m0, m1 = np.array([0, 1.35, 2.7]), np.array([0, 1.0, 18.6]); blob(b, [m0, (m0 + m1) / 2, m1], .1, .15, alu, nu=10, nv=6, up=(0, 1, 0)); k0, k1 = np.array([0, 1.1, 3.75]), np.array([0, -4.7, 3.95]); bar(b, k0, k1, .1, alu, n=9); blob(b, [k0 + [0, .1, .28], (k0 + k1) / 2 + [0, 0, .3], k1 + [0, .4, .2]], [(0, .16), (.5, .19), (1, .1)], [(0, .34), (.5, .26), (1, .12)], coat('#2a4a6e', None, 0, .6, .2), nu=12, nv=14, bump=lambda p, u, v: fbm(p, 6, 3) * 2)
    bow = np.array([0, 5.05, 1.8]); a, e = bow + (m1 - bow) * .03, bow + (m1 - bow) * .92; bar(b, a, e, .055, coat('#e2e0d6', '#2a4a6e', .3, .5), r2=.035, n=8); bar(b, bow, m1 - [0, 0, .1], .012, wire, n=4, caps=False)
    for sg in (1, -1): poles(b, [(sg * 3.55, -.4, 1.75), (sg * 1.2, .7, 10.4), (0, 1.05, 16.6)], .012, wire, 4); bar(b, (0, 1.17, 10.4), (sg * 1.2, .7, 10.4), .035, alu, n=6); bar(b, (sg * .9, -5.15, 1.4), (sg * .9, -5.9, 2.5), .05, alu, n=7)
    blob(b, [(-1.3, -6.1, 2.1), (-.6, -6.1, 2.05), (.9, -6.1, 2.05), (1.4, -6.1, 2.25)], [(0, .3), (.3, .62), (.8, .6), (1, .2)], .22, coat('#7d868b', None, 0, .5), nu=12, nv=14); bar(b, (-.9, -5.9, 2.5), (.9, -5.9, 2.5), .05, alu, n=7)
    ring(b, (0, 6.6, 1.72), .07, .02, wire, (0, PI / 2, 0), n=12, m=5); b.hard.ball((0, 1.0, 18.7), .05, alu); [bx(b, (sg * 1.1, -.9, 3.03), (1.3, 1.6, .03), lines(lines(coat('#17243a', None, 0), .32, 0, '#8b98a8', .02, .7), .32, 1, '#8b98a8', .02, .7), turn=(-.03, sg * .05, 0)) for sg in (1, -1)]; return made(b, 'catamaran', large=True, rough=.3)


# --- structures -----------------------------------------------------------------------------------------
@life('lighthouse', 'z')
def _():
    # A granite lighthouse tower 36 m tall on a sea rock, with its gallery, a black lantern and a low keepers' house.
    b = Body(); G = hexc('#9f9187')
    def granite(p, u, v): a = np.arctan2(p[..., 1], p[..., 0]); z = p[..., 2]; row = np.floor(z / .55); r = np.hypot(p[..., 0], p[..., 1]); k = a * 11 / PI + .5 * (row % 2); col = np.floor(k); e = (np.abs(z / .55 - np.round(z / .55)) < .05) | (np.abs(k - np.round(k)) < .03); c = G * (.82 + .16 * rnd(row, col, 3) * (FINE[0] < .1) + .05 + .22 * (fbm(p, 1.4, 5) - .5))[..., None]; c = mix(c, G * .55, e * .6); c = mix(c, hexc('#6e7355'), sstep(.55, .75, fbm(p * np.array([1, 1, .25]), .6, 9)) * .4); w = (np.abs(((a + PI / 2) / (PI / 2)) - np.round((a + PI / 2) / (PI / 2))) * PI / 2 * r < .45) & (np.abs((z - 13.5) / 6 - np.round((z - 13.5) / 6)) * 6 < .8) & (z > 11) & (z < 33); return mix(c, hexc('#20282c'), w)
    z0 = 6.0; lathe(b, (0, 0, z0), [(0, 0), (4.8, 0), (4.8, 1.4), (4.45, 1.42), (4.0, 4), (3.65, 9), (3.35, 16), (3.12, 23), (3.0, 26.4), (3.1, 26.5), (3.35, 27.2), (3.9, 28.3), (4.35, 28.8), (4.35, 29.35), (0, 29.35)], granite, n=48); G2 = coat('#9f9187')
    for i in range(20): a = 2 * PI * i / 20; bx(b, (3.65 * math.cos(a), 3.65 * math.sin(a), z0 + 27.9), (.8, .42, 1.3), G2, turn=(0, 0, a))
    white = coat('#e4e1d6', None, 0, 1); black = coat('#23272a', None, 0, 1); lathe(b, (0, 0, z0 + 29.35), [(0, 0), (2.35, 0), (2.35, 1.9), (2.5, 1.95), (2.5, 2.1), (0, 2.1)], white, n=32)
    for r, z in ((4.2, 29.35), (2.42, 31.45)):
        a = np.linspace(0, 2 * PI, 25); P = np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z0 + z], -1)
        if r > 3: [poles(b, P + [0, 0, q], .035, black, 4) for q in (.55, 1.1)]; [bar(b, q, q + [0, 0, 1.1], .03, black, n=4, caps=False) for q in P[:-1]]
    def pane(p, u, v): a = np.arctan2(p[..., 1], p[..., 0]) * 12 / PI; k = a + (p[..., 2] - 37) * 1.3; j = a - (p[..., 2] - 37) * 1.3; m = (np.abs(k / 2 - np.round(k / 2)) < .05) | (np.abs(j / 2 - np.round(j / 2)) < .05); return mix(np.broadcast_to(hexc('#93a9b0'), p.shape) * (.75 + .4 * noise(p, .8))[..., None], hexc('#23272a'), m)
    lathe(b, (0, 0, z0 + 31.45), [(2.0, 0), (2.0, 2.7)], pane, n=32); lathe(b, (0, 0, z0 + 34.1), [(2.3, 0), (2.3, .15), (1.9, .6), (1.1, 1.15), (.35, 1.4), (.3, 1.65), (.42, 1.8), (.3, 2.05), (0, 2.1)], black, n=32); bar(b, (0, 0, z0 + 36), (0, 0, z0 + 37.6), .04, black, n=5); lathe(b, (0, 0, z0 + 31.5), [(.4, 0), (.95, .5), (1.05, 1.3), (.95, 2.1), (.4, 2.6)], lambda p, u, v: hexc('#e3dcb4') * (.75 + .3 * np.abs(np.sin(p[..., 2] * 14)))[..., None], n=20, glow=lambda p, u, v: np.broadcast_to(np.array([.7, .62, .38]), p.shape))
    slate = lines(coat('#4a5056', None, 0, 1, .3), .35, 2, wide=.05); house = glazed(white, (z0 + 1.3, z0 + 2.6), 2.7, .95, '13', edge='#8a8377', c=(0, -11)); bx(b, (0, -11, z0 + 1.7), (6.4, 12, 3.6), house)
    for sg in (1, -1): grid(b, np.array([[(sg * 3.55, -17.3, z0 + 3.4), (sg * 3.55, -4.7, z0 + 3.4)], [(0, -17.3, z0 + 5.5), (0, -4.7, z0 + 5.5)]]), slate)
    for y in (-17, -5): grid(b, np.array([[(-3.2, y, z0 + 3.4), (3.2, y, z0 + 3.4)], [(-.02, y, z0 + 5.35), (.02, y, z0 + 5.35)]]), white)
    [bx(b, (0, y, z0 + 6), (.9, 1.8, 1.8), G2) for y in (-15.6, -6.6)]; bx(b, (4.72, 0, z0 + 2), (.3, 1.5, 2.6), coat('#4a2f22')); [bx(b, (6 + .4 * i, 0, z0 + .55 - .22 * i), (.45, 2, .3), G2) for i in range(4)]
    rocky(b, 17.5, [(1.35, -6), (1.25, -2.5), (1.15, .4), (1.02, 2.6), (.92, 4.6), (.8, 5.8), (.5, 6.05), (0, 6.05)], stone('#4a463f', '#655f55', low=1.8), seed=4, rough=.13, n=72, nv=30, stretch=(.8, 1.2), c=(0, -4.5, 0)); return made(b, 'lighthouse', large=True, rough=.82)


@life('wooden-jetty')
def _():
    # A wooden jetty 16 m long: a planked deck on pairs of round piles, cross braces, a ladder, mooring posts and tyres as fenders.
    b = Body(); D = 5.2; n = 6; ys = np.linspace(-7.3, 7.3, n)
    def pile(p, u, v): z = p[..., 2] - D; w = wood('#77664f', grain=2, plank=.5, across=0, seam=.0)(p, u, v); c = mix(w, hexc('#8d877b'), sstep(.4, .7, fbm(p * np.array([4, 4, .6]), 1.5, 4)) * .6); c = mix(c, hexc('#3d4526') * (.7 + .7 * fbm(p, 5, 7))[..., None], 1 - sstep(-2.1, -1.4, z + .5 * fbm(p, 2, 3))); return mix(c, hexc('#c9c4b2'), (1 - sstep(.12, .2, cells(p, 11, 3))) * (z < -1.7) * (z > -3.4) * .8)
    beam = wood('#7b6a52', grain=1, plank=.28, across=2, seam=.2); cross = wood('#76654e', grain=0, plank=.3, across=2, seam=.2); rr = np.random.default_rng(3); rusty = coat('#5d3f2c', '#7a4a2c', .4, .2)
    for i, y in enumerate(ys):
        for sg in (1, -1): x = sg * .95; top = D + (.85 if i in (0, 3, 5) else -.12); lathe(b, (x + rr.normal(0, .02), y, 0), [(0, 0), (.15, 0), (.15, 1.5), (.145, 3), (.14, top - .06), (.1, top), (0, top)], pile, n=14, bump=lambda p, u, v: fbm(p * np.array([5, 5, .5]), 3, 4) * 1.5)
        box(b, (0, y, D - .28), (2.5, .2, .26), cross, bevel=.1)
        for s in ((1, -1) if i % 2 == 0 else ()): bar(b, (-.95 * s, y + .12 * s, D - .6), (.95 * s, y + .12 * s, D - 2.7), .065, pile, n=6)
        if i < n - 1:
            for sg in (1, -1): bar(b, (sg * 1.1, y, D - .7 if i % 2 else D - 2.6), (sg * 1.1, ys[i + 1], D - 2.6 if i % 2 else D - .7), .06, pile, n=6)
    for x in (-.85, 0, .85): bx(b, (x, 0, D - .06 - .02), (.14, 15.7, .2), beam)
    k = int(16 / .2)
    for i in range(k): y = -7.95 + i * .2 + .0; q = rnd(i, 3); tone = '#%02x%02x%02x' % tuple(int(v * (.8 + .4 * q)) for v in (142, 128, 106)); bx(b, (rr.normal(0, .025), y, D + .055 + rr.normal(0, .004)), (2.3 + rr.normal(0, .03), .175, .05), wood(tone, grain=0, plank=1, across=1, seam=0), turn=(0, rr.normal(0, .004), rr.normal(0, .006)))
    for sg in (1, -1): bx(b, (sg * 1.1, 0, D + .15), (.12, 15.8, .12), beam)
    for x in (-.25, .25): bar(b, (x + .4, 8.1, .9), (x + .4, 8.1, D + .9), .035, rusty, n=8)
    for i in range(16): bar(b, (.15, 8.1, 1.1 + i * .3), (.65, 8.1, 1.1 + i * .3), .02, rusty, n=6)
    for y in (-3, 1.4, 5.8): ring(b, (1.27, y, D - .55), .25, .1, coat('#202224', '#3d4040', .3, .2), (0, PI / 2, 0), n=20, m=8); bar(b, (1.2, y, D - .3), (1.12, y, D + .15), .012, coat(ROPE), n=5)
    ring(b, (-.95, ys[3], D + .5), .17, .025, coat(ROPE), n=20, m=6); ring(b, (-.95, ys[3], D + .55), .172, .025, coat(ROPE), n=20, m=6); [ring(b, (-.4, 6.2, D + .11 + .045 * i), .24 - .02 * (i % 2), .024, coat(ROPE), n=24, m=6) for i in range(3)]
    return made(b, 'wooden-jetty', large=True, rough=.9)


def lattice(b, legs, z, r, paint, x=True, n=6):
    """Braces between four sloping legs. legs(z) gives their four corners at a height. z: the heights of its rings."""
    for a, e in zip(z, z[1:]):
        A, B = legs(a), legs(e)
        for i in range(4):
            j = (i + 1) % 4; bar(b, B[i], B[j], r, paint, n=n, caps=False)
            if x: bar(b, A[i], B[j], r * .8, paint, n=n, caps=False); bar(b, A[j], B[i], r * .8, paint, n=n, caps=False)
            else: m = (B[i] + B[j]) / 2; bar(b, A[i], m, r * .85, paint, n=n, caps=False); bar(b, A[j], m, r * .85, paint, n=n, caps=False)


@life('oil-platform', 'z')
def _():
    # A fixed oil platform: a steel jacket with eight legs, three decks, a drilling tower, two cranes, cabins with a helicopter deck, and a flare boom.
    b = Body(); yel = coat('#c69a35', '#7e4a2a', .3, 3); steel = coat('#8c9190', '#7a4a2e', .35, 3); white = coat('#dedcd2', '#a87a56', .2, 3); red = coat('#a8452f', '#7a4a2e', .2, 3); grey = coat('#6b7375', '#6d4a34', .3, 3); fouled = lambda p, u, v: mix(mix(coat('#8a7b4a', '#7a4a2e', .5, 3)(p, u, v), hexc('#c9a03a'), (p[..., 2] > 2.5) * .8), hexc('#4f4a3c') * (.6 + .9 * fbm(p, .8, 3))[..., None], 1 - sstep(.5, 2.2, p[..., 2] + 2 * (fbm(p, .5, 8) - .5)))
    leg = lambda x, y: (lambda z: np.array([x * (1 + (14 - z) * .006), y * (1 + (14 - z) * .009), z])); X = (-19, -6.5, 6.5, 19); Y = (-11, 11)
    for x in X:
        for y in Y: f = leg(x, y); bar(b, f(-24), f(15), .85, fouled, r2=.7, n=12)
    zs = (-22, -9, 3.6, 13.6)
    for a, e in zip(zs, zs[1:]):
        for y in Y:
            for i in range(3): A, B, C, D = leg(X[i], y)(a), leg(X[i + 1], y)(a), leg(X[i], y)(e), leg(X[i + 1], y)(e); bar(b, A, D, .36, fouled, n=7, caps=False); bar(b, B, C, .36, fouled, n=7, caps=False) if i != 1 else None; bar(b, C, D, .38, fouled, n=7, caps=False)
        for x in X: A, B, C, D = leg(x, -11)(a), leg(x, 11)(a), leg(x, -11)(e), leg(x, 11)(e); bar(b, C, D, .38, fouled, n=7, caps=False); bar(b, A, (C + D) / 2, .34, fouled, n=7, caps=False); bar(b, B, (C + D) / 2, .34, fouled, n=7, caps=False)
    for i in range(10): x = -5 + (i % 5) * 2.4; y = -3 + (i // 5) * 5; bar(b, (x, y, -24), (x, y, 15), .33, fouled, n=8, caps=False)
    slats = lines(steel, 1.5, 0, '#333333', .12, .5)
    for z, w, d in ((15, 46, 29), (21, 46, 29), (27, 48, 31)): bx(b, (0, 0, z), (w, d, .8), lambda p, u, v, k=yel, g=slats: np.where((v > .8)[..., None], g(p, u, v), k(p, u, v))); e, f = w / 2 - .2, d / 2 - .2; railing(b, [(-e, -f, z + .4), (e, -f, z + .4), (e, f, z + .4), (-e, f, z + .4), (-e, -f, z + .4)], yel, 1.2, 4, .06, 2)
    for x in (-21, -7, 7, 21):
        for y in (-13, 13): bar(b, (x, y, 15), (x, y, 27), .35, yel, n=6, caps=False)
    for i, x in enumerate((-21, -7, 7)):
        for y in (-13, 13): bar(b, (x, y, 15.4), (x + 14, y, 20.6), .2, yel, n=5, caps=False); bar(b, (x + 14, y, 21.4), (x, y, 26.6), .2, yel, n=5, caps=False)
    r = np.random.default_rng(5); pal = [grey, steel, white, red, coat('#5c7a86', None, 0, 3), coat('#7b8a63', None, 0, 3)]
    for z in (15.4, 21.4):  # machinery between the decks
        for i in range(34):
            x, y = r.uniform(-20, 20), r.choice([-1, 1]) * r.uniform(2, 12); c = pal[r.integers(6)]
            if r.random() < .45: s = r.uniform((2, 2, 1.6), (6, 4.5, 4.6)); bx(b, (x, y, z + s[2] / 2), s, c)
            elif r.random() < .5: cyl(b, (x, y, z), r.uniform(.7, 1.3), r.uniform(2.5, 4.6), c, n=12)
            else: q = r.uniform(.7, 1.2); cyl(b, (x - 2.5, y, z + q + .3), q, r.uniform(4, 7), c, turn=(0, PI / 2, 0), n=12)
        for y in (-13.6, -12.8, 13.4): bar(b, (-21, y, z + 4.6), (21, y, z + 4.6), .22, pal[r.integers(6)], n=6)
    # Drilling tower
    T = lambda z: np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]) @ np.eye(2) * np.interp(z, [30, 67], [5, 1.3]) + [2, 0]; legs = lambda z: np.column_stack([T(z), np.full(4, z)]); [bar(b, legs(30)[i], legs(67)[i], .3, red, r2=.2, n=5) for i in range(4)]; b.keep(4); lattice(b, legs, list(np.linspace(30, 67, 10)), .13, red, n=4); bx(b, (2, 0, 28.8), (13, 12, 2.8), grey); bx(b, (2, 0, 31.6), (11.5, 11, 4), lines(coat('#c9c7bb', '#8a6a50', .3, 3), 1.2, 0, '#555555', .1, .5), taper=(.95, .95)); bx(b, (2, 0, 67.4), (3.6, 3.6, .9), grey); bar(b, (2, 0, 38), (2, 0, 66), .12, coat(BLACK), n=5); bx(b, (2, 0, 47), (1.1, 1.1, 2.2), yel); [bar(b, (3.6 + .28 * i, 3.2, 33.6), (2.6 + .2 * i, 2.4, 54), .1, steel, n=4, caps=False) for i in range(6)]
    # Cabins and the helicopter deck
    bx(b, (-17.6, 0, 32.6), (11, 24, 10.4), glazed(white, (29.4, 30.5), 2.4, .8, '0123', edge='#7d7a70')); [bx(b, (-17.6, 0, 29.3 + 3.4 * i), (11.06, 24.06, 3.3), glazed(white, (29.0 + 3.4 * i, 30.1 + 3.4 * i), 2.4, .8, '0123', edge='#7d7a70')) for i in range(3)]
    for z in (31.0, 34.4): bx(b, (-17.6, 0, z), (11.9, 24.8, .2), grey)
    a = np.linspace(0, 2 * PI, 9)[:-1] + PI / 8; hx = np.array([-22.5, 2]); slab(b, np.stack([hx[0] + 11.5 * np.cos(a), hx[1] + 11.5 * np.sin(a)], -1), 40.6, lambda p, u, v: mix(coat('#3f6152', None, 0, 3)(p, u, v), hexc('#e6e2d4'), (np.abs(np.hypot(p[..., 0] - hx[0], p[..., 1] - hx[1]) - 6.2) < .3) | ((np.abs(np.abs(p[..., 0] - hx[0]) - 1.5) < .3) & (np.abs(p[..., 1] - hx[1]) < 2.4)) | ((np.abs(p[..., 0] - hx[0]) < 1.5) & (np.abs(p[..., 1] - hx[1]) < .3))), .5)
    q = np.stack([hx[0] + 12.8 * np.cos(np.append(a, a[0])), hx[1] + 12.8 * np.sin(np.append(a, a[0])), np.full(9, 40.3)], -1); poles(b, q, .1, yel, 4); [bar(b, (hx[0] + 11.4 * math.cos(k), hx[1] + 11.4 * math.sin(k), 40.4), s, .09, yel, n=4, caps=False) for k, s in zip(a, q)]; [bar(b, (x, y, 37.6), (x + dx, y, 40.4), .25, white, n=6) for x, dx in ((-22.8, -5), (-20, 0), (-14, 0)) for y in (-6, 9)]
    # Cranes and the flare
    for x, y, t, up in ((14, -12.5, 2.4, .75), (15.5, 12.5, 1.0, .5)):
        c = np.array([x, y, 27.4]); cyl(b, c, 1.1, 7.5, yel, n=14); bx(b, c + [0, 0, 8.7], (3.2, 3.6, 2.6), yel, turn=(0, 0, -t)); d = np.array([math.sin(t), math.cos(t), 0]); s = np.array([d[1], -d[0], 0]); a0 = c + [0, 0, 8.4] + d * 1.6; e0 = a0 + d * 24 * math.cos(up) + [0, 0, 24 * math.sin(up)]; n = np.cross(s, e0 - a0); n /= np.linalg.norm(n); C = [a0 + s * .7 + n * .6, a0 - s * .7 + n * .6, a0 - s * .7 - n * .6, a0 + s * .7 - n * .6]; [bar(b, q, e0, .13, yel, n=5, caps=False) for q in C]; b.keep(4)
        for i in range(9): f0, f1 = i / 10, (i + 1) / 10; [bar(b, C[j] + (e0 - C[j]) * f0, C[(j + 1) % 4] + (e0 - C[(j + 1) % 4]) * f1, .07, yel, n=4, caps=False) for j in (0, 1, 2, 3)]
        h = c + [0, 0, 14] - d * 1.2; bar(b, c + [0, 0, 10], h, .2, yel, n=5); bar(b, h, e0, .05, coat(BLACK), n=4, caps=False); b.keep(); bar(b, e0, e0 - [0, 0, 12], .05, coat(BLACK), n=4, caps=False); b.keep(); bx(b, e0 - [0, 0, 12.4], (.6, .6, 1.1), red)
    f0, f1 = np.array([23, 4, 26]), np.array([46, 4, 45]); d = (f1 - f0) / np.linalg.norm(f1 - f0); C = [f0 + [0, 1.5, 1.2], f0 + [0, -1.5, 1.2], f0 + [0, 0, -1.6]]; [bar(b, q, f1 + (q - f0) * .3, .16, red, n=5, caps=False) for q in C]
    for i in range(11):
        for j in range(3): g = lambda j, t: C[j] + (f1 + (C[j] - f0) * .3 - C[j]) * t; bar(b, g(j, i / 11), g((j + 1) % 3, (i + 1) / 11), .08, red, n=4, caps=False); bar(b, g(j, i / 11), g((j + 1) % 3, i / 11), .08, red, n=4, caps=False)
    bar(b, f0, f1 + d * 1.5, .22, steel, n=6); cyl(b, f1 + d * 1.2, .5, 2.0, grey, n=10); [raft(b, (x, -14.6, 22.2), r=.5, l=2, axis='x') for x in (-16, -12, 10)]; [blob(b, [(-24.3, y - 3.6, 24), (-24.3, y - 2, 23.7), (-24.3, y + 2, 23.7), (-24.3, y + 3.6, 24)], [(0, .3), (.2, 1.3), (.8, 1.3), (1, .3)], [(0, .5), (.2, 1.3), (.8, 1.3), (1, .5)], coat('#d4642a', None, 0, 2), nu=12, nv=12, power=2.6) for y in (-6, 6)]
    [bar(b, (24.3, y, 1.8), (24.3, y, 15), .3, fouled, n=6) for y in (-5, 0)]; bx(b, (22.6, -2.5, 3.2), (4.5, 8, .3), slats); [bar(b, (20.6 + .5 * i, 5.0, 3.4 + i * 1.6), (21.1 + .5 * i, 5, 5 + i * 1.6), .14, yel, n=4) for i in range(7)]; return made(b, 'oil-platform', large=True, rough=.62)


@life('offshore-wind-turbine', 'z')
def _():
    # An offshore wind turbine: a steel pile, a yellow piece with a platform and a ladder, a white tower with its hub 80 m above the sea, and a rotor 90 m across.
    b = Body(); white = coat('#e6e8e6', None, 0, 6, .06); grey = coat('#c9cdcc', None, 0, 3, .08); yel0 = coat('#d8a21f', '#9a6a28', .12, 2)
    yel = lambda p, u, v: mix(yel0(p, u, v), hexc('#3f4a2c') * (.6 + .9 * fbm(p, .8, 5))[..., None], 1 - sstep(.4, 2.6, p[..., 2] + 2 * (fbm(p, .6, 3) - .5)))
    bar(b, (0, 0, -10), (0, 0, 2), 2.25, yel, n=28); lathe(b, (0, 0, 1.5), [(2.25, 0), (2.4, .1), (2.4, 13), (2.6, 13.05), (2.6, 13.5), (0, 13.5)], yel, n=28); slab(b, [(5 * math.cos(a), 5 * math.sin(a)) for a in np.linspace(0, 2 * PI, 17)[:-1]], 15.1, coat('#7d8385'), .25); a = np.linspace(0, 2 * PI, 17); railing(b, np.stack([4.9 * np.cos(a), 4.9 * np.sin(a), 0 * a + 15.2], -1), yel0, 1.2, 3, .05, 2)
    for k in range(6): q = k * PI / 3; bar(b, (2.3 * math.cos(q), 2.3 * math.sin(q), 12.2), (4.6 * math.cos(q), 4.6 * math.sin(q), 15), .14, yel0, n=6)
    for x in (-.75, .75): bar(b, (x, 3.5, -2), (x, 3.5, 15.2), .16, yel, n=8); [bar(b, (x, 2.2, z), (x, 3.5, z), .1, yel, n=5) for z in (0, 4.5, 9, 13)]
    for i in range(34): bar(b, (-.3, 3.1, -1.5 + i * .5), (.3, 3.1, -1.5 + i * .5), .035, yel, n=4)
    [bar(b, (x, 3.1, -1.6), (x, 3.1, 16.2), .04, yel, n=5) for x in (-.3, .3)]; [bar(b, (2.3 * math.cos(q), 2.3 * math.sin(q), -9.5), (2.55 * math.cos(q), 2.55 * math.sin(q), 14.8), .17, yel, n=6) for q in (PI * 1.2, PI * 1.45, PI * 1.7)]
    lathe(b, (0, 0, 15.2), [(2.15, 0), (2.15, .2), (2.05, 20), (1.75, 42), (1.35, 62.3), (0, 62.3)], lines(white, 20.7, 2, '#9ba09f', .12, .6), n=30); bx(b, (0, 2.12, 16.7), (1.0, .12, 2.3), coat('#8b9291')); Z = 79.6
    blob(b, [(0, -6.8, Z + .2), (0, -6.2, Z + .1), (0, 0, Z), (0, 2.6, Z)], [(0, 1.2), (.12, 1.7), (.8, 1.75), (1, 1.4)], [(0, 1.3), (.12, 1.85), (.8, 1.9), (1, 1.45)], white, nu=22, nv=24, power=5); bx(b, (0, -5.2, Z + 2.2), (2.6, 2.2, .6), grey); bar(b, (.8, -6, Z + 2), (.8, -6, Z + 4), .05, grey, n=5); lathe(b, (0, 2.6, Z), [(1.45, 0), (1.7, .5), (1.72, 1.8), (1.35, 3.0), (.7, 3.75), (0, 3.95)], white, turn=(-PI / 2, 0, 0), n=24); hub = np.array([0, 4.0, Z])
    t = np.linspace(0, 1, 34); r = 1.2 + 43.8 * t; ch = curve([(0, 1.0), (.05, 1.0), (.2, 1.75), (.35, 1.45), (.7, .8), (.95, .4), (1, .08)], t); th = curve([(0, 1.0), (.05, .95), (.2, .42), (.5, .2), (1, .04)], t); tw = curve([(0, .42), (.2, .3), (.5, .1), (1, .0)], t); k = np.linspace(0, 2 * PI, 17)
    for i in range(3):
        a = 2 * PI * i / 3 + .28; e = np.stack([(np.cos(k)[:, None] * ch * np.cos(tw) + np.sin(k)[:, None] * th * np.sin(tw)) + ch * .35 * sstep(.05, .2, t), np.cos(k)[:, None] * ch * np.sin(tw) * -1 + np.sin(k)[:, None] * th * np.cos(tw) + 1.4 * t**2, np.broadcast_to(r, (17, 34))], -1); grid(b, e @ turned(0, a, 0).T + hub, white)
    return made(b, 'offshore-wind-turbine', large=True, rough=.4)


@life('tidal-turbine', 'z')
def _():
    # A tidal turbine that stands on the seabed: a heavy steel frame with three feet, a short tower, and a round nacelle with an 18 m rotor.
    b = Body(); foul = lambda base: (lambda p, u, v: mix(mix(base(p, u, v), hexc('#6c6a4c'), sstep(.42, .62, fbm(p, .5, 4)) * .55), hexc('#b9b19c'), (1 - sstep(.12, .24, cells(p, 1.4, 6))) * .6 * sstep(.45, .6, fbm(p, .3, 9)))); yel = foul(coat('#cf9c22', '#8f5b2a', .2, 1.5)); steel = foul(coat('#5c666b', '#7a4a2e', .3, 2)); blk = foul(coat('#33393d', None, 0, 2)); Z = 13.6
    for i in range(3):
        a = 2 * PI * i / 3 + PI / 2; d = np.array([math.cos(a), math.sin(a), 0]); f = d * 9.5; bar(b, f + [0, 0, 1.4], d * 1.2 + [0, 0, 2.2], .75, steel, n=14); bar(b, f * .8 + [0, 0, 1.7], d * 1.1 + [0, 0, 7.4], .45, steel, n=12); g = np.array([math.cos(a + 2 * PI / 3), math.sin(a + 2 * PI / 3), 0]) * 9.5; bar(b, f + [0, 0, 1.3], g + [0, 0, 1.3], .5, steel, n=12); cyl(b, f, 1.75, 2.7, steel, r2=1.6, n=20); cyl(b, f + [0, 0, 2.7], 1.2, .8, yel, n=18); cyl(b, f + [0, 0, -.5], .35, .6, steel, n=8)
    lathe(b, (0, 0, .9), [(0, 0), (1.55, 0), (1.55, 5), (1.3, 6.5), (1.15, 10.3), (1.5, 10.4), (1.5, 11.0), (0, 11)], yel, n=26)
    lathe(b, (0, -5.6, Z), [(0, 0), (.7, .1), (1.15, .6), (1.4, 1.6), (1.42, 4), (1.42, 8.4), (1.3, 9.0), (1.3, 9.2)], yel, turn=(-PI / 2, 0, 0), n=28); [ring(b, (0, y, Z), 1.43, .07, blk, (PI / 2, 0, 0), n=30, m=6) for y in (-3.6, -.2, 2.6)]; box(b, (0, -.6, Z - 1.4), (1.7, 3.2, 1.1), yel, bevel=.2); bx(b, (0, -3.0, Z + 1.55), (.5, 2.4, .5), blk)
    lathe(b, (0, 3.6, Z), [(1.3, 0), (1.45, .15), (1.45, 1.5), (1.15, 2.3), (.6, 2.9), (0, 3.1)], blk, turn=(-PI / 2, 0, 0), n=26); hub = np.array([0, 4.45, Z]); t = np.linspace(0, 1, 30); r = 1.0 + 8.0 * t; ch = curve([(0, .42), (.08, .42), (.24, .78), (.5, .62), (.85, .4), (1, .12)], t); th = curve([(0, .42), (.08, .4), (.24, .24), (1, .05)], t); tw = curve([(0, .6), (.3, .38), (1, .1)], t); k = np.linspace(0, 2 * PI, 17); blade = foul(coat('#d7d6cc', None, 0, 2))
    for i in range(3): a = 2 * PI * i / 3 + .5; e = np.stack([np.cos(k)[:, None] * ch * np.cos(tw) + np.sin(k)[:, None] * th * np.sin(tw), -np.cos(k)[:, None] * ch * np.sin(tw) + np.sin(k)[:, None] * th * np.cos(tw), np.broadcast_to(r, (17, 30))], -1); e = np.concatenate([e, e.mean(0, keepdims=True).repeat(17, 0)[:, -1:]], 1); grid(b, e @ turned(0, a, 0).T + hub, blade)
    pipe(b, [(1.2, -1.2, 10.8), (1.7, -1.2, 7), (1.65, -.9, 3), (2.6, -2.6, 1.2), (4, -6, .3), (5, -11, .12)], .12, blk, nu=7, nv=30); return made(b, 'tidal-turbine', large=True, rough=.75)


@life('polar-research-hut')
def _():
    # A wooden research hut of the 1940s on a small rocky island with snow: tarred black boards, red window frames and doors, a stove pipe, stores and an aerial.
    b = Body(); B = hexc('#2b2a29')
    def boards(p, u, v): k = p[..., 2] / .17; row = np.floor(k); return B * (.8 + .5 * rnd(row, 4) + .7 * (fbm(p * np.array([.8, .8, 12]), 1.6, 3) - .4))[..., None] * (1 - .5 * (np.abs(k - np.round(k)) < .09))[..., None]
    z0 = 3.0; red = coat('#a8301f', '#7c2a1e', .3, .5); roof = lines(coat('#3b3d3f', '#5b5d5d', .3, .8), 1.0, 1, '#111111', .05, .7)
    def hut(c, w, l, h, peak, turn=0.):
        n0 = len(b.hard.parts); bx(b, (0, 0, h / 2), (w, l, h), boards); e = w / 2 + .3; g = l / 2 + .3; lift = .3 * (peak / (w / 2)); [grid(b, np.array([[(s * e, -g, h - lift), (s * e, g, h - lift)], [(0, -g, h + peak), (0, g, h + peak)]]), roof) for s in (1, -1)]; [grid(b, np.array([[(s * e, -g, h - lift - .1), (s * e, g, h - lift - .1)], [(0, -g, h + peak - .1), (0, g, h + peak - .1)]]), coat('#5a4b3b')) for s in (1, -1)]; [grid(b, np.array([[(-w / 2, y, h - .02), (w / 2, y, h - .02)], [(-.01, y, h + peak), (.01, y, h + peak)]]), boards) for y in (-l / 2, l / 2)]; [bar(b, (s * e, y, h - lift), (0, y, h + peak), .07, red, n=4) for s in (1, -1) for y in (-g, g)]; return n0
    def window(c, side, w=1.0, h=.95):  # side: the axis that it faces
        c = np.array(c, float); s = (.1, w + .24, h + .24) if side == 0 else (w + .24, .1, h + .24); q = (.14, w, h) if side == 0 else (w, .14, h); o = 1 - side; f = lambda p, u, v: np.where(((np.abs(p[..., o] - f.c[o]) < .035) | (np.abs(p[..., 2] - f.c[2]) < .03))[..., None], hexc('#d8d2c6'), hexc('#4a5a62') * (.8 + .5 * noise(p, 1.5))[..., None]); f.c = c; bx(b, c, s, red); bx(b, c, q, f)
    def place(n0, c, turn):
        R = turned(0, 0, turn); c = np.array(c, float)
        for q in b.hard.parts[n0:]:
            q['P'] = q['P'] @ R.T + c; q['paint'] = lambda p, u, v, f=q['paint']: f((p - c) @ R, u, v)
    n0 = hut(0, 5.6, 14, 2.7, 1.35)
    for y in (-5.2, -2.8, -.4, 2.6, 5.2): window((2.8, y, 1.6), 0)
    for y in (-5, -2, 2, 5): window((-2.8, y, 1.6), 0)
    window((-1.3, 7, 1.6), 1); window((1.3, 7, 1.6), 1); bx(b, (0, -7.05, 1.1), (1.0, .14, 2.1), red); bx(b, (0, -7.5, .1), (1.6, 1.0, .25), wood('#7a6a55', grain=0, plank=.2, across=1)); [bx(b, (x, y, -.4), (.3, .3, .9), wood('#6a5a48')) for x in (-2.5, 0, 2.5) for y in (-6.5, -2, 2, 6.5)]
    for y in (-3.2, 3.6): bar(b, (.7, y, 3.4), (.7, y, 5.1), .1, coat('#6a6d6e', '#6d4a34', .4, .4), n=10); lathe(b, (.7, y, 5.0), [(.22, 0), (.2, .1), (0, .3)], coat('#6a6d6e'), n=12)
    place(n0, (0, 1.5, z0 + .4), .12)
    n0 = hut(0, 3.4, 4.6, 2.1, .95); window((1.7, .6, 1.25), 0, .7, .7); bx(b, (0, 2.33, 1.0), (1.5, .1, 1.9), red); place(n0, (-6.6, -6.2, z0 + .05), -.5)
    for x, y in ((7.2, -4.2),): bar(b, (x, y, z0 - .4), (x, y, z0 + 8), .09, wood('#8a7458', grain=2, plank=1), r2=.05, n=8); [bar(b, (x, y, z0 + 7.4), (x + math.cos(a) * 3.2, y + math.sin(a) * 3.2, z0 - .5), .02, coat('#3a3a3a'), n=4, caps=False) for a in (.6, 2.7, 4.8)]; bar(b, (x, y, z0 + 7.8), (.8, 5, z0 + 5.3), .018, coat('#3a3a3a'), n=4, caps=False)
    crate = wood('#a58558', grain=1, plank=.2, across=2); [box(b, (4.4 + dx, y, z0 + .35 + dz), (.8, 1.1, .6), crate, turn=(0, 0, t)) for dx, y, dz, t in ((0, 4, 0, .1), (.1, 5.3, 0, -.1), (.05, 4.5, .62, .3))]; [cyl(b, (4.6 + .7 * (i % 2), -1.4 - .7 * (i // 2), z0), .29, .88, coat(q, '#7a4a2e', .35, .3), n=16) for i, q in enumerate(('#8a3b28', '#3d5b73', '#8a3b28', '#6a6d55'))]
    # A sledge
    for x in (-.28, .28): pipe(b, [(-4.6 + x, -1.2, z0 + .1), (-4.6 + x, 1.2, z0 + .1), (-4.6 + x, 1.75, z0 + .4)], .035, wood('#9a7a4e', plank=1), nu=6, nv=14); [bar(b, (-4.6 + x, y, z0 + .1), (-4.6 + x, y, z0 + .35), .03, wood('#9a7a4e', plank=1), n=5) for y in (-1, 0, 1)]
    [bx(b, (-4.6, -1.1 + i * .3, z0 + .37), (.7, .1, .03), wood('#9a7a4e', plank=1)) for i in range(8)]
    rocky(b, 11.8, [(1.42, -3.5), (1.36, -1.5), (1.24, .2), (1.12, 1.1), (1.0, 2.1), (.86, 2.9), (.5, 3.02), (0, 3.02)], stone('#5a5652', '#8a837a', weed='#33352c', snow=1.5, low=.3), seed=7, rough=.2, n=84, nv=34, stretch=(.95, 1.1)); return made(b, 'polar-research-hut', large=True, rough=.85)


@life('tide-gauge', 'z')
def _():
    # A tide gauge: two timber piles with a painted staff in tenths of a metre, a stilling well, and a cabinet with a radar sensor, an aerial and a solar panel.
    b = Body(); H = 7.0; zero = 1.2
    def pile(p, u, v): z = p[..., 2]; c = wood('#5f5446', grain=2, plank=.6, across=0, seam=0)(p, u, v); c = mix(c, hexc('#8a8476'), sstep(3.8, 5.5, z) * .5); c = mix(c, hexc('#3f4626') * (.6 + .8 * fbm(p, 4, 7))[..., None], 1 - sstep(3.0, 3.8, z + .6 * fbm(p, 2, 3))); return mix(c, hexc('#cbc6b5'), (1 - sstep(.12, .2, cells(p, 13, 3))) * (z < 3.4) * (z > 1.2) * .85)
    for x in (-.42, .42): lathe(b, (x, 0, 0), [(0, 0), (.16, 0), (.155, 3), (.145, 6.0), (.1, 6.06), (0, 6.06)], pile, n=16, bump=lambda p, u, v: fbm(p * np.array([5, 5, .5]), 3, 4) * 1.5)
    for z in (1.5, 3.5, 5.4): box(b, (0, -.02, z), (1.25, .16, .2), pile, bevel=.15)
    def staff(p, u, v):
        z = p[..., 2] - zero; x = p[..., 0]; m = np.floor(z); d = np.floor((z - m) * 10); left = (np.floor(m) % 2 == 0); f = (z * 10) % 1; bar_ = (d % 2 == 0) & np.where(left, x < .0, x > .0); num = (np.abs(x - np.where(left, .075, -.075)) < .04) & (((z * 10) % 2) < .75) & (((z * 10) % 2) > .2); dig = (rnd(np.floor((x + .5) / .012), np.floor(z / .012), 2) > .45)
        c = np.broadcast_to(hexc('#ecebe2'), p.shape); c = np.where(bar_[..., None], hexc('#17191b'), c); c = np.where((bar_ & (d == 0))[..., None], hexc('#b3271e'), c); c = c * (.88 + .16 * fbm(p, 4, 2))[..., None]; g = sstep(.35, .6, fbm(p, 3, 9) + .4 * (1 - sstep(.6, 2.4, z))); return mix(c, hexc('#5b6136'), g * .6 * (z < 2.4))
    box(b, (0, .12, zero + 2.4), (.32, .04, 4.8), staff, bevel=.05); b.keep(); [box(b, (0, .085, z), (.34, .03, .07), coat('#8d9396')) for z in (1.5, 3.5, 5.4)]
    pvc = coat('#8f979a', '#6a6f5a', .3, .4); fw = lambda p, u, v: mix(pvc(p, u, v), hexc('#4a5230'), (1 - sstep(2.6, 3.6, p[..., 2] + .5 * fbm(p, 3, 3))) * .85); lathe(b, (.86, 0, .55), [(.02, 0), (.13, .2), (.13, 5.55), (0, 5.55)], fw, n=18); [ring(b, (.86, 0, z), .138, .018, coat('#5c6366'), n=20, m=6) for z in (1.5, 3.5, 5.4)]; [bar(b, (.42, -.02, z), (.8, -.02, z), .03, coat('#5c6366'), n=6) for z in (1.5, 3.5, 5.4)]
    steel = coat('#a6acae', None, 0, .4); bx(b, (.12, -.1, 6.1), (1.9, .9, .07), lines(steel, .1, 0, '#4a4f52', .03, .7)); railing(b, [(-.8, .32, 6.12), (-.8, -.52, 6.12), (1.05, -.52, 6.12), (1.05, .32, 6.12)], steel, .85, .7, .016, 2); box(b, (-.1, -.16, 6.52), (.62, .42, .72), coat('#d9dbd6', None, 0, .4), bevel=.08); bx(b, (-.1, -.14, 6.9), (.72, .52, .04), coat('#c3c6c2')); bx(b, (.13, .06, 6.5), (.03, .02, .1), coat('#3c4144'))
    bar(b, (.86, 0, 6.1), (.86, 0, 6.75), .045, steel, n=8); bar(b, (.86, 0, 6.62), (.86, .85, 6.62), .03, steel, n=8); lathe(b, (.86, .85, 6.32), [(0, 0), (.09, 0), (.05, .16), (.05, .3), (0, .3)], coat('#e1e2dd', None, 0, .2), n=16); bar(b, (-.7, -.42, 6.1), (-.7, -.42, 7.75), .025, steel, n=8); bx(b, (-.7, -.3, 7.35), (.6, .035, .5), lines(lines(coat('#16233c', None, 0, .2), .1, 0, '#93a0b0', .008, .8), .1, 2, '#93a0b0', .008, .6), turn=(-.75, 0, 0)); bar(b, (-.7, -.42, 7.75), (-.7, -.42, 8.35), .007, coat('#e5e5e0'), n=5)
    [bar(b, (x, -.24, .9), (x, -.24, 6.1), .02, steel, n=6) for x in (-.18, .18)]; [bar(b, (-.18, -.24, 1.1 + i * .3), (.18, -.24, 1.1 + i * .3), .013, steel, n=5) for i in range(17)]; return made(b, 'tide-gauge', rough=.75)


@life('stilt-house')
def _():
    # A wooden house on stilts beside an Amazon river: plank walls, a palm-thatch roof, an open porch with a rail, steps down to the water and a hammock.
    b = Body(); F = 4.6; post = wood('#6d5a45', grain=2, plank=.5, across=0, seam=.05, weed='#3f4028'); fl = wood('#8b7355', grain=0, plank=.16, across=1, seam=.55); W = hexc('#9a8263')
    def stilt(p, u, v): c = post(p, u, v); z = p[..., 2]; c = mix(c, hexc('#a7977c'), sstep(3.2, 3.6, z) * .35); return mix(c, hexc('#4a3f2c'), (1 - sstep(2.7, 3.5, z)) * .55)
    def walls(p, u, v): k = p[..., 2] / .19; row = np.floor(k); n = fbm(p * np.array([1.2, 1.2, 9]), 1.8, 3); c = W * (.62 + .4 * rnd(row, 7) + .5 * (n - .4))[..., None]; c = mix(c, hexc('#5f8f8a'), sstep(.42, .6, fbm(p, .9, 5) + .1) * .55); return c * (1 - .6 * (np.abs(k - np.round(k)) < .07))[..., None]
    for x in (-2.6, -.0, 2.6):
        for y in (-3.7, -1.3, 1.1, 3.6): bar(b, (x + .05 * math.sin(y * 3), y, 0), (x, y, F), .1, stilt, r2=.09, n=9)
    for x in (-2.6, 0, 2.6): box(b, (x, 0, F - .12), (.14, 7.9, .2), wood('#6d5a45', grain=1, plank=.4), bevel=.1)
    [bar(b, (x, y, F - 2.2), (x, y + 2.4, F - .3), .05, stilt, n=6) for x in (-2.6, 2.6) for y in (-3.7, 1.1)]; [bar(b, (-2.6, y, F - 2.0), (2.6, y, F - 1.9), .05, stilt, n=6) for y in (-3.7, 3.6)]
    box(b, (0, 0, F + .03), (6.1, 8.3, .09), fl, bevel=.1); b.keep(); w0, w1, h = -3.9, 1.3, 2.25; m = (w0 + w1) / 2
    for s, y in ((1, w0), (1, w1)): bx(b, (0, y, F + .08 + h / 2), (5.3, .07, h), walls)
    for x in (-2.65, 2.65): bx(b, (x, m, F + .08 + h / 2), (.07, w1 - w0, h), walls)
    dark = coat('#1a1512', None, 0); shut = wood('#4f7f86', grain=2, plank=.15, across=1, seam=.4); 
    for x in (-2.65, 2.65):
        s = np.sign(x)
        for y in (-2.7, -.1): bx(b, (x + s * .02, y, F + 1.45), (.08, .85, .85), dark); bx(b, (x + s * .09, y - .66, F + 1.45), (.04, .45, .9), shut); bx(b, (x + s * .09, y + .66, F + 1.45), (.04, .45, .9), shut)
    bx(b, (.9, w1 + .02, F + 1.05), (.9, .08, 1.9), dark); bx(b, (.42, w1 + .42, F + 1.05), (.04, .82, 1.85), shut); bx(b, (-1.2, w1 + .02, F + 1.45), (.9, .08, .8), dark); bx(b, (0, w0 - .02, F + 1.45), (.9, .08, .8), dark)
    for x in (-2.75, 0, 2.75): bar(b, (x, 3.95, F), (x, 3.95, F + 2.35), .06, post, n=8)
    pole = wood('#8a7050', grain=0, plank=.5, seam=0); [poles(b, [(s * 2.75, 1.4, F + q), (s * 2.75, 3.95, F + q)], .035, pole, 6) for s in (1, -1) for q in (.5, .95)]; [poles(b, [(-2.75, 3.95, F + q), (-.05, 3.95, F + q)], .035, pole, 6) for q in (.5, .95)]
    # Thatch: layers of palm leaf that overlap, with a ragged lower edge
    r = np.random.default_rng(4); T = hexc('#8d7a58'); thatch = lambda p, u, v: T * (.55 + .8 * fbm(p * np.array([1.5, 9, 1.5]), 1.6, 3))[..., None] * (.75 + .3 * fbm(p, .7, 8))[..., None]; straw = lambda p, u, v: fbm(p * np.array([1.5, 9, 1.5]), 2.2, 3) * 2; R0, E, top = 3.55, 4.75, F + 4.35; low = F + 2.05
    for s in (1, -1):
        for i in range(7):
            f0, f1 = i / 7, min(1., (i + 1.35) / 7); y = np.linspace(-E, E, 46); j = r.normal(0, .035, 46) + (r.random(46) < .25) * -.06; X0, Z0 = R0 * (1 - f0) * s, low + (top - low) * f0; X1, Z1 = R0 * (1 - f1) * s, low + (top - low) * f1; n = np.array([.62 * s, 0, .78]) ; a = np.stack([X0 + n[0] * .13 - s * j * .8, y, Z0 + n[2] * .13 + j], -1); c = np.stack([0 * y + X0, y, Z0 + 0 * y], -1) - n * .0; e = np.stack([0 * y + X1 + n[0] * .03, y, 0 * y + Z1 + n[2] * .03], -1); grid(b, np.stack([c, a, e]), thatch, straw)
        grid(b, np.array([[(R0 * s * .98, -E + .1, low), (R0 * s * .98, E - .1, low)], [(0, -E + .1, top - .06), (0, E - .1, top - .06)]]), coat('#5a4a35', '#3b2f22', .5, .4))
    blob(b, [(0, -E - .05, top + .06), (0, 0, top + .1), (0, E + .05, top + .06)], .3, .13, thatch, nu=12, nv=30, bump=straw); [grid(b, np.array([[(-2.62, y, F + 2.3), (2.62, y, F + 2.3)], [(-.02, y, top - .15), (.02, y, top - .15)]]), walls) for y in (w0, w1)]; [bar(b, (s * (R0 - .05), y, low + .02), (0, y, top - .1), .045, pole, n=5) for s in (1, -1) for y in (-4.6, 4.6)]
    # Steps to the water, a hammock, a water tank and washing
    for x in (1.0, 1.9): bar(b, (x, 6.2, 1.2), (x, 4.1, F + .05), .06, stilt, n=7)
    for i in range(10): f = (i + .5) / 10; bx(b, (1.45, 6.2 - 2.1 * f, 1.2 + (F - 1.15) * f), (1.0, .2, .04), fl)
    [bar(b, (x, 6.2, 0), (x, 6.2, 1.4), .06, stilt, n=7) for x in (1.0, 1.9)]
    y = np.linspace(0, 1, 14); sag = 1.55 - 3.2 * y * (1 - y); w = .04 + .42 * np.sin(y * PI)**.7; g = np.linspace(-1, 1, 7)[:, None]; stripe = lambda p, u, v: np.where(((u * 12).astype(int) % 3 == 0)[..., None], hexc('#b4452e'), np.where(((u * 12).astype(int) % 3 == 1)[..., None], hexc('#d9b45a'), hexc('#4d6f7e'))) * (.85 + .2 * fbm(p, 4, 2))[..., None]; grid(b, np.stack([np.broadcast_to(-2.6 + 2.5 * y, (7, 14)), 2.7 + g * w, F + .35 + sag * .95 + .25 * g * g * np.sin(y * PI)], -1), stripe)
    cyl(b, (2.1, 2.1, F + .08), .32, .8, coat('#3b6a92', None, 0, .3), n=18); return made(b, 'stilt-house', large=True, rough=.88)

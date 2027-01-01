"""Supporting Life for issue #346. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
import lib
from lib import Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, eye, moves
from species import between

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def sheet(b, xs, lead, trail, thick, z=((0, 0), (1, 0)), move=None, tag=None, nu=26, nv=90, side=1):
    """A solid wing, fluke or flat fin that runs out along x. xs: where it starts and ends. lead, trail: its front and back edge, thick:
    half its thickness and z: its height, all as tables of |x|."""
    x = np.linspace(xs[0], xs[1], nv); ax = np.abs(x); lo, hi, th, zz = (curve(list(q), ax) for q in (trail, lead, thick, z)); c, h = (lo + hi) / 2, np.maximum((hi - lo) / 2, .002); a = np.linspace(0, 2 * PI, nu, endpoint=False)
    P = np.stack([np.broadcast_to(x * side, (nu, nv)), c + np.cos(a)[:, None] * h, zz + np.sin(a)[:, None] * (1 + .3 * np.cos(a)[:, None]) * th], -1); C = np.stack([x * side, c, zz], -1); f = []
    v = np.concatenate([P.reshape(-1, 3), [C[0], C[-1]]])
    for i in range(nu): j = (i + 1) % nu; f += [(i * nv + k, i * nv + k + 1, j * nv + k + 1, j * nv + k) for k in range(nv - 1)]; f += [(nu * nv, i * nv, j * nv), (nu * nv + 1, j * nv + nv - 1, i * nv + nv - 1)]
    b.pieces.append(dict(v=v, f=f, C=C, t=np.linspace(0, 1, nv), w=h, h=np.maximum(th, .002), X=np.tile([0., 1, 0], (nv, 1)), Z=np.tile([0., 0, 1], (nv, 1)), move=move, tag=tag))


# --- fish -----------------------------------------------------------------------------------------------
def tiles(s, a, long, round_):
    """Overlapping scales: how far each point is inside its scale, and how far back on it. a runs from 0 (back) to 1 (belly)."""
    u = s * long; v = a * round_; row = np.floor(u); best = np.zeros(s.shape); back = best.copy()
    for r in (row, row - 1):
        y = u - r; x = (v + .5 * (r % 2)) % 1 - .5; d = np.hypot(y / 1.6, x / .62); on = d < 1; best = np.where(on, 1 - d, best); back = np.where(on, y / 1.6, back)
    return best, back


def spiky(height, n, cut=.3):
    """The height of a fin whose skin is cut in between its n spines."""
    a = np.linspace(0, 1, 2 * n + 1); h = curve(height, a); h[2::2] *= 1 - cut; h[0] *= 1 - cut; return list(zip(a, h))


def web(inner, outer, rays, rim=None, at=.93, dark=.35, marks=None, start=.1):
    """Paint for a fin: rays with thin skin between them. marks(p, a, b, colour) adds a pattern."""
    I, O = hexc(inner), hexc(outer)
    def f(p, a, b):
        r = np.abs(np.sin((a + .008 * np.sin(b * 9)) * rays * PI)); c = mix(np.broadcast_to(I, p.shape), O, sstep(start, .85, b + (fbm(p, 16, 3) - .5) * .3))
        if marks: c = marks(p, a, b, c)
        c = c * (1 - dark + dark * 1.25 * r**.5)[..., None] * (.88 + .24 * fbm(p, 60, 4))[..., None]; return mix(c, hexc(rim), sstep(at, at + .05, b)) if rim else c
    f.bump = lambda p, u, v: np.abs(np.sin(v * rays * PI))**.6 * .8 + fbm(p, 90, 3) * .2
    return f


class Fish:
    """A bony fish as one skin, with lips, a gill cover, brows and eyes that sit in the head. top and bottom are the lines of
    its back and belly, from the snout (0) to the root of the tail (1), and wide is half its width."""

    def __init__(self, name, top, bottom, wide, power=2.):
        self.name, self.b = name, Body(); self.H, self.C = between(top, bottom); self.W, self.power = wide, power; self.lines, self.gills, self.eyes, self.root, self.slits = None, None, [], None, []
        t = np.linspace(0, 1, 60); self.b.loft(list(zip(t * 0, .5 - t, curve(self.C, t))), wide, self.H, power=power, tag='body', nv=150, nu=60); m = self.b.hard; m._w, m._h, m._c = wide, self.H, self.C; self.m = m

    def get(self, tab, s): return float(curve(tab, np.array([s]))[0])

    def skin(self, s, z, out=0.):
        """A point of the right side of the skin, at a height z."""
        h, w, c = self.get(self.H, s), self.get(self.W, s), self.get(self.C, s); k = min(abs((z - c) / h), .999); return np.array([w * (1 - k**self.power)**(1 / self.power) + out, .5 - s, z])

    def mouth(self, line, r=.008, low=1.2, gape=0., front=.006, colour=None):
        """line: [(s, z), ...] from the front to the corner of the mouth. The lips are r thick."""
        self.lines = (line, colour, r)
        for sg, k in ((1, 1.), (-1, low)):
            side = [self.skin(s, z + sg * (r * k * .8 + gape * (1 - i / (len(line) - 1))), -r * .35) for i, (s, z) in enumerate(line)]
            P = [q * [1, 1, 1] for q in side[::-1]] + [np.array([0, .5 + front + (.0 if sg > 0 else front * (low - 1)), line[0][1] + sg * (r * k * .8 + gape)])] + [q * [-1, 1, 1] for q in side]
            n = len(line); t = lambda i: i / (2 * n); self.b.loft(P, [(0, r * .5), (t(1), r * .9), (.5, r * k), (1 - t(1), r * .9), (1, r * .5)], tag='lip', nv=70, nu=14)
        return self

    def cover(self, s, z, long=.06, tall=.07, lift=.007, bow=.055):
        """The gill cover: a plate that ends in a free edge at s."""
        self.gills = (s, bow)
        for sg in (1, -1): q = self.skin(s - long, z); self.b.ball((sg * (q[0] - .02 + lift), q[1], z), (.02, long, tall), tag='gill')
        return self

    def eye(self, s, z, r, iris, sink=.4, brow=.3, **k):
        q = self.skin(s, z); self.eyes.append((q[1], z, r))
        for sg in (1, -1):
            c = q * [sg, 1, 1] - np.array([sg * r * sink, 0, 0]); eye(self.m, c, r, (sg, .14, .12), iris, **k)
            if brow: self.b.loft([c + [sg * r * .05, r * 1.3, r * .75], c + [sg * r * .1, 0, r * 1.25], c + [sg * r * .05, -r * 1.35, r * .6]], [(0, r * .2), (.5, r * brow), (1, r * .2)], tag='brow', nv=20, nu=12)
        return self

    def fin(self, s0, s1, ang, height, sweep, paint, out=None, spikes=0, cut=.3, thick=.007, mirror=False, share=.08, sink=.14, nb=9, curl=0., na=None):
        out = ang if out is None else out; n0 = len(self.m.parts); d = [math.sin(out), 0, math.cos(out)]; hs = spiky(height, spikes, cut) if spikes else height
        self.m.foil(lambda a: self.m.surf(s0 + (s1 - s0) * a, ang, sink), d, hs, sweep, paint, thick, na=na or (2 * spikes + 1 if spikes > 9 else 4 * spikes + 1 if spikes else 24), nb=nb, share=share, mirror=mirror, curl=curl); return self._bump(n0, paint)

    def fan(self, s, z, base, long, paint, spread=(-.5, 1.), out=.62, tilt=0., thick=.006, share=.07, cut=.12, rays=14, shape=None, nb=9):
        """A pair of rounded fins, such as pectorals. base: the height of its root. spread: the way of its top and bottom rays, in
        radians up and down from straight back. out: how far it stands off the body."""
        q0, q1 = self.skin(s, z + base / 2, -.006), self.skin(s + base * tilt, z - base / 2, -.006); n0 = len(self.m.parts)
        def way(a): t = -spread[0] + (-spread[1] + spread[0]) * a; return np.array([out, -math.cos(t) * math.sqrt(1 - out * out), math.sin(t) * math.sqrt(1 - out * out)])
        self.m.foil(lambda a: q0 + (q1 - q0) * a, way, spiky([(k, long * v) for k, v in shape or [(0, .78), (.3, 1), (.6, .95), (1, .55)]], rays, cut), [(0, 0), (1, 0)], paint, thick, na=2 * rays + 1, nb=nb, share=share, mirror=True); return self._bump(n0, paint)

    def tail(self, span, length, paint, thick=.007, share=.12):
        self.root = paint; n0 = len(self.m.parts); self.m.tail(.965, span, length, paint, thick=thick, share=share); return self._bump(n0, paint)

    def _bump(self, n0, paint):
        for q in self.m.parts[n0:]: q['bump'] = getattr(paint, 'bump', None)
        return self

    def at(self, p):
        """Where points are: along the body, round it from the back (0) to the belly (pi), and the cosine of that."""
        s = np.clip(.5 - p[..., 1], 0, 1); a = np.arctan2(np.abs(p[..., 0]) / curve(self.W, s), (p[..., 2] - curve(self.C, s)) / curve(self.H, s)); return s, a, np.cos(a)

    def folds(self, p, s, a):
        """The dark lines of the mouth and of the edge of the gill cover."""
        gap = np.zeros(s.shape); gill = gap.copy()
        if self.lines: line, _, r = self.lines; z = curve(line, s); gap = np.exp(-((p[..., 2] - z) / (r * .28))**2) * (1 - sstep(line[-1][0], line[-1][0] + .006, s))
        if self.gills: g, bow = self.gills; e = s - (g + .008 - bow * ((a - 1.75) / 1.05)**2); on = sstep(.62, .85, a) * (1 - sstep(2.75, 2.95, a)); gill = np.exp(-(e / .0032)**2) * on
        for s0, a0, a1, lean in self.slits: u = np.clip((a - a0) / (a1 - a0), 0, 1); gill = np.maximum(gill, np.exp(-((s - s0 - lean * (u - .5) - .006 * np.sin(u * PI)) / .0026)**2) * sstep(a0 - .05, a0 + .05, a) * (1 - sstep(a1 - .05, a1 + .05, a)))
        return gap, gill

    def build(self, coat, scales=(70, 34, .6), rough=.42, voxel=.0036, fold='#1c1713', bump=1., bare=.0, grain=.2, **k):
        """coat(p, s, a, k, n): the colour, given the place along and round the body, the cosine of the angle and the way it faces."""
        def paint(p, n):
            s, a, c = self.at(p); gap, gill = self.folds(p, s, a); col = coat(p, s, a, c, n); col = mix(col, hexc(fold), np.clip(gap * .9 + gill * .62, 0, 1))
            if self.root: t = np.clip((p[..., 2] - curve(self.C, s)) / curve(self.H, s) * -.5 + .5, 0, 1); col = mix(col, self.root(p, t, t * 0), sstep(.955, .985, s))
            for y, z, r in self.eyes: d = np.hypot(p[..., 1] - y, p[..., 2] - z) / r; col = col * (1 - .5 * np.exp(-((d - 1.05) / .18)**2))[..., None]
            return col
        def relief(p, n):
            s, a, c = self.at(p); gap, gill = self.folds(p, s, a); h = fbm(p, 90, 3) * grain + .5
            if scales: e, y = tiles(s, a / PI, scales[0], scales[1]); on = sstep(bare, bare + .05, s); h = h + (sstep(0, .2, e) * .5 + y * .5) * scales[2] * on
            return h - gap * 1.2 - gill * 1.
        return self.b.build(self.name, paint, voxel=voxel, relief=relief, rough=rough, bump=bump, **k)


@life('kelp-bass')
def _():
    # Paralabrax clathratus: olive-brown with pale, squarish blocks in rows along the back, a pointed head and a tall third spine.
    f = Fish('kelp-bass', [(0, .004), (.02, .02), (.08, .055), (.2, .1), (.33, .122), (.5, .112), (.7, .07), (.88, .039), (1, .038)], [(0, -.034), (.03, -.056), (.12, -.082), (.25, -.112), (.42, -.12), (.6, -.095), (.78, -.055), (.9, -.04), (1, -.04)],
             [(0, .016), (.03, .032), (.1, .05), (.22, .066), (.4, .068), (.6, .048), (.8, .022), (1, .004)])
    f.mouth([(0, -.018), (.03, -.024), (.075, -.036), (.118, -.05)], r=.0085, low=1.25); f.cover(.262, -.02, .07, .066); f.eye(.118, .034, .0235, '#c98a2c', pupil=.52, white='#3b2a14')
    def blocks(p, a, b, c): return mix(c, hexc('#e6dcb8'), (1 - sstep(.2, .34, cells(p, 26, 4))) * .55)
    d = web('#7d6a32', '#a08c4c', 11, marks=blocks); y = web('#a89a55', '#c9bd72', 14, '#d9cf8a')
    f.fin(.29, .56, 0, [(0, .05), (.16, .075), (.3, .13), (.45, .122), (.7, .085), (1, .035)], [(0, .03), (1, .03)], d, spikes=10, cut=.42); f.fin(.57, .84, 0, [(0, .07), (.2, .1), (.7, .092), (1, .05)], [(0, .03), (.8, .06), (1, .06)], web('#7d6a32', '#a08c4c', 14, marks=blocks), spikes=14, cut=.08)
    f.fin(.63, .77, PI, [(0, .05), (.3, .088), (.8, .075), (1, .035)], [(0, .04), (1, .065)], y, spikes=9, cut=.1); f.fan(.292, -.045, .05, .15, y, spread=(-.35, .75), out=.5); f.fin(.33, .37, 2.75, [(0, .13), (.4, .12), (1, .05)], [(0, .09), (1, .05)], y, mirror=True, na=12)
    f.tail(.105, [(0, .15), (.15, .15), (.5, .125), (.85, .15), (1, .15)], web('#8a7a3c', '#b0a05a', 17, marks=blocks))
    def coat(p, s, a, k, n):
        w = fbm(p, 8, 2) - .5; back = mix(np.broadcast_to(hexc('#6b5f2c'), p.shape), hexc('#3a3216'), sstep(.42, .62, fbm(p, 15, 7))); c = mix(np.broadcast_to(hexc('#d6d2c0'), p.shape), hexc('#a59c70'), sstep(-.9, -.2, k + w * .5)); c = mix(c, back, sstep(-.18, .2, k + w * .45))
        # Two rows of pale blocks, which run into one another.
        for row, at, tall in ((0, .72, .17), (1, .3, .14)):
            u = fbm(p, 21, 31 + row) - .5; x = (s - .26 + row * .035 + w * .06 + u * .035) / (.088 + .02 * np.sin(s * 23 + row * 2)); q = np.abs(x % 1 - .5); on = (1 - sstep(.18, .34, q + u * .25)) * (1 - sstep(tall * .55, tall * 1.25, np.abs(k - at + w * .4 + u * .35))) * sstep(.22, .28, s) * (1 - sstep(.88, .96, s)); c = mix(c, hexc('#d3cba4'), on * (.55 + .4 * sstep(.35, .6, fbm(p, 30, 41))))
        side = np.exp(-((k + .02 + w * .3) / .12)**2) * sstep(.45, .7, fbm(p * np.array([1, 1, .6]), 24, 9) + .1) * sstep(.25, .3, s); c = mix(c, hexc('#4b401d'), side * .75)
        head = 1 - sstep(.2, .27, s); c = mix(c, hexc('#a07f3a'), head * .45 * sstep(-.5, .1, k)); line = np.exp(-((p[..., 2] - .02 + (s - .13) * .55) / .005)**2) * sstep(.12, .14, s) * (1 - sstep(.2, .24, s)); return mix(c, hexc('#5d3f16'), line * .7)
    return f.build(coat, scales=(78, 36, .55), bare=.12)


@life('blue-rockfish')
def _():
    # Sebastes mystinus: smooth blue-grey with fine dark mottling, a small mouth, and dark bars that run back from the eye.
    f = Fish('blue-rockfish', [(0, .018), (.02, .043), (.07, .082), (.18, .12), (.34, .135), (.5, .122), (.68, .085), (.85, .044), (1, .04)], [(0, -.018), (.03, -.04), (.1, -.074), (.22, -.112), (.4, -.13), (.58, -.115), (.74, -.074), (.88, -.042), (1, -.04)],
             [(0, .018), (.03, .032), (.1, .05), (.22, .064), (.4, .066), (.6, .047), (.8, .022), (1, .004)])
    f.mouth([(0, -.006), (.025, -.013), (.055, -.026), (.085, -.04)], r=.0078, low=1.3); f.cover(.268, -.012, .07, .07); f.eye(.118, .04, .024, '#6d777c', pupil=.62, white='#20272e')
    d = web('#36434f', '#54636f', 13); v = web('#66757f', '#84939b', 12)
    f.fin(.27, .6, 0, [(0, .035), (.15, .07), (.4, .085), (.75, .068), (1, .04)], [(0, .03), (1, .04)], d, spikes=13, cut=.25); f.fin(.6, .85, 0, [(0, .06), (.2, .095), (.7, .088), (1, .04)], [(0, .035), (1, .06)], web('#303d49', '#485662', 15), spikes=15, cut=.05)
    f.fin(.63, .8, PI, [(0, .06), (.25, .1), (.8, .085), (1, .04)], [(0, .045), (1, .05)], v, spikes=9, cut=.06); f.fan(.292, -.03, .055, .19, v, spread=(-.3, .8), out=.5); f.fin(.34, .385, 2.72, [(0, .15), (.4, .13), (1, .05)], [(0, .1), (1, .05)], v, mirror=True, na=12)
    f.tail(.11, [(0, .16), (.12, .15), (.5, .115), (.88, .15), (1, .16)], web('#36434f', '#4d5c67', 17))
    def coat(p, s, a, k, n):
        w = fbm(p, 9, 2) - .5; c = mix(np.broadcast_to(hexc('#b4bcc0'), p.shape), hexc('#74828c'), sstep(-.95, -.3, k + w * .4)); c = mix(c, hexc('#3d474e'), sstep(-.2, .75, k + w * .5))
        spots = np.maximum(sstep(.5, .6, fbm(p * np.array([1, 1.3, 1]), 52, 9)), sstep(.56, .64, fbm(p, 19, 12))) * sstep(-.6, -.1, k); c = mix(c, hexc('#11181e'), spots * .72 * sstep(.2, .34, s)); c = mix(c, hexc('#a9ab92'), sstep(.55, .68, fbm(p, 48, 17)) * .5 * sstep(-.3, .1, k))
        # Dark bars that spread back from the eye over the cheek, and across the forehead.
        y, z = s - .118, p[..., 2] - .04; r = np.hypot(y, z)
        for t in (-.42, .02, .5): d = np.abs(np.arctan2(z, y) - t); c = mix(c, hexc('#26333f'), np.exp(-(d * r / .0062)**2) * sstep(.02, .03, r) * (1 - sstep(.1, .15, r)) * (y > 0) * .75)
        return mix(c, hexc('#26333f'), np.exp(-(((s - .075 - .02 * np.cos(a * 2)) % .045 - .022) / .007)**2) * (s < .15) * sstep(.5, .75, k) * .6)
    return f.build(coat, scales=(74, 36, .45), bare=.14, rough=.36)


@life('treefish')
def _():
    # Sebastes serriceps: yellow with six black bars, bright pink-red lips, and strong spines on its head.
    f = Fish('treefish', [(0, .014), (.02, .034), (.08, .078), (.17, .124), (.27, .15), (.42, .15), (.6, .118), (.78, .07), (.9, .052), (1, .052)], [(0, -.026), (.04, -.056), (.12, -.092), (.24, -.125), (.4, -.138), (.57, -.122), (.73, -.08), (.87, -.052), (1, -.052)],
             [(0, .02), (.03, .04), (.1, .064), (.22, .084), (.38, .08), (.6, .054), (.8, .026), (1, .005)])
    f.mouth([(0, -.012), (.03, -.02), (.075, -.036), (.125, -.056)], r=.0125, low=1.25); f.cover(.29, -.022, .08, .08); f.eye(.128, .046, .0265, '#c9622a', pupil=.58, white='#2a1a12', brow=.45)
    Y, K = hexc('#c0a03e'), hexc('#1d1712'); bars = [.045, .19, .335, .49, .645, .8, .945]; wide = [.012, .028, .044, .04, .036, .032, .026]
    def bar(s, k): return np.max([1 - sstep(w * .8, w * 1.12, np.abs(s - c - .035 * (1 - k) * (c > .1) * .5)) for c, w in zip(bars[2:], wide[2:])], 0)
    def striped(p, a, b, c): return mix(np.broadcast_to(Y, p.shape), K, sstep(.42, .55, bar(.5 - p[..., 1] - b * .02 + (fbm(p, 14, 3) - .5) * .03, np.ones(a.shape))))
    d = web('#c0a03e', '#c0a03e', 13, marks=striped); y = web('#b99a30', '#8d7a2c', 10, '#e8dca0')
    f.fin(.28, .63, 0, [(0, .06), (.15, .1), (.45, .115), (.8, .085), (1, .05)], [(0, .03), (1, .035)], d, spikes=13, cut=.36, thick=.009); f.fin(.64, .88, 0, [(0, .075), (.2, .12), (.7, .115), (1, .05)], [(0, .04), (1, .07)], web('#c0a03e', '#c0a03e', 14, '#efe6bc', .95, marks=striped), spikes=14, cut=.06)
    f.fin(.66, .82, PI, [(0, .08), (.25, .125), (.75, .105), (1, .04)], [(0, .05), (1, .06)], y, spikes=8, cut=.08, thick=.009); f.fan(.305, -.05, .075, .2, y, spread=(-.45, .95), out=.55); f.fin(.35, .4, 2.7, [(0, .17), (.4, .15), (1, .06)], [(0, .1), (1, .05)], y, mirror=True, na=12)
    f.tail(.115, [(0, .125), (.2, .15), (.5, .16), (.8, .15), (1, .125)], web('#d0ae3a', '#a88e30', 15, '#e8dca0'))
    for sg in (1, -1):  # head spines
        for s, z, l in ((.09, .066, .018), (.155, .083, .022), (.2, .1, .024), (.235, .066, .024), (.262, .03, .026)):
            q = f.skin(s, z, -.004) * [sg, 1, 1]; f.m.tube([q, q + np.array([sg * .3, -.8, .5]) * l], [(0, .0045), (1, .0006)], plain('#5b4a22', '#2a2014', 60), nu=7, nv=6, share=.006)
    def coat(p, s, a, k, n):
        w = fbm(p, 9, 2) - .5; c = mix(np.broadcast_to(hexc('#d8cb92'), p.shape), Y, sstep(-.9, .1, k + w)); c = c * (.9 + .2 * fbm(p, 40, 5))[..., None]
        m = bar(s + w * .022, k) * sstep(-1.0, -.72, k + w * .3); y, z = s - .128, p[..., 2] - .044
        for t, long in ((-.55, .16), (-.05, .15), (2.6, .13)): d = np.abs(np.angle(np.exp(1j * (np.arctan2(z, y) - t)))); r = np.hypot(y, z); m = np.maximum(m, (1 - sstep(.011, .015, d * r)) * (1 - sstep(long * .8, long, r)) * (d < 1.2))
        m = np.maximum(m, (1 - sstep(.03, .038, np.abs(s - .235 + .05 * (1 - k)))) * sstep(.25, .45, k)); c = mix(c, K, m * .95)
        dash = (1 - sstep(.16, .3, cells(p * np.array([1, .7, 1]), 48, 5))) * sstep(.28, .34, s); c = mix(c, hexc('#f7f0d2'), dash * (1 - m) * .5)
        lip = (1 - sstep(.012, .021, np.abs(p[..., 2] - curve(f.lines[0], s)))) * (1 - sstep(.105, .135, s)); return mix(c, hexc('#d9565a'), lip * .95)
    return f.build(coat, scales=(58, 30, .7), bare=.16)


@life('giant-sea-bass')
def _():
    # Stereolepis gigas: a very large, heavy fish with a big mouth, dark spots along its grey sides, low spines and a short, taller soft fin.
    f = Fish('giant-sea-bass', [(0, .012), (.02, .034), (.07, .076), (.16, .126), (.28, .163), (.42, .168), (.58, .14), (.74, .088), (.9, .05), (1, .05)], [(0, -.05), (.03, -.08), (.1, -.118), (.22, -.152), (.38, -.165), (.55, -.142), (.72, -.088), (.88, -.05), (1, -.05)],
             [(0, .03), (.03, .058), (.1, .085), (.22, .104), (.38, .104), (.58, .074), (.78, .036), (.9, .02), (1, .005)], power=2.1)
    f.mouth([(0, -.022), (.03, -.03), (.08, -.046), (.142, -.066)], r=.0135, low=1.35, front=.01); f.cover(.285, -.022, .085, .095, lift=.008); f.eye(.14, .052, .0165, '#8d7a4a', pupil=.6, white='#1a1816')
    d = web('#2e2f30', '#3c3d3d', 11); v = web('#2a2b2c', '#44453f', 13)
    f.fin(.33, .63, 0, [(0, .02), (.25, .058), (.6, .05), (1, .02)], [(0, .03), (1, .03)], d, spikes=11, cut=.35, thick=.009); f.fin(.64, .82, 0, [(0, .06), (.3, .1), (.7, .09), (1, .04)], [(0, .05), (1, .07)], v, spikes=10, cut=.05, thick=.011)
    f.fin(.7, .82, PI, [(0, .06), (.35, .098), (.75, .08), (1, .03)], [(0, .06), (1, .07)], v, spikes=8, cut=.05, thick=.011); f.fan(.315, -.052, .07, .15, v, spread=(-.35, .75), out=.45, thick=.009); f.fin(.33, .385, 2.68, [(0, .13), (.45, .125), (1, .06)], [(0, .08), (1, .04)], v, mirror=True, na=14, thick=.01)
    f.tail(.13, [(0, .15), (.15, .145), (.5, .12), (.85, .145), (1, .15)], web('#2c2d2d', '#3b3c3a', 17, '#5a5a52', .96), thick=.01)
    spots = [(.36, .45), (.47, .5), (.58, .45), (.69, .42), (.8, .3), (.41, -.05), (.525, -.02), (.635, -.05), (.75, -.1), (.86, .1), (.47, -.45), (.59, -.45)]
    def coat(p, s, a, k, n):
        w = fbm(p, 7, 2) - .5; c = mix(np.broadcast_to(hexc('#8b8a82'), p.shape), hexc('#5a5a57'), sstep(-1., -.35, k + w * .4)); c = mix(c, hexc('#383a3b'), sstep(-.3, .6, k + w * .5)); c = c * (.8 + .4 * fbm(p, 36, 8))[..., None]
        blot = np.max([1 - sstep(.7, 1.15, np.hypot((s - x) / .036, (k - y) / .3) + w * .5) for x, y in spots], 0); c = mix(c, hexc('#141516'), blot * (.35 + .4 * fbm(p, 24, 12))); c = mix(c, hexc('#8f8e84'), (1 - sstep(.14, .26, cells(p, 60, 5))) * .35 * (s > .3))
        lip = (1 - sstep(.016, .026, np.abs(p[..., 2] - curve(f.lines[0], s)))) * (1 - sstep(.13, .16, s)); return mix(c, hexc('#5f5d56'), lip * .5)
    return f.build(coat, scales=(86, 44, .5), bare=.16, rough=.45)


@life('lingcod')
def _():
    # Ophiodon elongatus: a long fish with a big mouth full of teeth, a jutting lower jaw, one long notched fin, and leopard-like blotches.
    f = Fish('lingcod', [(0, .0), (.02, .018), (.08, .042), (.16, .066), (.26, .085), (.4, .086), (.6, .066), (.8, .038), (.93, .026), (1, .027)], [(0, -.032), (.03, -.05), (.1, -.066), (.2, -.08), (.35, -.085), (.55, -.068), (.75, -.04), (.92, -.026), (1, -.027)],
             [(0, .022), (.03, .038), (.1, .056), (.2, .07), (.33, .066), (.55, .046), (.78, .022), (.92, .012), (1, .004)])
    f.mouth([(0, -.012), (.03, -.013), (.09, -.02), (.155, -.034)], r=.0085, low=1.5, gape=.0035, front=.009); f.cover(.262, -.01, .075, .055); f.eye(.128, .036, .0165, '#c9952c', pupil=.5, white='#33260f')
    def leopard(p, a, b, c): return mix(c, hexc('#33270f'), sstep(.5, .62, fbm(p, 20, 9)) * .8)
    d = web('#7d6b3e', '#8f7c4c', 24, marks=leopard); v = web('#6b5a30', '#a89058', 14, marks=leopard)
    f.fin(.235, .565, 0, [(0, .03), (.12, .06), (.4, .066), (.8, .05), (1, .018)], [(0, .03), (1, .035)], d, spikes=24, cut=.22); f.fin(.57, .88, 0, [(0, .04), (.12, .076), (.6, .066), (1, .028)], [(0, .03), (1, .045)], web('#7d6b3e', '#7d6b3e', 21, marks=leopard), spikes=21, cut=.06)
    f.fin(.56, .87, PI, [(0, .03), (.15, .055), (.7, .05), (1, .02)], [(0, .035), (1, .045)], v, spikes=20, cut=.16); f.fan(.268, -.03, .07, .135, v, spread=(-.5, 1.05), out=.6, rays=16, cut=.16); f.fin(.295, .325, 2.72, [(0, .11), (.4, .1), (1, .04)], [(0, .07), (1, .04)], v, mirror=True, na=12)
    f.tail(.088, [(0, .1), (.2, .105), (.5, .1), (.8, .105), (1, .1)], web('#6b5a30', '#5a4a26', 17, marks=leopard))
    for sg in (1, -1):  # a fleshy tag over each eye
        q = f.skin(.118, .05) * [sg * .8, 1, 1]; f.m.tube([q, q + np.array([sg * .004, -.004, .012]), q + np.array([sg * .003, -.014, .021])], [(0, .003), (.6, .0036), (1, .001)], plain('#6b5a30', '#33270f', 60), nu=7, nv=8, share=.006, flat=.5)
        for i in range(9):  # teeth
            s = .004 + .014 * i; z = float(curve(f.lines[0], np.array([s]))[0]); q = f.skin(s, z, -.006) * [sg, 1, 1]; f.m.tube([q + [0, 0, .0052], q + [0, 0, -.004]], [(0, .0019), (1, .0003)], plain('#efe9d8'), nu=6, nv=4, share=.003)
            f.m.tube([q + [0, .004, -.0055], q + [0, .004, .003]], [(0, .0017), (1, .0003)], plain('#efe9d8'), nu=6, nv=4, share=.003)
    def coat(p, s, a, k, n):
        w = fbm(p, 9, 2) - .5; c = mix(np.broadcast_to(hexc('#b3a688'), p.shape), hexc('#83754f'), sstep(-.95, .3, k + w * .5)); q = p * np.array([1, .8, 1.1]); m = sstep(.36, .5, cells(q, 36, 3) * .75 + (fbm(p, 44, 5) - .5) * .6 + .06 * k)
        c = mix(c, hexc('#4a3a17'), m * .85 * sstep(-.85, -.25, k + w)); c = mix(c, hexc('#241b0b'), sstep(.56, .68, fbm(p * np.array([1, .8, 1]), 11, 21)) * .5 * sstep(-.35, .15, k)); c = mix(c, hexc('#b9762e'), (1 - sstep(.12, .24, cells(p, 34, 14))) * .6 * sstep(-.7, 0, k)); return c * (.82 + .36 * fbm(p, 60, 6))[..., None]
    return f.build(coat, scales=(110, 40, .3), bare=.2, rough=.4)


@life('cabezon')
def _():
    # Scorpaenichthys marmoratus: a scaleless sculpin with a huge head, a skin flap on its snout and one over each eye, and marbled skin.
    f = Fish('cabezon', [(0, .02), (.02, .042), (.07, .074), (.14, .108), (.22, .126), (.34, .124), (.5, .098), (.7, .062), (.88, .038), (1, .04)], [(0, -.054), (.03, -.082), (.1, -.106), (.22, -.12), (.36, -.116), (.55, -.086), (.75, -.052), (.9, -.036), (1, -.038)],
             [(0, .045), (.03, .082), (.1, .118), (.2, .134), (.32, .112), (.5, .068), (.72, .034), (.9, .017), (1, .005)], power=2.2)
    f.mouth([(0, -.018), (.03, -.023), (.08, -.034), (.14, -.052)], r=.0145, low=1.25, front=.009); f.cover(.275, -.02, .075, .075, lift=.009); f.eye(.135, .071, .021, '#b5542a', pupil=.5, white='#2a1a10', sink=.3, brow=.6)
    def marble(p, a, b, c): c = mix(c, hexc('#2e2416'), sstep(.5, .58, fbm(p * np.array([1, 1, .8]), 15, 9)) * .85); return mix(c, hexc('#b9ad88'), sstep(.6, .68, fbm(p, 19, 27)) * .7)
    d = web('#6d5c38', '#7f6d45', 10, marks=marble, dark=.45); v = web('#6d5a34', '#8d7a4e', 15, '#a0905f', .95, marks=marble, dark=.55)
    f.fin(.245, .5, 0, [(0, .06), (.15, .1), (.4, .09), (.75, .062), (1, .03)], [(0, .03), (1, .04)], d, spikes=10, cut=.45, thick=.009); f.fin(.52, .86, 0, [(0, .06), (.2, .105), (.65, .098), (1, .04)], [(0, .04), (1, .06)], web('#6d5c38', '#7f6d45', 17, marks=marble, dark=.45), spikes=17, cut=.12, thick=.008)
    f.fin(.56, .83, PI, [(0, .045), (.25, .078), (.7, .072), (1, .03)], [(0, .04), (1, .05)], v, spikes=12, cut=.18); f.fan(.275, -.04, .1, .2, v, spread=(-.6, 1.1), out=.66, rays=15, cut=.2, thick=.009); f.fin(.31, .335, 2.65, [(0, .12), (.4, .11), (1, .04)], [(0, .06), (1, .04)], v, mirror=True, na=12, thick=.01)
    f.tail(.095, [(0, .11), (.2, .13), (.5, .138), (.8, .13), (1, .11)], web('#6d5a34', '#7f6b40', 14, '#8f8058', .95, marks=marble, dark=.5))
    flap = plain('#a8946a', '#4b3c22', 50)
    for sg in (1, -1):
        q = f.skin(.14, .086) * [sg * .82, 1, 1]
        for dx, dy, l in ((.012, -.012, .042), (-.004, -.018, .036), (.016, -.002, .03)): f.m.tube([q - [0, 0, .006], q + np.array([sg * dx * .4, dy * .4, l * .5]), q + np.array([sg * dx, dy, l])], [(0, .0062), (.6, .0052), (1, .001)], flap, nu=8, nv=12, share=.008, flat=.4)
        q = f.skin(.06, -.05); f.m.tube([q * [sg, 1, 1], (q + [.008, -.004, -.004]) * [sg, 1, 1], (q + [.012, -.014, -.012]) * [sg, 1, 1]], [(0, .004), (1, .001)], flap, nu=6, nv=6, share=.004, flat=.5)
    q = np.array([0, .478, .04]); f.m.tube([q, q + [0, .006, .018], q + [0, -.002, .034]], [(0, .007), (.6, .006), (1, .001)], flap, nu=8, nv=12, share=.008, flat=.4)
    def coat(p, s, a, k, n):
        w = fbm(p, 7, 2); v = fbm(p + .06 * fbm(p, 9, 33)[..., None], 21, 5); c = mix(np.broadcast_to(hexc('#7d6d47'), p.shape), hexc('#514325'), sstep(.42, .58, v)); c = mix(c, hexc('#2b2114'), sstep(.56, .64, v) * .85); c = mix(c, hexc('#a99a70'), sstep(.58, .7, fbm(p, 26, 44)) * .6); c = mix(c, hexc('#8a4b26'), sstep(.6, .72, fbm(p, 12, 71)) * .55)
        c = mix(c, hexc('#a89d80'), sstep(-.55, -.95, k + (w - .5) * .5) * .8); ray = np.abs(np.arctan2(p[..., 2] - .071, s - .135)); return c * (.75 + .5 * fbm(p, 55, 6))[..., None]
    return f.build(coat, scales=None, rough=.4, grain=.5, voxel=.004)


@life('wolf-eel')
def _():
    # Anarrhichthys ocellatus: not a true eel. A swollen grey head with strong jaws, big round fins behind it, and dark, ringed spots.
    f = Fish('wolf-eel', [(0, .006), (.008, .02), (.024, .037), (.045, .046), (.075, .044), (.12, .04), (.25, .038), (.5, .028), (.75, .016), (1, .003)], [(0, -.016), (.012, -.028), (.035, -.036), (.07, -.041), (.12, -.043), (.25, -.04), (.5, -.028), (.75, -.016), (1, -.003)],
             [(0, .015), (.01, .026), (.03, .037), (.06, .042), (.1, .034), (.16, .029), (.3, .027), (.55, .018), (.8, .008), (1, .0012)])
    f.mouth([(0, -.006), (.012, -.0075), (.028, -.012), (.05, -.018)], r=.0052, low=1.3, gape=.002, front=.004); f.cover(.108, -.006, .03, .032, lift=.004, bow=.02); f.eye(.036, .0205, .0068, '#5f6a70', pupil=.45, white='#23282b', brow=.45)
    def rings(p, a, b, c): return c
    sp = lambda p: cells(p * np.array([.5, 1, 1]) + .012 * np.stack([fbm(p, 30, 50), fbm(p, 30, 51), fbm(p, 30, 52)], -1), 34, 6)
    def spots(p, c, on=1.): q = sp(p); c = mix(c, hexc('#b3bab9'), np.exp(-((q - .42) / .07)**2) * .6 * on); return mix(c, hexc('#15191c'), (1 - sstep(.3, .42, q)) * .85 * on)
    d = web('#4b5459', '#59646a', 90, '#8f9a9d', .92, dark=.25, marks=lambda p, a, b, c: spots(p, c)); v = web('#5a646a', '#6e7a80', 17, '#99a4a8', .94, dark=.4)
    f.fin(.105, .985, 0, [(0, .018), (.05, .03), (.5, .028), (.9, .016), (1, .006)], [(0, .01), (1, .012)], d, na=120, nb=7, thick=.004, share=.3, sink=.2); f.fin(.36, .985, PI, [(0, .008), (.06, .018), (.6, .017), (1, .005)], [(0, .008), (1, .01)], web('#4b5459', '#59646a', 70, dark=.25), na=80, nb=5, thick=.0035, share=.2, sink=.2)
    f.fan(.112, -.012, .036, .062, v, spread=(-.9, 1.15), out=.62, rays=17, cut=.07, thick=.004, shape=[(0, .8), (.25, .98), (.5, 1), (.8, .92), (1, .7)]); f.tail(.006, [(0, .012), (.5, .02), (1, .012)], d, thick=.002, share=.03)
    for sg in (1, -1):
        for x, y, l in ((.004, .4985, .0085), (.0095, .4955, .0075), (.0145, .49, .006)):
            f.m.tube([(sg * x, y - .001, -.002), (sg * x, y + .001, -.0045 - l * .5)], [(0, .0021), (1, .0005)], plain('#e6e0cc'), nu=7, nv=5, share=.004); f.m.tube([(sg * x * .9, y + .0015, -.0125), (sg * x * .9, y + .003, -.0085 + l * .4)], [(0, .0021), (1, .0005)], plain('#e6e0cc'), nu=7, nv=5, share=.004)
    def coat(p, s, a, k, n):
        w = fbm(p, 20, 2) - .5; c = mix(np.broadcast_to(hexc('#7f8785'), p.shape), hexc('#535d61'), sstep(-.8, .6, k + w)); head = 1 - sstep(.1, .15, s); c = mix(c, hexc('#7b8486'), head * .5)
        c = mix(c, hexc('#262c30'), (1 - sstep(.2, .4, cells(p, 150, 9))) * .6 * head * sstep(.35, .55, fbm(p, 28, 13) + .1)); c = spots(p, c, (1 - head) * sstep(-.75, -.2, k)); band = sstep(.55, .75, np.sin(s * 95 + w * 3)) * (1 - head) * sstep(-.5, .3, k); return mix(c, hexc('#3b444a'), band * .45) * (.82 + .36 * fbm(p, 110, 6))[..., None]
    return f.build(coat, scales=None, rough=.35, grain=.35, voxel=.0024)


@life('giant-kelpfish')
def _():
    # Heterostichus rostratus: a long, thin-bodied fish with a pointed snout and the colours of kelp. One fin runs from its neck to its tail.
    f = Fish('giant-kelpfish', [(0, .0), (.02, .012), (.08, .034), (.17, .06), (.3, .084), (.45, .088), (.65, .07), (.83, .04), (.95, .026), (1, .027)], [(0, -.022), (.03, -.034), (.1, -.052), (.2, -.07), (.33, -.082), (.5, -.082), (.7, -.062), (.86, -.036), (.96, -.026), (1, -.027)],
             [(0, .008), (.03, .016), (.1, .026), (.2, .035), (.35, .038), (.55, .031), (.78, .017), (.92, .01), (1, .003)])
    f.mouth([(0, -.007), (.025, -.0095), (.055, -.016)], r=.006, low=1.45, front=.012); f.cover(.225, -.006, .055, .045, lift=.004); f.eye(.105, .019, .0125, '#c9a24a', pupil=.5, white='#6b3f18', brow=.25)
    def fronds(p, a, b, c): return mix(mix(c, hexc('#5f3a12'), sstep(.5, .62, fbm(p * np.array([1, 1, .4]), 17, 9)) * .7), hexc('#d9c48a'), sstep(.62, .7, fbm(p * np.array([1, 1, .4]), 21, 30)) * .6)
    d = web('#8a5718', '#9d6a24', 34, dark=.4, marks=fronds); v = web('#98651f', '#b17f36', 12, dark=.35)
    f.fin(.155, .3, 0, [(0, .06), (.2, .078), (.6, .062), (1, .024)], [(0, .012), (1, .02)], web('#8a5718', '#9d6a24', 5, dark=.45, marks=fronds), spikes=5, cut=.35); f.fin(.3, .8, 0, [(0, .026), (.2, .036), (1, .04)], [(0, .015), (1, .02)], d, spikes=32, cut=.3); f.fin(.8, .93, 0, [(0, .042), (.4, .066), (1, .03)], [(0, .02), (1, .035)], web('#8a5718', '#9d6a24', 11, marks=fronds), spikes=11, cut=.1)
    f.fin(.4, .93, PI, [(0, .022), (.3, .038), (.9, .042), (1, .02)], [(0, .02), (1, .03)], web('#8a5718', '#9d6a24', 30, dark=.4, marks=fronds), spikes=30, cut=.22); f.fan(.25, -.022, .032, .085, v, spread=(-.3, .8), out=.42, rays=12); f.fin(.17, .185, 2.85, [(0, .07), (.5, .066), (1, .02)], [(0, .04), (1, .02)], v, mirror=True, na=8, thick=.004)
    f.tail(.062, [(0, .1), (.2, .092), (.5, .072), (.8, .092), (1, .1)], web('#a0661f', '#8a5418', 13, marks=fronds))
    def coat(p, s, a, k, n):
        q = p * np.array([1, .7, .5]); w = fbm(p, 9, 2) - .5; c = mix(np.broadcast_to(hexc('#a8762f'), p.shape), hexc('#784613'), sstep(-.5, .8, k + w * .8)); c = mix(c, hexc('#5f3a12'), sstep(.52, .66, fbm(q, 21, 8)) * .7)
        # Pale, broken patches along the side, like the holes and light in a kelp blade.
        x = (s - .16 + w * .09) / (.1 + .02 * np.sin(s * 31)); spot = (1 - sstep(.06, .26, np.abs(x % 1 - .5) + (fbm(p, 34, 61) - .5) * .4)) * np.exp(-((k - .12 + w * .5) / .2)**2) * sstep(.2, .25, s); c = mix(c, hexc('#cbbd8c'), spot * .75); c = mix(c, hexc('#dcc48a'), sstep(.6, .7, fbm(q, 40, 18)) * .45)
        y, z = s - .105, p[..., 2] - .019; stripe = np.exp(-((z - y * .25) / .0045)**2) * (s < .22) * (np.hypot(y, z) > .012); c = mix(c, hexc('#5f3a12'), stripe * .7); return c * (.85 + .3 * fbm(p, 70, 6))[..., None]
    return f.build(coat, scales=(120, 44, .3), bare=.2, rough=.38, voxel=.003)


# --- sharks and rays --------------------------------------------------------------------------------------
@life('horn-shark')
def _():
    # Heterodontus francisci: a blunt head with a ridge over each eye, a sharp spine in front of both tall fins, paddle-like front fins and small dark spots.
    f = Fish('horn-shark', [(0, .008), (.012, .03), (.04, .05), (.09, .07), (.16, .08), (.26, .086), (.4, .078), (.58, .05), (.75, .034), (.88, .034), (1, .042)], [(0, -.03), (.02, -.044), (.06, -.056), (.14, -.066), (.28, -.072), (.45, -.06), (.6, -.036), (.76, -.012), (.88, .008), (1, .03)],
             [(0, .024), (.015, .046), (.05, .068), (.1, .08), (.2, .082), (.32, .074), (.48, .05), (.65, .028), (.82, .014), (1, .004)], power=2.25)
    f.mouth([(0, -.018), (.02, -.024), (.045, -.034)], r=.0085, low=1.05, front=.003); f.eye(.105, .042, .0115, '#8f8a5a', pupil=.0, slit=(.8, .28), white='#4a4234', sink=.5, brow=0); f.slits = [(.185 + .016 * i, 1.25 + .03 * i, 2.15 - .1 * i, .012) for i in range(5)]
    base, dot = hexc('#84694a'), hexc('#241b13')
    def skin_(p): c = np.broadcast_to(base, p.shape) * (.78 + .44 * fbm(p, 9, 2))[..., None]; c = mix(c, hexc('#5f4c38'), sstep(.52, .68, fbm(p * np.array([1, 1.3, 1]), 7, 17)) * .55); return mix(c, dot, 1 - sstep(.17, .25, cells(p, 24, 6))) * (.86 + .28 * fbm(p, 90, 4))[..., None]
    def fin(p, a, b): return mix(mix(skin_(p), hexc('#4f3f2f'), sstep(.6, .9, b) * .5), hexc('#c9b997'), sstep(.94, .99, b) * .6)
    b = f.b
    for sg in (1, -1):  # the ridge that runs back over the eye, and the pads of the snout
        q = lambda s, a, o=0.: (f.m.surf(s, a) + [0, 0, o]) * [sg, 1, 1]
        b.loft([q(.03, .75, -.008), q(.07, .72, .002), q(.105, .74, .008), (q(.15, .74, .004)), q(.19, .74, -.008)], [(0, .008), (.4, .0165), (.7, .015), (1, .007)], tag='brow', nv=40, nu=16)
        b.ball((sg * .021, .492, -.022), (.018, .013, .013), tag='snout')
    for s0, s1, h, l in ((.245, .37, .145, .11), (.565, .665, .1, .085)):
        f.fin(s0, s1, 0, [(0, h * .6), (.16, h * .93), (.32, h), (.55, h * .72), (.8, h * .34), (1, h * .16)], [(0, l * .55), (.4, l * .95), (.7, l * .8), (1, l * .5)], fin, thick=.014, nb=14, na=30, sink=.2)
        q = f.m.surf(s0, 0, .15); f.m.tube([q + [0, .002, -.01], q + [0, -l * .27, h * .3], q + [0, -l * .62, h * .62]], [(0, .0085), (.6, .0055), (1, .0008)], plain('#b8a486', '#6f5c44', 50), nu=10, nv=14, share=.02)
    f.fin(.21, .34, 1.95, [(0, .2), (.2, .235), (.45, .22), (.75, .13), (1, .05)], [(0, .09), (.4, .12), (1, .05)], fin, mirror=True, out=1.98, thick=.016, nb=14, na=30, sink=.3, curl=.02); f.fin(.475, .56, 2.35, [(0, .1), (.3, .115), (.7, .075), (1, .03)], [(0, .05), (1, .05)], fin, mirror=True, out=2.1, thick=.012, na=22)
    f.fin(.755, .82, PI, [(0, .05), (.3, .07), (.7, .045), (1, .015)], [(0, .05), (1, .05)], fin, thick=.01, na=20)
    f.fin(.85, 1., 0, [(0, .012), (.35, .042), (.7, .068), (.9, .076), (1, .058)], [(0, .02), (.6, .05), (1, .045)], fin, thick=.01, na=30, nb=12); f.fin(.85, 1., PI, [(0, .02), (.14, .082), (.28, .086), (.45, .045), (.66, .034), (.84, .06), (1, .045)], [(0, .02), (.25, .06), (.6, .03), (.84, .035), (1, .035)], fin, thick=.01, na=36, nb=12)
    def coat(p, s, a, k, n): c = mix(np.broadcast_to(hexc('#d9cbb0'), p.shape) * (.9 + .15 * fbm(p, 14, 3))[..., None], skin_(p), sstep(-.75, -.2, k + (fbm(p, 9, 8) - .5) * .4)); patch = np.exp(-(((s - .105) / .028)**2 + ((p[..., 2] - .012) / .02)**2)); c = mix(c, hexc('#5a4531'), patch * .6 * (np.abs(p[..., 0]) > .03)); return mix(c, hexc('#e6dcc8'), np.exp(-((p[..., 2] + .008) / .006)**2) * (1 - sstep(.012, .03, s)) * .5)
    return f.build(coat, scales=None, rough=.55, grain=.5, voxel=.0036)


@life('swell-shark')
def _():
    # Cephaloscyllium ventriosum: a flat, broad head with a very wide mouth, two small fins far back, and brown saddles full of dark and pale spots.
    f = Fish('swell-shark', [(0, .004), (.015, .018), (.05, .034), (.1, .048), (.2, .062), (.33, .068), (.5, .055), (.7, .034), (.86, .026), (1, .03)], [(0, -.016), (.02, -.028), (.06, -.038), (.14, -.05), (.28, -.062), (.44, -.058), (.6, -.034), (.77, -.012), (.9, .006), (1, .02)],
             [(0, .024), (.015, .05), (.05, .074), (.1, .087), (.2, .088), (.33, .083), (.5, .058), (.68, .028), (.85, .013), (1, .003)], power=2.15)
    f.mouth([(0, -.011), (.03, -.014), (.065, -.02), (.1, -.031)], r=.006, low=1.2, front=.002); f.eye(.088, .027, .0125, '#b59a4a', pupil=.0, slit=(.9, .16), white='#5a4a24', sink=.5, brow=.35); f.slits = [(.168 + .0135 * i, 1.5 + .02 * i, 2.1 - .07 * i, .008) for i in range(5)]
    saddles = [.13, .25, .37, .5, .61, .72, .83, .94]
    def skin_(p):
        s = .5 - p[..., 1]; w = fbm(p, 8, 5) - .5; c = np.broadcast_to(hexc('#8a6742'), p.shape) * (.8 + .4 * fbm(p, 10, 2))[..., None]; sad = np.max([1 - sstep(.01, .045, np.abs(s - x + w * .1)) for x in saddles], 0); c = mix(c, hexc('#4a2f1c'), sad * (.35 + .6 * fbm(p, 15, 71))); c = mix(c, hexc('#6b4a2c'), sstep(.5, .62, fbm(p, 18, 33)) * .5)
        c = mix(c, hexc('#1f130c'), (1 - sstep(.2, .3, cells(p, 33, 6))) * .9); return mix(c, hexc('#ead9ae'), (1 - sstep(.13, .22, cells(p, 50, 19))) * .7) * (.88 + .24 * fbm(p, 90, 4))[..., None]
    def fin(p, a, b): return mix(skin_(p), hexc('#d9c08c'), sstep(.92, .98, b) * .5)
    f.fin(.52, .61, 0, [(0, .045), (.3, .07), (.6, .06), (1, .022)], [(0, .05), (.5, .065), (1, .045)], fin, thick=.012, na=24, nb=12, sink=.2); f.fin(.7, .76, 0, [(0, .03), (.3, .045), (.6, .038), (1, .014)], [(0, .035), (.5, .045), (1, .035)], fin, thick=.009, na=20, sink=.2)
    f.fin(.205, .33, 1.95, [(0, .11), (.2, .15), (.5, .152), (.8, .1), (1, .045)], [(0, .06), (.4, .085), (1, .05)], fin, mirror=True, out=1.85, thick=.014, na=28, nb=12, sink=.3); f.fin(.47, .55, 2.4, [(0, .06), (.3, .075), (.7, .06), (1, .025)], [(0, .035), (1, .05)], fin, mirror=True, out=2.05, thick=.01, na=20); f.fin(.67, .75, PI, [(0, .035), (.35, .055), (.7, .042), (1, .015)], [(0, .035), (1, .045)], fin, thick=.009, na=20)
    f.fin(.8, 1., 0, [(0, .008), (.4, .03), (.8, .045), (1, .035)], [(0, .01), (.6, .03), (1, .035)], fin, thick=.008, na=30); f.fin(.8, 1., PI, [(0, .02), (.15, .066), (.3, .072), (.55, .04), (.7, .034), (.88, .052), (1, .036)], [(0, .02), (.3, .045), (.7, .025), (1, .03)], fin, thick=.008, na=36)
    def coat(p, s, a, k, n): c = mix(np.broadcast_to(hexc('#d8c39a'), p.shape), skin_(p), sstep(-.95, -.4, k + (fbm(p, 9, 8) - .5) * .4)); return mix(c, hexc('#1a100a'), (1 - sstep(.0035, .006, np.hypot(s - .122, p[..., 2] - .02))) * .9)
    return f.build(coat, scales=None, rough=.5, grain=.5, voxel=.0034)


@life('bat-ray', 'x')
def _():
    # Myliobatis californica: a thick head that stands out in front of long, pointed wings, eyes on its sides, and a whip of a tail with a sting.
    b = Body(); m = b.hard
    lead = [(0, .2), (.06, .195), (.1, .165), (.2, .09), (.32, .012), (.43, -.06), (.48, -.1), (.5, -.128)]; trail = [(0, -.25), (.05, -.25), (.1, -.225), (.2, -.17), (.32, -.13), (.43, -.125), (.48, -.135), (.5, -.142)]
    sheet(b, (-.5, .5), lead, trail, [(0, .058), (.06, .054), (.12, .038), (.22, .02), (.35, .0105), (.45, .006), (.5, .0035)], [(0, 0), (.2, .0), (.5, .012)], tag='wing', nv=180, nu=40)
    b.loft([(0, .315, -.004), (0, .285, .006), (0, .24, .014), (0, .16, .016), (0, .04, .014), (0, -.12, .008), (0, -.25, .0)], [(0, .03), (.05, .06), (.14, .078), (.3, .09), (.5, .085), (.8, .05), (1, .018)], [(0, .016), (.05, .031), (.14, .045), (.3, .056), (.5, .055), (.8, .034), (1, .016)], tag='head', nv=90, nu=44, power=2.2)
    b.loft([(-.068, .262, -.018), (-.04, .3, -.02), (0, .322, -.02), (.04, .3, -.02), (.068, .262, -.018)], .022, .012, tag='snout', nv=40)  # the soft shovel under its snout
    b.loft([(0, -.2, .006), (0, -.34, .006), (0, -.6, .002), (0, -.98, -.004)], [(0, .024), (.15, .0125), (.5, .0062), (1, .0025)], tag='tail', nv=90, nu=16)
    dark = lambda p, a, b_: hexc('#2b2823') * (.75 + .5 * fbm(p, 30, 3))[..., None]
    m.foil(lambda a: np.array([0, -.29 - .055 * a, .012]), (0, -.3, 1), [(0, .02), (.4, .036), (1, .008)], [(0, .02), (1, .035)], dark, .006, na=18, nb=8, share=.02)
    m.tube([(0, -.345, .016), (0, -.4, .024), (0, -.455, .022)], [(0, .0045), (.6, .0032), (1, .0004)], plain('#b9a988', '#7d6c50', 60), nu=8, nv=12, share=.02, flat=.5)
    for sg in (1, -1):
        m.foil(lambda a, sg=sg: np.array([sg * (.018 + .05 * a), -.225 - .01 * (1 - a), .0]), (sg * .25, -1, 0), [(0, .07), (.5, .085), (1, .05)], [(0, 0), (1, 0)], dark, .008, na=16, nb=8, share=.03)
        eye(m, (sg * .0745, .238, .021), .0125, (sg, .2, .25), '#7d6a3c', pupil=.0, slit=(.9, .3), white='#17140f'); b.loft([(sg * .066, .262, .034), (sg * .072, .238, .038), (sg * .076, .205, .034)], [(0, .006), (.5, .009), (1, .005)], tag='brow', nv=24, nu=12)
    def paint(p, n):
        x = np.abs(p[..., 0]); y = p[..., 1]; w = fbm(p, 9, 2) - .5; top = hexc('#3b3226') * (.72 + .56 * fbm(p, 16, 4))[..., None]; top = mix(top, hexc('#5a5140'), sstep(.55, .72, fbm(p, 6, 11)) * .4); top = mix(top, hexc('#1d1a16'), sstep(.3, .5, x) * .4)
        low = np.broadcast_to(hexc('#d8d4c8'), p.shape) * (.9 + .15 * fbm(p, 20, 5))[..., None]; low = mix(low, hexc('#6f675a'), sstep(.28, .5, x + w * .1) * .75); low = mix(low, hexc('#6f675a'), sstep(-.12, -.26, y + .6 * x + w * .08) * .5)
        c = mix(low, top, sstep(-.32, .02, n[..., 2] + w * .2)); under = sstep(-.2, -.5, n[..., 2])
        for i in range(5): c = mix(c, hexc('#3b2c28'), under * np.exp(-((y - (.135 - .032 * i) + .25 * (x - .07)) / .0028)**2) * sstep(.045, .052, x) * (1 - sstep(.078 - .003 * i, .086 - .003 * i, x)) * .85)
        c = mix(c, hexc('#4a2f2c'), under * np.exp(-((y - .232) / .005)**2) * (1 - sstep(.036, .042, x)) * .9); c = mix(c, hexc('#6a4a44'), under * np.exp(-(((y - .25) / .006)**2 + ((x - .034) / .01)**2)) * .8)
        hole = np.hypot((y - .192) / .021, (p[..., 2] - .03) / .0115); return mix(c, hexc('#0c0a09'), (1 - sstep(.75, 1.05, hole)) * (x > .06) * (x < .1))
    return b.build('bat-ray', paint, voxel=.0034, soft=4, relief=lambda p, n: fbm(p, 70, 3) * .3 + fbm(p, 14, 5) * .4, bump=.8, rough=.32)


@life('pacific-angel-shark')
def _():
    # Squatina californica: a shark as flat as a ray. A round head with the mouth right at the front, broad fins that stand free of the head, and two small fins on the tail.
    b = Body(); m = b.hard
    b.loft([(0, .492, .002), (0, .026, .004), (0, -.44, .004)], [(0, .018), (.01, .042), (.03, .067), (.06, .088), (.1, .104), (.2, .112), (.31, .106), (.42, .098), (.53, .08), (.64, .054), (.8, .031), (1, .013)], [(0, .011), (.006, .02), (.015, .03), (.03, .04), (.085, .046), (.185, .042), (.35, .032), (.5, .027), (.65, .021), (1, .01)], tag='body', nv=130, nu=48, power=2.1)
    b.loft([(-.098, .405, -.008), (-.082, .441, -.008), (-.045, .474, -.009), (0, .49, -.009), (.045, .474, -.009), (.082, .441, -.008), (.098, .405, -.008)], .009, .006, tag='lip', nv=50, nu=12); b.loft([(-.092, .402, -.019), (-.077, .435, -.019), (-.043, .466, -.02), (0, .481, -.02), (.043, .466, -.02), (.077, .435, -.019), (.092, .402, -.019)], .009, .0065, tag='lip', nv=50, nu=12)
    for sg in (1, -1):
        sheet(b, (.04, .3), [(0, .34), (.07, .43), (.1, .428), (.13, .405), (.17, .365), (.215, .305), (.26, .235), (.29, .175), (.3, .145)], [(0, .1), (.095, .12), (.115, .15), (.17, .14), (.25, .122), (.29, .118), (.3, .125)], [(0, .036), (.1, .03), (.16, .016), (.25, .0075), (.3, .004)], [(0, -.002), (.15, -.01), (.3, -.014)], tag='fin', side=sg, nv=70)
        sheet(b, (.03, .168), [(0, .1), (.08, .1), (.11, .094), (.14, .068), (.168, .012)], [(0, -.14), (.05, -.14), (.08, -.122), (.12, -.078), (.155, -.03), (.168, -.008)], [(0, .026), (.07, .019), (.12, .01), (.168, .0035)], [(0, -.002), (.1, -.011), (.168, -.014)], tag='fin', side=sg, nv=60)
        c = np.array([sg * .05, .43, .0385]); b.ball(c - [0, 0, .004], (.0125, .015, .008), tag='brow'); eye(m, c + [sg * .003, 0, -.0005], .0075, (sg * .55, .1, .8), '#8c7a4a', pupil=.0, slit=(.8, .28), white='#4a3f28')
        for x, y, l in ((.014, .487, .017), (.032, .48, .013)): m.tube([(sg * x, y, -.003), (sg * x * 1.05, y + .008, -.009), (sg * x * 1.1, y + .007, -.009 - l)], [(0, .0028), (.6, .0024), (1, .001)], plain('#b09c78', '#6b5a40', 60), nu=7, nv=9, share=.008)
    base = hexc('#9a8763')
    def skin_(p):
        w = fbm(p, 6, 2); c = mix(np.broadcast_to(base, p.shape), hexc('#6d5c42'), sstep(.45, .68, w) * .6); c = mix(c, hexc('#bcae8c'), sstep(.58, .72, fbm(p, 9, 14)) * .5); q = cells(p * np.array([1, 1, .3]), 24, 6); c = mix(c, hexc('#6b4427'), np.exp(-((q - .2) / .07)**2) * .6); c = mix(c, hexc('#2e1d12'), (1 - sstep(.1, .17, q)) * .8); c = mix(c, hexc('#4a3322'), (1 - sstep(.16, .28, cells(p * np.array([1, 1, .3]), 47, 9))) * .55); return c * (.8 + .4 * fbm(p, 70, 4))[..., None]
    fin = lambda p, a, b_: mix(skin_(p), hexc('#d3c7ab'), sstep(.86, .98, b_) * .5)
    for y, h in ((-.19, .062), (-.29, .054)): m.foil(lambda a: np.array([0, y - .05 * a, .012]), (0, -.35, 1), [(0, h * .7), (.3, h), (.7, h * .75), (1, h * .25)], [(0, h * .5), (1, h * .7)], fin, .008, na=20, nb=10, share=.03)
    m.foil(lambda a: np.array([0, -.35 - .095 * a, .006]), (0, -.2, 1), [(0, .012), (.5, .04), (.85, .06), (1, .045)], [(0, .02), (.6, .045), (1, .035)], fin, .008, na=24, nb=10, share=.04); m.foil(lambda a: np.array([0, -.35 - .095 * a, .002]), (0, -.2, -1), [(0, .015), (.45, .045), (.8, .055), (1, .035)], [(0, .03), (.6, .06), (1, .03)], fin, .008, na=24, nb=10, share=.04)
    def paint(p, n):
        x = np.abs(p[..., 0]); y, z = p[..., 1], p[..., 2]; c = mix(np.broadcast_to(hexc('#d9cfba'), p.shape) * (.92 + .12 * fbm(p, 14, 3))[..., None], skin_(p), sstep(-.35, 0, n[..., 2]))
        c = mix(c, hexc('#ded3bb'), (1 - sstep(.0, .5, np.abs(n[..., 2]))) * .5 * (x > .12)); c = mix(c, hexc('#2a1c14'), np.exp(-((z + .0143) / .0022)**2) * (y > .484 - 8 * x * x - .014) * (x < .108) * .9)
        d = np.hypot((x - .054 - .006 * np.cos((y - .392) * 90)) / .013, (y - .392) / .0052); return mix(c, hexc('#0f0b08'), (1 - sstep(.75, 1.05, d)) * (n[..., 2] > .2) * .92)
    return b.build('pacific-angel-shark', paint, voxel=.0034, soft=3, relief=lambda p, n: noise(p, 260) * .35 + fbm(p, 60, 3) * .4 + np.exp(-(p[..., 0] / .004)**2) * (n[..., 2] > .4) * (cells(p * np.array([0, 1, 0]), 45, 3) < .3) * .6, bump=1., rough=.6)


# --- the whale -------------------------------------------------------------------------------------------
@life('grey-whale')
def _():
    # Eschrichtius robustus: mottled slate skin with patches of barnacles, a narrow head with an arched mouth, a few folds under its throat, no fin on its back but a low hump and a row of knuckles.
    top = [(0, -.03), (.012, -.018), (.05, .002), (.1, .022), (.15, .04), (.175, .046), (.2, .044), (.27, .062), (.38, .078), (.5, .076), (.62, .06), (.76, .036), (.88, .02), (1, .011)]; low = [(0, -.05), (.015, -.066), (.05, -.082), (.11, -.095), (.2, -.102), (.32, -.105), (.46, -.098), (.6, -.072), (.75, -.042), (.88, -.02), (1, -.01)]
    wide = [(0, .014), (.012, .026), (.05, .043), (.1, .056), (.17, .07), (.27, .087), (.4, .092), (.54, .077), (.7, .046), (.85, .02), (.95, .0115), (1, .009)]
    f = Fish('grey-whale', top, low, wide, power=2.1); b = f.b; m = f.m; body = b.pieces[0]; b.joint('fluke', (0, -.435, 0), (1, 0, 0), amp=.34, phase=-2.2, bias=.02)
    body['move'] = [(.9, .97, 'fluke')]; f.mouth([(0, -.041), (.03, -.034), (.075, -.024), (.12, -.026), (.158, -.043), (.176, -.056)], r=.0062, low=1.35, front=.001); f.eye(.19, -.05, .0052, '#3a2c1e', pupil=.6, white='#1c1a18', sink=.3, brow=.7)
    sheet(b, (-.128, .128), [(0, -.44), (.02, -.45), (.06, -.462), (.1, -.488), (.128, -.52)], [(0, -.512), (.012, -.527), (.035, -.545), (.075, -.547), (.11, -.537), (.128, -.526)], [(0, .011), (.02, .0095), (.06, .0065), (.11, .0042), (.128, .0032)], move=[(-2, -1, 'fluke')], tag='fluke', nv=120)
    for i in range(10): s = .665 + .0305 * i; q = m.surf(s, 0); b.ball(q - [0, 0, .003 + .0002 * i], (.0075 - .00025 * i, .0115 if i else .026, .0088 - .00035 * i if i else .0125), tag='knuckle')
    for sg in (1, -1):
        s = f'{sg}'; root = np.array([sg * .07, .5 - .3, -.062]); out = np.array([sg * .62, -.62, -.48]); out /= np.linalg.norm(out); b.joint('arm' + s, root, (0, sg * 1., .25), amp=.13, bias=sg * .02, phase=.6); b.joint('hand' + s, root + out * .075, (.2, sg, .2), 'arm' + s, amp=.12, phase=-.2)
        b.loft([root - out * .04, root + out * .03, root + out * .085 + [0, -.002, 0], root + out * .158 + [0, -.014, .004]], [(0, .022), (.25, .027), (.55, .033), (.8, .023), (1, .004)], [(0, .018), (.25, .013), (.6, .008), (1, .003)], move=[(.25, .42, 'arm' + s), (.55, .78, 'hand' + s)], up=(sg * .45, -.1, 1), tag='flipper')
        b.loft([(sg * .008, .5 - .17, .043), (sg * .0055, .5 - .15, .041)], .0045, tag='nostril', nv=12, nu=10)
    g = np.random.default_rng(3); patches = [(.03, .5, .02), (.06, .2, .03), (.085, .75, .022), (.12, .35, .028), (.15, .95, .02), (.05, 2.55, .024), (.12, 2.2, .026), (.215, .55, .024), (.3, .25, .026), (.33, 1.0, .02), (.43, .5, .022), (.55, .15, .024), (.27, 1.75, .02)]; spots = []
    for i, (s, a, r) in enumerate(patches):
        for sg in ((1, -1) if i % 3 else (1 if i % 2 else -1,)):
            q = m.surf(s, a * (1 if sg > 0 else .86)) * [sg, 1, 1]; spots.append((q, r))
            for _ in range(5):
                o = g.normal(0, r * .34, 2); s2, a2 = s + o[0], a * (1 if sg > 0 else .86) + o[1] / max(.03, float(curve(wide, np.array([s]))[0])); p = m.surf(s2, a2) * [sg, 1, 1]; away = p - np.array([0, p[1], float(curve(f.C, np.array([s2]))[0])]); away /= np.linalg.norm(away); e = g.uniform(.0028, .0046)
                m.tube([p - away * .002, p + away * e * .55, p + away * e * .8], [(0, e), (.7, e * .72), (1, e * .3)], lambda p, u, v: mix(np.broadcast_to(hexc('#d9d3bd'), p.shape), hexc('#6d6350'), sstep(.75, .95, u)) * (.8 + .35 * np.abs(np.sin(v * 6 * PI)))[..., None], nu=8, nv=5, share=.003)
    def coat(p, s, a, k, n):
        q = p * np.array([1, .6, 1]); w = fbm(p, 8, 2) - .5; c = mix(np.broadcast_to(hexc('#4c5152'), p.shape), hexc('#313537'), sstep(.42, .62, fbm(q, 9, 7))); c = mix(c, hexc('#737b7d'), sstep(.52, .68, fbm(q, 34, 9)) * .7); c = mix(c, hexc('#a2a8a6'), sstep(.6, .7, fbm(q, 72, 19)) * .75)
        ring = cells(q, 22, 25); c = mix(c, hexc('#b4b9b6'), np.exp(-((ring - .2) / .05)**2) * .55); c = mix(c, hexc('#d3d5cf'), (1 - sstep(.08, .17, cells(q, 36, 29))) * .75)
        near = np.min([np.linalg.norm(p - o, axis=-1) / r for o, r in spots], 0); crust = 1 - sstep(.55, 1.05, near + (fbm(p, 70, 5) - .5) * .9); c = mix(c, hexc('#b8b096'), crust * .7); c = mix(c, hexc('#c07a35'), np.exp(-((near - .95 + w * .3) / .16)**2) * sstep(.5, .62, fbm(p, 90, 41)) * .75)
        c = mix(c, hexc('#9ea5a5'), sstep(.45, .6, fbm(q, 30, 51)) * .3 * (s < .22)); g_ = np.zeros(s.shape)
        for x0 in (0., .017, .036): g_ = np.maximum(g_, np.exp(-((np.abs(p[..., 0]) - x0) / .0022)**2) * sstep(.05, .08, s) * (1 - sstep(.2, .24, s)) * (n[..., 2] < -.2))
        return mix(c, hexc('#15181a'), np.maximum(g_ * .8, (1 - sstep(.002, .004, np.hypot(np.abs(p[..., 0]) - .0065 - (s - .15) * .1, 0))) * (s > .15) * (s < .172) * (n[..., 2] > .5) * .9))
    return f.build(coat, scales=None, rough=.55, grain=.8, voxel=.003, fold='#101213')


# --- animals without bones --------------------------------------------------------------------------------
@life('opalescent-squid')
def _():
    # Doryteuthis opalescens: a slim, pearly body with a triangular fin on each side of its pointed end, large eyes, eight short arms and two longer tentacles.
    b = Body(); m = b.hard
    b.loft([(0, .5, 0), (0, .3, .001), (0, .1, 0), (0, -.055, 0)], [(0, .003), (.08, .014), (.25, .036), (.5, .054), (.75, .058), (.93, .054), (1, .048)], tag='mantle', nv=110, nu=44); b.loft([(0, -.04, 0), (0, -.09, .001), (0, -.15, 0), (0, -.18, 0)], [(0, .034), (.4, .043), (.75, .036), (1, .02)], [(0, .032), (.4, .036), (.75, .03), (1, .02)], tag='head', nv=40, nu=32)
    b.loft([(0, -.03, -.04), (0, -.075, -.045), (0, -.105, -.044)], [(0, .02), (1, .0125)], tag='head', nv=20, nu=18)
    for sg in (1, -1): sheet(b, (0, .135), [(0, .492), (.03, .47), (.08, .408), (.115, .362), (.13, .33), (.135, .31)], [(0, .19), (.04, .2), (.09, .23), (.12, .262), (.13, .28), (.135, .3)], [(0, .008), (.06, .0052), (.135, .0028)], tag='fin', side=sg, nv=50, nu=22); eye(m, (sg * .032, -.093, .003), .0205, (sg, 0, .05), '#aab7b0', pupil=.62, white='#8a8f98')
    for i in range(8):
        a = 2 * PI * (i + .5) / 8; d = np.array([math.sin(a), 0, math.cos(a)]); long = (.225, .26, .27, .24)[min(i, 7 - i)]
        b.loft([d * .017 + [0, -.16, 0], d * .029 + [0, -.2, 0], d * .034 + [0, -.2 - long * .5, -.004], d * (.024 + .008 * (i % 3)) + [0, -.18 - long, -.01 * (i % 2)]], [(0, .0125), (.4, .0095), (.8, .0055), (1, .0022)], tag='arm', nv=50, nu=14)
    for sg in (1, -1): b.loft([(sg * .012, -.17, -.004), (sg * .013, -.3, -.006), (sg * .012, -.41, -.01), (sg * .016, -.5, -.016)], [(0, .0062), (.65, .0042), (.8, .0085), (.92, .0075), (1, .002)], tag='arm', nv=70, nu=14)
    def paint(p, n):
        y = p[..., 1]; w = fbm(p, 7, 2) - .5; up = sstep(-.75, .5, n[..., 2] + w * .5); c = mix(np.broadcast_to(hexc('#b9b2ad'), p.shape), hexc('#a68877'), up); c = mix(c, hexc('#83a89c'), sstep(.52, .66, fbm(p * np.array([1, .5, 1]), 11, 8)) * .5); c = mix(c, hexc('#a383a8'), sstep(.52, .66, fbm(p * np.array([1, .5, 1]), 11, 28)) * .45)
        d1, d2 = cells(p, 52, 6), cells(p, 100, 9); c = mix(c, hexc('#7a2a16'), (1 - sstep(.18, .3, d1)) * (.35 + .6 * up)); c = mix(c, hexc('#6b2d19'), (1 - sstep(.24, .38, d2)) * (.15 + .55 * up)); f, _ = b.near(p, 'fin'); c = mix(c, hexc('#b5a9a8'), (1 - sstep(1., 1.4, f)) * .45 * (np.abs(p[..., 0]) > .035)); return mix(c, hexc('#8a4a34'), np.exp(-((y + .05) / .006)**2) * .5 * up)
    return b.build('opalescent-squid', paint, voxel=.0027, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .25, bump=.4, rough=.22)


@life('california-spiny-lobster')
def _():
    # Panulirus interruptus: brick red, with no claws. Two horns over the eyes, a spiny shell, very thick, long antennae, and pale stripes along ten thin legs.
    b = Body(); m = b.hard; g = np.random.default_rng(4)
    b.loft([(0, .115, .014), (0, .08, .018), (0, -.02, .024), (0, -.13, .024), (0, -.175, .02)], [(0, .036), (.12, .048), (.45, .062), (.8, .064), (1, .055)], [(0, .026), (.12, .036), (.45, .052), (.8, .053), (1, .045)], tag='shell', nv=80, nu=44, power=2.3)
    for i in range(6):  # the plates of the tail overlap like tiles
        y, k = -.165 - .044 * i, i / 5; z = .022 - .016 * k**2; w = .061 - .017 * k; b.loft([(0, y + .012, z), (0, y - .02, z - .001), (0, y - .047, z - .003)], [(0, w * .86), (.6, w), (1, w * 1.03)], [(0, (w - .01) * .86), (.6, w - .01), (1, (w - .01) * 1.04)], tag='tail', nv=22, nu=40, power=2.2)
    shell = lambda p, a, b_: hexc('#743020') * (.7 + .6 * fbm(p, 50, 3))[..., None]
    def spine(q, d, l, r, c='#c9682f'): d = np.array(d, float); d /= np.linalg.norm(d); m.tube([q - d * l * .2, q + d * l * .5, q + d * l + np.array([0, l * .15, 0])], [(0, r), (.5, r * .62), (1, r * .08)], lambda p, a, b_: mix(np.broadcast_to(hexc('#8a3a22'), p.shape), hexc(c), sstep(.3, .9, a)), nu=7, nv=6, share=.004)
    for sg in (1, -1):
        spine(np.array([sg * .019, .108, .045]), (sg * .28, 1, .75), .048, .0092); spine(np.array([sg * .043, .098, .02]), (sg * .7, 1, .2), .026, .006)
        for x, zz, n in ((.018, .068, 5), (.038, .058, 5), (.057, .036, 4)):
            for j in range(n): y = .06 - .044 * j - .01 * (x > .03); spine(np.array([sg * x, y, zz + (.004 if 0 < j < 4 else -.004)]), (sg * x * 9, .75, .75), .0155, .0045)
        for i in range(6): y = -.198 - .044 * i; w = .06 - .016 * i / 5; spine(np.array([sg * w, y, -.002 - .004 * i / 5]), (sg * .6, -.7, -.7), .024, .009, '#b8562c')
        b.loft([(sg * .024, .1, .036), (sg * .032, .118, .042)], .008, tag='shell', nv=12, nu=12); eye(m, (sg * .035, .122, .043), .0115, (sg * .6, .6, .4), '#1c1410', pupil=.3, white='#120d0b', share=.02)
        # The antennae: three stout, spiny joints, and a stiff whip.
        s = f'{sg}'; b.joint('feel' + s, (sg * .03, .11, .02), (0, .2, 1), amp=.07, phase=sg * .9, rest=sg * .05); b.loft([(sg * .026, .095, .012), (sg * .034, .135, .02), (sg * .046, .165, .032), (sg * .058, .196, .046)], [(0, .0165), (.45, .0175), (.5, .0145), (.75, .0155), (.8, .012), (1, .0105)], move=[(.1, .25, 'feel' + s)], tag='horn', nv=50, nu=18)
        n0 = len(m.parts); band = lambda p, a, b_: mix(hexc('#743020') * (.75 + .5 * fbm(p, 60, 3))[..., None], hexc('#c0703a'), .45 * (np.sin(a * 150) > .2)); m.tube([(sg * .056, .19, .044), (sg * .09, .27, .085), (sg * .155, .385, .115), (sg * .24, .5, .11)], [(0, .0112), (.4, .0082), (1, .0014)], band, nu=10, nv=60, share=.06)
        for q, d in (((sg * .046, .15, .046), (sg * .1, .7, .8)), ((sg * .056, .182, .056), (sg * .2, .7, .8)), ((sg * .062, .17, .026), (sg, .5, 0))): spine(np.array(q), d, .02, .0045)
        for dx, dz in ((.02, .01), (-.004, .03)): m.tube([(sg * .012, .11, .02), (sg * .016, .16, .03), (sg * (.024 + dx * .5), .2, .045 + dz * .4), (sg * (.026 + dx), .255, .055 + dz)], [(0, .0034), (.4, .0022), (1, .0006)], plain('#a5532c', '#6d2a1a', 60), nu=6, nv=18, share=.012)
        moves(m, len(m.parts) - n0, b.joints, 'feel' + s)
        swing = lambda k0, a: [a * (1 - 2 * ((k / 12 + k0) % 1) / .65) if (k / 12 + k0) % 1 < .65 else a * (-1 + 2 * (((k / 12 + k0) % 1) - .65) / .35) for k in range(12)]; lift = lambda k0, a: [a * math.sin(PI * (((k / 12 + k0) % 1) - .65) / .35) if (k / 12 + k0) % 1 >= .65 else 0 for k in range(12)]
        for i in range(5):
            y = .062 - .046 * i; f = (.62, .32, .02, -.3, -.62)[i]; long = (.94, 1.02, 1.05, 1., .9)[i]; k0 = (i * .4 + (.5 if sg < 0 else 0)) % 1; r = np.array([sg * .042, y, -.012]); out = np.array([sg * math.cos(f), math.sin(f), 0]) * long; h, l = f'hip{i}{s}', f'lift{i}{s}'
            b.joint(h, r, (0, 0, sg), keys=swing(k0, .2)); b.joint(l, r + out * .012, np.cross(out, [0, 0, 1]), h, keys=lift(k0, .24))
            b.loft([r - out * .012, r + out * .026 + [0, 0, .006], r + out * .1 + [0, 0, .045], r + out * .118 + [0, 0, .044], r + out * .172 + [0, 0, -.006], r + out * .2 + [0, 0, -.066]], [(0, .0088), (.25, .0082), (.5, .0068), (.62, .0074), (.8, .0052), (1, .002)], move=[(.06, .16, l)], tag='leg', nv=60, nu=14)
    n0 = len(m.parts); fan = lambda p, a, b_: mix(hexc('#8a3823') * (.7 + .5 * fbm(p, 40, 3))[..., None], hexc('#c97a45'), sstep(.62, .95, b_)) * (.75 + .25 * np.abs(np.sin(a * 34))**.5)[..., None]
    for a, l, w in ((0, .088, .022), (.36, .09, .021), (.78, .084, .021), (-.36, .09, .021), (-.78, .084, .021)):  # the tail fan
        d = np.array([math.sin(a), -math.cos(a), -.12 - .1 * abs(a)]); side = np.array([math.cos(a), math.sin(a), 0]); c = np.array([math.sin(a) * .02, -.418, -.004]); m.foil(lambda t, c=c, side=side, w=w: c + side * (t - .5) * w * 1.2, lambda t, d=d, side=side: d + side * (t - .5) * .55, [(0, l * .86), (.25, l), (.75, l), (1, l * .86)], [(0, 0), (1, 0)], fan, .004, na=16, nb=10, share=.03)
    def paint(p, n):
        w = fbm(p, 11, 2) - .5; c = mix(np.broadcast_to(hexc('#743020'), p.shape), hexc('#4e1a14'), sstep(.45, .65, fbm(p, 17, 5)) * .7); c = mix(c, hexc('#b86a3c'), (1 - sstep(.16, .3, cells(p, 60, 7))) * .55); c = mix(c, hexc('#c79a72'), sstep(-.35, -.8, n[..., 2]) * .7 * (np.abs(p[..., 0]) < .06))
        d, t = b.near(p, 'leg'); on = 1 - sstep(1.15, 1.7, d); up = np.abs(n[..., 2]); leg = mix(np.broadcast_to(hexc('#6d2618'), p.shape), hexc('#d98a45'), np.exp(-((up - .45) / .22)**2) * .95); c = mix(c, leg, on * (np.abs(p[..., 0]) > .05)); y = p[..., 1]
        seam = np.exp(-(((-.165 - y) / .044 % 1 - .16) / .07)**2) * (y < -.17) * (y > -.42) * (np.abs(p[..., 0]) < .062); groove = np.exp(-((y + .045 + 2.2 * p[..., 0]**2 * 6) / .0035)**2) * (n[..., 2] > .1) * (np.abs(p[..., 0]) < .06) * (p[..., 2] > .03); return mix(c, hexc('#2b0f0b'), np.clip(seam * .6 + groove * .7, 0, 1)) * (.88 + .24 * fbm(p, 34, 2, 2))[..., None]
    return b.build('california-spiny-lobster', paint, voxel=.0029, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p, 60, 3), .6)) * .8, bump=.7, rough=.45)


@life('red-abalone')
def _():
    # Haliotis rufescens: a low, ear-shaped, brick-red shell with uneven ribs, three or four raised holes near one edge, and black feelers all round its foot.
    m = Model(); g = np.random.default_rng(6); nu, nv = 150, 80; t = np.linspace(0, 2 * PI, nu); v = np.linspace(0, 1, nv); tip = np.array([.13, -.27])
    def rim(a): return np.stack([.365 * np.sin(a) * (1 + .04 * np.cos(a)), .5 * np.cos(a)], -1) * (1 + .008 * np.sin(a * 9 + 1) + .005 * np.sin(a * 23))[..., None]
    def place(a, k):
        e = rim(a); q = tip + (e - tip) * k[..., None]; h = .215 * np.sqrt(np.clip(1 - k**2.6, 0, 1)) * (1 - .32 * np.clip((q[..., 1] + .27) / .77, 0, 1)); s = np.hypot(q[..., 0] - tip[0], q[..., 1] - tip[1]); turn = np.arctan2(q[..., 0] - tip[0], q[..., 1] - tip[1])
        h = h + .02 * np.exp(-(s / .07)**2) + .008 * np.sin(turn - s * 48) * np.exp(-(s / .13)**2) + .0045 * np.sin(k * 46 + .8 * np.sin(a * 3)) * sstep(.12, .4, k) + .012 * (fbm(np.stack([q[..., 0], q[..., 1], q[..., 0] * 0], -1), 9, 4) - .5) * sstep(.1, .4, k); return np.concatenate([q, (h + .055)[..., None]], -1)
    # The line of holes runs from the point of the shell round its left side to the front edge.
    hole = [(5.02, .56), (5.24, .665), (5.45, .765), (5.65, .855)]; old = [(4.35, .28), (4.6, .37), (4.82, .465)]
    A, V = np.meshgrid(t, v, indexing='ij'); P = place(A, V)
    for a, k in hole + old: c = place(np.array([a]), np.array([k]))[0]; d = np.hypot(P[..., 0] - c[0], P[..., 1] - c[1]); P[..., 2] += (.024 if (a, k) in hole else .012) * np.exp(-(d / .026)**2)
    marks = [place(np.array([a]), np.array([k]))[0] for a, k in hole]
    def shell(p, u, w):
        k = w; q = p * np.array([1, 1, .6]); c = mix(np.broadcast_to(hexc('#74382a'), p.shape), hexc('#4c251d'), sstep(.42, .62, fbm(q, 7, 5))); c = mix(c, hexc('#a5735c'), sstep(.5, .95, np.sin(k * 74 + 7 * fbm(q, 5, 9))) * .4 * sstep(.35, .55, fbm(q, 10, 17))); c = mix(c, hexc('#5f5b3a'), sstep(.46, .62, fbm(q, 8, 12)) * .8); c = mix(c, hexc('#b08088'), sstep(.6, .68, fbm(q, 13, 21)) * .75); c = mix(c, hexc('#d9cfbd'), (1 - sstep(.12, .2, cells(q, 16, 31))) * .8); c = mix(c, hexc('#96301f'), sstep(.965, .99, k + .012 * (fbm(q, 14, 3) - .5)))
        for o in marks: d = np.hypot(p[..., 0] - o[0], p[..., 1] - o[1]); c = mix(c, hexc('#c98a70'), np.exp(-((d - .02) / .006)**2) * .6); c = mix(c, hexc('#0d0808'), 1 - sstep(.0115, .0145, d))
        return c * (.7 + .6 * fbm(p, 42, 3))[..., None]
    m.add(P, shell, 1., lambda p, u, w: fbm(p, 60, 3) * .7 + .5 * np.sin(w * 160 + 4 * fbm(p, 8, 2)) * .5 + (1 - np.minimum(cells(p, 40, 4), .6)) * .5, True)
    # The dark skin and the foot below the shell.
    r = np.linspace(0, 1, 16); body = np.stack([np.concatenate([rim(t) * f, np.full((nu, 1), z)], -1) for f, z in ((.99, .058), (1.0, .05), (1.02, .042), (.99, .032), (.93, .022), (.9, .01), (.84, .0), (.5, 0), (.02, 0))], 1); body[:, 2, :2] *= 1 + .018 * np.sin(t * 46)[:, None]
    m.add(body, lambda p, u, w: mix(hexc('#17120f') * (.7 + .6 * fbm(p, 40, 3))[..., None], hexc('#a88f6c'), sstep(.62, .7, w)), .2, None, True)
    for i in range(58):
        a = 2 * PI * (i + g.uniform(-.3, .3)) / 58; e = rim(np.array([a]))[0]; d = e / np.linalg.norm(e); l = g.uniform(.05, .11) * (1.25 if math.cos(a) > .5 else 1); s = g.uniform(-.4, .4); o = np.array([d[0] - s * d[1], d[1] + s * d[0]]); q = np.array([*(e * .99), .04]); m.tube([q, q + np.array([*(o * l * .55), g.uniform(-.005, .02)]), q + np.array([*(o * l), g.uniform(.005, .06)])], [(0, .0062), (.5, .004), (1, .0007)], plain('#0f0c0b', '#2c2622', 60), nu=6, nv=8, share=.004)
    for sg in (1, -1): m.tube([(sg * .05, .47, .035), (sg * .06, .54, .045), (sg * .085, .6, .07)], [(0, .012), (.6, .008), (1, .001)], plain('#0f0c0b'), nu=8, nv=10, share=.006)
    return m.build('red-abalone', bump_strength=.9, rough=.62)


@life('sunflower-star', 'x')
def _():
    # Pycnopodia helianthoides: the largest star of this coast, soft and many-armed, with small white spines among furry grey-violet skin, and thousands of tube feet.
    b = Body(); m = b.hard; g = np.random.default_rng(8); N = 20; b.loft([(0, 0, .012), (0, 0, .03), (0, 0, .062), (0, 0, .074)], [(0, .008), (.06, .14), (.4, .178), (.85, .125), (1, .012)], up=(0, 1, 0), tag='disc', nv=30, nu=80); arms = []
    for i in range(N):
        a = 2 * PI * (i + .5) / N; d = np.array([math.sin(a), math.cos(a), 0]); side = np.array([d[1], -d[0], 0]); long = (.5 + g.uniform(-.055, .0)) * (1 if i % 7 else .8); bend = g.uniform(-.035, .035); P = [d * .09 + [0, 0, .036], d * .2 + [0, 0, .034], d * (.2 + long) / 2 + side * bend * .5 + [0, 0, .025], d * long * .93 + side * bend + [0, 0, .016], d * long + side * bend * 1.2 + [0, 0, .024]]
        j = b.joint(f'arm{i}', d * .19 + [0, 0, .02], -side, amp=.05, phase=2 * PI * 3 * i / N, bias=.045, rest=0.); b.loft(P, [(0, .02), (.22, .0345), (.55, .029), (.85, .016), (1, .006)], [(0, .024), (.25, .03), (.6, .024), (.9, .012), (1, .005)], move=[(.2, .5, j)], tag='arm', nv=60, nu=18); piece = b.pieces[-1]; arms.append((d, side, piece, j))
        for q in range(12):  # tube feet along both edges, and spines in rows along the top
            k = .22 + .75 * q / 12; n = int(k * 59); c, w, h = piece['C'][n], piece['w'][n], piece['h'][n]; n0 = len(m.parts)
            for sg in (1, -1):
                if (q + (sg > 0)) % 2 or q < 3: e = c + side * sg * w * .8 - [0, 0, h * .4]; o = side * sg * g.uniform(.7, 1.2) + d * g.uniform(-.4, .6); l = .015 * (1.1 - .5 * k); m.tube([e, e + o * l * .7 - [0, 0, .004], np.array([*(e + o * l)[:2], .001])], [(0, .0036), (.7, .0026), (.85, .0026), (1, .0044)], plain('#c98f58', '#c98f58'), nu=4, nv=4, share=.001)
            for x in ((0,) if q % 2 else (-.62, .62))[: 2 if q < 9 else 1]: e = c + side * x * w + [0, 0, h * math.sqrt(1 - x * x) * .95]; m.tube([e, e + np.array([0, 0, .008]) + side * x * .004], [(0, .0036), (1, .0022)], plain('#d9ccc0', '#d9ccc0'), nu=4, nv=3, share=.0012)
            moves(m, len(m.parts) - n0, b.joints, [(.2 * .4, .5 * .4, j)], d, d * .09)
    for i in range(48):
        r = .15 * math.sqrt((i + .5) / 48); a = i * 2.39996; e = np.array([math.sin(a) * r, math.cos(a) * r, .073 - 1.05 * r * r]); m.tube([e, e + [math.sin(a) * .004, math.cos(a) * .004, .0085]], [(0, .003), (1, .0018)], plain('#e6dbce', '#e6dbce'), nu=4, nv=3, share=.0015)
    for q in m.parts: q['bump'] = lambda p, u, v: u * 0.
    def paint(p, n):
        r = np.hypot(p[..., 0], p[..., 1]); w = fbm(p, 9, 2) - .5; c = mix(np.broadcast_to(hexc('#a8502c'), p.shape), hexc('#84604f'), sstep(.06, .3, r + w * .2)); c = mix(c, hexc('#5f5262'), sstep(.24, .5, r + w * .14) * .8); c = mix(c, hexc('#b07a52'), sstep(.53, .7, fbm(p, 15, 5)) * .45); fur = cells(p, 40, 7); c = mix(c, hexc('#a39a9c'), (1 - sstep(.12, .5, fur)) * .6); c = c * (.84 + .3 * fbm(p, 14, 2, 2))[..., None]; return mix(c, hexc('#a98468'), sstep(-.1, -.9, n[..., 2]))
    return b.build('sunflower-star', paint, voxel=.0036, soft=2, relief=lambda p, n: (1 - sstep(.1, .6, cells(p, 40, 7))) * .8 * sstep(-.4, .2, n[..., 2]), bump=.42, rough=.6, faces=(19000, 5000, 1100))


@life('bat-star', 'x')
def _():
    # Patiria miniata: short, broad arms joined by webs, so that it looks like the wings of a bat, and skin tiled with small, rough plates.
    m = Model(); nu, nv = 201, 46; t = np.linspace(0, 2 * PI, nu); wave = np.abs(((t / (2 * PI) * 5) + .5) % 1 - .5) * 2; g = np.random.default_rng(5)
    r = .275 + .225 * (1 - wave)**1.3 + .012 * np.sin(t * 2 + 1); r = np.where(wave < .07, r - (.07 - wave) * .32, r); ridge = np.exp(-(wave / .3)**2); v = np.concatenate([np.linspace(0, 1, 30), np.linspace(.985, 0, 16)]); rows = []
    for i, k in enumerate(v):
        top = i < 30; q = k * r; h = (.078 * (1 - k**2.2)**.75 * (.76 + .24 * ridge * sstep(0, .4, k) + .24 * (1 - sstep(0, .4, k))) + .008) if top else .002 + .012 * np.sin(PI * k) * (1 - ridge); rows.append(np.stack([np.sin(t) * q, np.cos(t) * q, h + .022 * sstep(.8, 1, k) * (1 - sstep(.1, .3, wave)) + .006 * np.sin(t * 5 + 1) * k], -1))
    P = np.stack(rows, 1)
    def paint(p, u, w):
        top = w < 29.5 / 45; q = p * np.array([1, 1, .4]); d = cells(q, 58, 3); c = mix(np.broadcast_to(hexc('#b8441f'), p.shape), hexc('#cf6a2c'), sstep(.4, .6, fbm(q, 9, 4))); c = mix(c, hexc('#7a2a1c'), sstep(.55, .66, fbm(q, 13, 9)) * .8); c = mix(c, hexc('#d9a27a'), sstep(.6, .7, fbm(q, 16, 19)) * .55); c = mix(c, hexc('#e0a070'), (1 - sstep(.15, .4, d)) * .45); c = mix(c, hexc('#4e1a10'), sstep(.52, .78, d) * .7)
        a = np.arctan2(p[..., 0], p[..., 1]); s = np.abs(((a / (2 * PI) * 5) + .5) % 1 - .5) * 2; R = np.hypot(p[..., 0], p[..., 1]); under = mix(np.broadcast_to(hexc('#d9c49c'), p.shape), hexc('#8a6a42'), (1 - sstep(.004, .012, s * R * .63)) * .9); eye_ = np.hypot(p[..., 0] - .035, p[..., 1] + .03); c = mix(c, hexc('#f0dcc0'), 1 - sstep(.006, .009, eye_)); return np.where(top[..., None], c, under * (.85 + .3 * fbm(p, 60, 3))[..., None])
    m.add(P, paint, 1., lambda p, u, w: (1 - np.minimum(cells(p * np.array([1, 1, .4]), 58, 3), .75)) * 1.6 + (1 - np.minimum(cells(p, 120, 5), .6)) * .5, True)
    for i in range(150):  # the small spines that fringe its edge
        k = i / 150 * (nu - 1); e = np.array([np.interp(k, range(nu), P[:, 29, x]) for x in range(3)]); d = e * [1, 1, 0] / np.linalg.norm(e[:2]); m.tube([e - d * .003, e + d * .0075 - [0, 0, .002]], [(0, .0032), (1, .0016)], plain('#d98a55', '#a5482a', 60), nu=5, nv=3, share=.001)
    return m.build('bat-star', bump_strength=1.1, rough=.6)


@life('spanish-shawl')
def _():
    # Flabellinopsis iodinea: a slim violet slug under a shawl of bright orange gills, with two long violet feelers and two deep red horns.
    b = Body(); m = b.hard; g = np.random.default_rng(7); line = [(0, .36, .034), (0, .3, .046), (0, .15, .05), (0, -.05, .046), (0, -.25, .034), (0, -.42, .018), (0, -.5, .008)]
    b.loft(line, [(0, .02), (.06, .036), (.25, .042), (.5, .042), (.75, .03), (.92, .013), (1, .002)], [(0, .018), (.06, .032), (.25, .042), (.5, .04), (.75, .028), (.92, .012), (1, .002)], tag='body', nv=100, nu=32); b.loft([(0, .34, .012), (0, .1, .01), (0, -.2, .008), (0, -.47, .005)], [(0, .03), (.08, .046), (.5, .05), (.85, .026), (1, .004)], .007, tag='foot', nv=80, nu=24)
    violet = lambda p, a, b_: mix(np.broadcast_to(hexc('#6a35a8'), p.shape), hexc('#8f8fd8'), sstep(.35, 1, a))
    for sg in (1, -1):
        b.loft([(sg * .014, .35, .036), (sg * .032, .38, .042), (sg * .075, .42, .06), (sg * .125, .455, .1), (sg * .14, .5, .15)], [(0, .013), (.2, .0105), (.6, .0068), (1, .0018)], tag='feel', nv=50, nu=14)
        m.tube([(sg * .014, .31, .068), (sg * .022, .335, .11), (sg * .035, .365, .155), (sg * .042, .37, .185)], [(0, .008), (.3, .0085), *[(.34 + .034 * i, .0098 if i % 2 else .0078) for i in range(18)], (1, .002)], lambda p, a, b_: mix(np.broadcast_to(hexc('#6a35a8'), p.shape), hexc('#a11d22'), sstep(.25, .38, a)), nu=10, nv=46, share=.03)
        b.loft([(sg * .02, .345, .012), (sg * .036, .356, .011), (sg * .048, .345, .009)], [(0, .012), (1, .004)], .005, tag='foot', nv=20, nu=10)
    def gill(p, a, b_): c = mix(np.broadcast_to(hexc('#c42a0c'), p.shape), hexc('#e2600e'), sstep(.0, .7, a)); return mix(c, hexc('#f0a040'), sstep(.88, 1, a)) * (.85 + .3 * fbm(p, 60, 3))[..., None]
    path = np.array(line)
    for i in range(112):
        k = i // 2 / 55; sg = 1 if i % 2 else -1; y = .27 - .62 * k + g.uniform(-.008, .008); z = float(np.interp(-y, -path[:, 1], path[:, 2])); w = .036 * (1 - .55 * k**2); lean = g.uniform(-.05, 1.0); q = np.array([sg * w * .75, y, z + w * .55]); l = .125 * (1 - .45 * k**1.5) * g.uniform(.75, 1.1) * (.8 if k < .06 else 1); d = np.array([sg * lean, -.35 + g.uniform(-.25, .25), 1.]); d /= np.linalg.norm(d); m.tube([q - d * .012, q + d * l * .45, q + d * l * .85 + [0, -.008, .004], q + d * l + [0, -.014, .008]], [(0, .0055), (.4, .0074), (.8, .0052), (1, .0008)], gill, nu=7, nv=8, share=.006)
    def paint(p, n):
        c = mix(np.broadcast_to(hexc('#5f2b9e'), p.shape), hexc('#8445bd'), sstep(.4, .65, fbm(p, 12, 3))); c = mix(c, hexc('#a886dd'), sstep(.4, .9, np.abs(n[..., 0])) * .25); d, t = b.near(p, 'feel'); c = mix(c, hexc('#8d93dc'), (1 - sstep(1.1, 1.8, d)) * sstep(.25, .9, t)); f, _ = b.near(p, 'foot'); c = mix(c, hexc('#9d7fe0'), (1 - sstep(1., 1.3, f)) * .5); return mix(c, hexc('#8f8be0'), sstep(-.36, -.5, p[..., 1]) * .6) * (.88 + .24 * fbm(p, 80, 5))[..., None]
    return b.build('spanish-shawl', paint, voxel=.0032, soft=3, relief=lambda p, n: fbm(p, 50, 3) * .4, bump=.6, rough=.25)


# --- what grows here -------------------------------------------------------------------------------------
def three(name, make, **k):
    """High, Medium and Low of something with many thin parts. make(m, level) adds the parts for each: fewer and wider ones further away."""
    size, out = lib.TEX, []
    for level in range(3):
        lib.TEX = (1024, 512, 256)[level]; m = Model(); make(m, level); out.append(m.build(name, **k))
    lib.TEX = size; lib.lower.extend(out[1:]); return out[0]


def ribbon(m, path, wide, paint, across, nu=3, nv=14, share=.004, ruffle=0., waves=6, phase=0., cup=0.):
    """A flat blade along a path. across: the way its width runs. ruffle: how far its edges go up and down."""
    path = np.array(path, float); k = np.linspace(0, 1, len(path)); t = np.linspace(0, 1, nv); C = np.stack([curve(list(zip(k, path[:, i])), t) if len(path) > 2 else np.interp(t, k, path[:, i]) for i in range(3)], -1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    A = np.array(across, float) * np.ones((nv, 1)); A = A - T * (A * T).sum(1, keepdims=True); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9; N = np.cross(T, A); w = curve(wide, t); x = np.linspace(-1, 1, nu)
    P = C[None] + x[:, None, None] * A[None] * w[None, :, None] + N[None] * (np.sin(t * waves * PI + phase + (x[:, None] > 0) * 1.3) * np.abs(x)[:, None] * ruffle + cup * x[:, None]**2 * w[None])[..., None]; m.add(P, lambda p, u, v: paint(p, v, u), share, None, False)


@life('giant-green-anemone', 'x')
def _():
    # Anthopleura xanthogrammica: a thick green column with rows of warts, a flat, bare green disc with a slit of a mouth, and short, pointed tentacles round its edge.
    def make(m, lv):
        g = np.random.default_rng(4); nu = (44, 24, 12)[lv]; a = np.linspace(0, 2 * PI, nu); z = np.array([0, .02, .08, .16, .23, .275, .295, .3, .296, .284, .272, .268, .276, .262][: 14]); r = np.array([.3, .285, .262, .262, .285, .32, .325, .31, .27, .2, .12, .06, .035, .002]); keep = range(14) if lv < 2 else (0, 2, 4, 6, 8, 10, 13); r, z = r[list(keep)], z[list(keep)]
        P = np.stack([np.sin(a)[:, None] * r, np.cos(a)[:, None] * r * .94, np.broadcast_to(z, (nu, len(z)))], -1)
        def skin_(p, u, v):
            R = np.hypot(p[..., 0], p[..., 1] / .94); th = np.arctan2(p[..., 0], p[..., 1]); top = sstep(.27, .285, p[..., 2]) + (R < .24) * (p[..., 2] > .25); top = np.clip(top, 0, 1); side = mix(np.broadcast_to(hexc('#4a5a2c'), p.shape), hexc('#2f3f22'), sstep(.45, .65, fbm(p, 14, 3))); side = mix(side, hexc('#8b9a5a'), (1 - sstep(.2, .4, cells(p, 30, 5))) * .6)
            disc = mix(np.broadcast_to(hexc('#6fae6a'), p.shape), hexc('#4b8a52'), sstep(.5, .9, np.abs(np.sin(th * 24))) * sstep(.05, .1, R) * .6); disc = mix(disc, hexc('#5c7a34'), np.exp(-(R / .06)**2) * .7); disc = mix(disc, hexc('#2a3a1c'), np.exp(-((p[..., 0] / .006)**2 + (p[..., 1] / .034)**2)) * .9); return mix(side, disc, top) * (.85 + .3 * fbm(p, 50, 3))[..., None]
        m.add(P, skin_, 1., lambda p, u, v: (1 - np.minimum(cells(p, 30, 5), .6)) * (p[..., 2] < .26) + fbm(p, 50, 3) * .2, True)
        def tent(p, a, b): c = mix(np.broadcast_to(hexc('#3f8f4e'), p.shape), hexc('#6fb978'), sstep(.1, .7, a)); return mix(c, hexc('#a9b8d0'), sstep(.72, 1, a)) * (.88 + .2 * fbm(p, 60, 3))[..., None]
        for ring, (R, n, up, l) in enumerate((((.2, 20, 1.3, .13), (.235, 26, .95, .16), (.268, 30, .6, .185), (.298, 34, .25, .2), (.315, 34, -.08, .19)), ((.21, 14, 1.2, .14), (.255, 18, .7, .18), (.3, 24, .15, .2)), ((.23, 10, .95, .16), (.3, 14, .12, .2)))[lv]):
            for i in range(n):
                t = 2 * PI * (i + .5 * (ring % 2) + g.uniform(-.2, .2)) / n; d = np.array([math.sin(t), math.cos(t) * .94, 0]); u = up + g.uniform(-.18, .18); q = d * R + [0, 0, .285 + .012 * (up > 0)]; e = l * g.uniform(.85, 1.1); o = d * math.cos(u) + [0, 0, math.sin(u)]; s = np.array([d[1], -d[0], 0]) * g.uniform(-.25, .25)
                m.tube([q, q + o * e * .5 + s * e * .2, q + o * e + s * e * .5 - d * 0 + [0, 0, -.02 + .03 * (up > .5)]], [(0, (.019, .024, .034)[lv]), (.45, (.0165, .021, .029)[lv]), (.85, (.009, .011, .014)[lv]), (1, .002)], tent, nu=(6, 5, 4)[lv], nv=(6, 4, 3)[lv], share=.002)
    return three('giant-green-anemone', make, bump_strength=.9, rough=.35)


kelp_brown = lambda c, d, e: (lambda p, a, b: mix(mix(np.broadcast_to(hexc(c), p.shape), hexc(d), sstep(.1, .9, a)), hexc(e), sstep(.5, .7, fbm(p, 30, 7)) * .45) * (.85 + .3 * fbm(p, 90, 3))[..., None])


def holdfast(m, r, h, n, thick, paint, lv, seed=1):
    """The knot of root-like branches that grips the rock."""
    g = np.random.default_rng(seed)
    for i in range((n, n // 2, max(4, n // 4))[lv]):
        t = i * 2.39996; d = np.array([math.cos(t), math.sin(t), 0]); s = g.uniform(.5, 1); m.tube([[0, 0, h], d * r * s * .5 + [0, 0, h * .75], d * r * s + [0, 0, h * .1], d * r * s * 1.15 + [0, 0, -h * .1]], [(0, thick), (.6, thick * .8), (1, thick * .5)], paint, nu=(6, 4, 3)[lv], nv=(7, 5, 3)[lv], share=.004)


@life('bull-kelp', 'z')
def _():
    # Nereocystis luetkeana: one whip-like stalk from the rock to the surface, which swells into a single round float. All the long strap blades grow from the float.
    def make(m, lv):
        g = np.random.default_rng(3); stem = kelp_brown('#6b5320', '#8f6a28', '#4d3a16'); leaf = kelp_brown('#8a6a22', '#6d6424', '#57491a'); line = [(0, 0, 0), (.012, .004, .15), (-.008, .012, .35), (.01, -.006, .58), (.022, .002, .78), (.03, 0, .9), (.034, 0, .945)]; fat = (1, 1.3, 1.9)[lv]
        m.tube(line, [(0, .0021 * fat), (.45, .0019 * fat), (.75, .0026 * fat), (.93, .0062), (1, .0092)], stem, nu=(9, 6, 4)[lv], nv=(60, 24, 10)[lv], share=.3); c = np.array([.036, 0, .955]); m.ball(c, (.0135, .0135, .0165), kelp_brown('#a8762a', '#b98a3a', '#7d5a20'), nu=(20, 12, 7)[lv], nv=(14, 8, 5)[lv], share=.1); holdfast(m, .017, .012, 26, .0016 * fat, stem, lv)
        n = (46, 22, 11)[lv]
        for i in range(n):  # the blades hang back in the current, in two bunches
            sg = 1 if i % 2 else -1; k = i / (n - 1); t = sg * g.uniform(.15, .95); l = g.uniform(.24, .4) * (1.05 if k < .6 else .7); d = np.array([math.cos(t), math.sin(t), 0]); q = c + np.array([0, sg * .003, .0112]); top = g.uniform(.008, .026); fall = g.uniform(.03, .2); u = d * .5 + np.array([.5, sg * .05, 0])
            m_ = [q, q + d * l * .08 + [0, 0, top], q + u * l * .4 + [0, 0, top * .6 - fall * .15], q + u * l * .75 + [0, sg * .01, -fall * .55], q + u * l + [0, sg * .015, -fall]]; m_ = [np.array([*p[:2], min(p[2], .995)]) for p in m_]
            ribbon(m, m_, [(0, .0008), (.06, .002), (.2, .0062 * fat), (.65, .0068 * fat), (1, .0012)], leaf, (-d[1] * .8, d[0] * .8, g.uniform(-.7, .7)), nu=3 if lv < 1 else 2, nv=(20, 9, 5)[lv], ruffle=.0024 if lv < 1 else 0, waves=g.uniform(9, 14), phase=i, share=.008)
    return three('bull-kelp', make, bump_strength=.4, rough=.35)


@life('feather-boa-kelp', 'z')
def _():
    # Egregia menziesii: long, leathery straps from one holdfast, fringed along both edges with hundreds of small blades and small, long floats.
    def make(m, lv):
        g = np.random.default_rng(11); strap = kelp_brown('#54461a', '#6b5a22', '#372c0f'); leaf = kelp_brown('#5f5420', '#7d6f2c', '#433a14'); fl = kelp_brown('#8d7a30', '#a8923e', '#6b5a20'); holdfast(m, .07, .05, 28, .0065, strap, lv, 5)
        for i in range((9, 7, 5)[lv]):
            t = i * 2.39996 + .4; d = np.array([math.cos(t), math.sin(t), 0]); h = g.uniform(.72, 1.) if i else 1.; out = g.uniform(.12, .34); s = np.array([-d[1], d[0], 0]); P = np.array([[0, 0, .03], d * out * .18 + [0, 0, h * .3], d * out * .45 + s * g.uniform(-.05, .05) + [0, 0, h * .68], d * out * .8 + s * g.uniform(-.08, .08) + [0, 0, h], d * out * 1.25 + s * g.uniform(-.1, .1) + [0, 0, h * g.uniform(.72, .92)]]); w = .0105 * (1, 1.1, 1)[lv]
            face = d * .3 + s; ribbon(m, P, [(0, .005), (.1, w * .8), (.8, w), (1, w * .4)], strap, face, nu=4 if lv < 1 else 2, nv=(40, 16, 6)[lv], cup=.35 if lv < 1 else 0, share=.03)
            if lv == 2: ribbon(m, P, [(0, .005), (.12, .03), (.6, .034), (1, .002)], leaf, face + [0, 0, .2], nu=2, nv=6, share=.03); ribbon(m, P, [(0, .005), (.12, .026), (.6, .028), (1, .002)], leaf, d - s * .3, nu=2, nv=6, share=.03); continue
            k = np.linspace(0, 1, 5); n = (74, 34)[lv]
            for j in range(n):
                v = .05 + .94 * j / n; c = np.array([curve(list(zip(k, P[:, x])), np.array([v, min(1, v + .01)])) for x in range(3)]).T; T = c[1] - c[0]; T /= np.linalg.norm(T) + 1e-9; A = face - T * (face @ T); A /= np.linalg.norm(A)
                for sg in (1, -1):
                    l = g.uniform(.026, .05) * (1.15 if lv else 1); N = np.cross(T, A) * g.uniform(-.7, .7); q = c[0] + A * sg * w * .8; o = A * sg + N + T * g.uniform(-.1, .5)
                    if (j * 7 + (sg > 0) * 3) % 11 == 0: m.tube([q, q + o * .012, q + o * .03, q + o * .036], [(0, .0012), (.35, .0062), (.75, .0058), (1, .001)], fl, nu=(6, 4)[lv], nv=(6, 4)[lv], share=.003)
                    ribbon(m, [q, q + o * l * .5 + T * .003, q + o * l + T * .009], [(0, .0014), (.55, (.0058, .0092)[lv]), (1, .0012)], leaf, T + N * .3, nu=2, nv=(4, 3)[lv], share=.0006)
    return three('feather-boa-kelp', make, bump_strength=.5, rough=.38)


@life('surfgrass', 'z')
def _():
    # Phyllospadix torreyi: a flowering plant and not a seaweed. Thin, wiry, bright green leaves in dense tufts, all combed one way by the waves.
    def make(m, lv):
        g = np.random.default_rng(2); green = lambda p, a, b: mix(mix(np.broadcast_to(hexc('#33501c'), p.shape), hexc('#4f8a2a'), sstep(.05, .45, a)), hexc('#8fb84a'), sstep(.75, 1, a) * .7) * (.72 + .55 * fbm(p, 14, 6))[..., None]; w = (.0052, .0085, .017)[lv]
        for i in range((230, 110, 46)[lv]):
            r = .16 * math.sqrt(g.uniform(0, 1)); t = g.uniform(0, 2 * PI); q = np.array([math.cos(t) * r * 1.3, math.sin(t) * r, 0]); h = g.uniform(.45, 1.) if i else 1.; way = g.normal(0, .28); d = np.array([math.cos(way), math.sin(way), 0]); l = g.uniform(.5, 1.25); s = np.array([-d[1], d[0], 0]) * g.uniform(-.12, .12)
            ribbon(m, [q, q + d * l * .1 + [0, 0, h * .5], q + d * l * .36 + s + [0, 0, h * .92], q + d * l * .72 + s * 1.8 + [0, 0, h * .96], q + d * l + s * 2.4 + [0, 0, h * g.uniform(.62, .9)]], [(0, w * .8), (.7, w), (1, w * .15)], green, (-d[1], d[0], g.uniform(-.8, .8)), nu=2, nv=(10, 7, 4)[lv], share=.004)
        holdfast(m, .2, .035, 18, .012, plain('#4a3a1c', '#2c2210'), lv, 3)
    return three('surfgrass', make, bump_strength=.3, rough=.4)


@life('squid-egg-cluster', 'x')
def _():
    # The eggs of the opalescent squid: a mop of white, jelly-like fingers, each as long as a hand and full of rows of eggs, fixed to the sand by their ends.
    def make(m, lv):
        g = np.random.default_rng(12); n = (124, 78, 34)[lv]
        def jelly(p, a, b): c = mix(np.broadcast_to(hexc('#d9d6cc'), p.shape), hexc('#b9bcb4'), sstep(.45, .7, fbm(p, 12, 3))); c = mix(c, hexc('#f2f0ea'), (1 - sstep(.12, .3, cells(p, 60, 5))) * .7); c = mix(c, hexc('#8f8d78'), (1 - sstep(.0, .2, a)) * .7); return c * (.9 + .15 * np.sin(a * 60)**2)[..., None]
        for i in range(n):
            r = .24 * math.sqrt((i + .5) / n); t = i * 2.39996 + g.uniform(-.2, .2); q = np.array([math.cos(t) * r, math.sin(t) * r * .8, -.01]); lean = .25 + 1.05 * r / .24 + g.uniform(-.25, .25); w = t + g.uniform(-.5, .5); d = np.array([math.cos(w) * math.sin(lean), math.sin(w) * math.sin(lean) * .85, max(.08, math.cos(lean))]); l = g.uniform(.24, .34); e = q + d * l; mid = q + d * l * .5 + [0, 0, .03]; e[2] = max(.03, e[2] - .04 * lean)
            f = (1, 1.12, 1.7)[lv]; m.tube([q, mid, e], [(0, .007 * f), (.2, .0165 * f), (.6, .02 * f), (.87, .0195 * f), (1, (.0085, .006, .003)[lv] * f)], jelly, nu=(7, 5, 4)[lv], nv=(8, 5, 3)[lv], share=.004)
    return three('squid-egg-cluster', make, bump_strength=.35, rough=.2)


@life('sea-palm', 'z')
def _():
    # Postelsia palmaeformis on the only kind of place where it lives: the top of a rock that the waves break on. Each has a thick, hollow
    # trunk that stands by itself in the air, and a crown of grooved, drooping blades. Lower down are mussels, and pink crust under the water.
    def make(m, lv):
        g = np.random.default_rng(9); nu, nv = ((84, 60), (36, 26), (14, 9))[lv]; a = np.linspace(0, 2 * PI, nu); k = np.linspace(0, 1, nv); H = .8
        def rock(a, k): d = np.stack([np.cos(a), np.sin(a), k * 2.2], -1); r = curve([(0, .33), (.2, .29), (.5, .245), (.8, .225), (.9, .2), (.96, .14), (1, .004)], k) * (1 + .5 * (fbm(d, 1.3, 5) - .5) + .3 * (np.minimum(cells(d, 1.7, 8), .8) - .4) + .1 * (fbm(d, 6, 3) - .5)); z = curve([(0, -.02), (.3, .28), (.65, .6), (.85, .755), (.93, .79), (1, H)], k) + .05 * (fbm(d * [1, 1, .4], 2.2, 12) - .5) * sstep(.5, .9, k); return np.stack([np.cos(a) * r, np.sin(a) * r * .86, z], -1)
        def crust(p, u, v):
            z = p[..., 2]; w = fbm(p, 9, 3) - .5; c = mix(np.broadcast_to(hexc('#5d564b'), p.shape), hexc('#35312c'), sstep(.4, .62, fbm(p, 12, 5))); c = mix(c, hexc('#83505f'), sstep(.46, .6, fbm(p, 17, 9)) * (1 - sstep(.4, .62, z + w * .3)) * .7); c = mix(c, hexc('#4a5a2a'), sstep(.5, .62, fbm(p, 13, 19)) * sstep(.2, .5, z) * .7)
            beds = sstep(.46, .56, fbm(p, 7, 29)) * sstep(.56, .66, z + w * .1); d = cells(p, 38, 31); c = mix(c, hexc('#1b2130') * (1.6 - d)[..., None], beds); c = mix(c, hexc('#d9d2c2'), (1 - sstep(.16, .26, cells(p, 60, 41))) * sstep(.55, .7, z) * .7); return c * (.7 + .55 * fbm(p, 40, 4))[..., None]
        m.add(rock(np.broadcast_to(a[:, None], (nu, nv)), np.broadcast_to(k, (nu, nv))), crust, 1., lambda p, u, v: fbm(p, 14, 3) * .8 + (1 - np.minimum(cells(p, 38, 31), .7)) * sstep(.5, .6, p[..., 2]) * .9, True)
        stem = kelp_brown('#5f4c1c', '#786224', '#443512'); leaf = kelp_brown('#5a4d1a', '#7f6f2a', '#3f3612'); n = 13
        for i in range(n):
            r = .165 * math.sqrt((i + .3) / n); t = i * 2.39996; kk = float(np.interp(r / .2, [0, .35, .7, .95], [1, .975, .95, .9])); q = rock(np.array([t]), np.array([kk]))[0]; h = g.uniform(.135, .175) if i else .185; lean = np.array([q[0] * .28 + g.uniform(-.012, .012), q[1] * .28 + g.uniform(-.012, .012), 0]); top = q + lean + [0, 0, h * .8]
            m.tube([q - [0, 0, .008], q + lean * .25 + [0, 0, h * .4], top], [(0, .0088), (.15, .0072), (.8, .0055), (1, .0062)], stem, nu=(9, 6, 4)[lv], nv=(10, 5, 3)[lv], share=.01)
            if lv < 2:
                for j in range((8, 4)[lv]): w = j * 2.4; o = np.array([math.cos(w), math.sin(w), 0]); m.tube([q + [0, 0, .008], q + o * .012 + [0, 0, .0], q + o * .02 - [0, 0, .012]], [(0, .0035), (1, .0016)], stem, nu=4, nv=4, share=.002)
            c = (34, 18, 9)[lv]; f = (1, 1.4, 2.4)[lv]
            for j in range(c):  # the crown: blades that arch out and hang down
                w = j * 2.39996 + i; o = np.array([math.cos(w), math.sin(w), 0]); up = g.uniform(.1, 1.); l = g.uniform(.075, .105); reach = l * (.34 + .16 * (1 - up)); e = top + o * .003
                ribbon(m, [e, e + o * reach * .45 + [0, 0, l * .24 * up + .004], e + o * reach * .9 + [0, 0, l * (.16 * up - .12)], e + o * reach * 1.05 - [0, 0, l * (.62 - .2 * up)]], [(0, .0012), (.25, .003 * f), (.75, .0034 * f), (1, .0006)], leaf, (-o[1], o[0], 0), nu=3 if lv < 1 else 2, nv=(8, 5, 4)[lv], cup=.5 if lv < 1 else 0, share=.0025)
    return three('sea-palm', make, bump_strength=1., rough=.6)

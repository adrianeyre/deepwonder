"""Supporting Life for issue #350. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Grown, Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, eye, moves

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


# --- fish and sharks ------------------------------------------------------------------------------------
class Swim(Body):
    """A fish in one skin. The tables run from the snout (0) to the root of the tail fin, in parts of the whole length:
    the line of the back, the line of the belly, and half the width. Every cross section stands upright, so a steep
    forehead keeps its shape. Rayed fins are `hard`, and the thick fins of a shark are fused with `blade`."""

    def __init__(self, top, bot, wide, end=.84, power=2., nv=140):
        super().__init__(); self.top, self.bot, self.wide, self.end = top, bot, wide, end; self.trunk(top, bot, wide, 0, end, power, nv)

    def slab(self, C, X, Z, w, h, tag=None, move=None, thin=0., power=2., nu=44):
        """A solid piece from its middle line C, half its size w in the direction X, and h in the direction Z. thin: how much
        thinner it is towards -X, as the back edge of a fin is."""
        n = len(C); X = np.broadcast_to(np.array(X, float), (n, 3)); Z = np.broadcast_to(np.array(Z, float), (n, 3)); a = np.linspace(0, 2 * PI, nu, endpoint=False); ex = 2 / power
        x = np.sign(np.sin(a)) * np.abs(np.sin(a))**ex; z = np.sign(np.cos(a)) * np.abs(np.cos(a))**ex * (1 - thin * (.5 - .5 * x)); w = np.maximum(w, 1e-4); h = np.maximum(h, 1e-4)
        P = C[None] + x[:, None, None] * X[None] * w[None, :, None] + z[:, None, None] * Z[None] * h[None, :, None]; v = np.concatenate([P.reshape(-1, 3), [C[0], C[-1]]]); f = []
        for i in range(nu):
            j = (i + 1) % nu; f += [(i * n + k, i * n + k + 1, j * n + k + 1, j * n + k) for k in range(n - 1)] + [(nu * n, i * n, j * n), (nu * n + 1, j * n + n - 1, i * n + n - 1)]
        self.pieces.append(dict(v=v, f=f, C=C, t=np.linspace(0, 1, n), w=w, h=h, X=X, Z=Z, move=move, tag=tag)); return self

    def trunk(self, top, bot, wide, start, end, power=2., nv=140, tag='body', move=None):
        s = start + (end - start) * np.linspace(0, 1, nv)**1.7; a, b, w = curve(top, s), curve(bot, s), curve(wide, s)
        return self.slab(np.stack([0 * s, .5 - s, (a + b) / 2], -1), (1, 0, 0), (0, 0, 1), w, (a - b) / 2, tag, move, power=power)

    def blade(self, foot, tip, lead, trail, thick=.011, chord=(0, 1, 0), tag='fin', nv=44, thin=.3, edge=.0046):
        """A thick fin. lead and trail: how far its front and back edges are from the line foot to tip, in the direction chord."""
        k = np.linspace(0, 1, nv); foot, tip, c = (np.array(q, float) for q in (foot, tip, chord)); a, b = curve(lead, k), curve(trail, k); C = foot + (tip - foot) * k[:, None] + c * ((a + b) / 2)[:, None]
        n = np.cross(tip - foot, c); n /= np.linalg.norm(n); return self.slab(C, c, n, (a - b) / 2, edge + (thick - edge) * (1 - k)**.8, tag, thin=thin)

    def at(self, s): return tuple(float(curve(t, np.array([s]))[0]) for t in (self.top, self.bot, self.wide))

    def side(self, s, z, sg=1, sink=0.):
        """The point on the skin at this place along the body and this height."""
        a, b, w = self.at(s); k = min(abs((z - (a + b) / 2) / ((a - b) / 2)), .998); return np.array([sg * (w * math.sqrt(1 - k * k) - sink), .5 - s, z])

    def frame(self, p):
        """For painting: how far along the body, how high on it (-1 to 1), and half its height there."""
        s = np.clip(.5 - p[..., 1], 0, self.end); a, b = curve(self.top, s), curve(self.bot, s); h = np.maximum((a - b) / 2, 1e-4); return .5 - p[..., 1], (p[..., 2] - (a + b) / 2) / h, h

    def look(self, s, z, r, iris, pupil=.5, rim='#15171a', out=.32, wide=1., spot=None, share=.03):
        """An eye that lies in the head like a lens."""
        self.eyes = (s, z, r)
        for sg in (1, -1):
            c = self.side(s, z, sg); d = .004; u = self.side(s + d, z, sg) - self.side(s - d, z, sg); v = self.side(s, z + d, sg) - self.side(s, z - d, sg); n = np.cross(v, u) * sg; n /= np.linalg.norm(n); n = n * (1 if n[0] * sg > 0 else -1)
            n = n * .8 + np.array([sg, 0, 0]) * .2; n /= np.linalg.norm(n); u = np.cross([0, 0, 1.], n); u /= np.linalg.norm(u); v = np.cross(n, u); o = c - n * r * (.5 - out)
            def paint(p, a, b, o=o, u=u, v=v, n=n, sg=sg):
                q = p - o; x, y = (q @ u) / r / wide, (q @ v) / r; d = np.hypot(x, y); front = q @ n > 0; ang = np.arctan2(y, x)
                col = mix(flat(p, rim), hexc(iris) * (.78 + .34 * noise(np.stack([ang * 3, d * 4, 0 * d], -1), 1.6))[..., None], (1 - sstep(.8, .92, d)) * front)
                if spot: col = mix(col, hexc(spot), (1 - sstep(.12, .2, np.abs(d - pupil - .12))) * front)
                return mix(col, np.array([.012, .012, .016]), (1 - sstep(pupil * .9, pupil * 1.06, d)) * front)
            self.hard.ball((0, 0, 0), r, paint, nu=22, nv=16, share=share); P = self.hard.parts[-1]['P']; self.hard.parts[-1]['P'] = o + P[..., :1] * u * wide + P[..., 1:2] * v + P[..., 2:] * n * .5
        return self

    def rays(self, root, tip, paint, na=34, nb=6, thick=.0034, arch=0., bow=0., count=None, spines=None, edge=.0007):
        """A thin fin with rays. root, tip: the ends of each ray, as functions of a from 0 to 1, or tables of [(a, (x, y, z)), ...]. arch: how
        far the front curves. bow: how far it bends to the side. spines: (up to a, number, depth of the notches between them)."""
        if spines: na = max(na, int(spines[1] / spines[0] * 6) + 1)
        a = np.linspace(0, 1, na); g = lambda t: np.array([t(k) for k in a]) if callable(t) else np.stack([curve([(k, q[i]) for k, q in t], a) for i in range(3)], -1); R, T = g(root), g(tip)
        if spines: f = a / spines[0] * spines[1]; T = T - (T - R) * (spines[2] * ((f % 1))**.8 * (a < spines[0] * .999))[:, None]
        along = np.gradient(R, axis=0); D = T - R; N = np.cross(along, D); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; m = np.median(N, axis=0); N = np.where((N @ m)[:, None] < 0, -N, N); rows = []
        for t, sg in [(t, 1) for t in np.linspace(0, 1, nb)] + [(t, -1) for t in np.linspace(1, 0, nb)]:
            th = (edge + (thick - edge) * (1 - t)**1.2) * np.sqrt(np.clip(np.sin(PI * np.clip(a, .004, .996)), 0, 1)); rows.append(R + D * t + np.array([0, arch * t * (1 - t) * 4, 0]) + N * (sg * th + bow * t * t)[:, None])
        c = count or 18; self.hard.add(np.stack(rows, 0), lambda p, u, v: paint(p, v, 1 - np.abs(u * 2 - 1)), .05, lambda p, u, v: np.abs(np.sin(v * c * PI))**.6 * .7 + fbm(p, 90, 3) * .2); return self

    def back_(self, s0, s1, sign=1, sink=.006):
        """The line along the back (1) or the belly (-1) that a fin stands on."""
        def f(a): s = s0 + (s1 - s0) * a; t, b, _ = self.at(min(s, self.end)); return np.array([0, .5 - s, (t - sink) if sign > 0 else (b + sink)])
        return f

    def median(self, s0, s1, high, back, paint, sign=1, **k):
        """A fin on the back or belly. high, back: how far the end of each ray is above its root and behind it."""
        r = self.back_(s0, s1, sign); return self.rays(r, lambda a: r(a) + np.array([0, -float(curve(back, np.array([a]))[0]), sign * float(curve(high, np.array([a]))[0])]), paint, **k)

    def tail(self, ends, paint, inset=.012, **k):
        """The tail fin. ends: for a from 0 (top) to 1 (bottom), (how far behind the root, how high)."""
        t, b, _ = self.at(self.end); y = .5 - self.end + inset; e = [(a, (0, y - q[0], q[1])) for a, q in ends]; return self.rays(lambda a: np.array([0, y, t * .94 + (b - t) * .94 * a]), e, paint, **{'na': 45, **k})

    def pair(self, s, z, wide, tips, paint, tilt=0., sink=.004, **k):
        """Fins on both sides. wide: the height of the root. tips: [(a, (out, back, up)), ...] from the front ray to the last."""
        for sg in (1, -1):
            r = lambda a, sg=sg: self.side(s + tilt * a, z - wide * a, sg, sink); c = self.side(s, z, sg); self.rays(r, [(a, (c[0] + sg * q[0] * .9, c[1] - q[1] * 1.22, c[2] + q[2] * 1.1)) for a, q in tips], paint, **k)
        return self

    # --- for painting ------------------------------------------------------------------------------------
    def scales(self, s, v, start, long, high, slant=0.):
        """0 at the edge of each scale to 1 on it, and how far back on the scale each point is. long, high: how many there are."""
        a = (s - start) * long / (self.end - start) + slant * v; b = np.arcsin(np.clip(v, -1, 1)) / PI * high; best = np.zeros(s.shape); back = best.copy()
        for r in (np.floor(a), np.floor(a) - 1):  # the scale in front lies over the one behind
            y = a - r; x = (b + .5 * (r % 2)) % 1 - .5; d = np.hypot(y / 1.62, x / .6); on = d < 1; best = np.where(on, 1 - d, best); back = np.where(on, y / 1.62, back)
        return best, back

    @staticmethod
    def cover(s, v, at, bulge=.03, mid=-.15, span=.95):
        """How far behind the edge of the gill cover each point is."""
        return s - (at - bulge * ((v - mid) / span)**2)

    @staticmethod
    def line(s, z, pts, w):
        """1 on a line through these places (s, z), and 0 beside it."""
        k = [q[0] for q in pts]; return (1 - sstep(w * .4, w, np.abs(z - curve(pts, s)))) * sstep(min(k) - w, min(k), s) * (1 - sstep(max(k), max(k) + w, s))


def web(inner, outer=None, rim=None, rays=16, at=.88, start=.1, dark=.34, clear=0.):
    """Soft rays with thin skin between them, and an edge of another colour."""
    A = hexc(inner); B = hexc(outer) if outer else A
    def f(p, a, b):
        r = np.abs(np.sin((a + .0015 * np.sin(b * 8)) * rays * PI)); c = mix(np.broadcast_to(A, p.shape), B, sstep(start, .85, b + (fbm(p, 16, 3) - .5) * .25)); c = c * (1 - dark + dark * 1.25 * r**.5)[..., None] * (.9 + .2 * fbm(p, 60, 4))[..., None]
        return mix(c, hexc(rim), sstep(at, min(at + .07, .999), b)) if rim else c
    return f


def grain(p, by=.12, scale=48, seed=5): return (1 - by + 2 * by * fbm(p, scale, seed))[..., None]


def bony(name, F, coat, start, scales, gill=.0024, mouth=None, bulge=.03, mid=-.15, bump=.9, rough=.38, deep=1., head=.9, extra=None):
    """Builds a bony fish. coat(p, s, v, z, e, y, body) gives its colours: e and y are the place on a scale. mouth: a line of (s, z), and its width."""
    def parts(p):
        s, v, h = F.frame(p); e, y = F.scales(s, v, start, *scales); g = F.cover(s, v, start, bulge, mid); return s, v, p[..., 2], e, y, g, sstep(-.004, .004, g)
    def lines(s, v, z, g):
        o = np.exp(-(g / gill)**2) * sstep(-.98, -.85, v) * (1 - sstep(.42, .62, v)); return o, F.line(s, z, *mouth) if mouth else 0 * s
    def paint(p, n):
        s, v, z, e, y, g, body = parts(p); c = coat(p, s, v, z, e, y, body); o, m = lines(s, v, z, g); c = c * (1 - .42 * o * deep * (.6 + .8 * noise(p, 40, 9)))[..., None]; c = c * (1 - .3 * deep * sstep(0, .002, g) * (1 - sstep(.002, .02, g)) * sstep(-.95, -.7, v) * (1 - sstep(.5, .75, v)))[..., None]; c = mix(c, hexc('#2a1a18'), m * .85)
        # The plates of the head: a second edge in front of the gill cover, and a nostril in front of the eye.
        es, ez, er = F.eyes; q = s - (start * .76 - bulge * .9 * ((v + .25) / .6)**2); on = sstep(-.95, -.8, v) * (1 - sstep(-.1, .1, v)) * deep; c = c * (1 - (.3 * np.exp(-(q / .0022)**2) + .1 * sstep(0, .002, q) * (1 - sstep(.0, .03, q))) * on)[..., None]
        c = c * (1 - (1 - body) * deep * .2 * (fbm(p, 24, 31) - .3))[..., None]; c = c * (1 - .7 * (1 - sstep(.5, 1., np.hypot(s - es + er * 1.75, z - ez - er * .3) / (er * .2))))[..., None]
        d = np.hypot(s - es, z - ez) / er; return c * (1 - .4 * (1 - sstep(1., 1.35, d)))[..., None]
    def relief(p, n):
        s, v, z, e, y, g, body = parts(p); o, m = lines(s, v, z, g); r = (sstep(0, .14, e) * .5 + y * .45) * body + (1 - body) * (head + .3 * np.minimum(cells(p, 95), .6)) + fbm(p, 70, 3) * .14 - o * .7 - m * .8
        q = s - (start * .76 - bulge * .9 * ((v + .25) / .6)**2); r = r - .4 * np.exp(-(q / .0025)**2) * sstep(-.95, -.8, v) * (1 - sstep(-.1, .1, v)) * deep
        return r + extra(p, s, v, z, g) if extra else r
    return F.build(name, paint, voxel=.0036, soft=2, relief=relief, bump=bump, rough=rough)


@life('bonefish')
def _():
    # Albula vulpes: a silver torpedo with a clear, cone-shaped snout that reaches past its small mouth, dark lines along the rows of
    # scales, one fin on the back and a deep fork in the tail.
    top = [(0, -.012), (.012, .003), (.04, .02), (.1, .046), (.18, .072), (.3, .09), (.42, .092), (.56, .074), (.7, .046), (.8, .03), (.835, .028)]
    bot = [(0, -.017), (.012, -.03), (.04, -.04), (.1, -.057), (.18, -.074), (.3, -.086), (.45, -.083), (.6, -.06), (.72, -.036), (.8, -.024), (.835, -.024)]
    F = Swim(top, bot, [(0, .004), (.012, .014), (.04, .025), (.1, .041), (.2, .055), (.35, .06), (.5, .052), (.7, .026), (.835, .009)], .835)
    F.look(.105, .013, .0195, '#c9cbb9', .52, spot='#a89b5e'); pale = web('#a9b0ac', '#8d9794', None, 14); dusk = web('#98a19f', '#3f4a50', '#2a3338', 18, .94, .2)
    F.median(.375, .48, [(0, .012), (.08, .098), (.2, .1), (.5, .05), (1, .018)], [(0, .012), (.08, .07), (.2, .078), (.6, .055), (1, .038)], dusk)
    F.median(.7, .745, [(0, .01), (.15, .044), (.5, .024), (1, .008)], [(0, .01), (.15, .034), (1, .022)], pale, -1); F.tail([(0, (.17, .15)), (.08, (.158, .137)), (.25, (.105, .082)), (.42, (.062, .03)), (.5, (.052, -.002)), (.6, (.066, -.035)), (.78, (.112, -.088)), (.92, (.16, -.138)), (1, (.17, -.15))], dusk, arch=.008)
    F.pair(.235, -.05, .016, [(0, (.05, .092, -.03)), (.3, (.05, .088, -.045)), (.7, (.03, .055, -.045)), (1, (.012, .025, -.028))], web('#b8a860', '#b3b8ae', None, 12)); F.pair(.5, -.074, .006, [(0, (.03, .062, -.036)), (.4, (.024, .058, -.036)), (1, (.004, .03, -.012))], pale)
    F.ball((0, .458, -.041), (.013, .024, .008), tag='jaw')
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 7, 2) - .5; c = mix(flat(p, '#b9c4c0'), hexc('#7f9085'), sstep(-.05, .5, v + n * .3)); c = mix(c, hexc('#5a6c66'), sstep(.55, .95, v + n * .3)); c = mix(c, hexc('#f0f2ee'), sstep(-.25, -.7, v))
        row = np.abs((np.arcsin(np.clip(v, -1, 1)) / PI * 17) % 1 - .5) * 2; c = c * (1 - .3 * sstep(.6, .95, row) * body * sstep(-.45, .0, v))[..., None]; c = c * (.86 + .24 * sstep(0, .3, e) * body + .14 * (1 - body))[..., None]
        bars = np.zeros(s.shape)
        for k in range(8): bars = np.maximum(bars, np.exp(-((s - .27 - .068 * k) / .012)**2))
        c = c * (1 - .16 * bars * sstep(.1, .6, v))[..., None]; c = mix(c, hexc('#59645f'), (1 - sstep(.02, .05, s)) * sstep(-.2, .4, v) * .6)
        c = mix(c, hexc('#e6e9e4'), (1 - body) * sstep(.05, .2, s) * sstep(.1, -.5, v) * .6); return c * grain(p, .08)
    return bony('bonefish', F, coat, .225, (52, 17), mouth=([(.022, -.034), (.05, -.041), (.075, -.044)], .0032), rough=.3)


@life('tarpon')
def _():
    # Megalops atlanticus: a mirror-bright side of huge scales, a mouth that opens upwards with a heavy lower jaw, and a last ray on
    # the back that trails like a thread.
    top = [(0, .03), (.02, .036), (.06, .045), (.12, .058), (.2, .08), (.32, .102), (.45, .107), (.56, .094), (.68, .062), (.78, .037), (.82, .034)]
    bot = [(0, .004), (.012, -.022), (.04, -.052), (.09, -.078), (.16, -.096), (.28, -.108), (.42, -.112), (.55, -.098), (.68, -.056), (.78, -.031), (.82, -.03)]
    F = Swim(top, bot, [(0, .013), (.02, .024), (.06, .035), (.13, .046), (.25, .055), (.4, .056), (.55, .047), (.7, .025), (.82, .009)], .82)
    F.look(.092, .021, .0225, '#b9bda6', .52, spot='#8f8a4a'); dusk = web('#77838a', '#3a454d', '#262e34', 16, .93); pale = web('#a7b1b2', '#6b777c', None, 13)
    F.median(.475, .555, [(0, .01), (.1, .1), (.25, .092), (.55, .05), (.9, .02), (1, .004)], [(0, .012), (.1, .07), (.3, .072), (.6, .06), (.86, .07), (.95, .15), (1, .165)], dusk, na=44)
    F.median(.625, .765, [(0, .012), (.1, .088), (.25, .068), (.55, .03), (1, .012)], [(0, .012), (.1, .062), (.3, .06), (.7, .05), (1, .045)], dusk, -1, na=40)
    F.tail([(0, (.185, .172)), (.07, (.175, .156)), (.25, (.11, .088)), (.42, (.062, .03)), (.5, (.052, 0)), (.58, (.062, -.03)), (.75, (.11, -.088)), (.93, (.175, -.152)), (1, (.185, -.168))], dusk, arch=.012)
    F.pair(.235, -.074, .02, [(0, (.045, .115, -.045)), (.25, (.05, .108, -.062)), (.7, (.03, .06, -.05)), (1, (.01, .03, -.03))], pale); F.pair(.46, -.106, .008, [(0, (.028, .07, -.036)), (.4, (.024, .064, -.04)), (1, (.004, .03, -.012))], pale)
    # The lower jaw stands out below the upper one, like the front of a boat.
    F.slab(np.stack([np.zeros(40), .5 - np.linspace(-.014, .12, 40), curve([(0, .018), (.3, -.028), (.6, -.05), (1, -.068)], np.linspace(0, 1, 40))], -1), (1, 0, 0), (0, 0, 1), curve([(0, .01), (.12, .024), (.5, .035), (1, .04)], np.linspace(0, 1, 40)), curve([(0, .008), (.2, .017), (1, .02)], np.linspace(0, 1, 40)), 'jaw')
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 6, 2) - .5; c = mix(flat(p, '#bccacd'), hexc('#70868f'), sstep(-.05, .45, v + n * .25)); c = mix(c, hexc('#2f444f'), sstep(.42, .85, v + n * .25)); c = mix(c, hexc('#f2f5f4'), sstep(-.4, -.85, v))
        shine = cells(np.stack([np.floor(s * 60), np.floor(v * 9), 0 * s], -1), .37, 4); c = c * (.74 + .3 * sstep(0, .22, e) * body + .16 * (1 - body) + .14 * (shine - .4) * body)[..., None]
        c = mix(c, hexc('#e9efee'), sstep(.3, .75, y) * sstep(.1, .3, e) * .35 * body); jaw = (1 - sstep(.1, .135, s)) * sstep(.0, .01, curve([(0, .024), (.035, -.012), (.12, -.052)], s) - z); c = mix(c, hexc('#a9b7b9'), jaw * .75)
        c = mix(c, hexc('#5f7480'), (1 - body) * sstep(.35, .7, v) * .5); return c * grain(p, .07)
    return bony('tarpon', F, coat, .245, (34, 15), mouth=([(-.012, .032), (.008, .017), (.035, -.012), (.07, -.036), (.108, -.05)], .0036), bulge=.035, rough=.24, bump=1.1)


@life('great-barracuda')
def _():
    # Sphyraena barracuda: a long, round body, a flat head with a jaw that sticks out and shows its teeth, two fins far apart on the back,
    # dark bars above, and ink-like blots low on the side.
    top = [(0, .008), (.03, .014), (.08, .023), (.15, .036), (.24, .05), (.36, .06), (.5, .059), (.65, .048), (.78, .032), (.86, .026)]
    bot = [(0, .0), (.03, -.008), (.08, -.02), (.15, -.036), (.24, -.052), (.36, -.064), (.5, -.062), (.65, -.049), (.78, -.031), (.86, -.025)]
    F = Swim(top, bot, [(0, .006), (.03, .011), (.08, .018), (.16, .029), (.26, .038), (.4, .043), (.6, .037), (.78, .021), (.86, .011)], .86)
    k = np.linspace(0, 1, 60); F.slab(np.stack([0 * k, .5 - np.linspace(-.017, .17, 60), curve([(0, -.0185), (.3, -.024), (.7, -.028), (1, -.03)], k)], -1), (1, 0, 0), (0, 0, 1), curve([(0, .004), (.12, .0085), (.5, .015), (1, .024)], k), curve([(0, .005), (.12, .008), (.6, .011), (1, .017)], k), 'jaw')
    F.look(.152, .0135, .0165, '#b5b9a6', .5, spot='#8f8347'); g = np.random.default_rng(4)
    for sg in (1, -1):
        for i in range(10):  # uneven, flat teeth in both jaws
            s = .002 + .0105 * i; big = .0105 if i in (0, 2) else g.uniform(.004, .0065); w = .0058 + s * .16; F.hard.tube([(sg * w, .5 - s, .001 - s * .16), (sg * w, .4985 - s, .002 - s * .16 - big)], [(0, .0017), (1, .0003)], plain('#d9d8cc', '#b9b4a0'), nu=6, nv=5, share=.003)
            if i % 2 == 0: F.hard.tube([(sg * w * .9, .507 - s, -.0125 - s * .13), (sg * w * .9, .5075 - s, -.0125 - s * .13 + big * 1.15)], [(0, .0022), (1, .0003)], plain('#d9d8cc', '#b9b4a0'), nu=6, nv=5, share=.003)
    dusk = web('#59656b', '#2e373d', '#1f262b', 10, .9); tailp = web('#454f55', '#14191d', '#c9cfca', 18, .955, .05, clear=0)
    F.median(.42, .485, [(0, .012), (.1, .058), (.45, .043), (1, .01)], [(0, .008), (.1, .03), (1, .032)], dusk, spines=(.98, 5, .3)); F.median(.675, .75, [(0, .01), (.12, .064), (.3, .06), (.65, .026), (1, .016)], [(0, .01), (.12, .056), (.5, .042), (1, .055)], web('#5b666b', '#151a1e', '#cfd4cf', 12, .93, .05))
    F.median(.685, .755, [(0, .01), (.12, .06), (.3, .054), (.65, .024), (1, .014)], [(0, .01), (.12, .054), (.5, .042), (1, .05)], web('#7d888b', '#1c2226', '#cfd4cf', 12, .93, .05), -1)
    F.tail([(0, (.14, .105)), (.1, (.142, .092)), (.25, (.112, .06)), (.38, (.098, .034)), (.5, (.076, 0)), (.62, (.098, -.034)), (.75, (.112, -.06)), (.9, (.142, -.09)), (1, (.14, -.103))], tailp, arch=.008)
    F.pair(.285, -.018, .016, [(0, (.03, .088, -.012)), (.3, (.032, .08, -.03)), (1, (.01, .03, -.03))], web('#8d989a', '#59656a', None, 12)); F.pair(.375, -.056, .006, [(0, (.02, .05, -.034)), (.5, (.014, .046, -.034)), (1, (.003, .024, -.01))], web('#aab3b2', '#7a8587', None, 7))
    blots = [(.5, -.55, .011), (.56, -.35, .013), (.6, -.7, .012), (.645, -.45, .009), (.7, -.62, .014), (.735, -.2, .009), (.77, -.6, .011), (.43, -.72, .008), (.8, -.1, .008), (.67, -.05, .008)]
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 7, 2) - .5; c = mix(flat(p, '#c3ccca'), hexc('#75868a'), sstep(-.05, .5, v + n * .3)); c = mix(c, hexc('#3f5158'), sstep(.45, .95, v + n * .3)); c = mix(c, hexc('#f1f3f0'), sstep(-.35, -.8, v))
        bar = np.abs(((s - .27 + .012 * v) / .0285) % 1 - .5) * 2; c = mix(c, hexc('#34454c'), sstep(.42, .7, bar + n * .3) * sstep(-.1, .15, v) * (1 - sstep(.75, .95, v)) * sstep(.26, .3, s) * .62)
        x = p[..., 0]
        for i, (bs, bv, br) in enumerate(blots):
            o = bs + np.where(x > 0, 0, .017 * math.sin(i * 2.3)); q = np.hypot((s - o) / br, (v - bv - np.where(x > 0, 0, .1 * math.cos(i * 1.7))) / (br * 21)) + n * 1.1 + (fbm(p, 34, 3) - .5) * 1.6; c = mix(c, hexc('#14191d'), (1 - sstep(.72, .95, q)) * .92)
        c = c * (.84 + .22 * sstep(0, .25, e) * body + .16 * (1 - body))[..., None]; c = mix(c, hexc('#8f9d9e'), (1 - body) * sstep(-.9, -1.15, v) * .75); inside = (1 - sstep(.105, .125, s)) * (np.abs(z + .008 + s * .15) < .0055); c = mix(c, hexc('#7d5650'), inside * .8); return c * grain(p, .09)
    return bony('great-barracuda', F, coat, .268, (62, 15), mouth=([(-.01, -.008), (.06, -.018), (.125, -.026)], .0034), bulge=.03, rough=.3)


@life('checkered-puffer')
def _():
    # Sphoeroides testudineus: a blunt barrel with a beak, eyes high on its head, a net of pale lines over a dark back, and spots below.
    # It has no belly fins, and swims with the small fins far back.
    top = [(0, .012), (.01, .028), (.04, .046), (.1, .07), (.17, .092), (.28, .108), (.42, .108), (.56, .087), (.7, .056), (.8, .037), (.835, .036)]
    bot = [(0, -.01), (.01, -.024), (.04, -.042), (.1, -.064), (.2, -.094), (.33, -.114), (.46, -.11), (.6, -.078), (.72, -.047), (.8, -.034), (.835, -.034)]
    F = Swim(top, bot, [(0, .012), (.01, .024), (.05, .046), (.12, .07), (.24, .093), (.38, .097), (.52, .079), (.68, .045), (.835, .016)], .835, power=2.25)
    F.ball((0, .497, .001), (.021, .014, .02), tag='lips'); 
    for sg in (1, -1): F.ball((sg * .05, .5 - .17, .072), (.022, .034, .022), tag='brow')
    F.look(.17, .0705, .0215, '#d9762a', .36, rim='#3b3a24', spot='#e9c04c', out=.55); clear = web('#c9b77a', '#a8935a', None, 9, dark=.4)
    for e_ in range(2):  # the brow lifts the eyes out from the head
        P = F.hard.parts[-1 - e_]['P']; P[..., 0] += .0085 * np.sign(P[..., 0].mean())
    F.median(.66, .705, [(0, .03), (.15, .09), (.45, .1), (.8, .07), (1, .02)], [(0, .015), (.15, .04), (.5, .07), (1, .07)], clear); F.median(.675, .715, [(0, .025), (.2, .072), (.5, .08), (.8, .06), (1, .02)], [(0, .015), (.2, .04), (.5, .062), (1, .06)], clear, -1)
    F.tail([(0, (.135, .06)), (.06, (.158, .062)), (.3, (.172, .036)), (.5, (.175, 0)), (.7, (.172, -.036)), (.94, (.158, -.062)), (1, (.135, -.06))], web('#b5a063', '#6a6038', '#4a4428', 11, .86, .3))
    F.pair(.335, .018, .052, [(0, (.05, .055, .035)), (.2, (.06, .075, .03)), (.5, (.062, .088, .002)), (.8, (.055, .078, -.022)), (1, (.045, .05, -.034))], clear)
    net = lambda q: np.abs(fbm(q, 9, 31, 2) - .5)
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 9, 2) - .5; q = p * np.array([.9, 1, .9]); d1 = cells(q, 13.5, 3); q2 = q + (fbm(p, 6, 9)[..., None] - .5) * .05
        # The pale lines follow the edges between large cells.
        i = np.floor(q2 * 17 + 100); near = np.full(s.shape, 9.); second = near.copy()
        from lib import _hash
        i = i.astype(np.int64)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k = i + np.array([dx, dy, dz]); o = np.stack([_hash(k[..., 0], k[..., 1], k[..., 2], 3 + j) for j in range(3)], -1) * .7 + .15; d = np.sqrt((((k + o) - (q2 * 17 + 100))**2).sum(-1)); second = np.where(d < near, near, np.minimum(second, d)); near = np.minimum(near, d)
        lines = 1 - sstep(.05, .2, second - near + (fbm(p, 40, 4) - .5) * .3); high = sstep(.05, .45, v + n * .5)
        c = mix(flat(p, '#5c5230'), hexc('#2a2616'), sstep(.35, .65, fbm(p, 32, 6))); c = mix(c, hexc('#e4d9a6'), lines * .9); low = mix(flat(p, '#d9cb95'), hexc('#f6f2e4'), sstep(-.2, -.6, v)); spots = (1 - sstep(.3, .44, cells(p, 36, 12) + (fbm(p, 60, 2) - .5) * .25)) * sstep(-.72, -.4, v)
        low = mix(low, hexc('#3b341f'), spots * .92); c = mix(low, c, high); head = 1 - sstep(.12, .3, s); face = mix(flat(p, '#c9bd8a'), hexc('#3e3721'), (1 - sstep(.26, .4, cells(p, 38, 5))) * .85); c = mix(c, face, head * .75 * sstep(-.6, -.2, v)); c = mix(c, hexc('#e8d9c0'), (1 - sstep(.004, .016, s)) * .8)
        slit = np.exp(-((s - .318 + .02 * ((z - .0) / .05)**2) / .004)**2) * (np.abs(z + .002) < .042); return mix(c, hexc('#1d190f'), slit * .75) * grain(p, .1, 60)
    prick = lambda p, s, v, z, g: (1 - sstep(.0, .3, cells(p, 60, 8))) * .6
    return bony('checkered-puffer', F, coat, .4, (1, 1), gill=.0001, deep=0., mouth=([(-.02, .001), (.012, .001)], .0026), bump=.6, rough=.55, extra=lambda p, s, v, z, g: prick(p, s, v, z, g) - (sstep(0, .14, F.scales(s, v, .4, 1, 1)[0]) * .5 + F.scales(s, v, .4, 1, 1)[1] * .45) * sstep(-.004, .004, F.cover(s, v, .4)))


@life('schoolmaster-snapper')
def _():
    # Lutjanus apodus: a long, pointed face with a large mouth, bright yellow fins, pale bars across an olive side, and a thin blue
    # line under the eye. The young ones that hide among mangrove roots are smaller, with the clearest bars.
    top = [(0, -.022), (.01, -.012), (.05, .018), (.1, .05), (.17, .094), (.25, .13), (.35, .148), (.46, .142), (.6, .108), (.72, .064), (.8, .045), (.835, .046)]
    bot = [(0, -.032), (.01, -.043), (.05, -.066), (.1, -.09), (.17, -.115), (.27, -.134), (.4, -.137), (.55, -.118), (.68, -.076), (.77, -.045), (.835, -.044)]
    F = Swim(top, bot, [(0, .007), (.012, .018), (.05, .034), (.12, .052), (.24, .066), (.38, .068), (.55, .053), (.72, .026), (.835, .011)], .835, power=1.9)
    F.look(.148, .026, .0235, '#c98a35', .54, spot='#e8c56a'); y1 = web('#d9b92f', '#e8cf3a', None, 22); soft = web('#cfae2c', '#f0d838', None, 13)
    F.median(.3, .775, [(0, .02), (.07, .05), (.25, .058), (.5, .04), (.64, .036), (.76, .062), (.9, .062), (1, .03)], [(0, .012), (.4, .03), (.64, .03), (.85, .062), (1, .068)], web('#c5a53a', '#e6c933', None, 24), spines=(.62, 10, .34)); F.median(.615, .755, [(0, .012), (.12, .045), (.3, .07), (.6, .068), (1, .03)], [(0, .012), (.3, .05), (.7, .072), (1, .06)], soft, -1, spines=(.28, 3, .3))
    F.tail([(0, (.165, .125)), (.08, (.166, .11)), (.3, (.138, .055)), (.5, (.124, 0)), (.7, (.138, -.055)), (.92, (.166, -.108)), (1, (.165, -.122))], web('#cdb034', '#f0d93b', None, 17))
    F.pair(.285, -.03, .03, [(0, (.045, .135, -.012)), (.2, (.05, .13, -.035)), (.6, (.04, .085, -.062)), (1, (.014, .03, -.045))], soft); F.pair(.33, -.127, .008, [(0, (.03, .085, -.042)), (.3, (.028, .1, -.036)), (1, (.004, .045, -.008))], y1)
    F.slab(np.stack([np.zeros(30), .5 - np.linspace(0, .1, 30), np.linspace(-.037, -.07, 30)], -1), (1, 0, 0), (0, 0, 1), curve([(0, .008), (.2, .019), (1, .035)], np.linspace(0, 1, 30)), np.linspace(.008, .019, 30), 'lip')
    for sg in (1, -1): F.hard.tube([(sg * .0125, .4915, -.0305), (sg * .013, .4925, -.0375)], [(0, .0022), (1, .0004)], plain('#f3efe2'), nu=6, nv=5, share=.003)
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 7, 2) - .5; c = mix(flat(p, '#b39a70'), hexc('#6b5b38'), sstep(-.1, .7, v + n * .3)); c = mix(c, hexc('#dcc9b4'), sstep(-.2, -.8, v + n * .2)); bars = np.zeros(s.shape)
        for k in range(8): bars = np.maximum(bars, 1 - sstep(.0065, .0125, np.abs(s - .275 - .066 * k + .022 * (v - .2) + n * .008)))
        c = mix(c, hexc('#ece6d6'), bars * sstep(-.4, .3, v) * .55 * sstep(.23, .27, s)); c = c * (.76 + .34 * sstep(0, .3, e) * body + .24 * (1 - body))[..., None]; c = mix(c, hexc('#d0a94a'), (1 - body) * sstep(.1, -.4, v) * .28)
        blue = F.line(s, z + .0022 * np.sin(s * 260), [(.045, -.022), (.12, -.012), (.2, -.013), (.235, -.004)], .0036) * sstep(.42, .6, noise(p, 70, 3) + .25); return mix(c, hexc('#54a8d8'), blue * .85) * grain(p, .1)
    return bony('schoolmaster-snapper', F, coat, .245, (42, 25), mouth=([(-.004, -.031), (.04, -.0415), (.098, -.059)], .0036), bulge=.03, bump=.6)


@life('bluestriped-grunt')
def _():
    # Haemulon sciurus: yellow with wavy blue stripes from nose to tail, and a smoky fin and tail with yellow edges.
    top = [(0, -.012), (.01, .002), (.05, .036), (.1, .073), (.17, .115), (.25, .144), (.35, .153), (.47, .143), (.6, .105), (.72, .062), (.8, .043), (.835, .044)]
    bot = [(0, -.022), (.01, -.034), (.05, -.057), (.1, -.079), (.18, -.106), (.3, -.128), (.43, -.128), (.56, -.108), (.68, -.071), (.77, -.043), (.835, -.042)]
    F = Swim(top, bot, [(0, .008), (.012, .018), (.05, .034), (.12, .053), (.24, .066), (.38, .067), (.55, .052), (.72, .025), (.835, .011)], .835, power=1.9)
    F.look(.142, .032, .025, '#c4b058', .6, spot='#efe08c'); gold = web('#d8b42c', '#efcf3c', None, 13)
    F.median(.275, .765, [(0, .02), (.08, .066), (.22, .074), (.45, .05), (.62, .038), (.75, .058), (.9, .056), (1, .028)], [(0, .012), (.4, .032), (.62, .03), (.85, .058), (1, .062)], lambda p, a, b: mix(web('#c9ab33', '#d9bb35', None, 26)(p, a, b), hexc('#4a4527') * (.8 + .4 * fbm(p, 40))[..., None], sstep(.56, .66, a) * (1 - sstep(.72, .86, b)) * .85), spines=(.6, 12, .32))
    F.median(.62, .735, [(0, .012), (.14, .05), (.35, .062), (.6, .055), (1, .025)], [(0, .012), (.3, .045), (.7, .06), (1, .05)], gold, -1, spines=(.28, 3, .3))
    def caudal(p, a, b): c = web('#8a7a34', '#3a3620', '#e0bd35', 17, .86, .0)(p, a, b); return mix(c, hexc('#e0bd35'), np.maximum(sstep(.93, .97, a), 1 - sstep(.03, .07, a)) * .8)
    F.tail([(0, (.166, .135)), (.08, (.164, .118)), (.3, (.122, .057)), (.5, (.1, 0)), (.7, (.122, -.057)), (.92, (.164, -.116)), (1, (.166, -.132))], caudal)
    F.pair(.28, -.035, .026, [(0, (.045, .118, -.012)), (.2, (.05, .115, -.032)), (.6, (.038, .075, -.055)), (1, (.012, .028, -.04))], web('#c9b550', '#d9c763', None, 13)); F.pair(.335, -.12, .008, [(0, (.03, .08, -.04)), (.3, (.026, .095, -.034)), (1, (.004, .04, -.008))], gold)
    F.slab(np.stack([np.zeros(30), .5 - np.linspace(.003, .085, 30), np.linspace(-.0275, -.055, 30)], -1), (1, 0, 0), (0, 0, 1), curve([(0, .009), (.2, .019), (1, .033)], np.linspace(0, 1, 30)), np.linspace(.0075, .017, 30), 'lip')
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 7, 2) - .5; c = mix(flat(p, '#d9b13a'), hexc('#a8902f'), sstep(.35, .95, v + n * .3)); c = mix(c, hexc('#e6cf7a'), sstep(-.6, -.95, v)); c = c * (.8 + .28 * sstep(0, .3, e) * body + .2 * (1 - body))[..., None]
        # The stripes follow the body, and rise over the head from the mouth.
        w = v + .05 * np.sin(s * 31 + v * 3) + n * .1 + .12 * (1 - sstep(.05, .3, s)) * np.cos(v * 3); g = np.abs((w * 5.2) % 1 - .5) * 2; on = (1 - sstep(.3, .42, g)) * sstep(-.86, -.7, v) * (1 - sstep(.9, .97, v)) * sstep(.02, .05, s); edge = (1 - sstep(.42, .58, g)) * sstep(-.86, -.7, v) * (1 - sstep(.9, .97, v)) * sstep(.02, .05, s)
        c = mix(c, hexc('#6c5a26'), edge * .6); return mix(c, hexc('#4aa3da') * (.92 + .16 * sstep(0, .3, e))[..., None], on * .95) * grain(p, .08)
    return bony('bluestriped-grunt', F, coat, .24, (44, 24), mouth=([(0, -.024), (.03, -.031), (.07, -.043)], .0036), bulge=.03, bump=.6)


@life('sergeant-major')
def _():
    # Abudefduf saxatilis: a deep, silver-blue body with five black bars, like the badge of a sergeant, and yellow along the back.
    top = [(0, .0), (.01, .017), (.04, .052), (.09, .105), (.16, .158), (.25, .2), (.35, .213), (.46, .198), (.58, .145), (.68, .085), (.74, .06), (.775, .057)]
    bot = [(0, -.018), (.01, -.031), (.04, -.062), (.09, -.101), (.17, -.151), (.28, -.19), (.4, -.196), (.52, -.165), (.62, -.11), (.7, -.065), (.775, -.052)]
    F = Swim(top, bot, [(0, .008), (.012, .02), (.05, .042), (.12, .062), (.24, .077), (.38, .076), (.54, .056), (.68, .03), (.775, .013)], .775, power=1.85)
    F.look(.118, .03, .0275, '#c9cdb8', .52, spot='#8f8a5a'); dusk = web('#7d8b95', '#4a5863', None, 14)
    F.median(.235, .7, [(0, .02), (.08, .05), (.3, .062), (.58, .052), (.7, .1), (.8, .112), (.92, .06), (1, .02)], [(0, .012), (.5, .04), (.68, .085), (.8, .125), (1, .085)], lambda p, a, b: mix(web('#6f7c86', '#4b5862', None, 26)(p, a, b), hexc('#d2c437') * (.8 + .3 * fbm(p, 40))[..., None], (1 - sstep(.25, .5, a)) * .55 * (1 - sstep(.4, .9, b))), spines=(.6, 13, .36))
    F.median(.5, .69, [(0, .012), (.1, .04), (.4, .085), (.62, .092), (.85, .05), (1, .02)], [(0, .012), (.4, .085), (.65, .11), (1, .07)], dusk, -1, spines=(.18, 2, .3))
    F.tail([(0, (.225, .168)), (.07, (.21, .148)), (.28, (.14, .075)), (.5, (.105, 0)), (.72, (.14, -.075)), (.93, (.21, -.142)), (1, (.225, -.16))], web('#82909a', '#46545f', None, 18)); F.pair(.285, -.012, .04, [(0, (.06, .12, .012)), (.25, (.065, .128, -.025)), (.65, (.05, .088, -.07)), (1, (.018, .035, -.055))], web('#aab6ba', '#8b98a0', None, 14))
    F.pair(.33, -.182, .008, [(0, (.03, .1, -.06)), (.15, (.03, .125, -.062)), (.5, (.02, .085, -.035)), (1, (.004, .04, -.005))], dusk); F.ball((0, .492, -.009), (.014, .013, .013), tag='lips')
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 7, 2) - .5; c = mix(flat(p, '#bcc9cc'), hexc('#dfe6e4'), sstep(-.1, -.8, v)); c = mix(c, hexc('#e0cd35'), sstep(.18, .7, v + n * .35) * sstep(.22, .3, s) * (1 - sstep(.62, .72, s))); c = mix(c, hexc('#7f95a0'), (1 - sstep(.16, .26, s)) * sstep(-.1, .5, v) * .75); c = mix(c, hexc('#8a99a2'), sstep(.88, .98, v) * .5)
        c = c * (.78 + .32 * sstep(0, .3, e) * body + .22 * (1 - body))[..., None]
        for k, (at, w, low) in enumerate([(.255, .02, -.5), (.36, .0225, -.62), (.465, .0225, -.6), (.57, .0195, -.72), (.67, .0155, -.9)]):
            q = np.abs(s - at + .018 * (v - .2) * (1 if k < 3 else -.4)) / (w * (.62 + .5 * sstep(-.7, .7, v))) + n * .3 + (y - .5) * .16 * body; c = mix(c, hexc('#12151a'), (1 - sstep(.8, 1.02, q)) * sstep(low - .1, low + .12, v) * .97)
        return c * grain(p, .08)
    return bony('sergeant-major', F, coat, .225, (28, 19), mouth=([(-.008, -.008), (.018, -.013), (.034, -.022)], .003), bulge=.03, bump=.55, rough=.45)


@life('foureye-butterflyfish')
def _():
    # Chaetodon capistratus: a thin disc with a pointed snout, a large false eye with a white ring near the tail, a dark bar that hides the
    # real eye, and fine lines that meet in arrows along the middle.
    top = [(0, .004), (.02, .015), (.06, .034), (.1, .072), (.16, .15), (.24, .22), (.35, .272), (.47, .283), (.59, .25), (.7, .17), (.77, .085), (.81, .056), (.84, .053)]
    bot = [(0, -.016), (.02, -.028), (.06, -.052), (.1, -.09), (.17, -.155), (.27, -.222), (.38, -.256), (.5, -.254), (.61, -.212), (.71, -.135), (.78, -.068), (.84, -.052)]
    F = Swim(top, bot, [(0, .009), (.03, .02), (.08, .04), (.16, .058), (.3, .07), (.45, .066), (.62, .044), (.76, .022), (.84, .011)], .84, power=1.75)
    F.look(.148, .034, .027, '#cfc48a', .58, spot='#d9c45a')
    def hem(p, a, b): c = web('#d9d9c6', '#c9cdb8', None, 34, dark=.22)(p, a, b); c = mix(c, hexc('#5a5f52'), np.exp(-((b - .7) / .05)**2) * .6 * sstep(.45, .7, a)); return mix(c, hexc('#e8d24a'), sstep(.84, .93, b) * .85)
    F.median(.255, .775, [(0, .022), (.07, .05), (.3, .06), (.6, .066), (.82, .075), (.93, .058), (1, .02)], [(0, .012), (.4, .035), (.7, .06), (.9, .075), (1, .06)], hem, spines=(.56, 13, .36))
    F.median(.545, .775, [(0, .015), (.1, .035), (.3, .06), (.6, .075), (.85, .07), (1, .022)], [(0, .012), (.3, .035), (.7, .072), (1, .062)], lambda p, a, b: mix(hem(p, a, b), hexc('#ecd848'), .45 * np.ones(a.shape)), -1, spines=(.22, 3, .3))
    F.tail([(0, (.095, .078)), (.08, (.113, .08)), (.3, (.123, .042)), (.5, (.125, 0)), (.7, (.123, -.042)), (.92, (.113, -.08)), (1, (.095, -.078))], lambda p, a, b: mix(web('#dcdccb', '#d5d8c8', None, 16, dark=.22)(p, a, b), hexc('#50564e'), np.exp(-((b - .72) / .06)**2) * .7))
    F.pair(.3, -.035, .036, [(0, (.05, .1, .02)), (.3, (.055, .108, -.02)), (.7, (.04, .07, -.055)), (1, (.015, .03, -.045))], web('#e3e2d2', '#dcdccd', None, 13, dark=.2)); F.pair(.335, -.24, .008, [(0, (.02, .1, -.03)), (.3, (.02, .12, -.018)), (1, (.004, .05, .0))], web('#e8d24a', '#eeda52', None, 7))
    def coat(p, s, v, z, e, y, body):
        n = fbm(p, 7, 2) - .5; c = mix(flat(p, '#dfe0d8'), hexc('#c5c8c6'), sstep(.2, .9, v)); c = mix(c, hexc('#ead64e'), sstep(-.62, -.95, v + n * .2) * .9); c = mix(c, hexc('#e2d060'), (1 - sstep(.02, .09, s)) * .8)
        # Lines slope down from the front above the middle, and up below it, so they meet like arrow heads.
        t = z - .012; u = np.where(t > 0, (z - .62 * (s - .3)), (z + .62 * (s - .3)) * -1); u = u + .0016 * np.sin(s * 40); g = np.abs((u * 43) % 1 - .5) * 2; mask = sstep(.235, .27, s) * (1 - sstep(.93, .99, np.abs(v))); wide = .3 + .1 * n; c = mix(c, hexc('#3e3b44'), (1 - sstep(wide, wide + .2, g)) * mask * .85)
        c = c * (.9 + .12 * sstep(0, .3, e) * body)[..., None]; bar = np.abs(s - .148 - .11 * (z - .034) * np.where(z > .034, 1., -.5)); on = sstep(-.99, -.8, v) * 1.; c = mix(c, hexc('#d8be3e'), (1 - sstep(.0165, .021, bar)) * .8 * on); c = mix(c, hexc('#1c1a1e'), (1 - sstep(.0095, .0125, bar)) * on * .95)
        d = np.hypot(s - .685, z - .062); c = mix(c, hexc('#fbfbf6'), 1 - sstep(.066, .071, d)); return mix(c, hexc('#0a0a0d'), 1 - sstep(.047, .051, d)) * grain(p, .06)
    return bony('foureye-butterflyfish', F, coat, .232, (40, 34), mouth=([(-.01, -.007), (.012, -.009), (.026, -.013)], .0026), bulge=.03, bump=.38, rough=.5)


# --- sharks and rays ------------------------------------------------------------------------------------
class Shark(Swim):
    """A shark, with its thick fins fused into the skin. s is always how far behind the snout something is, in parts of the length."""

    def upright(self, lead, trail, high, z=None, sign=1, thick=.011, **k):
        """A fin on the middle line: where its front and back edges are (as s), from its foot (0) to its tip (1)."""
        if z is None: t, b, _ = self.at(min((lead[0][1] + trail[0][1]) / 2, self.end)); z = (t - .012) if sign > 0 else (b + .012)
        return self.blade((0, 0, z), (0, 0, z + sign * high), [(q, .5 - s) for q, s in lead], [(q, .5 - s) for q, s in trail], thick, **k)

    def paired(self, s, z, d, long, lead, trail, thick=.011, tag='pair', sink=.02, move=None, edge=.0046):
        for sg in (1, -1):
            c = self.side(s, z, sg, sink); o = np.array([sg * d[0], 0, d[1]]); o /= np.linalg.norm(o); self.blade((c[0], 0, c[2]), (c[0] + o[0] * long, 0, c[2] + o[2] * long), [(q, .5 - v) for q, v in lead], [(q, .5 - v) for q, v in trail], thick, tag=tag, edge=edge)
            if move: self.pieces[-1]['move'] = move(sg, c, o)
        return self

    def places(self, p, n, line, soft=.13):
        """How much of the colour of the back each point has: on the body by its height, on the fins at the sides by the way they face."""
        s, v, h = self.frame(p); w = curve(self.wide, np.clip(s, 0, self.end)); a, b = curve(self.top, np.clip(s, 0, self.end)), curve(self.bot, np.clip(s, 0, self.end)); x = np.abs(p[..., 0]); z = p[..., 2]; k = sstep(line - soft, line + soft, v + (fbm(p, 7, 2) - .5) * .3)
        near = lambda t: 1 - sstep(1.02, 1.45, self.near(p, t)[0]); side = np.maximum(sstep(.004, .016, x - w), near('pair') * sstep(.3, .5, x / np.maximum(w, .01))); k = k * (1 - side) + sstep(-.25, .15, n[..., 2]) * side; low = near('fin') * (z < b + .012); return s, v, np.maximum(k, np.maximum(low * .75, sstep(.0, .01, z - a) * (1 - side)))


def shark(name, F, back, belly, gills, mouth, line=-.15, soft=.13, tips=None, teeth=0., nose=None, extra=None, bump=.5, rough=.5, voxel=.0035, mottle=.12):
    """gills: (s of the first, gap between them, lowest and highest place as v, their number). mouth: (s of its middle, how curved, half its width, z that it is below)."""
    s0, gap, v0, v1, count = gills; ms, mc, mw, mz = mouth
    def slits(p, s, v):
        g = np.zeros(s.shape)
        for i in range(count): c = s0 + gap * i; k = np.clip((v - v0) / (v1 - v0), 0, 1); g = np.maximum(g, np.exp(-((s - c - .007 * np.sin(k * PI) * -1 - .004 * k) / .0019)**2) * sstep(v0 - .05, v0 + .06, v) * (1 - sstep(v1 - .06, v1 + .05, v)))
        w = curve(F.wide, np.clip(s, 0, F.end)); return g * (np.abs(p[..., 0]) < w + .006)
    def lips(p): x = np.abs(p[..., 0]); s = .5 - p[..., 1]; d = s - ms - mc * x**2; on = (1 - sstep(mw * .94, mw, x)) * (p[..., 2] < mz); return np.exp(-(d / .0024)**2) * on, d, on
    def paint(p, n):
        s, v, k = F.places(p, n, line, soft); B, T = hexc(belly), hexc(back); c = mix(np.broadcast_to(B, p.shape), T * (1 - mottle * .5 + mottle * fbm(p, 5, 6))[..., None], k); c = c * (.9 + .2 * fbm(p * np.array([1, .4, 1]), 60, 4))[..., None]
        if tips: c = tips(p, n, s, v, k, c)
        m, d, on = lips(p); c = mix(c, hexc('#322c2a'), np.clip(slits(p, s, v), 0, 1) * .6); c = mix(c, hexc('#3a1d1c'), m * .9)
        if teeth: x = p[..., 0]; f = np.abs((x * teeth) % 1 - .5) * 2; c = mix(c, hexc('#f4f1e6'), on * sstep(.0015, .0025, d) * (1 - sstep(.002, .0085, d + .005 * f)) * .95)
        for q in nose or []: c = mix(c, hexc('#2a2220'), (1 - sstep(.6, 1, np.hypot((s - q[0]) / q[2], (np.abs(p[..., 0]) - q[1]) / q[3]))) * (p[..., 2] < mz) * .85)
        return extra(p, n, s, v, c) if extra else c
    def relief(p, n): s, v, h = F.frame(p); return noise(p * np.array([1, .3, 1]), 420) * .16 + fbm(p, 60, 3) * .16 - slits(p, s, v) * 1.6 - lips(p)[0] * 1.6
    return F.build(name, paint, voxel=voxel, soft=3, relief=relief, bump=bump, rough=rough)


@life('bull-shark')
def _():
    # Carcharhinus leucas: a very stout body, a short and blunt snout with tiny eyes, a broad upright fin on the back that starts over
    # the front fins, and no strong marks.
    top = [(0, .002), (.006, .013), (.025, .026), (.06, .042), (.11, .062), (.18, .083), (.27, .1), (.36, .102), (.48, .088), (.6, .062), (.7, .038), (.77, .026), (.82, .024)]
    bot = [(0, -.006), (.006, -.014), (.025, -.024), (.06, -.04), (.11, -.062), (.18, -.082), (.28, -.093), (.4, -.092), (.52, -.074), (.64, -.045), (.73, -.024), (.82, -.016)]
    F = Shark(top, bot, [(0, .008), (.006, .026), (.025, .047), (.06, .064), (.11, .077), (.2, .09), (.3, .092), (.42, .083), (.55, .058), (.68, .029), (.77, .016), (.82, .011)], .82, 2.1)
    F.upright([(0, .285), (.2, .315), (.5, .355), (.8, .392), (.93, .41), (1, .423)], [(0, .435), (.12, .43), (.3, .424), (.6, .428), (.85, .434), (1, .437)], .112, thick=.0125); F.upright([(0, .645), (.5, .672), (1, .698)], [(0, .705), (.12, .712), (.4, .7), (1, .71)], .044, thick=.007)
    F.upright([(0, .655), (.5, .682), (1, .706)], [(0, .712), (.12, .72), (.4, .708), (1, .718)], .044, sign=-1, thick=.007)
    F.upright([(0, .775), (.25, .815), (.5, .866), (.75, .925), (.9, .964), (1, .99)], [(0, .84), (.12, .858), (.3, .888), (.55, .93), (.76, .967), (.82, .982), (.87, .982), (1, 1.)], .205, z=.004, thick=.012); F.upright([(0, .775), (.4, .8), (.8, .84), (1, .868)], [(0, .84), (.15, .85), (.4, .855), (.8, .87), (1, .878)], .108, z=.004, sign=-1, thick=.011)
    F.paired(.25, -.058, (.86, -.5), .185, [(0, .225), (.2, .24), (.5, .275), (.8, .325), (.94, .36), (1, .382)], [(0, .32), (.12, .332), (.3, .325), (.6, .348), (.85, .378), (1, .394)], .0125); F.paired(.55, -.05, (.6, -.8), .062, [(0, .525), (.5, .548), (1, .578)], [(0, .585), (.2, .6), (.5, .588), (1, .592)], .008)
    F.look(.066, .004, .0072, '#8d8a72', .5, out=.3, rim='#3a3a36')
    def tips(p, n, s, v, k, c): d = sstep(.075, .115, -p[..., 2]) * sstep(.02, .06, np.abs(p[..., 0])) + sstep(.955, .995, s) * .7 + sstep(.095, .11, -p[..., 2]) * (s > .8) * .6; return mix(c, hexc('#34383a'), np.clip(d, 0, 1) * .5 * (.4 + .6 * k))
    return shark('bull-shark', F, '#6f7371', '#e9e7df', (.186, .0145, -.42, .22, 5), (.058, 10., .05, -.012), line=-.2, tips=tips, teeth=110, nose=[(.026, .03, .0032, .008)])


@life('great-hammerhead')
def _():
    # Sphyrna mokarran: the front of the hammer is almost straight, with a notch in the middle. The fin on its back is very tall and curved like a sickle.
    top = [(0, .004), (.02, .014), (.05, .024), (.1, .038), (.17, .056), (.26, .069), (.36, .07), (.48, .058), (.6, .04), (.7, .027), (.78, .021), (.82, .021)]
    bot = [(0, -.004), (.02, -.012), (.05, -.024), (.09, -.041), (.16, -.057), (.26, -.065), (.38, -.064), (.5, -.05), (.62, -.031), (.72, -.019), (.82, -.013)]
    F = Shark(top, bot, [(0, .01), (.02, .03), (.05, .046), (.09, .05), (.13, .049), (.2, .055), (.3, .058), (.42, .052), (.56, .036), (.7, .019), (.82, .01)], .82)
    x = np.linspace(-.127, .127, 90); q = np.abs(x) / .127; lead = .004 + .010 * q**2 + .006 * np.exp(-(x / .009)**2) + .005 * np.exp(-((q - .74) / .06)**2); trail = curve([(0, .1), (.25, .09), (.4, .073), (.6, .064), (.85, .064), (.97, .06), (1, .054)], q)
    F.slab(np.stack([x, .5 - (lead + trail) / 2, .004 + .004 * q], -1), (0, 1, 0), (0, 0, 1), (trail - lead) / 2 * np.clip((1 - q**14), .35, 1), curve([(0, .0165), (.5, .0125), (.9, .0115), (1, .007)], q), 'hammer', power=2.2)
    for sg in (1, -1):  # an eye at each end
        c = np.array([sg * .1265, .5 - .036, .008]); F.ball(c - [sg * .004, 0, 0], (.007, .012, .0095), tag='hammer'); eye(F.hard, c, .0068, (sg, .15, .1), '#8a8f86', pupil=.42, white='#4b4d47')
    F.upright([(0, .262), (.15, .279), (.4, .3), (.7, .328), (.9, .355), (1, .378)], [(0, .372), (.08, .372), (.25, .345), (.5, .345), (.75, .361), (.92, .377), (1, .388)], .17, thick=.011)
    F.upright([(0, .638), (.5, .66), (1, .695)], [(0, .69), (.1, .705), (.35, .688), (1, .708)], .05, thick=.006); F.upright([(0, .63), (.5, .655), (1, .69)], [(0, .695), (.1, .705), (.35, .688), (1, .702)], .054, sign=-1, thick=.006)
    F.upright([(0, .782), (.25, .818), (.5, .868), (.75, .93), (.9, .97), (1, .993)], [(0, .84), (.1, .85), (.3, .88), (.55, .93), (.76, .971), (.82, .985), (.87, .984), (1, 1.)], .235, z=.004, thick=.011); F.upright([(0, .782), (.4, .805), (.8, .843), (1, .872)], [(0, .84), (.15, .845), (.4, .85), (.8, .872), (1, .882)], .112, z=.004, sign=-1, thick=.01)
    F.paired(.215, -.036, (.88, -.45), .138, [(0, .19), (.2, .202), (.5, .228), (.8, .262), (1, .295)], [(0, .272), (.12, .28), (.3, .268), (.6, .28), (.85, .295), (1, .305)], .011); F.paired(.5, -.036, (.62, -.78), .066, [(0, .475), (.5, .5), (1, .535)], [(0, .54), (.2, .552), (.5, .535), (1, .546)], .007)
    return shark('great-hammerhead', F, '#6f6c5f', '#e6e3d8', (.166, .012, -.4, .3, 5), (.082, 9., .034, -.016), line=-.12, teeth=130, nose=[(.022, .1, .0026, .013)])


@life('nurse-shark')
def _():
    # Ginglymostoma cirratum: a broad, flat head with a barbel at each side of a small mouth, two rounded fins of almost the same size
    # far back, and a long, low tail without a lower half. Sandy brown all over.
    top = [(0, .0), (.006, .01), (.025, .02), (.06, .033), (.11, .046), (.19, .061), (.3, .072), (.42, .069), (.54, .055), (.66, .038), (.74, .029), (.8, .025)]
    bot = [(0, -.008), (.006, -.016), (.025, -.025), (.06, -.036), (.11, -.047), (.2, -.057), (.32, -.061), (.44, -.055), (.56, -.041), (.67, -.026), (.75, -.017), (.8, -.013)]
    F = Shark(top, bot, [(0, .012), (.006, .03), (.025, .05), (.06, .066), (.11, .075), (.18, .076), (.28, .073), (.4, .062), (.54, .044), (.68, .026), (.8, .013)], .8, 2.1)
    F.upright([(0, .455), (.3, .478), (.6, .508), (.88, .537), (1, .553)], [(0, .563), (.15, .572), (.5, .568), (.85, .573), (1, .566)], .088, thick=.012); F.upright([(0, .612), (.3, .634), (.6, .66), (.88, .686), (1, .7)], [(0, .702), (.15, .712), (.5, .708), (.85, .715), (1, .71)], .07, thick=.01)
    F.upright([(0, .668), (.5, .7), (1, .735)], [(0, .745), (.2, .755), (.6, .75), (1, .748)], .05, sign=-1, thick=.008)
    # The tail: a long blade that rises only a little.
    F.blade((0, .5 - .755, .006), (0, -.5, .062), [(0, .02), (.3, .026), (.7, .02), (.9, .009), (1, -.002)], [(0, -.022), (.12, -.036), (.25, -.05), (.4, -.047), (.6, -.04), (.8, -.032), (.86, -.022), (.92, -.026), (1, -.008)], .011, chord=(0, .2, .98), thin=.5)
    F.paired(.225, -.036, (.9, -.42), .145, [(0, .195), (.25, .21), (.6, .242), (.88, .28), (1, .308)], [(0, .29), (.15, .305), (.4, .305), (.75, .325), (.92, .33), (1, .322)], .0125); F.paired(.49, -.032, (.7, -.7), .062, [(0, .455), (.5, .478), (1, .515)], [(0, .54), (.3, .55), (.7, .545), (1, .53)], .009)
    F.look(.072, .0135, .0056, '#77705c', .5, out=.25, rim='#3d3527')
    for sg in (1, -1):
        F.hard.tube([(sg * .02, .488, -.0175), (sg * .0215, .492, -.03), (sg * .023, .4935, -.044)], [(0, .0034), (.7, .0024), (1, .0008)], plain('#a08a66', '#857250', 60), nu=8, nv=12, share=.01); F.ball((sg * .017, .487, -.0165), (.012, .011, .007), tag='nose')
    def tips(p, n, s, v, k, c): return mix(c, hexc('#5a4a34'), (1 - sstep(.45, .62, fbm(p, 9, 3))) * .22 * k)
    def spir(p, n, s, v, c): return mix(c, hexc('#2f261b'), (1 - sstep(.5, 1, np.hypot((s - .088) / .0026, (p[..., 2] - .012) / .0036))) * .8)
    return shark('nurse-shark', F, '#8a7252', '#cdbd9d', (.158, .0125, -.35, .3, 5), (.026, 3., .024, -.012), line=-.45, soft=.35, tips=tips, extra=spir, rough=.6)


@life('smalltooth-sawfish')
def _():
    # Pristis pectinata: a ray with the shape of a shark. A long saw with about 25 teeth on each side, wings joined to a flat head,
    # and two tall fins, the first one right above the belly fins.
    top = [(.2, .008), (.235, .013), (.27, .022), (.32, .032), (.4, .042), (.5, .046), (.6, .04), (.7, .029), (.8, .02), (.86, .017), (.9, .015)]
    bot = [(.2, -.004), (.235, -.008), (.27, -.014), (.34, -.021), (.45, -.026), (.56, -.024), (.68, -.017), (.8, -.011), (.9, -.007)]
    wide = [(.2, .02), (.235, .031), (.27, .05), (.32, .063), (.4, .07), (.5, .063), (.6, .046), (.7, .031), (.8, .019), (.9, .01)]
    F = Shark.__new__(Shark); Body.__init__(F); F.top, F.bot, F.wide, F.end = top, bot, wide, .9; s = np.linspace(.21, .9, 150); a, b, w = curve(top, s), curve(bot, s), curve(wide, s); F.slab(np.stack([0 * s, .5 - s, (a + b) / 2], -1), (1, 0, 0), (0, 0, 1), w, (a - b) / 2, 'body', power=2.3)
    k = np.linspace(0, 1, 90); F.slab(np.stack([0 * k, .5 - .25 * k, .002 + 0 * k], -1), (1, 0, 0), (0, 0, 1), curve([(0, .0085), (.03, .0125), (.5, .0155), (1, .022)], k), curve([(0, .0034), (.5, .0048), (1, .0085)], k), 'saw', power=2.6); rng = np.random.default_rng(2)
    for sg in (1, -1):
        for i in range(25):
            t = .012 + .216 * (i / 24)**.96; x = float(curve([(0, .0085), (.03, .0125), (.5, .0155), (1, .022)], np.array([t / .25]))[0]); long = .0135 * (1 - .32 * i / 24) * rng.uniform(.92, 1.06)
            F.hard.tube([(sg * (x - .003), .5 - t, .002), (sg * (x + long * .6), .5005 - t, .002), (sg * (x + long), .4995 - t, .002)], [(0, .0027), (.6, .0021), (1, .0004)], plain('#d9cdb0', '#b7a783', 60), nu=7, nv=6, share=.003, flat=.55)
    F.paired(.4, -.008, (1, -.1), .17, [(0, .27), (.2, .297), (.5, .37), (.8, .452), (.93, .488), (1, .505)], [(0, .535), (.2, .53), (.5, .52), (.8, .517), (1, .515)], .015, sink=.052, edge=.0072); F.paired(.6, -.008, (1, -.16), .085, [(0, .558), (.4, .588), (.85, .636), (1, .655)], [(0, .69), (.3, .684), (.7, .668), (1, .663)], .009, sink=.03, edge=.0066)
    F.upright([(0, .56), (.3, .585), (.7, .618), (.92, .64), (1, .652)], [(0, .655), (.1, .663), (.35, .642), (.7, .647), (1, .66)], .088, thick=.0095); F.upright([(0, .742), (.3, .763), (.7, .792), (.92, .812), (1, .822)], [(0, .822), (.1, .83), (.35, .81), (.7, .816), (1, .83)], .08, thick=.0085)
    F.upright([(0, .865), (.4, .91), (.8, .962), (1, .99)], [(0, .945), (.2, .95), (.5, .962), (.8, .985), (1, 1.)], .095, z=.0, thick=.008); F.upright([(0, .865), (.5, .895), (1, .925)], [(0, .945), (.4, .945), (1, .938)], .034, z=.004, sign=-1, thick=.007)
    for sg in (1, -1): F.ball((sg * .043, .5 - .292, .0225), (.011, .015, .008), tag='brow')
    F.look(.292, .0255, .0072, '#b9a766', .4, out=.55, rim='#3a3326')
    def extra(p, n, s, v, c):
        x = np.abs(p[..., 0]); z = p[..., 2]; hole = 1 - sstep(.6, 1, np.hypot((s - .325) / .0062, (x - .044) / .0085)); c = mix(c, hexc('#1f1a13'), hole * (z > 0) * .9); low = sstep(.0, -.5, n[..., 2]) * (s > .24)
        for i in range(5): c = mix(c, hexc('#7d6250'), np.exp(-((s - .385 - .0165 * i) / .0018)**2) * (np.abs(x - (.053 - .002 * i)) < .0125) * low * .85)
        saw = 1 - sstep(.235, .25, s); return mix(c, hexc('#8a7a5e'), saw * .35 * sstep(-.2, .3, n[..., 2]))
    def tips(p, n, s, v, k, c): edge = sstep(.1, .2, np.abs(p[..., 0])); k2 = sstep(-.35, .15, n[..., 2]); c = np.where(((s < .56) | (np.abs(p[..., 0]) > .02))[..., None], mix(flat(p, '#e8e0cd'), hexc('#77684c') * (.84 + .3 * fbm(p, 9, 3))[..., None], k2), c); return mix(c, hexc('#a08f6c'), edge * .25 * k2)
    return shark('smalltooth-sawfish', F, '#77684c', '#e8e0cd', (9, .01, -.3, .3, 1), (.318, -1.5, .034, -.004), line=-.3, tips=tips, nose=[(.3, .024, .004, .009)], extra=extra, voxel=.0034, rough=.55)


@life('yellow-stingray')
def _():
    # Urobatis jamaicensis: a round disc, a stout tail with a small leaf-shaped fin at its end and one spine, and a net of dark lines on yellow.
    F = Shark.__new__(Shark); Body.__init__(F)
    F.top, F.bot, F.wide, F.end = [(0, .0), (.1, .042), (.25, .05), (.4, .035), (.55, .02), (.95, .008)], [(0, -.004), (.25, -.018), (.5, -.014), (.95, -.006)], [(0, .02), (.1, .06), (.3, .075), (.5, .04), (.6, .026), (.8, .017), (.95, .009)], .95
    x = np.linspace(-.262, .262, 120); q = np.abs(x) / .262; lead = curve([(0, .0), (.1, .003), (.3, .024), (.55, .068), (.78, .13), (.93, .2), (1, .262)], q); trail = curve([(0, .545), (.2, .54), (.45, .512), (.7, .448), (.88, .37), (1, .285)], q)
    F.slab(np.stack([x, .5 - (lead + trail) / 2, .004 + .012 * q**2], -1), (0, 1, 0), (0, 0, 1), np.maximum((trail - lead) / 2, .004), curve([(0, .027), (.25, .022), (.6, .011), (.9, .0052), (1, .0036)], q), 'disc', nu=60)
    s = np.linspace(.035, .95, 110); a, b, w = curve(F.top, s), curve(F.bot, s), curve(F.wide, s); F.slab(np.stack([0 * s, .5 - s, (a + b) / 2], -1), (1, 0, 0), (0, 0, 1), w, (a - b) / 2, 'body', power=2.1)
    for sg in (1, -1): F.ball((sg * .05, .5 - .135, .034), (.021, .026, .02), tag='brow')
    F.paired(.52, 0, (.9, -.1), .07, [(0, .475), (.6, .49), (1, .53)], [(0, .585), (.5, .59), (1, .565)], .008, sink=.02)
    F.upright([(0, .82), (.5, .85), (1, .93)], [(0, .985), (.5, .985), (1, .965)], .036, z=.002, thick=.0055); F.upright([(0, .84), (.5, .865), (1, .935)], [(0, .985), (.5, .985), (1, .965)], .032, z=0., sign=-1, thick=.0055)
    F.hard.tube([(0, .5 - .745, .013), (0, .5 - .79, .0185), (0, .5 - .84, .019)], [(0, .003), (.6, .0024), (1, .0003)], plain('#d6cba6', '#a99b70', 60), nu=7, nv=10, share=.01, flat=.5)
    for sg in (1, -1): eye(F.hard, (sg * .0635, .5 - .128, .043), .0115, (sg * .85, .25, .55), '#8f7f48', slit=(.75, .36), pupil=.65, white='#4a4128', share=.03)
    from lib import _hash
    def paint(p, n):
        s = .5 - p[..., 1]; x = np.abs(p[..., 0]); up = sstep(-.3, .05, n[..., 2]); q = p * np.array([1, 1, .3]) + (fbm(p, 30, 4)[..., None] - .5) * .012; i = np.floor(q * 96 + 100).astype(np.int64); near = np.full(s.shape, 9.); second = near.copy()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1): k = i + np.array([dx, dy, dz]); o = np.stack([_hash(k[..., 0], k[..., 1], k[..., 2], 3 + j) for j in range(3)], -1); d = np.sqrt((((k + o) - (q * 96 + 100))**2).sum(-1)); second = np.where(d < near, near, np.minimum(second, d)); near = np.minimum(near, d)
        net = 1 - sstep(.1, .38, second - near); big = fbm(p, 9, 8); c = mix(flat(p, '#c9b169'), hexc('#a08a4a'), sstep(.35, .65, fbm(p, 14, 3))); c = mix(c, hexc('#40371f'), net * (.45 + .5 * sstep(.38, .62, big))); pale = 1 - sstep(.24, .42, cells(p * np.array([1, 1, .3]), 13, 6) + (fbm(p, 26, 2) - .5) * 1.1); c = mix(c, hexc('#e6d8a0'), pale * .5)
        c = mix(c, hexc('#4a3f24'), sstep(.56, .7, fbm(p, 6, 21)) * .45); tail = sstep(.56, .62, s); band = sstep(.35, .65, np.abs((s * 21) % 1 - .5) * 2 + (fbm(p, 30, 7) - .5) * .5); c = mix(c, mix(flat(p, '#e0cf97'), hexc('#4b4026'), band), tail * .62)
        hole = 1 - sstep(.6, 1, np.hypot((s - .172) / .0105, (x - .049) / .0145)); c = mix(c, hexc('#17140d'), hole * (p[..., 2] > .01) * .95)
        low = mix(flat(p, '#efe6cf'), hexc('#c9b684'), sstep(.18, .25, np.hypot(x, s - .27)) * .7); low = mix(low, hexc('#3d2a22'), np.exp(-((s - .1 - .8 * x**2) / .0032)**2) * (x < .028) * .85)
        for g in range(5): low = mix(low, hexc('#7a5c4c'), np.exp(-((s - .165 - .021 * g - .1 * (x - .06)) / .0021)**2) * (np.abs(x - (.066 - .004 * g)) < .015) * .8)
        return mix(low, c, up)
    return F.build('yellow-stingray', paint, voxel=.0034, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .3 + (1 - sstep(.0, .4, cells(p, 60, 4))) * .15, bump=.6, rough=.55)


# --- dolphin --------------------------------------------------------------------------------------------
@life('atlantic-spotted-dolphin')
def _():
    # Stenella frontalis: a grown one, with pale spots on the dark back and dark spots on the pale belly, which calves do not have. A
    # slender beak with a white tip, a tall curved fin, and a pale streak that sweeps up towards the fin.
    top = [(0, -.012), (.01, -.007), (.05, -.003), (.068, .002), (.08, .02), (.1, .04), (.14, .057), (.2, .07), (.3, .085), (.42, .092), (.54, .084), (.68, .061), (.8, .038), (.88, .025), (.95, .012)]
    bot = [(0, -.02), (.01, -.028), (.05, -.034), (.08, -.039), (.11, -.05), (.16, -.065), (.25, -.082), (.37, -.09), (.5, -.082), (.64, -.058), (.77, -.031), (.87, -.013), (.95, -.004)]
    F = Shark(top, bot, [(0, .006), (.01, .0125), (.05, .0165), (.068, .021), (.085, .035), (.11, .049), (.16, .063), (.26, .079), (.38, .083), (.52, .069), (.68, .038), (.8, .019), (.88, .0105), (.95, .008)], .95)
    F.joint('flukes', (0, .5 - .905, .006), (1, 0, 0), amp=.3, phase=0.); F.pieces[0]['move'] = [(.9, .99, 'flukes')]
    for sg in (1, -1):
        F.blade((sg * -.004, 0, .005), (sg * .128, 0, .003), [(q, .5 - v) for q, v in [(0, .905), (.3, .918), (.7, .95), (.92, .976), (1, .992)]], [(q, .5 - v) for q, v in [(0, .972), (.12, .984), (.5, .985), (.85, .994), (1, 1.)]], .0095, tag='flukes'); F.pieces[-1]['move'] = [(-2, -1, 'flukes')]
    F.upright([(0, .445), (.25, .475), (.5, .502), (.75, .532), (.92, .559), (1, .578)], [(0, .572), (.15, .562), (.4, .557), (.7, .566), (.9, .579), (1, .588)], .108, thick=.0105)
    def move(sg, c, o):
        s = f'{sg}'; r = c + o * .02; F.joint('flipper' + s, r, (0, sg, .25), amp=.14, phase=.5, bias=.05); F.joint('tip' + s, r + o * .065, (0, sg, .2), 'flipper' + s, amp=.12, phase=-.5); return [(.14, .3, 'flipper' + s), (.45, .72, 'tip' + s)]
    F.paired(.235, -.045, (.72, -.7), .145, [(0, .198), (.2, .212), (.5, .24), (.8, .283), (.94, .309), (1, .326)], [(0, .262), (.15, .272), (.4, .288), (.7, .311), (.9, .328), (1, .335)], .0095, move=move)
    F.look(.146, -.012, .0068, '#2a1c14', .6, out=.45, rim='#15110f'); smile = [(-.01, -.0165), (.02, -.0195), (.06, -.0235), (.1, -.026), (.125, -.0215)]
    def paint(p, n):
        s, v, k = F.places(p, n, -.02, .2); z = p[..., 2]; m = fbm(p, 8, 2) - .5; q = p * np.array([1, .55, 1])
        c = mix(flat(p, '#d8d9d6'), hexc('#8d9296'), sstep(-.62, -.12, v + m * .3)); cape = .12 + .3 * sstep(.5, .75, s) - .1 * sstep(.05, .3, s) * (1 - sstep(.3, .5, s)); c = mix(c, hexc('#41474d'), sstep(cape - .12, cape + .16, v + m * .2)); fin = np.maximum(sstep(.0, .01, z - curve(top, np.clip(s, 0, .95))), sstep(.88, .92, s)); c = mix(c, hexc('#41474d'), fin)
        streak = np.exp(-((v - (.1 + 1.5 * (s - .3))) / .13)**2) * sstep(.2, .32, s) * (1 - sstep(.44, .56, s)); c = mix(c, hexc('#a9aeb0'), streak * .55)
        side = 1 - sstep(1.02, 1.4, F.near(p, 'pair')[0]); c = mix(c, hexc('#54595e'), side)
        grow = sstep(.1, .2, s); a = 1 - sstep(.2, .4, cells(q, 104, 3) + (fbm(p, 120, 6) - .5) * .5 + (noise(p, 14, 5) - .5) * .6); c = mix(c, hexc('#d9dcdb'), a * grow * sstep(-.25, .15, v) * .85 * (1 - fin * .8) * (1 - side)); b = 1 - sstep(.24, .46, cells(q, 84, 9) + (fbm(p, 110, 7) - .5) * .5 + (noise(p, 12, 8) - .5) * .5); c = mix(c, hexc('#3c4146'), b * grow * (1 - sstep(-.3, .25, v)) * .85 * (1 - side))
        beak = 1 - sstep(.055, .075, s); c = mix(c, mix(flat(p, '#c9cac8'), hexc('#4a5055'), sstep(-.1, .5, v)), beak); c = mix(c, hexc('#f1f1ee'), (1 - sstep(.012, .03, s + m * .02)) * .95); band = np.exp(-((z + .012 + .06 * (s - .1)) / .006)**2) * sstep(.07, .085, s) * (1 - sstep(.13, .15, s)); c = mix(c, hexc('#33383d'), band * .7)
        c = mix(c, hexc('#1d1e21'), F.line(s, z, smile, .003) * .9); d = np.hypot(p[..., 0], (s - .118) * 1.6); c = mix(c, hexc('#1b1c1f'), np.exp(-((d - .0075) / .0016)**2) * (s > .116) * (z > 0) * .8); return c * grain(p, .06)
    def relief(p, n): s, v, h = F.frame(p); return fbm(p, 60, 3) * .12 - F.line(s, p[..., 2], smile, .003) * 1.5
    return F.build('atlantic-spotted-dolphin', paint, voxel=.0034, soft=2, relief=relief, bump=.5, rough=.35)


# --- seahorse and squid ---------------------------------------------------------------------------------
@life('lined-seahorse', 'z')
def _():
    # Hippocampus erectus: upright, with a deep chest, 11 bony rings on the body, a short snout, a low crown, and thin pale lines that
    # follow the curve of the neck. Its tail is wound round a blade of turtle grass, which is part of the model.
    b = Body(); stem = lambda z: np.array([.012, .075 + .02 * z + .34 * max(z - .2, 0)**1.5, z]); g = np.random.default_rng(3)
    spine = [(0, .03, .905), (0, -.005, .885), (0, -.032, .835), (0, -.035, .77), (0, -.018, .69), (0, -.004, .61), (0, -.012, .53), (0, -.038, .45), (0, -.06, .37), (0, -.062, .29), (0, -.038, .215), (0, .002, .165)]
    turns = [stem(.15 - .105 * k) + .0265 * np.array([math.sin(k * 11.5 + .2), -math.cos(k * 11.5 + .2), 0]) for k in np.linspace(.05, 1, 22)]
    path = np.array(spine + [tuple(q) for q in turns]); step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; n = 230; t = np.linspace(0, 1, n); L = step[-1]; path = np.stack([curve(list(zip(step / L, path[:, i])), t) for i in range(3)], -1); d = t * L
    ring = .5 - .5 * np.cos(2 * PI * np.where(d < .5, d / .042, 11.9 + (d - .5) / .0275)); ridge = 1 + (.085 * sstep(.09, .14, d) * (1 - .3 * sstep(.6, 1., d))) * ring
    wide = curve([(0, .026), (.06, .027), (.12, .025), (.2, .034), (.3, .043), (.38, .042), (.46, .03), (.55, .0215), (.7, .0165), (.9, .012), (L, .0052)], d) * ridge
    deep = curve([(0, .03), (.06, .036), (.12, .038), (.2, .06), (.3, .077), (.38, .068), (.46, .041), (.55, .026), (.7, .0185), (.9, .0125), (L, .0052)], d) * ridge
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.zeros((n, 3)); X[:, 0] = 1; X = X - T * (X * T).sum(1, keepdims=True); X /= np.linalg.norm(X, axis=1, keepdims=True)
    for i in range(1, n):
        if X[i] @ X[i - 1] < 0: X[i] *= -1
    Z = np.cross(X, T); C = path + Z * 0; F = Swim.__new__(Swim); F.pieces = b.pieces; F.slab(C, X, Z, wide, deep, 'trunk', nu=36, power=2.25)
    head = [(0, .0, .902), (0, .04, .902), (0, .075, .885), (0, .1, .866), (0, .15, .832), (0, .182, .811)]
    b.loft(head, [(0, .024), (.2, .034), (.4, .029), (.55, .017), (.8, .0125), (.93, .015), (1, .013)], [(0, .03), (.2, .045), (.4, .039), (.55, .021), (.8, .015), (.93, .02), (1, .016)], tag='head', nv=60)
    b.loft([(0, .012, .93), (0, .004, .965)], [(0, .017), (.6, .012), (1, .016)], [(0, .02), (.6, .015), (1, .019)], tag='head', nv=20)
    skin = plain('#a8752f', '#5b3a18', 40)
    for a in range(5): k = a * 2 * PI / 5 + .3; q = np.array([math.sin(k) * .013, .003 + math.cos(k) * .016, .963]); b.hard.tube([q, q + [math.sin(k) * .008, math.cos(k) * .009, .017]], [(0, .0056), (1, .001)], skin, nu=6, nv=5, share=.004)
    for sg in (1, -1):
        eye(b.hard, (sg * .0285, .062, .902), .0145, (sg, .25, .1), '#c98f2e', pupil=.34, white='#6d431b'); b.ball((sg * .024, .06, .904), (.012, .021, .02), tag='head')
        b.hard.tube([(sg * .02, .045, .925), (sg * .031, .04, .944), (sg * .033, .036, .958)], [(0, .0055), (1, .0008)], skin, nu=6, nv=6, share=.004); b.hard.tube([(sg * .025, .02, .87), (sg * .038, .02, .862)], [(0, .006), (1, .0008)], skin, nu=6, nv=5, share=.004)
    # Blunt knobs where the rings cross the ridges, and a few threads of skin.
    at = np.r_[np.arange(.105, .5, .042), np.arange(.5, .9, .0275)]
    for j, q in enumerate(at):
        i = int(np.argmin(np.abs(d - q))); w, h = wide[i], deep[i]; big = (1.5 if j % 3 == 0 else 1.) * (1 - .55 * sstep(.45, .9, q))
        for a in ((.75, .72), (-.75, .72), (.95, -.35), (-.95, -.35)):
            c = C[i] + X[i] * a[0] * w * .97 + Z[i] * a[1] * h * .97; o = X[i] * a[0] + Z[i] * a[1]; o /= np.linalg.norm(o); b.hard.tube([c - o * .004, c + o * .008 * big, c + o * .0125 * big], [(0, .0065 * big**.5), (.6, .0036), (1, .0009)], skin, nu=6, nv=5, share=.003)
    web_ = web('#b98a45', '#dcc08a', '#6b4419', 17, .86, .1); i0, i1 = int(np.argmin(np.abs(d - .355))), int(np.argmin(np.abs(d - .465))); back = -1 if Z[i0][1] > 0 else 1
    def fin(a): i = i0 + (i1 - i0) * a; k = int(i); return C[k] + Z[k] * back * deep[k] * .93
    F.hard = b.hard; F.rays(fin, lambda a: fin(a) + np.array([0, -.052 * (math.sin(PI * (.12 + .82 * a))**.6), .012 - .03 * a]), web_, na=30, nb=5, thick=.003)
    for sg in (1, -1): F.rays(lambda a: np.array([sg * .031, -.004 - .006 * a, .885 - .036 * a]), lambda a: np.array([sg * (.05 + .006 * math.sin(PI * a)), -.032 - .012 * math.sin(PI * a), .893 - .054 * a]), web_, na=16, nb=4, thick=.0024)
    leaf = lambda p, a, u: mix(mix(flat(p, '#5f8a34'), hexc('#8aa84a'), sstep(.3, .8, a)), hexc('#a08a58'), sstep(.5, .7, fbm(p, 24, 6)) * .5) * (.86 + .2 * np.abs(np.sin(u * 40)))[..., None]
    for w, zz, off in ((.0135, .8, 0.), (.011, .5, .03)): b.hard.tube([stem(z) + np.array([off * 1.2 * min(1, z * 3) + off, off * z, 0]) for z in np.linspace(0, zz, 12)], [(0, w * .75), (.15, w), (.9, w * .9), (1, w * .3)], leaf, nu=9, nv=26, share=.06, flat=.16)
    def coat(p, nrm):
        near = np.full(len(p), 9.); off = np.zeros(len(p)); along = np.zeros(len(p))
        for i in range(0, n, 2): q = p - C[i]; e = (q * q).sum(1); m = e < near; near[m] = e[m]; off[m] = q[m] @ Z[i] / deep[i]; along[m] = d[i]
        c = mix(flat(p, '#b07a30'), hexc('#6f4519'), sstep(.38, .68, fbm(p, 11, 2)) * .8); c = mix(c, hexc('#d9a85a'), sstep(.0, -.9, off * back) * .45); headz = sstep(.865, .885, p[:, 2]) * sstep(-.03, .0, p[:, 1])
        lines = np.abs(((off + .06 * np.sin(along * 60)) * 6) % 1 - .5) * 2; c = mix(c, hexc('#f0dfb4'), (1 - sstep(.16, .34, lines)) * (1 - sstep(.3, .46, along)) * (1 - headz) * .8); rings = .5 - .5 * np.cos(2 * PI * np.where(along < .5, along / .042, 11.9 + (along - .5) / .0275)); c = c * (.74 + .34 * rings * (1 - headz) + .3 * headz)[..., None]
        c = mix(c, hexc('#f3e6c4'), (1 - sstep(.16, .28, cells(p, 42, 5))) * .6); saddle = np.exp(-((along - .24) / .028)**2) + np.exp(-((along - .43) / .024)**2) + np.exp(-((along - .66) / .03)**2); c = mix(c, hexc('#4a2c12'), saddle * .4); r = np.hypot(p[:, 1] - .062, p[:, 2] - .902); rays = .5 + .5 * np.cos(np.arctan2(p[:, 2] - .902, p[:, 1] - .062) * 11)
        return mix(c, hexc('#f2e2b8'), headz * rays * sstep(.016, .02, r) * (1 - sstep(.024, .036, r)) * .75) * grain(p, .12, 60)
    return b.build('lined-seahorse', coat, voxel=.0036, soft=2, relief=lambda p, m: fbm(p, 55, 3) * .5 + (1 - np.minimum(cells(p, 48, 5), .6)) * .4, bump=.9, rough=.55)


@life('caribbean-reef-squid')
def _():
    # Sepioteuthis sepioidea: fins that run along almost the whole mantle, very large eyes, and short arms that it holds together
    # in a point. Bronze to violet, with rows of pale spots.
    F = Shark.__new__(Shark); Body.__init__(F); F.end = .6
    F.top, F.bot, F.wide = [(0, .008), (.03, .028), (.1, .05), (.25, .072), (.42, .081), (.55, .078), (.6, .066)], [(0, -.006), (.03, -.026), (.1, -.047), (.25, -.068), (.42, -.077), (.55, -.074), (.6, -.06)], [(0, .008), (.03, .034), (.1, .06), (.25, .082), (.42, .091), (.55, .088), (.6, .076)]
    F.trunk(F.top, F.bot, F.wide, 0, .6, 2., 110); F.loft([(0, -.06, .0), (0, -.13, -.002), (0, -.185, -.008), (0, -.24, -.016)], [(0, .062), (.35, .066), (.6, .056), (1, .036)], [(0, .05), (.35, .055), (.6, .047), (1, .034)], tag='head')
    for sg in (1, -1):
        x = np.linspace(.045, .205, 60); q = (x - .045) / .16; lead = curve([(0, .015), (.3, .05), (.6, .13), (.85, .235), (1, .33)], q); trail = curve([(0, .585), (.3, .57), (.6, .535), (.85, .47), (1, .37)], q)
        F.slab(np.stack([sg * x, .5 - (lead + trail) / 2, .004 + .022 * q**2 + .009 * np.sin(q * 5)], -1), (0, 1, 0), (0, 0, 1), np.maximum((trail - lead) / 2, .003), curve([(0, .02), (.2, .0085), (.6, .0046), (1, .0034)], q), 'fin')
        F.ball((sg * .056, -.135, -.002), (.026, .043, .04), tag='lid'); eye(F.hard, (sg * .0605, -.135, -.002), .0315, (sg, .04, .05), '#9fd0b8', pupil=.44, white='#2f6f6a', share=.06)
    # Eight arms round the mouth, and two longer tentacles tucked between them.
    for i in range(10):
        a = (i + .5) * 2 * PI / 8 if i < 8 else (PI * .5 if i == 8 else PI * 1.5); long = (.2 + .05 * (1 - math.cos(a)) / 2 + .012 * math.sin(i * 5)) if i < 8 else .265; r = .024 if i < 8 else .03; o = np.array([math.sin(a), 0, math.cos(a)]); c = np.array([0, -.225, -.014]) + o * r
        F.loft([c + [0, .02, 0], c + o * .007 + [0, -long * .4, -.008], c + o * .001 + [0, -long * .75, -.024], c - o * .008 + [0, -long, -.046]], [(0, .0135 if i < 8 else .009), (.4, .0115 if i < 8 else .007), (.8, .0068), (1, .002)], tag='arm', nu=14, nv=36)
    F.loft([(0, -.09, -.055), (0, -.135, -.062)], [(0, .026), (1, .017)], [(0, .02), (1, .013)], tag='funnel', nv=16)
    def paint(p, n):
        s = .5 - p[:, 1]; x = np.abs(p[:, 0]); up = sstep(-.55, .5, n[:, 2] + (fbm(p, 7, 2) - .5) * .4); c = mix(flat(p, '#d9c3b4'), hexc('#8d5f3c'), up); c = mix(c, hexc('#6f5a86'), sstep(.3, .75, .5 + .3 * np.sin(s * 17 - 4.2) + (fbm(p, 13, 7) - .5) * .8) * up * .5); mid = np.exp(-(x / .03)**2) * (s < .6) * up; c = mix(c, hexc('#4c3420'), mid * .55)
        speck = 1 - sstep(.2, .36, cells(p, 95, 4)); c = mix(c, hexc('#5f2f1f'), speck * .4); spot = 1 - sstep(.13, .2, cells(p * np.array([1, 1, .6]), 27, 9)); c = mix(c, hexc('#f4ecd4'), spot * up * (s < .62) * .9); fin = sstep(.088, .1, x) * (s < .6); c = mix(c, mix(flat(p, '#dccabb'), hexc('#a98a6c'), up), fin * .7); c = mix(c, hexc('#8fd6d0'), fin * np.exp(-((x - .1) / .011)**2) * .22)
        collar = np.exp(-((s - .6 + .02 * np.cos(p[:, 0] * 20)) / .005)**2); c = mix(c, hexc('#3b271a'), collar * .6); eye_ = np.hypot(p[:, 1] + .135, p[:, 2] + .002); c = mix(c, hexc('#9fe0d2'), np.exp(-((eye_ - .0375) / .006)**2) * (x > .035) * .75); c = mix(c, hexc('#d9a24a'), sstep(.66, .74, s) * (.35 + .3 * up)); stripe = np.abs((np.arctan2(p[:, 0], p[:, 2] + .02) * 8 / (2 * PI)) % 1 - .5) * 2; return mix(c, hexc('#6f4428'), sstep(.7, .8, s) * (1 - sstep(.0, .3, stripe)) * .5) * grain(p, .08, 60)
    return F.build('caribbean-reef-squid', paint, voxel=.0034, soft=3, relief=lambda p, n: fbm(p, 60, 3) * .3, bump=.4, rough=.3)


# --- lobster --------------------------------------------------------------------------------------------
@life('caribbean-spiny-lobster')
def _():
    # Panulirus argus: no claws. Two curved horns over the eyes, spines that point forwards, very long and thick antennae, and two pale
    # spots on each side of the tail. Its ten legs walk in turn.
    b = Body(); H = b.hard; g = np.random.default_rng(6); shell = plain('#6d5a34', '#3d3320', 60); horn = plain('#c98a3a', '#4a3a22', 50, .5)
    def spike(c, d, long, r, paint=horn): c = np.array(c, float); d = np.array(d, float); d /= np.linalg.norm(d); H.tube([c - d * r, c + d * long * .55, c + d * long], [(0, r), (.55, r * .6), (1, r * .08)], paint, nu=7, nv=6, share=.004)
    b.loft([(0, .2, .012), (0, .17, .016), (0, .1, .02), (0, .0, .018), (0, -.07, .012)], [(0, .028), (.12, .043), (.4, .057), (.75, .06), (1, .05)], [(0, .026), (.12, .042), (.4, .055), (.75, .055), (1, .043)], tag='shell', nv=70, nu=40)
    # Six rings of the tail, each one tucked under the ring in front, and a fan.
    ys = [-.065, -.107, -.152, -.198, -.243, -.285]; b.joint('tail', (0, -.1, .0), (1, 0, 0), amp=.03, rest=.06)
    for i, y in enumerate(ys):
        w, h, z = .05 - .0036 * i, .039 - .0032 * i, .009 - .003 * i; b.loft([(0, y + .012, z), (0, y - .015, z - .001), (0, y - .046, z - .004)], [(0, w * .9), (.35, w), (.8, w * .985), (1, w * .86)], [(0, h * .9), (.35, h), (.8, h * .98), (1, h * .84)], move=[(-2, -1, 'tail')] if i else None, tag='tail', nv=26, nu=36, power=2.2)
        for sg in (1, -1): b.loft([(sg * w * .9, y - .012, z - .012), (sg * w * 1.02, y - .026, z - .03), (sg * w * .96, y - .04, z - .046)], [(0, .012), (.5, .009), (1, .002)], [(0, .006), (1, .003)], move=[(-2, -1, 'tail')] if i else None, tag='side', nu=12, nv=16)
    for k, (a, long) in enumerate([(0, .1), (.5, .102), (-.5, .102), (.98, .094), (-.98, .094)]):
        o = np.array([math.sin(a), -math.cos(a), -.06]); c = np.array([math.sin(a) * .016, -.318, -.008]); b.loft([c, c + o * long * .5, c + o * long], [(0, .012), (.4, .021), (.8, .0275), (1, .0215)], [(0, .008), (.5, .0042), (1, .0036)], move=[(-2, -1, 'tail')], tag='fan', nu=20, nv=26)
    for sg in (1, -1):
        s = f'{sg}'; b.loft([(sg * .018, .188, .042), (sg * .024, .212, .058), (sg * .0245, .245, .083), (sg * .019, .272, .1)], [(0, .0125), (.4, .0092), (.8, .0046), (1, .0012)], tag='horn', nu=14, nv=24)
        b.loft([(sg * .02, .19, .03), (sg * .036, .208, .041)], [(0, .008), (1, .007)], tag='shell', nu=12, nv=10); eye(H, (sg * .041, .213, .044), .0125, (sg, .5, .3), '#23160f', pupil=.3, white='#120c08')
        # The antennae: three thick, spiny pieces and a long whip.
        r = np.array([sg * .034, .185, -.002]); b.joint('feeler' + s, r, (0, 0, 1), amp=.1, phase=sg * .8, rest=0, rests=[sg * v for v in (0, .06, .1, .05, 0, -.05, -.08, -.04)]); A = [r, r + [sg * .012, .034, .008], r + [sg * .035, .066, .024], r + [sg * .058, .096, .044]]
        b.loft(A, [(0, .02), (.3, .0215), (.36, .0185), (.62, .0185), (.68, .0155), (1, .0145)], move=[(.02, .2, 'feeler' + s)], tag='feeler', nu=18, nv=44)
        whip = [A[-1] - np.array([sg * .008, .012, .007]), A[-1] + [sg * .05, .075, .05], A[-1] + [sg * .15, .16, .11], A[-1] + [sg * .29, .2, .15], A[-1] + [sg * .44, .19, .15]]; stripes = lambda p, a, u: mix(mix(flat(p, '#8d5b34'), hexc('#3a2a20'), sstep(.35, .65, np.abs((a * 26) % 1 - .5) * 2)), hexc('#e2c9a0'), (1 - sstep(.2, .3, np.abs(u - .25))) * .35)
        H.tube(whip, [(0, .0115), (.15, .0095), (.6, .005), (1, .0009)], stripes, nu=9, nv=60, share=.12); moves(H, 1, b.joints, 'feeler' + s)
        for q in range(9): u = .06 + .105 * q; i = min(int(u * 3), 2); c = A[i] + (A[i + 1] - A[i]) * (u * 3 - i); spike(c + np.array([sg * .013 * (1 if q % 2 else -.4), -.004, .012]), (sg * .5, .9, .5), .015, .0036); moves(H, 1, b.joints, 'feeler' + s)
        for tt in (0, 1): H.tube([(sg * .012, .2, .008), (sg * .022, .25, .02 + .012 * tt), (sg * (.03 + .012 * tt), .3, .05), (sg * (.045 + .03 * tt), .355, .1 + .03 * tt)], [(0, .006), (.55, .0042), (.6, .0025), (1, .0007)], plain('#a57a3e', '#2f2a26', 80), nu=7, nv=26, share=.02)
        for i in range(5):
            # Legs: the hip swings it forwards and back, and the knee lifts the foot on the way forwards.
            y = .135 - .05 * i; lean = (.075, .035, -.005, -.045, -.085)[i]; hip = np.array([sg * .036, y, -.022]); knee = hip + np.array([sg * (.098 + .012 * (2 - abs(i - 2))), lean * .75, .045]); foot = np.array([sg * (.185 + .014 * (2 - abs(i - 2))), y + lean * 1.6, -.118]); shin = knee + (foot - knee) * .62 + np.array([sg * .012, 0, 0]); u = f'{i}{sg}'
            # `beat` runs from 0 to 1. For the first five eighths the foot is on the ground and moves back.
            ph = (i * .4 + (0 if sg > 0 else .5)) % 1; swing, lift = [], []
            for k in range(16): f = (k / 16 + ph) % 1; on = f < .625; e = f / .625 if on else (f - .625) / .375; swing.append(sg * .2 * ((1 - 2 * e) if on else (-math.cos(e * PI)))); lift.append(0. if on else sg * -.34 * math.sin(e * PI))
            b.joint('hip' + u, hip, (0, 0, 1), keys=swing); b.joint('knee' + u, knee, (0, 1, 0), 'hip' + u, keys=lift)
            b.loft([hip, (hip + knee) / 2 + [0, 0, .012], knee, shin, foot], [(0, .0115), (.2, .0095), (.42, .0085), (.5, .0098), (.6, .0075), (.8, .0058), (.95, .003), (1, .0012)], move=[(.02, .12, 'hip' + u), (.42, .52, 'knee' + u)], tag='leg', nu=14, nv=48)
    # Spines on the shell, in rows, all pointing forwards.
    for i in range(7):
        for sg in (1, -1):
            for a, k in ((.28, 1.), (.75, .85), (1.2, .7)): y = .165 - .034 * i - .008 * (a > .5); w = float(curve([(-.07, .05), (.0, .06), (.1, .057), (.17, .043)], np.array([y]))[0]); spike((sg * w * math.sin(a) * .97, y, .018 + w * .95 * math.cos(a)), (sg * math.sin(a) * .5, 1., .55 * math.cos(a)), (.017 - .0012 * i) * k, .0042 * k)
    def paint(p, n):
        x = np.abs(p[:, 0]); y, z = p[:, 1], p[:, 2]; m = fbm(p, 14, 2); c = mix(flat(p, '#7c6436'), hexc('#3e3a26'), sstep(.38, .62, m)); c = mix(c, hexc('#a8602c'), sstep(.52, .7, fbm(p, 22, 8)) * .6); c = mix(c, hexc('#d9c48a'), (1 - sstep(.16, .28, cells(p, 34, 3))) * .7); c = mix(c, hexc('#cdb98a'), sstep(-.2, -.8, n[:, 2]) * (x < .05) * .55)
        rings = np.zeros(len(p)); 
        for i, q in enumerate(ys): rings = np.maximum(rings, np.exp(-((y - q + .043) / .0035)**2)); c = mix(c, hexc('#d9b25a'), np.exp(-((y - q + .036) / .003)**2) * .55 * (y < -.06) * (x < .06))
        c = mix(c, hexc('#241f17'), rings * .7 * (y < -.06))
        for q, r in ((ys[1] - .018, .0105), (ys[5] - .018, .008)): d = np.hypot(y - q, z - .017) / r; c = mix(c, hexc('#1f1a14'), (1 - sstep(1.2, 1.5, d)) * (x > .02)); c = mix(c, hexc('#f4ecc8'), (1 - sstep(.8, 1., d)) * (x > .02))
        leg, along = b.near(p, 'leg'); leg = 1 - sstep(1.05, 1.5, leg); st = sstep(-.1, .1, n[:, 1] * .6 + n[:, 2] * .5); lc = mix(flat(p, '#c97f2a'), hexc('#3b4a55'), st); lc = mix(lc, hexc('#e6c37a'), np.exp(-((along - .47) / .03)**2) * .7); c = mix(c, lc, leg)
        fan, al = b.near(p, 'fan'); fan = 1 - sstep(1.05, 1.5, fan); fc = mix(flat(p, '#b07a38'), hexc('#3a4038'), sstep(.35, .6, al)); fc = mix(fc, hexc('#d9a84a'), np.exp(-((al - .9) / .035)**2)); fc = fc * (.8 + .3 * np.abs(np.sin(np.arctan2(p[:, 0], -y - .3) * 34)))[:, None]; c = mix(c, fc, fan)
        h, al = b.near(p, 'horn'); h = 1 - sstep(1.05, 1.5, h); return mix(c, mix(flat(p, '#d99a45'), hexc('#2b2119'), sstep(.3, .8, np.abs((al * 5) % 1 - .5) * 2)), h) * grain(p, .06, 40)
    return b.build('caribbean-spiny-lobster', paint, voxel=.0038, soft=1, relief=lambda p, n: (1 - np.minimum(cells(p, 46, 2), .7)) * .5 + fbm(p, 40, 3, 2) * .2, bump=.5, rough=.45)


# --- pelican --------------------------------------------------------------------------------------------
@life('brown-pelican')
def _():
    # Pelecanus occidentalis: a grown bird in flight, with its head drawn back on its shoulders, a very long bill with a pouch under
    # it, broad wings with open fingers at the ends, and a dark belly. Each long feather is a piece of its own.
    b = Body(); H = b.hard; g = np.random.default_rng(8)
    b.loft([(0, .17, -.012), (0, .1, -.018), (0, .0, -.012), (0, -.12, .002), (0, -.24, .014), (0, -.31, .02)], [(0, .03), (.15, .062), (.4, .08), (.65, .07), (.88, .036), (1, .018)], [(0, .035), (.15, .062), (.4, .075), (.65, .06), (.88, .027), (1, .012)], tag='body', nv=80, nu=40)
    b.loft([(0, .1, .0), (0, .155, -.034), (0, .195, -.02), (0, .188, .022), (0, .2, .05), (0, .238, .058)], [(0, .05), (.25, .04), (.5, .031), (.75, .027), (1, .024)], tag='neck', nv=60); b.ball((0, .232, .056), (.0265, .045, .0285), tag='head')
    b.loft([(0, .25, .052), (0, .35, .04), (0, .45, .027), (0, .497, .015), (0, .5, .008)], [(0, .015), (.3, .0098), (.8, .0092), (.94, .0085), (1, .003)], [(0, .014), (.3, .0072), (.8, .005), (.94, .006), (1, .004)], tag='bill', nv=60, nu=20)
    b.loft([(0, .235, .034), (0, .3, .022), (0, .38, .018), (0, .485, .014)], [(0, .016), (.25, .0125), (.6, .0085), (1, .004)], [(0, .017), (.2, .024), (.5, .015), (.8, .0065), (1, .003)], tag='pouch', nv=50, nu=20)
    for sg in (1, -1): eye(H, (sg * .0225, .2475, .064), .0062, (sg, .35, .15), '#d9d2b0', pupil=.45, white='#a86a62')
    vane = lambda c, tip, edge: (lambda p, a, u, C=hexc(c), T=hexc(tip), E=hexc(edge): mix(mix(np.broadcast_to(C, p.shape), T, sstep(.55, 1., a)), E, sstep(.7, .98, np.abs(u - .5) * 2) * .6) * (.86 + .24 * noise(np.stack([a * 5 + u * 16, u * 30, 0 * a], -1), 2.))[..., None] * (1 - .35 * np.exp(-((u - .5) / .03)**2))[..., None])
    def feather(root, tip, wide, up, paint, sag=.0, point=.5):
        """A long, thin blade with a middle rib: root, tip, half its width, and the direction that it faces."""
        k = np.linspace(0, 1, 9); root, tip, up = (np.array(q, float) for q in (root, tip, up)); d = tip - root; side = np.cross(d, up); side /= np.linalg.norm(side); up = np.cross(side, d); up /= np.linalg.norm(up); w = wide * np.sqrt(np.clip(1 - np.clip((k - point) / (1 - point), 0, 1)**2, 0, 1)) * (.45 + .55 * sstep(0, .25, k)) + .0006; C = root + d * k[:, None] - up * (sag * k * k)[:, None]
        rows = [C + side * (w * q)[:, None] + up * h for q, h in ((-1, -.0004), (0, .0022), (1, -.0004), (0, -.0012), (-1, -.0004))]; H.add(np.stack(rows, 0), lambda p, u, v: paint(p, v, np.where(u < .5, u * 2, 2 - u * 2)), .012)
    dark, mid = vane('#3f3833', '#26211f', '#1b1817'), vane('#5f5750', '#453e39', '#a8a096'); silver = vane('#8d857a', '#a39a8c', '#d6cfc0'); grey = vane('#77706a', '#958d82', '#c4bcae')
    for sg in (1, -1):
        s = f'{sg}'; P = lambda x, y, z: np.array([sg * x, y, z]); root, elbow, wrist, hand = P(.045, .085, .03), P(.225, .03, .062), P(.43, .115, .066), P(.555, .1, .06)
        b.joint('wing' + s, P(.05, .06, .03), (0, -sg, 0), amp=.48, phase=0, bias=.06); b.joint('hand' + s, wrist, (.0, -sg, 0), 'wing' + s, amp=.36, phase=-.9, bias=-.02); ramp = [(.04, .09, 'wing' + s), (.4, .47, 'hand' + s)]
        b.loft([root - [sg * .03, 0, 0], root, elbow, wrist, hand], [(0, .06), (.18, .05), (.45, .034), (.8, .024), (1, .008)], [(0, .03), (.18, .024), (.45, .0165), (.8, .0115), (1, .005)], move=[(.12, .26, 'wing' + s), (.72, .82, 'hand' + s)], tag='arm', nv=70, nu=24, up=(0, 0, 1))
        n0 = len(H.parts); lead = lambda x: float(curve([(.05, .1), (.225, .05), (.43, .125), (.56, .105)], np.array([x]))[0]); high = lambda x: float(curve([(.05, .034), (.225, .066), (.43, .068), (.56, .061)], np.array([x]))[0])
        for i in range(19):  # the inner wing, from the body to the wrist
            t = i / 18; x = .065 + .365 * t; feather(P(x, lead(x) - .02, high(x) - .004), P(x + .008 + .04 * t, lead(x) - .215 - .015 * math.sin(t * PI) + .012 * t, high(x) - .02), .0165, (0, 0, 1), mid, .004, .72)
        for i in range(10):  # the fingers
            t = i / 9; x = .44 + .115 * t; a = curve([(0, -1.42), (.4, -1.0), (.75, -.62), (1, -.33)], np.array([t]))[0]; long = float(curve([(0, .215), (.5, .3), (.8, .33), (1, .3)], np.array([t]))[0]); r = P(x, lead(x) - .012, high(x) - .003); feather(r, r + P(math.cos(a), math.sin(a), .06 + .05 * t) * long, .0135, (0, 0, 1), dark, -.004, .55)
        for row, (cnt, back, wide_, pt, dz) in enumerate([(20, .115, .0155, silver, .0045), (18, .066, .0155, grey, .0085)]):  # two rows that cover their roots
            for i in range(cnt): t = i / (cnt - 1); x = .06 + .49 * t; b_ = back * (1 - .25 * sstep(.75, 1, t)); a = -1.5 + .75 * sstep(.75, 1., t); feather(P(x, lead(x) + .008 - .01 * row, high(x) + dz), P(x + math.cos(a) * b_, lead(x) + math.sin(a) * b_, high(x) + dz - .006), wide_, (0, 0, 1), pt, .003, .5)
        for i in range(17): t = i / 16; x = .06 + .47 * t; feather(P(x, lead(x) + .0, high(x) - .011), P(x + .01, lead(x) - .1 + .02 * t, high(x) - .014), .0165, (0, 0, -1), mid, 0, .6)
        for part in H.parts[n0:]:  # a feather is stiff: it moves as one piece with the place where it is rooted
            part['move'] = lambda p, k=b.joints.weigh(np.array([np.abs(part['P'][:, 0, 0]).mean()]), ramp)[0]: np.broadcast_to(k, (len(p), 3)).copy()
        b.loft([P(.026, -.2, -.022), P(.028, -.27, -.012), P(.03, -.325, -.006)], [(0, .008), (.5, .0065), (.62, .013), (1, .017)], [(0, .008), (.5, .006), (1, .003)], tag='foot', nu=14, nv=20)
    for i in range(11): a = (i - 5) / 5 * .52; feather((math.sin(a) * .016, -.285, .02 - .002 * abs(i - 5)), (math.sin(a) * .15, -.285 - math.cos(a) * .125, .012), .0135, (0, 0, 1), mid, .003, .7)
    def paint(p, n):
        y, z = p[:, 1], p[:, 2]; q = p * np.array([1, .3, 1]); up = sstep(-.25, .3, n[:, 2]); c = mix(flat(p, '#352c27'), hexc('#8b8378'), up); streak = noise(p * np.array([1, .12, 1]), 150, 3); c = c * (.78 + .44 * streak)[:, None]; c = mix(c, hexc('#cfc7b8'), sstep(.62, .8, streak) * up * .45)
        near = lambda tag: 1 - sstep(1.02, 1.35, b.near(p, tag)[0]); c = mix(c, hexc('#4e463f') * (.8 + .4 * streak)[:, None], near('arm') * (1 - up) * .8); c = mix(c, hexc('#39383a'), near('foot'))
        nk = near('neck') * sstep(.09, .15, y); hind = sstep(.02, -.03, (y - .2) + (n[:, 1]) * .02); w = mix(flat(p, '#efe9da'), hexc('#5a2f1e'), sstep(-.1, -.55, n[:, 1]) * sstep(-.02, .03, z)); c = mix(c, w, nk); c = mix(c, hexc('#4a3a30'), nk * (1 - sstep(-.045, -.02, z)) * .7)
        h = near('head'); c = mix(c, hexc('#f3ead0'), h); c = mix(c, hexc('#ead27a'), h * sstep(.066, .082, z) * .75); face = h * sstep(.244, .252, y); c = mix(c, hexc('#5d4a4a'), face * .8)
        bill, al = b.near(p, 'bill'); bl = 1 - sstep(1.05, 1.4, bill); bc = mix(flat(p, '#cfc3a4'), hexc('#8f8a80'), sstep(.0, .5, fbm(p * np.array([1, .2, 1]), 50, 4)) * .6); bc = mix(bc, hexc('#c9563a'), sstep(.55, .95, al) * .65); pouch, al2 = b.near(p, 'pouch'); po = (1 - sstep(1.05, 1.4, pouch)) * (y > .245); pc = mix(flat(p, '#5a4a3a'), hexc('#8f3a2a'), 1 - sstep(.0, .35, al2)) * (.8 + .4 * noise(p * np.array([1, .1, 1]), 260, 2))[:, None]; c = mix(c, pc, po * (bill > pouch)); return mix(c, bc, bl * (bill <= pouch) * (y > .245))
    return b.build('brown-pelican', paint, voxel=.0042, soft=2, relief=lambda p, n: noise(p * np.array([1, .14, 1]), 210) * .6 + fbm(p, 30, 3) * .2, bump=.8, rough=.65, faces=(25500, 6400, 1150))


# --- things that grow -----------------------------------------------------------------------------------
class Cards:
    """Leaves, blades and thin stalks: hundreds of small sheets that share a few pictures in one texture. The far versions are
    made with fewer and wider sheets, because the usual simplifier turns thin blades into shreds."""

    def __init__(self, tiles): self.tiles, self.v, self.f, self.uv, self.n = tiles, [], [], [], 0

    def grid(self, P, tile, u=(0, 1), v=(0, 1)):
        """P: a grid of points, across and then along. tile: which picture. u, v: the part of the picture."""
        a, b = P.shape[:2]; w = 1 / len(self.tiles); m = .02 * w; U, V = np.meshgrid(np.linspace(*u, a), np.linspace(*v, b), indexing='ij'); self.v.append(P.reshape(-1, 3)); self.uv.append(np.stack([tile * w + m + U * (w - 2 * m), .012 + V * .976], -1).reshape(-1, 2))
        i = np.arange(a - 1)[:, None] * b + np.arange(b - 1)[None] + self.n; self.f += np.stack([i, i + 1, i + b + 1, i + b], -1).reshape(-1, 4).tolist(); self.n += a * b; return self

    def tube(self, path, r, tile, nu, nv, **k): return self.grid(Model().tube(path, r, None, nu + 1, nv).parts[0]['P'], tile, **k)

    def sheet(self, C, side, w, tile, fold=0., nu=2, **k):
        """A blade or a leaf along the points C, half its width w on each side, and folded along its middle."""
        q = np.linspace(-1, 1, nu)[:, None, None]; up = np.cross(side, np.gradient(C, axis=0)); up /= np.linalg.norm(up, axis=-1, keepdims=True) + 1e-9; return self.grid(C[None] + q * side * w[None, :, None] + np.abs(q) * up * (w * fold)[None, :, None], tile, **k)

    def finish(self, name, size, bump=1., rough=.6):
        import bpy, lib
        bpy.ops.object.select_all(action='DESELECT'); col = np.zeros((size, size, 3), np.float32); hgt = np.zeros((size, size), np.float32); n = len(self.tiles)
        for i, paint in enumerate(self.tiles):
            a, b = i * size // n, (i + 1) * size // n; m = .02; U, V = np.meshgrid(np.clip(((np.arange(b - a) + .5) / (b - a) - m) / (1 - 2 * m), 0, 1), np.clip(((np.arange(size) + .5) / size - .012) / .976, 0, 1)); c, h = paint(U, V, np.stack([U, V * n, 0 * U + i], -1)); col[:, a:b], hgt[:, a:b] = np.clip(c, 0, 1), h
        return lib.finish(name, np.concatenate(self.v), self.f, np.concatenate(self.uv), col, lib.normal_map(hgt, bump * size / 1024).astype(np.float32), None, rough)


def levels(make, name, sizes=(1024, 512, 128), **k):
    """Builds one plant three times, for near, further away and far."""
    import lib
    near, *far = [make(i).finish(name, s, **k) for i, s in enumerate(sizes)]; lib.lower.clear(); lib.lower.extend(far); return near


def unitv(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def turned(a, up=0.): return np.array([math.cos(a), math.sin(a), up])


@life('turtle-grass', 'z')
def _():
    # Thalassia testudinum: flat blades like ribbons, about 1 cm wide, with round tips. They grow in shoots of 3 to 5 from a pale
    # sheath. Old tips are brown and carry a crust.
    def blade(top, low, old):
        def f(U, V, q):
            line = np.abs(np.sin(U * PI * 9))**.5; c = mix(flat(q, low), hexc(top), sstep(.05, .6, V)) * (.86 + .14 * line + .14 * (fbm(q * [1, .3, 1], 9, 3) - .5))[..., None]; c = mix(c, hexc('#b9bd84'), (1 - sstep(.02, .12, V)) * .8); brown = sstep(old - .1, old + .14, V + (fbm(q, 6, 5) - .5) * .35); c = mix(c, hexc('#7d5a34'), brown * .85); spot = (1 - sstep(.14, .3, cells(q, 22, 4))) * sstep(.35, .9, V); return mix(c, hexc('#d6d0b2'), spot * .55), line * .3 + spot * .4 + (fbm(q, 40, 2) - .5) * brown * .5
        return f
    tiles = [blade('#6b8a3a', '#7f9a48', 1.2), blade('#5f7d38', '#768f44', .92), blade('#7f9a45', '#8fa552', 1.25), blade('#667d3c', '#7c9048', .7)]; g = np.random.default_rng(3); B = []
    for i in range(15):
        r = .4 * math.sqrt((i + .5) / 15); foot = turned(i * 2.4) * r + g.normal(0, .02, 3); foot[2] = 0; a = g.uniform(0, 2 * PI); n = 3 + i % 3
        for j in range(n): long = g.uniform(.55, 1.06) if j else g.uniform(.85, 1.08); lean = g.uniform(.1, .5); B.append((foot, a + PI * (j % 2) + g.normal(0, .22), long, lean, g.uniform(.0, .75) * lean, g.uniform(.017, .022), g.integers(4), g.uniform(-.8, .8)))
    def make(k):
        m = Cards(tiles); nv = (14, 6, 4)[k]
        for foot, a, long, lean, droop, w, tile, twist in B:
            t = np.linspace(0, 1, nv); d = turned(a); C = foot + d * (.012 + lean * t**1.8 * long)[:, None] + np.array([0, 0, 1.]) * (long * (t - droop * t**3 * .55))[:, None]; s = np.stack([turned(a + PI / 2 + twist * x) for x in t]); W = w * (1, 1.05, 1.3)[k] * np.where(t < .999, np.minimum(1, .72 + t * 2), .35 if k < 2 else .6); m.sheet(C, s, W, tile, .22, 3 if k == 0 else 2)
        return m
    return levels(make, 'turtle-grass', bump=.8, rough=.55)


@life('manatee-grass', 'z')
def _():
    # Syringodium filiforme: leaves as round and thin as string, two or three from each shoot, in a loose and springy tuft.
    def leaf(top, low):
        return lambda U, V, q: (mix(mix(flat(q, low), hexc(top), sstep(.04, .4, V)), hexc('#c4c792'), 1 - sstep(.0, .09, V)) * (.85 + .3 * fbm(q * [1, .5, 1], 14, 2))[..., None], fbm(q, 30, 2) * .4)
    tiles = [leaf('#6f9a38', '#97b45a'), leaf('#557f2c', '#86a54c'), leaf('#89ad48', '#b0c574'), leaf('#8a8a48', '#a5a85c')]; g = np.random.default_rng(5); B = []
    for i in range(27):
        r = .42 * math.sqrt((i + .5) / 27); foot = turned(i * 2.4) * r + g.normal(0, .022, 3); foot[2] = 0; a = g.uniform(0, 6.28)
        for j in range(3 - i % 2 * (i % 3 == 0)): B.append((foot, a + j * 2.1 + g.normal(0, .3), g.uniform(.6, 1.05), g.uniform(.08, .5), g.uniform(.0062, .0082), g.choice(4, p=[.35, .3, .27, .08]), g.uniform(-.13, .13)))
    def make(k):
        m = Cards(tiles)
        for foot, a, long, lean, w, tile, wave in (B if k < 2 else B[:72]):
            t = np.linspace(0, 1, (8, 5, 4)[k]); d, s = turned(a), turned(a + PI / 2); C = foot + d * (lean * t**1.6 * long)[:, None] + s * (wave * np.sin(t * 4) * t)[:, None] + np.array([0, 0, 1.]) * (long * (t - .3 * lean * t**3))[:, None]
            if k == 2: m.sheet(C, s, w * 1.5 * (1 - .55 * t), tile)
            else: m.tube(C, [(0, w), (.7, w * .85), (1, w * .3)], tile, (5, 3)[k], len(t))
        return m
    return levels(make, 'manatee-grass', bump=.5, rough=.5)


@life('mermaids-wineglass', 'z')
def _():
    # Acetabularia crenulata: each plant is one giant cell. A thin white stalk holds up a green cup with 30 or more ribs and a rim like a cog.
    def cup(a, b): return lambda U, V, q: (mix(mix(flat(q, b), hexc(a), sstep(.12, .75, V)), hexc('#e6edc4'), np.maximum(1 - sstep(.04, .13, V), (1 - sstep(.15, .6, np.abs(np.sin(U * PI * 32)))) * sstep(.08, .25, V) * .8)) * (.9 + .2 * fbm(q, 8, 2))[..., None], np.abs(np.sin(U * PI * 32))**.6 * sstep(.05, .2, V))
    stalk = lambda U, V, q: (mix(flat(q, '#dfe2cd'), hexc('#a9b585'), sstep(.45, .75, fbm(q * [1, .4, 1], 12, 3)) * .7) * (.9 + .16 * noise(q, 30))[..., None], fbm(q, 30, 2) * .5); tiles = [cup('#6fa04a', '#a9c873'), cup('#8fb65a', '#c3d88a'), cup('#578a4c', '#93b970'), stalk]; g = np.random.default_rng(12); B = []
    for i in range(17): r = .3 * math.sqrt((i + .3) / 17); foot = turned(i * 2.4) * r; foot[2] = 0; B.append((foot, i * 2.4 + g.normal(0, .5), g.uniform(.5, 1.) if i else 1., g.uniform(.05, .34), g.uniform(.075, .125), g.integers(3), g.uniform(-.06, .06)))
    def make(k):
        m = Cards(tiles)
        for foot, a, long, lean, R, tile, wave in B:
            long *= .92; d, s = turned(a), turned(a + PI / 2); u = np.linspace(0, 1, 7); path = foot + d * (lean * long * u**2)[:, None] + s * (wave * np.sin(u * PI))[:, None] + np.array([0, 0, 1.]) * (long * u)[:, None]; m.tube(path, [(0, .0085), (.8, .0062), (1, .0075)], 3, (6, 3, 3)[k], (9, 4, 2)[k]); axis = unitv(path[-1] - path[-2] + d * .03); x = unitv(np.cross(axis, [0, 1, .1])); y = np.cross(axis, x)
            n = (64, 16, 9)[k]; v = np.linspace(0, 1, (6, 4, 2)[k]); an = np.linspace(0, 2 * PI, n + 1); r = np.maximum(R * v**.85, .004)[None] * (1 + (.035 * np.where(np.arange(n + 1) % 2, 1, -1)[:, None] * sstep(.7, 1, v) if k == 0 else 0)); h = (R * .62 * v**1.8)[None] - .002
            m.grid(path[-1] + (np.cos(an)[:, None] * r)[..., None] * x + (np.sin(an)[:, None] * r)[..., None] * y + np.broadcast_to(h, r.shape)[..., None] * axis, tile)
        return m
    return levels(make, 'mermaids-wineglass', bump=.8, rough=.5)


@life('golden-zoanthid', 'z')
def _():
    # Parazoanthus swiftii: it lives only on sponges. Golden polyps in rows that wind over
    # the brown fingers of a sponge, each with a ring of thin tentacles.
    skin = lambda U, V, q: (mix(mix(flat(q, '#8a6f5c'), hexc('#a98a74'), sstep(.35, .65, fbm(q, 7, 3))), hexc('#5d4538'), (1 - sstep(.12, .24, cells(q, 14, 5))) * .6) * (.85 + .3 * fbm(q, 40, 2))[..., None], fbm(q, 22, 4) - (1 - sstep(.1, .3, cells(q, 14, 5))) * .7)
    def polyp(a, b): return lambda U, V, q: (mix(mix(mix(flat(q, a), hexc(b), sstep(.3, .52, V)), hexc('#f3cf6a'), sstep(.62, 1., V)), hexc('#7a3f12'), np.maximum(1 - sstep(.03, .1, np.abs(V - .32)), 0) * .55) * (.88 + .2 * np.abs(np.sin(U * PI * 13)))[..., None], np.abs(np.sin(U * PI * 13)) * .4)
    tiles = [skin, polyp('#d9861f', '#e8a42c'), polyp('#c97518', '#dc9524')]; g = np.random.default_rng(4); F = []; Q = []
    for a, long, lean, r in [(.3, .96, .16, .088), (2.3, .74, .5, .08), (4.2, .82, .42, .083), (5.5, .5, .62, .072), (3.2, .46, .75, .07)]:
        d = turned(a); path = np.array([d * .03, d * (.06 + lean * .35) + [0, 0, long * .4], d * (.06 + lean * .8) + [0, 0, long * .75], d * (.06 + lean) + [0, 0, long]]); F.append((path, r)); t = np.linspace(0, 1, 60); C = np.stack([curve(list(zip(np.linspace(0, 1, 4), path[:, i])), t) for i in range(3)], -1); T = unitv(np.gradient(C, axis=0)); X = unitv(np.cross(T, [0, 1, .2])); Y = np.cross(X, T); n = int(long * 14)
        for i in range(n):  # two rows wind round each finger
            for arm in (0, PI): j = int(8 + 51 * i / n + g.uniform(-1, 1)); q = i * 1.35 + arm + g.normal(0, .25) + a; o = X[j] * math.cos(q) + Y[j] * math.sin(q); R = r * float(curve([(0, 1.), (.8, .9), (.95, .72), (1, .3)], np.array([t[j]]))[0]); Q.append((C[j] + o * R * .93, unitv(o + T[j] * .25 + [0, 0, .15]), g.uniform(.043, .056), g.integers(1, 3), g.uniform(0, 6)))
    def make(k):
        m = Cards(tiles)
        for path, r in F:
            P = Model().tube(path, [(0, r * 1.15), (1, r * .8)] if k == 2 else [(0, r * 1.15), (.8, r * .92), (.95, r * .74), (1, r * .05)], None, (14, 11, 7)[k], (13, 10, 4)[k]).parts[0]['P']; c = P[:-1].mean(0); m.grid(c[None] + (P - c[None]) * (.88 + .24 * fbm(P, 11, 2))[..., None], 0)
        for c, o, R, tile, turn in (Q if k < 2 else Q[::2]):
            x = unitv(np.cross(o, [.2, .1, 1])); y = np.cross(o, x); n = (26, 6, 5)[k]; an = np.linspace(0, 2 * PI, n + 1) + turn; prof = [(.2, .5, .5), (1, 1.25, 1.02)] if k == 0 else [(.2, .42, 0.), (1, .95, .9)] if k == 1 else [(.4, .15, .3), (1, 1.15, .8)]
            rr = np.array([b for _, b, _ in prof]) * R; hh = np.array([h for *_, h in prof]) * R * .62; r = np.repeat(rr[None], n + 1, 0); h = np.repeat(hh[None], n + 1, 0)
            if k == 0: odd = np.arange(n + 1) % 2 == 1; r[odd, -1] *= .47; h[odd, -1] *= .7
            m.grid(c + (np.cos(an)[:, None] * r)[..., None] * x + (np.sin(an)[:, None] * r)[..., None] * y + h[..., None] * o, tile)
            if k == 0: rc = np.array([.02, .5]) * R; m.grid(c + (np.cos(an[::2])[:, None] * rc)[..., None] * x + (np.sin(an[::2])[:, None] * rc)[..., None] * y + (np.array([.62, .5]) * R * .62)[None, :, None] * o, tile, v=(.02, .4))
        return m
    return levels(make, 'golden-zoanthid', bump=.9, rough=.65)


# --- corals and sponges ---------------------------------------------------------------------------------
def fused(): F = Swim.__new__(Swim); Body.__init__(F); return F


THING = dict(faces=(8900, 2150, 440), sizes=(1024, 512, 128))


@life('elkhorn-coral', 'x')
def _():
    # Acropora palmata: a short, thick stem, and broad flat branches that spread out like the antlers of an elk. Golden brown, rough
    # with tiny tubes, and almost white where the edges grow.
    F = fused(); g = np.random.default_rng(9); ends = []; z = np.linspace(0, .2, 30); w = curve([(0, .15), (.05, .105), (.12, .08), (.2, .07)], z); F.slab(np.stack([.01 * np.sin(z * 14), .01 * np.sin(z * 9), z], -1), (1, 0, 0), (0, 1, 0), w, w * .9, 'stem')
    for i in range(9):
        a = i * 2 * PI / 9 + g.normal(0, .1); up = (.36, .95, .6)[i % 3] + g.uniform(-.05, .05); long = (.4, .3, .36)[i % 3] * g.uniform(.92, 1.08); d, s = turned(a), turned(a + PI / 2); p = lambda t, off=0.: d * (.02 + long * t) + s * off + [0, 0, .12 + up * long * 1.25 * t**.8 + .02 * math.sin(i * 2 + t * 4)]
        F.loft([p(0), p(.35), p(.7), p(1.)], [(0, .05), (.35, .055), (.75, .1), (1, .085)], [(0, .036), (.4, .026), (1, .019)], up=(0, 0, 1), nu=34, nv=40, tag='palm')
        for j in range(5):  # the fingers of each palm, some of which split again
            q = (j - 2) / 2; b = a + q * .62 + g.normal(0, .07); st = p(.82 - .25 * abs(q), q * .075); e = turned(b, up * .55 + g.uniform(-.05, .2)); L = (.17 - .05 * abs(q)) * g.uniform(.8, 1.25); tip = st + e * L; F.loft([st, st + e * L * .55, tip], [(0, .042), (.5, .036), (.85, .031), (1, .017)], [(0, .02), (.8, .0145), (1, .009)], nu=22, nv=26, tag='finger'); ends.append(tip)
            if j % 2 == 0 or g.random() < .4: e2 = turned(b + g.choice([-1, 1]) * .75, up * .7 + .1); st2 = st + e * L * .55; t2 = st2 + e2 * L * .52; F.loft([st2, t2], [(0, .028), (.8, .022), (1, .012)], [(0, .015), (1, .009)], nu=18, nv=16, tag='finger'); ends.append(t2)
        if i % 3 == 1: st = p(.45); t3 = st + d * .07 + [0, 0, .15]; F.loft([st, (st + t3) / 2 + [0, 0, .02], t3], [(0, .03), (.6, .042), (1, .02)], [(0, .02), (1, .01)], up=d, nu=22, nv=24, tag='finger'); ends.append(t3)
    ends = np.array(ends, np.float32)
    def paint(p, n):
        near = np.full(len(p), 9., np.float32)
        for e in ends: near = np.minimum(near, ((p - e)**2).sum(-1))
        near = np.sqrt(near); c = mix(flat(p, '#8a5d2c'), hexc('#a97c40'), sstep(.3, .7, fbm(p, 6, 2))); c = mix(c, hexc('#70421a'), sstep(.1, -.7, n[:, 2]) * .45); tube = 1 - sstep(.1, .36, cells(p, 62, 3)); c = mix(c, hexc('#cfa668'), tube * .5); c = mix(c, hexc('#f6ead0'), (1 - sstep(.012, .04, near + (fbm(p, 30, 5) - .5) * .02)) * .85); return mix(c, hexc('#8a7d62'), (1 - sstep(.02, .1, p[:, 2] + (fbm(p, 14, 3) - .5) * .05)) * .7)
    return F.build('elkhorn-coral', paint, voxel=.0066, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p, 62, 3), .6)) * 1. + fbm(p, 26, 2) * .5, bump=.85, rough=.8, sizes=(1408, 704, 256))


@life('pillar-coral', 'z')
def _():
    # Dendrogyra cylindrus: thick pillars with round tops that stand up from one crust and never branch. Its polyps stay out all day, so
    # that it looks furry.
    F = fused(); g = np.random.default_rng(17); z = np.linspace(0, .2, 30); w = np.sqrt(np.clip(1 - (z / .205)**2, 0, 1)); F.slab(np.stack([0 * z, 0 * z, z], -1), (1, 0, 0), (0, 1, 0), .37 * w, .33 * w, 'base')
    for i in range(17):
        r = .285 * math.sqrt((i + .2) / 17); a = i * 2.4; c = turned(a) * r + g.normal(0, .014, 3); h = float(np.clip(1.02 - 1.9 * r + g.normal(0, .13), .24, 1.)) if i else 1.; w = g.uniform(.05, .068) * (.8 + .25 * h); lean = turned(a) * r * .22 * h + g.normal(0, .022, 3); lean[2] = 0; c[2] = 0
        u = np.concatenate([np.linspace(0, 1, 40), 1 + np.sin(np.linspace(.1, PI / 2, 12)) * w * 1.1 / h]); dome = np.sqrt(np.clip(1 - ((u - 1) * h / (w * 1.12))**2, .0004, 1)) * (u > 1) + (u <= 1); C = c + lean * u[:, None] + np.array([0, 0, 1.]) * (u * (h - w))[:, None]; q = w * dome * (1.16 - .2 * u + .07 * np.sin(u * 9 + i) + .05 * np.sin(u * 17 + i * 2)); F.slab(C, (1, 0, 0), (0, 1, 0), q, q * g.uniform(.9, 1.08), 'pillar', nu=28)
    def paint(p, n):
        z = p[:, 2]; c = mix(flat(p, '#8a7650'), hexc('#a6966c'), sstep(.3, .7, fbm(p, 5, 2))); fur = noise(p * [1, 1, .55], 130, 3); c = c * (.74 + .5 * fur)[:, None]; fold = np.abs(fbm(p, 32, 6) - .5) * 9; c = mix(c, hexc('#5d4c31'), (1 - sstep(.1, .55, fold)) * .5); c = mix(c, hexc('#cfc49a'), sstep(.55, 1., n[:, 2]) * sstep(.2, .35, z) * .45); return mix(c, hexc('#6f6650'), (1 - sstep(.02, .14, z + (fbm(p, 12, 3) - .5) * .08)) * .7)
    return F.build('pillar-coral', paint, voxel=.0068, soft=3, relief=lambda p, n: noise(p * [1, 1, .55], 130, 3) * .8 + np.minimum(np.abs(fbm(p, 40, 6, 2) - .5) * 7, .5) * .5, bump=.5, rough=.9, sizes=(1280, 640, 256))


@life('lettuce-coral', 'x')
def _():
    # Agaricia agaricites: thin upright plates that fold like the leaves of a lettuce, with pale rims and fine ridges that run beside the edge.
    F = fused(); g = np.random.default_rng(21); F.loft([(0, -.28, .0), (0, 0, .03), (0, .28, .0)], [(0, .06), (.3, .25), (.7, .25), (1, .06)], [(0, .04), (.5, .09), (1, .04)], nu=34, nv=36, tag='base')
    for i in range(15):
        r = .36 * math.sqrt((i + .1) / 15); a = i * 2.4; c = turned(a) * r; c[2] = .02; face = turned(a + g.normal(0, .5)); run = np.array([-face[1], face[0], 0.]); half = g.uniform(.12, .19); t = np.linspace(-1, 1, 44); bend = g.uniform(.04, .11) * g.choice([-1, 1]); ph = g.uniform(0, 6); high = g.uniform(.13, .2) * (1.15 - .9 * r)
        up = unitv(np.array([0, 0, 1.]) + face * (.15 + 1.1 * r) + run[None] * 0 + face[None] * (.14 * np.sin(t * 3 + ph))[:, None]); w = high * np.sqrt(np.clip(1 - np.abs(t)**3.2, .02, 1)) * (1 + .09 * np.sin(t * 5 + ph) + .05 * np.sin(t * 11 + ph * 2)); C = c + run * (half * t)[:, None] + face * (bend * (1 - 2 * t**2) + .02 * np.sin(t * 4 + ph))[:, None] + up * w[:, None] * .82; n = unitv(np.cross(np.gradient(C, axis=0), up))
        F.slab(C, up, n, w, .0155 + 0 * t, 'plate', power=2.6, nu=40)
    def edge(p):
        """How far up the nearest plate each point is: 1 is on its rim."""
        best = np.full(len(p), 9.); at = np.zeros(len(p))
        for q in F.pieces[1:]:
            for k in range(len(q['t'])):
                d = p - q['C'][k]; x, z = d @ q['X'][k], d @ q['Z'][k]; e = (d * d).sum(1) - x * x + np.maximum(np.abs(x) - q['w'][k], 0)**2; m = e < best; best[m] = e[m]; at[m] = x[m] / q['w'][k]
        return at, np.sqrt(best)
    memo = {}
    def rim(p): k = len(p); memo[k] = memo[k] if k in memo and memo[k][0] is p else (p, edge(p)); return memo[k][1]
    def ridges(p, x): return .5 + .5 * np.sin(x * 40 + (fbm(p, 9, 3) - .5) * 14)
    def paint(p, n): x, d = rim(p); c = mix(flat(p, '#a07c3c'), hexc('#bd9a52'), sstep(.3, .7, fbm(p, 5, 4))); c = c * (.84 + .24 * ridges(p, x))[:, None]; c = mix(c, hexc('#5a4a2c'), (1 - sstep(-.7, .1, x)) * .55); return mix(c, hexc('#e9dfb0'), sstep(.84, .97, x) * .85) * (.92 + .16 * noise(p, 120))[:, None]
    return F.build('lettuce-coral', paint, voxel=.0052, soft=3, relief=lambda p, n: ridges(p, rim(p)[0]) * .7 + noise(p, 130) * .3, bump=1., rough=.75, **THING)


@life('yellow-tube-sponge', 'z')
def _():
    # Aplysina fistularis: a bunch of yellow tubes that join at the foot. They are hollow, with a wide hole at the top, and rough outside.
    F = fused(); g = np.random.default_rng(6); T = []; F.loft([(0, -.17, .0), (0, 0, .035), (0, .17, .0)], [(0, .06), (.5, .17), (1, .06)], [(0, .03), (.5, .07), (1, .03)], nu=24, nv=24, tag='base')
    for a, r, h, w in [(.2, .03, 1., .092), (1.6, .13, .8, .085), (2.7, .15, .62, .08), (3.8, .14, .87, .088), (4.9, .15, .52, .076), (5.8, .15, .7, .082), (2.1, .2, .34, .062), (4.4, .22, .28, .056)]:
        c = turned(a) * r; c[2] = 0; lean = turned(a) * (.05 + r * .75) * h; lean[2] = 0; t = np.concatenate([np.linspace(0, .97, 34), [.988, 1., 1., .985], np.linspace(.96, .45, 14)]); q = np.concatenate([w * curve([(0, .72), (.3, .9), (.7, 1.02), (.9, .98), (.97, .86)], np.linspace(0, .97, 34)), w * np.array([.82, .75, .66, .6]), w * np.linspace(.57, .4, 14)]); C = c + lean * (t**1.4)[:, None] + turned(a + 1.5) * (.02 * np.sin(t * 5 + a))[:, None] + [0, 0, 1.] * (t * h)[:, None]; C[:, 2] += 0
        n = unitv(lean * .7 + [0, 0, h]); x = unitv(np.cross(n, [0, 1., 0])); F.slab(C, x, np.cross(n, x), q, q * g.uniform(.94, 1.05), 'tube', nu=30); T.append((C[36], n, w * .66))
    def paint(p, n):
        lump = fbm(p, 24, 3); c = mix(flat(p, '#b98d12'), hexc('#e3bd23'), sstep(.32, .62, lump)); c = mix(c, hexc('#8d6a16'), (1 - sstep(.1, .5, p[:, 2] + (fbm(p, 7, 2) - .5) * .2)) * .4)
        for C, d, r in T: q = p - C; h = q @ d; e = np.linalg.norm(q - h[:, None] * d, axis=1); c = mix(c, hexc('#6b4a12'), (1 - sstep(r * .95, r * 1.2, e)) * sstep(.004, -.05, h) * (h > -.16) * (((q - h[:, None] * d) * n).sum(1) < -.4 * e)); c = mix(c, hexc('#f2d95a'), np.exp(-((e - r * 1.12) / (r * .14))**2) * (np.abs(h) < .02) * .5)
        return c * (.88 + .24 * noise(p, 90, 5))[:, None]
    return F.build('yellow-tube-sponge', paint, voxel=.0062, soft=1, relief=lambda p, n: fbm(p, 24, 3) * 1.6 + noise(p, 90, 5) * .4, bump=1.2, rough=.8, **THING)


# --- mangrove trees -------------------------------------------------------------------------------------
def tree(name, seed, crown, leaf, trunks, bark, greens, roots, stalk, count, rough=.45):
    """A whole tree, from its breathing roots to its leaves. crown: (height of its middle, half its width, half its height). leaf: (length, half
    its width, [its width along it]). trunks: [(foot, way it leans, radius)]. roots: the pencils as (place, height, radius). count: (limbs, twigs, leaves on a twig)."""
    g = np.random.default_rng(seed); cz, cr, ch = crown; limbs = []; twigs = []; leaves = []; nl, nt, per = count
    def cork(U, V, q): f = np.abs(fbm(q * [3.2, .7, 1], 7, 3) - .5) * 5; c = mix(flat(q, bark[0]), hexc(bark[1]), sstep(.3, .7, fbm(q, 4, 2))); c = mix(c, hexc(bark[2]), 1 - sstep(.1, .6, f)); return c * (.85 + .3 * fbm(q, 40, 5))[..., None], np.minimum(f, 1.) * 1.1 + fbm(q, 40, 5) * .3
    def green(a, b, old=0.):
        def f(U, V, q): x = np.abs(U - .5) * 2; vein = np.exp(-(x / .09)**2); side = np.abs(np.sin((V * 9 - x * 1.6) * PI)); c = mix(flat(q, a), hexc(b), sstep(.1, 1., x) * .5 + .3 * fbm(q, 5, 3)); c = mix(c, hexc('#c8cf86'), vein * .6); c = mix(c, hexc(stalk), (1 - sstep(.03, .12, V)) * .9); return mix(c, hexc('#a98a35'), sstep(.55, .8, fbm(q, 6, 9)) * old), .6 * (1 - vein) + .25 * side**.4
        return f
    tiles = [cork] + [green(*q) for q in greens]
    for foot, lean, r in trunks:
        foot, lean = np.array(foot, float), np.array(lean, float); fork = foot + lean * .8 + [0, 0, cz - ch * .82]; limbs.append(([foot - [0, 0, .012], foot + lean * .15 + [.008, .006, fork[2] * .35], foot + lean * .55 - [.01, .004, -fork[2] * .7], fork], [(0, r * 1.75), (.08, r * 1.2), (.4, r), (1, r * .82)], 0)); own = [i for i in range(nl) if i % len(trunks) == len(limbs) - 1]
        for i in own: a = i * 2.4 + g.normal(0, .3); u = (i + .5) / nl; end = np.array([math.cos(a) * cr * (.72 - .45 * u), math.sin(a) * cr * (.72 - .45 * u), cz + ch * (-.25 + .85 * u)]) + lean * .3; mid = fork * .5 + end * .5 + [0, 0, -.02] + g.normal(0, .02, 3); limbs.append(([fork - [0, 0, .02], fork * .8 + end * .2 + [0, 0, .012], mid, end], [(0, r * .72), (.5, r * .42), (1, r * .16)], 1))
    ends = []
    while len(ends) < nt:  # places for the twigs, evenly over the outer part of the crown
        d = unitv(g.normal(0, 1, 3)); d[2] = abs(d[2]) if g.random() < .5 else d[2]; k = g.uniform(.62, 1.); q = np.array([d[0] * cr * k, d[1] * cr * k, cz + d[2] * ch * k]); q *= [1 + .12 * math.sin(3 * math.atan2(d[1], d[0]) + seed)] * 2 + [1]
        if all(np.linalg.norm((q - e) / [cr, cr, ch]) > .2 * (120 / nt)**.5 for e in ends[-400:]) or g.random() < .02: ends.append(q)
    C = [np.stack([curve(list(zip(np.linspace(0, 1, 4), np.array(p)[:, i])), np.linspace(.35, 1, 14)) for i in range(3)], -1) for p, _, k in limbs if k]
    for e in ends:
        best = min(((np.linalg.norm(e - c) + .3 * max(c[2] - e[2], 0), tuple(c)) for l in C for c in l)); s = np.array(best[1]); twigs.append(([s, s * .5 + e * .5 + [0, 0, .012], e], [(0, .0052), (1, .0016)])); out = unitv((e - [0, 0, cz - ch * .5]) / [cr, cr, ch])
        for i in range(per): t = g.uniform(0, 1)**.6; c = s + (e - s) * (.45 + .55 * t) + g.normal(0, .02, 3) * [1, 1, .8]; d = unitv(out * .55 + g.normal(0, .62, 3) + [0, 0, .15]); up = unitv(np.array([0, 0, 1.]) * .9 + out * .5 + g.normal(0, .38, 3)); leaves.append((c, d, unitv(np.cross(d, up)), g.uniform(.75, 1.15), 1 + int(g.choice(len(greens), p=[.4, .3, .22, .08]))))
    order = g.permutation(len(leaves)); leaves = [leaves[i] for i in order]
    def make(k):
        m = Cards(tiles); long, wide, prof = leaf
        for p, r, sub in limbs: m.tube(p, r, 0, ((12, 7, 4), (8, 5, 3))[sub][k], ((18, 8, 4), (12, 5, 3))[sub][k], v=(0, 1 if sub else .9))
        for p, r in (twigs if k < 2 else []): m.tube(p, r, 0, 3, (4, 2)[k], v=(0, .5), u=(0, .3))
        for c, h, r in roots[::(1, 2, 9)[k]]: m.tube([c, c + [g.normal(0, .003), g.normal(0, .003), h * .6], c + [g.normal(0, .004), g.normal(0, .004), h]], [(0, r), (.7, r * .85), (1, r * .3)], 0, (4, 3, 3)[k], (3, 2, 2)[k], v=(.0, .3), u=(.3, .6))
        share, big = ((1, 1.), (.36, 1.55), (.095, 3.2))[k]; w = np.array([0, *prof, 0]) if k == 0 else np.array([0, 1, 0])
        for c, d, s, z, tile in leaves[:int(len(leaves) * share)]: t = np.linspace(0, 1, len(w)); z = z * big; P = c + d * (long * z * t)[:, None] + np.array([0, 0, -1.]) * (long * z * .16 * t * t)[:, None]; m.sheet(P, s, w * wide * z, tile, .22)
        return m
    return levels(make, name, (1536, 768, 256), bump=.8, rough=rough)


@life('black-mangrove', 'z')
def _():
    # Avicennia germinans: hundreds of breathing roots stand up like pencils from the mud all round the dark trunk. Narrow, leathery leaves
    # with pale undersides make the crown look grey-green.
    g = np.random.default_rng(31); roots = []
    for i in range(250): r = .06 + .4 * math.sqrt((i + .5) / 250) * g.uniform(.9, 1.1); c = turned(i * 2.4 + g.normal(0, .2)) * r; c[2] = -.008; roots.append((c, g.uniform(.034, .075) * (1.15 - r * .8), g.uniform(.0032, .0044)))
    return tree('black-mangrove', 31, (.71, .43, .29), (.044, .0084, [.85, .95]), [((-.02, .01, 0), (-.09, .03, 0), .03), ((.025, -.02, 0), (.11, -.05, 0), .025)], ('#4a4038', '#6b5f52', '#231d19'), [('#4c6438', '#5f7746'), ('#3d5530', '#4e6a3a'), ('#8c9a78', '#a3ad8e'), ('#7f8f4a', '#98a55c')], roots, '#8a8a5a', (11, 125, 30))


@life('white-mangrove', 'z')
def _():
    # Laguncularia racemosa: a slim tree with rough, grey-brown bark, no arching roots and only a few short breathing roots. Its leaves are
    # rounded at both ends, on red stalks, and the crown is a yellower green than that of its neighbours.
    g = np.random.default_rng(41); roots = [(turned(i * 2.4) * (.05 + .012 * i**.7) - [0, 0, .008], g.uniform(.012, .026), .0036) for i in range(26)]
    return tree('white-mangrove', 43, (.68, .34, .32), (.039, .0132, [.8, 1., .82]), [((0, 0, 0), (.03, .02, 0), .03), ((.03, .02, 0), (.1, .09, 0), .019)], ('#6f6152', '#8d7e6b', '#3a3028'), [('#6f8f34', '#86a444'), ('#587a2c', '#6f9238'), ('#93ad48', '#aabf5e'), ('#b9b04a', '#c9c260')], roots, '#a8483a', (12, 125, 25), rough=.5)

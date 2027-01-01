"""Supporting Life for issue #344. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import bpy, bmesh
import numpy as np
from lib import curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, active, coords, get, moves

PI = math.pi
S, UNIT = {}, {}
TINY = .004  # the share of parts, such as teeth, that the version for far away leaves out


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- what every deep-sea fish here is made from ---------------------------------------------------------
class Fish(Body):
    """A fish in one skin, from the lines of its back and belly and half its width, from the nose (0) to the tail (1).
    `carve` pushes the skin in (or out, below 0) for gill slits and the line of a mouth."""

    def __init__(self, top, low, wide, power=2., span=(0, 1), nv=220, nu=64):
        super().__init__(); self.carve = None; k = np.linspace(0, 1, 181); hi, lo = curve(top, k), curve(low, k); table = lambda v: list(zip(k, v)); self.W, self.H, self.C = table(curve(wide, k)), table((hi - lo) / 2), table((hi + lo) / 2); h = self.hard; h._w, h._h, h._c = self.W, self.H, self.C
        # Every section stands upright, however fast the lines of its back and belly change.
        s = span[0] + (span[1] - span[0]) * (np.linspace(0, 1, nv) * .7 + .3 * np.linspace(0, 1, nv)**2); g = np.linspace(0, 2 * PI, nu, endpoint=False); ex = 2 / power; w, u, c = (np.maximum(curve(q, s), 1e-4) if q is not self.C else curve(q, s) for q in (self.W, self.H, self.C))
        x = np.sign(np.sin(g)) * np.abs(np.sin(g))**ex; z = np.sign(np.cos(g)) * np.abs(np.cos(g))**ex; C = np.stack([0 * s, .5 - s, c], -1); one = np.ones(nv)[:, None]; P = np.stack([x[:, None] * w, np.broadcast_to(.5 - s, (nu, nv)), z[:, None] * u + c], -1)
        v = np.concatenate([P.reshape(-1, 3), [C[0] + [0, min(w[0], u[0]) * .5, 0], C[-1] - [0, min(w[-1], u[-1]) * .5, 0]]]); f = []
        for i in range(nu): j = (i + 1) % nu; f += [(i * nv + k, i * nv + k + 1, j * nv + k + 1, j * nv + k) for k in range(nv - 1)] + [(nu * nv, i * nv, j * nv), (nu * nv + 1, j * nv + nv - 1, i * nv + nv - 1)]
        self.pieces.append(dict(v=v, f=f, C=C, t=(s - span[0]) / (span[1] - span[0]), w=w, h=u, X=one * [[1., 0, 0]], Z=one * [[0, 0, 1.]], move=None, tag='body'))

    def at(self, s, a, out=0.):
        """The point of the skin at s, at the angle a from the top, for the right side."""
        return self.hard.surf(s, a, -out)

    def sa(self, p):
        """How far along each point is, its angle from the top, and the cosine of it (1 is the back, -1 the belly)."""
        s = np.clip(.5 - p[..., 1], 0, 1); a = np.arctan2(np.abs(p[..., 0]) / np.maximum(curve(self.W, s), 1e-4), (p[..., 2] - curve(self.C, s)) / np.maximum(curve(self.H, s), 1e-4)); return s, a, np.cos(a)

    # Fins.
    def ray(self, s0, s1, ang, height, sweep, n, web, spoke, out=None, mirror=False, thick=.005, cut=.07, sink=.15, nb=9, tip=None, curl=0.):
        """A fin of soft rays (spoke) with thin skin (web) between them, cut back a little between the rays."""
        o = ang if out is None else out; a = np.linspace(0, 1, 2 * n + 1); h = curve(height, a) * np.where(np.arange(2 * n + 1) % 2, 1 - cut, 1 - .8 * cut * np.random.default_rng(n).random(2 * n + 1)**2)
        self.hard.foil(lambda k: self.at(s0 + (s1 - s0) * k, ang, -sink), np.array([math.sin(o), 0, math.cos(o)]), list(zip(a, h)), sweep, webbed(n, web, spoke, tip), thick, na=2 * n + 1, nb=nb, share=.05, mirror=mirror, curl=curl); return self

    def pect(self, s, a0, a1, long, n, web, spoke, out=.5, fan=(.35, -.5), cut=.07, thick=.004, sink=.12, nb=9, tip=None):
        """A pair of fins with an upright root, such as those behind the gills of a bony fish. a0, a1: the angles of its root. fan: how far its first and last ray point up."""
        a = np.linspace(0, 1, 2 * n + 1); h = curve(long, a) * np.where(np.arange(2 * n + 1) % 2, 1 - cut, 1)
        self.hard.foil(lambda k: self.at(s + .006 * k, a0 + (a1 - a0) * k, -sink), lambda k: np.array([out, -1, fan[0] + (fan[1] - fan[0]) * k]), list(zip(a, h)), [(0, 0), (1, 0)], webbed(n, web, spoke, tip), thick, na=2 * n + 1, nb=nb, share=.05, mirror=True); return self

    def threads(self, roots, r, colour, nv=14, pale=None):
        """Long, free fin rays. roots: lists of points for the right side; each one is made on both sides."""
        for q in roots:
            for sg in (1, -1): self.hard.tube([np.array(p, float) * np.array([sg, 1, 1]) for p in q], [(0, r), (.6, r * .7), (1, r * .3)], plain(colour, pale), nu=6, nv=nv, share=.01)
        return self

    def lobe(self, s0, s1, ang, height, sweep, paint, out=None, mirror=False, thick=.011, sink=.3, curl=0.):
        """A thick, smooth fin, as sharks have."""
        a = np.linspace(0, 1, 33); height = list(zip(a, curve(height, a) * (1 - .93 * sstep(.8, 1, a)))); self.hard.fin(s0, s1, ang, height, sweep, paint, out=out, thick=thick, mirror=mirror, sink=sink, curl=curl); return self

    def caudal(self, s, edge, paint, root=1., thick=.007, na=41, nb=10, cut=0., n=0):
        """A tail fin with any outline. edge: points (back, up) from its top corner round to the bottom one."""
        b = self.at(s, 0, -1); h = float(curve(self.H, np.array([s]))[0]) * root; a = np.linspace(0, 1, na); k = np.linspace(0, 1, len(edge)); E = np.stack([curve(list(zip(k, [e[i] for e in edge])), a) for i in (0, 1)], -1)
        if n: E *= 1 - cut * (.5 - .5 * np.cos(a * n * 2 * PI))[:, None]
        rows = []
        for side in (1, -1):
            for t in (np.linspace(0, 1, nb) if side == 1 else np.linspace(1, 0, nb)):
                th = side * (thick * (1 - t)**.7 * np.sqrt(np.clip(np.sin(PI * a), 0, 1)) + .0005); rows.append(np.stack([th, b[1] + .012 - E[:, 0] * t, b[2] + h * (1 - 2 * a) * (1 - t) + E[:, 1] * t], -1))
        self.hard.add(np.stack(rows, 0), lambda p, u, v: paint(p, v, 1 - np.abs(u * 2 - 1)), .1); return self

    # Heads.
    def eye(self, s, ang, r, iris, pupil=.5, rim='#0a0c10', flat=.45, sink=.55, oval=(1, 1), white=None, lens=None):
        """An eye that lies in the head. iris and white: its colours from the pupil outwards. oval: the shape of the pupil."""
        c = self.at(s, ang); c[0] -= r * flat * sink; I, R = hexc(iris), hexc(rim); L = hexc(lens or '#05070b')
        def paint(p, v, u):
            y, z = (p[..., 1] - c[1]) / r, (p[..., 2] - c[2]) / r; d = np.hypot(y, z); q = np.hypot(y / oval[0], z / oval[1]); k = np.broadcast_to(I, p.shape) * (.8 + .4 * fbm(p, 6 / r))[..., None]
            if white: k = mix(k, hexc(white), sstep(.6, .72, d))
            k = mix(k, L, 1 - sstep(pupil * .92, pupil, q)); k = mix(k, np.array([.85, .92, 1]), (1 - sstep(.05, .1, np.hypot(y - .2, z - .25))) * .7); return mix(k, R, sstep(.86, .97, d))
        for sg in (1, -1): self.hard.ball(c * np.array([sg, 1, 1]), (r * flat, r, r), paint, nu=22, nv=16, share=.02); self.hard.parts[-1]['fine'] = 3  # an eye gets sharper paint than the rest
        return self

    def tooth(self, base, way, long, r, bend=(0, 0, 0), colour='#efe9d8', root='#c9bda4', nv=5):
        """One tooth. bend: how far its tip curves away."""
        b = np.array(base, float); d = np.array(way, float); d /= np.linalg.norm(d); C, D = hexc(colour), hexc(root)
        self.hard.tube([b - d * long * .12, b + d * long * .5 + np.array(bend) * long * .25, b + d * long + np.array(bend) * long], [(0, r), (.5, r * .72), (1, r * .08)], lambda p, v, u: mix(np.broadcast_to(D, p.shape), C, sstep(0, .4, v)), nu=6, nv=nv, share=TINY * (1 if long < .029 else 1.01)); return self  # only the longest fangs stay from far away

    # Output. The skin and the thin parts are made lighter apart from each other, so that teeth do not melt away.
    def trim(self, ob, faces):
        me = ob.data
        if self.carve:
            co = coords(me).astype(float); n = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', n); on = get(me, 'field')[:, 0] < .5
            co[on] -= n.reshape(-1, 3)[on] * self.carve(co[on], n.reshape(-1, 3)[on])[:, None]; me.vertices.foreach_set('co', co.astype(np.float32).ravel()); me.update()
        part, span = np.round(get(me, 'field')[:, 0]).astype(int), get(me, 'span')
        for i, q in enumerate(self.hard.parts): span[part == i + 1] *= q.get('fine', 1)
        me.attributes['span'].data.foreach_set('vector', span.ravel())
        tiny = {i + 1 for i, q in enumerate(self.hard.parts) if q['share'] == TINY} if faces < 2000 else set()
        thin = ob.copy(); thin.data = me.copy(); bpy.context.scene.collection.objects.link(thin)
        for o, keep in ((ob, lambda i: i < .5), (thin, lambda i: i > .5 and round(i) not in tiny)):
            bm = bmesh.new(); bm.from_mesh(o.data); l = bm.verts.layers.float_vector['field']; bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v[l][0])], context='VERTS'); bm.to_mesh(o.data); bm.free()
        count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons); most = count(thin); share = min(most, faces * (.55 if faces > 20000 else .5))
        for o, n in ((ob, faces - share), (thin, share)):
            c = count(o)
            if c > n * 1.01: active(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = n / c; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
        bpy.ops.object.select_all(action='DESELECT'); thin.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()


def webbed(n, web, spoke, tip=None):
    """Paint for a fin of n rays."""
    W, R = hexc(web), hexc(spoke); T = hexc(tip) if tip else None
    def f(p, a, b):
        k = np.abs(np.sin(a * n * PI)); c = mix(np.broadcast_to(R, p.shape), W, sstep(.12, .5, k)); c = mix(c, T, sstep(.72, .95, b)) if tip else c
        return c * (.86 + .28 * fbm(p, 40, 3))[..., None]
    return f


def skinfin(colour, edge=None, at=.8, dark=.0):
    """Paint for a shark's fin, with an edge of another colour."""
    C = hexc(colour); E = hexc(edge) if edge else C
    return lambda p, a, b: mix(np.broadcast_to(C, p.shape), E, np.maximum(sstep(at, at + (.1 if at > .75 else .4), b + (fbm(p, 30, 5) - .5) * .06), dark * sstep(.85, 1, a))) * (.86 + .28 * fbm(p * np.array([1, .5, 1]), 60, 3))[..., None]


def spots(points, r):
    """How close a point is to the nearest of some small round organs: 1 at the middle, 0 from r away."""
    P = np.array(points, float)
    def f(p):
        d = np.full(p.shape[:-1], 9.)
        for c in P: d = np.minimum(d, ((p - c)**2).sum(-1))
        return 1 - sstep(.45, 1, np.sqrt(d) / r)
    return f


def both(points): return [np.array(p) * np.array([k, 1, 1]) for p in points for k in (1, -1)]


def grain(p, amount=.24, scale=60, along=.4): return (1 - amount / 2 + amount * fbm(p * np.array([1, along, 1]), scale, 4))[..., None]


def opened(hinge, lip, gap=.02, reach=9):
    """The inside of an open mouth, for painting: skin that faces the middle of the gape. hinge, lip: (y, z) of the middle line of the gape."""
    (yh, zh), (yl, zl) = hinge, lip
    def f(p, n):
        y = p[..., 1]; d = p[..., 2] - (zh + (zl - zh) * (y - yh) / (yl - yh)); return (np.abs(d) < reach) * np.clip(sstep(.4, .8, -np.sign(d) * n[..., 2]) * sstep(yh - .012, yh + .002, y) + sstep(.35, .7, n[..., 1]) * (np.abs(d) < gap) * sstep(yh - .03, yh - .01, y) * (1 - sstep(yh + .02, yh + .035, y)), 0, 1)
    return f


# --- sharks -----------------------------------------------------------------------------------------------
class Shark(Fish):
    """gills: (how far along, the angles where the slit starts and ends) for each slit. mouth: (front, how much it curves back, half its width)
    for a mouth under the head. deep: how deep the slits are cut."""

    def dress(self, gills, mouth=None, width=.0022, deep=.005, bow=.007, flap=.0, frill=0.):
        def slit(p):
            s, a, k = self.sa(p); g = np.zeros(s.shape); f = np.zeros(s.shape); w = frill * np.sin(a * 46 + s * 90)
            for c, lo, hi in gills:
                m = sstep(lo - .06, lo + .06, a) * (1 - sstep(hi - .06, hi + .06, a)); x = s - c - w - bow * np.sin(np.clip((a - lo) / (hi - lo), 0, 1) * PI); g = np.maximum(g, np.exp(-(x / width)**2) * m); f = np.maximum(f, np.exp(-((x + width * 2.2) / (width * 1.6))**2) * m)
            return g, f
        def lips(p):
            if not mouth: return np.zeros(p.shape[:-1])
            y0, bend, half = mouth; x = np.abs(p[..., 0]); s = .5 - p[..., 1]; return np.exp(-((s - y0 - bend * x**2) / (width * 1.2))**2) * (self.sa(p)[2] < .1) * (1 - sstep(half * .92, half, x))
        self.slit, self.lips = slit, lips
        def carve(p, n): g, f = slit(p); return g * deep - f * flap + lips(p) * deep
        self.carve = carve; return self

    def hide(self, back, belly, line=-.2, soft=.25, blotch=.35, inside='#2a1c1c', lip=None):
        """Paint for the skin: the back and the belly, dark slits and mouth, and fine rough scales."""
        B, V, I = hexc(back), hexc(belly), hexc(inside)
        def f(p, n):
            s, a, k = self.sa(p); m = fbm(p, 6, 2) - .5; c = mix(np.broadcast_to(V, p.shape), B, sstep(line - soft, line + soft, k + m * .5)); c = c * (1 - blotch / 2 + blotch * fbm(p, 14, 7))[..., None] * grain(p, .2, 90)
            g, _ = self.slit(p); return mix(c, I, np.clip(g * .9 + self.lips(p) * .85, 0, 1))
        return f


DENTICLES = lambda p, n: noise(p * np.array([1, .35, 1]), 420) * .4 + fbm(p, 50, 3) * .25


@life('goblin-shark')
def _():
    # Mitsukurina owstoni: a long, flat snout like a blade, jaws that push out under a tiny eye, needle teeth, soft pink skin,
    # low round fins and a long tail with no lower lobe.
    b = Shark([(0, .012), (.03, .02), (.1, .032), (.15, .046), (.22, .06), (.32, .067), (.43, .06), (.56, .045), (.7, .032), (.8, .05), (.9, .085), (1, .118)],
              [(0, .006), (.03, .008), (.1, .007), (.14, -.008), (.18, -.034), (.23, -.056), (.33, -.066), (.45, -.06), (.57, -.044), (.7, -.018), (.8, .016), (.9, .063), (1, .108)],
              [(0, .006), (.02, .015), (.06, .023), (.11, .03), (.15, .041), (.21, .052), (.33, .057), (.46, .05), (.6, .031), (.73, .016), (.88, .008), (1, .003)])
    b.loft([(0, .27, -.03), (0, .33, -.031), (0, .365, -.034), (0, .392, -.041)], [(0, .036), (.5, .033), (.8, .024), (1, .011)], [(0, .016), (.5, .012), (1, .0065)], 2.4, tag='jaw')
    b.loft([(0, .235, -.04), (0, .275, -.055), (0, .315, -.068), (0, .35, -.079), (0, .374, -.083)], [(0, .018), (.25, .031), (.55, .032), (.82, .021), (1, .009)], [(0, .016), (.4, .013), (.6, .0085), (1, .005)], 2.2, tag='jaw')
    b.dress([(.213 + .014 * i, 1.15 + .02 * i, 2.3 - .06 * i) for i in range(5)], width=.0026, deep=.0045, bow=.004, flap=.0015)
    g = np.random.default_rng(3)
    for sg in (1, -1):
        for i in range(10):  # long needles, longest at the front
            k = i / 9; w = .003 + .029 * k**.62; y = .389 - .068 * k**1.5
            b.tooth((sg * w, y, -.047 + .0035 * k), (sg * .12, .3, -1), (.0165 - .009 * k) * g.uniform(.85, 1.15), .0013, (0, -.15, 0)); w = .002 + .027 * k**.62; y = .37 - .06 * k**1.5
            b.tooth((sg * w, y, -.077 + .008 * k), (sg * .1, .25, 1), (.0155 - .008 * k) * g.uniform(.85, 1.15), .0012, (0, -.2, 0))
    base = b.hide('#97716d', '#b5938d', line=0, soft=.7, blotch=.55, inside='#6b2f33'); inner = opened((.3, -.052), (.385, -.064), .016)
    def paint(p, n):
        s, a, k = b.sa(p); c = base(p, n); c = mix(c, hexc('#6f6480'), sstep(.55, .95, s) * .6); c = mix(c, hexc('#b9726c'), (1 - sstep(.08, .2, s)) * .4)
        pores = (1 - sstep(.12, .22, cells(p, 130, 5))) * (1 - sstep(.1, .15, s)); c = mix(c, hexc('#7c4c4e'), pores * .5); jaw, _ = b.near(p, 'jaw'); c = mix(c, hexc('#c4807a'), (1 - sstep(1.05, 1.5, jaw)) * .7)
        return mix(c, hexc('#8f2f3a'), inner(p, n) * (jaw < 1.12))
    f = skinfin('#7d6470', '#55526e', .62)
    b.lobe(.372, .452, 0, [(0, .004), (.22, .021), (.5, .036), (.72, .036), (1, .012)], [(0, .012), (.5, .036), (1, .03)], f, thick=.008)
    b.lobe(.592, .652, 0, [(0, .004), (.22, .018), (.5, .031), (.72, .031), (1, .01)], [(0, .012), (.5, .032), (1, .028)], f, thick=.008)
    b.lobe(.29, .345, 2.2, [(0, .05), (.35, .078), (.75, .07), (1, .03)], [(0, .03), (.5, .045), (1, .03)], f, out=1.95, mirror=True, thick=.009)
    b.lobe(.475, .56, 2.55, [(0, .005), (.25, .026), (.55, .044), (.78, .042), (1, .014)], [(0, .015), (.5, .036), (1, .034)], f, mirror=True, thick=.008)
    b.lobe(.63, .705, PI, [(0, .004), (.25, .02), (.55, .034), (.78, .032), (1, .012)], [(0, .012), (.5, .03), (1, .026)], f, thick=.007)
    b.lobe(.735, .985, PI, [(0, .006), (.12, .026), (.28, .036), (.6, .026), (.8, .022), (.84, .008), (.9, .022), (1, .012)], [(0, .012), (.3, .035), (1, .022)], f, thick=.005)
    b.lobe(.76, .985, 0, [(0, .002), (.5, .009), (1, .008)], [(0, .01), (1, .012)], f, thick=.004)
    b.eye(.148, 1.05, .0056, '#20242a', pupil=.62, rim='#4a2f32', sink=.9)
    return b.build('goblin-shark', paint, voxel=.0027, soft=2, relief=DENTICLES, bump=.7, rough=.42)


@life('frilled-shark')
def _():
    # Chlamydoselachus anguineus: an eel with six frilled gills, the first joined under its throat, a mouth at the very front of a
    # blunt head, rows of white teeth with three points, and all its fins far back.
    b = Shark([(0, .008), (.012, .019), (.035, .027), (.08, .034), (.14, .036), (.22, .038), (.4, .043), (.58, .042), (.7, .034), (.8, .022), (.9, .013), (1, .005)],
              [(0, .001), (.02, .0), (.05, -.005), (.075, -.012), (.088, -.034), (.13, -.04), (.22, -.041), (.4, -.045), (.58, -.041), (.7, -.03), (.8, -.017), (.9, -.009), (1, .001)],
              [(0, .011), (.012, .021), (.04, .03), (.085, .036), (.14, .035), (.22, .034), (.45, .036), (.6, .031), (.72, .02), (.85, .009), (1, .003)])
    b.loft([(0, .37, -.022), (0, .43, -.026), (0, .465, -.025), (0, .487, -.022)], [(0, .026), (.3, .034), (.55, .031), (.8, .022), (1, .011)], [(0, .013), (.5, .0085), (1, .005)], 2.3, tag='jaw')
    b.dress([(.112, .95, 3.4)] + [(.112 + .0125 * i, 1.0, 2.45 - .07 * i) for i in range(1, 6)], width=.0022, deep=.0045, bow=.004, flap=.0042, frill=.0011)
    for sg in (1, -1):
        for i in range(12):  # each tooth has three long points
            for row in range(2):
                k = (i + .5 * row) / 11.5; w = .002 + (.0275 - .005 * row) * k**.6; y = .489 - .062 * k**1.5 - .005 * row
                for q in (-1, 0, 1):
                    b.tooth((sg * w + q * .0013, y, .0015 - .005 * k), (q * .5, .35, -1), .0068 if q == 0 else .005, .0008, (0, -.35, 0), '#ffffff', '#ded8cc', nv=4)
                    b.tooth((sg * (w - .0015) + q * .0013, y - .006, -.0175 + .0005 * k), (q * .5, .3, 1), .0068 if q == 0 else .005, .0008, (0, -.35, 0), '#ffffff', '#ded8cc', nv=4)
    base = b.hide('#40322d', '#4a3a34', blotch=.45, inside='#7c2a2c'); inner = opened((.414, -.018), (.49, -.008), .012)
    def paint(p, n):
        s, a, k = b.sa(p); c = base(p, n); g, f = b.slit(p); c = mix(c, hexc('#8a635b'), np.clip(f * .8 - g, 0, 1)); c = mix(c, hexc('#83726a'), (1 - sstep(.1, .26, cells(p, 60, 4))) * .25)
        line = np.exp(-((k - .32) / .035)**2) * sstep(.12, .16, s); c = mix(c, hexc('#241b19'), line * .5); return mix(c, hexc('#8f6a65'), inner(p, n) * .85)
    f = skinfin('#463731', '#2d2321', .7)
    b.lobe(.182, .222, 2.25, [(0, .03), (.3, .055), (.7, .058), (1, .03)], [(0, .02), (.5, .03), (1, .02)], f, out=1.95, mirror=True, thick=.007)
    b.lobe(.505, .6, 2.6, [(0, .01), (.35, .036), (.75, .04), (1, .014)], [(0, .01), (.6, .03), (1, .026)], f, mirror=True, thick=.006)
    b.lobe(.67, .745, 0, [(0, .004), (.4, .017), (.8, .02), (1, .008)], [(0, .01), (.6, .022), (1, .02)], f, thick=.005)
    b.lobe(.645, .752, PI, [(0, .008), (.35, .036), (.75, .04), (1, .014)], [(0, .01), (.6, .03), (1, .026)], f, thick=.006)
    b.lobe(.765, .99, PI, [(0, .006), (.25, .034), (.5, .036), (.8, .022), (1, .01)], [(0, .01), (.6, .02), (1, .016)], f, thick=.004)
    b.lobe(.79, .99, 0, [(0, .002), (.5, .009), (1, .007)], [(0, .006), (1, .012)], f, thick=.004)
    b.eye(.05, 1.3, .0082, '#5f6f5a', pupil=.62, oval=(1.3, .85), rim='#1b1514', sink=.95)
    return b.build('frilled-shark', paint, voxel=.002, soft=2, relief=DENTICLES, bump=.7, rough=.45)


@life('cookiecutter-shark')
def _():
    # Isistius brasiliensis: a small brown cigar with a dark collar, huge green eyes, thick lips round a saw of lower teeth,
    # two tiny fins close together near the tail, no anal fin, and a belly that glows green.
    b = Shark([(0, .012), (.012, .026), (.04, .037), (.1, .047), (.25, .06), (.45, .063), (.65, .048), (.8, .029), (.9, .02), (1, .017)],
              [(0, -.004), (.012, -.016), (.04, -.03), (.1, -.047), (.25, -.063), (.45, -.066), (.65, -.046), (.8, -.023), (.9, -.014), (1, -.012)],
              [(0, .012), (.012, .026), (.04, .037), (.1, .046), (.25, .057), (.45, .058), (.65, .041), (.8, .022), (.9, .013), (1, .008)], span=(0, .96))
    b.dress([(.158 + .0085 * i, 1.5, 2.1) for i in range(5)], (.072, 9, .03), width=.0019, deep=.004, bow=.002)
    for sg in (1, -1):
        b.loft([(sg * .001, .432, -.0395), (sg * .017, .4285, -.037), (sg * .029, .4175, -.031)], .0042, .0042, tag='lip')  # the lips that hold on like a sucker
        b.loft([(sg * .001, .411, -.0455), (sg * .016, .408, -.0425), (sg * .028, .413, -.034)], .0042, .0042, tag='lip')
        for i in range(8): b.tooth((sg * (.0018 + .0034 * i), .4185 - .0008 * i + .00006 * i * i, -.0425 + .00016 * i * i), (0, .5, -1), .0085, .0021, colour='#fffdf4', nv=4)
    base = b.hide('#553d32', '#7d6454', line=-.35, soft=.4, blotch=.3, inside='#1c1110')
    def collar(p): s, a, k = b.sa(p); return sstep(.125, .14, s + .012 * k) * (1 - sstep(.19, .205, s + .006 * k)) * (1 - .55 * sstep(.2, 1, k))
    def paint(p, n):
        c = mix(base(p, n), hexc('#261814'), collar(p) * .92); lip, _ = b.near(p, 'lip'); return mix(c, hexc('#8a5f55'), (1 - sstep(1.1, 1.6, lip)) * .8)
    def glow(p, n):  # thousands of tiny lights under the belly, but none in the collar
        s, a, k = b.sa(p); return hexc('#3fe08f') * ((1 - sstep(-.75, -.15, k)) * sstep(.05, .1, s) * (1 - sstep(.85, .95, s)) * (1 - collar(p)) * (.35 + .5 * (1 - sstep(.15, .4, cells(p, 150, 3)))))[..., None] * .5
    f = skinfin('#4a352b', '#a8988a', .82)
    b.lobe(.205, .25, 1.75, [(0, .045), (.4, .055), (.85, .05), (1, .03)], [(0, .02), (.6, .025), (1, .018)], f, mirror=True, thick=.008)
    b.lobe(.695, .74, 0, [(0, .01), (.45, .026), (1, .012)], [(0, .012), (.5, .024), (1, .022)], f, thick=.006); b.lobe(.78, .83, 0, [(0, .01), (.45, .03), (1, .012)], [(0, .012), (.5, .028), (1, .026)], f, thick=.006)
    b.lobe(.7, .765, 2.6, [(0, .015), (.5, .035), (1, .014)], [(0, .014), (.5, .03), (1, .026)], f, mirror=True, thick=.006)
    tail = lambda p, x, t: mix(skinfin('#5c4238')(p, x, t), hexc('#1a1211'), sstep(.42, .62, t) * sstep(.1, .3, np.abs(x - .5)))
    b.caudal(.925, [(.03, .028), (.075, .078), (.108, .096), (.105, .062), (.085, .02), (.08, -.005), (.093, -.045), (.098, -.075), (.066, -.066), (.025, -.026)], tail, thick=.008)
    b.eye(.034, 1.12, .0165, '#2f8a5c', pupil=.5, white='#4fb084', rim='#1a1311', sink=.6, flat=.5)
    return b.build('cookiecutter-shark', paint, voxel=.0026, soft=2, relief=DENTICLES, bump=.6, rough=.45, glow=glow)


@life('bluntnose-sixgill-shark')
def _():
    # Hexanchus griseus: a heavy shark with a broad, blunt head, six long gill slits, one fin on its back, far behind, and a
    # green eye. A pale line runs along its side.
    b = Shark([(0, .004), (.01, .017), (.035, .031), (.09, .048), (.18, .066), (.32, .082), (.46, .08), (.62, .056), (.76, .034), (.86, .034), (1, .06)],
              [(0, -.004), (.01, -.012), (.035, -.022), (.09, -.043), (.18, -.063), (.32, -.075), (.46, -.072), (.62, -.045), (.76, -.02), (.86, .004), (1, .05)],
              [(0, .01), (.01, .03), (.035, .049), (.09, .066), (.18, .073), (.32, .075), (.46, .066), (.62, .042), (.76, .02), (.88, .01), (1, .003)])
    b.dress([(.166 + .0135 * i, 1.0 + .03 * i, 2.62 - .07 * i) for i in range(6)], (.047, 21, .068), width=.0024, deep=.006, bow=.008, flap=.0012)
    base = b.hide('#5f554a', '#a89d8d', line=-.42, soft=.3, blotch=.3, inside='#2e211e')
    def paint(p, n):
        s, a, k = b.sa(p); c = base(p, n); c = mix(c, hexc('#cfc3b0'), np.exp(-((k - .34 + .1 * s) / .045)**2) * sstep(.12, .3, s) * (1 - sstep(.8, .95, s)) * .5)
        x = np.abs(p[..., 0]); m = s - .047 - 21 * x**2; c = mix(c, hexc('#8d8274'), np.exp(-((m - .008) / .006)**2) * (k < .1) * (x < .069) * .85)  # its pale lower lip
        return mix(c, hexc('#241c19'), np.exp(-(((s - .016) / .003)**2 + ((x - .026) / .005)**2)) * (k < .1) * .8)
    f = skinfin('#584e44', '#b9ae9f', .9)
    b.lobe(.262, .352, 2.15, [(0, .1), (.2, .138), (.5, .13), (.8, .085), (1, .04)], [(0, .05), (.3, .085), (1, .035)], f, out=1.95, mirror=True, thick=.012)
    b.lobe(.662, .735, 0, [(0, .02), (.3, .05), (.6, .046), (1, .012)], [(0, .02), (.4, .05), (1, .035)], f, thick=.009)
    b.lobe(.53, .61, 2.6, [(0, .02), (.35, .05), (.75, .042), (1, .012)], [(0, .015), (.5, .04), (1, .03)], f, mirror=True, thick=.009)
    b.lobe(.7, .762, PI, [(0, .015), (.35, .038), (.7, .032), (1, .01)], [(0, .015), (.5, .035), (1, .026)], f, thick=.008)
    b.lobe(.782, .985, PI, [(0, .02), (.1, .058), (.22, .056), (.42, .032), (.7, .026), (.8, .024), (.84, .012), (.92, .024), (1, .012)], [(0, .03), (.12, .055), (.35, .035), (1, .02)], f, thick=.007)
    b.lobe(.78, .985, 0, [(0, .002), (.5, .013), (1, .012)], [(0, .01), (1, .015)], f, thick=.006)
    b.eye(.058, 1.25, .0088, '#3a7d70', pupil=.45, rim='#2a2320', white='#5c9e90', sink=.8)
    return b.build('bluntnose-sixgill-shark', paint, voxel=.003, soft=2, relief=DENTICLES, bump=.6, rough=.42)


@life('megamouth-shark')
def _():
    # Megachasma pelagios: a huge, blunt head as deep as its body, a wide mouth at the very front with a white band above it,
    # tiny teeth, long narrow front fins and a tail with a long upper lobe.
    b = Shark([(0, .044), (.008, .059), (.03, .073), (.08, .083), (.16, .086), (.28, .081), (.42, .073), (.56, .052), (.7, .034), (.79, .025), (1, .025)],
              [(0, .026), (.01, .021), (.05, .015), (.1, .004), (.135, -.012), (.155, -.068), (.2, -.077), (.3, -.073), (.42, -.06), (.56, -.036), (.7, -.018), (.79, -.01), (1, -.01)],
              [(0, .03), (.008, .05), (.03, .067), (.08, .077), (.16, .079), (.28, .069), (.42, .057), (.56, .037), (.7, .021), (.79, .013), (1, .01)], power=2.2, span=(0, .82))
    b.loft([(0, .32, -.046), (0, .39, -.05), (0, .45, -.05), (0, .488, -.04), (0, .503, -.032)], [(0, .073), (.4, .075), (.7, .067), (.9, .049), (1, .03)], [(0, .03), (.4, .023), (.8, .013), (1, .008)], 2.4, tag='jaw', nv=100)
    b.dress([(.205 + .0165 * i, 1.25 + .02 * i, 2.35 - .07 * i) for i in range(5)], width=.0028, deep=.006, bow=.008, flap=.0015)
    base = b.hide('#3c3d44', '#cbc9c6', line=-.3, soft=.3, blotch=.3, inside='#17171a'); inner = opened((.365, -.016), (.5, .0), .032)
    def paint(p, n):
        s, a, k = b.sa(p); jaw, _ = b.near(p, 'jaw'); on = 1 - sstep(1.05, 1.3, jaw); c = base(p, n); c = mix(c, hexc('#8e8c8c') * grain(p), on * .75); c = mix(c, hexc('#33343a'), on * (1 - sstep(.2, .32, cells(p, 42, 4))) * .8)
        band = np.exp(-((p[..., 2] - np.interp(s, [0, .05, .1, .135], [.03, .021, .012, -.004])) / .0045)**2) * (1 - sstep(.08, .13, s)); c = mix(c, hexc('#ecebe6'), band * (1 - on))
        inside = inner(p, n) * (np.abs(p[..., 0]) < .062); return mix(c, mix(np.broadcast_to(hexc('#a9a3b0'), p.shape), hexc('#23202a'), sstep(.03, .13, s)), inside)
    for sg in (1, -1):
        for i in range(20): k = i / 19; w = .003 + .068 * k**.7; y = .507 - .105 * k**2.2; b.tooth((sg * w, y - .004, -.027 - .006 * k), (0, -.4, 1), .0042, .0013, nv=3); b.tooth((sg * w * .95, y - .012, .024 - .012 * k), (0, -.4, -1), .0042, .0013, nv=3)
    f = skinfin('#37383f', '#dcdbd7', .93); pect = lambda p, a, t: mix(skinfin('#37383f')(p, a, t), hexc('#e6e5e0'), np.maximum(sstep(.93, .97, t), sstep(.92, .98, a)))
    b.lobe(.298, .35, 2.1, [(0, .165), (.2, .188), (.5, .16), (.8, .1), (1, .05)], [(0, .1), (.4, .1), (1, .035)], pect, out=2.0, mirror=True, thick=.011)
    b.lobe(.385, .465, 0, [(0, .02), (.35, .046), (.65, .038), (1, .012)], [(0, .02), (.5, .05), (1, .035)], f, thick=.01); b.lobe(.61, .645, 0, [(0, .008), (.4, .02), (1, .008)], [(0, .01), (.5, .022), (1, .02)], f, thick=.006)
    b.lobe(.54, .6, 2.5, [(0, .02), (.35, .05), (.75, .042), (1, .014)], [(0, .02), (.5, .04), (1, .03)], f, mirror=True, thick=.009); b.lobe(.668, .7, PI, [(0, .008), (.45, .02), (1, .008)], [(0, .01), (.5, .02), (1, .018)], f, thick=.006)
    b.caudal(.8, [(.02, .022), (.085, .085), (.155, .15), (.205, .2), (.212, .19), (.185, .15), (.16, .11), (.122, .055), (.1, .01), (.108, -.03), (.118, -.075), (.108, -.088), (.07, -.06), (.02, -.018)], f, thick=.01, na=53)
    b.eye(.075, 1.02, .0085, '#4a4640', pupil=.55, rim='#1b1b1e')
    return b.build('megamouth-shark', paint, voxel=.0032, soft=2, relief=DENTICLES, bump=.6, rough=.42)


# --- the whale --------------------------------------------------------------------------------------------
@life('cuviers-beaked-whale')
def _():
    # Ziphius cavirostris, an old male: a stout body, a small sloping head that is nearly white, a short beak with a mouth that curves up like
    # a goose's, two teeth at the tip of its jaw, long pale scars from fights and round ones from cookiecutter sharks.
    b = Fish([(0, -.006), (.012, .001), (.035, .007), (.055, .02), (.085, .04), (.13, .058), (.22, .078), (.38, .09), (.54, .083), (.7, .06), (.84, .034), (.93, .019), (1, .01)],
             [(0, -.018), (.012, -.026), (.035, -.034), (.07, -.043), (.13, -.058), (.22, -.077), (.38, -.09), (.54, -.079), (.7, -.047), (.84, -.018), (.93, -.005), (1, .0)],
             [(0, .009), (.012, .016), (.035, .023), (.07, .037), (.13, .055), (.22, .073), (.38, .084), (.54, .074), (.7, .047), (.84, .022), (.93, .012), (1, .009)], span=(0, .96))
    b.joint('tail', (0, -.37, .008), (1, 0, 0), amp=.16, phase=-2.4); b.joint('fluke', (0, -.435, .006), (1, 0, 0), 'tail', amp=.26, phase=-3.); b.pieces[0]['move'] = [(.86, .96, 'tail'), (.965, 1.02, 'fluke')]
    for sg in (1, -1):
        c = f'{sg}'; b.loft([(sg * .001, -.44, .006), (sg * .05, -.449, .006), (sg * .1, -.468, .005), (sg * .138, -.492, .004)], [(0, .03), (.35, .03), (.7, .019), (1, .003)], [(0, .0085), (.5, .0055), (1, .0022)], move=[(-2, -1, 'fluke')], tag='fin')
        r = np.array([sg * .058, .285, -.052]); o = np.array([sg * .62, -.55, -.5]); o /= np.linalg.norm(o); b.joint('arm' + c, r, (0, .8, sg * .5), amp=.14, bias=-sg * .1, freq=1, phase=.6); b.joint('hand' + c, r + o * .045, (0, .8, sg * .5), 'arm' + c, amp=.1, phase=.0)
        b.loft([r - o * .02, r + o * .03, r + o * .062, r + o * .1], [(0, .015), (.35, .02), (.7, .017), (1, .005)], [(0, .012), (.5, .007), (1, .003)], move=[(.12, .3, 'arm' + c), (.5, .7, 'hand' + c)], up=(sg * .4, -.2, 1), tag='fin'); b.tooth((sg * .0035, .4965, -.0165), (sg * .15, .5, 1), .009, .0022, colour='#f3ead2')
    line = lambda s: np.interp(s, [0, .02, .045, .062, .08], [-.0125, -.0165, -.0195, -.018, -.0125])  # the smile of a goose
    def mouth(p): s = .5 - p[..., 1]; return np.exp(-((p[..., 2] - line(s)) / .0014)**2) * (1 - sstep(.074, .082, s))
    def groove(p): s = .5 - p[..., 1]; x = np.abs(p[..., 0]); return np.exp(-((x - .004 - .2 * (s - .055)) / .0018)**2) * sstep(.05, .06, s) * (1 - sstep(.12, .13, s)) * (p[..., 2] < -.035)
    def hole(p): x = p[..., 0]; return np.exp(-((.5 - p[..., 1] - .098 + 6 * x * x) / .0017)**2) * (1 - sstep(.012, .015, np.abs(x))) * (p[..., 2] > 0)
    b.carve = lambda p, n: mouth(p) * .003 + groove(p) * .0025 + hole(p) * .004
    g = np.random.default_rng(11); cuts = []
    for i in range(70):  # pairs of scars, from the two teeth of other males
        s, z, a, l = g.uniform(.14, .78), g.uniform(-.03, .085), g.normal(0, .55), g.uniform(.05, .17); cuts.append((s, z, math.cos(a), math.sin(a), l, g.uniform(-3, 3), g.choice([1, -1]), g.random() < .45, g.uniform(.35, .95)))
    bites = both([b.at(g.uniform(.2, .85), g.uniform(.5, 2.7)) for _ in range(13)]); bite = spots(bites, .0075)
    def scars(p):
        s, z = .5 - p[..., 1], p[..., 2]; m = np.zeros(s.shape)
        for s0, z0, c, d, l, bend, side, two, w in cuts:
            u = (s - s0) * c + (z - z0) * d; v = -(s - s0) * d + (z - z0) * c - bend * u * u; on = (1 - sstep(l * .42, l * .5, np.abs(u))) * (p[..., 0] * side > -.01)
            for q in (0, .006) if two else (0,): m = np.maximum(m, np.exp(-((v - q) / .0009)**2) * on * w)
        return m
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p, 5, 3) - .5; c = mix(np.broadcast_to(hexc('#6f6459'), p.shape), hexc('#484139'), sstep(-.1, .9, -k + m)); c = mix(c, hexc('#b8aea0'), 1 - sstep(.11, .3, s - .1 * k + m * .14)); c = c * grain(p, .18, 30)
        fin, _ = b.near(p, 'fin'); c = mix(c, hexc('#4c4640'), (1 - sstep(1.1, 1.8, fin)) * .8); e = np.hypot((.5 - p[..., 1] - .112) / 1.5, p[..., 2] + .004); c = mix(c, hexc('#6b6258'), np.exp(-(e / .014)**2) * .75)
        c = mix(c, hexc('#c9c0b2'), scars(p) * .7 * (1 - sstep(.7, .92, np.abs(k))) * (1 - sstep(1.4, 1.1, fin))); c = mix(c, hexc('#bdb3a5'), bite(p) * .65); return mix(c, hexc('#2c2622'), np.clip(mouth(p) * .85 + groove(p) * .5 + hole(p), 0, 1))
    f = skinfin('#534c46'); b.lobe(.65, .73, 0, [(0, .016), (.3, .04), (.5, .046), (.75, .02), (1, .004)], [(0, .02), (.5, .062), (1, .02)], f, thick=.009)
    b.eye(.112, 1.62, .0045, '#2a211a', pupil=.7, rim='#3b332c')
    return b.build('cuviers-beaked-whale', paint, voxel=.0031, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .3 + scars(p) * .25, bump=.5, rough=.36)


# --- dragonfish and other fish with great jaws --------------------------------------------------------------
@life('ribbon-sawtail-fish')
def _():
    # Idiacanthus fasciola, a female: a black ribbon of a fish with fangs, a long barbel under its chin with a leaf at its tip, low fins with
    # spurs like a saw along its back and belly, and rows of tiny violet lights.
    n = 64; b = Fish([(0, .008), (.01, .0125), (.025, .0155), (.06, .017), (.12, .02), (.3, .0215), (.5, .019), (.75, .012), (.93, .0065), (1, .005)],
                     [(0, .004), (.015, .002), (.032, -.0035), (.042, -.0165), (.07, -.019), (.12, -.0205), (.3, -.0225), (.5, -.019), (.75, -.0115), (.93, -.006), (1, -.004)],
                     [(0, .003), (.01, .0075), (.03, .011), (.06, .0125), (.12, .0125), (.3, .0125), (.6, .0095), (.85, .005), (1, .0025)], nv=300, nu=40, span=(0, .985))
    b.loft([(0, .455, -.013), (0, .475, -.0165), (0, .49, -.018), (0, .503, -.0165)], [(0, .011), (.5, .0085), (.85, .005), (1, .0028)], [(0, .0055), (.5, .0032), (1, .0022)], tag='jaw')
    for sg in (1, -1):
        for i, l in enumerate((.0115, .006, .0095, .0045, .0075, .004, .006, .0035)):
            k = i / 7; b.tooth((sg * (.0022 + .0085 * k**.7), .4985 - .03 * k, .0045 - .0055 * k), (sg * .1, .15, -1), l, .00085, (0, -.25, 0), '#f6f3ea', '#b9b4a8'); b.tooth((sg * (.0018 + .0065 * k**.7), .501 - .031 * k, -.0155 + .0002 * i), (sg * .1, .1, 1), l * 1.05, .00085, (0, -.25, 0), '#f6f3ea', '#b9b4a8')
    lights = both([b.at(s, 2.75) for s in np.linspace(.075, .93, 52)] + [b.at(s, 2.1) for s in np.linspace(.085, .62, 34)]); on = spots(lights, .0018); lamp = spots(both([b.at(.034, 1.35)]), .0032)
    inner = opened((.462, -.008), (.5, -.006), .008)
    def paint(p, q):
        c = mix(np.broadcast_to(hexc('#15121a'), p.shape), hexc('#2b2536'), sstep(.35, .75, fbm(p, 24, 3))) * grain(p, .3, 120); c = mix(c, hexc('#0a090c'), np.exp(-((b.sa(p)[0] - .058 - .004 * np.cos(b.sa(p)[1])) / .0014)**2) * .8)
        c = mix(c, hexc('#38222c'), inner(p, q)); return mix(mix(c, hexc('#a79ae6'), on(p)), hexc('#cfd8ff'), lamp(p))
    glow = lambda p, q: hexc('#7a5cff') * on(p)[..., None] * .8 + hexc('#7fb0ff') * lamp(p)[..., None] * .7
    w, r = '#2a2430', '#0f0c12'
    b.ray(.42, .955, 0, [(0, .004), (.1, .012), (.6, .013), (1, .005)], [(0, .006), (1, .009)], n, w, r, cut=.5, thick=.0025, nb=4); b.ray(.64, .955, PI, [(0, .004), (.1, .014), (.6, .013), (1, .005)], [(0, .006), (1, .009)], 42, w, r, cut=.5, thick=.0025, nb=4)
    q = b.at(.42, 2.6, -.1); b.threads([[q, q + [.004, -.02, -.012 - .003 * i], q + [.006, -.05 - .006 * i, -.018 - .008 * i]] for i in range(4)], .0009, '#1d1822')
    b.caudal(.98, [(.004, .006), (.03, .016), (.024, .007), (.018, 0), (.024, -.007), (.03, -.016), (.004, -.006)], webbed(12, w, r), thick=.002, na=25, nb=5)
    chin = np.array([0, .492, -.02]); path = [chin, chin + [0, -.012, -.022], chin + [0, -.045, -.04], chin + [0, -.085, -.05], chin + [0, -.115, -.049]]; b.hard.tube(path, [(0, .0011), (1, .0006)], plain('#1d1822', '#3b3246'), nu=6, nv=30, share=.03)
    b.hard.ball(path[-1] + np.array([0, -.0085, 0]), (.0011, .011, .0032), plain('#8d7fc4', '#5d4f8c'), nu=12, nv=10, share=.02, glow=lambda p, v, u: np.broadcast_to(hexc('#8a6cff') * .8, p.shape))
    b.eye(.022, 1.05, .0044, '#28323c', pupil=.62, rim='#0a0a0e', white='#33485a', sink=.8)
    return b.build('ribbon-sawtail-fish', paint, voxel=.0013, soft=2, relief=lambda p, q: fbm(p, 120, 3) * .5, bump=.5, rough=.22, glow=glow)


@life('stoplight-loosejaw')
def _():
    # Malacosteus niger: a black fish whose lower jaw is longer than its head and has no floor, only two bones and a cord of muscle. A large red
    # light sits below its eye and a green one behind it.
    b = Fish([(.03, .053), (.045, .072), (.075, .094), (.12, .113), (.2, .124), (.35, .117), (.55, .098), (.75, .073), (.85, .05), (.93, .034), (1, .03)],
             [(.03, .034), (.05, .02), (.09, -.006), (.14, -.042), (.19, -.082), (.215, -.09), (.25, -.081), (.35, -.066), (.55, -.054), (.75, -.034), (.85, -.012), (.93, .008), (1, .012)],
             [(.03, .012), (.05, .028), (.09, .04), (.16, .047), (.25, .05), (.4, .046), (.6, .036), (.8, .02), (.93, .009), (1, .006)], span=(.032, .9))
    hinge = np.array([.031, .292, -.092])
    for sg in (1, -1):
        h = hinge * np.array([sg, 1, 1]); b.loft([h + [0, -.012, .012], h, (sg * .027, .38, -.101), (sg * .017, .46, -.096), (sg * .002, .505, -.082)], [(0, .006), (.4, .0062), (1, .005)], [(0, .008), (.4, .0088), (.8, .007), (1, .0065)], tag='jaw')
        b.loft([(sg * .017, .468, .032), (sg * .031, .42, .0), (sg * .038, .355, -.045), h + [0, .004, .004]], [(0, .005), (1, .006)], [(0, .0065), (1, .0065)], tag='jaw')  # the edge of its upper jaw
        for i, l in enumerate((.04, .022, .03, .014, .02, .011, .014, .009, .011, .007)): k = i / 9; q = np.array([sg * (.004 + .022 * min(1, k * 1.5)), .5 - .16 * k, -.078 - .016 * min(1, k * 2.2)]); b.tooth(q, (-sg * .12, -.12, 1), l, .0021, (0, -.35, 0), '#f1eee4', '#8f8a80')
        for i, l in enumerate((.022, .013, .017, .01, .013, .008, .01, .007)): k = i / 7; q = np.array([sg * (.012 + .026 * k**.7), .47 - .12 * k, .027 - .085 * k]); b.tooth(q, (0, .35, -1), l, .0017, (0, -.35, 0), '#f1eee4', '#8f8a80')
    b.hard.tube([(0, .275, -.075), (0, .36, -.09), (0, .44, -.095), (0, .5, -.086)], [(0, .0055), (.4, .0032), (1, .0028)], plain('#5a2a30', '#2a1418'), nu=8, nv=20, share=.03)  # the muscle that pulls its jaw shut
    red = b.at(.082, 1.72) + np.array([.0, -.004, 0]); green = b.at(.118, 1.38); on_r = lambda p: 1 - sstep(.7, 1, np.sqrt(((np.abs(p[..., 0]) - red[0]) / .02)**2 + ((p[..., 1] - red[1] - .4 * (p[..., 2] - red[2])) / .0185)**2 + ((p[..., 2] - red[2]) / .0085)**2)); on_g = spots(both([green]), .0085)
    dots = spots(both([b.at(s, a) for s, a in zip(np.linspace(.3, .82, 22), [2.7, 2.2] * 11)]), .0032); inner = lambda p, n: sstep(.2, .6, -n[..., 2]) * (p[..., 1] > .29) * (p[..., 2] > -.09) * (np.abs(p[..., 0]) < .036)
    def paint(p, n):
        s, a, k = b.sa(p); c = mix(np.broadcast_to(hexc('#141318'), p.shape), hexc('#26242e'), sstep(.4, .75, fbm(p, 12, 3))) * grain(p, .3, 80); c = mix(c, hexc('#060608'), np.exp(-((s - .205 + .03 * np.cos(a)) / .003)**2) * .8); c = mix(c, hexc('#3a1a20'), inner(p, n) * .8)
        c = mix(c, hexc('#ff4a3c'), on_r(p)); c = mix(c, hexc('#a5ffc4'), on_g(p)); return mix(c, hexc('#8d8fb5'), dots(p) * .8)
    glow = lambda p, n: hexc('#ff2a1c') * on_r(p)[..., None] * .75 + hexc('#3dff8a') * on_g(p)[..., None] * .55 + hexc('#5a6cff') * dots(p)[..., None] * .5
    b.carve = lambda p, n: np.exp(-((b.sa(p)[0] - .205 + .03 * np.cos(b.sa(p)[1])) / .003)**2) * .003
    w, r = '#29262c', '#0c0b0e'
    q = b.at(.265, 2.0, -.1); b.threads([[q, q + [.018, -.03, -.008 - .004 * i], q + [.026, -.075 + .006 * i, -.012 - .012 * i]] for i in range(3)], .0019, r); q = b.at(.5, 2.7, -.1); b.threads([[q, q + [.008, -.05, -.03 - .004 * i], q + [.014, -.17 + .012 * abs(i - 2), -.05 - .016 * i]] for i in range(5)], .0018, r)
    b.ray(.735, .875, 0, [(0, .03), (.25, .062), (.7, .055), (1, .02)], [(0, .035), (1, .05)], 18, w, r, cut=.22); b.ray(.72, .875, PI, [(0, .03), (.25, .066), (.7, .056), (1, .02)], [(0, .035), (1, .05)], 20, w, r, cut=.22)
    b.caudal(.885, [(.01, .02), (.085, .05), (.11, .056), (.075, .022), (.055, 0), (.08, -.026), (.122, -.06), (.09, -.052), (.01, -.02)], webbed(16, w, r), n=16, cut=.12, thick=.004)
    b.eye(.074, 1.2, .022, '#1f212b', pupil=.6, rim='#0b0b0e', white='#343848', flat=.42, sink=.95)
    return b.build('stoplight-loosejaw', paint, voxel=.0028, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .4, bump=.4, rough=.2, glow=glow)


@life('fangtooth')
def _():
    # Anoplogaster cornuta: a short, deep fish with a huge bony head full of hollows, and the longest teeth of any fish for its size.
    b = Fish([(.05, .115), (.07, .135), (.11, .162), (.17, .184), (.25, .19), (.38, .178), (.52, .135), (.66, .08), (.78, .043), (.86, .034), (1, .03)],
             [(.05, .094), (.08, .066), (.12, .01), (.17, -.06), (.215, -.12), (.26, -.168), (.34, -.184), (.48, -.176), (.62, -.13), (.72, -.075), (.8, -.034), (.88, -.024), (1, -.02)],
             [(.05, .018), (.07, .035), (.12, .062), (.2, .083), (.3, .088), (.45, .076), (.6, .05), (.75, .023), (.86, .013), (1, .01)], span=(.05, .88), power=2.2)
    for sg in (1, -1):
        b.loft([(sg * .06, .26, -.13), (sg * .052, .32, -.142), (sg * .036, .42, -.12), (sg * .012, .492, -.088)], [(0, .02), (.5, .016), (1, .012)], [(0, .032), (.5, .026), (1, .017)], tag='jaw')
        b.loft([(sg * .016, .437, .088), (sg * .043, .4, .035), (sg * .06, .345, -.045), (sg * .066, .285, -.118)], [(0, .009), (.5, .011), (1, .012)], [(0, .011), (.6, .013), (1, .02)], tag='jaw')  # its upper jaw
        for k, l, y, x, z, bend in ((0, .135, .487, .02, -.082, -.32), (1, .085, .455, .03, -.092, -.25), (2, .055, .42, .038, -.1, -.2), (3, .036, .385, .046, -.108, -.2)): b.tooth((sg * x, y, z), (sg * .12, .1, 1), l, .0062 - .0009 * k, (0, bend, 0), '#e9dfc8', '#5d5145', nv=9)
        for k, l, y, x, z in ((0, .085, .438, .014, .082), (1, .06, .415, .034, .056), (2, .036, .39, .046, .02), (3, .022, .37, .054, -.012)): b.tooth((sg * x, y, z), (sg * .06, .28, -1), l, .0055 - .0009 * k, (0, -.25, 0), '#e9dfc8', '#5d5145', nv=9)
    b.loft([(0, .27, -.15), (0, .36, -.146), (0, .43, -.125)], [(0, .055), (1, .02)], [(0, .02), (1, .012)], tag='floor')
    cover = lambda s, a: s - .285 + .035 * np.cos(a)
    def pits(p):  # hollows under thin skin, with bony ridges between them
        s, a, k = b.sa(p); d = cells(p * np.array([.6, 1, 1]), 15, 6); return (1 - sstep(.2, .45, d)) * (1 - sstep(.24, .285, s)) * sstep(.07, .1, s)
    b.carve = lambda p, n: pits(p) * .007 + np.exp(-(cover(*b.sa(p)[:2]) / .005)**2) * .008 * (np.abs(p[..., 0]) > .03)
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p, 9, 3); c = mix(np.broadcast_to(hexc('#211c1b'), p.shape), hexc('#463c37'), sstep(.35, .8, m)) * grain(p, .4, 70, 1); c = mix(c, hexc('#0d0b0b'), pits(p) * .65); c = mix(c, hexc('#0a0808'), np.exp(-(cover(s, a) / .005)**2) * .8)
        side = np.exp(-((k - .5) / .05)**2) * sstep(.3, .34, s) * (1 - sstep(.8, .85, s)); c = mix(c, hexc('#0f0d0d'), side * .7); mouth = sstep(.35, .75, n[..., 1] - .3 * n[..., 2]) * (p[..., 1] > .24) * (np.abs(p[..., 0]) < .05) * (p[..., 2] < .08); floor, _ = b.near(p, 'floor'); return mix(c, hexc('#120b0d'), np.maximum(mouth * .8, (floor < 1.2) * (n[..., 2] > .2)))
    def relief(p, n): s = b.sa(p)[0]; return (1 - np.minimum(cells(p, 95, 5), .8)) * sstep(.27, .3, s) * .8 + fbm(p, 60, 3) * .5
    w, r = '#2f2826', '#120f0f'; P = dict(thick=.006)
    b.ray(.4, .7, 0, [(0, .05), (.2, .078), (.6, .065), (1, .025)], [(0, .05), (1, .06)], 18, w, r, cut=.3, **P); b.ray(.69, .775, PI, [(0, .035), (.4, .05), (1, .02)], [(0, .035), (1, .045)], 8, w, r, cut=.3, **P)
    b.pect(.31, 1.75, 2.15, [(0, .14), (.35, .16), (1, .07)], 13, w, r, out=.35, cut=.2, **P); b.pect(.42, 2.55, 2.8, [(0, .1), (1, .06)], 6, w, r, out=.3, fan=(-.3, -.9), cut=.25, **P)
    b.caudal(.86, [(.02, .028), (.1, .062), (.15, .078), (.12, .03), (.1, 0), (.12, -.032), (.148, -.075), (.1, -.058), (.02, -.026)], webbed(18, w, r), n=18, cut=.14, thick=.006)
    b.eye(.155, .98, .0235, '#141a21', pupil=.66, rim='#2b2523', white='#232f39', flat=.5, sink=.95)
    return b.build('fangtooth', paint, voxel=.0036, soft=2, relief=relief, bump=1., rough=.42)


@life('black-swallower')
def _():
    # Chiasmodon niger: a slim, dark fish with long jaws and hooked teeth, and under it a stomach stretched like a balloon round a fish
    # longer than itself, which shows through the skin.
    b = Fish([(0, .008), (.012, .02), (.04, .043), (.09, .058), (.16, .064), (.3, .064), (.5, .053), (.7, .034), (.84, .018), (.9, .02), (1, .022)],
             [(0, .002), (.03, -.002), (.1, -.01), (.138, -.02), (.16, -.038), (.25, -.034), (.4, -.028), (.55, -.03), (.7, -.028), (.84, -.012), (.9, -.013), (1, -.015)],
             [(0, .008), (.02, .019), (.06, .029), (.13, .037), (.22, .042), (.4, .037), (.6, .026), (.8, .011), (.9, .008), (1, .006)], span=(0, .91))
    b.loft([(0, .315, -.024), (0, .36, -.034), (0, .4, -.0385), (0, .46, -.033), (0, .5, -.018)], [(0, .022), (.3, .032), (.55, .031), (.8, .022), (1, .009)], [(0, .012), (.5, .0105), (1, .0065)], 2.3, tag='jaw')
    b.loft([(0, .37, -.04), (0, .33, -.066), (0, .22, -.098), (0, .06, -.108), (0, -.09, -.092), (0, -.17, -.058), (0, -.21, -.032)], [(0, .012), (.12, .045), (.35, .082), (.6, .086), (.83, .06), (1, .012)], [(0, .012), (.12, .045), (.35, .088), (.6, .092), (.83, .06), (1, .012)], tag='bag')
    for sg in (1, -1):
        for i, l in enumerate((.026, .016, .021, .012, .015, .01, .012, .008, .009)): k = i / 8; b.tooth((sg * (.004 + .026 * k**.7), .49 - .118 * k, .003 - .014 * k), (sg * .1, -.05, -1), l * .95, .0016, (0, -.3, 0)); b.tooth((sg * (.004 + .023 * k**.7), .493 - .115 * k, -.012 - .014 * min(1, 2 * k)), (sg * .1, -.05, 1), l, .0016, (0, -.3, 0))
    inner = opened((.362, -.024), (.5, -.006), .012); cover = lambda s, a: s - .205 + .02 * np.cos(a)
    k = np.linspace(0, 1, 60); road = np.stack([np.interp(k, [0, .2, .36, .5, .7, 1], [.0, -.08, -.135, -.12, -.01, .2]), curve([(0, -.085), (.2, -.083), (.36, -.105), (.5, -.142), (.7, -.158), (1, -.142)], k)], -1); fat = curve([(0, .012), (.06, .024), (.2, .03), (.5, .027), (.8, .013), (.9, .007), (1, .024)], k)
    def meal(p):  # the fish inside is bent double. Its head is under the first fin of the back
        best = np.full(p.shape[:-1], 9.); at = np.zeros(p.shape[:-1])
        for q, w, u in zip(road, fat, k): d = np.hypot(p[..., 1] - q[0], p[..., 2] - q[1]) / w; m = d < best; best = np.where(m, d, best); at = np.where(m, u, at)
        return 1 - sstep(.75, 1.15, best), at, best
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p, 14, 3); c = mix(np.broadcast_to(hexc('#231c1c'), p.shape), hexc('#41342f'), sstep(.35, .8, m)) * grain(p, .3, 90); c = mix(c, hexc('#0c0909'), np.exp(-(cover(s, a) / .0035)**2) * .8 * (k < .75)); c = mix(c, hexc('#0f0b0b'), np.exp(-((k - .25) / .05)**2) * sstep(.2, .24, s) * .6)
        bag, _ = b.near(p, 'bag'); body, _ = b.near(p, 'body'); on = sstep(1.05, 1.3, body) * (bag < 1.2) * sstep(-.028, -.05, p[..., 2]); f, t, e = meal(p); skin = mix(np.broadcast_to(hexc('#7a5d56'), p.shape), hexc('#523f3c'), sstep(.3, .7, m)); vein = np.minimum(np.abs(fbm(p, 13, 8, 2) - .5), np.abs(fbm(p, 24, 4, 2) - .5) * 1.4); skin = mix(skin, hexc('#4a2226'), (1 - sstep(.003, .012, vein)) * .55)
        prey = mix(np.broadcast_to(hexc('#4c4443'), p.shape), hexc('#2c2829'), sstep(.2, .8, np.abs(np.sin(t * 60))) * .5 * (t > .12)); prey = mix(prey, hexc('#1d1a1c'), np.exp(-((t - .13) / .012)**2) * .7); eye = np.hypot(p[..., 1] - road[5][0], p[..., 2] - road[5][1] - .006); prey = mix(prey, hexc('#6d655f'), 1 - sstep(.0068, .0082, eye)); prey = mix(prey, hexc('#0d0b0b'), 1 - sstep(.004, .0052, eye)); skin = mix(skin, prey, f * .8)
        c = mix(c, skin, on); jaw, _ = b.near(p, 'jaw'); return mix(c, hexc('#4a2428'), inner(p, n) * (s < .15))
    b.carve = lambda p, n: np.exp(-(cover(*b.sa(p)[:2]) / .0035)**2) * .0035 * (p[..., 2] > -.03)
    w, r = '#4c413d', '#171212'
    b.ray(.29, .41, 0, [(0, .03), (.3, .05), (.7, .042), (1, .012)], [(0, .03), (1, .035)], 10, w, r, cut=.25); b.ray(.435, .79, 0, [(0, .035), (.18, .072), (.5, .05), (1, .018)], [(0, .035), (1, .045)], 26, w, r, cut=.14); b.ray(.6, .8, PI, [(0, .03), (.2, .046), (1, .016)], [(0, .03), (1, .04)], 22, w, r, cut=.14)
    b.pect(.222, 1.65, 2.0, [(0, .15), (.35, .17), (1, .07)], 13, w, r, out=.4, fan=(.05, -.55), cut=.1); b.pect(.27, 2.35, 2.6, [(0, .07), (1, .05)], 6, w, r, out=.7, fan=(-.1, -.6), cut=.12)
    b.caudal(.9, [(.01, .018), (.07, .062), (.108, .088), (.078, .04), (.045, .003), (.078, -.036), (.108, -.082), (.07, -.057), (.01, -.012)], webbed(20, w, r), n=20, cut=.08, thick=.005)
    b.eye(.072, 1.08, .0135, '#4d4a42', pupil=.55, rim='#120e0e', white='#6d695c', sink=.75)
    return b.build('black-swallower', paint, voxel=.0028, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .4, bump=.5, rough=.32)


@life('brownsnout-spookfish')
def _():
    # Dolichopteryx longipes: a slender, see-through fish with a long brown snout and silver tube eyes that look straight up, each with a dark
    # second eye bulging from its side. Its hind fins trail long threads.
    b = Fish([(0, .006), (.01, .011), (.05, .016), (.1, .026), (.135, .037), (.17, .043), (.21, .046), (.3, .049), (.45, .049), (.6, .045), (.72, .036), (.82, .025), (.9, .024), (1, .024)],
             [(0, -.004), (.01, -.009), (.05, -.013), (.1, -.019), (.15, -.033), (.21, -.046), (.3, -.052), (.45, -.053), (.6, -.045), (.72, -.034), (.82, -.024), (.9, -.023), (1, -.023)],
             [(0, .005), (.01, .009), (.06, .013), (.12, .02), (.17, .028), (.24, .034), (.4, .035), (.6, .028), (.8, .012), (.9, .007), (1, .005)], span=(0, .87))
    b.loft([(0, .43, -.017), (0, .47, -.0145), (0, .497, -.013)], [(0, .01), (1, .0055)], [(0, .004), (1, .0025)], tag='jaw')
    silver = lambda p, v, u: mix(hexc('#6d625a') * (.8 + .4 * fbm(p, 60, 2))[..., None], mix(np.broadcast_to(hexc('#6f7b80'), p.shape), hexc('#3f4a50'), sstep(.3, .8, fbm(p, 90, 2))), sstep(.3, .55, v))
    for sg in (1, -1):
        c = np.array([sg * .0172, .337, .026]); b.hard.tube([c + [-sg * .008, 0, -.036], c + [-sg * .001, 0, -.014], c, c + [0, 0, .031]], [(0, .006), (.2, .0125), (.42, .0162), (.7, .016), (1, .0148)], silver, nu=24, nv=22, share=.03)
        lens = lambda p, v, u, c=c: mix(np.broadcast_to(hexc('#0c1420'), p.shape), hexc('#9fd0c4'), (1 - sstep(.35, .5, np.hypot(p[..., 0] - c[0], p[..., 1] - c[1]) / .0145)) * .55)
        b.hard.ball(c + [0, 0, .03], (.0148, .0148, .0105), lens, nu=20, nv=14, share=.03); b.hard.ball(c + [sg * .013, .0, -.003], (.0055, .0085, .0085), plain('#1d1614', '#4a3a2c', 150), nu=16, nv=12, share=.03)
    cover = lambda s, a: s - .245 + .018 * np.cos(a); gut = lambda s, k: sstep(.26, .3, s) * (1 - sstep(.56, .62, s)) * (1 - sstep(-.45, -.2, k))
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p, 12, 3); c = mix(np.broadcast_to(hexc('#857d74'), p.shape), hexc('#6a6058'), sstep(.3, .75, m)); chevron = np.abs(((s * 34 + np.abs(k - .1) * 1.6) % 1) - .5); c = mix(c, hexc('#4d4038'), (1 - sstep(.05, .13, chevron)) * sstep(.26, .3, s) * .45)
        c = mix(c, hexc('#4a2f20'), (1 - sstep(.1, .2, s)) * .92); c = mix(c, hexc('#241d1f'), gut(s, k) * .8); blot = np.abs(((s - .32) / .07) % 1 - .5) * 2; c = mix(c, hexc('#6f5a48'), gut(s, k) * (1 - sstep(.3, .5, blot)) * .5)
        dots = np.exp(-((k + .12) / .07)**2) * (1 - sstep(.2, .34, np.abs((s * 60) % 1 - .5))) * sstep(.27, .29, s) * (1 - sstep(.7, .75, s)); c = mix(c, hexc('#2e211b'), dots * .85); c = mix(c, hexc('#30241d'), sstep(.835, .85, s) * (np.abs(k) > .35) * .7)
        c = mix(c, hexc('#5b4a3e'), np.exp(-(cover(s, a) / .0025)**2) * .8 * (k < .7)); return mix(c, hexc('#1e120d'), np.exp(-((p[..., 2] + .0088) / .0016)**2) * (1 - sstep(.04, .05, s)))
    w, r = '#8f867b', '#5a4d42'; b.carve = lambda p, n: np.exp(-(cover(*b.sa(p)[:2]) / .0025)**2) * .002
    b.ray(.63, .74, 0, [(0, .035), (.35, .058), (1, .03)], [(0, .03), (1, .035)], 11, w, r); b.ray(.68, .77, PI, [(0, .03), (.4, .04), (1, .022)], [(0, .03), (1, .035)], 9, w, r); b.ray(.795, .81, 0, [(0, .016), (1, .01)], [(0, .015), (1, .012)], 3, w, r)
    b.pect(.265, 1.35, 1.8, [(0, .085), (.4, .1), (1, .05)], 13, w, r, out=.5, fan=(.2, -.3))
    q = b.at(.6, 2.7, -.1); b.threads([[q + [0, .012 - .005 * i, 0], q + [.012, -.03 - .008 * i, -.05], q + [.02, -.09 - .02 * i, -.13 + .012 * i], q + [.022, -.13 - .026 * i, -.18 + .022 * i]] for i in range(5)], .0014, '#8d8072', nv=20)
    b.caudal(.855, [(.012, .023), (.07, .055), (.115, .068), (.133, .04), (.13, .0), (.133, -.04), (.115, -.066), (.07, -.053), (.012, -.022)], webbed(19, w, r), n=19, cut=.04, thick=.004)
    return b.build('brownsnout-spookfish', paint, voxel=.0022, soft=2, relief=lambda p, n: fbm(p, 50, 3) * .3, bump=.4, rough=.24)


@life('half-naked-hatchetfish')
def _():
    # Argyropelecus hemigymnus: a silver blade of a body, deep and very thin, with tube eyes that look up, a mouth that opens upwards, rows of lights
    # along its keel, and a narrow tail that is bare of silver, with two dark bands.
    b = Fish([(.025, .062), (.045, .105), (.09, .15), (.16, .178), (.26, .2), (.36, .208), (.42, .195), (.48, .14), (.54, .098), (.62, .08), (.74, .066), (.83, .06), (1, .058)],
             [(.025, .045), (.05, .0), (.075, -.07), (.1, -.15), (.15, -.2), (.25, -.222), (.36, -.226), (.42, -.215), (.455, -.12), (.5, -.075), (.6, -.045), (.74, .002), (.83, .016), (1, .018)],
             [(.025, .014), (.06, .04), (.12, .057), (.2, .06), (.32, .057), (.42, .044), (.5, .03), (.62, .02), (.76, .012), (.86, .009), (1, .007)], power=1.55, span=(.025, .86), nv=240)
    b.loft([(0, .425, -.06), (0, .452, -.02), (0, .47, .025), (0, .4755, .048)], [(0, .03), (.6, .026), (1, .013)], [(0, .012), (1, .007)], 2.4, tag='jaw')
    keel = lambda s: np.interp(s, [.1, .15, .25, .36, .43], [-.135, -.183, -.203, -.207, -.195]); pt = lambda s, z: b.at(s, math.acos(np.clip((z - np.interp(s, *np.array(b.C).T)) / np.interp(s, *np.array(b.H).T), -1, 1)))
    lights = [pt(s, keel(s)) for s in np.linspace(.115, .41, 12)] + [pt(s, z) for s, z in zip(np.linspace(.29, .42, 6), np.linspace(-.075, -.11, 6))] + [pt(s, z) for s, z in ((.475, -.06), (.49, -.055), (.505, -.05), (.52, -.045), (.535, -.04), (.55, -.036))] + [pt(s, z) for s, z in ((.62, -.02), (.64, -.014), (.66, -.009), (.68, -.004), (.79, .017), (.805, .019), (.82, .021), (.835, .022))] + [pt(.135, .03), pt(.155, -.1), pt(.2, -.11)]
    on = spots(both(lights), .0085); tall = lambda p: 1 - sstep(.6, 1, np.sqrt(((p[..., 1] - (.5 - np.round(np.clip((.5 - p[..., 1] - .115) / .0268, 0, 11)) * .0268 - .115)) / .0085)**2 + ((p[..., 2] - keel(.5 - p[..., 1])) / .017)**2))
    keeled = lambda p: tall(p) * (.5 - p[..., 1] > .1) * (.5 - p[..., 1] < .425); trunk = lambda s, z: 1 - sstep(.415, .45, s - .3 * np.clip(-z - .1, 0, .1) - .12 * np.clip(z, 0, .2)); cover = lambda s, z: s - .235 - .35 * np.clip(z, 0, .2) + .16 * np.clip(-z - .02, 0, .3)
    def paint(p, n):
        s, a, k = b.sa(p); z = p[..., 2]; m = fbm(p * np.array([1, 1, .35]), 26, 3); bare = np.broadcast_to(hexc('#86685e'), p.shape) * (.85 + .3 * fbm(p, 22, 6))[..., None]; bone = np.exp(-((z - np.interp(s, [.45, .6, .86], [.03, .025, .036])) / .005)**2); bare = mix(bare, hexc('#a98f82'), bone * .5)
        band = np.maximum((1 - sstep(.045, .062, np.abs(s - .565 - .1 * z) + (fbm(p, 40, 5) - .5) * .05)) * sstep(-.075, -.06, z) * (1 - sstep(.02, .055, z)), 1 - sstep(.02, .032, np.abs(s - .815) + (fbm(p, 40, 2) - .5) * .02)); bare = mix(bare, hexc('#1a1519'), band * .9)
        c = mix(np.broadcast_to(hexc('#828c93'), p.shape), hexc('#a9b2b7'), sstep(.3, .7, m)); fold = np.abs(((s * 22) + 2 * z) % 1 - .5); c = mix(c, hexc('#5a656e'), (1 - sstep(.0, .12, fold)) * (z < -.05) * (s > .22) * .55)
        c = mix(c, hexc('#4a7d90'), sstep(.55, .8, fbm(p, 9, 8)) * .22); back = sstep(.105, .16, z + .25 * (s - .16) + (m - .5) * .03); c = mix(c, hexc('#1d1c22'), back * .94); c = mix(c, hexc('#15171b'), np.exp(-(cover(s, z) / .006)**2) * .9); c = mix(c, hexc('#20252b'), np.exp(-((z + .035 + 1.1 * (s - .12)) / .005)**2) * (s < .2) * (s > .1) * .55)
        c = mix(bare, c, trunk(s, z)); jaw, _ = b.near(p, 'jaw'); c = mix(c, hexc('#30343b'), (1 - sstep(1.05, 1.3, jaw)) * .6); lip = np.exp(-((s - np.interp(z, [-.05, .05], [.072, .04])) / .004)**2) * (z > -.055) * (z < .07); c = mix(c, hexc('#08090b'), lip * .9)
        l = np.maximum(on(p), keeled(p)); r = np.maximum(on(p + 0), keeled(p)); return mix(c, hexc('#d8c7e8'), l * .9)
    glow = lambda p, n: hexc('#4aa8ff') * np.maximum(on(p), keeled(p))[..., None] * .75
    b.carve = lambda p, n: np.exp(-(cover(.5 - p[..., 1], p[..., 2]) / .006)**2) * .005 + np.exp(-((.5 - p[..., 1] - np.interp(p[..., 2], [-.05, .05], [.072, .04])) / .004)**2) * (p[..., 2] > -.05) * (p[..., 2] < .06) * .006
    w, r = '#94847b', '#54463f'
    b.ray(.395, .475, 0, [(0, .05), (.3, .062), (1, .02)], [(0, .035), (1, .045)], 8, w, r, cut=.12); b.hard.foil(lambda t: b.at(.335 + .055 * t, 0, -.05), (0, 0, 1), [(0, .012), (.6, .045), (.9, .06), (1, .03)], [(0, .01), (1, .02)], plain('#5e646b', '#30343a'), .007, na=14, nb=8, share=.02)
    b.ray(.52, .6, PI, [(0, .035), (.5, .025), (1, .02)], [(0, .03), (1, .035)], 6, w, r, cut=.12); b.ray(.66, .75, PI, [(0, .03), (.5, .024), (1, .014)], [(0, .025), (1, .03)], 6, w, r, cut=.12); b.pect(.265, 2.1, 2.35, [(0, .16), (.4, .15), (1, .06)], 10, w, r, out=.45, fan=(.05, -.5), cut=.08)
    b.hard.tube([(0, .085, -.21), (0, .075, -.235), (0, .06, -.252)], [(0, .0055), (.5, .004), (1, .0006)], plain('#9aa4aa', '#545c64'), nu=7, nv=8, share=.01)  # the spine at the end of its keel
    b.caudal(.85, [(.01, .02), (.09, .062), (.148, .085), (.105, .035), (.08, .0), (.105, -.035), (.148, -.082), (.09, -.058), (.01, -.02)], webbed(18, w, r), n=18, cut=.05, thick=.004)
    r = .046; R = np.array([.03, .345, .1])
    def iris(p, v, u):
        d = (p - R * np.array([1, 1, 1])) * np.array([0, 1, 1]) / r; up = hexc('#1f3440'); y, z = d[..., 1], d[..., 2]; f = np.hypot(y, z - .28); c = mix(np.broadcast_to(hexc('#2f383f'), p.shape), up, 1 - sstep(.72, .8, np.hypot(y, z))); c = mix(c, hexc('#05080c'), 1 - sstep(.5, .56, f)); return mix(c, hexc('#4d7886'), np.exp(-((f - .56) / .05)**2) * .5)
    for sg in (1, -1): b.hard.ball(R * np.array([sg, 1, 1]), (.019, r, r), iris, nu=26, nv=20, share=.04); b.hard.parts[-1]['fine'] = 1.6
    return b.build('half-naked-hatchetfish', paint, voxel=.0034, soft=2, relief=lambda p, n: fbm(p * np.array([1, 1, .4]), 60, 3) * .5, bump=.6, rough=.16, glow=glow)


@life('slender-snipe-eel')
def _():
    # Nemichthys scolopaceus: a brown thread of an eel, with a beak whose two halves bend apart, a ring of gold round its eye, and a tail that ends in a hair.
    b = Fish([(.056, .0028), (.066, .0066), (.08, .0092), (.096, .0096), (.113, .0074), (.15, .008), (.27, .0104), (.42, .0106), (.6, .008), (.8, .0038), (.9, .002), (1, .0013)],
             [(.056, -.0024), (.066, -.006), (.082, -.009), (.099, -.01), (.115, -.0074), (.15, -.008), (.27, -.0106), (.42, -.0108), (.6, -.0078), (.8, -.0036), (.9, -.0019), (1, -.0012)],
             [(.056, .0024), (.066, .0056), (.082, .0075), (.099, .007), (.115, .0052), (.15, .0057), (.27, .007), (.42, .007), (.6, .0052), (.8, .0027), (.9, .0016), (1, .0011)], span=(.056, 1), nv=360, nu=32)
    dark = plain('#221b1c', '#3b3030'); thin = [(0, .0025), (.3, .0021), (.7, .0014), (1, .0002)]
    b.hard.tube([(0, .43, .0008), (0, .458, .0022), (0, .48, .0068), (0, .492, .0125), (0, .5, .0195)], thin, dark, nu=9, nv=30, share=.03); b.hard.tube([(0, .43, -.0014), (0, .456, -.0032), (0, .476, -.0074), (0, .488, -.0125), (0, .495, -.0185)], thin, dark, nu=9, nv=30, share=.03)
    def paint(p, n):
        s, a, k = b.sa(p); c = mix(np.broadcast_to(hexc('#4a3b36'), p.shape), hexc('#2a2122'), sstep(-.4, .5, -k + (fbm(p, 40, 3) - .5))) * grain(p, .3, 200); c = mix(c, hexc('#1b1517'), (1 - sstep(.08, .118, s)) * .5); c = mix(c, hexc('#0c090a'), np.exp(-((s - .112) / .0014)**2) * (k < .3) * .8); c = mix(c, hexc('#141012'), np.exp(-((p[..., 2] + .0008) / .0006)**2) * (1 - sstep(.088, .093, s)))
        dots = (1 - sstep(.2, .32, np.abs((s * 230) % 1 - .5))) * np.exp(-((k - .05) / .16)**2) * sstep(.125, .135, s) * (1 - sstep(.75, .85, s)); return mix(c, hexc('#8b7a6d'), dots * .5)
    b.ray(.135, .93, 0, [(0, .003), (.1, .007), (.7, .005), (1, .0015)], [(0, .004), (1, .006)], 120, '#6a5850', '#2f2625', cut=.25, thick=.0012, nb=3); b.ray(.135, .93, PI, [(0, .003), (.1, .009), (.7, .006), (1, .0015)], [(0, .004), (1, .006)], 120, '#2a2122', '#0f0b0c', cut=.25, thick=.0012, nb=3)
    b.pect(.117, 1.5, 1.9, [(0, .016), (.4, .019), (1, .009)], 8, '#6b5a52', '#2f2625', tip='#120d0e', thick=.0008, out=.6)
    b.eye(.078, 1.35, .0056, '#8a6a3a', pupil=.5, rim='#171112', white='#a8844a', flat=.4, sink=.6)
    return b.build('slender-snipe-eel', paint, voxel=.0011, soft=1, relief=lambda p, n: fbm(p, 200, 3) * .4, bump=.4, rough=.34)


@life('oarfish')
def _():
    # Regalecus glesne: a long, thin silver ribbon with dark squiggles and spots, a blue-tinged face with a mouth that pushes out, a tall red crest over its
    # head, one red fin along its whole back, and two hind fins that are single long threads with a red paddle at the tip.
    b = Fish([(0, .002), (.004, .009), (.012, .018), (.022, .0265), (.034, .03), (.06, .031), (.2, .0325), (.45, .03), (.7, .022), (.9, .012), (1, .005)],
             [(0, -.0095), (.006, -.0145), (.018, -.02), (.034, -.025), (.06, -.0275), (.2, -.0315), (.45, -.0295), (.7, -.0215), (.9, -.0115), (1, -.0045)],
             [(0, .003), (.006, .0055), (.02, .008), (.05, .0095), (.2, .0095), (.5, .0082), (.8, .005), (1, .0018)], nv=320, nu=48)
    b.loft([(0, .486, -.012), (0, .4995, -.007), (0, .503, -.0045)], [(0, .0062), (1, .0032)], [(0, .0062), (1, .0045)], tag='jaw')
    cover = lambda s, a: s - .041 + .004 * np.cos(a)
    g = np.random.default_rng(6); bars = [(q, g.uniform(-.021, .024) * (1 - .5 * q), g.uniform(.004, .013), g.uniform(-.7, .7), g.uniform(.4, 1)) for q in np.sort(g.uniform(.055, .8, 105))]
    def marks(p):  # short, wavy, blue-black bars, most of them towards the head, with small spots between them
        s, z = .5 - p[..., 1], p[..., 2]; m = np.zeros(s.shape)
        for s0, z0, l, lean, w in bars:
            on = np.flatnonzero(np.abs(s.ravel() - s0) < .014)
            if len(on): y, u = s.ravel()[on] - s0, z.ravel()[on] - z0; m.ravel()[on] = np.maximum(m.ravel()[on], np.exp(-((y - lean * u - .0012 * np.sin(u * 420)) / .0011)**2) * (1 - sstep(l * .7, l, np.abs(u))) * w)
        return m, cells(p * np.array([.3, 1, 1]), 95, 9)
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p * np.array([1, .1, 1]), 50, 3); c = mix(np.broadcast_to(hexc('#737f87'), p.shape), hexc('#98a2a7'), sstep(.3, .7, m)); row = np.abs((np.arccos(np.clip(k, -1, 1)) / PI * 9) % 1 - .5); c = mix(c, hexc('#69757f'), (1 - sstep(.0, .16, row)) * sstep(.05, .07, s) * .4)
        l, d = marks(p); body = sstep(.05, .065, s); c = mix(c, hexc('#2b3440'), l * .85); c = mix(c, hexc('#3a4350'), (1 - sstep(.13, .22, d)) * body * .55); c = mix(c, hexc('#39495a'), sstep(.7, 1, k) * .45)
        c = mix(c, hexc('#3d566e'), (1 - sstep(.03, .05, s)) * .6 * (.6 + .6 * fbm(p, 60, 4))); c = mix(c, hexc('#1d2835'), np.exp(-(cover(s, a) / .0012)**2) * .7); c = mix(c, hexc('#a8574c'), (1 - sstep(.0, .03, s)) * sstep(.55, .9, k) * .6)
        jaw, _ = b.near(p, 'jaw'); return mix(c, hexc('#1a2029'), np.exp(-((s - .0115 - .25 * (p[..., 2] + .012)) / .0011)**2) * (p[..., 2] < .0) * .8)
    b.carve = lambda p, n: np.exp(-(cover(*b.sa(p)[:2]) / .0012)**2) * .0012
    w, r = '#8c3a30', '#651a16'; b.ray(.03, .985, 0, [(0, .012), (.04, .024), (.5, .022), (.9, .013), (1, .005)], [(0, .008), (1, .012)], 150, w, r, cut=.12, thick=.0016, nb=4)
    red = plain('#96342a', '#661b16', 200)
    for i in range(11):  # the crest: six rays joined at their foot, then five free ones
        q = b.at(.0165 + .0024 * i, 0, -.15); l = (.13 - .004 * i) if i < 6 else (.105 - .008 * (i - 6)); b.hard.tube([q, q + [0, -.004 - .001 * i, l * .4], q + [0, -.03 - .003 * i, l * .8], q + [0, -.075 - .004 * i, l]], [(0, .0011), (1, .0005)], red, nu=5, nv=18, share=.01); b.hard.ball(q + [0, -.08 - .004 * i, l * .995], (.0009, .0065, .0024), red, nu=8, nv=7, share=.01)
    b.hard.foil(lambda t: b.at(.016 + .015 * t, 0, -.15), (0, -.12, 1), [(0, .055), (.6, .05), (1, .03)], [(0, .008), (1, .01)], webbed(6, w, r), .0014, na=13, nb=8, share=.02)
    q = b.at(.052, 2.85, -.1)
    b.threads([[q, q + [.006, -.03, -.035], q + [.01, -.1, -.062], q + [.012, -.19, -.066]]], .0011, '#b23a2c', nv=26, pale='#7c2019')
    for sg in (1, -1):
        for k, l in ((1, .011), (.72, .0045), (.5, .0035)): u = np.array([sg * (.006 + .006 * k), .448 - .19 * k - .006 * (k == 1), -.0265 - .035 - .031 * k**.7]); b.hard.ball(u, (.001, l, .0028 if k == 1 else .002), red, nu=8, nv=7, share=.01)
    b.pect(.045, 2.2, 2.5, [(0, .018), (.4, .02), (1, .01)], 12, w, r, out=.35, fan=(.9, .1), thick=.001)
    b.eye(.0185, 1.2, .0066, '#6d7a84', pupil=.55, rim='#1a2028', white='#5d6970', flat=.36, sink=.9)
    return b.build('oarfish', paint, voxel=.0018, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p * np.array([1, .8, 1]), 190, 4), .7)) * .6, bump=.4, rough=.2)


@life('tripodfish')
def _():
    # Bathypterois grallator: it stands on three stiff rays, two from its hind fins and one from its tail, and holds the long rays of its front fins up in
    # the current to feel for food. Tiny eyes, a wide flat mouth and large scales. The body is `L` of the whole length; the ray of the tail is the rest.
    L = .72; u = lambda s: s * L; T = lambda t: [(u(s), v * L) for s, v in t]
    b = Fish(T([(0, .006), (.012, .016), (.05, .032), (.12, .05), (.2, .061), (.35, .066), (.55, .054), (.75, .036), (.88, .029), (1.389, .029)]), T([(0, -.002), (.02, -.0145), (.08, -.028), (.15, -.044), (.25, -.056), (.38, -.059), (.55, -.046), (.75, -.028), (.88, -.024), (1.389, -.024)]), T([(0, .011), (.012, .024), (.06, .041), (.13, .05), (.25, .05), (.45, .042), (.7, .023), (.88, .012), (1.389, .008)]), span=(0, u(.91)), nv=200)
    P = lambda s, a, out=0.: b.at(u(s), a, out); mouth = lambda s: np.interp(s / L, [0, .03, .09, .14], [.0, -.0045, -.0135, -.022]) * L
    lip = lambda p: np.exp(-((p[..., 2] - mouth(.5 - p[..., 1])) / .0017)**2) * (1 - sstep(u(.125), u(.135), .5 - p[..., 1])); cover = lambda s, a: s - u(.215) + .014 * np.cos(a)
    def scales(p):
        s, a, k = b.sa(p); x = (s - u(.21)) * 62; y = a / PI * 15; row = np.floor(x); d = np.hypot((x - row) * .75, ((y + .5 * (row % 2)) % 1 - .5) * 1.4); return np.clip(1 - d, 0, 1) * sstep(0, .02, s - u(.215)), s, a, k
    def paint(p, n):
        e, s, a, k = scales(p); m = fbm(p, 12, 3); c = mix(np.broadcast_to(hexc('#85807a'), p.shape), hexc('#57504c'), sstep(-.3, .7, k + (m - .5))) * grain(p, .25, 80); c = mix(c, hexc('#1d1918'), (1 - sstep(.18, .42, e)) * sstep(u(.215), u(.24), s) * .8); c = mix(c, hexc('#2c2624'), (1 - sstep(u(.18), u(.24), s)) * .55); c = mix(c, hexc('#100c0c'), np.exp(-(cover(s, a) / .0028)**2) * .85 * (k < .8)); return mix(c, hexc('#0e0a0a'), lip(p) * .9)
    b.carve = lambda p, n: lip(p) * .0045 + np.exp(-(cover(*b.sa(p)[:2]) / .0028)**2) * .003
    w, r = '#6d655f', '#2c2624'; pale = plain('#4b4440', '#8a817a', 60)
    b.ray(u(.37), u(.5), 0, [(0, .07), (.3, .092), (.7, .05), (1, .02)], [(0, .035), (1, .04)], 13, w, r); b.ray(u(.52), u(.61), PI, [(0, .045), (.35, .052), (1, .018)], [(0, .03), (1, .035)], 12, w, r); b.ray(u(.76), u(.78), 0, [(0, .02), (1, .012)], [(0, .018), (1, .014)], 3, w, r)
    b.caudal(u(.895), [(.01, .019), (.05, .05), (.082, .07), (.06, .03), (.045, 0), (.066, -.032), (.1, -.062), (.055, -.048), (.01, -.016)], webbed(18, w, r), n=18, cut=.06, thick=.004)
    b.hard.tube([P(.9, PI, -.4), (0, .5 - u(1.02), -.06), (0, -.36, -.18), (0, -.496, -.37)], [(0, .0045), (.4, .003), (1, .0016)], pale, nu=8, nv=40, share=.04)  # the third leg
    for sg in (1, -1):
        m_ = np.array([sg, 1, 1]); c = f'{sg}'; q = P(.33, 2.5, -.1) * m_
        b.hard.tube([q, q + [sg * .02, -.01, -.06], q + [sg * .06, -.02, -.19], q + [sg * .095, -.028, -.33]], [(0, .005), (.4, .0032), (1, .0016)], pale, nu=8, nv=40, share=.04); b.hard.foil(lambda t: P(.325 + .05 * t, 2.5, -.12) * m_, np.array([sg * .45, -.45, -1]), [(0, .13), (.4, .075), (1, .035)], [(0, 0), (1, .02)], webbed(8, w, r), .004, na=17, nb=9, share=.03)
        g = P(.235, 1.15, -.1) * m_; b.joint('feel' + c, g, (0, .4, 1), amp=.1, phase=0 if sg > 0 else 1.4, rest=0, freq=.5); b.joint('tip' + c, g + [sg * .04, -.02, .09], (.3, 0, 1), 'feel' + c, amp=.14, phase=-.9 if sg > 0 else .6, freq=.5); f = 0
        for i in range(7):  # long, free rays, as fine as whiskers
            k = i / 6; a = np.array([sg * (.42 + .3 * k), -.2 - .55 * k, 1 - .42 * k]); a /= np.linalg.norm(a); l = .25 - .1 * k
            b.hard.tube([g, g + a * l * .45, g + a * l * .8 + [sg * .008, -.012, 0], g + a * l + [sg * .014, -.035, -.004]], [(0, .0021), (.5, .0014), (1, .0006)], pale, nu=6, nv=22, share=.02); moves(b.hard, 1, b.joints, [(0, .03, 'feel' + c), (.09, .16, 'tip' + c)], (sg * .5, -.4, .8), g)
    b.eye(u(.065), .95, .0038, '#2d2a28', pupil=.6, rim='#0e0b0b')
    return b.build('tripodfish', paint, voxel=.0024, soft=2, relief=lambda p, n: sstep(.1, .8, scales(p)[0]) * .8 + fbm(p, 80, 3) * .3, bump=.9, rough=.45)


@life('longnose-chimaera')
def _():
    # Harriotta raleighana: a brown relative of sharks with a long, soft, pointed snout, large green-black eyes, one gill cover on each side, a spine in
    # front of its first fin, wide wings that it flaps to swim, and a tail that ends in a thread.
    b = Fish([(0, .016), (.05, .0135), (.1, .013), (.15, .022), (.19, .04), (.24, .05), (.3, .052), (.4, .046), (.5, .036), (.65, .02), (.8, .009), (.9, .004), (1, .0016)],
             [(0, .012), (.05, .004), (.1, -.007), (.145, -.02), (.18, -.036), (.22, -.056), (.3, -.071), (.38, -.066), (.5, -.041), (.65, -.017), (.8, -.006), (.9, -.002), (1, .0)],
             [(0, .003), (.05, .008), (.1, .014), (.15, .024), (.2, .035), (.27, .041), (.36, .038), (.5, .024), (.65, .012), (.8, .005), (.9, .0025), (1, .001)])
    cover = lambda s, a: s - .292 + .012 * np.cos(a - 1.2); mouth = lambda p: np.exp(-((.5 - p[..., 1] - .152 - 16 * p[..., 0]**2) / .002)**2) * (b.sa(p)[2] < -.35) * (np.abs(p[..., 0]) < .019)
    def canals(p):  # grooves that feel movement in the water
        s, a, k = b.sa(p); g = np.exp(-((k - .3 - .12 * np.sin(s * 40) * (1 - sstep(.24, .31, s))) / .035)**2) * sstep(.17, .19, s) * (1 - sstep(.8, .9, s)); h = np.exp(-((s - .148 - .03 * np.sin(a * 2.2)) / .002)**2) * (a > .5); j = np.exp(-((k + .25 - (s - .1) * 2) / .06)**2) * (s < .2) * (s > .04); return np.clip(g + h * .8 + j * .7, 0, 1)
    slit = lambda p: np.exp(-(cover(*b.sa(p)[:2]) / .0028)**2) * sstep(1.15, 1.3, b.sa(p)[1]) * (1 - sstep(2.45, 2.6, b.sa(p)[1]))
    b.carve = lambda p, n: canals(p) * .0016 + slit(p) * .006 + mouth(p) * .003
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p, 8, 3); c = mix(np.broadcast_to(hexc('#85716c'), p.shape), hexc('#5a4743'), sstep(-.5, .6, k + (m - .5) * .9)) * grain(p, .3, 70); c = mix(c, hexc('#9b8580'), (1 - sstep(.0, .2, s)) * .4); return mix(c, hexc('#221716'), np.clip(canals(p) * .5 + slit(p) * .9 + mouth(p) * .8, 0, 1))
    f = skinfin('#3c2f2f', '#1f1819', .55); edge = lambda p, a, t: mix(webbed(26, '#4d3d3c', '#3a2d2d')(p, a, t), hexc('#b3a5a0'), sstep(.93, .98, t))
    b.lobe(.315, .365, 0, [(0, .098), (.12, .1), (.4, .07), (1, .022)], [(0, .035), (.4, .05), (1, .04)], f, thick=.005); b.tooth(b.at(.312, 0, -.05), (0, -.33, 1), .125, .0042, (0, -.1, 0), '#bfae98', '#6b574c', nv=12); b.hard.parts[-1]['share'] = .02
    b.lobe(.4, .69, 0, [(0, .012), (.15, .03), (.6, .032), (.9, .026), (1, .012)], [(0, .015), (1, .03)], f, thick=.004); b.lobe(.715, .97, 0, [(0, .004), (.3, .016), (.7, .012), (1, .002)], [(0, .01), (1, .012)], f, thick=.003); b.lobe(.69, .95, PI, [(0, .006), (.25, .034), (.55, .026), (1, .002)], [(0, .015), (1, .02)], f, thick=.003)
    for sg in (1, -1):  # the wings: each has two joints
        c = f'{sg}'; root = b.at(.33, 2.05, -.2) * np.array([sg, 1, 1]); out = np.array([sg * 1., -.42, -.3]); out /= np.linalg.norm(out); b.joint('wing' + c, root, (0, -sg, 0), amp=.5, bias=.08); b.joint('tip' + c, root + out * .085, (0, -sg, 0), 'wing' + c, amp=.42, phase=-.9)
        b.hard.foil(lambda t: b.at(.308 + .05 * t, 2.05, -.3) * np.array([sg, 1, 1]), lambda t: np.array([sg * (1 - .1 * t), .05 - 1.05 * t, -.3]), [(0, .115), (.12, .165), (.35, .185), (.6, .175), (.85, .125), (1, .055)], [(0, .0), (1, .0)], edge, .009, na=53, nb=18, share=.12); moves(b.hard, 1, b.joints, [(0, .03, 'wing' + c), (.06, .12, 'tip' + c)], out, root)
    b.pect(.515, 2.2, 2.6, [(0, .06), (.4, .075), (1, .045)], 14, '#4d3d3c', '#2c2222', out=.7, fan=(0, -.6), cut=.02, thick=.005)
    b.eye(.218, 1.22, .0165, '#0f221e', pupil=.62, rim='#1d1514', white='#152c27', sink=.88, oval=(1.1, .9))
    return b.build('longnose-chimaera', paint, voxel=.0024, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .5, bump=.5, rough=.4)


@life('atlantic-grenadier')
def _():
    # Nezumia atlantica: a rat-tail. A big, scaly head with a blunt point over a mouth on its underside, a chin barbel, large eyes, a tall first fin with a
    # saw-edged spine, and a tail that tapers to a thread with a fin all along its lower edge.
    b = Fish([(0, .012), (.008, .022), (.03, .037), (.07, .053), (.12, .064), (.18, .071), (.26, .067), (.38, .05), (.55, .031), (.75, .015), (.9, .006), (1, .0018)],
             [(0, .001), (.01, -.006), (.03, -.013), (.05, -.028), (.09, -.05), (.14, -.064), (.2, -.071), (.27, -.066), (.34, -.045), (.5, -.022), (.75, -.008), (.9, -.0035), (1, -.0012)],
             [(0, .006), (.01, .017), (.035, .031), (.08, .04), (.15, .044), (.24, .041), (.36, .028), (.55, .015), (.75, .007), (.9, .0032), (1, .001)])
    cover = lambda s, a: s - .176 + .018 * np.cos(a - .4); lip = lambda p: np.exp(-((p[..., 2] - np.interp(.5 - p[..., 1], [.035, .1], [-.019, -.034])) / .0016)**2) * sstep(.032, .036, .5 - p[..., 1]) * (1 - sstep(.088, .094, .5 - p[..., 1])) * (n_side(p))
    def n_side(p): return (b.sa(p)[2] < .1)
    def scales(p): s, a, k = b.sa(p); x = s * 125; y = a / PI * 27; row = np.floor(x); return np.clip(1 - np.hypot((x - row) * .75, ((y + .5 * (row % 2)) % 1 - .5) * 1.4), 0, 1) * sstep(.06, .17, s) + .6 * (1 - sstep(.06, .17, s)), s, a, k
    def ridge(p): s, a, k = b.sa(p); z = p[..., 2]; return np.exp(-((z - .004 + .06 * (s - .03)) / .0035)**2) * (1 - sstep(.13, .16, s)) * (s > .004)  # the hard edge below its eye
    b.carve = lambda p, n: lip(p) * .004 + np.exp(-(cover(*b.sa(p)[:2]) / .003)**2) * .005 * (b.sa(p)[2] < .8) - ridge(p) * .003
    def paint(p, n):
        e, s, a, k = scales(p); m = fbm(p, 12, 3); c = mix(np.broadcast_to(hexc('#5f514b'), p.shape), hexc('#4a3c37'), sstep(-.2, .8, k + m - .5)) * grain(p, .3, 90); c = mix(c, hexc('#9a8c86'), sstep(.55, .9, e) * .3); c = mix(c, hexc('#231b1a'), (1 - sstep(.18, .4, e)) * .45)
        belly = (1 - sstep(-.45, -.05, k)) * sstep(.15, .2, s) * (1 - sstep(.3, .36, s)); c = mix(c, hexc('#2a2b46'), belly * .75); c = mix(c, hexc('#6d5a55'), (1 - sstep(.1, .17, s)) * .4); c = mix(c, hexc('#8d7a73'), ridge(p) * .5); return mix(c, hexc('#120c0d'), np.clip(lip(p) * .9 + np.exp(-(cover(s, a) / .003)**2) * .8 * (k < .8), 0, 1))
    w, r = '#3a3030', '#120e0f'
    b.ray(.198, .25, 0, [(0, .1), (.2, .096), (.5, .07), (1, .03)], [(0, .05), (1, .05)], 11, w, r, cut=.12); q = b.at(.196, 0, -.05); t = q + np.array([0, -.052, .112]); b.hard.tube([q, (q + t) / 2 + [0, .003, .002], t], [(0, .0032), (1, .0009)], plain('#1d1717', '#5a4c48'), nu=7, nv=16, share=.01)
    for i in range(9): k = .25 + .075 * i; b.tooth(q + (t - q) * k + [0, .004, 0], (0, .6, .9), .006, .0011, colour='#6b5b55', root='#3a2f2d', nv=3)  # the teeth of its spine
    b.ray(.33, .985, 0, [(0, .004), (.5, .006), (1, .003)], [(0, .008), (1, .008)], 60, w, r, cut=.3, thick=.002, nb=4); b.ray(.29, .99, PI, [(0, .025), (.1, .034), (.5, .022), (1, .004)], [(0, .012), (1, .014)], 80, '#4a3d3a', r, cut=.12, thick=.0026, nb=6)
    b.pect(.196, 1.4, 1.75, [(0, .1), (.35, .12), (1, .05)], 18, w, r, out=.45, fan=(.12, -.3)); b.pect(.205, 2.45, 2.75, [(0, .115), (.15, .06), (1, .045)], 9, w, r, out=.35, fan=(-.35, -.75), cut=.1)
    b.hard.tube([(0, .42, -.044), (0, .418, -.056), (0, .412, -.068), (0, .403, -.076)], [(0, .0022), (1, .0006)], plain('#8b7a72'), nu=7, nv=14, share=.02)
    b.eye(.075, 1.12, .0245, '#3a424a', pupil=.6, rim='#1a1415', white='#56616a', flat=.4, sink=.95)
    return b.build('atlantic-grenadier', paint, voxel=.0024, soft=2, relief=lambda p, n: scales(p)[0] * .4 + fbm(p, 120, 3) * .4, bump=.9, rough=.4)


@life('veiled-bristlemouth')
def _():
    # Cyclothone microdon: a finger-long brown fish with a mouth almost as long as its head, bristles for teeth, tiny eyes, matching fins above and below, and
    # small lights along its belly.
    b = Fish([(0, .01), (.012, .024), (.05, .042), (.1, .055), (.17, .064), (.28, .064), (.42, .058), (.55, .05), (.7, .037), (.82, .028), (.88, .03), (1, .032)],
             [(0, .004), (.03, .001), (.09, -.008), (.14, -.02), (.16, -.052), (.22, -.06), (.32, -.056), (.45, -.05), (.55, -.044), (.7, -.03), (.82, -.024), (.88, -.026), (1, -.028)],
             [(0, .009), (.02, .02), (.07, .031), (.15, .038), (.25, .037), (.4, .032), (.6, .022), (.8, .011), (.88, .008), (1, .006)], span=(0, .89))
    b.loft([(0, .31, -.034), (0, .345, -.039), (0, .4, -.0415), (0, .46, -.034), (0, .502, -.021)], [(0, .024), (.3, .036), (.55, .033), (.8, .022), (1, .011)], [(0, .016), (.5, .0125), (1, .006)], 2.3, tag='jaw')
    g = np.random.default_rng(2)
    for sg in (1, -1):
        for i in range(17): k = i / 16; b.tooth((sg * (.004 + .028 * k**.7), .492 - .125 * k, .0035 - .016 * k), (sg * .1, .2, -1), .0085 * g.uniform(.6, 1.15), .0009, nv=3); b.tooth((sg * (.004 + .026 * k**.7), .495 - .125 * k, -.017 - .012 * min(1, 2 * k)), (sg * .1, .2, 1), .008 * g.uniform(.6, 1.15), .0009, nv=3)
    lights = both([b.at(s, 2.75) for s in np.linspace(.2, .48, 10)] + [b.at(s, 2.6) for s in np.linspace(.53, .8, 13)] + [b.at(s, 2.2) for s in np.linspace(.21, .42, 7)] + [np.array([.026, .36 + .022 * i, -.051 + .003 * i]) for i in range(5)]); on = spots(lights, .0052); rim = spots(lights, .0085); inner = opened((.352, -.026), (.5, -.007), .014); cover = lambda s, a: s - .188 + .012 * np.cos(a)
    def paint(p, n):
        s, a, k = b.sa(p); c = mix(np.broadcast_to(hexc('#6a5140'), p.shape), hexc('#4a3529'), sstep(.3, .7, fbm(p, 16, 3))); star = cells(p, 140, 4) + (fbm(p, 260, 3, 2) - .5) * .5; c = mix(c, hexc('#231712'), (1 - sstep(.12, .42, star)) * .6); zig = np.abs(((s * 30 + np.abs(k - .05) * 1.8) % 1) - .5); c = mix(c, hexc('#33231b'), (1 - sstep(.05, .13, zig)) * sstep(.22, .28, s) * .3)
        c = mix(c, hexc('#1b1416'), (1 - sstep(-.5, .2, k)) * sstep(.17, .2, s) * (1 - sstep(.44, .52, s)) * .75); c = mix(c, hexc('#150e0c'), np.exp(-(cover(s, a) / .003)**2) * .8 * (k < .75)); c = mix(c, hexc('#3a201d'), inner(p, n) * (s < .16)); c = mix(c, hexc('#0f0b0c'), rim(p) * .9); return mix(c, hexc('#cfc4d8'), on(p))
    glow = lambda p, n: hexc('#5ab4ff') * on(p)[..., None] * .7; b.carve = lambda p, n: np.exp(-(cover(*b.sa(p)[:2]) / .003)**2) * .003
    w, r = '#786a5a', '#3b2e26'
    b.ray(.51, .69, 0, [(0, .06), (.15, .082), (.5, .06), (1, .02)], [(0, .035), (1, .04)], 13, w, r, cut=.12); b.ray(.52, .8, PI, [(0, .06), (.15, .085), (.5, .055), (1, .016)], [(0, .04), (1, .04)], 18, w, r, cut=.12)
    b.pect(.212, 2.0, 2.3, [(0, .1), (.4, .11), (1, .06)], 10, w, r, out=.4, fan=(.05, -.35)); b.pect(.42, 2.6, 2.85, [(0, .08), (1, .06)], 6, w, r, out=.3, fan=(-.35, -.7))
    b.caudal(.87, [(.01, .026), (.075, .062), (.125, .085), (.088, .035), (.062, 0), (.088, -.033), (.125, -.082), (.075, -.06), (.01, -.024)], webbed(20, w, r), n=20, cut=.05, thick=.004)
    b.eye(.045, 1.1, .0082, '#3a3835', pupil=.55, rim='#130d0c', white='#6b675d', sink=.8)
    return b.build('veiled-bristlemouth', paint, voxel=.0027, soft=2, relief=lambda p, n: fbm(p, 50, 3) * .4, bump=.45, rough=.3, glow=glow)


# --- anglerfish -----------------------------------------------------------------------------------------------
@life('atlantic-footballfish')
def _():
    # Himantolophus groenlandicus, a female: a round black fish with bony studs, a chin that sticks out below a wide, steep mouth, tiny eyes, and a thick
    # fishing rod with a glowing bulb and long tassels at its end.
    b = Fish([(.02, .1), (.04, .15), (.08, .195), (.16, .238), (.28, .262), (.42, .25), (.55, .2), (.66, .13), (.76, .078), (.86, .058), (1, .055)],
             [(.02, .06), (.05, .0), (.09, -.05), (.13, -.085), (.15, -.2), (.2, -.255), (.3, -.275), (.42, -.262), (.55, -.205), (.66, -.13), (.76, -.075), (.86, -.055), (1, -.052)],
             [(.02, .04), (.05, .085), (.1, .13), (.2, .172), (.32, .182), (.45, .165), (.58, .115), (.7, .062), (.82, .032), (1, .024)], power=2.1, span=(.02, .84))
    b.loft([(0, .24, -.165), (0, .35, -.192), (0, .44, -.15), (0, .485, -.085), (0, .497, -.035)], [(0, .07), (.25, .135), (.45, .142), (.68, .112), (.88, .066), (1, .03)], [(0, .03), (.25, .054), (.42, .056), (.75, .034), (1, .017)], 2.3, tag='jaw')
    g = np.random.default_rng(8)
    for sg in (1, -1):
        for row in range(2):
            for i in range(13): k = i / 12; x = .006 + .112 * k**.75; b.tooth((sg * x, .484 - .115 * k**1.7 - .013 * row, .052 - .125 * k**1.5), (0, .25, -1), .02 * g.uniform(.6, 1.1), .0022, (0, -.3, 0), nv=4); b.tooth((sg * x * .92, .487 - .115 * k**1.7 - .012 * row, -.03 - .1 * k**1.2 - .022 * min(1, k * 3)), (0, .1, 1), .025 * g.uniform(.6, 1.1), .0022, (0, -.35, 0), nv=4)
        for i in range(17):  # bony studs, each with a small point
            s, a = g.uniform(.2, .74), g.uniform(.4, 2.65); c = b.at(s, a); n = np.array([c[0], 0, c[2] - float(np.interp(s, *np.array(b.C).T))]); n /= np.linalg.norm(n) + 1e-9; m_ = np.array([sg, 1, 1]); R = g.uniform(.011, .02); b.ball((c - n * .002) * m_, (R, R, R) if s < .6 else R * .7, tag='stud'); b.tooth((c + n * R * .6) * m_, n * m_, R * 1.15, R * .4, colour='#8d8a86', root='#2b2a2c', nv=4)
    inner = opened((.345, -.1), (.49, .012), .05, .075)
    def paint(p, n):
        s, a, k = b.sa(p); m = fbm(p, 5, 3); c = mix(np.broadcast_to(hexc('#17161a'), p.shape), hexc('#2c2a30'), sstep(.35, .8, fbm(p, 16, 6))) * grain(p, .35, 60, 1); c = mix(c, hexc('#4a5266'), sstep(.56, .68, m + (fbm(p, 30, 2) - .5) * .25) * .55)
        f, _ = b.near(p, 'stud'); c = mix(c, hexc('#6c6a6c'), (1 - sstep(.95, 1.25, f)) * .7); w = np.abs(noise(p * np.array([1, 1, 2.2]), 30, 9) - .5); c = mix(c, hexc('#0b0a0c'), (1 - sstep(.0, .05, w)) * .35); return mix(c, hexc('#241216'), inner(p, n) * (s < .16))
    w, r = '#3b383d', '#121114'; b.ray(.665, .76, 0, [(0, .09), (.4, .115), (1, .07)], [(0, .06), (1, .07)], 5, w, r, cut=.2, thick=.01, tip='#8b8488'); b.ray(.7, .775, PI, [(0, .085), (.4, .1), (1, .06)], [(0, .06), (1, .065)], 4, w, r, cut=.2, thick=.01, tip='#8b8488')
    b.pect(.5, 1.45, 1.85, [(0, .11), (.5, .125), (1, .08)], 15, w, r, out=.75, fan=(.4, -.5), cut=.14, thick=.007)
    b.caudal(.83, [(.02, .046), (.12, .1), (.175, .1), (.18, .05), (.182, 0), (.18, -.05), (.175, -.098), (.12, -.096), (.02, -.044)], webbed(8, w, r, '#a59a98'), n=8, cut=.24, thick=.014, na=49)
    q = b.at(.075, 0, -.08); rod = [q, q + [0, .012, .07], q + [0, .03, .15], q + [0, .055, .225]]; b.hard.tube(rod, [(0, .0135), (.5, .0095), (1, .0085)], plain('#1d1b20', '#4b4954', 40), nu=12, nv=26, share=.05); e = rod[-1] + np.array([0, .006, .02])
    b.hard.ball(e, (.021, .021, .025), lambda p, v, u: mix(np.broadcast_to(hexc('#26303c'), p.shape), hexc('#cfe6ee'), sstep(.004, .016, p[..., 2] - e[2])), nu=20, nv=16, share=.04, glow=lambda p, v, u: hexc('#5ad0ff') * sstep(.002, .014, p[..., 2] - e[2])[..., None] * .9)
    for i, (x, y, z, l) in enumerate(((.35, .35, 1, .06), (-.35, .35, 1, .06), (.3, -.3, 1, .05), (-.3, -.3, 1, .05), (.9, -.2, .1, .085), (-.9, -.2, .1, .085), (.5, -.9, -.1, .075), (-.5, -.9, -.1, .075))):
        d = np.array([x, y, z]); d /= np.linalg.norm(d); b.hard.tube([e + d * .014, e + d * (.02 + l * .5) + [0, 0, .006], e + d * (.02 + l) + [0, -.012, -.012]], [(0, .0038), (1, .0014)], plain('#3a4350', '#8fa6b4', 60), nu=6, nv=14, share=.02, glow=lambda p, v, u: hexc('#5ad0ff') * sstep(.86, .97, v)[..., None] * .7)
    b.eye(.125, 1.0, .0125, '#39424e', pupil=.55, rim='#0d0c0e', white='#59697a', flat=.6, sink=.1)
    return b.build('atlantic-footballfish', paint, voxel=.0046, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p, 60, 5), .8)) * .5 + fbm(p, 30, 3) * .5, bump=.8, rough=.26)


@life('whipnose-anglerfish')
def _():
    # Gigantactis vanhoeffeni, a female: a slim black angler whose fishing rod grows from the very tip of its snout and is nearly as long as its body.
    # Hooked teeth line its lower jaw, and four rays of its tail are long. The snout is at s = .42.
    b = Fish([(.42, .006), (.432, .017), (.46, .034), (.5, .05), (.56, .06), (.62, .058), (.7, .044), (.78, .03), (.84, .022), (1, .021)],
             [(.42, -.002), (.44, -.005), (.475, -.011), (.492, -.022), (.503, -.045), (.55, -.056), (.62, -.05), (.7, -.036), (.78, -.024), (.84, -.018), (1, -.017)],
             [(.42, .004), (.435, .013), (.47, .025), (.52, .036), (.6, .038), (.7, .025), (.8, .012), (.86, .008), (1, .006)], span=(.42, .87))
    b.loft([(0, -.03, -.03), (0, .015, -.0335), (0, .045, -.0255), (0, .06, -.0185)], [(0, .012), (.3, .026), (.5, .0245), (.8, .016), (1, .007)], [(0, .006), (.3, .0125), (.5, .009), (1, .0045)], 2.3, tag='jaw')
    g = np.random.default_rng(4)
    for sg in (1, -1):
        for row in range(2):
            for i in range(7): k = i / 6; b.tooth((sg * (.004 + (.019 - .004 * row) * k**.7), .058 - .046 * k - .004 * row, -.0165 - .011 * k), (sg * .55, .25, 1), .0165 * g.uniform(.65, 1.15) * (1 - .3 * k), .0012, (-sg * .3, -.4, 0))
        for i in range(6): k = i / 5; b.tooth((sg * (.004 + .015 * k), .065 - .04 * k, -.004 - .008 * k), (sg * .2, .1, -1), .007 * g.uniform(.7, 1.1), .0009, (0, -.3, 0))
    inner = opened((.004, -.0225), (.07, -.008), .012, .016)
    def paint(p, n):
        s, a, k = b.sa(p); c = mix(np.broadcast_to(hexc('#1a1717'), p.shape), hexc('#353030'), sstep(.35, .8, fbm(p, 18, 3))) * grain(p, .35, 90, 1); pore = np.hypot(.5 - p[..., 1] - .572, p[..., 2] + .028); c = mix(c, hexc('#050505'), (1 - sstep(.002, .0055, pore)) * .5); return mix(c, hexc('#2e1719'), inner(p, n))
    w, r = '#4a4341', '#151212'; b.ray(.765, .812, 0, [(0, .05), (.4, .06), (1, .035)], [(0, .04), (1, .045)], 6, w, r, cut=.16); b.ray(.785, .828, PI, [(0, .045), (.4, .055), (1, .032)], [(0, .035), (1, .04)], 6, w, r, cut=.16)
    b.pect(.585, 1.2, 1.6, [(0, .055), (.5, .068), (1, .045)], 17, w, r, out=.7, fan=(.55, -.45), cut=.1); b.caudal(.862, [(.01, .017), (.1, .05), (.128, .058), (.085, .024), (.075, 0), (.085, -.023), (.128, -.056), (.1, -.048), (.01, -.015)], webbed(9, w, r), n=9, cut=.2, thick=.006, na=55)
    q = np.array([0, .078, .003]); rod = [q, (0, .16, .018), (0, .27, .048), (0, .39, .072), (0, .462, .078)]; b.hard.tube(rod, [(0, .0042), (.15, .0027), (1, .002)], plain('#1d1919', '#4b4240', 60), nu=9, nv=60, share=.05); e = np.array([0, .47, .0785]); light = hexc('#7fe0ff')
    b.hard.ball(e, (.0078, .0105, .0085), lambda p, v, u: mix(np.broadcast_to(hexc('#2b2523'), p.shape), hexc('#dcecec'), sstep(.0, .006, p[..., 1] - e[1])), nu=18, nv=14, share=.03, glow=lambda p, v, u: light * sstep(.0, .006, p[..., 1] - e[1])[..., None] * .9)
    b.hard.tube([e + [0, .009, 0], e + [0, .02, .001], e + [0, .031, .003]], [(0, .004), (1, .0012)], plain('#241e1d', '#5d524d', 120), nu=8, nv=12, share=.02)
    for i in range(9):
        t = i * 2 * PI / 9; o = np.array([math.sin(t), 0, math.cos(t)]); k = e + ([0, .008, 0] if i % 2 else [0, -.007, 0]); b.hard.tube([k + o * .004, k + o * .012 + [0, .006 if i % 2 else -.01, 0], k + o * .015 + [0, .014 if i % 2 else -.026, -.004]], [(0, .0011), (1, .0005)], plain('#8d8078', '#4b423e'), nu=5, nv=9, share=.01)
    b.eye(.482, .95, .0042, '#4a4640', pupil=.55, rim='#0d0b0b', sink=.8)
    return b.build('whipnose-anglerfish', paint, voxel=.0024, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p, 130, 5), .8)) * .5 + fbm(p, 60, 3) * .4, bump=.7, rough=.35)

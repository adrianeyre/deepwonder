"""Corals, anemones, sponges and plants of the tropical reef, for issue #342. Each is one skin of clay, so its branches and polyps join with no seams, and it is light enough to grow in patches."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from sculpt import Clay, V, finish, fuse, join, orb, push, scales, solid, tube
from sculpted import over
from life.reef_fish import maze, put, warp

PI = math.pi
S, UNIT = {}, {}
THING = ((9000, 1024), (2200, 512), (450, 128))


def life(name, unit='x'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)
def turned(a, up=0.): return V(math.cos(a), math.sin(a), up)


def near(p, pts):
    """How far each place is from the nearest of some points, and which point that is."""
    pts = np.asarray(pts, np.float32); d, w = np.empty(len(p), np.float32), np.empty(len(p), int)
    for a in range(0, len(p), 20000): q = ((p[a:a + 20000, None].astype(np.float32) - pts[None])**2).sum(-1); i = q.argmin(1); w[a:a + 20000] = i; d[a:a + 20000] = np.sqrt(q[np.arange(len(q)), i])
    return d, w


def spread(n, k=2.39996): return [(math.sqrt((i + .5) / n), i * k) for i in range(n)]


def dome(n, top=1.25, seed=1, jit=.08):
    """Ways to point that are spread evenly over a dome. top: how far down from straight up they go, in radians."""
    g = np.random.default_rng(seed); out = []
    for i in range(n): z = 1 - (i + .5) / n * (1 - math.cos(top)); a = i * 2.39996 + g.normal(0, jit); q = math.sqrt(max(0, 1 - z * z)); d = V(math.cos(a) * q, math.sin(a) * q, z) + g.normal(0, jit, 3); out.append(d / np.linalg.norm(d))
    return out


def plate(m, c, face, half, high, thick, bend=lambda u, z: 0., top=lambda u: 1., k=.02):
    """An upright plate. c: the middle of its foot. face: the way it looks. bend: how far it leans out at each place. top: how much of its height it reaches at each place along it."""
    c, n = V(*c), turned(face); s = V(-n[1], n[0], 0)
    def f(X, Y, Z):
        x, y, z = X - c[0], Y - c[1], (Z - c[2]) / high; u = (x * s[0] + y * s[1]) / half; w = x * n[0] + y * n[1] - bend(u, z); h = top(np.clip(u, -1, 1)); e = np.maximum((np.abs(u)**2.6 + np.clip(z / np.maximum(h, .05), 0, 9)**3)**(1 / 2.8) - 1, -1) * min(half, high) * .8; t = np.abs(w) - thick * (1 - .35 * np.clip(z, 0, 1)); return np.where((e > 0) & (t > 0), np.hypot(np.maximum(e, 0), np.maximum(t, 0)), np.maximum(e, t))
    r = max(half, high) + .25; m.put(f, c - [r, r, .05], c + [r, r, high * 1.25], k)


def rock(m, r, h, seed=1, k=.03):
    """The dead lump that a coral grows from."""
    g = np.random.default_rng(seed); m.ball((0, 0, 0), (r, r * .92, h), k)
    for i in range(6): a = i * 1.05 + g.uniform(-.3, .3); m.ball(turned(a) * r * .6, (r * .45, r * .42, h * .7), k)


def dead(c, p, z, k=.8): return over(c, '#7a7466', k * sstep(z, z * .2, p[:, 2] + .25 * z * (fbm(p, 9, 41) - .5) * 4))


def done(name, body, paint, shade=.55, bits=(), **kw): return finish(name, join([body, *bits]) if len(bits) else body, paint, .6, shade, levels=THING, **kw)


# --- stony corals ---------------------------------------------------------------------------------------
@life('mushroom-coral')
def _(name):
    # Fungia fungites: one big polyp that lies loose on the bottom, a round dome with hundreds of thin blades that run from a slit in the middle to its edge.
    m = Clay((-.52, -.5, -.02), (.52, .5, .24), .0052); m.ball((0, 0, .03), (.495, .46, .145), .03); m.ball((0, 0, -.13), (.44, .41, .13), .03, cut=True); m.ball((0, 0, .2), (.17, .022, .07), .03, cut=True); body = m.mesh(name)
    def ribs(p):
        # Every blade runs from the slit, so the blades follow the curves that fan out from a short line.
        w = np.arccosh((p[:, 0] + 1j * p[:, 1] * 1.06) / .15 + 1e-6j); v = w.imag + .012 * (fbm(p, 8, 3) - .5); r = np.hypot(np.maximum(np.abs(p[:, 0]) - .12, 0), p[:, 1] * 1.06); f = lambda n: np.abs(np.cos(v * n / 2))**.7; return f(66) + (f(132) - f(66)) * sstep(.17, .24, r), r
    push(body, lambda p, n, o: (.016 * ribs(p)[0] - .006) * sstep(0, .25, n[:, 2]) * sstep(.02, .08, ribs(p)[1]) + .02 * (fbm(p, 5, 7) - .5))
    def paint(k):
        p = k.p; f, r = ribs(p); c = mix(flat(p, '#6b4a2c'), hexc('#b98a58'), f); c = over(c, '#8a5a7a', .35 * sstep(.5, .62, fbm(p, 5, 9))); c = over(c, '#d9b98c', .55 * sstep(.38, .49, r) * f); c = over(c, '#3a2418', .8 * sstep(.022, .008, np.abs(p[:, 1]) + .002) * sstep(.17, .13, np.abs(p[:, 0]))); c = over(c, '#8f8672', .8 * sstep(-.05, -.4, k.n[:, 2])); teeth = np.abs(np.sin(r * 260)); return c * (.86 + .2 * teeth * f)[:, None], .0012 * teeth * f, .62 + 0 * r
    return done(name, body, paint)


@life('bubble-coral')
def _(name):
    # Plerogyra sinuosa: by day it blows its skin up into a heap of soft, see-through bubbles the size of grapes, which hide its sharp skeleton.
    g = np.random.default_rng(4); m = Clay((-.5, -.45, -.02), (.5, .45, .52), .0075); rock(m, .28, .2, 4); B = []
    for i, d in enumerate(dome(120, 1.62, 4, .07)): q = d * V(.38, .33, .36) * g.uniform(.9, 1.04) + [0, 0, .03]; r = g.uniform(.046, .066); B.append(q); m.ball(q, (r, r, r * 1.2), .006)
    for d in dome(26, 1.5, 9, .1): m.ball(d * V(.43, .38, .41) + [0, 0, .03], g.uniform(.022, .034), .006)
    body = m.mesh(name, 1)
    def paint(k):
        p = k.p; d, i = near(p, B); c = mix(flat(p, '#c9c2a6'), hexc('#ece8d8'), sstep(-.2, .9, k.n[:, 2])); c = mix(c, hexc('#a7ad95'), .6 * sstep(.05, .08, d)); streak = np.abs(np.sin(8 * np.arctan2(p[:, 1] - np.array(B)[i, 1], p[:, 0] - np.array(B)[i, 0]) + 5 * fbm(p, 9, 2))); c = over(c, '#ffffff', .25 * sstep(.8, 1, streak)); c = over(c, '#b59a7a', .25 * sstep(.5, .7, fbm(p, 12, 5))); return dead(c, p, .06), .0008 * fbm(p, 60, 3), .26 + .2 * sstep(.05, .08, d)
    return done(name, body, paint, .5)


@life('fire-coral')
def _(name):
    # Millepora platyphylla: not a true coral. Thin upright plates that cross each other, smooth and mustard yellow, with white rims, and with a skin that stings.
    g = np.random.default_rng(12); m = Clay((-.56, -.52, -.02), (.56, .52, .66), .0068); rock(m, .36, .1, 2)
    for r, a in spread(15): c = turned(a) * r * .34; ph = g.uniform(0, 6); tall = g.uniform(.36, .6) * (1.12 - .45 * r); plate(m, (c[0], c[1], 0), a * 1.7 + g.normal(0, .5), g.uniform(.12, .2), tall, g.uniform(.014, .019), lambda u, z, ph=ph: .03 * np.sin(u * 3 + ph) + .05 * z * np.cos(ph), lambda u, ph=ph: 1 - .13 * np.sin(u * 3.4 + ph)**2 - .035 * np.sin(u * 8 + ph * 2)**2, .018)
    body = m.mesh(name); push(body, lambda p, n, o: .008 * (fbm(p, 16, 3) - .5) + .005 * (fbm(p, 34, 8) - .5))
    def paint(k):
        p = k.p; c = mix(flat(p, '#a8782a'), hexc('#c99a3c'), fbm(p, 7, 2)); up = sstep(.15, .9, k.n[:, 2]) * sstep(.15, .3, p[:, 2]); c = over(c, '#f6ecd0', .9 * up); c = over(c, '#6f4a1a', .4 * sstep(.3, .05, p[:, 2])); c = c * (.9 + .2 * sstep(.35, .15, cells(p, 150, 4)))[:, None]; return dead(c, p, .06), -.0008 * sstep(.3, .12, cells(p, 150, 4)), .7 + 0 * up
    return done(name, body, paint)


@life('blue-coral')
def _(name):
    # Heliopora coerulea: thick upright lobes and fingers that merge, brown to grey-green when alive, with a blue skeleton that shows where it is broken and at its tips.
    g = np.random.default_rng(8); m = Clay((-.54, -.5, -.02), (.54, .5, .66), .0075); rock(m, .4, .12, 5)
    for r, a in spread(26):
        c = turned(a) * r * .38; h = g.uniform(.3, .58) * (1.1 - .45 * r); lean = turned(a) * r * .1; w = g.uniform(.03, .045); f = a * 1.3 + g.normal(0, .6)
        for j in range(g.integers(2, 4)): o = turned(f) * (j - 1) * .062; e = c + lean + o * 1.25 + [0, 0, h * g.uniform(.72, 1.)]; m.limb([c + o * .6, (c + e) / 2 + o * .2, e], [w * 1.15, w, w * .78], .035)
    body = m.mesh(name); push(body, lambda p, n, o: .008 * (fbm(p, 15, 3) - .5))
    def paint(k):
        p = k.p; c = mix(flat(p, '#6f6a4e'), hexc('#8a8a6c'), fbm(p, 7, 2)); c = over(c, '#4f7fa8', .45 * sstep(.52, .66, fbm(p, 6, 12))); tip = sstep(.35, .95, k.n[:, 2]) * sstep(.2, .34, p[:, 2]); c = over(c, '#b9c8cc', .75 * tip); pol = sstep(.34, .16, cells(p, 85, 4)); c = over(c, '#e9e6d4', .5 * pol); c = over(c, '#3f4a4e', .4 * sstep(.3, .05, p[:, 2])); return dead(c, p, .07), .0012 * pol, .78 + 0 * tip
    return done(name, body, paint)


@life('cauliflower-coral')
def _(name):
    # Pocillopora verrucosa: a tidy round bush of flattened branches, all covered in small warts, pink to cream with paler tips.
    g = np.random.default_rng(3); m = Clay((-.52, -.5, -.02), (.52, .5, .56), .0062); rock(m, .2, .1, 6); E = []
    for d in dome(58, 1.42, 3, .09):
        L = V(.47, .44, .5) * g.uniform(.88, 1.02); e = d * L; w = g.uniform(.026, .034); a = d * .07; mid = d * L * .58; m.limb([a, mid, e], [.03, w, w * 1.1], .022); s = np.cross(d, V(.3, .1, 1)); s /= np.linalg.norm(s); q = g.uniform(0, PI); s = s * math.cos(q) + np.cross(d, s) * math.sin(q); E.append(e)
        for sg in (1, -1): t = e + s * sg * .042 - d * g.uniform(-.005, .02); m.limb([mid, t], [w * .8, w * .85], .022); E.append(t)
    body = m.mesh(name); push(body, lambda p, n, o: .003 * sstep(.5, .1, cells(p, 33, 7)) * sstep(.08, .2, np.linalg.norm(p, axis=1)))
    def paint(k):
        p = k.p; r = np.linalg.norm(p / V(.5, .47, .52), axis=1); c = mix(flat(p, '#7a3348'), hexc('#c65a78'), sstep(.45, .9, r)); c = over(c, '#eba5b2', .7 * sstep(.88, 1.04, r)); wart = sstep(.42, .15, cells(p, 33, 7)); c = over(c, '#f2bcc4', .4 * wart); pol = sstep(.3, .15, cells(p, 130, 2)); c = over(c, '#5f2638', .3 * pol); return dead(c, p, .05), .0045 * wart - .0006 * pol, .75 + 0 * r
    return done(name, body, paint)


@life('finger-coral')
def _(name):
    # Porites cylindrica: a thicket of smooth, blunt fingers that fork, yellow-brown to pale green, with tiny polyps that make it look like velvet.
    g = np.random.default_rng(6); m = Clay((-.54, -.52, -.02), (.54, .52, .62), .0068); rock(m, .4, .07, 7)
    for r, a in spread(38):
        c = turned(a) * r * .38; h = g.uniform(.3, .52) * (1.08 - .35 * r); w = g.uniform(.024, .031); e = c + turned(a) * r * .1 + g.normal(0, .025, 3) * [1, 1, 0] + [0, 0, h]; mid = c * .5 + e * .5 + g.normal(0, .014, 3); m.limb([c, mid, e], [w * 1.1, w, w * .92], .02)
        for _ in range(g.integers(1, 3)): b = g.uniform(0, 2 * PI); s = c + (e - c) * g.uniform(.4, .65); m.limb([s, s + turned(b) * .05 + [0, 0, .05], s + turned(b) * .07 + [0, 0, g.uniform(.1, .17)]], [w * .9, w * .88, w * .8], .018)
    body = m.mesh(name); push(body, lambda p, n, o: .006 * (fbm(p, 17, 3) - .5))
    def paint(k):
        p = k.p; c = mix(flat(p, '#9a8a4a'), hexc('#b9b06a'), fbm(p, 6, 2)); c = over(c, '#dcd69a', .6 * sstep(.25, .9, k.n[:, 2]) * sstep(.15, .3, p[:, 2])); c = over(c, '#6b5a30', .5 * sstep(.3, .05, p[:, 2])); pol = sstep(.36, .16, cells(p, 110, 3)); c = over(c, '#f0ecc4', .28 * pol); return dead(c, p, .07), .0008 * pol, .85 + 0 * pol
    return done(name, body, paint)


@life('flowerpot-coral')
def _(name):
    # Goniopora: long soft polyps that stand out by day like a pot of daisies, each with a ring of 24 thin petals round a pale mouth.
    g = np.random.default_rng(5); m = Clay((-.52, -.5, -.02), (.52, .5, .54), .0055); rock(m, .27, .2, 8); H = []
    for d in dome(74, 1.5, 5, .07):
        a = d * V(.24, .22, .18); L = g.uniform(.88, 1.02); e = d * V(.45, .42, .46) * L + [0, 0, .01]; m.limb([a, (a + e) / 2 + g.normal(0, .01, 3), e], [.014, .0115, .013], .008); s = np.cross(d, V(.2, .9, .4)); s /= np.linalg.norm(s); t = np.cross(d, s); H.append(e + d * .006)
        for j in range(12): q = 2 * PI * j / 12 + g.uniform(-.1, .1); o = s * math.cos(q) + t * math.sin(q); m.limb([e, e + o * .03 + d * .009, e + o * .052 + d * .004], [.0085, .0068, .006], .004, n=5)
    body = m.mesh(name, 1); H = np.array(H)
    def paint(k):
        p = k.p; d, i = near(p, H); own = np.modf(np.abs(np.sin(i * 12.9898)) * 437.5)[0]; c = mix(flat(p, '#7a8a5a'), hexc('#a3a878'), own); petal = sstep(.014, .024, d) * sstep(.075, .06, d); c = over(c, '#c9b9a0', .7 * petal); c = over(c, '#8f6f9a', .7 * sstep(.04, .054, d) * sstep(.075, .065, d)); c = over(c, '#f2eddc', .9 * sstep(.016, .009, d)); c = over(c, '#5a5a3e', .5 * sstep(.3, .2, np.linalg.norm(p, axis=1))); return dead(c, p, .05), .0005 * fbm(p, 80, 3), .55 + 0 * d
    return done(name, body, paint, .5)


@life('sun-coral')
def _(name):
    # Tubastraea coccinea: a clump of bright orange cups with no algae in them, so it can live in the dark of an overhang. Yellow polyps open from the cups to catch food.
    g = np.random.default_rng(14); m = Clay((-.5, -.48, -.02), (.5, .48, .5), .0058); rock(m, .3, .2, 9); H, D = [], []
    for i, d in enumerate(dome(34, 1.5, 14, .09)):
        e = d * V(.39, .37, .37) * g.uniform(.86, 1.06); r = g.uniform(.045, .06); m.limb([d * .16, d * .28, e], [r * .9, r * .92, r], .02); s = np.cross(d, V(.2, .9, .4)); s /= np.linalg.norm(s); t = np.cross(d, s); H.append(e + d * r * .75); D.append(d)
        m.ball(e + d * r * 1.05, r * .62, .008, cut=True)
        if i % 3:
            for j in range(13): q = 2 * PI * j / 13; o = s * math.cos(q) + t * math.sin(q); m.limb([e + d * r * .5 + o * r * .3, e + d * r * 1.25 + o * r * .75, e + d * r * 1.55 + o * r * (1.5 + .25 * (j % 2))], [.0095, .0082, .0062], .004, n=5)
    body = m.mesh(name, 1); H, D = np.array(H), np.array(D)
    def paint(k):
        p = k.p; d, i = near(p, H); h = ((p - H[i]) * D[i]).sum(1); c = mix(flat(p, '#d9481c'), hexc('#ee6a26'), fbm(p, 9, 2)); t = sstep(-.004, .012, h); c = over(c, '#ffb41c', .95 * t); c = over(c, '#ffd34a', .6 * sstep(.03, .05, h)); c = over(c, '#b5300f', .6 * sstep(.03, .012, d) * (1 - t)); c = over(c, '#8a2f1a', .4 * sstep(.25, .15, np.linalg.norm(p, axis=1))); rib = np.abs(np.sin(np.arctan2((p - H[i])[:, 1], (p - H[i])[:, 0]) * 12)); return dead(c, p, .05), .0008 * rib * (1 - t), .5 - .15 * t
    return done(name, body, paint, .5)


def tentacled(name, seed, n, tip, tone, size=(.47, .44, .5), thick=.0125, foot=.3, tall=.22):
    """Corals with long soft tentacles. tip(m, e, d, s, t, g) makes the end of each one and gives its middle. tone: (stem, end, glow)."""
    g = np.random.default_rng(seed); m = Clay((-.54, -.52, -.02), (.54, .52, .6), .0058); rock(m, foot, tall, seed); E = []; X = V(*size)
    for d in dome(n, 1.5, seed, .07): a = d * V(foot, foot * .93, tall) * .9; e = d * X * g.uniform(.84, 1.04) + g.normal(0, .012, 3); bow = V(.02 * math.sin(d[0] * 9 + seed), .02 * math.cos(d[1] * 8), .02); m.limb([a, (a + e) / 2 + bow, e], [thick * 1.1, thick, thick * .85], .007); s = np.cross(d, V(.2, .9, .4)); s /= np.linalg.norm(s); q = g.uniform(0, PI); t = np.cross(d, s); s, t = s * math.cos(q) + t * math.sin(q), t * math.cos(q) - s * math.sin(q); E.append(tip(m, e, d, s, t, g))
    body = m.mesh(name, 1); E = np.array(E)
    def paint(k):
        p = k.p; d, i = near(p, E); own = np.modf(np.abs(np.sin(i * 12.9898)) * 437.5)[0]; r = np.linalg.norm(p / X, axis=1); c = mix(flat(p, tone[0]), hexc(tone[0]) * .55, sstep(.75, .45, r)); c = over(c, tone[2], .3 * own); c = over(c, tone[1], .95 * sstep(.032, .02, d)); c = c * (.88 + .22 * np.abs(np.sin(r * 90 + 4 * fbm(p, 12, 2))))[:, None]; return dead(c, p, .05), .0004 * fbm(p, 90, 3), .36 + .1 * own
    return done(name, body, paint, .5)


@life('torch-coral')
def _(name):
    # Euphyllia glabrescens: long flowing tentacles, brown-green, each with a round pale tip, so that it looks like a crowd of small torches.
    def tip(m, e, d, s, t, g): m.ball(e, .0185, .004); return e
    return tentacled(name, 21, 128, tip, ('#6f6a3c', '#eaf2c4', '#8fa05a'))


@life('hammer-coral')
def _(name):
    # Fimbriaphyllia ancora: fat tentacles that end in a shape like a hammer or an anchor, green-brown with bright yellow-green ends.
    def tip(m, e, d, s, t, g): m.limb([e - s * .034 - d * .008, e + d * .005, e + s * .034 - d * .008], [.0125, .0145, .0125], .005, n=7); return e
    return tentacled(name, 22, 98, tip, ('#5f6a44', '#cfe27a', '#7f8a5c'), thick=.0135)


@life('star-coral')
def _(name):
    # Dipsastraea: a solid round boulder covered in cups, each a few millimetres from the next, with a raised ring, thin blades inside it and a green middle.
    m = Clay((-.52, -.5, -.02), (.52, .5, .44), .0055); m.ball((0, 0, .02), (.48, .45, .37), .03); m.ball((.18, .1, .1), (.28, .3, .27), .06); m.ball((-.2, -.12, .08), (.26, .28, .25), .06); body = m.mesh(name)
    from sculpt import coords
    C = coords(body.data); C = C[C[:, 2] > -.005]; g = np.random.default_rng(5); C = C[g.permutation(len(C))]; seats = []; grid = {}; gap = .041  # cups sit as close as they can, none nearer to its neighbour than gap
    for q in C:
        c = tuple((q // gap).astype(int)); r = gap * (.86 + .28 * float(noise(q[None], 9, 3)[0]))
        if all(np.linalg.norm(q - o) > r for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1) for o in grid.get((c[0] + a, c[1] + b, c[2] + d), ())): grid.setdefault(c, []).append(q); seats.append(q)
    def cups(p): d, w = near(p, seats); return d, w
    push(body, lambda p, n, o: .012 * (fbm(p, 6, 8) - .5))
    def paint(k):
        p = k.p; e, own = cups(p); c = mix(flat(p, '#7d6a42'), hexc('#a08a58'), fbm(p, 6, 2)); wall = np.exp(-((e - .0158) / .0042)**2); c = over(c, '#cbb886', .75 * wall); c = over(c, '#4f9a62', .88 * sstep(.0135, .0095, e)); c = over(c, '#243a26', .5 * sstep(.005, .002, e)); blade = np.abs(np.sin(np.arctan2(p[:, 1] - np.array(seats)[own, 1], p[:, 0] - np.array(seats)[own, 0]) * 11)); return dead(c * (.9 + .16 * blade)[:, None], p, .05), .0062 * np.exp(-((e - .0155) / .005)**2) - .0036 * sstep(.012, .004, e) + .0011 * blade * np.exp(-((e - .0135) / .0055)**2), .75 + 0 * e
    return done(name, body, paint)


@life('maze-coral')
def _(name):
    # Platygyra: a boulder whose cups have run together into long winding valleys, like a maze, with brown walls and green floors.
    m = Clay((-.52, -.5, -.02), (.52, .5, .46), .0055); m.ball((0, 0, .02), (.485, .455, .4), .03); m.ball((.12, -.14, .1), (.33, .3, .29), .06); body = m.mesh(name)
    g = np.random.default_rng(61); K = g.normal(0, 1, (16, 3)); K /= np.linalg.norm(K, axis=1, keepdims=True); F = g.uniform(0, 2 * PI, 16)
    def wall(p):
        # Lines that run side by side and bend together make long lanes. Waves of the same length in every direction make some of them fork or stop.
        q = p + .24 * np.stack([fbm(p, 5.5, i, 2) for i in (1, 2, 3)], 1); v = np.sin(q @ V(.62, .48, .62) * 118) + .17 * sum(np.cos(p @ (k * 128) + f) for k, f in zip(K, F)) / 2.83; return sstep(.42, .92, v)  # the walls are thin lines between the lanes
    push(body, lambda p, n, o: .012 * (fbm(p, 6, 8) - .5))
    def paint(k):
        p = k.p; a = wall(p); c = mix(flat(p, '#5a7a4e'), hexc('#7d9a62'), fbm(p, 6, 2)); c = over(c, '#8a6238', .95 * sstep(.35, .6, a)); c = over(c, '#c9a26a', .7 * sstep(.75, .95, a)); c = over(c, '#2f4a32', .5 * sstep(.15, .0, a)); tooth = np.abs(np.sin(fbm(p, 26, 7) * 95)); return dead(c * (.88 + .18 * tooth)[:, None], p, .05), .014 * sstep(.3, .75, a) + .0008 * tooth * sstep(.3, .5, a), .78 + 0 * a
    return done(name, body, paint)


# --- black and whip coral -------------------------------------------------------------------------------
@life('black-coral', 'z')
def _(name):
    # Antipathes: a tree with a hard black skeleton that few people see, since living polyps of white to rusty brown cover every twig.
    g = np.random.default_rng(31); m = Clay((-.42, -.2, -.02), (.42, .2, 1.02), .0062); m.ball((0, 0, 0), (.045, .04, .018), .03); W = []
    def grow(a, d, L, r, depth):
        e = a + d * L; mid = (a + e) / 2 + V(g.normal(0, .012), g.normal(0, .012), .012); m.limb([a, mid, e], [r, r * .85, r * .66], .006, n=6); W.append((a, e))
        if depth == 0: return
        for i in range((5, 5, 4)[3 - depth] if depth < 3 else 5):
            f = .25 + .75 * (i + .5) / 5; s = -1 if i % 2 else 1; q = d + V(s * g.uniform(.55, .95), g.normal(0, .3), g.uniform(.05, .3)); q /= np.linalg.norm(q); grow(a + d * L * f, q, L * g.uniform(.42, .6), max(r * .6, .0052), depth - 1)
    grow(V(0, 0, 0), V(.03, 0, 1), .5, .017, 3); grow(V(.01, 0, .3), V(-.35, .05, .93), .38, .012, 2); grow(V(.01, 0, .36), V(.42, -.05, .9), .36, .012, 2)
    body = m.mesh(name, 1)
    def paint(k):
        p = k.p; c = mix(flat(p, '#8a4a2a'), hexc('#c98a5a'), fbm(p, 9, 2)); pol = sstep(.4, .15, cells(p, 95, 3)); c = over(c, '#f3e6d0', .8 * pol); c = over(c, '#1c1614', .9 * sstep(.1, .03, p[:, 2])); return c, .0018 * pol, .7 - .3 * sstep(.1, .03, p[:, 2])
    return done(name, body, paint, .4)


@life('whip-coral', 'z')
def _(name):
    # Junceella: long single whips that never branch, as thick as a pencil, orange-red with rows of white polyps, and bent by the current.
    g = np.random.default_rng(17); m = Clay((-.34, -.34, -.02), (.34, .34, 1.02), .0052); rock(m, .07, .035, 3, .02)
    for i in range(11): a = i * 2.4; h = (1., .82, .9, .7, .95, .62, .78, .52, .86, .45, .68)[i]; f = turned(a) * .035; w = g.uniform(.05, .2); b = a + g.normal(0, .5); m.limb([f, f + turned(b) * w * .2 + [0, 0, h * .35], f + turned(b) * w * .7 + [0, 0, h * .72], f + turned(b + .5) * w * 1.25 + [0, 0, h * .985]], [.0125, .012, .0115, .009], .008, n=26)
    body = m.mesh(name, 1)
    def paint(k): p = k.p; c = mix(flat(p, '#c9421f'), hexc('#e2702e'), fbm(p, 7, 2)); pol = sstep(.42, .2, cells(p * [1, 1, .8], 78, 3)); c = over(c, '#fbf0e2', .85 * pol); return dead(c, p, .03), .0025 * pol, .6 + 0 * pol
    return done(name, body, paint, .4)


# --- soft corals ----------------------------------------------------------------------------------------
@life('toadstool-leather-coral')
def _(name):
    # Sarcophyton: a smooth pale stalk under a wide cap that folds at its edge, with a lawn of short fluffy polyps over the top.
    g = np.random.default_rng(2); m = Clay((-.52, -.52, -.02), (.52, .52, .56), .0058); m.limb([(0, 0, .0), (.01, 0, .14), (0, 0, .3)], [.17, .135, .17], .05)
    def cap(X, Y, Z): a = np.arctan2(Y, X); r = np.hypot(X, Y); e = .47 * (1 + .05 * np.sin(a * 5 + .6)); q = r / e; z0 = .37 + .07 * q**2 * np.sin(a * 5 + .6) * np.clip(q * 1.6 - .5, 0, 1) * 1.5 - .1 * (1 - q**2) * .6 - .05 * q**4; t = np.abs(Z - z0) - .035 * np.sqrt(np.clip(1 - q**6, .02, 1)); return np.maximum(t * .75, (r - e) * .8)
    m.put(cap, V(-.52, -.52, .15), V(.52, .52, .56), .05); body = m.mesh(name, 1); P = []
    for r, a in spread(1100): e = .455 * (1 + .05 * math.sin(a * 5 + .6)) * r; P.append((math.cos(a) * e + g.normal(0, .003), math.sin(a) * e + g.normal(0, .003)))
    P = np.array(P); lawn = lambda p, n: near(p[:, :2], P)[0] + .03 * sstep(.35, .1, n[:, 2]) + .03 * (p[:, 2] < .27)
    push(body, lambda p, n, o: .006 * sstep(.0115, .003, lawn(p, n)) - .001)
    def paint(k):
        p = k.p; d = lawn(p, k.n); c = mix(flat(p, '#a8905c'), hexc('#c4ae78'), fbm(p, 6, 2)); c = over(c, '#dcd0a8', .6 * sstep(.3, .1, p[:, 2])); c = over(c, '#7d6a42', .6 * sstep(.0135, .0095, d)); c = over(c, '#efe6c6', .95 * sstep(.0092, .005, d)); fold = np.abs(np.sin(np.arctan2(p[:, 1], p[:, 0]) * 17 + 3 * fbm(p, 6, 4))); return c, .002 * fold * sstep(.32, .2, p[:, 2]) + .006 * sstep(.0105, .002, d), .65 + 0 * d
    return done(name, body, paint)


@life('finger-leather-coral')
def _(name):
    # Sinularia: a soft, rubbery coral whose short stalk splits into clusters of blunt fingers, cream to pale brown.
    g = np.random.default_rng(10); m = Clay((-.54, -.52, -.02), (.54, .52, .56), .0065); rock(m, .24, .14, 4, .05)
    for d in dome(20, 1.35, 10, .1):
        b = d * V(.27, .25, .25) + [0, 0, .04]; m.limb([d * .06, b], [.07, .055], .05)
        for _ in range(6): q = d + g.normal(0, .38, 3) + [0, 0, .25]; q /= np.linalg.norm(q); L = g.uniform(.12, .21); m.limb([b, b + q * L * .55, b + q * L + [0, 0, .012]], [.032, .026, .019], .022)
    body = m.mesh(name); push(body, lambda p, n, o: .006 * (fbm(p, 20, 3) - .5))
    def paint(k): p = k.p; c = mix(flat(p, '#a08a62'), hexc('#c9b68a'), fbm(p, 6, 2)); r = np.linalg.norm(p / V(.5, .48, .5), axis=1); c = over(c, '#eadfbc', .55 * sstep(.75, 1, r)); c = over(c, '#7a6844', .4 * sstep(.5, .25, r)); pol = sstep(.34, .15, cells(p, 85, 3)); c = over(c, '#f4eed6', .5 * pol); return dead(c, p, .05), .0014 * pol, .7 + 0 * r
    return done(name, body, paint)


@life('pulsing-xenia')
def _(name):
    # Xenia: pale soft stalks that each end in a crown of feathery arms, which open and close all day like small hands.
    g = np.random.default_rng(19); m = Clay((-.52, -.5, -.02), (.52, .5, .56), .0054); rock(m, .3, .07, 6, .04); H = []; D = []
    for d in dome(15, 1.2, 19, .08):
        e = d * V(.35, .33, .33) + [0, 0, .04]; m.limb([d * V(.24, .22, .03), (d * .1 + e) / 2 * V(1.2, 1.2, 1), e], [.046, .04, .05], .03)
        for c in dome(6, 1.15, int(abs(d[0]) * 900) + 2, .06):
            s0 = np.cross(d, V(.2, .9, .4)); s0 /= np.linalg.norm(s0); t0 = np.cross(d, s0); w = s0 * c[0] + t0 * c[1] + d * c[2]; h = e + w * g.uniform(.1, .125); m.limb([e, h], [.017, .0135], .012); s = np.cross(w, V(.3, .2, .9)); s /= np.linalg.norm(s); t = np.cross(w, s); H.append(h); D.append(w); k = g.uniform(.75, 1.15)
            for j in range(8): q = 2 * PI * j / 8; o = s * math.cos(q) + t * math.sin(q); m.limb([h, h + (o * .03 + w * .012), h + o * .054 * k + w * .03], [.0115, .0108, .0082], .006, n=5)
    body = m.mesh(name, 1); H, D = np.array(H), np.array(D)
    def paint(k):
        p = k.p; d, i = near(p, H); h = ((p - H[i]) * D[i]).sum(1); c = mix(flat(p, '#a8977f'), hexc('#c9b89e'), fbm(p, 7, 2)); arm = sstep(.002, .012, h); c = over(c, '#8f7a68', .6 * arm); c = over(c, '#8a7268', .8 * sstep(.012, .004, d)); c = over(c, '#e9dcc6', .6 * sstep(.018, .03, h)); comb = np.abs(np.sin(d * 420)); return dead(c, p, .04), .0012 * comb * arm, .5 + 0 * d
    return done(name, body, paint, .5)


# --- anemones -------------------------------------------------------------------------------------------
@life('tube-anemone', 'z')
def _(name):
    # Cerianthus: lives in a soft tube of its own making that is buried in sand. Two rings of arms come out of the top: long thin ones outside and short ones round its mouth.
    g = np.random.default_rng(23); m = Clay((-.56, -.56, -.02), (.56, .56, 1.02), .0062); m.limb([(0, 0, 0), (.01, 0, .25), (0, 0, .5)], [.072, .066, .075], .02); m.ball((0, 0, .53), (.06, .06, .05), .01, cut=True); m.limb([(0, 0, .2), (0, 0, .57)], [.045, .058], .01); m.ball((0, 0, .6), (.085, .085, .035), .02); O = []
    for i in range(56): a = 2 * PI * i / 56 + g.uniform(-.04, .04); u = .35 + .65 * ((i * 7) % 5) / 4; L = g.uniform(.38, .5); d = turned(a); up = u * .36; m.limb([d * .065 + [0, 0, .6], d * L * .42 + [0, 0, .6 + up * .75], d * L * .8 + [0, 0, .6 + up * 1.0], d * L * 1.06 + [0, 0, .6 + up * .8 - .07]], [.0098, .0085, .0075, .0058], .004, n=12); O.append(d)
    for i in range(26): a = 2 * PI * i / 26; d = turned(a); m.limb([d * .03 + [0, 0, .61], d * .045 + [0, 0, .67], d * .07 + [0, 0, .7]], [.0085, .0078, .006], .004, n=6)
    body = m.mesh(name, 1)
    def paint(k):
        p = k.p; z = p[:, 2]; r = np.hypot(p[:, 0], p[:, 1]); tubed = sstep(.535, .515, z) * (r < .1); c = mix(flat(p, '#d9cfc4'), hexc('#f2ece2'), sstep(.1, .5, r)); c = over(c, '#8f5a8a', .5 * sstep(.55, .8, np.sin(r * 62) * .5 + .5) * (r > .1)); c = over(c, '#7a3f78', .85 * (r < .09) * sstep(.6, .63, z)); c = over(c, '#4a2f3a', .8 * (r < .035) * (z > .55)); q = mix(flat(p, '#5a4c40'), hexc('#8a7a66'), fbm(p * [1, 1, .4], 20, 4)); q = over(q, '#b9ab90', .6 * sstep(.5, .6, fbm(p, 30, 8))); c = put(c, q, tubed); return c, .003 * fbm(p * [1, 1, .4], 30, 4) * tubed, .45 + .45 * tubed
    return done(name, body, paint, .45)


@life('carpet-anemone')
def _(name):
    # Stichodactyla gigantea: a wide folded disc that lies over the sand like a rug, packed with short sticky arms with rounded tips, often home to clownfish.
    g = np.random.default_rng(29); m = Clay((-.53, -.53, -.02), (.53, .53, .3), .0052); m.ball((0, 0, .03), (.26, .25, .07), .05)
    lift = lambda a, q: .1 + .075 * q**2 * np.sin(a * 6 + 1.1 * np.sin(a * 2)) * np.clip(q * 1.5 - .4, 0, 1) + .03 * q
    def disc(X, Y, Z): a = np.arctan2(Y, X); r = np.hypot(X, Y); e = .48 * (1 + .04 * np.sin(a * 6 + 2)); q = np.minimum(r / e, 1.1); t = np.abs(Z - lift(a, q)) - .022; return np.maximum(t * .7, (r - e) * .8)
    m.put(disc, V(-.53, -.53, -.02), V(.53, .53, .3), .03); body = m.mesh(name, 1); P = []
    for r, a in spread(1250): e = .47 * (1 + .04 * math.sin(a * 6 + 2)) * r; P.append((math.cos(a) * e + g.normal(0, .003), math.sin(a) * e + g.normal(0, .003)))
    P = np.array(P); lawn = lambda p, n: near(p[:, :2], P)[0] + .03 * sstep(.3, .1, n[:, 2]) + .03 * sstep(.05, .035, np.hypot(p[:, 0], p[:, 1]))
    push(body, lambda p, n, o: .0065 * sstep(.0115, .003, lawn(p, n)) - .001)
    def paint(k):
        p = k.p; d = lawn(p, k.n); own = fbm(p, 7, 3); c = mix(flat(p, '#857550'), hexc('#a39a68'), own); c = over(c, '#4f452f', .6 * sstep(.0135, .0095, d)); c = over(c, '#d3d6a2', .9 * sstep(.0095, .004, d)); r = np.hypot(p[:, 0], p[:, 1]); c = over(c, '#b89a72', .85 * sstep(.05, .035, r) * (p[:, 2] > .05)); c = over(c, '#5a4632', .8 * sstep(.018, .008, np.abs(p[:, 0]) + .4 * np.abs(p[:, 1])) * (r < .03) * (p[:, 2] > .05)); under = sstep(-.1, -.5, k.n[:, 2]); c = over(c, '#c9b98a', .9 * under); return c, .006 * sstep(.0105, .002, d), .5 + 0 * d
    return done(name, body, paint, .55)


# --- sponges --------------------------------------------------------------------------------------------
@life('vase-sponge', 'z')
def _(name):
    # Callyspongia: tall hollow vases that share a foot, pink to lilac, with ridges and knobs outside and a smooth wall inside.
    g = np.random.default_rng(33); m = Clay((-.42, -.4, -.02), (.42, .4, 1.03), .0072); rock(m, .13, .05, 5); A = []
    for x, y, h, w, lx, ly in [(0, 0, 1., .135, .02, .0), (.2, .06, .72, .115, .08, .02), (-.19, .05, .8, .12, -.07, .03), (.05, -.2, .56, .1, .02, -.07), (-.08, .2, .46, .09, -.03, .06)]:
        b = V(x * .55, y * .55, 0); t = V(x + lx, y + ly, h - .02); mid = (b + t) / 2; m.limb([b, mid, t], [w * .5, w * .82, w], .03); A.append((b, mid, t, w, h))
    for b, mid, t, w, h in A: d = (t - mid) / np.linalg.norm(t - mid); m.limb([b * .5 + mid * .5, mid, t + d * w * 1.5], [w * .26, w * .56, w * .8], .012, cut=True)
    body = m.mesh(name); R = lambda p: np.abs(np.sin(np.arctan2(p[:, 1], p[:, 0]) * 9 + 2.5 * fbm(p, 5, 3))); knob = lambda p: sstep(.45, .12, cells(p, 21, 6)); push(body, lambda p, n, o: .0065 * knob(p) + .004 * (fbm(p, 30, 4) - .5))
    def paint(k):
        p = k.p; inside = np.zeros(len(p))
        for b, mid, t, w, h in A: e = t - b; u = np.clip((p - b) @ e / (e @ e), 0, 1); q = p - b - u[:, None] * e; r = np.linalg.norm(q, axis=1); inside = np.maximum(inside, sstep(.0, -.5, (q * k.n).sum(1) / np.maximum(r, 1e-5)) * (r < w) * sstep(.3, .4, u))
        c = mix(flat(p, '#a8688f'), hexc('#cf94b4'), fbm(p, 6, 2)); c = over(c, '#ecc6d8', .5 * knob(p)); c = over(c, '#6a3a5a', .85 * inside); c = over(c, '#f0d2e0', .55 * sstep(.5, .95, k.n[:, 2]) * sstep(.3, .45, p[:, 2])); pore = sstep(.34, .15, cells(p, 90, 3)); c = over(c, '#7d4668', .45 * pore); return dead(c, p, .05), -.0016 * pore, .8 + 0 * pore
    return done(name, body, paint)


@life('elephant-ear-sponge', 'z')
def _(name):
    # Ianthella basta: one or more great thin fans, as wide as they are tall, yellow-green to purple, with a net of ribs, that stand across the current.
    m = Clay((-.56, -.24, -.02), (.56, .24, 1.03), .0072); m.limb([(0, 0, 0), (0, 0, .2)], [.05, .034], .03)
    plate(m, (0, 0, .1), PI / 2, .5, .9, .0125, lambda u, z: .05 * np.sin(u * 3.2) * z + .05 * u * u * z, lambda u: (1 - .1 * np.abs(np.sin(u * 7)) - .05 * np.abs(np.sin(u * 15 + 1))) * (.32 + .68 * np.sqrt(np.clip(1 - np.abs(u)**3, 0, 1))), .03); m.limb([(0, 0, .02), (.1, .09, .03), (.17, .15, .1)], [.035, .026, .03], .02); plate(m, (.17, .15, .08), PI / 2 + .28, .25, .5, .0115, lambda u, z: .03 * np.sin(u * 4) * z, lambda u: 1 - .12 * np.abs(np.sin(u * 6)), .02)
    def waist(X, Y, Z): return np.maximum(np.maximum(.06 + .62 * np.clip(Z - .1, 0, 1)**.55 - np.abs(X - .03), Z - .42), -1.)
    body = m.mesh(name); a = lambda p: np.arctan2(p[:, 0], p[:, 2] + .08); rib = lambda p: np.abs(np.sin(a(p) * 26 + 2 * fbm(p, 5, 3)))**3; push(body, lambda p, n, o: .004 * rib(p) + .006 * (fbm(p, 9, 2) - .5))
    def paint(k): p = k.p; c = mix(flat(p, '#8f8a2c'), hexc('#c2b23e'), fbm(p, 5, 2)); c = over(c, '#6f4a7a', .5 * sstep(.52, .68, fbm(p, 4, 12))); c = over(c, '#e6da78', .4 * rib(p)); r = np.linalg.norm(p - [0, 0, .08], axis=1); net = np.abs(np.sin(r * 120 + 3 * fbm(p, 9, 8))); c = c * (.84 + .22 * net)[:, None]; c = over(c, '#f2eaa8', .35 * sstep(.4, .9, k.n[:, 2])); return dead(c, p, .04), .0014 * net, .82 + 0 * r
    return done(name, body, paint)


# --- plants ---------------------------------------------------------------------------------------------
@life('sea-grapes')
def _(name):
    # Caulerpa racemosa: runners that creep over rock and send up short stems crowded with round green beads, like bunches of tiny grapes. All of it is a single cell.
    g = np.random.default_rng(37); m = Clay((-.52, -.5, -.02), (.52, .5, .36), .0062)
    for i in range(7): y = -.38 + .125 * i; pts = [(x, y + .05 * math.sin(x * 7 + i * 2), .018) for x in np.linspace(-.46, .46, 6)]; m.limb(pts, [.009] * 6, .008, n=26)
    for x in (-.28, .02, .3): m.limb([(x + .04 * math.sin(y * 8 + x * 9), y, .016) for y in np.linspace(-.42, .42, 6)], [.0085] * 6, .008, n=26)
    B = []
    for r, a in spread(34):
        c = turned(a) * r * .43 + [0, 0, .015]; i = round((c[1] + .38) / .125); c[1] = -.38 + .125 * i + .05 * math.sin(c[0] * 7 + i * 2); h = g.uniform(.15, .28); lean = V(g.normal(0, .05), g.normal(0, .05), h); m.limb([c, c + lean], [.0075, .007], .006); n = int(h / .0165)
        for j in range(n): t = .22 + .8 * j / n; q = j * 2.1; b = c + lean * t + turned(q) * .0225; s = g.uniform(.0165, .0205) * (1.05 - .2 * t); B.append(b); m.ball(b, s, .003)
        m.ball(c + lean * 1.06, .018, .003); B.append(c + lean * 1.06)
    body = m.mesh(name, 1); B = np.array(B)
    def paint(k): p = k.p; d, i = near(p, B); own = np.modf(np.abs(np.sin(i * 12.9898)) * 437.5)[0]; c = mix(flat(p, '#4f8a1e'), hexc('#8fbf3c'), own * .7 + .3 * sstep(.05, .3, p[:, 2])); c = over(c, '#cfe68a', .45 * sstep(.3, .9, k.n[:, 2]) * sstep(.03, .01, d)); c = over(c, '#2f5a14', .5 * sstep(.018, .026, d)); return c, 0 * d, .3 + 0 * d
    return done(name, body, paint, .5)


@life('halimeda')
def _(name):
    # Halimeda: a green seaweed made of chains of hard little discs full of chalk. When it dies, the discs turn white and become much of the sand of the reef.
    g = np.random.default_rng(41); m = Clay((-.52, -.5, -.02), (.52, .5, .5), .0058); m.ball((0, 0, 0), (.14, .13, .05), .03); C = []
    def chain(c, d, n, face):
        for i in range(n):
            f = turned(face + g.normal(0, .5)); f = f - d * (f @ d); f /= np.linalg.norm(f); s = np.cross(d, f); r = g.uniform(.029, .037); q = c + d * r * .92; M = np.stack([s, d, f], 1)
            def disc(X, Y, Z, q=q, M=M, r=r): x, y, z = X - q[0], Y - q[1], Z - q[2]; a, b, w = [x * M[0, j] + y * M[1, j] + z * M[2, j] for j in range(3)]; e = np.hypot(a, b * (1 - .12 * np.sign(b))); return np.maximum((e - r * 1.02), np.abs(w) - .0078)
            m.put(disc, q - r * 1.1, q + r * 1.1, .004); C.append(q); c = q + d * r * .86; d = d + g.normal(0, .22, 3) + [0, 0, .06]; d /= np.linalg.norm(d)
            if i in (1, 3) and g.random() < .55 and n > 3: e = d + s * g.choice([-1, 1]) * .8; chain(c, e / np.linalg.norm(e), n - i - 2, face + .6)
    for d in dome(30, 1.35, 41, .12): chain(d * V(.1, .1, .04), d, int(g.integers(6, 8)), g.uniform(0, 6))
    body = m.mesh(name, 1); C = np.array(C)
    def paint(k): p = k.p; d, i = near(p, C); own = np.modf(np.abs(np.sin(i * 12.9898)) * 437.5)[0]; c = mix(flat(p, '#4a7a2c'), hexc('#7fa64a'), own); c = over(c, '#c9d6a0', .5 * sstep(.022, .034, d)); c = over(c, '#e9e6d2', .85 * (own > .93)); return dead(c, p, .03), .0005 * fbm(p, 60, 3), .6 + 0 * d
    return done(name, body, paint)


@life('bubble-algae')
def _(name):
    # Valonia ventricosa: shiny dark green balls up to the size of a big marble. Each ball is one living cell.
    g = np.random.default_rng(43); m = Clay((-.52, -.48, -.02), (.52, .48, .48), .0058); m.ball((0, 0, -.02), (.4, .36, .09), .03); B, R = [], []
    for x, y, r in [(0, .02, .2), (.27, .08, .15), (-.26, .1, .165), (.1, -.24, .14), (-.16, -.2, .125), (.1, .28, .11), (.36, -.14, .1), (-.38, -.09, .09), (-.1, .31, .085), (.26, -.3, .07), (-.33, -.27, .065), (.38, .22, .06), (.43, .02, .05), (-.02, -.37, .055)]: q = V(x, y, r * .98 + .03); m.ball(q, r, .004); B.append(q); R.append(r)
    body = m.mesh(name, 1); B, R = np.array(B), np.array(R)
    def paint(k):
        p = k.p; q = np.linalg.norm(p[:, None] - B[None], axis=-1) - R if len(p) < 300000 else np.concatenate([np.linalg.norm(a[:, None] - B[None], axis=-1) - R for a in np.array_split(p, 12)]); d = q.min(1); ball = sstep(.008, .003, np.abs(d)); c = mix(flat(p, '#6a6452'), hexc('#a89a88'), fbm(p, 12, 2)); c = over(c, '#a86a7a', .5 * sstep(.5, .6, fbm(p, 8, 7))); g_ = mix(flat(p, '#123f22'), hexc('#2f6f3c'), sstep(-.3, .9, k.n[:, 2])); net = sstep(.1, .02, scales(p, .05, 3, .8)[0]); g_ = over(g_, '#6fa868', .35 * net); g_ = over(g_, '#bfe0c4', .35 * sstep(.75, 1, k.n[:, 2])); return put(c, g_, ball), 0 * d, .9 - .78 * ball
    return done(name, body, paint, .45)


@life('peacocks-tail')
def _(name):
    # Padina: thin fans that curl at the edge like the tail of a peacock, with chalky white bands across them.
    g = np.random.default_rng(47); m = Clay((-.3, -.3, -.02), (.3, .3, .12), .0055); m.ball((0, 0, 0), (.2, .18, .035), .03); m.ball((0, 0, .02), (.09, .08, .04), .03); body = m.mesh(name, 1); bits = []; A, B = 30, 11
    for r, a in spread(15):
        c = turned(a) * r * .27 + [0, 0, .012]; f = a + g.normal(0, .3); R = g.uniform(.17, .3); n = turned(f); s = V(-n[1], n[0], 0); tilt = g.uniform(.35, .7) + .5 * r; ph = g.uniform(0, 6); t, q = np.meshgrid(np.linspace(-1.2, 1.2, A), np.linspace(.06, 1, B), indexing='ij')
        up = n * math.sin(tilt) + V(0, 0, math.cos(tilt)); w = n * math.cos(tilt) - V(0, 0, math.sin(tilt)); edge = R * q * (1 + .05 * np.sin(t * 6 + ph) * q); lean = R * (.05 * np.sin(t * 5 + ph) * q**2 - .2 * t * t * q + .16 * sstep(.75, 1, q)); P = c + edge[..., None] * (np.sin(t)[..., None] * s + np.cos(t)[..., None] * up) - lean[..., None] * w
        N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; co = np.concatenate([(P + N * .0022).reshape(-1, 3), (P - N * .0022).reshape(-1, 3)]); k = A * B; i = lambda x, y: x * B + y; F = [(i(x, y), i(x + 1, y), i(x + 1, y + 1), i(x, y + 1)) for x in range(A - 1) for y in range(B - 1)]; F = F + [tuple(j + k for j in v[::-1]) for v in F]
        rim = [i(x, 0) for x in range(A)] + [i(A - 1, y) for y in range(1, B)] + [i(x, B - 1) for x in range(A - 2, -1, -1)] + [i(0, y) for y in range(B - 2, 0, -1)]; F += [(u, v, v + k, u + k) for u, v in zip(rim, rim[1:] + rim[:1])]; bits.append(solid('fan', 6, co, F, np.tile(q.ravel(), 2), np.tile((t.ravel() + 1.2) / 2.4, 2)))
    def paint(k):
        p = k.p; at = k.u; fan = k.of(6); c = mix(flat(p, '#6f5a34'), hexc('#a58c56'), fbm(p, 7, 2)); band = sstep(.78, .97, np.sin(at * 46 + .8 * np.sin(k.v * 9)) * .5 + .5); c = over(c, '#ddd2b0', .75 * band * sstep(.15, .3, at)); c = over(c, '#4f5a2a', .45 * sstep(.4, .1, at)); c = over(c, '#7a6a3a', .4 * sstep(.7, 1, np.abs(np.sin(k.v * 60))) * sstep(.9, .4, at)); c = over(c, '#fbf7e8', .6 * sstep(.97, .995, at)); return put(dead(flat(p, '#8a8068'), p, .05), c, fan), .0006 * band * fan, .75 + 0 * at
    return done(name, body, paint, .5, bits)


@life('paddle-weed')
def _(name):
    # Halophila ovalis: a small seagrass with pairs of oval leaves on thin stalks, which grow from a runner in the sand. Dugongs like it best of all.
    g = np.random.default_rng(53); m = Clay((-.52, -.5, -.02), (.52, .5, .28), .0058); L = []
    for i in range(6): y = -.36 + .145 * i; m.limb([(x, y + .035 * math.sin(x * 6 + i * 2), .008) for x in np.linspace(-.46, .46, 6)], [.0068] * 6, .006, n=24)
    for x in (-.3, .0, .31): m.limb([(x + .03 * math.sin(y * 8 + x * 9), y, .008) for y in np.linspace(-.37, .37, 6)], [.0066] * 6, .006, n=24)
    for i in range(6):
        for x in np.linspace(-.43, .43, 7):
            y = -.36 + .145 * i + .035 * math.sin(x * 6 + i * 2)
            for sg in (1, -1):
                a = PI / 2 * sg + g.normal(0, .35); h = g.uniform(.05, .09); d = turned(a) * .6 + [0, 0, .8]; c = V(x, y, .008); e = c + d * h; m.limb([c, e], [.0052, .005], .004); f = turned(a) * .62 + [0, 0, g.uniform(.45, .8)]; f /= np.linalg.norm(f); R = g.uniform(.04, .052); q = e + f * R; s = V(-math.sin(a), math.cos(a), 0); n = np.cross(s, f); M = np.stack([s, f, n], 1); L.append((q, s, f, R))
                def leaf(X, Y, Z, q=q, M=M, R=R): u, v, w = [(X - q[0]) * M[0, j] + (Y - q[1]) * M[1, j] + (Z - q[2]) * M[2, j] for j in range(3)]; return np.maximum(np.hypot(u / .62, v) - R * 1.05, np.abs(w - .25 * u * u / R) * .9 - .0068) * .8
                m.put(leaf, q - R * 1.15, q + R * 1.15, .004)
    body = m.mesh(name, 1); Q = np.array([a[0] for a in L]); SS = np.array([a[1] for a in L]); FF = np.array([a[2] for a in L])
    def paint(k): p = k.p; d, i = near(p, Q); u, v = ((p - Q[i]) * SS[i]).sum(1), ((p - Q[i]) * FF[i]).sum(1); leaf = sstep(.062, .054, d); c = mix(flat(p, '#4f7a2c'), hexc('#7fa83f'), fbm(p, 9, 2)); c = over(c, '#b5d07a', .8 * sstep(.004, .0015, np.abs(u))); vein = np.abs(np.sin((v - np.abs(u) * .9) * 260)); c = over(c, '#a6c46a', .35 * sstep(.8, 1, vein)); c = put(mix(flat(p, '#d6cfa8'), hexc('#b9b480'), fbm(p, 20, 3)), c, np.maximum(leaf, sstep(.02, .04, p[:, 2]))); return c, 0 * d, .5 + 0 * d
    return done(name, body, paint, .45)

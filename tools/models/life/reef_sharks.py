"""Sharks of the tropical reef, for issue #340. They share one way of sculpting, and each has its own outline, fins, face and markings."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, sstep
from body import Joints
from sculpt import Clay, V, along, blade, cone, finish, fuse, join, orb, push, scales, skin, tube
from sculpted import over

PI = math.pi
S, UNIT = {}, {}


def life(name):
    def w(f): S[name] = lambda: f(name); UNIT[name] = 'y'; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


def lobe(front, back, tip, thick, lead=1.12, trail=.66, n=8):
    """A fin from its root to its tip. lead: above 1 the front edge is round. trail: below 1 the rear edge is hollow."""
    f, b, t = V(*front), V(*back), V(*tip); out = []
    for v in np.linspace(0, 1, n):
        a, c = f + (t - f) * V(v, v**lead, v), b + (t - b) * V(v, v**trail, v)
        w = .09 * sstep(.45, 1, v); a, c = a - (b - f) * w * .35, c + (b - f) * w  # the tip is round, not a point
        out.append((float(v), a, c, thick * (1 - v)**.8 + .0011))
    return out


def shark(name, loft, fins, eye, mouth, slits, colour, lumps=(), slit=0, cut=(), pits=None, extra=None, after=None, power=2.1, voxel=.0017, span=(.5, -.5), rough=.46, face=.37, crease=(), iris='#26313b', box=.13, keep=None, back=-.24, walk=None, high=.15, sunk=.42):
    """loft: width, height above, depth below and middle. fins: (part, mirrored, stations). eye: (y, z, height, length). mouth: (front, corner, half width, height)
    of the line of the jaw on the underside. slits: (first, step, lowest, highest). slit: how narrow the pupil is, 0 for a round one. colour(s) paints the skin."""
    W, U, D, C = loft; y0, y1 = span; S_ = lambda y: np.clip((y0 - y) / (y0 - y1), 0, 1); at = lambda t, y: curve(t, S_(np.atleast_1d(np.asarray(y, float))))
    m = Clay((-box, y1 - .02, -.14), (box, .53, high), voxel); m.loft(span, W, U, D, C, power)
    for c, r, k, kw in lumps: m.ball(c, r, k, **kw)
    for c, r, k, kw in cut: m.ball(c, r, k, cut=True, **kw)
    body = m.mesh(name); fuse(body, [b for part, mirror, st in fins for b in blade('fin', part + .25, st, mirror=mirror, tip=.14)], .014, 14)
    mf, mc, mw, mz = mouth
    def jaw(p): x = np.abs(p[:, 0]); return np.where((x < mw * 1.02) & (p[:, 2] < mz), np.abs(p[:, 1] - (mf - (mf - mc) * np.minimum(x / mw, 1)**2.2)) * np.minimum(1, mw / (mw + 1.6 * x) * 1.6), 9.)
    s0, ds, lo, hi = slits; gz = (lo + hi) / 2; gh = (hi - lo) / 2
    def gill(p):
        q = (p[:, 2] - gz) / gh; d = np.min([np.abs(p[:, 1] - (s0 - ds * i + .007 * (1 - q * q) - .006 - .004 * q)) for i in range(5)], 0); return d, sstep(1., .84, np.abs(q)) * (np.abs(p[:, 0]) > .02)
    def folds(p, n, o):
        d, k = gill(p); b = o[:, 0] < .5; out = b * (-.0017 * np.exp(-(d / .0021)**2) * k + .0011 * np.exp(-((d - .0045) / .0026)**2) * k - .0026 * np.exp(-(jaw(p) / .0019)**2) + .0012 * np.exp(-((jaw(p) - .0055) / .003)**2) + .0007 * (fbm(p * [1, .4, 1], 16, 8, 3) - .5))
        for z_, w, a, yy in crease: out = out + b * a * np.exp(-((p[:, 2] - np.interp(p[:, 1], [q[0] for q in yy], [q[1] for q in yy]) * z_) / w)**2) * sstep(yy[-1][0], yy[-1][0] - .03, p[:, 1]) * sstep(yy[0][0], yy[0][0] + .03, p[:, 1])
        return out
    push(body, folds); ey, ez, eh, el = eye; ex = skin(body, ey, ez, .004); bits = [body]
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - el * sunk), ey, ez), (el * .75, el, eh), turn=sg * 10))
    if extra: bits += extra(body)
    def paint(k):
        p, n = k.p, k.n; s = type('S', (), {})(); s.p, s.n, s.k = p, n, k; s.sym = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1); s.ax, s.y, s.z = s.sym.T; s.body = (k.part < .12).astype(float); s.s = S_(s.y); mid = curve(C, s.s); s.up = (s.z - mid) / np.where(s.z > mid, np.maximum(curve(U, s.s), .004), np.maximum(curve(D, s.s), .004)); where = {1: (s.z < .03) & (s.y > back), 2: (s.z > 0) & (s.y > back), 3: (s.z < 0) & (s.y > back), 4: s.y < back}; s.fin = lambda i: ((np.abs(k.part - i - (.25 if i < 5 else 0)) < .3) & where.get(i, True)).astype(float);  # a number runs through those of other fins where its own fin joins the body
        s.under = sstep(.15, -.15, n[:, 2]); s.v, s.u = k.v, k.u
        c = colour(s); d, g = gill(p); c = over(c, '#1d2022', np.exp(-(d / .0012)**2) * g * s.body * .9); c = over(c, '#24292b', np.exp(-(d / .0034)**2) * g * s.body * .28); j = jaw(p); c = over(c, '#3a2624', sstep(.0021, .0007, j) * s.body * .92); c = over(c, '#c99f95', .35 * sstep(.006, .002, j) * s.body)
        e = np.hypot((s.y - ey) / el, (s.z - ez) / eh) + 4 * (np.abs(s.ax - ex) > .012); c = over(c, '#1f2224', .75 * s.body * sstep(1.42, 1.05, e)); eyes = k.of(5); q = np.hypot((s.y - ey) / (el * (slit or .34)), (s.z - ez) / (eh * (.8 if slit else .36))); ec = mix(flat(p, '#050607'), hexc(iris), sstep(.9, 1.12, q)); ec = over(ec, '#0d0e0f', sstep(.36, .46, k.u)); c = c + (ec - c) * eyes[:, None]
        if after: c = after(s, c)
        h = (fbm(p, 420, 3, 2) * .0002 + fbm(p * [1, .3, 1], 60, 4, 3) * .0005) * (1 - eyes) - .0014 * np.exp(-(d / .0014)**2) * g * s.body; r = (rough + .08 * fbm(p, 20, 7)) * (1 - eyes) + .12 * eyes; return c, h, r
    fine = lambda p: np.maximum.reduce([.75 * sstep(face, face + .03, p[:, 1]) * (np.abs(p[:, 0]) < .1), .5 * (np.abs(p[:, 0]) > at(W, p[:, 1]) + .008), .45 * (p[:, 2] > at(C, p[:, 1]) + at(U, p[:, 1]) + .008), (keep(p) if keep else 0) + np.zeros(len(p))])
    rig = None
    if walk:  # it pushes with one fin of each pair, then with the other
        J = Joints()
        for nm, (px, py, pz), amp, ph in walk:
            for sg, q in ((1, 'r'), (-1, 'l')): J.add(nm + q, (sg * px, py, pz), (0, .25, 1), amp=sg * amp, phase=ph + (0 if sg > 0 else PI))
        def moves(p):
            out = np.zeros((len(p), 3)); far = np.abs(p[:, 0]) - at(W, p[:, 1]) * .8
            for nm, (px, py, pz), *_ in walk:
                for sg, q in ((1, 'r'), (-1, 'l')): on = (p[:, 0] * sg > 0) & (np.abs(p[:, 1] - py + .02) < .075) & (p[:, 2] < pz + .03) & (far > 0); w = J.weigh(far, [(.0, .022, nm + q)]); out[on] = w[on]
            return out
        rig = (J, moves)
    return finish(name, join(bits), paint, detail=fine, thin=(7,), rig=rig)


def tail(root, top, low, thick=.0085, deep=.022):
    """Two lobes of a tail. root: (y, z) where the body ends. top and low: the (y, z) tips."""
    y, z = root; return [(4, False, lobe((0, y + .012, z - .004), (0, y - .078, z - .006), (0, *top), thick, 1.0, .74, 10)), (4, False, lobe((0, y + .008, z + .006), (0, y - .072, z + .008), (0, *low), thick * .9, 1.12, .6))]


def spots(p, size, seed, lo, hi): return sstep(hi, lo, cells(p, size, seed))


# --- sharks that swim in open water -------------------------------------------------------------------
@life('tiger-shark')
def _(name):
    # Galeocerdo cuvier: a very blunt, wide head, a long lip fold, a large dark eye, a deep front half and thin tail, a long upper tail lobe, and dark bars and spots that fade with age.
    loft = ([(0, .022), (.008, .037), (.025, .05), (.05, .0585), (.09, .066), (.14, .071), (.2, .075), (.28, .077), (.38, .071), (.5, .055), (.62, .035), (.72, .021), (.76, .016), (.84, .0095), (1, .003)],
            [(0, .012), (.008, .022), (.025, .032), (.05, .04), (.09, .051), (.14, .061), (.22, .071), (.3, .075), (.4, .068), (.52, .05), (.64, .033), (.72, .022), (.77, .0175), (.86, .01), (1, .003)],
            [(0, .012), (.008, .02), (.025, .029), (.05, .039), (.09, .054), (.14, .067), (.22, .079), (.3, .083), (.4, .074), (.52, .053), (.64, .032), (.72, .02), (.77, .016), (.86, .009), (1, .003)],
            [(0, .006), (.1, 0), (.7, .002), (.76, .006), (.84, .034), (.92, .075), (1, .118)])
    fins = [(1, True, lobe((.055, .292, -.045), (.05, .205, -.04), (.19, .17, -.092), .0105)), (2, False, lobe((0, .178, .068), (0, .088, .066), (0, .075, .158), .009)), (2, False, lobe((0, -.118, .03), (0, -.16, .027), (0, -.165, .062), .0045)), (3, False, lobe((0, -.13, -.028), (0, -.17, -.022), (0, -.178, -.062), .0045)),
            (3, True, lobe((.018, .0, -.045), (.012, -.05, -.034), (.05, -.05, -.078), .006)), *tail((-.262, .008), (-.5, .124), (-.348, -.088))]
    def colour(s):
        p = s.p; rag = (fbm(s.sym, 14, 3, 4) - .5) * .5; back = mix(flat(p, '#6f7670'), hexc('#4b534f'), sstep(-.1, .9, s.up)); back = back * (.88 + .24 * fbm(p * [1, .3, 1], 30, 5))[:, None]; belly = mix(flat(p, '#e6e4da'), hexc('#cfcdc1'), sstep(.4, .8, fbm(p, 12, 6))); up = np.maximum(sstep(-.32, -.12, s.up + rag * .35), sstep(-.24, -.29, s.y))
        q = s.sym + (np.stack([fbm(s.sym, 24, i, 3) for i in (1, 2, 3)], 1) - .5) * .02; f = np.abs(((s.y + .12 * (q[:, 2] - .02) + .016 * (fbm(s.sym, 15, 9) - .5)) / .034) % 1 - .5) * 2; bars = sstep(.52, .78, f + .5 * (fbm(q, 45, 4, 3) - .5)) * sstep(-.42, -.02, s.up) * sstep(.33, .24, s.y) * (1 - .35 * sstep(-.18, -.26, s.y)); blot = spots(q, 52, 7, .2, .3) * sstep(-.3, .1, s.up) * sstep(.36, .3, s.y); dark = np.maximum(bars * .46 * (.45 + .55 * sstep(.35, .6, fbm(s.sym, 22, 77, 3))), blot * .4)
        c = belly + (back - belly) * up[:, None]; c = over(c, '#2d332f', dark * s.body); t = over(back, '#2d332f', .55 * sstep(.45, .75, f) * (s.fin(4) + s.fin(2))); t = t + (belly - t) * ((s.fin(1) + s.fin(3)) * s.under * .92)[:, None]; t = over(t, '#3f4642', .5 * sstep(.75, .98, s.v) * (s.fin(1) + s.fin(2) + s.fin(4))); on = (1 - s.body) * (1 - s.fin(5)); return c + (t - c) * (on * sstep(.0, .15, s.v))[:, None]
    def fold(s, c): d, _ = along(s.sym, [(.05, .405, -.03), (.053, .432, -.026), (.047, .452, -.023)]); return over(over(c, '#2a2d2b', .75 * sstep(.0016, .0005, d) * s.body), '#1e2120', s.body * sstep(.0055, .003, np.linalg.norm((s.sym - [.031, .487, -.0115]) / [1.3, 1, .7], axis=1)))
    return shark(name, loft, fins, (.438, .0155, .0074, .0074), (.462, .388, .051, -.012), (.326, .0125, -.04, .024), colour, [((.046, .44, .02), (.013, .026, .012), .012, dict(mirror=True))], after=fold, iris='#1d2426')


@life('grey-reef-shark')
def _(name):
    # Carcharhinus amblyrhynchos: stout, with a fairly long round snout, round eyes, a plain grey back with no ridge, a white belly, and a wide black edge along the whole rear of its tail.
    loft = ([(0, .008), (.01, .019), (.03, .031), (.06, .042), (.1, .053), (.16, .062), (.24, .068), (.34, .069), (.44, .06), (.56, .043), (.66, .027), (.74, .017), (.78, .013), (.86, .008), (1, .003)],
            [(0, .006), (.01, .0135), (.03, .0225), (.06, .033), (.1, .046), (.16, .06), (.24, .073), (.34, .077), (.44, .068), (.56, .049), (.66, .031), (.74, .02), (.78, .016), (.86, .009), (1, .003)],
            [(0, .006), (.01, .0125), (.03, .0215), (.06, .032), (.1, .045), (.16, .06), (.24, .074), (.34, .078), (.44, .068), (.56, .048), (.66, .03), (.74, .019), (.78, .015), (.86, .009), (1, .003)],
            [(0, .002), (.1, 0), (.72, .002), (.78, .008), (.86, .044), (.93, .088), (1, .13)])
    fins = [(1, True, lobe((.05, .262, -.05), (.046, .18, -.042), (.172, .118, -.108), .01, 1.15, .6)), (2, False, lobe((0, .168, .068), (0, .078, .068), (0, .07, .176), .009, 1.2, .55)), (2, False, lobe((0, -.13, .027), (0, -.17, .025), (0, -.178, .054), .0042)), (3, False, lobe((0, -.13, -.026), (0, -.17, -.022), (0, -.178, -.06), .0042)),
            (3, True, lobe((.018, -.01, -.045), (.012, -.058, -.034), (.05, -.06, -.078), .0055)), *tail((-.272, .012), (-.5, .136), (-.355, -.095))]
    def colour(s):
        p = s.p; rag = (fbm(s.sym, 10, 3, 3) - .5) * .25; back = mix(flat(p, '#8b9190'), hexc('#5f686b'), sstep(-.1, .9, s.up)); back = back * (.92 + .16 * fbm(p * [1, .25, 1], 30, 5))[:, None]; belly = mix(flat(p, '#f0eee8'), hexc('#dcdad3'), sstep(.4, .8, fbm(p, 12, 6))); flank = -.15 + .3 * np.exp(-((s.y - .02) / .09)**2); c = belly + (back - belly) * np.maximum(sstep(flank - .1, flank + .1, s.up + rag), sstep(-.25, -.31, s.y))[:, None]; c = over(c, '#15181a', .9 * s.body * sstep(-.3, -.34, s.y) * sstep(.1, -.6, s.up))
        t = back * .98; low = s.fin(1) + s.fin(3); t = t + (belly - t) * (low * s.under * .95)[:, None]; t = over(t, '#15181a', s.fin(4) * sstep(.58, .78, s.u + .1 * (fbm(p, 50, 3) - .5))); t = over(t, '#15181a', .9 * low * s.under * sstep(.72, .9, s.v)); t = over(t, '#22272a', .75 * (s.fin(3) + s.fin(1)) * sstep(.85, .97, s.v)); t = over(t, '#e7e9e8', .7 * s.fin(2) * (s.y > .03) * sstep(.9, .99, s.u)); t = over(t, '#22272a', .8 * s.fin(2) * (s.y < -.1) * sstep(.55, .9, s.v)); return c + (t - c) * ((1 - s.body) * (1 - s.fin(5)) * sstep(0, .15, s.v))[:, None]
    nose = lambda s, c: over(c, '#25292b', s.body * sstep(.005, .0028, np.linalg.norm((s.sym - [.0225, .472, -.0125]) / [1.4, .8, .8], axis=1)))
    return shark(name, loft, fins, (.424, .0085, .0068, .0068), (.437, .392, .034, -.01), (.316, .0115, -.036, .02), colour, [((.037, .428, .014), (.011, .02, .009), .01, dict(mirror=True))], after=nose, slit=.3, iris='#8d9a8c')


@life('whitetip-reef-shark')
def _(name):
    # Triaenodon obesus: slender, with a very short, broad snout, flaps like tubes at the nostrils, oval eyes under a ridge, grey-brown skin with a few dark spots, and white tips on the first back fin and the tail.
    loft = ([(0, .017), (.008, .028), (.025, .037), (.05, .0435), (.09, .05), (.15, .056), (.24, .059), (.34, .057), (.46, .049), (.58, .036), (.68, .024), (.75, .016), (.79, .0125), (.87, .008), (1, .003)],
            [(0, .008), (.008, .014), (.025, .02), (.05, .0265), (.09, .036), (.15, .046), (.24, .055), (.34, .056), (.46, .049), (.58, .038), (.68, .027), (.75, .019), (.79, .0155), (.87, .009), (1, .003)],
            [(0, .008), (.008, .013), (.025, .019), (.05, .0255), (.09, .035), (.15, .046), (.24, .056), (.34, .057), (.46, .05), (.58, .037), (.68, .026), (.75, .018), (.79, .0145), (.87, .009), (1, .003)],
            [(0, 0), (.1, 0), (.72, .002), (.79, .008), (.87, .034), (.94, .068), (1, .1)])
    fins = [(1, True, lobe((.045, .288, -.035), (.042, .205, -.03), (.158, .165, -.066), .0095, 1.15, .7)), (2, False, lobe((0, .115, .05), (0, .032, .048), (0, .03, .128), .0082, 1.15, .68)), (2, False, lobe((0, -.1, .032), (0, -.158, .028), (0, -.158, .083), .006)), (3, False, lobe((0, -.112, -.03), (0, -.165, -.024), (0, -.168, -.078), .0055)),
            (3, True, lobe((.016, .005, -.038), (.011, -.048, -.03), (.048, -.05, -.068), .0055)), *tail((-.285, .012), (-.5, .106), (-.358, -.072), .0078)]
    def colour(s):
        p = s.p; rag = (fbm(s.sym, 9, 3, 3) - .5) * .5; back = mix(flat(p, '#8a8577'), hexc('#5d5a51'), sstep(-.2, .9, s.up)); back = back * (.9 + .2 * fbm(p * [1, .3, 1], 30, 5))[:, None]; belly = mix(flat(p, '#e9e5d9'), hexc('#d3cdbd'), sstep(.4, .8, fbm(p, 12, 6))); c = belly + (back - belly) * np.maximum(sstep(-.5, -.1, s.up + rag * .5), sstep(-.26, -.31, s.y))[:, None]; c = over(c, '#f4f4ef', s.body * sstep(-.432, -.442, s.y)); c = over(c, '#33312c', .75 * s.body * spots(p, 24, 31, .09, .13) * sstep(-.6, -.2, s.up) * sstep(.38, .3, s.y))
        t = back * .96; low = s.fin(1) + s.fin(3); t = t + (belly - t) * (low * s.under * .85)[:, None]; first = s.fin(2) * (s.y > -.06); upper = s.fin(4) * (s.z > .03); rag2 = .06 * (fbm(p, 60, 3) - .5); t = over(t, '#f4f4ef', first * sstep(.68, .76, s.v + rag2)); t = over(t, '#f4f4ef', upper * sstep(.74, .82, s.v + rag2)); t = over(t, '#dcdad0', .6 * s.fin(2) * (s.y < -.06) * sstep(.8, .9, s.v)); return c + (t - c) * ((1 - s.body) * (1 - s.fin(5)) * sstep(0, .15, s.v))[:, None]
    def flaps(body): return [cone(6, (sg * .017, .492, -.006), (sg * .019, .4985, -.0185), .0046, .8, bend=(0, .001, 0), nu=10, nv=8) for sg in (1, -1)]
    def nose(s, c): c = over(c, '#8a8272', s.fin(6)); return over(c, '#23231f', s.body * sstep(.0052, .003, np.linalg.norm((s.sym - [.0225, .491, -.0075]) / [1.3, 1, .8], axis=1)))
    return shark(name, loft, fins, (.4455, .0125, .0052, .0078), (.474, .422, .034, -.008), (.346, .0125, -.024, .018), colour, [((.034, .448, .0165), (.01, .024, .007), .008, dict(mirror=True))], extra=flaps, after=nose, slit=.2, iris='#b9b49a')


# --- sharks that live on the seabed -------------------------------------------------------------------
def paddle(root, tip, r0, r1, thick):
    """A round fin. root and tip are the middles of its two ends, r0 and r1 how wide it is at each, from front to back."""
    a, b = V(*root), V(*tip); return [(v, a + (b - a) * v + V(0, w, 0), a + (b - a) * v - V(0, w, 0), thick * (1 - .75 * v) + .001) for v, w in ((0, r0), (.3, r0 * .6 + r1 * .5), (.65, r1), (.88, r1 * .93), (1, r1 * .7))]


def ribbon(top, low, x=0., thick=.006, n=12):
    """A long tail fin. top and low give the height of its two edges along y."""
    a, b = top[0][0], top[-1][0]; f = lambda t, y: np.interp(-y, [-q[0] for q in t], [q[1] for q in t]); return [(float(v), V(x, a + (b - a) * v, f(top, a + (b - a) * v)), V(x, a + (b - a) * v, f(low, a + (b - a) * v)), thick * (1 - v)**.7 + .0011) for v in np.linspace(0, 1, n)]


@life('epaulette-shark')
def _(name):
    # Hemiscyllium ocellatum: thin and long, with a tail of more than half its length, round fins that it walks on, two back fins far behind, and a large black eyespot with a white ring behind each gill.
    loft = ([(0, .009), (.01, .0165), (.03, .0235), (.06, .0305), (.1, .036), (.15, .039), (.22, .038), (.32, .034), (.42, .0275), (.55, .02), (.7, .0135), (.85, .008), (1, .003)],
            [(0, .007), (.01, .0125), (.03, .0185), (.06, .0245), (.1, .029), (.15, .031), (.22, .031), (.32, .029), (.42, .0245), (.55, .019), (.7, .0135), (.85, .008), (1, .003)],
            [(0, .007), (.01, .011), (.03, .0155), (.06, .02), (.1, .024), (.15, .027), (.22, .028), (.32, .0265), (.42, .0225), (.55, .0175), (.7, .012), (.85, .007), (1, .0025)], [(0, -.004), (.06, 0), (1, 0)])
    fins = [(1, True, paddle((.03, .322, -.015), (.098, .292, -.036), .026, .034, .008)), (3, True, paddle((.022, .135, -.014), (.072, .105, -.031), .024, .029, .0075)), (2, False, lobe((0, .088, .02), (0, .03, .018), (0, .022, .075), .0068, 1.1, .8)), (2, False, lobe((0, -.045, .014), (0, -.1, .012), (0, -.106, .064), .006, 1.1, .8)),
            (3, False, ribbon([(-.255, -.006), (-.36, -.004)], [(-.255, -.008), (-.28, -.022), (-.34, -.024), (-.36, -.01)])), (4, False, ribbon([(-.36, .006), (-.42, .01), (-.475, .012), (-.5, .006)], [(-.36, -.008), (-.385, -.022), (-.45, -.019), (-.468, -.014), (-.49, -.014), (-.5, -.006)]))]
    def colour(s):
        p = s.p; c = mix(flat(p, '#d9bd92'), hexc('#b98f5d'), sstep(-.3, 1, s.up + .6 * (fbm(s.sym, 10, 3, 3) - .5))); c = over(c, '#efe5cf', sstep(-.25, -.75, s.up) * s.body); c = over(c, '#a67c4f', .45 * sstep(.5, .7, fbm(p, 14, 8)) * sstep(-.3, .1, s.up)); saddle = sstep(.45, .8, .5 + .5 * np.cos((s.y - .1) / .078 * 2 * PI)) * sstep(.1, .8, s.up); c = over(c, '#96683d', .4 * saddle * sstep(.34, .2, s.y))
        q = s.sym + (np.stack([fbm(s.sym, 40, i, 2) for i in (1, 2, 3)], 1) - .5) * .006; big = spots(q, .0 + 33, 5, .22, .3) * sstep(.25, .35, fbm(s.sym, 17, 6)); small = spots(q, 60, 9, .2, .28) * sstep(.45, .55, fbm(s.sym, 21, 16)); d = np.maximum(big, small * .8) * sstep(-.75, -.35, s.up); eye = np.hypot((s.y - .262) / 1.12, s.z - .0055) + (s.ax < .012) * 1.; d = d * sstep(.027, .031, eye); c = over(c, '#3c2414', .88 * d)
        c = over(c, '#f3ead8', s.body * sstep(.0235, .0212, eye) * sstep(.0162, .018, eye)); c = over(c, '#130d0a', s.body * sstep(.018, .0164, eye))
        t = mix(flat(p, '#c79c68'), hexc('#dcbf94'), s.v); t = over(t, '#3c2414', .85 * spots(p, 46, 12, .22, .32)); edge = np.maximum(sstep(.86, .97, s.v), .8 * sstep(.9, .99, s.u)); t = over(t, '#f6eedd', .85 * edge * (s.fin(1) + s.fin(3))); t = over(t, '#4b2f1b', .6 * s.fin(2) * sstep(.35, .1, s.u) * sstep(.3, .6, s.v)); return c + (t - c) * ((1 - s.body) * (1 - s.fin(5)) * sstep(0, .2, s.v))[:, None]
    def barbels(body): return [cone(6, (sg * .0085, .492, -.0095), (sg * .0125, .4955, -.0215), .0021, .8, nu=8, nv=7) for sg in (1, -1)]
    nose = lambda s, c: over(over(c, '#e6d3b0', s.fin(6)), '#4c3320', .7 * s.body * sstep(.006, .0035, np.linalg.norm((s.sym - [.026, .423, .004]) / [1.5, 1.2, .8], axis=1)))  # the hole behind the eye
    return shark(name, loft, fins, (.4395, .0125, .0042, .0062), (.482, .466, .0145, -.008), (.372, .0105, -.006, .012), colour, [((.0195, .44, .0145), (.007, .014, .006), .007, dict(mirror=True))], extra=barbels, after=nose, slit=.3, iris='#8c7440', voxel=.0013, back=-.358, high=.1, rough=.5, walk=[('fore', (.028, .33, -.014), .42, 0), ('hind', (.02, .145, -.013), .42, PI)])


@life('zebra-shark')
def _(name):
    # Stegostoma tigrinum: an adult is sandy with small dark spots, and has ridges along its sides, a tail fin as long as the rest of it, a round head with small eyes, and wide front fins.
    loft = ([(0, .018), (.008, .031), (.025, .043), (.05, .053), (.09, .0615), (.14, .066), (.21, .067), (.3, .059), (.4, .044), (.5, .031), (.62, .02), (.78, .011), (.92, .006), (1, .003)],
            [(0, .013), (.008, .022), (.025, .032), (.05, .043), (.09, .054), (.14, .063), (.21, .068), (.3, .063), (.4, .049), (.5, .035), (.62, .0235), (.78, .013), (.92, .007), (1, .003)],
            [(0, .012), (.008, .018), (.025, .026), (.05, .034), (.09, .042), (.14, .048), (.21, .051), (.3, .046), (.4, .035), (.5, .025), (.62, .017), (.78, .0095), (.92, .005), (1, .0025)], [(0, -.004), (.1, 0), (1, .004)])
    fins = [(1, True, [(0, (.05, .365, -.025), (.05, .262, -.022), .0115), (.35, (.105, .345, -.041), (.1, .228, -.038), .0085), (.7, (.16, .298, -.055), (.145, .206, -.051), .005), (.92, (.187, .258, -.062), (.17, .205, -.058), .0028), (1, (.19, .24, -.063), (.18, .214, -.061), .0015)]), (3, True, paddle((.03, .12, -.024), (.088, .085, -.046), .032, .029, .007)),
            (2, False, lobe((0, .248, .058), (0, .098, .045), (0, .108, .112), .0085, .8, 1.0)), (2, False, lobe((0, .068, .035), (0, -.012, .028), (0, -.008, .076), .0062, .9, .9)), (3, False, lobe((0, .032, -.02), (0, -.042, -.014), (0, -.034, -.062), .0062, 1., .9)),
            (4, False, ribbon([(-.03, .02), (-.1, .03), (-.25, .031), (-.4, .024), (-.5, .01)], [(-.03, -.012), (-.075, -.034), (-.15, -.033), (-.3, -.025), (-.43, -.014), (-.455, -.02), (-.5, -.004)], thick=.0075))]
    def colour(s):
        p = s.p; c = mix(flat(p, '#d8c193'), hexc('#b3935c'), sstep(-.2, 1, s.up + .5 * (fbm(s.sym, 9, 3, 3) - .5))); c = over(c, '#f0e9d8', sstep(-.2, -.6, s.up) * s.body); q = s.sym + (np.stack([fbm(s.sym, 50, i, 2) for i in (1, 2, 3)], 1) - .5) * .006
        d = spots(q, 58, 5, .26, .34) * (.75 + .25 * sstep(.4, .6, fbm(s.sym, 20, 6))) * sstep(-.45, -.15, s.up); fine_ = spots(q, 95, 15, .22, .32) * sstep(.37, .44, s.y); d = np.where(s.y > .42, fine_ * .8, d); c = over(c, '#3b2817', .86 * d * sstep(.495, .47, s.y)); t = mix(flat(p, '#c9ad79'), hexc('#a98a57'), fbm(p, 12, 4)); t = over(t, '#3b2817', .84 * spots(q, 56, 25, .26, .34)); low = (s.fin(1) + s.fin(3)) * s.under; t = t + (hexc('#eee6d4') - t) * (low * .92)[:, None]
        return c + (t - c) * ((1 - s.body) * (1 - s.fin(5)) * sstep(0, .18, s.v))[:, None]
    def barbels(body): return [cone(6, (sg * .013, .494, -.0095), (sg * .0175, .496, -.0235), .0026, .8, nu=8, nv=7) for sg in (1, -1)]
    def nose(s, c): return over(over(c, '#d9c49c', s.fin(6)), '#3a2a1b', .8 * s.body * sstep(.0065, .004, np.linalg.norm((s.sym - [.049, .4265, .0085]) / [1.5, .8, 1.2], axis=1)))
    ridges = [(f, .0036, .002, [(-.1, h * .3), (.1, h * .72), (.25, h), (.36, h), (.42, h * .8)]) for f, h in ((1., .046), (1., .022), (1., -.004))]
    return shark(name, loft, fins, (.4415, .0115, .0042, .0052), (.487, .466, .03, -.006), (.372, .0105, -.012, .018), colour, [((.046, .44, .014), (.009, .016, .008), .012, dict(mirror=True))], extra=barbels, after=nose, slit=.5, iris='#5c4a2c', voxel=.0016, back=-.028, crease=ridges, rough=.5)


@life('tasselled-wobbegong')
def _(name):
    # Eucrossorhinus dasypogon: flat and very wide, with a fringe of branched flaps all round its head and chin, wide round fins, two small back fins far behind, a thin tail, and a net of dark lines on pale skin.
    loft = ([(0, .06), (.008, .098), (.025, .125), (.05, .145), (.09, .16), (.14, .164), (.2, .158), (.27, .136), (.36, .1), (.46, .07), (.56, .05), (.68, .033), (.82, .017), (1, .004)],
            [(0, .012), (.008, .02), (.025, .0285), (.05, .036), (.09, .044), (.14, .05), (.2, .054), (.27, .053), (.36, .048), (.46, .041), (.56, .034), (.68, .025), (.82, .014), (1, .003)],
            [(0, .007), (.008, .011), (.025, .015), (.05, .018), (.09, .021), (.14, .023), (.2, .024), (.27, .024), (.36, .023), (.46, .021), (.56, .019), (.68, .0155), (.82, .01), (1, .003)], [(0, -.01), (.1, -.012), (.5, -.01), (1, 0)])
    fins = [(1, True, [(0, (.11, .315, -.016), (.095, .185, -.014), .013), (.35, (.17, .31, -.022), (.145, .135, -.02), .0095), (.7, (.225, .265, -.027), (.19, .115, -.024), .006), (.92, (.246, .22, -.029), (.215, .13, -.026), .0035), (1, (.245, .2, -.029), (.228, .15, -.027), .002)]), (3, True, [(0, (.055, .06, -.016), (.045, -.05, -.014), .01), (.4, (.105, .05, -.021), (.085, -.085, -.019), .007), (.8, (.145, .015, -.025), (.12, -.08, -.023), .004), (1, (.15, -.015, -.026), (.137, -.055, -.024), .002)]),
            (2, False, lobe((0, -.07, .022), (0, -.15, .016), (0, -.165, .083), .0085, 1.05, .85)), (2, False, lobe((0, -.19, .013), (0, -.26, .01), (0, -.278, .066), .0075, 1.05, .85)), (3, False, ribbon([(-.265, -.008), (-.36, -.004)], [(-.265, -.01), (-.3, -.034), (-.34, -.034), (-.36, -.01)])), (4, False, ribbon([(-.33, .01), (-.4, .022), (-.47, .022), (-.5, .01)], [(-.33, -.012), (-.37, -.034), (-.44, -.028), (-.47, -.02), (-.5, -.006)]))]
    def skin_(s, q=None):
        p = s.p; q = s.sym + (np.stack([fbm(s.sym, 30, i, 3) for i in (1, 2, 3)], 1) - .5) * .014; from_ = sstep(.35, .65, fbm(s.sym, 7, 3, 3)); c = mix(flat(p, '#c4b498'), hexc('#a08c6f'), from_); edge, own = scales(q, .026, 5, .9); net = 1 - sstep(.05, .16, edge); pale = sstep(.3, .9, edge) * (.35 + .65 * own); blotch = sstep(.52, .6, fbm(q, 11, 21, 3)); c = over(c, '#6a563f', .55 * blotch); c = over(c, '#ded2ba', .55 * pale); c = over(c, '#3a2c1f', .72 * net * sstep(.3, .5, fbm(p, 16, 9))); c = over(c, '#2c2018', .8 * spots(q, 30, 41, .13, .18)); return over(c, '#f1ead9', .7 * spots(q, 85, 51, .12, .2) * sstep(.45, .6, fbm(p, 15, 19)))
    def colour(s):
        c = skin_(s); t = over(c, '#4a3a2b', .35 * sstep(.45, .8, .5 + .5 * np.cos(s.v * 9)) ); c = c + (t - c) * ((1 - s.body) * (1 - s.fin(5)) * sstep(.1, .3, s.v))[:, None]; return over(c, '#e9e1cf', .9 * s.under * np.maximum(s.body * sstep(-.35, -.75, s.up), s.fin(1) + s.fin(3)))
    g = np.random.default_rng(4)
    def fringe(body):
        out = []; edge = [(.0, .5), (.03, .5), (.058, .4985), (.084, .494), (.104, .487), (.12, .478), (.132, .467), (.141, .454), (.148, .44), (.1535, .425), (.157, .409), (.16, .392), (.161, .375), (.161, .357), (.16, .339)]
        for j, (x, y) in enumerate(edge):
            for sg in ((1, -1) if x else (1,)):
                o = V(x / .16, .4 + 1.4 * sstep(.43, .5, np.array(y)), 0) if x else V(0, 1, 0); o = o / np.linalg.norm(o); side = V(-o[1], o[0], 0); l = (.034 if j % 2 else .026) * g.uniform(.85, 1.15) * (1 if y > .42 else .8); a = V(x, y, -.0155) - o * .007; b = a + o * l + V(0, 0, -.007 + g.uniform(-.004, .004)); m_ = [sg, 1, 1]
                out.append(cone(6, a * m_, b * m_, .0046, .5, bend=V(0, 0, -.004), side=(0, 0, 1), nu=6, nv=6, cap=False))
                for t, w in ((.35, .62), (.5, -.62), (.68, .5), (.76, -.45)): c_ = a + (b - a) * t; e = c_ + (o * .55 + side * w) * l * .55 + V(0, 0, g.uniform(-.004, .003)); out.append(cone(6, c_ * m_, e * m_, .0024, .6, bend=V(0, 0, -.003), side=(0, 0, 1), nu=5, nv=5, cap=False))
        return out
    return shark(name, loft, fins, (.412, .0235, .0042, .0062), (.497, .47, .085, -.012), (.302, .012, .0, .02), colour, [((.066, .412, .024), (.014, .02, .0095), .012, dict(mirror=True)), ((.035, .36, .03), (.03, .05, .012), .02, dict(mirror=True))], extra=fringe, after=lambda s, c: over(over(c, '#1b1512', .85 * s.body * sstep(.0095, .006, np.linalg.norm((s.sym - [.082, .39, .019]) / [1.2, .7, 1], axis=1))), '#cdbfa5', .6 * s.fin(6)), slit=.35, iris='#a08a5c', sunk=.9, power=2.3, box=.18, voxel=.002, back=-.325, high=.1, rough=.58)

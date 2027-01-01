"""Bony fish of the tropical reef, for issues #340 and #341. Each has its own outline, fins, face and markings on the shape that sculpted.py gives a reef fish."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from sculpt import V, along, cone, scales
import sculpted
from sculpted import over

PI = math.pi
S, UNIT = {}, {}


def life(name):
    def w(f): S[name] = lambda: f(name); UNIT[name] = 'y'; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


def smooth(path, n=26):
    t = np.linspace(0, 1, len(path)); q = np.linspace(0, 1, n); return [tuple(a) for a in np.stack([curve([(float(u), v[i]) for u, v in zip(t, path)], q) for i in range(len(path[0]))], -1)]


def reef_fish(*a, gill=None, **kw): return sculpted.reef_fish(*a, gill=gill and smooth(gill), **kw)


def warp(p, f, by, seed=1): return p + (np.stack([fbm(p, f, seed + i, 3) for i in range(3)], 1) - .5) * by


def maze(p, size, seed=3, thin=.5):
    """Winding lines that never cross, from 0 between them to 1 on them."""
    a = fbm(warp(p, size * .5, .35 / size, seed), size, seed, 2); return sstep(thin, thin + .25, .5 + .5 * np.cos(a * 2 * PI * 4.5))


def crest(loft, span, y0, y1, prof, lean=.5, thick=.0035, below=False, sink=.01, spines=0, notch=.25, soft=1.):
    """A fin along the back, or below=True along the belly. prof: how high it is at each place from its front (0) to its rear (1).
    lean: how far its edge slopes back. spines: how many stand in it, with the skin lower between them, over the front part soft."""
    W, U, D, C = loft; out = []
    for v in np.linspace(0, 1, max(14, spines * 4 + 1 if spines else 18)):
        y = y0 + (y1 - y0) * v; s = np.array([(span[0] - y) / (span[0] - span[1])]); base = float((curve(C, s) - curve(D, s) if below else curve(C, s) + curve(U, s))[0]); h = float(curve(prof, np.array([v]))[0]); sg = -1 if below else 1
        if spines and v < soft: h *= 1 - notch * abs(math.sin(v / soft * PI * spines))
        out.append((float(v), V(0, y + .002, base - sg * sink), V(0, y - lean * h, base + sg * h), thick * (.55 + .45 * (1 - v)) + .0008))
    return (out, dict(tip=.03, nu=30, nv=max(60, spines * 10), sharp=.5))


def fan(y, z, root, ye, half, thick=.006, tip=.45, waist=.0):
    """A tail that opens like a fan. tip: how round its rear edge is."""
    L = y - ye; return ([(0, V(0, y, z + root), V(0, y, z - root), thick), (.25, V(0, y - L * .25, z + root + (half - root) * .36 - waist), V(0, y - L * .25, z - root - (half - root) * .36 + waist), thick * .6), (.6, V(0, y - L * .6, z + root + (half - root) * .74 - waist), V(0, y - L * .6, z - root - (half - root) * .74 + waist), thick * .36), (.9, V(0, y - L * .9, z + half * .97), V(0, y - L * .9, z - half * .97), thick * .24), (1, V(0, ye, z + half), V(0, ye, z - half), thick * .18)], dict(tip=tip, nu=80, nv=50))


def fork(y, z, root, tip, width, thick=.0055, trail=.62):
    """One lobe of a forked tail. tip: its (y, z). width: how long its root is."""
    sg = 1 if tip[1] > z else -1; f, b, t = V(0, y, z + sg * root), V(0, y - width, z - sg * root * .4), V(0, *tip); out = []
    for v in np.linspace(0, 1, 9): a = f + (t - f) * V(1, v, v**.95) * V(0, 1, 1); c = b + (t - b) * V(0, v**1.05, v**trail); w = .1 * sstep(.5, 1, v); out.append((float(v), a, c + (f - b) * -w * .6, thick * (1 - v)**.8 + .0009))
    return (out, dict(tip=.06, nu=40, nv=46))


def paddle(at, d, length, w0, w1, thick=.0042, up=(0, 0, 1), tip=.35, peak=0.):
    """A paired fin from a point on the side. d: which way it points. w0 and w1: half its width at the root and further out. peak: how far its front edge runs past the rear one."""
    a, d = V(*at), V(*d); d /= np.linalg.norm(d); w = V(*up); w -= d * (w @ d); w /= np.linalg.norm(w); st = []
    for v, k in ((0, w0), (.3, w0 * .45 + w1 * .6), (.65, w1), (.9, w1 * .9), (1, w1 * .7)): c = a + d * length * v; st.append((v, c + w * k + d * peak * length * v, c - w * k - d * peak * length * v, thick * (1 - .8 * v) + .0007))
    return (st, dict(mirror=True, tip=tip, nu=36, nv=30))


def eyeline(s, eye, a, b, w):
    """A line on the head from one (y, z) to another."""
    a, b = np.array(a), np.array(b); q = np.stack([s.y, s.z], 1); t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); return sstep(w, w * .5, np.linalg.norm(q - a - t[:, None] * (b - a), axis=1)) * s.body


def put(c, f, k): return c + (f - c) * np.clip(k, 0, 1)[:, None]


# --- large fish -----------------------------------------------------------------------------------------
@life('humphead-wrasse')
def _(name):
    # Cheilinus undulatus, a large male: a hump over the forehead, thick lips, two black lines behind each eye, a maze of fine lines on a blue-green head, tall streaks on the scales and a round tail with a yellow edge.
    loft = ([(0, .018), (.02, .03), (.06, .045), (.13, .06), (.22, .073), (.34, .08), (.5, .072), (.68, .05), (.84, .029), (.94, .019), (1, .014)],
            [(0, .012), (.02, .03), (.06, .062), (.11, .105), (.16, .152), (.21, .183), (.27, .19), (.36, .18), (.5, .168), (.66, .134), (.8, .09), (.92, .064), (1, .058)],
            [(0, .016), (.02, .032), (.06, .057), (.12, .086), (.2, .115), (.3, .138), (.42, .148), (.55, .14), (.68, .115), (.82, .08), (.93, .06), (1, .056)], [(0, -.062), (.1, -.045), (.22, -.02), (.4, 0), (1, 0)]); span = (.49, -.31)
    fins = {1: [paddle((.066, .165, -.055), (.55, -.78, -.12), .135, .03, .05, .0048)], 2: [crest(loft, span, .2, -.27, [(0, .012), (.1, .03), (.5, .042), (.75, .07), (.92, .095), (1, .06)], .75, .005, spines=9, notch=.12, soft=.55)], 3: [crest(loft, span, -.02, -.265, [(0, .01), (.2, .035), (.6, .065), (.9, .095), (1, .05)], .8, .005, True)], 4: [fan(-.28, 0, .056, -.5, .108, .0085, .42)], 8: [paddle((.022, .15, -.15), (.2, -.72, -.62), .12, .016, .022, .004, (0, 1, 0), .2)]}
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#4a7f80'), hexc('#6f8f6c'), sstep(-.5, .7, s.up + .4 * (fbm(p, 6, 2) - .5))); c = over(c, '#2f6f7d', .5 * sstep(.5, .7, fbm(p, 8, 4))); scaly = s.body * (1 - s.head); streak = sstep(.5, .15, np.abs(((y + .004 * fbm(p, 30, 5)) / .03 + .5) % 1 - .5)) ; c = over(c, '#1c4a4d', scaly * (.55 * sstep(.6, .98, s.edge))); c = over(c, '#234f46', scaly * .6 * sstep(.45, .7, .5 + .5 * np.cos(y / .018 * 2 * PI + 2.5 * fbm(p, 20, 6)))); c = over(c, '#a9c48a', scaly * .35 * (1 - s.edge))
        face = s.head * s.body; h = mix(flat(p, '#4b8f98'), hexc('#5596a8'), fbm(p, 8, 3)); h = over(h, '#c08a4a', .75 * sstep(.05, .13, z) * sstep(.19, .25, y)); lines = maze(s.sym, 52, 3, .45); h = over(h, '#c79a5c', .6 * lines * sstep(-.13, -.02, z)); h = over(h, '#9fd6cf', .5 * (1 - lines) * sstep(.0, .1, z)); h = over(h, '#6fb4ba', .5 * sstep(.44, .47, y)); c = put(c, h, face)
        for a, b in (((.283, .06), (.2, .088)), ((.283, .05), (.203, .05))): c = over(c, '#0f2224', .9 * eyeline(s, None, a, b, .0045))
        f = mix(flat(p, '#3c7f7c'), hexc('#7aa864'), s.ray * .7); f = over(f, '#2a5f66', .55 * sstep(.2, .8, np.sin(s.k.u * 30 + s.k.v * 60) * .5 + .5)); c = put(c, f, s.fin(2) + s.fin(3)); c = over(c, '#d9c64a', .7 * (s.fin(2) + s.fin(3)) * sstep(.93, .98, s.k.u)); t = over(f, '#d8cf52', sstep(.93, .97, s.k.v)); t = over(t, '#16302f', .8 * sstep(.86, .9, s.k.v) * (1 - sstep(.93, .95, s.k.v))); c = put(c, t, s.fin(4) * sstep(.0, .12, s.k.v)); g = mix(flat(p, '#8f8a3c'), hexc('#c98f3a'), s.ray); c = put(c, g, s.fin(1)); c = put(c, f, s.fin(8)); s.iris = '#d9a03c'; return c
    return reef_fish(name, loft, span, fins, (.302, .055, .0155), [(.505, -.064), (.48, -.07), (.455, -.082), (.438, -.095)], colour, ((.072, .165, -.055), (0, .12, 1)), scale=.036, lumps=[((0, .482, -.047), (.024, .024, .014), .008, {}), ((0, .474, -.085), (.023, .022, .013), .008, {})], power=2., rays={1: 14, 2: 24, 3: 16, 4: 14, 8: 7}, gill=[(.2, .1), (.168, .04), (.16, -.03), (.175, -.09), (.215, -.13)], along=(2, 3), voxel=.0022, face=(.14, .1))


@life('potato-grouper')
def _(name):
    # Epinephelus tukula: huge and heavy, with a big mouth whose lower jaw sticks out, small eyes, pale grey-brown skin with large dark blotches that stay apart, dark streaks that spread from the eye, and a round tail.
    loft = ([(0, .02), (.02, .035), (.06, .053), (.13, .071), (.22, .084), (.34, .088), (.5, .076), (.68, .052), (.84, .032), (.94, .023), (1, .018)], [(0, .012), (.02, .024), (.06, .046), (.13, .083), (.22, .118), (.32, .138), (.44, .138), (.58, .117), (.72, .085), (.85, .06), (.94, .051), (1, .049)], [(0, .022), (.02, .036), (.06, .057), (.13, .085), (.22, .112), (.32, .13), (.44, .133), (.58, .113), (.72, .082), (.85, .057), (.94, .049), (1, .047)], [(0, -.03), (.1, -.018), (.25, -.004), (.4, 0), (1, 0)]); span = (.49, -.33)
    fins = {1: [paddle((.076, .16, -.05), (.55, -.76, -.14), .13, .032, .052, .005)], 2: [crest(loft, span, .175, -.285, [(0, .02), (.07, .048), (.3, .046), (.55, .042), (.72, .072), (.9, .07), (1, .03)], .55, .0055, spines=11, notch=.42, soft=.58)], 3: [crest(loft, span, -.1, -.27, [(0, .02), (.25, .055), (.6, .075), (.88, .065), (1, .025)], .6, .0055, True)], 4: [fan(-.3, 0, .048, -.5, .1, .0085, .5)], 8: [paddle((.03, .175, -.115), (.3, -.75, -.5), .11, .015, .027, .0045, (0, 1, 0), .3)]}
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#b8b09c'), hexc('#8f8775'), sstep(-.3, .8, s.up + .5 * (fbm(p, 7, 2) - .5))); c = over(c, '#d8d2c0', .55 * sstep(-.3, -.8, s.up)); c = over(c, '#6f685a', .4 * sstep(.5, .66, fbm(p, 26, 3))); q = warp(warp(s.sym, 16, .03), 50, .014, 9) * [.25, 1, 1]; e, own = scales(q, .058, 5, .8); blot = sstep(.3, .37, e + .2 * (fbm(p, 40, 9) - .5)) * (own > .1); c = over(c, '#2b2822', .88 * blot * s.body * (1 - s.head) * sstep(-.95, -.7, s.up))
        r = np.hypot(y - .335, z - .042); an = np.arctan2(z - .042, y - .335); rays_ = sstep(.62, .85, np.sin(an * 9 + 9 * (fbm(p, 9, 6) - .5)) * .5 + .5 + .5 * (fbm(p, 24, 26) - .5)) * sstep(.02, .03, r) * sstep(.15, .09, r); c = over(c, '#35312a', .62 * rays_ * s.body); c = over(c, '#4a453b', .6 * s.head * s.body * sstep(.55, .64, fbm(warp(p, 20, .02), 22, 14))); c = over(c, '#7f776a', .4 * s.body * sstep(.74, 1, s.edge) * (1 - s.head))
        f = mix(flat(p, '#8a8270'), hexc('#a89f8b'), s.ray); spot = sstep(.4, .32, cells(s.sym * [.2, 1, 1], 34, 8)); f = over(f, '#25221d', .9 * spot); f = over(f, '#1e1b17', .6 * sstep(.7, 1, s.k.v) * s.fin(1)); return put(c, f, sum(s.fin(i) for i in (1, 2, 3, 4, 8)) * sstep(0, .1, s.k.v + s.k.u * (s.fin(2) + s.fin(3))))
    return reef_fish(name, loft, span, fins, (.335, .042, .0125), [(.505, -.028), (.47, -.0395), (.43, -.055), (.392, -.07), (.378, -.077)], colour, ((.082, .16, -.05), (0, .12, 1)), scale=.014, lumps=[((0, .476, -.054), (.032, .034, .017), .01, {}), ((.05, .41, -.055), (.02, .05, .03), .014, dict(mirror=True))], power=2.1, rays={1: 16, 2: 27, 3: 11, 4: 15, 8: 7}, gill=[(.235, .075), (.195, .03), (.185, -.03), (.205, -.085), (.25, -.115)], along=(2, 3), voxel=.0022, face=(.16, .12))


@life('giant-trevally')
def _(name):
    # Caranx ignobilis: silver with small dark specks, a steep, blunt forehead, a deep front half, a long curved front fin, the front of its second back fin drawn out like a sickle, hard plates along the rear of its side, and a deeply forked tail.
    loft = ([(0, .012), (.02, .022), (.06, .036), (.13, .05), (.24, .06), (.38, .058), (.55, .044), (.72, .027), (.86, .0145), (.94, .0105), (1, .009)], [(0, .012), (.02, .038), (.06, .083), (.12, .12), (.2, .145), (.3, .155), (.42, .148), (.56, .117), (.72, .07), (.86, .03), (.94, .0165), (1, .016)], [(0, .018), (.02, .032), (.06, .055), (.12, .08), (.2, .105), (.3, .124), (.42, .129), (.56, .11), (.72, .066), (.86, .028), (.94, .0155), (1, .015)], [(0, -.052), (.1, -.03), (.25, -.006), (.4, 0), (1, .004)]); span = (.49, -.35)
    sick = lambda sg, y0, w, h, z0: ([(0, V(0, y0, sg * z0), V(0, y0 - w, sg * (z0 - .022)), .0045), (.3, V(0, y0 - .03, sg * (z0 + h * .33)), V(0, y0 - w * .62, sg * (z0 + h * .22)), .0034), (.7, V(0, y0 - .085, sg * (z0 + h * .75)), V(0, y0 - .03 - w * .6, sg * (z0 + h * .66)), .002), (1, V(0, y0 - .135, sg * (z0 + h)), V(0, y0 - .145, sg * (z0 + h * .98)), .001)], dict(tip=.04, nu=34, nv=34))
    fins = {1: [([(0, (.053, .19, -.035), (.053, .175, -.072), .0045), (.25, (.072, .125, -.033), (.07, .11, -.078), .0032), (.6, (.083, .03, -.062), (.08, .025, -.092), .002), (.9, (.083, -.06, -.1), (.081, -.062, -.108), .0012), (1, (.082, -.085, -.113), (.081, -.087, -.115), .0008)], dict(mirror=True, tip=.04, nu=30, nv=36))], 2: [crest(loft, span, .2, .09, [(0, .01), (.25, .035), (.6, .027), (1, .004)], .6, .003, spines=7, notch=.3), crest(loft, span, .03, -.31, [(0, .012), (.1, .02), (.5, .018), (.9, .016), (1, .006)], .8, .0035), sick(1, .07, .085, .1, .13)], 3: [crest(loft, span, -.03, -.31, [(0, .012), (.1, .018), (.5, .016), (.9, .015), (1, .006)], .8, .0035, True), sick(-1, .01, .085, .095, .108)], 4: [fork(-.33, .004, .0155, (-.5, .15), .05), fork(-.33, .004, .0155, (-.5, -.145), .05)], 8: [paddle((.02, .17, -.12), (.25, -.75, -.55), .085, .012, .015, .0032, (0, 1, 0), .15)]}
    def line(y): return np.interp(y, [-.35, -.05, .02, .1, .2, .3], [.004, .004, .012, .034, .05, .056])
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#d3d9da'), hexc('#77838a'), sstep(-.1, .9, s.up + .25 * (fbm(p, 7, 2) - .5))); c = over(c, '#4f5d66', .6 * sstep(.6, 1, s.up)); c = over(c, '#f3f4f2', .5 * sstep(-.3, -.8, s.up)); c = over(c, '#b9c6ca', .4 * s.body * sstep(.5, .7, fbm(p * [1, .5, 3], 12, 4))); c = over(c, '#2b3135', .75 * s.body * sstep(.17, .12, cells(s.sym * [.4, 1, 1], 44, 6)) * sstep(-.7, -.2, s.up) * sstep(.5, .6, fbm(p, 9, 16))); bar = sstep(.55, .9, .5 + .5 * np.sin(y * 130 + 2 * fbm(p, 9, 7))) * sstep(.2, .7, s.up); c = over(c, '#eef2f2', .35 * bar * s.body * (1 - s.head))
        d = np.abs(z - line(y)); c = over(c, '#5f6a70', .5 * s.body * sstep(.0022, .0008, d) * sstep(.26, .22, y)); rear = sstep(-.0, -.06, y); saw = s.body * rear * sstep(.0085, .006, d + .002 * np.abs(((y / .0095) % 1) - .5)); c = over(c, '#8a9499', .8 * saw); c = over(c, '#3b4449', .75 * saw * sstep(.28, .45, np.abs(((y - .5 * np.abs(z - line(y))) / .0095) % 1 - .5))); c = over(c, '#1c2124', .7 * s.body * sstep(.011, .007, np.hypot(y - .195, z - .0)))
        f = mix(flat(p, '#4a555c'), hexc('#7d888d'), s.ray * .6); f = over(f, '#1f262b', .6 * sstep(.5, 1, s.k.v) * s.fin(4)); c = put(c, f, s.fin(2) + s.fin(4) * sstep(0, .12, s.k.v)); g = mix(flat(p, '#c3c9c6'), hexc('#8f999c'), s.ray); c = put(c, g, .9 * (s.fin(1) + s.fin(3) + s.fin(8))); s.iris = '#cdb878'; return c
    return reef_fish(name, loft, span, fins, (.372, .024, .0175), [(.505, -.054), (.48, -.063), (.45, -.0725), (.418, -.083), (.405, -.086)], colour, ((.058, .185, -.05), (0, .12, 1)), scale=.009, lumps=[((0, .472, -.074), (.017, .026, .012), .012, {}), ((.012, -.335, .004), (.005, .03, .004), .004, dict(mirror=True))], power=2., rays={1: 14, 2: 24, 3: 18, 4: 14, 8: 6}, gill=[(.28, .075), (.245, .03), (.235, -.03), (.25, -.08), (.29, -.11)], along=(2, 3), voxel=.0019, face=(.14, .1), gloss=.27, motion=(.22, .5))


@life('coral-trout')
def _(name):
    # Plectropomus leopardus: a long red fish with hundreds of tiny blue spots, a big mouth with sharp teeth at the front, a blue ring round the eye, and a tail whose rear edge curves in a little.
    loft = ([(0, .012), (.02, .024), (.06, .038), (.13, .052), (.22, .062), (.34, .064), (.5, .056), (.68, .038), (.84, .023), (.94, .0165), (1, .013)], [(0, .01), (.02, .02), (.06, .039), (.13, .068), (.22, .092), (.32, .106), (.44, .108), (.58, .093), (.72, .067), (.85, .046), (.94, .039), (1, .038)], [(0, .016), (.02, .028), (.06, .046), (.13, .07), (.22, .091), (.32, .104), (.44, .106), (.58, .09), (.72, .065), (.85, .044), (.94, .037), (1, .036)], [(0, -.022), (.1, -.013), (.25, -.003), (.4, 0), (1, 0)]); span = (.49, -.34)
    fins = {1: [paddle((.057, .19, -.035), (.5, -.8, -.12), .115, .024, .038, .0042)], 2: [crest(loft, span, .165, -.235, [(0, .012), (.12, .034), (.4, .032), (.56, .034), (.72, .062), (.88, .06), (1, .02)], .6, .0042, spines=8, notch=.34, soft=.5)], 3: [crest(loft, span, -.09, -.235, [(0, .015), (.25, .045), (.55, .064), (.85, .045), (1, .015)], .7, .0042, True)], 4: [fork(-.32, 0, .036, (-.5, .098), .1, .0055, .95), fork(-.32, 0, .036, (-.5, -.098), .1, .0055, .95), fan(-.32, 0, .034, -.47, .07, .0055, .1)], 8: [paddle((.022, .18, -.088), (.22, -.76, -.5), .105, .012, .02, .0036, (0, 1, 0), .2)]}
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#d8583a'), hexc('#b8351f'), sstep(-.4, .9, s.up + .4 * (fbm(p, 7, 2) - .5))); c = over(c, '#eea98a', .6 * sstep(-.35, -.9, s.up)); c = over(c, '#8f2416', .35 * sstep(.52, .7, fbm(p, 6, 4))); q = s.sym * [.35, 1, 1]; d = cells(q, 74, 5); dot = sstep(.27, .17, d) * sstep(-.9, -.6, s.up); c = over(c, '#5c1710', .4 * sstep(.36, .25, d) * (1 - dot) * s.body); c = over(c, '#3f93e6', dot * s.body); c = over(c, '#8f2618', .2 * s.body * (1 - s.head) * sstep(.75, 1, s.edge))
        r = np.hypot(y - .362, z - .033); c = over(c, '#3b8fe2', .9 * s.body * sstep(.0155, .0168, r) * sstep(.0205, .0185, r)); f = mix(flat(p, '#c9442a'), hexc('#e27b55'), s.ray); f = over(f, '#3f93e6', .9 * sstep(.27, .18, cells(q, 66, 15)) * (s.fin(2) + s.fin(4) + s.fin(3))); f = over(f, '#7a1f14', .5 * s.fin(4) * sstep(.7, 1, s.k.v)); c = put(c, f, sum(s.fin(i) for i in (1, 2, 3, 4, 8)) * sstep(0, .08, s.k.v + s.k.u * (s.fin(2) + s.fin(3)))); s.iris = '#d4552f'; return over(c, '#f4efe2', s.k.of(6))
    def teeth(body): return [cone(6, (sg * x, y, z), (sg * x * .95, y + .002, z + d), .0022, .8, nu=7, nv=5) for sg in (1, -1) for x, y, z, d in ((.0085, .479, -.0235, -.0115), (.0125, .471, -.027, -.008), (.0095, .481, -.0365, .0105), (.02, .455, -.045, .007))]
    return reef_fish(name, loft, span, fins, (.362, .033, .0135), [(.505, -.0255), (.475, -.0325), (.44, -.0445), (.405, -.056), (.392, -.0605)], colour, ((.062, .19, -.035), (0, .12, 1)), scale=.009, lumps=[((0, .476, -.044), (.021, .032, .012), .008, {}), ((.034, .41, -.046), (.014, .04, .022), .012, dict(mirror=True))], power=2., rays={1: 14, 2: 20, 3: 9, 4: 12, 8: 6}, gill=[(.26, .062), (.225, .025), (.215, -.02), (.23, -.065), (.27, -.09)], along=(2, 3), voxel=.0018, face=(.14, .1), extra=teeth)

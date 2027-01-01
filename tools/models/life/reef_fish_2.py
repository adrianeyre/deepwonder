"""Deep, flat fish of the tropical reef, for issue #341: triggerfish, angelfish, butterflyfish, the Moorish idol and the blue tang."""
import numpy as np
import lib
from lib import cells, fbm, hexc, mix, sstep
from sculpt import V, cone
from sculpted import over
from life.reef_fish import PI, crest, eyeline, fan, flat, fork, maze, paddle, put, reef_fish, smooth, warp

S, UNIT = {}, {}
T = (0, .02, .06, .13, .22, .34, .48, .62, .76, .88, 1)


def life(name):
    def w(f): S[name] = lambda: f(name); UNIT[name] = 'y'; return f
    return w


def prof(*v): return list(zip(T, v))


def dots(y, z, size, jit=.22, seed=3):
    """Round spots in even rows, each moved a little: how far each place is from the middle of its spot."""
    v = z / (size * .866); r0 = np.floor(v); best = np.full(len(y), 9.)
    for dr in (-1, 0, 1, 2):
        r = r0 + dr; u = y / size - .5 * np.mod(r, 2); c0 = np.floor(u)
        for dc in (-1, 0, 1, 2): c = c0 + dc; a = [lib._hash(c.astype(np.int64) + 500, r.astype(np.int64) + 500, np.zeros(len(y), np.int64), seed + i) - .5 for i in (0, 1)]; best = np.minimum(best, np.hypot(u - c - a[0] * jit * 2, (v - r) * .866 - a[1] * jit * 2))
    return best


def line(d, w): return sstep(w, w * .55, np.abs(d))


# --- triggerfish ----------------------------------------------------------------------------------------
def trigger(name, colour, deep=1., snout=0., tail=.5, scale=.024, eye=(.235, .098, .0145), high=.1, half=.1, first=.07):
    """A triggerfish has a long face with a small mouth at its end, eyes high and far back, a first back fin with a strong spine that locks upright, and no belly fins, only a spine on a loose flap. Its second back fin and its rear belly fin push it along."""
    k = lambda *a: prof(*[q * deep for q in a])
    loft = (prof(.014, .024, .034, .046, .058, .066, .064, .05, .032, .02, .0135), k(.012, .022, .042, .08, .125, .158, .165, .142, .096, .055, .034), k(.016, .028, .05, .084, .122, .156, .176, .152, .097, .052, .033), [(0, -.014 - snout), (.12, -.012 - snout * .6), (.3, 0), (1, 0)]); span = (.492, -.335); z = .158 * deep
    fins = {1: [paddle((.062, .175, -.012), (.6, -.78, .1), .075, .022, .034, .0036, tip=.45)], 2: [crest(loft, span, .135, .0, [(0, .012), (.12, first), (.3, first * .8), (.65, first * .3), (1, .004)], .55, .0055, spines=3, notch=.14), crest(loft, span, -.03, -.27, [(0, .012), (.14, high * .95), (.3, high), (.6, high * .7), (.9, high * .42), (1, .012)], .5, .0042)], 3: [crest(loft, span, -.05, -.27, [(0, .012), (.14, high * .85), (.3, high * .9), (.6, high * .68), (.9, high * .4), (1, .012)], .5, .0042, True), crest(loft, span, .05, -.045, [(0, .006), (.3, .016), (.7, .02), (1, .004)], .5, .006, True)], 4: [fan(-.31, 0, .034 * deep, -.5, half, .007, tail)]}
    sp = .5 - .825 * .43
    def extra(body): return [cone(6, (0, .128, z + .001), (0, .118 - first * .5, z + first * 1.02), .0062, .7, nu=9, nv=8)]
    return reef_fish(name, loft, span, fins, eye, [(.507, -.014 - snout), (.49, -.017 - snout), (.478, -.022 - snout)], colour, ((.066, .175, -.012), (0, .12, 1)), scale=scale, tall=1., lumps=[((0, .488, -.006 - snout), (.016, .014, .0085), .006, {}), ((0, .485, -.026 - snout), (.016, .014, .0085), .006, {})], power=1.9, rays={1: 13, 2: 24, 3: 22, 4: 12}, gill=[(.205, .05), (.19, .02), (.195, -.005)], along=(2, 3), voxel=.0018, face=(.06, .03), extra=extra, motion=(.6, 1.4))


@life('titan-triggerfish')
def _(name):
    # Balistoides viridescens: the largest triggerfish, with cross-hatched golden scales that each have a dark middle, a dark patch through the eye, a dark moustache above its lip, yellow cheeks, and fins and tail with broad black edges.
    def colour(s):
        y, z, p = s.y, s.z, s.p; hd = s.body * sstep(.17, .2, y - .25 * z); c = mix(flat(p, '#c79a35'), hexc('#8f8a3c'), sstep(-.2, .9, s.up + .5 * (fbm(p, 6, 2) - .5))); c = over(c, '#1e2c40', .9 * s.body * (1 - hd) * sstep(.82, .5, s.edge)); c = over(c, '#e6cf86', .5 * s.body * sstep(-.24, -.3, y)); c = over(c, '#d9dbc4', .6 * s.body * sstep(-.235, -.26, y) * sstep(-.315, -.3, y))
        h = mix(flat(p, '#c9923a'), hexc('#6f7a8a'), sstep(-.055, -.1, z + .15 * (y - .3))); h = over(h, '#56627a', .8 * sstep(.33, .38, y + .3 * z)); h = over(h, '#b9bcc9', .75 * sstep(-.012, -.035, z + .1 * (y - .4)) * sstep(.33, .42, y)); h = over(h, '#1d2436', .85 * eyeline(s, None, (.475, .012), (.36, -.022), .009)); h = over(h, '#232c40', .55 * sstep(.05, .1, z) * sstep(.27, .3, y)); c = put(c, h, hd); c = over(c, '#151b2a', .92 * s.body * np.maximum(eyeline(s, None, (.235, .11), (.195, .0), .034), eyeline(s, None, (.25, .11), (.235, .18), .026)))
        edge = lambda e, a: sstep(a, a + .07, e); v, u = s.k.v, s.k.u; f = mix(flat(p, '#d9a53c'), hexc('#f0cf7a'), s.ray); f = over(f, '#3c2c1a', .5 * (1 - s.ray) * sstep(.4, .1, u)); f = over(f, '#10131c', .95 * edge(u, .8)); f = over(f, '#e07b2a', .5 * sstep(.6, .78, u) * (1 - edge(u, .8))); c = put(c, f, s.fin(2) * sstep(0, .1, u) * (y < -.02)); c = put(c, f, s.fin(3) * sstep(0, .1, u)); g = mix(flat(p, '#232a38'), hexc('#54556a'), s.ray); c = put(c, g, s.fin(2) * (y > -.02)); c = put(c, g, s.k.of(6))
        t = mix(flat(p, '#e0a63a'), hexc('#f6dc94'), s.ray); t = over(t, '#15161f', .92 * np.maximum(sstep(.3, .38, v) * sstep(.55, .46, v), sstep(.84, .88, v))); t = over(t, '#15161f', .9 * np.maximum(sstep(.08, .04, u), sstep(.92, .96, u))); c = put(c, t, s.fin(4) * sstep(0, .1, v)); q = mix(flat(p, '#e0a035'), hexc('#f2c766'), s.ray); q = over(q, '#15161f', .9 * sstep(.86, .93, v)); c = put(c, q, s.fin(1)); s.iris = '#c9a24a'; return c
    return trigger(name, colour, .97, .006, .28, .03)


@life('clown-triggerfish')
def _(name):
    # Balistoides conspicillum: black with large white spots over its lower half, a yellow net over its back, bright orange lips with a pale ring, a pale bar before the eyes, and a white tail with black edges.
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#0e0f16'), hexc('#1c1a22'), fbm(p, 9, 2)); q = warp(s.sym, 14, .012); d = dots(q[:, 1] + .012, q[:, 2] + .5 * .0, .082, .1, 7); low = sstep(.005, -.02, z + .03 * np.sin(y * 9) - .03 * sstep(.2, .35, y)); spot = sstep(.395, .36, d + .05 * sstep(.2, .35, y)) * low * sstep(.43, .4, y + .6 * (z + .05)) * sstep(-.285, -.265, y); c = over(c, '#f3f4f2', spot * s.body)
        net = sstep(.1, .24, cells(warp(s.sym, 30, .012) * [.3, 1, 1], 62, 4)) ; r = np.hypot((y - .05) / .135, (z - .17) / .1); saddle = sstep(1.02, .9, r + .12 * (fbm(p, 20, 6) - .5)) * s.body; e = 1 - sstep(.34, .44, cells(warp(s.sym, 30, .01) * [.3, 1, 1], 58, 4)); c = over(c, '#d3b62c', .95 * saddle * (1 - e)); c = over(c, '#16150f', saddle * e * .9)
        c = over(c, '#f1e7b8', .95 * eyeline(s, None, (.318, .088), (.3, .03), .0105)); ry = np.hypot(y - .5, (z + .012) * .95); c = over(c, '#f4f0e0', s.body * sstep(.088, .084, ry)); c = over(c, '#15120f', s.body * sstep(.079, .076, ry)); c = over(c, '#f08a1c', s.body * sstep(.07, .066, ry)); c = over(c, '#f6c545', .6 * s.body * sstep(.035, .02, ry))
        ped = s.body * sstep(-.232, -.25, y); c = over(c, '#e9b92c', ped); c = over(c, '#15130f', .9 * ped * sstep(.34, .28, cells(s.sym * [.3, 1, 1], 75, 9))); u, v = s.k.u, s.k.v
        f = mix(flat(p, '#c3d3e2'), hexc('#f4f7fa'), s.ray); f = over(f, '#e9a92a', .95 * sstep(.3, .2, u)); f = over(f, '#14141c', .8 * sstep(.09, .04, u)); f = over(f, '#5b93c9', .5 * sstep(.8, 1, u)); rear = (y < -.02) * 1.; c = put(c, f, s.fin(2) * rear + s.fin(3)); c = put(c, flat(p, '#14141a'), np.maximum(s.fin(2) * (1 - rear), s.k.of(6)))
        t = mix(flat(p, '#dfe6ea'), hexc('#ffffff'), s.ray); t = over(t, '#101018', np.maximum(sstep(.8, .85, v), .95 * sstep(.3, .22, v) * sstep(.08, .12, v))); t = over(t, '#101018', np.maximum(sstep(.09, .05, u), sstep(.91, .95, u))); t = over(t, '#e9b92c', sstep(.12, .07, v)); c = put(c, t, s.fin(4) * sstep(0, .06, v)); g = mix(flat(p, '#e8ba3c'), hexc('#f6e3a0'), s.ray); g = over(g, '#ffffff', .7 * sstep(.6, .8, v)); c = put(c, g, s.fin(1)); s.iris = '#3a2c18'; return c
    return trigger(name, colour, 1., 0, .5, .018, high=.075, first=.055)


@life('picasso-triggerfish')
def _(name):
    # Rhinecanthus aculeatus: sandy above and white below, blue and black lines from the crown through the eye to the front fin, blue lips with a yellow stripe back from the mouth, a dark middle with four white slanting bars behind it, and rows of small black spines before the tail.
    def colour(s):
        y, z, p = s.y, s.z, s.p; b = s.body; c = mix(flat(p, '#cdbfa0'), hexc('#b09a78'), sstep(0, .9, s.up)); c = over(c, '#f6f4ec', sstep(-.02, -.06, z + .1 * y)); dark = sstep(1.05, .7, np.hypot((y + .0) / .17, (z - .02 - .15 * y) / .1)); dark = np.maximum(dark, sstep(1.1, .75, np.hypot((y - .09) / .05, (z - .06) / .1))); c = over(c, '#15151b', .94 * dark * b); gold = sstep(1, .3, np.hypot((y - .015) / .05, (z - .135) / .06)); c = over(c, '#a5602a', .9 * gold * b)
        t = z + .62 * (y + .09) ; a = z * .62 - (y + .09); bars = sstep(.26, .18, np.abs(((a + .005) / .042) % 1 - .5)) * sstep(-.105, -.095, a) * sstep(.088, .078, a); reach = sstep(.02, .0, t) * sstep(-.13, -.08, t); c = over(c, '#17171d', .95 * b * sstep(-.12, -.09, a) * sstep(.1, .085, a) * sstep(.03, .01, t) * sstep(-.1, -.06, t)); c = over(c, '#fbfbf8', b * bars * reach)
        ex = .235 + .18 * (.098 - z); w = y - ex; on = b * sstep(-.018, -.008, z) * sstep(.16, .15, z); c = over(c, '#17222e', .92 * on * sstep(.024, .02, np.abs(w + .004))); blue = sstep(.0038, .0022, np.minimum(np.minimum(np.abs(w - .021), np.abs(w + .03)), np.where(z > .115, np.minimum(np.abs(w - .007), np.abs(w + .012)), np.where(z < .08, np.abs(w + .006), 9)))); c = over(c, '#3f9ddd', on * blue)
        ly = np.interp(y, [.2, .3, .42, .5], [-.088, -.07, -.03, -.016]); c = over(c, '#e9a521', .95 * b * sstep(.011, .007, np.abs(z - ly)) * sstep(.2, .225, y)); c = over(c, '#4aa0d8', .9 * b * sstep(.004, .0025, np.abs(z - ly - .0145)) * sstep(.36, .4, y)); c = over(c, '#e9b23a', .9 * b * sstep(.482, .488, y))
        rw = b * sstep(-.185, -.2, y) * sstep(-.31, -.3, y); c = over(c, '#eceae2', .9 * b * sstep(.032, .024, np.abs(z)) * sstep(-.175, -.19, y)); row = np.min([np.abs(z - q) for q in (-.014, 0, .014)], axis=0); c = over(c, '#121217', rw * sstep(.0062, .0042, row)); c = over(c, '#3f3d3c', .2 * b * sstep(.86, 1, s.edge))
        f = mix(flat(p, '#d9d5c8'), hexc('#f6f5f0'), s.ray); f = over(f, '#b9c4c9', .4 * (1 - s.ray)); c = put(c, f, s.fin(1) + s.fin(3) + s.fin(4) * sstep(0, .1, s.k.v) + s.fin(2)); c = over(c, '#15151b', .85 * (s.fin(2) * (y > -.02) + s.k.of(6)) * sstep(.02, .3, s.k.u + s.k.of(6))); s.iris = '#d98a2a'; return c
    return trigger(name, colour, .88, .008, .5, .02, high=.07, half=.09, first=.055)


# --- Moorish idol ---------------------------------------------------------------------------------------
@life('moorish-idol')
def _(name):
    # Zanclus cornutus: a flat disc with a long snout, tall fins that end in a long white streamer, two broad black bars on white and yellow, an orange saddle on the snout, and a black tail with a white edge.
    loft = (prof(.007, .011, .016, .026, .038, .046, .045, .036, .024, .014, .0085), prof(.007, .012, .019, .046, .125, .198, .222, .2, .135, .068, .034), prof(.008, .014, .026, .052, .112, .18, .22, .205, .138, .066, .034), [(0, -.04), (.12, -.022), (.3, 0), (1, 0)]); span = (.5, -.3)
    top = smooth([(.16, .165, -.01, .2), (.115, .3, -.07, .24), (.02, .44, -.1, .33), (-.1, .53, -.145, .49), (-.24, .57, -.255, .55), (-.4, .585, -.405, .574), (-.56, .575, -.562, .568)], 22)
    streamer = ([(i / 21, V(0, a[0], a[1]), V(0, a[2], a[3]), .0052 * (1 - i / 21) + .0024) for i, a in enumerate(top)], dict(tip=.05, nu=26, nv=120))
    low = smooth([(.02, -.19, -.13, -.17), (-.03, -.27, -.15, -.22), (-.09, -.34, -.165, -.29), (-.155, -.395, -.175, -.37), (-.2, -.42, -.203, -.415)], 14); keel = ([(i / 13, V(0, a[0], a[1]), V(0, a[2], a[3]), .005 * (1 - i / 13) + .0012) for i, a in enumerate(low)], dict(tip=.05, nu=30, nv=44))
    fins = {1: [paddle((.043, .13, -.05), (.5, -.82, -.1), .095, .018, .027, .0034, tip=.3)], 2: [streamer, crest(loft, span, -.0, -.26, [(0, .02), (.3, .05), (.7, .05), (1, .01)], .6, .0036)], 3: [keel, crest(loft, span, -.08, -.26, [(0, .02), (.3, .05), (.7, .045), (1, .01)], .6, .0036, True)], 4: [fork(-.28, 0, .032, (-.455, .118), .11, .0055, .9), fork(-.28, 0, .032, (-.455, -.118), .11, .0055, .9), fan(-.28, 0, .03, -.415, .075, .005, .05)], 8: [paddle((.016, .1, -.195), (.1, -.62, -.78), .14, .013, .015, .0036, (0, 1, 0), .12, .05)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; curve_ = y + .55 * np.maximum(z - .1, 0) * 1.1 + .1 * np.maximum(-z - .1, 0); u, v = s.k.u, s.k.v; c = mix(flat(p, '#f4f2e6'), hexc('#dcd9c8'), fbm(p, 7, 3)); c = over(c, '#f0d22e', .95 * sstep(.045, -.01, curve_ + .02 * fbm(p, 8, 4))); q = curve_; c = over(c, '#101014', sstep(.118, .124, q) * sstep(.325, .31, y - .35 * np.maximum(z - .05, 0))); c = over(c, '#101014', sstep(-.122, -.128, q) * sstep(-.262, -.254, q)); c = over(c, '#bfe0ee', .8 * line(q + .265, .0045)); c = over(c, '#f4e27a', .9 * sstep(-.268, -.274, q)); c = over(c, '#7fb6d8', .6 * b * line(q - .165, .003) * sstep(.1, .0, np.abs(z + .02)))
        snout = b * sstep(.315, .33, y); c = over(c, '#f3f1ea', snout); c = over(c, '#101014', b * sstep(.026, .022, np.hypot((y - .405) * .7, z - .006))); c = over(c, '#ee8a22', b * sstep(.0175, .015, np.hypot((y - .405) * .66, z - .006))); c = over(c, '#111115', b * sstep(.36, .4, y) * sstep(-.033, -.039, z)); c = over(c, '#101014', b * sstep(.478, .486, y))
        c = over(c, '#f5f4ee', s.fin(2) * np.maximum(sstep(.36, .46, z), sstep(.24, .14, u) * sstep(.2, .25, z) * (q < .124))); c = over(c, '#101014', s.fin(3) * sstep(-.03, -.06, z + .0) * sstep(-.1, -.13, y) * (u > .6)); c = over(c, '#dfe9ee', .9 * s.fin(3) * sstep(.94, .98, u))
        t = flat(p, '#101014'); t = over(t, '#e9f2f6', sstep(-.404, -.411, y + .22 * np.abs(z))); t = over(t, '#c9c060', .8 * sstep(.06, .0, v)); c = put(c, t, s.fin(4) * sstep(-.283, -.29, y)); c = put(c, mix(flat(p, '#4b4a48'), hexc('#d8d6cc'), s.ray), s.fin(1)); c = put(c, flat(p, '#121217'), s.fin(8)); s.iris = '#4a2c18'; return over(c, '#8a8780', .18 * b * sstep(.8, 1, s.edge))
    return reef_fish(name, loft, span, fins, (.288, .046, .0145), [(.507, -.0405), (.492, -.0425), (.478, -.045)], colour, ((.046, .13, -.05), (0, .12, 1)), scale=.008, lumps=[], power=1.7, rays={1: 14, 2: 40, 3: 30, 4: 12, 8: 5}, gill=[(.232, .035), (.212, .0), (.212, -.05), (.235, -.09)], along=(2, 3), voxel=.0018, motion=(.5, 1.))


# --- angelfish ------------------------------------------------------------------------------------------
def spine(at, l):
    """Angelfish have a strong spine on each cheek, which points backwards."""
    return lambda body: [cone(6, (sg * at[0], at[1], at[2]), (sg * (at[0] + .01), at[1] - l, at[2] - .008), .0042, .7, nu=8, nv=7) for sg in (1, -1)]


@life('emperor-angelfish')
def _(name):
    # Pomacanthus imperator, an adult: thin yellow lines along a violet-blue body, a dark mask with bright blue edges across the eyes, a pale blue-white mouth, a large black patch behind the gills and a plain yellow-orange tail.
    loft = (prof(.012, .022, .032, .044, .055, .062, .06, .049, .034, .021, .0125), prof(.012, .028, .062, .112, .156, .187, .196, .183, .15, .1, .05), prof(.014, .028, .056, .1, .146, .184, .2, .19, .156, .1, .05), [(0, -.022), (.12, -.012), (.3, 0), (1, 0)]); span = (.49, -.315)
    fins = {1: [paddle((.06, .175, -.045), (.55, -.8, -.08), .115, .026, .038, .0038, tip=.35)], 2: [crest(loft, span, .2, -.3, [(0, .01), (.12, .026), (.5, .032), (.75, .06), (.9, .075), (1, .03)], .7, .0046, spines=13, notch=.1, soft=.55)], 3: [crest(loft, span, -.05, -.3, [(0, .012), (.2, .034), (.55, .06), (.85, .078), (1, .03)], .7, .0046, True)], 4: [fan(-.29, 0, .046, -.5, .088, .0075, .35)], 8: [paddle((.018, .17, -.17), (.16, -.72, -.66), .14, .014, .016, .0038, (0, 1, 0), .1, .05)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; u, v = s.k.u, s.k.v; base = mix(flat(p, '#2b2f86'), hexc('#4a3f9a'), fbm(p, 7, 2)); base = over(base, '#1d2060', .5 * sstep(-.3, -.9, s.up)); w = (z + .24 * (y + .1) * (1 - .0 * z) + .006 * (fbm(p, 7, 5) - .5)) / (.0235); a = np.abs(w % 1 - .5); k = sstep(.5, .7, a * 2 + .16); c = over(base, '#efc62f', .97 * k); c = over(c, '#3b6fd8', .25 * (1 - k))
        fade = sstep(.19, .1, y + .35 * np.maximum(-z, 0) - .25 * np.maximum(z, 0)); c = put(over(flat(p, '#d9a72c'), '#8a7a3a', .4 * fbm(p, 20, 3)), c, np.maximum(fade, sstep(.06, -.02, z)))
        patch = b * sstep(1.05, .88, np.hypot((y - .13 + .25 * (z + .03)) / .062, (z + .035) / .13) + .1 * (fbm(p, 14, 8) - .5)); belly = b * sstep(-.1, -.15, z) * sstep(-.1, .1, y); c = over(c, '#171236', .8 * belly); c = over(c, '#0c0b18', patch); c = over(c, '#3a63e6', .8 * b * line(np.hypot((y - .13 + .25 * (z + .03)) / .062, (z + .035) / .13) - 1.08, .07) * sstep(.1, .13, y))
        q = y - .03 * np.sin(z * 14) + .42 * np.maximum(z - .03, 0); f = b * sstep(.2, .21, q); c = put(c, over(flat(p, '#e0b231'), '#c49a2a', fbm(p, 14, 3)), f * sstep(-.02, .03, z)); c = put(c, flat(p, '#5a4a9a'), f * sstep(.0, -.04, z)); m = (q > .285) * sstep(.392, .386, q + .25 * (z - .03)) * b; bar = b * sstep(.262, .267, q) * sstep(.345, .339, q + .1 * np.maximum(z, 0)); c = over(c, '#12123a', bar); c = over(c, '#3c86f4', np.maximum(line(q - .262, .0048), line(q + .1 * np.maximum(z, 0) - .345, .005)) * b); mouth = b * sstep(.347, .36, q + .1 * np.maximum(z, 0)); c = over(c, '#cfd9e6', mouth); c = over(c, '#8fa9cf', .6 * mouth * sstep(.04, .09, z)); c = over(c, '#3c86f4', .9 * b * line(q - .228, .004) * sstep(.02, -.01, z))
        g = over(c, '#d9b52e', .5 * s.ray * sstep(.3, 1, u)); g = over(g, '#4f83ee', .95 * sstep(.93, .97, u)); c = put(c, g, s.fin(2)); n = flat(p, '#171a5c'); n = over(n, '#3f79ea', .9 * sstep(.45, .7, np.abs((u * 6 + .4 * v) % 1 - .5) * 2)); n = over(n, '#57a3ff', sstep(.93, .97, u)); c = put(c, n, s.fin(3) * sstep(0, .1, u)); t = mix(flat(p, '#e88f1c'), hexc('#ffbf33'), s.ray); c = put(c, t, s.fin(4) * sstep(.0, .08, v)); c = put(c, t, b * sstep(-.292, -.305, y)); c = put(c, mix(flat(p, '#17163f'), hexc('#3b4aa6'), s.ray), s.fin(1)); c = put(c, mix(flat(p, '#b0602a'), hexc('#5a3aa0'), sstep(.2, .6, v)), s.fin(8)); s.iris = '#4a3a2a'; return over(c, '#4a86f0', s.k.of(6))
    return reef_fish(name, loft, span, fins, (.335, .05, .0145), [(.505, -.022), (.488, -.026), (.47, -.034)], colour, ((.064, .175, -.045), (0, .12, 1)), scale=.0085, lumps=[((0, .482, -.014), (.018, .017, .009), .007, {}), ((0, .478, -.035), (.017, .016, .009), .007, {})], power=1.8, rays={1: 15, 2: 34, 3: 22, 4: 15, 8: 5}, gill=[(.242, .07), (.222, .02), (.222, -.03), (.245, -.085)], along=(2, 3), voxel=.0018, extra=spine((.055, .262, -.07), .05))


@life('regal-angelfish')
def _(name):
    # Pygoplites diacanthus: about nine narrow white and blue bars with black edges across an orange body, a dark blue rear back fin with dots, a rear belly fin with blue and rust lines, and a plain yellow tail.
    loft = (prof(.01, .018, .028, .04, .05, .056, .054, .044, .03, .018, .011), prof(.01, .022, .046, .086, .125, .153, .16, .147, .115, .075, .042), prof(.012, .022, .042, .078, .118, .15, .164, .154, .12, .076, .042), [(0, -.026), (.12, -.014), (.3, 0), (1, 0)]); span = (.49, -.31)
    fins = {1: [paddle((.055, .175, -.045), (.55, -.8, -.1), .105, .022, .032, .0036, tip=.35)], 2: [crest(loft, span, .19, -.285, [(0, .01), (.15, .028), (.5, .036), (.72, .072), (.88, .095), (1, .05)], .55, .0044, spines=14, notch=.12, soft=.55)], 3: [crest(loft, span, -.05, -.285, [(0, .012), (.2, .034), (.55, .066), (.85, .088), (1, .045)], .55, .0044, True)], 4: [fan(-.285, 0, .04, -.5, .088, .007, .42)], 8: [paddle((.016, .165, -.14), (.16, -.72, -.66), .125, .013, .015, .0036, (0, 1, 0), .1, .05)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; u, v = s.k.u, s.k.v; c = mix(flat(p, '#f2a01f'), hexc('#ee8316'), sstep(-.5, .8, s.up)); c = over(c, '#f4c62e', .7 * sstep(-.5, -.95, s.up)); q = y + .65 * (z - .02)**2 * np.sign(z - .02) * 2.2 + .30 * np.maximum(z - .02, 0) + .012 * (fbm(p, 8, 4) - .5); w = (q + .255) / .0465; i = np.floor(w); a = np.abs(w - i - .5); on = (i >= 0) * (i < 10) * sstep(-.95, -.7, s.up + .2 * np.sin(i * 2)); dark = sstep(.345, .31, a) * on; pale = sstep(.2, .165, a) * on; c = over(c, '#14123a', dark); c = over(c, '#e8effb', pale); c = over(c, '#8fb4f2', .6 * pale * sstep(.1, .8, s.up))
        h = b * sstep(.215, .23, y - .1 * z); f = mix(flat(p, '#f0b52a'), hexc('#8f8aa8'), .55 * sstep(-.03, .05, z)); f = over(f, '#1b1a44', .9 * sstep(.03, .024, np.hypot(y - .335, (z - .05) * .55))); f = over(f, '#4a7be8', .95 * b * np.maximum(eyeline(s, None, (.3, .1), (.302, -.01), .0035), line(y - .1 * z - .232, .0032) * (z > -.07))); f = over(f, '#4a7be8', .8 * eyeline(s, None, (.362, .078), (.366, .02), .003)); f = over(f, '#f2b022', sstep(.43, .46, y)); c = put(c, f, h)
        g = flat(p, '#1a1c78'); g = over(g, '#5b7df0', .9 * sstep(.3, .2, cells(s.sym * [.2, 1, 1], 115, 8))); g = over(g, '#4d8bff', sstep(.94, .98, u)); rear = sstep(-.11, -.13, y); c = put(c, g, np.maximum(s.fin(2) * rear, b * sstep(-.13, -.16, y - .5 * (z - .12)) * sstep(.1, .12, z))); n = mix(flat(p, '#8f2f5a'), hexc('#d0582c'), .4); n = over(n, '#4f86f2', .95 * sstep(.4, .65, np.abs((u * 7) % 1 - .5) * 2)); n = over(n, '#4d8bff', sstep(.95, .985, u)); c = put(c, n, s.fin(3) * sstep(0, .12, u)); t = mix(flat(p, '#f0b818'), hexc('#ffdc4a'), s.ray); c = put(c, t, np.maximum(s.fin(4) * sstep(0, .06, v), b * sstep(-.285, -.3, y))); c = put(c, t, s.fin(1) + s.fin(8)); s.iris = '#5a3c1c'; return over(c, '#4a7be8', s.k.of(6))
    return reef_fish(name, loft, span, fins, (.336, .046, .0135), [(.505, -.027), (.488, -.031), (.472, -.038)], colour, ((.058, .175, -.045), (0, .12, 1)), scale=.009, lumps=[((0, .484, -.019), (.016, .016, .008), .006, {}), ((0, .48, -.038), (.015, .015, .008), .006, {})], power=1.8, rays={1: 14, 2: 32, 3: 20, 4: 15, 8: 5}, gill=[(.25, .065), (.232, .02), (.232, -.03), (.252, -.075)], along=(2, 3), voxel=.0018, extra=spine((.05, .27, -.062), .045))


# --- butterflyfish --------------------------------------------------------------------------------------
@life('threadfin-butterflyfish')
def _(name):
    # Chaetodon auriga: white with two sets of thin dark lines that meet at a right angle, a black bar through the eye, a golden rear, and a thread that trails from its back fin behind a black spot.
    loft = (prof(.007, .012, .02, .034, .046, .052, .049, .039, .026, .015, .01), prof(.007, .014, .034, .088, .15, .195, .206, .185, .135, .078, .038), prof(.008, .015, .03, .068, .124, .178, .202, .186, .138, .078, .038), [(0, -.036), (.12, -.02), (.3, 0), (1, 0)]); span = (.5, -.325)
    th = smooth([(-.2, .2, -.235, .185), (-.3, .222, -.305, .214), (-.4, .214, -.401, .208), (-.495, .185, -.496, .181)], 14)
    fins = {1: [paddle((.05, .145, -.045), (.55, -.8, -.1), .1, .019, .03, .0034, tip=.35)], 2: [crest(loft, span, .16, -.3, [(0, .012), (.15, .036), (.5, .034), (.75, .066), (.9, .082), (1, .02)], .55, .0042, spines=13, notch=.2, soft=.55), ([(i / 13, V(0, a[0], a[1]), V(0, a[2], a[3]), .0034 - .0013 * i / 13) for i, a in enumerate(th)], dict(tip=.1, nu=14, nv=46))], 3: [crest(loft, span, -.07, -.3, [(0, .015), (.25, .042), (.6, .064), (.88, .066), (1, .015)], .5, .0042, True)], 4: [fan(-.3, 0, .035, -.475, .084, .0065, .12)], 8: [paddle((.015, .135, -.18), (.14, -.7, -.68), .115, .013, .017, .0034, (0, 1, 0), .15, .04)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; u, v = s.k.u, s.k.v; c = mix(flat(p, '#f4f3ee'), hexc('#d9dbd6'), fbm(p, 7, 3)); wob = .004 * (fbm(p, 12, 6) - .5); a = y + .95 * z - .235 + wob; d = .82 * y - .6 * z + wob; up = sstep(-.004, .004, a); k1 = sstep(.24, .15, np.abs((a / .047) % 1 - .5)) ; k2 = sstep(.2, .12, np.abs((d / .0345) % 1 - .5)) * (d > -.15); ln = up * k1 * (y < .24) + (1 - up) * k2 * sstep(-.9, -.6, s.up); c = over(c, '#4a4650', .78 * ln * sstep(.25, .2, y) * sstep(1.02, .9, np.abs(s.up)))
        gold = sstep(-.06, -.17, y - .32 * (z - .05)); gold = np.maximum(gold, sstep(-.9, -1.02, s.up) * sstep(.02, -.08, y)); c = over(c, '#7a4a1a', .45 * b * sstep(.0, -.1, y - .32 * (z - .05)) * sstep(.05, .15, z)); g = mix(flat(p, '#f0b21c'), hexc('#f8cf3a'), .6 * s.ray + .3 * fbm(p, 16, 4)); c = put(c, g, gold * (1 - .0 * ln)); bar = b * sstep(1, .88, np.abs(y - .33 + .28 * (z - .03)) / np.interp(z, [-.1, -.02, .04, .1, .14], [.036, .032, .021, .014, .009])); c = over(c, '#0e0e13', bar * sstep(.15, .135, z))
        f = over(c, '#f0b21c', sstep(.05, -.08, y)); f = over(f, '#f6d36a', .3 * s.ray * (y < .0)); f = over(f, '#1b1a18', .9 * line(u - .95, .03) * (y < -.05) * (v < .99)); c = put(c, f, s.fin(2) + s.fin(3)); c = over(c, '#0b0b10', sstep(.031, .027, np.hypot((y + .235) * .9, z - .178)) * (s.fin(2) > .5)); c = put(c, flat(p, '#edb028'), s.fin(2) * sstep(-.275, -.285, y) * (z > .15)); t = over(g, '#1c1a16', .85 * line(v - .83, .035)); t = over(t, '#f2efe2', sstep(.87, .9, v)); c = put(c, t, np.maximum(s.fin(4) * sstep(0, .06, v), 0)); c = put(c, mix(flat(p, '#e4e6e2'), hexc('#ffffff'), s.ray), s.fin(1) + s.fin(8)); s.iris = '#3a2a1c'; return over(c, '#a9a8a4', .3 * b * sstep(.78, 1, s.edge) * (1 - s.head))
    return reef_fish(name, loft, span, fins, (.32, .036, .0145), [(.507, -.0375), (.492, -.04), (.478, -.044)], colour, ((.053, .145, -.045), (0, .12, 1)), scale=.0165, power=1.75, rays={1: 14, 2: 34, 3: 20, 4: 14, 8: 5}, gill=[(.245, .06), (.222, .01), (.222, -.045), (.245, -.09)], along=(2, 3), voxel=.0018)


@life('copperband-butterflyfish')
def _(name):
    # Chelmon rostratus: a very long, thin snout, four copper bars with dark edges on silver-white, a round black false eye with a pale ring high at the rear, and tall back and belly fins that make it nearly square.
    loft = (prof(.0055, .0075, .0105, .018, .034, .046, .046, .038, .026, .015, .01), prof(.0055, .0075, .013, .03, .088, .156, .186, .178, .135, .078, .036), prof(.006, .0085, .013, .028, .078, .146, .186, .18, .136, .076, .036), [(0, -.052), (.14, -.032), (.3, -.005), (1, 0)]); span = (.5, -.34)
    fins = {1: [paddle((.044, .11, -.045), (.55, -.8, -.1), .09, .018, .027, .0033, tip=.35)], 2: [crest(loft, span, .13, -.315, [(0, .012), (.15, .038), (.5, .05), (.72, .098), (.86, .12), (.96, .09), (1, .03)], .32, .0042, spines=9, notch=.26, soft=.5)], 3: [crest(loft, span, -.04, -.315, [(0, .012), (.2, .045), (.55, .078), (.82, .1), (.95, .075), (1, .02)], .32, .0042, True)], 4: [fan(-.315, 0, .034, -.465, .07, .0062, .2)], 8: [paddle((.014, .11, -.165), (.12, -.7, -.68), .115, .013, .017, .0034, (0, 1, 0), .15, .04)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; u, v = s.k.u, s.k.v; c = mix(flat(p, '#eceae6'), hexc('#c9cbd0'), .6 * fbm(p, 7, 3) + .3 * sstep(0, .9, s.up)); c = over(c, '#9a9aa4', .35 * b * sstep(.74, 1, s.edge) * (1 - s.head)); q = y - .1 * np.maximum(-z, 0) + .22 * np.maximum(z - .03, 0)
        def bar(c, at, w, dark=.0042, k=1.): d = np.abs(q - at); c = over(c, '#fbfbfa', .8 * k * sstep(w + dark + .006, w + dark + .003, d)); c = over(c, '#24160f', k * sstep(w + dark, w + dark * .6, d)); return over(c, '#e07f1e', k * sstep(w, w * .88, d))
        fin = s.fin(2) + s.fin(3); m = np.clip(b + fin, 0, 1); c = bar(c, .285, .0085, k=b * (y > .2)); c = bar(c, .165, .0155, k=m); c = bar(c, .025, .0165, k=m); rear = mix(flat(p, '#e0821e'), hexc('#efa53a'), sstep(-.16, -.25, q)); c = over(c, '#2a1a12', m * sstep(.0045, .003, np.abs(q + .132))); c = put(c, rear, m * sstep(-.134, -.14, q) * np.maximum(sstep(-.205, -.195, q), fin)); c = over(c, '#e9e7e2', .9 * fin * sstep(.9, .97, u) * (q < -.1)); c = over(c, '#6fa4cf', .8 * fin * line(u - .88, .035) * (q < -.15))
        r = np.hypot(y + .165, z - .185); c = over(c, '#f4f2e6', m * sstep(.0325, .0305, r)); c = over(c, '#0d0d12', m * sstep(.0265, .0245, r)); c = over(c, '#17120f', b * line(y + .292, .011)); c = over(c, '#f2f0ea', .7 * b * np.maximum(line(y + .276, .004), line(y + .309, .004))); sn = b * sstep(.33, .36, y); c = over(c, '#c9742a', .8 * sn * sstep(.004, .012, z + .052 - .115 * (.5 - y))); c = over(c, '#f0ece2', .8 * sn * sstep(.0, -.006, z + .05 - .115 * (.5 - y)))
        t = mix(flat(p, '#dfe3e2'), hexc('#fafaf6'), s.ray); t = over(t, '#e8c86a', .5 * sstep(.4, .9, v)); c = put(c, t, s.fin(4) * sstep(0, .08, v)); c = put(c, mix(flat(p, '#dcdcd6'), hexc('#ffffff'), s.ray), s.fin(1)); g = mix(flat(p, '#e59a24'), hexc('#f2c43c'), s.ray); g = over(g, '#24160f', .7 * line(v - .2, .04)); c = put(c, g, s.fin(8)); s.iris = '#c9762a'; return c
    return reef_fish(name, loft, span, fins, (.288, .02, .013), [(.507, -.0525), (.492, -.0535), (.48, -.055)], colour, ((.047, .11, -.045), (0, .12, 1)), scale=.0125, power=1.75, rays={1: 14, 2: 30, 3: 20, 4: 14, 8: 5}, gill=[(.212, .045), (.192, .005), (.192, -.045), (.212, -.082)], along=(2, 3), voxel=.0018)


# --- blue tang ------------------------------------------------------------------------------------------
@life('blue-tang')
def _(name):
    # Paracanthurus hepatus: bright blue, with a black shape like a painter's palette along its back that leaves a blue oval behind the front fin, a yellow wedge of a tail with black edges, and one sharp spine on each side of the tail root.
    loft = (prof(.01, .02, .03, .041, .049, .053, .05, .04, .027, .0165, .011), prof(.012, .032, .066, .104, .134, .153, .156, .139, .104, .062, .032), prof(.014, .028, .054, .088, .12, .145, .152, .138, .104, .062, .032), [(0, -.03), (.12, -.014), (.3, 0), (1, 0)]); span = (.49, -.315)
    fins = {1: [paddle((.052, .215, -.03), (.55, -.8, -.12), .11, .02, .033, .0036, tip=.2, peak=.1)], 2: [crest(loft, span, .235, -.285, [(0, .01), (.08, .03), (.5, .036), (.85, .034), (1, .008)], .7, .0042, spines=9, notch=.08, soft=.45)], 3: [crest(loft, span, .03, -.285, [(0, .01), (.12, .026), (.5, .032), (.85, .03), (1, .008)], .7, .0042, True)], 4: [fork(-.295, 0, .03, (-.5, .118), .12, .006, .95), fork(-.295, 0, .03, (-.5, -.118), .12, .006, .95), fan(-.295, 0, .028, -.47, .085, .006, .04)], 8: [paddle((.014, .2, -.125), (.14, -.76, -.6), .08, .01, .012, .0032, (0, 1, 0), .1, .05)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; u, v = s.k.u, s.k.v; c = mix(flat(p, '#1f5fdc'), hexc('#2f7df0'), sstep(-.8, .6, s.up + .3 * (fbm(p, 6, 2) - .5))); c = over(c, '#57a6f6', .35 * sstep(-.2, -.9, s.up)); c = over(c, '#123c9c', .4 * s.head * b * sstep(.42, .3, cells(s.sym, 95, 3)) * sstep(.4, .46, y))
        yy = [-.33, -.24, -.15, -.05, .05, .1, .14, .17, .2, .235, .27, .31, .34, .37]; soft = lambda t: sum(np.interp(y + d, yy, t) for d in (-.024, -.012, 0, .012, .024)) / 5; hi = soft([.05, .09, .118, .137, .144, .144, .142, .139, .134, .126, .114, .096, .08, .064]); lo = soft([-.03, -.045, -.045, -.03, -.014, .0, .022, .05, .078, .09, .084, .064, .05, .04]); wob = .003 * (fbm(p, 26, 5) - .5); k = np.minimum(hi - z, z - lo) + wob; oval = 1 - np.hypot((y - .075 - .25 * (z - .055)) / .105, (z - .057) / .044); fr = np.minimum(z - .052 + 1.1 * (y - .175), .2); cut = np.minimum(sstep(-.03, .04, oval), 1); pal = sstep(-.001, .002, k) * (1 - cut) * sstep(.355, .345, y); c = over(c, '#0a0b18', pal * b)
        ye = b * sstep(-.275 + .0, -.3, y + .9 * np.abs(z)); gold = mix(flat(p, '#f5c60f'), hexc('#ffe03a'), s.ray); c = over(c, '#0a0b18', b * sstep(-.24, -.26, y)); c = put(c, gold, ye * sstep(.03, .018, np.abs(z)))
        f = mix(flat(p, '#1d55cf'), hexc('#3f86f2'), s.ray); f = over(f, '#0a0b18', np.maximum(.95 * sstep(.8, .87, u), .0)); f = over(f, '#0a0b18', .5 * (1 - s.ray) * (y < .1)); c = put(c, f, s.fin(2) + s.fin(3)); edge = np.abs(z) - np.interp(-y, [.295, .5], [.014, .098]); t = over(gold, '#0a0b18', sstep(-.002, .003, edge)); c = put(c, t, s.fin(4) * sstep(-.297, -.303, y)); g = over(mix(flat(p, '#1f5fdc'), hexc('#4a8ff4'), s.ray), '#f2c81a', sstep(.45, .7, v)); g = over(g, '#0a0b18', .8 * np.maximum(sstep(.1, .05, u), sstep(.95, .98, v))); c = put(c, g, s.fin(1)); c = put(c, mix(flat(p, '#1d55cf'), hexc('#3f86f2'), s.ray), s.fin(8)); s.iris = '#2a1c14'; return over(c, '#f5d23a', s.k.of(6))
    def extra(body): return [cone(6, (sg * .0125, -.285, 0), (sg * .0175, -.255, .0015), .0032, .7, nu=8, nv=7) for sg in (1, -1)]
    return reef_fish(name, loft, span, fins, (.352, .058, .0135), [(.505, -.03), (.486, -.034), (.47, -.042)], colour, ((.055, .215, -.03), (0, .12, 1)), scale=.006, lumps=[((0, .482, -.023), (.015, .015, .008), .006, {}), ((0, .478, -.042), (.014, .014, .008), .006, {})], power=1.8, rays={1: 15, 2: 30, 3: 26, 4: 12, 8: 4}, gill=[(.285, .06), (.262, .02), (.26, -.03), (.28, -.075)], along=(2, 3), voxel=.0018, extra=extra)

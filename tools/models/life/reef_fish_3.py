"""Fish of the tropical reef with unusual shapes, for issue #341: a stonefish, a mandarinfish, a boxfish, a porcupinefish, two eels, a trumpetfish and a chromis."""
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from sculpt import Clay, V, along, blade, cone, finish, fuse, join, orb, push, scales, skin, tube
from sculpted import line_to, over
from life.reef_fish import PI, crest, eyeline, fan, flat, fork, paddle, put, reef_fish, smooth, warp
from life.reef_fish_2 import T, dots, line, prof

S, UNIT = {}, {}
BARE = (9., 8.)  # no scales anywhere


def life(name):
    def w(f): S[name] = lambda: f(name); UNIT[name] = 'y'; return f
    return w


@life('blue-green-chromis')
def _(name):
    # Chromis viridis: a small oval fish that shines pale green to blue, with a large scale pattern, a big eye, a blue line from the eye to the snout and a deeply forked tail.
    loft = (prof(.01, .02, .032, .046, .056, .06, .054, .041, .027, .017, .012), prof(.01, .028, .058, .096, .13, .15, .147, .121, .083, .053, .038), prof(.012, .026, .05, .084, .118, .142, .145, .12, .08, .051, .036), [(0, -.016), (.12, -.008), (.3, 0), (1, .004)]); span = (.49, -.24)
    fins = {1: [paddle((.056, .215, -.03), (.6, -.78, -.06), .13, .02, .034, .0036, tip=.3)], 2: [crest(loft, span, .2, -.195, [(0, .012), (.12, .045), (.45, .05), (.7, .075), (.88, .065), (1, .012)], .65, .0042, spines=12, notch=.22, soft=.62)], 3: [crest(loft, span, -.02, -.195, [(0, .015), (.2, .045), (.6, .07), (.88, .055), (1, .01)], .7, .0042, True)], 4: [fork(-.22, .004, .036, (-.5, .135), .1, .0055, .8), fork(-.22, .004, .036, (-.5, -.125), .1, .0055, .8), fan(-.22, .004, .033, -.335, .055, .0055, .05)], 8: [paddle((.016, .18, -.13), (.16, -.8, -.55), .135, .012, .014, .0034, (0, 1, 0), .1, .06)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; c = mix(flat(p, '#5fc9b8'), hexc('#3fa9c4'), sstep(-.4, .9, s.up + .3 * (fbm(p, 6, 2) - .5))); c = over(c, '#d3efe4', .75 * sstep(-.25, -.95, s.up)); own = np.modf(np.abs(np.sin(s.who * 12.9898) * 43758.5))[0]; c = over(c, '#9be8d4', .45 * b * (1 - s.head) * (own > .55)); c = over(c, '#2c86ac', .6 * b * (1 - s.head) * sstep(.62, .96, s.edge)); c = over(c, '#4fb5c2', .6 * b * s.head); c = over(c, '#2f6fd0', .8 * np.maximum(eyeline(s, None, (.46, .0), (.4, .018), .0042), eyeline(s, None, (.452, -.018), (.37, -.016), .0035))); c = over(c, '#2f7fb8', .5 * b * s.head * sstep(.3, .2, cells(s.sym, 60, 4)))
        f = mix(flat(p, '#5cb9c0'), hexc('#a9e3da'), s.ray); f = over(f, '#3f7fc4', .5 * sstep(.75, 1, s.k.u) * (s.fin(2) + s.fin(3))); c = put(c, f, s.fin(2) + s.fin(3) + s.fin(4) * sstep(0, .1, s.k.v)); c = put(c, mix(flat(p, '#a9dcd6'), hexc('#dff5ee'), s.ray), s.fin(1) + s.fin(8)); c = over(c, '#1d3f58', .6 * s.fin(1) * sstep(.1, .0, s.k.v)); s.iris = '#5d9fa6'; return c
    return reef_fish(name, loft, span, fins, (.388, .024, .0235), [(.505, -.012), (.486, -.016), (.462, -.027)], colour, ((.06, .215, -.03), (0, .12, 1)), scale=.0165, tall=1.05, lumps=[((0, .48, -.026), (.018, .018, .01), .008, {})], power=1.9, rays={1: 13, 2: 26, 3: 14, 4: 13, 8: 5}, gill=[(.285, .075), (.252, .025), (.25, -.03), (.28, -.08)], along=(2, 3), voxel=.0018, gloss=.24, motion=(.6, 1.5))


@life('trumpetfish')
def _(name):
    # Aulostomus chinensis: a long stiff body with a tube of a snout that is a fifth of its length, a small mouth that turns up, a thread on its chin, a row of tiny separate spines on its back, matching fins far back near the tail, and pale lines and bars on brown.
    Tt = (0, .015, .05, .12, .2, .25, .29, .34, .45, .6, .75, .84, .9, .95, 1); P = lambda *v: list(zip(Tt, v))
    loft = (P(.0055, .0085, .0085, .0095, .0135, .018, .0215, .023, .0245, .025, .0235, .019, .013, .009, .0075), P(.0055, .0105, .0125, .0165, .024, .032, .0365, .0365, .037, .037, .035, .027, .0195, .0155, .0145), P(.0075, .012, .0135, .0175, .0245, .031, .036, .0375, .039, .0385, .036, .028, .0205, .0165, .0155), [(0, -.006), (.1, -.006), (.25, 0), (1, 0)]); span = (.5, -.425)
    fins = {1: [paddle((.022, .18, -.008), (.5, -.84, .0), .034, .012, .0165, .0026, tip=.3)], 2: [crest(loft, span, -.235, -.335, [(0, .01), (.25, .052), (.5, .048), (.85, .022), (1, .005)], .75, .003)], 3: [crest(loft, span, -.235, -.335, [(0, .01), (.25, .052), (.5, .048), (.85, .022), (1, .005)], .75, .003, True)], 4: [fan(-.41, 0, .014, -.5, .031, .0045, .5)], 8: [paddle((.009, .0, -.037), (.25, -.85, -.45), .034, .006, .0095, .0022, (0, 1, 0), .2)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; c = mix(flat(p, '#8c5a37'), hexc('#6b4129'), sstep(-.3, .9, s.up + .4 * (fbm(p, 9, 2) - .5))); c = over(c, '#b98a5e', .6 * sstep(-.3, -.95, s.up)); ln = sstep(.24, .12, np.abs((s.up * 2.6 + .1 * fbm(p, 20, 4)) % 1 - .5)) * sstep(.26, .2, y) * sstep(-.33, -.28, y); c = over(c, '#e0c49d', .6 * ln * b); bar = sstep(.2, .1, np.abs(((y + .004 * fbm(p, 30, 7)) / .046) % 1 - .5)) * sstep(.24, .2, y); c = over(c, '#e8d2ae', .55 * bar * b); hb = sstep(.22, .12, np.abs(((y - .08 * s.up * .2) / .031) % 1 - .5)) * sstep(.22, .25, y); c = over(c, '#d8b48c', .35 * hb * b); dot = sstep(.28, .2, np.hypot(((y / .019) % 1 - .5), ((z / .0135) % 1 - .5))) * sstep(-.24, -.26, y); c = over(c, '#3a2216', .75 * b * sstep(-.23, -.27, y)); c = over(c, '#f6efe0', .95 * dot * b * sstep(1, .9, np.abs(s.up)))
        f = mix(flat(p, '#b98a52'), hexc('#e6cf9c'), s.ray); f = over(f, '#2b1a12', .9 * sstep(.35, .2, s.k.u) * (s.fin(2) + s.fin(3))); c = put(c, f, s.fin(1) + s.fin(2) + s.fin(3) + s.fin(8) + s.fin(4) * sstep(0, .15, s.k.v)); c = over(c, '#1c120d', .95 * sstep(.009, .007, np.minimum(np.hypot(y + .462, z - .015), np.hypot(y + .462, z + .015) + 9 * (y < -9))) * s.fin(4)); c = over(c, '#1c120d', .9 * s.fin(8) * sstep(.35, .2, s.k.v)); s.iris = '#c08a4a'; return put(c, mix(flat(p, '#c79f74'), hexc('#7a5136'), fbm(p, 80, 3)), s.k.of(6))
    def extra(body):
        top = lambda y: float((curve(loft[3], np.array([(.5 - y) / .925])) + curve(loft[1], np.array([(.5 - y) / .925])))[0]); out = [cone(6, (0, y, top(y) - .001), (0, y - .013, top(y) + .0085), .0022, .7, nu=7, nv=5) for y in np.linspace(.12, -.2, 10)]
        return out + [tube(6, [(0, .482, -.018), (0, .484, -.028), (0, .478, -.037)], [.0016, .0012, .0006], 6, 8)]
    return reef_fish(name, loft, span, fins, (.262, .0155, .0082), [(.505, .0015), (.494, -.0025), (.487, -.0075), (.4835, -.012)], colour, ((.023, .18, -.008), (0, .1, 1)), lumps=[((0, .49, -.0125), (.0075, .012, .005), .004, {})], power=2.1, rays={1: 9, 2: 14, 3: 14, 4: 9, 8: 4}, gill=[(.218, .024), (.208, .008), (.208, -.014), (.222, -.03)], along=(2, 3), voxel=.00125, face=BARE, extra=extra, motion=(.5, 1.6), thinner=(6,))


@life('mandarinfish')
def _(name):
    # Synchiropus splendidus: smooth skin with no scales, winding orange bands with dark blue edges on blue-green, a broad low head with large eyes that stand up from it, and big round fins that it flutters as it creeps over the coral.
    loft = (prof(.016, .028, .045, .064, .073, .07, .058, .045, .034, .025, .019), prof(.012, .022, .038, .058, .07, .074, .068, .057, .046, .037, .032), prof(.014, .024, .036, .05, .062, .07, .068, .056, .044, .035, .03), [(0, -.022), (.12, -.01), (.3, 0), (1, .006)]); span = (.49, -.28)
    d1 = ([(0, V(0, .19, .068), V(0, .09, .064), .005), (.35, V(0, .165, .125), V(0, .07, .112), .0034), (.7, V(0, .13, .175), V(0, .06, .152), .0022), (1, V(0, .085, .21), V(0, .055, .197), .0012)], dict(tip=.05, nu=32, nv=36))
    fins = {1: [paddle((.07, .2, -.008), (.72, -.68, .05), .125, .022, .045, .0034, tip=.5)], 2: [d1, crest(loft, span, .03, -.22, [(0, .02), (.15, .07), (.5, .085), (.85, .09), (1, .03)], .5, .0038, spines=8, notch=.1, soft=1)], 3: [crest(loft, span, -.03, -.22, [(0, .015), (.2, .05), (.6, .065), (.88, .07), (1, .02)], .5, .0038, True, spines=7, notch=.1, soft=1)], 4: [fan(-.265, .006, .029, -.5, .088, .006, .55)], 8: [paddle((.04, .225, -.052), (.72, -.45, -.52), .17, .025, .075, .004, (.25, .9, 0), .5)]}
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; u, v = s.k.u, s.k.v; q = warp(s.sym * [.6, 1, 1], 7, .055, 4); a = fbm(q, 9, 21, 2) * 7.2 + 1.1 * q[:, 1]; w = np.abs(a % 1 - .5) * 2; base = mix(flat(p, '#158a86'), hexc('#1f6fae'), sstep(.1, -.8, s.up + .4 * (fbm(p, 6, 3) - .5))); c = over(base, '#37c0a6', .45 * sstep(.35, 0, w)); c = over(c, '#10175c', sstep(.52, .6, w)); c = over(c, '#ef6a1c', sstep(.68, .76, w)); c = over(c, '#f79a3a', .5 * sstep(.88, 1, w))
        h = mix(flat(p, '#1e9a92'), hexc('#3fae6a'), sstep(-.3, .6, s.up)); h = over(h, '#dfe04a', .8 * sstep(.016, .01, np.abs(z + .02 + .28 * (y - .42))) * sstep(.25, .3, y)); hl = np.abs((y * 15 + 2.2 * z * 15 * .4) % 1 - .5) * 2; top = sstep(.25, .6, s.up); h = over(h, '#152a86', top * sstep(.6, .7, hl)); h = over(h, '#f0a22a', top * sstep(.82, .88, hl)); h = over(h, '#1a48b0', .8 * sstep(-.35, -.8, s.up)); ck = sstep(.35, .27, cells(s.sym, 62, 6)) * sstep(-.1, -.35, s.up) * sstep(.37, .33, y); h = over(h, '#15206e', .85 * sstep(-.05, -.3, s.up) * sstep(.37, .32, y)); h = over(h, '#f5d63a', ck); c = put(c, h, b * sstep(.245, .275, y))
        c = over(c, '#4aa0dc', .55 * b * sstep(-.75, -1, s.up)); f = over(mix(flat(p, '#173a9e'), hexc('#2a7fc8'), .5 * s.ray), '#ef6a1c', .9 * sstep(.62, .74, .5 + .5 * np.sin(u * 15 + 5 * fbm(p, 14, 4) + v * 4))); f = over(f, '#1230c8', sstep(.88, .93, u)); c = put(c, f, s.fin(2) + s.fin(3)); t = over(mix(flat(p, '#c9481c'), hexc('#f08a3a'), s.ray), '#1a2a92', .85 * sstep(.35, .1, s.ray) * sstep(.1, .5, v)); t = over(t, '#1430cc', np.maximum(sstep(.9, .95, v), np.maximum(sstep(.06, .03, u), sstep(.94, .97, u)))); c = put(c, t, s.fin(4) * sstep(0, .1, v)); g = mix(flat(p, '#1c4fae'), hexc('#58b4dc'), s.ray); c = put(c, g, .95 * s.fin(1)); e = over(mix(flat(p, '#1a3fa6'), hexc('#2f8cc4'), s.ray), '#ee7a22', .85 * sstep(.5, .7, .5 + .5 * np.sin(v * 17 + 3 * fbm(p, 12, 9))) * sstep(.25, .45, s.ray)); e = over(e, '#1430cc', sstep(.86, .93, v)); c = put(c, e, s.fin(8)); s.iris = '#d9341c'; return c
    return reef_fish(name, loft, span, fins, (.37, .044, .0205), [(.505, -.021), (.485, -.026), (.462, -.036)], colour, ((.072, .2, -.008), (0, .12, 1)), lumps=[((.038, .37, .04), (.024, .032, .026), .014, dict(mirror=True)), ((0, .482, -.03), (.022, .018, .009), .007, {})], power=2.1, rays={1: 16, 2: 9, 3: 8, 4: 9, 8: 6}, along=(), voxel=.0019, face=BARE, gloss=.3, motion=(.7, 2.))


@life('yellow-boxfish')
def _(name):
    # Ostracion cubicus: a hard box with four edges, bright yellow with black dots, a small mouth below a bump on its snout, and small fins that stick out through holes in the box and do all the swimming.
    loft = (prof(.03, .05, .075, .108, .13, .138, .138, .125, .083, .036, .024), prof(.018, .034, .065, .112, .138, .148, .15, .14, .092, .042, .034), prof(.026, .045, .072, .106, .13, .142, .144, .13, .084, .042, .034), [(0, -.045), (.1, -.022), (.25, 0), (1, 0)]); span = (.48, -.3)
    fins = {1: [paddle((.135, .17, -.03), (.72, -.69, .05), .105, .024, .04, .0042, tip=.45)], 2: [([(0, V(0, -.07, .085), V(0, -.14, .045), .0075), (.4, V(0, -.115, .165), V(0, -.185, .125), .004), (.8, V(0, -.165, .215), V(0, -.215, .175), .0025), (1, V(0, -.19, .225), V(0, -.22, .19), .0016)], dict(tip=.35, nu=32, nv=30))], 3: [([(0, V(0, -.095, -.075), V(0, -.155, -.04), .0075), (.4, V(0, -.14, -.15), V(0, -.2, -.112), .004), (.8, V(0, -.185, -.205), V(0, -.228, -.16), .0025), (1, V(0, -.208, -.203), V(0, -.232, -.172), .0016)], dict(tip=.35, nu=32, nv=30))], 4: [fan(-.28, 0, .032, -.5, .085, .008, .45)]}
    def plates(p, n): e, _ = scales(p, .062, 4, .35); return -.0022 * sstep(.1, .0, e) * sstep(-.2, -.15, p[:, 1]) * sstep(.45, .4, p[:, 1])
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; c = mix(flat(p, '#f2b90e'), hexc('#ffcf22'), fbm(p, 6, 2)); c = over(c, '#d98e0c', .45 * sstep(.3, 1, s.up) * fbm(p, 9, 5)); c = over(c, '#f7dc6a', .5 * sstep(-.5, -1, s.up)); e, _ = scales(p, .062, 4, .35); c = over(c, '#c9840c', .3 * b * sstep(.1, 0, e)); q = s.sym; flatx = np.abs(s.up) < .8; d = np.where(flatx, dots(q[:, 1], q[:, 2] + .01, .062, .2, 5), dots(y + .02, p[:, 0], .066, .18, 8)); size = np.interp(y, [-.3, -.18, .1, .3, .42], [.1, .17, .2, .17, .11]) * np.where(s.up < -.85, .5, 1); c = over(c, '#16120c', b * sstep(size + .03, size - .02, d)); c = over(c, '#e9c9a0', .35 * b * sstep(.43, .46, y))
        f = mix(flat(p, '#e0a812'), hexc('#ffe27a'), s.ray); c = put(c, f, s.fin(1) + s.fin(2) + s.fin(3) + s.fin(4) * sstep(0, .1, s.k.v)); c = over(c, '#2a1e0c', .7 * s.fin(4) * sstep(.25, .15, cells(s.sym * [.2, 1, 1], 48, 5)) * sstep(.1, .25, s.k.v)); s.iris = '#e8b82a'; return c
    return reef_fish(name, loft, span, fins, (.318, .068, .0235), [(.505, -.056), (.488, -.058), (.472, -.064)], colour, ((.137, .17, -.03), (0, .12, 1)), lumps=[((0, .462, -.018), (.032, .024, .024), .016, {}), ((0, .478, -.049), (.024, .018, .0085), .006, {}), ((0, .474, -.069), (.022, .017, .0085), .006, {}), ((.1, .318, .07), (.02, .034, .032), .016, dict(mirror=True))], power=4.2, rays={1: 10, 2: 9, 3: 9, 4: 10}, gill=[(.222, .022), (.216, .0), (.22, -.03)], voxel=.0023, face=BARE, gloss=.34, relief=plates, motion=(.8, 2.4))


@life('long-spine-porcupinefish')
def _(name):
    # Diodon holocanthus: a wide head with huge eyes and one strong beak, long spines that lie back along its body until it puffs up, dark bars over the eyes and back on sandy brown, and a white belly.
    loft = (prof(.035, .058, .09, .125, .142, .142, .126, .1, .066, .038, .024), prof(.026, .045, .072, .104, .122, .126, .116, .094, .064, .04, .03), prof(.03, .048, .074, .1, .118, .126, .12, .096, .064, .04, .03), [(0, -.022), (.12, -.01), (.3, 0), (1, .008)]); span = (.49, -.3); R = np.random.default_rng(11)
    fins = {1: [paddle((.135, .175, -.01), (.74, -.66, .05), .11, .04, .062, .005, tip=.4)], 2: [([(0, V(0, -.09, .055), V(0, -.175, .03), .008), (.4, V(0, -.15, .145), V(0, -.225, .105), .0045), (.8, V(0, -.205, .178), V(0, -.255, .132), .0027), (1, V(0, -.23, .178), V(0, -.26, .146), .0016)], dict(tip=.4, nu=32, nv=30))], 3: [([(0, V(0, -.1, -.05), V(0, -.18, -.028), .008), (.4, V(0, -.16, -.14), V(0, -.23, -.1), .0045), (.8, V(0, -.215, -.17), V(0, -.26, -.126), .0027), (1, V(0, -.238, -.17), V(0, -.264, -.14), .0016)], dict(tip=.4, nu=32, nv=30))], 4: [fan(-.28, .006, .028, -.5, .068, .0075, .5)]}
    W, U, D, C = loft; roots = []
    for i, y in enumerate(np.linspace(.36, -.245, 17)):
        s = np.array([(.49 - y) / .79]); w, u, d, c = (float(curve(f, s)[0]) for f in (W, U, D, C)); n = max(5, int(15 * (w + u) / .27))
        for j in range(n): roots.append((y + R.uniform(-.008, .008), 2 * PI * (j + .5 * (i % 2)) / n + R.uniform(-.08, .08)))
    def colour(s):
        y, z, p, b = s.y, s.z, s.p, s.body; c = mix(flat(p, '#c39a66'), hexc('#a87a48'), sstep(0, .9, s.up + .4 * (fbm(p, 7, 2) - .5))); c = over(c, '#f4eee2', sstep(-.15, -.55, s.up + .2 * (fbm(p, 9, 3) - .5))); pat = lambda cy, cz, ry, rz: sstep(1.12, .82, np.hypot((y - cy) / ry, (z - cz) / rz) + .35 * (fbm(p, 18, 5) - .5)); dark = np.maximum.reduce([pat(.345, .1, .03, .055), pat(.19, .13, .035, .05), pat(-.02, .12, .05, .045), pat(-.15, .08, .04, .04), sstep(.032, .02, np.abs(y - .345)) * sstep(.02, .05, z), pat(.345, -.02, .022, .05) * .8, pat(.16, .03, .03, .05)]); c = over(c, '#4d2f1c', .85 * dark * b); c = over(c, '#2a1a10', .8 * b * sstep(.3, .2, cells(s.sym, 44, 6)) * sstep(-.35, -.1, s.up)); c = over(c, '#f4e6d0', .5 * b * sstep(.45, .475, y))
        f = mix(flat(p, '#c9a552'), hexc('#efdc9a'), s.ray); c = put(c, f, s.fin(1) + s.fin(2) + s.fin(3) + s.fin(4) * sstep(0, .1, s.k.v)); sp = mix(flat(p, '#8a6238'), hexc('#f6ead2'), sstep(.05, .45, s.k.u)); sp = over(sp, '#fbf7ee', .7 * sstep(-.05, -.09, z)); c = put(c, sp, s.k.of(6)); s.iris = '#8d8a62'; return c
    def extra(body):
        out = []; at = lambda y: np.array([np.clip((.49 - y) / .79, 0, 1)])
        for y, a in roots:
            w, u, d, c = (float(curve(f, at(y))[0]) for f in (W, U, D, C)); h = u if np.cos(a) > 0 else d; r = V(np.sin(a) * w, y, c + np.cos(a) * h); n = V(np.sin(a) / w, 0, np.cos(a) / h); n /= np.linalg.norm(n)
            if abs(r[0]) > .07 and y > .27 and r[2] > -.03: continue  # clear of the eyes
            if abs(r[0]) > .11 and .08 < y < .2 and abs(r[2]) < .055: continue  # and of the front fins
            l = np.interp(y, [-.25, 0, .3, .36], [.045, .075, .088, .075]) * R.uniform(.85, 1.15) * (1 if r[2] > -.03 else .75); d_ = n * .42 + V(0, -1, 0); d_ /= np.linalg.norm(d_); out.append(cone(6, r - n * .003, r + d_ * l, .0052, .75, bend=tuple(n * .006), nu=7, nv=6))
        return out
    return reef_fish(name, loft, span, fins, (.345, .03, .035), [(.505, -.024), (.48, -.027), (.455, -.038), (.44, -.045)], colour, ((.14, .175, -.01), (0, .12, 1)), lumps=[((.105, .345, .03), (.028, .046, .044), .016, dict(mirror=True)), ((0, .476, -.014), (.04, .018, .01), .008, {}), ((0, .47, -.037), (.038, .018, .01), .008, {})], power=2.3, rays={1: 14, 2: 9, 3: 9, 4: 8}, voxel=.0023, face=BARE, extra=extra, gloss=.42, motion=(.7, 1.8), thinner=(6,))


@life('reef-stonefish')
def _(name):
    # Synanceia verrucosa: a lump that looks like a rock, with skin covered in warts and loose flaps, a mouth that opens upwards, tiny eyes on top of its head, thirteen thick spines along its back, each in its own sleeve of skin, and huge fleshy front fins.
    loft = (prof(.045, .078, .108, .136, .146, .136, .106, .07, .044, .03, .022), prof(.03, .052, .078, .104, .13, .142, .126, .094, .064, .045, .036), prof(.05, .068, .084, .094, .096, .09, .078, .062, .047, .037, .032), [(0, -.02), (.12, -.012), (.3, 0), (1, 0)]); span = (.485, -.34)
    fins = {1: [paddle((.115, .2, -.05), (.84, -.52, -.13), .17, .06, .105, .011, (.45, .85, .25), .5)], 2: [crest(loft, span, .19, -.3, [(0, .02), (.08, .042), (.4, .045), (.7, .042), (.9, .05), (1, .015)], .35, .013, spines=13, notch=.6, soft=.8)], 3: [crest(loft, span, -.1, -.29, [(0, .015), (.3, .035), (.8, .04), (1, .012)], .5, .009, True)], 4: [fan(-.31, 0, .033, -.5, .07, .011, .45)], 8: [paddle((.05, .15, -.085), (.6, -.72, -.2), .11, .02, .028, .006, (.5, .8, 0), .3)]}
    warts = lambda p: np.maximum(sstep(.42, .1, cells(warp(p, 9, .02), 24, 5)), .55 * sstep(.4, .1, cells(p, 52, 8)))
    def relief(p, n): return .013 * warts(p) + .012 * (fbm(p, 11, 3, 4) - .5) + .004 * (fbm(p, 60, 6, 2) - .5)
    def colour(s):
        y, z, p = s.y, s.z, s.p; q = warp(p, 8, .05); a, b_ = fbm(q, 7, 2), fbm(q, 9, 12); c = mix(flat(p, '#6b5844'), hexc('#4a3b30'), fbm(p, 13, 3)); c = over(c, '#8f5660', .8 * sstep(.52, .6, a)); c = over(c, '#b0793e', .75 * sstep(.56, .62, b_)); c = over(c, '#c9bfae', .75 * sstep(.58, .66, fbm(q, 12, 22))); c = over(c, '#4f5a3e', .6 * sstep(.56, .64, fbm(q, 10, 32))); c = over(c, '#d8cbb4', .5 * warts(p) * sstep(.45, .6, fbm(p, 20, 7))); c = over(c, '#231a15', .6 * sstep(.25, .0, warts(p)) * sstep(.45, .6, fbm(p, 30, 9))); fin = 1 - s.body; c = over(c, '#3b2c24', .5 * fin * (1 - s.ray)); edge = np.maximum(s.fin(1), s.fin(4)) * s.k.v; c = over(c, '#d9a15c', .7 * line(edge - .86, .07)); c = over(c, '#2c1d18', .6 * line(edge - .7, .08)); s.iris = '#a5803c'; return c
    flaps = np.random.default_rng(3)
    def extra(body):
        out = []; W, U, D, C = loft; at = lambda y: np.array([(.485 - y) / .825])
        for _ in range(54):
            y = flaps.uniform(-.2, .47); a = flaps.uniform(-1.9, 1.9); w, u, d, c = (float(curve(f, at(y))[0]) for f in (W, U, D, C)); h = u if np.cos(a) > 0 else d; r = V(np.sin(a) * w, y, c + np.cos(a) * h); n = V(np.sin(a) / w, 0, np.cos(a) / h); n /= np.linalg.norm(n); g = flaps.normal(0, .4, 3); l = flaps.uniform(.014, .028); out.append(cone(6, r - n * .004, r + n * (l + .006) + g * l, .006, .9, bend=tuple(g * .004), nu=7, nv=5))
        return out
    return reef_fish(name, loft, span, fins, (.345, .112, .0125), [(.52, .028), (.492, .012), (.468, -.016), (.45, -.038)], colour, ((.12, .2, -.05), (0, .12, 1)), lumps=[((.062, .345, .1), (.028, .032, .03), .016, dict(mirror=True)), ((0, .475, .02), (.06, .018, .014), .012, {}), ((0, .48, -.012), (.066, .02, .018), .014, {}), ((.085, .4, .03), (.03, .04, .035), .02, dict(mirror=True))], power=2.2, rays={1: 11, 2: 1, 3: 6, 4: 9, 8: 5}, voxel=.0025, face=BARE, extra=extra, gloss=.72, relief=relief, motion=(.12, .25), thinner=(6,))


# --- eels -----------------------------------------------------------------------------------------------
def eel(name, loft, voxel, eye, lips, colour, fins, clay=None, extra=None, folds=None, power=2.1, gloss=.33, front=.44):
    """An eel: one long body whose fins run along it as a low edge. Its swimming bend is made in the game."""
    W, U, D, C = loft; span = (.5, -.5); S_ = lambda y: np.clip(.5 - y, 0, 1); wide = max(w for _, w in W) + .012; tall = max(u for _, u in U) + .03
    m = Clay((-wide, -.515, -tall), (wide, .515, tall), voxel); m.loft(span, W, U, D, C, power)
    if clay: clay(m)
    body = m.mesh(name); fuse(body, [b for n, f in fins.items() for st, kw in f for b in blade('fin', n + .25, st, **kw)], voxel * 3, 8); lip = line_to(smooth(lips, 20)); ends = lips[-1][0]; nm = lambda p: sstep(ends - .002, ends + .001, p[:, 1])
    push(body, lambda p, n, o: (o[:, 0] < .5) * (-.0016 * np.exp(-(lip(p) / .0013)**2) * nm(p) + (folds(p, n) if folds else 0))); ex = skin(body, eye[0], eye[1], .003); r = eye[2]; bits = [body] + [orb(5, (sg * (ex - r * .35), eye[0], eye[1]), (r * .62, r, r)) for sg in (1, -1)] + (extra(body) if extra else [])
    def paint(k):
        p = k.p; s = type('S', (), {})(); s.p, s.k = p, k; s.sym = p * [1, 1, 1]; s.sym[:, 0] = np.abs(p[:, 0]); s.x, s.y, s.z = s.sym.T; s.body = (k.part < .03) * 1.; s.s = S_(s.y); s.up = (s.z - curve(C, s.s)) / np.where(s.z > curve(C, s.s), curve(U, s.s), curve(D, s.s)); s.fin = lambda i: (np.abs(k.part - i - .25) < .3) * 1.; s.mouth = lip(p); s.iris = '#a58a4a'; c = colour(s); c = over(c, '#120d0a', .9 * s.body * nm(p) * sstep(.0014, .0005, lip(p))); q = np.hypot(s.y - eye[0], s.z - eye[1]); c = over(c, '#15110e', .6 * s.body * sstep(r * 1.3, r * 1.05, q)); e = k.of(5); ec = mix(flat(p, '#050507'), hexc(s.iris), sstep(.16, .2, k.u)); ec = over(ec, '#120e0c', sstep(.36, .44, k.u)); c = put(c, ec, e); ray = (1 - s.body) * np.abs(np.sin(k.v * PI * 90))**2 * (k.part < 4); return c, .0006 * (fbm(p, 150, 3) - .5) * (1 - e) + .0006 * ray, (gloss + .1 * fbm(p, 26, 7)) * (1 - e) + .08 * e
    return finish(name, join(bits), paint, detail=lambda p: .9 * sstep(front - .02, front, p[:, 1]))


@life('giant-moray')
def _(name):
    # Gymnothorax javanicus: the heaviest moray, as thick as a leg, with a high domed head, a small pale eye far forward, a round black gill hole, dark freckles on the head that grow into leopard blotches along the body, and one fin from the head to the tail.
    loft = ([(0, .006), (.008, .0125), (.025, .018), (.05, .0225), (.08, .027), (.12, .03), (.17, .0305), (.3, .029), (.5, .025), (.7, .0185), (.88, .01), (.97, .004), (1, .002)], [(0, .0055), (.008, .0115), (.025, .0165), (.045, .024), (.075, .037), (.11, .0445), (.16, .0455), (.3, .042), (.5, .037), (.7, .029), (.88, .018), (.97, .008), (1, .003)], [(0, .0065), (.008, .0125), (.025, .018), (.05, .022), (.08, .028), (.12, .0345), (.17, .0375), (.3, .038), (.5, .034), (.7, .027), (.88, .017), (.97, .008), (1, .003)], [(0, -.006), (.06, -.003), (.15, 0), (1, 0)]); span = (.5, -.5)
    fins = {2: [crest(loft, span, .375, -.498, [(0, .004), (.06, .013), (.5, .016), (.9, .014), (1, .006)], .8, .004)], 3: [crest(loft, span, -.02, -.498, [(0, .003), (.1, .009), (.6, .012), (.9, .012), (1, .006)], .8, .004, True)]}
    def clay(m): m.ball((.0045, .5005, .0035), (.0016, .004, .0016), .002, mirror=True); m.ball((.0165, .36, -.006), (.02, .0055, .0045), .004, cut=True, mirror=True); m.ball((.012, .452, .0135), (.006, .009, .006), .006, mirror=True)
    def folds(p, n): a = sstep(.33, .36, p[:, 1]) * sstep(.44, .41, p[:, 1]) * sstep(.01, -.01, p[:, 2]); return .0009 * a * np.sin(p[:, 1] * 620 + 8 * fbm(p, 22, 3)) + .001 * (fbm(p, 24, 5) - .5)
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#9a7a4c'), hexc('#6e5230'), sstep(-.5, .8, s.up + .5 * (fbm(p, 12, 2) - .5))); c = over(c, '#8a8a58', .3 * sstep(.45, .65, fbm(p, 9, 8))); big = sstep(.43, .2, y); q = warp(s.sym, 34, .006); e, own = scales(q, .024, 5, .9); blot = sstep(.16, .28, e + .12 * (fbm(p, 60, 4) - .5)) * (own > .12); c = over(c, '#2b1d12', .82 * blot * big); fr = sstep(.42, .28, cells(s.sym, 150, 7)) * sstep(.45, .55, fbm(p, 30, 17) + .15); c = over(c, '#3a2818', .7 * fr * (1 - .7 * big) * sstep(-.9, -.3, s.up)); c = over(c, '#b99a66', .35 * sstep(.44, .48, y)); hole = np.hypot((y - .36) / .0115, (z + .006) / .0095); c = over(c, '#0f0a07', .95 * sstep(1.15, .7, hole)); c = over(c, '#2b1d12', .5 * sstep(1.9, 1, hole)); c = over(c, '#c9a566', .6 * (1 - s.body) * sstep(.82, .98, s.k.u) * (s.k.part < 4)); s.iris = '#b9b4a0'; return c
    return eel(name, loft, .00135, (.4615, .0105, .0046), [(.502, -.0075), (.485, -.0085), (.46, -.0095), (.436, -.0075), (.428, -.006)], colour, fins, clay, folds=folds)


@life('ribbon-eel')
def _(name):
    # Rhinomuraena quaesita, an adult male: as thin as a ribbon, bright blue with a yellow snout and a yellow fin along its back, an open mouth, nostrils that spread into two leaves, and small threads under its chin.
    loft = ([(0, .002), (.004, .0032), (.015, .0042), (.03, .0052), (.045, .0064), (.07, .0078), (.12, .0085), (.3, .0088), (.6, .0078), (.85, .0052), (1, .0012)], [(0, .0018), (.004, .003), (.015, .0042), (.03, .0058), (.045, .0078), (.07, .0108), (.12, .0128), (.3, .0135), (.6, .0125), (.85, .0095), (1, .002)], [(0, .0016), (.004, .0026), (.015, .0032), (.03, .004), (.045, .0068), (.07, .0115), (.12, .0136), (.3, .0138), (.6, .0125), (.85, .0095), (1, .002)], [(0, .0065), (.02, .0055), (.045, .002), (.08, 0), (1, 0)]); span = (.5, -.5)
    fins = {2: [crest(loft, span, .42, -.499, [(0, .002), (.05, .0075), (.5, .0085), (.95, .0065), (1, .002)], .8, .0018)], 3: [crest(loft, span, .3, -.499, [(0, .001), (.05, .003), (.6, .0045), (.95, .0045), (1, .002)], .8, .0018, True)]}
    def clay(m): m.limb([(0, .455, -.0035), (0, .472, -.0095), (0, .488, -.0165), (0, .496, -.0195)], [.0062, .0043, .0032, .0024], .004, (1.05, 1, .8)); m.limb([(.0024, .497, .0075), (.0034, .503, .0095)], [.0016, .0015], .0012, mirror=True)
    def extra(body):
        out = []
        for sg in (1, -1):
            rows = [(0, V(sg * .0032, .501, .0102), V(sg * .0032, .5015, .0084), .0012), (.35, V(sg * .0052, .5085, .0165), V(sg * .0068, .5125, .0095), .0009), (.75, V(sg * .0075, .514, .0225), V(sg * .0118, .5225, .0115), .0007), (1, V(sg * .0098, .519, .0225), V(sg * .0125, .5235, .0155), .0005)]; out += blade('leaf', 6, rows, tip=.35, nu=22, nv=16)
        for x, a in ((-.0016, -.3), (0, 0), (.0016, .3)): out.append(tube(6, [(x, .4965, -.021), (x * 1.6, .5005, -.0245), (x * 2.6, .5025, -.029)], [.0008, .0006, .0003], 6, 7))
        return out
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(flat(p, '#1f55d8'), hexc('#2f86ea'), sstep(.6, -.8, s.up + .3 * (fbm(p, 20, 2) - .5))); ln = np.abs((s.up * 4.2 + .5 * (fbm(p * [1, .25, 1], 26, 4) - .5)) % 1 - .5) * 2; c = over(c, '#133a9c', .55 * sstep(.55, .8, ln) * (np.abs(s.up) < 1)); snout = sstep(.43, .456, y + .25 * (z * .6)); g = mix(flat(p, '#f2c414'), hexc('#ffe14a'), fbm(p, 60, 3)); c = put(c, g, snout); roof = s.body * sstep(.454, .462, y) * sstep(.0062, .003, np.abs(z + .0022 + .32 * (y - .46) * 1.)) * (s.x < .0036); c = over(c, '#e8b8a8', .75 * roof); c = over(c, '#15151c', .9 * s.fin(3)); c = over(c, '#eef3f6', .9 * s.fin(3) * sstep(.75, .9, s.k.u)); c = put(c, g, s.fin(2)); c = over(c, '#f6f2e0', .6 * s.fin(2) * sstep(.88, .97, s.k.u)); hole = np.hypot(y - .398, (z + .003) * 1.1); c = over(c, '#101a4a', .9 * sstep(.0032, .002, hole)); c = put(c, over(g, '#f5f2dc', .5 * sstep(.5, 1, s.k.v)), s.k.of(6)); s.iris = '#f4c81a'; return c
    return eel(name, loft, .0007, (.4685, .0078, .0031), [(.4612, -.001), (.4605, -.0012), (.46, -.0014)], colour, fins, clay, extra, power=2., front=.45)

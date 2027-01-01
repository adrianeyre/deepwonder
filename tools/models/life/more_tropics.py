"""More Creatures (#377) for Bimini, the deep western Atlantic and the Mid-Atlantic Ridge. S maps each model to the function that makes it, and
UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, moves
from life.mangrove import Shark, Swim, bony, flat, grain, shark, web

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


@life('caribbean-reef-shark')
def _():
    # Carcharhinus perezi: stout but sleek, with a short, broad, blunt snout, a round eye, long narrow front fins, and a low ridge along the back between
    # the two fins. Bronze grey above, white below with a faint pale band along the side, and dusky edges under the fins.
    top = [(0, .001), (.006, .011), (.025, .0225), (.06, .037), (.11, .054), (.18, .073), (.27, .087), (.35, .087), (.46, .074), (.58, .052), (.68, .033), (.75, .023), (.8, .021)]
    bot = [(0, -.007), (.006, -.014), (.025, -.0225), (.06, -.0365), (.11, -.0545), (.18, -.069), (.28, -.077), (.4, -.074), (.52, -.058), (.63, -.036), (.72, -.02), (.8, -.0135)]
    F = Shark(top, bot, [(0, .009), (.006, .025), (.025, .0415), (.06, .0545), (.11, .0645), (.2, .0735), (.3, .0745), (.42, .066), (.55, .046), (.67, .025), (.75, .0145), (.8, .0105)], .8, 2.1)
    F.upright([(0, .295), (.15, .315), (.4, .348), (.7, .383), (.9, .407), (1, .424)], [(0, .438), (.1, .442), (.25, .424), (.5, .419), (.75, .426), (.9, .434), (1, .437)], .108, thick=.0105)
    F.upright([(0, .632), (.5, .655), (1, .684)], [(0, .69), (.12, .703), (.4, .687), (1, .694)], .034, thick=.006); F.upright([(0, .628), (.5, .652), (1, .68)], [(0, .688), (.12, .698), (.4, .684), (1, .692)], .04, sign=-1, thick=.0065)
    F.blade((0, 0, .066), (0, 0, .0685), [(0, .5 - .42), (1, .5 - .43)], [(0, .5 - .47), (1, .5 - .46)], .0025, tag='ridge', edge=.002); k = np.linspace(.42, .64, 40); F.slab(np.stack([0 * k, .5 - k, curve(top, k) - .0008], -1), (1, 0, 0), (0, 0, 1), np.full(40, .0026), np.full(40, .0032), 'ridge')
    F.upright([(0, .748), (.2, .788), (.45, .846), (.7, .909), (.88, .957), (1, .99)], [(0, .85), (.1, .877), (.25, .9), (.5, .937), (.74, .973), (.8, .987), (.86, .987), (1, 1.)], .192, z=.004, thick=.0105); F.upright([(0, .748), (.4, .782), (.8, .822), (1, .85)], [(0, .828), (.15, .848), (.4, .846), (.8, .855), (1, .86)], .115, z=.004, sign=-1, thick=.0095)
    F.paired(.235, -.05, (.84, -.54), .2, [(0, .205), (.2, .222), (.5, .262), (.8, .315), (.94, .35), (1, .37)], [(0, .302), (.1, .315), (.25, .31), (.55, .33), (.85, .364), (1, .382)], .0108); F.paired(.52, -.042, (.6, -.8), .056, [(0, .492), (.5, .515), (1, .546)], [(0, .552), (.2, .567), (.5, .553), (1, .558)], .007)
    F.look(.071, .0035, .0084, '#77735c', .62, out=.3, rim='#2b2a26')
    def tips(p, n, s, v, k, c):
        x = np.abs(p[..., 0]); z = p[..., 2]; under = (1 - sstep(-.3, .1, n[..., 2])); wing = sstep(.1, .17, x)
        band = np.exp(-((v + .2 - .1 * np.sin((s - .3) * 7)) / .11)**2) * sstep(.33, .42, s) * (1 - sstep(.62, .7, s)) * (x < .09); c = mix(c, hexc('#b9b4a6'), band * .5 * k); c = mix(c, hexc('#8f8b80'), np.exp(-((v + .33 - .1 * np.sin((s - .3) * 7)) / .07)**2) * sstep(.36, .46, s) * (1 - sstep(.62, .7, s)) * (x < .09) * .4)
        d = np.maximum.reduce([wing * under * .85, sstep(.15, .2, x) * .55, sstep(.05, .1, -z - .035) * (s > .8) * .8, sstep(.95, 1., s) * .5, sstep(.045, .075, -z) * (s > .62) * (s < .72) * .8, sstep(.06, .085, -z) * (s > .5) * (s < .58) * .5, sstep(.13, .19, z) * (s < .5) * .35]); return mix(c, hexc('#3a3a36'), np.clip(d, 0, 1) * .75)
    return shark('caribbean-reef-shark', F, '#625d53', '#e9e6dd', (.172, .0125, -.4, .24, 5), (.05, 11., .043, -.0105), line=-.1, soft=.2, tips=tips, voxel=.0031, teeth=120, nose=[(.0225, .0265, .003, .0075)], mottle=.1)


@life('nassau-grouper')
def _():
    # Epinephelus striatus: a strong body with a big mouth and thick lips, five dark bars with uneven edges, a dark band through the eye, a mark like a
    # tuning fork on the forehead, white spots on the cheek, and always a black saddle in front of the tail.
    top = [(0, -.018), (.008, -.006), (.04, .02), (.09, .056), (.15, .093), (.22, .127), (.31, .152), (.42, .152), (.54, .13), (.66, .091), (.75, .064), (.81, .057), (.835, .058)]
    bot = [(0, -.032), (.008, -.046), (.04, -.07), (.09, -.096), (.16, -.122), (.26, -.144), (.4, -.15), (.53, -.134), (.65, -.096), (.74, -.065), (.81, -.053), (.835, -.053)]
    F = Swim(top, bot, [(0, .012), (.01, .025), (.04, .042), (.1, .063), (.19, .08), (.3, .084), (.44, .076), (.58, .057), (.72, .032), (.835, .0145)], .835, power=2.05)
    F.look(.135, .046, .0222, '#8a5128', .54, rim='#2c1b10', spot='#b98a45', out=.36)
    soft = web('#a5855c', '#7b6140', '#cdb894', 15, .93, dark=.4); pale = web('#b08d62', '#a98a64', None, 15, dark=.4)
    def sail(p, a, b): c = web('#8b6d48', '#a98c63', None, 27, dark=.34)(p, a, b); m = sstep(.42, .58, fbm(p, 15, 9) + .12 * np.sin(a * 32)); c = mix(c, hexc('#d9cba6'), m * .55); c = mix(c, hexc('#4f3620'), sstep(.1, .5, np.cos((a * 4.9 - .6) * 2 * PI) + (fbm(p, 14, 2) - .5) * 2) * .7); return mix(c, hexc('#c9a24a'), sstep(.88, .97, b) * (a < .6) * .8)
    F.median(.285, .765, [(0, .02), (.06, .05), (.14, .07), (.3, .066), (.5, .05), (.6, .05), (.72, .074), (.88, .076), (1, .034)], [(0, .012), (.15, .03), (.5, .034), (.65, .038), (.85, .07), (1, .066)], sail, spines=(.56, 11, .38), nb=8)
    F.median(.6, .745, [(0, .012), (.12, .04), (.35, .075), (.65, .082), (1, .032)], [(0, .012), (.3, .046), (.7, .082), (1, .066)], soft, -1, spines=(.24, 3, .3))
    F.tail([(0, (.1, .088)), (.07, (.128, .1)), (.25, (.155, .062)), (.5, (.165, 0)), (.75, (.155, -.062)), (.93, (.128, -.097)), (1, (.1, -.085))], lambda p, a, b: mix(web('#9a7c54', '#7f6442', None, 17, dark=.36)(p, a, b), hexc('#d8c9a2'), (1 - sstep(.2, .32, cells(p, 26, 5))) * .6), arch=.0)
    F.pair(.282, -.022, .062, [(0, (.05, .1, .03)), (.18, (.068, .135, .005)), (.45, (.07, .142, -.045)), (.75, (.05, .105, -.085)), (1, (.016, .03, -.06))], pale, nb=8, bow=.006); F.pair(.315, -.137, .01, [(0, (.03, .08, -.05)), (.25, (.032, .105, -.048)), (.7, (.018, .08, -.02)), (1, (.004, .04, -.006))], soft)
    # The heavy lower jaw, and two thick lips.
    k = np.linspace(0, 1, 34); F.slab(np.stack([0 * k, .505 - .125 * k, -.046 - .036 * k], -1), (1, 0, 0), (0, 0, 1), curve([(0, .012), (.1, .026), (.4, .041), (1, .054)], k), curve([(0, .012), (.3, .019), (1, .027)], k), 'lip')
    a = np.linspace(-1, 1, 60); q = np.abs(a); y = .499 - .085 * q**2.; w = curve([(0, 0), (.25, .019), (.5, .034), (.8, .049), (1, .056)], q) * np.sign(a)
    for z, r, n in ((-.0285, .0078, 'upper'), (-.0425, .0082, 'lower')): path = np.stack([w, y + (.005 if n == 'lower' else 0), z - .026 * q**1.5 * (1 if n == 'upper' else .8)], -1); F.loft(path[::2], [(0, r * .55), (.2, r * .85), (.5, r), (.8, r * .85), (1, r * .55)], tag=n, nv=60, nu=14)
    def coat(p, s, v, z, e, y, body):
        x = np.abs(p[..., 0]); n = fbm(p, 9, 2) - .5; f = fbm(p, 34, 7) - .5; c = mix(flat(p, '#cdc19c'), hexc('#a3936a'), sstep(.2, .95, v + n)); c = mix(c, hexc('#e9e0c8'), sstep(-.35, -.9, v))
        dark = np.zeros(s.shape); m = fbm(p, 15, 21) - .5; u = s + .05 * n + .038 * m + .016 * f
        for at, w, lean, low in ((.3, .021, -.075, -.5), (.405, .024, -.045, -.72), (.51, .023, -.02, -.8), (.615, .021, -.008, -.9), (.722, .019, .0, -1.)):  # the bars of the body, which fork and break up low down
            d = np.abs(u - at - lean * (v - .3) * .5) / (w * (1.12 + 2.4 * (fbm(p * np.array([1, .4, 1]), 8, int(at * 1000)) - .5) + 1.1 * f)); dark = np.maximum(dark, (1 - sstep(.88, 1.06, d)) * sstep(low - .2, low + .25, v + n * 1.3 + f * 1.5))
        # On the head: the band from the lips through the eye to the nape, and the fork over the forehead.
        line = .046 + curve([(0, -.05), (.07, -.022), (.135, 0), (.2, .03), (.26, .068), (.3, .1)], s); d = np.abs(z - line + .008 * n + .012 * f) / curve([(0, .008), (.06, .014), (.135, .021), (.2, .019), (.3, .017)], s); dark = np.maximum(dark, (1 - sstep(.86, 1.08, d)) * (s < .295))
        ridge = x - curve([(.03, .004), (.09, .005), (.15, .018), (.24, .027), (.34, .034)], s); top_ = sstep(.45, .62, v); dark = np.maximum(dark, (1 - sstep(.0075, .0105, np.abs(ridge + .003 * f * 4))) * top_ * (s > .035) * (s < .3)); dark = np.maximum(dark, (1 - sstep(.006, .009, x + .005 * f)) * (s < .115) * (s > .03) * (z > 0))
        cheek = (1 - sstep(.27, .31, s)) * sstep(.0, -.35, v - .1); dark = np.maximum(dark, cheek * .8 * sstep(.28, .5, fbm(p, 12, 4) + .12))
        brown = mix(flat(p, '#4b321d'), hexc('#664828'), sstep(.3, .7, fbm(p, 20, 8))); brown = mix(brown, hexc('#8a4f38'), (1 - sstep(.06, .17, s)) * .45); c = mix(c, brown, dark * .95); c = c * (.86 + .2 * sstep(0, .3, e) * body + .16 * (1 - body))[..., None]
        sp = cells(p, 34, 11); c = mix(c, hexc('#f3ecd8'), (1 - sstep(.24, .34, sp + .4 * f)) * sstep(.3, -.1, v) * (1 - sstep(.3, .37, s)) * .92)
        c = mix(c, hexc('#a9675a'), (1 - sstep(.0, .075, s)) * sstep(.02, -.03, z) * .55)  # pink lips
        dots = np.hypot(s - .135, z - .046) / .0222; ang = np.arctan2(z - .046, s - .135); c = mix(c, hexc('#1a1310'), (1 - sstep(.3, .5, np.hypot((dots - 1.45) * 2.6, ((ang * 1.6) % 1 - .5) * 1.9))) * (ang > -3) * (ang < .2) * .85)
        q = np.hypot((s - .782) / .027, np.minimum(v - 1., 0) / .95); return mix(c, hexc('#0d0b0b'), (1 - sstep(.84, 1., q + f * .5))) * grain(p, .1)
    return bony('nassau-grouper', F, coat, .268, (62, 40), mouth=([(-.006, -.0355), (.03, -.0385), (.06, -.046), (.092, -.0565)], .0034), bulge=.034, bump=.42, rough=.45, head=.7)


@life('queen-angelfish')
def _():
    # Holacanthus ciliaris: a tall, flat body with blue-green scales edged in gold, a yellow face with blue lips, a dark crown with a bright blue ring, and
    # fins on its back and belly that trail behind it to long points.
    top = [(0, .012), (.01, .032), (.035, .068), (.07, .112), (.12, .166), (.19, .218), (.28, .25), (.4, .258), (.52, .236), (.63, .18), (.71, .118), (.76, .083), (.8, .077)]
    bot = [(0, -.006), (.01, -.027), (.035, -.056), (.07, -.09), (.13, -.142), (.21, -.192), (.31, -.226), (.43, -.234), (.55, -.204), (.65, -.15), (.72, -.1), (.76, -.077), (.8, -.073)]
    F = Swim(top, bot, [(0, .011), (.012, .022), (.05, .039), (.11, .056), (.2, .07), (.33, .076), (.48, .068), (.63, .045), (.74, .024), (.8, .013)], .8, power=1.8)
    F.look(.118, .072, .0232, '#d8a52c', .5, rim='#1c3f78', spot='#f3cf5a', out=.34)
    def trail(p, a, b):
        c = web('#1f7f9c', '#4a8f80', None, 30, dark=.34)(p, a, b); c = mix(c, hexc('#cf7420') * (.84 + .24 * np.abs(np.sin(a * 30 * PI))**.5)[..., None], sstep(.35, .78, b + (a - .5) * .35) * .85); c = mix(c, hexc('#e8c04a'), sstep(.84, .97, a) * (1 - sstep(.5, .9, b)) * .0); c = mix(c, hexc('#1f86e6'), np.maximum(sstep(.91, .945, b), sstep(.955, .975, a)))
        return mix(c, hexc('#12307a'), sstep(.985, .998, b) * .6)
    F.median(.205, .765, [(0, .012), (.1, .032), (.35, .056), (.6, .078), (.76, .118), (.86, .165), (.91, .172), (.95, .09), (1, .018)], [(0, .012), (.3, .04), (.6, .085), (.76, .165), (.86, .285), (.91, .33), (.95, .17), (1, .05)], trail, spines=(.5, 14, .2), nb=10, na=110)
    F.median(.47, .765, [(0, .012), (.1, .035), (.35, .066), (.6, .1), (.74, .145), (.84, .172), (.9, .165), (.95, .085), (1, .018)], [(0, .012), (.3, .05), (.6, .13), (.74, .22), (.84, .3), (.9, .305), (.95, .165), (1, .05)], trail, -1, spines=(.16, 3, .25), nb=10, na=64)
    gold = web('#f2c418', '#ffd93a', None, 17, dark=.2); F.tail([(0, (.14, .115)), (.06, (.17, .118)), (.25, (.196, .06)), (.5, (.2, 0)), (.75, (.196, -.06)), (.94, (.17, -.115)), (1, (.14, -.112))], lambda p, a, b: mix(gold(p, a, b), hexc('#f49a1e'), sstep(.8, .99, b) * .35))
    F.pair(.285, .0, .05, [(0, (.05, .1, .04)), (.2, (.06, .135, .015)), (.5, (.06, .125, -.035)), (.8, (.04, .08, -.07)), (1, (.016, .03, -.05))], lambda p, a, b: mix(mix(gold(p, a, b), hexc('#2f7fd8'), 1 - sstep(.1, .3, b)), hexc('#f8e27a'), sstep(.75, .95, b) * .5), nb=8); F.pair(.3, -.19, .008, [(0, (.02, .13, -.075)), (.2, (.022, .155, -.06)), (.6, (.014, .1, -.02)), (1, (.004, .05, .004))], gold)
    F.ball((0, .4945, -.0055), (.0165, .0135, .0095), tag='lips'); F.ball((0, .493, .0145), (.0155, .0135, .0095), tag='lips')
    for sg in (1, -1): a = F.side(.243, -.062, sg, .007); F.hard.tube([a, a + [sg * .009, -.022, -.003], a + [sg * .01, -.05, -.005]], [(0, .0046), (.5, .0036), (1, .0006)], plain('#2c8fe6'), nu=8, nv=10, share=.01)  # the spine on each cheek
    def coat(p, s, v, z, e, y, body):
        x = np.abs(p[..., 0]); n = fbm(p, 6, 2) - .5; blue = mix(flat(p, '#136fb8'), hexc('#1f8084'), sstep(-.3, .55, v + n * .5)); blue = mix(blue, hexc('#1f6fc4'), sstep(-.35, -.95, v + n * .3)); rim = mix(flat(p, '#dcc03c'), hexc('#d08a2e'), sstep(.2, .95, v + n * .4) * .8); rim = mix(rim, hexc('#8fc6c0'), sstep(-.5, -.95, v) * .7)
        c = mix(blue, rim, (1 - sstep(.13, .3, e)) * body * .92); c = mix(c, blue * .72, sstep(.35, .8, e) * body * .35)
        face = mix(flat(p, '#b9b92c'), hexc('#3f8f86'), sstep(.1, .85, v + n * .5)); face = mix(face, hexc('#2f84cf'), sstep(-.28, -.62, v + n * .25)); face = mix(face, hexc('#e6cf38'), np.exp(-(np.hypot(s - .15, z - .005) / .05)**2) * .8); face = mix(face, hexc('#3b6fc0'), np.exp(-(np.hypot(s - .118, z - .072) / .032)**4) * .4)
        head = 1 - sstep(.222, .236, s - .05 * np.maximum(v, 0) + .02 * (v + .1)**2); c = mix(c, face, head); c = mix(c, hexc('#2b7fd6'), (1 - sstep(.028, .05, s)) * .95); g = F.cover(s, v, .262, .034, -.1); c = mix(c, hexc('#1f86ea'), np.exp(-(g / .0062)**2) * sstep(-.8, -.6, v) * (1 - sstep(.35, .6, v)) * .95)
        pre = F.cover(s, v, .2, .03, -.25); c = mix(c, hexc('#2b8ae4'), np.exp(-(pre / .0036)**2) * sstep(-.75, -.6, v) * (1 - sstep(-.1, .1, v)) * .9); c = mix(c, hexc('#1b5fc4'), (1 - sstep(.7, 1., np.hypot((s - .29) / .024, (z + .022) / .04))) * .95); c = mix(c, hexc('#e4c83a'), np.exp(-(np.hypot((s - .285) / .035, (z + .11) / .03))**2) * .6)
        q = np.hypot(np.hypot(s - .176, z - .211), x * .9) / .037; q = q + n * .1; sp = cells(p, 95, 4); c = mix(c, hexc('#14246a'), 1 - sstep(.86, .96, q)); c = mix(c, hexc('#2f9df2'), (1 - sstep(.3, .42, sp)) * (1 - sstep(.7, .8, q)) * .95); return mix(c, hexc('#2c9bf4'), np.exp(-((q - 1.) / .13)**2)) * grain(p, .02)
    return bony('queen-angelfish', F, coat, .262, (42, 33), mouth=([(-.006, .0045), (.014, .003), (.026, -.002)], .003), bulge=.034, mid=-.1, bump=.32, rough=.42)


def net(p, F, seeds):
    """How far each point is from the nearest line of a net: the edges between cells round the seeds, which lie at (how far along, how far down from the
    ridge of the back, to the right or, below 0, to the left). Also gives how small the cells are there."""
    s = .5 - p[:, 1]; c = np.clip(s, 0, F.end); a, b, w = (curve(t, c) for t in (F.top, F.bot, F.wide)); h = (a - b) / 2; x, z = np.abs(p[:, 0]), p[:, 2]; r = (h + w) / 2
    u = np.arctan2(x / np.maximum(w, 1e-4), (z - (a + b) / 2) / np.maximum(h, 1e-4)) * r; u = np.where(z > a, np.maximum(z - a, 0), u) + np.maximum(x - w, 0) * (x > w + .002); q = np.stack([s, u * np.where(p[:, 0] < 0, -1, 1)], -1) + (np.stack([fbm(p, 13, 3), fbm(p, 13, 8)], -1) - .5) * .03 + (np.stack([fbm(p, 45, 3), fbm(p, 45, 8)], -1) - .5) * .014
    edge = np.full(len(p), 9.); size = edge.copy()
    for i in range(0, len(p), 60000):
        k = slice(i, i + 60000); d = np.linalg.norm(q[k][:, None] - seeds[None, :, :2], axis=-1); o = np.argpartition(d, 5, 1)[:, :6]; dd = np.take_along_axis(d, o, 1); j = np.argsort(dd, 1); o = np.take_along_axis(o, j, 1); dd = np.take_along_axis(dd, j, 1); P = seeds[o]
        e = (dd[:, 1:]**2 - dd[:, :1]**2) / (2 * np.linalg.norm(P[:, 1:, :2] - P[:, :1, :2], axis=-1) + 1e-6); size[k] = P[:, 0, 2]; soft = .09 * size[k][:, None]; edge[k] = (-soft * np.log(np.exp(-e / soft).sum(1, keepdims=True)))[:, 0]  # the corners are round
    return edge, size, s, u, r


@life('chain-catshark')
def _():
    # Scyliorhinus retifer: a small, slender shark with a flat, blunt head, cat-like eyes, and two small fins far back. Dark lines like the links of a chain
    # cover its sides: wide open loops, with knots of small links on the head, under each fin of the back and along the tail.
    top = [(0, .0), (.005, .0075), (.02, .0145), (.05, .0225), (.1, .034), (.17, .0435), (.26, .0485), (.36, .047), (.48, .039), (.6, .0295), (.72, .021), (.8, .0165), (.85, .0145)]
    bot = [(0, -.005), (.005, -.0095), (.02, -.0145), (.05, -.021), (.1, -.0315), (.17, -.0395), (.27, -.045), (.38, -.0435), (.5, -.034), (.62, -.0235), (.74, -.0155), (.85, -.0105)]
    F = Shark(top, bot, [(0, .008), (.005, .018), (.02, .031), (.05, .0435), (.09, .051), (.15, .0525), (.25, .0495), (.37, .044), (.5, .0335), (.62, .0225), (.74, .014), (.85, .0075)], .85, 2.05)
    F.upright([(0, .535), (.3, .555), (.65, .578), (.9, .596), (1, .606)], [(0, .603), (.12, .612), (.4, .608), (.75, .616), (.93, .619), (1, .615)], .046, thick=.0062); F.upright([(0, .702), (.3, .719), (.65, .737), (.9, .752), (1, .76)], [(0, .757), (.12, .766), (.4, .763), (.75, .769), (.93, .771), (1, .767)], .034, thick=.0055)
    F.upright([(0, .655), (.5, .678), (1, .71)], [(0, .715), (.2, .724), (.6, .72), (1, .722)], .027, sign=-1, thick=.005)
    # A low tail: a long upper blade with a notch near its tip, and a small lower lobe.
    F.blade((0, .5 - .815, .0015), (0, -.5, .026), [(0, .015), (.3, .018), (.7, .0165), (.92, .009), (1, -.004)], [(0, -.013), (.12, -.026), (.28, -.04), (.4, -.034), (.6, -.023), (.76, -.02), (.81, -.014), (.86, -.022), (.95, -.018), (1, -.006)], .0062, chord=(0, .12, .99), thin=.45)
    F.paired(.2, -.027, (.9, -.42), .098, [(0, .175), (.25, .19), (.6, .215), (.88, .244), (1, .262)], [(0, .258), (.15, .268), (.45, .272), (.8, .285), (.94, .286), (1, .276)], .0085); F.paired(.455, -.024, (.8, -.6), .042, [(0, .435), (.5, .455), (1, .482)], [(0, .502), (.3, .517), (.7, .51), (1, .497)], .006)
    F.look(.066, .0155, .0074, '#a9b268', .5, out=.3, wide=1.75, rim='#2f2a1e')
    for sg in (1, -1): F.ball((sg * .0155, .4835, -.0125), (.0075, .0075, .004), tag='nose')
    g = np.random.default_rng(12); P = []; knots = [(.12, .02, .036), (.27, .022, .045), (.42, .018, .04), (.572, .03, .036), (.735, .026, .032), (.85, .014, .026), (.945, .018, .026)]
    def put(c, r):  # no two cells lie on each other
        if all(math.hypot(c[0] - q[0], c[1] - q[1]) > .86 * (r + q[2]) for q in P): P.append((c[0], c[1], r))
    for s0, half, deep in knots:
        for _ in range(300): a, b = g.uniform(-1, 1), g.uniform(-1, 1); put((s0 + half * a * (1.15 - .5 * abs(b)), deep * b), g.uniform(.0062, .0095))
    for _ in range(4000): s0 = g.uniform(-.02, 1.03); put((s0, g.uniform(-.17, .17)), g.uniform(.026, .046) * (1 if s0 < .6 else .62))
    seeds = np.array(P)
    def extra(p, n, s, v, c):
        q = p.reshape(-1, 3); e, size, s, u, r = net(q, F, seeds); knot = 1 - sstep(.0095, .02, size); w = .0016 - .0001 * knot + .0034 * (fbm(q, 20, 6) - .42); fin = np.maximum(np.maximum(np.abs(q[:, 0]) - curve(F.wide, np.clip(s, 0, F.end)), 0), np.maximum(q[:, 2] - curve(F.top, np.clip(s, 0, F.end)), 0))
        low = 1 - sstep(1.75, 2.25, u / np.maximum(r, .004)) * (fin < .004); nose = sstep(.035, .075, s + .01 * fbm(q, 12, 3)); ink = (1 - sstep(w * .8, w * 1.25, e)) * low * nose * (1 - sstep(.03, .05, fin) * .9) * (1 - .97 * (np.abs(q[:, 0]) > curve(F.wide, np.clip(s, 0, F.end)) + .006)); shade = (1 - sstep(w, w * 4., e)) * low * nose * .22
        col = c.reshape(-1, 3); col = mix(col, hexc('#6e5436'), shade); col = mix(col, mix(flat(q, '#3a281b'), hexc('#1b1410'), knot), ink * .96); pale = sstep(.028, .04, fin) * (s > .5) + sstep(.075, .09, fin) * (s < .32); col = mix(col, hexc('#e2d8bd'), np.clip(pale, 0, 1) * .7)
        d = np.hypot((s - .088) / .0028, (q[:, 2] - .0135) / .002); return mix(col, hexc('#2a2018'), (1 - sstep(.5, 1, d)) * .8).reshape(c.shape)
    return shark('chain-catshark', F, '#775b3c', '#c9b996', (.152, .0092, -.35, .2, 5), (.036, 7., .031, -.009), line=-.5, soft=.3, extra=extra, nose=[(.018, .0155, .0022, .005)], voxel=.0029, rough=.55, mottle=.16)


@life('highfin-lizardfish')
def _():
    # Bathysaurus mollis: a long, pale fish that lies on the seabed. A flat head like a wedge, a mouth that runs far past the eye and is full of thin teeth,
    # a dark gill cover that shows through the skin, clear fins with many rays, and a small fatty fin near the tail.
    top = [(0, .0), (.008, .0075), (.03, .0175), (.06, .027), (.1, .0365), (.15, .0455), (.22, .053), (.32, .056), (.45, .049), (.6, .0365), (.74, .0255), (.83, .0215), (.87, .0215)]
    bot = [(0, -.012), (.008, -.0185), (.03, -.0255), (.07, -.034), (.12, -.0425), (.18, -.049), (.26, -.052), (.36, -.0505), (.5, -.041), (.64, -.0295), (.76, -.021), (.87, -.0175)]
    F = Swim(top, bot, [(0, .012), (.008, .021), (.03, .034), (.07, .046), (.12, .0535), (.2, .0555), (.3, .053), (.45, .043), (.6, .03), (.75, .018), (.87, .0085)], .87, power=2.15, nv=180)
    F.look(.071, .0165, .0112, '#3a3328', .62, rim='#10131a', spot='#9a7d32', out=.34)
    def thin(rays, back=.0): return lambda p, a, b: mix(web('#8f8c9c', '#a9a7b6', None, rays, dark=.55)(p, a, b), hexc('#b98c9c'), (1 - sstep(.0, .45, b)) * .5)
    F.median(.335, .525, [(0, .03), (.08, .075), (.2, .088), (.5, .062), (.85, .032), (1, .014)], [(0, .012), (.1, .03), (.4, .038), (1, .032)], thin(17), nb=7, edge=.0005, thick=.0026); F.median(.7, .722, [(0, .012), (.4, .024), (1, .012)], [(0, .014), (.5, .032), (1, .024)], thin(4), nb=5, na=12)
    F.median(.655, .755, [(0, .014), (.15, .042), (.5, .035), (1, .014)], [(0, .012), (.3, .026), (1, .024)], thin(11), -1, nb=6, na=24)
    F.tail([(0, (.1, .078)), (.05, (.13, .083)), (.2, (.092, .04)), (.5, (.055, 0)), (.8, (.092, -.036)), (.95, (.13, -.074)), (1, (.1, -.07))], thin(18), nb=8)
    F.pair(.222, -.012, .022, [(0, (.085, .03, .018)), (.2, (.105, .05, -.006)), (.6, (.09, .066, -.034)), (1, (.03, .03, -.022))], thin(14), nb=7, bow=-.006); F.pair(.375, -.034, .008, [(0, (.062, .01, -.034)), (.25, (.082, .035, -.04)), (.7, (.068, .066, -.036)), (1, (.02, .04, -.016))], thin(8), nb=7, tilt=.04)
    jaw = [(-.004, -.0065), (.03, -.0105), (.07, -.0165), (.11, -.0245), (.142, -.033)]; k = np.linspace(0, 1, 44); s = -.005 + .18 * k; hi = curve(jaw + [(.18, -.043)], s) - .0015; lo = curve(bot, np.maximum(s, 0)) - .0032 * (1 - k)**.5
    F.slab(np.stack([0 * k, .5 - s, (hi + lo) / 2], -1), (1, 0, 0), (0, 0, 1), curve([(0, .012), (.08, .0245), (.3, .0415), (.55, .05), (.8, .049), (1, .034)], k), np.maximum((hi - lo) / 2, .0012), 'jaw', power=2.3)
    for sg in (1, -1):
        for i in range(19):  # thin teeth, which lean back into the mouth
            s = .002 + .0068 * i; z = float(curve(jaw, np.array([s]))[0]); long = (.0066 if i % 3 else .0092) * (1 - .035 * i); a = F.side(s, z + .0015, sg, .0008); F.hard.tube([a, a + [sg * .0006, -.0008, -long * .9]], [(0, .0011), (1, .0002)], plain('#f4f0ea'), nu=5, nv=4, share=.002); b = F.side(s + .0034, z - .002, sg, -.0006); F.hard.tube([b, b + [0, -.0008, long * .8]], [(0, .001), (1, .0002)], plain('#f4f0ea'), nu=5, nv=4, share=.002)
    def coat(p, s, v, z, e, y, body):
        m = fbm(p, 10, 2) - .5; c = mix(flat(p, '#cfc8d2'), hexc('#aba7ba'), sstep(.1, .95, v + m * .6)); c = mix(c, hexc('#e6dfe2'), sstep(-.2, -.9, v + m * .4)); c = mix(c, hexc('#cf9fae'), np.exp(-((v + .05 + m * .2) / .16)**2) * sstep(.22, .34, s) * .55)
        c = mix(c, hexc('#f0eaec'), F.line(s, v, [(.22, .1), (.5, .06), (.86, .0)], .1) * .5 * (.5 + .5 * np.sin(s * 560))); c = c * (.9 + .12 * sstep(0, .3, e) * body + .08 * (1 - body))[..., None]
        g = F.cover(s, v, .205, .02, -.1); cheek = sstep(-.075, -.02, g) * (1 - sstep(-.004, .01, g)) * sstep(-.95, -.6, v) * (1 - sstep(.15, .5, v)); c = mix(c, hexc('#4b5068'), cheek * (.66 + .5 * m)); c = mix(c, hexc('#8e93ae'), (1 - sstep(.02, .15, s)) * sstep(-.1, .6, v) * .55)
        c = mix(c, hexc('#c98b9b'), np.exp(-((z - curve(jaw, s) + .004) / .006)**2) * (s < .146) * .5); return c * np.array([.72, .7, .76]) * (.86 + .28 * fbm(p, 14, 5))[..., None] * grain(p, .1)
    return bony('highfin-lizardfish', F, coat, .205, (64, 22), mouth=(jaw, .0038), bulge=.02, mid=-.1, bump=.45, rough=.36, head=.5)


@life('blind-deep-sea-lobster')
def _():
    # Willemoesia leptodactyla: a flat, pale shell with saw-like edges and a rosy patch, no eyes that can be seen, two very long, thin front arms folded like a
    # Z, four more pairs of short legs that end in small claws, hooks along the middle of the tail, and a pointed end between the blades of a broad fan.
    b = Body(); H = b.hard; red = plain('#b5543c', '#8f3a2b', 60, .5); tip = plain('#d98a5e', '#b5543c', 50)
    def spike(c, d, long, r, paint=tip): c = np.array(c, float); d = np.array(d, float); d /= np.linalg.norm(d); H.tube([c - d * r, c + d * long * .5, c + d * long], [(0, r), (.5, r * .62), (1, r * .08)], paint, nu=5, nv=4, share=.003)
    wide = [(-.03, .1), (.0, .125), (.06, .142), (.16, .146), (.27, .134), (.36, .113), (.415, .092)]; W = lambda y: float(curve(wide, np.array([y]))[0])
    ys = np.linspace(.42, -.035, 7); k = (.42 - ys) / .455; b.loft([(0, y, .012 + .012 * math.sin(PI * q)) for y, q in zip(ys, k)], [((.42 - y) / .455, w) for y, w in wide if y <= .42][::-1], [(0, .034), (.15, .047), (.5, .06), (.85, .057), (1, .046)], power=2.3, tag='shell', nv=70, nu=52)
    ring = [-.035, -.09, -.143, -.195, -.245, -.293]; b.joint('tail', (0, -.06, .0), (1, 0, 0), amp=.03, rest=.05)
    for i, y in enumerate(ring):
        w, h, z = .098 - .0075 * i, .046 - .0035 * i, .012 - .003 * i; mv = [(-2, -1, 'tail')] if i else None; b.loft([(0, y + .014, z), (0, y - .018, z - .001), (0, y - .054, z - .004)], [(0, w * .88), (.35, w), (.8, w * .985), (1, w * .85)], [(0, h * .88), (.35, h), (.8, h * .98), (1, h * .82)], move=mv, tag='tail', nv=26, nu=36, power=2.1)
        for sg in (1, -1): b.loft([(sg * w * .88, y - .01, z - .01), (sg * w * 1.05, y - .028, z - .03), (sg * w * .98, y - .046, z - .05)], [(0, .018), (.5, .016), (1, .004)], [(0, .008), (1, .004)], move=mv, tag='side', nu=12, nv=16)
        if i < 5:
            c = np.array([0, y - .034, z + h * .9]); b.loft([c + [0, -.012, -.008], c + [0, .004, .012], c + [0, .03, .0205]], [(0, .0075), (.5, .0055), (1, .0012)], [(0, .009), (.5, .0065), (1, .0012)], move=mv, tag='hook', nu=12, nv=16)
    fm = [(-2, -1, 'tail')]; b.loft([(0, -.325, -.004), (0, -.41, -.006), (0, -.5, -.016)], [(0, .05), (.35, .042), (.75, .019), (1, .0025)], [(0, .018), (.5, .01), (1, .003)], move=fm, tag='telson', nu=20, nv=30)
    for sg in (1, -1):
        for a, long, w in ((.4, .172, .037), (.86, .185, .052)): o = np.array([sg * math.sin(a), -math.cos(a), -.05]); c = np.array([sg * math.sin(a) * .045, -.33, -.01]); b.loft([c, c + o * long * .5, c + o * long], [(0, .012), (.35, w * .8), (.72, w), (.92, w * .72), (1, w * .3)], [(0, .009), (.5, .0042), (1, .003)], move=fm, tag='fan', nu=20, nv=30)
    for sg in (1, -1):
        s = f'{sg}'
        # Feelers: one thick base on each side of the front, and two long, thin whips on it.
        r = np.array([sg * .036, .405, .012]); b.joint('feeler' + s, r, (0, 0, 1), amp=.09, phase=sg * .9, rests=[sg * v for v in (0, .05, .09, .05, 0, -.05, -.08, -.04)]); b.loft([r, r + [sg * .006, .03, .002], r + [sg * .012, .062, .008]], [(0, .024), (.5, .021), (1, .014)], [(0, .017), (1, .011)], move=[(.05, .4, 'feeler' + s)], tag='front', nu=16, nv=24)
        b.loft([(sg * .066, .395, .004), (sg * .078, .43, .002), (sg * .08, .472, .004)], [(0, .018), (.5, .016), (1, .004)], [(0, .012), (1, .003)], move=[(.1, .5, 'feeler' + s)], tag='front', nu=14, nv=20); q = r + [sg * .012, .056, .008]
        for e in ([(.02, .05, .03), (.11, .13, .09), (.27, .17, .11), (.47, .12, .09)], [(.035, .03, .018), (.16, .065, .06), (.34, .03, .07), (.53, -.09, .05)]): H.tube([q] + [q + np.array([sg * x, y, z]) for x, y, z in e], [(0, .0068), (.2, .0046), (.6, .0026), (1, .0007)], lambda p, a, u: mix(flat(p, '#c2603f'), hexc('#e0a27c'), sstep(.3, .7, np.abs((a * 46) % 1 - .5) * 2) * .6), nu=7, nv=52, share=.05); moves(H, 1, b.joints, 'feeler' + s)
        # The long arms, folded like a Z, with slim claws.
        A, B, C, D = (np.array(v) * [sg, 1, 1] for v in ((.1, .31, -.014), (.43, .47, .05), (.335, .705, .03), (.11, .655, -.03))); b.joint('arm' + s, A, (0, 0, 1), amp=.05, phase=sg * .7, freq=.5); b.joint('fore' + s, B, (.3, .2, 1), 'arm' + s, amp=.07, phase=sg * .7 + 1.4, freq=.5)
        b.loft([A, A + (B - A) * .25 + [0, 0, .008], A + (B - A) * .6 + [0, 0, .01], B], [(0, .017), (.1, .016), (.3, .025), (.65, .0185), (.92, .0105), (1, .0125)], [(0, .015), (.3, .019), (.65, .015), (1, .0115)], move=[(.02, .1, 'arm' + s)], tag='arm', nu=18, nv=50); b.loft([B, B + (C - B) * .5 + [sg * .012, 0, .004], C], [(0, .0125), (.15, .008), (.75, .0095), (1, .0125)], move=[(-2, -1, 'arm' + s), (.0, .08, 'fore' + s)], tag='arm', nu=16, nv=30)
        E = C + (D - C) * .52; b.loft([C, C + (E - C) * .5, E], [(0, .0115), (.3, .0215), (.75, .0205), (1, .0155)], [(0, .0105), (.4, .0145), (1, .0115)], move=[(-2, -1, 'fore' + s)], tag='palm', nu=18, nv=30); o = (D - C) / np.linalg.norm(D - C); u = np.array([-o[1], o[0], 0]); long = np.linalg.norm(D - E)
        for t in (1, -1): b.loft([E + u * t * .0075 - o * .01, E + o * long * .45 + u * t * .0165, E + o * long * .85 + u * t * .009, E + o * long * 1.02 - u * t * .006], [(0, .0085), (.4, .0056), (.85, .0036), (1, .0012)], move=[(-2, -1, 'fore' + s)], tag='claw', nu=12, nv=30)
        for i in range(11): f = (i + .5) / 11; c = A + (B - A) * (.12 + .84 * f) + [0, 0, .008]; n = np.array([-(B - A)[1], (B - A)[0], 0]) * sg; n /= np.linalg.norm(n); spike(c + n * float(curve([(0, .019), (.25, .024), (.6, .018), (1, .0105)], np.array([f]))[0]), n + [sg * .5, .2, .2], .0095, .0024); moves(H, 1, b.joints, 'arm' + s)
        for i in range(4):
            # Walking legs, as in the spiny lobster: the hip swings, and the knee lifts the foot on its way forwards.
            y = .235 - .072 * i; lean = (.055, .015, -.03, -.075)[i]; hip = np.array([sg * .09, y, -.026]); knee = hip + np.array([sg * .093, lean * .7, .034]); foot = np.array([sg * (.262 - .012 * i), y + lean * 1.7, -.106]); shin = knee + (foot - knee) * .5 + np.array([sg * .012, 0, 0]); u_ = f'{i}{sg}'; ph = (i * .4 + (0 if sg > 0 else .5)) % 1; swing, lift = [], []
            for k_ in range(16): f = (k_ / 16 + ph) % 1; on = f < .625; e = f / .625 if on else (f - .625) / .375; swing.append(sg * .2 * ((1 - 2 * e) if on else (-math.cos(e * PI)))); lift.append(0. if on else sg * -.34 * math.sin(e * PI))
            b.joint('hip' + u_, hip, (0, 0, 1), keys=swing); b.joint('knee' + u_, knee, (0, 1, 0), 'hip' + u_, keys=lift); mv = [(.02, .12, 'hip' + u_), (.38, .5, 'knee' + u_)]
            b.loft([hip, (hip + knee) / 2 + [0, 0, .01], knee, shin, foot + (shin - foot) * .3], [(0, .0125), (.2, .0105), (.46, .0088), (.55, .0098), (.8, .0078), (1, .0085)], move=mv, tag='leg', nu=14, nv=44); w_ = foot + (shin - foot) * .3
            for t in (1, -1): b.loft([w_ + [0, t * .0045, 0], w_ + (foot - w_) * .55 + [0, t * .0085, 0], foot + [0, -t * .0005, 0]], [(0, .0058), (.5, .0038), (1, .0011)], move=[(-2, -1, 'knee' + u_)], tag='leg', nu=10, nv=18)
        for i in range(19): y = .405 - .0222 * i; spike((sg * (W(y) - .0015), y, .012 + .01 * math.sin(PI * i / 18)), (sg * .75, 1., .1), .0155 - .0035 * (i % 2), .0036)
    for i in range(13): y = .4 - .031 * i; spike((0, y, .0115 + .012 * math.sin(PI * (.42 - y) / .455) + float(curve([(0, .034), (.15, .047), (.5, .06), (.85, .057), (1, .046)], np.array([(.42 - y) / .455]))[0]) - .001), (0, 1., .5), .0095, .0032)
    def groove(x, y): return np.exp(-((y - .235 - .32 * np.minimum(x, .09) * 1. + .0 * x) / .0065)**2) * (x > .006) + np.exp(-((x - .052 - .05 * np.sin((y - .2) * 14)) / .005)**2) * (y < .2) * (y > -.01)
    def paint(p, n):
        x = np.abs(p[:, 0]); y, z = p[:, 1], p[:, 2]; m = fbm(p, 12, 2) - .5; shell = (y > -.045) * (x < .16); c = mix(flat(p, '#cbbba6'), hexc('#a59c93'), sstep(-.15, .25, m + .1)); c = mix(c, hexc('#e6d8c4'), np.exp(-(x / .006)**2) * .7 * (z > .02)); c = mix(c, hexc('#c64a52'), np.exp(-((x / .055)**2 + ((y - .31) / .075)**2)**1.3 + m * .9) * .85 * (z > .01)); c = mix(c, hexc('#bd6146'), np.maximum(sstep(.085, .145, x) * .55, sstep(.36, .42, y) * .9)); c = mix(c, hexc('#d99f80'), sstep(-.1, -.7, n[:, 2]) * .6); c = mix(c, hexc('#f0e6d6'), (1 - sstep(.2, .34, cells(p, 70, 3))) * .4)
        tail = mix(flat(p, '#c9714e'), hexc('#dfa37e'), sstep(-.2, .2, m)); tail = mix(tail, hexc('#a84534'), sstep(.055, .1, x) * .5)
        for q in ring: tail = mix(tail, hexc('#8c3a2b'), np.exp(-((y - q + .051) / .0036)**2) * .75); tail = mix(tail, hexc('#efc3a0'), np.exp(-((y - q + .043) / .004)**2) * .55)
        c = mix(c, tail, 1 - sstep(-.05, -.04, y)); c = np.where(shell[:, None], c * (1 - .28 * groove(x, y) * (z > .01))[:, None], c)
        fan, al = b.near(p, 'fan'); fan = 1 - sstep(1.05, 1.5, fan); fc = mix(flat(p, '#c2603f'), hexc('#dba186'), sstep(.15, .7, al)); fc = mix(fc, hexc('#efd2b6'), sstep(.88, .97, al)); fc = fc * (.82 + .26 * np.abs(np.sin(np.arctan2(p[:, 0], -y - .3) * 40)))[:, None]; c = mix(c, fc, fan)
        for tag, a, d in (('arm', '#b94a35', '#8f3327'), ('palm', '#dfa48c', '#c26a50'), ('claw', '#a93c2c', '#7c2a22'), ('leg', '#cf7a52', '#a94e38'), ('front', '#c65a42', '#a03d30'), ('telson', '#cf8460', '#a94e38')):
            k, al = b.near(p, tag); k = 1 - sstep(1.05, 1.5, k); q = mix(flat(p, a), hexc(d), sstep(.35, .7, fbm(p, 22, 6))); q = mix(q, hexc('#f1d4b8'), np.exp(-((al - .46) / .025)**2) * .6 * (tag == 'leg')); c = mix(c, q, k * (~shell | (tag != 'leg')))
        return c * grain(p, .08, 40)
    return b.build('blind-deep-sea-lobster', paint, voxel=.0044, soft=1, relief=lambda p, n: (1 - np.minimum(cells(p, 95, 2), .7)) * .55 + fbm(p, 40, 3, 2) * .2 - groove(np.abs(p[:, 0]), p[:, 1]) * .8 * (p[:, 1] > -.03) * (np.abs(p[:, 0]) < .14), bump=.5, rough=.48)

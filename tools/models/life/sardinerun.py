"""Models of issue #355, the sardine run. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from lib import Model
from body import Body
from life.bodies import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def hands(s, ang, long, wide, paint, out=.42, down=-.12):
    """The pair of front fins of a bony fish, held back along its sides. s, ang: the top of the root. wide: how far the root runs down."""
    def f(m, _): m.foil(lambda a: m.surf(s + .012 * a, ang + wide * a, .08), [out, -1, down], [(0, long * .72), (.18, long), (.45, long * .92), (.8, long * .6), (1, long * .32)], [(0, 0), (1, 0)], paint, thick=.007, mirror=True, share=.06)
    return f


@life('bluefish')
def _():
    # Pomatomus saltatrix: blue-green above and silver below, with a strong jaw, a low spiny fin and a dark mark at the base of the front fin.
    W = [(0, .006), (.04, .022), (.12, .04), (.25, .052), (.42, .054), (.6, .044), (.78, .025), (.92, .011), (1, .008)]
    top = [(0, .006), (.05, .042), (.14, .073), (.28, .097), (.42, .1), (.58, .086), (.74, .056), (.88, .03), (1, .03)]
    bottom = [(0, -.012), (.05, -.044), (.14, -.077), (.28, -.1), (.42, -.108), (.58, -.092), (.74, -.056), (.88, -.028), (1, -.03)]
    def mark(c, p, s, aa, n): return mix(c, hexc('#26343a'), np.exp(-(((s - .275) / .012)**2 + ((aa - 1.72) / .12)**2)) * .8)
    f = tint('#5e6f6d', rays=18); return bony('bluefish', W, top, bottom, '#34525a', '#bfc7c7', (.15, forked(.21, .36)), [(.34, .46, spines(.02, .8), [(0, .03), (1, .03)]), (.48, .79, soft(.044), [(0, .03), (1, .035)])], [(.52, .79, soft(.042), [(0, .03), (1, .035)])], None, (.29, .33, .055), f, eye=(.105, 1.12, .0145, '#d9c36a'), gill=.255, mark=mark, line=.25, soft=.45, scales=80, mouth=.12, shine=.15, tailfin=tint('#4a5a5a', '#2f3a3b', .6, .35, rays=18), extra=hands(.268, 1.62, .1, .34, f))


def preen(half, wrist=.42):
    """Finishes a bird before it is built. The inner joint moves the root of each wing too, which is hidden in the body, because the
    simplifier would mix up the joints where three of them meet. The small feathers lie flatter than in `bird`."""
    def f(b, body):
        for i, sg in enumerate((1, -1)):
            a, c = b.joints.at(f'wing{sg}'), b.joints.at(f'wingtip{sg}')
            b.hard.parts[i]['move'] = lambda p, a=a, c=c: np.stack([np.full(len(p), a), np.full(len(p), c), sstep(half * (wrist - .1), half * (wrist + .14), np.abs(p[:, 0]))], -1)
        def down(p, n): s, k, aa = body.where(p); q = s * 70; h = aa * 9 + .5 * (np.floor(q) % 2); return np.sqrt(np.clip(1 - ((q % 1)**2 * .8 + ((h % 1 - .5) * 1.7)**2), 0, 1)) * .1 + noise(p * np.array([1, .16, 1]), 260) * .4 + fbm(p, 24, 3, 3) * .2
        b.build = lambda name, paint, **k: Body.build(b, name, paint, **{**k, 'relief': down})
    return f


@life('cape-cormorant', 'x')
def _():
    # Phalacrocorax capensis: glossy black, with a hooked bill, bare orange-yellow skin at its base and a turquoise eye.
    W = [(0, .017), (.05, .028), (.1, .027), (.17, .02), (.27, .022), (.36, .036), (.48, .062), (.64, .066), (.8, .05), (.92, .03), (1, .012)]
    top = [(0, .035), (.04, .052), (.09, .054), (.16, .043), (.27, .038), (.38, .044), (.5, .055), (.66, .052), (.8, .04), (1, .012)]
    bottom = [(0, .012), (.05, .002), (.1, .004), (.17, .004), (.28, -.006), (.38, -.032), (.5, -.062), (.66, -.064), (.8, -.042), (1, -.008)]
    ink = hexc('#1b1d22'); sheen = hexc('#2c3a3f')
    def plumage(c, p, s, aa, n): c = mix(c * 0 + ink, sheen, sstep(.45, .75, n)); return mix(c, hexc('#e8902a'), (1 - sstep(.02, .045, s + .02 * (aa - 1.6))) * sstep(.9, 1.3, aa))
    def bill(b, body):
        for z, hook in ((.024, -.012), (.013, 0)): b.hard.tube([(0, .49, z), (0, .53, z - .002), (0, .575, z - .003), (0, .585, z - .004 + hook)], [(0, .0105), (.5, .006), (.9, .0036), (1, .001)], plain('#3b3731', '#6a5f4d', 60), nu=12, nv=22, share=.02)
    dark = lambda t, c, p: mix(np.broadcast_to(ink, p.shape), hexc('#2f3430'), sstep(.3, .5, c) * .7)
    wings = dict(root=(.03, .115, .035), half=.8, chord=[(0, .2), (.12, .215), (.4, .19), (.7, .15), (.9, .095), (1, .025)], line=[(0, 0), (.2, .05), (.42, .085), (.7, .03), (1, -.09)], lift=[(0, 0), (.35, .035), (1, .01)], above=dark, below=dark, slots=.35)
    return bird('cape-cormorant', W, top, bottom, plumage, wings, (.03, .06, .19, [(0, 1), (.7, .85), (1, .55)], '#1d1f22'), bill, (.075, 1.12, .0075, '#3fb0a8'), ('#1b1a19', .06), preen(.8))


@life('dusky-shark')
def _():
    # Carcharhinus obscurus: a long bronze-grey body, a broad rounded snout, a low first fin on the back and long, curved front fins.
    dusk = lambda at: tint('#5f5a53', '#3c3935', at, .25)
    W = [(0, .01), (.03, .033), (.08, .052), (.16, .067), (.28, .078), (.42, .077), (.58, .06), (.74, .036), (.87, .018), (.95, .0125), (1, .009)]
    top = [(0, .005), (.03, .022), (.08, .038), (.16, .056), (.28, .073), (.38, .077), (.5, .068), (.66, .047), (.82, .025), (.94, .016), (1, .018)]
    bottom = [(0, -.006), (.03, -.021), (.08, -.037), (.16, -.052), (.28, -.066), (.42, -.069), (.58, -.054), (.74, -.032), (.87, -.017), (.95, -.013), (1, -.012)]
    return shark('dusky-shark', '#655f57', '#dcd9d0', top, bottom, W, (.335, .44, .08, .95), (.71, .75, .023, 1.2), (.7, .745, .028, 1.1), (.235, .32, .185, .13), (.555, .61, .048), (.14, .22, .12),
                 fins=dict(first=dusk(.6), second=dusk(.5), anal=dusk(.5), pect=dusk(.7), pelvic=dusk(.6), tail=dusk(.6)), eye=(.092, 1.3, .0088, '#b9b08a'), mouth=(.066, 24, .046))


@life('spinner-shark')
def _():
    # Carcharhinus brevipinna: slender, with a long narrow snout, a small first fin set far back, and black tips on nearly every fin.
    ink = lambda at: tint('#6d6b66', at=at, soft=.08, tip='#17181a'); low = tint('#cfccc4', at=.64, soft=.1, tip='#17181a')
    def tail(p, a, b): c = tint('#6d6b66')(p, a, b); return mix(c, hexc('#17181a'), np.maximum(sstep(.74, .86, b) * sstep(.76, .84, a), sstep(.93, .97, b) * .8))
    W = [(0, .005), (.03, .019), (.08, .038), (.15, .054), (.26, .068), (.42, .068), (.58, .053), (.74, .032), (.87, .016), (.95, .0115), (1, .008)]
    top = [(0, .003), (.03, .014), (.08, .029), (.15, .046), (.28, .066), (.4, .07), (.52, .063), (.68, .043), (.82, .024), (.94, .015), (1, .017)]
    bottom = [(0, -.003), (.03, -.015), (.08, -.029), (.15, -.043), (.28, -.06), (.42, -.063), (.58, -.05), (.74, -.03), (.87, -.016), (.95, -.012), (1, -.011)]
    def mark(c, p, s, aa, n): k = np.cos(aa) + (n - .5) * .1; return mix(c, hexc('#cfccc3'), band(k, np.interp(s, [.4, .55, .7], [0, .16, -.05]) + .1, .05, .1) * sstep(.42, .5, s) * (1 - sstep(.66, .74, s)) * .55)
    return shark('spinner-shark', '#6d6a64', '#dddad2', top, bottom, W, (.36, .455, .078, .85), (.71, .75, .025, 1.1), (.695, .745, .032, 1.0), (.23, .3, .14, .09), (.555, .605, .045), (.13, .205, .11),
                 fins=dict(first=ink(.76), second=ink(.5), anal=low, pect=ink(.78), pelvic=low, tail=tail), mark=mark, line=-.05, eye=(.1, 1.32, .0072, '#c4bb8a'), gills=(.185, .0165, 1.3, 2.05), mouth=(.08, 30, .036))


@life('ragged-tooth-shark')
def _():
    # Carcharias taurus: a heavy, humped body, a flat pointed snout, thin teeth that always show, two fins of the same size set far back, and rusty spots.
    W = [(0, .008), (.03, .027), (.08, .048), (.16, .068), (.28, .082), (.42, .081), (.58, .062), (.74, .038), (.87, .02), (.95, .014), (1, .01)]
    top = [(0, .0), (.03, .014), (.08, .032), (.16, .06), (.28, .086), (.38, .092), (.52, .08), (.68, .054), (.83, .03), (.94, .02), (1, .021)]
    bottom = [(0, -.009), (.03, -.02), (.07, -.037), (.12, -.052), (.2, -.067), (.32, -.08), (.45, -.08), (.6, -.064), (.76, -.038), (.88, -.02), (.95, -.015), (1, -.014)]
    def mark(c, p, s, aa, n):
        q = p * np.array([1, .75, 1]); spot = (1 - sstep(.15, .27, cells(q, 19, 6))) * sstep(.3, .42, s) * sstep(.28, .45, fbm(p, 8, 4)); return mix(c, hexc('#4a3220'), spot * .7 * (1 - sstep(1.7, 2.1, aa)))
    x0, x1, x2 = .05, 20, .047
    def teeth(m, _):
        g = np.random.default_rng(8)
        for row, many in ((0, 13), (1, 12)):
            for x in np.linspace(-.045, .045, many) + g.uniform(-.0012, .0012, many):
                y = .5 - x0 - x1 * x * x - row * .005; s = .5 - y; w = float(np.interp(s, *zip(*W))); c = m.surf(s, PI - math.asin(min(.98, abs(x) / w)), .03); c[0] *= np.sign(x) or 1; l = .0095 * (1 - .45 * abs(x) / .045) * g.uniform(.6, 1.2)
                m.tube([c + [0, 0, .003], c + np.array([np.sign(x) * .0015, .003 - row * .002, -l * .6]), c + np.array([np.sign(x) * .001, .0055 - row * .004, -l])], [(0, .0015), (.5, .001), (1, .0002)], plain('#cfc9b6', '#a89f86', 90), nu=5, nv=6, share=.002)
    f = tint('#7a6c55', '#5d5140', .7, .25); pale = lambda p, a, b: f(p, a, b); return shark('ragged-tooth-shark', '#786a52', '#d3cbb8', top, bottom, W, (.435, .535, .08, .75), (.63, .71, .066, .8), (.685, .765, .062, .85), (.235, .335, .125, .06), (.53, .6, .055), (.12, .25, .085),
                 fins=dict(first=pale, second=pale, anal=pale, pect=pale, pelvic=pale, tail=pale), mark=mark, line=-.25, soft=.35, eye=(.082, 1.22, .0062, '#cfc79a'), gills=(.185, .0125, 1.25, 2.0), mouth=(x0, x1, x2), extra=teeth, pupil=.45)


@life('indo-pacific-bottlenose-dolphin')
def _():
    # Tursiops aduncus: slimmer than its cousin, with a longer beak, a tall curved fin in the middle of the back, and small dark spots on a pale belly.
    W = [(0, .008), (.015, .0125), (.05, .0165), (.07, .024), (.095, .042), (.14, .058), (.22, .072), (.36, .08), (.5, .07), (.66, .045), (.8, .024), (.92, .012), (1, .01)]
    top = [(0, .0), (.015, .007), (.05, .012), (.066, .02), (.085, .044), (.115, .062), (.17, .074), (.26, .085), (.38, .09), (.52, .08), (.68, .057), (.82, .038), (.94, .02), (1, .008)]
    bottom = [(0, -.012), (.015, -.018), (.05, -.022), (.08, -.032), (.13, -.052), (.24, -.075), (.38, -.082), (.54, -.068), (.7, -.045), (.84, -.029), (.94, -.017), (1, -.008)]
    def mark(c, p, s, aa, n):
        cape = 1 - sstep(.75, 1.15, aa - .35 * np.sin(np.clip(s * 1.6, 0, 1) * PI) + (n - .5) * .3); c = mix(c, hexc('#3e4347'), cape * .75)
        spot = (1 - sstep(.18, .3, cells(p, 62, 4))) * sstep(2.0, 2.4, aa) * sstep(.2, .32, s) * (1 - sstep(.58, .68, s)) * sstep(.38, .55, fbm(p, 11, 6)); return mix(c, hexc('#4c5053'), spot * .75)
    def back(b, body):  # a tall fin that curves back to a narrow tip
        P = [(0, -.012 - .1 * k**1.7, .062 + .098 * k - .012 * k**4) for k in np.linspace(0, 1, 7)]
        b.loft(P, [(0, .066), (.2, .054), (.45, .037), (.7, .022), (.88, .012), (1, .005)], [(0, .012), (.5, .0062), (1, .0036)], up=(1, 0, 0), tag='dorsal', nv=44, nu=26)
    return whale('indo-pacific-bottlenose-dolphin', '#5d6468', '#bfbfbd', W, top, bottom, (.125, .075), (.215, 2.2, .135, .052, .5), None, extra=back, eye=(.128, 1.66, .0066), mark=mark, line=-.3, soft_=.3, mouth=[(.004, .1), (.05, .0), (.085, -.05), (.108, .1)], limb='#3f4448',
                 finshape=[(0, .75), (.2, 1), (.45, .85), (.75, .5), (.93, .26), (1, .1)])


@life('southern-right-whale')
def _():
    # Eubalaena australis: a very stout black body with no fin on its back, a huge arched mouth, wide flippers, and pale rough patches on its head.
    W = [(0, .02), (.03, .052), (.08, .077), (.15, .094), (.24, .11), (.35, .124), (.47, .117), (.6, .088), (.74, .05), (.86, .024), (.95, .014), (1, .011)]
    top = [(0, -.034), (.03, .0), (.07, .034), (.13, .062), (.19, .076), (.27, .092), (.38, .108), (.5, .104), (.64, .08), (.78, .052), (.9, .029), (1, .009)]
    bottom = [(0, -.056), (.03, -.082), (.08, -.1), (.16, -.112), (.28, -.123), (.4, -.12), (.54, -.095), (.68, -.063), (.82, -.036), (.93, -.02), (1, -.009)]
    held = {}; lips = [(0, -.02), (.03, .01), (.07, .036), (.115, .046), (.155, .03), (.19, -.012), (.215, -.05)]
    def edge(p, s): return np.exp(-((p[..., 2] - curve(lips, np.clip(s, 0, .215))) / .0032)**2) * (1 - sstep(.205, .215, s)) * (np.abs(p[..., 0]) > .02)
    def mark(c, p, s, aa, n):
        c = c * (.8 + .45 * fbm(p * np.array([1, .3, 1]), 9, 3))[..., None]; c = mix(c, hexc('#5b5d5e'), sstep(.62, .74, fbm(p, 30, 8)) * .3)
        c = mix(c, hexc('#cfccc4'), sstep(2.75, 2.85, aa + (n - .5) * .5) * band(s, .43, .055, .02)); c = mix(c, hexc('#070707'), edge(p, s) * .95)
        d = np.min([np.sqrt(((p[..., 0] - x) / a)**2 + ((p[..., 1] - y) / a)**2 + ((p[..., 2] - z) / h)**2) for x, y, z, a, h in held['lumps']], 0) + (fbm(p, 70, 5) - .5) * .7; return mix(c, hexc('#8d8672') * (.6 + .75 * fbm(p, 95, 2))[..., None], 1 - sstep(.85, 1.1, d))
    def extra(b, body):
        held['lumps'] = []; g = np.random.default_rng(4)
        b.loft([(0, .492, -.022), (0, .462, .018), (0, .42, .05), (0, .36, .076), (0, .28, .087), (0, .2, .078), (0, .12, .05)], [(0, .017), (.1, .03), (.32, .036), (.6, .05), (1, .06)], [(0, .016), (.15, .023), (.5, .026), (.8, .022), (1, .012)], tag='snout', nv=50, nu=30)
        ridge = lambda s: float(curve([(0, .0), (.03, .038), (.08, .073), (.14, .1), (.21, .109), (.27, .108)], np.array([s]))[0])
        def lump(x, s, z, r, h):
            held['lumps'].append((x, .5 - s, z, r * 1.15, h * 1.6))
            for _ in range(9): b.ball((x + g.normal(0, r * .4), .5 - s + g.normal(0, r * .5), z + g.normal(0, h * .15)), (r * g.uniform(.3, .65), r * g.uniform(.35, .7), h * g.uniform(.5, .95)))
        lump(0, .03, ridge(.035), .021, .011); lump(0, .055, ridge(.055), .016, .009)
        for s, r in ((.085, .009), (.108, .007), (.13, .009), (.155, .006), (.18, .008)): lump(0, s, ridge(s) - .002, r, .006)
        for sg in (1, -1):
            lump(sg * .085, .185, .034, .013, .012)
            for s in (.06, .085, .11): q = b.hard.surf(s, 1.0, .0); lump(sg * q[0], s, q[2], .0065, .006)
            for s in (.022, .045): q = b.hard.surf(s, 2.1, .0); lump(sg * q[0], s, q[2], .009, .008)
    return whale('southern-right-whale', '#17181a', '#1c1d1f', W, top, bottom, (.175, .115), (.27, 2.0, .15, .1, .32), None, eye=(.212, 1.62, .0052), mark=mark, extra=extra, thick=.02,
                 relief=lambda p, s, k: fbm(p, 110, 6) * .1 - edge(p, s) * 1.2, finshape=[(0, .62), (.2, .9), (.5, 1.1), (.78, 1.02), (.94, .62), (1, .25)], rough=.38)


@life('cape-fur-seal')
def _():
    # Arctocephalus pusillus: a seal with small ears, a pointed snout and thick neck, that rows with its long, bare front flippers.
    b = Body(); t = np.linspace(0, 1, 40); line = [(0, .02), (.06, .032), (.14, .034), (.28, .012), (.5, .0), (.8, -.008), (1, -.014)]
    wide = [(0, .013), (.02, .021), (.05, .031), (.085, .047), (.13, .055), (.18, .056), (.25, .074), (.34, .099), (.46, .108), (.6, .092), (.76, .058), (.9, .032), (1, .02)]
    high = [(0, .012), (.02, .019), (.05, .027), (.085, .045), (.13, .055), (.18, .058), (.25, .076), (.34, .097), (.46, .102), (.6, .084), (.76, .052), (.9, .029), (1, .018)]
    b.loft([(0, .5 - .84 * k, z) for k, z in zip(t, curve(line, t))], wide, high, tag='body', nv=110, nu=48); bare = plain('#2c2722', '#3a342d', 60)
    for sg in (1, -1):
        s = f'{sg}'; b.ball((sg * .011, .482, .017), (.0135, .018, .0125), tag='muzzle'); root = np.array([sg * .075, .13, -.048]); out = np.array([sg * .86, -.32, -.34])
        P = paddle(b, 'arm' + s, root, out, .265, .098, .019, flat=(sg * .3, .1, .95), sweep=.42, shape=[(0, .85), (.2, 1), (.5, .8), (.8, .52), (.95, .3), (1, .12)], beat=((0, -sg, .25), .5, 0, .12, -.1), bend=((0, -sg, 0), .32, -1.0, 0, -.1), nv=50)
        h = np.array([sg * .017, -.325, -.014]); b.joint('foot' + s, h, (1, 0, 0), amp=.22, phase=-1.6); b.joint('toes' + s, h + [sg * .01, -.07, 0], (1, 0, 0), 'foot' + s, amp=.25, phase=-2.4)
        b.loft([h + [0, .05, 0], h, h + [sg * .012, -.05, 0], h + [sg * .02, -.085, -.002]], [(0, .014), (.4, .017), (1, .024)], [(0, .016), (.5, .013), (1, .009)], move=[(.25, .5, 'foot' + s), (.65, .95, 'toes' + s)], tag='flipper')
        for i in range(5):  # long toes with soft tips
            a = (i - 2) / 2; c = h + [sg * (.017 + .006 * a), -.07, 0]; e = c + np.array([sg * (.012 + .022 * a), -.082 - .016 * abs(a), -.004]); b.loft([c, (c + e) / 2, e], [(0, .0085), (.6, .0072), (1, .0035)], [(0, .008), (1, .0032)], move=[(-2, -1, 'toes' + s)], tag='flipper', nu=14, nv=22)
        eyeball(b.hard, (sg * .0345, .434, .0455), .0118, (sg * .8, .5, .25), '#20140d', pupil=.7, white='#100c0a')
        b.hard.tube([(sg * .047, .392, .046), (sg * .06, .386, .044), (sg * .068, .375, .037), (sg * .071, .366, .03)], [(0, .005), (.45, .0068), (1, .002)], plain('#6e5a41', '#54432f', 60), nu=10, nv=12, share=.012, flat=.55)
        b.hard.ball((sg * .0055, .4985, .0235), (.003, .003, .0038), plain('#080606'), share=.005, nu=12, nv=8); g = np.random.default_rng(6)
        for i in range(14):
            c = np.array([sg * (.015 + .006 * (i % 3) / 2), .489 - .011 * (i % 3) / 2, .02 - .011 * (i % 5) / 4]); d = np.array([sg, .05 - .3 * (i % 3) / 2, -.3 - .4 * (i % 5) / 4]) * g.uniform(.8, 1.15); d /= np.linalg.norm(d); l = .06
            b.hard.tube([c, c + d * l * .5, c + d * l * .8 + [0, -.006, -.006], c + d * l + [0, -.016, -.016]], [(0, .0006), (1, .0002)], plain('#8d806a', '#5e5444'), nu=5, nv=10, share=.003)
    b.ball((0, .497, .0235), (.0095, .0065, .0065), tag='nose'); b.loft([(0, -.32, -.012), (0, -.36, -.015), (0, -.378, -.018)], [(0, .012), (1, .004)], [(0, .01), (1, .004)], tag='tail')
    back, belly = hexc('#5a4a38'), hexc('#8b7556')
    def paint(p, n):
        c = mix(np.broadcast_to(belly, p.shape), back, sstep(-.5, .5, n[..., 2] + (fbm(p, 6, 1) - .5) * .9)); c = c * (.78 + .44 * fbm(p * np.array([1, .3, 1]), 190, 3, 2))[..., None]
        c = mix(c, hexc('#a18b69'), sstep(.41, .45, p[..., 1]) * .35); f, along = b.near(p, 'flipper'); c = mix(c, hexc('#2b2621') * (.8 + .4 * fbm(p, 50))[..., None], (1 - sstep(1.1, 1.6, f)) * sstep(.08, .28, along + (fbm(p, 40, 4) - .5) * .1))
        y, x, z = p[..., 1], np.abs(p[..., 0]), p[..., 2]; c = mix(c, hexc('#17110d'), np.exp(-((z - .0085 - .35 * (.5 - y)) / .0022)**2) * sstep(.445, .455, y) * .8)
        d, _ = b.near(p, 'nose'); return mix(c, hexc('#120e0c'), 1 - sstep(1.05, 1.35, d))
    return b.build('cape-fur-seal', paint, voxel=.0034, soft=3, relief=lambda p, n: noise(p * np.array([1, .22, 1]), 520) * .35 + fbm(p, 28, 3, 3) * .15, bump=.6, rough=.55)


def wide_bird(name, plumage, above, below, beak, eye, tail, legs, half=1.36, chord=.205, W=None, top=None, bottom=None):
    """A petrel or an albatross: long, narrow and stiff wings, bent a little at the wrist, on a stout body."""
    W = W or [(0, .02), (.04, .041), (.09, .047), (.15, .044), (.23, .06), (.35, .09), (.48, .1), (.62, .09), (.78, .06), (.92, .029), (1, .012)]
    top = top or [(0, .029), (.03, .053), (.075, .068), (.13, .064), (.2, .059), (.32, .073), (.46, .081), (.62, .07), (.8, .043), (1, .012)]
    bottom = bottom or [(0, .002), (.04, -.022), (.09, -.033), (.15, -.04), (.23, -.064), (.35, -.096), (.48, -.103), (.63, -.083), (.8, -.045), (1, -.006)]
    c = chord; wings = dict(root=(.03, .17, .03), half=half, chord=[(0, c * 1.02), (.1, c * 1.08), (.4, c), (.62, c * .84), (.82, c * .58), (.94, c * .3), (1, c * .08)], line=[(0, 0), (.15, .035), (.4, .1), (.52, .09), (.75, -.02), (1, -.21)], lift=[(0, 0), (.3, .075), (.55, .07), (1, -.045)], above=above, below=below, feathers=34, thick=.017, wrist=.42, flap=.2, fold=.14, glide=.02)
    return bird(name, W, top, bottom, plumage, wings, tail, beak, eye, legs, preen(half))


def tubenose(b, long, r, colour, tip, line, z=.012, seam=None):
    """The bill of a petrel: horny plates with dark seams, two tubes for the nostrils, and a strong hook."""
    C, T, L = hexc(colour), hexc(tip), hexc(line)
    def horn(p, a, u): c = mix(np.broadcast_to(C, p.shape), T, sstep(.66, .84, a)) * (.92 + .16 * fbm(p, 60))[..., None]; return mix(c, L, np.clip(np.exp(-((p[..., 2] - z - r * .42) / (r * .1))**2) * band(a, .42, .28, .05) + np.exp(-((a - .72) / .012)**2) + (1 - sstep(.0, .05, a)), 0, 1) * .85)
    y = .478; b.hard.tube([(0, y, z + r * .3), (0, y + long * .4, z + r * .12), (0, y + long * .7, z + r * .08), (0, y + long * .88, z - r * .05), (0, y + long * .97, z - r * .5), (0, y + long * 1.01, z - r * 1.15)], [(0, r), (.35, r * .74), (.62, r * .66), (.8, r * .56), (.92, r * .34), (1, r * .04)], horn, nu=18, nv=44, share=.05, flat=1.3)
    b.hard.tube([(0, y, z - r * .62), (0, y + long * .45, z - r * .7), (0, y + long * .78, z - r * .68), (0, y + long * .9, z - r * .72)], [(0, r * .75), (.5, r * .5), (.85, r * .42), (1, r * .1)], horn, nu=14, nv=26, share=.03)
    for sg in (1, -1): b.hard.tube([(sg * r * .3, y + long * .02, z + r * 1.12), (sg * r * .28, y + long * .2, z + r * 1.05), (sg * r * .26, y + long * .32, z + r * .92)], [(0, r * .3), (.8, r * .3), (1, r * .2)], plain(colour, line, 60, .4), nu=10, nv=10, share=.01)


@life('white-chinned-petrel', 'x')
def _():
    # Procellaria aequinoctialis: sooty black-brown all over, with an ivory bill that has black seams, and a small white chin.
    soot, worn = hexc('#1f1a17'), hexc('#372e27')
    def plumage(c, p, s, aa, n): c = mix(c * 0 + soot, worn, sstep(.4, .75, n) * .8); return mix(c, hexc('#d9d5c9'), np.exp(-(((s - .035) / .018)**2 + ((aa - 2.75) / .5)**2)) * 1.0)
    above = lambda t, c, p: mix(np.broadcast_to(soot, p.shape), hexc('#40352c'), sstep(.2, .34, c) * (1 - sstep(.36, .55, c)) * .7)
    below = lambda t, c, p: mix(np.broadcast_to(hexc('#262120'), p.shape), hexc('#4a443f'), sstep(.42, .6, c) * sstep(.45, .7, t) * .6)
    return wide_bird('white-chinned-petrel', plumage, above, below, lambda b, body: tubenose(b, .1, .0165, '#cfc6a6', '#c9bf9c', '#191512'), (.07, 1.05, .0085, '#17110d'), (.034, .062, .15, [(0, 1), (.6, .93), (1, .72)], '#1d1917'), ('#14110f', .07))


@life('shy-albatross', 'x')
def _():
    # Thalassarche cauta: a white body, slate-grey wings and tail, a dark brow, a grey bill with a yellow tip, and a white underwing with a thin black edge.
    white = hexc('#d9d9d6'); slate = hexc('#36353a')
    def plumage(c, p, s, aa, n):
        c = c * 0 + white; c = mix(c, hexc('#a9adb1'), band(s, .1, .06, .05) * band(aa, 1.55, .5, .4) * .45); c = mix(c, hexc('#1f1f21'), np.exp(-(((s - .056) / .022)**2 + ((aa - 1.0) / .13)**2)) * .85)
        return mix(c, hexc('#4a4a4e'), sstep(.3, .36, s) * (1 - sstep(.6, .72, s + (n - .5) * .08)) * (1 - sstep(.55, .85, aa)) * .92)
    above = lambda t, c, p: mix(mix(np.broadcast_to(hexc('#57565a'), p.shape), slate, sstep(.15, .5, t + (fbm(p, 9, 3) - .5) * .2)), hexc('#19181a'), np.maximum(sstep(.62, .95, t), (1 - sstep(.0, .1, c)) * .6))
    def below(t, c, p):
        dark = np.maximum(np.maximum(1 - sstep(.05, .085, c), sstep(.93, .97, c)), sstep(.82, .9, t + .1 * (c > .5))); dark = np.maximum(dark, (1 - sstep(.05, .07, t)) * (1 - sstep(.16, .24, c))); return mix(np.broadcast_to(white, p.shape), hexc('#1d1c1e'), dark)
    grey = lambda k, x, p: mix(np.broadcast_to(hexc('#8a8a8c'), p.shape), hexc('#3e3d41'), sstep(.12, .4, k))
    return wide_bird('shy-albatross', plumage, above, below, lambda b, body: tubenose(b, .125, .0175, '#8f938c', '#c79a35', '#2a2822'), (.068, 1.12, .0085, '#1a120d'), (.036, .07, .13, [(0, 1), (.6, .95), (1, .78)], grey), ('#8f95a6', .07), half=1.4, chord=.2,
                     W=[(0, .022), (.04, .045), (.09, .052), (.15, .05), (.23, .066), (.35, .096), (.48, .105), (.62, .094), (.78, .062), (.92, .031), (1, .012)])


@life('king-mackerel')
def _():
    # Scomberomorus commerson: a long, narrow silver body with thin wavy bars, long jaws, small finlets, and a thin crescent tail.
    W = [(0, .004), (.05, .02), (.13, .037), (.26, .05), (.42, .053), (.6, .043), (.78, .024), (.91, .011), (1, .008)]
    top = [(0, .0), (.05, .024), (.12, .047), (.22, .068), (.36, .083), (.5, .084), (.64, .066), (.8, .036), (.92, .016), (1, .012)]
    bottom = [(0, -.01), (.05, -.034), (.12, -.055), (.22, -.075), (.36, -.09), (.5, -.088), (.64, -.068), (.8, -.037), (.92, -.016), (1, -.012)]
    def mark(c, p, s, aa, n):
        q = p * np.array([.3, 1, 1]); wob = (fbm(q, 12, 5) - .5) * 1.5 + .35 * np.sin(aa * 6 + s * 30); bar = 1 - sstep(.18, .34, np.abs(((s * 38 + wob) % 1) - .5) * 1.0)
        c = mix(c, hexc('#34424a'), bar * sstep(.27, .32, s) * (1 - sstep(.92, .97, s)) * sstep(.7, .95, aa) * (1 - sstep(1.9, 2.25, aa + (n - .5) * .8)) * sstep(.33, .5, fbm(q, 26, 8)) * .75)
        dip = 1.38 + .5 * sstep(.6, .68, s); return c * (1 - .35 * np.exp(-((aa - dip - .05 * np.sin(s * 90) * (s > .66)) / .022)**2) * sstep(.23, .25, s) * (1 - sstep(.93, .96, s)))[..., None]
    def keels(m):  # a low ridge on each side of the root of the tail
        for sg in (1, -1): m.tube([m.surf(k, PI / 2, i) * np.array([sg, 1, 1]) for k, i in ((.88, .3), (.92, -.05), (.95, -.25), (.985, .2))], [(0, .001), (.5, .0045), (1, .001)], plain('#4d5a60'), flat=.5, nu=10, nv=18, share=.015)
    f = tint('#46535a', rays=16); return bony('king-mackerel', W, top, bottom, '#2f4650', '#bcc3c5', (.18, lunate(.2, .2), .007), [(.25, .5, [(0, .02), (.1, .03), (.6, .018), (1, .006)], [(0, .03), (1, .03)]), (.52, .6, sickle(.07, .3), [(0, .05), (1, .03)])], [(.55, .63, sickle(.068, .3), [(0, .05), (1, .03)], tint('#8b9699', rays=14))],
                None, (.26, .285, .035), f, eye=(.1, 1.2, .0125, '#a9a48a'), gill=.215, mark=mark, line=.25, soft=.6, scales=0, relief=.3, mouth=.115, shine=.15, finlets=(.635, .92, 9, .016, '#5b676b'), lateral=0, extra=lambda m, _: (hands(.225, 1.35, .1, .3, f)(m, _), keels(m)), rough=.28)


@life('garrick')
def _():
    # Lichia amia: a flat silver body, seven tiny separate spines in front of a long back fin with a tall dark lobe, and a line along its side that rises and falls.
    W = [(0, .005), (.05, .021), (.14, .04), (.28, .051), (.45, .05), (.62, .037), (.8, .019), (.92, .01), (1, .008)]
    top = [(0, .002), (.05, .036), (.12, .073), (.22, .108), (.34, .132), (.46, .138), (.6, .113), (.76, .063), (.9, .027), (1, .021)]
    bottom = [(0, -.02), (.05, -.05), (.12, -.077), (.22, -.105), (.36, -.13), (.5, -.133), (.63, -.106), (.77, -.06), (.9, -.027), (1, -.021)]
    def mark(c, p, s, aa, n):
        z = p[..., 2]; line = curve([(.24, .018), (.32, .045), (.42, .015), (.52, -.022), (.64, -.012), (.8, .0), (.97, 0)], np.clip(s, .24, .97)); c = c * (1 - .22 * np.exp(-((z - line) / .002)**2) * sstep(.235, .25, s) * (1 - sstep(.93, .96, s)))[..., None]
        return mix(c, hexc('#8f8b62'), band(s, .16, .07, .06) * band(aa, 1.2, .35, .3) * .3)
    f = tint('#6b6f69', '#24282b', .5, .3, rays=20); plain_ = tint('#8d918b', rays=16)
    def spikes(m, _):
        for i in range(7): s = .3 + .022 * i; c = m.surf(s, 0, .03); m.tube([c, c + [0, -.008, .012], c + [0, -.02, .019]], [(0, .0022), (1, .0003)], plain('#8b8f88'), nu=6, nv=6, share=.004)
        hands(.25, 1.6, .085, .26, plain_)(m, _)
    return bony('garrick', W, top, bottom, '#5d6a6b', '#c3c7c5', (.2, forked(.24, .24)), [(.465, .9, sickle(.115, .17), [(0, .1), (.2, .05), (1, .025)], f)], [(.5, .9, sickle(.105, .19), [(0, .09), (.2, .05), (1, .025)], f)], None, (.275, .315, .07), plain_, eye=(.1, 1.24, .014, '#b8a650'), gill=.225, mark=mark, line=.4, soft=.45, scales=0, relief=.3, mouth=.125, shine=.2,
                lateral=0, tailfin=tint('#5a605d', '#33393a', .5, .4, rays=20), extra=spikes, rough=.3)


@life('geelbek')
def _():
    # Atractoscion aequidens: a long silver fish with a coppery back, a deep notch in its back fin, a hollow-edged tail, and yellow in its mouth.
    W = [(0, .008), (.05, .028), (.14, .05), (.28, .064), (.45, .062), (.62, .047), (.8, .026), (.93, .014), (1, .011)]
    top = [(0, .0), (.05, .034), (.13, .068), (.25, .098), (.36, .108), (.5, .1), (.65, .076), (.8, .048), (.92, .034), (1, .034)]
    bottom = [(0, -.022), (.05, -.05), (.13, -.076), (.25, -.097), (.4, -.108), (.55, -.098), (.68, -.076), (.8, -.048), (.92, -.034), (1, -.034)]
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#8a6a4c'), band(aa, .75, .3, .4) * .4); lip = np.exp(-((aa - 1.72 - 3.2 * np.clip(s, 0, 1)) / .16)**2) * (1 - sstep(.105, .13, s)); c = mix(c, hexc('#c99a2a'), lip * .8)
        return mix(c, hexc('#4e4438'), np.exp(-(((s - .29) / .014)**2 + ((aa - 1.8) / .12)**2)) * .6)
    f = tint('#6f6347', rays=20); tail = tint('#8c7836', '#6b5c30', .6, .35, rays=20)
    return bony('geelbek', W, top, bottom, '#56585a', '#c6c3ba', (.125, [(0, .17), (.12, .172), (.35, .138), (.5, .13), (.65, .138), (.88, .172), (1, .17)]), [(.285, .485, [(0, .035), (.14, .072), (.45, .058), (.8, .026), (1, .006)], [(0, .03), (1, .03)]), (.49, .87, [(0, .03), (.12, .042), (.5, .036), (.85, .032), (1, .01)], [(0, .02), (1, .035)])], [(.67, .745, soft(.05), [(0, .04), (1, .03)])],
                None, (.285, .33, .085), f, eye=(.115, 1.14, .0145, '#a8a081'), gill=.265, mark=mark, line=.25, soft=.55, scales=88, mouth=.13, shine=.15, tailfin=tail, extra=hands(.282, 1.6, .14, .32, f))


@life('giant-guitarfish')
def _():
    # Rhynchobatus djiddensis: a ray with the back half of a shark: a flat pointed head, triangular front fins, two tall fins on its back, and rows of white spots.
    m = Model(); nu, nv = 97, 190; s = np.concatenate([np.linspace(0, .5, 120, endpoint=False), np.linspace(.5, 1, 70)]); g = lambda T: curve(T, s)
    w = g([(0, .006), (.03, .021), (.1, .052), (.18, .085), (.24, .122), (.3, .165), (.335, .183), (.35, .172), (.365, .125), (.385, .083), (.43, .073), (.55, .057), (.7, .035), (.85, .019), (.95, .013), (1, .009)])
    bw = g([(0, .005), (.1, .035), (.2, .058), (.32, .074), (.45, .07), (.6, .049), (.75, .029), (.9, .015), (1, .009)]); up = g([(0, .004), (.06, .014), (.14, .031), (.24, .05), (.36, .062), (.48, .058), (.62, .042), (.78, .026), (.92, .015), (1, .012)])
    low = g([(0, .003), (.1, .012), (.3, .022), (.45, .028), (.6, .026), (.78, .02), (.92, .013), (1, .01)]); thin = g([(0, .003), (.1, .009), (.3, .012), (.4, .012), (1, .008)]); half = (nu + 1) // 2; q = np.sin(np.linspace(-PI / 2, PI / 2, half)); rows = []
    for sg, Q in ((1, q), (-1, q[::-1][1:])):
        for k in Q:
            x = k * w; e = np.sqrt(max(0, 1 - k * k)); b_ = np.sqrt(np.clip(1 - (x / bw)**2, 0, 1)); body = up if sg > 0 else low; h = ((body * b_)**3 + (thin * e)**3)**(1 / 3); rows.append(np.stack([x, .5 - s, sg * h * (1 if sg > 0 else .9)], -1))
    P = np.stack(rows, 0); above = (half - .5) / (nu - 1)
    def paint(p, u, v):
        S, x, y = .5 - p[..., 1], p[..., 0], p[..., 1]; ax = np.abs(x); n = fbm(p, 8, 2); c = mix(np.broadcast_to(hexc('#4d4739'), p.shape), hexc('#665d4b'), sstep(.35, .7, n) * .7) * (.88 + .24 * fbm(p, 50, 3))[..., None]
        k = np.interp(S, s, np.arange(nv) / (nv - 1)); wide = np.interp(S, s, bw); row = np.clip(ax / np.maximum(wide, .01), 0, 3)
        spot = np.zeros(ax.shape)  # rows of spots along the back and tail, which spread out over the fins
        for i, at in enumerate((.18, .5, .82)): step = .026; spot = np.maximum(spot, (S < (.98, .72, .56)[i]) * (S > .0) * ( 1 - sstep(.0042, .0062, np.hypot(((S + step * .5 * (i % 2)) % step) - step / 2, (row - at) * wide))))
        spot = spot * sstep(.36, .42, S); far = (1 - sstep(.18, .27, cells(p * np.array([1, 1, 0]), 34, 7))) * sstep(.17, .24, S) * (1 - sstep(.4, .46, S)) * sstep(.02, .05, ax); c = mix(c, hexc('#d6d1c2'), np.maximum(spot, far * (np.hypot(ax - .068, y - .215) > .03)) * .85)
        eye_ = np.hypot(ax - .068, y - .215); ring = np.hypot(ax - .068 - .017 * np.sign(ax - .068), y - .215 - .013 * np.sign(y - .215)); c = mix(c, hexc('#d6d1c2'), (1 - sstep(.0035, .005, ring)) * .85); c = mix(c, hexc('#1f1b16'), 1 - sstep(.0075, .012, eye_)); c = mix(c, hexc('#8d846e'), (1 - sstep(.05, .16, S)) * sstep(.012, .03, ax) * .5)
        b = np.broadcast_to(hexc('#cfcabd'), p.shape) * (.94 + .1 * n)[..., None]; mouth = np.exp(-((y - .322) / .0028)**2) * (1 - sstep(.038, .043, ax)); nose = np.exp(-((y - .352 - .4 * (ax - .03)) / .004)**2) * band(ax, .033, .012, .004)
        gills = np.max([np.exp(-((y - .262 + .017 * i) / .0018)**2) * band(ax, .066 - .003 * i, .011, .003) for i in range(5)], 0); b = mix(b, hexc('#4a3b36'), np.clip(mouth + nose + gills * .8, 0, 1)); return np.where((u <= above)[..., None], c, b)
    m.add(P, paint, 1.0, lambda p, u, v: noise(p * np.array([1, .5, 1]), 380) * .2 + fbm(p, 60, 3) * .25, True)
    mid = [(float(a), float((b - c) / 2)) for a, b, c in zip(s[::8], up[::8], low[::8])]; m._w, m._h, m._c = [(float(a), float(b)) for a, b in zip(s[::8], bw[::8])], [(float(a), float((b + c) / 2)) for a, b, c in zip(s[::8], up[::8], low[::8])], mid
    f = tint('#6a6150', '#8b8270', .55, .4); m.fin(.455, .535, 0, *blade(.105, .8), f, thick=.012); m.fin(.7, .755, 0, *blade(.068, .85), f, thick=.009)
    m.foil(lambda a: m.surf(.475 + .085 * a, 1.95, .2), [1, -.3, -.16], [(0, .03), (.2, .062), (.45, .06), (.75, .035), (1, .018)], [(0, .02), (.4, .035), (1, .05)], tint('#6a6150'), thick=.01, mirror=True)
    m.tail(.955, .105, [(0, .17), (.1, .152), (.25, .108), (.42, .06), (.55, .045), (.7, .066), (.85, .092), (1, .1)], f, thick=.011)
    for sg in (1, -1):
        c = np.array([sg * .036, .335, .0275]); m.ball(c - [0, .0, .003], (.0095, .0125, .0085), plain('#6b6250', '#4d4638', 60), nu=18, nv=14, share=.015)
        m.ball(c + [sg * .0035, .001, .0015], (.0072, .009, .0062), lambda p, v, u, c=c: mix(np.broadcast_to(hexc('#0a0a0a'), p.shape), hexc('#8d8055'), sstep(.5, .7, np.hypot(p[..., 1] - c[1] - .001, p[..., 2] - c[2] - .0015) / .0075)), nu=18, nv=14, share=.015)
        q_ = c + [sg * .006, -.021, .0025]; m.ball(q_, (.006, .0085, .0028), plain('#15110e'), nu=14, nv=10, share=.01)  # the breathing hole behind the eye
    return m.build('giant-guitarfish', 'skin', 120, .4, rough=.6)

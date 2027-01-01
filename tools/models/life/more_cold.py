"""Seven Creatures of issue #377 from cold water: the Antarctic Peninsula, Lancaster Sound and Lake Baikal. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import eye
from life.arctic import Body, cone, down, feather, full, quill, split, tiles, trunk, webbed, wing
from life.bodies import arc, band, fan, forked, soft, spines, tint
from life.fresh import closed

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def grain(coat, much=.2):
    """Fine streaks along the feathers of the body."""
    return lambda p, n: coat(p, n) * (1 - much / 2 + much * fbm(p * np.array([1, .35, 1]), 90, 3, 2))[..., None]


def scaled(p, rows, cols):
    """The small feathers of a body: 1 at their edges. They are not in straight rows, because real ones are not."""
    q = p + .016 * np.stack([fbm(p, 15, 11) - .5, fbm(p, 15, 12) - .5, fbm(p, 15, 13) - .5], -1) * 2; x = np.arctan2(q[..., 0], q[..., 2]) / PI; row = np.floor(x * rows)
    return sstep(.32, .02, tiles(p, x, .5 - q[..., 1] + .017 * (row % 2), cols, rows)) * (.5 + 1. * fbm(p, 50, 14))


def look_at(b, at, s, a, r, iris, pupil=.8, sink=.45, white='#0b0a0a', ahead=.3, up=.15):
    """A pair of eyes that sit in the skin of the head."""
    for sg in (1, -1): d = np.array([sg, ahead, up]); d /= np.linalg.norm(d); eye(b.hard, at(s, a, 0) * [sg, 1, 1] - d * r * sink, r, d, iris, pupil=pupil, white=white)


def held(b, name, parts):
    """Lets one joint move the last pieces that were added."""
    w = [0., b.joints.at(name), 1.]
    for q in b.hard.parts[-parts:]: q['move'] = lambda p: np.broadcast_to(w, (len(p), 3)).copy()


def coverts(b, y, z, half, n, long, wide, paint, under=None, fan_=.35):
    """Short feathers over and under the root of the tail, so that the body runs into it."""
    for up in (1, -1):
        for i in range(n): x = (i - (n - 1) / 2) / ((n - 1) / 2); feather(b, (x * half, y, z + up * .007 - .004 * abs(x)), (x * fan_, -1, .02), (x * .25, 0, up), long * (1 - .18 * x * x), wide, paint if up > 0 else under or paint, tip=.5)


# --- birds ----------------------------------------------------------------------------------------------
@life('wilsons-storm-petrel')
def _():
    # Oceanites oceanicus: sooty brown, with a broad white rump that runs down its sides, a pale bar across each wing, a square tail, and long thin
    # black legs that hang down to the water, with yellow webs between the toes.
    b = Body(); W = [(0, .012), (.04, .043), (.09, .066), (.15, .072), (.23, .067), (.34, .083), (.48, .09), (.64, .077), (.82, .05), (1, .03)]; H = [(0, .013), (.04, .045), (.09, .07), (.15, .077), (.23, .07), (.34, .084), (.48, .088), (.64, .073), (.82, .043), (1, .017)]
    at = trunk(b, W, H, [(0, .012), (.1, .026), (.2, .02), (.35, .0), (.55, -.008), (.8, .002), (1, .016)], y0=.445, y1=-.21)
    horn = lambda p, t, a: mix(full('#17161a', p), hexc('#3b3a40'), sstep(.3, .0, np.abs(a - .5) * 2 - .55) * .5)
    cone(b.hard, [(0, .42, .012), (0, .446, .009), (0, .472, .003), (0, .486, -.005), (0, .49, -.018)], [(0, .0155), (.35, .0098), (.7, .007), (.88, .0048), (1, .001)], [(0, .0155), (.35, .0098), (.7, .0082), (.88, .0062), (1, .001)], split(b, horn, .013), nu=20, nv=30, share=.04)
    cone(b.hard, [(0, .43, .018), (0, .449, .0185), (0, .463, .013)], [(0, .0062), (.8, .0054), (1, .004)], [(0, .0058), (.8, .005), (1, .0034)], lambda p, t, a: mix(full('#1b1a1e', p), hexc('#050505'), sstep(.9, .96, t)), nu=14, nv=12, share=.015)  # the tube of its nostrils
    for i in range(12):  # the tail opens like a fan, with a square end
        x = (i - 5.5) / 5.5; feather(b, (x * .03, -.17, .018 - .005 * abs(x)), (x * .5, -1, .06), (x * .22, 0, 1), .315 - .012 * x * x + .03 * abs(x), .034, quill('#1b1716', '#131010', .7), tip=.16)
    white = quill('#efede8', None, dark=.08); coverts(b, -.145, .018, .024, 9, .105, .024, white, quill('#3a2f2a', None))
    brown = lambda p: mix(full('#2c2320', p), hexc('#453730'), fbm(p, 24, 6))
    for sg in (1, -1):
        def above(p, s, k): bar = np.exp(-((k - .66 + .12 * s) / .19)**2) * (1 - sstep(.42, .62, s)) * sstep(.02, .1, s); return mix(mix(mix(brown(p), hexc('#16110f'), sstep(.3, .0, tiles(p, s, k, 7, 24)) * .5), hexc('#b39f8c'), bar * .95 * (.6 + .4 * tiles(p, s, k, 7, 24))), hexc('#1e1817'), sstep(.5, .9, s) * .6)
        below = lambda p, s, k: mix(full('#332a26', p), hexc('#5c5049'), sstep(.35, .7, k) * .5)
        prim = lambda k: quill('#2b2320' if k < .5 else '#211b19', '#191413', .8, inner='#4a3e37')
        wing(b, sg, [(.055, .2, .035), (.2, .27, .085), (.38, .285, .105), (.63, .2, .09), (.84, .07, .065)], [(0, .2), (.25, .16), (.42, .12), (.7, .07), (1, .02)], [(0, .03), (.25, .022), (.45, .016), (.75, .009), (1, .003)], [(0, .0), (.3, .05), (.45, .22), (.68, .66), (.87, .92), (1, 1.)], [(.02, .14), (.34, .5)], above, below, 27,
             [(0, .15), (.3, .17), (.5, .21), (.7, .3), (.9, .32), (1, .27)], [(0, .054), (.5, .052), (.8, .042), (1, .028)], prim, amp=(.5, .34), first=.07, bend=-.05)
        j = f'leg{sg}'; f = f'foot{sg}'; hip = np.array([sg * .034, -.04, -.046]); knee = np.array([sg * .05, -.105, -.16]); heel = np.array([sg * .056, -.085, -.385]); b.joint(j, hip, (1, 0, 0), amp=.3, phase=sg * PI / 2, freq=2, bias=-.1, rest=-.1); b.joint(f, heel, (1, 0, 0), j, amp=.3, phase=sg * PI / 2 + 1.2, freq=2)
        skin = lambda p, t, a: full('#1a1718', p) * (.8 + .5 * fbm(p, 120, 2))[..., None]
        cone(b.hard, [hip, (hip + knee) / 2, knee], [(0, .018), (.5, .012), (1, .0075)], None, lambda p, t, a: mix(brown(p), hexc('#1a1718'), sstep(.55, .75, t)), nu=10, nv=10, share=.01); cone(b.hard, [knee, (knee + heel) / 2 + [0, -.006, 0], heel], [(0, .0082), (.1, .0062), (.9, .0055), (1, .0075)], None, skin, nu=9, nv=16, share=.015); held(b, j, 2)
        webbed(b, heel, (sg * .12, 1, -.34), (0, .3, 1), .125, '#1d191a', joint=f)
        def yellow(p, u, v): toe = np.abs(((u * 2) % 1) - .5) * 2; return mix(full('#e3b02c', p), hexc('#211b18'), np.maximum(sstep(.84, .93, v), sstep(.7, .95, toe)))
        b.hard.parts[-1]['paint'] = yellow
    look_at(b, at, .1, 1.1, .0135, '#120e0d', pupil=.85)
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 30, 2) - .5; c = brown(p); c = mix(c, hexc('#1f1a19'), sstep(.27, .36, y) * .45); c = mix(c, hexc('#4b3f38'), sstep(.0, -.9, n[..., 2]) * .5)
        c = mix(c, hexc('#57483e'), scaled(p, 22, 34) * .4 * sstep(.33, .25, y)); rump = sstep(-.055, -.07, y + w * .03) * sstep(-.045, -.02, z + w * .02); return mix(c, hexc('#f1efea'), rump)
    return b.build('wilsons-storm-petrel', grain(coat, .3), voxel=.0042, soft=3, relief=down, bump=.55, rough=.68)


@life('southern-giant-petrel')
def _():
    # Macronectes giganteus, a dark-form adult: a pale head and neck that run into a scaly grey-brown body with a humped back, a very heavy bill of
    # pale plates with long nostril tubes on top and a green tip, and long, narrow, stiff wings.
    b = Body(); W = [(0, .02), (.03, .039), (.08, .055), (.13, .057), (.2, .054), (.31, .08), (.46, .109), (.6, .107), (.76, .086), (.9, .056), (1, .03)]; H = [(0, .022), (.03, .042), (.08, .058), (.13, .059), (.2, .056), (.31, .082), (.46, .109), (.6, .104), (.76, .076), (.9, .045), (1, .018)]
    at = trunk(b, W, H, [(0, -.004), (.08, .012), (.2, .006), (.32, -.004), (.48, .002), (.7, -.002), (1, .01)], y0=.405, y1=-.34)
    L = hexc('#57584a')
    def plates(p, t, a):
        k = np.abs(a - .5) * 2; c = mix(full('#b9a97c', p), hexc('#9c8d66'), fbm(p, 40, 3)); c = mix(c, hexc('#8c9a6c'), sstep(.74, .84, t)); seam = np.exp(-((t - .74) / .012)**2) + np.exp(-((k - .72) / .03)**2) * (t < .74) + np.exp(-((k - .28) / .03)**2) * (t < .8) * .7; return mix(c, L, np.clip(seam, 0, 1) * .75)
    cone(b.hard, [(0, .372, -.001), (0, .41, -.003), (0, .45, -.005), (0, .477, -.006), (0, .492, -.013), (0, .497, -.032)], [(0, .0285), (.3, .0225), (.58, .0175), (.78, .0165), (.92, .011), (1, .002)], [(0, .034), (.3, .027), (.58, .0215), (.78, .0225), (.92, .014), (1, .002)], split(b, plates, .012, '#3b382d'), nu=30, nv=48, share=.08)
    cone(b.hard, [(0, .385, .024), (0, .41, .0285), (0, .438, .025), (0, .448, .0215)], [(0, .0135), (.5, .0145), (.9, .0135), (1, .011)], [(0, .011), (.5, .0125), (.9, .0115), (1, .0085)], lambda p, t, a: mix(mix(full('#b3a47a', p), L, np.exp(-((a - .0) / .03)**2) * .6 + np.exp(-((a - 1.) / .03)**2) * .6), hexc('#12110f'), sstep(.94, .975, t)), nu=20, nv=22, share=.04)  # the tubes
    for i in range(14): x = (i - 6.5) / 6.5; feather(b, (x * .034, -.29, .012 - .005 * abs(x)), (x * .46, -1, .02), (x * .2, 0, 1), .235 - .055 * x * x, .031, quill('#4a4038', '#37302a', .75, edge='#6a5d51'), tip=.34)
    for_tail = quill('#55493f', '#4a4038', .75, edge='#7d7165'); coverts(b, -.265, .014, .03, 9, .11, .027, for_tail)
    scaly = lambda p: mix(mix(full('#4a4038', p), hexc('#85786b'), scaled(p, 24, 36) * .5), hexc('#6d6156'), fbm(p, 34, 6) * .7)
    for sg in (1, -1):
        def above(p, s, k): c = mix(full('#54493f', p), hexc('#8a7d70'), sstep(.42, .05, tiles(p, s, k, 8, 34)) * .5); c = mix(c, hexc('#a89c8f'), (1 - sstep(.03, .14, k)) * (1 - sstep(.5, .8, s)) * .6); return mix(c, hexc('#3d342e'), sstep(.55, .95, s) * .6)
        below = lambda p, s, k: mix(full('#6b6057', p), hexc('#a0968b'), (1 - sstep(.08, .25, k)) * .55 + sstep(.4, .05, tiles(p, s, k, 6, 30)) * .2)
        prim = lambda k: quill('#4a3f37' if k < .55 else '#3b322c', '#2b2521', .8, edge='#6e6155' if k < .5 else None, inner='#85796d')
        wing(b, sg, [(.055, .145, .04), (.22, .2, .068), (.45, .215, .075), (.69, .13, .062), (.92, -.02, .04)], [(0, .17), (.25, .13), (.45, .095), (.7, .06), (1, .018)], [(0, .03), (.25, .023), (.45, .017), (.75, .009), (1, .003)], [(0, .0), (.35, .05), (.5, .24), (.7, .7), (.88, .97), (1, 1.06)], [(.02, .14), (.38, .54)], above, below, 32,
             [(0, .1), (.3, .11), (.5, .135), (.7, .185), (.9, .2), (1, .175)], [(0, .04), (.5, .038), (.8, .03), (1, .017)], prim, amp=(.34, .22), first=.07, bend=-.04)
        webbed(b, (sg * .034, -.3, -.022), (sg * .1, -1, .03), (0, 0, 1), .1, '#5d5650', shin=(sg * .034, -.22, -.034))
    look_at(b, at, .1, 1.06, .0098, '#9b9184', pupil=.55)
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 20, 2) - .5; c = scaly(p); c = mix(c, hexc('#756a60'), sstep(.0, -.8, n[..., 2]) * .6)
        head = sstep(.13, .33, y + w * .12 - z * .2) * .95; pale = mix(full('#aea28f', p), hexc('#6b6053'), sstep(.38, .7, fbm(p * np.array([1, .5, 1]), 70, 7)) * (1 - .55 * sstep(.27, .38, y))); c = mix(c, pale, head); e = at(.1, 1.06)
        return mix(c, hexc('#6a6056'), np.exp(-(((y - e[1] - .012) / .012)**2 + ((z - e[2]) / .008)**2)) * .5)
    return b.build('southern-giant-petrel', grain(coat), voxel=.004, soft=3, relief=down, bump=.6, rough=.68)


@life('ivory-gull')
def _():
    # Pagophila eburnea, an adult: all white and shaped like a plump pigeon, with a round head, a dark eye, a short blue-grey bill with a yellow-orange tip, and short black legs.
    b = Body(); W = [(0, .014), (.04, .034), (.1, .051), (.17, .057), (.25, .06), (.36, .083), (.5, .096), (.66, .086), (.84, .053), (1, .026)]; H = [(0, .015), (.04, .037), (.1, .056), (.17, .061), (.25, .064), (.36, .086), (.5, .096), (.66, .081), (.84, .046), (1, .016)]
    at = trunk(b, W, H, [(0, .004), (.1, .018), (.2, .012), (.36, -.006), (.55, -.012), (.8, .0), (1, .014)], y0=.437, y1=-.24)
    def horn(p, t, a): c = mix(full('#6d8593', p), hexc('#93a58a'), sstep(.3, .6, t)); c = mix(c, hexc('#dfae3a'), sstep(.55, .7, t)); return mix(c, hexc('#e2632a'), sstep(.8, .92, t))
    cone(b.hard, [(0, .408, .004), (0, .435, .003), (0, .468, .001), (0, .49, -.003), (0, .5, -.012)], [(0, .0175), (.35, .0125), (.7, .0078), (.9, .0045), (1, .0008)], [(0, .0195), (.35, .0145), (.66, .0115), (.88, .0075), (1, .001)], split(b, horn, .013, '#39434a'), nu=22, nv=34, share=.05)
    V = '#e9e9e6'
    for i in range(12): x = (i - 5.5) / 5.5; feather(b, (x * .03, -.2, .014 - .004 * abs(x)), (x * .42, -1, .02), (x * .2, 0, 1), .305 - .045 * x * x, .035, quill(V, None, edge='#f7f7f5', dark=.1), tip=.22)
    coverts(b, -.16, .016, .028, 9, .135, .028, quill(V, None, edge='#f7f7f5', dark=.08))
    for sg in (1, -1):
        smooth = lambda p, s, k: mix(full(V, p), hexc('#bfc4c9'), sstep(.34, .0, tiles(p, s, k, 7, 30)) * .42)
        under = lambda p, s, k: mix(full('#e2e3e2', p), hexc('#c0c4c8'), sstep(.34, .0, tiles(p, s, k, 6, 26)) * .3)
        prim = lambda k: quill('#e6e6e3', None, edge='#f8f8f6', inner='#d3d6d8', dark=.12)
        wing(b, sg, [(.038, .2, .03), (.19, .275, .07), (.41, .3, .09), (.77, .155, .08), (1.06, -.055, .055)], [(0, .17), (.25, .13), (.42, .095), (.7, .055), (1, .016)], [(0, .024), (.25, .018), (.45, .014), (.75, .008), (1, .003)], [(0, .0), (.3, .04), (.43, .22), (.66, .7), (.86, .97), (1, 1.05)], [(.02, .12), (.33, .5)], smooth, under, 29,
             [(0, .15), (.3, .17), (.47, .2), (.7, .27), (.9, .29), (1, .26)], [(0, .05), (.5, .048), (.8, .038), (1, .021)], prim, amp=(.5, .34), first=.07, bend=-.05)
        webbed(b, (sg * .032, -.15, -.056), (sg * .06, -1, .04), (0, .05, 1), .066, '#1b1a1c', shin=(sg * .03, -.055, -.055)); n = f'leg{sg}'; b.joint(n, (sg * .03, -.055, -.055), (1, 0, 0), amp=.06, phase=sg); held(b, n, 5)
    look_at(b, at, .105, 1.1, .0118, '#1c1210', pupil=.8, white='#5a1d1a')
    def coat(p, n):
        y, z = p[..., 1], p[..., 2]; c = mix(full('#ededea', p), hexc('#c9ced3'), sstep(.0, -.9, n[..., 2]) * .45 + (1 - tiles(p, np.arctan2(p[..., 0], z) / PI, .5 - y, 30, 16)) * .1); e = at(.105, 1.1); return mix(c, hexc('#b9b9b6'), np.exp(-(((y - e[1] - .02) / .012)**2 + ((z - e[2]) / .009)**2)) * .4)
    return b.build('ivory-gull', grain(coat, .1), voxel=.0036, soft=3, relief=down, bump=.6, rough=.6)


@life('long-tailed-duck')
def _():
    # Clangula hyemalis, the drake in summer, afloat: a dark brown head, neck and breast, a pale patch round the eye, long black back feathers with
    # broad chestnut edges, white flanks, a stubby dark bill with a pink band, and two very long black tail feathers.
    b = Body(); s = np.linspace(0, 1, 30); W = [(0, .04), (.06, .083), (.16, .118), (.32, .139), (.5, .141), (.68, .123), (.84, .086), (1, .034)]; H = [(0, .04), (.06, .074), (.16, .098), (.32, .108), (.5, .105), (.68, .09), (.84, .062), (1, .022)]; C = [(0, .002), (.16, -.004), (.5, -.004), (.8, .012), (1, .032)]
    b.loft(np.stack([0 * s, .36 - .54 * s, curve(C, s)], -1), W, H, tag='body', nu=60, nv=90)
    b.joint('neck', (0, .3, .06), (1, 0, 0), amp=.07, freq=2, phase=.4, rest=.05); b.joint('head', (0, .345, .15), (1, 0, 0), 'neck', amp=.08, freq=2, phase=-1.); up = [(.15, .45, 'neck'), (.7, .95, 'head')]; hd = [(-2, -1, 'head')]
    b.loft([(0, .255, .01), (0, .312, .066), (0, .34, .118), (0, .35, .158)], [(0, .1), (.3, .08), (.65, .056), (1, .05)], [(0, .1), (.3, .08), (.65, .06), (1, .056)], move=up, up=(0, 1, 0), tag='neck')
    b.ball((0, .352, .171), (.0525, .068, .0585), move='head', tag='head'); b.ball((0, .33, .155), (.046, .054, .052), move='head', tag='head'); b.loft([(0, .37, .166), (0, .402, .156), (0, .428, .149)], [(0, .041), (.6, .03), (1, .021)], [(0, .047), (.6, .035), (1, .024)], move=hd, tag='head'); n0 = len(b.hard.parts)
    def horn(p, t, a): k = np.abs(a - .5) * 2; c = full('#25262a', p); c = mix(c, hexc('#e08d8c'), band(t + .1 * (k < .5), .6, .14, .05) * sstep(.25, .4, k)); return mix(c, hexc('#1b1b1e'), sstep(.84, .9, t))
    cone(b.hard, [(0, .408, .15), (0, .437, .144), (0, .469, .134), (0, .493, .126)], [(0, .0235), (.4, .0215), (.75, .0205), (.93, .0145), (1, .002)], [(0, .0265), (.4, .0195), (.75, .0115), (1, .002)], split(b, horn, .013, '#0d0d0e'), nu=26, nv=30, share=.05)
    for sg in (1, -1): d = np.array([sg, .24, .12]); d /= np.linalg.norm(d); eye(b.hard, np.array([sg * .0468, .376, .181]) - d * .0035, .0088, d, '#b5713a', pupil=.5, white='#3a1f14')
    for q in b.hard.parts[n0:]: q['move'] = lambda p, w=[0., 2., 1.]: np.broadcast_to(w, (len(p), 3)).copy()
    dark = quill('#231a17', '#151010', .8); rust = lambda p, s, t: mix(full('#1d1613', p), hexc('#a9652f'), sstep(.22, .5, np.abs(s)) * sstep(.1, .25, t) * (1 - sstep(.97, 1, t) * .5)) * (.85 + .3 * fbm(p, 90, 3))[..., None]
    for sg in (1, -1):
        # The folded wing is a shield of small dark feathers, and the long back feathers hang over it.
        ns, na = 40, 16; k = np.linspace(0, 1, ns); a = np.linspace(-.72, .5, na); y = .275 - .39 * k; wd = curve([(0, .05), (.2, .114), (.5, .131), (.8, .108), (1, .06)], k) + .009; hg = curve([(0, .05), (.2, .08), (.5, .086), (.8, .072), (1, .04)], k); zc = curve([(0, .014), (.5, .012), (1, .03)], k)
        lift = np.cos(a / .72 * PI / 2 * .98)[:, None]**.5 * .009; an = 1.1 - a[:, None] * (.9 * np.sin(PI * np.clip(k * .9 + .08, 0, 1))**.6)[None]; P = np.stack([sg * (wd[None] + lift) * np.sin(an), np.broadcast_to(y, (na, ns)), zc[None] + (hg[None] + lift) * np.cos(an)], -1)
        b.hard.add(P, lambda p, u, v: mix(full('#2b201b', p), hexc('#5a4030'), sstep(.35, 0, tiles(p, u * .5, v, 9, 9)) * .7), .15, bump=lambda p, u, v: tiles(p, u * .5, v, 9, 9))
        for i in range(6): t = i / 5; feather(b, (sg * (.103 - .016 * t), -.0 - .07 * t, .072 - .035 * t), (-sg * (.13 + .16 * t), -1, -.02 + .1 * t), (sg * (.35 + .4 * t), 0, 1), .175 - .035 * t, .016, dark, bend=-sg * .06)
        for row in range(3):
            for i in range(5): t = i / 4; feather(b, (sg * (.022 + .068 * t), .215 - .07 * row - .03 * t, .101 - .025 * t + .004 * (2 - row)), (sg * (.1 - .05 * row), -1, -.06 - .03 * row), (sg * (.25 + .75 * t), 0, 1), .15 + .025 * row, .0185, rust, bend=-sg * .05, tip=.5)
        j = f'leg{sg}'; b.joint(j, (sg * .055, .05, -.085), (1, 0, 0), amp=.5, phase=0 if sg > 0 else PI, bias=.1); webbed(b, (sg * .056, -.02, -.1), (sg * .15, -1, -.02), (0, .05, 1), .1, '#6f7478', joint=j, shin=(sg * .055, .04, -.085))
    for i in range(12): x = (i - 5.5) / 5.5; feather(b, (x * .027, -.15, .034 - .004 * abs(x)), (x * .34, -1, .1), (x * .3, 0, 1), .1 - .02 * abs(x), .015, quill('#e6e2da' if abs(x) > .5 else '#1d1715', None, edge='#f2efe9' if abs(x) > .5 else None))
    b.joint('tail', (0, -.16, .036), (1, 0, 0), amp=.06, phase=1., rest=-.05)
    for sg in (1, -1):
        t = np.linspace(0, 1, 16); w_ = np.linspace(-1, 1, 5); wd = .0125 * (1 - t)**.55 + .0009; Q = np.stack([sg * (.006 + .012 * t)[None] + w_[:, None] * wd[None], np.broadcast_to(-.15 - .345 * t, (5, 16)), (.04 + .018 * t + .07 * t**2)[None] - np.abs(w_)[:, None] * wd[None] * .35], -1)
        b.hard.add(Q, lambda p, u, v: quill('#161213')(p, u * 2 - 1, v), .03); held(b, 'tail', 1)
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 26, 2) - .5; c = mix(full('#ebe8e1', p), hexc('#c5bdb1'), fbm(p * np.array([1, .5, 1]), 34, 4) * .5 + .45 * sstep(-.02, .06, z)); deep = full('#2c1f1a', p)
        c = mix(c, deep, sstep(.17, .2, y + w * .05 + .35 * np.maximum(0, z) + .22 * np.maximum(0, -z))); c = mix(c, deep, sstep(.065, .08, z + w * .015)); c = mix(c, hexc('#211815'), sstep(-.05, -.08, y) * sstep(.018, .034, z) * sstep(.04, .025, x))
        patch = np.hypot((y - .383) / .034, (z - .175 + .16 * (y - .385)) / .026); face = (1 - sstep(.85, 1.08, patch + w * .12)) * (z > .1); c = mix(c, mix(full('#9f9285', p), hexc('#e6e1d8'), sstep(.38, .35, y) * .85 + np.exp(-(np.hypot(y - .376, z - .181) / .0155)**4) * .5), face * .97)
        return mix(c, hexc('#4a3a31'), sstep(.205, .222, z) * (y > .28) * .35)
    return b.build('long-tailed-duck', grain(coat), voxel=.0036, soft=3, relief=down, bump=.5, rough=.6)


# --- fish -----------------------------------------------------------------------------------------------
@life('antarctic-silverfish')
def _():
    # Pleuragramma antarctica: a slim, rather round body, pink with a silver shine, a large eye, a lower jaw that sticks out, one short and one long fin on its back, clear fins, and no line along its side.
    W = [(0, .006), (.03, .018), (.08, .032), (.15, .043), (.25, .049), (.4, .048), (.56, .039), (.74, .025), (.9, .012), (1, .008)]
    top = [(0, -.002), (.03, .013), (.08, .03), (.15, .047), (.26, .06), (.4, .063), (.56, .056), (.74, .042), (.9, .027), (1, .025)]
    bottom = [(0, -.014), (.03, -.028), (.08, -.041), (.15, -.053), (.26, -.065), (.4, -.069), (.56, -.06), (.74, -.041), (.9, -.024), (1, -.022)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#e9d3da'), band(k, .0, .16, .3) * sstep(.2, .3, s) * .65); c = mix(c, hexc('#d3e0ea'), (1 - sstep(.17, .24, s)) * sstep(.05, .1, s) * sstep(.4, .1, k) * .6); c = mix(c, hexc('#3f3846'), (1 - sstep(.05, .2, s)) * sstep(.1, .6, k) * .6 + (1 - sstep(.02, .06, s)) * .5)
        rows = .5 + .5 * np.sin(aa * 30); c = mix(c, hexc('#453f50'), (1 - sstep(.13, .26, cells(p * np.array([1, .8, 1]), 95, 3))) * sstep(.15, .6, k) * .65); c = c * (1 - .07 * rows * (s > .22))[..., None]; return mix(c, hexc('#c98e92'), np.exp(-(((s - .205) / .016)**2 + ((aa - 1.6) / .45)**2)) * .45)
    clear = tint('#a7a1ad', '#bdb8c2', .6, .3, rays=22, dark=.18); tail = tint('#8b8592', '#5d5765', .6, .3, rays=18, dark=.4)
    def jaw(m, f): m.tube([(0, .452, -.03), (0, .478, -.0235), (0, .497, -.0145), (0, .503, -.008)], [(0, .012), (.5, .0125), (.85, .0085), (1, .002)], lambda p, a, u: mix(full('#9d93a2', p), hexc('#4b4351'), sstep(.3, 1, a) * .8), nu=18, nv=20, share=.03, flat=1.0)
    return closed('antarctic-silverfish', W, top, bottom, '#5f586c', '#cfcad6', (.105, forked(.088, .3), .004), [(.33, .385, [(0, .035), (.25, .048), (.7, .03), (1, .012)], [(0, .02), (1, .03)]), (.44, .88, [(0, .028), (.08, .05), (.4, .046), (.8, .034), (1, .018)], [(0, .03), (1, .035)])], [(.47, .88, [(0, .022), (.1, .044), (.5, .04), (.85, .03), (1, .016)], [(0, .03), (1, .035)])],
                  (.222, .262, 1.62, .1, .085), (.215, .235, .05), clear, eye=(.096, 1.22, .0235, '#c8cfd8'), gill=.2, mark=mark, line=.28, soft=.35, scales=95, relief=.18, mouth=.06, shine=.15, rough=.26, tailfin=tail, lateral=0, grain=.03, extra=jaw, power=2.1)


@life('burbot')
def _():
    # Lota lota: a cod of fresh water, with a broad flat head, one barbel on the chin, tube-like nostrils, a short first fin, two long low fins that run to the round tail, and dark wavy blotches on yellow-brown.
    W = [(0, .022), (.025, .042), (.07, .059), (.13, .068), (.2, .07), (.3, .063), (.42, .054), (.58, .042), (.76, .027), (.9, .015), (1, .009)]
    top = [(0, .003), (.025, .016), (.07, .029), (.13, .043), (.2, .056), (.3, .065), (.44, .064), (.6, .055), (.76, .044), (.9, .034), (1, .026)]
    bottom = [(0, -.012), (.025, -.027), (.07, -.041), (.13, -.053), (.2, -.063), (.3, -.071), (.42, -.07), (.58, -.057), (.76, -.043), (.9, -.032), (1, -.025)]
    def worms(q, f): return np.maximum(1 - sstep(.03, .075, np.abs(fbm(q, f, 12, 2) - .5)), sstep(.57, .64, fbm(q, f * .8, 8, 3)))
    def net(p): q = p + .012 * np.stack([noise(p, 26, 3) - .5, noise(p, 26, 4) - .5, noise(p, 26, 5) - .5], -1) * 2; return worms(q * np.array([1, 1.3, 1]), 34)
    def mark(c, p, s, aa, n):
        k = np.cos(aa); m = net(p) * sstep(-.72, -.25, k); c = mix(c, hexc('#2b2012'), m * (.45 + .3 * sstep(.05, .25, s))); c = mix(c, hexc('#3d2f1a'), sstep(.52, .7, fbm(p, 90, 5)) * .4 * sstep(-.7, -.2, k)); return mix(c, hexc('#3a2c19'), sstep(.3, 1, k) * .45)
    def barred(p, a, b): c = tint('#8f7340', '#6b5026', .6, .3, rays=46, dark=.22)(p, a, b); c = mix(c, hexc('#2c2013'), worms(p * np.array([0, 1, 1]), 32) * .75); return mix(c, hexc('#a5642c'), sstep(.86, .94, b) * .75)
    paw = tint('#8a7348', '#3f301c', .5, .4, rays=13)
    def extra(m, f):
        m.tube([(0, .455, -.032), (0, .452, -.055), (0, .438, -.083)], [(0, .0052), (.5, .0035), (1, .0009)], plain('#d9c79c', '#b79f6c'), nu=9, nv=14, share=.012)
        for sg in (1, -1):
            a = m.surf(.03, .75, .05) * [sg, 1, 1]; m.tube([a, a + [sg * .003, .006, .008], a + [sg * .005, .011, .015]], [(0, .0042), (.7, .0032), (1, .0022)], plain('#8a7142', '#5f4b28'), nu=9, nv=8, share=.01)
        m.fin(.168, .196, 2.5, [(0, .05), (.2, .105), (.4, .07), (.8, .045), (1, .02)], [(0, .03), (.2, .075), (1, .03)], tint('#b9a878', '#d6c8a4', .6, .3, rays=7), mirror=True, thick=.006, share=.05)  # a narrow belly fin in front of the front fin, with one long ray
    return closed('burbot', W, top, bottom, '#7d6533', '#cbb98a', (.074, [(0, .045), (.12, .075), (.3, .095), (.5, .1), (.7, .095), (.88, .075), (1, .045)], .007), [(.37, .43, [(0, .018), (.3, .042), (.7, .038), (1, .012)], [(0, .01), (1, .025)], barred), (.455, .935, [(0, .018), (.06, .042), (.4, .047), (.78, .056), (.92, .044), (1, .008)], [(0, .012), (.8, .03), (1, .05)], barred)],
                  [(.54, .935, [(0, .014), (.08, .036), (.5, .042), (.8, .048), (.92, .038), (1, .008)], [(0, .012), (.8, .03), (1, .05)], barred)], (.225, .262, 1.75, .098, .085, paw), None, barred, eye=(.083, .9, .0115, '#b89a4c'), gill=.205, mark=mark, line=-.3, soft=.4, scales=190, relief=.16, mouth=.085, rough=.3, tailfin=barred, root='#5d4826', lateral=.25, power=2.15, extra=extra, tail_at=.972)


@life('eurasian-perch')
def _():
    # Perca fluviatilis: a deep body with a hump behind the head, six or seven dark bars that fork near the back, a tall spiny fin with a black spot at its back end, and orange-red fins below.
    W = [(0, .01), (.03, .028), (.08, .043), (.16, .055), (.28, .064), (.42, .061), (.58, .047), (.74, .029), (.88, .016), (1, .01)]
    top = [(0, .002), (.03, .029), (.08, .058), (.15, .09), (.23, .12), (.32, .134), (.42, .132), (.55, .108), (.7, .071), (.83, .044), (.93, .036), (1, .042)]
    bottom = [(0, -.026), (.03, -.048), (.08, -.07), (.16, -.095), (.28, -.112), (.4, -.122), (.52, -.112), (.64, -.088), (.76, -.06), (.87, -.04), (.95, -.036), (1, -.042)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#8a8840'), band(k, .1, .3, .35) * .62); wob = (fbm(p * np.array([0, 1, 1]), 16, 4) - .5) * .022
        for i, at in enumerate((.245, .345, .445, .545, .645, .745, .85)):
            fork = .017 * sstep(.35, .95, k) * (i % 2 == 1); w = .0185 - .001 * i; lean = at - .03 * k + .012; d = np.minimum(np.abs(s + wob - lean - fork), np.abs(s + wob - lean + fork)); c = mix(c, hexc('#1f2a1c'), (1 - sstep(w * .55, w * 1.25, d)) * sstep(-.62 + .12 * (i % 2), -.15, k) * .88)
        c = mix(c, hexc('#2c3420'), sstep(.55, .98, k) * .6); c = mix(c, hexc('#5f6a3c'), (1 - sstep(.17, .24, s)) * sstep(-.3, .3, k) * .5); a = s * 62; h = aa * 11 + .5 * (np.floor(a) % 2); return c * (.93 + .09 * np.clip(1 - np.hypot((a % 1) - .4, (h % 1) - .5) * 1.5, 0, 1) * (s > .2) + .1 * (s <= .2))[..., None]
    def sail(p, a, b): c = tint('#6d6f58', '#45493f', .7, .2, rays=14, dark=.5)(p, a, b); return mix(c, hexc('#101412'), np.exp(-(((a - .87) / .075)**2 + ((b - .5) / .26)**2)) * .97)
    red = tint('#b8532c', '#cc3f1f', .5, .3, rays=12, dark=.28); olive = tint('#8c8a55', '#a39a62', .6, .3, rays=14, dark=.35); rear = tint('#75492f', '#bb3a1d', .3, .4, rays=18, dark=.3)
    high = [(0, .07), (.1, .118), (.25, .138), (.45, .13), (.7, .1), (.9, .06), (1, .02)]; x = np.linspace(0, 1, 27); saw = [(float(k), float(curve(high, np.array([k]))[0]) * (1 if i % 2 == 0 else .88)) for i, k in enumerate(x)]  # a spine holds up each point
    return closed('eurasian-perch', W, top, bottom, '#434e28', '#cfccb2', (.15, forked(.145, .62), .006), [(.255, .55, saw, [(0, .03), (.5, .055), (1, .04)], sail), (.57, .755, [(0, .06), (.15, .1), (.5, .078), (.85, .052), (1, .02)], [(0, .03), (1, .045)], olive)],
                  [(.63, .745, [(0, .055), (.2, .1), (.6, .075), (1, .028)], [(0, .035), (1, .045)], red)], (.25, .285, 1.72, .115, .085, tint('#c9a45a', '#d8b878', .6, .3, rays=12)), (.285, .325, .115), red, eye=(.092, 1.12, .0185, '#d9a93a'), gill=.225, mark=mark, line=-.12, soft=.45, scales=62, relief=.2, mouth=.07, rough=.36, tailfin=rear, root='#5f4f30', grain=.02, tail_at=.97, lateral=.3)

"""Models of issue #377, the Galápagos and Cocos Island. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from mathutils.kdtree import KDTree
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, eye as eyeball, moves
from life.bodies import arc, band, bird, turtle
from life.mangrove import Swim, web
from life.sardinerun import preen

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


def beside(p, C, X, Z):
    """Which step of a middle line each point is closest to, and how far it is from it to the side and up."""
    kd = KDTree(len(C)); [kd.insert(c, i) for i, c in enumerate(C)]; kd.balance(); i = np.array([kd.find(q)[1] for q in p]); q = p - C[i]; return i, (q * X[i]).sum(1), (q * Z[i]).sum(1)


def tuck(colour, x=.02):
    """Feet held back in flight, flat against the feathers under the tail."""
    def add(b, body):
        under = lambda k, d: float(body.at(body.C, k) - body.at(body.H, k)) - d; at = lambda u, k, d: np.array([u, .5 - k, under(k, d)]); hide = plain(colour, None, 60)
        for sg in (1, -1):
            b.hard.tube([at(sg * x, .79, -.008), at(sg * x, .83, .001), at(sg * x, .87, .003)], [(0, .0058), (1, .0045)], hide, nu=8, nv=10, share=.008)
            for i in (-1, 0, 1): b.hard.tube([at(sg * x, .87, .003), at(sg * x + i * .007, .9, .004), at(sg * x + i * .011, .935, .003)], [(0, .0042), (.6, .0036), (1, .001)], hide, nu=6, nv=8, share=.006, flat=2.2)
    return add


def both(*f):
    def add(b, body): [g(b, body) for g in f]
    return add


# --- birds ----------------------------------------------------------------------------------------------
def booby(name, plumage, above, below, tail, horn, iris, legs):
    """A booby: a body like a torpedo, a thick neck that runs straight into a long cone of a bill, narrow pointed wings and a wedge of a tail."""
    W = [(0, .026), (.035, .042), (.085, .048), (.16, .049), (.24, .06), (.34, .088), (.46, .104), (.6, .097), (.76, .066), (.9, .036), (1, .013)]
    top = [(0, .029), (.03, .049), (.085, .063), (.16, .06), (.24, .06), (.34, .072), (.46, .08), (.6, .072), (.78, .046), (.9, .029), (1, .012)]
    bottom = [(0, -.016), (.03, -.027), (.085, -.037), (.16, -.049), (.24, -.066), (.34, -.091), (.46, -.102), (.6, -.091), (.78, -.05), (.9, -.021), (1, -.004)]
    def bill(b, body):  # two halves with a fine dark line between them, and no open nostrils
        def side(p, a, u): c = horn(p, a); return mix(c, c * .25, np.exp(-((p[..., 2] - (.0015 - .012 * a)) / .0016)**2) * .8)
        b.hard.tube([(0, .47, .013), (0, .54, .0095), (0, .62, .003), (0, .672, -.0045), (0, .688, -.0105)], [(0, .0285), (.25, .021), (.6, .0125), (.88, .0062), (1, .0008)], side, nu=20, nv=40, share=.06)
        b.hard.tube([(0, .47, -.005), (0, .54, -.006), (0, .62, -.0075), (0, .675, -.009)], [(0, .0235), (.3, .0165), (.7, .0085), (1, .0008)], side, nu=16, nv=30, share=.03)
    wings = dict(root=(.032, .15, .03), half=1.2, chord=[(0, .27), (.1, .285), (.28, .265), (.45, .235), (.62, .19), (.8, .13), (.93, .07), (1, .012)], line=[(0, 0), (.14, .035), (.3, .1), (.44, .135), (.58, .085), (.78, -.06), (1, -.3)], lift=[(0, 0), (.25, .075), (.5, .075), (1, -.04)], above=above, below=below, feathers=32, thick=.017, wrist=.43, flap=.3, fold=.2, glide=.03, slots=.22)
    return bird(name, W, top, bottom, plumage, wings, (.034, .05, .3, [(0, 1), (.35, .88), (.7, .62), (1, .4)], tail), bill, (.052, 1.06, .0088, iris), None, both(tuck(legs), preen(1.2)), voxel=.0036)


@life('nazca-booby')
def _():
    # Sula granti: white, with black-brown flight feathers and tail, a black mask round the base of an orange-pink bill, and yellow eyes.
    white, brown, ink = hexc('#eeece5'), hexc('#3a2b22'), hexc('#1a1716')
    def plumage(c, p, s, aa, n):
        mask = np.maximum((1 - sstep(.03, .04, s + (n - .5) * .01)) * sstep(.78, .9, aa), (1 - sstep(.06, .07, s + (n - .5) * .01)) * np.maximum(sstep(2.1, 2.5, aa), np.exp(-((aa - 1.1) / .2)**2))); return mix(mix(c * 0 + white, hexc('#cfc9bd'), sstep(.55, .8, n) * .35), hexc('#15161b'), mask)
    def above(t, c, p):
        edge = curve([(0, 1.1), (.05, 1.02), (.12, .68), (.3, .6), (.4, .44), (.47, .12), (.52, -.1), (1, -.1)], t) + .05 * np.sin(t * 32 * PI); dark = mix(np.broadcast_to(brown, p.shape), ink, sstep(.42, .56, t)); dark = mix(dark, hexc('#6a5444'), sstep(.3, .9, c) * (t < .5) * .25); return mix(np.broadcast_to(white, p.shape), dark, sstep(-.03, .03, c - edge))
    def below(t, c, p):
        cover = (1 - sstep(.42, .5, c + .03 * np.sin(t * 32 * PI))) * (1 - sstep(.38, .6, t)); feather = mix(np.broadcast_to(hexc('#a39a90'), p.shape), hexc('#211c1a'), np.clip(sstep(.62, .95, c) * .9 + sstep(.42, .85, t), 0, 1)); return mix(feather, white, cover)
    tail = lambda k, x, p: mix(np.broadcast_to(ink, p.shape), white, (1 - sstep(.45, .9, k)) * (1 - sstep(.45, .72, x)) * .95)
    horn = lambda p, a: mix(mix(flat(p, '#cf7448'), hexc('#e0913f'), sstep(.15, .6, a)), hexc('#c9a24a'), sstep(.75, 1, a)) * (.92 + .16 * fbm(p, 60))[..., None]
    return booby('nazca-booby', plumage, above, below, tail, horn, '#e3b52c', '#6d716d')


@life('cocos-booby')
def _():
    # Sula brewsteri, a male: brown, with a frosty head that darkens down the neck, a sharp line where the white belly starts, a grey-blue bill and green-yellow feet.
    brown = hexc('#513a2b'); dark = hexc('#281b15'); white = hexc('#eceae3')
    def plumage(c, p, s, aa, n):
        w = s + (n - .5) * .03; c = mix(c * 0 + hexc('#d9d3c8'), hexc('#8a674e'), sstep(.07, .15, w)); c = mix(c, hexc('#644735'), sstep(.14, .24, w)); c = mix(c, brown, sstep(.3, .5, w) * (1 - sstep(1.3, 1.5, aa))); belly = sstep(.318, .33, s + .03 * np.cos(aa) + (n - .5) * .016) * sstep(1.38, 1.46, aa) * (1 - sstep(.9, .95, s)); c = mix(c, white, belly)
        face = (1 - sstep(.036, .05, s + (n - .5) * .01)) * sstep(.7, .85, aa) + np.exp(-(((s - .052) / .016)**2 + ((aa - 1.06) / .24)**2)); return mix(c, hexc('#5c7382'), np.clip(face, 0, 1) * .9)
    def above(t, c, p): a = mix(np.broadcast_to(brown, p.shape), dark, sstep(.4, .75, t)); return mix(a, hexc('#7b5e47'), np.exp(-((c - .36) / .05)**2) * (1 - sstep(.35, .55, t)) * .4)
    def below(t, c, p):
        panel = sstep(.1, .2, c + .1 * t) * (1 - sstep(.56, .64, c + .03 * np.sin(t * 32 * PI))) * (1 - sstep(.4, .58, t)); base = mix(np.broadcast_to(hexc('#4b3b30'), p.shape), hexc('#7d6d60'), sstep(.5, .75, c) * (1 - sstep(.75, .98, t)) * .6); return mix(base, white, panel * .95)
    horn = lambda p, a: mix(flat(p, '#8fa0a6'), hexc('#b7b9a8'), sstep(.3, .9, a)) * (.92 + .16 * fbm(p, 60))[..., None]
    return booby('cocos-booby', plumage, above, below, lambda k, x, p: mix(np.broadcast_to(brown, p.shape), dark, sstep(.2, .7, k)), horn, '#4a3a2c', '#a8b37c')


@life('swallow-tailed-gull')
def _():
    # Creagrus furcatus: a dark grey head, a red ring round a very large eye, a white mark at the base of a drooping black bill with a pale tip,
    # a white triangle and black tips on grey wings, pink-red feet and a deeply forked white tail.
    W = [(0, .017), (.03, .034), (.08, .0465), (.13, .045), (.19, .039), (.26, .05), (.36, .074), (.48, .085), (.62, .078), (.78, .052), (.92, .027), (1, .01)]
    top = [(0, .018), (.025, .044), (.06, .066), (.11, .07), (.19, .053), (.26, .051), (.36, .06), (.5, .064), (.64, .057), (.8, .039), (.92, .026), (1, .012)]
    bottom = [(0, -.012), (.03, -.023), (.08, -.032), (.13, -.034), (.19, -.038), (.26, -.05), (.36, -.073), (.5, -.085), (.64, -.074), (.8, -.04), (.92, -.016), (1, -.002)]
    hood, grey, white, ink = hexc('#2f2f33'), hexc('#6d6e73'), hexc('#efeeea'), hexc('#17171a')
    def plumage(c, p, s, aa, n):
        w = s + (n - .5) * .012; c = mix(c * 0 + white, hexc('#d8d2d0'), sstep(1.5, .9, aa) * sstep(.16, .22, s) * .4); c = mix(c, grey, (1 - sstep(1.12, 1.32, aa)) * sstep(.235, .28, w) * (1 - sstep(.82, .89, w))); c = mix(c, hood, 1 - sstep(.163, .18, w - .02 * np.cos(aa)))
        return mix(c, hexc('#f4f2ec'), (1 - sstep(.014, .022, s)) * sstep(.5, .7, aa) * (1 - sstep(1.75, 1.95, aa)))
    def above(t, c, p):
        cover = 1 - sstep(.0, .035, c - curve([(0, 1.1), (.05, .85), (.2, .6), (.36, .36), (.47, .0), (.5, -.1), (1, -.1)], t)); a = mix(np.broadcast_to(white, p.shape), grey, cover); q = (t - .6) * 1.55 - c * .56 + .05 * np.sin(t * 28 * PI); black = sstep(0, .04, q); slot = sstep(.72, .9, np.abs(((t * 28) % 1) - .5) * 2) * sstep(.25, .45, c) * (1 - sstep(.93, .97, t)); return mix(a, ink, black * (1 - slot * .8))
    def below(t, c, p):
        q = (t - .76) * 1.6 - (1 - c) * .5; a = mix(np.broadcast_to(white, p.shape), hexc('#b9b7b4'), sstep(.5, .9, t) * .5 + sstep(.42, .5, c) * .12); return mix(a, ink, sstep(.0, .06, q) * .95)
    def bill(b, body):
        def horn(p, a, u): return mix(mix(flat(p, '#1b1b1e'), hexc('#4b4b4f'), sstep(.55, .8, fbm(p, 40, 2)) * .4), hexc('#c9ccc4'), sstep(.68, .76, a))
        b.hard.tube([(0, .478, .0075), (0, .525, .005), (0, .562, .0), (0, .587, -.0095), (0, .593, -.0185)], [(0, .0165), (.3, .0125), (.65, .0095), (.88, .0055), (1, .0006)], horn, nu=16, nv=34, share=.05)
        b.hard.tube([(0, .478, -.005), (0, .525, -.0055), (0, .56, -.0085), (0, .578, -.0125)], [(0, .013), (.4, .0085), (.75, .0066), (1, .0008)], horn, nu=14, nv=24, share=.03)
    def extra(b, body):  # the bare red ring
        q = b.hard.surf(.062, 1.12, .06); d = np.array([1, .12, .08]); d /= np.linalg.norm(d); u = np.cross([0, 0, 1.], d); u /= np.linalg.norm(u); v = np.cross(d, u); r = .0128
        for sg in (1, -1):
            ring = [(q + d * .0042 + u * math.cos(k) * r * 1.1 + v * math.sin(k) * r * .92) * [sg, 1, 1] for k in np.linspace(0, 2 * PI, 22)]; b.hard.tube(ring, [(0, .003), (1, .003)], plain('#f2401a', '#d23212', 80, .4), nu=8, nv=44, share=.02)
        preen(1.36)(b, body)
    wings = dict(root=(.028, .14, .026), half=1.36, chord=[(0, .27), (.1, .285), (.3, .262), (.46, .228), (.64, .176), (.82, .112), (.94, .056), (1, .01)], line=[(0, 0), (.15, .045), (.32, .11), (.44, .135), (.6, .075), (.8, -.07), (1, -.27)], lift=[(0, 0), (.25, .07), (.5, .07), (1, -.03)], above=above, below=below, feathers=28, thick=.014, wrist=.43, flap=.36, fold=.24, glide=.04, slots=.2)
    tail = lambda k, x, p: mix(np.broadcast_to(white, p.shape), hexc('#c9c8c6'), sstep(.1, 0, k) * .4)
    return bird('swallow-tailed-gull', W, top, bottom, plumage, wings, (.034, .12, .27, [(0, .6), (.45, .7), (.8, .88), (1, 1)], tail), bill, (.062, 1.12, .0125, '#2c1712'), None, both(tuck('#c9504a', .016), extra), voxel=.0033)


# --- a turtle -------------------------------------------------------------------------------------------
def plates(x, s):
    """How far a point of the shell is from the nearest seam: a row along the middle, seven plates at each side, and a row round the rim."""
    a = np.abs(x); seeds = [(0, k) for k in (.06, .2, .35, .5, .65, .79, .93)] + [(.56, k) for k in (.13, .255, .38, .505, .63, .755, .88)]; d = np.stack([np.hypot((a - u) * (.62 if u else .78), (s - k) * (1.55 if u else 1.25)) + .03 * np.sin(u * 40 + k * 17) for u, k in seeds], 0); d.sort(0)
    inner = (d[1] - d[0]) * .5; rim = .86; edge = np.abs(a - rim) * .5; side = np.abs((s * 13) % 1 - .5) / 13; return np.where(a < rim, np.minimum(inner, edge), np.minimum(edge, side))


@life('olive-ridley-turtle')
def _():
    EYE = np.array([.05, .338, .03])
    # Lepidochelys olivacea: a broad, nearly round, olive-grey shell with six or more plates at each side, a large pale grey head with a hooked beak, and short strong flippers.
    W = [(0, .075), (.03, .135), (.1, .205), (.22, .266), (.38, .292), (.54, .285), (.7, .24), (.84, .165), (.94, .09), (1, .02)]
    top = [(0, .034), (.05, .064), (.15, .1), (.3, .128), (.45, .132), (.62, .112), (.78, .078), (.9, .042), (1, .008)]
    bottom = [(0, -.03), (.06, -.052), (.2, -.07), (.4, -.074), (.62, -.062), (.82, -.038), (.94, -.016), (1, -.006)]
    def skin(p, n):
        v = cells(p, 46, 3); w = cells(p, 88, 4); head = sstep(.235, .27, p[..., 1]) * (np.abs(p[..., 0]) < .09); limb = mix(flat(p, '#4f5248'), hexc('#363a34'), sstep(.38, .66, fbm(p, 14, 3))); limb = mix(limb, hexc('#8b8570'), sstep(.3, .5, v) * .38); up = sstep(-.45, .2, n[..., 2] + (fbm(p, 12, 4) - .5) * .5)
        # Large plates with dark seams between them, paler on the cheek, and a smooth horny beak.
        x = np.abs(p[..., 0]); y, z = p[..., 1], p[..., 2]; seam = np.abs(cells(p + np.array([0, .01, 0]), 24, 9) - .52); face = mix(flat(p, '#5a5c49'), hexc('#3c4234'), sstep(.35, .65, fbm(p, 16, 5)) * .8); face = mix(face, hexc('#a0977a'), sstep(.02, -.03, z + (fbm(p, 20, 4) - .5) * .03) * .75); face = mix(face, hexc('#7a5a34'), sstep(.55, .7, fbm(p, 30, 8)) * .45); face = mix(face, hexc('#26281f'), sstep(.07, .0, seam) * .55)
        ring = np.hypot((y - EYE[1]) / .03, (z - EYE[2]) / .026); face = mix(face, hexc('#34362c'), (1 - sstep(.75, 1.15, ring)) * (x > .03) * .85); beak = sstep(.372, .384, y - (z + .01) * .35); horn = mix(flat(p, '#b3a47e'), hexc('#83775a'), sstep(.3, .75, fbm(p * np.array([2, 1, .6]), 50, 7)) * .6); face = mix(face, horn, beak * .7)
        lip = np.exp(-((z + .026 + .007 * np.sin(np.clip((y - .31) / .08, 0, 1) * PI)) / .0014)**2) * sstep(.312, .325, y) * (1 - sstep(.383, .39, y)); hole = np.exp(-(((y - .393) / .0035)**2 + ((x - .008) / .003)**2 + ((z - .0) / .0035)**2)); face = mix(face, hexc('#1d1912'), np.clip(lip * .8 + hole, 0, 1))
        c = mix(limb, face, head); return mix(mix(flat(p, '#b9b093'), hexc('#877e66'), sstep(.35, .6, w) * .4), c, np.maximum(up, head * .8))
    def dome(p, s, x, n):
        d = plates(x, s) + (fbm(p, 40, 2) - .5) * .004; c = mix(flat(p, '#484b38'), hexc('#30352b'), sstep(.38, .66, fbm(p, 9, 5))); c = mix(c, hexc('#666650'), sstep(.5, .78, fbm(p * np.array([1, .5, 1]), 26, 8)) * .5); c = mix(c, hexc('#75705a'), np.exp(-((d - .011) / .007)**2) * .3); c = mix(c, hexc('#1b1e19'), (1 - sstep(.001, .0036, d)) * .6); return mix(c, hexc('#857d62'), sstep(.94, 1, np.abs(x)) * .5)
    def under(p, s, x): a = np.minimum(np.abs(x), np.abs((s * 5.5) % 1 - .5) / 2.2); return mix(mix(flat(p, '#c2b995'), hexc('#978b6b'), sstep(.45, .7, fbm(p, 14, 6)) * .5), hexc('#8d8162'), (1 - sstep(.004, .014, a)) * .5)
    def beak(b, y, hz, hw, hh):  # a strong hooked beak, deep cheeks, and large eyes under a heavy lid
        on = [(-2, -1, 'head')]
        b.loft([(0, y - .15, hz), (0, y - .11, hz + .004), (0, y - .066, hz + .004), (0, y - .038, hz - .006), (0, y - .016, hz - .016), (0, y - .007, hz - .028), (0, y - .005, hz - .044)], [(0, hw * .7), (.25, hw * .97), (.5, hw * .9), (.68, hw * .62), (.84, hw * .36), (.93, hw * .2), (1, hw * .05)], [(0, hh * .7), (.25, hh * .98), (.5, hh * .86), (.68, hh * .6), (.84, hh * .36), (.93, hh * .22), (1, hh * .06)], tag='head', nv=54, nu=32, move=on)
        b.loft([(0, y - .13, hz - hh * .4), (0, y - .07, hz - hh * .6), (0, y - .026, hz - hh * .64)], [(0, hw * .7), (.4, hw * .76), (.75, hw * .52), (1, hw * .24)], [(0, hh * .4), (.6, hh * .32), (1, hh * .12)], tag='head', nv=30, nu=26, move=on)
        for sg in (1, -1):
            c = EYE * [sg, 1, 1]; b.ball(c + [-sg * .004, -.002, .004], (.014, .025, .021), tag='head', move='head'); eyeball(b.hard, c + [sg * .0055, .001, 0], .014, (sg, .3, .02), '#4d4a3c', pupil=.5, white='#1a1814'); moves(b.hard, 1, b.joints, 'head')
    return turtle('olive-ridley-turtle', (.2, -.44), W, top, bottom, (.17, .067, .06, .012, .04), (.1, .17, -.014, .33, .135, .5), (-.3, .12, -.014, .2, .11, .32), skin, dome, under, eye=('#3a3428', .004), tail=.05, relief=lambda p, s, x: sstep(.0, .008, plates(x, s)) * .42 + np.exp(-(x / .035)**2) * .5 * sstep(.1, .2, s) + fbm(p, 42) * .35, beak=beak, amp=.55)


# --- fish -----------------------------------------------------------------------------------------------
@life('guineafowl-puffer')
def _():
    # Arothron meleagris: a round, blunt body, blue-black and covered all over in even white spots, thick grey lips, small fins far back, and a
    # yellow-orange patch on its front fins.
    top = [(0, .022), (.008, .046), (.035, .08), (.085, .113), (.16, .139), (.28, .151), (.41, .147), (.54, .125), (.67, .091), (.77, .064), (.835, .056)]
    bot = [(0, -.024), (.008, -.048), (.035, -.078), (.09, -.108), (.19, -.134), (.32, -.149), (.45, -.144), (.59, -.108), (.71, -.07), (.79, -.053), (.835, -.05)]
    wide = [(0, .023), (.008, .048), (.04, .082), (.11, .114), (.23, .133), (.37, .133), (.51, .111), (.67, .071), (.78, .04), (.835, .024)]
    F = Swim(top, bot, wide, .835, power=2.15); skin = F.pieces[0]
    F.ball((0, .495, .009), (.042, .018, .0145), tag='lips'); F.ball((0, .494, -.0145), (.039, .017, .0135), tag='lips'); g = np.random.default_rng(11)
    for sg in (1, -1): F.ball((sg * .083, .5 - .175, .066), (.024, .034, .03), tag='brow')
    F.look(.172, .066, .0255, '#38402f', .46, rim='#0e1016', spot='#566048', out=.5)
    for e_ in range(2): P = F.hard.parts[-1 - e_]['P']; P[..., 0] += .0075 * np.sign(P[..., 0].mean())
    # Evenly spread places for the spots: closer together below than on the back.
    v = skin['v'][:-2].reshape(44, 140, 3); many = 46000; i = g.integers(0, 44, many); k = g.integers(0, 139, many); f, h = g.random(many)[:, None], g.random(many)[:, None]; Q = (v[i, k] * (1 - f) + v[(i + 1) % 44, k] * f) * (1 - h) + (v[i, k + 1] * (1 - f) + v[(i + 1) % 44, k + 1] * f) * h; kept = np.zeros((0, 3))
    for q in Q:
        gap = .0235 - .0035 * float(sstep(.02, -.1, q[2])) + .002 * float(sstep(.2, -.2, q[1]))
        if not len(kept) or ((kept - q)**2).sum(1).min() > gap * gap: kept = np.concatenate([kept, q[None]])
    kd = KDTree(len(kept)); [kd.insert(q, n) for n, q in enumerate(kept)]; kd.balance(); size = .0066 * (.85 + .35 * g.random(len(kept)))
    def dotted(inner, outer, rim, rays, yellow=0., scale=64, much=1.):
        w = web(inner, outer, rim, rays, .9, .2, .3)
        def paint(p, a, b): c = w(p, a, b); c = mix(c, hexc('#e29a1f'), yellow * np.exp(-((b - .22) / .2)**2) * sstep(.05, .2, a) * (1 - sstep(.75, .95, a))); return mix(c, hexc('#e9eef0'), (1 - sstep(.3, .4, cells(p * np.array([.1, 1, 1]), scale, 6))) * (1 - sstep(.6, .9, b)) * much)
        return paint
    F.median(.655, .712, [(0, .02), (.15, .095), (.45, .125), (.8, .1), (1, .035)], [(0, .02), (.15, .055), (.5, .09), (1, .085)], dotted('#23262d', '#4b5055', '#c9ced0', 11)); F.median(.675, .725, [(0, .02), (.2, .085), (.5, .105), (.8, .08), (1, .03)], [(0, .02), (.2, .05), (.5, .085), (1, .08)], dotted('#23262d', '#4b5055', '#c9ced0', 11), -1)
    F.tail([(0, (.14, .07)), (.06, (.166, .074)), (.3, (.186, .044)), (.5, (.19, 0)), (.7, (.186, -.044)), (.94, (.166, -.074)), (1, (.14, -.07))], dotted('#191c24', '#2b3038', '#8d979c', 11, much=.95))
    F.pair(.33, .03, .078, [(0, (.05, .05, .065)), (.2, (.07, .085, .055)), (.5, (.075, .11, .01)), (.8, (.066, .1, -.04)), (1, (.05, .06, -.06))], dotted('#3b3a36', '#9a9c92', '#c9ccc4', 15, 1., 60, .5))
    def paint(p, n):
        q = p.reshape(-1, 3); hit = [kd.find(x)[1:] for x in q]; at = np.array([x[0] for x in hit]); d = np.array([x[1] for x in hit]); d = (d / size[at]).reshape(p.shape[:-1]) + (fbm(p, 120, 5) - .5) * .35; s, v_, h_ = F.frame(p)
        c = mix(flat(p, '#14171f'), hexc('#2f2724'), sstep(.1, .8, v_ + (fbm(p, 7, 2) - .5) * .8) * .8); c = mix(c, hexc('#20283a'), sstep(.0, -.7, v_) * .6) * (.85 + .3 * fbm(p, 50, 3))[..., None]; c = mix(c, hexc('#eef1f0'), (1 - sstep(.72, 1.02, d)) * .97)
        slit = np.exp(-((s - .335 + .012 * ((p[..., 2] - .01) / .05)**2) / .0045)**2) * (np.abs(p[..., 2] - .008) < .05) * (np.abs(p[..., 0]) > .06); c = mix(c, hexc('#07080b'), slit * .8)
        l, _ = F.near(p, 'lips'); lips = (1 - sstep(1.05, 1.3, l)) * (s < .03); c = mix(c, hexc('#7f8c92') * (.85 + .3 * fbm(p, 40, 8))[..., None], lips); return mix(c, hexc('#0b0c0e'), np.exp(-((p[..., 2] + .001) / .0024)**2) * (s < .016) * (np.abs(p[..., 0]) < .03) * .9)
    prick = lambda p, n: (1 - sstep(.0, .3, cells(p, 62, 8))) * .5 + fbm(p, 40, 4) * .25
    return F.build('guineafowl-puffer', paint, voxel=.0042, soft=4, relief=prick, bump=.5, rough=.42)


@life('galapagos-garden-eel', 'z')
def _():
    # Heteroconger klausewitzi: a thin brown eel that stands in its burrow like a walking stick, with pale blotches on its head and below the line along
    # its side, a row of white pores, a black patch round its gill, a very short face and large eyes. The straight part below z = 0 is under the sand.
    b = Body(); way = np.array([(0, 0, -.47), (0, 0, -.3), (0, 0, -.12), (0, -.003, .02), (0, -.016, .14), (0, -.026, .26), (0, -.018, .36), (0, .006, .435), (0, .034, .478), (0, .064, .505), (0, .084, .516)]); step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]; n = 260; L = step[-1]; t = np.linspace(0, 1, n); C = np.stack([curve(list(zip(step / L, way[:, i])), t) for i in range(3)], -1); far = L * (1 - t)  # from the nose
    wide = curve([(0, .006), (.006, .0098), (.018, .0128), (.035, .0138), (.06, .0132), (.1, .0135), (.3, .0138), (.55, .013), (.8, .011), (L, .006)], far); deep = curve([(0, .006), (.006, .0105), (.018, .0142), (.035, .0152), (.06, .0146), (.1, .0148), (.3, .015), (.55, .014), (.8, .012), (L, .006)], far)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.tile([1., 0, 0], (n, 1)); Z = np.cross(X, T); F = Swim.__new__(Swim); F.pieces = b.pieces; F.hard = b.hard; F.slab(C, X, Z, wide, deep, 'body', nu=30)
    place = lambda d: int(np.argmin(np.abs(far - d))); i = place(.0045); b.ball(C[i] + T[i] * .0035 - Z[i] * .0042, (.0072, .0062, .0045), tag='jaw')  # the lower jaw sticks out a little
    for sg in (1, -1):
        i = place(.0185); c = C[i] + X[i] * sg * wide[i] * .8 + Z[i] * deep[i] * .36; eyeball(b.hard, c, .0056, X[i] * sg + T[i] * .25 + Z[i] * .1, '#8f8262', pupil=.68, white='#2a211b'); i = place(.0045); q = C[i] + X[i] * sg * .0045 + Z[i] * .003; b.hard.tube([q, q + T[i] * .004 + X[i] * sg * .001], [(0, .0011), (1, .0008)], plain('#8a6d5c'), nu=7, nv=5, share=.002)
        i = place(.118); q = C[i] + X[i] * sg * wide[i] * .96; b.hard.tube([q, q - T[i] * .005 + X[i] * sg * .002], [(0, .0016), (1, .0004)], plain('#a58a78'), nu=6, nv=5, share=.002)
    a0, a1 = place(.13), place(.9); root = lambda a, h: (lambda k: C[k] + Z[k] * (deep[k] + h))(int(a0 + (a1 - a0) * a)); F.rays(lambda a: root(a, -.0015), lambda a: root(a, .0055), web('#8d7768', '#c9bba9', None, 60), na=70, nb=3, thick=.0012)
    def paint(p, nrm):
        i, x, z = beside(p, C, X, Z); d = far[i] - ((p - C[i]) * T[i]).sum(1); k = z / deep[i]; w = fbm(p, 60, 2) - .5; c = mix(flat(p, '#7a5a4c'), hexc('#4a342c'), sstep(.0, .9, k + w * .8)); c = c * (.84 + .32 * fbm(p, 150, 3))[..., None]; pale = hexc('#d9cbbd')
        low = sstep(-.1, -.75, k + w * .9); blot = sstep(.4, .66, .5 + .22 * np.sin(d * 92 + 1.1) * (1 - sstep(.3, .5, d) * .6) + (fbm(p, 42, 7) - .5) * .6); c = mix(c, pale, low * blot * .8 * (1 - .75 * sstep(.18, .42, d))); c = mix(c, pale, np.clip(np.exp(-((d - .052 - .006 * k) / .0075)**2) * .6 + np.exp(-(((d - .012) / .006)**2 + ((k + .9) / .5)**2)) * .3, 0, 1))
        side = np.abs(x) > wide[i] * .5; pore = np.exp(-(((((d * 74) % 1) - .5) / .17)**2 + ((k - .2) / .13)**2)) * side * sstep(.045, .055, d); halo = np.exp(-((k - .2) / .26)**2) * side * sstep(.1, .12, d) * (1 - sstep(.2, .28, d)) * .3; c = mix(c, pale, np.clip(halo + pore, 0, 1)); c = mix(c, hexc('#120d0c'), np.exp(-(((d - .108) / .0062)**2 + ((k + .02) / .3)**2)) * side)
        mouth = np.exp(-((k + .28 + d * 22) / .1)**2) * (1 - sstep(.013, .016, d)); return mix(c, hexc('#3a2822'), mouth * .6)
    return b.build('galapagos-garden-eel', paint, voxel=.0017, soft=2, relief=lambda p, m: fbm(p, 160, 3) * .5, bump=.5, rough=.4, faces=(9000, 2600, 560), sizes=(2048, 512, 256))


@life('pacific-seahorse', 'z')
def _():
    # Hippocampus ingens: a very large, heavy seahorse with a long snout, a low crown, 11 bony rings on its body, and fine broken white lines on orange-red.
    # Its tail is wound round a branch of a red sea fan, which is part of the model.
    b = Body(); stem = lambda z: np.array([.0, .078 - .05 * z + .1 * max(z - .3, 0), z])
    spine = [(0, .022, .9), (0, -.012, .893), (0, -.046, .855), (0, -.06, .785), (0, -.052, .7), (0, -.03, .615), (0, -.02, .53), (0, -.034, .45), (0, -.058, .37), (0, -.064, .29), (0, -.042, .215), (0, .0, .165)]
    turns = [stem(.15 - .1 * k) + .0285 * np.array([math.sin(k * 11.5 + .2), -math.cos(k * 11.5 + .2), 0]) for k in np.linspace(.05, 1, 22)]
    path = np.array(spine + [tuple(q) for q in turns]); step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; n = 240; t = np.linspace(0, 1, n); L = step[-1]; path = np.stack([curve(list(zip(step / L, path[:, i])), t) for i in range(3)], -1); d = t * L
    count = np.where(d < .52, d / .043, .52 / .043 + (d - .52) / .0275); ring = .5 - .5 * np.cos(2 * PI * count); ridge = 1 + (.095 * sstep(.09, .15, d) * (1 - .3 * sstep(.6, 1., d))) * ring
    wide = curve([(0, .027), (.06, .03), (.12, .03), (.2, .039), (.3, .049), (.39, .047), (.47, .034), (.56, .025), (.7, .0195), (.9, .0135), (L, .006)], d) * ridge
    deep = curve([(0, .032), (.06, .042), (.12, .05), (.2, .068), (.3, .083), (.39, .074), (.47, .047), (.56, .03), (.7, .0215), (.9, .014), (L, .006)], d) * ridge
    T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.zeros((n, 3)); X[:, 0] = 1; X = X - T * (X * T).sum(1, keepdims=True); X /= np.linalg.norm(X, axis=1, keepdims=True)
    for i in range(1, n):
        if X[i] @ X[i - 1] < 0: X[i] *= -1
    Z = np.cross(X, T); C = path; F = Swim.__new__(Swim); F.pieces = b.pieces; F.hard = b.hard; F.slab(C, X, Z, wide, deep, 'trunk', nu=36, power=2.3)
    head = [(0, -.012, .905), (0, .032, .9), (0, .066, .876), (0, .094, .846), (0, .145, .795), (0, .18, .763)]
    b.loft(head, [(0, .025), (.2, .035), (.4, .03), (.55, .018), (.8, .0135), (.93, .0165), (1, .0135)], [(0, .034), (.2, .047), (.4, .041), (.55, .023), (.8, .0165), (.93, .021), (1, .017)], tag='head', nv=60)
    b.loft([(0, -.002, .935), (0, -.014, .965)], [(0, .019), (.6, .014), (1, .016)], [(0, .022), (.6, .017), (1, .018)], tag='head', nv=20); skin = plain('#b5411f', '#6d1f10', 40)
    for a in range(5): k = a * 2 * PI / 5 + .3; q = np.array([math.sin(k) * .013, -.015 + math.cos(k) * .016, .963]); b.hard.tube([q, q + [math.sin(k) * .008, math.cos(k) * .009, .017]], [(0, .0056), (1, .001)], skin, nu=6, nv=5, share=.004)
    for sg in (1, -1):
        eyeball(b.hard, (sg * .0305, .054, .896), .0145, (sg, .25, .05), '#d8a032', pupil=.36, white='#7a2a14'); b.ball((sg * .025, .052, .898), (.0125, .0215, .021), tag='head'); b.hard.tube([(sg * .021, .034, .922), (sg * .032, .028, .941), (sg * .034, .024, .954)], [(0, .0055), (1, .0008)], skin, nu=6, nv=6, share=.004); b.hard.tube([(sg * .026, .012, .862), (sg * .039, .012, .854)], [(0, .006), (1, .0008)], skin, nu=6, nv=5, share=.004)
    at = np.r_[np.arange(.1075, .52, .043), np.arange(.52, .92, .0275)]  # low, blunt knobs where the rings cross the ridges
    for j, q in enumerate(at):
        i = int(np.argmin(np.abs(d - q))); w, h = wide[i], deep[i]; big = (1.3 if j % 3 == 0 else .9) * (1 - .55 * sstep(.45, .9, q))
        for a in ((.75, .72), (-.75, .72), (.95, -.35), (-.95, -.35)): c = C[i] + X[i] * a[0] * w * .97 + Z[i] * a[1] * h * .97; o = X[i] * a[0] + Z[i] * a[1]; o /= np.linalg.norm(o); b.hard.tube([c - o * .004, c + o * .006 * big, c + o * .0092 * big], [(0, .0068 * big**.5), (.6, .004), (1, .0012)], skin, nu=6, nv=5, share=.003)
    web_ = web('#c9662c', '#e3a24a', '#7a2c12', 19, .86, .1); i0, i1 = int(np.argmin(np.abs(d - .36))), int(np.argmin(np.abs(d - .48))); back = -1 if Z[i0][1] > 0 else 1
    fin = lambda a: (lambda k: C[k] + Z[k] * back * deep[k] * .93)(int(i0 + (i1 - i0) * a)); F.rays(fin, lambda a: fin(a) + np.array([0, -.056 * (math.sin(PI * (.12 + .82 * a))**.6), .012 - .03 * a]), web_, na=30, nb=5, thick=.003)
    for sg in (1, -1): F.rays(lambda a: np.array([sg * .032, -.014 - .006 * a, .88 - .036 * a]), lambda a: np.array([sg * (.05 + .006 * math.sin(PI * a)), -.042 - .012 * math.sin(PI * a), .888 - .054 * a]), web_, na=16, nb=4, thick=.0024)
    # The sea fan: branches in one plane that fork, covered in small knobs.
    def twig(a, e, r0, r1, bend): a, e = np.array(a, float), np.array(e, float); m = (a + e) / 2 + bend; b.loft([a, m, e], [(0, r0), (.5, (r0 + r1) / 2), (.94, r1), (1, r1 * .5)], tag='fan', nu=12, nv=40, up=(0, 1, 0))
    b.loft([stem(z) for z in np.linspace(.0, .62, 9)], [(0, .03), (.05, .016), (.2, .0135), (.8, .0095), (1, .006)], tag='fan', nu=16, nv=70, up=(0, 1, 0)); b.ball((0, .078, .008), (.045, .045, .014), tag='fan')
    for sg, z, out, up in ((1, .2, .17, .33), (-1, .235, .16, .36), (1, .33, .12, .3), (-1, .4, .11, .26), (1, .47, .07, .17)):
        a = stem(z); e = a + [sg * out, .018, up]; twig(a, e, .0105, .0062, np.array([sg * out * .22, 0, -up * .16])); m = a * .45 + e * .55 + [sg * out * .18, 0, -up * .12]; twig(m, m + [sg * out * .5, .01, up * .42], .0082, .0055, np.array([sg * .012, 0, -.02])); twig(m, m + [-sg * out * .12, -.004, up * .5], .0078, .0055, np.array([sg * .01, 0, 0]))
    def coat(p, nrm):
        f, _ = b.near(p, 'fan'); u = np.minimum(b.near(p, 'trunk')[0], b.near(p, 'head')[0]); i, x, z = beside(p, C, X, Z); along = d[i]; off = z / deep[i]; on = sstep(.855, .875, p[:, 2]) * sstep(-.045, -.01, p[:, 1]); c = mix(flat(p, '#c4481d'), hexc('#8d2413'), sstep(.38, .66, fbm(p, 10, 2)) * .85); c = mix(c, hexc('#e0822f'), sstep(.0, -.9, off * back) * .55)
        rings = .5 - .5 * np.cos(2 * PI * np.interp(along, d, count)); c = c * (.76 + .32 * rings * (1 - on) + .3 * on)[..., None]; q = p * np.array([1.1, 1, 1]); wob = (fbm(q, 24, 5) - .5) * 2.6; lines = np.abs(((off * 7.5 + np.abs(x) / wide[i] * 2 + wob) % 1) - .5) * 2; broken = sstep(.34, .48, fbm(q * np.array([1, 1, 2]), 70, 9)); band_ = .35 + .65 * np.clip(np.exp(-((along - .15) / .03)**2) + np.exp(-((along - .27) / .035)**2) + np.exp(-((along - .42) / .03)**2) + np.exp(-((along - .6) / .05)**2), 0, 1)
        c = mix(c, hexc('#f3e6da'), (1 - sstep(.2, .42, lines)) * broken * band_ * (1 - on * .6) * .92); r = np.hypot(p[:, 1] - .054, p[:, 2] - .896); rays = .5 + .5 * np.cos(np.arctan2(p[:, 2] - .896, p[:, 1] - .054) * 12); c = mix(c, hexc('#f0d8bc'), on * rays * sstep(.016, .02, r) * (1 - sstep(.024, .04, r)) * .6)
        knob = 1 - sstep(.1, .42, cells(p, 60, 7)); fan = mix(mix(flat(p, '#6a1b22'), hexc('#8f2c2a'), sstep(.35, .7, fbm(p, 16, 3))), hexc('#d08a4a'), knob * .6); return mix(c, fan, sstep(-.15, .15, u - f))
    def bump(p, m): f, _ = b.near(p, 'fan'); u = np.minimum(b.near(p, 'trunk')[0], b.near(p, 'head')[0]); return np.where(f < u, (1 - sstep(.1, .45, cells(p, 60, 7))) * .8, fbm(p, 40, 3) * .45)
    return b.build('pacific-seahorse', coat, voxel=.0036, soft=2, relief=bump, bump=.5, rough=.55, faces=(19000, 5000, 1100))

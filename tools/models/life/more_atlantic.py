"""Models of issue #377 for the Sargasso Sea and open blue water. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Model, cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, eye as eyeball, moves
from life.bodies import *
from life.open_sea import both, hand, hook, ridge_, sail
from life.sardinerun import preen, tubenose

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


full = lambda c, p: np.broadcast_to(hexc(c), p.shape)


# --- the Sargasso Sea -----------------------------------------------------------------------------------
@life('american-eel')
def _():
    # Anguilla rostrata as a larva (leptocephalus): a clear leaf with a tiny pointed head, a dark eye, a thin gut along its lower edge and muscles in rows of chevrons.
    m = Model()
    W = [(0, .003), (.02, .0075), (.05, .0095), (.09, .0085), (.2, .0095), (.5, .011), (.8, .008), (.95, .004), (1, .0015)]
    top = [(0, .002), (.02, .008), (.05, .013), (.085, .019), (.14, .037), (.25, .07), (.4, .094), (.55, .1), (.7, .086), (.84, .053), (.94, .023), (1, .003)]
    bottom = [(0, -.006), (.02, -.012), (.05, -.016), (.085, -.021), (.14, -.036), (.25, -.064), (.4, -.086), (.55, -.092), (.7, -.079), (.84, -.049), (.94, -.021), (1, -.003)]
    H, C = between(top, bottom); W, H = shut(W), shut(H); ht = lambda s: np.interp(s, *zip(*H))
    def paint(p, s, a):
        h = np.maximum(ht(s), .004); k = (p[..., 2] - np.interp(s, *zip(*C))) / h; c = full('#b9cfdb', p) * (.9 + .2 * fbm(p, 20))[..., None]
        rows = np.abs(((s * 54 - .55 * np.abs(k) + .5 * fbm(p, 9, 3)) % 1) - .5) * 2; on = sstep(.1, .16, s) * (1 - sstep(.95, .99, s)); c = mix(c, full('#eef6fa', p), sstep(.72, .95, rows) * on * (.35 + .6 * fbm(p, 13, 5)))
        c = mix(c, full('#f6fbfd', p), np.exp(-(k / .05)**2) * on * .8)                 # the line of its backbone
        c = mix(c, full('#8d9ea6', p), np.exp(-((k + .86) / .07)**2) * sstep(.07, .1, s) * (1 - sstep(.7, .74, s)) * .8)  # the gut
        return mix(c, full('#dfe9ee', p), (1 - sstep(.07, .1, s)) * .7)
    m.body(W, H, C, paint, nu=40, nv=110)
    edge = lambda p, a, b: mix(full('#c7dae4', p), full('#f2f8fb', p), sstep(.5, 1, b)) * (1 - .25 * np.abs(np.sin(a * 60 * PI))**3)[..., None]
    m.fin(.62, .985, 0, [(0, .002), (.3, .012), (.8, .013), (1, .008)], [(0, .01), (1, .012)], edge, thick=.002); m.fin(.72, .985, PI, [(0, .002), (.3, .011), (.8, .012), (1, .008)], [(0, .01), (1, .012)], edge, thick=.002)
    m.tail(.985, .012, [(0, .012), (.5, .026), (1, .012)], edge, thick=.002)
    for sg in (1, -1):
        q = m.surf(.043, 1.25, .1) * [sg, 1, 1]; eyeball(m, q, (.0045, .0095, .0095), (sg, .05, .05), '#1c2226', pupil=.8, white='#1c2226')
        for i in range(5): y = .497 - .0055 * i; m.tube([(sg * .003, y, -.006), (sg * .0036, y + .006, -.0095)], [(0, .0006), (1, .0002)], plain('#f4f8fa'), nu=5, nv=4, share=.003)  # thin teeth that point forwards
    return m.build('american-eel', 'skin', 60, .25, rough=.2)


# The wings of the flyingfish are modelled open. In the game they fold round these roots: (x, y, z) of each.
WING, HIND = (.043, .255, .014), (.028, -.105, -.034)


@life('atlantic-flyingfish')
def _():
    # Cheilopogon melanurus: a blue-green back, silver sides, a very large eye, long dusky front fins like wings, a smaller pair behind them, and a tail whose lower half is longer.
    W = [(0, .008), (.03, .026), (.07, .04), (.13, .055), (.22, .064), (.38, .064), (.56, .052), (.74, .032), (.88, .015), (1, .01)]
    top = [(0, .006), (.03, .024), (.07, .037), (.13, .05), (.22, .058), (.38, .06), (.56, .052), (.74, .034), (.88, .022), (1, .018)]
    bottom = [(0, -.008), (.03, -.026), (.07, -.041), (.13, -.06), (.22, -.075), (.38, -.082), (.56, -.068), (.74, -.041), (.88, -.024), (1, -.018)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, full('#5a8fa6', p), band(k, .42, .06, .14) * sstep(.12, .2, s) * .6); c = mix(c, full('#18324a', p), sstep(.72, .98, k) * .75)
        return mix(c, full('#f3f6f6', p), sstep(.0, .5, -k) * .5)
    def rays(dark, pale, many, clear):
        def f(p, a, b):
            r = np.abs(np.sin(a * many * PI)); c = mix(full(pale, p), full(dark, p), 1 - sstep(.1, .42, r)); return mix(c, full(clear, p), sstep(.86, .97, b) * .7) * (.9 + .2 * fbm(p, 40))[..., None]
        return f
    def wing_(m, root, t0, t1, long, rise, paint, droop=.0, share=.14):
        """A fan of rays from one root. t: the angle from straight back (0) to straight out (a quarter turn). long: the length of each ray."""
        na, nr = 46, 15; A = np.linspace(0, 1, na); R = np.linspace(.0, 1, nr)
        for sg in (1, -1):
            rows = []
            for up in (1, -1):
                for r in (R if up > 0 else R[::-1]):
                    th = t0 + (t1 - t0) * A; l = curve(long, A) * (1 + .005 * np.cos(A * 2 * PI * 15)) * r; x = np.sin(th) * l; y = np.cos(th) * l
                    z = root[2] + rise * x - droop * x * x + .03 * np.sin(A * PI) * r * (1 - r) + up * (.0022 * (1 - r) + .0007) + .0008 * np.cos(A * 2 * PI * 15) * (1 - r * .5)
                    rows.append(np.stack([sg * (root[0] + x - .006), root[1] - y, z], -1))
            P = np.stack(rows, 0); m.add(P[::sg] if sg < 0 else P, lambda p, u, v: paint(p, v, 1 - np.abs(u * 2 - 1)), share)
    def extra(m, _):
        wing_(m, WING, .36, 1.68, [(0, .13), (.15, .2), (.4, .31), (.65, .42), (.85, .5), (.95, .51), (1, .47)], .16, rays('#23272c', '#5b6066', 15, '#8d9499'), .25)
        wing_(m, HIND, .3, 1.25, [(0, .12), (.3, .19), (.7, .27), (1, .25)], -.02, rays('#454c52', '#868f95', 9, '#b4bcbf'), share=.05)
    f = tint('#3c444a', '#23292e', .5, .3, rays=12); t = [(0, .17), (.06, .165), (.2, .115), (.36, .062), (.46, .048), (.56, .068), (.72, .15), (.88, .25), (1, .3)]
    return bony('atlantic-flyingfish', W, top, bottom, '#1f4560', '#dfe6e8', (.125, t, .006), [(.7, .84, [(0, .05), (.15, .078), (.5, .05), (1, .018)], [(0, .03), (1, .045)], f)], [(.77, .85, [(0, .028), (.2, .04), (1, .012)], [(0, .02), (1, .03)], tint('#b9c3c6', rays=9))],
                None, None, f, eye=(.084, 1.28, .026, '#7f8c90'), gill=.195, mark=mark, line=.28, soft=.22, scales=0, relief=.3, mouth=.03, rough=.24, shine=.3, lateral=0, tailfin=tint('#4b5358', '#2e353a', .55, .35, rays=18), extra=extra)



@life('bermuda-petrel', 'x')
def _():
    # Pterodroma cahow: a dark cap and half collar, a white forehead, belly and band above the tail, a stout black bill, and white underwings with black edges.
    W = [(0, .019), (.04, .04), (.09, .047), (.15, .045), (.23, .057), (.35, .08), (.48, .087), (.62, .077), (.78, .051), (.92, .026), (1, .012)]
    top = [(0, .027), (.03, .051), (.075, .067), (.13, .064), (.2, .058), (.32, .067), (.46, .072), (.62, .062), (.8, .038), (1, .012)]
    bottom = [(0, .0), (.04, -.022), (.09, -.033), (.15, -.04), (.23, -.06), (.35, -.083), (.48, -.088), (.63, -.071), (.8, -.038), (1, -.006)]
    dark, black, white = '#4a4542', '#1d1b1c', '#edecea'
    def plumage(c, p, s, aa, n):
        w = (n - .5) * .18; c = full(white, p); up = 1 - sstep(1.42, 1.66, aa + w + .1 * (s > .3)); scaly = np.abs(((s * 40 + .5 * (np.floor(aa * 9) % 2)) % 1) - .5) * 2
        c = mix(c, full(dark, p) * (.9 + .14 * scaly)[..., None], up * sstep(.17, .24, s)); cap = (1 - sstep(1.36, 1.52, aa + w * .5 - .25 * sstep(.1, .19, s))) * sstep(.036, .056, s + .01 * np.cos(aa * 1.1)) * (1 - sstep(.22, .28, s)); c = mix(c, full('#2c2a2b', p), cap)
        mask = (1 - sstep(.8, 1.05, np.hypot((s - .083) / .034, (aa - 1.3) / .36))); c = mix(c, full(black, p), mask * .95)
        collar = np.exp(-((s - .205 + .01 * aa) / .042)**2) * (1 - sstep(1.95, 2.3, aa + w)); c = mix(c, full('#3b3736', p), collar * .95)
        return mix(c, full(white, p), band(s, .89, .035, .018) * (1 - sstep(1.5, 1.7, aa)) * .95)
    def above(t, c, p): k = mix(full('#4b4542', p), full('#2a2727', p), np.clip(sstep(.45, .8, t) + (1 - sstep(.05, .16, c)) * .5 + np.exp(-((c - .42 + .25 * t) / .1)**2) * .55, 0, 1)); return mix(k, full('#6c6560', p), sstep(.8, 1, np.abs(((c * 8) % 1) - .5) * 2) * (1 - sstep(.45, .6, c)) * .35)
    def below(t, c, p):
        j = (fbm(p, 20, 4) - .5) * .05; tip = sstep(.8, .93, t + .12 * (1 - c)); back = sstep(.84, .9, c + j) * sstep(.05, .2, t); edge = (1 - sstep(.2, .3, c + j * 1.6)) * sstep(.34, .42, t); inner = np.exp(-((c - .06 - (.42 - t) * 1.5 + j) / .1)**2) * sstep(.1, .2, t) * (1 - sstep(.43, .47, t))
        line = (1 - sstep(.025, .045, c)) * sstep(.1, .3, t); d = np.max([tip, back, edge, inner, line], 0); greys = mix(full(white, p), full('#8f8b88', p), sstep(.42, .75, t) * sstep(.3, .55, c) * .9); return mix(greys, full('#211f20', p), np.clip(d, 0, 1) * .95)
    c = .235; half = 1.36; wings = dict(root=(.03, .16, .026), half=half, chord=[(0, c), (.1, c * 1.06), (.4, c), (.62, c * .86), (.82, c * .6), (.94, c * .32), (1, c * .08)], line=[(0, 0), (.15, .05), (.4, .15), (.52, .135), (.75, -.01), (1, -.25)], lift=[(0, 0), (.3, .08), (.55, .08), (1, -.03)], above=above, below=below, feathers=32, thick=.015, wrist=.42, flap=.2, fold=.16, glide=.03)
    tail = lambda k, x, p: mix(full('#3a3635', p), full('#1f1d1e', p), sstep(.4, .9, k))
    return bird('bermuda-petrel', W, top, bottom, plumage, wings, (.032, .05, .2, [(0, 1), (.5, .93), (1, .66)], tail), lambda b, body: tubenose(b, .068, .0165, '#1a1a1d', '#111114', '#050506', z=.01), (.083, 1.24, .0082, '#0f0c0b'), None, preen(half))


@life('white-tailed-tropicbird')
def _():
    # Phaethon lepturus catesbyi: white, with a black line through the eye, a black bar across each inner wing, black outer feathers, an orange bill and two very long tail feathers.
    W = [(0, .017), (.04, .037), (.09, .046), (.15, .046), (.23, .056), (.35, .077), (.48, .082), (.62, .07), (.78, .048), (.92, .028), (1, .014)]
    top = [(0, .018), (.03, .042), (.08, .057), (.14, .056), (.22, .056), (.34, .068), (.48, .07), (.62, .06), (.8, .039), (1, .014)]
    bottom = [(0, -.008), (.04, -.03), (.09, -.041), (.15, -.045), (.23, -.06), (.35, -.079), (.48, -.082), (.63, -.067), (.8, -.037), (1, -.008)]
    white, ink = '#f1f0ec', '#17171a'
    def plumage(c, p, s, aa, n):
        c = full(white, p) * (.95 + .07 * n)[..., None]; line = curve([(.03, 1.5), (.07, 1.36), (.105, 1.16), (.15, 1.02)], np.clip(s, .03, .15)); wide = curve([(.03, .09), (.065, .17), (.1, .16), (.15, .04)], np.clip(s, .03, .15))
        c = mix(c, full(ink, p), (1 - sstep(wide * .8, wide * 1.15, np.abs(aa - line))) * sstep(.034, .046, s) * (1 - sstep(.14, .152, s))); return c
    def above(t, c, p):
        j = (fbm(p, 26, 4) - .5) * .05; at = .46 + .55 * np.clip(.36 - t, -1, 1); bar = (1 - sstep(.1, .15, np.abs(c - at + j))) * sstep(.015, .05, t) * (1 - sstep(.37, .41, t + j)); outer = sstep(.56, .6, t + j) * (1 - sstep(.34 + .1 * (t > .8), .48, c + j)) * (1 - sstep(.955, .985, t))
        shaft = sstep(.55, .9, np.abs(((t * 26) % 1) - .5) * 2); outer = np.clip(outer * (.93 + .1 * shaft), 0, 1); return mix(full(white, p), full(ink, p), np.clip(np.maximum(bar, outer), 0, 1) * .96)
    def below(t, c, p): return mix(full('#eeeeec', p), full('#8f9297', p), np.clip(sstep(.58, .66, t) * (1 - sstep(.3, .5, c)) * .55 + np.exp(-((c - .5 - .5 * (.36 - t)) / .12)**2) * (1 - sstep(.34, .4, t)) * .16, 0, 1))
    c = .215; half = 1.27; wings = dict(root=(.03, .16, .024), half=half, chord=[(0, c), (.1, c * 1.06), (.4, c * .96), (.6, c * .8), (.8, c * .52), (.93, c * .27), (1, c * .06)], line=[(0, 0), (.15, .06), (.4, .17), (.52, .155), (.75, .0), (1, -.25)], lift=[(0, 0), (.3, .07), (.55, .07), (1, -.02)], above=above, below=below, feathers=26, thick=.014, wrist=.42, flap=.42, fold=.28, glide=.1, slots=.08)
    def bill(b, body):
        horn = lambda p, a, u: mix(full('#e0832b', p), full('#c9601f', p), sstep(.1, .9, a)) * (.9 + .2 * fbm(p, 60))[..., None] * (1 - .55 * np.exp(-((p[..., 2] - .0005 + .09 * np.maximum(0, p[..., 1] - .5)) / .0012)**2))[..., None]
        b.hard.tube([(0, .478, .006), (0, .53, .006), (0, .575, .001), (0, .612, -.009)], [(0, .018), (.35, .0128), (.72, .0075), (1, .0008)], horn, nu=18, nv=34, share=.05, flat=1.25)
        b.hard.tube([(0, .478, -.0075), (0, .53, -.0045), (0, .58, -.0045)], [(0, .0125), (.5, .0078), (1, .001)], horn, nu=14, nv=22, share=.03)
    def train(b, body):
        j = b.joint('train', (0, -.43, .004), (1, 0, 0), amp=.07, phase=-1.2, bias=.02)
        for sg in (1, -1):
            n = 60; k = np.linspace(0, 1, n); y = -.4 - 1.02 * k * (1 if sg > 0 else .95); mid = sg * (.006 + .016 * k**1.5); z = .008 + .035 * k - .075 * k**3; w = curve([(0, .012), (.15, .011), (.6, .0075), (.92, .0055), (1, .001)], k); A = np.linspace(0, 2 * PI, 9)
            P = np.stack([np.stack([mid + np.sin(a) * w, y, z + np.cos(a) * .0042], -1) for a in A], 0); b.hard.add(P, lambda p, u, v: mix(full('#f4f3ef', p), full('#2a2a2d', p), (1 - sstep(.06, .3, v)) * np.exp(-(np.minimum(np.abs(u - .5), np.minimum(u, 1 - u)) / .11)**2) * .9), .05, None, True); moves(b.hard, 1, b.joints, j)
        preen(half)(b, body)
    return bird('white-tailed-tropicbird', W, top, bottom, plumage, wings, (.03, .04, .13, [(0, 1), (.5, .8), (1, .5)], '#f1f0ec'), bill, (.082, 1.25, .0098, '#120d0b'), None, train)


# --- open blue water ------------------------------------------------------------------------------------
@life('bigeye-thresher-shark')
def _():
    # Alopias superciliosus: a tail as long as the rest of its body, huge eyes that look up, a deep groove from each eye back over the gills, and a purple-grey back.
    W = [(0, .008), (.02, .022), (.06, .038), (.11, .052), (.17, .068), (.26, .088), (.38, .1), (.5, .096), (.64, .074), (.78, .045), (.9, .026), (1, .02)]
    top = [(0, .004), (.02, .019), (.06, .038), (.11, .058), (.17, .083), (.26, .106), (.38, .116), (.5, .111), (.64, .087), (.78, .057), (.9, .036), (1, .03)]
    bottom = [(0, -.008), (.02, -.022), (.06, -.039), (.11, -.056), (.17, -.073), (.26, -.095), (.38, -.108), (.5, -.1), (.64, -.076), (.78, -.049), (.9, -.032), (1, -.026)]
    groove = lambda s: curve([(.1, .98), (.16, .86), (.22, .95), (.27, 1.2), (.31, 1.55)], np.clip(s, .1, .31))
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, full('#8f8a80', p), band(k, .05, .2, .25) * sstep(.16, .3, s) * (1 - sstep(.7, .85, s)) * .4); helmet = (1 - sstep(-.02, .03, aa - groove(s))) * (1 - sstep(.2, .42, s)) * sstep(.06, .15, s)
        c = mix(c, full('#2f2b34', p), helmet * .75); line = np.exp(-((aa - groove(s)) / .03)**2) * sstep(.1, .125, s) * (1 - sstep(.3, .315, s)); return mix(c, full('#1b191f', p), line * .85)
    skin_ = tint('#4d4852', '#37333c', .75, .2); wing_ = tint('#4a4550', '#2f2c34', .7, .25)
    def extra(m, f):
        # The tail is one long strap: it rises from the end of the body, bends back and narrows to a blunt tip with a notch.
        n = 90; k = np.linspace(0, 1, n); C = np.stack([0 * k, -.44 - 1.0 * k, .0 + .36 * k**.85 - .12 * k**2.2 - .0], -1); up = curve([(0, .034), (.06, .037), (.2, .034), (.5, .029), (.8, .021), (.93, .016), (1, .003)], k); low = curve([(0, .03), (.05, .05), (.13, .052), (.3, .046), (.6, .035), (.84, .022), (.905, .013), (.935, .021), (.97, .015), (1, .003)], k)
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([0 * k, -T[:, 2], T[:, 1]], -1) * -1; w = curve([(0, .019), (.06, .015), (.2, .009), (.6, .005), (1, .0012)], k); A = np.linspace(0, 2 * PI, 29)
        P = np.stack([C + N * np.where(np.cos(a) > 0, up, low)[:, None] * np.sign(np.cos(a)) * abs(np.cos(a))**.8 + np.stack([np.sign(np.sin(a)) * abs(np.sin(a))**1.25 * w, 0 * k, 0 * k], -1) for a in A], 0)
        def strap(p, u, v): edge = np.abs(np.cos(u * 2 * PI)); return mix(full('#4f4a53', p), full('#2f2c33', p), sstep(.75, 1, edge) * .7 + sstep(.6, 1, v) * .3) * (.86 + .28 * fbm(p * np.array([1, .35, 1]), 50, 4))[..., None]
        m.add(P, strap, .2, None, True)
        m.fin(.94, .999, PI, [(0, .05), (.25, .105), (.5, .095), (.8, .05), (1, .02)], [(0, .02), (.3, .07), (1, .05)], f('tail'), thick=.01)
        for sg in (1, -1):
            c = m.surf(.088, .98, .2) * [sg, 1, 1]; eyeball(m, c, (.0155, .024, .0305), (sg, .12, .3), '#141921', pupil=.85, white='#4b464f')
    return shark('bigeye-thresher-shark', '#544e58', '#dcd6cb', top, bottom, W, (.475, .59, .135, .68, .03), (.865, .89, .018, 1.), (.895, .92, .02, 1.), (.265, .36, .35, .12, 1.95), (.655, .745, .1), (.02, .03, .03),
                 fins=dict(first=wing_, second=skin_, anal=skin_, pect=wing_, pelvic=wing_, tail=skin_), eye=None, gills=(.235, .0125, 1.35, 2.15), mark=mark, line=-.15, soft=.16, mouth=(.085, 24, .042), extra=extra, rough=.42)


@life('skipjack-tuna')
def _():
    # Katsuwonus pelamis: a round, tapered body, a dark blue back, a silver belly with four to six dark stripes, a tall front fin that falls away, finlets and a crescent tail.
    W = [(0, .004), (.03, .022), (.08, .043), (.16, .065), (.28, .083), (.42, .087), (.56, .074), (.7, .048), (.82, .024), (.91, .011), (1, .008)]
    top = [(0, .002), (.03, .024), (.08, .047), (.16, .078), (.28, .107), (.42, .117), (.56, .101), (.7, .066), (.82, .034), (.91, .016), (1, .012)]
    bottom = [(0, -.01), (.03, -.033), (.08, -.058), (.16, -.088), (.28, -.114), (.42, -.121), (.56, -.103), (.7, -.066), (.82, -.034), (.91, -.016), (1, -.012)]
    def mark(c, p, s, aa, n):
        x = np.clip((s - .27) / .68, 0, 1); hide = sstep(.27, .33, s) * (1 - sstep(.9, .95, s)); c = mix(c, full('#6f7fa0', p), band(np.cos(aa), .32, .06, .16) * sstep(.25, .33, s) * .45)
        wob = (fbm(p * np.array([1, .35, 1]), 14, 6) - .5) * .09
        for i, a0 in enumerate((1.5, 1.79, 2.07, 2.34, 2.6)):
            at = a0 - .34 * np.sin(x * PI) * (1 - i * .12) * .55 + wob; wide = .052 * (1 - .25 * i / 4) * (.8 + .5 * fbm(p * np.array([1, .6, 1]), 22, 8 + i)); start = .3 + .035 * abs(i - 1.5); end = .9 - .05 * i; c = mix(c, full('#27314a', p), (1 - sstep(wide * .7, wide * 1.15, np.abs(aa - at))) * sstep(start, start + .05, s) * (1 - sstep(end, end + .05, s)) * .9)
        plate = (1 - sstep(.27, .31, s + .05 * np.abs(aa - 1.4))) * sstep(.22, .24, s); c = mix(c, full('#3e4a66', p), plate * band(aa, 1.1, .35, .3) * .5); return c * (1 - .1 * (1 - hide))[..., None] if False else c
    dusk, pale = tint('#39465f', rays=14), tint('#a9b1bb', '#7f8894', .6, .3, rays=8)
    return bony('skipjack-tuna', W, top, bottom, '#232f4e', '#d3d9dd', (.15, lunate(.125, .17), .008), [(.305, .53, [(0, .06), (.05, .098), (.14, .085), (.3, .045), (.55, .024), (.85, .012), (1, .003)], [(0, .05), (.3, .04), (1, .02)], dusk), (.555, .63, sickle(.06, .3), [(0, .05), (.2, .045), (1, .025)], dusk)],
                [(.61, .68, sickle(.056, .3), [(0, .05), (.2, .045), (1, .025)], pale)], None, (.3, .335, .06), pale, eye=(.09, 1.28, .0175, '#5a656d'), gill=.215, mark=mark, line=.2, soft=.28, scales=0, relief=.25, mouth=.085, rough=.24, shine=.4, lateral=0,
                finlets=(.67, .89, 8, .012, '#5c667a'), tailfin=tint('#39445a'), extra=lambda m, f: (ridge_(m, '#242c3f', .885, 1., .022), hand(m, .262, 1.25, 1.62, .125, tint('#2f3b55', '#4d5a72', .7))))


@life('common-remora')
def _():
    # Remora remora: a stout, dark grey-brown fish with a flat head, a lower jaw that sticks out, and an oval sucker with rows of slats on top of its head.
    W = [(0, .02), (.015, .036), (.05, .05), (.11, .062), (.2, .071), (.3, .073), (.42, .067), (.58, .051), (.74, .034), (.88, .02), (1, .015)]
    top = [(0, .008), (.015, .022), (.05, .033), (.11, .042), (.2, .05), (.3, .055), (.42, .056), (.58, .049), (.74, .036), (.88, .024), (1, .02)]
    bottom = [(0, -.012), (.015, -.022), (.05, -.036), (.11, -.05), (.2, -.063), (.3, -.07), (.42, -.07), (.58, -.058), (.74, -.041), (.88, -.026), (1, -.021)]
    def mark(c, p, s, aa, n):
        c = c * (.78 + .44 * fbm(p * np.array([1, .5, 1]), 11, 5))[..., None]; return mix(c, full('#8d8a87', p), sstep(.62, .8, fbm(p, 17, 9)) * .3)
    f = tint('#3d3c40', '#2c2b2f', .6, .3, rays=22); soft_ = tint('#4a484b', '#39383b', .65, .25, rays=14)
    def extra(m, _):
        na, nr = 64, 20; A = np.linspace(0, 2 * PI, na); R = np.linspace(0, 1, nr); s0, s1, half = .012, .345, .054; lay = lambda s, x: curve(top, s) + .0075 - np.minimum(.022, 5.5 * x * x)
        def grid(R_, lift):
            rows = []
            for a in A: s = (s0 + s1) / 2 - np.cos(a) * R_ * (s1 - s0) / 2; x = np.sign(np.sin(a)) * abs(np.sin(a))**.85 * R_ * half * (1 - .22 * np.clip((.2 - s) / .2, 0, 1)); rows.append(np.stack([x, .5 - s, lay(s, x) + lift(R_)], -1))
            return np.stack(rows, 0)
        place = lambda p: ((.5 - p[..., 1] - s0) / (s1 - s0), np.abs(p[..., 0]) / half)
        slats = lambda p: np.abs((((place(p)[0] + .05 * place(p)[1]) * 19) % 1) - .5) * 2
        def disc(p, u, v):
            on = (1 - sstep(.84, .87, v)) * sstep(.05, .1, place(p)[1]); c = mix(full('#5d5755', p), full('#1e1c21', p), sstep(.35, .75, slats(p)) * on); c = mix(c, full('#6d6664', p), sstep(.87, .9, v) * (1 - sstep(.97, 1, v)) * .8); return c * (.9 + .2 * fbm(p, 70))[..., None]
        m.add(grid(R, lambda r: .0025 * sstep(.82, .9, r) - .004 * sstep(.96, 1, r)), disc, .22, lambda p, u, v: (1 - slats(p)) * (v < .86) * 1.6 + fbm(p, 60) * .1, True)
        m.add(grid(np.linspace(1, .99, 3), lambda r: -.03 * (1 - r) / .01 * .5 - .004), lambda p, u, v: full('#5a5557', p), .02, None, True)
        m.tube([(-.034, .468, -.019), (-.022, .495, -.018), (0, .507, -.0175), (.022, .495, -.018), (.034, .468, -.019)], [(0, .008), (.5, .0115), (1, .008)], plain('#4a474b', '#3f3c41', 50), nu=12, nv=20, flat=.8, share=.02)   # the lower jaw reaches past the sucker
        m.foil(lambda a: m.surf(.272 + .012 * a, 1.12 + .5 * a, .1), (.62, -1, .12), [(0, .08), (.2, .118), (.5, .125), (.8, .1), (1, .05)], [(0, 0), (1, .01)], soft_, thick=.005, mirror=True, share=.06)
        m.foil(lambda a: m.surf(.29 + .05 * a, 2.72, .1), (.34, -1, -.5), [(0, .1), (.25, .105), (.7, .07), (1, .03)], [(0, 0), (1, 0)], soft_, thick=.005, mirror=True, share=.04)
    low = [(0, .012), (.06, .045), (.14, .06), (.3, .053), (.7, .038), (1, .014)]
    return bony('common-remora', W, top, bottom, '#434145', '#575456', (.085, [(0, .125), (.15, .122), (.35, .102), (.5, .095), (.65, .102), (.85, .122), (1, .125)], .007), [(.6, .9, low, [(0, .04), (1, .035)], f)], [(.61, .9, low, [(0, .04), (1, .035)], f)], None, None, f,
                eye=(.1, 1.5, .0125, '#7b7360'), gill=.225, mark=mark, line=0, soft=.8, scales=0, relief=.4, mouth=.05, rough=.42, lateral=.2, tailfin=f, extra=extra)


@life('northern-bottlenose-whale')
def _():
    # Hyperoodon ampullatus: a steep, bulging forehead over a short beak like a bottle, a long grey-brown body, a small hooked fin two thirds along, and a tail without a notch.
    W = [(0, .008), (.012, .0125), (.03, .0165), (.045, .0215), (.058, .035), (.07, .046), (.09, .056), (.13, .066), (.2, .079), (.32, .092), (.46, .091), (.6, .072), (.74, .047), (.86, .025), (.95, .013), (1, .009)]
    top = [(0, -.022), (.012, -.016), (.035, -.011), (.05, -.006), (.064, .014), (.082, .042), (.11, .057), (.15, .062), (.2, .07), (.32, .084), (.46, .085), (.6, .073), (.74, .055), (.86, .036), (.95, .02), (1, .007)]
    bottom = [(0, -.036), (.012, -.042), (.035, -.046), (.06, -.052), (.1, -.062), (.16, -.073), (.26, -.087), (.38, -.093), (.52, -.084), (.66, -.063), (.8, -.041), (.92, -.023), (1, -.008)]
    lips = [(.003, -.15), (.03, -.12), (.055, -.28), (.078, -.22), (.088, -.1)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = c * (.84 + .3 * fbm(p * np.array([1, .4, 1]), 8, 3))[..., None]; head = (1 - sstep(.1, .19, s + (n - .5) * .05)); c = mix(c, full('#9d917c', p), head * sstep(-.9, .2, k) * .62); c = mix(c, full('#aba08c', p), (1 - sstep(.05, .065, s)) * .35)
        c = mix(c, full('#4a453f', p), np.exp(-(((s - .128) / .022)**2 + ((aa - 1.72) / .22)**2)) * .6)
        q = p * np.array([1, .6, 1]); warp = (fbm(p, 7, 11) - .5) * .5; scratch = np.maximum(1 - sstep(.006, .016, np.abs(((q[..., 1] * 3 + q[..., 2] * 5.5 + warp) % .42) - .21)), 1 - sstep(.006, .014, np.abs(((q[..., 1] * 4.1 - q[..., 2] * 4 + warp * 1.3) % .55) - .27))) * sstep(.56, .66, fbm(p, 9, 14)); c = mix(c, full('#a59d8f', p), scratch * .55)
        return mix(c, full('#9f978a', p), (1 - sstep(.1, .17, cells(p * np.array([1, .8, 1]), 24, 9))) * sstep(.45, .6, fbm(p, 6, 21)) * .35)
    def melon(b, body):
        b.loft([(0, .438, .004), (0, .43, .01), (0, .4, .0145), (0, .355, .0145), (0, .28, .009)], [(0, .016), (.07, .034), (.25, .05), (.56, .059), (1, .05)], [(0, .014), (.07, .032), (.25, .0465), (.56, .0525), (1, .049)], tag='melon', nv=48, nu=34)
        b.loft([(0, .342, .0655), (0, .333, .0665), (0, .324, .066)], [(0, .003), (.5, .013), (1, .003)], .0035, tag='blow', nv=14, nu=14)
    def fluke(b, body):
        z = float(body.at(body.C, 1.)); y, long, half = -.45, .07, .125
        front = [(0, .6), (.07, .52), (.2, .28), (.5, -.18), (.8, -.66), (1, -1.0)]; back = [(0, -.76), (.1, -.76), (.3, -.74), (.6, -.8), (.85, -.96), (1, -1.08)]
        for sg in (1, -1): sail(b, (0, y, z), (sg, 0, 0), half, [(k, y + long * v) for k, v in front], [(k, y + long * v) for k, v in back], [(0, .013), (.3, .0085), (1, .0022)], 'fluke', 'tail', lo=-.03)
    return whale('northern-bottlenose-whale', '#574d41', '#8b7f6e', W, top, bottom, (.01, .02), (.2, 2.1, .088, .036, .35), None, extra=both(melon, hook(.645, .74, .046, .085, .3, .011), fluke), eye=(.127, 1.72, .0042), mark=mark, line=-.5, soft_=.45, mouth=lips, limb='#5a5349', rough=.34, voxel=.003, finshape=[(0, .75), (.25, 1), (.6, .9), (.85, .55), (1, .2)])

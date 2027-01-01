"""Models of issue #355, the seamount. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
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


@life('silvertip-shark')
def _():
    # Carcharhinus albimarginatus: every fin has a clean white tip and back edge, and the first dorsal fin is tall.
    white = lambda at: tint('#5f676c', '#f3f4f2', at, .05)
    W = [(0, .008), (.03, .031), (.08, .05), (.16, .066), (.28, .078), (.42, .077), (.58, .06), (.74, .036), (.87, .018), (.95, .0125), (1, .009)]
    top = [(0, .006), (.03, .026), (.08, .043), (.16, .061), (.28, .077), (.36, .08), (.5, .07), (.66, .048), (.82, .025), (.94, .016), (1, .018)]
    bottom = [(0, -.006), (.03, -.022), (.08, -.038), (.16, -.052), (.28, -.066), (.42, -.069), (.58, -.054), (.74, -.033), (.87, -.017), (.95, -.013), (1, -.012)]
    return shark('silvertip-shark', '#6b747a', '#eceeea', top, bottom, W, (.325, .43, .098), (.7, .74, .026, 1.1), (.69, .735, .03, 1.1), (.235, .315, .175, .105), (.555, .61, .05), (.135, .21, .115),
                 fins=dict(first=white(.8), second=white(.72), anal=white(.72), pect=white(.84), pelvic=white(.72), tail=white(.84)))


@life('blacktip-shark')
def _():
    # Carcharhinus limbatus: a stout body, a long pointed snout, a pale stripe along each side, and black tips on every fin but the anal fin.
    ink = lambda at: tint('#6d6f6b', at=at, soft=.09, tip='#17181a'); low = tint('#cfcfc8', at=.72, soft=.1, tip='#17181a')
    def tail(p, a, b): c = tint('#6d6f6b')(p, a, b); return mix(c, hexc('#17181a'), np.maximum(sstep(.8, .9, b) * sstep(.78, .86, a), sstep(.93, .97, b) * .8))
    W = [(0, .006), (.03, .026), (.08, .049), (.16, .069), (.28, .086), (.42, .085), (.58, .064), (.74, .037), (.87, .018), (.95, .0125), (1, .009)]
    top = [(0, .004), (.03, .019), (.08, .039), (.16, .062), (.28, .087), (.36, .092), (.5, .079), (.66, .051), (.82, .026), (.94, .016), (1, .018)]
    bottom = [(0, -.004), (.03, -.02), (.08, -.038), (.16, -.057), (.28, -.077), (.42, -.08), (.58, -.061), (.74, -.035), (.87, -.017), (.95, -.013), (1, -.012)]
    def mark(c, p, s, aa, n):  # the grey of the back runs forwards into the white of the side as a wedge
        k = np.cos(aa) + (n - .5) * .1; wedge = np.interp(s, [.36, .5, .66, .8], [-.2, .22, .08, -.35]); white = sstep(.44, .52, s) * (1 - sstep(.7, .78, s)) * band(k, wedge + .12, .06, .1)
        return mix(c, hexc('#e4e2da'), white * .7)
    return shark('blacktip-shark', '#6f6f68', '#dddbd3', top, bottom, W, (.3, .41, .115, .8), (.69, .74, .032, 1.1), (.68, .735, .036, 1.0), (.235, .315, .165, .095), (.545, .6, .05), (.14, .205, .115),
                 fins=dict(first=ink(.8), second=ink(.62), anal=tint('#dfddd6'), pect=ink(.82), pelvic=low, tail=tail), mark=mark, line=-.02, eye=(.092, 1.3, .0085, '#c9bf8a'), mouth=(.078, 22, .044))


def manta(name, front, back, half, thick, top, under, head, tail, dorsal, horn, eye, base=None):
    """A ray that flies through open water. front and back: the edges of its wings, as (part of the half width, y). thick: (body, its half width, wing, its half width).
    top(p, ax) and under(p, ax) paint it. head: (x, y, z, height) of the corner of the mouth. horn(m, side) makes a head fin. tail: (length, radius). dorsal: (y, length, height)."""
    m = Model(); nu, nv = 141, 60; x = np.sin(np.linspace(-1, 1, nu) * PI / 2 * .93) / math.sin(PI / 2 * .93); ax = np.abs(x); lead, trail = curve(front, ax), curve(back, ax); rows = []
    tb, wb, tw, ww = thick
    for k in np.linspace(0, 2, nv * 2):
        up = k <= 1; f = k if up else 2 - k; y = lead + (trail - lead) * f**1.15; r = ax * half
        lip = np.exp(-(r / (head[0] * .93))**8)  # the head is blunt, so that the mouth opens at its front
        shape = np.sin(PI * np.clip(f**.7, 0, 1))**.8; blunt = np.maximum(shape, lip * np.sqrt(np.clip(1 - (f / .3 - 1)**2, 0, 1)) * (f < .3) * .8 + lip * .28 * np.exp(-(f / .05)**2))
        h = tb * np.exp(-(r / wb)**2) + tw * np.exp(-(r / ww)**2) + .0035
        rows.append(np.stack([x * half, y, (h if up else -h * .62) * blunt + .03 * ax**2], -1))
    P = np.stack(rows, 0)
    def paint(p, u, v):
        a = np.abs(p[..., 0]); c = np.where((u < .5)[..., None], top(p, a), under(p, a)); f = np.minimum(u, 1 - u) * 2
        inside = (1 - sstep(.006, .016, f)) * (1 - sstep(head[0] * .84, head[0] * .97, a)); return mix(c, hexc('#0e0c0e'), inside)
    m.add(P, paint, 1.0, lambda p, u, v: fbm(p, 60, 3) * .3 + noise(p, 260) * .15, False)
    k = np.linspace(0, 1, 14)[:, None, None]; room = np.exp(-(ax * half / (head[0] * .9))**8)[None, :]  # the inside of the open mouth
    Q = rows[0] * (1 - k) + rows[-1] * k; Q[..., 1] -= .075 * np.sin(k[..., 0] * PI)**.6 * room; m.add(Q[::-1], lambda p, u, v: hexc('#1b1517') * (.7 + .6 * fbm(p, 30))[..., None], .05, None, False)
    y0 = float(curve(back, np.array([0.]))[0]); body = plain(base or '#2a2c30', None, 30, .3)
    m.tube([(0, y0 + .05, .012), (0, y0 - tail[0] * .4, .008), (0, y0 - tail[0], -.01)], [(0, tail[1]), (.25, tail[1] * .5), (1, .0012)], body, nu=10, share=.05)
    y, l, h = dorsal; m.foil(lambda a: np.array([0, y - l * a, .012 + .012 * (1 - a)]), [0, 0, 1], [(0, h * .55), (.3, h), (.7, h * .75), (1, h * .3)], [(0, h * .8), (1, h * .6)], body, thick=.007, share=.03)
    for sg in (1, -1):
        horn(m, sg); q = np.array([sg * eye[0], eye[1], eye[2]])
        m.ball(q, eye[3], lambda p, v, u, q=q: mix(np.broadcast_to(hexc('#0a0b0d'), p.shape), hexc('#4b4a45'), sstep(.55, .7, np.hypot(p[..., 1] - q[1], p[..., 2] - q[2]) / eye[3])), share=.02)
    return m.build(name, 'skin', 120, .2, rough=.6)


def slits(p, ax, y, gap, many, x0, x1, bow=.4, thin=.0035):
    """The gill slits under a ray, in two rows."""
    return np.max([np.exp(-((p[..., 1] - (y - gap * k) + bow * (ax - x0) * (.5 - k * .16)) / thin)**2) * sstep(x0 - .006, x0 + .006, ax) * (1 - sstep(x1 - .012 - .007 * k, x1 - .007 * k, ax)) for k in range(many)], 0)


@life('giant-oceanic-manta', 'x')
def _():
    # Mobula birostris: black above with two white shoulder patches whose front edges run level with the mouth, and white below with a black
    # mouth, dark spots low on the belly and a dark back edge.
    def top(p, ax):
        w = fbm(p, 7, 12) - .5; f = fbm(p, 40, 3) - .5; y = p[..., 1]; c = np.broadcast_to(hexc('#111316'), p.shape) * (.8 + .4 * fbm(p, 20, 2))[..., None]
        front = 1 - sstep(-.006, .006, y - (.235 - ax * .16) + f * .014); rear = sstep(-.018, .022, y - (.225 - .2 * sstep(.075, .19, ax)) + w * .05 + f * .02)
        patch = front * rear * (1 - sstep(.25, .4, ax + w * .16 + (.12 - y) * .25))
        c = mix(c, hexc('#d9dcdc'), patch * .95); return mix(c, hexc('#c3c7c8'), sstep(.76, .84, ax + w * .08) * .6)
    def under(p, ax):
        w = fbm(p, 7, 22) - .5; y = p[..., 1]; c = np.broadcast_to(hexc('#d2d2cd'), p.shape) * (.93 + .12 * fbm(p, 12, 6))[..., None]
        edge = curve([(0, -.36), (.12, -.33), (.32, -.2), (.6, -.13), (.86, -.2)], ax); c = mix(c, hexc('#4c5055'), (1 - sstep(.02, .1, y - edge + w * .1)) * sstep(.1, .3, ax) * .85)
        c = mix(c, hexc('#5a5e63'), sstep(.62, .84, ax + w * .15) * .6); c = mix(c, hexc('#1d1f22'), sstep(.255, .285, y + w * .04) * (1 - sstep(.18, .26, ax)))
        spot = (1 - sstep(.2, .34, cells(p, 17, 8))) * band(y, -.1, .05, .06) * (1 - sstep(.1, .17, ax)); c = mix(c, hexc('#26282b'), spot)
        g = slits(p, ax, .2, .045, 5, .055, .15); return mix(mix(c, hexc('#2a2527'), g * .85), hexc('#26282b'), np.exp(-(((ax - .155) / .02)**2 + ((y - .015) / .02)**2)) * .9)
    def horn(m, sg):  # partly unrolled, as when it feeds
        dark = lambda p, a, b: mix(np.broadcast_to(hexc('#1b1d20'), p.shape), hexc('#c9cbca'), sstep(.75, 1, a) * .5)
        m.foil(lambda a: np.array([sg * (.148 - .012 * a), .335 - .03 * a, .035 - .085 * a]), [-sg * .14, 1, -.3], [(0, .11), (.2, .17), (.5, .195), (.8, .16), (1, .07)], [(0, 0), (1, 0)], dark, thick=.012, share=.08, curl=.045)
    return manta('giant-oceanic-manta', [(0, .335), (.12, .345), (.18, .345), (.24, .27), (.42, .195), (.65, .08), (.85, -.07), (1, -.25)], [(0, -.4), (.08, -.39), (.2, -.33), (.42, -.22), (.7, -.16), (.88, -.185), (1, -.26)],
                 .87, (.075, .15, .045, .38), top, under, (.155, .34, 0, .06), (.45, .011), (-.3, .075, .055), horn, (.166, .3, .006, .0135), '#1b1d20')


@life('chilean-devil-ray', 'x')
def _():
    # Mobula tarapacana: olive brown above, a long narrow head, wings that sweep back, and white below that turns grey towards the back edge.
    def top(p, ax):
        w = fbm(p, 6, 12) - .5; c = mix(np.broadcast_to(hexc('#4b3f29'), p.shape), hexc('#66573a'), sstep(.35, .7, fbm(p, 4, 2)) * .8) * (.88 + .24 * fbm(p, 26, 2))[..., None]
        c = mix(c, hexc('#322b1e'), sstep(.6, .85, ax + w * .15) * .5); return mix(c, hexc('#3a3222'), sstep(.36, .42, p[..., 1]) * .4)
    def under(p, ax):
        w = fbm(p, 6, 22) - .5; y = p[..., 1]; c = np.broadcast_to(hexc('#d6d5cf'), p.shape) * (.94 + .1 * fbm(p, 12, 6))[..., None]
        line = curve([(0, -.29), (.15, -.16), (.42, -.02), (.82, -.12)], ax) + w * .16 + (fbm(p, 18, 9) - .5) * .06; c = mix(c, hexc('#7b8084'), (1 - sstep(-.03, .03, y - line)) * .85); return mix(c, hexc('#3a3434'), slits(p, ax, .2, .042, 5, .05, .135) * .8)
    def horn(m, sg):  # rolled up into a short, stiff horn
        P = [(sg * .098, .4, -.004), (sg * .108, .47, -.008), (sg * .104, .535, -.02), (sg * .092, .57, -.032)]
        m.tube(P, [(0, .032), (.45, .026), (.85, .014), (1, .003)], lambda p, a, b: mix(np.broadcast_to(hexc('#42391f'), p.shape), hexc('#e6e4dc'), sstep(-.006, -.016, p[..., 2] + (a - .3) * .02) * 1.), nu=18, nv=26, share=.06, flat=1.25)
    return manta('chilean-devil-ray', [(0, .44), (.06, .445), (.125, .44), (.155, .37), (.23, .28), (.42, .21), (.65, .08), (.85, -.1), (1, -.32)], [(0, -.38), (.08, -.37), (.2, -.31), (.42, -.23), (.7, -.18), (.88, -.215), (1, -.33)],
                 .82, (.085, .12, .042, .36), top, under, (.112, .42, 0, .05), (.3, .009), (-.27, .07, .06), horn, (.122, .385, .004, .0125), '#40371f')


@life('rainbow-runner')
def _():
    # Elagatis bipinnulata: a long body with a pointed head, blue-green above, two pale blue stripes with yellow between them, and a deeply forked yellow tail.
    W = [(0, .004), (.05, .023), (.14, .044), (.28, .058), (.45, .06), (.62, .048), (.8, .025), (.92, .012), (1, .009)]
    top = [(0, .002), (.05, .024), (.14, .055), (.28, .083), (.42, .093), (.58, .082), (.75, .053), (.88, .028), (1, .022)]
    bottom = [(0, -.006), (.05, -.026), (.14, -.055), (.28, -.083), (.42, -.094), (.58, -.083), (.75, -.054), (.88, -.027), (1, -.022)]
    def mark(c, p, s, aa, n):
        run = sstep(.06, .12, s) * (1 - sstep(.95, .99, s)); c = mix(c, hexc('#a58d33'), band(aa, 1.28, .12, .1) * run * .8)
        c = mix(c, hexc('#8a9a3c'), band(aa, .95, .1, .1) * run * .35)
        return mix(c, hexc('#4597cc'), np.maximum(band(aa, 1.1 - .1 * np.sin(s * PI), .035, .04), band(aa, 1.5, .045, .04)) * run * .95)
    gold = tint('#94832c', '#6b6126', rays=20); dull = tint('#6f6d38', rays=20); tiny = tint('#a39a45', rays=4)
    def extra(m, f):
        for a in (0, PI): m.fin(.895, .925, a, [(0, .022), (1, .008)], [(0, .035), (1, .03)], tiny, thick=.003, share=.015)
    return bony('rainbow-runner', W, top, bottom, '#1f434e', '#cfd4d3', (.17, forked(.235, .26)), [(.27, .37, spines(.026, .8), [(0, .025), (1, .025)]), (.42, .86, sickle(.062, .34), [(0, .05), (.3, .03), (1, .03)])], [(.6, .86, sickle(.05, .36), [(0, .04), (1, .025)])],
                None, (.25, .285, .055), dull, eye=(.092, 1.2, .0125, '#b9a24e'), gill=.2, mark=mark, line=.42, soft=.16, scales=100, mouth=.06, shine=.2, lateral=0, tailfin=gold, extra=lambda m, f: (extra(m, f), hands(.215, 1.5, .1, .34, dull)(m, f)))


@life('almaco-jack')
def _():
    # Seriola rivoliana: a deep body, a long front lobe on the second fin of the back, and a dark band from the eye up to the nape.
    W = [(0, .008), (.05, .032), (.14, .058), (.28, .074), (.44, .072), (.62, .054), (.8, .026), (.92, .012), (1, .01)]
    top = [(0, .002), (.04, .044), (.1, .088), (.19, .135), (.31, .166), (.42, .165), (.58, .13), (.75, .075), (.88, .036), (1, .025)]
    bottom = [(0, -.02), (.04, -.052), (.1, -.085), (.2, -.12), (.34, -.142), (.48, -.137), (.62, -.108), (.77, -.062), (.89, -.032), (1, -.025)]
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#3b372b'), band(s, .115 + .13 * (1 - np.clip(aa / 1.15, 0, 1.4)), .017, .016) * (1 - sstep(1.2, 1.4, aa)) * .8)
        return mix(c, hexc('#b9a565'), band(aa, 1.32, .06, .12) * sstep(.14, .2, s) * .35)
    f = tint('#55523f', '#34332a', .5, .4, rays=22); return bony('almaco-jack', W, top, bottom, '#57594b', '#b3b2a5', (.2, forked(.235, .3)), [(.33, .42, spines(.03, .8), [(0, .025), (1, .02)]), (.43, .89, sickle(.15, .24), [(0, .12), (.2, .06), (1, .03)])], [(.6, .89, sickle(.105, .28), [(0, .08), (.2, .05), (1, .03)])],
                None, (.28, .33, .105), f, eye=(.12, 1.22, .0165, '#b39a55'), gill=.235, mark=mark, line=.2, soft=.55, scales=100, mouth=.1, shine=.1, lateral=.2, extra=hands(.255, 1.5, .135, .33, f))


@life('pacific-creolefish')
def _():
    # Paranthias colonus: salmon red to olive, with a row of small white spots along the back, a short snout and a deeply forked tail.
    W = [(0, .012), (.04, .036), (.12, .058), (.26, .072), (.42, .07), (.6, .054), (.8, .03), (.93, .016), (1, .012)]
    top = [(0, .012), (.03, .045), (.09, .087), (.18, .128), (.3, .152), (.44, .15), (.6, .122), (.78, .072), (.9, .046), (1, .041)]
    bottom = [(0, -.02), (.03, -.052), (.09, -.088), (.18, -.122), (.32, -.147), (.46, -.142), (.62, -.112), (.78, -.067), (.9, -.044), (1, -.04)]
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#54382f'), (1 - sstep(.1, .5, aa)) * .5); c = mix(c, hexc('#b8402c'), sstep(.75, 1, s) * .6)
        for at, a in ((.34, .72), (.47, .66), (.6, .68), (.72, .74), (.83, .86)): c = mix(c, hexc('#f4f1ec'), 1 - sstep(.8, 1.25, np.hypot((s - at) / .0085, (aa - a) / .075)))
        return mix(c, hexc('#c98a3a'), np.exp(-(((s - .17) / .05)**2 + ((aa - 1.6) / .06)**2)) * .45)
    red = tint('#b23a28', '#9b2c25', rays=22); f = tint('#93402f', '#aa3527', .6, .3, rays=20)
    return bony('pacific-creolefish', W, top, bottom, '#6c3a2c', '#a96a54', (.18, forked(.29, .26)), [(.27, .88, [(0, .02), (.08, .042), (.35, .045), (.55, .036), (.7, .048), (.9, .045), (1, .012)], [(0, .02), (1, .04)])], [(.66, .85, soft(.066), [(0, .04), (1, .04)])],
                None, (.3, .35, .09), f, eye=(.092, 1.18, .0165, '#c9a064'), gill=.235, mark=mark, line=.1, soft=.7, scales=80, mouth=.055, tailfin=red, extra=hands(.262, 1.55, .165, .34, f))


def dotted(base, dot, scale, size, edge, at=.9, rays=16):
    """A fin with small pale dots and a pale edge."""
    B, D, E = hexc(base), hexc(dot), hexc(edge)
    def f(p, a, b):
        c = np.broadcast_to(B, p.shape) * (.8 + .2 * np.abs(np.sin(a * rays * PI))**.4)[..., None]; c = mix(c, D, 1 - sstep(size * .55, size, cells(p, scale, 9)))
        return mix(c, E, sstep(at, at + .05, b))
    return f


@life('leather-bass')
def _():
    # Dermatolepis dermatolepis: a very deep, flattened grouper with a steep forehead and small pale spots on dark skin and fins, and fins edged in yellow.
    W = [(0, .012), (.05, .036), (.14, .062), (.28, .08), (.45, .078), (.62, .06), (.8, .036), (.93, .02), (1, .016)]
    top = [(0, .0), (.04, .048), (.1, .1), (.2, .165), (.33, .205), (.46, .205), (.62, .17), (.78, .112), (.9, .074), (1, .066)]
    bottom = [(0, -.034), (.04, -.07), (.1, -.105), (.2, -.142), (.35, -.168), (.5, -.166), (.65, -.14), (.8, -.09), (.91, -.066), (1, -.06)]
    def mark(c, p, s, aa, n):
        q = p * np.array([.35, 1, 1]); wide = np.abs(((s * 5.6 + (n - .5) * .5) % 1) - .5) * 2; c = mix(c, hexc('#1c201e'), sstep(.45, .85, wide) * .55 * sstep(.2, .3, s))
        group = cells(q, 13, 5); c = mix(c, hexc('#97a093'), (1 - sstep(.25, .4, group + (fbm(q, 60, 7) - .5) * .5)) * .55); near = cells(q, 62, 3) + (noise(q, 90, 2) - .5) * .18
        return mix(c, hexc('#c9cdbb'), (1 - sstep(.2, .32, near)) * (.35 + .6 * sstep(.35, .6, fbm(q, 10, 9))) * sstep(.05, .12, s))
    f = dotted('#242b29', '#c5cab8', 46, .3, '#a9b13a', .88); return bony('leather-bass', W, top, bottom, '#363d3a', '#59605a', (.125, [(0, .16), (.1, .185), (.5, .18), (.9, .185), (1, .16)]), [(.3, .9, [(0, .03), (.1, .06), (.4, .062), (.6, .078), (.85, .085), (.96, .05), (1, .012)], [(0, .02), (.6, .04), (1, .06)])], [(.66, .88, [(0, .035), (.4, .08), (.8, .075), (1, .015)], [(0, .03), (1, .055)])],
                None, (.32, .37, .1), f, eye=(.112, 1.02, .0135, '#a58f55'), gill=.27, mark=mark, line=.0, soft=.8, scales=110, mouth=.1, relief=.4, lateral=.2, extra=hands(.285, 1.6, .17, .42, f))


@life('blue-and-gold-snapper')
def _():
    # Lutjanus viridis: golden yellow, with five pale blue stripes edged in black, a whitish belly and yellow fins.
    W = [(0, .008), (.05, .03), (.14, .054), (.28, .07), (.44, .068), (.62, .05), (.8, .028), (.93, .015), (1, .012)]
    top = [(0, .0), (.05, .046), (.12, .093), (.22, .14), (.34, .165), (.47, .157), (.62, .125), (.78, .08), (.9, .056), (1, .052)]
    bottom = [(0, -.022), (.05, -.057), (.12, -.084), (.22, -.112), (.36, -.13), (.5, -.126), (.65, -.105), (.8, -.066), (.91, -.05), (1, -.048)]
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#9b8a72'), (1 - sstep(.08, .2, s)) * .35); c = mix(c, hexc('#bb920a'), sstep(.9, .97, s) * .8); end = 1 - sstep(.9, .97, s)
        for a, lo in ((.4, .27), (.74, .17), (1.06, .03), (1.42, .03), (1.8, .06)):
            on = sstep(lo, lo + .025, s) * end; d = np.abs(aa - a - .06 * np.sin(s * PI)); c = mix(c, hexc('#2c3a4e'), (1 - sstep(.075, .1, d)) * on); c = mix(c, hexc('#b9d8ec'), (1 - sstep(.045, .062, d)) * on)
        return c
    gold = tint('#c4a00c', '#b38f0a', rays=22); return bony('blue-and-gold-snapper', W, top, bottom, '#bb920a', '#d6d1c2', (.14, forked(.2, .62)), [(.27, .87, [(0, .03), (.12, .07), (.45, .056), (.58, .045), (.75, .058), (.93, .045), (1, .012)], [(0, .025), (1, .045)])], [(.66, .83, soft(.075), [(0, .04), (1, .045)])],
                None, (.3, .35, .09), gold, eye=(.118, 1.1, .0185, '#8a7b5a'), gill=.255, mark=mark, line=-.42, soft=.2, scales=66, mouth=.09, lateral=0, extra=hands(.275, 1.62, .19, .3, gold))


@life('barberfish')
def _():
    # Johnrandallia nigrirostris: a short, deep, silvery yellow body, with a black band along the back, and a black snout tip, eye patch, forehead and bar behind the head.
    W = [(0, .01), (.05, .018), (.1, .024), (.17, .046), (.3, .064), (.46, .064), (.64, .046), (.82, .024), (.94, .014), (1, .011)]
    top = [(0, .008), (.05, .022), (.1, .05), (.18, .15), (.28, .25), (.4, .315), (.54, .325), (.7, .262), (.84, .15), (.94, .07), (1, .056)]
    bottom = [(0, -.026), (.05, -.042), (.1, -.07), (.18, -.132), (.3, -.205), (.44, -.255), (.58, -.262), (.74, -.215), (.87, -.115), (.95, -.058), (1, -.05)]
    ink = hexc('#15130f')
    def mark(c, p, s, aa, n):
        y, z = .5 - p[..., 1], p[..., 2]; face = 1 - sstep(.235, .27, y + .12 * (z + .02) * (z < 0)); c = mix(c, hexc('#d5d3cb'), face)
        depth = curve(top, np.clip(y, 0, 1)) - z; fore = (1 - sstep(.045, .06, depth - .12 * np.clip(y - .13, 0, 1))) * sstep(.09, .115, y) * (1 - sstep(.25, .275, y + (n - .5) * .03)) * (z > .03); c = mix(c, hexc('#241e18'), fore * .92)
        c = mix(c, ink, 1 - sstep(.036, .044, np.hypot(y - .152, (z - .03) * .95))); c = mix(c, ink, band(y, .043, .02, .008) * (z > -.024)); c = mix(c, hexc('#d9d3cb'), (1 - sstep(.014, .022, y)) * .8)
        c = mix(c, ink, np.exp(-((y - .268 - .1 * (.02 - z) * (z < .02) - .05 * z) / .009)**2) * sstep(-.13, -.09, z) * (1 - sstep(.05, .08, z)))
        edge = curve(top, np.clip(y, 0, 1)) - z; c = mix(c, ink, sstep(.345, .39, y - .03 * (1 - np.clip(edge / .05, 0, 1))) * (1 - sstep(.05, .062, edge)) * (1 - sstep(.955, .985, y))); return mix(c, ink, band(y, .955, .017, .01) * (z > -.012))
    gold = tint('#d6ab0c', '#f0d63a', .6, .3, rays=18)
    def back(p, a, b): c = tint('#d6ab0c', '#f3dc4a', .6, .3, rays=20)(p, a, b); return mix(c, ink, (1 - sstep(.22, .34, b)) * sstep(.3, .42, a))
    return bony('barberfish', W, top, bottom, '#cdb21c', '#d3c46a', (.12, square(.15)), [(.3, .93, [(0, .02), (.06, .06), (.2, .075), (.42, .055), (.6, .07), (.8, .1), (.94, .075), (1, .02)], [(0, .03), (.5, .05), (1, .085)], back)], [(.62, .92, [(0, .05), (.15, .075), (.4, .075), (.75, .09), (.95, .05), (1, .015)], [(0, .04), (1, .08)], gold)],
                None, (.36, .4, .13), gold, eye=(.152, 1.27, .021, '#4a2c1c'), gill=.27, mark=mark, line=-.1, soft=.9, scales=52, mouth=.03, lateral=0, extra=hands(.305, 1.5, .18, .3, gold))


@life('giant-hawkfish')
def _():
    # Cirrhitus rivulatus: a heavy head, thick lower rays in its front fins, and olive marks edged in black and pale blue, like writing.
    W = [(0, .016), (.05, .05), (.14, .079), (.27, .094), (.42, .087), (.6, .063), (.8, .036), (.93, .02), (1, .016)]
    top = [(0, .012), (.03, .058), (.09, .107), (.2, .146), (.32, .164), (.46, .16), (.62, .13), (.78, .09), (.9, .066), (1, .06)]
    bottom = [(0, -.03), (.04, -.066), (.12, -.1), (.24, -.126), (.38, -.134), (.54, -.125), (.68, -.1), (.81, -.07), (.91, -.057), (1, -.054)]
    def pattern(q, s, z):
        """How deep a point is in the olive marks: 1 is the middle and 0 is outside. Rays run back from the eye, and broken bars cross the body."""
        w = np.stack([fbm(q, 9, 40 + i) - .5 for i in range(2)], -1); y = s + w[..., 0] * .06; h = z + w[..., 1] * .07; ang = np.arctan2(h - .05, y - .1)
        head = .5 + .5 * np.sin(ang * 8 + 30 * np.hypot(y - .1, h - .05) + 5 * w[..., 0]); wide = .5 + .5 * np.cos((y - .335) / .113 * 2 * PI); fine = np.abs(noise(q, 17, 3) - .5) * 2 + np.abs(noise(q, 30, 8) - .5)
        return mix(head[..., None], (.2 + wide**.6 * (1.15 - fine * 1.05))[..., None], sstep(.25, .33, s + w[..., 1] * .08))[..., 0]
    def lines(c, k):
        c = mix(c, hexc('#74b3c4'), sstep(.55, .59, k)); c = mix(c, hexc('#15171a'), sstep(.62, .66, k)); return mix(c, hexc('#5a4a1a'), sstep(.76, .81, k))
    def mark(c, p, s, aa, n): return lines(c, pattern(p * np.array([.3, 1, 1]), s, p[..., 2]) * (1 - sstep(2.2, 2.7, aa)))
    def fin(p, a, b): c = tint('#56645e', rays=14, dark=.35)(p, a, b); return lines(c, noise(p * np.array([.3, 1, 1]), 34, 5) * .95 * sstep(.05, .2, b))
    pale = tint('#77857b', '#55635f', .3, .5, rays=9, dark=.45)
    def extra(m, f):  # the lower rays of the front fin are thick and free, to prop it up
        for sg in (1, -1):
            for i in range(6):
                c = m.surf(.31 + .012 * i, 2.02 + .05 * i, .1) * np.array([sg, 1, 1]); d = np.array([sg * (.055 + .004 * i), -.07 - .008 * i, -.075 + .004 * i]); m.tube([c, c + d * .55, c + d + np.array([0, -.012, 0])], [(0, .0062), (.6, .0048), (1, .002)], plain('#a9b5aa', '#5f6c69', 40), nu=8, nv=12, share=.012)
    return bony('giant-hawkfish', W, top, bottom, '#54625c', '#8c9488', (.115, [(0, .165), (.12, .18), (.5, .165), (.88, .18), (1, .165)]), [(.3, .86, [(0, .035), (.1, .075), (.3, .07), (.52, .04), (.62, .075), (.72, .085), (.9, .06), (1, .015)], [(0, .02), (1, .05)], fin)], [(.66, .8, soft(.09), [(0, .035), (1, .05)], fin)],
                None, (.34, .39, .095), pale, eye=(.108, .98, .0165, '#7b5f35'), gill=.27, mark=mark, line=.0, soft=.6, scales=54, mouth=.1, tailfin=fin, extra=lambda m, f: (extra(m, f), hands(.285, 1.62, .17, .4, pale, .55)(m, f)), lateral=0)


@life('rosy-lipped-batfish')
def _():
    # Ogcocephalus porrectus: a flat, wedge-shaped fish with a horn between the eyes, a fringe round its edge, arm-like fins that it walks on, and red lips.
    b = Body(); pale, dark = hexc('#94835f'), hexc('#35281a'); t = np.linspace(0, 1, 30)
    wide = [(0, .035), (.08, .1), (.25, .165), (.5, .235), (.75, .29), (.9, .285), (1, .2)]; high = [(0, .035), (.1, .062), (.35, .082), (.7, .075), (1, .05)]
    b.loft([(0, .4, .0), (0, .25, .012), (0, .08, .012), (0, -.06, .006)], wide, high, power=1.75, tag='disc', nv=70, nu=60)
    b.loft([(0, .05, .02), (0, -.12, .012), (0, -.28, .006), (0, -.44, .004)], [(0, .12), (.35, .085), (.7, .05), (1, .03)], [(0, .08), (.35, .065), (.7, .043), (1, .032)], tag='tail', nv=50)
    b.loft([(0, .3, .065), (0, .37, .077), (0, .44, .081), (0, .465, .081)], [(0, .05), (.4, .03), (.8, .016), (1, .007)], [(0, .035), (.4, .024), (.8, .014), (1, .006)], tag='horn', nv=26, nu=16)
    for sg in (1, -1):
        b.ball((sg * .072, .305, .066), (.032, .036, .028), tag='brow'); b.hard._w = None
        s = f'{sg}'; r = np.array([sg * .235, -.055, -.015]); up = b.joint('arm' + s, r, (0, 0, 1), amp=.34, phase=0 if sg > 0 else PI, bias=0, rest=0); el = b.joint('hand' + s, r + [sg * .1, -.09, -.02], (0, 1, 0), up, amp=sg * .16, phase=PI / 2 if sg > 0 else -PI / 2, bias=0, rest=0)
        b.loft([r - [sg * .06, -.03, 0], r + [sg * .055, -.04, -.004], r + [sg * .1, -.09, -.02], r + [sg * .12, -.135, -.045]], [(0, .034), (.4, .027), (.75, .026), (1, .03)], [(0, .026), (.5, .02), (1, .012)], move=[(.15, .4, up), (.62, .85, el)], tag='arm', nv=40, nu=20)
        b.hard.foil(lambda a, r=r, sg=sg: r + np.array([sg * (.146 - .052 * a), -.115 - .03 * a, -.042]), [sg * .4, -.85, -.4], [(0, .075), (.3, .1), (.7, .1), (1, .07)], [(0, .0), (1, .02)], tint('#8a7452', '#5d4a30', .55, .3, rays=9, dark=.45), thick=.006, share=.05); b.hard.parts[-1]['move'] = lambda p, k=b.joints.at(el): np.broadcast_to([0., k, 1.], (len(p), 3)).copy()
        h = np.array([sg * .062, .14, -.05]); leg = b.joint('leg' + s, h, (1, 0, 0), amp=.3, phase=PI if sg > 0 else 0, rest=0)
        b.loft([h + [0, .0, .02], h + [sg * .022, -.01, -.03], h + [sg * .045, -.035, -.066]], [(0, .02), (.6, .013), (1, .016)], [(0, .018), (1, .008)], move=[(.1, .4, leg)], tag='arm', nv=26, nu=16)
        b.hard.foil(lambda a, h=h, sg=sg: h + np.array([sg * (.05 - .02 * a), -.03 - .018 * a, -.06]), [sg * .5, -.75, -.22], [(0, .04), (.5, .055), (1, .04)], [(0, 0), (1, .01)], tint('#a08a66', '#6b563a', .5, .3, rays=5, dark=.4), thick=.005, share=.02); b.hard.parts[-1]['move'] = lambda p, k=b.joints.at(leg): np.broadcast_to([0., k, 1.], (len(p), 3)).copy()
        eyeball(b.hard, (sg * .094, .315, .072), 0.018, (sg * .85, .45, .35), '#8a7440', pupil=.6, white='#2b2116')
        g = np.random.default_rng(3)
        for i in range(34):  # the fringe of small skin flaps
            k = .02 + .93 * i / 33; q = float(np.interp(k, t, curve(wide, t))); y = float(np.interp(k, [0, .33, .67, 1], [.4, .25, .08, -.06])); c = np.array([sg * q * .985, y, -.012 + .012 * (k > .2)]); d = np.array([sg, .25, -.35]) * g.uniform(.014, .024)
            b.hard.tube([c - d * .4, c + d * .5, c + d + [0, 0, -.003]], [(0, .0048), (.6, .0034), (1, .0008)], plain('#b3a37f', '#6b5a3e', 60), nu=5, nv=5, share=.002, flat=.5)
    # The mouth is small and faces forwards and down, under the horn.
    b.hard.tube([(-.052, .392, -.03), (-.03, .418, -.022), (0, .426, -.019), (.03, .418, -.022), (.052, .392, -.03)], [(0, .004), (.5, .0088), (1, .004)], plain('#b5281f', '#7c1a16', 50), nu=12, nv=26, share=.03)
    b.hard.tube([(-.05, .39, -.034), (-.028, .413, -.034), (0, .421, -.034), (.028, .413, -.034), (.05, .39, -.034)], [(0, .004), (.5, .0068), (1, .004)], plain('#c0453a', '#8a2a22', 50), nu=12, nv=26, share=.03)
    b.hard.ball((0, .4, .02), (.012, .02, .01), plain('#7d6b4c'), share=.01)  # the lure, folded away under the horn
    fin = tint('#a8946e', '#54422c', .45, .2, rays=8, dark=.4)
    b.hard._w, b.hard._h, b.hard._c = [(0, .03), (1, .02)], [(0, .03), (1, .028)], [(0, .005), (1, .004)]
    b.hard.tail(.94, .06, [(0, .11), (.25, .14), (.5, .148), (.75, .14), (1, .11)], fin, thick=.008); b.hard.foil(lambda a: np.array([0, -.2 - .06 * a, .045 - .006 * a]), [0, 0, 1], [(0, .035), (.4, .05), (1, .015)], [(0, .03), (1, .03)], fin, thick=.005, share=.03)
    b.hard.foil(lambda a: np.array([0, -.27 - .05 * a, -.03]), [0, 0, -1], [(0, .02), (.5, .03), (1, .01)], [(0, .03), (1, .03)], fin, thick=.005, share=.02)
    def paint(p, n):
        q = p * np.array([1, 1, .4]); m = fbm(q, 7, 8); c = mix(np.broadcast_to(pale, p.shape), dark, sstep(.44, .53, m + .06 * (fbm(q, 40, 2) - .5)) * .88); c = mix(c, hexc('#c2b38f'), (1 - sstep(.33, .42, m)) * .6)
        c = mix(c, hexc('#6d1f16'), sstep(.36, .39, p[..., 1]) * (1 - sstep(.045, .065, np.abs(p[..., 0]))) * (1 - sstep(.03, .05, p[..., 2])) * .85)
        c = mix(c, hexc('#33271a'), 1 - sstep(.032, .042, np.hypot(np.abs(p[..., 0]) - .1, p[..., 1] - .02))); c = mix(c, hexc('#c4bba6'), sstep(.25, .6, -n[..., 2])); return c * (.86 + .28 * fbm(p, 70, 5))[..., None]
    return b.build('rosy-lipped-batfish', paint, voxel=.0045, soft=3, relief=lambda p, n: (1 - np.minimum(cells(p, 34, 4), .75)) * .9 + fbm(p, 90, 3, 2) * .25, bump=1.4, rough=.75)

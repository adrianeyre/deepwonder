"""Models of issue #356, open blue water and the Sargasso Sea. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Model, cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, eye as eyeball, moves
from life.bodies import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def ridge_(m, colour, s0=.86, s1=.99, wide=.02, thick=.007):
    """The keel on each side of the tail of a fast swimmer: one low blade without a gap under it."""
    m.fin(s0, s1, PI / 2, [(0, wide * .1), (.3, wide * .75), (.6, wide), (.85, wide * .6), (1, wide * .1)], [(0, 0), (.5, .004), (1, 0)], tint(colour), mirror=True, thick=thick, share=.02, sink=.3)


def hand(m, s, a0, a1, long, paint, out=.22, drop=.12, shape=None, thick=.005, share=.05):
    """A front fin that lies along the side of a fish: it is rooted in a short upright line and points backwards."""
    m.foil(lambda a: m.surf(s + .008 * a, a0 + (a1 - a0) * a, .06), (out, -1, -drop), [(k, long * h) for k, h in shape or [(0, .8), (.15, 1), (.4, .86), (.7, .55), (1, .3)]], [(0, 0), (1, 0)], paint, thick, share=share, mirror=True)


# --- sharks ---------------------------------------------------------------------------------------------
def teeth(m, mouth, n, long, half, colour='#e9e6da'):
    """The narrow teeth of a mackerel shark, which show even when its mouth is shut."""
    front, bend = mouth; W, H, C = m._w, m._h, m._c
    for x in np.linspace(-half, half, n):
        s = front + bend * x * x; w, h, c = (float(curve(T, np.array([s]))[0]) for T in (W, H, C)); z = c - h * math.sqrt(max(0, 1 - min(.98, abs(x) / w)**2)); q = np.array([x * .97, .5 - s, z + .0025])
        m.tube([q, q + [0, .001, -long * .6], q + [0, -.001, -long]], [(0, .0016), (.5, .0011), (1, .0002)], plain(colour, '#cfc8b4', 60), nu=5, nv=5, share=.003)


@life('shortfin-mako')
def _():
    # Isurus oxyrinchus: a sharp cone of a snout, large black eyes, long gill slits, tiny second fins, a keel and a tail like a crescent. Metallic blue over white.
    W = [(0, .004), (.02, .017), (.06, .034), (.12, .052), (.2, .066), (.31, .078), (.43, .08), (.57, .068), (.72, .044), (.85, .024), (.94, .018), (1, .012)]
    top = [(0, .008), (.02, .019), (.06, .035), (.12, .051), (.2, .066), (.31, .081), (.42, .086), (.56, .075), (.72, .048), (.86, .022), (.95, .014), (1, .014)]
    bottom = [(0, -.001), (.02, -.013), (.06, -.03), (.12, -.047), (.2, -.063), (.31, -.078), (.43, -.081), (.57, -.067), (.72, -.042), (.86, -.02), (.95, -.013), (1, -.012)]
    fin = tint('#3a5a7c', '#27405c', .8, .15); under = lambda p, a, b: mix(np.broadcast_to(hexc('#3d5b79'), p.shape), hexc('#22364c'), sstep(.6, .95, b))
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#7f9db3'), band(k, .1, .12, .22) * sstep(.1, .3, s) * .55); return mix(c, hexc('#2a4158'), sstep(.55, 1, k) * .55)
    return shark('shortfin-mako', '#46647f', '#eef0ef', top, bottom, W, (.4, .505, .118, .62, .035), (.83, .855, .017, 1.), (.835, .86, .019, 1.), (.305, .385, .185, .1), (.66, .71, .045), (.165, .185, .165),
                 fins=dict(first=fin, second=fin, anal=fin, pect=under, pelvic=tint('#8fa3b3'), tail=fin), eye=(.105, 1.28, .0125, '#0c0d11'), pupil=.9, gills=(.236, .0165, .95, 2.35), mark=mark, line=-.04, soft=.07, mouth=(.075, 30, .04), 
                 extra=lambda m, f: (teeth(m, (.077, 30), 15, .0085, .034), ridge_(m, '#3a5a7c')), rough=.4)


@life('oceanic-whitetip-shark')
def _():
    # Carcharhinus longimanus: a very large, rounded first fin and long front fins like paddles, all with mottled white tips, on a bronze-grey body.
    W = [(0, .012), (.03, .036), (.08, .056), (.16, .073), (.28, .085), (.42, .084), (.58, .064), (.74, .038), (.87, .02), (.95, .014), (1, .01)]
    top = [(0, .01), (.03, .03), (.08, .048), (.16, .067), (.28, .087), (.38, .094), (.5, .083), (.66, .054), (.82, .03), (.94, .018), (1, .02)]
    bottom = [(0, -.006), (.03, -.022), (.08, -.039), (.16, -.055), (.28, -.071), (.42, -.074), (.58, -.057), (.74, -.035), (.87, -.019), (.95, -.014), (1, -.013)]
    def tipped(at, colour='#7d766a', soft=.09, dark=None):
        def f(p, a, b):
            n = fbm(p, 34, 3); c = np.broadcast_to(hexc(colour), p.shape) * (.9 + .2 * fbm(p, 60, 4))[..., None]; k = b + (n - .5) * .22
            if dark: return mix(c, hexc(dark), sstep(at, at + soft, k) * .75)
            c = mix(c, hexc('#f4f3ee'), sstep(at, at + soft, k)); return mix(c, hexc(colour), (1 - sstep(.18, .3, cells(p, 95, 7))) * band(b, at + .08, .1, .06) * .7)
        return f
    def tips(where, lo, hi, colour='#7d766a'):
        def f(p, a, b):
            c = np.broadcast_to(hexc(colour), p.shape) * (.9 + .2 * fbm(p, 60, 4))[..., None]; k = where(p) + (fbm(p, 30, 3) - .5) * .05 + (fbm(p, 110, 6) - .5) * .03; k = sstep(lo, hi, k); return mix(mix(c, hexc('#f4f3ee'), k), hexc(colour), (1 - sstep(.2, .32, cells(p, 90, 7))) * k * (1 - k) * 2.4)
        return f
    blunt = [(0, .075), (.1, .14), (.24, .175), (.42, .183), (.58, .172), (.72, .13), (.84, .06), (.93, .028), (1, .02)]
    def extra(m, f):
        m.fin(.335, .475, 0, blunt, [(0, .05), (.3, .085), (.6, .075), (.85, .045), (1, .03)], tips(lambda p: p[..., 2], .195, .225), thick=.013, share=.14)
        m.fin(.27, .37, 2.0, [(0, .2), (.12, .275), (.32, .295), (.52, .28), (.7, .2), (.86, .09), (1, .045)], [(0, .1), (.3, .14), (.7, .11), (1, .04)], tips(lambda p: np.abs(p[..., 0]), .265, .305), mirror=True, thick=.013, out=1.86, sink=.25, share=.16)
    return shark('oceanic-whitetip-shark', '#7d766a', '#e9e4d8', top, bottom, W, (.4, .41, .002), (.76, .8, .034, 1.05), (.755, .8, .038, 1.05), (.3, .31, .003, .003), (.59, .655, .06), (.15, .25, .135),
                 fins=dict(second=tipped(.7, dark='#3a362f'), anal=tipped(.65, dark='#3a362f'), pelvic=tipped(.75), tail=tipped(.84)), eye=(.09, 1.3, .0085, '#b9ad84'), gills=(.215, .016, 1.3, 2.0), mouth=(.062, 20, .047), extra=extra, line=-.18)


@life('porbeagle')
def _():
    # Lamna nasus: a very stout, dark blue-grey body, a first fin with a white patch at its free back corner, and a second small keel on the tail.
    W = [(0, .004), (.02, .02), (.06, .041), (.12, .062), (.2, .08), (.31, .096), (.43, .097), (.57, .08), (.72, .05), (.85, .026), (.94, .019), (1, .012)]
    top = [(0, .01), (.02, .024), (.06, .043), (.12, .064), (.2, .084), (.31, .102), (.42, .106), (.56, .091), (.72, .056), (.86, .024), (.95, .014), (1, .015)]
    bottom = [(0, -.002), (.02, -.017), (.06, -.038), (.12, -.06), (.2, -.081), (.31, -.1), (.43, -.104), (.57, -.085), (.72, -.05), (.86, -.022), (.95, -.013), (1, -.013)]
    ink = tint('#434f5b'); second = tint('#414c58')
    def first(p, a, b): return mix(ink(p, a, b), hexc('#eceeec'), sstep(.8, .87, a + (fbm(p, 40) - .5) * .06) * (1 - sstep(.75, 1, b) * .2))
    def extra(m, f):
        teeth(m, (.075, 28), 15, .0075, .036); ridge_(m, '#434f5b')
        for sg in (1, -1): m.tube([m.surf(.955, 1.95) * np.array([sg, 1, 1]), m.surf(.99, 1.95) * np.array([sg * 1.5, 1, 1.1]), m.surf(.999, 1.95) * np.array([sg, 1, 1]) + [0, -.025, -.006]], [(0, .001), (.5, .0045), (1, .001)], plain('#434f5b'), flat=.5, nu=8, nv=12, share=.012)
    return shark('porbeagle', '#46535f', '#eef0ee', top, bottom, W, (.33, .46, .125, .62, .035), (.83, .855, .018, 1.), (.835, .86, .02, 1.), (.3, .39, .18, .095), (.645, .7, .045), (.165, .19, .16),
                 fins=dict(first=first, second=second, anal=tint('#c5cacc'), pect=tint('#46535f', '#2f3943', .7), pelvic=tint('#b9c0c4'), tail=ink), eye=(.1, 1.28, .0125, '#0c0d11'), pupil=.9, gills=(.232, .0165, 1.0, 2.35), line=-.16, soft=.09, mouth=(.073, 28, .042), extra=extra, rough=.42)


# --- fish -----------------------------------------------------------------------------------------------
@life('atlantic-bluefin-tuna')
def _():
    # Thunnus thynnus: a very deep, round body, short front fins, a low first fin and a taller sickle behind it, yellow finlets edged with black, and dark keels.
    W = [(0, .004), (.03, .026), (.08, .05), (.16, .074), (.28, .092), (.42, .096), (.56, .083), (.7, .056), (.82, .029), (.91, .013), (1, .008)]
    top = [(0, .0), (.03, .029), (.08, .058), (.16, .092), (.28, .123), (.4, .133), (.54, .12), (.68, .084), (.8, .046), (.9, .02), (1, .014)]
    bottom = [(0, -.012), (.03, -.037), (.08, -.064), (.16, -.097), (.28, -.127), (.4, -.135), (.54, -.12), (.68, -.082), (.8, -.044), (.9, -.02), (1, -.014)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); rows = np.abs(np.sin(s * 74)) * sstep(.35, .55, s) * (1 - sstep(.86, .92, s)) * band(k, -.5, .35, .15); c = mix(c, hexc('#f2f4f4'), sstep(.75, 1, rows) * .35)
        c = mix(c, hexc('#c8b98a'), band(k, .08, .05, .12) * sstep(.2, .3, s) * (1 - sstep(.8, .95, s)) * .3); return mix(c, hexc('#1a2733'), sstep(.86, .95, s) * .8)
    dusk, pale = tint('#39485a', rays=14), tint('#8d99a2', '#6d7f8e', .6, .3, rays=10); gold = tint('#4b4f55', '#7d6a45', .5, .4)
    return bony('atlantic-bluefin-tuna', W, top, bottom, '#1f3a57', '#c3cbcf', (.185, lunate(.145, .16), .009), [(.27, .5, [(0, .05), (.06, .095), (.2, .075), (.5, .04), (.85, .02), (1, .004)], [(0, .05), (.3, .045), (1, .02)], dusk), (.53, .595, sickle(.125, .2), [(0, .09), (.2, .085), (1, .03)], gold)],
                [(.575, .64, sickle(.115, .2), [(0, .085), (.2, .08), (1, .03)], tint('#a9b0b0', '#a59a72', .4, .5))], None, (.29, .325, .075), pale, eye=(.09, 1.33, .0145, '#cfd2c6'), gill=.225, mark=mark, line=.18, soft=.3, scales=130, relief=.25, mouth=.09, rough=.26, shine=.35, lateral=.25,
                finlets=(.63, .885, 9, .014, '#d9ba3a'), tailfin=tint('#26323f'), extra=lambda m, f: (ridge_(m, '#1c2833', .885, 1., .024), hand(m, .25, 1.3, 1.68, .17, tint('#2c3d50', '#46586a', .7))))


@life('swordfish')
def _():
    # Xiphias gladius: a long flat bill like a sword, a very large eye, one tall stiff fin right behind the head, no pelvic fins, one keel on each side and a wide tail.
    W = [(0, .013), (.03, .022), (.07, .036), (.13, .052), (.22, .065), (.34, .067), (.5, .06), (.66, .045), (.8, .028), (.91, .014), (1, .009)]
    top = [(0, .012), (.03, .026), (.07, .044), (.13, .066), (.2, .082), (.3, .085), (.46, .077), (.62, .06), (.78, .036), (.9, .018), (1, .014)]
    bottom = [(0, -.012), (.03, -.03), (.07, -.048), (.13, -.066), (.22, -.08), (.34, -.083), (.5, -.075), (.66, -.054), (.8, -.033), (.9, -.018), (1, -.013)]
    ink = tint('#2a3340', '#1f2732', .6); mark = lambda c, p, s, aa, n: mix(c, hexc('#5a6f93'), band(np.cos(aa), .3, .14, .3) * .45)
    def extra(m, fp):
        ridge_(m, '#2a3340', .885, .995, .026)
        blade_ = lambda p, a, b: mix(np.broadcast_to(hexc('#333c4a'), p.shape), hexc('#8d939a'), sstep(.55, .8, np.abs(b * 2 - 1) * 0 + (fbm(p, 20) * .4 + (p[..., 2] < .004) * .4)))
        m.tube([(0, .47, .004), (0, .53, .004), (0, .68, .004), (0, .8, .003), (0, .9, .002)], [(0, .021), (.15, .0165), (.35, .0125), (.8, .0085), (.96, .005), (1, .0008)], blade_, nu=20, nv=50, flat=.42, share=.09)
        m.tube([(0, .46, -.013), (0, .5, -.0155), (0, .535, -.0125)], [(0, .013), (.5, .0085), (1, .0012)], plain('#8b939d', '#6b7482'), nu=14, nv=14, flat=.6, share=.02)
    return bony('swordfish', W, top, bottom, '#303a50', '#b4bac1', (.215, lunate(.155, .15), .009), [(.165, .285, [(0, .13), (.08, .185), (.22, .13), (.42, .07), (.7, .035), (1, .008)], [(0, .125), (.1, .13), (.4, .08), (1, .03)], ink), (.875, .9, sickle(.022, .5), [(0, .02), (1, .02)], ink)],
                [(.6, .69, sickle(.085, .25), [(0, .075), (.2, .07), (1, .03)], ink), (.865, .89, sickle(.02, .5), [(0, .02), (1, .02)], ink)], (.215, .255, 2.35, .125, .09, ink), None, ink, eye=(.082, 1.36, .0185, '#2b4a78'), gill=.185, mark=mark, line=.05, soft=.45, scales=0, relief=.4, mouth=.075, rough=.3, lateral=0, tailfin=ink, extra=extra)


# --- whales and dolphins --------------------------------------------------------------------------------
def sail(b, base, out, long, front, back, thick, tag, move=None, lo=-.3):
    """A fin whose slices all lie along the body, so that its foot sinks into the skin without a ledge. front and back: its edges, as places along y, from its foot (0) to its tip (1)."""
    base, out = np.array(base, float), np.array(out, float); t = np.linspace(0, 1, 40); k = np.clip(lo + (1 - lo) * t, 0, 1); f, r = curve(front, k), curve(back, k); blunt = np.sqrt(np.clip(1 - k**9, .0, 1)); half = np.maximum((f - r) / 2 * (.12 + .88 * blunt), .0012); shift = (f + r) / 2 - base[1]
    b.loft([base + out * long * lo, base + out * long], list(zip(t, half)), list(zip(t, np.maximum(curve(thick, k), .0011) * (.4 + .6 * blunt))), move=[(-2, -1, move)] if move else None, up=(1, 0, 0) if abs(out[2]) > .5 else (0, 0, 1), tag=tag, nv=40, nu=26)
    q = b.pieces[-1]; s = np.interp((q['v'] - base) @ out / long, lo + (1 - lo) * t, shift); q['v'][:, 1] += s; q['C'] = q['C'] + np.outer(shift, [0, 1, 0])


def hook(s0, s1, high, lean, hollow=.3, thick=.0115):
    """The back fin of a whale or dolphin. lean: how far behind the front of its foot its tip is."""
    def f(b, body):
        m = (s0 + s1) / 2; z = float(body.at(body.C, m) + body.at(body.H, m)) - .004; y0, y1 = .5 - s0, .5 - s1; tip = y0 - lean; w = y0 - y1
        k = np.linspace(0, 1, 9); front = [(a, y0 - lean * a**1.35 - w * .05 * math.sin(a * PI)) for a in k]; back = [(a, y1 + (tip - .012 - y1) * a**1.1 + hollow * w * math.sin(a**.8 * PI)) for a in k]
        sail(b, (0, m * 0 + (y0 + y1) / 2, z), (0, 0, 1), high, front, back, [(0, thick), (.5, thick * .55), (1, thick * .22)], 'dorsal')
    return f


def tailfin(half, long, thick=.0085):
    """The flat tail of a whale, with a bent front edge, pointed tips and a notch in the middle."""
    def f(b, body):
        z = float(body.at(body.C, 1.)); y = -.445
        front = [(0, .6), (.07, .52), (.2, .3), (.5, -.16), (.8, -.66), (1, -1.02)]; back = [(0, -.42), (.06, -.5), (.15, -.63), (.35, -.68), (.65, -.8), (.88, -1.0), (1, -1.1)]
        for sg in (1, -1): sail(b, (0, y, z), (sg, 0, 0), half, [(k, y + long * v) for k, v in front], [(k, y + long * v) for k, v in back], [(0, thick * 1.5), (.3, thick), (1, thick * .25)], 'fluke', 'tail', lo=-.03)
    return f


def both(*parts): return lambda b, body: [p(b, body) for p in parts]


def oval_scars(p, scale, seed=9, size=.16): return 1 - sstep(size * .6, size, cells(p * np.array([1, .8, 1]), scale, seed))


@life('sei-whale')
def _():
    # Balaenoptera borealis: slim and dark steel grey, one ridge on the head, a mouth that turns down at the tip, a tall hooked fin two thirds along, and pale round scars.
    W = [(0, .006), (.02, .02), (.06, .036), (.12, .051), (.19, .062), (.28, .068), (.4, .07), (.54, .06), (.68, .043), (.82, .024), (.93, .012), (1, .008)]
    top = [(0, -.002), (.02, .01), (.06, .022), (.12, .036), (.17, .046), (.24, .054), (.38, .062), (.54, .056), (.68, .043), (.82, .031), (.93, .02), (1, .008)]
    bottom = [(0, -.012), (.02, -.028), (.06, -.046), (.12, -.063), (.19, -.075), (.28, -.08), (.4, -.077), (.54, -.062), (.68, -.044), (.82, -.031), (.93, -.02), (1, -.008)]
    def grooves(p, s, k): return np.abs(np.sin(np.arctan2(p[..., 0], -(p[..., 2] + .0)) * 26)) * sstep(.03, .06, s) * (1 - sstep(.42, .46, s)) * sstep(.12, .3, -k)
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#c9ccca'), sstep(.45, .85, -k + (n - .5) * .7) * sstep(.1, .17, s) * (1 - sstep(.4, .5, s)) * .75); c = c * (1 - .28 * (1 - grooves(p, s, k)) * (sstep(.03, .06, s) * (1 - sstep(.42, .46, s)) * sstep(.12, .3, -k)))[..., None]
        c = mix(c, hexc('#8f979b'), oval_scars(p, 34) * sstep(.3, .45, s) * .55); return mix(c, hexc('#7f888d'), sstep(.55, .8, fbm(p * np.array([1, .3, 1]), 9, 4)) * .35)
    def extra(b, body):
        b.loft([(0, .488, .004), (0, .44, .0235), (0, .37, .0405), (0, .335, .0455)], [(0, .002), (.5, .0034), (1, .003)], [(0, .003), (.6, .0048), (1, .003)], tag='ridge', nv=30, nu=12)
        for sg in (1, -1): b.loft([(sg * .004, .345, .0445), (sg * .0055, .33, .0478), (sg * .0045, .315, .0475)], .0045, .004, tag='blow', nv=12, nu=10)
    return whale('sei-whale', '#39434a', '#727c82', W, top, bottom, (.01, .02), (.215, 2.15, .088, .027, .5), None, eye=(.148, 1.72, .0036), mark=mark, line=-.55, soft_=.35, mouth=[(.004, .3), (.03, .12), (.08, .1), (.12, -.02), (.15, -.32)],
                 extra=both(extra, hook(.625, .725, .058, .1, .34), tailfin(.115, .068)), relief=lambda p, s, k: grooves(p, s, k) * .9 - oval_scars(p, 34) * .15, voxel=.0028, finshape=[(0, .8), (.25, 1), (.5, .9), (.75, .6), (.92, .3), (1, .1)])


@life('short-finned-pilot-whale')
def _():
    # Globicephala macrorhynchus: black-brown, a round bulging head with a short upturned mouth, a low, wide and hooked fin far forward, and flippers like sickles.
    W = [(0, .02), (.012, .042), (.04, .058), (.09, .071), (.17, .085), (.28, .096), (.42, .094), (.56, .076), (.7, .05), (.82, .028), (.93, .013), (1, .009)]
    top = [(0, .035), (.012, .057), (.04, .074), (.08, .08), (.13, .08), (.2, .086), (.3, .098), (.44, .097), (.58, .082), (.72, .064), (.84, .046), (.94, .024), (1, .008)]
    bottom = [(0, -.012), (.012, -.03), (.04, -.047), (.09, -.063), (.17, -.08), (.28, -.092), (.42, -.09), (.56, -.077), (.7, -.058), (.83, -.04), (.94, -.021), (1, -.008)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#686c6f'), np.exp(-((s - .5 - .06 * (1 - k)) / .045)**2) * sstep(.3, .85, k + (n - .5) * .7) * .42); c = mix(c, hexc('#8a8d8e'), np.exp(-((s - .2) / .05)**2) * sstep(.75, .95, -k) * .6); c = mix(c, hexc('#7c8082'), sstep(.88, .97, -k) * band(s, .42, .16, .08) * .5)
        near = np.exp(-((aa - (1.32 - (s - .085) * 2.2)) / .06)**2) * sstep(.1, .13, s) * (1 - sstep(.2, .27, s)); c = mix(c, hexc('#5f6467'), near * .5)
        lips = curve([(.004, -.5), (.05, -.36), (.085, -.12)], np.clip(s, .004, .085)); return mix(c, hexc('#6d6b68'), np.exp(-((k - lips - .1) / .06)**2) * (1 - sstep(.08, .09, s)) * .5)
    return whale('short-finned-pilot-whale', '#2b2a2b', '#353435', W, top, bottom, (.01, .02), (.215, 2.2, .16, .058, .75), None, extra=both(hook(.28, .475, .08, .165, .26, .014), tailfin(.125, .078)), eye=(.1, 1.5, .0052), mark=mark, mouth=[(.004, -.5), (.05, -.36), (.085, -.12)], power=2.05,
                 finshape=[(0, .8), (.2, .95), (.42, .9), (.65, .6), (.86, .3), (1, .08)], rough=.28)


@life('striped-dolphin')
def _():
    # Stenella coeruleoalba: a dark stripe from the eye to the vent, a second one from the eye to the flipper, and a pale brush stroke that sweeps up towards the fin.
    W = [(0, .006), (.02, .012), (.05, .015), (.08, .021), (.11, .037), (.16, .053), (.24, .067), (.36, .078), (.48, .074), (.62, .053), (.76, .032), (.88, .017), (.95, .011), (1, .009)]
    top = [(0, -.02), (.02, -.013), (.05, -.009), (.08, .004), (.1, .029), (.13, .046), (.2, .06), (.32, .078), (.45, .083), (.6, .069), (.75, .05), (.88, .032), (.95, .02), (1, .008)]
    bottom = [(0, -.032), (.02, -.037), (.05, -.04), (.08, -.044), (.12, -.054), (.2, -.068), (.32, -.081), (.46, -.081), (.6, -.064), (.74, -.043), (.88, -.028), (.95, -.018), (1, -.008)]
    def mark(c, p, s, aa, n):
        dark, grey, white, ink = hexc('#303843'), hexc('#606c77'), hexc('#eceeed'), hexc('#262c35'); w = (n - .5) * .06; a = aa + w
        low = curve([(0, 1.72), (.1, 1.72), (.25, 1.86), (.45, 1.98), (.62, 2.1), (.74, 2.6), (1, 3.0)], s); high = curve([(0, .95), (.12, .95), (.28, 1.02), (.45, 1.05), (.56, .75), (.68, .2), (1, -.3)], s)
        c = np.broadcast_to(grey, p.shape) * (.94 + .12 * fbm(p * np.array([1, .2, 1]), 30))[..., None]; c = mix(c, white, sstep(low - .03, low + .03, a))
        c = mix(c, dark, 1 - sstep(high - .07, high + .07, a))
        # The pale stroke goes from the side up and back into the dark back, under the fin.
        up = curve([(.18, 1.2), (.32, .92), (.46, .5), (.54, .3)], np.clip(s, .18, .54)); c = mix(c, hexc('#a4aeb5'), np.exp(-((a - up) / (.05 + .13 * (1 - np.clip((s - .2) / .34, 0, 1))))**2) * sstep(.2, .28, s) * (1 - sstep(.48, .55, s)) * .9)
        line = curve([(.11, 1.62), (.2, 1.72), (.4, 1.92), (.6, 2.12), (.7, 2.45)], np.clip(s, .11, .7)); width = curve([(.1, .05), (.2, .05), (.45, .085), (.62, .14), (.72, .05)], np.clip(s, .1, .72)); c = mix(c, ink, (1 - sstep(width * .7, width, np.abs(a - line))) * sstep(.1, .12, s) * (1 - sstep(.69, .73, s)))
        c = mix(c, ink, (1 - sstep(.03, .045, np.abs(a - curve([(.11, 1.62), (.17, 1.9), (.225, 2.15)], np.clip(s, .11, .225))))) * sstep(.108, .12, s) * (1 - sstep(.225, .235, s)))
        c = mix(c, ink, (1 - sstep(.5, .85, np.hypot((s - .113) / .016, (a - 1.6) / .24)))); c = mix(c, ink, (1 - sstep(.07, .085, s)) * (1 - sstep(1.5, 1.75, a + .1 * np.sin(s * 9)))); return mix(c, ink, (1 - sstep(.02, .03, np.abs(a - 1.45))) * band(s, .09, .02, .01))
    return whale('striped-dolphin', '#4a545f', '#e9ebea', W, top, bottom, (.01, .02), (.225, 2.12, .135, .05, .6), None, extra=both(hook(.43, .575, .088, .15, .3), tailfin(.115, .072)), eye=(.115, 1.56, .0055), mark=mark, mouth=[(.004, .1), (.05, .0), (.085, .12), (.1, .1)], limb='#343c46', rough=.28)


@life('false-killer-whale')
def _():
    # Pseudorca crassidens: long and slender, nearly black, a rounded head without a beak, a long mouth, and flippers with an elbow.
    W = [(0, .012), (.02, .036), (.06, .052), (.13, .066), (.24, .08), (.38, .086), (.54, .076), (.7, .053), (.83, .031), (.93, .015), (1, .01)]
    top = [(0, .012), (.02, .037), (.06, .055), (.12, .066), (.2, .078), (.36, .088), (.52, .082), (.68, .068), (.82, .05), (.93, .027), (1, .008)]
    bottom = [(0, -.02), (.02, -.036), (.06, -.05), (.13, -.062), (.24, -.075), (.38, -.081), (.54, -.072), (.7, -.056), (.83, -.041), (.93, -.024), (1, -.008)]
    mouth = [(.008, -.5), (.04, -.46), (.08, -.34), (.112, -.1)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#565a5e'), (1 - sstep(.3, .75, PI - aa)) * sstep(.16, .22, s) * (1 - sstep(.42, .52, s)) * .8); at = curve(mouth, np.clip(s, .008, .112))
        c = mix(c, hexc('#7b8084'), np.exp(-((k - at + .13) / .1)**2) * (1 - sstep(.105, .118, s)) * .65); return mix(c, hexc('#54595d'), np.exp(-((k - at - .12) / .08)**2) * (1 - sstep(.105, .12, s)) * .5)
    return whale('false-killer-whale', '#26292d', '#2b2e32', W, top, bottom, (.01, .02), (.2, 2.15, .115, .048, .55), None, extra=both(hook(.435, .575, .064, .135, .28), tailfin(.115, .072)), eye=(.105, 1.42, .0052), mark=mark, mouth=mouth, finshape=[(0, .7), (.2, .95), (.42, 1.08), (.6, .8), (.85, .42), (1, .14)])


# --- turtle and bird ------------------------------------------------------------------------------------
@life('leatherback-turtle')
def _():
    # Dermochelys coriacea: no hard plates, but dark leathery skin with seven ridges along the back, many pale spots, a hooked beak with two notches, and very long front flippers.
    W = [(0, .06), (.05, .115), (.15, .165), (.3, .185), (.5, .168), (.7, .115), (.88, .05), (1, .006)]
    top = [(0, .045), (.08, .08), (.25, .112), (.45, .115), (.7, .082), (.9, .038), (1, .008)]
    bottom = [(0, -.05), (.08, -.075), (.25, -.095), (.45, -.09), (.7, -.06), (.9, -.02), (1, -.006)]
    ink, pale = hexc('#333b41'), hexc('#b4bbbb')
    def spots(p, scale, much): p = p + (np.stack([noise(p, 90, i) for i in (1, 2, 3)], -1) - .5) * .016; a = 1 - sstep(much * .4, much, cells(p, scale * 1.5, 5)); b = 1 - sstep(much * .4, much * .9, cells(p, scale * 3.1, 8)); return np.clip(a * .75 * sstep(.36, .56, fbm(p, 14, 4)) + b * .7 * sstep(.38, .6, fbm(p, 9, 6)), 0, 1)
    ridge = lambda x: np.max([np.exp(-((x - k) / .022)**2) for k in (-.9, -.6, -.29, 0, .29, .6, .9)], 0)
    skin = lambda p, n: mix(mix(np.broadcast_to(ink, p.shape) * (.85 + .3 * fbm(p, 22, 3))[..., None], pale, spots(p, 40, .42) * .85), hexc('#b39a96'), sstep(.3, .85, -n[..., 2]) * .3)
    dome = lambda p, s, x, n: mix(mix(np.broadcast_to(hexc('#3b444b'), p.shape) * (.8 + .4 * fbm(p, 16, 2))[..., None], hexc('#76818a'), ridge(x) * .75), pale, np.clip(spots(p, 36, .44) * .85 + sstep(.52, .75, fbm(p, 30, 9)) * .3, 0, 1))
    under = lambda p, s, x: mix(mix(np.broadcast_to(ink, p.shape), pale, spots(p, 36, .44) * .8), mix(np.broadcast_to(hexc('#c7bab5'), p.shape), hexc('#4a4e52'), sstep(.45, .62, fbm(p, 16, 6)) * .7), 1 - sstep(.42, .78, np.abs(x) + (fbm(p, 10, 8) - .5) * .5))
    def beak(b, y, hz, hw, hh):
        head = [(-2, -1, 'head')]
        b.loft([(0, y - .08, hz + hh * .2), (0, y - .02, hz + hh * .06), (0, y + .035, hz - hh * .14), (0, y + .052, hz - hh * .56)], [(0, hw * 1.0), (.3, hw * .84), (.6, hw * .54), (.85, hw * .28), (1, hw * .06)], [(0, hh * .74), (.35, hh * .62), (.65, hh * .44), (.86, hh * .27), (1, hh * .08)], move=head, tag='head', nu=26, nv=36)
        b.loft([(0, y - .08, hz - hh * .46), (0, y - .02, hz - hh * .56), (0, y + .034, hz - hh * .52)], [(0, hw * .88), (.45, hw * .66), (.8, hw * .34), (1, hw * .1)], [(0, hh * .42), (.6, hh * .26), (1, hh * .08)], move=head, tag='head', nu=22, nv=24)
        for sg in (1, -1):  # the line of the mouth, down to the corner
            P = [(sg * hw * .16, y + .044, hz - hh * .42), (sg * hw * .45, y + .02, hz - hh * .34), (sg * hw * .75, y - .02, hz - hh * .34), (sg * hw * .97, y - .06, hz - hh * .42)]
            b.hard.tube(P, [(0, .0012), (.5, .0022), (1, .001)], plain('#14171a', '#0d0f11'), nu=6, nv=20, share=.01); moves(b.hard, 1, b.joints, 'head')
            b.hard.ball((sg * hw * .13, y + .039, hz + hh * .06), (.0022, .0026, .002), plain('#0d0f11'), nu=8, nv=6, share=.004); moves(b.hard, 1, b.joints, 'head')
    return turtle('leatherback-turtle', (.3, -.5), W, top, bottom, (.115, .06, .056, .005, .028), (.19, .13, -.005, .47, .14, .42), (-.33, .06, -.015, .15, .1, .2), skin, dome, under, eye=('#1c1712', .0085), tail=.03, relief=lambda p, s, x: ridge(x) * 1.5 + fbm(p, 60) * .15, beak=beak)


@life('corys-shearwater', 'x')
def _():
    # Calonectris borealis: grey-brown above and white below, long wings with dark tips, and a yellow bill with a dark mark near its hooked tip.
    W = [(0, .018), (.05, .035), (.1, .041), (.16, .041), (.24, .053), (.36, .072), (.5, .077), (.66, .066), (.8, .046), (.92, .026), (1, .01)]
    top = [(0, .02), (.05, .043), (.1, .05), (.17, .048), (.26, .054), (.4, .067), (.55, .064), (.7, .052), (.84, .036), (1, .01)]
    bottom = [(0, -.006), (.05, -.02), (.1, -.026), (.17, -.034), (.27, -.055), (.4, -.076), (.55, -.076), (.7, -.057), (.84, -.031), (1, -.006)]
    brown, head, dark = hexc('#6f6355'), hexc('#7f7a72'), hexc('#2b251f')
    def plumage(c, p, s, aa, n):
        up = 1 - sstep(1.42, 1.72, aa + (n - .5) * .3 + (1 - sstep(.12, .22, s)) * -.12); scaly = np.abs(((s * 42 + .5 * (np.floor(aa * 9) % 2)) % 1) - .5) * 2
        back = mix(np.broadcast_to(head, p.shape), brown * (.86 + .3 * scaly)[..., None], sstep(.14, .3, s)); back = mix(back, hexc('#cfc8bb'), band(s, .9, .025, .03) * .5); return mix(c, back, up)
    def bill(b, body):
        for part in b.hard.parts: part.pop('move', None)  # which joint moves a feather is worked out after the wing is simplified, from its place
        skin_ = b.owned
        def owned(p):
            out = skin_(p)
            for sg in (1, -1):
                m = p[:, 0] * sg > .05; out[m] = b.joints.weigh(p[m, 0] * sg, [(.05, .17, f'wing{sg}'), (.028 + 1.32 * .34, .028 + 1.32 * .54, f'wingtip{sg}')])
            return out
        b.owned = owned
        gold = lambda p, u, v: mix(np.broadcast_to(hexc('#dfb14a'), p.shape), hexc('#3b3226'), sstep(.545, .556, p[..., 1]) * (1 - sstep(.572, .58, p[..., 1]) * .5)) * (.92 + .16 * fbm(p, 70))[..., None]
        b.hard.tube([(0, .485, .009), (0, .52, .009), (0, .552, .008), (0, .573, .0055), (0, .579, -.0045)], [(0, .0125), (.4, .0088), (.75, .0066), (.92, .005), (1, .0008)], gold, nu=14, nv=26, share=.03)
        b.hard.tube([(0, .485, -.0015), (0, .52, .001), (0, .564, .001)], [(0, .0095), (.6, .0052), (1, .0014)], gold, nu=12, nv=18, share=.02)
        for sg in (1, -1): b.hard.tube([(sg * .0025, .497, .0195), (sg * .0025, .518, .0185), (sg * .0025, .53, .0165)], [(0, .0035), (.8, .003), (1, .001)], gold, nu=8, nv=8, share=.006)
    def above(t, c, p):
        k = mix(brown * np.ones(p.shape), dark, np.clip(sstep(.42, .62, t) * sstep(.2, .45, c) + sstep(.62, .85, t) * .9, 0, 1)); k = mix(k, dark, sstep(.36, .5, c) * .55); return mix(k, hexc('#a89f90'), sstep(.85, 1, np.abs(((c * 9) % 1) - .5) * 2) * (1 - sstep(.4, .55, c)) * .45)
    def below(t, c, p):
        edge = np.clip((1 - sstep(.035, .08, c)) + sstep(.76, .88, c) * (.7 + .3 * t) + sstep(.7, .82, t + c * .1), 0, 1); return mix(np.broadcast_to(hexc('#f0eeea'), p.shape), hexc('#38312a'), edge * .95)
    wings = dict(root=(.028, .135, .02), half=1.32, chord=[(0, .2), (.08, .205), (.3, .185), (.5, .172), (.7, .142), (.86, .092), (.96, .042), (1, .012)], line=[(0, 0), (.2, .06), (.4, .12), (.58, .1), (.8, -.02), (1, -.2)], lift=[(0, 0), (.2, .04), (.42, .06), (.75, .025), (1, -.055)], above=above, below=below, slots=.1, flap=.3, fold=.24, glide=.04, feathers=30)
    return bird('corys-shearwater', W, top, bottom, plumage, wings, (.03, .062, .165, [(0, 1), (.5, .95), (1, .7)], '#4b433a'), bill, (.075, 1.2, .0062, '#2a1d14'))


# --- the floating weed ----------------------------------------------------------------------------------
@life('planehead-filefish')
def _():
    # Stephanolepis hispidus: a thin, deep body with a small mouth at a pointed snout, one barbed spine over the eye, a loose flap at the belly, a fan tail and weed-like blotches.
    W = [(0, .012), (.04, .021), (.12, .034), (.25, .05), (.42, .055), (.6, .045), (.78, .03), (.9, .019), (1, .015)]
    top = [(0, .012), (.03, .035), (.08, .068), (.16, .125), (.24, .178), (.33, .205), (.46, .215), (.6, .2), (.73, .15), (.84, .085), (.92, .053), (1, .05)]
    bottom = [(0, -.022), (.03, -.045), (.08, -.072), (.17, -.128), (.28, -.2), (.38, -.262), (.45, -.285), (.5, -.262), (.6, -.215), (.74, -.14), (.85, -.075), (.92, -.05), (1, -.048)]
    def mark(c, p, s, aa, n):
        q = p * np.array([1, .55, 1]); c = mix(c, hexc('#a78d5a'), sstep(.42, .62, fbm(q, 11, 3)) * .7); c = mix(c, hexc('#4a3a20'), sstep(.53, .62, fbm(q, 15, 12)) * .85); c = mix(c, hexc('#5a4728'), (1 - sstep(.16, .26, cells(q, 34, 4))) * .5)
        c = mix(c, hexc('#f3ecd6'), (1 - sstep(.1, .18, cells(p, 26, 14))) * .5); return mix(c, hexc('#2e2413'), arc(s, aa, .275, 1.35, 1.75, .004, .0) * .8)
    ray = lambda p, a, b: hexc('#b9a56b') * ((.74 + .26 * np.abs(np.sin(a * 30 * PI))**.4) * (.9 + .2 * fbm(p, 30)))[..., None]
    def tail_(p, a, b): c = ray(p, a, b); return mix(mix(c, hexc('#5c4a28'), band(b, .42, .07, .08) * .6), hexc('#5c4a28'), band(b, .82, .07, .08) * .6)
    def extra(m, fp):
        at = m.surf(.245, 0); spine = [at + [0, .012, -.02], at + [0, .008, .07], at + [0, -.01, .19]]; m.tube(spine, [(0, .013), (.5, .0085), (1, .0012)], plain('#c4ad72', '#6d5730', 40), nu=10, nv=18, share=.03)
        for k in np.linspace(.25, .92, 8):
            for sg in (1, -1): c = at + [sg * .003, -.002 - .012 * k * k, .19 * k]; m.tube([c, c + [sg * .009, -.007, -.004], c + [sg * .013, -.011, -.013]], [(0, .0034), (1, .0004)], plain('#8b7443'), nu=5, nv=6, share=.003)
        m.foil(lambda a: at + [0, -.004 - .05 * a, -.006], (0, -.1, 1), [(0, .1), (.3, .06), (1, .004)], [(0, .012), (1, 0)], ray, .003, share=.02)
        hand(m, .3, 1.52, 1.86, .085, ray, out=.55, drop=.05, shape=[(0, .7), (.2, .95), (.5, 1), (.8, .9), (1, .6)])
    return bony('planehead-filefish', W, top, bottom, '#cfbf8c', '#ded3ab', (.115, [(0, .15), (.2, .19), (.5, .21), (.8, .19), (1, .15)], .006), [(.5, .86, [(0, .05), (.12, .105), (.4, .09), (.85, .05), (1, .012)], [(0, .035), (1, .03)])], [(.53, .86, [(0, .05), (.14, .095), (.4, .085), (.85, .05), (1, .012)], [(0, .035), (1, .03)])],
                None, None, ray, eye=(.205, .95, .024, '#d8b13f'), gill=3., mark=mark, scales=0, relief=.55, mouth=.03, rough=.6, lateral=0, tailfin=tail_, extra=extra)


@life('grey-triggerfish')
def _():
    # Balistes capriscus: a deep, thin grey body with a small mouth and fleshy lips, eyes set high, a first fin of three spines, tall soft fins with blue marks, and long tips on the tail.
    W = [(0, .017), (.03, .028), (.1, .046), (.22, .07), (.38, .08), (.55, .068), (.72, .045), (.85, .027), (.93, .019), (1, .016)]
    top = [(0, .012), (.03, .036), (.09, .078), (.18, .138), (.28, .192), (.38, .217), (.5, .222), (.62, .2), (.74, .142), (.85, .078), (.93, .05), (1, .048)]
    bottom = [(0, -.022), (.03, -.045), (.09, -.082), (.2, -.143), (.32, -.2), (.44, -.238), (.54, -.235), (.66, -.185), (.77, -.112), (.87, -.064), (1, -.046)]
    blue = hexc('#4f8fd0')
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#3b4447'), sstep(.0, .8, np.sin(s * 21 - 1.2)) * sstep(.35, .6, fbm(p * np.array([1, .8, 1]), 7, 5)) * .6 * (1 - sstep(1.2, 2.1, aa))); c = mix(c, blue, (1 - sstep(.13, .22, cells(p, 30, 6))) * (1 - sstep(.9, 1.35, aa)) * .75)
        g = arc(s, aa, .3, 1.35, 1.75, .005, 0); c = mix(c, hexc('#e6e4de'), (1 - sstep(.012, .03, s)) * .6); wavy = np.abs(((aa * 5 + .4 * np.sin(s * 40)) % 1) - .5) * 2; c = mix(c, blue, sstep(.8, .95, wavy) * band(s, .1, .05, .03) * band(aa, 2.0, .3, .15) * .5); return mix(c, hexc('#2c3338'), g * .8)
    def ray(p, a, b):
        c = hexc('#5f6c74') * ((.78 + .22 * np.abs(np.sin(a * 26 * PI))**.4) * (.9 + .2 * fbm(p, 30)))[..., None]; w = np.abs(((b * 5 + .5 * np.sin(a * 23)) % 1) - .5) * 2; return mix(mix(c, blue, sstep(.6, .9, w) * .42), hexc('#4a78ac'), sstep(.9, .98, b) * .6)
    spiny = lambda p, a, b: mix(hexc('#66737b') * np.ones(p.shape), blue, sstep(.5, .75, np.abs(((b * 4 + a * 3) % 1) - .5) * 2) * .55)
    def extra(m, fp):
        at = m.surf(.31, 0)
        for k, (d, h) in enumerate(((0, .165), (.055, .1), (.105, .055))): q = m.surf(.31 + d, 0); m.tube([q + [0, .006, -.02], q + [0, .0, h * .5], q + [0, -.02, h]], [(0, .0125 - .003 * k), (.5, .008 - .002 * k), (1, .0012)], plain('#6f7b80', '#4f5a60', 40), nu=10, nv=14, share=.02)
        hand(m, .325, 1.42, 1.82, .1, tint('#66737a', rays=12), out=.5, drop=.0, shape=[(0, .75), (.2, 1), (.5, 1), (.8, .85), (1, .55)])
        q = m.surf(.52, PI); m.tube([q + [0, .03, .02], q + [0, .0, -.006], q + [0, -.03, -.008]], [(0, .012), (.6, .008), (1, .002)], plain('#7d8788'), nu=8, nv=10, share=.01)
    return bony('grey-triggerfish', W, top, bottom, '#5b6668', '#a2aaa9', (.135, [(0, .25), (.07, .195), (.2, .15), (.5, .125), (.8, .15), (.93, .195), (1, .25)], .007),
                [(.31, .455, [(0, .155), (.1, .145), (.38, .09), (.72, .045), (1, .004)], [(0, .02), (1, .005)], spiny), (.545, .84, [(0, .09), (.14, .18), (.32, .13), (.7, .075), (1, .02)], [(0, .05), (.2, .075), (1, .03)], ray)],
                [(.57, .84, [(0, .08), (.15, .165), (.34, .12), (.7, .07), (1, .02)], [(0, .05), (.2, .07), (1, .03)], ray)], None, None, ray, eye=(.235, .88, .024, '#8fa6b4'), gill=3., mark=mark, scales=44, relief=.55, mouth=.03, rough=.45, lateral=0, line=-.1, soft=.6, tailfin=ray, extra=extra)


@life('sargassum-nudibranch')
def _():
    # Scyllaea pelagica: a soft, high body on a narrow foot, two pairs of ragged flaps on the back, two more flaps at the head and a crest on the tail: like a scrap of weed.
    b = Body(); amber, olive, white, rust = hexc('#a8773a'), hexc('#85702f'), hexc('#fbf6ea'), hexc('#7a3c14'); g = np.random.default_rng(4)
    b.loft([(0, .43, .0), (0, .33, .012), (0, .15, .03), (0, -.05, .035), (0, -.25, .02), (0, -.4, .004), (0, -.485, -.004)], [(0, .03), (.1, .048), (.35, .07), (.6, .066), (.8, .045), (1, .012)], [(0, .035), (.1, .055), (.35, .082), (.6, .078), (.8, .06), (1, .02)], tag='body', nv=80, nu=40)
    b.loft([(0, .45, -.045), (0, .2, -.058), (0, -.2, -.055), (0, -.46, -.03)], [(0, .012), (.2, .026), (.7, .024), (1, .006)], [(0, .014), (.5, .03), (1, .01)], tag='foot', nv=50, nu=20)
    def flap(name, root, out, long, wide, thick, phase, ragged=4, amp=.14, axis=None):
        root = np.array(root, float); d = np.array(out, float); d /= np.linalg.norm(d); bow = np.array([0, -.12, .06]) * long; pts = [root - d * .03, root + d * long * .35, root + d * long * .75 + bow * .5, root + d * long + bow]
        j = b.joint(name, root, axis or (0, 1, 0), amp=amp, phase=phase); b.loft(pts, [(0, wide * .36), (.3, wide * .34), (.6, wide * .55), (.85, wide * .62), (1, wide * .3)], [(0, thick * 1.5), (.4, thick), (1, thick * .45)], move=[(.05, .4, j)], up=np.cross(d, [0, 1, .1]), tag='flap', nv=40, nu=24)
        side_ = np.array([0, 1., .1]); side_ -= d * (side_ @ d); side_ /= np.linalg.norm(side_)
        for i in range(ragged * 2 + 1):  # its torn edge
            k = i / (ragged * 2) * 2 - 1; e = root + d * long * (1.0 - .42 * abs(k)**1.6) + bow * (1 - abs(k)) + side_ * k * wide * .57; tip = (d * (1 - .7 * abs(k)) + side_ * k * 1.1) * .034 * g.uniform(.5, 1.2)
            b.loft([e - tip * .7, e + tip * .4, e + tip], [(0, .021), (.6, .012), (1, .002)], [(0, .008), (1, .002)], move=[(-2, -1, j)], tag='flap', nv=10, nu=10)
    for sg in (1, -1):
        flap(f'fore{sg}', (sg * .04, .1, .085), (sg * .62, .12, .8), .2, .17, .011, 0); flap(f'hind{sg}', (sg * .035, -.16, .08), (sg * .66, -.2, .74), .17, .15, .01, 1.3); flap(f'horn{sg}', (sg * .022, .33, .045), (sg * .42, .34, .85), .13, .1, .0085, .7, 3, .1)
        for y in (.4, .43): b.loft([(sg * .015, y, -.005), (sg * .045, y + .03, -.006)], [(0, .012), (1, .004)], .008, tag='body', nv=10, nu=10)
    for sg in (1, -1): b.loft([(sg * .02, .36, .052), (sg * .034, .24, .082), (sg * .042, .1, .104), (sg * .042, -.03, .1), (sg * .036, -.16, .09), (sg * .018, -.32, .052), (0, -.4, .03)], [(0, .004), (.5, .008), (1, .004)], [(0, .008), (.2, .02), (.38, .026), (.5, .012), (.66, .024), (1, .008)], tag='ridge', nv=60, nu=12)
    flap('crest', (0, -.37, .035), (0, -.62, .72), .1, .09, .008, 2., 3, .12)
    for i in range(26):  # small warts along the flanks
        y = g.uniform(-.38, .36); sg = g.choice([-1, 1]); b.ball((sg * .064 * (1 - abs(y) * .7), y, .02 + g.uniform(-.05, .04)), g.uniform(.005, .009), tag='body')
    def paint(p, n):
        c = mix(np.broadcast_to(amber, p.shape), olive, sstep(.4, .65, fbm(p, 6, 2)) * .7) * (.85 + .3 * fbm(p, 34, 4))[..., None]; d, along = b.near(p, 'flap'); on = 1 - sstep(1.1, 1.8, d); c = mix(c, hexc('#d9b56a'), on * along * .55)
        c = mix(c, rust, sstep(.55, .68, fbm(p * np.array([1, .5, 1]), 18, 9)) * .55); c = mix(c, hexc('#8a4212'), (1 - sstep(.9, 1.5, b.near(p, 'ridge')[0])) * (.35 + .65 * sstep(.4, .6, fbm(p, 24, 17))) * (1 - on * .6))
        c = mix(c, white, (1 - sstep(.14, .24, cells(p * np.array([1, .45, .8]), 40, 6))) * sstep(.42, .56, fbm(p, 12, 11)) * .85); c = mix(c, hexc('#3f7fd8'), (1 - sstep(.1, .15, cells(p, 26, 21))) * .85); return mix(c, hexc('#e3cf98'), 1 - sstep(-.068, -.056, p[..., 2]))
    for sg in (1, -1): b.hard.ball((sg * .04, .35, .03), .0055, plain('#17120d'), nu=10, nv=8, share=.006)
    return b.build('sargassum-nudibranch', paint, voxel=.0036, relief=lambda p, n: fbm(p, 60, 3) * .5 + (1 - np.minimum(cells(p, 55), .7)) * .3, rough=.32, bump=.8)


@life('sargassum-shrimp')
def _():
    # Latreutes fucorum: slender, with a deep, flat blade in front of the eyes nearly as long as its shell, short feelers and fine legs. Yellow-brown with blue and white dots.
    b = Body(); base, brown = hexc('#b3963a'), hexc('#7d6428'); ink = plain('#b08f35', '#7b5e22', 60)
    b.loft([(0, .24, .004), (0, .1, .012), (0, -.02, .02), (0, -.14, .022), (0, -.27, .006), (0, -.37, -.012), (0, -.415, -.018)], [(0, .028), (.12, .04), (.35, .05), (.6, .043), (.85, .027), (1, .019)], [(0, .029), (.12, .042), (.35, .053), (.6, .048), (.85, .032), (1, .02)], tag='body', nv=90, nu=36)
    b.loft([(0, .2, .032), (0, .3, .026), (0, .4, .026), (0, .498, .034)], [(0, .008), (.4, .0045), (1, .0018)], [(0, .02), (.35, .027), (.8, .021), (.95, .013), (1, .004)], tag='beak', nv=40, nu=16)
    for x, a in ((0, 0), (.5, .3), (-.5, .3), (.95, .55), (-.95, .55)):  # the tail fan
        d = np.array([math.sin(a) * np.sign(x), -math.cos(a), -.12]); q = np.array([x * .012, -.4, -.018]); b.loft([q, q + d * .05, q + d * (.1 if x else .115)], [(0, .008), (.55, .0165), (1, .006)], [(0, .008), (1, .002)], tag='fan', nv=20, nu=14)
    for sg in (1, -1):
        eyeball(b.hard, (sg * .034, .238, .026), .0145, (sg, .3, .15), '#2a2016', pupil=.7, white='#cdbb78', share=.03); b.loft([(sg * .015, .22, .018), (sg * .031, .236, .025)], .008, .008, tag='body', nv=8, nu=10)
        for x, z, l, r in ((.012, .012, .13, .003), (.02, -.004, .17, .0032)): b.hard.tube([(sg * x, .23, z), (sg * (x + .02), .23 + l * .5, z + .004), (sg * (x + .055), .23 + l, z - .012)], [(0, r * 1.6), (.35, r), (1, .0006)], ink, nu=6, nv=18, share=.01)
        b.hard.tube([(sg * .022, .225, -.012), (sg * .035, .29, -.014), (sg * .03, .345, -.012)], [(0, .008), (.5, .012), (1, .003)], ink, nu=10, nv=14, flat=.25, share=.015)
        for i in range(5):  # walking legs, the first two with tiny claws
            y = .17 - .043 * i; h = np.array([sg * .026, y, -.03]); j = b.joint(f'leg{sg}{i}', h, (.35, sg, 0), amp=.2, phase=i * 1.25 + (0 if sg > 0 else PI), rest=.1 * sg)
            lean = .05 - .03 * i; b.hard.tube([h + [0, 0, .008], h + [sg * .03, lean * .8, -.035], h + [sg * .05, lean * 1.3, -.075], h + [sg * .048, lean * 1.8, -.12]], [(0, .0055), (.4, .0036), (.8, .0024), (1, .0007)], ink, nu=7, nv=18, share=.014); moves(b.hard, 1, b.joints, j)
        for i in range(5):  # swimming legs under the belly
            y = -.05 - .062 * i; h = np.array([sg * .017, y, -.028 + .002 * i]); j = b.joint(f'paddle{sg}{i}', h, (1, 0, 0), amp=.5, phase=-i * .8, bias=-.2, rest=-.5)
            b.hard.tube([h + [0, 0, .012], h + [sg * .004, -.012, -.02], h + [sg * .005, -.026, -.048]], [(0, .007), (.6, .0095), (1, .002)], ink, nu=8, nv=10, flat=.35, share=.01); moves(b.hard, 1, b.joints, j)
    seams = lambda p: np.max([np.exp(-((p[..., 1] - y - .06 * (p[..., 2] - .02)) / .0035)**2) for y in (-.03, -.095, -.16, -.225, -.285, -.34)], 0)
    def paint(p, n):
        c = mix(np.broadcast_to(base, p.shape), brown, sstep(.42, .68, fbm(p * np.array([1, .35, 1]), 16, 3)) * .8) * (.88 + .24 * fbm(p, 70, 4))[..., None]; c = c * (1 - .3 * seams(p))[..., None]; t = p * np.array([1, .8, 1])
        c = mix(c, hexc('#f5efdc'), (1 - sstep(.12, .24, cells(t, 26, 5))) * .7); c = mix(c, hexc('#3d2c12'), (1 - sstep(.14, .2, cells(t, 44, 12))) * .6); c = mix(c, hexc('#4a92dc'), (1 - sstep(.15, .2, cells(t, 38, 33))) * .95); return mix(c, hexc('#fbf8ee'), sstep(.6, .66, fbm(p * np.array([1.6, .9, 1]), 13, 23)) * sstep(.0, .035, p[..., 2]) * .9)
    return b.build('sargassum-shrimp', paint, voxel=.003, soft=2, relief=lambda p, n: .5 - seams(p) * .6 + fbm(p, 80, 3) * .3, rough=.35, bump=.8)


@life('blue-dragon')
def _():
    # Glaucus atlanticus floats on its back, so the foot is on top: blue, with a silver middle between two dark bands. Its real back, below, is silver-grey.
    b = Body(); navy, blue, silver, sky = hexc('#0d1a47'), hexc('#2757a6'), hexc('#c3d0dd'), hexc('#6499cf'); g = np.random.default_rng(7)
    b.loft([(0, .455, 0), (0, .41, .001), (0, .3, .004), (0, .15, .004), (0, -.02, .002), (0, -.2, 0), (.012, -.36, 0), (.035, -.5, 0)], [(0, .026), (.05, .036), (.15, .038), (.32, .05), (.5, .046), (.7, .026), (.86, .011), (1, .002)], [(0, .022), (.05, .031), (.15, .034), (.32, .04), (.5, .036), (.7, .021), (.86, .009), (1, .002)], tag='body', nv=90, nu=36)
    for sg in (1, -1):
        for x, y in ((.028, .455), (.021, .42)): b.loft([(sg * x * .6, y - .01, -.012), (sg * (x + .01), y + .012, -.018)], [(0, .008), (1, .003)], .006, tag='body', nv=10, nu=10)
        for i, (y, arm, n, long, lean, wide) in enumerate(((.225, .105, 17, .2, .05, 1.95), (-.01, .07, 13, .165, -.3, 1.85), (-.165, .03, 9, .1, -.55, 1.5))):
            root = np.array([sg * .035, y, 0]); d = np.array([sg * math.cos(lean), math.sin(lean), 0]); hub = root + d * arm; j = b.joint(f'arm{sg}{i}', root, (0, 1, 0), amp=.1, phase=i * .9 + (.4 if sg > 0 else 0)); k = b.joint(f'fan{sg}{i}', hub, (0, 0, 1), j, amp=.12, phase=i * .9 + 1.2)
            r = (.026, .02, .014)[i]; b.loft([root - d * .03, root + d * arm * .5, hub, hub + d * r], [(0, r * 1.25), (.5, r * .8), (.85, r * 1.05), (1, r * .7)], [(0, r * 1.05), (.5, r * .75), (.85, r * .8), (1, r * .5)], move=[(.1, .5, j)], tag='arm', nv=26, nu=18)
            for q in range(n):  # the fingers, side by side in one row
                a = (q / (n - 1) - .5) * 2; t = lean + a * wide * .78; e = np.array([sg * math.cos(t), math.sin(t), 0]); l = long * (1 - .5 * abs(a)**1.7) * g.uniform(.88, 1.1); w = r * .27 * (1 - .3 * abs(a)); s0 = hub + e * r * .55; curl = np.array([sg * -.05 * a * a, -.16 * (1 - abs(a)) + .1 * a, g.uniform(-.09, .09)]) * l
                def finger(p, u, v, s0=s0, l=l):
                    f = np.clip(np.linalg.norm(p - s0, axis=-1) / l, 0, 1); up = sstep(-.004, .003, p[..., 2] - s0[2]); c = mix(np.broadcast_to(sky, p.shape), silver, (1 - sstep(.0, .35, f)) * .8); c = mix(c, hexc('#2e5cae'), sstep(.3, .62, f)); c = mix(c, navy, sstep(.62, .85, f)); stripe = np.exp(-(np.abs(((u + .25) % .5) - .25) / .07)**2) * (1 - sstep(.55, .8, f)); return mix(c, silver, stripe * .55 * (.4 + .6 * up))
                b.hard.tube([s0, s0 + e * l * .5 + curl * .3, s0 + e * l + curl], [(0, w * .75), (.3, w), (.7, w * .7), (1, w * .08)], finger, nu=9, nv=14, share=.02); moves(b.hard, 1, b.joints, k)
    def paint(p, n):
        body, along = b.near(p, 'body'); x = np.abs(p[..., 0] - .09 * np.clip(-p[..., 1] - .22, 0, 1)**1.4); w = curve([(-.5, .002), (-.36, .011), (-.2, .026), (-.02, .046), (.15, .05), (.3, .038), (.41, .036), (.455, .026)], p[..., 1]); k = x / np.maximum(w, .002); up = sstep(-.15, .25, n[..., 2])
        c = mix(np.broadcast_to(silver, p.shape), blue, sstep(.36, .5, fbm(p, 14, 2)) * .25); c = mix(c, navy, band(k, .47, .13, .1)); c = mix(c, hexc('#4a7fc8'), sstep(.66, .84, k)); arm, a = b.near(p, 'arm'); c = mix(c, mix(np.broadcast_to(sky, p.shape), silver, sstep(.35, .8, a)), sstep(1., 1.25, k)); c = mix(c, navy, 1 - sstep(.05, .1, .47 - p[..., 1] + .05 * (x > .012)))
        below = mix(np.broadcast_to(hexc('#a9b7c4'), p.shape), hexc('#dfe7ee'), sstep(.4, .65, fbm(p, 20, 3))); return mix(below, c, up) * (.92 + .16 * fbm(p, 80, 3))[..., None]
    return b.build('blue-dragon', paint, voxel=.0032, relief=lambda p, n: fbm(p, 90, 3) * .5, rough=.22, bump=.5)


@life('violet-sea-snail')
def _():
    # Janthina janthina hangs upside down from a raft of bubbles that it makes itself. The dark violet base of its thin shell faces up, and the pale spire down.
    m = Model(); g = np.random.default_rng(11); n, k = 260, 34; turns = 3.6; th = np.linspace(0, 2 * PI * turns, n); q = np.exp((th - th[-1]) * math.log(2.35) / (2 * PI)); a = np.linspace(0, 2 * PI, k)
    r = .155 * q * (1 + .12 * sstep(th[-1] - 1.2, th[-1], th)); R = .135 * q; z = -.235 * (1 - q); turn = th - th[-1] + .5
    out = R[None] + np.cos(a)[:, None] * r[None]; up = z[None] + np.sin(a)[:, None] * r[None] * 1.12; mid = np.array([0, -.03, -.185]); P = np.stack([np.cos(turn)[None] * out, np.sin(turn)[None] * out, up], -1) @ np.array([[1, 0, 0], [0, .94, .34], [0, -.34, .94]]).T + mid
    def shell(p, u, v):
        low = np.sin(u * 2 * PI); c = mix(np.broadcast_to(hexc('#c4bcd0'), p.shape), hexc('#463468'), sstep(-.28, .3, low + (fbm(p, 9) - .5) * .4)); c = mix(c, hexc('#9a80c0'), np.exp(-((low + .28) / .16)**2) * .45); c = mix(c, hexc('#a9a0cf'), sstep(.55, 1, low) * (.25 + .5 * noise(np.stack([v * 420, v * 0, u * 2], -1), 1.)) * .6); return c * (.9 + .14 * noise(np.stack([v * 300, v * 0, u * 3], -1), 1.) - .12 * sstep(.985, 1, v))[..., None]
    m.add(P, shell, 1., lambda p, u, v: np.abs(np.sin(v * 330 + np.sin(u * 6) * .8)) * .3 + fbm(p, 50) * .2, True)
    I = P[:, -1]; c0 = I.mean(0); m.add(np.stack([c0 + (I - c0) * f + (P[:, -26].mean(0) - c0) * h for f, h in ((1, 0), (.94, .1), (.8, .45), (.4, .9), (.01, 1.))], 1), plain('#4a2a72', '#2c1848', 30), .05)
    flesh = plain('#463759', '#2a1f3b', 26); lip = c0  # the foot leaves the opening, bends up and spreads under the raft
    m.tube([lip + [-.03, -.09, -.03], lip + [0, .0, .01], lip + [-.02, .055, .075], (-.01, .09, .015), (0, .1, .045)], [(0, .06), (.25, .088), (.55, .072), (.85, .08), (1, .06)], flesh, nu=30, nv=44, share=.1)
    m.ball((0, .06, .03), (.085, .24, .026), flesh, nu=30, nv=22, share=.05)
    head = lip + [.055, .035, -.03]; m.tube([head + [-.05, -.06, 0], head + [0, .02, .005], head + [.025, .085, .0], head + [.03, .125, -.012], head + [.03, .137, -.014]], [(0, .05), (.4, .042), (.75, .034), (.93, .036), (1, .006)], flesh, nu=24, nv=34, share=.05)
    for sg in (1, -1): h = head + [.012 + sg * .03, .05, .012]; m.tube([h, h + [sg * .025, .03, .008], h + [sg * .035, .07, .002]], [(0, .011), (.6, .007), (1, .002)], flesh, nu=10, nv=16, share=.012)
    def bubble(p, u, v): c = mix(np.broadcast_to(hexc('#a3b8c6'), p.shape), hexc('#6f889c'), np.exp(-((u - .5) / .16)**2)); c = mix(c, hexc('#a99fc6'), sstep(.55, .95, u) * .6); return mix(c, hexc('#ffffff'), np.exp(-(((u - .2) / .07)**2 + (np.sin((v - .3) * PI) / .22)**2)))  # clear, with a darker edge and one bright spot
    done = []
    for _ in range(2600):  # bubbles that touch and never lie on top of each other
        y = g.uniform(-.42, .42); half = .2 * math.sqrt(max(0, 1 - (y / .5)**2)); x = g.uniform(-half, half); e = g.uniform(.042, .066); c = np.array([x, y, .06 + .035 * (1 - (x / .2)**2) * (1 - (y / .5)**2) + g.uniform(-.012, .018)])
        if all(np.linalg.norm(c - d) > (e + f) * .58 for d, f in done): done.append((c, e))
    for c, e in done: m.ball(c, (e, e, e * .86), bubble, nu=14, nv=9, share=.01)
    return m.build('violet-sea-snail', 'skin', 60, .5, rough=.2)


@life('by-the-wind-sailor')
def _():
    # Velella velella: an oval float of clear rings with a deep blue skirt, a thin clear sail set slantwise across it, and a fringe of short blue tentacles.
    m = Model(); g = np.random.default_rng(3); n, k = 73, 26; a = np.linspace(0, 2 * PI, n); t = np.linspace(0, 1, k); edge = 1 + .018 * np.sin(a * 5 + 1) + .012 * np.sin(a * 9)
    P = np.concatenate([np.stack([np.stack([np.sin(a) * .3 * f * edge, np.cos(a) * .5 * f * edge, .035 * (1 - f**2) - .028 * f**4 + .0 * a], -1) for f in t], 1), np.stack([np.stack([np.sin(a) * .3 * f * edge, np.cos(a) * .5 * f * edge, -.045 * (1 - f**2) - .028 * f**4 - .004 * (1 - f) + 0 * a], -1) for f in t[::-1]], 1)], 1)
    navy, sea, clear = hexc('#1a2a7a'), hexc('#3767ae'), hexc('#a7c0ca')
    def disc(p, u, v):
        f = np.hypot(p[..., 0] / .3, p[..., 1] / .5); ring = np.abs(((f * 15) % 1) - .5) * 2; spoke = np.abs(np.sin(np.arctan2(p[..., 0] / .3, p[..., 1] / .5) * 24)); c = mix(np.broadcast_to(clear, p.shape), hexc('#5f8cb2'), sstep(.6, 1, ring) * .75); c = mix(c, hexc('#8fb4d2'), sstep(.93, 1, spoke) * .4)
        c = mix(c, sea, sstep(.62, .76, f + (fbm(p, 9) - .5) * .1)); c = mix(c, navy, sstep(.76, .95, f)); under = mix(np.broadcast_to(hexc('#3558a8'), p.shape), hexc('#8b7fb8'), (1 - sstep(.12, .3, f)) * .8); return mix(c, under, sstep(.495, .505, v)) * (.9 + .2 * fbm(p, 60))[..., None]
    m.add(P, disc, 1., lambda p, u, v: np.abs(((np.hypot(p[..., 0] / .3, p[..., 1] / .5) * 15) % 1) - .5) * .9 * (v < .5), False)
    s = np.linspace(-1, 1, 44); h = np.linspace(0, 1, 18); tall = .37 * np.maximum(1 - np.abs(s)**2.1, 0)**.72 * (1 + .1 * s); lie = math.radians(33); rows = []
    for sg, hs in ((1, h), (-1, h[::-1])):
        for f in hs:
            x = s * .34 * (1 - .12 * f); bow = .05 * np.sin(s * PI) + sg * (.006 * (1 - f) + .0011); base = .03 - .03 * s * s; rows.append(np.stack([x * math.sin(lie) + bow * math.cos(lie), x * math.cos(lie) - bow * math.sin(lie), base + tall * f - .012], -1))
    def sail(p, u, v):
        f = 1 - np.abs(u * 2 - 1); r = np.hypot((v - .5) * 1.7, f * .85); line = np.abs(((r * 15) % 1) - .5) * 2; c = mix(np.broadcast_to(hexc('#a9c3cd'), p.shape), hexc('#6f95b0'), sstep(.6, 1, line) * .7); vein = np.abs(np.sin(np.arctan2(f + .05, v - .5) * 13)); c = mix(c, hexc('#86a9c0'), sstep(.94, 1, vein) * .5); return mix(c, hexc('#4b77bd'), np.clip(sstep(.9, 1, f) * .65 + (1 - sstep(.0, .07, f)) * .5, 0, 1))
    m.add(np.stack(rows, 0), sail, .3, lambda p, u, v: np.abs(((np.hypot((v - .5) * 1.7, (1 - np.abs(u * 2 - 1)) * .85) * 15) % 1) - .5) * .28, False)
    blue = lambda p, u, v: mix(np.broadcast_to(hexc('#24408f'), p.shape), hexc('#6a78bd'), sstep(-.16, -.3, p[..., 2]) * .4 + .3 * sstep(.4, .7, fbm(p, 30)))
    for row, many, long in ((.88, 62, .125), (.7, 44, .1)):
        for i in range(many):
            w = (i + g.uniform(-.3, .3)) / many * 2 * PI; q = np.array([math.sin(w) * .3 * row, math.cos(w) * .5 * row, -.02]); d = np.array([math.sin(w), math.cos(w), 0]) * g.uniform(-.02, .05); l = long * g.uniform(.65, 1.2); m.tube([q, q + d * .6 + [0, 0, -l * .5], q + d * 1.3 + [g.uniform(-.02, .02), g.uniform(-.02, .02), -l]], [(0, .0075), (.7, .0055), (1, .0015)], blue, nu=5, nv=7, share=.004)
    m.ball((0, 0, -.055), (.07, .1, .045), plain('#6d62a8', '#3f4f9f', 30), nu=16, nv=10, share=.02)
    return m.build('by-the-wind-sailor', 'skin', 60, .5, rough=.22)

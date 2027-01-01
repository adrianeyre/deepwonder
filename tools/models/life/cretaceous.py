"""Models of issue #354. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from life.bodies import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w



diamonds = lambda s, aa, many=230, round_=36: np.abs(np.sin(s * many + aa * round_)) * np.abs(np.sin(s * many - aa * round_))


def mosasaur(name, W, top, bottom, coat, front, hind, lobes, eye, mouth, limb, fine=230, nostril=.018, rest=0.):
    """A mosasaur: a lizard's head, two pairs of flippers and a tail that bends down into the lower lobe of its fluke.
    front, hind: (s, angle, length, width, sweep). lobes: (path, widths) of the upper lobe and of the lower one, in the plane of the tail."""
    b = Body(); body = Shape(W, top, bottom); body.loft(b, power=2.1, nv=150)
    for sg in (1, -1):
        for part, (s, ang, long, wide, sweep), lag in (('front', front, 0), ('hind', hind, -1.6)):
            root = b.hard.surf(s, ang, .2) * [sg, 1, 1]
            paddle(b, f'{part}{sg}', root, (sg * .86, -.32, -.44), long, wide, .0095, flat=(sg * .42, 0, .9), sweep=sweep, shape=[(0, .5), (.18, .72), (.45, 1), (.7, .86), (.88, .52), (1, .14)], beat=((0, 1, 0), sg * .2, lag, sg * .06, sg * .12), bend=((0, 1, 0), sg * .16, lag - .8, 0, 0))
    for path, wide in lobes: b.loft([(0, y, z) for y, z in path], [(0, .0085), (.5, .0052), (1, .002)], wide, tag='fluke', nv=44, nu=26)
    lips = lambda s, k: np.exp(-((k - curve(mouth, np.clip(s, mouth[0][0], mouth[-1][0]))) / .05)**2) * sstep(mouth[0][0] - .003, mouth[0][0] + .003, s) * (1 - sstep(mouth[-1][0] - .008, mouth[-1][0], s))
    def paint(p, n):
        s, k, aa = body.where(p); c = coat(p, n, s, k, aa); f = np.minimum(np.minimum(b.near(p, 'flipper')[0], b.near(p, 'fluke')[0] + .1), 2 - sstep(.8, .87, s))
        c = mix(c, hexc(limb) * (.82 + .32 * fbm(p, 45))[..., None], (1 - sstep(1.05, 1.6, f)) * .85)
        hole = np.exp(-(((s - nostril) / .0032)**2 + ((aa - .95) / .22)**2)); ear = np.exp(-(((s - mouth[-1][0] - .012) / .005)**2 + ((aa - 1.25) / .16)**2)) * .5
        return mix(c, c * .2, np.clip(lips(s, k) * .9 + hole + ear, 0, 1) * (f > 1.4)) * (.9 + .16 * diamonds(s, aa, fine))[..., None]
    def bump(p, n): s, k, aa = body.where(p); return diamonds(s, aa, fine) * .4 - lips(s, k) * .7 + fbm(p, 12, 4, 2) * .2 + .4
    s, a, r, iris = eye; q = b.hard.surf(s, a, .1)
    for sg in (1, -1):
        eyeball(b.hard, q * [sg, 1, 1], r, (sg, .2, .12), iris, pupil=.42, white='#14110e')
        b.ball(q * [sg, 1, 1] + [-sg * r * .35, -r * .1, r * .85], (r * .7, r * 1.7, r * .5))  # the brow
    return b.build(name, paint, voxel=.003, relief=bump, bump=.9, rough=.42)


@life('platecarpus')
def _():
    # Platecarpus tympaniticus, after LACM 128319: a short head, a deep chest, rounded flippers and a tail fluke like a shark's, upside down.
    W = [(0, .005), (.015, .014), (.045, .021), (.085, .031), (.12, .035), (.16, .037), (.24, .052), (.36, .06), (.5, .05), (.64, .033), (.78, .017), (.88, .009), (1, .004)]
    top = [(0, .0), (.015, .014), (.045, .021), (.085, .031), (.12, .036), (.17, .041), (.26, .053), (.38, .057), (.52, .047), (.66, .034), (.78, .024), (.86, .014), (.93, -.035), (1, -.105)]
    bottom = [(0, -.008), (.015, -.018), (.045, -.026), (.085, -.034), (.12, -.038), (.17, -.044), (.26, -.066), (.38, -.074), (.52, -.058), (.66, -.037), (.78, -.025), (.86, -.03), (.93, -.075), (1, -.125)]
    dark, pale = hexc('#39444c'), hexc('#d9d6c8')
    def coat(p, n, s, k, aa):
        v = fbm(p, 9, 2); on = sstep(-.42, .1, k + (v - .5) * .5 - .15 * (1 - sstep(.1, .2, s)))
        c = mix(np.broadcast_to(pale, p.shape), mix(np.broadcast_to(dark, p.shape), hexc('#5d6a6d'), sstep(.45, .7, fbm(p * np.array([1, .5, 1]), 26, 3)) * .6), on)
        return mix(c, dark * .8, sstep(.55, .95, k) * .6)
    upper = ([(-.33, .0), (-.4, .03), (-.448, .08), (-.468, .122)], [(0, .012), (.3, .034), (.65, .024), (1, .004)])
    lower = ([(-.32, -.005), (-.4, -.035), (-.465, -.095), (-.51, -.165)], [(0, .014), (.35, .037), (.7, .026), (1, .004)])
    return mosasaur('platecarpus', W, top, bottom, coat, (.2, 2.2, .125, .072, .3), (.52, 2.2, .09, .054, .35), (upper, lower), (.078, 1.12, .0062, '#b98a3a'), [(.004, -.1), (.05, -.12), (.095, -.32), (.118, -.45)], '#343e45')


@life('clidastes')
def _():
    # Clidastes propython: small and slender, with a long, narrow, pointed head, slim flippers and a deep, thin tail fin.
    W = [(0, .004), (.015, .01), (.05, .016), (.09, .024), (.125, .028), (.165, .026), (.25, .038), (.38, .044), (.5, .038), (.64, .025), (.78, .013), (.9, .007), (1, .003)]
    top = [(0, .0), (.015, .009), (.05, .015), (.09, .024), (.125, .028), (.17, .028), (.26, .038), (.38, .042), (.52, .036), (.66, .028), (.78, .024), (.87, .013), (.94, -.022), (1, -.065)]
    bottom = [(0, -.007), (.015, -.013), (.05, -.019), (.09, -.027), (.125, -.031), (.17, -.032), (.26, -.046), (.38, -.053), (.52, -.043), (.66, -.03), (.78, -.026), (.87, -.034), (.94, -.06), (1, -.085)]
    olive, pale, bar = hexc('#77764f'), hexc('#e0dcc4'), hexc('#34382b')
    def coat(p, n, s, k, aa):
        v = fbm(p, 9, 2); on = sstep(-.4, .05, k + (v - .5) * .45)
        c = mix(np.broadcast_to(pale, p.shape), olive * (.85 + .4 * fbm(p, 30, 3))[..., None], on)
        wave = np.sin(s * 80 + (v - .5) * 11 + aa * .9); c = mix(c, bar, sstep(.1, .6, wave) * sstep(-.25, .35, k) * sstep(.13, .2, s) * sstep(.3, .55, fbm(p, 22, 8)) * .72)
        return mix(c, bar, np.maximum(sstep(.6, .95, k) * .5, np.exp(-((k - .05) / .16)**2) * (1 - sstep(.13, .19, s)) * sstep(.06, .08, s) * .7))
    W, top, bottom = [[(s, v * (1 + .16 * float(sstep(.12, .3, np.array(s)) * (1 - sstep(.75, .88, np.array(s)))))) for s, v in T] for T in (W, top, bottom)]
    upper = ([(-.34, .0), (-.405, .018), (-.452, .05), (-.478, .076)], [(0, .012), (.35, .026), (.7, .017), (1, .003)])
    lower = ([(-.31, -.005), (-.39, -.024), (-.46, -.062), (-.505, -.1)], [(0, .016), (.4, .03), (.7, .02), (1, .003)])
    return mosasaur('clidastes', W, top, bottom, coat, (.215, 2.2, .1, .042, .4), (.52, 2.2, .075, .034, .45), (upper, lower), (.086, 1.1, .0056, '#c39a3c'), [(.004, -.1), (.06, -.12), (.105, -.3), (.128, -.45)], '#4c4d37', fine=250)


@life('dolichorhynchops')
def _():
    # Dolichorhynchops osborni: a long thin snout, a short neck, a compact body and four long flippers like wings.
    W = [(0, .004), (.02, .0085), (.06, .011), (.095, .0165), (.13, .029), (.165, .034), (.2, .03), (.27, .034), (.35, .058), (.45, .088), (.56, .094), (.68, .076), (.78, .044), (.88, .022), (.96, .01), (1, .003)]
    top = [(0, .0), (.02, .0075), (.06, .012), (.095, .019), (.13, .032), (.165, .036), (.2, .033), (.27, .036), (.35, .054), (.45, .074), (.56, .078), (.68, .063), (.78, .042), (.88, .024), (.96, .012), (1, .003)]
    bottom = [(0, -.006), (.02, -.012), (.06, -.015), (.095, -.02), (.13, -.029), (.165, -.034), (.2, -.034), (.27, -.04), (.35, -.056), (.45, -.076), (.56, -.08), (.68, -.066), (.78, -.042), (.88, -.02), (.96, -.009), (1, -.003)]
    b = Body(); body = Shape(W, top, bottom); body.loft(b, nv=150)
    shape = [(0, .55), (.15, .85), (.35, 1), (.6, .74), (.82, .46), (1, .1)]
    for sg in (1, -1):
        for part, s, z, long, wide, lag in (('front', .4, -.035, .27, .078, 0), ('hind', .665, -.03, .265, .074, -1.9)):
            x = float(body.at(body.W, s)) * .8
            paddle(b, f'{part}{sg}', (sg * x, .5 - s, z), (sg * .95, -.14, -.12), long, wide, .0185, flat=(0, .1, 1), sweep=.34, shape=shape, beat=((0, 1, 0), sg * .5, lag, -sg * .04, sg * .22), bend=((0, 1, 0), sg * .3, lag - .9, 0, sg * .06), nv=52)
    head = b.joint('head', (0, .5 - .23, 0), (1, 0, 0), amp=.04, phase=.9)
    b.pieces[0]['move'] = [(-2, -1, head), (.2, .29, None)]
    mouth = [(.003, -.15), (.07, -.15), (.12, -.4), (.142, -.55)]
    lips = lambda s, k: np.exp(-((k - curve(mouth, np.clip(s, .003, .142))) / .06)**2) * (1 - sstep(.136, .144, s))
    back, pale = hexc('#5a4d40'), hexc('#ded5c0')
    def paint(p, n):
        s, k, aa = body.where(p); v = fbm(p, 8, 1); up = np.clip(n[..., 2] * .5 + k * .6, -1, 1) + (v - .5) * .35
        c = mix(np.broadcast_to(pale, p.shape), back * (.85 + .32 * fbm(p * np.array([1, .4, 1]), 28, 3))[..., None], sstep(-.25, .22, up)); f, _ = b.near(p, 'flipper')
        c = mix(c, mix(back * .72, back * 1.12, sstep(.4, .65, fbm(p, 20, 5))), (1 - sstep(1.02, 1.5, f)) * (.35 + .65 * sstep(-.3, .3, n[..., 2])))
        hole = np.exp(-(((s - .104) / .004)**2 + ((aa - .8) / .2)**2))
        return mix(c, c * .22, np.clip(lips(s, k) * .85 + hole * .8, 0, 1) * (f > 1.5))
    def bump(p, n): s, k, aa = body.where(p); return .5 - lips(s, k) * .6 + fbm(p, 55, 3) * .12 + fbm(p, 10, 5, 2) * .15
    q = b.hard.surf(.125, 1.08, .08)
    for sg in (1, -1):
        eyeball(b.hard, q * [sg, 1, 1], .0078, (sg, .25, .2), '#7b5a30', pupil=.5, white='#120f0d')
        for i in range(17):  # thin teeth that show along the closed jaws
            s = .008 + i * .0062; w = float(body.at(body.W, s)); z = float(body.at(body.C, s) - .15 * body.at(body.H, s)); down = 1 if i % 2 else -1
            b.hard.tube([(sg * w * .93, .5 - s, z), (sg * w * 1.06, .5 - s, z - down * .003), (sg * w * 1.02, .5 - s, z - down * .0062)], [(0, .0011), (1, .0002)], plain('#eee6d0', '#cdbf9c'), nu=5, nv=5, share=.003)
    return b.build('dolichorhynchops', paint, voxel=.0031, relief=bump, bump=.8, rough=.52)


def fang(m, at, to, r, share=.004):
    a, e = np.array(at, float), np.array(to, float); m.tube([a, (a + e) / 2 + [0, .0015, 0], e], [(0, r), (.6, r * .62), (1, r * .08)], plain('#f1ead6', '#d5c7a2'), nu=7, nv=8, share=share)


def upright(b, W, top, bottom, nv=150, nu=52, power=2.1):
    """A body whose slices all stand upright, so that a mouth that opens suddenly leaves no fold in its back."""
    t = np.linspace(0, 1, nv); up, low = curve(top, t), curve(bottom, t); w = np.maximum(curve(W, t), 1e-4); h = np.maximum((up - low) / 2, 1e-4); c = (up + low) / 2
    C = np.stack([0 * t, .5 - t, c], -1); one = lambda *v: np.broadcast_to(np.array(v, float), (nv, 3)); b.loft([(0, .5, 0), (0, 0, 0), (0, -.5, 0)], .01, nv=nv, nu=nu); q = b.pieces[-1]
    a = np.linspace(0, 2 * PI, nu, endpoint=False); e = 2 / power; x = np.sign(np.sin(a)) * np.abs(np.sin(a))**e; z = np.sign(np.cos(a)) * np.abs(np.cos(a))**e
    P = C[None] + np.stack([x[:, None] * w, np.zeros((nu, nv)), z[:, None] * h], -1); q.update(v=np.concatenate([P.reshape(-1, 3), [C[0] + [0, .002, 0], C[-1] - [0, .002, 0]]]), C=C, w=w, h=h, X=one(1, 0, 0), Z=one(0, 0, 1), tag='body')


def fangfish(name, W, top, upper, closed, jaw, back, belly, tail, fins, teeth, eye, gill, mark, fin, scales=0, line=.1, soft=.4, shine=.3, lateral=.35, rough=.34):
    """A bony fish with its jaws a little open. upper: the lower edge of its skull, and of its belly behind the jaws. closed: its outline with the
    mouth shut, for painting. jaw: (path, half widths, half heights) of the lower jaw. teeth: (s, from the upper jaw?, length, radius)."""
    b = Body(); upright(b, W, top, upper); body = Shape(W, top, closed); b.hard._w, b.hard._h, b.hard._c = W, body.H, body.C
    path, jw, jh = jaw; path = [(0, .5 - s, z) for s, z in path]; b.loft(path, jw, jh, tag='jaw', nv=60, nu=36, power=2.2); m = b.hard; hinge = .5 - path[0][1]
    m.tail(.965, *tail[:2], fin, thick=tail[2])
    for s0, s1, ang, h, sweep, *out in fins: m.fin(s0, s1, ang, h, sweep, fin, thick=.006, mirror=0 < ang < 3, out=out[0] if out else None, share=.08)
    ks = np.linspace(0, 1, len(path)); ys = np.array([q[1] for q in path]); zs = np.array([q[2] for q in path])
    for sg in (1, -1):
        for s, upper_, l, r in teeth:
            y = .5 - s
            if upper_: x = float(body.at(W, s)) * .84; z = float(body.at(upper, s)) + .003; d = -1
            else: k = float(np.interp(y, ys, ks)); x = float(curve(jw, np.array([k]))[0]) * .74; z = float(np.interp(k, ks, zs) + curve(jh, np.array([k]))[0]) - .004; d = 1
            fang(m, (sg * x, y, z), (sg * x * 1.04, y - .002, z + d * l), r)
        s, a, r, iris = eye; eyeball(m, m.surf(s, a, .1) * [sg, 1, 1], r, (sg, .1, .08), iris, pupil=.5, white='#17140f')
    def paint(p, n):
        s, k, aa = body.where(p); v = fbm(p, 7, 1); up = k + (v - .5) * .3
        c = mix(np.broadcast_to(hexc(belly), p.shape), hexc(back), sstep(line - soft, line + soft, up)) * (.9 + .22 * fbm(p * np.array([1, .5, 1]), 34, 2))[..., None]
        c = mix(c, np.ones(3) * .9, shine * band(k, line - .2, .1, .4)); c = mark(c, p, s, aa, v); c = mix(c, hexc(back), sstep(.93, .97, s))
        c = c * (1 - lateral * .5 * np.exp(-((aa - 1.42 - .16 * np.sin(np.clip(s, 0, 1) * PI)) / .018)**2) * sstep(gill, gill + .02, s) * (1 - sstep(.92, .96, s)))[..., None]
        c = c * (1 - .55 * np.clip(arc(s, aa, gill, .6, 2.8, .0035, .02) + arc(s, aa, gill * .74, .95, 2.6, .0026, .012) * .55, 0, 1))[..., None]
        inside = (1 - sstep(hinge * .8, hinge, s)) * np.maximum(sstep(.55, .85, -n[..., 2]) * (b.near(p, 'jaw')[0] > 1.25) * (p[..., 2] > np.interp(p[..., 1], ys, zs) + .002), sstep(.55, .85, n[..., 2]) * (b.near(p, 'jaw')[0] < 1.25))
        return mix(c, hexc('#4a2523'), inside)
    def bump(p, n):
        s, k, aa = body.where(p); on = sstep(gill, gill + .01, s); a = s * scales * 2.2; h = aa * scales / 2 / PI * 1.0 + .5 * (np.floor(a) % 2)
        tile = np.sqrt(np.clip(1 - ((a % 1)**2 * .8 + ((h % 1 - .5) * 1.7)**2), 0, 1)) * .45 if scales else 0
        return tile * on + fbm(p, 60, 3) * .2 - arc(s, aa, gill, .6, 2.8, .0035, .02) * .45 + .3
    return b.build(name, paint, voxel=.0028, soft=2, relief=bump, bump=.75, rough=rough)


@life('xiphactinus')
def _():
    # Xiphactinus audax: a very long, flat-sided fish with a bulldog's upturned jaw, fangs, sword-like front fins and a deep forked tail.
    W = [(0, .008), (.012, .017), (.04, .027), (.09, .036), (.16, .04), (.3, .043), (.5, .04), (.7, .03), (.85, .016), (.95, .0085), (1, .006)]
    top = [(0, .021), (.012, .031), (.04, .046), (.09, .062), (.15, .072), (.28, .079), (.45, .078), (.62, .068), (.76, .05), (.88, .029), (.95, .02), (1, .016)]
    rest = [(.16, -.082), (.28, -.088), (.45, -.086), (.62, -.071), (.76, -.05), (.88, -.027), (.95, -.019), (1, -.016)]
    upper = [(0, .01), (.03, .002), (.055, -.012), (.075, -.036), (.1, -.068)] + rest; closed = [(0, -.02), (.012, -.034), (.04, -.054), (.09, -.072)] + rest
    def mark(c, p, s, aa, n):
        head = 1 - sstep(.152, .16, s + .012 * np.cos(aa * 2)); c = mix(c, hexc('#9aa6a6') * (.75 + .5 * fbm(p, 34, 6))[..., None], head * .45)
        return mix(c, hexc('#1c2c36'), sstep(.45, .7, fbm(p * np.array([1, .8, 1]), 24, 9)) * sstep(.4, .75, np.cos(aa)) * (1 - head) * .45)
    jaw = ([(.105, -.042), (.07, -.036), (.035, -.0255), (.004, -.0125)], [(0, .03), (.4, .026), (.75, .019), (1, .011)], [(0, .034), (.35, .027), (.7, .018), (1, .012)])
    sword = [(0, .13), (.1, .165), (.3, .125), (.6, .06), (1, .02)]
    fins = [(.715, .785, 0, [(0, .05), (.12, .08), (.35, .046), (.7, .02), (1, .008)], [(0, .05), (1, .02)]), (.72, .81, PI, [(0, .045), (.1, .07), (.3, .042), (.7, .022), (1, .008)], [(0, .046), (1, .02)]),
            (.165, .195, 2.6, sword, [(0, .075), (1, .035)], 2.5), (.585, .612, 2.8, [(0, .04), (.3, .052), (1, .018)], [(0, .035), (1, .018)])]
    teeth = [(.006, 0, .02, .0026), (.02, 0, .015, .0023), (.034, 0, .009, .0018), (.047, 0, .008, .0016), (.012, 1, .017, .0025), (.026, 1, .012, .0021), (.038, 1, .009, .0017), (.05, 1, .007, .0015)]
    return fangfish('xiphactinus', W, top, upper, closed, jaw, '#2d4350', '#d3dad8', (.158, [(0, .15), (.1, .128), (.25, .088), (.4, .052), (.5, .042), (.6, .052), (.75, .088), (.9, .128), (1, .15)], .01), fins, teeth, (.054, .98, .0088, '#9c8a4e'), .158, mark, tint('#33454f', '#1f2b33', .55, .3, rays=16), scales=70)


@life('cretoxyrhina')
def _():
    # Cretoxyrhina mantelli, the ginsu shark: a stout spindle with a blunt conical head, large eyes and a tail like a crescent moon.
    W = [(0, .0005), (.004, .013), (.02, .032), (.06, .053), (.12, .068), (.2, .081), (.32, .089), (.46, .083), (.62, .06), (.76, .034), (.87, .018), (.95, .016), (.985, .009), (1, .0005)]
    top = [(0, .0005), (.004, .013), (.02, .03), (.06, .048), (.12, .064), (.2, .08), (.32, .093), (.42, .092), (.56, .077), (.72, .044), (.86, .021), (.94, .015), (.985, .009), (1, .0005)]
    bottom = [(0, -.0005), (.004, -.013), (.02, -.03), (.06, -.047), (.12, -.062), (.2, -.078), (.32, -.09), (.46, -.086), (.62, -.062), (.76, -.036), (.87, -.018), (.95, -.013), (.985, -.009), (1, -.0005)]
    def mark(c, p, s, aa, n):  # a ragged edge between the dark back and the pale belly
        return mix(c, hexc('#eceeea'), (1 - sstep(.18, .3, cells(p * np.array([1, .5, 1]), 34, 5))) * band(np.cos(aa), -.1, .1, .08) * sstep(.25, .32, s) * .6)
    dark = tint('#46525d', '#2c343c', .7, .2)
    return shark('cretoxyrhina', '#4c5863', '#e9ebe7', top, bottom, W, (.36, .47, .115, .85), (.755, .785, .018, 1.2), (.77, .8, .02, 1.2), (.255, .345, .19, .12, 2.05), (.6, .65, .04), (.168, .155, .13),
                 fins=dict(pect=dark, tail=dark, first=dark), eye=(.075, 1.2, .0115, '#4a4238'), gills=(.185, .0165, 1.15, 2.2), mark=mark, line=-.1, soft=.06, mouth=(.058, 20, .05), keel=True, pupil=.8)


@life('squalicorax')
def _():
    # Squalicorax kaupi, the crow shark: built like a reef shark, with a broad snout, and coloured here in bronze with dusky fin tips.
    W = [(0, .0005), (.004, .016), (.02, .038), (.06, .057), (.12, .067), (.22, .075), (.36, .074), (.52, .06), (.7, .037), (.85, .018), (.95, .0125), (.985, .009), (1, .0005)]
    top = [(0, .0005), (.004, .0095), (.02, .023), (.06, .038), (.12, .052), (.22, .069), (.33, .077), (.46, .071), (.62, .053), (.8, .028), (.94, .016), (.985, .009), (1, .0005)]
    bottom = [(0, -.0005), (.004, -.0095), (.02, -.022), (.06, -.037), (.12, -.05), (.22, -.064), (.36, -.068), (.52, -.056), (.7, -.036), (.85, -.018), (.95, -.013), (.985, -.009), (1, -.0005)]
    dusk = tint('#655b49', '#2c2823', .7, .16)
    def mark(c, p, s, aa, n): return mix(c, hexc('#4a4237'), (1 - sstep(.16, .34, cells(p * np.array([1, .6, 1]), 20, 9))) * sstep(-.05, .4, np.cos(aa)) * .28)
    return shark('squalicorax', '#695d48', '#e6dfce', top, bottom, W, (.33, .43, .098, .85), (.72, .765, .028, 1.1), (.7, .75, .032, 1.1), (.235, .315, .165, .105), (.56, .615, .048), (.15, .225, .12),
                 fins=dict(first=dusk, second=dusk, anal=dusk, pect=dusk, pelvic=dusk, tail=dusk), eye=(.085, 1.22, .0088, '#a99a63'), gills=(.192, .0145, 1.3, 2.05), mark=mark, line=-.12, soft=.12, mouth=(.062, 16, .052))


@life('ptychodus')
def _():
    # Ptychodus: a large, stout shark with a big head, a tall fin far forward, a small second one and a crescent tail. It crushed shells.
    W = [(0, .0005), (.004, .02), (.02, .045), (.06, .067), (.12, .081), (.2, .09), (.32, .094), (.46, .084), (.62, .06), (.76, .035), (.87, .019), (.95, .016), (.985, .009), (1, .0005)]
    top = [(0, .0005), (.004, .016), (.02, .036), (.06, .056), (.12, .071), (.2, .085), (.3, .094), (.42, .09), (.56, .073), (.72, .043), (.86, .021), (.94, .015), (.985, .009), (1, .0005)]
    bottom = [(0, -.0005), (.004, -.017), (.02, -.038), (.06, -.056), (.12, -.07), (.2, -.083), (.32, -.092), (.46, -.086), (.62, -.062), (.76, -.036), (.87, -.018), (.95, -.013), (.985, -.009), (1, -.0005)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); return mix(c, hexc('#39413c'), (sstep(.48, .68, fbm(p, 9, 8)) * .55 + sstep(.5, .7, fbm(p, 40, 3)) * .25) * sstep(-.15, .3, k))
    f = tint('#5b5e52', '#3e4139', .7, .2)
    return shark('ptychodus', '#66695c', '#dfdccb', top, bottom, W, (.29, .41, .125, .85), (.68, .72, .032, 1.0), (.72, .76, .03, 1.0), (.235, .325, .17, .1), (.56, .61, .04), (.165, .16, .125),
                 fins=dict(first=f, second=f, anal=f, pect=f, pelvic=f, tail=f), eye=(.082, 1.2, .0075, '#8d8462'), gills=(.178, .0155, 1.2, 2.15), mark=mark, line=-.25, soft=.12, mouth=(.04, 10, .06), keel=True, pupil=.6)


@life('enchodus')
def _():
    # Enchodus petrosus: a long, sleek, silvery hunter with large eyes and fangs at the front of both jaws.
    W = [(0, .007), (.02, .015), (.06, .025), (.13, .036), (.22, .043), (.36, .044), (.52, .036), (.7, .023), (.86, .011), (.95, .0065), (1, .005)]
    top = [(0, .009), (.02, .02), (.06, .036), (.13, .056), (.22, .07), (.34, .076), (.48, .068), (.64, .047), (.8, .027), (.92, .017), (1, .013)]
    rest = [(.22, -.069), (.34, -.074), (.48, -.066), (.64, -.046), (.8, -.027), (.92, -.017), (1, -.013)]
    upper = [(0, -.003), (.03, -.006), (.07, -.013), (.105, -.024), (.13, -.042), (.16, -.058)] + rest; closed = [(0, -.02), (.02, -.03), (.06, -.042), (.13, -.057)] + rest
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#b9c3c2') * (.78 + .44 * fbm(p, 40, 6))[..., None], (1 - sstep(.212, .222, s + .015 * np.cos(aa * 2))) * sstep(.8, 1.2, aa) * .5)
        return mix(c, hexc('#22323a'), np.exp(-((aa - .75) / .16)**2) * sstep(.24, .34, s) * .4)
    jaw = ([(.155, -.042), (.1, -.039), (.05, -.034), (.003, -.0275)], [(0, .03), (.35, .025), (.7, .017), (1, .0085)], [(0, .021), (.35, .0145), (.75, .011), (1, .0085)])
    W, top, upper, closed = [[(q, v * k) for q, v in T] for T, k in ((W, 1.08), (top, 1.14), (upper, 1.14), (closed, 1.14))]; jaw = ([(q, z * 1.14) for q, z in jaw[0]], jaw[1], [(q, h * 1.1) for q, h in jaw[2]])
    fins = [(.39, .53, 0, [(0, .06), (.1, .088), (.35, .068), (.7, .038), (1, .012)], [(0, .03), (1, .035)]), (.68, .82, PI, [(0, .04), (.1, .055), (.35, .034), (1, .008)], [(0, .03), (1, .025)]), (.8, .825, 0, [(0, .012), (.4, .026), (1, .014)], [(0, .02), (1, .03)]),
            (.235, .27, 2.1, [(0, .08), (.25, .105), (.6, .07), (1, .03)], [(0, .06), (1, .03)], 2.0), (.47, .505, 2.7, [(0, .045), (.35, .06), (1, .02)], [(0, .04), (1, .02)])]
    teeth = [(.016, 1, .034, .0031), (.007, 0, .022, .0025), (.03, 0, .013, .0021), (.034, 1, .01, .0018), (.052, 1, .009, .0016), (.052, 0, .009, .0016), (.07, 0, .008, .0015), (.074, 1, .008, .0015), (.092, 1, .006, .0013)]
    return fangfish('enchodus', W, top, upper, closed, jaw, '#456069', '#dfe4e1', (.125, forked(.145, .36), .007), fins, teeth, (.098, 1.02, .0145, '#a3965f'), .218, mark, tint('#8d9a93', '#5b6a68', .7, .25, rays=16), line=.2, soft=.35, lateral=.6)


@life('protosphyraena')
def _():
    # Protosphyraena: like a swordfish, with a short sharp bill, very long saw-edged front fins and a tall, narrow tail.
    W = [(0, .0015), (.05, .004), (.1, .0085), (.135, .018), (.17, .029), (.24, .04), (.36, .045), (.5, .04), (.66, .027), (.8, .014), (.93, .0085), (.985, .005), (1, .0005)]
    top = [(0, .001), (.05, .005), (.1, .011), (.135, .026), (.17, .042), (.24, .06), (.36, .068), (.5, .06), (.66, .041), (.8, .022), (.93, .013), (.985, .009), (1, .0005)]
    bottom = [(0, -.002), (.05, -.006), (.1, -.012), (.135, -.031), (.17, -.045), (.24, -.063), (.36, -.071), (.5, -.062), (.66, -.042), (.8, -.022), (.93, -.013), (.985, -.009), (1, -.0005)]
    def mark(c, p, s, aa, n):
        c = mix(c, hexc('#5a5f5c') * (.85 + .3 * fbm(p * np.array([1, .1, 1]), 90))[..., None], 1 - sstep(.1, .135, s)); c = mix(c, c * .14, np.exp(-((aa - 2.0 - 4 * (s - .1)) / .08)**2) * sstep(.096, .102, s) * (1 - sstep(.172, .18, s)))
        return mix(c, hexc('#7c98a3'), band(np.cos(aa), .22, .06, .12) * sstep(.26, .4, s) * (1 - sstep(.75, .92, s)) * .5)
    f = tint('#2f3d49', '#202b34', .6, .2, rays=14)
    def extra(m, fp):
        for sg in (1, -1):
            r = m.surf(.245, 2.2, .2) * [sg, 1, 1]; n = 60; t = np.linspace(0, 1, n); y = r[1] - .045 * t - .13 * t**2.1; x = r[0] + sg * .2 * t; z = r[2] - .085 * t; chord = curve([(0, .034), (.12, .044), (.5, .034), (.85, .018), (1, .003)], t); rows = []
            saw = np.where(t < .97, .0026 * (1 - ((t * 22) % 1)), 0)
            for k, up in [(k, 1) for k in np.linspace(0, 1, 9)] + [(k, -1) for k in np.linspace(1, 0, 9)]:
                rows.append(np.stack([x, y - chord * k + saw * (1 - k)**3, z + up * .0052 * (1 - t * .7) * np.sqrt(max(np.sin(PI * min(k * .8 + .1, 1)), 0)) * (1 - k**4) + .0002 * up], -1))
            P = np.stack(rows, 0); P = P if sg > 0 else P[::-1]; m.add(P, lambda p, u, v: mix(np.broadcast_to(hexc('#2d3943'), p.shape), hexc('#a7a48f'), (1 - sstep(.0, .22, np.minimum(u, 1 - u) * 2)) * .75) * (.8 + .3 * np.abs(np.sin(np.minimum(u, 1 - u) * 50)))[..., None], .1)
    return bony('protosphyraena', W, top, bottom, '#2b4152', '#d3dadb', (.2, lunate(.12, .16), .007), [(.44, .52, [(0, .05), (.1, .082), (.3, .045), (.7, .018), (1, .006)], [(0, .05), (1, .02)])], [(.62, .7, [(0, .032), (.12, .052), (.35, .03), (1, .006)], [(0, .04), (1, .02)])], None, (.53, .55, .03), f,
                eye=(.158, 1.02, .0118, '#8f8250'), gill=.232, mark=mark, line=.05, soft=.35, scales=0, relief=.4, mouth=.0001, shine=.2, keel=True, lateral=.15, extra=extra)


@life('protostega')
def _():
    # Protostega gigas: a broad, low shell under leathery skin, a large head with a blunt beak, and long front flippers.
    W = [(0, .085), (.04, .135), (.14, .205), (.3, .245), (.48, .245), (.66, .218), (.82, .16), (.94, .085), (1, .012)]
    top = [(0, .034), (.06, .06), (.2, .092), (.4, .102), (.62, .082), (.82, .05), (.94, .024), (1, .006)]
    bottom = [(0, -.034), (.06, -.05), (.2, -.066), (.4, -.07), (.62, -.058), (.82, -.036), (.94, -.016), (1, -.006)]
    olive, tan = hexc('#596452'), hexc('#b7ab84')
    ribs = lambda s, x: sstep(.55, 1, np.abs(np.sin(s * 9 * PI + np.abs(x) * 1.1))) * band(np.abs(x), .5, .22, .15) * sstep(.08, .16, s) * (1 - sstep(.8, .9, s))
    keel = lambda x: np.exp(-(x / .035)**2)
    def skin(p, n):
        v = cells(p, 58, 3); c = mix(np.broadcast_to(hexc('#d9cda4'), p.shape), mix(np.broadcast_to(hexc('#5c6650'), p.shape), hexc('#3d463a'), 1 - sstep(.3, .6, v)), sstep(-.35, .25, n[..., 2] + (fbm(p, 12, 4) - .5) * .5))
        x = np.abs(p[..., 0]); front = p[..., 1] > .3; lip = np.exp(-((p[..., 2] - (-.012 - .1 * np.clip(.4 - p[..., 1], 0, .08))) / .0017)**2) * sstep(.318, .33, p[..., 1])
        c = mix(c, hexc('#8c8360') * (.8 + .4 * fbm(p, 60, 7))[..., None], sstep(.385, .405, p[..., 1]) * .8); hole = np.exp(-(((p[..., 1] - .43) / .003)**2 + ((x - .008) / .003)**2 + ((p[..., 2] - .006) / .006)**2)); return mix(c, hexc('#1c1812'), np.clip(lip * .85 + hole, 0, 1) * front)
    def dome(p, s, x, n):
        c = mix(np.broadcast_to(olive, p.shape), hexc('#3e4a3f'), sstep(.42, .66, fbm(p, 11, 5)) * .8); c = mix(c, hexc('#8a8a66'), np.clip(keel(x) * .5 + ribs(s, x) * .28, 0, 1)); return mix(c, tan, sstep(.86, 1.0, np.abs(x)) * .35)
    under = lambda p, s, x: mix(np.broadcast_to(hexc('#ddd1ac'), p.shape), hexc('#a89a74'), sstep(.45, .7, fbm(p, 14, 6)) * .5)
    def beak(b, y, hz, hw, hh):  # a blunt beak, and large eyes that look outwards
        b.loft([(0, y - .1, hz + .001), (0, y - .04, hz - .002), (0, y + .006, hz - .008), (0, y + .014, hz - .012)], [(0, hw * .85), (.5, hw * .66), (.85, hw * .36), (1, hw * .16)], [(0, hh * .9), (.5, hh * .78), (.85, hh * .5), (1, hh * .24)], tag='head', nv=40, nu=32)
        for sg in (1, -1):
            c = np.array([sg * hw * .8, y - .072, hz + hh * .3]); b.ball(c + [-sg * .004, 0, .006], (.012, .02, .015), tag='head'); eyeball(b.hard, c + [sg * .0055, .002, 0], .0118, (sg, .3, .16), '#6b4f28', pupil=.55, white='#15120d')
    return turtle('protostega', (.2, -.43), W, top, bottom, (.175, .066, .058, .012, .045), (.12, .15, -.012, .4, .13, .4), (-.29, .1, -.014, .2, .1, .3), skin, dome, under, eye=('#5d4523', .004), tail=.07, relief=lambda p, s, x: keel(x) * 1.1 + ribs(s, x) * .6 + fbm(p, 45) * .3, beak=beak, amp=.55)


@life('hesperornis')
def _():
    # Hesperornis regalis, stretched out as it swims: a long toothed bill, a long neck, wings too small to see well, and big lobed feet at the very back.
    W = [(0, .0025), (.03, .0045), (.07, .008), (.095, .0125), (.115, .0165), (.14, .0175), (.165, .0145), (.2, .0125), (.27, .014), (.34, .022), (.42, .043), (.52, .057), (.64, .056), (.75, .044), (.84, .026), (.91, .012), (.96, .004)]
    top = [(0, .031), (.03, .0345), (.07, .039), (.095, .046), (.115, .0515), (.14, .052), (.165, .047), (.2, .039), (.27, .031), (.34, .032), (.42, .042), (.52, .05), (.64, .049), (.75, .038), (.84, .024), (.91, .011), (.96, .002)]
    bottom = [(0, .027), (.03, .0265), (.07, .0265), (.095, .0235), (.115, .0205), (.14, .0195), (.165, .0185), (.2, .0135), (.27, .001), (.34, -.014), (.42, -.036), (.52, -.05), (.64, -.049), (.75, -.036), (.84, -.018), (.91, -.007), (.96, -.002)]
    fat = lambda s: 1 + .26 * float(sstep(.3, .46, np.array(s)) * (1 - sstep(.8, .92, np.array(s)))); W, top, bottom = [[(s, v * fat(s)) for s, v in T] for T in (W, top, bottom)]
    b = Body(); body = Shape(W, top, bottom); t = np.linspace(0, .96, 60)
    b.loft([(0, .5 - k, z) for k, z in zip(t, body.at(body.C, t))], list(zip(t / .96, body.at(W, t))), list(zip(t / .96, body.at(body.H, t))), tag='body', nv=150, nu=44); b.hard._w, b.hard._h, b.hard._c = W, body.H, body.C
    grey = hexc('#6b5238')
    for sg in (1, -1):
        h = np.array([sg * .034, .5 - .79, -.012]); k = h + [sg * .052, -.03, -.02]; f = k + [sg * .03, -.085, -.022]
        j = b.joint(f'leg{sg}', h, (0, 0, 1), amp=sg * .42, phase=0, bias=sg * .12, rest=sg * .1); a = b.joint(f'foot{sg}', f, (0, 0, 1), j, amp=sg * .5, phase=-1.25, bias=0, rest=0)
        b.loft([h - [sg * .012, -.02, -.006], (h + k) / 2, k], [(0, .02), (.6, .0125), (1, .0085)], move=[(.1, .4, j)], tag='thigh', nv=26, nu=20)
        b.loft([k + [-sg * .004, .004, 0], (k + f) / 2, f], [(0, .0085), (.5, .0045), (1, .0052)], [(0, .0085), (.5, .0068), (1, .0062)], move=[(-2, -1, j)], tag='leg', nv=26, nu=16)
        for i, (way, long) in enumerate(((-.36, .078), (-.1, .1), (.16, .118), (.4, .128))):  # four long toes, each with flat lobes
            d = np.array([sg * math.sin(way + .3), -math.cos(way + .3), -.12]); d /= np.linalg.norm(d); across = np.cross(d, [0, 0, 1.]); across /= np.linalg.norm(across); n = 50; u = np.linspace(0, 1, n)
            lobes = (.0045 + .0085 * np.abs(np.sin(u * 3.0 * PI))**.6 * (1 - .25 * u)) * np.sqrt(np.clip((1 - u) * 14, 0, 1)); rows = []
            for q in np.linspace(0, 2 * PI, 15): rows.append(f + d * (u * long)[:, None] + across * (np.cos(q) * lobes)[:, None] + np.array([0, 0, 1.]) * (np.sin(q) * (.0032 * (1 - u * .6) * np.abs(np.sin(q))**1.5 + .0005))[:, None])
            b.hard.add(np.stack(rows, 0), lambda p, U, V: mix(np.broadcast_to(grey, p.shape), hexc('#8a8468'), sstep(.55, 1, np.abs(np.cos(U * 2 * PI))) * .6) * (.85 + .25 * np.abs(np.sin(V * 40)))[..., None], .02, None, True); moves(b.hard, 1, b.joints, a)
        r = b.hard.surf(.41, 1.35, .12) * [sg, 1, 1]; w = b.joint(f'wing{sg}', r, (0, 1, 0), amp=sg * .06, phase=.5)
        b.loft([r + [-sg * .004, .006, 0], r + [sg * .005, -.018, -.004], r + [sg * .005, -.044, -.008]], [(0, .006), (.5, .0052), (1, .002)], [(0, .008), (.5, .0068), (1, .002)], move=[(.1, .4, w)], tag='wing', nv=18, nu=14)
        for i in range(15):  # small teeth
            s = (.036 if i % 2 else .006) + i * .0042; s = min(s, .092); q = np.array([sg * float(body.at(W, s)) * .9, .5 - s, float(body.at(body.C, s))]); down = -1 if i % 2 else 1; fang(b.hard, q, q + [sg * .0006, -.001, down * .003], .0009, .0025)
        eyeball(b.hard, b.hard.surf(.112, 1.02, .06) * [sg, 1, 1], .0044, (sg, .2, .12), '#8a3a26', pupil=.45, white='#120e0c')
    b.hard.add(np.stack([np.stack([x := np.linspace(-1, 1, 24) * (.012 + .016 * k), np.full(24, .5 - .9 - .06 * k) + .012 * k * np.linspace(-1, 1, 24)**2, .004 - .006 * k + .0035 * (1 - np.linspace(-1, 1, 24)**2) + o], -1) for o, ks in ((.0018, np.linspace(1, 0, 8)), (-.0018, np.linspace(0, 1, 8))) for k in ks], 0), lambda p, u, v: hexc('#23282b') * (.8 + .35 * np.abs(np.sin(v * 9 * PI)))[..., None], .03)
    dark, white = hexc('#25303a'), hexc('#e9e6dc')
    def paint(p, n):
        s, k, aa = body.where(p); v = fbm(p, 9, 2); up = k + (v - .5) * .4; c = mix(np.broadcast_to(white, p.shape), dark, sstep(-.3, .05, up - .25 * band(s, .27, .06, .06)))
        flecks = 1 - sstep(.16, .3, cells(p * np.array([1, .7, 1]), 62, 4)); c = mix(c, hexc('#aab0ab'), flecks * sstep(.36, .42, s) * sstep(.1, .5, k) * .7); c = mix(c, dark, (1 - sstep(.14, .19, s)) * sstep(-.75, -.45, k))
        bill = 1 - sstep(.084, .1, s + .012 * np.cos(aa)); c = mix(c, hexc('#8a7a55') * (.8 + .35 * fbm(p * np.array([1, .2, 1]), 60, 6))[..., None], bill); c = mix(c, c * .3, np.exp(-(k / .13)**2) * (1 - sstep(.1, .112, s)) * .9)
        c = mix(c, c * .25, np.exp(-(((s - .072) / .006)**2 + ((aa - .9) / .22)**2)))
        for tag, col in (('leg', grey), ('thigh', dark), ('wing', dark)): c = mix(c, col, (1 - sstep(1.02, 1.4, b.near(p, tag)[0])) * sstep(.3, .36, s))
        return c * (.92 + .16 * fbm(p * np.array([1, .3, 1]), 80, 4))[..., None]
    def down(p, n): s, k, aa = body.where(p); return (noise(p * np.array([1, .16, 1]), 300) * .5 + fbm(p, 50, 3) * .2) * sstep(.08, .12, s) + .2
    return b.build('hesperornis', paint, voxel=.0026, soft=2, relief=down, bump=.6, rough=.5)


@life('ichthyornis', 'x')
def _():
    # Ichthyornis dispar: a small seabird, much like a tern, with a long straight bill that hides small teeth.
    W = [(0, .012), (.05, .03), (.12, .037), (.19, .034), (.26, .034), (.36, .05), (.48, .061), (.62, .06), (.78, .044), (.92, .024), (1, .01)]
    top = [(0, .026), (.05, .046), (.12, .056), (.19, .051), (.26, .047), (.36, .05), (.5, .054), (.66, .05), (.82, .042), (.93, .039), (1, .022)]
    bottom = [(0, .004), (.05, -.016), (.12, -.022), (.19, -.022), (.26, -.028), (.36, -.05), (.5, -.064), (.66, -.057), (.82, -.032), (.93, -.008), (1, .004)]
    W, top, bottom = [[(s, v * k) for s, v in T] for T, k in ((W, .9), (top, .98), (bottom, .98))]
    cap, pearl = hexc('#24262a'), hexc('#a9b2b8')
    def plumage(c, p, s, aa, n):
        c = c * np.array([1.02, 1.01, .98]); c = mix(c, pearl, (1 - sstep(.95, 1.35, aa + (n - .5) * .3)) * sstep(.2, .3, s)); return mix(c, cap, (1 - sstep(1.15, 1.3, aa)) * (1 - sstep(.17, .23, s + .03 * aa)))
    def bill(b, body):
        for z, y1, r in ((.0125, .615, .0092), (.0025, .61, .0072)): b.hard.tube([(0, .47, z), (0, .54, z), (0, y1, .0035 + (.0018 if z > .01 else 0))], [(0, r), (.5, r * .62), (1, .0009)], plain('#b5683a', '#5c3a26', 60), nu=12, nv=22, share=.03)
        for sg in (1, -1):
            for i in range(9): fang(b.hard, (sg * (.0052 - i * .0002), .51 + i * .0072, .0075), (sg * (.0054 - i * .0002), .5095 + i * .0072, .0075 - (.0042 if i % 2 else -.0036)), .0008, .0025)
    above = lambda t, c, p: mix(mix(np.broadcast_to(pearl, p.shape), hexc('#7d868d'), sstep(.35, .6, c) * .5), hexc('#33373c'), sstep(.62, .92, t + c * .12))
    below = lambda t, c, p: mix(np.broadcast_to(hexc('#eef0ee'), p.shape), hexc('#5d6469'), sstep(.8, .96, t + c * .08) * .8)
    wings = dict(root=(.026, .13, .024), half=.8, chord=[(0, .19), (.1, .2), (.35, .175), (.6, .135), (.82, .085), (.94, .045), (1, .012)], line=[(0, 0), (.2, .045), (.42, .085), (.7, .0), (1, -.16)], lift=[(0, 0), (.35, .045), (1, .015)], above=above, below=below, slots=.12, thick=.012, feathers=24)
    tail = lambda k, x, p: mix(np.broadcast_to(hexc('#dfe2e1'), p.shape), hexc('#8d959a'), sstep(.7, .95, k) * .7)
    return bird('ichthyornis', W, top, bottom, plumage, wings, (.026, .075, .17, [(0, .86), (.6, .92), (1, 1)], tail), bill, (.085, 1.1, .0075, '#3a2417'), ('#8a4a34', .05), voxel=.0032)


@life('pteranodon', 'x')
def _():
    # Pteranodon longiceps, a grown male: a long toothless beak, a crest that points backwards, a small furry body, and narrow wings of skin held by one long finger.
    b = Body(); half = .5
    # The body and neck, then the head. The nose of the model is the tip of the beak.
    trunk = [(0, .1, .012), (0, .06, .006), (0, .02, 0), (0, -.03, -.004), (0, -.062, -.004)]
    b.loft(trunk, [(0, .014), (.25, .023), (.5, .026), (.8, .017), (1, .007)], [(0, .014), (.25, .024), (.5, .027), (.8, .017), (1, .007)], tag='body', nv=60, nu=36)
    neck = b.joint('neck', (0, .09, .012), (1, 0, 0), amp=.05, phase=.6)
    b.loft([(0, .07, .008), (0, .11, .019), (0, .148, .029), (0, .172, .033)], [(0, .017), (.4, .0115), (.75, .0105), (1, .011)], [(0, .018), (.4, .0125), (.75, .0115), (1, .012)], move=[(.1, .5, neck)], tag='body', nv=44, nu=28)
    b.loft([(0, .165, .034), (0, .195, .034), (0, .222, .0305), (0, .238, .0285)], [(0, .0095), (.4, .0105), (.75, .0078), (1, .003)], [(0, .013), (.4, .0165), (.75, .0128), (1, .005)], move=[(-2, -1, neck)], tag='head', nv=60, nu=28)
    horn = lambda p, a, c: mix(mix(np.broadcast_to(hexc('#8f7f68'), p.shape), hexc('#c9a659'), sstep(.21, .24, p[..., 1])), hexc('#3a342f'), sstep(.3, .35, p[..., 1]) * .75) * (.85 + .25 * fbm(p * np.array([1, .2, 1]), 70, 5))[..., None]
    b.hard.tube([(0, .19, .037), (0, .225, .0325), (0, .3, .0222), (0, .366, .0155)], [(0, .0062), (.2, .0072), (.6, .0033), (1, .0005)], horn, nu=14, nv=40, share=.06, flat=1.25); b.hard.tube([(0, .19, .026), (0, .225, .0235), (0, .3, .0165), (0, .352, .0135)], [(0, .006), (.2, .0062), (.6, .0028), (1, .0004)], horn, nu=14, nv=40, share=.05, flat=.95)
    comb = lambda p, a, c: mix(mix(np.broadcast_to(hexc('#8b7a66'), p.shape), hexc('#7d3a28'), sstep(.12, .35, a)), hexc('#33241f'), np.clip(sstep(.7, 1, a) + sstep(.5, .72, fbm(p * np.array([1, .5, 1.6]), 42, 6)) * .55, 0, 1))
    b.hard.tube([(0, .222, .038), (0, .19, .05), (0, .14, .067), (0, .085, .084), (0, .035, .097)], [(0, .0008), (.12, .0027), (.35, .0029), (.7, .002), (1, .0003)], comb, nu=18, nv=50, share=.08, flat=4.2); moves(b.hard, 3, b.joints, neck)
    b.loft([(0, -.055, -.004), (0, -.075, -.006), (0, -.092, -.007)], [(0, .0052), (1, .001)], tag='body', nv=14, nu=12)
    skin_, dark, cream = hexc('#8b7a66'), hexc('#3a342f'), hexc('#e3dccb')
    for sg in (1, -1):
        X = lambda x, y, z: np.array([sg * x, y, z])
        root, elbow, wrist, knuckle, tip = X(.02, .062, .016), X(.068, .034, .024), X(.132, .078, .026), X(.236, .098, .026), X(half, -.045, .012)
        i = b.joint(f'wing{sg}', root, (0, -sg, 0), amp=.16, bias=.07, rest=.05); o = b.joint(f'wingtip{sg}', wrist, (0, -sg, 0), i, amp=.12, phase=-.9, bias=-.03)
        move = [(.0, .2, i), (.72, 1., o)]; arm = dict(tag='arm', nv=30, nu=16)
        b.loft([root - X(.012, 0, 0), (root + elbow) / 2, elbow], [(0, .0105), (.4, .0085), (1, .0062)], move=[(.1, .4, i)], **arm); b.loft([elbow, (elbow + wrist) / 2 + [0, .002, 0], wrist], [(0, .0066), (.4, .0062), (1, .0052)], move=[(-2, -1, i), (.8, 1.2, o)], **arm)
        b.loft([wrist, (wrist + knuckle) / 2, knuckle], [(0, .0054), (.5, .0036), (1, .0044)], move=[(-2, -1, o)], **arm)
        # The leading edge, from the shoulder to the tip, and the long finger that holds it.
        lead = lambda t: np.stack([sg * np.interp(t, [0, .4724, 1], [.0, .236, .5]), curve([(0, .075), (.1, .092), (.264, .087), (.4724, .099), (.65, .078), (.82, .03), (1, -.045)], t), curve([(0, .012), (.12, .02), (.264, .026), (.4724, .026), (.75, .021), (1, .012)], t)], -1)
        F = lead(np.linspace(.4724, 1, 9)); b.hard.tube(F - [0, .002, 0], [(0, .0044), (.3, .003), (.7, .0018), (1, .0006)], plain('#5b4c40', '#3e342c', 60), nu=10, nv=50, share=.05); moves(b.hard, 1, b.joints, o)
        nt, nc = 90, 14; t = np.linspace(0, 1, nt); L = lead(t); trail = curve([(0, -.05), (.08, -.066), (.2, -.03), (.36, .006), (.55, .012), (.75, -.004), (.9, -.03), (1, -.049)], t); rows = []
        for up, cs in ((1, np.linspace(1, 0, nc)), (-1, np.linspace(0, 1, nc))):
            for c in cs:
                P = L.copy(); w = L[:, 1] - trail; P[:, 1] -= w * c; P[:, 2] += np.sin(c * PI)**.8 * w * .1 - .06 * w * c + up * (.0016 * (1 - c) + .0004); rows.append(P)
        P = np.stack(rows, 0); P = P if sg > 0 else P[::-1]
        def hide(p, u, v, sg=sg):
            c = np.clip(np.where(u < .5, 1 - u * 2, u * 2 - 1), 0, 1); top_ = u < .5 if sg > 0 else u >= .5; edge = sstep(.62, .95, v)
            a = mix(mix(np.broadcast_to(skin_, p.shape), hexc('#5f5145'), sstep(.42, .68, fbm(p, 24, 3)) * .6), dark, np.clip(edge * .8 + sstep(.85, 1, c) * .35, 0, 1)); d = mix(np.broadcast_to(hexc('#c5b49b'), p.shape), hexc('#71604f'), edge * .75)
            fibre = np.abs(np.sin(v * 70 * PI + c * 5)); vein = sstep(.8, 1, 1 - np.abs(fbm(p * np.array([1, 1.4, 1]), 26, 9) - .5) * 9) * (c < .97)
            col = np.where(top_[..., None], a, d) * (.88 + .14 * fibre * sstep(.25, .5, v))[..., None]; return mix(col, col * np.array([.72, .55, .5]), vein * .35)
        b.hard.add(P, hide, .3, lambda p, u, v: np.abs(np.sin(v * 70 * PI)) * .35 + fbm(p, 40, 3) * .3)
        s0 = root * [1, 0, 0]; d = np.array([sg, 0, 0.]); part = b.hard.parts[-1]
        part['move'] = lambda p, i=i, o=o, sg=sg: b.joints.weigh(p[:, 0] * sg, [(.02, .05, i), (.12, .165, o)])
        for k in range(3):  # three small clawed fingers
            c = knuckle + X(-.004 + .002 * k, .004, .0); e = c + X(.004 + .006 * k, .014 - .003 * k, -.002); b.hard.tube([c, (c + e) / 2 + [0, 0, .002], e, e + X(.002, .004, -.005)], [(0, .0016), (.7, .0011), (1, .0002)], plain('#4a3d33', '#211a15', 60), nu=6, nv=12, share=.006); moves(b.hard, 1, b.joints, o)
        hip = X(.011, -.046, -.004); knee = X(.03, -.088, .002); ankle = X(.034, -.145, -.006)
        leg = b.joint(f'leg{sg}', hip, (1, 0, 0), amp=.03, phase=1.2)
        b.loft([hip + [0, .008, 0], hip, knee], [(0, .008), (.4, .0068), (1, .0042)], move=[(.2, .5, leg)], tag='leg', nv=24, nu=14); b.loft([knee, (knee + ankle) / 2, ankle], [(0, .0043), (.4, .0038), (1, .0024)], move=[(-2, -1, leg)], tag='leg', nv=24, nu=12)
        for k in range(4): e = ankle + X(-.006 + .0045 * k, -.03 + .0012 * abs(k - 1.5), -.003); b.hard.tube([ankle, (ankle + e) / 2, e], [(0, .002), (1, .0005)], plain('#4a3d33', '#2a211b', 60), nu=6, nv=8, share=.005); moves(b.hard, 1, b.joints, leg)
        eyeball(b.hard, (sg * .0088, .199, .0385), .0042, (sg, .2, .1), '#c08a2c', pupil=.45, white='#17120e'); moves(b.hard, 1, b.joints, neck)
    def paint(p, n):
        y = p[..., 1]; v = fbm(p, 30, 2); c = mix(np.broadcast_to(cream, p.shape), hexc('#5d4d3e') * (.8 + .45 * v)[..., None], sstep(-.35, .3, n[..., 2] + (v - .5) * .6))
        near = lambda t: 1 - sstep(1.05, 1.5, b.near(p, t)[0])
        head = near('head'); beak = sstep(.215, .235, y); z = np.interp(y, [.18, .23, .3, .362], [.0285, .0255, .0175, .0133])
        c = mix(c, mix(np.broadcast_to(hexc('#8f7f68'), p.shape), hexc('#d9b45e'), beak) * (.85 + .25 * fbm(p * np.array([1, .2, 1]), 70, 5))[..., None], head);
        c = mix(c, c * .22, np.exp(-((p[..., 2] - z) / .0009)**2) * head * sstep(.186, .192, y)); c = mix(c, hexc('#54473b'), np.maximum(near('arm'), near('leg')) * .8); return c
    def fur(p, n): return noise(p * np.array([1, .2, 1]), 420) * .5 + fbm(p, 60, 3) * .2
    return b.build('pteranodon', paint, voxel=.0018, soft=2, relief=fur, bump=.6, rough=.6)


@life('baculites', 'max')
def _():
    # Baculites: an ammonite whose shell grew straight. It is held here with the head low and the thin end up behind it.
    b = Body(); m = b.hard; lean = math.radians(38); f = np.array([0, math.cos(lean), -math.sin(lean)]); up = np.array([0, math.sin(lean), math.cos(lean)]); right = np.array([1., 0, 0])
    at = lambda along, x=0., z=0.: f * along + right * x + up * z
    nu, nv = 72, 150; a = np.linspace(0, 2 * PI, nu); t = np.linspace(0, 1, nv); r = curve([(0, .003), (.04, .0075), (.3, .0235), (.6, .0365), (.85, .044), (1, .0465)], t); rows = []
    # The mouth of the shell has a long lip at the back and a shorter curve at the sides.
    def ring(k, q, inner=0.):
        w = np.sin(q); h = np.cos(q); rr = curve([(0, .003), (.04, .0075), (.3, .0235), (.6, .0365), (.85, .044), (1, .0465)], k) - inner; lip = (.052 * np.clip(h, 0, 1)**1.5 + .016 * np.clip(-h, 0, 1) - .02 * np.abs(w)**4) * sstep(.55, 1, k)
        return at(0)[None] * 0 + f * (-.5 + .74 * k + lip)[:, None] + right * (w * rr * .74)[:, None] + up * (h * rr * (1.06 - .06 * h))[:, None]
    P = np.stack([ring(np.concatenate([t, np.linspace(1, .8, 14)]), np.full(nv + 14, q), np.concatenate([np.zeros(nv), np.linspace(.0016, .004, 14)])) for q in a], 0); out = nv / (nv + 13)
    growth = lambda V, U: V * 62 + .55 * np.cos(U * 2 * PI) * 1.6
    def shell(p, u, v):
        k = np.clip(v / out, 0, 1); g = growth(k, -u); n = fbm(p, 16, 2); c = mix(np.broadcast_to(hexc('#cdb88f'), p.shape), hexc('#8f6844'), sstep(.42, .7, n) * .65)
        c = mix(c, hexc('#7a4a30'), sstep(.62, .9, np.sin(k * 60 + n * 14 + np.cos(u * 2 * PI) * 2.4) * .5 + .5) * sstep(-.5, .5, np.cos(u * 2 * PI) + .3) * .5); shine = .5 + .5 * np.sin(k * 24 + u * 18 + n * 6)
        c = mix(c, np.stack([.82 + .1 * shine, .86 - .1 * shine, .86 + 0 * shine], -1), .2); c = c * (.9 + .12 * np.abs(np.sin(g * PI)))[..., None]; return np.where((v > out)[..., None], np.array([.86, .82, .78]) * (.9 + .12 * n)[..., None], c)
    m.add(P, shell, .9, lambda p, u, v: np.abs(np.sin(growth(np.clip(v / out, 0, 1), -u) * PI)) * .45 + fbm(p, 60, 3) * .2, True)
    # The head and arms.
    b.loft([at(.13), at(.2), at(.255), at(.295)], [(0, .024), (.4, .028), (.75, .026), (1, .019)], [(0, .03), (.4, .034), (.75, .03), (1, .02)], up=tuple(up), tag='head', nv=40, nu=32)
    for sg in (1, -1): b.ball(at(.258, sg * .0225, .004), .0125, tag='head'); eyeball(m, at(.26, sg * .0262, .004), .0108, right * sg + f * .25, '#c8a13e', pupil=.62, slit=(1, .55), white='#a87a62')
    for i in range(10):
        q = (i + .5) / 10 * 2 * PI; long = .2 if i in (2, 7) else .135 + .015 * (i % 3); c = at(.285, math.sin(q) * .0145, math.cos(q) * .0165); d = right * math.sin(q) + up * math.cos(q); g = np.array([0, 0, -1.])
        path = [c - f * .014, c + f * long * .3 + d * long * .16, c + f * long * .65 + d * long * .26 + g * long * .03, c + f * long + d * long * .2 + g * long * .1]; axis = np.cross(f, d)
        j = b.joint(f'arm{i}', c, axis, amp=.1, phase=i * 1.9, bias=.0, rest=-.05); e = b.joint(f'armtip{i}', path[2], axis, j, amp=.22, phase=i * 1.9 - 1., rest=-.1)
        b.loft(path, [(0, .0078), (.4, .0055), (.8, .0032), (1, .0012)], move=[(.1, .35, j), (.5, .8, e)], up=tuple(up), tag='arm', nv=34, nu=12)
    def paint(p, n):
        v = fbm(p, 26, 3); c = mix(np.broadcast_to(hexc('#c98a6b'), p.shape), hexc('#8a4a3a'), sstep(.4, .65, v)); spots = 1 - sstep(.18, .34, cells(p, 95, 7)); c = mix(c, hexc('#5d2c27'), spots * .55); return mix(c, hexc('#ecd0b4'), sstep(.55, .95, b.near(p, 'arm')[1]) * .4 * (b.near(p, 'arm')[0] < 1.4))
    return b.build('baculites', paint, voxel=.0024, soft=2, relief=lambda p, n: fbm(p, 70, 3) * .5, bump=.6, rough=.32, sizes=(2048, 1024, 256))

"""Models of issue #360. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body
from life.parts import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- helpers of this batch ------------------------------------------------------------------------------
def aged(base, *coats, fine=60, dark=.35, seed=0, dirt=None):
    """A bare material under coats of what grew or formed on it: (colour, how much 0 to 1, size of the patches). dirt: (colour, height) darkens the foot."""
    B = hexc(base); L = [(hexc(c), a, s) for c, a, s in coats]
    def f(p, *_):
        c = B * (1 - dark / 2 + dark * fbm(p, fine, 5 + seed))[..., None]
        for i, (col, a, s) in enumerate(L):
            t = .74 - .5 * a; n = fbm(p, s, 11 + seed + i * 7, 5) * .72 + fbm(p, s * 5, 12 + seed + i, 3) * .28; c = mix(c, col * (.78 + .44 * fbm(p, fine * 1.4, 3 + i))[..., None], sstep(t - .05, t + .13, n) * .85)
        return mix(c, hexc(dirt[0]), (1 - sstep(dirt[1] * .4, dirt[1], p[..., 2])) * .6) if dirt else c
    return f


def crust(scale=26, big=.5):
    """The rough surface of what has lain in the sea."""
    return lambda p, *_: fbm(p, scale * 1.6, 3) * .6 + (1 - np.minimum(cells(p, scale, 4), .7)) * big


def block(b, a, e, wide, high, up=(0, 0, 1), power=11):
    """A solid block with flat ends, for the fused skin."""
    b.loft([a, e], wide, high, power=power, up=up, nv=24, nu=40); q = b.pieces[-1]; q['v'][-2], q['v'][-1] = q['C'][0], q['C'][-1]; return b


def disc(b, c, R, turn, paint, bump=None, n=19, high=0.):
    """A round plate as one even sheet, so that a pattern stays whole on every level of detail. It faces +z before it is turned."""
    k = np.linspace(-1, 1, n); x, y = np.meshgrid(k, k, indexing='ij'); X, Y = x * np.sqrt(1 - y * y / 2) * R, y * np.sqrt(1 - x * x / 2) * R; T = np.asarray(turn) if np.ndim(turn) == 2 else turned(*turn)
    return grid(b, np.stack([X, Y, high * (1 - (X * X + Y * Y) / R**2)], -1) @ T.T + np.array(c, float), paint, bump)


def board(b, c, size, paint, turn=(0, 0, 0), bump=None, taper=(1, 1)):
    """A plain box with sharp edges and few faces, which stays whole on every level of detail."""
    x, y, z = np.array(size, float) / 2; k = min(x, y, z) * .12; q = np.array([(x - k, y), (-x + k, y), (-x, y - k), (-x, -y + k), (-x + k, -y), (x - k, -y), (x, -y + k), (x, y - k)]); q = np.concatenate([q, q[:1]]); T = np.array(taper); s = np.array([1 - k / x, 1 - k / y])
    M, C = turned(*turn).T, np.array(c, float); put = lambda P: grid(b, np.asarray(P, float) @ M + C, paint, bump)
    put(np.stack([np.column_stack([p, np.full(9, h)]) for p, h in ((q * s, -z), (q, -z + k), (q * T, z - k), (q * s * T, z))], 1))
    for sg, r in ((1, s * T), (-1, s)): put([[(X * r[0], sg * Y * r[1], sg * z), (X * r[0], -sg * Y * r[1], sg * z)] for X, Y in ((-x, y - k), (-x + k, y), (x - k, y), (x, y - k))])  # flat ends without a middle point, because a fan of thin faces vanishes when it is simplified
    return b


def spin(b, a, e, profile, paint, n=14, bump=None):
    """A turned bar from a to e. profile: [(how far along 0 to 1, radius), ...]."""
    a, e = np.array(a, float), np.array(e, float); d = e - a; l = np.linalg.norm(d); d /= l; x = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); x /= np.linalg.norm(x); y = np.cross(d, x)
    ang = np.linspace(0, 2 * PI, n); return grid(b, np.stack([a + d * l * t + (np.cos(ang)[:, None] * x + np.sin(ang)[:, None] * y) * r for t, r in profile], 1), paint, bump)


def folds(b, path, wide, high, fold, up=(0, 1, 0), nv=90, nu=160, power=2., tag=None):
    """A solid piece whose surface is pushed in and out by fold(angle, t), such as cloth or hair."""
    b.loft(path, wide, high, power=power, up=up, nu=nu, nv=nv, tag=tag); q = b.pieces[-1]; v = q['v'][:nu * nv].reshape(nu, nv, 3); a = np.linspace(0, 2 * PI, nu, endpoint=False)[:, None]; k = 1 + fold(a, q['t'][None, :])
    q['v'][:nu * nv] = (q['C'][None] + (v - q['C'][None]) * k[..., None]).reshape(-1, 3); return b


def lay(b, R, at=(0, 0, 0)):
    """Turns and moves everything that has been made so far."""
    R, at = np.asarray(R), np.array(at, float)
    for q in b.pieces:
        for k in ('v', 'C'): q[k] = q[k] @ R.T + at
        for k in ('X', 'Z'): q[k] = q[k] @ R.T
    for part in b.hard.parts: part['P'] = part['P'] @ R.T + at
    return lambda p: (p - at) @ R


def head(b, c, s=1.):
    """A carved head that looks along +y: face, hair in a knot, and ears. c: its middle, s: its size (1 is .12 high)."""
    P = lambda x, y, z: np.array(c, float) + np.array([x, y, z]) * s; k = lambda t: [(a, r * s) for a, r in t]
    b.ball(P(0, -.004, .012), (.041 * s, .05 * s, .05 * s)); b.loft([P(0, .006, .032), P(0, .012, -.016), P(0, .017, -.05)], k([(0, .037), (.5, .034), (.8, .025), (1, .013)]), k([(0, .036), (.5, .031), (.8, .022), (1, .012)]), up=(0, 1, 0))
    b.loft([P(0, .036, .02), P(0, .0435, .006), P(0, .05, -.007), P(0, .045, -.0125)], k([(0, .0038), (.6, .0052), (.85, .0072), (1, .004)]), k([(0, .004), (.6, .006), (.85, .006), (1, .003)]), up=(0, 1, 0))  # nose
    for sg in (1, -1):
        b.loft([P(sg * .002, .039, .0195), P(sg * .014, .0395, .0225), P(sg * .03, .029, .0185)], k([(0, .003), (.5, .0042), (1, .002)]), k([(0, .003), (.5, .0042), (1, .002)]))  # brow
        b.ball(P(sg * .0155, .0335, .0085), (.0082 * s, .0062 * s, .0052 * s)); b.ball(P(sg * .021, .028, -.012), (.012 * s, .012 * s, .013 * s)); b.ball(P(sg * .039, -.006, -.002), (.005 * s, .008 * s, .013 * s))
    lip = lambda z, y, w, h: b.loft([P(-w, y - .0055, z), P(-w * .5, y - .001, z + .0006), P(0, y, z), P(w * .5, y - .001, z + .0006), P(w, y - .0055, z)], k([(0, .0012), (.5, .0035), (1, .0012)]), k([(0, .001), (.5, h), (1, .001)]))
    lip(-.0225, .042, .0115, .0028); lip(-.0278, .041, .0095, .0032); b.ball(P(0, .029, -.043), (.0125 * s, .011 * s, .0105 * s))
    wave = lambda a, t: .05 * np.sin(a * 13 + t * 9) + .03 * np.sin(a * 23)
    for sg in (1, -1):  # hair parted in the middle, drawn back in waves to a knot
        for i, (z, y, x) in enumerate(((.053, .03, .024), (.043, .033, .032), (.031, .027, .0375))): b.loft([P(sg * .001, .02, .06), P(sg * x * .7, y, z + .003), P(sg * .041, y - .026, z - .013), P(sg * .034, -.036, .008 - i * .005), P(sg * .01, -.052, .004)], k([(0, .004), (.3, .0085), (.7, .0095), (1, .005)]), k([(0, .004), (.3, .0075), (.7, .0085), (1, .005)]))
    folds(b, [P(0, .008, .054), P(0, -.03, .04), P(0, -.05, .004), P(0, -.04, -.026)], k([(0, .02), (.3, .038), (.7, .034), (1, .015)]), k([(0, .012), (.5, .02), (1, .01)]), wave, up=(0, 1, .2), nv=40); b.ball(P(0, -.064, .004), (.021 * s, .019 * s, .021 * s)); return b


green = lambda seed=0: aged('#4d6458', ('#788c7d', .5, 13), ('#363d34', .45, 8), ('#857a60', .32, 10), seed=seed)  # bronze and copper under the sea
old_wood = lambda seed=0, base='#6b5640': aged(base, ('#3f3427', .45, 9), ('#7d7a5c', .3, 14), seed=seed, dark=.5)
rust = lambda seed=0: aged('#67412c', ('#392a22', .5, 8), ('#8a5638', .4, 15), ('#7d735e', .3, 10), seed=seed, dark=.5)


def grained(base='#6b5640', grain=2, weed='#66704a', much=.3, dark='#3c3024'):
    """Bare old timber: long grain, dark cracks and a little weed."""
    B, D, W = hexc(base), hexc(dark), hexc(weed)
    def f(p, *_):
        s = np.array([60., 60., 60.]); s[grain] = 4.; n = fbm(p * s, 1, 6); c = mix(B * (.75 + .5 * n)[..., None], D, sstep(.58, .72, fbm(p * s * .7, 1, 9))); t = .76 - .5 * much; return mix(c, W * (.7 + .6 * fbm(p, 90, 2))[..., None], sstep(t - .04, t + .14, fbm(p, 9, 14) * .75 + fbm(p, 45, 15) * .25) * .8)
    return f


def split(grain=2):
    def f(p, *_): s = np.array([60., 60., 60.]); s[grain] = 4.; return fbm(p * s, 1, 6) * .9 + fbm(p, 60, 2) * .2
    return f


# --- guns and ship's gear -------------------------------------------------------------------------------
@life('bronze-cannon')
def _():
    # A cast bronze gun of the 1500s, 2.8 m long: a swelling breech with a round knob, rings, two trunnions, two lifting handles, and a flared muzzle.
    b = Body(); g = green(); q = [(.001, -.5), (.012, -.499), (.02, -.488), (.021, -.478), (.013, -.466), (.012, -.458), (.03, -.452), (.058, -.445), (.0715, -.44), (.0715, -.425), (.066, -.42), (.0645, -.405), (.0685, -.4), (.0685, -.39), (.063, -.385), (.0585, -.2), (.063, -.197), (.063, -.185), (.0555, -.18), (.0535, .02), (.058, .023), (.058, .035), (.0505, .04), (.043, .4), (.0475, .403), (.0475, .414), (.043, .42), (.047, .45), (.058, .482), (.06, .492), (.057, .5), (.03, .5), (.0265, .496), (.0255, .42), (.001, .41)]
    inside = lambda p, u, v: mix(g(p, u, v), hexc('#0c1210'), sstep(.885, .9, v) * 1.); lathe(b, (0, 0, 0), q, inside, (-PI / 2, 0, 0), n=44, bump=crust(34, .35)); b.hard.parts[-1]['share'] = 1
    rod(b, (-.115, -.06, -.012), (.115, -.06, -.012), .025, g, n=18, bump=crust(34))
    for sg in (1, -1): b.hard.tube([(sg * .022, -.145, .045), (sg * .025, -.135, .078), (sg * .026, -.1, .09), (sg * .025, -.065, .078), (sg * .022, -.055, .045)], [(0, .008), (.5, .0095), (1, .008)], g, nu=10, nv=24)
    box(b, (0, -.418, .07), (.018, .02, .01), g)
    for i, (y, a, r) in enumerate([(.2, .5, .02), (.27, 1.2, .014), (-.3, 2.3, .022), (-.02, 2.6, .013), (.33, 2.2, .012), (-.24, .9, .013), (.1, 2., .012)]):  # small corals and oysters that settled on it
        R = np.interp(y, [-.4, 0, .4], [.063, .053, .043]); b.ball((math.cos(a) * R, y, math.sin(a) * R), (r, r * 1.2, r * .5)); b.ball((math.cos(a) * R + r * .5, y + r * .7, math.sin(a) * R + r * .1), (r * .6, r * .7, r * .5))
    return thing(b, 'bronze-cannon', rough=.75, paint=lambda p, n: aged('#a39a7c', ('#8a5f6d', .45, 30), ('#6d6f4c', .4, 22))(p), relief=crust(60), voxel=.0035)


@life('cannonball-pile', 'x')
def _():
    # Cast iron shot of 13 cm, rusted together in a low heap with a few that rolled away.
    b = Body(); g = np.random.default_rng(4); r = .073; pts = []
    for lay_, k in ((0, 4), (1, 3), (2, 2)):
        for i in range(k):
            for j in range(k):
                x, y = (i - (k - 1) / 2) * r * 2.02, (j - (k - 1) / 2) * r * 2.02; pts.append((x + g.uniform(-1, 1) * .007, y + g.uniform(-1, 1) * .007, r + lay_ * r * 1.42))
    drop = {15, 24, 28}; pts = [q for i, q in enumerate(pts) if i not in drop] + [(.39, .12, r), (.425, -.05, r * .95), (-.41, -.13, r), (-.36, .25, r * .9), (.13, -.4, r), (.3, .3, r * .9), (-.16, .37, r)]
    for i, (x, y, z) in enumerate(pts): b.hard.ball((x, y, z), r * g.uniform(.93, 1.03), aged('#74452b', ('#2f2622', .5, 10), ('#a4623a', .35, 18), ('#8b8069', .3, 12), seed=i, dark=.5), nu=18, nv=12); b.hard.parts[-1]['bump'] = crust(40)
    b.ball((0, 0, .02), (.36, .35, .055)); b.ball((.05, .02, .09), (.22, .2, .09)); b.ball((-.33, -.06, .02), (.12, .15, .035)); b.ball((.32, .05, .015), (.13, .16, .035)); b.ball((.06, -.33, .015), (.13, .1, .03))  # rust and sand that hold them together
    return thing(b, 'cannonball-pile', rough=.92, paint=lambda p, n: aged('#7d6650', ('#a78f68', .5, 12), ('#5a3a28', .4, 9))(p), relief=crust(40), voxel=.006)


@life('ships-wheel', 'z')
def _():
    # A teak steering wheel with ten turned spokes and brass bands, still on the iron axle between two posts of its broken stand.
    b = Body(); w = grained('#80603f', 1, '#75785a', .22); w2 = grained('#6a5138', 2, '#6d7350', .35); br = green(3); c = np.array([0, .0, .5]); n = 10
    for y, R0, R1, th in ((0, .285, .345, .021),):
        a = np.linspace(0, 2 * PI, 73); sec = [(R0, -th), (R0 + .008, -th - .006), (R1 - .008, -th - .006), (R1, -th), (R1, th), (R1 - .008, th + .006), (R0 + .008, th + .006), (R0, th), (R0, -th)]
        joint = lambda p, u, v: w(np.stack([p[..., 0], np.arctan2(p[..., 2] - .5, p[..., 0]) * .3, np.hypot(p[..., 0], p[..., 2] - .5)], -1)) * (1 - .6 * (np.abs((u * 10 + .5) % 1 - .5) < .012))[..., None]
        grid(b, np.stack([np.stack([c[0] + np.cos(a) * R, np.full(73, y + d), c[2] + np.sin(a) * R], -1) for R, d in sec], 1), joint, None)
    for s in (1, -1):  # flat brass rings let into both faces
        a = np.linspace(0, 2 * PI, 61); grid(b, np.stack([np.stack([np.cos(a) * R, np.full(61, s * .0285), .5 + np.sin(a) * R], -1) for R in (.303, .327)], 1), br)
    for i in range(n):
        t = i * 2 * PI / n + PI / 2; d = np.array([math.cos(t), 0, math.sin(t)])
        prof = [(0, .014), (.08, .014), (.12, .019), (.16, .013), (.3, .0185), (.44, .012), (.47, .018), (.5, .013), (.56, .016), (.7, .016), (.705, .011), (.73, .0095), (.76, .012), (.85, .0165), (.95, .0135), (.985, .008), (1, .001)]
        if i == 7: prof = [(k, r) for k, r in prof if k < .72] + [(.74, .012), (.75, .004), (.752, .0005)]  # one handle has snapped off
        grain = lambda p, u, v, d=d: w(np.stack([p @ np.array([-d[2], 0, d[0]]), p @ d, p[..., 1]], -1))
        spin(b, c + d * .055, c + d * .475, prof, grain, n=12)
    lathe(b, c, [(.001, -.05), (.05, -.05), (.066, -.042), (.075, -.03), (.075, .03), (.066, .042), (.05, .05), (.001, .05)], w, (PI / 2, 0, 0), n=30); lathe(b, c, [(.001, -.062), (.03, -.06), (.042, -.05), (.042, .05), (.03, .06), (.001, .062)], br, (PI / 2, 0, 0), n=24)
    rod(b, (0, -.27, .5), (0, .13, .5), .02, rust(1), n=12); lathe(b, (0, -.155, .5), [(.001, -.06), (.055, -.06), (.055, -.055), (.05, -.05), (.05, .05), (.055, .055), (.055, .06), (.001, .06)], w, (PI / 2, 0, 0), n=22)
    for y in (-.25, .105): box(b, (0, y, .27), (.13, .04, .54), w2, taper=(.62, 1), bump=split(2)); box(b, (0, y, .035), (.34, .06, .07), w2, bump=split(0)); 
    box(b, (0, -.07, .018), (.1, .44, .036), w2, bump=split(1))
    g = np.random.default_rng(3)  # rope of the steering gear, still round the barrel
    b.hard.tube([(math.cos(t) * .056, -.2 + t * .0032, .5 + math.sin(t) * .056) for t in np.linspace(0, 8 * PI, 60)], [(0, .0085), (1, .0085)], aged('#8c7a58', ('#5f5a40', .4, 20)), nu=6, nv=110); b.hard.tube([(.056, -.12, .5), (.06, -.11, .3), (.09, -.09, .08), (.16, -.04, .012), (.2, .07, .01)], [(0, .0085), (1, .0085)], aged('#8c7a58', ('#5f5a40', .4, 20)), nu=6, nv=26)
    for i in range(16):  # soft pink corals, like those on the wheel of the Breadalbane
        t = g.uniform(0, 2 * PI); R = g.choice([.345, .285]); p0 = np.array([math.cos(t) * R, g.uniform(-.02, .02), .5 + math.sin(t) * R]); d = np.array([math.cos(t) * (1 if R > .3 else -.6), g.uniform(-.8, .8), .6 + math.sin(t) * .4]); d /= np.linalg.norm(d); h = g.uniform(.025, .05)
        spin(b, p0, p0 + d * h, [(0, .005), (.5, .006), (.75, .012), (.92, .011), (1, .001)], aged('#c98a86', ('#e3b7a8', .5, 60)), n=7)
    return thing(b, 'ships-wheel', rough=.8)


@life('capstan', 'z')
def _():
    # A ship's wooden capstan, 1.3 m high: a drum with eight upright ribs, a round head with square holes for the bars, and an iron ring of teeth at its foot.
    b = Body(); w = grained('#6f573c', 2, '#6a7046', .4); top = grained('#776044', 1, '#6f7a4a', .55); ir = rust(2); n = 40
    lathe(b, (0, 0, 0), [(.001, .0), (.36, .0), (.37, .01), (.37, .05), (.35, .06), (.3, .062), (.3, .062)], grained('#5f4a35', 0, '#6a7046', .35), n=n, bump=split(0)); lathe(b, (0, 0, 0), [(.3, .06), (.31, .065), (.31, .11), (.29, .118), (.22, .12)], ir, n=n, bump=crust())
    for i in range(16): t = i * PI / 8; box(b, (math.cos(t) * .315, math.sin(t) * .315, .088), (.03, .05, .036), ir, (0, 0, t + .3), bump=crust())
    lathe(b, (0, 0, 0), [(.2, .11), (.18, .2), (.15, .42), (.15, .55), (.17, .69)], w, n=24, bump=split())
    for i in range(8):
        t = i * PI / 4 + .1; d = np.array([math.cos(t), math.sin(t)]); s = np.array([-d[1], d[0]]); rows = []
        for z, r0, r1, hw in ((.115, .1, .285, .052), (.12, .1, .29, .055), (.2, .1, .272, .05), (.35, .1, .235, .043), (.5, .1, .222, .041), (.62, .1, .235, .044), (.69, .1, .26, .048), (.7, .1, .255, .046)):
            rows.append([[*(d * r + s * k), z] for r, k in ((r0, -hw), (r1 - .012, -hw), (r1, -hw + .012), (r1 + .004, 0), (r1, hw - .012), (r1 - .012, hw), (r0, hw))])
        grid(b, np.transpose(np.array(rows), (1, 0, 2)), w, split())
    for z, r in ((.33, .195), (.6, .19)):  # iron or oak chocks between the ribs
        for i in range(8): t = i * PI / 4 + .1 + PI / 8; box(b, (math.cos(t) * r, math.sin(t) * r, z), (.05, .1, .05), w, (0, 0, t))
    lathe(b, (0, 0, 0), [(.2, .69), (.315, .69), (.33, .7), (.33, .775)], top, n=n, bump=split(0)); lathe(b, (0, 0, 0), [(.33, .865), (.33, .94), (.315, .955), (.29, .962), (.1, .97), (.08, .968), (.075, .955), (.001, .955)], top, n=n, bump=split(0)); lathe(b, (0, 0, 0), [(.255, .77), (.255, .87)], aged('#1b1712'), n=24)
    for i in range(10):  # the head between the square holes
        t = i * 2 * PI / 10; a = np.linspace(t - .19, t + .19, 6); ring_ = lambda r, z: np.stack([np.cos(a) * r, np.sin(a) * r, np.full(6, z)], -1); grid(b, np.stack([ring_(.25, .775), ring_(.33, .775), ring_(.33, .82), ring_(.33, .865), ring_(.25, .865)], 1), top, split(0))
        for e in (-.19, .19): c1, s1 = math.cos(t + e), math.sin(t + e); grid(b, [[[c1 * r, s1 * r, z] for z in (.772, .868)] for r in (.2, .331)], aged('#3a2e22'))
    for z in (.705, .945): ring(b, (0, 0, z), .3305, .007, ir, n=n, m=6)
    t = PI / 5; d = np.array([math.cos(t), math.sin(t)]); box(b, (*(d * .4), .82), (.42, .05, .05), grained('#8a6c49', 0, '#6a7046', .3), (0, 0, t), bump=split(0))  # the stump of one bar
    return thing(b, 'capstan', rough=.88)


def blade(b, turn, R, hub, wide, pitch, paint, thick=.012, bend=0., cut=None, n=26, m=15):
    """One propeller blade. wide: [(how far out 0 to 1, half its width), ...]. The shaft lies along y."""
    s = np.linspace(0, 1, n)[:, None]; c = np.linspace(-1, 1, m)[None]; r = hub * .8 + (R - hub * .8) * s; w = curve(wide, s[:, 0])[:, None]; th = c * w / np.maximum(r, hub) * 1.; y = c * w * pitch * hub * 2.2 / np.maximum(r, hub * 1.2) * 1.4 + bend * s * s
    if cut: r = np.minimum(r, cut(th, s))
    flat = np.maximum(1 - np.abs(c)**2.4, 0)**.5 * thick * (1.25 - s) + .0015; out = []
    for sg in (1, -1): a = th + turn; out.append(np.stack([np.cos(a) * r, np.broadcast_to(y + sg * flat, a.shape), np.sin(a) * r], -1))
    return grid(b, np.concatenate([out[0], out[1][:, ::-1], out[0][:, :1]], 1), paint, crust(30))


@life('ships-propeller', 'z')
def _():
    # The iron propeller of a cargo steamer, 3 m across, with four broad blades on a heavy hub and the broken end of its shaft.
    b = Body(); r = aged('#614534', ('#3a2d27', .5, 7), ('#85604a', .35, 13), ('#877d68', .35, 9), ('#7a5660', .25, 11), dark=.5)
    W = [(0, .055), (.15, .075), (.35, .125), (.55, .158), (.72, .16), (.86, .13), (.95, .08), (1, .012)]
    for i in range(4): blade(b, PI / 4 + i * PI / 2 + .07, .5, .085, W, .75, r, cut=(lambda th, s: np.where((th > .12) & (s > .74), .41 + .02 * np.sin(th * 60), 9)) if i == 1 else None)
    lathe(b, (0, 0, 0), [(.001, .2), (.02, .197), (.04, .18), (.052, .15), (.056, .125), (.075, .12), (.088, .08), (.092, 0), (.09, -.08), (.086, -.115), (.06, -.12), (.045, -.125)], r, (-PI / 2, 0, 0), n=26, bump=crust()); rod(b, (0, -.36, 0), (0, -.11, 0), .042, r, n=18, bump=crust()); lathe(b, (0, -.26, 0), [(.04, -.02), (.075, -.018), (.075, .018), (.04, .02)], r, (-PI / 2, 0, 0), n=22)
    return thing(b, 'ships-propeller', rough=.92)


@life('ships-boiler', 'y')
def _():
    # The boiler of a steam trawler: a riveted iron drum with two furnace mouths, rows of smoke tubes above them, and manholes. Weed on top, barnacles below.
    b = Body(); R = .485; ir = rust(4); wet = lambda p: sstep(.12, .4, p[..., 2] + .16 * (fbm(p, 7, 3) - .5))
    def iron(p, *_):
        c = ir(p); c = mix(c, hexc('#8d8773') * (.7 + .6 * fbm(p, 70, 4))[..., None], sstep(.46, .62, fbm(p, 6, 31)) * (1 - wet(p)) * .8); return mix(c, hexc('#4d4c2c') * (.6 + .8 * fbm(p, 30, 9))[..., None], wet(p) * sstep(.36, .52, fbm(p, 9, 19)))
    a_ = lambda p: np.arctan2(p[..., 2], p[..., 0])
    def rivets(p, *_):
        h = fbm(p, 40, 3) * .5
        for y in (-.44, -.41, -.02, .02, .41, .44): d = np.hypot((p[..., 1] - y), (((a_(p) * 70 / (2 * PI)) % 1) - .5) * 2 * PI * R / 70); h = np.maximum(h, 1.6 * np.clip(1 - d / .013, 0, 1)**.5)
        return h
    a = np.linspace(0, 2 * PI, 61); prof = [(R - .03, -.5), (R, -.488), (R, -.4), (R + .008, -.396), (R + .008, -.03), (R + .008, .03), (R, .034), (R, .4), (R, .488), (R - .03, .5), (R - .035, .47)]
    g = np.random.default_rng(1); grid(b, np.stack([np.stack([np.cos(a) * r, np.full(61, y), np.sin(a) * r], -1) for r, y in prof], 1), iron, rivets, share=.6)
    fur = [(-.2, -.13), (.2, -.13)]
    def plate(p, *_):
        c = iron(p); x, z = p[..., 0], p[..., 2]; u, v = x / .048, z / .048; k = np.hypot(u - np.round(u), v - np.round(v)); on = (z > .12) & (z < .345) & (np.abs(x) > .045) & (np.abs(x) < .31) & (np.hypot(x, z) < .42); c = np.where((on & (k < .33))[..., None], np.array([.03, .025, .02]), c); return np.where((on & (k > .33) & (k < .43))[..., None], c * 1.35, c)
    def holes(p, *_): x, z = p[..., 0], p[..., 2]; u, v = x / .048, z / .048; k = np.hypot(u - np.round(u), v - np.round(v)); on = (z > .12) & (z < .345) & (np.abs(x) > .045) & (np.abs(x) < .31) & (np.hypot(x, z) < .42); return np.where(on & (k < .36), 0., .6 + fbm(p, 40, 3) * .3)
    disc(b, (0, .471, 0), R - .033, (-PI / 2, 0, 0), plate, holes, n=33); b.hard.parts[-1]['share'] = .3; lathe(b, (0, 0, 0), [(.001, -.475), (.15, -.474), (.3, -.472), (R - .035, -.47), (R - .03, -.5)], iron, (-PI / 2, 0, 0), n=49, bump=crust())
    black = lambda p, u, v: mix(iron(p), np.array([.02, .018, .015]), sstep(.55, .72, v))
    for x, z in fur: lathe(b, (x, 0, z), [(.135, .474), (.142, .49), (.142, .505), (.122, .507), (.115, .5), (.112, .4785), (.06, .478), (.001, .478)], black, (-PI / 2, 0, 0), n=30)
    def hatch(x, z, w, h, y=.476, s=1):
        k = np.linspace(0, 2 * PI, 25); grid(b, np.stack([np.stack([x + np.cos(k) * w * q, np.full(25, y + s * d), z + np.sin(k) * h * q], -1) for q, d in ((1, 0), (1, .016), (.75, .018), (.7, .008), (.001, .008))], 1), iron, crust()); rod(b, (x, y, z), (x, y + s * .032, z), .012, ir, n=8); box(b, (x, y + s * .02, z), (w * 1.7, .012, .022), ir)
    hatch(0, -.36, .06, .04); hatch(0, -.02, .045, .06); hatch(0, .41, .05, .03)
    for x, z in ((-.25, .0), (.25, .0), (0, .08), (0, -.2)): hatch(x, z, .09, .05, -.476, -1)
    k = np.linspace(0, 2 * PI, 22); lathe(b, (0, .02, R - .02), [(.1, 0), (.1, .06), (.13, .065), (.13, .08), (.085, .083), (.08, .07), (.075, -.02), (.001, -.02)], black, n=26); rod(b, (.1, -.25, R - .02), (.1, -.25, R + .05), .03, ir, n=14)
    for i in range(46):  # weed on top
        t = PI / 2 + g.normal() * .55; y = g.uniform(-.47, .47); q = np.array([math.cos(t) * R, y, math.sin(t) * R]); o = np.array([math.cos(t), g.uniform(-.5, .5), math.sin(t) * .25]); side = np.array([-math.sin(t) * .3, 1, 0]) * .018; L = g.uniform(.06, .13); e = q + o / np.linalg.norm(o) * L + [math.copysign(.05, math.cos(t)), 0, -.01]
        b.hard.tube([q, (q + e) / 2 + [0, 0, .02], e], [(0, .005), (.45, .013), (.8, .01), (1, .001)], aged(g.choice(['#565428', '#64552a', '#475127']), ('#7a6c3a', .4, 40)), nu=5, nv=7, flat=.3)
    return thing(b, 'ships-boiler', rough=.9)


# --- brass, glass and instruments -----------------------------------------------------------------------
@life('porthole', 'x')
def _():
    # A brass scuttle from a cabin, 45 cm across: a flat ring with bolt holes, and its glass in a hinged frame that has swung open.
    b = Body(); g = aged('#6f6844', ('#5b7a6b', .6, 9), ('#8a9f90', .4, 15), ('#4a3a22', .3, 10)); R = .5
    hole = lambda p, u, v: np.where((np.hypot(np.hypot(p[..., 0], p[..., 1]) - .44, (((np.arctan2(p[..., 1], p[..., 0]) * 8 / (2 * PI)) % 1) - .5) * 2 * PI * .44 / 8) < .016)[..., None], np.array([.03, .04, .035]), g(p))
    lathe(b, (0, 0, 0), [(.355, 0), (.5, 0), (.5, .022), (.49, .03), (.385, .032), (.375, .06), (.36, .062), (.355, .05), (.355, 0)], hole, n=56, bump=crust(40, .3))
    H = np.array([0, .43, .06]); T = turned(math.radians(-128), 0, 0); L = lambda q: (np.array(q, float) @ T.T) + H  # the frame, turned about its hinge
    m = len(b.hard.parts); c = (0, -.43, 0); lathe(b, c, [(.285, .0), (.345, 0), (.355, .01), (.355, .032), (.34, .04), (.3, .042), (.29, .03), (.285, .03)], g, n=48, bump=crust(40, .3))
    glass = lambda p, u, v: mix(np.broadcast_to(hexc('#9fc4b8'), p.shape) * (.75 + .4 * fbm(p, 12, 2))[..., None], hexc('#7a8a62'), sstep(.5, .68, fbm(p, 7, 8)) * .7)
    disc(b, np.array(c) + [0, 0, .025], .29, (0, 0, 0), glass); disc(b, np.array(c) + [0, 0, .011], .29, (PI, 0, 0), glass)
    for x in (-.3, .3): pass
    for t in (-PI / 2 - .55, -PI / 2 + .55): q = np.array([math.cos(t) * .37, -.43 + math.sin(t) * .37, .02]); box(b, q, (.06, .06, .03), g, (0, 0, t))
    for x in (-.055, .055): box(b, (x, -.05, .02), (.035, .1, .03), g)
    for part in b.hard.parts[m:]: part['P'] = part['P'] @ T.T + H
    rod(b, H - [.1, 0, 0], H + [.1, 0, 0], .014, g, n=12); 
    for x in (0,): box(b, (x, .43, .04), (.06, .05, .05), g)
    for t in (-PI / 2 - .55, -PI / 2 + .55):  # the two screws that held it shut, with wing nuts
        q = np.array([math.cos(t) * .41, math.sin(t) * .41, .03]); d = np.array([math.cos(t) * .5, math.sin(t) * .5, .85]); d /= np.linalg.norm(d); rod(b, q, q + d * .13, .011, g, n=10); e = q + d * .095; s = np.array([-math.sin(t), math.cos(t), 0]); spin(b, e - s * .05, e + s * .05, [(0, .001), (.1, .014), (.3, .012), (.42, .02), (.58, .02), (.7, .012), (.9, .014), (1, .001)], g, n=10)
    return thing(b, 'porthole', rough=.6, bump=.7)


@life('oil-lantern', 'z')
def _():
    # A copper ship's lantern with a ribbed glass, a wire guard, a stepped chimney and a carrying handle, on its round oil tank.
    b = Body(); g = aged('#7a5a35', ('#587668', .6, 8), ('#889d8d', .4, 14), ('#3b3226', .3, 9)); n = 40
    lathe(b, (0, 0, 0), [(.001, 0), (.2, 0), (.212, .008), (.212, .02), (.2, .026), (.198, .14), (.205, .146), (.205, .16), (.185, .17), (.12, .2), (.12, .2)], g, n=n, bump=crust(40, .3)); lathe(b, (.15, 0, .16), [(.001, .05), (.022, .05), (.026, .045), (.026, 0)], g, n=12)
    lens = lambda p, u, v: mix(np.broadcast_to(hexc('#b9d3c4'), p.shape) * (.72 + .3 * np.abs(np.sin(p[..., 2] * 150)))[..., None], hexc('#5f6f4e'), sstep(.5, .7, fbm(p, 8, 5)) * .75 + .25 * (1 - sstep(.24, .3, p[..., 2])))
    z = np.linspace(.2, .52, 27); lathe(b, (0, 0, 0), [(.15 + .035 * math.sin((k - .2) / .32 * PI)**.7 + .006 * (i % 2), k) for i, k in enumerate(z)], lens, n=n)
    for z0, r0 in ((.2, .165), (.52, .165)): lathe(b, (0, 0, z0), [(.13, -.012), (r0 + .012, -.012), (r0 + .016, 0), (r0 + .012, .012), (.13, .012)], g, n=n)
    for i in range(6): t = i * PI / 3 + .3; b.hard.tube([(math.cos(t) * .176, math.sin(t) * .176, .2), (math.cos(t) * .203, math.sin(t) * .203, .28), (math.cos(t) * .206, math.sin(t) * .206, .36), (math.cos(t) * .203, math.sin(t) * .203, .44), (math.cos(t) * .176, math.sin(t) * .176, .52)], [(0, .0065), (1, .0065)], g, nu=7, nv=14)
    for z0 in (.3, .42): ring(b, (0, 0, z0), .206, .0055, g, n=n, m=6)
    lathe(b, (0, 0, 0), [(.17, .53), (.175, .54), (.15, .58), (.105, .62), (.1, .625), (.1, .7), (.135, .705), (.14, .715), (.135, .725), (.09, .75), (.085, .755), (.085, .79), (.11, .795), (.112, .805), (.07, .84), (.03, .855), (.001, .857)], g, n=n, bump=crust(40, .3))
    for i in range(12): t = i * PI / 6; box(b, (math.cos(t) * .101, math.sin(t) * .101, .662), (.004, .018, .045), aged('#17150f'), (0, 0, t))
    for sg in (1, -1): rod(b, (sg * .14, 0, .57), (sg * .2, 0, .57), .012, g, n=10)
    b.hard.tube([(.19, 0, .57), (.215, .03, .72), (.17, .07, .9), (.06, .09, .985), (-.06, .09, .985), (-.17, .07, .9), (-.215, .03, .72), (-.19, 0, .57)], [(0, .0085), (1, .0085)], g, nu=8, nv=50); spin(b, (-.075, .09, .985), (.075, .09, .985), [(0, .012), (.1, .018), (.5, .021), (.9, .018), (1, .012)], grained('#5f4a33', 0), n=12)
    g2 = np.random.default_rng(8)
    for i in range(9): t = g2.uniform(0, 2 * PI); z0 = g2.choice([.05, .1, .15, .55]); r = g2.uniform(.008, .018); b.ball((math.cos(t) * .195, math.sin(t) * .195, z0), (r, r, r * .8))
    return thing(b, 'oil-lantern', rough=.55, bump=.7, paint=lambda p, n: aged('#c9c2a8', ('#9c9478', .4, 40))(p), relief=crust(70))


@life('sextant', 'x')
def _():
    # A brass sextant lying on its face: a frame shaped like a slice of a cake, a curved scale, a swinging arm, two mirrors, coloured shades and a small telescope.
    b = Body(); g = aged('#756b46', ('#5b796b', .55, 7), ('#90a393', .35, 13), ('#3f3323', .3, 9)); C = np.array([0, .38, .05]); a0, a1 = -PI / 2 - .56, -PI / 2 + .56; P = lambda r, a, z=.05: np.array([C[0] + math.cos(a) * r, C[1] + math.sin(a) * r, z]); scale = aged('#8b8a74', ('#66806f', .4, 9))
    a = np.linspace(a0 - .04, a1 + .04, 40)
    def limb(p, u, v): r = np.hypot(p[..., 0] - C[0], p[..., 1] - C[1]); t = np.arctan2(p[..., 1] - C[1], p[..., 0] - C[0]); k = (np.abs((t * 75) % 1 - .5) < .14) & (r > .765) & (r < np.where((np.floor(t * 75) % 5) == 0, .8, .785)); return np.where(k[..., None], np.array([.07, .08, .06]), np.where((r > .755)[..., None] & (p[..., 2:] > .06), scale(p), g(p)))
    sec = [(.74, .035), (.82, .035), (.825, .04), (.825, .06), (.82, .066), (.74, .066), (.735, .06), (.735, .04), (.74, .035)]; grid(b, np.stack([np.stack([C[0] + np.cos(a) * r, C[1] + np.sin(a) * r, np.full(40, z)], -1) for r, z in sec], 1), limb, crust(40, .3))
    for e in (a[0], a[-1]): grid(b, [[[*P(r, e)[:2], z] for z in (.035, .066)] for r in (.735, .825)], g)
    bar = lambda p, q, w=.028, h=.026, paint=g: box(b, (np.array(p) + q) / 2, (np.linalg.norm(np.array(q) - p), w, h), paint, (0, 0, math.atan2(q[1] - p[1], q[0] - p[0])))
    for e in (a0 + .02, a1 - .02): bar(P(.02, e), P(.75, e))
    bar(P(.33, a0 + .02), P(.33, a1 - .02), .022); bar(P(.55, a0 + .02), P(.55, a1 - .02), .022); bar(P(.33, a0 + .02), P(.745, -PI / 2), .02); bar(P(.33, a1 - .02), P(.745, -PI / 2), .02)
    lathe(b, C, [(.001, -.03), (.06, -.03), (.065, -.02), (.065, .02), (.055, .03), (.001, .032)], g, n=26)
    t = -PI / 2 + .22; bar(P(-.03, t, .088), P(.84, t, .088), .036, .012); box(b, P(.79, t, .092), (.09, .1, .016), scale, (0, 0, t)); rod(b, P(.85, t, .09), P(.93, t, .09), .02, g, n=12); ring(b, P(.72, t, .135), .032, .006, g, n=20, m=6); rod(b, P(.72, t, .095), P(.72, t, .13), .006, g, n=6)
    mirror = aged('#8fa6a2', ('#3b4540', .5, 14), ('#6f8f7f', .3, 20)); 
    for q, s, w in ((P(0, 0, .15), t + .35, .1), (P(.36, a1 - .02, .14), 2.35, .075)): box(b, q, (w, .012, .1), mirror, (0, 0, s)); box(b, q - np.array([-math.sin(s), math.cos(s), 0]) * .01, (w + .02, .012, .115), g, (0, 0, s)); box(b, q - [0, 0, .055], (w, .04, .016), g, (0, 0, s))
    for i, col in enumerate(('#6b2f22', '#2f4a2c', '#4a3420')): q = P(.2, a1 - .02, .13) + np.array([.03 + .016 * i, .008 * i, 0]); s = a1 + .1 * i; box(b, q, (.07, .006, .075), g, (0, 0, s)); box(b, q, (.052, .0085, .056), aged(col, ('#6f8f7f', .3, 20)), (0, 0, s))
    q0 = P(.42, a0 + .02, .15); d = np.array([math.cos(.62), math.sin(.62), 0]); spin(b, q0 - d * .16, q0 + d * .16, [(0, .001), (.01, .028), (.1, .03), (.12, .022), (.45, .022), (.5, .029), (.62, .029), (.95, .034), (.99, .034), (1, .026), (.985, .001)], g, n=20); ring(b, q0, .032, .008, g, (PI / 2, 0, .62 + PI / 2), n=22, m=8); rod(b, q0 - [0, 0, .1], q0 - [0, 0, .03], .012, g, n=8)
    spin(b, (-.1, -.03, .0), (.12, -.03, .0), [(0, .001), (.03, .016), (.3, .022), (.7, .022), (.97, .016), (1, .001)], grained('#4a3626', 0), n=12)  # the wooden handle under it
    return thing(b, 'sextant', rough=.55, bump=.6)


@life('astrolabe', 'y')
def _():
    # A mariner's astrolabe of about 1600: a heavy cast brass wheel, open so that the wind blew through it, with a turning sight and a ring to hang it by.
    b = Body(); g = aged('#6f6340', ('#587668', .55, 6), ('#8fa292', .35, 12), ('#40342a', .35, 8), ('#b3a57d', .25, 10)); c = np.array([0, -.07, .04]); R = .43; h = .036
    def limb(p, u, v): x, y = p[..., 0], p[..., 1] - c[1]; r, t = np.hypot(x, y), np.arctan2(y, x); k = (np.abs((t * 180 / PI / 5) % 1 - .5) < .06) & (r > .375) & (r < np.where(np.round(t * 180 / PI / 5) % 2 == 0, .42, .4)) & (y > -.05) & (p[..., 2] > .06); return np.where((k | ((np.abs(r - .375) < .003) & (p[..., 2] > .06)))[..., None], np.array([.1, .11, .08]), g(p))
    a = np.linspace(0, 2 * PI, 73); sec = [(.335, -h), (R - .006, -h), (R, -h + .006), (R, h - .006), (R - .006, h), (.335, h), (.33, h - .006), (.33, -h + .006), (.335, -h)]; grid(b, np.stack([np.stack([np.cos(a) * r, c[1] + np.sin(a) * r, np.full(73, c[2] + z)], -1) for r, z in sec], 1), limb, crust(26, .3))
    box(b, c, (.1, .7, .068), g, bump=crust(26, .3)); box(b, c, (.7, .1, .068), g, bump=crust(26, .3)); lathe(b, c, [(.001, -h), (.1, -h), (.1, h), (.001, h)], g, n=30)
    k = np.linspace(-PI + .55, -.55, 20); grid(b, np.stack([np.stack([np.cos(k) * .34, c[1] + np.sin(k) * .34, np.full(20, .04 + z)], -1) for z in (-h, h)] + [np.stack([np.cos(k) * .34, np.full(20, c[1] - .34 * math.sin(.55)), np.full(20, .04 + z)], -1) for z in (h, -h)] + [np.stack([np.cos(k) * .34, c[1] + np.sin(k) * .34, np.full(20, .04 - h)], -1)], 1), g, crust(26, .3))  # the ballast at its foot
    t = .62; d = np.array([math.cos(t), math.sin(t), 0]); s = np.array([-d[1], d[0], 0]); e = [(-.41, .008), (-.38, .03), (-.12, .034), (-.07, .06), (.07, .06), (.12, .034), (.38, .03), (.41, .008)]; top = .092
    grid(b, np.stack([np.stack([c * [1, 1, 0] + d * x + s * w * k_ + np.array([0, 0, z]) for x, w in e]) for k_, z in ((1, top - .014), (1, top), (0, top + .002), (-1, top), (-1, top - .014))]), g, crust(26, .3)); 
    for x in (-.21, .21): box(b, c * [1, 1, 0] + d * x + [0, 0, top + .045], (.014, .085, .09), g, (0, 0, t))
    lathe(b, c * [1, 1, 0] + [0, 0, top], [(.036, 0), (.034, .02), (.02, .032), (.001, .034)], g, n=20); box(b, c * [1, 1, 0] + [0, 0, top + .02], (.1, .018, .012), g, (0, 0, t + 1.2))
    box(b, (0, .385, .04), (.09, .07, .05), g, taper=(.9, 1)); ring(b, (0, .445, .045), .048, .012, g, (.16, 0, 0), n=26, m=8)
    return thing(b, 'astrolabe', rough=.62, bump=.8)


@life('ships-compass', 'x')
def _():
    # A ship's compass in a square wooden box: a brass bowl that hangs level in a ring, with a paper card under its glass. The lid has gone.
    b = Body(); w = grained('#6b4a30', 0, '#6b7050', .25); wy = grained('#664630', 1, '#6b7050', .25); g = aged('#746845', ('#5b796b', .5, 7), ('#8fa292', .3, 13), ('#40342a', .3, 9)); H = .56; W = .5
    for sg in (1, -1): board(b, (0, sg * (W - .025), H / 2), (1, .05, H), w, bump=split(0)); board(b, (sg * (W - .025), 0, H / 2), (.05, .9, H), wy, bump=split(1))
    board(b, (0, 0, .025), (.94, .94, .05), wy)
    for sx in (1, -1):
        for sy in (1, -1):
            for z in (.08, .48): board(b, (sx * .478, sy * .478, z), (.055, .055, .05), g)
    c = np.array([0, 0, .43]); ring(b, c, .425, .016, g, n=52, m=8)
    for sg in (1, -1): rod(b, c + [sg * .42, 0, 0], c + [sg * .47, 0, 0], .016, g, n=8); rod(b, c + [0, sg * .385, 0], c + [0, sg * .43, 0], .014, g, n=8)
    T = turned(.09, -.05, .5)
    lathe(b, c, [(.001, -.3), (.14, -.29), (.27, -.22), (.35, -.1), (.375, .0), (.375, .035), (.39, .037), (.392, .055), (.38, .062), (.352, .062), (.345, .05), (.342, .02)], g, (.09, -.05, .5), n=46, bump=crust(40, .3))
    def card(p, u, v):
        q = (p - c) @ T; x, y = q[..., 0], q[..., 1]; r = np.hypot(x, y) / .33; t = np.arctan2(x, y); base = mix(np.broadcast_to(hexc('#cfc6a4'), p.shape), hexc('#8d8a5f'), sstep(.42, .7, fbm(p, 8, 3)) * .8); ink = np.zeros(r.shape); blue = np.zeros(r.shape)
        for n, ph, L, wd in ((4, 0, .74, .2), (4, PI / 4, .6, .16), (8, PI / 8, .46, .09)):
            k = ((t - ph) / (2 * PI / n) + .5) % 1 - .5; f = np.abs(k) * 2 * PI / n; m = f * r < wd * r * np.clip(1 - r / L, 0, 1) * 1.6; ink = np.where(m & (k > 0), 1, ink); blue = np.where(m & (k <= 0), 1, blue)
        tick = (r > .84) & (r < np.where(np.round(t / (PI / 16)) % 2 == 0, .95, .9)) & (np.abs((t / (PI / 32) + .5) % 1 - .5) < .1); line = np.minimum(np.minimum(np.abs(r - .82), np.abs(r - .96)), np.abs(r - .78)) < .006
        fleur = (np.hypot(x / .33, (y / .33 - .72) * .7) < .05) | (np.hypot(np.abs(x) / .33 - .055, y / .33 - .68) < .035); ink = np.maximum(ink, tick | line | fleur); c_ = mix(base, hexc('#2b2a22'), ink * .85); c_ = mix(c_, hexc('#46646a'), blue * .8); return mix(c_, hexc('#7d9a86'), .16 + .5 * sstep(.55, .72, fbm(p, 6, 9)))
    disc(b, c + np.array([0, 0, .032]) @ T.T, .343, T, card, n=25); b.hard.parts[-1]['share'] = .3
    rod(b, (-.505, -.12, .33), (-.505, .12, .33), .012, g, n=8)
    return thing(b, 'ships-compass', rough=.5, bump=.6)


@life('spyglass')
def _():
    # A naval telescope of the late 1700s, 80 cm long when drawn out: a wooden barrel with brass ends, and two brass draw tubes.
    b = Body(); g = aged('#766c47', ('#5b7a6b', .5, 7), ('#90a393', .3, 13), ('#453725', .3, 9)); w = grained('#6a4128', 1, '#74745a', .2, '#33231a'); z = .045
    L = lambda q, paint, n=30, bump=None: lathe(b, (0, 0, z), q, paint, (-PI / 2, 0, 0), n=n, bump=bump)
    glass = lambda p, u, v: mix(g(p, u, v), hexc('#3b4d4a') * (.7 + .5 * fbm(p, 20, 4))[..., None], sstep(.8, .82, v)); C = crust(40, .3)
    L([(.0385, .3), (.042, .302), (.042, .335), (.0405, .34), (.0405, .44), (.044, .443), (.0445, .49), (.043, .5), (.037, .5), (.0355, .49), (.0355, .472), (.001, .474)], glass, bump=C); L([(.034, .0), (.0385, .3)], w, bump=split(1)); L([(.03, -.03), (.0365, -.028), (.0375, -.01), (.0365, .005), (.034, .008)], g, bump=C)
    L([(.0255, -.235), (.0295, -.232), (.0305, -.215), (.0285, -.205), (.0265, -.2), (.0265, -.028)], g, bump=C); L([(.02, -.43), (.0225, -.427), (.0225, -.41), (.021, -.4), (.021, -.234)], g, bump=C); L([(.001, -.488), (.007, -.49), (.008, -.5), (.024, -.498), (.027, -.49), (.027, -.475), (.0235, -.45), (.0225, -.428)], lambda p, u, v: mix(g(p, u, v), np.array([.03, .04, .04]), 1 - sstep(.1, .2, v)), bump=C)
    for i, (y, a, r) in enumerate([(.38, 1.2, .014), (.4, 1.7, .01), (.12, .8, .012), (-.1, 1.9, .009), (-.33, 1.4, .009)]): q = np.interp(y, [-.4, -.1, 0, .4], [.021, .0265, .034, .04]); b.ball((math.cos(a) * q, y, z + math.sin(a) * q), (r, r * 1.2, r * .5))
    return thing(b, 'spyglass', rough=.5, bump=.6, paint=lambda p, n: aged('#c4bda0', ('#a77a6c', .4, 50))(p), relief=crust(70), voxel=.003)


@life('copper-diving-helmet', 'z')
def _():
    # A hard hat diver's helmet of tinned copper, 50 cm high, on its breastplate: twelve bolts, a round front window, two barred side windows and one above.
    b = Body(); g = aged('#8c5a38', ('#5a786a', .6, 6), ('#8a9f90', .4, 12), ('#4a3426', .35, 8)); br = aged('#746b48', ('#647f70', .5, 8), ('#40342a', .3, 10)); dark = aged('#16201f', ('#4a5f58', .4, 12)); C = np.array([0, 0, .64])
    lathe(b, (0, 0, 0), [(.27, .33), (.285, .36), (.29, .4), (.285, .43), (.3, .5), (.318, .6), (.318, .7), (.295, .8), (.24, .89), (.15, .955), (.07, .978), (.001, .982)], g, n=52, bump=crust(30, .25), smooth=0)
    lathe(b, (0, 0, 0), [(.26, .3), (.305, .3), (.315, .31), (.315, .345), (.305, .355), (.27, .357)], br, n=46); lathe(b, (0, 0, 0), [(.27, .356), (.3, .358), (.305, .37), (.3, .385), (.28, .39)], br, n=46)
    a = np.linspace(0, 2 * PI, 61); rim = lambda t: np.stack([np.cos(a) * (.27 + (.445 - .27) * t**.8), np.sin(a) * (.27 + (.33 - .27) * t**.8), .31 - .1 * t**1.6 - (.17 * t**2.4) * np.abs(np.sin(a))**1.5], -1)
    grid(b, np.stack([rim(t) for t in np.linspace(0, 1, 9)], 1), g, crust(30, .25)); E = rim(1); up = np.array([0, 0, 1.]); o = np.stack([np.cos(a), np.sin(a), 0 * a], -1)
    grid(b, np.stack([E + o * k + up * h for k, h in ((-.045, .03), (-.045, .045), (0, .02), (.012, .0), (.0, -.02), (-.01, -.02))], 1), br)
    for i in range(12): t = i * PI / 6 + PI / 12; k = int(round(t / (2 * PI) * 60)) % 60; q = E[k] - o[k] * .024 + up * .028; rod(b, q, q + up * .05, .0095, br, n=8); box(b, q + up * .024, (.034, .034, .016), br, (0, 0, t)); box(b, q + up * .046, (.05, .011, .02), br, (0, 0, t + .7 * i))
    def window(d, R, r, bars=True, tip=0):
        d = np.array(d, float); d /= np.linalg.norm(d); x = np.cross(d, up) if abs(d[2]) < .9 else np.array([1., 0, 0]); x /= np.linalg.norm(x); y = np.cross(x, d); y = y if y[2] >= 0 else -y; k = np.linspace(0, 2 * PI, 33)[:, None]; circle = lambda q, h: C + d * (R + h) + (np.cos(k) * x + np.sin(k) * y) * q
        grid(b, np.stack([circle(q, h) for q, h in ((r * 1.22, -.07), (r * 1.22, .015), (r * 1.16, .03), (r * 1.02, .032), (r, .024), (r, .005))], 1), br, crust(40, .2)); grid(b, np.stack([circle(q, .009) for q in (r * 1.01, r * .5, .0005)], 1), dark)
        if bars:
            for i in (-1, 0, 1): e = math.sqrt(1 - (i * .5)**2) * r * 1.08; m = C + d * (R + .03) + x * i * r * .5; b.hard.tube([m - y * e - d * .01, m - y * e * .6 + d * .018, m + d * .026, m + y * e * .6 + d * .018, m + y * e - d * .01], [(0, .008), (1, .008)], br, nu=7, nv=14)
            e = r * 1.08; m = C + d * (R + .036); b.hard.tube([m - x * e - d * .015, m - x * e * .6 + d * .014, m + d * .022, m + x * e * .6 + d * .014, m + x * e - d * .015], [(0, .008), (1, .008)], br, nu=7, nv=14)
        return x, y
    window((0, 1, -.02), .318, .115, False)
    for i in range(4): t = i * PI / 2 + .5; q = C + np.array([math.cos(t) * .148, .335, math.sin(t) * .148 - .006]); rod(b, q, q + [0, .03, 0], .013, br, n=8)
    for sg in (1, -1): window((sg * 1, .18, .02), .312, .088)
    window((0, .62, .8), .325, .07)
    rod(b, (-.1, -.29, .72), (-.16, -.42, .68), .036, br, n=14); rod(b, (-.15, -.4, .683), (-.175, -.455, .67), .045, br, n=8); rod(b, (.12, -.28, .74), (.17, -.4, .72), .03, br, n=14); rod(b, (.27, .1, .47), (.36, .15, .46), .032, br, n=14); lathe(b, (.355, .147, .46), [(.001, 0), (.05, 0), (.055, .01), (.055, .025), (.045, .035), (.001, .037)], br, (0, PI / 2, .4), n=18)
    for sg in (1, -1): b.hard.tube([(sg * .11, .27, .85), (sg * .125, .32, .87), (sg * .16, .3, .86), (sg * .165, .24, .85)], [(0, .01), (1, .01)], br, nu=7, nv=14)
    return thing(b, 'copper-diving-helmet', rough=.5, bump=.8)


# --- treasure, pots and stone ---------------------------------------------------------------------------
def coin(b, c, r, turn, k=0, paint=None, thick=.1, n=15):
    """One struck gold coin with a cross in a ring of dots. k: its number, for its own worn shape."""
    g = np.random.default_rng(k + 50); T = turned(*turn); c = np.array(c, float); wob = 1 + .035 * np.sin(np.linspace(0, 2 * PI, n) * 2 + g.uniform(0, 6)) + .02 * np.sin(np.linspace(0, 2 * PI, n) * 3 + g.uniform(0, 6)); wob[-1] = wob[0]; a = np.linspace(0, 2 * PI, n); G, S_, D = hexc('#d9a62e'), hexc('#f0cd62'), hexc('#7a5312')
    def face(p):
        q = (p - c) @ T / r; x, y = q[..., 0], q[..., 1]; R = np.hypot(x, y); t = np.arctan2(y, x); m = (np.minimum(np.abs(x), np.abs(y)) < .09) & (R < .62); m |= np.abs(R - .66) < .035; m |= (np.abs(R - .82) < .06) & ((t * 24 / (2 * PI)) % 1 < .55); m |= (np.hypot(np.abs(x) - .3, np.abs(y) - .3) < .12) & (np.sin(x * 40) * np.sin(y * 40) > -.3); return m * 1., R
    def gold(p, u, v): m, R = face(p); return mix(mix(np.broadcast_to(G, p.shape) * (.8 + .4 * fbm(p, 30, k))[..., None], D, .35 * (1 - m) * (R < .95) + .5 * sstep(.52, .66, fbm(p, 9, 3))), S_, m * .7)
    P = np.stack([np.stack([np.cos(a) * wob * q * r, np.sin(a) * wob * q * r, np.full(n, h * r)], -1) for q, h in ((.001, -thick / 2), (.96, -thick / 2), (1, 0), (.96, thick / 2), (.001, thick / 2))], 1); return grid(b, P @ T.T + c, paint or gold, lambda p, *_: face(p)[0] * .8 + fbm(p, 60, 2) * .2)


def heap(b, n, R, r, high, seed, at=(0, 0, 0), first=0, nn=15, deep=1.):
    """Coins that lie in a low heap: each on the slope under it."""
    g = np.random.default_rng(seed); at = np.array(at, float)
    for i in range(n):
        q = R * math.sqrt(g.random()) * (1 if i < n * .8 or deep < 1 else 1.35); t = g.uniform(0, 2 * PI); h = high * max(0, 1 - (q / R)**2)**.9; z = h * g.uniform(.75, 1.05) + r * .07; tip = min(.9, 1.5 * high * q / R / R) + g.uniform(-.16, .16)
        coin(b, at + [math.cos(t) * q, math.sin(t) * q * deep, z], r * g.uniform(.86, 1.05), (tip * -math.sin(t), tip * math.cos(t), 0) if h > .004 else (g.uniform(-.09, .09), g.uniform(-.09, .09), 0), first + i, n=nn)


@life('gold-coins', 'x')
def _():
    # About seventy hand-struck gold coins of the 1600s in a low heap on the sand, each about 3.5 cm wide.
    b = Body(); heap(b, 96, .3, .055, .13, 3, nn=11); disc(b, (0, 0, -.004), .27, (0, 0, 0), aged('#8a6c2c', ('#c4982f', .5, 20), ('#6d5322', .4, 30)), crust(40), n=15, high=.112)
    q = Body(); g = np.random.default_rng(3); dirt = aged('#a8862f', ('#c9a03a', .5, 20), ('#6d5322', .4, 30)); disc(q, (0, 0, -.004), .27, (0, 0, 0), dirt, None, n=5, high=.112); gold = aged('#dcb648', ('#b98d2c', .4, 40))
    for i in range(64):  # flat six-sided coins, for the version that is seen from far away: round ones turn into splinters
        k = .3 * math.sqrt(g.random()) * (1 if i < 48 else 1.3); t = g.uniform(0, 2 * PI); h = .13 * max(0, 1 - (k / .3)**2)**.9; e = np.array([math.cos(t), math.sin(t), 0]); d = np.array([-e[1], e[0], 0]); e = e + [0, 0, -min(.9, 2.6 * h * k / .09 if h > .004 else 0) * .6]; c = np.array([math.cos(t) * k, math.sin(t) * k, h + .009]); r = .05
        grid(q, [[c + r * (x * e + y * d) for x, y in w] for w in (((.5, -.87), (.5 + .5, 0), (.5, .87)), ((-.5, -.87), (-1, 0), (-.5, .87)))], gold)
    import lib
    low = q.build('far', lambda p, n: np.full(p.shape, .5), rough=.4, faces=(600,), sizes=(128,)); ob = thing(b, 'gold-coins', rough=.36, bump=.6); lib.lower[-1] = low; return ob


@life('treasure-chest', 'x')
def _():
    # A wooden ship's chest with iron bands, 90 cm wide, its rounded lid half open, and coins inside.
    b = Body(); w = grained('#6b4e33', 0, '#666b4a', .3); wy = grained('#5f4630', 1, '#666b4a', .3); ir = rust(7); W, D, H = 1., .56, .44; t = .035
    plank = lambda f, ax, s: (lambda p, *_: f(p) * (1 - .55 * (np.abs((p[..., ax] / s) % 1 - .5) > .47))[..., None])
    for sg in (1, -1): board(b, (0, sg * (D / 2 - t / 2), H / 2), (W, t, H), plank(w, 2, .15), bump=split(0)); board(b, (sg * (W / 2 - t / 2), 0, H / 2), (t, D - .02, H), plank(wy, 2, .15), bump=split(1))
    board(b, (0, 0, .03), (W - .02, D - .02, .05), w)
    for x in (-.36, 0, .36): board(b, (x, D / 2 + .004, H / 2), (.06, .012, H + .01), ir, bump=crust()); board(b, (x, -D / 2 - .004, H / 2), (.06, .012, H + .01), ir, bump=crust())
    for sx in (1, -1):
        for sy in (1, -1): board(b, (sx * (W / 2 - .03), sy * (D / 2 + .003), H / 2), (.075, .014, H + .01), ir, bump=crust()); board(b, (sx * (W / 2 + .003), sy * (D / 2 - .03), H / 2), (.014, .075, H + .01), ir, bump=crust())
        ring(b, (sx * (W / 2 + .03), 0, H * .62), .075, .012, ir, (0, PI / 2, 0), n=16, m=8, start=-PI / 2 - .1, end=PI / 2 + .1) if False else b.hard.tube([(sx * (W / 2 + .005), -.08, H * .66), (sx * (W / 2 + .035), -.075, H * .6), (sx * (W / 2 + .04), 0, H * .54), (sx * (W / 2 + .035), .075, H * .6), (sx * (W / 2 + .005), .08, H * .66)], [(0, .011), (1, .011)], ir, nu=8, nv=20)
    board(b, (0, D / 2 + .012, H - .08), (.15, .014, .15), ir, bump=crust()); board(b, (0, D / 2 + .021, H - .085), (.014, .004, .04), aged('#0d0b0a')); m = len(b.hard.parts)
    a = np.linspace(0, PI, 17); R = D / 2 + .004  # the lid, made shut with its hinge along x at the back, then opened
    arc = lambda x, r, h=.62: np.stack([np.full(17, x), np.cos(a) * r, np.sin(a) * r * h + .0], -1); lp = lambda p, u, v: w(p) * (1 - .55 * (np.abs((u * 7) % 1 - .5) > .46))[..., None]
    grid(b, np.stack([arc(x, R) for x in np.linspace(-W / 2, W / 2, 4)], 1), lp, split(0)); grid(b, np.stack([arc(x, R - t) for x in np.linspace(W / 2, -W / 2, 4)], 1), lambda p, u, v: lp(p, u, v) * .7, split(0))
    for sg in (1, -1): x = sg * W / 2; grid(b, np.stack([arc(x, R), arc(x, R * .5), arc(x, .001)], 1), wy, split(1)); grid(b, np.stack([arc(x - sg * t, R - t), arc(x - sg * t, .001)], 1), wy); grid(b, [[[x, y, 0], [x - sg * t, y, 0]] for y in (-R, R)], wy)
    for sg in (1, -1): grid(b, [[[x, sg * R, 0], [x, sg * (R - t), 0]] for x in (-W / 2, W / 2)], w)
    for x in (-.465, -.36, 0, .36, .465): wd = .032; grid(b, np.stack([arc(x - wd, R), arc(x - wd, R + .012), arc(x + wd, R + .012), arc(x + wd, R)], 1), ir, crust())
    board(b, (0, R + .012, -.03), (.06, .014, .12), ir)
    T = turned(math.radians(62), 0, 0); pivot = np.array([0, -R, 0])
    for part in b.hard.parts[m:]: part['P'] = (part['P'] - pivot) @ T.T + pivot + [0, 0, H + .004]
    b.ball((0, 0, .25), (.483, .263, .12)); heap(b, 52, .44, .026, .1, 9, (0, .0, .3), 100, 8, .5); g = np.random.default_rng(2)
    for i in range(8): x, y = g.uniform(-.4, .4), g.uniform(-.19, .19); coin(b, (x, y, .35), .026, (g.uniform(-.3, .3), g.uniform(-.3, .3), 0), 200 + i, n=8)
    for i, (x, y) in enumerate([(.2, .37), (.29, .42), (.12, .46), (-.24, .38)]): coin(b, (x, y, .01 + .004 * i), .024, (.1, .05 * i, 0), 230 + i, n=8)
    return thing(b, 'treasure-chest', rough=.75, paint=lambda p, n: aged('#8a6c34', ('#5d4a2c', .5, 20), ('#c79a3a', .35, 34))(p), relief=crust(60), voxel=.012)


def china(c, R, T, k=0, grow=.25):
    """Blue and white porcelain: a rim of panels, a band of waves, and a flowering branch in the middle, with sea growth. Any plate of the 1500s, not one maker's."""
    c = np.array(c, float); W, B, L = hexc('#dfe6e4'), hexc('#2f4f8f'), hexc('#7f9cc4'); g = np.random.default_rng(k); ph = g.uniform(0, 6); leaves = [(g.uniform(-.36, .36), g.uniform(-.36, .36), g.uniform(0, PI)) for _ in range(12)]
    def f(p, *_):
        q = (p - c) @ T / R; x, y = q[..., 0], q[..., 1]; r = np.hypot(x, y); t = np.arctan2(y, x) + ph; ink = np.zeros(r.shape); wash = np.zeros(r.shape)
        for e, w in ((.985, .02), (.93, .008), (.66, .012), (.62, .007), (.5, .012)): ink = np.maximum(ink, np.abs(r - e) < w)
        n8 = (t * 8 / (2 * PI)) % 1; rim = (r > .68) & (r < .92); ink = np.where(rim & (np.minimum(n8, 1 - n8) < .035), 1, ink); u, v = (n8 - .5) * 2, (r - .8) / .11; petal = np.hypot(u / .42, v / .75); ink = np.where(rim & (np.abs(petal - 1) < .16), 1, ink); wash = np.where(rim & (petal < .85) & (np.cos(np.arctan2(v, u) * 5) > .1), 1, wash)
        band = (r > .52) & (r < .605); ink = np.where(band & (np.abs(np.sin(t * 18) * .03 + .562 - r) < .008), 1, ink)
        s = x * .8 + y * .6; o = -x * .6 + y * .8; ink = np.where((r < .46) & (np.abs(o - .1 * np.sin(s * 7)) < .016), 1, ink)
        for a, d, e in leaves: X, Y = x - a, y - d; U, V = X * math.cos(e) + Y * math.sin(e), -X * math.sin(e) + Y * math.cos(e); m = (np.hypot(U / .1, V / .04) < 1) & (r < .47); wash = np.where(m, 1, wash); ink = np.where((r < .47) & (np.abs(np.hypot(U / .1, V / .04) - 1) < .16), 1, ink)
        fl = np.hypot(x - .05, y - .06); ta = np.arctan2(y - .06, x - .05); ink = np.where(fl < .13 + .035 * np.cos(ta * 6), 1, ink); wash = np.where(fl < .1 + .03 * np.cos(ta * 6), 1, wash); ink = np.where(fl < .1 + .03 * np.cos(ta * 6), 0, ink); ink = np.where(fl < .035, 1, ink)
        if True: ink = ink * (q[..., 2] > .0) + 0; wash = wash * (q[..., 2] > .0)
        col = mix(mix(np.broadcast_to(W, p.shape), L, wash * .75), B, ink * .9) * (.92 + .12 * fbm(p, 20, 3))[..., None]; t_ = .76 - .52 * grow; m = fbm(p, 9, 21 + k); return mix(mix(col, hexc('#b9ad8c') * (.7 + .6 * fbm(p, 70, 2))[..., None], sstep(t_, t_ + .06, m)), hexc('#9a6672'), sstep(t_ + .09, t_ + .13, m) * .7)
    return f


def dish(b, c, R, turn, k, n=40, gap=None, grow=.25):
    T = turned(*turn); prof = [(.001, .012), (.35, .01), (.5, .03), (.66, .1), (.85, .17), (1, .205), (1.005, .215), (.995, .222), (.84, .19), (.65, .125), (.52, .06), (.4, .04), (.001, .04)]; q = np.array(prof) * R; a = np.linspace(0, 2 * PI, n); w = np.ones((n, 1)); w = w if gap is None else np.where(np.abs((a[:, None] - gap[0] + PI) % (2 * PI) - PI) < gap[1], gap[2] + .05 * np.sin(a[:, None] * 31), 1.)
    rad = np.minimum(q[None, :, 0], w * R); P = np.stack([np.cos(a)[:, None] * rad, np.sin(a)[:, None] * rad, np.broadcast_to(q[:, 1], (n, len(q)))], -1)
    # The pattern lies on the upper side: q z above 0 there, below it on the back.
    f = china(c, R, T, k, grow); back = china(c, R, T, k, grow + .15); paint = lambda p, u, v: np.where((v > .52)[..., None], f(p), mix(hexc('#cfd6d2') * (.85 + .2 * fbm(p, 20))[..., None], hexc('#a89c7c'), sstep(.5, .6, fbm(p, 9, 5)) * .7))
    return grid(b, P @ T.T + np.array(c, float), paint, lambda p, *_: fbm(p, 9, 21 + k) * .5, share=.1)


@life('porcelain-plates', 'x')
def _():
    # Blue and white porcelain dishes from a cargo of the 1500s: a leaning stack, others slid out over the sand, and broken pieces.
    b = Body(); R = .21
    for i in range(6): dish(b, (-.13 + .012 * i, .06 - .004 * i, .03 + .03 * i), R, (.05 * i - .1, .1 + .05 * i, i * 1.1), i, n=30 if i < 5 else 44, grow=.2)
    dish(b, (.15, -.08, .1), R * .98, (.12, -.62, .4), 11, grow=.22); dish(b, (.29, -.13, .04), R, (-.06, -.18, 2.1), 12, gap=(.4, .42, .6), grow=.32); dish(b, (-.22, -.25, .02), R * .8, (.1, .08, 1.), 13, grow=.2); dish(b, (.2, .22, .03), R * .85, (-.12, .16, .3), 14, gap=(2.2, .5, .45), grow=.35)
    g = np.random.default_rng(6)
    for i, (x, y) in enumerate([(.02, -.36), (.1, -.33), (.42, .1), (-.4, -.1), (-.04, .36), (.44, -.3)]):  # sherds
        n = 5; a = np.sort(g.uniform(0, 2 * PI, n)); a = np.append(a, a[0] + 2 * PI); r = g.uniform(.03, .055, n); r = np.append(r, r[0]); T = turned(g.uniform(-.25, .25), g.uniform(-.25, .25), g.uniform(0, 6)); P = np.stack([np.stack([np.cos(a) * r * k, np.sin(a) * r * k, np.full(n + 1, h)], -1) for k, h in ((.001, 0), (1, 0), (1, .012), (.001, .012))], 1); o = np.array([x, y, .008]); grid(b, P @ T.T + o, china(o - [.1, .08, .05], R, np.eye(3), i, .1))
    return thing(b, 'porcelain-plates', rough=.3, bump=.6)


@life('maya-pot', 'z')
def _():
    # A round Maya water jar, 35 cm high, with a narrow neck and two small handles: buff clay, a worn red slip on its shoulder, and grey lime from the cenote.
    b = Body(); clay = aged('#94714f', ('#765440', .4, 6), ('#ad9170', .3, 10), dark=.25, fine=80)
    def paint(p, *_):
        z = p[..., 2]; c = clay(p); worn = fbm(p, 12, 30); c = mix(c, hexc('#7a4030') * (.8 + .4 * fbm(p, 50, 2))[..., None], sstep(.56, .575, z + .01 * np.sin(np.arctan2(p[..., 1], p[..., 0]) * 3)) * (1 - sstep(.62, .7, worn)) * .85); t = np.arctan2(p[..., 1], p[..., 0])
        for h in (.52, .545): c = mix(c, hexc('#5a2a1f'), (np.abs(z - h) < .006) * (worn < .62) * .7)
        c = mix(c, hexc('#4a3a30'), sstep(.5, .7, fbm(p, 4, 41)) * .55); lime = sstep(.5, .72, fbm(p, 7, 17) * .75 + fbm(p, 40, 18, 3) * .25 + .14 * sstep(.2, 0., z)); return mix(c, hexc('#a19a84') * (.75 + .5 * fbm(p, 60, 8))[..., None], lime * .8)
    q = [(.001, .0), (.1, .004), (.2, .03), (.32, .11), (.4, .22), (.435, .35), (.42, .47), (.36, .59), (.27, .68), (.2, .73), (.175, .77), (.172, .83), (.185, .89), (.225, .955), (.25, .985), (.25, 1.), (.235, .998), (.205, .955), (.165, .89), (.152, .83), (.155, .77), (.18, .72), (.001, .6)]
    a = np.linspace(0, 2 * PI, 61); Q = np.array(q); k = np.linspace(0, 1, 64); Q = np.stack([curve(list(zip(np.linspace(0, 1, len(q)), Q[:, i])), k) for i in (0, 1)], -1); w = 1 + .008 * np.sin(a * 2 + 1)[:, None]; dent = 1 - .16 * np.exp(-((a[:, None] - 1.1) / .16)**2) * (Q[:, 1][None] > .97)
    inside = lambda p, u, v: mix(paint(p), np.array([.06, .045, .035]), sstep(.8, .92, v)); grid(b, np.stack([np.cos(a)[:, None] * Q[:, 0] * w, np.sin(a)[:, None] * Q[:, 0] * w, Q[:, 1] * dent], -1), inside, lambda p, *_: fbm(p, 40, 3) * .4 + sstep(.56, .64, fbm(p, 7, 17)) * .5 + .15 * np.sin(p[..., 2] * 180) * .3, share=1)
    for t in (.5, .5 + PI):
        d = np.array([math.cos(t), math.sin(t), 0]); s = np.array([-d[1], d[0], 0]); f = lambda r, z: d * r + np.array([0, 0, z]); b.hard.tube([f(.35, .6), f(.43, .625), f(.45, .57), f(.44, .5), f(.4, .485)], [(0, .024), (.5, .02), (1, .026)], paint, nu=12, nv=22, flat=1.)
    return thing(b, 'maya-pot', rough=.9)


@life('stone-anchor', 'max')
def _():
    # A stone anchor of the kind found off Palos Verdes: a rough shale ring, 75 cm wide, worked by hand, with one hole where the rope went. A second, smaller one leans on it.
    b = Body(); paint = lambda p, n: mix(aged('#8a7f68', ('#6a614e', .45, 6), ('#a79b80', .35, 11), ('#7d4f5c', .32, 8), ('#5c6338', .3, 9), dark=.4)(p), hexc('#5d6532') * (.6 + .8 * fbm(p, 40, 9))[..., None], sstep(.3, .8, n[:, 2]) * sstep(.47, .58, fbm(p, 9, 29)) * .8)
    def donut(c, R, r, h, T, seed):
        a = np.linspace(0, 2 * PI, 72, endpoint=False); m = 24; k = np.linspace(0, 2 * PI, m, endpoint=False); mid, half = (R + r) / 2, (R - r) / 2; e = lambda s: np.sign(s) * np.abs(s)**.62
        P = np.stack([np.cos(a)[:, None] * (mid + half * e(np.cos(k))), np.sin(a)[:, None] * (mid + half * e(np.cos(k))) * .92, np.broadcast_to(h * e(np.sin(k)), (72, m))], -1); d = fbm(P, 5, seed, 4) - .5; P = P * (1 + d * .32)[..., None] + (np.stack([fbm(P, 16, seed + i, 3) for i in range(3)], -1) - .5) * .05; P = P @ T.T + np.array(c, float)
        f = [(i * m + j, ((i + 1) % 72) * m + j, ((i + 1) % 72) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(72) for j in range(m)]; z = np.zeros(2); b.pieces.append(dict(v=P.reshape(-1, 3), f=f, C=np.array([c, c], float), t=z, w=z + 1, h=z + 1, X=np.array([[1., 0, 0]] * 2), Z=np.array([[0, 0, 1.]] * 2), move=None, tag=None))
    donut((0, 0, .1), .46, .13, .105, turned(.05, -.04, .3), 3); donut((.27, .3, .2), .27, .07, .08, turned(-.75, .35, 0), 9)
    return thing(b, 'stone-anchor', rough=.95, paint=paint, relief=lambda p, n: fbm(p * np.array([1, 1, 4]), 14, 3) * .7 + fbm(p, 60, 2) * .5, voxel=.006, bump=1.3)


# --- carved figures -------------------------------------------------------------------------------------
def gown(z0, z1, n=11, deep=.1, twist=1.4):
    """Folds that hang from the waist, deeper towards the hem."""
    return lambda a, t: deep * (.35 + .65 * (1 - t)) * (np.abs(np.sin(a * n / 2 + t * twist + .6 * np.sin(a * 2)))**.8 - .55) + .035 * np.sin(a * 5 + 2 - t * 3)


@life('marble-statue')
def _():
    # A life-size marble woman in the classical style of about 1800, fallen on her back over a cut block from the same cargo. One arm has broken off.
    b = Body(); z = np.array
    folds(b, [(0, 0, .055), (.0, .004, .3), (-.008, .0, .46), (0, 0, .6), (.002, 0, .64)], [(0, .118), (.25, .105), (.5, .1), (.72, .099), (.9, .076), (1, .066)], [(0, .1), (.3, .084), (.62, .078), (.8, .072), (1, .05)], gown(0, 1))
    b.loft([(.03, .03, .16), (.036, .066, .32), (.03, .035, .5)], [(0, .03), (.5, .044), (1, .05)], [(0, .028), (.5, .04), (1, .045)], up=(0, 1, 0))  # the bent knee under the cloth
    folds(b, [(0, 0, .59), (0, .004, .66), (0, .006, .73), (0, -.004, .79), (0, -.008, .83)], [(0, .072), (.3, .068), (.6, .082), (.86, .088), (1, .04)], [(0, .054), (.3, .05), (.6, .058), (.86, .044), (1, .03)], lambda a, t: .05 * (np.abs(np.sin(a * 9 + 4 * t))**.7 - .5) * np.sin(t * PI)**.5)
    for sg in (1, -1): b.ball((sg * .034, .034, .716), (.036, .026, .038)); b.ball((sg * .088, -.004, .797), (.03, .03, .031)); b.ball((sg * .022, .06, .065), (.018, .042, .014))
    b.loft([(0, -.006, .81), (0, 0, .85), (0, .004, .885)], [(0, .034), (.4, .026), (1, .027)], [(0, .032), (.4, .026), (1, .027)], up=(0, 1, 0)); head(b, (.004, .008, .925), 1.)
    b.loft([(.09, -.006, .795), (.118, -.014, .7), (.124, .0, .635)], [(0, .029), (.5, .025), (1, .021)]); b.loft([(.124, .0, .64), (.112, .045, .575), (.076, .082, .53)], [(0, .021), (.35, .022), (1, .014)]); b.ball((.066, .088, .52), (.016, .013, .02))  # the right arm holds her robe
    for i in range(3): b.loft([(.072 - i * .009, .096, .518 + i * .002), (.056 - i * .007, .1, .5), (.052 - i * .006, .092, .488)], .0052)
    b.loft([(-.09, -.006, .797), (-.112, -.016, .735), (-.119, -.012, .7)], [(0, .029), (.7, .025), (1, .023)])  # the left arm, broken above the elbow
    for i, (r, k) in enumerate(((.0125, 0), (.011, 1), (.0095, 2), (.009, 3))):  # the cloak, rolled across her body from one shoulder to the other hip
        b.loft([(-.075 + k * .012, -.045, .8), (-.05 + k * .012, .03, .815 - k * .012), (.0, .066 + .002 * k, .72 - k * .018), (.055, .064, .63 - k * .016), (.09, .02, .585 - k * .013), (.085, -.045, .575 - k * .01)], r)
    for i in range(5): x = .045 + .013 * i; b.loft([(x + .005, .083 - .01 * i, .52), (x + .01, .083 - .012 * i, .4), (x + .004 * i, .084 - .013 * i, .24 + .03 * i)], [(0, .009), (.6, .013), (1, .006)], [(0, .008), (.6, .009), (1, .004)])
    folds(b, [(-.035, -.05, .81), (-.03, -.066, .6), (-.02, -.074, .3), (-.01, -.078, .08)], [(0, .045), (.5, .075), (1, .095)], [(0, .012), (1, .03)], lambda a, t: .18 * np.sin(a * 9 + t * 2), nv=60)
    block(b, (0, 0, 0), (0, 0, .058), .15, .13, up=(0, 1, 0))
    un = lay(b, turned(math.radians(66), 0, 0) @ turned(0, 0, .12), (0, .0, .13)); q = b.pieces; m = len(q)
    block(b, (-.22, -.42, .085), (.25, -.38, .085), .1, .085); block(b, (.19, -.03, .03), (.3, -.24, .035), .06, .045)
    def paint(p, n):
        up = sstep(-.1, .75, n[:, 2]); c = np.broadcast_to(hexc('#dcd8cc'), p.shape) * (.86 + .22 * fbm(p, 9, 3))[..., None]; vein = np.abs(fbm(p * np.array([1, 1.6, 1]), 5, 8) - .5); c = mix(c, hexc('#a3a49e'), (1 - sstep(0, .03, vein)) * .4)
        c = mix(c, hexc('#a69c72') * (.75 + .5 * fbm(p, 50, 4))[..., None], up * sstep(.36, .7, fbm(p, 7, 12)) * .6); c = mix(c, hexc('#6f7547') * (.7 + .6 * fbm(p, 60, 5))[..., None], up * sstep(.5, .7, fbm(p, 11, 23)) * .6); c = mix(c, hexc('#93747a'), sstep(.58, .74, fbm(p, 10, 33)) * .55); return c * (.72 + .28 * sstep(-.9, .2, n[:, 2]))[..., None]
    return thing(b, 'marble-statue', large=True, rough=.8, paint=paint, relief=lambda p, n: fbm(p, 60, 3) * .5 + fbm(p, 18, 5) * .3, voxel=.0026, soft=2, bump=.7)


@life('figurehead')
def _():
    # The painted wooden figurehead of a merchant ship of the mid 1800s: a woman in a blue gown, one hand on her breast, ending in a carved scroll. She lies on her back on the timbers that held her.
    b = Body()
    folds(b, [(0, .0, .6), (0, .03, .46), (0, .03, .32), (0, -.015, .17), (0, -.075, .06)], [(0, .068), (.25, .098), (.55, .088), (.85, .05), (1, .025)], [(0, .052), (.25, .085), (.55, .078), (.85, .05), (1, .025)], lambda a, t: .1 * (.3 + .7 * t) * (np.abs(np.sin(a * 5 + t * 2.5))**.8 - .55))
    folds(b, [(0, 0, .585), (0, .006, .66), (0, .014, .73), (0, .0, .79), (0, -.006, .825)], [(0, .068), (.3, .069), (.6, .087), (.86, .092), (1, .042)], [(0, .054), (.3, .054), (.6, .066), (.86, .048), (1, .032)], lambda a, t: .02 * np.sin(a * 15 + 5 * t))
    for sg in (1, -1): b.ball((sg * .037, .056, .722), (.034, .03, .035)); b.ball((sg * .09, -.002, .795), (.033, .032, .034))
    b.loft([(-.066, .008, .598), (0, .062, .592), (.066, .008, .598)], .011, .009); b.loft([(-.066, .008, .598), (0, -.052, .604), (.066, .008, .598)], .011, .009)
    b.loft([(0, -.004, .81), (0, .006, .85), (0, .012, .885)], [(0, .036), (.4, .028), (1, .029)], [(0, .034), (.4, .028), (1, .029)], up=(0, 1, 0)); head(b, (0, .018, .925), 1.02)
    b.loft([(.092, 0, .795), (.126, -.012, .7), (.128, .008, .625)], [(0, .032), (.5, .028), (1, .024)]); b.loft([(.128, .008, .63), (.095, .066, .635), (.045, .096, .675)], [(0, .024), (.5, .021), (1, .014)]); b.ball((.03, .101, .69), (.02, .011, .016))
    for i in range(4): b.loft([(.024, .104, .68 + i * .0075), (.006, .106, .686 + i * .0075), (-.008, .1, .69 + i * .007)], [(0, .0052), (1, .0035)])
    b.loft([(-.092, 0, .795), (-.128, -.018, .7), (-.132, -.03, .61)], [(0, .032), (.5, .028), (1, .023)]); b.loft([(-.132, -.03, .615), (-.127, .0, .53), (-.115, .03, .46)], [(0, .023), (.4, .021), (1, .014)]); b.ball((-.11, .038, .438), (.013, .015, .024))  # the left arm hangs by her side
    for i, t in enumerate(np.linspace(0, 2 * PI, 9)[:-1]): pass
    k = np.linspace(0, 3.6 * PI, 30); r = .085 * (1 - k / k[-1] * .8); b.loft([(0, -.075 + .01 + math.cos(x + PI / 2) * q * .9 + .06, .055 + math.sin(x + PI / 2) * q * .9 - .03) for x, q in zip(k, r)], [(0, .042), (1, .03)], [(0, .02), (1, .009)], up=(1, 0, 0), nv=110)  # the scroll
    b.loft([(0, -.085, .8), (0, -.095, .5), (0, -.12, .2), (0, -.14, .0)], [(0, .035), (.5, .042), (1, .045)], [(0, .03), (.5, .045), (1, .05)], power=7, up=(0, 1, 0))  # the timber at her back
    R = turned(math.radians(68), 0, 0) @ turned(0, 0, -.1); un = lay(b, R, (0, .0, .14)); wood_ = grained('#8a7050', 1, '#6f7550', .2)
    def paint(p, n):
        q = un(p); x, y, z = q[:, 0], q[:, 1], q[:, 2]; w = wood_(p); c = np.broadcast_to(hexc('#c0a088'), p.shape); arm = np.abs(x) > .099; dress = (z < .775) & ~((z > .765 - .0) ) ; c = np.where(((z < .775 + .02 * np.cos(x * 30)) & ~(arm & (z < .735)) & ~((y > .085) & (z > .62) & (z < .72) & (x > -.02) & (x < .1)))[:, None], hexc('#3f566c'), c)
        c = np.where((arm & (z > .7))[:, None], hexc('#3f566c'), c); c = np.where((np.hypot(x, y * .9) < .2)[:, None] & ((z > .58) & (z < .612))[:, None] & ~arm[:, None], hexc('#b58a3a'), c); c = np.where((z < .1)[:, None], hexc('#b58a3a'), c); c = np.where((np.abs(z - .775 - .02 * np.cos(x * 30)) < .008)[:, None], hexc('#b58a3a'), c)
        hy, hz = y - .018, z - .925; hair = (z > .855) & ((hy < -.008 - .25 * np.maximum(hz, -.02) + .0) | (hz > .047 - 9 * x * x) | ((np.abs(x) > .036) & (hz > -.02))); c = np.where(hair[:, None], hexc('#4d3323'), c)
        f = (z > .87) & (hy > .03); c = np.where((f & (np.abs(hz + .025) < .0055 - 30 * x * x) & (np.abs(x) < .0115))[:, None], hexc('#9a5a50'), c); ex, ez = np.abs(x) - .0158, hz - .0085; e = f & (np.hypot(ex / .0078, ez / .0038) < 1); c = np.where(e[:, None], hexc('#c3b8a2'), c); c = np.where((e & (np.hypot(ex, ez - .001) < .0032))[:, None], hexc('#3a4448'), c); c = np.where((f & (np.abs(np.hypot(ex / .0084, ez / .0043) - 1) < .16) & (ez > -.0005))[:, None], hexc('#54392b'), c); c = np.where((f & (np.abs(hz - .0215 + 25 * (np.abs(x) - .017)**2) < .0016) & (np.abs(np.abs(x) - .017) < .0105))[:, None], hexc('#6a4a36'), c)
        c = c * (.8 + .35 * fbm(p, 14, 3))[:, None]; worn = fbm(p, 13, 6) * .7 + fbm(p, 50, 9, 3) * .3; face = (z > .865) & (hy > .02) & (hz < .035); c = mix(c, w, sstep(.47, .54, worn + (-.02) * face)); c = np.where((y < -.085 + .0)[:, None] & (z < .82)[:, None] & (z > .09)[:, None] & (np.abs(x) < .05)[:, None], w * .85, c)
        up = sstep(.1, .8, n[:, 2]); return mix(c, hexc('#6d6f3e') * (.7 + .6 * fbm(p, 60, 5))[:, None], up * sstep(.56, .64, fbm(p, 10, 23)) * .75 * (1 - .7 * face)) * (.7 + .3 * sstep(-.9, .1, n[:, 2]))[:, None]
    return thing(b, 'figurehead', large=True, rough=.75, paint=paint, relief=lambda p, n: split(1)(p) * .8 + sstep(.5, .55, fbm(p, 13, 6)) * -.2, voxel=.0028, soft=2, bump=.8)

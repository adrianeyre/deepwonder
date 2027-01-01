"""Models of issue #363. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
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

from life.finds import aged, block, board, crust, disc, spin


# --- helpers of this batch ------------------------------------------------------------------------------
def worn(colour, faded=None, film='#6f7350', much=.35, scale=7, scratch=.25, seed=0):
    """Plastic or paint that the sun has bleached and the sea has scratched, with a thin film of algae in patches."""
    C, F, A = hexc(colour), hexc(faded) if faded else hexc(colour) * .55 + .42, hexc(film)
    def f(p, *_):
        c = mix(np.broadcast_to(C, p.shape), F, sstep(.3, .7, fbm(p, 4, 21 + seed)) * .6); s = noise(p * np.array([1., 1., 1.]) @ turned(.4, .7, 1.1).T * np.array([190., 14., 190.]), 1, 5); c = mix(c, F * 1.05, sstep(.8, .92, s) * scratch)
        t = .74 - .5 * much; return mix(c * (.92 + .16 * fbm(p, 60, 4))[..., None], A * (.7 + .6 * fbm(p, 80, 2))[..., None], sstep(t - .06, t + .14, fbm(p, scale, 14 + seed) * .75 + fbm(p, scale * 5, 15) * .25) * .75)
    return f


def fleck(b, points, r, seed=1, paint=None):
    """Small barnacles at points."""
    g = np.random.default_rng(seed); q = paint or aged('#b9b29c', ('#8b8470', .4, 40))
    for p in points: k = r * g.uniform(.6, 1.2); b.hard.ball(p, (k, k, k * .8), q, nu=8, nv=6)
    return b


def wire(b, path, r, paint, n=5, nv=12): b.hard.tube(path, [(0, r), (1, r)], paint, nu=n, nv=nv); return b


def sticks(b, lines, r, paint):
    """Three-sided bars, for the version of a wire thing that is seen from far away."""
    a = np.linspace(0, 2 * PI, 4)
    for p, e in lines:
        p, e = np.array(p, float), np.array(e, float); d = (e - p) / np.linalg.norm(e - p); x = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); x /= np.linalg.norm(x); y = np.cross(d, x); o = np.cos(a)[:, None] * x * r + np.sin(a)[:, None] * y * r; grid(b, np.stack([p + o, e + o], 1), paint)
    return b


def far(simple, build):
    """Builds a model, and takes the version for far away from a simpler shape, because thin wires vanish when they are simplified."""
    import lib
    low = simple.build('far', lambda p, n: np.full(p.shape, .5), rough=.7, faces=(600,), sizes=(128,)); ob = build(); lib.lower[-1] = low; return ob


SILT = '#857a5f'


@life('litter-car-tyre', 'max')
def _():
    # A worn car tyre, 62 cm across, lying flat: grooves and blocks on its tread, plain sidewalls, and silt and algae on its upper side.
    b = Body(); rub = aged('#2c2c2b', ('#4a4a42', .4, 7), ('#6b6a4c', .38, 9), (SILT, .3, 5), dark=.3); half = [(.3, -.105), (.312, -.122), (.33, -.128), (.36, -.135), (.42, -.152), (.462, -.15), (.485, -.132), (.496, -.108), (.4985, -.078), (.4985, -.074), (.486, -.072), (.486, -.058), (.5, -.056), (.5, -.03), (.5, -.028), (.488, -.026), (.488, -.012), (.5, -.01)]
    out = half + [(r, -z) for r, z in half[::-1]] + [(.335, .098), (.41, .125), (.46, .115), (.478, .06), (.48, 0), (.478, -.06), (.46, -.115), (.41, -.125), (.335, -.098), (.3, -.105)]
    def lugs(p): a = np.arctan2(p[..., 1], p[..., 0]); r = np.hypot(p[..., 0], p[..., 1]); z = p[..., 2]; k = (a * 64 / (2 * PI) + np.abs(z) * 5) % 1; return (r > .487) & (np.abs(z) > .026) & (k < .2) | (r > .465) & (np.abs(z) > .1) & ((a * 64 / (2 * PI) + .5) % 1 < .28), r, z
    paint = lambda p, u, v: np.where(lugs(p)[0][..., None], rub(p) * .45, rub(p))
    def rough(p, *_): m, r, z = lugs(p); return np.where(m, 0, .7) + .12 * (np.abs((r * 60) % 1 - .5) < .1) * (r < .46) + fbm(p, 50, 3) * .2
    lathe(b, (0, 0, .155), out, paint, n=72, bump=rough); g = np.random.default_rng(3)
    fleck(b, [(math.cos(t) * r, math.sin(t) * r, .155 + z) for t, r, z in zip(g.normal(1.2, .5, 16), g.uniform(.36, .46, 16), [.145] * 16)], .009); disc(b, (0, 0, .03), .4, (0, 0, 0), aged(SILT, ('#6b6347', .4, 12)), crust(30), n=11, high=.025)
    return thing(b, 'litter-car-tyre', rough=.88)


@life('litter-shopping-trolley', 'max')
def _():
    # A supermarket trolley, 1 m high, of rusting wire: a basket that narrows to the front, a child's flap, a plastic handle, and three of its four wheels.
    b = Body(); m = aged('#7f817b', ('#6b4630', .55, 8), ('#8d5a3a', .35, 16), ('#5b6040', .3, 9)); rs = aged('#66412c', ('#3b2c23', .45, 9), ('#8d8f88', .25, 14)); L, W0, W1 = .82, .27, .19
    Y = lambda t: -.4 + t * L; W = lambda t, z: (W0 + (W1 - W0) * t) * (1 - .1 * (1 - z)); Z = lambda t, z: (.47 + .06 * t) + z * ((.93 - .06 * t) - (.47 + .06 * t)); P = lambda sg, t, z: np.array([sg * W(t, z), Y(t) + .05 * z * t, Z(t, z)])
    for sg in (1, -1):
        for t in np.linspace(0, 1, 17): rod(b, P(sg, t, 0), P(sg, t, 1), .0032, m, n=5)
        for z in (0, .2, .4, .6, .8, 1): rod(b, P(sg, 0, z), P(sg, 1, z), .0036 if z not in (0, 1) else .0075, m, n=6)
    for k in np.linspace(-1, 1, 10): a, e = P(1, 1, 0), P(1, 1, 1); rod(b, [a[0] * k, a[1], a[2]], [e[0] * k, e[1], e[2]], .0032, m, n=5); a2, a3 = P(1, 0, 0), P(1, 1, 0); rod(b, [a2[0] * k, a2[1], a2[2]], [a3[0] * k, a3[1], a3[2]], .0032, m, n=5); e = P(1, 0, .92); rod(b, [a2[0] * k, a2[1], a2[2]], [e[0] * k * .97, e[1] + .05, e[2]], .003, m, n=5)
    for z in (0, .2, .4, .6, .8, 1): rod(b, P(1, 1, z), P(-1, 1, z), .0036 if z < 1 else .0075, m, n=6); q = P(1, 0, z * .92); rod(b, [q[0], q[1] + .05 * z, q[2]], [-q[0], q[1] + .05 * z, q[2]], .0036, m, n=6)
    for t in np.linspace(.12, .9, 6): rod(b, P(1, t, 0), P(-1, t, 0), .0036, m, n=5)
    for i, k in enumerate(np.linspace(-1, 1, 8)): rod(b, [k * .23, -.36, .72], [k * .23, -.18, .66], .003, m, n=5)  # the child's seat
    rod(b, [-.235, -.18, .66], [.235, -.18, .66], .0045, m, n=6)
    for sg in (1, -1):  # the tube frame under it
        wire(b, [(sg * .27, -.52, 1.0), (sg * .275, -.46, .93), (sg * .27, -.41, .75), (sg * .26, -.38, .47), (sg * .255, -.36, .2), (sg * .25, -.33, .13), (sg * .22, .1, .125), (sg * .17, .42, .13)], .0125, rs, 8, 40); rod(b, [sg * .235, .1, .13], [sg * .2, .28, .5], .011, rs, n=8)
    for y, w in ((-.33, .25), (.41, .17), (.05, .225)): rod(b, [-w, y, .13], [w, y, .13], .0105, rs, n=8)
    for k in np.linspace(-.8, .8, 6): rod(b, [k * .24, -.32, .135], [k * .18, .4, .135], .003, m, n=5)
    grip = worn('#a8322b', '#c98377', much=.3); rod(b, [-.27, -.52, 1.0], [.27, -.52, 1.0], .02, grip, n=12)
    for sg in (1, -1): b.hard.ball((sg * .27, -.52, 1.0), .027, grip, nu=10, nv=8)
    tyre = aged('#3a3a38', ('#5d5e4c', .4, 14)); 
    for i, (x, y) in enumerate(((.25, -.33), (-.25, -.33), (.17, .41), (-.17, .41))):
        rod(b, [x, y, .08], [x, y, .13], .012, rs, n=8); 
        if i == 3: continue
        for sg in (1, -1): board(b, (x + sg * .019, y - .015, .07), (.004, .035, .07), rs)
        lathe(b, (x, y - .025, .055), [(.001, -.013), (.05, -.013), (.055, -.008), (.055, .008), (.05, .013), (.001, .013)], tyre, (0, PI / 2, .3 * i), n=16)
    for q, a in (((-.2, -.2, .93), .9),):  # weed caught in the wire
        for j in range(4): d = np.array([math.cos(a + j), math.sin(a + j) * .8, 0]); q0 = np.array(q); wire(b, [q0, q0 + d * .05 + [0, 0, -.03], q0 + d * .09 + [0, 0, -.12], q0 + d * .07 + [0, 0, -.2 - .03 * j]], .006, aged('#5d5a2c', ('#7a6a35', .4, 30)), 4, 9); 
    q = Body(); c4 = lambda z: [P(1, 0, z), P(1, 1, z), P(-1, 1, z), P(-1, 0, z)]; loop = lambda k: list(zip(k, k[1:] + k[:1])); sticks(q, loop(c4(0)) + loop(c4(1)), .011, m); sticks(q, [(P(sg, t, 0), P(sg, t, 1)) for sg in (1, -1) for t in np.linspace(0, 1, 7)] + [(P(sg, 0, z), P(sg, 1, z)) for sg in (1, -1) for z in (.33, .67)] + [(P(1, 1, z), P(-1, 1, z)) for z in (.33, .67)] + [(P(1, 1, 0) * [k, 1, 1], P(1, 1, 1) * [k, 1, 1]) for k in (-.4, .4)] + [(P(1, t, 0), P(-1, t, 0)) for t in (.25, .5, .75)] + [(P(1, 0, 0) * [k, 1, 1], P(1, 1, 0) * [k, 1, 1]) for k in (-.4, .4)], .006, m)
    for sg in (1, -1): k = [(sg * .27, -.52, 1.0), (sg * .27, -.41, .75), (sg * .255, -.36, .2), (sg * .25, -.33, .13), (sg * .17, .42, .13)]; sticks(q, list(zip(k, k[1:])) + [((sg * .235, .1, .13), (sg * .2, .28, .5))], .015, rs)
    sticks(q, [((-w_, y, .13), (w_, y, .13)) for y, w_ in ((-.33, .25), (.41, .17))], .012, rs); sticks(q, [((-.29, -.52, 1.0), (.29, -.52, 1.0))], .026, grip)
    for x, y in ((.25, -.36), (-.25, -.36), (.17, .385)): q.hard.ball((x, y, .055), (.018, .055, .055), tyre, nu=7, nv=5)
    return far(q, lambda: thing(b, 'litter-shopping-trolley', rough=.7))


@life('litter-plastic-bucket', 'max')
def _():
    # A builder's or beach bucket, 30 cm high, lying on its side: sun-bleached plastic, a split in the rim, and its wire handle hanging loose.
    b = Body(); c = worn('#48708a', '#86a0a8', much=.45); a = np.linspace(0, 2 * PI, 57); q = np.array([(.001, .02), (.28, .02), (.3, .0), (.315, .01), (.335, .2), (.355, .2), (.36, .215), (.345, .23), (.39, .72), (.412, .725), (.415, .77), (.41, .82), (.43, .825), (.435, .85), (.42, .86), (.405, .845), (.372, .74), (.3, .1), (.285, .05), (.001, .045)])
    rad = np.broadcast_to(q[:, 0], (57, len(q))).copy(); z = np.broadcast_to(q[:, 1], rad.shape).copy(); d = np.abs((a - 4.2 + PI) % (2 * PI) - PI)[:, None]; top = q[:, 1][None] > .55; z = np.where(top, z - .2 * np.clip(1 - d / .16, 0, 1) * ((q[:, 1][None] - .55) / .3), z); rad = rad * (1 + .02 * np.cos(2 * a[:, None] + 1) * q[:, 1][None])
    P = np.stack([np.cos(a)[:, None] * rad, np.sin(a)[:, None] * rad, z], -1); inside = lambda p, u, v: c(p) * (1 - .35 * sstep(.7, .85, v))[..., None]; grid(b, P, inside, lambda p, *_: fbm(p, 40, 3) * .3 + .12 * np.sin(p[..., 2] * 160))
    for sg in (1, -1): rod(b, (sg * .4, 0, .775), (sg * .455, 0, .775), .035, c, n=12)
    steel = aged('#6d4a36', ('#8f8c82', .4, 12)); wire(b, [(.45, 0, .775), (.46, .1, .74), (.4, .36, .62), (.2, .5, .54), (0, .53, .52), (-.2, .5, .54), (-.4, .36, .62), (-.46, .1, .74), (-.45, 0, .775)], .009, steel, 7, 44); rod(b, (-.08, .525, .52), (.08, .525, .52), .02, worn('#a8a494', much=.5), n=10)
    fleck(b, [(math.cos(t) * .33, math.sin(t) * .33, h) for t, h in ((.8, .3), (.95, .36), (1.1, .28), (1.3, .5), (.7, .45), (2.4, .1), (2.6, .15))], .012)
    T = turned(math.radians(-84), 0, 0) @ turned(0, 0, 2.6)
    for part in b.hard.parts: part['P'] = part['P'] @ T.T
    return thing(b, 'litter-plastic-bucket', rough=.5, bump=.6)


@life('litter-flip-flop', 'max')
def _():
    # A flip-flop, 27 cm long: a foam sole in three layers, worn dark where heel and toes were, with a rubber strap whose one side has pulled out.
    b = Body(); n, m = 61, 15; t = np.linspace(0, 1, n); mid = curve([(0, .0), (.25, -.012), (.5, -.012), (.75, .012), (1, .03)], t); half = curve([(0, .004), (.02, .062), (.08, .115), (.2, .137), (.42, .125), (.6, .142), (.76, .172), (.9, .14), (.975, .072), (1, .004)], t); y = t - .5; lift = .05 * np.clip((t - .72) / .28, 0, 1)**2 + .018 * np.sin(t * PI)
    top, base = '#3f8f8a', '#e2dccb'; T, B = worn(top, '#a9c4ba', much=.22), worn(base, '#efe9da', much=.35, seed=3); red = worn('#c8563f', '#dba08d', much=.2, seed=5)
    def deck(p, *_):
        c = T(p); foot = np.exp(-(((p[..., 0] + .005) / .075)**2 + ((p[..., 1] + .33) / .1)**2)) + np.exp(-(((p[..., 0] - .005) / .1)**2 + ((p[..., 1] - .22) / .1)**2)) + sum(np.exp(-(((p[..., 0] - x) / .021)**2 + ((p[..., 1] - q) / .026)**2)) for x, q in ((-.06, .4), (-.005, .405), (.04, .39), (.08, .365), (.112, .33)))
        return mix(c, hexc('#37504c'), np.clip(foot, 0, 1) * .6)
    dots_ = lambda p, *_: .4 + .5 * (np.hypot((p[..., 0] * 60) % 1 - .5, (p[..., 1] * 60) % 1 - .5) < .3) + fbm(p, 50, 3) * .2; s = np.linspace(-1, 1, m); h = .072
    grid(b, np.stack([np.stack([mid + half * k, y, lift + h + .004 * (k * k)], -1) for k in s], 1), deck, dots_, share=.3); grid(b, np.stack([np.stack([mid - half * k, y, lift], -1) for k in s], 1), B, dots_, share=.2)
    a = np.concatenate([np.arange(n), np.arange(n)[::-1], [0]]); sg = np.concatenate([np.ones(n), -np.ones(n), [1]]); rim = lambda z, g=1.: np.stack([mid[a] + sg * half[a] * g, y[a] * (1 + .0 * g), lift[a] + z], -1)
    edge = lambda p, u, v: np.where(((v > .36) & (v < .62))[..., None], red(p), np.where((v >= .62)[..., None], T(p), B(p))); grid(b, np.stack([rim(z, g) for z, g in ((0, 1), (.012, 1.012), (.026, 1.005), (.028, 1.), (.046, 1.), (.048, 1.005), (.064, 1.012), (h + .004, 1))], 1), edge, None)
    st = worn('#22525e', '#6d8f92', much=.3, seed=2); strap = lambda path: (b.hard.tube(path, [(0, .011), (.25, .02), (.6, .026), (1, .018)], st, nu=8, nv=26, flat=.4)); post = (.028, .3, h + .035)
    strap([post, (.1, .2, h + .085), (.142, .06, h + .075), (.128, -.06, h + .02), (.122, -.085, h - .01)]); strap([post, (-.05, .22, h + .1), (-.13, .12, h + .12), (-.21, .0, h + .085), (-.235, -.09, h + .03)]); rod(b, (-.235, -.09, h + .03), (-.236, -.12, h + .012), .016, st, n=8); lathe(b, (-.236, -.125, h + .008), [(.001, 0), (.024, 0), (.024, .008), (.001, .01)], st, (.6, 0, 0), n=12)
    rod(b, (.028, .305, h - .01), post, .011, st, n=8); b.hard.ball(post, (.02, .02, .014), st, nu=10, nv=8); fleck(b, [(.13, -.36, .02), (.125, -.33, .03), (.1, -.42, .05), (-.13, .3, .04)], .009)
    return thing(b, 'litter-flip-flop', rough=.75, bump=.5)


@life('litter-crisp-packet', 'max')
def _():
    # An empty crisp packet, 20 cm long, torn open at the top: shiny film with a faded, invented pattern outside and silver inside.
    b = Body(); n, m = 56, 40; u = np.linspace(-1, 1, n)[:, None]; v = np.linspace(-1, 1, m)[None]; W, H = .34, .5; g = np.random.default_rng(5)
    crease = lambda x, y, s: .05 * (np.abs(noise(np.stack([x * 3.2 + y * 1.4, y * 2.6 - x, 0 * x + s], -1), 1.6, 3) - .5) * 2) + .03 * (np.abs(noise(np.stack([x * 9, y * 7, 0 * x + s], -1), 1., 7) - .5) * 2)
    X = W * u * (1 - .08 * (1 - np.abs(v)) * 1.); Y = np.broadcast_to(H * v, (n, m)).copy(); X = np.broadcast_to(X, (n, m)).copy(); puff = .1 * np.sqrt(np.clip(1 - u**2, 0, 1)) * np.sqrt(np.clip(1 - np.clip(v, -1, 1)**2, 0, 1)); gape = .1 * np.sqrt(np.clip(1 - u**2, 0, 1)) * sstep(.1, 1, v); bend = .05 * np.sin(X * 5 + .6) + .07 * Y * Y
    front = np.stack([X, Y - .05 * (v > .9) * np.abs(np.sin(u * 9)), bend + puff * .7 + gape + crease(X, Y, 0.) + .012], -1); back = np.stack([X, Y, bend - puff * .3 + crease(X, Y, 4.) * .7], -1); back[0], back[-1] = front[0] - [0, 0, .004], front[-1] - [0, 0, .004]
    A, B_, C_ = hexc('#b8402f'), hexc('#e0a93a'), hexc('#e9dfc6'); fade = worn('#ffffff', '#ffffff', much=.3)
    def skin(p, uu, vv):
        x, y = (uu * 2 - 1) * W, (vv * 2 - 1) * H; r = np.hypot(x, y + .06); t = np.arctan2(y + .06, x); ray = np.sin(t * 14 + r * 6) > 0; c = np.where(ray[..., None], A, hexc('#a03228')); c = np.where((r < .2)[..., None], B_, c)
        for a_, d, e in ((-.06, -.09, .3), (.05, -.02, 1.1), (.0, -.13, 2.2), (-.03, .02, .8)): X_, Y_ = (x - a_) * math.cos(e) + (y - d) * math.sin(e), -(x - a_) * math.sin(e) + (y - d) * math.cos(e); k = np.hypot(X_ / .085, Y_ / .055); c = np.where((k < 1)[..., None], hexc('#d8b264') * (.85 + .3 * fbm(p, 30, 2))[..., None], c); c = np.where((np.abs(k - 1) < .08)[..., None], hexc('#9c6a2a'), c)
        c = np.where((np.abs(y - .28) < .05)[..., None] & (np.abs(x) < .25)[..., None], C_, c); c = np.where((np.abs(y - .28 - .015 * np.sin(x * 60)) < .012)[..., None] & (np.abs(x) < .2)[..., None], hexc('#7b2a24'), c); seal = np.abs(np.abs(y) - .47) < .03; c = np.where(seal[..., None], hexc('#b9b7b0') * (.8 + .3 * (np.sin(x * 260) > 0))[..., None], c); f = fade(p); return mix(c, hexc('#cfc4b4'), sstep(.35, .75, fbm(p, 5, 9)) * .42) * f
    silver = lambda p, *_: hexc('#a9aba8') * (.7 + .5 * fbm(p, 16, 2))[..., None]; cr = lambda p, *_: np.abs(fbm(p, 14, 3) - .5) * 3 + .2 * fbm(p, 60, 5)
    e = [0, 0, .003]; grid(b, front, skin, cr, share=.3); grid(b, (front - e)[::-1], silver, cr, share=.1); grid(b, back[::-1], lambda p, a, c: skin(p, 1 - a, c), cr, share=.3); grid(b, back + e, silver, cr, share=.1)
    return thing(b, 'litter-crisp-packet', rough=.32, bump=.9)


@life('litter-balloon-and-ribbon', 'max')
def _():
    # A burst party balloon that has lost its air: a wrinkled, half flat rubber skin with its knot, and 40 cm of curled ribbon.
    b = Body(); a = np.linspace(0, 2 * PI, 53)[:, None]; t = np.linspace(0, 1, 44)[None]; r = curve([(0, .001), (.03, .06), (.15, .13), (.4, .175), (.65, .14), (.85, .055), (.95, .018), (1, .014)], t[0])[None]
    D = np.stack([np.cos(a) * np.ones_like(t), np.sin(a) * np.ones_like(t), t * 3 * np.ones_like(a)], -1); w = 1 + .5 * (fbm(D, 2., 3) - .5) + .1 * np.sin(a * 11 + 3 * t) * t**1.5 + .05 * np.sin(a * 23) * t; x, y, z = np.cos(a) * r * w, np.broadcast_to(.5 - t * .42, w.shape), np.sin(a) * r * w * .5; tear = (np.abs(((a - 1.2 + PI) % (2 * PI)) - PI) < .5) & (t < .4); z = np.where(tear, z - .05 * np.sin(np.clip(t / .4, 0, 1) * PI), z)
    red = worn('#c23a52', '#dd9aa2', much=.18, film='#7a7a58'); skin = lambda p, u, v: red(p) * (.8 + .3 * sstep(.0, .5, v))[..., None]; grid(b, np.stack([x, y, z + .055 + .03 * (1 - t)], -1), skin, lambda p, *_: np.abs(np.sin(np.arctan2(p[..., 2] - .06, p[..., 0]) * 16 + fbm(p, 12) * 8)) * .4 + fbm(p, 30, 3) * .5, share=.5)
    ring(b, (0, .078, .055), .016, .009, red, (PI / 2, 0, 0), n=16, m=8); lathe(b, (0, .07, .055), [(.008, -.006), (.022, .008), (.034, .03), (.03, .032), (.012, .012)], red, (PI / 2, .1, 0), n=18)
    k = np.linspace(0, 1, 150); cx = .1 * np.sin(k * 5.) * k**.5 + .03 * np.sin(k * 40) * k; cy = .075 - k * .52 + .02 * np.cos(k * 40); cz = .055 * (1 - sstep(0, .12, k)) + .022 + .02 * np.sin(k * 40 + 1) * sstep(.05, .3, k); C = np.stack([cx, cy, cz], -1); side = np.stack([np.cos(k * 40 + .6) * .5, np.sin(k * 17) * .3, np.full(150, .8)], -1); side /= np.linalg.norm(side, axis=1, keepdims=True)
    rib = worn('#d9b23c', '#e6d6a0', much=.15); grid(b, np.stack([C - side * .011, C + side * .011, C + side * .011 + [.0015, 0, 0], C - side * .011 + [.0015, 0, 0], C - side * .011], 1), rib)
    return thing(b, 'litter-balloon-and-ribbon', rough=.42, bump=.6)


@life('litter-six-pack-rings', 'max')
def _():
    # Six soft plastic rings in one sheet, 20 cm long, that held drink cans: clear plastic gone cloudy and yellow.
    b = Body(); s = .166; r1, r2 = .122, .1665; a = np.linspace(0, 2 * PI, 49); wave = lambda P: P + np.stack([0 * P[..., 0], 0 * P[..., 0], .045 * np.sin(P[..., 0] * 5 + 1) * np.cos(P[..., 1] * 4) + .05 + .02 * np.sin(P[..., 1] * 11 + P[..., 0] * 3)], -1)
    pl = worn('#aeb8ae', '#cfcfba', film='#7f8153', much=.5, scratch=.4); e = .004
    for i in range(3):
        for j in range(2):
            c = np.array([(i - 1) * 2 * s, (j - .5) * 2 * s]); sq = 1 + .035 * np.cos(4 * a); pts = lambda r, z: np.stack([c[0] + np.cos(a) * r * (sq if r > .14 else 1), c[1] + np.sin(a) * r * (sq if r > .14 else 1), np.full(49, z)], -1); grid(b, wave(np.stack([pts(r, z) for r, z in ((r1, -e), (r1, e), (.144, e * 1.3), (r2, e), (r2, -e), (.144, -e * 1.3), (r1, -e))], 1)), pl)
    for i in range(3): x = (i - 1) * 2 * s; k = np.linspace(-.05, .05, 5); grid(b, wave(np.stack([np.stack([x + k, np.full(5, y), np.full(5, z)], -1) for y, z in ((-.012, -e), (-.012, e), (.012, e), (.012, -e), (-.012, -e))], 1)), pl)
    for i in range(2):
        for j in range(2): x, y0 = (i - .5) * 2 * s, (j - .5) * 2 * s; k = np.linspace(-.05, .05, 5); grid(b, wave(np.stack([np.stack([np.full(5, x + d), y0 + k, np.full(5, z)], -1) for d, z in ((-.012, -e), (-.012, e), (.012, e), (.012, -e), (-.012, -e))], 1)), pl)
        x = (i - .5) * 2 * s; th = np.linspace(0, 2 * PI, 17); grid(b, wave(np.stack([np.stack([x + np.cos(th) * r, np.sin(th) * r, np.full(17, z)], -1) for r, z in ((.04, -e), (.04, e), (.076, e), (.076, -e), (.04, -e))], 1)), pl)  # the finger holes between them
    return thing(b, 'litter-six-pack-rings', rough=.3, bump=.4)


@life('litter-lobster-pot', 'max')
def _():
    # A lost lobster creel, 70 cm long: a slatted wooden base, three hoops, green netting with a round way in, and its rope.
    b = Body(); w = aged('#6d5c45', ('#4a3d2e', .45, 10), ('#666b45', .4, 9)); net = aged('#4f6f58', ('#6b6f4a', .5, 10), ('#39503f', .4, 16)); hoop = aged('#3d4a44', ('#6d6f52', .4, 9)); L, W, H = .5, .29, .4
    for x in (-.27, -.135, 0, .135, .27): board(b, (x, 0, .03), (.045, 1, .025), w)
    for y in (-.47, 0, .47): board(b, (0, y, .012), (.62, .05, .025), w)
    arch = lambda y, k, g=1.: np.array([math.cos(k * PI) * W * g * (1 + .06 * math.sin(k * PI)), y, .04 + (math.sin(k * PI)**.8 if 0 < k < 1 else 0) * H * g])
    for y in (-.47, 0, .47): wire(b, [arch(y, k) for k in np.linspace(0, 1, 13)], .014, hoop, 7, 28)
    for k in (.0, .5, 1.): wire(b, [arch(-.47, k), arch(0, k) - [0, 0, .012 * (k == .5)], arch(.47, k)], .012, hoop, 6, 8)
    K = 15  # diamond netting over the hoops
    for sg in (1, -1):
        for i in range(-8, K + 1):
            pts = []
            for j in range(11):
                k = (i + j * .8) / K; k = k if sg == 1 else 1 - k; y = -.47 + .94 * j / 10
                if 0 <= k <= 1: pts.append(arch(y, k, .985 - .05 * math.sin(abs(y) / .47 * PI)))
            if len(pts) > 2: wire(b, pts, .0042, net, 4, max(4, len(pts)))
    for y in (-.47, .47):  # the ends
        for x in np.linspace(-.24, .24, 9): z = .04 + H * max(.02, 1 - (x / .3)**2)**.45; s = .035; wire(b, [(x, y, .04), (x * .97, y, z * .5), (x, y, z)], .004, net, 4, 5)
        for z in np.linspace(.09, .39, 6): x = W * (1 - ((z - .04) / H)**2.2)**.5; wire(b, [(-x, y, z), (0, y, z - .008), (x, y, z)], .004, net, 4, 6)
    cx = np.array([.245, .22, .24]); d = np.array([-.72, 0, .1]); ring(b, cx, .1, .01, aged('#8d8671', ('#6b6f4a', .4, 12)), (0, PI / 2 - .35, 0), n=22, m=6)
    for i in range(10): t = i * PI / 5; u = np.array([.03 * math.sin(t), math.cos(t) * .1, math.sin(t) * .1]); wire(b, [cx + u, cx + u * .8 + d * .12, cx + u * .55 + d * .24], .0038, net, 4, 5)
    ring(b, cx + d * .24, .055, .006, net, (0, PI / 2 - .35, 0), n=16, m=5)
    r = aged('#7e8a8c', ('#5f6748', .45, 14), ('#a59a7c', .3, 12)); g = np.random.default_rng(2); th = np.linspace(0, 5.2 * PI, 40); wire(b, [(0, .47, .44), (.05, .5, .42), (.2, .49, .25), (.36, .4, .05)] + [(.4 + math.cos(x) * (.09 + .012 * math.sin(x * 2.3)), .24 + math.sin(x) * (.12 + .01 * math.sin(x * 1.7)), .014 + .0035 * x) for x in th], .0095, r, 6, 120)
    fleck(b, [(x, y, z) for x, y, z in ((.27, -.3, .045), (.26, -.26, .05), (.14, .42, .045), (-.27, .1, .045), (-.26, .16, .05))], .012)
    q = Body(); chain = lambda k: list(zip(k, k[1:]))
    for y in (-.47, 0, .47): sticks(q, chain([arch(y, k) for k in np.linspace(0, 1, 8)]), .017, hoop); sticks(q, [((-.31, y, .012), (.31, y, .012))], .022, w)
    for x in (-.27, 0, .27): grid(q, [[[x - .024, -.5, .04], [x - .024, .5, .04]], [[x + .024, -.5, .04], [x + .024, .5, .04]]], w); grid(q, [[[x + .024, -.5, .028], [x + .024, .5, .028]], [[x - .024, -.5, .028], [x - .024, .5, .028]]], w)
    sticks(q, [(arch(-.47, k), arch(.47, k)) for k in (0, .5, 1)], .013, hoop); L_ = []
    for s_ in (1, -1):
        for i in range(-3, 6): L_ += [(arch(y0, k0 if s_ == 1 else 1 - k0, .97), arch(y1, k1 if s_ == 1 else 1 - k1, .97)) for y0, y1, k0, k1 in ((-.47, 0, i / 6, i / 6 + .25), (0, .47, i / 6 + .25, i / 6 + .5)) if 0 <= k0 and k1 <= 1]
    for y in (-.47, .47): L_ += [((x, y, .04), (x, y, .04 + H * (1 - (x / .3)**2)**.45)) for x in (-.18, -.06, .06, .18)] + [((-.27, y, .2), (.27, y, .2)), ((-.22, y, .32), (.22, y, .32))]
    sticks(q, L_, .006, net); k = [(.4 + math.cos(t) * .1, .24 + math.sin(t) * .13, .02) for t in np.linspace(0, 2 * PI, 8)]; sticks(q, chain(k) + [((0, .47, .44), (.36, .4, .05))], .016, r); k = [cx + [.03 * math.sin(t), math.cos(t) * .1, math.sin(t) * .1] for t in np.linspace(0, 2 * PI, 7)]; sticks(q, chain(k), .012, hoop)
    return far(q, lambda: thing(b, 'litter-lobster-pot', rough=.85))


@life('litter-oil-drum', 'max')
def _():
    # A 200 litre steel drum, 88 cm high, on its side: two rolling hoops, two screw caps, a deep dent, a rust hole, and blue paint that is flaking off.
    b = Body(); R = .33; rs = aged('#6a4029', ('#3a2a22', .5, 9), ('#96603a', .35, 16), dark=.5); blue = worn('#2c5673', '#6f8c98', much=.25)
    def coat(p, *_): n = fbm(p, 6, 3) * .7 + fbm(p, 26, 5) * .3; e = np.minimum(np.abs(np.abs(p[..., 2] - .5) - .5), np.abs(np.abs(p[..., 2] - .5) - .167)); k = sstep(.47, .52, n + .12 * (1 - sstep(.0, .06, e))); return mix(mix(blue(p), hexc('#8a5636'), sstep(.42, .48, n)), rs(p), k)
    q = [(R - .02, .022), (R - .018, .004), (R, .0), (R + .006, .01), (R + .004, .022), (R - .004, .03), (R - .004, .3), (R + .006, .318), (R + .012, .333), (R + .006, .348), (R - .004, .366), (R - .004, .5), (R - .004, .634), (R + .006, .652), (R + .012, .667), (R + .006, .682), (R - .004, .7), (R - .004, .97), (R + .004, .978), (R + .006, .99), (R, 1.), (R - .018, .996), (R - .02, .978)]
    q = [q[0]] + [x for i in range(len(q) - 1) for x in ([q[i + 1]] if abs(q[i + 1][1] - q[i][1]) < .08 else [(q[i][0], q[i][1] + (q[i + 1][1] - q[i][1]) * k / 5) for k in range(1, 5)] + [q[i + 1]])]
    Q = np.array(q); a = np.linspace(0, 2 * PI, 53)[:, None]; dent = 1 - .24 * np.exp(-(((a - 1.) / .42)**2 + ((Q[:, 1][None] - .56) / .16)**2)) - .05 * np.exp(-(((a - 3.6) / .5)**2 + ((Q[:, 1][None] - .2) / .12)**2)); hole = lambda p: np.hypot(np.arctan2(p[..., 1], p[..., 0]) + 1.7, (p[..., 2] - .82) * 2.6) + .3 * (fbm(p, 14, 6) - .5) < .13
    grid(b, np.stack([np.cos(a) * Q[:, 0] * dent, np.sin(a) * Q[:, 0] * dent, np.broadcast_to(Q[:, 1], dent.shape)], -1), lambda p, *_: np.where(hole(p)[..., None], np.array([.03, .025, .02]), coat(p)), lambda p, *_: fbm(p, 30, 3) * .6 + .3 * sstep(.45, .5, fbm(p, 6, 3) * .7 + fbm(p, 26, 5) * .3), share=.6)
    disc(b, (0, 0, .978), R - .018, (0, 0, 0), coat, crust(30, .3), n=13); disc(b, (0, 0, .022), R - .018, (PI, 0, 0), coat, crust(30, .3), n=13)
    for x, y, r in ((.2, .08, .042), (-.21, -.06, .026)): lathe(b, (x, y, .978), [(r * 1.35, 0), (r * 1.3, .008), (r, .01), (r, .02), (r * .8, .021), (.001, .018)], rs, n=16); board(b, (x, y, .999), (r * 1.5, r * .3, .008), rs)
    g = np.random.default_rng(3); fleck(b, [(math.cos(t) * R, math.sin(t) * R, z) for t, z in zip(g.normal(2.3, .3, 14), g.normal(.45, .13, 14))], .011); T = turned(math.radians(-90), 0, 0) @ turned(0, 0, .5)
    for part in b.hard.parts: part['P'] = part['P'] @ T.T
    return thing(b, 'litter-oil-drum', rough=.8)


@life('litter-fishing-line-and-hook', 'max')
def _():
    # A tangle of lost nylon line, 25 cm wide, with a rusty hook, a lead weight and a swivel still on it. The line is drawn a little thicker than life, so that it can be seen.
    b = Body(); g = np.random.default_rng(11); ln = worn('#8fb5a6', '#c9d6c4', much=.18, film='#7c8258'); ln2 = worn('#a9c2c4', '#d6ded6', much=.12, film='#7c8258')
    for i in range(5):
        c = g.uniform(-.09, .09, 2); r0 = g.uniform(.14, .26); n = 44; th = np.linspace(0, g.uniform(3.2, 5.2) * PI, n) + g.uniform(0, 6); wob = lambda k, s: np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k), g.normal(0, s, k)); x = c[0] + np.cos(th) * (r0 + wob(9, .06)) + wob(6, .05); y = c[1] + np.sin(th) * (r0 + wob(9, .06)) * .85 + wob(6, .05); z = .03 + np.abs(wob(14, .045)) + .012 * i; wire(b, np.stack([x, y, z], -1), .0034, ln if i % 2 else ln2, 4, 170)
    wire(b, [(-.1, -.1, .05), (.05, -.2, .03), (.2, -.16, .02), (.3, -.1, .03), (.36, -.08, .035)], .0034, ln, 4, 30)
    steel = aged('#6d4a38', ('#8d8a80', .45, 14), ('#3d2c24', .35, 20)); H = np.array([.38, -.08, .03]); hk = [(0, 0), (.0, -.11), (.004, -.19), (.03, -.25), (.075, -.262), (.112, -.225), (.12, -.17), (.112, -.125)]; T = turned(.12, -.08, -.35); P = lambda x, y, z=0.: H + T @ np.array([x, y, z]); b.hard.tube([P(*q) for q in hk], [(0, .0085), (.6, .0095), (.85, .008), (1, .0012)], steel, nu=8, nv=44); ring(b, H + T @ np.array([0, .014, 0]), .015, .0058, steel, (.12, -.08, -.35), n=16, m=7); b.hard.tube([P(.119, -.165), P(.105, -.17), P(.088, -.195)], [(0, .007), (.5, .0055), (1, .0008)], steel, nu=6, nv=8)
    lead = aged('#5f6263', ('#8b8c86', .4, 14), ('#77714f', .3, 12)); a, e = np.array([-.36, .2, .035]), np.array([-.24, .1, .035]); spin(b, a, e, [(0, .004), (.05, .014), (.3, .031), (.55, .034), (.85, .018), (1, .006)], lead, n=14); ring(b, e + (e - a) * .1, .012, .004, steel, (0, 0, 0), n=14, m=6); wire(b, [e + (e - a) * .15, (-.15, .06, .05), (0, .02, .07)], .0034, ln, 4, 14)
    brass = aged('#8a7a4a', ('#5f7a6b', .4, 14)); spin(b, (.3, .12, .04), (.34, .16, .04), [(0, .003), (.1, .009), (.5, .011), (.9, .009), (1, .003)], brass, n=10)
    for q, t in (((.29, .11, .04), 0), ((.35, .17, .04), .8)): ring(b, q, .012, .0035, brass, (t, .3, 0), n=14, m=6)
    wire(b, [(.35, .18, .04), (.3, .25, .03), (.15, .22, .05), (0, .1, .06)], .0034, ln2, 4, 20)
    for i in range(10): q = np.array([g.uniform(-.25, .2), g.uniform(-.2, .2), .05]); wire(b, [q, q + [g.uniform(-.04, .04), g.uniform(-.04, .04), .03], q + [g.uniform(-.08, .08), g.uniform(-.08, .08), .02]], .006, aged('#5d5a2c', ('#7d5a34', .5, 30)), 4, 6)  # weed caught in it
    return thing(b, 'litter-fishing-line-and-hook', rough=.35)


@life('litter-plastic-crate', 'max')
def _():
    # A stacking crate of the kind used on quays, 60 cm long: slotted walls, a hand hole at each end, a grid for a floor, and one broken slat.
    b = Body(); c = worn('#34705f', '#86a596', much=.52, scratch=.5); X, Y, Z, t = .335, .5, .5, .026
    for sx in (1, -1):
        for sy in (1, -1): board(b, (sx * (X - .03), sy * (Y - t / 2), Z / 2), (.06, t, Z), c); board(b, (sx * (X - t / 2), sy * (Y - .03 - t / 2), Z / 2), (t, .06, Z), c)
    for sg in (1, -1):
        for z, h in ((.03, .06), (.465, .07)): board(b, (sg * (X - t / 2), 0, z), (t, 2 * Y - .1, h), c); board(b, (0, sg * (Y - t / 2), z), (2 * X - .1, t, h), c)
        board(b, (sg * (X + .008), 0, .49), (.03, 2 * Y + .03, .022), c); board(b, (0, sg * (Y + .008), .49), (2 * X + .03, .03, .022), c)
        for z in (.14, .22, .3, .38): 
            if sg == 1 and z == .3: board(b, (X - t / 2, -.26, z), (t * .8, .38, .036), c); board(b, (X + .012, .2, z - .012), (t * .8, .3, .036), c, (.06, 0, -.09)); continue
            board(b, (sg * (X - t / 2), 0, z), (t * .8, 2 * Y - .1, .036), c)
        for y in np.linspace(-.32, .32, 5): board(b, (sg * (X - t / 2), y, .25), (t * 1.15, .03, .4), c)
        for z in (.14, .22): board(b, (0, sg * (Y - t / 2), z), (2 * X - .1, t * .8, .036), c)
        for x in (-.13, .13): board(b, (x, sg * (Y - t / 2), .25), (.03, t * 1.15, .4), c)
        for x in (-.225, .225): board(b, (x, sg * (Y - t / 2), .34), (.17, t * .8, .16), c)
        board(b, (0, sg * (Y - t / 2), .29), (.26, t * .8, .06), c); board(b, (0, sg * (Y - t / 2), .415), (.24, t * 1.5, .03), c)
    for x in np.linspace(-.28, .28, 8): board(b, (x, 0, .02), (.026, 2 * Y - .04, .022), c)
    for y in np.linspace(-.44, .44, 12): board(b, (0, y, .02), (2 * X - .04, .026, .018), c)
    g = np.random.default_rng(4); fleck(b, [(X + .002, g.uniform(-.4, .1), g.uniform(.03, .16)) for _ in range(12)] + [(g.uniform(-.25, .25), Y + .002, g.uniform(.02, .08)) for _ in range(6)], .011)
    for i in range(7): q = np.array([X - .02, -.4 + i * .05, .49]); wire(b, [q, q + [.03, .01, -.05], q + [.045, .02 * (i % 3), -.14 - .03 * (i % 3)]], .006, aged('#5d5a2c', ('#7a6a35', .4, 30)), 4, 7)
    return thing(b, 'litter-plastic-crate', rough=.55, bump=.5)


@life('litter-food-tray', 'max')
def _():
    # A foam food tray, 23 cm long, stained yellow: a flat floor pressed with small squares, sloping sides, one corner snapped off, and a rag of clear film.
    b = Body(); n = 73; a = np.linspace(0, 2 * PI, n); f = lambda k, e=.36: np.sign(k) * np.abs(k)**e; ex, ey = f(np.cos(a)), f(np.sin(a)); foam = worn('#c9be9f', '#d8cfb4', much=.42, film='#8d8a5c', scratch=.1)
    rows = [(.001, .001, .012), (.12, .15, .012), (.25, .4, .012), (.268, .42, .018), (.3, .455, .075), (.312, .467, .09), (.33, .488, .096), (.34, .5, .088), (.338, .498, .078), (.325, .482, .074), (.28, .435, .006), (.262, .415, 0), (.12, .15, 0), (.001, .001, 0)]; P = np.stack([np.stack([ex * x, ey * y, np.full(n, z)], -1) for x, y, z in rows], 1)
    cut = lambda Q: np.maximum(0, Q[..., 0] * .8 + Q[..., 1] * .6 - (.4 + .02 * np.sin(Q[..., 0] * 90) + .012 * np.sin(Q[..., 1] * 210))); k = cut(P); P[..., 0] -= k * .8; P[..., 1] -= k * .6; P[..., 2] += .02 * np.sin(P[..., 1] * 3 + 1) + .03 * (P[..., 0] / .34)**2 * (P[..., 1] > 0)
    waffle = lambda p, *_: .5 * ((np.maximum(np.abs((p[..., 0] * 22) % 1 - .5), np.abs((p[..., 1] * 22) % 1 - .5)) > .4) & (np.abs(p[..., 0]) < .25) & (np.abs(p[..., 1]) < .4)) + .35 * cells(p, 70, 4) + .1; grid(b, P, foam, waffle)
    u = np.linspace(0, 1, 22)[:, None]; v = np.linspace(0, 1, 16)[None]; X = -.33 + .34 * v + .03 * np.sin(u * 14); Y_ = -.46 + .55 * u + .05 * np.sin(v * 8); Z_ = .1 - .05 * np.sin(v * PI) + .03 * np.sin(u * 17 + v * 9) * v + .02 * np.sin(u * 31) * (1 - v); Q = np.stack([np.broadcast_to(X, Z_.shape), np.broadcast_to(Y_, Z_.shape), Z_], -1); film = worn('#aebbb4', '#d3d9d0', much=.2, scratch=.6); fc = lambda p, *_: np.abs(fbm(p, 12, 3) - .5) * 3
    grid(b, np.concatenate([Q, Q[:, ::-1] - [0, 0, .0025]], 1), film, fc); fleck(b, [(.3, -.2, .1), (.31, -.17, .09), (-.1, -.49, .1), (.1, .2, .02), (.13, .23, .02)], .008)
    return thing(b, 'litter-food-tray', rough=.6, bump=.7)


@life('litter-toothbrush', 'max')
def _():
    # A plastic toothbrush, 19 cm long: a bent neck, a softer grip let into the handle, and bristles that are splayed and brown.
    b = Body(); body = worn('#b9bdb4', '#cfcab4', much=.5, film='#7d7b52'); grip = worn('#2f7d94', '#7fa9ae', much=.25, seed=4); path = [(0, -.5, .02), (0, -.35, .024), (.0, -.12, .034), (0, .06, .03), (0, .2, .018), (0, .32, .022), (0, .5, .024)]
    b.hard.tube(path, [(0, .012), (.03, .027), (.2, .033), (.42, .038), (.55, .03), (.68, .017), (.78, .018), (.84, .03), (.9, .034), (.97, .026), (1, .004)], body, nu=16, nv=80, flat=.62); b.hard.tube([(0, -.42, .036), (0, -.3, .042), (.0, -.12, .053), (0, .02, .05), (0, .07, .043)], [(0, .003), (.12, .017), (.5, .023), (.85, .019), (1, .003)], grip, nu=12, nv=40, flat=.45)
    for i in range(7): y = -.33 + i * .05; b.hard.tube([(-.02, y, .05 + .0008 * i), (0, y + .004, .0585 + .0012 * i), (.02, y, .05 + .0008 * i)], [(0, .003), (.5, .005), (1, .003)], grip, nu=6, nv=8)
    g = np.random.default_rng(6); br = [aged('#a99d78', ('#6f6644', .5, 30)), aged('#5f8f93', ('#6f6644', .5, 30)), aged('#c3b995', ('#77704c', .5, 30))]
    for i in range(10):
        for j in range(4):
            if g.random() < .06: continue
            x, y = (j - 1.5) * .0135 * (1 if 0 < i < 9 else .7), .355 + i * .0138; e = np.array([x * 1.9 + g.normal() * .008, y + (y - .417) * .35 + g.normal() * .008, .098 + g.normal() * .005]); spin(b, (x, y, .038), e, [(0, .0052), (.5, .0056), (.98, .0074), (1, .001)], br[1 if j in (0, 3) and i % 3 else (0 if i % 2 else 2)], n=6)
    fleck(b, [(.03, -.1, .03), (.028, -.07, .035), (-.03, -.26, .02), (.02, .1, .025)], .008)
    return thing(b, 'litter-toothbrush', rough=.45, bump=.5)


@life('litter-glass-bottle', 'max')
def _():
    # A green glass bottle, 30 cm long, on its side: rubbed dull by sand, with silt inside, a chipped lip, and barnacles and tube worms on it.
    b = Body(); q = [(.001, -.47), (.06, -.475), (.1, -.495), (.118, -.5), (.126, -.485), (.127, -.42), (.126, .06), (.121, .11), (.1, .165), (.068, .215), (.05, .26), (.046, .32), (.044, .43), (.052, .434), (.054, .455), (.052, .478), (.047, .482), (.046, .497), (.042, .5), (.034, .497), (.032, .44), (.001, .42)]
    Q = np.array(q); d = [Q[0]]
    for p0, p1 in zip(Q, Q[1:]): k = max(1, int(abs(p1[1] - p0[1]) / .05)); d += [p0 + (p1 - p0) * (i + 1) / k for i in range(k)]
    def glass(p, u, v):
        c = hexc('#2f5a3a') * (.75 + .5 * fbm(p, 6, 2))[..., None]; c = mix(c, hexc('#5d8a66'), sstep(.25, .6, np.abs(p[..., 0]) / .13) * .45); c = mix(c, hexc('#6a6444'), (1 - sstep(-.07, -.02, p[..., 2] + .02 * np.sin(p[..., 1] * 9))) * (p[..., 1] < .2) * .65); c = mix(c, hexc('#8fa892'), sstep(.5, .72, fbm(p, 9, 7)) * .5); c = mix(c, hexc('#7a7a4c'), sstep(.55, .7, fbm(p, 7, 17)) * .55); return np.where((p[..., 1] > .43)[..., None] & (v > .93)[..., None], c * .3, c)
    lathe(b, (0, 0, 0), d, glass, (-PI / 2, 0, 0), n=40, bump=lambda p, *_: fbm(p, 50, 3) * .4 + .5 * sstep(.5, .72, fbm(p, 9, 7))); g = np.random.default_rng(9)
    fleck(b, [(math.sin(t) * .125, y, math.cos(t) * .125) for t, y in zip(g.normal(.7, .35, 22), g.normal(-.2, .1, 22))], .013); tw = aged('#c9c2ac', ('#9a9078', .4, 40))
    for y0, t0 in ((-.05, -.4), (.02, .2), (-.35, -.7)): wire(b, [(math.sin(t0 + .5 * math.sin(k * 5)) * .127, y0 + k * .14, math.cos(t0 + .5 * math.sin(k * 5)) * .127) for k in np.linspace(0, 1, 12)], .0055, tw, 6, 22)
    return thing(b, 'litter-glass-bottle', rough=.3, bump=.5)


@life('litter-takeaway-cup', 'max')
def _():
    # A paper coffee cup, 15 cm high, on its side: squashed, with a pale plastic lid coming off and an invented pattern of leaves on it.
    b = Body(); a = np.linspace(0, 2 * PI, 57)[:, None]; q = np.array([(.001, .03), (.19, .03), (.2, .0), (.206, .004), (.212, .04), (.225, .15), (.24, .3), (.255, .45), (.27, .6), (.285, .75), (.293, .84), (.303, .845), (.303, .865), (.29, .868), (.268, .8), (.232, .5), (.183, .07), (.001, .06)]); h = q[:, 1][None]
    dent = 1 - .3 * np.exp(-(((a - 1.) / .5)**2 + ((h - .52) / .2)**2)) - .12 * np.exp(-(((a - 4.4) / .4)**2 + ((h - .7) / .15)**2)) + .012 * np.sin(a * 13 + h * 11); paper = worn('#d9cfb8', '#e6decb', much=.36, film='#8a8458', scratch=.15)
    def art(p, u, v):
        z = np.interp(v, np.linspace(0, 1, len(q)), q[:, 1]); out = v < .74; t = u * 14; c = paper(p); band = (z > .2) & (z < .68) & out; row = np.floor((z - .2) / .12); X, Y = ((t + row * .5) % 1 - .5), ((z - .2) / .12) % 1 - .5; s = np.where(row % 2 == 0, 1, -1); U, V = X * .8 + s * Y * .6, -s * X * .6 + Y * .8; leaf = (np.abs(V) < .2 * np.cos(np.clip(U / .46, -1, 1) * PI / 2)) & (np.abs(U) < .46); rub = sstep(.35, .6, fbm(p, 9, 6)); g_ = mix(np.broadcast_to(hexc('#a5683d'), p.shape), paper(p), 1 - rub * .85); c = np.where(band[..., None], g_, c); return np.where((band & leaf)[..., None], mix(hexc('#efe3c8') * np.ones(3), paper(p), .4), c) * (1 - .35 * (v > .8))[..., None]
    grid(b, np.stack([np.cos(a) * q[:, 0] * dent, np.sin(a) * q[:, 0] * dent, np.broadcast_to(q[:, 1], dent.shape)], -1), art, lambda p, *_: np.abs(fbm(p, 16, 3) - .5) * 2 + .1, share=.6); m = len(b.hard.parts)
    lid = worn('#cfcdc4', '#e2e0d8', much=.3, film='#8a8458'); lathe(b, (0, 0, 0), [(.292, -.045), (.314, -.045), (.32, -.03), (.314, -.005), (.3, .0), (.29, .01), (.282, .075), (.272, .085), (.258, .08), (.25, .035), (.24, .03), (.12, .032), (.001, .034)], lid, n=50); board(b, (0, .215, .034), (.06, .018, .006), aged('#1d1b18')); lathe(b, (0, -.12, .033), [(.02, 0), (.018, .006), (.001, .007)], lid, n=12); T = turned(.42, .12, 0)
    for part in b.hard.parts[m:]: part['P'] = part['P'] @ T.T + [0, -.04, .93]
    fleck(b, [(math.cos(t) * .245, math.sin(t) * .245, z) for t, z in ((2.4, .3), (2.55, .36), (2.7, .28), (2.5, .45))], .011); T = turned(math.radians(-80), 0, 0) @ turned(0, 0, .6)
    for part in b.hard.parts: part['P'] = part['P'] @ T.T
    return thing(b, 'litter-takeaway-cup', rough=.6, bump=.8)

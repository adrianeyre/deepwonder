"""Rays, the dugong and the sea snake of the tropical reef, for issue #340."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, sstep
from body import Joints
from sculpt import Clay, V, along, blade, cone, finish, fuse, join, orb, push, scales, skin, tube
from sculpted import lattice, line_to, over

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


def warp(p, f, by, seed=1): return p + (np.stack([fbm(p, f, seed + i, 3) for i in range(3)], 1) - .5) * by


def disc(m, half, front, back, high, arch, k=.006, lift=.6):
    """The flat body of a ray. front and back give its edges at each place out from the middle, high how thick it is along
    the middle from front to back, and arch how far up its middle is, both as far out as they go."""
    def f(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z); x = np.abs(X) / half; yf = curve(front, np.clip(x, 0, 1).ravel()).reshape(X.shape); yb = curve(back, np.clip(x, 0, 1).ravel()).reshape(X.shape); c = np.clip((yf - Y) / np.maximum(yf - yb, 1e-4), 0, 1); t = curve(high, c.ravel()).reshape(X.shape) * np.sqrt(np.maximum(1 - x**2, 0)) * (1 - .55 * sstep(.15, .9, x)) * np.clip(c * (1 - c) * 18, 0, 1)**.5 + .0012
        z = curve(arch, np.clip(x, 0, 1).ravel()).reshape(X.shape); out = np.maximum(np.maximum(Y - yf, yb - Y), (np.abs(X) - half)); return np.maximum(np.abs(Z - z - lift * t) - t, out * .8)
    lo, hi = min(v for _, v in back), max(v for _, v in front); top = max(v for _, v in high) + .03; return m.put(f, V(-half, lo, -top), V(half, hi, top), k)


@life('ribbontail-ray')
def _(name):
    # Taeniura lymma: a long oval disc, orange-brown with bright blue spots, yellow eyes that stand up high with a large hole behind each, and a thick tail with a blue stripe along each side, a fold under it and a white tip.
    m = Clay((-.18, -.5, -.05), (.18, .52, .09), .0016)
    front = [(0, .5), (.15, .497), (.35, .478), (.55, .443), (.75, .392), (.9, .335), (1, .285)]; back = [(0, .09), (.15, .085), (.35, .1), (.55, .135), (.75, .18), (.9, .235), (1, .28)]
    disc(m, .17, front, back, [(0, .003), (.1, .009), (.25, .017), (.4, .021), (.6, .0185), (.8, .012), (1, .006)], [(0, 0), (1, 0)])
    m.ball((0, .32, .014), (.034, .11, .017), .03); m.ball((.03, .375, .03), (.0155, .023, .0165), .014, mirror=True); m.ball((.034, .345, .0275), (.011, .0115, .006), .005, ('X', -24), cut=True, mirror=True)
    m.limb([(0, .16, .006), (0, .06, .006), (0, -.08, .006), (0, -.25, .005), (0, -.4, .004), (0, -.5, .003)], [.021, .0165, .0125, .0085, .0052, .0026], .016); m.ball((.036, .088, .001), (.017, .042, .0055), .012, ('Z', 14), mirror=True)
    body = m.mesh(name); fuse(body, blade('fold', 1.25, [(0, V(0, -.06, -.002), V(0, -.06, -.008), .0024), (.2, V(0, -.14, .0), V(0, -.14, -.0195), .002), (.6, V(0, -.32, .002), V(0, -.32, -.0185), .0016), (.9, V(0, -.45, .002), V(0, -.45, -.012), .0012), (1, V(0, -.492, .002), V(0, -.492, -.003), .0008)], nu=20, nv=50), .003, 4)
    bits = [body]
    for i, y in enumerate((-.035, -.07)): bits.append(cone(6, (0, y + .02, .016 - .002 * i), (0, y - .04, .022 - .002 * i), .0032, .8, nu=8, nv=7))
    for sg in (1, -1): bits.append(orb(5, (sg * .0385, .378, .0335), (.0075, .0125, .0095), turn=sg * 14))
    def paint(k):
        p, n = k.p, k.n; ax = np.abs(p[:, 0]); x, y, z = p.T; sym = np.stack([ax, y, z], 1); top = sstep(-.25, .1, n[:, 2]); tl = sstep(.1, .05, y) * sstep(.022, .016, ax); rim = curve(front, np.clip(ax / .17, 0, 1)) - y
        c = mix(flat(p, '#c08c3c'), hexc('#8f6a33'), sstep(.3, .7, fbm(p, 9, 2) + .25 * (1 - ax / .1) - .1)); c = over(c, '#d9a24a', .5 * sstep(.11, .17, ax + .03 * (fbm(p, 20, 4) - .5)) * (1 - tl)); c = over(c, '#6c5230', .3 * sstep(.5, .7, fbm(p, 40, 6)))
        q = warp(p, 30, .006); d1 = sstep(.3, .23, cells(q * [1, 1, .2], 42, 5)) * sstep(.25, .38, fbm(p, 15, 7)); d2 = sstep(.27, .2, cells(q * [1, 1, .2] + 5, 64, 15)) * .9; spot = np.maximum(d1, d2) * (1 - tl) * sstep(.0, .012, rim) * top; c = over(c, '#1f5fae', .55 * sstep(0, .5, spot)); c = over(c, '#3d9be8', spot)
        stripe = tl * np.exp(-((z - .0085 * (1 - sstep(.1, -.5, y) * .5)) / .0032)**2) * (n[:, 2] > -.4) * sstep(.2, .6, np.abs(n[:, 0])); c = over(c, '#9d7a42', .5 * tl); c = over(c, '#3f97df', .92 * stripe); under = sstep(.05, -.3, n[:, 2]) * (1 - k.of(1)); c = over(c, '#f2ece1', under * (1 - .5 * tl)); c = over(c, '#c9bda7', .5 * under * sstep(.02, .0, rim) * (1 - tl)); fold = k.of(1.25) * (z < -.004); c = over(c, '#4a5a68', .6 * fold); c = over(c, '#f4f5f4', sstep(-.455, -.475, y))
        mouth = np.exp(-(np.hypot((y - .432) / .5, np.maximum(ax - .017, 0)) / .0034)**2) * under; c = over(c, '#6b4a41', .8 * mouth)
        for i in range(5): d = along(sym, [(.05 - .003 * i, .375 - .021 * i, -.014), (.064 - .004 * i, .369 - .021 * i, -.012)])[0]; c = over(c, '#8d7566', .8 * sstep(.003, .0012, d * 1.) * under + .0)
        e = np.linalg.norm((sym - [.034, .345, .031]) / [1, 1, .8], axis=1); c = over(c, '#2b2017', .9 * sstep(.0125, .008, e) * (k.part < 4)); c = over(c, '#e0a23c', .7 * sstep(.024, .014, np.linalg.norm(sym - [.032, .38, .038], axis=1)) * (k.part < 4)); eyes = k.of(5); w = np.hypot((y - .378) / .0062, (z - .0325) / .0042); ec = mix(flat(p, '#0a0907'), hexc('#e8b53a'), sstep(.85, 1.1, w)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#e9dfc8', k.of(6))
        return c, (.0003 * fbm(p, 260, 3, 2) + .0006 * fbm(p, 50, 4, 3)) * (1 - eyes), (.42 + .1 * fbm(p, 20, 7)) * (1 - eyes) + .1 * eyes
    return finish(name, join(bits), paint, detail=lambda p: np.maximum(.8 * (np.linalg.norm(np.stack([np.abs(p[:, 0]) - .034, p[:, 1] - .365, p[:, 2] - .03], 1), axis=1) < .035), .5 * (p[:, 1] < .08)))


@life('spotted-eagle-ray', 'x')
def _(name):
    # Aetobatus ocellatus: wide pointed wings, a head that stands out with a flat bill under the snout, dark skin with white spots, a white underside, and a tail like a whip, much longer than the body.
    m = Clay((-.5, -.96, -.09), (.5, .36, .12), .003)
    front = [(0, .2), (.1, .2), (.18, .185), (.3, .155), (.45, .105), (.6, .048), (.75, -.018), (.88, -.085), (.96, -.14), (1, -.175)]; back = [(0, -.2), (.1, -.205), (.2, -.19), (.32, -.155), (.45, -.125), (.6, -.118), (.75, -.13), (.88, -.155), (.96, -.172), (1, -.18)]
    disc(m, .5, front, back, [(0, .01), (.12, .032), (.3, .048), (.5, .045), (.75, .029), (1, .009)], [(0, 0), (.25, .004), (.55, .01), (1, .0)], lift=.12)
    m.ball((0, .2, .008), (.062, .095, .05), .035); m.ball((0, .29, -.014), (.041, .052, .013), .018); m.ball((.05, .225, .012), (.02, .034, .024), .02, mirror=True); m.ball((.063, .19, .018), (.012, .019, .012), .008, cut=True, mirror=True); m.ball((0, .05, .03), (.07, .17, .03), .05)
    m.limb([(0, -.15, .008), (0, -.24, .012), (0, -.34, .012), (0, -.55, .008), (0, -.77, .004), (0, -.96, .0)], [.03, .015, .0085, .0062, .0048, .0032], .03)
    m.ball((.045, -.215, .002), (.03, .055, .0075), .016, ('Z', 12), mirror=True); m.ball((0, -.215, .034), (.0055, .03, .022), .01, ('X', -24)); body = m.mesh(name)
    push(body, lambda p, n, o: -.0045 * np.exp(-((np.hypot((p[:, 1] - .245) / .7, np.maximum(np.abs(p[:, 0]) - .03, 0))) / .004)**2) * (n[:, 2] < -.2)); ex = skin(body, .237, .014, .006); bits = [body]
    bits.append(cone(6, (0, -.25, .018), (0, -.325, .0265), .0042, .6, nu=8, nv=7)); bits.append(cone(6, (0, -.262, .02), (0, -.305, .031), .0036, .6, nu=8, nv=7))
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - .005), .237, .0135), (.009, .0115, .0115), turn=sg * 12))
    def paint(k):
        p, n = k.p, k.n; ax = np.abs(p[:, 0]); x, y, z = p.T; sym = np.stack([ax, y, z], 1); t = np.clip(ax / .5, 0, 1); rim = np.minimum(curve(front, t) - y, y - curve(back, t)); under = sstep(.12, -.12, n[:, 2] + .5 * (y > .16) * (z + .002) / .03 * (ax < .09)); tail = sstep(-.23, -.26, y) * (ax < .05)
        c = mix(flat(p, '#3a3f4a'), hexc('#252932'), fbm(p, 6, 2)); c = over(c, '#4d4a4c', .5 * sstep(.45, .7, fbm(p * [1, .5, 1], 11, 3))); q = warp(p, 14, .012) * [1, 1, .1]; a = cells(q, 31, 5); on = sstep(.27, .2, a) * (1 - tail) * sstep(.004, .014, rim + (y > .19) * .1) * sstep(.27, .22, y); ring = sstep(.4, .33, a) * (1 - sstep(.27, .2, a)) * (1 - tail); c = over(c, '#15181e', .35 * ring); c = over(c, '#eef0ee', on * (1 - .2 * fbm(p, 40, 8)))
        b = mix(flat(p, '#f3f2ee'), hexc('#dfddd8'), sstep(.4, .7, fbm(p, 7, 12))); edge = sstep(.05, .012, rim + .01 * (fbm(p, 30, 4) - .5)) * sstep(.14, .3, ax); worm = np.abs(fbm(warp(p, 20, .02), 46, 9, 2) - .5); b = over(b, '#2b2f38', edge * sstep(.03, .07, worm) * .95); b = over(b, '#4a4e57', .8 * sstep(.012, .0, rim) * (ax > .1)); m_ = np.exp(-(np.hypot((y - .245) / .7, np.maximum(ax - .03, 0)) / .0045)**2); b = over(b, '#6e4f4a', .8 * m_ * (y > .2))
        for i in range(5): d = along(sym, [(.05 + .004 * i, .165 - .032 * i, -.04), (.075 + .004 * i, .16 - .032 * i, -.035)])[0]; b = over(b, '#8d8683', .8 * sstep(.018, .012, np.abs(z + .036)) * sstep(.0042, .002, np.where((ax > .048) & (ax < .085), np.abs(y - (.165 - .032 * i - .18 * (ax - .05))), 9)))
        c = c + (b - c) * (under * (1 - tail))[:, None]; c = over(c, '#17191d', .85 * tail); hole = np.linalg.norm((sym - [.064, .19, .02]) / [1.3, 1.5, 1], axis=1); c = over(c, '#0e0f12', .9 * sstep(.012, .008, hole) * (k.part < 4)); eyes = k.of(5); ec = mix(flat(p, '#08090b'), hexc('#8b8f94'), sstep(.22, .27, k.u)); ec = over(ec, '#101216', sstep(.36, .44, k.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#d8d2c2', k.of(6))
        return c, (.0008 * fbm(p, 60, 4, 3)) * (1 - eyes), (.4 + .1 * fbm(p, 14, 7)) * (1 - eyes) + .1 * eyes
    return finish(name, join(bits), paint, detail=lambda p: np.maximum(.75 * (p[:, 1] > .14) * (np.abs(p[:, 0]) < .09), .6 * (p[:, 1] < -.24)))


@life('dugong')
def _(name):
    # Dugong dugon: a stout grey-brown body, a broad flat muzzle that turns down for grazing, nostrils on top that close, tiny eyes, short paddles with no nails, no fin on its back, and a tail like a dolphin's.
    W = [(0, .03), (.012, .041), (.04, .05), (.08, .055), (.13, .062), (.18, .075), (.25, .098), (.34, .119), (.44, .124), (.55, .108), (.66, .079), (.77, .05), (.87, .027), (.95, .017), (1, .012)]; U = [(0, .018), (.012, .028), (.04, .041), (.08, .051), (.13, .059), (.18, .068), (.25, .084), (.34, .1), (.44, .107), (.55, .097), (.66, .076), (.77, .053), (.87, .033), (.95, .022), (1, .014)]; D = [(0, .02), (.012, .032), (.04, .045), (.08, .05), (.13, .055), (.18, .067), (.25, .09), (.34, .111), (.44, .117), (.55, .102), (.66, .074), (.77, .049), (.87, .03), (.95, .02), (1, .013)]; C = [(0, -.05), (.05, -.034), (.1, -.014), (.18, -.002), (.3, 0), (1, .004)]
    span = (.49, -.42); S_ = lambda y: np.clip((span[0] - y) / (span[0] - span[1]), 0, 1)
    m = Clay((-.14, -.43, -.17), (.14, .52, .13), .0019); m.loft(span, W, U, D, C, 2.05)
    m.ball((0, .462, -.07), (.056, .03, .037), .016, ('X', 24)); m.ball((.033, .452, -.084), (.026, .027, .026), .012, mirror=True); m.ball((0, .425, -.082), (.032, .035, .018), .012)  # the flat muzzle, its two pads and the chin
    m.ball((.013, .466, -.0135), (.0052, .0075, .006), .004, ('X', -35), cut=True, mirror=True); body = m.mesh(name)
    pec = [(0, (.07, .27, -.05), (.078, .195, -.045), .0165), (.35, (.115, .262, -.085), (.115, .185, -.08), .0125), (.7, (.152, .228, -.118), (.142, .168, -.11), .0085), (.93, (.17, .193, -.135), (.157, .16, -.128), .005), (1, (.171, .18, -.136), (.162, .163, -.132), .003)]
    fluke = [(0, (.002, -.36, .005), (.002, -.452, .005), .013), (.25, (.048, -.385, .005), (.036, -.468, .005), .0095), (.6, (.105, -.43, .005), (.09, -.478, .005), .006), (.9, (.147, -.472, .005), (.138, -.495, .005), .0034), (1, (.155, -.488, .005), (.15, -.498, .005), .002)]
    fuse(body, blade('pec', 1, pec, mirror=True, tip=.25) + blade('fluke', 2, fluke, mirror=True), .016, 14); lip = line_to([(.474, -.103), (.452, -.107), (.43, -.098), (.408, -.083), (.398, -.074)])
    def folds(p, n, o):
        b = o[:, 0] < .5; out = -.0028 * np.exp(-(lip(p) / .0022)**2)
        for y, a, w in ((.36, .2, .004), (.338, .25, .0045), (.315, .3, .005), (.39, -.1, .0035), (.29, .3, .005)): out = out - .0026 * np.exp(-((p[:, 1] - y - a * p[:, 2] - .006 * (fbm(p, 12, 3) - .5)) / w)**2) * sstep(.065, -.02, p[:, 2])
        return b * (out + .0022 * (fbm(p * [1, .5, 1], 13, 8, 3) - .5) + .0007 * (fbm(p, 90, 5, 2) - .5))
    push(body, folds); EYE = (.4, .0025); ex = skin(body, *EYE, .003); bits = [body]; g = np.random.default_rng(3)
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - .0028), *EYE), (.0042, .0055, .0055), turn=sg * 20))
    for i in range(70):  # short bristles on the muzzle
        x, z = g.uniform(-.05, .05), g.uniform(-.1, -.05); a = V(x, .487 - 2.2 * x * x - .12 * abs(z + .07), z); bits.append(cone(7, a, a + V(x * .12, .011, -.003), .0006, nu=3, nv=3))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); sym = np.stack([ax, y, z], 1); up = sstep(-.6, .5, n[:, 2] * .7 + z / .15 + (fbm(p, 6, 2) - .5) * .7); c = mix(flat(p, '#b3a08c'), hexc('#837263'), up); c = over(c, '#9c8a76', .5 * sstep(.45, .7, fbm(p, 10, 3))); c = over(c, '#6a5c50', .35 * sstep(.5, .72, fbm(p * [1, .5, 1], 17, 4)) * up)
        muz = sstep(.44, .475, y) * sstep(-.03, -.055, z); c = over(c, '#c7a592', .5 * muz * sstep(.35, .6, fbm(p, 40, 7))); c = over(c, '#3b302a', .85 * sstep(.0032, .001, lip(p)) * (k.part < .5) * sstep(.39, .4, y)); c = over(c, '#2a2320', .92 * sstep(.0105, .006, np.linalg.norm((sym - [.013, .467, -.0135]) / [1, 1.2, 1], axis=1)))
        for i in range(15):  # pale scars from tusks and boats, in short lines
            r = np.random.default_rng(i); a = V(r.uniform(-.1, .1), r.uniform(-.25, .28), .09); d = V(r.uniform(-.3, .3), r.uniform(-1, 1), 0); d /= np.linalg.norm(d); b = a + d * r.uniform(.02, .07); t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); q = (p - a - t[:, None] * (b - a)) * [1, 1, 0]; c = over(c, '#cfc1b1', .4 * np.exp(-(np.linalg.norm(q, axis=1) / .0011)**2) * (z > .02))
        e = np.linalg.norm((sym - [ex, *EYE]) / [1, 1.25, 1], axis=1); c = over(c, '#4b4038', .7 * sstep(.0115, .006, e) * (k.part < .5)); eyes = k.of(5); ec = mix(flat(p, '#080706'), hexc('#2f2119'), sstep(.24, .3, k.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#cdbfae', k.of(7)); fin = k.of(1) + k.of(2); c = over(c, '#75665a', .4 * fin * sstep(.5, 1, k.v)); w = fbm(warp(p, 50, .006), 120, 5, 2)
        return c, (.0007 * w + .0009 * fbm(p, 45, 4, 3)) * (1 - eyes), (.5 + .1 * w) * (1 - eyes) + .1 * eyes
    J = Joints()
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('fore' + s, (sg * .078, .235, -.05), (0, 1, .3 * sg), amp=sg * .22, bias=sg * .1, phase=.4, freq=.5, rest=-sg * .15)
    def moves(p):
        out = np.zeros((len(p), 3)); far = np.abs(p[:, 0]) - curve(W, S_(p[:, 1])) * np.sqrt(np.clip(1 - ((p[:, 2]) / .115)**2, .05, 1)); low = (p[:, 2] < -.035) & (p[:, 1] > .14) & (p[:, 1] < .29)
        for sg, s in ((1, 'r'), (-1, 'l')): on = low & (p[:, 0] * sg > 0) & (far > -.004); w = J.weigh(far, [(-.004, .024, 'fore' + s)]); out[on] = w[on]
        return out
    return finish(name, join(bits), paint, rig=(J, moves), thin=(7,), detail=lambda p: np.maximum(.75 * sstep(.37, .4, p[:, 1]), .3 * (np.abs(p[:, 0]) > .13)))


@life('olive-sea-snake')
def _(name):
    # Aipysurus laevis: thick for a sea snake, golden brown above and paler below, with large smooth scales, big plates on a short head, and a tail flattened into a paddle.
    W = [(0, .0052), (.006, .0085), (.016, .0115), (.03, .0132), (.045, .0135), (.065, .0125), (.1, .013), (.2, .0165), (.4, .0205), (.6, .02), (.78, .0155), (.87, .0115), (.9, .0075), (.93, .0038), (.97, .0026), (1, .0016)]; U = [(0, .0042), (.006, .0072), (.016, .0098), (.03, .0115), (.045, .012), (.065, .0125), (.1, .014), (.2, .019), (.4, .024), (.6, .0235), (.78, .019), (.87, .0155), (.9, .017), (.93, .0205), (.97, .0205), (.99, .014), (1, .005)]; D = [(0, .004), (.006, .0066), (.016, .0085), (.03, .0098), (.045, .0105), (.065, .012), (.1, .014), (.2, .019), (.4, .024), (.6, .0235), (.78, .0185), (.87, .0145), (.9, .0155), (.93, .019), (.97, .019), (.99, .013), (1, .005)]
    span = (.5, -.5); S_ = lambda y: np.clip(.5 - y, 0, 1); m = Clay((-.024, -.5, -.03), (.024, .505, .03), .00095); m.loft(span, W, U, D, [(0, 0), (1, 0)], 2.15); m.ball((.0045, .497, .0035), (.0011, .0014, .0011), .0008, cut=True, mirror=True)
    body = m.mesh(name); lip = line_to([(.502, -.0006), (.49, -.0018), (.478, -.0032), (.466, -.0024)]); push(body, lambda p, n, o: -.0009 * np.exp(-(lip(p) / .0008)**2) * (p[:, 1] > .465)); EYE = (.4825, .0042); ex = skin(body, *EYE, .002); bits = [body]
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - .0011), *EYE), (.0016, .0021, .0021), nu=20, nv=12))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); s = S_(y); r = curve(U, s); up = np.clip(z / np.maximum(r, 1e-4), -1, 1); ring = np.arctan2(ax, z + 1e-9) * np.maximum(r, .008); sym = np.stack([ax, y, z], 1); head = sstep(.452, .462, y); tail = sstep(-.385, -.4, y)
        e, who = lattice(y, ring, .0062, .92); eh, wh = scales(sym, .0062, 4, .7); edge = e * (1 - head) + (1 - sstep(.03, .2, eh)) * head; own = np.modf(np.abs(np.sin(who * 12.9898) * 43758.5))[0] * (1 - head) + wh * head
        c = mix(flat(p, '#d9bd84'), hexc('#8d6a37'), sstep(-.75, .45, up + .3 * (fbm(p, 14, 2) - .5))); c = over(c, '#6a4d27', .55 * sstep(.2, 1, up) * sstep(.4, .65, fbm(p * [1, .5, 1], 9, 4))); c = over(c, '#e8d3a2', .35 * (own > .78) * (1 - head)); c = over(c, '#4a3419', .5 * (own < .22) * sstep(-.4, .2, up)); c = over(c, '#a07a40', .6 * head); c = over(c, '#3a2815', .6 * sstep(.72, .98, edge)); c = over(c, '#caa763', .45 * tail); c = over(c, '#ead9ad', .6 * tail * sstep(.8, 1, np.abs(up))); c = over(c, '#4a3419', .5 * tail * sstep(.55, .7, fbm(p, 40, 9)))
        c = over(c, '#2a1c10', .9 * sstep(.0011, .0004, lip(p)) * sstep(.465, .468, y)); c = over(c, '#1b130b', .8 * sstep(.0019, .001, np.linalg.norm(sym - [.0045, .498, .0036], axis=1))); eyes = k.of(5); ec = mix(flat(p, '#060606'), hexc('#4a5a66'), sstep(.2, .25, k.u)); ec = over(ec, '#1a120a', sstep(.4, .46, k.u)); c = c + (ec - c) * eyes[:, None]
        return c, .0006 * (1 - edge**2) * (1 - eyes), (.33 + .15 * edge) * (1 - eyes) + .08 * eyes
    return finish(name, join(bits), paint, detail=lambda p: np.maximum(.9 * sstep(.44, .46, p[:, 1]), .25 * (p[:, 1] < -.38)))

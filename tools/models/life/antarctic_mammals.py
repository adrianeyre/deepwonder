"""Seals and whales of the Antarctic Peninsula, for issue #343."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, sstep
from body import Joints
from sculpt import Clay, V, along, blade, finish, fuse, join, orb, push, scales, skin
from sculpted import line_to, over, sea_lion, true_seal
from life.reef_fish import put, warp

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


def scars(c, p, lines, colour, much, w, seed=1, sides=True):
    """Long pale scratches. lines: how many. w: how wide."""
    g = np.random.default_rng(seed)
    for i in range(lines):
        y = g.uniform(-.28, .3); a = g.uniform(-.2, 1.5) * (1 if g.random() < .5 else -1); r = .09; A = V(math.cos(a) * r * (1 if g.random() < .5 else -1), y, math.sin(abs(a)) * r); B = A + V(g.uniform(-.03, .03), g.uniform(-.09, .09), g.uniform(-.035, .035)); B2 = (A + B) / 2 + g.normal(0, .004, 3); d, t = along(p, [A, B2, B]); d = np.abs(d - 0)
        ax = (p - A) @ ((B - A) / (np.linalg.norm(B - A) + 1e-9)); q = p - A - ax[:, None] * ((B - A) / np.linalg.norm(B - A)); out = V(A[0], 0, A[2]) / np.linalg.norm(V(A[0], 0, A[2])); q = q - (q @ out)[:, None] * out; off = np.linalg.norm(q, axis=1); inside = sstep(-.004, .01, ax) * sstep(np.linalg.norm(B - A) + .004, np.linalg.norm(B - A) - .01, ax) * ((p @ out) > 0); c = over(c, colour, much * g.uniform(.5, 1) * inside * np.exp(-((off + .002 * (fbm(p, 60, i, 2) - .5)) / w)**2))
    return c


# --- seals ----------------------------------------------------------------------------------------------
@life('crabeater-seal')
def _(name):
    # Lobodon carcinophaga: slim and long, with a long snout that turns up a little, a pale silver-fawn coat, brown net marks on the shoulders and flippers, and the long scars that leopard seals leave.
    W = [(0, .019), (.03, .028), (.07, .037), (.11, .045), (.15, .052), (.2, .056), (.26, .066), (.33, .084), (.43, .104), (.54, .11), (.66, .097), (.77, .071), (.88, .043), (.96, .03), (1, .022)]; U = [(0, .016), (.03, .023), (.07, .032), (.11, .043), (.15, .052), (.2, .056), (.26, .063), (.33, .078), (.43, .092), (.54, .096), (.66, .085), (.77, .062), (.88, .037), (.96, .024), (1, .017)]; D = [(0, .018), (.03, .027), (.07, .035), (.11, .044), (.15, .051), (.2, .057), (.26, .068), (.33, .086), (.43, .103), (.54, .107), (.66, .093), (.77, .066), (.88, .038), (.96, .024), (1, .017)]
    def coat(k, c, up, warp_):
        p = k.p; y = p[:, 1]; w = warp(p, 18, .03); e, own = scales(w, .036, 5, .8); net = sstep(.2, .34, e) * (own > .25) * sstep(.45, .58, fbm(p, 9, 21)); where = np.maximum(np.exp(-((y - .17) / .1)**2) * sstep(.4, -.2, up - .3), .8 * sstep(-.12, -.28, y)); c = over(c, '#6b5646', .7 * net * np.clip(where + .15 * up, 0, 1) * sstep(.42, .36, y)); c = over(c, '#8a7560', .35 * up * sstep(.48, .62, fbm(p * [1, .5, 1], 12, 4)))
        c = scars(c, p, 16, '#5b4a3e', .7, .0021, 4); c = scars(c, p, 10, '#efe9dc', .6, .0014, 9); return over(c, '#57483b', .5 * (k.of(1) + k.of(2)) * sstep(.2, .8, k.v))
    return true_seal(name, W, U, D, [(0, .016), (.05, .016), (.12, .02), (.25, .012), (.4, 0), (1, 0)], coat, (.431, .0325), '#a79c8c', '#a39786', '#ddd6c8', '#3b332c', .0005)


@life('southern-elephant-seal')
def _(name):
    # Mirounga leonina, a grown male: the largest seal, with a huge neck of scarred folds and a short trunk that hangs over its mouth.
    W = [(0, .024), (.03, .037), (.07, .05), (.11, .061), (.15, .07), (.2, .084), (.26, .104), (.34, .122), (.44, .131), (.55, .131), (.67, .117), (.78, .085), (.88, .051), (.96, .033), (1, .023)]; U = [(0, .021), (.03, .032), (.07, .046), (.11, .058), (.15, .066), (.2, .079), (.26, .096), (.34, .11), (.44, .116), (.55, .115), (.67, .101), (.78, .072), (.88, .042), (.96, .025), (1, .017)]; D = [(0, .022), (.03, .034), (.07, .046), (.11, .057), (.15, .067), (.2, .083), (.26, .105), (.34, .121), (.44, .128), (.55, .126), (.67, .11), (.78, .077), (.88, .043), (.96, .025), (1, .017)]
    def trunk(m):
        m.ball((0, .466, .036), (.027, .04, .026), .018, ('X', -16)); m.ball((0, .492, .0215), (.0225, .025, .0235), .012); m.ball((0, .449, .05), (.022, .03, .014), .014); m.ball((.0085, .5135, .012), (.0042, .0085, .0068), .0025, ('Y', 28), cut=True, mirror=True)
    def folds(p):
        y, z = p[:, 1], p[:, 2]; n1 = fbm(p, 11, 2); neck = np.exp(-((y - .27) / .085)**2); g = .0024 * neck * np.sin(y * 210 + 7 * n1 + 20 * z) * sstep(.3, .6, fbm(p, 9, 14)); nose = np.exp(-((y - .47) / .03)**2) * sstep(.02, .032, z); return g + nose * .0022 * np.sin((y - .45) * 400 + z * 180) + .0022 * neck * (fbm(p, 40, 6, 3) - .5)
    def coat(k, c, up, warp_):
        p = k.p; y = p[:, 1]; c = over(c, '#8b7358', .5 * sstep(.4, .65, fbm(p, 6, 3))); chest = np.exp(-((y - .26) / .1)**2); c = over(c, '#b89c80', .55 * chest * sstep(.42, .6, fbm(warp(p, 30, .01), 34, 9))); c = over(c, '#4b382c', .5 * chest * sstep(.55, .7, fbm(p, 26, 29))); c = scars(c, p * [1, 1, 1], 14, '#c7ad92', .6, .0018, 3)
        return over(c, '#3d3129', .55 * (k.of(1) + k.of(2)) * sstep(.1, .7, k.v))
    return true_seal(name, W, U, D, [(0, .008), (.07, .012), (.15, .016), (.25, .008), (.4, 0), (1, 0)], coat, (.4265, .0395), '#6b5747', '#6d5845', '#a68c70', '#201b18', .0, trunk, folds)


@life('antarctic-fur-seal')
def _(name): return sea_lion(name, .0015, 1.0, '#4c443a', '#8d7b66', '#a08c74', 1.)  # Arctocephalus gazella


# --- whales ---------------------------------------------------------------------------------------------
def big_whale(name, loft, lumps, flipper, fluke, dorsal, lip, eye, blow, colour, grooves=None, ridges=0, notch=True, eye_r=.0024, voxel=.0017, creases=(), end=-.43):
    """A whale with a fin on its back. loft: W, U, D, C. flipper, fluke, dorsal: stations of blade. lip: the line of the mouth, from the tip. blow: where its blowholes are.
    grooves: (start, end, how many) pleats on the throat. ridges: lines along the top of its snout."""
    W, U, D, C = loft; w = max(b for _, b in W) + .02; hi = max(b for _, b in U) + .02; lo = max(b for _, b in D) + .02; m = Clay((-w, end - .01, -lo), (w, .515, hi), voxel); m.loft((.5, end), W, U, D, C, 2.05); S_ = lambda y: np.clip((.5 - y) / (.5 - end), 0, 1)
    for c, r, k, kw in lumps:
        if isinstance(c, list): m.limb(c, r, k, **kw)
        else: m.ball(c, r, k, **kw)
    body = m.mesh(name); fuse(body, blade('pec', 1, flipper, mirror=True, tip=.25) + blade('fluke', 2, fluke, mirror=True, tip=.06) + blade('fin', 3, dorsal, tip=.12), .01, 14); mouth = line_to(lip); nm = lambda p: sstep(lip[-1][0] - .003, lip[-1][0] + .003, p[:, 1])
    def pleat(p):
        if not grooves: return np.zeros(len(p))
        y0, y1, many = grooves; a = np.arctan2(np.abs(p[:, 0]), -(p[:, 2] - curve(C, S_(p[:, 1])))); under = sstep(1.55, 1.35, a) * sstep(y1, y1 + .05, p[:, 1] + .03 * np.cos(a * 2)) * sstep(y0 + .01, y0 - .02, p[:, 1]); below = np.where(p[:, 1] > lip[-1][0] - .01, sstep(.002, .009, np.interp(p[:, 1], *zip(*sorted(lip))) - p[:, 2]), 1); return under * below * sstep(.55, .95, .5 + .5 * np.cos(a * many))
    def holes(p): return np.where(p[:, 2] > 0, np.hypot((np.abs(p[:, 0]) - .0042 - .12 * (blow - p[:, 1])) * 1.3, (p[:, 1] - blow) * .32), 1.) if grooves else np.where(p[:, 2] > 0, np.hypot(p[:, 0] / 1.9, p[:, 1] - blow - 25 * p[:, 0]**2), 1.)
    def folds(p, n, o):
        on = o[:, 0] < .5; d = mouth(p); g = -.0017 * np.exp(-(d / .0014)**2) * nm(p) - .0019 * pleat(p); top = (p[:, 2] > 0)
        if ridges: g = g + .0022 * np.exp(-(p[:, 0] / .0022)**2) * top * sstep(blow - .01, blow + .03, p[:, 1]) * sstep(.497, .47, p[:, 1])
        if grooves: g = g + .0035 * np.exp(-((np.hypot(p[:, 0], (p[:, 1] - blow - .004)) - .0125) / .006)**2) * top * (p[:, 1] > blow - .008)
        for y, k, a in creases: g = g - .0015 * np.exp(-((p[:, 1] - y - a * p[:, 2] - .004 * (fbm(p, 14, 3) - .5)) / k)**2) * sstep(.05, .01, p[:, 2])
        return on * (g - .0016 * np.exp(-(holes(p) / .0016)**2) + .0008 * (fbm(p * [1, .35, 1], 15, 8, 3) - .5))
    push(body, folds); ex = skin(body, *eye, .003); bits = [body]
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - eye_r * .45), *eye), (eye_r * .8, eye_r * 1.2, eye_r), turn=sg * 8))
    def paint(k):
        p, n = k.p, k.n; s = type('S', (), {})(); s.k, s.p, s.n = k, p, n; s.x, s.y, s.z = p.T; s.sym = np.stack([np.abs(s.x), s.y, s.z], 1); s.body = (k.part < .5).astype(float); s.s = S_(s.y); s.up = (s.z - curve(C, s.s)) / np.where(s.z > curve(C, s.s), curve(U, s.s), curve(D, s.s)); s.pleat = pleat(p); s.fin = k.of(1) + k.of(2) + k.of(3); s.lip = np.interp(s.y, *zip(*sorted(lip))); s.jaw = s.body * sstep(lip[-1][0] - .01, lip[-1][0] + .01, s.y) * sstep(-.0005, -.002, s.z - s.lip); c = colour(s)
        c = over(c, '#1b1a1d', .5 * s.pleat * s.body); d = mouth(p); c = over(c, '#151417', .9 * s.body * nm(p) * sstep(.0014, .0003, d)); c = over(c, '#0f0f11', .9 * s.body * sstep(.0021, .0008, holes(p))); e = np.linalg.norm((s.sym - [ex, *eye]) / [1, 1.5, 1], axis=1); c = over(c, '#2b2b2e', .7 * s.body * sstep(eye_r * 2.1, eye_r * 1.1, e)); eyes = k.of(5); c = put(c, mix(flat(p, '#050506'), hexc('#3a2c22'), sstep(.24, .3, k.u)), eyes)
        h = .0002 * fbm(p, 260, 3, 2) + .0005 * fbm(p * [1, .25, 1], 46, 4, 3); return c, h * (1 - eyes), (.34 + .12 * fbm(p, 18, 7)) * (1 - eyes) + .1 * eyes
    a, b = V(*flipper[0][1]), V(*flipper[0][2]); root = (a + b) / 2; J = Joints()
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('pec' + s, root * [sg, 1, 1], (0, 1, 0), amp=sg * .12, bias=-sg * .04, freq=.5, rest=sg * .1)
    tip = (V(*flipper[-1][1]) + V(*flipper[-1][2])) / 2
    def moves(p):
        out = np.zeros((len(p), 3)); far = np.abs(p[:, 0]) - curve(W, S_(p[:, 1])) * np.sqrt(np.clip(1 - (p[:, 2] / max(b for _, b in D))**2, .05, 1))
        for sg, s in ((1, 'r'), (-1, 'l')): q = [root * [sg, 1, 1], tip * [sg, 1, 1]]; d, t = along(p, q); on = (d < .05) & (far > .002) & (p[:, 0] * sg > 0) & (p[:, 1] < root[1] + .045); w = J.weigh(t, [(.02, .3, 'pec' + s)]); out[on] = w[on]
        return out
    return finish(name, join(bits), paint, rig=(J, moves), detail=lambda p: np.maximum.reduce([.55 * sstep(eye[0] - .03, eye[0] - .005, p[:, 1]), .4 * ((np.abs(p[:, 0]) > w - .012) | (p[:, 1] < end + .02)), .4 * (p[:, 2] > hi - .01)]))


def flukes(y, half, root, sweep, notch=.012, thick=.011, z=.003):
    """Tail flukes: y is the front of their root. half: how far out they reach. root: how long the root is."""
    return [(0, (.002, y, z), (.002, y - root + notch, z), thick), (.2, (half * .2, y - sweep * .1, z), (half * .17, y - root - .004, z), thick * .8), (.45, (half * .47, y - sweep * .32, z), (half * .42, y - root - .012, z), thick * .6), (.75, (half * .8, y - sweep * .67, z), (half * .73, y - root - .016, z), thick * .38), (.94, (half * .97, y - sweep * .92, z), (half * .92, y - sweep * .99, z), thick * .25), (1, (half, y - sweep, z), (half * .97, y - sweep - .003, z), thick * .15)]


def backfin(y, z, long, high, lean, thick=.0055, hook=.25):
    """The fin on its back. y: the front of its root. lean: how far back its tip is. hook: how hollow its rear edge is."""
    return [(0, (0, y, z - .012), (0, y - long, z - .012), thick), (.3, (0, y - lean * .22, z + high * .3), (0, y - long + (long - lean) * hook, z + high * .2), thick * .75), (.65, (0, y - lean * .6, z + high * .72), (0, y - lean - (long - lean) * (.35 - hook * .4), z + high * .6), thick * .5), (.92, (0, y - lean * .93, z + high * .97), (0, y - lean * 1.1, z + high * .9), thick * .25), (1, (0, y - lean, z + high), (0, y - lean * 1.1, z + high * .97), thick * .15)]


def rorqual(slim, deep=1.):
    k = lambda t, f: [(a, b * f) for a, b in t]
    return (k([(0, .005), (.02, .014), (.05, .026), (.09, .039), (.14, .051), (.2, .061), (.28, .069), (.38, .072), (.5, .066), (.62, .053), (.74, .036), (.85, .02), (.93, .0125), (1, .009)], slim), k([(0, .005), (.02, .009), (.05, .013), (.09, .019), (.13, .027), (.17, .039), (.22, .052), (.3, .065), (.4, .071), (.52, .068), (.64, .058), (.76, .044), (.87, .029), (.95, .019), (1, .014)], deep), k([(0, .007), (.02, .016), (.05, .028), (.09, .04), (.14, .052), (.2, .064), (.28, .075), (.38, .078), (.5, .068), (.62, .053), (.74, .038), (.85, .025), (.93, .017), (1, .012)], deep), [(0, -.012), (.06, -.007), (.14, -.002), (.25, 0), (1, .002)])


@life('antarctic-minke-whale')
def _(name):
    # Balaenoptera bonaerensis: a small, stout whale with a narrow pointed snout with one ridge, a tall hooked fin two thirds of the way back, dark grey above, white below with pale swirls up its sides, and plain grey flippers with no clear white band.
    def colour(s):
        p, y, z = s.p, s.y, s.z; n = fbm(s.sym, 7, 2, 4); low = np.interp(y, [-.43, -.3, -.15, -.02, .08, .16, .22, .3, .4, .5], [-.2, -.35, -.15, .05, -.12, .16, -.25, -.35, -.3, -.4]); c = mix(flat(p, '#eceae4'), hexc('#3b4047'), sstep(low - .16, low + .16, s.up + (n - .5) * .6))
        mid = np.exp(-((s.up - .25) / .28)**2) * (np.exp(-((y - .03) / .055)**2) + .8 * np.exp(-((y - .17) / .035)**2) + .6 * np.exp(-((y + .13) / .05)**2)); c = over(c, '#a9adb0', .6 * mid * s.body); c = over(c, '#24282d', .5 * sstep(.5, 1, s.up) * s.body); c = over(c, '#b9973f', .2 * sstep(.5, .72, fbm(p, 9, 14)) * s.body); c = over(c, '#4a4f55', .85 * s.jaw * sstep(-.75, -.4, s.up)); c = over(c, '#dcd8cf', .6 * s.body * sstep(.24, .12, cells(s.sym * [1, .6, 1], 30, 9)) * sstep(.52, .6, fbm(p, 6, 31)) * .6)
        f = mix(flat(p, '#4f555c'), hexc('#8b9094'), sstep(.5, .1, s.k.v) * s.k.of(1)); f = over(f, '#e9e7e1', .85 * s.k.of(2) * sstep(-.2, -.7, s.n[:, 2]) * sstep(.95, .8, s.k.u)); f = over(f, '#33383e', .6 * sstep(.8, 1, s.k.u)); return put(c, f, s.fin)
    return big_whale(name, rorqual(1.24, 1.24), [([(0, .492, -.02), (.026, .45, -.021), (.05, .395, -.025), (.065, .345, -.034)], [.0065, .013, .02, .022], .012, dict(mirror=True))],
        [(0, (.066, .255, -.045), (.07, .195, -.042), .011), (.3, (.1, .222, -.07), (.094, .168, -.066), .0085), (.65, (.132, .165, -.092), (.12, .122, -.089), .006), (.92, (.148, .112, -.102), (.14, .098, -.101), .0035), (1, (.149, .099, -.103), (.145, .095, -.103), .002)],
        flukes(-.385, .135, .07, .108), backfin(-.125, .077, .062, .05, .062), [(.505, -.0155), (.46, -.0135), (.41, -.014), (.365, -.0195), (.34, -.028), (.327, -.039)], (.3225, -.0245), .351, colour, (.47, .035, 54), 1)


@life('fin-whale')
def _(name):
    # Balaenoptera physalus: very long and slim, with a flat head with one ridge, a low fin set far back that slopes, a sharp ridge behind it, a pale chevron behind its blowholes, and a lower jaw that is white on the right and dark on the left.
    def colour(s):
        p, y, z = s.p, s.y, s.z; n = fbm(s.sym, 7, 2, 4); low = np.interp(y, [-.43, -.25, -.1, .1, .25, .35, .5], [-.35, -.4, -.3, -.3, -.35, -.3, -.3]); c = mix(flat(p, '#f0eee9'), hexc('#555c63'), sstep(low - .14, low + .14, s.up + (n - .5) * .35)); c = over(c, '#393f46', .55 * sstep(.35, .95, s.up) * s.body); right = sstep(-.003, .003, s.x); c = over(c, '#f1efea', .92 * s.jaw * right); c = over(c, '#4a5057', .9 * s.jaw * (1 - right)); c = over(c, '#9aa0a4', .6 * right * s.body * sstep(.36, .42, y) * (1 - s.jaw) * sstep(.5, .1, s.up))
        ch = np.abs(y - .285 + .9 * np.abs(s.x)) ; c = over(c, '#a3a9ad', .7 * s.body * sstep(.016, .004, ch + .012 * (n - .5)) * sstep(.05, .4, s.up)); c = over(c, '#a3a9ad', .45 * right * s.body * np.exp(-((y - .25 - .5 * (z - .02)) / .02)**2) * np.exp(-((s.up - .1) / .35)**2)); c = over(c, '#737a80', .35 * s.body * sstep(.5, .7, fbm(p * [1, .4, 1], 16, 4)))
        f = mix(flat(p, '#4b5158'), hexc('#61686f'), s.k.v); under = sstep(-.1, -.5, s.n[:, 2]); f = over(f, '#eceae5', .85 * under * (s.k.of(1) + s.k.of(2)) * sstep(.97, .85, s.k.u)); return put(c, f, s.fin)
    return big_whale(name, rorqual(.9, .9), [([(0, .492, -.018), (.02, .45, -.017), (.039, .395, -.019), (.05, .335, -.026)], [.0055, .01, .0145, .016], .01, dict(mirror=True)), ((0, -.33, .032), (.005, .075, .012), .01, {})],
        [(0, (.05, .225, -.036), (.053, .18, -.034), .0085), (.3, (.074, .2, -.052), (.07, .161, -.049), .0066), (.65, (.097, .155, -.066), (.088, .124, -.064), .0046), (.92, (.108, .117, -.073), (.102, .107, -.072), .0028), (1, (.109, .108, -.074), (.106, .105, -.074), .0016)],
        flukes(-.395, .108, .058, .092, .01, .009), backfin(-.185, .052, .062, .026, .058, .004, .18), [(.505, -.0135), (.46, -.011), (.41, -.011), (.36, -.0155), (.325, -.0235), (.311, -.0325)], (.3065, -.0195), .333, colour, (.475, -.01, 64), 1, eye_r=.0018, voxel=.0015)


@life('arnouxs-beaked-whale')
def _(name):
    # Berardius arnuxii: slate-brown and covered in long pale scratches, with a round forehead over a long beak, a lower jaw that sticks out with two teeth at its tip, a small fin far back, short round flippers and flukes with no notch.
    W = [(0, .006), (.008, .0125), (.04, .0155), (.08, .019), (.11, .026), (.14, .038), (.18, .051), (.24, .06), (.32, .071), (.42, .078), (.53, .075), (.65, .06), (.77, .038), (.88, .02), (.95, .0125), (1, .009)]; U = [(0, .005), (.008, .009), (.04, .0105), (.08, .014), (.105, .025), (.13, .041), (.17, .052), (.22, .054), (.3, .06), (.42, .07), (.53, .069), (.65, .058), (.77, .042), (.88, .026), (.95, .018), (1, .013)]; D = [(0, .0065), (.008, .012), (.04, .0155), (.08, .021), (.11, .028), (.15, .039), (.2, .052), (.28, .067), (.4, .077), (.52, .075), (.65, .058), (.77, .039), (.88, .024), (.95, .016), (1, .012)]; C = [(0, -.022), (.08, -.015), (.14, -.006), (.25, 0), (1, .002)]
    def colour(s):
        p = s.p; c = mix(flat(p, '#5b5249'), hexc('#4a4642'), sstep(-.5, .6, s.up + .6 * (fbm(p, 7, 2) - .5))); c = over(c, '#7d6c5a', .45 * sstep(.5, .7, fbm(p, 9, 4)) * s.body); c = over(c, '#a39887', .5 * s.body * sstep(-.5, -.95, s.up) * sstep(.45, .65, fbm(p, 12, 16))); c = over(c, '#857767', .3 * s.body * sstep(.37, .42, s.y)); c = put(c, mix(flat(p, '#403c39'), hexc('#575049'), fbm(p, 20, 3)), s.fin)
        c = scars(c, p, 34, '#cfc6b6', .75, .0011, 2); c = scars(c, p, 18, '#b8ad9c', .55, .0018, 12); dots = sstep(.16, .09, cells(s.sym, 26, 8)) * sstep(.5, .58, fbm(p, 8, 27)); return over(c, '#d8d0c2', .55 * dots * s.body)
    def teeth(m): pass
    return big_whale(name, (W, U, D, C), [((0, .498, -.031), (.0095, .014, .0068), .006, {}), ((.0055, .5045, -.0265), (.0019, .003, .0048), .001, dict(mirror=True)), ((0, .368, .014), (.034, .034, .03), .014, {})],
        [(0, (.054, .23, -.04), (.06, .185, -.036), .0095), (.35, (.08, .212, -.062), (.078, .163, -.058), .0075), (.7, (.1, .178, -.08), (.096, .142, -.077), .0052), (.93, (.108, .15, -.087), (.105, .138, -.086), .0032), (1, (.108, .142, -.087), (.106, .139, -.087), .002)],
        flukes(-.39, .128, .068, .1, -.004), backfin(-.19, .05, .058, .03, .048, .0055, .1), [(.52, -.0235), (.47, -.0225), (.42, -.0205), (.39, -.017), (.374, -.012)], (.348, -.0045), .352, colour, None, creases=[(.345, .003, .3), (.33, .003, .35)], eye_r=.0026)

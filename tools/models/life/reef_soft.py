"""Animals without a backbone of the tropical reef, for issue #340."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from body import Joints
from sculpt import Clay, V, along, blade, cone, coords, finish, fuse, join, orb, push, relax, scales, tube, tag
from sculpted import over

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


def warp(p, f, by, seed=1): return p + (np.stack([fbm(p, f, seed + i, 3) for i in range(3)], 1) - .5) * by


def put(c, f, k): return c + (f - c) * np.clip(k, 0, 1)[:, None]


def bend(pts, n):
    t = np.linspace(0, 1, len(pts)); return np.stack([curve([(float(a), float(q[i])) for a, q in zip(t, pts)], np.linspace(0, 1, n)) for i in range(3)], -1)


@life('greater-blue-ringed-octopus', 'max')
def _(name):
    # Hapalochlaena lunulata: a bag with a pointed end, short arms for an octopus, warty ochre skin, and about 60 bright blue rings, each with a dark edge, that get smaller along the arms.
    R = np.random.default_rng(7); m = Clay((-.55, -.5, -.01), (.55, .62, .32), .003)
    path = bend([(0, .56, .12), (0, .5, .14), (0, .38, .175), (0, .26, .19), (0, .15, .175), (0, .06, .12), (0, .0, .075)], 34); m.rope(4, path, curve([(0, .006), (.08, .035), (.25, .088), (.45, .112), (.62, .09), (.74, .07), (.88, .078), (1, .07)], np.linspace(0, 1, 34)), .03); eyes = []
    for sg in (1, -1): m.ball((sg * .046, .115, .2), (.03, .034, .032), .024); eyes.append(V(sg * .062, .112, .212)); m.limb([(sg * .05, .2, .125), (sg * .072, .14, .105), (sg * .084, .105, .098)], [.022, .016, .012], .014)
    arms = []
    for i, w in enumerate([18, 60, 103, 143, -18, -60, -103, -143]):
        w = math.radians(w + R.uniform(-9, 9)); long = R.uniform(.4, .46); n = 70; ds = long / (n - 1); hand = 1 if i % 3 else -1; curl = R.uniform(5, 11) * hand; p = V(math.sin(w) * .035, -math.cos(w) * .035, .05); P = [p]
        for k in range(1, n): t = k / (n - 1); turn = w + .4 * hand * math.sin(t * 5) + curl * max(0, t - .5)**1.5 * 1.8; p = p + V(math.sin(turn), -math.cos(turn), 0) * ds; rr = np.interp(t, [0, .2, .5, .8, 1], [.045, .037, .025, .012, .004]); p[2] = rr * .86 + .03 * (1 - sstep(0, .25, t)) + .01 * math.sin(t * 8 + i) * sstep(.3, .5, t) + .03 * sstep(.85, 1, t); P.append(p.copy())
        P = np.array(P); arms.append(P); m.rope(1, P, curve([(0, .045), (.2, .037), (.5, .025), (.8, .012), (1, .004)], np.linspace(0, 1, n)), .018)
    o = sorted(range(8), key=lambda i: math.atan2(arms[i][14][0], -arms[i][14][1]))
    for j in range(8): A, B = arms[o[j]], arms[o[(j + 1) % 8]]; ks = np.linspace(1, 20, 7).astype(int); m.sheet(2, [(x / 6, A[k] - V(0, 0, .005), B[k] - V(0, 0, .005), .007) for x, k in enumerate(ks)], .016, 0, .1, 0, .04, shape=.05, hollow=.5)
    body = m.mesh(name, 2); near = lambda p: np.min([np.linalg.norm(p - e, axis=1) for e in eyes], 0)
    push(body, lambda p, n, o: sstep(.016, .034, near(p)) * (.006 * sstep(.38, .1, cells(p, 44, 4)) * sstep(-.3, .4, n[:, 2]) + .005 * (fbm(p, 30, 3, 3) - .5))); bits = [body]
    for sg in (1, -1):
        bits.append(orb(5, (sg * .066, .112, .2135), (.0105, .0145, .0135), turn=sg * 8))
        for a, l, r in (((.046, .125, .232), (.004, .004, .028), .008), ((.02, .2, .28), (0, .008, .02), .009), ((.03, .34, .278), (.004, .008, .018), .009)): bits.append(cone(6, V(*a) * [sg, 1, 1], (V(*a) + V(*l)) * [sg, 1, 1], r, nu=10, nv=7))
    allp = np.concatenate(arms); allt = np.tile(np.linspace(0, 1, 70), 8)
    from mathutils.kdtree import KDTree
    tree = KDTree(len(allp)); [tree.insert(q, i) for i, q in enumerate(allp)]; tree.balance()
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; i = np.array([tree.find(q)[1] for q in p]); arm = k.of(1) + k.of(2); t = allt[i]; c = mix(flat(p, '#d9bf86'), hexc('#a8793a'), sstep(.3, .7, fbm(p, 14, 2))); c = over(c, '#f0e3c4', .6 * sstep(.5, .72, fbm(p, 30, 8))); c = over(c, '#7a5226', .5 * sstep(.55, .72, fbm(p, 20, 18))); c = over(c, '#f3e9d6', .75 * sstep(-.1, -.6, n[:, 2]))
        q = warp(p, 22, .012); top = sstep(-.35, .05, n[:, 2]) * (1 - sstep(.5, .55, y))
        for f, seed, on in ((19, 5, (1 - arm)), (21, 9, arm * sstep(.5, .4, t)), (33, 13, arm * sstep(.4, .5, t) * sstep(.97, .9, t))):
            d = cells(q, f, seed); r = .25; w = on * top; c = over(c, '#3a2412', .85 * w * sstep(.13, .07, np.abs(d - r - .02))); c = over(c, '#b9822f', .7 * w * sstep(r - .06, r - .1, d)); c = over(c, '#1747c9', w * sstep(.062, .045, np.abs(d - r))); c = over(c, '#37a8ff', w * sstep(.04, .022, np.abs(d - r)))
        e = near(p); c = over(c, '#4a2f16', .6 * sstep(.021, .016, e)); bar = sstep(.0055, .003, np.abs((z - .2135) + .1 * (y - .112))) * sstep(.05, .035, np.abs(y - .112)) * sstep(.045, .06, np.abs(x)) * (k.part < 4.6) * (y < .16); c = over(c, '#2f8fff', .0 * bar); eyes_ = k.of(5); u, v = (y - .112) / .0145, (z - .2135) / .0135; ec = mix(flat(p, '#d8b65e'), hexc('#8a6a2c'), sstep(.4, .9, np.hypot(u, v))); ec = over(ec, '#090808', sstep(.2, .14, np.abs(v)) * sstep(.72, .6, np.abs(u))); c = put(c, ec, eyes_); c = over(c, '#c89f58', .5 * k.of(6))
        return c, (.0009 * fbm(p, 120, 3)) * (1 - eyes_), (.42 + .14 * fbm(p, 30, 7)) * (1 - eyes_) + .08 * eyes_
    return finish(name, join(bits), paint, detail=lambda p: np.maximum(.85 * sstep(.05, .028, near(p)), .3 * (p[:, 2] > .09)))


@life('chambered-nautilus')
def _(name):
    # Nautilus pompilius: a smooth coiled shell, cream with red-brown flames over its top and rear, a leathery brown hood with white warts, an eye like a pinhole on each side, and dozens of thin arms with no suckers.
    R0, grow, turn0 = .6, 3.15, math.radians(-22); cy, cz = -.06, .03
    def spiral(y, z): a = np.arctan2(z - cz, y - cy); phi = np.mod(turn0 - a, 2 * PI); return np.hypot(y - cy, z - cz), phi, R0 * grow**(-phi / (2 * PI))
    def shell(X, Y, Z, k=1., off=0.):
        X, Y, Z = np.broadcast_arrays(X, Y, Z); rho, phi, R = spiral(Y, Z); R = R * k; w = .46 * R * np.sqrt(np.maximum(1 - np.minimum(rho / R, 1)**2.3, 0)); return np.maximum((rho - R) * .8, (np.abs(X) - w) * .75)
    m = Clay((-.3, -.5, -.6), (.3, .62, .34), .0034); m.put(shell, V(-.3, -.5, -.6), V(.3, .6, .34), .004)
    def room(X, Y, Z): X, Y, Z = np.broadcast_arrays(X, Y, Z); _, phi, _ = spiral(Y, Z); return np.maximum(shell(X, Y, Z, .9), (phi - .5) * .3)
    m.put(room, V(-.3, -.1, -.6), V(.3, .6, .34), .006, cut=True); shell_ = m; m = Clay((-.3, -.2, -.35), (.3, .6, .34), .0034)  # the shell and the animal in it are two pieces
    m.limb([(0, .05, .15), (0, .16, .17), (0, .28, .11), (0, .37, .015)], [.07, .095, .098, .07], .01, (1.35, 1, .8)); m.ball((0, .2, .0), (.155, .19, .12), .03, ('X', -32)); m.ball((.118, .18, -.005), (.035, .058, .05), .012, mirror=True)
    m.ball((0, .2, -.09), (.145, .19, .13), .03, ('X', -24)); m.limb([(0, .2, -.15), (0, .33, -.15), (0, .42, -.135)], [.07, .05, .036], .02); m.ball((0, .44, -.132), (.022, .03, .022), .006, cut=True)
    body = shell_.mesh(name, 2); soft = m.mesh(name, 2); tag(soft, 3)
    top = lambda p: sstep(.03, .07, p[:, 2] + .55 * (p[:, 1] - .2)) * (np.abs(p[:, 0]) < .15)
    push(soft, lambda p, n, o: .007 * sstep(.34, .15, cells(p, 30, 4)) * top(p) + .003 * (fbm(p, 24, 3) - .5)); push(body, lambda p, n, o: .0004 * np.sin(spiral(p[:, 1], p[:, 2])[1] * 110)); bits = [body, soft]; g = np.random.default_rng(5)
    for sg in (1, -1): bits.append(orb(5, (sg * .147, .185, .0), (.018, .036, .034), turn=sg * 6))
    arms = []
    for i in range(44):  # thin arms, which come out of thicker sheaths
        r, j = divmod(i, 11); an = PI * (j + .5) / 11; x = math.cos(an) * (.055 + .012 * r); z = -.03 - .028 * r - .035 * math.sin(an); a = V(x, .33 - .012 * r, z); l = g.uniform(.13, .24) * (1 - .1 * r); d = V(x * (1.9 - .35 * r), 1, -.35 - .25 * r + g.uniform(-.15, .2)); d /= np.linalg.norm(d); b = a + d * l; q = [a - d * .05, a + d * l * .4, b + V(0, 0, g.uniform(-.03, .035))]; bits.append(tube(7, q, [.0135, .011, .0035], 7, 10)); arms.append(q)
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; rho, phi, R = spiral(y, z); s = k.of(0); q = np.clip(rho / np.maximum(R, 1e-4), 0, 1); c = mix(flat(p, '#f3ead8'), hexc('#e6d3b4'), fbm(p, 7, 3)); w = phi + .55 * (1 - q)**1.4 + .16 * (fbm(p, 9, 5) - .5) + .05 * (fbm(p, 34, 6) - .5); f = np.abs((w / .235) % 1 - .5) * 2; thick = np.interp(phi, [1., 1.9, 3., 5.5], [0, .34, .5, .55]) * np.interp(q, [0, .25, .6, 1], [.3, .9, 1, .85]); flame = sstep(1 - thick + .06, 1 - thick - .0 + .14, f) ; c = over(c, '#a8452a', .95 * flame); c = over(c, '#7a2a1c', .5 * flame * fbm(p, 20, 9)); c = over(c, '#2b211c', .85 * sstep(.13, .07, q) * (phi > .9)); c = over(c, '#efe7dc', sstep(-.004, -.014, shell(x, y, z)) * (phi < .6))
        h = mix(flat(p, '#9a5226'), hexc('#6f3415'), fbm(p, 10, 2)); h = over(h, '#f0dcba', .92 * sstep(.3, .2, cells(p, 30, 4))); h = over(h, '#f0dcba', .5 * sstep(.24, .17, cells(p, 52, 14))); b = mix(flat(p, '#efe2c8'), hexc('#d9b98a'), fbm(p, 12, 7)); b = over(b, '#a65f30', .6 * sstep(.55, .75, .5 + .5 * np.sin(z * 95 + 4 * fbm(p, 9, 8))) * sstep(-.13, -.05, z)); flesh = put(b, h, top(p)); c = put(flesh, c, s); t = mix(flat(p, '#f0e2c6'), hexc('#b9743e'), .45 * sstep(.35, .7, .5 + .5 * np.sin(k.u * 34)) + .3 * sstep(.3, 0, k.u)); c = put(c, t, k.of(7))
        e = k.of(5); r = np.hypot((y - .185) / .036, (z + .005) / .034); ec = mix(flat(p, '#e9d6b2'), hexc('#a86a38'), sstep(.3, .85, r)); ec = over(ec, '#0b0808', sstep(.2, .14, r)); ec = over(ec, '#7a4322', .8 * sstep(.04, .02, np.abs(y - .185) / .036 * .2) * (z < -.005) * sstep(.1, .3, r)); c = put(c, ec, e); return c, (.0006 * fbm(p, 120, 3) + .004 * sstep(.34, .15, cells(p, 30, 4)) * top(p) * k.of(3)) * (1 - e) * (1 - s), s * (.24 + .1 * fbm(p, 18, 3)) + (1 - s) * (.5 - .2 * e)
    return finish(name, join(bits), paint, shade=.55, detail=lambda p: np.maximum(.6 * (p[:, 1] > .27), .5 * (np.linalg.norm(np.stack([np.abs(p[:, 0]) - .14, p[:, 1] - .185, p[:, 2]], 1), axis=1) < .05)))


@life('bigfin-reef-squid')
def _(name):
    # Sepioteuthis lessoniana: an oval fin runs along nearly the whole body, the eyes are very large, and brown skin shines with gold and is sprinkled with pale dots. Its arms trail behind, as it jets with its tail first.
    W = [(0, .004), (.03, .022), (.1, .047), (.25, .078), (.42, .094), (.6, .096), (.78, .09), (.94, .084), (1, .078)]; span = (.5, -.06); S_ = lambda y: np.clip((span[0] - y) / (span[0] - span[1]), 0, 1); m = Clay((-.13, -.5, -.11), (.13, .51, .12), .0019); m.loft(span, W, [(a, b * .86) for a, b in W], [(a, b * .9) for a, b in W], [(0, .02), (.5, 0), (1, 0)], 2.)
    m.ball((0, -.115, -.002), (.066, .075, .054), .012); m.ball((.05, -.115, .004), (.034, .043, .04), .012, mirror=True); m.limb([(0, -.05, -.06), (0, -.11, -.066), (0, -.145, -.064)], [.03, .024, .017], .012); arms = []; g = np.random.default_rng(3)
    for sg in (1, -1):
        for i, (x, z, l, r) in enumerate(((.016, .03, .23, .0145), (.036, .014, .27, .0165), (.04, -.012, .3, .019), (.02, -.032, .29, .0185))):
            P = bend([(sg * x, -.155, z), (sg * x * 1.35, -.155 - l * .35, z * 1.5 - .004), (sg * x * 1.6, -.155 - l * .7, z * 1.6 - .012 * i), (sg * (x * 1.35 + .008 * i), -.155 - l, z * 1.1 - .02 * i)], 30); m.rope(1 + 0 * i, P, r * np.linspace(1, 0, 30)**.75 + .0022, .01, 1.); arms.append(P)
        P = bend([(sg * .03, -.16, -.004), (sg * .036, -.3, -.02), (sg * .03, -.42, -.03), (sg * .027, -.5, -.03)], 36); m.rope(1, P, np.interp(np.linspace(0, 1, 36), [0, .6, .75, .92, 1], [.009, .0075, .0125, .011, .002]), .006); arms.append(P)
    body = m.mesh(name); ys = np.linspace(.49, -.035, 16); fin = [(float((ys[0] - y) / (ys[0] - ys[-1])), V(float(curve(W, S_(np.array([y])))[0]) * .86, y, .006), V(float(curve(W, S_(np.array([y])))[0]) * .9 + .088 * math.sin(PI * min(1, ((ys[0] - y) / (ys[0] - ys[-1]))**.8))**.75 + .004, y - .012, .006), .0045) for y in ys]
    fuse(body, blade('fin', 2.25, fin, mirror=True, tip=.03, nu=40, nv=70, sharp=.4, ripple=lambda c, v: .012 * np.sin(v * 17) * sstep(.25, 1, c)), .006, 8); bits = [body]; EYE = V(.078, -.118, .006)
    for sg in (1, -1): bits.append(orb(5, EYE * [sg, 1, 1], (.0115, .0275, .0275), turn=sg * -4))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; up = sstep(-.6, .6, n[:, 2]); c = mix(flat(p, '#dcc6ac'), hexc('#8d5a3a'), up * (.55 + .5 * fbm(p, 8, 2))); band = sstep(.45, .85, .5 + .5 * np.cos((y - .02) / .125 * 2 * PI + 2 * (fbm(p, 9, 4) - .5))) * sstep(-.1, .5, n[:, 2]) * (y > -.06); c = over(c, '#57281a', .5 * band); c = over(c, '#c99a3e', .35 * sstep(.45, .7, fbm(p, 12, 12)) * up); c = over(c, '#4b1f16', .7 * sstep(.24, .14, cells(p, 105, 5)) * (.3 + .7 * up)); c = over(c, '#f3eedd', .85 * sstep(.22, .13, cells(p, 52, 9)) * up * (y > -.06)); c = over(c, '#7fb3a6', .18 * sstep(.2, .7, 1 - np.abs(n[:, 2])))
        f = mix(flat(p, '#e3d8ca'), hexc('#b79a86'), fbm(p, 14, 6)); f = over(f, '#6b3a29', .5 * sstep(.25, .15, cells(p, 90, 15))); f = over(f, '#f7f5ee', .8 * sstep(.9, .97, k.u)); f = over(f, '#7fb7c4', .5 * sstep(.1, .02, np.abs(k.u - .25))); c = put(c, f, k.of(2.25) * sstep(.0, .15, k.u)); a = k.of(1); c = over(c, '#8a4a2c', .45 * a * up); c = over(c, '#e9d2a2', .4 * a * sstep(.3, .2, cells(p, 75, 21))); head = (y < -.06) * (y > -.17) * (1 - a); c = over(c, '#c89a4a', .35 * head)
        e = np.linalg.norm((p * [0, 1, 1] - EYE * [0, 1, 1]), axis=1) + (np.abs(x) < .05) * 1.; c = over(c, '#4fd0b0', .6 * sstep(.041, .034, e) * (k.part < 4) * sstep(-.01, .02, z)); c = over(c, '#2b1712', .8 * sstep(.0325, .0285, e) * (k.part < 4)); eyes = k.of(5); r = np.hypot(y - EYE[1], z - EYE[2]) / .0275; ec = mix(flat(p, '#c6d5cf'), hexc('#4e8f8d'), sstep(.55, .9, r)); ec = over(ec, '#e6ecdf', .6 * sstep(.08, .03, np.abs(r - .56))); ec = over(ec, '#06080a', sstep(.5, .46, r)); ec = over(ec, '#1c2a2b', sstep(.9, .97, r)); c = put(c, ec, eyes); return c, .0006 * fbm(p, 90, 3) * (1 - eyes), (.3 + .1 * fbm(p, 24, 7)) * (1 - eyes) + .06 * eyes
    return finish(name, join(bits), paint, .35, .5, detail=lambda p: np.maximum(.6 * ((p[:, 1] < -.06) & (p[:, 1] > -.2)), .35 * ((p[:, 1] < -.2) | (np.abs(p[:, 0]) > .1))))


@life('spanish-dancer')
def _(name):
    # Hexabranchus sanguineus: a large red sea slug. The wide edge of its mantle waves as it swims, two ribbed horns stand near the front, and six branched gills stand round the rear.
    hx, hy = .27, .49
    def rad(x, y): return np.hypot(x / hx, y / hy)
    def f(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z); r = rad(X, Y); a = np.arctan2(X / hx, Y / hy); rim = np.clip((r - .45) / .55, 0, 1)**1.5; mid = .055 * rim * np.sin(a * 9 + .8 * np.sin(a * 2)) + .03 * rim - .012 * np.sin(Y * 6) ; t = .062 * np.maximum(1 - (X / .135)**2, 0)**.6 * np.maximum(1 - (Y / .46)**2, 0)**.5 + .0062 * (1 - .4 * rim); return np.maximum((np.abs(Z - mid) - t) * .62, (r - 1) * .25)
    m = Clay((-.29, -.51, -.09), (.29, .51, .13), .0032); m.put(f, V(-.29, -.51, -.1), V(.29, .51, .13), .004); m.ball((0, .44, .0), (.06, .04, .02), .02); m.ball((.052, .47, -.012), (.032, .02, .01), .01, mirror=True); body = m.mesh(name, 2); push(body, lambda p, n, o: .0035 * (fbm(p, 32, 3, 3) - .5)); bits = [body]; g = np.random.default_rng(2)
    for sg in (1, -1): bits.append(cone(6, (sg * .055, .345, .035), (sg * .066, .365, .125), .017, bend=(0, .012, 0), nu=14, nv=16))
    for i in range(6):  # gills like little bushes
        an = 2 * PI * (i + .5) / 6; c0 = V(.05 * math.sin(an), -.285 + .05 * math.cos(an), .045); d = V(math.sin(an) * .7, math.cos(an) * .7, .8); d /= np.linalg.norm(d); tip = c0 + d * .105; bits.append(cone(7, c0 - d * .01, tip, .0115, nu=7, nv=6, cap=False)); side = np.cross(d, V(0, 0, 1)); side /= np.linalg.norm(side); up = np.cross(side, d)
        for t in np.linspace(.3, .97, 6):
            for s in (1, -1, 0): a = c0 + (tip - c0) * t; e = d * .55 + (side * s if s else up) * .9 + V(*g.uniform(-.2, .2, 3)); e = e / np.linalg.norm(e) * .05 * (1.15 - .5 * t); bits.append(cone(7, a, a + e, .0062, nu=6, nv=5, cap=False)); bits.append(cone(7, a + e * .5, a + e * .5 + (e + d * .03 * (1 if s else -1)) * .5, .0042, nu=5, nv=4, cap=False))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; r = rad(x, y); c = mix(flat(p, '#c81d1f'), hexc('#a31018'), fbm(p, 7, 2)); c = over(c, '#ee4a33', .5 * sstep(.45, .7, fbm(p, 13, 5))); spot = sstep(.3, .15, cells(warp(p, 20, .01), 46, 6)) * sstep(.45, .6, fbm(p, 9, 16)); c = over(c, '#f4a08a', .6 * spot); rim = sstep(.68, .9, r + .1 * (fbm(p, 14, 7) - .5)); c = over(c, '#e8453d', .5 * rim); c = over(c, '#f9d2c4', .8 * sstep(.955, .985, r)); c = over(c, '#ffe7dc', .35 * rim * sstep(.5, .7, fbm(p * [1, 1, .3], 36, 8))); c = over(c, '#8d0d14', .45 * sstep(0, -.6, n[:, 2]) * sstep(.6, .3, r)); c = put(c, mix(flat(p, '#e2402c'), hexc('#ffd9b8'), sstep(.3, .9, .5 + .5 * np.sin(k.u * 70))), .9 * k.of(6)); gill = mix(flat(p, '#e5573f'), hexc('#ffe2cf'), sstep(.2, 1, k.u)); c = put(c, gill, k.of(7))
        return c, .0012 * fbm(p, 70, 3) + .0012 * k.of(6) * np.sin(k.u * 70), .34 + .14 * fbm(p, 20, 7)
    return finish(name, join(bits), paint, .4, .5, detail=lambda p: .55 * (rad(p[:, 0], p[:, 1]) > .8))


@life('crown-of-thorns-starfish', 'x')
def _(name):
    # Acanthaster cf. solaris: a wide disc with 15 arms, grey-green with red patches of soft skin, covered all over in long, sharp spines with red tips.
    g = np.random.default_rng(6); N = 15; m = Clay((-.5, -.5, -.06), (.5, .5, .1), .0034); m.ball((0, 0, 0), (.25, .25, .066), .02); arms = []
    for i in range(N): a = 2 * PI * i / N + g.uniform(-.05, .05); l = g.uniform(.44, .485); w = g.uniform(-.14, .14); P = [(math.sin(a) * .15, math.cos(a) * .15, .008), (math.sin(a + w * .3) * .3, math.cos(a + w * .3) * .3, -.0), (math.sin(a + w * .7) * (l - .06), math.cos(a + w * .7) * (l - .06), -.018), (math.sin(a + w) * l, math.cos(a + w) * l, -.03)]; m.limb(P, [.055, .042, .03, .012], .012, (1, 1, .8)); arms.append(np.array(P))
    body = m.mesh(name, 2); push(body, lambda p, n, o: .003 * sstep(.3, .1, cells(p, 60, 3)) + .003 * (fbm(p, 30, 2) - .5)); co = coords(body.data)
    from mathutils.kdtree import KDTree
    up = co[co[:, 2] > -.02]; tree = KDTree(len(up)); [tree.insert((q[0], q[1], 0), i) for i, q in enumerate(up)]; tree.balance(); bits = [body]; put_ = []
    def spine(x, y, l, lean):
        q = up[tree.find((x, y, 0))[1]]
        if np.hypot(q[0] - x, q[1] - y) > .012: return
        d = V(x, y, 0) / max(.05, math.hypot(x, y)) * lean + V(g.uniform(-.2, .2), g.uniform(-.2, .2), 1); d /= np.linalg.norm(d); a = q - d * .004; bits.append(cone(6 if len(bits) % 4 == 0 else 7, a, a + d * l, .0088, nu=6, nv=4, cap=False)); put_.append(a)
    for i in range(90): r = .19 * math.sqrt((i + .5) / 90); t = i * 2.39996; spine(r * math.sin(t), r * math.cos(t), g.uniform(.045, .065), r * 2.2)
    for P in arms:
        Q = bend(P, 12)
        for j in range(1, 12):
            d = Q[j] - Q[j - 1]; s = V(d[1], -d[0], 0) / np.linalg.norm(d)
            for e in (-.03, 0, .03): x, y, _ = Q[j] + s * e * (1.1 - .05 * j); spine(x, y, g.uniform(.06, .085) * (1 - .25 * (j == 11)), .55) ; 
            for sg in (1, -1): a = Q[j] + s * sg * .028 * (1.1 - .05 * j) - V(0, 0, .006); b = a + (s * sg * .8 + V(0, 0, .3) + d / np.linalg.norm(d) * .3) * g.uniform(.055, .075); bits.append(cone(6 if len(bits) % 4 == 0 else 7, a, b, .0085, nu=6, nv=4, cap=False))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; c = mix(flat(p, '#7f8f86'), hexc('#56695f'), fbm(p, 9, 2)); c = over(c, '#8c3a34', .75 * sstep(.46, .6, fbm(p, 24, 4)) * sstep(-.1, .4, n[:, 2])); c = over(c, '#b9c3b2', .5 * sstep(.3, .15, cells(p, 60, 3))); c = over(c, '#4b3f58', .35 * sstep(.2, .05, np.hypot(x, y))); low = sstep(-.15, -.5, n[:, 2]); c = over(c, '#d8c79a', .8 * low * (k.part < 5)); f = np.min([along(p * [1, 1, 0], P * [1, 1, 0])[0] for P in arms], 0); c = over(c, '#f0e6c6', .8 * low * (k.part < 5) * sstep(.012, .006, f)); t = mix(flat(p, '#8b9a8c'), hexc('#b85a3a'), sstep(.2, .6, k.u)); t = over(t, '#d8482c', sstep(.6, .9, k.u)); c = put(c, t, k.of(6) + k.of(7)); return c, .001 * fbm(p, 110, 3) * (k.part < 5), .5 + .12 * fbm(p, 20, 7)
    return finish(name, join(bits), paint, .5, .6, thinner=(7,))


@life('blue-sea-star', 'x')
def _(name):
    # Linckia laevigata: five long arms like tubes, each as thick at the end as at the start, a tiny disc, smooth bright blue skin, and a paler groove under each arm.
    m = Clay((-.52, -.5, -.07), (.52, .52, .08), .0026); arms = []
    for a, l, w in ((2, .48, .25), (74, .5, -.3), (146, .47, .35), (217, .5, -.2), (289, .485, .3)): a = math.radians(a); P = [(0, 0, 0)] + [(math.sin(a + w * t * t) * l * t, math.cos(a + w * t * t) * l * t, .01 * math.sin(t * 5 + a)) for t in (.25, .5, .75, .94)]; m.limb(P, [.072, .063, .06, .057, .045], .03, (1, 1, .8)); arms.append(np.array(P))
    def groove(p): d = [along(p * [1, 1, 0], P * [1, 1, 0]) for P in arms]; i = np.argmin([q[0] for q in d], 0); return np.take_along_axis(np.array([q[0] for q in d]), i[None], 0)[0], np.take_along_axis(np.array([q[1] for q in d]), i[None], 0)[0]
    body = m.mesh(name, 2); push(body, lambda p, n, o: -.014 * np.exp(-(groove(p)[0] / .008)**2) * sstep(-.2, -.6, n[:, 2]) + .0012 * (fbm(p, 40, 3) - .5))
    def paint(k):
        p, n = k.p, k.n; d, t = groove(p); e, own = scales(p, .0125, 3, .9); c = mix(flat(p, '#2f63c8'), hexc('#1f4aa8'), fbm(p, 6, 2)); c = over(c, '#4f86e0', .45 * own); c = over(c, '#173a8a', .2 * sstep(.14, .02, e)); c = over(c, '#8fb4f2', .55 * sstep(.24, .14, cells(p, 26, 8)) * sstep(-.2, .3, n[:, 2])); c = over(c, '#16306e', .4 * sstep(.5, .7, fbm(p, 20, 9))); low = sstep(-.25, -.7, n[:, 2]); c = over(c, '#8fb0d8', .6 * low); c = over(c, '#e9dca8', .9 * low * sstep(.014, .007, d)); c = over(c, '#3a3f66', .5 * sstep(.965, .995, t)); return c, .0006 * sstep(.02, .3, e), .42 + .12 * fbm(p, 20, 7)
    J = Joints()
    for i, P in enumerate(arms): a = P[2] / np.linalg.norm(P[2]); J.add(f'arm{i}', P[1], (a[1], -a[0], 0), amp=.05, phase=i * 2.5); J.add(f'tip{i}', P[3], (a[1], -a[0], 0), f'arm{i}', amp=.09, phase=i * 2.5 - .8)
    def moves(p):
        out = np.zeros((len(p), 3)); d = np.array([along(p, P)[0] for P in arms]); w = d.argmin(0)
        for i, P in enumerate(arms): on = w == i; g_ = J.weigh(along(p, P)[1], [(.15, .4, f'arm{i}'), (.58, .8, f'tip{i}')]); out[on] = g_[on]
        return out
    return finish(name, body, paint, rig=(J, moves))


@life('painted-spiny-lobster')
def _(name):
    # Panulirus versicolor: no claws, a spiny shell in blue-black and white, a white line across each ring of the tail, blue legs with white lines, and two thick white feelers on pink bases, much longer than its body.
    m = Clay((-.27, -.5, -.16), (.27, .52, .12), .0021); g = np.random.default_rng(4)
    m.loft((.25, -.06), [(0, .03), (.1, .047), (.35, .062), (.65, .067), (.9, .063), (1, .055)], [(0, .03), (.1, .045), (.35, .058), (.65, .062), (.9, .057), (1, .048)], [(0, .024), (.1, .036), (.35, .047), (.65, .05), (.9, .046), (1, .04)], [(0, .004), (1, 0)], 2.1)
    for i in range(6): y = -.045 - i * .045; q = .061 - .0035 * i; m.ball((0, y - .023, .001 - .004 * i), (q, .031, q * .9), .0035); m.ball((q * .93, y - .026, -.028 - .003 * i), (.0075, .015, .024), .005, ('Y', -14), mirror=True)
    fan = dict(k=.006, toes=0, bump=.1, round_tip=.3, shape=.3); m.sheet(3, [(0, (-.022, -.31, -.022), (.022, -.31, -.022), .009), (.6, (-.03, -.4, -.03), (.03, -.4, -.03), .0052), (1, (-.032, -.48, -.038), (.032, -.48, -.038), .0038)], **fan)
    for a, tip in ((.034, (.075, -.474)), (.05, (.125, -.44))): q = V(tip[0], tip[1], -.04); r = V(a - .012, -.31, -.024); d = (q - r) / np.linalg.norm(q - r); w = V(-d[1], d[0], 0); m.sheet(3, [(0, r + w * .009, r - w * .009, .008), (.45, r + d * .07 + w * .028, r + d * .07 - w * .028, .0052), (1, q + w * .031, q - w * .031, .0038)], mirror=True, **fan)
    legs = []
    for i, (y, kx, ky, tx, ty) in enumerate(((.17, .11, .27, .16, .36), (.13, .15, .17, .235, .24), (.085, .165, .095, .25, .1), (.04, .16, .01, .24, -.03), (-.005, .13, -.07, .19, -.15))):
        path = [(.036, y, -.034), (.07, y + (ky - y) * .3, -.03), (kx, ky, .012), ((kx + tx) / 2 + .014, (ky + ty) / 2, -.045), (tx, ty, -.14)]; r = [.0115, .0098, .0078, .0062, .0024]
        for sg in (1, -1): q = [V(*a) * [sg, 1, 1] for a in path]; legs.append((sg, i, q)); [m.limb([a, b], [ra, rb], .004) for a, b, ra, rb in zip(q, q[1:], r, r[1:])]; [m.ball(a, c * 1.2, .004) for a, c in zip(q[1:4], r[1:4])]
    base = [V(.034, .235, .006), V(.052, .275, .012), V(.06, .32, .016), V(.075, .36, .022)]
    m.limb(base, [.021, .0225, .021, .0165], .006, mirror=True); [m.ball(q, .0235, .004, mirror=True) for q in base[1:3]]; m.limb([(.014, .24, .026), (.03, .262, .038)], [.01, .009], .005, mirror=True)
    body = m.mesh(name, 1); push(body, lambda p, n, o: .0009 * (fbm(p, 80, 3, 3) - .5) - .0035 * np.exp(-((p[:, 1] - .1 - .4 * np.abs(p[:, 0])) / .0035)**2) * (np.abs(p[:, 0]) < .07) * (p[:, 2] > -.02)); bits = [body]; co = coords(body.data); back = co[(np.abs(co[:, 0]) < .07) & (co[:, 1] > -.05) & (co[:, 1] < .25) & (co[:, 2] > .0)]
    for sg in (1, -1):
        bits.append(cone(6, (sg * .02, .225, .04), (sg * .03, .272, .078), .0095, bend=(0, .012, 0), nu=12, nv=9)); bits.append(orb(5, (sg * .036, .262, .042), (.0105, .0105, .0105), turn=sg * 40)); path = [V(sg * .075, .355, .022), V(sg * .11, .42, .045), V(sg * .17, .42, .085), V(sg * .235, .25, .11), V(sg * .255, .0, .1), V(sg * .24, -.24, .07), V(sg * .21, -.42, .03)]; bits.append(tube(7, path, [.0125, .0105, .009, .007, .0052, .0034, .001], 9, 90))
        for e in (0, .02): bits.append(tube(8, [V(sg * .012, .25, .014), V(sg * (.018 + e), .33, .02), V(sg * (.03 + e * 2), .41, .02 + e), V(sg * (.05 + e * 3), .48, .03 + e)], [.0042, .0032, .0022, .0007], 6, 20))
        for i in range(5): y = -.075 - i * .045; bits.append(cone(9, (sg * .026, y, -.034), (sg * .036, y - .022, -.066), .0098, .3, nu=10, nv=8, side=(0, 1, .4)))
        for q in base[:3]: [bits.append(cone(6, (q + V(dx, .004, dz)) * [sg, 1, 1], (q + V(dx * 1.75, .02, dz * 1.75)) * [sg, 1, 1], .0038, nu=7, nv=5)) for dx, dz in ((.014, .012), (-.01, .016), (.019, -.006))]
    for i in range(60):  # spines that point forwards over the shell
        q = back[g.integers(len(back))]; o = V(q[0], .0, q[2]); o /= np.linalg.norm(o) + 1e-9; l = g.uniform(.008, .015); bits.append(cone(6, q - o * .002, q + o * l * .6 + V(0, l, 0), .0036, nu=6, nv=4))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); legd = np.min([np.where(t > .13, d, 1) - .0135 for d, t in (along(p, q) for _, _, q in legs)], 0); leg = (legd < 0) * (ax > .045) * (k.part < .5) * (y < .4) * 1.; tail = (y < -.045) * (ax < .075) * (1 - leg); base_ = np.min([along(p, [q * [s, 1, 1] for q in base])[0] for s in (1, -1)], 0); horn = sstep(.029, .024, base_) * (y > .243) * (k.part < 4)
        c = mix(flat(p, '#14203a'), hexc('#1f3a4f'), fbm(p, 12, 3)); q = warp(p * [1, 1, 1], 26, .016); w = np.abs(fbm(q, 24, 7, 2) - .5); c = over(c, '#e9e6d2', .92 * sstep(.05, .022, w) * (1 - tail) * (1 - leg)); c = over(c, '#b98a3a', .7 * sstep(.58, .68, fbm(q, 17, 27)) * (1 - tail) * (1 - leg) * sstep(-.02, .02, z)); c = over(c, '#f1efe0', .85 * (1 - tail) * (1 - leg) * sstep(.005, .002, np.abs(ax - .05 - .03 * (y - .1))) * (y < .22) * (y > -.05))
        ring = (-.045 - y) / .045; t = mix(flat(p, '#1c4a55'), hexc('#24606a'), fbm(p, 20, 5)); f = ring % 1; t = over(t, '#0c1a26', .85 * sstep(.2, .1, np.abs(f - .78))); t = over(t, '#f4f4ea', sstep(.075, .045, np.abs(f - .8))); t = over(t, '#e9e4cf', .6 * sstep(.3, .2, cells(p, 90, 6)) * sstep(.02, -.01, z)); c = put(c, t, tail)
        lx = np.min([along(p, [a + V(0, 0, .0065) for a in q])[0] for _, _, q in legs], 0); lc = mix(flat(p, '#173a7a'), hexc('#10203f'), fbm(p, 26, 4)); lc = over(lc, '#f1f2ea', .95 * sstep(.0055, .0035, lx)); lc = over(lc, '#c9a25a', .5 * sstep(-.125, -.138, z)); c = put(c, lc, leg)
        fc = mix(flat(p, '#2d8f94'), hexc('#dfe29a'), sstep(.15, .75, k.v)); fc = over(fc, '#1d6f86', .5 * sstep(.5, .9, np.cos(k.u * 2 * PI * 7)) * sstep(.7, .3, k.v)); fc = over(fc, '#2f9fd0', .9 * sstep(.86, .92, k.v)); fc = over(fc, '#f7f7ea', sstep(.965, .99, k.v)); c = put(c, fc, k.of(3) * sstep(0, .15, k.v)); hc = mix(flat(p, '#e9877f'), hexc('#f3b3a2'), fbm(p, 20, 8)); hc = over(hc, '#1a1520', .9 * sstep(.3, .22, cells(p, 42, 12))); hc = over(hc, '#f5efe2', .6 * sstep(.35, .37, y)); c = put(c, hc, horn); c = over(c, '#d9c9a0', .6 * sstep(-.3, -.8, n[:, 2]) * (1 - leg) * (k.part < .5))
        eyes, thorn, feel, thin_, pad = (k.of(i) for i in (5, 6, 7, 8, 9)); c = over(c, '#07080a', eyes); tc = mix(flat(p, '#1d2c44'), hexc('#efe6cd'), sstep(.35, .7, k.u)); c = put(c, tc, thorn); fl = mix(flat(p, '#f3ede0'), hexc('#d9c9b4'), .5 + .5 * np.sin(k.u * 420)); fl = over(fl, '#8a7a70', .5 * sstep(.6, .9, np.sin(k.u * 58) * .5 + .5) * sstep(.3, .6, k.u)); c = put(c, fl, feel); c = put(c, mix(flat(p, '#2b5a8f'), hexc('#f0eee2'), (np.sin(k.u * 60) > 0) * 1.), thin_); c = over(c, '#3f8a8c', pad)
        smooth_ = (k.part < 4); return c, smooth_ * (-.0006 * sstep(.24, .08, cells(p, 190, 5)) + .0005 * fbm(p, 130, 3)) + feel * .0004 * np.sin(k.u * 420), (.34 + .18 * fbm(p, 26, 2)) * (1 - eyes) + .1 * eyes
    J = Joints()
    for sg, i, q in legs: a = f'{i}{sg}'; J.add('hip' + a, q[0], (0, 0, 1), amp=.17, phase=i * 1.9 + (PI if sg > 0 else 0)); J.add('knee' + a, q[2], (0, 1, 0), 'hip' + a, amp=sg * .15, phase=i * 1.9 + (PI if sg > 0 else 0) + PI / 2)
    lines = {}
    for sg in (1, -1): lines[sg] = bend([V(sg * .075, .355, .022), V(sg * .11, .42, .045), V(sg * .17, .42, .085), V(sg * .235, .25, .11), V(sg * .255, .0, .1), V(sg * .24, -.24, .07), V(sg * .21, -.42, .03)], 40); J.add(f'feel{sg}', lines[sg][0], (0, .3, 1), amp=.08, phase=1.4 * sg, freq=.5); J.add(f'tip{sg}', lines[sg][18], (0, .3, 1), f'feel{sg}', amp=.12, phase=1.4 * sg - .9, freq=.5)
    J.add('tail', (0, -.05, 0), (1, 0, 0), amp=.03, freq=.5); J.add('fan', (0, -.31, -.02), (1, 0, 0), 'tail', amp=.07, freq=.5, phase=-.7)
    def moves(p):
        out = J.weigh(-p[:, 1], [(.05, .15, 'tail'), (.28, .34, 'fan')]); out[np.abs(p[:, 0]) > .145] = 0; best = np.full(len(p), .018)
        for sg, i, q in legs: d, t = along(p, q); on = (d < best) & (t > .1); w = J.weigh(t, [(.1, .22, f'hip{i}{sg}'), (.45, .53, f'knee{i}{sg}')]); out[on] = w[on]; best[on] = d[on]
        for sg, P in lines.items(): d, t = along(p, P); on = (d < .0145) & (best > .0179) & (t > .005); w = J.weigh(t, [(.0, .05, f'feel{sg}'), (.38, .55, f'tip{sg}')]); out[on] = w[on]
        return out
    fine = lambda p: np.maximum(.55 * (np.hypot(p[:, 0], p[:, 1] - .26) < .08), .9 * (np.min([along(p, P)[0] for P in lines.values()], 0) < .014)); return finish(name, join(bits), paint, .42, .55, rig=(J, moves), detail=fine)

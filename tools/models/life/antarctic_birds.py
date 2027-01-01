"""Penguins and seabirds of the Antarctic Peninsula, for issue #343."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, sstep
from body import Joints
from sculpt import Clay, V, along, blade, cone, finish, fuse, join, orb, push, scales, skin
from sculpted import over
from life.reef_fish import put

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


# --- penguins -------------------------------------------------------------------------------------------
def penguin(name, bill, bill_r, head, foot, brush, eye, iris, stout=1.):
    """It is made as it swims, with its neck and feet held straight. At rest the joints stand it up: the neck bends, the feet turn forwards, the flippers hang and the tail props it up behind.
    bill: the line of the bill. head(s) paints the head, from s.sym. foot: the colour of the feet. brush: how long the tail is."""
    y0, L = .438, .85; k = lambda t: [(a, b * (1 if a < .2 else stout)) for a, b in t]
    W = k([(0, .012), (.02, .032), (.055, .0465), (.1, .051), (.15, .05), (.2, .053), (.27, .072), (.35, .096), (.46, .113), (.58, .119), (.7, .114), (.81, .094), (.9, .062), (.96, .036), (1, .018)]); U = k([(0, .012), (.02, .032), (.055, .046), (.1, .05), (.15, .05), (.2, .053), (.27, .068), (.35, .086), (.46, .098), (.58, .101), (.7, .096), (.81, .08), (.9, .057), (.96, .036), (1, .016)]); D = k([(0, .012), (.02, .032), (.055, .046), (.1, .051), (.15, .052), (.2, .057), (.27, .078), (.35, .1), (.46, .117), (.58, .123), (.7, .117), (.81, .094), (.9, .06), (.96, .034), (1, .016)])
    m = Clay((-.15, -.53, -.15), (.15, .53, .13), .0019); m.loft((y0, y0 - L), W, U, D, [(0, .004), (.1, .003), (.25, 0), (1, .006)], 2.03); m.limb(bill, bill_r, .009, (.72, 1, 1.05)); m.ball((.03, .402, .017), (.014, .022, .014), .012, mirror=True); S_ = lambda y: np.clip((y0 - y) / L, 0, 1)
    for sg in (1, -1): m.limb([(sg * .047, -.33, -.045), (sg * .05, -.395, -.046), (sg * .052, -.432, -.044)], [.042, .027, .0185], .02)
    m.sheet(2, [(0, (.062, -.425, -.044), (.042, -.425, -.044), .0125), (.35, (.071, -.45, -.045), (.034, -.45, -.045), .0098), (1, (.09, -.503, -.047), (.018, -.505, -.047), .0052)], .009, 3, .5, .2, .06, mirror=True, shape=.3); body = m.mesh(name)
    flip = [(0, (.088, .185, -.002), (.098, .105, -.002), .016), (.2, (.142, .182, -.006), (.138, .103, -.006), .0115), (.45, (.215, .145, -.014), (.196, .068, -.014), .0085), (.75, (.292, .078, -.023), (.266, .014, -.023), .006), (.93, (.332, .024, -.028), (.312, -.014, -.028), .0042), (1, (.34, .002, -.029), (.33, -.014, -.029), .0026)]; q_ = np.array([[a, *f_, *b_, h_] for a, f_, b_, h_ in flip]); fit = [np.polyfit(q_[:, 0], q_[:, i], 3) for i in range(1, 8)]; flip = [(a, V(*[np.polyval(c_, a) for c_ in fit[:3]]), V(*[np.polyval(c_, a) for c_ in fit[3:6]]), max(.0024, float(np.polyval(fit[6], a)))) for a in np.linspace(0, 1, 14)]; fuse(body, blade('flip', 1, flip, mirror=True, tip=.16, nu=46, nv=60), .02, 18)
    beak0 = V(*bill[0]); lip = lambda p: np.abs(p[:, 2] - np.interp(p[:, 1], [q[1] for q in bill], [q[2] for q in bill]) + .002) + .1 * (p[:, 1] < .41)
    push(body, lambda p, n, o: np.where(o[:, 0] < .5, -.0016 * np.exp(-(lip(p) / .0011)**2) + .0022 * sstep(.43, .4, p[:, 1]) * (fbm(p * [1, .35, 1], 150, 3, 2) - .5), 0)); ex = skin(body, *eye, .003); bits = [body]; g = np.random.default_rng(3)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0052), *eye), (.0085, .0092, .0092), turn=sg * 24))
        for i in range(3): x = (.088, .054, .02)[i]; bits.append(cone(6, (sg * x, -.494, -.044), (sg * (x + .001), -.513, -.0405), .0042, nu=7, nv=5))
    for i in range(13):  # a brush of stiff tail feathers, one above another
        t = (i - 6) / 6; a, b = V(.026 * t, -.36, .03 - .006 * abs(t)), V(.062 * t, -.36 - brush * (1 - .22 * abs(t)), .05 - .012 * abs(t)); d = (b - a) / np.linalg.norm(b - a); s = V(d[1], -d[0], 0) * .0095; bits += blade('tail', 4, [(0, a + s, a - s, .0026), (.5, (a + b) / 2 + s * .9, (a + b) / 2 - s * .9, .0019), (1, b + s * .25, b - s * .25, .0007)], nu=10, nv=14, sharp=.2, tip=.1)
    def paint(k):
        p, n = k.p, k.n; s = type('S', (), {})(); s.p, s.n, s.k = p, n, k; s.x, s.y, s.z = p.T; s.sym = np.stack([np.abs(s.x), s.y, s.z], 1); s.s = S_(s.y); s.up = s.z / np.where(s.z > 0, curve(U, s.s), curve(D, s.s)); s.skin = k.of(0); n1 = fbm(p, 24, 1) - .5
        e, own = scales(s.sym * [1, .5, 1], .0046, 4, .5, k.part < 1.5); tip_ = sstep(.3, 0, e); dark = mix(flat(p, '#15171b'), hexc('#262c35'), fbm(p, 12, 2)); dark = over(dark, '#46536a', .42 * tip_ * (.25 + .75 * own) * sstep(.33, .2, s.y)); pale = mix(flat(p, '#f4f2ec'), hexc('#dfdcd2'), sstep(.45, .75, fbm(p * [1, .4, 1], 26, 7))); pale = over(pale, '#cbb39a', .18 * sstep(.5, .7, fbm(p, 8, 12)) * sstep(.0, -.3, s.y)); s.dark, s.pale = dark, pale
        edge = np.interp(s.y, [-.42, -.34, -.25, -.1, .08, .17, .21, .25, .29, .34], [-.35, -.1, .12, .2, .14, .08, .12, .24, .3, .3]) + n1 * .1; c = put(pale, dark, sstep(-.05, .05, s.up - edge)); c = put(c, head(s, c), sstep(.262, .275, s.y + .012 * n1) * s.skin)
        w = mix(flat(p, '#181a1f'), hexc('#2b323c'), fbm(p, 30, 3)); w = over(w, '#4d5b70', .45 * sstep(.24, .12, cells(p * [1, 1, .3], 120, 5))); w = over(w, '#f2f0ea', .95 * sstep(.87, .91, k.u)); below = mix(flat(p, '#eeebe4'), hexc('#d5cfc6'), fbm(p, 20, 9)); below = over(below, '#1a1c21', .95 * np.maximum(sstep(.14, .09, k.u), sstep(.86, .93, k.v) * sstep(.8, .6, k.u))); w = put(w, below, sstep(.05, -.1, n[:, 2])); c = put(c, w, k.of(1) * sstep(.02, .1, k.v)); c = put(c, mix(flat(p, '#121317'), hexc('#30343b'), .7 * sstep(.35, .5, k.u) * sstep(.65, .5, k.u)), k.of(4))
        leg = np.maximum(k.of(2), s.skin * sstep(-.405, -.42, s.y) * (s.z < -.02)); rib = .5 + .5 * np.cos((k.u * 3 - .5) * 2 * PI); f = mix(flat(p, foot), hexc(foot) * .72, .7 * sstep(.6, .15, rib) * k.of(2)); f = over(f, '#3a2a26', .45 * sstep(.2, -.5, -n[:, 2]) * 0 + .5 * sstep(.3, .7, n[:, 2]) * k.of(2) * 0); f = f * (.84 + .26 * sstep(.1, .35, cells(p, 150, 5)))[:, None]; c = put(c, f, leg); c = over(c, '#1f1a18', k.of(6)); b = s.skin * sstep(0, .0012, s.y - s.face) if hasattr(s, 'face') else 0; c = over(c, '#1a1113', .8 * s.skin * sstep(.0014, .0005, lip(p)) * (s.y > .43))
        r = np.linalg.norm(s.sym - [ex, *eye], axis=1); c = over(c, '#101114', .55 * s.skin * sstep(.0118, .0095, r)); ec = mix(flat(p, '#060606'), hexc(iris), sstep(.17, .2, k.u)); ec = over(ec, '#15100c', sstep(.36, .42, k.u)); c = put(c, ec, k.of(5)); down = (1 - k.of(5)) * (1 - k.of(6)) * (1 - leg); return c, down * (.00016 * sstep(0, .4, e) + .00022 * fbm(p * [1, .3, 1], 260, 2)) + leg * .0005 * cells(p, 150, 5), (.6 - .16 * leg) * (1 - k.of(5)) + .06 * k.of(5)
    J = Joints(); J.add('neck', (0, .255, -.01), (1, 0, 0), amp=.03, rest=-.72); J.add('head', (0, .36, .0), (1, 0, 0), 'neck', amp=.03, phase=.8, rest=-.68); J.add('tail', (0, -.355, .025), (1, 0, 0), amp=.06, phase=1, rest=-.85)
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('hang' + s, (sg * .092, .145, 0), (0, 0, 1), rest=-sg * .82); J.add('beat' + s, (sg * .1, .145, 0), (0, 1, 0), 'hang' + s, amp=-sg * .16, bias=-sg * .04); J.add('foot' + s, (sg * .052, -.43, -.044), (1, 0, 0), amp=.07, phase=sg, freq=.5, rest=1.45)
    def moves(p):
        out = J.weigh(p[:, 1], [(.2, .31, 'neck'), (.325, .395, 'head')]); brush_ = (p[:, 1] < -.345) & (p[:, 2] > .008); out[brush_] = J.weigh(-p[:, 1], [(.35, .385, 'tail')])[brush_]
        for sg, s in ((1, 'r'), (-1, 'l')):
            on = (p[:, 0] * sg > .0) & (p[:, 1] < -.41) & (p[:, 2] < -.02); out[on] = J.weigh(-p[:, 1], [(.418, .442, 'foot' + s)])[on]; X = p[:, 0] * sg; far = X - curve(W, S_(p[:, 1])); on = (far > -.004) & (p[:, 1] < .2) & (p[:, 1] > -.03) & (np.abs(p[:, 2]) < .045) & (X > .09); w = J.weigh(X, [(.094, .13, 'hang' + s)]); w2 = J.weigh(X, [(.06, .07, 'hang' + s), (.13, .17, 'beat' + s)]); out[on] = np.where((X > .13)[:, None], w2, w)[on]
        return out
    return finish(name, join(bits), paint, .6, .45, rig=(J, moves), detail=lambda p: np.maximum(.85 * sstep(.34, .38, p[:, 1]), .7 * ((p[:, 1] < -.42) & (p[:, 2] < -.02))))


@life('chinstrap-penguin')
def _(name):
    # Pygoscelis antarcticus: a white face and throat under a black cap, a thin black line under the chin from ear to ear, a black bill, red-brown eyes and pink feet.
    def head(s, c):
        y, z, x = s.y, s.z, s.sym[:, 0]; w = .008 * (fbm(s.p, 60, 3) - .5); cap = sstep(-.0025, .0025, z + w * .6 - np.interp(y, [.26, .3, .335, .36, .385, .41, .43, .44], [.018, .016, .01, .013, .0235, .031, .024, .016])); c = put(s.pale, s.dark, cap)
        line = np.abs(y - np.interp(z, [-.055, -.04, -.02, 0, .015], [.386, .381, .37, .36, .353]) + w * .3); c = put(c, flat(s.p, '#131418'), sstep(.0042, .0026, line) * (z < .016)); bill = sstep(.0, .004, y - (.433 + .1 * np.abs(z - .003))); return put(c, mix(flat(s.p, '#17171a'), hexc('#34343a'), fbm(s.p, 60, 4)), bill)
    return penguin(name, [(0, .415, .003), (0, .445, .002), (0, .475, -.001), (0, .5, -.009)], [.027, .0165, .0098, .0022], head, '#e0a294', .135, (.4035, .0165), '#8a4a26', .97)


@life('gentoo-penguin')
def _(name):
    # Pygoscelis papua: a black head with a white band over its crown from eye to eye, a white ring round each eye, white flecks, a long orange-red bill with a black ridge, orange feet and the longest tail of any penguin.
    def head(s, c):
        y, z = s.y, s.z; w = .01 * (fbm(s.p, 60, 3) - .5); c = put(s.pale, s.dark, np.maximum(sstep(.282, .29, y + w * 1.5), sstep(-.06, .06, s.up - .12))); band = sstep(.0165, .0125, np.abs(y - np.interp(z, [.018, .03, .05], [.398, .389, .38]) + w) + .007 * sstep(.03, .05, z)) * sstep(.0195, .0235, z); c = put(c, s.pale, band); c = put(c, s.pale, .8 * sstep(.24, .15, cells(s.sym, 95, 6)) * sstep(.5, .62, fbm(s.p, 20, 8)) * sstep(.31, .35, y)); ring = np.linalg.norm(s.sym[:, 1:] - [.4035, .0165], axis=1); c = put(c, s.pale, sstep(.0155, .0135, ring) * sstep(.0098, .0115, ring) * (s.sym[:, 0] > .02))
        bill = sstep(0, .004, y - (.431 + .12 * np.abs(z - .003))); b = mix(flat(s.p, '#e5532a'), hexc('#c93a1c'), fbm(s.p, 40, 4)); b = over(b, '#1a1618', sstep(.0015, .0045, z - np.interp(y, [.43, .46, .5], [.0105, .0045, -.008]))); return put(c, b, bill)
    return penguin(name, [(0, .412, .003), (0, .445, .0015), (0, .476, -.001), (0, .502, -.008)], [.028, .0165, .0092, .0022], head, '#e8843c', .15, (.4035, .0165), '#7a4a2a', 1.0)


# --- seabirds -------------------------------------------------------------------------------------------
def seabird(name, loft, span, half, chord, head, eye, eye_r, iris, coat, wing, tail, feet, gape, quills=10, hand=1., ruff=.5):
    """A bird in flight. loft: W, U, D, C along span. half: how far out each wing reaches. chord: how broad it is, where 1 is a booby's. head(clay) adds the bill and brows. coat(s) paints the skin, and wing(s, t, c, below) the
    feathers, where t is how far out they are and c how far back. tail: (root y, its end in the middle, at the sides, half its width, half the width of one feather). feet: (colour, (x, y, z) of the heel, length) or None. gape: the line of its mouth, as (y, z)."""
    W, U, D, C = loft; y0, y1 = span; f = half / .925; S_ = lambda y: np.clip((y0 - y) / (y0 - y1), 0, 1); w = max(b for _, b in W) + .025; m = Clay((-w, y1 - (.16 if feet else .03), -w), (w, .525, w), .0017); m.loft(span, W, U, D, C, 2.0); head(m)
    if feet:
        col, h, l = feet
        for sg in (1, -1): m.limb([(sg * h[0], h[1] + .1, h[2] + .02), (sg * h[0] * 1.05, h[1] + .045, h[2] + .004), (sg * h[0] * 1.08, h[1], h[2])], [.017, .0078, .0058], .012)
        m.sheet(2, [(0, (h[0] + .006, h[1] + .006, h[2] - .001), (h[0] - .005, h[1] + .006, h[2] - .001), .0052), (.3, (h[0] + .014, h[1] - l * .28, h[2] - .003), (h[0] - .01, h[1] - l * .28, h[2] - .003), .0038), (1, (h[0] + .032, h[1] - l, h[2] - .006), (h[0] - .022, h[1] - l, h[2] - .006), .0022)], .006, 3, .45, .16, .05, mirror=True, shape=.25)
    body = m.mesh(name); q = lambda x, y, z, b=False: (x * f, (y if not b else y), z); ch = lambda a, b: a - (a - b) * chord
    lead = [(0, (.045, .15, .026), (.045, ch(.15, -.07), .016), .018), (.3, q(.19, .17, .044), q(.19, ch(.17, .012), .034), .013), (.62, q(.36, .215, .05), q(.36, ch(.215, .085), .041), .009), (.86, q(.48, .182, .044), q(.47, ch(.182, .105), .038), .0054), (1, q(.545, .142, .04), q(.535, ch(.142, .11), .037), .0025)]; fuse(body, blade('wing', 1, lead, nu=56, nv=70, sharp=.5, mirror=True), .026, 24)
    lip = lambda p: np.abs(p[:, 2] - np.interp(p[:, 1], [a for a, _ in gape], [b for _, b in gape])) + (p[:, 1] < gape[0][0] - .002) * 1.
    push(body, lambda p, n, o: np.where(o[:, 0] < .5, -.0015 * np.exp(-(lip(p) / .001)**2) + .003 * ruff * (fbm(p * [1, .3, 1], 200, 3, 2) - .5) * sstep(gape[0][0] + .01, gape[0][0] - .03, p[:, 1]), 0)); ex = skin(body, *eye, .003); bits = [body]
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - eye_r * .5), *eye), (eye_r, eye_r * 1.05, eye_r * 1.05), turn=sg * 22))
        def quill(part, a, b, w_, h=.0013, n_=20):
            a, b = V(*a), V(*b); d = (b - a) / np.linalg.norm(b - a); s = V(d[1], -d[0], 0); at = lambda t, k: (a + (b - a) * t + s * w_ * k + V(0, 0, .012 * math.sin(t * PI))) * [sg, 1, 1]; return blade('quill', part, [(0, at(0, .5), at(0, -.5), h), (.3, at(.3, .9), at(.3, -1), h), (.75, at(.75, .7), at(.75, -.95), h * .8), (1, at(1, .45), at(1, -.65), h * .5)], nu=12, nv=n_, sharp=.1, tip=.22)
        for i in range(quills):
            t = i / (quills - 1); bits += quill(3, q(.52 - .14 * t, .15 + .02 * t, .038 - .0012 * i), q(.925 - .5 * t**.9, (-.035 - .026 * t**2 + .024 * math.sin(t * PI)) + .02 * (1 - chord), .03 - .0008 * i), (.0145 + .007 * t) * (.35 + .65 * f) * hand)
        edge_ = []
        for j in range(53): v = j / 52; bump = .011 * abs(math.sin(v * PI * 13))**.7; X = .05 + .385 * v; fy = np.interp(X, [.05, .2, .37, .44], [.04, .07, .14, .15]); edge_.append((v, (sg * (X * f if v > .15 else .05 + (X * f - .05) * min(1, v / .15)), fy, np.interp(X, [.05, .37, .44], [.021, .039, .038])), (sg * (X * f if v > .15 else .05 + (X * f - .05) * min(1, v / .15)), ch(fy, np.interp(X, [.05, .25, .44], [-.07, -.066, -.048])) - bump, np.interp(X, [.05, .44], [.01, .019])), .0022))
        bits += blade('arm', 7, edge_, nu=26, nv=160, sharp=.2, tip=.02)
    r, mid, out_, wid, one = tail
    for i in range(6):
        for sg in (1, -1): a, b = V(sg * .004 * i, r, .014 - .001 * i), V(sg * (.004 + wid * i / 5), mid + (out_ - mid) * (i / 5)**1.6, .006 - .0016 * i); d = (b - a) / np.linalg.norm(b - a); s = V(d[1], -d[0], 0) * one; bits += blade('tail', 4, [(0, a + s * .5, a - s * .5, .0015), (.5, (a + b) / 2 + s, (a + b) / 2 - s, .0012), (.85, a + (b - a) * .85 + s * .8, a + (b - a) * .85 - s * .8, .001), (1, b + s * .3, b - s * .3, .0006)], nu=12, nv=20, sharp=.1, tip=.12)
    if feet:
        for sg in (1, -1):
            for x in (.03, .005, -.02): bits.append(cone(6, (sg * (h[0] + x), h[1] - l + .002, h[2] - .005), (sg * (h[0] + x), h[1] - l - .009, h[2] - .008), .0017, nu=6, nv=4))
    def paint(k):
        p, n = k.p, k.n; s = type('S', (), {})(); s.p, s.n, s.k = p, n, k; s.x, s.y, s.z = p.T; s.sym = np.stack([np.abs(s.x), s.y, s.z], 1); s.s = S_(s.y); s.up = (s.z - curve(C, s.s)) / np.where(s.z > curve(C, s.s), curve(U, s.s), curve(D, s.s)); s.top = sstep(-.15, .35, n[:, 2]); s.e, s.own = scales(p * [1, .5, .6], .0088, 3, .6, (k.part < 1.5) & (s.y < .25)); below = sstep(.1, -.3, n[:, 2]); s.skin = k.of(0); s.ex = ex; c = coat(s)
        shaft = sstep(.1, .04, np.abs(k.u - .4)); t = np.clip(s.sym[:, 0] / f, 0, 1); c = put(c, wing(s, t, k.u, below), k.of(1) * sstep(.05, .085, s.sym[:, 0])); a = k.of(7); fl = k.v * 13; midl = np.abs(fl % 1 - .5); q_ = wing(s, t, .55 + .45 * k.u, below); q_ = q_ * (1 - .3 * sstep(.43, .49, midl) + .08 * sstep(.07, .03, midl))[:, None]; c = put(c, q_, a); q_ = wing(s, .55 + .45 * k.v, .5 + .5 * k.u, below); q_ = q_ * (1 + .12 * shaft - .2 * sstep(.1, .02, k.u) - .18 * sstep(.93, 1, k.u))[:, None]; c = put(c, q_, k.of(3)); q_ = s.tail if hasattr(s, 'tail') else wing(s, 0 * t + .3, .8 + 0 * t, below); c = put(c, q_ * (1 + .1 * shaft - .2 * sstep(.1, .02, k.u))[:, None], k.of(4))
        r_ = np.linalg.norm(s.sym - [ex, *eye], axis=1); c = over(c, '#15130f', .6 * s.skin * sstep(eye_r * 1.4, eye_r * 1.05, r_)); c = over(c, '#141112', .85 * s.skin * sstep(.0013, .0004, lip(p))); ec = mix(flat(p, '#060606'), hexc(iris), sstep(.17, .2, k.u)); ec = over(ec, '#120f0c', sstep(.37, .42, k.u)); c = put(c, ec, k.of(5)); leg = k.of(2)
        if feet: leg = np.maximum(leg, s.skin * sstep(h[1] + .06, h[1] + .045, s.y) * (s.z < h[2] + .016)); rib = .5 + .5 * np.cos((k.u * 3 - .5) * 2 * PI); c = put(c, mix(flat(p, feet[0]), hexc(feet[0]) * .7, .7 * sstep(.6, .15, rib) * k.of(2)), leg)
        c = over(c, '#17130f', k.of(6)); soft = (1 - k.of(5)) * (1 - leg); return c, soft * (.0003 * sstep(0, .4, s.e) + .0003 * fbm(p * [1, .25, 1], 300, 2)) + k.of(3) * .0004 * shaft, (.68 - .25 * leg - .25 * getattr(s, 'bare', 0)) * (1 - k.of(5)) + .06 * k.of(5)
    J = Joints()
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('arm' + s, (sg * .06, .05, .025), (0, 1, 0), amp=-sg * .42, bias=-sg * .1, rest=-sg * .08); J.add('hand' + s, (sg * .37 * f, .15, .04), (.12 * sg, 1, 0), 'arm' + s, amp=-sg * .36, phase=-1.05, bias=sg * .1, rest=sg * .06)
    J.add('tail', (0, r, .012), (1, 0, 0), amp=.05, phase=1)
    def moves(p):
        out = J.weigh(-p[:, 1], [(-r - .01, -r + .06, 'tail')]); out[p[:, 2] < -.035] = 0
        for sg, s in ((1, 'r'), (-1, 'l')): on = (p[:, 0] * sg > .055) & (p[:, 1] > -.16); w_ = J.weigh(p[:, 0] * sg, [(.05, .13, 'arm' + s), (.32 * f, .44 * f, 'hand' + s)]); out[on] = w_[on]
        return out
    return finish(name, join(bits), paint, .6, .45, rig=(J, moves), detail=lambda p: np.maximum(.9 * sstep(eye[0] - .04, eye[0] - .01, p[:, 1]) * (np.abs(p[:, 0]) < .1), .8 * ((p[:, 2] < -.045) & (p[:, 1] < y1 + .05))))


@life('snow-petrel')
def _(name):
    # Pagodroma nivea: pure white all over, with a small black eye with a dark mark in front of it, a short black bill with a tube for its nostrils on top, and dark grey feet.
    W = [(0, .016), (.05, .046), (.11, .057), (.18, .057), (.26, .06), (.38, .08), (.5, .088), (.64, .078), (.8, .05), (.92, .027), (1, .014)]; U = [(0, .016), (.05, .046), (.11, .057), (.18, .054), (.26, .052), (.38, .063), (.5, .067), (.64, .06), (.8, .042), (.92, .026), (1, .012)]; D = [(0, .016), (.05, .042), (.11, .053), (.18, .056), (.26, .062), (.38, .08), (.5, .087), (.64, .076), (.8, .048), (.92, .026), (1, .012)]; C = [(0, .008), (.11, .012), (.26, .008), (.5, 0), (1, .012)]
    def head(m): m.limb([(0, .4, .005), (0, .445, .0015), (0, .48, -.001), (0, .499, -.0105)], [.0215, .0115, .0085, .0024], .01, (.85, 1, 1)); m.limb([(0, .438, .0125), (0, .466, .0085)], [.0062, .0048], .003); m.ball((.03, .385, .024), (.012, .018, .01), .01, mirror=True)
    def coat(s):
        p = s.p; c = mix(flat(p, '#fbfbf8'), hexc('#e9ebec'), .7 * fbm(p, 14, 2)); c = over(c, '#cfd4d8', .3 * sstep(.25, .02, s.e) * s.top); bill = sstep(.0, .005, s.y - (.43 + .1 * np.abs(s.z - .005))); s.bare = bill * s.skin; c = put(c, mix(flat(p, '#16171a'), hexc('#3a3d42'), .5 * fbm(p, 60, 4)), bill); return over(c, '#2b2d31', .75 * s.skin * sstep(.0135, .006, np.linalg.norm((s.sym - [s.ex - .006, .4, .0165]) / [1, 1.3, .8], axis=1)))
    def wing(s, t, c, below): w = mix(flat(s.p, '#fafaf7'), hexc('#e6e9eb'), .8 * fbm(s.p * [.5, 1, 1], 40, 4)); return over(w, '#cdd3d8', .25 * sstep(.25, .02, s.e) * (c < .5))
    return seabird(name, (W, U, D, C), (.445, -.34), 1.08, .98, head, (.386, .0165), .0098, '#1d1612', coat, wing, (-.26, -.475, -.455, .078, .016), ('#4a5058', (.03, -.33, -.045), .075), [(.415, -.001), (.45, -.0025), (.48, -.0055), (.5, -.0125)], hand=1.05)


@life('brown-skua')
def _(name):
    # Stercorarius antarcticus: a heavy brown bird with broad wings, a thick hooked black bill, pale streaks on the back and neck, a bright white flash at the base of the long wing feathers, and a short tail.
    W = [(0, .018), (.05, .04), (.1, .048), (.17, .05), (.25, .058), (.37, .084), (.5, .096), (.64, .088), (.8, .058), (.92, .032), (1, .016)]; U = [(0, .018), (.05, .041), (.1, .048), (.17, .048), (.25, .052), (.37, .067), (.5, .074), (.64, .067), (.8, .047), (.92, .029), (1, .013)]; D = [(0, .018), (.05, .038), (.1, .046), (.17, .051), (.25, .063), (.37, .088), (.5, .096), (.64, .086), (.8, .055), (.92, .03), (1, .014)]; C = [(0, .008), (.1, .013), (.26, .01), (.5, 0), (1, .012)]
    def head(m): m.limb([(0, .385, .006), (0, .43, .004), (0, .472, .002), (0, .492, -.006), (0, .497, -.0165)], [.026, .0165, .0125, .008, .0022], .01, (.78, 1, 1)); m.ball((.026, .372, .026), (.01, .02, .009), .009, mirror=True); m.ball((0, .446, .011), (.0075, .02, .006), .005)
    def coat(s):
        p = s.p; c = mix(flat(p, '#4a382a'), hexc('#6b523c'), fbm(p * [1, .5, 1], 20, 2)); c = over(c, '#a58a68', .6 * sstep(.3, 0, s.e) * (.2 + .8 * s.own) * s.top * sstep(.45, .6, fbm(p, 16, 14))); st = fbm(s.sym * [1, .2, 1], 330, 8, 2); c = over(c, '#c0a27c', .7 * sstep(.56, .68, st) * sstep(.15, .28, s.y)); c = over(c, '#3b2c21', .5 * sstep(.35, .4, s.y) * sstep(.0, .3, s.up)); c = over(c, '#7a6048', .35 * sstep(-.2, -.7, s.up)); bill = sstep(0, .005, s.y - (.412 + .1 * np.abs(s.z - .005))); s.bare = bill * s.skin; s.tail = mix(flat(p, '#2c211a'), hexc('#463628'), fbm(p, 40, 5)); return put(c, mix(flat(p, '#1c1b1c'), hexc('#45444a'), .8 * fbm(p, 50, 4) * sstep(.48, .43, s.y)), bill)
    def wing(s, t, c, below):
        w = mix(flat(s.p, '#3e2f24'), hexc('#5c4634'), fbm(s.p * [1, .5, 1], 34, 5)); w = over(w, '#a08462', .5 * sstep(.3, 0, s.e) * s.own * (c < .5) * (1 - below)); w = over(w, '#2a1f18', .7 * sstep(.45, .6, c)); flash = s.k.of(3) * sstep(.3, .26, s.k.v + .05 * (fbm(s.p, 40, 3) - .5)); w = over(w, '#f2ede3', .95 * flash); return over(w, '#211915', .5 * s.k.of(3) * sstep(.55, .9, s.k.v))
    return seabird(name, (W, U, D, C), (.432, -.35), 1.2, 1.15, head, (.377, .0165), .0085, '#3a2417', coat, wing, (-.27, -.455, -.425, .085, .018), ('#1d1c1e', (.033, -.34, -.05), .08), [(.392, -.002), (.43, -.004), (.472, -.0045), (.494, -.0125)], hand=1.2, ruff=.8)


@life('antarctic-shag')
def _(name):
    # Leucocarbo bransfieldensis: a long neck held straight out, glossy black above and white from chin to belly, a yellow-orange wart over the bill, a bright blue ring of skin round the eye, a white bar on each wing and pink feet.
    W = [(0, .014), (.04, .026), (.09, .03), (.15, .025), (.22, .0235), (.3, .029), (.4, .052), (.52, .074), (.64, .076), (.78, .058), (.9, .032), (1, .014)]; U = [(0, .014), (.04, .026), (.09, .031), (.15, .026), (.22, .024), (.3, .028), (.4, .044), (.52, .057), (.64, .058), (.78, .046), (.9, .029), (1, .012)]; D = [(0, .014), (.04, .025), (.09, .029), (.15, .025), (.22, .026), (.3, .034), (.4, .059), (.52, .078), (.64, .078), (.78, .056), (.9, .03), (1, .012)]; C = [(0, .024), (.09, .027), (.2, .02), (.35, .006), (.5, 0), (1, .01)]
    def head(m): m.limb([(0, .395, .025), (0, .43, .0225), (0, .485, .0215), (0, .4985, .0125)], [.017, .0092, .0055, .0018], .008, (.85, 1, 1)); m.ball((.008, .415, .0345), (.0075, .0115, .0068), .004, mirror=True); m.ball((.017, .385, .04), (.007, .014, .006), .007, mirror=True); m.ball((0, .36, .054), (.006, .022, .01), .01)
    def coat(s):
        p = s.p; dark = mix(flat(p, '#11141b'), hexc('#1e2733'), fbm(p * [1, .5, 1], 24, 2)); dark = over(dark, '#3a5470', .4 * sstep(.28, .03, s.e) * s.own * s.top); pale = mix(flat(p, '#f6f4ef'), hexc('#e2e0d9'), fbm(p * [1, .4, 1], 24, 5)); edge = np.interp(s.y, [-.3, -.2, .05, .16, .28, .34, .37, .39], [-.1, .1, .2, .3, .15, -.1, -.35, -.5]); c = put(pale, dark, sstep(-.1, .1, s.up - edge + .2 * (fbm(p, 30, 4) - .5)))
        bill = sstep(0, .004, s.y - (.412 + .15 * np.abs(s.z - .022))); c = put(c, mix(flat(p, '#5b4d42'), hexc('#8d7c68'), sstep(.43, .49, s.y)), bill); wart = sstep(1.25, 1., np.linalg.norm((s.sym - [.008, .415, .0345]) / [.0095, .0135, .0085], axis=1)); c = put(c, mix(flat(p, '#e8962a'), hexc('#f4bb45'), sstep(.3, .1, cells(p, 190, 4))), wart); ring = np.linalg.norm(s.sym[:, 1:] - [.3835, .029], axis=1); c = over(c, '#2f6fd0', .95 * sstep(.0118, .0098, ring) * (s.sym[:, 0] > .012)); s.bare = np.maximum(bill, wart) * s.skin; s.tail = mix(flat(p, '#14161a'), hexc('#262b33'), fbm(p, 40, 5)); return c
    def wing(s, t, c, below): w = mix(flat(s.p, '#12161d'), hexc('#202a36'), fbm(s.p * [1, .5, 1], 34, 5)); w = over(w, '#3a5470', .4 * sstep(.28, .03, s.e) * s.own * (1 - below)); bar = (1 - below) * s.k.of(1) * sstep(.62, .68, c + .1 * (fbm(s.p, 30, 7) - .5)) * sstep(.95, .88, c) * sstep(.12, .16, t) * sstep(.42, .36, t); return over(w, '#eeece6', .9 * bar)
    return seabird(name, (W, U, D, C), (.412, -.33), .8, .9, head, (.3835, .029), .0062, '#4a2f1d', coat, wing, (-.25, -.5, -.455, .07, .016), ('#d99a90', (.032, -.325, -.048), .1), [(.395, .0205), (.43, .02), (.485, .0185), (.499, .0115)], ruff=.5)

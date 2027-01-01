"""Animals sculpted with sculpt.py. Each was shaped beside photographs, and its sources are in docs/research/model-trial.md."""
import math
import bpy
import numpy as np
import lib
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from body import Joints
import sculpt
from sculpt import Clay, V, along, blade, cone, coords, finish, fuse, join, orb, owns, pick, place, push, relax, scales, skin, solid, tag, tube

PI = math.pi
S = {}


def sculpted(name):
    def w(f): S[name] = lambda: f(name); return f
    return w


def over(c, colour, k):
    """Lays a colour over c by k, from 0 to 1."""
    return c + (hexc(colour) - c) * np.clip(np.asarray(k), 0, 1)[:, None]


def near(p, at, r):
    """1 close to a point and 0 further than r from it, the same on both sides of the body."""
    q = p * [1, 1, 1]; q[:, 0] = np.abs(q[:, 0]); return 1 - sstep(r * .75, r, np.linalg.norm((q - np.array(at)) / 1.0, axis=1))


# --- great white shark --------------------------------------------------------------------------------
@sculpted('great-white-shark')
def _(name):
    # Carcharodon carcharias: stocky, with a short cone of a snout, long gill slits, a tall first dorsal fin, tiny second
    # dorsal and anal fins, one keel on each side of the tail, and tail lobes that are nearly the same size.
    at = lambda s: .5 - s * .89
    W = [(0, .007), (.012, .018), (.03, .031), (.06, .0445), (.1, .059), (.18, .077), (.3, .088), (.42, .09), (.56, .076), (.72, .048), (.86, .026), (.95, .017), (1, .012)]
    U = [(0, .006), (.012, .0145), (.03, .024), (.06, .0365), (.1, .05), (.18, .071), (.3, .09), (.4, .095), (.56, .076), (.72, .046), (.86, .025), (.95, .019), (1, .014)]
    D = [(0, .006), (.012, .015), (.03, .026), (.06, .041), (.1, .058), (.18, .078), (.3, .092), (.42, .094), (.56, .077), (.72, .044), (.86, .022), (.95, .017), (1, .013)]
    C = [(0, .008), (.1, .002), (.3, 0), (.7, .004), (1, .006)]
    m = Clay((-.11, -.42, -.12), (.11, .52, .13), .0017); m.loft((.5, -.39), W, U, D, C, 2.15)
    m.ball((0, .392, -.05), (.05, .056, .022), .014); m.ball((0, -.345, .004), (.037, .085, .0075), .01)
    m.ball((.044, .43, .021), (.011, .02, .008), .012, mirror=True)  # the brow
    lip = lambda y: np.interp(y, [.37, .39, .42, .455], [-.0445, -.0425, -.037, -.0335]); gape = lambda y: np.interp(y, [.374, .388, .425, .446, .47], [0, .004, .011, .0135, .04])
    def slot(X, Y, Z):
        up = lip(Y); g = gape(Y); return np.maximum(np.maximum(Z - up, up - g - Z), .384 - Y)
    m.put(slot, V(-.08, .384, -.08), V(.08, .5, -.02), .002, cut=True)
    m.ball((.027, .470, -.004), (.0035, .006, .0022), .002, ('Z', -25), cut=True, mirror=True)
    body = m.mesh(name)
    pec = blade('pec', 1, [(0, (.045, .252, -.046), (.045, .148, -.043), .0125), (.25, (.1, .236, -.064), (.1, .137, -.062), .0098), (.6, (.168, .186, -.086), (.166, .106, -.085), .006), (.88, (.218, .119, -.103), (.214, .077, -.102), .003), (1, (.234, .078, -.109), (.229, .066, -.108), .0012)], mirror=True)
    dor = blade('dor', 2, [(0, (0, .168, .066), (0, .04, .07), .012), (.3, (0, .139, .112), (0, .05, .105), .0088), (.7, (0, .096, .163), (0, .036, .157), .005), (.93, (0, .058, .194), (0, .024, .191), .0024), (1, (0, .04, .201), (0, .02, .199), .001)])
    d2 = blade('d2', 2, [(0, (0, -.212, .028), (0, -.245, .025), .003), (.6, (0, -.226, .05), (0, -.248, .046), .0024), (1, (0, -.24, .057), (0, -.258, .052), .0016)], nu=24, nv=20)
    ana = blade('ana', 3, [(0, (0, -.228, -.008), (0, -.262, -.006), .003), (.6, (0, -.246, -.043), (0, -.266, -.04), .0024), (1, (0, -.26, -.05), (0, -.277, -.045), .0016)], nu=24, nv=20)
    pel = blade('pel', 3, [(0, (.016, -.068, -.036), (.012, -.13, -.028), .0065), (.6, (.056, -.103, -.088), (.044, -.137, -.082), .004), (1, (.066, -.128, -.098), (.054, -.147, -.092), .0022)], nu=28, nv=26, mirror=True)
    up = blade('up', 4, [(0, (0, -.335, -.004), (0, -.427, -.004), .0125), (.25, (0, -.372, .042), (0, -.432, .036), .0075), (.6, (0, -.428, .098), (0, -.462, .092), .0042), (.9, (0, -.478, .142), (0, -.494, .139), .002), (1, (0, -.497, .157), (0, -.502, .155), .001)])
    lo = blade('lo', 4, [(0, (0, -.335, .014), (0, -.427, .012), .0125), (.25, (0, -.369, -.032), (0, -.43, -.026), .0075), (.6, (0, -.416, -.082), (0, -.447, -.076), .0042), (.9, (0, -.456, -.119), (0, -.47, -.116), .002), (1, (0, -.47, -.131), (0, -.476, -.129), .001)])
    fuse(body, pec + dor + d2 + ana + pel + up + lo, .016, 16)
    EYE = (.4315, .0125)
    slits = [.292 - .0125 * i for i in range(5)]
    def gill(p):
        z = (p[:, 2] + .012) / .058; d = np.min([np.abs(p[:, 1] - (y + .012 * (1 - z * z) - .006 - .010 * (z < 0) * z)) for y in slits], 0); return d, sstep(1.0, .86, np.abs(z)) * (np.abs(p[:, 0]) > .03)
    def folds(p, n, o):
        d, k = gill(p); on = (o[:, 0] < .5) * k; return -.0014 * np.exp(-(d / .002)**2) * on
    push(body, folds)
    bits = [body]
    half = lambda y, z: float(curve(W, np.array([(.5 - y) / .89]))[0]) * math.sqrt(max(.02, 1 - min(1, abs(z - .003) / float(curve(D, np.array([(.5 - y) / .89]))[0]))**2))
    g = np.random.default_rng(3)
    for sg in (1, -1):
        for i, y in enumerate(np.concatenate([[.4505, .4475], np.linspace(.443, .394, 11)])):
            z = float(lip(y)); x = half(y, z) * .8 if i > 1 else (.006, .0165)[i]; h = np.interp(i, [0, 3, 12], [.0105, .0115, .004]) * g.uniform(.9, 1.08); out = V(sg * .8, .55 if i < 4 else .15, 0)
            bits.append(cone(6, (sg * x, y - .002, z + .003), (sg * x * .97, y - .003, z - h), h * .42, .34, nu=8, nv=6, side=out))
        for i, y in enumerate(np.linspace(.4365, .397, 10)):
            z = float(lip(y) - gape(y)); x = min(half(y, z) * .72, .006 + .0055 * i + .002); h = np.interp(i, [0, 9], [.0082, .003])
            bits.append(cone(6, (sg * x, y - .004, z - .003), (sg * x, y - .003, z + h), h * .32, .5, nu=8, nv=6, side=V(sg * .8, .4, 0)))
        bits.append(orb(5, (sg * (half(*EYE) - .0037), *EYE), (.0052, .0072, .0074)))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; y, z = p[:, 1], p[:, 2]; ax = np.abs(p[:, 0]); long = p * [1, .3, 1]
        rag = (fbm(p, 16, 3, 4) - .5) * .042 + (fbm(p, 70, 8, 3) - .5) * .014
        # A sharp, ragged line parts the dark back from the white belly.
        line = np.interp(y, [-.4, -.3, -.2, -.1, 0, .1, .2, .26, .33, .39, .43, .47, .5], [-.001, -.002, -.009, -.02, -.033, -.04, -.03, -.01, -.011, -.008, -.002, 0, 0]) + rag * np.interp(y, [.3, .45], [1, .45])
        up = sstep(-.0022, .0022, z - line)
        back = mix(np.broadcast_to(hexc('#6a6f70'), p.shape), hexc('#535a5d'), sstep(.35, .7, fbm(long, 9, 2))); back = back * (.86 + .28 * fbm(long, 38, 5))[:, None]
        back = over(back, '#767a78', .55 * sstep(.045, -.01, z - line)); back = over(back, '#3b4145', .5 * sstep(.05, .1, z))
        belly = mix(np.broadcast_to(hexc('#e9e8e3'), p.shape), hexc('#cfcec8'), sstep(.45, .8, fbm(p, 14, 6))); belly = over(belly, '#d8b9b0', .22 * sstep(.5, .75, fbm(p, 24, 9)))
        c = belly + (back - belly) * up[:, None]
        spot = sstep(.17, .1, cells(p, 46, 4)) * sstep(.02, -.004, np.abs(z - line) - .012); c = over(c, '#4a5053', spot * .8)
        # Fins
        fin = back * .93; pec, back_fin, low, tail = (k.of(i) for i in (1, 2, 3, 4)); under = sstep(.08, -.12, n[:, 2]); ragged = (fbm(p, 60, 12) - .5) * .16
        pc = fin + (belly - fin) * (under * sstep(.03, .09, k.v + ragged * .2))[:, None]; pc = over(pc, '#17191b', under * sstep(.8, .86, k.v + ragged)); pc = over(pc, '#3a3f42', under * sstep(.86, .95, k.u + ragged * .5) * .7); on = pec * sstep(.12, .2, k.v + ragged * .3); c = c + (pc - c) * on[:, None]
        c = c + (fin * (.95 - .12 * sstep(.6, 1, k.u))[:, None] - c) * (back_fin * sstep(.02, .1, k.v))[:, None]; tc = fin + (belly - fin) * (sstep(-.001, -.006, z - line * .3) * sstep(-.43, -.4, y))[:, None]; c = c + (tc * .95 - c) * (tail * sstep(.02, .2, k.v))[:, None]
        lc = fin + (belly - fin) * under[:, None]; c = c + (lc - c) * (low * sstep(.1, .2, k.v))[:, None]
        body = (k.part < .5).astype(float); d, g = gill(p); c = over(c, '#202527', np.exp(-(d / .0011)**4) * g * body * .92); c = over(c, '#24292b', np.exp(-(d / .0032)**2) * g * body * .3)
        # The mouth, with pink gums, and pores on the snout.
        inner = body * (y > .3835) * (z < lip(y) + .0008) * (z > lip(y) - np.minimum(gape(y), .0135) - .0008) * sstep(1.0, .97, ax / np.maximum(1e-4, curve(W, np.clip((.5 - y) / .89, 0, 1)))); deep = inner * sstep(.96, .75, ax / np.maximum(1e-4, curve(W, np.clip((.5 - y) / .89, 0, 1)))); c = over(c, '#c98f88', inner); c = over(c, '#5a2322', deep)
        pores = sstep(.2, .1, cells(p, 260, 2)) * sstep(.42, .455, y) * body * (1 - inner) * sstep(.62, .5, fbm(p, 30, 3)); c = over(c, '#24282a', pores * .75)
        c = over(c, '#14171a', near(p, (.0275, .470, -.004), .0055)); socket = near(p, (half(*EYE), *EYE), .0095) * body; c = over(c, '#23282b', socket * .8)
        for a, b, w in (((.07, .12, .05), (.085, .06, .035), .0007), ((-.08, .2, .03), (-.088, .13, .05), .0006), ((-.05, .39, .03), (-.066, .36, .022), .0006)):  # old scratches
            a, b = V(*a), V(*b); t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); dd = np.linalg.norm((p - a - t[:, None] * (b - a)) * [0.2, 1, 1], axis=1); c = over(c, '#a9adaa', .55 * np.exp(-(dd / w)**2) * (np.sign(p[:, 0]) == np.sign(a[0])))
        teeth, eye = k.of(6), k.of(5); c = over(c, '#f1efe6', teeth); c = over(c, '#cda79c', teeth * sstep(.25, .02, k.u))
        iris = mix(np.broadcast_to(hexc('#0b0e12'), p.shape), hexc('#26313b'), sstep(.24, .3, k.u) * sstep(.44, .38, k.u)); iris = iris + (hexc('#0a0b0d') - iris) * sstep(.4, .46, k.u)[:, None]; c = c + (iris - c) * eye[:, None]
        h = (fbm(p, 420, 3, 2) * .00022 + fbm(long, 60, 4, 3) * .0006) * (1 - eye) * (1 - teeth) - pores * .0005 - .0016 * np.exp(-(d / .0014)**2) * g * body; r = .5 + .08 * fbm(p, 20, 7); r = r * (1 - eye) + .16 * eye; r = r * (1 - teeth) + .25 * teeth
        return c, h, r
    return finish(name, high, paint)


# --- polar bear ---------------------------------------------------------------------------------------
@sculpted('polar-bear')
def _(name):
    # Ursus maritimus: a long neck, a narrow flat head with a Roman nose, small round ears, a low shoulder, high hips,
    # front paws broader than the back ones, hairy feet with short hooked claws, and a tail that hardly shows.
    # It stands with its nose at y = .5 and its feet at z = -.27.
    m = Clay((-.16, -.47, -.32), (.16, .52, .2), .0022); G = -.292
    m.limb([(0, -.355, .025), (0, -.26, .04), (0, -.10, .034), (0, .06, .036), (0, .16, .044)], [.075, .112, .118, .112, .094], .04, flat=(.86, 1, 1))  # hips, belly and chest
    m.ball((0, -.09, -.016), (.1, .18, .088), .05); m.ball((0, -.285, .05), (.092, .1, .1), .05); m.ball((0, .1, .05), (.084, .1, .096), .05)
    m.limb([(0, .12, .055), (0, .22, .068), (0, .31, .074), (0, .365, .076)], [.097, .077, .062, .05], .04, flat=(.86, 1, 1))  # the long neck
    m.limb([(0, .13, -.02), (0, .23, .012), (0, .32, .042)], [.06, .046, .032], .04)  # throat
    # Head
    m.ball((0, .382, .084), (.042, .052, .038), .02); m.ball((0, .345, .078), (.05, .045, .045), .03)
    m.limb([(0, .40, .076), (0, .432, .067), (0, .464, .0595), (0, .477, .0565)], [.031, .0262, .0232, .0205], .012, flat=(.95, 1, .95))  # the muzzle
    m.limb([(0, .40, .096), (0, .432, .0875), (0, .466, .0755)], [.0165, .0145, .0125], .012)  # the Roman nose
    m.limb([(0, .385, .049), (0, .425, .041), (0, .458, .0375), (0, .472, .0375)], [.023, .0175, .0145, .0118], .008, flat=(1.12, 1, 1))  # the lower jaw
    m.ball((.027, .386, .066), (.018, .03, .024), .016, mirror=True); m.ball((.0175, .409, .0985), (.0095, .013, .007), .009, mirror=True)  # cheeks and brows
    m.ball((0, .489, .0655), (.0168, .0108, .0125), .003); m.ball((.0074, .4985, .0645), (.0036, .006, .0045), .002, ('Z', -25), cut=True, mirror=True)
    m.ball((.0455, .3515, .1175), (.0188, .0082, .0202), .006, [('X', 12), ('Y', 28), ('Z', -28)], mirror=True); m.ball((.049, .3612, .1195), (.0128, .0074, .0142), .004, [('X', 12), ('Y', 28), ('Z', -28)], cut=True, mirror=True)
    # Legs, in the middle of a step: (shoulder or hip, elbow or knee, wrist or heel, paw)
    for sg, fy, by in ((1, .035, -.05), (-1, -.05, .04)):
        m.ball((sg * .064, .118, .01), (.046, .072, .095), .035, ('X', -8))
        m.limb([(sg * .06, .12, -.01), (sg * .066, .095 + fy * .25, -.11), (sg * .066, .112 + fy * .7, -.2), (sg * .066, .118 + fy, -.258)], [.064, .054, .046, .041], .03)
        y = .134 + fy; m.ball((sg * .066, y, G + .021), (.0425, .051, .0225), .016); m.ball((sg * .066, y - .012, G + .03), (.036, .036, .026), .016)
        for i in range(5): a = (i - 2) * .36; m.ball((sg * .066 + math.sin(a) * .0365, y + .01 + math.cos(a) * .037, G + .0145), (.0108, .0155, .0125), .006, ('Z', -math.degrees(a)))
        m.ball((sg * .058, -.285, .0), (.054, .086, .105), .04, ('X', 12))
        m.limb([(sg * .06, -.285, -.01), (sg * .067, -.25 + by * .2, -.115), (sg * .066, -.306 + by * .75, -.2), (sg * .066, -.312 + by, -.254)], [.076, .061, .047, .041], .03)
        y = -.281 + by; m.ball((sg * .066, y, G + .019), (.0355, .055, .0205), .016)
        for i in range(5): a = (i - 2) * .33; m.ball((sg * .066 + math.sin(a) * .031, y + .017 + math.cos(a) * .037, G + .0132), (.0092, .0142, .0115), .006, ('Z', -math.degrees(a)))
    m.limb([(0, -.36, .06), (0, -.398, .035), (0, -.41, .01)], [.02, .0165, .009], .012)
    body = m.mesh(name, 3)
    ls = lambda p: np.stack([p[:, 0], p[:, 1] * .45, p[:, 2] * .8], 1)
    head = lambda p: sstep(.33, .39, p[:, 1]); foot = lambda p: sstep(-.24, -.27, p[:, 2])
    # Muscle and loose skin under the coat, and locks of fur that hang down and back.
    def fur(p, n, o):
        k = (1 - head(p)) * (1 - .75 * foot(p)); lock = (fbm(ls(p) + (fbm(p, 9, 3) - .5)[:, None] * .05, 42, 7, 3) - .5); return k * (.011 * lock + .012 * (fbm(p, 9, 2, 2) - .5)) - .0025 * k * sstep(.62, .72, fbm(p * [1, 1, .4], 13, 11))
    push(body, fur); bits = [body]; claws = []
    eye = V(0, .4155, .0885); eye[0] = skin(body, eye[1], eye[2], .004)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (eye[0] - .0033), eye[1], eye[2]), (.0044, .005, .005), turn=sg * 30))
        fy, by = (.035, -.05) if sg > 0 else (-.05, .04)
        for i in range(5):
            for y, w, r, a0, L in ((.134 + fy + .01, .0365, .037, .36, .012), (-.281 + by + .017, .031, .037, .33, .0095)):
                a = (i - 2) * a0; d = V(math.sin(a), math.cos(a), 0); q = V(sg * .066 + d[0] * (w + .009), y + d[1] * (r + .0105), G + .0168); bits.append(cone(6, q, q + d * L + V(0, 0, -.006), .0046, .6, bend=(0, 0, -.0035), nu=8, nv=5)); claws.append(q + d * L * .5)
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; ax = np.abs(p[:, 0]); y, z = p[:, 1], p[:, 2]; hd = head(p); q = ls(p) + (fbm(p, 9, 3) - .5)[:, None] * .05
        c = mix(np.broadcast_to(hexc('#e3d7bb'), p.shape), hexc('#efe8d6'), sstep(.38, .66, fbm(q, 42, 7, 3)))
        c = over(c, '#d9c8a0', .55 * sstep(.48, .76, fbm(p, 6.5, 4)) * (1 - hd * .5)); c = over(c, '#cbb686', .34 * sstep(-.12, -.28, z) * fbm(p, 12, 6)); c = over(c, '#c9b58b', .4 * sstep(0, -.9, n[:, 2]) * (1 - hd))
        c = over(c, '#a99674', .3 * sstep(-.262, -.288, z)); hair = fbm(p * [1, .3, .55], 330, 5, 3); c = c * (.86 + .28 * hair)[:, None]
        # The dark skin shows round the eyes, on the lips and inside the ears.
        c = over(c, '#b7afa4', .5 * hd * sstep(.442, .474, y)); q1 = p.copy(); q1[:, 0] = ax; de = np.linalg.norm(q1 - eye, axis=1); c = over(c, '#2b2623', sstep(.0088, .0062, de)); c = over(c, '#8f8373', .5 * sstep(.017, .009, de))
        dy = lambda a, b: (lambda t: np.hypot(y - a[0] - (b[0] - a[0]) * t, z - a[1] - (b[1] - a[1]) * t))(np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0])**2 + (b[1] - a[1])**2), 0, 1))
        lip = [(.424, .0418), (.429, .0442), (.437, .046), (.447, .0466), (.46, .0459), (.474, .0452), (.5, .0452)]; mouth = np.min([dy(a, b) for a, b in zip(lip, lip[1:])] + [np.where(ax < .0012, dy((.488, .0452), (.4975, .056)), 1)], 0); c = over(c, '#1f1b1a', sstep(.0024, .0012, mouth)); c = over(c, '#6f655c', .5 * sstep(.007, .002, mouth))
        nose = sstep(1.16, 1.04, np.sqrt((ax / .0168)**2 + ((y - .489) / .0108)**2 + ((z - .0655) / .0125)**2)); c = over(c, '#17151a', nose)
        ear = np.linalg.norm((q1 - [.049, .3612, .1195]) / [.0128, .0074, .0142], axis=1); c = over(c, '#6f6257', .85 * sstep(1.12, .7, ear))
        sole = sstep(-.2885, -.2905, z) * sstep(-.6, -.9, n[:, 2]); c = over(c, '#3a332e', sole * sstep(.25, .45, fbm(p, 60, 3)) * .85)
        e, claw = k.of(5), k.of(6); iris = mix(np.broadcast_to(hexc('#0a0808'), p.shape), hexc('#3b2415'), sstep(.12, .16, k.u) * sstep(.33, .27, k.u)); c = c + (iris - c) * e[:, None]; cc = mix(np.broadcast_to(hexc('#2a2421'), p.shape), hexc('#5a4c40'), k.u); c = c + (cc - c) * claw[:, None]
        soft = (1 - nose) * (1 - e) * (1 - claw); h = soft * (hair * .0011 + .0016 * fbm(q, 90, 2, 3) * (1 - hd * .6)) + nose * fbm(p, 420, 3) * .0004 - soft * .0012 * np.exp(-(mouth / .0012)**2)
        r = .82 * soft + .32 * nose + .1 * e + .38 * claw; return c, h, r

    def fine(p):
        q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1); out = np.maximum(sstep(.4, .43, p[:, 1]), .9 * sstep(.04, .027, np.linalg.norm(q - [.047, .355, .119], axis=1)))
        for c in claws: out = np.maximum(out, sstep(.016, .011, np.linalg.norm(p - c, axis=1)))
        return out

    # It paddles with its front paws only, and its back legs trail behind. At rest it stands on the ice.
    J = Joints(); legs = []
    for sg, side in ((1, 'r'), (-1, 'l')):
        fy, by = (.035, -.05) if sg > 0 else (-.05, .04); f = 0 if sg > 0 else PI
        J.add('shoulder' + side, (sg * .06, .12, .0), (1, 0, 0), amp=.5, phase=f, bias=.25); J.add('elbow' + side, (sg * .066, .095 + fy * .25, -.11), (1, 0, 0), 'shoulder' + side, amp=.42, phase=f + 1.3, bias=.35); J.add('wrist' + side, (sg * .066, .116 + fy * .9, -.24), (1, 0, 0), 'elbow' + side, amp=.4, phase=f + 2.2, bias=-.25)
        J.add('hip' + side, (sg * .06, -.285, -.005), (1, 0, 0), amp=.07, phase=f + .8, bias=-1.0); J.add('knee' + side, (sg * .067, -.25 + by * .2, -.115), (1, 0, 0), 'hip' + side, amp=.08, phase=f + 1.6, bias=.35); J.add('heel' + side, (sg * .066, -.31 + by * .9, -.235), (1, 0, 0), 'knee' + side, amp=.05, phase=f + 2.2, bias=-1.0)
        legs.append((sg, 'shoulder' + side, 'elbow' + side, 'wrist' + side, ((.12, -.01), (.095 + fy * .25, -.11), (.112 + fy * .7, -.2), (.13 + fy, -.29)))); legs.append((sg, 'hip' + side, 'knee' + side, 'heel' + side, ((-.285, -.01), (-.25 + by * .2, -.115), (-.306 + by * .75, -.2), (-.29 + by, -.29))))
    def moves(p):
        out = np.zeros((len(p), 3)); low = -p[:, 2]
        for sg, a, b, c, path in legs:
            mid = np.interp(low, [-q[1] for q in path], [q[0] for q in path]); on = (p[:, 0] * sg > 0) & (np.abs(p[:, 1] - mid) < .125) & (low > .0) & ((p[:, 1] > -.09) == (path[0][0] > 0)); away = np.hypot(np.abs(p[:, 0]) - .064, (p[:, 1] - mid) * .85); near = sstep(.088, .056, away) * sstep(.008, .03, np.abs(p[:, 0]))
            w = J.weigh(low, [(.02, .1, a), (.095, .135, b), (.215, .25, c)]); loose = (near < .97) & (low < .15); w[loose, 0] = 0; w[loose, 1] = J.at(a); w[loose, 2] = (near * sstep(.02, .1, low))[loose]; out[on] = w[on]  # the belly beside a leg stays with the body
        return out
    return finish(name, high, paint, .8, .42, rig=(J, moves), detail=fine)


# --- harbour seal -------------------------------------------------------------------------------------
def true_seal(name, W, U, D, C, coat, eye=(.4475, .0345), face_='#77726a', dark='#4a4740', pale='#bdb6a6', claw_='#26221f', neck_=.0009, shape=None, folds_=None):
    """A true seal: no ear flaps, short front flippers with five claws, and back flippers that only point backwards. coat(k, c, up, warp)
    paints everything behind the face. shape(clay) adds to the head, and folds_(places) to the skin. eye: along the head and up. face: the colour over the head."""
    y0, L = .492, .862; rad = lambda y: curve(W, np.clip((y0 - y) / L, 0, 1))
    m = Clay((-.155, -.54, -.15), (.155, .53, .15), .0019); m.loft((y0, y0 - L), W, U, D, C, 2.05)
    m.ball((0, .472, .0135), (.021, .03, .0175), .014); m.ball((.0155, .474, .0005), (.018, .0225, .0158), .009, mirror=True)  # the nose and the two whisker pads
    m.ball((0, .462, -.0135), (.0185, .024, .0115), .01)  # the chin
    m.ball((.042, eye[0] - .0205, .006), (.02, .026, .02), .02, mirror=True)  # brows and cheeks
    m.ball((0, .4965, .0165), (.0105, .006, .0075), .004)
    m.ball((.0052, .5015, .0175), (.0014, .006, .0056), .0015, ('Y', 33), cut=True, mirror=True)  # the V of the nostrils
    m.ball((.0555, .398, .027), (.0035, .003, .0026), .003, cut=True, mirror=True)  # an ear is only a small hole
    m.sheet(1, [(0, (.06, .212, -.05), (.066, .122, -.05), .02), (.25, (.092, .186, -.08), (.09, .112, -.077), .014), (.65, (.121, .138, -.112), (.109, .075, -.105), .0085), (.9, (.131, .1, -.1235), (.118, .057, -.1165), .0056), (1, (.133, .086, -.126), (.122, .05, -.12), .0042)], .022, 5, .3, .06, .12, mirror=True)
    m.sheet(2, [(0, (.012, -.29, .016), (.012, -.29, -.016), .013), (.35, (.02, -.375, .023), (.02, -.373, -.022), .0115), (.7, (.032, -.45, .047), (.032, -.445, -.044), .0078), (.92, (.04, -.5, .068), (.04, -.494, -.063), .0054), (1, (.042, -.518, .074), (.042, -.511, -.069), .0042)], .012, 5, .3, .1, .08, mirror=True, bend=lambda c, v: -.016 * (1 - (2 * c - 1)**2) * sstep(.3, 1, v))
    if shape: shape(m)
    body = m.mesh(name)
    lip = [(.438, .001), (.446, -.0045), (.456, -.008), (.468, -.0088), (.48, -.0072), (.49, -.005), (.505, -.0035)]
    seg = lambda y, z, a, b: (lambda t: np.hypot(y - a[0] - (b[0] - a[0]) * t, z - a[1] - (b[1] - a[1]) * t))(np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0])**2 + (b[1] - a[1])**2), 0, 1))
    low = lambda p: p[:, 2] + .0042 * sstep(0, .011, np.abs(p[:, 0])) * sstep(.462, .485, p[:, 1])  # the lip hangs lower under each pad
    mouth = lambda p: np.minimum(np.min([seg(p[:, 1], low(p), a, b) for a, b in zip(lip, lip[1:])], 0), np.where(np.abs(p[:, 0]) < .003, .0009 + np.hypot(p[:, 0], np.maximum(0, np.maximum(p[:, 2] - .011, -.0035 - p[:, 2]))), 1)) + .1 * (p[:, 1] < .44) * 1.
    def folds(p, n, o):
        skinny = (o[:, 0] < .5); neck = np.exp(-((p[:, 1] - .3) / .05)**2); return skinny * (-.0017 * np.exp(-(mouth(p) / .0016)**2) + neck_ * neck * np.sin(p[:, 1] * 420 + 3 * fbm(p, 14, 2)) * (.3 + .7 * sstep(.3, .7, fbm(p, 12, 4))))
    push(body, folds)
    if folds_: push(body, lambda p, n, o: (o[:, 0] < .5) * folds_(p))
    bits = [body]; EYE = eye; ex = skin(body, *EYE, .003)
    g = np.random.default_rng(8); claws = []
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0062), EYE[0] - .001, EYE[1]), (.0118, .0118, .0118), turn=sg * 48))
        for i in range(5):  # claws along the front of each fore flipper
            a = V(.1325, .086, -.1255) + (V(.1225, .056, -.1195) - V(.1325, .086, -.1255)) * (i / 4); q = a * [sg, 1, 1]; bits.append(cone(6, q + V(-sg * .003, .006, .003), q + V(sg * .003, -.0135, -.0045), .0021, .7, bend=(0, 0, -.002), nu=6, nv=4)); claws.append(q)
        for i in range(22):  # whiskers, in rows on the pads and a few over the eyes
            r, c = divmod(i, 6); y = .487 - c * .0052; z = .0075 - r * .0044
            if i >= 20: a, b = V(sg * .027, .44, .053), V(sg * (.045 + .008 * (i - 20)), .436, .077)
            else: a = V(sg * (skin(body, y, z, .004) - .001), y, z); l = (.03 + .011 * c) * g.uniform(.85, 1.1); b = a + V(sg * .82, -.34 - .05 * c, -.24 + g.uniform(-.1, .12)) * l
            bits.append(cone(7, a, b, .00042, bend=V(0, -.006, -.007), nu=3, nv=5))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); part = k.part; warp = p + (np.stack([fbm(p, 24, s, 3) for s in (1, 2, 3)], 1) - .5) * .045
        up = sstep(-.55, .75, n[:, 2] * .55 + z / .16 + (fbm(p, 7, 5) - .5) * .5)
        c = mix(np.broadcast_to(hexc(pale), p.shape), hexc(dark), up); c = over(c, '#2c2a27', .65 * sstep(.5, 1, up) * sstep(.35, .65, fbm(p, 9, 8)))
        c = coat(k, c, up, warp)
        face = sstep(.37, .44, y); c = over(c, face_, .35 * face); pad = sstep(.035, .02, np.linalg.norm(np.stack([ax - .014, y - .48, z - .001], 1), axis=1)); c = over(c, '#b9b1a0', .6 * pad); dots = sstep(.3, .18, np.hypot(((.487 - y) / .0052 + .5) % 1 - .5, ((.0075 - z) / .0044 + .5) % 1 - .5)) * pad * (ax > .009) * (y < .487) * (z > -.0035); c = over(c, '#3a3631', .75 * dots)
        q = np.stack([ax, y, z], 1); eye = np.linalg.norm(q - [ex, *EYE], axis=1); c = over(c, '#24211e', sstep(.0155, .012, eye)); c = over(c, '#cfc7b5', .45 * sstep(.023, .018, eye) * sstep(.015, .018, eye)); brow = np.linalg.norm((q - [.026, EYE[0] - .0115, EYE[1] + .0235]) / [1, 1, .8], axis=1); c = over(c, '#d8d1c0', .55 * sstep(.011, .005, brow))
        tears = np.linalg.norm((q - [ex - .008, EYE[0] + .004, EYE[1] - .0125]) / [1, .7, 1.7], axis=1); c = over(c, '#3b3732', .4 * sstep(.011, .004, tears))
        nose = sstep(1.25, 1.02, np.linalg.norm((q - [0, .4975, .0165]) / [.0112, .0075, .0082], axis=1)); c = over(c, '#1d1b1b', nose); lips = mouth(p) * 1; c = over(c, '#211d1c', sstep(.0023, .0009, lips) * (part < .5)); c = over(c, '#1b1918', sstep(.0062, .003, np.linalg.norm(q - [.0555, .398, .027], axis=1)))
        flip = k.of(1) + k.of(2); c = over(c, '#7d786d', .5 * flip * sstep(.1, .5, k.v)); c = over(c, '#4a4741', .4 * flip * sstep(.3, .9, k.v) * sstep(.4, .9, -np.cos((k.u * 5 - .5) * 2 * PI)))
        hair = fbm(p * [1, .22, 1], 430, 5, 3); c = c * (.88 + .24 * hair)[:, None]
        eyes, claw, hairs = k.of(5), k.of(6), k.of(7); ec = mix(np.broadcast_to(hexc('#050505'), p.shape), hexc('#2b1c12'), sstep(.19, .25, k.u) * sstep(.42, .33, k.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, claw_, claw); c = over(c, '#e6dfcf', hairs)
        soft = (1 - eyes) * (1 - claw) * (1 - hairs); h = soft * (hair * .0005 * (1 - nose) + fbm(p, 60, 2, 3) * .0006 + nose * fbm(p, 500, 3) * .0002); r = (.47 + .1 * hair) * soft + .09 * eyes + .35 * claw + .5 * hairs; r = r - .2 * nose
        return c, h, r

    # The back flippers sweep from side to side, one after the other, and push it along. The front ones lie along the body and steer.
    J = Joints(); J.add('ankle', (0, -.3, 0), (0, 0, 1), amp=.3, phase=.9)
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('fan' + s, (sg * .016, -.36, 0), (0, 0, 1), 'ankle', amp=.3, phase=1.7, bias=-sg * .1); J.add('fore' + s, (sg * .075, .165, -.06), (0, 1, 0), amp=.13, phase=0 if sg > 0 else 2.6, bias=sg * .12, freq=.5)
    def moves(p):
        out = J.weigh(-p[:, 1], [(.25, .36, 'ankle')])
        for sg, s in ((1, 'r'), (-1, 'l')):
            on = (p[:, 1] < -.37) & (p[:, 0] * sg > 0); w = J.weigh(-p[:, 1], [(.25, .36, 'ankle'), (.37, .46, 'fan' + s)]); out[on] = w[on]
            far = np.hypot(p[:, 0], p[:, 2]) - rad(p[:, 1]) * .97; on = (p[:, 0] * sg > .05) & (p[:, 2] < -.03) & (p[:, 1] > .03) & (p[:, 1] < .23); out[on] = np.stack([np.zeros(on.sum()), np.full(on.sum(), J.at('fore' + s)), sstep(-.004, .03, far[on])], 1)
        return out
    fine = lambda p: np.maximum(np.maximum(sstep(.4, .43, p[:, 1]), .6 * sstep(-.33, -.36, p[:, 1])), .8 * np.max([sstep(.014, .009, np.linalg.norm(p - q, axis=1)) for q in claws], 0))
    return finish(name, high, paint, .5, .5, rig=(J, moves), detail=fine, thin=(7,))


@sculpted('harbour-seal')
def _(name):
    # Phoca vitulina: short and round, with a big round head like a dog's, a short nose, nostrils that make a V, no ear
    # flaps, short front flippers with five claws, back flippers that only point backwards, and spots of its own.
    W = [(0, .02), (.03, .031), (.07, .05), (.12, .063), (.17, .066), (.23, .07), (.3, .09), (.4, .115), (.52, .126), (.64, .115), (.76, .086), (.88, .051), (.96, .033), (1, .024)]
    U = [(0, .016), (.03, .026), (.07, .05), (.12, .066), (.17, .066), (.23, .068), (.3, .085), (.4, .104), (.52, .112), (.64, .1), (.76, .073), (.88, .042), (.96, .026), (1, .018)]
    D = [(0, .018), (.03, .028), (.07, .043), (.12, .056), (.17, .061), (.23, .07), (.3, .092), (.4, .115), (.52, .122), (.64, .107), (.76, .076), (.88, .042), (.96, .026), (1, .018)]
    C = [(0, .012), (.07, .016), (.15, .022), (.25, .012), (.4, 0), (1, 0)]
    def coat(k, c, up, warp):
        p = k.p; y = p[:, 1]
        # Pale rings and specks on the back, dark spots everywhere, and fewer of them below.
        d = cells(warp, 25, 3); ring = sstep(.17, .28, d) * sstep(.47, .38, d) * sstep(.42, .55, fbm(p, 11, 21)); c = over(c, '#b3ada0', ring * (.25 + .6 * up) * (1 - .45 * sstep(.36, .42, y))); e = cells(warp, 58, 6); c = over(c, '#b0aa9c', .5 * up * sstep(.3, .2, e))
        s1 = sstep(.27, .2, d) * sstep(.34, .5, fbm(p, 13, 4)); s2 = sstep(.3, .22, cells(warp + 3, 46, 11)) * sstep(.45, .56, fbm(p, 15, 14)); dark = np.maximum(s1, s2) * (.45 + .45 * up); c = over(c, '#2e2d2b', dark * sstep(.47, .44, y))
        return c
    return true_seal(name, W, U, D, C, coat)


@sculpted('ringed-seal')
def _(name):
    # Pusa hispida: the smallest and roundest, with a short face like a cat's, a dark coat with pale rings of its own, and a silver belly.
    W = [(0, .02), (.03, .032), (.07, .052), (.12, .063), (.17, .066), (.23, .078), (.3, .108), (.4, .14), (.52, .152), (.64, .138), (.76, .1), (.88, .055), (.96, .034), (1, .024)]; U = [(0, .016), (.03, .028), (.07, .053), (.12, .066), (.17, .066), (.23, .075), (.3, .1), (.4, .126), (.52, .134), (.64, .118), (.76, .083), (.88, .045), (.96, .027), (1, .018)]; D = [(0, .018), (.03, .028), (.07, .043), (.12, .056), (.17, .064), (.23, .082), (.3, .11), (.4, .134), (.52, .14), (.64, .124), (.76, .086), (.88, .045), (.96, .026), (1, .018)]
    def coat(k, c, up, warp):
        p = k.p; y = p[:, 1]; side = sstep(.03, .3, up); c = over(c, '#c9c6bd', .8 * (1 - side)); d = cells(warp, 20, 3); e = cells(warp + 5, 27, 9); thin = lambda q, a: sstep(a - .07, a, q) * sstep(a + .13, a + .06, q)
        ring = np.maximum(thin(d, .25) * sstep(.3, .36, fbm(p, 8, 21)), .8 * thin(e, .25) * sstep(.55, .61, fbm(p, 9, 22))); ring = ring * sstep(.44, .36, y) * sstep(.25, .45, fbm(p, 60, 5)); c = over(c, '#cfcabc', .9 * ring * side); return over(c, '#2e2b28', .8 * (k.of(1) + k.of(2)) * sstep(.05, .35, k.v))
    return true_seal(name, W, U, D, [(0, .012), (.07, .016), (.15, .02), (.25, .012), (.4, 0), (1, 0)], coat, (.4505, .034), '#5a554e', '#33302c', '#b5b1a7')


@sculpted('grey-seal')
def _(name):
    # Halichoerus grypus: long, with a straight nose like a horse's, eyes halfway between its nose and the back of its head, and large dark blotches.
    W = [(0, .021), (.03, .031), (.07, .041), (.11, .051), (.15, .058), (.2, .061), (.26, .07), (.33, .092), (.43, .113), (.54, .12), (.66, .108), (.77, .08), (.88, .048), (.96, .032), (1, .023)]; U = [(0, .017), (.03, .0245), (.07, .0345), (.11, .047), (.15, .057), (.2, .06), (.26, .067), (.33, .084), (.43, .1), (.54, .106), (.66, .094), (.77, .068), (.88, .04), (.96, .025), (1, .017)]; D = [(0, .019), (.03, .029), (.07, .039), (.11, .049), (.15, .056), (.2, .062), (.26, .073), (.33, .093), (.43, .111), (.54, .115), (.66, .1), (.77, .071), (.88, .04), (.96, .025), (1, .017)]
    def coat(k, c, up, warp):
        p = k.p; y = p[:, 1]; w = warp + (np.stack([fbm(p, 60, s, 3) for s in (4, 5, 6)], 1) - .5) * .022; big = sstep(.52, .58, fbm(w * [1, .75, 1], 30, 31, 3) + .07 * (up - .4)); small = sstep(.3, .22, cells(w, 48, 11)) * sstep(.45, .55, fbm(p, 12, 14)); c = over(c, '#d6d0c0', .5 * (1 - up) * sstep(.3, .6, fbm(p, 10, 8)))
        return over(c, '#2f2f30', np.maximum(big * (.5 + .4 * up), small * .7) * sstep(.45, .39, y))
    return true_seal(name, W, U, D, [(0, .01), (.07, .012), (.15, .02), (.25, .012), (.4, 0), (1, 0)], coat, (.4265, .032), '#605d58', '#6b6964', '#c2bcae', neck_=.0004)


# --- sea lions ----------------------------------------------------------------------------------------
def sea_lion(name, crest, stout, top, belly, face, fur=0.):
    """fur: 1 for a fur seal, which has longer ears and whiskers, a thick neck with a mane, and two coats of hair with pale tips. It rows with its long front flippers. On land it lifts its chest, and turns its back flippers forwards."""
    w = lambda t, k=1.: [(a, v * (1 if a < .2 else k) * (1 + .13 * fur * math.exp(-((a - .25) / .07)**2))) for a, v in t]
    W = w([(0, .013), (.018, .021), (.045, .0275), (.075, .0345), (.11, .041), (.15, .041), (.2, .045), (.27, .06), (.35, .086), (.43, .099), (.53, .094), (.65, .075), (.77, .05), (.87, .031), (.94, .022), (1, .016)], stout); U = w([(0, .012), (.018, .0185), (.045, .0245), (.075, .034 + crest * .3), (.11, .039 + crest), (.15, .0395 + crest * .5), (.2, .045), (.27, .058), (.35, .078), (.43, .088), (.53, .084), (.65, .067), (.77, .044), (.87, .026), (.94, .018), (1, .013)], stout); D = w([(0, .013), (.018, .0195), (.045, .0245), (.075, .029), (.11, .035), (.15, .04), (.2, .048), (.27, .066), (.35, .091), (.43, .101), (.53, .093), (.65, .072), (.77, .045), (.87, .026), (.94, .018), (1, .013)], stout)
    y0, L = .492, .872; m = Clay((-.3, -.535, -.16), (.3, .52, .13), .0021); m.loft((y0, y0 - L), W, U, D, [(0, .01), (.11, .016), (.22, .012), (.4, 0), (1, 0)], 2.05); rad = lambda y: curve(W, np.clip((y0 - y) / L, 0, 1)); EYE = (.4335, .0235)
    m.ball((.0125, .476, .0035), (.0145, .0195, .0125), .007, mirror=True); m.ball((0, .466, -.0095), (.0145, .022, .0085), .007); m.ball((0, .4945, .0155), (.0085, .0055, .0062), .003); m.ball((.0043, .4985, .0158), (.0013, .005, .0042), .0013, ('Y', 28), cut=True, mirror=True); m.ball((.023, EYE[0] - .004, EYE[1] + .0085), (.011, .016, .006), .01, mirror=True)
    m.limb([(.0385, .3965, .0165), (.0455 + .003 * fur, .388 - .003 * fur, .0145), (.0485 + .006 * fur, .375 - .011 * fur, .0105 - .003 * fur)], [.0042, .0044, .0018], .003, (.7, 1, 1), mirror=True)  # a small ear like a rolled leaf
    m.sheet(1, [(0, (.055, .175, -.035), (.055, .065, -.035), .022), (.25, (.105, .152, -.058), (.098, .035, -.056), .0155), (.55, (.17, .105, -.085), (.15, -.005, -.08), .0098), (.82, (.222, .045, -.105), (.195, -.045, -.099), .0062), (1, (.246, -.01, -.114), (.229, -.062, -.109), .0042)], .024, 5, .14, .03, .22, mirror=True)
    m.sheet(2, [(0, (.01, -.3, .012), (.01, -.3, -.012), .012), (.35, (.022, -.385, .019), (.022, -.383, -.018), .0098), (.72, (.036, -.455, .04), (.036, -.452, -.036), .0066), (1, (.044, -.515, .056), (.044, -.51, -.05), .0038)], .011, 5, .3, .22, .1, mirror=True)
    body = m.mesh(name); lip = [(.432, -.0035), (.445, -.007), (.462, -.0085), (.478, -.007), (.49, -.003), (.51, -.002)]; seg = lambda y, z, a, b: (lambda t: np.hypot(y - a[0] - (b[0] - a[0]) * t, z - a[1] - (b[1] - a[1]) * t))(np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0])**2 + (b[1] - a[1])**2), 0, 1))
    mouth = lambda p: np.minimum(np.min([seg(p[:, 1], p[:, 2] + .0025 * sstep(0, .009, np.abs(p[:, 0])), a, b) for a, b in zip(lip, lip[1:])], 0), np.where((np.abs(p[:, 0]) < .002) & (p[:, 2] > -.004) & (p[:, 2] < .0105) & (p[:, 1] > .48), .0006 + np.abs(p[:, 0]), 1)) + (p[:, 1] < .43) * 1.
    def folds(p, n, o): neck = np.exp(-((p[:, 1] - .29) / .07)**2); return (o[:, 0] < .5) * (-.0012 * np.exp(-(mouth(p) / .0013)**2) + .0011 * neck * np.sin(p[:, 1] * 330 + 3 * fbm(p, 14, 2)) * sstep(.35, .65, fbm(p, 12, 4)) + .003 * (fbm(p, 9, 6, 2) - .5))
    push(body, folds); bits = [body]; ex = skin(body, *EYE, .003); g = np.random.default_rng(6); pts = coords(body.data)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0048), EYE[0], EYE[1]), (.0082,) * 3, turn=sg * 42))
        for i in range(24):
            r_, c_ = divmod(i, 6); y = .484 - c_ * .0048; z = .0095 - r_ * .0036; near = np.hypot(pts[:, 1] - y, pts[:, 2] - z) < .003; a = V(sg * (float(np.abs(pts[near, 0]).max()) - .0008), y, z); bits.append(cone(7, a, a + V(sg * .8, -.3 - .05 * c_, -.38 + g.uniform(-.1, .1)) * (.024 + .009 * c_) * (1 + .8 * fur) * g.uniform(.85, 1.15), .0004, bend=V(0, -.004, -.006), nu=3, nv=5))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); q = np.stack([ax, y, z], 1); up = sstep(-.6, .5, n[:, 2] * .6 + z / .12 + (fbm(p, 7, 5) - .5) * .5); c = mix(np.broadcast_to(hexc(belly), p.shape), hexc(top), up); c = over(c, '#2b1e17', .35 * sstep(.45, .7, fbm(p * [1, .6, 1], 12, 8))); c = over(c, belly, .28 * sstep(.55, .75, fbm(p, 9, 18)))
        hd = sstep(.43, .47, y); c = over(c, face, .6 * hd); hair = fbm(p * [1, .2, 1], 300, 5, 3); c = over(c, '#b5a48e', .42 * fur * sstep(.48, .74, fbm(p * [1, .22, 1], 330, 9, 2)) * sstep(-.25, .0, y) * sstep(.47, .42, y)); c = c * (.84 + .32 * hair)[:, None]; flip = np.maximum(k.of(1) * sstep(.12, .4, k.v), k.of(2) * sstep(.2, .5, k.v)); c = over(c, '#1f1a18', .92 * flip); c = over(c, '#4a403a', .4 * flip * sstep(.5, .95, np.cos((k.u * 5 - .5) * 2 * PI)))
        eye = np.linalg.norm(q - [ex, *EYE], axis=1); c = over(c, '#17110e', sstep(.0108, .0086, eye)); c = over(c, belly, .5 * sstep(.017, .0125, eye) * sstep(.0105, .0125, eye)); nose = sstep(1.35, 1.05, np.linalg.norm((p - [0, .4945, .0155]) / [.0088, .0062, .0066], axis=1)); c = over(c, '#151213', nose); c = over(c, '#1b1411', sstep(.002, .0008, mouth(p)))
        pad = sstep(.02, .012, np.linalg.norm(q - [.0125, .476, .0035], axis=1)); dots = sstep(.32, .18, np.hypot(((.484 - y) / .0048 + .5) % 1 - .5, ((.0095 - z) / .0036 + .5) % 1 - .5)) * pad * sstep(.007, .01, ax); c = over(c, '#241a15', .7 * dots)
        eyes, hairs = k.of(5), k.of(7); ec = mix(np.broadcast_to(hexc('#050404'), p.shape), hexc('#2f1d12'), sstep(.19, .25, k.u) * sstep(.42, .33, k.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#d8c6a4', hairs); soft = (1 - eyes) * (1 - hairs); return c, soft * (hair * .0005 * (1 - flip) * (1 - nose) + .0003 * flip * fbm(p, 130, 3)), soft * (.44 + .12 * hair - .12 * nose) + .08 * eyes + .5 * hairs

    J = Joints(); J.add('chest', (0, .02, -.02), (1, 0, 0), amp=.03, freq=1, rest=.34); J.add('neck', (0, .22, .0), (1, 0, 0), 'chest', amp=.04, phase=.8, rest=.5); J.add('head', (0, .36, .01), (1, 0, 0), 'neck', amp=.04, phase=1.4, rest=-.62); J.add('ankle', (0, -.3, 0), (1, 0, 0), amp=.14, phase=.9)
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('fan' + s, (sg * .014, -.355, 0), (0, 0, 1), 'ankle', amp=.05, phase=1.7, bias=-sg * .05, rest=sg * 1.5); J.add('row' + s, (sg * .06, .12, -.035), (0, 1, 0), 'chest', amp=sg * .5, bias=sg * .05, rest=sg * .55); J.add('tip' + s, (sg * .145, .065, -.075), (0, 1, 0), 'row' + s, amp=sg * .32, phase=-1., rest=-sg * .25)
    def moves(p):
        out = J.weigh(p[:, 1], [(-.1, .12, 'chest'), (.15, .29, 'neck'), (.325, .39, 'head')]); back = p[:, 1] < -.2; out[back] = J.weigh(-p[:, 1], [(.25, .35, 'ankle')])[back]
        for sg, s in ((1, 'r'), (-1, 'l')):
            on = (p[:, 1] < -.345) & (p[:, 0] * sg > 0); w_ = J.weigh(-p[:, 1], [(.25, .35, 'ankle'), (.352, .42, 'fan' + s)]); out[on] = w_[on]
            far = p[:, 0] * sg - np.sqrt(np.maximum(0, rad(p[:, 1])**2 - np.clip(p[:, 2], -.2, .2)**2)) * .92; on = (p[:, 0] * sg > .045) & (p[:, 2] < -.012) & (p[:, 1] > -.09) & (p[:, 1] < .2) & (far > -.002); w_ = J.weigh(p[:, 0] * sg, [(.05, .095, 'row' + s), (.13, .17, 'tip' + s)]); w_[:, 0] = np.where((w_[:, 0] == 0), J.at('chest'), w_[:, 0]); out[on] = w_[on]
        return out
    fine = lambda p: np.maximum(sstep(.415, .44, p[:, 1]), .8 * sstep(.022, .014, np.linalg.norm(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - [.045, .386, .014], axis=1))); return finish(name, high, paint, .5, .5, rig=(J, moves), detail=fine, thin=(7,))


@sculpted('california-sea-lion')
def _(name): return sea_lion(name, .004, 1.04, '#4a3424', '#7a5b40', '#6e543e')


@sculpted('galapagos-sea-lion')
def _(name): return sea_lion(name, 0, .96, '#5a4a3c', '#9a8266', '#8a745c')


# --- hawksbill turtle ---------------------------------------------------------------------------------
def sea_turtle(name, t):
    # t has what differs from one species to another.
    mid = V(0, -.075); R = [(0, .295), (20, .305), (40, .31), (60, .295), (80, .272), (100, .266), (120, .278), (140, .303), (160, .345), (172, .378), (180, .385)]
    n_edge = 12  # plates on each side of the rim
    def round_shell(x, y):
        a = np.degrees(np.arctan2(np.abs(x), y - mid[1])); r = np.hypot(x, y - mid[1]); k = a / 180 * n_edge; saw = (k % 1)
        edge = curve(R, a) * (1 + t['saw'] * sstep(80, 130, a) * (saw**1.6 - .35) + .008 * (saw - .5)); return r / edge, a, k
    top = lambda q: -.012 + .135 * np.maximum(1 - np.minimum(q, 1)**2.3, 0)**.86; under = lambda q: -.03 - .05 * np.maximum(1 - np.minimum(q, 1)**3.2, 0)**.8
    m = Clay((-.5, -.54, -.11), (.5, .53, .15), .0026)
    def shell(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z); q = round_shell(X.ravel(), Y.ravel())[0].reshape(X.shape); ridge = .007 * np.exp(-(X / .03)**2)
        return np.maximum(np.maximum(Z - top(q) - ridge * (q < .8), under(q) - Z) * .75, (q - 1) * .25)
    m.put(shell, V(-.32, -.5, -.1), V(.32, .26, .15), .004)
    m.limb([(0, .1, -.03), (0, .24, -.018), (0, .34, .004)], t['neck'], .03, (1.1, 1, .88)); m.ball((0, .385, .016), t['skull'], .02)
    m.limb(*t['beak'], .012, (.92, 1, 1)); m.limb(*t['chin'], .008, (1, 1, .8))
    m.ball((t['brow'], .402, .029), (.013, .024, .014), .012, mirror=True)  # the brow
    m.ball(t['nose'], (.0022, .003, .002), .002, cut=True, mirror=True)
    m.ball((.15, .17, -.032), (.07, .08, .034), .02, mirror=True); m.ball((.13, -.33, -.03), (.06, .07, .026), .02, mirror=True)  # shoulders and hips
    f = lambda a: (.13 + (a[0] - .13) * t['arm'], *a[1:])
    m.sheet(1, [(q, f(a), f(c), h) for q, a, c, h in [(0, (.13, .235, -.03), (.14, .11, -.035), .034), (.25, (.235, .262, -.034), (.225, .14, -.037), .0235), (.5, (.335, .228, -.04), (.285, .118, -.042), .0155), (.75, (.41, .145, -.045), (.345, .07, -.046), .0095), (.92, (.446, .062, -.049), (.4, .018, -.049), .0062), (1, (.456, .02, -.05), (.424, -.008, -.05), .005)]], .022, 0, .1, 0, .1, mirror=True, shape=.42)
    m.sheet(2, [(0, (.16, -.3, -.032), (.07, -.38, -.032), .026), (.4, (.212, -.385, -.036), (.118, -.437, -.037), .014), (.8, (.235, -.47, -.041), (.158, -.505, -.042), .0075), (1, (.222, -.512, -.043), (.178, -.526, -.044), .005)], .018, 0, .1, 0, .2, mirror=True, shape=.42)
    m.limb([(0, -.42, -.035), (0, -.475, -.042)], [.016, .005], .012)
    body = m.mesh(name)
    # Where each place on the shell is: on which plate, how far it is from the edge, and how far along it from front to back.
    VB = [-.1, .17, .355, .55, .75, 1.1]; CB = t['ribs']
    def plate(p):
        x, y = np.abs(p[:, 0]), p[:, 1]; q, a, k = round_shell(p[:, 0], y); u = (.222 - y) / .68; wide = np.sqrt(np.maximum(1 - ((y + .075) / .345)**2, .02)) * .262; s = x / wide
        iv = np.clip(np.searchsorted(VB, u) - 1, 0, 4); v0, v1 = np.take(VB, iv), np.take(VB, iv + 1); f = np.clip((u - v0) / (v1 - v0), 0, 1); half = .25 + .14 * (1 - np.abs(2 * f - 1))  # six-sided plates in the middle
        side = s > half; tt = u - .07 * (s - .35); ic = np.clip(np.searchsorted(CB, tt) - 1, 0, len(CB) - 2); c0, c1 = np.take(CB, ic), np.take(CB, ic + 1); rim = q > .86
        id = np.where(rim, 20 + np.floor(k), np.where(side, 10 + ic, iv)); along = np.where(rim, k % 1, np.where(side, (tt - c0) / (c1 - c0), f))
        dv = np.minimum(np.minimum(u - v0, v1 - u) * .68, (half - s) * wide * .9); dc = np.minimum(np.minimum(tt - c0, c1 - tt) * .68, np.minimum((s - half) * wide * .9, (.86 - q) * .29)); dr = np.minimum(np.minimum(k % 1, 1 - k % 1) * .075, (q - .86) * .29)
        cen = np.stack([np.where(rim, .3, np.where(side, .62 * wide, 0)), np.where(rim, y, .222 - .68 * np.where(side, c0 + 1.1 * (c1 - c0), v0 + 1.12 * (v1 - v0)))], 1)
        return id, np.maximum(np.where(rim, dr, np.where(side, dc, dv)), 0), along, cen, q
    def onshell(p, n): q = round_shell(p[:, 0], p[:, 1])[0]; return sstep(.006, .001, np.abs(p[:, 2] - top(q) - .004)) * (q < .995) * 1.
    def rise(p, n, o):
        on = np.zeros(len(p)); q = round_shell(p[:, 0], p[:, 1])[0]; c = (o[:, 0] < .5) & (q < 1.0) & (p[:, 2] > top(np.minimum(q, .97)) - .012); g = np.zeros(len(p))
        id, d, along, _, _ = plate(p[c]); g[c] = t['tile'] * along**1.4 - t['tile'] * .35 - .0022 * sstep(.004, 0, d); g[c] += .0007 * np.sin(along * 42) * sstep(.1, .6, along) * (id < 20); return g
    push(body, rise); co = coords(body.data); c = (round_shell(co[:, 0], co[:, 1])[0] < 1.05) & (co[:, 2] > -.02); w = np.zeros(len(co)); w[c] = sstep(.007, .001, plate(co[c])[1]); relax(body, w, 5, .5)  # the edges of the plates are worn round
    jaw = t['jaw']
    seg = lambda y, z, a, b: (lambda q: np.hypot(y - a[0] - (b[0] - a[0]) * q, z - a[1] - (b[1] - a[1]) * q))(np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0])**2 + (b[1] - a[1])**2), 0, 1))
    mouth = lambda p: np.min([seg(p[:, 1], p[:, 2], a, b) for a, b in zip(jaw, jaw[1:])], 0) + (p[:, 1] < .38)
    push(body, lambda p, n, o: np.where(p[:, 1] > .37, -.0026 * np.exp(-(mouth(p) / .0016)**2), 0) + .002 * np.exp(-((p[:, 1] - .29) / .035)**2) * np.sin(p[:, 1] * 330 + 4 * fbm(p, 12, 3)) * (o[:, 0] < .5))
    EYE = t['eye']; ex = skin(body, *EYE, .003); bits = [body]; nails = []
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0072), *EYE), (.0105, .0118, .0112), turn=sg * 22))
        for a, b in ((f(a), f(b)) for a, b in (((.324, .237, -.039), (.337, .246, -.041)), ((.383, .182, -.0435), (.397, .185, -.0455)))): bits.append(cone(6, V(*a) * [sg, 1, 1], V(*b) * [sg, 1, 1], .0052, .7, bend=(sg * .002, -.004, 0), nu=10, nv=6)); nails.append(V(*a) * [sg, 1, 1])
    high = join(bits)

    def belly(p):
        """The seams between the smooth plates of the underside."""
        cut = np.min([np.abs(p[:, 1] - a + .25 * np.abs(p[:, 0]) * (i - 2) * .4) for i, a in enumerate((.12, .035, -.07, -.18, -.28, -.36))], 0); return np.minimum(np.minimum(np.where(np.abs(p[:, 0]) < .16, cut, 1), np.abs(p[:, 0])), np.abs(np.abs(p[:, 0]) - .16 - .0 * p[:, 1]))

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); q = round_shell(x, y)[0]; on = (k.part < .5) & (q < 1.06) & (z > -.02) & (y < .235) & (z > top(np.minimum(q, .985)) - .018) & (n[:, 2] > -.35); shell = on.astype(float); under_ = (k.part < .5) * (1 - shell) * (y < .2) * (z < -.01)
        skinny = ~on; sym = np.stack([ax, y, z], 1)
        # The skin: dark plates with pale yellow lines between them, smaller on the flippers than on the head.
        head = sstep(.335, .36, y); e1, h1 = scales(sym, .027, 4, .7, skinny & (y > .33)); e2, h2 = scales(sym * [1, 1, .5], .0235, 9, .75, skinny & (y <= .36)); e = np.where(head > .5, e1, e2); hh = np.where(head > .5, h1, h2)
        low = sstep(.25, -.45, n[:, 2]); flip = k.of(1) + k.of(2); neck = (1 - head) * (1 - flip * sstep(.02, .3, k.v)); gap = .2 + .5 * low; line = sstep(gap, gap - .13, e)
        c = mix(np.broadcast_to(hexc(t['plates'][0]), p.shape), hexc(t['plates'][1]), hh); c = over(c, t['lines'], line); c = over(c, '#e6cf9c', neck * (.35 + .6 * low)); c = over(c, '#8a6a48', neck * (1 - low) * .6 * fbm(p, 40, 3)); c = over(c, '#ead8a8', .85 * low * (1 - .55 * sstep(.45, .6, e) * flip))
        beak = sstep(.455, .485, y); c = over(c, '#c99a55', .75 * beak); c = over(c, '#3a2417', beak * sstep(.5, .7, fbm(p * [1, 1, .3], 120, 6)) * .8); c = over(c, '#1c120d', head * sstep(.0021, .0008, mouth(p)))
        eye = np.linalg.norm((sym - [ex, *EYE]) / [1, 1.15, 1], axis=1); c = over(c, '#2a1c14', .9 * sstep(.0165, .0125, eye))
        pale = mix(np.broadcast_to(hexc('#e9d28f'), p.shape), hexc('#c99f55'), fbm(p, 11, 5)); c = c + (pale - c) * np.clip(under_, 0, 1)[:, None] * sstep(.23, .15, y)[:, None]; c = over(c, '#4a2f1a', .55 * under_ * sstep(.6, .72, fbm(p, 16, 12)) * sstep(.75, .95, q))
        # The shell: amber, with dark and yellow rays that spread from the back of each plate.
        i = np.flatnonzero(on); id, d, along, cen, _ = plate(p[i]); wob = np.stack([fbm(p[i], 26, a, 3) for a in (31, 32)], 1) - .5; rx, ry = ax[i] - cen[:, 0] + .05 * wob[:, 0], y[i] - cen[:, 1] + .05 * wob[:, 1]; an = np.arctan2(rx, ry + .004); rr = np.hypot(rx, ry)
        ray = lambda f, s, l: noise(np.stack([an * f, rr * l, id * 7.3 + ((x[i] > 0) & (id >= 10)) * 3.1], 1), 1, s)
        rim = id >= 20; spots = fbm(p[i] * [1, 1, .6], 30, 41, 3); dark = np.where(rim, .215 + .5 * spots + .25 * ray(3, 1, 26), ray(4.5, 1, 22) * .4 + ray(11, 2, 42) * .3 + .3 * fbm(p[i], 24, 8, 3)); lit = np.where(rim, fbm(p[i], 44, 42, 3), ray(8, 5, 34) * .4 + ray(17, 6, 60) * .3 + .3 * fbm(p[i], 50, 9, 3))
        s = mix(np.broadcast_to(hexc(t['shell'][0]), (len(i), 3)), hexc(t['shell'][1]), fbm(p[i], 9, 3)); s = over(s, t['shell'][2], t['rays'][0] * sstep(.53, .66, lit)); s = over(s, t['shell'][3], t['rays'][1] * sstep(.49, .56, dark)); s = over(s, t['seam'], .8 * sstep(.0035, .0006, d)); s = over(s, '#d9a95a', .35 * sstep(.86, .99, q[i]) * sstep(.45, .6, lit)); c[i] = s
        h = np.zeros(len(p)); h[i] = .0003 * fbm(p[i], 200, 4) + .0005 * sstep(0, .003, d); seam = belly(p); h[skinny] = (.0016 * sstep(0, .22, e) * (1 - under_) + .0003 * fbm(p, 220, 2) + .0012 * sstep(0, .004, seam) * under_)[skinny]; c = over(c, '#8a6a38', .55 * under_ * sstep(.0035, .001, seam) * (q < .9))
        eyes, claw = k.of(5), k.of(6); ec = mix(np.broadcast_to(hexc('#070504'), p.shape), hexc('#4a2c16'), sstep(.2, .24, k.u) * sstep(.4, .33, k.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#3a281a', claw); r = np.full(len(p), .58); r[i] = t['gloss'] + .22 * fbm(p[i], 30, 7); r = r * (1 - eyes) + .08 * eyes; h = h * (1 - eyes) * (1 - claw)
        return c, h, r

    # It flies through the water: both front flippers beat together, and the tips follow. The back ones only steer.
    J = Joints()
    for sg, s in ((1, 'r'), (-1, 'l')):
        J.add('arm' + s, (sg * .15, .17, -.035), (.12, 1, 0), amp=sg * -.5, bias=sg * -.05); J.add('hand' + s, (sg * .31, .17, -.042), (.5, sg * 1, 0), 'arm' + s, amp=sg * -.34, phase=-1.0)
        J.add('leg' + s, (sg * .13, -.35, -.034), (0, 1, 0), amp=sg * -.16, phase=1.2, freq=1)
    J.add('head', (0, .27, -.01), (1, 0, 0), amp=.05, phase=.6)
    def moves(p):
        out = J.weigh(p[:, 1], [(.255, .34, 'head')])
        for sg, s in ((1, 'r'), (-1, 'l')):
            x = p[:, 0] * sg; lane = (p[:, 2] < round_top(p) - .012); on = (x > .14) & (p[:, 1] > -.1) & (((round_shell(p[:, 0], p[:, 1])[0] > 1.02)) | (p[:, 2] < -.014) & (x > .17) & (p[:, 1] > .05)); w = J.weigh(x, [(.15, .25, 'arm' + s), (.285, .36, 'hand' + s)]); out[on] = w[on]
            back = (p[:, 1] < -.33) & (x > .05) & (p[:, 2] < -.014) & lane; w = J.weigh(-p[:, 1] + x * .4, [(.42, .5, 'leg' + s)]); out[back] = w[back]
        return out
    round_top = lambda p: top(np.minimum(round_shell(p[:, 0], p[:, 1])[0], 1))
    fine = lambda p: np.maximum(.9 * sstep(.36, .4, p[:, 1]), .9 * np.max([sstep(.022, .014, np.linalg.norm(p - q, axis=1)) for q in nails], 0))
    return finish(name, high, paint, .5, .5, rig=(J, moves), detail=fine)


@sculpted('hawksbill-turtle')
def _(name):
    # Eretmochelys imbricata: a narrow head with a hooked beak, a shell like a heart whose thick plates lie over each other
    # like roof tiles (five in the middle, four pairs beside them), a rear edge like a saw, and two claws on each front flipper.
    return sea_turtle(name, {
        'saw': .055, 'tile': .0085, 'ribs': [-.2, .255, .455, .655, 1.1], 'arm': 1., 'neck': [.085, .066, .05], 'skull': (.05, .07, .046), 'brow': .035, 'eye': (.424, .0215),
        'beak': ([(0, .41, .019), (0, .45, .0175), (0, .48, .0105), (0, .499, -.004), (0, .5025, -.0175)], [.039, .0285, .0185, .0095, .0035]), 'chin': ([(0, .38, -.012), (0, .44, -.0125), (0, .476, -.0135)], [.034, .02, .0085]),
        'nose': (.0058, .4905, .0185), 'jaw': [(.395, -.0005), (.42, -.0035), (.45, -.0045), (.475, -.0055), (.492, -.0125)],
        'plates': ('#2a1a12', '#5a3318'), 'lines': '#dfb877', 'shell': ('#8a4a1c', '#b9702a', '#e2a94c', '#1f110a'), 'rays': (.85, .92), 'seam': '#1a0f0a', 'gloss': .3})


@sculpted('loggerhead-turtle')
def _(name):
    # Caretta caretta: a very big head with a blunt, strong beak, a smoother red-brown shell with five pairs of plates beside
    # the middle row (the first pair touches the neck plate), and shorter orange-brown flippers with pale edges.
    return sea_turtle(name, {
        'saw': .03, 'tile': .0026, 'ribs': [-.2, .15, .32, .5, .69, 1.1], 'arm': .86, 'neck': [.094, .08, .064], 'skull': (.066, .08, .057), 'brow': .048, 'eye': (.427, .022),
        'beak': ([(0, .40, .018), (0, .44, .015), (0, .47, .008), (0, .487, -.004), (0, .491, -.018)], [.055, .0425, .03, .0185, .0085]), 'chin': ([(0, .375, -.022), (0, .43, -.024), (0, .47, -.023)], [.046, .034, .0175]),
        'nose': (.0075, .4935, .0155), 'jaw': [(.385, -.004), (.41, -.0115), (.44, -.0145), (.47, -.0155), (.495, -.0215)],
        'plates': ('#6b3518', '#a05a2b'), 'lines': '#e3bd78', 'shell': ('#6e3519', '#95522a', '#c08648', '#3a1e12'), 'rays': (.5, .5), 'seam': '#c79a5e', 'gloss': .42})


# --- red lionfish -------------------------------------------------------------------------------------
@sculpted('red-lionfish')
def _(name):
    # Pterois volitans: thin white lines between red, maroon and brown ones, 13 long spines on the back that stand apart,
    # wide front fins whose rays are like feathers, flaps of skin over the eyes and round the mouth, and clear back fins with spots.
    y0, L = .5, .78
    W = [(0, .02), (.05, .036), (.12, .047), (.22, .06), (.34, .067), (.48, .061), (.64, .042), (.8, .024), (.92, .016), (1, .014)]
    U = [(0, .02), (.05, .041), (.12, .065), (.22, .085), (.34, .106), (.48, .1), (.64, .072), (.8, .046), (.92, .036), (1, .036)]
    D = [(0, .024), (.05, .05), (.12, .068), (.22, .086), (.34, .1), (.48, .096), (.64, .066), (.8, .042), (.92, .034), (1, .035)]
    C = [(0, -.004), (.1, -.006), (.3, 0), (.6, .004), (1, .006)]
    m = Clay((-.09, -.3, -.13), (.09, .53, .13), .0016); m.loft((y0, y0 - L), W, U, D, C, 2.1)
    m.ball((0, .478, -.022), (.026, .034, .017), .014)  # the lower jaw sticks out
    m.ball((.026, .405, .05), (.02, .03, .023), .014, mirror=True); m.ball((.045, .33, -.02), (.024, .05, .045), .02, mirror=True)  # brows and gill covers
    m.ball((.0115, .473, .024), (.0035, .004, .003), .004, cut=True, mirror=True); m.ball((.05, .185, -.035), (.024, .035, .045), .018, mirror=True)
    body = m.mesh(name)
    lip = [(.503, .004), (.494, -.0035), (.476, -.0165), (.455, -.032), (.443, -.037)]
    seg = lambda y, z, a, b: (lambda t: np.hypot(y - a[0] - (b[0] - a[0]) * t, z - a[1] - (b[1] - a[1]) * t))(np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0])**2 + (b[1] - a[1])**2), 0, 1))
    mouth = lambda p: np.min([seg(p[:, 1], p[:, 2], a, b) for a, b in zip(lip, lip[1:])], 0) + (p[:, 1] < .44) * 1.
    gill = lambda p: np.abs(np.hypot((p[:, 1] - .345) / 1.0, (p[:, 2] + .005) / 1.25) - .083) + (p[:, 1] > .33) * 1. + (np.abs(p[:, 2]) > .085) * 1.
    push(body, lambda p, n, o: -.0042 * np.exp(-(mouth(p) / .0021)**2) - .003 * np.exp(-(gill(p) / .0022)**2) + .0011 * (fbm(p, 70, 2, 3) - .5))
    EYE = (.408, .046); ex = skin(body, *EYE, .003); bits = [body]; topz = lambda y: float(curve(U, (y0 - y) / L) + curve(C, (y0 - y) / L)); lowz = lambda y: float(curve(D, (y0 - y) / L) - curve(C, (y0 - y) / L))
    g = np.random.default_rng(3)
    for i in range(13):  # the spines of the back, each with a narrow strip of skin behind it
        f = i / 12; y = .335 - .325 * f; l = float(np.interp(f, [0, .1, .3, .55, .8, 1], [.17, .25, .31, .3, .22, .13])); lean = -.02 - .36 * f; side = .05 * (-1)**i * (1 - f); d = V(side, lean, 1); d /= np.linalg.norm(d); a = V(0, y, topz(y) - .012); q = lambda t, back: a + d * l * t + V(0, -.018 * t * t - back, 0)
        bits += blade('spine', 2, [(0, q(0, -.006), q(0, .024), .0034), (.14, q(.14, -.0052), q(.14, .0165), .0031), (.35, q(.35, -.0048), q(.35, .0105), .0029), (.7, q(.7, -.0042), q(.7, .0125), .0024), (.9, q(.9, -.003), q(.9, .0095), .0018), (1, q(1, -.001), q(1, .003), .0012)], nu=14, nv=26, sharp=.3)
    for sg in (1, -1):
        for i in range(14):  # the rays of the front fins, joined near the body and free further out
            f = i / 13; an = math.radians(68 - 172 * f); h = max(math.cos(an), .2); d = V(.74 * h, -.66 * h - .1, math.sin(an)); d /= np.linalg.norm(d); l = float(np.interp(f, [0, .15, .4, .7, 1], [.36, .44, .42, .3, .17])) * g.uniform(.93, 1.05); a = V(.056, .2 - .05 * f * (1 - f) * 2, -.005 - .062 * f)
            w = np.cross(d, V(.6, .75, 0)); w /= np.linalg.norm(w); w *= 1 if w[2] >= 0 else -1; droop = V(-.05, -.12, -.06 * (1 - f) + .03 * f) * l / .4
            q = lambda t, s: (a + d * l * t + droop * t * t + w * s) * [sg, 1, 1]; fat = .0105 + .003 * (1 - f)
            bits += blade('ray', 1, [(0, q(0, .006), q(0, -.006), .004), (.2, q(.2, .0135), q(.2, -.0135), .0028), (.42, q(.42, fat), q(.42, -fat), .0022), (.72, q(.72, fat * 1.05), q(.72, -fat * 1.05), .0018), (.92, q(.92, fat * .55), q(.92, -fat * .55), .0015), (1, q(1, .002), q(1, -.002), .001)], nu=14, nv=26, sharp=.2, ripple=lambda c, v: .004 * np.sin(v * 9) * (c - .5))
        bits += blade('belly', 4, [(0, V(sg * .022, .2, -.085), V(sg * .022, .15, -.09), .004), (.4, V(sg * .05, .165, -.165), V(sg * .05, .08, -.15), .0022), (.8, V(sg * .07, .1, -.235), V(sg * .07, .035, -.2), .0016), (1, V(sg * .075, .07, -.255), V(sg * .075, .04, -.24), .0012)], nu=26, nv=26, sharp=.2, ripple=lambda c, v: .0014 * np.cos(c * 2 * PI * 5) * v)
        bits.append(orb(5, (sg * (ex - .0095), *EYE), (.0165, .0195, .0195), turn=sg * 12))
        bits.append(cone(6, (sg * .03, .41, .068), (sg * .042, .4, .125), .0052, .45, bend=(sg * .006, -.008, 0), nu=8, nv=8))  # over the eyes
        for a, b, r in (((.018, .492, -.006), (.034, .508, -.03), .0048), ((.034, .452, -.03), (.056, .455, -.06), .0055), ((.046, .385, -.05), (.072, .372, -.072), .005), ((.054, .345, -.055), (.078, .322, -.066), .004)): bits.append(cone(6, V(*a) * [sg, 1, 1], V(*b) * [sg, 1, 1], r, .4, bend=(0, -.003, -.004), nu=8, nv=7))
        for a, b in (((.052, .36, .0), (.066, .34, .006)), ((.054, .335, -.02), (.068, .313, -.018)), ((.036, .36, .066), (.043, .335, .083))): bits.append(cone(7, V(*a) * [sg, 1, 1], V(*b) * [sg, 1, 1], .0032, nu=7, nv=5))
    fan = lambda w: (lambda c, v: w * np.cos(c * 2 * PI * 9) * v)
    y = -.005; bits += blade('soft', 3, [(0, V(0, .0, topz(0) - .01), V(0, -.17, topz(-.17) - .01), .0042), (.45, V(0, -.04, .165), V(0, -.21, .1), .0022), (.85, V(0, -.095, .235), V(0, -.27, .135), .0015), (1, V(0, -.115, .258), V(0, -.29, .15), .001)], nu=60, nv=44, sharp=.15, ripple=fan(.0011), tip=.5)
    bits += blade('anal', 3, [(0, V(0, -.04, -lowz(-.04) + .01), V(0, -.16, -lowz(-.16) + .01), .0042), (.45, V(0, -.085, -.16), V(0, -.215, -.09), .0022), (.85, V(0, -.135, -.222), V(0, -.27, -.125), .0015), (1, V(0, -.152, -.243), V(0, -.288, -.14), .001)], nu=56, nv=44, sharp=.15, ripple=fan(.0011), tip=.5)
    bits += blade('tail', 3, [(0, V(0, -.25, .034), V(0, -.25, -.024), .011), (.15, V(0, -.3, .048), V(0, -.3, -.037), .0048), (.5, V(0, -.385, .092), V(0, -.385, -.08), .0022), (1, V(0, -.5, .125), V(0, -.5, -.113), .001)], nu=70, nv=54, sharp=.15, ripple=fan(.0012), tip=.55)
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); ray, spine, soft, belly, eyes, flap, thorn = (k.of(i) for i in range(1, 8)); skin_ = k.of(0) + flap + thorn
        sym = np.stack([ax, y, z], 1); w1, w2 = fbm(sym, 11, 3, 3) - .5, fbm(sym, 30, 5, 2) - .5; head = sstep(.27, .36, y)
        # Lines go round the body. On the head they lean back from the forehead to the cheek.
        s = y + .045 * w1 + .012 * w2 + head * (-.42 * z + .6 * ax) + (1 - head) * .05 * z; f = (s / .0305 + 40) % 1; thick = .5 + .3 * (fbm(sym, 16, 8, 2) - .5); d = np.abs(f - .5)
        red = mix(np.broadcast_to(hexc('#57190f'), p.shape), hexc('#8a3420'), fbm(p, 9, 4)); c = mix(red, np.broadcast_to(hexc('#2f0f0c'), p.shape), .75 * sstep(.1, .02, np.abs(d - .33))); white = sstep(.14 * thick * 2, .08 * thick * 2, d); c = over(c, '#f4e5d8', white); c = over(c, '#f0dccb', .9 * sstep(.045, .02, np.abs(d - .5) ))
        c = over(c, '#f0ddd0', .35 * sstep(-.06, -.095, z) * (y < .4)); c = over(c, '#2a100d', sstep(.0026, .001, mouth(p)) * k.of(0) * .9); c = over(c, '#2f110d', .5 * sstep(.003, .001, gill(p)) * k.of(0))
        line = np.array(EYE); band = np.abs((y - line[0]) * .96 + (z - line[1]) * .3); c = over(c, '#3a130f', .9 * sstep(.012, .008, band) * (np.abs(z - line[1]) < .06) * k.of(0) * head)
        # Fins: bars across each spine and ray, and spots on the clear ones.
        bars = lambda v, f, s: sstep(.42, .58, .5 + .5 * np.sin(v * f + s * 3 * (fbm(p, 20, 6, 2) - .5)))
        a = mix(np.broadcast_to(hexc('#4a1610'), p.shape), hexc('#7b2c1c'), fbm(p, 14, 9)); a = over(a, '#f0dac4', .88 * bars(k.v, 34, 1) * sstep(.1, .2, k.v)); a = over(a, '#f6ebe0', sstep(.93, .99, k.v)); a = over(a, '#3a100d', .6 * sstep(.14, .03, np.abs(k.u - .18)) * (1 - sstep(.9, .97, k.v))); c = c + (a - c) * spine[:, None]
        b = mix(np.broadcast_to(hexc('#43140d'), p.shape), hexc('#7b301d'), fbm(p, 12, 2)); mid = sstep(.34, .12, np.abs(k.u - .5)); b = over(b, '#efd9c5', .85 * bars(k.v, 40, 1.6) * (.55 + .45 * mid)); b = over(b, '#f4e6d8', .7 * sstep(.09, .03, np.abs(k.u - .5)) * sstep(.55, .1, k.v)); b = over(b, '#f5e9dd', sstep(.95, 1, k.v)); c = c + (b - c) * ray[:, None]
        t = mix(np.broadcast_to(hexc('#c6b2a6'), p.shape), hexc('#dccbbf'), fbm(p, 20, 3)); rib = np.cos(k.u * 2 * PI * 9) * .5 + .5; t = over(t, '#8c5547', .5 * sstep(.6, 1, rib)); q = np.stack([k.u * 9, k.v * 8, np.zeros(len(p))], 1); dot = cells(q, 1., 12); t = over(t, '#3a1210', .92 * sstep(.36, .28, dot)); near_ = sstep(.25, .0, k.v); t = t + (c - t) * near_[:, None]; c = c + (t - c) * soft[:, None]
        e = mix(np.broadcast_to(hexc('#35100d'), p.shape), hexc('#6b2319'), fbm(p, 14, 4)); e = over(e, '#efe0d2', sstep(.24, .17, cells(np.stack([k.u * 5, k.v * 7, np.zeros(len(p))], 1), 1., 5))); c = c + (e - c) * belly[:, None]
        c = over(c, '#8a3a2b', .4 * flap); c = over(c, '#f3e3d5', .8 * flap * sstep(.5, .6, np.sin(k.u * 26) * .5 + .5)); c = over(c, '#f0e0d0', .6 * thorn)
        iris = mix(np.broadcast_to(hexc('#040404'), p.shape), hexc('#4a1b12'), sstep(.19, .21, k.u)); iris = over(iris, '#e9d2bd', .8 * sstep(.215, .2, k.u) * sstep(.185, .2, k.u)); iris = over(iris, '#3a130f', sstep(.33, .4, k.u)); c = c + (iris - c) * eyes[:, None]
        scale = cells(p, 260, 7); h = skin_ * .00028 * sstep(.6, .2, scale) + (ray + spine) * .0005 * sstep(.2, .05, np.abs(k.u - .5)) + soft * rib * .0004; r = (.5 - .08 * white) * (1 - eyes) + .07 * eyes
        return c, h, r

    # It hangs nearly still: the front fins open and close slowly, and only the tail pushes.
    J = Joints(); J.add('back', (0, -.02, 0), (0, 0, 1), amp=.09, phase=.4); J.add('tail', (0, -.24, 0), (0, 0, 1), 'back', amp=.2, phase=-.6); J.add('fan', (0, -.34, 0), (0, 0, 1), 'tail', amp=.18, phase=-1.4)
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('wing' + s, (sg * .055, .19, -.03), (0, .25, 1), amp=sg * .14, phase=.5, freq=.5); J.add('tip' + s, (sg * .2, .08, -.03), (0, .25, 1), 'wing' + s, amp=sg * .12, phase=-.5, freq=.5)
    def moves(p):
        out = J.weigh(-p[:, 1], [(-.03, .14, 'back'), (.17, .29, 'tail'), (.3, .42, 'fan')]); far = np.abs(p[:, 0]) - curve(W, np.clip((y0 - p[:, 1]) / L, 0, 1))
        for sg, s in ((1, 'r'), (-1, 'l')): on = (p[:, 0] * sg > 0) & (far > .004) & (p[:, 1] < .24) & ~((np.abs(p[:, 0]) < .08) & (p[:, 2] < -.1)); w = J.weigh(far, [(.0, .04, 'wing' + s), (.09, .22, 'tip' + s)]); out[on] = w[on]
        return out
    fine = lambda p: np.maximum(.75 * sstep(.33, .38, p[:, 1]) * (np.abs(p[:, 2]) < .13), .8 * (np.abs(p[:, 0]) < .007) * ((p[:, 1] < -.27) | ((p[:, 1] < .0) & (np.abs(p[:, 2]) > .1))))
    return finish(name, high, paint, .5, .45, rig=(J, moves), detail=fine)


# --- European lobster ---------------------------------------------------------------------------------
@sculpted('european-lobster')
def _(name):
    # Homarus gammarus: dark blue above with pale spots that run together, yellow below, one heavy claw with round lumps for
    # crushing and one slim claw with sharp teeth for cutting, white-tipped spines on both, long red feelers and a jointed tail.
    m = Clay((-.26, -.52, -.15), (.26, .52, .1), .002); g = np.random.default_rng(5)
    m.loft((.175, -.115), [(0, .02), (.1, .038), (.3, .054), (.6, .062), (.9, .06), (1, .054)], [(0, .024), (.1, .042), (.3, .056), (.6, .062), (.9, .058), (1, .05)], [(0, .02), (.1, .034), (.3, .046), (.6, .05), (.9, .046), (1, .04)], [(0, .006), (1, 0)], 2.1)
    m.limb([(0, .15, .034), (0, .19, .036), (0, .225, .043)], [.014, .0075, .0025], .012)  # the beak between the eyes
    for i in range(6):  # the tail: each ring slides under the one in front
        y = -.095 - i * .0435; r = .057 - .0032 * i; m.ball((0, y - .022, .001 - .0035 * i), (r, .031, r * .9), .0035); m.ball((r * .93, y - .024, -.026 - .003 * i), (.0075, .0165, .025), .005, ('Y', -14), mirror=True)
    m.ball((0, -.17, -.045), (.04, .1, .012), .01, cut=True)
    fan = lambda w: dict(k=.006, toes=0, bump=.1, round_tip=.35, shape=.3)
    m.sheet(3, [(0, (-.022, -.35, -.02), (.022, -.35, -.02), .009), (.6, (-.024, -.42, -.026), (.024, -.42, -.026), .0055), (1, (-.019, -.478, -.032), (.019, -.478, -.032), .004)], **fan(0))
    for a, b, tip in ((.03, .012, (.062, -.478)), (.046, .02, (.108, -.452))):
        q = V(tip[0], tip[1], -.036); r = V(a - .012, -.35, -.022); d = (q - r) / np.linalg.norm(q - r); w = V(-d[1], d[0], 0); wide = .021 if a < .04 else .024; m.sheet(3, [(0, r + w * .009, r - w * .009, .008), (.45, r + d * .055 + w * wide, r + d * .055 - w * wide, .0055), (1, q + w * wide * .95, q - w * wide * .95, .0038)], mirror=True, **fan(0))
    # Legs: four pairs, and the first two end in tiny pincers.
    legs = []
    for i, (y, kx, ky, tx, ty) in enumerate(((.085, .125, .135, .2, .2), (.04, .142, .055, .23, .085), (-.005, .142, -.03, .226, -.05), (-.05, .12, -.11, .196, -.165))):
        path = [(.036, y, -.034), (.07, y + (ky - y) * .35, -.03), (kx, ky, .002), ((kx + tx) / 2 + .012, (ky + ty) / 2, -.045), (tx, ty, -.128)]; r = [.0125, .0105, .0082, .0066, .0026]
        for sg in (1, -1): q = [V(*a) * [sg, 1, 1] for a in path]; legs.append((sg, i, q)); [m.limb([a, b], [ra, rb], .004) for a, b, ra, rb in zip(q, q[1:], r, r[1:])]; [m.ball(a, c * 1.22, .004) for a, c in zip(q[1:4], r[1:4])]; (m.limb([q[3] * .3 + q[4] * .7, q[4] + V(-.006 * sg, .012, .002)], [.0052, .0022], .004) if i < 2 else None)
    # Claws. Each is an upper arm, a wrist, a palm that runs on into the fixed finger, and a finger that moves.
    arms, teeth = [], []
    for sg, big in ((1, 1), (-1, 0)):
        S_ = lambda *a: V(a[0] * sg, *a[1:]); k = 1.14 if big else .76
        path = [S_(.04, .115, -.03), S_(.086, .148, -.035), S_(.132, .2, -.03), S_(.15, .235, -.036)]; m.limb(path[:2], [.0155, .016], .006); m.limb(path[1:3], [.0165, .0215], .006, (1, 1, 1.1)); m.ball(path[3], (.027, .03, .025), .006)
        m.ball(S_(.148, .315, -.042), (.053 * k, .078, .03 * (.9 + .1 * big)), .012, ('Z', sg * 9)); m.ball(S_(.147, .262, -.039), (.03, .035, .025), .012)
        out = [S_(.165 - .012 * (1 - big), .35, -.042), S_(.16 - .01 * (1 - big), .42, -.045), S_(.132, .472, -.047), S_(.108, .497, -.047)]; m.limb(out, [.03 * k, .0225 * k, .0135 * k, .0038], .01, (1, 1, .86))
        ins = [S_(.108 + .006 * (1 - big), .345, -.041), S_(.094, .395, -.043), S_(.092, .445, -.045), S_(.1, .488, -.046)]; m.limb(ins, [.0195 * k, .0165 * k, .0115 * k, .0034], .003, (1, 1, .9)); m.ball(ins[0], (.019 * k, .019, .019), .003)
        arms.append((sg, path + [S_(.14, .32, -.042), S_(.13, .44, -.044), S_(.105, .5, -.047)], ins))
        n = 7 if big else 15
        for j in range(n):  # lumps that crush, or teeth that cut
            f = (j + .5) / n; C = lambda w, rr: np.stack([curve([(i / 3, a[c]) for i, a in enumerate(w)], np.array([.18 + .74 * f]))[0] for c in range(3)]); a, b = C(out, 0), C(ins, 0); ra, rb = np.interp(.18 + .74 * f, [0, .33, .66, 1], np.array([.03, .0225, .0135, .0038]) * k), np.interp(.18 + .74 * f, [0, .33, .66, 1], np.array([.0195, .0165, .0115, .0034]) * k)
            d = (b - a) / np.linalg.norm(b - a)
            if big: q = .0085 * (1 - .55 * f); m.ball(a + d * ra * .93, (q, q * 1.15, q), .003); m.ball(b - d * rb * .93, (q * .8, q, q * .9), .003)
            else: teeth += [(a + d * ra * .82, a + d * (ra + .0052 - .002 * f), .0028), (b - d * rb * .8, b - d * (rb + .0045 - .002 * f), .0025)]
        for a, b in [((.118, .29, -.022), (.106, .294, -.009)), ((.108, .315, -.022), (.095, .32, -.01)), ((.112, .27, -.03), (.096, .268, -.025)), ((.13, .247, -.022), (.117, .255, -.008)), ((.147, .232, -.014), (.145, .24, .003)), ((.165, .24, -.018), (.172, .248, -.003)), ((.118, .2, -.018), (.106, .212, -.005)), ((.136, .206, -.011), (.136, .218, .004)), ((.1, .168, -.02), (.089, .18, -.01)), ((.112, .33, -.02), (.1, .338, -.008))]: teeth.append((S_(*a), S_(*b), .0042))
    for x, y, z, l in ((.0, .2, .045, .0), (.006, .195, .037, .011), (.0075, .18, .036, .011), (.009, .165, .037, .01), (.03, .15, .036, .012), (.034, .128, .034, .01)): teeth += [(V(s * x, y, z), V(s * (x + l * .8), y + .009, z + .004), .0032) for s in (1, -1)] if l else []
    m.limb([(.018, .12, -.036), (.024, .165, -.048), (.019, .205, -.052), (.014, .222, -.068)], [.009, .0085, .007, .003], .005, mirror=True)  # the outer mouthparts
    m.limb([(.022, .165, .012), (.03, .186, .012), (.034, .205, .013)], [.012, .0095, .006], .006, mirror=True); m.limb([(.014, .165, .03), (.023, .184, .034)], [.007, .0062], .004, mirror=True)  # the feeler bases and the eye stalks
    body = m.mesh(name, 1)
    def shape(p, n, o):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; car = (y < .16) & (y > -.11) & (x < .07) & (z > -.03); groove = np.abs(y - (.03 + .042 * sstep(.04, -.01, z) + .5 * x * (z < .03))); return car * (-.0036 * np.exp(-(groove / .0032)**2) * sstep(-.03, 0, z) - .0016 * np.exp(-(x / .0017)**2) * (z > .03) + .0016 * np.exp(-((y + .1) / .005)**2)) + .0009 * (fbm(p, 80, 3, 3) - .5)
    push(body, shape); bits = [body]
    for a, b, r in teeth: bits.append(cone(6, a, b, r, nu=8, nv=5))
    feel = []
    for sg in (1, -1):
        bits.append(orb(5, (sg * .0265, .1905, .037), (.0085, .0085, .0085), turn=sg * 40)); path = [V(sg * .034, .204, .013), V(sg * .07, .235, .03), V(sg * .15, .22, .062), V(sg * .23, .1, .078), V(sg * .25, -.09, .07), V(sg * .21, -.28, .05)]; feel.append((sg, path)); bits.append(tube(7, path, [.0052, .0043, .0034, .0026, .0018, .0008], 8, 60))
        for e, h in ((.0, .03), (.014, .012)): bits.append(tube(7, [V(sg * .012, .186, .022), V(sg * (.02 + e), .225, .03 + h * .4), V(sg * (.03 + e * 2), .275, .035 + h), V(sg * (.045 + e * 3), .32, .028 + h)], [.0026, .002, .0014, .0006], 6, 20))
        for i in range(5): y = -.125 - i * .0435; bits.append(cone(8, (sg * .024, y, -.032), (sg * .034, y - .022, -.064), .0095, .3, nu=10, nv=8, side=(0, 1, .4)))  # the small paddles under the tail
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); legd = np.min([np.where(t > .13, d, 1) - .014 for d, t in (along(p, q) for _, _, q in legs)], 0); leg = (legd < 0) * (ax > .05) * (k.part < .5) * 1.
        claw = ((y > .205) & (ax > .06)) * 1.; arm = ((y > .1) & (ax > .055) & (leg < .5)) * 1.; low = sstep(.15, -.5, n[:, 2] + (fbm(p, 14, 8) - .5) * .6) ; side = sstep(.55, -.15, n[:, 2]); tail = (y < -.1) * (ax < .07) * 1.
        c = mix(np.broadcast_to(hexc('#0c1530'), p.shape), hexc('#1d3261'), fbm(p, 10, 3)); c = over(c, '#2c2440', .5 * sstep(.45, .65, fbm(p, 6, 13))); c = over(c, '#26396f', .5 * tail * fbm(p, 20, 5))
        # Pale spots: small and few on the back, and running together down the sides.
        w = p + (np.stack([fbm(p, 50, i, 2) for i in (1, 2, 3)], 1) - .5) * .014; s1 = cells(w, 95, 3); s2 = cells(w, 60, 9); dots = np.maximum(sstep(.3, .2, s1) * .6 * sstep(.45, .6, fbm(p, 12, 4)), sstep(.3 + .3 * side, .22 + .3 * side, s2) * sstep(.1, .8, side + .5 * (fbm(p, 9, 6) - .5))); c = over(c, '#cdbb86', .85 * dots * (1 - .55 * claw) * (1 - leg))
        c = over(c, '#dcc27a', .9 * low * (1 - leg * .7)); c = over(c, '#3b2a3c', .5 * arm * (1 - low)); c = over(c, '#4a3540', .45 * claw * (1 - low) * sstep(.4, .7, fbm(p, 14, 2))); c = over(c, '#c98d4e', .5 * claw * sstep(.05, -.35, n[:, 2]))
        for sg, path, ins in arms:  # the inner edges of the fingers are pale, and so are the tips
            on = claw * (x * sg > 0); d, t = along(p, ins); o = [path[-3] + V(sg * .018, 0, 0), path[-2] + V(sg * .018, 0, 0), path[-1]]; mid = V(sg * .122, .42, -.045); gap = np.abs((p[:, 0] - (.122 - .012 * sstep(.44, .5, y)) * sg)); c = over(c, '#e2c592', .9 * on * sstep(.36, .385, y) * sstep(.0135, .006, gap) * sstep(.019, .011, np.abs(z + .044))); c = over(c, '#e8d3a8', .85 * on * sstep(.468, .492, y))
        for _, path, _ in arms:
            for q in (path[1], path[2]): c = over(c, '#d3823f', .6 * sstep(.021, .012, np.abs(np.linalg.norm(p - q, axis=1) - .006)) * sstep(.45, .6, fbm(p, 40, 2)) * arm)
        lc = mix(np.broadcast_to(hexc('#153670'), p.shape), hexc('#2b5f9f'), fbm(p, 22, 4)); lc = over(lc, '#0e1c3c', .5 * sstep(.5, .7, fbm(p, 30, 7))); lc = over(lc, '#d8b67a', .7 * sstep(-.116, -.126, z)); knee = np.min([np.min([np.linalg.norm(p - a, axis=1) for a in q[1:4]], 0) for _, _, q in legs], 0); lc = over(lc, '#d6a060', .6 * sstep(.0115, .006, knee)); c = c + (lc - c) * leg[:, None]
        edge = np.stack([(y + .095 + .0435 * i) for i in range(1, 7)], 0); c = over(c, '#c9b583', .55 * tail * sstep(.0022, .0008, np.abs(edge).min(0)) * sstep(-.03, .01, z)); fanc = k.of(3); fc = mix(np.broadcast_to(hexc('#17306e'), p.shape), hexc('#2f62b4'), sstep(.3, .9, k.v)); fc = over(fc, '#0d1736', .5 * sstep(.5, .9, np.cos(k.u * 2 * PI * 5))); fc = over(fc, '#e3cfa6', sstep(.9, .975, k.v)); fc = over(fc, '#d9c08a', .5 * low); c = c + (fc - c) * (fanc * sstep(0, .15, k.v))[:, None]
        eyes, tooth, hair, pad = k.of(5), k.of(6), k.of(7), k.of(8); c = over(c, '#050608', eyes); c = c + (mix(np.broadcast_to(hexc('#c9a05c'), p.shape), hexc('#efe4cc'), sstep(.25, .7, k.u)) - c) * tooth[:, None]; hc = mix(np.broadcast_to(hexc('#8e2415'), p.shape), hexc('#c5482a'), .5 + .5 * np.sin(k.u * 330)); c = c + (hc - c) * hair[:, None]; c = over(c, '#8b7a58', pad)
        pits = cells(p, 210, 5); h = (1 - eyes) * (1 - hair) * (1 - tooth) * (-.0007 * sstep(.24, .08, pits) + .0005 * fbm(p, 130, 3)) + hair * .0003 * np.sin(k.u * 330); r = .36 + .2 * fbm(p, 26, 2) + .1 * low; r = r * (1 - eyes) + .1 * eyes
        return c, h, r

    # It walks on four pairs of legs, one after the other, with its claws held out in front.
    J = Joints()
    for sg, i, q in legs: a = f'{i}{sg}'; J.add('hip' + a, q[0], (0, 0, 1), amp=.17, phase=i * 1.7 + (PI if sg > 0 else 0)); J.add('knee' + a, q[2], (0, 1, 0), 'hip' + a, amp=sg * .16, phase=i * 1.7 + (PI if sg > 0 else 0) + PI / 2)
    for sg, path, ins in arms: J.add(f'arm{sg}', path[0], (0, 0, 1), amp=.05, phase=.6 * sg, freq=.5); J.add(f'nip{sg}', ins[0], (0, 0, 1), f'arm{sg}', amp=sg * .05, bias=-sg * .02, freq=.5, phase=1 + sg)
    for sg, path in feel: J.add(f'feel{sg}', path[0], (0, .3, 1), amp=.1, phase=1.4 * sg, freq=.5); J.add(f'tip{sg}', path[2], (0, .3, 1), f'feel{sg}', amp=.14, phase=1.4 * sg - .9, freq=.5)
    J.add('tail', (0, -.1, 0), (1, 0, 0), amp=.035, freq=.5); J.add('fan', (0, -.35, -.02), (1, 0, 0), 'tail', amp=.07, freq=.5, phase=-.7)
    def moves(p):
        out = J.weigh(-p[:, 1], [(.1, .2, 'tail'), (.31, .38, 'fan')]); out[np.abs(p[:, 0]) > .125] = 0; best = np.full(len(p), .019)
        for sg, i, q in legs: d, t = along(p, q); on = (d < best) & (t > .1); w = J.weigh(t, [(.1, .22, f'hip{i}{sg}'), (.47, .55, f'knee{i}{sg}')]); out[on] = w[on]; best[on] = d[on]
        for sg, path, ins in arms:
            d, t = along(p, path); on = (d < .065) & (p[:, 0] * sg > .052) & (p[:, 1] > .11) & (p[:, 1] > .2 * (p[:, 2] < -.06)) & (best > .0189); w = J.weigh(t, [(.03, .14, f'arm{sg}')]); out[on] = w[on]
            d2, _ = along(p, ins); o = [V(sg * .165, .35, -.042), V(sg * .16, .42, -.045), V(sg * .132, .472, -.047), V(sg * .108, .497, -.047)]; d3, _ = along(p, o); on = (d2 < .03) & (d2 < d3 * (.92 if sg > 0 else .86)) & (p[:, 1] > .335); w = J.weigh(p[:, 1], [(-.5, -.4, f'arm{sg}'), (.335, .36, f'nip{sg}')]); out[on] = w[on]
        for sg, path in feel: d, t = along(p, np.stack([curve([(a / 5, v[c]) for a, v in enumerate(path)], np.linspace(0, 1, 30)) for c in range(3)], -1)); on = (d < .008) & (p[:, 1] * 1. < .3) & ((p[:, 2] > .01) | (np.abs(p[:, 0]) > .2)) & (best > .0189); w = J.weigh(t, [(.0, .05, f'feel{sg}'), (.22, .4, f'tip{sg}')]); out[on] = w[on]
        return out
    fine = lambda p: np.maximum(.55 * ((p[:, 1] > .2) & (np.abs(p[:, 0]) > .06)), .6 * (np.hypot(p[:, 0], p[:, 1] - .19) < .05)); lines = [np.stack([curve([(a / 5, v[c]) for a, v in enumerate(path)], np.linspace(0, 1, 30)) for c in range(3)], -1) for _, path in feel]; rough = fine; fine = lambda p: np.maximum(rough(p), .85 * (np.min([along(p, q)[0] for q in lines], 0) < .009))
    return finish(name, high, paint, .45, .55, rig=(J, moves), detail=fine)


# --- Sloane's viperfish -------------------------------------------------------------------------------
@sculpted('sloanes-viperfish')
def _(name):
    # Chauliodus sloani: a thin dark fish with fangs too long to fit in its mouth, a back fin just behind the head whose first
    # ray is very long, a tiny fatty fin near the forked tail, rows of six-sided scales and lines of light organs along the belly.
    y0, L = .4, .845
    W = [(0, .016), (.06, .0215), (.2, .0225), (.5, .0195), (.8, .0115), (.95, .006), (1, .005)]; U = [(0, .03), (.06, .035), (.2, .036), (.5, .031), (.8, .0185), (.95, .0115), (1, .012)]; D = [(0, .028), (.06, .036), (.2, .037), (.5, .032), (.8, .0195), (.95, .0115), (1, .012)]; C = [(0, -.004), (.2, 0), (1, .004)]
    at = lambda t, y: curve(t, np.clip((y0 - y) / L, 0, 1)); m = Clay((-.05, -.47, -.1), (.05, .53, .07), .00125); m.loft((y0, y0 - L), W, U, D, C, 2.0)
    m.ball((0, .408, .01), (.0215, .05, .029), .012); m.limb([(0, .43, .017), (0, .45, .0185), (0, .466, .017)], [.017, .0115, .007], .01)  # the skull and the short snout
    m.ball((0, .44, -.022), (.0125, .05, .019), .006, ('X', -14), cut=True)  # the open mouth
    m.limb([(.007, .463, .0125), (.0135, .44, .003), (.018, .415, -.016), (.0195, .395, -.036)], [.0042, .0044, .0046, .005], .004, mirror=True)  # the upper jaws
    m.ball((.0125, .385, -.004), (.011, .032, .034), .01, mirror=True)
    jaw = [(.0185, .393, -.039), (.0165, .43, -.053), (.0105, .47, -.056), (.0035, .5, -.05)]; m.limb(jaw, [.0052, .0048, .0044, .0042], .005, (1, 1, 2.1), mirror=True); m.ball((0, .499, -.0505), (.006, .006, .0065), .005)
    m.sheet(0, [(0, (-.0185, .37, -.045), (.0185, .37, -.045), .004), (.5, (-.0165, .44, -.06), (.0165, .44, -.06), .003), (1, (-.0045, .497, -.056), (.0045, .497, -.056), .003)], .006, 0, .1, shape=.1)
    body = m.mesh(name, 1)
    EYE = (.424, .0165); ex = skin(body, *EYE, .003); bits = [body]
    gill = lambda p: np.abs(np.hypot((p[:, 1] - .402) / .8, (p[:, 2] + .002) / 1.05) - .05) + (p[:, 1] > .395) * 1.
    def honey(p):
        """Six-sided scales in five rows on each side: how far from the edge, how far from the middle, and which row."""
        h = np.where(p[:, 2] > at(C, p[:, 1]), at(U, p[:, 1]), at(D, p[:, 1])); a = np.arctan2((p[:, 2] - at(C, p[:, 1])) / h, np.abs(p[:, 0]) / at(W, p[:, 1])); t = (a + .95) / .5; s = p[:, 1] / .0185; f1 = np.full(len(p), 9.); f2 = f1.copy(); row = np.zeros(len(p))
        for dt in (-1, 0, 1):
            r = np.round(t) + dt; off = (r % 2) * .5
            for ds in (-1, 0, 1): c = np.round(s - off) + ds + off; d = np.hypot((s - c), (t - r) * .87); new = d < f1; f2 = np.where(new, f1, np.minimum(f2, d)); row = np.where(new, r, row); f1 = np.where(new, d, f1)
        return f2 - f1, f1, row, a
    onb = lambda p: sstep(.365, .35, p[:, 1]) * sstep(-.44, -.42, p[:, 1])
    def shape(p, n, o): e, d, row, a = honey(p); return onb(p) * (row > -.5) * .0009 * sstep(0, .25, e) - .0016 * np.exp(-(gill(p) / .0012)**2)
    push(body, shape)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0058), *EYE), (.0085, .0135, .0135), turn=sg * 10))
        # Fangs: in the upper jaw the second is the longest, and those at the front of the lower jaw reach up past the eye.
        for (a, b, r, bend) in (((.0062, .466, .012), (.0085, .474, -.022), .0019, (0, .0035, 0)), ((.0095, .455, .009), (.0125, .457, -.036), .0021, (0, .004, 0)), ((.014, .438, .002), (.0155, .438, -.02), .0015, (0, .002, 0)), ((.0162, .424, -.008), (.0172, .423, -.024), .0012, (0, .001, 0)),
                                ((.0042, .5, -.048), (.0095, .492, .031), .0022, (0, -.008, 0)), ((.0062, .488, -.0505), (.0115, .482, -.006), .0018, (0, -.005, 0)), ((.0095, .473, -.0515), (.0135, .468, -.02), .0014, (0, -.003, 0)), ((.0125, .457, -.0515), (.0152, .452, -.029), .0012, (0, -.002, 0)), ((.0145, .442, -.051), (.0162, .438, -.034), .001, (0, -.001, 0))):
            bits.append(cone(6, V(*a) * [sg, 1, 1], V(*b) * [sg, 1, 1], r, bend=bend, nu=8, nv=12))
        for i in range(7): y = .408 + i * .0075; z = np.interp(y, [.395, .415, .44, .463], [-.036, -.016, .003, .0125]) - .004; bits.append(cone(6, (sg * np.interp(y, [.395, .44, .463], [.0185, .0135, .007]), y, z), (sg * np.interp(y, [.395, .44, .463], [.0185, .0135, .007]), y - .001, z - .0065), .0007, nu=5, nv=4))
        # Front and belly fins.
        for (a, d, l, n_) in ((V(sg * .0195, .335, -.022), V(sg * .5, -.75, -.5), .075, 6), (V(sg * .012, .085, -.033), V(sg * .3, -.7, -.75), .09, 6)):
            d = d / np.linalg.norm(d); w = np.cross(d, V(sg, 0, 0)); w /= np.linalg.norm(w)
            bits += blade('fin', 3, [(0, a + w * .004, a - w * .004, .0016), (.5, a + d * l * .5 + w * .013, a + d * l * .5 - w * .011, .0009), (1, a + d * l + w * .017, a + d * l * .88 - w * .013, .0006)], nu=26, nv=22, sharp=.1, ripple=lambda c, v: .0006 * np.cos(c * 2 * PI * 5), tip=.12)
    ray = [V(0, .292, .03), V(.002, .283, .085), V(.004, .245, .14), V(.006, .18, .178), V(.004, .1, .19), V(0, .03, .182)]; bits.append(tube(7, ray, [.0022, .0017, .0013, .001, .0007, .0004], 7, 44)); bits.append(orb(8, (0., .03, .182), (.0028, .0042, .0028), 12, 8))
    thin = lambda f: (lambda c, v: .0007 * np.cos(c * 2 * PI * f))
    bits += blade('back', 3, [(0, V(0, .29, .028), V(0, .248, .028), .0018), (.5, V(0, .272, .075), V(0, .225, .055), .0009), (1, V(0, .244, .11), V(0, .2, .07), .0005)], nu=30, nv=24, sharp=.1, ripple=thin(6), tip=.1)
    bits += blade('fat', 3, [(0, V(0, -.345, .016), V(0, -.375, .013), .002), (1, V(0, -.375, .037), V(0, -.388, .031), .0008)], nu=18, nv=12, sharp=.2, tip=.5); bits += blade('under', 3, [(0, V(0, -.335, -.012), V(0, -.392, -.008), .0018), (1, V(0, -.37, -.046), V(0, -.41, -.026), .0006)], nu=30, nv=18, sharp=.1, ripple=thin(7), tip=.15)
    for s in (1, -1): bits += blade('tail', 3, [(0, V(0, -.428, .004 + s * .012), V(0, -.436, .004 - s * .001), .0035), (.5, V(0, -.462, .004 + s * .027), V(0, -.458, .004 + s * .006), .0011), (1, V(0, -.5, .004 + s * .043), V(0, -.49, .004 + s * .031), .0005)], nu=28, nv=24, sharp=.1, ripple=thin(5), tip=.15)
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); sym = np.stack([ax, y, z], 1); fin, eyes, fang, long, bulb = (k.of(i) for i in (3, 5, 6, 7, 8)); skin_ = k.of(0); e, d, row, a = honey(p); on = onb(p); up = sstep(-.9, .6, a)
        c = mix(np.broadcast_to(hexc('#131219'), p.shape), hexc('#241f2b'), fbm(p, 16, 3)); plate_ = on * (row > -.5) * sstep(.05, .28, e); sheen = mix(hexc('#3f4a63') * np.ones_like(p), hexc('#8796b4'), fbm(p * [1, .6, 1], 18, 6)); sheen = over(sheen, '#9a8fae', .45 * sstep(.5, .7, fbm(p, 24, 12))); c = c + (sheen - c) * (plate_ * (.35 + .55 * sstep(.95, .1, np.abs(a - .15)) ) * (.65 + .35 * sstep(.6, .1, d)))[:, None]; c = over(c, '#100f15', .7 * on * sstep(.7, 1.2, a))
        # Two lines of light organs on each side, and tiny ones between the scales.
        for lane, gap, r in ((-1.18, .0155, .0027), (-.83, .0185, .0021)):
            yy = ((y / gap + .5) % 1 - .5) * gap; h = at(D, y); off = (a - lane) * (h * .75); dd = np.hypot(yy, off); m_ = skin_ * sstep(-.42, -.4, y) * (y < (.39 if lane < -1 else .34)); c = over(c, '#3b4560', .8 * m_ * sstep(r * 1.9, r * 1.2, dd)); c = over(c, '#e6f3ff', m_ * sstep(r, r * .6, dd))
        s2 = cells(p, 150, 9); c = over(c, '#a9c4e0', .7 * on * sstep(.12, .07, s2)); head = sstep(.352, .372, y) * skin_; c = over(c, '#4b5568', .55 * head * sstep(.35, .7, fbm(p, 26, 2))); cheek = sstep(1.1, .75, np.linalg.norm((sym - [.021, .387, -.006]) / [.02, .022, .032], axis=1)); c = over(c, '#8fa3bd', .75 * cheek); c = over(c, '#1a141c', skin_ * sstep(.0022, .0007, gill(p)))
        mouthy = head * sstep(.009, .004, ax) * (y > .41) * sstep(.006, -.004, z) * (z > -.056); c = over(c, '#3b151c', .85 * mouthy); c = over(c, '#8a6c74', .5 * head * sstep(.41, .48, y) * sstep(-.03, -.045, z)); c = over(c, '#ff7fb0', sstep(.0036, .0022, np.linalg.norm((sym - [.0205, .409, -.004]) / [3, 1, 1], axis=1)) * skin_)
        ec = mix(np.broadcast_to(hexc('#05060a'), p.shape), hexc('#a9d3ea'), sstep(.24, .27, k.u)); ec = over(ec, '#3e5f86', sstep(.33, .37, k.u)); ec = over(ec, '#15151d', sstep(.42, .47, k.u)); c = c + (ec - c) * eyes[:, None]
        rib = np.cos(k.u * 2 * PI * 6) * .5 + .5; fc = mix(np.broadcast_to(hexc('#6c6d78'), p.shape), hexc('#b9bcc6'), rib); fc = over(fc, '#2b2833', .8 * sstep(.25, 0, k.v)); c = c + (fc - c) * fin[:, None]; tc = mix(np.broadcast_to(hexc('#b3bcc4'), p.shape), hexc('#eef4f6'), sstep(0, .4, k.u)); c = c + (tc - c) * fang[:, None]; c = over(c, '#3a3541', long); c = over(c, '#dff0ff', bulb)
        h = skin_ * .0003 * fbm(p, 200, 3) + fin * rib * .0003; r = .34 + .25 * fbm(p, 30, 2) - .1 * plate_; r = r * (1 - eyes) + .06 * eyes; r = r * (1 - fang) + .12 * fang
        return c, h, r

    fine = lambda p: np.maximum(.9 * sstep(.37, .4, p[:, 1]), .6 * (p[:, 2] > .05) + .5 * (p[:, 1] < -.43))
    return finish(name, high, paint, .4, .45, detail=fine)


# --- blue-footed booby --------------------------------------------------------------------------------
@sculpted('blue-footed-booby')
def _(name):
    # Sula nebouxii in flight: bright blue webbed feet, a pale brown head with white streaks, yellow eyes that look forwards past
    # a long pointed bill with no open nostrils, long pointed brown wings, a white belly and a long wedge of a tail.
    y0, L = .385, .7
    W = [(0, .016), (.04, .032), (.1, .041), (.18, .039), (.26, .039), (.38, .058), (.52, .082), (.66, .077), (.8, .052), (.92, .029), (1, .016)]; U = [(0, .016), (.04, .032), (.1, .042), (.18, .039), (.26, .037), (.38, .05), (.52, .064), (.66, .059), (.8, .042), (.92, .025), (1, .012)]
    D = [(0, .018), (.04, .032), (.1, .039), (.18, .039), (.26, .043), (.38, .062), (.52, .082), (.66, .078), (.8, .051), (.92, .027), (1, .012)]; C = [(0, .012), (.1, .016), (.26, .012), (.5, 0), (1, .012)]
    m = Clay((-.11, -.47, -.12), (.11, .53, .1), .0017); m.loft((y0, y0 - L), W, U, D, C, 2.0)
    m.limb([(0, .355, .01), (0, .4, .0075), (0, .455, .002), (0, .499, -.0065)], [.0265, .0168, .0098, .0022], .01, (.82, 1, 1.05))
    m.ball((.0265, .366, .021), (.008, .014, .009), .008, mirror=True)
    for sg in (1, -1): m.limb([(sg * .03, -.17, -.05), (sg * .033, -.235, -.062), (sg * .035, -.3, -.066)], [.02, .0095, .0068], .012)
    m.sheet(2, [(0, (.041, -.29, -.066), (.029, -.29, -.066), .0062), (.3, (.05, -.325, -.07), (.021, -.325, -.07), .0044), (1, (.078, -.415, -.076), (.005, -.425, -.076), .0026)], .006, 4, .45, .16, .05, mirror=True, shape=.25)
    body = m.mesh(name)
    lead = [(0, (.045, .15, .028), (.045, -.07, .018), .019), (.3, (.19, .17, .046), (.19, .012, .034), .0135), (.62, (.36, .215, .05), (.36, .085, .041), .0092), (.86, (.48, .182, .044), (.47, .105, .038), .0055), (1, (.545, .142, .04), (.535, .11, .037), .0025)]
    fuse(body, blade('wing', 1, lead, nu=56, nv=70, sharp=.5, mirror=True), .03, 24)
    gape = lambda p: np.abs(p[:, 2] - np.interp(p[:, 1], [.34, .37, .42, .46, .5], [-.002, -.0005, .0, -.003, -.0085])) + (p[:, 1] < .352) * 1.
    push(body, lambda p, n, o: np.where(o[:, 0] < .5, -.0018 * np.exp(-(gape(p) / .0011)**2) + .0035 * sstep(.37, .345, p[:, 1]) * sstep(.16, .26, p[:, 1]) * .5 * (fbm(p * [1, .3, 1], 220, 3, 2) - .5), 0))
    EYE = (.3715, .0175); ex = skin(body, *EYE, .003); bits = [body]; g = np.random.default_rng(6)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0042), *EYE), (.0088, .0092, .0092), turn=sg * 26))
        def quill(part, a, b, w, z=0., h=.0013, n_=20):
            a, b = V(*a), V(*b); d = (b - a) / np.linalg.norm(b - a); s = V(d[1], -d[0], 0); q = lambda t, k: (a + (b - a) * t + s * w * k + V(0, 0, .012 * math.sin(t * PI) + z)) * [sg, 1, 1]; return blade('quill', part, [(0, q(0, .5), q(0, -.5), h), (.3, q(.3, .9), q(.3, -1), h), (.75, q(.75, .7), q(.75, -.95), h * .8), (1, q(1, .45), q(1, -.65), h * .5)], nu=12, nv=n_, sharp=.1, tip=.22)
        for i in range(10):  # the long feathers of the hand
            f = i / 9; bits += quill(3, (.52 - .14 * f, .15 + .02 * f, .038 - .0012 * i), (.925 - .5 * f**.9, -.035 - .026 * f**2 + .024 * math.sin(f * PI), .03 - .0008 * i), .0145 + .007 * f)
        for i in range(1):  # the shorter ones of the arm lie so close that they are one sheet with a wavy edge
            edge_ = []
            for j in range(53): v = j / 52; bump = .011 * abs(math.sin(v * PI * 13))**.7; X = .05 + .385 * v; edge_.append((v, (sg * X, np.interp(X, [.05, .2, .37, .44], [.04, .07, .14, .15]), np.interp(X, [.05, .37, .44], [.021, .039, .038])), (sg * X, np.interp(X, [.05, .25, .44], [-.07, -.066, -.048]) - bump, np.interp(X, [.05, .44], [.01, .019])), .0022))
            bits += blade('arm', 7, edge_, nu=26, nv=160, sharp=.2, tip=.02)
    for i in range(6):  # the tail is a wedge with the longest feathers in the middle
        for sg in (1, -1):
            a, b = V(sg * .004 * i, -.265, .014 - .001 * i), V(sg * (.004 + .0145 * i), -.5 + .0165 * i, .006 - .0016 * i); d = (b - a) / np.linalg.norm(b - a); s = V(d[1], -d[0], 0) * .0105; bits += blade('tail', 4, [(0, a + s * .5, a - s * .5, .0015), (.5, a + (b - a) * .5 + s, a + (b - a) * .5 - s, .0012), (.85, a + (b - a) * .85 + s * .7, a + (b - a) * .85 - s * .7, .001), (1, b + s * .15, b - s * .15, .0006)], nu=12, nv=20, sharp=.1, tip=.1)
    for sg in (1, -1):
        for i in range(4): x = np.interp(i, [0, 3], [.0765, .008]); y = -.418 - .004 * i; bits.append(cone(6, (sg * x, y, -.0755), (sg * (x + .0015), y - .011, -.0785), .0017, nu=6, nv=4))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); sym = np.stack([ax, y, z], 1); wing, foot, quill_, tail, eyes, nail = (k.of(i) for i in range(1, 7)); up = sstep(-.15, .35, n[:, 2] + (fbm(p, 30, 2) - .5) * .5)
        white = mix(np.broadcast_to(hexc('#e9e5dc'), p.shape), hexc('#f6f3ec'), fbm(p, 18, 3)); brown = mix(np.broadcast_to(hexc('#33241a'), p.shape), hexc('#553d2b'), fbm(p * [1, .5, 1], 34, 5)); c = white.copy()
        # Small feathers of the back, each with a pale edge.
        e, hh = scales(p * [1, .5, .6], .0088, 3, .6, (k.part < 1.5) & (y < .22)); edge = sstep(.22, .06, e); back = sstep(.15, .09, y + (fbm(p, 26, 6) - .5) * .09) * up * (1 - foot); c = c + (brown - c) * back[:, None]; c = over(c, '#8f7a63', .5 * back * sstep(.3, 0, e) * (.2 + .6 * hh) * sstep(.3, .6, fbm(p, 20, 14))); c = over(c, '#efeadd', .7 * back * sstep(.035, .01, ax) * sstep(-.13, -.19, y))
        # The head and neck: pale brown with white streaks that get wider towards the breast.
        streak = fbm(sym * [1, .2, 1], 380, 8, 2); nk = sstep(.14, .25, y + (fbm(p, 20, 9) - .5) * .05 + .1 * (n[:, 2] * .35)) * (1 - wing); hc = mix(np.broadcast_to(hexc('#a98a69'), p.shape), hexc('#8a6a4d'), sstep(.27, .35, y)); hc = over(hc, '#f1e9da', .9 * sstep(.5 - .1 * sstep(.34, .2, y), .64, streak)); c = c + (hc - c) * (nk * sstep(.385, .372, y))[:, None]; c = over(c, '#f0ebe0', .65 * np.exp(-((y - .2) / .025)**2) * sstep(.3, .8, n[:, 2]) * sstep(.05, .02, ax))
        w = brown.copy(); w = over(w, '#7d6752', .4 * sstep(.3, 0, e) * (.2 + .6 * hh)); below = sstep(.1, -.3, n[:, 2]); w = over(w, '#d8d0c2', .8 * below * sstep(.24, .1, ax)); w = over(w, '#6d5a48', .5 * below); c = c + (w - c) * (wing * sstep(.05, .085, ax))[:, None]
        shaft = sstep(.1, .04, np.abs(k.u - .4)); q = mix(np.broadcast_to(hexc('#241a14'), p.shape), hexc('#46352a'), fbm(p * [.6, 1, 1], 60, 4)); q = over(q, '#8a7763', .5 * shaft); q = over(q, '#6f5b49', .6 * sstep(.1, .02, k.u) + .5 * sstep(.95, 1, k.v)); q = over(q, '#8c7a69', .5 * below); c = c + (q - c) * quill_[:, None]
        fl = k.v * 13; mid = np.abs(fl % 1 - .5); q = mix(np.broadcast_to(hexc('#2c2018'), p.shape), hexc('#4b392c'), fbm(p * [1, .5, 1], 60, 4)); q = over(q, '#8a7763', .45 * sstep(.07, .03, mid)); q = over(q, '#171009', .7 * sstep(.43, .49, mid)); q = over(q, '#84705c', .6 * sstep(.9, .98, k.u)); q = over(q, '#8c7a69', .5 * below); c = c + (q - c) * k.of(7)[:, None]
        t = mix(np.broadcast_to(hexc('#4b3a2d'), p.shape), hexc('#6b5644'), fbm(p, 50, 2)); t = over(t, '#ece5d8', .9 * sstep(.022, .008, ax)); t = over(t, '#8a7763', .5 * shaft); c = c + (t - c) * tail[:, None]
        # Bare skin: the bill, the face round it, and the feet.
        bill = sstep(.383, .397, y + .25 * ax); face = np.maximum(bill, sstep(1.1, .9, np.linalg.norm((sym - [.02, .374, .008]) / [.02, .019, .0165], axis=1))) * k.of(0); bc = mix(np.broadcast_to(hexc('#4a5a6e'), p.shape), hexc('#8394a8'), sstep(.38, .45, y) * (.5 + .5 * fbm(p * [1, .15, 1], 160, 5))); bc = over(bc, '#3b4452', .6 * sstep(.47, .5, y)); bc = over(bc, '#333c49', .5 * sstep(.395, .375, y)); c = c + (bc - c) * face[:, None]; c = over(c, '#1b2028', k.of(0) * .9 * sstep(.0014, .0005, gape(p)) * (y > .36))
        ring = np.linalg.norm((sym - [ex, *EYE]), axis=1); c = over(c, '#2a323d', .8 * sstep(.0125, .0095, ring) * k.of(0)); ec = mix(np.broadcast_to(hexc('#060606'), p.shape), hexc('#e8d66a'), sstep(.17, .2, k.u)); ec = over(ec, '#8fa04e', .35 * sstep(.3, .36, k.u)); ec = over(ec, '#14181d', sstep(.37, .42, k.u)); c = c + (ec - c) * eyes[:, None]
        leg = np.maximum(foot, sstep(-.215, -.24, y) * (z < -.045) * k.of(0)); rib = .5 + .5 * np.cos((k.u * 4 - .5) * 2 * PI); fc = mix(np.broadcast_to(hexc('#1f97c4'), p.shape), hexc('#4fc3dc'), fbm(p, 45, 2)); fc = over(fc, '#1877a6', .55 * sstep(.6, .15, rib) * foot); fc = over(fc, '#157099', .4 * sstep(.3, .15, cells(p, 190, 5))); c = c + (fc - c) * leg[:, None]; c = over(c, '#2b3138', nail)
        down = (1 - face) * (1 - leg) * (1 - eyes); h = down * (np.maximum(wing, back) * .0003 * sstep(0, .4, e) + .0005 * streak * nk) + quill_ * .0004 * shaft + leg * .0003 * cells(p, 190, 5); r = .68 - .3 * face - .22 * leg; r = r * (1 - eyes) + .06 * eyes
        return c, h, r

    # Slow beats: the arm leads, and the hand follows.
    J = Joints()
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('arm' + s, (sg * .06, .05, .025), (0, 1, 0), amp=-sg * .42, bias=-sg * .1, rest=-sg * .08); J.add('hand' + s, (sg * .37, .15, .04), (.12 * sg, 1, 0), 'arm' + s, amp=-sg * .36, phase=-1.05, bias=sg * .1, rest=sg * .06)
    J.add('tail', (0, -.27, .012), (1, 0, 0), amp=.05, phase=1)
    def moves(p):
        out = J.weigh(-p[:, 1], [(.25, .33, 'tail')]); out[(p[:, 2] < -.045)] = 0
        for sg, s in ((1, 'r'), (-1, 'l')): on = (p[:, 0] * sg > .055) & (p[:, 1] > -.16); w = J.weigh(p[:, 0] * sg, [(.05, .13, 'arm' + s), (.32, .44, 'hand' + s)]); out[on] = w[on]
        return out
    fine = lambda p: np.maximum(.9 * sstep(.33, .36, p[:, 1]), .8 * ((p[:, 2] < -.055) & (p[:, 1] < -.25)))
    return finish(name, high, paint, .6, .45, rig=(J, moves), detail=fine)


# --- giant Pacific octopus ----------------------------------------------------------------------------
@sculpted('giant-pacific-octopus')
def _(name):
    # Enteroctopus dofleini on the seabed: a big loose body, thick arms joined by a deep web, two rows of suckers that get
    # smaller along each arm, folds and soft spikes all over red-brown skin, and eyes whose pupils lie flat. It is laid out as
    # the day octopus in species.py is, so that it crawls and jets in the same way.
    R = np.random.default_rng(11); m = Clay((-.72, -.74, -.01), (.72, .74, .31), .0036); smooth = lambda pts, n: np.stack([curve(list(zip(np.linspace(0, 1, len(pts)), np.array(pts)[:, i])), np.linspace(0, 1, n)) for i in range(3)], -1)
    path = smooth([(0, .37, .15), (0, .32, .17), (0, .24, .184), (0, .165, .176), (0, .1, .15), (0, .045, .105), (0, 0, .07)], 34); m.rope(4, path, curve([(0, .034), (.1, .072), (.28, .1), (.45, .092), (.6, .064), (.72, .06), (.86, .066), (1, .066)], np.linspace(0, 1, 34)), .03)
    eyes = []
    for sg in (1, -1): m.ball((sg * .032, .098, .187), (.033, .037, .034), .03); m.ball((sg * .05, .101, .197), (.021, .027, .024), .016); eyes.append((sg * .0565, .101, .2)); m.limb([(sg * .05, .18, .13), (sg * .068, .125, .112), (sg * .075, .1, .104)], [.021, .016, .0125], .014)
    ways = [15, 56, 101, 147]; arms = []
    for i, w in enumerate(ways + [-a for a in ways]):
        w = math.radians(w + R.uniform(-11, 11)); long = R.uniform(.63, .7); n = 90; ds = long / (n - 1); hand = (1, -1, 1, 1, 1, 1, -1, -1)[i]; bend = R.uniform(.35, .7) * hand; curl = R.uniform(6.5, 13.5) * hand; p = V(math.sin(w) * .035, -math.cos(w) * .035, .056); P = [p]
        for k in range(1, n): t = k / (n - 1); turn = w + bend * math.sin(t * 5.0) * .85 + curl * max(0, t - .58)**1.5 * 1.9; p = p + V(math.sin(turn), -math.cos(turn), 0) * ds; rr = np.interp(t, [0, .18, .45, .75, 1], [.05, .041, .027, .0125, .0044]); p[2] = rr * .86 + .034 * (1 - sstep(0, .25, t)) + .008 * math.sin(t * 9 + i) * sstep(.3, .5, t) + .045 * sstep(.82, 1, t); P.append(p.copy())
        P = np.array(P); r = curve([(0, .05), (.18, .041), (.45, .027), (.75, .0125), (1, .0044)], np.linspace(0, 1, n)); arms.append((P, r)); m.rope(1, P, r, .02)
    order = sorted(range(8), key=lambda i: math.atan2(arms[i][0][14][0], -arms[i][0][14][1]))
    for j in range(8):  # the web, which is deep near the mouth and curves back between the arms
        A, B = arms[order[j]][0], arms[order[(j + 1) % 8]][0]; ks = np.linspace(1, 37, 10).astype(int); m.sheet(2, [(x / 9, A[k] - V(0, 0, .006), B[k] - V(0, 0, .006), .0062) for x, k in enumerate(ks)], .016, 0, .1, 0, .04, shape=.05, hollow=.5)
    body = m.mesh(name, 2)
    allp = np.concatenate([a[0] for a in arms]); allr = np.concatenate([a[1] for a in arms]); allt = np.tile(np.linspace(0, 1, 90), 8); tang = np.concatenate([np.gradient(a[0], axis=0) for a in arms]); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    from mathutils.kdtree import KDTree
    tree = KDTree(len(allp)); [tree.insert(q, i) for i, q in enumerate(allp)]; tree.balance(); seen = {}
    def arm_at(p):
        key = (len(p), float(np.abs(p[::997]).sum()))
        if key not in seen:
            f = np.array([(i, d) for _, i, d in (tree.find(q) for q in p.astype(float))]); i = f[:, 0].astype(int); off = p - allp[i]; T = tang[i]; side = np.stack([T[:, 1], -T[:, 0]], -1); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; seen[key] = (np.clip(allt[i] + (off * T).sum(1) / .66, 0, 1), (off[:, :2] * side).sum(1) / allr[i], off[:, 2] / allr[i], f[:, 1] / allr[i], allr[i])
        return seen[key]
    # Suckers lie in two rows. They are as wide as half the arm, so they get smaller towards the tip.
    tt = np.linspace(0, 1, 4000); step = 1 / (np.interp(tt, [0, .18, .45, .75, 1], [.05, .041, .027, .0125, .0044]) * .95 / .66); turns = np.concatenate([[0], np.cumsum(step[1:] * np.diff(tt))])
    def suckers(p, n):
        t, x, z, d, r = arm_at(p); row = np.where(x > 0, 0, .5); f = (np.interp(t, tt, turns) + row) % 1 - .5; q = np.hypot(f * 2.1, (np.abs(x) - .41) * 2.3); on = (n[:, 2] < .05) & (d < 1.35) & (t > .05); return np.where(on, np.exp(-((q - .66) / .19)**2) - .9 * np.exp(-(q / .36)**2), 0), np.where(on, 1 - sstep(.84, 1, q), 0), r
    def folds(p, n, o):
        rim, _, r = suckers(p, n); bag = np.maximum((np.abs(o[:, 0] - 4) < .5) * 1., 0); top = sstep(-.2, .3, n[:, 2]); ridge = 1 - np.abs(2 * fbm(p * [1, .55, 1], 24, 3, 3) - 1); ridge2 = 1 - np.abs(2 * fbm(p, 46, 9, 2) - 1); spike = sstep(.34, .05, cells(p + .01 * (np.stack([noise(p, 30, i) for i in (1, 2, 3)], 1) - .5), 21, 4)); eye = np.min([np.linalg.norm(p - V(*e), axis=1) for e in eyes], 0); calm = sstep(.018, .036, eye)
        return calm * (bag * (.02 * (ridge**4 - .45) + .014 * spike * sstep(-.5, .3, n[:, 2]) + .006 * ridge2**4) + (1 - bag) * (top * .0055 * (ridge2**3 - .4) + .004 * top * sstep(.3, .08, cells(p, 34, 7)))) + rim * .12 * r
    push(body, folds); relax(body, np.ones(len(body.data.vertices)), 1, .4); bits = [body]
    for sg in (1, -1):
        bits.append(orb(5, (sg * .0625, .101, .2015), (.0125, .0165, .0155), turn=sg * 8))
        for a, l, r in (((.05, .112, .215), (.01, .008, .036), .0085), ((.036, .132, .212), (.006, .012, .024), .007), ((.058, .078, .206), (.012, -.008, .016), .006)): bits.append(cone(6, V(*a) * [sg, 1, 1], (V(*a) + V(*l)) * [sg, 1, 1], r, bend=(0, .004, 0), nu=10, nv=8))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; t, ax_, zz, d, r = arm_at(p); rim, cup, _ = suckers(p, n); eyes_, horn = k.of(5), k.of(6); bag = k.of(4); web = k.of(2)
        n1, n2 = fbm(p, 9, 2), fbm(p, 40, 5); c = mix(np.broadcast_to(hexc('#6e2415'), p.shape), hexc('#9c3f25'), sstep(.3, .7, n1)); c = over(c, '#c4714a', .6 * sstep(.55, .78, fbm(p, 15, 8))); e, h1 = scales(p, .0135, 4, .8); c = over(c, '#3d120c', .55 * sstep(.16, .03, e)); c = over(c, '#d08a63', .3 * h1 * sstep(.2, .5, e)); c = c * (.66 + .4 * n2)[:, None]
        # The folds are darker inside and paler on their crests.
        ridge = 1 - np.abs(2 * fbm(p * [1, .55, 1], 24, 3, 3) - 1); c = over(c, '#d9977a', .4 * bag * sstep(.86, .97, ridge)); c = over(c, '#3a110c', .5 * bag * sstep(.6, .35, ridge)); low = np.where((d < 1.25) & (t > .12), sstep(-.1, -.42, zz + .25 * (fbm(p, 30, 21) - .5)), sstep(.1, -.45, n[:, 2])) * (1 - bag) * (1 - eyes_) * (z < .085) * sstep(.05, .09, t + (z < .03)); c = over(c, '#dcb3a2', .85 * low); c = over(c, '#b5604a', .45 * low * web * sstep(.45, .65, n1)); c = over(c, '#ead0c2', .5 * low * (t < .05))
        c = over(c, '#f3e1d5', .9 * cup); c = over(c, '#a8665a', .75 * cup * np.clip(-rim * 1.3, 0, 1)); c = over(c, '#cf8a78', .45 * cup * np.exp(-((rim - .35) / .2)**2)); c = over(c, '#b9735a', .5 * bag * sstep(-.3, -.8, n[:, 2]))
        eye = np.min([np.linalg.norm(p - V(*q), axis=1) for q in eyes], 0); c = over(c, '#d8b49d', .6 * sstep(.03, .021, eye) * (1 - horn)); c = over(c, '#3a130d', .75 * sstep(.0215, .0175, eye) * (1 - eyes_)); c = over(c, '#b96545', .4 * horn)
        for sg in (1, -1): c = over(c, '#1b0a08', sstep(.013, .008, np.linalg.norm(p - V(sg * .0765, .096, .1025), axis=1)))
        across, upward = (y - .101) / .0165, (z - .2015) / .0155; ec = mix(np.broadcast_to(hexc('#d9c9a6'), p.shape), hexc('#8f7350'), sstep(.35, .75, np.hypot(across, upward))); ec = over(ec, '#f4ecd9', .6 * sstep(.25, .1, np.abs(np.hypot(across * .55, upward) - .28))); ec = over(ec, '#0a0808', sstep(.17, .12, np.abs(upward + .03)) * sstep(.62, .52, np.abs(across))); ec = over(ec, '#3a1a12', sstep(.8, .92, np.hypot(across, upward))); c = c + (ec - c) * eyes_[:, None]
        h = (1 - eyes_) * (.0011 * sstep(.02, .3, e) * (1 - cup) + .0009 * fbm(p, 110, 3) + rim * .05 * r); rr = .5 + .2 * n2 - .1 * cup; rr = rr * (1 - eyes_) + .07 * eyes_
        return c, h, rr

    fine = lambda p: np.maximum(.85 * np.max([sstep(.06, .03, np.linalg.norm(p - V(*q), axis=1)) for q in eyes], 0), .25 * (p[:, 2] > .09))
    return finish(name, high, paint, .55, .6, detail=fine)


def sheet(part, rings, u, v, uv):
    """Closed rings of points joined one after another. uv(row, column, first row and column of the face) places each corner in the texture."""
    n, k = rings.shape[:2]; F = [(j * k + q, j * k + (q + 1) % k, (j + 1) * k + (q + 1) % k, (j + 1) * k + q) for j in range(n - 1) for q in range(k)] + [tuple(range(k))[::-1], tuple(range((n - 1) * k, n * k))]
    ob = solid('part', part, rings.reshape(-1, 3), F, u.ravel(), v.ravel()); lay = ob.data.uv_layers.new(name='UVMap')
    for f in ob.data.polygons:
        at = [divmod(x, k) for x in f.vertices]; cols = {c for _, c in at}; wrap = len(at) == 4 and cols == {0, k - 1}
        at = [(j, k if wrap and c == 0 else c) for j, c in at]; first = min(at)[0], min(c for _, c in at)
        for l, (j, c) in zip(f.loop_indices, at): lay.data[l].uv = uv(j, c, first)
    return ob


# --- compass jellyfish --------------------------------------------------------------------------------
@sculpted('compass-jellyfish')
def _(name):
    # Chrysaora hysoscella: a clear yellow-white bell with a brown spot in the middle and 16 brown V marks round it, 32 dark
    # lobes along its edge, 24 thin tentacles in eight groups of three, and four long frilled arms that are plainly not tentacles.
    RB, HB, TOP = .19, .135, .5

    def form(nu, outer, inner, rows, half, threads, sides, steps, fine):
        g = np.random.default_rng(9); az = np.linspace(0, 2 * PI, nu, endpoint=False); bits = []
        # The bell is one skin that turns in at the edge and lines the inside.
        def dome(v, deep):
            th = v * 1.82; lobe = float(sstep(.86, 1, np.array(v))) * np.abs(np.sin(az * 16))**.8; r = (RB - deep) * math.sin(min(th, PI / 2))**.92 * (1 - .035 * max(0, (th - PI / 2) / .25)); z = TOP - HB - deep * .6 + (HB - deep * 1.4) * math.cos(th) * (1 if th < PI / 2 else 1.15) - .017 * lobe; return np.stack([r * np.sin(az), r * np.cos(az), z], -1)
        a, b = np.linspace(.004, 1, outer), np.linspace(1, .004, inner); rings = np.stack([dome(v, 0) for v in a] + [dome(v, .011 * (1 - .75 * v**3)) for v in b]); vs = np.concatenate([a, b]); side = np.repeat([0., 1.], [outer, inner])
        def round_(j, c, first):  # the outside, the edge round it, and the lining
            t = c / nu * 2 * PI; m, q = ((.3, .3), .285 * vs[j] + .01 * (j == outer)) if first[0] < outer else ((.8, .2), .19 * vs[j]); return m[0] + q * math.cos(t), m[1] + q * math.sin(t)
        bell = sheet(0, rings, np.tile(az / (2 * PI), (len(vs), 1)), np.tile(vs[:, None], (1, nu)), round_); own = np.stack([np.repeat(side, nu), np.tile(az / (2 * PI), len(vs)), np.repeat(vs, nu)], 1); bell.data.attributes['own'].data.foreach_set('vector', own.astype(np.float32).ravel()); bits.append(bell)
        # The four arms hang from the mouth in the middle. Each is a strap with a wide, folded frill down both sides.
        x = np.concatenate([np.linspace(-1, 1, half), np.linspace(1, -1, half)]); x = np.sign(x) * np.abs(x)**.8; up = np.repeat([1., -1.], half)
        for i in range(4):
            s = np.linspace(0, 1, rows); z = TOP - HB + .035 - .855 * s; rad = .022 + .05 * np.sin(s * PI * .9)**.8; turn = PI / 4 + i * PI / 2 + .9 * s + .28 * np.sin(s * 5 + i * 1.7); C = np.stack([rad * np.sin(turn) + .025 * np.sin(s * 8 + i) * s, rad * np.cos(turn) + .025 * np.cos(s * 7 + i * 2) * s, z], -1)
            T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); out = np.stack([np.sin(turn), np.cos(turn), 0 * s], -1); out -= T * (out * T).sum(1)[:, None]; out /= np.linalg.norm(out, axis=1, keepdims=True); across = np.cross(T, out); w = np.interp(s, [0, .08, .3, .6, .85, 1], [.014, .028, .046, .04, .022, .003])
            S, X = s[:, None], x[None]; e = np.abs(X)**1.6; W = w[:, None]; fold = .75 * np.sin(S * 58 + np.sign(X) * 1.3 + 1.6 * np.sin(S * 17 + i)) + fine * .35 * np.sin(S * 104 + np.sign(X) * 2 + i * 2 + 1.1 * np.sin(S * 31)); ripple = np.cos(S * 58 + np.sign(X) * 1.3 + 1.6 * np.sin(S * 17 + i))
            P = C[:, None] + across[:, None] * (X * W * (1 - .22 * e * fold**2))[..., None] + out[:, None] * (fold * e * W * .62 + up * .0016 * (1 + 2 * (1 - e)))[..., None] + T[:, None] * (.1 * e * W * ripple)[..., None]
            def strip(j, c, first, i=i): back = first[1] >= half; return .01 + .98 * j / (rows - 1), .61 + .048 * (2 * i + back) + .044 * (c - half * back) / half  # the front, then the back
            bits.append(sheet(3, P, np.tile(x, (rows, 1)), np.tile(S, (1, 2 * half)), strip))
        for i in range(threads):
            i0 = i * 24 // threads; grp, j = divmod(i0, 3); q = g.uniform(size=24); a_ = (grp + .5) * PI / 4 + (j - 1) * .165; l = .42 + .26 * ((i0 * .618) % 1); d = V(math.sin(a_), math.cos(a_), 0); b_ = V(d[1], -d[0], 0); z0 = TOP - HB - .024; f = np.linspace(0, 1, steps + 1)[:, None]
            C = d * (.178 + .026 * np.sin(f * 3 + i0) * f**.5 - .045 * f) + b_ * (.03 * np.sin(f * 5 + i0 * 1.9) * f) + V(0, 0, 1) * (z0 - l * f); R = np.interp(f[:, 0], [0, .2, 1], [.0028, .0021, .0007]) * (1 if sides > 3 else 1.25); t = np.arange(sides) / sides * 2 * PI; P = C[:, None] + R[:, None, None] * (np.cos(t)[:, None] * d + np.sin(t)[:, None] * b_)[None]
            bits.append(sheet(7, P, np.tile(f, (1, sides)), np.tile(t / (2 * PI), (steps + 1, 1)), lambda r, c, _, i=i: (.62 + .37 * r / steps, .41 + .0078 * i + .006 * c / sides)))
        return join(bits)

    def light(faces):
        if faces > 50000: return form(256, 50, 24, 260, 16, 24, 6, 30, 1)
        if faces > 15000: return form(128, 26, 14, 100, 8, 24, 3, 20, 1)
        if faces > 3000: return form(64, 14, 8, 44, 4, 24, 3, 6, .25)
        return form(32, 5, 2, 9, 2, 24, 3, 3, 0)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; out_, in_, arm, hair = k.of(0), k.of(1), k.of(3), k.of(7); a = np.arctan2(x, y); v = np.clip(np.where(k.part < 1.5, k.v, 0), 0, 1); a16 = (a / (2 * PI) * 16 + fbm(p, 14, 3) * .16 - .08) % 1 - .5
        c = mix(np.broadcast_to(hexc('#efe4c6'), p.shape), hexc('#f5ecd6'), fbm(p, 12, 2)); c = over(c, '#dfc28a', .5 * sstep(.35, .95, v)); dust = sstep(.2, .12, cells(p, 130, 4)); c = over(c, '#9a5a2c', .5 * dust * out_ * sstep(.1, .3, v))
        # Each V points at the middle of the bell and opens towards its edge. Its lines are ragged, like a dry brush.
        f = np.clip((v - .3) / .6, 0, 1); rag = fbm(p, 60, 8, 3) - .5; torn = fbm(p * V(1, 1, .6), 150, 15, 3) - .5; leg = np.abs(np.abs(a16) - .33 * f**.85 + .1 * rag); wide = .035 + .055 * np.sin(f * PI) + .07 * torn; vee = sstep(wide, wide * .6, leg) * sstep(.27, .33, v + .06 * torn) * sstep(.93, .88, v + .12 * rag); fill = sstep(.0, .05, .33 * f**.85 - np.abs(a16)) * sstep(.3, .36, v) * sstep(.95, .86, v); c = over(c, '#c98a52', .4 * fill * out_); c = over(c, '#7c3c14', .93 * vee * out_)
        mid = v + .03 * rag; c = over(c, '#b97845', .45 * sstep(.15, .1, mid) * out_); c = over(c, '#7c3c14', .9 * sstep(.026, .013, np.abs(mid - .135) - .012 * torn) * out_); c = over(c, '#7c3c14', .85 * sstep(.06, .035, mid) * out_); lobe = sstep(.91, .955, v); c = over(c, '#4a2410', .9 * lobe * sstep(.25, .7, np.abs(np.sin(a * 16))))
        c = np.where((in_ > .5)[:, None], mix(c, hexc('#e9dcc2'), .6), c)
        mid = np.abs(k.u)  # how far from the middle of an arm
        ac = mix(np.broadcast_to(hexc('#eadcc2'), p.shape), hexc('#dcc19c'), fbm(p, 16, 6)); ac = over(ac, '#9c5630', .75 * sstep(.42, .12, mid + .2 * rag) * sstep(1, .4, k.v)); ac = over(ac, '#fbf6ec', .75 * sstep(.7, 1, mid)); ac = over(ac, '#8f5530', .4 * sstep(.25, .15, cells(p, 95, 12)) * sstep(.2, .6, mid)); c = c + (ac - c) * arm[:, None]; tc = mix(np.broadcast_to(hexc('#e2c9a4'), p.shape), hexc('#b5764c'), sstep(.1, .8, k.u)); c = c + (tc - c) * hair[:, None]
        h = out_ * (.0008 * np.cos(a * 32) * sstep(.55, .95, v) + .0003 * fbm(p, 80, 3)) + arm * .0004 * fbm(p, 150, 4); return c, h, .22 + .16 * arm + .1 * hair

    return finish(name, form(256, 60, 30, 300, 20, 24, 6, 40, 1), paint, .25, .3, unwrapped=lambda ob: None, light=light)


# --- walrus -------------------------------------------------------------------------------------------
@sculpted('walrus')
def _(name):
    # Odobenus rosmarus: a huge square body in thick folded skin, a small head with a broad, blunt pad of bristles that hangs
    # over the mouth, nostrils on top of it, small eyes that stand out, two long tusks, and back flippers like fans.
    W = [(0, .04), (.02, .056), (.05, .064), (.09, .064), (.13, .071), (.18, .09), (.25, .118), (.34, .146), (.46, .158), (.58, .15), (.7, .122), (.8, .085), (.89, .05), (.95, .034), (1, .024)]
    U = [(0, .034), (.02, .044), (.05, .053), (.09, .066), (.13, .074), (.18, .086), (.25, .106), (.34, .13), (.46, .138), (.58, .128), (.7, .1), (.8, .068), (.89, .038), (.95, .026), (1, .018)]
    D = [(0, .03), (.02, .046), (.05, .055), (.09, .058), (.13, .068), (.18, .088), (.25, .116), (.34, .14), (.46, .146), (.58, .134), (.7, .102), (.8, .066), (.89, .036), (.95, .024), (1, .018)]
    C = [(0, .012), (.09, .018), (.18, .016), (.3, .004), (.45, 0), (1, 0)]
    y0, L = .478, .87; rad = lambda y: curve(W, np.clip((y0 - y) / L, 0, 1))
    m = Clay((-.215, -.545, -.185), (.215, .52, .17), .0024); m.loft((y0, y0 - L), W, U, D, C, 2.2)
    m.ball((.0335, .466, -.012), (.0375, .036, .044), .012, mirror=True)  # the two halves of the whisker pad
    m.ball((0, .458, .035), (.032, .028, .022), .016)  # the top of the nose
    m.ball((0, .436, -.05), (.027, .032, .017), .012)  # the small lower jaw
    m.ball((.05, .406, .043), (.0165, .018, .0155), .012, mirror=True)  # the eyes stand out from the head
    m.ball((.011, .482, .046), (.0035, .012, .0075), .003, ('Y', 35), cut=True, mirror=True)
    for a, b, r, s in (((.08, .295, .02), (.085, .27, -.03), .035, .03), ((.03, .31, -.07), (0, .3, -.08), .035, .03)): m.ball(a, (r, r * .8, r * .8), s, mirror=True)  # rolls of the neck
    m.sheet(1, [(0, (.1, .2, -.072), (.1, .07, -.075), .028), (.25, (.138, .176, -.108), (.134, .065, -.106), .0195), (.65, (.178, .124, -.145), (.166, .03, -.138), .011), (.9, (.192, .082, -.158), (.177, .008, -.151), .0075), (1, (.195, .062, -.161), (.181, .0, -.155), .0058)], .03, 5, .3, .08, .12, mirror=True)
    m.sheet(2, [(0, (.016, -.31, .018), (.016, -.31, -.018), .016), (.35, (.028, -.385, .03), (.028, -.383, -.028), .014), (.7, (.046, -.455, .06), (.046, -.45, -.056), .0095), (.92, (.056, -.505, .086), (.056, -.497, -.08), .0066), (1, (.058, -.522, .093), (.058, -.514, -.087), .005)], .014, 5, .35, .12, .08, mirror=True, bend=lambda c, v: -.02 * (1 - (2 * c - 1)**2) * sstep(.3, 1, v))
    body = m.mesh(name)
    # Under the pad the mouth is a dark line that the tusks come out of.
    mouth = lambda p: np.hypot(p[:, 2] + .044 + .01 * sstep(.445, .47, p[:, 1]), .6 * np.maximum(0, .425 - p[:, 1]) + .8 * np.maximum(0, np.abs(p[:, 0]) - .048)) + 1. * (p[:, 1] < .405)
    def creases(p, big=1.):
        """Deep folds that run round the neck and shoulders, and a net of cracks between them. 1 is the bottom of a fold."""
        w = p + (np.stack([fbm(p, 9, s, 3) for s in (1, 2, 3)], 1) - .5) * .09; a = np.abs((w[:, 1] * 34 + .35 * np.sin(w[:, 0] * 22) + .3 * np.sin(w[:, 2] * 19)) % 1 - .5) * 2
        return sstep(.45, 1, a)**2 * sstep(.3, .62, fbm(p, 10, 7)) * (np.exp(-((p[:, 1] - .24) / .13)**2) + .35 * sstep(-.36, -.2, p[:, 1])) * sstep(.4, .36, p[:, 1])
    def folds(p, n, o):
        skinny = o[:, 0] < .5; lump = fbm(p, 20, 9, 3) - .5; return skinny * (-.0042 * creases(p) + .0045 * lump * sstep(.4, .33, p[:, 1]) - .0045 * np.exp(-(mouth(p) / .003)**2)) - .0016 * skinny * np.exp(-(p[:, 0] / .0022)**2) * sstep(.47, .48, p[:, 1]) * (p[:, 2] < .03)
    push(body, folds); bits = [body]; EYE = (.408, .046); ex = skin(body, *EYE, .004); g = np.random.default_rng(4); claws = []; skin_ = coords(body.data)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0058), EYE[0] + .001, EYE[1]), (.0088,) * 3, turn=sg * 52))
        bits.append(tube(8, [(sg * .034, .466, -.03), (sg * .0365, .4655, -.08), (sg * .0385, .458, -.13), (sg * .039, .445, -.178)], [.0118, .0108, .0088, .0042], 14, 18))  # tusks
        for i in range(5): a = V(.194, .066, -.1615) + (V(.182, .006, -.1555) - V(.194, .066, -.1615)) * (i / 4); q = a * [sg, 1, 1]; claws.append(q)
        for i in range(99):  # thick bristles in rows across each pad, which hang down and get longer towards the sides
            r, c = divmod(i, 9); x = .004 + .0066 * c + .003 * (r % 2); z = .019 - .0058 * r + g.uniform(-.001, .001); near = np.hypot(np.abs(skin_[:, 0]) - x, skin_[:, 2] - z) < .003
            if not near.any(): continue
            hit = float(skin_[near, 1].max())
            l = (.016 + .03 * (c / 8)**1.2 + .012 * (r / 8)) * g.uniform(.8, 1.15); a = V(sg * x, hit - .001, z); d = V(sg * (.12 + .4 * c / 8), .42 - .3 * c / 8, -.75 - .25 * r / 10 - .1 * c / 8); d /= np.linalg.norm(d); bits.append(cone(7, a, a + d * l, .0008, bend=V(0, .06, .16) * l, nu=3, nv=5))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); part = k.part; q = np.stack([ax, y, z], 1); up = sstep(-.6, .7, n[:, 2] * .5 + z / .2 + (fbm(p, 6, 5) - .5) * .6); cr = creases(p)
        c = mix(np.broadcast_to(hexc('#a57a5c'), p.shape), hexc('#84604a'), up); c = over(c, '#b98d76', .45 * sstep(.5, .72, fbm(p, 7, 11)) * sstep(.42, .3, y)); c = over(c, '#5d4435', .45 * sstep(.52, .75, fbm(p, 11, 12)))
        net, tone = scales(p * V(1, .8, 1), .016, 5, .9); net2, _ = scales(p, .0065, 6, .9); crack = sstep(.16, .03, net) * sstep(.35, .6, fbm(p, 9, 14)); fine_ = sstep(.2, .04, net2); body_ = sstep(.43, .37, y)
        c = over(c, '#4a352a', np.clip(.42 * cr + .2 * crack * body_ + .1 * fine_, 0, .8)); c = c * (.95 + .1 * tone)[:, None]; spots = sstep(.2, .1, cells(p, 42, 31)) * sstep(.55, .7, fbm(p, 9, 32)); c = over(c, '#c79a86', .55 * spots * body_)
        face = sstep(.36, .42, y); c = over(c, '#5c4a40', .6 * face); pad = sstep(.058, .038, np.linalg.norm((q - [.033, .475, -.012]) / [1, 1.1, 1.05], axis=1)); c = over(c, '#7d695a', .55 * pad); dots = sstep(.34, .2, np.hypot(((ax - .005) / .0066 + .5) % 1 - .5, ((.019 - z) / .0058 + .5) % 1 - .5)) * pad; c = over(c, '#33271f', .7 * dots)
        nose = sstep(.021, .012, np.linalg.norm((q - [.007, .481, .046]) / [1, 1, .8], axis=1)); c = over(c, '#3a2f2b', .8 * nose); hole = sstep(.0075, .0045, np.linalg.norm((q - [.011, .481, .0465]) / [.55, 1, 1], axis=1)); c = over(c, '#0f0b0a', hole); c = over(c, '#1d1412', .9 * sstep(.0065, .002, mouth(p)) * (part < .5))
        eye = np.linalg.norm(q - [ex, *EYE], axis=1); c = over(c, '#85503f', .32 * sstep(.016, .0125, eye) * sstep(.009, .011, eye)); c = over(c, '#2b1e19', sstep(.0115, .0095, eye)); ring = np.abs(eye - .019); c = over(c, '#3b2b23', .5 * sstep(.003, .0008, ring))
        flip = k.of(1) + k.of(2); c = over(c, '#4f4038', .7 * flip * sstep(.1, .55, k.v)); c = over(c, '#8a6c5b', .35 * flip * sstep(.3, .9, k.v) * sstep(.4, .9, np.cos((k.u * 5 - .5) * 2 * PI))); nail = np.min([np.linalg.norm(q - np.abs(w_) * [1, 1, -1], axis=1) for w_ in claws[:5]], 0); c = over(c, '#2a221d', .8 * sstep(.005, .003, nail))
        hair = fbm(p * [1, .25, 1], 330, 5, 3); c = c * (.92 + .16 * hair)[:, None]
        eyes, tusk, hairs = k.of(5), k.of(8), k.of(7); ec = mix(np.broadcast_to(hexc('#0b0706'), p.shape), hexc('#4a2a1a'), sstep(.19, .25, k.u) * sstep(.45, .33, k.u)); c = c + (ec - c) * eyes[:, None]
        tc = mix(np.broadcast_to(hexc('#f3ead6'), p.shape), hexc('#dcc69c'), np.clip(sstep(.6, 0, k.u) * .6 + .3 * fbm(p * [6, 6, 1], 40, 8), 0, 1)); tc = over(tc, '#7a5f42', .5 * sstep(.62, .75, fbm(p * [9, 9, .7], 60, 18))); tc = over(tc, '#5b3f31', .7 * sstep(.2, .12, k.u)); c = c + (tc - c) * tusk[:, None]; c = over(c, '#dccba6', hairs)
        soft = (1 - eyes) * (1 - tusk) * (1 - hairs); h = soft * (-.0007 * crack * body_ - .0003 * fine_ - .002 * hole) + tusk * .0003 * fbm(p * [9, 9, .7], 60, 18); r = soft * (.5 + .12 * hair - .1 * nose) + .08 * eyes + .3 * tusk + .45 * hairs; return c, h, r

    # It swims with its back flippers, which sweep from side to side in turn. At rest it lifts its head, and props itself on its front flippers.
    J = Joints(); J.add('neck', (0, .2, -.02), (1, 0, 0), amp=.02, phase=1, rest=.5); J.add('head', (0, .345, .01), (1, 0, 0), 'neck', amp=.02, phase=1.6, rest=-.12); J.add('ankle', (0, -.32, 0), (0, 0, 1), amp=.28, phase=.9)
    for sg, s in ((1, 'r'), (-1, 'l')): J.add('fan' + s, (sg * .022, -.375, 0), (0, 0, 1), 'ankle', amp=.28, phase=1.7, bias=-sg * .1); J.add('fore' + s, (sg * .115, .135, -.085), (0, 1, 0), amp=.16, phase=0 if sg > 0 else 2.6, bias=sg * .15, freq=.5)
    def moves(p):
        out = J.weigh(p[:, 1], [(.12, .29, 'neck'), (.31, .385, 'head')]); back = p[:, 1] < -.2; out[back] = J.weigh(-p[:, 1], [(.27, .38, 'ankle')])[back]
        for sg, s in ((1, 'r'), (-1, 'l')):
            on = (p[:, 1] < -.38) & (p[:, 0] * sg > 0); w = J.weigh(-p[:, 1], [(.27, .38, 'ankle'), (.385, .46, 'fan' + s)]); out[on] = w[on]
            far = np.hypot(p[:, 0], p[:, 2]) - rad(p[:, 1]) * .97; on = (p[:, 0] * sg > .07) & (p[:, 2] < -.05) & (p[:, 1] > -.03) & (p[:, 1] < .22) & (far > -.004); out[on] = np.stack([np.zeros(on.sum()), np.full(on.sum(), J.at('fore' + s)), sstep(-.004, .035, far[on])], 1)
        return out
    fine = lambda p: np.maximum(sstep(.385, .42, p[:, 1]), .6 * sstep(-.35, -.38, p[:, 1]))
    return finish(name, high, paint, .5, .5, rig=(J, moves), detail=fine, thin=(7,))


# --- otters -------------------------------------------------------------------------------------------
def otter(name, sea):
    """Both otters stand on short legs, and trail them while they swim with waves of the body. sea: the sea otter."""
    if sea:  # Enhydra lutris: stout, with a big pale round head, a large bare nose, tiny ears set low, mitten paws, flippers behind and a short tail
        W = [(0, .024), (.02, .034), (.05, .046), (.09, .058), (.13, .06), (.17, .06), (.24, .078), (.36, .09), (.5, .094), (.62, .088), (.72, .066), (.79, .042), (.86, .032), (.94, .027), (1, .012)]; U = [(0, .018), (.02, .026), (.045, .042), (.075, .053), (.12, .058), (.17, .058), (.24, .066), (.36, .076), (.5, .08), (.62, .072), (.72, .048), (.79, .024), (.86, .0145), (.94, .011), (1, .006)]; D = [(0, .02), (.02, .028), (.05, .036), (.09, .044), (.13, .05), (.17, .054), (.24, .07), (.36, .082), (.5, .086), (.62, .076), (.72, .05), (.79, .024), (.86, .0145), (.94, .011), (1, .006)]
        EYE, EAR, NOSE = (.4385, .024), (.056, .386, .004), (.0135, .0075, .0105); HY, FY, G = -.21, .2, -.148
    else:  # Pteronura brasiliensis: long and low, with a broad flat head, a blunt furry nose, small round ears and a tail like an oar
        W = [(0, .02), (.02, .027), (.045, .0315), (.08, .039), (.11, .0415), (.15, .0395), (.2, .043), (.27, .054), (.38, .058), (.5, .062), (.58, .06), (.65, .046), (.71, .037), (.8, .04), (.9, .036), (.97, .022), (1, .007)]; U = [(0, .013), (.02, .0195), (.045, .026), (.08, .034), (.11, .0365), (.15, .036), (.2, .04), (.27, .05), (.38, .054), (.5, .058), (.58, .055), (.65, .036), (.71, .023), (.8, .014), (.9, .0095), (.97, .007), (1, .004)]; D = [(0, .0145), (.02, .02), (.045, .0235), (.08, .029), (.11, .033), (.15, .035), (.2, .042), (.27, .054), (.38, .056), (.5, .06), (.58, .055), (.65, .036), (.71, .023), (.8, .014), (.9, .0095), (.97, .007), (1, .004)]
        EYE, EAR, NOSE = (.453, .0205), (.04, .396, .017), (.011, .006, .007); HY, FY, G = -.1, .215, -.118
    y0, L = .494, .992; C = [(0, .004), (.12, .006), (.22, -.002), (.36, .004), (.52, .014), (.64, .006), (.75, -.004), (1, -.008)]; k = 1.35 if sea else 1.
    m = Clay((-.16, -.52, -.175), (.16, .52, .11), .0019); m.loft((y0, y0 - L), W, U, D, C, 2.05)
    m.ball((.0135 * k, .482 if not sea else .476, -.0045 * k), (.0165 * k, .019 * k, .0145 * k), .008, mirror=True); m.ball((0, .472, -.0145 * k), (.0165 * k, .022 * k, .0085 * k), .007)  # whisker pads and chin
    m.ball((0, .4945, .0065 * k), NOSE, .004); m.ball((.0062 * k, .5, .0062 * k), (.0024 * k, .005, .0032 * k), .002, ('Z', -28), cut=True, mirror=True)
    m.ball((.022 * k, EYE[0] - .009, EYE[1] + (.007 if sea else .0045)), (.012 * k, .017, .006), .012, mirror=True)  # brows
    e = V(*EAR); m.ball(e, (.0062, .0045, .0078) if sea else (.0072, .0048, .0088), .004, [('Z', -32)], mirror=True); m.ball(e + V(.003, .0038, .0005), (.0042, .0038, .0052), .002, [('Z', -32)], cut=True, mirror=True)
    half = lambda y: curve(W, np.array([np.clip((y0 - y) / L, 0, 1)]))[0]
    fx, hx = half(FY) * .68, half(HY) * .66; r = .026 if sea else .0235
    m.ball((fx, FY, -.02), (.026 * k, .045, .038 * k), .03, mirror=True); m.ball((hx, HY, -.012), (.03 * k, .056, .044 * k), .03, mirror=True)
    m.limb([(fx, FY, -.03), (fx * 1.15, FY - .012, -.072 * (1.2 if sea else 1)), (fx * 1.15, FY + .004, G + .016)], [r, r * .78, r * .62], .014, mirror=True)
    m.limb([(hx, HY, -.03), (hx * 1.2, HY + .018, -.07 * (1.2 if sea else 1)), (hx * 1.25, HY - .022, G + .018)], [r * 1.25, r * .95, r * .62], .016, mirror=True)
    X = fx * 1.15; w = .0145 if sea else .0195; l = .03 if sea else .046
    m.sheet(1, [(0, (X - w * .7, FY - .002, G + .012), (X + w * .7, FY - .002, G + .012), .0105), (.5, (X - w * 1.05, FY + l * .55, G + .0075), (X + w * 1.1, FY + l * .55, G + .0075), .0072), (1, (X - w * 1.2, FY + l, G + .004), (X + w * 1.3, FY + l, G + .004), .0042)], .008, 5, .45, .14, .2, mirror=True)
    X2 = hx * 1.25; w2, l2 = (.03, .118) if sea else (.0215, .066)
    m.sheet(2, [(0, (X2 - w2 * .5, HY - .03, G + .012), (X2 + w2 * .5, HY - .03, G + .012), .0115), (.5, (X2 - w2 * .85, HY - .024 + l2 * .5, G + .0075), (X2 + w2 * .95, HY - .024 + l2 * .5, G + .0075), .0075), (1, (X2 - w2 * 1.1, HY - .024 + l2 * .92, G + .004), (X2 + w2 * 1.25, HY - .024 + l2, G + .004), .0042)], .008, 5, .45, .1, .2, mirror=True)
    body = m.mesh(name); ls = lambda p: np.stack([p[:, 0], p[:, 1] * .4, p[:, 2] * .9], 1); head = lambda p: sstep(.36, .43, p[:, 1]); lipz = -.0125 * k
    lip = [(EYE[0] - .004, lipz + .004 * k), (.466, lipz - .0015 * k), (.48, lipz - .003 * k), (.489, lipz - .001), (.52, lipz)]
    seg = lambda y, z, a, b: (lambda t: np.hypot(y - a[0] - (b[0] - a[0]) * t, z - a[1] - (b[1] - a[1]) * t))(np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0])**2 + (b[1] - a[1])**2), 0, 1))
    mouth = lambda p: np.minimum(np.min([seg(p[:, 1], p[:, 2] + .003 * k * sstep(0, .01 * k, np.abs(p[:, 0])), a, b) for a, b in zip(lip, lip[1:])], 0), np.where((np.abs(p[:, 0]) < .0022) & (p[:, 2] > lipz) & (p[:, 2] < .001 * k) & (p[:, 1] > .48), .0006 + np.abs(p[:, 0]), 1)) + (p[:, 1] < EYE[0] - .006) * 1.
    def coat(p, n, o):
        q = o[:, 0] < .5; lock = fbm(ls(p) + (fbm(p, 9, 3) - .5)[:, None] * .05, 62 if sea else 75, 7, 3) - .5; return q * ((.0075 if sea else .0022) * lock * (1 - .75 * head(p)) * sstep(G + .02, G + .05, p[:, 2]) + .004 * (fbm(p, 10, 2, 2) - .5) * (1 - head(p))) - .0014 * k * np.exp(-(mouth(p) / (.0013 * k))**2)
    push(body, coat); bits = [body]; er = .0058 if sea else .0052; ex = skin(body, *EYE, .003); g = np.random.default_rng(3); pts = coords(body.data)
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - er * .62), EYE[0], EYE[1]), (er,) * 3, turn=sg * 38))
        for i in range(5):  # claws
            f = (i + .5) / 5; a = V(X - w * 1.2 + 2.5 * w * f, FY + l * .97, G + .005); bits.append(cone(6, a * [sg, 1, 1], (a + V(0, .0085, -.0035)) * [sg, 1, 1], .002, .7, nu=6, nv=4))
        for i in range(30):
            r_, c_ = divmod(i, 6); y = .49 - c_ * .0042 * k; z = (.0035 - r_ * .0032) * k; near = np.hypot(pts[:, 1] - y, pts[:, 2] - z) < .003
            if i >= 27: a, b = V(sg * .02 * k, EYE[0] + .002, EYE[1] + .009), V(sg * (.028 + .006 * (i - 27)) * k, EYE[0] - .012, EYE[1] + .04)
            else: a = V(sg * (float(np.abs(pts[near, 0]).max()) - .0008), y, z); b = a + V(sg * .8, -.35 - .05 * c_, -.32 + g.uniform(-.15, .12)) * (.02 + .0075 * c_) * k * g.uniform(.85, 1.15)
            bits.append(cone(7, a, b, .00038 * k, bend=V(0, -.003, -.006), nu=3, nv=5))
    high = join(bits)

    def paint(q_):
        p, n = q_.p, q_.n; x, y, z = p.T; ax = np.abs(x); q = ls(p) + (fbm(p, 9, 3) - .5)[:, None] * .05; lock = fbm(p * [1, .2, .6] + (fbm(p, 14, 3) - .5)[:, None] * .03, 150 if sea else 190, 7, 3); hd = sstep(.3, .39, y + .12 * (fbm(p * [1, .5, 1], 30, 4, 4) - .5)) if sea else head(p); pa = np.stack([ax, y, z], 1); feet = np.maximum(q_.of(1) + q_.of(2), sstep(G + .035, G + .02, z))
        if sea:
            c = mix(np.broadcast_to(hexc('#2c1d14'), p.shape), hexc('#5a4130'), sstep(.3, .75, lock)); c = over(c, '#7a5c43', .35 * sstep(.55, .75, fbm(p, 8, 5))); pale = mix(np.broadcast_to(hexc('#b79c77'), p.shape), hexc('#e0cda9'), sstep(.35, .65, lock)); c = c + (pale - c) * (hd * .95)[:, None]; c = over(c, '#8d7557', .45 * hd * sstep(.02, .045, z))
        else:
            c = mix(np.broadcast_to(hexc('#35241b'), p.shape), hexc('#523a2b'), sstep(.25, .8, lock)); c = over(c, '#6d4e39', .3 * sstep(.4, .8, fbm(p, 7, 5)) * sstep(-.2, .8, n[:, 2])); warp = p + (np.stack([fbm(p, 26, s, 3) for s in (1, 2, 3)], 1) - .5) * .05
            bib = sstep(.452, .436, y) * sstep(-.006, -.016, z + .02 * (fbm(p, 34, 19) - .5)) * sstep(.275, .31, y + .05 * (fbm(p, 30, 6) - .5)) * sstep(.1, -.35, n[:, 2] + .45 * (fbm(p, 24, 9) - .5)) * (1 - sstep(.42, .3, cells(warp, 26, 12)) * sstep(.43, .41, y)); c = over(c, '#e6d4ac', .95 * bib); c = over(c, '#cdb389', .8 * sstep(.475, .485, y) * sstep(.0045, .0015, np.abs(z - lipz + .005)) * (ax < .02)); c = over(c, '#cdb389', .6 * sstep(.47, .48, y) * sstep(lipz - .002, lipz - .006, z))
        hair = fbm(p * [1, .2, .7], 240, 5, 3); c = c * (.74 + .52 * hair)[:, None]; c = over(c, '#1f1712' if not sea else '#241a14', .75 * feet * (.6 + .4 * fbm(p, 40, 3)))
        web = q_.of(1) + q_.of(2); c = over(c, '#5a453a', .5 * web * sstep(.35, .9, q_.v) * sstep(.3, .9, np.cos((q_.u * 5 - .5) * 2 * PI) * -1))
        de = np.linalg.norm(pa - [ex, *EYE], axis=1); c = over(c, '#1c130f', sstep(er * 1.5, er * 1.1, de)); c = over(c, '#8b6f56' if not sea else '#a68a68', .4 * sstep(er * 2.6, er * 1.8, de) * sstep(er * 1.4, er * 1.7, de)); lips = mouth(p); c = over(c, '#1a1211', sstep(.0019 * k, .0008 * k, lips)); pad = sstep(.02 * k, .011 * k, np.linalg.norm(pa - [.0135 * k, .484, -.004 * k], axis=1)); dots = sstep(.32, .18, np.hypot(((.49 - y) / (.0042 * k) + .5) % 1 - .5, ((.0035 * k - z) / (.0032 * k) + .5) % 1 - .5)) * pad; c = over(c, '#1f1713', (.28 if sea else .6) * dots * sstep(.008 * k, .012 * k, ax))
        nose = sstep(1.3, 1.08, np.linalg.norm((p - [0, .4945, .0065 * k]) / NOSE, axis=1)); nose = np.maximum(nose, sea * sstep(1.2, 1, np.hypot(ax / .0145, (z - .0075) / .0125)) * sstep(.482, .487, y)); c = over(c, '#121012' if sea else '#33251f', (1. if sea else .55) * nose); hole = sstep(.0044 * k, .0028 * k, np.linalg.norm(pa - [.0064 * k, .5, .0062 * k], axis=1)); c = over(c, '#070506', hole); ear = sstep(.0068, .004, np.linalg.norm(pa - (e + V(.003, .0035, .0005)), axis=1)); c = over(c, '#1f1612', .85 * ear)
        eyes, claw, hairs = q_.of(5), q_.of(6), q_.of(7); ec = mix(np.broadcast_to(hexc('#070505'), p.shape), hexc('#3d2414'), sstep(.15, .2, q_.u) * sstep(.42, .33, q_.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#3a2e27', claw); c = over(c, '#e5dcc6' if sea else '#cdbb98', hairs)
        soft = (1 - eyes) * (1 - claw) * (1 - hairs); h = soft * ((1 - nose * sea) * (hair * .0009 + (.0016 if sea else .0008) * lock * (1 - .6 * hd)) + nose * sea * fbm(p, 420, 3) * .0003); return c, h, soft * ((.62 if sea else .46) + .12 * hair - .25 * nose * sea) + .09 * eyes + .35 * claw + .5 * hairs

    # In the water the front legs are tucked back and the back feet trail and kick. On land all four stand.
    J = Joints(); legs = []
    for sg, s in ((1, 'r'), (-1, 'l')):
        f = 0 if sg > 0 else PI
        J.add('arm' + s, (sg * fx, FY, -.03), (1, 0, 0), amp=.1, phase=f, bias=-1.05); J.add('hand' + s, (sg * X, FY + .002, G + .018), (1, 0, 0), 'arm' + s, amp=.1, phase=f + .8, bias=-1.2)
        J.add('leg' + s, (sg * hx, HY, -.03), (1, 0, 0), amp=.2, phase=f * .25 + .6, bias=-1.2); J.add('foot' + s, (sg * X2, HY - .024, G + .02), (1, 0, 0), 'leg' + s, amp=.4, phase=f * .25 + 1.7, bias=-1.5)
        legs += [(sg, FY, fx, 'arm' + s, 'hand' + s), (sg, HY, hx, 'leg' + s, 'foot' + s)]
    def moves(p):
        out = np.zeros((len(p), 3)); low = -p[:, 2]; belly = half(0) * .9
        for sg, y, x, a, b in legs:
            on = (p[:, 0] * sg > 0) & (np.abs(p[:, 1] - y - (.03 if y == HY else .01)) < (.13 if sea else .085)) & (low > .0); near = sstep(.075 * (1.25 if sea else 1), .045, np.hypot(p[:, 1] - y, 1.2 * (np.abs(p[:, 0]) - x * 1.1))); near = np.maximum(near, sstep(-G - .045, -G - .03, low)); top = .04 if not sea else .055; w = J.weigh(low, [(top, top + .035, a), (-G - .03, -G - .012, b)]); loose = (near < .97) & (low < -G - .03); w[loose, 0] = 0; w[loose, 1] = J.at(a); w[loose, 2] = (near * sstep(top, top + .035, low))[loose]; out[on] = w[on]
        return out
    fine = lambda p: np.maximum(np.maximum(.22 * (p[:, 2] < -.03), np.maximum(sstep(.43, .45, p[:, 1]), .7 * sstep(G + .03, G + .02, p[:, 2]))), .8 * sstep(.016, .01, np.linalg.norm(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) - e, axis=1)))
    return finish(name, high, paint, .6, .5, rig=(J, moves), detail=fine, thin=(7,))


@sculpted('giant-otter')
def _(name): return otter(name, False)


@sculpted('sea-otter')
def _(name): return otter(name, True)


# --- crabs --------------------------------------------------------------------------------------------
def crab(name, front, back, W, U, D, knee, reach, claw, teeth, colours, power=1.75, lobes=0, spine=0., swims=False, angles=(58, 84, 108, 138), eyes=.045, tall=1.):
    """A crab that faces along y, 1 wide from toe to toe. W, U and D: half the width of the shell, and how far it goes up and
    down, from front to back. knee, reach: how far out the legs bend and end. claw: its length, its thickness for the right and
    the left, and how far in front of the shell it is held. teeth: along each side of the front edge. lobes: a pie-crust edge."""
    m = Clay((-.53, -.42, -.19), (.53, .46, .13), .0026); long = front - back; wide = lambda y: curve(W, np.clip((front - np.asarray(y, float)) / long, 0, 1)); G = -.165; bits = []; top = max(a[0] for a in W if a[1] == max(b[1] for b in W))
    m.loft((front, back), W, U, D, [(0, 0), (1, 0)], power)
    edge = []  # places along the front edge, from beside the eye to the widest point
    n = lobes or teeth
    for i in range(n):
        s = .03 + (top + (.14 if lobes else .0) - .03) * ((i + .6) / n)**1.15; y = front - s * long; x = float(wide(y)); t = V(float(wide(y - .004) - wide(y + .004)), -.008, 0); t /= np.linalg.norm(t); o = V(-t[1], t[0], 0); edge.append((V(x, y, 0), o, t))
    for i, (q, o, t) in enumerate(edge):
        if lobes: gap = np.linalg.norm(edge[min(i + 1, n - 1)][0] - edge[max(i - 1, 0)][0]) / (2 if 0 < i < n - 1 else 1); m.ball(q - o * .008, (gap * .5, .021, .0125), .0035, ('Z', math.degrees(math.atan2(t[1], t[0]))), mirror=True)
        else: big = spine if spine and i == n - 1 else .022; lift = V(0, 0, .012 if spine and i == n - 1 else 0); m.limb([q - o * .018 + t * .006 + lift, q + lift * 2.6 + o * big * (.9 if not (spine and i == n - 1) else 1) - t * big * (.45 if not (spine and i == n - 1) else .05)], [.0135, .0022] if not (spine and i == n - 1) else [.016, .0042], .006, (1, 1, .7 if not (spine and i == n - 1) else 1), mirror=True)
    for x in (0, .022) if not lobes else (0, .018, .034): m.ball((x, front + .002, .004), (.0095, .012, .006), .004, mirror=x > 0)  # the small points between the eyes
    hollow = V(eyes, front - .002, .012); m.ball(hollow, (.016, .014, .012), .003, cut=True, mirror=True); m.ball((eyes, front + .002, .0135), (.0085, .011, .0085), .004, mirror=True)
    m.ball((0, front - .03, -.03), (.05, .035, .022), .01)  # the mouthparts
    legs = []
    for i, a in enumerate(angles):
        a = math.radians(a); d = V(math.sin(a), math.cos(a), 0); cy = (front + back) / 2 + .02; shell = .0; k = knee * (1.04, 1.06, 1, .86)[i]; r_ = reach * (1, 1.0, .98, .9)[i]; pad = swims and i == 3; z = -.035
        base = V(0, cy, 0) + d * .11 + V(0, 0, z); path = [base, V(0, cy, 0) + d * k + V(0, 0, .008 * tall + (0 if not pad else -.01)), V(0, cy, 0) + d * (k + (r_ - k) * .3) + V(0, 0, -.004), V(0, cy, 0) + d * (k + (r_ - k) * .72) + V(0, 0, -.062 if not pad else -.012), V(0, cy, 0) + d * r_ + V(0, 0, G if not pad else -.016)]
        r = np.array([.0205, .0195, .016, .0125, .0028]) * (1 if lobes else .82)
        for sg in (1, -1): q = [v * [sg, 1, 1] for v in path]; legs.append((sg, i, q, r)); [m.limb([a_, b_], [ra, rb], .005, (1, 1, 1.12)) for a_, b_, ra, rb in list(zip(q, q[1:], r, r[1:]))[:3 if pad else 4]]; [m.ball(v, c * 1.16, .004) for v, c in zip(q[1:4], r[1:4])]
        if pad: s = V(d[1], -d[0], 0); m.sheet(1, [(0, path[3] + s * .012 - d * .01, path[3] - s * .012 - d * .01, .007), (.4, path[3] + s * .046 + d * .035, path[3] - s * .043 + d * .035, .0055), (.8, path[3] + s * .044 + d * .085, path[3] - s * .04 + d * .085, .0042), (1, path[3] + s * .03 + d * .112, path[3] - s * .027 + d * .112, .003)], .005, round_tip=.25, mirror=True)
    L, fat, ahead = claw; arms = []; x0 = float(wide(front - .12 * long))
    for sg, f in ((1, fat[0]), (-1, fat[1])):
        S = lambda x, y, z: V(x * sg, y, z); q = S(x0 * .98 + .025, front + ahead, -.045); tip = S(max(.03, x0 * .98 + .025 - L * .88), front + ahead + L * .32, -.06); d = (tip - q) / np.linalg.norm(tip - q); u = V(-d[1], d[0], 0) * (-sg); l = np.linalg.norm(tip - q)
        u = u if u[1] < 0 else -u  # towards the mouth
        m.limb([S(x0 * .5, front - .09, -.04), S(x0 * .9 + .01, front + ahead * .3, -.045)], [.021, .025], .008); m.ball(q - d * .012, (.029, .029, .026), .008); m.limb([S(x0 * .9 + .01, front + ahead * .3, -.045), q - d * .012], [.025, .025], .008)
        m.limb([q + d * .01, q + d * l * .24, q + d * l * .46], [f * .75, f, f * .93], .012, (1, 1, .8)); mid = q + d * l * .46
        fixed = [mid - u * f * .36, mid - u * f * .42 + d * l * .2, mid - u * f * .2 + d * l * .41, tip]; m.limb(fixed, [f * .56, f * .4, f * .27, .004], .007, (1, 1, .85)); nip = [mid + u * f * .5, mid + u * f * .6 + d * l * .18, mid + u * f * .42 + d * l * .39, tip + u * f * .12 - d * .004]; m.limb(nip, [f * .4, f * .34, f * .24, .0038], .004, (1, 1, .85)); arms.append((sg, [S(x0 * .5, front - .09, -.04), S(x0 * .9 + .01, front + ahead * .3, -.045), q, mid, tip], nip, mid, d, l, f))
        for j in range(5): h = (j + .7) / 5.4; a_ = np.stack([curve([(i / 3, v[c]) for i, v in enumerate(fixed)], np.array([.15 + .8 * h]))[0] for c in range(3)]); m.ball(a_ + u * np.interp(.15 + .8 * h, [0, .33, .66, 1], [f * .5, f * .36, f * .24, .003]), (.0055 * (1 - .5 * h),) * 3, .003)
    body = m.mesh(name); top_ = lambda p: sstep(-.01, .004, p[:, 2]) * sstep(1.02, .97, np.abs(p[:, 0]) / np.maximum(wide(p[:, 1]), 1e-3)) * (p[:, 1] < front) * (p[:, 1] > back)
    def shape(p, n, o):
        x, y = np.abs(p[:, 0]), (p[:, 1] - back) / long; H = np.exp(-((x - .05 - .03 * np.abs(y - .5)) / .006)**2) * sstep(.2, .32, y) * sstep(.78, .66, y); cross = np.exp(-((y - .5 - 1.1 * x) / .022)**2) * sstep(.02, .05, x) * sstep(.17, .12, x)
        return (o[:, 0] < .5) * (top_(p) * (-.0032 * H - .0026 * cross + .006 * (fbm(p, 16, 3, 2) - .5)) + .0012 * (fbm(p, 70, 5, 2) - .5))
    push(body, shape); bits = [body]
    for sg in (1, -1):
        bits.append(orb(5, (sg * eyes, front + .0085, .0165), (.0086, .0086, .0086), turn=sg * 62)); a = V(sg * .02, front + .002, .0); bits.append(tube(7, [a, a + V(sg * .014, .03, .016), a + V(sg * .035, .062, .022)], [.0024, .0016, .0006], 6, 14)); b = V(sg * .009, front + .004, -.002); bits.append(tube(7, [b, b + V(sg * .004, .016, .006), b + V(sg * .002, .022, .018)], [.0026, .002, .0011], 6, 10))
    high = join(bits); palette, pattern = colours

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); up = sstep(-.35, .35, n[:, 2] + .5 * (fbm(p, 20, 8) - .5)); tp = top_(p); dl = np.full(len(p), 9.); lt = np.zeros(len(p))
        for _, _, q, r in legs: d, t = along(p, q); d = d / np.interp(t, [0, .5, .65, .8, 1], r); on = d < dl; dl[on] = d[on]; lt[on] = t[on]
        ca, tips, wrist = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
        for sg, path, nip, mid, d, l, f in arms:
            q0 = path[2]; f_ = ((p - q0) @ d) / l; off = np.linalg.norm(p - q0 - ((p - q0) @ d)[:, None] * d, axis=1); on = (off < f * 1.5) * (f_ > -.18) * 1.; ca = np.maximum(ca, on); tips = np.maximum(tips, on * sstep(.62, .68, f_ + .05 * (fbm(p, 50, 3) - .5))); d2, _ = along(p, path[:3]); wrist = np.maximum(wrist, (d2 < .034) * (ax > x0 * .55) * 1.)
        leg = (dl < 1.45) * (1 - tp) * (1 - ca) * (1 - wrist * (y > front - .02)) * (lt > .12) * 1.; q = np.stack([ax, y, z], 1); edge_d = np.min([np.linalg.norm((q - e[0] - e[1] * .006)[:, :2], axis=1) for e in edge], 0) if edge else np.ones(len(p))
        c = mix(np.broadcast_to(hexc(palette['belly']), p.shape), hexc(palette['top']), up); c = pattern(c, p, q, up, tp, leg, ca, edge_d, edge); lc = mix(np.broadcast_to(hexc(palette['belly']), p.shape), hexc(palette['leg']), sstep(-.8, .1, n[:, 2])); lc = over(lc, palette['dark'], .5 * sstep(.45, .7, fbm(p, 45, 12))); joint_ = np.min([np.min([np.linalg.norm(p - v, axis=1) for v in q_[1:4]], 0) for _, _, q_, _ in legs], 0); lc = over(lc, palette['joint'], .6 * sstep(.021, .012, joint_)); lc = over(lc, palette['toe'], .85 * sstep(.86, .93, lt)); c = c + (lc - c) * leg[:, None]
        c = over(c, palette['tip'], .96 * tips); pad = k.of(1); c = over(c, palette['joint'], .5 * pad * sstep(.3, .9, k.v)); eye, hair = k.of(5), k.of(7); c = over(c, palette.get('eye', '#15120f'), eye); c = over(c, palette['dark'], .8 * hair)
        grain = cells(p, 190, 5); h = (1 - eye) * (1 - hair) * (.0006 * sstep(.35, .15, grain) * (.4 + .6 * tp) + .0004 * fbm(p, 120, 3)); return c, h, (1 - eye) * (.42 + .16 * fbm(p, 30, 2) - .1 * tips) + .1 * eye

    # Crabs walk on four pairs of legs, and every second leg lifts at the same time.
    J = Joints()
    for sg, i, q, _ in legs:
        a = f'{i}{sg}'; d = q[1] - q[0]; side = V(d[1], -d[0], 0); side /= np.linalg.norm(side); f = PI * (i % 2) + (PI if sg > 0 else 0); pad = swims and i == 3
        J.add('hip' + a, q[0], (0, 0, 1), amp=.12 if not pad else .3, phase=f if not pad else 0); J.add('lift' + a, q[1], side, 'hip' + a, amp=.16 if not pad else .35, phase=f + PI / 2 if not pad else 1.2)
    for sg, path, nip, *_ in arms: J.add(f'arm{sg}', path[0], (0, 0, 1), amp=.05, phase=sg, freq=.5); J.add(f'nip{sg}', nip[0], (0, 0, 1), f'arm{sg}', amp=sg * .06, bias=-sg * .02, phase=1 + sg, freq=.5)
    def moves(p):
        out = np.zeros((len(p), 3)); best = np.full(len(p), 1.5); tp = top_(p) > .4
        for sg, i, q, r in legs: d, t = along(p, q); d = d / np.interp(t, [0, .5, .65, .8, 1], r); d = np.where((swims and i == 3) & (t > .7) & (np.abs(p[:, 2] + .013) < .02) & (np.linalg.norm(p[:, :2] - q[3][:2], axis=1) < .14) & (p[:, 0] * sg > .1), .5, d); on = (d < best) & (t > .14) & ~tp; w = J.weigh(t, [(.14, .3, f'hip{i}{sg}'), (.44, .54, f'lift{i}{sg}')]); out[on] = w[on]; best[on] = d[on]
        for sg, path, nip, mid, d, l, f in arms:
            da, t = along(p, path); on = (da < f * 1.6) & (p[:, 0] * sg > -.01) & (t > .05) & (best > 1.2) & ~tp; w = J.weigh(t, [(.05, .25, f'arm{sg}')]); out[on] = w[on]; dn, tn = along(p, nip); df, _ = along(p, [mid, path[-1]]); on = on & (dn < f * .5) & (((p - mid) @ d) > -.004); w = J.weigh(tn, [(-.5, -.4, f'arm{sg}'), (.0, .12, f'nip{sg}')]); out[on] = w[on]
        return out
    fine = lambda p: np.maximum(.55 * ((p[:, 1] > front - .01) & (np.abs(p[:, 0]) < .07) & (p[:, 2] > -.03)), .3 * (np.abs(p[:, 0]) > wide(p[:, 1]) * .93)); return finish(name, high, paint, .45, .55, rig=(J, moves), detail=fine)


@sculpted('brown-crab')
def _(name):
    # Cancer pagurus: a heavy oval shell, much wider than it is long, pressed along its edge like a pie, and big claws with black tips.
    def pattern(c, p, q, up, tp, leg, ca, near, edge):
        c = over(c, '#6b3122', .55 * up * sstep(.4, .7, fbm(p, 12, 3))); c = over(c, '#b06a48', .45 * up * sstep(.5, .75, fbm(p, 9, 7))); c = over(c, '#e0b48c', .6 * up * sstep(.22, .1, cells(p, 120, 9)) * (1 - ca * .5))
        cut = np.min([np.hypot(*((q - (a[0] + b[0]) / 2)[:, :2] @ np.stack([a[2][:2], a[1][:2] * .28], 1)).T) for a, b in zip(edge, edge[1:])], 0); c = over(c, '#5a271b', .7 * sstep(.0045, .0015, cut)); c = over(c, '#d79a6a', .4 * sstep(.022, .012, near) * up); return over(c, '#a8674f', .35 * ca * up)
    return crab(name, .185, -.185, [(0, .055), (.05, .125), (.14, .2), (.28, .262), (.44, .287), (.58, .272), (.74, .212), (.88, .14), (1, .07)], [(0, .012), (.1, .034), (.28, .066), (.48, .077), (.7, .066), (.9, .038), (1, .014)], [(0, .03), (.1, .04), (.4, .05), (.8, .046), (1, .02)], .325, .5, (.215, (.049, .046), .075), 0,
         (dict(top='#8f4a33', belly='#e3c294', leg='#7c4234', dark='#4e2620', joint='#d8a878', toe='#2a1714', tip='#15110f'), pattern), lobes=10)


@sculpted('shore-crab')
def _(name):
    # Carcinus maenas: a shell like a fan, five sharp teeth on each side of the front, three points between the eyes, and green above and yellow or orange below.
    def pattern(c, p, q, up, tp, leg, ca, near, edge):
        w = p + (np.stack([fbm(p, 24, s, 3) for s in (1, 2, 3)], 1) - .5) * .05; c = over(c, '#1f2814', .75 * up * sstep(.42, .62, fbm(w, 18, 3, 4))); c = over(c, '#8c8a4a', .6 * up * sstep(.58, .72, fbm(w, 26, 7, 4))); c = over(c, '#d9cf9a', .7 * tp * sstep(.2, .1, cells(w, 62, 9)) * sstep(.45, .6, fbm(p, 14, 8))); return over(over(c, '#b9a35a', .5 * sstep(.02, .008, near) * up), '#c0793a', .35 * ca * up * sstep(.4, .65, fbm(p, 16, 5)))
    return crab(name, .17, -.15, [(0, .05), (.06, .095), (.15, .15), (.3, .2), (.38, .205), (.55, .178), (.75, .125), (.9, .09), (1, .06)], [(0, .012), (.12, .035), (.3, .055), (.5, .062), (.72, .054), (.9, .034), (1, .014)], [(0, .03), (.1, .04), (.4, .05), (.8, .046), (1, .02)], .285, .5, (.2, (.037, .031), .07), 5,
         (dict(top='#434a24', belly='#d9c070', leg='#585a30', dark='#2b3118', joint='#d99a4a', toe='#8a5a30', tip='#4a3a2a'), pattern), power=1.7)


@sculpted('vent-crab')
def _(name):
    # Segonzacia mesatlantica: pale and smooth, wider than it is long, with tiny eyes that hardly show, and dark tips to its claws.
    def pattern(c, p, q, up, tp, leg, ca, near, edge):
        c = over(c, '#c9a878', .4 * sstep(.5, .75, fbm(p, 9, 3)) * up); return over(c, '#8a5a36', .45 * sstep(.6, .78, fbm(p, 22, 9, 4)) * (.4 + .6 * sstep(.05, .01, near)))
    return crab(name, .145, -.145, [(0, .055), (.06, .11), (.16, .165), (.32, .208), (.44, .212), (.6, .188), (.78, .135), (.92, .09), (1, .06)], [(0, .012), (.12, .034), (.3, .05), (.5, .056), (.72, .048), (.9, .03), (1, .013)], [(0, .03), (.1, .04), (.4, .048), (.8, .044), (1, .02)], .29, .5, (.195, (.04, .03), .066), 5,
         (dict(top='#d8ccb0', belly='#e0d6bf', leg='#d2c5a6', dark='#c3ab84', joint='#d9bd92', toe='#a07a50', tip='#4b3526', eye='#d8cdb8'), pattern), power=1.8, eyes=.05)


@sculpted('sargassum-crab')
def _(name):
    # Portunus sayi: brown like the weed it lives in, with white blotches that have clear edges, a long spine on each side, slim claws and back legs like paddles.
    def pattern(c, p, q, up, tp, leg, ca, near, edge):
        w = p + (np.stack([fbm(p, 22, s, 2) for s in (1, 2, 3)], 1) - .5) * .05; c = over(c, '#7a3c18', .6 * up * sstep(.42, .66, fbm(w, 16, 3, 3))); c = over(c, '#d08a3e', .5 * up * sstep(.55, .7, fbm(w, 20, 6, 3))); blot = sstep(.3, .26, cells(w, 21, 12)) * sstep(.4, .45, fbm(p, 9, 14)); ring = sstep(.38, .32, cells(w, 21, 12)) * sstep(.4, .45, fbm(p, 9, 14)); c = over(c, '#5c2a12', .5 * ring * up); c = over(c, '#f6efdf', .95 * np.maximum(blot * np.maximum(tp, ca * .8), sstep(.2, .15, cells(w, 48, 22)) * tp * .9)); return over(c, '#f0dfbd', .6 * sstep(.014, .006, near) * up)
    return crab(name, .125, -.115, [(0, .06), (.08, .12), (.2, .172), (.36, .2), (.42, .203), (.55, .175), (.75, .12), (.9, .085), (1, .055)], [(0, .012), (.12, .028), (.3, .043), (.5, .048), (.72, .042), (.9, .028), (1, .012)], [(0, .026), (.1, .034), (.4, .042), (.8, .038), (1, .018)], .28, .5, (.24, (.027, .025), .085), 9,
         (dict(top='#a8602a', belly='#e6cfa0', leg='#a5692f', dark='#6b3a1a', joint='#ead2a2', toe='#7a3a20', tip='#a34a26', eye='#8fae9c'), pattern), power=1.65, spine=.1, swims=True, eyes=.055)


# --- the two great filter feeders ---------------------------------------------------------------------
# Both are sculpted with the mouth open. In the game the mouth is closed until they feed (see src/world/looks.ts).
@sculpted('whale-shark')
def _(name):
    # Rhincodon typus: a broad flat head with the mouth right at the front, small eyes, three ridges along each side, a tall
    # upper tail, and a pattern like a chessboard of pale bars and spots that turns into a crowd of small spots on the head.
    L = .87; S_ = lambda y: np.clip((.5 - y) / L, 0, 1)
    W = [(0, .058), (.01, .07), (.04, .08), (.1, .09), (.2, .096), (.3, .093), (.42, .082), (.56, .06), (.72, .036), (.86, .021), (.95, .015), (1, .012)]
    U = [(0, .018), (.01, .027), (.04, .036), (.1, .047), (.2, .061), (.32, .073), (.44, .076), (.56, .062), (.72, .037), (.86, .022), (.95, .018), (1, .015)]
    D = [(0, .048), (.01, .061), (.04, .07), (.1, .077), (.2, .082), (.32, .08), (.44, .073), (.56, .057), (.72, .034), (.86, .02), (.95, .017), (1, .014)]
    C = [(0, 0), (.5, .002), (1, .004)]
    m = Clay((-.12, -.42, -.11), (.12, .53, .11), .0018); m.loft((.5, .5 - L), W, U, D, C, 2.35)
    m.ball((0, -.32, .003), (.03, .085, .0065), .01)  # the keel
    m.ball((0, .5, -.012), (.0615, .05, .0285), .006, cut=True); m.ball((0, .44, -.014), (.056, .09, .03), .012, cut=True)  # the mouth
    m.ball((.0875, .4415, -.0035), (.0035, .0035, .0035), .003, cut=True, mirror=True); m.ball((.095, .413, 0), (.005, .0035, .0042), .002, cut=True, mirror=True)
    body = m.mesh(name)
    pec = blade('pec', 1, [(0, (.05, .232, -.038), (.05, .142, -.036), .0125), (.25, (.108, .208, -.056), (.1, .128, -.055), .0098), (.6, (.17, .15, -.082), (.158, .094, -.081), .0062), (.88, (.21, .094, -.103), (.198, .062, -.102), .0034), (1, (.22, .068, -.11), (.211, .053, -.109), .002)], mirror=True)
    dor = blade('dor', 2, [(0, (0, .03, .06), (0, -.082, .05), .0105), (.3, (0, -.002, .096), (0, -.074, .084), .0078), (.7, (0, -.04, .132), (0, -.085, .125), .0048), (.93, (0, -.064, .148), (0, -.093, .144), .0028), (1, (0, -.076, .151), (0, -.092, .149), .0016)])
    d2 = blade('d2', 2, [(0, (0, -.158, .034), (0, -.205, .026), .0052), (.6, (0, -.18, .06), (0, -.207, .055), .0035), (1, (0, -.196, .069), (0, -.212, .066), .0018)], nu=28, nv=24)
    ana = blade('ana', 3, [(0, (0, -.168, -.028), (0, -.208, -.02), .0048), (.6, (0, -.188, -.053), (0, -.21, -.047), .0032), (1, (0, -.202, -.061), (0, -.215, -.057), .0018)], nu=28, nv=24)
    pel = blade('pel', 3, [(0, (.022, -.052, -.05), (.018, -.108, -.038), .0065), (.6, (.05, -.082, -.076), (.042, -.113, -.07), .0042), (1, (.06, -.104, -.085), (.052, -.12, -.081), .0024)], nu=28, nv=26, mirror=True)
    up = blade('up', 4, [(0, (0, -.3, .006), (0, -.405, -.002), .0115), (.25, (0, -.354, .05), (0, -.414, .034), .0076), (.6, (0, -.416, .116), (0, -.45, .104), .0045), (.9, (0, -.474, .172), (0, -.49, .167), .0024), (1, (0, -.493, .188), (0, -.5, .185), .0014)])
    lo = blade('lo', 4, [(0, (0, -.325, .008), (0, -.405, .008), .0115), (.25, (0, -.35, -.03), (0, -.412, -.02), .0076), (.6, (0, -.384, -.074), (0, -.421, -.068), .0045), (.9, (0, -.412, -.106), (0, -.43, -.103), .0024), (1, (0, -.422, -.116), (0, -.431, -.114), .0014)])
    fuse(body, pec + dor + d2 + ana + pel + up + lo, .015, 16)
    slits = [.292 - .0165 * i for i in range(5)]; c_ = lambda K, y: curve(K, S_(y))
    def gill(p):
        z = (p[:, 2] - .004) / .037; d = np.min([np.abs(p[:, 1] - (y + .006 * (1 - z * z))) for y in slits], 0); return d, sstep(1., .85, np.abs(z)) * (np.abs(p[:, 0]) > .05)
    def ridge(p):
        y, z = p[:, 1], p[:, 2]; u = (z - c_(C, y)) / c_(U, y); start = (.27, .2, .12); f = [(.86 - .2 * sstep(.1, -.3, y)), (.6 - .2 * sstep(.1, -.3, y)), .3 * sstep(-.35, .1, y)]
        return np.max([np.exp(-((u - a) * c_(U, y) / .0032)**2) * sstep(s, s - .1, y) for a, s in zip(f, start)], 0) * sstep(-.4, -.3, y)
    def folds(p, n, o):
        on = o[:, 0] < .5; d, k = gill(p); return on * (-.0022 * np.exp(-(d / .0024)**2) * k + .003 * ridge(p) + .0012 * np.exp(-((np.hypot((np.abs(p[:, 0]) - .0), (p[:, 2] + .012) * 1.9) - .0685) / .004)**2) * sstep(.47, .49, p[:, 1]))
    push(body, folds); ex = .0845; bits = [body]
    for sg in (1, -1):
        bits.append(orb(5, (sg * ex, .4415, -.0035), (.0032, .0038, .0038)))
        bits.append(cone(6, (sg * .036, .494, .0135), (sg * .038, .5, .0045), .0032, .7, nu=10, nv=6))  # a short barbel
    # The filters at the back of the mouth are dark spongy pads behind pale bars.
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); body = (k.part < .5).astype(float); sym = np.stack([ax, y, z], 1); u = (z - c_(C, y)) / np.where(z > c_(C, y), c_(U, y), c_(D, y)); ang = np.arctan2(z - c_(C, y), ax * .8)
        inner = body * (y > .345) * (((ax / .066)**2 + ((z + .013) / .0325)**2) < 1) * (n[:, 1] > -2); inner *= ((n[:, 0] * x + n[:, 2] * (z + .013)) < .0008) | (y > .497)
        line = np.interp(y, [-.4, -.25, -.1, .1, .25, .35, .43, .47, .5], [-.004, -.012, -.03, -.045, -.046, -.036, -.018, .001, .012]) + (fbm(p, 24, 3, 3) - .5) * .018
        top = sstep(-.005, .005, z - line); back = mix(np.broadcast_to(hexc('#34434c'), p.shape), hexc('#4b5c64'), fbm(sym * [1, .4, 1], 12, 2)); back = back * (.88 + .24 * fbm(p, 60, 5))[:, None]; back = over(back, '#5f7178', .5 * sstep(.05, -.01, z - line)); back = over(back, '#2b383f', .35 * sstep(.045, .075, z))
        belly = mix(np.broadcast_to(hexc('#e4e7e4'), p.shape), hexc('#c5cccb'), sstep(.4, .8, fbm(p, 15, 6)))
        # The pattern. Bars run down the sides, with a row of spots between each pair.
        wob = (fbm(sym, 18, 21, 3) - .5); bar = (y + .006 * wob + .02 * np.abs(ang - .8) * .3) / .0285; fb = np.abs(bar % 1 - .5) * 2; column = np.floor(bar); arc = ang * .085 / .0155 + .5 * (column % 2) + noise(np.stack([column * 7.7, column * 0, column * 0], 1), 1, 3) * .6
        dot = np.hypot(fb * .5 * .0285, (np.abs(arc % 1 - .5)) * .0155); size = .0036 + .0012 * noise(np.stack([column * 3.1, np.floor(arc) * 5.3, 0 * y], 1), 1, 8); spots = sstep(size + .0007, size - .0007, dot)
        bars = sstep(.82, .93, fb) * (.35 + .4 * fbm(p, 30, 4)) * sstep(-.2, .35, u); head = sstep(.215, .27, y + .03 * wob); grid = np.minimum(cells(sym, 92, 4), cells(sym + .0061, 92, 14)); fine = sstep(.34, .25, grid)
        mark = (spots + bars * (1 - spots)) * (1 - head) + fine * head; pale = back + (hexc('#d5dcd6') - back) * (np.clip(mark, 0, 1) * .88)[:, None]
        c = belly + (pale - belly) * top[:, None]; c = over(c, '#7b898d', .35 * (1 - top) * sstep(.42, .3, cells(sym, 60, 9)) * sstep(-.03, 0, z - line))
        # Fins: the same dark skin above with smaller spots, and pale underneath.
        fin = back + (hexc('#cfd7d2') - back) * (.8 * sstep(.3, .2, cells(p, 62, 12)))[:, None]; under = sstep(.1, -.15, n[:, 2]); un = fin + (belly * .96 - fin) * (under * .85)[:, None]
        for part, col in ((1, un), (2, fin), (3, un), (4, fin)): c = c + (col - c) * (k.of(part) * sstep(0, .07, k.v))[:, None]
        d, g = gill(p); c = over(c, '#1b2327', np.exp(-(d / .0015)**4) * g * body * .9); c = over(c, '#202a2f', .3 * np.exp(-(d / .004)**2) * g * body)
        lips = body * sstep(.485, .495, y); c = over(c, '#8e989a', .5 * lips * (1 - inner) * sstep(.02, .005, np.abs(z + .012)))
        mouth = mix(np.broadcast_to(hexc('#c9cfcc'), p.shape), hexc('#15191b'), sstep(.465, .395, y)); mouth = over(mouth, '#9aa3a2', .6 * sstep(.45, .6, fbm(p, 50, 2)) * sstep(.42, .46, y)); c = c + (mouth - c) * inner[:, None]
        hole = near(p, (.0935, .413, 0), .0052) * body; c = over(c, '#12181b', hole); c = over(c, '#1d272c', .8 * near(p, (.087, .4415, -.0035), .007) * body); c = over(c, '#566269', k.of(6))
        eye = k.of(5); ec = mix(np.broadcast_to(hexc('#08090b'), p.shape), hexc('#39444a'), sstep(.22, .28, k.u)); c = c + (ec - c) * eye[:, None]
        h = .0004 * fbm(p, 330, 3, 2) + .0006 * fbm(sym * [1, .3, 1], 50, 4) - .0012 * np.exp(-(d / .0016)**2) * g * body; r = .48 + .1 * fbm(p, 20, 7); r = r * (1 - eye) + .14 * eye; return c, h * (1 - eye), r
    return finish(name, high, paint, detail=lambda p: np.maximum(.45 * sstep(.38, .46, p[:, 1]), .6 * ((np.abs(p[:, 0]) > .108) | (p[:, 2] > .084) | (p[:, 1] < -.34) | (p[:, 1] < -.05) & (p[:, 1] > -.16) & (p[:, 2] < -.055) | (p[:, 2] < -.09))))


# --- basking shark ------------------------------------------------------------------------------------
@sculpted('basking-shark')
def _(name):
    # Cetorhinus maximus: a pointed snout over a huge mouth, gill slits that almost meet above and below the head, a tall
    # dorsal fin, a keel at each side of the tail, and blotched grey-brown skin.
    L = .88; S_ = lambda y: np.clip((.5 - y) / L, 0, 1)
    W = [(0, .006), (.012, .015), (.03, .0225), (.06, .031), (.09, .043), (.13, .058), (.2, .071), (.3, .074), (.42, .069), (.56, .054), (.72, .034), (.86, .02), (.95, .014), (1, .011)]
    U = [(0, .006), (.012, .0145), (.03, .021), (.06, .028), (.1, .038), (.16, .052), (.24, .066), (.34, .074), (.46, .071), (.58, .054), (.72, .035), (.86, .021), (.95, .017), (1, .013)]
    D = [(0, .005), (.012, .0115), (.03, .016), (.06, .021), (.1, .032), (.16, .052), (.24, .072), (.34, .08), (.46, .075), (.58, .056), (.72, .034), (.86, .019), (.95, .015), (1, .012)]
    C = [(0, .019), (.05, .013), (.12, .005), (.3, 0), (1, .004)]
    c_ = lambda K, y: curve(K, S_(y))
    m = Clay((-.11, -.42, -.16), (.11, .53, .11), .0017); m.loft((.5, .5 - L), W, U, D, C, 2.1)
    m.ball((0, -.32, .004), (.033, .085, .007), .01)
    throat = [(.445, -.082, .05, .05), (.40, -.072, .064, .057), (.35, -.052, .068, .056), (.30, -.03, .063, .05), (.25, -.012, .05, .04), (.215, -.006, .03, .024)]  # y, z, half width, half height
    for grow, cut in ((.0095, False), (0, True)):
        ys, zs, ws, hs = (np.array(a) for a in zip(*throat)); 
        def bag(X, Y, Z, e=grow):
            Y = np.broadcast_to(Y, np.broadcast(X, Y, Z).shape); q = np.clip(Y, .215, .45); f = lambda a: np.interp(q, ys[::-1], a[::-1]); w, h = f(ws) + e, f(hs) + e; r = np.sqrt((X / w)**2 + ((Z - f(zs)) / h)**2)
            return np.maximum((r - 1) * np.minimum(w, h) * .8, (.225 - e) - Y)
        m.put(bag, V(-.09, .2, -.15), V(.09, .47, .03), .006 if cut else .016, cut=cut)
    rim = lambda z: np.interp(z, [-.15, -.135, -.11, -.06, -.03, -.012], [.386, .392, .396, .384, .388, .44])
    m.put(lambda X, Y, Z: np.maximum(rim(Z) - Y, Z + .0075 + (Y - .4) * -.06), V(-.1, .36, -.16), V(.1, .5, 0), .004, cut=True)
    m.ball((.0335, .4425, .012), (.0035, .004, .0035), .003, cut=True, mirror=True)
    m.ball((.013, .489, .0085), (.0016, .0035, .0016), .0015, cut=True, mirror=True)
    body = m.mesh(name)
    pec = blade('pec', 1, [(0, (.045, .19, -.052), (.045, .11, -.048), .0115), (.25, (.092, .172, -.074), (.088, .102, -.071), .009), (.6, (.142, .128, -.101), (.132, .078, -.098), .0058), (.88, (.18, .076, -.121), (.168, .046, -.119), .0032), (1, (.19, .052, -.126), (.18, .038, -.125), .0018)], mirror=True)
    dor = blade('dor', 2, [(0, (0, .045, .062), (0, -.07, .052), .0115), (.3, (0, .012, .102), (0, -.056, .092), .0082), (.7, (0, -.03, .15), (0, -.066, .143), .005), (.93, (0, -.056, .173), (0, -.08, .17), .0027), (1, (0, -.069, .178), (0, -.082, .176), .0014)])
    d2 = blade('d2', 2, [(0, (0, -.198, .03), (0, -.235, .024), .004), (.6, (0, -.216, .051), (0, -.238, .046), .003), (1, (0, -.23, .058), (0, -.247, .054), .0018)], nu=26, nv=22)
    ana = blade('ana', 3, [(0, (0, -.214, -.02), (0, -.248, -.014), .004), (.6, (0, -.231, -.043), (0, -.25, -.039), .003), (1, (0, -.244, -.05), (0, -.257, -.046), .0018)], nu=26, nv=22)
    pel = blade('pel', 3, [(0, (.02, -.088, -.046), (.015, -.14, -.032), .006), (.6, (.05, -.117, -.078), (.041, -.147, -.07), .004), (1, (.06, -.138, -.088), (.052, -.154, -.083), .0022)], nu=28, nv=26, mirror=True)
    up = blade('up', 4, [(0, (0, -.325, .004), (0, -.415, 0), .0115), (.25, (0, -.37, .045), (0, -.424, .035), .0074), (.6, (0, -.424, .1), (0, -.457, .092), .0044), (.9, (0, -.477, .15), (0, -.492, .146), .0023), (1, (0, -.494, .165), (0, -.5, .162), .0013)])
    lo = blade('lo', 4, [(0, (0, -.33, .012), (0, -.415, .01), .0115), (.25, (0, -.36, -.03), (0, -.42, -.022), .0074), (.6, (0, -.4, -.078), (0, -.434, -.072), .0044), (.9, (0, -.435, -.113), (0, -.451, -.11), .0023), (1, (0, -.447, -.124), (0, -.455, -.122), .0013)])
    fuse(body, pec + dor + d2 + ana + pel + up + lo, .015, 16)
    slits = [.312 - .0185 * i for i in range(5)]
    def gill(p):
        z = (p[:, 2] + .012) / .09; y = p[:, 1] - .016 * z * z + .012 * z; t = (slits[0] - y) / .0185; d = np.min([np.abs(y - s) for s in slits], 0); on = sstep(.07, .055, p[:, 2]) * sstep(.006, .016, np.abs(p[:, 0])) * (t > -.9) * (t < 4.6); return d, t, on
    outer = lambda p, n: (n[:, 0] * p[:, 0] + n[:, 2] * (p[:, 2] + .03)) > 0
    def folds(p, n, o):
        on = (o[:, 0] < .5) * outer(p, n); d, t, k = gill(p); flap = np.where((t > -.9) & (t < 4.4), 1 - (t % 1), 0) * sstep(-.9, -.3, t) * sstep(4.5, 4, t); return on * k * (.0042 * flap - .0035 * np.exp(-(d / .0022)**2)) + (o[:, 0] < .5) * .0006 * (fbm(p, 70, 5, 3) - .5) * 2
    push(body, folds); bits = [body]
    for sg in (1, -1):
        bits.append(orb(5, (sg * .0325, .4425, .012), (.004, .0045, .0045)))
        for i, y in enumerate((.362, .338, .314, .29, .267)):  # the pale arches of the gills
            f = lambda a: float(np.interp(y, [t[0] for t in throat][::-1], [t[a] for t in throat][::-1])); z0, w, h = f(1), f(2), f(3); an = np.linspace(-1.56, 1.35, 11)
            bits.append(tube(6, [(sg * w * .985 * math.cos(a), y + .012 * math.sin(a) + .012 * (1 - math.cos(a)), z0 + h * .985 * math.sin(a)) for a in an], [.0012] + [.0042] * 9 + [.0012], nu=8, n=26))
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; ax = np.abs(x); body = (k.part < .5).astype(float); long = p * [1, .35, 1]
        f = lambda a: np.interp(y, [t[0] for t in throat][::-1], [t[a] for t in throat][::-1]); rr = np.hypot(ax / (f(2) + .002), (z - f(1)) / (f(3) + .002)); inner = body * (y > .222) * (y < .47) * (rr < 1.06) * (z < .0) * (~outer(p, n) | (n[:, 2] * (z - f(1)) + n[:, 0] * x < 0))
        b = fbm(p, 9, 2, 5); t = fbm(long, 26, 3, 4); base = mix(np.broadcast_to(hexc('#4d473e'), p.shape), hexc('#6d665a'), t); base = over(base, '#8f8877', .7 * sstep(.52, .66, b) * (.5 + t)); base = over(base, '#332f2a', .7 * sstep(.47, .34, b)); low = sstep(-.02, -.08, z) * sstep(.55, .35, fbm(p, 12, 11) * .8 + .1); base = over(base, '#a9a392', .55 * low)
        speck = sstep(.3, .16, cells(p, 75, 4)) * sstep(.45, .6, fbm(p, 14, 8)); base = over(base, '#b4ad9b', .5 * speck); fleck = sstep(.52, .6, fbm(p * [1, .25, 1], 90, 15, 3)); base = over(base, '#9a9382', .28 * fleck); c = base
        under = sstep(.1, -.15, n[:, 2]); fin = base * .86; pale = mix(np.broadcast_to(hexc('#b9b5a6'), p.shape), hexc('#8b8576'), sstep(.4, .65, fbm(p, 20, 9)))
        for part in (1, 2, 3, 4): col = fin + (pale - fin) * (under * .75 * (part in (1, 3)))[:, None]; col = over(col, '#2c2925', .6 * sstep(.75, 1, k.v)); c = c + (col - c) * (k.of(part) * sstep(.03, .15, k.v))[:, None]
        d, _, g = gill(p); g = g * body * (1 - inner) * outer(p, n); c = over(c, '#171413', .95 * np.exp(-(d / .0016)**4) * g); c = over(c, '#241f1c', .45 * np.exp(-(d / .0045)**2) * g)
        # Inside the mouth it is white, with dark bristles between the arches.
        white = mix(np.broadcast_to(hexc('#e6e7e0'), p.shape), hexc('#bcbfb6'), fbm(p, 30, 4)); rak = sstep(.385, .37, y) * sstep(.235, .25, y) * sstep(.02, .03, ax); white = over(white, '#4b2f2b', .85 * rak * (.75 + .25 * np.sin(z * 1500))); white = over(white, '#1f1817', sstep(.27, .232, y)); white = over(white, '#8f8a80', .4 * sstep(.5, .62, fbm(p, 45, 7)) * sstep(.37, .385, y)); c = c + (white - c) * inner[:, None]
        edge = body * (y > .375) * (z < -.014) * sstep(-.0045, -.002, y - rim(z)); c = over(c, '#dcddd4', edge); arch = k.of(6); c = over(c, '#eceee8', arch); c = over(c, '#a4a79e', arch * .5 * sstep(.3, .247, y)); eye = k.of(5); c = over(c, '#1f1c19', .8 * body * near(p, (.033, .4425, .012), .0068)); ec = mix(np.broadcast_to(hexc('#07080a'), p.shape), hexc('#4d4a42'), sstep(.24, .3, k.u)); c = c + (ec - c) * eye[:, None]
        h = .0005 * fbm(p, 300, 3, 2) + .001 * fbm(long, 55, 4, 3) - .0016 * np.exp(-(d / .0016)**2) * g; r = .55 + .1 * fbm(p, 20, 7); r = r * (1 - eye) + .14 * eye; return c, h * (1 - eye) * (1 - arch), r
    return finish(name, high, paint, detail=lambda p: np.maximum(.45 * sstep(.24, .34, p[:, 1]), .6 * ((np.abs(p[:, 0]) > .092) | (p[:, 2] > .084) | (p[:, 1] < -.34) | (p[:, 1] < -.05) & (p[:, 1] > -.16) & (p[:, 2] < -.055) | (p[:, 2] < -.09) & (p[:, 1] < .18))))


# --- small whales -------------------------------------------------------------------------------------
def line_to(path):
    """How far each point is, seen from the side, from a line of (y, z) places."""
    def f(p):
        best = np.full(len(p), 9.); q = p[:, 1:]
        for a, b in zip(np.array(path), np.array(path)[1:]): t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); best = np.minimum(best, np.linalg.norm(q - a - t[:, None] * (b - a), axis=1))
        return best
    return f


def small_whale(name, loft, lumps, flipper, fluke, ridge, lip, eye, blow, creases, colour, eye_r=.0042, voxel=.0017):
    W, U, D, C = loft; m = Clay((-.11, -.43, -.12), (.11, .53, .12), voxel); m.loft((.5, -.42), W, U, D, C, 2.05)
    for c, r, k, mirror in lumps: m.ball(c, r, k, mirror=mirror)
    top = lambda y: curve(C, np.clip((.5 - y) / .92, 0, 1)) + curve(U, np.clip((.5 - y) / .92, 0, 1))
    y0, y1, high_, peak = ridge  # a low keel along the back, in place of a fin
    def keel(X, Y, Z):
        X, Y, Z = np.broadcast_arrays(X, Y, Z); q = np.interp(Y, [y1, peak, y0], [0, 1, 0])**2; t = top(Y.ravel()).reshape(Y.shape); return np.maximum(np.abs(X) - .006 * np.clip(1.15 - (Z - t) / (high_ + 1e-6), .25, 1), (Z - t - high_ * q + .014 * (1 - q)) * .8)
    m.put(keel, V(-.02, y1, -.01), V(.02, y0, .12), .012)
    body = m.mesh(name); fuse(body, blade('pec', 1, flipper, mirror=True, tip=.2) + blade('fluke', 2, fluke, mirror=True), .013, 14)
    mouth = line_to(lip); near_mouth = lambda p: sstep(lip[-1][0] - .004, lip[-1][0] + .004, p[:, 1])
    hole = lambda p: np.hypot(p[:, 0], (p[:, 1] - blow - 60 * p[:, 0]**2) * 1.0)
    def folds(p, n, o):
        on = o[:, 0] < .5; d = mouth(p); g = -.0019 * np.exp(-(d / .0016)**2) * near_mouth(p) + .0011 * np.exp(-((d - .0042) / .0028)**2) * near_mouth(p)
        for y, w, a in creases: g = g - .0016 * np.exp(-((p[:, 1] - y - a * p[:, 2] - .004 * (fbm(p, 14, 3) - .5)) / w)**2) * sstep(.06, .01, p[:, 2])
        b = np.hypot(p[:, 0] / 1.9, p[:, 1] - blow - 25 * p[:, 0]**2); return on * (g - .0022 * np.exp(-(b / .0026)**2) * (p[:, 2] > 0) + .0009 * (fbm(p * [1, .35, 1], 15, 8, 3) - .5) * 2)
    push(body, folds); ex = skin(body, *eye, .003); bits = [body]
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - eye_r * .45), *eye), (eye_r * .8, eye_r, eye_r), turn=sg * 12))
    def paint(k):
        p, n = k.p, k.n; body = (k.part < .5).astype(float); d = mouth(p); sym = p * [1, 1, 1]; sym[:, 0] = np.abs(sym[:, 0]); c = colour(k, body); c = over(c, '#4a3a3a', .8 * body * near_mouth(p) * sstep(.0014, .0003, d))
        b = np.hypot(p[:, 0] / 1.9, p[:, 1] - blow - 25 * p[:, 0]**2); c = over(c, '#2b2728', body * (p[:, 2] > 0) * sstep(.0024, .0009, b)); e = np.linalg.norm((sym - [ex, *eye]) / [1, 1.35, 1], axis=1); c = over(c, '#4d4445', .7 * body * sstep(eye_r * 1.9, eye_r * 1.05, e))
        eyes = k.of(5); ec = mix(np.broadcast_to(hexc('#060607'), p.shape), hexc('#3a2c26'), sstep(.24, .3, k.u)); c = c + (ec - c) * eyes[:, None]
        h = .0003 * fbm(p, 260, 3, 2) + .0007 * fbm(p * [1, .25, 1], 46, 4, 3) - .0008 * np.exp(-(d / .0013)**2) * near_mouth(p) * body; r = .36 + .12 * fbm(p, 18, 7); return c, h * (1 - eyes), r * (1 - eyes) + .1 * eyes
    return finish(name, join(bits), paint, detail=lambda p: np.maximum(.5 * sstep(eye[0] - .035, eye[0] - .005, p[:, 1]), .4 * ((np.abs(p[:, 0]) > .098) | (p[:, 1] < -.4))))


@sculpted('beluga')
def _(name):
    # Delphinapterus leucas: white, with a round, soft forehead over a short beak, a neck that shows, no fin on the back but a
    # low ridge, small broad flippers that curl up at the tip, and tail flukes with a curved rear edge.
    def colour(k, body):
        p, n = k.p, k.n; c = mix(np.broadcast_to(hexc('#f1f1ec'), p.shape), hexc('#dfe3e2'), sstep(.35, .75, fbm(p, 9, 2))); c = over(c, '#cfd3cf', .5 * sstep(.5, .72, fbm(p * [1, .3, 1], 20, 4))); c = over(c, '#e9ddd0', .35 * sstep(.48, .7, fbm(p, 6, 12)))
        edge = (k.of(1) + k.of(2)) * np.maximum(sstep(.86, 1, k.v), sstep(.82, .97, k.u)); c = over(c, '#8d9597', .6 * edge); c = over(c, '#b4babb', .4 * body * np.exp(-(p[:, 0] / .004)**2) * (p[:, 2] > .05) * sstep(.02, -.02, p[:, 1]) * sstep(-.2, -.12, p[:, 1]))
        for a, b in (((.06, .1, .05), (.075, -.02, .03)), ((-.07, .05, .04), (-.05, -.1, .055)), ((.05, -.15, .03), (.03, -.24, .035)), ((-.04, .3, .045), (-.06, .24, .03))): dd, t = along(p * [1, 1, 1], [a, b]); c = over(c, '#a9aeae', .6 * np.exp(-(dd / .0012)**2))
        return c
    return small_whale(name, (
        [(0, .012), (.012, .0195), (.04, .0275), (.09, .041), (.14, .052), (.2, .0575), (.26, .068), (.36, .086), (.48, .091), (.62, .076), (.76, .048), (.88, .025), (1, .011)],
        [(0, .006), (.02, .012), (.05, .017), (.1, .03), (.16, .046), (.22, .053), (.3, .067), (.42, .08), (.52, .08), (.65, .066), (.78, .046), (.9, .028), (1, .014)],
        [(0, .009), (.02, .016), (.05, .024), (.1, .036), (.16, .045), (.22, .052), (.3, .071), (.42, .088), (.52, .088), (.65, .07), (.78, .047), (.9, .026), (1, .012)],
        [(0, -.02), (.1, -.01), (.2, -.002), (.3, 0), (1, .002)]),
        [((0, .437, .013), (.0405, .047, .0405), .022, False), ((0, .39, .012), (.05, .07, .047), .025, False), ((0, .46, -.022), (.026, .036, .015), .014, False), ((.03, .415, -.022), (.022, .04, .024), .016, True)],
        [(0, (.045, .228, -.045), (.05, .165, -.04), .0135), (.35, (.098, .232, -.068), (.098, .142, -.065), .0105), (.7, (.136, .205, -.079), (.128, .136, -.078), .0074), (.93, (.155, .172, -.077), (.146, .141, -.078), .005), (1, (.158, .16, -.074), (.152, .147, -.075), .0035)],
        [(0, (.002, -.375, .003), (.002, -.452, .003), .0105), (.25, (.036, -.402, .003), (.032, -.484, .003), .008), (.6, (.082, -.438, .003), (.074, -.498, .003), .0052), (.9, (.114, -.472, .003), (.106, -.499, .003), .003), (1, (.12, -.486, .003), (.115, -.497, .003), .0018)],
        (.02, -.2, .007, -.06), [(.503, -.0165), (.485, -.0195), (.462, -.0225), (.442, -.02), (.428, -.0125)], (.411, -.001), .392, [(.345, .004, .35), (.328, .0035, .3)], colour)


@sculpted('amazon-river-dolphin')
def _(name):
    # Inia geoffrensis: pink, greyer on the back, with a long thin beak, a round forehead, full cheeks, tiny eyes, a long low
    # ridge on the back, very big flippers like paddles, and wide flukes.
    def colour(k, body):
        p, n = k.p, k.n; y, z = p[:, 1], p[:, 2]; b = fbm(p, 8, 2, 4); c = mix(np.broadcast_to(hexc('#d98a82'), p.shape), hexc('#e8aba0'), sstep(.35, .7, fbm(p, 12, 6))); grey = sstep(-.02, .065, z + (b - .5) * .11) * (1 - .55 * sstep(.28, .36, y)); c = over(c, '#8f8186', .72 * grey); c = over(c, '#efc9bf', .5 * sstep(-.03, -.075, z) * body)
        c = over(c, '#cf7f79', .5 * sstep(.52, .7, fbm(p * [1, .5, 1], 15, 9))); c = over(c, '#756a70', .5 * sstep(.56, .66, fbm(p, 21, 14)) * sstep(-.02, .05, z)); beak = sstep(.35, .38, y); c = over(c, '#e3a39a', .6 * beak); c = over(c, '#8d7d80', .5 * beak * sstep(-.014, -.006, z))
        fins = k.of(1) + k.of(2); c = over(c, '#dd918b', .55 * fins); c = over(c, '#8a7478', .6 * fins * np.maximum(sstep(.8, 1, k.v), sstep(.78, .97, k.u)))
        for a, b_ in (((.055, .06, .05), (.07, -.04, .03)), ((.06, .03, .045), (.07, -.06, .02)), ((-.06, .1, .045), (-.05, -.02, .055)), ((-.05, -.1, .045), (-.05, -.2, .02)), ((.03, .32, .045), (.04, .27, .03))): dd, t = along(p, [a, b_]); c = over(c, '#f3d9d2', .65 * np.exp(-(dd / .0011)**2))
        return c
    return small_whale(name, (
        [(0, .006), (.008, .0115), (.05, .0135), (.11, .0155), (.15, .0205), (.18, .034), (.22, .05), (.27, .058), (.34, .068), (.44, .078), (.55, .073), (.68, .054), (.8, .033), (.92, .018), (1, .01)],
        [(0, .005), (.008, .0085), (.05, .01), (.12, .012), (.16, .017), (.2, .034), (.25, .05), (.32, .06), (.42, .073), (.55, .074), (.68, .06), (.8, .04), (.92, .024), (1, .012)],
        [(0, .005), (.008, .0085), (.05, .0105), (.12, .0135), (.16, .02), (.2, .035), (.25, .049), (.33, .064), (.44, .078), (.56, .072), (.68, .055), (.8, .036), (.92, .021), (1, .011)],
        [(0, -.03), (.1, -.022), (.17, -.014), (.26, -.004), (.4, 0), (1, .003)]),
        [((0, .311, .0265), (.036, .036, .0355), .012, False), ((0, .28, .022), (.041, .04, .0345), .018, False), ((.036, .29, -.02), (.021, .034, .021), .014, True)],
        [(0, (.038, .2, -.04), (.043, .125, -.034), .0135), (.35, (.1, .183, -.066), (.095, .082, -.062), .0105), (.7, (.153, .135, -.085), (.138, .05, -.082), .0074), (.93, (.183, .088, -.094), (.168, .042, -.093), .0046), (1, (.187, .068, -.095), (.178, .048, -.095), .003)],
        [(0, (.002, -.365, .004), (.002, -.452, .004), .0105), (.25, (.04, -.4, .004), (.034, -.468, .004), .008), (.6, (.092, -.445, .004), (.083, -.482, .004), .0052), (.9, (.13, -.481, .004), (.122, -.496, .004), .003), (1, (.137, -.493, .004), (.132, -.499, .004), .0018)],
        (.05, -.27, .026, -.13), [(.505, -.0295), (.45, -.0245), (.39, -.0205), (.34, -.0195), (.315, -.016), (.298, -.0085)], (.2855, .002), .2745, [(.236, .0045, .2), (.215, .004, .25)], colour, .0036, .0016)


# --- reef fish ----------------------------------------------------------------------------------------
def lattice(y, z, size, tall=1.):
    """Rows of scales that lie half over each other. Gives how near a place is to the edge of its scale (0 in the middle to
    1 at the edge), and a number for each scale."""
    u, v = y / size, z / (size * tall); best = np.full(len(u), 9.); who = np.zeros(len(u))
    for k in (0, .5): a, b = np.floor(u + k), np.floor(v + k); d = np.hypot(u + k - a - .5, v + k - b - .5); on = d < best; best[on] = d[on]; who[on] = (a * 131.7 + b * 17.3 + k * 7.1)[on]
    return np.clip(best / .5, 0, 1), who


def reef_fish(name, loft, span, fins, eye, lips, colour, pec, scale=.018, lumps=(), power=1.8, tall=1.15, rays=None, voxel=.0017, gill=None, motion=(.5, 1.), gloss=.36, along=(), extra=None, face=(.075, .045), relief=None, **more):
    """A fish with flat fins. fins: {number: [(stations, settings), ...]}. eye: (y, z, size). lips: the line of the mouth. along: fins that were made from front to back, whose rays cross them the other way. extra: (body) gives more pieces, such as teeth and spines, from number 6.
    face: how far behind the eye the scales begin. relief: (places, directions) lumps or plates on the skin. colour(s) paints it, where s has the place, the kind of skin and the scales. pec: (pivot, axis) of the front fins."""
    W, U, D, C = loft; y0, y1 = span; S_ = lambda y: np.clip((y0 - y) / (y0 - y1), 0, 1)
    reach = max(float(curve(W, np.array([t]))[0]) for t in np.linspace(0, 1, 30)) + .02
    top = max(float((curve(C, np.array([t])) + curve(U, np.array([t])))[0]) for t in np.linspace(0, 1, 40)) + .02; low = min(float((curve(C, np.array([t])) - curve(D, np.array([t])))[0]) for t in np.linspace(0, 1, 40)) - .02
    m = Clay((-reach, y1 - .02, low), (reach, y0 + .025, top), voxel); m.loft(span, W, U, D, C, power)
    for c, r, k, kw in lumps: m.ball(c, r, k, **kw)
    body = m.mesh(name); fuse(body, [b for n, f in fins.items() for st, kw in f for b in blade('fin', n + .25, st, **kw)], .006, 8)  # .25: thin fins are painted from their own surface
    mouth = line_to(lips); near_mouth = lambda p: sstep(lips[-1][0] - .003, lips[-1][0] + .003, p[:, 1]); cheek = line_to(gill) if gill else (lambda p: np.full(len(p), 9.)); rays = rays or {}
    def folds(p, n, o):
        on = o[:, 0] < .5; g = on * (-.0022 * np.exp(-(mouth(p) / .0017)**2) * near_mouth(p) + .0014 * np.exp(-((mouth(p) - .005) / .003)**2) * near_mouth(p) - .0018 * np.exp(-(cheek(p) / .0022)**2)); return g + (on * relief(p, n) if relief else 0)
    push(body, folds); ex = skin(body, eye[0], eye[1], .004); bits = [body]; er = eye[2]
    for sg in (1, -1): bits.append(orb(5, (sg * (ex - er * .32), eye[0], eye[1]), (er * .62, er, er)))
    if extra: bits += extra(body)
    def paint(k):
        p, n = k.p, k.n; sym = p * [1, 1, 1]; sym[:, 0] = np.abs(sym[:, 0]); s = type('S', (), {})(); s.p, s.n, s.sym, s.k = p, n, sym, k; s.x, s.y, s.z = sym.T; s.body = (k.part < .03).astype(float); s.edge, s.who = lattice(p[:, 1] + .004 * fbm(p, 9, 2), p[:, 2], scale, tall); s.s = S_(s.y); s.up = (s.z - curve(C, s.s)) / np.where(s.z > curve(C, s.s), curve(U, s.s), curve(D, s.s))
        side = sstep(.8, 1.0, s.x / np.maximum(curve(W, s.s), 1e-4)); box = {i: np.array([q[1:] for st, _ in f for e in st for q in (e[1], e[2])]) for i, f in fins.items()}; inside = lambda i: np.all((p[:, 1:] > box[i].min(0) - .02) & (p[:, 1:] < box[i].max(0) + .02), axis=1); s.fin = lambda i: (np.abs(k.part - i - .25) < .3) * inside(i) * (side if i == 1 else 1.)  # where a fin joins the body, its number runs through those of other fins
        s.head = sstep(eye[0] - face[0], eye[0] - face[1], s.y + .05 * s.up); ray = np.zeros(len(p))
        for i in fins: ray = ray + s.fin(i) * np.abs(np.sin((k.v if i in along else k.u) * PI * rays.get(i, 22)))**2
        s.ray = ray; c = colour(s); c = over(c, '#150f12', .85 * s.body * near_mouth(p) * sstep(.0016, .0004, mouth(p))); c = over(c, '#0b0a10', .4 * s.body * sstep(.003, .0006, cheek(p)))
        r = np.linalg.norm((sym[:, 1:] - eye[:2]), axis=1); c = over(c, '#15121a', .7 * s.body * sstep(er * 1.28, er * 1.05, r)); eyes = k.of(5); ec = mix(np.broadcast_to(hexc('#050507'), p.shape), hexc(getattr(s, 'iris', '#8a6a2c')), sstep(.17, .2, k.u)); ec = over(ec, '#120e0c', sstep(.34, .42, k.u)); c = c + (ec - c) * eyes[:, None]
        scaly = s.body * (1 - s.head); h = scaly * .0016 * (1 - s.edge**2) + s.body * s.head * .0004 * fbm(p, 190, 3) + .0016 * ray * (1 - s.body); ro = gloss + .1 * fbm(p, 24, 7) + .08 * s.edge * scaly; return c, h * (1 - eyes), ro * (1 - eyes) + .08 * eyes
    J = Joints(); piv, axis = pec; J.add('pecr', piv, axis, amp=motion[0] * .7, bias=motion[0] * .6, freq=motion[1]); J.add('pecl', V(*piv) * [-1, 1, 1], V(*axis) * [1, -1, -1], amp=motion[0] * .7, bias=motion[0] * .6, freq=motion[1], phase=.5)
    half = lambda p: curve(W, S_(p[:, 1]))
    def moves(p):
        out = np.zeros((len(p), 3)); st = [s for s in fins[1][0][0]]; A, B = V(*st[0][1]), V(*st[-1][1]); E = V(*st[-1][2]); mid = (V(*st[0][1]) + V(*st[0][2])) / 2; end = (B + E) / 2; q = p * [1, 1, 1]
        for sg, s in ((1, 'pecr'), (-1, 'pecl')): w = (p - mid * [sg, 1, 1]) @ ((end - mid) * [sg, 1, 1]) / ((end - mid) @ (end - mid)); off = np.linalg.norm(p - mid * [sg, 1, 1] - w[:, None] * (end - mid) * [sg, 1, 1], axis=1); on = (p[:, 0] * sg > half(p) + .003) & (w > .1) & (off < .12); g = J.weigh(w, [(.1, .3, s)]); out[on] = g[on]
        return out
    return finish(name, join(bits), paint, .4, .5, unwrapped=lambda ob: lib.flatten(pick(ob), True, (1.25, 8.25)), rig=(J, moves), detail=lambda p: np.maximum.reduce([.35 * sstep(eye[0] - .06, eye[0], p[:, 1]), .5 * ((p[:, 2] > curve(C, S_(p[:, 1])) + curve(U, S_(p[:, 1])) + .012) | (p[:, 2] < curve(C, S_(p[:, 1])) - curve(D, S_(p[:, 1])) - .012) | (p[:, 1] < y1 - .03)), .9 * (np.abs(p[:, 0]) > half(p) + .006)]), **more)


@sculpted('king-angelfish')
def _(name):
    # Holacanthus passer: a deep, flat body, dark blue with a bright edge to each scale, one white bar behind the head, a
    # yellow tail, orange edges on the long trailing back fins, and white belly fins as on a male.
    fins = {
        1: [([(0, (.05, .222, -.032), (.05, .206, -.082), .0042), (.4, (.078, .158, -.012), (.076, .144, -.1), .0028), (.8, (.1, .088, -.016), (.094, .084, -.106), .0019), (1, (.108, .056, -.034), (.102, .056, -.09), .0014)], dict(mirror=True, tip=.3, nu=36, nv=30))],
        2: [([(0, (0, .27, .1), (0, -.27, .03), .006), (.3, (0, .17, .208), (0, -.292, .09), .0042), (.6, (0, .0, .245), (0, -.31, .155), .003), (.88, (0, -.22, .282), (0, -.345, .256), .002), (1, (0, -.335, .302), (0, -.37, .3), .0013)], dict(tip=.03))],
        3: [([(0, (0, .03, -.13), (0, -.27, -.03), .006), (.3, (0, -.04, -.208), (0, -.292, -.09), .0042), (.6, (0, -.13, -.236), (0, -.31, -.155), .003), (.88, (0, -.262, -.268), (0, -.345, -.246), .002), (1, (0, -.34, -.286), (0, -.37, -.283), .0013)], dict(tip=.03)),
            ],
        4: [([(0, (0, -.25, .042), (0, -.25, -.042), .008), (.3, (0, -.325, .068), (0, -.325, -.068), .0045), (.75, (0, -.43, .104), (0, -.43, -.104), .0026), (.95, (0, -.488, .118), (0, -.488, -.118), .0016), (1, (0, -.5, .11), (0, -.5, -.11), .0012)], dict(tip=.03))],
        8: [([(0, (.014, .2, -.155), (.014, .15, -.165), .005), (.5, (.024, .115, -.222), (.024, .075, -.205), .003), (1, (.032, .012, -.262), (.032, .0, -.256), .0014)], dict(mirror=True, tip=.05, nu=26, nv=30))]}
    def colour(s):
        y, z, p = s.y, s.z, s.p; c = mix(np.broadcast_to(hexc('#1d1c4c'), p.shape), hexc('#2b2a6e'), fbm(p, 7, 2)); c = over(c, '#14133a', .5 * sstep(.05, -.2, y)); c = over(c, '#4b57b4', s.body * (1 - s.head) * sstep(.55, .95, s.edge) * .75); c = over(c, '#232c8e', .6 * s.head * s.body); c = over(c, '#3a53d0', .8 * s.head * s.body * sstep(.25, .12, cells(s.sym, 70, 3)) * sstep(.05, .16, z))
        bar = np.abs(y - (.168 + .10 * (z - .08) + .25 * (z - .06)**2)) / (.0125 * np.interp(z, [-.03, .03, .16, .2], [.5, 1, 1.1, .7])); c = over(c, '#f4f6fb', s.body * sstep(1.05, .85, bar) * sstep(-.035, -.015, z) * sstep(.185, .17, z)); c = over(c, '#3d63ea', .7 * s.body * sstep(.5, .1, np.abs(bar - 1.25)) * sstep(-.035, -.015, z) * sstep(.185, .17, z))
        c = over(c, '#f2b51f', s.body * sstep(.013, .008, np.hypot(y - .405, (z + .062) * 1.3))); c = over(c, '#e8842a', .85 * s.body * sstep(.84, .97, s.up) * sstep(.12, .2, y) * sstep(.325, .26, y)); c = over(c, '#f0c23a', .75 * s.body * sstep(.022, .014, np.hypot(y - .485, z + .02)))
        v, u = s.k.v, s.k.u; back = s.fin(2) + s.fin(3); f = over(c, '#1c1b52', .75 * sstep(0, .1, v)); f = over(f, '#6a3a5a', .35 * s.ray); f = over(f, '#f08a2e', .92 * sstep(.15, .07, u) * sstep(.05, .15, v)); f = over(f, '#3f6df2', .95 * np.maximum(sstep(.045, .02, u), sstep(.95, .98, u))); c = c + (f - c) * (back * sstep(0, .05, v))[:, None]
        t = mix(np.broadcast_to(hexc('#f2a914'), p.shape), hexc('#ffc93a'), s.ray * .7 + .2 * fbm(p, 20, 3)); t = over(t, '#ef7f1a', .5 * np.maximum(sstep(.06, .02, u), sstep(.94, .98, u))); c = c + (t - c) * (s.fin(4) * sstep(.05, .2, v))[:, None]; c = c + (t - c) * (s.body * sstep(-.262, -.278, y))[:, None]
        g = over(t, '#26307e', sstep(.36, .2, v + .15 * s.ray)); c = c + (g - c) * s.fin(1)[:, None]; w = mix(np.broadcast_to(hexc('#dfe7f2'), p.shape), hexc('#ffffff'), s.ray); w = over(w, '#3b4fb6', .8 * sstep(.2, .02, v)); c = c + (w - c) * s.fin(8)[:, None]; s.iris = '#b5762a'; return c
    return reef_fish(name, (
        [(0, .009), (.02, .016), (.06, .028), (.14, .045), (.26, .058), (.4, .061), (.58, .051), (.78, .032), (.91, .0175), (1, .0115)],
        [(0, .012), (.02, .027), (.05, .063), (.12, .12), (.22, .165), (.36, .197), (.5, .204), (.68, .183), (.83, .128), (.93, .072), (1, .05)],
        [(0, .012), (.02, .021), (.05, .043), (.12, .087), (.22, .131), (.36, .167), (.5, .186), (.68, .17), (.83, .118), (.93, .067), (1, .046)],
        [(0, -.022), (.1, -.012), (.3, 0), (1, 0)]), (.5, -.29), fins, (.388, .036, .0175), [(.51, -.024), (.488, -.0275), (.472, -.034), (.464, -.042)], colour, ((.052, .214, -.057), (0, .12, 1)), gill=[(.3, .075), (.283, .03), (.277, -.02), (.284, -.07), (.31, -.105)], lumps=[((0, .488, -.022), (.014, .02, .018), .008, {})])


# --- marine iguana ------------------------------------------------------------------------------------
@sculpted('marine-iguana')
def _(name):
    # Amblyrhynchus cristatus: a short blunt head with bony bumps on it, a crest of pale spines from the neck to the tail, a
    # stout body, strong splayed legs with long claws, and a long tail that is flat from side to side.
    G = -.072; at = lambda y: np.clip(.5 - y, 0, 1)
    W = [(0, .014), (.008, .0235), (.025, .0295), (.055, .0315), (.085, .035), (.12, .0335), (.16, .0385), (.22, .05), (.3, .056), (.37, .046), (.43, .03), (.5, .0195), (.7, .0105), (.9, .006), (1, .003)]
    U = [(0, .012), (.008, .0215), (.025, .0285), (.05, .032), (.085, .0315), (.12, .031), (.16, .034), (.25, .041), (.34, .039), (.42, .031), (.5, .027), (.7, .0235), (.9, .015), (1, .004)]
    D = [(0, .01), (.008, .0165), (.025, .021), (.055, .026), (.085, .0305), (.12, .032), (.16, .037), (.25, .042), (.34, .038), (.42, .029), (.5, .024), (.7, .0205), (.9, .013), (1, .004)]
    C = [(0, .033), (.08, .031), (.16, .0155), (.27, 0), (.45, -.006), (.7, -.02), (1, -.045)]
    m = Clay((-.16, -.52, -.085), (.16, .52, .08), .00165); m.loft((.5, -.5), W, U, D, C, 2.1)
    arm = [(.03, .305, -.006), (.083, .292, -.018), (.093, .322, G + .0115)]; leg = [(.028, .11, -.008), (.083, .143, -.014), (.094, .083, G + .0125)]
    m.ball((.033, .305, -.004), (.024, .032, .026), .016, mirror=True); m.ball((.03, .11, -.008), (.028, .038, .027), .018, mirror=True)
    m.limb(arm, [.0195, .015, .0098], .009, mirror=True); m.limb(leg, [.0235, .0175, .0108], .01, mirror=True); m.ball((.0955, .329, G + .0085), (.0125, .0135, .0078), .006, mirror=True); m.ball((.0975, .089, G + .0085), (.0125, .016, .0078), .006, mirror=True)
    toes = []
    for (x, y), fan in (((.0955, .332), [(-26, .03), (-4, .038), (16, .041), (38, .037), (66, .028)]), ((.098, .095), [(-16, .03), (4, .043), (20, .052), (38, .055), (74, .034)])):
        for a, l in fan:
            d = V(math.sin(math.radians(a)), math.cos(math.radians(a)), 0); s = V(x, y, G + .008); e = s + d * l + V(0, 0, -.0035); m.limb([s, s + d * l * .5 + V(0, 0, .0038), e], [.0056, .0042, .003], .003, mirror=True); toes.append((e, d))
    m.ball((.0185, .452, .0565), (.0095, .018, .006), .006, mirror=True); m.ball((.0345, .4, .018), (.007, .02, .015), .012, mirror=True)  # brows and jowls
    m.ball((.0095, .496, .05), (.0028, .0042, .0028), .002, cut=True, mirror=True)
    body = m.mesh(name); EYE = (.4515, .0465); lip = line_to([(.51, .0235), (.49, .0225), (.47, .0235), (.45, .0225), (.43, .0165)]); mo = lambda p: lip(p) + (p[:, 1] < .43); flank = lambda p: sstep(.43, .36, p[:, 1])
    knobs = lambda p: cells(p * [1, 1, 1], 78, 5)
    def crust(p, n, o):
        crown = sstep(.395, .43, p[:, 1]) * sstep(.034, .05, p[:, 2]); k = sstep(.55, .1, knobs(p)); loose = np.sin(p[:, 1] * 300 + 9 * fbm(p, 16, 3)) * sstep(.33, .36, p[:, 1]) * sstep(.43, .39, p[:, 1]) * sstep(.03, 0, p[:, 2])
        return .0042 * crown * k - .0016 * np.exp(-(mo(p) / .0014)**2) + .0011 * loose + .0016 * (fbm(p, 32, 6, 3) - .5) * flank(p)
    push(body, crust); ex = skin(body, *EYE, .003); bits = [body]; g = np.random.default_rng(5); crest = lambda y: float((curve(C, np.array([at(y)])) + curve(U, np.array([at(y)])))[0])
    for sg in (1, -1):
        bits.append(orb(5, (sg * (ex - .0028), *EYE), (.005, .0058, .0056), turn=sg * 14))
        for e, d in toes: bits.append(cone(6, (e - d * .002) * [sg, 1, 1], (e + d * .0115 + V(0, 0, -.0035)) * [sg, 1, 1], .0027, .65, bend=(0, 0, .0022), nu=7, nv=5))
    y = .408
    while y > -.43:
        h = np.interp(y, [-.43, -.2, .02, .1, .27, .33, .36, .395, .41], [.006, .0105, .014, .019, .022, .018, .034, .037, .02]) * g.uniform(.72, 1.15); lean = np.interp(y, [.0, .3, .4], [.8, .65, .45]); z = crest(y)
        bits.append(cone(7, (g.uniform(-.0012, .0012), y, z - .003), (g.uniform(-.004, .004) * (h > .02), y - h * lean, z + h * .85), h * .17 + .0017, .6, bend=(0, h * .1, 0), nu=7, nv=5, side=V(1, 0, 0))); y -= np.interp(h, [.005, .032], [.0092, .0075])
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; sym = np.stack([np.abs(x), y, z], 1); b = fbm(p, 9, 2, 4); c = mix(np.broadcast_to(hexc('#2b2927'), p.shape), hexc('#4a4742'), sstep(.3, .75, fbm(p, 20, 4))); c = over(c, '#6f6b62', .55 * sstep(.52, .68, b) * sstep(-.5, .5, n[:, 2])); c = over(c, '#6b4634', .5 * sstep(.5, .7, fbm(p, 7, 9)) * flank(p) * sstep(.03, -.02, z)); c = over(c, '#1b1a1a', .6 * sstep(.56, .7, fbm(p, 15, 12)))
        grain = cells(p, 300, 3); c = c * (.78 + .5 * sstep(.5, .1, grain))[:, None]; crown = sstep(.395, .43, y + .02 * (fbm(p, 30, 2) - .5)) * sstep(.028, .05, z); c = over(c, '#b9b3a3', .62 * crown * sstep(.6, .2, knobs(p)) * (.5 + fbm(p, 40, 8))); c = over(c, '#8d8779', .3 * sstep(.43, .47, y)); c = over(c, '#1c1b1a', .7 * sstep(G + .03, G + .012, z)); c = over(c, '#57524a', .4 * sstep(.0, -.6, n[:, 2]) * flank(p) * (np.abs(x) < .05))
        c = over(c, '#121111', .9 * sstep(.0016, .0006, mo(p)) * (k.part < .5)); c = over(c, '#0c0b0b', near(p, (.0095, .497, .05), .0042)); r_ = np.linalg.norm(sym - [ex, *EYE], axis=1); c = over(c, '#1a1817', .8 * sstep(.0095, .0068, r_) * (k.part < .5))
        eyes, claw, spine = k.of(5), k.of(6), k.of(7); ec = mix(np.broadcast_to(hexc('#060505'), p.shape), hexc('#5b3a20'), sstep(.15, .2, k.u)); ec = over(ec, '#120d0a', sstep(.36, .42, k.u)); c = c + (ec - c) * eyes[:, None]; c = over(c, '#161413', claw); sp = mix(np.broadcast_to(hexc('#7d6e52'), p.shape), hexc('#dccfa8'), sstep(.15, .7, k.u)); sp = over(sp, '#5d5240', .5 * sstep(.55, .7, fbm(p, 60, 6))); c = c + (sp - c) * spine[:, None]
        skin_ = (1 - eyes) * (1 - claw) * (1 - spine); h = skin_ * .0005 * sstep(.6, .1, grain) + spine * .0004 * fbm(p, 150, 3); return c, h, skin_ * (.62 + .1 * fbm(p, 30, 7)) + .08 * eyes + .35 * claw + .5 * spine

    # It swims with its tail alone, and folds its legs back along its sides. On rock all four legs stand.
    J = Joints(); J.add('t1', (0, .07, -.006), (0, 0, 1), amp=.16, rest=.1); J.add('t2', (0, -.1, -.015), (0, 0, 1), 't1', amp=.3, phase=-.9, rest=.22); J.add('t3', (0, -.27, -.025), (0, 0, 1), 't2', amp=.42, phase=-1.8, rest=.3); J.add('head', (0, .365, .015), (0, 0, 1), amp=-.07, phase=.4)
    limbs = []
    for sg, s in ((1, 'r'), (-1, 'l')):
        M = [sg, 1, 1]; J.add('a' + s, V(*arm[0]) * M, (0, 0, 1), amp=sg * .05, bias=sg * -1.25); J.add('b' + s, V(*arm[1]) * M, (0, 1, 0), 'a' + s, bias=sg * -1.05); J.add('c' + s, V(*arm[2]) * M, (0, 0, 1), 'b' + s, bias=sg * -.9)
        J.add('d' + s, V(*leg[0]) * M, (0, 0, 1), amp=sg * .05, phase=1, bias=sg * -1.15); J.add('e' + s, V(*leg[1]) * M, (0, -1, 1), 'd' + s, bias=sg * 1.3); J.add('f' + s, V(*leg[2]) * M, (1, 0, 0), 'e' + s, bias=-1.9)
        limbs += [(sg, arm + [(.102, .372, G + .006)], 'a' + s, 'b' + s, 'c' + s), (sg, leg + [(.114, .148, G + .006)], 'd' + s, 'e' + s, 'f' + s)]
    def moves(p):
        out = J.weigh(-p[:, 1], [(-.1, -.02, 't1'), (.06, .15, 't2'), (.23, .32, 't3')]); h = J.weigh(p[:, 1], [(.35, .4, 'head')]); on = p[:, 1] > .3; out[on] = h[on]
        for sg, path, a, b, c_ in limbs:
            q = np.array(path) * [sg, 1, 1]; L = np.linalg.norm(np.diff(q, axis=0), axis=1); T = np.cumsum(L) / L.sum(); d, t = along(p, q); lane = (p[:, 0] * sg > .035) & (d < .052) & ((np.abs(p[:, 0]) > curve(W, at(p[:, 1])) - .004) | (p[:, 2] < -.046)); w = J.weigh(t, [(T[0] * .3, T[0] * .72, a), (T[0] - .05, T[0] + .05, b), (T[1] - .03, T[1] + .05, c_)]); out[lane] = w[lane]
        return out
    fine = lambda p: np.maximum(.6 * sstep(.38, .42, p[:, 1]), .65 * sstep(G + .025, G + .014, p[:, 2]))
    return finish(name, high, paint, .6, .55, rig=(J, moves), detail=fine)


# --- shells -------------------------------------------------------------------------------------------
def coil(centre, tip, R, r, turns, grow, high, n=40):
    """The middle line of a coiled shell that opens downwards at the front, and its radius. tip: the way the point of the shell
    faces. grow: how many times bigger it gets with each turn. Seen from its point it turns clockwise, as nearly all snails do."""
    ax = V(*tip) / np.linalg.norm(tip); e1 = V(0, 1, 0) - ax[1] * ax; e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); e2 *= -1 if e2[2] > 0 else 1
    a = np.linspace(-2 * PI * turns, 0, int(n * turns)); k = grow**(a / (2 * PI)); return np.array(centre) + (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2) * R * k[:, None] + ax * (high * (1 - k))[:, None], r * k


def turn_at(path, turns, centre, tip):
    """Gives how many turns before the opening a place is. v: how far along the line it is. The angle round the shell is measured,
    so that it is also right at the round end, which goes on past the line."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); ax = V(*tip) / np.linalg.norm(tip); e1 = V(0, 1, 0) - ax[1] * ax; e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); e2 *= -1 if e2[2] > 0 else 1
    def f(p, v): q = p - centre; a = np.arctan2(q @ e2, q @ e1) / (2 * PI); return np.round(np.interp(v, s / s[-1], np.linspace(turns, 0, len(path))) + a) - a
    return f


@sculpted('vent-snail')
def _(name):
    # Peltospira smaragdina, from the type specimen in Paris: a round shell that grows very fast, so that nearly all of it is
    # the last turn, with a tiny spire, strong ribs across it, and a green and bronze shine.
    P, r = coil((-.02, -.1, .0), (.78, -.42, .3), .185, .265, 2.3, 4.2, .25, 60); m = Clay((-.4, -.52, -.29), (.42, .52, .34), .0036); m.rope(1, P, r, .004); E_ = P[-1]; G = -.235
    m.put(lambda X, Y, Z: Z + .165 - .1 * np.maximum(0, -(Y + .05)) * 0, V(-.4, -.52, -.29), V(.42, .52, -.16), .012, cut=True)
    m.ball((E_[0], E_[1] - .03, -.17), (.215, .235, .12), .012, cut=True)
    body = m.mesh(name); at = turn_at(P, 2.3, (-.02, -.1, .0), (.78, -.42, .3)); rib = lambda p, v: np.abs(((at(p, v) * 34) % 1) - .5) * 2
    push(body, lambda p, n, o: .0085 * sstep(.15, .85, rib(p, o[:, 2])) * (o[:, 0] > .5) * np.interp(at(p, o[:, 2]), [0, .8, 1.3], [1, .8, .15]) * sstep(.05, .13, np.linalg.norm(np.cross(p - (-.02, -.1, .0), V(.78, -.42, .3) / .936), axis=1)) * (n[:, 2] > -.9))
    # The animal is another skin, so that it can move by itself.
    q = Clay((-.3, -.5, -.3), (.3, .56, 0), .0036); cy = E_[1] - .03; cx = E_[0]; q.ball((cx, cy - .02, G + .035), (.17, .285, .034), .02); q.ball((cx, cy, G + .085), (.13, .2, .06), .05); q.limb([(cx, cy + .15, G + .075), (cx, cy + .28, G + .085), (cx, cy + .345, G + .06)], [.075, .056, .04], .03, (1, 1, .8))
    q.limb([(cx + .045, cy + .27, G + .1), (cx + .085, cy + .36, G + .105), (cx + .11, cy + .44, G + .085)], [.0165, .0125, .006], .01); q.limb([(cx - .045, cy + .27, G + .1), (cx - .085, cy + .36, G + .105), (cx - .11, cy + .44, G + .085)], [.0165, .0125, .006], .01)
    soft = q.mesh('soft'); tag(soft, 2); high = join([body, soft])
    def paint(k):
        p, n = k.p, k.n; soft = k.of(2); s = 1 - soft; t = at(p, k.v); rb = rib(p, k.v); c = mix(np.broadcast_to(hexc('#5c5f34'), p.shape), hexc('#8c8250'), sstep(.3, .7, fbm(p, 5, 2))); c = over(c, '#466848', .5 * sstep(.45, .65, fbm(p, 7, 5))); c = over(c, '#a07a4a', .45 * sstep(.52, .7, fbm(p, 9, 8))); c = over(c, '#b9ab73', .4 * sstep(.5, 1, rb)); c = over(c, '#2f3520', .65 * sstep(.35, .05, rb)); c = over(c, '#8c6a3c', .7 * sstep(.9, 1.5, t)); c = over(c, '#a5502a', .55 * sstep(.58, .72, fbm(p, 12, 13)) * sstep(-.02, -.16, p[:, 2]))
        ins = s * ((((p - [E_[0], E_[1] - .03, -.17]) / [.225, .245, .13])**2).sum(1) < 1.02); c = over(c, '#8a4f1e', .85 * ins); f = mix(np.broadcast_to(hexc('#d9b9a4'), p.shape), hexc('#c48f7c'), fbm(p, 14, 4)); f = over(f, '#8d5a50', .4 * sstep(.5, .7, fbm(p, 30, 6))); c = c + (f - c) * soft[:, None]
        return c, s * (.0022 * fbm(p, 60, 3, 3)) + soft * .002 * fbm(p, 40, 5), s * (.34 + .15 * fbm(p, 16, 7)) + soft * .45
    J = Joints(); J.add('head', (cx, cy + .17, G + .07), (0, 0, 1), amp=.16, rest=0); J.add('feel1', (cx + .05, cy + .29, G + .1), (0, 0, 1), 'head', amp=.22, phase=1.); J.add('feel2', (cx - .05, cy + .29, G + .1), (0, 0, 1), 'head', amp=.22, phase=2.4)
    def moves(p):
        out = np.zeros((len(p), 3)); low_ = (p[:, 2] < -.1) & (p[:, 1] > cy + .12) & (np.abs(p[:, 0] - cx) < .2); w = J.weigh(p[:, 1], [(cy + .14, cy + .24, 'head')]); out[low_] = w[low_]
        for sg, j in ((1, 'feel1'), (-1, 'feel2')): on = low_ & ((p[:, 0] - cx) * sg > .05) & (p[:, 1] > cy + .29); w = J.weigh(p[:, 1], [(cy + .14, cy + .2, 'head'), (cy + .29, cy + .34, j)]); out[on] = w[on]
        return out
    return finish(name, high, paint, .4, .5, rig=(J, moves))


@sculpted('queen-conch')
def _(name):
    # Aliger gigas: a heavy shell with blunt spikes round its shoulder and up its spire, a wide lip that flares to the right and
    # shines pink below, and two eyes on thick spotted stalks that look out at the front.
    at = lambda y: np.clip(.5 - y, 0, 1)
    W = [(0, .016), (.06, .026), (.16, .052), (.3, .1), (.44, .15), (.54, .183), (.6, .188), (.645, .15), (.69, .118), (.725, .121), (.76, .09), (.8, .069), (.83, .07), (.86, .048), (.895, .034), (.92, .033), (.95, .018), (1, .005)]
    U = [(a, b * .98) for a, b in W]; D = [(a, b * .7) for a, b in W]; C = [(0, -.06), (.3, -.025), (.6, 0), (1, .045)]
    m = Clay((-.26, -.53, -.17), (.42, .53, .3), .0031); m.loft((.5, -.5), W, U, D, C, 2.)
    m.sheet(1, [(0, (.03, .4, -.045), (.1, -.19, .02), .04), (.3, (.13, .44, -.07), (.2, -.27, .0), .027), (.65, (.255, .405, -.105), (.3, -.275, -.055), .018), (.9, (.335, .29, -.118), (.35, -.19, -.095), .0115), (1, (.352, .2, -.118), (.358, -.1, -.1), .0085)], .03, 7, .3, .05, .12)
    mid = lambda y: float(curve(C, np.array([at(y)]))[0]); wide = lambda y: float(curve(W, np.array([at(y)]))[0])
    for y, n_, size, off in ((-.095, 8, .05, .3), (-.222, 8, .026, .1), (-.328, 8, .016, .5), (-.418, 7, .009, .2)):  # the spikes of each turn
        for i in range(n_):
            a = -.25 + (PI + .9) * (i + off) / n_; s = size * (1 if y < -.1 else np.interp(i, [0, 3, 7], [.75, 1.15, .7])); d = V(math.cos(a), -.22, math.sin(a) * .98); b = V(math.cos(a) * wide(y) * .93, y, mid(y) + math.sin(a) * wide(y) * .9)
            if y > -.1 and math.cos(a) > .75: continue
            m.limb([b - d * .01, b + d * s], [s * .5, s * .14], s * .35)
    m.limb([(.075, .4, -.105), (.1, .2, -.105), (.11, 0, -.085), (.07, -.1, -.06)], [.034, .05, .055, .03], .012, cut=True)
    body = m.mesh(name); turned = lambda p: np.arctan2(p[:, 0], p[:, 2] - curve(C, at(p[:, 1]))) / (2 * PI)  # from the top, so that it has no break on either side
    def grain(p, n, o): up = sstep(-.5, .1, n[:, 2]); return up * (.0022 * np.sin(p[:, 1] * 150 + turned(p) * 7) * (o[:, 0] < .5) + .006 * (fbm(p, 16, 3, 4) - .5) + .0045 * (o[:, 0] > .5) * np.sin(o[:, 2] * 40))
    push(body, grain)
    q = Clay((-.05, .1, -.18), (.24, .56, .02), .0026); q.limb([(.1, .12, -.1), (.105, .3, -.105), (.1, .4, -.098)], [.045, .04, .027], .02); q.limb([(.1, .36, -.105), (.095, .44, -.115), (.09, .485, -.135)], [.0235, .019, .0165], .012)
    stalks = (((.125, .34, -.09), (.155, .43, -.07), (.165, .492, -.045)), ((.075, .35, -.09), (.05, .44, -.07), (.045, .505, -.042)))
    for s in stalks: q.limb(s, [.0195, .0165, .0155], .012); q.limb([V(*s[1]) * .5 + V(*s[2]) * .5, V(*s[1]) * .5 + V(*s[2]) * .5 + V(.012, .035, -.014)], [.006, .0035], .006)
    soft = q.mesh('soft'); tag(soft, 2); bits = [body, soft]
    for s in stalks: bits.append(orb(5, V(*s[2]) + V(.004, .008, .003), (.0135, .0135, .0135), turn=62))
    high = join(bits)
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; soft, eye, lip_ = k.of(2), k.of(5), k.of(1); under = sstep(.02, -.42, n[:, 2] + .25 * (fbm(p, 18, 21) - .5)) * (1 - soft) * (1 - eye); t = turned(p); streak = fbm(np.stack([y * .6, t * 6, x * 0], 1), 7, 2, 4)
        c = mix(np.broadcast_to(hexc('#a97c50'), p.shape), hexc('#d8b585'), sstep(.3, .7, fbm(p, 8, 2))); c = over(c, '#a8632f', .6 * sstep(.5, .66, streak)); c = over(c, '#8f7f5e', .45 * sstep(.5, .7, fbm(p, 20, 6))); alga = sstep(.44, .62, fbm(p, 6, 9) + .12 * n[:, 2]); c = over(c, '#6b6e4c', .55 * alga * sstep(.35, .6, fbm(p, 34, 12))); c = over(c, '#efe3c6', .5 * sstep(.55, .75, fbm(p, 26, 15)) * sstep(.1, .8, n[:, 2])); c = over(c, '#b7728a', .4 * sstep(.64, .74, fbm(p, 15, 19)))
        pink = mix(np.broadcast_to(hexc('#e9827c'), p.shape), hexc('#f4b291'), sstep(.1, .33, x)); pink = over(pink, '#f6dca6', .8 * sstep(.3, .36, x + .06 * np.abs(y))); pink = over(pink, '#d9566a', .6 * sstep(.09, .03, np.abs(x - .09))); pink = over(pink, '#e0b184', .8 * sstep(.02, -.05, x)); c = c + (pink - c) * under[:, None]; c = over(c, '#f2dcae', .8 * lip_ * sstep(.9, .97, k.v) * (1 - under))
        f = mix(np.broadcast_to(hexc('#8d8055'), p.shape), hexc('#c4b98c'), sstep(.4, .7, fbm(p, 22, 3))); f = over(f, '#231f18', .9 * sstep(.48, .56, fbm(p * [1, .7, 1], 55, 8, 3))); c = c + (f - c) * soft[:, None]
        r = k.u; e = mix(np.broadcast_to(hexc('#090807'), p.shape), hexc('#e6b64a'), sstep(.14, .17, r)); e = over(e, '#14100c', sstep(.22, .24, r)); e = over(e, '#d9d3b0', sstep(.3, .33, r)); e = over(e, '#2b251b', sstep(.38, .44, r)); c = c + (e - c) * eye[:, None]
        rough_ = (1 - under) * .68 + under * .2; h = (1 - soft) * (1 - eye) * (1 - under) * .0035 * fbm(p, 55, 4, 4) + soft * .0012 * fbm(p, 70, 5); return c, h, rough_ * (1 - soft) * (1 - eye) + .35 * soft + .07 * eye
    # The stalks look about. When it hides, they fold back under the shell.
    J = Joints(); J.add('e1', stalks[0][0], (.3, 0, 1), amp=.16, rest=.75); J.add('e2', stalks[1][0], (.3, 0, 1), amp=.16, phase=1.9, rest=-.9); J.add('nose', (.1, .36, -.105), (1, 0, 0), amp=.12, phase=.7, rest=-.5)
    def moves(p):
        out = np.zeros((len(p), 3)); front = (p[:, 1] > .33) & (p[:, 2] < -.02) & (p[:, 0] > .02) & (p[:, 0] < .2)
        for j, s in zip(('e1', 'e2'), stalks): d, t = along(p, s); on = front & (d < .024); w = J.weigh(t, [(.12, .32, j)]); out[on] = w[on]
        d, t = along(p, [(.1, .36, -.105), (.095, .44, -.115), (.09, .485, -.135)]); on = front & (d < .021) & (out[:, 2] == 0); w = J.weigh(t, [(.15, .45, 'nose')]); out[on] = w[on]; return out
    return finish(name, high, paint, .5, .55, rig=(J, moves), detail=lambda p: .5 * ((p[:, 1] > .36) & (p[:, 0] < .2)))


@sculpted('hermit-crab')
def _(name):
    # Pagurus bernhardus: in a banded winkle shell, with two pairs of long walking legs, a right claw much bigger than the left,
    # rough with small grains, pale eyes on stalks, and long feelers.
    P, r = coil((-.04, -.02, .0), (.66, -.66, .36), .125, .15, 4.2, 1.8, .36, 44); G = -.19
    m = Clay((-.3, -.53, -.22), (.42, .3, .33), .0032); m.rope(1, P, r, .003); E_ = P[-1]; front = V(0, .78, -.62)
    m.limb([P[-10], P[-1], P[-1] + front * .06], [r[-10] * .8, r[-1] * .87, r[-1] * .9], .004, cut=True)
    m.put(lambda X, Y, Z: np.maximum(.045 - ((X - E_[0]) * front[0] + (Y - E_[1]) * front[1] + (Z - E_[2]) * front[2]), np.sqrt((X - E_[0])**2 + (Y - E_[1])**2 + (Z - E_[2])**2) - .26), E_ - .26, E_ + .26, .006, cut=True)
    where = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); where = where / where[-1]; line = lambda v: np.stack([np.interp(v, where, P[:, i]) for i in range(3)], 1)
    shell = m.mesh(name); at = turn_at(P, 4.2, (-.04, -.02, .0), (.66, -.66, .36)); push(shell, lambda p, n, o: .001 * np.sin(at(p, o[:, 2]) * 2 * PI * 26) + .003 * (fbm(p, 18, 4, 3) - .5))
    # The crab itself
    c0 = V(0, .16, -.045); legs = []
    for sg in (1, -1):
        for hip, knee, ankle, toe, f in (((.045, .215, -.06), (.17, .275, .035), (.235, .31, -.085), (.262, .355, G + .004), 0.), ((.055, .17, -.055), (.205, .17, .05), (.29, .165, -.075), (.335, .19, G + .004), PI)): legs.append([V(*a) * [sg, 1, 1] for a in (hip, knee, ankle, toe)] + [sg, f + (0 if sg > 0 else PI)])
    big = [V(.035, .245, -.06), V(.085, .315, -.02), V(.1, .385, -.055)]; small = [V(-.035, .245, -.06), V(-.075, .305, -.03), V(-.085, .355, -.065)]
    q = Clay((-.37, .02, -.21), (.37, .56, .1), .0027); q.ball(c0, (.062, .085, .05), .01); q.limb([c0 + V(0, -.02, 0), c0 + V(0, -.12, -.01)], [.055, .06], .03); q.ball((0, .235, -.055), (.04, .03, .03), .015)
    for a, b, c, d, *_ in legs: q.limb([a, a * .45 + b * .55 + V(0, 0, .012), b], [.016, .0195, .0155], .008); q.limb([b, b * .5 + c * .5, c], [.0155, .0155, .0115], .004); q.limb([c, c * .5 + d * .5 + V(0, .003, 0), d], [.012, .0095, .002], .003)
    for path, k_ in ((big, 1.), (small, .62)):
        a, b, c = path; sg = 1 if k_ == 1 else -1; q.limb([a, a * .5 + b * .5 + V(0, 0, .008), b], [.02 * k_ + .004, .027 * k_ + .003, .027 * k_ + .002], .01); q.limb([b, b * .5 + c * .5, c], [.027 * k_, .032 * k_, .026 * k_], .006)
        t = c + V(-.012 * sg, .0, -.006); q.ball(t + V(0, .05, -.018) * k_, V(.041, .062, .031) * k_, .012 * k_, [('X', -16)]); q.limb([t + V(.018 * sg, .09, -.03) * k_, t + V(.021 * sg, .125, -.043) * k_, t + V(.004 * sg, .155, -.056) * k_], [.021 * k_, .0145 * k_, .004 * k_], .008 * k_); q.limb([t + V(-.021 * sg, .088, -.03) * k_, t + V(-.027 * sg, .122, -.043) * k_, t + V(-.007 * sg, .153, -.056) * k_], [.017 * k_, .0125 * k_, .004 * k_], .003 * k_)
    for sg in (1, -1): q.limb([(sg * .016, .235, -.03), (sg * .026, .262, -.006), (sg * .029, .276, .008)], [.0085, .0072, .0085], .004); q.limb([(sg * .034, .24, -.045), (sg * .045, .27, -.038)], [.0085, .005], .004)
    crab_ = q.mesh('crab'); hand = lambda p: np.minimum(np.linalg.norm((p - (big[2] + V(-.01, .06, -.025))) / [1, 1.6, 1], axis=1) / .06, np.linalg.norm((p - (small[2] + V(.008, .035, -.015))) / [1, 1.6, 1], axis=1) / .04)
    limbs_ = lambda p: np.min([along(p, l[:4])[0] for l in legs] + [along(p, big)[0], along(p, small)[0]], 0)
    push(crab_, lambda p, n, o: .0028 * sstep(.5, .15, cells(p, 105, 3)) * np.maximum(sstep(1.5, .8, hand(p)), .5 * (limbs_(p) < .04)) * (n[:, 2] > -.6)); tag(crab_, 2); bits = [shell, crab_]
    for sg in (1, -1):
        bits.append(orb(5, (sg * .03, .281, .0125), (.0098, .0098, .0098), turn=sg * 52)); bits.append(tube(7, [(sg * .045, .268, -.038), (sg * .1, .36, .0), (sg * .2, .43, .01), (sg * .29, .45, -.03)], [.0032, .0024, .0016, .0009], nu=5, n=24)); bits.append(tube(7, [(sg * .012, .255, -.03), (sg * .016, .3, .01), (sg * .018, .318, .04)], [.0026, .0018, .001], nu=5, n=8))
    high = join(bits)
    def paint(k):
        p, n = k.p, k.n; shell, body, eye, feel = k.of(1), k.of(2), k.of(5), k.of(7); ins = shell * (np.linalg.norm(p - line(k.v), axis=1) < .935 * np.interp(k.v, where, r)) * (k.v > .8)
        ax = V(.66, -.66, .36) / np.linalg.norm((.66, -.66, .36)); lat = ((p - line(k.v)) @ ax) / np.maximum(np.interp(k.v, where, r), 1e-3); band = np.sin(lat * 15 + .5 * fbm(p, 12, 3)); c = mix(np.broadcast_to(hexc('#5f5148'), p.shape), hexc('#8d7a68'), fbm(p, 12, 2)); c = over(c, '#c8b79d', .7 * sstep(.25, .75, band)); c = over(c, '#3a302b', .6 * sstep(-.5, -.95, band)); c = over(c, '#7f8a5a', .45 * sstep(.5, .66, fbm(p, 9, 7)) * sstep(-.3, .5, n[:, 2])); c = over(c, '#c9a5a8', .5 * sstep(.64, .73, fbm(p, 14, 9))); c = over(c, '#e8dcc6', .9 * ins); c = over(c, '#6b4a3a', .7 * ins * sstep(-.04, -.13, (p - E_) @ front))
        b = mix(np.broadcast_to(hexc('#c98a5f'), p.shape), hexc('#e6c9a4'), sstep(.3, .7, fbm(p, 18, 4)))
        for a, kn, an, toe, *_ in legs:
            for s, e, tone in ((a, kn, .0), (kn, an, .5), (an, toe, 1.)): d, v = along(p, [s, e]); on = body * (d < .026); ringed = np.maximum(sstep(.72, .84, v) * sstep(1.02, .95, v), .75 * sstep(.28, .36, v) * sstep(.52, .44, v)); b = over(b, '#a13c22', on * ringed * .85 * (tone < 1)); b = over(b, '#efdcc0', on * (.55 * (1 - ringed) * (tone < 1))); b = over(b, '#b2552c', on * (tone == 1) * .7 * sstep(.15, .5, v)); b = over(b, '#4a2a20', on * (tone == 1) * sstep(.86, .97, v))
        hnd = sstep(1.5, 1.1, hand(p)); grain = sstep(.5, .15, cells(p, 105, 3)); b = over(b, '#b4532b', hnd * .8); b = over(b, '#f0cfa3', hnd * grain * .8); b = over(b, '#efe2cc', hnd * sstep(.02, .05, p[:, 1] - np.where(p[:, 0] > 0, big[2][1] + .1, small[2][1] + .06)) * .75); b = over(b, '#9a4a2c', .6 * sstep(.1, .05, np.linalg.norm((p - c0) / [1, 1.2, 1], axis=1)) * sstep(.45, .6, fbm(p, 30, 6))); b = over(b, '#efd9c2', .5 * sstep(-.1, -.7, n[:, 2])); c = c + (b - c) * body[:, None]
        e = mix(np.broadcast_to(hexc('#0b0d0b'), p.shape), hexc('#cfd79a'), sstep(.17, .22, k.u)); c = c + (e - c) * eye[:, None]; c = over(c, '#a5603a', feel); h = shell * .0025 * fbm(p, 60, 3, 3) * (1 - ins) + body * .0008 * fbm(p, 150, 5); return c, h, shell * (.6 - .35 * ins) + body * .42 + eye * .08 + feel * .5
    J = Joints(); parts = []
    for i, (a, b, c, d, sg, f) in enumerate(legs):
        J.add(f'h{i}', a, (0, 0, 1), amp=.17, phase=f, rest=sg * .35); J.add(f'k{i}', b, (0, sg * -1, 0), f'h{i}', amp=-.16, phase=f + PI / 2, bias=-.06, rest=.35); parts.append(([a, b, c, d], f'h{i}', f'k{i}'))
    for path, j, sg in ((big, 'big', 1), (small, 'small', -1)): J.add(j, path[0], (1, 0, 0), amp=.07, phase=sg, rest=-.12); J.add(j + '2', path[2], (1, 0, 0), j, amp=.1, phase=sg + .6, rest=-.35)
    J.add('face', (0, .24, -.03), (0, 0, 1), amp=.06, phase=.3)
    def moves(p):
        out = np.zeros((len(p), 3)); far = np.full(len(p), .034); face = (p[:, 1] > .248) & (np.abs(p[:, 0]) < .32) & (p[:, 2] > -.045); w = J.weigh(p[:, 1], [(.245, .258, 'face')]); outside = np.linalg.norm(p - E_, axis=1) > 0
        fc = np.minimum(along(p, [(.045, .268, -.038), (.1, .36, .0), (.2, .43, .01), (.29, .45, -.03)])[0], along(p * [-1, 1, 1], [(.045, .268, -.038), (.1, .36, .0), (.2, .43, .01), (.29, .45, -.03)])[0]); stalk = np.minimum(np.linalg.norm(p - [.028, .27, .003], axis=1), np.linalg.norm(p - [-.028, .27, .003], axis=1)); on = face & ((fc < .01) | (stalk < .024) | (np.abs(p[:, 0]) < .02)); out[on] = w[on]; held = on.copy()
        for path, a, b in parts: d, t = along(p, path); L = np.linalg.norm(np.diff(np.array(path), axis=0), axis=1); T = L[0] / L.sum(); near_ = (d < far) & ~held; far = np.where(near_, d, far); w = J.weigh(t, [(.04, .14, a), (T - .035, T + .035, b)]); out[near_] = w[near_]
        for path, j, k_ in ((big, 'big', 1.), (small, 'small', .62)):
            full = list(path) + [path[2] + V(0, .15, -.055) * k_]; d, t = along(p, full); L = np.linalg.norm(np.diff(np.array(full), axis=0), axis=1); T = L[:2].sum() / L.sum(); near_ = (d < .05 * k_ + .008) & (d < far + .012) & ~held & (p[:, 1] > .24); w = J.weigh(t, [(.05, .16, j), (T - .03, T + .05, j + '2')]); out[near_] = w[near_]
        return out
    return finish(name, high, paint, .5, .55, rig=(J, moves), detail=lambda p: .55 * (p[:, 1] > .2), thin=())


# --- hadal sea cucumber -------------------------------------------------------------------------------
@sculpted('hadal-sea-cucumber')
def _(name):
    # An elpidiid, drawn from its close relatives (Scotoplanes, Peniagone and Elpidia): a soft, glassy bag with its gut showing
    # through, six pairs of big tube feet, two pairs of long feelers on its back, and ten short feeding tentacles round the mouth.
    at = lambda y: np.clip((.4 - y) / .84, 0, 1); W = [(0, .035), (.03, .065), (.1, .105), (.25, .145), (.5, .165), (.75, .15), (.9, .11), (.97, .066), (1, .03)]; U = [(0, .035), (.03, .06), (.1, .1), (.25, .135), (.5, .15), (.75, .135), (.9, .095), (.97, .055), (1, .025)]; D = [(0, .04), (.03, .066), (.1, .096), (.25, .112), (.5, .118), (.75, .112), (.9, .085), (.97, .05), (1, .025)]; C = [(0, -.05), (.12, -.01), (.4, .01), (1, -.02)]
    m = Clay((-.34, -.53, -.24), (.34, .54, .36), .0032); m.loft((.4, -.44), W, U, D, C, 2.1); feet = []; backs = []
    for i, y in enumerate((.235, .11, -.015, -.14, -.26, -.36)):
        w = float(curve(W, np.array([at(y)]))[0]); l = (.8, 1, 1.06, 1.06, .95, .75)[i]; f = [(w * .72, y, -.065), (w * .98 + .03 * l, y + .012, -.1), (w * 1.02 + .05 * l, y + .02, -.155), (w * .98 + .05 * l, y + .026, -.2)]; feet.append(f); m.limb(f, [.034, .029 * l, .024 * l, .021 * l], .02, mirror=True)
    for y, d in ((.2, [(.0, 0), (.055, .1), (.125, .175), (.2, .2)]), (-.2, [(0, 0), (-.04, .085), (-.1, .15), (-.17, .17)])):
        f = [(.045 + .055 * i, y + a, .12 + b * .95) for i, (a, b) in enumerate(d)]; backs.append(f); m.limb(f, [.022, .0155, .011, .0065], .018, mirror=True)
    arms = []
    for i in range(5):
        a = .25 + i * .58; e = V(math.sin(a), .0, -math.cos(a) * -1); b = V(math.sin(a) * .04, .385, -.06 + math.cos(a) * .036); t = V(math.sin(a) * .085, .445, -.085 + math.cos(a) * .05); arms.append((b, t)); m.limb([b, (b + t) / 2 + V(0, .014, 0), t], [.0165, .0135, .0125], .008, mirror=True)
        for j in range(4): q = t + V(math.sin(a + (j - 1.5) * .8) * .021, .018 - .004 * (j % 2), math.cos(a + (j - 1.5) * .8) * .021); m.limb([t, q], [.008, .0055], .005, mirror=True)
    body = m.mesh(name); ring = lambda p, path: along(p * [1, 1, 1], path); sym = lambda p: np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
    def soft(p, n, o):
        q = sym(p); g = .004 * (fbm(p, 9, 2, 3) - .5) * 2
        for f in feet: d, t = along(q, f); g = g + .0016 * np.sin(t * 75) * (d < .038) * sstep(.25, .4, t)
        return g - .0025 * sstep(.012, 0, np.abs(q[:, 0] - .0)) * (p[:, 2] > 0) + .0018 * np.sin(p[:, 1] * 95) * sstep(.0, .3, n[:, 2]) * sstep(.3, .2, np.abs(p[:, 1]))
    push(body, soft)
    gut = np.array([(.3, -.02), (.18, .015), (.0, .045), (-.17, .06), (-.29, .045), (-.335, .0), (-.28, -.045), (-.15, -.06), (-.02, -.045), (.07, -.01)]); s_ = np.linspace(0, 1, 60); gut = list(zip(*(curve(list(zip(np.linspace(0, 1, 10), gut[:, i])), s_) for i in (0, 1))))
    def paint(k):
        p, n = k.p, k.n; q = sym(p); c = mix(np.broadcast_to(hexc('#b3a8d4'), p.shape), hexc('#ddd6ea'), sstep(.3, .7, fbm(p, 7, 2, 3))); rim = np.abs(n[:, 0]) ** 2; c = over(c, '#9d92c4', .45 * sstep(.25, .7, fbm(p, 5, 6, 3)) * sstep(.4, -.2, n[:, 2]))
        side = line_to(gut)(p); above = line_to([(y, z * 1.5) for y, z in gut])(np.stack([p[:, 2], p[:, 1], p[:, 0]], 1)); w = np.clip(np.abs(n[:, 0]) * 1.4, 0, 1); d = side * w + above * (1 - w) + .016 * (fbm(p, 13, 9, 3) - .5); trunk = (np.min([along(q, f)[0] - .03 for f in feet + backs], 0) > 0) * sstep(.37, .32, p[:, 1]); g = sstep(.05, .004, d) * trunk * sstep(-.6, -.2, n[:, 2]); c = over(c, '#c8a27a', .62 * g); c = over(c, '#94704f', .5 * sstep(.026, .0, d) * trunk * sstep(-.6, -.2, n[:, 2]) * (.5 + fbm(p, 22, 4)))
        for f in feet: d, t = along(q, f); c = over(c, '#f6f2f8', .7 * (d < .04) * sstep(.3, .6, t)); c = over(c, '#b9a4c9', .5 * (d < .04) * sstep(.9, 1, t))
        for f in backs: d, t = along(q, f); c = over(c, '#f7f4fa', .75 * (d < .03) * sstep(.15, .5, t))
        for b, t_ in arms: c = over(c, '#e6d3c4', .7 * near(p, t_, .04))
        c = over(c, '#f8c9c4', .25 * near(p, (0, .39, -.06), .05)); return c, .0012 * fbm(p, 60, 3, 3), .28 + .1 * fbm(p, 20, 7)
    # Its feet step in waves that run along it, and the feelers on its back sway.
    J = Joints(); legs = []
    for i, f in enumerate(feet):
        for sg, s in ((1, 'r'), (-1, 'l')): J.add(f'f{i}{s}', V(*f[0]) * [sg, 1, 1], (1, 0, 0), amp=.22, phase=i * 1.1 + (0 if sg > 0 else .5)); legs.append((f, sg, f'f{i}{s}', .048))
    for i, f in enumerate(backs):
        for sg, s in ((1, 'r'), (-1, 'l')): J.add(f'b{i}{s}', V(*f[0]) * [sg, 1, 1], (.4, 1, 0), amp=sg * .14, phase=i * 1.7 + (0 if sg > 0 else 1.)); legs.append((f, sg, f'b{i}{s}', .034))
    J.add('mouth', (0, .36, -.05), (1, 0, 0), amp=.12, phase=.5)
    def moves(p):
        out = J.weigh(p[:, 1], [(.34, .41, 'mouth')])
        for f, sg, j, r in legs: d, t = along(p, V(*[(0, 0, 0)]) + np.array(f) * [sg, 1, 1]); on = d < r; w = J.weigh(t, [(.12, .5, j)]); out[on & (t > .1)] = w[on & (t > .1)]
        return out
    return finish(name, body, paint, .35, .35, rig=(J, moves))


# --- amphipods ----------------------------------------------------------------------------------------
def amphipod(name, spiny):
    """An arched body flat from side to side, in overlapping rings, with plates that hang over the legs. spiny: the one from Lake Baikal."""
    cone = lambda *a, **k: sculpt.cone(*a, **k, cap=False)
    L = .74; at = lambda y: np.clip((.34 - y) / L, 0, 1); k_ = 1.12 if spiny else 1.
    W = [(0, .03), (.05, .047), (.18, .07 * k_), (.42, .084 * k_), (.62, .07 * k_), (.78, .05), (.92, .031), (1, .012)]; U = [(0, .03), (.05, .05), (.18, .075), (.42, .1 if not spiny else .088), (.62, .088 if not spiny else .078), (.78, .062), (.92, .038), (1, .013)]; D = [(0, .034), (.05, .05), (.18, .07), (.42, .088), (.62, .076), (.78, .055), (.92, .034), (1, .012)]
    C = [(0, -.05), (.14, -.01), (.42, .05), (.66, .035), (.84, -.035), (1, -.12)] if not spiny else [(0, -.02), (.14, 0), (.42, .035), (.66, .035), (.84, .005), (1, -.045)]; c_ = lambda K, y: float(curve(K, np.array([at(y)]))[0])
    m = Clay((-.13, -.48, -.2), (.13, .42, .2), .0026); m.loft((.34, .34 - L), W, U, D, C, 2.)
    joints_ = [.27 - .0605 * i for i in range(8)] + [-.214 - .052 * i for i in range(4)]  # where each ring ends
    mids = [.24 - .0605 * i for i in range(7)]
    for i, y in enumerate(mids):  # the plates over the legs
        h = (.046, .054, .06, .066, .05, .042, .036)[i] * (1 if not spiny else .8); m.ball((c_(W, y) * .9, y + .004, c_(C, y) - c_(D, y) * .62), (.0125, .031, h), .008, [('Y', -10)], mirror=True)
    for i, y in enumerate((-.19, -.243, -.295)): m.ball((c_(W, y) * .85, y, c_(C, y) - c_(D, y) * .55), (.011, .03, .04 - .004 * i), .008, mirror=True)
    m.ball((0, .345, c_(C, .34) - .012), (.022, .02, .026), .012)
    body = m.mesh(name); gaps = np.array(joints_)
    def rings(p, n, o):
        lean = p[:, 1] + .12 * (p[:, 2] - curve(C, at(p[:, 1]))); i = np.searchsorted(-gaps, -lean); up_ = gaps[np.clip(i - 1, 0, 11)]; dn = gaps[np.clip(i, 0, 11)]; t = np.clip((up_ - lean) / np.maximum(up_ - dn, 1e-3), 0, 1) * (i > 0) * (i < 12); return .0062 * t**2.2 * (n[:, 2] > -.75) - .002
    push(body, rings); bits = [body]
    # Legs: two pairs with small claws, two pairs that reach forwards, and three longer pairs that reach back
    legs = []
    for i, y in enumerate(mids):
        x, z = c_(W, y) * .72, c_(C, y) - c_(D, y) * .72
        if i < 2: f = [(x, y, z), (x + .012, y + .03, z - .055), (x + .006, y + .065, z - .04), (x, y + .092, z - .062)]; r = [.0125, .0105, .0135, .004]
        elif spiny: f = [(x, y, z), (x + .075, y + .05, z - .035), (x + .125, y + .06, -.135), (x + .15, y + .085, -.215)] if i < 4 else [(x, y, z), (x + .09, y - .045, z + .045), (x + .2, y - .12, -.045), (x + .275, y - .2, -.215)]; r = [.0145, .0115, .0085, .002]
        else: f = [(x, y, z), (x + .016, y + .02, z - .062), (x + .012, y - .012, z - .12), (x + .004, y + .022, z - .165)] if i < 4 else [(x, y, z), (x + .024, y - .055, z - .035), (x + .03, y - .012, z - .115), (x + .02, y + .045 - .02 * i, z - .19 - .006 * i)]; r = [.0145 if i < 4 else .019, .0098, .0072, .002]
        legs.append(f); q = Clay(np.minimum(np.min(f, 0) - .03, [.0, 1, 1]), np.max(f, 0) + .03, .0024); pts = np.array(f, float)
        for a, b, ra, rb in zip(pts, pts[1:], r, r[1:]): q.limb([a, (a + b) / 2, b], [ra, (ra + rb) / 2 * 1.08, rb], .003)
        if i < 2: q.limb([pts[2] + V(0, .012, .008), pts[2] + V(0, .035, -.004), pts[3] + V(0, .002, .006)], [.005, .004, .002], .002)
        one = q.mesh('leg')
        for sg in (1, -1):
            co = coords(one.data) * [sg, 1, 1]; F = [list(f_.vertices)[::sg] for f_ in one.data.polygons]; t = along(co, pts * [sg, 1, 1])[1]; bits.append(solid('leg', 2, co, F, i / 8, t))
        bpy.data.objects.remove(one)
    for sg in (1, -1):
        for i in range(3):
            y = -.2 - .05 * i; z = c_(C, y) - c_(D, y) * .8; bits.append(cone(3, (sg * .022, y, z), (sg * (.034 if not spiny else .03), y - .035, z - .078 + .008 * i), .0115, .45, bend=(0, .016, 0), nu=8, nv=7))  # swimmerets
            y = -.335 - .02 * i; z = c_(C, y); bits.append(cone(3, (sg * .012, y, z), (sg * (.026 + .005 * i), y - .085 + .012 * i, z - .05 + .02 * i), .0095, .7, nu=8, nv=7)); bits.append(cone(3, (sg * .012, y, z + .004), (sg * .018, y - .08 + .012 * i, z - .03 + .02 * i), .0075, .7, nu=8, nv=7))
        z = c_(C, .33); l = 1. if spiny else .62
        bits.append(tube(7, [(sg * .014, .335, z + .016), (sg * .03, .385, z + .035), (sg * .07, .335 + .13 * l, z + .05), (sg * .11, .335 + .2 * l, z + .01)], [.0095, .0068, .0036, .0012], nu=7, n=26)); bits.append(tube(7, [(sg * .02, .335, z - .006), (sg * .045, .385, z - .004), (sg * .085, .335 + .11 * l, z - .012), (sg * .12, .335 + .16 * l, z - .05)], [.0095, .0066, .0034, .0012], nu=7, n=26))
        e = (.305, c_(C, .305) + .017); bits.append(orb(5, (sg * (skin(body, *e, .004) - .004), *e), (.0055, .0085, .0125)))
    if spiny:
        for i, y in enumerate(joints_):
            z = c_(C, y) + c_(U, y); h = (.016, .02, .025, .032, .034, .036, .038, .038, .036, .03, .022, .014)[i] * 1.25; bits.append(cone(6, (0, y + .016, z - .006), (0, y - h * .45, z + h), h * .42, .55, bend=(0, h * .12, 0), nu=9, nv=7, side=V(1, 0, 0)))
            x, zz = c_(W, y), c_(C, y) + .1 * c_(U, y)
            for sg in (1, -1):
                if i == 3: bits.append(cone(6, (sg * (x - .034), y + .02, zz + .006), (sg * (x + .17), y - .085, zz + .04), .03, .8, bend=(0, .045, .01), nu=12, nv=14))
                elif i < 11: g = .6 * h; bits.append(cone(6, (sg * (x - .014), y + .012, zz), (sg * (x + g), y - g * .8, zz - .002), g * .45, .7, nu=8, nv=6))
    high = join(bits)
    def paint(k):
        p, n = k.p, k.n; leg, tail, spine, feel, eye = k.of(2), k.of(3), k.of(6), k.of(7), k.of(5); body_ = (k.part < .5).astype(float); lean = p[:, 1] + .12 * (p[:, 2] - curve(C, at(p[:, 1]))); seam = np.min(np.abs(lean[:, None] - gaps[None]), 1)
        if spiny:
            c = mix(np.broadcast_to(hexc('#8a3f12'), p.shape), hexc('#c8721f'), sstep(.3, .7, fbm(p, 9, 2, 3))); c = over(c, '#f0b13e', .6 * sstep(.1, -.5, n[:, 2]) + .35 * sstep(-.02, -.07, p[:, 2])); c = over(c, '#6b2f12', .6 * body_ * sstep(.012, .002, seam)); c = over(c, '#7c3a17', .45 * body_ * sstep(.45, .7, fbm(p, 18, 5)) * sstep(0, .6, n[:, 2])); c = over(c, '#b4501c', .5 * spine * sstep(.3, 0, k.u)); c = over(c, '#f3a63a', .8 * spine * sstep(.35, .9, k.u))
            lc = mix(np.broadcast_to(hexc('#f0a63c'), p.shape), hexc('#dd6d1e'), sstep(.2, .8, k.v)); lc = over(lc, '#f7c977', .5 * np.exp(-((k.v - .36) / .05)**2)); c = c + (lc - c) * np.clip(leg + tail, 0, 1)[:, None]; c = over(c, '#e07a22', feel); r = .3
        else:
            c = mix(np.broadcast_to(hexc('#e8c48e'), p.shape), hexc('#f4dfba'), sstep(.3, .7, fbm(p, 8, 2, 3))); c = over(c, '#e0a86c', .5 * body_ * near(p, (0, -.02, .0), .2) * sstep(.35, .65, fbm(p, 7, 5))); c = over(c, '#c99763', .45 * body_ * sstep(.01, .002, seam)); c = over(c, '#fbf3e2', .55 * sstep(-.02, -.08, p[:, 2])); c = over(c, '#f9ecd2', .7 * (leg + tail)); c = over(c, '#dba36a', leg * (.55 * np.exp(-((k.v - .36) / .05)**2) + .5 * sstep(.9, 1, k.v))); c = over(c, '#f1d3a4', feel); r = .34
        ringed = np.sin(k.u * 190); c = over(c, '#8a4a20' if spiny else '#d0a070', .3 * feel * (ringed > .3)); e = mix(np.broadcast_to(hexc('#140c0a' if spiny else '#b5552f'), p.shape), hexc('#3a221a' if spiny else '#d98a5a'), sstep(.3, .5, k.u)); c = c + (e - c) * eye[:, None]
        h = (1 - eye) * (.0006 * fbm(p, 130, 3, 3)) - body_ * .0016 * np.exp(-(seam / .0022)**2); return c, h, (r + .12 * fbm(p, 24, 7)) * (1 - eye) + .1 * eye
    J = Joints(); pairs = []
    for i, f in enumerate(legs):
        for sg, s in ((1, 'r'), (-1, 'l')):
            ph = i * 1.05 + (0 if sg > 0 else PI); J.add(f'h{i}{s}', V(*f[0]) * [sg, 1, 1], (0, 0, 1) if spiny and i > 1 else (1, 0, 0), amp=.16 if spiny else .1, phase=ph); J.add(f'k{i}{s}', V(*f[1]) * [sg, 1, 1], (0, -sg, 0) if spiny and i > 1 else (1, 0, 0), f'h{i}{s}', amp=.12 if spiny else .09, phase=ph + 1.4); pairs.append((f, sg, f'h{i}{s}', f'k{i}{s}'))
    for i in range(3): J.add(f'swim{i}', (0, -.2 - .05 * i, c_(C, -.2 - .05 * i) - .03), (1, 0, 0), amp=.45, phase=-i * .9, freq=2)
    J.add('tail', (0, -.24, c_(C, -.24)), (1, 0, 0), amp=.06 if spiny else .14, phase=.8); J.add('feel', (0, .33, c_(C, .33)), (1, 0, 0), amp=.07, phase=.3)
    def moves(p):
        out = J.weigh(-p[:, 1], [(.2, .29, 'tail')]); w = J.weigh(p[:, 1], [(.332, .36, 'feel')]); on = p[:, 1] > .33; out[on] = w[on]; low = p[:, 2] - curve(C, at(p[:, 1])) < -.85 * curve(D, at(p[:, 1])); best = np.full(len(p), 9.)
        for i in range(3): y = -.2 - .05 * i; on = low & (p[:, 1] < y + .012) & (p[:, 1] > y - .045) & (np.abs(p[:, 0]) < .05) & (p[:, 2] < c_(C, y) - c_(D, y) * .9); out[on] = [0, J.at(f'swim{i}'), 1]
        for f, sg, a, b in pairs:
            q = np.array(f) * [sg, 1, 1]; l = np.linalg.norm(np.diff(q, axis=0), axis=1); T = l[0] / l.sum(); d, t = along(p, q); on = (d < .02) & (d < best) & (p[:, 0] * sg > 0) & ((t > T * .5) | (np.abs(p[:, 0]) > curve(W, at(p[:, 1])) + .016)); w = J.weigh(t, [(.02, .1, a), (T - .05, T + .05, b)]); out[on] = w[on]; best[on] = d[on]
        return out
    return finish(name, high, paint, .35, .5, rig=(J, moves), detail=lambda p: .25 * (p[:, 1] > .25))


@sculpted('baikal-amphipod')
def _(name): return amphipod(name, True)  # Acanthogammarus victorii


@sculpted('hadal-amphipod')
def _(name): return amphipod(name, False)  # Hirondellea gigas


# --- Portuguese man o' war ------------------------------------------------------------------------------
@sculpted('portuguese-man-o-war')
def _(name):
    # Physalia physalis: a clear float like a pasty, with a pleated, pink-edged crest along its top and a pointed end. Under it hang
    # bunches of feeding polyps and long beaded tentacles. The water line is at z = 0, and the float stands 1 above it.
    TOP = [(-.95, .12), (-.86, .48), (-.66, .79), (-.35, .97), (-.1, 1.), (.15, .93), (.42, .72), (.66, .42), (.84, .2), (.95, .05)]; WIDE = [(-.95, .05), (-.84, .2), (-.55, .3), (-.1, .33), (.3, .28), (.62, .18), (.84, .09), (.95, .025)]; LOW = [(-.95, .0), (-.8, -.1), (-.3, -.13), (.2, -.11), (.6, -.05), (.95, .0)]
    SIDE = [(0, .0), (.03, .42), (.1, .78), (.22, .98), (.34, 1.), (.5, .8), (.64, .47), (.76, .2), (.86, .1), (1, .05)]  # how wide the float is at each height

    def form(nu, nv, polyps, sides, steps, threads, far):
        g = np.random.default_rng(5); s = -.95 * np.cos(np.linspace(0, PI, nv)); a = np.linspace(0, 2 * PI, nu, endpoint=False); h = .5 - .5 * np.cos(a); sg = np.sign(np.sin(a) + 1e-9); top, low, wide = (curve(t, s) for t in (TOP, LOW, WIDE)); f = s * 1.9 / .095
        high = sstep(.5, .95, h)[None]; pleat = np.sin(f * 2 * PI * .5)[:, None]; mid = .1 * np.sin(s * 2.6 + .5)[:, None] * sstep(.3, 1, h)[None] + .018 * np.sin(s * 23)[:, None] * high
        if nv < 60: pleat = pleat * 0
        z = low[:, None] + (top - low)[:, None] * h[None] + .016 * pleat * sstep(.9, 1, h)[None]; x = mid + sg[None] * (wide[:, None] * curve(SIDE, h)[None] * (1 + .17 * pleat * sstep(.42, .62, h)[None] * sstep(1, .9, h)[None]) + .008)
        bits = [sheet(0, np.stack([x, np.broadcast_to(s[:, None], x.shape), z], -1), np.tile(h, (nv, 1)), np.tile(s[:, None] / 1.9 + .5, (1, nu)), lambda j, c, _: (.01 + .98 * j / (nv - 1), .4 + .59 * c / nu))]
        def hang(part, i, n, path, r, band):
            P = np.array(path); t = np.linspace(0, 1, len(P)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); e = np.cross(T, [0, 1., 0]); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9; w = np.cross(T, e); q = np.arange(sides) / sides * 2 * PI
            R = P[:, None] + r[:, None, None] * (np.cos(q)[:, None] * e[:, None] + np.sin(q)[:, None] * w[:, None]); lo, hi, across = band
            uv = (lambda j, c, _: (.01 + .98 * j / (len(P) - 1), lo + (hi - lo) * (i + .15 + .7 * c / sides) / n)) if across else (lambda j, c, _: (.01 + .98 * (i + .1 + .8 * c / sides) / n, lo + (hi - lo) * j / (len(P) - 1)))
            bits.append(sheet(part, R, np.tile(t[:, None], (1, sides)), np.full((len(P), sides), (i * .618) % 1), uv))
        for i in range(polyps):  # bunches of polyps, in clumps along the back two thirds of the underside
            c = (i * .618034) % 1; y = -.68 + 1.02 * c; clump = .5 + .5 * math.sin(c * 31); o = (i * .7548777) % 1 * 2 - 1; x = o * .2; l = (.2 + .42 * clump * (1 - o * o * .5)) * (.65 + .7 * g.random()); t = np.linspace(0, 1, steps); ph = g.uniform(0, 6, 2)
            P = np.stack([x * (1 + .5 * t) + .05 * np.sin(t * 5 + ph[0]) * t, y + .06 * np.sin(t * 4.5 + ph[1]) * t, -.06 - l * t], -1); r = curve([(0, .019), (.35, .027), (.7, .02), (.88, .026), (1, .006)], t) * (1 if polyps > 150 else 1.35 if polyps > 60 else 2.1); hang(1, i, polyps, P, r, (.2, .385, False))
        for i in range(threads):
            c = (i * .618034) % 1; y = -.6 + .8 * c; x = .13 * math.sin(i * 2.4); l = 3.95 if i == 0 else 1.1 + 2.6 * ((i * .4142) % 1)**1.3; t = np.linspace(0, 1, far); ph = g.uniform(0, 6, 3); sp = .35 * t**1.4
            P = np.stack([x * (1 + 1.6 * t) + .07 * np.sin(t * l * 2.6 + ph[0]) * t**.6, y - sp * .6 + .09 * np.sin(t * l * 2.1 + ph[1]) * t**.6, -.08 - l * t], -1); bead = 1 + .32 * np.sin(t * l * 2 * PI / .085) if far > 90 else 1.1; r = np.interp(t, [0, .08, .5, 1], [.03, .019, .013, .006]) * bead * (1 if sides > 3 else 1.3); hang(2, i, threads, P, r, (.005, .19, True))
        return join(bits)

    def light(faces): return form(64, 110, 130, 4, 5, 20, 46) if faces > 15000 else form(32, 44, 64, 3, 4, 14, 24) if faces > 3000 else form(12, 14, 20, 3, 3, 8, 9)

    def paint(k):
        p, n, h, s = k.p, k.n, k.u, k.v; flt, pol, thr = k.of(0), k.of(1), k.of(2); f = (s - .5) * 1.9 / .095; rag = fbm(p, 9, 2, 3) - .5
        c = mix(np.broadcast_to(hexc('#7fb0ea'), p.shape), hexc('#b3b8ee'), sstep(.15, .55, h + .2 * rag)); c = over(c, '#d3c0ee', .55 * sstep(.45, .8, h + .15 * rag)); c = over(c, '#2b50cf', .85 * sstep(.2, .02, h + .12 * rag)); c = over(c, '#2a59d8', .75 * np.maximum(sstep(.8, .98, s), sstep(.1, .01, s))); c = over(c, '#8d63cf', .45 * sstep(.6, .85, s) * sstep(.1, .5, h))
        wall = np.abs((f * .5 + .25 + .1 * rag) % 1 - .5) * 2; deep = .5 + .16 * np.sin(np.floor(f * .5 + .25) * 2.4); line = sstep(.24, .06, wall) * sstep(deep, deep + .12, h); c = over(c, '#8f7fd8', .55 * line); c = over(c, '#ffffff', .4 * sstep(.1, .0, np.abs(wall - .34)) * sstep(deep, deep + .12, h)); c = over(c, '#ee5fb4', .95 * sstep(.9, .965, h + .03 * rag)); c = over(c, '#f29ad0', .5 * line * sstep(.72, .92, h))
        v = k.v; pc = mix(mix(np.broadcast_to(hexc('#3b3fae'), p.shape), hexc('#7a3fa6'), sstep(.3, .7, v)), hexc('#1f6fb0'), sstep(.75, .95, v)); pc = over(pc, '#c77fce', .75 * sstep(.45, .8, h)); pc = over(pc, '#f0c4e4', .7 * sstep(.86, .97, h)); pc = pc * (.8 + .4 * fbm(p, 30, 3))[:, None]; c = c + (pc - c) * pol[:, None]
        tc = mix(np.broadcast_to(hexc('#2a3fae'), p.shape), hexc('#1f86b4'), sstep(.1, .7, h)); tc = over(tc, '#7cc3de', .55 * sstep(.2, .8, np.sin(p[:, 2] * 2 * PI / .085))); c = c + (tc - c) * thr[:, None]
        r = .07 + .25 * (pol + thr); return c, flt * (.006 * line - .002 * fbm(p, 12, 4)) + pol * .003 * np.sin(h * 60), r

    return finish(name, form(200, 400, 130, 8, 24, 20, 260), paint, .12, .35, unwrapped=lambda ob: None, light=light)


# --- upside-down jellyfish ------------------------------------------------------------------------------
@sculpted('upside-down-jellyfish')
def _(name):
    # Cassiopea xamachana: it lies on its bell, a flat disc with pale marks round its edge. Eight arms spread out on top, and
    # each divides again and again into frills like a cauliflower, with blue-grey paddles among them.
    g = np.random.default_rng(12); m = Clay((-.5, -.5, -.05), (.5, .5, .2), .0034); arms, paddles = [], []
    m.ball((0, 0, .0), (.16, .16, .035), .03)
    def frill(at, r):
        for _ in range(3): d = g.normal(size=3); d[2] = abs(d[2]) * .8; m.ball(np.array(at) + d / np.linalg.norm(d) * r * .55, (r * .72, r * .72, r * .66), .005)
    for i in range(8):
        a0 = (i + .5) * PI / 4 + g.uniform(-.06, .06); out = V(math.sin(a0), math.cos(a0), 0); side = V(out[1], -out[0], 0); L = g.uniform(.425, .47); bend = g.uniform(-.05, .05)
        spot = lambda t: out * (.05 + (L - .05) * t) + side * bend * t * t + V(0, 0, .012 + .022 * math.sin(t * 3) - .004 * t + .012 * math.sin(t * 9 + i)); arms.append([spot(t) for t in (0, .25, .5, .75, 1)]); m.limb(arms[-1], [.04, .034, .026, .018, .012], .02)
        for j in range(7):
            t = .2 + .125 * j; w = (-1)**j; l = (.13 - .085 * abs(t - .5)) * (1.1 - .45 * t) * g.uniform(.85, 1.15); b0 = spot(t); d = out * .55 + side * w * .83 + V(0, 0, g.uniform(.1, .4)); d /= np.linalg.norm(d); b1 = b0 + d * l * .55; b2 = b0 + d * l + out * .012; m.limb([b0, b1, b2], [.017, .012, .009], .008)
            for q, r in ((b1 + V(0, 0, .012), .021), (b2, .023), (b2 + side * w * .022 - out * .016 + V(0, 0, .01), .018), (b2 + out * .028 + V(0, 0, .004), .018)): frill(q, r)
        for t in (.16, .36, .58, .8, 1): frill(spot(t) + V(0, 0, .026 - .01 * t), .026 - .006 * t)
        for j in range(3):
            t = (.22, .5, .78)[j] + g.uniform(-.06, .06); w = g.choice([-1, 1]); b = spot(t) + side * w * .03 + V(0, 0, .02); paddles.append((b, b + out * g.uniform(-.02, .07) + side * w * g.uniform(.0, .05) + V(0, 0, g.uniform(.035, .06)), g.uniform(.009, .014), g.random()))
    for j in range(7): a = j * 2.4; r = .03 + .012 * j; frill((r * math.sin(a), r * math.cos(a), .034), .022)
    crown = m.mesh(name); place(crown.data, coords(crown.data)); tag(crown, 1)
    def curds(p, n, o):
        up_ = sstep(-.5, .1, n[:, 2]); return up_ * (.0075 * (.55 - np.clip(cells(p, 52, 3), 0, .8)) + .0035 * (.5 - np.clip(cells(p, 120, 8), 0, .8)))
    push(crown, curds)
    nu, nv = 288, 60; az = np.linspace(0, 2 * PI, nu, endpoint=False); v = np.linspace(.004, 1, nv); ring = []
    edge = 1 + .012 * np.cos(az * 16) + .006 * np.sin(az * 5 + 1)
    for q in v: ring.append(np.stack([.43 * q * np.sin(az) * (1 + (edge - 1) * q**4), .43 * q * np.cos(az) * (1 + (edge - 1) * q**4), np.full(nu, -.072 + .03 * q**3 + .022 * max(0, q - .8) / .2) + .006 * np.cos(az * 16) * q**6], -1))
    for q in v[::-1]: ring.append(np.stack([.422 * q * np.sin(az) * (1 + (edge - 1) * q**4), .422 * q * np.cos(az) * (1 + (edge - 1) * q**4), np.full(nu, -.022 - .012 * math.sin(q * PI) + .008 * max(0, q - .8) / .2) + .006 * np.cos(az * 16) * q**6], -1))
    R = np.stack(ring); bell = sheet(0, R, np.repeat(np.concatenate([v, v[::-1]])[:, None], nu, 1), np.tile(az / (2 * PI), (2 * nv, 1)), lambda j, c, _: (j / (2 * nv), c / nu)); bell.data.uv_layers.remove(bell.data.uv_layers[0])
    bits = [crown, bell] + [tube(3, [a, a * .6 + b * .4, a * .15 + b * .85, b], [r * .5, r * .9, r, r * .3], nu=10, n=12) for a, b, r, _ in paddles]
    for o, q in zip(bits[2:], paddles): x = owns(o.data); tag(o, 3, x[:, 1], q[3])
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; r = np.hypot(p[:, 0], p[:, 1]) / .43; a = np.arctan2(p[:, 0], p[:, 1]) / (2 * PI); bell_, pad = k.of(0), k.of(3); rag = fbm(p, 14, 4) - .5; under = (n[:, 2] < 0).astype(float)
        c = mix(np.broadcast_to(hexc('#8d8159'), p.shape), hexc('#a89a70'), sstep(.3, .7, fbm(p, 9, 2, 3))); c = over(c, '#7d8f8c', .5 * sstep(.45, .65, fbm(p, 5, 9, 3))); ray = np.abs((a * 16) % 1 - .5) * 2; big = np.exp(-((ray - 0) / .3)**2) * np.exp(-((r - .84) / .085)**2); small = np.exp(-((np.abs((a * 32) % 1 - .5) * 2) / .3)**2) * np.exp(-((r - .93) / .03)**2); c = over(c, '#efe9d2', .9 * sstep(.3, .75, big + .2 * rag)); c = over(c, '#efe9d2', .7 * sstep(.3, .7, small)); c = over(c, '#ded6b8', .75 * sstep(.965, .99, r)); c = over(c, '#6a6244', .4 * sstep(.55, .2, r) * under); c = over(c, '#c9bf9c', .35 * under * sstep(.5, .9, np.cos(a * 32 * PI)) * sstep(.2, .6, r) * sstep(.78, .7, r))
        c = np.where((under < .5)[:, None] & (r < .95)[:, None], c * .58, c)
        best = np.min([along(p, x)[0] for x in arms], 0); fine = np.clip(cells(p, 52, 3), 0, 1); tiny = np.clip(cells(p, 120, 8), 0, 1); up_ = sstep(-.4, .3, n[:, 2]); ac = mix(np.broadcast_to(hexc('#8f7a48'), p.shape), hexc('#c8b074'), sstep(.75, .25, fine)); ac = over(ac, '#7f8a66', .6 * sstep(.42, .65, fbm(p, 6, 5, 3))); ac = over(ac, '#efe4bf', .8 * sstep(.36, .1, tiny) * sstep(.6, .25, fine) * up_); ac = over(ac, '#5c4d2a', .5 * sstep(.6, .9, fine)); ac = over(ac, '#d2c69e', .6 * (1 - up_) * sstep(.03, .01, best)); c = c + (ac - c) * k.of(1)[:, None]
        pc = mix(mix(np.broadcast_to(hexc('#6d8490'), p.shape), hexc('#736c8c'), sstep(.3, .7, k.v)), hexc('#b9c6c0'), sstep(.6, 1, k.u)); pc = over(pc, '#39485f', .5 * sstep(.25, 0, k.u)); c = c + (pc - c) * pad[:, None]
        return c, .0004 * fbm(p, 120, 4) * bell_ + .0006 * (.5 - tiny) * k.of(1), .5 + .1 * k.of(1)

    return finish(name, high, paint, .35, .75)


# --- dumbo octopus --------------------------------------------------------------------------------------
@sculpted('dumbo-octopus')
def _(name):
    # Grimpoteuthis: a soft, blunt body, a fin like an ear on each side, and eight arms joined by a web almost to their tips.
    # It swims with its body leading and its arms behind. lean is how far the body points up from straight ahead.
    lean = math.radians(35); ahead = V(0, math.cos(lean), math.sin(lean)); back = V(0, -math.sin(lean), math.cos(lean)); side = V(1, 0, 0); EDGE = .83
    put = lambda q, r, th: ahead * (.5 - np.asarray(q))[..., None] + side * (r * np.sin(th))[..., None] + back * (r * np.cos(th))[..., None]
    R = [(0, 0), (.008, .045), (.035, .09), (.1, .135), (.19, .155), (.28, .152), (.36, .138), (.43, .14), (.52, .168), (.64, .23), (.76, .3), (.88, .35), (1, .38)]
    nu, no, ni = 384, 150, 70; th = np.linspace(0, 2 * PI, nu, endpoint=False); arm = .5 + .5 * np.cos(8 * th + PI); edge = EDGE - .1 * (1 - arm)**1.1; flat = lambda q: 1 + .05 * np.cos(th) * sstep(.3, .1, q)
    rows = []; q_ = np.linspace(.0015, 1, no)**1.25
    for x in q_: q = x * edge; rows.append(put(q, curve(R, q) * flat(q) * (1 - .1 * (1 - arm) * sstep(.45, .8, q)), th))
    for x in np.linspace(1, 0, ni): q = .47 + (edge - .47) * x; rows.append(put(q, np.maximum((curve(R, q) * (1 - .1 * (1 - arm) * sstep(.45, .8, q)) - .009) * sstep(-.02, .3, x), .002), th))
    own_u = np.concatenate([q_, np.linspace(1, 0, ni) + 2]); P = np.stack(rows); skin_ = sheet(0, P, np.repeat(own_u[:, None] * 0, nu, 1), np.tile(th / (2 * PI), (len(rows), 1)), lambda j, c, _: (0, 0)); skin_.data.uv_layers.remove(skin_.data.uv_layers[0]); inner = np.repeat(np.concatenate([np.zeros(no), np.ones(ni)]), nu); tag(skin_, 0, inner, owns(skin_.data)[:, 2])
    bits = [skin_]; lines = []; g = np.random.default_rng(4)
    for i in range(8):
        a = (i + .5) * PI / 4; d = side * math.sin(a) + back * math.cos(a); l = [put(np.array(q), np.array(float(curve(R, np.array([q]))[0]) - s), np.array(a)) for q, s in ((.4, .02), (.5, .008), (.62, .004), (.73, .004), (.83, .003))]; w = put(np.array(.8), np.array(.285), np.array(a)); e = l[-1]; k = g.uniform(.85, 1.15); tw = np.cross(ahead, d) * g.uniform(-.03, .03)
        l += [e - ahead * .07 * k + d * .03 * k + tw * .5, e - ahead * .1 * k + d * .085 * k + tw, e - ahead * .065 * k + d * .125 * k + tw, e - ahead * .025 * k + d * .11 * k + tw * .8]; l = l[:5] + [l[4] - ahead * k * .085 * x + d * (.024 * x + .075 * (1 - math.cos(y)) * k) + ahead * .05 * k * (y - math.sin(y)) / 2 + tw * x for x, y in ((.3, .5), (.6, 1.1), (.85, 1.8), (1, 2.6), (1, 3.5), (.95, 4.4))]; lines.append((np.array(l), a)); r = [.016, .03, .033, .031, .028, .025, .0215, .018, .014, .0095, .005]
        m = Clay(np.min(l, 0) - .03, np.max(l, 0) + .03, .0024); m.limb(l, r, .003, n=80); o = m.mesh('arm'); dist, t = along(coords(o.data), l); tag(o, 1, t, i / 8); bits.append(o)
        C = np.stack([curve(list(zip(np.linspace(0, 1, 11), np.array(l)[:, j])), np.linspace(0, 1, 200)) for j in range(3)], -1); rr = curve(list(zip(np.linspace(0, 1, 11), r)), np.linspace(0, 1, 200)); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); cr = np.cross(d, ahead); N = np.cross(T, cr); N *= np.sign(N[60] @ -d); walk = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); s = .12
        while s < walk[-1] - .012: j = int(np.searchsorted(walk, s)); q = C[j] + N[j] * rr[j] * .92; bits.append(cone(5, q - N[j] * .003, q + N[j] * rr[j] * .42, rr[j] * .44, nu=8, nv=3)); s += .0165 * (.55 + .5 * rr[j] / .02)
    for sg in (1, -1):  # the fins, which stand out like ears
        out_ = V(sg, .0, 0) * .94 + back * .34 + ahead * .02; out_ /= np.linalg.norm(out_); S = []
        for t, f, b, h in ((0, .075, -.055, .02), (.12, .083, -.062, .017), (.35, .098, -.075, .0135), (.6, .095, -.072, .01), (.82, .07, -.048, .007), (1, .03, -.01, .004)):
            c = ahead * (.5 - .2 - .05 * t * t) + side * sg * .105 + back * .05 + out_ * .325 * t; S.append((t, tuple(c + ahead * f), tuple(c + ahead * b), h))
        bits += blade('ear', 2, S, 40, 60, .5, ripple=lambda c, v: .006 * np.sin(v * 7 + c * 3) * v)
        e = ahead * (.5 - .315) + side * sg * .128 + back * .045; bits.append(orb(6, tuple(e), (.021, .035, .035)))
    si = Clay((-.05, -.35, -.3), (.05, .2, .1), .0024); b0 = ahead * .11 - back * .125; si.limb([b0, b0 - back * .028 - ahead * .03, b0 - back * .035 - ahead * .07], [.024, .019, .0135], .004); bits.append(si.mesh('siphon')); tag(bits[-1], 4)
    high = join(bits)

    def paint(k):
        p, n = k.p, k.n; q = .5 - p @ ahead; a = k.v * 2 * PI; rag = fbm(p, 9, 3) - .5; body_, arm_, ear, suck, eye, si_ = (k.of(x) for x in (0, 1, 2, 5, 6, 4)); in_ = body_ * (k.u > .5); near_ = .5 + .5 * np.cos(8 * a + PI)
        c = mix(np.broadcast_to(hexc('#d4764a'), p.shape), hexc('#e08e62'), sstep(.3, .7, fbm(p, 7, 2, 3))); c = over(c, '#eec2b4', .5 * sstep(.2, .34, q + .1 * rag) * sstep(.56, .42, q + .1 * rag)); c = over(c, '#c4657a', .4 * sstep(.5, .8, q + .1 * rag)); c = over(c, '#b04f3c', .45 * sstep(.72, .8, q) * (body_ + arm_)); c = over(c, '#f7dccb', .35 * (1 - sstep(.08, .24, cells(p, 48, 4))) * (1 - in_))
        vein = np.exp(-((np.abs((a * 8 / PI + .0 + 1.2 * rag) % 1 - .5)) / .09)**2); c = over(c, '#b95a58', .25 * body_ * vein * sstep(.5, .62, q)); c = over(c, '#8c3f4a', .75 * in_); c = over(c, '#c9786c', .5 * in_ * near_**2)
        c = over(c, '#d98058', .6 * arm_); c = over(c, '#a64a35', .6 * arm_ * sstep(.6, .95, k.u)); ec = mix(np.broadcast_to(hexc('#e39a70'), p.shape), hexc('#c8643c'), sstep(.35, 1, k.v + .25 * rag)); ec = over(ec, '#f3c3a4', .5 * sstep(.5, .15, np.abs(k.u - .45) * 2) * sstep(.9, .2, k.v)); c = c + (ec - c) * ear[:, None]; c = over(c, '#f6e2d2', .9 * suck); c = over(c, '#e9b7a0', .6 * si_)
        ring = k.u; e = mix(np.broadcast_to(hexc('#0b0a12'), p.shape), hexc('#4a4466'), sstep(.2, .25, ring)); e = over(e, '#b88f94', sstep(.33, .38, ring)); c = c + (e - c) * eye[:, None]; halo = np.min([np.linalg.norm(p - (ahead * .185 + side * s * .128 + back * .045), axis=1) for s in (1, -1)], 0); c = over(c, '#f3dbd6', .6 * sstep(.075, .035, halo) * (1 - eye)); c = over(c, '#8a5560', .6 * np.exp(-((halo - .037) / .005)**2) * (1 - eye))
        h = (1 - eye) * (.0009 * fbm(p, 55, 3, 3) + .0005 * fbm(p, 160, 5)) + body_ * .0016 * np.sin(q * 150 + 5 * rag) * sstep(.42, .5, q) * sstep(.62, .5, q); return c, h, (.3 + .15 * fbm(p, 20, 7)) * (1 - eye) + .06 * eye

    return finish(name, high, paint, .34, .5, detail=lambda p: .5 * (np.abs(p[:, 0]) > .1) * (p[:, 1] > .05) * (np.abs(p[:, 0]) < .17))


# How many of the model's own measures are 1 in the game, where its length is not what its page gives.
UNIT = {'portuguese-man-o-war': 1.0, 'upside-down-jellyfish': .86}

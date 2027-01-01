"""Models of issue #357, the TAG vent field and the Mariana Trench. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, eye as eyeball, moves
from life.bodies import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- helpers ------------------------------------------------
def lump(b, r, z0, z1, at=(0, 0), nu=72, nv=150, lean=(0, 0)):
    """A solid of stone: r(angle, height from 0 to 1) is its half width."""
    a = np.linspace(0, 2 * PI, nu, endpoint=False); k = np.linspace(0, 1, nv); A, K = np.meshgrid(a, k, indexing='ij'); R = np.maximum(r(A, K), .0015); x = at[0] + lean[0] * K**1.3; y = at[1] + lean[1] * K**1.3; z = z0 + (z1 - z0) * K
    P = np.stack([x + np.cos(A) * R, y + np.sin(A) * R, z], -1); v = np.concatenate([P.reshape(-1, 3), [(at[0], at[1], z0 - .002), (at[0] + lean[0], at[1] + lean[1], z1 + .002)]]); f = []
    for i in range(nu):
        j = (i + 1) % nu; f += [(i * nv + m, j * nv + m, j * nv + m + 1, i * nv + m + 1) for m in range(nv - 1)] + [(nu * nv, j * nv, i * nv), (nu * nv + 1, i * nv + nv - 1, j * nv + nv - 1)]
    b.pieces.append(dict(v=v, f=f, C=P[0, :1], t=np.zeros(1), w=np.ones(1), h=np.ones(1), X=np.eye(3)[:1], Z=np.eye(3)[2:], move=None, tag=None))


def held(b, joint):
    """The last hard part turns with this joint."""
    j = b.joints.at(joint); b.hard.parts[-1]['move'] = lambda p: np.broadcast_to([0., j, 1.], (len(p), 3)).copy()


def crust(A, K, h, seed, scale=5.):
    """The uneven growth of a chimney, round its side and up it."""
    return fbm(np.stack([np.cos(A) * .5, np.sin(A) * .5, K * h * 3], -1), scale, seed, 3) - .5


SMALL = dict(faces=(9000, 2400, 480), sizes=(1024, 512, 128))


# --- the TAG vent field: animals ------------------------------------------------------------------------
@life('pale-ghost-shark')
def _():
    # Hydrolagus pallidus: a heavy pale head with a short cone of a snout, a tall first fin with a strong spine, a long low second fin, broad pectorals and a tail that thins to a thread.
    W = [(0, .01), (.03, .034), (.07, .05), (.13, .064), (.2, .067), (.28, .058), (.4, .042), (.55, .026), (.7, .014), (.8, .008), (.9, .0042), (1, .0014)]
    top = [(0, -.014), (.025, .016), (.06, .04), (.12, .068), (.2, .084), (.3, .076), (.45, .052), (.6, .03), (.75, .013), (.86, .005), (1, -.004)]
    bottom = [(0, -.036), (.025, -.054), (.06, -.064), (.12, -.076), (.2, -.084), (.3, -.076), (.45, -.054), (.6, -.034), (.75, -.019), (.86, -.012), (1, -.007)]
    b = Body(); body = Shape(W, top, bottom); body.loft(b); cream, grey, dusk = hexc('#b4b2a6'), hexc('#7d8284'), hexc('#4c5257')
    for sg in (1, -1):
        root = b.hard.surf(.265, 2.0, .2) * [sg, 1, 1]
        paddle(b, f'wing{sg}', root, (sg * .86, -.22, -.42), .175, .13, .0085, flat=(sg * .42, .05, .9), sweep=.42, shape=[(0, .5), (.16, .72), (.42, 1), (.68, .9), (.88, .5), (1, .14)], beat=((0, 1, 0), sg * .5, 0, sg * .06, sg * .2), bend=((0, 1, 0), sg * .4, -.9, 0, sg * .1))
    def canals(p, s, k):  # the lines of sense organs that show on the head and along the side
        z = k; a = np.exp(-((z - .28 - .1 * np.sin(s * 30)) / .035)**2) * sstep(.1, .13, s) * (1 - sstep(.85, .95, s)) * .8
        for s0, z0, s1, z1 in ((.03, .1, .14, .5), (.05, -.3, .16, -.42), (.105, -.75, .125, -.1), (.16, -.42, .19, .3), (.14, .5, .19, .3)):
            t = np.clip(((s - s0) * (s1 - s0) * 60 + (z - z0) * (z1 - z0)) / ((s1 - s0)**2 * 60 + (z1 - z0)**2), 0, 1); a = np.maximum(a, np.exp(-(((s - s0 - t * (s1 - s0)) / .0028)**2 + ((z - z0 - t * (z1 - z0)) / .05)**2)))
        return a
    def lips(p, s, k): x = np.abs(p[..., 0]); return np.exp(-((s - .05 - 10 * x**2) / .0032)**2) * (k < -.35) * (1 - sstep(.03, .036, x))
    def gill(p, s, k): return np.exp(-((s - .215 + .03 * (k + .2)**2) / .0045)**2) * sstep(-.95, -.8, k) * (1 - sstep(.1, .3, k))
    def paint(p, n):
        s, k, aa = body.where(p); c = mix(np.broadcast_to(cream, p.shape), grey, np.clip(sstep(.38, .72, fbm(p, 7, 2)) * .5 + sstep(.3, 1, k) * .3 + sstep(.5, .9, s) * .4, 0, 1))
        d, along = b.near(p, 'flipper'); fin = 1 - sstep(1.05, 1.5, d); c = mix(c, mix(np.broadcast_to(grey, p.shape), dusk, sstep(.2, 1, along)) * (.82 + .28 * np.abs(np.sin(along * 9 + p[..., 1] * 210))**.5)[..., None], fin * .85)
        eye = np.exp(-(((s - .135) / .03)**2 + ((k - .3) / .32)**2)); c = mix(c, dusk, eye * .35 * (1 - fin))
        return mix(c, dusk * .55, np.clip(canals(p, s, k) * .6 + lips(p, s, k) * .8 + gill(p, s, k) * .7, 0, 1) * (1 - fin)) * (.92 + .16 * fbm(p, 60, 3))[..., None]
    fin = tint('#767c7f', '#343a3f', .5, .35, rays=46, dark=.22); m = b.hard
    m.fin(.232, .345, 0, [(0, .135), (.12, .128), (.4, .085), (.75, .035), (1, .012)], [(0, .05), (.4, .055), (1, .035)], tint('#83898b', '#33393e', .45, .3, rays=12), thick=.007, share=.1)
    q = m.surf(.23, 0, .1); m.tube([q, q + [0, -.016, .07], q + [0, -.05, .148]], [(0, .0062), (.6, .0042), (1, .0008)], plain('#c9c5b4', '#8f8b7c', 40), nu=8, nv=16, share=.02)
    m.fin(.375, .775, 0, [(0, .022), (.08, .033), (.5, .03), (.85, .032), (.96, .022), (1, .004)], [(0, .01), (1, .03)], fin, thick=.004, share=.1)
    m.fin(.79, .985, 0, [(0, .004), (.15, .018), (.5, .017), (1, .002)], [(0, .012), (1, .02)], fin, thick=.003, share=.05)
    m.fin(.745, .985, PI, [(0, .004), (.15, .02), (.5, .018), (1, .002)], [(0, .012), (1, .02)], fin, thick=.003, share=.05)
    m.fin(.455, .515, 2.35, [(0, .05), (.3, .075), (.7, .062), (1, .03)], [(0, .025), (1, .045)], tint('#8f9698', '#50565b', .4, .4, rays=12), mirror=True, thick=.005, out=1.95, share=.05)
    q = m.surf(.137, 1.18, .12)
    for sg in (1, -1): eyeball(m, q * [sg, 1, 1], .022, (sg, .12, .1), '#3f7a74', pupil=.58, white='#20282b')
    return b.build('pale-ghost-shark', paint, voxel=.0034, relief=lambda p, n: .6 - (lambda s, k, a: canals(p, s, k) * .5 + lips(p, s, k) + gill(p, s, k) * .8)(*body.where(p)) + fbm(p, 60, 3) * .1, bump=1., rough=.42)


@life('cutthroat-eel')
def _():
    # Synaphobranchus kaupii: a slim brown-grey eel with a long pointed mouth, small side fins, a bluish belly, and one low fin that runs right round the tail.
    W = [(0, .004), (.02, .0085), (.06, .0155), (.1, .021), (.15, .024), (.25, .0245), (.33, .0225), (.5, .017), (.7, .0115), (.88, .0062), (1, .0018)]
    top = [(0, .001), (.02, .0065), (.05, .013), (.09, .0205), (.14, .0265), (.24, .029), (.34, .026), (.5, .02), (.7, .0135), (.88, .0075), (1, .002)]
    bottom = [(0, -.0045), (.02, -.0095), (.05, -.015), (.09, -.0215), (.14, -.0275), (.24, -.0315), (.33, -.028), (.5, -.021), (.7, -.014), (.88, -.0075), (1, -.002)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); belly = sstep(.12, .16, s) * (1 - sstep(.3, .36, s)); c = mix(c, hexc('#34445e'), belly * sstep(.1, -.35, k) * .75)
        c = mix(c, hexc('#6d5a62'), (1 - sstep(.07, .14, s)) * .35); return mix(c, hexc('#5a4f52'), sstep(.75, 1, s) * .55)
    low = tint('#5e5254', '#2a2426', .55, .35, rays=150, dark=.22)
    def extra(m, f):
        for sg in (1, -1): m.ball(m.surf(.012, 1.1, 0) * [sg, 1, 1], .0016, plain('#2a2426'), nu=8, nv=6, share=.002)
    return bony('cutthroat-eel', W, top, bottom, '#5a4d4d', '#7a6d6d', (.0055, [(0, .02), (.5, .034), (1, .02)], .002), [(.36, .985, [(0, .003), (.08, .011), (.5, .014), (.88, .012), (.97, .006), (1, .002)], [(0, .01), (1, .014)], low)], [(.315, .985, [(0, .003), (.08, .014), (.5, .017), (.88, .013), (.97, .006), (1, .002)], [(0, .01), (1, .014)], low)],
                (.142, .155, 1.8, .04, .022, tint('#6d6265', '#38323a', .5, .3, rays=12)), None, None, eye=(.058, 1.0, .0078, '#5f727c'), gill=.132, mark=mark, line=.0, soft=.6, scales=0, relief=.35, mouth=.085, rough=.26, lateral=.5, nu=48)


@life('vent-squat-lobster')
def _():
    # Munidopsis exuta: a pale squat lobster with a broad beak that turns up, rough scaly ridges across its back, a tail tucked underneath, long claws and three pairs of long legs.
    b = Body(); cream, rust, warm = hexc('#cfc0a2'), hexc('#7d5228'), hexc('#b39a72'); r = np.random.default_rng(3)
    b.loft([(0, .1, .0), (0, .03, .012), (0, -.1, .02), (0, -.24, .014), (0, -.31, .004)], [(0, .06), (.1, .1), (.28, .132), (.55, .15), (.8, .148), (1, .125)], [(0, .036), (.15, .066), (.4, .088), (.75, .088), (1, .068)], tag='shell', power=2.12, nu=44, nv=80)
    b.loft([(0, -.27, .01), (0, -.37, .012), (0, -.445, -.018), (0, -.455, -.06), (0, -.39, -.07), (0, -.3, -.06)], [(0, .12), (.25, .142), (.5, .126), (.72, .1), (.88, .085), (1, .05)], [(0, .062), (.25, .058), (.5, .042), (.75, .03), (1, .02)], tag='tail', power=2.2, nu=36, nv=90)
    b.loft([(0, .07, .018), (0, .15, .03), (0, .225, .062)], [(0, .05), (.45, .026), (1, .0035)], [(0, .026), (.5, .015), (1, .003)], tag='beak', nu=20, nv=30)
    folds = [-.305, -.345, -.385, -.425, -.46]
    def ridge(p):  # short scaly wrinkles that run across
        w = fbm(p, 9, 2, 2); y = p[..., 1] * 46 + w * 5 + np.sin(p[..., 0] * 60 + np.floor(p[..., 1] * 46) * 2) * .35; return np.clip(np.sin(y * 2 * PI * .5), 0, 1)**.7 * sstep(.25, .5, fbm(p * np.array([.7, 1.6, 1]), 30, 5))
    def fold(p): return np.max([np.exp(-((p[..., 1] - k) / .0065)**2) for k in folds], 0) * (p[..., 2] > -.075)
    def groove(p): x = np.abs(p[..., 0]); return np.maximum(np.exp(-((p[..., 1] + .055 + .9 * x**1.3 * -1) / .009)**2) * (x < .11), np.exp(-((p[..., 1] + .17) / .01)**2) * (x < .06)) * (p[..., 2] > 0)
    def paint(p, n):
        c = mix(np.broadcast_to(cream, p.shape), warm, sstep(.4, .75, fbm(p, 8, 3)) * .7); low = np.clip(groove(p) + fold(p), 0, 1); c = mix(c, rust, np.clip(low * .75 + (1 - ridge(p)) * .34 + sstep(.58, .75, fbm(p, 6, 8)) * .35, 0, 1)); return c * (.9 + .2 * fbm(p, 70, 4))[..., None]
    shell = plain('#cdbd9d', '#94713f', 26, .6); tip = plain('#ddd0b4', '#b0915f', 40)
    def spine(q, d, l, w=.007, joint=None):
        q = np.array(q, float); d = np.array(d, float); d /= np.linalg.norm(d); b.hard.tube([q - d * l * .3, q + d * l * .4, q + d * l], [(0, w), (.5, w * .6), (1, w * .06)], tip, nu=6, nv=6, share=.002)
        if joint: held(b, joint)
    for sg in (1, -1):
        for x, y, z, l in ((.098, .068, .012, .04), (.128, .025, .012, .036), (.139, -.02, .01, .026), (.143, -.07, .008, .022), (.144, -.12, .006, .02), (.144, -.17, .004, .018)): spine((sg * x, y, z), (sg * .7, .75, .12), l)
        spine((sg * .03, .03, .088), (0, .6, 1), .028); spine((sg * .05, -.035, .096), (0, .5, 1), .016)
        b.hard.tube([(sg * .05, .085, .004), (sg * .062, .118, .014), (sg * .067, .135, .018)], [(0, .014), (.6, .013), (1, .0125)], shell, nu=9, nv=8, share=.006); b.hard.ball((sg * .068, .139, .019), (.013, .013, .012), plain('#f3efe6', '#d9cdb8', 50), nu=12, nv=9, share=.004)
        q = np.array([sg * .078, .09, -.012]); limb(b, f'feeler{sg}', [q, q + [sg * .03, .1, .035], q + [sg * .12, .24, .06], q + [sg * .26, .3, .03]], [(0, .008), (.12, .0036), (1, .0005)], tip, [(0, .1, (0, 0, 1), dict(amp=.16, phase=sg, freq=.5))], nu=5, nv=24)
        for i in range(2): q = np.array([sg * (.022 + .02 * i), .085, -.03]); limb(b, f'mouth{sg}{i}', [q, q + [sg * .014, .05, -.006], q + [sg * .004, .088, -.035]], [(0, .012), (.6, .0085), (1, .002)], shell, [(0, .15, (1, 0, 0), dict(amp=.2, phase=i * 1.4 + sg))], nu=6, nv=10)
        # The claw: three joints and a hand with two fingers.
        P = [np.array(q) * [sg, 1, 1] for q in ((.098, .06, -.03), (.142, .15, -.01), (.176, .225, .004), (.184, .27, .0), (.192, .345, -.008), (.196, .4, -.012))]
        limb(b, f'claw{sg}', P, [(0, .02), (.32, .0235), (.46, .021), (.6, .026), (.68, .0225), (.8, .031), (1, .027)], shell, [(0, .1, (0, 0, 1), dict(amp=.07, phase=sg * 1.1, freq=.5))], nu=12, nv=40, flat=.72)
        j = f'claw{sg}0'; e = P[-1]
        for o, w in ((1, .0135), (-1, .0145)): b.hard.tube([e + [o * .0115, -.02, 0], e + [o * .0165, .045, -.002], e + [o * .003, .1, -.004]], [(0, w), (.55, w * .72), (1, w * .16)], tip, nu=8, nv=14, share=.01, flat=.75); held(b, j)
        for q in ((.128, .135, .012), (.16, .2, .022), (.193, .262, .018), (.205, .345, .008)): spine(np.array(q) * [sg, 1, 1], (sg * .5, .8, .5), .022, .006, j)
        for i, P in enumerate((((.12, .02, -.045), (.215, .105, .04), (.3, .19, .035), (.35, .24, .0), (.405, .29, -.155)), ((.13, -.05, -.048), (.25, -.015, .045), (.36, .03, .035), (.41, .045, -.005), (.475, .06, -.155)), ((.13, -.13, -.048), (.24, -.17, .042), (.34, -.225, .03), (.385, -.25, -.008), (.44, -.285, -.155)))):
            P = [np.array(q) * [sg, 1, 1] for q in P]; phase = i * 2.1 + (0 if sg > 0 else PI)
            limb(b, f'leg{sg}{i}', P, [(0, .016), (.12, .018), (.38, .0155), (.45, .0125), (.68, .0105), (.72, .012), (.8, .0095), (1, .002)], shell, [(0, .1, (0, 0, 1), dict(amp=.18, phase=phase)), (.36, .46, (0, sg, 0), dict(amp=.12, phase=phase + PI / 2)), (.68, .78, (0, sg, 0), dict(amp=.1, phase=phase + PI / 2))], nu=9, nv=34, flat=1.15)
            for k in (.35, .7, 1): spine(P[0] + (P[1] - P[0]) * k + [0, 0, .014], (sg * .7, .2, .7), .018, .005, f'leg{sg}{i}0')
    return b.build('vent-squat-lobster', paint, voxel=.0042, soft=2, relief=lambda p, n: .3 + ridge(p) * .8 - np.clip(groove(p) + fold(p), 0, 1) * .6 + fbm(p, 70, 3) * .15, bump=1.4, rough=.55)


@life('vent-brittle-star', 'max')
def _():
    # Ophioctenella acies: a small disc, notched between the arms, with five pairs of flat plates; five thin arms of many joints, each with three short spines at the side.
    b = Body(); arms = 5; disc = .066; pink, cream, amber = hexc('#c98663'), hexc('#d3b98f'), hexc('#9c5f36'); beat = lambda a: a * 2 * PI / arms + PI / 2
    lump(b, lambda A, K: disc * (1 - .17 * np.clip(-np.cos((A - PI / 2) * arms), 0, 1)**1.5) * np.sqrt(np.clip(1 - (2 * K - 1)**4, 0, 1)), -.006, .021, nu=90, nv=30)
    def shape(i, k):  # the arms curl a little, each in its own way
        a = beat(i); bend = [.5, -.42, .3, .55, -.5][i]; t = a + bend * k + .22 * np.sin(k * 7 + i * 1.7) * k; rad = disc * .7 + .42 * k; return np.array([math.cos(t) * rad, math.sin(t) * rad, .009 + .012 * k * math.sin(k * 5 + i)])
    def armor(p, v, u): seg = np.abs((v * 34) % 1 - .5) * 2; return mix(mix(np.broadcast_to(cream, p.shape), pink, .55 * (1 - sstep(.05, .5, v)) + .25 * (np.sin(v * 34 * PI / 2.5) > .5)), amber, sstep(.6, .9, seg) * .7)
    for i in range(arms):
        P = [shape(i, k) for k in np.linspace(0, 1, 14)]
        axis = (0, 0, 1); part = limb(b, f'arm{i}', P, [(0, .0165), (.1, .0145), (.5, .0095), (1, .0016)], armor, [(.02, .12, axis, dict(amp=.16, phase=i * 1.26, freq=.5)), (.3, .5, axis, dict(amp=.3, phase=i * 1.26 - 1., freq=.5)), (.6, .82, axis, dict(amp=.35, phase=i * 1.26 - 2., freq=.5))], nu=9, nv=70, flat=.72)
        part['bump'] = lambda p, u, v: 1 - np.abs((v * 34) % 1 - .5)**2 * 2; w = part['move'](np.array([shape(i, k) for k in np.linspace(0, 1, 70)]))
        for n in range(30):
            k = .1 + n * .029; q = shape(i, k); d = shape(i, k + .01) - q; d /= np.linalg.norm(d); o = np.array([-d[1], d[0], 0]); rr = float(curve([(0, .0165), (.1, .0145), (.5, .0095), (1, .0016)], np.array([k]))[0])
            for sg in (1, -1):
                for e in ((.0, .5) if n % 2 else (.0,)):
                    s = q + o * sg * rr * .8 + [0, 0, .004 * (e > 0)]; b.hard.tube([s, s + o * sg * rr * .8 + d * rr * .5 + [0, 0, e * rr], s + o * sg * rr * 1.5 + d * rr * 1.1 + [0, 0, e * rr * 1.5]], [(0, rr * .26), (1, rr * .05)], plain('#f3ead6', '#dcc6a0', 40), nu=4, nv=3, share=.001); row = w[min(69, int(k * 69))]; b.hard.parts[-1]['move'] = lambda p, row=row: np.broadcast_to(row, (len(p), 3)).copy()
    def plates(p):  # two smooth shields at the foot of each arm, touching each other
        a = np.arctan2(p[..., 1], p[..., 0]); R = np.hypot(p[..., 0], p[..., 1]); q = np.abs(((a - PI / 2) * arms / (2 * PI) + .5) % 1 - .5) * 2; return R, q, np.exp(-(((R - .044) / .016)**2 + ((q - .22) / .2)**2))
    def paint(p, n):
        R, q, sh = plates(p); c = mix(np.broadcast_to(pink, p.shape), cream, sstep(.12, .3, cells(p, 95, 2)) * .5); c = mix(c, hexc('#b9683f'), sstep(.3, .8, sh) * .75); c = mix(c, cream, np.exp(-(q / .035)**2) * sstep(.028, .04, R) * .6); return mix(c, cream, sstep(.1, -.4, n[..., 2]) * .7)
    return b.build('vent-brittle-star', paint, voxel=.0028, soft=2, relief=lambda p, n: sstep(.1, .3, cells(p, 95, 2)) * .5 + sstep(.3, .7, plates(p)[2]) * .5, bump=1.1, rough=.6, faces=(12000, 3200, 640), sizes=SMALL['sizes'])


@life('vent-limpet')
def _():
    # Pseudorimula midatlantica: a small cap with its top set back, fine ribs, a long slit in front of the top, and rust-brown minerals on it.
    b = Body(); ribs = 34
    def r(A, K):
        x = np.cos(A); y = np.sin(A); base = 1 / np.sqrt((x / .395)**2 + (y / .5)**2); prof = (1 - K)**.74 * (1 - .12 * np.sin(K * PI) * (y < 0) * -y) + .012; return base * prof * (1 + .02 * np.cos(A * ribs) * (1 - K)**.4 + .012 * np.sin(A * 3 + 1))
    lump(b, r, 0, .34, nu=204, nv=70, lean=(.025, -.17))
    b.loft([(0, .4, -.008), (0, .1, -.01), (0, -.4, -.008)], [(0, .1), (.3, .3), (.6, .32), (1, .12)], [(0, .02), (1, .02)], tag='foot', nu=24, nv=30)
    flesh = plain('#e3d3bd', '#b98f78', 20)
    for sg in (1, -1): b.hard.tube([(sg * .09, .42, .012), (sg * .13, .5, .02), (sg * .16, .54, .012)], [(0, .016), (1, .004)], flesh, nu=7, nv=9, share=.02)
    pale, straw, rust, dark = hexc('#d8cfb8'), hexc('#b0905c'), hexc('#7e4a22'), hexc('#3a2d22')
    def slit(p): return np.exp(-(((p[..., 0] - .012) / .022)**4 + ((p[..., 1] + .02) / .105)**4)) * (p[..., 2] > .1)
    def lines(p): a = np.arctan2(p[..., 1] + .17, p[..., 0] - .025); d = np.hypot(p[..., 0] - .025, p[..., 1] + .17); return np.cos(a * ribs) * .5 + .5, d
    def paint(p, n):
        k, d = lines(p); ring = np.sin(d * 85 + 2 * fbm(p, 6)) * .5 + .5; c = mix(np.broadcast_to(straw, p.shape), pale, k * .55 + .2 * ring); c = mix(c, rust, sstep(.42, .62, fbm(p, 7, 4)) * .8); c = mix(c, dark, sstep(.56, .72, fbm(p, 12, 9)) * .6 + (1 - k) * .16)
        c = mix(c, hexc('#e7d9c4'), (p[..., 2] < .004) * .8); return mix(c, dark * .35, slit(p)) * (.86 + .28 * fbm(p, 60, 2))[..., None]
    return b.build('vent-limpet', paint, voxel=.0062, soft=2, relief=lambda p, n: lines(p)[0] * .55 + np.sin(lines(p)[1] * 85) * .1 - slit(p) * 1.6 + fbm(p, 40, 3) * .5, bump=1.5, rough=.72, **SMALL)


@life('vent-scale-worm')
def _():
    # Branchipolynoe seepensis: a short crimson worm with ten pairs of round scales along its sides, a bare back between them, tufts of gills, and pale tips on its many feet.
    b = Body(); t = np.linspace(0, 1, 40); wide = [(0, .045), (.06, .085), (.2, .128), (.45, .148), (.7, .13), (.88, .085), (1, .035)]; high = [(0, .03), (.1, .052), (.45, .075), (.75, .062), (1, .02)]
    b.loft([(0, .455 - .9 * s, 0) for s in t], [(s, float(curve(wide, np.array([s]))[0])) for s in t], [(s, float(curve(high, np.array([s]))[0])) for s in t], tag='body', nu=40, nv=110, power=2.3)
    red, deep, orange = hexc('#a82e22'), hexc('#6d1716'), hexc('#d9774a'); ringed = lambda p: np.exp(-((((.455 - p[..., 1]) / .9 * 21) % 1 - .5) / .13)**2)
    def paint(p, n):
        x = np.abs(p[..., 0]); c = mix(np.broadcast_to(red, p.shape), deep, sstep(.4, .7, fbm(p, 12, 2)) * .5 + ringed(p) * .3); c = mix(c, orange, np.exp(-(p[..., 0] / .02)**2) * (.7 if True else 0) * (np.abs(n[..., 2]) > .3)); return mix(c, orange, sstep(.3, 1, n[..., 2]) * (1 - sstep(.03, .1, x)) * .35)
    leg = lambda p, v, u: mix(mix(np.broadcast_to(red, p.shape), hexc('#e0906a'), sstep(.35, .7, v)), hexc('#f2ecdc'), sstep(.72, .9, v)); bristle = plain('#e9dfc6', '#c9b182', 30); gill = plain('#e08a5a', '#c65a3a', 60)
    S0, C1 = hexc('#8e3a34'), hexc('#d8a08a')
    for sg in (1, -1):
        for i in range(19):
            s = .07 + i * .046; y = .455 - .9 * s; w = float(curve(wide, np.array([s]))[0]); long = .6 + .4 * math.sin((s + .06) * PI); q = np.array([sg * w * .86, y, -.018]); phase = -i * .62 + (0 if sg > 0 else PI); e = q + [sg * .082 * long, -.012, -.022]
            j = f'foot{sg}{i // 2}'
            if i % 2 == 0: b.joint(j, q + [0, -.02, 0], (0, 0, 1), amp=.2, phase=phase)
            b.hard.tube([q, q + [sg * .045 * long, 0, -.006], e], [(0, .021), (.5, .0165), (1, .0035)], leg, nu=7, nv=9, flat=.8, share=.01); held(b, j)
            for d in ((.03, .012, .004), (.034, -.006, -.004)): b.hard.tube([e - np.array([sg * .012, 0, 0]), e + np.array(d) * [sg, 1, 1] * long], [(0, .0032), (1, .0008)], bristle, nu=4, nv=3, share=.001); held(b, j)
            for k in range(3): a = q + [sg * .012, .01 - k * .01, .03]; b.hard.tube([a, a + [sg * (.012 + .008 * k), 0, .016], a + [sg * (.03 + .006 * k), .008 * (k - 1), .021]], [(0, .0052), (1, .0014)], gill, nu=5, nv=4, share=.001)
        for i in range(10):  # the scales overlap from front to back
            s = .085 + i * .088; y = .455 - .9 * s; w = float(curve(wide, np.array([s]))[0]); h = float(curve(high, np.array([s]))[0]); R = (.052 + .018 * math.sin(s * PI)); u = np.linspace(0, 2 * PI, 19); v = np.linspace(0, 1, 6)
            U, V = np.meshgrid(u, v, indexing='ij'); X = np.cos(U) * V * R * .95; Y = np.sin(U) * V * R * .84; out = w * .72; tilt = .5; P = np.stack([sg * (out + X * math.cos(tilt)), y + Y, h * .82 - X * math.sin(tilt) * (1 + X / R * .3) - Y * .14 + .012 * (1 - V**2) + .006], -1)
            def scale(p, u, v, c=np.array([sg * out, y])): d = np.hypot(p[..., 0] - c[0], p[..., 1] - c[1]) / R; q = mix(np.broadcast_to(S0, p.shape), C1, sstep(.55, .95, d) * .6); return mix(q, hexc('#5d6a86'), sstep(.45, .7, fbm(p, 18, i)) * .35 * (1 - sstep(.6, .9, d))) * (.85 + .3 * fbm(p, 60, 2))[..., None]
            b.hard.add(P if sg > 0 else P[::-1], scale, .02, lambda p, u, v: fbm(p, 70, 2) * .4, True)
            Q = P.copy(); Q[..., 2] -= .004; b.hard.add(Q[::-1] if sg > 0 else Q, scale, .004, None, True)
        b.hard.tube([(sg * .022, .435, -.012), (sg * .034, .478, -.016), (sg * .03, .505, -.02)], [(0, .015), (.6, .011), (1, .002)], plain('#d98560', '#b9492f', 30), nu=8, nv=9, share=.006)
        b.hard.tube([(sg * .03, .445, .012), (sg * .05, .485, .016)], [(0, .006), (1, .001)], bristle, nu=5, nv=5, share=.002)
        b.hard.tube([(sg * .012, -.44, .0), (sg * .03, -.49, .004)], [(0, .006), (1, .001)], bristle, nu=5, nv=5, share=.002)
    b.hard.tube([(0, .455, .014), (0, .495, .022)], [(0, .006), (1, .001)], bristle, nu=5, nv=5, share=.002)
    return b.build('vent-scale-worm', paint, voxel=.0044, soft=2, relief=lambda p, n: .5 - ringed(p) * .45 + fbm(p, 50, 3) * .15, bump=1.2, rough=.34, faces=(16000, 4000, 760), sizes=SMALL['sizes'])


@life('mirocaris-shrimp')
def _():
    # Mirocaris fortunata: a small whitish shrimp with a plain blunt head and no beak, joined pale eyes that cannot make a picture, short legs and thin feelers.
    b = Body(); line = [(0, .4, .008), (0, .3, .022), (0, .17, .03), (0, .05, .034), (0, -.09, .03), (0, -.23, .002), (0, -.35, -.04), (0, -.42, -.06)]
    wide = [(0, .034), (.06, .05), (.2, .066), (.38, .068), (.52, .056), (.68, .046), (.84, .031), (1, .014)]; high = [(0, .03), (.06, .046), (.2, .068), (.38, .074), (.52, .066), (.68, .054), (.84, .035), (1, .014)]
    tail = b.joint('tail', (0, -.1, .02), (1, 0, 0), amp=.07, phase=0, bias=.02, freq=.5); tip = b.joint('tailtip', (0, -.27, -.018), (1, 0, 0), tail, amp=.09, phase=-.8, freq=.5)
    b.loft(line, wide, high, move=[(.6, .76, tail), (.82, .92, tip)], tag='body', nu=36, nv=100); milk, blush, amber = hexc('#c4b196'), hexc('#a8735a'), hexc('#8a5230'); rings = [.035, -.04, -.115, -.19, -.26, -.325]
    def seam(p): y = p[..., 1] + .35 * (p[..., 2] - .03) * (p[..., 1] < .05); return np.max([np.exp(-((y - k) / .006)**2) for k in rings], 0)
    def paint(p, n):
        y = p[..., 1]; c = mix(np.broadcast_to(milk, p.shape), blush, sstep(.45, .75, fbm(p, 9, 3)) * .5); c = mix(c, amber, np.exp(-(((y - .2) / .1)**2 + ((p[..., 2] - .05) / .045)**2)) * .75); c = mix(c, amber, np.exp(-(p[..., 0] / .014)**2) * (n[..., 2] > 0) * sstep(.1, .0, y) * .5); c = mix(c, blush, np.exp(-((y - .1) / .03)**2) * sstep(-.3, -.7, n[..., 2]) * .4)
        return mix(c, hexc('#6f4a34'), seam(p) * .6) * (.93 + .14 * fbm(p, 70, 5))[..., None]
    glass = plain('#c9b08e', '#9c6a46', 26); clear = plain('#d3c2a8', '#b0906c', 30)
    b.hard.tube([(-.028, .405, .03), (0, .418, .033), (.028, .405, .03)], [(0, .013), (.5, .0125), (1, .013)], plain('#e6b8a4', '#f2ddcf', 60, .5), nu=9, nv=12, share=.008)  # the joined eyes
    for sg in (1, -1):
        for i, (l, up) in enumerate(((.62, .02), (.42, .07), (.36, .03))):
            q = np.array([sg * (.014 + .012 * (i == 0)), .405, .012 - .016 * (i == 0)]); path = [q, q + [sg * .035, .07, up * .7], q + [sg * .13 * l, .15, up], q + [sg * .32 * l, .17 - .2 * (i == 0), up * 1.1], q + [sg * .42 * l, .1 - .4 * (i == 0), up * .6]]
            limb(b, f'feeler{sg}{i}', path, [(0, .0085), (.14, .0042), (1, .0007)], clear, [(0, .08, (0, 0, 1), dict(amp=.12, phase=i * 1.3 + sg, freq=.5))], nu=5, nv=26)
        b.hard.tube([(sg * .026, .385, -.008), (sg * .042, .435, -.008), (sg * .044, .475, -.008)], [(0, .009), (.5, .019), (1, .006)], clear, nu=10, nv=10, flat=.25, share=.008)
        for i, (y, path, r) in enumerate(((.3, [(.045, .055, -.05), (.05, .11, -.075), (.035, .15, -.08)], .0105), (.265, [(.055, .04, -.05), (.07, .1, -.085), (.055, .15, -.09)], .0095), (.225, [(.075, .02, -.04), (.115, .02, -.1), (.125, .025, -.15)], .0085), (.185, [(.085, -.02, -.04), (.125, -.045, -.1), (.135, -.055, -.152)], .0085), (.145, [(.085, -.06, -.04), (.12, -.11, -.1), (.13, -.135, -.152)], .0085))):
            q = np.array([.036, y, -.022]); P = [q * [sg, 1, 1]] + [(q + np.array(d)) * [sg, 1, 1] for d in path]; phase = i * 2.1 + (0 if sg > 0 else PI); amp = .14 if i < 2 else .2
            limb(b, f'leg{sg}{i}', P, [(0, r * 1.15), (.35, r), (.8, r * (.9 if i < 2 else .5)), (1, r * (.75 if i < 2 else .16))], glass, [(0, .12, (0, 0, 1), dict(amp=amp, phase=phase)), (.32, .5, (0, sg, 0), dict(amp=amp * .7, phase=phase + PI / 2))][:1 if i < 2 else 2], nu=7, nv=18)
            if i < 2:
                e = np.array(P[-1]); d = np.array([-sg * .25, 1, -.1])
                for o in (1, -1): b.hard.tube([e - d * .008, e + d * .02 + [0, 0, o * .006], e + d * .04], [(0, r * .62), (.5, r * .42), (1, r * .1)], glass, nu=6, nv=7, share=.004); held(b, f'leg{sg}{i}0')
        for i in range(5):
            y = .02 - i * .066; z = [-.022, -.026, -.034, -.05, -.066][i]; q = np.array([sg * .028, y, z])
            if sg > 0: b.joint(f'paddle{i}', (0, y, z), (1, 0, 0), tail if i > 2 else None, amp=.42, phase=-i * .8, bias=-.1, rest=.25)
            b.hard.tube([q, q + [sg * .008, -.014, -.04], q + [sg * .009, -.034, -.076]], [(0, .0095), (.4, .015), (1, .004)], clear, nu=8, nv=9, flat=.4, share=.01); held(b, f'paddle{i}')
        for a, l, w in ((.32, .125, .028), (.68, .115, .028)):
            q = np.array([sg * .01, -.4, -.058]); d = np.array([sg * math.sin(a), -math.cos(a), -.2]); b.loft([q, q + d * l * .55, q + d * l], [(0, .01), (.55, w), (.85, w * .85), (1, w * .35)], [(0, .007), (1, .004)], move=[(-2, -1, tip)], tag='fan', nu=16, nv=24)
    b.loft([(0, -.39, -.056), (0, -.46, -.074), (0, -.51, -.086)], [(0, .018), (.6, .014), (1, .006)], [(0, .011), (1, .004)], move=[(-2, -1, tip)], tag='fan', nu=14, nv=20)
    return b.build('mirocaris-shrimp', paint, voxel=.0038, soft=2, relief=lambda p, n: .6 - seam(p) * .9 + fbm(p, 60, 3) * .12, bump=1.6, rough=.3, faces=(16000, 4000, 760), sizes=SMALL['sizes'])


@life('vent-whelk')
def _():
    # Phymorhynchus moskalevi: a stout white spindle of a shell with fine spiral ridges, half of its length the last whorl, a wide opening without a lid, and a big pale head without eyes.
    b = Body(); n, k, turns, g = 280, 44, 5.2, 1.72; th = np.linspace(0, 2 * PI * turns, n); q = np.exp((th - th[-1]) * math.log(g) / (2 * PI)); a = np.linspace(0, 2 * PI, k); flare = sstep(th[-1] - 1.3, th[-1], th)
    r, R, tall = .118 * q, .105 * q, .5; up = tall * (1 - q); face = 1.75; tilt = -.1
    out = R[None] + np.cos(a)[:, None] * r[None] * (1 + .22 * flare[None]); low = np.sin(a)[:, None]; h = up[None] + low * r[None] * face * np.where(low < 0, 1.22 + .35 * flare[None], .92)
    turn = th - th[-1] + PI + .85; X = np.cos(turn)[None] * out; Z = np.sin(turn)[None] * out; Y = -h
    P = np.stack([X, .13 + Y * math.cos(tilt) - Z * math.sin(tilt), .085 + Y * math.sin(tilt) + Z * math.cos(tilt)], -1); white, stain, rust = hexc('#cdc6b2'), hexc('#8f7a56'), hexc('#70451f')
    def shell(p, u, v): cord = np.sin(u * 2 * PI * 24) * .5 + .5; c = mix(np.broadcast_to(white, p.shape), stain, (1 - cord) * .7 + sstep(.45, .7, fbm(p, 9, 2)) * .35); return mix(c, rust, sstep(.55, .75, fbm(p, 7, 6)) * .55 + (1 - sstep(.05, .5, v)) * .4) * (.9 + .2 * fbm(p, 50, 3))[..., None]
    b.hard.add(P[::-1], lambda p, u, v: shell(p, 1 - u, v), 1., lambda p, u, v: (np.sin(u * 2 * PI * 24) * .5 + .5) * .8 + np.sin(v * 420 + 2 * np.sin(u * 9)) * .1 + fbm(p, 60, 2) * .2, True)
    mouth = P[:, -1]; c = mouth.mean(0); inner = np.stack([c + (mouth - c) * s + np.array([0, -.05, 0]) * (1 - s) * 2 for s in (.0, .4, .75, .93, 1)], 1); b.hard.add(inner[::-1], plain('#cdbfa6', '#8f7f68', 14), .06, None, True); b.hard.add(inner, plain('#cdbfa6', '#8f7f68', 14), .02, None, True)
    flesh, shade = hexc('#b8aa98'), hexc('#7e6a5e')
    b.loft([(-.03, -.26, -.098), (-.03, -.05, -.09), (-.02, .2, -.09), (0, .36, -.096)], [(0, .03), (.2, .075), (.6, .098), (.88, .092), (1, .05)], [(0, .012), (.4, .038), (.8, .034), (1, .014)], tag='foot', nu=28, nv=50, power=2.6)
    b.loft([(-.06, -.04, -.03), (-.045, .1, -.045), (-.02, .22, -.06)], [(0, .08), (.6, .095), (1, .07)], [(0, .05), (1, .035)], tag='neck', nu=24, nv=30)
    b.loft([(-.04, .14, -.05), (-.01, .29, -.035), (.005, .39, -.04)], [(0, .055), (.5, .052), (.85, .04), (1, .02)], [(0, .046), (.6, .042), (1, .018)], tag='head', nu=24, nv=30)
    for sg in (1, -1): b.hard.tube([(sg * .03, .33, -.022), (sg * .058, .39, -.008), (sg * .075, .45, -.02)], [(0, .013), (1, .004)], plain('#b8aa98', '#8a7466', 30), nu=8, nv=12, share=.02)
    b.hard.tube([(.003, .37, -.042), (.004, .43, -.05), (.0, .5, -.07)], [(0, .015), (.7, .012), (1, .009)], plain('#cbb6a8', '#a58a7e', 30), nu=9, nv=12, share=.02)
    return b.build('vent-whelk', lambda p, n: mix(np.broadcast_to(flesh, p.shape), shade, sstep(.4, .7, fbm(p, 16, 2)) * .6) * (.9 + .2 * fbm(p, 60))[..., None], voxel=.0042, soft=3, relief=lambda p, n: fbm(p, 45, 2) * .8, bump=1.3, rough=.5, faces=(14000, 3400, 700), sizes=SMALL['sizes'])


# --- the TAG vent field: chimneys, mats and lava --------------------------------------------------------
def spire(b, at, h, w, seed, lean=(0, 0), bulb=.2, z0=-.02, steps=5):
    """One chimney: it swells and narrows as it grows, and ends in a blunt open top."""
    r = np.random.default_rng(seed); q = np.linspace(.12, .95, steps) + r.uniform(-.04, .04, steps); s = r.uniform(.5, 1, steps); t = r.uniform(0, 6, steps)
    def f(A, K):
        body = 1.35 * np.exp(-K / .09) + 1.05 - .42 * K; swell = 1 + bulb * sum(k * np.exp(-((K - c - .02 * np.sin(A + a)) / .055)**2) for c, k, a in zip(q, s, t)); rough = 1 + .75 * crust(A, K, h, seed, 5.) + .5 * crust(A, K, h, seed + 9, 14.)
        return w * body * swell * rough * np.sqrt(np.clip(1 - np.clip((K - .93) / .075, 0, 1)**2.4, 0, 1))
    lump(b, f, z0, h, at, nu=64, nv=130, lean=lean); return np.array([at[0] + lean[0], at[1] + lean[1], h])


def minerals(base, pale, rust, dark, tips=(), hole=.012):
    """Paint for a chimney: pale crystals on what is young, rust and grey on what is old, and a dark opening at each tip."""
    B, P, T, D = [hexc(c) for c in (base, pale, rust, dark)]
    def f(p, n):
        z = p[..., 2]; a = fbm(p * np.array([1, 1, .55]), 7, 3); c = mix(np.broadcast_to(B, p.shape), P, sstep(.42, .66, fbm(p, 12, 6)) * .7); c = mix(c, T, sstep(.5, .72, a + .16 * (1 - sstep(.0, .3, z))) * .75); c = mix(c, D, sstep(.5, .7, fbm(p, 17, 11)) * .55 + sstep(.35, -.5, n[..., 2]) * .25)
        for t in tips:
            d = np.linalg.norm(p - t, axis=-1); c = mix(c, P * 1.05, (1 - sstep(hole * 1.6, hole * 6, d)) * .8)
            e = np.hypot(p[..., 0] - t[0], p[..., 1] - t[1]); c = mix(c, np.array([.05, .045, .04]), (1 - sstep(hole * .7, hole * 1.15, e)) * (np.abs(z - t[2]) < hole * 3))
        return np.clip(c, 0, 1) * (.74 + .46 * fbm(p, 60, 4, 3))[..., None]
    return f


def crystals(p, n): return (1 - np.minimum(cells(p, 34, 2), .7)) * .7 + (1 - np.minimum(cells(p, 85, 5), .7)) * .5 + fbm(p, 20, 7) * .8


@life('white-smoker', 'z')
def _():
    # A group of short zinc-rich chimneys on one mound, as at the Kremlin area of TAG: pale grey to cream, lumpy, with blunt open tops. The cloudy water is left out.
    b = Body(); tips = []
    for i, (x, y, h, w, lx, ly) in enumerate(((0, 0, 1., .066, .03, -.02), (.12, .05, .74, .056, .05, .02), (-.12, .04, .82, .058, -.045, .01), (.03, -.13, .52, .05, .01, -.05), (-.1, -.11, .38, .046, -.04, -.03), (.17, -.08, .33, .042, .05, -.02), (-.2, .0, .3, .04, -.04, .0), (.02, .14, .46, .048, .0, .04))): tips.append(spire(b, (x, y), h, w, i + 4, (lx, ly), .3, steps=4 + int(h * 4)))
    lump(b, lambda A, K: (.34 + .1 * crust(A, K, .15, 3, 3.) + .05 * np.sin(A * 3 + 1)) * np.sqrt(np.clip(1 - K**1.2, 0, 1)), -.05, .17, nu=80, nv=50)
    return b.build('white-smoker', minerals('#8f8a78', '#cfc9b4', '#8a5a2a', '#45423c', tips), voxel=.0078, soft=1, relief=crystals, bump=2., rough=.8, **SMALL)


@life('beehive-chimney', 'z')
def _():
    # Swollen, round-topped chimneys that hot water seeps through all over: thin shelves lie on each other like the straw rings of a beehive.
    b = Body()
    def hive(at, h, w, seed, lean):
        r = np.random.default_rng(seed); rings = int(7 + h * 11); j = r.uniform(0, 6, 3)
        def f(A, K):
            dome = np.sqrt(np.clip(1 - np.clip((K - .32) / .7, 0, 1)**2.3, 0, 1)) * (.82 + .24 * np.sin(np.clip(K * 2.2, 0, 1) * PI * .5)); q = (K * rings + .16 * np.sin(A * 2 + j[0]) + .5 * crust(A, K, h, seed, 4.)); saw = q - np.floor(q); shelf = 1 + .1 * (1 - saw)**1.5 * sstep(0, .12, saw) * (1 - .5 * K) - .04
            return w * dome * shelf * (1 + .5 * crust(A, K, h, seed + 5, 6.) + .035 * np.sin(A * 3 + j[1]))
        lump(b, f, -.03, h, at, nu=90, nv=190, lean=lean)
    hive((0, 0), 1., .215, 3, (.03, .0)); hive((.27, .05), .62, .155, 6, (.03, .01)); hive((-.2, -.17), .48, .135, 9, (-.03, -.03)); hive((-.16, .2), .36, .11, 12, (-.02, .03)); hive((.17, -.2), .26, .09, 15, (.02, -.02))
    lump(b, lambda A, K: (.41 + .12 * crust(A, K, .12, 3, 3.)) * np.sqrt(np.clip(1 - K**1.2, 0, 1)), -.05, .12, nu=80, nv=40)
    base = minerals('#77725f', '#b5ad93', '#7d5024', '#35322d')
    def paint(p, n): c = base(p, n); return mix(c, c * .5, sstep(.05, -.55, n[..., 2]) * .8) * (.92 + .16 * sstep(-.1, .5, n[..., 2]))[..., None]
    return b.build('beehive-chimney', paint, voxel=.0062, soft=1, relief=crystals, bump=1.8, rough=.85, faces=(12000, 3000, 600), sizes=SMALL['sizes'])


@life('bacterial-mat', 'x')
def _():
    # A soft rust-orange mat, made by microbes that live on iron: lumpy like curds, cracked, thin at its ragged edge, with paler and yellower tufts.
    b = Body(); nu, nv = 181, 90; a = np.linspace(0, 2 * PI, nu); k = np.linspace(0, 1, nv)**.85; A, K = np.meshgrid(a, k, indexing='ij'); X, Y = np.cos(A), np.sin(A)
    edge = .43 + .1 * (fbm(np.stack([X, Y, 0 * X], -1), 1.2, 4) - .5) * 2 + .02 * np.sin(A * 5 + 1) + .09 * (fbm(np.stack([X, Y, 0 * X], -1), 5, 21) - .5) * 2 + .03 * (noise(np.stack([X, Y, 0 * X], -1), 17, 4) - .5); x, y = X * K * edge, Y * K * edge * .86; q = np.stack([x, y, 0 * x], -1)
    knob = lambda s, seed: np.sqrt(np.clip(1 - (cells(q, s, seed) / .75)**2, 0, 1)); z = (.012 + .034 * knob(8, 3) * sstep(.3, .6, fbm(q, 4, 8)) + .02 * knob(15, 9) + .009 * knob(34, 5)) * np.sqrt(np.clip(1 - K**6, 0, 1)) + .022 * np.exp(-((x - .1)**2 + (y + .06)**2) / .03) * (1 - K**4)
    v = np.concatenate([np.stack([x, y, z], -1)[:-1, 1:].reshape(-1, 3), np.stack([x, y, 0 * z - .02], -1)[:-1, -1], [(0, 0, float(z[0, 0])), (0, 0, -.02)]]); m, w = nu - 1, nv - 1; f = []
    for i in range(m):
        j = (i + 1) % m; f += [(i * w + c, i * w + c + 1, j * w + c + 1, j * w + c) for c in range(w - 1)] + [(i * w + w - 1, m * w + i, m * w + j, j * w + w - 1), (m * w + m, i * w, j * w), (m * w + m + 1, m * w + j, m * w + i)]
    b.pieces.append(dict(v=v, f=f, C=v[:1], t=np.zeros(1), w=np.ones(1), h=np.ones(1), X=np.eye(3)[:1], Z=np.eye(3)[2:], move=None, tag=None))
    ochre, rust, yellow, white, dark = [hexc(c) for c in ('#8a5a26', '#582c10', '#b0822e', '#cfc2a0', '#33200f')]
    def paint(p, n):
        q = p * np.array([1, 1, 0]); c = mix(np.broadcast_to(ochre, p.shape), rust, sstep(.4, .68, fbm(q, 6, 2)) * .8); c = mix(c, yellow, sstep(.45, .7, fbm(q, 9, 7)) * .75); c = mix(c, white, sstep(.62, .78, fbm(q, 13, 12)) * sstep(.03, .06, p[..., 2]) * .75); crack = sstep(.55, .8, cells(q, 15, 9)); c = mix(c, dark, np.clip(crack * .6 + sstep(.012, .0, p[..., 2]) * .5, 0, .85))
        return c * (.75 + .5 * fbm(p, 60, 4))[..., None]
    return b.build('bacterial-mat', paint, voxel=.0062, soft=1, relief=lambda p, n: (1 - np.minimum(cells(p, 34, 5), .8)) * .8 + fbm(p, 80, 3) * .9, bump=1.6, rough=.95, **SMALL)


@life('pillow-lava', 'x')
def _():
    # Rounded lumps of basalt that squeezed out under water and froze: fine ridges like corduroy, cracks, a dark glassy skin, and pale mud on top.
    b = Body(); r = np.random.default_rng(11); spec = [((-.2, .02, .07), (.2, .17, .125), .3), ((.17, .05, .06), (.19, .15, .12), 1.2), ((0, .2, .05), (.17, .12, .1), .1), ((.02, -.2, .045), (.19, .12, .1), -.35), ((.36, -.12, .03), (.12, .15, .08), .2), ((-.36, -.14, .03), (.125, .1, .08), .9), ((-.33, .2, .02), (.13, .11, .075), -.5), ((.3, .23, .02), (.13, .1, .075), .7), ((.02, .01, .145), (.14, .115, .085), .9), ((.2, -.24, .01), (.1, .09, .06), -.6)]
    for i, (c, s, turn) in enumerate(spec):
        d = np.array([math.cos(turn), math.sin(turn), r.uniform(-.12, .12)]); side = np.array([-math.sin(turn), math.cos(turn), 0]); l = s[0]; t = np.linspace(-1, 1, 15); bend = r.uniform(-.25, .25); c = np.array(c)
        cap = (1 - np.abs(t)**3.2)**(1 / 2.2); k = (t + 1) / 2; swell = 1 + .1 * np.sin(k * 5 + i); b.loft([c + d * l * u + side * bend * l * u * u for u in t], list(zip(k, s[1] * cap * swell)), list(zip(k, s[2] * cap * swell)), tag=f'p{i}', nu=36, nv=26, power=2.15)
    def which(p):
        best = np.full(p.shape[:-1], 1e9); along = np.zeros(p.shape[:-1]); num = np.zeros(p.shape[:-1]); second = best.copy()
        for i in range(len(spec)): d, t = b.near(p, f'p{i}'); m = d < best; second = np.where(m, best, np.minimum(second, d)); along = np.where(m, t, along); num = np.where(m, i, num); best = np.minimum(best, d)
        return along, num, second - best
    memo = {}
    def look(p):
        key = (len(p), float(p[0].sum()), float(p[-1].sum()))
        if key not in memo: memo[key] = which(p)
        return memo[key]
    def cord(p):
        t, i, gap = look(p); s = np.array([x[1][0] for x in spec])[i.astype(int)]; turn = np.array([x[2] for x in spec])[i.astype(int)]; u = (p[..., 0] - np.array([x[0][0] for x in spec])[i.astype(int)]) * np.cos(turn) + (p[..., 1] - np.array([x[0][1] for x in spec])[i.astype(int)]) * np.sin(turn)
        return (np.sin(u * 230 + 3 * fbm(p, 7, 3) * 2) * .5 + .5) * sstep(.32, .5, fbm(p, 4, 6))
    def crack(p): return sstep(.12, .03, np.abs(fbm(p, 5, 21) - .5) * 4) * sstep(.45, .6, fbm(p, 4, 14))
    base, glass, mud, brown = [hexc(c) for c in ('#46464a', '#1f2023', '#9b8d74', '#5e4c3c')]
    def paint(p, n):
        _, _, gap = look(p); c = mix(np.broadcast_to(base, p.shape), brown, sstep(.42, .7, fbm(p, 6, 2)) * .55); c = mix(c, glass, (1 - cord(p)) * .4 + sstep(.55, .7, fbm(p, 10, 8)) * .4); dust = sstep(.45, .95, n[..., 2] + (fbm(p, 9, 5) - .5) * .7 + .12 * (cord(p) - .5) * -1); c = mix(c, mud, np.clip(dust * .72 + sstep(.22, .0, gap) * .6 * (n[..., 2] > .1), 0, .9))
        return mix(c, glass * .6, crack(p) * .8) * (.8 + .4 * fbm(p, 55, 4))[..., None]
    return b.build('pillow-lava', paint, voxel=.0066, soft=2, relief=lambda p, n: cord(p) * .55 - crack(p) * .7 + fbm(p, 40, 3) * .6, bump=1.7, rough=.8, **SMALL)


# --- the Mariana Trench ---------------------------------------------------------------------------------
@life('supergiant-amphipod')
def _():
    # Alicella gigantea: a white, arched body flattened from side to side, large side plates, long back legs with broad thighs, and a tail that ends in long pointed prongs.
    b = Body(); line = [(0, .4, -.012), (0, .33, .035), (0, .2, .078), (0, .05, .088), (0, -.1, .062), (0, -.22, .012), (0, -.31, -.03), (0, -.37, -.052)]
    wide = [(0, .032), (.08, .056), (.25, .076), (.45, .078), (.62, .064), (.78, .046), (.92, .032), (1, .02)]; high = [(0, .036), (.08, .066), (.25, .098), (.45, .102), (.62, .084), (.78, .062), (.92, .038), (1, .02)]
    hind = b.joint('hind', (0, -.13, .05), (1, 0, 0), amp=.06, phase=.4); last = b.joint('last', (0, -.28, -.015), (1, 0, 0), hind, amp=.1, phase=-.4)
    b.loft(line, wide, high, move=[(.6, .74, hind), (.84, .92, last)], tag='body', nu=40, nv=110)
    seams = [.325, .275, .22, .16, .1, .035, -.035, -.115, -.19, -.262, -.31, -.345]
    def seam(p): y = p[..., 1] - .28 * (p[..., 2] - .06) * np.clip((p[..., 1] - .02) * 6, -1, 1); return np.max([np.exp(-((y - k) / .004)**2) for k in seams], 0)
    white, warm, amber = hexc('#d9cdb2'), hexc('#bda47a'), hexc('#c08a40')
    def paint(p, n):
        c = mix(np.broadcast_to(white, p.shape), warm, sstep(.4, .72, fbm(p, 6, 3)) * .6 + sstep(.0, -.8, n[..., 2]) * .3); c = mix(c, amber, np.exp(-(((p[..., 1] - .4) / .03)**2 + ((p[..., 2] - .01) / .035)**2)) * .45); return mix(c, hexc('#b79a6c'), seam(p) * .5) * (.94 + .12 * fbm(p, 60, 4))[..., None]
    shell = plain('#d6c8a8', '#ab8f60', 22, .55); claw = plain('#c9b58c', '#98753f', 40)
    for sg in (1, -1):
        for i, (y, z, w, h) in enumerate(((.3, -.03, .036, .055), (.245, -.03, .038, .072), (.185, -.028, .042, .088), (.115, -.028, .056, .092))):  # the large plates at the sides
            x = [.056, .066, .074, .076][i]; b.loft([(sg * x * .9, y, z + h * .8), (sg * (x + .004), y - .002, z), (sg * (x - .004), y - .006, z - h * .85)], [(0, w * .7), (.6, w * .92), (.9, w * .75), (1, w * .45)], [(0, .012), (1, .006)], up=(1, 0, 0), tag='plate', nu=22, nv=26)
        q = b.hard
        for i, (P, w) in enumerate((([(.024, .418, .012), (.034, .465, .02), (.05, .5, -.02), (.06, .505, -.075)], .011), ([(.032, .405, -.008), (.05, .45, .0), (.082, .48, -.06), (.1, .47, -.17), (.106, .45, -.25)], .0135))):
            limb(b, f'feeler{sg}{i}', np.array(P) * [sg, 1, 1], [(0, w), (.25, w * .72), (.4, w * .36), (1, w * .08)], shell, [(0, .12, (0, 0, 1), dict(amp=.14, phase=i * 1.2 + sg, freq=.5))], nu=8, nv=26)
        for i, (y, P, w) in enumerate(((.3, [(.0, .01, -.05), (.004, .045, -.085), (-.004, .08, -.075)], .0145), (.25, [(.0, -.0, -.06), (.004, .03, -.115), (-.004, .075, -.125)], .012),
                (.185, [(.012, .02, -.085), (.022, .012, -.15), (.026, .035, -.2)], .0115), (.12, [(.012, .012, -.09), (.024, -.005, -.155), (.028, .02, -.21)], .0115))):
            a = np.array([[.05, .054, .06, .062][i], y, -.045]); phase = i * 2.1 + (0 if sg > 0 else PI)
            limb(b, f'leg{sg}{i}', [a * [sg, 1, 1]] + [(a + np.array(d)) * [sg, 1, 1] for d in P], [(0, w * 1.25), (.4, w), (.8, w * .72), (1, w * .14)], shell, [(0, .12, (1, 0, 0), dict(amp=.16, phase=phase)), (.35, .5, (1, 0, 0), dict(amp=.14, phase=phase + PI / 2))][:1 if i < 3 else 2], nu=8, nv=20)
        for i, (y, P, w) in enumerate(((.045, [(.03, -.02, -.06), (.085, .015, -.115), (.12, -.01, -.2), (.13, .015, -.235)], .0125), (-.01, [(.034, -.035, -.055), (.105, -.035, -.09), (.155, -.085, -.18), (.165, -.075, -.225)], .0135), (-.065, [(.032, -.045, -.045), (.105, -.075, -.07), (.16, -.15, -.15), (.17, -.15, -.2)], .013))):
            a = np.array([.056, y, -.012]); phase = (i + 4) * 2.1 + (0 if sg > 0 else PI); path = [a * [sg, 1, 1]] + [(a + np.array(d)) * [sg, 1, 1] for d in P]
            limb(b, f'leg{sg}{i + 4}', path, [(0, w * 2.4), (.16, w * 2.8), (.28, w * 1.6), (.36, w), (.7, w * .8), (1, w * .12)], shell, [(0, .12, (0, sg, 0), dict(amp=.12, phase=phase)), (.26, .4, (0, sg, 0), dict(amp=.16, phase=phase + PI / 2))], nu=10, nv=26, flat=.6)
        for i in range(3):  # the swimming legs under the tail beat together
            y = -.125 - i * .062; z = -.03 - i * .024; a = np.array([sg * .03, y, z])
            if sg > 0: b.joint(f'oar{i}', (0, y, z), (1, 0, 0), hind, amp=.5, phase=-i * .7, bias=-.25, rest=.2, freq=2)
            for o in (0, 1): q.tube([a, a + [sg * (.008 + .012 * o), -.008, -.045], a + [sg * (.012 + .02 * o), -.035, -.1]], [(0, .013), (.45, .0095), (1, .0015)], shell, nu=7, nv=9, flat=.6, share=.01); held(b, f'oar{i}')
        for i, (y, z, a1, up, l, w) in enumerate(((-.315, -.05, .42, -.34, .15, .0125), (-.345, -.055, .3, -.18, .13, .0115), (-.365, -.052, .5, .02, .145, .013))):  # three pairs of forked prongs
            a = np.array([sg * .02, y, z]); d = np.array([sg * math.sin(a1), -math.cos(a1), up]); d /= np.linalg.norm(d); m = a + d * l * .42; q.tube([a - d * .01, (a + m) / 2, m], [(0, w), (1, w * .85)], shell, nu=8, nv=6, share=.006); held(b, 'last')
            for o in (1, -1): e = d + np.array([sg * o * .13, 0, .05 * o]); q.tube([m - d * .006, m + e * l * .34, m + e * l * .66], [(0, w * .72), (.4, w * .62), (1, w * .06)], shell, nu=8, nv=10, share=.008, flat=.6); held(b, 'last')
        q.tube([(sg * .009, -.355, -.03), (sg * .012, -.4, -.038), (sg * .009, -.45, -.05)], [(0, .012), (.5, .0095), (1, .001)], shell, nu=8, nv=9, share=.006, flat=.5); held(b, 'last')
        for y, z in ((.385, -.04), (.36, -.055)): q.tube([(sg * .018, y, z + .015), (sg * .02, y + .012, z - .015), (sg * .012, y + .02, z - .04)], [(0, .014), (1, .004)], claw, nu=7, nv=7, share=.004)
        q.ball((sg * .0335, .39, .012), (.004, .009, .014), plain('#e0a04c', '#efe0c4', 60), nu=12, nv=9, share=.004)
    return b.build('supergiant-amphipod', paint, voxel=.0044, soft=2, relief=lambda p, n: .6 - seam(p) * .6 + fbm(p, 50, 3) * .12, bump=1.2, rough=.3)


@life('hadal-cusk-eel')
def _():
    # Bassozetus: a soft, heavy front with a swollen snout, tiny eyes and a wide mouth, a body that thins to a point, long low fins that meet at the tail, and two threads under the throat.
    W = [(0, .012), (.015, .024), (.05, .039), (.1, .049), (.17, .052), (.27, .047), (.4, .036), (.56, .025), (.74, .0145), (.9, .0065), (1, .0022)]
    top = [(0, .006), (.012, .023), (.045, .041), (.1, .056), (.17, .068), (.26, .07), (.4, .058), (.56, .043), (.74, .026), (.9, .011), (1, .003)]
    bottom = [(0, -.012), (.015, -.03), (.05, -.046), (.1, -.058), (.17, -.066), (.27, -.066), (.4, -.054), (.56, -.04), (.74, -.024), (.9, -.011), (1, -.003)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#77737c'), (1 - sstep(.15, .24, s)) * .45); c = mix(c, hexc('#8a93a3'), np.exp(-(((s - .27) / .08)**2 + ((k + .45) / .4)**2)) * .5); q = np.abs(np.sin((s * 58 - np.abs(aa - 1.5) * 2.3) * PI)); c = c * (1 - .13 * sstep(.75, 1, q) * sstep(.24, .3, s))[..., None]
        for s0, k0 in ((.022, .45), (.045, .75), (.075, .55), (.05, -.05), (.09, .1), (.12, .5)): c = mix(c, hexc('#3b3640'), np.exp(-(((s - s0) / .0035)**2 + ((k - k0) / .07)**2)) * .6)
        return mix(c, hexc('#5a5560'), sstep(.72, 1, s) * .5)
    low = tint('#8a8089', '#544e5a', .45, .4, rays=110, dark=.2)
    def extra(m, f):
        for sg in (1, -1): q = m.surf(.115, PI - .12, .05) * [sg, 1, 1]; m.tube([q, q + [sg * .008, .0, -.03], q + [sg * .014, -.05, -.055], q + [sg * .016, -.12, -.066]], [(0, .0032), (.6, .002), (1, .0006)], plain('#a79ba0', '#7d727b', 40), nu=6, nv=18, share=.012)
    return bony('hadal-cusk-eel', W, top, bottom, '#8a7068', '#9d877e', (.006, [(0, .02), (.5, .04), (1, .02)], .003), [(.2, .985, [(0, .006), (.05, .02), (.3, .03), (.7, .027), (.93, .015), (1, .003)], [(0, .015), (1, .03)], low)], [(.4, .985, [(0, .006), (.06, .02), (.3, .026), (.7, .024), (.93, .014), (1, .003)], [(0, .015), (1, .03)], low)],
                (.185, .225, 1.72, .07, .075, tint('#6f6872', '#4b4652', .4, .4, rays=14)), None, None, eye=(.068, .98, .0075, '#40444c'), gill=.172, mark=mark, line=-.1, soft=.8, scales=0, relief=.45, mouth=.085, rough=.42, lateral=.35)


@life('abyssal-grenadier')
def _():
    # Coryphaenoides yaquinae: a big head with a blunt snout over the mouth and a chin barbel, one tall first fin, and a body that tapers to a whip with a deeper fin below than above.
    W = [(0, .01), (.02, .022), (.06, .037), (.11, .045), (.17, .047), (.25, .041), (.36, .03), (.5, .02), (.66, .0125), (.82, .0065), (.94, .003), (1, .0012)]
    top = [(0, -.006), (.015, .014), (.05, .034), (.1, .054), (.16, .069), (.23, .074), (.32, .062), (.46, .044), (.62, .029), (.8, .015), (.93, .006), (1, .001)]
    bottom = [(0, -.022), (.02, -.036), (.05, -.05), (.1, -.066), (.17, -.076), (.25, -.074), (.34, -.06), (.46, -.044), (.62, -.028), (.8, -.0145), (.93, -.0065), (1, -.0015)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#5a5a68'), (1 - sstep(.13, .2, s)) * .5); c = mix(c, hexc('#3f4052'), np.exp(-(((s - .23) / .07)**2 + ((k + .8) / .4)**2)) * .5); ridge = np.exp(-((aa - 1.25 - .9 * s) / .06)**2) * (1 - sstep(.1, .14, s)); return mix(c, hexc('#a7a6ae'), ridge * .4)
    low = tint('#6d6a75', '#3d3b46', .4, .4, rays=100, dark=.22)
    def extra(m, f):
        q = m.surf(.062, PI, .05); m.tube([q, q + [0, .006, -.016], q + [0, -.006, -.034]], [(0, .0028), (1, .0006)], plain('#7f7a80'), nu=6, nv=9, share=.006); q = m.surf(.252, 0, .1); m.tube([q, q + [0, -.022, .07], q + [0, -.052, .135]], [(0, .0036), (1, .0007)], plain('#777480', '#4d4a55', 40), nu=7, nv=12, share=.01)
    return bony('abyssal-grenadier', W, top, bottom, '#625d64', '#7c777f', (.0045, [(0, .004), (.5, .012), (1, .004)], .0015), [(.25, .31, [(0, .118), (.2, .11), (.55, .07), (1, .02)], [(0, .05), (1, .03)], tint('#5f5c68', '#3a3843', .5, .3, rays=11)), (.4, .985, [(0, .003), (.3, .006), (1, .005)], [(0, .008), (1, .012)], low)], [(.31, .985, [(0, .008), (.08, .024), (.35, .025), (.7, .018), (1, .006)], [(0, .014), (1, .02)], low)],
                (.205, .235, 1.62, .1, .06, tint('#64616c', '#43414b', .4, .4, rays=14)), (.225, .25, .065), None, eye=(.082, 1.05, .0165, '#8d99a6'), gill=.182, mark=mark, line=.05, soft=.8, scales=120, relief=.6, mouth=.07, rough=.36, lateral=.4)


@life('hadal-scale-worm')
def _():
    # Macellicephalinae: a flat blue-white worm with two rows of thin scales that almost meet, a gold tuft of bristles on every foot, and long white feelers, longest at the tail.
    b = Body(); t = np.linspace(0, 1, 40); L = .56; top = .33; wide = [(0, .045), (.06, .08), (.25, .105), (.55, .112), (.8, .088), (.94, .05), (1, .025)]; high = [(0, .02), (.12, .04), (.5, .052), (.85, .036), (1, .014)]
    W = lambda s: float(curve(wide, np.array([s]))[0]); H = lambda s: float(curve(high, np.array([s]))[0])
    b.loft([(0, top - L * s, 0) for s in t], [(s, W(s)) for s in t], [(s, H(s)) for s in t], tag='body', nu=40, nv=110, power=2.3)
    white, blue, deep = hexc('#cfe0e6'), hexc('#9fc6d4'), hexc('#2f7f98'); ringed = lambda p: np.exp(-((((top - p[..., 1]) / L * 18) % 1 - .5) / .13)**2)
    def paint(p, n):
        x = np.abs(p[..., 0]); s = (top - p[..., 1]) / L; c = mix(np.broadcast_to(white, p.shape), blue, sstep(.35, .7, fbm(p, 12, 2)) * .6 + ringed(p) * .25)
        return mix(c, deep, (1 - sstep(.006, .016, x)) * sstep(.1, .16, s) * (1 - sstep(.88, .98, s)) * (n[..., 2] > 0) * .85)  # the dark gut shows between the scales
    leg = lambda p, v, u: mix(np.broadcast_to(blue, p.shape), white, sstep(.2, .8, v)); gold = plain('#ead9a0', '#c8a95c', 30); thread = plain('#f2f6f4', '#cfe0e4', 30)
    for sg in (1, -1):
        for i in range(17):
            s = .07 + i * .053; y = top - L * s; w = W(s); long = .62 + .38 * math.sin((s + .04) * PI); back = -.012 - .05 * s; q = np.array([sg * w * .84, y, -.012]); e = q + [sg * .062 * long, back, -.014]; j = f'foot{sg}{i // 2}'
            if i % 2 == 0: b.joint(j, q + [0, -.015, 0], (0, 0, 1), amp=.24, phase=-i * .62 + (0 if sg > 0 else PI))
            b.hard.tube([q, q + [sg * .034 * long, back * .4, -.004], e], [(0, .0165), (.5, .0125), (1, .004)], leg, nu=7, nv=8, flat=.75, share=.01); held(b, j)
            for k in range(5): d = np.array([sg * (.05 + .004 * (k % 2)), back * .7 + (k - 2) * .009, -.004 + .005 * ((k * 2) % 3 - 1)]) * long; a = e - np.array([sg * .014, 0, 0]); b.hard.tube([a, a + d * .55, a + d], [(0, .0036), (.7, .0024), (1, .0006)], gold, nu=4, nv=4, share=.001); held(b, j)
            if i % 2: a = q + [sg * .01, 0, .014]; b.hard.tube([a, a + [sg * .06, back, .03], a + [sg * .125 * long, back * 2.6, .026]], [(0, .0034), (1, .0007)], thread, nu=4, nv=6, share=.001); held(b, j)
        for i in range(9):  # thin scales, each over the one behind it
            s = .1 + i * .098; y = top - L * s; w = W(s); h = H(s); R = .052 + .012 * math.sin(s * PI); u = np.linspace(0, 2 * PI, 21); v = np.linspace(0, 1, 6); U, V = np.meshgrid(u, v, indexing='ij'); X = np.cos(U) * V * w * .5; Y = np.sin(U) * V * R
            P = np.stack([sg * (w * .52 + X), y + Y, h * (1.02 - .42 * ((w * .52 + X) / w)**2) + Y * .12 + .006 * (1 - V**2) + .004], -1)
            def scale(p, u, v, c=np.array([sg * w * .52, y]), w=w, R=R): d = np.hypot((p[..., 0] - c[0]) / (w * .5), (p[..., 1] - c[1]) / R); return mix(mix(np.broadcast_to(blue, p.shape), white, sstep(.3, .75, fbm(p, 16, i))), hexc('#f7fbfa'), sstep(.8, .98, d) * .7) * (.92 + .14 * fbm(p, 60, 2))[..., None]
            b.hard.add(P if sg > 0 else P[::-1], scale, .02, lambda p, u, v: fbm(p, 70, 2) * .3, True); Q = P.copy(); Q[..., 2] -= .003; b.hard.add(Q[::-1] if sg > 0 else Q, scale, .004, None, True)
        for x, l, o in ((.02, .115, .025), (.034, .13, .065), (.045, .1, .1)): a = np.array([sg * x, top - .012, .004]); b.hard.tube([a, a + [sg * o * .4, l * .6, .012], a + [sg * o, l, .004]], [(0, .0062), (.6, .0036), (1, .0008)], thread, nu=6, nv=8, share=.003)
        for x, l, o in ((.008, .26, .02), (.016, .235, .055), (.024, .19, .1), (.034, .14, .13)): a = np.array([sg * x, top - L * .965, .002]); b.hard.tube([a, a + [sg * o * .35, -l * .5, .012], a + [sg * o, -l, .002]], [(0, .0066), (.6, .0038), (1, .0008)], thread, nu=6, nv=9, share=.003)
    b.loft([(0, top + .012, .012), (0, top - .025, .03), (0, top - .065, .034)], [(0, .03), (.5, .056), (1, .04)], [(0, .012), (.5, .017), (1, .012)], tag='head', nu=26, nv=20)
    return b.build('hadal-scale-worm', paint, voxel=.0036, soft=2, relief=lambda p, n: .5 - ringed(p) * .4 + fbm(p, 50, 3) * .15, bump=1., rough=.32, faces=(16000, 4000, 760), sizes=SMALL['sizes'])


@life('hadal-anemone', 'z')
def _():
    # Galatheanthemum: a slim column inside a dark, wrinkled tube that it makes itself, on a small foot, with a white crown of long thin tentacles.
    b = Body(); bend = lambda k: np.array([.05 * math.sin(k * 2.6), .02 * math.sin(k * 3.5), 0]); H = .76; P = [bend(k) + [0, 0, -.5 + H * k] for k in np.linspace(0, 1, 14)]
    b.loft(P, [(0, .075), (.05, .043), (.12, .034), (.4, .041), (.7, .05), (.93, .06), (1, .064)], tag='tube', nu=36, nv=120); b.loft([P[-2], P[-1] + [0, 0, .02], P[-1] + [0, 0, .055]], [(0, .046), (.6, .058), (1, .075)], tag='polyp', nu=36, nv=30)
    dark, brown, pale, white = [hexc(c) for c in ('#2b221c', '#5a4430', '#8d7a60', '#ece8e2')]; e = P[-1]
    def wrinkle(p): return np.sin(p[..., 2] * 130 + 22 * fbm(p, 7, 4)) * .5 + .5
    def paint(p, n):
        z = p[..., 2]; c = mix(np.broadcast_to(dark, p.shape), brown, sstep(.35, .75, wrinkle(p)) * .65); c = mix(c, pale, sstep(.5, .72, fbm(p * np.array([1, 1, .4]), 12, 6)) * .5); ragged = e[2] + .006 + .012 * np.sin(np.arctan2(p[..., 1] - e[1], p[..., 0] - e[0]) * 7)
        c = mix(c, white * (.86 + .14 * np.abs(np.sin(np.arctan2(p[..., 1] - e[1], p[..., 0] - e[0]) * 16)))[..., None], sstep(-.004, .004, z - ragged)); R = np.hypot(p[..., 0] - e[0], p[..., 1] - e[1]); return mix(c, hexc('#c9a27e'), (1 - sstep(.012, .03, R)) * (z > e[2] + .04) * .8) * (.88 + .24 * fbm(p, 50, 3))[..., None]
    arm = lambda p, v, u: mix(np.broadcast_to(hexc('#dfe0e2'), p.shape), hexc('#fbfaf6'), sstep(.3, 1, v)) * (.93 + .14 * fbm(p, 40, 3))[..., None]; top = e + [0, 0, .05]; r = np.random.default_rng(6)
    for ring, (many, R, l, rise, w) in enumerate(((12, .036, .15, 1.3, .0125), (16, .054, .2, .85, .0125), (22, .07, .21, .4, .0115))):
        for i in range(many):
            a = i * 2 * PI / many + ring * .2 + r.uniform(-.06, .06); d = np.array([math.cos(a), math.sin(a), 0]); L = l * r.uniform(.82, 1.12); s = np.array([-d[1], d[0], 0]) * r.uniform(-.06, .06); u = np.array([0, 0, 1.])
            b.hard.tube([top + d * R - u * .012, top + d * (R + L * .3) + u * L * .36 * rise, top + d * (R + L * .72) + u * L * (.42 * rise) + s * .6, top + d * (R + L) + u * L * (.3 * rise - .22 - r.uniform(0, .14)) + s], [(0, w), (.5, w * .7), (1, w * .22)], arm, nu=7, nv=15, share=.01)
    return b.build('hadal-anemone', paint, voxel=.0046, soft=2, relief=lambda p, n: wrinkle(p) * .7 * (p[..., 2] < e[2]) + fbm(p, 40, 3) * .5, bump=1.5, rough=.6, faces=(14000, 3600, 760), sizes=SMALL['sizes'])


@life('xenophyophore', 'x')
def _():
    # One giant cell, not an animal: it glues mud into a ball of thin folded walls, with deep holes between them, and sits on the seabed.
    b = Body(); n = 150; k = np.arange(n) + .5; z = 1 - k / n * 1.18; a = k * PI * (3 - math.sqrt(5)); r = np.random.default_rng(5); R = np.sqrt(np.clip(1 - z * z, 0, 1)); Q = np.stack([np.cos(a) * R, np.sin(a) * R, z], -1) + r.normal(0, .045, (n, 3)); Q /= np.linalg.norm(Q, axis=1, keepdims=True); bump = 1 + .07 * np.sin(Q[:, 0] * 5 + 1) + .06 * np.sin(Q[:, 1] * 6 + 2) + r.uniform(-.04, .05, n); out = Q * np.array([.47, .43, .4]) * bump[:, None]
    done = set()
    for i in range(n):
        d = np.linalg.norm(Q - Q[i], axis=1); near = np.argsort(d)[1:5]
        for j in near[:3] if i % 3 else near:
            if (j, i) in done or (i, j) in done: continue
            done.add((i, j)); m = (out[i] + out[j]) / 2 * r.uniform(.93, 1.04)
            for f, w in ((1, .019), (.88, .021), (.76, .022)): b.loft([out[i] * f, m * f, out[j] * f], w, nu=8, nv=6)
        b.loft([out[i] * .5, out[i] * .8, out[i] * r.uniform(1., 1.06)], [(0, .026), (1, .017)], nu=8, nv=6)
    b.ball((0, 0, .12), (.388, .355, .215))  # the walls join it, so that there are few loops left for the version far away
    mud, pale, deep = hexc('#a58a66'), hexc('#cdb590'), hexc('#3b2c1f')
    def paint(p, nrm): d = np.linalg.norm(p / np.array([.47, .43, .4]), axis=-1); c = mix(np.broadcast_to(mud, p.shape), pale, sstep(.4, .7, fbm(p, 9, 3)) * .6); c = mix(c, deep, (1 - sstep(.79, .98, d)) * .9); return c * (.72 + .56 * fbm(p, 95, 4, 3))[..., None]
    return b.build('xenophyophore', paint, voxel=.006, soft=2, relief=lambda p, n: fbm(p, 110, 2, 3) * 1.1 + (1 - np.minimum(cells(p, 70, 3), .7)) * .6, bump=1.6, rough=.95, faces=(26000, 6500, 900), layer=lambda p: np.digitize(np.linalg.norm(p / np.array([.47, .43, .4]), axis=-1), (.84, .93)))


@life('venus-flower-basket', 'z')
def _():
    # Euplectella: a slightly curved white tube of glass threads, with rows of small holes between low ridges, a net across its open top, and a tuft of fine glass threads that roots it.
    b = Body(); nu, nv = 97, 120; rows, cols = 26, 16; k = np.linspace(0, 1, nv); a = np.linspace(0, 2 * PI, nu); K = np.broadcast_to(k, (nu, nv)); A = np.broadcast_to(a[:, None], (nu, nv)); H0, H1 = -.4, .47; cx = lambda k: .07 * np.sin(k * 2.2) - .02; rad = lambda k: curve([(0, .04), (.08, .058), (.3, .094), (.6, .125), (.85, .138), (.96, .132), (1, .136)], k)
    def pores(A, K):  # holes in rows that are set off from each other
        v = K * rows; w = A / (2 * PI) * cols + .5 * (np.floor(v) % 2); return np.exp(-(((v % 1 - .5) / .27)**2 + ((w % 1 - .5) / .25)**2)**1.6)
    def wall(o): hole = pores(A, K); R = rad(k)[None] * (1 + .035 * np.cos(A * cols / 2 + K * 15)) + o * (.0075 * (1 - 1.8 * hole)) - (0 if o > 0 else .011); return np.stack([cx(K) + np.cos(A) * R, np.sin(A) * R, H0 + (H1 - H0) * K], -1)
    white, shade, inside = hexc('#eef0ee'), hexc('#bfc6c8'), hexc('#566066'); thread = lambda A, K: np.maximum(np.abs(np.sin(A * cols * 2.5))**6, np.abs(np.sin(K * rows * 2.5 * PI))**6)
    def skin(p, u, v): A = u * 2 * PI; c = mix(np.broadcast_to(white, p.shape), shade, .4 * (1 - thread(A, v)) + .3 * sstep(.45, .7, fbm(p, 8, 2))); c = mix(c, inside, sstep(.25, .6, pores(A, v)) * .9); return mix(c, hexc('#a99c84'), (1 - sstep(.0, .14, v)) * .5)
    P = wall(1)[::-1]; b.hard.add(P, lambda p, u, v: skin(p, 1 - u, v), 1., lambda p, u, v: thread((1 - u) * 2 * PI, v) * .45 - sstep(.2, .6, pores((1 - u) * 2 * PI, v)) * 1.1 + fbm(p, 90, 2) * .15, True)
    b.hard.add(wall(-1), lambda p, u, v: skin(p, u, v) * (.35 + .5 * v)[..., None], .4, None, True); glass = plain('#f4f5f2', '#cfd5d4', 40); top = np.array([float(cx(1.)), 0, H1]); r = np.random.default_rng(9)
    b.hard.tube([top + [math.cos(t) * .134, math.sin(t) * .134, .004] for t in np.linspace(0, 2 * PI, 25)], [(0, .0085), (1, .0085)], glass, nu=8, nv=60, share=.03)  # the stiff collar
    spots = [np.array([math.cos(t) * R, math.sin(t) * R, .02 * (1 - (R / .134)**2)]) for i in range(34) for R, t in [(.125 * math.sqrt((i + .5) / 34), i * 2.4)]] + [np.array([math.cos(t) * .134, math.sin(t) * .134, 0]) for t in np.linspace(0, 2 * PI, 17)[:-1]]; S_ = np.array(spots)
    for i in range(34):  # the net across the opening
        for j in np.argsort(np.linalg.norm(S_ - S_[i], axis=1))[1:5]:
            if j > i or j >= 34: b.hard.tube([top + S_[i], top + (S_[i] + S_[j]) / 2 + [0, 0, .001], top + S_[j]], [(0, .0038), (1, .0034)], glass, nu=5, nv=3, share=.002)
    for i in range(120):  # threads that stand out from the ridges
        t = r.uniform(0, 2 * PI); s = r.uniform(.12, .97); R = float(rad(np.array([s]))[0]); q = np.array([float(cx(s)) + math.cos(t) * R, math.sin(t) * R, H0 + (H1 - H0) * s]); d = np.array([math.cos(t), math.sin(t), .35]); l = r.uniform(.012, .026); b.hard.tube([q, q + d * l * .6, q + d * l + [0, 0, .004]], [(0, .0016), (1, .0004)], glass, nu=4, nv=3, share=.001)
    for i in range(60):  # the root tuft
        t = i * 2.4; R = .036 * math.sqrt((i + .5) / 60); d = np.array([math.cos(t), math.sin(t), 0]); q = np.array([float(cx(0.)), 0, H0 + .03]) + d * R; b.hard.tube([q, q + d * (.012 + R * .4) - [0, 0, .06], q + d * (.02 + R * r.uniform(.6, 1.8)) - [0, 0, .13]], [(0, .0036), (1, .0009)], plain('#e2e0d6', '#a89c84', 20), nu=5, nv=6, share=.002)
    return b.build('venus-flower-basket', lambda p, n: np.full(p.shape, .75), bump=1.5, rough=.4, faces=(21000, 4600, 900), sizes=SMALL['sizes'])

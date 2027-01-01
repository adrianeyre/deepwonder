"""Models of issue #377, the kelp forest, the sardine run and the cenote. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, eye, moves
from species import crack
from life.bodies import Shape, band, bird
from life.kelp import Fish, sheet, web
from life.sardinerun import preen, wide_bird

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


flat = lambda c, p: np.broadcast_to(hexc(c), p.shape)


# --- the kelp forest --------------------------------------------------------------------------------------
@life('pacific-electric-ray')
def _():
    # Tetronarce californica: a thick, soft, round disc a little wider than long, with a nearly straight front edge, tiny eyes, two unequal
    # fins on a short tail and a large tail fin. Blue-grey with black spots of every size above, and plain white below.
    b = Body(); m = b.hard; up = (0, 0, 1)
    # The disc: thick in the middle, and thin at its edge.
    y = lambda k: .5 - .6 * k; w = [(0, .15), (.015, .215), (.05, .262), (.13, .308), (.28, .346), (.45, .358), (.62, .345), (.78, .302), (.9, .23), (.97, .15), (1, .09)]
    h = [(0, .012), (.03, .025), (.12, .045), (.3, .058), (.5, .056), (.75, .042), (1, .022)]; t = np.linspace(0, 1, 30); b.loft([(0, y(k), 0) for k in t], w, h, tag='disc', nv=120, nu=90, power=1.62)
    b.loft([(0, .4, .004), (0, .28, .008), (0, .14, .01), (0, .0, .01), (0, -.14, .01), (0, -.28, .009), (0, -.43, .008)], [(0, .04), (.2, .085), (.42, .112), (.6, .09), (.75, .05), (.88, .027), (1, .016)], [(0, .012), (.2, .036), (.42, .038), (.6, .037), (.75, .034), (.88, .025), (1, .018)], tag='trunk', nv=90, nu=40)
    for sg in (1, -1):
        # The big organ that makes its electricity shows as a low, kidney-shaped rise on each side of its head.
        b.loft([(sg * .13, .37, .018), (sg * .2, .28, .02), (sg * .2, .17, .018), (sg * .15, .09, .016)], [(0, .04), (.4, .08), (.7, .072), (1, .035)], [(0, .01), (.5, .0285), (1, .01)], tag='disc', nv=30, nu=24, up=up)
        sheet(b, (.012, .17), [(0, -.055), (.06, -.05), (.11, -.065), (.15, -.1), (.17, -.14)], [(0, -.235), (.03, -.235), (.07, -.228), (.12, -.212), (.155, -.178), (.17, -.15)], [(0, .012), (.1, .0075), (.17, .0045)], tag='pelvic', side=sg, nv=40, nu=22)
        # Eyes on low bumps, and a breathing hole behind each.
        b.ball((sg * .062, .405, .034), (.0135, .0165, .017), tag='lid'); eye(m, (sg * .0655, .409, .0465), .0078, (sg * .75, .35, .6), '#4d5258', pupil=.5, white='#2a2d33', share=.015)
    for at, tall, long, s in ((-.165, .088, .07, .03), (-.262, .058, .052, .024)):  # the two fins on its back, rounded and leaning back
        P = [(0, at, .03), (0, at - tall * .25, .03 + tall * .45), (0, at - tall * .6, .03 + tall * .85), (0, at - tall * .8, .03 + tall)]; b.loft(P, [(0, s), (.3, long * .46), (.65, long * .44), (.9, long * .25), (1, long * .08)], [(0, .0095), (.5, .0058), (1, .0035)], up=(1, 0, 0), tag='fin', nv=34, nu=22)
    # The tail fin: tall, with straight back edge and rounded corners.
    z = np.linspace(-1, 1, 41); lead = np.interp(np.abs(z), [0, .15, .45, .8, 1], [-.395, -.402, -.43, -.458, -.48]); trail = np.interp(np.abs(z), [0, .5, .85, 1], [-.492, -.498, -.503, -.492])
    b.loft([(0, (l + r) / 2, .006 + k * (.118 if k > 0 else .1)) for k, l, r in zip(z, lead, trail)], [(i / 40, max((l - r) / 2, .004)) for i, (l, r) in enumerate(zip(lead, trail))], [(0, .0035), (.3, .006), (.5, .01), (.7, .006), (1, .0035)], up=(1, 0, 0), tag='fin', nv=70, nu=22)
    g = np.random.default_rng(11); n = 210; r = .33 * np.sqrt(g.random(n)); a = g.random(n) * 2 * PI; spots = np.stack([r * np.cos(a) * 1.04, .2 + r * np.sin(a) * .86], -1); size = .0035 + .0085 * g.random(n)**2.6
    tails = np.stack([g.uniform(-.15, .15, 46), g.uniform(-.5, -.06, 46)], -1); spots = np.concatenate([spots, tails]); size = np.concatenate([size, .003 + .004 * g.random(46)])
    def paint(p, nr):
        v = fbm(p, 6, 2) - .5; top = np.maximum(sstep(-.35, .1, nr[..., 2] + v * .2 + (p[..., 2] - .002) * 9), (p[..., 1] < -.385) * (np.abs(nr[..., 0]) > .5)); c = mix(flat('#6f7785', p), hexc('#565c6a'), sstep(-.16, .2, v)); c = mix(c, hexc('#8891a0'), sstep(.5, .72, fbm(p, 13, 7)) * .45)
        edge = sstep(.27, .36, np.hypot(p[..., 0], (p[..., 1] - .2) * 1.15)) * (p[..., 1] > -.14); c = mix(c, hexc('#9aa2ad'), edge * .35)
        q = p[..., :2] + .004 * np.stack([noise(p, 70, 3) - .5, noise(p, 70, 5) - .5], -1) * 2; d = np.full(p.shape[:-1], 9.)
        for s, k in zip(spots, size): d = np.minimum(d, np.hypot(q[..., 0] - s[0], q[..., 1] - s[1]) / k)
        side_ = np.abs(nr[..., 2]) < .45; d = np.where(side_ & (p[..., 1] < -.12), cells(p + .01 * (noise(p, 40, 2) - .5)[..., None], 40, 8) * 2.9 + (fbm(p, 20, 6) - .42) * 2.2, d)  # the upright fins have spots on both faces
        c = mix(c, hexc('#15161b'), (1 - sstep(.82, 1.12, d)) * .93); hole = np.hypot((np.abs(p[..., 0]) - .071) / .0115, (p[..., 1] - .368) / .0068); c = mix(c, hexc('#0c0c0f'), (1 - sstep(.75, 1.05, hole)) * .95)
        under = flat('#e9e7e2', p) * (.94 + .1 * fbm(p, 8, 4))[..., None]; x = np.abs(p[..., 0]); y_ = p[..., 1]; dark = np.exp(-((y_ - .345 + 6 * x**2) / .0035)**2) * (1 - sstep(.045, .055, x)); dark = np.maximum(dark, .7 * np.exp(-(((y_ - .385) / .005)**2 + ((x - .018) / .007)**2)))
        for i in range(5): dark = np.maximum(dark, .75 * np.exp(-((y_ - .265 + .032 * i) / .003)**2) * sstep(.072, .08, x - .004 * (2 - i)) * (1 - sstep(.1, .108, x - .004 * (2 - i))))
        rim = sstep(.3, .355, np.hypot(x, (y_ - .2) * 1.15)) * (y_ > -.1); under = mix(mix(under, hexc('#5d5652'), dark), hexc('#8b8e97'), rim * .5); return mix(under, c, top)
    return b.build('pacific-electric-ray', paint, voxel=.0034, soft=3, relief=lambda p, nr: fbm(p, 60, 3) * .35 + fbm(p, 15, 5, 2) * .4, bump=.45, rough=.38)


# The mouth of the fringehead: where its jaws meet, and the corner that they open from. `pose` in content/life/more-warm.json turns the jaws round the same point.
def _gape():
    # Neoclinus blanchardi: a long fish with a huge, blunt head. Its jaws run back far past its eyes. Brown with pale blotches, yellow edges
    # on the jaws, branched fringes over big eyes, and a shining blue eye-spot at the front of the fin on its back.
    top = [(0, -.014), (.012, .018), (.035, .045), (.07, .066), (.11, .076), (.17, .078), (.26, .074), (.4, .066), (.6, .052), (.8, .036), (.93, .026), (1, .025)]
    bottom = [(0, -.03), (.02, -.052), (.06, -.068), (.12, -.078), (.2, -.082), (.28, -.078), (.42, -.064), (.6, -.05), (.8, -.034), (.93, -.025), (1, -.024)]
    wide = [(0, .024), (.015, .042), (.05, .06), (.1, .07), (.17, .074), (.24, .066), (.36, .05), (.55, .036), (.75, .022), (.92, .012), (1, .006)]
    return top, bottom, wide


@life('sarcastic-fringehead')
def _():
    top, bottom, wide = _gape(); f = Fish('sarcastic-fringehead', top, bottom, wide, power=2.2); b, m = f.b, f.m; line = [(-.02, -.02), (0, -.0215), (.05, -.027), (.1, -.036), (.15, -.049), (.19, -.061), (.21, -.066)]; gap = .0052
    # The head is two pieces with a slot between them, so that the jaws can part and show the inside of the mouth.
    L = lambda s: float(curve(line, np.array([s]))[0]); T = lambda s: float(curve(top, np.array([s]))[0]); B = lambda s: float(curve(bottom, np.array([s]))[0]); W = lambda s: float(curve(wide, np.array([s]))[0]); b.pieces.clear()
    s = np.linspace(.205, 1, 50); b.loft([(0, .5 - k, (T(k) + B(k)) / 2) for k in s], [((k - .205) / .795, W(k)) for k in s], [((k - .205) / .795, (T(k) - B(k)) / 2) for k in s], power=2.2, tag='body', nv=130, nu=60)
    s = np.linspace(.002, .25, 26); u = (s - .002) / .248; lo = np.array([L(k) + gap for k in s]); hi = np.array([T(k) for k in s]); b.loft([(0, .5 - k, (a + e) / 2) for k, a, e in zip(s, lo, hi)], [(q, W(k) * .99) for q, k in zip(u, s)], [(q, (e - a) / 2) for q, a, e in zip(u, lo, hi)], power=2.5, tag='body', nv=70, nu=60)
    s = np.linspace(-.008, .25, 26); u = (s + .008) / .258; hi = np.array([L(k) - gap for k in s]); lo = np.array([min(B(max(k, 0)), L(k) - gap - .016) for k in s]); b.loft([(0, .5 - k, (a + e) / 2) for k, a, e in zip(s, lo, hi)], [(q, W(max(k, .003)) * .97) for q, k in zip(u, s)], [(q, (e - a) / 2) for q, a, e in zip(u, lo, hi)], power=2.5, tag='jaw', nv=70, nu=60)
    # Thick lips. The upper one is a long blade that ends behind the eye.
    for sg, r, tag in ((1, .0078, 'lip'), (-1, .0088, 'lip')):
        k = np.linspace(.198 if sg > 0 else .19, .004, 10); z = lambda q: L(q) + sg * (gap + r * .55); side = [np.array([W(q) * .965 + .0015, .5 - q, z(q)]) for q in k]; P = side + [np.array([0, .5 + (.008 if sg > 0 else .016), L(0) + sg * (gap + r * .6)])] + [q * [-1, 1, 1] for q in side[::-1]]
        b.loft(P, [(0, r * .55), (.08, r), (.5, r * 1.1), (.92, r), (1, r * .55)], [(0, r * 1.2), (.06, r * 1.6), (.3, r), (.5, r), (.7, r), (.94, r * 1.6), (1, r * 1.2)] if sg > 0 else None, tag=tag, nv=90, nu=16)
    f.lines = None; f.cover(.265, -.018, .07, .055, lift=.005); f.eye(.085, .052, .0245, '#c8b44a', sink=.3, pupil=.46, white='#8a7a3a', brow=.24)
    # The thin skin between the jaws, folded away in the slot. It is pulled out flat when they open.
    k = np.linspace(.03, .2, 22); folds = np.linspace(0, 1, 5); rows = np.stack([np.stack([[W(q) * (.84 - .1 * math.sin(PI * e)), .5 - q, L(q) + (gap + .002) * (1 - 2 * e)] for q in k]) for e in folds])
    def skin_(p, u_, v_): c = mix(flat('#8f6c60', p), hexc('#dfc23e'), sstep(.35, .8, v_)); return mix(c, hexc('#f0eddc'), sstep(.3, .1, v_) * .6) * (.86 + .28 * fbm(p, 50))[..., None]
    for sg in (1, -1): m.add((rows if sg > 0 else rows[::-1]) * [sg, 1, 1], skin_, .05)
    for i in range(30):  # small, sharp teeth in both jaws
        q = .004 + .0052 * (i // 2); sg = 1 if i % 2 else -1; x = W(max(q, .002)) * .8 * sg
        m.tube([(x, .5 - q, L(q) + gap + .002), (x, .499 - q, L(q) - .003)], [(0, .0019), (1, .0003)], plain('#efe9d8'), nu=5, nv=3, share=.002); m.tube([(x * .96, .504 - q, L(q) - gap - .002), (x * .96, .503 - q, L(q) + .003)], [(0, .0019), (1, .0003)], plain('#efe9d8'), nu=5, nv=3, share=.002)
    hair = plain('#b9a640', '#6b4a22', 60)
    for sg in (1, -1):  # the fringes over its eyes
        for dy, dx, z, l in ((.012, 0, 0, .05), (0, .006, .002, .058), (-.012, .002, 0, .042)):
            q = np.array([sg * (.046 + dx), .415 + dy, .079 + z]); tip = q + [sg * .012, dy * .8 - .006, l]; m.tube([q, (q + tip) / 2 + [sg * .004, .003, 0], tip], [(0, .0032), (.6, .0018), (1, .0005)], hair, nu=6, nv=10, share=.006)
            for e in (-1, 1): h = q * .5 + tip * .5; m.tube([h, h + [sg * .004 + e * .008, e * .005, l * .34]], [(0, .0016), (1, .0004)], hair, nu=5, nv=4, share=.002)
    def spot(p, a, b_, c):
        c = mix(c, hexc('#4a2f1c'), sstep(.5, .6, fbm(p * np.array([1, 1, .5]), 15, 6)) * .7); d = np.hypot((p[..., 1] - .268) / .019, (p[..., 2] - .112) / .016); c = mix(c, hexc('#d8a83a'), 1 - sstep(1.18, 1.3, d)); c = mix(c, hexc('#0e1420'), 1 - sstep(.95, 1.03, d)); return mix(c, hexc('#3fa6e6'), (1 - sstep(.5, .7, d)))
    def bars(p, a, b_, c): return mix(c, hexc('#4a2f1c'), sstep(.5, .6, fbm(p * np.array([1, 1, .5]), 15, 6)) * .7)
    f.fin(.2, .53, 0, [(0, .055), (.1, .082), (.25, .088), (.6, .066), (1, .04)], [(0, .012), (1, .03)], web('#7a5c38', '#a68a58', 24, '#c9b070', marks=spot), spikes=24, cut=.14, nb=12, share=.14); f.fin(.53, .9, 0, [(0, .04), (.3, .062), (.8, .056), (1, .03)], [(0, .03), (1, .05)], web('#7a5c38', '#a68a58', 17, '#c9b070', marks=bars), spikes=17, cut=.1)
    f.fin(.44, .9, PI, [(0, .025), (.2, .042), (.8, .042), (1, .022)], [(0, .03), (1, .045)], web('#5b4026', '#8b6b42', 26, marks=bars), spikes=26, cut=.28); dark = web('#3b2b1a', '#6b5330', 14, '#b59a4a', dark=.5)
    f.fan(.285, -.03, .075, .125, dark, spread=(-.75, 1.05), out=.72, rays=14, cut=.16); f.tail(.075, [(0, .06), (.2, .088), (.5, .098), (.8, .088), (1, .06)], web('#7a5c38', '#a68a58', 13, '#c9b070', marks=bars))
    for sg in (1, -1):  # the front pair of fins under its throat is three stout rays
        for i in range(3): q = np.array([sg * (.02 + .006 * i), .25, -.074]); m.tube([q, q + [sg * (.008 + .006 * i), -.02 - .008 * i, -.04], q + [sg * (.01 + .012 * i), -.05 - .014 * i, -.056]], [(0, .0062), (.6, .0044), (1, .001)], plain('#4b3522', '#8b6b4a', 50), nu=8, nv=12, share=.01)
    def coat(p, s, a, k, n):
        w = fbm(p, 8, 2) - .5; c = mix(flat('#7b5a38', p), hexc('#4e3422'), sstep(-.3, .7, k + w * .8)); c = mix(c, hexc('#3a2617'), sstep(.5, .6, fbm(p * np.array([1, .8, .7]), 12, 8)) * .7)
        bar = np.abs(((s - .3 + w * .05) * 11) % 1 - .5) * 2; c = mix(c, hexc('#c0a877'), (1 - sstep(.1, .5, bar + (fbm(p, 30, 21) - .5) * .7)) * sstep(.26, .32, s) * np.exp(-((k + .05) / .5)**2) * .85)
        head = 1 - sstep(.24, .3, s); c = mix(c, hexc('#8b5f3c'), head * .5); c = mix(c, hexc('#b99a4a'), head * np.exp(-(((s - .17) / .05)**2 + ((p[..., 2] - .018) / .026)**2)) * sstep(.4, .6, fbm(p, 14, 31)) * .9); c = mix(c, hexc('#6b352c'), head * sstep(.48, .62, fbm(p, 19, 17)) * .45); c = mix(c, hexc('#d9c48f'), (1 - sstep(.1, .2, cells(p, 42, 5))) * .5 * head)
        z = np.abs(p[..., 2] - curve(line, np.clip(s, 0, .21))); near = (p[..., 1] > .288); lip = (1 - sstep(.014, .02, z)) * near; c = mix(c, hexc('#a5705c'), lip * .6); c = mix(c, hexc('#e0c640'), (1 - sstep(.009, .013, z)) * near * sstep(.1, .15, s) * .9)
        inside = near & (((n[..., 2] < -.55) & (p[..., 2] > curve(line, np.clip(s, 0, .21))) & (p[..., 2] < curve(line, np.clip(s, 0, .21)) + .012)) | ((n[..., 2] > .55) & (p[..., 2] < curve(line, np.clip(s, 0, .21))) & (p[..., 2] > curve(line, np.clip(s, 0, .21)) - .012)))
        pale = mix(flat('#d9cfc2', p), hexc('#dfc23e'), sstep(.1, .17, s)); pale = mix(pale, hexc('#8d6d68'), sstep(.5, .65, fbm(p, 22, 44)) * .4); return mix(c * (.84 + .32 * fbm(p, 60, 6))[..., None], pale, inside * 1.)
    return f.build(coat, scales=None, rough=.36, voxel=.0031, grain=.35)


@life('ochre-star', 'x')
def _():
    # Pisaster ochraceus: five stout arms, thickest where they begin, and short white spines set in a net that makes a star in the middle.
    b = Body(); m = b.hard; g = np.random.default_rng(3); N = 5; b.loft([(0, 0, .016), (0, 0, .03), (0, 0, .075), (0, 0, .1)], [(0, .008), (.06, .13), (.2, .15), (.7, .11), (1, .02)], up=(0, 1, 0), tag='disc', nv=30, nu=70); arms = []
    for i in range(N):
        a = 2 * PI * i / N + g.uniform(-.07, .07); d = np.array([math.sin(a), math.cos(a), 0]); side = np.array([d[1], -d[0], 0]); long = .52 + g.uniform(-.03, .01); bend = (.05, -.06, .03, .07, -.045)[i]
        P = [d * .02 + [0, 0, .046], d * .16 + [0, 0, .044], d * .32 + side * bend * .35 + [0, 0, .036], d * long * .86 + side * bend + [0, 0, .026], d * long + side * bend * 1.45 + [0, 0, .03]]
        j = b.joint(f'arm{i}', d * .2 + [0, 0, .02], -side, amp=.05, phase=2 * PI * 2 * i / N, bias=.02, rest=0.); k = b.joint(f'tip{i}', d * .36 + side * bend * .5 + [0, 0, .02], -side, j, amp=.08, phase=2 * PI * 2 * i / N - .9, bias=.05, rest=.02)
        b.loft(P, [(0, .1), (.3, .092), (.62, .064), (.88, .036), (1, .013)], [(0, .052), (.3, .054), (.62, .042), (.88, .026), (1, .01)], move=[(.25, .5, j), (.6, .8, k)], tag='arm', nv=70, nu=30); q = b.pieces[-1]; arms.append((a, d, side, q))
        n0 = len(m.parts)
        for t in range(11):  # tube feet along both edges
            e = .3 + .066 * t; n = int(e * 69); c, w, h = q['C'][n], q['w'][n], q['h'][n]
            for sg in (1, -1): o = c + side * sg * w * .72 - [0, 0, h * .6]; f = np.array([*(o + side * sg * (.014 + .006 * (t % 2)) + d * g.uniform(-.006, .006))[:2], .0015]); m.tube([o, (o + f) / 2 + [0, 0, .002], f], [(0, .0036), (.7, .0027), (1, .0048)], plain('#e3c79a', '#c79a62'), nu=5, nv=4, share=.001)
        moves(m, len(m.parts) - n0, b.joints, [(.22, .33, j)], d, d * 0)
    def net(p):
        """How close each point is to the white net: a ring of spines round the middle, lines along each arm, and links between them."""
        q = p * np.array([1, 1, .55]) + .012 * np.stack([noise(p, 26, 3) - .5, noise(p, 26, 5) - .5, p[..., 2] * 0], -1); return crack(q.reshape(-1, 3), 25, 12).reshape(p.shape[:-1])
    def beads(p): return cells(p, 105, 9)
    def paint(p, n):
        v = fbm(p, 7, 2) - .5; up = sstep(-.5, -.05, n[..., 2] + (p[..., 2] - .01) * 4); c = mix(flat('#5a2450', p), hexc('#7a3a63'), sstep(-.16, .2, v)); c = mix(c, hexc('#43183f'), sstep(.52, .66, fbm(p, 12, 9)) * .55); tip = sstep(.34, .5, np.hypot(p[..., 0], p[..., 1])); c = mix(c, hexc('#8a4a5c'), tip * .35)
        e = net(p); ridge = 1 - sstep(.045, .15, e + (fbm(p, 50, 7) - .5) * .09); dot = 1 - sstep(.3, .5, beads(p)); gone = sstep(.34, .5, fbm(p, 15, 33)); ridge = ridge * (.25 + .75 * gone); c = mix(c, hexc('#a87896'), ridge * .35); c = mix(c, hexc('#f1e6e4'), ridge * (.12 + .88 * dot) * .95); c = mix(c, hexc('#e6d5d8'), (1 - ridge) * (1 - sstep(.1, .19, cells(p, 48, 21))) * .75)
        under = flat('#d8b98a', p); groove = np.full(p.shape[:-1], 9.); 
        for a, d, side, q in arms: groove = np.minimum(groove, np.where(p @ d > .02, np.abs(p @ side), 9.))
        under = mix(under, hexc('#8d6a45'), 1 - sstep(.004, .014, groove)); under = mix(under, hexc('#f0dcb4'), np.exp(-((groove - .022) / .008)**2) * .6); return mix(under * (.85 + .3 * fbm(p, 60, 3))[..., None], c * (.86 + .28 * fbm(p, 40, 4))[..., None], up)
    def relief(p, n): e = net(p); ridge = 1 - sstep(.04, .17, e); up = sstep(-.3, .1, n[..., 2]); return (ridge * .6 + ridge * (1 - sstep(.2, .5, beads(p))) * 1.3) * up + fbm(p, 70, 3) * .25
    return b.build('ochre-star', paint, voxel=.0036, soft=3, relief=relief, bump=1., rough=.55)


# --- the sardine run --------------------------------------------------------------------------------------
@life('chokka-squid')
def _():
    # Loligo reynaudii: a long body, diamond-shaped fins that run along more than half of it, a large silver-ringed eye, and arms held in a long cone.
    # Clear and pearly below, with red-brown spots that gather into dark patches across its back.
    b = Body(); m = b.hard
    b.loft([(0, .5, 0), (0, .36, .002), (0, .12, .002), (0, -.095, 0)], [(0, .003), (.06, .011), (.22, .032), (.5, .053), (.78, .057), (.95, .052), (1, .047)], tag='mantle', nv=120, nu=46)
    b.loft([(0, -.08, 0), (0, -.125, .002), (0, -.18, 0), (0, -.215, -.003)], [(0, .036), (.4, .043), (.75, .035), (1, .024)], [(0, .034), (.4, .038), (.75, .031), (1, .022)], tag='head', nv=40, nu=32)
    b.loft([(0, -.06, -.04), (0, -.105, -.046), (0, -.14, -.044)], [(0, .021), (1, .012)], tag='head', nv=20, nu=18);
    for sg in (1, -1):
        sheet(b, (0, .155), [(0, .49), (.02, .475), (.06, .42), (.1, .355), (.135, .29), (.15, .25), (.155, .22)], [(0, .03), (.03, .045), (.06, .075), (.1, .125), (.135, .175), (.15, .2), (.155, .215)], [(0, .009), (.06, .0062), (.155, .0042)], tag='fin', side=sg, nv=54, nu=22, z=((0, .012), (.08, .018), (.155, .008)))
        b.ball((sg * .03, -.137, .004), (.02, .027, .025), tag='lid'); eye(m, (sg * .0335, -.138, .005), .0218, (sg, -.02, .05), '#dfe6e4', pupil=.42, white='#9fb9bd', share=.05)
    for i in range(8):
        a = 2 * PI * (i + .5) / 8; d = np.array([math.sin(a), 0, math.cos(a)]); long = (.2, .235, .255, .225)[min(i, 7 - i)]
        b.loft([d * .018 + [0, -.19, 0], d * .024 + [0, -.235, -.002], d * .019 + [0, -.21 - long * .5, -.008], d * (.01 + .004 * (i % 3)) + [0, -.21 - long, -.022 - .006 * (i % 2)]], [(0, .0125), (.4, .0098), (.8, .0056), (1, .002)], tag='arm', nv=50, nu=14)
    for sg in (1, -1): b.loft([(sg * .008, -.2, -.012), (sg * .007, -.32, -.02), (sg * .006, -.42, -.03), (sg * .01, -.5, -.046)], [(0, .006), (.65, .0042), (.8, .0078), (.92, .0068), (1, .0018)], tag='arm', nv=70, nu=14)
    def paint(p, n):
        y = p[..., 1]; w = fbm(p, 7, 2) - .5; up = sstep(-.7, .55, n[..., 2] + w * .5); c = mix(flat('#bdb9bd', p), hexc('#a5745a'), up * .85); c = mix(c, hexc('#8fb3ac'), sstep(.52, .66, fbm(p * np.array([1, .5, 1]), 11, 8)) * .4); c = mix(c, hexc('#a98bb0'), sstep(.54, .68, fbm(p * np.array([1, .5, 1]), 11, 28)) * .4)
        # The spots lie close together in three patches across the back and along the middle line, and are few on the sides.
        patch = np.maximum.reduce([np.exp(-((y - at + w * .06) / .035)**2) for at in (-.03, .1, .24)]); mid = np.exp(-(p[..., 0] / .016)**2); thick = np.clip(.3 + .8 * patch + .55 * mid, 0, 1) * (.12 + .88 * up); d1, d2 = cells(p, 58, 6), cells(p, 112, 9)
        c = mix(c, hexc('#7f3320'), patch * up * .6); c = mix(c, hexc('#7a2416'), (1 - sstep(.2, .34, d1)) * thick); c = mix(c, hexc('#8d3a20'), (1 - sstep(.24, .42, d2)) * thick * .8)
        f, _ = b.near(p, 'fin'); wing_ = (1 - sstep(1., 1.5, f)) * (np.abs(p[..., 0]) > .05); c = mix(c, hexc('#c9a894'), wing_ * .5); c = mix(c, hexc('#9a4b34'), sstep(-.16, -.22, y) * .35 * up); q = np.hypot(y + .138, p[..., 2] - .005); c = mix(c, hexc('#7fd0c4'), np.exp(-((q - .0265) / .004)**2) * .65 * (np.abs(p[..., 0]) > .025)); return mix(c, hexc('#7a3a28'), np.exp(-((y + .09) / .005)**2) * .5 * up)
    return b.build('chokka-squid', paint, voxel=.0027, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .25, bump=.4, rough=.22)


@life('indian-yellow-nosed-albatross', 'x')
def _():
    # Thalassarche carteri: the smallest of its group. A slender white bird with dark back, wings and tail, a small dark triangle before the
    # eye, and a long black bill with a yellow line along the top that ends in pink. White under the wing, with a thin black front edge.
    white = hexc('#dededb'); slate = hexc('#3b3633')
    def plumage(c, p, s, aa, n):
        c = c * 0 + white; c = mix(c, hexc('#b9bcc0'), band(s, .1, .05, .05) * band(aa, 1.5, .5, .4) * .35); c = mix(c, hexc('#171618'), np.exp(-(((s - .05) / .017)**2 + ((aa - 1.06) / .13)**2)) * .9)
        return mix(c, hexc('#45403d'), sstep(.3, .36, s) * (1 - sstep(.6, .7, s + (n - .5) * .08)) * (1 - sstep(.75, 1.05, aa)) * .94)
    above = lambda t, c, p: mix(mix(flat('#57504c', p), slate, sstep(.15, .5, t + (fbm(p, 9, 3) - .5) * .2)), hexc('#191718'), np.maximum(sstep(.6, .95, t), (1 - sstep(.0, .1, c)) * .5))
    def below(t, c, p):
        rough_ = (fbm(p, 30, 5) - .5) * .05; dark = np.maximum(np.maximum(1 - sstep(.1, .15, c + rough_ - .05 * sstep(.3, .6, t)), sstep(.9, .95, c)), sstep(.78, .9, t + .12 * (c > .5))); return mix(mix(white[None] * np.ones(p.shape), hexc('#b5b2ae'), sstep(.6, .8, c) * .35), hexc('#1d1b1c'), dark)
    grey = lambda k, x, p: mix(flat('#8a8785', p), hexc('#3a3634'), sstep(.1, .35, k))
    def beak(b, body):
        y, z, long, r = .476, .016, .168, .0165; B, Y, K = hexc('#1b1a1b'), hexc('#e8a91f'), hexc('#d9564a')
        def horn(p, a, u): top_ = sstep(.25, .6, (p[..., 2] - (z + r * .3 - r * .5 * a)) / (r * (1.02 - .5 * a))) * (np.abs(p[..., 0]) < r * .6); c = mix(flat('#1b1a1b', p), Y, top_ * sstep(.05, .1, a)); c = mix(c, K, sstep(.78, .9, a)); return c * (.9 + .2 * fbm(p, 60))[..., None]
        b.hard.tube([(0, y, z + r * .25), (0, y + long * .35, z + r * .02), (0, y + long * .66, z - r * .12), (0, y + long * .86, z - r * .2), (0, y + long * .96, z - r * .7), (0, y + long * 1., z - r * 1.35)], [(0, r), (.3, r * .74), (.6, r * .58), (.8, r * .5), (.92, r * .32), (1, r * .04)], horn, nu=22, nv=48, share=.07, flat=1.35)
        b.hard.tube([(0, y, z - r * .7), (0, y + long * .45, z - r * .82), (0, y + long * .78, z - r * .8), (0, y + long * .89, z - r * .84)], [(0, r * .7), (.5, r * .44), (.85, r * .36), (1, r * .1)], plain('#1b1a1b', '#2f2c2b', 60), nu=14, nv=26, share=.03)
    top = [(0, .034), (.03, .058), (.075, .072), (.125, .066), (.19, .052), (.31, .066), (.46, .076), (.62, .066), (.8, .041), (1, .012)]; bottom = [(0, -.002), (.04, -.026), (.09, -.037), (.15, -.034), (.22, -.046), (.35, -.084), (.48, -.092), (.63, -.075), (.8, -.042), (1, -.006)]
    return wide_bird('indian-yellow-nosed-albatross', plumage, above, below, beak, (.062, 1.13, .0082, '#1a120d'), (.032, .066, .15, [(0, 1), (.6, .93), (1, .74)], grey), ('#9ea3b5', .075), half=1.5, chord=.192,
                     W=[(0, .022), (.035, .046), (.08, .054), (.14, .045), (.22, .05), (.35, .082), (.48, .09), (.62, .081), (.78, .054), (.92, .028), (1, .012)], top=top, bottom=bottom)


# --- the cenote --------------------------------------------------------------------------------------------
@life('turquoise-browed-motmot')
def _():
    # Eumomota superciliosa: olive green and rust-coloured, with a broad turquoise brow over a black mask, a black bib edged with turquoise, a heavy black bill,
    # turquoise flight feathers with black tips, and two long bare tail feathers that end in blue and black rackets.
    W = [(0, .03), (.05, .085), (.12, .115), (.22, .122), (.32, .132), (.45, .16), (.6, .155), (.75, .115), (.9, .07), (1, .035)]; top = [(0, .05), (.05, .105), (.13, .142), (.22, .135), (.33, .118), (.48, .128), (.64, .115), (.8, .078), (1, .03)]; bottom = [(0, .015), (.05, -.03), (.12, -.062), (.22, -.078), (.33, -.108), (.48, -.145), (.64, -.135), (.8, -.085), (1, -.02)]
    olive, rust, sky, ink = hexc('#4a6130'), hexc('#98481f'), hexc('#2fb6c4'), hexc('#121516')
    def plumage(c, p, s, aa, n):
        v = (n - .5) * .25; c = c * 0 + hexc('#73703a'); c = mix(c, olive, 1 - sstep(.7, 1.3, aa + v)); c = mix(c, hexc('#a3612c'), sstep(.3, .46, s + v * .3) * sstep(1.5, 2., aa + v)); c = mix(c, rust, sstep(.5, .66, s + v * .3) * sstep(1.2, 1.9, aa + v)); c = mix(c, hexc('#9a5a30'), band(s, .42, .07, .07) * (1 - sstep(.45, .85, aa + v)) * .8)
        mask = np.exp(-(((aa - 1.2 - .25 * s) / .15)**2)) * (1 - sstep(.21, .25, s)); c = mix(c, ink, np.clip(mask * 1.35, 0, 1)); c = mix(c, rust, band(s, .235, .02, .02) * band(aa, 1.3, .14, .1) * .9)
        brow = band(aa, .78 - .2 * s, .13, .06) * sstep(.0, .03, s) * (1 - sstep(.19, .23, s)); c = mix(c, mix(np.broadcast_to(sky, p.shape), hexc('#c5f1f0'), (1 - sstep(.02, .12, s)) * .8), brow); c = mix(c, sky, band(aa, 1.52, .035, .035) * band(s, .1, .07, .03) * .85)
        bib = (1 - sstep(.055, .085, np.abs(p[..., 0]) + .36 * np.maximum(s - .17, 0) + (n - .5) * .03)) * sstep(.1, .13, s) * (1 - sstep(.3, .34, s)) * (aa > 1.9); edge = (1 - sstep(.072, .1, np.abs(p[..., 0]) + .33 * np.maximum(s - .17, 0) + (n - .5) * .05)) * sstep(.05, .08, s) * (1 - sstep(.33, .37, s)) * (aa > 1.8); return mix(mix(c, sky, edge * .9), ink, bib)
    def above(t, c, p):
        a = mix(flat('#415a28', p), hexc('#2f6a40'), sstep(.2, .45, t) * .4); a = mix(a, hexc('#14879f'), sstep(.42, .5, c + .1 * t)); return mix(a, ink, np.maximum(sstep(.84, .9, c + .16 * sstep(.45, .8, t)), (sstep(.86, .97, t))))
    below = lambda t, c, p: mix(mix(flat('#94703f', p), hexc('#6f8f94'), sstep(.35, .5, c)), hexc('#25292b'), np.maximum(sstep(.84, .95, c + .1 * t), sstep(.9, .97, t)))
    def bill(b, body):
        K = plain('#17181a', '#2d2f31', 60); b.hard.tube([(0, .46, .046), (0, .57, .046), (0, .69, .033), (0, .78, .01)], [(0, .042), (.35, .03), (.75, .015), (1, .0015)], K, nu=18, nv=34, share=.05, flat=.9); b.hard.tube([(0, .46, .018), (0, .57, .019), (0, .67, .013), (0, .755, .004)], [(0, .032), (.4, .022), (.8, .01), (1, .0015)], K, nu=16, nv=26, share=.04, flat=.7)
    def more(b, body):
        m = b.hard; preen(1.22)(b, body); z = .002; n0 = len(m.parts)
        for sg in (1, -1):  # the two bare shafts and their rackets
            x = sg * .028; m.tube([(x, -.95, z), (x * 1.15, -1.25, z - .012), (x * 1.5, -1.62, z - .03)], [(0, .0085), (.5, .006), (1, .006)], plain('#1c2c33', '#101517', 40), nu=6, nv=26, share=.03)
            u = np.linspace(0, 1, 21); q = np.linspace(-1, 1, 11); w_ = curve([(0, .006), (.18, .03), (.45, .055), (.75, .068), (.93, .058), (1, .03)], u); P = np.stack([np.stack([x * 1.5 + w_ * k + sg * .012 * u, -1.56 - .25 * u + .02 * k * k * u, z - .03 - .03 * u + .008 * (1 - k * k)], -1) for k in q], 0); P = np.concatenate([P[::-1], P - [0, 0, .004]], 0)
            def racket(p, U, V): c = mix(flat('#1f9fd0', p), hexc('#5fd0dc'), 1 - sstep(.0, .25, V)); c = mix(c, ink, sstep(.5, .58, V)); return c * (.85 + .3 * np.abs(np.sin((V * 2 + np.abs(U * 2 - 1)) * 34))**.5)[..., None]
            m.add(P, racket, .07)
        for p in m.parts[n0:]: p['bump'] = lambda p, u, v: u * 0 + .3
    wings = dict(root=(.085, .2, .06), half=1.2, chord=[(0, .46), (.15, .52), (.4, .55), (.65, .52), (.85, .4), (.95, .25), (1, .1)], line=[(0, 0), (.2, .05), (.42, .1), (.7, .06), (.9, -.06), (1, -.16)], lift=[(0, 0), (.35, .05), (1, .0)], above=above, below=below, feathers=20, thick=.03, slots=.22, wrist=.42, flap=.6, fold=.3, glide=.1)
    def tail(k, x, p): c = mix(mix(flat('#4c7f4e', p), hexc('#22a5c2'), sstep(.1, .45, k)), ink, sstep(.9, .96, k)); return c
    return bird('turquoise-browed-motmot', W, top, bottom, plumage, wings, (.05, .12, .62, [(0, 1), (.35, .92), (.65, .72), (1, .5)], tail), bill, (.088, 1.14, .021, '#4a1f14'), None, more, voxel=.0055)


@life('firemouth-cichlid')
def _():
    # Thorichthys meeki: a deep body with a steep, pointed head, a fire-red throat and belly, a black spot ringed with gold on the gill cover, a dark patch on the
    # side, rows of shining scales, and back fins that end in long threads.
    f = Fish('firemouth-cichlid', [(0, -.022), (.03, .008), (.08, .052), (.15, .11), (.23, .163), (.32, .186), (.45, .182), (.6, .146), (.76, .095), (.9, .063), (1, .06)], [(0, -.05), (.03, -.072), (.1, -.104), (.2, -.138), (.32, -.154), (.45, -.15), (.6, -.118), (.76, -.076), (.9, -.058), (1, -.058)],
             [(0, .016), (.03, .03), (.1, .052), (.2, .072), (.32, .078), (.48, .066), (.68, .04), (.85, .019), (1, .006)])
    f.mouth([(0, -.036), (.025, -.041), (.06, -.05), (.078, -.056)], r=.0066, low=1.2, front=.008); f.cover(.27, -.03, .085, .095, lift=.004, bow=.05); f.eye(.168, .052, .0285, '#3d7f86', sink=.5, pupil=.56, white='#8a6a30', brow=.16)
    def pearls(p, a, b, c): return mix(c, hexc('#dfe9dd'), (1 - sstep(.2, .32, cells(p, 36, 4))) * .6 * (b > .12))
    d = web('#8d7f78', '#9b6a52', 15, '#d8452c', at=.9, marks=pearls); v = web('#c9703a', '#8c4a30', 12, '#1f1a1a', at=.86, marks=pearls); t = web('#b9a08a', '#c98a4a', 16, marks=pearls)
    f.fin(.245, .69, 0, [(0, .05), (.15, .085), (.6, .1), (1, .1)], [(0, .05), (1, .075)], d, spikes=15, cut=.15, nb=10); f.fin(.69, .88, 0, [(0, .1), (.35, .15), (.55, .13), (.8, .07), (1, .035)], [(0, .1), (.35, .27), (.55, .19), (1, .06)], web('#a58a78', '#c98a4a', 11, '#c9452c', at=.95, marks=pearls), spikes=11, cut=.05, nb=12)
    f.fin(.57, .74, PI, [(0, .05), (.4, .08), (1, .09)], [(0, .05), (1, .075)], v, spikes=8, cut=.12); f.fin(.74, .88, PI, [(0, .09), (.35, .125), (.6, .1), (1, .035)], [(0, .1), (.35, .24), (.6, .15), (1, .06)], v, spikes=9, cut=.05, nb=12)
    f.fan(.3, -.045, .05, .17, web('#7d7a6c', '#8f8b7a', 14, dark=.3), spread=(-.35, .5), out=.38, rays=14, cut=.05, shape=[(0, .8), (.3, 1), (.6, .8), (1, .5)]); f.fin(.3, .385, 2.72, [(0, .15), (.2, .155), (.55, .11), (1, .05)], [(0, .15), (.25, .11), (.7, .05), (1, .03)], web('#b9543a', '#4a2a26', 8, '#15110f', at=.9), mirror=True, na=18)
    f.tail(.125, [(0, .33), (.05, .275), (.14, .225), (.35, .185), (.5, .178), (.65, .185), (.86, .225), (.95, .27), (1, .31)], t)
    def coat(p, s, a, k, n):
        w = fbm(p, 8, 2) - .5; z = p[..., 2]; c = mix(flat('#82938d', p), hexc('#45433c'), sstep(-.05, .75, k + w * .5)); e = s * 62; h = a / PI * 27 + .5 * (np.floor(e) % 2); gem = np.exp(-(((e % 1 - .55) / .3)**2 + ((h % 1 - .5) / .3)**2)); body = sstep(.3, .36, s); c = mix(c, hexc('#a9d2c8'), gem * body * .7 * sstep(.75, .1, k)); c = mix(c, hexc('#3b3833'), (1 - gem) * body * .25)
        for at, strong in ((.37, .18), (.47, .3), (.565, .97), (.68, .28), (.79, .2), (.92, .6)): wide_ = .021 if strong < .9 else .026; c = mix(c, hexc('#15171a'), band(s + w * .02, at, wide_ * .6, .02) * strong * (sstep(-.6, .1, k) if strong < .9 else band(k, .35, .3, .2)))
        red = np.maximum((1 - sstep(.28, .34, s + w * .05)) * sstep(-.012, -.062, z - .02 + (s - .05) * .22 + w * .09 + (fbm(p, 22, 41) - .5) * .05), sstep(.26, .32, s) * sstep(-.3, -.75, k + w * .5) * (1 - sstep(.6, .8, s))); c = mix(c, hexc('#d8391c'), np.clip(red, 0, 1) * (.8 + .2 * gem)); c = mix(c, hexc('#e8692c'), np.clip(red, 0, 1) * sstep(.55, .7, fbm(p, 16, 9)) * .6)
        cheek = (1 - sstep(.24, .28, s)) * sstep(.05, .1, s); c = mix(c, hexc('#57c4c0'), (1 - sstep(.12, .2, cells(p, 30, 15))) * cheek * .55); c = mix(c, hexc('#a08a72'), (1 - sstep(.1, .16, s)) * (z > -.03) * .45)
        d = np.hypot((s - .272) / .021, (z + .066) / .026); c = mix(c, hexc('#d9b13c'), 1 - sstep(1.2, 1.4, d)); return mix(c, hexc('#0b0c10'), 1 - sstep(.95, 1.08, d))
    return f.build(coat, scales=(62, 27, .8), bare=.3, rough=.33)

"""Seven Creatures of the British coast, for issue #377. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Model, cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import eye, moves
from life.bodies import band, bony, tint, fan
from life.arctic import Body, cone, down, feather, full, quill, split, tiles, trunk, wing

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def V(*a): return np.array(a, float)
def unit(v): v = np.array(v, float); return v / np.linalg.norm(v)


# --- birds in the air -----------------------------------------------------------------------------------
@life('northern-gannet')
def _():
    # Morus bassanus, a grown bird: white with black ends to long, narrow wings, a buff-yellow head, a pale blue-grey dagger of a bill with
    # black lines, black skin round a pale eye in a blue ring, a pointed tail, and dark webbed feet held under it.
    b = Body()
    W = [(0, .017), (.05, .031), (.11, .037), (.17, .0345), (.26, .035), (.36, .055), (.5, .078), (.64, .077), (.8, .055), (.92, .034), (1, .016)]
    H = [(0, .018), (.05, .034), (.11, .0415), (.17, .038), (.26, .039), (.36, .06), (.5, .083), (.64, .08), (.8, .052), (.92, .029), (1, .012)]
    at = trunk(b, W, H, [(0, .018), (.1, .024), (.24, .014), (.42, -.006), (.6, -.01), (.85, .006), (1, .014)], y0=.405, y1=-.34)
    def bill(p, t, a):
        g = np.abs(a - .5); c = mix(full('#a9bac4', p), hexc('#c9d5da'), sstep(.1, .6, t)); c = mix(c, hexc('#8fa2ae'), sstep(.3, .0, g) * .35)
        for at_, w in ((.335, .012), (.235, .014)): c = mix(c, hexc('#16191d'), np.exp(-((g - at_ + (.1 * t if at_ > .3 else 0)) / w)**2) * (1 - sstep(.72, .9, t)) * .9)
        return mix(c, hexc('#15181c'), 1 - sstep(.03, .09, t + .02 * np.cos(a * 6 * PI)))
    cone(b.hard, [(0, .375, .019), (0, .41, .018), (0, .455, .014), (0, .485, .009), (0, .5, .001)], [(0, .0255), (.25, .0205), (.6, .0118), (.88, .006), (1, .0008)], [(0, .029), (.25, .0245), (.6, .0155), (.88, .0085), (1, .001)], bill, nu=26, nv=40, share=.05)
    for i in range(12):  # the tail is a wedge: the middle feathers are the longest
        x = (i - 5.5) / 5.5; feather(b, (x * .022, -.305, .014 - .004 * abs(x)), (x * .17, -1, -.01), (x * .25, 0, 1), .2 - .125 * abs(x)**.9, .0155, quill('#e9e8e3', '#d6d4cd', .9), tip=.75)
    for sg in (1, -1):
        smooth = lambda p, s, k: mix(mix(full('#f1f0ec', p), hexc('#cfd1d0'), sstep(.3, .0, tiles(p, s, k, 7, 30)) * .45), hexc('#1d1a19'), sstep(.60, .68, s + (k - .5) * .10))
        under = lambda p, s, k: mix(mix(full('#eeede8', p), hexc('#d3d3cf'), sstep(.3, .0, tiles(p, s, k, 6, 24)) * .4), hexc('#2a2625'), sstep(.63, .71, s + (k - .5) * .08))
        prim = lambda k: quill('#1b1817', '#100e0e', .8, inner='#4a4542', dark=.35) if k > .56 else quill('#efeeea', '#dddcd7', .9)
        wing(b, sg, [(.05, .15, .028), (.21, .185, .06), (.4, .215, .07), (.62, .125, .062), (.8, .01, .05)], [(0, .165), (.22, .125), (.45, .098), (.7, .058), (1, .018)], [(0, .03), (.25, .021), (.45, .015), (.75, .008), (1, .003)], [(0, .0), (.35, .05), (.5, .25), (.7, .66), (.88, .9), (1, .98)], [(.02, .14), (.38, .54)], smooth, under, 32,
             [(0, .12), (.3, .12), (.5, .135), (.7, .185), (.88, .2), (1, .175)], [(0, .03), (.5, .028), (.8, .023), (1, .013)], prim, amp=(.4, .26), first=.07, bend=-.03)
        c = at(.095, 1.12, 0) * [sg, 1, 1]; d = unit((sg, .42, .1)); q = c - d * .0052
        b.hard.ball(q - d * .0006, (.0108,) * 3, lambda p, v, u: full('#3f86b8', p), nu=22, nv=16, share=.02); eye(b.hard, q + d * .0018, .0094, d, '#c9d6d2', pupil=.3, white='#4a93c4')
        # A dark foot with its web folded, tucked up under the tail.
        h = V(sg * .032, -.24, -.045); f = V(sg * .034, -.33, -.026); hide = lambda p, t, a: mix(full('#2a2b2a', p), hexc('#8fae5a'), np.exp(-(a * (1 - a) * 4 / .25)**2) * .8)
        cone(b.hard, [h, (h + f) / 2, f], [(0, .012), (1, .008)], None, hide, nu=12, nv=10, share=.012)
        for o in (-.5, 0, .5): cone(b.hard, [f, f + V(o * .016, -.035, -.001), f + V(o * .03, -.082, .002)], [(0, .0058), (1, .002)], None, hide, nu=10, nv=9, share=.008)
        b.hard.add(np.stack([np.stack([f + V(x * .5 * (.005 + .027 * k), -.078 * k, -.0015) for k in np.linspace(0, 1, 6)]) for x in np.linspace(-1, 1, 7)]), lambda p, u, v: full('#232524', p), .01)
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 26, 2) - .5; c = mix(full('#f0efea', p), hexc('#d9dad8'), sstep(.35, .1, tiles(p, (y + .4) * 1.2, np.arctan2(x, z) / PI, 24, 5)) * .22 * sstep(.2, .1, y))
        gold = sstep(.19, .33, y + w * .05 + .35 * (z - .02)); c = mix(c, hexc('#e6b867'), gold * (.35 + .5 * sstep(-.02, .045, z) * sstep(.41, .36, y)))
        e = at(.095, 1.12); near = np.hypot((y - e[1] - .012) / .03, (z - e[2] + .004 - .1 * (y - e[1])) / .0085); skin = (1 - sstep(.75, 1.05, near)) * sstep(-.016, -.009, y - e[1]) * (x > .012); c = mix(c, hexc('#15181d'), skin)
        gape = np.exp(-((z - .0065 - .1 * (y - .36)) / .0017)**2) * sstep(.318, .33, y) * (x > .01); chin = np.exp(-(x / .0022)**2) * (z < 0) * sstep(.27, .3, y); return mix(c, hexc('#15181d'), np.maximum(gape, chin * .9))
    return b.build('northern-gannet', lambda p, n: coat(p, n) * (.93 + .14 * fbm(p * V(1, .35, 1), 90, 3, 2))[..., None], voxel=.0036, soft=3, relief=down, bump=.5, rough=.62)


@life('white-tailed-eagle')
def _():
    # Haliaeetus albicilla, a grown bird: very broad, straight wings with seven long fingers at each end, a short, white, wedge-shaped tail,
    # a pale head on a long neck, a deep yellow bill with a hook, and yellow feet with black claws.
    b = Body(); g = np.random.default_rng(7)
    W = [(0, .016), (.05, .036), (.1, .0445), (.17, .045), (.27, .058), (.4, .094), (.54, .108), (.7, .095), (.86, .064), (1, .03)]
    H = [(0, .02), (.05, .038), (.1, .0465), (.17, .047), (.27, .06), (.4, .09), (.54, .1), (.7, .085), (.86, .052), (1, .022)]
    at = trunk(b, W, H, [(0, .017), (.1, .024), (.22, .018), (.42, -.004), (.6, -.008), (.85, .006), (1, .012)], y0=.445, y1=-.31)
    gold = lambda p, t, a: mix(mix(full('#e6b62c', p), hexc('#f0cf5a'), sstep(.25, .02, np.minimum(a, 1 - a)) * .5), hexc('#9c8a4a'), sstep(.86, 1, t) * .5) * (.9 + .2 * fbm(p, 60))[..., None]
    cone(b.hard, [(0, .41, .02), (0, .445, .0215), (0, .478, .018), (0, .495, .0055), (0, .4945, -.0165)], [(0, .0235), (.3, .0185), (.6, .0125), (.85, .0065), (1, .0008)], [(0, .026), (.3, .0225), (.6, .0165), (.82, .0095), (1, .001)], split(b, gold, .012, '#6d4f12'), nu=26, nv=40, share=.05)
    cone(b.hard, [(0, .41, .001), (0, .445, -.001), (0, .474, .001)], [(0, .018), (.6, .011), (1, .003)], [(0, .011), (.6, .0085), (1, .003)], gold, nu=16, nv=14, share=.02)
    for i in range(12):
        x = (i - 5.5) / 5.5; feather(b, (x * .03, -.25, .012 - .005 * abs(x)), (x * .42, -1, -.01), (x * .25, 0, 1), .252 - .085 * abs(x)**1.5, .0315, quill('#f2f0e8', '#dcd6c6', .9, edge='#cfc8b8', dark=.12), tip=.4)
    brown, pale, dark = hexc('#56412f'), hexc('#a68a66'), hexc('#2c221b')
    plume = lambda p, s, k, r, c, t=.45: mix(mix(full(brown, p), dark, sstep(.5, .9, fbm(p, 14, 3)) * .5), pale, sstep(.42, .05, tiles(p, s + .03 * fbm(p, 9, 8), k + .05 * fbm(p, 11, 5), r, c)) * t * (.25 + 1.1 * sstep(.35, .65, fbm(p, 17, 6))))
    for sg in (1, -1):
        smooth = lambda p, s, k: mix(plume(p, s, k, 8, 30, .6), dark, sstep(.72, .98, s) * .5 + sstep(.85, 1, k) * .35)
        under = lambda p, s, k: mix(plume(p, s, k, 7, 26, .3), dark, .45)
        finger = lambda k: quill('#2b2320', '#191413', .7, inner='#4c4038', dark=.3) if k > .66 else quill('#3f3229', '#2b211b', .75, edge='#6b5745', inner='#54453a', dark=.25)
        wing(b, sg, [(.06, .16, .03), (.28, .215, .062), (.56, .25, .078), (.8, .24, .084), (.965, .195, .086)], [(0, .29), (.25, .275), (.5, .255), (.75, .215), (.9, .15), (1, .07)], [(0, .036), (.25, .027), (.5, .019), (.75, .012), (1, .005)], [(0, .0), (.4, .0), (.6, .06), (.74, .26), (.88, .84), (1, 1.38)], [(.02, .13), (.4, .56)], smooth, under, 30,
             [(0, .215), (.3, .215), (.55, .225), (.72, .285), (.84, .38), (.94, .4), (1, .35)], [(0, .05), (.5, .047), (.7, .037), (.8, .0235), (1, .0185)], finger, amp=(.34, .22), first=.05, bend=-.02, seat=.7)
        c = at(.088, 1.02, 0) * [sg, 1, 1]; d = unit((sg, .45, .12)); eye(b.hard, c - d * .0042, .0098, d, '#e2c14a', pupil=.42, white='#3a2c1c')
        b.ball(c + V(-sg * .004, .004, .0095), (.0095, .018, .006), tag='brow')
        # Feathered thighs, and feet that hang below the tail with the claws half closed.
        hip = V(sg * .05, -.12, -.06); k_ = V(sg * .047, -.2, -.07); f = V(sg * .042, -.28, -.052); b.loft([hip + V(0, .03, .02), hip, k_], [(0, .04), (.5, .038), (1, .018)], tag='thigh')
        skin = lambda p, t, a: mix(full('#e3b033', p), hexc('#b8801c'), sstep(.35, .7, np.abs(np.sin(t * 22)))* .5); claw = lambda p, t, a: full('#151210', p)
        cone(b.hard, [k_ + V(0, .02, .004), (k_ + f) / 2, f], [(0, .014), (1, .0115)], None, skin, nu=14, nv=12, share=.014)
        for o, L in ((-.55, .9), (0, 1.), (.55, .9), (PI, .6)):
            way = V(math.sin(o) * sg, -math.cos(o), 0); q = f + way * .034 * L + V(0, 0, -.006); e = f + way * .055 * L + V(0, 0, -.024)
            cone(b.hard, [f, q, e], [(0, .0095), (.5, .008), (1, .0068)], None, skin, nu=10, nv=10, share=.008); cone(b.hard, [e - way * .003, e + way * .012 + V(0, 0, -.009), e + way * .009 + V(0, 0, -.03)], [(0, .0056), (.5, .0042), (1, .0005)], None, claw, nu=8, nv=8, share=.005)
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; a = np.arctan2(x, z - .0) / PI; c = plume(p, (.45 - y) * 1.3, a, 17, 4, .62); w = fbm(p, 22, 2) - .5
        head = sstep(.17, .33, y + w * .1); streak = noise(p * V(1, .16, 1), 150, 4); c = mix(c, mix(full('#b7a079', p), hexc('#7d6447'), sstep(.45, .8, streak) * .75), head * .9); c = mix(c, hexc('#d6c6a0'), sstep(.34, .43, y) * .45)
        c = mix(c, dark, sstep(.0, -.6, n[..., 2]) * sstep(.2, .05, y) * .5); c = mix(c, hexc('#e9e4d8'), sstep(-.265, -.3, y + w * .03) * .9); e = at(.088, 1.02); lore = np.exp(-(((y - e[1] - .02) / .013)**2 + ((z - e[2] + .004) / .008)**2)); return mix(c, hexc('#d9b64a'), lore * .7)
    return b.build('white-tailed-eagle', lambda p, n: coat(p, n) * (.86 + .28 * fbm(p * V(1, .35, 1), 70, 3, 2))[..., None], voxel=.0042, soft=3, relief=lambda p, n: down(p, n) + .5 * tiles(p, (.45 - p[..., 1]) * 1.3, np.arctan2(np.abs(p[..., 0]), p[..., 2]) / PI, 17, 4), bump=.7, rough=.72)


# --- the fish that fishes ---------------------------------------------------------------------------------
@life('monkfish')
def _():
    # Lophius piscatorius: a very wide, flat head with a mouth right round the front, long thin teeth, a fringe of branched skin flaps, eyes on
    # top, three thin spines of which the first carries a soft lure, arm-like fins behind the head, and a short tail.
    b = Body(); g = np.random.default_rng(11)
    Y = [.462, .44, .39, .31, .2, .09, -.01, -.1, -.2, -.3, -.395]; w_ = [.115, .165, .222, .262, .27, .235, .165, .105, .072, .05, .034]; h_ = [.02, .031, .046, .06, .068, .067, .06, .052, .044, .036, .03]; z_ = [.018, .022, .03, .039, .044, .042, .035, .027, .021, .019, .02]
    k = np.linspace(0, 1, len(Y)); b.loft([(0, y, z) for y, z in zip(Y, z_)], list(zip(k, w_)), list(zip(k, h_)), power=2.15, tag='body', nv=130, nu=72)
    arc_ = lambda u, r=.235, y0=.497, deep=.205: V(r * math.sin(u), y0 - deep * (1 - math.cos(u)) / (1 - math.cos(1.3)), 0.)
    U = np.linspace(-1.3, 1.3, 31); b.loft([arc_(u) + V(0, 0, .012 + .012 * (1 - abs(u) / 1.3)) for u in U], [(0, .012), (.12, .021), (.5, .019), (.88, .021), (1, .012)], [(0, .012), (.12, .02), (.5, .024), (.88, .02), (1, .012)], tag='jaw', nv=110, nu=20)
    b.loft([arc_(u, .2, .446, .182) + V(0, 0, .04 + .012 * (1 - abs(u) / 1.3)) for u in U], [(0, .01), (.15, .014), (.5, .0135), (.85, .014), (1, .01)], [(0, .01), (.15, .0125), (.5, .013), (.85, .0125), (1, .01)], tag='lip', nv=100, nu=18)
    for sg in (1, -1):  # ridges and knobs of bone on the head
        b.loft([(sg * .05, .36, .083), (sg * .068, .3, .104), (sg * .075, .235, .108), (sg * .07, .17, .1)], [(0, .012), (.4, .023), (.7, .021), (1, .012)], [(0, .008), (.4, .016), (.7, .014), (1, .008)], tag='brow', nv=40, nu=18)
        for x, y, z in ((.15, .29, .083), (.19, .2, .076), (.13, .12, .096), (.05, .1, .107)): b.loft([(sg * x, y, z), (sg * (x + .006), y - .012, z + .019)], [(0, .012), (1, .003)], tag='knob', nv=14, nu=12)
    tooth = plain('#efe9d6', '#cfc4a0', 60)
    for i, u in enumerate(np.linspace(-1.12, 1.12, 34)):
        long = (.03 if i % 3 == 0 else .018) * g.uniform(.8, 1.1); c = arc_(u, .226, .486, .2) + V(0, 0, .03 + .01 * (1 - abs(u) / 1.3)); b.hard.tube([c, c + V(-math.sin(u) * .004, -.005, long * .6), c + V(-math.sin(u) * .01, -.013, long)], [(0, .0034), (1, .0004)], tooth, nu=5, nv=5, share=.003)
    for i, u in enumerate(np.linspace(-1.0, 1.0, 22)): c = arc_(u, .2, .452, .18) + V(0, 0, .038); b.hard.tube([c, c + V(0, .002, -.01), c + V(0, -.003, -.019)], [(0, .003), (1, .0004)], tooth, nu=5, nv=4, share=.003)
    def frond(c, d, long, wide, tone):
        """A flap of skin with side branches, flat on both sides."""
        d = unit(d); side = unit(np.cross(d, (0, 0, 1)) if abs(d[2]) < .9 else (1, 0, 0)); n = 17; t = np.linspace(0, 1, n); saw = np.where(np.arange(n) % 4 == 0, .2, np.where(np.arange(n) % 4 == 2, 1., .62)); r = wide * saw * np.sin(np.clip(t * .88 + .12, 0, 1) * PI)**.6 + .0008
        C = np.array(c)[None] + d * (long * t)[:, None] + V(0, 0, -1) * (long * .25 * t * t)[:, None]; fwd = np.where(np.arange(n) % 4 == 2, .25, 0)[:, None] * wide * 2
        P = np.stack([C + side * (r * q)[:, None] + d * fwd * abs(q) for q in (-1, -.5, 0, .5, 1)]); C1, C2 = hexc(tone), hexc('#b7a672'); b.hard.add(P, lambda p, u, v: mix(full(C1, p), C2, sstep(.5, 1, v) * .6) * (.7 + .6 * fbm(p, 70))[..., None], .006)
    for u in np.linspace(-1.28, 1.28, 27):
        c = arc_(u, .25, .505, .207) + V(0, 0, .002); frond(c - V(math.sin(u), math.cos(u), 0) * .008, V(math.sin(u) * 1.1, max(math.cos(u), .1), -.35 + .1 * g.uniform(-1, 1)), g.uniform(.03, .07), g.uniform(.011, .019), ('#7d6a42', '#93804f', '#5f4e30')[int(g.integers(3))])
    for sg in (1, -1):
        for y in np.linspace(.24, -.3, 15):
            x = float(curve(sorted(zip(Y, w_)), np.array([y]))[0]); frond((sg * (x - .006), y, .03), (sg, -.25, -.05), g.uniform(.02, .036) * (1.15 if y > .05 else .75), .0085, '#85744c')
        for x, y, z in ((.1, .33, .092), (.16, .24, .087), (.1, .05, .1), (.035, .0, .096), (.05, -.1, .075)): frond((sg * x, y, z), (sg * .3, -.3, 1), .02, .006, '#a3915f')
        c = V(sg * .0735, .272, .1185); d = unit((sg * .75, .25, .62)); eye(b.hard, c, .0155, d, '#6f8a72', pupil=.42, white='#4a4028', share=.03)
    # The rod: a spine on the tip of the snout with a soft flap, and two more behind it.
    bone = lambda p, a, u: mix(full('#7d6c48', p), hexc('#3b3020'), np.abs(np.sin(a * 24)) * .5); b.joint('rod', (.006, .425, .062), (1, 0, 0), amp=.3, freq=2, bias=-.1, rests=[0, -.3, -.5, -.2, -.45, -.15, 0, 0, .05, 0, 0, 0]); b.joint('bait', (.006, .5, .27), (1, 0, .3), 'rod', amp=.5, freq=4, rests=[0, .6, -.5, .6, -.5, .3, 0, 0, 0, 0, 0, 0])
    b.hard.tube([(.006, .425, .05), (.006, .434, .14), (.006, .46, .22), (.006, .5, .275)], [(0, .0062), (.15, .0035), (1, .0021)], bone, nu=8, nv=26, share=.02); moves(b.hard, 1, b.joints, 'rod')
    flesh = plain('#e3d4b4', '#a98e66', 50)
    for o in (-1, 1): P = np.stack([np.stack([V(.006 + o * (.003 + .016 * t) + q * .0095 * math.sin(min(1, t * .9 + .1) * PI)**.7, .5 + .018 * t, .275 - .045 * t + .002 * q) for t in np.linspace(0, 1, 9)]) for q in (-1, 0, 1)]); b.hard.add(P, flesh, .01); moves(b.hard, 1, b.joints, 'bait')
    b.hard.tube([(-.004, .395, .06), (-.004, .385, .15), (-.004, .36, .235)], [(0, .006), (.15, .0032), (1, .001)], bone, nu=7, nv=18, share=.014); b.hard.tube([(0, .17, .1), (0, .15, .15), (0, .115, .195)], [(0, .007), (.15, .0032), (1, .001)], bone, nu=7, nv=14, share=.012)
    for y in (.06, .02, -.02): b.hard.tube([(0, y, .09), (0, y - .02, .115), (0, y - .045, .128)], [(0, .004), (1, .0008)], bone, nu=6, nv=7, share=.006)
    def fin(n, edge='#2f2619'):
        def f(p, a, u): c = mix(full('#8a784f', p), hexc('#4b3d27'), sstep(.45, .7, fbm(p, 26, 3))); c = mix(c, hexc(edge), sstep(.72, .92, u) * .75); c = mix(c, hexc('#c9b988'), sstep(.95, 1., u) * .7); return c * (.68 + .32 * np.abs(np.sin(a * n * PI))**.5)[..., None]
        return f
    for sg in (1, -1):
        b.loft([(sg * .14, .06, .035), (sg * .2, .015, .03), (sg * .25, -.02, .025)], [(0, .062), (.5, .05), (1, .052)], [(0, .026), (1, .011)], tag='arm', nv=30, nu=18); b.joint(f'fin{sg}', (sg * .2, .0, .03), (0, -sg, 0), amp=.28, bias=.05, rest=-.03, phase=.5)
        b.hard.foil(lambda a, sg=sg: V(sg * (.222 + .026 * math.sin(a * PI)), .03 - .088 * a, .024), lambda a, sg=sg: V(sg * (1 - .35 * a), .32 - 1.15 * a, -.04), [(0, .09), (.15, .135), (.45, .155), (.75, .145), (1, .105)], [(0, 0), (1, 0)], fin(20), thick=.006, na=60, nb=12, share=.1); moves(b.hard, 1, b.joints, f'fin{sg}')
        b.hard.foil(lambda a, sg=sg: V(sg * (.06 + .03 * a), .25 - .02 * a, -.005), (sg * .8, .45, -.2), [(0, .05), (.5, .075), (1, .05)], [(0, 0), (1, 0)], plain('#d8c6a8', '#b49c7c', 30), thick=.004, na=14, nb=6, share=.02)
    b.hard.foil(lambda a: V(0, -.09 - .22 * a, .07 - .018 * a), (0, -.35, 1), [(0, .05), (.15, .082), (.6, .075), (1, .04)], [(0, .01), (1, .03)], fin(11), thick=.005, na=40, nb=9, share=.07)
    b.hard.foil(lambda a: V(0, -.14 - .16 * a, -.014 + .01 * a), (0, -.5, -.55), [(0, .025), (.3, .045), (1, .025)], [(0, .01), (1, .03)], fin(9), thick=.004, na=26, nb=6, share=.03)
    b.hard.foil(lambda a: V(0, -.38, .047 - .056 * a), lambda a: V(0, -1, .5 - 1.0 * a), [(0, .11), (.3, .122), (.7, .122), (1, .11)], [(0, 0), (1, 0)], fin(8, '#1f180f'), thick=.007, na=36, nb=10, share=.08)
    warts = lambda p: 1 - np.minimum(cells(p, 42, 3), .6) / .6
    def paint(p, n):
        f = fbm(p, 8, 2); c = mix(full('#7c6a45', p), hexc('#4a3b26'), sstep(.42, .6, f)); c = mix(c, hexc('#a8965f'), sstep(.52, .66, fbm(p, 15, 6)) * .7); c = mix(c, hexc('#cabb8c'), (1 - sstep(.13, .3, cells(p, 30, 5) + (fbm(p, 60, 8) - .5) * .3)) * .6); c = mix(c, hexc('#261d12'), (1 - sstep(.1, .26, cells(p, 22, 9) + (fbm(p, 50, 4) - .5) * .35)) * .7)
        low = sstep(-.35, -.75, n[..., 2]) * sstep(.03, .01, p[..., 2]); c = mix(c, hexc('#e6dcc8'), low)
        jaw, _ = b.near(p, 'jaw'); lip, _ = b.near(p, 'lip'); bodyd, _ = b.near(p, 'body'); throat = np.minimum(jaw, lip); r = np.hypot(p[..., 0] / .222, (p[..., 1] - .28) / .2); gap = (np.maximum(jaw, lip) < 2.4) * (jaw > 1.0) * (lip > .98) * (p[..., 2] > .012) * (n[..., 2] > -.3); c = mix(c, hexc('#2a1712'), gap * .92)
        return c * (.8 + .4 * fbm(p, 46, 7))[..., None]
    return b.build('monkfish', paint, voxel=.0042, soft=2, relief=lambda p, n: (warts(p) * .55 + fbm(p, 50, 3, 3) * .5) * (.15 + .85 * sstep(-.7, -.2, n[..., 2])), bump=1.2, rough=.6)


# --- a clear animal ---------------------------------------------------------------------------------------
@life('moon-jellyfish', 'x')
def _():
    # Aurelia aurita: a clear, saucer-shaped bell with eight shallow lobes and a fringe of short fine tentacles, pale branching canals, four
    # purple horseshoes that open towards the middle, and four frilled arms round the mouth. The game draws dark parts as the ones to see.
    m = Model(); g = np.random.default_rng(5); A = np.linspace(0, 2 * PI, 129); k = np.linspace(0, 1, 34)
    lobe = lambda a, v: 1 - .035 * sstep(.75, 1, v) * (1 - np.abs(np.sin(a * 4))**.5)
    def dome(v, a, thin=0.): r = .5 * np.sin(np.minimum(v, .93) / .93 * PI / 2)**.92 * (1 - .05 * sstep(.9, 1, v)) * lobe(a, v); z = .145 * np.cos(np.minimum(v, .93) / .93 * PI / 2)**1.15 - .035 * sstep(.86, 1, v) - thin * (1 - v**4); return np.stack([np.sin(a) * r, np.cos(a) * r, z], -1)
    def glass(p, u, v):
        a = u * 2 * PI; c = full('#c3d6e6', p) * (.93 + .12 * fbm(p, 12))[..., None]; q = (a * 16 / (2 * PI)) % 1 - .5; line = lambda x, w: np.exp(-((q - x) / w)**2)
        fork = sstep(.5, .8, v); tw = sstep(.72, .97, v); ray = np.maximum(line(.0, .05) * sstep(.3, .4, v), np.maximum(line(.26 * fork, .045), line(-.26 * fork, .045)) * sstep(.45, .55, v)); twig = sum(line(o * .26 + i * .1 * tw, .03) for o in (-1, 0, 1) for i in (-1, 1)) * sstep(.7, .78, v)
        for i in range(4):  # seen from above, the horseshoes show through the bell
            t = PI / 4 + i * PI / 2; dx, dy = p[..., 0] - math.sin(t) * .125, p[..., 1] - math.cos(t) * .125; out = np.arctan2(dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t)); ring = np.hypot(dx, dy) - .066 - .0035 * np.sin(out * 11)
            c = mix(c, mix(full('#3a0f38', p), hexc('#50184a'), sstep(.35, .7, fbm(p, 60, 3))), (1 - sstep(.0095, .0145, np.abs(ring))) * (1 - sstep(2.3, 2.5, np.abs(out))) * (v < .6))
        return mix(mix(c, hexc('#eef4fb'), np.clip(ray + twig * .7, 0, 1)), hexc('#dfe9f6'), sstep(.93, .97, v))
    AA, K = np.meshgrid(A, k, indexing='ij'); m.add(dome(K, AA), glass, 1., lambda p, u, v: fbm(p, 20) * .2, True)
    m.add(dome(K * .985, AA, .052)[::-1], lambda p, u, v: glass(p, u, v) * .97, .5, lambda p, u, v: fbm(p, 20) * .2, True)
    # Four horseshoes, each a thick ruffled band that is open towards the mouth.
    for i in range(4):
        t = PI / 4 + i * PI / 2; d = V(math.sin(t), math.cos(t), 0); s = V(d[1], -d[0], 0); c = d * .125; pts = []
        for q in np.linspace(-2.45, 2.45, 25): pts.append(c + (d * math.cos(q) + s * math.sin(q) * 1.02) * (.066 + .0035 * math.sin(q * 11)) + V(0, 0, .072 - .012 * math.cos(q)))
        m.tube(pts, [(0, .006), (.1, .0105), (.5, .0125), (.9, .0105), (1, .006)], lambda p, a, u: mix(full('#3a0f38', p), hexc('#50184a'), sstep(.35, .7, fbm(p, 60, 3))), nu=12, nv=60, share=.05, flat=.7)
    # The mouth on a short stalk, and four arms with frilled edges.
    for i in range(4):
        t = i * PI / 2; d = V(math.sin(t), math.cos(t), 0); s = V(d[1], -d[0], 0); nv, nu = 44, 9; v = np.linspace(0, 1, nv); sway = .03 * np.sin(v * 5 + i); C = d[None] * (.018 + .19 * v**.8 + .02 * np.sin(v * 3))[:, None] + s[None] * (sway * v)[:, None] + V(0, 0, 1)[None] * (.045 - .29 * v**1.25)[:, None]
        w = .05 * np.sin(np.clip(.15 + .9 * v, 0, 1) * PI)**.7 + .003; rows = []
        for q in np.linspace(-1, 1, nu): frill = .024 * abs(q)**1.5 * np.sin(v * 46 + (1.6 if q > 0 else 0)) * np.sin(np.clip(v * 1.1 + .05, 0, 1) * PI); rows.append(C + s[None] * (w * q)[:, None] + d[None] * (frill + .5 * w * (1 - abs(q)))[:, None])
        m.add(np.stack(rows), lambda p, u, v: mix(full('#e6dcef', p), hexc('#b59ac4'), np.abs(u - .5)**2 * 2.4) * (.9 + .2 * fbm(p, 50))[..., None], .08)
    for i in range(190):  # the fringe
        a = 2 * PI * (i + .5 * g.uniform(-1, 1) * .6) / 190; c = dome(np.float64(.985), np.float64(a)); d = V(math.sin(a), math.cos(a), 0); s = V(d[1], -d[0], 0); long = g.uniform(.055, .1); o = g.uniform(-.25, .25)
        m.tube([c, c + d * .016 + V(0, 0, -long * .35), c + d * (.012 + .02 * o) + s * o * long * .4 + V(0, 0, -long * .7), c - d * .006 + s * o * long + V(0, 0, -long)], [(0, .0022), (1, .0012)], lambda p, a, u: full('#eef3fb', p), nu=3, nv=5, share=.002)
    return m.build('moon-jellyfish', 'skin', 30, .25, rough=.12)


# --- the rock pools ---------------------------------------------------------------------------------------
@life('fifteen-spined-stickleback')
def _():
    # Spinachia spinachia: a long, thin fish with a pipe-shaped snout, a very thin tail stalk, a row of about 15 short spines down its back, one
    # fin above and one below at the same place, a small rounded tail, a dark line through the eye and pale dashes along the side.
    W = [(0, .005), (.03, .009), (.08, .0135), (.13, .021), (.19, .0285), (.27, .031), (.38, .0325), (.48, .029), (.58, .02), (.66, .0115), (.76, .0075), (.9, .006), (1, .006)]
    top = [(0, .004), (.04, .01), (.09, .0165), (.14, .0275), (.2, .0345), (.3, .0385), (.42, .0385), (.52, .033), (.6, .0245), (.67, .014), (.78, .0085), (.9, .0075), (1, .0085)]
    bottom = [(0, -.006), (.04, -.0105), (.09, -.0155), (.14, -.025), (.2, -.0355), (.3, -.042), (.42, -.041), (.52, -.033), (.6, -.0225), (.67, -.012), (.78, -.0075), (.9, -.0065), (1, -.0075)]
    def mark(c, p, s, aa, n):
        up = 1 - sstep(1.45, 1.75, aa); blotch = sstep(.5, .62, fbm(p * V(1, .55, 1), 26, 4)); c = mix(c, hexc('#3a2712'), blotch * up * .6); c = mix(c, hexc('#3a2712'), band(np.abs(((s * 15 + .5 * fbm(p, 9, 2)) % 1) - .5), .5, .09, .2) * (.3 + sstep(.35, .7, fbm(p, 14, 7))) * sstep(.25, .32, s) * band(aa, 1.5, .42, .3) * .5)
        dash = (np.abs(((s * 30) % 1) - .5) < .3) * band(aa, 1.36, .035, .05) * sstep(.23, .25, s) * (1 - sstep(.9, .95, s)); c = mix(c, hexc('#e9dba6'), dash * .75)
        c = mix(c, hexc('#2a1a0c'), band(aa, 1.3 + .5 * (.12 - s), .15, .12) * (1 - sstep(.2, .235, s)) * .85); return mix(c, hexc('#e6dcb8'), band(aa, 1.95, .28, .25) * sstep(.05, .09, s) * (1 - sstep(.25, .33, s)) * .7)
    ray = lambda d=.45: tint('#a98d52', '#6d5228', .6, .3, rays=7, dark=d)
    def extra(m, f):
        bone = plain('#c9ad72', '#8a6a34', 80)
        for i in range(15):
            s = .245 + .335 * i / 14; c = m.surf(s, 0, .08); m.tube([c, c + V(0, -.003, .0095), c + V(0, -.0095, .0165)], [(0, .0026), (.5, .0016), (1, .0003)], bone, nu=6, nv=6, share=.006); m.foil(lambda a, s=s: m.surf(s + .002 + .012 * a, 0, .1), (0, -.3, 1), [(0, .0115), (1, .001)], [(0, .004), (1, .001)], tint('#c9a860', rays=0), thick=.0006, na=5, nb=4, share=.004)
        for sg in (1, -1): c = m.surf(.37, 2.5, .1) * V(sg, 1, 1); m.tube([c, c + V(sg * .006, -.012, -.012), c + V(sg * .008, -.028, -.018)], [(0, .0026), (1, .0004)], bone, nu=6, nv=7, share=.006)
    return bony('fifteen-spined-stickleback', W, top, bottom, '#5d4a22', '#c4b27a', (.05, [(0, .055), (.2, .072), (.5, .078), (.8, .072), (1, .055)], .004), [(.585, .665, [(0, .045), (.12, .073), (.45, .064), (.8, .034), (1, .012)], [(0, .02), (1, .03)])], [(.585, .665, [(0, .042), (.12, .07), (.45, .061), (.8, .033), (1, .012)], [(0, .02), (1, .03)])],
                (.235, .262, 1.72, .048, .026), None, ray(), eye=(.143, 1.12, .0122, '#d6b24a'), gill=.215, mark=mark, line=.05, soft=.4, scales=0, relief=.5, mouth=.035, lateral=0, tail_at=.94, extra=extra, rough=.28, shine=.15, nu=60)


@life('blue-rayed-limpet')
def _():
    # Patella pellucida: a smooth, clear brown oval shell with its tip near the head end, and dashed lines of bright blue that run back from the
    # tip. It sits in the shallow dip that it has grazed in a strap of oarweed. The strap is no wider than the shell, so the shell sets the size.
    m = Model(); nu, nv = 120, 44; a = np.linspace(0, 2 * PI, nu); f = np.linspace(0, 1, nv)**.85; A, F = np.meshgrid(a, f, indexing='ij'); tip = V(0, .3)
    flare = np.sin(np.minimum(F, 1) * PI / 2)**.9; x = np.sin(A) * .375 * flare * (1 - .05 * np.cos(A) * F); y = tip[1] * (1 - F)**1.25 + np.cos(A) * .5 * F; z = .1 + .25 * np.clip(1 - F**1.55, 0, 1)**.8; P = np.stack([x, y, z], -1)
    def paint(p, u, v):
        ang = u * 2 * PI; grow = fbm(np.stack([v * 16, np.sin(ang) * .3, np.cos(ang) * .3], -1), 1, 5); c = mix(full('#8a4f1e', p), hexc('#c08a45'), sstep(.3, .95, v + (grow - .5) * .35)); c = mix(c, hexc('#4a2412'), np.exp(-((p[..., 0] / .13)**2 + ((p[..., 1] - .12) / .26)**2)) * .75); c = c * (.82 + .36 * grow)[..., None]
        for i, (o, w) in enumerate(((-.29, .012), (-.19, .0145), (-.095, .0165), (0, .018), (.095, .0165), (.19, .0145), (.29, .012))):
            t = np.clip((.31 - p[..., 1]) / .78, 0, 1); line = o * (t * 1.15 + .12)**.8; d = np.abs(p[..., 0] - line); dash = sstep(.16, .3, np.abs(((t * (15 + i % 3) + i * .37) % 1) - .5) * -2 + 1.06); on = (1 - sstep(w * .65, w, d)) * dash * sstep(.0, .05, t) * (p[..., 1] < .3) * (1 - sstep(.95, .99, v)); c = mix(c, mix(full('#12c8ff', p), hexc('#3d8bff'), sstep(.3, .9, t)), on); c = mix(c, hexc('#1a1322'), np.exp(-((d - w * 1.25) / (w * .45))**2) * dash * .45 * (p[..., 1] < .28) * (on < .2))
        return mix(c, hexc('#d9b678'), sstep(.9, 1, v) * .65)
    half = V(-1, -1, 1)  # turned half round, so that the blue lines face the viewer in its picture
    m.add(P * half, lambda p, u, v: paint(p * half, u, v), 3., lambda p, u, v: fbm(np.stack([v * 34, u * 3, 0 * u], -1), 1, 6) * .25, True)
    def strap(u, v, side):
        """A long ribbon of kelp along x, with a rounded end, a torn end, and a dip where the limpet sits."""
        x = -2.15 + 3.9 * u; w = .455 * np.minimum(1, np.sqrt(np.clip((x + 2.15) / .7, 0, 1)))**.8 * (1 - .97 * sstep(1.35, 1.75, x))**.8 * (1 - .1 * np.sin(x * 9)**2 * sstep(.5, .8, np.abs(x))); q = v * 2 - 1; z = .07 + .12 * np.sin(x * 1.25 + .9) * sstep(.5, 1.4, np.abs(x)) + .035 * np.sin(x * 5 + q * 2) * np.abs(q)**2 * sstep(.6, 1., np.abs(x)) - .02 * np.exp(-(x / .35)**2)
        return np.stack([x, q * w, z + side * .03 * (1 - np.abs(q)**4)], -1)
    U, Q = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 17), indexing='ij')
    def weed(p, u, v): c = mix(full('#8f6a17', p), hexc('#5d430f'), sstep(.35, .7, fbm(p, 3, 2))); c = mix(c, hexc('#c2942c'), sstep(.55, .75, fbm(p * V(.4, 1, 1), 6, 5)) * .6); c = mix(c, hexc('#d8bf62'), np.exp(-((np.hypot(p[..., 0] / .47, p[..., 1] / .6) - .98) / .09)**2) * .7); return mix(c, hexc('#3f2c0a'), sstep(.86, 1, np.abs(v - .5) * 2) * .4) * (.88 + .24 * fbm(p, 22, 3))[..., None]
    for side in (1, -1): G = strap(U, Q, side); m.add(G if side < 0 else G[::-1], weed, 1.6 if side > 0 else .5, lambda p, u, v: fbm(p, 14, 3) * .5)
    return m.build('blue-rayed-limpet', 'skin', 40, .7, rough=.38)


@life('oystercatcher')
def _():
    # Haematopus ostralegus, standing: black head, breast and back, a white belly with a white notch in front of the wing and a white line along
    # it, a long, straight, orange-red bill, a red eye in a red ring, and strong pink legs with three toes.
    b = Body(); H = b.hard; fold = [(0, .0), (.5, .7)]
    b.joint('neck', (0, .115, .05), (1, 0, 0), freq=.25, keys=[0, .03, 0, .03, 0, .03, 0, .03, 0, -.5, -.72, -.62, -.72, -.6, -.3, 0], rests=[0, .0, .02, .04, .02, 0, 0, 0]); b.joint('head', (0, .215, .17), (1, 0, 0), 'neck', freq=.25, keys=[0, -.05, 0, -.05, 0, -.05, 0, -.05, 0, -.45, -.62, -.4, -.64, -.45, -.2, 0], rests=[0, .02, 0, -.03, 0, .02, 0, 0])
    b.loft([(0, .195, .03), (0, .13, .012), (0, .03, .0), (0, -.09, .002), (0, -.2, .02), (0, -.3, .034)], [(0, .05), (.12, .084), (.35, .106), (.6, .1), (.84, .057), (1, .016)], [(0, .052), (.12, .09), (.35, .112), (.6, .1), (.84, .052), (1, .014)], tag='body', nv=100, nu=52)
    b.loft([(0, .1, .03), (0, .165, .085), (0, .2, .135), (0, .222, .178)], [(0, .078), (.35, .066), (.68, .047), (1, .043)], [(0, .08), (.35, .068), (.68, .05), (1, .045)], move=[(.18, .5, 'neck'), (.72, .98, 'head')], up=(0, 1, 0), tag='neck', nv=70, nu=40)
    b.ball((0, .24, .198), (.0435, .058, .044), move='head', tag='head'); b.loft([(0, .25, .196), (0, .29, .19), (0, .318, .184)], [(0, .037), (.6, .025), (1, .015)], [(0, .037), (.6, .026), (1, .016)], move=[(-2, -1, 'head')], tag='head', nv=24)
    n0 = len(H.parts)
    red = lambda p, t, a: mix(mix(full('#e8391b', p), hexc('#f58a2a'), sstep(.3, .9, t) * .75), hexc('#e9c77a'), sstep(.9, 1, t) * .6)
    cone(H, [(0, .29, .19), (0, .34, .18), (0, .42, .163), (0, .5, .144)], [(0, .0165), (.25, .0105), (.6, .0072), (.9, .0042), (1, .002)], [(0, .0185), (.25, .0135), (.6, .0115), (.9, .009), (1, .0035)], split(b, red, .014, '#7d1a0c'), nu=22, nv=34, share=.05)
    for sg in (1, -1):
        c = V(sg * .0405, .256, .2075); d = unit((sg, .25, .12)); H.ball(c - d * .0068, (.0108,) * 3, lambda p, v, u: full('#e0361c', p), nu=22, nv=16, share=.02); eye(H, c - d * .0052, .0099, d, '#b8140e', pupil=.46, white='#e0361c')
    moves(H, len(H.parts) - n0, b.joints, 'head')
    ink = '#1a1a1c'
    for sg in (1, -1):
        # The folded wing: a shield of small feathers, a white line along its lower edge, and long feathers that cross over the tail.
        ns, na = 54, 20; k = np.linspace(0, 1, ns); y = .135 - .46 * k; wd = curve([(0, .068), (.2, .1), (.5, .1085), (.78, .07), (1, .03)], k) + .006; hg = curve([(0, .07), (.2, .105), (.5, .106), (.78, .062), (1, .028)], k) + .004; zc = curve([(0, .02), (.4, .002), (.8, .016), (1, .032)], k); lo = curve([(0, .75), (.15, 1.62), (.45, 1.84), (.75, 1.72), (1, 1.5)], k); hi = curve([(0, .5), (.2, .12), (1, .05)], k); u = np.linspace(0, 1, na)
        an = hi[None] + (lo - hi)[None] * u[:, None]; lift = np.sin(np.clip(u * 1.08, 0, 1) * PI)[:, None]**.5 * .011 * np.sin(np.clip(k * 1.05 + .03, 0, 1) * PI)[None]**.4 - .002; P = np.stack([sg * (wd[None] + lift) * np.sin(an), np.broadcast_to(y, (na, ns)), zc[None] + (hg[None] + lift) * np.cos(an)], -1)
        def shield(p, u, v): t = tiles(p, u * .6, v, 17, 13); c = mix(full(ink, p), hexc('#34302e'), sstep(.3, 0, t) * .45); white = sstep(.80, .86, u + .03 * np.sin(v * 60)) * sstep(.3, .38, v) * (1 - sstep(.8, .9, v)); return mix(c, hexc('#f2f1ec'), white)
        H.add(P if sg > 0 else P[::-1], shield if sg > 0 else (lambda p, u, v: shield(p, 1 - u, v)), .2, bump=(lambda p, u, v: tiles(p, u * .6, v, 17, 13)) if sg > 0 else (lambda p, u, v: tiles(p, (1 - u) * .6, v, 17, 13)))
        for i in range(8): t = i / 7; feather(b, (sg * (.062 - .018 * t), -.15 - .045 * t, .055 - .03 * t), (-sg * (.1 + .05 * t), -1, -.06 + .03 * t), (sg * (.55 + .2 * t), 0, 1), .3 - .07 * t, .0185, quill('#1c1a1a', '#121011', .8, edge='#3a3533'), tip=.5)
        # Leg: hip, ankle and foot. The foot stays flat while the leg passes over it, and folds as it swings forward.
        hip, ank, toe = V(sg * .042, -.015, -.095), V(sg * .044, -.04, -.185), V(sg * .046, -.025, -.302); ph = 0 if sg > 0 else PI; s = f'{sg}'
        stance = [.3, .2, .1, 0, -.1, -.2, -.3]; hk = stance + [-.28, -.05, .25, .4, .38]; ak = [0, 0, 0, 0, 0, 0, .05, .5, .95, .75, .3, .05]; fk = [-h - q for h, q in zip(hk[:7], ak[:7])] + [-.5, -1., -.9, -.6, -.4]
        b.joint('hip' + s, hip + V(0, 0, .03), (1, 0, 0), keys=hk, phase=ph); b.joint('ankle' + s, ank, (1, 0, 0), 'hip' + s, keys=ak, phase=ph); b.joint('toes' + s, toe, (1, 0, 0), 'ankle' + s, keys=fk, phase=ph)
        b.loft([hip + V(-sg * .004, .008, .04), hip, hip + V(sg * .001, -.008, -.035)], [(0, .04), (.5, .032), (1, .013)], [(0, .046), (.5, .036), (1, .013)], up=(0, 1, 0), move=[(.05, .5, 'hip' + s)], tag='thigh', nv=34, nu=20)
        pink = lambda p, t, a: mix(full('#d9667a', p), hexc('#b14459'), sstep(.55, .9, np.abs(np.sin(t * 40)) * sstep(.3, .05, np.minimum(a, 1 - a))) * .5)
        cone(H, [hip + V(0, -.006, -.02), (hip + ank) / 2, ank], [(0, .0115), (.6, .0085), (.88, .0102), (1, .0095)], None, pink, nu=14, nv=16, share=.012); moves(H, 1, b.joints, 'hip' + s)
        cone(H, [ank + V(0, 0, .006), (ank + toe) / 2, toe], [(0, .0098), (.18, .0078), (.85, .007), (1, .0092)], None, pink, nu=14, nv=18, share=.012); moves(H, 1, b.joints, 'ankle' + s)
        for o, L in ((-.62, .07), (.02, .085), (.62, .072)):
            w = V(math.sin(o), math.cos(o), 0); cone(H, [toe + V(0, 0, .002), toe + w * L * .5 + V(0, 0, -.004), toe + w * L + V(0, 0, -.0065)], [(0, .0088), (.5, .0072), (.9, .0055), (1, .003)], [(0, .0075), (.5, .005), (1, .0025)], pink, nu=12, nv=12, share=.008); moves(H, 1, b.joints, 'toes' + s)
            cone(H, [toe + w * L * .96 + V(0, 0, -.005), toe + w * (L + .011) + V(0, 0, -.0085)], [(0, .0034), (1, .0006)], None, lambda p, t, a: full('#2a1a18', p), nu=7, nv=4, share=.004); moves(H, 1, b.joints, 'toes' + s)
    for i in range(8): x = (i - 3.5) / 3.5; feather(b, (x * .016, -.245, .026), (x * .14, -1, -.03), (x * .2, 0, 1), .165 - .015 * abs(x), .0155, quill('#f2f1ec', '#141213', .52, dark=.1), tip=.3)
    def paint(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 40, 2) - .5; c = mix(full('#f3f2ed', p), hexc('#d5d6d4'), sstep(.35, .05, tiles(p, (.2 - y) * 1.1, np.arctan2(x, z) / PI, 24, 6)) * .25)
        edge = np.interp(y, [-.3, -.1, .03, .075, .1, .135, .17, .3], [.03, .04, .05, .03, -.035, -.06, -.09, -.3]); black = sstep(-.006, .006, z - edge + w * .018); notch = np.exp(-(((y - .088) / .022)**2 + ((z - .035) / .05)**2)) * sstep(.055, .075, x); c = mix(c, hexc('#17171a'), black * (1 - sstep(.35, .6, notch)))
        sheen = sstep(.3, .9, n[..., 2]) * black; c = mix(c, hexc('#2e2f35'), sheen * .5); th, _ = b.near(p, 'thigh'); return mix(c, hexc('#f0efea'), (1 - sstep(1.05, 1.4, th)) * (z < -.07))
    return b.build('oystercatcher', lambda p, n: paint(p, n) * (.92 + .16 * fbm(p * V(1, .35, 1), 90, 3, 2))[..., None], voxel=.0033, soft=3, relief=down, bump=.5, rough=.55)

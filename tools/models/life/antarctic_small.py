"""Fish, the colossal squid and the animals of the seabed of the Antarctic Peninsula, for issue #343."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from body import Joints
from sculpt import Clay, V, along, blade, cone, finish, fuse, join, orb, push, scales, skin, tube
from sculpted import over
from life.reef_fish import crest, fan, paddle, put, reef_fish, warp
from life.reef_soft import bend

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def flat(p, c): return np.broadcast_to(hexc(c), p.shape)


# --- fish -----------------------------------------------------------------------------------------------
@life('antarctic-toothfish')
def _(name):
    # Dissostichus mawsoni: a very big, heavy fish with a wide head, a mouth that turns up with a lower jaw that sticks out, small eyes, broad fan fins, two fins on its back, and grey-brown skin with darker, broken bars.
    loft = ([(0, .03), (.02, .046), (.06, .062), (.12, .076), (.2, .084), (.3, .082), (.45, .069), (.62, .05), (.78, .033), (.9, .021), (1, .014)], [(0, .012), (.02, .022), (.06, .037), (.12, .056), (.2, .073), (.3, .082), (.45, .077), (.62, .06), (.78, .042), (.9, .031), (1, .029)], [(0, .018), (.02, .029), (.06, .045), (.12, .064), (.2, .078), (.3, .084), (.45, .077), (.62, .057), (.78, .039), (.9, .029), (1, .027)], [(0, .004), (.1, 0), (.3, 0), (1, .002)]); span = (.488, -.4)
    fins = {1: [paddle((.082, .2, -.018), (.62, -.74, -.1), .15, .032, .07, .0045, tip=.5)], 2: [crest(loft, span, .165, .07, [(0, .012), (.2, .042), (.5, .04), (1, .006)], .6, .0042, spines=8, notch=.2), crest(loft, span, .045, -.35, [(0, .012), (.08, .046), (.4, .042), (.85, .034), (1, .012)], .6, .0045)], 3: [crest(loft, span, .01, -.35, [(0, .01), (.1, .036), (.5, .036), (.88, .028), (1, .01)], .6, .0042, True)], 4: [fan(-.375, .001, .027, -.5, .066, .0065, .12)], 8: [paddle((.036, .245, -.062), (.5, -.72, -.4), .085, .018, .034, .004, (0, 1, 0), .4)]}
    def colour(s):
        y, p = s.y, s.p; n = fbm(s.sym, 9, 2, 4); c = mix(flat(p, '#a39a8e'), hexc('#6d655d'), sstep(-.6, .5, s.up + .9 * (n - .5))); bar = sstep(.5, .68, .5 + .5 * np.sin(y * 42 + 5 * (fbm(s.sym, 6, 5) - .5)) * (.5 + .9 * fbm(s.sym, 14, 7))); c = over(c, '#46403c', .6 * bar * sstep(-.5, .2, s.up)); c = over(c, '#3a3532', .4 * sstep(.55, .7, fbm(p, 26, 3))); c = over(c, '#c6beb2', .5 * sstep(-.55, -.95, s.up)); c = over(c, '#c9c1b4', .4 * s.body * sstep(.22, .14, cells(s.sym, 48, 8)) * sstep(.5, .6, fbm(p, 9, 12))); c = over(c, '#8f857b', .5 * s.head * sstep(.45, .6, fbm(warp(p, 22, .02), 30, 14)))
        line = np.abs(s.z - np.interp(y, [-.4, 0, .2], [.004, .022, .03])); c = over(c, '#3b3532', .5 * s.body * sstep(.0026, .001, line) * sstep(.22, .2, y)); f = mix(flat(p, '#4a423e'), hexc('#83786e'), s.ray); f = over(f, '#332d2b', .6 * sstep(.45, .6, fbm(p, 24, 9))); s.iris = '#a9a48c'; return put(c, f, sum(s.fin(i) for i in (1, 2, 3, 4, 8)) * sstep(0, .08, s.k.v + s.k.u * (s.fin(2) + s.fin(3))))
    def teeth(body): return [cone(6, (sg * x, y, z), (sg * x * .97, y + .001, z + d), .0015, nu=6, nv=4) for sg in (1, -1) for x, y, z, d in ((.008, .497, -.004, .0062), (.017, .492, -.005, .0062), (.026, .482, -.007, .0058), (.034, .468, -.0095, .005))]
    return reef_fish(name, loft, span, fins, (.395, .034, .0125), [(.505, -.003), (.485, -.006), (.455, -.012), (.425, -.021), (.412, -.026)], colour, ((.088, .2, -.018), (0, .12, 1)), scale=.0095, lumps=[((0, .478, -.018), (.04, .036, .014), .012, {}), ((.03, .4, .042), (.018, .026, .012), .012, dict(mirror=True)), ((.06, .31, -.022), (.022, .05, .04), .02, dict(mirror=True))], power=2.15, rays={1: 24, 2: 30, 3: 24, 4: 16, 8: 6}, gill=[(.27, .066), (.235, .03), (.222, -.02), (.25, -.062), (.3, -.085)], along=(2, 3), voxel=.0018, face=(.1, .06), extra=teeth)


@life('emerald-rockcod')
def _(name):
    # Trematomus bernacchii: a small bottom fish with a big blunt head, high eyes, wide fan fins that it props itself on, and a pink-brown body with darker saddles and bars.
    loft = ([(0, .026), (.02, .044), (.06, .066), (.12, .085), (.19, .094), (.28, .09), (.42, .071), (.58, .049), (.74, .031), (.88, .019), (1, .013)], [(0, .012), (.02, .028), (.06, .052), (.12, .078), (.19, .096), (.28, .103), (.42, .09), (.58, .067), (.74, .047), (.88, .036), (1, .034)], [(0, .02), (.02, .034), (.06, .053), (.12, .071), (.19, .082), (.28, .086), (.42, .078), (.58, .06), (.74, .043), (.88, .034), (1, .032)], [(0, -.022), (.08, -.014), (.2, -.002), (.35, 0), (1, .004)]); span = (.49, -.36)
    fins = {1: [paddle((.086, .2, -.03), (.66, -.72, -.14), .19, .036, .085, .0046, tip=.5)], 2: [crest(loft, span, .2, .11, [(0, .012), (.25, .062), (.55, .054), (1, .008)], .5, .0042, spines=5, notch=.3), crest(loft, span, .09, -.31, [(0, .016), (.1, .066), (.45, .062), (.85, .05), (1, .018)], .5, .0044, spines=30, notch=.06)], 3: [crest(loft, span, .03, -.31, [(0, .014), (.12, .05), (.5, .052), (.88, .042), (1, .016)], .5, .0042, True, spines=26, notch=.1)], 4: [fan(-.335, .003, .031, -.5, .072, .007, .45)], 8: [paddle((.034, .26, -.07), (.5, -.68, -.5), .125, .017, .03, .0044, (0, 1, 0), .3)]}
    def colour(s):
        y, p = s.y, s.p; n = fbm(s.sym, 9, 2, 4); c = mix(flat(p, '#dcc6b2'), hexc('#a5806c'), sstep(-.6, .7, s.up + .8 * (n - .5))); saddle = sstep(.3, .7, .5 + .5 * np.sin(y * 47 + 1.2 + 3.5 * (fbm(s.sym, 8, 5) - .5))) * sstep(-.55, .15, s.up + .5 * (fbm(s.sym, 16, 7) - .5)); c = over(c, '#4b3129', .82 * saddle * sstep(.36, .3, y)); c = over(c, '#6a463a', .5 * sstep(.52, .66, fbm(warp(s.sym, 20, .02), 24, 3)) * sstep(-.5, .2, s.up)); c = over(c, '#f2e6d6', .6 * sstep(-.45, -.9, s.up)); c = over(c, '#3d2822', .55 * s.head * s.body * sstep(.5, .62, fbm(warp(s.sym, 24, .02), 28, 14)) * sstep(-.4, .2, s.up)); c = over(c, '#f0dfce', .3 * s.body * (1 - s.head) * sstep(.8, 1, s.edge))
        f = mix(flat(p, '#c9aa94'), hexc('#8a6353'), s.ray); band = sstep(.5, .68, .5 + .5 * np.sin(s.k.v * 24) ) * (s.fin(1) + s.fin(4) + s.fin(8)) + sstep(.5, .7, .5 + .5 * np.sin(y * 60 + 6 * s.k.u)) * (s.fin(2) + s.fin(3)); f = over(f, '#4a2f27', .7 * band); s.iris = '#b08a4a'; return put(c, f, sum(s.fin(i) for i in (1, 2, 3, 4, 8)) * sstep(0, .08, s.k.v + s.k.u * (s.fin(2) + s.fin(3))))
    return reef_fish(name, loft, span, fins, (.378, .05, .0215), [(.505, -.024), (.485, -.029), (.455, -.038), (.425, -.05), (.412, -.056)], colour, ((.092, .2, -.03), (0, .12, 1)), scale=.0125, lumps=[((0, .476, -.04), (.038, .034, .014), .012, {}), ((.04, .376, .062), (.024, .034, .02), .014, dict(mirror=True)), ((.064, .3, -.03), (.024, .05, .042), .02, dict(mirror=True))], power=2.1, rays={1: 22, 2: 34, 3: 28, 4: 15, 8: 6}, gill=[(.262, .07), (.228, .03), (.212, -.025), (.24, -.07), (.295, -.095)], along=(2, 3), voxel=.0019, face=(.13, .09))


# --- the colossal squid ---------------------------------------------------------------------------------
@life('colossal-squid')
def _(name):
    # Mesonychoteuthis hamiltoni: a heavy, wide body with a broad round fin at the end, short thick arms and two long arms with hooks, the largest eyes of any animal, and deep red skin.
    W = [(0, .004), (.05, .018), (.12, .036), (.25, .062), (.42, .085), (.6, .096), (.78, .095), (.92, .084), (1, .072)]; span = (.49, -.02); S_ = lambda y: np.clip((span[0] - y) / (span[0] - span[1]), 0, 1); m = Clay((-.12, -.5, -.12), (.12, .51, .12), .002); m.loft(span, W, [(a, b * .95) for a, b in W], [(a, b * .98) for a, b in W], [(0, .006), (.5, 0), (1, 0)], 2.)
    m.ball((0, -.06, 0), (.062, .06, .054), .016); m.ball((.048, -.068, .004), (.034, .038, .037), .014, mirror=True); m.limb([(0, .0, -.066), (0, -.06, -.074), (0, -.098, -.07)], [.034, .027, .02], .014); arms = []; hooks = []
    for sg in (1, -1):
        for i, (x, z, l, r, w) in enumerate(((.017, .032, .2, .0165, .5), (.04, .016, .24, .0185, .9), (.044, -.014, .26, .0195, 1.1), (.022, -.036, .235, .0185, .7))):
            P = bend([(sg * x, -.095, z), (sg * x * 1.45, -.095 - l * .35, z * 1.6), (sg * x * 1.8 * w, -.095 - l * .72, z * 2. - .004 * i), (sg * (x * 1.5 * w + .012 * i), -.095 - l, z * 1.5 - .016 * i)], 30); m.rope(1, P, r * np.linspace(1, 0, 30)**.8 + .0022, .012); arms.append(P); hooks.append((P, r, sg))
        P = bend([(sg * .034, -.1, -.006), (sg * .05, -.24, -.03), (sg * .036, -.38, -.045), (sg * .052, -.49, -.04)], 40); m.rope(1, P, np.interp(np.linspace(0, 1, 40), [0, .5, .76, .84, .95, 1], [.0095, .0075, .0078, .0135, .0095, .002]), .008); arms.append(P)
    body = m.mesh(name); ys = np.linspace(.495, .13, 14); out = lambda y: .215 * math.sin(PI * min(1, max(0, (.505 - y) / .385))**.72)**.8; fins = [(float((ys[0] - y) / (ys[0] - ys[-1])), V(float(curve(W, S_(np.array([y])))[0]) * .7, y, .004), V(max(float(curve(W, S_(np.array([y])))[0]), out(y)) + .004, y - .004, .004), .0085 - .003 * abs(i / 6.5 - 1)) for i, y in enumerate(ys)]
    fuse(body, blade('fin', 2.25, fins, mirror=True, tip=.03, nu=44, nv=60, sharp=.45, ripple=lambda c, v: .012 * np.sin(v * 11) * sstep(.3, 1, c)), .01, 10); push(body, lambda p, n, o: .0024 * (fbm(p, 24, 3, 3) - .5)); bits = [body]; EYE = V(.072, -.07, .006)
    for sg in (1, -1): bits.append(orb(5, EYE * [sg, 1, 1], (.014, .0275, .0275), turn=sg * -4))
    for P, r, sg in hooks:  # two rows of hooks along the middle of each arm
        for j in range(8, 20, 2): d = P[j + 1] - P[j - 1]; d /= np.linalg.norm(d); inn = V(-P[j][0], 0, -P[j][2]); inn -= d * (inn @ d); inn /= np.linalg.norm(inn) + 1e-9; a = P[j] + inn * r * (1 - j / 30)**.8 * .8; bits.append(cone(6, a, a + inn * .0075 + d * .004, .0019, bend=d * .003, nu=5, nv=4))
    for sg in (1, -1):
        P = arms[4 if sg > 0 else 9]
        for j in range(31, 38):
            for t in (-.004, .004): d = P[min(j + 1, 39)] - P[j - 1]; d /= np.linalg.norm(d); a = P[j] + V(t, 0, .008); bits.append(cone(6, a, a + V(0, 0, .009) + d * .004, .0019, bend=d * .004, nu=5, nv=4))
    def paint(k):
        p, n = k.p, k.n; x, y, z = p.T; c = mix(flat(p, '#a8432f'), hexc('#7a2620'), sstep(-.5, .7, n[:, 2] + 1.1 * (fbm(p, 7, 2) - .5))); c = over(c, '#d08a72', .45 * sstep(.52, .7, fbm(p * [1, .5, 1], 10, 12))); c = over(c, '#4e1513', .6 * sstep(.26, .14, cells(p, 82, 5))); c = over(c, '#c96a50', .35 * sstep(.24, .14, cells(p, 50, 9))); f = mix(flat(p, '#9a3a2c'), hexc('#c77a62'), sstep(.3, 1, k.u)); f = over(f, '#5c1c18', .5 * sstep(.25, .15, cells(p, 76, 15))); c = put(c, f, k.of(2.25) * sstep(0, .2, k.u)); inner = k.of(1) * sstep(-.1, -.7, (n * np.stack([x, 0 * x, z + .004], 1) / np.maximum(np.hypot(x, z), .01)[:, None]).sum(1)); c = over(c, '#e0a890', .7 * inner); cup = sstep(.3, .18, cells(p, 105, 21)); c = over(c, '#f2d2c0', .7 * inner * cup)
        e = np.linalg.norm(p[:, 1:] - EYE[1:], axis=1) + (np.abs(x) < .045) * 1.; c = over(c, '#3b1210', .8 * sstep(.034, .029, e) * (k.part < 4)); eyes = k.of(5); r = np.hypot(y - EYE[1], z - EYE[2]) / .0275; ec = mix(flat(p, '#9fb4b8'), hexc('#4b6a74'), sstep(.5, .9, r)); ec = over(ec, '#dfeaea', .5 * sstep(.1, .03, np.abs(r - .62))); ec = over(ec, '#04060a', sstep(.56, .5, r)); ec = over(ec, '#1a1214', sstep(.9, .97, r)); c = put(c, ec, eyes); c = over(c, '#e8cfa0', k.of(6)); return c, .0007 * fbm(p, 80, 3) * (1 - eyes), (.3 + .1 * fbm(p, 24, 7)) * (1 - eyes) + .05 * eyes
    return finish(name, join(bits), paint, .35, .5, thin=(6,), detail=lambda p: np.maximum(.6 * ((p[:, 1] < .0) & (p[:, 1] > -.14)), .35 * ((p[:, 1] < -.12) | (np.abs(p[:, 0]) > .1))))


# --- animals of the seabed ------------------------------------------------------------------------------
@life('giant-sea-spider', 'x')
def _(name):
    # Colossendeis: eight very long thin legs on a body so small that parts of its gut are in the legs, a long snout like a tube, and pairs of thin feelers. All of it is orange.
    m = Clay((-.52, -.5, -.13), (.52, .5, .14), .0028); m.limb([(0, .06, .062), (0, 0, .066), (0, -.065, .06)], [.019, .021, .017], .006); m.limb([(0, .055, .06), (0, .11, .05), (0, .17, .034), (0, .2, .024)], [.014, .0185, .026, .014], .006); m.limb([(0, -.065, .062), (0, -.1, .07)], [.0095, .006], .005); m.ball((0, .045, .084), (.008, .008, .009), .004); legs = []
    for i, (w, y) in enumerate(((34, .045), (73, .016), (110, -.016), (148, -.045))):
        for sg in (1, -1):
            a = math.radians(w + (4 if sg > 0 else -3) * (1 if i % 2 else -1)); d = V(math.sin(a) * sg, math.cos(a), 0); q = V(0, y, .062); R = (.47, .5, .49, .47)[i]; h = (.1, .13, .12, .1)[i] * (1.05 if sg > 0 else .92); P = [q + d * .01, q + d * .045, q + d * .085 + [0, 0, .014], q + d * R * .44 + [0, 0, h * .52], q + d * R * .7 + [0, 0, h * .1 - .02], q + d * R * .93 + V(0, 0, -.155), q + d * R * .985 + V(0, 0, -.178)]; r = [.0165, .0125, .0105, .0092, .0078, .0058, .002]; legs.append((P, sg, i, d)); [m.limb([u, v], [a_, b_], .004) for u, v, a_, b_ in zip(P, P[1:], r, r[1:])]; [m.ball(v, e * 1.28, .003) for v, e in zip(P[1:-1], r[1:-1])]
    for sg in (1, -1): m.limb([(sg * .012, .055, .058), (sg * .05, .1, .09), (sg * .055, .155, .07), (sg * .04, .19, .02), (sg * .036, .2, -.01)], [.0072, .0058, .0052, .0046, .003], .004); m.limb([(sg * .011, .045, .05), (sg * .04, .07, .01), (sg * .034, .11, -.03), (sg * .03, .13, -.05)], [.006, .005, .0044, .0026], .004)
    body = m.mesh(name, 1)
    def paint(k):
        p = k.p; d = np.full(len(p), 9.); t = np.zeros(len(p))
        for P, *_ in legs: a, b = along(p, P); on = a < d; d[on] = a[on]; t[on] = b[on]
        leg = d < .02; c = mix(flat(p, '#d9651c'), hexc('#f08a30'), fbm(p, 14, 2)); joint = np.min([np.min([np.linalg.norm(p - v, axis=1) for v in P[1:-1]], 0) for P, *_ in legs], 0); c = over(c, '#f6b964', .6 * sstep(.02, .01, joint)); c = over(c, '#a63d10', .5 * sstep(.5, .66, fbm(p, 22, 7))); c = over(c, '#f7c985', .35 * leg * sstep(.5, .8, np.sin(t * 46) * .5 + .5)); c = over(c, '#7a2a0c', .7 * leg * sstep(.955, .985, t)); c = over(c, '#8f330e', .5 * sstep(.19, .2, p[:, 1])); return c, .0006 * fbm(p, 120, 3) + .0005 * sstep(.3, .15, cells(p, 150, 4)), .46 + .12 * fbm(p, 20, 7)
    J = Joints()
    for P, sg, i, d in legs: n = f'{i}{sg}'; f = PI * ((i + (sg > 0)) % 2) + i * .5; side = V(d[1], -d[0], 0); J.add('hip' + n, P[1], (0, 0, 1), amp=.13, phase=f); J.add('knee' + n, P[3], side, 'hip' + n, amp=.16, phase=f + PI / 2)
    def moves(p):
        out = np.zeros((len(p), 3)); best = np.full(len(p), .024)
        for P, sg, i, d in legs: a, t = along(p, P); on = (a < best) & (t > .05); w = J.weigh(t, [(.05, .12, f'hip{i}{sg}'), (.4, .5, f'knee{i}{sg}')]); out[on] = w[on]; best[on] = a[on]
        return out
    return finish(name, body, paint, rig=(J, moves), detail=lambda p: .5 * (np.hypot(p[:, 0], p[:, 1] - .03) < .12))


@life('antarctic-sun-star', 'x')
def _(name):
    # Labidiaster annulatus: a round disc with about 40 long thin arms, ringed with bands of tiny pincers that catch krill as it holds its arms up into the current.
    g = np.random.default_rng(8); N = 38; m = Clay((-.53, -.53, -.05), (.53, .53, .17), .0036); m.ball((0, 0, .01), (.135, .135, .042), .01); m.ball((0, 0, .05), (.085, .085, .02), .02, cut=False); arms = []
    for i in range(N):
        a = 2 * PI * i / N + g.uniform(-.02, .02); l = g.uniform(.42, .5); sway = g.uniform(-.35, .35); up = g.uniform(.01, .11) * (1 if i % 3 else .15); t = np.linspace(0, 1, 46); an = a + sway * t**2; rr = .115 + (l - .115) * t; curl = np.clip(t - .82, 0, 1)**1.3 * 1.5 * (1 if g.random() < .6 else .2); P = np.stack([np.sin(an) * (rr - curl * .25), np.cos(an) * (rr - curl * .25), .012 + up * t**1.6 + curl * .22], 1); r = .0135 * (1 - .62 * t); r = r * (1 + .17 * np.cos(t * 2 * PI * 15)); m.rope(1, P, r, .005); arms.append(P)
    body = m.mesh(name, 1); tree_p = np.concatenate(arms); who = np.repeat(np.arange(N), 46); at = np.tile(np.linspace(0, 1, 46), N)
    from mathutils.kdtree import KDTree
    kd = KDTree(len(tree_p)); [kd.insert(q, i) for i, q in enumerate(tree_p)]; kd.balance(); seen = {}
    def arm(p):
        key = (len(p), float(np.abs(p[::997]).sum()))
        if key not in seen: f = np.array([(i, d) for _, i, d in (kd.find(q) for q in p.astype(float))]); i = f[:, 0].astype(int); T = np.gradient(tree_p, axis=0)[i]; T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; seen[key] = (who[i], np.clip(at[i] + ((p - tree_p[i]) * T).sum(1) / .36, 0, 1), f[:, 1])
        return seen[key]
    def paint(k):
        p, n = k.p, k.n; w, t, d = arm(p); r = np.hypot(p[:, 0], p[:, 1]); on = (d < .024) * sstep(.1, .125, r); c = mix(flat(p, '#c8542c'), hexc('#e07a44'), fbm(p, 9, 2)); band = .5 + .5 * np.cos(t * 2 * PI * 15); c = over(c, '#f6d3b0', .85 * on * sstep(.45, .85, band)); c = over(c, '#8f3016', .5 * on * sstep(.35, .1, band)); disc = (1 - on); c = over(c, '#f0b48c', .7 * disc * sstep(.32, .16, cells(p, 62, 4))); ring = np.exp(-((r - .095) / .012)**2); c = over(c, '#a83c1c', .5 * disc * ring); c = over(c, '#f3c9a4', .5 * disc * sstep(.03, .012, r)); low = sstep(-.1, -.6, n[:, 2]); c = over(c, '#f0dcc0', .6 * low); return c, .0022 * disc * sstep(.32, .12, cells(p, 62, 4)) + .0016 * on * sstep(.4, .15, cells(p, 130, 6)) * band, .6 + 0 * r
    J = Joints(); G = 8
    for i in range(G): a = 2 * PI * (i + .5) / G; J.add(f's{i}', (math.sin(a) * .13, math.cos(a) * .13, .012), (math.cos(a), -math.sin(a), 0), amp=.07, phase=i * 2.4, bias=.05); J.add(f't{i}', (math.sin(a) * .3, math.cos(a) * .3, .03), (math.cos(a), -math.sin(a), 0), f's{i}', amp=.12, phase=i * 2.4 - .9, bias=.05)
    def moves(p):
        w, t, d = arm(p); out = np.zeros((len(p), 3)); r = np.hypot(p[:, 0], p[:, 1]); s = (w * G // N)
        for i in range(G): on = (s == i) & (r > .1); g_ = J.weigh(t, [(.0, .22, f's{i}'), (.4, .7, f't{i}')]); out[on] = g_[on]
        return out
    return finish(name, body, paint, rig=(J, moves), detail=lambda p: .3 * (np.hypot(p[:, 0], p[:, 1]) > .2))


@life('antarctic-giant-isopod')
def _(name):
    # Glyptonotus antarcticus: a big relative of the woodlouse with a broad ridged shell in plates, a pointed tail, spiny legs, and two pairs of feelers. Brown to grey.
    W = [(0, .05), (.03, .105), (.08, .145), (.16, .175), (.3, .195), (.45, .195), (.56, .18), (.64, .155), (.72, .135), (.82, .098), (.92, .05), (1, .004)]; U = [(0, .025), (.05, .055), (.15, .085), (.35, .102), (.55, .096), (.7, .078), (.85, .05), (1, .006)]; D = [(0, .03), (.1, .045), (.5, .05), (.8, .035), (1, .005)]; y0, y1 = .345, -.47; S_ = lambda y: np.clip((y0 - y) / (y0 - y1), 0, 1); m = Clay((-.47, -.5, -.19), (.47, .51, .15), .0027); m.loft((y0, y1), W, U, D, [(0, -.01), (1, -.02)], 1.85); legs = []
    for i in range(7):
        y = .255 - .068 * i; w = (40, 62, 84, 100, 116, 132, 146)[i]
        for sg in (1, -1):
            a = math.radians(w); d = V(math.sin(a) * sg, math.cos(a), 0); b = V(sg * float(curve(W, S_(np.array([y])))[0]) * .68, y, -.035); L = (.15, .17, .2, .235, .25, .26, .25)[i]; P = [b, b + d * L * .36 + [0, 0, -.005], b + d * L * .68 + [0, 0, -.06], b + d * L * .92 + [0, 0, -.12], b + d * L * 1.02 + [0, 0, -.15]]; r = [.0175, .0148, .012, .0082, .0024]; legs.append((P, sg, i, d)); [m.limb([u, v], [a_, b_], .005) for u, v, a_, b_ in zip(P, P[1:], r, r[1:])]
    for sg in (1, -1): m.limb([(sg * .035, .335, -.005), (sg * .065, .39, .012), (sg * .11, .44, .02)], [.0125, .0105, .0085], .006); m.limb([(sg * .016, .34, .0), (sg * .028, .385, .012), (sg * .04, .415, .014)], [.0085, .007, .004], .005)
    body = m.mesh(name, 2); top = lambda p, n: sstep(-.02, .005, p[:, 2] + .01) * sstep(1.06, .99, np.abs(p[:, 0]) / np.maximum(curve(W, S_(p[:, 1])), 1e-3)); cuts = np.array([.285, .218, .15, .082, .014, -.054, -.122, -.166, -.2, -.232]); arc = lambda p: p[:, 1] + .55 * p[:, 0]**2
    def plates(p): d = arc(p)[:, None] - cuts[None]; i = np.abs(d).argmin(1); return d[np.arange(len(p)), i]
    def shape(p, n, o):
        t = top(p, n); d = plates(p); x = np.abs(p[:, 0]); g_ = -.0035 * np.exp(-(d / .009)**2) + .005 * sstep(.024, .006, -d) * sstep(-.001, -.006, d); ridge = .012 * np.exp(-(x / .009)**2) * sstep(.3, .24, p[:, 1]) + .006 * np.exp(-((x - .085 * np.clip(curve(W, S_(p[:, 1])) / .19, 0, 1)) / .008)**2) * (p[:, 1] > -.2); return t * (g_ + ridge + .006 * (fbm(p, 26, 3, 3) - .5))
    push(body, shape); bits = [body]; g = np.random.default_rng(4)
    for P, sg, i, d in legs:
        for a, b, n_ in ((P[1], P[2], 4), (P[2], P[3], 4)):
            for j in range(n_):
                for s in (-1, 1): q = a + (b - a) * ((j + .6) / n_); side = V(d[1], -d[0], 0) * s; bits.append(cone(6, q + side * .009, q + side * .027 + (b - a) * .1 - [0, 0, .006], .0042, nu=5, nv=4))
    for sg in (1, -1): bits.append(tube(7, [(sg * .11, .44, .02), (sg * .15, .475, .03), (sg * .2, .5, .03), (sg * .25, .495, .015)], [.0062, .0046, .0032, .0012], 6, 26)); bits.append(orb(5, (sg * .088, .315, .035), (.011, .014, .01), turn=sg * 30))
    def paint(k):
        p, n = k.p, k.n; t = top(p, n); c = mix(flat(p, '#7d5532'), hexc('#a8794a'), fbm(p, 12, 2)); d = plates(p); c = over(c, '#3c2616', .75 * t * sstep(.01, .001, d) * (d > -.002)); c = over(c, '#cfa06a', .55 * t * sstep(.012, .002, -d) * (d <= 0)); c = over(c, '#4f351f', .5 * t * sstep(.5, .65, fbm(p, 22, 6))); c = over(c, '#d8ad78', .45 * t * np.exp(-(np.abs(p[:, 0]) / .007)**2)); edge = sstep(.9, 1, np.abs(p[:, 0]) / np.maximum(curve(W, S_(p[:, 1])), 1e-3)); c = over(c, '#c98f4e', .5 * edge); leg = (1 - t) * (k.part < .5); c = over(c, '#c78442', .6 * leg); c = over(c, '#8a4f22', .5 * leg * sstep(.5, .7, fbm(p, 18, 8))); c = over(c, '#e8c590', .9 * k.of(6)); c = over(c, '#b87b42', k.of(7)); c = over(c, '#0e0b09', k.of(5)); return c, -.0042 * t * np.exp(-((d - .001) / .0032)**2) + .0016 * fbm(p, 60, 3) * t + .0016 * t * sstep(.35, .15, cells(p, 55, 4)), (.5 + .1 * fbm(p, 20, 7)) * (1 - k.of(5)) + .1 * k.of(5)
    J = Joints()
    for P, sg, i, d in legs: f = i * .9 + (PI if sg > 0 else 0); n_ = f'{i}{sg}'; J.add('hip' + n_, P[0], (0, 0, 1), amp=sg * .16, phase=f); J.add('lift' + n_, P[1], V(d[1], -d[0], 0), 'hip' + n_, amp=.16, phase=f + PI / 2)
    def moves(p):
        out = np.zeros((len(p), 3)); best = np.full(len(p), .034)
        for P, sg, i, d in legs: a, t = along(p, P); far = np.abs(p[:, 0]) > curve(W, S_(p[:, 1])) * .8; on = (a < best) & ((t > .12) & (far | (p[:, 2] < -.055))); w = J.weigh(t, [(.12, .26, f'hip{i}{sg}'), (.34, .44, f'lift{i}{sg}')]); out[on] = w[on]; best[on] = a[on]
        return out
    return finish(name, join(bits), paint, rig=(J, moves), thin=(7,), detail=lambda p: .4 * (p[:, 1] > .28))


@life('antarctic-scallop', 'x')
def _(name):
    # Adamussium colbecki: two thin, nearly round shells with low ribs, purple-red, with a frill of short tentacles along the gap. It claps its shells to swim.
    bits = []; A, B = 120, 46; an = np.linspace(-PI, PI, A, endpoint=False); q = np.linspace(.03, 1, B)**.8; AA, Q = np.meshgrid(an, q, indexing='ij'); hinge = V(0, -.47, 0)
    rim = .485 * (1 + .006 * np.cos(an * 42)); X0 = np.sin(an) * rim; Y0 = np.cos(an) * rim * .96 ; ear = np.exp(-((np.abs(an) - 2.72) / .2)**2); X0 = X0 * (1 + .9 * ear); Y0 = np.where(np.abs(an) > 2.2, np.maximum(Y0 - .05 * ear, -.47), Y0); foot = V(0, -.44)
    for s in (1, -1):
        x, y = foot[0] + (X0[:, None] - foot[0]) * Q, foot[1] + (Y0[:, None] - foot[1]) * Q; r = np.hypot(x, y) / .485; high = (.085 if s > 0 else .06) * np.sqrt(np.clip(1.04 - r**2.2, 0.0, 1)) * sstep(-.47, -.3, y); fan_ = np.arctan2(x, y + .46); rib = .0042 * np.cos(fan_ * 34) * sstep(.1, .4, Q) + .0018 * np.cos(Q * 60) * Q; gap = .034 * (y + .47); z = s * (gap + high + rib * (1 if s > 0 else .8) + .006); P = np.stack([x, y, z], -1); N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; N = N * np.sign(N[..., 2:3] * s + 1e-9); n_ = A * B; co = np.concatenate([P.reshape(-1, 3), (P - N * .007).reshape(-1, 3)]); i = lambda a, b: (a % A) * B + b; F = [(i(a, b), i(a + 1, b), i(a + 1, b + 1), i(a, b + 1)) for a in range(A) for b in range(B - 1)] + [tuple(v + n_ for v in (i(a, b), i(a, b + 1), i(a + 1, b + 1), i(a + 1, b))) for a in range(A) for b in range(B - 1)] + [(i(a, B - 1), i(a + 1, B - 1), i(a + 1, B - 1) + n_, i(a, B - 1) + n_) for a in range(A)]
        from sculpt import solid
        bits.append(solid('shell', 6 if s > 0 else 7, co, F, np.tile(Q.ravel(), 2), np.concatenate([np.zeros(n_), np.ones(n_)])))
    g = np.random.default_rng(5); flesh = orb(8, (0, -.03, 0), (.415, .405, .017), 48, 14); hinge_ = orb(6, (0, -.445, 0), (.05, .022, .014), 16, 8); bits += [flesh, hinge_]
    for s in (1, -1):  # the soft mantle inside each shell, and its tentacles
        t = np.linspace(-2.3, 2.3, 60); R = .435; ring = np.stack([np.sin(t) * R, np.cos(t) * R * .96, s * (.034 * (np.cos(t) * R * .96 + .47) - .004)], 1); bits.append(tube(8, ring[::3], [.0165] * 20, 8, 70))
        for j in range(74): a = -2.2 + 4.4 * (j + .5) / 74 + g.normal(0, .01); d = V(math.sin(a), math.cos(a) * .96, 0); b = d * (R + .01) + [0, 0, s * (.034 * (d[1] * R + .47) - .006)]; bits.append(cone(9 if j % 2 else 10, b, b + d * g.uniform(.035, .06) + [0, 0, -s * g.uniform(.0, .018)], .0042, nu=5, nv=5))
    def paint(k):
        p = k.p; x, y = p[:, 0], p[:, 1]; u = k.u; fan_ = np.arctan2(x, y + .46); up = k.of(6); c = mix(flat(p, '#53222a'), hexc('#73393c'), fbm(p, 7, 2)); low = mix(flat(p, '#c79a94'), hexc('#dcc0b4'), fbm(p, 7, 5)); c = put(c, low, k.of(7)); c = over(c, '#8f5a58', .45 * sstep(.2, .9, np.cos(fan_ * 34))); c = over(c, '#5c2733', .45 * sstep(.6, .95, np.cos(u * 44 + 2 * fbm(p, 5, 7)))); c = over(c, '#7a6a50', .35 * up * sstep(.52, .66, fbm(p, 12, 9))); c = over(c, '#efe0d6', .9 * sstep(.5, .6, k.v) * (up + k.of(7))); c = over(c, '#e9d8cf', .5 * sstep(.975, .995, u)); c = put(c, mix(flat(p, '#8f6a55'), hexc('#c9a58a'), fbm(p, 40, 3)), k.of(8)); c = put(c, mix(flat(p, '#d9c0a8'), hexc('#f4ead9'), u), k.of(9) + k.of(10)); c = over(c, '#1c2a3a', .9 * k.of(8) * sstep(.3, .15, cells(p, 34, 4))); return c, .0009 * fbm(p, 60, 3) * (up + k.of(7)), .45 + .15 * fbm(p, 20, 7)
    J = Joints(); J.add('lid', hinge, (1, 0, 0), amp=.055, bias=-.01, freq=.25, rest=.0); J.add('base', hinge, (1, 0, 0), amp=.0)
    def moves(p): out = np.zeros((len(p), 3)); on = p[:, 2] > .0; out[on] = [0, J.at('lid'), 1]; return out
    return finish(name, join(bits), paint, .5, .5, thin=(10,), rig=(J, moves))

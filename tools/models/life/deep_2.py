"""Supporting Life for issue #345. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
import bpy
import lib
from lib import Grown, curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, eye, fan, moves

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


V = lambda *a: np.array(a, float)
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def flow(path, many=8):
    """A smooth line through every point of a path."""
    P = np.array(path, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); t = np.linspace(0, 1, many, endpoint=False)[:, None]
    return np.concatenate([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3) for a, b, c, d in zip(P, P[1:], P[2:], P[3:])] + [P[-2:-1]])


def far(b, less):
    """Makes the far copy from every few rows of each hard part, because a bell with a cut rim falls apart when it is trimmed that much. less(i, nu, nv): the rows to keep, or None."""
    trim = b.trim
    def cut(ob, faces):
        if faces > 2000: return trim(ob, faces)
        at, f, F, N, o = [], [], [], [], 0
        for i, part in enumerate(b.hard.parts):
            P = part['P']; keep = less(i, *P.shape[:2])
            if keep is None: continue
            I, J = keep; Q = P[np.ix_(I, J)]; a, c = len(I), len(J); f += [(o + x * c + y, o + x * c + y + 1, o + x * c + c + y + 1, o + x * c + c + y) for x in range(a - 1) for y in range(c - 1)]; o += a * c; at.append(Q.reshape(-1, 3))
            U, W = np.meshgrid(np.array(I) / (P.shape[0] - 1), np.array(J) / (P.shape[1] - 1), indexing='ij'); F.append(np.stack([np.full(U.shape, i + 1.), U, W], -1).reshape(-1, 3))
            N.append(np.broadcast_to([np.linalg.norm(np.diff(Q, axis=0), axis=-1).sum(0).max(), np.linalg.norm(np.diff(Q, axis=1), axis=-1).sum(1).max(), 0], (a * c, 3)))
        me = bpy.data.meshes.new(ob.name); me.from_pydata(np.concatenate(at).tolist(), [], f); ob.data = me
        for k, v in (('field', np.concatenate(F)), ('span', np.concatenate(N)), ('own', np.full((o, 3), -1.))): me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(v, np.float32).ravel())
    b.trim = cut


def held(P, w):
    """Joints that are known at the points P of a part, for any other points on it: each takes those of the nearest one."""
    P = np.asarray(P, np.float32).reshape(-1, 3); w = np.asarray(w)
    return lambda p: w if len(p) == len(P) and np.allclose(p, P, atol=1e-5) else w[np.concatenate([((q[:, None] - P[None])**2).sum(-1).argmin(1) for q in np.array_split(np.asarray(p, np.float32), max(1, len(p) // 400))])]


def limb(b, path, r, paint, ramp=None, nu=8, nv=24, share=.01, flat=1., bump=None):
    """A thin tube whose joints take over by the distance along it: [(t0, t1, joint), ...]."""
    if len(path) > 3: path = flow(path)
    b.hard.tube(path, r, paint, nu=nu, nv=nv, share=share, flat=flat); part = b.hard.parts[-1]; part['bump'] = bump
    k = np.linspace(0, 1, len(path)); t = np.linspace(0, 1, nv); C = np.stack([curve(list(zip(k, np.array(path, float)[:, i])), t) for i in range(3)], -1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; x = np.cross(T[0], [0, 0, 1.]); x = x if np.linalg.norm(x) > .2 else np.cross(T[0], [1., 0, 0]); X = []
    for d in T: x = x - d * (x @ d); x = x / np.linalg.norm(x); X.append(x)  # its cross-section never turns, so an arm that hangs straight down has no pinch
    X = np.array(X); R = curve(r, t) if isinstance(r, list) else np.linspace(r, r * .15, nv); a = np.linspace(0, 2 * PI, nu)[:, None, None]; part['P'] = C + (np.cos(a) * X + np.sin(a) * np.cross(X, T) * flat) * R[:, None]
    if ramp: t = np.tile(np.linspace(0, 1, nv), nu); part['move'] = lambda p: held(part['P'], b.joints.weigh(t, ramp))(p)


def seen(p, n, line, r, many=26, sides=(0, 1, 2)):
    """An organ inside clear skin, painted on the sides, the back and the front where it shows if you look straight in. 1 is at its edge. line: its middle, r: its thickness along it."""
    k = np.linspace(0, 1, len(line)); t = np.linspace(0, 1, many); L = np.stack([curve(list(zip(k, np.array(line, float)[:, i])), t) if len(line) > 2 else np.interp(t, k, np.array(line, float)[:, i]) for i in range(3)], -1); R = curve(r, t) if isinstance(r, list) else np.full(many, float(r))
    p, way = p.astype(np.float32), np.abs(n); best = np.full(len(p), 99., np.float32)
    for k in sides:
        on = np.flatnonzero(way[:, k] > .45); i, j = [a for a in range(3) if a != k]
        if not len(on): continue
        d = np.full(len(on), 99., np.float32)
        for c, q in zip(L.astype(np.float32), R): d = np.minimum(d, np.hypot(p[on, i] - c[i], p[on, j] - c[j]) / max(q, 1e-4))
        best[on] = np.minimum(best[on], d + 2.5 * (1 - sstep(.45, .62, way[on, k])))
    return best


def spread(b, P, paint, joints, angles, share=.2, bump=None):
    """A thin sheet P (round, out, 3), bent by joints that stand side by side. angles: where each row lies between them, from 0 to the last."""
    b.hard.add(P, paint, share, bump); part = b.hard.parts[-1]
    if joints:
        k = np.clip(np.asarray(angles, float), 0, len(joints) - 1.0001); i = np.floor(k).astype(int); ids = np.array([b.joints.at(j) for j in joints] + [b.joints.at(joints[-1])]); w = np.stack([ids[i], ids[i + 1], sstep(0, 1, k - i)], -1); w = np.repeat(w[:, None], P.shape[1], 1).reshape(-1, 3); part['move'] = held(P, w)


# --- squid and octopus ----------------------------------------------------------------------------------
@life('cock-eyed-squid')
def _():
    # Histioteuthis reversa: its left eye is twice as large as the right one and looks up, a strawberry skin with rows of light organs, and small round fins.
    b = Body(); g = np.random.default_rng(4)
    b.loft([(0, .5, .004), (0, .3, .004), (0, .1, 0)], [(0, .008), (.07, .026), (.22, .05), (.5, .073), (.8, .083), (.96, .082), (1, .074)], [(0, .008), (.07, .026), (.22, .052), (.5, .077), (.8, .087), (.96, .086), (1, .078)], tag='mantle', nv=100, nu=48)
    b.loft([(0, .13, 0), (0, .02, 0), (0, -.09, 0), (0, -.15, 0)], [(0, .052), (.3, .066), (.5, .067), (.8, .053), (1, .038)], [(0, .05), (.3, .062), (.5, .062), (.8, .05), (1, .036)], tag='head', nv=60, nu=40)
    b.ball((.052, .025, .022), (.038, .042, .042), tag='head'); b.ball((-.05, .02, -.012), (.022, .026, .026), tag='head')
    b.loft([(0, .04, -.056), (0, .08, -.072), (0, .11, -.082)], [(0, .024), (1, .016)], [(0, .02), (1, .012)], tag='funnel')
    eye(b.hard, (.071, .024, .04), .034, (.72, -.1, .68), '#b9c04c', pupil=.4, white='#4d1518'); eye(b.hard, (-.066, .019, -.016), .0165, (-.85, -.15, -.35), '#2d5f86', pupil=.5, white='#3a1014')
    for i, a in enumerate([24, 70, 114, 158, -24, -70, -114, -158]):
        a = math.radians(a); d = V(math.sin(a), 0, math.cos(a)); L = [.32, .355, .375, .31][i % 4]; side = np.cross(d, [0, 1, 0]); w = g.uniform(.018, .042) * g.choice([-1, 1]); c = V(0, -.095, 0) + d * .033
        path = [c, c + d * .026 + V(0, -L * .3, 0), c + d * .062 + side * w + V(0, -L * .6, 0), c + d * .05 + side * w * 1.7 + V(0, -L * .84, 0), c + d * (.075 + g.uniform(0, .03)) + side * w * 1.2 + V(0, -L, 0)]
        b.loft(path, [(0, .025), (.25, .0215), (.6, .0135), (.85, .0072), (1, .0036)], tag='arm', nv=60, nu=18)
    for sg in (1, -1):
        c = V(sg * .034, -.1, -.022); b.loft([c, c + V(sg * .03, -.12, -.02), c + V(sg * .055, -.25, -.012), c + V(sg * .04, -.34, .004), c + V(sg * .052, -.398, .012)], [(0, .008), (.3, .0058), (.75, .005), (.84, .0092), (.93, .0075), (1, .003)], tag='tentacle', nv=70, nu=14)
        fp = lambda p, u, v: mix(np.broadcast_to(hexc('#a8433f'), p.shape), hexc('#cf9a92'), sstep(.1, .8, v)) * (.86 + .28 * fbm(p, 40))[..., None] * (.9 + .1 * np.abs(np.sin(u * 34)))[..., None]
        b.hard.foil(lambda a: V(sg * (.006 + .034 * a), .497 - .125 * a, .012), (sg, .12, .1), [(0, .03), (.2, .062), (.5, .076), (.8, .058), (1, .012)], [(0, -.012), (1, .012)], fp, .006, na=24, nb=9, share=.05)
    def spots(p):
        """Light organs in even, staggered rows over the mantle and head, and scattered on the arms: how far each point is from the middle of one."""
        a = np.arctan2(p[:, 0], p[:, 2]) / (2 * PI); y = p[:, 1] / .0225 + .35 * (fbm(p, 12) - .5); row = np.floor(y); u = a * 21 + .5 * (row % 2); fu = (u - np.floor(u) - .5); fy = y - row - .5; r = np.hypot(p[:, 0], p[:, 2]) * 2 * PI / 21 / .0225; body = np.hypot(fu * np.maximum(r, .5), fy); return np.where(p[:, 1] > -.09, body, cells(p, 52, 3) * .95)
    def paint(p, n):
        d = spots(p); f = fbm(p, 9, 1); c = mix(np.broadcast_to(hexc('#a8322f'), p.shape), hexc('#6d1720'), sstep(.35, .7, f)); c = mix(c, hexc('#d98577'), sstep(.5, .8, fbm(p, 14, 4)) * .5); c = mix(c, hexc('#c9655a'), sstep(.1, .9, -n[:, 2]) * .35)
        c = mix(c, hexc('#3c0a14'), (1 - sstep(.2, .36, d)) * .85); q = d + .16 * sstep(0, 1, n[:, 1]); c = mix(c, hexc('#f2d9cf'), 1 - sstep(.06, .16, q))
        ax = p * V(1, 0, 1); ax = ax / np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-5); inner = sstep(.25, .65, -(ax * n).sum(1)) * sstep(-.1, -.14, p[:, 1]); k = cells(p, 78, 8); c = mix(c, hexc('#57101c'), inner * .7); c = mix(c, hexc('#e9c3b6'), inner * (1 - sstep(.24, .44, k)))
        t, at = b.near(p, 'tentacle'); on = 1 - sstep(1.1, 1.5, t); c = mix(c, hexc('#d99c90') * (.85 + .3 * fbm(p, 60))[:, None], on * .85); collar = np.exp(-((p[:, 1] - .103) / .006)**2) * (np.hypot(p[:, 0], p[:, 2]) > .062); c = mix(c, hexc('#e8b9ae'), collar * .7)
        tip = sstep(.462, .49, p[:, 1]); c = mix(c, hexc('#d8a49b'), tip * .6); return c 
    glow = lambda p, n: hexc('#8fd0ff') * ((1 - sstep(.07, .14, spots(p))) * (p[:, 1] > -.09) * sstep(.3, -.5, n[:, 2]))[:, None] * .5
    return b.build('cock-eyed-squid', paint, voxel=.0036, soft=3, relief=lambda p, n: (1 - sstep(.1, .4, spots(p))) * .7 + fbm(p, 12, 3) * .15, bump=.42, rough=.32, glow=glow)


@life('glass-squid')
def _():
    # Teuthowenia megalops: a clear balloon with brown spots, huge eyes on a tiny head, short arms, and a long pointed tail between two narrow fins.
    b = Body(); g = np.random.default_rng(7)
    b.loft([(0, .36, .008), (0, .06, -.004), (0, -.235, 0)], [(0, .008), (.1, .02), (.3, .064), (.5, .108), (.72, .138), (.88, .122), (.97, .075), (1, .05)], [(0, .008), (.1, .022), (.3, .068), (.5, .114), (.72, .144), (.88, .126), (.97, .075), (1, .05)], tag='mantle', nv=100, nu=48)
    b.loft([(0, .5, .012), (0, .38, .01), (0, .22, .006)], [(0, .003), (.4, .0065), (1, .012)], tag='tail', nv=40, nu=16)
    b.loft([(0, -.215, 0), (0, -.27, 0), (0, -.315, 0)], [(0, .05), (.5, .036), (1, .026)], [(0, .046), (.5, .034), (1, .025)], tag='head', nv=30)
    for sg in (1, -1):
        b.loft([(sg * .02, -.262, 0), (sg * .052, -.268, .002)], [(0, .02), (1, .02)], tag='head', nv=20); c = V(sg * .072, -.272, .002)
        eye(b.hard, c, .041, (sg * .9, -.42, .06), '#d9a24a', pupil=.4, white='#a8622f'); b.hard.ball(c + V(-sg * .004, .002, -.031), (.022, .027, .014), plain('#e9dfc4', '#c98a45', 60), nu=14, nv=8, share=.02)
        fp = lambda p, u, v: hexc('#b9c9d2') * (.82 + .3 * fbm(p, 50))[..., None] * (.88 + .12 * np.abs(np.sin(u * 60)))[..., None]
        b.hard.foil(lambda a: V(sg * .004, .492 - .275 * a, .012 - .004 * a), (sg, 0, .05), [(0, .002), (.25, .021), (.55, .036), (.8, .034), (1, .004)], [(0, 0), (1, .01)], fp, .0045, na=30, nb=7, share=.06)
    for i, (a, L) in enumerate([(24, .1), (72, .13), (118, .17), (158, .15), (-24, .1), (-72, .13), (-118, .17), (-158, .15)]):
        a = math.radians(a); d = V(math.sin(a), 0, math.cos(a)); c = V(0, -.305, 0) + d * .017; lift = V(0, 0, 1) * L * .3; path = [c, c + d * L * .16 + V(0, -L * .35, 0), c + d * L * .34 + V(0, -L * .72, 0) + lift * .4, c + d * L * .3 + V(0, -L * .98, 0) + lift]
        b.loft(path, [(0, .0105), (.4, .0085), (.8, .005), (1, .0026)], tag='arm', nv=34, nu=14)
        for k in range(7):  # suckers along the inside
            t = .2 + .1 * k; q = np.stack([curve(list(zip(np.linspace(0, 1, 4), np.array(path)[:, j])), np.array([t])) for j in range(3)], -1)[0]; b.hard.ball(q - d * .0085 * (1 - t * .6), .0036 * (1.2 - t * .6), plain('#e6e4dc', '#c9a58a', 90), nu=7, nv=5, share=.003)
    for sg in (1, -1):
        c = V(sg * .012, -.312, -.012); limb(b, [c, c + V(sg * .035, -.075, -.03), c + V(sg * .06, -.13, -.02), c + V(sg * .05, -.186, .01)], [(0, .005), (.7, .0038), (.85, .0075), (1, .002)], plain('#c9d3d8', '#a86a4a', 70, .5), nu=8, nv=26)
    def paint(p, n):
        c = mix(np.broadcast_to(hexc('#647f8f'), p.shape), hexc('#93abb8'), fbm(p, 6, 2)); rim = 1 - np.maximum(np.abs(n[:, 0]), np.abs(n[:, 2])); c = mix(c, hexc('#d3e2e8'), sstep(.12, .3, rim) * .35); c = mix(c, hexc('#4f6878'), sstep(.55, .8, fbm(p * V(1, .3, 1), 30, 4)) * .3)
        gl = seen(p, n, [(.0, .075, .062), (0, .06, .01), (0, .07, -.05)], [(0, .008), (.3, .021), (.65, .023), (1, .007)], 40); c = mix(c, hexc('#d9782f'), 1 - sstep(.8, 1.15, gl)); c = mix(c, hexc('#f3cf8f'), (1 - sstep(.3, .6, gl)) * .8)
        pen = np.exp(-(p[:, 0] / .004)**2) * sstep(.2, .6, n[:, 2]); c = mix(c, hexc('#eef3f3'), pen * .7)
        k = cells(p * V(1, 1.35, 1), 34, 5); on = (p[:, 1] > -.23) & (p[:, 1] < .3); size = .13 + .16 * noise(p, 9, 3); c = mix(c, hexc('#7a3a1e'), (1 - sstep(size * .8, size, k)) * on); c = mix(c, hexc('#b8642e'), (1 - sstep(.05, .14, k)) * on * .8)
        h, _ = b.near(p, 'arm'); o = 1 - sstep(1.1, 1.6, h); c = mix(c, hexc('#c98f6a'), o * (1 - sstep(.18, .3, cells(p, 70, 2))) * .8); hd, _ = b.near(p, 'head'); c = mix(c, hexc('#a8603a'), (1 - sstep(1.05, 1.3, hd)) * sstep(.45, .6, fbm(p, 45, 6)) * .7); return c
    return b.build('glass-squid', paint, voxel=.0036, relief=lambda p, n: fbm(p * V(1, .5, 1), 26, 3) * .6, bump=.4, rough=.14)


@life('bigfin-squid')
def _():
    # Magnapinna: fins as broad as its mantle is long, and ten arms and tentacles that stick out, bend at an elbow and end in very long threads.
    b = Body(); g = np.random.default_rng(12)
    b.loft([(0, .492, .002), (0, .44, 0), (0, .392, 0)], [(0, .004), (.15, .011), (.5, .02), (.85, .021), (1, .017)], tag='mantle', nv=70, nu=36)
    b.loft([(0, .4, 0), (0, .372, 0), (0, .345, 0)], [(0, .013), (.45, .0155), (1, .0085)], [(0, .012), (.45, .013), (1, .008)], tag='head', nv=40, nu=30)
    for sg in (1, -1):
        eye(b.hard, (sg * .0128, .373, .001), .0052, (sg, -.1, .1), '#5d6f7a', pupil=.6, white='#2a1a18'); s = str(sg); b.joint('fin' + s, (sg * .0195, .45, .004), (0, 1, 0), amp=.22, phase=0 if sg > 0 else PI); b.joint('tip' + s, (sg * .05, .45, .008), (0, 1, 0), 'fin' + s, amp=.3, phase=-.9 if sg > 0 else PI - .9)
        def fp(p, u, v): c = mix(np.broadcast_to(hexc('#c79d90'), p.shape), hexc('#dccfd0'), sstep(.05, .55, v)); c = mix(c, hexc('#a98a86'), np.exp(-((v - .62) / .16)**2) * .45); return c * (.84 + .3 * fbm(p, 60))[..., None] * (.93 + .07 * np.abs(np.sin(u * 90)))[..., None]
        b.hard.foil(lambda a: V(sg * .007, .498 - .092 * a, .004), (sg, .06, .12), [(0, .03), (.14, .078), (.35, .1), (.6, .103), (.8, .088), (.93, .055), (1, .012)], [(0, -.022), (.4, 0), (1, .02)], fp, .0045, na=34, nb=16, share=.3); moves(b.hard, 1, b.joints, [(.0105, .04, 'fin' + s), (.042, .085, 'tip' + s)], along=(sg, 0, 0), start=(sg * .009, .45, 0))
    pale = lambda p, u, v: mix(np.broadcast_to(hexc('#c9a79c'), p.shape), hexc('#c3ccd6'), sstep(.04, .2, u)) * (.88 + .24 * fbm(p, 90))[..., None]
    for i in range(10):
        a = 2 * PI * (i + .5) / 10 + g.uniform(-.08, .08); d = V(math.sin(a), 0, math.cos(a)); side = np.cross(d, [0, 1, 0]); R = g.uniform(.072, .098); y1 = .345 - g.uniform(.022, .05); c = V(0, .348, 0) + d * .005; e = V(0, y1, 0) + d * R; end = -.2 + (0 if i == 3 else g.uniform(0, .12)); n = 'arm%d' % i
        b.joint(n, c, side, amp=.09, phase=g.uniform(0, 6)); b.joint('elbow%d' % i, e, side, n, amp=.05, phase=g.uniform(0, 6))
        P = [c, c + (e - c) * .5 + V(0, .004, 0), e + d * .001]; w = g.uniform(.01, .024); ph = g.uniform(0, 6); out = g.uniform(.45, 1.15)
        limb(b, P, [(0, .0052), (.5, .0042), (1, .0032)], pale, [(-.1, .0, n), (.86, 1, 'elbow%d' % i)], nu=9, nv=14, share=.02)
        Q = [e] + [e + V(0, (end - y1) * t, 0) + d * (R * (out - 1) * t + w * math.sin(ph + t * 7) * min(1, t * 4)) + side * w * math.cos(ph * 1.7 + t * 6) * min(1, t * 4) for t in (.04, .16, .3, .45, .6, .75, .88, 1)]
        limb(b, Q, [(0, .0032), (.05, .0022), (.4, .0017), (1, .001)], lambda p, u, v: pale(p, u * 0 + 1, v), [(-.2, -.1, 'elbow%d' % i)], nu=6, nv=54, share=.02)
    def paint(p, n):
        c = mix(np.broadcast_to(hexc('#c08a78'), p.shape), hexc('#dcbcb2'), sstep(.3, .7, fbm(p, 40, 2))); c = mix(c, hexc('#8d4f42'), (1 - sstep(.1, .26, cells(p, 190, 4))) * .55); c = mix(c, hexc('#a4543f'), (1 - sstep(.7, 1.3, seen(p, n, [(0, .44, 0), (0, .4, 0)], .008, 10))) * .6); return c
    return b.build('bigfin-squid', paint, voxel=.0016, relief=lambda p, n: fbm(p, 160, 3) * .5, bump=.4, rough=.34, faces=(24000, 6200, 1150))


@life('glass-octopus')
def _():
    # Vitreledonella richardi: clear as glass, with tall narrow eyes that look up, a dark cigar-shaped gland, a deep web, and suckers far apart in one row.
    b = Body(); g = np.random.default_rng(2); top = .16
    b.loft([(0, .5, -.045), (0, .42, -.022), (0, .27, 0), (0, .12, 0)], [(0, .014), (.06, .044), (.22, .076), (.48, .088), (.72, .074), (.88, .068), (1, .05)], [(0, .012), (.06, .04), (.22, .072), (.48, .086), (.72, .072), (.88, .066), (1, .05)], tag='mantle', nv=90, nu=48)
    way = lambda a: V(math.sin(a), 0, math.cos(a)); R = [(0, .056), (.08, .078), (.25, .112), (.48, .132), (.7, .12), (.86, .1), (1, .105)]; end = [.62, .655, .63, .57, .57, .63, .66, .62]
    spot = lambda i, t: way(2 * PI * (i + .5) / 8) * float(curve(R, np.array([t]))[0]) + V(0, top - end[i] * t, -.03 * t * t)
    for i in range(8):
        path = [spot(i, t) + np.cross(way(2 * PI * (i + .5) / 8), [0, 1, 0]) * .018 * math.sin(t * 6 + i * 2) * t for t in np.linspace(0, 1, 9)]; b.loft(path, [(0, .014), (.3, .0118), (.65, .0078), (1, .003)], tag='arm', nv=70, nu=14); d = way(2 * PI * (i + .5) / 8)
        for t in np.linspace(.3, .95, 9): j = t * 8; k = int(min(j, 7)); q = path[k] + (path[k + 1] - path[k]) * (j - k); s = .0112 * (1.1 - .5 * t); b.hard.ball(q - d * (.006 + .008 * (1 - t)), (s, s, s), lambda p, u, v, q=q, d=d: mix(np.broadcast_to(hexc('#dfe9ee'), p.shape), hexc('#8fa6b4'), np.exp(-((np.linalg.norm(p - q + d * .02, axis=-1) - .008) / .002)**2)), nu=9, nv=7, share=.004)
    nu, nv = 129, 26; A = np.linspace(0, 2 * PI, nu); T = np.linspace(0, 1, nv); gap = np.abs(np.cos(A * 4)); E = np.array([np.interp((a / (2 * PI) * 8 - .5) % 8, range(9), end + [end[0]]) for a in A])
    for k, inner in enumerate((0., .0035)):  # the web hangs a little inwards between the arms, and ends in a curve
        reach = .72 - .2 * gap; rows = []
        for t in T: s = t * reach; r = curve(R, s) * (1 - .13 * gap * np.sin(PI * np.clip(t * .9, 0, 1))) - inner; rows.append(np.stack([np.sin(A) * r, top - E * s, np.cos(A) * r - .03 * s * s], -1))
        P = np.stack(rows, 1); web = lambda p, u, v: mix(mix(mix(np.broadcast_to(hexc('#5b7687'), p.shape), hexc('#8aa3b2'), sstep(.3, .75, fbm(p * V(1, .35, 1), 22))), hexc('#c4d6de'), (np.abs(np.sin(u * 2 * PI * 32))**14) * .5), hexc('#c27a35'), (1 - sstep(.13, .2, cells(p, 34, 9))) * .85); b.hard.add(P if not k else P[::-1], web, .5, None, True)
    for sg in (1, -1):
        c = V(sg * .063, .2, .046); b.hard.ball(c + V(-sg * .002, 0, -.022), (.0135, .015, .037), lambda p, u, v: mix(np.broadcast_to(hexc('#7c4d2c'), p.shape), hexc('#d8d4c4'), sstep(.3, .75, fbm(p * V(1, 1, .3), 60))), nu=16, nv=14, share=.03); eye(b.hard, c + V(sg * .002, 0, .008), .0165, (sg * .8, -.15, .55), '#a9b6bd', pupil=.55, white='#6d4426')
    def paint(p, n):
        arm, _ = b.near(p, 'arm'); c = mix(np.broadcast_to(hexc('#5b7687'), p.shape), hexc('#8aa3b2'), sstep(.3, .75, fbm(p * V(1, .4, 1), 16, 3))); c = mix(c, hexc('#a9bdc8'), (1 - sstep(1.05, 1.4, arm)) * .6); c = mix(c, hexc('#d5dccb'), .72 * (1 - sstep(.6, 1.3, seen(p, n, [(0, .375, .035), (0, .39, -.005), (0, .43, -.04)], [(0, .013), (.5, .019), (1, .011)], 16, (0, 2)) + (fbm(p, 60, 8) - .5) * .5)) * .85); c = mix(c, hexc('#dfe9ee'), (1 - sstep(.06, .11, cells(p, 52, 15))) * .7)
        d = seen(p, n, [(0, .355, .056), (0, .34, .01), (0, .35, -.05)], [(0, .013), (.3, .018), (.8, .014), (1, .004)], sides=(0, 2)); c = mix(c, hexc('#7a4a22'), 1 - sstep(.8, 1.1, d)); c = mix(c, hexc('#caa066'), (1 - sstep(.2, .6, d)) * .8)
        k = cells(p, 34, 6); c = mix(c, hexc('#c27a35'), (1 - sstep(.12, .2, k)) * .9); line = np.exp(-(p[:, 0] / .003)**2) * sstep(.3, .7, n[:, 2]) * sstep(.05, .1, p[:, 1]); return mix(c, hexc('#e8f0f2'), line * .5)
    return b.build('glass-octopus', paint, voxel=.0036, relief=lambda p, n: fbm(p * V(1, .5, 1), 24, 3) * .6, bump=.4, rough=.12)


# --- jellies --------------------------------------------------------------------------------------------
def turned(prof, A, wave=None, low=None, off=0.):
    """A bell: prof is [(k, radius, height), ...] from the top (0) to the rim (1). wave(A, k): the radius times this. low(A, k): added height."""
    k = np.linspace(0, 1, 60); r = curve([(a, b) for a, b, _ in prof], k) - off; z = curve([(a, c) for a, _, c in prof], k); rows = []
    for r_, z_, t in zip(r, z, k): R = np.maximum(r_, 0) * (wave(A, t) if wave else 1); rows.append(np.stack([np.sin(A) * R, np.cos(A) * R, z_ + (low(A, t) if low else 0) - off * (1 - t) + 0 * A], -1))
    return np.stack(rows, 1)


@life('helmet-jelly', 'z')
def _():
    # Periphylla periphylla: a tall clear bell over a deep red cone, a groove round it, 16 flaps at the rim and 12 strong tentacles in groups of three.
    b = Body(); g = np.random.default_rng(3); A = np.linspace(0, 2 * PI, 161)
    prof = [(0, .0, .5), (.07, .032, .494), (.2, .08, .45), (.36, .121, .368), (.52, .154, .272), (.6, .162, .226), (.63, .153, .208), (.67, .165, .19), (.8, .181, .118), (.92, .177, .04), (1, .156, -.014)]
    edge = lambda a: np.abs(np.sin(a * 8))**.7; wave = lambda a, k: 1 + .05 * sstep(.64, .72, k) * (edge(a) - .5); low = lambda a, k: .055 * sstep(.8, 1, k) * (1 - edge(a))
    def skin(p, u, v):
        a = u * 16 % 1 - .5; rib = np.abs(a) * 2; f = fbm(p, 12, 2); red = sstep(.1, .4, v + (f - .5) * .14); ray = fbm(np.stack([np.sin(u * 2 * PI) * 3, np.cos(u * 2 * PI) * 3, v * .5], -1), 5, 6); c = mix(np.broadcast_to(hexc('#a894b8'), p.shape), hexc('#86162c'), red * .93); c = mix(c, hexc('#4a0818'), sstep(.42, .62, v) * .55); c = mix(c, hexc('#c98298'), sstep(.52, .72, ray) * .45 * sstep(.06, .2, v)); c = mix(c, hexc('#dccfe4'), (1 - sstep(.1, .17, cells(p, 60, 4))) * (1 - sstep(.3, .55, v)) * .6); c = c * (.8 + .4 * f)[..., None]
        under = sstep(.62, .66, v); d = mix(np.broadcast_to(hexc('#a3303c'), p.shape), hexc('#5f0c1c'), sstep(.35, .7, fbm(p * V(1, 1, .3), 30, 5))); d = mix(d, hexc('#e6c2c6'), sstep(.8, .97, rib) * .8); d = mix(d, hexc('#e9cfd6'), sstep(.88, .99, v) * .75); c = mix(c, d, under); return mix(c, hexc('#f0d9de'), np.exp(-((v - .632) / .008)**2) * .6)
    hills = lambda p, u, v: np.abs((u * 16) % 1 - .5) * -1.4 * sstep(.62, .7, v) + fbm(p, 30, 3) * .5
    P = turned(prof, A, wave, low); b.hard.add(P, skin, 1., hills, True); Q = turned(prof, A, wave, low, .008); b.hard.add(Q[::-1], lambda p, u, v: skin(p, u, v) * V(.62, .4, .45), .4, None, True)
    # The red stomach hangs in the middle, with folded lips.
    a = np.linspace(0, 2 * PI, 49); t = np.linspace(0, 1, 16); b.hard.add(np.stack([np.stack([np.sin(a) * (.12 - .05 * q) * (1 + .22 * q * np.cos(a * 4)), np.cos(a) * (.12 - .05 * q) * (1 + .22 * q * np.cos(a * 4)), .16 - .15 * q + 0 * a], -1) for q in t], 1), plain('#6b0d1d', '#a02a35', 30), .15, None, True)
    for q in range(16):
        if q % 4 == 0: continue  # a sense organ sits here instead of a tentacle
        t = 2 * PI * (q + .0) / 16; d = V(math.sin(t), math.cos(t), 0); s = V(d[1], -d[0], 0); w = g.uniform(-.05, .05); L = g.uniform(.82, 1); c = d * .17 + V(0, 0, .056); far_ = g.uniform(.25, .36)
        path = [c, d * (.205 + .02 * L) + V(0, 0, .06), d * far_ * .9 + s * w * .4 + V(0, 0, -.01), d * far_ + s * w + V(0, 0, -.15), d * far_ * .92 + s * w * 1.8 + V(0, 0, -.13 - .2 * L), d * far_ * (.8 + .4 * g.uniform()) + s * w * .6 + V(0, 0, -.13 - (.37 if q == 1 else .37 * L))]
        limb(b, path, [(0, .0125), (.15, .0095), (.7, .006), (.95, .0052), (1, .002)], lambda p, u, v: mix(np.broadcast_to(hexc('#a83e4c'), p.shape), hexc('#dcb9c0'), sstep(.02, .22, u)) * (.86 + .28 * fbm(p, 70))[..., None], nu=9, nv=34, share=.02)
    b.hard.ball((0, 0, .4965), (.013, .013, .004), plain('#b8a6c6', '#a894b8', 30), nu=12, nv=7, share=.01)
    far(b, lambda i, nu, nv: (list(range(0, 161, 5)), [0, 12, 22, 35, 38, 41, 49, 59]) if i == 0 else None if i in (1, 2) or i > 14 else ([0, 3, 6, 8], [0, 5, 11, 17, 25, nv - 1]))
    return b.build('helmet-jelly', lambda p, n: p * 0 + .3, bump=.9, rough=.24, faces=(24000, 6200, 1150))


@life('crown-jelly', 'x')
def _():
    # Atolla wyvillei: a flat scarlet disc with a deep ring groove like a crown, 22 tentacles from between the flaps of its rim, and one much longer than the rest.
    b = Body(); g = np.random.default_rng(8); n = 22; A = np.linspace(0, 2 * PI, 353) + PI / 44
    prof = [(0, 0, .098), (.12, .07, .096), (.3, .165, .084), (.44, .24, .06), (.5, .262, .036), (.53, .272, .016), (.56, .285, .022), (.62, .32, .034), (.7, .365, .028), (.78, .4, .012), (.86, .435, -.012), (.94, .47, -.042), (1, .49, -.07)]
    pad = lambda a: np.abs(np.cos(a * n / 2)); wave = lambda a, k: 1 - .1 * sstep(.86, 1, k) * (np.abs(np.sin(a * n))**.6 < .45) * 1.; low = lambda a, k: .013 * (sstep(.6, .7, k) * (1 - sstep(.8, .9, k))) * pad(a)**.5 - .03 * sstep(.82, 1, k) * (1 - np.abs(np.sin(a * n))**.5)
    def skin(p, u, v):
        u = u + 1 / 88; k = np.abs(np.sin(u * 2 * PI * n / 2 + PI / 2)); f = fbm(p, 16, 2); c = mix(np.broadcast_to(hexc('#8e1420'), p.shape), hexc('#c22a26'), sstep(.3, .75, f)); c = mix(c, hexc('#3b0716'), (1 - sstep(.18, .4, v + (f - .5) * .12)) * .85); c = mix(c, hexc('#35060f'), np.exp(-((v - .53) / .018)**2) * .8)
        ring = sstep(.56, .6, v) * (1 - sstep(.66, .7, v)); c = mix(c, hexc('#e0604a'), ring * (.35 + .4 * np.abs(np.sin(u * 2 * PI * 90)))); pads = sstep(.68, .71, v) * (1 - sstep(.82, .86, v)); c = mix(c, hexc('#d4502f'), pads * sstep(.45, .7, k) * .85); c = mix(c, hexc('#5a0c17'), pads * (1 - sstep(.2, .45, k)) * .8)
        return mix(c, hexc('#d9767a'), sstep(.88, 1, v) * .7) * (.86 + .28 * fbm(p, 60, 5))[..., None]
    hills = lambda p, u, v: np.abs(np.sin((u + 1 / 88) * PI * n + PI / 2)) * sstep(.62, .7, v) * .9 + fbm(p, 40, 3) * .4 + np.abs(np.sin(u * 2 * PI * 90)) * .25 * sstep(.55, .58, v) * (1 - sstep(.66, .7, v))
    P = turned(prof, A, wave, low); b.hard.add(P, skin, 1., hills, True)
    under = [(0, 0, .0), (.3, .13, .002), (.5, .25, -.012), (.62, .32, .012), (.78, .398, 0), (.86, .433, -.02), (.94, .467, -.048), (1, .488, -.072)]
    def below(p, u, v): c = mix(np.broadcast_to(hexc('#5d0d1b'), p.shape), hexc('#2b0510'), 1 - sstep(.2, .5, v)); return mix(c, hexc('#a02a2e'), sstep(.5, .8, v)) * (.8 + .4 * fbm(p * V(1, 1, .3), 24))[..., None]
    b.hard.add(turned(under, A, wave, low)[::-1], below, .4, None, True)
    a = np.linspace(0, 2 * PI, 41); b.hard.add(np.stack([np.stack([np.sin(a) * r * (1 + w * np.cos(a * 4)), np.cos(a) * r * (1 + w * np.cos(a * 4)), z + 0 * a], -1) for r, z, w in ((.13, .0, 0), (.115, -.03, .05), (.09, -.06, .14), (.085, -.09, .25), (.07, -.11, .4))], 1), plain('#4a0a18', '#8a1a28', 40), .1, None, True)
    red = lambda p, u, v: mix(np.broadcast_to(hexc('#b8332c'), p.shape), hexc('#dd8a7a'), sstep(.3, 1, u)) * (.84 + .3 * fbm(p, 60))[..., None]
    for i in range(n):
        t = 2 * PI * i / n; d = V(math.sin(t), math.cos(t), 0); s = V(d[1], -d[0], 0); c = d * .4 + V(0, 0, -.004); w = g.uniform(-.05, .05)
        if i == 5: path = [c, d * .46 + V(0, 0, -.03), d * .47 + s * .05 + V(0, 0, -.16), d * .36 + s * .1 + V(0, 0, -.3), d * .3 + s * .02 + V(0, 0, -.45), d * .4 - s * .06 + V(0, 0, -.6), d * .33 + V(0, 0, -.76)]; r = [(0, .0115), (.1, .0095), (.7, .007), (1, .002)]
        else: L = g.uniform(.24, .38); q = g.uniform(.8, 1.02); path = [c, d * .455 + V(0, 0, -.02), d * .478 + s * w * .5 + V(0, 0, -.1), d * .47 * q + s * w + V(0, 0, -.1 - L * .45), d * .45 * q + s * w * 1.8 + V(0, 0, -.08 - L)]; r = [(0, .0092), (.15, .0066), (.7, .0045), (1, .0014)]
        limb(b, path, r, red, nu=7, nv=30 if i == 5 else 18, share=.012)
    ring = list(range(0, 353, 8)); far(b, lambda i, nu, nv: (ring, [1, 18, 31, 41, 52, 59]) if i == 0 else (ring[::2], [20, 59]) if i == 1 else None if i == 2 or i > 24 else ([0, 2, 4, 6], [0, 5, 11, nv - 1] if nv < 20 else [0, 5, 10, 14, 18, 23, 29]))
    b.hard.ball((0, 0, .0965), (.012, .012, .002), plain('#4c0a18', '#3b0716', 30), nu=12, nv=7, share=.01)
    return b.build('crown-jelly', lambda p, n: p * 0 + .3, bump=.9, rough=.2, faces=(24500, 6200, 1150))


# --- sea cucumbers and shrimp ---------------------------------------------------------------------------
@life('sea-pig')
def _():
    # Kolga hyalina, one of the sea pig family (Elpidiidae): a glassy body with its yellow gut showing, nine pairs of tube feet it walks on, and a collar of long points behind the mouth.
    b = Body(); b.loft([(0, .4, .0), (0, .2, .012), (0, -.1, .014), (0, -.49, -.012)], [(0, .062), (.06, .085), (.25, .118), (.55, .138), (.8, .122), (.94, .078), (1, .04)], [(0, .05), (.06, .07), (.25, .096), (.55, .108), (.8, .092), (.94, .056), (1, .03)], power=2.3, tag='body', nv=90, nu=48)
    for i in range(9):
        k = i / 8; y = .27 - .73 * k**.92; w = float(curve([(0, .1), (.5, .122), (.8, .1), (1, .055)], np.array([k]))[0]); L = (.118 - .05 * k)
        for sg in (1, -1):
            c = V(sg * w, y, -.05); n = 'foot%d%s' % (i, 'r' if sg > 0 else 'l'); beat = -k * 2 * PI * 1.5 + (0 if sg > 0 else PI)
            # The foot pushes back slowly, then swings forward.
            b.joint(n, c, (1, 0, 0), keys=[.36 * v for v in (1, .72, .44, .16, -.12, -.4, -.68, -.92, -1, -.6, .1, .75)], phase=beat)
            b.loft([c - V(sg * .035, 0, -.01), c + V(sg * L * .5, 0, -.018), c + V(sg * L * .78, -.006, -.06), c + V(sg * L * .82, -.01, -.112 + .0 * k)], [(0, .024 - .006 * k), (.4, .017 - .004 * k), (.8, .0125 - .003 * k), (.93, .0145 - .003 * k), (1, .011 - .002 * k)], move=[(.2, .45, n)], tag='foot', nv=36, nu=16)
    b.joint('collar', (0, .27, .08), (1, 0, 0), amp=.13, bias=.04)
    for x, L, lean in ((.024, .22, .1), (.056, .17, .34), (.085, .1, .7)):
        for sg in (1, -1): c = V(sg * x, .285 - x * .3, .085 - x * .45); d = unit(V(sg * lean, .28, .85)); b.loft([c - d * .03, c + d * L * .4, c + d * L * .75 + V(0, .012, 0), c + d * L + V(0, .035, 0)], [(0, .021), (.3, .0135), (.7, .0085), (1, .003)], move=[(.12, .35, 'collar')], tag='collar', nv=34, nu=14)
    b.loft([(-.07, .27, .07), (-.03, .285, .125), (0, .29, .14), (.03, .285, .125), (.07, .27, .07)], .007, [(0, .02), (.5, .034), (1, .02)], move=[(-2, -1, 'collar')], tag='collar', nv=30, nu=12)
    for i in range(10):  # the tentacles round the mouth, which pick up mud
        t = (i + .5) / 10 * 2 * PI; d = V(math.sin(t), .0, math.cos(t)); c = V(0, .4, -.035) + d * V(.042, 0, .026); e = c + d * V(.032, 0, .012) + V(0, .055, -.024); b.loft([c - V(0, .03, 0), (c + e) / 2 + d * .006, e], [(0, .0125), (.7, .0095), (.85, .015), (1, .011)], tag='mouth', nv=22, nu=14)
    def paint(p, n):
        c = mix(np.broadcast_to(hexc('#728da0'), p.shape), hexc('#a6bcc8'), sstep(.25, .75, fbm(p, 6, 2))); c = mix(c, hexc('#dfe8ec'), sstep(.55, .72, fbm(p, 34, 5)) * .35)
        gut = seen(p, n, [(.01, .3, .01), (.045, .12, .01), (.055, -.1, 0), (.035, -.27, 0), (-.02, -.32, 0), (-.05, -.22, 0), (-.045, -.05, 0), (-.015, .03, .01), (.0, -.12, .01), (.0, -.42, 0)], [(0, .012), (.3, .017), (.7, .019), (1, .009)], 170); body, _ = b.near(p, 'body'); on = 1 - sstep(1.12, 1.35, body); c = mix(c, hexc('#5a5a52'), (1 - sstep(1.1, 1.9, gut)) * .4 * on); c = mix(c, hexc('#c9a94f'), (1 - sstep(.6, 1.15, gut)) * (.5 + .5 * fbm(p, 40, 9)) * on)
        f, at = b.near(p, 'foot'); foot = 1 - sstep(1.1, 1.5, f); c = mix(c, hexc('#dfe6e6'), foot * sstep(.55, .95, at) * .7); m, at = b.near(p, 'mouth'); c = mix(c, hexc('#e6d6c4'), (1 - sstep(1.1, 1.5, m)) * .7); k, at = b.near(p, 'collar'); return mix(c, hexc('#d5e0e6'), (1 - sstep(1.1, 1.5, k)) * .6)
    return b.build('sea-pig', paint, voxel=.0038, relief=lambda p, n: noise(p * V(.4, 1, .4), 120) * .3 + fbm(p, 24, 3) * .5, bump=.45, rough=.16)


@life('swimming-sea-cucumber', 'z')
def _():
    # Enypniastes eximia: it swims upright, and beats a wide webbed veil at the top. A brim of webbed feet is at its lower end, and its gut shows through clear pink-red skin.
    b = Body(); b.loft([(0, .02, .3), (0, .0, .16), (0, -.02, -.1), (0, .0, -.4), (0, .02, -.47)], [(0, .075), (.1, .112), (.3, .142), (.55, .158), (.8, .122), (.94, .07), (1, .035)], [(0, .06), (.1, .1), (.3, .13), (.55, .145), (.8, .108), (.94, .06), (1, .03)], up=(0, 1, 0), tag='body', nv=90, nu=48)
    J = ['veil%d' % i for i in range(5)]; span = 2.35; ways = np.linspace(-span, span, 5)  # measured from straight back
    for n, a in zip(J, ways): d = V(math.sin(a), -math.cos(a), 0); b.joint(n, d * V(.11, .1, 0) + V(0, .0, .24), np.cross([0, 0, 1.], d), amp=.42, bias=-.1)
    ribs = 13; nu, nv = 157, 22; A = np.linspace(-span, span, nu); T = np.linspace(0, 1, nv); f = (np.linspace(0, ribs - 1, nu)); near = np.abs(f - np.round(f)) * 2; L = (.33 - .1 * np.abs(A / span)**2) * (1 - .2 * near**.8 + .05 * (1 - sstep(0, .25, near)))
    def veil(p, u, v):
        r = np.abs((u * (ribs - 1) + .5) % 1 - .5) * 2; c = mix(np.broadcast_to(hexc('#b03a55'), p.shape), hexc('#d9788a'), sstep(.2, .95, v)); c = mix(c, hexc('#741c36'), (1 - sstep(.08, .3, r)) * .75); c = mix(c, hexc('#f0b4ba'), sstep(.93, 1, v) * .5); return c * (.82 + .34 * fbm(p, 26))[..., None]
    veil_up = lambda p, u, v: (1 - sstep(.0, .35, np.abs((u * (ribs - 1) + .5) % 1 - .5) * 2)) * .9 + fbm(p, 40, 3) * .3
    for side in (1, -1):
        rows = []
        for t in T: r = L * t; dx = np.sin(A); dy = -np.cos(A); out = .1 + r * (.62 + .3 * t); thick = side * (.0045 * (1 - t) + .0012 + .0045 * (1 - sstep(0, .3, near)) * (1 - t * .7)); rows.append(np.stack([dx * (out + .012 + thick * .5), dy * (out - .002 + thick * .5), .235 + r * (.78 - .3 * t) - thick * .7 - .05 * np.abs(A / span)**3], -1))
        P = np.stack(rows, 1); spread(b, P if side < 0 else P[::-1], veil if side < 0 else (lambda p, u, v: mix(veil(p, 1 - u, v), hexc('#f0a0ac'), .35)), J, (A if side < 0 else A[::-1]) / span * 2 + 2, .4, veil_up)
    for sg in (1, -1):  # the brims of joined tube feet beside its lower end
        s = str(sg); b.joint('brim' + s, (sg * .1, 0, -.3), (0, 1, 0), amp=.26, phase=1.2 * sg + (0 if sg > 0 else PI), bias=0.); K = np.linspace(0, 1, 81); near2 = np.abs(K * 8 - np.round(K * 8)) * 2; L2 = curve([(0, .03), (.35, .13), (.7, .15), (1, .09)], K) * (1 - .32 * near2**.8)
        def brim(p, u, v): r = np.abs((u * 8 + .5) % 1 - .5) * 2; c = mix(np.broadcast_to(hexc('#a83450'), p.shape), hexc('#e29aa4'), sstep(.3, 1, v)); return mix(c, hexc('#74203a'), (1 - sstep(.1, .35, r)) * .6) * (.84 + .3 * fbm(p, 30))[..., None]
        for side in (1, -1):
            rows = [np.stack([sg * (curve([(0, .13), (.5, .112), (.85, .05), (1, .012)], K) + L2 * t * curve([(0, .95), (.6, .75), (1, .15)], K)), .03 + side * (.004 * (1 - t) + .001) + .03 * t + 0 * K, curve([(0, -.17), (.5, -.35), (.85, -.445), (1, -.46)], K) - L2 * t * curve([(0, .3), (.6, .6), (1, .95)], K)], -1) for t in np.linspace(0, 1, 12)]
            P = np.stack(rows, 1); spread(b, P if side * sg > 0 else P[::-1], brim if side * sg > 0 else (lambda p, u, v, f=brim: f(p, 1 - u, v)), ['brim' + s, 'brim' + s], K * 0, .12)
    m = V(0, .1, .25); f_ = unit(V(0, .8, .6)); x = V(1, 0, 0); y = np.cross(f_, x); b.loft([m - f_ * .06, m, m + f_ * .02], [(0, .07), (.7, .075), (1, .055)], tag='lip', up=(0, 0, 1), nv=24)
    for i in range(20): t = 2 * PI * i / 20; d = x * math.sin(t) + y * math.cos(t); c = m + f_ * .015 + d * .057; b.loft([c - d * .01, c + d * .02 + f_ * .024, c + d * .038 + f_ * .02], [(0, .0085), (.6, .0085), (.85, .0125), (1, .009)], tag='mouth', nv=18, nu=12)
    def paint(p, n):
        fb = fbm(p, 7, 2); c = mix(np.broadcast_to(hexc('#b5405a'), p.shape), hexc('#d8808c'), sstep(.3, .75, fb)); c = mix(c, hexc('#7d1f3a'), sstep(.55, .78, fbm(p * V(1, 1, .25), 40, 4)) * .4); body, _ = b.near(p, 'body'); on = 1 - sstep(1.1, 1.3, body)
        gut = seen(p, n, [(0, .05, .22), (.01, .0, .08), (.045, -.01, -.05), (.06, 0, -.2), (.02, 0, -.3), (-.045, 0, -.24), (-.05, 0, -.1), (-.02, 0, -.06), (0, 0, -.2), (0, 0, -.4)], [(0, .018), (.3, .021), (.7, .024), (1, .012)], 170, (0, 1)); c = mix(c, hexc('#6a1428'), (1 - sstep(1.1, 1.8, gut)) * .5 * on); c = mix(c, hexc('#e2592c'), (1 - sstep(.75, 1.1, gut)) * .9 * on); c = mix(c, hexc('#f2a05c'), (1 - sstep(.15, .5, gut)) * .5 * on)
        q, _ = b.near(p, 'mouth'); c = mix(c, hexc('#8a1c34'), (1 - sstep(1.1, 1.6, q)) * .75); hole = 1 - sstep(.012, .03, np.linalg.norm(p - m - f_ * .03, axis=1)); c = mix(c, hexc('#2c0813'), hole); dots = 1 - sstep(.1, .17, cells(p, 26, 7)); return mix(c, hexc('#f2c4c8'), dots * .6 * on)
    return b.build('swimming-sea-cucumber', paint, voxel=.0042, relief=lambda p, n: noise(p * V(.4, .4, 1), 90) * .25 + fbm(p, 20, 3) * .5, bump=.5, rough=.2)


@life('scarlet-shrimp')
def _():
    # Aristaeopsis edwardsiana: a large scarlet shrimp with a smooth deep shell, a short toothed beak, black eyes, three pairs of thin claws, big paddles and very long feelers.
    b = Body(); D, M, H = hexc('#7a0c12'), hexc('#c21d1b'), hexc('#e0503a')
    b.loft([(0, .37, .012), (0, .2, .004), (0, .0, .006)], [(0, .024), (.12, .042), (.4, .058), (.75, .062), (1, .055)], [(0, .034), (.12, .056), (.4, .08), (.75, .088), (1, .074)], power=2.2, tag='shell', nv=80, nu=40)
    b.loft([(0, .3, .074), (0, .36, .062), (0, .43, .06), (0, .497, .078)], [(0, .007), (.5, .0055), (1, .0014)], [(0, .02), (.35, .015), (.7, .0085), (1, .0014)], tag='beak', nv=50, nu=14)
    for i, y in enumerate((.345, .385, .425)): b.loft([(0, y - .012, .072 - .006 * i), (0, y + .006, .086 - .004 * i), (0, y + .017, .092 - .004 * i)], [(0, .004), (1, .001)], [(0, .008), (1, .001)], tag='beak', nv=12, nu=8)
    back = lambda y: float(curve([(-.36, -.052), (-.28, -.018), (-.18, .008), (-.08, .016), (.03, .008)], np.array([y]))[0]); edges = [.02, -.045, -.108, -.168, -.225, -.278, -.352]
    for i in range(6):  # each plate of the tail slides under the one in front
        y0, y1 = edges[i], edges[i + 1]; k = i / 5; w = .056 - .026 * k; h = .073 - .031 * k; b.loft([(0, y0 + .012, back(y0)), (0, (y0 + y1) / 2, back((y0 + y1) / 2)), (0, y1 - .008, back(y1))], [(0, w * .9), (.6, w * 1.0), (.93, w * 1.02), (1, w * .9)], [(0, h * .9), (.6, h), (.93, h * 1.03), (1, h * .9)], power=2.2, tag='plate', nv=30, nu=36)
        if i > 1: b.loft([(0, y0, back(y0) + h * .97), (0, y1, back(y1) + h * .95), (0, y1 - .014, back(y1) + h * .93)], [(0, .003), (1, .001)], [(0, .003), (.8, .007), (1, .001)], tag='plate', nv=20, nu=10)
    red = lambda p, u, v: mix(np.broadcast_to(M, p.shape), H, sstep(.4, .75, fbm(p, 50))) * (.82 + .3 * fbm(p, 120, 5, 2))[..., None]
    b.hard.tube([(0, -.345, -.05), (0, -.42, -.068), (0, -.485, -.08)], [(0, .0135), (.7, .007), (1, .001)], red, nu=10, nv=14, share=.02, flat=.6)
    blade = lambda p, u, v: mix(np.broadcast_to(M, p.shape), hexc('#8c1016'), sstep(.6, 1, v)) * (.8 + .25 * np.abs(np.sin(u * 28)))[..., None] * (.9 + .2 * fbm(p, 60))[..., None]
    for sg in (1, -1):
        eye(b.hard, (sg * .036, .372, .026), .0155, (sg, .35, .15), '#17100f', pupil=.8, white='#0d0808'); limb(b, [(sg * .012, .352, .022), (sg * .03, .368, .025)], [(0, .008), (1, .01)], red, nu=8, nv=5)
        for a, L in ((.3, .15), (.82, .15)): d = unit(V(sg * math.sin(a), -math.cos(a), -.12)); side = V(d[1], -d[0], .1) * .019; b.hard.foil(lambda t, d=d, side=side: V(sg * .012, -.35, -.052) + side * (t - .5), d, [(0, L * .86), (.35, L), (.8, L * .88), (1, L * .7)], [(0, 0), (1, 0)], blade, .005, na=12, nb=8, share=.04)
        b.hard.foil(lambda t: V(sg * (.018 + .02 * t), .37, .004 - .012 * t), (sg * .22, 1, .02), [(0, .055), (.4, .098), (.8, .082), (1, .04)], [(0, 0), (1, 0)], blade, .005, na=12, nb=8, share=.04)
        limb(b, [(sg * .014, .372, .034), (sg * .022, .41, .032), (sg * .034, .47, .044)], [(0, .0075), (.5, .005), (1, .001)], red, nu=7, nv=12); limb(b, [(sg * .014, .372, .03), (sg * .03, .42, .022), (sg * .05, .468, .02)], [(0, .006), (.5, .004), (1, .001)], red, nu=7, nv=12)
        # The feelers arch out in front and stream far back past the tail.
        limb(b, [(sg * .028, .37, -.006), (sg * .055, .455, .012), (sg * .115, .478, .035), (sg * .19, .38, .045), (sg * .25, .16, .03), (sg * .27, -.1, .012), (sg * .235, -.33, .02), (sg * .2, -.485, .05)], [(0, .0068), (.06, .0036), (.4, .0021), (1, .0009)], red, nu=6, nv=70, share=.02)
        for i in range(6):  # a pair of mouth legs, three pairs with small claws, and two pairs that end in a point
            y = .285 - .047 * i; long = [.2, .19, .22, .26, .25, .25][i]; way = [.75, .62, .45, .22, -.1, -.38][i]; c = V(sg * .03, y, -.062); out = [.02, .035, .045, .06, .07, .07][i]; knee = c + V(sg * out, long * way * .42, -.052); shin = knee + V(sg * out * .35, long * (way * .5 + .08), -.062); foot = shin + V(-sg * .004, long * way * .32, -.03 if i else .0); n = 'leg%d%s' % (i, sg)
            b.joint(n, c, (1, 0, 0), keys=[.2 * v for v in (1, .7, .4, .1, -.2, -.5, -.8, -1, -.5, .2, .8, 1.05)], phase=i * 1.9 + (0 if sg > 0 else PI)); limb(b, [c, (c + knee) / 2 + V(sg * .006, 0, 0), knee, (knee + shin) / 2, shin, foot], [(0, .0088), (.3, .0068), (.5, .0056), (.8, .004), (1, .001 if i in (0, 4, 5) else .003)], red, [(-.2, .1, n)], nu=8, nv=26)
            if i in (1, 2, 3):
                for w in (1, -1): d = unit(foot - shin); limb(b, [foot - d * .003, foot + d * .014 + V(0, 0, w * .0035), foot + d * .03 + V(0, 0, w * .0008)], [(0, .0032), (.5, .0022), (1, .0006)], red, [(-2, -1, n)], nu=6, nv=8)
        for i in range(5):  # the paddles beat one after another
            y = [-.01, -.075, -.136, -.194, -.25][i]; z = back(y) - (.06 - .024 * i / 4); c = V(sg * .032 * (1 - .1 * i), y, z); L = .112 - .008 * i; n = 'paddle%d%s' % (i, sg); b.joint(n, c, (1, 0, 0), amp=.5, bias=-.2, phase=i * .75, rest=-.5); knee = c + V(sg * .006, .006, -L * .42); limb(b, [c + V(0, 0, .012), (c + knee) / 2, knee], [(0, .0105), (.6, .0095), (1, .0065)], red, [(-2, -1, n)], nu=9, nv=8, flat=.7)
            for o, l in ((.012, 1.), (-.006, .72)): b.hard.foil(lambda t, o=o: knee + V(sg * (o + (t - .5) * .003), (t - .5) * .017, .003), unit(V(sg * o * 6, -.42, -1)), [(0, L * .5 * l), (.4, L * .68 * l), (.8, L * .6 * l), (1, L * .4 * l)], [(0, 0), (1, .008)], blade, .0035, na=9, nb=7, share=.02); moves(b.hard, 1, b.joints, n)
    def paint(p, n):
        f = fbm(p, 8, 2); c = mix(np.broadcast_to(M, p.shape), D, sstep(.1, .9, n[:, 2] + (f - .5) * 1.2) * .8); c = mix(c, H, sstep(.56, .75, fbm(p, 18, 6)) * .5 + sstep(.2, .8, -n[:, 2]) * .35)
        for y in edges[1:6]: c = mix(c, hexc('#4a070c'), np.exp(-((p[:, 1] - y + .006) / .0026)**2) * .75); c = mix(c, H, np.exp(-((p[:, 1] - y - .004) / .004)**2) * .4)
        neck = np.exp(-((p[:, 1] - .19 - .9 * (p[:, 2] - .04)) / .004)**2) * sstep(.0, .03, p[:, 2]) * (p[:, 2] < .085); c = mix(c, D * .7, neck * .7); edge = np.exp(-((p[:, 1] - .004) / .003)**2) * (np.abs(p[:, 2]) < .09); c = mix(c, hexc('#4a070c'), edge * .7); return c * (.9 + .2 * fbm(p, 140, 7, 2))[:, None]
    def relief(p, n):
        h = fbm(p, 110, 3) * .35 + fbm(p, 14, 5) * .3
        for y in edges[1:6] + [.0]: h = h - np.exp(-((p[:, 1] - y + .006) / .003)**2) * .9
        return h - np.exp(-((p[:, 1] - .19 - .9 * (p[:, 2] - .04)) / .005)**2) * sstep(0, .03, p[:, 2]) * .6
    return b.build('scarlet-shrimp', paint, voxel=.003, soft=2, relief=relief, bump=.8, rough=.3, faces=(25500, 6400, 1150))


# --- corals and a sea pen -------------------------------------------------------------------------------
@life('bamboo-coral', 'z')
def _():
    # Keratoisis: pale limy pieces with dark, horny joints between them, like bamboo. It branches at the joints, and orange-pink polyps cover the outer branches.
    m = Grown(); g = np.random.default_rng(21); nodes = []; fluffy = []
    def shoot(p, d, r, left, level, turn):
        while left > 0:
            L = (.058 if level == 0 else .05) * g.uniform(.85, 1.15); up = V(0, 0, .16 if level else .05); d = unit(d + up + g.uniform(-1, 1, 3) * .1); e = p + d * L; last = left == 1; thin = r * (.93 if level < 2 else .9)
            m.rod(p, p + d * L * .12, r * .82, r * .82); m.rod(p + d * L * .12, e, r, thin, last); nodes.append((p + d * L * .05, r, d)); start = .02 if level or left < 7 else 2
            if start < 1:
                for q in np.arange(.22, 1, .36):
                    t = g.uniform(0, 2 * PI); s = unit(np.cross(d, [.3, .5, .1])); s = s * math.cos(t) + np.cross(d, s) * math.sin(t); c = p + d * L * q; w = unit(s + d * .6); m.rod(c, c + w * (r + .0065), .0042, .0038); fluffy.append(c + w * (r + .0065))
            p, r, left = e, thin, left - 1
            if level < 3 and left > 1 and (level > 0 or left < 12) and g.uniform() < (1 if level == 0 else .4 if level == 1 else .2):
                for w in ((1, -1) if g.uniform() < .3 else (1 if turn else -1,)): s = unit(V(math.cos(level * .5 + g.uniform(-.5, .5)), math.sin(level * .5 + g.uniform(-.6, .6)) * .6, 0)) * w; shoot(p, unit(d + s * .95), max(r * .78, .0056), max(left - 2, 2) if level else min(left + 1, 9), level + 1, not turn)
                turn = not turn
    shoot(V(0, 0, .0), V(.05, 0, 1), .0145, 14, 0, True)
    for t in range(6): a = t * 2 * PI / 6; m.rod((0, 0, .012), (math.cos(a) * .035, math.sin(a) * .035, -.004), .014, .008)
    top = max(q[0][2] for q in nodes); F = np.array(fluffy, np.float32)
    def paint(p, n, near):
        c = mix(np.broadcast_to(hexc('#e9dfca'), p.shape), hexc('#c9b893'), sstep(.4, .75, fbm(p, 22, 2)) * .6); tissue = sstep(.2, .42, p[:, 2] / top + (fbm(p, 10, 7) - .5) * .3); c = mix(c, hexc('#e8a57e'), tissue * .75); band = np.zeros(len(p), np.float32); q = p.astype(np.float32)
        for o, r, d in nodes: v = q - o.astype(np.float32); al = v @ d.astype(np.float32); band = np.maximum(band, (1 - sstep(.0034, .0052, np.abs(al))) * ((v * v).sum(1) < (r * 1.9 + .004)**2))
        d = np.full(len(p), 9., np.float32)
        for f in F: d = np.minimum(d, ((q - f)**2).sum(1))
        d = np.sqrt(d); c = mix(c, hexc('#f0b488'), (1 - sstep(.005, .009, d)) * .85); c = mix(c, hexc('#c8643f'), (1 - sstep(.0015, .004, d)) * .6); return mix(c, hexc('#33190f'), band * .94) * (.88 + .24 * fbm(p, 22))[:, None] * (.88 + .12 * sstep(-.6, .5, n[:, 2]))[:, None]
    return m.build('bamboo-coral', paint, .0032, 9000, (60, .4), .7, 1024, 1, less=((2600, 512), (1100, 256)))


@life('bubblegum-coral', 'z')
def _():
    # Paragorgia arborea: a thick red-pink tree in the shape of a fan, whose branches end in round swollen knobs, like chewed gum.
    m = Grown(); g = np.random.default_rng(33); ends = []
    def knob(c, r): m.rod(c - V(0, 0, r * .1), c + V(0, 0, r * .1), r, r); ends.append(c)
    def arm(p, a, r, level, lean):
        """a: its angle from upright in the plane of the fan. lean: how far it stands out of that plane."""
        L = [.13, .13, .115, .1, .085, .07, .055][level] * g.uniform(.85, 1.2); bend = g.uniform(-.25, .25); q = p
        for k in range(3):
            w = a + bend * (k - 1); d = unit(V(math.sin(w), lean + g.uniform(-.12, .12), math.cos(w))); e = q + d * L / 3; m.rod(q, e, r * (1 - .06 * k), r * (1 - .06 * (k + 1)))
            if level > 2 and g.uniform() < .6: t = g.uniform(0, 2 * PI); knob(e + V(math.cos(t), math.sin(t) * .8, .3) * r * .9, r * g.uniform(.75, 1.05))
            q = e
        r *= .82
        if level == 6 or (level > 3 and g.uniform() < .12): knob(q, max(r * 1.6, .0165)); return
        s = g.uniform(.34, .5) * (1.15 if level < 2 else 1); arm(q, a * .93 + s, max(r * g.uniform(.8, .95), .0085), level + 1, lean * .6 + g.uniform(-.25, .25)); arm(q, a * .93 - s, max(r * g.uniform(.8, .95), .0085), level + 1, lean * .6 + g.uniform(-.25, .25))
        if level in (1, 2) and g.uniform() < .5: arm(q, a * .8, r * .8, level + 1, g.uniform(-.4, .4))
    m.rod((0, 0, -.01), (0, 0, .07), .06, .04); arm(V(0, 0, .06), .06, .036, 0, 0)
    for t in range(7): a = t * 2 * PI / 7; m.rod((0, 0, .02), (math.cos(a) * .08, math.sin(a) * .07, -.008), .03, .014)
    def paint(p, n, near):
        z = p[:, 2] - p[:, 2].min(); c = mix(np.broadcast_to(hexc('#d9564e'), p.shape), hexc('#b8373c'), sstep(.35, .7, fbm(p, 9, 2))); c = mix(c, hexc('#e9a08c'), (1 - sstep(.02, .22, z)) * .6); q = p.astype(np.float32); d = np.full(len(p), 9., np.float32)
        for e in np.array(ends, np.float32): d = np.minimum(d, ((q - e)**2).sum(1))
        c = mix(c, hexc('#f0837a'), (1 - sstep(.012, .03, np.sqrt(d))) * .75); pores = 1 - sstep(.14, .28, cells(p, 70, 5)); c = mix(c, hexc('#8c1f2b'), pores * .55); return c * (.86 + .28 * fbm(p, 40))[:, None] * (.84 + .16 * sstep(-.6, .5, n[:, 2]))[:, None]
    return m.build('bubblegum-coral', paint, .0058, 9000, (70, .9), .6, 1024, 2, less=((2600, 512), (1000, 256)))


@life('sea-pen', 'z')
def _():
    # Pennatula aculeata: like a red quill pen that stands in the mud. A pale fleshy stalk, and rows of leaves whose edges carry the polyps.
    b = Body(); line = [(0, 0, 0), (0, .004, .2), (0, .0, .42), (0, -.022, .72), (0, -.06, .985)]; at = lambda t: V(*[curve(list(zip(np.array(line)[:, 2], np.array(line)[:, i])), np.array([t]))[0] for i in range(3)])
    b.loft(line, [(0, .014), (.07, .026), (.2, .024), (.36, .0185), (.6, .0165), (.85, .011), (1, .004)], up=(0, 1, 0), tag='stalk', nv=70, nu=22)
    def leaf(p, u, v): c = mix(np.broadcast_to(hexc('#a3302e'), p.shape), hexc('#cf5a48'), sstep(.1, .7, v)); c = mix(c, hexc('#f0b7a0'), sstep(.8, .97, v) * .75); return c * (.76 + .3 * np.abs(np.sin(u * PI * 7)))[..., None] * (.86 + .28 * fbm(p, 50))[..., None]
    n = 21
    for i in range(n):
        k = (i + .3) / n; t = .37 + .6 * k; long = float(curve([(0, .035), (.2, .1), (.45, .148), (.7, .135), (.9, .08), (1, .04)], np.array([k]))[0])
        for sg in (1, -1):
            c = at(t + (.012 if sg > 0 else 0)); d = unit(V(sg * .84, .34, .5 + .35 * k)); w = .034 * (.6 + .5 * math.sin(k * PI)); teeth = [(q, long * (.42 + .58 * math.sin(PI * min(1, .12 + q * .8))) * (1 if j % 2 else .84)) for j, q in enumerate(np.linspace(0, 1, 11))]
            b.hard.foil(lambda a: c + V(sg * .006, -.008 + .02 * a, (a - .5) * w), d, teeth, [(0, 0), (1, 0)], leaf, .0042, na=11, nb=5, share=.02, curl=-.02)
    def paint(p, n):
        z = p[:, 2]; c = mix(np.broadcast_to(hexc('#e8c3a4'), p.shape), hexc('#d98a6a'), sstep(.2, .4, z)); c = mix(c, hexc('#a83a34'), sstep(.36, .46, z + (fbm(p, 20) - .5) * .05) * .85); bumps = (1 - sstep(.2, .34, cells(p, 70, 3))) * sstep(.38, .44, z); return mix(c, hexc('#e79a84'), bumps * .7) * (.88 + .24 * fbm(p, 50))[:, None]
    return b.build('sea-pen', paint, voxel=.004, relief=lambda p, n: noise(p * V(1, 1, .3), 90) * .4 + (1 - np.minimum(cells(p, 70, 3), .5)) * sstep(.38, .44, p[:, 2]), bump=.8, rough=.5, faces=(8800, 2200, 620), sizes=(1024, 512, 128))


# --- landmarks ------------------------------------------------------------------------------------------
def still(ob, inside, rough):
    """Gives part of a landmark a smoother surface, such as brine that lies as still as a mirror."""
    for o in [ob, *lib.lower]:
        a = o.data.materials[0]; m = a.copy(); m.name = a.name + ' brine'; m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = rough
        for l in list(m.node_tree.nodes['Principled BSDF'].inputs['Normal'].links): m.node_tree.links.remove(l)
        o.data.materials.append(m)
        for f in o.data.polygons: f.material_index = int(inside(np.array(f.center), np.array(f.normal)))
    return ob


@life('brine-pool', 'x')
def _():
    # A lake on the seabed: very salty water, too heavy to mix with the sea, lies still and dark in a hollow, with a pale crust of salt and a thick bed of seep mussels round the shore.
    b = Body(); g = np.random.default_rng(6); wob = lambda a: 1 + .1 * np.sin(a * 2 + .8) + .06 * np.sin(a * 3 + 2.4) + .035 * np.sin(a * 5 + 1) + .018 * np.sin(a * 9); shore = lambda a: .325 * wob(a); oval = V(1, .74, 1)
    A = np.linspace(0, 2 * PI, 193)
    def ground(p, u, v):
        f = fbm(p, 9, 2); a = np.arctan2(p[..., 0], p[..., 1] / .74); r = np.hypot(p[..., 0], p[..., 1] / .74) / shore(a); c = mix(np.broadcast_to(hexc('#6f6a5c'), p.shape), hexc('#8d8672'), sstep(.3, .7, f)); c = mix(c, hexc('#4a473e'), sstep(.55, .75, fbm(p, 34, 6)) * .5)
        salt = np.exp(-((r - 1.035 - .05 * (fbm(p, 14, 4) - .5)) / .03)**2); c = mix(c, hexc('#d8d6c6'), salt * .9); c = mix(c, hexc('#c99a4e'), np.exp(-((r - 1.1) / .035)**2) * sstep(.5, .7, fbm(p, 11, 9)) * .7); bed = sstep(1.07, 1.13, r) * (1 - sstep(1.3, 1.42, r + (f - .5) * .3)); k = cells(p * V(1, 1.5, 1), 58, 3); c = mix(c, hexc('#3a2e22'), bed * .75); c = mix(c, hexc('#8a6c42'), bed * (1 - sstep(.18, .4, k)) * .7)
        c = mix(c, hexc('#cfc9b6'), (1 - sstep(.1, .18, cells(p, 46, 12))) * sstep(1.2, 1.4, r) * .6); return c * (.84 + .3 * fbm(p, 70, 3))[..., None]
    prof = [(0, .965, -.012), (.06, 1.0, -.002), (.12, 1.035, .009), (.22, 1.13, .021), (.34, 1.24, .019), (.5, 1.38, .004), (.7, 1.5, -.03), (1, 1.62, -.13)]; T = np.linspace(0, 1, 40); rr = curve([(a, r) for a, r, _ in prof], T); zz = curve([(a, z) for a, _, z in prof], T)
    P = np.stack([np.stack([np.sin(A) * shore(A) * r, np.cos(A) * shore(A) * r * .74, z + .012 * sstep(1.03, 1.2, r) * np.sin(A * 4 + r * 9) * .6 + 0 * A], -1) for r, z in zip(rr, zz)], 1); P[..., 2] += .016 * (fbm(P, 11, 5) - .5) * sstep(1.04, 1.2, rr)[None]; P[-1] = P[0]
    b.hard.add(P, ground, 1., lambda p, u, v: fbm(p, 60, 3) * .8 + (1 - np.minimum(cells(p, 58, 3), .7)) * .5 * sstep(.15, .3, v), True)
    def brine(p, u, v): v = np.hypot(p[..., 0], p[..., 1] / .74) / shore(np.arctan2(p[..., 0], p[..., 1] / .74)); c = mix(np.broadcast_to(hexc('#0a1c24'), p.shape), hexc('#12333a'), sstep(.4, .75, fbm(p * V(1, 2.4, 1), 6, 4))); c = mix(c, hexc('#7f978f'), sstep(.93, 1, v) * .7); return mix(c, hexc('#3f5f60'), sstep(.62, .95, v + (fbm(p, 12, 8) - .5) * .2) * .45)
    a = np.linspace(0, 2 * PI, 721); x, y = np.sin(a) * shore(a) * 1.02, np.cos(a) * shore(a) * .74 * 1.02; cut = np.linspace(y.min(), y.max(), 19)
    for lo, hi in zip(cut, cut[1:]): m = (y >= lo - .004) & (y <= hi + .004); b.hard.add(np.array([[(x[m].min(), lo, 0), (x[m].min(), hi, 0)], [(x[m].max(), lo, 0), (x[m].max(), hi, 0)]], float), brine, .05, lambda p, u, v: 0 * u + .5)  # flat strips, so the picture on them stays true when the model is trimmed
    # Mussels stand on end, packed side by side, and a few empty shells lie further out.
    shell = lambda c: lambda p, u, v: mix(np.broadcast_to(hexc(c), p.shape), hexc('#2c2016'), sstep(.55, .95, u)) * (.8 + .35 * np.abs(np.sin(u * 22)))[..., None] * (.85 + .3 * fbm(p, 90))[..., None]
    for i in range(300):
        dead = i % 7 == 0; a = g.uniform(0, 2 * PI); a = a if dead else a + .35 * math.sin(a * 3); r = g.uniform(1.28, 1.44) if dead else g.uniform(1.06, 1.26); R = float(shore(np.array(a))) * r; j = int(a / (2 * PI) * 192) % 192; z = P[j, int(np.argmin(np.abs(rr - r))), 2]; s = g.uniform(.0088, .0128); d = unit(g.normal(0, 1, 3) * V(1, 1, .3) + V(0, 0, 0 if dead else 1.3)); x = unit(np.cross(d, V(.3, .8, .2))); y = np.cross(d, x)
        k = np.linspace(0, 1, 7); t = np.linspace(0, 2 * PI, 8); w = np.sin(PI * k**.8)**.7; c = V(math.sin(a) * R, math.cos(a) * R * .74, z + (.004 if dead else .006)); Q = c + ((k - .4) * 2.1 * s)[None, :, None] * d + (np.sin(t)[:, None] * w * s * .55)[..., None] * x + (np.cos(t)[:, None] * w * s * .34)[..., None] * y; b.hard.add(Q, shell('#d9cfb8' if dead else ['#a07c48', '#8a6236', '#6e4c2c', '#b8986a'][i % 4]), .004, None, True)
    for i in range(9):  # crusts of rock that stand out of the bed
        a = g.uniform(0, 2 * PI); R = float(shore(np.array(a))) * g.uniform(1.1, 1.42); s = g.uniform(.014, .03); t = np.linspace(0, 2 * PI, 14); h = np.linspace(0, PI, 9); Q = np.stack([np.cos(h)[None] * np.ones((14, 1)) * 1.4, np.sin(h)[None] * np.cos(t)[:, None], np.sin(h)[None] * np.sin(t)[:, None] * .75], -1) * s + V(math.sin(a) * R, math.cos(a) * R * .74, .012); Q = Q + ((fbm(Q, 55, 7) - .5) * s * 1.1)[..., None] * unit(V(.4, .3, 1)); Q[-1] = Q[0]; b.hard.add(Q, plain('#a59a80', '#5f5a4c', 60), .02, None, True)
    ob = b.build('brine-pool', lambda p, n: p * 0 + .3, bump=1.1, rough=.75, faces=(25500, 6400, 1150)); return still(ob, lambda c, n: abs(c[2]) < 2e-5 and abs(n[2]) > .9999, .06)


@life('hydrate-mound', 'x')
def _():
    # Methane hydrate: ice that holds gas. Mud lies over a low swollen mound, and where the edge has broken away the ice shows white, stained orange with oil, above dark hollows.
    b = Body(); g = np.random.default_rng(15); b.ball((-.05, .02, -.08), (.4, .34, .19), tag='mud'); b.ball((-.13, .05, .015), (.22, .2, .13), tag='mud'); b.ball((.15, -.06, .0), (.19, .18, .115), tag='mud'); b.ball((-.22, .14, -.09), (.26, .22, .13), tag='mud'); b.ball((-.03, .02, -.165), (.5, .43, .085), tag='mud')
    for i in range(84):  # lumps of ice under the edge, at the front and round both sides
        a = -2.7 + 4.1 * i / 83 + g.uniform(-.04, .04); r = g.uniform(.86, 1.); s = g.uniform(.024, .056); b.ball((math.cos(a) * .425 * r, math.sin(a) * .365 * r, g.uniform(-.105, .03)), (s * 1.25, s * 1.1, s * g.uniform(.6, .95)), tag='ice')
    for i in range(19):  # the ledge of mud and crust that hangs over the ice
        a = -2.7 + 4.1 * i / 18; k = .5 + .5 * math.sin(i * 2.1); out = g.uniform(.0, .075) * (i % 4 > 0); b.ball((math.cos(a) * (.31 + out), math.sin(a) * (.26 + out), .045 + .03 * k), (.08 + .05 * g.uniform(), .075 + .04 * g.uniform(), .03 + .02 * k), tag='ledge'); b.ball((math.cos(a) * .22, math.sin(a) * .19, .075), (.12, .11, .05), tag='mud')
    for i in range(90):  # broken lumps of crust along the ledge and down over the ice
        a = -2.75 + 4.2 * g.uniform(); s = g.uniform(.011, .034); q = g.uniform(.3, .4); b.ball((math.cos(a) * q, math.sin(a) * (q - .055), .05 + .035 * g.uniform() - .09 * (g.uniform() < .2)), (s * g.uniform(.9, 1.5), s * g.uniform(.9, 1.5), s * .8), tag='ledge')
    b.ball((-.02, .01, .07), (.25, .21, .115), tag='mud')
    for i in range(16): a = g.uniform(0, 2 * PI); r = g.uniform(.1, .9); s = g.uniform(.02, .05); b.ball((math.cos(a) * .36 * r, math.sin(a) * .3 * r, .13 * (1 - r * r) + .035), (s * 1.6, s * 1.3, s * .7), tag='mud')
    def paint(p, n):
        ice, _ = b.near(p, 'ice'); led, _ = b.near(p, 'ledge'); mud, _ = b.near(p, 'mud'); f = fbm(p, 8, 2); c = mix(np.broadcast_to(hexc('#77705f'), p.shape), hexc('#9b937c'), sstep(.3, .7, f)); c = mix(c, hexc('#4b463b'), sstep(.55, .75, fbm(p, 30, 5)) * .45); c = mix(c, hexc('#dcdccf'), sstep(.6, .72, fbm(p, 12, 11)) * sstep(.5, .9, n[:, 2]) * .55)  # white mats of bacteria
        on = (1 - sstep(1.06, 1.22, np.minimum(ice, 9))) * sstep(.95, 1.12, led) * (1 - sstep(.03, .06, p[:, 2])) * (1 - .8 * sstep(.6, .9, n[:, 2] + (fbm(p, 26, 21) - .5) * .5)); o = fbm(p, 13, 9); w = mix(np.broadcast_to(hexc('#e8eef0'), p.shape), hexc('#f0b04c'), sstep(.42, .62, o)); w = mix(w, hexc('#d9722a'), sstep(.6, .76, o) * .8); w = mix(w, hexc('#a9c6cf'), sstep(.55, .8, fbm(p, 22, 14)) * .35); c = mix(c, w, on); low = sstep(-.06, -.13, p[:, 2]) * on; c = mix(c, hexc('#5a4a36'), low * .6)
        under = sstep(.2, .7, -n[:, 2]); return c * (1 - .5 * under)[:, None] * (.84 + .32 * fbm(p, 32, 3))[:, None]
    g2 = np.random.default_rng(3); shell = lambda c: lambda p, u, v: mix(np.broadcast_to(hexc(c), p.shape), hexc('#2c2016'), sstep(.55, .95, u)) * (.85 + .3 * fbm(p, 90))[..., None]
    for i in range(110):  # mussels hang along the ledge and sit in the hollows of the top
        a = -2.6 + 3.9 * g2.uniform(); k = g2.uniform(); s = g2.uniform(.0085, .0135); r = .93 + .17 * g2.uniform(); c = V(math.cos(a) * .4 * r, math.sin(a) * .35 * r, .045 + .05 * k); d = unit(V(math.cos(a), math.sin(a), g2.uniform(-.9, .3)) + g2.normal(0, .4, 3)); x = unit(np.cross(d, V(.3, .2, .9))); y = np.cross(d, x); q = np.linspace(0, 1, 7); t = np.linspace(0, 2 * PI, 8); w = np.sin(PI * q**.8)**.7
        b.hard.add(c + ((q - .6) * 2.1 * s)[None, :, None] * d + (np.sin(t)[:, None] * w * s * .55)[..., None] * x + (np.cos(t)[:, None] * w * s * .34)[..., None] * y, shell(['#a07c48', '#7a5530', '#d9cfb8'][i % 3]), .004, None, True)
    return b.build('hydrate-mound', paint, voxel=.006, soft=3, relief=lambda p, n: fbm(p, 22, 3) * .9 + (1 - np.minimum(cells(p, 30, 6), .7)) * .3, bump=.8, rough=.6, faces=(25000, 6200, 1150))

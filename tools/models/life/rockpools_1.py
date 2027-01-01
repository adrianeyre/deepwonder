"""Supporting Life for issue #347: the animals of the rock pools. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
import lib
from lib import Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, eye, frame

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def V(*a): return np.array(a, float)
def norm(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)
def flat(c, p): return np.broadcast_to(hexc(c), p.shape)


def grid(m, P, paint, bump=None, move=None, share=.1):
    """A sheet of points as one part of a lib.Model. paint and bump get (p, u, v), from 0 to 1 along both sides of it."""
    m.add(P, paint, share, bump)
    if move: m.parts[-1]['move'] = move
    return m


def limb(b, path, wide, high, paint, joint=None, up=(0, 0, 1), nu=12, nv=14, bump=None, power=2., ends=.62):
    """One hard piece of a leg or a claw, with rounded ends. It turns with `joint`, or with several: [(t0, t1, joint), ...].
    paint and bump get (p, t, a): how far along it, and how far round."""
    k = np.linspace(0, 1, nv); t, C, T, X, Z = frame(path, nv, up); get = lambda r: curve(r, t) if isinstance(r, list) else np.full(nv, float(r))
    w, h = get(wide), get(high); r = np.sqrt(np.clip(1 - (1 - np.clip(np.minimum(k, 1 - k) / .12, 0, 1))**2, 0, 1)) * (1 - ends) + ends; r[0] = r[-1] = .02
    a = np.linspace(0, 2 * PI, nu); ex = 2 / power; x = np.sign(np.sin(a)) * np.abs(np.sin(a))**ex; z = np.sign(np.cos(a)) * np.abs(np.cos(a))**ex
    P = C[None] + x[:, None, None] * X[None] * (w * r)[None, :, None] + z[:, None, None] * Z[None] * (h * r)[None, :, None]
    ramp = [(-2, -1, joint)] if isinstance(joint, str) else joint; T_ = np.broadcast_to(t, (nu, nv)).ravel()
    grid(b.hard, P, lambda p, u, v: paint(p, v, u), bump and (lambda p, u, v: bump(p, v, u)), ramp and (lambda p: b.joints.weigh(T_, ramp))); return C[-1]


def none(c):
    """The paint of a Body that has only hard parts. It fills the seams of the texture."""
    return lambda p, n: flat(c, p)


def spike(b, c, d, r, paint, joint=None, nu=6, nv=4):
    """A spine from c to c + d."""
    c, d = np.asarray(c, float), np.asarray(d, float); b.hard.tube([c, c + d * .5, c + d], [(0, r), (.5, r * .62), (1, r * .06)], paint, nu=nu, nv=nv, share=.002)
    if joint: k = b.joints.at(joint); b.hard.parts[-1]['move'] = lambda p: np.broadcast_to([0., k, 1.], (len(p), 3)).copy()


def fine(k=60, much=1.): return lambda p, u, v: fbm(p, k, 3) * much


def levels(make, name, paint, **k):
    """An animal with so many thin parts that each version for a distance is made with fewer and thicker ones. make(level) gives a Body."""
    obs = []
    for i, (f, s) in enumerate(((24500, 2048), (6200, 1024), (1150, 256))): obs.append(make(i).build(name, paint, faces=(f,), sizes=(s,), **k))
    lib.lower.clear(); lib.lower.extend(obs[1:]); return obs[0]


# --- snails --------------------------------------------------------------------------------------------
def coil(m, line, grow, turns, tilt, paint, bump, inside, lip=.0, nu=52, nv=230, lean=.0):
    """A real snail shell. Its opening keeps its shape and grows by the same ratio (`grow`) each turn round the axis, so every whorl rests on the last.
    line: the outline of the opening beside the axis, as (distance from the axis, depth below the tip), for a shell 1 high. All of these coil to the right.
    The tip points back, and up by `tilt`. paint and bump get (p, a, w, q): round the opening, turns back from the lip, and size. Returns a function that
    puts a point of the finished opening into the model: at(a point (x, z) of the outline, how far out of the opening)."""
    L = np.array(line + line[:1], float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); d /= d[-1]; n = len(L) - 1
    # a smooth closed curve through the points
    u = np.linspace(0, 1, nu); D = np.concatenate([d[:-1] - 1, d[:-1], d[:-1] + 1]); Q = np.concatenate([L[:-1]] * 3); o = curve(list(zip(D, Q[:, 0])), u); z = curve(list(zip(D, Q[:, 1])), u); mid = L[:-1].mean(0)
    q = np.linspace(grow**-turns, 1, nv - 12); w = -np.log(q) / math.log(grow)
    # The last rings turn over the lip and go back inside.
    shut = np.array([0., 0, .01, .03, .06, .1, .15, .2, .25, .3, .35, .4]); fat = np.array([1.012, .985, .95, .93, .92, .9, .88, .86, .84, .82, .8, .78])
    W = np.concatenate([w, shut]); Q = np.concatenate([q * (1 + lip * sstep(.12, .0, w)), grow**-shut * (1 + lip * sstep(.12, 0, shut))]); F = np.concatenate([np.ones(len(q)), fat])
    O = mid[0] + (o[:, None] - mid[0]) * F[None]; Z = mid[1] + (z[:, None] - mid[1]) * F[None]
    slope = math.tan(tilt + lean) * (z[:, None] - mid[1]) / max(.12, mid[0]) * sstep(.55, .0, W)[None]; turn = 2 * PI * W[None] - slope
    r = O * Q[None]; x, y, h = r * np.cos(turn), r * np.sin(turn), Z * Q[None]
    c, s = math.cos(tilt), math.sin(tilt)
    def place(x, y, h): return np.stack([x - mid[0], -(h * c) + y * s, h * s + y * c], -1)
    P = place(x, y, h); wv = np.linspace(0, 1, nv); cut = (len(q) - .5) / (nv - 1)
    def tone(p, u, v):
        ww = np.interp(v, wv, W); qq = np.interp(v, wv, Q); c = paint(p, u, ww, qq); return mix(c, inside(p, u, ww), sstep(cut - .002, cut + .002, v))
    def rise(p, u, v): return np.where(v > cut, .3, bump(p, u, np.interp(v, wv, W), np.interp(v, wv, Q)))
    m.add(P, tone, 3., rise, True)
    at = lambda a, b, out=0.: place(np.float64(a), np.float64(-out), np.float64(b)); at.low = P[..., 2].min(); return at


def ring(c, r, d): return lambda p: np.linalg.norm((p - np.asarray(c)) / np.asarray(r), axis=-1)


def crawler(b, at, mouth, foot, snout, horns, sole=.02):
    """The soft body of a snail, in one skin: a flat foot, the neck that comes out of the opening, a head with a snout, and two tentacles with an eye at the foot of each.
    mouth: the middle of the opening, on its outline. foot: (half width, front, back). snout: (length, half width). horns: (length, how far out, radius)."""
    c = at(*mouth); w, front, back = foot; z = at.low - sole; y = c[1]; h = c[2] - z; L, r = snout; b.floor = z
    k = np.linspace(0, 1, 12); b.loft([(0, y - back, z + .012), (0, y - back * .4, z + .022), (0, y + front * .4, z + .025), (0, y + front, z + .018)], [(0, w * .25), (.15, w * .7), (.45, w), (.8, w * .92), (.95, w * .6), (1, w * .3)], [(0, .012), (.4, .03), (1, .018)], tag='foot', nu=36)
    b.loft([(0, y - back * .55, z + .02), (0, y - .02, z + h * .55), (0, y + .05, z + h * .95)], [(0, w * .5), (.5, w * .78), (1, w * .7)], [(0, .015), (.5, h * .38), (1, h * .4)], tag='neck'); top = z + max(h * .55, .11)
    b.loft([(0, y - .02, z + h * .6), (0, y + front * .55, top), (0, y + front * .95, top - .005), (0, y + front + L * .7, z + .065), (0, y + front + L, z + .035)], [(0, w * .6), (.35, r * 1.3), (.6, r * 1.15), (.85, r), (1, r * .85)], [(0, h * .4), (.35, r * 1.1), (.6, r), (.85, r * .8), (1, r * .5)], tag='head')
    n, out, q = horns
    for sg in (1, -1):
        e = V(sg * r * .85, y + front * .86, top + r * .35); b.joint(f'horn{sg}', e, (0, .3, 1), amp=.16, phase=sg * .8, rest=0)
        b.loft([e - V(sg * r * .3, 0, 0), e + V(sg * n * out * .4, n * .3, n * .14), e + V(sg * n * out * .8, n * .7, n * .16), e + V(sg * n * out, n, n * .10)], [(0, q), (.4, q * .75), (1, q * .3)], move=[(.1, .3, f'horn{sg}')], tag='horn', nu=12, nv=40)
        b.ball(e + V(sg * r * .28, -.004, .006), q * 1.05, tag='horn'); eye(b.hard, e + V(sg * r * .52, .002, q * .75), q * .72, (sg, .3, .5), '#15120f', pupil=.8, white='#0c0a09', share=.01)


@life('common-periwinkle')
def _():
    # Littorina littorea: a thick, dark, almost round shell with a short sharp tip and fine spiral grooves. The opening is round, with a white
    # inner lip and a dark edge. The head is a broad snout with black lines, and the tentacles are ringed.
    b = Body(); line = [(.215, -.305), (.30, -.37), (.378, -.465), (.432, -.58), (.445, -.69), (.41, -.82), (.31, -.93), (.17, -.985), (.065, -.93), (.03, -.78), (.05, -.58), (.11, -.41)]
    base, dark, pale = hexc('#6b6154'), hexc('#241f1b'), hexc('#a89a80')
    def lines(u): return np.abs(np.sin(u * PI * 38))
    def paint(p, u, w, q):
        c = mix(np.broadcast_to(base, p.shape), hexc('#453c34'), sstep(.35, .65, fbm(p, 6, 3)) * .8); c = mix(c, dark, (1 - sstep(.1, .7, lines(u))) * .85 * (.45 + .7 * fbm(p, 20)))
        g = fbm(np.stack([w * 30, u * 1.5, 0 * u], -1), 1.6, 5); c = c * (.72 + .5 * g)[..., None]; c = mix(c, pale, sstep(1.3, 3.2, w) * .8); return mix(c, hexc('#4c5230'), sstep(.6, .75, fbm(p, 4, 9)) * .3)
    def bump(p, u, w, q): return sstep(0, .5, lines(u)) * .5 + noise(np.stack([w * 90, u * 3, 0 * u], -1), 1) * .3 + fbm(p, 60) * .25
    def inside(p, u, w): c = mix(flat('#d9d2c6', p), hexc('#2f201a'), sstep(.1, .02, w) * ((u < .55) & (u > .02))); return mix(c, hexc('#2a1d18'), sstep(.12, .3, w))
    at = coil(b.hard, line, 2.1, 5.2, .5, paint, bump, inside); crawler(b, at, (.24, -.68), (.19, .36, .36), (.15, .085), (.24, .65, .020))
    def skin(p, n):
        q = fbm(p, 9, 2); w = np.sin((p[..., 1] * .8 + p[..., 2] * 1.5 + q * .11) * 120); c = mix(flat('#a7a08c', p), hexc('#17181a'), sstep(-.35, .3, w) * .92); f, _ = b.near(p, 'foot'); c = mix(c, hexc('#8d8571') * (.7 + .5 * fbm(p, 40))[..., None], (1 - sstep(1.1, 1.5, f)) * (n[..., 2] < .3) * .9)
        h, t = b.near(p, 'horn'); return mix(c, mix(flat('#b3ac98', p), hexc('#121315'), sstep(-.2, .3, np.sin(t * 62))), 1 - sstep(1.1, 1.5, h))
    return b.build('common-periwinkle', skin, voxel=.0052, bump=1.1, rough=.42)


@life('dog-whelk')
def _():
    # Nucella lapillus: a thick, pointed shell with a large last whorl, strong spiral ridges, brown bands and a short open channel at the front
    # of the opening, where its breathing tube comes out. The outer lip is thick and pale.
    b = Body(); line = [(.185, -.325), (.262, -.39), (.32, -.48), (.343, -.60), (.31, -.75), (.22, -.89), (.12, -.985), (.045, -1.0), (.02, -.93), (.03, -.78), (.06, -.58), (.11, -.42)]
    cream, brown = hexc('#b8a988'), hexc('#5c412b')
    def ridge(u): return np.abs(np.sin(u * PI * 38))
    def paint(p, u, w, q):
        c = mix(np.broadcast_to(cream, p.shape), hexc('#8a7a5e'), sstep(.35, .7, fbm(p, 9, 3)) * .8); k = lambda a, e: sstep(a - .02, a + .02, u + (fbm(p, 20, 2) - .5) * .03) * (1 - sstep(e - .02, e + .02, u)); c = mix(c, brown, np.clip(k(.07, .15) + k(.215, .30) + k(.36, .42), 0, 1) * (.35 + .75 * fbm(p, 12)))
        c = c * (.5 + .52 * sstep(0, .75, ridge(u)))[..., None]; g = fbm(np.stack([w * 34, u * 2, 0 * u], -1), 1.4, 5); c = c * (.66 + .62 * g)[..., None]; c = mix(c, hexc('#5f6a34'), sstep(.55, .75, fbm(p, 5, 9)) * .22); return mix(c, hexc('#7d735f'), sstep(1.8, 3.5, w) * .7)
    def bump(p, u, w, q): return sstep(0, .8, ridge(u)) * 1.1 + ridge(u) * noise(np.stack([w * 80, u * 30, 0 * u], -1), 1) * .8 + fbm(p, 60) * .25
    def inside(p, u, w): return mix(mix(flat('#e2d3bd', p), hexc('#b57c4e'), sstep(.05, .2, w) * .8), hexc('#3a2216'), sstep(.15, .35, w))
    at = coil(b.hard, line, 1.82, 6., .36, paint, bump, inside, lip=.05); crawler(b, at, (.17, -.66), (.135, .30, .36), (.05, .05), (.17, .55, .014))
    tip = at(.07, -.97, .0); z = tip[2]; k = np.linspace(-2.4, 2.4, 13); v = np.linspace(0, 1, 16)  # the breathing tube is a fold that is open below
    C = np.stack([0 * v + tip[0], tip[1] - .08 + .26 * v, z + .01 + .10 * v**1.6], -1); R = .036 - .008 * v
    grid(b.hard, C[None] + np.stack([np.sin(k)[:, None] * R, 0 * k[:, None] * R, np.cos(k)[:, None] * R], -1), lambda p, a, t: mix(flat('#cdbd9d', p), hexc('#8d7b5e'), sstep(.8, 1, t)) * (.8 + .4 * fbm(p, 40))[..., None], fine(50, .5))
    return b.build('dog-whelk', lambda p, n: mix(flat('#cbbd9f', p), hexc('#9b8b6c'), sstep(.35, .7, fbm(p, 24, 4))) * (.86 + .2 * n[..., 2:3]), voxel=.0052, bump=1.5, rough=.6)


@life('painted-top-shell')
def _():
    # Calliostoma zizyphinum: a clean, sharp, straight-sided cone with a flat base, fine beaded ridges, and a rim on every whorl with red and
    # white marks. Pink or yellow, with darker streaks. The living animal has long tentacles along both sides of its foot.
    b = Body(); line = [(.338, -.672), (.375, -.75), (.425, -.85), (.452, -.892), (.476, -.915), (.468, -.948), (.40, -.972), (.26, -.992), (.13, -1.0), (.055, -.965), (.06, -.88), (.13, -.76), (.25, -.68)]
    base, pink, red = hexc('#c69a76'), hexc('#ab6656'), hexc('#83342f')
    def paint(p, u, w, q):
        th = w * 2 * PI; streak = fbm(np.stack([np.cos(th + u * 1.5) * 3.2, np.sin(th + u * 1.5) * 3.2, w * .35], -1), 1.7, 3); c = mix(np.broadcast_to(base, p.shape), pink, sstep(.38, .56, streak) * .9); c = mix(c, hexc('#8d4038'), sstep(.58, .72, streak) * .75)
        fine_ = np.abs(np.sin(u * PI * 36)); c = c * (.74 + .28 * sstep(.1, .6, fine_))[..., None]; rim = sstep(.205, .22, u) * (1 - sstep(.335, .35, u))
        dash = sstep(-.25, .25, np.sin(th * 11 + 2.4 * np.sin(th * 2.1) + 1.7 * np.sin(th * 3.7)) - .15); c = mix(c, mix(flat('#d3ae97', p), red, dash * (.55 + .45 * sstep(.35, .6, fbm(p, 7, 5)))) * (.8 + .35 * fbm(p, 24))[..., None], rim * .85)
        under = sstep(.36, .39, u); c = mix(c, mix(flat('#cfae88', p), hexc('#a5684c'), (1 - sstep(.1, .5, np.abs(np.sin(u * PI * 60)))) * .5 + .25 * dash), under); return mix(c, hexc('#d8a99a'), sstep(5, 9, w) * .5)
    def bump(p, u, w, q): r = sstep(0, .7, np.abs(np.sin(u * PI * 36))); return r * .55 + r * .25 * np.abs(np.sin(w * PI * 90)) * (u < .22) + .35 * sstep(.2, .23, u) * (1 - sstep(.32, .36, u)) + fbm(p, 70) * .1
    def inside(p, u, w): return mix(mix(flat('#e3dad0', p), hexc('#b9cfca'), sstep(.4, .6, fbm(p, 14)) * .7), hexc('#6f5042'), sstep(.12, .3, w))
    at = coil(b.hard, line, 1.30, 11.5, .92, paint, bump, inside, nu=56, nv=230); crawler(b, at, (.27, -.86), (.115, .36, .42), (.06, .05), (.22, .5, .012), sole=.03)
    y, z = at(.27, -.86)[1], b.floor
    for sg in (1, -1):
        for i in range(4):
            c = V(sg * .10, y + .16 - i * .12, z + .05); b.joint(f'side{sg}{i}', c, (0, 0, 1), amp=.25, phase=i * 1.1 + sg)
            b.loft([c - V(sg * .03, 0, 0), c + V(sg * .07, -.01, .03), c + V(sg * .13, -.05 - .01 * i, .02), c + V(sg * .19, -.11, .035)], [(0, .012), (.5, .008), (1, .004)], move=[(.12, .3, f'side{sg}{i}')], nu=10, nv=30)
    skin = lambda p, n: mix(mix(flat('#b08a5c', p), hexc('#6d4427'), sstep(.42, .62, fbm(p, 18, 4)) * .85), hexc('#dccb9f'), 1 - sstep(.10, .2, cells(p, 30, 2)))
    return b.build('painted-top-shell', skin, voxel=.0048, bump=1., rough=.32)


@life('common-limpet')
def _():
    # Patella vulgata: a steep, rough cone with uneven ribs, rings of growth and a wavy edge. The tip is worn, and a little nearer to the head.
    m = Model(); nu, nv = 210, 46; a = np.linspace(0, 2 * PI, nu); f = np.linspace(.0, 1, nv)**.9; g = np.random.default_rng(4); n = 38
    at = np.sort((np.arange(n) + g.uniform(-.4, .4, n)) / n * 2 * PI); big = g.uniform(.12, 1., n)**1.3; wide_ = g.uniform(.03, .075, n)
    def rib(a):
        out = np.zeros(np.shape(a))
        for c, s, w in zip(at, big, wide_): out = np.maximum(out, s * np.exp(-(((a - c + PI) % (2 * PI) - PI) / w)**2))
        return out
    edge = 1 + .05 * rib(a) + .02 * np.sin(a * 3 + 1); tip = V(0, .06); A, F = np.meshgrid(a, f, indexing='ij'); steps = .012 * np.sin(F * 26 + 2 * np.sin(A * 2)) * F
    x = np.sin(A) * .43 * F * edge[:, None]; y = tip[1] * (1 - F) + np.cos(A) * .5 * F * edge[:, None]
    z = .46 * (1 - np.sqrt(F**2.36 + .012) + .0055) + .028 * rib(a)[:, None] * sstep(.1, .6, F) + steps; P = np.stack([x, y, z], -1); P = P + ((fbm(P, 11, 3) - .5) * .035 + (fbm(P, 30, 4) - .5) * .014)[..., None] * V(0, 0, 1) * sstep(1., .9, F)[..., None]
    def paint(p, u, v):
        A = u * 2 * PI; r = rib(A); q = fbm(p, 10, 2); c = mix(flat('#5f5845', p), hexc('#a89b7c'), np.clip(r * .8 + (q - .5) * .8, 0, 1)); band = fbm(np.stack([v * 13, np.cos(A) * .5, np.sin(A) * .5], -1), 1, 6)
        c = c * (.72 + .55 * band)[..., None]; c = mix(c, hexc('#3f4a4e'), sstep(.8, .97, v) * .55 * (1 - r * .7)); c = mix(c, hexc('#5a5638'), sstep(.5, .7, fbm(p, 5, 8)) * .4 * (v < .95)); return mix(c, hexc('#b3ac9a'), (1 - sstep(.05, .22, v + (q - .5) * .15)) * .85)
    def bump(p, u, v): return rib(u * 2 * PI) * .4 + fbm(np.stack([v * 40, u * 9, 0 * u], -1), 1, 6) * .7 + fbm(p, 45, 3) * .6
    m.add(P, paint, 3., bump, True); under = np.linspace(1, 0, 8)
    m.add(np.stack([np.sin(a)[:, None] * .43 * edge[:, None] * under, np.cos(a)[:, None] * .5 * edge[:, None] * under, P[:, -1, 2][:, None] * under - .001], -1), plain('#b99a6a', '#6d6a4a', 9), .2, None, True)
    for u, k, s in ((.13, .62, .036), (.145, .71, .028), (.17, .60, .025), (.62, .78, .034), (.645, .70, .024), (.41, .85, .028)):  # a few barnacles
        i, j = int(u * nu), int(k * nv); c = P[i, j]; d = norm(np.cross(P[i + 2, j] - P[i - 2, j], P[i, j + 1] - P[i, j - 1])); d = d if d[2] > 0 else -d
        m.tube([c - d * .008, c + d * s * .55, c + d * s * .95, c + d * s * .8], [(0, s), (.5, s * .74), (.85, s * .42), (1, s * .16)], lambda p, a, b: mix(flat('#a8a08a', p), hexc('#2d2a22'), np.maximum(sstep(.88, .97, a), .5 * (1 - sstep(.05, .3, np.abs(np.sin(b * PI * 6)))))), nu=13, nv=8, share=.03)
    return m.build('common-limpet', 'crust', 60, 1.6, rough=.85)


# --- mussels, stars, an urchin and anemones ----------------------------------------------------------------
@life('common-mussel', 'x')
def _():
    # Mytilus edulis: a clump of blue-black shells, pointed at one end, held to the rock and to each other by brown threads. The skin of the shell is
    # worn away at the pointed end, where it is pale. Some are a little open, and show the brown edge of the mantle.
    b = Body(); g = np.random.default_rng(12)
    def mussel(c, way, up, size, gape, seed):
        """way: from the pointed end to the broad end. up: from the hinge side to the open side."""
        Y = norm(way); Z = norm(np.asarray(up) - Y * (np.asarray(up) @ Y)); X = np.cross(Y, Z); nu, nv = 26, 11; a = np.linspace(0, 2 * PI, nu); f = np.linspace(0, 1, nv); shade = hexc(('#1d2333', '#232438', '#191c26', '#2a2430')[seed % 4])
        # the outline seen from the side: a straight lower edge, a hump on the hinge side and a round back end
        t = (1 - np.cos(a)) / 2; up_ = np.sin(a); line_ = curve([(0, .0), (.06, .10), (.25, .20), (.5, .265), (.72, .27), (.9, .19), (1, 0)], t); low = curve([(0, 0), (.05, .06), (.2, .085), (.5, .10), (.8, .13), (.94, .10), (1, 0)], t); z = np.where(up_ >= 0, line_, -low)
        for sg in (1, -1):
            r = np.linspace(1, 0, nv); y_ = .12 + (t - .12)[:, None] * r[None]; z_ = .03 + (z - .03)[:, None] * r[None]; bulge = .20 * np.sqrt(np.clip(1 - r**2.2, 0, 1))[None] * (.55 + .45 * np.sin(np.clip(t * 1.1, 0, 1) * PI))[:, None]; bulge = np.maximum(bulge, 0)
            open_ = gape * np.clip(t - .1, 0, 1)[:, None] * r[None] * np.clip(-z_ * 3 + .9, .2, 1.4)
            P = np.asarray(c) + size * ((y_ - .5)[..., None] * Y + z_[..., None] * Z + (sg * (bulge + open_ + .006))[..., None] * X)
            def paint(p, u, v, sg=sg):
                T = (1 - np.cos(u * 2 * PI)) / 2; far = np.clip(.12 + (T - .12) * (1 - v), 0, 1); grow_ = fbm(np.stack([(1 - v) * 9 + seed, far * 2, 0 * u], -1), 2.4, 3)
                q = mix(np.broadcast_to(shade, p.shape), hexc('#46557a'), sstep(.4, .7, grow_) * .65); q = mix(q, hexc('#4a3322'), sstep(.42, .7, fbm(p, 7, seed)) * .35 * (1 - v)); q = q * (.7 + .6 * grow_)[..., None]
                return mix(q, hexc('#b9b2ac'), (1 - sstep(.10, .26 + .1 * (seed % 3), far + (fbm(p, 16, 2) - .5) * .12)) * .85)
            grid(b.hard, P, paint, lambda p, u, v: fbm(np.stack([(1 - v) * 22, u * 2, 0 * u], -1), 1.6, 3) + fbm(p, 60, 3) * .15)
        if gape > .03:  # the frilled edge of the mantle
            k = np.linspace(.35, .97, 26); lo = -curve([(0, 0), (.05, .06), (.2, .085), (.5, .10), (.8, .13), (.94, .10), (1, 0)], k)
            for sg in (1, -1):
                w = np.linspace(0, 1, 5); wave = .012 * np.sin(k * 75 + sg); P = np.asarray(c) + size * ((k - .5)[:, None, None] * Y + (lo[:, None] * .93 + .06 * w[None])[..., None] * Z + (sg * (.004 + (gape * k[:, None] * .95 + wave[:, None]) * (1 - w[None] * .4)))[..., None] * X)
                grid(b.hard, P, lambda p, u, v: mix(flat('#8a5a32', p), hexc('#3a1f18'), sstep(.3, .6, fbm(p, 26, 3))))
    seeds = []
    for i in range(900):  # packed as closely as they fit, all with the pointed end down, and neighbours at odd angles
        c = V(g.uniform(-.30, .30), g.uniform(-.24, .24)); r = np.hypot(c[0] / .30, c[1] / .24)
        if r < 1 and all(np.hypot(*(c - e)) > .092 for e in seeds): seeds.append(c)
    for i, c in enumerate(seeds):
        r = np.hypot(c[0] / .30, c[1] / .24); w = norm(V(c[0] * 1.9 + g.normal(0, .2), c[1] * 1.9 + g.normal(0, .2), 1)); t = g.uniform(0, 2 * PI); size = g.uniform(.27, .40) * (1.05 - .2 * r)
        mussel(V(*c, 0) + w * size * .40 - V(0, 0, .015), w, (math.cos(t), math.sin(t), .1), size, g.choice([0, 0, .045, .06]), i + 3)
    for i in range(26):  # the threads
        c = seeds[i % len(seeds)]; e = c * g.uniform(1.02, 1.22) + g.normal(0, .035, 2); b.hard.tube([V(*c, .07), V(*((c + e) / 2), .045), V(*e, .002)], [(0, .003), (.92, .0024), (1, .007)], plain('#5a3d22', '#2f2014', 40), nu=4, nv=5)
    return b.build('common-mussel', none('#2a2f40'), bump=1.2, rough=.32, faces=(24500, 6200, 1180))


@life('cushion-star', 'max')
def _():
    # Asterina gibbosa: a small, puffed-up star with five very short, blunt arms, so that it is almost a pentagon. Its back has rows of plates, each with a
    # tuft of short orange or brown spines, and a fringe runs round the edge. Olive green and blue-grey.
    b = Body(); nu, nv = 160, 40; a = np.linspace(0, 2 * PI, nu); arm = lambda a: np.abs(((a * 5 / (2 * PI) + .5) % 1) - .5) * 2  # 0 at the tip of an arm
    reach = lambda a: .335 + .175 * (1 - arm(a))**1.55 - .012 * np.exp(-(arm(a) / .09)**2); R = reach(a); f = np.linspace(0, 1, nv); k = 1 - arm(a)
    high = lambda f, k: .128 * np.clip(1 - f**2.1, 0, 1)**.62 * (1 - .22 * k * f) + .012 * k * np.sin(np.clip(f, 0, 1) * PI)
    pt = lambda t, r: V(math.sin(t) * r * reach(t), math.cos(t) * r * reach(t), high(r, 1 - arm(t)))
    P = np.stack([np.sin(a)[:, None] * R[:, None] * f, np.cos(a)[:, None] * R[:, None] * f, high(f[None], k[:, None])], -1); teal, olive, rust = hexc('#5a7f80'), hexc('#6a6a40'), hexc('#8e4a26')
    def paint(p, u, v):
        c = mix(np.broadcast_to(olive, p.shape), teal, sstep(.36, .6, fbm(p, 4.5, 2))); c = mix(c, hexc('#8fb3b5'), (1 - sstep(.18, .5, cells(p, 30, 5))) * .4); c = mix(c, rust, sstep(.52, .64, fbm(p, 9, 7)) * .7)
        c = c * (.62 + .5 * sstep(.75, .25, cells(p, 30, 5)))[..., None]; c = mix(c, hexc('#a8793f'), sstep(.93, .99, v) * .8); d = np.linalg.norm(p[..., :2] - V(.03, .025), axis=-1); return mix(c, hexc('#d6c69a'), 1 - sstep(.012, .02, d))
    grid(b.hard, P, paint, lambda p, u, v: (1 - np.minimum(cells(p, 30, 5), .8)) * 1.1); g = np.random.default_rng(2)
    grid(b.hard, P * V(1, 1, 0) + V(0, 0, -.006), lambda p, u, v: mix(mix(flat('#b8a77c', p), hexc('#8d7a55'), sstep(.4, .6, fbm(p, 30))), hexc('#e0cf9f'), np.exp(-(np.abs(arm(u * 2 * PI)) * v / .10)**2) * sstep(.05, .15, v)), lambda p, u, v: 1 - np.minimum(cells(p, 34, 6), .8))
    tone = lambda p, t, a: mix(flat('#7a5a38', p), hexc('#c98a4c'), t); pale = lambda p, t, a: mix(flat('#6d7a66', p), hexc('#b9c4a4'), t)
    for i in range(470):  # tufts of short spines, in even rows
        t = i * 2.39996; c = pt(t, .97 * math.sqrt((i + .5) / 470)); d = norm(c * V(1, 1, 0) * .9 + V(0, 0, .35) + g.normal(0, .12, 3)); f_ = tone if fbm(c[None], 9, 7)[0] > .5 or i % 4 == 0 else pale; b.hard.tube([c - d * .003, c + d * .02], [(0, .0075), (1, .003)], f_, nu=4, nv=2)
    for i in range(150):  # the fringe
        t = (i + .5) / 150 * 2 * PI; c = pt(t, .995); d = norm(c * V(1, 1, 0) + V(0, 0, .04) + g.normal(0, .05, 3)); spike(b, c - d * .008, d * .034, .0052, lambda p, t, a: mix(flat('#9a7342', p), hexc('#d9b98a'), t), nu=4, nv=3)
    return b.build('cushion-star', none('#6a6a40'), bump=.95, rough=.7, faces=(24500, 6200, 1150))


@life('common-brittle-star', 'max')
def _():
    # Ophiothrix fragilis: a small round disc with a pattern of five pairs of bare plates between rows of little spines, and five long, thin, bristly
    # arms, about five times as long as the disc is wide. Seven glassy spines stand on each side of every joint of the arm. Banded.
    def make(level):
        b = Body(); g = np.random.default_rng(8); D = .062; pal = [hexc(c) for c in ('#6d2f3a', '#c49a7c', '#3c2430')]; nu, nv = ((80, 20), (50, 10), (25, 6))[level]
        a = np.linspace(0, 2 * PI, nu); f = np.linspace(0, 1, nv); R = D * (1 + .07 * np.cos(a * 5 + PI))
        def disc(p, u, v):
            t = u * 2 * PI * 5 / (2 * PI) % 1; ray = np.abs(((t) % 1) - .5) * 2; c = mix(flat('#8a5a4a', p), hexc('#c9a58a'), sstep(.4, .6, fbm(p, 60, 2))); plate = sstep(.3, .45, v) * (1 - sstep(.88, .96, v)) * sstep(.42, .55, ray) * (1 - sstep(.86, .94, ray))
            return mix(c, hexc('#4a3038') * (.8 + .5 * fbm(p, 40))[..., None], plate * .85)
        for up in (1, -1): grid(b.hard, np.stack([np.sin(a)[:, None] * R[:, None] * f, np.cos(a)[:, None] * R[:, None] * f, np.broadcast_to(.022 + up * .017 * np.sqrt(np.clip(1 - f**4, 0, 1)) + .004 * (up > 0) * np.cos(f * 3), (nu, nv))], -1), disc if up > 0 else plain('#b89a80'), fine(90))
        spine = lambda p, t, a: mix(flat('#b98d78', p), hexc('#ecd9c6'), t)
        for i in range((60, 0, 0)[level]): t = i * 2.39996; r = D * .92 * math.sqrt((i + .5) / 60); spike(b, (math.sin(t) * r, math.cos(t) * r, .036), V(math.sin(t) * .3, math.cos(t) * .3, 1) * .014, .0016, spine, nu=4, nv=3)
        bends = [(.10, -.20, .16, .30), (-.22, .10, .30, -.2), (.18, .22, -.30, -.25), (-.14, -.26, .18, .32), (.22, -.12, -.28, .2)]
        for n in range(5):
            t = n * 2 * PI / 5; way = V(math.sin(t), math.cos(t), 0); L = .445; pts = [way * D * .72 + V(0, 0, .022)]; names = []
            for j, q in enumerate(bends[n]):
                t += q * 1.9; way = V(math.sin(t), math.cos(t), 0); pts.append(pts[-1] + way * L / 4 + V(0, 0, (.012, .004, -.012, -.006)[j]))
            up_ = None
            for j in range(4): names.append(b.joint(f'a{n}{j}', pts[j] * 1., (.15 * way[1], -.15 * way[0], 1), names[-1] if names else None, amp=(.20, .20, .24, .3)[j], phase=n * 2 * PI / 5 * 2 - j * .9))
            ramp = [(-.5, -.4, names[0])] + [(j / 4 - .05, j / 4 + .05, names[j]) for j in (1, 2, 3)]; rad = [(0, .0125), (.25, .012), (.6, .0088), (.85, .005), (1, .002)]
            band = lambda p, t, a: mix(mix(np.broadcast_to(pal[1], p.shape), pal[0], sstep(-.15, .15, np.sin(t * 58) + (fbm(p, 60, 3) - .5))), pal[2], (1 - sstep(.05, .16, np.abs(((a + .0) % 1) - .5) if 0 else np.minimum(a, 1 - a))) * .75)
            limb(b, pts, rad, [(k, r * .85) for k, r in rad], band, ramp, nu=(9, 6, 5)[level], nv=(64, 26, 14)[level], bump=lambda p, t, a: np.abs(np.sin(t * PI * 60)) * .8)
            T, C, F, X, Z = frame(pts, 101); m = (40, 26, 11)[level]
            for i in range(m):
                q = (i + .6) / m; k = min(100, int(q * 100)); r = float(curve(rad, np.array([q]))[0]); long = .034 * (1 - q * .72) * min(1, .55 + q * 4); w = b.joints.weigh(np.array([q]), ramp)[0]
                for sg in (1, -1):
                    for h in ((-.35, .2, .75), (-.3, .5), (.1,))[level]:
                        d = norm(sg * X[k] + Z[k] * h + F[k] * .22 + g.normal(0, .08, 3)); c = C[k] + d * r * .7; b.hard.tube([c, c + d * long * (1.05 - .25 * abs(h))], [(0, (.0021, .0028, .005)[level]), (1, .0006)], spine, nu=4, nv=2)
                        b.hard.parts[-1]['move'] = lambda p, w=w: np.broadcast_to(w, (len(p), 3)).copy()
        return b
    return levels(make, 'common-brittle-star', none('#b0846c'), bump=1.2, rough=.5)


@life('green-shore-urchin', 'x')
def _():
    # Psammechinus miliaris: a small, slightly flattened urchin with a green test and short, stout, close spines with violet tips. Long tube feet
    # with suckers reach out between them.
    def make(level):
        b = Body(); g = np.random.default_rng(3); R = V(.285, .285, .20); c0 = V(0, 0, .235)
        def test(p, a, t):
            q = p - c0; az = np.arctan2(q[..., 1], q[..., 0]); c = mix(flat('#5f6a3c', p), hexc('#8b7f5a'), sstep(-.3, .3, np.cos(az * 10))); return mix(c, hexc('#6b4657'), (1 - sstep(.15, .4, cells(p, 26, 3))) * .6)
        b.hard.ball(c0, R, test, nu=(48, 26, 14)[level], nv=(28, 14, 8)[level])
        def spine(p, t, a): c = mix(flat('#6f7844', p), hexc('#a3985f'), sstep(.05, .5, t)); return mix(c, hexc('#6d3a7d'), sstep(.55, .82, t)) * (.8 + .25 * np.abs(np.sin(a * PI * 6)))[..., None]
        n, fat = ((640, 1.), (250, 1.35), (84, 2.3))[level]
        for i in range(n):
            z = 1 - 1.88 * (i + .5) / n; a = i * 2.39996; r = math.sqrt(max(0, 1 - z * z)); d = V(r * math.cos(a), r * math.sin(a), z); w = norm(d / R * .285 + g.normal(0, .09, 3)); big = level > 0 or i % 3 == 0; l = (g.uniform(.17, .23) if big else g.uniform(.07, .12)) * (1 - .3 * max(0, d[2])); l *= .75 if z < -.35 else 1
            q = c0 + d * R * .985; low = q[2] + w[2] * l
            if low < .0: l *= max(.15, q[2] / max(1e-3, -w[2] * l))
            b.hard.tube([q, q + w * l * .6, q + w * l], [(0, (.0100 if big else .006) * fat), (.6, (.0078 if big else .0045) * fat), (1, .0024 * fat)], spine, nu=(5, 4, 4)[level], nv=(4, 3, 3)[level])
        foot = lambda p, t, a: mix(flat('#b9a98a', p), hexc('#e6dcc6'), sstep(.85, 1, t))
        for i in range((46, 14, 0)[level]):
            a = (i % 5) * 2 * PI / 5 + (.10 if i % 2 else -.10) + g.normal(0, .04); z = g.uniform(-.5, .75); r = math.sqrt(1 - z * z); d = V(r * math.cos(a), r * math.sin(a), z); q = c0 + d * R; e = q + norm(d / R) * g.uniform(.2, .27) + g.normal(0, .02, 3); e[2] = max(e[2], .005)
            b.hard.tube([q, (q + e) / 2 + g.normal(0, .012, 3), e], [(0, .0036), (.9, .0026), (.93, .0065), (1, .006)], foot, nu=5, nv=8)
        return b
    return levels(make, 'green-shore-urchin', none('#7d7a4c'), bump=.8, rough=.5)


@life('snakelocks-anemone', 'x')
def _():
    # Anemonia viridis: a wide, low anemone with up to about 200 long, wavy tentacles that hardly ever pull in. Grey-brown or bright green, with violet tips.
    def make(level):
        b = Body(); g = np.random.default_rng(6); n = (200, 88, 32)[level]; fat = (1, 1.3, 1.9)[level]; k = np.linspace(0, 1, 10); a = np.linspace(0, 2 * PI, (40, 24, 14)[level]); rad = curve([(0, .15), (.12, .125), (.5, .10), (.85, .135), (1, .155)], k)
        grid(b.hard, np.stack([np.sin(a)[:, None] * rad, np.cos(a)[:, None] * rad, np.broadcast_to(k * .10, (len(a), 10))], -1), lambda p, u, v: mix(flat('#6f4a38', p), hexc('#8d7355'), .5 + .5 * np.sin(u * 2 * PI * 24)))
        f = np.linspace(1, .004, 8); grid(b.hard, np.stack([np.sin(a)[:, None] * .155 * f, np.cos(a)[:, None] * .155 * f, np.broadcast_to(.10 - .025 * np.sin(np.clip(f * 1.2, 0, 1) * PI) * 0 - .02 * (1 - f)**2, (len(a), 8))], -1), lambda p, u, v: mix(flat('#5d6038', p), hexc('#8f8f5c'), sstep(-.2, .6, np.sin(u * 2 * PI * 48)) * (1 - v)))
        def paint(p, t, a): c = mix(flat('#47502a', p), hexc('#7d8248'), sstep(.0, .55, t) * .75 + .25 * fbm(p, 22)); c = c * (.72 + .36 * sstep(0, .3, t))[..., None]; return mix(c, hexc('#a13f9a'), sstep(.925, .965, t))
        for i in range(n):
            q = math.sqrt(.12 + .88 * (i + .5) / n); t = i * 2.39996; out = V(math.cos(t), math.sin(t), 0); side = V(-out[1], out[0], 0); c = out * q * .145 + V(0, 0, .095); L = g.uniform(.35, .46) * (.8 + .2 * q); rise = (1.15 - .95 * q) + g.normal(0, .16); s1, s2 = g.normal(0, .20, 2)
            d1 = norm(out * (.35 + .8 * q) + V(0, 0, .6 + .5 * rise) + side * s1); d2 = norm(out * (.4 + .75 * q) + V(0, 0, rise) + side * (s1 + s2)); d3 = norm(out * (.55 + .4 * q) + V(0, 0, rise * .75 - .3 * q) + side * (s2 - s1) * 1.2); d4 = norm(out * .5 + V(0, 0, rise * .8 + g.normal(.2, .2)) + side * (-s2) * 1.5)
            pts = [c]
            for d, l in ((d1, .25), (d2, .27), (d3, .27), (d4, .21)): pts.append(pts[-1] + d * L * l)
            pts = [V(x[0], x[1], max(x[2], .018)) for x in pts]; b.hard.tube(pts, [(0, .0135 * fat), (.5, .0105 * fat), (.88, .0070 * fat), (.95, .0080 * fat), (1, .0025 * fat)], paint, nu=(6, 5, 4)[level], nv=(13, 9, 6)[level])
        return b
    return levels(make, 'snakelocks-anemone', none('#7a8c42'), bump=.5, rough=.38)


@life('strawberry-anemone', 'x')
def _():
    # Actinia fragacea: like the beadlet anemone, but bigger, and its red column is covered in small green or yellow spots, like the seeds of a strawberry.
    # About 190 short, thick, red tentacles, and a ring of pale blue beads under them.
    def make(level):
        b = Body(); g = np.random.default_rng(9); n = (190, 84, 34)[level]; fat = (1, 1.35, 2.1)[level]; nu, nv = ((60, 24), (40, 16), (18, 9))[level]; a = np.linspace(0, 2 * PI, nu); k = np.linspace(0, 1, nv)
        rad = curve([(0, .40), (.06, .375), (.3, .325), (.6, .325), (.85, .335), (.96, .33), (1, .305)], k); z = curve([(0, 0), (.06, .02), (.5, .17), (.9, .315), (1, .34)], k); wob = 1 + .03 * np.sin(a * 3 + .6) + .02 * np.sin(a * 7)
        lean = lambda P: P + np.stack([0 * P[..., 2], .10 * P[..., 2]**2 / .2, 0 * P[..., 2]], -1)
        def column(p, u, v):
            c = mix(flat('#6a140f', p), hexc('#8a2416'), sstep(.3, .7, fbm(p, 5, 2))); q = p * V(1, 1, .75); d = cells(q, 40, 4); c = mix(c, hexc('#5a0f0d'), (1 - sstep(.3, .5, d)) * .5); return mix(c, hexc('#a9b05c'), (1 - sstep(.22, .33, d)) * .95)
        grid(b.hard, lean(np.stack([np.sin(a)[:, None] * rad * wob[:, None], np.cos(a)[:, None] * rad * wob[:, None], np.broadcast_to(z, (nu, nv))], -1)), column, lambda p, u, v: fbm(p, 14, 3) * .4 + .2 * noise(p * V(1, 1, 3), 40))
        f = np.linspace(1, .004, 8); grid(b.hard, lean(np.stack([np.sin(a)[:, None] * .305 * f * wob[:, None], np.cos(a)[:, None] * .305 * f * wob[:, None], np.broadcast_to(.34 - .05 * (1 - f)**2 + .02 * np.sin(f * PI), (nu, 8))], -1)), lambda p, u, v: mix(flat('#8a1f22', p), hexc('#c25a52'), sstep(-.2, .7, np.sin(u * 2 * PI * 40)) * (1 - v) * .8))
        def paint(p, t, a): return mix(mix(flat('#8f2227', p), hexc('#cf5a52'), sstep(0, .6, t)), hexc('#c96a86'), sstep(.8, 1, t)) * (.85 + .25 * fbm(p, 20))[..., None]
        for i in range((44, 22, 0)[level]): t = i / (44, 22, 1)[level] * 2 * PI; b.hard.ball(lean(V(math.sin(t) * .325, math.cos(t) * .325, .33)), .010, plain('#8fa6c9', '#c9a3b8', 60), nu=7, nv=5)
        for i in range(n):
            q = math.sqrt(.22 + .78 * (i + .5) / n); t = i * 2.39996; out = V(math.cos(t), math.sin(t), 0); side = V(-out[1], out[0], 0); c = lean(out * q * .285 + V(0, 0, .335)); L = g.uniform(.22, .29) * (.75 + .3 * q); s = g.normal(0, .25)
            d1 = norm(out * (q * 1.0 - .15) + V(0, 0, .95) + side * s * .5); d2 = norm(out * (1.5 * q - .3) + V(0, 0, .85 - .45 * q) + side * s); b.hard.tube([c - V(0, 0, .01), c + d1 * L * .45, c + d1 * L * .45 + d2 * L * .3, c + d1 * L * .45 + d2 * L * .55 + V(0, 0, g.normal(0, .015))], [(0, .0185 * fat), (.35, .0185 * fat), (.75, .0125 * fat), (.95, .0065 * fat), (1, .002 * fat)], paint, nu=(7, 5, 4)[level], nv=(10, 7, 5)[level])
        return b
    return levels(make, 'strawberry-anemone', none('#8f2620'), bump=.8, rough=.28)


# --- crabs and a squat lobster --------------------------------------------------------------------------
STEP = [.75, .38, 0, -.38, -.75, -.6, .3, .9]  # the way a leg swings: slowly back while the foot is down, then quickly forward
LIFT = [0, 0, 0, 0, 0, .7, 1, .55]


def shield(b, half, mid, z, high, deep, paint, bump, n=150, nv=17, sharp=2.4, top=None):
    """The shell of a crab. half: its outline on the right, from the middle of the front to the middle of the back, with every tooth. top(x, y) adds bumps."""
    H = np.array(half, float); L = np.concatenate([H, (H * [-1, 1])[::-1][1:]]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]); u = np.unique(np.concatenate([np.linspace(0, d[-1], n), d])); x = np.interp(u, d, L[:, 0]); y = np.interp(u, d, L[:, 1])
    f = np.concatenate([np.sin(np.linspace(.01, PI / 2, nv)), np.sin(np.linspace(PI / 2, .01, 9))[1:]]); up = np.arange(len(f)) < nv; h = np.where(up, high, -deep) * np.clip(1 - f**sharp, 0, 1)**.55
    even = lambda q: np.array([np.interp((u + k) % d[-1], u, q) for k in np.linspace(-.05, .05, 21)]).mean(0); edge = sstep(.80, 1., f)  # the teeth do not fold the shell
    X = (even(x)[:, None] * (1 - edge) + x[:, None] * edge) * f; Y = mid + ((even(y)[:, None] - mid) * (1 - edge) + (y[:, None] - mid) * edge) * f; Z = z + np.broadcast_to(h, X.shape).copy()
    if top: Z += top(X, Y) * up * np.clip(1 - f**6, 0, 1)
    under = (nv - .7) / (len(f) - 1); grid(b.hard, np.stack([X, Y, Z], -1), lambda p, u, v: paint(p, v > under), bump)


def walker(b, sg, name, base, way, reach, knee, r, paint, phase, bump=None, foot=0., amp=1., bend=.45, thick=.62, tip=None):
    """A walking leg with four parts, on two joints. way: its direction, in degrees forward of straight out. knee: how high it bends. r: its half width."""
    B = V(sg * base[0], base[1], base[2]); a = math.radians(way); d = V(sg * math.cos(a), math.sin(a), 0); at = lambda k, z: V(*(B + d * reach * k)[:2], z)
    M, C, P, T = at(bend, knee), at(bend + .17, knee * .93), at(.86, knee * .36 + foot), at(1, foot); side = norm(np.cross(d, V(0, 0, 1)))
    b.joint(name, B, (0, 0, 1), keys=[k * sg * .26 * amp for k in STEP], phase=phase); b.joint(name + 'k', M, side, name, keys=[k * .32 * amp for k in LIFT], phase=phase)
    up = V(0, 0, 1); k = dict(paint=paint, up=up, bump=bump)
    limb(b, [B, (B + M) / 2 + V(0, 0, knee * .06), M], [(0, r * thick * .8), (.5, r * thick), (1, r * thick * .85)], [(0, r * .8), (.5, r), (1, r * .85)], joint=name, **k)
    limb(b, [M - d * r * .3, (M + C) / 2 + V(0, 0, r * .25), C], r * thick * .85, [(0, r * .7), (.6, r * .9), (1, r * .75)], joint=name + 'k', nv=9, **k)
    limb(b, [C, (C + P) / 2 + V(0, 0, r * .1), P], [(0, r * thick * .75), (1, r * thick * .55)], [(0, r * .7), (.4, r * .85), (1, r * .55)], joint=name + 'k', **k)
    limb(b, [P, (P + T) / 2 + d * r * .25, T], [(0, r * thick * .5), (1, r * .08)], [(0, r * .5), (1, r * .08)], tip or paint, name + 'k', up, bump=bump, nv=10); return B, M, C, P, T


def pincer(b, sg, name, pts, r, paint, up=(0, 0, 1), bump=None, tip=None, fat=1., flat_=.7, teeth=5, open_=.35, swing=.10):
    """A claw. pts: shoulder, elbow, wrist, knuckles and the end of the fingers, on the right. r: half widths of the arm, the wrist and the hand."""
    S_, E, W, K, F = [V(sg * p[0], p[1], p[2]) for p in pts]; up = norm(up); d = norm(F - K); out = norm(np.cross(d, up)) * sg  # towards the outside of the hand
    b.joint(name, S_, (0, .2, 1), amp=swing, phase=sg * .9); b.joint(name + 'f', K, up, name, amp=.14, bias=sg * .05, phase=sg * 1.3, freq=2.); tip = tip or paint; k = dict(paint=paint, joint=name, up=up, bump=bump)
    limb(b, [S_, (S_ + E) / 2, E], [(0, r[0] * .75), (.6, r[0]), (1, r[0] * .95)], [(0, r[0] * .7), (1, r[0] * .8)], **k); limb(b, [E, (E + W) / 2 + norm(E - (S_ + W) / 2) * r[1] * .25, W], [(0, r[1] * .8), (.5, r[1]), (1, r[1] * .85)], r[1] * .85, nv=11, **k)
    limb(b, [W, (W + K) / 2, K + d * r[2] * .15], [(0, r[2] * .6), (.45, r[2]), (1, r[2] * .92)], [(0, r[2] * flat_ * .75), (.45, r[2] * flat_), (1, r[2] * flat_ * .75)], power=2.3, nu=16, nv=16, **k); L = np.linalg.norm(F - K); g = open_
    # The outer finger is part of the hand. The inner one opens and shuts.
    for s_, j, w in ((1, name, .46), (-1, name + 'f', .42)):
        a = K + out * s_ * r[2] * .42; e = F + out * s_ * r[2] * g * .25; m = (a + e) / 2 + out * s_ * r[2] * (g * .75); limb(b, [a - d * r[2] * .3, m, e], [(0, r[2] * w * 1.05), (.5, r[2] * w * .75), (1, r[2] * .06)], [(0, r[2] * flat_ * .72), (.5, r[2] * flat_ * .55), (1, r[2] * .06)], tip, j, up, nv=13, bump=bump)
        for i in range(teeth): q = (i + .8) / (teeth + 1); c = (a * (1 - q)**2 + 2 * q * (1 - q) * m + e * q * q) - out * s_ * r[2] * w * .6 * (1 - q * .7); b.hard.ball(c, r[2] * .11 * (1.2 - q * .5), plain('#d9cdb8', '#a89a86'), nu=6, nv=5); moves_with(b, j)
    return K, out, d


def moves_with(b, joint, n=1):
    k = b.joints.at(joint)
    for part in b.hard.parts[-n:]: part['move'] = lambda p: np.broadcast_to([0., k, 1.], (len(p), 3)).copy()


def feeler(b, pts, r, paint, name, amp=.12, phase=0., nv=26):
    b.joint(name, pts[0], (0, .4, 1), amp=amp, phase=phase); b.hard.tube(pts, [(0, r), (.12, r * .7), (1, r * .22)], paint, nu=5, nv=nv); moves_with(b, name)


@life('velvet-swimming-crab', 'x')
def _():
    # Necora puber: bright red eyes, a flat shell with a coat of brown velvet, ten small teeth between the eyes and five sharp ones on each side,
    # blue lines on the legs and claws, dark blue finger ends, and back legs that end in flat paddles for swimming.
    b = Body(); velvet, blue, bare = hexc('#4e4132'), hexc('#26397a'), hexc('#7d7568'); z = .135
    half = [(0, .117), (.007, .126), (.013, .117), (.022, .127), (.029, .116), (.038, .122), (.044, .110), (.056, .098), (.068, .096), (.078, .104), (.086, .114), (.094, .092), (.111, .102), (.116, .077), (.134, .085), (.137, .058), (.154, .063), (.154, .035), (.170, .038), (.160, .013), (.184, .012), (.162, -.022), (.134, -.070), (.100, -.108), (.062, -.121), (0, -.123)]
    def coat(p, under):
        c = mix(np.broadcast_to(velvet, p.shape), hexc('#7a6a50'), sstep(.42, .68, fbm(p, 16, 3)) * .8) * (.7 + .6 * noise(p, 300))[..., None]; c = mix(c, hexc('#2c2a2c'), (1 - sstep(.12, .3, cells(p * V(1, 1, 0), 26, 2))) * .3); return mix(c, hexc('#a99f8c') * (.85 + .3 * fbm(p, 20))[..., None], under * .9)
    g = lambda x, y, X, Y, w: np.exp(-(((np.abs(x) - X)**2 + (y - Y)**2) / w**2)); top = lambda x, y: .012 * g(x, y, .05, .045, .035) + .008 * g(x, y, 0, .02, .03) + .010 * g(x, y, .085, -.02, .045) + .007 * g(x, y, 0, -.06, .035)
    shield(b, half, -.005, z, .040, .036, coat, lambda p, u, v: noise(p, 330) * .8 + (1 - np.minimum(cells(p, 60, 3), .7)) * .4, top=top)
    def leg(p, t, a):
        c = mix(np.broadcast_to(velvet, p.shape), hexc('#8d8168'), sstep(.4, .7, fbm(p, 30, 4)) * .7); k = np.abs(np.sin(a * 2 * PI * 3)); c = mix(c, hexc('#a39478'), sstep(.5, .9, k) * .35); c = mix(c, hexc('#241f1c'), sstep(.10, .2, k) * (1 - sstep(.3, .42, k)) * .85); c = mix(c, blue, (1 - sstep(.0, .14, k)) * .85); return mix(c, hexc('#a8502e'), (sstep(.93, .97, t) + 1 - sstep(.03, .07, t)) * .6)
    tips = lambda p, t, a: mix(leg(p, t, a), hexc('#b56a36'), sstep(.6, .95, t)); hair = fine(110)
    for sg in (1, -1):
        for i, (y, way, reach, knee) in enumerate(((.045, 14, .37, .20), (-.005, -6, .385, .21), (-.052, -26, .365, .195))): walker(b, sg, f'l{sg}{i}', (.115 - .012 * i, y, z - .012), way, reach, knee, .0225, leg, (i % 2 + (sg > 0)) * PI + i * .35, hair, tip=tips)
        # The swimming leg, held up behind.
        n = f'p{sg}'; B, M, C, P, T = [V(sg * x, y, h) for x, y, h in ((.085, -.092, z - .012), (.165, -.155, z + .035), (.190, -.180, z + .040), (.232, -.232, z + .035), (.272, -.318, z + .015))]; b.joint(n, B, (.2 * sg, 0, 1), amp=.16, phase=sg * PI / 2); b.joint(n + 'k', C, (1, sg * .6, 0), n, amp=.3, phase=sg)
        limb(b, [B, (B + M) / 2, M], .019, .023, leg, n, bump=hair); limb(b, [M, (M + C) / 2, C + V(sg * .004, -.006, 0)], .021, .017, leg, n, nv=9); limb(b, [C, (C + P) / 2, P], [(0, .018), (.5, .027), (1, .022)], .009, leg, n + 'k')
        limb(b, [P, (P + T) / 2 + V(sg * .008, .004, .004), T], [(0, .018), (.3, .038), (.6, .042), (.85, .029), (1, .008)], .0055, lambda p, t, a: mix(mix(flat('#6f6650', p), hexc('#231f1c'), (1 - sstep(.03, .09, np.abs(np.abs(np.sin(a * 2 * PI)) - .62))) * sstep(.05, .2, t)), blue, (1 - sstep(.02, .10, np.abs(np.sin(a * 2 * PI)))) * .85), n + 'k', nv=18, nu=16)
        def hand(p, t, a): c = mix(np.broadcast_to(velvet, p.shape), hexc('#8a7352'), sstep(.38, .65, fbm(p, 24, 5)) * .85); c = mix(c, hexc('#211f22'), (1 - sstep(.16, .34, cells(p, 44, 6))) * .75); return mix(c, hexc('#b5a68e'), sstep(.45, .8, -np.cos(a * 2 * PI)) * .5)
        def finger(p, t, a): c = mix(hand(p, t, a), blue, sstep(.15, .4, t) * (.25 + .6 * sstep(.4, .8, np.abs(np.sin(a * 2 * PI * 2))))); return mix(c, hexc('#1a1720'), sstep(.35, .7, t) * .9)
        K, out, d = pincer(b, sg, f'c{sg}', [(.095, .075, z - .012), (.198, .135, z - .010), (.205, .182, z - .014), (.135, .262, z - .035), (.058, .325, z - .045)], (.026, .028, .036), hand, (0, -.25, 1), hair, finger, flat_=.72)
        for c, w in (((.212, .125, z), (.5, .5, .1)), ((.178, .195, z + .006), (-.5, .8, .2))): spike(b, (sg * c[0], c[1], c[2]), V(sg * w[0], w[1], w[2]) * .03, .007, hand, f'c{sg}')
        e = V(sg * .066, .101, z + .012); limb(b, [e - V(sg * .018, .012, .004), e + V(0, .004, .002)], .011, .011, hand, nv=6); eye(b.hard, e + V(sg * .004, .012, .004), .0145, (sg * .55, 1, .2), '#c01c24', pupil=.36, white='#7a0d14')
        feeler(b, [(sg * .040, .108, z + .006), (sg * .055, .155, z + .03), (sg * .085, .205, z + .055), (sg * .12, .25, z + .06)], .0034, plain('#4a3a2e'), f'an{sg}', phase=sg)
        limb(b, [(sg * .018, .107, z - .012), (sg * .020, .112, z - .032), (sg * .015, .100, z - .050)], .014, .009, lambda p, t, a: mix(flat('#8d7f69', p), hexc('#d6cdbd'), sstep(.6, .9, t)), nv=9); limb(b, [(sg * .014, .111, z - .036), (sg * .008, .122, z - .046), (sg * .005, .116, z - .058)], .006, .005, plain('#cfc4b2'), nv=7)
    limb(b, [(-.034, .110, z - .008), (0, .116, z - .004), (.034, .110, z - .008)], .007, .006, lambda p, t, a: mix(flat('#d9dce0', p), blue, sstep(.1, .5, np.cos(a * 2 * PI))), nu=8)
    return b.build('velvet-swimming-crab', none('#5a4c3a'), bump=.9, rough=.62, faces=(25000, 6200, 1180))


@life('porcelain-crab', 'x')
def _():
    # Porcellana platycheles, the broad-clawed porcelain crab: a round shell, huge flat claws with a thick fringe of dirty hair on the outer edge, long
    # feelers, and only three pairs of walking legs that show. The last pair is tiny and folded away.
    b = Body(); g = np.random.default_rng(21); z = .105
    half = [(0, .182), (.014, .172), (.030, .176), (.046, .158), (.062, .150), (.075, .156), (.095, .138), (.130, .100), (.158, .045), (.168, -.015), (.158, -.075), (.128, -.125), (.080, -.155), (.030, -.163), (0, -.163)]
    def coat(p, under): c = mix(flat('#6b4636', p), hexc('#a07a5a'), sstep(.38, .66, fbm(p, 13, 3))); c = mix(c, hexc('#4a2a2a'), sstep(.5, .7, fbm(p, 20, 8)) * .6); return mix(c * (.72 + .5 * fbm(p, 34))[..., None], hexc('#b9ab86'), under * .95)
    ridge = lambda x, y: .010 * np.exp(-((np.abs(x) - .05)**2 + (y - .06)**2) / .03**2) + .012 * np.exp(-((np.abs(x) - .09)**2 + (y + .03)**2) / .05**2)
    shield(b, half, 0, z, .048, .035, coat, lambda p, u, v: fbm(p, 30, 2) * .7 + (1 - np.minimum(cells(p, 34, 2), .7)) * .5, n=80, nv=14, top=ridge); skin = lambda p, t, a: coat(p, 0 * t + (np.cos(a * 2 * PI) < -.3)); hairs = lambda p, t, a: mix(flat('#5b4636', p), hexc('#b39a72'), t)
    def tuft(c, d, l, joint, n=1):
        for _k in range(n):
            e = norm(norm(d) + g.normal(0, .28, 3)) * l * g.uniform(.7, 1.15); b.hard.tube([c, c + e], [(0, .0044), (1, .0012)], hairs, nu=4, nv=2)
            if joint: moves_with(b, joint)
    for sg in (1, -1):
        for i, (y, way, reach) in enumerate(((.055, 16, .29), (-.01, -14, .30), (-.075, -42, .28))):
            n = f'l{sg}{i}'; B, M, C, P, T = walker(b, sg, n, (.135 - .015 * i, y, z - .015), way, reach, .125, .025, skin, (i % 2 + (sg > 0)) * PI + i * .3, fine(40), tip=lambda p, t, a: mix(skin(p, t, a), hexc('#2f211a'), sstep(.6, .9, t)))
            for q in range(12):
                k = (q + .5) / 12; A, E, j = (B, M, n) if k < .45 else (C, P, n + 'k'); k2 = k / .45 if k < .45 else (k - .45) / .55; c = A + (E - A) * k2; s_ = V(0, 1, .15) if q % 2 else V(0, -1, .15); tuft(c + s_ * .012 + V(0, 0, .010), s_ + V(sg * .5, 0, .35), .042, j)
        n = f'c{sg}'; pts = [(.085, .095, z - .018), (.215, .140, z - .006), (.285, .170, z - .010), (.205, .325, z - .020), (.045, .405, z - .038)]; K, out, d = pincer(b, sg, n, pts, (.048, .068, .112), skin, (0, 0, 1), fine(40), lambda p, t, a: mix(skin(p, t, a), hexc('#c9b494'), sstep(.8, .97, t)), flat_=.36, teeth=3, open_=.12, swing=.07)
        W = V(sg * .285, .170, z - .01); F = V(sg * .045, .405, z - .038); ax = norm(K - W)
        for q in range(112):  # the fringe on the outer edge of the hand
            k = q / 111; c = W + (F - W) * k + out * .112 * (.55 + .5 * math.sin(PI * min(1, k * 1.15 + .12)) - .62 * k**2.5); tuft(c + V(0, 0, g.uniform(-.018, .022)), out * .8 + V(0, .25, .05), .078 * (1 - .5 * k), n)
        for q in range(44): k = g.random() * 1.2; w = g.uniform(-.7, .85); c = W + (K - W) * k + out * .112 * w; tuft(c + V(0, 0, .112 * .36 * math.sqrt(1 - w * w) - .002), out * .6 + V(0, 0, .5), .034, n)
        for q in range(14): k = q / 13; c = V(sg * (.13 + .145 * k), .15 + .035 * k + .06 * math.sin(k * PI) * .4, z + .01); tuft(c, V(sg * .2, 1, .4), .04, n)
        e = V(sg * .062, .158, z + .006); limb(b, [e - V(0, .02, .003), e + V(0, .004, .003)], .009, .009, skin, nv=6); eye(b.hard, e + V(0, .009, .005), .0095, (sg * .5, 1, .4), '#5a7a8a', pupil=.4, white='#23313a')
        feeler(b, [(sg * .080, .140, z + .004), (sg * .15, .20, z + .07), (sg * .25, .22, z + .105), (sg * .36, .14, z + .085), (sg * .44, .02, z + .06)], .0052, lambda p, t, a: mix(flat('#7a4a30', p), hexc('#c0966a'), sstep(-.2, .4, np.sin(t * 90))), f'an{sg}', phase=sg, amp=.18, nv=40)
        for q in range(16): k = (q + .5) / 16; i = 1.0 + k * 1.75; c = V(sg * math.sin(i) * .165, math.cos(i) * .165, z + .004); tuft(c, V(sg * math.sin(i), math.cos(i), .35), .034, None)
    for q in range(56): t = q * 2.4; r = .145 * math.sqrt((q + .5) / 56); x, y = math.sin(t) * r, math.cos(t) * r; tuft(V(x, y, z + .048 * (1 - (r / .168)**2.4)**.55 + ridge(x, y)), V(x * 2, y * 2 + .2, .6), .016, None)
    return b.build('porcelain-crab', none('#6b4c38'), bump=1.1, rough=.8, faces=(25000, 6200, 1180))


@life('spiny-spider-crab', 'x')
def _():
    # Maja brachydactyla: a domed, pear-shaped shell, narrow in front, covered in knobs and spines, with two horns between the eyes and six long
    # spines on each side. Long, hairy, jointed legs, slender claws, and tufts of seaweed that it plants on its own back.
    b = Body(); g = np.random.default_rng(33); z = .205; Q = .92
    half = [(0, .182), (.010, .190), (.022, .238), (.032, .186), (.046, .172), (.060, .180), (.068, .155), (.102, .118), (.138, .060), (.160, -.010), (.160, -.080), (.136, -.142), (.092, -.184), (.040, -.202), (0, -.206)]; half = [(x * Q, y * Q) for x, y in half]
    def coat(p, under): c = mix(flat('#74432f', p), hexc('#a8825c'), sstep(.38, .65, fbm(p, 9, 3))); c = mix(c, hexc('#5d5a36'), sstep(.48, .68, fbm(p, 7, 8)) * .75); c = mix(c, hexc('#c9a98a'), (1 - sstep(.12, .34, cells(p, 34, 5))) * .5); return mix(c * (.72 + .5 * fbm(p, 60, 3))[..., None], hexc('#c4a37e'), under * .9)
    lumps = lambda x, y: .018 * np.exp(-(x**2 + (y + .02)**2) / .05**2) + .015 * np.exp(-((np.abs(x) - .068)**2 + (y + .05)**2) / .045**2) + .013 * np.exp(-(x**2 + (y - .075)**2) / .035**2) - .006 * np.exp(-(np.abs(x) - .035)**2 / .009**2) * (np.abs(y + .02) < .1)
    def roof(x, y):  # the height of the shell above a point
        a = math.atan2(x, y); best = float(np.interp(abs(a), [math.atan2(X, Y) for X, Y in half], [math.hypot(X, Y) for X, Y in half])); f = min(.98, math.hypot(x, y) / best); return z + .098 * (1 - f**2.2)**.55 + float(lumps(np.float64(x), np.float64(y))) * (1 - f**6)
    shield(b, half, 0, z, .098, .045, coat, lambda p, u, v: (1 - np.minimum(cells(p, 34, 5), .8)) * 1.1 + fbm(p, 70, 3) * .5, n=110, nv=20, sharp=2.2, top=lumps); thorn = lambda p, t, a: mix(flat('#7d4a33', p), hexc('#d9b58c'), sstep(.2, 1, t))
    for sg in (1, -1):
        for a, l in ((.62, .040), (.95, .052), (1.28, .062), (1.62, .064), (1.98, .058), (2.36, .046)):  # along the edge
            r = np.interp(a, [math.atan2(x, y) for x, y in half], [math.hypot(x, y) for x, y in half]); c = V(sg * math.sin(a) * r, math.cos(a) * r, z + .006); spike(b, c - V(sg * math.sin(a), math.cos(a), 0) * .008, V(sg * math.sin(a), math.cos(a) + .25, .22) * l, .0085, thorn)
        spike(b, (sg * .020 * Q, .195 * Q, z), V(sg * .02, .052, .006), .011, thorn, nu=8, nv=6); spike(b, (sg * .055 * Q, .160 * Q, z + .01), V(sg * .016, .024, .012), .007, thorn)
    for i in range(150):  # over the back
        t = i * 2.39996; r = math.sqrt((i + .5) / 150); a = abs((t + PI) % (2 * PI) - PI); R = np.interp(a, [math.atan2(x, y) for x, y in half], [math.hypot(x, y) for x, y in half]) * .94 * r; x, y = math.sin(t) * R, math.cos(t) * R; h = g.uniform(.008, .014) * (1.5 if i % 7 == 0 else 1); spike(b, (x, y, roof(x, y) - .004), V(x * .6, y * .6 + .02, 1) * (h + .004), .0052, thorn, nu=5, nv=3)
    for x, y in ((.05, .06), (-.07, .01), (.03, -.09), (-.03, .11), (.09, -.04), (-.06, -.10), (.04, .10), (-.10, -.05), (.0, .02), (.02, .15), (-.02, .16)):  # weed
        c = V(x, y, roof(x, y) - .003); col = plain(('#4a4a22', '#5e2a2a')[int(abs(x) * 1000) % 2], '#3d3a1e', 40)
        for _k in range(5): d = norm(g.normal(0, .7, 3) + V(0, -.4, .7)) * g.uniform(.025, .05); b.hard.tube([c, c + d * .5 + g.normal(0, .004, 3), c + d], [(0, .0035), (.6, .0045), (1, .0015)], col, nu=4, nv=5, flat=.5)
    def leg(p, t, a): c = mix(flat('#8a4a2e', p), hexc('#a8714a'), sstep(.35, .7, fbm(p, 22, 4))); c = mix(c, hexc('#5f5a35'), sstep(.52, .7, fbm(p, 8, 6)) * .5); return mix(c * (.76 + .45 * fbm(p, 60))[..., None], hexc('#d8b48a'), (sstep(.92, .98, t) + 1 - sstep(.02, .08, t)) * .5)
    tip = lambda p, t, a: mix(leg(p, t, a), hexc('#2e221a'), sstep(.75, .95, t)); hair = fine(50, 1.2)
    for sg in (1, -1):
        for i, (y, way, reach, knee) in enumerate(((.055, 30, .435, .235), (.0, 5, .405, .235), (-.055, -20, .39, .225), (-.105, -48, .375, .21))):
            n = f'l{sg}{i}'; B, M, C, P, T = walker(b, sg, n, (.108 - .008 * abs(i - 1.2), y, z - .025), way, reach, knee, .0215, leg, (i % 2 + (sg > 0)) * PI + i * .3, hair, thick=.9, tip=tip)
            spike(b, M + V(0, 0, .012), V(sg * .012, 0, .02), .007, thorn, n)
            for q in range(16): A, E, j = (B, M, n) if q < 8 else (C, P, n + 'k'); c = A + (E - A) * (.12 + .11 * (q % 8)); s_ = V(0, 1 if q % 2 else -1, .3); b.hard.tube([c + s_ * .016, c + s_ * .016 + norm(s_ + V(sg * .4, 0, .2)) * .024], [(0, .003), (1, .0006)], plain('#7a6a42'), nu=4, nv=2); moves_with(b, j)
        pincer(b, sg, f'c{sg}', [(.062, .105, z - .030), (.165, .185, z - .045), (.172, .215, z - .058), (.105, .305, z - .120), (.050, .352, z - .150)], (.0205, .021, .0225), lambda p, t, a: mix(leg(p, t, a), hexc('#a9423a'), .35), (0, .5, 1), hair, lambda p, t, a: mix(leg(p, t, a), hexc('#eadfcb'), sstep(.25, .5, t)), flat_=.85, teeth=3)
        e = V(sg * .046, .152, z + .012); limb(b, [e, e + V(sg * .014, .012, .004)], .0075, .0075, leg, nv=6); eye(b.hard, e + V(sg * .018, .015, .005), .0085, (sg, .5, .2), '#6a4a2a', pupil=.5, white='#1c1512')
        feeler(b, [(sg * .034, .170, z - .004), (sg * .050, .225, z + .01), (sg * .075, .27, z + .012)], .0035, leg, f'an{sg}', phase=sg, nv=12); limb(b, [(sg * .017, .150, z - .012), (sg * .019, .152, z - .035), (sg * .014, .135, z - .055)], .015, .009, leg, nv=9)
    return b.build('spiny-spider-crab', none('#8a5a3c'), bump=1.3, rough=.75, faces=(25000, 6200, 1180))


@life('black-squat-lobster')
def _():
    # Galathea squamifera: a small dark lobster with its tail folded under its body. A pointed snout with four spines on each side, hairy lines across the shell,
    # and long scaly claws, half as long again as the body, with spines on the inner edge. Brown-black with a green tint.
    b = Body(); z = .115
    half = [(0, .165), (.010, .130), (.020, .136), (.022, .112), (.034, .118), (.034, .092), (.048, .096), (.044, .070), (.060, .066), (.066, .075), (.074, .052), (.084, .046), (.086, .020), (.095, .012), (.094, -.020), (.101, -.030), (.098, -.075), (.090, -.115), (.074, -.135), (.040, -.128), (0, -.124)]
    lines = lambda p: np.abs(np.sin((p[..., 1] * 1.0 - 1.6 * p[..., 0]**2 + (fbm(p, 14, 3) - .5) * .010) * 118))
    def coat(p, under): c = mix(flat('#33261c', p), hexc('#5a4a2c'), sstep(.38, .62, fbm(p, 10, 3))); c = mix(c, hexc('#3d4a34'), sstep(.45, .65, fbm(p, 6, 6)) * .6); c = mix(c, hexc('#a0906a'), (1 - sstep(.0, .30, lines(p))) * .7); return mix(c, hexc('#8a7a58'), under * .8)
    shield(b, half, -.02, z, .054, .032, coat, lambda p, u, v: sstep(0, .5, lines(p)) * .9 + fbm(p, 60, 3) * .3, n=110, sharp=3.2, top=lambda x, y: .012 * np.exp(-(x**2 + (y - .03)**2) / .035**2) - .004 * np.exp(-((y + .02 - 2.5 * x**2) / .010)**2))
    # The tail: six rings, each tucked under the one before, that curl down and forward.
    path = [(0, -.095, z + .020), (0, -.145, z + .014), (0, -.176, z - .012), (0, -.172, z - .038), (0, -.138, z - .055), (0, -.075, z - .055)]
    def rings(p, t, a): k = (t * 6) % 1; c = coat(p, 0 * t); c = mix(c, hexc('#8c8a5c'), sstep(.80, .9, k) * .7 * (.4 + .6 * (np.sin(a * 60) > 0))); c = mix(c, hexc('#16110e'), 1 - sstep(.0, .1, k)); return c
    P = frame(path, 60)[1]
    for i in range(6): limb(b, P[max(0, i * 10 - 3):i * 10 + 12:4], [(0, .024), (.6, .029), (1, .027)], [(0, .088 - .005 * i), (.85, .090 - .006 * i), (1, .084 - .006 * i)], lambda p, t, a, i=i: rings(p, (i + np.clip(t, 0, .97)) / 6, a), up=(1, 0, 0), nu=28, nv=11, power=2.4, ends=.8, bump=lambda p, t, a: np.abs(np.sin(t * PI * 3)) * .8)
    for x, w in ((0, .030), (.045, .028), (-.045, .028), (.078, .024), (-.078, .024)): limb(b, [(x * .7, -.085, z - .060), (x * 1.0, -.040, z - .061), (x * 1.15, .000, z - .059)], [(0, w * .6), (.7, w), (1, w * .8)], .005, lambda p, t, a: mix(coat(p, 0 * t), hexc('#b59a6a'), sstep(.85, .97, t)), nv=9)
    def arm(p, t, a): c = mix(flat('#3a2a1e', p), hexc('#6a5434'), sstep(.38, .62, fbm(p, 14, 4))); c = mix(c, hexc('#3f4a38'), sstep(.5, .68, fbm(p, 8, 7)) * .6); return mix(c, hexc('#a89668'), (1 - sstep(.12, .30, cells(p, 62, 3))) * .55)
    leg = lambda p, t, a: mix(arm(p, t, a), hexc('#9a8258'), sstep(.1, .5, np.sin(t * 13)) * .6); scales = lambda p, t, a: 1.1 * (1 - np.minimum(cells(p * V(1, .8, 1), 62, 3), .7)); thorn = lambda p, t, a: mix(flat('#4a3524', p), hexc('#c4985e'), t)
    for sg in (1, -1):
        pts = [(.060, .030, z - .018), (.150, .125, z + .005), (.172, .180, z), (.160, .355, z - .035), (.135, .470, z - .055)]; n = f'c{sg}'; pincer(b, sg, n, pts, (.026, .027, .034), arm, (0, .15, 1), scales, lambda p, t, a: mix(arm(p, t, a), hexc('#8a3a22'), sstep(.55, .9, t) * .8), flat_=.62, teeth=6, open_=.4); q_ = [V(sg * x, y, h) for x, y, h in pts]
        for A, E, m, r in ((q_[0], q_[1], 5, .023), (q_[1], q_[2], 3, .025), (q_[2], q_[3], 8, .030)):
            for i in range(m):
                c = A + (E - A) * (i + .7) / (m + .4); s_ = norm(np.cross(E - A, V(0, 0, 1))) * -sg; spike(b, c + s_ * r * .85, (s_ + norm(E - A) * .7 + V(0, 0, .25)) * .019, .0055, thorn, n, nu=5, nv=3)
                if i % 2: spike(b, c + V(0, 0, r * .55), (norm(E - A) * .8 + V(0, 0, .7)) * .015, .0048, thorn, n, nu=5, nv=3); spike(b, c - s_ * r * .85, (-s_ + norm(E - A) * .8 + V(0, 0, .2)) * .014, .0045, thorn, n, nu=5, nv=3)
        for i, (y, way, reach) in enumerate(((.0, 20, .30), (-.045, -8, .31), (-.09, -36, .29))):
            n = f'l{sg}{i}'; B, M, C, P_, T = walker(b, sg, n, (.080, y, z - .022), way, reach, .150, .0165, leg, (i % 2 + (sg > 0)) * PI + i * .3, fine(60), thick=.6)
            for q in range(4): c = B + (M - B) * (.3 + .2 * q); spike(b, c + V(0, 0, .012), V(sg * .012, 0, .014), .004, thorn, n, nu=4, nv=3)
        e = V(sg * .040, .082, z + .012); limb(b, [e, e + V(sg * .010, .012, .004)], .010, .010, arm, nv=6); eye(b.hard, e + V(sg * .013, .015, .006), .0145, (sg * .7, .8, .35), '#6d6a48', pupil=.55, white='#4a4633')
        feeler(b, [(sg * .055, .075, z), (sg * .12, .20, z + .055), (sg * .25, .26, z + .085), (sg * .36, .18, z + .07), (sg * .42, .06, z + .05)], .0042, plain('#6a4a2a', '#3a2a1c', 60), f'an{sg}', phase=sg, amp=.16, nv=38); feeler(b, [(sg * .020, .115, z - .008), (sg * .028, .150, z + .01), (sg * .035, .175, z + .008)], .003, plain('#8a6a3a'), f'am{sg}', phase=sg * 2, nv=8)
        limb(b, [(sg * .020, .075, z - .020), (sg * .026, .120, z - .035), (sg * .018, .135, z - .055)], .009, .008, arm, nv=9)
    return b.build('black-squat-lobster', none('#40301f'), bump=1.1, rough=.5, faces=(25000, 6200, 1180))


# --- slugs ----------------------------------------------------------------------------------------------
@life('spotted-sea-hare')
def _():
    # Aplysia punctata: a soft, humped body on a narrow foot, a long neck, two rolled tentacles like the ears of a hare, two wide flaps beside the mouth,
    # and two tall wavy wings of skin (parapodia) that fold together over the back. Red-brown with a fine dark net and groups of white spots.
    b = Body(); back, light, dark = hexc('#5e3524'), hexc('#8a5f3c'), hexc('#2b1712')
    b.joint('neck', (0, .06, .11), (0, 0, 1), amp=.16); b.joint('head', (0, .24, .11), (.35, 0, 1), 'neck', amp=.18, phase=-.9); lead = [(.56, .70, 'neck'), (.74, .84, 'head')]
    b.loft([(0, -.485, .024), (0, -.37, .10), (0, -.19, .165), (0, -.01, .150), (0, .16, .112), (0, .31, .100), (0, .43, .062)], [(0, .012), (.1, .05), (.25, .112), (.38, .130), (.52, .105), (.68, .062), (.84, .052), (.95, .042), (1, .022)], [(0, .012), (.1, .062), (.25, .140), (.38, .155), (.52, .112), (.68, .070), (.84, .056), (.95, .040), (1, .018)], move=lead, tag='body', nv=90, nu=40)
    b.loft([(0, -.50, .012), (0, -.2, .020), (0, .1, .026), (0, .30, .034), (0, .40, .040)], [(0, .012), (.2, .062), (.6, .054), (1, .030)], [(0, .010), (.4, .022), (.7, .032), (1, .036)], move=[(.64, .78, 'neck'), (.82, .95, 'head')], tag='foot'); b.ball((0, -.185, .295), (.070, .115, .045), tag='mantle')
    for sg in (1, -1):
        b.loft([(sg * .022, .405, .075), (sg * .055, .455, .072), (sg * .098, .492, .078)], [(0, .020), (.5, .028), (1, .022)], [(0, .020), (.5, .012), (1, .006)], move=[(-2, -1, 'head')], up=(-sg * .5, .2, 1), tag='flap')
        e = V(sg * .024, .290, .148); b.joint(f'ear{sg}', e, (1, 0, sg * .2), 'head', amp=.16, phase=sg * .7); b.loft([e - V(0, 0, .02), e + V(sg * .012, .002, .045), e + V(sg * .030, -.012, .090), e + V(sg * .042, -.010, .130)], [(0, .016), (.4, .012), (.75, .0135), (1, .006)], [(0, .015), (.4, .011), (.75, .008), (1, .004)], move=[(-2, -1, 'head'), (.1, .35, f'ear{sg}')], tag='ear', nu=20, nv=50)
        eye(b.hard, (sg * .035, .325, .147), .0048, (sg * .7, .4, .6), '#0c0a0a', pupil=.8, white='#0a0808')
    def skin(p, n):
        c = mix(np.broadcast_to(back, p.shape), light, sstep(.4, .7, fbm(p, 6, 3)) * .8); net = np.abs(fbm(p, 34, 5, 3) - .5); c = mix(c, dark, (1 - sstep(.0, .055, net)) * .55); c = mix(c, light, sstep(.1, -.6, n[..., 2]) * .4)
        group = sstep(.46, .60, fbm(p, 9, 11)); c = mix(c, hexc('#e3d6c6'), (1 - sstep(.20, .32, cells(p, 46, 2))) * group * .92); c = mix(c, hexc('#1c0e0c'), (1 - sstep(.13, .20, cells(p, 17, 8))) * .8)
        for q, a in ((b.near(p, 'ear'), .8), (b.near(p, 'flap'), .8)): c = mix(c, hexc('#a07b6c'), (1 - sstep(1.1, 1.5, q[0])) * sstep(a, 1, q[1]) * .7)
        return c
    for sg in (1, -1):  # the wings of skin
        u = np.linspace(0, 1, 76); v = np.linspace(0, 1, 18); y = .085 - .47 * u; tall = curve([(0, .02), (.10, .09), (.30, .165), (.65, .175), (.88, .13), (1, .03)], u); root = curve([(0, .055), (.3, .098), (.65, .094), (1, .035)], u); low = curve([(0, .165), (.3, .235), (.65, .240), (1, .150)], u)
        wave = np.sin(u * 15 + sg) * .020 + np.sin(u * 8.5 + sg * 2) * .016 + np.sin(u * 37) * .004; x = root[:, None] - .042 * np.sin(v * PI * .62)[None] + wave[:, None] * v[None]**1.7 + .028 * v[None]**2.5; z = low[:, None] - .035 + tall[:, None] * v[None] * (1 + .10 * np.sin(u * 16)[:, None] * v[None]); Y = y[:, None] + .014 * v[None] * np.cos(u * 15 + sg)[:, None]
        P = np.stack([sg * x, np.broadcast_to(Y, x.shape), z], -1); n = f'wing{sg}'; b.joint(n, (sg * .09, -.15, .22), (0, 1, 0), amp=.13, phase=0 if sg > 0 else PI, bias=sg * .02, freq=2.); k = b.joints.at(n); vv = np.broadcast_to(v, (76, 18)).ravel()
        for side in (0, 1):  # an outside and a paler inside
            Q = P + V(-sg * .006, 0, 0) * side * np.sin(v * PI)[None, :, None]; grid(b.hard, Q, lambda p, u, v, side=side: mix(mix(skin(p, np.broadcast_to(V(1, 0, .2), p.shape)), hexc('#a8705a'), side * .55), hexc('#c9b8b4'), sstep(.93, .985, v) * .85), fine(40), lambda p: np.stack([0 * vv, 0 * vv + k, sstep(.05, .5, vv)], -1))
    return b.build('spotted-sea-hare', skin, voxel=.0042, soft=4, bump=.8, rough=.32, relief=lambda p, n: fbm(p, 34, 5, 3) * .6 + fbm(p, 110, 3) * .3)


@life('grey-sea-slug')
def _():
    # Aeolidia papillosa: the largest British sea slug with cerata, which are hundreds of soft, flat, grey-brown fingers with white tips. They lie in rows
    # along both sides and leave the middle of the back bare. Two pairs of tentacles, and a white V on the front of the head.
    def make(level):
        b = Body(); g = np.random.default_rng(14)
        b.loft([(0, -.49, .012), (0, -.36, .035), (0, -.15, .058), (0, .1, .062), (0, .28, .058), (0, .385, .045)], [(0, .010), (.12, .045), (.4, .088), (.7, .088), (.9, .068), (1, .040)], [(0, .008), (.12, .028), (.4, .055), (.7, .056), (.9, .044), (1, .026)], tag='body', nu=36, nv=70)
        b.loft([(0, -.5, .008), (0, -.2, .010), (0, .15, .010), (0, .33, .010), (0, .39, .012)], [(0, .008), (.3, .088), (.7, .098), (.92, .080), (1, .045)], [(0, .006), (1, .009)], tag='foot', nu=30)
        for sg in (1, -1):
            b.loft([(sg * .050, .335, .012), (sg * .095, .350, .011), (sg * .135, .330, .010)], [(0, .020), (1, .006)], .007, tag='foot', nu=14, nv=24)
            b.loft([(sg * .032, .365, .052), (sg * .070, .430, .060), (sg * .115, .480, .050), (sg * .150, .500, .056)], [(0, .020), (.5, .0125), (1, .004)], tag='mouth', nu=16, nv=30)
            b.loft([(sg * .030, .262, .100), (sg * .045, .268, .145), (sg * .066, .262, .188)], [(0, .017), (.5, .012), (1, .005)], tag='horn', nu=16, nv=30); eye(b.hard, (sg * .036, .235, .108), .005, (sg, 0, 1), '#0c0a0a', pupil=.8, white='#0a0808')
        def cerata(p, t, a): c = mix(flat('#a98a72', p), hexc('#83695a'), sstep(.1, .45, t) * (.5 + .7 * fbm(p, 22, 3))); c = mix(c, hexc('#d6cbb9'), (1 - sstep(.2, .34, cells(p, 70, 5))) * .5); return mix(c, hexc('#e6dfd2'), sstep(.76, .92, t))
        rows, per, fat = ((28, 9, 1.32), (19, 6, 1.85), (10, 3, 3.))[level]
        for sg in (1, -1):
            for i in range(rows):
                k = (i + .4) / rows; y = .325 - .77 * k; w = float(curve([(-.5, .012), (-.36, .05), (-.15, .088), (.1, .090), (.28, .075), (.385, .05)], np.array([y]))[0]); bare = .30 + .28 * math.exp(-((y - .24) / .12)**2) - .22 * sstep(.05, -.35, y)
                for j in range(per):
                    q = bare + (1.22 - bare) * (j + .5) / per + g.normal(0, .02); low = max(0, q - .97); q = min(.97, q); x = w * q; z = .062 - low * .14 + .050 * math.sqrt(max(0, 1 - q * q)) * min(1, w / .08) - .03 * sstep(-.2, -.48, y); L = g.uniform(.105, .14) * (1 - .35 * q**3) * (.62 + .5 * math.sin(PI * min(1, k + .16)))
                    d = norm(V(sg * (.25 + .95 * q), -.75 - .35 * (1 - q) + 1.0 * max(0, y - .20) * 5, .75 - .62 * q - low * 2) + g.normal(0, .13, 3)); c = V(sg * x, y - j * .006 + g.normal(0, .004), z); e = c + d * L + V(0, 0, -.12 * L * q); e[2] = max(e[2], .012)
                    b.hard.tube([c - d * .006, c + d * L * .5 + V(0, 0, .006), e], [(0, .0062 * fat), (.45, .0085 * fat), (.8, .0062 * fat), (1, .0012 * fat)], cerata, nu=(5, 5, 4)[level], nv=(6, 5, 4)[level], flat=.62)
        def skin(p, n):
            c = mix(flat('#b48a72', p), hexc('#8a6455'), sstep(.38, .65, fbm(p, 12, 3))); c = mix(c, hexc('#d9cdbd'), (1 - sstep(.16, .28, cells(p, 60, 4))) * .7); c = mix(c, hexc('#d3bfae'), sstep(.2, -.3, n[..., 2]) * .8)
            v = np.abs(np.abs(p[..., 0]) - (.012 + (.375 - p[..., 1]) * -.10 + .018)); mark = (1 - sstep(.008, .016, np.abs(np.abs(p[..., 0]) - .46 * np.clip(p[..., 1] - .285, 0, 1)))) * (p[..., 1] > .285) * (n[..., 2] > 0); c = mix(c, hexc('#f1ece2'), mark * .65)
            h, t = b.near(p, 'horn'); c = mix(c, mix(flat('#7a5a4c', p), hexc('#d9cbb8'), sstep(.75, 1, t)), 1 - sstep(1.1, 1.5, h)); h, t = b.near(p, 'mouth'); return mix(c, hexc('#d9d6d0'), (1 - sstep(1.1, 1.5, h)) * sstep(.2, .7, t))
        return b, skin
    obs = []
    for i, (f, s) in enumerate(((21500, 2048), (5600, 1024), (1150, 256))): b, skin = make(i); obs.append(b.build('grey-sea-slug', skin, voxel=.0045, soft=4, faces=(f,), sizes=(s,), bump=.7, rough=.35))
    lib.lower.clear(); lib.lower.extend(obs[1:]); return obs[0]


# --- fish -----------------------------------------------------------------------------------------------
class Fish(Body):
    """A fish as one skin. wide, high, line: tables from the nose (0) to the root of the tail (1): half its width and height, and the height of its middle line."""

    def __init__(self, wide, high, line, long=.8, power=2.1):
        super().__init__(); self.t = wide, high, line; self.long = long; t = np.linspace(0, 1, 60); self.loft([(0, .5 - long * k, z) for k, z in zip(t, curve(line, t))], wide, high, power=power, nu=56, nv=150, tag='body')

    def on(self, s, a, sink=0.):
        """A point of the skin. a: the angle from the top, to the right."""
        w, h, c = [float(curve(q, np.array([s]))[0]) for q in self.t]; return V(w * math.sin(a) * (1 - sink), .5 - self.long * s, h * math.cos(a) * (1 - sink) + c)

    def s(self, p): return (.5 - p[..., 1]) / self.long

    def round(self, p, sg=None):
        """The angle of points from the top: 0 on the back, PI on the belly."""
        return np.arccos(np.clip((p[..., 2] - curve(self.t[2], self.s(p).ravel()).reshape(p.shape[:-1])) / np.maximum(curve(self.t[1], np.clip(self.s(p), 0, 1).ravel()).reshape(p.shape[:-1]), 1e-3), -1, 1))

    def mouth(self, y, w, z, r, droop=0., gap=.35):
        """Two lips round the front of the head. y: how far back the corners are, w: half the width, z: the height of the slit, r: how thick (upper, lower)."""
        for k, q in ((1, r[0]), (-1, r[1])):
            a = np.linspace(-1, 1, 9); P = [V(w * math.sin(t * PI / 2 * .98), .5 - y * (1 - math.cos(t * PI / 2 * .98)) - q * .25, z + k * q * (1 - gap) - droop * abs(t)**2.5) for t in a]; self.loft(P, [(0, q * .45), (.15, q * .8), (.5, q), (.85, q * .8), (1, q * .45)], tag='upper' if k > 0 else 'lower', nu=16, nv=60)
        self.slit = y, w, z, droop; return self

    def cut(self, p, wide=.0035):
        """1 in the slit of the mouth."""
        y, w, z, droop = self.slit; back = (.5 - p[..., 1]) / y; return (1 - sstep(wide * .5, wide, np.abs(p[..., 2] - z + droop * np.clip(np.abs(p[..., 0]) / w, 0, 1)**2.5))) * (1 - sstep(.95, 1.1, back))

    def gill(self, p, s0, bow=.06, wide=.012):
        """1 on the edge of the gill cover, a curve that bulges backwards behind the head."""
        a = self.round(p); d = self.s(p) - (s0 + bow * np.sin(np.clip((a - .45) / 2.1, 0, 1) * PI)); return np.exp(-(d / wide)**2) * sstep(.45, .8, a) * (1 - sstep(2.4, 2.8, a)), d

    def crest(self, s0, s1, high, paint, rays, a=0., lean=.5, wave=.006, sink=.10, jag=.0, n=70, nv=12):
        """A fin along the back (a=0) or the belly (a=PI). high: a table along its base. jag: how far the spines stand out of its edge."""
        u = np.linspace(0, 1, n); v = np.linspace(0, 1, nv); base = np.array([self.on(s0 + (s1 - s0) * k, a, sink) for k in u]); H = curve(high, u) * (1 + jag * (np.abs(np.cos(u * rays * PI))**3 - .4)); up = -1 if a > 1 else 1; q = u[:, None]
        P = base[:, None] + np.stack([wave * np.sin(u * 9 + a)[:, None] * v**1.5, -lean * H[:, None] * v**1.3, up * H[:, None] * v], -1); grid(self.hard, P, lambda p, u, v: paint(p, u, v, np.abs(np.cos(u * rays * PI))), lambda p, u, v: sstep(.45, 1, np.abs(np.cos(u * rays * PI))) * .17); return self

    def fan(self, root, along, across, a0, a1, long, paint, rays, start=.02, cup=0., curl=0., jag=.03, n=50, nv=14, joint=None):
        """A fin that spreads like a fan, from the angle a0 to a1 between `along` and `across`. long: a table over the angle. cup: how far the ends bend out of its plane."""
        A, B = norm(along), norm(across); N = np.cross(A, B); u = np.linspace(0, 1, n); v = np.linspace(0, 1, nv); th = a0 + (a1 - a0) * u; D = np.cos(th)[:, None] * A + np.sin(th)[:, None] * B; L = curve(long, u) * (1 + jag * (np.abs(np.cos(u * rays * PI)) - .5))
        P = np.asarray(root) + D[:, None] * (start + L[:, None] * v)[..., None] + N * (cup * v**2 + curl * np.sin(u * PI * 3)[:, None] * v**2)[..., None]; grid(self.hard, P, lambda p, u, v: paint(p, u, v, np.abs(np.cos(u * rays * PI))), lambda p, u, v: sstep(.45, 1, np.abs(np.cos(u * rays * PI))) * .17); return self


def rays(web, bone, spots=None, edge=None):
    """The paint of a fin: skin between darker or paler rays. spots: (colour, scale, size). edge: (colour, from where)."""
    def f(p, u, v, r):
        c = mix(np.broadcast_to(hexc(web), p.shape), hexc(bone), sstep(.55, 1., r) * .45) * (.72 + .5 * fbm(p, 26))[..., None]
        if spots: c = mix(c, hexc(spots[0]), (1 - sstep(.10, .20, cells(p, spots[1], 4) + .22 - spots[2] + (fbm(p, 17, 6) - .5) * .5)) * .75)
        if edge: c = mix(c, hexc(edge[0]), sstep(edge[1] - .05, edge[1] + .05, v))
        return c
    return f


def scales(b, k=95, much=1.):
    """Small scales that overlap, for the relief of a fish."""
    def f(p, n):
        a = p[..., 1] * k; q = b.round(p) * k * .085 + .5 * (np.floor(a) % 2); return np.sqrt(np.clip(1 - ((a % 1)**2 * .8 + ((q % 1 - .5) * 1.7)**2), 0, 1)) * .7 * much * sstep(.22, .34, b.s(p)) + fbm(p, 50, 3) * .3
    return f


@life('common-rock-goby')
def _():
    # Gobius paganellus: a stout goby with a round head, thick lips, fat cheeks and large eyes close together near the top. Two fins on the back, the first with
    # a pale orange band along its top. Loose hair-like rays at the top of each side fin, and a sucker made of the belly fins. Dark brown with paler saddles.
    b = Fish([(0, .026), (.02, .046), (.06, .064), (.13, .081), (.21, .094), (.30, .088), (.42, .072), (.6, .054), (.8, .032), (1, .017)], [(0, .024), (.02, .038), (.06, .053), (.13, .069), (.21, .077), (.30, .079), (.42, .078), (.6, .064), (.8, .045), (1, .038)], [(0, -.012), (.06, -.004), (.15, 0), (.3, .002), (.6, 0), (1, .002)])
    b.mouth(.075, .052, -.016, (.0125, .0115), droop=.012)
    for sg in (1, -1):
        b.ball((sg * .058, .335, -.022), (.036, .060, .036)); e = V(sg * .037, .397, .049); b.ball(e - V(sg * .006, 0, .006), .0235); eye(b.hard, e + V(sg * .003, 0, .001), .0198, (sg * .85, .22, .42), '#a5562c', pupil=.40, white='#2a1c16')
        b.loft([(sg * .020, .452, .026), (sg * .023, .460, .038)], .0048, nu=10, nv=10)
        for k in range(4): spike(b, (sg * .023, .459, .037), V(sg * (.004 + .004 * k), .004 * (k - 1.5), .013), .0018, plain('#4a3626'), nu=4, nv=3)
    fin = rays('#5a4431', '#2d2119', ('#b7a07c', 40, .30))
    b.crest(.315, .465, [(0, .078), (.2, .092), (.7, .080), (1, .035)], rays('#54402f', '#2a1e17', ('#a8906a', 38, .26), ('#d98a35', .84)), 6, lean=.45, jag=.10, n=40); b.crest(.49, .93, [(0, .066), (.12, .080), (.6, .076), (.92, .060), (1, .034)], fin, 14, lean=.55, jag=.05); b.crest(.565, .915, [(0, .040), (.15, .056), (.7, .054), (1, .030)], rays('#4a3a2e', '#2b211a'), 12, PI, lean=.7, jag=.05)
    b.fan((0, -.262, .002), (0, -1, 0), (0, 0, 1), -.62, .62, [(0, .152), (.2, .194), (.5, .212), (.8, .194), (1, .152)], fin, 15, start=.018, cup=.006, n=92, jag=.02)
    for sg in (1, -1):
        r = b.on(.275, sg * 1.62, .06); b.fan(r, (sg * .62, -1, -.10), (sg * -.12, .10, 1), -1.05, 1.0, [(0, .10), (.25, .145), (.6, .165), (1, .135)], rays('#6a5038', '#33261c', ('#b09870', 42, .26)), 19, start=.014, cup=-sg * .012)
        for k in range(6): d = norm(V(sg * .45, -.8 + .08 * k, .55 + .12 * k)); c = r + V(0, 0, .012); b.hard.tube([c + d * .03, c + d * .09, c + d * (.135 + .008 * k)], [(0, .0016), (1, .0004)], plain('#8a7050'), nu=4, nv=6)
    b.fan(b.on(.245, PI, .02) - V(0, 0, .001), (0, -1, -.16), (1, 0, 0), -1.25, 1.25, [(0, .055), (.5, .105), (1, .055)], rays('#8a765c', '#4a3b2d'), 11, start=.012, cup=-.022)
    def paint(p, n):
        s, a = b.s(p), b.round(p); m = fbm(p, 11, 3); c = mix(flat('#71563c', p), hexc('#38271d'), sstep(.36, .60, m)); saddle = sstep(.25, .75, np.sin(s * 2 * PI * 7.2 + 1.2 + (fbm(p, 8, 7) - .5) * 4)) * sstep(.24, .36, s) * (1 - sstep(1.2, 2.0, a)); c = mix(c, hexc('#a48c66'), saddle * sstep(.38, .62, fbm(p, 24, 5)) * .75)
        c = mix(c, hexc('#a68c66'), (1 - sstep(.2, .42, cells(p, 27, 9))) * .6); c = mix(c, hexc('#231813'), (1 - sstep(.2, .36, cells(p, 21, 3))) * .55); side = np.exp(-((a - 1.55) / .17)**2) * sstep(.3, .36, s) * sstep(-.2, .4, np.sin(s * 2 * PI * 11)); c = mix(c, hexc('#17100d'), side * .7)
        c = mix(c, hexc('#a08a6c'), sstep(1.9, 2.7, a) * .8); g_, d = b.gill(p, .225); c = c * (1 - .65 * g_)[..., None]; c = mix(c, hexc('#8a6e4c'), (1 - sstep(.10, .2, cells(p, 60, 2))) * .5 * (s < .25)); u, _t = b.near(p, 'upper'); c = mix(c, hexc('#7a6146'), (1 - sstep(1., 1.3, u)) * .45); return mix(c, hexc('#120b09'), b.cut(p, .005))
    sc = scales(b, 105); return b.build('common-rock-goby', paint, voxel=.0040, soft=2, relief=lambda p, n: sc(p, n) - b.cut(p, .005) * 1.2 - b.gill(p, .225)[0] * .9, bump=1., rough=.55)


@life('tompot-blenny')
def _():
    # Parablennius gattorugine: a deep-fronted blenny with a steep face, thick pale lips, large red eyes high on the head, and one branched, feathery tentacle over
    # each eye. One long fin along the back, two thin finger-like belly fins to prop on, and seven or more dark bars over red-brown skin with a pale net.
    b = Fish([(0, .034), (.015, .050), (.05, .064), (.11, .076), (.19, .083), (.30, .079), (.45, .060), (.65, .038), (.85, .020), (1, .011)], [(0, .036), (.015, .054), (.05, .078), (.11, .102), (.19, .118), (.30, .122), (.45, .106), (.65, .078), (.85, .050), (1, .036)], [(0, -.034), (.05, -.018), (.12, -.004), (.2, 0), (.45, .004), (.8, .012), (1, .014)], long=.82)
    b.mouth(.085, .054, -.044, (.0150, .0140), droop=.004); g = np.random.default_rng(4); orange = lambda p, t, a: mix(flat('#8f3a18', p), hexc('#d9803a'), t)
    for sg in (1, -1):
        e = V(sg * .049, .412, .060); b.ball(e - V(sg * .010, .002, .004), .029); eye(b.hard, e + V(sg * .002, .002, .001), .0228, (sg * .93, .30, .12), '#a63a26', pupil=.52, white='#d9a58c'); b.ball((sg * .052, .345, -.040), (.034, .062, .048))
        # The tentacle over the eye, with side branches along both edges.
        c = V(sg * .040, .408, .086); f = V(sg * .035, -.010, .088); b.hard.tube([c, c + f * .5, c + f], [(0, .0062), (.6, .0042), (1, .0008)], orange, nu=6, nv=9)
        for i in range(9):
            k = .16 + .80 * i / 9; s_ = 1 if i % 2 else -1; q = c + f * k; l = .034 * (1 - .55 * k); d = norm(V(sg * .25, s_ * .9, .75) + g.normal(0, .12, 3)); b.hard.tube([q, q + d * l * .5, q + d * l + V(0, 0, l * .25)], [(0, .0030), (.5, .0022), (1, .0006)], orange, nu=5, nv=5)
        for i in range(4): spike(b, (sg * .022, .468, .014), V(sg * .006 * (i - 1), .006, .014 - .001 * i), .0018, orange, nu=4, nv=3)
    def fin(p, u, v, r): c = mix(flat('#7a3c24', p), hexc('#3a1d16'), sstep(-.1, .5, np.sin((.5 - p[..., 1]) * 2 * PI * 10.5 + v * 2)) * .8); c = mix(c, hexc('#c98a58'), sstep(.7, 1., r) * .35); c = mix(c, hexc('#d9b48c'), (1 - sstep(.18, .3, cells(p, 48, 3))) * .5); return mix(c, hexc('#a8502c'), sstep(.88, .96, v) * .5) * (.75 + .45 * fbm(p, 24))[..., None]
    b.crest(.185, .975, [(0, .066), (.06, .092), (.25, .088), (.42, .068), (.50, .078), (.70, .088), (.92, .066), (1, .020)], fin, 33, lean=.42, jag=.05, n=110, wave=.008); b.crest(.46, .965, [(0, .032), (.15, .052), (.7, .056), (.95, .040), (1, .016)], lambda p, u, v, r: mix(fin(p, u, v, r), hexc('#4a251a'), .35), 21, PI, lean=.55, jag=.07, n=66)
    b.fan((0, -.285, .014), (0, -1, 0), (0, 0, 1), -.55, .55, [(0, .146), (.25, .174), (.5, .182), (.75, .174), (1, .146)], fin, 11, start=.018, cup=.008, n=78, jag=.02)
    for sg in (1, -1):
        r = b.on(.235, sg * 2.0, .05); b.fan(r, (sg * .75, -1, -.25), (sg * .05, .25, 1), -1.15, 1.0, [(0, .125), (.3, .165), (.65, .160), (1, .110)], fin, 14, start=.016, cup=-sg * .015, jag=.05, n=72)
        for k in range(2): c = b.on(.165, sg * (2.72 + .16 * k), .05); b.hard.tube([c, c + V(sg * (.016 + .016 * k), .018, -.040), c + V(sg * (.026 + .028 * k), .020 - .022 * k, -.072), c + V(sg * (.030 + .036 * k), .004 - .035 * k, -.080)], [(0, .0078), (.6, .0052), (1, .0018)], lambda p, t, a: mix(flat('#b0683c', p), hexc('#dcb48a'), t), nu=8, nv=12)
    def paint(p, n):
        s, a = b.s(p), b.round(p); c = mix(flat('#8a4a2c', p), hexc('#6d3420'), sstep(.4, .65, fbm(p, 8, 3))); bar = sstep(-.15, .35, np.sin(s * 2 * PI * 8.0 - .6 + (fbm(p, 9, 6) - .5) * 2.6)) * sstep(.17, .25, s) * (1 - sstep(1.9, 2.6, a)); c = mix(c, hexc('#33190f'), bar * .85)
        # The pale net: thin lines between small cells.
        q = p * V(1, 1, 1); d1 = cells(q, 58, 12); line = sstep(.55, .74, d1); c = mix(c, hexc('#d9b48c'), line * (.75 - .25 * bar) * sstep(.10, .2, s)); wig = 1 - sstep(.0, .05, np.abs(fbm(p, 26, 9, 2) - .5)); c = mix(c, hexc('#ecd3a8'), wig * .7 * (1 - sstep(.18, .24, s)) * sstep(.02, .05, s))
        c = mix(c, hexc('#c98a50'), sstep(2.0, 2.7, a) * .75); g_, d = b.gill(p, .190, .055); c = c * (1 - .6 * g_)[..., None]
        for t_, col in (('upper', '#c9a08a'), ('lower', '#b9a5a5')): u, _t = b.near(p, t_); c = mix(c, hexc(col), (1 - sstep(1.0, 1.3, u)) * .75)
        return mix(c, hexc('#190c08'), b.cut(p, .005))
    return b.build('tompot-blenny', paint, voxel=.0040, soft=2, relief=lambda p, n: fbm(p, 46, 3) * .6 + sstep(.5, .7, cells(p, 58, 12)) * .25 - b.cut(p, .005) * 1.2 - b.gill(p, .190, .055)[0] * .9, bump=.8, rough=.52)


@life('worm-pipefish')
def _():
    # Nerophis lumbriciformis: a smooth, dark, worm-like pipefish. A short snout that turns up at the end, pale marks on the cheek and throat, one small fin
    # on the back, and a tail that ends in a point, with no tail fin or side fins.
    b = Body(); y = lambda s: .5 - s; bend = lambda s: .016 * math.sin(s * 9.5) * min(1, s * 4); line = [(0, .0215), (.02, .0165), (.045, .008), (.07, .003), (.12, .0), (1, 0)]
    t = np.linspace(0, 1, 90); b.loft([(bend(k), y(k), z) for k, z in zip(t, curve(line, t))], [(0, .0052), (.008, .0056), (.028, .0050), (.045, .0078), (.062, .0110), (.085, .0128), (.14, .0142), (.35, .0165), (.48, .0150), (.62, .0100), (.85, .0055), (1, .0012)], [(0, .0062), (.008, .0074), (.028, .0068), (.045, .0095), (.062, .0122), (.085, .0136), (.14, .0148), (.35, .0170), (.48, .0155), (.62, .0100), (.85, .0055), (1, .0012)], tag='body', nu=32, nv=420, power=2.3)
    for sg in (1, -1): e = V(sg * .0078 + bend(.05), y(.050), .0105); b.ball(e - V(sg * .002, 0, 0), .0066); eye(b.hard, e + V(sg * .0010, 0, .0003), .0053, (sg, .1, .12), '#8f7a4a', pupil=.42, white='#3a2a20')
    u = np.linspace(0, 1, 40); v = np.linspace(0, 1, 8); s0 = .33 + .115 * u; h = curve([(0, .006), (.2, .021), (.75, .021), (1, .008)], u); P = np.stack([np.array([bend(k) for k in s0])[:, None] + .002 * np.sin(u * 14)[:, None] * v, (.5 - s0)[:, None] - .006 * v, .014 + h[:, None] * v], -1); ray = lambda u: np.abs(np.cos(u * 26 * PI))
    grid(b.hard, P, lambda p, u, v: mix(flat('#a3966c', p), hexc('#5f5535'), sstep(.5, .95, ray(u)) * .8), lambda p, u, v: ray(u))
    def paint(p, n):
        s = .5 - p[..., 1]; x = p[..., 0] - .016 * np.sin(s * 9.5) * np.minimum(1, s * 4); c = mix(flat('#46311f', p), hexc('#2c2016'), sstep(.38, .62, fbm(p * V(1, .3, 1), 40, 3))); c = mix(c, hexc('#5c5a2c'), sstep(.45, .65, fbm(p, 9, 6)) * .5); c = mix(c, hexc('#6f5a3a'), sstep(-.1, -.8, n[..., 2]) * .6)
        ring = np.abs((s * 62) % 1 - .5) * 2; c = c * (1 - .22 * sstep(.86, 1, ring))[..., None]; c = mix(c, hexc('#cfc79a'), (1 - sstep(.13, .22, cells(p, 105, 5))) * .75)
        low = np.exp(-((n[..., 2] + .55) / .42)**2); c = mix(c, hexc('#dcd3a6'), low * sstep(.0, .5, np.sin(s * 2 * PI * 62)) * sstep(.03, .05, s) * (1 - sstep(.12, .17, s)) * .9); c = mix(c, hexc('#dcd3a6'), np.exp(-(((s - .066) / .005)**2 + ((n[..., 2] - .1) / .4)**2)) * .85); c = mix(c, hexc('#7d6a45'), 1 - sstep(.012, .03, s))
        z = p[..., 2] - .0225; return mix(c, hexc('#120c08'), (1 - sstep(.0008, .0018, np.abs(z + .0005 + s * .3))) * (1 - sstep(.006, .009, s)))
    return b.build('worm-pipefish', paint, voxel=.0018, soft=2, relief=lambda p, n: sstep(.5, 1, np.abs(((.5 - p[..., 1]) * 62) % 1 - .5) * 2) * .5 + fbm(p, 120, 3) * .5, bump=.7, rough=.3)


@life('cornish-sucker')
def _():
    # Lepadogaster purpurea: a flat, wedge-shaped clingfish with a broad head, a long flat snout like the bill of a duck, a small fringed tentacle in front of each eye
    # and two bright blue eye-spots with dark rings behind the head. The belly fins form a sucker. The back, tail and belly fins join, and are red.
    b = Fish([(0, .034), (.015, .043), (.05, .047), (.085, .050), (.13, .068), (.20, .098), (.28, .112), (.36, .106), (.48, .076), (.65, .048), (.85, .028), (1, .019)], [(0, .008), (.015, .012), (.05, .017), (.085, .024), (.13, .038), (.20, .052), (.28, .060), (.36, .061), (.48, .056), (.65, .046), (.85, .034), (1, .028)], [(0, -.022), (.05, -.017), (.12, -.006), (.25, .004), (.5, .004), (1, .004)], long=.84, power=2.3)
    b.mouth(.105, .043, -.027, (.0095, .0080), droop=.006, gap=.45)
    for sg in (1, -1):
        e = V(sg * .058, .383, .022); b.ball(e - V(sg * .009, 0, .003), .023); eye(b.hard, e + V(sg * .0025, .001, .0025), .0178, (sg * .85, .22, .42), '#b98a3c', pupil=.42, white='#3a1c22')
        c = V(sg * .036, .412, .022); f = V(sg * .012, .004, .046); fr = lambda p, t, a: mix(flat('#5d1f2c', p), hexc('#8a3a44'), t)
        b.hard.tube([c, c + f * .55, c + f], [(0, .0042), (.5, .0058), (1, .0010)], fr, nu=6, nv=8, flat=.5)
        for k in range(5): q = c + f * (.35 + .13 * k); b.hard.tube([q, q + V(sg * .004, (1 if k % 2 else -1) * .013, .012)], [(0, .0026), (1, .0006)], fr, nu=4, nv=3)
    red = lambda p, u, v, r: mix(mix(flat('#7c4240', p), hexc('#56292b'), sstep(.6, 1., r) * .6), hexc('#96585a'), sstep(.7, 1, v) * .4) * (.68 + .55 * fbm(p, 24))[..., None]
    b.crest(.60, 1.0, [(0, .010), (.2, .038), (.8, .052), (1, .046)], red, 18, lean=.6, jag=.04); b.crest(.70, 1.0, [(0, .010), (.25, .034), (.8, .044), (1, .040)], red, 11, PI, lean=.6, jag=.04); b.fan((0, -.292, .005), (0, -1, 0), (0, 0, 1), -.66, .66, [(0, .120), (.25, .148), (.5, .155), (.75, .148), (1, .120)], red, 13, start=.016, cup=.005, n=80, jag=.02)
    pale = rays('#8d5a5c', '#5a2c34')
    for sg in (1, -1): b.fan(b.on(.335, sg * 1.85, .06), (sg * .95, -1, -.28), (sg * .1, .2, 1), -1.0, .85, [(0, .060), (.4, .095), (1, .070)], pale, 16, start=.014, cup=-sg * .01)
    # The sucker: a soft oval rim round a hollow, under the chest.
    a = np.linspace(0, 2 * PI, 33); b.loft([(.056 * math.sin(t), .225 + .080 * math.cos(t), -.060) for t in a], .0095, .0085, tag='sucker', nu=14, nv=100); grid(b.hard, np.stack([np.sin(a)[:, None] * .054 * np.linspace(1, .01, 6), .225 + np.cos(a)[:, None] * .078 * np.linspace(1, .01, 6), np.broadcast_to(-.0595 - .003 * np.linspace(1, 0, 6), (33, 6))], -1), lambda p, u, v: mix(flat('#b58a86', p), hexc('#e0c4bc'), 1 - sstep(.2, .35, cells(p, 70, 3))))
    def paint(p, n):
        s, a = b.s(p), b.round(p); x = np.abs(p[..., 0]); up = n[..., 2] > -.1; c = mix(flat('#8a5648', p), hexc('#64302f'), sstep(.35, .62, fbm(p, 12, 3))); c = mix(c, hexc('#4a1c26'), (1 - sstep(.24, .36, cells(p * V(1, 1, .5), 34, 5))) * sstep(.36, .46, s) * .85); c = mix(c, hexc('#a0555a'), (1 - sstep(.02, .10, s)) * .6)
        # pale blue lines that run back from the eyes, and across between them
        w = fbm(p, 9, 8); f1 = np.abs(np.sin((a * 7.5 + s * 9 + (w - .5) * 5))); c = mix(c, hexc('#a9b9dc'), (1 - sstep(.0, .16, f1)) * sstep(.13, .17, s) * (1 - sstep(.33, .42, s)) * sstep(.35, .7, a) * up * .7); bar = np.exp(-((s - .150 - x * .5) / .0055)**2) + np.exp(-((s - .182 + x * .4) / .005)**2); c = mix(c, hexc('#b9c3df'), np.clip(bar, 0, 1) * (x < .05) * (p[..., 2] > .02) * .5)
        d = np.hypot((x - .036) / .85, (.5 - p[..., 1]) - .84 * .268); top = p[..., 2] > .02; c = mix(c, hexc('#d9b0a4'), np.exp(-((d - .0275) / .0032)**2) * top * .8); c = mix(c, hexc('#240c16'), (1 - sstep(.020, .025, d)) * top); c = mix(c, hexc('#1f7ae0'), (1 - sstep(.0075, .0105, d + (fbm(p, 90, 3) - .5) * .008)) * top)
        c = mix(c, hexc('#cfa09a'), sstep(1.9, 2.5, a) * .85); g_, _d = b.gill(p, .30, .05); c = c * (1 - .45 * g_)[..., None]; q, _t = b.near(p, 'sucker'); c = mix(c, hexc('#d9b4aa'), (1 - sstep(1.1, 1.4, q)) * .8); return mix(c, hexc('#2a0f12'), b.cut(p, .0035))
    return b.build('cornish-sucker', paint, voxel=.0038, soft=2, relief=lambda p, n: fbm(p, 60, 3) * .8 - b.cut(p, .0035) * 1. - b.gill(p, .30, .05)[0] * .7, bump=.8, rough=.42)

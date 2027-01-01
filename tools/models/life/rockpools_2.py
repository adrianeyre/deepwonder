"""Supporting Life for issue #348. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
import lib
from lib import curve, hexc, mix, sstep, fbm, cells, normal_map

PI = math.pi
S, UNIT = {}, {}
TEX = 1024
Z = np.array([0, 0, 1.0])


def life(name, unit='z'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def norm(v): return v / (np.linalg.norm(v) + 1e-12)


def rot(v, axis, a): return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * float(np.dot(axis, v)) * (1 - math.cos(a))


class Weed:
    """A tuft of thin sheets and tubes. Every frond shares a few painted strips of one small texture, so that each is sharp and the whole is light.
    A sheet is one layer, because the game draws both sides."""

    def __init__(self, boxes): self.v, self.f, self.t, self.n, self.boxes = [], [], [], 0, boxes

    def grid(self, P, box, u=(0, 1), v=(0, 1)):
        nu, nv = P.shape[:2]; x0, y0, x1, y1 = self.boxes[box]; pad = 5 / TEX
        u = np.linspace(*u, nu) if len(u) == 2 else np.asarray(u); v = np.linspace(*v, nv) if len(v) == 2 else np.asarray(v)
        self.v.append(P.reshape(-1, 3)); self.t.append(np.stack([np.repeat(x0 + pad + u * (x1 - x0 - 2 * pad), nv), np.tile(y0 + pad + v * (y1 - y0 - 2 * pad), nu)], -1))
        a, b = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing='ij'); k = (self.n + a * nv + b).ravel()
        self.f += np.stack([k, k + 1, k + nv + 1, k + nv], -1).tolist(); self.n += nu * nv

    def lathe(self, c, axis, prof, nu, box, v=(0, 1), wobble=None):
        """A round thing: prof is a list of (radius, height along the axis)."""
        axis = norm(np.array(axis, float)); s = norm(np.cross(axis, [0, 1, 0] if abs(axis[1]) < .8 else [1, 0, 0])); o = np.cross(axis, s); a = np.linspace(0, 2 * PI, nu + 1); r, z = np.array(prof, float).T
        k = np.ones(nu + 1) if wobble is None else wobble(a); self.grid(np.array(c, float) + (np.cos(a)[:, None, None] * s + np.sin(a)[:, None, None] * o) * r[None, :, None] * k[:, None, None] + axis * z[None, :, None], box, v=v)

    def tube(self, path, r, nu, box, v=(0, 1), flat=1.0, side=None):
        path = np.array(path, float); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; s = norm(np.cross(T[0], side if side is not None else ([0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0]))); A, B = [], []
        for t in T: s = norm(s - t * np.dot(s, t)); A.append(s); B.append(np.cross(t, s))
        a = np.linspace(0, 2 * PI, nu + 1); r = np.broadcast_to(r, len(path)); self.grid(path + np.cos(a)[:, None, None] * np.array(A) * r[None, :, None] + np.sin(a)[:, None, None] * np.array(B) * r[None, :, None] * flat, box, v=v)


def plant(name, paints, make, rough=.5, bump=1.0):
    """paints: a box of the texture (x0, y0, x1, y1) and a painter each. The painter gets how far across and along, and gives colour and height.
    make(w, level) builds High, Medium and Low, which then share one size and place."""
    col = np.zeros((TEX, TEX, 3), np.float32); hgt = np.zeros((TEX, TEX), np.float32)
    for x0, y0, x1, y1, f in paints.values():
        a, b, c, d = (int(round(q * TEX)) for q in (x0, x1, y0, y1)); pad = 5; U, V = np.meshgrid(np.clip((np.arange(a, b) + .5 - a - pad) / (b - a - 2 * pad), 0, 1), np.clip((np.arange(c, d) + .5 - c - pad) / (d - c - 2 * pad), 0, 1)); rgb, h = f(U, V); col[c:d, a:b] = np.clip(rgb, 0, 1); hgt[c:d, a:b] = h
    nrm = normal_map(hgt, bump).astype(np.float32); boxes = {k: q[:4] for k, q in paints.items()}; made = []; box = None
    for level in range(3):
        w = Weed(boxes); make(w, level); v = np.concatenate(w.v); lo, hi = v.min(0), v.max(0)
        if box is None: box = lo, hi
        v = (v - lo) / (hi - lo) * (box[1] - box[0]) + box[0]; made.append(lib.finish(name, v, w.f, np.concatenate(w.t), col, nrm, None, rough))
    lib.lower.extend(made[1:]); return made[0]


def at(U, V, a, b, seed=0): return np.stack([U * a, V * b, np.full(U.shape, seed * 7.3)], -1)
def tone(c, like): return np.broadcast_to(hexc(c), like.shape + (3,))


def fork(out, g, p, T, N, L, W, depth, s0, ds, o, first=True):
    """A flat frond that splits in two, again and again. Each strip keeps its middle line and the way it faces."""
    n = 7; C, Bs, Ns = [p], [norm(np.cross(N, T))], [N]; turn = g.normal(0, o.get('sway', .15)) / n; twist = g.normal(0, o.get('twist', .3)) / n; pull = o.get('pull', np.zeros(3))
    for _ in range(n):
        T = norm(rot(T, N, turn) + pull / n); T = norm(T + Z * .5) if p[2] < .05 and T[2] < .1 else T; N = norm(N - T * np.dot(N, T)); N = rot(N, T, twist); B = np.cross(N, T); p = p + T * L / n; C.append(p); Bs.append(B); Ns.append(N)
    out.append(dict(C=np.array(C), B=np.array(Bs), N=np.array(Ns), W=W, s=(s0, s0 + ds), last=depth == 0, first=first))
    if depth:
        for sg in (1, -1):
            a = sg * o['spread'] * g.uniform(.7, 1.3); fork(out, g, p - T * W * .5 + B * sg * W * .45 + N * sg * W * .06, rot(T, N, a), rot(N, T, g.normal(0, o.get('roll', .3))), L * o.get('long', .8) * g.uniform(.75, 1.2), W * o.get('thin', .85), depth - 1, s0 + ds, ds, o, False)
    return out


def strip(w, q, box, rows, wide, across, lift=None):
    """Turns a strip of fork() into a sheet. rows: how far along, wide: half width at each row, across: from -1 to 1, lift: height above the strip."""
    k = np.linspace(0, 1, len(q['C'])); ip = lambda A: np.stack([np.interp(rows, k, A[:, i]) for i in range(3)], -1); C, B, N = ip(q['C']), ip(q['B']), ip(q['N']); x = np.asarray(across, float)[:, None] * wide * q['W']
    P = C + B * x[..., None]
    if lift is not None: P = P + N * (lift(np.asarray(across, float)[:, None], rows) * q['W'])[..., None]
    s = q['s']; w.grid(P, box, (np.asarray(across) + 1) / 2, s[0] + (s[1] - s[0]) * np.asarray(rows))


def start(g, i, n, room, lean):
    """Where frond i of n leaves the rock, spread evenly round the tuft, and which way it grows. Fronds face every way, so the tuft is full from each side."""
    t = i * 2.39996 + g.uniform(-.3, .3); q = math.sqrt((i + .5) / n); R = np.array([math.cos(t), math.sin(t), 0]); e = lean * q * g.uniform(.75, 1.2); T = R * math.sin(e) + Z * math.cos(e); N = R * math.cos(e) - Z * math.sin(e)
    return R * room * q, T, rot(N, T, g.uniform(-1.1, 1.1)), R


def rounded(rows, last, first, neck=.5, tip=.85):
    """The width of a strip: narrow where it leaves the fork, and round at the last end."""
    r = np.asarray(rows, float); y = np.ones_like(r) if first else neck + (1 - neck) * sstep(0, .4, r)
    return y * np.sqrt(np.clip(1 - np.clip((r - tip) / (1.0001 - tip), 0, 1)**2, .02, 1)) if last else y


@life('serrated-wrack')
def _():
    # Toothed wrack (Fucus serratus): flat, leathery fronds that fork evenly, a strong midrib, saw teeth that point forward, no bladders, and pimply tips.
    def leaf(seed, c0, c1, c2):
        def f(U, V):
            x = np.abs(U * 2 - 1); p = at(U, V, 1.2, 9, seed); c = mix(tone(c0, U), hexc(c1), sstep(.05, .5, V + .25 * (fbm(p, 1.5, seed) - .5))); c = mix(c, hexc(c2), sstep(.7, .97, V) * .85); c = c * (.78 + .45 * fbm(p, 6, seed + 1))[..., None]
            rib = np.exp(-(x / .13)**2) * (1 - sstep(.7, .92, V)); c = mix(c, hexc('#4a3a18'), rib * .55); dots_ = 1 - sstep(.12, .3, cells(at(U, V, 6, 60, seed), 1.6, 3)); ripe = sstep(.84, .9, V) * (1 - sstep(.7, .9, x))
            c = mix(c, hexc('#d9c98c'), dots_ * (.22 + .5 * ripe)); return c * (1 - .16 * sstep(.8, 1, x))[..., None], rib * .5 + fbm(p, 8, 9) * .25 + dots_ * (.1 + .5 * ripe)
        return f
    paints = {0: (0, 0, .33, 1, leaf(1, '#35290f', '#5f5520', '#97802c')), 1: (.33, 0, .66, 1, leaf(2, '#30260f', '#4c4a1c', '#7d7628')), 2: (.66, 0, 1, 1, leaf(3, '#3b2a13', '#6b581e', '#a87f2a'))}
    def make(w, lv):
        n = (18, 22, 15)[lv]; teeth = (9, 0, 0)[lv]
        for i in range(n):
            g = np.random.default_rng((5, i)); p, T, N, R = start(g, i, n, .06, .95); o = dict(spread=.3, sway=.4, twist=.8, long=1.05, thin=.96, pull=R * .15 + Z * .2); d = 2
            for q in fork([], g, p, T, N, g.uniform(.19, .29), .035 * (1, 1.03, 1.25)[lv], d, 0, 1 / (d + 1), o):
                if lv: r = np.array([0, .3, .65, 1] if lv == 1 else [0, .6, 1]); strip(w, q, i % 3, r, rounded(r, False, q['first'], .55) * np.where((r > .9) & q['last'], .45, 1) * np.where((r < .2) & q['first'], .3, 1), [-1, 0, 1] if lv == 1 else [-1, 1], (lambda a, r: .22 * (1 - np.abs(a))) if lv == 1 else None); continue
                k = np.arange(teeth); r = np.append(np.stack([k, k + .78], 1).ravel() / teeth, 1); saw = np.append(np.tile([.78, 1.12], teeth), .8); y = rounded(r, False, q['first'], .5) * saw * (np.interp(r, [0, .86, 1], [1, 1, .5]) if q['last'] else 1)
                if q['first']: y = y * (.18 + .82 * sstep(.05, .6, r))
                f = g.uniform(0, 6); strip(w, q, i % 3, r, y, [-1, 0, 1], lambda a, r: .2 * (1 - np.abs(a)) + .5 * a * np.sin(r * 4 + f))
    return plant('serrated-wrack', paints, make, .42, .6)


@life('channelled-wrack')
def _():
    # Channelled wrack (Pelvetia canaliculata): short, narrow fronds rolled in along their length to make a gutter, without a midrib, and swollen, warty, golden tips in pairs.
    def gutter(seed, c0, c1):
        def f(U, V):
            x = np.abs(U * 2 - 1); p = at(U, V, 1.5, 9, seed); c = mix(tone(c0, U), hexc(c1), sstep(.1, .9, V)); return c * ((.75 + .5 * fbm(p, 5, seed)) * (.55 + .45 * sstep(.05, .75, x)))[..., None], fbm(p, 9, 2) * .3
        return f
    def ripe(U, V):
        p = at(U, V, 3, 4); b = 1 - np.minimum(cells(at(U, V, 9, 14), 1, 5), .75); return mix(mix(tone('#6b5a22', U), hexc('#b98a26'), sstep(0, .3, V)), hexc('#dcae48'), sstep(.3, .8, b) * .8) * (.8 + .4 * fbm(p, 3, 4))[..., None], b * .9
    paints = {0: (0, 0, .3, 1, gutter(1, '#3a311a', '#7a6828')), 1: (.3, 0, .6, 1, gutter(4, '#3d371e', '#696430')), 'tip': (.6, 0, 1, 1, ripe)}
    def make(w, lv):
        n = (28, 17, 30)[lv]; d = (2, 2, 1)[lv]
        for i in range(n):
            g = np.random.default_rng((11, i)); p, T, N, R = start(g, i, n, .13, 1.12); o = dict(spread=.42, sway=.35, twist=.5, long=.78, thin=.88, pull=R * .1 + Z * .1)
            for q in fork([], g, p, T, N, g.uniform(.24, .33) * (1, 1, 1.55)[lv], 0.022 * (1, 1.15, 1.35)[lv], d, 0, 1 / (d + 1), o):
                r = (np.linspace(0, 1, 6), np.linspace(0, 1, 4), np.array([0, 1]))[lv]; e = [-1, -.62, 0, .62, 1] if lv == 0 else [-1, 0, 1] if lv == 1 else [-1, 1]
                strip(w, q, i % 2, r, np.interp(r, [0, .4], [.7, 1]) * .8, e, (lambda a, r: 1.05 * np.abs(a)**1.6) if lv < 2 else None)
                if not q['last']: continue
                c, T1, B1, N1 = q['C'][-1], norm(q['C'][-1] - q['C'][-2]), q['B'][-1], q['N'][-1]
                if lv == 2: strip(w, dict(C=np.array([c, c + T1 * .07, c + T1 * .14]), B=np.tile(B1, (3, 1)), N=np.tile(N1, (3, 1)), W=.034, s=(0, 1)), 'tip', np.array([0, .5, 1]), np.array([.5, 1, .5]), [-1, 1]); continue
                for sg in (1, -1):
                    l = g.uniform(.1, .15); a = norm(T1 + B1 * sg * .33); s = np.linspace(0, 1, (7, 4)[lv]); path = c - T1 * .012 + a * (s * l)[:, None] + (N1 * .1 - B1 * sg * .16) * (s**2 * l)[:, None]
                    k = curve([(0, .4), (.4, 1), (.75, .85), (1, .1)], s) * .021; k = k * (1 + (.22 * np.sin(s * 23 + i) if lv == 0 else 0)); w.tube(path, k, (5, 4)[lv], 'tip', flat=.72, side=N1)
    return plant('channelled-wrack', paints, make, .5, 1.1)


@life('thongweed')
def _():
    # Thongweed (Himanthalia elongata): long, narrow straps that fork a few times, from the middle of a small, dished button on a short stalk. Young plants are only the button.
    def strap(U, V):
        p = at(U, V, 1.5, 30); c = mix(mix(tone('#6d5a1a', U), hexc('#a8932c'), sstep(.02, .3, V)), hexc('#cdb548'), sstep(.6, 1, V)); fleck = 1 - sstep(.1, .28, cells(at(U, V, 5, 130), 1.3, 2)); return mix(c * (.8 + .4 * fbm(p, 4, 1))[..., None], hexc('#6a5118'), fleck * .4 * sstep(.2, .4, V)), fleck * .4 + fbm(p, 6, 3) * .2
    def button(U, V):
        p = at(U, V, 5, 3); c = curve_colour(V, [(0, '#2f1d10'), (.3, '#6e4418'), (.55, '#a8802a'), (.68, '#d0ba4e'), (.85, '#b7a03a'), (1, '#8a7024')]); return c * (.85 + .3 * fbm(p, 3, 2))[..., None], fbm(p, 6, 2) * .2
    paints = {0: (0, 0, .5, 1, strap), 'button': (.5, 0, 1, 1, button)}
    cup = [(.0055, 0), (.0065, .014), (.0125, .026), (.0215, .034), (.0205, .0365), (.011, .032), (.001, .031)]
    def make(w, lv):
        n = (20, 14, 15)[lv]
        for i in range(n):
            g = np.random.default_rng((3, i)); t = i * 2.4; R = np.array([math.cos(t), math.sin(t), 0]); p = R * .085 * math.sqrt((i + .3) / n) + np.array([0, 0, -.004]); a = norm(Z + R * g.uniform(0, .35)); s = g.uniform(.8, 1.25); young = i % 3 == 2
            if lv < 2 or i < 6: w.lathe(p, a, np.array(cup if lv == 0 else [cup[0], cup[2], cup[3], cup[-1]] if lv == 1 else [cup[0], cup[3]]) * s, (9, 6, 3)[lv], 'button', v=(0, 1) if lv < 2 else (0, .7))
            if young: continue
            face = rot(norm(np.cross(a, R)), a, g.uniform(0, 3)); lean = g.uniform(.05, .3); o = dict(spread=.07, sway=.3, twist=1.2, long=1.75, thin=.9, pull=(R * .5 + np.array([1, .25, 0])) * g.uniform(.12, .42)); d = (2, 2, 1)[lv]; L = g.uniform(.15, .24) * (1, 1, 1.75)[lv]
            for q in fork([], g, p + a * .03 * s, norm(a + R * lean), face, L, .0075 * (1, 1.15, 1.5)[lv], d, 0, 1 / (d + 1), o):
                m = (10, 6, 4)[lv]; r = np.linspace(0, 1, m); y = rounded(r, False, True) * (np.where(r > .99, .2, np.interp(r, [.5, 1], [1, .55])) if q['last'] else 1)
                if lv == 2: strip(w, q, 0, r, y, [-1, 1]); continue
                C = np.stack([np.interp(r, np.linspace(0, 1, 8), q['C'][:, j]) for j in range(3)], -1); w.tube(C, y * q['W'], (4, 3)[lv], 0, v=q['s'], flat=.55, side=q['N'][0])
    return plant('thongweed', paints, make, .4, .7)


def curve_colour(x, table):
    k = [t for t, _ in table]; c = np.array([hexc(h) for _, h in table]); return np.stack([np.interp(x, k, c[:, i]) for i in range(3)], -1)


@life('sea-lettuce')
def _():
    # Sea lettuce (Ulva): wide, crumpled sheets two cells thick, with a ruffled edge, from one small foot. Light shines through them.
    def sheet(seed, c0, c1, c2):
        def f(U, V):
            p = at(U, V, 4, 3, seed); c = mix(mix(tone(c0, U), hexc(c1), sstep(.05, .55, V)), hexc(c2), sstep(.62, 1, V + .3 * (fbm(p, 2, seed) - .5))); fold = np.abs(fbm(p, 2.6, seed + 4, 3) - .5) * 2; vein = 1 - sstep(.0, .12, fold)
            return c * (.82 + .36 * fbm(p, 5, seed + 2))[..., None] * (1 + .16 * vein)[..., None], fbm(p, 3, seed + 4, 3) * 1.6 + vein * .15
        return f
    paints = {0: (0, 0, .5, .5, sheet(1, '#2f7a12', '#5fb51c', '#a4da3c')), 1: (.5, 0, 1, .5, sheet(2, '#2a6e14', '#4fa51e', '#8fd02e')), 2: (0, .5, .5, 1, sheet(3, '#37801a', '#74c024', '#bfe45a')), 3: (.5, .5, 1, 1, sheet(5, '#256612', '#48981c', '#7fc42c'))}
    def make(w, lv):
        n = (11, 8, 7)[lv]; na, nr = ((42, 11), (18, 8), (11, 4))[lv]
        for i in range(n):
            g = np.random.default_rng((21, i)); t = i * 2.4 + g.uniform(-.3, .3); q = i / (n - 1); R = np.array([math.cos(t), math.sin(t), 0]); e = .1 + .98 * q; T = R * math.sin(e) + Z * math.cos(e); N = R * math.cos(e) - Z * math.sin(e); B = np.cross(N, T)
            span = g.uniform(2.1, 3.0); a = np.linspace(-1, 1, na) * span / 2; r = np.linspace(.02, 1, nr)**.8; size = g.uniform(.5, .64) * (1 - .2 * q); f = g.uniform(0, 9, 5)
            ring = np.stack([np.cos(a) * 1.0, np.sin(a), np.full(na, i * 3.1)], -1); edge = size * (.72 + .75 * (fbm(ring, 1.6, 7) - .5) + .2 * (fbm(ring, 7, 9) - .5) + .16) * np.cos(a * .55)**.35
            x, y = np.sin(a)[:, None] * r * edge[:, None], np.cos(a)[:, None] * r * edge[:, None]; big = np.sin(a * 5.2 + f[0])[:, None] + .55 * np.sin(a[:, None] * 11 + f[1] + r * 2)
            z = size * big * r**1.7 * .18 + size * .3 * r**2 * (1 if q > .3 else .2); flat = np.stack([x, y, 0 * x + i], -1); z = z + size * .5 * (fbm(flat, 7 / size * .5, 3, 2) - .5) * r
            P = R * .012 + T * y[..., None] + B * x[..., None] + N * z[..., None]; P[..., 2] = np.maximum(P[..., 2], .02 * r + .012 * np.sin(a * 9 + i)[:, None] * r); w.grid(P, i % 4)  # what hangs down lies on the rock
    return plant('sea-lettuce', paints, make, .32, .8)


@life('gutweed')
def _():
    # Gutweed (Ulva intestinalis): soft, hollow tubes, thin at the foot and wider above, pinched and crinkled like a gut and often filled with gas, in a bright grass green.
    def gut(seed, c0, c1, c2):
        def f(U, V):
            p = at(np.cos(U * 2 * PI), V, .6, 9, seed) + np.stack([0 * U, 0 * U, np.sin(U * 2 * PI) * .6], -1); k = fbm(p, 3.2, seed, 3); c = mix(mix(tone(c0, U), hexc(c1), sstep(0, .45, V)), hexc(c2), sstep(.6, 1, V)); return c * (.66 + .68 * k)[..., None], k * 2.2
        return f
    paints = {0: (0, 0, .25, 1, gut(1, '#3f7a1a', '#6fae24', '#b4d24a')), 1: (.25, 0, .5, 1, gut(2, '#356c18', '#5c9e22', '#98c43a')), 2: (.5, 0, .75, 1, gut(3, '#4a7f1c', '#83b92c', '#cfdf6a')), 3: (.75, 0, 1, 1, gut(6, '#2f6416', '#4f921e', '#86b834'))}
    def make(w, lv):
        n = (46, 32, 28)[lv]; m = (19, 8, 4)[lv]
        for i in range(n):
            g = np.random.default_rng((31, i)); p, T, N, R = start(g, i, n, .11, .8); h = g.uniform(.55, 1) * (1 - .25 * (i / n)); s = np.linspace(0, 1, m); k = np.linspace(0, 1, 40); f = g.uniform(0, 7, 4)
            path = p + (T * k[:, None] + N * (.09 * np.sin(k * 5 + f[0]) * k + .025 * np.sin(k * 14 + f[1]) * k)[:, None] + np.cross(N, T) * (.1 * np.sin(k * 4.3 + f[2]) * k)[:, None] + Z * (.12 * k**2)[:, None]) * h
            path = np.stack([np.interp(s, k, path[:, j]) for j in range(3)], -1); r = curve([(0, .12), (.25, .5), (.6, 1), (.93, .85), (1, .45)], s) * g.uniform(.0115, .02) * (1, 1.2, 1.5)[lv]
            if lv == 0: r = r * (1 + (.34 * np.sin(s * 29 + f[3]) + .24 * np.sin(s * 47 + f[1])) * sstep(.1, .3, s)); r[-1] = .001; path[-1] = path[-2] + (path[-1] - path[-2]) * .35
            w.tube(path, r, (5, 4, 3 if i < 8 else 2)[lv], i % 4, flat=g.uniform(.6, 1))
    return plant('gutweed', paints, make, .35, 1.1)


@life('dulse')
def _():
    # Dulse (Palmaria palmata): a tough, flat, dark red blade without a midrib that widens from a tiny foot and splits like a hand, with small leaflets along its edge.
    def blade(seed, c0, c1, c2):
        def f(U, V):
            p = at(U, V, 4, 4, seed); c = mix(mix(tone(c0, U), hexc(c1), sstep(.05, .6, V)), hexc(c2), sstep(.72, 1, V) * .8); return c * (.8 + .4 * fbm(p, 3, seed))[..., None], fbm(p, 2, seed + 3, 3) * .9 + fbm(p, 26, 5, 2) * .12
        return f
    paints = {0: (0, 0, .5, .66, blade(1, '#240710', '#4a0f1e', '#74202a')), 1: (.5, 0, 1, .66, blade(2, '#200811', '#3f0e22', '#651d33')), 2: (0, .66, .5, 1, blade(3, '#3a0c18', '#6b1a27', '#9a353a')), 3: (.5, .66, 1, 1, blade(4, '#340b1a', '#5c1629', '#8a2f3e'))}
    def make(w, lv):
        n = (10, 8, 6)[lv]
        for i in range(n):
            g = np.random.default_rng((41, i)); p, T, N, R = start(g, i, n, .035, .85); B = np.cross(N, T); fingers = int(g.integers(4, 7)); per = (7, 4, 3)[lv]; nr = (12, 6, 3)[lv]; L = g.uniform(.72, .98); span = g.uniform(.95, 1.35)
            u = np.linspace(0, fingers, fingers * per + 1); j = np.minimum(u.astype(int), fingers - 1); f = u - j; tall = g.uniform(.8, 1, fingers) * (1 - .22 * np.abs(np.linspace(-1, 1, fingers))**2); low = g.uniform(.36, .78, fingers + 1); valley = np.where(f < .5, low[j], low[j + 1]); valley[0] = valley[-1] = .5
            edge = valley + (tall[j] - valley) * (1 - np.abs(2 * f - 1)**2.6)**.55; cut = np.concatenate([[0], np.cumsum(g.uniform(.55, 1.5, fingers))]); a = (np.interp(u, np.arange(fingers + 1), cut / cut[-1]) - .5) * span; v = np.linspace(.015, 1, nr); r = v[None] * (edge[:, None] * v**1.2 + np.minimum(edge, .55)[:, None] * (1 - v**1.2)) * L
            th = a[:, None] * (.62 + .38 * v); x, y = np.sin(th) * r, np.cos(th) * r; h = g.uniform(0, 6, 3); z = .05 * np.sin(y * 7 + h[0]) * v + .055 * np.sin(a * 5 + h[1])[:, None] * v**1.4 + .16 * y * y * g.uniform(-.5, 1) + .025 * np.sin(a * 17 + h[2])[:, None] * v**3
            out = p + T * y[..., None] + B * x[..., None] + N * z[..., None]; out[..., 2] += .08 * r**2; w.grid(out, i % 2)
            for e in range((9, 5, 2)[lv]):  # The leaflets grow out of the edge, on a very short stalk.
                sg = 1 if e % 2 else -1; at_ = int(np.clip(round((.3 + .6 * g.uniform()) * (nr - 1)), 1, nr - 1)); side = -1 if sg > 0 else 0; c = out[side, at_]; q = fork([], g, c - B * sg * .006, norm(B * sg * .85 + T * .7), rot(N, T, g.normal(0, .4)), g.uniform(.09, .2), g.uniform(.022, .036), 0, 0, 1, dict(spread=0, sway=.2, pull=Z * .2))[0]
                s = (np.linspace(0, 1, 7), np.linspace(0, 1, 4), np.array([0, .6, 1]))[lv]; strip(w, q, 2 + i % 2, s, curve([(0, .12), (.3, .7), (.65, 1), (.9, .7), (1, .12)], s), [-1, 0, 1] if lv == 0 else [-1, 1], (lambda a, r: .25 * np.abs(a)) if lv == 0 else None)
    return plant('dulse', paints, make, .38, .7)


@life('irish-moss')
def _():
    # Irish moss or carrageen (Chondrus crispus): each frond starts as a thin stalk and forks up to five times into a flat fan with blunt, frilled tips. Purple-brown, with paler tips.
    def fan(seed, c0, c1, c2):
        def f(U, V):
            p = at(U, V, 1.5, 7, seed); c = mix(mix(tone(c0, U), hexc(c1), sstep(.15, .7, V)), hexc(c2), sstep(.8, 1, V)); sheen = sstep(.45, .7, V) * (1 - sstep(.85, .97, V)) * sstep(.5, .7, fbm(p, 2, seed + 5)); c = mix(c, hexc('#5a5aa8'), sheen * .35); return c * (.78 + .44 * fbm(p, 5, seed))[..., None], fbm(p, 4, seed) * .4
        return f
    paints = {0: (0, 0, .33, 1, fan(1, '#2a0f18', '#5a1f33', '#964a56')), 1: (.33, 0, .66, 1, fan(2, '#2c1214', '#5f262c', '#8f5548')), 2: (.66, 0, 1, 1, fan(3, '#25101c', '#4c1d3a', '#97507a'))}
    def make(w, lv):
        n = (26, 24, 26)[lv]; d = (4, 3, 2)[lv]
        for i in range(n):
            g = np.random.default_rng((51, i)); p, T, N, R = start(g, i, n, .1, 1.05); o = dict(spread=.36, sway=.12, twist=.35, roll=.16, long=.72, thin=.87, pull=Z * .16 + R * .05); L = g.uniform(.2, .27) * (1, 1.22, 1.75)[lv]
            for q in fork([], g, p, T, N, L, .056 * (1, 1.05, 1.2)[lv], d, 0, 1 / (d + 1), o):
                r = np.array([0, .3, .7, 1.]) if lv == 0 else np.array([0, .6, 1]) if lv == 1 else np.array([0, 1.]); y = np.interp(r, [0, .7, 1], [.16, .5, .95]) if q['first'] else np.interp(r, [0, .5, 1], [.55, .8, 1.15])
                if q['last']: y = np.interp(r, [0, .5, .8, 1], [.55, .8, 1.0, .5])
                strip(w, q, i % 3, r, y, [-1, 0, 1] if lv == 0 and not q['last'] else [-1, 1], (lambda a, r: .2 * np.abs(a)) if lv == 0 else None)
    return plant('irish-moss', paints, make, .34, .8)


@life('coral-weed')
def _():
    # Coral weed (Corallina officinalis): stiff, chalky, jointed fronds. Wedge-shaped beads in a row, with opposite side branches like a feather, pink with white joints and tips.
    def beads(count, c0, c1):
        def f(U, V):
            k = V * count % 1; x = np.abs(U * 2 - 1); p = at(U, V, 2, count, 1); c = mix(tone(c0, U), hexc(c1), sstep(0, 1, V)); joint = 1 - sstep(.0, .14, np.minimum(k, 1 - k)); c = c * (.8 + .4 * fbm(p, 3, 2))[..., None] * (.72 + .28 * np.sqrt(np.clip(1 - x * x, 0, 1)))[..., None]
            c = mix(c, hexc('#f4dfdc'), joint * .6); return mix(c, hexc('#fff3ee'), sstep(1 - .9 / count, 1 - .3 / count, V) * .9), np.sqrt(np.clip(1 - x * x, 0, 1)) * 1.5 - joint * .8
        return f
    paints = {'stem': (0, 0, .5, 1, beads(11, '#7a3f50', '#b8707e')), 'side': (.5, 0, 1, .5, beads(4, '#91485a', '#c67f8c')), 'side2': (.5, .5, 1, 1, beads(4, '#854257', '#b97388'))}
    def bead(m): return np.array([k / m + d for k in range(m) for d in (0, .8 / m)] + [1.0]), np.array([y for _ in range(m) for y in (.55, 1.05)] + [.5])
    def make(w, lv):
        n = (27, 27, 24)[lv]; m = (11, 7, 5)[lv]
        for i in range(n):
            g = np.random.default_rng((61, i)); p, T, N, R = start(g, i, n, .24, .8); L = g.uniform(.62, .95) * (1 - .22 * (i / n)); q = fork([], g, p, T, N, L, .0125 * (1, 1.2, 1.4)[lv], 0, 0, 1, dict(spread=0, sway=.4, twist=.5, pull=R * .1 + Z * .1))[0]
            r, y = bead(11) if lv == 0 else (np.linspace(0, 1, 4), np.ones(4)) if lv == 1 else (np.array([0, 1.]), np.ones(2)); strip(w, q, 'stem', r, y, [-1, 0, 1] if lv == 0 else [-1, 1], (lambda a, r: .5 * (1 - np.abs(a))) if lv == 0 else None)
            for k in range(2, m + 1):
                v = (k - .15) / (m + .3); c, B, N1 = (np.array([np.interp(v, np.linspace(0, 1, 8), q[key][:, j]) for j in range(3)]) for key in 'CBN'); T1 = norm(np.cross(B, N1)); l = L * (.34 * math.sin(PI * min(1, .16 + v * .84))**.8 + .05) * g.uniform(.8, 1.15)
                for sg in (1, -1):
                    a = norm(B * sg * .8 + T1 + N1 * g.normal(0, .22)); f = dict(C=c + a * np.linspace(0, l, 4)[:, None] + T1 * (np.linspace(0, 1, 4)**2 * l * .16)[:, None], B=np.tile(norm(np.cross(N1, a)), (4, 1)), N=np.tile(N1, (4, 1)), W=.0115 * (1, 1.4, 2.3)[lv], s=(0, 1)); r, y = bead(4) if lv == 0 else (np.array([0, .5, 1]), np.array([.6, 1, .5])) if lv == 1 else (np.array([0, 1.]), np.array([.9, .45]))
                    strip(w, f, 'side' if (i + k) % 2 else 'side2', r, y, [-1, 1])
    return plant('coral-weed', paints, make, .8, .9)


@life('breadcrumb-sponge', 'x')
def _():
    # Breadcrumb sponge (Halichondria panicea): a thick, uneven crust with rows of little volcanoes, each with a round hole. Green in the light, cream-yellow in the shade.
    def crumb(U, V):
        p = at(np.cos(U * 2 * PI) * V, np.sin(U * 2 * PI) * V, 3, 3); c = mix(tone('#5d6f2a', U), hexc('#8d9c44'), sstep(.3, .7, fbm(p, 2, 1))); pit = 1 - sstep(.1, .35, cells(p, 13, 2)); c = mix(c, hexc('#3f4e1c'), pit * .6); return c * (.8 + .4 * fbm(p, 9, 3))[..., None] * (1 - .35 * sstep(.85, 1, V))[..., None], fbm(p, 14, 4) * .9 - pit * .4
    def chimney(U, V):
        p = at(np.cos(U * 2 * PI), V, .5, 2); c = curve_colour(V, [(0, '#76873a'), (.35, '#8b9a45'), (.6, '#a9b45c'), (.72, '#c6cb84'), (.8, '#747b38'), (.9, '#2f3514'), (1, '#14180a')]); return c * (.82 + .36 * fbm(p, 6, 3))[..., None], fbm(p, 12, 4) * .7
    paints = {'crust': (0, 0, .62, 1, crumb), 'pipe': (.62, 0, 1, 1, chimney)}
    g = np.random.default_rng(71); outline = lambda a: .47 * (1 + .13 * np.sin(a * 2 + .6) + .1 * np.sin(a * 3 + 2) + .05 * np.sin(a * 7 + 1))
    top = lambda x, y, k: .16 * (1 - k**3.2) + .035 * math.sin(x * 9 + 1) * math.cos(y * 8) * (1 - k)
    spots = []
    while len(spots) < 62:
        t, k = g.uniform(0, 2 * PI), math.sqrt(g.uniform(0, .86)); r = outline(t) * k; x, y = math.cos(t) * r, math.sin(t) * r
        if all(math.hypot(x - a, y - b) > .072 for a, b, *_ in spots) or g.uniform() < .004: spots.append((x, y, k, t, g.uniform(.7, 1.25)))
    def make(w, lv):
        na, nr = ((42, 16), (22, 7), (13, 4))[lv]; a = np.linspace(0, 2 * PI, na); k = np.linspace(1, 0.001, nr)**.75; R = outline(a); R[-1] = R[0]; x, y = np.cos(a)[:, None] * R[:, None] * k, np.sin(a)[:, None] * R[:, None] * k
        w.grid(np.stack([x, y, np.vectorize(top)(x, y, np.broadcast_to(k, x.shape)) - .02], -1), 'crust', v=(1, 0))
        for i, (x, y, k, t, s) in enumerate(spots[:(62, 52, 30)[lv]]):
            z = top(x, y, k) - .026; out = np.array([math.cos(t), math.sin(t), 0]) * k**2 * .8; h = .085 * s * (1.1 - .25 * k); r = .021 * (.85 + .3 * s)
            prof = [(r * 2.2, 0), (r * 1.45, h * .22), (r * 1.1, h * .6), (r * .92, h * .95), (r * .7, h), (r * .45, h * .93), (r * .3, h * .55)]
            if lv == 1: prof = [prof[0], prof[2], prof[4], prof[6]]
            if lv == 2: prof = [prof[0], (r * 1.1, h)]
            w.lathe((x, y, z), Z + out, prof, (9, 5, 5)[lv], 'pipe', v=np.array([0, .22, .5, .66, .76, .88, 1]) if lv == 0 else (np.array([0, .5, .74, .95]) if lv == 1 else (0, .74)))
    return plant('breadcrumb-sponge', paints, make, .75, 1.2)


@life('jewel-anemone', 'x')
def _():
    # Jewel anemone (Corynactis viridis): tiny animals side by side in a carpet of one colour, each with a smooth trunk, a ring of clear tentacles and a bright knob on every tip.
    # Two colour forms meet in each patch, as they do on a rock: pink with white knobs, and green with pink knobs. `tint` makes other pairs.
    def body(cs):
        def f(U, V):
            p = at(U, V, 3, 3); c = curve_colour(V, list(zip((0, .35, .52, .6, .68, .86, .93, 1), cs))); ray = np.abs(np.sin(U * PI * 16))**.6; k = sstep(.6, .68, V) * (1 - sstep(.85, .9, V)); return c * (.88 + .24 * fbm(p, 4, 1))[..., None] * (1 - .35 * k * (1 - ray))[..., None], ray * k * .8 + fbm(p, 5, 2) * .2
        return f
    def arm(*cs): return lambda U, V: (curve_colour(V, list(zip((0, .5, .62, .72, 1), cs))), 0 * U)
    paints = {'body0': (0, 0, .35, 1, body(('#6e2440', '#b83f6c', '#d85c8a', '#f29ab8', '#c24a7a', '#9c2f5c', '#f3b6c8', '#4a1426'))), 'body1': (.35, 0, .7, 1, body(('#4c5a1c', '#7fa02c', '#97c23a', '#c8ea62', '#6fae34', '#4c8a2c', '#d2ea7a', '#24400f'))), 'arm0': (.7, 0, .85, 1, arm('#a8446c', '#d488a4', '#eebccb', '#fff3f4', '#fffafa')), 'arm1': (.85, 0, 1, 1, arm('#6a9a34', '#93b06a', '#c06a9c', '#ea4ea6', '#f58cc6'))}
    g = np.random.default_rng(82); spots = [(0, 0)]
    while len(spots) < 13:
        c = [(x, y) for x, y in g.uniform(-.36, .36, (500, 2)) if min(math.hypot(x - a, y - b) for a, b in spots) > .17]; spots.append(min(c, key=lambda q: math.hypot(*q)))
    def make(w, lv):
        for i, (x, y) in enumerate(spots):
            g = np.random.default_rng((83, i)); s = g.uniform(.82, 1.18); shut = i in (4, 9); tip = norm(np.array([x * .9 + g.normal(0, .12), y * .9 + g.normal(0, .12), 1])); c = np.array([x, y, 0]); h = .105 * s; r = .06 * s; form = str(int(x + .4 * y > .02))
            if shut:  # Pulled in, it is a smooth little knob.
                w.lathe(c, tip, [(r * 1.1, 0), (r * .95, h * .5), (r * .85, h * .9), (r * .4, h * 1.06), (r * .1, h)], (12, 7, 5)[lv], 'body' + form, v=np.array([0, .3, .5, .6, 1])); continue
            prof = [(r * 1.05, 0), (r * .72, h * .35), (r * .8, h * .72), (r * 1.22, h * .98), (r * 1.28, h * 1.05), (r * .7, h * .98), (r * .28, h), (r * .18, h * 1.12), (r * .04, h * 1.06)]
            if lv == 1: prof = [prof[0], prof[1], prof[4], prof[6], prof[8]]
            if lv == 2: prof = [prof[0], prof[4], (r * .02, h)]
            w.lathe(c, tip, prof, (12, 8, 5)[lv], 'body' + form, v=(np.array([0, .3, .45, .56, .62, .75, .87, .93, 1]), np.array([0, .3, .6, .87, 1]), np.array([0, .6, .93]))[lv])
            sx = norm(np.cross(tip, [0, 1, 0])); sy = np.cross(tip, sx); top = c + tip * h * 1.02
            if lv == 2:  # From far away the tentacles are one ring of points.
                m = 12; a = np.linspace(0, 2 * PI, m + 1); z = np.where(np.arange(m + 1) % 2, 1.0, .72); q = (np.cos(a)[:, None] * sx + np.sin(a)[:, None] * sy); w.grid(np.stack([top + q * r * 1.1, top + q * (r * 2.25 * z)[:, None] + tip * r * .4], 1), 'arm' + form, v=(.3, .9)); continue
            for ring, (m, long, up, r0) in enumerate(((16, 1.15, .4, 1.2), (10, .8, 1.1, .95)) if lv == 0 else ((12, 1.15, .6, 1.15),)):
                for j in range(m):
                    a = (j + .5 * ring + g.uniform(-.2, .2)) * 2 * PI / m; d = math.cos(a) * sx + math.sin(a) * sy; ax = norm(d + tip * up * g.uniform(.6, 1.4) + g.normal(0, .08, 3)); l = r * long * g.uniform(.8, 1.2); t = r * .085
                    prof = [(t * 1.3, 0), (t * .8, l * .84), (t * 2.4, l * .97), (t * 1.4, l * 1.13)] if lv == 0 else [(t * 1.6, 0), (t * 2.6, l)]
                    w.lathe(top + d * r * r0, ax, prof, 4 if lv == 0 else 3, 'arm' + form, v=np.array([0, .6, .75, 1]) if lv == 0 else (0, .85))
    return plant('jewel-anemone', paints, make, .3, .7)


@life('dahlia-anemone', 'x')
def _():
    # Dahlia anemone (Urticina felina): wider than tall, with short, stout, banded tentacles in rings of ten, red lines round them on the disc, and gravel stuck to its warty column.
    def body(U, V):
        p = np.stack([np.cos(U * 2 * PI) * 4.6, np.sin(U * 2 * PI) * 4.6, V * 7], -1); c = curve_colour(V, [(0, '#5a1518'), (.3, '#8f2422'), (.5, '#a5302a'), (.54, '#d9a090'), (.6, '#d8b9a8'), (.8, '#e9d5c4'), (.92, '#d8a994'), (.97, '#b65a4c'), (1, '#6e201f')]); green = sstep(.56, .66, fbm(p, .5, 5)) * (1 - sstep(.45, .5, V)); c = mix(c, hexc('#6f7f4a'), green * .6)
        d = np.abs((U * 20) % 1 - .5); line = (1 - sstep(.1, .2, np.abs(d - .3))) * sstep(.58, .64, V) * (1 - sstep(.84, .92, V)); c = mix(c, hexc('#9c2a24'), line * .8); wart = (1 - sstep(.2, .42, cells(p, 1, 8))) * (1 - sstep(.46, .5, V)); return mix(c, hexc('#a89a8c'), wart * .7) * (.85 + .3 * fbm(p, 4, 2))[..., None], wart * 1.2 + fbm(p, 5, 1) * .3
    def arm(c1, c2):
        def f(U, V):
            p = at(U, V, 2, 2); c = tone(c1, U) * (.9 + .2 * fbm(p, 4, 1))[..., None]
            for at_, wide, much in ((.02, .12, .8), (.4, .1, .62), (.68, .06, .3)): c = mix(c, hexc(c2), (1 - sstep(wide * .2, wide * 1.7, np.abs(V - at_ + .02 * np.sin(U * 6.28)))) * much)
            return mix(c, hexc('#fbe6d8'), sstep(.7, 1, V) * .75), fbm(p, 6, 2) * .2
        return f
    def grit(U, V): p = at(U, V, 6, 6); return mix(tone('#8d8676', U), hexc('#cfc6b0'), sstep(.35, .65, fbm(p, 1.6, 3))) * (.8 + .4 * fbm(p, 9, 2))[..., None], fbm(p, 9, 2)
    paints = {'body': (0, 0, .6, 1, body), 0: (.6, 0, .8, .7, arm('#dba999', '#a5382f')), 1: (.8, 0, 1, .7, arm('#cf9488', '#8c2c2c')), 'grit': (.6, .7, 1, 1, grit)}
    def make(w, lv):
        prof = [(.3, 0), (.29, .05), (.27, .12), (.28, .19), (.315, .235), (.32, .26), (.29, .255), (.2, .235), (.1, .232), (.065, .25), (.045, .262), (.018, .235)]; v = np.array([0, .12, .28, .42, .51, .55, .6, .74, .88, .93, .96, 1])
        prof = [(a, z * (.62 if z < .22 else 1) - (.0 if z < .22 else .08)) for a, z in prof]; keep = (range(12), (0, 2, 5, 7, 8, 10, 11), (0, 5, 11))[lv]; w.lathe((0, 0, 0), Z, [prof[k] for k in keep], (40, 20, 10)[lv], 'body', v=v[list(keep)], wobble=lambda a: 1 + .035 * np.sin(a * 3 + 1) + .02 * np.sin(a * 5))
        rings = ((10, .14, 1.6, .12, 0), (10, .18, 1.25, .14, .5), (20, .23, .85, .16, .25), (40, .29, .28, .17, .12)) if lv == 0 else ((10, .16, 1.45, .13, 0), (18, .225, .9, .155, .25), (30, .29, .28, .17, .12)) if lv == 1 else ((9, .19, 1.2, .15, 0), (22, .285, .35, .175, .3))
        for ring, (m, r, up, long, turn) in enumerate(rings):
            for j in range(m):
                g = np.random.default_rng((91, ring, j)); a = (j + turn + g.uniform(-.12, .12)) * 2 * PI / m; d = np.array([math.cos(a), math.sin(a), 0]); e = up + g.uniform(-.2, .2); ax = norm(d * math.cos(e * .9) + Z * math.sin(e * .9)); l = long * g.uniform(.85, 1.12) * (1.12 if ring == len(rings) - 1 and j % 2 else 1); t = .026 * (1, 1.15, 1.5)[lv]; s = np.array([0, .3, .6, .85, .97, 1]) if lv == 0 else np.array([0, .4, .85, 1]) if lv == 1 else np.array([0, .7, 1.])
                k = np.interp(s, [0, .3, .6, .85, .97, 1], [.85, 1.1, 1.02, .74, .45, .1]); path = d * r + Z * (.15 + .025 * (ring > 1)) + ax * (s * l)[:, None] + Z * ((s**2) * l * (.18 if up < 1 else -.02))[:, None] + d * ((s**2) * l * (.25 if up >= 1 else 0))[:, None]
                w.tube(path, k * t, (6, 4, 3)[lv], (j + ring) % 2, v=s if lv == 0 else (0, .9))
        g = np.random.default_rng(97)
        for i in range((46, 24, 0)[lv]):  # Bits of shell and gravel that it holds with its warts.
            a = i * 2.4; z = g.uniform(.0, .12); r = .285 + (.02 if z < .05 else 0); s = g.uniform(.011, .022); d = np.array([math.cos(a), math.sin(a), .1]); w.lathe(d * r + Z * z - d * s * .3, d + g.normal(0, .3, 3), [(s, 0), (s * .85, s * .7), (.0005, s * .9)] if lv == 0 else [(s * 1.2, 0), (.0005, s)], 5 if lv == 0 else 4, 'grit', wobble=lambda a: 1 + .25 * np.sin(a * 2 + i))
    return plant('dahlia-anemone', paints, make, .35, .9)


@life('mermaids-purse')
def _():
    # The egg case of the small-spotted catshark (Scyliorhinus canicula): a horny amber purse 5 to 6 cm long, with a thick rim down each side, a waist, and a long, curly tendril at each corner that ties it to weed.
    def purse(U, V):
        # U goes round: 0 and .5 are the two rims. The young shark and its yolk show through the wall.
        x = np.sin(U * 2 * PI * 1.0); rim = np.exp(-((np.abs(np.cos(U * 2 * PI)) - 1) / .05)**2); p = at(np.cos(U * 2 * PI), V, 1, 5); c = mix(tone('#a8742a', U), hexc('#d3a552'), sstep(.15, .5, V) * (1 - sstep(.6, .95, V))); side = np.cos(U * 2 * PI); yolk = 1 - sstep(.75, 1.15, np.hypot(side / .62, (V - .56) / .19)); c = mix(c, hexc('#f0cf78'), yolk * .75)
        young = 1 - sstep(.05, .13, np.abs(side - .3 * np.sin(V * 13))) ; c = mix(c, hexc('#5f3a1c'), young * sstep(.3, .38, V) * (1 - sstep(.74, .82, V)) * .55); c = mix(c, hexc('#5a3512'), rim * .8); c = mix(c, hexc('#6e4518'), (1 - sstep(.0, .09, V)) + sstep(.91, 1, V)); line = .5 + .5 * np.sin(side * 70); return c * (.84 + .3 * fbm(p, 5, 2))[..., None] * (.93 + .07 * line)[..., None], line * .15 + rim * .8 + fbm(p, 4, 3) * .3
    def cord(U, V): p = at(U, V, 1, 20); return mix(tone('#7a4f1c', U), hexc('#c99a4a'), sstep(.1, .9, V)) * (.8 + .4 * fbm(p, 4, 2))[..., None], fbm(p, 6, 1) * .2
    def weed(U, V): p = at(U, V, 2, 14); return mix(tone('#46331a', U), hexc('#a3802e'), sstep(.1, .9, V)) * (.75 + .5 * fbm(p, 4, 5))[..., None], fbm(p, 7, 4) * .4
    paints = {'purse': (0, 0, .5, 1, purse), 'cord': (.5, 0, .65, 1, cord), 'weed': (.65, 0, 1, 1, weed)}
    stem = lambda z: np.array([.035 * math.sin(z * 5) + .01, .03 * math.cos(z * 4) - .03, z])
    def make(w, lv):
        w.tube([stem(z) for z in np.linspace(-.01, .97, (14, 7, 4)[lv])], np.linspace(.017, .007, (14, 7, 4)[lv]), (7, 4, 3)[lv], 'weed')
        for i in range((13, 13, 9)[lv]):  # The weed is a bushy brown one, with forked side fronds on every side.
            g = np.random.default_rng((101, i)); z = .06 + .9 * i / (13, 13, 9)[lv]; t = i * 2.4 + 2.2; R = np.array([math.cos(t), math.sin(t), 0]); T = norm(R + Z * 1.1); N = rot(norm(Z - T * T[2]), T, g.uniform(-.9, .9)); d = (3, 2, 1)[lv]; L = (.3 - .15 * z) * (.5 if math.cos(t + .85) > .55 and z < .85 else 1) * (.5, .62, .85)[lv] * g.uniform(.85, 1.15)
            for q in fork([], g, stem(z), T, N, L, .0095 * (1, 1.2, 1.8)[lv], d, 0, 1 / (d + 1), dict(spread=.45, sway=.3, long=.78, thin=.9, pull=Z * .3)):
                r = (np.linspace(0, 1, 4), np.linspace(0, 1, 3), np.array([0, 1.]))[lv]; strip(w, q, 'weed', r, rounded(r, False, True) * np.where((r > .99) & q['last'], .3, 1), [-1, 0, 1] if lv == 0 else [-1, 1], (lambda a, r: .3 * (1 - np.abs(a))) if lv == 0 else None)
        # The purse hangs beside the stem. 1 unit is 12 cm, so the case is 5.6 cm long and 2.2 cm wide.
        c0, up, out = np.array([.085, -.13, .24]), norm(np.array([.16, -.12, 1.0])), norm(np.array([.75, -.66, 0])); out = norm(out - up * np.dot(out, up)); face = np.cross(up, out); nv = (22, 10, 5)[lv]; s = np.linspace(0, 1, nv); a = np.linspace(0, 2 * PI, (25, 13, 7)[lv])
        wide = curve([(0, .078), (.08, .065), (.24, .069), (.5, .094), (.76, .087), (.92, .062), (1, .073)], s); deep = curve([(0, .006), (.12, .022), (.45, .052), (.7, .045), (.9, .018), (1, .005)], s)
        ca, sa = np.cos(a), np.sin(a); P = c0 + up * (s * .47)[None, :, None] + out * (np.sign(ca) * np.abs(ca)**.8)[:, None, None] * wide[None, :, None] + face * (np.sign(sa) * np.abs(sa)**1.25)[:, None, None] * deep[None, :, None]; P = P + up * (.022 * np.abs(ca)[:, None]**3 * (np.where(s > .99, 1, 0) - np.where(s < .01, 1, 0)))[..., None]; w.grid(P, 'purse')
        for end in (0, 1):
            for sg in (1, -1):  # Each tendril curls to the stem, winds round it and ends in a loose spring.
                g = np.random.default_rng((103, end, sg + 1)); p0 = c0 + up * (.47 * end + (.02 if end else -.02)) + out * sg * (.068 if end else .074); m = (64, 24, 7)[lv]; k = np.linspace(0, 1, m); z1 = p0[2] + (.07 if end else -.07) + .02 * sg; pts = []
                for x in k:
                    if x < .3: h = x / .3; b = stem(z1) + np.array([.022, 0, 0]); q = p0 * (1 - h) + b * h + up * (.05 * math.sin(h * PI)) * (1 if end else -1) + out * .03 * sg * math.sin(h * PI)
                    else: h = (x - .3) / .7; t = h * 2 * PI * 4.5; r = .0175 + .05 * max(0, h - .6) * (1 + math.sin(t * 1.7)); z = z1 + (1 if end else -1) * (h * .085 + .008 * math.sin(t * .37 + end)); q = stem(z) + np.array([math.cos(t) * r, math.sin(t) * r, .008 * math.sin(t * 2)])
                    pts.append(q)
                w.tube(pts, np.linspace(.0062, .0025, m) * (1, 1.2, 1.6)[lv], (5, 3, 2)[lv], 'cord')
    return plant('mermaids-purse', paints, make, .3, .7)


@life('lugworm-casts', 'x')
def _():
    # The cast of the blow lug (Arenicola marina): a jumbled heap of sandy string, squeezed out of the tail end of its burrow, with a few loose ends that have rolled down.
    def sand(seed, c1, c2):
        def f(U, V): p = np.stack([np.cos(U * 2 * PI), V * 46, np.sin(U * 2 * PI) + seed], -1); n = fbm(p, 3, seed, 3); grain = 1 - sstep(.12, .4, cells(p, 6, seed)); c = mix(tone(c1, U), hexc(c2), sstep(.35, .65, n)); c = mix(c, hexc('#54452f'), grain * .4); return c * (.72 + .28 * np.sin(U * 2 * PI + 1.2) * .5 + .14 + .2 * fbm(p, 3, 2))[..., None], n * .8 - grain * .3
        return f
    paints = {0: (0, 0, .4, 1, sand(1, '#a08c68', '#c4b08a')), 1: (.4, 0, .8, 1, sand(2, '#8d7a58', '#b39e78')), 'heap': (.8, 0, 1, 1, sand(3, '#463b2b', '#62543f'))}
    def make(w, lv):
        w.lathe((0, 0, -.02), Z, [(.35, 0), (.29, .07), (.18, .17), (.002, .24)], (16, 9, 7)[lv], 'heap', v=(0, .2), wobble=lambda a: 1 + .08 * np.sin(a * 3 + 1)); g = np.random.default_rng(112); r0 = .042; nu = (7, 4, 3)[lv]
        # Bottom loops first, and then smaller and more jumbled ones on top.
        loops = [(.33, .02, 1.0, 0), (.27, .075, 1.1, 1), (.22, .125, 1.2, 0), (.17, .185, 1.25, 1), (.125, .24, 1.2, 0), (.08, .3, 1.1, 1)]
        for i, (r, z, turns, box) in enumerate(loops):
            f = g.uniform(0, 7, 6); off = g.normal(0, .035, 2); k = np.linspace(0, 1, (46, 18, 9)[lv]); t = f[0] + k * 2 * PI * turns; rr = r * (1 + .2 * np.sin(t * 3 + f[1]) + .1 * np.sin(t * 5 + f[2])); P = np.stack([off[0] + np.cos(t) * rr, off[1] + np.sin(t) * rr * .92, z + .035 * np.sin(t * 2 + f[3]) + .02 * np.sin(t * 5 + f[4]) + .03 * k], -1)
            w.tube(P, r0 * np.interp(k, [0, .02, .97, 1], [.55, 1, 1, .4]) * (1 + (.07 * np.sin(k * 60 + f[5]) if lv == 0 else 0)), nu, box, v=(0, 1))
        for i in range((15, 12, 6)[lv]):  # Short pieces that cross over the loops, and loose ends at the foot.
            g = np.random.default_rng((113, i)); t = i * 2.4; low = i % 3 == 0; r = g.uniform(.36, .43) if low else g.uniform(.08, .27); z = .02 if low else .31 - r * .75; c = np.array([math.cos(t) * r, math.sin(t) * r, z]); d = rot(np.array([-math.sin(t), math.cos(t), 0]), Z, g.uniform(-.9, .9)); s = np.linspace(-1, 1, (12, 6, 3)[lv]); l = g.uniform(.09, .17)
            P = c + d * (s * l)[:, None] + np.cross(Z, d) * (l * .7 * (s**2 - .4) * g.choice([-1, 1]))[:, None]; dist = np.hypot(P[:, 0], P[:, 1]); P[:, 2] = np.maximum(.015, (.345 - dist * .82) if not low else .02) + (.022 * np.cos(s * 3 + i)); w.tube(P, r0 * .95 * np.interp(np.abs(s), [0, .9, 1], [1, .95, .4]), nu, i % 2, v=(0, .35))
    return plant('lugworm-casts', paints, make, .95, 1.3)

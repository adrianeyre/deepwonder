"""Corals, plants, litter and equipment. The bottom of each growing thing is at z = 0 before it is scaled."""
import math
import numpy as np
from lib import Grown, Model, plain, fin_paint, hexc, mix, sstep, fbm, cells

PI = math.pi
S, UNIT = {}, {}


def thing(name, unit='z'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def tipped(base, tip, at=.7, scale=30):
    B, T = hexc(base), hexc(tip)
    return lambda p, a, b: mix(B * (.75 + .5 * fbm(p, scale)[..., None]), T, sstep(at, 1, a))


def living(base, deep, tip, reach, scale=26):
    """Coral skin: darker low down between the branches, and pale where a branch is still growing."""
    B, D, T = hexc(base), hexc(deep), hexc(tip)
    def paint(p, n, near):
        low = p[:, 2] - p[:, 2].min(); low = low / max(low.max(), 1e-6)
        c = mix(mix(np.broadcast_to(D, p.shape), B, sstep(.02, .5, low)), T, 1 - sstep(reach * .3, reach, near))
        polyps = 1 - sstep(.18, .42, cells(p, 95)); c = mix(c, np.minimum(c * 1.35, 1), polyps * .6)
        return c * (.82 + .36 * fbm(p, scale))[:, None] * (.86 + .14 * sstep(-.6, .5, n[:, 2]))[:, None]
    return paint


def grow(m, p, d, r, depth, g, spread, shrink=.86, up=.2, long=(5, 8), flat=False, forks=(2, 2, 3)):
    """One branch and all that grows from it. Each part starts inside the one before, so the skin is whole."""
    bend = g.uniform(-1, 1, 3) * .16
    if flat: bend[1] *= .15
    l = r * g.uniform(*long); mid = p + (d + bend) * l * .5; e = mid + (d - bend * .4) * l * .5; thin = r * shrink
    m.rod(p, mid, r, (r + thin) / 2); m.rod(mid, e, (r + thin) / 2, thin * (.62 if depth == 0 else 1), depth == 0)
    if depth == 0: return
    k = int(g.choice(forks)); start = g.uniform(0, 2 * PI)
    side = np.cross(d, [0, 1, 0] if flat else ([0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])); side /= np.linalg.norm(side); other = np.cross(d, side)
    for i in range(k):
        t = start + i * 2 * PI / k; w = (side * (1 if i % 2 else -1)) if flat else side * math.cos(t) + other * math.sin(t)
        n = d + w * spread * g.uniform(.7, 1.2) + np.array([0, 0, up]); grow(m, e, n / np.linalg.norm(n), thin, depth - 1, g, spread, shrink, up, long, flat, forks)


@thing('flora-table', 'x')
def _():
    # Table coral (Acropora hyacinthus): a short stalk, arms that spread and join into a plate, and upright branchlets.
    m = Grown(); g = np.random.default_rng(1); m.rod((0, 0, 0), (.01, 0, .1), .085, .06).rod((.01, 0, .1), (0, 0, .19), .06, .1)
    edge = lambda t: .44 + .05 * math.sin(t * 3 + 1) + .03 * math.sin(t * 7)
    top = lambda x, y: .2 + .28 * (x * x + y * y)
    for i in range(46):
        t = i * 2 * PI / 46 + g.uniform(-.04, .04); R = edge(t); q = [np.array([math.cos(t + .12 * math.sin(k * 5 + i)) * R * k, math.sin(t + .12 * math.sin(k * 5 + i)) * R * k, 0]) for k in np.linspace(.1, 1, 6)]
        for v in q: v[2] = top(v[0], v[1])
        for k in range(5): m.rod(q[k], q[k + 1], .019 - .001 * k, .018 - .001 * k, k == 4)
    for i in range(520):
        q = math.sqrt(g.uniform(0, 1)); t = g.uniform(0, 2 * PI); r = q * edge(t) * .98; x, y = math.cos(t) * r, math.sin(t) * r; z = top(x, y); m.rod((x, y, z), (x * 1.03, y * 1.03, z + g.uniform(.03, .055)), .0085, .0055, True)
    return m.build('flora-table', living('#8c7a4e', '#4c4228', '#d9cfa6', .03), .0055, 9000, (110, .8))


@thing('flora-staghorn')
def _():
    # Staghorn coral (Acropora): long round branches in a thicket, each with one pale growing tip.
    m = Grown(); g = np.random.default_rng(8)
    for i in range(9):
        t = i * 2.4; o = .035 * math.sqrt(i); d = np.array([math.cos(t) * .75, math.sin(t) * .75, .8]); grow(m, np.array([math.cos(t) * o, math.sin(t) * o, -.02]), d / np.linalg.norm(d), .03, 4, g, .62, .88, .22, (4.6, 7.5))
    m.rod((0, 0, -.04), (0, 0, .03), .1, .075)
    return m.build('flora-staghorn', living('#a08a58', '#5b4d30', '#efe9d2', .055), .0095, 9000, (100, .8))


@thing('flora-fan')
def _():
    # Sea fan (gorgonian): one flat net of fine branches, which stands across the current.
    m = Grown(); g = np.random.default_rng(4); m.rod((0, 0, -.02), (0, 0, .03), .032, .02)
    for x in (-.8, -.25, .3, .85):
        d = np.array([x, 0, 1.]); grow(m, np.array([0, 0, .02]), d / np.linalg.norm(d), .0135, 6, g, .42, .87, .04, (8, 13), True, (2,))
    return m.build('flora-fan', living('#a8384f', '#6e2337', '#d97a86', .03), .0055, 9000, (120, .6))


@thing('flora-soft')
def _():
    # Soft coral (Dendronephthya): smooth stems with round bunches of polyps at their ends.
    m = Grown(); g = np.random.default_rng(6); m.rod((0, 0, -.03), (0, 0, .1), .085, .07)
    for i in range(7):
        t = i * 2.4; d = np.array([math.cos(t) * (.25 + .1 * i), math.sin(t) * (.25 + .1 * i), 1.]); grow(m, np.array([0, 0, .06]), d / np.linalg.norm(d), .046, 3, g, .7, .8, .15, (3, 4.6))
    for e in list(m.tips):
        for _ in range(7): q = g.uniform(-1, 1, 3); q = q / np.linalg.norm(q) * .024; m.rod(e, np.array(e) + q, .014, .012, True)
    return m.build('flora-soft', living('#d7899c', '#b9a3a0', '#f6d3d6', .03), .0075, 9000, (130, .6), .5)


@thing('flora-sponge')
def _():
    m = Model(); g = np.random.default_rng(3); paint = tipped('#c98a2f', '#8a4a1c', .85, 18)
    for i in range(7):
        t = i * 2.4; r = .05 + .02 * i; x, y = math.cos(t) * r * 1.4, math.sin(t) * r * 1.4; h = g.uniform(.45, 1); w = g.uniform(.05, .075); m.tube([(x, y, 0), (x * 1.25, y * 1.25, h * .55), (x * 1.4, y * 1.4, h), (x * 1.4, y * 1.4, h * .9)], [(0, w * .7), (.6, w), (.88, w * 1.08), (.93, w * .8), (1, w * .5)], paint, nu=18, nv=40, share=.1)
    return m.build('flora-sponge', 'warts', 60, 1.2, rough=.85)


@thing('flora-barrel')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 90); k = np.linspace(0, 1, 40); prof = np.where(k < .72, .2 + .22 * np.sin(k / .72 * PI * .62), .4 - (k - .72) * 1.05); z = np.where(k < .72, k / .72, 1 - (k - .72) * 2.6); R = prof[None] * (1 + .07 * np.abs(np.sin(a * 9))[:, None]); P = np.stack([np.cos(a)[:, None] * R, np.sin(a)[:, None] * R, np.broadcast_to(z, (90, 40))], -1); m.add(P, plain('#d9d2b8', '#a89e7e', 10), 1.0, None, True); return m.build('flora-barrel', 'warts', 60, 1.4, rough=.9)


def blades(name, n, h, w, c1, c2, spread, lean, seed=1, curl=.1, flat=.12):
    m = Model(); g = np.random.default_rng(seed); paint = tipped(c1, c2, .3, 14)
    for i in range(n):
        t = g.uniform(0, 2 * PI); r = spread * math.sqrt(g.uniform(0, 1)); b = np.array([math.cos(t) * r, math.sin(t) * r, 0]); d = np.array([math.cos(t + g.uniform(-1, 1)), math.sin(t + g.uniform(-1, 1)), 0]) * lean; l = h * g.uniform(.55, 1); m.tube([b, b + d * l * .25 + np.array([0, 0, l * .5]), b + d * l + np.array([0, 0, l * (1 - curl)])], [(0, w * .6), (.4, w), (.85, w * .7), (1, w * .1)], paint, nu=6, nv=12, share=.01, flat=flat)
    return m.build(name, 'skin', 30, .5, rough=.55)


S['flora-seagrass'] = lambda: blades('flora-seagrass', 34, 1, .016, '#4f7a2f', '#9ab552', .2, .28)
S['flora-wrack'] = lambda: blades('flora-wrack', 60, .8, .04, '#5a4a1c', '#a3862f', .22, .9, 3, .45)
S['flora-algae'] = lambda: blades('flora-algae', 90, .5, .018, '#3f6b2a', '#7fae3f', .4, .5, 5, .2, .3)
S['flora-kelpcold'] = lambda: blades('flora-kelpcold', 16, 1, .075, '#4a3a16', '#8f7430', .07, .55, 7, .3, .06)
for k in ('seagrass', 'wrack', 'algae', 'kelpcold'): UNIT['flora-' + k] = 'z'


@thing('flora-kelp')
def _():
    # Giant kelp: long stems, each blade held up by its own gas float.
    m = Model(); g = np.random.default_rng(9); leaf = tipped('#6a5a1c', '#b59a3a', .2, 20); stem = plain('#5d4a18', '#7d6a2a')
    for s in range(3):
        x0, y0 = math.cos(s * 2.1) * .012, math.sin(s * 2.1) * .012; pts = [np.array([x0 + .012 * math.sin(z * 9 + s) * z, y0 + .012 * math.cos(z * 7 + s) * z, z]) for z in np.linspace(0, .94 + .03 * s, 9)]; m.tube(pts, [(0, .0022), (1, .0012)], stem, nu=6, nv=50, share=.03)
        for i in range(44):
            z = .05 + .9 * i / 44; k = z / (.94 + .03 * s) * 8; j = min(int(k), 7); c = pts[j] + (pts[j + 1] - pts[j]) * (k - j); t = i * 2.4 + s; d = np.array([math.cos(t), math.sin(t), 0]); l = g.uniform(.035, .055); m.tube([c, c + d * .005, c + d * .009], [(0, .0008), (.6, .0026), (1, .001)], stem, nu=5, nv=5, share=.002); m.tube([c + d * .009, c + d * (l * .5) + np.array([0, 0, .006]), c + d * l + np.array([0, 0, -.012])], [(0, .001), (.3, .0062), (.8, .004), (1, .0004)], leaf, nu=6, nv=9, share=.004, flat=.1)
    return m.build('flora-kelp', 'skin', 200, .5, rough=.45)


@thing('flora-sargassum', 'x')
def _():
    m = Model(); g = np.random.default_rng(2); leaf = tipped('#8a6a1c', '#d9b24a', .2, 14); fl = plain('#c9a03a', '#a37c22')
    for i in range(26):
        t = i * 2.4; p = np.array([g.uniform(-.2, .2), g.uniform(-.2, .2), g.uniform(-.04, .04)]); d = np.array([math.cos(t), math.sin(t), g.uniform(-.25, .2)]); e = p + d * g.uniform(.2, .36); m.tube([p, (p + e) / 2 + g.uniform(-.04, .04, 3), e], .004, fl, nu=5, nv=10, share=.004)
        for j in range(9):
            c = p + (e - p) * (j + 1) / 9; q = g.uniform(-1, 1, 3); q /= np.linalg.norm(q); m.tube([c, c + q * .035, c + q * .07], [(0, .002), (.5, .009), (1, .001)], leaf, nu=5, nv=6, share=.002, flat=.15)
            if j % 2: m.ball(c - q * .016, .0095, fl, nu=8, nv=6, share=.002)
    return m.build('flora-sargassum', 'skin', 60, .5, rough=.5)


def rock(name, seed, c1, c2, rough=1.0, tall=.7, moss=None):
    m = Model(); a = np.linspace(0, 2 * PI, 80); b = np.linspace(.001, PI - .001, 50); D = np.stack([np.sin(b)[None] * np.cos(a)[:, None], np.sin(b)[None] * np.sin(a)[:, None], np.broadcast_to(np.cos(b), (80, 50))], -1)
    h = .34 + .3 * (fbm(D, 1.3, seed) - .5) * rough + .16 * (np.minimum(cells(D, 1.8, seed), .8) - .4) + .05 * (fbm(D, 6, seed + 3) - .5); P = D * h[..., None] * np.array([1, .85, tall])
    def paint(p, u, v):
        c = mix(np.broadcast_to(hexc(c1), p.shape), hexc(c2), sstep(.35, .65, fbm(p, 9, seed))) * (.7 + .6 * fbm(p, 50, 3)[..., None]); return mix(c, hexc(moss), sstep(.0, .16, p[..., 2]) * sstep(.42, .62, fbm(p, 7, seed + 9))) if moss else c
    m.add(P, paint, 1.0, None, True); return m.build(name, 'shell', 60, 1.5, rough=.9)


S['rock-reef'] = lambda: rock('rock-reef', 3, '#8a7d66', '#5f5544', moss='#a3667a')
S['rock-grey'] = lambda: rock('rock-grey', 8, '#6d6f6c', '#4a4c4b', moss='#5d6640')
S['rock-dark'] = lambda: rock('rock-dark', 14, '#2f2d2c', '#1c1b1c', 1.3)
S['nodule'] = lambda: rock('nodule', 21, '#1c1a19', '#2a2624', .5, .8)
for k in ('rock-reef', 'rock-grey', 'rock-dark', 'nodule'): UNIT[k] = 'x'
UNIT['dumbo-octopus'] = 'max'


@thing('ice-floe', 'x')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 140); D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); R = .5 * (.82 + .3 * (fbm(D, 2.2, 5) - .5) + .1 * (fbm(D, 9, 6) - .5)); t = np.linspace(0, 1, 40)
    r = np.interp(t, [0, .45, .52, .62, .8, 1], [.001, .97, 1, .98, .8, .001]); z = np.interp(t, [0, .45, .52, .62, .8, 1], [.03, .024, .006, -.02, -.085, -.13]); P = np.stack([np.cos(a)[:, None] * R[:, None] * r, np.sin(a)[:, None] * R[:, None] * r, np.broadcast_to(z, (140, 40)) + .02 * (fbm(np.stack([np.cos(a)[:, None] * r, np.sin(a)[:, None] * r, 0 * r + 0 * a[:, None]], -1), 5, 2) - .5) * np.sin(PI * t)], -1)
    m.add(P, lambda p, u, v: mix(np.broadcast_to(hexc('#f4f8fa'), p.shape), hexc('#7fc4d6'), sstep(.0, .09, -p[..., 2])) * (.9 + .16 * fbm(p, 20)[..., None]), 1.0, None, True); return m.build('ice-floe', 'skin', 30, .9, rough=.35)


@thing('ice-pack', 'x')
def _():
    """Arctic pack ice in summer: a broken, angular sheet with wind-blown snow, blue melt ponds and a pressure ridge. Brown algae grow underneath."""
    m = Model(); g = np.random.default_rng(19); na, nr = 220, 70; a = np.linspace(0, 2 * PI, na); k = np.linspace(.0005, 1, nr)
    # Ice breaks along straight lines, so its outline is a polygon with rough edges.
    R = np.full(na, 9.0)
    for t, d in zip(np.linspace(0, 2 * PI, 9)[:-1] + g.uniform(-.25, .25, 8), g.uniform(.85, 1, 8)): c = np.cos(a - t); R = np.where(c > .2, np.minimum(R, .5 * d / np.maximum(c, .2)), R)
    ring = np.stack([np.cos(a), np.sin(a), 0 * a], -1); R = R * (1 + .035 * (fbm(ring, 9, 4) - .5) + .03 * (fbm(ring, 30, 8) - .5)); R[-1] = R[0]
    X = np.cos(a)[:, None] * R[:, None] * k; Y = np.sin(a)[:, None] * R[:, None] * k; flat = np.stack([X, Y, 0 * X], -1)
    pond = sstep(.56, .62, fbm(flat, 9, 12)) * (1 - sstep(.17, .24, np.hypot(X, Y))); drift = fbm(flat * np.array([1, .35, 1]), 16, 3) - .5
    top = .045 + .012 * drift - .012 * pond; top[:, -3:] -= np.array([.002, .007, .016]); snow, blue, deep = hexc('#f3f7f9'), hexc('#8fcfda'), hexc('#3f9fb4')
    def above(p, u, v):
        q = p * np.array([1, 1, 0]); w = sstep(.56, .62, fbm(q, 9, 12)) * (1 - sstep(.17, .24, np.hypot(p[..., 0], p[..., 1]))); c = mix(np.broadcast_to(snow, p.shape), hexc('#c4dbe4'), sstep(.42, .7, fbm(q * np.array([1, .35, 1]), 22, 5)) * .75)
        c = mix(c, hexc('#9fc3d0'), sstep(.455, .5, 1 - np.abs(fbm(q, 5, 31) - .5) * 9) * .4); return mix(mix(c, blue, sstep(.02, .35, w)), deep, sstep(.45, 1, w) * .8)
    m.add(np.stack([X, Y, top], -1), above, 1.0, None, True)
    lump = fbm(flat, 6, 21) - .5; fine = fbm(flat, 22, 23) - .5; low = -.088 - .06 * lump - .022 * fine
    def below(p, u, v):
        # The algae grow in patches, thickest where the ice is thin.
        q = p * np.array([1, 1, 0]); c = mix(np.broadcast_to(hexc('#bfe3e6'), p.shape), hexc('#74b7c4'), sstep(.35, .7, fbm(q, 13, 41))); return mix(c, hexc('#8a6a2c'), sstep(.46, .66, fbm(q, 8, 44)) * (.45 + .5 * fbm(q, 40, 45)))
    m.add(np.stack([X * .96, Y * .96, low], -1)[::-1], below, .99, None, True)
    h = np.linspace(0, 1, 14); E, F = np.stack([X[:, -1], Y[:, -1], top[:, -1]], -1), np.stack([X[:, -1] * .96, Y[:, -1] * .96, low[:, -1]], -1); W = E[:, None] * (1 - h[None, :, None]) + F[:, None] * h[None, :, None]
    W[..., :2] *= (1 - .05 * np.sin(PI * h)[None, :, None] * (.4 + fbm(W, 18, 6)[..., None])); W[-1] = W[0]
    m.add(W, lambda p, u, v: mix(mix(np.broadcast_to(hexc('#dcecf1'), p.shape), hexc('#5fb3c6'), sstep(.1, .7, v)), hexc('#e9f3f6'), sstep(.55, .7, fbm(p, 26, 9)) * .5), .5, None, True)
    # Two sheets were pushed together here. Broken blocks are piled along the line, and more of them hang underneath.
    block = lambda p, u, v: mix(np.broadcast_to(hexc('#e8f2f6'), p.shape), hexc('#86c3d3'), sstep(.4, .7, fbm(p, 14, 7)) * .8)
    for i in range(34):
        x = g.uniform(-.27, .27); y = .345 + .03 * math.sin(x * 14) + g.uniform(-.022, .022); w = g.uniform(.03, .062)
        if math.hypot(x, y) < .43: slab(m, (x, y, .052 + g.uniform(0, .02)), (w, w * g.uniform(.6, 1), .02), block, .012, g.uniform(0, PI), g.uniform(-.55, .55), 5)
        if i % 2: slab(m, (x, y - .02, -.1 - g.uniform(0, .025)), (w * 1.2, w, .03), block, .012, g.uniform(0, PI), g.uniform(-.5, .5), 5)
    # A few blocks were pushed up on end, so that the ridge stands out against the sky.
    for x in np.linspace(-.24, .24, 13):
        x = x + g.uniform(-.012, .012); y = .345 + .03 * math.sin(x * 14) + g.uniform(-.012, .012); w = g.uniform(.03, .05); t = g.uniform(.075, .135)
        if math.hypot(x, y) < .42: slab(m, (x, y, t), (w, w * .7, .026), block, .012, g.uniform(0, PI), g.uniform(-.9, .9), 5); slab(m, (x + .012, y, t - .04), (w * 1.2, w, .034), block, .012, g.uniform(0, PI), g.uniform(-.4, .4), 5)
    return m.build('ice-pack', 'skin', 45, 1.1, rough=.55)


@thing('inoceramid', 'x')
def _():
    """A huge, flat clam that lay on the mud of Cretaceous seas, with oysters growing on it."""
    m = Model(); g = np.random.default_rng(8); a = np.linspace(0, 2 * PI, 110); b = np.linspace(0, 1, 60); edge = 1 + .05 * np.cos(a * 2) + .07 * np.cos(a - .5) + .02 * np.sin(a * 5)
    def paint(p, u, v): return mix(np.broadcast_to(hexc('#a89c80'), p.shape), hexc('#5f5847'), sstep(.35, .75, fbm(p, 7, 4)) * .8 + .22 * np.abs(np.sin(v * 46)))
    for top in (1, 0):
        # The beak is off to one side, so the ridges crowd together there and spread out at the other edge.
        x = (.5 * np.cos(a)[:, None] * edge[:, None] * b - .13 * (1 - b)); y = .4 * np.sin(a)[:, None] * edge[:, None] * b
        z = .085 * (1 - b**2.4) * np.ones((110, 1)) + .007 * np.abs(np.sin(b * 23)) * b; tilt = .13 * (x + .5) if top else 0
        P = np.stack([x, y, z * (1 if top else -.35) + tilt], -1); m.add(P if top else P[::-1], paint, 1.0 if top else .4, None, True)
    for _ in range(16):
        t = g.uniform(0, 2 * PI); r = g.uniform(.12, .85); x, y = .5 * math.cos(t) * r - .13 * (1 - r), .4 * math.sin(t) * r; s = g.uniform(.018, .036)
        m.ball((x, y, .085 * (1 - r**2.4) + .13 * (x + .5) + .004), (s, s * .8, s * .35), plain('#c9c0aa', '#8f866f', 30, .8), nu=12, nv=8, share=.02)
    return m.build('inoceramid', 'warts', 40, .8, rough=.85)


@thing('vent-chimney')
def _():
    m = Model(); g = np.random.default_rng(5)
    def crust(p, v, u):
        # Black sulphide, with rust-coloured and pale mineral patches, and a fresh pale rim at each opening.
        c = mix(np.broadcast_to(hexc('#3a322b'), p.shape), hexc('#15120f'), sstep(.4, .62, fbm(p, 16, 1))); c = mix(c, hexc('#6e4a30'), sstep(.54, .74, fbm(p, 7, 21)) * .6)
        c = mix(c, hexc('#a89f8e'), sstep(.58, .76, fbm(p, 11, 33)) * .5); return mix(c, hexc('#b9ad98'), sstep(.955, .99, v) * .35)
    spires = [(0, 0, 1, .085), (.13, .05, .7, .06), (-.11, .09, .54, .055), (.03, -.14, .42, .055), (-.13, -.09, .3, .05), (.17, -.08, .24, .045), (-.02, .17, .2, .045)]
    for i, (x, y, h, w) in enumerate(spires):
        lean = g.uniform(-.035, .035, (3, 2)); m.tube([(x * 1.25, y * 1.25, 0), (x + lean[0, 0], y + lean[0, 1], h * .3), (x * .85 + lean[1, 0], y * .85 + lean[1, 1], h * .65), (x * .8 + lean[2, 0], y * .8 + lean[2, 1], h)], [(0, w * 2.3), (.15, w * 1.5), (.4, w * 1.1), (.75, w * .85), (.95, w * .62), (1, w * .5)], crust, nu=56, nv=150, share=.42 if i == 0 else .2)
        # Minerals build up in lumps, ledges and knobs, never in a smooth tube.
        P = m.parts[-1]['P']; mid = P[:-1].mean(0, keepdims=True); out = P - mid; v = np.linspace(0, 1, 150)[None, :, None]
        rough = .62 + .75 * fbm(P, 7, 3 + i, 3)[..., None] + .16 * sstep(.45, .7, fbm(P, 20, 40 + i, 2))[..., None] + .16 * np.maximum(0, np.sin(P[..., 2:] * 34 + 9 * fbm(P, 5, i, 2)[..., None]))**4
        P[:] = mid + out * (rough * (1 - v**12 * .4) + v**12 * .4); P[-1] = P[0]
    return m.build('vent-chimney', 'warts', 60, 1.6, rough=.95)


@thing('mangrove')
def _():
    m = Model(); g = np.random.default_rng(3); bark = plain('#5f4d3a', '#3a2f24', 20, .9); leaf = tipped('#2f5a26', '#6f9a3f', .4); m.tube([(0, 0, .42), (.02, .01, .7), (.01, -.02, 1)], [(0, .035), (1, .018)], bark, share=.1)
    for i in range(16): t = i * 2.4; r = g.uniform(.12, .34); m.tube([(0, 0, g.uniform(.4, .6)), (math.cos(t) * r * .6, math.sin(t) * r * .6, .38), (math.cos(t) * r, math.sin(t) * r, 0)], [(0, .014), (1, .009)], bark, nu=8, nv=20, share=.03)
    for i in range(130): t = g.uniform(0, 2 * PI); r = g.uniform(0, .34); c = np.array([math.cos(t) * r, math.sin(t) * r, g.uniform(.72, 1.05)]); q = g.uniform(-1, 1, 3); q /= np.linalg.norm(q); m.tube([c, c + q * .035, c + q * .07], [(0, .002), (.5, .017), (1, .002)], leaf, nu=5, nv=5, share=.003, flat=.12)
    return m.build('mangrove', 'warts', 60, 1.2, rough=.8)


@thing('stalactite')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 40); k = np.linspace(0, 1, 60); r = .11 * (1 - k)**1.4 + .012 + .008 * np.sin(k * 40) * (1 - k); P = np.stack([np.cos(a)[:, None] * r * (1 + .1 * np.sin(a * 6))[:, None], np.sin(a)[:, None] * r, np.broadcast_to(1 - k, (40, 60))], -1); m.add(P, plain('#d9ceb2', '#9c8c6c', 12), 1.0, None, True); return m.build('stalactite', 'warts', 40, 1, rough=.6)


# --- litter ---------------------------------------------------------------------------------------------
@thing('litter-bottle', 'y')
def _():
    m = Model(); m.body([(0, .055), (.08, .057), (.09, .05), (.2, .06), (.36, .13), (.5, .135), (.62, .122), (.9, .135), (.98, .125), (1, .08)], [(0, .055), (.08, .057), (.09, .05), (.2, .06), (.36, .13), (.5, .135), (.62, .122), (.9, .135), (.98, .125), (1, .08)], [(0, 0), (1, 0)], lambda p, s, a: np.where((s < .09)[..., None], hexc('#1f6fd9'), np.where(((s > .45) & (s < .72))[..., None], mix(np.broadcast_to(hexc('#e8f0f4'), p.shape), hexc('#e23c3c'), sstep(.0, .02, np.sin(a * 2) * .1)), hexc('#cfe6ee')))); return m.build('litter-bottle', 'skin', 20, .2, rough=.12)


@thing('litter-can', 'y')
def _():
    m = Model(); r = [(0, .2), (.05, .27), (.12, .3), (.88, .3), (.95, .27), (1, .2)]; m.body(r, r, [(0, 0), (1, 0)], lambda p, s, a: np.where(((s < .1) | (s > .9))[..., None], hexc('#c9ced2'), mix(np.broadcast_to(hexc('#d92f2f'), p.shape), hexc('#ffffff'), sstep(.0, .05, np.sin(s * 9 + a))))); return m.build('litter-can', 'skin', 20, .3, rough=.25)


@thing('litter-bag', 'y')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 70); k = np.linspace(0, 1, 40); D = np.stack([np.cos(a)[:, None] * np.ones((1, 40)), np.sin(a)[:, None] * np.ones((1, 40)), np.broadcast_to(k * 3, (70, 40))], -1); r = (.12 + .2 * np.sin(k * PI * .85)) * (1 + .5 * (fbm(D, 2.2, 3) - .5)); P = np.stack([np.cos(a)[:, None] * r, np.broadcast_to(.5 - k, (70, 40)), np.sin(a)[:, None] * r * .7], -1); m.add(P, plain('#f2f4f5', '#cfd6da', 6), 1.0, None, True)
    for sg in (1, -1): m.tube([(sg * .1, .45, 0), (sg * .12, .62, .02), (sg * .04, .7, 0), (sg * .02, .48, 0)], .012, plain('#f2f4f5'), flat=.4)
    return m.build('litter-bag', 'skin', 12, 1.2, rough=.35)


@thing('litter-net', 'x')
def _():
    m = Model(); f = plain('#1fb58a', '#17806a'); g = np.random.default_rng(2); X = np.linspace(-.5, .5, 12); H = lambda x, y: .12 * math.sin(x * 6 + 1) * math.cos(y * 5) + .1
    for x in X: m.tube([(x + .03 * math.sin(y * 9), y, H(x, y)) for y in X], [(0, .005), (1, .005)], f, nu=5, nv=30, share=.01); m.tube([(y, x + .03 * math.sin(y * 7), H(y, x) + .004) for y in X], [(0, .005), (1, .005)], f, nu=5, nv=30, share=.01)
    for i in range(4): m.ball((-.4 + i * .27, .5, H(-.4 + i * .27, .5) + .03), (.035, .05, .035), plain('#ff7a1c'))
    return m.build('litter-net', 'skin', 20, .4, rough=.6)


@thing('litter-rope', 'x')
def _():
    m = Model(); t = np.linspace(0, 6 * PI, 60); P = [(math.cos(x) * (.32 + .05 * math.sin(x * .7)), math.sin(x) * (.3 + .06 * math.cos(x * .5)), .02 * x / 3 + .02 * math.sin(x * 3)) for x in t]; B, T = hexc('#1c62c9'), hexc('#ffffff'); m.tube(P, [(0, .028), (1, .028)], lambda p, a, b: mix(np.broadcast_to(B, p.shape), T, (np.sin(a * 420 + b * 12.56) > .75) * 1.0), nu=10, nv=260, share=1); return m.build('litter-rope', 'skin', 60, .8, rough=.7)


@thing('litter-straw-wrapper', 'x')
def _():
    m = Model(); x = np.linspace(-.5, .5, 40); y = np.linspace(-.09, .09, 8); P = np.stack([np.broadcast_to(x, (8, 40)), y[:, None] + .03 * np.sin(x * 9)[None], .05 * np.sin(x * 11)[None] + .04 * np.cos(y * 20)[:, None]], -1); m.add(P, lambda p, u, v: mix(np.broadcast_to(hexc('#fbfbfb'), p.shape), hexc('#ff4f7a'), (np.sin(v * 60) > .3) * 1.0), 1.0); return m.build('litter-straw-wrapper', 'skin', 20, .3, rough=.3)


# --- vessels ----------------------------------------------------------------------------------------------
@thing('submarine', 'y')
def _():
    m = Model(); hull = lambda p, s, a: mix(np.where((np.abs(np.cos(a)) < .1)[..., None], hexc('#1d2226'), hexc('#f2b21c')) * (.92 + .12 * fbm(p, 30)[..., None]), hexc('#c9861a'), ((np.abs((s * 12) % 1 - .5) > .485)) * .6)
    r = [(0, .1), (.05, .15), (.12, .175), (.6, .18), (.85, .11), (1, .03)]; m.body(r, r, [(0, 0), (1, .01)], hull); metal = plain('#8b9399', '#5b6268', 40, .5); dark = plain('#1d2226', '#0e1113')
    m.ball((0, .5, 0), (.165, .16, .165), lambda p, a, b: mix(np.broadcast_to(hexc('#9fd0e0'), p.shape), hexc('#e8fbff'), sstep(.05, .14, p[..., 2])), nu=40, nv=26, share=.2); m.tube([(math.sin(t) * .176, .45, math.cos(t) * .176) for t in np.linspace(0, 2 * PI, 30)], [(0, .014), (1, .014)], metal, nu=10, nv=80, share=.05)
    for sg in (1, -1):
        m.tube([(sg * .2, .32, -.16), (sg * .2, -.3, -.16)], [(0, .03), (.05, .042), (.95, .042), (1, .02)], dark, share=.06); m.tube([(sg * .13, .15, -.1), (sg * .2, .15, -.16)], .016, metal); m.tube([(sg * .13, -.15, -.1), (sg * .2, -.15, -.16)], .016, metal)
        m.tube([(sg * .14, .1, .08), (sg * .25, .08, .09)], .018, metal); m.tube([(sg * .27, .14, .09), (sg * .27, .02, .09)], [(0, .05), (.1, .058), (.9, .058), (1, .045)], dark, nu=20, share=.05); m.ball((sg * .13, .43, .15), (.03, .035, .03), plain('#fff6d0'))
    m.tube([(0, -.02, .17), (0, -.02, .27)], [(0, .1), (.8, .085), (1, .07)], plain('#f2b21c', '#c9861a', 20, .3), nu=26, share=.06); m.tube([(0, -.04, .27), (0, -.04, .36), (0, .0, .37)], .01, metal)
    fp = plain('#1d2226', '#30363b')
    for a in (0, PI / 2, PI, 3 * PI / 2): m.fin(.86, .97, a, [(0, .1), (.5, .13), (1, .12)], [(0, .03), (1, .03)], fp, thick=.01, sink=.3)
    for i in range(5): t = 2 * PI * i / 5; m.foil(lambda k, t=t: np.array([math.cos(t) * .02, -.51 - k * .02, math.sin(t) * .02 + .01]), [math.cos(t), .15, math.sin(t)], [(0, .09), (1, .1)], [(0, 0), (1, .02)], metal, thick=.004, share=.02)
    return m.build('submarine', 'skin', 30, .15, rough=.3)


@thing('scooter', 'y')
def _():
    """The underwater scooter that a diver holds by its bar. Its two grips are beside the propeller, at y = -.3 and z = .06."""
    m = Model(); yellow, dark, metal, black = hexc('#f2b21c'), hexc('#1d2226'), plain('#8b9399', '#5b6268', 40, .5), plain('#1d2226', '#30363b', 30, .4)
    def hull(p, s, a):
        c = np.broadcast_to(yellow, p.shape) * (.92 + .12 * fbm(p, 30)[..., None]); c = mix(c, dark, (s < .1) | (s > .66) | ((s > .3) & (s < .325))); return mix(c, hexc('#eef0ea'), (s > .34) & (s < .38))
    r = [(0, .012), (.03, .07), (.1, .125), (.22, .16), (.6, .16), (.78, .1), (.92, .04), (1, .012)]; m.body(r, r, [(0, 0), (1, 0)], hull)
    # A ring round the propeller, so that nothing can touch the blades, and the three struts that hold it.
    loop = np.array([(.205, -.24), (.222, -.25), (.226, -.33), (.215, -.46), (.205, -.465), (.2, -.33), (.198, -.25), (.205, -.24)]); t = np.linspace(0, 2 * PI, 49); k = np.linspace(0, 1, 29); at = np.linspace(0, 1, len(loop))
    R, Y = np.interp(k, at, loop[:, 0]), np.interp(k, at, loop[:, 1]); m.add(np.stack([np.sin(t)[:, None] * R, np.broadcast_to(Y, (49, 29)), np.cos(t)[:, None] * R], -1), lambda p, u, v: mix(np.broadcast_to(dark, p.shape), yellow, (p[..., 1] < -.4) * 1.0) * (.9 + .14 * fbm(p, 30)[..., None]), .2, None, True)
    for i in range(3): a = 2 * PI * i / 3; m.tube([(math.sin(a) * .1, -.24, math.cos(a) * .1), (math.sin(a) * .207, -.29, math.cos(a) * .207)], [(0, .016), (1, .014)], black, nu=12, nv=8, share=.03)
    for i in range(3): t = 2 * PI * i / 3 + .5; m.foil(lambda k, t=t: np.array([math.cos(t) * .03, -.37 - k * .05, math.sin(t) * .03]), [math.cos(t), .1, math.sin(t)], [(0, .14), (.5, .16), (1, .15)], [(0, 0), (1, .03)], metal, thick=.006, share=.03)
    # A soft grip on each side of the ring, on a short arm.
    for sg in (1, -1):
        m.tube([(sg * .2, -.3, .03), (sg * .25, -.3, .06), (sg * .44, -.3, .06)], [(0, .024), (.3, .018), (1, .016)], metal, nu=16, nv=24, share=.04)
        m.tube([(sg * .27, -.3, .06), (sg * .45, -.3, .06)], [(0, .012), (.04, .029), (.94, .029), (1, .01)], lambda p, a, b: np.broadcast_to(dark, p.shape) * (1 + .7 * ((p[..., 0] * 60) % 1 > .5))[..., None], nu=20, nv=40, share=.05)
    m.ball((0, .46, .0), (.05, .035, .05), plain('#fff6d0', '#ffe9a0'), nu=24, share=.03)
    return m.build('scooter', 'skin', 30, .15, rough=.35)


@thing('bathyscaphe', 'y')
def _():
    """The Expedition's own vessel, built like the Trieste of 1960: a long float, with a small, thick-walled crew ball hung underneath."""
    m = Model(); white, trim, steel, dark = hexc('#eef0ec'), hexc('#d6552a'), plain('#9aa3a8', '#6a7378', 40, .5), plain('#20272c', '#0f1417')
    def hull(p, s, a):
        c = np.broadcast_to(white, p.shape) * (.9 + .14 * fbm(p, 24)[..., None]); c = mix(c, trim, ((s > .09) & (s < .15)) | ((s > .85) & (s < .9))); c = mix(c, trim, (np.abs(np.cos(a) + .12) < .05) & (s > .15) & (s < .85))
        # Joins between the steel plates, and a little rust below them.
        c = c * (1 - .3 * ((np.abs((s * 11) % 1 - .5) > .488) | (np.abs((a / (2 * PI) * 10) % 1 - .5) > .491)))[..., None]; return mix(c, hexc('#8c5a3a'), sstep(.62, .78, fbm(p * np.array([1, 1, .3]), 18, 9)) * .35)
    r = [(0, .012), (.03, .055), (.1, .098), (.2, .112), (.8, .112), (.92, .085), (1, .02)]; m.body(r, r, [(0, .09), (1, .09)], hull)
    # The crew ball, its thick window, and the ring that holds it.
    m.ball((0, .13, -.115), .082, lambda p, a, b: np.broadcast_to(hexc('#c9ced0'), p.shape) * (.8 + .3 * fbm(p, 30)[..., None]), nu=48, nv=34, share=.3)
    m.tube([(0, .195, -.122), (0, .222, -.124)], [(0, .036), (.6, .034), (1, .027)], steel, nu=26, nv=10, share=.05); m.ball((0, .219, -.124), (.022, .008, .022), plain('#1a4654', '#0a2028'), nu=24, share=.03)
    m.tube([(math.sin(t) * .084, .13 + math.cos(t) * .084, -.112) for t in np.linspace(0, 2 * PI, 40)], [(0, .007), (1, .007)], steel, nu=10, nv=90, share=.05)
    for sg in (1, -1):
        for y in (.07, .19): m.tube([(sg * .05, y, -.005), (sg * .066, .13 + (y - .13) * .7, -.075)], [(0, .008), (1, .008)], steel, nu=10, nv=8, share=.02)
        # Lamps on arms, side fins and a thruster on each side.
        m.tube([(sg * .05, .27, .01), (sg * .09, .31, -.05)], [(0, .006), (1, .006)], steel, nu=8, nv=10, share=.015); m.ball((sg * .09, .318, -.055), (.017, .021, .017), plain('#fff6d0', '#ffe9a0'), share=.02)
        m.tube([(sg * .1, -.2, .09), (sg * .15, -.2, .09)], [(0, .01), (1, .01)], steel, nu=10, nv=8, share=.015); m.tube([(sg * .16, -.165, .09), (sg * .16, -.24, .09)], [(0, .028), (.1, .034), (.9, .034), (1, .026)], dark, nu=24, share=.04)
        m.tube([(sg * .075, .3, -.012), (sg * .075, -.28, -.012)], [(0, .008), (1, .008)], steel, nu=10, nv=30, share=.03)
    # Hoppers of iron shot, which it drops to float back up, and the tower on top.
    for y in (.0, .285): m.tube([(0, y, .0), (0, y, -.1)], [(0, .05), (.35, .048), (1, .014)], dark, nu=26, nv=16, share=.05)
    m.tube([(0, .12, .17), (0, .12, .25)], [(0, .042), (.85, .04), (1, .034)], lambda p, a, b: mix(np.broadcast_to(white, p.shape), trim, a > .8) * (.9 + .14 * fbm(p, 30)[..., None]), nu=30, nv=20, share=.08); m.ball((0, .12, .25), (.034, .034, .007), steel, share=.02)
    m.tube([(0, .09, .24), (0, .09, .33)], [(0, .003), (1, .002)], steel, nu=8, nv=8, share=.01); rail = [(sg * .045, y, .222) for sg, y in ((1, .2), (1, -.2), (-1, -.2), (-1, .2), (1, .2))]
    for p, q in zip(rail, rail[1:]): m.tube([p, q], [(0, .003), (1, .003)], steel, nu=8, nv=10, share=.01)
    for sg, y in ((1, .2), (1, 0), (1, -.2), (-1, .2), (-1, 0), (-1, -.2)): m.tube([(sg * .045, y, .19), (sg * .045, y, .222)], [(0, .003), (1, .003)], steel, nu=8, nv=6, share=.01)
    fp = lambda p, a, b: mix(np.broadcast_to(white, p.shape), trim, b > .7) * (.88 + .16 * fbm(p, 30)[..., None])
    for t in (0, PI / 2, 3 * PI / 2): m.fin(.84, .97, t, [(0, .06), (.5, .085), (1, .08)], [(0, .03), (1, .035)], fp, thick=.008, sink=.3)
    return m.build('bathyscaphe', 'skin', 34, .25, rough=.42)


# --- things to explore ------------------------------------------------------------------------------------
def slab(m, c, size, paint, share=.05, turn=0, tilt=0, round_=9):
    """A block with softened edges."""
    a = np.linspace(0, 2 * PI, 41); b = np.linspace(.001, PI - .001, 21); e = 2 / round_; sg = lambda v: np.sign(v) * np.abs(v)**e
    k = np.sin(b)**e; P = np.stack([k[None] * sg(np.cos(a))[:, None], k[None] * sg(np.sin(a))[:, None], np.broadcast_to(sg(np.cos(b)), (41, 21))], -1) * np.array(size) / 2
    ct, st = math.cos(tilt), math.sin(tilt); P = np.stack([P[..., 0], P[..., 1] * ct - P[..., 2] * st, P[..., 1] * st + P[..., 2] * ct], -1); c1, s1 = math.cos(turn), math.sin(turn)
    P = np.stack([P[..., 0] * c1 - P[..., 1] * s1, P[..., 0] * s1 + P[..., 1] * c1, P[..., 2]], -1) + np.array(c); m.add(P, paint, share, None, True); return m


def crusted(base, dark, growth='#b8627a', amount=.5):
    """Old wood, stone or metal, with a coat of coralline algae and sponge."""
    B, D, G, Y = hexc(base), hexc(dark), hexc(growth), hexc('#c9a24a')
    def f(p, a, b):
        n = fbm(p, 7, 2)[..., None]; c = B * (.7 + .6 * fbm(p * np.array([1, .2, 1]), 40, 5)[..., None]); c = mix(c, D, sstep(.45, .7, n[..., 0])); c = mix(c, G, sstep(.55, .66, fbm(p, 11, 8)) * amount); return mix(c, Y, sstep(.62, .7, fbm(p, 14, 21)) * amount)
    return f


@thing('wreck-wood', 'y')
def _():
    """An invented sailing ship. The planks have gone from its upper half, so light and fish pass through the ribs."""
    m = Model(); wood = crusted('#7a6248', '#3d3226'); L = lambda t: .5 - t; beam = lambda t: .125 * math.sin(PI * min(1, max(0, .06 + t * .97)))**.55; keel = lambda t: .03 * (2 * t - 1)**2 + .09 * max(0, (.12 - t) / .12)**2
    m.tube([(0, .53, .2), (0, .49, .08), (0, .4, .015), (0, 0, 0), (0, -.42, .02), (0, -.47, .06), (0, -.5, .19)], [(0, .01), (.2, .014), (.9, .014), (1, .01)], wood, nv=90, share=.08)
    top = lambda t: .17 + .05 * (2 * t - 1)**2
    def rib(t, sg, k): w = beam(t); y = L(t); z0 = keel(t); a = k * PI / 2; return np.array([sg * w * math.sin(a)**.75, y, z0 + (top(t) - z0) * (1 - math.cos(a))])
    g = np.random.default_rng(12)
    for i in range(19):
        t = .06 + i * .05
        for sg in (1, -1):
            cut = 1 if g.random() > .3 else g.uniform(.62, .9)
            if i in (10, 11) and sg == 1: cut = .45
            m.tube([rib(t, sg, k) for k in np.linspace(.02, cut, 9)], [(0, .0085), (1, .0065)], wood, nu=8, nv=26, share=.012)
    # Planking on the lower hull, with a wide gap on one side to swim through.
    T = np.linspace(.045, .965, 80)
    for sg in (1, -1):
        for j in range(9):
            k0, k1 = .04 + j * .072, .04 + (j + .93) * .072; TT = T if not (sg == 1 and j > 3) else None
            for part in ([T] if TT is not None else [np.linspace(.045, .5, 40), np.linspace(.66, .965, 30)]):
                out = np.stack([[rib(t, sg, k) * np.array([1.04, 1, 1]) - np.array([0, 0, .004]) for t in part] for k in (k0, k1)]); inn = np.stack([[rib(t, sg, k) for t in part] for k in (k1, k0)]); m.add(np.concatenate([out, inn, out[:1]], 0), wood, .03)
    for i in (2, 5, 8, 13, 16): t = .06 + i * .05; w = beam(t); m.tube([(-w, L(t), top(t) - .035), (0, L(t), top(t) - .03), (w, L(t), top(t) - .035)], [(0, .008), (1, .008)], wood, nu=8, nv=10, share=.015)
    for j in range(7): slab(m, (-.09 + .03 * j, .3 + .01 * (j % 2), .165), (.026, .26, .006), wood, .015)
    m.tube([(0, -.05, .01), (.01, -.05, .24)], [(0, .015), (1, .012)], wood, share=.03); m.tube([(.05, .1, .15), (.3, .32, .02), (.44, .44, .0)], [(0, .013), (1, .007)], wood, share=.05)
    m.tube([(0, .5, .19), (0, .64, .27)], [(0, .011), (1, .004)], wood, share=.02); slab(m, (0, -.51, .1), (.012, .03, .16), wood, .03)
    return m.build('wreck-wood', 'warts', 30, 1.6, rough=.95)


@thing('wreck-steel', 'y')
def _():
    """An invented small steamship. The deck is open from end to end."""
    m = Model(); rust = crusted('#8a4a2c', '#4a2a1e', '#9a5f8a', .55); T = np.linspace(0, 1, 90); K = np.linspace(-1, 1, 44)
    beam = lambda t: .1 * np.clip(np.sin(PI * np.clip(.04 + t * .9, 0, 1)), 0, 1)**.42 * (1 - .15 * t)
    def hull(off):
        P = np.zeros((44, 90, 3))
        for a, k in enumerate(K): w = beam(T) - off; prof = np.sign(k) * np.minimum(1, abs(k) * 1.7)**.8; hgt = .11 * max(0, (abs(k) - .45) / .55) ** .9; P[a] = np.stack([prof * w, .5 - T, hgt * (1 + .35 * (1 - T)**3) + .02 * (1 - T)**8 + off], -1)
        return P
    A, B = hull(0), hull(.004); m.add(np.concatenate([A, B[::-1], A[:1]], 0), rust, 1.0)
    for y in (.36, -.02, -.3): w = float(beam(.5 - y)); slab(m, (0, y, .098), (w * 1.9, .1 if y > 0 else .05, .006), rust, .06)
    # The wheelhouse has no doors or glass left, so there is a way through on every side.
    for x in (-.055, .055):
        for y in (.09, .19): m.tube([(x, y, .1), (x, y, .19)], .006 if False else [(0, .006), (1, .006)], rust, nu=8, nv=8, share=.012)
        slab(m, (x, .14, .118), (.006, .1, .04), rust, .025)
    slab(m, (0, .14, .192), (.135, .13, .007), rust, .06); slab(m, (0, .09, .118), (.11, .006, .04), rust, .02)
    m.tube([(0, -.02, .1), (.004, -.025, .215)], [(0, .024), (.9, .023), (1, .026)], rust, nu=26, share=.06); m.tube([(0, .33, .1), (.002, .335, .27)], [(0, .008), (1, .004)], rust, share=.03); m.tube([(0, .33, .125), (.1, .2, .13)], [(0, .005), (1, .003)], rust, share=.02)
    m.tube([(-.03, -.17, .03), (-.03, -.05, .03)], [(0, .03), (.03, .044), (.97, .044), (1, .03)], rust, nu=30, share=.08)
    for i in range(4): t = i * PI / 2 + .4; m.foil(lambda a, t=t: np.array([math.cos(t) * .004, -.515 - a * .012, .028 + math.sin(t) * .004]), [math.cos(t), 0, math.sin(t)], [(0, .03), (.5, .036), (1, .03)], [(0, 0), (1, .006)], rust, thick=.003, share=.015)
    for sg in (1, -1): m.tube([(sg * .1, .3 - .0, .125), (sg * .102, 0, .118), (sg * .085, -.38, .115)], [(0, .003), (1, .003)], rust, nu=6, nv=50, share=.02)
    return m.build('wreck-steel', 'warts', 40, 1.4, rough=.85)


@thing('anchor')
def _():
    m = Model(); r = crusted('#5f4a3c', '#33271f'); m.tube([(0, 0, .06), (0, 0, .95)], [(0, .045), (1, .028)], r, share=.2); m.tube([(-.36, 0, .32), (-.3, 0, .16), (-.12, 0, .04), (0, 0, .02), (.12, 0, .04), (.3, 0, .16), (.36, 0, .32)], [(0, .02), (.5, .05), (1, .02)], r, nv=60, share=.3)
    for sg in (1, -1): slab(m, (sg * .32, 0, .29), (.13, .11, .02), r, .05, tilt=0)
    m.tube([(0, -.34, .84), (0, .34, .84)], [(0, .02), (.5, .035), (1, .02)], r, share=.1); m.tube([(math.cos(t) * .07, 0, 1 + math.sin(t) * .07) for t in np.linspace(0, 2 * PI, 14)], [(0, .013), (1, .013)], r, share=.05); return m.build('anchor', 'warts', 30, 1.3, rough=.9)


@thing('ship-bell')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 60); z = np.linspace(0, 1, 50); r = curve_(z, [(0, .5), (.06, .46), (.2, .37), (.6, .3), (.85, .25), (.95, .15), (1, .001)]); P = np.stack([np.cos(a)[:, None] * r, np.sin(a)[:, None] * r, np.broadcast_to(z * .9, (60, 50))], -1); br = lambda p, u, v: mix(mix(np.broadcast_to(hexc('#a8843a'), p.shape), hexc('#4f8f7a'), sstep(.42, .62, fbm(p, 6))), hexc('#6b5222'), 1 - sstep(.008, .02, np.abs(p[..., 2] - .24)))
    m.add(P, br, 1.0, None, True); m.tube([(0, 0, .2), (0, 0, .0)], [(0, .02), (.7, .03), (1, .06)], br); m.tube([(-.08, 0, .88), (-.06, 0, 1.0), (.06, 0, 1.0), (.08, 0, .88)], [(0, .025), (1, .025)], br); return m.build('ship-bell', 'skin', 40, .8, rough=.45)


def curve_(z, t): return np.interp(z, [q[0] for q in t], [q[1] for q in t])


@thing('amphora')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 64); z = np.linspace(0, 1, 90); from lib import curve
    r = curve([(0, .03), (.06, .05), (.2, .15), (.45, .24), (.6, .235), (.72, .13), (.78, .07), (.93, .065), (.97, .09), (1, .085)], z); clay = lambda p, u, v: mix(mix(np.broadcast_to(hexc('#b8764a'), p.shape), hexc('#d9b48a'), sstep(.45, .7, fbm(p, 6))), hexc('#8a5a7a'), sstep(.62, .7, fbm(p, 9, 4)) * .6)
    m.add(np.stack([np.cos(a)[:, None] * r, np.sin(a)[:, None] * r, np.broadcast_to(z, (64, 90))], -1), clay, 1.0, None, True)
    for sg in (1, -1): m.tube([(sg * .065, 0, .92), (sg * .17, 0, .9), (sg * .2, 0, .78), (sg * .17, 0, .67)], [(0, .02), (1, .024)], clay, share=.1)
    return m.build('amphora', 'skin', 50, .9, rough=.85)


stone = crusted('#c4b9a0', '#8d8470', '#a86a80', .4)


@thing('column')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 193); z = np.linspace(0, 1, 60); r = (.105 - .016 * z)[None] * (1 - .07 * np.abs(np.cos(a * 10))[:, None]**.7); zz = np.broadcast_to(.06 + z * .84, (193, 60)); m.add(np.stack([np.cos(a)[:, None] * r, np.sin(a)[:, None] * r, zz], -1), stone, 1.0, None, True)
    slab(m, (0, 0, .025), (.3, .3, .05), stone, .1); m.tube([(0, 0, .045), (0, 0, .075)], [(0, .125), (.5, .135), (1, .115)], stone, nu=40, share=.08); m.tube([(0, 0, .89), (0, 0, .945)], [(0, .1), (1, .145)], stone, nu=40, share=.08); slab(m, (0, 0, .965), (.31, .31, .05), stone, .1); return m.build('column', 'warts', 30, 1.0, rough=.92)


@thing('column-broken', 'x')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 145)
    for i, (x, y, L, t) in enumerate([(-.28, 0, .3, .05), (.05, .03, .28, -.12), (.34, -.05, .24, .3)]):
        z = np.linspace(-.5, .5, 26); r = (.1 * (1 - .07 * np.abs(np.cos(a * 10))**.7))[:, None] * np.where(np.abs(z) > .49, .02, 1)[None]; X = np.broadcast_to(z * L, (145, 26)); Y = np.cos(a)[:, None] * r; Z = np.sin(a)[:, None] * r + .1
        m.add(np.stack([x + X * math.cos(t) - Y * math.sin(t), y + X * math.sin(t) + Y * math.cos(t), Z], -1), stone, 1.0 if i == 0 else .4, None, True)
    return m.build('column-broken', 'warts', 30, 1.0, rough=.92)


@thing('harbour-wall', 'x')
def _():
    m = Model(); g = np.random.default_rng(8)
    for row in range(4):
        n = 6
        for i in range(n):
            if row == 3 and i in (1, 2, 5): continue
            w = 1 / n; slab(m, (-.5 + w * (i + .5 + .5 * (row % 2) * (i < n - 1)), g.uniform(-.008, .008), .045 + row * .085), (w * .96, .16 - row * .012, .08), stone, .06, turn=g.uniform(-.03, .03))
    return m.build('harbour-wall', 'warts', 30, 1.2, rough=.95)


@thing('arch', 'x')
def _():
    m = Model()
    for sg in (1, -1):
        for k in range(4): slab(m, (sg * .38, 0, .09 + k * .15), (.2, .24, .145), stone, .06, turn=.02 * (k % 3 - 1))
    for i in range(9):
        t = PI * (i + .5) / 9; c = np.array([math.cos(t) * .38, 0, .62 + math.sin(t) * .38]); a = np.array([.185, .23, .128]); e = 2 / 9; u = np.linspace(0, 2 * PI, 37); b = np.linspace(.001, PI - .001, 19); sg = lambda v: np.sign(v) * np.abs(v)**e
        Q = np.stack([np.sin(b)[None]**e * sg(np.cos(u))[:, None], np.sin(b)[None]**e * sg(np.sin(u))[:, None], np.broadcast_to(sg(np.cos(b)), (37, 19))], -1) * a / 2; ct, st = math.cos(t), math.sin(t); m.add(np.stack([Q[..., 0] * ct - Q[..., 2] * st, Q[..., 1], Q[..., 0] * st + Q[..., 2] * ct], -1) + c, stone, .06, None, True)
    return m.build('arch', 'warts', 30, 1.2, rough=.95)


@thing('station', 'y')
def _():
    """An underwater house on legs. Divers come in through the moon pool in its floor."""
    m = Model(); paint_ = crusted('#e8c23a', '#c9962a', '#a86a80', .18); steel = crusted('#7d8a8f', '#525c60', '#a86a80', .3); white = crusted('#dfe5e6', '#b4bec0', '#a86a80', .15)
    m.tube([(0, .47, .3), (0, -.47, .3)], [(0, .05), (.02, .11), (.05, .135), (.95, .135), (.98, .11), (1, .05)], paint_, nu=64, nv=110, share=1.0)
    for y in (.4, .16, -.16, -.4): m.tube([(math.cos(t) * .138, y, .3 + math.sin(t) * .138) for t in np.linspace(0, 2 * PI, 40)], [(0, .008), (1, .008)], steel, nu=8, nv=80, share=.03)
    glass = lambda p, u, v: mix(np.broadcast_to(hexc('#ffe9a8'), p.shape), hexc('#ffd05a'), v); lit = lambda p, u, v: np.broadcast_to(hexc('#ffcf70') * .9, p.shape)
    for sg in (1, -1):
        for y in (.28, 0, -.28): m.ball((sg * .118, y, .325), (.028, .055, .055), glass, nu=26, nv=16, share=.02, glow=lit); m.tube([(sg * .13, y + math.cos(t) * .058, .33 + math.sin(t) * .058) for t in np.linspace(0, 2 * PI, 24)], [(0, .008), (1, .008)], steel, nu=8, share=.02)
        for y in (.38, 0, -.38): m.tube([(sg * .09, y, .2), (sg * .15, y, .02)], [(0, .014), (1, .014)], steel, share=.02); slab(m, (sg * .15, y, .01), (.07, .07, .02), steel, .02)
        m.tube([(sg * .05, .4, .03), (sg * .05, -.4, .03)], [(0, .02), (.05, .03), (.95, .03), (1, .02)], white, nu=20, share=.04)
    m.ball((0, .47, .3), (.075, .03, .075), glass, nu=36, nv=20, share=.04, glow=lit); slab(m, (0, -.1, .17), (.15, .2, .05), steel, .04)
    for i in range(5): m.tube([(-.05, -.1, .02 + i * .032), (.05, -.1, .02 + i * .032)], [(0, .004), (1, .004)], steel, nu=6, nv=6, share=.006)
    for x in (-.05, .05): m.tube([(x, -.1, .0), (x, -.1, .17)], [(0, .005), (1, .005)], steel, nu=6, nv=8, share=.008)
    m.tube([(.04, .1, .43), (.05, .1, .6)], [(0, .008), (1, .006)], steel, share=.02); m.ball((.05, .1, .61), .016, white, share=.02); return m.build('station', 'skin', 30, .8, rough=.6)


@thing('whale-bones', 'y')
def _():
    """The skeleton of a large whale, lying on its belly on the seabed."""
    m = Model(); bone = lambda p, a, b: mix(np.broadcast_to(hexc('#e4dcc4'), p.shape), hexc('#a89c80'), sstep(.4, .7, fbm(p, 12)))
    y = lambda s: .22 - .7 * s
    for i in range(34): s = i / 33; r = .021 * (1 - .75 * s) + .003; c = (0, y(s), .085 - .06 * s**.8 + .02 * math.sin(PI * min(1, s * 1.5))); m.ball(c, (r, .0088, r), bone, nu=16, nv=10, share=.012); m.tube([c, (0, y(s) - .008, c[2] + r + .035 * (1 - s))], [(0, .0045), (1, .002)], bone, nu=6, nv=6, share=.004); [m.tube([c, (sg * (r + .03 * (1 - s)), y(s), c[2] + .004)], [(0, .004), (1, .002)], bone, nu=6, nv=6, share=.004) for sg in (1, -1)]
    for i in range(12):
        s = .01 + i * .032; w = .1 * math.sin(PI * (.2 + .65 * i / 11))**.7
        for sg in (1, -1): z = .1 - .02 * s; m.tube([(sg * .015, y(s), z), (sg * w * .8, y(s) - .008, z + .004), (sg * w * 1.12, y(s) - .02, z - .05), (sg * w * .95, y(s) - .03, .0)], [(0, .0055), (.5, .0065), (1, .004)], bone, nu=8, nv=26, share=.014)
    # Skull and the two great bones of the lower jaw.
    m.body([(0, .008), (.3, .012), (.62, .03), (.8, .07), (.93, .065), (1, .03)], [(0, .006), (.3, .012), (.62, .025), (.8, .045), (.93, .05), (1, .02)], [(0, .02), (.5, .06), (.8, .07), (1, .07)], lambda p, s, a: bone(p, s, a), nu=40, nv=60, share=.6); P = m.parts[-1]['P']; P[..., 1] = .37 + P[..., 1] * .27
    for sg in (1, -1): m.tube([(sg * .062, .25, .045), (sg * .1, .34, .02), (sg * .075, .45, .012), (sg * .012, .515, .012)], [(0, .011), (.5, .013), (1, .007)], bone, share=.08); m.tube([(sg * .075, .17, .05), (sg * .13, .1, .012), (sg * .14, .04, .006)], [(0, .012), (.5, .009), (1, .004)], bone, share=.04)
    return m.build('whale-bones', 'warts', 40, 1.0, rough=.9)


@thing('empty-shell', 'x')
def _():
    m = Model(); t = np.linspace(0, 1, 150); u = np.linspace(0, 2 * PI, 36); th = t * 2 * PI * 4.2; R = .3 * (1 - t)**1.15 + .004; z = .62 * t**.8; r = .24 * (1 - t)**1.1 + .004
    c = np.stack([np.cos(th) * R * .62, np.sin(th) * R * .62, z], -1); n = np.stack([np.cos(th), np.sin(th), 0 * th], -1); P = c[None] + np.cos(u)[:, None, None] * n[None] * r[None, :, None] + np.sin(u)[:, None, None] * np.array([0, 0, 1.0]) * r[None, :, None]
    m.add(P, lambda p, a, b: mix(mix(np.broadcast_to(hexc('#d9b48c'), p.shape), hexc('#8a5a3c'), sstep(.3, .5, np.abs(np.sin(b * 90 + a * 3)))), hexc('#f3e6d6'), 1 - sstep(.0, .05, b)), 1.0, None, True); return m.build('empty-shell', 'skin', 40, .7, rough=.4)


@thing('hoop')
def _():
    m = Model(); m.tube([(math.cos(t) * .45, 0, .5 + math.sin(t) * .45) for t in np.linspace(0, 2 * PI, 60)], [(0, .028), (1, .028)], lambda p, a, b: mix(np.broadcast_to(hexc('#ffb02e'), p.shape), hexc('#f7f3e6'), (np.sin(a * 2 * PI * 8) > .2) * 1.0), nu=16, nv=160, share=1); return m.build('hoop', 'skin', 20, .2, rough=.4)

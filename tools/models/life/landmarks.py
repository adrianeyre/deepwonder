"""Landmarks and homes of the tropical reef (#342) and the Antarctic Peninsula (#343): rock, coral, sand and ice in one skin of clay, with small separate pieces such as eggs and pebbles. In those that reach the surface, z = 0 is the water line."""
import math
import numpy as np
import lib
from lib import cells, curve, fbm, hexc, mix, noise, sstep
from sculpt import Clay, V, cone, finish, join, pick, push, scales, solid, tube
from sculpted import over
from life.reef_fish import maze, put, warp
from life.reef_corals import THING, dead, flat, near, turned

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='x'):
    def w(f): S[name] = lambda: f(name); UNIT[name] = unit; return f
    return w


def lump(part, c, r, g, rough=.25, nu=8, nv=5, u=0., v=0., turn=None):
    """A pebble, an egg or a shell: a small closed piece. u and v can hold one random number each for its colour."""
    a = np.linspace(0, 2 * PI, nu, endpoint=False); b = np.linspace(0, PI, nv + 1)[1:-1]; q = np.concatenate([[[0, 0, 1]]] + [np.stack([np.sin(x) * np.cos(a), np.sin(x) * np.sin(a), np.full(nu, np.cos(x))], 1) for x in b] + [[[0, 0, -1]]]); q = q * (1 + rough * (g.random((len(q), 1)) - .5)); q = q * np.array(r if hasattr(r, '__len__') else [r] * 3); t = g.uniform(0, 2 * PI) if turn is None else turn; q = q @ np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]]); m = len(b); n = len(q) - 1
    F = [(0, 1 + i, 1 + (i + 1) % nu) for i in range(nu)] + [(1 + j * nu + i, 1 + (j + 1) * nu + i, 1 + (j + 1) * nu + (i + 1) % nu, 1 + j * nu + (i + 1) % nu) for j in range(m - 1) for i in range(nu)] + [(n, 1 + (m - 1) * nu + (i + 1) % nu, 1 + (m - 1) * nu + i) for i in range(nu)]
    return solid('lump', part, q + np.array(c), F, u, v)


def hull(m, c, size, g, sides=9, k=.01, cut=False, lean=.25, top=None):
    """A block with flat broken sides. top: how far up its level top is, as a part of its height."""
    c = np.array(c, float); size = np.array(size, float); N = []
    for i in range(sides): a = 2 * PI * (i + g.uniform(-.3, .3)) / sides; z = g.uniform(-lean, lean); N.append((V(math.cos(a), math.sin(a), z), g.uniform(.84, 1.)))
    for i in range(3): N.append((V(g.normal(0, .3), g.normal(0, .3), 1 if i else -1), g.uniform(.85, 1)))
    if top is not None: N.append((V(0, 0, 1), top))
    def f(X, Y, Z):
        q = [(X - c[0]) / size[0], (Y - c[1]) / size[1], (Z - c[2]) / size[2]]; d = -9.
        for n, h in N: d = np.maximum(d, (q[0] * n[0] + q[1] * n[1] + q[2] * n[2] - h * np.linalg.norm(n)) / np.linalg.norm(n / size))
        return d
    m.put(f, c - size * 1.25, c + size * 1.25, k, cut)


# --- corals that grow on a rock --------------------------------------------------------------------------
class Garden:
    """Corals put on a rock in clay. It remembers where each one is, to paint it in its own colour."""
    def __init__(self, m, seed): self.m, self.g, self.P, self.R, self.K, self.T = m, np.random.default_rng(seed), [], [], [], []
    def mark(self, p, r, k): self.P.append(np.array(p, float)); self.R.append(r); self.K.append(k)
    def brain(self, c, r, k): self.m.ball(c, (r, r * .94, r * .8), .012); self.mark(c, r * 1.02, k)
    def table(self, c, r, k):
        self.mark(c, r * .3, k); self.T.append((*c, r)); g, c = self.g, np.array(c, float); self.m.limb([c - [0, 0, r * .5], c - [0, 0, .008]], [r * .16, r * .3], .02); lean = V(g.normal(0, .12), g.normal(0, .12), 0); n = 34; self.m.ball(c, (r * .86, r * .84, .02), .014)
        for i in range(n): q = math.sqrt((i + .5) / n); a = i * 2.4 + g.uniform(-.2, .2); e = c + turned(a) * r * q * g.uniform(.9, 1.08); e[2] += (e - c) @ lean; self.m.limb([c + (e - c) * .45, e, e + turned(a) * .006 + [0, 0, .016]], [.0125, .0105, .0062], .008)
        for a in np.linspace(0, 2 * PI, 12, endpoint=False):
            for q in (.35, .72, .97): self.mark(c + turned(a) * r * q * [1, .9, 1], r * .3, k)
    def unwrap(self, ob):
        """A table of coral has pieces of the texture of its own, or it would share them with the rock that it stands over."""
        def layer(p):
            out = np.zeros(len(p), int)
            for i, (x, y, z, r) in enumerate(self.T): out[(np.hypot(p[:, 0] - x, p[:, 1] - y) < r * 1.2) & (np.abs(p[:, 2] - z) < .012 + r * .25)] = i + 1
            return out
        lib.flatten(pick(ob), True, layer=layer)
    def bush(self, c, r, k, n=26, thick=.0085):
        g, c = self.g, np.array(c, float); self.m.ball(c, r * .42, .015); self.mark(c, r * .5, k)
        for i in range(n): z = 1 - (i + .5) / n * 1.15; a = i * 2.4 + g.uniform(-.2, .2); q = math.sqrt(max(0, 1 - z * z)); d = V(math.cos(a) * q, math.sin(a) * q, z); e = c + d * r * g.uniform(.8, 1.05); self.m.limb([c + d * r * .25, (c + e) / 2 + d * r * .1, e], [thick * 1.5, thick * 1.15, thick * .75], .006); self.mark(c + d * r * .7, r * .3, k)
    def soft(self, c, r, k, n=9):
        c = np.array(c, float)
        for i in range(n): a = i * 2.4; q = r * math.sqrt((i + .5) / n); e = c + turned(a) * q + [0, 0, r * .55 * (1 - .3 * i / n)]; self.m.limb([c - [0, 0, .01], e], [r * .2, r * .16], .015); self.mark(e, r * .3, k)
        self.mark(c, r * .4, k)
    def where(self, p):
        """Which coral each place is part of (-1 for the rock), and how far it is from the middle of that coral."""
        P, R, K = np.array(self.P, np.float32), np.array(self.R, np.float32), np.array(self.K); out = np.full(len(p), -1); best = np.full(len(p), 1., np.float32)
        for a in range(0, len(p), 20000): d = np.sqrt(((p[a:a + 20000, None].astype(np.float32) - P[None])**2).sum(-1)) / R; i = d.argmin(1); m = d[np.arange(len(d)), i]; out[a:a + 20000] = np.where(m < 1.12, K[i], -1); best[a:a + 20000] = m
        return out, best


KINDS = [('#6b5434', '#a98f5e', 'maze'), ('#64526a', '#9a86a0', 'cups'), ('#86643a', '#bb9c68', 'cups'), ('#55683f', '#8d9c68', 'maze'), ('#8f5560', '#c6959c', 'cups'), ('#938a66', '#c8c09c', 'soft'), ('#56707c', '#8fa6ae', 'cups'), ('#94592f', '#c58f5c', 'soft')]


def reef_rock(k, G, sun=1.):
    """The paint of old reef rock, pink with hard algae and brown with turf, and of the corals that stand on it."""
    p, n = k.p, k.n; c = mix(flat(p, '#8b7d68'), hexc('#5d5345'), fbm(p, 9, 2)); c = over(c, '#a8697c', .6 * sstep(.5, .64, fbm(warp(p, 9, .03), 8, 5))); c = over(c, '#7c8248', .5 * sstep(.5, .66, fbm(p, 12, 8)) * sstep(-.1, .5, n[:, 2])); c = over(c, '#d3c7ae', .5 * sstep(.6, .72, fbm(p, 24, 11))); c = over(c, '#c4632e', .7 * sstep(.6, .67, fbm(p, 13, 15)) * sstep(.2, -.4, n[:, 2])); c = over(c, '#6a3f78', .6 * sstep(.62, .68, fbm(p, 15, 19)) * sstep(.3, -.2, n[:, 2])); h = .004 * (fbm(p, 55, 3) - .5) - .003 * sstep(.35, .12, cells(p, 48, 4)) * fbm(p, 9, 33) + .006 * (fbm(p * [1, 1, 1.7], 24, 6, 3) - .5); w, far = G.where(p)
    for i, (a, b, kind) in enumerate(KINDS):
        on = (w == i) * sstep(1.12, 1.02, far)
        if not on.any(): continue
        cup = sstep(.36, .12, cells(p, 78 if kind == 'cups' else 52, 30 + i)); z = np.abs(np.sin((fbm(warp(p, 20, .012), 15, 40 + i, 2)) * 42)) if kind == 'maze' else cup; d = mix(flat(p, a), hexc(b), (1 - z * .75) if kind == 'maze' else .35 + .5 * cup); d = over(d, b, .35 * sstep(.2, .9, n[:, 2])); d = over(d, '#fbf3e2', .5 * (kind == 'cups') * sstep(.85, 1.05, far)); c = put(c, d, on); h = h * (1 - on) + on * (.003 * (1 - z) if kind == 'maze' else .0022 * cup)
    return c * (.82 + .24 * fbm(p, 4, 77))[:, None], h, .78 + 0 * far


def crag(body, seed, deep=.05): return push(body, lambda p, n, o: deep * (fbm(p, 4, seed, 3) - .5) + .45 * deep * (fbm(p * [1, 1, 2.2], 11, seed + 1, 3) - .5))


@life('coral-bommie')
def _(name):
    # A bommie: a tower of old reef rock that stands by itself on the sand, with ledges and holes, and every kind of coral crowded on its top and sides.
    m = Clay((-.52, -.5, -.02), (.52, .5, .86), .0052); g = np.random.default_rng(6); R = lambda z: .33 + .07 * math.sin(z * 11 + .6)
    for z in np.linspace(.0, .56, 7): r = R(z); m.ball((g.uniform(-.03, .03), g.uniform(-.03, .03), z), (r, r * .9, .12), .05)
    for i in range(26): a = i * 2.4; z = .02 + .58 * ((i * .618) % 1); r = R(z) * .93; m.ball(turned(a) * r * [1, .9, 1] + [0, 0, z], (g.uniform(.06, .12), g.uniform(.06, .12), g.uniform(.03, .06)), .025)
    for i in range(9): a = i * 2.05 + .3; z = .08 + .42 * ((i * .41) % 1); m.ball(turned(a) * R(z) * 1.0 * [1, .9, 1] + [0, 0, z], (.075, .075, g.uniform(.035, .055)), .03, cut=True)
    G = Garden(m, 9); top = lambda x, y: .66 - .55 * (x * x + y * y); G.brain((.1, -.06, .655), .105, 0); G.table((-.17, .05, .735), .17, 1); G.bush((.14, .17, .67), .115, 2, 34); G.bush((-.03, -.22, .63), .105, 4, 30); G.soft((-.2, -.17, .6), .085, 5); G.brain((.25, .03, .575), .075, 3); G.brain((-.03, .2, .64), .06, 6); G.table((.31, -.16, .505), .115, 2); G.bush((-.29, .2, .55), .08, 6, 24)
    taken = []
    for i in range(400):  # scattered by chance, and never two in one place
        a = g.uniform(0, 2 * PI); z = g.uniform(.05, .6); at = turned(a) * R(z) + [0, 0, z]
        if len(taken) > 74 or any(np.linalg.norm(at - o) < .082 for o in taken): continue
        taken.append(at); i = len(taken); q = turned(a) * (R(z) + .035) * [1, .9, 1] + [0, 0, z]; kind = i % 4; k = int(g.integers(0, len(KINDS)))
        if kind == 0: G.brain(q - turned(a) * .02, g.uniform(.04, .08), (0, 3)[i % 8 // 4])
        elif kind == 1: G.table(q + turned(a) * .04, g.uniform(.07, .11), (1, 2, 2, 6)[i % 16 // 4])
        elif kind == 2: G.bush(q, g.uniform(.05, .08), (2, 4, 6, 2)[i % 16 // 4], 20, .0068)
        else: G.soft(q, .055, (5, 7)[i % 2], 7)
    body = m.mesh(name); push(body, lambda p, n, o: (G.where(p)[0] < 0) * (.05 * (fbm(p, 5, 3, 3) - .5) + .035 * (fbm(p * [1, 1, 1.6], 15, 4, 4) - .5)))
    def paint(k): c, h, r = reef_rock(k, G); return over(c, '#d9ceb2', .7 * sstep(.05, .0, k.p[:, 2] + .03 * (fbm(k.p, 9, 91) - .5))), h, r
    return finish(name, body, paint, .7, .7, G.unwrap)


@life('reef-cave')
def _(name):
    # A cave in the side of the reef: a low wide mouth in old coral rock, dark inside, with a sandy floor, sponges and soft corals that hang from its roof, and hard corals above in the light.
    m = Clay((-.52, -.36, -.02), (.52, .36, .56), .0052); g = np.random.default_rng(12); S_ = []
    for i in range(20): a = i * 2.4; q = math.sqrt((i + .5) / 20); m.ball((math.cos(a) * q * .33, math.sin(a) * q * .2, .14 + .1 * (1 - q)), (g.uniform(.13, .19), g.uniform(.1, .15), g.uniform(.15, .22)), .04)
    m.ball((0, 0, 0), (.47, .31, .1), .06); m.ball((-.02, -.16, .1), (.225, .33, .145), .03, cut=True); m.ball((.14, -.12, .085), (.14, .24, .1), .03, cut=True); m.ball((-.05, .3, .17), (.075, .2, .06), .03, cut=True); m.ball((0, -.12, -.012), (.34, .3, .05), .02)
    G = Garden(m, 3); up = lambda x, y: .37 - .5 * x * x - .9 * y * y
    for i, (x, y, kind, r, k) in enumerate(((-.2, -.02, 't', .13, 1), (.05, .04, 'b', .085, 0), (.2, .02, 'u', .1, 2), (-.05, -.14, 'u', .075, 4), (-.33, -.06, 'b', .06, 3), (.33, -.05, 't', .09, 6), (-.1, .15, 's', .07, 5), (.13, -.13, 's', .055, 7), (.17, .17, 't', .1, 2), (-.3, .13, 'u', .07, 6), (.4, .06, 'b', .05, 0))):
        q = (x, y, up(x, y) + (.065 if kind == 't' else .02)); dict(t=G.table, b=G.brain, u=G.bush, s=G.soft)[kind](q, r, k)
    for i in range(22):
        a = i * 2.4 + 1; x, y = math.cos(a) * (.16 + .26 * ((i * .618) % 1)), .02 + math.sin(a) * (.08 + .2 * ((i * .37) % 1)); z = up(x, y); k = i % 4
        if z < .12 or (y < -.12 and z < .3): continue
        (G.table if k == 0 else G.bush if k == 1 else G.brain if k == 2 else G.soft)((x, y, z + (.045 if k == 0 else .012)), g.uniform(.035, .065), ((2, 1), (4, 2), (0, 3), (5, 7))[k][i % 8 // 4])
    for i in range(15):  # soft corals and sponges on the edge of the roof
        x = -.22 + .44 * (i + .5) / 15; z = .245 - 1.5 * (x + .02)**2 + g.uniform(-.005, .01); q = V(x, -.2 + g.uniform(-.02, .05), z); L = g.uniform(.025, .065); m.limb([q + [0, 0, .035], q - [0, 0, L * .4], q - [g.uniform(-.01, .01), .004, L]], [.012, .0085, .0075], .01); [G.mark(q - [0, 0, L * t], .019, (4, 7, 5, 1)[i % 4]) for t in (0, .4, .8)]
    body = m.mesh(name); inside = lambda p: sstep(1.12, .9, np.sqrt(((p[:, 0] + .0) / .27)**2 + ((p[:, 1] + .1) / .33)**2 + ((p[:, 2] - .1) / .17)**2)); push(body, lambda p, n, o: (G.where(p)[0] < 0) * (1 - .5 * inside(p)) * (.05 * (fbm(p, 5, 3, 3) - .5) + .036 * (fbm(p * [1, 1, 1.6], 14, 4, 3) - .5)))
    def paint(k):
        p, n = k.p, k.n; c, h, r = reef_rock(k, G); dark = inside(p) * sstep(-.3, .1, p[:, 1] + .1); roof = inside(p) * sstep(.1, -.3, n[:, 2]); c = over(c, '#b6432a', .5 * roof * sstep(.5, .6, fbm(p, 15, 61))); c = over(c, '#d8a13c', .5 * roof * sstep(.56, .64, fbm(p, 17, 67))); sand = sstep(.5, .85, n[:, 2]) * sstep(.07, .055, p[:, 2] + .02 * (fbm(p, 9, 81) - .5)); c = over(c, '#d6caab', .9 * sand); return c * (1 - .8 * dark)[:, None], h * (1 - .7 * sand) + .0016 * sand * np.sin(p[:, 1] * 150 + 4 * fbm(p, 7, 3)), r
    return finish(name, body, paint, .75, .75, G.unwrap)


# --- sand -------------------------------------------------------------------------------------------------
@life('turtle-nest')
def _(name):
    # The top of a sand island. A green turtle has crawled up, leaving a wide track with a mark for each flipper, dug a pit, laid about a hundred round white eggs, and gone back to the sea. The eggs are left open to show them.
    H, D = .085, -.235; g = np.random.default_rng(3); sh = lambda X, Y: np.hypot(X, Y * 1.06) * (1 + .05 * np.sin(np.arctan2(Y, X) * 3 + 1)); m = Clay((-.52, -.5, D), (.52, .5, .13), .0038)
    Z_ = [(0, H), (.12, H * .96), (.22, .045), (.3, .006), (.36, -.04), (.44, -.14), (.5, D), (.6, D - .1)]; top = lambda X, Y: np.interp(sh(X, Y), *zip(*Z_)).astype(np.float32); m.put(lambda X, Y, Z: np.maximum(Z - top(X, Y), D - Z) * .75, (-.5, -.5, D), (.5, .5, .1), .004)
    nest = V(.02, .03, 0); z0 = float(top(nest[0], nest[1])); m.ball(nest + [0, 0, z0 + .005], (.075, .09, .027), .02, cut=True); m.ball(nest + [-.005, .02, z0 - .02], (.0215, .0215, .034), .008, cut=True); [m.ball(nest + turned(a) * [.088, .1, 0] + [0, 0, float(top(*(nest + turned(a) * [.088, .1, 0])[:2])) - .004], (.03, .03, .0165), .018) for a in np.linspace(.4, 5.2, 11)]
    body = m.mesh(name, 1); tr = [np.array([(x, y) for x, y in q]) for q in ([(-.3, -.38), (-.2, -.24), (-.11, -.12), (-.03, -.05)], [(.05, -.06), (.1, -.16), (.13, -.28), (.17, -.4)])]
    def track(p):
        d, t, sd = np.full(len(p), 9.), np.zeros(len(p)), np.zeros(len(p))
        for q in tr:
            k = np.linspace(0, 1, 60); C = np.stack([curve(list(zip(np.linspace(0, 1, 4), q[:, i])), k) for i in (0, 1)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); e = np.hypot(p[:, None, 0] - C[None, :, 0], p[:, None, 1] - C[None, :, 1]) if len(p) < 30000 else None
            i = e.argmin(1) if e is not None else np.concatenate([np.hypot(a[:, None, 0] - C[None, :, 0], a[:, None, 1] - C[None, :, 1]).argmin(1) for a in np.array_split(p, len(p) // 30000 + 1)]); v = p[:, :2] - C[i]; w = np.hypot(*v.T); on = w < d; d[on] = w[on]; s = v[:, 0] * T[i, 1] - v[:, 1] * T[i, 0]; sd[on] = s[on]; t[on] = (i / 59 + ((v * T[i]).sum(1)) / .4)[on]
        return d, t, sd
    def marks(p):
        d, t, s = track(p); a = np.abs(s); dry = sstep(-.03, .0, p[:, 2]); row = np.cos(t * 2 * PI * 17 - a * 60); return dry * (-.0035 * sstep(.045, .038, d) + .0045 * sstep(.046, .04, d) * sstep(.018, .026, a) * sstep(.1, .8, row) - .002 * sstep(.004, .0015, a) * (d < .04) + .003 * np.exp(-((a - .05) / .006)**2) * (d < .07))
    push(body, lambda p, n, o: marks(p) * sstep(.2, .6, n[:, 2]) + .006 * (fbm(p, 9, 2) - .5)); bits = [body]
    for i in range(46): a = i * 2.4; q = math.sqrt((i % 23 + .5) / 23) * .0155; bits.append(lump(6, nest + [math.cos(a) * q - .005, math.sin(a) * q + .02, z0 - .034 + .0062 * (i // 23) + .003 * (1 - q / .0155)], .0036, g, .04, 8, 6))
    for i in range(70): a = g.uniform(0, 2 * PI); r = g.uniform(.24, .33); x, y = math.cos(a) * r, math.sin(a) * r; w = g.random(); bits.append(lump(7, (x, y, float(top(x, y)) + .001), (g.uniform(.003, .008), g.uniform(.002, .004), .0022), g, .5, 6, 4, w, 0))
    for cx, cy, n_ in ((-.05, .15, 26), (.12, .09, 20), (.1, .17, 15), (-.12, .07, 14)):  # beach plants
        for i in range(n_): a = i * 2.4; q = .036 * math.sqrt((i + .5) / n_); x, y = cx + math.cos(a) * q, cy + math.sin(a) * q; z = float(top(x, y)) - .002; d = turned(a) * .014 * (.4 + q / .036) + [0, 0, .022]; bits.append(cone(8, (x, y, z), V(x, y, z) + d, .0042, .3, bend=turned(a) * .008, nu=5, nv=5))
    def paint(k):
        p, n = k.p, k.n; z = p[:, 2]; c = mix(flat(p, '#efe3c6'), hexc('#dccba4'), fbm(p, 9, 2)); m_ = marks(p); c = over(c, '#c5b189', .55 * sstep(.0005, -.003, m_)); wet = sstep(.02, .0, z + .012 * (fbm(p, 6, 8) - .5)); c = over(c, '#b9a680', .7 * wet * sstep(-.03, 0, z)); c = over(c, '#8a7a55', .6 * np.exp(-((z - .022 - .01 * (fbm(p, 7, 5) - .5)) / .003)**2) * sstep(.4, .6, fbm(p, 20, 6))); c = over(c, '#d9cfae', .7 * sstep(-.02, -.08, z)); pit = sstep(.1, .05, np.hypot(p[:, 0] - nest[0], p[:, 1] - nest[1])) * sstep(z0 + .01, z0 - .012, z); c = over(c, '#c9b48a', .7 * pit); c = put(c, mix(flat(p, '#fbf6ea'), hexc('#e9ddc8'), fbm(p, 120, 2)), k.of(6)); shell = np.where((k.u < .4)[:, None], hexc('#f6ecdc'), np.where((k.u < .7)[:, None], hexc('#d9a48a'), hexc('#a89c86'))); c = put(c, shell, k.of(7)); c = put(c, mix(flat(p, '#4e7a35'), hexc('#a5bf62'), k.u), k.of(8))
        rip = sstep(-.03, -.07, z) * .0011 * np.sin(z * 330 + 11 * fbm(p, 5, 3)) * sstep(.35, .6, fbm(p, 5, 9)); return c, (.0012 * (fbm(p, 110, 3) - .5) * 2 + rip) * (k.part < 5), .88 - .35 * wet * sstep(-.05, 0, z)
    return finish(name, join(bits), paint, .9, .6, thin=(7,), thinner=(6, 8), detail=lambda p: .7 * (np.hypot(p[:, 0] - nest[0], p[:, 1] - nest[1]) < .13))


@life('octopus-den')
def _(name):
    # A hole under a stone. The octopus that lives there has pulled stones and shells round the door, and thrown out the empty shells of what it ate.
    m = Clay((-.52, -.5, -.03), (.52, .5, .42), .0055); g = np.random.default_rng(5); hull(m, (.02, .16, .16), (.34, .27, .2), g, 8, .03); hull(m, (-.22, .2, .1), (.2, .2, .14), g, 7, .03); m.ball((.24, .1, .06), (.16, .18, .11), .04); m.ball((0, 0, -.01), (.47, .44, .03), .03); m.ball((.0, -.08, .045), (.105, .2, .07), .02, cut=True); body = m.mesh(name); push(body, lambda p, n, o: (.09 * (fbm(p, 5, 3, 3) - .5) + .04 * (fbm(p * [1, 1, 1.7], 14, 4, 4) - .5)) * sstep(.03, .07, p[:, 2]) + .006 * (fbm(p, 9, 7) - .5)); bits = [body]
    for i in range(20): a = -PI + PI * (i + .5) / 20 + g.normal(0, .05); r = g.uniform(.125, .19); bits.append(lump(6, (math.cos(a) * r, -.09 + math.sin(a) * r * .8, .03 + g.uniform(0, .012)), (g.uniform(.022, .04), g.uniform(.018, .03), g.uniform(.016, .026)), g, .35, 9, 6, g.random(), 0))
    for i in range(30):  # halves of clams, open side up or down
        a = g.uniform(-PI * .95, -PI * .05); r = g.uniform(.17, .42); c = V(math.cos(a) * r, -.06 + math.sin(a) * r * .8, .028); R = g.uniform(.02, .038); t = g.uniform(0, 2 * PI); up = i % 2; A, B = 14, 5; co = [c + V(0, 0, R * .4 * (0 if up else 1))]; F = []; u = [0.]
        for j in range(1, B):
            for q in range(A): w = 2 * PI * q / A; s = j / (B - 1); rr = R * s * (1 + .05 * math.cos(w * 7)) * (.82 if math.sin(w) < -.5 else 1); co.append(c + V(math.cos(w + t) * rr, math.sin(w + t) * rr * .85, R * .4 * (s * s if up else 1 - s * s))); u.append(s)
        n = len(co); F = [(0, 1 + q, 1 + (q + 1) % A) for q in range(A)] + [(1 + (j - 1) * A + q, 1 + j * A + q, 1 + j * A + (q + 1) % A, 1 + (j - 1) * A + (q + 1) % A) for j in range(1, B - 1) for q in range(A)]; co = np.array(co); F2 = [tuple(v + n for v in f[::-1]) for f in F] + [(1 + (B - 2) * A + q, n + 1 + (B - 2) * A + q, n + 1 + (B - 2) * A + (q + 1) % A, 1 + (B - 2) * A + (q + 1) % A) for q in range(A)]
        bits.append(solid('shell', 7, np.concatenate([co, co - [0, 0, .003]]), F + F2, np.tile(u, 2), g.random()))
    for i in range(7): a = g.uniform(-2.6, -.5); r = g.uniform(.2, .36); c = V(math.cos(a) * r, -.05 + math.sin(a) * r * .8, .034); d = turned(g.uniform(0, 6.3)); bits.append(tube(8, [c, c + d * .03 + [0, 0, .004], c + d * .055 + V(-d[1], d[0], 0) * .012], [.0085, .007, .002], 6, 8))
    def paint(k):
        p, n = k.p, k.n; c = mix(flat(p, '#80735f'), hexc('#4f463b'), fbm(p, 9, 2)); c = over(c, '#a0667a', .6 * sstep(.52, .64, fbm(p, 8, 5))); c = over(c, '#7f8648', .55 * sstep(.5, .66, fbm(p, 12, 8)) * sstep(0, .6, n[:, 2])); c = over(c, '#cbbfa4', .5 * sstep(.62, .72, fbm(p, 26, 11))); sand = sstep(.055, .035, p[:, 2] + .03 * (fbm(p, 12, 3) - .5)) * sstep(.2, .6, n[:, 2]); c = over(c, '#dacdae', .95 * sand); hole = sstep(1.15, .85, np.sqrt((p[:, 0] / .11)**2 + ((p[:, 1] + .03) / .2)**2 + ((p[:, 2] - .05) / .08)**2)) * sstep(-.12, .0, p[:, 1]); c = c * (1 - .85 * hole)[:, None]
        c = put(c, mix(mix(flat(p, '#8d8069'), hexc('#5d5347'), k.u), hexc('#a5707f'), .5 * sstep(.5, .6, fbm(p, 14, 5))), k.of(6)); ring = .5 + .5 * np.cos(k.u * 40); c = put(c, mix(np.where((k.v < .5)[:, None], hexc('#e9dcc6'), hexc('#c98f72')), hexc('#f8f1e4'), .6 * ring), k.of(7)); c = put(c, mix(flat(p, '#b4502c'), hexc('#e6a06a'), fbm(p, 60, 3)), k.of(8)); return c, .003 * (fbm(p, 60, 3) - .5) * (k.part < 6.5), .8 + 0 * k.u
    return finish(name, join(bits), paint, .8, .75, levels=THING, thin=(8,), thinner=(7,))


@life('volcano-sponge', 'z')
def _(name):
    # Anoxycalyx joubini: a glass sponge as tall as a person, shaped like a barrel or a volcano, with thick pale walls, a smooth wide mouth and a deep hollow.
    m = Clay((-.47, -.46, -.02), (.47, .46, 1.02), .0064); W = [(0, .2), (.06, .27), (.2, .36), (.4, .405), (.6, .385), (.78, .325), (.92, .262), (1, .238)]; I = [(0, .0), (.2, .0), (.26, .12), (.5, .215), (.75, .215), (.92, .19), (1.05, .2)]
    def f(X, Y, Z): a = np.arctan2(Y, X); z = np.clip(Z, 0, 1); r = np.hypot(X - .02 * np.sin(z * 4), Y * 1.04); w = np.interp(z, *zip(*W)) * (1 + .035 * np.sin(3 * a + 1) * z + .022 * np.sin(7 * a + 5 * z)); return np.maximum(np.maximum(r - w, np.interp(z, *zip(*I)) - r), np.maximum(Z - .985 - .015 * np.sin(2 * a + 1), -Z)) * .9
    m.put(f, (-.46, -.45, 0), (.46, .45, 1.01), .03); body = m.mesh(name, 4); push(body, lambda p, n, o: .03 * (fbm(p * [1, 1, .55], 6, 3, 3) - .5) + .014 * sstep(.35, .1, cells(p * [1, 1, .7], 15, 4)) * sstep(.95, .8, p[:, 2]) * (np.hypot(p[:, 0], p[:, 1]) > .23))
    def paint(k):
        p, n = k.p, k.n; r = np.hypot(p[:, 0], p[:, 1]); c = mix(flat(p, '#e9dfc4'), hexc('#cdbd95'), fbm(p * [1, 1, .5], 8, 2)); c = over(c, '#a99565', .5 * sstep(.5, .7, fbm(p, 15, 6)) * sstep(.9, .3, p[:, 2])); hole = sstep(.0, -.35, (n[:, :2] * p[:, :2]).sum(1) / np.maximum(r, .05)) * (r < .27); c = over(c, '#8f7d55', .55 * hole); c = over(c, '#f6efda', .7 * sstep(.95, .985, p[:, 2])); pore = sstep(.3, .14, cells(p, 62, 9)); c = over(c, '#8f7f58', .45 * pore * (1 - hole)); tuft = sstep(.55, .8, fbm(p * [1, 1, .3], 60, 12)); c = over(c, '#fffbea', .4 * tuft); return dead(c, p, .07, .6), .004 * (fbm(p, 42, 3) - .5) - .0022 * pore, .88 + 0 * r
    return finish(name, body, paint, .9, .65, levels=THING)


def towers(p, size, tall, seed):
    """Ice broken into upright blocks: 0 in the cracks between them, and up to 1 on those that stand out most."""
    e, own = scales(p * [1, 1, tall] + .25 * size * np.stack([fbm(p, 1 / size, seed + i) for i in (1, 2, 3)], 1), size, seed, .9); return sstep(0, .3, e) * (.45 + .55 * own)


# --- ice --------------------------------------------------------------------------------------------------
def ice(k, blue=.5, water=0., layers=0., dirt=0.):
    """White above the water line, with blue in its cracks and hollows, and blue-green and smooth below it."""
    p, n = k.p, k.n; c = mix(flat(p, '#f5f9fb'), hexc('#cfe3ec'), sstep(.35, .7, fbm(p, 7, 2))); wall = sstep(.55, .2, n[:, 2]); c = over(c, '#8ec7df', blue * wall * sstep(.45, .7, fbm(p * [1, 1, 2.5], 6, 5))); e, own = scales(p * [1, 1, .38] + .012 * np.stack([fbm(p, 14, i) for i in (31, 32, 33)], 1), .085, 11, .9); crack = sstep(.05, .0, e) * sstep(.45, .62, fbm(p, 5, 13)); c = over(c, '#dcebf1', .55 * wall * (own > .6)); c = over(c, '#4f9fc4', .5 * blue * wall * crack)
    if layers: band = fbm(p * [.25, .25, 1], layers, 17, 3); c = over(c, '#9fcbdc', .55 * wall * sstep(.5, .62, band)); c = over(c, '#ffffff', .5 * wall * sstep(.5, .36, band))
    if dirt: c = over(c, '#6d6459', dirt * sstep(.55, .7, fbm(p * [1, 1, .5], 9, 23)))
    z = p[:, 2] - water; below = sstep(.004, -.006, z + .008 * (fbm(p, 20, 4) - .5)); deep = mix(flat(p, '#a7dde6'), hexc('#3f8fab'), sstep(0, -.3, z)); deep = over(deep, '#dff4f5', .4 * sstep(.52, .7, fbm(p, 16, 9))); c = put(c, deep, below); cup = cells(p, 22, 15); return c, .003 * (fbm(p, 40, 3) - .5) * (1 - below) + .006 * below * sstep(0, .5, cup) - .002 * crack * (1 - below), (.5 + .2 * fbm(p, 9, 3)) * (1 - below) + .22 * below


@life('ice-cave')
def _(name):
    # An iceberg with a cave that waves have melted into it at the water line. Light comes through the ice, so the inside is deep blue.
    m = Clay((-.52, -.4, -.34), (.52, .4, .4), .0052); g = np.random.default_rng(2); hull(m, (-.06, .03, .0), (.4, .31, .34), g, 9, .02, lean=.22); hull(m, (.26, .0, -.04), (.25, .27, .26), g, 8, .03, lean=.3); hull(m, (-.3, .0, -.1), (.2, .25, .2), g, 7, .03, lean=.3); hull(m, (.02, .1, .22), (.2, .16, .16), g, 7, .02, lean=.35)
    m.ball((-.05, -.24, .005), (.2, .34, .15), .03, cut=True); m.ball((.09, -.2, -.01), (.13, .25, .1), .03, cut=True); m.ball((-.17, -.24, -.02), (.1, .18, .08), .03, cut=True)
    for i in range(15): x = -.24 + .4 * (i + .5) / 15; q = V(x, -.235 + g.uniform(-.015, .03), .155 - 3.2 * (x + .05)**2 + .005); L = g.uniform(.03, .075); m.limb([q + [0, 0, .05], q - [0, 0, L]], [.012, .0035], .008)
    body = m.mesh(name, 1); inside = lambda p: sstep(1.14, .95, np.sqrt(((p[:, 0] + .03) / .225)**2 + ((p[:, 1] + .2) / .33)**2 + (p[:, 2] / .165)**2)); push(body, lambda p, n, o: .03 * (fbm(p, 5, 3, 3) - .5) + .011 * (cells(p, 11 + 0, 4) - .4) * (inside(p) + .35) - .016 * np.exp(-((p[:, 2] - .006) / .014)**2) * (1 - inside(p)))
    def paint(k): p = k.p; c, h, r = ice(k, .6); w = inside(p); deep = sstep(-.35, .08, p[:, 1]); c = over(c, '#3ba2cf', .75 * w); c = over(c, '#0f5f92', .75 * w * deep); c = over(c, '#bfeaf5', .45 * w * sstep(.45, .6, fbm(p * [1, 1, 3], 9, 31))); return c, h + .004 * w * cells(p, 16, 8), r * (1 - .5 * w)
    return finish(name, body, paint, .4, .35)


@life('tabular-iceberg')
def _(name):
    # A flat iceberg that broke off an ice shelf: a level top of snow, cliffs as tall as a building with the snow of every year as a layer, cracks, and a groove that waves have cut at the water line.
    m = Clay((-.52, -.3, -.06), (.52, .3, .17), .0042); g = np.random.default_rng(21); E = [(-.5, -.1), (-.43, -.2), (-.2, -.235), (.02, -.215), (.16, -.25), (.38, -.2), (.5, -.06), (.47, .11), (.3, .2), (.05, .235), (-.2, .2), (-.4, .17)]; E = np.array(E)
    def f(X, Y, Z):
        d = np.full(np.broadcast_shapes(X.shape, Y.shape), -9., np.float32); w = .012 * noise(np.stack(np.broadcast_arrays(X, Y, 0 * X), -1).reshape(-1, 3), 26, 4).reshape(d.shape) + .03 * noise(np.stack(np.broadcast_arrays(X, Y, 0 * X), -1).reshape(-1, 3), 7, 5).reshape(d.shape)
        for a, b in zip(E, np.roll(E, -1, 0)): t = b - a; n = V(t[1], -t[0]) / np.hypot(*t); d = np.maximum(d, (X - a[0]) * n[0] + (Y - a[1]) * n[1])
        return np.maximum(np.maximum(d + w + .03 * np.clip(-.01 - Z, 0, .05), Z - .128 - .006 * X - .008 * w / .03), -.055 - Z)
    m.put(f, (-.51, -.28, -.056), (.51, .27, .15), .004)
    for x, y, a, L in ((-.27, -.2, 1.2, .14), (.1, -.22, 1.75, .17), (.33, -.19, 1.3, .1), (.42, .0, 2.9, .12), (-.44, .0, .2, .13)): d = turned(a); m.limb([V(x, y, .16) - d * .05, V(x, y, .15) + d * L], [.0075, .002], .004, (1, 1, 1), cut=True); m.limb([V(x, y, .02) - d * .03, V(x, y, .14) + d * .012], [.003, .009], .005, cut=True)
    for x in (-.33, -.08, .22): m.ball((x, -.232 + .02 * (x > .1) * -1, .0), (.03, .03, .022), .008, cut=True)
    body = m.mesh(name, 1); push(body, lambda p, n, o: sstep(.6, .3, n[:, 2]) * (.03 * (towers(p, .085, .22, 5) - .5) * sstep(-.01, .02, p[:, 2]) + .018 * (fbm(p * [1, 1, .25], 24, 3, 3) - .5) + .007 * (fbm(p * [.2, .2, 1], 60, 6, 2) - .5) - .01 * np.exp(-((p[:, 2] - .003) / .006)**2)) + .003 * (fbm(p, 8, 9) - .5))
    return finish(name, body, lambda k: ice(k, .55, 0., 55.), .5, .5)


@life('glacier-front')
def _(name):
    # The end of a glacier in the sea: a cliff of blue and white ice, broken into towers by deep cracks, with the river of ice rising behind it between dark rocks with snow on them.
    m = Clay((-.52, -.1, -.03), (.52, .36, .3), .0044); g = np.random.default_rng(31); front = lambda X: -.05 + .03 * np.sin(X * 7 + 1) + .016 * np.sin(X * 19); N2 = lambda X, Y, s, q: noise(np.stack(np.broadcast_arrays(X, Y, 0 * X), -1).reshape(-1, 3), s, q).reshape(np.broadcast_shapes(X.shape, Y.shape))
    def f(X, Y, Z): back = np.clip(Y - front(X), 0, 1); top = .085 + .33 * back**1.15 + .02 * N2(X, Y, 20, 2) * np.exp(-back * 5) - .05 * np.abs(X)**2; cr = .035 * np.clip(np.cos(back * 2 * PI / .038 + 9 * N2(X, Y, 6, 7)), .2, 1) * np.exp(-back * 6) * N2(X, Y, 14, 9); return np.maximum(np.maximum(front(X) - Y, Z - top + cr), np.maximum(Y - .33, -.028 - Z)) * .7
    m.put(f, (-.5, -.1, -.028), (.5, .33, .29), .003)
    for i in range(40): x = -.4 + .8 * (i + g.uniform(.2, .8)) / 40; h = g.uniform(.05, .15); w = g.uniform(.01, .02); hull(m, (x, float(front(x)) + g.uniform(-.014, .03), h * .5), (w, g.uniform(.012, .026), h * .62), g, 6, .003, lean=.12)
    for i in range(33): x = -.39 + .78 * (i + g.uniform(.1, .9)) / 33; m.limb([V(x, float(front(x)) - .012, -.02), V(x + g.uniform(-.006, .006), float(front(x)) + .012, .13)], [.0018, .0055], .003, cut=True)
    for sg in (1, -1):
        for i in range(7): hull(m, (sg * (.46 - .012 * i), .025 + .046 * i, .0 + .024 * i), (.07, .07, .05 + .03 * i), g, 7, .012, lean=.5)
    body = m.mesh(name, 1); rocky = lambda p: sstep(-.015, .015, np.abs(p[:, 0]) - .378 + .25 * np.clip(p[:, 1], 0, .3) * .35 + .03 * (fbm(p, 12, 5) - .5)); push(body, lambda p, n, o: (.018 * (fbm(p * [1, 1, .4], 22, 3, 3) - .5) + .034 * (towers(p, .055, .2, 5) - .5) * sstep(.7, .3, n[:, 2])) * (1 - rocky(p)) + rocky(p) * (.035 * (fbm(p, 12, 8, 4) - .5)))
    def paint(k): p, n = k.p, k.n; c, h, r = ice(k, .8, 0., 30., .25); rk = rocky(p); st = mix(flat(p, '#4c4744'), hexc('#2e2b2b'), fbm(p * [1, 1, 2], 20, 3)); st = over(st, '#6f5f52', .5 * sstep(.5, .65, fbm(p, 14, 6))); st = over(st, '#f3f7fa', .95 * sstep(.45, .72, n[:, 2] + .5 * (fbm(p, 16, 9) - .5)) * sstep(.01, .03, p[:, 2])); return put(c, st, rk), h * (1 - rk) + .006 * rk * (fbm(p, 60, 4) - .5), r * (1 - rk) + .85 * rk
    return finish(name, body, paint, .6, .55)


@life('brinicle', 'z')
def _(name):
    # A brinicle: very cold, salty water drains from sea ice and freezes the sea round it, so a hollow tube of ice grows down from a pan of ice towards the seabed. It is pale and half clear, and its sides are smooth, twisted folds.
    m = Clay((-.3, -.27, -.9), (.3, .27, .1), .0058); g = np.random.default_rng(14); hull(m, (0, 0, .03), (.28, .25, .055), g, 8, .01, lean=.25); tubes = []
    for x, y, L, r in ((.0, .0, .88, .034), (.12, .07, .5, .024), (-.12, -.05, .36, .021), (-.06, .11, .2, .016)):
        t = np.linspace(0, 1, 12); P = np.stack([x + .022 * np.sin(t * 7 + x * 30) * t, y + .02 * np.sin(t * 9 + 2 + x * 20) * t, .0 - t * L], 1); R = r * (1.55 - 1.1 * t**.7) * (1 + .12 * np.sin(t * 23 + x * 9)); R[-1] = r * .45; m.limb(P, R, .025); tubes.append((P, R))
    for i in range(60): a = i * 2.4; q = .23 * math.sqrt((i + .5) / 60); m.limb([V(math.cos(a) * q, math.sin(a) * q, .0), V(math.cos(a) * q * 1.05, math.sin(a) * q * 1.05, -.02 - g.uniform(.01, .045))], [.014, .003], .006)
    P, R = tubes[0]; m.ball(P[-1] - [0, 0, .004], (.008, .008, .03), .006, cut=True); body = m.mesh(name, 1); low = lambda p: sstep(-.02, -.07, p[:, 2])
    def folds(p):  # the ice runs down the tube in twisted, see-through folds
        c = np.stack([np.interp(-p[:, 2], -P[:, 2], P[:, i]) for i in (0, 1)], 1); a = np.arctan2(p[:, 1] - c[:, 1], p[:, 0] - c[:, 0]); return .5 + .5 * np.sin(3 * a + p[:, 2] * 15 + 2.5 * fbm(p, 7, 9))
    push(body, lambda p, n, o: .009 * low(p) * (folds(p) - .5) + .005 * (1 - low(p)) * (cells(p, 30, 3) - .4) + .006 * (fbm(p, 14, 5) - .5))
    def paint(k): p, n = k.p, k.n; c = mix(flat(p, '#dff1f6'), hexc('#8fc4d8'), sstep(.35, .7, fbm(p * [1, 1, .5], 12, 2))); c = over(c, '#4f97b8', .5 * sstep(.5, .7, fbm(p, 7, 7)) * sstep(-.02, .0, p[:, 2])); c = over(c, '#ffffff', .6 * sstep(.35, .1, cells(p, 34, 3))); c = over(c, '#f8fbfc', .9 * sstep(.045, .06, p[:, 2])); return c, .004 * sstep(.3, .7, cells(p, 46, 8)), .25 + .3 * fbm(p, 12, 4)
    return finish(name, body, paint, .3, .35, levels=THING)


@life('penguin-pebble-nest')
def _(name):
    # A rocky islet with a sloping top where brush-tailed penguins nest. Each nest is a ring of small stones, which the penguins carry and steal one by one, with two pale eggs. Droppings stain the rock pink and white round each one.
    TOP, LOW = .12, -.76; m = Clay((-.52, -.5, LOW), (.52, .5, .2), .0064); g = np.random.default_rng(17)
    hull(m, (0, 0, -.3), (.335, .31, .45), g, 11, .02, lean=.12, top=.9); hull(m, (0, 0, -.52), (.42, .4, .26), g, 10, .05, lean=.3)
    for i in range(13): a = i * 2.4; q = g.uniform(.2, .32); h = g.uniform(.16, .34); hull(m, (math.cos(a) * q, math.sin(a) * q * .95, LOW + h + .02), (g.uniform(.12, .2), g.uniform(.12, .18), h), g, 7, .03, lean=.35)
    m.put(lambda X, Y, Z: (.055 + .32 * Y - Z + .03 * np.sin(X * 9 + 1) * .3) * .9 + 0 * X, (-.5, -.5, -.14), (.5, .5, .2), .012, True)  # its top slopes down to the water on one side, so the nests can be seen from there
    hull(m, (-.16, .17, TOP), (.12, .1, .07), g, 7, .02, lean=.4); body = m.mesh(name, 1); push(body, lambda p, n, o: (.05 * (fbm(p, 5, 3, 3) - .5) + .022 * (fbm(p * [1, 1, 2], 14, 4, 3) - .5)) * np.where(p[:, 2] > .03, .55, 1)); from sculpt import coords
    C = coords(body.data); top = lambda x, y: float(C[np.hypot(C[:, 0] - x, C[:, 1] - y) < .012, 2].max()); nests = [(.075, .05), (-.11, .0), (.17, .17), (.0, -.05), (.0, .17), (.2, -.02)]; bits = [body]; R = .019
    for x, y in nests:
        z = top(x, y)
        for i in range(70): a = i * 2.4; q = R * (.62 + .5 * ((i * .618) % 1)) ; h = .006 * math.exp(-((q / R - .85) / .22)**2); px, py = x + math.cos(a) * q, y + math.sin(a) * q; bits.append(lump(6, (px, py, max(z - .004, top(px, py) - .002) + h * g.uniform(.3, 1.2)), (g.uniform(.0025, .0042), g.uniform(.002, .0032), g.uniform(.0016, .0024)), g, .4, 6, 4, g.random(), 0))
        for s in (1, -1): bits.append(lump(7, (x + s * .003, y + .001 * s, z + .0026), (.0025, .0032, .0025), g, .02, 9, 7))
    N = np.array(nests)
    def paint(k):
        p, n = k.p, k.n; z = p[:, 2]; c = mix(flat(p, '#6a625b'), hexc('#3f3a38'), fbm(p * [1, 1, 1.8], 9, 2)); c = over(c, '#8c7a69', .5 * sstep(.5, .66, fbm(p, 14, 6))); d = np.min(np.hypot(p[:, None, 0] - N[None, :, 0], p[:, None, 1] - N[None, :, 1]), 1); own = np.argmin(np.hypot(p[:, None, 0] - N[None, :, 0], p[:, None, 1] - N[None, :, 1]), 1); ray = fbm(np.stack([np.arctan2(p[:, 1] - N[own, 1], p[:, 0] - N[own, 0]) * .5, d * 2, own * 3.], 1), 10, 8); g_ = sstep(.09, .03, d + .05 * (ray - .5)) * sstep(.01, .03, z); c = over(c, '#c98f80', .75 * g_); c = over(c, '#f1e8de', .8 * sstep(.52, .62, ray) * sstep(.1, .045, d) * sstep(.01, .03, z)); c = over(c, '#d9782f', .6 * sstep(.6, .68, fbm(p, 20, 13)) * sstep(.02, .06, z) * (1 - g_)); c = over(c, '#f4f8fa', .9 * sstep(.64, .7, fbm(p, 6, 19)) * sstep(.5, .8, n[:, 2]) * sstep(.05, .07, z) * (1 - g_))
        c = over(c, '#3c4a2c', .6 * np.exp(-((z + .01) / .02)**2)); low = sstep(-.03, -.07, z); c = over(c, '#7a4b55', .5 * low * sstep(.5, .62, fbm(p, 9, 23))); c = over(c, '#5d4a26', .55 * low * sstep(.5, .6, fbm(p, 12, 27))); pb = mix(flat(p, '#8d857c'), hexc('#4b4643'), k.u); pb = over(pb, '#b79a8a', .7 * (k.u > .7)); c = put(c, pb, k.of(6)); c = put(c, mix(flat(p, '#f2f0e6'), hexc('#d6e0d6'), fbm(p, 90, 3)), k.of(7)); return c, .006 * (fbm(p, 45, 3, 4) - .5) * (k.part < 5), .85 - .3 * np.exp(-((z + .005) / .02)**2)
    return finish(name, join(bits), paint, .85, .7, thinner=(6, 7), detail=lambda p: np.minimum(.8 * (np.min(np.hypot(p[:, None, 0] - N[None, :, 0], p[:, None, 1] - N[None, :, 1]), 1) < .05) + .3 * (p[:, 2] > .03), 1) * (p[:, 2] > 0))

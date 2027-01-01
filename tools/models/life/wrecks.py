"""Models of issue #359. S maps each one to the function that makes it, and UNIT says which side is 1 long.

Everything here is built in metres, and `done` turns it, weathers it and scales it. Hulls are made of separate planks or plates
over ribs, so that a wreck can really be broken: `keep` says which planks are still there."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body
from life.parts import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- paint, with p in metres -----------------------------------------------------------------------------
def aged(colour, worn=None, much=.4, scale=1.2, fine=9., dark=.35, seed=0):
    """Old paint, metal or stone. worn: what shows through in patches. much: how much of it."""
    C, W = hexc(colour), hexc(worn or colour)
    def f(p, u, v):
        n = fbm(p, scale, 3 + seed) * .6 + fbm(p, scale * 5, 8 + seed, 3) * .4
        c = mix(np.broadcast_to(C, p.shape), W, sstep(.62 - much * .45, .7 - much * .45, n)) if worn else np.broadcast_to(C, p.shape)
        return c * (1 - dark / 2 + dark * fbm(p, fine, 5, 3) + dark * .7 * (fbm(p, scale * 2, 1, 2) - .5))[..., None]
    return f


def rust(paint=None, much=.75, seed=0, scale=1.2):
    """Rusted iron, with what is left of its paint."""
    A, B, D = hexc('#563526'), hexc('#7d4d2f'), hexc('#2c201b'); P = hexc(paint) * .8 + hexc('#4a3a2e') * .2 if paint else None
    def f(p, u, v):
        q = p * [1, 1, .45]; n = fbm(q, scale, 11 + seed); m = fbm(q, scale * 4, 4 + seed, 3); c = mix(np.broadcast_to(A, p.shape), B, sstep(.5, .72, m)); c = mix(c, D, sstep(.5, .7, n) * .75)
        if paint: c = mix(P * (.75 + .5 * m)[..., None], c, sstep(.72 - much * .6, .88 - much * .6, n * .3 + m * .3 + fbm(p, scale * 11, 16 + seed, 3) * .4))
        return c * (.75 + .5 * fbm(p, scale * 14, 6, 3))[..., None]
    return f


def timber(colour='#5a4636', r=None, dark=.4, along='v'):
    """One old plank or beam: long cracks, worn grey here and there. Each one has its own tone."""
    r = r or np.random.default_rng(1); C = hexc(colour) * (.82 + .36 * r.random()); k = r.random(3) * 90; G = C * .55 + hexc('#8d8676') * .4
    def f(p, u, v):
        a, b = (u, v) if along == 'v' else (v, u); q = np.stack([a * 26 + k[0], b * 5 + k[1], 0 * u + k[2]], -1); n = fbm(q, 1., 2, 3)
        c = mix(np.broadcast_to(C, p.shape), G, sstep(.45, .75, fbm(p, 1.5, 7)) * .7)
        return c * (1 - dark + dark * 1.7 * n)[..., None]
    return f


cracks = lambda k=30., along='v': (lambda p, u, v: fbm(np.stack([(u if along == 'v' else v) * k, (v if along == 'v' else u) * 7, 0 * u], -1), 1., 2, 3) * .8)
pits = lambda s=6.: (lambda p, u, v: fbm(p, s, 3, 3) * .8)
flat = lambda c: aged(c, dark=.15)


def mute(c, k=.38):
    """The colour that something has under water: less bright than in a flash photograph."""
    c = hexc(c); return (c * (1 - k) + (c @ [.3, .55, .15]) * k) * .86


# --- weathering and output ---------------------------------------------------------------------------------
def done(b, name, heel=0., pitch=0., film=(), silt=('#a99d80', .5), large=True, rough=.85, bump=.8, foot=None, bed=.6, k=1.):
    """Turns the model (heel to one side, pitch by the nose, in radians), grows a film of weed on it, lets silt settle on what faces up, and scales it.
    film: [(colour, how much, patches in a metre), ...]. foot: the height that the seabed comes to, below which it is stained."""
    R = turned(pitch, heel, 0); parts = b.hard.parts; allp = np.concatenate([(q['P'] @ R.T).reshape(-1, 3) for q in parts if not q.get('lies')]); lo, hi = allp.min(0), allp.max(0); L = {'x': hi[0] - lo[0], 'y': hi[1] - lo[1], 'z': hi[2] - lo[2]}[UNIT[name]]
    z0 = lo[2] if foot is None else foot
    place = lambda q: q['P'] + [0, 0, z0 - .06] if q.get('lies') else q['P'] @ R.T
    allp = np.concatenate([place(q).reshape(-1, 3) for q in parts]); lo, hi = allp.min(0), allp.max(0); L = {'x': hi[0] - lo[0], 'y': hi[1] - lo[1], 'z': hi[2] - lo[2]}[UNIT[name]]
    print('EXTENT', name, 'sink %.3f' % ((z0 - lo[2]) / L), 'wide %.2f long %.2f high %.2f; keel at %.2f' % (*(hi - lo), lo[2]), 'parts', len(parts), 'triangles', sum((q['P'].shape[0] - 1) * (q['P'].shape[1] - 1) * 2 for q in parts))
    sand = hexc(silt[0])
    for q in parts:
        P = place(q); du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(du, dv); up = np.abs(N[..., 2]) / (np.linalg.norm(N, axis=-1) + 1e-12)
        def paint(p, u, v, f=q['paint'], up=up, clean=q.get('clean', 0), lies=q.get('lies')):
            w = p * L; c = f(w if lies else w @ R, u, v); w = w * k; n, m = up.shape; a = up[np.clip(np.round(u * (n - 1)).astype(int), 0, n - 1), np.clip(np.round(v * (m - 1)).astype(int), 0, m - 1)]; on = 1 - clean
            for i, (h, much, s) in enumerate(film): e = fbm(w, s, 21 + i * 5) * .7 + fbm(w, s * 6, 31 + i, 3) * .3 + .1 * a; c = mix(c, mute(h) * (.7 + .6 * fbm(w, s * 9, 41 + i, 2))[..., None], sstep(.72 - much * .42, .82 - much * .42, e) * .85 * on)
            c = mix(c, sand * (.85 + .3 * fbm(w, 5, 51, 2))[..., None], sstep(.62, .95, a) * silt[1] * sstep(.25, .6, fbm(w, 1.1, 61)) * on)
            h = w[..., 2] / k - z0; return mix(c, sand * .8, (1 - sstep(0, bed, h + .5 * bed * (fbm(w, 1.4, 71) - .5))) * .55 * on) * (.72 + .28 * sstep(-.1, bed * 1.6, h))[..., None]
        q['paint'] = paint; q['P'] = P / L
        if q['bump']: q['bump'] = lambda p, u, v, f=q['bump']: f((p * L) @ R, u, v)
        else: q['bump'] = lambda p, u, v: fbm(p * L, 5, 3, 3) * .7
    return thing(b, name, large=large, rough=rough, bump=bump)


def lie(b, since):
    """The parts from number `since` on lie on the seabed beside the wreck, and do not lean with it. Their z is the height above the seabed."""
    for q in b.hard.parts[since:]: q['lies'] = True


def grow(b, n, kinds, seed=1, low=None, size=1., side=.35):
    """Living things that settle on a wreck. kinds: [(shape, colours, metres), ...]. low: only above this height. side: how many sit on upright sides."""
    r = np.random.default_rng(seed); src = [q for q in b.hard.parts if not q.get('lies')]; A = [np.linalg.norm(np.cross(np.diff(q['P'], axis=0)[:, :-1], np.diff(q['P'], axis=1)[:-1]), axis=-1) for q in src]; w = np.array([a.sum() for a in A]); w = w / w.sum(); got = 0
    for _ in range(n * 30):
        if got >= n: break
        i = r.choice(len(src), p=w); P = src[i]['P']; a = A[i].ravel(); k = r.choice(len(a), p=a / a.sum()); x, y = divmod(k, A[i].shape[1]); c = P[x:x + 2, y:y + 2].reshape(4, 3); c0 = (c * r.dirichlet([1, 1, 1, 1])[:, None]).sum(0); m = np.cross(c[1] - c[0], c[2] - c[0]); m = m / (np.linalg.norm(m) + 1e-12)
        if low is not None and c0[2] < low: continue
        if abs(m[2]) < .5 and r.random() > side: continue
        if m[2] < 0: m = -m
        shape, colours, s = kinds[r.integers(len(kinds))]; col = colours[r.integers(len(colours))]; s = s * size * (.6 + .8 * r.random()); got += 1; bud(b, shape, c0, m, s, col, r)
    return b


def bud(b, shape, c, m, s, col, r):
    h = b.hard; up = np.array([0, 0, 1.]); C = mute(col, .3); d = m * .5 + up * .7; d /= np.linalg.norm(d)
    tip = lambda p, u, v: C * (.7 + .5 * fbm(p, 7 / max(s, .05), 3, 2))[..., None]
    if shape == 'finger':  # dead man's fingers and soft corals
        for _ in range(3): q = d + (r.random(3) - .5) * .9; h.tube([c - m * s * .1, c + q * s * .5, c + q * s * (.8 + .3 * r.random())], [(0, s * .2), (.6, s * .19), (.9, s * .15), (1, .001)], tip, nu=6, nv=6)
    elif shape == 'anemone':
        T = np.array([.05]) ; W = C
        x = np.cross(d, [1, 0, 0.]); x /= np.linalg.norm(x); y = np.cross(d, x); a = np.linspace(0, 2 * PI, 11); k = [(s * .28, -.05 * s), (s * .16, s * .35), (s * .19, s * .6), (s * .46, s * .82), (s * .4, s * .95), (0, s * .8)]
        P = np.stack([c + d * z + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * (q * (1 + (.16 * (-1.)**np.arange(11) if j in (3, 4) else 0 * a)))[:, None] for j, (q, z) in enumerate(k)], 1); h.add(P, lambda p, u, v: W * (.6 + .45 * sstep(.3, .7, v) - .25 * sstep(.88, 1, v))[..., None], .02)
    elif shape == 'lump':  # sponges, stony corals, sea squirts
        h.ball(c + m * s * .1, [s * (.35 + .3 * r.random()), s * (.35 + .3 * r.random()), s * .28], lambda p, u, v: C * (.55 + .7 * np.minimum(cells(p, 5 / s, 3), 1))[..., None], nu=9, nv=7)
    elif shape == 'tube':  # tube sponges
        for _ in range(3): q = c + np.cross(m, r.random(3) - .5) * s * .5; b.hard.tube([q, q + d * s * .5, q + d * s * (.8 + .4 * r.random())], [(0, s * .1), (.9, s * .13), (1, s * .08)], tip, nu=7, nv=5)
    elif shape in ('weed', 'kelp'):  # leaves that hang in the water
        for _ in range(3 if shape == 'weed' else 4):
            t = np.linspace(0, 1, 6)[:, None]; q = d + (r.random(3) - .5) * 1.4; side = np.cross(q, r.random(3) - .5); side /= np.linalg.norm(side); sag = -.35 if shape == 'kelp' else .1
            mid = c + q * s * t + np.array([1, .4, 0]) * s * .25 * t**2 + up * sag * s * t**2; w = side * s * (.1 if shape == 'kelp' else .13) * np.sin(PI * np.clip(t * .85 + .12, 0, 1))**.7; h.add(np.stack([mid - w, mid + w * .1, mid + w]), tip, .02)
    elif shape == 'fan':
        x = np.cross(d, r.random(3) - .5); x /= np.linalg.norm(x); a = np.linspace(-1.1, 1.1, 9)[:, None]; k = np.linspace(.05, 1, 5)[None]; q = k * s * (1 + .12 * np.sin(a * 9)); P = c + (np.sin(a) * q)[..., None] * x + (np.cos(a) * q)[..., None] * d
        h.add(P, lambda p, u, v: C * (.45 + .75 * np.abs(np.sin(u * 40 + 3 * fbm(p, 6 / s, 1, 2))))[..., None], .02)
    elif shape == 'rusticle': b.hard.tube([c, c - up * s * .5 + m * .05 * s, c - up * s], [(0, s * .1), (.4, s * .07), (1, .002)], tip, nu=5, nv=5)


SCOTS = [('#6d4a44', .32, .9), ('#7e7f5c', .3, .6)]; TROPIC = [('#8a5a62', .4, 1.2), ('#6f7a4d', .42, .8), ('#b08a72', .2, 2.)]; COLD = [('#7d5f58', .3, .9), ('#8f917a', .25, .6)]; FRESH = [('#5f6b44', .42, .8), ('#7b7a5c', .3, 1.6)]


# --- hulls -------------------------------------------------------------------------------------------------
class Hull:
    """The shape of a ship. stations: (y, half width, height of the top edge, height of the keel, n), where n says how full it is: 1.4 a sharp V, 2 round, 4 a box.
    bow, stern: how far the stem and the sternpost lean out at the top. tumble: how much the sides lean in above the widest part."""
    def __init__(s, stations, bow=0., stern=0., tumble=0., over=.18):
        q = np.array(sorted(stations), float); s.q, s.y0, s.y1 = q, q[0, 0], q[-1, 0]; s.bow, s.stern, s.tumble, s.over = bow, stern, tumble, over

    def get(s, i, y): return curve(list(zip(s.q[:, 0], s.q[:, i])), np.atleast_1d(np.asarray(y, float)))
    def w(s, y): return float(s.get(1, y)[0])
    def top(s, y): return float(s.get(2, y)[0])
    def keel(s, y): return float(s.get(3, y)[0])

    def at(s, y, a, side=1, inset=0.):
        """Points of the skin. a: from the keel (0) to the top edge (1), by the length of the way up."""
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float)); out = np.zeros(y.shape + (3,)); t = np.linspace(0, PI / 2, 60)
        for v in np.unique(y):
            m = y == v; w, top, keel, n = [float(s.get(i, v)[0]) for i in (1, 2, 3, 4)]; w = max(w - inset, .01); keel += inset; x = w * np.sin(t)**(2 / n); g = 1 - np.cos(t)**(2 / n); x = x * (1 - s.tumble * np.clip((g - .45) / .55, 0, 1)**1.6); z = keel + (top - keel) * g
            k = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))]); k /= k[-1]; X, G = np.interp(a[m], k, x), np.interp(a[m], k, g); r = (v - s.y0) / (s.y1 - s.y0)
            lean = s.bow * sstep(1 - s.over, 1, r) * (G - .35) - s.stern * (1 - sstep(0, s.over, r)) * (G - .35); out[m] = np.stack([side * X, v + lean, keel + (top - keel) * G], -1)
        return out


def planks(b, H, rows, make, thick=.05, keep=None, cuts=4, a0=.0, a1=1., y0=None, y1=None, lap=0., seed=0, ny=8, ragged=.6, bump=None, gap=.0):
    """The skin of a hull, plank by plank. make(rng, a): the paint of one plank. keep(y, a, side): whether it is still there. lap: how far each overlaps the one below (clinker)."""
    r = np.random.default_rng(seed); y0, y1 = H.y0 if y0 is None else y0, H.y1 if y1 is None else y1; e = np.linspace(a0, a1, rows + 1)
    for side in (1, -1):
        for i in range(rows):
            cut = np.sort(np.concatenate([[y0, y1], y0 + (y1 - y0) * (np.arange(1, cuts) + (r.random(cuts - 1) - .5) * .5) / cuts]))
            for p, q in zip(cut, cut[1:]):
                paint = make(r, (e[i] + e[i + 1]) / 2)
                if keep:
                    ys = np.linspace(p, q, 13); on = np.array([keep(v, (e[i] + e[i + 1]) / 2, side) for v in ys])
                    if not on.any(): continue
                    if not on.all():  # keep the longest piece that is left, with a broken end
                        best = (0, 0); st = None
                        for j, k in enumerate(list(on) + [False]):
                            if k and st is None: st = j
                            if not k and st is not None:
                                if j - st > best[1] - best[0]: best = (st, j)
                                st = None
                        if best[1] - best[0] < 3: continue
                        p, q = ys[best[0]] + (r.random() - .5) * ragged, ys[best[1] - 1] + (r.random() - .5) * ragged; p, q = max(p, y0), min(q, y1)
                        if q - p < .2: continue
                n = max(4, int(math.ceil(ny * (q - p) * cuts / (y1 - y0)))) + 1; y = np.linspace(p, q, n); lo, hi = e[i] + gap, e[i + 1] - gap; d = (hi - lo) * .12; sg = side
                A = lambda a, inset: H.at(y, np.full(n, a), sg, inset)
                P = np.stack([A(lo, -lap), A(lo + d, -lap), A(hi - d, 0), A(hi, 0), A(hi, thick), A(lo, thick), A(lo, -lap)]); b.hard.add(P, inner(paint), .05, bump or cracks())


def inner(paint): return lambda p, u, v: paint(p, u, v) * (1 - .42 * sstep(.55, .62, u) * (1 - sstep(.95, 1, u)))[..., None]


def ribs(b, H, ys, paint, r=.09, inset=.1, reach=None, a0=.05, seed=5, n=10, nu=5):
    """The frames inside a hull. reach(y, side): how far up each one still stands."""
    g = np.random.default_rng(seed)
    for y in ys:
        for sg in (1, -1):
            top = (reach(y, sg) if reach else 1.) - .08 * g.random(); a = np.linspace(a0, max(top, a0 + .1), n); b.hard.tube(H.at(np.full(n, y), a, sg, inset + r), [(0, r), (1, r * .75)], paint(g) if paint.__code__.co_argcount < 3 else paint, nu=nu, nv=n)


def beam(b, a, e, w, h, paint, up=(0, 0, 1), bump=None):
    """A square timber from one point to another."""
    a, e = np.array(a, float), np.array(e, float); d = e - a; L = np.linalg.norm(d); d /= L; x = np.cross(d, up); x = x / np.linalg.norm(x) if np.linalg.norm(x) > .05 else np.array([1., 0, 0]); z = np.cross(x, d); k = [(-1, -.8), (-1, .8), (-.8, 1), (.8, 1), (1, .8), (1, -.8), (.8, -1), (-.8, -1), (-1, -.8)]
    ring = np.array([x * p * w / 2 + z * q * h / 2 for p, q in k]); P = np.stack([a + ring * 0, a + ring, a + d * L * .5 + ring, e + ring, e + ring * 0], 1); return grid(b, P, paint, bump or cracks())


def deckplanks(b, H, y0, y1, z, paint, wide=.3, keep=None, thick=.06, inset=.15, seed=3, segs=2):
    """A deck of planks that run from stern to bow. z(y): its height."""
    r = np.random.default_rng(seed); W = max(H.w(y) for y in np.linspace(y0, y1, 9)); n = int(W * 2 / wide)
    for i in range(n):
        x = (i + .5) * wide - n * wide / 2; ys = np.linspace(y0, y1, 24 * segs); on = np.array([abs(x) < half(H, y, z(y)) - inset and (keep is None or keep(x, y)) for y in ys]); st = None
        for j, k in enumerate(list(on) + [False]):
            if k and st is None: st = j
            if not k and st is not None:
                if j - st > 2:
                    p, q = ys[st] + r.random() * .3, ys[j - 1]; m = 6; y = np.linspace(p, q, m); zz = np.array([z(v) for v in y]) + .05 * (1 - (x / W)**2); w = wide * .47; c = np.stack([np.full(m, x), y, zz], -1)
                    grid(b, np.stack([c + [-w, 0, -thick], c + [-w, 0, 0], c + [w, 0, 0], c + [w, 0, -thick]]), paint(r), cracks())
                st = None


def half(H, y, z):
    """Half the width of a hull inside, at a height."""
    a = np.linspace(0, 1, 40); P = H.at(np.full(40, y), a); return float(np.interp(z, P[:, 2], P[:, 0]))


def stick(b, a, e, r, paint, r2=None, n=8): return rod(b, a, e, r, paint, r2, n=n, bump=cracks())


def disc(b, c, r, thick, paint, turn=(0, 0, 0), n=16, hole=0.):
    """A round plate or drum. It lies flat unless it is turned."""
    t = thick / 2; return lathe(b, c, [(hole, -t), (r * .97, -t), (r, -t * .8), (r, t * .8), (r * .97, t), (hole, t)] + ([(hole, -t)] if hole else []), paint, turn, n=n)


ACROSS, ALONG = (0, PI / 2, 0), (-PI / 2, 0, 0)  # turns for a lathe: its axis along x, and along y (towards the bow)


def wheel(b, c, r, wide, tyre, rim, spokes=10, hub=.18, solid=False, n=26, rings=.16, lean=0.):
    """A wheel with its axle along x."""
    T = (0, PI / 2 + lean, 0); ring(b, c, r * (1 - rings / 2), r * rings / 2, tyre, T, n=n, m=8) if not isinstance(solid, str) else disc(b, c, r, wide, tyre, T, n=n, hole=r * (1 - rings))
    if solid is True: disc(b, c, r * (1 - rings * .8), wide * .4, rim, T, n=n)
    else:
        for i in range(spokes): a = i * 2 * PI / spokes; e = np.array([0, math.cos(a), math.sin(a)]) * r * (1 - rings * .9); rod(b, np.array(c) + e * .12, np.array(c) + e, r * .035, rim, n=5)
    disc(b, c, r * hub, wide * 1.1, rim, T, n=12)


def anchor(b, c, s, paint, turn=(0, 0, 0)):
    R = turned(*turn); q = lambda *v: np.array(c) + R @ (np.array(v, float) * s); rod(b, q(0, 0, 0), q(0, 0, 1), s * .045, paint, n=7); ring(b, q(0, 0, 1.08), s * .09, s * .02, paint, (R and 0,) if False else (PI / 2, 0, 0), n=12, m=5); beam(b, q(-.4, 0, .88), q(.4, 0, .88), s * .07, s * .07, paint)
    b.hard.tube([q(0, -.42, .3), q(0, -.25, .06), q(0, 0, 0), q(0, .25, .06), q(0, .42, .3)], [(0, s * .02), (.5, s * .055), (1, s * .02)], paint, nu=7, nv=16)
    for sg in (1, -1): beam(b, q(0, sg * .36, .16), q(0, sg * .46, .34), s * .2, s * .03, paint, up=(1, 0, 0))


oak = lambda c='#54402f': (lambda r, a=0: timber(c, r))


# --- the ships ------------------------------------------------------------------------------------------------
@life('viking-longship')
def _():
    # A small longship like Skuldelev 5 (17.3 m by 2.5 m): seven overlapping strakes on each side, curved stems at both ends, ribs, and a mast that has come down.
    b = Body(); r = np.random.default_rng(4); H = Hull([(-8.0, .03, 1.75, .75, 1.5), (-7.2, .32, 1.45, .3, 1.5), (-5, .88, 1.18, .05, 1.7), (-2, 1.22, 1.06, 0, 1.9), (0, 1.27, 1.04, 0, 1.95), (2, 1.22, 1.07, 0, 1.9), (5, .88, 1.22, .05, 1.7), (7.2, .32, 1.52, .3, 1.5), (8.0, .03, 1.85, .75, 1.5)], bow=.35, stern=.35)
    keep = lambda y, a, s: a < (1.2 if s > 0 else 1.2) - max(0, 1 - abs(y - (2.6 if s > 0 else -3.2)) / 2.6) * (.95 if s > 0 else .6) and fbm(np.array([[y * .9, a * 2, s * 5.]]), 1., 3)[0] < .72
    planks(b, H, 7, oak('#5b4431'), thick=.05, keep=keep, cuts=4, lap=.045, seed=2, ny=9)
    gone = lambda y, s: 1.12 - max(0, 1 - abs(y - (2.6 if s > 0 else -3.2)) / 2.8) * .55
    ribs(b, H, np.arange(-6.4, 6.6, .85), oak('#4d3a2b'), r=.055, inset=.04, reach=lambda y, s: min(1., gone(y, s)), a0=.02, n=9)
    for sg in (1, -1):  # the stems sweep up into a high point
        b.hard.tube([(0, sg * 5.2, .02), (0, sg * 6.9, .16), (0, sg * 7.75, .7), (0, sg * 8.25, 1.6), (0, sg * 8.42, 2.35), (0, sg * 8.3, 2.95)][: 6 if sg > 0 else 5], [(0, .09), (.6, .1), (.9, .075), (1, .03)], timber('#4d3a2b', r), nu=8, nv=26, flat=2.); b.hard.parts[-1]['bump'] = cracks()
    ring(b, (0, 8.18, 2.93), .16, .05, timber('#4d3a2b', r), ACROSS, n=16, m=6, start=0, end=4.6)
    beam(b, (0, -7, .03), (0, 7, .03), .16, .2, timber('#46352a', r))
    for y in np.arange(-5.1, 5.6, .85):
        w = half(H, y, .72) - .03
        if abs(y - 2.6) < 1.5: beam(b, (-w, y, .7), (w * .2, y + .2, .25), .14, .07, timber('#5a4433', r)); continue
        beam(b, (-w, y, .72), (w, y, .72), .15, .08, timber('#5a4433', r))
    beam(b, (0, -1.4, .2), (0, 1.5, .2), .4, .3, timber('#48372a', r)); stick(b, (.15, .1, .5), (1.75, 7.0, 1.55), .11, timber('#6a5440', r), .07); stick(b, (-1.0, -4.6, 1.2), (1.2, -.4, 1.12), .07, timber('#6a5440', r), .05)
    for i in range(7): y = -4.5 + i * 1.4 + r.random() * .6; s = 1 if i % 2 else -1; stick(b, (s * .3, y, .8), (s * (2.1 + r.random() * .5), y + 1.8 + r.random(), .05), .03, timber('#6e5a45', r), .035, n=6); beam(b, (s * 2.3, y + 1.95, .06), (s * 2.65, y + 2.75, .06), .14, .03, timber('#6e5a45', r))
    for x, y, z, t in ((1.46, -3.0, .98, 1.15), (1.44, -2.0, .96, 1.2), (1.48, -1.0, .92, 1.3), (-1.75, 1.8, .12, .25), (1.95, 3.6, .1, -.2)):
        c = ['#6d4436', '#7a6a3f', '#4e4a3c'][int(y) % 3]; disc(b, (x, y, z), .44, .05, aged(c, '#5a4836', .5), (0, t, 0), n=18); b.hard.ball(np.array([x, y, z]) + turned(0, t, 0) @ [0, 0, .05], [.09, .09, .09], rust(), nu=9, nv=6)
    beam(b, (.98, -7.0, 1.5), (1.02, -6.9, -.1), .3, .07, timber('#5a4433', r), up=(1, 0, 0))  # the steering oar, on the right side
    n0 = len(b.hard.parts)
    for i in range(9): a = r.random() * PI; x, y = (1.6 + r.random() * .9) * (1 if i % 3 else -1), 2.6 + (r.random() - .5) * 5; d = np.array([math.cos(a) * .4, math.sin(a), 0]) * (.5 + r.random() * .8); beam(b, np.array([x, y, .06]) - d, np.array([x, y, .1]) + d, .22, .05, timber('#54402f', r))
    lie(b, n0)
    grow(b, 70, [('finger', ['#d8d4c6', '#c98a4e', '#e0dccf'], .3), ('weed', ['#6b3a37', '#7b4a3c'], .35), ('anemone', ['#d9cfc0', '#c78f62'], .26), ('lump', ['#b98d4f', '#8c6a62'], .3)], 7, low=.4)
    return done(b, 'viking-longship', heel=.16, film=SCOTS, silt=('#a59a80', .5), foot=.3)


@life('greek-trireme')
def _():
    # A trireme like the reconstruction Olympias (36.9 m by 5.5 m): a long, narrow hull, three rows of oars, an outrigger, painted eyes, a bronze ram and a curved stern.
    b = Body(); r = np.random.default_rng(6); H = Hull([(-16.2, .12, 3.5, 1.2, 1.7), (-14, .95, 2.9, .5, 1.8), (-10, 1.6, 2.65, .1, 2.1), (-4, 1.95, 2.55, 0, 2.3), (3, 1.95, 2.55, 0, 2.3), (9, 1.6, 2.65, .05, 2.1), (13, .95, 2.85, .1, 1.9), (15.6, .16, 3.3, .2, 1.7)], stern=.9, bow=-.5, over=.14)
    hole = lambda y, a, s: a < 1.1 - max(0, 1 - abs(y - (-3.5 if s > 0 else 5)) / 3.4) * .75 and fbm(np.array([[y * .5, a * 2, s * 5.]]), 1., 9)[0] < .74
    def skin(g, a): return timber('#7c6040' if a < .8 else '#6d3d2d', g)
    planks(b, H, 9, skin, thick=.07, keep=hole, cuts=5, a0=.04, seed=5, ny=8)
    ribs(b, H, np.arange(-13.5, 13.6, 1.35), oak('#5a4532'), r=.07, inset=.06, reach=lambda y, s: min(1, 1.15 - max(0, 1 - abs(y - (-3.5 if s > 0 else 5)) / 3.6) * .45), a0=.1, n=8)
    dark = flat('#15110d')
    for sg in (1, -1):  # the outrigger, with a row of openings above the two rows in the hull
        gap = lambda y: abs(y - (-3.5 if sg > 0 else 5)) < 2.6
        for z, h, w in ((2.32, .16, .75), (2.95, .12, .75)):
            for p, q in ((-11.5, -6.5), (-6.4, -1), (-.9, 2.3), (2.4, 7.4), (7.5, 11.5)):
                if gap((p + q) / 2): continue
                ys = np.linspace(p, q, 5)
                for u, v in zip(ys, ys[1:]): beam(b, (sg * (H.w(u) + w * .75), u, z), (sg * (H.w(v) + w * .75), v, z), .1, h, timber('#80593c', r))
        for i, y in enumerate(np.arange(-11.2, 11.3, .95)):
            if gap(y): continue
            x = H.w(y) + .56; beam(b, (sg * (H.w(y) - .1), y, 2.3), (sg * x, y, 2.3), .08, .1, timber('#6b5138', r)); beam(b, (sg * x, y, 2.3), (sg * x, y, 2.98), .07, .07, timber('#6b5138', r), up=(0, 1, 0))
        for i, y in enumerate(np.arange(-11, 11.2, .95)):
            for z, off in ((1.25, 0), (1.85, .45)):
                if not hole(y + off, .75, sg): continue
                x = half(H, y + off, z); T = (0, PI / 2, 0); disc(b, (sg * (x + .005), y + off, z), .11, .05, dark, T, n=8); ring(b, (sg * (x + .02), y + off, z), .12, .03, timber('#5a3a2b', r), T, n=9, m=4)
            if i % 4 != 3 and not gap(y) and r.random() < .62:
                L = 2.3 + r.random() * 1.3; e = np.array([sg * (H.w(y) + .6 + L * .85), y - .5 + r.random(), .25]); stick(b, (sg * (H.w(y) - .2), y, 2.45), e, .035, timber('#8c7353', r), .04, n=5)
                if r.random() < .6: beam(b, e, e + np.array([sg * .75, 0, -.14]), .2, .04, timber('#8c7353', r))
        # The eye on the bow
        y, z = 13.7, 2.15; x = half(H, y, z); out = np.array([1., .42, 0]); a = math.atan2(.42, 1) ; T = turned(0, sg * PI / 2, 0); Q = turned(0, 0, sg * a) @ T
        for k, (rad, c) in enumerate(((.42, '#b9b09a'), (.25, '#4a4f55'), (.13, '#1c1815'))):
            t = np.linspace(0, 2 * PI, 17); pt = np.stack([np.sin(t) * rad * .72, np.cos(t) * rad * (1.25 if k == 0 else 1), np.full(17, .05 + .025 * k)], -1) @ Q.T + [sg * x, y, z]; mid = np.array([[0, 0, .07 + .025 * k]]) @ Q.T + [sg * x, y, z]; rim = np.stack([np.sin(t) * rad * .72, np.cos(t) * rad * (1.25 if k == 0 else 1), np.full(17, -.12)], -1) @ Q.T + [sg * x, y, z]; b.hard.add(np.stack([rim, pt, np.broadcast_to(mid, (17, 3))], 1), aged(c, dark=.2), .05); b.hard.parts[-1]['clean'] = .3
    bronze = aged('#5f8a72', '#7a6a3c', .4)
    b.hard.tube([(0, 14.6, .55), (0, 15.8, .58), (0, 17.2, .62), (0, 18.3, .62)], [(0, .32), (.5, .3), (.9, .2), (1, .17)], bronze, nu=10, nv=12, flat=1.1)
    for z in (-.18, 0, .18): beam(b, (0, 16.6, .62 + z), (0, 18.45, .62 + z), .62, .09, bronze); b.hard.parts[-1]['clean'] = .5
    beam(b, (0, 18.25, .28), (0, 18.25, .98), .14, .2, bronze, up=(0, 1, 0)); b.hard.tube([(0, 15.2, .7), (0, 15.75, 1.8), (0, 15.6, 2.9), (0, 15.75, 3.7), (0, 16.2, 4.1)], [(0, .2), (.7, .16), (1, .07)], timber('#66503a', r), nu=8, nv=20)
    beam(b, (0, 15.6, 2.35), (0, 17.1, 2.45), .22, .24, bronze); beam(b, (0, -14, .3), (0, 15, .25), .24, .34, timber('#5a4532', r))
    for i, o in enumerate((-.16, 0, .16)):  # the stern sweeps up and forward like a fan
        b.hard.tube([(o * .4, -13.2, .5), (o * .6, -15.9, 1.25), (o, -17.5, 2.9), (o * 1.5, -17.3, 4.4), (o * 2.4, -16.1 + .2 * i, 5.0 - .12 * i), (o * 3.4, -15.1 + .25 * i, 4.7 - .25 * i)], [(0, .16), (.5, .13), (1, .045)], timber('#6d4b34', r), nu=7, nv=30)
    deckplanks(b, H, -13, 12.5, lambda y: 2.72, oak('#8a7150'), wide=.42, keep=lambda x, y: abs(x) > .25 and abs(x) < 1.3 and noise(np.array([[x * .7, y * .35, 2.]]), 1.)[0] < .6, seed=8, segs=2)
    for y in np.arange(-12.6, 12.8, 1.9): w = H.w(y) - .02; beam(b, (-w, y, 2.6), (w, y, 2.6), .12, .12, timber('#6b5138', r))
    stick(b, (.3, 3, 2.75), (-3.6, -8.5, 1.0), .17, timber('#7d6546', r), .1, n=9); stick(b, (-.9, 1.5, 2.95), (2.6, 9.2, 2.85), .1, timber('#7d6546', r), .06)
    for sg in (1, -1): stick(b, (sg * 1.1, -13.6, 3.3), (sg * 1.9, -14.6, .35), .07, timber('#7d6546', r)); beam(b, (sg * 1.75, -14.4, .9), (sg * 1.95, -14.65, .1), .45, .07, timber('#7d6546', r), up=(1, 0, 0))
    grow(b, 60, [('lump', ['#9a6f7c', '#a88f4f', '#8d5a3e'], .45), ('fan', ['#7d4f86', '#8f6d3f'], .6), ('weed', ['#6f7f45', '#8a7a45'], .4), ('tube', ['#9b6fa3', '#a9803d'], .5)], 3, low=.8)
    return done(b, 'greek-trireme', heel=-.07, film=[(c, m * .75, s) for c, m, s in TROPIC], silt=('#d6c9a6', .5), foot=.8)


def amphora(b, c, s, paint, turn, n=9):
    lathe(b, c, [(0, -.5 * s), (.035 * s, -.47 * s), (.05 * s, -.36 * s), (.14 * s, -.12 * s), (.16 * s, .08 * s), (.13 * s, .2 * s), (.05 * s, .27 * s), (.045 * s, .42 * s), (.065 * s, .45 * s), (.06 * s, .48 * s), (.03 * s, .44 * s)], paint, turn, n=n); R = turned(*turn)
    for sg in (1, -1): b.hard.tube([np.array(c) + R @ (np.array(q) * s) for q in ((sg * .045, 0, .4), (sg * .12, 0, .39), (sg * .13, 0, .3), (sg * .11, 0, .2))], [(0, .017 * s), (1, .015 * s)], paint, nu=4, nv=6)


@life('roman-merchant-ship')
def _():
    # The lower part of a broad Roman merchant ship, about 18 m by 6 m, open like a nest, with its load of amphorae and the curved sternpost.
    b = Body(); r = np.random.default_rng(12); H = Hull([(-8.4, .1, 2.9, 1.1, 1.7), (-7, 1.35, 2.35, .35, 1.9), (-4, 2.6, 1.95, .02, 2.4), (0, 3.0, 1.85, 0, 2.7), (4, 2.6, 1.95, .02, 2.4), (7, 1.35, 2.3, .35, 1.9), (8.4, .1, 2.8, 1.1, 1.7)], bow=.7, stern=.9)
    line = lambda y, s: (.96 if s > 0 else .8) - .3 * max(0, 1 - abs(y - (3.5 if s > 0 else -1.5)) / 3.5) - .22 * noise(np.array([[y * 1.1, s * 3., 1.]]), 1., 5)[0]
    planks(b, H, 9, oak('#6a5039'), thick=.09, keep=lambda y, a, s: a < line(y, s), cuts=4, seed=9, ny=9, a0=.04)
    ribs(b, H, np.arange(-7, 7.2, .8), oak('#57412f'), r=.1, inset=.09, reach=lambda y, s: min(1, line(y, s) + .16), a0=.05, n=9); beam(b, (0, -7.6, .2), (0, 7.6, .2), .3, .3, timber('#4d3a2b', r))
    b.hard.tube([(0, -7.0, .3), (0, -8.3, 1.2), (0, -9.3, 2.6), (0, -9.35, 3.6), (0, -8.8, 4.05), (0, -8.35, 3.75)], [(0, .19), (.6, .17), (.85, .11), (.95, .1), (1, .03)], timber('#5f4733', r), nu=9, nv=28); b.hard.tube([(0, 7, .3), (0, 8.3, 1.2), (0, 9.0, 2.5), (0, 9.2, 3.1)], [(0, .19), (1, .13)], timber('#5f4733', r), nu=8, nv=16)
    for y in (-5.6, -3.4, 3.1, 5.2): w = half(H, y, 1.5) - .05; beam(b, (-w, y, 1.5), (w * (1 if y < 0 else .5), y, 1.42), .2, .2, timber('#5f4733', r))
    clay = ['#8f5338', '#94603f', '#824a34', '#977050', '#875c40']; k = 0
    for layer, z in ((0, .55), (1, 1.05), (2, 1.5)):
        for y in np.arange(-4.9 + layer * .5, 4.6 - layer * 1.1, .56):
            w = min(2.35 - layer * .55, half(H, y, z + .1) - .45)
            for x in np.arange(-w, w + .01, .5):
                if layer == 0 and abs(x) < w - .7 and abs(y) < 3.2: continue  # hidden under the others
                if r.random() < (.12, .3, .45)[layer]: continue
                lay = r.random() < (.3 + .3 * layer); T = (r.random() * .5 + (1.2 if lay else -.1), (r.random() - .5) * .8, r.random() * 6.3); amphora(b, (x + (r.random() - .5) * .18, y + (r.random() - .5) * .18, z + (.0 if lay else .1)), 1.0 + r.random() * .15, aged(clay[k % 5], '#8d8a70', .3, 3.), T, n=8); k += 1
    n0 = len(b.hard.parts)
    for i in range(12): s = 1 if i % 3 else -1; a = r.random() * 6.3; amphora(b, (s * (3.2 + r.random() * 1.0), 3.5 + (r.random() - .5) * 7, .12), 1., aged(clay[i % 5], '#8d8a70', .4, 3.), (1.45 + r.random() * .2, 0, a), n=8)
    lie(b, n0)
    stick(b, (-2.9, -4.2, 1.75), (2.2, 4.6, 2.3), .17, timber('#6b533d', r), .13, n=9)
    for sg in (1,): stick(b, (sg * 1.5, -5.9, 2.7), (sg * 2.5, -7.4, .5), .08, timber('#6b533d', r)); beam(b, (sg * 2.3, -7.1, 1.1), (sg * 2.65, -7.65, .1), .6, .1, timber('#6b533d', r), up=(1, 0, 0))
    print('amphorae', k); grow(b, 46, [('kelp', ['#6a5a2c', '#5b4f2a', '#79652f'], .8), ('weed', ['#5f7a3a', '#7a3f3c'], .35), ('anemone', ['#b8483c', '#c9a37a'], .2)], 5, low=1.0)
    return done(b, 'roman-merchant-ship', heel=.05, film=[('#6d7345', .32, .8), ('#7a4a44', .3, 1.3)], silt=('#b9a884', .45), foot=.45)


@life('spanish-galleon')
def _():
    # A galleon of about 1600: high at the stern, a low beak at the bow, gun ports, tumbled guns, and masts broken off short.
    b = Body(); r = np.random.default_rng(3); H = Hull([(-13, 1.9, 8.8, 1.6, 2.3), (-11.5, 2.75, 8.0, .7, 2.2), (-8, 3.7, 6.7, .15, 2.3), (-4, 4.15, 5.3, 0, 2.5), (1, 4.2, 4.9, 0, 2.6), (6, 3.7, 5.2, .05, 2.4), (9.5, 2.3, 6.1, .3, 2.), (12, .22, 6.5, 1.0, 1.7)], bow=1.6, stern=.8, tumble=.28)
    pick = lambda y, s: 1.08 - .62 * max(0, 1 - abs(y - (3 if s > 0 else -2)) / (4.6 if s > 0 else 3.4)) - .18 * noise(np.array([[y * .8, s * 3., 4.]]), 1., 5)[0]
    keep = lambda y, a, s: a < pick(y, s) and fbm(np.array([[y * .45, a * 3, s * 5.]]), 1., 13)[0] < .7
    planks(b, H, 13, lambda g, a: timber('#5b4632' if a < .62 or a > .7 else '#3f3127', g), thick=.13, keep=keep, cuts=4, a0=.04, seed=4, ny=8, ragged=1.1)
    ribs(b, H, np.arange(-12, 11.4, 1.05), oak('#4b3a2b'), r=.14, inset=.12, reach=lambda y, s: min(1., pick(y, s) + .17), a0=.1, n=9)
    wale = timber('#3a2d24', r)
    for sg in (1, -1):
        for a in (.6, .74):
            for p, q in ((-12.5, -6), (-5.9, -.5), (-.4, 5.4), (5.5, 11.6)):
                ys = np.linspace(p, q, 7); on = [keep(y, a - .03, sg) for y in ys]
                if sum(on) < 5: continue
                b.hard.tube(H.at(ys[on], np.full(sum(on), a), sg, -.06), [(0, .13), (1, .13)], wale, nu=6, nv=10)
        for y in (-9.3, -7, -4.6, -2.3, 0, 2.3, 4.6, 7):  # gun ports with their lids
            if not keep(y, .67, sg): continue
            c = H.at(np.array([y]), np.array([.67]), sg)[0]; box(b, c + [sg * .02, 0, 0], (.18, .85, .8), flat('#120e0b')); box(b, c + [sg * .32, 0, .58], (.75, .85, .1), timber('#4f3c2c', r), (0, sg * .5, 0))
            if r.random() < .7: iron = aged('#4f5a50', '#6e4a33', .5); lathe(b, c + [sg * .3, 0, -.05], [(0, -.6), (.19, -.6), (.17, 0), (.14, .7), (.18, .78), (.18, .85), (.09, .85), (.08, .6)], iron, (0, sg * PI / 2, 0), n=10)
        ys = np.linspace(-12.8, -7.6, 8); b.hard.tube(H.at(ys, np.full(8, 1.0), sg, 0) + [0, 0, .75], [(0, .1), (1, .1)], wale, nu=6, nv=10)
        for y in np.linspace(-12.6, -7.8, 9): c = H.at(np.array([y]), np.array([.99]), sg)[0]; stick(b, c, c + [0, 0, .78], .07, timber('#5b4632', r), n=5)
    # The flat stern, with two rows of windows and carving
    P = H.at(np.full(9, -13.), np.linspace(.18, 1, 9)); Q = P * [-1, 1, 1]; t = np.linspace(0, 1, 9)[:, None, None]; back = Q[None] * (1 - t) + P[None] * t; back[..., 1] -= .05; grid(b, back, timber('#4f3c2b', r, along='u'), cracks(40, 'u'))
    for z, n in ((7.0, 5), (5.3, 4)):
        a = np.interp(z, P[:, 2], np.arange(9)); w = np.interp(z, P[:, 2], P[:, 0]); y = np.interp(z, P[:, 2], P[:, 1]) - .12; beam(b, (-w - .1, y, z - .62), (w + .1, y, z - .62), .3, .2, timber('#7a5f35', r))
        for i in range(n): x = (i - (n - 1) / 2) * w * 1.75 / n; box(b, (x, y, z), (.52, .14, .85), flat('#16120f')); [beam(b, (x + k * .3, y - .06, z - .45), (x + k * .3, y - .06, z + .45), .09, .12, timber('#7a5f35', r), up=(0, 1, 0)) for k in (-1, 1)]; beam(b, (x - .33, y - .06, z + .48), (x + .33, y - .06, z + .48), .1, .12, timber('#7a5f35', r))
    beam(b, (0, -13.3, 1.2), (0, -14.0, 4.6), .25, 1.0, timber('#46362a', r), up=(0, 1, 0)); beam(b, (0, -12.5, .35), (0, 10.5, .3), .4, .5, timber('#46362a', r))
    b.hard.tube([(0, 9.8, .3), (0, 11.6, 1.4), (0, 12.9, 3.6), (0, 13.5, 5.6), (0, 13.7, 6.7)], [(0, .28), (1, .2)], timber('#46362a', r), nu=8, nv=16)
    for sg in (1, -1):  # the beak
        for z0, z1 in ((4.6, 5.0), (5.5, 5.7)): b.hard.tube([(sg * 1.25, 11.4, z0), (sg * .65, 13.9, z0 + .05), (0, 16.4, z1)], [(0, .12), (1, .09)], timber('#5b4632', r), nu=6, nv=9)
        for k in (.3, .6, .85): beam(b, (sg * 1.25 * (1 - k), 11.4 + 5 * k, 4.62 + .35 * k), (sg * 1.25 * (1 - k), 11.4 + 5 * k, 5.52 + .2 * k), .1, .1, timber('#5b4632', r), up=(0, 1, 0))
    b.hard.ball((0, 16.6, 5.4), [.24, .5, .34], aged('#7d6236', '#4a3a2a', .4), nu=10, nv=8); stick(b, (0, 9.8, 6.0), (0, 17.6, 8.6), .27, timber('#5f4a36', r), .2, n=9)
    deckplanks(b, H, -12.4, -7.2, lambda y: 7.0 - .1 * (y + 12), oak('#6a543d'), wide=.4, keep=lambda x, y: noise(np.array([[x * .5, y * .5, 2.]]), 1.)[0] < .66, inset=.2, segs=1); deckplanks(b, H, -7, 10, lambda y: 3.6 + .012 * y * y, oak('#6a543d'), wide=.42, keep=lambda x, y: not (abs(x) < 1.1 and -2 < y < 1.5) and noise(np.array([[x * .4, y * .3, 7.]]), 1.)[0] < .56, inset=.25)
    for y in np.arange(-11.5, 10, 1.75): z = (6.85 if y < -7.3 else 3.45 + .012 * y * y); w = half(H, y, z) - .1; beam(b, (-w, y, z), (w * (1 if y < 0 or y > 6 else .35), y, z - (0 if y < 0 or y > 6 else .5)), .24, .26, timber('#54402f', r))
    beam(b, (-2.9, -7.15, 5.3), (2.9, -7.15, 5.3), .12, 3.0, timber('#5b4632', r)); box(b, (0, -7.0, 4.6), (.9, .1, 1.7), flat('#14100d'))
    stick(b, (0, .4, .6), (.25, .1, 9.6), .4, timber('#5f4a36', r), .34, n=12); stick(b, (0, 7.8, .8), (-.2, 7.9, 9.0), .32, timber('#5f4a36', r), .28, n=10); stick(b, (0, -9.0, 5), (.1, -9.2, 10.4), .22, timber('#5f4a36', r), .19, n=9); stick(b, (5.6, -8, .5), (3.0, 7.5, 4.9), .3, timber('#5f4a36', r), .18, n=10)
    iron = aged('#4f5a50', '#6e4a33', .5)
    n0 = len(b.hard.parts)
    for i in range(7): s = 1 if i % 2 else -1; lathe(b, (s * (4.9 + r.random() * 1.3), -3 + i * 1.5, .2), [(0, -1.2), (.08, -1.15), (.06, -1.05), (.22, -1), (.2, -.2), (.15, 1), (.2, 1.12), (.2, 1.2), (.09, 1.2), (.08, .9)], iron, (PI / 2 + .1 * r.random(), 0, r.random() * 3), n=11)
    lie(b, n0)
    anchor(b, (3.1, 9.6, 2.6), 3.0, rust(), (.1, .2, .5))
    n0 = len(b.hard.parts)
    for i in range(22): s = 1 if i % 2 else -1; a = r.random() * PI; y = (r.random() - .5) * 18; c = np.array([s * (4.6 + r.random() * 1.6), y, .25 + .3 * r.random()]); d = np.array([math.cos(a) * .6, math.sin(a), .08]) * (.8 + r.random() * 1.4); beam(b, c - d, c + d, .34, .12, timber('#54402f', r))
    lie(b, n0)
    grow(b, 60, [('anemone', ['#e3ddd0', '#c9937b'], .5), ('tube', ['#e6e1d2', '#d8c9a5'], .6), ('fan', ['#d9c9b9', '#c98a78'], .8), ('lump', ['#d9d2bd', '#b98d6a'], .4)], 11, low=2.)
    return done(b, 'spanish-galleon', heel=.12, film=[('#837a68', .3, .5)], silt=('#b3a78e', .75), foot=.8, bed=1.2)


@life('chinese-junk')
def _():
    # A Chinese-Californian fishing junk, about 13 m by 3.6 m: a square bow and stern, a flat bottom, a high stern, bulkheads and a sail stiffened with bamboo battens.
    b = Body(); r = np.random.default_rng(8); H = Hull([(-6.2, 1.2, 2.75, 1.25, 4.2), (-5, 1.45, 2.35, .6, 4.2), (-2.5, 1.72, 1.75, .1, 4.4), (0, 1.8, 1.5, 0, 4.6), (2.5, 1.65, 1.6, .15, 4.2), (4.6, 1.25, 2.0, .7, 3.8), (5.9, .85, 2.45, 1.35, 3.4)], bow=.5, stern=.4)
    keep = lambda y, a, s: a < 1.1 - .8 * max(0, 1 - abs(y - 1.8) / 2.2) * (s > 0) and fbm(np.array([[y * .8, a * 3, s * 5.]]), 1., 3)[0] < .72
    planks(b, H, 9, lambda g, a: timber('#7a4a33' if a < .9 else '#5a3527', g), thick=.07, keep=keep, cuts=3, seed=3, ny=8, a0=.0)
    for y, q in ((5.9, .5), (-6.2, -.4)):  # square ends
        P = H.at(np.full(9, y), np.linspace(0, 1, 9)); t = np.linspace(0, 1, 7)[:, None, None]; G = (P * [-1, 1, 1])[None] * (1 - t) + P[None] * t; k = PI / 2; wide = lambda p, u, v, f=timber('#74472f', r, along='u'): f(p, u, v) * (1 - .55 * sstep(.86, .97, np.abs((p[..., 2] / .2) % 1 - .5) * 2))[..., None]
        grid(b, np.concatenate([G, G[::-1] - [0, .08 * np.sign(q), 0]], 0), wide, cracks(40, 'u'))
        beam(b, P[-1] * [-1.12, 1, 1] + [0, 0, .06], P[-1] * [1.12, 1, 1] + [0, 0, .06], .2, .16, timber('#5a3527', r))
    for y in (-4.1, -2.0, 0., 2.0, 3.9):  # bulkheads that share the hull out into rooms
        P = H.at(np.full(8, y), np.linspace(0, .9 if y != 2 else .6, 8), 1, .08); t = np.linspace(0, 1, 5)[:, None, None]; G = (P * [-1, 1, 1])[None] * (1 - t) + P[None] * t; grid(b, np.concatenate([G, G[::-1] - [0, .07, 0]], 0), timber('#6b432f', r, along='u'), cracks(30, 'u'))
    for sg in (1, -1):
        ys = np.linspace(-6.4, 6, 13); on = np.array([sg < 0 or abs(y - 1.8) > 1.6 for y in ys]); c = H.at(np.clip(ys, H.y0, H.y1), np.full(13, 1.), sg, -.05)
        for i in range(12):
            if on[i] and on[i + 1]: beam(b, c[i], c[i + 1], .16, .14, timber('#5a3527', r))
        for y in np.linspace(-6.1, -3.2, 6): p = H.at(np.array([y]), np.array([1.]), sg)[0]; stick(b, p, p + [0, -.08, .5], .035, timber('#7a5a3c', r), n=5)
        a = H.at(np.array([-6.1]), np.array([1.]), sg)[0]; e = H.at(np.array([-3.2]), np.array([1.]), sg)[0]; stick(b, a + [0, -.1, .52], e + [0, 0, .52], .045, timber('#7a5a3c', r), n=6)
    deckplanks(b, H, -6, -2.6, lambda y: 1.55 - .16 * (y + 2.6), oak('#8a6544'), wide=.24, segs=1, inset=.1); deckplanks(b, H, 2.2, 5.6, lambda y: 1.25 + .2 * (y - 2.2), oak('#8a6544'), wide=.24, segs=1, inset=.1, keep=lambda x, y: not (x > .5 and y < 3)); deckplanks(b, H, -2.5, 2, lambda y: 1.2, oak('#8a6544'), wide=.24, segs=1, inset=.1, keep=lambda x, y: abs(x) > .75 and x < 1.2)
    box(b, (0, -3.4, 2.1), (1.7, 1.7, .9), timber('#7a5a3c', r, along='u')); P = np.array([[(x, y, 2.75 - .28 * (x / 1.05)**2) for y in (-4.4, -2.4)] for x in np.linspace(-1.05, 1.05, 11)]); grid(b, np.concatenate([P, P[::-1] - [0, 0, .06]]), timber('#96784f', r), lambda p, u, v: np.abs(np.sin(v * 50)))
    beam(b, (0, -6.75, 2.6), (0, -6.6, -.1), .1, 1.1, timber('#5a3527', r), up=(0, 1, 0)); stick(b, (0, -6.7, 2.4), (.2, -4.7, 3.1), .06, timber('#7a5a3c', r))
    stick(b, (0, .9, .1), (-.55, .55, 6.0), .15, timber('#8a6d4c', r), .1, n=9)  # the mast still stands
    # What is left of the sail hangs from it, with its battens spread like a fan
    luff = np.array([[-.24 - .32 * t, 1.75 - .5 * t, 1.75 + 3.9 * t] for t in np.linspace(0, 1, 7)]); leech = np.array([[-.7 - .4 * t, -3.0 + 1.2 * t, 1.95 + 3.4 * t + .3 * math.sin(3 * t)] for t in np.linspace(0, 1, 7)])
    for i in range(7): stick(b, luff[i], leech[i], .035, timber('#a08a5c', r), .025, n=6)
    for i in range(6):
        for j, (u0, u1) in enumerate(((0, .36), (.34, .68), (.7, 1.))):
            if (i, j) in ((1, 2), (2, 2), (5, 2), (0, 1)): continue
            q = lambda a, k: a[k] * 1.; A, B = q(luff, i), q(leech, i); D, C = q(luff, i + 1), q(leech, i + 1); m = lambda s, e, t: s + (e - s) * t; tat = .92 + .08 * r.random(); lo = [m(m(D, C, u0), m(A, B, u0), tat), m(m(D, C, u1), m(A, B, u1), tat * (.8 + .2 * r.random()))]
            sheet(b, [lo[0], lo[1], m(D, C, u1), m(D, C, u0)], aged('#7d5138', '#4f3a2c', .5, 1.5), belly=.12, out=(-1, 0, 0), thick=.01, n=6)
    n0 = len(b.hard.parts)
    for i in range(8): a = r.random() * PI; c = np.array([2.2 + r.random(), 1.8 + (r.random() - .5) * 4, .12]); d = np.array([math.cos(a) * .5, math.sin(a), .03]) * (.4 + r.random() * .7); beam(b, c - d, c + d, .26, .06, timber('#74472f', r))
    lie(b, n0)
    for i, (x, y) in enumerate(((-.6, 4.3), (.3, 4.8), (.9, -.9))): lathe(b, (x, y, 1.75 + .2 * (y > 0)), [(0, -.25), (.25, -.25), (.3, 0), (.25, .25), (.22, .25), (.2, .1), (0, .1)], timber('#7a5a3c', r, along='u'), n=12)
    grow(b, 55, [('kelp', ['#7a6428', '#6a5524'], .7), ('anemone', ['#d9d4c6', '#8fae8a', '#c97a62'], .24), ('lump', ['#b0522f', '#b98a3f', '#7d4a5c'], .26), ('weed', ['#8a4a44', '#6f6a3a'], .3)], 5, low=.7)
    return done(b, 'chinese-junk', heel=-.1, film=[('#7a4d55', .28, 1.), ('#7a7a4a', .28, .8)], silt=('#a89c80', .4), foot=.3)


@life('clipper')
def _():
    # The front half of a composite clipper: a sharp, hollow bow, planks on iron frames, copper below the waterline, a long bowsprit and the lower foremast.
    b = Body(); r = np.random.default_rng(15); H = Hull([(-13, 4.7, 7.9, 0, 3.0), (-7, 4.6, 7.8, 0, 2.9), (0, 4.0, 7.9, 0, 2.5), (5, 2.9, 8.2, .02, 2.0), (9, 1.6, 8.6, .1, 1.7), (12, .55, 9.1, .35, 1.55), (13.4, .13, 9.4, .8, 1.5)], bow=2.3, over=.28)
    torn = lambda a, s: -9.5 + 5.5 * noise(np.array([[a * 4, s * 3., 2.]]), 1., 4)[0] + 3. * a
    keep = lambda y, a, s: y > torn(a, s) and not (s > 0 and abs(y - 2.) < 2.6 * (1 - abs(a - .55) / .3)) and fbm(np.array([[y * .35, a * 3, s * 5.]]), 1., 8)[0] < .72
    def skin(g, a): return aged('#55776a', '#5b4a38', .5, .9) if a < .56 else timber('#332c28' if a < .93 else '#7d7259', g)
    planks(b, H, 15, skin, thick=.13, keep=keep, cuts=4, a0=.04, seed=2, ny=8, ragged=1.4)
    ribs(b, H, np.arange(-12.6, 12, 1.0), lambda g: rust(seed=int(g.integers(9))), r=.085, inset=.13, reach=lambda y, s: min(1., 1.0 if y > -8 else .55 + .4 * noise(np.array([[y * 3, s, 0.]]), 1.)[0]), a0=.05, n=10)
    beam(b, (0, -13, .05), (0, 11.3, .1), .4, .5, timber('#3d3129', r)); b.hard.tube([(0, 10.8, .1), (0, 12.2, 1.2), (0, 13.6, 4), (0, 15.1, 7.8), (0, 16.4, 9.9)], [(0, .24), (.8, .2), (1, .1)], timber('#3d3129', r), nu=8, nv=20)
    gold = aged('#96793f', '#4c3b2a', .45)  # a plain scroll instead of a figurehead
    b.hard.tube([(0, 14.9, 7.6), (0, 16.2, 8.9), (0, 17.1, 10.0), (0, 16.8, 10.5), (0, 16.4, 10.2), (0, 16.6, 9.9)], [(0, .1), (.5, .2), (1, .1)], gold, nu=8, nv=24)
    for sg in (1, -1):
        b.hard.tube([H.at(np.array([y]), np.array([.93]), sg, -.08)[0] for y in np.linspace(6.5, 13.3, 7)], [(0, .06), (1, .09)], gold, nu=6, nv=14)
        for p, q in ((-8.5, -2), (-1.9, 5), (5.1, 13.2)): b.hard.tube([H.at(np.array([y]), np.array([1.]), sg, 0)[0] + [0, 0, .06] for y in np.linspace(p, q, 7)], [(0, .13), (1, .13)], timber('#6a5a46', r), nu=6, nv=12)
        c = H.at(np.array([9.4]), np.array([.97]), sg)[0]; beam(b, c - [sg * .5, 0, 0], c + [sg * 1.4, .5, .3], .32, .32, timber('#4a3c30', r)); anchor(b, c + [sg * 1.25, .4, -3.2], 2.9, rust(), (0, 0, .3))
        for y in np.arange(-8, 8.5, 1.5): c = H.at(np.array([y]), np.array([1.]), sg)[0]; stick(b, c - [sg * .15, 0, 1.0], c - [sg * .05, 0, 0], .08, timber('#6a5a46', r), n=5)
        for k in range(4): c = H.at(np.array([.2 + k * .75]), np.array([1.]), sg, -.15)[0]; stick(b, c, (sg * .5, 1.2, 15.9), .022, aged('#4a4438'), n=4)  # a few shrouds that hold the mast up
    deckplanks(b, H, -8.5, 11.5, lambda y: 6.9 + .004 * y * y, oak('#8a7a60'), wide=.42, inset=.2, seed=4, keep=lambda x, y: not (abs(x) < 1.4 and -6.2 < y < -3) and noise(np.array([[x * .35, y * .3, 9.]]), 1.)[0] < (.64 if y > -4 else .5), segs=2); deckplanks(b, H, -11, 2, lambda y: 3.9, oak('#6a5a46'), wide=.6, inset=.2, seed=5, keep=lambda x, y: noise(np.array([[x * .4, y * .4, 5.]]), 1.)[0] < .55, segs=1)
    for y in np.arange(-11, 11, 1.6): w = half(H, y, 6.75) - .1; k = 1 if y > -7.5 else -.1; beam(b, (-w, y, 6.75), (w * k, y, 6.75 - (0 if k > 0 else 1.4)), .16, .24, rust(seed=int(y) % 5))
    box(b, (0, -4.6, 7.2), (3.0, 3.4, .7), timber('#6a5a46', r)); box(b, (0, -4.6, 7.35), (2.6, 3.0, .5), flat('#15120f')); box(b, (0, -.9, 8.0), (3.2, 3.6, 2.0), timber('#8d8269', r, along='u')); box(b, (0, -.9, 9.08), (3.6, 4.0, .16), timber('#6a5a46', r)); [box(b, (sg * 1.62, -.9 + k, 8.2), (.06, .5, .55), flat('#15120f')) for sg in (1, -1) for k in (-1, .2, 1.2)]
    lathe(b, (0, 6.4, 7.75), [(0, -1.5), (.55, -1.5), (.55, -1.35), (.38, -1.3), (.38, -.1), (.5, 0), (.38, .1), (.38, 1.3), (.55, 1.35), (.55, 1.5), (0, 1.5)], rust(), ACROSS, n=14); [beam(b, (x, 6.4, 6.9), (x, 6.4, 8.4), .25, .5, timber('#4a3c30', r), up=(0, 1, 0)) for x in (-1.6, 1.6)]
    mast = timber('#7d6a4e', r); stick(b, (0, 1.5, 3), (0, 1.1, 17.4), .42, mast, .32, n=12); box(b, (0, 1.15, 16.0), (2.6, 1.5, .16), timber('#5a4a38', r), taper=(.8, .8)); stick(b, (0, 1.4, 16.2), (.3, 1.0, 20.2), .25, mast, .2, n=9); stick(b, (-6.6, 1.0, 14.6), (5.6, 1.9, 15.6), .22, mast, .14, n=9)
    stick(b, (0, 9.8, 8.3), (0, 21.5, 12.6), .4, mast, .2, n=11); stick(b, (.2, 1.4, 16.8), (0, 19.5, 11.9), .025, aged('#4a4438'), n=4); stick(b, (.0, 1.4, 14.2), (0, 14.5, 10.1), .025, aged('#4a4438'), n=4)
    stick(b, (6.4, -11, .4), (4.2, 5, 1.1), .3, mast, .2, n=9)
    n0 = len(b.hard.parts)
    for i in range(26): s = 1 if i % 2 else -1; a = r.random() * PI; c = np.array([s * (3.5 + r.random() * 3), -13 + r.random() * 11, .25 + .4 * r.random()]); d = np.array([math.cos(a) * .7, math.sin(a), .08]) * (.8 + r.random() * 1.6); beam(b, c - d, c + d, .35, .12, timber('#4d4036', r))
    lie(b, n0)
    grow(b, 80, [('lump', ['#b0603a', '#8f5a80', '#c79a3e', '#a33f3f'], .55), ('finger', ['#c9603f', '#d8b8c0', '#c98a3a'], .55), ('fan', ['#c2683a', '#8a4f6d'], .8), ('weed', ['#7a4a3a', '#6d6a3a'], .5)], 9, low=1.5)
    return done(b, 'clipper', heel=-.1, film=[('#84565a', .32, .5), ('#74744a', .3, .4)], silt=('#b6a888', .5), foot=.8, bed=1.2)


def plate(paint, seed=0): return lambda g, a=0: rust(paint(a) if callable(paint) else paint, .66 + .14 * g.random(), seed, .45)


rivets = lambda p, u, v: .4 + .3 * fbm(p, 4, 3, 3) + .3 * (1 - sstep(.02, .05, np.hypot((v * 26) % 1 - .5, (u * 14) % 1 - .5) * .3)) * (np.abs(u - .08) < .04)
WOODEN = lambda c: (lambda g, a=0: timber(c, g))


def rails(b, path, h, r, paint, every=1.6, lines=2, seed=1, lost=.2):
    """A guard rail, bent and with pieces missing."""
    g = np.random.default_rng(seed); path = [np.array(q, float) for q in path]
    for p, q in zip(path, path[1:]):
        n = max(1, round(np.linalg.norm(q - p) / every)); c = [p + (q - p) * i / n for i in range(n + 1)]; tops = [v + [(g.random() - .5) * .25, 0, h * (.85 + .15 * g.random())] for v in c]
        for i in range(n):
            if g.random() > lost: rod(b, c[i], tops[i], r, paint, n=5)
            for k in range(lines):
                if g.random() > lost: f = 1 - k / lines; rod(b, c[i] + (tops[i] - c[i]) * f, c[i + 1] + (tops[i + 1] - c[i + 1]) * f, r * .8, paint, n=5)


def funnel(b, c, h, r, paint, turn=(0, 0, 0), top=None):
    """An open chimney with a rim."""
    return lathe(b, c, [(r * 1.12, 0), (r, .08 * r), (r * .98, h * .5), (r * .97, h - .1 * r), (r * 1.08, h - .1 * r), (r * 1.08, h), (r * .88, h), (r * .86, h - .3 * r), (r * .8, h * .3), (0, h * .3)], paint, turn, n=18)


def winch(b, c, s, paint):
    c = np.array(c, float); lathe(b, c, [(0, -s), (s * .42, -s), (s * .42, -.88 * s), (s * .2, -.85 * s), (s * .2, .85 * s), (s * .42, .88 * s), (s * .42, s), (0, s)], paint, ACROSS, n=12); rod(b, c - [1.35 * s, 0, 0], c + [1.35 * s, 0, 0], s * .1, paint, n=6)
    for x in (-1.12, 1.12): beam(b, c + [x * s, 0, -.55 * s], c + [x * s, 0, .3 * s], s * .12, s * .6, paint, up=(0, 1, 0))
    for x in (-1.4, 1.4): disc(b, c + [x * s, 0, 0], s * .22, s * .28, paint, ACROSS, n=9)


def house(b, y0, y1, w, z0, z1, paint, windows=(), roof=None, taper=1.):
    """A deckhouse with dark window openings: (side or 'front'/'back', where along it, height, wide, high)."""
    box(b, (0, (y0 + y1) / 2, (z0 + z1) / 2), (2 * w, y1 - y0, z1 - z0), paint, bevel=.03, taper=(taper, 1)); black = flat('#0d0f10')
    if roof: box(b, (0, (y0 + y1) / 2, z1 + .04), (2 * w * taper + .3, y1 - y0 + .3, .1), roof)
    for how, t, z, a, h in windows:
        if how == 'side':
            for sg in (1, -1): box(b, (sg * w * (1 - (1 - taper) * (z - z0) / (z1 - z0)), t, z), (.05, a, h), black, bevel=.02)
        else: box(b, (t, y1 if how == 'front' else y0, z), (a, .05, h), black, bevel=.02)


@life('paddle-steamer')
def _():
    # A wooden side-wheel steamer of the 1850s, about 36 m long: a slim hull, a wheel on each side with its axle and engine between, a tall thin funnel, and a paddle box on the side that is still whole.
    b = Body(); r = np.random.default_rng(21); H = Hull([(-17.5, 1.1, 4.7, 2.5, 2.2), (-15, 2.2, 4.3, .8, 2.3), (-10, 2.9, 3.8, .05, 2.8), (0, 3.1, 3.55, 0, 3.2), (9, 2.8, 3.8, .02, 2.7), (14, 1.6, 4.3, .1, 2.0), (17.5, .12, 4.9, .5, 1.6)], bow=.5, stern=1.0, over=.12)
    hole = lambda y, s: max(0, 1 - abs(y - (10 if s < 0 else -9)) / 3.4)
    keep = lambda y, a, s: a < 1.1 - .7 * hole(y, s) - .12 * noise(np.array([[y, s * 3., 4.]]), 1., 5)[0] and fbm(np.array([[y * .4, a * 3, s * 5.]]), 1., 21)[0] < .71
    planks(b, H, 10, lambda g, a: timber('#4c3f33' if a < .72 else '#8a8069', g), thick=.1, keep=keep, cuts=5, a0=.04, seed=6, ny=7, ragged=.9)
    ribs(b, H, np.arange(-15.5, 16, 1.15), oak('#46382c'), r=.09, inset=.1, reach=lambda y, s: min(1., 1.12 - .5 * hole(y, s)), a0=.1, n=8); beam(b, (0, -15, .1), (0, 16.6, .2), .3, .4, timber('#40342a', r)); b.hard.tube([(0, 16.3, .3), (0, 17.3, 1.6), (0, 17.7, 3.4), (0, 18.1, 5.2)], [(0, .16), (1, .13)], timber('#40342a', r), nu=7, nv=12); beam(b, (0, -16.0, .5), (0, -17.0, 3.0), .14, 1.1, timber('#4c3f33', r), up=(0, 1, 0))
    deckplanks(b, H, -16.5, -5, lambda y: 3.05 + .006 * y * y, oak('#8a7a60'), wide=.42, inset=.15, segs=1, keep=lambda x, y: not (x > 1 and abs(y + 9) < 2) and noise(np.array([[x * .4, y * .3, 3.]]), 1.)[0] < .7); deckplanks(b, H, 4.2, 16, lambda y: 3.05 + .006 * y * y, oak('#8a7a60'), wide=.42, inset=.15, segs=1, keep=lambda x, y: not (x < 0 and abs(y - 10) < 2.6) and noise(np.array([[x * .4, y * .3, 8.]]), 1.)[0] < .68)
    for y in np.arange(-15.5, 15.8, 1.5):
        if -5 < y < 4: continue
        z = 2.95 + .006 * y * y; w = half(H, y, z) - .08; beam(b, (-w * (0 if abs(y - 10) < 2 else 1), y, z), (w * (.2 if abs(y + 9) < 2 else 1), y, z), .16, .18, timber('#5a4a3a', r))
    iron = rust(seed=3); R, cy, cz = 2.75, .6, 3.1
    rod(b, (-5.2, cy, cz), (5.2, cy, cz), .2, iron, n=10)
    for sg in (1, -1):
        for x in (3.55, 4.95):
            if sg < 0 and x > 4: c0 = 0.
            ring(b, (sg * x, cy, cz), R * .93, .055, iron, ACROSS, n=30, m=5); ring(b, (sg * x, cy, cz), R * .62, .045, iron, ACROSS, n=24, m=5); disc(b, (sg * x, cy, cz), .42, .22, iron, ACROSS, n=12)
            for i in range(14): a = i * 2 * PI / 14 + .1; e = np.array([0, math.cos(a), math.sin(a)]); beam(b, np.array([sg * x, cy, cz]) + e * .35, np.array([sg * x, cy, cz]) + e * R * .97, .05, .1, iron, up=(1, 0, 0))
        for i in range(14):
            if (sg, i) in ((-1, 2), (-1, 3), (-1, 9), (1, 5)): continue
            a = i * 2 * PI / 14 + .1; e = np.array([0, math.cos(a), math.sin(a)]); beam(b, np.array([sg * 3.35, cy, cz]) + e * R * .86, np.array([sg * (5.15 - (.6 if i % 5 == 0 else 0)), cy, cz]) + e * R * .86, .07, .62, timber('#6a5640', r), up=(0, e[1], e[2]))
        for y in (-3.0, 4.2): beam(b, (sg * 2.9, y, 3.35), (sg * 5.5, y, 3.35), .26, .28, timber('#5a4836', r))
        if sg > 0: beam(b, (sg * 5.45, -3.4, 3.35), (sg * 5.45, 4.6, 3.35), .24, .28, timber('#5a4836', r))
        else: beam(b, (sg * 5.45, 1.8, 3.3), (sg * 5.45, 4.6, 3.35), .24, .28, timber('#5a4836', r)); beam(b, (sg * 5.45, -3.3, 3.35), (sg * 5.6, -.6, 2.7), .24, .28, timber('#5a4836', r))
    # The paddle box on the right: planks bent over the wheel, and a side with slits like the rays of the sun
    a = np.linspace(0, PI, 25); Rb = R + .35
    for i in range(6):
        x0, x1 = 3.15 + i * .38, 3.15 + i * .38 + .35; k = slice(0, 25) if i not in (2, 4) else (slice(0, 15) if i == 2 else slice(9, 25)); c, s = np.cos(a[k]), np.sin(a[k]); P = np.stack([np.stack([np.full(len(c), x), cy + c * q, cz + .3 + s * q], -1) for x, q in ((x0, Rb), (x0, Rb + .07), (x1, Rb + .07), (x1, Rb))]); grid(b, P, timber('#8a8069', r), cracks())
    for i in range(11):
        t0, t1 = i * PI / 11 + .035, (i + 1) * PI / 11 - .035
        if i in (3,): continue
        t = np.linspace(t0, t1, 4)[:, None]; q = np.array([[.75, Rb * .93]]); P = np.stack([np.full((4, 2), 5.42), cy + np.cos(t) * q, cz + .3 + np.sin(t) * q], -1); grid(b, np.concatenate([P, P[::-1] - [.07, 0, 0]]), timber('#8f866e', r, along='u'), cracks())
    ring(b, (5.42, cy, cz + .3), Rb * .97, .1, timber('#6f6148', r), ACROSS, n=30, m=6, start=PI / 2, end=1.5 * PI); disc(b, (5.42, cy, cz + .3), .78, .12, aged('#7d6a42', '#4f4130', .4), ACROSS, n=18)
    if True:  # what is left of the box on the other side
        for i in range(3): x0 = -3.2 - i * .4; k = slice(18 - i * 2, 25); c, s = np.cos(a[k]), np.sin(a[k]); grid(b, np.stack([np.stack([np.full(len(c), x), cy + c * q, cz + .3 + s * q], -1) for x, q in ((x0, Rb), (x0, Rb + .07), (x0 - .36, Rb + .07), (x0 - .36, Rb))]), timber('#8a8069', r), cracks())
    # The engine and boilers, open to the sea in the middle of the ship
    for x in (-.95, .95): lathe(b, (x, -.9, 2.1), [(0, -1.5), (.55, -1.5), (.55, -1.35), (.45, -1.3), (.45, .7), (.58, .75), (.58, .95), (.14, 1.0), (.12, 2.0), (0, 2.0)], rust(seed=5), n=14); beam(b, (x, 1.9, 1.0), (x, -1.2, 1.4), .2, .5, rust(seed=2)); beam(b, (x * 1.0, .6, 3.1), (x, 1.8, 1.0), .12, .2, iron); beam(b, (x * 1.45, -1.9, .4), (x * 1.45, cy, 3.1), .16, .24, iron); beam(b, (x * 1.45, 3.1, .4), (x * 1.45, cy, 3.1), .16, .24, iron)
    for x in (-1.15, 1.15): lathe(b, (x, -3.6, 1.55), [(0, -1.6), (.7, -1.6), (.95, -1.4), (.97, 1.4), (.7, 1.6), (0, 1.6)], rust(seed=7), ALONG, n=16); [disc(b, (x + k, -1.98, 1.35), .27, .1, flat('#120f0d'), ALONG, n=10) for k in (-.35, .35)]
    funnel(b, (0, -3.6, 2.4), 7.2, .52, rust('#2c2a29', .7), (.13, -.1, 0)); [ring(b, np.array([0, -3.6, 2.4]) + turned(.13, -.1, 0) @ [0, 0, z], .54, .05, iron, (.13, -.1, 0), n=18, m=5) for z in (2.4, 4.7)]
    house(b, -13.5, -6.2, 1.75, 3.35, 5.25, timber('#8d866f', r, along='u'), [('side', y, 4.5, .55, .7) for y in (-12.6, -11.5, -10.4, -9.3, -8.2, -7.1)] + [('front', 0, 4.2, .8, 1.5)], timber('#6d604a', r))
    stick(b, (0, 10.2, .4), (.15, 9.7, 11.2), .2, timber('#7a664b', r), .15, n=9); stick(b, (0, -14.4, 3), (-.2, -14.9, 6.6), .17, timber('#7a664b', r), .15, n=9); stick(b, (0, 14.8, 4.3), (0, 20.2, 6.1), .17, timber('#7a664b', r), .1, n=8); winch(b, (0, 13, 4.4), .55, iron)
    for sg in (1, -1): rails(b, [H.at(np.array([y]), np.array([1.]), sg)[0] for y in (-16.8, -13, -8, -4)] , .85, .035, rust(seed=4), seed=5 + sg, lost=.3)
    n0 = len(b.hard.parts)
    for i in range(20): s = -1 if i % 3 else 1; q = r.random() * PI; c = np.array([s * (4.0 + r.random() * 2.2), (10 if s < 0 else -9) + (r.random() - .5) * 9, .15 + .2 * r.random()]); d = np.array([math.cos(q) * .7, math.sin(q), .06]) * (.6 + r.random() * 1.2); beam(b, c - d, c + d, .3, .1, timber('#54473a', r))
    for i in range(3): beam(b, (-6.6 - i * .5, -1.5 + i * 1.6, .1), (-5.0 - i * .3, -.6 + i * 1.7, .25), .6, .07, timber('#6a5640', r))
    lie(b, n0); grow(b, 75, [('anemone', ['#ddd8cb', '#d9b9a8', '#c98a62'], .42), ('lump', ['#a5583a', '#b99a55', '#8d6a7a'], .36), ('finger', ['#b54f42', '#d6cdbb'], .4), ('fan', ['#a8503f', '#c08a4a'], .5)], 6, low=1.6)
    return done(b, 'paddle-steamer', heel=.05, film=[('#79584f', .28, .5), ('#8a8672', .25, .7)], silt=('#a89c80', .55), foot=.6, bed=1.)


@life('polar-exploration-ship')
def _():
    # A stout wooden ship for the ice, about 34 m by 8.6 m, with three masts, iron plates on the bow, a small steam funnel and a hole that the ice made.
    b = Body(); r = np.random.default_rng(31); H = Hull([(-15.5, 1.9, 6.7, 3.0, 2.2), (-13, 3.3, 6.3, 1.0, 2.2), (-8, 4.15, 5.9, .1, 2.6), (0, 4.3, 5.7, 0, 2.8), (7, 4.0, 5.95, .02, 2.6), (12, 2.6, 6.5, .1, 2.1), (15.5, .2, 7.1, .6, 1.7)], bow=1.5, stern=1.1, tumble=.1, over=.16)
    wound = lambda y, a, s: s < 0 and ((y - 8.2) / 2.5)**2 + ((a - .52) / .2)**2 < 1 + .5 * (noise(np.array([[y * 1.5, a * 9, 1.]]), 1.)[0] - .5)
    keep = lambda y, a, s: not wound(y, a, s) and a < 1.04 - .1 * noise(np.array([[y * .7, s * 3., 4.]]), 1., 5)[0] - .2 * max(0, 1 - abs(y + 4) / 3) * (s > 0) and fbm(np.array([[y * .3, a * 3, s * 5.]]), 1., 5)[0] < .74
    planks(b, H, 14, lambda g, a: rust(None, seed=int(g.integers(20))) if False else timber('#4d3d30' if a < .6 else '#2f2925' if a < .86 else '#7f6f4c', g), thick=.16, keep=keep, cuts=4, a0=.04, seed=4, ny=8, ragged=.8)
    ribs(b, H, np.arange(-14, 14.5, .95), oak('#4b3b2d'), r=.13, inset=.15, a0=.15, n=8)
    for sg in (1, -1):  # iron plates that broke the ice
        for i in range(6): y0 = 11.6 + .3 * i; y = np.linspace(y0, 15.3, 6); A = lambda a: H.at(y, np.full(6, a), sg, -.05); a0 = .3 + i * .085; grid(b, np.stack([A(a0), A(a0 + .008), A(a0 + .07), A(a0 + .078)]), rust(seed=i), rivets)
        c = [H.at(np.array([y]), np.array([1.]), sg)[0] + [0, 0, .08] for y in np.linspace(-15.4, 15.3, 14)]
        for i, (p, q) in enumerate(zip(c, c[1:])):
            if not (sg > 0 and 4 <= i <= 5): beam(b, p, q, .34, .16, timber('#6d5d46', r))
        c = H.at(np.array([11.3]), np.array([.98]), sg)[0]; beam(b, c - [sg * .4, 0, 0], c + [sg * 1.2, .4, .25], .3, .3, timber('#4a3c30', r)); anchor(b, c + [sg * 1.05, .35, -2.9], 2.6, rust(), (0, 0, .2))
        b.hard.tube([H.at(np.array([y]), np.array([.87]), sg, -.07)[0] for y in np.linspace(-15, 14.8, 9) if not (sg > 0 and -9 < y < 1 and False)], [(0, .11), (1, .11)], timber('#7a6a4c', r), nu=6, nv=22)
    P = H.at(np.full(8, -15.5), np.linspace(.0, 1, 8)); t = np.linspace(0, 1, 7)[:, None, None]; grid(b, (P * [-1, 1, 1])[None] * (1 - t) + P[None] * t, timber('#3a302a', r, along='u'), cracks(40, 'u')); [box(b, (x, -16.05, 5.9), (.55, .3, .5), flat('#0f0e0d')) for x in (-.9, 0, .9)]
    beam(b, (0, -14.2, .1), (0, 13.6, .1), .4, .5, timber('#3d3129', r)); b.hard.tube([(0, 13.0, .2), (0, 14.6, 1.4), (0, 15.8, 3.6), (0, 16.5, 7.2)], [(0, .32), (1, .22)], timber('#3d3129', r), nu=8, nv=16); beam(b, (0, -14.9, .6), (0, -16.2, 4.2), .2, 1.3, timber('#40352c', r), up=(0, 1, 0))
    deckplanks(b, H, -15, 14, lambda y: 4.95 + .0042 * y * y, oak('#83755c'), wide=.42, inset=.25, seed=6, keep=lambda x, y: not (x > 1.2 and abs(y + 4) < 2.6) and noise(np.array([[x * .3, y * .25, 9.]]), 1.)[0] < .74, segs=2)
    for y in np.arange(-14, 14, 2.): z = 4.8 + .0042 * y * y; w = half(H, y, z) - .1; beam(b, (-w, y, z), (w, y, z), .22, .24, timber('#54452f', r))
    house(b, -12.5, -7.2, 1.7, 5.3, 7.2, timber('#8a7a5c', r, along='u'), [('side', y, 6.4, .5, .5) for y in (-11.6, -10.2, -8.6)] + [('front', .7, 6.1, .7, 1.4)], timber('#6d604a', r)); house(b, 2.0, 4.8, 1.3, 5.0, 6.7, timber('#7a6a50', r, along='u'), [('side', 3.4, 6.0, .5, .5)], timber('#6d604a', r))
    box(b, (0, .2, 5.25), (2.2, 2.4, .5), timber('#5f5140', r)); box(b, (0, .2, 5.4), (1.85, 2.0, .3), flat('#100f0e')); winch(b, (0, 10.4, 6.0), .7, rust()); funnel(b, (0, -4.6, 4.9), 3.7, .48, rust('#3a3230', .6), (.12, .07, 0)); lathe(b, (.95, -5.3, 5), [(.2, 0), (.2, 1.2), (.34, 1.4), (.36, 1.75), (.28, 1.6), (.12, 1.2)], rust(), n=12)
    m = timber('#806c4e', r); stick(b, (0, 8.6, 1), (-.1, 8.3, 14.4), .33, m, .25, n=11); stick(b, (0, -1.6, 1), (-.25, -2.1, 15.6), .35, m, .27, n=11); stick(b, (0, -13.2, 4), (.1, -13.6, 10.2), .24, m, .19, n=9)
    lathe(b, (-.22, -2.05, 14.2), [(.3, -.6), (.6, -.55), (.68, 0), (.62, .55), (.55, .55), (.55, -.4), (.2, -.42)], timber('#6a573f', r, along='u'), n=13)  # the crow's nest, a barrel
    stick(b, (-4.6, 8.0, 11.2), (4.9, 8.9, 12.0), .2, m, .12, n=8); stick(b, (0, 12.8, 7.4), (0, 20.4, 9.9), .3, m, .18, n=9); stick(b, (-4.9, -9, 6.1), (3.2, -2.5, 7.1), .22, m, .15, n=8)
    rope_ = aged('#4e473a')
    for sg in (1, -1):
        for y0, top in ((7.4, (-.1, 8.3, 13.6)), (-3.2, (-.2, -2, 14.4))):
            for k in range(4): stick(b, H.at(np.array([y0 + k * .7]), np.array([1.]), sg, -.1)[0], top, .028, rope_, n=4)
            if sg < 0 or y0 > 0:
                for j in range(1, 7): f = j / 9; p, q = [H.at(np.array([y0 + k * .7]), np.array([1.]), sg, -.1)[0] * (1 - f) + np.array(top) * f for k in (0, 3)]; stick(b, p, q, .022, rope_, n=4)
    stick(b, (0, 19.6, 9.6), (-.1, 8.3, 13.9), .026, rope_, n=4)
    n1 = len(b.hard.parts); h = hull(b, [(-.46 * 5, .5, .55, 0, 1.4), (-1.2, .8, .42, -.05, 1.7), (.4, .85, .4, -.05, 1.7), (1.8, .5, .52, 0, 1.2), (2.4, .03, .75, .25, .8)], timber('#8a8069', r), timber('#6a5a44', r), nv=16, nu=6)  # a ship's boat that has slid down
    for q in b.hard.parts[n1:]: q['P'] = q['P'] @ turned(.1, .5, .35).T + [5.6, -3.4, .55]
    lie(b, n1); n0 = len(b.hard.parts)
    for i in range(14): s = -1; q = r.random() * PI; c = np.array([s * (4.6 + r.random() * 2.), 8.2 + (r.random() - .5) * 7, .15 + .2 * r.random()]); d = np.array([math.cos(q) * .6, math.sin(q), .06]) * (.6 + r.random() * 1.2); beam(b, c - d, c + d, .32, .13, timber('#54473a', r))
    lie(b, n0); grow(b, 70, [('finger', ['#d9ccb8', '#c98d7a', '#cfae8a'], .5), ('anemone', ['#c98a72', '#d6c9b5', '#a85a4a'], .42), ('kelp', ['#5d4f26', '#6b5a2c'], .9), ('lump', ['#b8a06a', '#94604e'], .35)], 6, low=2.)
    return done(b, 'polar-exploration-ship', heel=-.1, film=[('#7a5d58', .25, .5), ('#7d7a55', .22, .6)], silt=('#9f9a86', .4), foot=.8, bed=1.)


@life('steam-trawler')
def _():
    # A steam trawler of about 1910, 33 m by 6.6 m: high at the bow, a long fishing deck with a winch, a narrow wheelhouse in front of a tall funnel, and arches ("gallows") that carried the net.
    b = Body(); r = np.random.default_rng(41); H = Hull([(-16, 1.2, 4.9, 3.1, 2.4), (-14, 2.4, 4.5, 1.2, 2.4), (-9, 3.1, 4.0, .15, 2.7), (-2, 3.3, 3.85, 0, 3.0), (6, 3.15, 4.3, 0, 2.8), (12, 2.0, 5.5, .02, 2.2), (15.6, .1, 6.4, .05, 1.8)], bow=.35, stern=1.0, over=.12)
    gone = lambda y, a, s: ((y - 4.2) / 3.0)**2 + ((a - .55) / .3)**2 < 1 if s < 0 else ((y + 8) / 2.6)**2 + ((a - .7) / .26)**2 < 1
    keep = lambda y, a, s: not gone(y, a + .15 * (noise(np.array([[y * 1.4, a * 5, s]]), 1.)[0] - .5), s) and fbm(np.array([[y * .35, a * 3, s * 5.]]), 1., 17)[0] < .75
    planks(b, H, 9, plate(lambda a: '#5b3a33' if a < .55 else '#34383a'), thick=.035, keep=keep, cuts=6, a0=.04, seed=2, ny=6, ragged=.7, bump=rivets, lap=.012)
    ribs(b, H, np.arange(-14, 14.5, .9), rust(seed=2), r=.05, inset=.04, a0=.1, n=8)
    P = H.at(np.full(7, -16.), np.linspace(.0, 1, 7)); t = np.linspace(0, 1, 7)[:, None, None]; grid(b, (P * [-1, 1, 1])[None] * (1 - t) + P[None] * t, rust('#34383a'), pits())
    beam(b, (0, -13.4, .1), (0, 15.2, .08), .25, .3, rust()); beam(b, (0, 15.35, .1), (0, 15.95, 6.5), .1, .28, rust(), up=(0, 1, 0))
    beam(b, (0, -14.4, .2), (0, -14.6, 3.4), .12, 1.5, rust(seed=8), up=(0, 1, 0)); [b.hard.tube([(0, -13.35, 1.35), np.array([0, -13.4, 1.35]) + np.array([math.sin(a), 0, math.cos(a)]) * .6, np.array([.12, -13.45, 1.35]) + np.array([math.sin(a), 0, math.cos(a)]) * 1.15], [(0, .1), (.6, .28), (1, .1)], aged('#6d6a45', '#4f5a4c', .5), nu=7, nv=9, flat=.18) for a in np.arange(4) * PI / 2 + .4]; disc(b, (0, -13.4, 1.35), .22, .5, aged('#6d6a45'), ALONG, n=10)
    dz = lambda y: 3.0 + .009 * max(0, y)**2 + .006 * min(0, y)**2
    deckplanks(b, H, -15, 8.8, dz, oak('#6f6048'), wide=.38, inset=.1, seed=7, keep=lambda x, y: noise(np.array([[x * .4, y * .3, 9.]]), 1.)[0] < .68, segs=2)
    for y in np.arange(-14, 9, 1.5): w = half(H, y, dz(y) - .12) - .05; beam(b, (-w, y, dz(y) - .15), (w, y, dz(y) - .15), .1, .16, rust(seed=int(y) % 7))
    ys = np.linspace(8.8, 15.4, 9); x = np.linspace(-1, 1, 11)  # the whaleback over the bow
    e = np.array([H.at(np.array([y]), np.array([1.]))[0] for y in ys]); W = np.stack([np.stack([x * q[0], np.full(11, q[1]), q[2] + .45 * (1 - x**2)**.6 * min(1, q[0] / 1.2)], -1) for q in e], 1); grid(b, np.concatenate([W, W[::-1] - [0, 0, .04]]), rust('#4a4d4d', .7), rivets); w = e[0, 0]; z = e[0, 2]; box(b, (0, 8.85, (dz(8.8) + z) / 2 + .1), (2 * w - .1, .05, z - dz(8.8) + .3), rust('#7d7a6c', .7)); box(b, (.9, 8.8, dz(8.8) + .85), (.7, .08, 1.6), flat('#0f0e0d'))
    for sg in (1, -1):
        c = [H.at(np.array([y]), np.array([1.]), sg)[0] for y in np.linspace(-15.8, 15.4, 15)]; [beam(b, p, q, .13, .07, rust()) for p, q in zip(c, c[1:])]
        for y in (-5.6, 5.2): p = H.at(np.array([y]), np.array([1.]), sg)[0] - [sg * .3, 0, .9]; b.hard.tube([p + [0, -.75, 0], p + [sg * .05, -.62, 1.6], p + [sg * .12, -.3, 2.35], p + [sg * .15, 0, 2.55], p + [sg * .12, .3, 2.35], p + [sg * .05, .62, 1.6], p + [0, .75, 0]], [(0, .085), (1, .085)], rust(seed=4), nu=7, nv=22); disc(b, p + [sg * .22, 0, 2.1], .24, .12, rust(), ACROSS, n=11)
        for y in (9.6, 10.9): p = H.at(np.array([y]), np.array([.86]), sg)[0]; disc(b, p + [sg * .01, 0, 0], .17, .08, flat('#0f1112'), (0, sg * PI / 2, sg * .25), n=11); ring(b, p + [sg * .04, 0, 0], .19, .035, aged('#7a6a45'), (0, PI / 2, sg * .25), n=14, m=5)
    house(b, -5.0, -2.7, 1.25, 3.0, 5.0, rust('#7a7565', .65), [('side', -3.8, 4.3, .4, .4)]); house(b, -4.6, -2.75, 1.05, 5.05, 6.9, timber('#7a6648', r, along='u'), [('front', x, 6.25, .5, .65) for x in (-.65, 0, .65)] + [('side', y, 6.25, .55, .65) for y in (-4.1, -3.3)], timber('#5d4f3b', r))
    house(b, -11.6, -5.0, 1.35, 3.0, 4.6, rust('#7a7565', .7, 5), [('side', y, 4.0, .32, .32) for y in (-10.6, -9.1, -7.6)], None); funnel(b, (0, -6.7, 4.5), 4.7, .62, rust('#26282a', .55, 6), (.06, .05, 0)); [ring(b, (0, -6.65 - (z - 4.5) * .06, z), .64, .04, rust(), (.06, .05, 0), n=18, m=5) for z in (6.4, 7.9)]; rod(b, (0, -5.85, 4.6), (.1, -6.05, 8.4), .07, aged('#7a6a45'), n=6)
    for sg in (1, -1): lathe(b, (sg * .95, -5.6, 4.6), [(.17, 0), (.17, .9), (.3, 1.1), (.34, 1.4), (.24, 1.3), (.1, .9)], rust(), n=11)
    box(b, (0, -10.2, 4.85), (1.3, 1.6, .5), timber('#6d5c42', r, along='u'), taper=(.45, 1)); winch(b, (0, -1.3, 3.75), .95, rust(seed=9)); box(b, (0, 3.6, 3.4), (1.7, 1.9, .55), rust('#5b5546')); box(b, (0, 3.6, 3.55), (1.4, 1.6, .35), flat('#0f0e0d')); box(b, (0, 6.7, 3.65), (1.2, 1.0, .4), rust())
    m = timber('#7a664b', r); stick(b, (0, 7.9, 3), (.1, 7.6, 12.2), .2, m, .13, n=9); stick(b, (0, -12.6, 3.5), (-.1, -13.0, 9.4), .15, m, .1, n=8); stick(b, (.05, 7.6, 4.8), (.8, .6, 7.2), .11, m, .08, n=7); [stick(b, H.at(np.array([7 + k]), np.array([1.]), sg)[0], (.1, 7.6, 11.6), .02, aged('#4a4438'), n=4) for sg in (1, -1) for k in (0, 1.1)]; stick(b, (0, 15.4, 6.6), (.1, 7.6, 11.6), .02, aged('#4a4438'), n=4); winch(b, (0, 13.2, 6.45), .42, rust())
    rails(b, [(-1.25, -11.5, 4.65), (-1.25, -7.6, 4.65)], .8, .03, rust(), seed=3); rails(b, [(1.25, -11.5, 4.65), (1.25, -7.6, 4.65)], .8, .03, rust(), seed=4)
    n0 = len(b.hard.parts)
    for i in range(9): q = r.random() * PI; c = np.array([-(3.8 + r.random() * 1.8), 4 + (r.random() - .5) * 7, .12]); R = turned(.1 * r.random(), .15 * r.random(), q); w, l = .4 + .5 * r.random(), .6 + r.random(); grid(b, np.array([[R @ [sx * w, sy * l, .08 * math.sin(3 * sx + 2 * sy)] + c for sy in (-1, -.4, .4, 1)] for sx in (-1, -.3, .3, 1)]), rust(seed=i), pits())
    lathe(b, (-4.6, -3, .35), [(0, -.5), (.35, -.5), (.35, .5), (0, .5)], rust(), (PI / 2, 0, .4), n=12); lie(b, n0)
    grow(b, 95, [('finger', ['#d8d4c6', '#cf8f52', '#ddd6c8'], .42), ('anemone', ['#ddd6ca', '#c98f62', '#d9c9b0'], .42), ('weed', ['#6b3a37', '#7b4a3c'], .4), ('lump', ['#b98d4f', '#a65f42'], .35)], 7, low=1.8)
    return done(b, 'steam-trawler', heel=.11, film=[('#6d4a44', .22, .9), ('#8f8b78', .2, .5)], silt=('#a59a80', .5), foot=.7, bed=1.)


@life('cargo-ship')
def _():
    # The front part of a cargo steamer of the 1920s to 1940s, 36 m long and 14 m wide, torn off behind the first hold: anchors, a raised bow deck, a mast with loading booms, hatches and winches.
    b = Body(); r = np.random.default_rng(51); H = Hull([(-18, 6.9, 10.2, 0, 5.0), (-8, 6.9, 10.3, 0, 4.8), (0, 6.5, 10.6, 0, 4.0), (7, 5.0, 11.2, 0, 2.9), (13, 2.4, 12.1, .05, 2.1), (17.6, .14, 13.0, .3, 1.8)], bow=1.8, over=.2)
    torn = lambda a, s: -14.5 + 6 * noise(np.array([[a * 3.5, s * 3., 2.]]), 1., 4)[0] + 2 * noise(np.array([[a * 12, s * 3., 5.]]), 1., 4)[0]
    keep = lambda y, a, s: y > torn(a, s) and not (s < 0 and ((y + 1.5) / 2.6)**2 + ((a - .62) / .13)**2 < 1) and fbm(np.array([[y * .22, a * 3, s * 5.]]), 1., 27)[0] < .75
    planks(b, H, 13, plate(lambda a: '#5a3029' if a < .56 else '#2f3436'), thick=.05, keep=keep, cuts=6, a0=.04, seed=2, ny=5, ragged=1.6, bump=rivets, lap=.015)
    ribs(b, H, np.arange(-17.4, 16.4, 1.25), rust(seed=2), r=.1, inset=.06, reach=lambda y, s: 1. if y > -11 else .35 + .6 * noise(np.array([[y * 2, s * 9., 0.]]), 1.)[0], a0=.15, n=9)
    beam(b, (0, 16.8, .3), (0, 18.9, 13.1), .16, .3, rust(), up=(0, 1, 0)); beam(b, (0, -17.5, .1), (0, 16.4, .15), .5, .4, rust())
    def deck(y0, y1, z, seed, hatch=None, paint='#5b5148', nx=13, ny=22, inset=.05, hole=.72, dip=0):
        ys = np.linspace(y0, y1, ny); X = np.linspace(-1, 1, nx)  # plates, two rows of cells at a time, so that a deck can have holes
        for i in range(0, nx - 1, 2):
            run = []
            for j in range(0, ny - 1, 3):
                ym = ys[min(j + 1, ny - 1)]; xm = X[i + 1] * half(H, ym, z(ym))
                if (hatch and abs(xm) < hatch[0] and hatch[1] < ym < hatch[2]) or noise(np.array([[xm * .3, ym * .3, seed]]), 1.)[0] > hole: continue
                k = slice(j, min(j + 4, ny)); P = np.array([[(X[i + q] * (half(H, y, z(y)) - inset), y, z(y) + .12 * (1 - X[i + q]**2)) for y in ys[k]] for q in (0, 1, 2)])
                grid(b, np.concatenate([P, P[::-1] - [0, 0, .05]]), rust(paint, .65, seed=i + j), pits())
    main = lambda y: 9.2 + .004 * max(0, y)**2
    deck(-14, 9.4, main, 4., (2.7, -10.6, -2.6)); deck(9.2, 17.2, lambda y: 11.75 + .012 * (y - 9)**2 * 1.2, 7., None, '#6a5a48', hole=.8, ny=10); deck(-16.5, 8, lambda y: 5.2, 9., (2.7, -10.6, -2.6), hole=.6)
    for y in np.arange(-15, 9, 1.9): z = main(y) - .2; w = half(H, y, z) - .08; [beam(b, (sg * w, y, z), (sg * (2.8 if -10.6 < y < -2.6 else 0), y, z - (.0 if y > -12 else 1.2)), .14, .3, rust(seed=int(y) % 6)) for sg in (1, -1)]
    w = half(H, 9.3, 10.4); box(b, (0, 9.3, 10.7), (2 * w - .15, .08, 2.5), rust('#6d6a5e', .7), bevel=.02); [box(b, (x, 9.24, 10.45), (.8, .1, 1.8), flat('#0d0f10')) for x in (-2.3, 2.3)]
    for a, e in (((-2.8, -10.7), (2.8, -10.7)), ((2.8, -10.7), (2.8, -2.5)), ((2.8, -2.5), (-2.8, -2.5)), ((-2.8, -2.5), (-2.8, -10.7))): beam(b, (*a, 9.75), (*e, 9.75), .1, 1.0, rust('#5b5148'))
    for i in range(3): beam(b, (-2.8, -9 + i * 2.4, 10.1), (2.8 if i != 1 else 1, -9 + i * 2.4 + .2, 10.1 - (0 if i != 1 else 3)), .2, .35, rust(seed=i))
    iron = rust('#8a7a55', .7, 3); lathe(b, (0, .2, 9.1), [(.55, 0), (.5, .3), (.42, 5), (.33, 11.5), (.33, 11.6), (0, 11.6)], iron, (-.03, .05, 0), n=13); beam(b, (-2.6 + .5, .0, 17.6), (2.6 + .5, 0, 17.6), .5, .28, iron); box(b, (0, .2, 9.7), (3.8, 2.6, 1.5), rust('#6d6a5e', .7))
    for sg in (1, -1): stick(b, (sg * 1.3, -.9, 10.6), (sg * (3.6 if sg > 0 else 1.6), -11.5, 13.6 if sg > 0 else 10.6), .19, iron, .12, n=8); winch(b, (sg * 1.9, 2.4, 10.1), .8, rust(seed=4)); stick(b, (.5 + sg * 2, 0, 17.6), (sg * (3.6 if sg > 0 else 1.6), -11.3, 13.5 if sg > 0 else 10.7), .025, aged('#3d2c22'), n=4); [stick(b, (sg * half(H, y, 10.2), y, 10.4), (.5, .1, 17.4), .03, aged('#3d2c22'), n=4) for y in (-1.6, 2.6)]
    box(b, (0, 5.9, 9.8), (3.2, 3.0, .9), rust('#5b5148')); box(b, (0, 5.9, 10.1), (2.8, 2.6, .45), flat('#0d0f10')); winch(b, (0, 13.2, 12.9), 1.1, rust(seed=8))
    for sg in (1, -1):
        top = [H.at(np.array([y]), np.array([1.]), sg)[0] for y in np.linspace(-9, 17.4, 14)]; [beam(b, p, q, .2, .1, rust()) for p, q in zip(top, top[1:])]; rails(b, [t + [-sg * .1, 0, 0] for t in top[9:]], 1.0, .04, rust(), seed=8 + sg, lost=.15)
        q = H.at(np.array([14.1]), np.array([.83]), sg)[0]; ring(b, q, .42, .13, rust(), (0, PI / 2 - sg * .25, sg * .35), n=16, m=7); anchor(b, q + np.array([sg * .3, .15, -2.4]), 2.3, rust(seed=6), (0, 0, sg * .3 + PI / 2)); [disc(b, (sg * (1.0 + k * .7), 14.9, 12.75), .2, .6, rust(), n=10) for k in (0, 1)]
        for y in (10.4, 12.0): p = H.at(np.array([y]), np.array([.86]), sg)[0]; disc(b, p, .22, .08, flat('#0d0f10'), (0, sg * PI / 2, sg * .3), n=11)
    b.hard.tube([(-3.4, 14.0, 9.2), (-4.1, 14.2, 5), (-4.9, 13.4, 1.0), (-6.2, 10, .75), (-7.2, 6, .8)], [(0, .12), (1, .12)], rust(seed=5), nu=6, nv=40); b.hard.parts[-1]['bump'] = lambda p, u, v: np.abs(np.sin(v * 130)); beam(b, (-5.5, -12.4, 5.2), (5.8, -12.6, 5.2), .1, 4.5, rust('#5b5148', .8)) if False else None
    n0 = len(b.hard.parts)
    for i in range(20): q = r.random() * PI; s = 1 if i % 2 else -1; c = np.array([s * r.random() * 9, -14 - r.random() * 6, .3 + .3 * r.random()]); R = turned(.5 * r.random(), .5 * r.random(), q); w, l = .6 + .8 * r.random(), 1 + r.random() * 1.4; grid(b, np.array([[R @ [sx * w, sy * l, .2 * math.sin(3 * sx + 2 * sy + i)] + c for sy in (-1, -.4, .4, 1)] for sx in (-1, -.3, .3, 1)]), rust(seed=i), pits())
    for i in range(8): s = 1 if i % 2 else -1; q = r.random() * PI; c = np.array([s * (3 + r.random() * 5), -14 - r.random() * 5, .5]); d = np.array([math.cos(q), math.sin(q), .1]) * (1 + r.random() * 1.8); beam(b, c - d, c + d, .15, .3, rust(seed=i))
    lie(b, n0); grow(b, 130, [('rusticle', ['#8a4a26', '#6d3820', '#a0592c'], 1.5), ('rusticle', ['#8a4a26', '#5d3020', '#9a5a30'], 1.1), ('anemone', ['#ddd5c8', '#cf9d8a'], .5), ('tube', ['#d9d2c0'], .5)], 6, low=2.5, side=.9)
    return done(b, 'cargo-ship', heel=-.07, film=[('#8d5a33', .3, .4)], silt=('#a89d86', .6), foot=1.3, bed=1.6)


# --- aeroplanes ------------------------------------------------------------------------------------------------
def fuselage(b, secs, paint, nu=33, nv=60, vee=0., bump=None):
    """A body with round sections. secs: (y, half width, top, bottom, height of the widest part). vee: 1 gives the under side a sharp keel, like a boat."""
    q = np.array(sorted(secs), float); y = np.linspace(q[0, 0], q[-1, 0], nv); w, t, d, m = [curve(list(zip(q[:, 0], q[:, i])), y) for i in (1, 2, 3, 4)]; a = np.linspace(0, 2 * PI, nu)[:, None]; s, c = np.sin(a), np.cos(a)
    k = np.abs(a - PI) / (PI / 2); low = c < 0; keel = m + (d - m) * np.clip(1 - k, 0, 1)**(.8); z = np.where(low, m + c * (m - d) * (1 - vee) + (keel - m) * vee, m + c * (t - m)); x = s * w; x = np.where(low, x * (1 - vee) + np.sign(s) * w * np.clip(k, 0, 1)**.75 * vee, x)
    return grid(b, np.stack([x, np.broadcast_to(y, x.shape), z], -1), paint, bump)


def wing(b, secs, paint, n=19, bump=None):
    """A wing or fin through sections: (leading edge, chord, thickness, the way that is up)."""
    u = np.linspace(0, 2 * PI, n); c = (1 - np.cos(u)) / 2; h = np.sign(np.sin(u)) * (1.48 * np.sqrt(np.maximum(c, 0)) - .63 * c - 1.76 * c**2 + 1.42 * c**3 - .51 * c**4) / .5; P = []
    for le, ch, th, up in secs: up = np.array(up, float); P.append(np.array(le, float) + np.array([0, -1, 0]) * c[:, None] * ch + up * h[:, None] * th / 2)
    ends = lambda q: np.broadcast_to(q.mean(0), q.shape); return grid(b, np.stack([ends(P[0])] + P + [ends(P[-1])], 1), paint, bump)


def tin(colour='#8f9698', dirt='#5f665c', holes=.0, lines=((0, .6), (1, .8)), stripes=(), marks=None, seed=0):
    """Aluminium skin: dull, stained, with the joins between its sheets, and torn places. marks(p): how dark a window or gap is there, 0 to 1."""
    C, D = hexc(colour), hexc(dirt)
    def f(p, u, v):
        n = fbm(p, .9, 3 + seed) * .6 + fbm(p, 5, 7 + seed, 3) * .4; c = mix(np.broadcast_to(C, p.shape), D, sstep(.42, .66, n) * .75); c = mix(c, hexc('#cfd2cc'), sstep(.6, .72, fbm(p, 2.6, 13 + seed)) * .25)
        for ax, w in lines: e = np.abs((p[..., ax] / w) % 1 - .5) * 2; c = c * (1 - .4 * sstep(.955, .985, e))[..., None]
        if holes: c = mix(c, hexc('#0c1012'), sstep(.735 - holes, .75 - holes, fbm(p, 1.15, 29 + seed, 5)))
        return mix(c, hexc('#0d1114'), marks(p)) if marks else c
    return f


sheets = lambda w=.6: (lambda p, u, v: .5 - .4 * sstep(.95, .99, np.abs((p[..., 1] / w) % 1 - .5) * 2) - .3 * sstep(.95, .99, np.abs((p[..., 0] / (w * 1.4)) % 1 - .5) * 2) + .2 * fbm(p, 3, 3, 3))
rect = lambda a, a0, a1, z, z0, z1, e=.02: sstep(a0 - e, a0, a) * (1 - sstep(a1, a1 + e, a)) * sstep(z0 - e, z0, z) * (1 - sstep(z1, z1 + e, z))


def radial(b, c, r, long, cowl, prop, blades=3, span=1.7, bend=.0, turn=(0, 0, 0), seed=1, n=9):
    """A star-shaped engine in its round cowling, with a propeller. bend: how far the blades were bent back."""
    R = turned(*turn); c = np.array(c, float); T = lambda q: c + np.asarray(q, float) @ R.T; n0 = len(b.hard.parts); o = np.zeros(3)
    lathe(b, o, [(r * .55, -long), (r * .93, -long * .75), (r, -long * .3), (r * .97, -.06), (r * .86, 0), (r * .8, -.03), (r * .82, -long * .3), (r * .5, -long * .5), (0, -long * .5)], cowl, ALONG, n=24)
    lathe(b, o, [(r * .4, -long * .45), (r * .36, -long * .1), (r * .2, .02), (r * .13, .1), (r * .13, .3), (0, .32)], aged('#5f6362', '#5a3c2a', .4), ALONG, n=14)
    for i in range(n): a = i * 2 * PI / n; e = np.array([math.cos(a), 0, math.sin(a)]); rod(b, e * r * .33 - [0, long * .22, 0], e * r * .8 - [0, long * .22, 0], r * .14, aged('#4c4a47', '#6d4a33', .5), n=7)
    g = np.random.default_rng(seed); a0 = g.random() * 2
    for i in range(blades):
        a = a0 + i * 2 * PI / blades; e = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-math.sin(a), 0, math.cos(a)]); f = np.linspace(0, 1, 9); k = bend * (.6 + .6 * g.random()); ce = e * (.1 + f * span)[:, None] * (1 - .25 * k * f[:, None]) + np.array([0, .22, 0]) - np.array([0, 1, 0]) * (k * f**2.2 * span * .75)[:, None]
        w = curve([(0, .06), (.15, .07), (.45, .15), (.8, .14), (1, .03)], f) * span / 1.7; tw = 1.0 - .8 * f; d = s * np.cos(tw)[:, None] + np.array([0, 1, 0]) * np.sin(tw)[:, None]; q = np.array([0, 1, 0]) * .02; grid(b, np.stack([ce - d * w[:, None], ce + q, ce + d * w[:, None], ce - q, ce - d * w[:, None]]), prop)
    for q in b.hard.parts[n0:]: q['P'] = T(q['P'])


@life('seaplane')
def _():
    # A twin-engined flying boat of the 1930s and 1940s, 19.5 m long, its wing (32 m across when whole) high on a pylon. The outer half of the left wing has broken off and lies on the seabed.
    b = Body(); r = np.random.default_rng(61)
    def dark(p): y, z, x = p[..., 1], p[..., 2], np.abs(p[..., 0]); return np.maximum.reduce([rect(y, 5.05, 6.6, z, 2.35, 2.85) * (np.abs((y / .52) % 1 - .5) < .42), rect(y, -.5, -.1, z, 1.9, 2.3), rect(y, 1.6, 2., z, 1.9, 2.3), rect(y, 3.4, 3.8, z, 1.9, 2.3)])
    skin = tin('#666f74', '#4f5a55', .05, ((1, .75),), marks=dark, seed=1)
    fuselage(b, [(-9.9, .08, 3.35, 2.85, 3.1), (-7.5, .55, 3.1, 1.95, 2.6), (-4.5, 1.15, 3.0, 1.1, 2.2), (-1.5, 1.5, 3.0, .5, 1.9), (-1.0, 1.52, 3.0, .12, 1.85), (2, 1.56, 3.0, 0, 1.7), (5, 1.42, 2.9, .12, 1.65), (6.8, 1.15, 2.6, .45, 1.6), (8.3, .92, 2.3, .72, 1.58), (9.0, .68, 2.15, .95, 1.6), (9.4, .42, 1.98, 1.2, 1.6), (9.65, .06, 1.7, 1.52, 1.6)], skin, nu=37, nv=80, vee=.75, bump=sheets(.75))
    lathe(b, (0, 7.7, 2.2), [(.62, -.2), (.62, .1), (.5, .45), (.25, .62), (0, .66)], aged('#5d6b6b', '#20282a', .5), n=16)  # the front turret
    for sg in (1, -1): b.hard.ball((sg * 1.12, -3.3, 2.35), [.62, 1.25, .62], aged('#66787a', '#2a3436', .5, 1.5) if sg > 0 else aged('#1a2122', '#5f6d6a', .3), nu=16, nv=12); [ring(b, (sg * 1.12, -3.3 + k, 2.35), .62 * math.sqrt(1 - (k / 1.25)**2), .03, aged('#6b7272'), (PI / 2, 0, 0), n=16, m=4) for k in (-.6, 0, .6)]
    fuselage(b, [(-1.6, .1, 4.9, 2.8, 3.6), (-.8, .5, 4.95, 2.8, 3.6), (1.2, .62, 4.95, 2.8, 3.6), (2.6, .5, 4.9, 2.8, 3.6), (3.2, .1, 4.8, 2.8, 3.6)], skin, nu=17, nv=16)
    up = (0, 0, 1); wskin = tin('#6a7377', '#525c56', .06, ((0, .9), (1, 1.1)), seed=4); zc = 4.95
    wing(b, [((-8.3, 2.9, zc), 4.4, .72, up), ((-6.6, 2.9, zc), 4.5, .78, up), ((0, 2.95, zc), 4.5, .8, up), ((6.6, 2.9, zc), 4.5, .78, up)] + [((6.6 + 9.3 * t, 2.9 - 1.0 * t, zc + .12 * t), 4.5 - 2.6 * t, .78 - .55 * t, up) for t in (.35, .7, .95)] + [((15.95, 1.5, zc + .12), 1.0, .1, up)], wskin, n=23, bump=sheets(.9))
    for i in range(6): y = 2.6 - i * .75; stick(b, (-8.2, y, zc + .12), (-8.8 - r.random() * .9, y - .2, zc - .1 + .4 * r.random()), .05, tin(), n=5)  # torn ends of the frame
    for sg in (1, -1):
        for y in (1.9, -.4): stick(b, (sg * 1.35, y - .1, 2.5), (sg * 5.2, y, zc - .3), .075, tin('#6a7377'), n=8)
        fuselage(b, [(0, .06, zc + .25, zc - .35, zc), (1.4, .4, zc + .42, zc - .5, zc), (3.2, .66, zc + .66, zc - .64, zc)], wskin, nu=19, nv=12); [q.__setitem__('P', q['P'] + [sg * 2.75, 0, 0]) for q in b.hard.parts[-1:]]
        radial(b, (sg * 2.75, 4.25, zc), .74, 1.25, tin('#6f787b', '#4a4f49', .03), aged('#3a3d3d', '#8a8f8c', .3), 3, 1.75 if sg > 0 else 1.75, bend=.05 if sg > 0 else .35, seed=3 + sg)
    fin = tin('#6a7377', '#525c56', .05, ((2, .8),), seed=6); wing(b, [((0, -6.6, 2.9), 2.9, .3, (1, 0, 0)), ((0, -7.0, 3.6), 2.9, .3, (1, 0, 0)), ((0, -7.5, 5.2), 2.4, .24, (1, 0, 0)), ((0, -8.0, 6.2), 1.6, .14, (1, 0, 0)), ((0, -8.5, 6.5), .7, .05, (1, 0, 0))], fin, n=15)
    wing(b, [((-4.5, -8.2, 4.35), .8, .06, up), ((-4.0, -7.7, 4.35), 1.6, .13, up), ((0, -7.2, 4.35), 2.5, .22, up), ((4.0, -7.7, 4.35), 1.6, .13, up), ((4.5, -8.2, 4.35), .8, .06, up)], fin, n=15)
    n0 = len(b.hard.parts); wing(b, [((0, 0, 0), 4.3, .7, up), ((2.6, -.35, .02), 3.6, .55, up), ((5.2, -.7, .04), 2.7, .4, up), ((7.0, -.95, .05), 2.0, .22, up), ((7.5, -1.4, .05), 1.0, .08, up)], tin('#6a7377', '#525c56', .09, ((0, .9), (1, 1.1)), seed=9), n=19, bump=sheets(.9))
    for q in b.hard.parts[n0:]: q['P'] = (q['P'] * [-1, 1, 1]) @ turned(.12, -.07, .75).T + [-8.6, 4.6, .55]
    for i in range(9): q = r.random() * PI; c = np.array([-6 - r.random() * 5, -4 + r.random() * 6, .1]); R = turned(.3 * r.random(), .3 * r.random(), q); w, l = .25 + .5 * r.random(), .4 + .6 * r.random(); grid(b, np.array([[R @ [sx * w, sy * l, .12 * math.sin(3 * sx + 2 * sy + i)] + c for sy in (-1, 0, 1)] for sx in (-1, 0, 1)]), tin(seed=i))
    lie(b, n0); grow(b, 70, [('lump', ['#a8563a', '#8a6a4a', '#b8925a', '#7a5a6a'], .3), ('fan', ['#b9a25a', '#8a5a3a'], .45), ('anemone', ['#d8cfc0', '#b87a5a'], .28), ('weed', ['#6d6a3a', '#7a4a44'], .3)], 6, low=1.6, side=.4)
    return done(b, 'seaplane', heel=.06, pitch=-.03, film=[('#7a6a5a', .22, .7), ('#6f7355', .2, 1.)], silt=('#a89d84', .55), foot=.7, bed=.8, rough=.7)


@life('propeller-aeroplane')
def _():
    # A small twin-engined aeroplane of the kind built from the 1930s to the 1960s, 10.4 m long and 14.5 m across, with two tail fins. It came down on its belly, and its propellers are bent back.
    b = Body(); r = np.random.default_rng(71)
    def dark(p):
        y, z, x = p[..., 1], p[..., 2], p[..., 0]; w = rect((y + .25) % .92, .18, .74, z, 1.12, 1.52) * (y > -1.6) * (y < 2.1); door = rect(y, -2.75, -2.0, z, .5, 1.6) * (x < 0); pane = rect(y, 2.45, 3.35, z, 1.22, 1.72) * (np.abs(((y - 2.45) / .45) % 1 - .5) < .43); return np.maximum.reduce([w, door, pane])
    skin = tin('#6e7574', '#56583f', .03, ((1, .7),), marks=dark, seed=2)
    fuselage(b, [(-5.1, .06, 1.35, 1.05, 1.2), (-4, .3, 1.42, .72, 1.1), (-2, .6, 1.72, .32, 1.0), (.5, .7, 1.82, .1, .95), (2.2, .7, 1.85, .05, .92), (3.0, .66, 1.66, .08, .88), (3.7, .52, 1.25, .18, .74), (4.6, .3, 1.0, .35, .68), (5.05, .06, .75, .55, .65)], skin, nu=33, nv=70, bump=sheets(.7))
    beam(b, (0, 3.36, 1.35), (0, 2.6, 1.86), .05, .05, skin); up = (0, 0, 1); ws = tin('#6e7574', '#56583f', .05, ((0, .62), (1, .9)), seed=5)
    wing(b, [((-7.2, .75, .72), .55, .05, up), ((-6.9, 1.05, .7), 1.25, .13, up), ((-4.2, 1.75, .5), 1.95, .27, up), ((-2.2, 2.2, .36), 2.6, .38, up), ((0, 2.3, .34), 2.9, .42, up), ((2.2, 2.2, .36), 2.6, .38, up), ((4.2, 1.75, .5), 1.95, .27, up), ((5.6, 1.4, .6), 1.6, .19, up)], ws, n=21, bump=sheets(.62))
    for i in range(4): y = 1.15 - i * .36; stick(b, (5.55, y, .6), (5.95 + r.random() * .5, y - .1, .55 + .15 * r.random()), .025, tin(), n=5)
    for sg in (1, -1):
        fuselage(b, [(-1.6, .05, .72, .45, .58), (-.3, .36, .95, .12, .55), (1.5, .5, 1.05, .02, .55), (2.7, .52, 1.08, .02, .56)], ws, nu=21, nv=16); b.hard.parts[-1]['P'] = b.hard.parts[-1]['P'] + [sg * 1.95, 0, 0]
        radial(b, (sg * 1.95, 3.5, .56), .58, 1.0, tin('#6e7574', '#5a5a48', .02), aged('#494b48', '#9a9d98', .35), 2, 1.15, bend=.75, seed=4 if sg > 0 else 6)
        wing(b, [((sg * 2.2, -3.75, .55), .7, .06, (1, 0, 0)), ((sg * 2.2, -3.5, .95), 1.25, .12, (1, 0, 0)), ((sg * 2.2, -3.55, 1.5), 1.3, .12, (1, 0, 0)), ((sg * 2.2, -3.9, 2.1), .8, .06, (1, 0, 0)), ((sg * 2.2, -4.2, 2.25), .3, .02, (1, 0, 0))], ws, n=15)
    wing(b, [((-2.25, -3.7, 1.32), 1.0, .1, up), ((0, -3.6, 1.34), 1.15, .13, up), ((2.25, -3.7, 1.32), 1.0, .1, up)], ws, n=15)
    n0 = len(b.hard.parts); wing(b, [((0, 0, 0), 1.6, .19, up), ((1.3, -.3, 0), 1.2, .12, up), ((1.7, -.7, 0), .5, .04, up)], ws, n=17); b.hard.parts[-1]['P'] = b.hard.parts[-1]['P'] @ turned(.05, .06, -.9).T + [6.4, -.6, .14]
    for i in range(6): q = r.random() * PI; c = np.array([-1.5 - r.random() * 3, -3.2 + r.random() * 2.5, .1]); R = turned(.3 * r.random(), .3 * r.random(), q); w, l = .15 + .25 * r.random(), .3 + .3 * r.random(); grid(b, np.array([[R @ [sx * w, sy * l, .06 * math.sin(3 * sx + 2 * sy + i)] + c for sy in (-1, 0, 1)] for sx in (-1, 0, 1)]), tin(seed=i))
    lie(b, n0); grow(b, 120, [('lump', ['#a5803f', '#8a5a3a', '#8d6f7a', '#a08a5a'], .2), ('fan', ['#7d5a86', '#8f7a45'], .34), ('weed', ['#6f7f45', '#7f7a45'], .22), ('tube', ['#96705a', '#a9803d'], .24)], 3, low=.5)
    return done(b, 'propeller-aeroplane', heel=-.05, film=[('#6f7048', .5, 1.4), ('#80605a', .3, 1.8)], silt=('#d3c7a6', .55), foot=.25, bed=.4, k=1.6, rough=.7)


# --- on wheels ---------------------------------------------------------------------------------------------------
@life('steam-locomotive')
def _():
    # A Russian goods engine with eight coupled wheels (0-8-0), like class O of 1890 to 1928, 9.7 m long without its tender. It lies as it slid down the bank, half on its side.
    b = Body(); r = np.random.default_rng(81); iron = rust(seed=1); blk = rust('#2b2c2c', .6, 3, 1.6); grn = rust('#39433a', .62, 5, 1.6)
    lathe(b, (0, 0, 2.3), [(0, -2.4), (.8, -2.4), (.8, -1.5), (.76, -1.45), (.76, 2.9), (.8, 2.92), (.8, 4.0), (.77, 4.05), (0, 4.05)], grn, ALONG, n=32); [ring(b, (0, y, 2.3), .775, .022, iron, (PI / 2, 0, 0), n=30, m=5) for y in (-1.1, .1, 1.3, 2.4)]
    disc(b, (0, 4.1, 2.3), .62, .12, blk, ALONG, n=24); rod(b, (0, 4.1, 2.3), (0, 4.34, 2.3), .06, iron); [beam(b, (0, 4.24, 2.3), (.3 * math.cos(a), 4.24, 2.3 + .3 * math.sin(a)), .05, .04, iron, up=(0, 1, 0)) for a in (.6, 2.7)]; [beam(b, (-.1, 4.19, 2.3 + z), (.8, 4.15, 2.3 + z), .07, .04, iron, up=(0, 1, 0)) for z in (-.25, .25)]
    lathe(b, (0, 3.45, 3.0), [(.44, 0), (.27, .16), (.24, .3), (.25, 1.25), (.34, 1.42), (.36, 1.5), (.3, 1.52), (.22, 1.4), (.2, .3), (0, .3)], blk, n=20)
    lathe(b, (0, 1.75, 2.98), [(.42, 0), (.36, .14), (.35, .55), (.3, .74), (.16, .86), (0, .88)], grn, n=20); lathe(b, (0, .2, 2.98), [(.36, 0), (.31, .1), (.31, .42), (.26, .56), (0, .6)], blk, n=18); lathe(b, (0, -1.15, 3.0), [(.2, 0), (.2, .3), (.1, .34), (.1, .55), (0, .56)], iron, n=12)
    box(b, (0, -1.7, 1.45), (1.25, 1.7, 1.5), blk); beam(b, (-.52, -4.7, 1.12), (-.52, 4.5, 1.12), .06, .6, iron); beam(b, (.52, -4.7, 1.12), (.52, 4.5, 1.12), .06, .6, iron)
    beam(b, (-1.45, 4.55, 1.1), (1.45, 4.55, 1.1), .14, .42, rust('#6d3a2f', .7)); [(rod(b, (x, 4.6, 1.12), (x, 4.95, 1.12), .09, iron, n=10), disc(b, (x, 4.98, 1.12), .23, .06, iron, ALONG, n=18)) for x in (-.88, .88)]; ring(b, (0, 4.75, 1.0), .1, .03, iron, ACROSS, n=12, m=5)
    for sg in (1, -1):
        for i, y in enumerate((2.0, .72, -.56, -1.84)):
            wheel(b, (sg * .78, y, .62), .62, .14, iron, rust(seed=i + 2), spokes=11, hub=.2, rings=.17, n=28); a = 1.0 + .3; m = np.array([sg * .92, y + .3 * math.cos(a), .62 - .3 * math.sin(a)]); disc(b, m, .1, .16, iron, ACROSS, n=9); e = np.array([0, -math.cos(a), math.sin(a)]); P = [np.array([sg * .84, y, .62]) + e * .5 + np.array([0, math.sin(a) * k, math.cos(a) * k]) for k in (-.3, .3)]; beam(b, P[0], P[1], .1, .2, iron, up=(1, 0, 0))
        off = np.array([.3 * math.cos(1.3), -.3 * math.sin(1.3)]); beam(b, (sg * 1.0, 2.0 + off[0], .62 + off[1]), (sg * 1.0, -1.84 + off[0], .62 + off[1]), .06, .13, iron)
        lathe(b, (sg * 1.12, 3.35, .82), [(0, -.55), (.36, -.55), (.36, -.47), (.31, -.45), (.31, .45), (.36, .47), (.36, .55), (.14, .57), (.12, .66), (0, .66)], blk, ALONG, n=18); box(b, (sg * 1.12, 3.35, 1.28), (.5, .8, .34), blk); rod(b, (sg * 1.12, 2.8, .82), (sg * 1.12, 2.2, .82), .05, iron); beam(b, (sg * 1.12, 2.25, .82), (sg * 1.1, -.56 + off[0], .62 + off[1]), .07, .15, iron); [beam(b, (sg * 1.12, 2.85, .82 + z), (sg * 1.12, 1.6, .82 + z), .09, .06, iron) for z in (-.16, .16)]; beam(b, (sg * 1.18, 2.0, 1.35), (sg * 1.18, .72 , .95), .04, .09, iron)
        for p, q in ((4.4, 1.2), (1.15, -2.3)): beam(b, (sg * 1.15, p, 1.5), (sg * (1.15 if q > 0 or sg > 0 else 1.25), q, 1.5 if q > 0 or sg > 0 else 1.3), .56, .05, blk)
        rod(b, (sg * .82, -2.2, 2.7), (sg * .82, 3.9, 2.7), .025, iron, n=6); [rod(b, (sg * .74, y, 2.65), (sg * .84, y, 2.7), .025, iron, n=5) for y in (-1, 1, 3)]; [beam(b, (sg * 1.2, y, 1.5), (sg * 1.2, y, .75), .3, .03, iron, up=(0, 1, 0)) for y in (-3.2,)]; beam(b, (sg * 1.2, -3.4, .8), (sg * 1.2, -3.0, .8), .32, .04, iron)
        # The cab, with an open window
        x = sg * 1.4; cab = rust('#39433a', .68, 9, 1.4)
        for y0, y1, z0, z1 in ((-4.5, -2.3, 1.45, 2.35), (-4.5, -4.25, 2.35, 3.1), (-3.45, -3.25, 2.35, 3.1), (-2.5, -2.3, 2.35, 3.1), (-4.5, -2.3, 3.1, 3.35)): box(b, (x, (y0 + y1) / 2, (z0 + z1) / 2), (.045, y1 - y0, z1 - z0), cab, bevel=.02)
        box(b, (sg * 1.12, -2.32, 2.35), (.5, .045, 1.8), cab, bevel=.02); box(b, (sg * 1.08, -2.29, 2.72), (.3, .06, .5), flat('#0b0c0c'), bevel=.02)
    box(b, (0, -2.32, 3.1), (1.9, .045, .5), blk, bevel=.02); box(b, (0, -3.4, 1.4), (2.8, 2.3, .08), iron); box(b, (0, -2.5, 2.2), (1.4, .1, 1.3), iron); [rod(b, (x, -2.56, z), (x * .8, -2.75, z - .1), .025, aged('#7a6a3c'), n=5) for x, z in ((-.4, 2.6), (.1, 2.75), (.45, 2.5), (-.1, 2.35))]; disc(b, (0, -2.58, 1.95), .22, .06, blk, ALONG, n=12)
    x = np.linspace(-1.55, 1.55, 15); P = np.array([[(q, y, 3.33 + .36 * (1 - (q / 1.55)**2)) for y in (-4.75, -4.2, -3.6, -3., -2.15)] for q in x]); grid(b, np.concatenate([P, P[::-1] - [0, 0, .04]]), rust('#33393a', .7, 4, 1.5), pits())
    lathe(b, (0, 4.35, 3.35), [(0, -.18), (.2, -.18), (.22, .1), (.17, .14), (.15, .02), (0, 0)], blk, ALONG, n=16); beam(b, (0, 4.2, 2.95), (0, 4.3, 3.2), .1, .08, iron); [lathe(b, (x, 4.6, 1.55), [(0, -.12), (.13, -.12), (.14, .08), (.1, .1), (0, 0)], blk, ALONG, n=12) for x in (-1.1, 1.1)]
    n0 = len(b.hard.parts)  # rocks, a bent rail and sleepers that came down with it
    for i in range(12): s = 1 if i % 2 else -1; b.hard.ball((s * (1.9 + r.random() * 1.3), (r.random() - .5) * 9, .05), [.25 + .35 * r.random(), .25 + .35 * r.random(), .2 + .2 * r.random()], aged('#6f6a60', '#57524a', .5), nu=9, nv=7)
    b.hard.tube([(2.4, -4.2, .2), (2.7, -1, .12), (3.1, 2, .3), (2.5, 4.6, .15)], [(0, .06), (1, .06)], rust(), nu=6, nv=22, flat=1.4); [beam(b, (-2.9 + k * .5, -2 + k * 2.6, .1), (-1.7 + k * .3, 0 + k * 2.2, .16), .24, .16, timber('#4d3f31', r)) for k in (0, 1)]; lie(b, n0)
    grow(b, 34, [('lump', ['#5f7a3a', '#66773f', '#57703a'], .16), ('weed', ['#5a6a34', '#66753f'], .16)], 5, low=1.4)
    return done(b, 'steam-locomotive', heel=.3, film=[('#6a6f4c', .26, 1.1), ('#8a8468', .24, 2.)], silt=('#a39a80', .55), foot=-.12, bed=.35, k=1.5)


@life('lorry')
def _():
    # A light Soviet lorry of the 1930s and 1940s, like the GAZ-AA: 5.3 m by 2 m, an upright cab, a narrow bonnet, a wooden load bed with drop sides and double back wheels.
    b = Body(); r = np.random.default_rng(91); body = rust('#4a5542', .55, 2, 2.2); iron = rust(seed=3, scale=2.5); tyre = aged('#2b2a28', '#57534a', .35, 3.); black = flat('#0c0d0d')
    for sg in (1, -1): beam(b, (sg * .4, -2.5, .72), (sg * .36, 2.35, .72), .07, .16, iron); wheel(b, (sg * .72, 1.86, .41), .41, .16, tyre, iron, solid=True, rings=.26, n=26)
    for x in (.62, .84): [wheel(b, (sg * x, -1.58, .41), .41, .17, tyre, iron, solid=True, rings=.26, n=24) for sg in (1, -1)]
    rod(b, (-.8, -1.58, .41), (.8, -1.58, .41), .07, iron); b.hard.ball((0, -1.58, .41), [.2, .19, .2], iron, nu=12, nv=9); beam(b, (-.7, 1.86, .46), (.7, 1.86, .46), .07, .09, iron); rod(b, (0, -1.4, .45), (0, 1.0, .68), .045, iron)
    # Bonnet, radiator and lamps
    sec = lambda y, w, z: np.array([(w * math.sin(a) if abs(math.sin(a)) < .9 else w * np.sign(math.sin(a)), y, z) for a in (0,)]); Y = np.linspace(1.1, 2.18, 6); a = np.linspace(0, 1, 13)
    prof = np.array([(-1, .78), (-1, 1.0), (-1, 1.2), (-.94, 1.29), (-.7, 1.35), (-.35, 1.385), (0, 1.4), (.35, 1.385), (.7, 1.35), (.94, 1.29), (1, 1.2), (1, 1.0), (1, .78)]); G = np.array([[(x * (.46 - .12 * (y - 1.1) / 1.08), y, .78 + (z - .78) * (1.04 - .06 * (y - 1.1))) for y in Y] for x, z in prof]); louvre = lambda p, u, v: body(p, u, v) * (1 - .6 * ((np.abs(p[..., 0]) > .33) & (p[..., 2] > .9) & (p[..., 2] < 1.18) & (p[..., 1] < 1.95) & (p[..., 1] > 1.3) & (np.abs((p[..., 1] / .06) % 1 - .5) < .16)))[..., None]
    grid(b, G, louvre); box(b, (0, 1.6, .98), (.42, .85, .5), iron); box(b, (0, 2.2, 1.06), (.68, .09, .64), rust('#6d6d62', .6, 5, 3.)); box(b, (0, 2.25, 1.05), (.54, .03, .5), lambda p, u, v: np.broadcast_to(hexc('#1b1c1b'), p.shape) * (.6 + .8 * (np.abs((p[..., 2] / .025) % 1 - .5) < .2))[..., None], bevel=.02); lathe(b, (0, 2.2, 1.38), [(.05, 0), (.05, .05), (0, .06)], iron, n=8)
    rod(b, (-.62, 2.16, 1.02), (.62, 2.16, 1.02), .02, iron, n=6); [lathe(b, (x, 2.2, 1.04), [(0, -.14), (.07, -.12), (.12, -.03), (.13, .05), (.115, .055), (.1, -.0), (0, -.03)], rust('#7a7a6a', .5, 4, 4.), ALONG, n=16) for x in (-.5, .5)]
    beam(b, (-.85, 2.6, .55), (.85, 2.62, .55), .04, .1, iron); [beam(b, (x, 2.3, .66), (x, 2.6, .56), .05, .06, iron) for x in (-.35, .35)]
    for sg in (1, -1):  # mudguards that run down into the step
        q = [(2.42, .52), (2.36, .72), (2.2, .87), (1.95, .93), (1.65, .9), (1.38, .74), (1.18, .52), (1.02, .44), (.1, .44)]; P = np.array([[(sg * x, y, z + e) for y, z in q] for x, e in ((.44, .0), (.62, .02), (.8, .01), (.93, -.03))]); grid(b, np.concatenate([P, P[::-1] - [0, 0, .02]]), rust('#39402f', .6, 6, 2.5), pits(9.))
    # The cab: posts, doors, roof; the glass is gone
    cab = body; box(b, (0, .12, 1.3), (1.42, .05, .95), timber('#5f5a44', r, along='u')); box(b, (0, .1, 1.62), (.55, .08, .22), black, bevel=.02); box(b, (0, 1.1, 1.08), (1.36, .04, .56), cab); box(b, (0, .62, .72), (1.3, 1.0, .06), iron); box(b, (0, .42, .98), (1.2, .5, .3), aged('#3f362c', '#54483a', .5)); box(b, (0, .22, 1.3), (1.2, .14, .5), aged('#3f362c', '#54483a', .5))
    for sg in (1, -1):
        x = sg * .72; box(b, (x, .62, 1.02), (.045, .98, .62), cab, bevel=.03) if sg > 0 else box(b, (x - .3, .95, .98), (.7, .045, .62), cab, (0, 0, .35), bevel=.03); [beam(b, (x, y, .75), (x * .97, y - .02, 1.9), .06, .07, cab, up=(0, 1, 0)) for y in (.13, 1.1)]; beam(b, (x * .97, .1, 1.88), (x * .97, 1.12, 1.88), .06, .08, cab)
    beam(b, (-.7, 1.1, 1.86), (.7, 1.1, 1.86), .06, .09, cab); beam(b, (-.7, 1.12, 1.4), (.7, 1.12, 1.4), .05, .06, cab); P = np.array([[(x, y, 1.9 + .07 * (1 - (x / .78)**2) - (.03 if y > 1.1 else 0)) for y in (.05, .4, .8, 1.1, 1.3)] for x in np.linspace(-.78, .78, 9)]); grid(b, np.concatenate([P, P[::-1] - [0, 0, .03]]), rust('#4a5542', .7, 8, 2.), pits(8.))
    ring(b, (-.33, .84, 1.24), .2, .016, black, (-.95, 0, 0), n=22, m=5); rod(b, (-.33, .86, 1.2), (-.33, 1.25, .85), .02, iron, n=6); [beam(b, (-.33 - .19, .84, 1.24), (-.33 + .19, .84, 1.24), .02, .02, iron)]; rod(b, (0, .85, .75), (.03, .68, 1.12), .012, iron, n=5)
    # The load bed
    for i in range(9):
        if i != 6: beam(b, (-.92 + i * .23, -2.66, .98), (-.92 + i * .23, -.02 - (.9 if i == 3 else 0), .98), .215, .035, timber('#6d5d45', r))
    for y in (-2.4, -1.6, -.8, -.15): beam(b, (-1.0, y, .9), (1.0, y, .9), .09, .1, timber('#54472f', r))
    for z in (1.1, 1.27, 1.42):
        beam(b, (1.02, -2.66, z), (1.02, 0, z), .03, .145, timber('#66614a', r)); beam(b, (-1, 0, z), (1, 0, z), .03, .145, timber('#66614a', r), up=(0, 0, 1))
        if z < 1.4: beam(b, (-1, -2.66, z), (1, -2.66, z), .03, .145, timber('#66614a', r))
        beam(b, (-1.02 - (z - 1.0) * .9, -2.6, 1.0 - (z - 1.0) * .75), (-1.02 - (z - 1.0) * .9, -.05, 1.0 - (z - 1.0) * .75), .145, .03, timber('#66614a', r))  # the left side has dropped open
    for y in (-2.3, -1.35, -.4): beam(b, (1.045, y, .95), (1.045, y, 1.5), .03, .06, iron, up=(1, 0, 0))
    n0 = len(b.hard.parts); beam(b, (-1.5, -2.2, .04), (-1.3, -.9, .05), .2, .03, timber('#6d5d45', r)); lie(b, n0)
    grow(b, 34, [('lump', ['#5f7a3a', '#66773f', '#57703a'], .08), ('weed', ['#5a6a34', '#66753f'], .09)], 8, low=.8)
    return done(b, 'lorry', heel=.07, pitch=.03, film=[('#6a6f4c', .28, .9), ('#8a8468', .22, 1.6)], silt=('#a39a80', .6), foot=.16, bed=.22, k=2.6)


@life('motorcycle')
def _():
    # A Soviet single-cylinder motorcycle of about 1950, like the Izh-49: 2.1 m long, spoked wheels, a drop-shaped tank, a sprung saddle and two silencers. It lies on its side.
    b = Body(); r = np.random.default_rng(95); iron = rust(seed=2, scale=5.); blk = rust('#26292a', .5, 4, 5.); chrome = rust('#8a8d88', .55, 6, 6.); tyre = aged('#262523', '#55514a', .35, 6., 40.)
    F, B, zr = np.array([0, .7, .33]), np.array([0, -.69, .33]), .33
    for c in (F, B):
        ring(b, c, .288, .042, tyre, ACROSS, n=34, m=10); ring(b, c, .236, .016, chrome, ACROSS, n=30, m=6); disc(b, c, .065, .085, iron, ACROSS, n=14)
        for i in range(18): a = i * 2 * PI / 18; s = 1 if i % 2 else -1; rod(b, c + [s * .05, .06 * math.cos(a + .5), .06 * math.sin(a + .5)], c + [0, .235 * math.cos(a), .235 * math.sin(a)], .0035, chrome, n=4)
    def guard(c, a0, a1, R, w): t = np.linspace(a0, a1, 16)[:, None]; k = np.linspace(-1, 1, 7)[None]; q = R + .03 * (1 - k**2); P = c + np.stack([np.broadcast_to(k * w, (16, 7)), np.cos(t) * q, np.sin(t) * q], -1); grid(b, np.concatenate([P, P[:, ::-1] * 1 - [0, 0, .004]], 1), blk)
    guard(F, .35, 2.7, .36, .065); guard(B, .3, 3.35, .37, .075)
    tube = lambda pts, rad, p=blk, nv=14: b.hard.tube(pts, [(0, rad), (1, rad)], p, nu=7, nv=nv)
    head = np.array([0, .4, .82]); tube([(0, .36, .86), (0, .44, .7)], .035); tube([(0, .4, .8), (0, .1, .72), (0, -.25, .6)], .02); tube([(0, .43, .7), (0, .33, .4), (0, .2, .2), (0, -.2, .18)], .019)
    for sg in (1, -1):
        tube([(sg * .075, .7, .33), (sg * .078, .53, .66), (sg * .08, .42, .88)], .021, chrome); tube([(sg * .05, -.25, .6), (sg * .09, -.5, .45), (sg * .085, -.69, .33)], .014); tube([(sg * .06, -.1, .2), (sg * .09, -.4, .24), (sg * .085, -.69, .33)], .014); tube([(sg * .05, -.25, .6), (sg * .085, -.5, .6), (sg * .085, -.8, .5)], .011)
        tube([(sg * .05, .22, .5), (sg * .1, .3, .42), (sg * .13, .2, .2), (sg * .15, -.1, .19), (sg * .15, -.3, .2)], .017, chrome, 20); lathe(b, (sg * .15, -.62, .225), [(.016, -.36), (.03, -.33), (.036, -.2), (.036, .22), (.016, .33)], chrome, (-PI / 2 - .04, 0, 0), n=12)
        tube([(0, .4, .9), (sg * .1, .39, .95), (sg * .26, .3, .97), (sg * .36, .2, .95)], .011, chrome); rod(b, (sg * .29, .27, .966), (sg * .385, .175, .945), .017, tyre, n=8); rod(b, (sg * .1, .02, .22), (sg * .26, .02, .22), .018, tyre, n=7)
    # Tank, saddle, engine, lamp
    fuselage(b, [(-.24, .03, .74, .66, .7), (-.15, .075, .8, .63, .7), (.05, .115, .86, .63, .72), (.22, .12, .885, .65, .75), (.34, .085, .87, .7, .78), (.38, .02, .82, .76, .79)], rust('#26292a', .45, 8, 5.), nu=21, nv=20); b.hard.parts[-1]['P'] = b.hard.parts[-1]['P'] + [0, -.0, 0]
    disc(b, (0, .12, .885), .035, .02, chrome, n=12)
    P = np.array([[(w * k, y, .735 + .03 * (1 - k * k) + .035 * ((y + .36) / .2)**2) for y, w in ((-.56, .05), (-.52, .12), (-.44, .145), (-.35, .12), (-.26, .07), (-.17, .03))] for k in np.linspace(-1, 1, 9)]); grid(b, np.concatenate([P, P[::-1] * [1, 1, 1] - [0, 0, .035]]), aged('#33291f', '#5a4a38', .5, 6.)); [lathe(b, (x, -.5, .65), [(.02 + .008 * (i % 2), -.05 + i * .011) for i in range(11)], iron, n=9) for x in (-.08, .08)]
    box(b, (0, -.02, .27), (.19, .36, .2), rust('#6f726e', .45, 9, 5.), bevel=.3); [disc(b, (x, -.0, .27), .085, .03, rust('#7d807c', .4, 3, 6.), ACROSS, n=16) for x in (-.1, .1)]
    for i in range(7): disc(b, (0, .1 + i * .012, .385 + i * .026), .085 - .003 * i, .012, rust('#6f726e', .5, i, 6.), (-.35, 0, 0), n=14)
    lathe(b, (0, .1, .36), [(.055, 0), (.055, .2), (.03, .22), (.012, .26), (0, .26)], iron, (-.35, 0, 0), n=10); rod(b, (0, -.02, .5), (0, -.12, .5), .03, iron, n=8); box(b, (0, -.24, .42), (.14, .14, .18), blk, bevel=.2); beam(b, (.09, -.05, .28), (.075, -.69, .36), .02, .012, iron); beam(b, (.09, -.05, .2), (.075, -.69, .28), .02, .012, iron)
    lathe(b, (0, .49, .8), [(0, -.13), (.05, -.11), (.085, -.04), (.092, .03), (.085, .045), (.075, .02), (0, .03)], blk, ALONG, n=18); lathe(b, (0, -1.0, .52), [(0, -.03), (.03, -.02), (.03, .03), (0, .03)], chrome, ALONG, n=10); box(b, (0, -.68, .72), (.16, .3, .015), iron); tube([(.07, -.55, .66), (.07, -.8, .71)], .007, iron, 5)
    grow(b, 10, [('lump', ['#5f7a3a', '#6d8a48'], .035), ('weed', ['#5a6a34', '#66753f'], .05)], 8)
    return done(b, 'motorcycle', heel=1.12, film=[('#6a6f4c', .24, .9), ('#8a8468', .24, 1.6)], silt=('#a39a80', .5), foot=-.1, bed=.05, k=8., large=True)


# --- not wrecks ----------------------------------------------------------------------------------------------------
@life('megalodon-tooth')
def _():
    # A fossil tooth of Otodus megalodon, 12 cm high: a broad triangle with fine teeth along its edges, a dark band under a two-lobed root, one flat and one rounded side. It lies flat, with its tip to the front.
    b = Body(); nu, nv = 29, 80; yb, tip = -.18, .56
    t = np.linspace(0, 1, nu)  # the outline, from the left corner of the crown over the tip to the right, then back round the root
    E = curve([(0, .39), (.12, .37), (.3, .305), (.55, .2), (.8, .09), (.94, .03), (1, .0)], np.linspace(0, 1, 200)); crown = lambda y: np.interp(np.clip((y - yb) / (tip - yb), 0, 1), np.linspace(0, 1, 200), E)
    y = np.concatenate([np.linspace(-.5, -.2, 16), np.linspace(-.19, tip, nv - 16)]); low = lambda x: -.35 - .14 * np.exp(-((np.abs(x) - .26) / .13)**2) - .01 * np.cos(x * 9)  # the lower edge of the root, with its two lobes
    x = np.linspace(-1, 1, nu)[:, None]; W = np.where(y > -.19, crown(y), .39 + .025 * np.sin(np.clip((y + .5) / .3, 0, 1) * PI)); X = x * W; yy = np.broadcast_to(y, X.shape).copy(); lo = low(X); k = np.clip((yy + .19) / (-.5 + .19), 0, 1); yy = np.where(yy < -.19, -.19 + (lo + .19) * k, yy); saw = .0035 * (-1.)**np.arange(nv) * (np.abs(x) > .985) * (yy > -.17); X = X + saw * np.sign(x)
    body_ = np.clip(1 - np.abs(x)**2.2, 0, 1); th = curve([(-.5, .09), (-.4, .12), (-.27, .135), (-.17, .115), (.1, .08), (.4, .04), (tip, .004)], yy.ravel()).reshape(yy.shape); edge = np.clip(1 - np.clip(k, 0, 1)**9, 0, 1)
    top = th * body_**.75 * edge; bot = -th * .35 * body_**.5 * edge; hole = .02 * np.exp(-((X / .02)**2 + ((yy + .3) / .02)**2)); P = np.concatenate([np.stack([X, yy, top - hole], -1), np.stack([X, yy, bot], -1)[::-1]])
    EN, DK, BR, RT, RD = [hexc(c) for c in ('#6a6257', '#3a3530', '#2b2826', '#8a7860', '#5b4d3c')]
    def paint(p, u, v):
        X, Y = p[..., 0], p[..., 1]; line = -.17 - .075 * (1 - (X / .39)**2) * (p[..., 2] > 0) - .02; n = fbm(p, 7, 3); c = mix(EN * (.8 + .4 * n)[..., None], DK, sstep(.4, .75, fbm(p * [3, .5, 1], 6, 8)) * .7); cr = np.abs(np.sin(X * 60 + 5 * fbm(p, 4, 2))); c = c * (1 - .35 * (cr < .05))[..., None]
        c = mix(c, BR, (1 - sstep(line + .045, line + .055, Y))); root = mix(np.broadcast_to(RT, p.shape), RD, sstep(.35, .7, fbm(p, 9, 5))) * (.7 + .6 * fbm(p, 40, 6, 3))[..., None]; c = mix(c, root, 1 - sstep(line - .006, line + .006, Y)); return mix(c, hexc('#1f1d1c'), sstep(.6, .72, fbm(p, 3.2, 15)) * .55)  # patches of manganese crust
    def relief(p, u, v): line = -.17 - .075 * (1 - (p[..., 0] / .39)**2) * (p[..., 2] > 0) - .02; r = 1 - sstep(line - .006, line + .006, p[..., 1]); return r * fbm(p, 26, 3, 4) * .9 + (1 - r) * (.6 + .12 * fbm(p * [6, .6, 1], 14, 2, 2))
    b.hard.add(P, paint, .9, relief); return thing(b, 'megalodon-tooth', rough=.42, bump=.8)


@life('triggerfish-nest', 'x')
def _():
    # The nest of a yellowmargin triggerfish: a wide bowl fanned clean in the sand, with a low rim of coral rubble that the fish has pushed aside.
    n, m = 200, 60; a = np.linspace(0, 2 * PI, n)[:, None]; R = np.linspace(0, .5, m)[None]; q = np.stack([np.cos(a) * R, np.sin(a) * R, 0 * a * R], -1); out = 1 + .1 * (fbm(q / np.maximum(R, .02)[..., None] * .5 + 7, 1.6, 3) - .5); r = R / out
    z = .06 * np.exp(-((r - .33) / .06)**2) * (.75 + .5 * fbm(q, 9, 4)) + .012 * sstep(.05, .3, r) - .022 * sstep(.4, .5, R) + .006 * (fbm(q, 40, 2, 3) - .5)
    b = Body(); P = np.stack([q[..., 0], q[..., 1], z], -1); C, F, D = hexc('#c9bd9e'), hexc('#ddd4bb'), hexc('#9d9078')
    def paint(p, u, v):
        k = np.hypot(p[..., 0], p[..., 1]); c = mix(np.broadcast_to(C, p.shape), F, 1 - sstep(.2, .3, k)); c = mix(c, D, sstep(.5, .7, fbm(p, 11, 5)) * sstep(.2, .3, k) * .7); return c * (.82 + .34 * fbm(p, 90, 2, 3))[..., None]
    grid(b, P, paint, lambda p, u, v: fbm(p, 70, 3, 3) + .4 * np.sin(np.hypot(p[..., 0], p[..., 1]) * 160) * (np.hypot(p[..., 0], p[..., 1]) < .24), share=.8)
    g = np.random.default_rng(7); tones = ['#d8cfb8', '#bfb193', '#a99c82', '#e6dfce', '#b79f93']
    for i in range(150):  # broken fingers and lumps of dead coral
        w = g.uniform(0, 2 * PI); k = g.normal(.335, .045); at = np.array([math.cos(w) * k, math.sin(w) * k, .03 * math.exp(-((k - .33) / .06)**2) + .012]); s = g.uniform(.008, .02); col = dull(tones[i % 5], '#7d755f', .3, 40, 160)
        if i % 3: d = np.array([g.normal(), g.normal(), g.normal() * .35]); d /= np.linalg.norm(d); rod(b, at - d * s * 1.3, at + d * s * 1.3, s * .42, col, s * .28, n=6)
        else: b.hard.ball(at, (s, s * g.uniform(.6, 1), s * .6), col, nu=8, nv=6, share=.004)
    return thing(b, 'triggerfish-nest', rough=.95, bump=.9)

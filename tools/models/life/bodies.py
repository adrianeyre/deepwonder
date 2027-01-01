"""Bodies that several of the newer animals share: sharks, bony fish, whales, birds and turtles.

Each one is drawn from the outline of the living animal, and takes a `mark` that paints what is special about a species.
A `mark` gets the colours so far, the point, how far it is from the nose (0 to 1), and the angle from the top of the back.
"""
import math
import numpy as np
from lib import Model, cells, curve, fbm, hexc, mix, noise, plain, sstep
from species import FLUKE, between, slit_eye
from body import Body, eye as eyeball, moves

PI = math.pi
SAME = lambda c, *_: c
side = lambda a: np.minimum(a, 2 * PI - a)


def band(x, at, half, soft):
    """1 inside a band, and 0 outside it."""
    return 1 - sstep(half, half + soft, np.abs(x - at))


def arc(s, aa, at, lo, hi, wide, bow=.0):
    """A thin line across the side of a body, such as the edge of a gill cover."""
    k = np.clip((aa - lo) / (hi - lo), 0, 1)
    return np.exp(-((s - at - bow * np.sin(k * PI)) / wide)**2) * sstep(lo - .06, lo + .06, aa) * (1 - sstep(hi - .06, hi + .06, aa))


def tint(colour, edge=None, at=.72, soft=.1, rays=0, dark=.3, grain=.24, tip=None):
    """A fin. `edge` is the colour towards its rim, and `tip` the colour of the front corner only."""
    B, E = hexc(colour), hexc(edge or colour)
    def f(p, a, b):
        n = (fbm(p, 24, 3) - .5) * .08
        c = np.broadcast_to(B, p.shape) * (1 - grain / 2 + grain * fbm(p, 55, 4))[..., None]
        if edge: c = mix(c, E, sstep(at, at + soft, b + n))
        if tip: c = mix(c, hexc(tip), sstep(at, at + soft, b + n) * (1 - sstep(.45, .62, a)))
        if rays: c = c * (1 - dark + dark * np.abs(np.sin(a * rays * PI))**.4)[..., None]
        return c
    return f


def ridge(m, colour, s0=.86, s1=.99, wide=.02, thick=.007):
    """The keel on each side of the tail of a fast swimmer: one low blade without a gap under it."""
    m.fin(s0, s1, PI / 2, [(0, wide * .1), (.3, wide * .75), (.6, wide), (.85, wide * .6), (1, wide * .1)], [(0, 0), (.5, .004), (1, 0)], tint(colour), mirror=True, thick=thick, share=.02, sink=.3)


def shut(table):
    """Closes the tip of the nose and the root of the tail, which would otherwise be open rings."""
    t = sorted(table); a, z = t[0][1], t[-1][1]; return [(0, .0004), (.0035, a * .75), (.009, max(a, float(curve(t, np.array([.009]))[0])))] + [q for q in t if .012 < q[0] < .985] + [(.992, z), (1, .0004)] if a > .001 or z > .001 else t


def blade(h, lean=.75, tail=.03):
    """The outline and sweep of a shark's fin: a rounded tip, a hollow back edge and a free corner."""
    return [(0, h * .3), (.14, h * .72), (.3, h), (.46, h * .84), (.7, h * .38), (1, h * .16)], [(0, h * .3), (.3, h * lean), (.6, h * lean * .8), (1, tail)]


def shark(name, back, belly, top, bottom, W, first, second, anal, pect, pelvic, tail, fins=None, eye=(.09, 1.28, .0095, '#c9c08f'), gills=(.196, .0145, 1.32, 2.02), mark=SAME,
          line=-.12, soft=.1, mouth=(.066, 26, .042), keel=False, extra=None, rough=.5, fine=140, pupil=.3, step=None):
    """fins: how each fin is painted, by name. Fins are (start, end, height). tail: (half height, upper length, lower length)."""
    m = Model(); H, C = between(top, bottom); W, H = shut(W), shut(H); fins = fins or {}; plainfin = tint(back); g0, gap, lo, hi = gills
    def slits(s, a):
        aa = side(a); return np.max([arc(s, aa, g0 + gap * i, lo + .02 * i, hi - .05 * i, .0021, .005) for i in range(5)], 0)
    def smile(p, a):
        x = np.abs(p[..., 0]); y = .5 - p[..., 1]; return np.exp(-((y - mouth[0] - mouth[1] * x**2) / .0022)**2) * (np.cos(a) < -.15) * (1 - sstep(mouth[2] * .88, mouth[2], x))
    def paint(p, s, a):
        n = fbm(p, 6, 2); grain = fbm(p * np.array([1, .35, 1]), 60, 4); k = np.cos(a)
        up = np.broadcast_to(hexc(back), p.shape) * (.86 + .28 * grain)[..., None] * (1 - .16 * sstep(.4, 1, k))[..., None]
        low = np.broadcast_to(hexc(belly), p.shape) * (.95 + .07 * n)[..., None]
        edge = line - .45 * (1 - sstep(.01, .05, s)) + (n - .5) * .16; c = mix(low, up, sstep(edge - soft, edge + soft, k)); c = mark(c, p, s, side(a), n)
        x = np.abs(p[..., 0]); nose = np.exp(-(((.5 - p[..., 1] - mouth[0] * .5) / .003)**2 + ((x - .022) / .005)**2)) * (k < -.15)
        return mix(c, hexc('#231f1d'), np.clip(slits(s, a) * .85 + smile(p, a) * .8 + nose * .8, 0, 1))
    at = .5 - .5 * np.cos(np.linspace(.02, PI - .02, 120))
    m.body(W, H, C, paint, nu=64, nv=120, bump=lambda p, u, v: noise(p * np.array([1, .3, 1]), 420) * .16 + fbm(p, 60, 3) * .16 - slits(np.interp(v, np.linspace(0, 1, 120), at), u * 2 * PI) * 2.2 - smile(p, u * 2 * PI) * 2)
    f = lambda k: fins.get(k, plainfin)
    m.fin(first[0], first[1], 0, *blade(first[2], *first[3:]), f('first'), thick=.012, share=.13)
    if second: m.fin(second[0], second[1], 0, *blade(second[2], *second[3:]), f('second'), thick=.008)
    if anal: m.fin(anal[0], anal[1], PI, *blade(anal[2], *anal[3:]), f('anal'), thick=.008)
    m.fin(pect[0], pect[1], 2.0, [(0, pect[2] * .7), (.18, pect[2]), (.4, pect[2] * .9), (.7, pect[2] * .48), (1, pect[2] * .18)], [(0, pect[3] * .75), (.3, pect[3]), (1, pect[3] * .35)], f('pect'), mirror=True, thick=.013, out=pect[4] if len(pect) > 4 else 1.92, sink=.25, share=.13)
    m.fin(pelvic[0], pelvic[1], 2.45, [(0, pelvic[2] * .6), (.3, pelvic[2]), (.7, pelvic[2] * .75), (1, pelvic[2] * .33)], [(0, .03), (1, .045)], f('pelvic'), mirror=True, thick=.008)
    t, u, l = tail; m.tail(.955, t, [(0, u), (.08, u * .9), (.2, u * .69), (.36, u * .42), (.5, u * .29), (.64, l * .55 + .01), (.8, l * .82), (.92, l), (1, l * .98)], f('tail'), thick=.012)
    if keel: ridge(m, back)
    if eye: slit_eye(m, *eye, '#2a2622', tall=pupil)
    if extra: extra(m, f)
    return m.build(name, 'skin', fine, .5, rough=rough)


def bony(name, W, top, bottom, back, belly, tail, dorsal=(), anal=(), pect=(.25, .3, 1.75, .13, .08), pelvic=(.3, .34, .08), fin=None, eye=(.1, 1.05, .015, '#c9a94a'), gill=.24, mark=SAME, line=.1, soft=.35, scales=70, relief=.7,
         mouth=.055, power=2.0, rough=.32, shine=0, finlets=None, keel=False, extra=None, lateral=.35, tailfin=None, grain=.12, nu=72, tail_at=.965, drop=-.35):
    """A fish with rays in its fins. top and bottom: the lines of its back and belly, as heights. Fins are (start, end, heights, sweep)."""
    m = Model(); H, C = between(top, bottom); W, H = shut(W), shut(H); fp = fin or tint(back, rays=16)
    def paint(p, s, a):
        aa = side(a); n = fbm(p, 7, 1); k = np.cos(a) + (n - .5) * .3
        c = mix(np.broadcast_to(hexc(belly), p.shape), hexc(back), sstep(line - soft, line + soft, k)) * (1 - grain / 2 + grain * 2 * (fbm(p, 30, 2) - .25))[..., None]
        if shine: c = mix(c, np.ones(3) * .93, shine * band(k, line - .15, .1, .4))
        c = mark(c, p, s, aa, n)
        if lateral: c = c * (1 - lateral * .5 * np.exp(-((aa - 1.42 - .16 * np.sin(np.clip(s, 0, 1) * PI)) / .018)**2) * sstep(gill, gill + .02, s) * (1 - sstep(.92, .96, s)))[..., None]
        shade = np.clip(arc(s, aa, gill, .65, 2.75, .0045, .022) * .5 + arc(s, aa, gill * .72, 1.0, 2.5, .003, .014) * .3, 0, 1)
        lips = np.exp(-((aa - 1.72 - 3.2 * np.clip(s, 0, 1) + drop * 0) / .05)**2) * (1 - sstep(mouth * .85, mouth, s)); return mix(c, c * .28, np.maximum(shade, lips * .9))
    m.body(W, H, C, paint, nu=nu, nv=130, power=power)
    m.tail(tail_at, tail[0], tail[1], tailfin or fp, thick=tail[2] if len(tail) > 2 else .008)
    for d in dorsal: m.fin(d[0], d[1], 0, d[2], d[3] if len(d) > 3 else [(0, .02), (1, .04)], d[4] if len(d) > 4 else fp, thick=.006)
    for d in anal: m.fin(d[0], d[1], PI, d[2], d[3] if len(d) > 3 else [(0, .02), (1, .04)], d[4] if len(d) > 4 else fp, thick=.006)
    if pect: m.fin(pect[0], pect[1], pect[2], [(0, pect[3] * .75), (.3, pect[3]), (.7, pect[3] * .75), (1, pect[3] * .4)], [(0, pect[4]), (1, pect[4] * .6)], pect[5] if len(pect) > 5 else fp, mirror=True, thick=.005, out=pect[2] - .1)
    if pelvic: m.fin(pelvic[0], pelvic[1], 2.7, [(0, pelvic[2]), (.4, pelvic[2] * .85), (1, pelvic[2] * .35)], [(0, .04), (1, .02)], fp, mirror=True, thick=.005)
    if finlets:
        lo, hi, many, h, colour = finlets
        for s in np.linspace(lo, hi, many):
            for a in (0, PI): m.fin(float(s), float(s) + .012, a, [(0, h), (1, h * .3)], [(0, h * 1.5), (1, h * 1.2)], tint(colour, '#1c1f22', .8), thick=.003, share=.012)
    if keel: ridge(m, back)
    if eye:
        s, a, r, iris = eye; q = m.surf(s, a, .16)
        def look(p, v, u):
            d = np.hypot(p[..., 1] - q[1], p[..., 2] - q[2]) / r; c = mix(np.broadcast_to(hexc('#08090b'), p.shape), hexc(iris), sstep(.46, .54, d)); return mix(c, hexc('#1f1d1a'), sstep(.86, .97, d))
        for sg in (1, -1): m.ball(q * np.array([sg, 1, 1]), (r * .8, r, r), look, nu=26, nv=20, share=.03)
    if extra: extra(m, fp)
    return m.build(name, 'scales' if scales else 'skin', scales or 90, relief, rough=rough)


def lunate(l, hollow=.22):
    """The tail of a fast swimmer: a thin crescent."""
    return [(0, l), (.08, l * .86), (.2, l * .6), (.36, l * (hollow + .1)), (.5, l * hollow), (.64, l * (hollow + .1)), (.8, l * .6), (.92, l * .86), (1, l)]


def forked(l, hollow=.45): return [(0, l), (.14, l * .9), (.32, l * (hollow + .2)), (.5, l * hollow), (.68, l * (hollow + .2)), (.86, l * .9), (1, l)]
def fan(l): return [(0, l * .6), (.2, l * .88), (.5, l), (.8, l * .88), (1, l * .6)]
def square(l): return [(0, l * .95), (.2, l), (.5, l * .93), (.8, l), (1, l * .95)]
def spines(h, back=.6): return [(0, h * .45), (.12, h), (.4, h * .9), (.62, h * back), (.8, h * .85), (.93, h * .6), (1, h * .15)]
def soft(h): return [(0, h * .55), (.2, h), (.6, h * .8), (.92, h * .5), (1, h * .1)]
def sickle(h, low=.25): return [(0, h * .7), (.08, h), (.2, h * .55), (.4, h * low), (.9, h * low * .7), (1, h * .05)]


class Shape:
    """The outline of a body: how far along a point is (0 at the nose), and how high round it (1 is the back)."""
    def __init__(self, W, top, bottom):
        self.W, (self.H, self.C) = W, between(top, bottom)
    def at(self, table, s): return curve(table, np.clip(s, table[0][0], table[-1][0]))
    def where(self, p):
        s = np.clip(.5 - p[..., 1], 0, 1); k = np.clip((p[..., 2] - self.at(self.C, s)) / np.maximum(self.at(self.H, s), 1e-3), -1, 1); return s, k, np.arccos(k)
    def loft(self, b, tag='body', nv=120, nu=48, power=2., move=None):
        t = np.linspace(0, 1, 44); scale = lambda T: list(zip(t, self.at(T, t)))
        b.loft([(0, .5 - k, z) for k, z in zip(t, self.at(self.C, t))], scale(self.W), scale(self.H), tag=tag, nv=nv, nu=nu, power=power, move=move)
        b.hard._w, b.hard._h, b.hard._c = self.W, self.H, self.C


def paddle(b, name, root, out, long, wide, thick=.012, flat=(0, 0, 1), shape=None, sweep=0., beat=None, bend=None, tag='flipper', nv=40):
    """A flipper that grows out of the skin, with a joint at the shoulder and one further out. root: where it leaves the body.
    shape: its width along it, from 0 to 1. sweep: how far the tip leans back. beat, bend: (axis, amp, phase, bias, rest) of the two joints."""
    root = np.array(root, float); d = np.array(out, float); d /= np.linalg.norm(d); lean = np.array([0, -1., 0]) * sweep
    at = lambda k: root + d * long * k + lean * long * k * k; shape = shape or [(0, .62), (.2, .95), (.45, 1), (.75, .72), (.93, .42), (1, .16)]
    j = []
    for i, (kind, k) in enumerate(((beat, 0), (bend, .42))):
        if not kind: continue
        axis, amp, phase, bias, rest = (*kind, 0, 0, 0)[:5]; j.append(b.joint(f'{name}{i}', at(k), axis, j[-1] if j else None, amp=amp, phase=phase, bias=bias, rest=rest))
    ramp = [(.1, .32, j[0])] + ([(.42, .68, j[1])] if len(j) > 1 else []) if j else None
    b.loft([at(k) for k in (-.12, .15, .4, .7, 1)], [(k, w * wide / 2) for k, w in shape], [(0, thick), (.5, thick * .62), (1, thick * .3)], move=ramp, up=flat, tag=tag, nv=nv, nu=26); return at


def flukes(b, s, z, half, long, thick=.0075, notch=.2, joint=None, tag='fluke', lean=.55):
    """The flat tail of a whale: two blades that sweep back from the end of the body, with a notch between them."""
    y = .5 - s
    for sg in (1, -1):
        P = [(0, y + long * .55, z), (sg * half * .3, y + long * .12, z), (sg * half * .7, y - long * lean * .5, z), (sg * half, y - long * lean, z)]
        b.loft(P, [(0, long * .3), (.3, long * .46), (.65, long * .26), (.9, long * .1), (1, long * .03)], [(0, thick * 1.5), (.5, thick), (1, thick * .4)], move=[(-2, -1, joint)] if joint else None, tag=tag, nv=36, nu=24, up=(0, 0, 1))


def whale(name, back, belly, W, top, bottom, fluke, flip, dorsal=None, eye=(.17, 1.75, .006), mark=SAME, line=-.35, soft_=.2, mouth=None, extra=None, rough=.32, relief=None, voxel=.0032, limb=None, power=2., thick=.012, finshape=None):
    """fluke: (half width, length). flip: (start, angle from the top, length, width, sweep). dorsal: (start, end, height, how far it leans back).
    mouth: [(s, height -1 to 1), ...], the line of the lips. mark(c, p, s, aa, n): paints what is special. Use `heave` for its motion."""
    b = Body(); body = Shape(W, top, bottom); body.loft(b, power=power); s0, ang, long, wide, sweep = flip
    for sg in (1, -1):
        root = b.hard.surf(s0, ang, .12) * [sg, 1, 1]
        paddle(b, f'arm{sg}', root, (sg * .8, -.35, -.55), long, wide, thick, flat=(sg * .55, 0, .83), sweep=sweep, shape=finshape, beat=((0, 1, 0), sg * .16, .6, 0, 0), bend=((0, 1, 0), sg * .1, 0, 0, 0))
    tail = b.joint('tail', (0, .5 - .93, float(body.at(body.C, .93))), (1, 0, 0), amp=.28, phase=-3.3)
    flukes(b, .975, float(body.at(body.C, 1)), fluke[0], fluke[1], joint=tail)
    if dorsal:
        a, e, h = dorsal[:3]; l = dorsal[3] if len(dorsal) > 3 else .9; y0, y1 = .5 - a, .5 - e; z = lambda s: float(body.at(body.C, s) + body.at(body.H, s))
        P = lambda k: np.array([0, (y0 + y1) / 2 - h * l * k**1.2, z((a + e) / 2) * .82 + (h + z((a + e) / 2) * .18) * k]); q = (y0 - y1) / 2
        b.loft([P(0), P(.35), P(.7), P(1)], [(0, q), (.35, q * .72), (.7, q * .42), (1, q * .13)], [(0, .012), (.5, .006), (1, .0022)], up=(1, 0, 0), tag='dorsal', nv=36, nu=24)
    lips = lambda p, s, k: np.exp(-((k - curve(mouth, np.clip(s, mouth[0][0], mouth[-1][0]))) / .035)**2) * sstep(mouth[0][0] - .004, mouth[0][0] + .004, s) * (1 - sstep(mouth[-1][0] - .006, mouth[-1][0], s)) if mouth else 0 * s
    def paint(p, n):
        s, k, aa = body.where(p); v = fbm(p, 6, 1); up = np.clip(n[..., 2] * .5 + k * .6, -1, 1) + (v - .5) * .16; on = sstep(line - soft_, line + soft_, up)
        c = mix(np.broadcast_to(hexc(belly), p.shape), hexc(back), on) * (.93 + .14 * fbm(p * np.array([1, .25, 1]), 30, 2))[..., None]; c = mark(c, p, s, aa, v)
        for t in ('flipper', 'fluke', 'dorsal'):
            d, along = b.near(p, t); c = mix(c, hexc(back if limb is None else limb) * (.9 + .16 * fbm(p, 40))[..., None], 1 - sstep(1.05, 1.5, d))
        body_, _ = b.near(p, 'flipper'); return mix(c, c * .25, lips(p, s, k) * .85 * (body_ > 1.3))
    def bump(p, n):
        s, k, _ = body.where(p); return (relief(p, s, k) if relief else 0) + .5 - lips(p, s, k) * .6 + fbm(p, 60, 3) * .08 + fbm(p, 9, 5, 2) * .12
    s, a, r = eye; q = b.hard.surf(s, a, .03)
    for sg in (1, -1): eyeball(b.hard, q * [sg, 1, 1], r, (sg, .1, .05), '#2b211b', pupil=.55, white='#15110f')
    if extra: extra(b, body)
    return b.build(name, paint, voxel=voxel, relief=bump, bump=.9, rough=rough)


# --- birds ----------------------------------------------------------------------------------------------
def wing(b, sg, root, half, chord, line, lift, above, below, feathers=26, thick=.013, wrist=.42, flap=.42, fold=.3, share=.3, slots=0, name='wing', glide=.06):
    """A spread wing of feathers. half: its length. chord: its width along it. line: how far in front of the root its front edge is.
    lift: its height along it. above and below: paint(t, c, p), where t goes out to the tip, and c back from the front edge.
    slots: how deep the gaps between the outer feathers are."""
    root = np.array(root, float); nt, nc = 90, 22; t = np.linspace(0, 1, nt)**.92; w = curve(chord, t); f = curve(line, t); z = curve(lift, t); rows = []
    ragged = 1 + .035 * (np.abs(np.sin(t * feathers * PI)) - .6) * sstep(.02, .1, t)
    gap = np.where(t > .74, slots * np.abs(np.sin((t - .74) / .26 * 5 * PI))**3, 0)
    for side_, cs in ((1, np.linspace(1, 0, nc)), (-1, np.linspace(0, 1, nc))):
        for c in cs:
            camber = np.sin(np.clip(c, 0, 1)**.7 * PI) * w * .09; h = thick * (1 - t * .75) * np.sqrt(max(c, 0)) * (1 - c)**1.1 * 2.2 + .0007; back = w * c * ragged * (1 - gap * sstep(.4, 1, c))
            rows.append(np.stack([root[0] * 1. + sg * half * t, root[1] + f - back, root[2] + z + camber + side_ * h], -1))
    P = np.stack(rows, 0)
    def paint(p, u, v):
        k = np.interp(v, np.linspace(0, 1, nt), t); q = np.abs(u * 2 * nc - 1 - (nc - .5)) / (nc - .5); c = np.clip(np.where(u < .5, 1 - u * (2 * nc - 1) / (nc - 1), (u * (2 * nc - 1) - nc) / (nc - 1)), 0, 1)
        a, d = above(k, c, p), below(k, c, p); col = np.where((u < .5)[..., None], a, d)
        shaft = np.abs(((k * feathers) % 1) - .5) * 2; rows_ = sstep(.3, .42, c); col = col * (1 - .2 * rows_ * sstep(.8, 1, shaft))[..., None]
        small = np.abs((c * 16 + .5 * (np.floor(k * feathers * 1.6) % 2)) % 1 - .5) * 2; return col * (1 - .1 * (1 - rows_) * sstep(.7, 1, small))[..., None] * (.93 + .14 * fbm(p, 80, 3))[..., None]
    def bump(p, u, v): k = np.interp(v, np.linspace(0, 1, nt), t); return np.abs(((k * feathers) % 1) - .5) * .8 + noise(p * np.array([2.5, .3, 1]), 260) * .25
    b.hard.add(P if sg > 0 else P[::-1], (lambda p, u, v: paint(p, u, v)) if sg > 0 else (lambda p, u, v: paint(p, 1 - u, v)), share, bump if sg > 0 else (lambda p, u, v: bump(p, 1 - u, v)), False)
    i = b.joint(f'{name}{sg}', root, (0, -sg, 0), amp=flap, bias=glide, rest=.02); o = b.joint(f'{name}tip{sg}', root + [sg * half * wrist, float(np.interp(wrist, t, f)) * .6, float(np.interp(wrist, t, z))], (0, -sg, 0), i, amp=fold, phase=-1.0, bias=-.03)
    moves(b.hard, 1, b.joints, [(half * .01, half * .1, i), (half * (wrist - .08), half * (wrist + .12), o)], along=(sg, 0, 0), start=root)


def bird(name, W, top, bottom, plumage, wings, tail, bill, eye, legs=None, extra=None, voxel=.0034, rough=.62, power=2.):
    """A bird in flight. plumage(c, p, s, aa, n) paints the body from white. wings: the keywords of `wing`. tail: (width at its root, at its end, length, points, paint).
    bill: a function (b, body) that makes it. eye: (s, angle, radius, iris). legs: (colour, length) of legs held back under the tail."""
    b = Body(); body = Shape(W, top, bottom); body.loft(b, power=power)
    root = wings.pop('root')
    for sg in (1, -1): wing(b, sg, np.array(root) * [sg, 1, 1], **wings)
    a, e, l, points, colour = tail; y = .5 - .93; z = float(body.at(body.C, .93)); u = np.linspace(0, 1, 40); v = np.linspace(0, 1, 16); x = (u * 2 - 1)
    long = l * (curve(points, np.abs(x)) + .03 * (np.abs(np.sin(u * 6 * PI)) - .5))
    P = np.stack([np.stack([x * (a + (e - a) * k), y - long * k, z + .004 - .01 * k + .018 * (1 - x * x) * (1 - k * .4)], -1) for k in v], 0)
    P = np.concatenate([P[::-1], P - [0, 0, .003]], 0); C = colour if callable(colour) else (lambda k, x, p, C=hexc(colour): np.broadcast_to(C, p.shape))
    b.hard.add(P, lambda p, U, V: C(np.abs(U * 2 - 1), np.abs(V * 2 - 1), p) * (1 - .2 * sstep(.8, 1, np.abs((V * 12) % 1 - .5) * 2))[..., None] * (.92 + .16 * fbm(p, 70))[..., None], .08, lambda p, U, V: np.abs((V * 12) % 1 - .5) * .7)
    bill(b, body)
    s, ang, r, iris = eye; q = b.hard.surf(s, ang, .06)
    for sg in (1, -1): eyeball(b.hard, q * [sg, 1, 1], r, (sg, .12, .08), iris, pupil=.6, white='#0d0b0a')
    if legs:
        colour, l = legs
        for sg in (1, -1):
            h = np.array([sg * .022, .5 - .8, float(body.at(body.C, .8) - body.at(body.H, .8)) + .006]); f = h + [0, -l, -.008]; hide = plain(colour, None, 60)
            b.hard.tube([h, (h + f) / 2, f], [(0, .006), (1, .0042)], hide, nu=8, nv=12, share=.01)
            for i in (-1, 0, 1): b.hard.tube([f, f + [i * .008, -.03, -.003], f + [i * .014, -.062, -.004]], [(0, .0034), (1, .001)], hide, nu=6, nv=8, share=.006, flat=2.4)
    if extra: extra(b, body)
    def paint(p, n): s, k, aa = body.where(p); v = fbm(p, 7, 2); return plumage(np.ones(p.shape) * .93, p, s, aa, v) * (.93 + .14 * fbm(p * np.array([1, .4, 1]), 70, 4))[..., None]
    def down(p, n): s, k, aa = body.where(p); a = s * 95; h = aa * 11 + .5 * (np.floor(a) % 2); return np.sqrt(np.clip(1 - ((a % 1)**2 * .8 + ((h % 1 - .5) * 1.7)**2), 0, 1)) * .4 + noise(p * np.array([1, .2, 1]), 300) * .25
    return b.build(name, paint, voxel=voxel, relief=down, bump=.5, rough=rough)


# --- turtles --------------------------------------------------------------------------------------------
def turtle(name, shell, W, top, bottom, head, front, hind, skin, dome, under, eye=('#2a2018', .0085), tail=.05, relief=None, extra=None, voxel=.0036, rough=.5, power=2.3, beak=None, amp=.62):
    """W, top, bottom: the shell, from the front (0) to the tip at the back (1), over `shell` = (y of the front, y of the back).
    head: (length, half width, half height, z, neck). front and hind: (y, x, z, length, width, sweep). skin(p, n), dome(p, s, x, n) and under(p, s, x) paint."""
    b = Body(); y0, y1 = shell; H, C = between(top, bottom); t = np.linspace(0, 1, 44); g = lambda T: list(zip(t, curve(T, t)))
    b.loft([(0, y0 + (y1 - y0) * k, z) for k, z in zip(t, curve(C, t))], g(W), g(H), tag='shell', nv=120, nu=56, power=power)
    l, hw, hh, hz, neck = head; y = y0 + neck + l; j = b.joint('head', (0, y0, hz), (1, 0, 0), amp=.05, phase=.8)
    b.loft([(0, y0 - .06, hz * .4), (0, y0 + neck * .5, hz * .9), (0, y - l * .55, hz + hh * .1), (0, y - l * .2, hz), (0, y, hz - hh * .25)], [(0, hw * 1.15), (.35, hw * .82), (.62, hw), (.85, hw * .7), (.96, hw * .4), (1, hw * .16)], [(0, hh * 1.1), (.35, hh * .85), (.62, hh), (.85, hh * .74), (.96, hh * .48), (1, hh * .2)], move=[(.2, .45, j)], tag='head', nu=36, nv=60)
    for sg in (1, -1):
        y_, x_, z_, long, wide, sweep = front
        paddle(b, f'front{sg}', (sg * x_, y_, z_), (sg * .95, .18, -.12), long, wide, .017, flat=(0, .12, 1), sweep=sweep, shape=[(0, .75), (.18, 1), (.42, .92), (.7, .6), (.92, .32), (1, .12)], beat=((0, -sg * .97, sg * 0 + .22), amp, 0, .1, -.25), bend=((0, -sg, .15), amp * .55, -.9, 0, -.1), nv=56)
        y_, x_, z_, long, wide, sweep = hind
        paddle(b, f'hind{sg}', (sg * x_, y_, z_), (sg * .62, -.78, -.12), long, wide, .013, sweep=sweep, shape=[(0, .6), (.3, .8), (.65, 1), (.9, .7), (1, .3)], beat=((0, 0, 1), sg * .16, .5, 0, 0), bend=((1, 0, 0), .12, 0, 0, 0))
        r = eye[1]; eyeball(b.hard, (sg * hw * .8, y - l * .36, hz + hh * .3), r, (sg, .35, .25), eye[0], pupil=.6, white='#0e0b09')
    b.loft([(0, y1 + .05, float(curve(C, np.array([.95]))[0])), (0, y1 - tail * .4, float(curve(C, np.array([.95]))[0]) - .006), (0, y1 - tail, float(curve(C, np.array([.95]))[0]) - .012)], [(0, .02), (1, .004)], tag='tail', nv=20, nu=16)
    if beak: beak(b, y, hz, hw, hh)
    if extra: extra(b)
    def split(p):
        s = np.clip((y0 - p[..., 1]) / (y0 - y1), 0, 1); w = np.maximum(curve(W, s), 1e-3); return s, p[..., 0] / w, p[..., 2] - curve(C, s)
    def on(p):
        d, _ = b.near(p, 'shell'); o = np.full(p.shape[:-1], 9.)
        for k in ('head', 'flipper', 'tail'): o = np.minimum(o, b.near(p, k)[0])
        return sstep(-.12, .12, o - d)
    def paint(p, n):
        s, x, z = split(p); up = sstep(-.12, .12, n[..., 2] + z * 3); return mix(skin(p, n), mix(under(p, s, x), dome(p, s, x, n), up), on(p))
    def bump(p, n):
        s, x, z = split(p); k = on(p); hide = 1 - np.minimum(cells(p, 60), .7); return mix(hide[..., None] * .45, np.asarray(relief(p, s, x) if relief else fbm(p, 40) * .4)[..., None], k)[..., 0]
    return b.build(name, paint, voxel=voxel, relief=bump, bump=.9, rough=rough)


def limb(b, name, path, r, paint, joints, nu=6, nv=14, flat=1.):
    """A thin leg with its own joints. joints: [(from, to, axis, keywords), ...], in parts of its length, from the body outwards."""
    path = np.array(path, float); k = np.linspace(0, 1, len(path)); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); t = d / d[-1]; last = None; ramp = []
    for i, (a, e, axis, kw) in enumerate(joints):
        q = np.array([np.interp((a + e) / 2 if i else 0, t, path[:, j]) for j in range(3)]); last = b.joint(f'{name}{i}', q, axis, last, **kw); ramp.append((a, e, last))
    b.hard.tube(path, r, paint, nu=nu, nv=nv, flat=flat, share=.01); part = b.hard.parts[-1]; P = part['P']; n, m = P.shape[:2]; C = P[:-1].mean(0); long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); long /= long[-1]
    fine = np.linspace(0, 1, 160); C = np.stack([np.interp(fine, long, C[:, i]) for i in range(3)], -1)
    def move(p): return b.joints.weigh(fine[((np.asarray(p)[:, None] - C[None])**2).sum(-1).argmin(1)], ramp)  # by the nearest place along the leg
    part['move'] = move; return part

"""Supporting Life for issue #353. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
from species import between
from body import Body, eye, moves

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- parts of fishes ------------------------------------------------------------------------------------
def lens(m, c, n, r, iris, ring='#15120f', pupil=.42, flat=.34, slit=(1, 1), rim=None, share=.03):
    """An eye that lies in the head: only a shallow dome shows. c: its middle, n: the way it looks, r: the radius that shows."""
    c = np.array(c, float); n = np.array(n, float); n /= np.linalg.norm(n); x = np.cross([0, 0, 1.], n); x /= np.linalg.norm(x) + 1e-9; y = np.cross(n, x); R = 1.18 * r
    a = np.linspace(0, 2 * PI, 25); k = np.linspace(0, 1, 9); K, A = np.meshgrid(k, a); q = K * R
    P = c + (q * np.cos(A))[..., None] * x + (q * np.sin(A))[..., None] * y + ((np.sqrt(np.maximum(1.0 - K**2 * .98, 0)) - .32) * flat * r)[..., None] * n
    def paint(p, u, v):
        d = p - c; e, f = d @ x / r, d @ y / r; g = np.hypot(e, f); col = mix(np.broadcast_to(hexc(iris), p.shape) * (.8 + .4 * fbm(p / r, 5))[..., None], hexc(ring), sstep(.74, .92, g))
        if rim: col = mix(col, hexc(rim), sstep(.97, 1.05, g))
        return mix(col, np.array([.012, .012, .016]), 1 - sstep(pupil * .9, pupil * 1.1, np.hypot(e / slit[0], f / slit[1])))
    m.add(P, paint, share, lambda p, u, v: np.full(p.shape[:-1], .5), True)


def rays(base, tip=None, count=16, at=.6, dark=.34, marks=None, edge=None, clear=0):
    """Paint for a fin: soft rays with thinner skin between them. marks(p, a, b, c) changes the colour. edge: the colour of its rim."""
    B = hexc(base); T = hexc(tip or base)
    def f(p, a, b):
        c = mix(np.broadcast_to(B, p.shape), T, sstep(at - .35, at + .35, b + (fbm(p, 14, 3) - .5) * .25))
        if marks: c = marks(p, a, b, c)
        r = np.abs(np.sin((a + .01 * np.sin(b * 8)) * count * PI))**.55; c = c * (1 - dark + dark * 1.25 * r)[..., None] * (.9 + .2 * fbm(p, 60, 5))[..., None]
        return mix(c, hexc(edge), sstep(.9, .97, b)) if edge else c
    f.count = count; return f


def fold(m, s0, s1, ang, height, sweep, paint, out=None, thick=.007, mirror=False, na=44, nb=12, sink=.1, spines=0, share=.12, curl=0.):
    """A fin along the body. spines: how many stiff spines make its edge jagged."""
    out = ang if out is None else out; d = [math.sin(out), 0, math.cos(out)]
    if spines:
        a = np.linspace(0, 1, 121); h = curve(height, a) * (1 - .16 * np.abs(np.sin(a * spines * PI))**.8 * (1 - sstep(.55, .7, a) if spines > 8 else 1)); height = list(zip(a, h)); na = 90
    k = len(m.parts); m.foil(lambda a: m.surf(s0 + (s1 - s0) * a, ang, sink), d, height, sweep, paint, thick, na=na, nb=nb, share=share, mirror=mirror, curl=curl)
    n = getattr(paint, 'count', 12)
    for q in m.parts[k:]: q['bump'] = lambda p, u, v, n=n: np.abs(np.sin(v * n * PI))**.6 * .8 + fbm(p, 90, 3) * .2


def side_fin(m, s, a0, a1, length, paint, fan=(.5, -.75), lift=.42, thick=.005, share=.1, na=30):
    """A pair of fins that lie back along the sides, such as the pectorals. a0, a1: where the root starts and ends round the
    body, from the top. length: how long each ray is, from the upper to the lower. fan: how far the rays spread up and down."""
    root = lambda a: m.surf(s + .012 * a, a0 + (a1 - a0) * a, .04); ang = lambda a: fan[0] + (fan[1] - fan[0]) * a; k = len(m.parts)
    m.foil(root, lambda a: [lift, -math.cos(ang(a)), math.sin(ang(a))], length, [(0, 0), (1, 0)], paint, thick, na=na, nb=12, share=share, mirror=True); n = getattr(paint, 'count', 12)
    for q in m.parts[k:]: q['bump'] = lambda p, u, v, n=n: np.abs(np.sin(v * n * PI))**.6 * .8 + fbm(p, 90, 3) * .2


def finny(name, top, bot, wide, coat, eyes, gill, mouth, scales=None, edge=.25, skin=70, bump=.8, rough=.4, power=2., lips=None, nu=64, cover=.03, slack=.0022):
    """The body of a fish. top, bot: the lines of its back and belly, seen from the side, from the nose (0) to the root of
    the tail (1). coat(s, h, p, k) gives the colour: s is how far along, h is -1 on the belly to 1 on the back, k is the
    noise. eyes: (s, height, radius, iris, more). gill: where the gill cover ends. mouth: its points, seen from the side."""
    m = Model(); H, C = between(top, bot); m._w, m._h, m._c = wide, H, C
    def side(p): s = np.clip(.5 - p[..., 1], 0, 1); return s, np.clip((p[..., 2] - curve(C, s)) / np.maximum(curve(H, s), 1e-4), -1, 1)
    def behind(s, h): return s - (gill - cover * 1.6 * (h + .12)**2 - cover * .3 * h)  # over 0 behind the gill cover
    def line(s, z):
        d = np.full(s.shape, 9.)
        for (s0, z0), (s1, z1) in zip(mouth[:-1], mouth[1:]):
            t = np.clip(((s - s0) * (s1 - s0) + (z - z0) * (z1 - z0)) / ((s1 - s0)**2 + (z1 - z0)**2), 0, 1); d = np.minimum(d, np.hypot(s - s0 - t * (s1 - s0), z - z0 - t * (z1 - z0)))
        return d
    def tiles(s, u):
        """The scales: how far inside its edge each point is, and how far back on the scale."""
        a = (s - gill) * scales[0] / (1 - gill); b = u * scales[1]; row = np.floor(a); best = np.zeros(s.shape); back = best.copy()
        for r in (row, row - 1):
            y = a - r; x = (b + .5 * (r % 2)) % 1 - .5; d = np.hypot(y / 1.62, x / .6); on = d < 1; best = np.where(on, 1 - d, best); back = np.where(on, y / 1.62, back)
        return best, back
    def paint(p, _, u):
        s, h = side(p); k = fbm(p, 8, 2) - .5; c = coat(s, h, p, k); g = behind(s, h); on = sstep(1.0, .85, np.abs(h))
        if scales: e, y = tiles(s, u / (2 * PI)); c = c * (1 - edge * (1 - sstep(.03, .22, e)) * sstep(0, .01, g))[..., None]; c = c * (1 + edge * .35 * sstep(.3, .8, y) * sstep(0, .01, g))[..., None]
        c = c * (1 - .62 * np.exp(-(g / slack)**2) * on)[..., None]; c = c * (1 + .12 * np.exp(-((g + .012) / .008)**2) * on)[..., None]  # the edge of the gill cover
        d = line(s, p[..., 2])
        if lips: c = mix(c, hexc(lips[0]), 1 - sstep(lips[1] * .6, lips[1], d))
        return mix(c * (.9 + .2 * fbm(p, 60, 4))[..., None], hexc('#120d0b'), (1 - sstep(slack * .5, slack * 1.1, d)) * .92)
    def relief(p, u, v):
        s, h = side(p); g = behind(s, h); body = sstep(-.004, .006, g); r = fbm(p, skin, 3) * .3 + (1 - body) * .55
        if scales: e, y = tiles(s, u); r = r + (sstep(0, .14, e) * .5 + y * .45) * body * .8
        return r + np.exp(-((g + .004) / .007)**2) * .5 - np.exp(-(line(s, p[..., 2]) / .003)**2) * .8
    m.body(wide, H, C, paint, nu=nu, nv=120, power=power, bump=relief)
    P = m.parts[0]['P']; P[:, 0] = P[:, 0].mean(0); P[:, -1] = P[:, -1].mean(0)  # closes the tip of the nose
    if eyes:
        s, z, r, iris, *more = eyes; h = float((z - curve(C, np.array([s]))[0]) / curve(H, np.array([s]))[0]); a = math.acos(max(-1, min(1, math.copysign(abs(h)**(power / 2), h)))); q = m.surf(s, a, 0)
        t1 = m.surf(s + .01, a, 0) - m.surf(s - .01, a, 0); t2 = m.surf(s, a + .04, 0) - m.surf(s, a - .04, 0); n = np.cross(t1, t2); n *= math.copysign(1, n[0])
        for sg in (1, -1): lens(m, q * [sg, 1, 1], n * [sg, 1, 1], r, iris, **(more[0] if more else {}))
    m.side = side; m.gill = gill; return m


def near_line(s, z, points):
    """The distance to a line of points, all seen from the side."""
    d = np.full(np.shape(s), 9.)
    for (s0, z0), (s1, z1) in zip(points[:-1], points[1:]):
        t = np.clip(((s - s0) * (s1 - s0) + (z - z0) * (z1 - z0)) / ((s1 - s0)**2 + (z1 - z0)**2 + 1e-12), 0, 1); d = np.minimum(d, np.hypot(s - s0 - t * (s1 - s0), z - z0 - t * (z1 - z0)))
    return d


def ocellus(c, s, z, at, r, dark, ring, wob=0., wide=.45):
    """An eye spot: a dark middle with a bright ring round it."""
    d = np.hypot(s - at[0], z - at[1]) / r + wob; c = mix(c, hexc(ring), (1 - sstep(1 + wide * .8, 1 + wide, d))); return mix(c, hexc(dark), 1 - sstep(.92, 1.04, d))


def shade(back, side, belly, h, k, up=.55, low=-.45, soft=.3):
    """Dark above and pale below, as almost every fish is."""
    c = mix(np.broadcast_to(hexc(side), (*np.shape(h), 3)), hexc(back), sstep(up - soft, up + soft, h + k * .4)); return mix(c, hexc(belly), sstep(low + soft, low - soft, h + k * .3))


@life('oscar')
def _():
    # Astronotus ocellatus: a deep, thick, dark body with torn orange patches, a large mouth, and an orange ring round a black spot at the tail.
    top = [(0, .0), (.03, .045), (.1, .108), (.2, .165), (.35, .213), (.5, .22), (.68, .182), (.84, .115), (.94, .092), (1, .09)]; bot = [(0, -.022), (.03, -.066), (.1, -.115), (.22, -.17), (.42, -.206), (.6, -.194), (.76, -.13), (.9, -.088), (1, -.086)]
    def coat(s, h, p, k):
        z = p[..., 2]; c = shade('#2c2f28', '#3f4236', '#5c5638', h, k, .4, -.6); c = mix(c, hexc('#1d1f1d'), sstep(.55, .75, fbm(p * np.array([1, 1.8, .7]), 9, 5)) * .7)
        torn = fbm(p * np.array([1, 1.7, .8]), 13, 9) + .16 * (1 - np.abs(h + .25)) - .3 * sstep(.25, .8, h) - .2 * sstep(.75, .3, 1 - s) * 0
        c = mix(c, hexc('#d8641c'), sstep(.6, .67, torn) * sstep(.1, .24, s) * (1 - sstep(.86, .92, s)) * .95); c = mix(c, hexc('#b5571f'), np.exp(-((s - .16) / .05)**2 - ((h + .45) / .3)**2) * .6)
        return ocellus(c, s, z, (.945, .038), .034, '#0b0b0a', '#ec6a1c', (fbm(p, 24, 8) - .5) * .4, .5)
    m = finny('oscar', top, bot, [(0, .012), (.03, .04), (.1, .068), (.22, .092), (.4, .098), (.6, .08), (.8, .045), (.94, .024), (1, .02)], coat, (.135, .06, .0245, '#c8571d', dict(pupil=.5, rim='#23241f')), .275, [(0, -.012), (.05, -.034), (.088, -.062)], (30, 24), .3, lips=('#4b4a3a', .012))
    dark = rays('#23251f', '#34362b', 22, edge='#4a4436')
    fold(m, .3, .93, 0, [(0, .025), (.08, .05), (.35, .062), (.6, .075), (.82, .15), (.93, .17), (1, .08)], [(0, .02), (.6, .05), (.85, .13), (1, .13)], dark, spines=13, thick=.012); fold(m, .62, .92, PI, [(0, .03), (.3, .06), (.7, .15), (.9, .165), (1, .08)], [(0, .02), (.6, .08), (.85, .13), (1, .12)], dark, thick=.012)
    side_fin(m, .31, 1.75, 2.15, [(0, .12), (.25, .185), (.6, .175), (1, .09)], rays('#5a4a30', '#34362b', 13)); fold(m, .32, .37, 2.75, [(0, .2), (.3, .16), (1, .06)], [(0, .1), (1, .04)], rays('#1f211c', '#33302a', 6), mirror=True, thick=.008)
    m.tail(.965, .15, [(0, .13), (.12, .2), (.3, .235), (.5, .245), (.7, .235), (.88, .2), (1, .13)], dark, thick=.012); return m.build('oscar', 'skin', 70, .8, rough=.42)


@life('discus')
def _():
    # Symphysodon tarzoo, the green discus of the western Amazon: a disc on edge, with a tiny mouth, a red eye, nine dark bars, wavy green lines and rust-red spots on its fin below.
    top = [(0, .002), (.03, .05), (.09, .165), (.17, .27), (.28, .36), (.42, .41), (.56, .405), (.7, .335), (.83, .215), (.93, .115), (1, .09)]; bot = [(0, -.02), (.03, -.066), (.1, -.17), (.2, -.285), (.32, -.375), (.46, -.415), (.6, -.4), (.74, -.31), (.86, -.18), (.95, -.1), (1, -.088)]
    def coat(s, h, p, k):
        z = p[..., 2]; c = shade('#66602f', '#8f7f3f', '#93803c', h, k, .5, -.6); c = mix(c, hexc('#4f7f66'), sstep(.55, .95, np.abs(h)) * .6); c = mix(c, hexc('#8a3218'), (1 - sstep(.2, .34, cells(p * np.array([.2, 1, 1]), 26, 6))) * sstep(-.35, -.6, h) * .85)
        r = np.hypot(s - .5, z); wave = z * 1.0 - (s - .5) * .32 * np.sign(z) + .022 * np.sin(s * 26 + np.abs(z) * 8) + .014 * np.sin(s * 57); lines = 1 - sstep(.2, .55, np.abs(np.sin(wave * 62)))
        where = np.maximum(sstep(.62, .85, np.abs(h)), 1 - sstep(.24, .32, s)); c = mix(c, hexc('#4fa890'), lines * where * .9)
        for i, at in enumerate((.115, .255, .355, .45, .54, .63, .72, .81, .955)):
            d = np.abs(s + .03 * (z * 2.2)**2 - at + .006 * np.sin(z * 20 + i)); c = mix(c, hexc('#2a1c14'), (1 - sstep(.011, .026, d + k * .01)) * (.85 if i in (0, 8) else .5))
        return c
    m = finny('discus', top, bot, [(0, .012), (.04, .03), (.12, .052), (.28, .072), (.45, .074), (.65, .056), (.85, .028), (1, .015)], coat, (.135, .055, .031, '#c02316', dict(pupil=.5, rim='#3a2415')), .265, [(0, -.009), (.028, -.018)], (50, 44), .12, lips=('#8d6a45', .011), cover=.02)
    def bands(p, a, b, c): w = 1 - sstep(.2, .6, np.abs(np.sin((b * 5 + a * 6 + .3 * np.sin(a * 40)) * PI))); c = mix(c, hexc('#4fa890'), w * sstep(.62, .3, b) * .9); c = mix(c, hexc('#8f3a1c'), np.exp(-((b - .78) / .07)**2) * .75); c = mix(c, hexc('#8a3218'), (1 - sstep(.2, .34, cells(p, 26, 6))) * (p[..., 2] < 0) * .85); return mix(c, hexc('#141110'), np.exp(-((b - .5) / .08)**2) * .45)
    long = rays('#4b4a34', '#7b4a2a', 40, marks=bands, edge='#8fc4c4')
    fold(m, .22, .955, 0, [(0, .02), (.1, .055), (.4, .085), (.7, .12), (.88, .16), (.96, .13), (1, .06)], [(0, .02), (.5, .06), (.85, .13), (1, .14)], long, thick=.007, na=60); fold(m, .3, .955, PI, [(0, .02), (.12, .06), (.4, .09), (.7, .13), (.88, .165), (.96, .13), (1, .06)], [(0, .02), (.5, .06), (.85, .13), (1, .14)], long, thick=.007, na=60)
    side_fin(m, .3, 1.68, 1.86, [(0, .13), (.25, .19), (.6, .17), (1, .08)], rays('#b59a62', '#cbb98c', 12, dark=.25), thick=.003); fold(m, .33, .365, 2.85, [(0, .28), (.2, .2), (1, .05)], [(0, .2), (1, .05)], rays('#a3431f', '#4aa6a6', 5), mirror=True, thick=.007)
    m.tail(.97, .135, [(0, .17), (.1, .2), (.5, .21), (.9, .2), (1, .17)], rays('#a5875a', '#cfc3a2', 14, edge='#9fbcb4', dark=.22), thick=.009); return m.build('discus', 'skin', 70, .55, rough=.36)


@life('freshwater-angelfish')
def _():
    # Pterophyllum scalare: a silver diamond on edge with four dark bars, very tall swept fins, and two long threads below.
    top = [(0, .012), (.03, .045), (.1, .115), (.2, .205), (.33, .31), (.45, .37), (.54, .37), (.68, .285), (.82, .16), (.93, .085), (1, .075)]; bot = [(0, -.012), (.03, -.04), (.1, -.1), (.2, -.185), (.34, -.3), (.47, -.37), (.56, -.365), (.7, -.27), (.83, -.15), (.94, -.082), (1, -.075)]
    BAR = '#17171a'
    def coat(s, h, p, k):
        z = p[..., 2]; c = shade('#8a8a70', '#c9cdc6', '#e3e6e2', h, k, .7, -.3); c = mix(c, hexc('#8a6f43'), sstep(.5, .95, h) * (1 - sstep(.12, .3, s)) * .7); c = c * (.92 + .16 * fbm(p * np.array([1, 1, 3]), 40, 3))[..., None]
        for at, bend, w, dark in ((.125, .06, .017, .9), (.43, -.02, .032, .95), (.665, .16, .04, 1), (.985, 0, .03, .95)): c = mix(c, hexc(BAR), (1 - sstep(w * .75, w * 1.25, np.abs(s - at - bend * np.abs(z)))) * dark)
        for at in (.27, .555, .8): c = mix(c, hexc('#5d5f58'), (1 - sstep(.006, .016, np.abs(s - at))) * .4 * sstep(.0, .3, h))
        return c
    m = finny('freshwater-angelfish', top, bot, [(0, .008), (.04, .022), (.12, .042), (.28, .06), (.45, .06), (.65, .045), (.85, .022), (1, .013)], coat, (.14, .035, .032, '#c9a13a', dict(pupil=.52, rim='#4a4636')), .27, [(0, 0), (.026, -.012)], (40, 36), .1, lips=('#a59c80', .009), cover=.02)
    def bar(p, a, b, c): c = mix(c, hexc(BAR), (1 - sstep(.13, .2, np.abs(a - .77 + .2 * (1 - b)))) * .95); return mix(c, hexc('#5a5c58'), (1 - sstep(.02, .06, np.abs(((b * 7 + a * 2) % 1) - .5))) * .5 * (a > .8))
    up = rays('#b8bcb2', '#d4d8d4', 30, marks=bar, dark=.24)
    fold(m, .4, .955, 0, [(0, .03), (.2, .13), (.45, .3), (.68, .56), (.78, .68), (.87, .42), (.95, .2), (1, .08)], [(0, .03), (.45, .26), (.78, .62), (.9, .32), (1, .14)], up, thick=.009, na=70, nb=18, share=.2)
    fold(m, .47, .955, PI, [(0, .04), (.2, .2), (.42, .44), (.6, .68), (.7, .72), (.82, .4), (.93, .18), (1, .07)], [(0, .05), (.42, .36), (.7, .66), (.86, .32), (1, .14)], up, thick=.009, na=70, nb=18, share=.2)
    side_fin(m, .3, 1.68, 1.86, [(0, .1), (.25, .17), (.6, .15), (1, .07)], rays('#c4c8c0', '#d8dcd6', 10, dark=.2), thick=.003)
    for sg in (1, -1): q = m.surf(.36, 2.9, .2) * [sg, 1, 1]; m.tube([q, q + [sg * .012, -.1, -.2], q + [sg * .03, -.27, -.42], q + [sg * .03, -.5, -.6]], [(0, .013), (.15, .009), (.5, .004), (1, .0012)], plain('#dfe3e6', '#b6bcc2'), nu=7, nv=30, share=.03)
    m.tail(.97, .15, [(0, .42), (.05, .32), (.14, .245), (.5, .22), (.86, .245), (.95, .32), (1, .42)], rays('#c2c6be', '#dcdfdc', 14, marks=lambda p, a, b, c: mix(c, hexc('#5a5c58'), (1 - sstep(.05, .1, np.abs(b - .6))) * .5), dark=.22), thick=.008); return m.build('freshwater-angelfish', 'skin', 70, .5, rough=.32)


@life('peacock-bass')
def _():
    # Cichla monoculus: a strong golden-green hunter with a big jaw, three short dark bars, a notch between its back fins and an eye spot on its tail.
    top = [(0, .008), (.03, .03), (.1, .07), (.2, .115), (.32, .148), (.45, .152), (.62, .125), (.8, .082), (.92, .06), (1, .058)]; bot = [(0, -.018), (.03, -.05), (.1, -.082), (.22, -.118), (.4, -.142), (.58, -.128), (.75, -.085), (.9, -.058), (1, -.056)]
    def coat(s, h, p, k):
        z = p[..., 2]; c = shade('#4c5a26', '#a89a35', '#efe0a4', h, k, .55, -.55); c = mix(c, hexc('#e79a2b'), sstep(-.1, -.5, h) * (1 - sstep(.35, .55, s)) * .75); c = mix(c, hexc('#c7b23c'), sstep(.6, .75, noise(p, 60, 3)) * .4 * (np.abs(h) < .6))
        for at, w, deep in ((.36, .026, -.15), (.56, .025, -.1), (.75, .022, -.05)): c = mix(c, hexc('#1c2115'), (1 - sstep(w * .55, w * 1.4, np.abs(s - at) + .04 * np.maximum(0, -h))) * sstep(deep - .3, deep + .15, h + k * .4) * .88)
        blot = cells(p * np.array([.5, 1, 1.4]), 22, 3); c = mix(c, hexc('#20241a'), (1 - sstep(.25, .42, blot)) * np.exp(-((s - .33) / .09)**2 - ((h + .25) / .25)**2) * .8); return c
    m = finny('peacock-bass', top, bot, [(0, .012), (.04, .036), (.12, .06), (.25, .076), (.42, .078), (.6, .062), (.8, .036), (.93, .022), (1, .018)], coat, (.15, .062, .0195, '#c23a1b', dict(pupil=.5, rim='#6b6a2a')), .285, [(0, -.004), (.05, -.022), (.125, -.052)], (62, 40), .16, lips=('#8d8a3f', .008))
    white = lambda p, a, b, c: mix(c, hexc('#dfe6c0'), 1 - sstep(.18, .28, cells(p, 34, 7)))
    fold(m, .33, .66, 0, [(0, .03), (.12, .085), (.35, .1), (.7, .075), (1, .02)], [(0, .03), (1, .05)], rays('#5f6a35', '#46542c', 15, marks=white), spines=13, thick=.01); fold(m, .665, .885, 0, [(0, .04), (.15, .1), (.4, .1), (1, .045)], [(0, .05), (.5, .1), (1, .08)], rays('#5b6a34', '#3f5a48', 16, marks=white), thick=.01)
    fold(m, .7, .87, PI, [(0, .03), (.2, .085), (.5, .09), (1, .04)], [(0, .05), (.5, .1), (1, .08)], rays('#d2602a', '#a83c1c', 12), thick=.009); side_fin(m, .31, 1.75, 2.1, [(0, .1), (.25, .15), (.6, .135), (1, .06)], rays('#b8a45c', '#c9b87c', 13, dark=.25), thick=.004); fold(m, .33, .375, 2.75, [(0, .125), (.4, .1), (1, .04)], [(0, .08), (1, .03)], rays('#d9642a', '#b03f1c', 6), mirror=True, thick=.008)
    def caudal(p, a, b): c = rays('#6e7038', '#5a6a4a', 16, marks=lambda p, a, b, c: mix(np.where((p[..., 2] > .012)[..., None], white(p, a, b, c), c), hexc('#c4501f'), sstep(.56, .72, a) * .85))(p, a, b); s = .5 - p[..., 1]; return ocellus(c, s, p[..., 2], (1.045, .02), .022, '#0f1210', '#e8c23a', (fbm(p, 40, 8) - .5) * .3, .5)
    m.tail(.96, .125, [(0, .19), (.1, .195), (.5, .18), (.9, .195), (1, .19)], caudal, thick=.01); return m.build('peacock-bass', 'skin', 70, .7, rough=.4)


@life('payara')
def _():
    # Hydrolycus scomberoides: the vampire fish, with two long fangs that stand up from its lower jaw, a slanting mouth and a silver body like a blade.
    top = [(0, .05), (.02, .066), (.06, .08), (.16, .1), (.28, .118), (.42, .122), (.6, .108), (.8, .076), (.93, .05), (1, .048)]; bot = [(0, .024), (.02, -.012), (.05, -.052), (.09, -.088), (.15, -.113), (.26, -.126), (.42, -.126), (.58, -.106), (.78, -.062), (.92, -.042), (1, -.04)]
    jaw = [(0, .04), (.03, .012), (.065, -.03), (.108, -.07)]
    def coat(s, h, p, k):
        z = p[..., 2]; c = shade('#3f423c', '#a3a294', '#c9c8bd', h, k, .62, -.5, .4); c = c * (.92 + .14 * fbm(p * np.array([1, 3, 1]), 50, 3))[..., None]; c = mix(c, hexc('#d9cfae'), (1 - sstep(.05, .2, s)) * .35)
        c = mix(c, hexc('#c98f8c'), np.exp(-((h - .22) / .07)**2) * sstep(.25, .4, s) * .45); gape = near_line(s, z, jaw[:3]); c = mix(c, hexc('#3f201c'), (1 - sstep(.0045, .0075, gape + .03 * s)) * .95)  # its mouth never closes over the fangs
        return mix(c, hexc('#16191b'), 1 - sstep(.8, 1.1, np.hypot((s - .272) / .0135, (h - .1) / .26)))
    m = finny('payara', top, bot, [(0, .01), (.03, .022), (.1, .035), (.22, .044), (.4, .046), (.6, .036), (.8, .021), (.94, .013), (1, .011)], coat, (.082, .046, .0225, '#cfc27a', dict(pupil=.46, rim='#5f6462')), .25, jaw, (95, 52), .1, lips=('#87887c', .007), cover=.035, slack=.0018)
    bone = plain('#f4f0e2', '#d8cfb4')
    for sg in (1, -1):
        q = m.surf(.036, 0, 1); w = float(curve(m._w, np.array([.036]))[0]); m.tube([[sg * w * .62, .5 - .024, -.006], [sg * w * .97, .5 - .02, .016], [sg * w * .97, .5 - .022, .04], [sg * w * .74, .5 - .033, .066]], [(0, .0044), (.4, .0038), (1, .0004)], bone, nu=8, nv=14, share=.03)
        for i in range(8): s = .012 + .0115 * i; w = float(curve(m._w, np.array([s]))[0]); z = float(np.interp(s, [a for a, _ in jaw], [b for _, b in jaw])); m.tube([[sg * w * .86, .5 - s, z - .007], [sg * w * .99, .5 - s - .004, z + (.006 if i % 3 else .011)]], [(0, .0016), (1, .0003)], bone, nu=5, nv=5, share=.01)
    grey = rays('#5d5f58', '#33352f', 14, dark=.3); fold(m, .575, .665, 0, [(0, .08), (.25, .12), (1, .035)], [(0, .06), (1, .03)], grey, thick=.007); fold(m, .67, .935, PI, [(0, .05), (.12, .075), (.4, .045), (1, .025)], [(0, .05), (1, .03)], rays('#8a6a66', '#5d4a48', 28, edge='#33302e'), thick=.007, na=50); fold(m, .87, .895, 0, [(0, .02), (.5, .03), (1, .012)], [(0, .03), (1, .01)], rays('#7f8785', None, 3), thick=.005)
    side_fin(m, .265, 2.3, 2.6, [(0, .215), (.25, .18), (.6, .11), (1, .05)], rays('#6d6a56', '#3a3b34', 12), fan=(.02, -.45), lift=.5); fold(m, .52, .55, 2.85, [(0, .075), (1, .03)], [(0, .05), (1, .02)], grey, mirror=True, thick=.006)
    m.tail(.965, .11, [(0, .175), (.1, .165), (.5, .125), (.9, .165), (1, .175)], rays('#6b5d58', '#3a2a2a', 16, at=.5, edge='#241c1c'), thick=.008); return m.build('payara', 'skin', 70, .5, rough=.28)


@life('arapaima')
def _():
    # Arapaima gigas: a giant with a small bony head, a back fin and belly fin set far back by a tiny round tail, and huge scales edged with red.
    top = [(0, .008), (.02, .018), (.06, .03), (.12, .046), (.2, .062), (.32, .072), (.5, .073), (.68, .062), (.84, .042), (.95, .027), (1, .022)]; bot = [(0, -.008), (.02, -.022), (.06, -.038), (.13, -.056), (.24, -.069), (.4, -.074), (.58, -.07), (.74, -.054), (.88, -.034), (1, -.021)]
    LONG, ROUND = 42, 21
    def coat(s, h, p, k):
        c = shade('#363a33', '#5f6157', '#b5aa92', h, k, .5, -.75); c = mix(c, hexc('#4d5145'), (1 - sstep(.14, .2, s)) * .7); c = c * (1 - .3 * (1 - sstep(.12, .2, s)) * (1 - sstep(.05, .22, np.abs(np.sin(noise(p, 55, 4) * 9)))))[..., None]
        a = (s - .19) * LONG / .81; ang = np.arctan2(p[..., 0] / .06, p[..., 2] / .07); b = (ang / (2 * PI) + .5) * ROUND; row = np.floor(a); red = np.zeros(s.shape)
        for r in (row, row - 1): y = a - r; x = (b + .5 * (r % 2)) % 1 - .5; d = np.hypot(y / 1.62, x / .6); red = np.where(d < 1, np.exp(-((1 - d) / .16)**2) * (y > .6), red)
        c = mix(c, hexc('#b02a1e'), red * sstep(.3, .75, s + k * .2) * sstep(.75, .3, h) * .95); return mix(c, hexc('#8c3a2c'), sstep(.7, 1, s) * .25)
    m = finny('arapaima', top, bot, [(0, .012), (.02, .027), (.06, .036), (.13, .046), (.25, .056), (.42, .058), (.6, .048), (.8, .026), (.94, .012), (1, .009)], coat, (.062, .012, .0075, '#c98a3a', dict(pupil=.5, rim='#2f3a34')), .175, [(0, .002), (.025, -.002), (.052, -.014)], (LONG, ROUND), .34, power=2.3, lips=('#5d6b5c', .006), cover=.018, slack=.0016, bump=1)
    marks = lambda p, a, b, c: mix(c, hexc('#8f3a2a'), (1 - sstep(.2, .34, cells(p, 40, 6))) * .5)
    dark = rays('#3b423c', '#4a322c', 34, marks=marks, edge='#6d2a22'); fold(m, .69, .975, 0, [(0, .02), (.12, .045), (.5, .052), (.85, .058), (1, .025)], [(0, .02), (.6, .03), (.9, .05), (1, .045)], dark, na=56); fold(m, .73, .975, PI, [(0, .02), (.12, .045), (.5, .052), (.85, .058), (1, .025)], [(0, .02), (.6, .03), (.9, .05), (1, .045)], dark, na=56)
    side_fin(m, .19, 2.2, 2.6, [(0, .1), (.3, .1), (.7, .075), (1, .035)], rays('#4a4d46', '#5a433a', 10), fan=(.1, -.6), lift=.6); fold(m, .5, .52, 2.75, [(0, .055), (.5, .05), (1, .02)], [(0, .04), (1, .015)], rays('#414a43', '#6d3a30', 6), mirror=True)
    m.tail(.985, .05, [(0, .03), (.15, .07), (.5, .092), (.85, .07), (1, .03)], rays('#3b3a34', '#5e2a22', 16, marks=marks), thick=.007); return m.build('arapaima', 'skin', 70, .9, rough=.4)


@life('electric-eel')
def _():
    # Electrophorus varii: a knifefish and not a true eel, with a broad flat head, tiny eyes, an orange throat, and one very long fin below its body.
    top = [(0, .006), (.008, .013), (.03, .02), (.07, .027), (.13, .033), (.25, .035), (.45, .031), (.7, .021), (.9, .01), (1, .003)]; bot = [(0, -.004), (.008, -.014), (.03, -.023), (.07, -.031), (.13, -.037), (.25, -.038), (.45, -.032), (.7, -.02), (.9, -.009), (1, -.003)]
    def coat(s, h, p, k):
        c = shade('#3b382c', '#4c4634', '#75603a', h, k, .3, -.8); low = sstep(.12, -.32, h + k * .9); c = mix(c, hexc('#dd7a32'), low * (1 - sstep(.09, .2, s + k * .05)) * .95); c = mix(c, hexc('#b98a4c'), low * sstep(.1, .2, s) * (1 - sstep(.3, .6, s)) * .55)
        c = mix(c, hexc('#c9a86a'), (1 - sstep(.09, .17, cells(p * np.array([1, .6, 1]), 70, 4))) * sstep(.13, .2, s) * (np.abs(h) < .5) * .4)  # small pits of its electric sense
        return mix(c, hexc('#8f8a74'), (1 - sstep(.05, .12, cells(p, 130, 9))) * (1 - sstep(.08, .14, s)) * .5)
    m = finny('electric-eel', top, bot, [(0, .012), (.008, .021), (.03, .029), (.07, .032), (.13, .032), (.25, .029), (.45, .023), (.7, .013), (.9, .006), (1, .002)], coat, (.026, .012, .0032, '#7d93a0', dict(pupil=.55, rim='#2e2b22')), .108, [(0, .001), (.012, -.003), (.03, -.009)], None, power=2.3, lips=('#7d5a36', .0045), cover=.008, slack=.0012, rough=.25)
    fold(m, .15, .995, PI, [(0, .004), (.05, .018), (.4, .026), (.8, .022), (1, .008)], [(0, .004), (1, .01)], rays('#6d5b3c', '#4c4330', 90, dark=.3, edge='#2e2a20'), thick=.005, na=110, nb=7, share=.16)
    side_fin(m, .114, 1.4, 2.0, [(0, .032), (.3, .044), (.7, .042), (1, .026)], rays('#5b5038', '#8f7a48', 9), lift=.5, thick=.0025)
    for sg in (1, -1): m.tube([[sg * .012, .492, .008], [sg * .0135, .501, .0095]], [(0, .0022), (1, .0014)], plain('#8d7a55'), nu=8, nv=5, share=.01)
    return m.build('electric-eel', 'skin', 90, .4, rough=.25)


def barbel(m, sg, s, x, z, points, r=.0035, colour='#d9d2c4'):
    q = np.array([sg * x, .5 - s, z]); m.tube([q, *[q + np.array([sg * a, b, c]) for a, b, c in points]], [(0, r), (.5, r * .7), (1, r * .22)], plain(colour, '#a59c8a'), nu=7, nv=36, share=.02)


@life('red-tailed-catfish')
def _():
    # Phractocephalus hemioliopterus: a huge flat head with spots, a cream band along its side, a red tail and three pairs of whiskers.
    top = [(0, .01), (.02, .022), (.07, .05), (.15, .083), (.25, .112), (.36, .13), (.5, .12), (.68, .09), (.85, .062), (.95, .055), (1, .056)]; bot = [(0, -.012), (.02, -.03), (.07, -.055), (.16, -.078), (.28, -.092), (.42, -.098), (.6, -.088), (.78, -.062), (.92, -.05), (1, -.05)]
    def coat(s, h, p, k):
        z = p[..., 2]; edge = -.012 + .018 * np.sin(s * 9 - .6) + k * .025 - .02 * (1 - sstep(0, .12, s)); c = mix(np.broadcast_to(hexc('#efe6cc'), p.shape), hexc('#3a352a'), sstep(-.006, .008, z - edge))
        c = mix(c, hexc('#6b6246'), sstep(-.004, .01, z - edge) * (1 - sstep(.22, .33, s)) * .75); c = mix(c, hexc('#1d1a15'), (1 - sstep(.2, .32, cells(p, 62, 3))) * sstep(.0, .02, z - edge) * (1 - sstep(.28, .42, s)) * .85)
        c = mix(c, hexc('#e3c67a'), np.exp(-((z - edge) / .008)**2) * sstep(.25, .35, s) * .6); belly = sstep(-.35, -.6, h - .3 * sstep(.75, .95, s)) * sstep(.24, .32, s + k * .04) * (1 - sstep(.86, .94, s)); c = mix(c, hexc('#4a443a'), belly * .9); return mix(c, hexc('#c9652a'), sstep(.93, 1, s) * .6)
    m = finny('red-tailed-catfish', top, bot, [(0, .03), (.012, .055), (.04, .083), (.1, .112), (.2, .128), (.32, .118), (.5, .088), (.7, .054), (.87, .03), (1, .02)], coat, (.115, .052, .0125, '#caa62e', dict(pupil=.5, rim='#c9b04a')), .285, [(0, -.004), (.05, -.017), (.078, -.02)], None, power=2.5, lips=('#d9cdb0', .009), cover=.035, slack=.0028, skin=50)
    red = lambda n: rays('#2b2620', '#d9571c', n, at=.62); fold(m, .345, .47, 0, [(0, .13), (.15, .155), (.6, .11), (1, .05)], [(0, .06), (1, .05)], red(8), thick=.012); fold(m, .72, .87, 0, [(0, .02), (.5, .06), (.8, .055), (1, .02)], [(0, .05), (1, .04)], rays('#3a3026', '#c9551f', 9), thick=.012)
    fold(m, .73, .86, PI, [(0, .06), (.3, .1), (1, .04)], [(0, .07), (1, .04)], red(8), thick=.01); side_fin(m, .3, 2.0, 2.5, [(0, .17), (.3, .165), (.7, .12), (1, .06)], rays('#26221c', '#4a3a2a', 10), fan=(.15, -.7), lift=.75, thick=.008); fold(m, .58, .62, 2.6, [(0, .09), (.4, .09), (1, .04)], [(0, .06), (1, .03)], red(6), mirror=True, thick=.008)
    m.tail(.965, .14, [(0, .2), (.12, .21), (.35, .165), (.5, .145), (.65, .165), (.88, .21), (1, .2)], rays('#d2491a', '#e8692a', 17, dark=.4), thick=.013)
    for sg in (1, -1):
        barbel(m, sg, .022, .062, .002, [(.1, .03, .02), (.2, -.06, -.02), (.24, -.2, -.06), (.22, -.36, -.07)], .0052, '#4a4438'); barbel(m, sg, .06, .06, -.047, [(.05, .02, -.05), (.09, -.04, -.1), (.1, -.13, -.13)], .004, '#efe8d6'); barbel(m, sg, .05, .03, -.047, [(.015, .03, -.05), (.03, 0, -.1), (.035, -.06, -.125)], .0036, '#efe8d6')
    return m.build('red-tailed-catfish', 'skin', 60, .6, rough=.34)


@life('tiger-shovelnose-catfish')
def _():
    # Pseudoplatystoma tigrinum: a long, flat snout like a shovel, and a pale body with narrow, looping black stripes.
    top = [(0, .006), (.02, .013), (.08, .024), (.17, .043), (.27, .066), (.36, .082), (.5, .08), (.7, .061), (.87, .041), (.96, .036), (1, .037)]; bot = [(0, -.008), (.02, -.014), (.08, -.024), (.18, -.038), (.3, -.056), (.45, -.066), (.62, -.057), (.8, -.038), (.93, -.032), (1, -.032)]
    def coat(s, h, p, k):
        z = p[..., 2]; c = shade('#7f7461', '#b7ad99', '#f3f0e6', h, k, .5, -.35, .28)
        warp = (fbm(p * np.array([.3, 1, .35]), 11, 4) - .5) * 2.6 + .5 * np.sin(z * 55 + np.floor(s * 9) * 2); x = s * 23 + warp; bars = 1 - sstep(.17, .34, np.abs(np.abs((x % 1) - .5) - .27 * sstep(-.5, .3, h)) * 1.9); holes = sstep(.36, .43, fbm(p * np.array([.3, 1, .6]), 20, 11) + .1 * h)  # each stripe is a narrow loop
        c = mix(c, hexc('#221d18'), bars * holes * sstep(.25, .33, s) * sstep(-.42, -.2, h) * .92); c = mix(c, hexc('#221d18'), (1 - sstep(.18, .3, cells(p * np.array([.6, 1, 1]), 44, 8))) * sstep(.3, .36, s) * np.exp(-((h + .42) / .16)**2) * .85)
        head = 1 - sstep(.24, .32, s); c = mix(c, hexc('#5c5140'), head * sstep(0, .5, h) * .7); streak = 1 - sstep(.004, .008, np.abs(z - .004 - .06 * s)); return mix(c, hexc('#2f2920'), streak * head * sstep(.06, .12, s) * .6)
    m = finny('tiger-shovelnose-catfish', top, bot, [(0, .022), (.012, .037), (.05, .05), (.13, .056), (.24, .067), (.34, .072), (.5, .061), (.7, .038), (.88, .019), (1, .013)], coat, (.185, .038, .0075, '#b8a878', dict(pupil=.55, rim='#4a4234')), .295, [(0, -.002), (.05, -.007), (.098, -.011)], None, power=2.4, lips=('#c9bca4', .005), cover=.03, slack=.002)
    spots = lambda n: rays('#cfc6b2', '#b5ab96', n, marks=lambda p, a, b, c: mix(c, hexc('#221d18'), (1 - sstep(.2, .32, cells(p * np.array([1, 1, 1.]), 48, 6))) * .92), dark=.25)
    fold(m, .37, .455, 0, [(0, .11), (.15, .125), (.6, .08), (1, .03)], [(0, .05), (1, .03)], spots(7), thick=.009); fold(m, .73, .83, 0, [(0, .012), (.6, .035), (1, .012)], [(0, .04), (1, .02)], spots(6), thick=.008); fold(m, .72, .83, PI, [(0, .045), (.35, .07), (1, .03)], [(0, .05), (1, .03)], spots(9), thick=.008)
    side_fin(m, .305, 2.0, 2.5, [(0, .11), (.3, .11), (.7, .085), (1, .04)], spots(9), fan=(.15, -.7), lift=.7, thick=.006); fold(m, .56, .59, 2.6, [(0, .07), (.4, .07), (1, .03)], [(0, .04), (1, .02)], spots(6), mirror=True, thick=.006)
    m.tail(.965, .11, [(0, .2), (.12, .165), (.3, .1), (.5, .07), (.7, .1), (.88, .165), (1, .2)], spots(17), thick=.009)
    for sg in (1, -1): barbel(m, sg, .03, .043, .001, [(.05, .05, -.03), (.09, .03, -.09), (.13, -.1, -.13), (.14, -.24, -.12)], .0036, '#5b5244'); barbel(m, sg, .1, .036, -.022, [(.02, .02, -.04), (.04, -.03, -.08), (.05, -.1, -.1)], .0028, '#ece6d8'); barbel(m, sg, .085, .016, -.022, [(.008, .02, -.035), (.014, 0, -.07), (.02, -.05, -.09)], .0026, '#ece6d8')
    return m.build('tiger-shovelnose-catfish', 'skin', 60, .5, rough=.34)


# --- animals with a skin of their own -------------------------------------------------------------------
STILL = lambda p: np.zeros((len(p), 3))  # for a hard part that no joint moves


@life('ocellate-river-stingray')
def _():
    # Potamotrygon motoro: a round disc with raised eyes, yellow spots inside dark rings, and a short, thick tail with a sting.
    m = Model(); nt, nr = 150, 23; th = np.linspace(0, 2 * PI, nt); k = np.concatenate([np.linspace(0, 1, nr), np.linspace(1, 0, nr)]); up = np.arange(2 * nr) < nr; R0 = .36
    K, T = np.meshgrid(k, th, indexing='ij'); front = np.cos(T); rad = R0 * (1 + .035 * front**7 * (front > 0) - .03 * np.abs(np.sin(T))**2 - .05 * np.maximum(0, -front)**6); f = K**.85
    x = rad * f * np.sin(T); y = .13 + rad * f * np.cos(T); r = f; hump = lambda a, b, s1, s2: np.exp(-((x - a) / s1)**2 - ((y - b) / s2)**2)
    top = .05 * (1 - r**2.2) + .046 * hump(0, .16, .1, .15) + .014 * hump(0, -.02, .04, .2) + .03 * (hump(.062, .235, .024, .032) + hump(-.062, .235, .024, .032)); low = -.022 * (1 - r**3)
    P = np.stack([x, y, np.where(up[:, None], top, low) + .012 * r**4 * np.sin(T * 9)], -1); g = np.random.default_rng(4); spots = []
    for ring, n, size in ((0, 1, .024), (.12, 6, .025), (.21, 10, .024), (.285, 17, .019), (.33, 34, .0105)):
        for i in range(n): a = (i + .5 * (n % 2) + g.uniform(-.2, .2)) / n * 2 * PI; q = ring + g.uniform(-.012, .012) * (ring < .3); spots.append((q * math.sin(a) * .96, .13 + q * math.cos(a), size * g.uniform(.82, 1.15)))
    def paint(p, v, u):  # the grid runs from the middle to the rim above, and back again below
        a, b = p[..., 0], p[..., 1]; n = fbm(p, 9, 3); c = np.broadcast_to(hexc('#8a6f3f'), p.shape) * (.72 + .55 * n)[..., None]; c = mix(c, hexc('#5a4526'), sstep(.55, .7, fbm(p, 24, 8)) * .5)
        for i, (sx, sy, sr) in enumerate(spots):
            w = np.arctan2(a - sx, b - sy); d = np.hypot(a - sx, b - sy) / sr * (1 + .04 * np.sin(w * 2 + i)); c = mix(c, hexc('#2a1d10'), (1 - sstep(1.18, 1.42, d)) * .92); c = mix(c, hexc('#e2a83c'), 1 - sstep(.78, .95, d)); c = mix(c, hexc('#8f6a33'), (1 - sstep(.2, .5, d)) * .55)
        for sg in (1, -1): c = mix(c, hexc('#0e0b08'), 1 - sstep(.75, 1.1, np.hypot((a - sg * .072) / .017, (b - .196) / .013)))  # it breathes in through a hole behind each eye
        under = np.broadcast_to(hexc('#efe9dc'), p.shape) * (.93 + .1 * n)[..., None]; q = np.hypot(a, b - .13) / R0; under = mix(under, hexc('#7d6a4c'), sstep(.8, .95, q) * .7); under = mix(under, hexc('#4a2f28'), (1 - sstep(.003, .006, np.abs(b - .345 + 6 * a * a))) * (np.abs(a) < .035))
        for sg in (1, -1):
            under = mix(under, hexc('#6b4a40'), 1 - sstep(.5, 1.1, np.hypot((a - sg * .03) / .011, (b - .368) / .006)))
            for j in range(5): under = mix(under, hexc('#7a5348'), 1 - sstep(.6, 1.1, np.hypot((a - sg * (.085 - .007 * j)) / .015, (b - .255 + .031 * j) / .0035)))
        return np.where(v[..., None] < .5, c, under)
    m.add(P.transpose(1, 0, 2), lambda p, u, v: paint(p, v, u), 1.0, lambda p, u, v: fbm(p, 60, 3) * .5 + (1 - np.minimum(cells(p, 90), .6)) * .5, False)
    dark = lambda p, a, b: mix(np.broadcast_to(hexc('#4a3a22'), p.shape) * (.7 + .6 * fbm(p, 40, 3))[..., None], hexc('#8a6f3f'), sstep(-.33, -.2, p[..., 1]) * .95)
    m.tube([(0, -.06, .022), (0, -.16, .014), (0, -.27, .011), (0, -.38, .009), (0, -.49, .006), (.004, -.6, .003)], [(0, .012), (.18, .034), (.36, .025), (.6, .014), (.85, .007), (1, .0015)], dark, nu=16, nv=40, share=.16)
    m._w = m._h = [(0, .01), (1, .01)]; m._c = [(0, .012), (1, .006)]; m.foil(lambda a: np.array([0, -.4 - .17 * a, .014 - .012 * a]), [0, -.2, 1], [(0, .004), (.3, .013), (1, .003)], [(0, .01), (1, .01)], rays('#3a2c18', None, 14), .003, na=20, nb=6, share=.03)
    m.tube([(0, -.3, .024), (0, -.36, .027), (0, -.425, .021)], [(0, .0065), (.6, .0045), (1, .0004)], plain('#d8ccae', '#a89874', 60), nu=8, nv=12, flat=.5, share=.03)
    for sg in (1, -1):
        m.foil(lambda a, sg=sg: np.array([sg * (.025 + .085 * a), -.175 + .045 * a, .0]), [sg * .35, -1, -.05], [(0, .07), (.5, .1), (.8, .085), (1, .03)], [(0, 0), (1, 0)], rays('#8a6f3f', '#6b5430', 12), .009, na=20, nb=8, share=.06)
        i, j = np.unravel_index(np.argmin(np.hypot(x - sg * .074, y - .238) + (~up)[:, None] * 9), x.shape); q = P[i, j]; lens(m, q, (sg * .85, .3, .5), .0125, '#b8923a', pupil=.5, flat=.7, slit=(1, .7), rim='#4a3a20')
    return m.build('ocellate-river-stingray', 'skin', 90, .6, rough=.45)


@life('green-anaconda')
def _():
    # Eunectes murinus: a very thick olive snake with pairs of dark oval blotches, yellow-centred spots on its sides, and an orange streak behind each eye.
    m = Model(); nv, nu = 330, 27; t = np.linspace(0, 1, nv); y = .5 - t; sway = .062 * np.sin((t - .1) * 4.1 * PI) * sstep(.03, .2, t) * (1 - .35 * t); C = np.stack([sway, y, 0 * t], -1)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); X = np.stack([-T[:, 1], T[:, 0], 0 * t], -1); a = np.linspace(0, 2 * PI, nu)  # X points to its right
    W = curve([(0, .003), (.004, .0072), (.012, .0105), (.022, .0135), (.032, .0145), (.042, .0118), (.056, .0112), (.1, .0165), (.22, .0245), (.45, .028), (.66, .0245), (.82, .0155), (.93, .007), (1, .001)], t); H = curve([(0, .003), (.004, .006), (.012, .0078), (.022, .0098), (.032, .0102), (.042, .0096), (.056, .0102), (.1, .0155), (.22, .0232), (.45, .0262), (.66, .023), (.82, .0148), (.93, .0068), (1, .001)], t)
    sa, ca = np.sin(a), np.cos(a); flat = np.where(ca < 0, .8, 1.); P = C[None] + sa[:, None, None] * X[None] * W[None, :, None]; P[..., 2] += (ca * flat)[:, None] * H + (.028 - H) * -.8; P[:, 0] = P[:, 0].mean(0); P[:, -1] = P[:, -1].mean(0); arc = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(C, axis=0), axis=1)]))
    def tile(v, u, n=168, w=27):
        q, b = v * n, u * w; r = q + b; s = q - b; return np.maximum(np.abs(r % 1 - .5), np.abs(s % 1 - .5)) * 2  # small smooth scales, 1 at their edges
    def paint(p, u, v):
        g = np.minimum(u, 1 - u) * 2 * PI; right = u < .5; al = np.interp(v, t, arc); n = fbm(p, 12, 3) - .5; wid = np.interp(v, t, W); c = mix(np.broadcast_to(hexc('#565736'), p.shape), hexc('#7d7845'), sstep(.6, 1.7, g + n)); c = mix(c, hexc('#d1c068'), sstep(1.95, 2.35, g + n * .4))
        q = al * 42 + np.where(right, .0, .33); i = np.floor(q); d = np.hypot((q - i - .5) / .36, (g - .52) / .44) + (fbm(p, 60, 5) - .5) * .35; body = sstep(.05, .07, v); c = mix(c, hexc('#15170f'), (1 - sstep(.86, 1.02, d)) * body); c = mix(c, hexc('#4b4f2c'), np.exp(-((d - 1.14) / .1)**2) * .5 * body)
        q = al * 42 + np.where(right, .5, .83); d = np.hypot((q - np.floor(q) - .5) / .36, (g - 1.72) / .34) + (fbm(p, 60, 6) - .5) * .35; c = mix(c, hexc('#15170f'), (1 - sstep(.88, 1.05, d)) * body * .95); c = mix(c, hexc('#d9b53a'), (1 - sstep(.4, .56, d)) * body)
        c = mix(c, hexc('#1d1d14'), sstep(.52, .6, noise(p, 95, 7)) * sstep(2.3, 2.5, g) * .8 * body)
        yy = .5 - p[..., 1]; hd = 1 - sstep(.046, .06, v); c = mix(c, hexc('#4e5232'), hd * (1 - sstep(1.0, 1.4, g)) * .8); low = np.abs(g - (1.12 + (yy - .013) * 16)); c = mix(c, hexc('#c9812c'), (1 - sstep(.12, .2, low)) * hd * sstep(.014, .017, yy)); c = mix(c, hexc('#14150e'), np.exp(-((low - .27) / .06)**2) * hd * sstep(.014, .017, yy) * .85)
        c = mix(c, hexc('#15120c'), (1 - sstep(.03, .07, np.abs(g - 1.86 + 5 * yy))) * (yy < .034) * sstep(.001, .004, yy)); return c
    # Its skin is laid out in four long strips, because one strip would be too narrow for such a long animal.
    body = Plant(); PARTS = 4; cuts = np.linspace(0, nv - 1, PARTS + 1).astype(int)
    for i, (j, k) in enumerate(zip(cuts[:-1], cuts[1:])):
        whole = lambda v, j=j, k=k: (j + v * (k - j)) / (nv - 1); body.picture(f'skin{i}', (.235 * i, 0, .235, 1), lambda p, u, v, w=whole: paint(p, u, w(v)), lambda p, u, v, w=whole: (1 - sstep(.2, 1, tile(w(v), u))) * .6); body.sheet(f'skin{i}', P[:, j:k + 1])
    for sg in (1, -1):
        k = int(np.argmin(np.abs(t - .0145))); q = C[k] + X[k] * sg * W[k] * .72 + np.array([0, 0, H[k] * .72 + (.028 - H[k]) * -.8]); lens(m, q, X[k] * sg * .8 + np.array([0, .25, .75]), .0019, '#8a6a2a', pupil=.3, flat=.8, slit=(.45, 1.2), rim='#20210f')
        k = 2; m.ball(C[k] + X[k] * sg * W[k] * .45 + np.array([0, 0, H[k] * .8 + (.028 - H[k]) * -.8]), .0008, plain('#0a0a08'), nu=8, nv=6, share=.01)
    for i, q in enumerate(m.parts): body.picture(f'eye{i}', (.945, .02 + .06 * i, .05, .05), q['paint']); body.sheet(f'eye{i}', q['P'])
    return body.build('green-anaconda', 1024, .15, .3)


@life('tucuxi')
def _():
    # Sotalia fluviatilis: a small, stout river dolphin with a clear beak, a low triangular fin, and a grey back that fades to a pink or white belly.
    b = Body(); t = np.linspace(0, 1, 40); z = curve([(0, -.02), (.06, -.018), (.1, -.008), (.16, .004), (.3, .002), (.6, .004), (1, .012)], t); path = [(0, .5 - .97 * k, q) for k, q in zip(t, z)]
    b.loft(path, [(0, .008), (.012, .013), (.05, .0165), (.082, .0205), (.105, .038), (.15, .061), (.24, .081), (.36, .09), (.5, .08), (.66, .053), (.8, .027), (.91, .012), (1, .008)], [(0, .007), (.012, .0115), (.05, .0145), (.08, .0195), (.1, .04), (.14, .064), (.23, .086), (.36, .097), (.5, .088), (.66, .064), (.8, .042), (.91, .024), (1, .01)], nv=120, nu=44, tag='body')
    b.loft([(0, -.03, .075), (0, -.052, .115), (0, -.085, .15), (0, -.106, .163)], [(0, .012), (.5, .0062), (1, .0032)], [(0, .078), (.35, .054), (.75, .025), (1, .009)], tag='fin')
    def limb(sg):
        s = f'{sg}'; r = np.array([sg * .062, .225, -.05]); o = np.array([sg * .72, -.42, -.42]); o /= np.linalg.norm(o); b.joint('arm' + s, r, (0, sg, .15), amp=.16, bias=.05, phase=.6); b.joint('hand' + s, r + o * .075, (0, sg, .15), 'arm' + s, amp=.14, phase=0)
        b.loft([r - o * .03, r + o * .05, r + o * .105 + [0, -.008, 0], r + o * .16 + [0, -.03, 0]], [(0, .034), (.35, .036), (.7, .027), (1, .008)], [(0, .013), (.5, .008), (1, .0035)], move=[(.15, .4, 'arm' + s), (.5, .8, 'hand' + s)], up=(sg * .4, -.2, 1), tag='fin')
        b.joint('fluke' + s, (sg * .012, -.45, .012), (1, 0, 0), amp=.2, phase=-3.2); b.loft([(0, -.445, .012), (sg * .035, -.452, .012), (sg * .085, -.478, .012), (sg * .125, -.51, .012)], [(0, .03), (.3, .034), (.7, .021), (1, .006)], [(0, .01), (.5, .0055), (1, .003)], move=[(-2, -1, 'fluke' + s)], tag='fin')
        eye(b.hard, (sg * .0535, .362, -.004), .0068, (sg, .25, .1), '#2a2018', pupil=.6, white='#1a1715')
    b.both(limb); mouth = [(.0, -.021), (.05, -.017), (.085, -.018), (.118, -.012)]; back, side, belly = hexc('#5d666d'), hexc('#8f979b'), hexc('#dcb9ae')
    def paint2(p, n):
        s = .5 - p[..., 1]; hole = (1 - sstep(.7, 1.1, np.hypot(p[..., 0] / .012, (s - .135 - 6 * p[..., 0]**2) / .0045))) * (p[..., 2] > 0); return mix(paint(p, n), hexc('#17191b'), hole)
    def paint(p, n):
        s = .5 - p[..., 1]; k = fbm(p, 6, 2) - .5; z = p[..., 2]; c = mix(np.broadcast_to(side, p.shape), back, sstep(-.1, .65, n[..., 2] + k * .5)); w = -.026 + .034 * np.exp(-((s - .52) / .15)**2) + k * .02; c = mix(c, belly, sstep(w + .034, w - .034, z) * (1 - sstep(.6, .92, s)))
        c = mix(c, back * .9, (1 - sstep(.006, .013, near_line(s, z, [(.12, -.012), (.2, -.03), (.28, -.05)]))) * .6); f, _ = b.near(p, 'fin'); c = mix(c, hexc('#525b62'), (1 - sstep(1.1, 1.6, f)) * .85); return mix(c, hexc('#2b2526'), (1 - sstep(.0012, .003, near_line(s, z, mouth))) * .9) * (.93 + .14 * fbm(p, 40, 4))[..., None]
    return b.build('tucuxi', paint2, voxel=.0034, soft=3, relief=lambda p, n: fbm(p, 40, 3) * .25 - np.exp(-(near_line(.5 - p[..., 1], p[..., 2], mouth) / .0025)**2) * .7, bump=.6, rough=.32)


def paw(b, sg, at, way, size, toes, joint, claw='#2b261f', spread=.5, web=0., thick=.3, long=1., up=(0, 0, 1), tag='leg'):
    """A foot with toes and claws. way: the way that it points. web: how far the skin reaches between the toes."""
    at = np.array(at, float); way = np.array(way, float); way /= np.linalg.norm(way); side = np.cross(way, up); side /= np.linalg.norm(side); one = [(-2, -1, joint)]
    b.loft([at - way * size * .25, at + way * size * .25, at + way * size * (.5 + web * .55)], [(0, size * .24), (.5, size * .36), (1, size * (.3 + web * .4))], [(0, size * .2), (.5, size * thick * .6), (1, size * thick * (.45 - .2 * web))], move=one, up=up, tag=tag, nu=18, nv=20)
    for i in range(toes):
        k = (i / max(1, toes - 1) - .5) * 2; d = way + side * k * spread; d /= np.linalg.norm(d); e = at + side * k * size * .22 + d * size * (.98 - .18 * k * k) * long; s = at + side * k * size * .2 + d * size * .2; b.loft([s, (s + e) / 2, e], [(0, size * .085), (1, size * .055)], [(0, size * .08), (1, size * .05)], move=one, tag=tag, nu=12, nv=16)
        if claw: down = np.array(up, float) * size * -.05; b.hard.tube([e - d * size * .06, e + d * size * .1, e + d * size * .24 + down], [(0, size * .05), (.5, size * .036), (1, size * .004)], plain(claw, '#6b6152', 60), nu=6, nv=6, share=.004); moves(b.hard, 1, b.joints, joint)


@life('black-caiman')
def _():
    # Melanosuchus niger: nearly black, with a broad rounded snout, a bony ridge in front of large raised eyes, grey bands on its lower jaw and rows of keeled plates.
    b = Body(); t = np.linspace(0, 1, 60); line = curve([(0, 0), (.06, .0), (.13, .004), (.2, .004), (.35, .008), (.55, .004), (.8, .002), (1, .004)], t)
    b.loft([(0, .5 - k, q) for k, q in zip(t, line)], [(0, .018), (.008, .03), (.03, .038), (.06, .04), (.09, .0455), (.125, .057), (.15, .057), (.178, .051), (.22, .062), (.31, .08), (.4, .076), (.47, .055), (.56, .038), (.7, .024), (.85, .012), (1, .003)], [(0, .011), (.008, .0165), (.03, .019), (.06, .0205), (.09, .026), (.125, .035), (.155, .0385), (.2, .043), (.3, .053), (.4, .051), (.48, .043), (.58, .036), (.7, .028), (.85, .018), (1, .005)], power=2.5, nv=130, nu=48, tag='body')
    b.loft([(0, .49, .014), (0, .472, .018)], .012, .007, tag='nose')
    b.loft([(-.027, .405, .026), (0, .412, .0265), (.027, .405, .026)], .006, .0055, tag='ridge')
    def limb(sg):
        s = f'{sg}'; b.ball((sg * .027, .389, .032), (.012, .017, .0115), tag='brow'); eye(b.hard, (sg * .0315, .3895, .0345), .0088, (sg * .93, .32, .25), '#8a7340', pupil=.8, slit=(.28, 1), white='#1b1a14'); b.ball((sg * .008, .484, .0185), (.006, .007, .005), tag='nose'); b.hard.ball((sg * .008, .486, .0228), (.0022, .0028, .0012), plain('#050505'), nu=8, nv=6, share=.003)
        # Front leg, folded back along its side as it swims. On land every joint turns it forward again.
        r = np.array([sg * .064, .232, -.018]); e = r + [sg * .026, -.05, -.01]; w = e + [sg * .003, -.046, -.004]; scull = [0, .03, .09, .16, .2, .16, .08, .02]; b.joint('arm' + s, r, (0, 0, 1), keys=[sg * v for v in scull], rest=sg * 1.0); b.joint('fore' + s, e, (0, 0, 1), 'arm' + s, keys=[-sg * v * .8 for v in scull], rest=sg * 1.15); b.joint('hand' + s, w, (0, 0, 1), 'fore' + s, amp=.1, phase=.4 * sg, rest=-sg * .25)
        b.loft([r + [-sg * .03, .008, .004], r, e, (e + w) / 2, w, w + [0, -.012, 0]], [(0, .024), (.2, .0235), (.45, .018), (.7, .0145), (1, .0095)], [(0, .024), (.2, .0235), (.45, .017), (.7, .0135), (1, .0085)], move=[(.1, .3, 'arm' + s), (.38, .56, 'fore' + s), (.82, .98, 'hand' + s)], tag='leg', nv=44); paw(b, sg, w + [0, -.008, 0], (sg * .1, -1, -.02), .042, 5, 'hand' + s, spread=.55)
        r = np.array([sg * .05, .055, -.016]); e = r + [sg * .036, -.05, -.004]; w = e + [-sg * .006, -.062, -.002]; kick = [0, -.05, -.03, .1, .24, .28, .16, .05]; b.joint('leg' + s, r, (0, 0, 1), keys=[sg * v for v in kick], rest=sg * .85); b.joint('shin' + s, e, (0, 0, 1), 'leg' + s, keys=[-sg * v for v in kick], rest=-sg * .55); b.joint('foot' + s, w, (0, 0, 1), 'shin' + s, amp=.12, phase=.8, rest=sg * 1.5)
        b.loft([r + [-sg * .026, .014, .004], r, e, (e + w) / 2, w, w + [0, -.012, 0]], [(0, .031), (.2, .031), (.45, .0235), (.7, .017), (1, .01)], [(0, .031), (.2, .03), (.45, .021), (.7, .015), (1, .009)], move=[(.1, .3, 'leg' + s), (.38, .56, 'shin' + s), (.82, .98, 'foot' + s)], tag='leg', nv=44); paw(b, sg, w + [0, -.008, 0], (sg * .05, -1, -.02), .056, 4, 'foot' + s, spread=.42, web=.6)
        for i, s_ in enumerate((.012, .02, .031, .043, .055, .068, .081, .094)):  # the upper teeth that still show when its mouth is shut
            x = float(curve([(0, .018), (.008, .0285), (.03, .037), (.06, .039), (.09, .044), (.125, .055)], np.array([s_]))[0]); q = np.array([sg * x * .985, .5 - s_, -.0015 + .0015 * math.sin(s_ * 90)]); l = .006 if i in (3, 4) else .0036; b.hard.tube([q + [0, 0, .002], q + [sg * .0004, 0, -l * .5], q + [-sg * .0002, 0, -l]], [(0, .0016), (1, .0002)], plain('#cfc6a6'), nu=5, nv=4, share=.002); b.hard.parts[-1]['move'] = STILL
    b.both(limb)
    def crest(x0, x1, y0, y1, h0, h1, n, share):  # the upright plates on its tail
        a = np.linspace(0, 1, 151); saw = np.where((a * n) % 1 < .75, (a * n) % 1 / .75, (1 - (a * n) % 1) / .25); zt = lambda y: float(np.interp(.5 - y, t, line)) + float(curve([(.4, .051), (.48, .043), (.58, .036), (.7, .028), (.85, .018), (1, .005)], np.array([.5 - y]))[0]) * .93
        b.hard.foil(lambda k: np.array([x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, zt(y0 + (y1 - y0) * k) - .003]), [math.copysign(.25, x0) if x0 else 0, 0, 1], list(zip(a, .003 + (h0 + (h1 - h0) * a) * saw)), [(0, .004), (1, .004)], plain('#22241f', '#3a3c34', 40), .0035, na=n * 4 + 1, nb=5, share=share); b.hard.parts[-1]['move'] = STILL
    for sg in (1, -1): crest(sg * .024, sg * .006, -.02, -.21, .007, .016, 11, .05)
    crest(0, 0, -.21, -.492, .018, .007, 17, .08); mouth = [(0, -.001), (.03, -.0035), (.055, .0005), (.09, -.004), (.125, -.007), (.143, -.002)]
    def plates(p): x, y = p[..., 0], p[..., 1]; r = y / .0165; c = np.abs(x) / .0125; return np.abs(r % 1 - .5) * 2, np.abs(c % 1 - .5) * 2, r
    def paint(p, n):
        s = .5 - p[..., 1]; z = p[..., 2]; k = fbm(p, 9, 3) - .5; up = n[..., 2]; c = mix(np.broadcast_to(hexc('#23251f'), p.shape), hexc('#34362c'), sstep(.45, .65, fbm(p, 28, 5))); low = sstep(-.35, -.75, up + k * .3); c = mix(c, hexc('#b9b193'), low * .9)
        e, f, _ = plates(p); c = c * (1 - .45 * sstep(.8, 1, np.maximum(e, f * (up > .3))) * (s > .165) * (1 - low))[..., None]
        band = sstep(.2, .55, np.sin(p[..., 1] * 118 + 1.4 * np.sin(z * 90)) + k) * np.exp(-((up + .15) / .5)**2) * (s > .2) * (s < .95); c = mix(c, hexc('#b8ac74'), band * sstep(.45, .6, noise(p, 120, 4)) * .55)  # faint yellow bars of dots on its sides
        zl = np.interp(s, [a for a, _ in mouth], [q for _, q in mouth]); jaw = (z < zl) * (1 - sstep(.145, .165, s)); c = mix(c, hexc('#a39f8c'), jaw * .85); c = mix(c, hexc('#3b3a33'), jaw * sstep(.1, .5, np.sin(s * 235 + 1) + k * 1.4) * sstep(-.95, -.5, up) * .85); c = mix(c, hexc('#4a4a3e'), (1 - jaw) * (1 - sstep(.13, .16, s)) * sstep(.5, .7, fbm(p, 50, 6)) * .5)
        leg, _ = b.near(p, 'leg'); c = mix(c, hexc('#2c2d26'), (1 - sstep(1.1, 1.5, leg)) * .6); return mix(c, hexc('#0a0908'), (1 - sstep(.0009, .0022, near_line(s, z, mouth))) * (s < .15)) * (.9 + .2 * fbm(p, 70, 4))[..., None]
    def relief(p, n):
        e, f, _ = plates(p); s = .5 - p[..., 1]; up = n[..., 2]; back = sstep(.2, .55, up) * sstep(.16, .18, s); keel = (1 - f) * .8 + (1 - e) * .15; small = 1 - np.minimum(cells(p, 105), .7) / .7
        return np.where(back > .5, keel - sstep(.82, 1, e) * .7, small * .55 * sstep(.13, .17, s) + fbm(p, 60, 3) * .35) - (1 - sstep(.001, .003, near_line(s, p[..., 2], mouth))) * (s < .15) * .8
    return b.build('black-caiman', paint, voxel=.0031, soft=2, relief=relief, bump=1.5, rough=.42)


def carapace(b, ys, half, top, low, z0, paint, bump, extra=None, nu=64, nv=70, share=1., edge=1.):
    """The shell of a turtle as one hard part. half, top, low: tables from its front (0) to its back (1). extra(x, s): height added above, where x is -1 to 1 across."""
    s = .5 - .5 * np.cos(np.linspace(.02, PI - .02, nv)); a = np.linspace(-PI, PI, nu); sa, ca = np.sin(a), np.cos(a); w, h, l = curve(half, s), curve(top, s), curve(low, s); xs = np.sign(sa) * np.abs(sa)**.8
    x = xs[:, None] * w; y = np.broadcast_to(ys[0] + (ys[1] - ys[0]) * s, x.shape); up = (ca >= 0)[:, None]; dome = np.abs(ca)[:, None]**edge; z = np.where(up, dome * h, -np.abs(ca)[:, None]**.6 * l); S_ = np.broadcast_to(s, x.shape); XR = np.broadcast_to(xs[:, None], x.shape)
    if extra is not None: dx, dy, dz = extra(XR, S_, up); x = x * (1 + dx); y = y + dy; z = z + dz
    P = np.stack([x, y, z + z0], -1); P[:, 0] = P[:, 0].mean(0); P[:, -1] = P[:, -1].mean(0)
    def uv(u, v): an = u * 2 * PI - PI; return np.sign(np.sin(an)) * np.abs(np.sin(an))**.8, np.interp(v, np.linspace(0, 1, nv), s), np.cos(an) >= 0
    b.hard.add(P, lambda p, u, v: paint(p, *uv(u, v)), share, lambda p, u, v: bump(p, *uv(u, v)), True); b.hard.parts[-1]['move'] = STILL


def scutes(x, s, rim=.8):
    """How far a point of a turtle's shell is from the nearest seam between its plates: 5 along the middle, 4 at each side, and a row round the rim."""
    a = np.abs(x); mid = .33 - .07 * np.abs(((s * 5) % 1) - .5) * 2 + .05; d = np.abs(a - mid) + (a > rim) * 9 + (s < .06) * 9; d = np.minimum(d, np.where(a < mid, np.abs((s * 5 + .5) % 1 - .5) / 5 * 1.6 + (s < .1) * 9 + (s > .9) * 9, 9))
    d = np.minimum(d, np.where((a >= mid) & (a < rim), np.abs((s * 5) % 1 - .5) / 5 * 1.6 + (s < .2) * 9 + (s > .8) * 9, 9)); d = np.minimum(d, np.abs(a - rim)); return np.minimum(d, np.where(a > rim, np.abs((s * 11) % 1 - .5) / 11 * 1.6, 9))


@life('giant-river-turtle')
def _():
    # Podocnemis expansa: a wide, smooth, flat shell that is broadest at the back, a small head with a pointed snout and pale patches, and webbed feet.
    b = Body(); g0 = -.035
    def shell(p, x, s, up):
        n = fbm(p, 7, 3); c = np.broadcast_to(hexc('#5f4d3b'), p.shape) * (.8 + .4 * n)[..., None]; c = mix(c, hexc('#77705a'), sstep(.42, .75, fbm(p + .03 * fbm(p, 30, 2)[..., None], 11, 8, 5)) * .45); d = scutes(x, s); c = mix(c, hexc('#a09a82'), np.exp(-(d / .012)**2) * .5); c = mix(c, hexc('#2f2b20'), (1 - sstep(.002, .008, d)) * .8); c = mix(c, hexc('#8d8468'), sstep(.93, 1, np.abs(x)) * .5)
        under = np.broadcast_to(hexc('#b7a673'), p.shape) * (.8 + .4 * n)[..., None]; under = mix(under, hexc('#5c5038'), sstep(.55, .72, fbm(p, 12, 4)) * .55 + .4 * (np.abs(x) > .75)); under = mix(under, hexc('#4a402c'), (1 - sstep(.002, .007, np.minimum(np.abs(p[..., 0]), np.abs((s * 6) % 1 - .5) / 6))) * .6); return np.where(up[..., None], c, under)
    carapace(b, (.29, -.47), [(0, .05), (.03, .12), (.12, .2), (.3, .255), (.55, .29), (.72, .3), (.86, .25), (.96, .13), (1, .03)], [(0, .015), (.08, .055), (.25, .098), (.5, .118), (.75, .095), (.92, .045), (1, .012)], [(0, .01), (.1, .04), (.5, .048), (.9, .032), (1, .01)], g0, shell, lambda p, x, s, up: np.minimum(scutes(x, s), .03) * 20 + fbm(p, 50, 3) * .3 + noise(p * np.array([1, .3, 1]), 160) * .15, edge=.92, nu=60, nv=56)
    b.loft([(0, .2, g0), (0, -.35, g0)], [(0, .1), (.5, .2), (1, .12)], .032, tag='in')
    b.loft([(0, .22, -.035), (0, .32, -.026), (0, .37, -.02)], [(0, .072), (.6, .054), (1, .046)], [(0, .052), (1, .038)], tag='neck'); b.loft([(0, .35, -.019), (0, .39, -.015), (0, .43, -.0165), (0, .465, -.021), (0, .492, -.024)], [(0, .044), (.25, .054), (.5, .046), (.8, .026), (1, .011)], [(0, .035), (.3, .041), (.6, .034), (.85, .021), (1, .011)], tag='head'); b.loft([(0, -.42, -.05), (0, -.49, -.062)], [(0, .024), (1, .006)], tag='leg')
    def limb(sg):
        s = f'{sg}'; r = np.array([sg * .165, .2, -.05]); o = np.array([sg * .86, .12, -.2]); e = r + o * .115; w = e + np.array([sg * .06, -.085, -.02]); half = 0 if sg > 0 else PI
        b.joint('arm' + s, r, (0, -sg * .25, 1), amp=.42, phase=half, bias=sg * .05, rest=sg * .15); b.joint('hand' + s, w * .7 + e * .3, (0, -sg * .4, 1), 'arm' + s, amp=.38, phase=half - 1.1, rest=sg * .2)
        b.loft([r - o * .06, r, e, w], [(0, .058), (.35, .062), (.7, .054), (1, .046)], [(0, .044), (.35, .042), (.7, .031), (1, .02)], move=[(.1, .4, 'arm' + s), (.66, .95, 'hand' + s)], tag='leg', nv=40); paw(b, sg, w, (sg * .55, -.8, -.12), .12, 5, 'hand' + s, spread=.45, web=.75, thick=.24)
        r = np.array([sg * .15, -.3, -.05]); o = np.array([sg * .72, -.45, -.12]); e = r + o * .115; w = e + np.array([sg * .012, -.075, -.012]); b.joint('leg' + s, r, (0, -sg * .2, 1), amp=.38, phase=half + PI * .85, bias=0, rest=sg * .1); b.joint('foot' + s, w * .7 + e * .3, (0, -sg * .3, 1), 'leg' + s, amp=.42, phase=half + PI * .85 - 1.1, rest=sg * .2)
        b.loft([r - o * .06, r, e, w], [(0, .062), (.35, .064), (.7, .05), (1, .044)], [(0, .044), (.35, .042), (.7, .03), (1, .02)], move=[(.1, .4, 'leg' + s), (.66, .95, 'foot' + s)], tag='leg', nv=40); paw(b, sg, w, (sg * .2, -1, -.08), .13, 4, 'foot' + s, spread=.45, web=.8, thick=.22)
        eye(b.hard, (sg * .0315, .4395, .0015), .0095, (sg * .85, .35, .45), '#a88a3a', pupil=.55, white='#2b2a20'); b.hard.ball((sg * .0042, .4975, -.0205), .0022, plain('#0d0c0a'), nu=8, nv=6, share=.003); b.loft([(sg * .008, .372, -.05), (sg * .008, .368, -.06)], .004, tag='head')  # the two feelers under its chin
    b.both(limb); mouth = [(0, -.03), (.03, -.0325), (.07, -.034), (.098, -.027)]
    def paint(p, n):
        k = fbm(p, 14, 3) - .5; s = .5 - p[..., 1]; z = p[..., 2]; c = mix(np.broadcast_to(hexc('#8b8468'), p.shape), hexc('#4b4c40'), sstep(-.45, .35, n[..., 2] + k * .8)); c = c * (1 - .22 * sstep(.45, .7, cells(p, 95, 5)))[..., None]
        h, _ = b.near(p, 'head'); on = (1 - sstep(1.1, 1.5, h)) * (1 - sstep(.13, .155, s)); c = mix(c, mix(np.broadcast_to(hexc('#a88c62'), p.shape), hexc('#6b4433'), sstep(-.35, .3, n[..., 2] + k)), on * .9); seam = np.minimum(np.abs(s - .095 - 8 * p[..., 0]**2), np.abs(np.abs(p[..., 0]) - .022 - .25 * np.maximum(0, .1 - s)) + (n[..., 2] < .2) * 9); c = mix(c, hexc('#c9bb9a'), on * (1 - sstep(.0008, .0024, seam)) * .6)  # large smooth scales with pale seams
        return mix(c, hexc('#1c1a13'), (1 - sstep(.0012, .003, near_line(s, z, mouth))) * (s < .1) * .9)
    return b.build('giant-river-turtle', paint, voxel=.0042, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p, 95), .7)) * .5 + fbm(p, 40, 3) * .3, bump=1.1, rough=.45)


@life('matamata-turtle')
def _():
    # Chelus fimbriata: looks like bark and dead leaves. A flat triangle of a head with a snorkel, ragged flaps of skin, and three rows of knobs along its shell.
    b = Body(); g0 = -.02; PEG = 7
    def ridges(x, s, up):
        a = np.abs(x); saw = lambda q: np.maximum(0, 1 - np.abs((s * q + .25) % 1 - .62) / .6)**1.1; row = lambda c, w: np.exp(-((a - c) / w)**2); along = sstep(.0, .1, s) * (1 - sstep(.93, 1, s)); z = up * along * (.03 * row(0, .16) * (.35 + .65 * saw(5)) + .04 * row(.56, .16) * (.35 + .65 * saw(4)) + .012 * (a > .85) * saw(11)); return .05 * (a > .9) * np.abs(np.sin(s * 11 * PI))**.7 * (s > .1), -.018 * np.abs(np.sin(x * 7)) * (s > .93), z
    def shell(p, x, s, up):
        n = fbm(p, 9, 3); c = np.broadcast_to(hexc('#5a4030'), p.shape) * (.6 + .75 * n)[..., None]; c = mix(c, hexc('#8a6a48'), sstep(.55, .72, fbm(p * np.array([1, .4, 1]), 26, 5)) * .55); c = mix(c, hexc('#4c5a32'), sstep(.56, .7, fbm(p, 13, 11)) * .6); d = scutes(x, s, .84); c = mix(c, hexc('#1c1510'), (1 - sstep(.002, .012, d)) * .8); c = c * (1 - .3 * sstep(.3, .9, np.sin(np.minimum(d, .12) * 330 + fbm(p, 20, 4) * 9)) * .6)[..., None]
        return np.where(up[..., None], c, mix(np.broadcast_to(hexc('#a58a5a'), p.shape) * (.7 + .6 * n)[..., None], hexc('#4b3826'), sstep(.5, .7, fbm(p, 20, 6)) * .6))
    carapace(b, (.13, -.45), [(0, .1), (.04, .145), (.15, .175), (.4, .19), (.7, .19), (.88, .155), (.97, .085), (1, .03)], [(0, .03), (.1, .05), (.4, .062), (.75, .055), (.95, .03), (1, .014)], [(0, .015), (.1, .035), (.5, .04), (.9, .028), (1, .01)], g0, shell, lambda p, x, s, up: np.minimum(scutes(x, s, .84), .02) * 14 + np.sin(np.minimum(scutes(x, s, .84), .12) * 330 + fbm(p, 20, 4) * 9) * .12 + fbm(p, 32, 3) * .45, ridges, nu=90, nv=84, edge=.62)
    b.loft([(0, .08, g0 - .005), (0, -.34, g0 - .005)], [(0, .08), (.5, .13), (1, .08)], .028, tag='in')
    b.loft([(0, .06, -.025), (0, .14, -.025), (0, .22, -.027), (0, .3, -.03)], [(0, .06), (.4, .054), (1, .05)], [(0, .04), (.5, .03), (1, .024)], tag='neck')
    b.loft([(0, .27, -.03), (0, .305, -.03), (0, .36, -.034), (0, .41, -.038), (0, .442, -.038), (0, .458, -.036)], [(0, .05), (.17, .094), (.4, .07), (.68, .04), (.88, .017), (1, .008)], [(0, .02), (.2, .0225), (.5, .017), (.8, .0115), (1, .0075)], tag='head'); b.loft([(0, .44, -.034), (0, .472, -.029), (0, .5, -.026)], [(0, .0095), (.6, .0075), (1, .0066)], tag='head')
    for sg in (1, -1): b.hard.ball((sg * .0032, .5005, -.026), (.0022, .0012, .0026), plain('#0a0807'), nu=8, nv=6, share=.003)
    skin_ = plain('#4a3729', '#2b2019', 30)
    def flap(c, d, wide, long, sg=1):  # a thin ragged flap of skin
        c, d = np.array(c, float), np.array(d, float); a = np.linspace(0, 1, 41); b.hard.foil(lambda k: c + np.array([0, (k - .5) * wide, 0]), d, list(zip(a, long * (.55 + .45 * np.abs(np.sin(a * 9 + c[1] * 90))) * np.sin(np.clip(a, .04, .96) * PI)**.5)), [(0, .004), (1, .004)], skin_, .003, na=22, nb=5, share=.012); moves(b.hard, 1, b.joints, 'skull' if c[1] > .24 else 'neck')
    b.joint('neck', (0, .13, -.025), (0, 0, 1), amp=.07, rest=.0, phase=.6, freq=1); b.joint('skull', (0, .285, -.03), (0, 0, 1), 'neck', amp=.09, phase=-.2)
    for q in b.pieces:
        if q['tag'] == 'neck': q['move'] = [(.05, .4, 'neck'), (.8, 1.0, 'skull')]
        if q['tag'] == 'head': q['move'] = [(-2, -1, 'skull')]
    def limb(sg):
        s = f'{sg}'; b.loft([(sg * .07, .305, -.03), (sg * .1, .295, -.032), (sg * .122, .278, -.036)], [(0, .024), (.6, .017), (1, .006)], [(0, .012), (1, .004)], move=[(-2, -1, 'skull')], tag='head', nv=20); eye(b.hard, (sg * .0225, .425, -.0285), .0046, (sg * .7, .35, .7), '#8a7a52', pupil=.4, white='#2a2018')
        for y, w, l in ((.15, .05, .03), (.2, .05, .036), (.245, .045, .03)): flap((sg * .05, y, -.03), (sg, 0, -.25), w, l)
        for x, y in ((.02, .37), (.045, .34), (.07, .32)): b.hard.tube([(sg * x, y, -.048), (sg * x * 1.05, y - .004, -.062), (sg * x * 1.1, y - .01, -.071)], [(0, .0045), (1, .0008)], skin_, nu=6, nv=6, share=.003); moves(b.hard, 1, b.joints, 'skull')
        # It walks along the bottom: a slow push backwards, then a quick step forwards.
        half = 0 if sg > 0 else PI; step = [.34, .22, .1, -.02, -.14, -.26, -.34, .05]; lift = [0, 0, 0, 0, 0, 0, .3, .34]
        r = np.array([sg * .115, .045, -.04]); e = r + [sg * .075, .012, -.012]; w = e + [sg * .03, .012, -.05]; b.joint('arm' + s, r, (0, 0, 1), keys=[sg * v for v in step], phase=half); b.joint('hand' + s, e, (0, -sg, 0), 'arm' + s, keys=lift, phase=half); b.loft([r - [sg * .03, 0, 0], r, e, w], [(0, .034), (.35, .034), (.7, .028), (1, .024)], [(0, .03), (.35, .028), (.7, .024), (1, .018)], move=[(.15, .4, 'arm' + s), (.55, .78, 'hand' + s)], tag='leg', nv=36); paw(b, sg, w, (sg * .55, .85, -.12), .052, 5, 'hand' + s, spread=.6, web=.4, thick=.36)
        r = np.array([sg * .11, -.32, -.04]); e = r + [sg * .072, -.028, -.012]; w = e + [sg * .018, -.01, -.052]; b.joint('leg' + s, r, (0, 0, 1), keys=[sg * v for v in step], phase=half + PI); b.joint('foot' + s, e, (0, -sg, 0), 'leg' + s, keys=lift, phase=half + PI); b.loft([r - [sg * .03, 0, 0], r, e, w], [(0, .036), (.35, .036), (.7, .03), (1, .024)], [(0, .03), (.35, .029), (.7, .025), (1, .018)], move=[(.15, .4, 'leg' + s), (.55, .78, 'foot' + s)], tag='leg', nv=36); paw(b, sg, w, (sg * .8, .1, -.12), .05, 4, 'foot' + s, spread=.6, web=.4, thick=.36)
    b.both(limb); b.loft([(0, -.4, -.04), (0, -.47, -.05), (0, -.5, -.055)], [(0, .02), (1, .004)], tag='leg')
    def paint(p, n):
        k = fbm(p, 16, 3); s = .5 - p[..., 1]; z = p[..., 2]; c = np.broadcast_to(hexc('#5a4231'), p.shape) * (.55 + .85 * k)[..., None]; c = mix(c, hexc('#8f6d4a'), sstep(.55, .72, fbm(p, 34, 6)) * .5); c = mix(c, hexc('#a8845c'), sstep(-.3, -.8, n[..., 2]) * .6); h, _ = b.near(p, 'head'); on = 1 - sstep(1.1, 1.5, h)
        c = mix(c, hexc('#7d5a40'), on * .4 * sstep(.2, .8, n[..., 2])); c = mix(c, hexc('#2a1c14'), on * (1 - sstep(.003, .008, np.abs(np.abs(p[..., 0]) - .012 - .25 * np.maximum(0, s - .09)))) * sstep(.2, .6, n[..., 2]) * .7); return mix(c, hexc('#120c09'), (1 - sstep(.0012, .003, np.abs(z + .0415 - .03 * (s - .05)))) * on * (np.abs(n[..., 2]) < .75) * (s > .045) * (s < .2) * .8)  # a very wide mouth
    return b.build('matamata-turtle', paint, voxel=.0036, soft=1, relief=lambda p, n: (1 - np.minimum(cells(p, 60), .7)) * .5 + fbm(p, 24, 3) * .5, bump=1.2, rough=.8)


@life('surinam-toad')
def _():
    # Pipa pipa: as flat as a leaf, with a pointed triangle of a head, tiny eyes without lids, fingers that end in little stars, and very large webbed back feet.
    b = Body(); b.loft([(0, .465, -.004), (0, .42, -.002), (0, .34, 0), (0, .22, .004), (0, .06, .006), (0, -.08, .004), (0, -.17, 0), (0, -.2, 0)], [(0, .014), (.05, .042), (.13, .096), (.185, .132), (.23, .127), (.29, .14), (.4, .178), (.62, .2), (.84, .178), (.95, .11), (1, .05)], [(0, .008), (.07, .017), (.2, .029), (.38, .043), (.62, .052), (.82, .045), (.95, .028), (1, .016)], power=2.5, nv=90, nu=44, tag='body')
    for sg in (1, -1): b.loft([(sg * .008, .462, .002), (sg * .013, .486, .004)], [(0, .006), (1, .0035)], tag='body')  # nostrils at the ends of two short tubes
    def limb(sg):
        s = f'{sg}'; eye(b.hard, (sg * .058, .4, .0175), .0062, (sg * .4, .25, 1), '#3a3226', pupil=.5, white='#15120e')
        for y, l in ((.345, .026), (.325, .02)): b.hard.tube([(sg * .118, y, -.004), (sg * .14, y - .004, -.008), (sg * (.142 + l), y - .012, -.014)], [(0, .008), (1, .001)], plain('#6b5138', '#4a3826', 40), nu=7, nv=7, share=.004)
        r = np.array([sg * .135, .25, -.006]); e = r + [sg * .098, -.035, -.004]; w = e + [sg * .012, .1, -.012]; reach = [0, .05, .1, .12, .1, .06, .02, 0]; b.joint('arm' + s, r, (0, 0, 1), keys=[sg * v for v in reach]); b.joint('hand' + s, e, (0, 0, 1), 'arm' + s, keys=[-sg * 1.4 * v for v in reach], rest=0)
        b.loft([r - [sg * .035, -.0, 0], r, e, w], [(0, .032), (.3, .027), (.62, .019), (1, .012)], [(0, .024), (.3, .022), (.62, .016), (1, .01)], move=[(.1, .35, 'arm' + s), (.48, .7, 'hand' + s)], tag='leg', nv=36)
        for i in range(4):
            a = (i - 1.5) * .42 - sg * .12; d = np.array([math.sin(a), math.cos(a), -.02]); f = w + d * (.088 - .01 * abs(i - 1.5)); b.loft([w - d * .01, w + d * .04, f], [(0, .0075), (1, .0042)], move=[(-2, -1, 'hand' + s)], tag='leg', nu=12, nv=20)
            for j in range(4): q = a + (j - 1.5) * .62; h = np.array([math.sin(q), math.cos(q), 0]); b.hard.tube([f - h * .003, f + h * .009, f + h * .0165], [(0, .0027), (1, .0007)], plain('#9a7a58'), nu=5, nv=4, share=.002); moves(b.hard, 1, b.joints, 'hand' + s)
        # The back legs fold and then kick straight out behind it, both together.
        r = np.array([sg * .115, -.13, 0]); k = r + [sg * .135, -.035, .004]; a = k + [-sg * .062, -.125, -.004]; f = a + [sg * .1, -.05, -.004]; hip = [0, .08, .16, .1, -.35, -.62, -.5, -.2]; b.joint('thigh' + s, r, (0, 0, 1), keys=[sg * v for v in hip]); b.joint('shin' + s, k, (0, 0, 1), 'thigh' + s, keys=[-sg * v * .75 for v in hip]); b.joint('foot' + s, a, (0, 0, 1), 'shin' + s, keys=[sg * v * 1.1 for v in hip], phase=-.3)
        b.loft([r - [sg * .05, -.03, 0], r, (r + k) / 2 + [0, .006, 0], k, (k + a) / 2 + [sg * .008, 0, 0], a, f], [(0, .05), (.17, .052), (.33, .048), (.5, .034), (.66, .034), (.83, .018), (1, .016)], [(0, .034), (.17, .036), (.33, .034), (.5, .025), (.66, .025), (.83, .014), (1, .008)], move=[(.06, .24, 'thigh' + s), (.4, .6, 'shin' + s), (.75, .9, 'foot' + s)], tag='leg', nv=60)
        ends = []
        for i in range(5): q = math.atan2(f[0] - a[0], f[1] - a[1]) + sg * (i - 1.6) * .3; ends.append(f + np.array([math.sin(q), math.cos(q), 0]) * (.15 - .016 * abs(i - 2.6))); b.loft([f - [0, 0, 0], (f + ends[-1]) / 2, ends[-1]], [(0, .0095), (.6, .0062), (1, .0035)], move=[(-2, -1, 'foot' + s)], tag='leg', nu=12, nv=20)
        for p, q in zip(ends[:-1], ends[1:]):  # the web
            u = np.linspace(0, 1, 9); v = np.linspace(0, 1, 9); A = f + (p - f) * v[:, None]; B = f + (q - f) * v[:, None]; P = np.stack([(A * (1 - x) + B * x) * 1 - (np.sin(x * PI) * .16 * v**2)[:, None] * ((A + B) / 2 - f) for x in u])
            b.hard.add(np.concatenate([P + [0, 0, .0012], P[::-1] - [0, 0, .0012]]), rays('#6d5138', '#8a6a4a', 3), .01, None, False); moves(b.hard, 1, b.joints, 'foot' + s)
    b.both(limb)
    def paint(p, n):
        k = fbm(p, 9, 3); c = np.broadcast_to(hexc('#665040'), p.shape) * (.6 + .7 * k)[..., None]; c = mix(c, hexc('#4a3728'), sstep(.52, .7, fbm(p, 20, 7)) * .6); c = mix(c, hexc('#a98a68'), (1 - sstep(.12, .3, cells(p, 46, 5))) * .45); under = sstep(-.2, -.7, n[..., 2]); c = mix(c, hexc('#b39a7c'), under * .75); c = mix(c, hexc('#3b2a1e'), sstep(-.6, -.85, n[..., 2]) * (1 - sstep(.003, .008, np.minimum(np.abs(p[..., 0]) + (p[..., 1] > .2) * 9, np.abs(p[..., 1] - .2)))) * .6)  # the dark T under its belly
        return mix(c, hexc('#241912'), (1 - sstep(.0015, .004, np.abs(p[..., 2] + .008))) * (p[..., 1] > .33) * .7)
    return b.build('surinam-toad', paint, voxel=.0042, soft=2, relief=lambda p, n: (1 - np.minimum(cells(p, 46), .6)) * .9 + fbm(p, 60, 3) * .3, bump=1.2, rough=.42)


# --- plants ---------------------------------------------------------------------------------------------
class Plant:
    """A plant made of sheets, tubes and many copies of a leaf, which share a few pictures on one texture. All sizes are in
    metres. Trees are made three times, so that far away they have fewer and larger leaves and never fall apart."""

    def __init__(self): self.verts, self.faces, self.uvs, self.n, self.pics = [], [], [], 0, {}

    def picture(self, key, rect, paint, bump=None): self.pics[key] = dict(rect=rect, paint=paint, bump=bump, P=None); return self

    def _uv(self, key, U, V): x, y, w, h = self.pics[key]['rect']; e = .004; return np.stack([x + e + U * (w - 2 * e), y + e + V * (h - 2 * e)], -1)

    def sheet(self, key, P, u=(0, 1), v=(0, 1)):
        """A grid of points. Its picture lies over it, or only a part of the picture (u, v)."""
        P = np.asarray(P, float); a, b = P.shape[:2]; U, V = np.meshgrid(np.linspace(*u, a), np.linspace(*v, b), indexing='ij')
        if self.pics[key]['P'] is None: self.pics[key]['P'] = P
        i = np.arange(a - 1)[:, None] * b + np.arange(b - 1) + self.n; self.faces += np.stack([i, i + 1, i + b + 1, i + b], -1).reshape(-1, 4).tolist(); self.verts.append(P.reshape(-1, 3)); self.uvs.append(self._uv(key, U, V).reshape(-1, 2)); self.n += a * b; return self

    def pipe(self, key, path, r, nu=8, nv=12, v=(0, 1)):
        path = np.array(path, float); k = np.linspace(0, 1, len(path)); t = np.linspace(0, 1, nv); C = np.stack([curve(list(zip(k, path[:, i])), t) if len(path) > 2 else np.interp(t, k, path[:, i]) for i in range(3)], -1); R = curve(r, t) if isinstance(r, list) else np.full(nv, float(r))
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; ref = np.array([1., 0, 0]) if abs(T[:, 2]).mean() > .7 else np.array([0, 0, 1.]); X = np.cross(T, ref); X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-9; Y = np.cross(T, X); a = np.linspace(0, 2 * PI, nu + 1)
        return self.sheet(key, C[None] + (np.cos(a)[:, None, None] * X[None] + np.sin(a)[:, None, None] * Y[None]) * R[None, :, None], v=v)

    def copies(self, key, V, F, uv, pick=None, tints=1):
        """V: (how many, points, 3). F: the faces of one. uv: its place on the picture. pick: which of the tints of the picture each one has."""
        V = np.asarray(V, float); n, k = V.shape[:2]; uv = np.asarray(uv, float); pick = np.zeros(n, int) if pick is None else pick; U = (pick[:, None] + .04 + .92 * uv[None, :, 0]) / tints; W = np.broadcast_to(uv[None, :, 1], U.shape)
        if self.pics[key]['P'] is None: self.pics[key]['P'] = np.zeros((2, 2, 3))
        base = np.arange(n)[:, None, None] * k + self.n; f = np.array(F)[None] + base; self.faces += f.reshape(-1, len(F[0])).tolist(); self.verts.append(V.reshape(-1, 3)); self.uvs.append(self._uv(key, U, W).reshape(-1, 2)); self.n += n * k; return self

    def bounds(self, lo, hi):
        """Specks too small to see, which give every version the same middle and size."""
        key = next(iter(self.pics)); e = 2e-4
        for c in (lo, hi): c = np.array(c, float); self.copies(key, [[c, c + [e, 0, 0], c + [0, e, 0]]], [(0, 1, 2)], [(.5, .5)] * 3)
        return self

    def build(self, name, size=1024, bump=1., rough=.6):
        import lib
        col = np.full((size, size, 3), .2, np.float32); hgt = np.full((size, size), .5, np.float32)
        for q in self.pics.values():
            if q['P'] is None: continue
            x, y, w, h = q['rect']; x0, x1, y0, y1 = int(x * size), int(round((x + w) * size)), int(y * size), int(round((y + h) * size)); e = .004; U = np.clip((np.arange(x0, x1) / size + .5 / size - x - e) / (w - 2 * e), 0, 1); V = np.clip((np.arange(y0, y1) / size + .5 / size - y - e) / (h - 2 * e), 0, 1); P = q['P']; a, b = P.shape[:2]
            fu = U * (a - 1); iu = np.minimum(fu.astype(int), a - 2); fu = (fu - iu)[None, :, None]; fv = V * (b - 1); iv = np.minimum(fv.astype(int), b - 2); fv = (fv - iv)[:, None, None]; g = lambda i, j: P[i][:, j].transpose(1, 0, 2)
            pos = (g(iu, iv) * (1 - fu) + g(iu + 1, iv) * fu) * (1 - fv) + (g(iu, iv + 1) * (1 - fu) + g(iu + 1, iv + 1) * fu) * fv; UU, VV = np.meshgrid(U, V); col[y0:y1, x0:x1] = np.clip(q['paint'](pos, UU, VV), 0, 1); hgt[y0:y1, x0:x1] = q['bump'](pos, UU, VV) if q['bump'] else .5
        return lib.finish(name, np.concatenate(self.verts), self.faces, np.concatenate(self.uvs), col, lib.normal_map(hgt, bump).astype(np.float32), None, rough)


def grown(name, make, size=2048, **k):
    """Makes a tree three times: make(0) to look at from close by, and make(1) and make(2) for further away."""
    import lib
    low = [make(d).build(name, size // (4 if d == 2 else 2), **k) for d in (1, 2)]; ob = make(0).build(name, size, **k); lib.lower.clear(); lib.lower.extend(low); return ob


def flat_uv(P, scale): return np.stack([P[..., 0] * scale, P[..., 1] * scale, 0 * P[..., 0]], -1)


@life('giant-water-lily', 'x')
def _():
    # Victoria amazonica: a floating leaf up to three metres wide with its rim turned up, red and ribbed below, and a white flower that opens at night.
    def make(d):
        m = Plant(); g = np.random.default_rng(3); RIBS = 18
        def veins(p, up):
            r = np.hypot(p[..., 0], p[..., 1]); a = np.arctan2(p[..., 0], p[..., 1]) / (2 * PI) * RIBS; k = np.abs(a % 1 - .5) * 2; k2 = np.abs((a * 2) % 1 - .5) * 2; ray = np.exp(-(((1 - k) * r / RIBS * 3.1) / .016)**2); ray2 = np.exp(-(((1 - k2) * r / RIBS * 1.6) / .011)**2) * sstep(.42, .55, r); ring = np.exp(-(np.abs((r * 9 + .25 * k) % 1 - .5) / 9 / .009)**2) * sstep(.12, .2, r); return np.maximum(np.maximum(ray, ray2), ring * .7), r
        def top(p, u, v): w, r = veins(p, 1); c = mix(np.broadcast_to(hexc('#5f8a35'), p.shape), hexc('#8fae4c'), sstep(.35, .7, fbm(p, 3, 2)) * .7); c = c * (.86 + .28 * fbm(p, 14, 4))[..., None]; c = mix(c, hexc('#a9bf6a'), w * .45); c = mix(c, hexc('#7d5a35'), sstep(.6, .75, fbm(p, 5, 9)) * .35); return mix(c, hexc('#a8443c'), sstep(.985, 1.02, r + p[..., 2] * .5) * .75)
        def below(p, u, v): w, r = veins(p, 0); c = mix(np.broadcast_to(hexc('#6e2434'), p.shape), hexc('#8a3a3a'), fbm(p, 5, 3)); c = mix(c, hexc('#cfa05c'), w * .8); c = mix(c, hexc('#e0c48a'), (1 - sstep(.12, .2, cells(p, 16, 3))) * w * .7); return mix(c, hexc('#7c8a45'), (1 - sstep(.0, .16, r)) * .6)
        def spine(p, u, v): return mix(np.broadcast_to(hexc('#7a3a34'), p.shape), hexc('#a08a4a'), fbm(p * np.array([1, 1, .3]), 9, 3)) * (.7 + .5 * (cells(p, 22, 4) > .3))[..., None]
        m.picture('top', (0, 0, .5, .5), top, lambda p, u, v: 1 - veins(p, 1)[0] * .8 + fbm(p, 20, 3) * .3); m.picture('below', (.5, 0, .5, .5), below, lambda p, u, v: veins(p, 0)[0] + (1 - np.minimum(cells(p, 16, 3), .3) / .3) * .4)
        m.picture('stalk', (0, .5, .2, .5), spine, lambda p, u, v: 1 - np.minimum(cells(p, 22, 4), .5)); m.picture('petal', (.22, .5, .3, .5), lambda p, u, v: mix(np.broadcast_to(hexc('#f4efe6'), p.shape), hexc('#e9a9b8'), (1 - sstep(.0, .35, v)) * .8) * (.9 + .1 * np.abs(np.sin(u * 40)))[..., None]); m.picture('bud', (.55, .5, .2, .3), lambda p, u, v: mix(np.broadcast_to(hexc('#6d7a3c'), p.shape), hexc('#8a3a34'), sstep(.3, .7, fbm(p * 3 + u[..., None] * 9, 3))))
        m.picture('heart', (.78, .5, .2, .3), lambda p, u, v: mix(np.broadcast_to(hexc('#e8c060'), p.shape), hexc('#b0405a'), sstep(.2, .8, v)))
        def pad(cx, cy, R, seed, nt, nr, rim):
            th = np.linspace(0, 2 * PI, nt + 1); r = np.linspace(0, 1, nr)**.9; edge = 1 + .012 * np.sin(th * 5 + seed) + .008 * np.sin(th * 11); T, K = np.meshgrid(th, r, indexing='ij'); cut = np.abs(np.sin(T / 2 + seed))**.25; out = K * R * edge[:, None]
            X = cx + np.sin(T) * out; Y = cy + np.cos(T) * out; wave = .008 * np.sin(T * 6 + K * 5)
            P = np.stack([X, Y, .03 + wave * K], -1)[..., :]; wall = np.linspace(0, 1, (5, 4, 2)[d])[1:]; W = np.stack([np.stack([cx + np.sin(th) * (R * edge + .035 * q * R), cy + np.cos(th) * (R * edge + .035 * q * R), .03 + .008 * np.sin(th * 6 + 5) + rim * q * np.abs(np.sin(th / 2 + seed))**.3], -1) for q in wall], 1)
            up = np.concatenate([P, W], 1); m.pics['top']['P'] = m.pics['below']['P'] = None; m.sheet('top', up[::-1]); low = up - np.array([0, 0, .012]); k = np.abs(((th / (2 * PI) * RIBS) % 1) - .5) * 2; low[..., 2] -= (d < 2) * (.035 * R * sstep(.72, 1, k)[:, None] * np.concatenate([(1 - .75 * K[0]) * sstep(0, .1, K[0]), np.zeros(len(wall))])[None]); m.sheet('below', low)
        pad(0, 0, 1, .4, (108, 72, 27)[d], (12, 6, 3)[d], .13); big = (m.pics['top']['P'], m.pics['below']['P']); pad(1.28, -.62, .42, 2.1, (54, 36, 14)[d], (7, 4, 2)[d], .085); m.pics['top']['P'], m.pics['below']['P'] = big
        crown = np.array([.55, -.35, -2.6])
        for end in ([0, 0, .0], [1.28, -.62, .0], [.98, .55, .05]): e = np.array(end, float); m.pipe('stalk', [e, e * [.9, .9, 0] + [0, 0, -.5], (e * [1, 1, 0] + crown * [1, 1, 0]) / 2 + [0, 0, -1.5], crown], [(0, .045 if end[0] < 1 else .03), (1, .03)], (8, 6, 4)[d], (16, 9, 5)[d])
        f = np.array([.98, .55, .09])  # the flower
        for ring, n, l, tilt in ((0, 11, .2, .06), (1, 11, .19, .4), (2, 10, .175, .72), (3, 9, .15, 1.0), (4, 7, .115, 1.28))[::(1, 1, 2)[d]]:
            for i in range(n):
                a = (i + ring * .5) / n * 2 * PI + g.uniform(-.06, .06); b = tilt + g.uniform(-.08, .08); s = np.linspace(0, 1, (6, 4, 3)[d]); w = np.linspace(-1, 1, (4, 3, 2)[d]); wide = curve([(0, .012), (.35, .04), (.7, .052), (.92, .036), (1, .014)], s) * (1.5 if d == 2 else 1); o = np.array([math.sin(a), math.cos(a)]); side = np.array([o[1], -o[0]]); up = l * s * math.sin(b) + .05 * s**2 * l / .15 * .4; out = l * s * math.cos(b) + .03
                m.sheet('petal', np.stack([np.stack([f[0] + o[0] * out + side[0] * q * wide, f[1] + o[1] * out + side[1] * q * wide, f[2] + up + .012 * q * q], -1) for q in w]))
        m.sheet('heart', [[f + np.array([math.sin(a) * r, math.cos(a) * r, h]) for r, h in ((.05, .02), (.045, .07), (.0, .08))] for a in np.linspace(0, 2 * PI, 9)])
        for i in range(4): a = i / 4 * 2 * PI + .3; o = np.array([math.sin(a), math.cos(a), 0]); side = np.array([o[1], -o[0], 0]); m.sheet('bud', [[f + o * (.03 + .17 * s) + side * q * (.05 * math.sin(PI * min(.95, s + .15))) + [0, 0, -.02 + .02 * s] for s in np.linspace(0, 1, 4)] for q in (-1, 0, 1)])
        m.bounds((-1.0, -1.0, -2.6), (1.72, 1.0, 2.6)); return m
    return grown('giant-water-lily', make, 1024, bump=1.2, rough=.45)


@life('water-hyacinth', 'x')
def _():
    # Pontederia crassipes: round glossy leaves on swollen stalks full of air, purple flowers with a yellow eye, and dark feathery roots hanging below.
    def make(d):
        m = Plant(); g = np.random.default_rng(8)
        m.picture('leaf', (0, 0, .5, .5), lambda p, u, v: mix(np.broadcast_to(hexc('#3f7a26'), p.shape), hexc('#79a83c'), sstep(.3, .75, np.abs(np.sin((u - .5) * (9 + 14 * v)))**6 * .22 + .3 * v + .25 * np.exp(-((u - .5) / .03)**2))) * (.85 + .3 * fbm(np.stack([u, v, 0 * u], -1), 7, 2))[..., None], lambda p, u, v: np.abs(np.sin((u - .5) * 60))**.5 * .15)
        m.picture('stalk', (.5, 0, .25, .5), lambda p, u, v: mix(mix(np.broadcast_to(hexc('#8fae4a'), p.shape), hexc('#5f8f33'), sstep(.55, .9, v)), hexc('#a8a05a'), (1 - sstep(.0, .2, v)) * .8) * (.9 + .2 * np.abs(np.sin(u * 40)))[..., None])
        m.picture('root', (.75, 0, .25, .5), lambda p, u, v: mix(np.broadcast_to(hexc('#4a3040'), p.shape), hexc('#1d1518'), v) * (.6 + .8 * noise(np.stack([u * 6, v * 60, 0 * u], -1), 1.5))[..., None])
        def petal(p, u, v): tint = np.floor(u * 2); x = (u * 2) % 1; c = mix(np.broadcast_to(hexc('#b79ae0'), p.shape), hexc('#d9c6f0'), v) * (.88 + .16 * np.abs(np.sin(x * 22)))[..., None]; c = mix(c, hexc('#5f3fb8'), (tint == 1) * (1 - sstep(.5, .95, np.hypot((x - .5) / .42, (v - .55) / .4)))); return mix(c, hexc('#f2d13a'), (tint == 1) * (1 - sstep(.7, 1, np.hypot((x - .5) / .16, (v - .58) / .17))))
        m.picture('petal', (0, .5, .5, .5), petal)
        def leaf(base, a, lean, long, size):
            o = np.array([math.sin(a), math.cos(a), 0]); tip = base + o * long * math.sin(lean) + np.array([0, 0, long * math.cos(lean)]); mid = (base + tip) / 2 + o * long * .1; side = np.array([o[1], -o[0], 0])
            if d < 2: m.pipe('stalk', [base, mid * .6 + base * .4, mid, tip], [(0, .008), (.3, .021), (.5, .019), (.8, .007), (1, .0045)], (8, 5)[d], (9, 6)[d])
            else: m.sheet('stalk', [[base + side * q * .012, mid * .8 + base * .2 + side * q * .021, tip + side * q * .005] for q in (-1, 1)])
            turn = lean + g.uniform(.1, .5); f = o * math.sin(turn) + np.array([0, 0, math.cos(turn)]); n = np.cross(side, f); u = np.linspace(-1, 1, (7, 5, 3)[d]); s = np.linspace(0, 1, (9, 6, 4)[d])**.9; w = curve([(0, .12), (.1, .6), (.25, .9), (.5, 1), (.75, .86), (.92, .5), (1, .1)], s) * size * .6
            m.sheet('leaf', [[tip + f * (k * size + (abs(q)**2) * size * -.12 * (1 - k)) + side * q * wk + n * (q * q * .25 * size + .12 * size * k * k) * 1 for k, wk in zip(s, w)] for q in u])
        for c, n, big in (((-.13, .05), 8, 1.), ((.14, .1), 7, .9), ((.03, -.15), 7, .85)):
            base = np.array([*c, -.01])
            for i in range(n): inner = i >= 5; leaf(base + g.uniform(-.012, .012, 3), i * 2.4 + c[0] * 9, (.35 if inner else 1.0) + g.uniform(-.12, .15), (.21 if inner else .16) * big * g.uniform(.85, 1.15), .15 * big * g.uniform(.85, 1.15))
            for i in range((24, 14, 7)[d]):
                a = i * 2.4 + g.uniform(-.3, .3); r = .012 + .045 * math.sqrt(i / (24, 14, 7)[d]); l = g.uniform(.2, .42) * big; q = base + [math.sin(a) * .012, math.cos(a) * .012, -.005]; e = base + [math.sin(a) * r * 1.9, math.cos(a) * r * 1.9, -l]; K = (9, 7, 3)[d]; t = np.linspace(0, 1, K); wide = (.016, .02, .034)[d] * np.sin(np.clip(t * .93 + .06, 0, 1) * PI)**.6 * (.55 + .45 * (np.arange(K) % 2)); line = q + (e - q) * t[:, None] + np.stack([.01 * np.sin(t * 7 + i), .01 * np.cos(t * 6 + i), 0 * t], -1)
                for k in (0, PI / 2): o = np.array([math.cos(a + k), -math.sin(a + k), 0]); m.sheet('root', [line - o * wide[:, None], line + o * wide[:, None]])  # two crossed ribbons with ragged edges
        base = np.array([-.13, .05, 0]); m.pipe('stalk', [base, base + [.01, .01, .2], base + [.02, .01, .4]], [(0, .008), (1, .005)], (6, 4, 3)[d], (6, 4, 2)[d])
        for i in range(9):
            a = i * 2.4; h = .27 + .016 * i; c = base + np.array([.015 + math.sin(a) * .03, .01 + math.cos(a) * .03, h]); e = np.array([math.sin(a), math.cos(a), .25]); e /= np.linalg.norm(e); x = np.cross(e, [0, 0, 1.]); x /= np.linalg.norm(x); y = np.cross(x, e); V = []
            for j in range(6): b = j / 6 * 2 * PI; o = x * math.sin(b) + y * math.cos(b); s = np.cross(e, o); V.append([c, c + o * .029 + s * .017 + e * .012, c + o * .052 + e * .012, c + o * .029 - s * .017 + e * .012])
            m.copies('petal', V, [(0, 1, 2, 3)], [(.5, 0), (1, .55), (.5, 1), (0, .55)], np.array([1, 0, 0, 0, 0, 0]), 2)
        m.bounds((-.32, -.32, -.44), (.32, .32, .44)); return m
    return grown('water-hyacinth', make, 1024, bump=.6, rough=.3)


def bark(base, light, dark, moss, wet_to=6., lines=1.):
    B, L, D, M = map(hexc, (base, light, dark, moss))
    def f(p, u, v): n = fbm(p, .5, 2); c = mix(np.broadcast_to(B, p.shape), L, sstep(.45, .7, fbm(p * np.array([1, 1, .4]), 1.1, 5)) * .7); c = mix(c, D, sstep(.55, .72, fbm(p * np.array([1, 1, 3.]), 2.2, 9)) * .4 * lines); c = mix(c, L * 1.15, (1 - sstep(.25, .5, cells(p, .9, 4))) * .35 * (p[..., 2] > wet_to)); c = mix(c, M, sstep(.4, .62, n + .1 * sstep(wet_to, 0, p[..., 2])) * (1 - sstep(wet_to - 1, wet_to + 4, p[..., 2])) * .65); c = mix(c, D, (1 - sstep(wet_to - .6, wet_to + .6, p[..., 2] + n)) * .35); return c * (.8 + .4 * fbm(p, 7, 3))[..., None]
    return f


@life('kapok-tree')
def _():
    # Ceiba pentandra: thin buttresses like walls, a straight grey trunk without branches for twenty metres, and a wide crown like an umbrella above the forest.
    H = 32.; butt = [(.2, 3.9, 6.6), (1.15, 3.1, 5.4), (2.05, 4.3, 7.2), (3.2, 3.4, 5.8), (4.2, 4.0, 6.4), (5.3, 3.2, 6.9)]
    def make(d):
        m = Plant(); g = np.random.default_rng(12); m.picture('bark', (0, 0, .62, 1), bark('#857c6c', '#a9a294', '#4f4a3e', '#59683a', 6.5), lambda p, u, v: fbm(p * np.array([1, 1, 4.]), 1.6, 3) * .8 + fbm(p, 6, 3) * .3); m.picture('limb', (.63, 0, .36, .45), lambda p, u, v: mix(np.broadcast_to(hexc('#8d8373'), p.shape), hexc('#5d5446'), fbm(np.stack([u * 2, v * 5, 0 * u], -1), 3, 2)))
        leafy = ['#3c5c22', '#4d7029', '#2f4c1f', '#5f7f33']; m.picture('leaf', (.63, .5, .36, .45), lambda p, u, v: np.stack([hexc(x) for x in leafy])[np.clip((u * 4).astype(int), 0, 3)] * (.75 + .5 * v)[..., None])
        # The trunk is one skin, with more points where the edges of the buttresses are.
        per = (15, 9, 4)[d]; q = np.linspace(-1, 1, per, endpoint=False); q = np.sign(q) * np.abs(q)**2.4; mids = [b[0] for b in butt]; ang = []
        for i, c in enumerate(mids): lo = (c + (mids[i - 1] - (2 * PI if i == 0 else 0))) / 2; hi = (c + (mids[(i + 1) % 6] + (2 * PI if i == 5 else 0))) / 2; ang += [c + (x * (c - lo) if x < 0 else x * (hi - c)) for x in q]
        ang = np.array(ang + [ang[0] + 2 * PI]); z = np.concatenate([np.linspace(0, 1, (26, 13, 6)[d])**1.25 * 8.5, np.linspace(8.5, 21.5, (9, 5, 3)[d])[1:]]); A, Z = np.meshgrid(ang, z, indexing='ij'); R = curve([(0, 1.25), (4, 1.12), (9, .98), (17, .82), (20, .86), (21.5, .5)], Z)
        for i, (c, reach, tall) in enumerate(butt): dl = np.abs((A - c + PI) % (2 * PI) - PI); up = np.clip(1 - Z / tall, 0, 1); R = R + reach * (up**1.9 + .25 * np.exp(-Z / .5)) * np.clip(1 - dl / .62, 0, 1)**(7 + 3 * up) * .9
        A2 = A + .05 * np.sin(Z * .9 + A * 2) * np.exp(-Z / 5); lean = np.stack([.012 * Z + .1 * np.sin(Z * .25), .08 * np.sin(Z * .2 + 1), 0 * Z], -1); P = np.stack([np.sin(A2) * R, np.cos(A2) * R, Z - .25], -1) + lean; m.sheet('bark', P)
        hub = np.array([.012 * 20 - .1, 0, 20.2]); tips = [hub + [1., .5, 6.5], hub + [-1.4, -1, 6.8]]
        for i in range(8):
            a = i / 8 * 2 * PI + g.uniform(-.25, .25); far = g.uniform(6.5, 10.5); rise = g.uniform(4.2, 7.5) + (10 - far) * .5; s = hub + [0, 0, g.uniform(-1.6, .8)]; e = s + [math.sin(a) * far, math.cos(a) * far, rise]; k1 = s + [math.sin(a) * far * .3, math.cos(a) * far * .3, rise * .22]; k2 = s + [math.sin(a + .15) * far * .65, math.cos(a + .15) * far * .65, rise * .72]; m.pipe('limb', [s, k1, k2, e], [(0, .42), (.4, .27), (1, .06)], (7, 5, 3)[d], (12, 7, 4)[d]); tips.append(e)
            for f in range(4):
                b = a + g.uniform(-1.1, 1.1); w = (k1, k2, k2, e)[f] * .7 + (k2, e, e, e)[f] * .3; l = g.uniform(2.4, 4.6); o = w + [math.sin(b) * l, math.cos(b) * l, g.uniform(.8, 2.6)]; tips.append(o)
                if d < 2: m.pipe('limb', [w, (w + o) / 2 + [0, 0, -.2], o], [(0, .15), (1, .035)], (5, 3)[d], (6, 4)[d])
        # Leaves with fingers, in clouds round the end of every branch.
        n, size = ((1700, 1.3), (560, 2.), (84, 4.7))[d]; tips = np.array(tips); at = tips[g.integers(0, len(tips), n)]; o = g.normal(0, 1, (n, 3)); o /= np.linalg.norm(o, axis=1, keepdims=True); c = at + o * np.array([2.7, 2.7, 1.25]) * g.uniform(.45, 1, (n, 1))**.5; c[:, 2] = np.minimum(c[:, 2], H - .7 - .018 * (c[:, 0]**2 + c[:, 1]**2)); c[:, 2] = np.maximum(c[:, 2], 21.5)
        nrm = o * .5 + [0, 0, .75] + g.normal(0, .35, (n, 3)); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True); x = np.cross(nrm, g.normal(0, 1, (n, 3))); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(nrm, x); s = size * g.uniform(.7, 1.2, n)[:, None]; V, F, uv = [c], [], [(.5, 0)]; fingers = 5 if d < 2 else 4
        for j in range(fingers): b = j / fingers * 2 * PI; r = x * math.cos(b) + y * math.sin(b); t = -x * math.sin(b) + y * math.cos(b); V += [c + (r * .45 + t * .2) * s, c + r * .75 * s - nrm * .16 * s, c + (r * .45 - t * .2) * s]; uv += [(.1, .5), (.5, 1), (.9, .5)]; F.append((0, 1 + j * 3, 2 + j * 3, 3 + j * 3))
        shade_ = np.where(c[:, 2] > at[:, 2] + .3, g.integers(0, 4, n) | 1, g.integers(0, 2, n) * 2); m.copies('leaf', np.stack(V, 1), F, uv, shade_, 4); return m.bounds((-13, -13, -.25), (13, 13, H))
    return grown('kapok-tree', make, bump=1.1, rough=.85)


@life('acai-palm')
def _():
    # Euterpe oleracea: a clump of thin, slightly bent trunks, each with a smooth green shaft and long feathery leaves whose leaflets hang straight down.
    H = 17.5; g0 = np.random.default_rng(21); stems = [(.0, .1, 14.2, .25, .1), (.42, .3, 11.8, .7, .5), (-.4, .2, 12.6, -.8, .3), (.15, -.42, 9.6, .3, -1.0), (-.32, -.3, 7.4, -.9, -.8), (.5, -.12, 5.0, 1.2, -.1)]
    def make(d):
        m = Plant(); g = np.random.default_rng(5); m.picture('stem', (0, 0, .3, 1), lambda p, u, v: mix(mix(np.broadcast_to(hexc('#8d8676'), p.shape), hexc('#5d564a'), sstep(.4, .7, fbm(np.stack([u * 2, v * 9, 0 * u], -1), 3, 2))), hexc('#c9c4b4'), (np.abs((v * 60) % 1 - .5) > .44) * .5) * (1 - .35 * (1 - sstep(.25, .5, v)))[..., None], lambda p, u, v: (np.abs((v * 60) % 1 - .5) > .42) * .6 + noise(np.stack([u * 20, v * 100, 0 * u], -1), 1) * .4)
        m.picture('shaft', (.32, 0, .2, .4), lambda p, u, v: mix(np.broadcast_to(hexc('#7a8a3a'), p.shape), hexc('#4f7030'), v)); m.picture('root', (.54, 0, .2, .4), lambda p, u, v: mix(np.broadcast_to(hexc('#7a4530'), p.shape), hexc('#4a2c20'), fbm(np.stack([u * 3, v * 6, 0 * u], -1), 4, 2)))
        green = ['#3f6b22', '#55802c', '#6b9238', '#4a5f28']; m.picture('leaf', (.32, .45, .4, .5), lambda p, u, v: np.stack([hexc(x) for x in green])[np.clip((u * 4).astype(int), 0, 3)] * (.8 + .35 * v)[..., None] * (.55 if d == 2 else 1)); m.picture('fruit', (.76, 0, .22, .4), lambda p, u, v: mix(np.broadcast_to(hexc('#8a6a3c'), p.shape), hexc('#241628'), sstep(.25, .6, v + noise(np.stack([u * 8, v * 20, 0 * u], -1), 2) * .3)))
        for i, (x, y, h, bx, by) in enumerate(stems):
            r = .1 - .004 * i; top = np.array([x + bx * 1.5, y + by * 1.5, h]); mid = np.array([x + bx * .45, y + by * .45, h * .5]); m.pipe('stem', [(x, y, -.2), mid, top], [(0, r * 1.35), (.06, r), (1, r * .72)], (9, 6, 4)[d], (16, 8, 4)[d]); shaft = top + [bx * .12, by * .12, 1.0]; m.pipe('shaft', [top, shaft], [(0, r * .95), (.25, r * 1.15), (1, r * .6)], (8, 5, 3)[d], (5, 3, 2)[d])
            for j in range((14, 7, 0)[d]): a = j / (14, 7, 1)[d] * 2 * PI; m.pipe('root', [(x + math.sin(a) * r, y + math.cos(a) * r, .45 + .2 * (j % 3)), (x + math.sin(a) * r * 2.4, y + math.cos(a) * r * 2.4, .1), (x + math.sin(a) * r * 3.4, y + math.cos(a) * r * 3.4, -.22)], .017, 3, 4)
            if i < 4 and d < 2:
                for j in range(3):  # bunches of small dark berries under the leaves
                    a = j * 2.1 + i
                    for s in np.linspace(-.5, .5, (6, 3)[d]): m.pipe('fruit', [top + [0, 0, .02], top + [math.sin(a + s) * .32, math.cos(a + s) * .32, .05], top + [math.sin(a + s) * .5, math.cos(a + s) * .5, -.5]], [(0, .012), (.4, .02), (1, .012)], 3, 5)
            for j in range(10):
                a = j * 2.4 + i; up = (.15, .4, .7, .95, 1.2)[j % 5] + g.uniform(-.08, .08); L = g.uniform(3.0, 3.6) * (.75 + .25 * h / 14); dv = np.array([math.sin(a), math.cos(a), 0]); t = np.linspace(0, 1, (9, 6, 4)[d]); th = up + t * (1.0 + .35 * up); step = np.stack([np.sin(th), np.cos(th)], -1); step = np.cumsum(np.concatenate([[[0, 0]], (step[1:] + step[:-1]) / 2 * L / (len(t) - 1)]), 0); line = shaft + dv * step[:, :1] + np.array([0, 0, 1.]) * step[:, 1:]; side = np.array([dv[1], -dv[0], 0])
                if d == 2:  # one folded blade
                    broad = (.62 * np.sin(np.clip(t * .8 + .14, 0, 1) * PI)**.6)[:, None]; m.sheet('leaf', [line + (side * sg * .55 + np.array([0, 0, -.8])) * broad * abs(sg) for sg in (1, 0, -1)], u=((j % 3) / 4 + .04, (j % 3) / 4 + .2)); continue
                m.pipe('shaft', line, [(0, .028), (1, .006)], 3, len(t))
                n = (24, 13)[d]; k = np.linspace(.1, .99, n); c = np.stack([np.interp(k, t, line[:, q]) for q in range(3)], -1); tan = np.stack([np.interp(np.minimum(k + .03, 1), t, line[:, q]) - np.interp(k - .03, t, line[:, q]) for q in range(3)], -1); tan /= np.linalg.norm(tan, axis=1, keepdims=True); long = 1.05 * np.sin(np.clip(k * .86 + .14, 0, 1) * PI)**.55 * L / 2.8; w = (.034, .062)[d]
                for sg in (1, -1):
                    o = side * sg * .6 + np.array([0, 0, -.5]) + tan * .35; o /= np.linalg.norm(o, axis=1, keepdims=True); mid = c + o * (long * .5)[:, None]; e = mid + (o * .25 + np.array([0, 0, -1.])) * (long * .55)[:, None]; m.copies('leaf', np.stack([c - tan * w * .5, mid - tan * w, e, mid + tan * w], 1), [(0, 1, 2, 3)], [(.5, 0), (0, .5), (.5, 1), (1, .5)], np.full(n, (j + i) % 3), 4)
        return m.bounds((-3.6, -3.6, -.2), (3.6, 3.6, H))
    return grown('acai-palm', make, bump=1., rough=.6)


@life('fallen-rainforest-tree', 'y')
def _():
    # A large tree that has fallen into the river: a plate of torn roots at one end, broken branches at the other, and algae over the bark. One unit is 11 metres.
    b = Body(); g = np.random.default_rng(17); trunk = [(0, .4, .062), (.004, .2, .056), (-.012, 0, .048), (.006, -.2, .04), (.0, -.36, .036), (-.02, -.5, .034)]
    b.loft(trunk, [(0, .066), (.05, .05), (.14, .041), (.4, .037), (.52, .038), (.75, .029), (1, .021)], [(0, .06), (.05, .048), (.14, .04), (.4, .035), (.75, .028), (1, .02)], nv=100, nu=30, tag='trunk')
    for i in range(22):  # roots
        a = i / 22 * 2 * PI * 2 + g.uniform(-.15, .15); l = g.uniform(.1, .2) * (1 if i % 3 else .7); up = math.cos(a); d = np.array([math.sin(a), 0, up if up > 0 else up * .42]); s = np.array([0, .4 + g.uniform(-.012, .012), .062]); e = s + d * l + [0, g.uniform(-.05, .06), g.uniform(-.01, .02)]; e[2] = max(e[2], .01); m1 = s + d * l * .5 + [g.uniform(-.014, .014), .014, g.uniform(-.01, .012)]; b.loft([s, m1, e], [(0, .017), (.4, .0085), (1, .0025)], nu=12, nv=28, tag='root')
        for k in range(2): q = m1 + (e - m1) * g.uniform(.1, .7); f = q + d * l * .3 + g.uniform(-.035, .035, 3) * [1, 1, .5]; b.loft([q, (q + f) / 2 + g.uniform(-.006, .006, 3), f], [(0, .006), (1, .002)], nu=8, nv=16, tag='root')
    b.ball((0, .4, .06), (.056, .016, .048), tag='root')
    for y, a, l, r in ((-.1, 1.15, .24, .019), (-.21, -.9, .27, .019), (-.3, .3, .24, .016), (-.36, 1.45, .2, .014), (-.42, -.5, .2, .013), (.08, -1.25, .055, .015)):
        s = np.array([0, y, .043]); d = np.array([math.sin(a), -.75, math.cos(a) * .8]); d /= np.linalg.norm(d); e = s + d * l; e[2] = max(e[2], .012); m1 = s + d * l * .55 + [0, -.01, .012]; b.loft([s, m1, e], [(0, r), (.6, r * .65), (1, r * .38)], nu=14, nv=30, tag='limb')
        if l > .1:
            for k in range(3): q = m1 + (e - m1) * (k * .4); f = q + (d + g.uniform(-.8, .8, 3)) * l * .32; f[2] = max(f[2], .006); b.loft([q, (q + f) / 2 + [0, 0, .006], f], [(0, r * .42), (1, .0022)], nu=8, nv=18, tag='limb')
    def paint(p, n):
        q = p * np.array([1, .22, 1]); c = mix(np.broadcast_to(hexc('#5a4735'), p.shape), hexc('#30251b'), sstep(.42, .62, noise(q, 105, 3) * .6 + fbm(q, 40, 5) * .4)); c = mix(c, hexc('#8a765c'), sstep(.55, .8, fbm(p * np.array([1, .35, 1]), 16, 8, 5)) * .6)  # where the bark has come off
        c = mix(c, hexc('#4b5130'), sstep(.42, .62, fbm(p, 11, 12) + .18 * n[..., 2]) * sstep(.0, .9, n[..., 2]) * .7); c = mix(c, hexc('#7d6b4c'), sstep(.55, .75, fbm(p, 30, 4)) * sstep(.4, .9, n[..., 2]) * .5); root, _ = b.near(p, 'root'); c = mix(c, hexc('#6d4a33'), (1 - sstep(1.1, 1.6, root)) * .55)
        return mix(c, hexc('#9c8460'), (p[..., 1] < -.497) * 1.) * (.85 + .3 * fbm(p, 40, 4, 3))[..., None]
    return b.build('fallen-rainforest-tree', paint, voxel=.0036, soft=1, relief=lambda p, n: noise(p * np.array([1, .16, 1]), 120, 3) * .9 * (1 - sstep(.4, .8, np.abs(n[..., 1]))) + fbm(p, 40, 3, 5) * .7, bump=1.35, rough=.9)

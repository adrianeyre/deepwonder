"""Supporting Life for issue #352. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, eye, fan, moves

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- fish --------------------------------------------------------------------------------------------
NU, NV = 72, 140
AT = .5 - .5 * np.cos(np.linspace(.02, PI - .02, NV))  # how far along the body each ring of the grid is


def between(top, bottom):
    """Half heights and middles of a body, from the lines of its back and its belly."""
    s = np.array(sorted({a for a, _ in top} | {a for a, _ in bottom})); t, b = curve(top, s), curve(bottom, s)
    return list(zip(s, (t - b) / 2)), list(zip(s, (t + b) / 2))


def flat(c, p): return np.broadcast_to(hexc(c), p.shape)


def tiles(s, u, long, round_, start=.2):
    """Scales in rows. How far inside its scale each point is (0 at the edge), and how far back on it."""
    a = (s - start) * long / (1 - start); b = u * round_; row = np.floor(a); best = np.zeros(np.shape(s)); back = best.copy()
    for r in (row, row - 1):  # the scale in front lies over the one behind
        y = a - r; x = (b + .5 * (r % 2)) % 1 - .5; d = np.hypot(y / 1.62, x / .6); on = d < 1; best = np.where(on, 1 - d, best); back = np.where(on, y / 1.62, back)
    return best, back


def shape(m, f):
    """Moves the surface of the body in or out. f(s, a, p) is how far, where a runs from 0 at the back to pi at the belly."""
    q = m.parts[0]['P']; s = np.broadcast_to(AT, q.shape[:2]); u = np.linspace(0, 2 * PI, q.shape[0])[:, None]; a = np.broadcast_to(np.minimum(u, 2 * PI - u), q.shape[:2])
    c = np.stack([np.zeros(NV), .5 - AT, curve(m._c, AT)], -1)[None]; d = q - c; r = np.linalg.norm(d, axis=-1, keepdims=True); q[:] = q + d / np.maximum(r, 1e-6) * np.minimum(f(s, a, q), 9)[..., None]


def disc(m, s, z, r, colour, out=.3, deep=.0):
    """A nearly flat eye that lies in the side of the head at the height z. colour(d, p) is its colour, with d = 1 at the rim."""
    w, h, c = (float(curve(t, np.array([s]))[0]) for t in (m._w, m._h, m._c)); k = np.clip((z - c) / h, -.98, .98); x = w * math.sqrt(1 - k * k)
    n = np.array([x / w**2, .0, (z - c) / h**2]); n[1] = .12 * np.linalg.norm(n); n /= np.linalg.norm(n); t = np.cross([0, 1., 0], n); t /= np.linalg.norm(t); f = np.cross(n, t)
    a = np.linspace(0, 2 * PI, 27); b = np.linspace(.001, PI * .62, 13)
    for sg in (1, -1):
        o = np.array([x, .5 - s, z]) - n * deep; P = o + (np.sin(b)[None, :, None] * (np.cos(a)[:, None, None] * t + np.sin(a)[:, None, None] * f)) * r + np.cos(b)[None, :, None] * n * r * out; P = P * [sg, 1, 1]
        m.add(P, lambda p, u, v, sg=sg: colour(np.sin(v * PI * .62) * (v < .8) + (v >= .8) * 1., p), .03, None, True)


def ringed(iris, pupil=.46, rim='#15181a', gold=None):
    def f(d, p):
        c = mix(flat(iris, p) * (.8 + .4 * fbm(p, 160))[..., None], hexc(rim), sstep(.84, .96, d))
        if gold: c = mix(c, hexc(gold), np.exp(-((d - pupil - .09) / .06)**2))
        return mix(c, np.array([.012, .012, .016]), 1 - sstep(pupil - .04, pupil + .03, d))
    return f


def web(rays, inner, outer, rim=None, at=.9, start=.05, dark=.4, extra=None):
    """Soft rays with thin skin between them. extra(c, p, a, b) paints on top of it."""
    def f(p, a, b):
        r = np.abs(np.sin((a + .03 / rays * np.sin(b * 9)) * rays * PI)); c = mix(flat(inner, p), hexc(outer), sstep(start, .85, b + (fbm(p, 16, 3) - .5) * .3)); c = c * (1 - dark + dark * 1.2 * r**.5)[..., None] * (.92 + .16 * fbm(p, 30, 4, 2))[..., None]
        if extra: c = extra(c, p, a, b)
        return mix(c, hexc(rim), sstep(at, at + .06, b)) if rim else c
    return f


def edge(table, spines, upto=1., cut=.16, first=0.):
    """The heights of a fin whose edge dips between its spines."""
    a = np.linspace(0, 1, 200); h = curve(table, a); k = (a - first) / (upto - first) * spines; on = (k > 0) & (k < spines); return list(zip(a, h * (1 - cut * on * (1 - np.abs(np.cos(k * PI))**.7))))


def fin(m, s0, s1, ang, height, sweep, paint, thick=.008, na=40, nb=14, out=None, mirror=False, sink=.1, rays=0, curl=0., share=.12):
    out = ang if out is None else out; m.foil(lambda a: m.surf(s0 + (s1 - s0) * a, ang, sink), np.array([math.sin(out), 0, math.cos(out)]), height, sweep, paint, thick, na, nb, share, mirror, curl)
    for q in m.parts[-(2 if mirror else 1):]: q['bump'] = lambda p, u, v: np.abs(np.sin(v * rays * PI))**.6 * .7 + fbm(p, 40, 3, 2) * .2


def bony(name, top, bottom, wide, coat, gill, mouth, eye_, scales=(36, 26, .7), more=None, rough=.4, power=2., dents=None, gap='#1a1512'):
    """A bony fish. coat(p, s, a, k, e, y) gives its colour, where a is the angle from the back, k = cos(a), and e and y come from tiles().
    gill: (s, bow, from, to), the edge of the gill cover. mouth: (length, height at the tip, slope, width of the dark line). eye_: (s, z, r, colour)."""
    m = Model(); H, C = between(top, bottom); L, R, deep = scales; gs, bow, g0, g1 = gill; ml, mz, ms, mw = mouth
    cover = lambda s, a: s - (gs - bow * ((a - (g0 + g1) / 2) / ((g1 - g0) / 2))**2)
    seen = lambda a: sstep(g0 - .12, g0 + .12, a) * (1 - sstep(g1 - .12, g1 + .12, a))
    def lips(p): y = .5 - p[..., 1]; return np.exp(-((p[..., 2] - mz - ms * y) / mw)**2) * (1 - sstep(ml * .85, ml, y))
    def paint(p, s, u):
        a = np.minimum(u, 2 * PI - u); e, y = tiles(s, u / (2 * PI), L, R, gs); c = coat(p, s, a, np.cos(a), e, y); g = cover(s, a); on = seen(a)
        c = mix(c, hexc(gap), np.exp(-(np.clip(g, -1, 1) / np.where(g > 0, .006, .0016))**2) * .58 * on); return mix(c, hexc(gap), np.clip(lips(p) * 1.3, 0, .92))
    def relief(p, u, v):
        s = np.interp(v, np.linspace(0, 1, NV), AT); a = np.minimum(u, 1 - u) * 2 * PI; e, y = tiles(s, u, L, R, gs); body = sstep(-.004, .006, cover(s, a)); return (sstep(0, .14, e) * .5 + y * .45) * body * deep + (1 - body) * .5 + fbm(p, 40, 3, 2) * .12 - lips(p) * 1.2
    m.body(wide, H, C, paint, nu=NU, nv=NV, bump=relief, power=power)
    def sculpt(s, a, p):
        g = cover(s, a); r = -.0045 * sstep(0, .004, g) * (1 - sstep(.006, .06, g)) * seen(a) - .006 * lips(p); return r + (dents(s, a, p) if dents else 0)
    shape(m, sculpt); disc(m, eye_[0], eye_[1], eye_[2], eye_[3], *(eye_[4:] or (.32, .0)))
    if more: more(m)
    return m.build(name, 'scales', 60, .8, rough=rough)


@life('black-striped-salema')
def _():
    # Brachygenys jessiae: a slender grunt, silver with seven dark lines along its side, a large eye and a forked tail.
    LINES = np.linspace(.3, 1.92, 7)
    def coat(p, s, a, k, e, y):
        n = fbm(p, 8, 2) - .5; c = mix(flat('#d3dbdb', p), hexc('#829698'), sstep(-.1, .95, k + n * .3)); c = mix(c, hexc('#76865f'), sstep(.6, .95, k) * .7); c = c * (.86 + .2 * y + .1 * sstep(0, .2, e))[..., None]
        d = np.min(np.abs(a[..., None] - LINES - .018 * np.sin(s[..., None] * 30 + LINES * 5)), -1); thin = .05 - .016 * sstep(.75, 1, s); on = (1 - sstep(thin * .7, thin * 1.15, d)) * sstep(.045, .1, s - .03 * (a > 1.2)) * (1 - sstep(.97, 1, s))
        c = mix(c, hexc('#16191d'), on * .93); return mix(c, hexc('#5f6d6c'), (1 - sstep(.02, .06, s)) * sstep(-.2, .5, k) * .7)
    clear = lambda rays, tip='#7d8988': web(rays, '#b4bfba', tip, dark=.28)
    def more(m):
        fin(m, .3, .56, 0, edge([(0, .045), (.18, .088), (.35, .092), (.7, .06), (1, .022)], 11, cut=.22), [(0, .03), (1, .05)], clear(11), na=66, rays=11); fin(m, .57, .86, 0, [(0, .045), (.12, .055), (.6, .034), (1, .026)], [(0, .03), (1, .05)], clear(14), rays=14)
        fin(m, .63, .84, PI, [(0, .04), (.15, .058), (.6, .032), (1, .024)], [(0, .03), (1, .045)], clear(10), rays=10); fin(m, .25, .3, 1.72, [(0, .11), (.3, .15), (1, .05)], [(0, .1), (1, .05)], clear(14), out=1.85, mirror=True, rays=14, thick=.005, sink=.04)
        fin(m, .31, .35, 2.75, [(0, .09), (.4, .075), (1, .03)], [(0, .06), (1, .03)], clear(6, '#c4cdca'), mirror=True, rays=6); m.tail(.965, .125, [(0, .2), (.07, .185), (.2, .135), (.4, .078), (.5, .066), (.6, .078), (.8, .135), (.93, .185), (1, .2)], web(18, '#9aa7a4', '#59666a', '#3a4346', .93, dark=.25))
    return bony('black-striped-salema', [(0, -.004), (.012, .012), (.05, .042), (.12, .073), (.25, .1), (.4, .107), (.6, .087), (.8, .047), (.92, .026), (1, .026)], [(0, -.012), (.012, -.024), (.06, -.052), (.15, -.083), (.3, -.103), (.45, -.102), (.65, -.075), (.82, -.036), (.93, -.024), (1, -.025)],
                [(0, .004), (.02, .018), (.07, .036), (.18, .055), (.35, .06), (.55, .05), (.75, .029), (.92, .012), (1, .008)], coat, (.225, .05, .9, 2.5), (.055, -.009, -.2, .0022), (.088, .012, .031, ringed('#d7dbd3', .5, '#30363a', '#e8c98a')), (52, 34, .55), more, rough=.28)


@life('razor-surgeonfish')
def _():
    # Prionurus laticlavius, as it is at the Galápagos (without spots): grey, two dark bars on the head with a pale one between them,
    # a long snout, a yellow tail, and three black plates on each side of the tail stalk.
    def coat(p, s, a, k, e, y):
        n = fbm(p, 6, 2) - .5; z = p[..., 2]; c = mix(flat('#b9bab6', p), hexc('#8b8f92'), sstep(-.5, .9, k + n * .6)); c = c * (.93 + .14 * fbm(p, 40, 4, 3))[..., None]
        face = s + .16 * z; bar = lambda at, w: 1 - sstep(w * .75, w * 1.1, np.abs(face - at + n * .012)); c = mix(c, hexc('#1d2024'), bar(.135, .017) * .9 * sstep(-.14, -.06, z)); c = mix(c, hexc('#d5d8d6'), bar(.183, .02) * .75); c = mix(c, hexc('#1b1e22'), bar(.226, .013) * .93 * sstep(-.16, -.1, z)); c = mix(c, hexc('#d8d9d4'), sum(np.exp(-((s - q - .1 * z) / .02)**2) for q in (.36, .48, .6)) * sstep(.02, .14, z) * .4); c = mix(c, hexc('#23262a'), (1 - sstep(.16, .24, cells(p, 26, 5))) * sstep(.6, .8, s) * (z < .06) * .85)
        c = mix(c, hexc('#8f8f8c'), (1 - sstep(.085, .11, face)) * .8); c = mix(c, hexc('#f2c81f'), sstep(.965, .985, s))
        for at in (.862, .9, .938): d = np.hypot((s - at) / .0135, (z - .001) / .0115); c = mix(c, hexc('#e9ebe6'), (1 - sstep(1.35, 1.75, d)) * .8); c = mix(c, hexc('#101214'), 1 - sstep(.85, 1.1, d))
        return c
    def plates(s, a, p):
        out = 0
        for at in (.862, .9, .938): out = out + .008 * (1 - sstep(.0, 1.2, np.hypot((s - at) / .0135, (p[..., 2] - .001) / .008)))
        return out
    f = lambda r: web(r, '#7d838a', '#54595f', '#23262a', .93, dark=.35)
    def more(m):
        fin(m, .25, .9, 0, edge([(0, .02), (.06, .05), (.25, .072), (.55, .082), (.82, .082), (.94, .055), (1, .02)], 8, .32, .12), [(0, .03), (.7, .05), (1, .06)], f(30), na=70, rays=30); fin(m, .44, .9, PI, [(0, .025), (.1, .055), (.5, .072), (.82, .076), (.94, .05), (1, .02)], [(0, .02), (.7, .05), (1, .06)], f(22), na=48, rays=22)
        fin(m, .262, .33, 1.75, [(0, .16), (.25, .18), (.7, .11), (1, .05)], [(0, .1), (1, .04)], f(16), out=2.0, mirror=True, rays=16, thick=.006, sink=.05); fin(m, .31, .35, 2.85, [(0, .1), (.4, .08), (1, .03)], [(0, .07), (1, .03)], f(5), mirror=True, rays=5)
        yellow = web(20, '#f2c81f', '#ffd92e', '#f7e36a', .96, dark=.22); m.tail(.975, .165, [(0, .215), (.06, .2), (.25, .165), (.5, .15), (.75, .165), (.94, .2), (1, .215)], yellow)
    return bony('razor-surgeonfish', [(0, -.058), (.01, -.043), (.035, -.029), (.065, .008), (.1, .073), (.15, .132), (.23, .185), (.34, .216), (.46, .222), (.6, .194), (.74, .127), (.86, .046), (.93, .026), (1, .031)], [(0, -.07), (.01, -.085), (.045, -.097), (.09, -.12), (.17, -.162), (.28, -.2), (.42, -.217), (.56, -.196), (.71, -.132), (.84, -.047), (.93, -.025), (1, -.03)],
                [(0, .003), (.015, .017), (.06, .03), (.13, .044), (.25, .06), (.42, .065), (.6, .052), (.78, .028), (.9, .015), (1, .009)], coat, (.262, .025, 1.0, 2.35), (.024, -.066, -.3, .0022), (.128, .066, .0185, ringed('#7c7560', .52, '#22262a', '#c9b98a')), (90, 70, .3), more, rough=.5, dents=plates)


@life('mexican-hogfish')
def _():
    # Bodianus diplotaenia, a grown male: a blunt head with a hump, dull red with dark scale edges, a yellow bar on the side,
    # a dark pectoral fin, and long threads on the dorsal, anal and tail fins.
    def coat(p, s, a, k, e, y):
        n = fbm(p, 6, 3) - .5; z = p[..., 2]; c = mix(flat('#aa746c', p), hexc('#7d5148'), sstep(-.5, .9, k + n * .6)); c = mix(c, hexc('#8d7f78'), sstep(.55, 1, s) * .7); body = sstep(.25, .29, s + n * .03)
        c = mix(c, hexc('#4a2a26'), (1 - sstep(.03, .26, e)) * body * .72); c = mix(c, hexc('#d3a898'), sstep(.25, .5, e) * sstep(.3, .8, y) * .35 * body)
        head = (1 - sstep(.2, .3, s + n * .06)); c = mix(c, hexc('#96583c'), head * sstep(.0, .06, z + n * .03) * .75); c = mix(c, hexc('#b85f62'), head * sstep(.02, -.05, z) * .7); c = mix(c, hexc('#dfe4e4'), (1 - sstep(.05, .13, s)) * sstep(-.035, -.055, z) * .8)
        bar = (1 - sstep(.012, .021, np.abs(s - .425 - .1 * z + n * .03 + (fbm(p, 40, 9) - .5) * .018))) * sstep(-.13, -.1, z); return mix(c, hexc('#f6c81c'), bar * .95)
    trail = lambda r: web(r, '#8d5f55', '#8a7f8c', None, dark=.35, extra=lambda c, p, a, b: mix(c, hexc('#cfdfe6'), sstep(.86, .96, a) * .7))
    def more(m):
        fin(m, .27, .9, 0, edge([(0, .02), (.05, .05), (.5, .058), (.8, .072), (.95, .085), (1, .07)], 12, .58, .2), [(0, .03), (.6, .05), (.85, .12), (.95, .24), (1, .27)], trail(24), na=90, rays=24); fin(m, .58, .9, PI, [(0, .025), (.1, .045), (.6, .06), (.94, .08), (1, .065)], [(0, .02), (.6, .07), (.9, .22), (1, .27)], trail(14), na=48, rays=14)
        fin(m, .27, .33, 1.75, [(0, .14), (.3, .155), (.75, .12), (1, .07)], [(0, .08), (1, .02)], web(14, '#1d2423', '#121617', '#6f7c7a', .95, dark=.3), out=1.95, mirror=True, rays=14, thick=.006, sink=.05); fin(m, .3, .345, 2.8, [(0, .1), (.3, .09), (1, .035)], [(0, .13), (.5, .06), (1, .03)], trail(5), mirror=True, rays=5)
        def lobes(p, a, b): c = web(16, '#8f6a60', '#8d8088', None, dark=.35)(p, a, b); c = mix(c, hexc('#262c2c'), (1 - sstep(.24, .34, np.abs(a - .5))) * sstep(.35, .85, b) * .8); return mix(c, hexc('#b9dbe6'), sstep(.42, .49, np.abs(a - .5)) * .75)
        m.tail(.965, .155, [(0, .37), (.03, .33), (.08, .25), (.16, .165), (.3, .125), (.5, .115), (.7, .125), (.84, .165), (.92, .25), (.97, .33), (1, .37)], lobes)
    return bony('mexican-hogfish', [(0, -.022), (.012, .0), (.05, .034), (.09, .076), (.13, .115), (.19, .143), (.32, .157), (.47, .153), (.64, .121), (.8, .073), (.91, .056), (1, .06)], [(0, -.036), (.012, -.054), (.06, -.078), (.14, -.106), (.27, -.13), (.45, -.132), (.62, -.106), (.79, -.064), (.91, -.052), (1, -.056)],
                [(0, .005), (.02, .028), (.07, .048), (.18, .071), (.33, .077), (.5, .068), (.7, .042), (.87, .021), (1, .012)], coat, (.262, .05, .85, 2.6), (.078, -.03, -.16, .003), (.128, .044, .0165, ringed('#c8b04a', .42, '#3a3a2a', '#e8d27a')), (26, 20, .9), more, rough=.45)


@life('bluechin-parrotfish')
def _():
    # Scarus ghobban, a grown male: blue-green scales with salmon edges, a beak, and bright blue bands on the lips, the chin and behind the eye.
    def coat(p, s, a, k, e, y):
        n = fbm(p, 6, 3) - .5; z = p[..., 2]; body = sstep(.2, .3, s + n * .04); c = mix(flat('#2fa79a', p), hexc('#1c9a7e'), sstep(.0, .9, k + n * .5)); c = mix(c, hexc('#5fb7bb'), sstep(-.35, -.9, k + n * .4) * .75); c = mix(c, hexc('#1b8fa8'), sstep(.7, .95, s) * .75)
        c = mix(c, hexc('#d08a62'), (1 - sstep(.08, .36, e)) * body * .92 * (1 - .45 * sstep(.6, .95, s))); head = 1 - sstep(.18, .31, s + n * .05); h = mix(flat('#b79a66', p), hexc('#7f9a78'), sstep(.1, .8, k + n)); h = mix(h, hexc('#a7a6a0'), sstep(-.2, -.8, k + n * .6)); c = mix(c, h, head)
        c = mix(c, hexc('#cf8f9c'), np.exp(-((s - .27) / .05)**2 - ((z + .03) / .035)**2) * .55); y_ = .5 - p[..., 1]; blue = lambda q, w: np.exp(-(q / w)**4)
        marks = np.maximum.reduce([1 - sstep(.012, .02, y_ + .0 * z), blue(z + .046 + .12 * y_ + n * .006, .007) * (y_ < .15), blue(z - .045 - .02 * np.sin(y_ * 60) + n * .008, .0048) * (y_ > .125) * (y_ < .2), blue(z - .028 + .1 * (y_ - .13) + n * .008, .0045) * (y_ > .055) * (y_ < .19), blue(z - .066 - .25 * (y_ - .13) + n * .006, .004) * (y_ > .1) * (y_ < .175)])
        return mix(c, hexc('#0f86b8'), marks * .92) * (.92 + .16 * fbm(p, 36, 4, 3))[..., None]
    def band(r, low='#1d74c4'): return web(r, '#1f9fb2', low, '#22a9dc', .9, dark=.25, extra=lambda c, p, a, b: mix(c, hexc('#d08a72'), np.exp(-((b - .5) / .24)**4) * .85))
    def more(m):
        def beak(p, v, u): z = p[..., 2] + .018; c = mix(flat('#cfe3da', p), hexc('#3fa7b4'), sstep(.012, .026, np.abs(z))); c = mix(c, hexc('#10262c'), 1 - sstep(.0014, .003, np.abs(z + 5 * p[..., 0]**2))); return mix(c, hexc('#5d8f8d'), (1 - sstep(.0008, .002, np.abs(p[..., 0]))) * .7)
        m.ball((0, .487, -.017), (.021, .02, .026), beak, nu=30, nv=24, share=.05)
        fin(m, .24, .89, 0, edge([(0, .022), (.05, .045), (.5, .052), (.9, .056), (1, .03)], 9, .5, .08), [(0, .02), (.6, .035), (1, .06)], band(20), na=70, rays=20); fin(m, .57, .89, PI, [(0, .022), (.1, .045), (.6, .05), (.92, .054), (1, .028)], [(0, .02), (.7, .045), (1, .06)], band(12), na=40, rays=12)
        fin(m, .25, .31, 1.72, [(0, .13), (.25, .15), (.7, .115), (1, .06)], [(0, .09), (1, .03)], web(14, '#c79a78', '#8fc0c4', None, dark=.25, extra=lambda c, p, a, b: mix(c, hexc('#1c7fc0'), 1 - sstep(.08, .16, a))), out=1.95, mirror=True, rays=14, thick=.006, sink=.05); fin(m, .29, .335, 2.8, [(0, .105), (.3, .09), (1, .035)], [(0, .06), (1, .03)], band(5), mirror=True, rays=5)
        def caudal(p, a, b): c = web(15, '#1b8fa8', '#2a5fb0', '#2aa6dc', .93, dark=.3)(p, a, b); return mix(c, hexc('#1296c8'), sstep(.38, .44, np.abs(a - .5)) * .9)
        m.tail(.965, .125, [(0, .225), (.05, .195), (.16, .15), (.35, .125), (.5, .12), (.65, .125), (.84, .15), (.95, .195), (1, .225)], caudal)
    return bony('bluechin-parrotfish', [(0, -.004), (.014, .017), (.05, .049), (.1, .084), (.18, .123), (.3, .147), (.45, .146), (.62, .113), (.78, .068), (.9, .05), (1, .052)], [(0, -.03), (.014, -.045), (.06, -.073), (.14, -.108), (.28, -.139), (.45, -.137), (.62, -.104), (.79, -.057), (.91, -.046), (1, -.048)],
                [(0, .01), (.02, .028), (.07, .05), (.18, .07), (.33, .075), (.5, .066), (.7, .041), (.87, .02), (1, .011)], coat, (.248, .045, .9, 2.55), (.045, -.02, -.25, .002), (.12, .048, .0145, ringed('#c98a4a', .44, '#1f6f86', '#e0a860')), (24, 18, 1.), more, rough=.4)


# --- sharks ------------------------------------------------------------------------------------------
def shark(name, top, bottom, wide, coat, slits, mouth, more, dents=None, rough=.5, bump=.5):
    """slits: [(s, from, to), ...]. mouth: (how far back its middle is, how much it curves, half its width)."""
    m = Model(); H, C = between(top, bottom)
    def gill(s, a): return np.max([np.exp(-((s - c - .006 * np.cos((a - lo) / (hi - lo) * PI - PI / 2)) / .0024)**2) * sstep(lo - .05, lo + .05, a) * (1 - sstep(hi - .05, hi + .05, a)) for c, lo, hi in slits], 0)
    def lips(p, a): x = np.abs(p[..., 0]); y = .5 - p[..., 1]; return np.exp(-((y - mouth[0] - mouth[1] * x**2) / .0026)**2) * (np.cos(a) < -.1) * (1 - sstep(mouth[2] * .88, mouth[2], x))
    def paint(p, s, u): a = np.minimum(u, 2 * PI - u); return mix(coat(p, s, a, np.cos(a)), hexc('#211d1b'), np.clip(gill(s, a) * .85 + lips(p, a) * .85, 0, 1))
    def relief(p, u, v): s = np.interp(v, np.linspace(0, 1, NV), AT); a = np.minimum(u, 1 - u) * 2 * PI; return noise(p * np.array([1, .3, 1]), 420) * .16 + fbm(p, 60, 3) * .16 - gill(s, a) * 2 - lips(p, a) * 2
    m.body(wide, H, C, paint, nu=NU, nv=NV, bump=relief); shape(m, lambda s, a, p: -.004 * gill(s, a) - .004 * lips(p, a) + (dents(s, a, p) if dents else 0)); more(m)
    return m.build(name, 'skin', 140, bump, rough=rough)


@life('galapagos-shark')
def _():
    # Carcharhinus galapagensis: a stout grey shark with a broad, round snout, a tall, upright first dorsal fin,
    # a low ridge between the dorsal fins, and no clear marks on its fins.
    def coat(p, s, a, k):
        n = fbm(p, 6, 2); fine = fbm(p * np.array([1, .35, 1]), 60, 4); back = mix(flat('#7d7a74', p), hexc('#55534f'), sstep(.2, 1, k + (n - .5) * .5)) * (.88 + .24 * fine)[..., None]; line = -.2 - .35 * (1 - sstep(.01, .06, s)) + .08 * sstep(.1, .3, s) - .2 * sstep(.75, .95, s) + (n - .5) * .16
        c = mix(flat('#efede6', p) * (.95 + .07 * n)[..., None], back, sstep(line - .14, line + .16, k)); c = mix(c, hexc('#cfccc3'), np.exp(-((k - (.4 - .5 * s)) / .08)**2) * sstep(.4, .56, s) * (1 - sstep(.7, .84, s)) * .45)
        x = np.abs(p[..., 0]); return mix(c, hexc('#231f1d'), np.exp(-(((.5 - p[..., 1] - .036) / .003)**2 + ((x - .03) / .006)**2)) * (k < -.1) * .8)
    def grey(dusk=.35, under=0.):
        def f(p, a, b): c = flat('#6e6b65', p) * (.86 + .28 * fbm(p, 60, 4))[..., None]; c = mix(c, hexc('#d9d6cd'), under * (1 - sstep(.5, .9, b))); return mix(c, hexc('#33312f'), sstep(.7, 1.02, b + (fbm(p, 24, 3) - .5) * .1) * dusk)
        return f
    def more(m):
        fin(m, .365, .49, 0, [(0, .05), (.14, .11), (.3, .152), (.42, .14), (.6, .085), (.82, .035), (1, .018)], [(0, .05), (.3, .095), (.6, .09), (1, .05)], grey(), .013, 34, sink=.12); fin(m, .5, .79, 0, [(0, .001), (.1, .005), (.9, .005), (1, .001)], [(0, 0), (1, 0)], grey(0), .003, 20, 4)
        fin(m, .795, .855, 0, [(0, .014), (.3, .032), (.6, .022), (1, .009)], [(0, .015), (.4, .035), (1, .04)], grey(), .007, 22, 9); fin(m, .8, .86, PI, [(0, .014), (.3, .034), (.6, .024), (1, .009)], [(0, .015), (.4, .038), (1, .04)], grey(.4), .007, 22, 9)
        fin(m, .245, .345, 2.0, [(0, .15), (.1, .235), (.2, .225), (.42, .14), (.72, .065), (1, .03)], [(0, .1), (.3, .15), (1, .04)], grey(.5, .15), .014, 34, out=1.9, mirror=True, sink=.25, curl=.012); fin(m, .62, .69, 2.45, [(0, .035), (.3, .062), (.7, .042), (1, .018)], [(0, .03), (1, .045)], grey(.4, .3), .008, 22, 9, mirror=True)
        def caudal(p, a, b): return mix(grey(.0)(p, a, b), hexc('#232120'), np.maximum(sstep(.8, 1, b) * .7, sstep(.86, .95, a) * sstep(.4, .7, b) * .6))
        m.tail(.955, .165, [(0, .27), (.06, .25), (.12, .215), (.16, .212), (.28, .14), (.46, .085), (.6, .083), (.76, .115), (.9, .148), (1, .15)], caudal, thick=.013); disc(m, .088, .012, .0105, lambda d, p: mix(mix(flat('#c5b98c', p), hexc('#2b2723'), sstep(.8, .95, d)), hexc('#08090a'), 1 - sstep(.36, .44, d)), .4)
    return shark('galapagos-shark', [(0, -.001), (.012, .017), (.04, .036), (.12, .061), (.25, .089), (.4, .1), (.56, .085), (.75, .05), (.92, .025), (1, .022)], [(0, -.004), (.012, -.016), (.04, -.03), (.12, -.055), (.25, -.083), (.42, -.092), (.6, -.071), (.8, -.034), (.93, -.018), (1, -.016)],
                 [(0, .001), (.006, .023), (.025, .043), (.07, .064), (.18, .084), (.36, .09), (.56, .067), (.78, .031), (.92, .016), (1, .011)], coat, [(.19 + .015 * i, 1.28 + .02 * i, 2.0 - .04 * i) for i in range(5)], (.07, 20, .043), more)


@life('galapagos-bullhead-shark')
def _():
    # Heterodontus quoyi: a blunt head like a pig's with a ridge over each eye, large dark spots, a spine in front of
    # each round dorsal fin, and broad fins that it walks on.
    def spots(p, c, dark='#2f251c', k=1.):
        w = p + (np.stack([fbm(p, 20, i, 2) for i in (5, 6, 7)], -1) - .5) * .02; d = cells(w, 19, 4); c = mix(c, hexc(dark), (1 - sstep(.3, .42, d)) * .9 * k); return mix(c, hexc(dark), (1 - sstep(.1, .2, cells(w, 34, 9))) * .55 * k)
    def coat(p, s, a, k):
        n = fbm(p, 7, 2) - .5; c = mix(flat('#c2b195', p), hexc('#887660'), sstep(-.6, .7, k + n * .7)); c = mix(c, hexc('#6d5a42'), sstep(.52, .72, fbm(p, 9, 8)) * .45 * (k > -.3)); c = c * (.84 + .32 * fbm(p, 80, 4))[..., None]; c = spots(p, c, k=sstep(-.75, -.3, k))
        eyes = np.exp(-((s - .088) / .02)**2) * sstep(.1, .5, k) * (1 - sstep(.9, 1, k)); c = mix(c, hexc('#3b2f24'), eyes * .5); x = np.abs(p[..., 0]); y = .5 - p[..., 1]; return mix(c, hexc('#2a211a'), np.exp(-((x - .021 - .25 * y) / .0025)**2) * (y < .04) * (k < .1) * (k > -.98) * .8)
    def spotted(white=True):
        def f(p, a, b): c = flat('#978467', p) * (.82 + .3 * fbm(p, 60, 4))[..., None]; c = spots(p, c); c = c * (1 - .12 * np.abs(np.sin(a * 24 * PI))**4)[..., None]; c = mix(c, hexc('#3a2e22'), sstep(.72, .9, b) * .5); return mix(c, hexc('#d9cfb8'), sstep(.955, .985, b) * white)
        return f
    def more(m):
        fin(m, .33, .45, 0, [(0, .065), (.15, .108), (.35, .125), (.6, .112), (.85, .06), (1, .02)], [(0, .06), (.4, .075), (1, .05)], spotted(), .014, 34, sink=.12); fin(m, .67, .765, 0, [(0, .045), (.2, .08), (.4, .088), (.65, .072), (1, .015)], [(0, .05), (.4, .065), (1, .045)], spotted(), .012, 30, sink=.12)
        for s, h in ((.322, .06), (.662, .05)): q = m.surf(s, 0, .2); m.tube([q, q + [0, -.012, h * .6], q + [0, -.03, h]], [(0, .007), (.6, .0045), (1, .0006)], plain('#d9ccb0', '#8d7a5c', 60), nu=10, nv=14, share=.015)
        fin(m, .21, .33, 2.1, [(0, .15), (.2, .205), (.45, .2), (.75, .15), (1, .07)], [(0, .07), (.5, .08), (1, .05)], spotted(), .015, 34, out=1.85, mirror=True, sink=.2, curl=.03); fin(m, .53, .61, 2.35, [(0, .06), (.3, .092), (.7, .075), (1, .03)], [(0, .04), (1, .05)], spotted(), .011, 24, 10, mirror=True)
        fin(m, .87, .925, PI, [(0, .03), (.3, .05), (.7, .034), (1, .01)], [(0, .035), (1, .045)], spotted(), .008, 22, 9); m.tail(.965, .1, [(0, .235), (.1, .24), (.2, .21), (.27, .16), (.45, .1), (.6, .085), (.78, .115), (.92, .13), (1, .1)], spotted(), thick=.012)
        disc(m, .092, .054, .0125, lambda d, p: mix(mix(flat('#b8a05e', p), hexc('#2a2119'), sstep(.75, .9, d)), hexc('#0b0a09'), 1 - sstep(.3, .4, np.abs(d))), .35)
    def dents(s, a, p): r = .75 - 1.1 * (s - .09); return .0135 * np.exp(-((a - r) / .16)**2) * sstep(.035, .07, s) * (1 - sstep(.125, .185, s)) - .006 * np.exp(-(a / .4)**2) * sstep(.04, .08, s) * (1 - sstep(.12, .19, s))
    return shark('galapagos-bullhead-shark', [(0, -.004), (.01, .022), (.035, .049), (.07, .07), (.11, .08), (.18, .083), (.32, .087), (.45, .077), (.62, .053), (.82, .031), (1, .024)], [(0, -.016), (.012, -.036), (.05, -.052), (.12, -.063), (.28, -.066), (.45, -.055), (.65, -.036), (.85, -.021), (1, -.018)],
                 [(0, .012), (.01, .034), (.035, .054), (.09, .071), (.18, .08), (.32, .073), (.5, .053), (.75, .027), (.92, .015), (1, .011)], coat, [(.17 + .017 * i, 1.15 + .04 * i, 2.05 - .06 * i) for i in range(5)], (.026, 8, .034), more, dents, rough=.65, bump=.8)


# --- rays --------------------------------------------------------------------------------------------
def ray(name, lead, trail, high, low, top, under, more, rise=.012, nx=125, nc=30, rough=.45, bump=.4, soft=.55):
    """A flat fish that is 1 wide. lead and trail: the front and back edges as tables of y over |x|. high(x, y) and low(x, y): how thick it is above and below its edge."""
    m = Model(); t = np.linspace(-1, 1, nx); x = .5 * (.55 * t + .45 * t**3); ax = np.abs(x); f = .5 - .5 * np.cos(np.linspace(0, PI, nc)); A, B = curve(lead, ax), curve(trail, ax); rows = []
    for side in (1, -1):
        for g in (f if side > 0 else f[::-1]): y = A * (1 - g) + B * g; e = max(math.sin(PI * g), 0)**soft; rows.append(np.stack([x, y, rise * (2 * ax)**2 + (e * (high(x, y) if side > 0 else -low(x, y)))], -1))
    def paint(p, u, v): return np.where((u < .5)[..., None], top(p, np.abs(p[..., 0])), under(p, np.abs(p[..., 0])))
    m.add(np.stack(rows, 0), paint, 1., lambda p, u, v: fbm(p, 70, 3, 3) * .4 + fbm(p, 14, 5, 2) * .3); more(m); return m.build(name, 'skin', 120, bump, rough=rough)


def belly(edge_colour, mouth_y, wide, gills, start):
    """The underside of a ray: a mouth with a flap in front of it, two nostrils, and five gill slits on each side."""
    def f(p, ax):
        y = p[..., 1]; c = flat('#efebe0', p) * (.93 + .1 * fbm(p, 7, 3))[..., None]; c = mix(c, hexc(edge_colour), sstep(start, .5, ax + (fbm(p, 8, 5) - .5) * .06) * .75); dark = np.exp(-((y - mouth_y - 1.2 * ax**2) / .0035)**2) * (1 - sstep(wide * .9, wide, ax))
        dark = np.maximum(dark, .7 * np.exp(-(((y - mouth_y - .035) / .008)**2 + ((ax - wide * .8) / .006)**2)))
        for k in range(5): dark = np.maximum(dark, .75 * np.exp(-((y - gills[1] + gills[2] * k + .3 * (ax - gills[0])) / .0032)**2) * sstep(gills[0] - .028, gills[0] - .018, ax + .006 * k) * (1 - sstep(gills[0] + .008, gills[0] + .018, ax + .006 * k)))
        return mix(c, hexc('#4b3b37'), np.clip(dark, 0, 1))
    return f


@life('golden-cownose-ray', 'x')
def _():
    # Rhinoptera steindachneri: golden brown, with a notch in its broad snout, eyes on the sides of its head, long pointed wings and a thin tail.
    LEAD = [(0, .262), (.018, .27), (.05, .287), (.078, .28), (.1, .252), (.114, .21), (.13, .176), (.2, .135), (.3, .062), (.4, -.028), (.47, -.105), (.5, -.15)]; TRAIL = [(0, -.32), (.05, -.312), (.09, -.268), (.15, -.215), (.24, -.17), (.34, -.148), (.43, -.148), (.48, -.156), (.5, -.158)]
    def high(x, y): a = np.abs(x); return .062 * np.exp(-(a / .1)**2.4) * curve([(-.33, .16), (-.2, .5), (0, 1), (.2, .92), (.29, .62)], y) + .022 * np.exp(-(a / .27)**2) + .0022
    def low(x, y): a = np.abs(x); return .034 * np.exp(-(a / .1)**2.4) * curve([(-.33, .2), (0, 1), (.2, 1), (.29, .7)], y) + .012 * np.exp(-(a / .27)**2) + .0018
    def top(p, ax):
        n = fbm(p, 6, 3) - .5; c = mix(flat('#b08a4c', p), hexc('#8c6a3a'), sstep(-.25, .25, n + .25 - ax * .6)); c = mix(c, hexc('#6b5231'), sstep(.3, .5, ax + n * .1) * .55); c = mix(c, hexc('#d0ab68'), np.exp(-((ax - .1) / .05)**2) * .3 * (p[..., 1] < .15)); streak = fbm(p * np.array([.25, 1, 1]) + ax[..., None] * .3, 34, 6)
        return mix(c, hexc('#4b3a26'), np.exp(-(((ax - .108) / .02)**2 + ((p[..., 1] - .225) / .035)**2)) * .6) * (.86 + .28 * streak)[..., None]
    def more(m):
        skin_ = plain('#6d5433', '#4b3a26', 40)
        m.tube([(0, -.285, .012), (0, -.36, .01), (0, -.55, .004), (0, -.82, -.006), (0, -1.12, -.02)], [(0, .016), (.12, .0085), (.4, .005), (1, .0011)], skin_, nu=12, nv=44, share=.07)
        m.foil(lambda a: np.array([0, -.288 - .055 * a, .017 - .004 * a]), [0, 0, 1.], [(0, .012), (.35, .036), (.7, .028), (1, .008)], [(0, .012), (1, .03)], plain('#7d6239', '#5c472a'), .005, 20, 8, .03); m.tube([(0, -.345, .014), (0, -.4, .018), (0, -.455, .019)], [(0, .0045), (.6, .0033), (1, .0005)], plain('#e0d4b6', '#b7a67f'), nu=8, nv=12, share=.012)
        for sg in (1, -1):
            m.ball((sg * .1105, .224, .012), (.0095, .0165, .0165), lambda p, a, b: mix(mix(flat('#cdb26e', p), hexc('#2c2418'), sstep(.0125, .0145, np.hypot(p[..., 1] - .224, p[..., 2] - .012))), hexc('#0a0a0b'), 1 - sstep(.0075, .009, np.hypot(p[..., 1] - .224, p[..., 2] - .012))), nu=22, nv=16, share=.03)
            m.foil(lambda a, sg=sg: np.array([sg * (.03 + .05 * a), -.295 + .03 * a, .004]), [sg * .35, -1, -.05], [(0, .05), (.5, .062), (1, .03)], [(0, 0), (1, 0)], plain('#8c6a3a', '#6b5231'), .006, 16, 8, .03)
            m.ball((sg * .098, .172, .034), (.006, .013, .005), plain('#1c1610'), nu=14, nv=10, share=.01)
    return ray('golden-cownose-ray', LEAD, TRAIL, high, low, top, belly('#8f7a58', .165, .058, (.085, .095, .026), .3), more, .02)


@life('diamond-stingray', 'x')
def _():
    # Hypanus dipterurus: a diamond with rounded corners, raised eyes in front of large breathing holes, a row of small thorns
    # along its back, and a whip of a tail with a spine and a fold of skin above and below.
    LEAD = [(0, .415), (.04, .405), (.12, .362), (.22, .285), (.32, .19), (.41, .092), (.46, .032), (.485, -.006), (.5, -.05)]; TRAIL = [(0, -.415), (.06, -.41), (.13, -.385), (.22, -.325), (.33, -.235), (.42, -.15), (.47, -.098), (.49, -.075), (.5, -.055)]
    def high(x, y):
        a = np.abs(x); spine = curve([(-.42, .3), (-.25, .6), (0, .95), (.13, 1), (.25, .72), (.42, .3)], y); bump = .021 * np.exp(-(((a - .062) / .018)**2 + ((y - .172) / .026)**2)); hole = -.016 * np.exp(-(((a - .074) / .016)**2 + ((y - .125) / .022)**2)); return .07 * np.exp(-(a / .135)**2) * spine + .024 * np.exp(-(a / .3)**2) + .0035 + bump + hole
    def low(x, y): a = np.abs(x); return .02 * np.exp(-(a / .2)**2) + .0025
    THORN = [(.0, y, .0052) for y in np.linspace(.09, -.37, 22)] + [(sg * .085, y, .0034) for sg in (1, -1) for y in (.0, -.025, -.05, -.075)]
    def top(p, ax):
        y = p[..., 1]; n = fbm(p, 7, 3) - .5; c = mix(flat('#6b5a44', p), hexc('#4a3e30'), sstep(-.2, .25, n)); c = mix(c, hexc('#8a7f6d'), sstep(.55, .75, fbm(p, 16, 11)) * .45); c = mix(c, hexc('#7d7362'), sstep(.38, .5, ax + n * .08) * .4); c = mix(c, hexc('#857a68'), np.exp(-((ax - .015) / .02)**2) * .25)
        hole = np.exp(-(((ax - .076) / .012)**2 + ((y - .124) / .018)**2)**1.5); return mix(c, hexc('#0d0b0a'), hole * .95) * (.8 + .4 * fbm(p, 70, 6))[..., None]
    def more(m):
        dark = plain('#4b4238', '#332c25', 40); path = [(0, -.36, .02), (0, -.46, .016), (0, -.7, .008), (0, -1.05, 0), (0, -1.45, -.008)]; m.tube(path, [(0, .03), (.09, .02), (.3, .0105), (.6, .005), (1, .0012)], dark, nu=14, nv=60, share=.1)
        m.foil(lambda a: np.array([0, -.76 - .34 * a, .013 - .006 * a]), [0, 0, 1.], [(0, .001), (.35, .014), (.65, .022), (.85, .017), (1, .001)], [(0, 0), (1, .02)], plain('#2c2621', '#1d1916'), .003, 26, 6, .03); m.foil(lambda a: np.array([0, -.7 - .5 * a, .003 - .006 * a]), [0, 0, -1.], [(0, .001), (.3, .018), (.65, .024), (.9, .012), (1, .001)], [(0, 0), (1, .02)], plain('#2c2621', '#1d1916'), .003, 26, 6, .03)
        m.tube([(0, -.62, .018), (0, -.7, .026), (0, -.79, .024)], [(0, .006), (.5, .0048), (1, .0005)], plain('#d8cbb0', '#a8997b'), nu=8, nv=14, share=.012)
        for x, y, h in THORN: z = float(high(np.array(x), np.array(y))) * .985 + .0; m.tube([(x, y, z - .004), (x, y - .003, z + h * .6), (x, y - .009, z + h * 1.4)], [(0, h * .75), (.5, h * .45), (1, .0004)], plain('#a59a84', '#7d7362'), nu=6, nv=5, share=.002)
        for sg in (1, -1):
            c = np.array([sg * .068, .176, float(high(np.array(.066), np.array(.176))) - .006]); m.ball(c, (.011, .0135, .0105), lambda p, a, b, c=c: mix(mix(flat('#8d7c52', p), hexc('#2e2720'), sstep(.004, .0065, np.abs(p[..., 2] - c[2] - .001))), hexc('#090909'), 1 - sstep(.0032, .0042, np.hypot((p[..., 1] - c[1]) * .7, p[..., 2] - c[2] - .001))), nu=22, nv=16, share=.02)
            m.foil(lambda a, sg=sg: np.array([sg * (.03 + .06 * a), -.385 + .02 * a, .004]), [sg * .3, -1, -.05], [(0, .06), (.5, .08), (1, .04)], [(0, 0), (1, 0)], dark, .008, 16, 8, .03)
    return ray('diamond-stingray', LEAD, TRAIL, high, low, top, belly('#8b7f6c', .2, .045, (.1, .1, .034), .36), more, .0, soft=.7, bump=.7, rough=.6)


# --- starfish, crab and lobster ----------------------------------------------------------------------
@life('chocolate-chip-star', 'max')
def _():
    # Nidorellia armata: a thick, domed star with five short, broad arms, cream between lines of dark, horn-like spines, and a red-brown rim.
    m = Model(); n, k = 221, 22; g = np.random.default_rng(4); tip = lambda th: np.abs(((th * 5 / (2 * PI)) % 1) - .5) * 2
    R = lambda th: .272 + .238 * np.asarray(tip(th))**1.9 - .035 * sstep(.86, 1, tip(th))
    def dome(x, y):
        th = np.arctan2(x, y); r = np.hypot(x, y); f = np.clip(r / R(th), 0, 1); mid = np.abs(((th * 5 / (2 * PI) + .5) % 1) - .5) * 2 * PI / 5 * r; return (.148 * (1 - f**2.4)**.62 * (1 - .32 * f) + .016 * np.exp(-(mid / .03)**2) * (1 - f**6) + .024)
    rows = []; th = np.linspace(0, 2 * PI, n)
    for t in np.linspace(0, 2, 2 * k): up = t <= 1; f = math.sin((t if up else 2 - t) * PI / 2); x, y = np.sin(th) * R(th) * f, np.cos(th) * R(th) * f; rows.append(np.stack([x, y, dome(x, y) if up else 0 * x - .0 + .024 * f**8], -1))
    spines = [(0, 0, .03)]
    for a in range(5):
        q = a * 2 * PI / 5; e, w = np.array([math.sin(q), math.cos(q)]), np.array([math.cos(q), -math.sin(q)])
        for r in np.arange(.07, .47, .036): c = e * r + w * g.uniform(-.004, .004); spines.append((*c, .042 - .02 * r + g.uniform(-.006, .006)))
        for sg in (1, -1):
            for r in np.arange(.11, .4, .058): c = e * r + w * sg * (.062 + .012 * math.sin(r * 30)); spines.append((*c, .03 + g.uniform(-.006, .01)))
        h = q + PI / 5; e2 = np.array([math.sin(h), math.cos(h)])
        for r in (.09, .16, .215): spines.append((*(e2 * r), .027 + g.uniform(-.005, .008)))
    rim = np.linspace(0, 2 * PI, 86)[:-1]; edge_ = [(math.sin(q) * float(R(q)) * .955, math.cos(q) * float(R(q)) * .955, .036 + g.uniform(-.008, .012), q) for q in rim]; P2 = np.array([s[:2] for s in spines])
    def paint(p, u, v):
        x, y = p[..., 0], p[..., 1]; th = np.arctan2(x, y); r = np.hypot(x, y); f = r / R(th); near = np.full(x.shape, 9.)
        for q in P2: near = np.minimum(near, np.hypot(x - q[0], y - q[1]))
        w = (fbm(p, 40, 3, 2) - .5) * .012; mid = np.abs(((th * 5 / (2 * PI) + .5) % 1) - .5) * 2 * PI / 5 * r; plates = cells(p, 26, 5); c = mix(flat('#eadfb4', p), hexc('#d2bd86'), sstep(.42, .75, plates)); c = c * (.9 + .16 * fbm(p, 60, 4, 2))[..., None]; c = mix(c, hexc('#7d3a22'), sstep(.8, .95, f + w * 4)); c = mix(c, hexc('#2a1712'), sstep(.93, .99, f + w * 3))
        c = mix(c, hexc('#1f1411'), np.maximum(1 - sstep(.0125, .0175, near + w), (1 - sstep(.006, .0105, mid + w)) * sstep(.05, .08, r))); return np.where((u > .5)[..., None], mix(flat('#b98d5d', p), hexc('#7d3a22'), sstep(.75, 1, f)), c)
    m.add(np.stack(rows, 0), paint, 1., lambda p, u, v: np.minimum(cells(p, 26, 5), .7) * -.5 + (1 - np.minimum(cells(p, 90, 6), .6)) * .5); horn = plain('#1d1210', '#3a221a', 60)
    for x, y, h in spines: z = float(dome(np.array(x), np.array(y))); o = np.array([x, y, 0]) * .25; m.tube([(x, y, z - .012), np.array([x, y, z + h * .5]) + o * h * 1.5, np.array([x, y, z + h]) + o * h * 4], [(0, h * .42), (.45, h * .26), (1, .0008)], horn, nu=7, nv=6, share=.002)
    for x, y, h, q in edge_: d = np.array([math.sin(q), math.cos(q), .75 if int(q * 13) % 2 else .25]); d /= np.linalg.norm(d); c = np.array([x, y, .036]); m.tube([c - d * .01, c + d * h * .5, c + d * h], [(0, h * .4), (.5, h * .25), (1, .0008)], horn, nu=6, nv=5, share=.002)
    return m.build('chocolate-chip-star', 'warts', 110, .9, rough=.6)


STANCE = [math.cos(k * PI / 7) for k in range(8)] + [-1 + 2 * sstep(0, 1, (k + 1) / 5) for k in range(4)]  # back slowly on the ground, then forward quickly
LIFT = [0] * 8 + [.6, 1, .9, .35]


def walking(b, name, points, radii, paint, phase, swing=.24, lift=.3, flat_=.6, nu=10, nv=12, knee=1, tip='#2a1a12', share=.02):
    """A jointed leg of hard pieces, from the body to its tip. It swings at the first point, and lifts at points[knee]."""
    q = [np.array(p, float) for p in points]; d = q[knee] - q[0]; d[2] = 0; d /= np.linalg.norm(d); sg = 1 if d[0] > 0 else -1; m = b.hard
    b.joint(name, q[0], (0, 0, 1), phase=phase, keys=[float(v) * swing * sg for v in STANCE]); b.joint(name + 'k', q[knee], np.cross(d, [0, 0, 1.]), name, phase=phase, keys=[float(v) * lift for v in LIFT])
    for i in range(len(q) - 1):
        a, e = q[i], q[i + 1]; r0, r1 = radii[i]; last = i == len(q) - 2; w = (e - a) / np.linalg.norm(e - a); m.tube([a - w * r0 * .5, a + (e - a) * .3 + np.array([0, 0, r0 * .15]), a + (e - a) * .75, e + w * r1 * (.4 if not last else 0)], [(0, r0 * .62), (.12, r0), (.45, r0 * 1.12), (.85, r1), (1, .0012 if last else r1 * .7)], paint(i), nu=nu, nv=nv, share=share, flat=flat_ if not last else .8); moves(m, 1, b.joints, name if i < knee else name + 'k')


@life('sally-lightfoot-crab', 'x')
def _():
    # Grapsus grapsus: a flat, round, red-orange shell with fine pale lines across it, a pale blue face and belly, broad flat red legs with
    # yellow tips, small blunt claws, and eyes at the front corners.
    b = Body(); m = b.hard; n, k = 73, 34; a = np.linspace(0, 2 * PI, n); t = np.linspace(.001, PI - .001, k); front = sstep(.55, .95, np.cos(a)); rx = .182 * (1 - .1 * front) * (np.abs(np.sin(a))**.88 * np.sign(np.sin(a))); ry = .165 * (np.abs(np.cos(a))**.92 * np.sign(np.cos(a))) * np.where(np.cos(a) > 0, .93, 1.04)
    prof = np.sin(t)**.62; z = np.where(np.cos(t) > 0, .046 * np.abs(np.cos(t))**.8, -.06 * np.abs(np.cos(t))**.75); P = np.stack([rx[:, None] * prof * np.where(np.cos(t) > 0, 1, .55 + .45 * np.sin(t)**.7), ry[:, None] * prof * np.where(np.cos(t) > 0, 1, .62 + .38 * np.sin(t)**.7), np.broadcast_to(z, (n, k))], -1)
    P[..., 2] -= .02 * sstep(.09, .16, P[..., 1]) * (P[..., 2] > 0)
    def shell(p, u, v):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = fbm(p, 9, 3) - .5; c = mix(flat('#cf3515', p), hexc('#ee8a24'), sstep(-.15, .3, w + .9 * y)); c = mix(c, hexc('#8f1c0e'), sstep(.5, .7, fbm(p, 15, 8)) * .5 + sstep(.1, .16, np.abs(x)) * .35); line = np.abs(np.sin((y + .5 * x**2 + w * .03) * 150)); c = mix(c, hexc('#f7d88a'), (1 - sstep(.0, .4, line)) * sstep(.035, .1, np.abs(x)) * .75)
        c = mix(c, hexc('#f2dc9a'), (1 - sstep(.2, .34, cells(p, 42, 4))) * .45); low = 1 - sstep(-.016, .002, z + w * .01); blue = mix(flat('#a9c8dc', p), hexc('#e6ecea'), sstep(.4, .65, fbm(p, 14, 5))); blue = mix(blue, hexc('#c9622e'), np.exp(-((z + .03 + .1 * np.abs(x)) / .0035)**2) * .5); c = mix(c, blue, low); face = sstep(.115, .135, y) * (z > -.02); c = mix(c, hexc('#f0b233'), face * .7)
        return mix(c, hexc('#54707f'), low * (np.abs(x) < .03) * (np.abs(np.abs(x) - .014) < .0016) * (y > .05) * .8)
    m.add(P, shell, 1., lambda p, u, v: np.abs(np.sin((p[..., 1] + .5 * p[..., 0]**2) * 150))**.5 * .4 + fbm(p, 30, 3) * .5, True)
    red = lambda tip=0.: (lambda p, s, u: mix(mix(mix(flat('#cf2a14', p), hexc('#8f130c'), sstep(.4, .7, fbm(p, 16, 4)) * .8), hexc('#f28a3a'), (1 - sstep(.16, .3, cells(p, 48, 7))) * .55), hexc('#f0b030'), sstep(tip, tip + .5, s) if tip else 0 * s) * (.9 + .2 * fbm(p, 50, 2, 2))[..., None])
    low = lambda i: (lambda p, s, u, f=red((0, 0, .35, .02)[i]): mix(f(p, s, u), hexc('#a9c8dc'), (1 - sstep(.0, .22, s)) * (i == 0) * .8))
    for sg in (1, -1):
        for i in range(4):
            turn = (.55, .06, -.42, -.88)[i]; long = (.92, 1.08, 1.06, .9)[i]; d = np.array([sg * math.cos(turn), math.sin(turn), 0]); r = np.array([sg * .125, .08 - .056 * i, -.024]); q = [r, r + d * .185 * long + [0, 0, .062], r + d * .25 * long + [0, 0, .045], r + d * .335 * long + [0, -.008, -.045], r + d * .385 * long + [0, -.014, -.118]]
            walking(b, f'{sg}{i}', q, [(.027, .031), (.023, .0205), (.0215, .0155), (.0125, .004)], low, (0 if (i + (sg > 0)) % 2 else PI) + i * .35, flat_=.46, nu=11, nv=13)
        # The claws are small, and hang in front of its face.
        c = f'claw{sg}'; q = np.array([sg * .085, .115, -.035]); b.joint(c, q, (1, 0, 0), amp=.12, phase=sg * 1.2); count = len(m.parts); w1, w2 = q + [sg * .055, .035, .004], q + [sg * .04, .075, -.03]
        m.tube([q - [0, .03, 0], (q + w1) / 2 + [0, 0, .008], w1], [(0, .016), (.5, .021), (1, .019)], low(0), nu=12, nv=12, share=.02); white = lambda p, s, u: mix(red()(p, s, u), hexc('#f1e9df'), (1 - sstep(.15, .5, s)) * .85); m.tube([w1 - [0, .008, -.004], (w1 + w2) / 2 + [sg * .008, 0, 0], w2], [(0, .014), (.5, .019), (1, .017)], white, nu=12, nv=10, share=.02)
        h = w2 + [-sg * .022, .012, -.038]; m.tube([w2 + [0, -.004, .008], (w2 + h) / 2, h], [(0, .018), (.5, .033), (1, .026)], red(), nu=14, nv=12, share=.03, flat=.8)
        for o, r in ((np.array([sg * .015, .004, 0]), .0135), (np.array([-sg * .015, .003, .004]), .0155)): m.tube([h + o * .6 + [0, 0, .008], h + o * 1.15 + [-sg * .004, .004, -.018], h + o * .35 + [-sg * .012, .006, -.036]], [(0, r), (.6, r * .85), (1, r * .35)], lambda p, s, u: mix(red()(p, s, u), hexc('#f4e2cf'), sstep(.75, 1, s)), nu=10, nv=9, share=.012)
        moves(m, len(m.parts) - count, b.joints, c); e = np.array([sg * .098, .124, .016]); m.tube([e - [sg * .02, .016, .01], e], [(0, .012), (1, .0125)], plain('#c4527c', '#8f2b4a'), nu=10, nv=6, share=.008); m.ball(e + [sg * .003, .004, .004], (.0135, .012, .0165), plain('#5d1c33', '#2a0d18', 50), nu=16, nv=12, share=.012)
        m.tube([(sg * .035, .14, -.006), (sg * .042, .165, .004), (sg * .047, .182, .004)], [(0, .004), (1, .0008)], plain('#e08a3a'), nu=6, nv=8, share=.004); m.ball((sg * .02, .128, -.032), (.018, .018, .024), plain('#bcd4e2', '#8aa9bd', 30), nu=14, nv=10, share=.02)
    return b.build('sally-lightfoot-crab', lambda p, n: flat('#c23a1c', p), rough=.35)


@life('galapagos-slipper-lobster')
def _():
    # Scyllarides astori: a blocky, flat-topped lobster without claws. Its antennae are broad plates like shovels with violet edges,
    # its shell is ochre with a net of maroon, and its short legs are hidden below.
    b = Body(); m = b.hard; W = [(0, .12), (.03, .15), (.08, .166), (.25, .184), (.44, .186), (.5, .176), (.62, .176), (.78, .164), (.9, .145), (1, .118)]; top = [(0, .026), (.03, .06), (.09, .083), (.25, .112), (.42, .118), (.52, .114), (.7, .096), (.86, .056), (1, .006)]; low = [(0, -.03), (.1, -.05), (.4, -.06), (.6, -.048), (.85, -.036), (1, -.022)]; H, C = between(top, low)
    SEG = [.47, .56, .65, .74, .83, .915]
    def net(p, dark=.5): w = fbm(p, 6, 3); c = mix(flat('#cfa24e', p), hexc('#b57a40'), sstep(.4, .65, w)); d = cells(p, 78, 5); c = mix(c, hexc('#7a2a30'), sstep(.46, .66, d) * .85); return mix(c, hexc('#5a1b26'), sstep(.53, .66, fbm(p, 8, 17)) * dark)
    def shell(p, s, u):
        a = np.minimum(u, 2 * PI - u); c = net(p); 
        for g in SEG: c = mix(c, hexc('#2f1016'), np.exp(-((s - g + .012 * np.cos(a)) / .0045)**2) * .8 * (a < 1.9)); c = mix(c, hexc('#d9b25e'), np.exp(-((s - g - .02 + .012 * np.cos(a)) / .011)**2) * .28)
        c = mix(c, hexc('#8a4a2a'), np.exp(-((a - 1.35) / .09)**2) * .5 * (s < .47)); return mix(c, hexc('#b98a5a'), sstep(1.9, 2.3, a) * .8) * (.88 + .24 * fbm(p, 40, 2, 2))[..., None]
    m.body(W, H, C, shell, nu=NU, nv=NV, power=2.9, bump=lambda p, u, v: 1 - np.minimum(cells(p, 78, 5), .7) + fbm(p, 20, 3, 2) * .4)
    def steps(s, a, p):
        out = .006 * np.exp(-((a - .02) / .16)**2) * (s < .47); out = out - .005 * np.exp(-((s - .2 - .05 * np.cos(a)) / .008)**2) * (a < 1.3)
        for g in SEG: d = s - g + .012 * np.cos(a); out = out + (-.011 * np.exp(-(d / .005)**2) + .006 * np.exp(-((d - .025) / .018)**2)) * (a < 2.)
        return out + .012 * np.abs(np.sin((s - .47) / .09 * PI)) * (s > .47) * np.exp(-((a - 1.75) / .22)**2)
    shape(m, steps); violet = lambda p, a, e: mix(net(p, .3), hexc('#7a2f9c'), sstep(.8, .95, e))
    for sg in (1, -1):
        def plate(c, r, turn, lift, thick=.011):  # a flat plate with a round front edge
            th = np.linspace(0, 2 * PI, 41); f = np.linspace(.03, 1, 9); rows = []; ct, st = math.cos(turn), math.sin(turn); wav = 1 + .025 * np.abs(np.sin(th * 9))
            for q in (*f, *f[::-1]): up = len(rows) < 9; x, y = np.sin(th) * r[0] * q * wav, np.cos(th) * r[1] * q * wav; h = thick * (1 - q**3)**.6 * (1 if up else -.8); rows.append(np.stack([c[0] + sg * (x * ct + y * st), c[1] - x * st + y * ct, c[2] + h + lift * y - .12 * np.abs(x)], -1))
            m.add(np.stack(rows, 0), lambda p, u, v: violet(p, u, 1 - np.abs(1 - 2 * u)), .06, lambda p, u, v: 1 - np.minimum(cells(p, 78, 5), .7))
        plate((sg * .128, .49, .012), (.078, .07), .45, .06); plate((sg * .09, .585, .004), (.078, .084), .1, -.14); b.joint(f'plate{sg}', (sg * .07, .47, .01), (1, 0, 0), amp=.07, phase=sg * .5); moves(m, 1, b.joints, f'plate{sg}')
        m.tube([(sg * .012, .485, .012), (sg * .02, .55, .04), (sg * .026, .6, .062)], [(0, .006), (.6, .0045), (1, .003)], plain('#8a3fae', '#5d2378'), nu=8, nv=12, share=.012); m.tube([(sg * .026, .6, .062), (sg * .036, .622, .08)], [(0, .003), (1, .0008)], plain('#8a3fae'), nu=6, nv=5, share=.004); eye(m, (sg * .125, .437, .062), .0125, (sg * .6, .55, .5), '#4b2a1c', pupil=.6, white='#6b4a2a')
        for i in range(5):
            y = .3 - .068 * i; r = np.array([sg * .115, y, -.035]); f = (.35, .12, -.1, -.35, -.6)[i]; leg = lambda j: (lambda p, s, u: mix(mix(flat('#7a2a34', p), hexc('#b5763c'), sstep(.45, .65, fbm(p, 30, 4)) * .7), hexc('#d9a24a'), np.exp(-((s - .95) / .08)**2) * .6)); walking(b, f'{sg}{i}', [r, r + [sg * .085, .05 * f, .008], r + [sg * .118, .09 * f, -.035], r + [sg * .122, .12 * f, -.08]], [(.0145, .0135), (.0125, .0095), (.0085, .003)], leg, (0 if (i + (sg > 0)) % 2 else PI), swing=.2, lift=.28, flat_=.85, nu=9, nv=9)
    # The tail fan, spread and curved down.
    b.joint('fan', (0, -.46, .01), (1, 0, 0), amp=.06, bias=0, phase=1.); web_ = lambda p, a, e: mix(net(p, .3), hexc('#caa25a'), sstep(.55, .9, e) * .5) * (.75 + .3 * np.abs(np.sin(a * 9 * PI))**.5)[..., None]
    for x, turn, l, w in ((0, 0, .15, .06), (.07, .22, .145, .055), (.13, .5, .13, .055), (-.07, -.22, .145, .055), (-.13, -.5, .13, .055)):
        d = np.array([math.sin(turn), -math.cos(turn), -.22]); side = np.array([math.cos(turn), math.sin(turn), 0]); m.foil(lambda a, x=x, side=side, w=w: np.array([x * .75, -.475, -.004 - abs(x) * .08]) + side * (a - .5) * w * 1.6, d, [(0, l * .72), (.2, l * .95), (.5, l), (.8, l * .95), (1, l * .72)], [(0, 0), (1, 0)], web_, .009, 18, 10, .04); moves(m, 1, b.joints, 'fan')
    return b.build('galapagos-slipper-lobster', lambda p, n: flat('#a8703c', p), rough=.6, faces=(20000, 5200, 1700), sizes=(2048, 768, 256))


# --- birds -------------------------------------------------------------------------------------------
class Winged(Body):
    """A bird. Everything further out than `out` moves by how far out it is, so that skin and feathers never part."""
    out, ramp = None, {}

    def owned(self, p):
        w = super().owned(p)
        for sg, r in self.ramp.items():
            m = p[:, 0] * sg > self.out
            if m.any(): w[m] = self.joints.weigh(np.abs(p[m, 0]), r)
        return w


def trunk(b, rows, tag='body'):
    """A body along the middle. rows: (y, height of its middle, half its width, half its height)."""
    k = np.linspace(0, 1, len(rows)); return b.loft([(0, y, z) for y, z, _, _ in rows], [(t, q[2]) for t, q in zip(k, rows)], [(t, q[3]) for t, q in zip(k, rows)], nu=44, nv=110, tag=tag)


def feather(m, a, b, wide, paint, n=(0, 0, 1), curve_=0., thick=.0016, nv=9, tip=.25, share=.01):
    """One flat feather from a to b, with a round tip and a shaft down its middle. paint(p, x, t, top): x runs from edge to edge (-1 to 1)."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.linspace(0, 1, nv) ** .85; n = np.array(n, float); side = np.cross(d, n); side /= np.linalg.norm(side); up = np.cross(side, d); up /= np.linalg.norm(up); w = wide * curve([(0, .35), (.2, .85), (.55, 1), (.82, .85), (.94, .55), (1, tip)], t)
    x = np.array([-1, -.4, 0, .4, 1, .4, 0, -.4, -1]); h = np.array([0, .7, 1, .7, 0, -.7, -1, -.7, 0]) * thick
    P = a + d * t[None, :, None] + side * (x[:, None] * w)[..., None] + up * (h[:, None] * (1 - .7 * t))[..., None] + up * (curve_ * np.sin(t * PI))[None, :, None]
    m.add(P, lambda p, u, v: paint(p, np.interp(u, np.linspace(0, 1, 9), x), v, u < .5), share, lambda p, u, v: np.abs(np.sin(v * 40 + np.abs(np.interp(u, np.linspace(0, 1, 9), x)) * 9)) * .3 + (np.abs(np.interp(u, np.linspace(0, 1, 9), x)) < .12) * .5)


def vane(dark, pale, under, under2, line='#d8ccb4', shine=None):
    """Colours of a feather: darker towards its tip, a pale edge, and its own underside."""
    def f(p, x, t, top):
        c = mix(flat(dark, p), hexc(pale), sstep(.75, 1., np.abs(x)) * .5 + .25 * (1 - t)); c = mix(c, hexc(line), (1 - sstep(.05, .13, np.abs(x))) * .4)
        if shine: c = mix(c, hexc(shine), sstep(.35, .7, fbm(p, 9, 3)) * .35)
        l = mix(flat(under, p), hexc(under2), sstep(.6, .95, t)); l = mix(l, hexc(line), (1 - sstep(.05, .13, np.abs(x))) * .4); return np.where(top[..., None], c, l) * (.9 + .2 * fbm(p, 40, 5, 2))[..., None]
    return f


def wing(b, sg, lead, chord, wrist, hand, over, below, quill, plume, secondaries=20, primaries=10, cover=.62, thick=.012, wide=1.):
    """A spread wing. lead: the front edge from the shoulder to the tip as (x, y, z). chord: how deep the wing is, over |x|. wrist: where the hand
    starts, in |x|. hand: how far out the hand reaches before only feathers are left. over, below: the colours of the small feathers (p, u, v)."""
    m = b.hard; L = np.array(lead, float); xs = L[:, 0]; at = lambda x: np.array([x, float(curve(list(zip(xs, L[:, 1])), np.array([x]))[0]), float(curve(list(zip(xs, L[:, 2])), np.array([x]))[0])]); deep = lambda x: float(curve(chord, np.array([x]))[0]); S = np.array([sg, 1, 1.]); x0, x1 = xs[0], xs[-1]
    # The flesh and the small feathers that cover it: one smooth surface with a thick front edge.
    U = np.linspace(0, 1, 46) ** .95 * (hand - x0) + x0; f = np.linspace(0, 1, 12) ** 1.4; rows = []
    for up in (1, -1):
        for v in (f if up > 0 else f[::-1]):
            q = np.array([at(x) + [0, -deep(x) * cover * v * min(1, (hand - x) / .1 + .25), 0] for x in U]); th = np.array([thick * (1 - .75 * (x - x0) / (hand - x0)) for x in U]) * (2.6 * math.sqrt(v) * (1 - v) + .06 * (1 - v)) + .0004; q[:, 2] += up * th + .01 * math.sin(v * PI); rows.append(q * S)
    m.add(np.stack(rows, 0), lambda p, u, v: np.where((u < .5)[..., None], over(p, v, np.minimum(u, 1 - u) * 2), below(p, v, np.minimum(u, 1 - u) * 2)), .3, lambda p, u, v: noise(p * np.array([1, .4, 1]), 150) * .4 + np.abs(np.sin(p[..., 1] * 130 + 3 * noise(p, 60))) * .5)
    for i in range(secondaries):  # from the elbow outwards, each lying over the next
        x = x0 + (wrist - x0) * (i + .5) / secondaries; a = at(x) - [0, deep(x) * .4, 0]; e = at(x + .012) - [0, deep(x), 0]; dz = .0022 * (i % 3) - .002; feather(m, (a + [0, 0, dz]) * S, (e + [0, 0, dz - .002]) * S, wide * (wrist - x0) / secondaries * 1.25, quill(i / 40), tip=.6)
    for i in range(primaries):
        k = i / (primaries - 1); x = wrist + (hand - wrist) * k * .97; a = at(x) - [0, deep(x) * .3 * (1 - k), 0]; X = wrist + (x1 - wrist) * (.09 + .91 * k ** .9); e = at(X) - [0, deep(X), 0]; dz = -.0016 * i + .006; feather(m, (a + [0, 0, dz]) * S, (e + [0, 0, dz * .4]) * S, wide * .025 * (1.05 - .3 * k), plume(k), nv=11, tip=.4)


def flaps(b, shoulder, wrist, amp=(.5, .35), soft=.09, bias=0.):
    for sg in (1, -1):
        b.joint(f'wing{sg}', (sg * shoulder[0], shoulder[1], shoulder[2]), (0, -sg, 0), amp=amp[0], bias=bias); b.joint(f'hand{sg}', (sg * wrist[0], wrist[1], wrist[2]), (0, -sg, 0), f'wing{sg}', amp=amp[1], phase=-.9); b.ramp = {**b.ramp, sg: [(shoulder[0] * .8, shoulder[0] + .05, f'wing{sg}'), (wrist[0] - soft, wrist[0] + soft, f'hand{sg}')]}
    b.out = shoulder[0] * .8


def bill(m, path, r, paint, flat_=1.1, nu=18, nv=40): m.tube(path, r, paint, nu=nu, nv=nv, share=.05, flat=flat_)


def down(p, n): return noise(p * np.array([1, .4, 1]), 130) * .35 + fbm(p, 30, 3, 2) * .3


@life('waved-albatross')
def _():
    # Phoebastria irrorata: a huge yellow bill with a hooked tip, a white head with a cream neck, brown wings that are long and very narrow,
    # fine wavy bars on its breast and flanks, and blue-grey feet that trail behind a short tail.
    b = Winged(); m = b.hard; trunk(b, [(.352, .012, .014, .014), (.33, .019, .0275, .029), (.3, .021, .033, .0355), (.26, .014, .0325, .034), (.21, .004, .036, .038), (.13, -.008, .054, .054), (.02, -.014, .068, .064), (-.1, -.012, .066, .06), (-.22, -.004, .05, .044), (-.32, .002, .033, .026), (-.4, .006, .018, .012)])
    LEAD = [(.045, .115, .012), (.2, .15, .03), (.42, .172, .042), (.62, .19, .045), (.8, .165, .04), (1., .095, .03), (1.2, -.01, .015), (1.34, -.115, .002)]; CH = [(.045, .27), (.12, .225), (.42, .205), (.62, .2), (.8, .175), (1., .135), (1.2, .07), (1.34, .003)]
    flaps(b, (.055, .08, .01), (.6, .12, .04), (.42, .3))
    for sg in (1, -1): b.loft([(sg * .03, .07, .0), (sg * .1, .1, .014), (sg * .25, .135, .03), (sg * .45, .155, .04), (sg * .62, .168, .043)], [(0, .05), (.25, .034), (.6, .02), (1, .014)], [(0, .03), (.25, .02), (.6, .013), (1, .009)], tag='arm')
    B, P2 = '#4c3d31', '#69584a'
    def over(p, u, v): c = mix(flat(B, p), hexc(P2), sstep(.35, .8, cells(p * np.array([1, .7, 1]), 34, 5)) * .6); return mix(c, hexc('#8a7766'), (1 - sstep(.0, .1, v)) * .4) * (.86 + .28 * fbm(p, 40, 3, 2))[..., None]
    def below(p, u, v): c = mix(flat('#d9d3c6', p), hexc('#a59a8b'), sstep(.4, .7, fbm(p, 12, 3)) * .5); return mix(c, hexc('#4f4137'), np.maximum(1 - sstep(.04, .13, v), sstep(.75, 1, u) * .7))
    for sg in (1, -1): wing(b, sg, LEAD, CH, .62, 1.02, over, below, lambda k: vane('#41342a', '#68573f', '#cfc8ba', '#54463b'), lambda k: vane('#2c231d', '#4a3d32', '#8f8577', '#3b302a'), secondaries=26, wide=1.15)
    for i in range(12): k = (i - 5.5) / 5.5; feather(m, (k * .014, -.36, .008 - .002 * abs(k)), (k * .055, -.5 + .018 * abs(k), .006 - .004 * abs(k)), .0135, vane('#4a3c31', '#7d6b59', '#c9bfae', '#6d5d4e'))
    def horn(p, s, a): z = p[..., 2]; y = p[..., 1]; c = mix(flat('#eec02a', p), hexc('#c98a1e'), sstep(.45, .75, fbm(p, 26, 3)) * .45); mid = curve([(.33, -.002), (.42, -.006), (.5, -.022)], y); c = mix(c, hexc('#6b4a14'), np.exp(-((z - mid) / .0016)**2) * .75); c = mix(c, hexc('#9d7420'), np.exp(-((z - mid - .013) / .0013)**2) * .5 * (y < .45)); return mix(c, hexc('#a8a06a'), sstep(.94, 1, s) * .6)
    bill(m, [(0, .335, .008), (0, .38, .004), (0, .43, -.001), (0, .47, -.003), (0, .492, -.009), (0, .5, -.021)], [(0, .0205), (.3, .0165), (.65, .0125), (.85, .0125), (.95, .008), (1, .002)], horn, 1.3)
    for sg in (1, -1):
        eye(m, (sg * .0265, .324, .03), .0082, (sg * .9, .25, .1), '#2a1c14', pupil=.6, white='#120e0c')
        b.loft([(sg * .03, -.24, -.045), (sg * .034, -.33, -.035), (sg * .034, -.42, -.018)], [(0, .012), (1, .0075)], tag='leg')
        for j, o in enumerate((-.02, 0, .02)): m.tube([(sg * .034, -.41, -.018), (sg * .034 + o * .6, -.47, -.016), (sg * .034 + o, -.545 + abs(o) * .6, -.015)], [(0, .006), (1, .0022)], plain('#a9b6bd', '#7f8d95'), nu=7, nv=8, share=.006)
        for o in (-1, 1): m.foil(lambda a, o=o: np.array([sg * .034 + o * .001 + o * .013 * a, -.44 - .003 * a, -.017]), [o * .1, -1, 0], [(0, .098), (.5, .078), (1, .076)], [(0, 0), (1, 0)], plain('#a9b6bd', '#8b98a0'), .0012, 8, 5, .008)
    def paint(p, n):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = fbm(p, 9, 3) - .5; c = flat('#f5f2ea', p) * (.96 + .06 * fbm(p, 60, 2, 2))[..., None]; c = mix(c, hexc('#ecd592'), sstep(.275, .235, y + w * .03) * sstep(-.02, .03, z + .02) * .75 + np.exp(-((y - .235) / .035)**2) * .3)
        body = sstep(.2, .13, y + w * .05); bars = np.abs(np.sin((y + .008 * np.sin(np.arctan2(x, z) * 9 + w * 8) + .3 * z) * 420)); grey = mix(flat('#e7e0d3', p), hexc('#7b6d60'), .3 + .5 * (1 - sstep(.25, .75, bars))); c = mix(c, grey, body); c = mix(c, over(p, 0 * y, .5 + 0 * y), sstep(-.1, .45, n[..., 2] + w * .5) * sstep(.16, .08, y + w * .04))
        d, _ = b.near(p, 'leg'); c = mix(c, hexc('#a9b6bd'), (1 - sstep(1.1, 1.5, d)) * (y < -.27)); face = np.exp(-(((y - .322) / .014)**2 + ((np.abs(x) - .029) / .012)**2 + ((z - .036) / .009)**2)); return mix(c, hexc('#8f8a80'), face * .45)
    return b.build('waved-albatross', paint, voxel=.0045, soft=2, relief=down, bump=.45, rough=.65, faces=(18000, 4800, 1150), sizes=(2048, 768, 256))


@life('magnificent-frigatebird')
def _():
    # Fregata magnificens, the male: black with a purple gloss, a long grey bill with a hook, a red throat pouch, wings that are bent at the
    # wrist and swept back to thin points, and a tail with a deep fork.
    b = Winged(); m = b.hard; trunk(b, [(.418, .022, .0105, .011), (.4, .026, .019, .021), (.375, .0275, .0235, .0255), (.34, .022, .022, .0235), (.3, .012, .0235, .026), (.24, .001, .034, .037), (.15, -.005, .045, .045), (.04, -.003, .041, .037), (-.06, .003, .028, .022), (-.16, .008, .012, .008)])
    b.loft([(0, .4, .008), (0, .372, -.006), (0, .335, -.022), (0, .29, -.026), (0, .25, -.022)], [(0, .008), (.3, .021), (.6, .029), (.85, .02), (1, .008)], [(0, .008), (.3, .019), (.6, .029), (.85, .021), (1, .008)], tag='pouch')
    LEAD = [(.035, .235, .008), (.13, .285, .035), (.27, .36, .058), (.4, .388, .064), (.52, .345, .06), (.72, .22, .044), (.94, .055, .022), (1.14, -.115, .0)]; CH = [(.035, .27), (.13, .25), (.27, .235), (.4, .235), (.52, .19), (.72, .13), (.94, .07), (1.14, .003)]
    flaps(b, (.045, .19, .008), (.38, .32, .06), (.48, .34), .08)
    for sg in (1, -1): b.loft([(sg * .022, .18, .0), (sg * .07, .22, .014), (sg * .16, .285, .038), (sg * .28, .345, .056), (sg * .39, .37, .062)], [(0, .036), (.25, .024), (.6, .016), (1, .012)], [(0, .024), (.25, .016), (.6, .011), (1, .008)], tag='arm')
    def over(p, u, v): c = mix(flat('#17161b', p), hexc('#2f2a2c'), sstep(.35, .8, cells(p * np.array([1, .7, 1]), 34, 5)) * .7); return mix(c, hexc('#4a3f39'), np.exp(-((v - .45) / .13)**2) * (u < .55) * .35) * (.85 + .3 * fbm(p, 40, 3, 2))[..., None]
    def below(p, u, v): return mix(flat('#1d1a1b', p), hexc('#383130'), sstep(.4, .75, fbm(p, 22, 3)) * .6)
    for sg in (1, -1): wing(b, sg, LEAD, CH, .42, .84, over, below, lambda k: vane('#19181d', '#312c2e', '#2b2627', '#1b1819', '#5a514b', '#2a2548'), lambda k: vane('#121116', '#25222a', '#262223', '#171415', '#5a514b', '#241f3c'), secondaries=22, wide=1.2)
    # Twelve tail feathers: the outer ones are by far the longest.
    for i in range(12): k = (i - 5.5) / 5.5; long = .13 + .245 * abs(k)**1.35; a = np.array([k * .01, -.125, .009 - .002 * abs(k) + .0012 * (i % 2)]); feather(m, a, a + [k * .075 + np.sign(k) * .012, -long, -.004], .0115, vane('#141318', '#26232b', '#231f20', '#161314', '#4a423d', '#241f3c'), tip=.12, nv=12)
    def horn(p, s, a): z = p[..., 2]; y = p[..., 1]; c = mix(flat('#8f9498', p), hexc('#5c6166'), sstep(.4, .7, fbm(p, 26, 3)) * .6); mid = curve([(.38, .016), (.45, .012), (.5, .008)], y); c = mix(c, hexc('#2a2c30'), np.exp(-((z - mid) / .0014)**2) * .75 * (y < .49)); return mix(c, hexc('#c9c5b8'), sstep(.88, 1, s) * .6)
    bill(m, [(0, .4, .019), (0, .435, .0165), (0, .47, .0145), (0, .492, .0135), (0, .5005, .006), (0, .497, -.004)], [(0, .0125), (.3, .0085), (.65, .0062), (.83, .0068), (.93, .0045), (1, .001)], horn, 1.15)
    for sg in (1, -1): eye(m, (sg * .0205, .386, .036), .0062, (sg * .9, .3, .1), '#2b1b13', pupil=.6, white='#0f0c0b'); m.tube([(sg * .018, -.03, -.03), (sg * .02, -.07, -.024), (sg * .02, -.1, -.018)], [(0, .006), (1, .003)], plain('#2a2523'), nu=7, nv=7, share=.006)
    def paint(p, n):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; c = over(p, 0 * y + .9, 0 * y); plume = noise(p * np.array([1.6, .22, 1]), 60, 4); gloss = sstep(-.1, .5, n[..., 2]) * sstep(.02, .14, y); c = mix(c, hexc('#3b2f63'), gloss * sstep(.45, .8, plume) * .75); c = mix(c, hexc('#1f4a45'), gloss * sstep(.5, .8, noise(p * np.array([1.6, .22, 1]), 60, 9)) * .4)
        d, t = b.near(p, 'pouch'); on = (1 - sstep(1.0, 1.12, d)) * sstep(.012, -.004, z - .02 * sstep(.36, .4, y)); red = mix(flat('#d3202a', p), hexc('#8f1119'), sstep(.45, .75, fbm(p * np.array([1, .5, 1]), 30, 3)) * .7); red = mix(red, hexc('#2a0a0c'), (1 - sstep(.1, .2, cells(p, 60, 8))) * sstep(-.02, .0, z) * .8); return mix(c, red, on)
    return b.build('magnificent-frigatebird', paint, voxel=.0036, soft=2, relief=down, bump=.45, rough=.42, faces=(18000, 4800, 1150), sizes=(2048, 768, 256))


@life('flightless-cormorant')
def _():
    # Nannopterum harrisi, swimming: a long, thick neck, a long hooked bill, turquoise eyes, wings about a third of the right size with ragged
    # feathers, a stiff tail, and strong legs far back with a web between all four toes, which it kicks with together.
    b = Body(); m = b.hard; trunk(b, [(.404, .03, .012, .013), (.385, .036, .02, .021), (.36, .038, .0245, .0255), (.33, .034, .022, .023), (.29, .024, .0205, .022), (.24, .012, .0225, .025), (.19, .002, .03, .034), (.12, -.007, .05, .054), (.03, -.013, .068, .068), (-.08, -.014, .074, .07), (-.18, -.008, .064, .056), (-.27, 0, .042, .034), (-.34, .006, .02, .013)])
    DARK, PALE = '#2b2521', '#6b5a4a'; ragged = vane('#28221e', '#574a3f', '#2f2823', '#1e1916', '#6d5f52')
    for i in range(14): k = (i - 6.5) / 6.5; feather(m, (k * .016, -.3, .012 - .004 * abs(k)), (k * .062, -.5 + .035 * abs(k)**1.5, -.004 - .006 * abs(k)), .0115, ragged, tip=.45)
    g = np.random.default_rng(6)
    for sg in (1, -1):
        s = f'{sg}'; sh = np.array([sg * .06, .06, .022]); el = np.array([sg * .092, -.03, .028]); wr = np.array([sg * .088, .035, .006]); b.joint('wing' + s, sh, (.2, 0, -sg), amp=.05, rest=0, bias=.03, phase=.6)
        b.loft([sh, (sh + el) / 2 + [sg * .008, 0, .004], el], [(0, .02), (1, .013)], [(0, .024), (1, .018)], move=[(-.2, .5, 'wing' + s)], tag='wing'); b.loft([el, (el + wr) / 2 + [sg * .006, 0, 0], wr], [(0, .012), (1, .009)], [(0, .018), (1, .012)], move=[(-2, -1, 'wing' + s)], tag='wing')
        for i in range(17):  # loose, uneven feathers that hang from the small wing
            k = i / 16; a = wr * (1 - k) + el * k + [sg * .006, .0, -.004 + .012 * k]; l = (.085 + .05 * math.sin(k * PI)) * g.uniform(.72, 1.12); d = np.array([sg * (.0 + .16 * g.uniform(-1, 1)), -1, -.35 + .5 * k + .22 * g.uniform(-1, 1)]); feather(m, a, a + d / np.linalg.norm(d) * l, .0092 * g.uniform(.8, 1.15), ragged, n=(sg, 0, .15), tip=.55); moves(m, 1, b.joints, 'wing' + s)
        for i in range(9): k = i / 8; a = sh * (1 - k) + el * k + [sg * .017, .02, .012]; feather(m, a, a + [sg * .006, -.055 * g.uniform(.8, 1.2), -.012], .0105, vane('#352d27', '#6d5d4f', '#2f2823', '#1e1916', '#7a6a5c'), n=(sg, 0, .4)); moves(m, 1, b.joints, 'wing' + s)
        # The leg: a feathered thigh, a long shank that points back, and the great webbed foot.
        hip = np.array([sg * .05, -.17, -.035]); knee = np.array([sg * .085, -.235, -.055]); heel = np.array([sg * .092, -.325, -.078]); b.joint('hip' + s, hip, (1, 0, 0), amp=.38, bias=-.12, rest=.1); b.joint('foot' + s, heel, (1, 0, 0), 'hip' + s, amp=.62, phase=-1., bias=.25, rest=-.3)
        b.loft([hip, (hip + knee) / 2 + [sg * .006, 0, 0], knee], [(0, .04), (.5, .032), (1, .017)], move=[(.1, .7, 'hip' + s)], tag='thigh'); b.loft([knee + [0, .02, .004], knee, heel], [(0, .014), (.4, .013), (.8, .0095), (1, .0105)], move=[(-2, -1, 'hip' + s)], tag='shank')
        toes = [heel + np.array([sg * x, y, z]) for x, y, z in ((-.056, -.06, -.064), (-.014, -.1, -.098), (.03, -.108, -.11), (.07, -.1, -.098))]; skin_ = plain('#1f1c1b', '#3a3431', 60, .7)
        for e in toes: m.tube([heel + [0, .004, .002], (heel + e) / 2 + [0, .006, .003], e], [(0, .0085), (.5, .0062), (1, .0032)], skin_, nu=9, nv=12, share=.008); moves(m, 1, b.joints, 'foot' + s); m.tube([e + [0, .003, .002], e + [0, -.006, -.006], e + [0, -.007, -.015]], [(0, .003), (1, .0005)], plain('#0e0c0b'), nu=6, nv=5, share=.003); moves(m, 1, b.joints, 'foot' + s)
        q = np.linspace(0, 1, 7); rows = [heel + ((toes[min(int(x), 2)] * (1 - x + min(int(x), 2)) + toes[min(int(x), 2) + 1] * (x - min(int(x), 2))) - heel) * (q * (.95 - .13 * math.sin((x % 1) * PI)))[:, None] for x in np.linspace(0, 3, 19)]; F = np.array(rows); nrm = np.array([0, .5, -.5]) * .0014
        m.add(np.concatenate([F + nrm, F[::-1] - nrm]), lambda p, u, v: mix(flat('#35302d', p), hexc('#574c46'), sstep(.4, .7, fbm(p, 40, 3)) * .7), .03); moves(m, 1, b.joints, 'foot' + s)
        eye(m, (sg * .0208, .374, .046), .0076, (sg * .9, .35, .15), '#25c3cf', pupil=.4, white='#1b2a33')
    def horn(p, s_, a): z = p[..., 2]; y = p[..., 1]; mid = curve([(.38, .027), (.435, .0235), (.476, .019)], y); c = mix(flat('#57504a', p), hexc('#b58d78'), sstep(.001, -.003, z - mid)); c = mix(c, hexc('#17110f'), np.exp(-((z - mid) / .0013)**2) * .8 * (y < .468)); c = mix(c, hexc('#8c8076'), sstep(.8, 1, s_) * .6); return c * (.85 + .3 * fbm(p, 50, 3, 2))[..., None]
    bill(m, [(0, .385, .03), (0, .418, .0265), (0, .446, .024), (0, .466, .0235), (0, .4755, .0165), (0, .4735, .006)], [(0, .0165), (.3, .0108), (.65, .0074), (.83, .0076), (.93, .0048), (1, .001)], horn, 1.15)
    def paint(p, n):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = fbm(p, 8, 3) - .5; c = mix(flat('#74624f', p), hexc(DARK), sstep(-.55, .5, n[..., 2] + w * .7)); fleck = noise(p * np.array([1, .4, 1]), 200, 5); c = mix(c, hexc('#a8947c'), sstep(.6, .95, fleck) * .28); c = mix(c, hexc('#17120f'), sstep(.6, .95, noise(p * np.array([1, .4, 1]), 180, 8)) * .35)
        d, _ = b.near(p, 'shank'); c = mix(c, hexc('#1f1c1b'), (1 - sstep(1.1, 1.5, d)) * (y < -.23)); bare = sstep(.375, .395, y - .25 * (z - .04)); return mix(c, hexc('#3d3630'), bare * .8)
    return b.build('flightless-cormorant', paint, voxel=.0034, soft=2, relief=lambda p, n: noise(p * np.array([1, .35, 1]), 170) * .45 + fbm(p, 30, 3, 2) * .3, bump=.6, rough=.6, faces=(18000, 4800, 1150), sizes=(2048, 768, 256))


@life('galapagos-fur-seal')
def _():
    # Arctocephalus galapagoensis: the smallest eared seal. A short, pointed snout like a bear's, large eyes, small rolled ears that point back,
    # a thick neck in dense fur, and long bare front flippers that it swims with.
    b = Body(); m = b.hard
    trunk(b, [(.496, .005, .013, .012), (.478, .008, .0225, .019), (.456, .012, .0275, .024), (.44, .02, .036, .033), (.42, .031, .049, .047), (.388, .037, .0565, .055), (.352, .033, .053, .053), (.312, .021, .0485, .052), (.255, .006, .06, .068), (.175, -.002, .081, .088), (.07, -.006, .094, .098), (-.06, -.006, .09, .09), (-.2, -.004, .068, .066), (-.31, -.006, .042, .038), (-.4, -.008, .02, .017)])
    for sg in (1, -1):
        s = f'{sg}'; b.ball((sg * .012, .473, .003), (.0155, .021, .0135), tag='muzzle'); root = np.array([sg * .066, .15, -.05]); d = np.array([sg * .8, -.52, -.3]); d /= np.linalg.norm(d); b.joint('arm' + s, root, (0, -sg, .15), amp=.52, bias=-.1, rest=-.42); b.joint('hand' + s, root + d * .13, (.45, -sg * .9, 0), 'arm' + s, amp=.4, phase=-1., rest=.3); ramp = [(.16, .36, 'arm' + s), (.45, .72, 'hand' + s)]
        b.loft([root - d * .05, root + d * .05, root + d * .13, root + d * .2 + [0, -.012, 0], root + d * .262 + [0, -.036, 0]], [(0, .034), (.25, .04), (.5, .043), (.78, .034), (.93, .02), (1, .009)], [(0, .032), (.25, .018), (.5, .0095), (.8, .006), (1, .0035)], move=ramp, up=(sg * .3, -.1, 1), tag='flipper', nu=30)
        h = np.array([sg * .02, -.385, -.008]); b.joint('hind' + s, h, (1, 0, 0), amp=.16, phase=-1.8, rest=.12); b.joint('toes' + s, h + [sg * .014, -.06, 0], (1, 0, 0), 'hind' + s, amp=.2, phase=-2.6)
        b.loft([h + [0, .04, 0], h, h + [sg * .014, -.05, -.002], h + [sg * .026, -.085, -.003]], [(0, .015), (.45, .0145), (1, .025)], [(0, .015), (.45, .011), (1, .0065)], move=[(.2, .45, 'hind' + s), (.6, .95, 'toes' + s)], tag='flipper')
        for i in range(5):  # five toes, with long flaps of skin at their ends
            a = (i - 2) / 2; c = h + [sg * (.023 + a * .012), -.07, -.002]; e = c + [sg * (.018 + a * .026), -.082 + .012 * a * a, -.004]; b.loft([c, (c + e) / 2, e], [(0, .0085), (.7, .0088), (1, .005)], [(0, .0062), (.7, .0045), (1, .0028)], move=[(-2, -1, 'toes' + s)], tag='flipper', nu=14, nv=22)
        b.loft([(sg * .047, .39, .05), (sg * .062, .374, .05), (sg * .072, .346, .04)], [(0, .0085), (.45, .0095), (1, .004)], [(0, .0065), (.45, .0062), (1, .0035)], tag='ear', nu=12, nv=20); eye(m, (sg * .038, .4335, .037), .0145, (sg * .75, .62, .15), '#2a1a10', pupil=.62, white='#0f0b09')
        m.ball((sg * .0055, .5065, .0095), (.0024, .002, .0032), plain('#050404'), nu=10, nv=7, share=.005)
        g = np.random.default_rng(3)
        for i in range(16):
            c = np.array([sg * (.012 + .009 * (i % 4) / 3), .486 - .018 * (i % 4) / 3, .005 - .012 * (i // 4) / 3]); v = np.array([sg * .75, -.25 - .2 * (i % 4) / 3, -.45 - .3 * (i // 4) / 3]) * g.uniform(.85, 1.1); v /= np.linalg.norm(v); l = .05 * g.uniform(.6, 1.15); m.tube([c, c + v * l * .5, c + v * l + [0, -l * .25, 0]], [(0, .00085), (1, .0003)], plain('#d9cfba', '#8f8270'), nu=5, nv=9, share=.004)
    b.ball((0, .5, .0095), (.0098, .0072, .0072), tag='nose'); b.loft([(0, -.38, -.004), (0, -.42, -.008), (0, -.44, -.01)], [(0, .011), (1, .004)], tag='tail')
    def paint(p, n):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = fbm(p, 6, 3) - .5; c = mix(flat('#7a5a3e', p), hexc('#4d3f32'), sstep(-.5, .55, n[..., 2] + w * .8)); c = mix(c, hexc('#a08a70'), np.exp(-((y - .3) / .08)**2) * sstep(-.3, .5, n[..., 2]) * .5); c = mix(c, hexc('#8f5d38'), sstep(.0, -.3, y) * sstep(.2, -.6, n[..., 2]) * .45)
        hair = noise(p * np.array([1, .25, 1]), 230, 6); c = mix(c, hexc('#c9b596'), sstep(.55, .95, hair) * .25); c = mix(c, hexc('#33281f'), sstep(.55, .95, noise(p * np.array([1, .25, 1]), 210, 9)) * .3); c = mix(c, hexc('#a87c54'), sstep(.425, .462, y - .2 * (z - .02)) * .6)
        f, _ = b.near(p, 'flipper'); c = mix(c, hexc('#2f2724') * (.8 + .4 * fbm(p, 40)[..., None]), 1 - sstep(1.05, 1.75, f)); d, _ = b.near(p, 'nose'); c = mix(c, hexc('#14100f'), 1 - sstep(1.05, 1.3, d)); lip = np.exp(-((z + .0035 + .08 * (.5 - y)) / .0021)**2) * sstep(.436, .446, y); c = mix(c, hexc('#1d1411'), lip * .92)
        ring = np.exp(-(np.hypot((y - .432) / .019, (z - .037) / .017))**4) * sstep(.015, .025, np.abs(x)); return mix(c, hexc('#2a1f18'), ring * .3)
    return b.build('galapagos-fur-seal', paint, voxel=.0033, soft=2, relief=lambda p, n: noise(p * np.array([1, .22, 1]), 230) * .6 + noise(p * np.array([1, .3, 1]), 100, 4) * .35, bump=.8, rough=.6)


# --- landmarks ---------------------------------------------------------------------------------------
@life('sea-stack', 'z')
def _():
    # A column of layered volcanic tuff, like Kicker Rock: steep walls with fine level beds, blocks broken off along cracks, a notch cut by the
    # waves, seaweed below the water, and white droppings of seabirds on the ledges at the top. It stands with a third of it under water.
    m = Model(); nu, nv = 150, 128; th = np.linspace(0, 2 * PI, nu); T = np.linspace(0, 1, nv); WATER = .355; g = np.random.default_rng(12); ledge = np.cumsum(g.uniform(.4, 1.6, 40)); ledge /= ledge[-1]; step_ = g.uniform(-1, 1, 41); D = np.stack([np.sin(th), np.cos(th)], -1); rows = []
    # A lower shoulder of rock still leans on one side, and blocks have fallen from two others.
    side = np.maximum(0, D @ np.array([.75, .66]))**2.5; SHOULDER = lambda z: .085 * (1 - sstep(.5, .585, z))
    for t in T:
        z = min(1, t * 1.16); cap = max(0, (t - 1 / 1.16) / (1 - 1 / 1.16)); q = np.stack([D[:, 0] * .5, D[:, 1] * .5, np.full(nu, z * 1.3)], -1); big = fbm(q, 2.2, 5, 3) - .5; facet = np.minimum(cells(q * np.array([1, 1, .45]), 4.2, 8), .9); crack = np.exp(-((cells(q * np.array([1, 1, .12]), 5, 31) - .75) / .06)**2); layer = step_[np.searchsorted(ledge, z)]; fine = math.sin(z * 210) * .0016
        r = .142 + .13 * big - .06 * (facet - .45) + .0055 * layer + fine - .012 * crack - .03 * z + .075 * max(0, .3 - z) / .3 * (1 + 2.2 * big) - (.004 + .034 * fbm(q, 4, 77)) * math.exp(-((z - WATER) / .03)**2) + side * SHOULDER(z) - .05 * sstep(.62, .7, z) * np.maximum(0, D @ np.array([-.6, .8]))**2 - .035 * sstep(.45, .5, z) * np.maximum(0, D @ np.array([.95, -.3]))**3 + .02 * (fbm(q, 11, 9, 3) - .5); r = r * (1 - cap) ** .55 if cap < 1 else r * 0
        top = .055 * (fbm(np.stack([D[:, 0] * r, D[:, 1] * r, 0 * r], -1) + 3, 9, 4, 3) - .5) + .13 * D[:, 0] * r / .15 - .09 * D[:, 1] * r / .15; h = z * (.93 + top * sstep(.6, 1, z)) + .035 * cap * (1 + 6 * top); rows.append(np.stack([D[:, 0] * r * 1.18 + .03 * z * z - .012 * math.sin(z * 7), D[:, 1] * r * .92 + .02 * math.sin(z * 5), np.maximum(h, 0)], -1))
    P = np.stack(rows, 1); P[-1] = P[0]
    def paint(p, u, v):
        z = p[..., 2] / .96; w = fbm(p, 9, 3) - .5; bed = noise(np.stack([p[..., 0] * .5, p[..., 1] * .5, p[..., 2] * 9 + w * .25], -1), 9, 4); c = mix(flat('#4b3f35', p), hexc('#76614c'), sstep(.3, .75, bed)); c = mix(c, hexc('#3a2f29'), sstep(.62, .8, noise(np.stack([p[..., 0] * .3, p[..., 1] * .3, p[..., 2] * 22], -1), 9, 14)) * .7); c = mix(c, hexc('#a5673c'), sstep(.6, .8, fbm(p, 6, 21)) * .35); c = c * (.72 + .56 * fbm(p, 45, 3, 3))[..., None]
        c = mix(c, hexc('#e4ddd0'), sstep(.62, .82, fbm(p * np.array([1, 1, .3]), 17, 31) + .14 * sstep(.6, 1, z)) * sstep(.6, .85, z) * .7); c = mix(c, hexc('#6d6b3e'), sstep(.93, .99, z) * sstep(.4, .6, fbm(p, 20, 41)) * .5); damp = 1 - sstep(WATER + .02, WATER + .05, z + w * .03); c = mix(c, c * .5, damp)
        c = mix(c, hexc('#cfc9ba'), np.exp(-((z + w * .02 - WATER - .024) / .007)**2) * sstep(.4, .6, fbm(p, 60, 7)) * .8); low = 1 - sstep(WATER - .03, WATER - .005, z + w * .03); weed = mix(flat('#454a2a', p), hexc('#6b4a4a'), sstep(.4, .6, fbm(p, 14, 51))); weed = mix(weed, hexc('#5a4a3a'), sstep(.5, .7, fbm(p, 24, 61))); return mix(c, weed * (.6 + .8 * fbm(p, 60, 8, 2))[..., None], low * sstep(.35, .55, fbm(p, 10, 71)) * .85)
    m.add(P, paint, 1., lambda p, u, v: noise(np.stack([p[..., 0], p[..., 1], p[..., 2] * 5], -1), 40, 4) * .8 + fbm(p, 50, 3, 3) * .8, True); return m.build('sea-stack', 'crust', 60, 1.6, rough=.92)


@life('lava-tube', 'x')
def _():
    # The front of an old lava tube on the seabed: a low hill of basalt with a skin like coils of rope, a dark mouth that only goes in a short
    # way because the roof has fallen in behind it, broken slabs in front, and toes of lava on both sides.
    b = Body(); g = np.random.default_rng(9); swirl = lambda p: (p[..., 1] + .95 * (fbm(p * np.array([1, 1, .6]), 2.6, 77) - .5) + .5 * p[..., 0]**2) * 92; smooth = lambda p: sstep(.5, .62, fbm(p, 4.5, 91))
    def lump(path, wide, high, **k): b.loft(path, wide, high, **k); v = b.pieces[-1]['v']; v[:, 2] = np.maximum(v[:, 2], 0.)
    lump([(0, -.42, .0), (0, -.3, .02), (0, -.1, .03), (0, .1, .035), (0, .26, .03)], [(0, .16), (.2, .31), (.5, .37), (.8, .35), (1, .29)], [(0, .1), (.2, .28), (.5, .375), (.8, .365), (1, .33)], nu=48, tag='hill'); lump([(.05, -.52, 0), (.02, -.3, .0), (-.03, 0, .0), (.02, .3, 0)], [(0, .2), (.3, .44), (.6, .47), (1, .36)], [(0, .05), (.3, .15), (.6, .17), (1, .11)], nu=48, tag='apron')
    # The roof and walls of the mouth stand out in front of the hill.
    q = np.linspace(-1, 1, 9); lump([(.255 * math.sin(k * 1.62), .32 + .035 * (1 - abs(k)), .02 + .285 * math.cos(k * 1.5)) for k in q], [(0, .1), (.5, .075), (1, .1)], [(0, .12), (.5, .115), (1, .12)], up=(0, 1, 0), nu=32, nv=80, tag='roof')
    for sg in (1, -1):
        for y, l, r in ((-.2, .13, .1), (.02, .15, .12), (.2, .16, .1), (.34, .1, .075)): a = np.array([sg * .27, y, .02]); lump([a, a + [sg * l * .6, g.uniform(-.03, .05), .01], a + [sg * l, g.uniform(-.04, .09), 0]], [(0, r), (.6, r * .85), (1, r * .45)], [(0, r * 1.35), (.6, r * .95), (1, r * .4)], up=(0, 1, 0), nu=24, nv=30, tag='toe')
    # Ropes: folds of the skin that the flow pushed into curves, over the roof and down the sides.
    for i in range(13):
        y0 = .335 - .058 * i; wide = .24 + .05 * math.sin(i * 1.7); bow = .055 + .03 * math.sin(i * 2.3); xs = np.linspace(-wide, wide, 13) + .05 * math.sin(i * 1.3)
        def skin_z(x, y): h = float(curve([(-.42, .1), (-.3, .3), (-.1, .405), (.1, .4), (.3, .365)], np.array([y]))[0]); w = float(curve([(-.42, .16), (-.3, .3), (-.1, .37), (.1, .35), (.3, .3)], np.array([y]))[0]); return h * math.sqrt(max(0, 1 - (x / w)**2))
        b.loft([(x, y0 - bow * (x / wide)**2 * -1, skin_z(x, y0 + bow * (x / wide)**2) - .004) for x in xs], .0165 + .004 * math.sin(i * 3.1), .0145, nu=12, nv=60, tag='rope')
    for i in range(15):  # slabs of the fallen roof
        a = np.array([g.uniform(-.2, .2), g.uniform(.33, .5), .0]); s = g.uniform(.03, .062); t = g.uniform(0, PI); lump([a - [math.cos(t) * s, math.sin(t) * s, -.01], a + [0, 0, s * .45], a + [math.cos(t) * s, math.sin(t) * s, g.uniform(.0, .045)]], s * .75, s * .34, power=5, nu=20, nv=16, tag='slab')
    # An old flow is never even: the roof sags towards the back, the whole tube winds, and its sides are lumpy.
    for q in b.pieces:
        v = q['v']; a = v * np.array([1, 1, .3]); lumpy = fbm(a, 5, 41) - .5; v[:, 2] *= (.86 + .9 * lumpy) * (1 - .38 * sstep(.05, -.45, v[:, 1])) * (1 - .16 * sstep(-.1, .3, v[:, 0])); v[:, 0] += .075 * np.sin(v[:, 1] * 5 + .6) + .16 * (fbm(a, 4, 51) - .5); v[:, 1] += .16 * (fbm(a, 4, 61) - .5)
    def paint(p, n):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = fbm(p, 8, 3) - .5; c = mix(flat('#4a4541', p), hexc('#2a2726'), sstep(.35, .65, fbm(p, 11, 5))); c = mix(c, hexc('#6b4a3a'), sstep(.56, .76, fbm(p, 6, 15)) * .45); fold = np.abs(np.sin(swirl(p))) * (1 - .8 * smooth(p)) + .5 * smooth(p); crack = 1 - sstep(.0, .07, np.abs(fbm(p, 7, 13) - .5)); c = c * (.66 + .42 * fold**.7 - .3 * crack * smooth(p))[..., None]; c = mix(c, hexc('#8a6a78'), sstep(.55, .72, fbm(p, 15, 25)) * sstep(.0, .6, n[..., 2]) * .5); c = mix(c, hexc('#5f6a3c'), sstep(.56, .75, fbm(p, 12, 35)) * sstep(.1, .7, n[..., 2]) * .5)
        xx = x - .075 * np.sin(y * 5 + .6); cave = (1 - sstep(.8, 1., np.hypot(xx / .215, z / .25))) * sstep(.2, .24, y) * (1 - (1 - sstep(.05, .08, z)) * sstep(.34, .4, y)); return mix(c * (.72 + .5 * fbm(p, 50, 3, 3))[..., None], np.array([.018, .017, .02]), cave * .96)
    return b.build('lava-tube', paint, voxel=.0075, soft=2, relief=lambda p, n: np.abs(np.sin(swirl(p)))**.6 * .9 * (1 - .85 * smooth(p)) + fbm(p, 40, 3, 3) * .6, bump=1.3, rough=.92, faces=(18000, 4600, 1150), sizes=(1536, 768, 256))

"""The six Submarine Upgrades, as real equipment: LED lamps, depth gauges, pressure hulls and sonar heads."""
import math
import numpy as np
from lib import *

UPGRADES = {}
def upgrade(name):
    def w(f): UPGRADES['upgrade-' + name] = f; return f
    return w


BLACK = lambda: metal('#39434a', .3, .5, dark='#0e1316')


def lamp(r=.5, leds=7):
    """A sealed LED lamp along +Y, as fitted to real submersibles: cooling fins, a clamped lens and a polished reflector."""
    hull = BLACK(); s = metal(STEEL, .18); o = paint('#ff7a1a', .3, .35, .08, dark='#a83c06'); parts = [lathe([(0, -.78 * r * 1.2), (.34 * r, -.94 * r), (.42 * r, -.8 * r), (.42 * r, -.7 * r), (.62 * r, -.66 * r), (.62 * r, .1 * r), (0, .1 * r)], hull, 96, .02)]
    parts += [lathe([(.5 * r, y * r), (.94 * r, y * r), (.94 * r, (y + .05) * r), (.5 * r, (y + .05) * r)], hull, 96, .01) for y in np.arange(-.62, .02, .105)]
    parts += [lathe([(.6 * r, .04 * r), (.98 * r, .06 * r), (1.03 * r, .16 * r), (1.03 * r, .5 * r), (.98 * r, .54 * r), (.88 * r, .54 * r), (.88 * r, .2 * r), (0, .18 * r)], o, 120, .02, weight=1.5), lathe([(.85 * r, .52 * r), (1.08 * r, .52 * r), (1.08 * r, .62 * r), (1.0 * r, .66 * r), (.85 * r, .62 * r)], s, 120, .014, weight=1.3)]
    parts += [place(bolt((0, 0, 0), .055 * r * 1.3, s, spin=i * 17), (.965 * r * math.cos(a), .655 * r, .965 * r * math.sin(a)), (-90, 0, 0)) for i, a in enumerate(np.linspace(0, TAU, 12, endpoint=False))]
    parts += [lathe([(.0, .2 * r), (.87 * r, .2 * r), (.87 * r, .24 * r), (0, .24 * r)], metal('#8b949c', .3), 96, .005)]
    spots = [(0, 0)] + [(.55 * r * math.cos(a), .55 * r * math.sin(a)) for a in np.linspace(0, TAU, leds - 1, endpoint=False)]
    for x, z in spots:
        parts += place([lathe([(.075 * r, .02 * r), (.25 * r, .26 * r), (.27 * r, .26 * r), (.27 * r, 0), (.075 * r, 0)], metal('#f4f7fa', .06, .1), 48, .004, weight=1.2), ball((0, .05 * r, 0), (.1 * r, .07 * r, .1 * r), glow('#fff4d0', 3.0), 28, 16)], (x, .24 * r, z))
    parts.append(lathe([(0, .62 * r), (.5 * r, .6 * r), (.87 * r, .55 * r), (.87 * r, .52 * r), (.5 * r, .57 * r), (0, .59 * r)], clear('#eaf6ff', .01, ior=1.05), 96, 0)); return parts


def yoke(r, s):
    a = np.linspace(-PI / 2 - 1.62, -PI / 2 + 1.62, 60); P = np.array([(math.cos(q) * r * 1.2, math.sin(q) * r * 1.2) for q in a]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], -1)
    b = grid(np.stack([np.concatenate([P + N * u, np.full((60, 1), z)], 1) for u, z in ((-.022, -.09), (.022, -.09), (.022, .09), (-.022, .09))], 1), s, close_v=True, caps=True); bevelled(b, .01); soft(b)
    k = [place(lathe([(0, 0), (.09, 0), (.09, .05), (.065, .07), (0, .07)], paint('#14191c', .5), 12, .012), (x * r * 1.2, .04 * r, 0), (0, 0, -90 * x)) for x in (-1, 1)]
    return [b, *k]


def cable(p, r=.035): return [tube(p, r, paint('#101417', .55, .3, .3, 150), n=70, sides=16)]


@upgrade('lights')
def _():
    r = .74; body = place(lamp(r), turn=(90, 0, 0)); s = metal(STEEL, .22, brushed=True); parts = body + yoke(r, s) + [lathe([(0, -.96), (.3, -.96), (.3, -.92), (.12, -.9), (.1, -.86), (0, -.86)], s, 64, .012)]
    parts += cable([(0, 0, -.7), (.1, -.05, -.9), (.45, -.35, -.85), (.5, -.75, -.5), (.75, -.9, -.2)]); parts += [bolt((x * .2, -.918, 0), .04, s, turn=(-90, 0, 0)) for x in (-1, 1)]; place(parts, (0, .1, .1), (4, -10, 0), .98)


@upgrade('lights-2')
def _():
    s = metal(STEEL, .22, brushed=True); d = BLACK(); parts = []
    for x, y, r in ((-.52, .32, .36), (.52, .32, .36), (-.52, -.44, .36), (.52, -.44, .36), (0, -.06, .42)): parts += place(lamp(r), (x, y, .14 if r > .4 else 0), (90, 0, 0))
    for y in (.32, -.44): parts += [tube([(-1.02, y, -.24), (1.02, y, -.24)], .055, s, n=6, sides=24, smoothed=False)] + [place(lathe([(0, 0), (.075, 0), (.075, .05), (.05, .07), (0, .07)], paint('#ff7a1a', .3), 32, .01), (x * 1.02, y, -.24), (0, 0, -90 * x)) for x in (-1, 1)]
    for x in (-.84, .84): parts += [box((.1, 1.12, .07), s, (x * 1.06, -.06, -.24), .02)] + [bolt((x * 1.06, y, -.2), .032, s) for y in (.44, .2, -.32, -.56)]
    parts += [box((.5, .3, .2), d, (0, -.06, -.45), .04)]
    for x, y in ((-.52, .32), (.52, .32), (-.52, -.44), (.52, -.44)): parts += cable([(x, y, -.33), (x * .9, y, -.5), (x * .5, (y - .06) / 2, -.55), (x * .3, -.06, -.45)], .024)
    place(parts, (0, .06, .12), (4, -14, 0), .92)


def gauge(number, face, needle):
    b = metal(STEEL, .16); parts = [lathe([(0, -.3), (.6, -.3), (.72, -.22), (.8, -.1), (.8, .12), (.86, .14), (.86, .24), (.8, .28), (.7, .28), (.7, .1), (0, .1)], b, 144, .025, weight=1.3), lathe([(0, .09), (.72, .09), (.72, .115), (0, .115)], face, 120, .004, weight=2.2)]
    parts += [place(bolt((0, 0, 0), .036, b, spin=i * 23), (.79 * math.cos(a), .275, .79 * math.sin(a)), (-90, 0, 0)) for i, a in enumerate(np.linspace(0, TAU, 16, endpoint=False))]
    ink = paint('#f4f8fa', .5, .1); hot = glow('#ff6a2c', .6); front = []
    for i in range(41):
        a = math.radians(225 - i * 270 / 40); big = i % 10 == 0; l = .1 if big else .07 if i % 5 == 0 else .045; q = .645 - l / 2; front.append(box((l, .016 if big else .009, .008), hot if i > 35 else ink, (q * math.cos(a), q * math.sin(a), .122), .002, (0, 0, math.degrees(a)), weight=1.5))
    for i in range(5):
        a = math.radians(225 - i * 270 / 4); front.append(text(str(number * i // 4), .105 if number < 2000 or i in (0,) else .1, .01, ink, (.455 * math.cos(a), .455 * math.sin(a) - .0, .124), bevel=.002, weight=1.8))
    front += [text('m', .14, .01, ink, (0, .2, .124), bevel=.002, weight=1.6), text(str(number), .2, .014, metal('#ffd778', .12, .2), (0, -.47, .126), bevel=.004, weight=1.8)]
    a = needle; n = plate([(-.14, -.03), (-.14, .03), (0, .034), (.56, .006), (.56, -.006), (0, -.034)], .016, hot, bevel=.004); place(n, (0, 0, .16), (0, 0, a)); front += [n, place(lathe([(0, 0), (.065, 0), (.065, .07), (.045, .085), (0, .085)], b, 40, .01), (0, 0, .12), (90, 0, 0))]
    return place(parts, turn=(90, 0, 0)) + front + [place(lathe([(0, .235), (.4, .225), (.7, .2), (.7, .19), (.4, .215), (0, .225)], clear('#f4fbff', .0, ior=1.04), 96, 0), turn=(90, 0, 0))]


@upgrade('rating-1000')
def _():
    b = metal(BRASS, .18, .6); parts = gauge(1000, enamel('#14678c', '#04222f', 'rays', .2), -45)
    parts += [lathe([(0, -.78), (.17, -.78), (.17, -.86), (.12, -.88), (.12, -.94), (0, -.94)], b, 6, .012, smooth=20), lathe([(0, -.93), (.1, -.93), (.1, -1.06), (0, -1.06)], b, 48, .008)] + [lathe([(.09, y), (.112, y + .006), (.09, y + .012)], b, 48, 0) for y in np.arange(-1.05, -.94, .016)]
    place(parts, (0, .1, 0), (4, -16, 0), .98)


@upgrade('rating-4000')
def _():
    t = metal(TITANIUM, .24, .5, dark='#4d4c4a'); s = metal(STEEL, .16); o = paint('#ff7a1a', .3, .35, .08, dark='#a83c06'); parts = [ball((0, 0, 0), .74, t, 128, 96, weight=1.8), ring(.745, .024, s, turn=(90, 0, 0), n=160), ]
    def port(r, at, turn):
        p = [lathe([(r * 1.5, -.12), (r * 1.5, .03), (r * 1.38, .11), (r * 1.06, .11), (r * .92, .06), (r * .92, -.12)], s, 96, .014, weight=1.4), lathe([(0, .08), (r * .95, .08), (r * .95, -.05), (0, -.05)], enamel('#2b8fb8', '#031722', 'none', .03), 80, .004, weight=1.3), ball((0, .08, 0), (r * .93, r * .28, r * .93), clear('#e9f8ff', .0, ior=1.06), cut=(0, PI / 2))] + [place(bolt((0, 0, 0), r * .085, t, spin=i * 19), (r * 1.23 * math.cos(a), .11, r * 1.23 * math.sin(a)), (-90, 0, 0)) for i, a in enumerate(np.linspace(0, TAU, 12, endpoint=False))]
        place(p, (0, .7, 0)); place(p, turn=turn); return p
    parts += port(.27, None, (90, 0, 0)) + port(.15, None, (72, 52, 0)) + port(.15, None, (72, -52, 0))
    h = [lathe([(0, .7), (.34, .66), (.34, .76), (.28, .8), (0, .82)], o, 96, .02, weight=1.3), lathe([(0, .8), (.05, .8), (.05, .92), (0, .92)], s, 32, .01), place(ring(.2, .022, s, n=96), (0, .92, 0), (90, 0, 0))] + [tube([(0, .92, 0), (.2 * math.cos(a), .92, .2 * math.sin(a))], .016, s, n=4, smoothed=False) for a in np.arange(4) * PI / 2]; place(h, turn=(14, 0, 0)); parts += h
    for x in (-1, 1):
        parts += [tube([(x * .5, -.92, .56), (x * .62, -.92, 0), (x * .5, -.92, -.56)], .045, o, n=40, sides=20), tube([(x * .57, -.92, .3), (x * .5, -.52, .24)], .036, s, n=6, smoothed=False), tube([(x * .57, -.92, -.3), (x * .5, -.52, -.24)], .036, s, n=6, smoothed=False)] + [ball((x * .5, -.92, z), .05, o, 24, 16) for z in (.56, -.56)]
    parts += [tube([(-.6, -.92, z), (.6, -.92, z)], .035, s, n=4, smoothed=False) for z in (.25, -.25)]
    sign = [box((.62, .2, .03), paint('#13242d', .4), (0, 0, 0), .012, weight=1.6), text('4000 m', .16, .02, metal('#ffd778', .12, .2), (0, 0, .02), bevel=.004, weight=1.8)] + [bolt((x * .275, 0, .014), .016, s) for x in (-1, 1)]; place(sign, (0, -.52, .6), (32, 0, 0)); parts += sign
    place(parts, (0, .05, 0), (6, -18, 0), .98)


def pings(radii, spread, colour='#0a9fe0'):
    """The sound that a sonar sends out: arcs that get larger, each with a faint clear shell."""
    out = []; g = glow(colour, .3)
    for i, r in enumerate(radii):
        q = np.linspace(-spread, spread, 60); up = np.stack([q * 0, np.sin(q), np.cos(q)], -1) * r; k = .046 - .005 * i
        out += [tube(up, k, g, smoothed=False, sides=20)] + [ball(up[e], k, g, 20, 14) for e in (0, -1)]
        a = np.linspace(0, TAU, 96, endpoint=False); c = np.linspace(.001, spread, 30); out.append(grid(np.stack([np.sin(c)[None] * np.cos(a)[:, None], np.sin(c)[None] * np.sin(a)[:, None], np.broadcast_to(np.cos(c), (96, 30))], -1) * r, beam(colour, .07, .3), close_u=True, smooth=180))
    return out


def head(r=.42, long=.7):
    """A scanning sonar head along +Y: a titanium body, an oil-filled dome and a connector."""
    t = metal(TITANIUM, .22, brushed=True); s = metal(STEEL, .16); o = paint('#ff7a1a', .3, .35, .08, dark='#a83c06'); dome = paint('#11181c', .12, .3, .05, 40)
    return [lathe([(0, -long), (r * .8, -long), (r * .95, -long + .06), (r * .95, 0), (0, 0)], t, 96, .02, weight=1.3), lathe([(r * .9, -long * .62), (r * 1.0, -long * .62), (r * 1.0, -long * .38), (r * .9, -long * .38)], o, 96, .012), lathe([(r * .85, -.04), (r * 1.13, -.04), (r * 1.13, .06), (r * .9, .08)], s, 96, .014, weight=1.2), lathe([(r * .92, .05), (r * .94, .3), (r * .8, .3 + r * .42), (r * .45, .3 + r * .72), (0, .3 + r * .8)], dome, 96, .16, weight=1.6), lathe([(0, -long - .16), (.09, -long - .16), (.09, -long), (0, -long)], s, 32, .012)] + [place(bolt((0, 0, 0), .034, t, spin=i * 29), (r * 1.03 * math.cos(a), .068, r * 1.03 * math.sin(a)), (-90, 0, 0)) for i, a in enumerate(np.linspace(0, TAU, 12, endpoint=False))]


@upgrade('sonar')
def _():
    s = metal(STEEL, .22, brushed=True); h = place(head(.4, .72), turn=(90, 0, 0)); parts = h + [box((.5, .07, .5), s, (0, -.5, -.4), .02), box((.1, .2, .4), s, (0, -.42, -.4), .02), ring(.42, .035, s, (0, 0, -.24), n=96, flat=1.6), ring(.42, .035, s, (0, 0, -.56), n=96, flat=1.6)] + [bolt((x * .19, -.462, z), .034, s, turn=(-90, 0, 0)) for x in (-1, 1) for z in (-.22, -.58)]
    parts += cable([(0, 0, -.86), (0, -.02, -1.05), (.2, -.25, -1.05), (.34, -.55, -.8)]); parts += pings((.84, 1.1), .42); place(parts, (.12, .1, -.1), (10, -52, 0), 1.12)


@upgrade('sonar-2')
def _():
    s = metal(STEEL, .22, brushed=True); d = BLACK(); o = paint('#ff7a1a', .3, .35, .08, dark='#a83c06'); face = paint('#0f171b', .16, .3, .1, 40); g = glow('#53dcff', 1.4); parts = place(head(.3, .5), (0, .4, .02), (90, 0, 0))
    for x in (-1, 1):  # Two long panels that listen, set in a V as on a survey ship.
        p = [box((.8, .5, .16), d, (0, 0, 0), .035, weight=1.4), box((.72, .42, .04), face, (0, 0, .075), .012, weight=1.4)] + [box((.024, .38, .02), metal('#c08a3a', .25), (u, 0, .097), .004) for u in np.linspace(-.32, .32, 15)] + [bolt((u * .375, v * .225, .082), .02, s) for u in (-1, 1) for v in (-1, 1)] + [box((.8, .03, .17), o, (0, .262, 0), .01), box((.06, .02, .02), g, (.3, .268, .09), .004)]
        place(p, (x * .46, -.22, .0), (-8, x * 24, x * -14)); parts += p
    parts += [box((1.1, .1, .12), s, (0, .08, -.2), .03), box((.16, .9, .12), s, (0, .0, -.26), .03), box((.6, .08, .4), s, (0, -.62, -.2), .02)] + [bolt((x * .22, -.576, z), .034, s, turn=(-90, 0, 0)) for x in (-1, 1) for z in (-.06, -.32)]
    for x in (-1, 1): parts += cable([(x * .5, -.2, -.12), (x * .5, -.1, -.4), (x * .2, .1, -.5), (0, .3, -.45)], .026)
    w = pings((.62, .84, 1.06), .46); place(w, (0, .16, 0)); parts += w; place(parts, (.12, .02, -.2), (10, -40, 0), 1.08)

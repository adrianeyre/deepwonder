"""Models of issue #358, Lake Baikal and a Mexican cenote. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Grown, cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body, eye as eyeball, fan as rays, moves
from life.bodies import *

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- fish -----------------------------------------------------------------------------------------------
def spots(c, p, colour, scale, size, on, seed=5, much=.85, squash=(1, 1, 1)):
    """Dark or light spots that sit where `on` is 1."""
    return mix(c, hexc(colour), (1 - sstep(size * .72, size, cells(p * np.array(squash), scale, seed))) * on * much)


def closed(name, W, top, bottom, back, belly, *a, root=None, mark=SAME, **k):
    """A bony fish whose snout is closed at its end, and whose skin runs into the colour of its tail. root: that colour."""
    z = (top[0][1] * .45 + bottom[0][1] * .55); near = lambda t, e: [(0, z + (t[0][1] - z) * .04), (.0012, z + (t[0][1] - z) * .55), (.005, z + (t[0][1] - z) * .92 + (t[1][1] - t[0][1]) * .08)] + list(t[1:]); w = W[0][1]
    def f(c, p, s, aa, n):
        c = mark(c, p, s, aa, n); return mix(c, hexc(root) * (.85 + .3 * fbm(p, 40, 3))[..., None], sstep(.93, .995, s + (n - .5) * .03)) if root else c
    return bony(name, [(0, .0008), (.0012, w * .55), (.005, w * .92)] + list(W[1:]), near(top, 1), near(bottom, -1), back, belly, *a, mark=f, **k)


def ray_fin(h): return [(0, h * .55), (.1, h * .97), (.22, h), (.5, h * .78), (.8, h * .52), (.95, h * .38), (1, h * .15)]


def adipose(s0, s1, h, colour):
    """The small fin without rays that salmon, graylings and catfish have in front of the tail."""
    return lambda m, f: m.fin(s0, s1, 0, [(0, h * .3), (.35, h * .8), (.7, h), (1, h * .8)], [(0, .012), (.6, .03), (1, .042)], tint(colour), thick=.012, share=.1, sink=.2)


def dotted(colour, spot, scale, size, edge=None, rays=16, dark=.25, seed=3, start=.1):
    """A fin with rows of spots."""
    base = tint(colour, edge, .82, .08, rays=rays, dark=dark)
    def f(p, a, b): return mix(base(p, a, b), hexc(spot), (1 - sstep(size * .7, size, cells(p * np.array([0, 1, 1]), scale, seed))) * sstep(start, start + .1, b) * .85)
    return f


@life('black-grayling')
def _():
    # Thymallus baicalensis: a small mouth, a long and tall first fin with rows of red spots, a brick-red patch above the belly fins, and a dark back.
    W = [(0, .008), (.03, .022), (.09, .037), (.2, .051), (.34, .057), (.5, .051), (.68, .034), (.84, .017), (.94, .011), (1, .009)]
    top = [(0, .004), (.03, .028), (.09, .052), (.18, .076), (.3, .099), (.4, .101), (.54, .085), (.7, .057), (.85, .034), (.94, .029), (1, .034)]
    bottom = [(0, -.014), (.03, -.032), (.09, -.055), (.2, -.083), (.34, -.103), (.48, -.1), (.62, -.079), (.75, -.05), (.86, -.032), (.94, -.028), (1, -.034)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); q = np.exp(-(((s - .55) / .055)**2 + ((aa - 1.55) / .5)**2)); c = mix(c, hexc('#a8503a'), np.clip(q * 1.3 - .2 + (fbm(p, 24, 6) - .5) * 1.1, 0, 1) * .75)
        c = mix(c, hexc('#a8604a'), sstep(.8, .95, s) * .45); c = mix(c, hexc('#343c36'), sstep(.55, .95, k) * .5)
        rows = np.abs(np.sin(aa * 17)); c = c * (1 - .16 * sstep(.75, 1, rows) * sstep(.25, .32, s) * (k > -.5))[..., None]
        c = mix(c, hexc('#4b574c'), (1 - sstep(.16, .24, s)) * sstep(-.3, .5, k) * .45); return spots(c, p, '#1d211e', 26, .17, band(s, .3, .06, .06) * band(k, .25, .4, .2))
    def sail(p, a, b):
        c = tint('#4d4a3f', '#93483a', .84, .07, rays=20, dark=.35)(p, a, b); rows = np.abs(((b * 5.2) % 1) - .5) * 2; along = np.abs(((a * 13 + .3 * np.floor(b * 5.2)) % 1) - .5) * 2
        return mix(c, hexc('#a5402f'), (1 - sstep(.3, .5, np.hypot(rows, along))) * sstep(.12, .2, b) * (1 - sstep(.82, .9, b)))
    warm = tint('#7a5a4a', '#5a4540', .7, rays=14); pale = tint('#93836b', '#a4584a', .5, .4, rays=12)
    return closed('black-grayling', W, top, bottom, '#4c5648', '#b9bcaa', (.135, forked(.17, .4)), [(.315, .545, [(0, .055), (.1, .088), (.3, .098), (.55, .1), (.8, .102), (.95, .085), (1, .02)], [(0, .02), (.5, .045), (1, .075)], sail)], [(.735, .815, soft(.062), [(0, .03), (1, .035)], pale)],
                (.225, .255, 2.15, .1, .085, pale), (.47, .51, .085), warm, eye=(.075, 1.12, .0165, '#c8b26a'), gill=.2, mark=mark, line=.12, soft=.4, scales=70, mouth=.045, shine=.12, rough=.3, root='#75564a', extra=adipose(.775, .822, .03, '#8a5a48'), tail_at=.97)


@life('lenok')
def _():
    # Brachymystax lenok: like a trout with a small mouth, a blunt snout that hangs over it, and round black spots on a brown-gold body.
    W = [(0, .011), (.03, .026), (.09, .043), (.2, .056), (.34, .06), (.5, .055), (.68, .038), (.84, .02), (.94, .013), (1, .01)]
    top = [(0, .012), (.025, .031), (.09, .051), (.18, .069), (.3, .087), (.42, .09), (.56, .079), (.72, .056), (.86, .038), (.94, .035), (1, .04)]
    bottom = [(0, -.012), (.03, -.032), (.09, -.052), (.2, -.074), (.34, -.09), (.48, -.09), (.62, -.075), (.75, -.054), (.86, -.037), (.94, -.034), (1, -.04)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#c48a4c'), band(k, -.05, .22, .3) * sstep(.2, .3, s) * .4); c = mix(c, hexc('#b06a50'), np.exp(-(((s - .55) / .1)**2 + ((aa - 1.5) / .4)**2)) * .35)
        return spots(c, p, '#1c1712', 44, .3, sstep(-.05, .25, k) * sstep(.12, .24, s))
    f = tint('#8c6a4a', '#9a5a44', .6, .3, rays=14)
    return closed('lenok', W, top, bottom, '#5c5439', '#cbbd94', (.135, forked(.155, .6)), [(.41, .53, ray_fin(.09), [(0, .045), (1, .04)], dotted('#7d6c4c', '#2a221a', 40, .22))], [(.725, .8, soft(.075), [(0, .045), (1, .03)])],
                (.21, .24, 2.15, .105, .085), (.49, .525, .078), f, eye=(.082, 1.15, .0145, '#c9a548'), gill=.2, mark=mark, line=-.05, soft=.45, scales=110, relief=.4, mouth=.055, rough=.34, root='#8a5f49', extra=adipose(.77, .822, .034, '#8f6f4e'), tailfin=tint('#93604a', '#7d3f36', .5, .4, rays=18), tail_at=.97)


@life('taimen')
def _():
    # Hucho taimen: the largest salmon-like fish, with a long body, a flat broad head, a mouth that reaches behind the eye, small dark crosses, and a red tail.
    W = [(0, .017), (.03, .032), (.08, .046), (.16, .056), (.28, .061), (.45, .059), (.62, .046), (.78, .028), (.9, .016), (1, .011)]
    top = [(0, .008), (.03, .021), (.08, .034), (.16, .051), (.28, .069), (.42, .075), (.58, .068), (.74, .049), (.87, .034), (.95, .032), (1, .036)]
    bottom = [(0, -.014), (.03, -.029), (.08, -.043), (.16, -.056), (.28, -.071), (.44, -.077), (.6, -.066), (.74, -.049), (.87, -.034), (.95, -.031), (1, -.036)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#8a4a3c'), sstep(.55, .95, s + (n - .5) * .1) * .55); c = mix(c, hexc('#4a4f46'), (1 - sstep(.15, .24, s)) * sstep(-.2, .4, k) * .5)
        return spots(c, p, '#161715', 54, .21, sstep(-.35, 0, k) * (1 - .4 * sstep(.6, .9, s)), squash=(1, 1.25, 1))
    red = tint('#8f4231', '#a34730', .5, rays=16); grey = tint('#6a5e52', '#8a4c3c', .55, .35, rays=14)
    return closed('taimen', W, top, bottom, '#4f5047', '#b3aea1', (.13, forked(.15, .55)), [(.45, .55, ray_fin(.075), [(0, .04), (1, .035)], dotted('#5f5a50', '#22211e', 46, .18))], [(.73, .795, soft(.07), [(0, .045), (1, .03)], red)],
                (.205, .235, 2.15, .098, .07), (.52, .555, .066), grey, eye=(.078, .98, .0105, '#b99b56'), gill=.2, mark=mark, line=-.1, soft=.4, scales=135, relief=.35, mouth=.125, rough=.33, root='#94473a', extra=adipose(.775, .83, .036, '#8d4a3a'), tailfin=red, tail_at=.97)


@life('stone-sculpin')
def _():
    # Paracottus knerii: a broad, flat head, eyes on top, two fins on the back, and front fins like large banded fans. Brown and blotched like the stones.
    W = [(0, .03), (.03, .062), (.09, .093), (.17, .106), (.26, .098), (.4, .068), (.58, .043), (.76, .026), (.92, .016), (1, .013)]
    top = [(0, .012), (.03, .036), (.09, .06), (.17, .075), (.28, .078), (.42, .068), (.6, .049), (.78, .031), (.92, .024), (1, .027)]
    bottom = [(0, -.02), (.04, -.038), (.12, -.05), (.24, -.056), (.4, -.053), (.6, -.04), (.78, -.027), (.92, -.022), (1, -.026)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); v = fbm(p, 15, 8, 3); c = mix(c, hexc('#8d7a5c'), sstep(.52, .66, v) * .7 * sstep(-.4, .2, k)); c = mix(c, hexc('#2a211a'), sstep(.52, .62, fbm(p, 22, 3, 3)) * .75 * sstep(-.45, .1, k))
        for at in (.4, .58, .76, .93): c = mix(c, hexc('#2b221b'), band(s + .05 * (n - .5) - .02 * k, at, .024, .025) * sstep(-.35, .15, k) * .7)
        return c
    def banded(p, a, b):
        c = tint('#b06a36', '#c07a3c', .7, rays=15, dark=.45)(p, a, b); return mix(c, hexc('#3f2a1c'), sstep(.4, .7, np.sin(b * 27 + 5 * (fbm(p, 14, 2) - .5)) * .5 + .5) * .6 * sstep(.05, .15, b) * (.45 + .55 * np.abs(np.sin(a * 15 * PI))))
    dusk = lambda p, a, b: mix(tint('#7d6446', rays=14, dark=.4)(p, a, b), hexc('#33271d'), sstep(.55, .8, np.sin(b * 16 + a * 9) * .5 + .5) * .6)
    fanlike = [(0, .1), (.15, .165), (.4, .2), (.65, .19), (.85, .15), (1, .1)]
    def extra(m, f):
        m.fin(.225, .335, 1.95, fanlike, [(0, .015), (.5, .06), (1, .12)], banded, mirror=True, thick=.006, out=1.6, sink=.2, share=.16)
        for sg in (1, -1):
            for i in range(3): q = m.surf(.19, 1.45 + .22 * i, .1) * [sg, 1, 1]; m.tube([q, q + [sg * .009, -.014, .001], q + [sg * .012, -.024, .003]], [(0, .0045), (1, .0006)], plain('#6a5539'), nu=6, nv=6, share=.004)
    return closed('stone-sculpin', W, top, bottom, '#5b4a36', '#b9a98a', (.075, fan(.135)), [(.29, .43, spines(.05, .8), [(0, .03), (1, .03)], dusk), (.465, .86, soft(.068), [(0, .03), (1, .035)], dusk)], [(.5, .85, soft(.052), [(0, .03), (1, .03)], dusk)],
                None, (.24, .27, .085), dusk, eye=(.1, .52, .0185, '#b98a3a'), gill=.21, mark=mark, line=-.15, soft=.3, scales=0, relief=1., mouth=.075, rough=.5, extra=extra, tailfin=dusk, lateral=.5, grain=.4, root='#5b4a36')


@life('northern-pike')
def _():
    # Esox lucius: a snout like a duck's bill, one fin on the back set far behind above the anal fin, and pale bean-shaped spots in rows on green.
    W = [(0, .017), (.02, .025), (.06, .029), (.11, .033), (.16, .04), (.24, .049), (.38, .054), (.55, .051), (.72, .037), (.86, .02), (.95, .013), (1, .01)]
    top = [(0, .002), (.02, .008), (.06, .013), (.11, .026), (.15, .041), (.22, .056), (.36, .069), (.54, .071), (.7, .06), (.82, .041), (.92, .028), (1, .032)]
    bottom = [(0, -.009), (.02, -.019), (.06, -.027), (.12, -.039), (.2, -.056), (.34, -.071), (.54, -.073), (.7, -.06), (.82, -.04), (.92, -.028), (1, -.032)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); q = np.stack([aa * 3.1, s * 21., aa * 0], -1); on = sstep(-.55, -.25, k) * (1 - sstep(.86, 1., k)); body = sstep(.19, .235, s)
        c = mix(c, hexc('#cfcf86'), (1 - sstep(.27, .37, cells(q * np.array([1.9, 1.05, 1]), 1., 4))) * on * body * .85)
        wave = np.sin(s * 95 + aa * 7 + 3 * n) * .5 + .5; c = mix(c, hexc('#c9c98a'), sstep(.7, .9, wave) * on * (1 - body) * .55)
        c = mix(c, hexc('#2f3a22'), np.exp(-((aa - 1.02 - 1.7 * s) / .06)**2) * band(s, .11, .07, .03) * .6); return c
    def barred(p, a, b): return mix(tint('#a88a52', '#b06a3a', .75, .2, rays=17, dark=.35)(p, a, b), hexc('#2f3420'), sstep(.42, .6, fbm(np.stack([a * 9, b * 7, a * 0], -1), 1., 5, 3) + .1 * np.sin(b * 22)) * .7 * sstep(.05, .2, b))
    low = tint('#a07c4c', '#b5703e', .6, .3, rays=13)
    return closed('northern-pike', W, top, bottom, '#46502f', '#d6d4b4', (.12, forked(.135, .5)), [(.735, .86, [(0, .045), (.25, .09), (.55, .1), (.85, .085), (1, .05)], [(0, .02), (1, .05)], barred)], [(.765, .865, [(0, .04), (.3, .08), (.6, .085), (1, .04)], [(0, .025), (1, .045)], barred)],
                (.235, .26, 2.35, .078, .055, low), (.505, .535, .062), low, eye=(.128, .82, .0105, '#d8b83e'), gill=.225, mark=mark, line=-.32, soft=.3, scales=130, relief=.35, mouth=.118, rough=.33, tailfin=barred, root='#5d5c38', lateral=0, power=2.2)


@life('yucatan-molly')
def _():
    # Poecilia velifera, a male: a sail on its back that is as tall as its body, a deep root of the tail, an orange throat and lines of pale blue spots.
    W = [(0, .012), (.04, .032), (.12, .052), (.24, .066), (.4, .066), (.58, .05), (.76, .032), (.92, .02), (1, .015)]
    top = [(0, .022), (.04, .036), (.12, .064), (.24, .104), (.36, .124), (.5, .121), (.66, .102), (.82, .086), (.93, .082), (1, .086)]
    bottom = [(0, .004), (.03, -.022), (.1, -.06), (.22, -.108), (.36, -.137), (.5, -.13), (.64, -.105), (.8, -.082), (.92, -.077), (1, -.083)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); gold = (1 - sstep(.16, .42, s + .16 * k + (n - .5) * .1)); c = mix(c, hexc('#d98a2c'), gold * .8 * (1 - sstep(.35, .85, k)))
        for at in (.33, .4, .47, .54): c = mix(c, hexc('#33402f'), band(s, at, .009, .012) * band(k, -.35, .25, .2) * .55)
        a = s * 34; h = aa * 6.4 + .5 * (np.floor(a) % 2); d = np.hypot((a % 1 - .5) * 1.1, h % 1 - .5); return mix(c, hexc('#b4dfe6'), (1 - sstep(.2, .32, d)) * sstep(.24, .34, s) * sstep(-.75, -.3, k) * .85)
    def sail(p, a, b):
        c = tint('#8fa9a0', '#c98a4a', .9, .05, rays=17, dark=.45, tip=None)(p, a, b); r = a * 17; dash = np.abs((r % 1) - .5); c = mix(c, hexc('#26302f'), band(b, .34 + .05 * np.sin(a * 3), .045, .03) * (dash < .2) * .7)
        d = np.hypot((r % 1 - .5) * 1.1, (b * 11 + .5 * (np.floor(r) % 2)) % 1 - .5); return mix(c, hexc('#dff0ea'), (1 - sstep(.2, .34, d)) * sstep(.38, .46, b) * (1 - sstep(.86, .92, b)) * .9)
    def tailed(p, a, b):
        c = tint('#8ba59d', '#3a4442', .93, .04, rays=20, dark=.35)(p, a, b); return mix(c, hexc('#d5efee'), (1 - sstep(.18, .3, cells(p * np.array([0, 1, 1]), 46, 5))) * (1 - sstep(.86, .92, b)) * .85)
    f = tint('#b9a878', '#c98f4a', .6, .3, rays=12)
    return closed('yucatan-molly', W, top, bottom, '#525f42', '#b5ae80', (.15, [(0, .19), (.15, .235), (.5, .255), (.85, .235), (1, .19)], .006), [(.285, .665, [(0, .16), (.05, .225), (.2, .25), (.55, .262), (.85, .27), (.96, .255), (1, .12)], [(0, -.02), (.5, .04), (1, .1)], sail)], [(.52, .57, [(0, .09), (.5, .075), (1, .02)], [(0, .08), (1, .05)])],
                (.255, .29, 1.75, .125, .1), (.37, .41, .09), f, eye=(.095, 1.18, .0235, '#d8b455'), gill=.215, mark=mark, line=.1, soft=.6, scales=36, relief=.8, mouth=.04, shine=.08, rough=.32, root='#7f9a8d', tailfin=tailed, lateral=0, tail_at=.975)


@life('pale-catfish')
def _():
    # Rhamdia guatemalensis: a flat head with six whiskers, the longest reaching half-way along it, no scales, a long low second fin and a forked tail.
    W = [(0, .03), (.03, .053), (.09, .07), (.18, .078), (.28, .073), (.44, .058), (.62, .04), (.8, .023), (.93, .013), (1, .01)]
    top = [(0, .01), (.03, .023), (.09, .037), (.18, .056), (.28, .071), (.4, .069), (.58, .056), (.76, .043), (.9, .034), (1, .037)]
    bottom = [(0, -.012), (.03, -.026), (.09, -.04), (.2, -.056), (.34, -.066), (.5, -.062), (.66, -.049), (.8, -.037), (.92, -.031), (1, -.035)]
    def mark(c, p, s, aa, n):
        k = np.cos(aa); c = mix(c, hexc('#3b3634'), sstep(.45, .65, fbm(p, 9, 6, 3)) * sstep(-.1, .5, k) * .35); c = mix(c, hexc('#e6cfc3'), (1 - sstep(.08, .2, s)) * sstep(.1, .4, -k) * .5)
        return mix(c, hexc('#2f2a2a'), np.exp(-((aa - 1.42) / .06)**2) * sstep(.22, .3, s) * .4)
    f = tint('#6b605c', '#8f827a', .75, .2, rays=9, dark=.35); skin_ = plain('#5d5350', '#8b7c74', 30)
    def extra(m, f_):
        m.fin(.5, .87, 0, [(0, .006), (.2, .026), (.55, .036), (.85, .036), (.96, .03), (1, .012)], [(0, .01), (.8, .02), (1, .045)], tint('#5f5552'), thick=.009, sink=.2, share=.14)
        for sg in (1, -1):
            for s, a, r, path in ((.022, 1.35, .0062, [(.03, .02, .012), (.085, -.04, .006), (.115, -.2, -.02), (.1, -.36, -.045), (.075, -.5, -.05)]), (.035, 2.35, .0042, [(.02, .008, -.02), (.045, -.05, -.045), (.06, -.14, -.06), (.055, -.23, -.065)]), (.028, 2.75, .0036, [(.006, .008, -.018), (.016, -.03, -.045), (.022, -.09, -.062), (.02, -.14, -.066)])):
                q = m.surf(s, a, .25) * [sg, 1, 1]; m.tube([q] + [q + np.array(d) * [sg, 1, 1] for d in path], [(0, r), (.5, r * .55), (1, r * .16)], skin_, nu=8, nv=40, share=.02)
            q = m.surf(.02, .55, .1) * [sg, 1, 1]; m.ball(q, .0045, plain('#2a2524'), nu=8, nv=6, share=.004)
    tailfin = [(0, .15), (.1, .175), (.28, .155), (.5, .06), (.72, .155), (.9, .18), (1, .155)]
    return closed('pale-catfish', W, top, bottom, '#4f4644', '#a8968b', (.13, tailfin, .009), [(.265, .375, [(0, .07), (.15, .105), (.5, .098), (.85, .07), (1, .03)], [(0, .04), (1, .05)])], [(.62, .745, [(0, .035), (.35, .06), (.7, .056), (1, .025)], [(0, .035), (1, .045)])],
                (.205, .24, 1.95, .1, .085), (.425, .46, .072), f, eye=(.085, .9, .0125, '#a08a5c'), gill=.205, mark=mark, line=-.05, soft=.5, scales=0, relief=.3, mouth=.04, rough=.36, extra=extra, root='#5d534f', lateral=.4, power=2.15)


# --- crustaceans ----------------------------------------------------------------------------------------
@life('cave-isopod')
def _():
    # Creaseriella anops: a smooth white woodlouse shape without eyes, seven plates, seven pairs of legs, and a broad round tail plate with a fan at each side.
    b = Body(); t = np.linspace(0, 1, 30); edge = [(0, .07), (.03, .125), (.1, .18), (.25, .222), (.45, .238), (.62, .23), (.74, .21), (.84, .18), (.92, .15), (.975, .1), (1, .035)]; tall = [(0, .05), (.05, .085), (.2, .125), (.45, .14), (.65, .125), (.8, .085), (.92, .045), (1, .016)]
    high = lambda s: float(curve(tall, np.array([s]))[0]); half = lambda s: float(curve(edge, np.array([s]))[0])
    b.loft([(0, .5 - s, -.05 + high(s) * .42) for s in t], [(s, half(s)) for s in t], [(s, high(s) * .62) for s in t], tag='body', nu=40, nv=90, power=2.1)
    lines = [.135, .235, .335, .435, .53, .62, .7, .728, .756, .784, .812]
    def seam(p): s = .5 - p[..., 1] - .5 * p[..., 0]**2; return np.max([np.exp(-((s - k) / .0045)**2) for k in lines], 0)
    white, warm, blue = hexc('#e9e3d2'), hexc('#cdbd98'), hexc('#c3ccd4')
    def paint(p, n):
        s = .5 - p[..., 1]; c = mix(np.broadcast_to(white, p.shape), warm, sstep(.45, .7, fbm(p, 7, 2)) * .45); c = mix(c, blue, band(s, .5, .18, .2) * sstep(.3, 1, n[..., 2]) * .55)
        c = mix(c, warm, sstep(.75, 1, np.abs(p[..., 0]) / np.maximum(curve(edge, np.clip(s, 0, 1)), .02)) * .5); return c * (1 - .24 * seam(p))[..., None] * (.95 + .1 * fbm(p, 60, 4))[..., None]
    shell = plain('#ebe5d4', '#cfc3a6', 40)
    for sg in (1, -1):
        for i in range(7):  # the first three pairs point forwards, and the others point back
            s = .15 + i * .088; lean = [.09, .07, .035, -.02, -.07, -.11, -.15][i]; out = half(s); long = 1 + .05 * i; q = np.array([sg * out * .7, .5 - s, -.05]); phase = i * 2.1 + (0 if sg > 0 else PI)
            path = [q, q + [sg * .07 * long, lean * .4, -.03], q + [sg * .12 * long, lean * .9, -.075], q + [sg * .145 * long, lean * 1.3, -.118]]
            limb(b, f'leg{sg}{i}', path, [(0, .0135), (.4, .0105), (.8, .006), (1, .0015)], shell, [(0, .12, (0, 0, 1), dict(amp=.26, phase=phase)), (.3, .5, (0, sg, 0), dict(amp=.2, phase=phase + PI / 2))], nu=7, nv=16)
        for r0, path in ((.009, [(.035, .485, -.02), (.09, .53, -.01), (.16, .5, -.02), (.25, .38, -.045), (.3, .24, -.07)]), (.007, [(.025, .492, -.012), (.05, .54, .002), (.085, .565, -.005), (.12, .565, -.02)])):
            limb(b, f'feeler{sg}{r0}', np.array(path) * [sg, 1, 1], [(0, r0), (.3, r0 * .6), (1, r0 * .12)], shell, [(0, .1, (0, 0, 1), dict(amp=.12, phase=sg * 1., freq=.5))], nu=6, nv=24)
        # The fan beside the tail plate.
        for a, l, w in ((.42, .17, .05), (.72, .15, .036)):
            q = np.array([sg * .125, -.33, -.046]); d = np.array([sg * math.sin(a), -math.cos(a), -.06]); b.loft([q, q + d * l * .5, q + d * l], [(0, .02), (.5, w), (.85, w * .8), (1, w * .25)], [(0, .012), (1, .007)], tag='fan', nu=22, nv=24)
    return b.build('cave-isopod', paint, voxel=.0042, soft=2, relief=lambda p, n: .6 - seam(p) * .6 + fbm(p, 45, 3) * .12, bump=1.2, rough=.32)


@life('blind-cave-prawn')
def _():
    # Creaseria morleyi: a pale amber prawn with tiny eyes without colour, a short spiked beak, long thin claws on its second legs, and very long feelers.
    b = Body(); line = [(0, .47, .016), (0, .36, .03), (0, .22, .037), (0, .08, .042), (0, -.06, .034), (0, -.19, .0), (0, -.3, -.045), (0, -.37, -.072)]
    wide = [(0, .016), (.08, .03), (.25, .045), (.42, .047), (.55, .042), (.7, .034), (.85, .023), (1, .012)]; high = [(0, .017), (.08, .036), (.25, .058), (.42, .06), (.55, .055), (.7, .043), (.85, .026), (1, .012)]
    tail = b.joint('tail', (0, -.1, .03), (1, 0, 0), amp=.07, phase=0, bias=.02, freq=.5); tip = b.joint('tailtip', (0, -.25, -.012), (1, 0, 0), tail, amp=.09, phase=-.8, freq=.5)
    b.loft(line, wide, high, move=[(.62, .78, tail), (.84, .93, tip)], tag='body', nu=36, nv=100); amber, pale, deep = hexc('#d5952c'), hexc('#ecca84'), hexc('#bd6a1c')
    for y0, y1 in ((.075, -.012), (.0, -.09), (-.075, -.162), (-.15, -.226), (-.215, -.29)):  # each ring of the tail overlaps the next, with a flap at both sides
        at = lambda y, k: float(np.interp(-y, [-q[1] for q in line], [q[k] for q in line])); w = float(np.interp(-(y0 + y1) / 2, (-.075, .06, .215, .29), (.0465, .0445, .036, .0265))); h = w * 1.27; j = tail if y0 < -.1 else None
        b.loft([(0, y0, at(y0, 2) - .004), (0, (y0 + y1) / 2, at((y0 + y1) / 2, 2) - .004), (0, y1, at(y1, 2) - .002)], [(0, w * .93), (.6, w * 1.05), (.9, w * 1.04), (1, w * .9)], [(0, h * .95), (.6, h * 1.09), (.9, h * 1.07), (1, h * .93)], move=[(-2, -1, j)] if j else None, tag='ring', nu=34, nv=26)
    rings = [.075, .0, -.075, -.15, -.215, -.275]
    def seam(p): y = p[..., 1] + .35 * (p[..., 2] - .03) * (p[..., 1] < .05); return np.max([np.exp(-((y - k) / .004)**2) for k in rings], 0)
    def paint(p, n):
        y = p[..., 1]; c = mix(np.broadcast_to(amber, p.shape), pale, sstep(.4, .7, fbm(p, 9, 3)) * .5); c = mix(c, deep, np.exp(-(((y - .26) / .1)**2 + ((p[..., 2] - .045) / .035)**2)) * .75)
        c = mix(c, pale, sstep(.2, -.6, n[..., 2]) * .55); c = mix(c, pale, seam(p) * .7); return c * (.94 + .12 * fbm(p, 70, 5))[..., None]
    glass = plain('#e9cf94', '#d3a95a', 30); clear = plain('#efe0ba', '#dcc48c', 30)
    b.hard.tube([(0, .43, .052), (0, .5, .06), (0, .565, .072)], [(0, .0085), (.5, .0055), (1, .0008)], glass, nu=8, nv=12, flat=1.7, share=.01)
    for i in range(5): y = .45 + i * .02; z = .058 + i * .0032; b.hard.tube([(0, y, z), (0, y + .006, z + .009), (0, y + .012, z + .013)], [(0, .003), (1, .0004)], glass, nu=5, nv=5, share=.003)
    for sg in (1, -1):
        b.hard.ball((sg * .018, .475, .034), (.0085, .012, .0085), plain('#f2e7cd', '#e3cd9c', 60), nu=12, nv=9, share=.006)
        for i, (l, up) in enumerate(((1., .05), (.72, .11), (.6, .02))):  # the feelers bend back along the body
            q = np.array([sg * (.012 + .008 * (i == 0)), .47, .02 - .012 * (i == 0)]); path = [q, q + [sg * .05, .08, up * .6], q + [sg * .13 * l, .07, up], q + [sg * .23 * l, -.1, up * 1.1], q + [sg * .29 * l, -.4 * l, up * .7], q + [sg * .3 * l, -.75 * l, up * .2]]
            limb(b, f'feeler{sg}{i}', path, [(0, .0062), (.12, .0032), (1, .0006)], clear, [(0, .08, (0, 0, 1), dict(amp=.1, phase=i * 1.3 + sg, freq=.5)), (.3, .5, (0, 0, 1), dict(amp=.12, phase=i * 1.3 + sg - .8, freq=.5))][:2 if i == 0 else 1], nu=5, nv=36)
        b.hard.tube([(sg * .02, .45, .005), (sg * .032, .5, .006), (sg * .034, .545, .008)], [(0, .008), (.5, .015), (1, .004)], clear, nu=10, nv=10, flat=.25, share=.008)
        # Two pairs with claws, the second very long, and then three pairs of walking legs.
        for i, (y, path, r) in enumerate(((.37, [(.05, .06, -.05), (.07, .13, -.075), (.055, .19, -.07)], .0055), (.335, [(.09, .08, -.035), (.17, .2, -.055), (.155, .34, -.06)], .0072), (.295, [(.1, .02, -.03), (.16, .0, -.09), (.175, .005, -.135)], .0058), (.255, [(.11, -.025, -.028), (.17, -.07, -.09), (.185, -.085, -.137)], .0058), (.215, [(.11, -.07, -.028), (.165, -.145, -.09), (.18, -.175, -.137)], .0058))):
            q = np.array([.026, y, -.012]); P = [q * [sg, 1, 1]] + [(q + np.array(d)) * [sg, 1, 1] for d in path]; phase = i * 2.1 + (0 if sg > 0 else PI); amp = .06 if i < 2 else .2
            limb(b, f'leg{sg}{i}', P, [(0, r * 1.15), (.35, r), (.8, r * (.7 if i < 2 else .5)), (1, r * (.8 if i < 2 else .16))], glass, [(0, .12, (0, 0, 1), dict(amp=amp, phase=phase)), (.32, .5, (0, sg, 0), dict(amp=amp * .7, phase=phase + PI / 2))][:1 if i < 2 else 2], nu=7, nv=20)
            if i < 2:  # the two fingers of the claw
                j = b.joints.at(f'leg{sg}{i}0'); e = np.array(P[-1]); d = np.array([-sg * .1, 1, .02]); l = .035 if i == 0 else .085
                for o in (1, -1): b.hard.tube([e - d * .012, e + d * l * .45 + [sg * o * .006, 0, o * .002], e + d * l], [(0, r * .75), (.5, r * .5), (1, r * .1)], glass, nu=6, nv=9, share=.005); b.hard.parts[-1]['move'] = lambda p, j=j: np.broadcast_to([0., j, 1.], (len(p), 3)).copy()
        for i in range(5):  # the paddles under the tail
            y = .055 - i * .062; z = [-.008, -.012, -.02, -.034, -.05][i]; q = np.array([sg * .022, y, z])
            if sg > 0: b.joint(f'paddle{i}', (0, y, z), (1, 0, 0), tail if i > 2 else None, amp=.42, phase=-i * .8, bias=-.1, rest=.25)
            b.hard.tube([q, q + [sg * .008, -.012, -.035], q + [sg * .009, -.03, -.068]], [(0, .007), (.4, .0115), (1, .003)], clear, nu=8, nv=9, flat=.4, share=.01); moves(b.hard, 1, b.joints, f'paddle{i}')
        for a, l, w in ((.3, .135, .024), (.62, .125, .024)):
            q = np.array([sg * .008, -.36, -.07]); d = np.array([sg * math.sin(a), -math.cos(a), -.24]); b.loft([q, q + d * l * .55, q + d * l], [(0, .008), (.55, w), (.85, w * .85), (1, w * .3)], [(0, .006), (1, .0036)], move=[(-2, -1, tip)], tag='fan', nu=16, nv=24)
    b.loft([(0, -.35, -.066), (0, -.43, -.088), (0, -.485, -.1)], [(0, .014), (.6, .011), (1, .003)], [(0, .009), (1, .003)], move=[(-2, -1, tip)], tag='fan', nu=14, nv=20)
    return b.build('blind-cave-prawn', paint, voxel=.0034, soft=2, relief=lambda p, n: .6 - seam(p) * .5 + fbm(p, 60, 3) * .12, bump=1., rough=.26)


@life('baikal-copepod')
def _():
    # Epischura baikalensis: a clear oval body of a few plates, a thin tail with two bristly branches, and two long feelers held out like oars.
    b = Body(); wide = [(0, .03), (.05, .062), (.15, .092), (.32, .112), (.5, .108), (.64, .085), (.7, .035), (.74, .027), (.86, .024), (1, .018)]; high = [(0, .03), (.05, .06), (.15, .087), (.32, .102), (.5, .096), (.64, .072), (.7, .032), (.74, .026), (.86, .022), (1, .016)]
    tail = b.joint('tail', (0, -.02, 0), (1, 0, 0), amp=.12, phase=1.2); b.loft([(0, .46, -.012), (0, .3, .01), (0, .1, .012), (0, -.03, .002), (0, -.14, 0), (0, -.25, -.002)], wide, high, move=[(.66, .76, tail)], tag='body', nu=36, nv=90)
    clear, milk, fat = hexc('#dfe6df'), hexc('#f3f3ea'), hexc('#d98a3a'); plates = [.215, .135, .065, .0, -.085, -.13, -.18]
    def seam(p): return np.max([np.exp(-((p[..., 1] - .25 * p[..., 0]**2 * 8 - k) / .0045)**2) for k in plates], 0)
    def paint(p, n):
        c = mix(np.broadcast_to(clear, p.shape), milk, sstep(.4, .65, fbm(p, 9, 2))); c = mix(c, fat, np.exp(-(((p[..., 1] - .16) / .15)**2 + ((p[..., 0]) / .035)**2)) * (.45 + .4 * fbm(p, 20, 4)) * (n[..., 2] > -.4))
        c = mix(c, hexc('#8f9a5a'), np.exp(-(((p[..., 1] - .12) / .13)**2 + (p[..., 0] / .018)**2)) * .55); c = mix(c, hexc('#8a1f1a'), np.exp(-(((p[..., 1] - .4) / .012)**2 + (p[..., 0] / .013)**2)) * (n[..., 2] > 0)); return c * (1 - .28 * seam(p))[..., None]
    hair = plain('#e6e9e0', '#c9cfbf', 30)
    for sg in (1, -1):
        path = np.array([(.035, .425, -.01), (.1, .47, 0), (.24, .455, .006), (.4, .39, .004), (.55, .3, -.004), (.66, .2, -.012)]) * [sg, 1, 1]
        P = limb(b, f'oar{sg}', path, [(0, .0165), (.3, .0125), (.7, .0085), (1, .0035)], hair, [(0, .1, (0, 0, 1), dict(keys=[sg * v for v in (0, 0, 0, 0, -.1, -.5, -1.0, -.85, -.5, -.25, -.1, 0)])), (.35, .6, (0, 0, 1), dict(keys=[sg * v for v in (0, 0, 0, 0, .05, .1, -.25, -.45, -.3, -.15, -.05, 0)]))], nu=7, nv=34)
        j = b.joints.at(f'oar{sg}1'); i0 = b.joints.at(f'oar{sg}0')
        for k in range(9):
            q = np.array([np.interp(.2 + k * .098, np.linspace(0, 1, 6), path[:, a]) for a in range(3)]); l = .05 + .035 * (k % 3 == 1) + .06 * (k == 8)
            b.hard.tube([q, q + [sg * l * .5, l * .55, .004], q + [sg * l * 1.05, l * .8, 0]], [(0, .0032), (1, .0006)], hair, nu=5, nv=6, share=.003); b.hard.parts[-1]['move'] = lambda p, j=(j if k > 2 else i0): np.broadcast_to([0., j, 1.], (len(p), 3)).copy()
        for i, (y, l) in enumerate(((.37, .11), (.34, .1), (.3, .085))): q = np.array([sg * .03, y, -.055]); limb(b, f'mouth{sg}{i}', [q, q + [sg * .045, .03, -.03], q + [sg * .07, .075 * (1 - i * .4), -.05 - .02 * i]], [(0, .011), (.5, .0075), (1, .0016)], hair, [(0, .1, (0, 0, 1), dict(amp=.25, phase=i * 1.2, freq=2))], nu=6, nv=10)
        for i in range(5): y = .22 - i * .052; q = np.array([sg * .035, y, -.075 + .008 * abs(i - 1)]); limb(b, f'swim{sg}{i}', [q, q + [sg * .012, -.03, -.045], q + [sg * .014, -.085, -.075], q + [sg * .012, -.135, -.082]], [(0, .013), (.45, .011), (.75, .006), (1, .001)], hair, [(0, .12, (1, 0, 0), dict(keys=[v for v in np.roll([0, 0, 0, .3, .9, .4, -.3, -.4, -.2, 0, 0, 0], -(i // 2)).tolist()]))], nu=7, nv=12, flat=.55)
        q = np.array([sg * .011, -.245, -.003]); e = q + [sg * .016, -.075, 0]; b.hard.tube([q, (q + e) / 2, e], [(0, .012), (1, .0095)], hair, nu=8, nv=8, flat=.7, share=.006); moves(b.hard, 1, b.joints, 'tail')
        for i in range(5): a = -.35 + i * .22; d = np.array([sg * math.sin(a), -math.cos(a), .02 * (i - 2)]); l = [.09, .15, .185, .16, .1][i]; b.hard.tube([e, e + d * l * .5, e + d * l + [sg * .01, 0, 0]], [(0, .0036), (1, .0006)], hair, nu=5, nv=8, share=.004); moves(b.hard, 1, b.joints, 'tail')
    return b.build('baikal-copepod', paint, voxel=.0042, soft=2, relief=lambda p, n: .6 - seam(p) * .4 + fbm(p, 40, 3) * .1, bump=.9, rough=.2)


# --- reptiles -------------------------------------------------------------------------------------------
@life('morelets-crocodile')
def _():
    # Crocodylus moreletii: a short, broad, blunt snout, fewer hard plates on the neck, dark olive with bands on the tail, and a pale belly.
    b = Body(); T = np.linspace(0, 1, 60)
    wide = [(0, .014), (.012, .0245), (.03, .0265), (.055, .0265), (.08, .0325), (.108, .041), (.132, .0465), (.15, .0445), (.172, .042), (.2, .048), (.25, .063), (.32, .071), (.38, .068), (.44, .055), (.5, .0405), (.6, .0285), (.72, .018), (.86, .0085), (1, .002)]
    high = [(0, .008), (.012, .0145), (.03, .0155), (.055, .0158), (.08, .0195), (.105, .0255), (.128, .0305), (.148, .0315), (.17, .033), (.2, .0385), (.25, .048), (.32, .053), (.38, .052), (.44, .046), (.5, .041), (.6, .0355), (.72, .0285), (.86, .019), (1, .003)]
    line = [(0, -.004), (.05, -.004), (.1, -.001), (.14, -.002), (.2, -.006), (.32, -.012), (.44, -.008), (.6, -.004), (1, -.004)]; at = lambda t, s: float(curve(t, np.array([s]))[0]); put = lambda s: np.array([0, .5 - s, at(line, s)])
    b.loft([put(s) for s in T], [(s, at(wide, s)) for s in T], [(s, at(high, s)) for s in T], tag='body', nu=44, nv=200, power=2.35)
    top = lambda s, x=0: at(line, s) + at(high, s) * (1 - min(.98, abs(x) / at(wide, s))**2.35)**(1 / 2.35)
    olive, dark, mud, cream = hexc('#575138'), hexc('#211f18'), hexc('#746b48'), hexc('#b9ad82')
    lip = [(0, -.0035), (.02, -.0065), (.05, -.0055), (.08, -.0085), (.105, -.0075), (.132, -.012)]
    def scutes(p):
        """The hard plates of the back, in rows across it: how close each point is to the ridge in its middle, and to its edge."""
        s = .5 - p[..., 1]; row = s * 46; u = (row % 1) - .5; w = np.maximum(curve(wide, np.clip(s, 0, 1)), .004); x = np.abs(p[..., 0]); many = np.where(s < .46, .0195, .013); col = x / many; v = (col % 1) - .5
        on = sstep(.195, .205, s) * (1 - .75 * band(s, .226, .006, .003)) * (1 - sstep(.055, .07, x)); return u, v, on
    def paint(p, n):
        s = .5 - p[..., 1]; up = n[..., 2]; v = fbm(p, 14, 2, 3); c = mix(np.broadcast_to(olive, p.shape), mud, sstep(.42, .66, v) * .6); c = mix(c, dark, sstep(.5, .68, fbm(p, 24, 9, 3)) * .6)
        for k in (.27, .325, .38, .435): c = mix(c, dark, band(s + (v - .5) * .02, k, .008, .012) * .6)
        k = np.abs(((s - .47) * 15.5) % 1 - .5) * 2; c = mix(c, dark, sstep(.2, .75, k + (v - .5) * 1.1) * sstep(.46, .5, s) * .8); c = mix(c, dark, (1 - sstep(.13, .19, s)) * sstep(.45, .7, fbm(p, 34, 4, 3)) * .55)
        u, w, on = scutes(p); c = c * (1 - .34 * on * np.maximum(sstep(.36, .49, np.abs(u)), sstep(.38, .5, np.abs(w))) * (up > 0))[..., None]
        limb_, _ = b.near(p, 'leg'); belly = sstep(.1, -.55, up) * (limb_ > 1.2); c = mix(c, cream, belly * (1 - .5 * sstep(.55, .8, s)) * .9); c = mix(c, dark, sstep(1.4, 1., limb_) * sstep(.4, .6, fbm(p, 30, 5)) * .4)
        z = p[..., 2]; mouth = np.exp(-((z - curve(lip, np.clip(s, 0, .132))) / .0012)**2) * (s < .134) * (np.abs(n[..., 0]) > .25); c = mix(c, hexc('#14110d'), mouth * .85); return c * (.9 + .2 * fbm(p, 90, 6))[..., None]
    def bump(p, n):
        s = .5 - p[..., 1]; u, w, on = scutes(p); on = on * (n[..., 2] > .1); plate = (1 - sstep(.34, .5, np.maximum(np.abs(u), np.abs(w)))) * .35 + np.exp(-(w / .13)**2) * .75 * (1 - sstep(.3, .5, np.abs(u)))
        q = np.stack([p[..., 0], p[..., 1] * .7, p[..., 2]], -1); hide = (1 - np.minimum(cells(q, 105, 3), .75)) * .55; mouth = np.exp(-((p[..., 2] - curve(lip, np.clip(s, 0, .132))) / .0016)**2) * (s < .134) * (np.abs(n[..., 0]) > .25); return mix(hide[..., None], plate[..., None], on)[..., 0] - mouth * .6
    horn = plain('#4a4532', '#25231b', 60); tooth = plain('#e8e0c6', '#c9bd98', 90); claw = plain('#2b2820', '#4d4735', 90)
    # The crest of the tail: two rows that meet and go on as one.
    for i, s in enumerate(np.linspace(.47, .69, 13)):
        for sg in (1, -1): x = sg * at(wide, s) * .5 * (1 - i / 16); z = top(s, x); b.hard.tube([(x, .5 - s + .006, z - .006), (x * 1.02, .5 - s - .001, z + .004), (x * 1.05, .5 - s - .009, z + .007 + .005 * i / 12)], [(0, .0125), (.5, .0085), (1, .001)], horn, nu=8, nv=6, flat=.34, share=.004)
    for i, s in enumerate(np.linspace(.71, .975, 17)): z = top(s); h = .0165 * (1 - .5 * i / 16); b.hard.tube([(0, .5 - s + .007, z - .006), (0, .5 - s, z + h * .5), (0, .5 - s - .011, z + h)], [(0, .0125), (.5, .0088), (1, .001)], horn, nu=8, nv=6, flat=.3, share=.004)
    # Ridges along the back, and the separate plates of the neck.
    for i, s in enumerate(np.arange(.249, .46, 1 / 46)):
        for x in (.0098, .029): 
            for sg in (1, -1): b.ball((sg * x, .5 - s, top(s, x) - .0015), (.0042, .0085, .0052), tag='ridge')
    for s, x in ((.205, .009), (.205, .024), (.218, .009)):
        for sg in (1, -1): b.ball((sg * x, .5 - s, top(s, x) - .001), (.0058, .0075, .0055), tag='ridge')
    for sg in (1, -1):
        b.ball((sg * .0235, .5 - .105, .0255), (.0098, .0135, .0098), tag='brow'); eyeball(b.hard, (sg * .0288, .5 - .1035, .0268), .0063, (sg, .3, .25), '#b7a04a', slit=(.16, .9), pupil=.6, white='#1a1710')
        b.ball((sg * .008, .5 - .013, .0098), (.0062, .0072, .0045), tag='brow'); b.hard.ball((sg * .0084, .5 - .0125, .0141), (.0018, .0028, .0012), plain('#0e0c09'), nu=8, nv=6, share=.003)
        for i, s in enumerate(np.linspace(.008, .1, 13)):  # teeth that show when the mouth is shut
            x = at(wide, s) * .985; z = at(lip, s); d = -1 if i % 3 != 1 else 1; l = .0075 if i in (3, 8) else .0052; q = np.array([sg * x * (.98 if d < 0 else 1), .5 - s, z - d * .0012]); b.hard.tube([q, q + [sg * .0006, 0, d * l * .6], q + [0, 0, d * l]], [(0, .0016), (.6, .0011), (1, .0003)], tooth, nu=6, nv=5, share=.002)
        for name, root, elbow, wrist, foot, r, toes, beat in (('front', (.046, .5 - .222, -.02), (.083, .5 - .25, -.034), (.094, .5 - .277, -.064), (.1, .5 - .294, -.072), .0145, 5, 0.), ('hind', (.041, .5 - .425, -.012), (.084, .5 - .425, -.028), (.095, .5 - .482, -.048), (.103, .5 - .515, -.06), .0195, 4, PI)):
            R, E, W, F = [np.array(q) * [sg, 1, 1] for q in (root, elbow, wrist, foot)]; h = b.joint(name + 'hip' + str(sg), R, (0, 0, 1), amp=.13, phase=beat + (0 if sg > 0 else PI), bias=-sg * .5, rest=-sg * .1); k = b.joint(name + 'knee' + str(sg), E, (sg, 0, 0), h, amp=.12, phase=beat + .8, bias=-.35, rest=0)
            b.loft([R - (E - R) * .5, R, E, W, F], [(0, r * .9), (.25, r * 1.15), (.5, r * .82), (.75, r * .62), (1, r * .75)], [(0, r * .9), (.3, r), (.55, r * .8), (.8, r * .55), (1, r * .36)], move=[(.24, .42, h), (.52, .68, k)], tag='leg', nu=22, nv=48)
            d = (F - W) / np.linalg.norm(F - W); d = d * [1, 1, .35] + [sg * .18, 0, 0]; d /= np.linalg.norm(d); side_ = np.array([d[1], -d[0], 0]) * sg
            for i in range(toes):
                a = (i / (toes - 1) - .5) * 1.25; e = d * math.cos(a) + side_ * math.sin(a); l = r * (2.0 if name == 'front' else 2.35) * (1 - .22 * abs(a)); q = F - d * r * .3; tip = q + e * l + [0, 0, -.004]
                b.loft([q, (q + tip) / 2 + [0, 0, .0015], tip], [(0, r * .3), (.6, r * .24), (1, r * .17)], [(0, r * .28), (1, r * .16)], move=[(-2, -1, k)], tag='leg', nu=12, nv=18)
                if i < 3 or toes == 4 and i < 3: b.hard.tube([tip - e * .002, tip + e * .005, tip + e * .0095 + [0, 0, -.003]], [(0, r * .16), (.5, r * .11), (1, .0003)], claw, nu=6, nv=6, share=.003)
            if name == 'hind': b.loft([F - d * .003, F + d * r * .8, F + d * r * 1.45], [(0, r * .7), (.6, r * 1.15), (1, r * 1.2)], [(0, .0032), (1, .0014)], move=[(-2, -1, k)], tag='leg', nu=16, nv=20, up=(0, 0, 1))
    return b.build('morelets-crocodile', paint, voxel=.0026, soft=2, relief=bump, bump=1.5, rough=.55)


@life('mesoamerican-slider')
def _():
    # Trachemys venusta: a domed oval shell with rings like eyes on every plate, yellow stripes on the head, neck and legs, and webbed feet with claws.
    b = Body(); y0, y1 = .24, -.4; L = y0 - y1; W = [(0, .055), (.05, .125), (.15, .185), (.32, .225), (.52, .242), (.7, .24), (.84, .205), (.94, .14), (1, .06)]; top = [(0, .012), (.08, .05), (.22, .1), (.42, .134), (.6, .132), (.78, .096), (.92, .042), (1, .004)]; low = [(0, -.022), (.1, -.05), (.3, -.062), (.7, -.06), (.9, -.036), (1, -.016)]
    H, C = between(top, low); t = np.linspace(0, 1, 44); b.loft([(0, y0 - L * k, z) for k, z in zip(t, curve(C, t))], list(zip(t, curve(W, t))), list(zip(t, curve(H, t))), tag='shell', nu=60, nv=110, power=2.15)
    b.loft([(0, y0 - L * k, -.022 + .01 * abs(k - .5)) for k in t], [(k, float(v) * 1.045) for k, v in zip(t, curve(W, t))], [(0, .007), (.5, .011), (1, .006)], tag='shell', nu=60, nv=110)  # the rim
    j = b.joint('head', (0, y0 - .01, -.005), (1, 0, 0), amp=.05, phase=.6, rest=.1); n0 = np.array([0, y0, 0])
    b.loft([(0, .16, -.012), (0, .25, -.004), (0, .33, .012), (0, .385, .02), (0, .44, .019), (0, .485, .012)], [(0, .07), (.25, .05), (.45, .036), (.62, .041), (.78, .042), (.9, .027), (1, .009)], [(0, .036), (.25, .038), (.45, .031), (.62, .034), (.78, .035), (.9, .023), (1, .01)], move=[(.25, .5, j)], tag='head', nu=36, nv=70)
    yellow, orange, skin_, olive, brown, line, plate = [hexc(c) for c in ('#c9a83c', '#cf822c', '#272a22', '#454629', '#33291b', '#9a8240', '#cf9a40')]
    vert = [(-.02, .09), (.09, .29), (.29, .5), (.5, .71), (.71, .9)]; cost = [.06, .3, .54, .77, .97]
    def cells_(p):
        """Which plate of the shell a point is on: the distance to its edge, and how far it is from its middle."""
        s = (y0 - p[..., 1]) / L; w = np.maximum(curve(W, np.clip(s, 0, 1)), .02); x = np.abs(p[..., 0]) / w; edge = np.full(s.shape, 9.); r = np.zeros(s.shape); X = np.abs(p[..., 0]); mid = .066 + .012 * np.cos((s - .19) * 2 * PI / .21)
        for a, e in ((.02, .2), (.2, .41), (.41, .62), (.62, .8), (.8, .97)):
            m = (s >= a) & (s < e) & (X < mid); edge = np.where(m, np.minimum(np.minimum(s - a, e - s) * L, mid - X), edge); r = np.where(m, np.hypot((s - (a + e) / 2) / (e - a), X / mid * .5) * 2, r)
        for a, e in zip(cost, cost[1:]):
            m = (s >= a) & (s < e) & (X >= mid) & (x < .86); edge = np.where(m, np.minimum(np.minimum(s - a, e - s) * L, np.minimum(X - mid, (.86 - x) * w)), edge); u = (X - mid) / np.maximum(.86 * w - mid, .01); r = np.where(m, np.hypot((s - (a + e) / 2) / (e - a), (u - .5) * .9) * 2, r)
        rim = x >= .86; g = np.arctan2(p[..., 0], p[..., 1] - (y0 + y1) / 2) * 12.5 / PI; f = np.abs(g % 1 - .5); edge = np.where(rim, np.minimum((.5 - f) * .05, (x - .86) * w), edge); r = np.where(rim, np.hypot(f * 2, (x - .95) * 7), r); return np.clip(edge, 0, .05), r, rim
    def stripes(p, k, width=.3): return 1 - sstep(width * .7, width, np.abs((k % 1) - .5) * 2)
    def shellness(p):
        d, _ = b.near(p, 'shell'); o = np.minimum(b.near(p, 'head')[0], b.near(p, 'leg')[0]); o = np.minimum(o, b.near(p, 'tail')[0]); return sstep(-.1, .1, o - d)
    def paint(p, n):
        e, r, rim = cells_(p); v = fbm(p, 9, 3, 3); c = mix(np.broadcast_to(olive, p.shape), brown, sstep(.35, .7, v)); q = r + (v - .5) * .35
        ring = 1 - sstep(.18, .42, np.abs((q * 2.6) % 1 - .5) * 2 / 1.); c = mix(c, line, ring * (q > .22) * .8); c = mix(c, hexc('#191710'), (1 - sstep(.2, .3, q)) * .8); c = mix(c, yellow, rim * band(r, .55, .1, .12) * .7); c = mix(c, hexc('#15130d'), (1 - sstep(.001, .0032, e)) * .8)
        X, y = p[..., 0], p[..., 1]; under = mix(np.broadcast_to(plate, p.shape), brown, (np.abs(np.sin(26 * np.hypot(X * 1.2, (y + .08) * .55) + 4 * v)) > .82) * band(np.abs(X), .05, .035, .03) * .75); under = mix(under, hexc('#4a3818'), np.exp(-(X / .0018)**2) * .7)
        for k in (.12, .02, -.1, -.2, -.3): under = mix(under, hexc('#4a3818'), np.exp(-((y - k + X * X * .8) / .0018)**2) * .6)
        shell = mix(under, c, sstep(-.25, .05, n[..., 2] + (p[..., 2] + .02) * 9))
        z = p[..., 2]; ang = np.arctan2(np.abs(X), z - .012); hide = np.broadcast_to(skin_, p.shape) * (.8 + .4 * fbm(p, 50, 4))[..., None]; dh = b.near(p, 'head')[0]; on = dh < 1.35
        bars = stripes(p, ang * 2.7 + .35, .2); h = mix(hide, yellow, bars * .9); h = mix(h, orange, np.exp(-((ang - 1.28) / .13)**2) * sstep(.47, .43, y) * .95)
        dl, al = b.near(p, 'leg'); foot = stripes(p, X * np.sign(X) * 26 + y * 9, .19); g = mix(hide, yellow, foot * .75 * (1 - .5 * sstep(.6, .8, al))); hide = np.where(on[..., None], h, g); return mix(hide, shell, shellness(p))
    def bump(p, n):
        e, r, rim = cells_(p); k = shellness(p); sh = sstep(0, .006, e) * .6 + np.abs((r * 5) % 1 - .5) * .12 + fbm(p, 40) * .12; sh = np.where(n[..., 2] > -.3, sh, .6 + fbm(p, 30) * .08); return mix(((1 - np.minimum(cells(p, 75), .7)) * .4)[..., None], sh[..., None], k)[..., 0]
    claw = plain('#26231b', '#4a4230', 80)
    for sg in (1, -1):
        eyeball(b.hard, (sg * .0335, .437, .032), .0125, (sg, .35, .15), '#b9a83c', pupil=.42, white='#20220f')
        for name, root, elbow, wrist, foot, r, wide, amp, ph in (('front', (.11, .15, -.02), (.2, .185, -.028), (.258, .15, -.04), (.3, .108, -.046), .035, .05, .5, 0 if sg > 0 else PI), ('hind', (.12, -.3, -.02), (.195, -.335, -.026), (.225, -.405, -.036), (.25, -.47, -.044), .042, .066, .5, PI if sg > 0 else 0)):
            R, E, w_, F = [np.array(q) * [sg, 1, 1] for q in (root, elbow, wrist, foot)]; h = b.joint(name + str(sg), R, (0, 0, 1), amp=sg * amp, phase=ph, bias=0, rest=0); k = b.joint(name + 'foot' + str(sg), w_, (.6 * sg, 0, .8), h, amp=sg * amp * .8, phase=ph - 1.2, bias=0, rest=0)
            b.loft([R - (E - R) * .5, R, E, w_, F], [(0, r), (.3, r), (.55, r * .8), (.78, r * .78), (1, wide * .8)], [(0, r * .85), (.3, r * .8), (.6, r * .56), (.8, r * .36), (1, r * .2)], move=[(.2, .4, h), (.62, .78, k)], tag='leg', nu=26, nv=50)
            d = (F - w_) / np.linalg.norm(F - w_); s_ = np.array([d[1], -d[0], 0]); b.loft([F - d * .02, F + d * wide * .5, F + d * wide * 1.05], [(0, wide * .72), (.6, wide * 1.0), (1, wide * .95)], [(0, .0075), (1, .003)], move=[(-2, -1, k)], tag='leg', nu=24, nv=24)
            for i in range(5):
                a = (i / 4 - .5) * 1.5; e_ = d * math.cos(a) + s_ * math.sin(a) * sg; q = F + e_ * wide * .15; tip = F + e_ * wide * (1.28 - .18 * abs(a)); b.loft([q, (q + tip) / 2, tip], [(0, .0085), (1, .0058)], [(0, .0082), (1, .005)], move=[(-2, -1, k)], tag='leg', nu=12, nv=16)
                if i < 4 or name == 'front': b.hard.tube([tip - e_ * .004, tip + e_ * .012, tip + e_ * .024 + [0, 0, -.005]], [(0, .0052), (.5, .0036), (1, .0004)], claw, nu=7, nv=6, share=.004)
    b.loft([(0, -.37, -.02), (0, -.44, -.026), (.012, -.49, -.03)], [(0, .024), (.5, .013), (1, .003)], tag='tail', nu=14, nv=20)
    b.hard.tube([(-.026, .455, .006), (0, .488, .006), (.026, .455, .006)], [(0, .0022), (.5, .003), (1, .0022)], plain('#8d7a3a', '#3a3420', 60), nu=6, nv=16, share=.005)
    return b.build('mesoamerican-slider', paint, voxel=.0044, soft=2, relief=bump, bump=1.2, rough=.4)


# --- sponge ---------------------------------------------------------------------------------------------
@life('baikal-branching-sponge', 'z')
def _():
    # Lubomirskia baicalensis: upright green fingers, joined at a crust on the rock, that fork and grow in swollen steps with round tips.
    g = Grown(); r = np.random.default_rng(12)
    def finger(q, d, long, wide, forks):
        q = np.array(q, float); d = np.array(d, float); step = .042; n = max(3, int(long / step)); at = set((np.array(forks) * n).astype(int)) if forks else set()
        for i in range(n):
            k = i / n; w = wide * (1 - .18 * k) * (1 + .17 * math.sin(i * 1.7 + wide * 900)); d = d + r.normal(0, .045, 3) + [0, 0, .07]; d /= np.linalg.norm(d); e = q + d * step; last = i == n - 1; g.rod(q, e, w, wide * (1 - .18 * (i + 1) / n) * (1 + .17 * math.sin((i + 1) * 1.7 + wide * 900)) * (.86 if last else 1), tip=last)
            if i in at: a = r.uniform(0, 2 * PI); o = np.array([math.cos(a), math.sin(a), .55]); finger(e, o / np.linalg.norm(o), long * (1 - k) * r.uniform(.75, 1.05), wide * .92, None)
            q = e
    for i in range(11):
        a = i * 2.4; R = .035 + .042 * math.sqrt(i); base = (math.cos(a) * R, math.sin(a) * R, .02); lean = R * 2.1; finger(base, (math.cos(a) * lean, math.sin(a) * lean, 1), [.93, .84, .78, .9, .62, .72, .8, .5, .66, .74, .45][i], r.uniform(.034, .042), [[.3], [.45], [.25, .6], [.55], None, [.3], [.4], None, [.35], [.5], None][i])
    for i in range(16): a = i * 2.4; R = .05 + .16 * math.sqrt(i / 16); g.rod((math.cos(a) * R * .5, math.sin(a) * R * .5, .012), (math.cos(a) * R, math.sin(a) * R, .006), .035, .022)
    leaf, deep, tip = hexc('#4a7d2c'), hexc('#24451d'), hexc('#7fa650')
    def paint(p, n, near):
        z = p[..., 2] - p[..., 2].min(); c = mix(np.broadcast_to(deep, p.shape), leaf, sstep(.0, .5, z + (fbm(p, 6, 2) - .5) * .3)); c = mix(c, tip, (1 - sstep(.02, .13, near)) * .6); pores = 1 - sstep(.1, .24, cells(p, 42, 3)); c = c * (1 - .28 * pores)[..., None]
        return mix(c, hexc('#8f8a62'), sstep(.6, .75, fbm(p, 11, 7)) * (1 - sstep(.1, .3, z)) * .5) * (.84 + .32 * fbm(p, 90, 4))[..., None]
    return g.build('baikal-branching-sponge', paint, voxel=.0085, faces=8400, bump=(70, 1.1), rough=.85, size=1024, soft=2, relief=lambda p, n: 1 - (1 - sstep(.08, .26, cells(p, 42, 3))) * .7 + fbm(p, 110, 2) * .5, less=((2300, 512), (620, 256)))


# --- cave formations ------------------------------------------------------------------------------------
def lump(b, r, z0, z1, at=(0, 0), nu=72, nv=150, lean=(0, 0)):
    """A solid of stone: r(angle, height from 0 to 1) is its half width."""
    a = np.linspace(0, 2 * PI, nu, endpoint=False); k = np.linspace(0, 1, nv); A, K = np.meshgrid(a, k, indexing='ij'); R = np.maximum(r(A, K), .0015); x = at[0] + lean[0] * K**1.3; y = at[1] + lean[1] * K**1.3; z = z0 + (z1 - z0) * K
    P = np.stack([x + np.cos(A) * R, y + np.sin(A) * R, z], -1); v = np.concatenate([P.reshape(-1, 3), [(at[0], at[1], z0 - .002), (at[0] + lean[0], at[1] + lean[1], z1 + .002)]]); f = []
    for i in range(nu):
        j = (i + 1) % nu; f += [(i * nv + m, j * nv + m, j * nv + m + 1, i * nv + m + 1) for m in range(nv - 1)] + [(nu * nv, j * nv, i * nv), (nu * nv + 1, i * nv + nv - 1, j * nv + nv - 1)]
    b.pieces.append(dict(v=v, f=f, C=P[0, :1], t=np.zeros(1), w=np.ones(1), h=np.ones(1), X=np.eye(3)[:1], Z=np.eye(3)[2:], move=None, tag=None))


def drip(p, scale=1.): q = p * np.array([1, 1, .22]) * scale; return fbm(q, 26, 5, 4)


def calcite(base='#bda97e', pale='#e2d5b3', stain='#86602f', silt='#8f8468'):
    """Limestone laid down by dripping water: cream and brown runs, with silt on whatever faces up."""
    B, P, T, G = [hexc(c) for c in (base, pale, stain, silt)]
    def f(p, n):
        run = drip(p); c = mix(np.broadcast_to(B, p.shape), P, sstep(.45, .7, run)); c = mix(c, T, sstep(.47, .68, fbm(p * np.array([1, 1, .4]), 7, 9, 3)) * .7); c = mix(c, G, sstep(.35, .85, n[..., 2]) * .6)
        return c * (.82 + .36 * fbm(p, 70, 4, 3))[..., None]
    return f


def stone(p, n): return drip(p) * .9 + (1 - np.minimum(cells(p, 38, 2), .7)) * .5 + fbm(p, 90, 3) * .3


def knobs(seed, steps, deep=.2):
    """The uneven steps of a stalagmite, which grew at a different speed each century."""
    r = np.random.default_rng(seed); at = np.sort(r.uniform(.1, .97, steps)); size = r.uniform(.4, 1, steps); turn = r.uniform(0, 6, steps)
    return lambda A, K: 1 + deep * sum(h * np.exp(-((K - q - .012 * np.sin(A * 2 + t)) / .028)**2) * (.8 + .35 * np.sin(A + t)) for q, h, t in zip(at, size, turn))


@life('stalagmite', 'z')
def _():
    # A group of stalagmites on one mound: thick, with rounded tops and swollen steps, as water splashed and built them up.
    from life.parts import LIGHT
    b = Body(); ends = lambda K: np.sqrt(np.clip(1 - np.clip((K - .955) / .047, 0, 1)**2, 0, 1))
    for i, (x, y, h, w, lx, ly) in enumerate(((0, 0, 1., .078, .012, -.01), (.17, .06, .62, .062, .015, .01), (-.14, .1, .47, .058, -.01, .012), (.05, -.17, .36, .054, .006, -.012), (-.13, -.1, .24, .05, -.01, 0), (.2, -.1, .19, .045, .01, 0))):
        n = knobs(i + 3, 6 + int(h * 7)); lump(b, lambda A, K, w=w, h=h, n=n, i=i: w * (1.5 * np.exp(-K * h / .1) + 1.02 - .4 * K) * n(A, K) * (1 + .07 * np.sin(A * 3 + i) + .04 * np.sin(A * 7 + K * 9)) * ends(K), -.02, h, (x, y), lean=(lx, ly))
    lump(b, lambda A, K: (.36 + .04 * np.sin(A * 3 + 1) + .025 * np.sin(A * 7)) * np.sqrt(np.clip(1 - K**1.3, 0, 1)), -.03, .11, (.02, 0), nv=60)
    return b.build('stalagmite', calcite(), voxel=.0085, soft=2, relief=stone, bump=1.6, rough=.7, faces=LIGHT[0], sizes=LIGHT[1])


@life('cave-column', 'z')
def _():
    # A stalactite and a stalagmite that met: a pillar with a narrow waist, a fluted skirt under the roof with small stalactites, and a wide knobbly foot.
    from life.parts import LARGE
    b = Body(); r = np.random.default_rng(8); n = knobs(21, 30, .15); a0 = r.uniform(0, 6, 5)
    def shaft(A, K):
        flute = .11 * np.abs(np.sin(A * 6 + a0[0] + 2 * np.sin(K * 5))) + .06 * np.sin(A * 11 + K * 6 + a0[1]) + .08 * np.sin(A * 3 + a0[2] - K * 3); w = curve([(0, .098), (.05, .074), (.14, .056), (.3, .045), (.47, .035), (.56, .031), (.66, .037), (.8, .047), (.91, .062), (.965, .085), (1, .125)], K.ravel()).reshape(K.shape); return w * (.93 + flute * (.5 + .9 * K)) * n(A, K)
    lump(b, shaft, 0, 1, nu=110, nv=420, lean=(.012, .008))
    for i in range(30):  # small stalactites that hang round the top
        a = i * 2.4; R = .045 + .075 * math.sqrt(r.uniform(.15, 1)); h = r.uniform(.05, .2) * (1 - R * 3); w = r.uniform(.005, .0095); lump(b, lambda A, K, w=w, i=i: w * (.22 + .78 * K**.7) * (1 + .12 * np.sin(K * 40 + i)), 1 - h, 1, (.012 + math.cos(a) * R, .008 + math.sin(a) * R), nu=12, nv=40)
    for i, (a, R, h, w) in enumerate(((.4, .1, .17, .021), (1.5, .085, .1, .018), (2.7, .105, .23, .022), (3.6, .09, .08, .017), (4.6, .11, .13, .02), (5.6, .095, .06, .018))):
        m = knobs(i + 40, 7); lump(b, lambda A, K, w=w, m=m: w * (1.25 - .55 * K) * m(A, K) * np.sqrt(np.clip(1 - np.clip((K - .9) / .102, 0, 1)**2, 0, 1)), -.01, h, (math.cos(a) * R, math.sin(a) * R), nu=30, nv=70)
    lump(b, lambda A, K: (.15 + .016 * np.sin(A * 4) + .01 * np.sin(A * 9)) * np.sqrt(np.clip(1 - K**1.2, 0, 1)), -.012, .045, nv=40)
    return b.build('cave-column', calcite('#b5a076', '#dfd1ae', '#7d5a30'), voxel=.0032, soft=2, relief=lambda p, n: drip(p, 2.) * .9 + (1 - np.minimum(cells(p, 85, 2), .7)) * .5, bump=2., rough=.7, faces=LARGE[0], sizes=LARGE[1])


@life('flowstone-curtain', 'z')
def _():
    # Thin folded sheets of calcite that grew down from the roof, with bands of brown and cream along their lower edge, and small stalactites.
    b = Body(); r = np.random.default_rng(4); cream, amber, rust = hexc('#d8c79d'), hexc('#ad7c42'), hexc('#6f4526')
    def curtain(x0, x1, y, long, seed, wave, thick=.0075):
        q = np.random.default_rng(seed); ph = q.uniform(0, 6, 6); nu, nv = 74, 26; u = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv); U, V = np.meshgrid(u, v, indexing='ij'); X = x0 + (x1 - x0) * U; fold = wave * (np.sin(U * 2 * PI * 2.2 + ph[0]) + .55 * np.sin(U * 2 * PI * 4.7 + ph[1]) + .2 * np.sin(U * 2 * PI * 9 + ph[4]))
        low = curve(long, U.ravel()).reshape(U.shape) * (1 + .035 * np.sin(U * 2 * PI * 7 + ph[2])) + .008 * np.abs(np.sin(U * PI * 24)); Y = y + fold * (.35 + .65 * V**.7) + .03 * (1 - V)**3 * np.sin(U * 9 + ph[3]); Z = .5 - low * V; T = thick * (1 + 2.6 * (1 - V)**4 + .9 * sstep(.9, .985, V)) * (1 - sstep(.985, 1.001, V) * .75)
        P = np.stack([X, Y, Z], -1); du = np.gradient(P, axis=0); N = np.cross(du, np.broadcast_to([0, 0, 1.], P.shape)); N /= np.linalg.norm(N, axis=-1, keepdims=True); G = np.concatenate([P + N * T[..., None], (P - N * T[..., None])[:, ::-1]], 1)
        end = np.broadcast_to(P[:1], P[:1].shape); G = np.concatenate([np.concatenate([end, end[:, ::-1]], 1), G, np.concatenate([P[-1:], P[-1:, ::-1]], 1)], 0)
        def paint(p, a, c, y=y):
            w = 1 - np.abs(c * 2 - 1); d = (1 - w) ; run = fbm(p * np.array([1.6, 1.6, .18]), 20, seed, 3); edge = w + (fbm(p, 5, seed) - .5) * .3; k = np.sin(edge * 46) * .5 + .5; e = np.sin(edge * 17 + 1) * .5 + .5
            col = mix(np.broadcast_to(cream, p.shape), amber, sstep(.3, .9, e) * sstep(.3, .75, w) * .6); col = mix(col, rust, sstep(.6, .95, k) * sstep(.55, .85, w) * .5); col = mix(col, cream, sstep(.955, .985, w) * .8); return mix(col, hexc('#a89468'), sstep(.5, .7, run) * .45) * (.86 + .28 * fbm(p, 60, 2))[..., None]
        b.hard.add(G, paint, .3, lambda p, a, c: fbm(p * np.array([1.5, 1.5, .2]), 26, 3) * .8 + np.sin((1 - np.abs(c * 2 - 1)) * 60) * .1)
    curtain(-.5, .5, 0, [(0, .2), (.1, .34), (.2, .58), (.235, .62), (.26, .4), (.4, .66), (.55, .93), (.595, .97), (.63, .6), (.76, .7), (.83, .74), (.87, .42), (1, .22)], 1, .038)
    curtain(-.4, .34, .13, [(0, .14), (.15, .4), (.3, .56), (.34, .32), (.55, .52), (.72, .72), (.76, .74), (.8, .4), (1, .16)], 2, .03)
    curtain(-.28, .44, -.13, [(0, .14), (.2, .4), (.3, .47), (.34, .24), (.6, .42), (.78, .56), (.82, .3), (1, .12)], 3, .028)
    for i in range(22):
        x = r.uniform(-.45, .45); y = r.uniform(-.17, .17); h = r.uniform(.08, .34) * (1 - abs(x)); w = r.uniform(.009, .02); lump(b, lambda A, K, w=w, i=i: w * (.2 + .8 * K**.8) * (1 + .1 * np.sin(K * 26 + i)), .5 - h, .5, (x, y), nu=12, nv=40)
    lump(b, lambda A, K: .19 * (1 + .12 * np.sin(A * 5) + .06 * np.sin(A * 11)) * (.45 + .55 * K**1.5) / np.sqrt((np.cos(A) * .37)**2 + np.sin(A)**2), .45, .5, nu=90, nv=30)
    return b.build('flowstone-curtain', calcite('#cdb98c', '#e8dcbd'), voxel=.0075, soft=1, relief=stone, bump=1.5, rough=.55, faces=(10500, 3000, 760), sizes=(1024, 512, 128))


@life('hanging-tree-roots', 'z')
def _():
    # Roots of the trees above the cave: a few woody ones and many thin strands, which hang down into the water and fray into fine hairs.
    b = Body(); r = np.random.default_rng(17); bark, red, pale = hexc('#5d4532'), hexc('#7d4e32'), hexc('#a98d68')
    def paint(tone):
        def f(p, a, c): col = mix(np.broadcast_to(bark, p.shape), red, tone); col = mix(col, pale, sstep(.45, .7, fbm(p * np.array([1, 1, .25]), 40, 3)) * .5); col = mix(col, hexc('#6f7a3e'), sstep(.55, .7, fbm(p, 9, 5)) * .35); return col * (.75 + .5 * fbm(p * np.array([1, 1, .2]), 90, 7))[..., None]
        return f
    def root(q, long, wide, wander, tone, nu, nv, spread=0., pts=8):
        q = np.array(q, float); out = np.array([q[0], q[1]]) / (np.hypot(q[0], q[1]) + 1e-6); ph = r.uniform(0, 6, 4); k = np.linspace(0, 1, pts); wander *= min(1, long * 1.5); x = q[0] + out[0] * spread * np.sin(k * PI * .6) + wander * (np.sin(k * 7 + ph[0]) - math.sin(ph[0])) * k**.6; y = q[1] + out[1] * spread * np.sin(k * PI * .6) + wander * (np.sin(k * 6 + ph[1]) - math.sin(ph[1])) * k**.6
        path = np.stack([x, y, q[2] - long * k], -1); b.hard.tube(path, [(0, wide * 1.25), (.12, wide), (.6, wide * .62), (1, wide * .14)], paint(tone), nu=nu, nv=nv, share=.02); return path
    for i in range(9):
        a = i * 2.4; R = .035 + .032 * math.sqrt(i); long = [1., .86, .92, .7, .8, .62, .74, .55, .66][i]; w = [.021, .017, .015, .016, .012, .013, .011, .012, .01][i]; path = root((math.cos(a) * R, math.sin(a) * R, .5), long, w, .03, r.uniform(0, .6), 8, 30, .05, 11)
        for j in range(5): t = r.uniform(.2, .85); q = np.array([np.interp(t, np.linspace(0, 1, 11), path[:, c]) for c in range(3)]); left = q[2] + .5; root(q, min(left, r.uniform(.15, .42)), w * .32, .035, r.uniform(.2, 1), 5, 13, .03)
        for j in range(4): q = path[-1] + [0, 0, .05]; root(q, max(.02, min(q[2] + .5, r.uniform(.05, .13))), w * .2, .03, 1., 4, 8, .02, 5)
    for i in range(44): a = r.uniform(0, 2 * PI); R = .15 * math.sqrt(r.uniform(.02, 1)); root((math.cos(a) * R, math.sin(a) * R, .5), r.uniform(.25, .9), r.uniform(.0028, .0055), .025, r.uniform(0, 1), 5, 15, .03)
    lump(b, lambda A, K: (.17 + .02 * np.sin(A * 5) + .012 * np.sin(A * 9)) * np.sqrt(np.clip(K, .002, 1)), .455, .5, nu=60, nv=16)
    skin_ = lambda p, n: mix(np.broadcast_to(hexc('#6b5a42'), p.shape), hexc('#4d4a2f'), fbm(p, 20, 2)) * (.7 + .5 * fbm(p, 60, 3))[..., None]
    return b.build('hanging-tree-roots', skin_, voxel=.007, soft=1, relief=stone, bump=1.4, rough=.85, faces=(11500, 3600, 950), sizes=(1024, 512, 128))

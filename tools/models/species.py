"""Every animal that is built from a profile. Proportions follow published photographs and descriptions."""
import math
import numpy as np
from lib import Grown, curve, Model, skin, fin_paint, plain, dots, hexc, mix, sstep, fbm, cells, noise

PI = math.pi
S = {}


def species(*names):
    def w(f):
        for n in names: S[n] = f
        return f
    return w


def fish(name, W, H, top, belly, tail, dorsal, anal=None, pect=(0.27, 0.36, 1.75, 0.11, 0.05), pelvic=None, fincol=None, fintip=None, eye=(0.09, 1.15, 0.014, '#c9a227'), bump=('scales', 60, 1.0),
         rough=0.38, C=((0, 0), (1, 0)), extra=None, tailpaint=None, power=2.0, glow=None, white=False, **sk):
    """W and H are half width and half height along the body; tail = (span, [(a, length)])."""
    m = Model(); fc = fincol or top
    m.body(list(W), list(H), list(C), skin(top, belly, **sk), power=power, glow=glow)
    fp = fin_paint(fc, fintip)
    if tail: m.tail(0.965, tail[0], list(tail[1]), tailpaint or fp)
    for d in dorsal or []:
        m.fin(d[0], d[1], 0, d[2], d[3] if len(d) > 3 else [(0, 0.02), (1, 0.05)], fp)
    for d in anal or []:
        m.fin(d[0], d[1], PI, d[2], d[3] if len(d) > 3 else [(0, 0.02), (1, 0.05)], fp)
    if pect:
        a0, a1, ang, ln, sw = pect[:5]
        m.fin(a0, a1, ang, [(0, ln * 0.75), (0.35, ln), (1, ln * 0.35)], [(0, sw), (1, sw * 0.6)], fp, mirror=True, out=pect[5] if len(pect) > 5 else ang)
    if pelvic: m.fin(pelvic[0], pelvic[1], 2.75, [(0, pelvic[2]), (1, pelvic[2] * 0.4)], [(0, 0.05), (1, 0.02)], fp, mirror=True)
    if eye: m.eyes(*eye, white=white)
    if extra: extra(m, fp)
    return m.build(name, *bump, rough=rough)


FORK = lambda l, n=0.35: [(0, l), (0.25, l * 0.72), (0.5, l * n), (0.75, l * 0.72), (1, l)]
ROUND = lambda l: [(0, l * 0.62), (0.25, l * 0.92), (0.5, l), (0.75, l * 0.92), (1, l * 0.62)]
SHARK = lambda l: [(0, l), (0.2, l * 0.72), (0.45, l * 0.3), (0.7, l * 0.32), (0.88, l * 0.5), (1, l * 0.46)]
FLUKE = lambda l: [(0, l), (0.2, l * 0.95), (0.42, l * 0.72), (0.5, l * 0.52), (0.58, l * 0.72), (0.8, l * 0.95), (1, l)]
SLIM = ((0, 0.004), (0.08, 0.03), (0.3, 0.055), (0.6, 0.045), (0.88, 0.014), (1, 0.008))
DEEPH = ((0, 0.01), (0.1, 0.09), (0.35, 0.17), (0.65, 0.13), (0.9, 0.04), (1, 0.035))
OVALH = ((0, 0.01), (0.1, 0.065), (0.35, 0.115), (0.65, 0.09), (0.9, 0.034), (1, 0.03))
SPINY = [(0, 0.03), (0.15, 0.07), (0.5, 0.075), (0.85, 0.07), (1, 0.02)]


# --- bony fish ---------------------------------------------------------------------------------------
simple = {
    'garibaldi': dict(W=SLIM, H=DEEPH, top='#ff6a12', belly='#ff8a1e', tail=(.13, FORK(.17, .6)), dorsal=[(.28, .86, [(0, .04), (.3, .06), (.75, .13), (1, .03)])], anal=[(.6, .87, [(0, .05), (.5, .12), (1, .03)])], pelvic=(.33, .39, .13), eye=(.12, 1.1, .018, '#e8c34a')),
    'california-sheephead': dict(W=((0, .01), (.1, .05), (.3, .07), (.6, .055), (.9, .02), (1, .018)), H=((0, .02), (.08, .1), (.25, .14), (.6, .12), (.9, .045), (1, .042)), top='#c2412f', belly='#c9574a', tail=(.09, ROUND(.13)), dorsal=[(.28, .88, SPINY)], anal=[(.6, .88, [(0, .04), (.6, .07), (1, .02)])], pelvic=(.32, .37, .1), fincol='#2a2224', patches=[('#1c191c', 0, .27, 0, 3.2), ('#1c191c', .68, 1, 0, 3.2), ('#f1ece4', .0, .1, 2.1, 3.2)], eye=(.13, .95, .014, '#d24a2c')),
    'shanny': dict(W=((0, .02), (.06, .05), (.2, .062), (.5, .042), (.9, .014), (1, .01)), H=((0, .02), (.06, .058), (.2, .075), (.5, .058), (.9, .026), (1, .02)), top='#5d5a36', belly='#a7a377', tail=(.045, ROUND(.09)), dorsal=[(.2, .97, [(0, .04), (.45, .05), (.52, .03), (.7, .055), (1, .03)])], anal=[(.48, .96, [(0, .03), (1, .03)])], pect=(.2, .3, 1.8, .13, .07), pelvic=(.17, .2, .08), mottle=.6, spots=('#2f301c', 22, .42, 'top'), bump=('skin', 90, .5), eye=(.08, .6, .02, '#b5452e'), rough=.25),
    'vent-eelpout': dict(W=((0, .01), (.06, .03), (.2, .034), (.6, .02), (1, .003)), H=((0, .01), (.06, .03), (.2, .044), (.6, .032), (1, .004)), top='#c9b7ad', belly='#e4d8d0', tail=None, dorsal=[(.18, .99, [(0, .012), (.3, .024), (1, .006)], [(0, 0), (1, 0)])], anal=[(.42, .99, [(0, .012), (.3, .02), (1, .006)], [(0, 0), (1, 0)])], pect=(.17, .22, 1.7, .07, .03), bump=('skin', 90, .5), eye=(.05, .8, .008, '#777777')),
    'grey-snapper': dict(W=SLIM, H=OVALH, top='#6f6a62', belly='#c9b9ad', tail=(.11, FORK(.14, .7)), dorsal=[(.3, .85, SPINY)], anal=[(.64, .82, [(0, .05), (.4, .07), (1, .02)])], pelvic=(.33, .38, .1), fincol='#7d6f66', eye=(.12, 1.0, .016, '#b98a3a')),
    'polar-cod': dict(W=SLIM, H=((0, .01), (.1, .06), (.3, .078), (.6, .05), (.9, .014), (1, .012)), top='#6d6252', belly='#dcdad2', tail=(.07, FORK(.1, .45)), dorsal=[(.27, .4, [(0, .06), (.3, .07), (1, .01)]), (.45, .62, [(0, .05), (1, .01)]), (.68, .88, [(0, .045), (1, .01)])], anal=[(.42, .6, [(0, .05), (1, .01)]), (.67, .87, [(0, .045), (1, .01)])], pelvic=(.23, .26, .08), spots=('#3f382d', 34, .3, 'top'), bump=('skin', 90, .4), eye=(.09, 1.0, .02, '#c8c3b2'), rough=.25),
    'king-angelfish': dict(W=SLIM, H=((0, .02), (.1, .12), (.35, .22), (.65, .19), (.9, .055), (1, .05)), top='#1c2c5c', belly='#24376b', tail=(.13, FORK(.15, .75)), dorsal=[(.25, .9, [(0, .02), (.6, .1), (.9, .2), (1, .05)], [(0, .03), (.8, .12), (1, .08)])], anal=[(.55, .9, [(0, .03), (.8, .18), (1, .05)], [(0, .03), (.8, .1), (1, .08)])], pelvic=(.36, .41, .14), fincol='#f08a1c', bands=('#f4f2ea', [.44], .014), eye=(.12, 1.1, .015, '#e59a2a')),
    'mariana-snailfish': dict(W=((0, .03), (.08, .075), (.22, .085), (.45, .045), (.8, .014), (1, .003)), H=((0, .025), (.08, .066), (.22, .085), (.45, .06), (.8, .026), (1, .004)), top='#efd3cc', belly='#f8e8e3', tail=None, dorsal=[(.28, .99, [(0, .02), (.4, .03), (1, .006)], [(0, 0), (1, 0)])], anal=[(.36, .99, [(0, .015), (.4, .026), (1, .006)], [(0, 0), (1, 0)])], pect=(.2, .32, 1.8, .13, .08), bump=('skin', 60, .3), eye=(.1, .85, .007, '#111111'), rough=.18),
    'red-bellied-piranha': dict(W=((0, .02), (.1, .055), (.35, .065), (.7, .04), (.92, .015), (1, .013)), H=((0, .04), (.08, .13), (.35, .21), (.65, .17), (.92, .045), (1, .042)), top='#5b6a70', belly='#c8371f', tail=(.14, FORK(.15, .65)), dorsal=[(.45, .62, [(0, .09), (.3, .12), (1, .03)])], anal=[(.6, .9, [(0, .11), (.3, .1), (1, .03)])], pelvic=(.45, .49, .06), fincol='#4a3b3b', spots=('#d8dde0', 30, .2, 'top'), eye=(.11, 1.0, .02, '#d2352a'), line=-.1),
    'silver-arowana': dict(W=((0, .01), (.1, .035), (.4, .04), (.9, .015), (1, .01)), H=((0, .02), (.08, .055), (.4, .085), (.8, .07), (1, .02)), top='#8a948e', belly='#d8ddd6', tail=(.035, ROUND(.06)), dorsal=[(.62, .98, [(0, .04), (.5, .055), (1, .03)])], anal=[(.5, .98, [(0, .04), (.6, .065), (1, .03)])], pect=(.2, .25, 2.2, .16, .1), fincol='#8b8f80', bump=('scales', 26, 1.6), eye=(.06, .75, .016, '#c7b58a'), rough=.22),
    'tambaqui': dict(W=((0, .02), (.1, .06), (.35, .075), (.7, .05), (.92, .018), (1, .016)), H=((0, .03), (.08, .12), (.35, .2), (.65, .17), (.92, .045), (1, .042)), top='#5e5a36', belly='#1e1b14', tail=(.13, FORK(.15, .6)), dorsal=[(.48, .66, [(0, .08), (.3, .1), (1, .03)])], anal=[(.68, .9, [(0, .07), (1, .02)])], pelvic=(.42, .46, .07), fincol='#1d1a15', eye=(.1, 1.1, .014, '#8a7a3a')),
    'golomyanka': dict(W=((0, .02), (.08, .05), (.22, .055), (.6, .03), (.92, .01), (1, .008)), H=((0, .015), (.08, .05), (.22, .062), (.6, .042), (.92, .014), (1, .012)), top='#e9c3bb', belly='#f6ded8', tail=(.06, ROUND(.08)), dorsal=[(.28, .4, [(0, .03), (1, .01)]), (.44, .92, [(0, .04), (1, .02)])], anal=[(.46, .92, [(0, .04), (1, .02)])], pect=(.24, .32, 1.7, .27, .16), bump=('skin', 70, .3), eye=(.08, .9, .013, '#222222'), rough=.15),
    'omul': dict(W=SLIM, H=((0, .008), (.1, .05), (.35, .08), (.65, .062), (.92, .02), (1, .018)), top='#5e6f6a', belly='#e4e9e6', tail=(.1, FORK(.13, .4)), dorsal=[(.42, .54, [(0, .08), (1, .02)]), (.78, .81, [(0, .03), (1, .02)])], anal=[(.72, .82, [(0, .05), (1, .015)])], pelvic=(.48, .52, .06), eye=(.07, 1.1, .015, '#d5cfae'), rough=.2),
    'baikal-sculpin': dict(W=((0, .03), (.07, .085), (.18, .1), (.4, .055), (.9, .015), (1, .012)), H=((0, .02), (.07, .055), (.18, .075), (.4, .06), (.9, .02), (1, .016)), top='#6a5b3c', belly='#cfc4a0', tail=(.055, ROUND(.1)), dorsal=[(.26, .46, [(0, .04), (.5, .055), (1, .02)]), (.5, .9, [(0, .05), (.5, .065), (1, .03)])], anal=[(.52, .88, [(0, .035), (1, .025)])], pect=(.22, .34, 1.65, .16, .08), fincol='#c9a13a', mottle=.8, bump=('warts', 60, .7), bands=('#3f3422', [.36, .56, .76], .03), eye=(.1, .55, .017, '#c79a3a')),
    'cuckoo-wrasse': dict(W=SLIM, H=((0, .008), (.1, .06), (.3, .09), (.65, .08), (.92, .036), (1, .034)), top='#f07a2a', belly='#f6b36a', tail=(.075, ROUND(.12)), dorsal=[(.28, .9, SPINY)], anal=[(.58, .9, [(0, .04), (.6, .06), (1, .02)])], pelvic=(.32, .36, .09), fincol='#f0a22a', fintip='#2b6cf0', stripes=('#1d4fd8', 5, .28, .0, .92), eye=(.11, 1.0, .013, '#e25a2a')),
    'mexican-blind-brotula': dict(W=((0, .02), (.07, .05), (.25, .052), (.7, .022), (1, .004)), H=((0, .015), (.07, .05), (.25, .07), (.7, .04), (1, .006)), top='#eec4b8', belly='#f7dcd3', tail=None, dorsal=[(.3, .99, [(0, .02), (.4, .032), (1, .01)], [(0, 0), (1, .01)])], anal=[(.45, .99, [(0, .02), (.4, .03), (1, .01)], [(0, 0), (1, .01)])], pect=(.22, .28, 1.7, .1, .05), bump=('skin', 60, .3), eye=None, rough=.2),
    'mexican-tetra': dict(W=SLIM, H=OVALH, top='#7d8a7a', belly='#e3e7e0', tail=(.12, FORK(.15, .45)), dorsal=[(.45, .56, [(0, .1), (1, .03)])], anal=[(.62, .86, [(0, .08), (1, .02)])], pelvic=(.42, .46, .07), fincol='#c4a86a', bands=('#30363a', [.93], .03), eye=(.1, 1.15, .024, '#e2b13c'), rough=.2),
    'mayan-cichlid': dict(W=SLIM, H=DEEPH, top='#8b7a4a', belly='#d98a6a', tail=(.09, ROUND(.13)), dorsal=[(.28, .88, SPINY)], anal=[(.58, .87, [(0, .04), (.7, .09), (1, .02)])], pelvic=(.33, .38, .12), fincol='#a85a4a', bands=('#4a3f28', [.3, .41, .52, .63, .74, .84], .02), eye=(.12, 1.05, .017, '#d2352a')),
    'mahi-mahi': dict(W=SLIM, H=((0, .05), (.05, .115), (.2, .125), (.5, .09), (.9, .02), (1, .017)), top='#1a7f6a', belly='#e6c92e', tail=(.17, FORK(.24, .22)), dorsal=[(.06, .93, [(0, .04), (.2, .1), (.6, .07), (1, .03)])], anal=[(.5, .93, [(0, .045), (1, .025)])], pelvic=(.23, .27, .12), fincol='#1d4a8f', spots=('#1f5fae', 20, .3, 'all'), eye=(.09, 1.35, .012, '#d8d29a'), rough=.22, line=.0),
    'wahoo': dict(W=((0, .003), (.1, .025), (.35, .045), (.7, .03), (.94, .01), (1, .009)), H=((0, .005), (.1, .035), (.35, .062), (.7, .045), (.94, .012), (1, .011)), top='#1f3f63', belly='#c9d3d6', tail=(.12, FORK(.1, .3)), dorsal=[(.25, .6, [(0, .04), (1, .025)]), (.63, .72, [(0, .05), (1, .01)])], anal=[(.65, .74, [(0, .05), (1, .01)])], pelvic=(.28, .31, .04), bands=('#16507e', [.24, .31, .38, .45, .52, .59, .66, .73, .8], .012), eye=(.11, 1.2, .009, '#c9c9b0'), rough=.18),
    'bigeye-trevally': dict(W=SLIM, H=((0, .015), (.1, .1), (.35, .15), (.65, .1), (.92, .018), (1, .015)), top='#7f96a3', belly='#e4eaec', tail=(.16, FORK(.18, .25)), dorsal=[(.3, .42, [(0, .04), (.5, .06), (1, .02)]), (.48, .9, [(0, .11), (.15, .06), (1, .015)])], anal=[(.52, .9, [(0, .1), (.15, .05), (1, .015)])], pect=(.3, .34, 1.8, .2, .15), eye=(.1, 1.15, .024, '#c8b45a'), rough=.18),
    'sailfish': dict(W=((0, .002), (.2, .006), (.27, .02), (.45, .034), (.75, .022), (.95, .008), (1, .007)), H=((0, .002), (.2, .006), (.27, .028), (.45, .055), (.75, .036), (.95, .01), (1, .009)), top='#14335f', belly='#cfd8dc', tail=(.13, FORK(.12, .22)), dorsal=[(.33, .8, [(0, .06), (.12, .15), (.5, .17), (.8, .12), (1, .01)], [(0, .03), (1, .05)])], anal=[(.68, .74, [(0, .05), (1, .01)])], pect=(.37, .4, 1.9, .13, .09), pelvic=(.38, .39, .17), fincol='#1b3a86', bands=('#3a6fa8', [.42, .48, .54, .6, .66, .72], .006), eye=(.28, 1.2, .009, '#cfd0c0'), rough=.18),
    'white-marlin': dict(W=((0, .002), (.2, .007), (.27, .024), (.45, .042), (.75, .026), (.95, .009), (1, .008)), H=((0, .002), (.2, .007), (.27, .034), (.45, .07), (.75, .044), (.95, .011), (1, .01)), top='#173a63', belly='#d8dfe2', tail=(.13, FORK(.12, .22)), dorsal=[(.32, .72, [(0, .08), (.12, .11), (.35, .045), (1, .02)])], anal=[(.64, .72, [(0, .07), (1, .01)])], pect=(.37, .4, 1.9, .14, .09), pelvic=(.38, .39, .08), fincol='#1b3566', eye=(.28, 1.2, .009, '#cfd0c0'), rough=.18),
}

# --- animals in the Encounters ------------------------------------------------------------------------
simple['remora'] = dict(W=((0, .01), (.06, .035), (.2, .05), (.5, .042), (.9, .012), (1, .01)), H=((0, .008), (.06, .024), (.2, .038), (.5, .04), (.9, .014), (1, .012)), top='#5b6468', belly='#6f787b', tail=(.06, ROUND(.08)), dorsal=[(.58, .88, [(0, .05), (.3, .055), (1, .015)])], anal=[(.58, .88, [(0, .05), (.3, .055), (1, .015)])], pect=(.24, .29, 1.6, .1, .05), pelvic=(.27, .31, .07), stripes=('#20282c', 3, .3, .05, .95), eye=(.1, 1.35, .011, '#c9b98a'), rough=.45)
simple['shrimp-goby'] = dict(W=((0, .004), (.025, .03), (.06, .046), (.2, .062), (.5, .048), (.9, .018), (1, .014)), H=((0, .005), (.025, .036), (.06, .058), (.2, .074), (.5, .064), (.9, .032), (1, .028)), top='#e2cfa2', belly='#f3ead2', tail=(.06, ROUND(.13)), dorsal=[(.3, .47, [(0, .07), (.35, .12), (.75, .08), (1, .02)]), (.5, .88, [(0, .05), (.4, .07), (1, .05)])], anal=[(.56, .88, [(0, .04), (.5, .055), (1, .04)])], pect=(.24, .31, 1.75, .13, .06), pelvic=(.25, .29, .08), fincol='#e8cf9a', fintip='#d98f4a', bands=('#a5562c', [.14, .32, .5, .68, .86], .032), bump=('skin', 90, .4), eye=(.085, .55, .021, '#d9b45a'), rough=.3)
simple['cleaner-wrasse'] = dict(W=((0, .006), (.08, .03), (.3, .046), (.65, .036), (.92, .014), (1, .012)), H=((0, .008), (.08, .042), (.3, .07), (.65, .06), (.92, .03), (1, .028)), top='#2f7fe0', belly='#dff0fb', tail=(.06, ROUND(.09)), dorsal=[(.26, .9, SPINY)], anal=[(.55, .9, [(0, .04), (.6, .05), (1, .02)])], pelvic=(.32, .35, .05), fincol='#1c3f8f', patches=[('#0a0f1e', .0, 1.0, .95, 1.6)], eye=(.09, 1.2, .011, '#e0d2a0'), rough=.3)
simple['archerfish'] = dict(W=((0, .006), (.1, .045), (.35, .07), (.65, .05), (.92, .016), (1, .014)), H=((0, .012), (.1, .07), (.35, .15), (.62, .15), (.92, .045), (1, .042)), C=((0, .03), (.35, 0), (1, .02)), top='#8d8f6c', belly='#eef0ea', tail=(.1, FORK(.13, .85)), dorsal=[(.52, .82, [(0, .06), (.25, .09), (1, .03)])], anal=[(.5, .84, [(0, .05), (.4, .07), (1, .03)])], pelvic=(.36, .4, .07), bands=('#15181a', [.2, .37, .55, .74], .035), fincol='#c6b85a', eye=(.13, 1.05, .024, '#d9c46a'), rough=.28)


simple['yellow-tang'] = dict(W=SLIM, H=((0, .01), (.06, .05), (.18, .14), (.4, .24), (.68, .2), (.92, .045), (1, .04)), top='#ffd21a', belly='#ffdc3a', tail=(.16, FORK(.13, .8)), dorsal=[(.22, .9, [(0, .05), (.4, .1), (.8, .12), (1, .03)])], anal=[(.36, .9, [(0, .05), (.4, .09), (.8, .11), (1, .03)])], pelvic=(.33, .37, .07), fincol='#ffcf14', bands=('#fff8e0', [.935], .012), eye=(.14, .95, .02, '#5a4a20'), rough=.35)
simple['hagfish'] = dict(W=((0, .012), (.04, .022), (.3, .027), (.8, .022), (1, .004)), H=((0, .012), (.04, .022), (.3, .029), (.8, .026), (1, .008)), top='#8a6f78', belly='#c9aeb0', tail=None, dorsal=[(.72, .99, [(0, .006), (.6, .016), (1, .012)], [(0, 0), (1, .01)])], anal=[(.8, .99, [(0, .004), (1, .01)], [(0, 0), (1, .01)])], pect=None, eye=None, rough=.25)

@species('flying-fish')
def _():
    m = Model(); m.body([(0, .008), (.1, .045), (.35, .062), (.7, .042), (.93, .012), (1, .01)], [(0, .008), (.1, .045), (.35, .062), (.7, .044), (.93, .014), (1, .012)], [(0, 0), (1, 0)], skin('#1c3f7a', '#e3ebef', line=.05), power=2.4)
    wing = lambda p, a, b: mix(fin_paint('#5f86a8', '#c4dbe6', rays=14)(p, a, b), hexc('#24364a'), .35 * sstep(.5, .9, cells(p, 14, 2)))
    m.fin(.25, .33, 1.35, [(0, .5), (.35, .47), (.8, .3), (1, .16)], [(0, .12), (1, .26)], wing, thick=.006, mirror=True, share=.3, out=1.42, curl=-.03)
    m.fin(.62, .67, 1.9, [(0, .2), (.5, .18), (1, .1)], [(0, .05), (1, .1)], wing, thick=.005, mirror=True, share=.14, out=1.6)
    # The lower lobe of the tail is longer. The fish beats it in the water to keep itself in the air.
    m.tail(.965, .13, [(0, .12), (.25, .09), (.48, .035), (.75, .14), (1, .24)], fin_paint('#33516f')); m.fin(.68, .82, 0, [(0, .07), (1, .02)], [(0, .03), (1, .05)], fin_paint('#7d98aa')); m.fin(.7, .82, PI, [(0, .05), (1, .02)], [(0, .03), (1, .05)], fin_paint('#c6d3d8'))
    m.eyes(.085, 1.2, .024, '#d8dde0', white=True); return m.build('flying-fish', 'scales', 50, .7, rough=.22)


@species('white-spotted-pufferfish')
def _():
    m = Model(); m.body([(0, .02), (.06, .07), (.2, .125), (.4, .13), (.65, .075), (.9, .028), (1, .024)], [(0, .02), (.06, .065), (.2, .115), (.4, .12), (.65, .075), (.9, .03), (1, .028)], [(0, .0), (.4, -.01), (1, .01)], skin('#8d7650', '#e9ebe6', line=.0, soft=.25, spots=('#f3f1e4', 17, .3, 'top')))
    fp = fin_paint('#c9b27a'); m.tail(.965, .06, ROUND(.14), fp); m.fin(.66, .75, 0, [(0, .1), (.5, .11), (1, .05)], [(0, .05), (1, .06)], fp); m.fin(.68, .76, PI, [(0, .09), (.5, .1), (1, .05)], [(0, .05), (1, .06)], fp); m.fin(.36, .44, 1.45, [(0, .07), (.5, .09), (1, .07)], [(0, .02), (1, .04)], fp, mirror=True)
    m.ball((0, .5, 0), (.024, .014, .02), plain('#d9cdb4'), share=.02); m.eyes(.13, .82, .03, '#d6b25a'); return m.build('white-spotted-pufferfish', 'skin', 70, .8, rough=.45)


@species('garden-eel')
def _():
    m = Model(); r = [(0, .006), (.03, .014), (.08, .016), (.6, .0145), (1, .012)]
    m.body(r, r, [(0, 0), (1, 0)], skin('#e8e2cf', '#f3efe2', countershade=False, mottle=.05, spots=('#2a2420', 90, .3, 'all'), bands=('#1b1613', [.13, .5], .013)), nu=26, nv=200)
    m.fin(.12, .98, 0, [(0, .004), (.2, .008), (1, .004)], [(0, 0), (1, 0)], fin_paint('#d9d2bb')); m.eyes(.035, 1.1, .0065, '#e9e2c8'); return m.build('garden-eel', 'skin', 80, .3, rough=.35)


@species('cuttlefish')
def _():
    m = Model(); top = skin('#8a5f3c', '#e8dccb', line=-.15, mottle=.5, stripes=None)
    def zebra(p, s, a):
        c = top(p, s, a); k = np.sin(s * 74 + 3.2 * fbm(p, 6)) * .5 + .5; up = sstep(-.1, .3, np.cos(a)); return mix(c, hexc('#f1e6d3'), sstep(.62, .85, k) * up * .7)
    m.body([(0, .035), (.1, .075), (.2, .095), (.28, .1), (.5, .13), (.8, .09), (1, .01)], [(0, .03), (.1, .06), (.2, .075), (.28, .07), (.5, .08), (.8, .05), (1, .008)], [(0, -.01), (.3, 0), (1, 0)], zebra)
    # A skirt of fin runs down each side.
    m.fin(.29, .985, 1.6, [(0, .02), (.2, .06), (.7, .065), (1, .02)], [(0, 0), (1, .02)], fin_paint('#c9a884', '#f3e7d2', rays=60), mirror=True, thick=.004, share=.2)
    g = np.random.default_rng(4); f = plain('#a87f5c', '#6f4c32', 22, .7)
    for i in range(8):
        t = 2 * PI * (i + .5) / 8; d = np.array([math.sin(t), 0, math.cos(t)]); b0 = np.array([0, .49, -.012]) + d * .026; m.tube([b0, b0 + d * .025 + [0, .1, 0], b0 + d * .018 + [0, .2, -.02], b0 + d * .006 + [0, .27 + g.uniform(-.02, .02), -.05]], [(0, .019), (.5, .014), (1, .002)], f, nu=10, nv=26, share=.035, flat=.7)
    for sg in (1, -1):
        c = m.surf(.115, 1.35, .1); c[0] *= sg
        # The pupil is shaped like a W.
        def eye(p, v, u, c=c): x = p[..., 1] - c[1]; z = p[..., 2] - c[2]; w = np.abs(z + .004 - .007 * np.cos(x * 420)); return mix(np.broadcast_to(hexc('#d8b860'), p.shape), hexc('#070707'), (1 - sstep(.0032, .0046, w)) * (np.abs(x) < .017))
        m.ball(c, (.022, .028, .025), eye, share=.03, nu=30, nv=22)
    return m.build('cuttlefish', 'skin', 60, 1.1, rough=.5)


@species('mantis-shrimp')
def _():
    m = Model(); W = [(0, .02), (.06, .045), (.2, .055), (.3, .06), (.7, .07), (.9, .065), (1, .05)]; H = [(0, .02), (.06, .035), (.2, .045), (.3, .045), (.7, .05), (.9, .042), (1, .02)]
    base = skin('#1f7a52', '#c8562f', line=-.35, mottle=.3)
    def seg(p, s, a): c = base(p, s, a); c = mix(c, hexc('#d6452c'), sstep(.9, .97, s) * .7); g = np.abs(((s - .28) * 12.5) % 1 - .5) * 2; k = (1 - sstep(.0, .18, g)) * (s > .28); return mix(c, hexc('#e0752e'), k * .55)
    m.body(W, H, [(0, .01), (.3, 0), (1, -.01)], seg); f = plain('#e2602c', '#a83a1f', 16); g = plain('#2f9a6a', '#1c5e44', 16)
    m.tail(.975, .1, [(0, .1), (.2, .13), (.5, .12), (.8, .13), (1, .1)], lambda p, a, b: mix(fin_paint('#1f8a86')(p, a, b), hexc('#ef4a2a'), sstep(.55, .8, b)), flat=True, thick=.014)
    for sg in (1, -1):
        c = np.array([sg * .02, .485, .02]); m.tube([c, c + [sg * .018, .03, .035]], [(0, .007), (1, .008)], g, share=.02)
        def eye(p, v, u, z0=.072): return mix(np.broadcast_to(hexc('#b9c4ff'), p.shape), hexc('#22264a'), 1 - sstep(.0025, .0045, np.abs(p[..., 2] - z0)))
        m.ball(c + [sg * .02, .038, .05], (.02, .023, .025), eye, share=.04, nu=26, nv=20)
        # The club is folded under the body, ready to strike.
        e = np.array([sg * .045, .37, -.03]); m.tube([e, e + [sg * .035, .06, -.045], e + [sg * .035, .135, -.03]], [(0, .014), (1, .017)], g, share=.05); m.tube([e + [sg * .035, .135, -.03], e + [sg * .034, .08, -.066], e + [sg * .03, .03, -.07]], [(0, .013), (.55, .026), (.8, .02), (1, .006)], plain('#f08a3a', '#c94f25', 14), nu=16, share=.07)
        # Antennal scales, like paddles with a red edge.
        m.foil(lambda a, sg=sg: np.array([sg * (.035 + .02 * a), .455, .01]), [sg * .8, .6, .1], [(0, .06), (.5, .1), (1, .06)], [(0, -.03), (1, -.02)], fin_paint('#e9b23a', '#e2402a'), thick=.004, share=.05)
        for k in range(2): m.tube([np.array([sg * .012, .49, .015]), np.array([sg * (.06 + .04 * k), .62, .06 - .03 * k]), np.array([sg * (.14 + .05 * k), .7 - .1 * k, .02])], [(0, .005), (1, .001)], f, nu=6, share=.012)
        for i in range(3): q = np.array([sg * .05, .24 - .045 * i, -.03]); m.tube([q, q + [sg * .06, .01, -.03], q + [sg * .075, .0, -.1]], [(0, .008), (1, .002)], f, nu=7, nv=16, share=.015)
        for i in range(5): q = np.array([sg * .035, .1 - .075 * i, -.045]); m.tube([q, q + [sg * .012, -.01, -.05]], [(0, .022), (1, .008)], f, flat=.35, nu=8, nv=8, share=.015)
    return m.build('mantis-shrimp', 'skin', 50, .7, rough=.3)


@species('snapping-shrimp')
def _():
    m = Model(); W = [(0, .02), (.08, .05), (.25, .066), (.42, .058), (.8, .036), (1, .016)]; H = [(0, .02), (.08, .055), (.25, .075), (.42, .068), (.8, .04), (1, .016)]; base = skin('#7d8a4a', '#d9cfa6', mottle=.45, line=-.1)
    def seg(p, s, a): c = base(p, s, a); g = np.abs(((s - .4) * 10.5) % 1 - .5) * 2; return c * (1 - .3 * (1 - sstep(.0, .16, g)) * (s > .4))[..., None]
    m.body(W, H, [(0, 0), (.5, .05), (1, -.05)], seg); f = plain('#b7a15a', '#7a6632', 16); m.tail(.985, .07, [(0, .09), (.25, .11), (.5, .12), (.75, .11), (1, .09)], fin_paint('#a08c4c'), flat=True)
    # One claw is half as long as the body. Its thumb fires the bubble.
    m.tube([(.05, .4, -.04), (.13, .43, -.05), (.16, .5, -.04)], [(0, .014), (1, .024)], f, share=.05)
    m.tube([(.155, .49, -.04), (.16, .6, -.035), (.15, .74, -.03), (.145, .8, -.03)], [(0, .03), (.35, .06), (.7, .045), (1, .012)], plain('#8f9a4c', '#5d6a34', 14), nu=26, nv=50, share=.2, flat=.8); m.tube([(.115, .7, -.02), (.085, .77, -.02), (.12, .83, -.03)], [(0, .024), (.6, .016), (1, .004)], plain('#d6c27c', '#a08a4a'), share=.06)
    m.tube([(-.05, .4, -.04), (-.1, .47, -.05), (-.09, .58, -.04)], [(0, .012), (.7, .018), (1, .003)], f, share=.05)
    for sg in (1, -1):
        m.ball((sg * .02, .5, .02), .012, plain('#1b1b18'), share=.02); m.tube([(sg * .015, .49, .01), (sg * .1, .66, .09), (sg * .24, .7, .0), (sg * .34, .5, -.05)], [(0, .005), (1, .001)], f, nu=6, share=.02)
        for i in range(3): q = np.array([sg * .05, .32 - .055 * i, -.05]); m.tube([q, q + [sg * .07, .02, -.02], q + [sg * .09, .01, -.09]], [(0, .009), (1, .002)], f, nu=7, nv=16, share=.015)
        for i in range(5): q = np.array([sg * .035, .06 - .08 * i, -.05 + .012 * i]); m.tube([q, q + [sg * .01, -.01, -.045]], [(0, .012), (1, .006)], f, flat=.4, nu=6, nv=8, share=.012)
    return m.build('snapping-shrimp', 'skin', 60, .6, rough=.35)


for k, d in simple.items():
    S[k] = (lambda k, d: lambda: fish(k, **d))(k, d)


@species('sargassum-fish')
def _():
    def extra(m, fp):
        r = np.random.default_rng(4)
        for i in range(46):
            s = r.uniform(.05, .9); a = r.uniform(0, 2 * PI); c = m.surf(s, a); d = np.array([math.sin(a), r.uniform(-.6, .3), math.cos(a)]); l = r.uniform(.03, .1)
            m.tube([c, c + d * l * .5, c + d * l + np.array([0, -.03, -.02])], .009, plain('#c99a2e', '#7a5a18'), nu=6, nv=8, share=.02)
    return fish('sargassum-fish', W=((0, .05), (.1, .11), (.35, .14), (.7, .08), (.95, .035), (1, .03)), H=((0, .05), (.1, .14), (.35, .19), (.7, .14), (.95, .05), (1, .045)), top='#c08a26', belly='#e0bd62', tail=(.11, ROUND(.17)), dorsal=[(.12, .16, [(0, .1), (1, .06)]), (.3, .88, [(0, .06), (.6, .12), (1, .05)])], anal=[(.66, .85, [(0, .07), (1, .06)])], pect=(.42, .52, 2.1, .2, .06), pelvic=(.28, .36, .12), fincol='#c99a35', mottle=1.1, spots=('#6b4a12', 9, .42, 'all'), bump=('warts', 40, .8), eye=(.12, .85, .017, '#d9b24a'), extra=extra)


@species('red-lipped-batfish')
def _():
    m = Model()
    m.body([(0, .02), (.06, .06), (.2, .24), (.34, .27), (.46, .1), (.8, .035), (1, .02)], [(0, .02), (.08, .05), (.25, .085), (.45, .055), (.8, .035), (1, .02)], [(0, .02), (.25, .03), (.5, 0), (1, 0)], skin('#a08a66', '#e9e2d2', spots=('#5d4a33', 14, .4, 'top'), mottle=.5))
    f = fin_paint('#b39c78', '#6a5238')
    m.tail(.96, .07, ROUND(.14), f)
    m.fin(.4, .48, 1.9, [(0, .17), (.5, .2), (1, .08)], [(0, .05), (1, .12)], f, mirror=True, thick=.02)
    m.fin(.22, .28, 2.5, [(0, .13), (1, .06)], [(0, .05), (1, .06)], f, mirror=True, thick=.02)
    m.fin(.7, .78, 0, [(0, .05), (1, .02)], [(0, .04), (1, .04)], f)
    m.ball(m.surf(.035, 2.7) + np.array([0, .004, -.004]) * np.array([0, 1, 1]) - np.array([m.surf(.035, 2.7)[0], 0, 0]), (.05, .02, .018), plain('#d3202a', '#a0121c'))
    m.tube([m.surf(.07, 0), m.surf(.05, 0) + np.array([0, .06, .035])], [(0, .016), (1, .008)], plain('#8a7350'))
    m.eyes(.13, .7, .017, '#c9a227')
    return m.build('red-lipped-batfish', 'warts', 60, 1.0, rough=.6)


@species('baikal-sturgeon')
def _():
    def extra(m, fp):
        for s in np.linspace(.2, .8, 13): m.ball(m.surf(s, 0), (.012, .022, .014), plain('#3e3a30', '#6a6350'), share=.015)
        for sg in (1, -1):
            for s in np.linspace(.2, .9, 24):
                c = m.surf(s, 1.45); c[0] *= sg; m.ball(c, (.006, .014, .012), plain('#8f8871'), nu=8, nv=6, share=.01)
        for x in (-.018, -.006, .006, .018):
            c = m.surf(.075, PI); c[0] = x; m.tube([c, c + np.array([0, .01, -.035])], .003, plain('#a79a80'), nu=6, nv=8, share=.01)
    return fish('baikal-sturgeon', W=((0, .006), (.08, .03), (.16, .05), (.35, .06), (.7, .035), (1, .008)), H=((0, .006), (.08, .02), (.16, .042), (.35, .06), (.7, .035), (1, .01)), C=((0, -.01), (.2, 0), (.8, 0), (1, .03)), top='#4a4a40', belly='#d9d4c2', tail=(.13, SHARK(.2)), dorsal=[(.74, .84, [(0, .07), (1, .02)])], anal=[(.8, .87, [(0, .05), (1, .015)])], pect=(.2, .27, 2.0, .11, .06), pelvic=(.68, .72, .06), bump=('skin', 70, .6), eye=(.11, 1.0, .009, '#c9a227'), extra=extra)


def organs(m, places, r, colour='#66d9ff'):
    """Round light organs on the skin, as (how far along, angle from the top) on each side. Returns their paint and their light."""
    at = np.array([m.surf(s, a) * np.array([k, 1, 1]) for s, a in places for k in (1, -1)]); C = hexc(colour)

    def near(p):
        d = np.full(p.shape[:-1], 9.0)
        for c in at: d = np.minimum(d, np.sqrt(((p - c)**2).sum(-1)))
        return d

    def on(paint):
        def f(p, s, a):
            d = near(p); c = mix(paint(p, s, a), hexc('#10151d'), (1 - sstep(r * 1.15, r * 1.6, d)) * .85)
            return mix(c, hexc('#dcebf2'), 1 - sstep(r * .75, r, d))
        return f
    return on, lambda p, u, v: C * (1 - sstep(r * .55, r, near(p)))[..., None]


@species('lanternfish')
def _():
    # Myctophum punctatum: a blunt head, very large eyes, a long mouth, silver sides and a small second fin on the back.
    m = Model()
    W = [(0, .003), (.012, .02), (.04, .036), (.1, .05), (.25, .056), (.6, .036), (.9, .013), (1, .01)]
    H = [(0, .003), (.012, .03), (.04, .056), (.1, .08), (.25, .098), (.45, .088), (.6, .068), (.9, .027), (1, .028)]
    m._w, m._h, m._c = W, H, [(0, -.004), (.1, 0), (1, .004)]
    belly = [(s, PI - .5) for s in np.arange(.17, .5, .036)] + [(s, PI - .62) for s in np.arange(.53, .9, .031)]
    side = [(.2, 2.2), (.25, 1.85), (.3, 2.25), (.37, 2.15), (.47, 2.3), (.51, 2.0), (.55, 1.7), (.7, 1.75), (.925, 2.2), (.95, 1.9)]
    on, light = organs(m, belly + side, .0072)
    base = skin('#26333f', '#b9c8d0', line=.42, soft=.3, mottle=.1)

    def coat(p, s, a):
        c = base(p, s, a); y, z = p[..., 1], p[..., 2]
        flank = np.exp(-((np.cos(a) + .05) / .45)**2) * sstep(.2, .3, s)
        c = mix(c, hexc('#a9c3d3'), flank * (.35 + .4 * fbm(p * np.array([1, .35, 1]), 30, 6)))
        mouth = np.abs(z - (-.012 - (.497 - y) * .26)); c = mix(c, hexc('#0d1116'), (1 - sstep(.0012, .0034, mouth)) * (1 - sstep(.165, .18, s)))
        gill = np.abs(s - (.235 - .05 * np.cos(a)**2)); c = mix(c, hexc('#1c2731'), (1 - sstep(.002, .006, gill)) * .75 * sstep(-.97, -.85, np.cos(a)) * (1 - sstep(.6, .8, np.cos(a))))
        return mix(c, hexc('#33404b'), (1 - sstep(.0, .05, s)) * .5)
    m.body(W, H, m._c, on(coat), nu=96, nv=170, glow=light)
    f = fin_paint('#8b9296', '#aab0b2', rays=18, dark=.45)
    m.tail(.965, .1, FORK(.13, .42), f, thick=.006)
    m.fin(.4, .55, 0, [(0, .1), (.25, .092), (1, .02)], [(0, .035), (1, .05)], f, thick=.005)
    m.fin(.775, .795, 0, [(0, .026), (1, .012)], [(0, .03), (1, .03)], f, thick=.004)  # the small second fin
    m.fin(.55, .76, PI, [(0, .07), (.3, .055), (1, .015)], [(0, .03), (1, .04)], f, thick=.005)
    m.fin(.27, .31, 1.95, [(0, .035), (.4, .05), (1, .02)], [(0, .13), (1, .07)], f, mirror=True, thick=.004, out=1.7)
    m.fin(.41, .45, 2.75, [(0, .05), (1, .02)], [(0, .06), (1, .03)], f, mirror=True, thick=.004)
    # Eyes that are nearly flat with the head, with a silver ring round a wide pupil.
    e = m.surf(.092, 1.2); R = .034
    def iris(p, v, u):
        k = np.hypot(p[..., 1] - e[1], p[..., 2] - e[2]) / R
        c = mix(np.broadcast_to(np.array([.01, .012, .02]), p.shape), hexc('#c7d6dc'), sstep(.54, .6, k)); return mix(c, hexc('#141a21'), sstep(.86, .95, k))
    for k in (1, -1): m.ball((e[0] * k * .9, e[1], e[2]), (.0145, R, R), iris, nu=28, nv=20, share=.06)
    return m.build('lanternfish', 'scales', 46, .8, rough=.22)


# The gulper eel's jaws turn about a point far behind its eyes. The game opens them, so looks.ts has these numbers too.
HINGE = (.26, -.03)  # forwards and up


@species('gulper-eel')
def _():
    # Eurypharynx pelecanoides: a tiny braincase at the very front, jaws a quarter of its length, and a tail like a whip.
    m = Model(); velvet = skin('#15121a', '#1b1721', mottle=.35)
    W = [(0, .004), (.02, .012), (.1, .024), (.2, .034), (.27, .036), (.36, .027), (.5, .016), (.8, .006), (1, .002)]
    H = [(0, .003), (.02, .007), (.1, .013), (.2, .02), (.25, .03), (.29, .036), (.36, .03), (.5, .019), (.8, .007), (1, .002)]
    top = [(0, .012), (.03, .018), (.1, .022), (.3, .024), (.5, .018), (.8, .008), (1, .002)]
    s = np.linspace(0, 1, 60); C = list(zip(s, curve(top, s) - curve(H, s)))
    m._w, m._h, m._c = W, H, C
    pores = np.array([m.surf(s, 1.25) * np.array([k, 1, 1]) for s in np.arange(.27, .8, .017) for k in (1, -1)])

    def coat(p, s, a):
        d = np.full(p.shape[:-1], 9.0)
        for c in pores: d = np.minimum(d, np.sqrt(((p - c)**2).sum(-1)))
        return mix(velvet(p, s, a), hexc('#c9c4d0'), 1 - sstep(.0012, .0024, d))
    m.body(W, H, C, coat, nu=64, nv=190)
    # The lower jaw: a long, thin bone on each side, with a loose bag of skin hung between them.
    hy, hz = HINGE; reach = .236; n = 60; f = np.linspace(0, 1, n)
    def wide(t): return np.where(t < .72, .036, .036 * np.sqrt(np.clip(1 - ((t - .72) / .28)**2, 0, 1)))
    def rim(t, k=0.0): return hz + t * reach * math.tan(math.radians(3 + k))
    across = np.linspace(-1, 1, 41)
    inside = lambda p, u, v: mix(np.broadcast_to(hexc('#241a26'), p.shape), hexc('#3a2936'), fbm(p, 30, 5))
    for drop, paint in ((0, lambda p, u, v: velvet(p, v, PI + 0 * u)), (.0025, inside)):
        sag = (curve([(0, .012), (.2, .026), (.5, .03), (.85, .012), (1, .001)], f) - drop)[None]
        P = np.stack([across[:, None] * (wide(f) - drop * .4)[None], np.broadcast_to(hy + f * reach, (41, n)), rim(f)[None] - sag * (1 - np.abs(across[:, None])**2.4)], -1)
        m.add(P, paint, .16)
    for k in (1, -1):
        m.tube([(k * wide(t), hy + t * reach, rim(t)) for t in np.linspace(-.04, 1, 24)], [(0, .004), (.6, .0028), (1, .0012)], plain('#2a2430', '#16121b'), nu=8, nv=40, share=.03)
        # Folds of skin at the corner of the mouth, from the side of the head to the jaw. They stretch when the jaws open.
        j = np.linspace(0, 1, 40); g = np.linspace(-.12, 1, 26)
        T = g[None] * (.5 - .2 * np.sin(PI * j)[:, None]); y = hy + T * reach; at = .5 - y
        x0, z0 = curve(W, at) * .97, curve(top, at) - curve(H, at)
        m.add(np.stack([k * (x0 + (wide(np.maximum(T, 0)) - x0) * j[:, None]), y, z0 + (rim(T) - z0) * j[:, None]], -1), inside, .05)
    fin = fin_paint('#4a4452', '#6d6674', rays=90, dark=.5)
    m.fin(.29, .93, 0, [(0, .008), (.15, .02), (.7, .013), (1, .003)], [(0, .004), (1, .004)], fin, thick=.002)
    m.fin(.43, .93, PI, [(0, .008), (.15, .02), (.7, .012), (1, .003)], [(0, .004), (1, .004)], fin, thick=.002)
    m.fin(.3, .31, 1.9, [(0, .012), (1, .006)], [(0, .012), (1, .008)], fin, thick=.002, mirror=True)
    m.ball((0, -.5, 0), (.0055, .018, .0065), plain('#ffb3c2'), nu=16, nv=12, share=.05, glow=lambda p, u, v: hexc('#ff5a7a') * (sstep(0, .14, u) * sstep(0, .14, 1 - u) * sstep(0, .14, v) * sstep(0, .14, 1 - v))[..., None])
    m.eyes(.022, 1.0, .0042, '#9aa6ad')
    return m.build('gulper-eel', 'skin', 80, .4, rough=.5)


@species('dumbo-octopus')
def _():
    # Grimpoteuthis: a soft, blunt body, a long fin on each side of it, and eight arms joined by a web almost to their tips.
    # It swims with its body leading and its arms behind. `lean` is how far the body points up from straight ahead.
    lean = math.radians(35); ahead = np.array([0, math.cos(lean), math.sin(lean)]); back = np.array([0, -math.sin(lean), math.cos(lean)]); side = np.array([1.0, 0, 0])
    place = lambda along, r, th: ahead * (.5 - along)[..., None] + side * (r * np.sin(th))[..., None] + back * (r * np.cos(th))[..., None]
    R = [(0, .0), (.012, .05), (.05, .105), (.13, .155), (.24, .172), (.34, .16), (.42, .152), (.52, .17), (.7, .215), (.86, .245), (1, .235)]
    nu, no, ni = 193, 100, 44; th = np.linspace(0, 2 * PI, nu); arm = .5 + .5 * np.cos(8 * th + PI)
    edge = .8 + .2 * arm**2.2  # the web stops short of the tips
    out = np.linspace(0, 1, no)**1.15; along = out[None] * edge[:, None]
    ridge = 1 + (.1 * arm[:, None]**2 - .05) * sstep(.42, .75, along)
    r = curve(R, along) * ridge; r = r * (1 - .1 * sstep(.86, 1, along))
    back_in = np.linspace(1, 0, ni + 1)[1:]; a2 = .5 + (edge[:, None] - .5) * back_in[None]; r2 = np.maximum((curve(R, a2) * (1 + (.1 * arm[:, None]**2 - .05) * sstep(.42, .75, a2)) - .014) * sstep(0, .22, back_in)[None], .0005)
    TH = th[:, None]
    P = np.concatenate([place(along, r, np.broadcast_to(TH, along.shape)), place(a2, r2, np.broadcast_to(TH, a2.shape))], 1)
    split = (no - .5) / (no + ni - 1)

    def flesh(p, v, u):
        q = .5 - p @ ahead; k = .5 + .5 * np.cos(8 * u * 2 * PI + PI); n = fbm(p, 7, 2)
        c = mix(np.broadcast_to(hexc('#d9a184'), p.shape), hexc('#c9b9d6'), sstep(.2, .42, q + (n - .5) * .16))
        c = mix(c, hexc('#9b86bd'), sstep(.45, .62, q + (n - .5) * .1) * (1 - k) * .75); c = mix(c, hexc('#8d5f5c'), sstep(.62, .95, q) * (.35 + .5 * k))
        c = mix(c, hexc('#f1e4e2'), (1 - sstep(.05, .22, cells(p, 60, 4))) * .35) * (.9 + .22 * fbm(p, 40, 7))[..., None]
        under = mix(np.broadcast_to(hexc('#6f4450'), p.shape), hexc('#c08a86'), k**1.5)
        row = (1 - sstep(.18, .3, np.abs((q * 34) % 1 - .5))) * (1 - sstep(.02, .035, np.abs(((u * 8) % 1) - .5))); under = mix(under, hexc('#efd9cc'), row)
        return mix(c, under, sstep(split - .002, split + .002, v))
    m = Model(); m.add(P, lambda p, u, v: flesh(p, v, u), 1.0, None, True)
    ear = lambda p, a, b: mix(np.broadcast_to(hexc('#d6a08a'), p.shape), hexc('#eac3b4'), sstep(.3, 1, b)) * (.86 + .28 * fbm(p, 26, 3))[..., None]
    for k in (1, -1):
        root = lambda t, k=k: ahead * (.5 - (.12 + .19 * t)) + side * (k * .148) + back * .035
        out_ = side * k + ahead * .1 + back * .16
        m.foil(root, out_, [(0, .2), (.12, .29), (.35, .33), (.62, .29), (.85, .19), (1, .08)], [(0, 0), (1, 0)], ear, thick=.03, na=34, nb=24, share=.14)
        eye = ahead * .1 + side * (k * .147) + back * .045
        m.ball(eye, (.02, .036, .036), plain('#c9aabb', '#a98aa6'), nu=20, nv=14, share=.03)
        m.ball(eye + side * (k * .009), (.017, .024, .024), lambda p, v, u: np.broadcast_to(np.array([.012, .012, .02]), p.shape), nu=20, nv=14, share=.02)
    return m.build('dumbo-octopus', 'skin', 34, .5, rough=.34)


@species('sunken-fish')
def _():
    # A large fish that died of old age and sank. It lies on its side, faded and thin, and has nothing frightening about it.
    import bpy
    from mathutils import Matrix
    ob = fish('sunken-fish', W=((0, .008), (.06, .04), (.2, .062), (.4, .058), (.7, .028), (.93, .01), (1, .008)), H=((0, .01), (.06, .055), (.2, .1), (.4, .108), (.7, .06), (.93, .024), (1, .024)), top='#3f4643', belly='#77766b', mottle=.45,
              tail=(.13, FORK(.11, .6)), dorsal=[(.26, .5, [(0, .05), (.3, .07), (1, .03)]), (.56, .72, [(0, .05), (1, .02)])], anal=[(.6, .74, [(0, .05), (1, .02)])], pect=None, pelvic=(.3, .34, .06), eye=(.08, 1.15, .017, '#a9aca6'), rough=.85,
              patches=[('#7d6c63', .3, .42, .5, 1.5), ('#86786c', .55, .66, .6, 1.9)], bump=('scales', 44, .9))
    ob.data.transform(Matrix.Rotation(PI / 2, 4, 'Y')); return ob


@species('blind-swamp-eel', 'european-eel')
def _eel():
    import species as me
    name = me.current
    top, belly = ('#efc9c0', '#f8e2dc') if name.startswith('blind') else ('#4a4a34', '#d6cf9a')
    m = Model()
    m.body([(0, .005), (.03, .014), (.12, .021), (.6, .018), (.9, .008), (1, .002)], [(0, .005), (.03, .014), (.12, .024), (.6, .022), (.9, .012), (1, .003)], [(0, 0), (1, 0)], skin(top, belly))
    if name == 'european-eel':
        m.fin(.32, .995, 0, [(0, .004), (.3, .015), (1, .008)], [(0, 0), (1, .004)], fin_paint('#4f4d36'))
        m.fin(.42, .995, PI, [(0, .004), (.3, .013), (1, .008)], [(0, 0), (1, .004)], fin_paint('#8f8a5e'))
        m.fin(.13, .15, 1.5, [(0, .04), (1, .02)], [(0, .02), (1, .01)], fin_paint('#4f4d36'), mirror=True); m.eyes(.03, .9, .005, '#c9a227')
    return m.build(name, 'skin', 80, .3, rough=.2)


@species('sargassum-pipefish')
def _():
    m = Model()
    m.body([(0, .003), (.09, .005), (.13, .011), (.35, .016), (.45, .01), (.95, .004), (1, .003)], [(0, .004), (.09, .006), (.13, .013), (.35, .019), (.45, .011), (.95, .004), (1, .003)], [(0, 0), (1, 0)], skin('#a98a35', '#d8c37a', bands=('#6e5520', list(np.linspace(.16, .95, 26)), .006)), power=3.2)
    m.fin(.4, .5, 0, [(0, .02), (1, .015)], [(0, .01), (1, .01)], fin_paint('#c9b065')); m.tail(.985, .012, ROUND(.03), fin_paint('#a98a35')); m.eyes(.115, 1.2, .006, '#d9b24a')
    return m.build('sargassum-pipefish', 'scales', 30, 1.2)


@species('ocean-sunfish')
def _():
    m = Model()
    m.body([(0, .02), (.1, .07), (.35, .11), (.7, .07), (.95, .025), (1, .012)], [(0, .05), (.1, .2), (.4, .3), (.75, .27), (.95, .22), (1, .2)], [(0, 0), (1, 0)], skin('#7f8a90', '#cfd3d2', line=-.2, soft=.6, mottle=.7, spots=('#d8dcdb', 11, .3, 'all')))
    f = fin_paint('#6a757b', rays=14)
    m.fin(.72, .92, 0, [(0, .42), (.4, .44), (1, .3)], [(0, .1), (1, .06)], f, thick=.02); m.fin(.72, .92, PI, [(0, .4), (.4, .42), (1, .28)], [(0, .1), (1, .06)], f, thick=.02)
    m.tail(.99, .2, [(0, .03), (.2, .07), (.35, .05), (.5, .08), (.65, .05), (.8, .07), (1, .03)], f); m.fin(.36, .46, 1.57, [(0, .06), (.5, .09), (1, .06)], [(0, .06), (1, .04)], f, mirror=True); m.eyes(.16, 1.35, .022, '#b9b39a')
    return m.build('ocean-sunfish', 'skin', 60, .8, rough=.45)


# --- sharks and rays ----------------------------------------------------------------------------------
def shark(name, top, belly, W=None, H=None, dorsal=(.34, .46, .1), second=(.72, .77, .03), pect=(.27, .37, .17, .1), tail=(.15, .22), eye=(.075, 1.15, .007, '#8d9a86'), tip=None, extra=None, metres=2, **sk):
    m = Model(); W = W or [(0, .008), (.06, .042), (.2, .068), (.4, .07), (.7, .035), (.93, .012), (1, .01)]; H = H or [(0, .006), (.06, .032), (.2, .06), (.4, .07), (.7, .036), (.93, .013), (1, .012)]
    m.body(W, H, [(0, .008), (.3, 0), (.9, .004), (1, .01)], skin(top, belly, **{**dict(line=-.05, soft=.14, mottle=.08), **sk}))
    f = fin_paint(top, tip, rays=0); g = lambda h: [(0, h * .55), (.3, h), (.55, h * .62), (1, h * .16)]
    if dorsal: m.fin(dorsal[0], dorsal[1], 0, g(dorsal[2]), [(0, .06), (.4, dorsal[2] * .75), (1, .03)], f)
    if second: m.fin(second[0], second[1], 0, g(second[2]), [(0, .02), (1, .03)], f); m.fin(second[0] + .01, second[1] + .01, PI, g(second[2]), [(0, .02), (1, .03)], f)
    m.fin(pect[0], pect[1], 1.95, [(0, pect[2] * .8), (.25, pect[2]), (1, pect[2] * .2)], [(0, pect[3]), (1, .02)], f, mirror=True, thick=.012)
    m.fin(.6, .65, 2.4, [(0, .05), (1, .02)], [(0, .03), (1, .02)], f, mirror=True)
    m.tail(.965, tail[0], SHARK(tail[1]), f); m.eyes(*eye)
    for sg in (1, -1):
        for i in range(5):
            c = m.surf(.2 + i * .012, 1.5); c2 = m.surf(.2 + i * .012, 2.05); c[0] *= sg * 1.002; c2[0] *= sg * 1.002
            m.tube([c, (c + c2) / 2 * np.array([1.02, 1, 1]), c2], [(0, .0012), (.5, .0022), (1, .0012)], plain('#20262a'), nu=5, nv=8, share=.008)
    if extra: extra(m, f)
    return m.build(name, 'skin', 140, .35, rough=.42)


S['leopard-shark'] = lambda: shark('leopard-shark', '#9a9384', '#e9e6dc', bands=('#3b352c', [.14, .22, .31, .4, .49, .58, .67, .76, .85, .93], .016), spots=('#3b352c', 13, .28, 'top'), second=(.62, .71, .07), dorsal=(.33, .43, .075), tail=(.07, .24))
S['lemon-shark'] = lambda: shark('lemon-shark', '#b3a06a', '#efe9d4', second=(.66, .75, .075), dorsal=(.4, .5, .085))
S['copper-shark'] = lambda: shark('copper-shark', '#8d7560', '#eeeae2')
S['blue-shark'] = lambda: shark('blue-shark', '#1f4f9a', '#eef2f4', W=[(0, .005), (.07, .03), (.25, .05), (.4, .052), (.7, .028), (.93, .01), (1, .009)], H=[(0, .005), (.07, .024), (.25, .048), (.4, .052), (.7, .028), (.93, .011), (1, .01)], pect=(.27, .33, .22, .12), dorsal=(.42, .5, .07), eye=(.085, 1.25, .009, '#0d1014'))
S['silky-shark'] = lambda: shark('silky-shark', '#5b564f', '#e9e7e1', dorsal=(.38, .47, .075), pect=(.28, .35, .19, .1))
S['prickly-shark'] = lambda: shark('prickly-shark', '#5f5148', '#7a6b60', W=[(0, .02), (.06, .06), (.2, .085), (.4, .09), (.7, .05), (.93, .018), (1, .016)], H=[(0, .015), (.06, .045), (.2, .08), (.4, .095), (.7, .055), (.93, .02), (1, .018)], dorsal=(.62, .68, .045), second=(.73, .79, .04), pect=(.29, .38, .12, .05), tail=(.13, .2), mottle=.5, eye=(.07, 1.1, .009, '#5f7a62'))
def _whale_shark():
    def wide(m, f):
        for sg in (-1, 1):
            m.tube([np.array([sg * .05, .495, .0]), np.array([0, .503, .0])], .006, plain('#1d2428'), nu=6, nv=10, share=.02)
    return shark('whale-shark', '#3f5560', '#e6eaea', W=[(0, .06), (.05, .088), (.2, .1), (.4, .095), (.7, .05), (.93, .018), (1, .016)], H=[(0, .022), (.05, .045), (.2, .078), (.4, .085), (.7, .048), (.93, .018), (1, .016)], dorsal=(.45, .55, .08), second=(.68, .73, .03), pect=(.27, .37, .17, .1), tail=(.16, .19), eye=(.035, 1.7, .006, '#0d1014'), spots=('#dfe9ea', 22, .3, 'top'), bands=('#8fa6ae', list(np.linspace(.2, .9, 14)), .003), extra=wide)
S['whale-shark'] = _whale_shark
def _basking():
    def gape(m, f):
        for sg in (1, -1):
            for i in range(5):
                P = [m.surf(.15 + i * .022, a) * np.array([sg * 1.004, 1, 1]) for a in np.linspace(.35, 2.9, 9)]
                m.tube(P, [(0, .0015), (.5, .004), (1, .0015)], plain('#1b1e1f'), nu=6, nv=20, share=.02)
        a = np.linspace(0, 2 * PI, 30); s = np.linspace(0, 1, 12)
        P = np.stack([np.sin(a)[:, None] * .05 * (1 - s * .6), np.broadcast_to(.462 - s * .1, (30, 12)), np.cos(a)[:, None] * .062 * (1 - s * .6) - .03], -1)
        m.add(P[::-1], plain('#e6ddd6', '#a89a94'), .12, None, True)
    return shark('basking-shark', '#5a564d', '#8f897c', W=[(0, .006), (.03, .016), (.045, .052), (.15, .072), (.35, .078), (.7, .04), (.93, .014), (1, .012)], H=[(0, .006), (.03, .014), (.045, .066), (.15, .078), (.35, .082), (.7, .042), (.93, .015), (1, .013)], mottle=.6, dorsal=(.4, .5, .11), pect=(.26, .34, .15, .08), tail=(.16, .18), eye=(.032, 1.1, .005, '#111111'), extra=gape)
S['basking-shark'] = _basking
def _hammer():
    def head(m, f):
        p = skin('#7c7a70', '#ecebe4', line=-.05, soft=.14)
        n = 41; x = np.linspace(-.15, .15, n); a = np.linspace(0, 2 * PI, 24)
        lob = .012 * np.cos(x * 62) * (1 - (np.abs(x) / .15)**2 * .3)
        P = np.stack([np.broadcast_to(x, (24, n)), .455 + lob - np.abs(x) * .12 + np.sin(a)[:, None] * (.03 - .06 * np.abs(x)**1.0 * .4), np.cos(a)[:, None] * .014 * np.sqrt(np.clip(1 - (np.abs(x) / .152)**4, 0, 1)) + .006], -1)
        m.add(P, lambda q, u, v: p(q, v * 0 + .3, u * 2 * PI), .3, None, True)
        for sg in (1, -1): m.ball((sg * .149, .437, .006), .009, plain('#0d1014'))
    return shark('scalloped-hammerhead', '#7c7a70', '#ecebe4', W=[(0, .02), (.05, .035), (.12, .03), (.35, .062), (.7, .032), (.93, .012), (1, .01)], H=[(0, .008), (.05, .016), (.12, .03), (.35, .068), (.7, .034), (.93, .013), (1, .012)], dorsal=(.33, .43, .13), pect=(.27, .35, .12, .07), extra=head)
S['scalloped-hammerhead'] = _hammer


def ray(name, top, belly, half, front, back, tail, spots=None, manta=False, tl=.6, blunt=False):
    """A flat disc whose wings taper to thin edges. half is the half-width compared with the disc length."""
    m = Model(); nu, nv = 121, 60
    x = np.linspace(-1, 1, nu); t = np.linspace(0, 2, nv * 2)
    lead = curve_abs(front, np.abs(x)); trail = curve_abs(back, np.abs(x))
    rows = []
    for k in t:
        up = k <= 1; f = k if up else 2 - k
        y = lead + (trail - lead) * f
        th = (.07 * np.exp(-(x * half / .13)**2) + .035 * np.exp(-(x * half / .34)**2) + .003) * np.sin(PI * np.clip(f**.75, 0, 1))**.75
        rows.append(np.stack([x * half, y, (th if up else -th * .55) + .02 * np.abs(x)**2], -1))
    P = np.stack(rows, 0)
    T, B = hexc(top), hexc(belly)
    def paint(p, u, v):
        c = mix(np.broadcast_to(T, p.shape), B, sstep(.495, .505, v * 0 + v if False else v)) if False else None
        side = v
        n = fbm(p, 9, 3)
        c = np.where((side < .5)[..., None], T * (.8 + .4 * n[..., None]), B * (.94 + .1 * n[..., None]))
        if manta:
            ax = np.abs(p[..., 0]); wob = fbm(p, 5, 12) - .5; fine = fbm(p, 22, 14) - .5
            # Pale shoulder patches that fade towards the wings, with a dark T between them.
            d = np.abs(p[..., 1] - (.23 - ax * .62) - wob * .1); sh = (1 - sstep(.01, .055 + .05 * ax, d + fine * .03)) * sstep(.05, .1, ax + wob * .05) * (1 - sstep(.16, .42, ax + wob * .12))
            c = np.where((side < .5)[..., None], mix(c, hexc('#b9bfc1'), sh * .8), c); c = c * (.9 + .2 * fbm(p, 60, 5)[..., None])
            sp = (1 - sstep(.2, .32, cells(p, 13, 8))) * sstep(.0, .06, .02 - p[..., 1]) * (1 - sstep(.18, .26, ax)); edge = sstep(.4, .75, ax + wob * .25)
            slits = np.zeros(ax.shape)
            for k in range(5): slits = np.maximum(slits, (1 - sstep(.003, .008, np.abs(p[..., 1] - (.27 - .052 * k) - .35 * (ax - .11)**2 * 10 * (ax > .11)))) * sstep(.055, .07, ax) * (1 - sstep(.15 - .008 * k, .165 - .008 * k, ax)))
            low = mix(mix(c, hexc('#4a4f55'), edge * .8), hexc('#2a2d31'), sp); low = mix(low, hexc('#3b3436'), slits * .85); low = mix(low, hexc('#141214'), sstep(.962, .974, side) * (1 - sstep(.074, .084, ax)))  # inside the mouth
            c = np.where((side >= .5)[..., None], low, c)
        elif spots:
            d = 1 - sstep(spots[2] * .7, spots[2], cells(p, spots[1], 5)); c = np.where((side < .5)[..., None], mix(c, hexc(spots[0]), d), c)
        return c
    # The grid is (chordwise, spanwise); paint gets u along the first axis.
    m.add(P, lambda p, u, v: paint(p, v, u), 1.0, None, False)
    m._w = [(0, .05), (1, .05)]; m._h = [(0, .03), (1, .03)]; m._c = [(0, 0), (1, 0)]
    yb = float(curve_abs(back, np.array([0.0]))[0]); f = plain(top)
    m.tube([(0, yb + .03, .01), (0, yb - tl * .5, .006), (0, yb - tl, 0)], [(0, .016), (.3, .008), (1, .0015)], f, share=.08)
    ys = float(curve_abs(front, np.array([.12]))[0])
    for sg in (1, -1):
        if manta:
            # Head fins, unrolled into paddles as they are when feeding. The game rolls them up at other times.
            m.foil(lambda a, sg=sg: np.array([sg * (.088 + .014 * a), ys - .045 + .012 * a, .022 - .085 * a]), [sg * .1, 1, -.2], [(0, .19), (.4, .25), (.8, .22), (1, .13)], [(0, 0), (1, 0)], plain('#2b2f34', '#1d2024'), thick=.014, share=.08, curl=.03)
            m.ball((sg * .125, ys - .05, .012), .011, plain('#0b0d10'))
        else: m.ball((sg * .06, ys - .13, .06), .016, plain('#1a1a14', '#c9a227', 60, .3))
    if manta:
        m.fin(.86, .92, 0, [(0, .05), (.4, .06), (1, .01)], [(0, .04), (1, .02)], f)
    return m.build(name, 'skin', 120, .16 if manta else .4, rough=.62 if manta else .4)


def curve_abs(tab, x):
    from lib import curve
    return curve(tab, x)


S['manta-ray'] = lambda: ray('manta-ray', '#23272c', '#eef0ef', 1.12, [(0, .42), (.1, .42), (.2, .36), (.5, .22), (.8, -.02), (1, -.2)], [(0, -.42), (.12, -.4), (.35, -.2), (.7, -.12), (1, -.21)], .6, manta=True)
S['southern-stingray'] = lambda: ray('southern-stingray', '#77705a', '#efece2', .56, [(0, .5), (.3, .4), (.7, .2), (1, .0)], [(0, -.45), (.3, -.42), (.7, -.26), (1, -.01)], .9, tl=.95)
S['marbled-ray'] = lambda: ray('marbled-ray', '#5f625f', '#eeeeea', .52, [(0, .5), (.35, .46), (.75, .27), (.95, .08), (1, .0)], [(0, -.45), (.35, -.44), (.75, -.28), (.95, -.08), (1, -.01)], .8, spots=('#1c1f20', 8, .45), tl=.7)



# --- the blacktip reef shark, steephead parrotfish and day octopus --------------------------------------
def between(top, bottom):
    """Half heights and middles of a body, from the lines of its back and its belly."""
    s = sorted({a for a, _ in top} | {a for a, _ in bottom}); t = curve(top, np.array(s)); b = curve(bottom, np.array(s))
    return list(zip(s, (t - b) / 2)), list(zip(s, (t + b) / 2))


def slit_eye(m, s, ang, r, iris, rim, tall=.3, wide=1.0, sink=.35):
    """An eye with an upright, narrow pupil and a ring of skin round it."""
    c = m.surf(s, ang, 0); c[0] -= r * sink
    for sg in (1, -1):
        q = c * np.array([sg, 1, 1])
        def paint(p, v, u, q=q):
            dy, dz = (p[..., 1] - q[1]) / r, (p[..., 2] - q[2]) / r; d = np.hypot(dy, dz)
            col = mix(np.broadcast_to(hexc(iris), p.shape), hexc(rim), sstep(.72, .92, d)); return mix(col, hexc('#07080a'), 1 - sstep(.8, 1.05, np.hypot(dy / tall, dz / (.72 * wide))))
        m.ball(q, r, paint, nu=26, nv=18, share=.03)


def _blacktip():
    m = Model(); H, C = between([(0, -.0005), (.012, .013), (.04, .028), (.12, .05), (.25, .072), (.42, .083), (.6, .068), (.8, .038), (.93, .021), (1, .019)], [(0, -.0015), (.012, -.011), (.04, -.023), (.12, -.047), (.25, -.069), (.42, -.077), (.6, -.055), (.8, -.027), (.93, -.016), (1, -.014)])
    W = [(0, .0006), (.006, .015), (.025, .032), (.08, .053), (.2, .07), (.4, .074), (.6, .054), (.8, .026), (.93, .013), (1, .01)]
    gills = [(.196 + .0145 * i, 1.32 + .02 * i, 2.02 - .05 * i) for i in range(5)]
    def slits(s, a):
        a = np.minimum(a, 2 * PI - a); g = np.zeros(s.shape)
        for c, lo, hi in gills: g = np.maximum(g, np.exp(-((s - c - .006 * np.cos((a - lo) / (hi - lo) * PI - PI / 2)) / .0022)**2) * sstep(lo - .05, lo + .05, a) * (1 - sstep(hi - .05, hi + .05, a)))
        return g
    def mouth(p, a): x = np.abs(p[..., 0]); y = .5 - p[..., 1]; return np.exp(-((y - .066 - 26 * x**2) / .0022)**2) * (np.cos(a) < -.2) * (1 - sstep(.036, .042, x))
    def paint(p, s, a):
        n = fbm(p, 6, 2); fine = fbm(p * np.array([1, .35, 1]), 60, 4); k = np.cos(a); back = mix(np.broadcast_to(hexc('#8a7c69'), p.shape), hexc('#61574b'), sstep(.3, 1, k + (n - .5) * .5))
        back = back * (.88 + .24 * fine)[..., None]; belly = np.broadcast_to(hexc('#f2efe6'), p.shape) * (.95 + .07 * n)[..., None]
        line = -.12 - .5 * (1 - sstep(.01, .05, s)) + .1 * sstep(.1, .3, s) - .12 * sstep(.75, .95, s) + (n - .5) * .16
        c = mix(belly, back, sstep(line - .09, line + .11, k))
        # The pale band that runs forward along its side from above the pelvic fins.
        band = np.exp(-((k - (.52 - .55 * s)) / .085)**2) * sstep(.38, .56, s) * (1 - sstep(.72, .84, s)); c = mix(c, hexc('#e9e4d8'), band * .8)
        x = np.abs(p[..., 0]); nose = np.exp(-(((.5 - p[..., 1] - .034) / .003)**2 + ((x - .024) / .005)**2)) * (k < -.15)
        return mix(c, hexc('#231f1d'), np.clip(slits(s, a) * .85 + mouth(p, a) * .8 + nose * .8, 0, 1))
    m.body(W, H, C, paint, nu=64, nv=120, bump=lambda p, u, v: noise(p * np.array([1, .3, 1]), 420) * .16 + fbm(p, 60, 3) * .16 - slits(np.interp(v, np.linspace(0, 1, 120), .5 - .5 * np.cos(np.linspace(.02, PI - .02, 120))), u * 2 * PI) * 2.2 - mouth(p, u * 2 * PI) * 2)
    def fin(tip=.62, dark=1.0, pale=.5, under=False):
        """Grey-brown, then a pale band, then the black tip that gives the shark its name."""
        def f(p, a, b):
            n = (fbm(p, 24, 3) - .5) * .06; g = np.broadcast_to(hexc('#857866'), p.shape) * (.86 + .28 * fbm(p, 60, 4))[..., None]; g = mix(g, hexc('#e6e0d3'), sstep(tip - .34, tip - .06, b + n) * pale)
            return mix(g, hexc('#121212'), sstep(tip - .012, tip + .035, b + n + .05 * a) * dark)
        return f
    m.fin(.405, .525, 0, [(0, .04), (.2, .088), (.36, .114), (.52, .09), (.78, .038), (1, .02)], [(0, .05), (.3, .105), (.6, .1), (1, .045)], fin(.68, pale=.7), thick=.012)
    m.fin(.8, .865, 0, [(0, .015), (.3, .036), (.6, .026), (1, .01)], [(0, .015), (.4, .035), (1, .035)], fin(.6, pale=.4), thick=.008)
    m.fin(.81, .87, PI, [(0, .015), (.3, .038), (.6, .026), (1, .01)], [(0, .015), (.4, .038), (1, .035)], fin(.62, pale=.8), thick=.008)
    m.fin(.255, .35, 2.0, [(0, .13), (.18, .185), (.4, .17), (.7, .09), (1, .035)], [(0, .1), (.3, .13), (1, .045)], fin(.8, pale=.35), mirror=True, thick=.013, out=1.92, sink=.25)
    m.fin(.63, .7, 2.45, [(0, .035), (.3, .06), (.7, .045), (1, .02)], [(0, .03), (1, .045)], fin(.68, pale=.7), mirror=True, thick=.008)
    def caudal(p, a, b):
        c = fin(2, 0, 0)(p, a, b); c = mix(c, hexc('#ddd6c8'), sstep(.3, .75, b) * .45 * (a > .5)); low = sstep(.86, .93, a + .05 * b) * sstep(.42, .6, b); top = (1 - sstep(.05, .11, a)) * sstep(.62, .8, b); edge = sstep(.93, .97, b) * .85
        return mix(c, hexc('#121212'), np.maximum(np.maximum(low, top), edge))
    m.tail(.955, .15, [(0, .29), (.08, .262), (.2, .2), (.36, .12), (.5, .082), (.64, .088), (.8, .125), (.92, .152), (1, .15)], caudal, thick=.012)
    slit_eye(m, .092, 1.28, .0098, '#c9c08f', '#2a2622', tall=.24)
    return m.build('blacktip-reef-shark', 'skin', 140, .5, rough=.5)
S['blacktip-reef-shark'] = _blacktip


def _steephead():
    m = Model(); H, C = between([(0, .012), (.012, .045), (.04, .088), (.09, .128), (.17, .155), (.3, .171), (.45, .168), (.62, .135), (.78, .085), (.9, .06), (1, .06)], [(0, -.026), (.03, -.052), (.1, -.098), (.2, -.136), (.34, -.158), (.5, -.148), (.66, -.108), (.8, -.066), (.92, -.054), (1, -.056)])
    W = [(0, .012), (.03, .036), (.09, .06), (.2, .08), (.35, .085), (.5, .076), (.7, .046), (.86, .022), (1, .011)]
    LONG, ROUND_ = 27, 23  # scales from the gill cover to the tail, and round the body
    def scales(s, u):
        """0 at the edge of each scale to 1 on it, and how far back on the scale each point is."""
        a = (s - .2) * LONG / .8; b = u * ROUND_; row = np.floor(a); best = np.zeros(s.shape); back = best.copy()
        for r in (row, row - 1):  # the scale in front lies over the one behind
            y = a - r; x = (b + .5 * (r % 2)) % 1 - .5; d = np.hypot(y / 1.62, x / .6); on = d < 1; best = np.where(on, 1 - d, best); back = np.where(on, y / 1.62, back)
        return best, back
    def cover(s, a):  # the edge of the gill cover
        a = np.minimum(a, 2 * PI - a); return s - (.232 - .045 * ((a - 1.6) / 1.3)**2)
    def paint(p, s, u):
        a = np.minimum(u, 2 * PI - u); k = np.cos(u); n = fbm(p, 7, 2) - .5; e, y = scales(s, u / (2 * PI))
        c = mix(np.broadcast_to(hexc('#1d8f93'), p.shape), hexc('#17628c'), sstep(.25, .95, k + n * .6)); c = mix(c, hexc('#3aa794'), sstep(-.35, -.95, k + n * .5) * .8)
        body = sstep(-.004, .008, cover(s, u)); edge = (1 - sstep(.02, .2, e)) * body; c = mix(c, hexc('#4b4a7c'), edge * .62); c = mix(c, hexc('#48c4b4'), sstep(.12, .3, e) * sstep(.25, .7, y) * .3 * body[...])
        # The head is duller and more violet above a bright, ragged band from the mouth to the gill cover, and green below it.
        head = 1 - body; h = mix(np.broadcast_to(hexc('#26808a'), p.shape), hexc('#366788'), sstep(-.1, .9, k + n)); h = mix(h, hexc('#6d8a5a'), np.exp(-((s - .16) / .05)**2 - ((a - 1.15) / .4)**2) * .5)
        z = p[..., 2]; rag = (fbm(p, 34, 7) - .5) * .03; mid = -.034 - .16 * (s - .02); below = sstep(mid + .002, mid - .008, z + rag * .7); h = mix(h, hexc('#57a98a'), below * sstep(.3, .0, 1 - below) * .9); band = np.exp(-(np.abs((z + rag - mid) / (.011 + .05 * s))**3)) * sstep(.005, .03, s); h = mix(h, hexc('#2fe0cf'), band * .92)
        c = mix(c, h, head); c = mix(c, hexc('#12384f'), np.exp(-(cover(s, u) / .003)**2) * .4 * sstep(.7, 1.1, a)); c = mix(c, hexc('#35c9cc'), np.exp(-((cover(s, u) + .009) / .006)**2) * .3 * (a > .8))
        ring = np.hypot((.5 - p[..., 1] - .105) / .85, z - .052); c = mix(c, hexc('#2fd0d6'), np.exp(-((ring - .0225) / .0035)**2) * .75); lip = 1 - sstep(.008, .017, s); c = mix(c, hexc('#36c6c9'), lip * .9)
        return c * (.88 + .24 * fbm(p, 55, 4))[..., None]
    def relief(p, u, v):
        s = np.interp(v, np.linspace(0, 1, 130), .5 - .5 * np.cos(np.linspace(.02, PI - .02, 130))); e, y = scales(s, u); body = sstep(-.004, .006, cover(s, u * 2 * PI)); return (sstep(0, .14, e) * .5 + y * .45) * body * .9 + (1 - body) * .9 + fbm(p, 70, 3) * .16 + np.exp(-((cover(s, u * 2 * PI) + .004) / .006)**2) * .6
    m.body(W, H, C, paint, nu=64, nv=130, bump=relief)
    def beak(p, v, u):
        z = p[..., 2] + .008; c = mix(np.broadcast_to(hexc('#a9d3cb'), p.shape), hexc('#3f9fa3'), sstep(.008, .024, np.abs(z))); c = c * (.86 + .2 * fbm(p, 140, 5))[..., None]; c = mix(c, hexc('#10262c'), 1 - sstep(.0012, .0026, np.abs(z + 6 * p[..., 0]**2))); return mix(c, hexc('#4d8f8d'), (1 - sstep(.0008, .002, np.abs(p[..., 0]))) * .7)
    m.ball((0, .4835, -.007), (.0225, .0225, .029), beak, nu=34, nv=26, share=.05)
    def web(rays, inner, outer, rim, at=.86, start=.0):
        """Soft rays with thin skin between them, and a bright edge."""
        def f(p, a, b):
            r = np.abs(np.sin((a + .012 * np.sin(b * 9)) * rays * PI)); c = mix(np.broadcast_to(hexc(inner), p.shape), hexc(outer), sstep(start, .8, b + (fbm(p, 16, 3) - .5) * .3)); c = c * (.62 + .46 * r**.5)[..., None]; c = c * (.9 + .2 * fbm(p, 60, 4))[..., None]; return mix(c, hexc(rim), sstep(at, at + .06, b))
        return f
    fr = lambda rays: (lambda p, u, v: np.abs(np.sin(v * rays * PI))**.6 * .8 + fbm(p, 90, 3) * .2)
    n0 = len(m.parts); m.fin(.235, .885, 0, [(0, .03), (.05, .058), (.3, .068), (.6, .072), (.88, .08), (.97, .07), (1, .035)], [(0, .02), (.6, .035), (.9, .07), (1, .07)], web(21, '#1f9c98', '#1c4fae', '#3fe0de', .9), thick=.009)
    m.fin(.595, .885, PI, [(0, .025), (.1, .056), (.5, .062), (.88, .072), (1, .034)], [(0, .02), (.7, .05), (1, .065)], web(12, '#1f9c98', '#2456b0', '#3fe0de', .88), thick=.009)
    m.fin(.262, .335, 1.62, [(0, .1), (.2, .15), (.5, .155), (.8, .125), (1, .075)], [(0, .1), (.5, .075), (1, .03)], web(14, '#2bb0a0', '#1c3fa6', '#2f7fd0', .94, .15), mirror=True, thick=.008, out=1.95, sink=.06)
    m.fin(.3, .345, 2.8, [(0, .13), (.3, .11), (1, .045)], [(0, .075), (1, .03)], web(6, '#35c4b4', '#2a8fd0', '#46e4e0', .9), mirror=True, thick=.008)
    def caudal(p, a, b): c = web(15, '#1f8f9c', '#1f6fb4', '#38d3d6', .93, .1)(p, a, b); lobe = sstep(.36, .46, np.abs(a - .5)); return mix(c, hexc('#2346a8'), lobe * .8 * sstep(.12, .3, b) * (1 - sstep(.92, .96, b)))
    m.tail(.955, .152, [(0, .245), (.06, .205), (.16, .16), (.32, .13), (.5, .124), (.68, .13), (.84, .16), (.94, .205), (1, .245)], caudal, thick=.01)
    for q in m.parts[n0:]: q['bump'] = fr(16)
    c = m.surf(.105, .98, 0); r = .0165; c[2] = .052; c[0] -= r * .22
    for sg in (1, -1):
        q = c * np.array([sg, 1, 1])
        def eye(p, v, u, q=q): d = np.hypot(p[..., 1] - q[1], p[..., 2] - q[2]) / r; k = mix(np.broadcast_to(hexc('#e2953c'), p.shape), hexc('#2f9da4'), sstep(.62, .74, d)); k = mix(k, hexc('#0c0d10'), 1 - sstep(.4, .46, d)); return mix(k, hexc('#14323a'), sstep(.9, .98, d))
        m.ball(q, r, eye, nu=28, nv=20, share=.03)
    return m.build('parrotfish', 'scales', 60, .8, rough=.42)
S['parrotfish'] = _steephead


def _day_octopus():
    """Sitting on the seabed with its arms spread. The game folds the arms back when it swims by jet, and raises the skin when it hides."""
    m = Grown(); R = np.random.default_rng(5); line = []
    def smooth(pts, n): t = np.linspace(0, 1, len(pts)); q = np.linspace(0, 1, n); return np.stack([curve(list(zip(t, np.array(pts)[:, i])), q) for i in range(3)], -1)
    # The body: a loose bag behind the head, with the eyes standing up on top.
    path = smooth([(0, .385, .165), (0, .33, .176), (0, .25, .184), (0, .17, .176), (0, .1, .152), (0, .045, .1), (0, 0, .06)], 34); rad = curve([(0, .022), (.1, .055), (.28, .079), (.45, .074), (.6, .052), (.72, .05), (.86, .052), (1, .05)], np.linspace(0, 1, 34))
    for i in range(33): m.rod(path[i], path[i + 1], rad[i], rad[i + 1])
    eyes = []
    for sg in (1, -1):
        m.rod((sg * .018, .098, .16), (sg * .035, .1, .19), .032, .0225); eyes.append((sg * .046, .101, .195)); m.rod((sg * .046, .185, .133), (sg * .064, .125, .112), .017, .012)
    # Eight arms, each with a bend and a curled tip, and skin stretched between them near the mouth.
    ways = [17, 58, 101, 146]; arms = []
    for i, w in enumerate([a for a in ways] + [-a for a in ways]):
        w = math.radians(w + R.uniform(-5, 5)); long = R.uniform(.62, .7); n = 74; ds = long / (n - 1); hand = 1 if i < 4 else -1; bend = R.uniform(.3, .6) * hand; curl = R.uniform(8, 11) * hand; p = np.array([math.sin(w) * .035, -math.cos(w) * .035, .052]); P = [p]
        for k in range(1, n):
            t = k / (n - 1); turn = w + bend * math.sin(t * 5.2) * .8 + curl * max(0, t - .66)**1.55 * 2.1; p = p + np.array([math.sin(turn), -math.cos(turn), 0]) * ds; p[2] = .013 + .043 * (1 - lib_step(0, .2, t)) + .012 * math.sin(t * 9 + i) * lib_step(.25, .5, t) + .05 * lib_step(.85, 1, t); P.append(p.copy())
        P = np.array(P); r = curve([(0, .036), (.18, .029), (.45, .019), (.75, .0095), (1, .0042)], np.linspace(0, 1, n))
        for k in range(n - 1): m.rod(P[k], P[k + 1], r[k], r[k + 1])
        arms.append((P, r))
    order = sorted(range(8), key=lambda i: math.atan2(arms[i][0][14][0], -arms[i][0][14][1]))
    for j in range(8):
        A, B = arms[order[j]][0], arms[order[(j + 1) % 8]][0]
        for k in range(2, 17):
            q = np.linspace(0, 1, 9); sag = np.sin(q * PI)[:, None]; mid = A[k] * (1 - q)[:, None] + B[k] * q[:, None]; pull = np.array([mid[:, 0], mid[:, 1], mid[:, 2] * 0]).T * (-.12 - .2 * k / 17); L = mid + pull * sag + np.array([0, 0, -.004]) * sag
            for x in range(8): m.rod(L[x], L[x + 1], .0085, .0085)
    allp = np.concatenate([a[0] for a in arms]); allr = np.concatenate([a[1] for a in arms]); allt = np.tile(np.linspace(0, 1, 74), 8); tang = np.concatenate([np.gradient(a[0], axis=0) for a in arms]); tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    from mathutils.kdtree import KDTree
    tree = KDTree(len(allp))
    for i, q in enumerate(allp): tree.insert(q, i)
    tree.balance(); seen = {}
    def along(p):
        """The nearest place on an arm: how far along the arm, how far round it, and how close."""
        key = (len(p), float(np.abs(p[::997]).sum()))
        if key not in seen:
            f = np.array([(i, d) for _, i, d in (tree.find(q) for q in p.astype(float))]); i = f[:, 0].astype(int); off = p - allp[i]; T = tang[i]; along_ = (off * T).sum(1); side = np.stack([T[:, 1], -T[:, 0]], -1); x = (off[:, :2] * side).sum(1) / allr[i]; seen[key] = (allt[i] + along_ / .66, x, off[:, 2] / allr[i], f[:, 1] / allr[i], allr[i])
        return seen[key]
    def suckers(p, nrm):
        """Two rows of round suckers under each arm. 1 at the rim of each, and below 0 in its cup."""
        t, x, z, d, r = along(p); u = np.clip(t, 0, 1); count = u * 46 * (1 + .55 * u); row = np.where(x > 0, 0, .5); f = (count + row) % 1 - .5; q = np.hypot(f * 1.7, (np.abs(x) - .42) * 2.1); on = (nrm[:, 2] < .1) & (d < 1.5) & (p[:, 2] < .055); return np.where(on, np.exp(-((q - .55) / .16)**2) - np.exp(-(q / .3)**2) * .8, 0), np.where(on, 1 - lib_step(.6, .8, q), 0)
    def paint(p, nrm, near):
        t, x, z, d, r = along(p); n = fbm(p, 9, 2); fine = fbm(p, 42, 5); c = mix(np.broadcast_to(hexc('#8a4f31'), p.shape), hexc('#4a2a20'), sstep(.38, .68, n)); c = mix(c, hexc('#b98a5c'), sstep(.56, .74, fbm(p, 15, 8)) * .75); net = 1 - sstep(.05, .22, crack(p, 78)); c = mix(c, hexc('#331d18'), net * .4) * (.78 + .44 * fine)[:, None]
        arm = sstep(.05, .2, t) * (d < 1.6); low = sstep(.15, -.5, nrm[:, 2]); c = mix(c, hexc('#d9c4b0'), low * .75)
        # White spots along the edges of the arms, as this species has.
        f = np.abs((t * 40) % 1 - .5); dots = (1 - sstep(.2, .34, np.hypot(f, (np.abs(z - .15)) * .5))) * (np.abs(x) > .55) * arm * (p[:, 2] < .075); c = mix(c, hexc('#efe6d8'), dots * .85 * sstep(.2, .32, t)); rim, cup = suckers(p, nrm); c = mix(c, hexc('#f0ded0'), cup * .9); c = mix(c, hexc('#8a6a62'), np.clip(-rim, 0, 1) * .8)
        for e in eyes:  # a gold eye with a dark bar across it, and the dark ring that is a mark of an octopus
            q = p - np.array(e); o = np.sign(e[0]); y, h = q[:, 1], q[:, 2]; near_ = (p[:, 0] * o > .03); k = np.hypot(y, h); c = np.where((near_ & (k < .03))[:, None], mix(c, hexc('#2b1712'), 1 - sstep(.014, .02, k)), c); c = np.where(near_[:, None], mix(c, hexc('#d8a03c'), 1 - sstep(.0115, .0135, k)), c); c = np.where(near_[:, None], mix(c, hexc('#0b0809'), (1 - sstep(.0028, .0042, np.abs(h))) * (1 - sstep(.0085, .0105, np.abs(y)))), c)
        for sg in (1, -1): c = mix(c, hexc('#160c0b'), 1 - sstep(.006, .011, np.linalg.norm(p - np.array([sg * .068, .114, .11]), axis=1)))
        return c
    def relief(p, nrm):
        rim, _ = suckers(p, nrm); smooth_ = np.ones(len(p))
        for e in eyes: smooth_ *= sstep(.013, .018, np.linalg.norm(p - np.array(e), axis=1))
        return (sstep(.02, .3, crack(p, 78)) * .5 + fbm(p, 60, 3) * .5 + (1 - np.minimum(cells(p, 26, 9), .6)) * .9) * smooth_ + rim * 2.2
    return m.build('octopus', paint, .0052, 26000, (60, .9), .5, 2048, 3, relief, ((6400, 1024), (1150, 512)))
S['octopus'] = _day_octopus


def lib_step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def crack(p, scale, seed=31):
    """How far each point is from the edge of its cell, for skin with a net of fine folds."""
    q = p * scale + 100; i = np.floor(q).astype(np.int64); a = np.full(len(p), 9.0); b = a.copy()
    import lib
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz]); d = np.sqrt((((c + np.stack([lib._hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(3)], -1)) - q)**2).sum(-1)); b = np.where(d < a, a, np.minimum(b, d)); a = np.minimum(a, d)
    return b - a


# --- whales, dolphins and manatees ---------------------------------------------------------------------
def cetacean(name, top, belly, W, H, C, fluke, flip, dorsal=None, eye=(.17, 1.75, .006), extra=None, bump=('skin', 60, .35), **sk):
    m = Model(); m.body(W, H, C, skin(top, belly, **{**dict(line=-.35, soft=.2, mottle=.12), **sk})); f = fin_paint(top, rays=0)
    m.tail(.975, fluke[0], FLUKE(fluke[1]), f, flat=True, thick=.012)
    m.fin(flip[0], flip[1], 2.0, [(0, flip[2] * .85), (.4, flip[2]), (1, flip[2] * .5)], [(0, flip[3]), (1, flip[3] * .7)], f, mirror=True, thick=.014, out=2.0)
    if dorsal: m.fin(dorsal[0], dorsal[1], 0, [(0, dorsal[2] * .4), (.5, dorsal[2]), (1, dorsal[2] * .5)], [(0, .02), (1, dorsal[2] * .9)], f, thick=.012)
    m.eyes(eye[0], eye[1], eye[2], '#3a2f22')
    if extra: extra(m, f)
    return m.build(name, *bump, rough=.35)


ROR_W = [(0, .004), (.04, .036), (.14, .062), (.3, .068), (.55, .058), (.85, .02), (.96, .01), (1, .009)]
def throat(count, end):
    def paint_factory(top, belly, base):
        def f(p, s, a):
            c = base(p, s, a); g = np.abs(((a / (2 * PI)) * count) % 1 - .5) * 2
            m = (1 - sstep(.0, .35, g)) * sstep(.35, .5, -np.cos(a)) * (1 - sstep(end - .05, end, s)) * sstep(.02, .05, s)
            return mix(c, c * .35, m)
        return f
    return paint_factory


def rorqual(name, top, belly, dorsal, flip, grooves=90, **sk):
    m = Model(); H = [(0, .006), (.04, .028), (.14, .056), (.3, .068), (.55, .06), (.85, .026), (.96, .013), (1, .01)]
    base = skin(top, belly, **{**dict(line=-.5, soft=.3, mottle=.3), **sk}); m.body(ROR_W, H, [(0, .0), (.14, -.004), (1, .012)], throat(grooves, .52)(top, belly, base)); f = fin_paint(top, rays=0)
    m.tail(.975, .125, FLUKE(.08), f, flat=True, thick=.01); m.fin(.25, .3, 2.0, [(0, flip * .8), (.4, flip), (1, flip * .4)], [(0, .05), (1, .04)], f, mirror=True, thick=.012)
    m.fin(dorsal[0], dorsal[1], 0, [(0, dorsal[2] * .5), (.6, dorsal[2]), (1, dorsal[2] * .3)], [(0, .015), (1, .03)], f); m.eyes(.17, 1.75, .004, '#3a2f22')
    return m.build(name, 'skin', 60, .3, rough=.35)


S['blue-whale'] = lambda: rorqual('blue-whale', '#5f7f95', '#8fa9b8', (.75, .78, .012), .11, mottle=.9)
S['brydes-whale'] = lambda: rorqual('brydes-whale', '#454c52', '#cdd2d3', (.7, .75, .032), .09)
S['bowhead-whale'] = lambda: cetacean('bowhead-whale', '#1d2024', '#26292d', [(0, .01), (.05, .05), (.18, .098), (.4, .115), (.65, .085), (.88, .024), (1, .012)], [(0, .012), (.05, .05), (.18, .105), (.4, .115), (.65, .088), (.88, .03), (1, .014)], [(0, -.01), (.12, .012), (.3, 0), (1, .01)], (.16, .09), (.31, .38, .12, .05), eye=(.27, 2.0, .005), patches=[('#e8e9e6', .0, .1, 2.0, 3.2)])
S['common-dolphin'] = lambda: cetacean('common-dolphin', '#2f363d', '#e9ebe8', [(0, .006), (.06, .012), (.09, .04), (.2, .072), (.4, .082), (.7, .04), (.94, .011), (1, .01)], [(0, .006), (.06, .012), (.09, .046), (.2, .08), (.4, .092), (.7, .05), (.94, .02), (1, .012)], [(0, -.012), (.09, 0), (1, 0)], (.11, .08), (.27, .34, .11, .06), (.46, .56, .1), eye=(.14, 1.55, .007), patches=[('#d8b56a', .14, .46, 1.15, 2.05), ('#a9b1b5', .52, .9, 1.1, 2.0)])
S['amazon-river-dolphin'] = lambda: cetacean('amazon-river-dolphin', '#d99a94', '#eec2ba', [(0, .005), (.12, .011), (.16, .045), (.28, .075), (.45, .085), (.72, .045), (.94, .013), (1, .01)], [(0, .005), (.12, .012), (.16, .058), (.28, .08), (.45, .09), (.72, .052), (.94, .02), (1, .012)], [(0, -.02), (.12, -.015), (.18, .004), (1, 0)], (.13, .09), (.3, .4, .14, .06), (.55, .8, .022), eye=(.2, 1.4, .005), mottle=.35)


@species('west-indian-manatee', 'amazonian-manatee')
def _mana():
    import species as me
    name = me.current; amazon = name.startswith('amaz'); top = '#4b4e4d' if amazon else '#8a8478'
    m = Model(); m.body([(0, .04), (.05, .062), (.15, .09), (.4, .15), (.7, .1), (.86, .07), (1, .05)], [(0, .035), (.05, .06), (.15, .085), (.4, .13), (.7, .075), (.86, .028), (1, .014)], [(0, -.02), (.15, -.005), (1, 0)], skin(top, top, mottle=.5, patches=[('#e3cfc8', .32, .6, 2.6, 3.2)] if amazon else None))
    f = fin_paint(top, rays=0); m.tail(.93, .13, [(0, .1), (.2, .16), (.5, .19), (.8, .16), (1, .1)], f, flat=True, thick=.02); m.fin(.25, .32, 2.05, [(0, .15), (.5, .17), (1, .11)], [(0, .05), (1, .04)], f, mirror=True, thick=.02); m.eyes(.07, .95, .006, '#1a1410')
    for sg in (1, -1): m.ball(m.surf(.012, .45) * np.array([sg, 1, 1]), .006, plain('#1d1b19'), share=.01)
    return m.build(name, 'skin', 40, 1.4, rough=.6)


# --- seals, sea lions, otters, walrus -------------------------------------------------------------------
def pinniped(name, top, belly, head=1.0, fat=1.0, neck=1.0, lion=False, muzzle=1.0, extra=None, ears=False, eye=.012, **sk):
    m = Model()
    W = [(0, .012), (.03, .034 * head), (.09, .056 * head), (.17, .062 * neck), (.35, .105 * fat), (.55, .1 * fat), (.8, .05), (.95, .026), (1, .02)]
    H = [(0, .014 * muzzle), (.03, .034 * head), (.09, .056 * head), (.17, .064 * neck), (.35, .1 * fat), (.55, .094 * fat), (.8, .045), (.95, .02), (1, .014)]
    m.body(W, H, [(0, .012), (.1, .014), (.3, 0), (1, -.01)], skin(top, belly, **{**dict(line=-.15, soft=.45, mottle=.4), **sk})); f = fin_paint(top, rays=5 if not lion else 0, dark=.35)
    m.fin(.31, .4, 2.05, [(0, .2 if lion else .1), (.4, .23 if lion else .11), (1, .09 if lion else .07)], [(0, .1 if lion else .06), (1, .06)], f, mirror=True, thick=.016)
    for sg in (1, -1):
        m.foil(lambda a, sg=sg: np.array([sg * .014, -.475, -.012 + (a - .5) * .03]), [sg * .35, -.9, 0], [(0, .1), (.25, .13), (.5, .11), (.75, .13), (1, .1)], [(0, 0), (1, 0)], f, thick=.01, share=.05)
    m.eyes(.055, .95, eye, '#1a120c')
    m.ball((0, .5, .014), (.012, .008, .008), plain('#141010'), share=.01)
    r = np.random.default_rng(2)
    for sg in (1, -1):
        for i in range(9):
            c = m.surf(.02 + .008 * (i % 3), 1.5 + .18 * (i // 3)); c[0] *= sg; d = np.array([sg * 1.0, .35 - .3 * (i % 3), -.35])
            m.tube([c, c + d * .03, c + d * .055 + np.array([0, -.01, -.012])], .0008, plain('#e8e2d2'), nu=4, nv=6, share=.004)
        if ears: c = m.surf(.115, .95); c[0] *= sg; m.tube([c, c + np.array([sg * .012, -.03, -.004])], [(0, .006), (1, .001)], plain(top), nu=8, nv=8, share=.01)
    if extra: extra(m, f)
    return m.build(name, 'fur', 40, .7, rough=.42)


def seal_coat(back, belly, pale, dark):
    """Short fur with streaks and blotches that run along the body, thickest on the sides and belly."""
    def f(p, s, a):
        q = p * np.array([1, .42, 1]); up = np.cos(a); n = fbm(p, 6, 1)
        c = mix(np.broadcast_to(hexc(belly), p.shape), hexc(back), sstep(-.75, .35, up + (n - .5) * .7))
        low = 1 - sstep(-.2, .95, up)
        blot = fbm(q, 31, 5, 3) * .6 + fbm(q, 70, 9, 3) * .4
        c = mix(c, hexc(pale), sstep(.575 - .07 * low, .635 - .06 * low, blot) * (.4 + .5 * low) * sstep(.07, .16, s))
        c = mix(c, hexc(dark), sstep(.56, .66, fbm(q + 3, 36, 17, 3)) * .6)
        muzzle = 1 - sstep(.012, .05, s); c = mix(c, hexc('#8d8578'), muzzle * (1 - sstep(-.3, .5, up)) * .55)
        c = mix(c, hexc('#26221f'), (1 - sstep(.004, .010, np.abs(np.minimum(a, 2 * PI - a) - 1.98 + s * 2.6) * .05)) * (1 - sstep(.034, .05, s)) * .8)  # the line of the mouth, turned up at the end
        return c * (.86 + .28 * fbm(p * np.array([1, .3, 1]), 120, 3, 2))[..., None]
    return f


@species('weddell-seal')
def _():
    m = Model(); back = '#4b4742'
    # A small, blunt head on a body like a barrel, which narrows to the hind flippers.
    W = [(0, .012), (.012, .026), (.035, .036), (.075, .047), (.12, .054), (.19, .074), (.3, .112), (.44, .126), (.6, .108), (.76, .068), (.88, .038), (.95, .025), (1, .012)]
    H = [(0, .012), (.012, .024), (.035, .033), (.075, .046), (.12, .053), (.19, .073), (.3, .104), (.44, .112), (.6, .094), (.76, .058), (.88, .032), (.95, .02), (1, .01)]
    m.body(W, H, [(0, .004), (.05, .014), (.12, .02), (.3, .004), (.5, 0), (.8, -.016), (1, -.028)], seal_coat(back, '#77716a', '#b9b2a6', '#2f2c29'), nu=110, nv=210)
    def flip(p, a, b): return mix(np.broadcast_to(hexc('#3d3935'), p.shape), hexc('#6b655d'), sstep(.45, .7, fbm(p, 40, 3))) * (.8 + .2 * np.abs(np.sin(a * 5 * PI))**.5)[..., None]
    m.fin(.265, .335, 2.0, [(0, .085), (.3, .108), (.7, .088), (1, .06)], [(0, .075), (1, .06)], flip, out=2.2, mirror=True, thick=.013, share=.1, curl=.012)
    # Each hind flipper is a fan with a long toe at both edges.
    for sg in (1, -1): m.foil(lambda a, sg=sg: np.array([sg * (.012 + .008 * a), -.468, -.028 + (a - .5) * .034]), lambda a, sg=sg: np.array([sg * .3, -1.0, (a - .5) * .75]), [(0, .115), (.25, .098), (.5, .085), (.75, .098), (1, .115)], [(0, 0), (1, 0)], flip, thick=.009, share=.07, na=34)
    m.ball((0, -.492, -.0275), (.0135, .014, .011), plain('#45403b', '#2f2c29', 40), share=.012)  # closes the end of the body
    m.eyes(.052, .98, .0095, '#120c08', sink=.1)
    for sg in (1, -1): m.ball(m.surf(.004, .62) * np.array([sg, 1, 1]) + np.array([0, .002, 0]), (.0036, .003, .0052), plain('#0d0b0a'), share=.01, nu=12, nv=8)
    m.ball((0, .492, .009), (.0125, .0105, .0095), plain('#1b1715', '#2c2623', 60), share=.012)
    g = np.random.default_rng(2)
    for sg in (1, -1):
        for i in range(12):
            c = m.surf(.012 + .007 * (i % 4), 1.45 + .2 * (i // 4)); c[0] *= sg; d = np.array([sg, .3 - .22 * (i % 4), -.45 - .1 * (i // 4)]) * g.uniform(.8, 1.1)
            m.tube([c, c + d * .02, c + d * .036 + np.array([0, -.004, -.009])], .0006, plain('#d9d2c2'), nu=4, nv=6, share=.003)
    return m.build('weddell-seal', 'pelt', 40, .55, rough=.5)


@species('leopard-seal')
def _():
    """A long, flat, reptile-like head with a wide gape, a slim body and long front flippers. Nothing like the small, round head of a Weddell seal."""
    m = Model(); dark, pale, ink = hexc('#3f464b'), hexc('#c9cdca'), hexc('#23292d')
    W = [(0, .001), (.004, .014), (.015, .025), (.04, .033), (.075, .045), (.115, .056), (.15, .055), (.19, .053), (.27, .078), (.37, .094), (.5, .087), (.7, .058), (.85, .034), (.95, .022), (1, .016)]
    H = [(0, .001), (.004, .012), (.015, .02), (.04, .026), (.075, .037), (.115, .048), (.15, .05), (.19, .053), (.27, .077), (.37, .09), (.5, .082), (.7, .054), (.85, .03), (.95, .018), (1, .012)]
    def coat(p, s, a):
        aa = np.minimum(a, 2 * PI - a); n = fbm(p, 6, 1); back = 1 - sstep(-.22, .22, aa - 1.45 + (n - .5) * .9)
        c = mix(np.broadcast_to(pale, p.shape), dark, back) * (.86 + .28 * fbm(p, 30, 2))[..., None]
        thick = sstep(.38, .6, fbm(p, 5, 8))  # the spots gather in patches
        for scale, size, seed in ((34, .34, 11), (62, .36, 12), (95, .34, 13)):
            d = cells(p * np.array([1, .75, 1]), scale, seed) + (fbm(p, 120, seed) - .5) * .22; spot = 1 - sstep(size * .7, size, d)
            c = mix(c, ink, spot * (.35 + .65 * thick) * (1 - .45 * back)); 
        d = cells(p, 48, 31); c = mix(c, hexc('#8d9594'), (1 - sstep(.18, .27, d)) * back * .6 * thick)
        # The line of the mouth runs far back under the eye and turns up at its end.
        line = 1.95 - .35 * sstep(.05, .105, s); near = np.abs(aa - line) * .045; inside = 1 - sstep(.1, .108, s)
        c = mix(c, hexc('#dcdcd5'), (1 - sstep(.004, .011, near)) * inside * .55 * (aa > line)); return mix(c, hexc('#14100f'), (1 - sstep(.0014, .0028, near)) * inside)
    m.body(W, H, [(0, -.004), (.06, .0), (.12, .006), (.3, 0), (1, -.01)], coat, nv=190, power=2.15)
    f = fin_paint('#454c50', '#33393d', rays=5, dark=.3)
    m.fin(.345, .415, 2.0, [(0, .15), (.25, .185), (.6, .14), (1, .06)], [(0, .12), (.5, .1), (1, .06)], f, mirror=True, thick=.016, share=.14)
    for sg in (1, -1):
        m.foil(lambda a, sg=sg: np.array([sg * .012, -.475, -.012 + (a - .5) * .03]), [sg * .38, -.9, 0], [(0, .12), (.25, .14), (.5, .1), (.75, .14), (1, .12)], [(0, 0), (1, 0)], f, thick=.01, share=.06)
    m.eyes(.078, .92, .0085, '#1a120c', sink=.1)
    for sg in (1, -1): m.ball((sg * .007, .4965, .006), (.0035, .004, .0028), plain('#0c0a0a'), share=.008)
    for sg in (1, -1):
        for i in range(9):
            c = m.surf(.014 + .008 * (i % 3), 1.35 + .16 * (i // 3)); c[0] *= sg; d = np.array([sg * 1.0, .1 - .3 * (i % 3), -.3])
            m.tube([c, c + d * .014, c + d * .024 + np.array([0, -.005, -.005])], .0006, plain('#d8d2c2'), nu=4, nv=5, share=.003)
    return m.build('leopard-seal', 'fur', 40, .35, rough=.36)


S['ringed-seal'] = lambda: pinniped('ringed-seal', '#4f4c46', '#c9c5ba', head=.92, fat=1.3, spots=('#d5d1c4', 9, .34, 'top'))
S['grey-seal'] = lambda: pinniped('grey-seal', '#6b6a66', '#bdb9ae', head=1.12, fat=1.1, muzzle=1.9, spots=('#33322f', 10, .32, 'all'), eye=.01)
S['california-sea-lion'] = lambda: pinniped('california-sea-lion', '#4a3424', '#6b4d36', head=.9, fat=.82, neck=.95, lion=True, ears=True, mottle=.2)
S['galapagos-sea-lion'] = lambda: pinniped('galapagos-sea-lion', '#6b5138', '#94765a', head=.86, fat=.8, neck=.92, lion=True, ears=True, mottle=.25)
def _walrus():
    def tusks(m, f):
        for sg in (1, -1): m.tube([(sg * .028, .485, -.012), (sg * .034, .49, -.07), (sg * .03, .478, -.15)], [(0, .011), (.6, .008), (1, .002)], plain('#efe6cf', '#c9b88e'), share=.03)
        for sg in (1, -1): m.ball((sg * .02, .487, .0), (.028, .022, .024), plain('#9a7a62', '#6b4c3a', 60), share=.03)
    return pinniped('walrus', '#7d5a48', '#9a7059', head=1.05, fat=1.5, neck=1.35, muzzle=2, eye=.006, mottle=.6, extra=tusks)
S['walrus'] = _walrus


@species('sea-otter', 'giant-otter')
def _ott():
    import species as me
    name = me.current; sea = name == 'sea-otter'; top = '#4a3325' if sea else '#5a3a24'; face = ('#b59a7c', .12) if sea else None
    m = Model(); L = .78 if sea else .62  # where the tail begins
    m.body([(0, .012), (.03, .034), (.08, .052), (.15, .048), (.35, .07), (L - .08, .055), (L, .024), (1, .006)], [(0, .012), (.03, .03), (.08, .046), (.15, .048), (.35, .066), (L - .08, .052), (L, .02 if sea else .014), (1, .004)], [(0, 0), (1, 0)], skin(top, top, mottle=.35, face=face, patches=None if sea else [('#e8d6b0', .1, .2, 2.2, 3.2)]))
    f = plain(top, '#2a1a10')
    for sg in (1, -1):
        for s, l in ((.24, .09), (L - .1, .12)):
            c = m.surf(s, 2.3); c[0] *= sg; m.tube([c, c + np.array([sg * .02, .02, -.04]), c + np.array([sg * .03, .035 if s < .5 else -.07, -l * .7])], [(0, .024), (.6, .015), (1, .017)], f, share=.04, flat=.6)
        c = m.surf(.09, .8); c[0] *= sg; m.ball(c, (.009, .006, .009), f, share=.01)
        for i in range(8):
            c = m.surf(.022, 1.4 + .1 * i); c[0] *= sg; m.tube([c, c + np.array([sg * .045, .008 - .004 * i, -.012])], .0009, plain('#efe6d6'), nu=4, nv=5, share=.004)
    m.eyes(.045, .85, .006, '#140d08'); m.ball((0, .5, .006), (.012, .007, .009), plain('#120c0a'), share=.01)
    return m.build(name, 'fur', 40, 1.2, rough=.7)


# --- birds and reptiles ---------------------------------------------------------------------------------
@species('cape-gannet')
def _():
    m = Model(); m.body([(0, .003), (.1, .012), (.14, .03), (.24, .036), (.45, .075), (.75, .045), (1, .008)], [(0, .003), (.1, .014), (.14, .032), (.24, .036), (.45, .072), (.75, .042), (1, .006)], [(0, 0), (1, 0)], skin('#f2f2ee', '#f7f7f3', patches=[('#e7c25a', .12, .27, 0, 3.2), ('#aebfca', 0, .12, 0, 3.2), ('#17181a', .11, .135, 0, 3.2)]))
    def wing(p, a, b): return mix(np.broadcast_to(hexc('#f2f2ee'), p.shape), hexc('#1b1a19'), np.maximum(sstep(.5, .62, b), sstep(.72, .8, a)))
    m.fin(.33, .52, 1.45, [(0, .85), (.3, .9), (1, .5)], [(0, .22), (1, .1)], wing, mirror=True, thick=.012, share=.2, curl=.05); m.tail(.95, .03, [(0, .06), (.5, .18), (1, .06)], fin_paint('#1b1a19'), flat=True); m.eyes(.15, 1.1, .008, '#d9e4ea')
    return m.build('cape-gannet', 'fur', 30, .8, rough=.7)


def nod(m, y, z, angle, soft=.09):
    """Turns the head down round the neck, as a penguin holds it when it stands. The game straightens it to swim."""
    def turn(P):
        t = -angle * sstep(y - soft, y + soft, P[..., 1]); dy, dz = P[..., 1] - y, P[..., 2] - z
        return np.stack([P[..., 0], y + dy * np.cos(t) - dz * np.sin(t), z + dy * np.sin(t) + dz * np.cos(t)], -1)
    for part in m.parts: part['P'] = turn(part['P'])
    return turn


@species('adelie-penguin')
def _():
    m = Model(); black, white = '#1b1e24', '#f3f2ec'
    W = [(0, .006), (.02, .02), (.045, .04), (.085, .055), (.13, .057), (.18, .06), (.25, .078), (.36, .108), (.52, .128), (.68, .131), (.8, .112), (.9, .07), (.97, .034), (1, .012)]
    H = [(0, .006), (.02, .022), (.045, .044), (.085, .06), (.13, .061), (.18, .064), (.25, .083), (.36, .111), (.52, .13), (.68, .131), (.8, .108), (.9, .066), (.97, .032), (1, .01)]
    def coat(p, s, a):
        aa = np.minimum(a, 2 * PI - a); n = fbm(p, 22, 1) - .5; ss = s + n * .008
        # The whole head and throat are black. Behind them the black narrows to the back, with a point at the shoulder.
        edge = np.interp(s, [0, .165, .185, .215, .3, .45, .7, .86, .94, 1], [4, 4, 2.55, 1.95, 1.62, 1.5, 1.52, 1.66, 1.95, 2.1]) + n * .07
        k = 1 - sstep(-.022, .022, aa - edge)
        tips = noise(p * np.array([1, .5, 1]), 210, 3)
        dark = mix(np.broadcast_to(hexc(black), p.shape), hexc('#4a5767'), sstep(.55, .95, tips) * .55 * sstep(.17, .3, ss)) * (.85 + .3 * fbm(p, 9, 2))[..., None]
        pale = mix(np.broadcast_to(hexc(white), p.shape), hexc('#d6d4cb'), sstep(.45, .75, fbm(p * np.array([1, .4, 1]), 26, 7)) * .5)
        return mix(pale, dark, k)
    m.body(W, H, [(0, -.004), (.05, 0), (.13, .004), (.3, .004), (.6, -.012), (.85, .004), (1, .02)], coat, nu=120, nv=230)
    # A short bill: feathers cover its base, and the rest is dark with a dull red-brown patch.
    def bill(p, a, b): return mix(mix(np.broadcast_to(hexc('#1c1a1b'), p.shape), hexc('#4f2a22'), sstep(.42, .55, a) * (1 - sstep(.68, .82, a))), hexc('#0f0e0f'), 1 - sstep(.0, .035, np.abs(b - .97)))
    m.tube([(0, .47, .002), (0, .505, .002), (0, .535, -.002), (0, .552, -.011)], [(0, .023), (.4, .0155), (.8, .009), (1, .002)], bill, nu=20, nv=36, share=.05, flat=1.15)
    # Flippers: dark above with a white edge behind, and white below with a dark tip.
    def wing(side):
        def f(p, a, b): return mix(mix(np.broadcast_to(hexc(black), p.shape), hexc('#3d4856'), sstep(.55, .9, noise(p, 190, 5)) * .5), hexc(white), sstep(.86, .93, a) if side else 0 * a)
        return f
    m.fin(.265, .385, 1.52, [(0, .285), (.35, .315), (.75, .29), (1, .235)], [(0, .2), (.6, .17), (1, .12)], wing(True), out=1.95, mirror=True, thick=.0115, share=.13, curl=.02, sink=.2)
    # A brush of long, stiff tail feathers that starts inside the body.
    for i, t in enumerate(np.linspace(-1, 1, 11)):
        r = .2 - .045 * abs(t); m.tube([(t * .022, -.43, .02), (t * .036, -.43 - r * .5, .034 - .006 * abs(t)), (t * .052, -.43 - r, .042 - .014 * abs(t))], [(0, .012), (.5, .0095), (1, .0015)], plain('#16181c', '#2b3038', 40), nu=10, nv=16, share=.015, flat=.34)
    pink = plain('#dba193', '#c07f74', 34, .8)
    for sg in (1, -1):
        hip = np.array([sg * .045, -.33, -.03]); heel = np.array([sg * .056, -.515, -.036])
        m.tube([hip, (hip + heel) / 2 + np.array([0, -.01, 0]), heel], [(0, .03), (.35, .046), (.6, .036), (.82, .019), (1, .0145)], lambda p, a, b: mix(np.broadcast_to(hexc(white), p.shape), hexc('#d59b8d'), sstep(.74, .8, a + (fbm(p, 60) - .5) * .12)), nu=18, nv=26, share=.03)
        toes = [heel + np.array([sg * o, -.012, -l]) for o, l in ((-.026, .075), (.006, .092), (.038, .074))]
        for e in toes:
            m.tube([heel + np.array([0, .002, .012]), (heel + e) / 2 + np.array([0, .004, 0]), e], [(0, .0125), (.6, .0095), (1, .006)], pink, nu=12, nv=18, share=.014, flat=.8); m.tube([e + np.array([0, .003, .004]), e + np.array([0, .002, -.01]), e + np.array([0, -.006, -.02])], [(0, .005), (1, .0008)], plain('#1d1816'), nu=8, nv=10, share=.006)
        # Webs join the toes.
        A = np.linspace(0, 1, 9); fan = []
        for x in np.linspace(0, 2, 17): i = min(int(x), 1); fan.append(heel[None] + np.array([0, -.004, .006]) + ((toes[i] * (1 - x + i) + toes[i + 1] * (x - i)) - heel)[None] * (A * (.93 - .16 * math.sin((x - i) * PI)))[:, None])
        fan = np.array(fan); m.add(np.concatenate([fan + np.array([0, .003, 0]), fan[::-1] - np.array([0, .003, 0])]), lambda p, u, v: pink(p, v, u), .014)
    # The white ring is bare skin that stands out round the eye.
    e = m.surf(.082, 1.12, .035); seat = []  # where the eye is once the head has turned
    for sg in (1, -1):
        c = e * np.array([sg, 1, 1]); m.ball(c, (.0105, .0135, .0135), lambda p, a, b: mix(np.broadcast_to(hexc('#0b0908'), p.shape), hexc('#f4f3ef'), sstep(.0078, .009, np.hypot(p[..., 1] - seat[0][1], p[..., 2] - seat[0][2]))), nu=32, nv=26, share=.03)
    seat.append(nod(m, .325, -.012, 1.32)(e))
    return m.build('adelie-penguin', 'feathers', 130, .28, rough=.62)


@species('atlantic-puffin')
def _():
    m = Model(); m.body([(0, .008), (.1, .022), (.16, .07), (.26, .075), (.5, .13), (.8, .08), (1, .02)], [(0, .015), (.1, .06), (.16, .08), (.26, .08), (.5, .12), (.8, .07), (1, .012)], [(0, 0), (1, 0)], skin('#17181b', '#f4f3ee', line=.05, soft=.08, patches=[('#d9dbd8', .14, .27, .75, 2.2), ('#e2572b', .0, .1, 0, 3.2), ('#e8c04a', .1, .125, 0, 3.2), ('#4d6076', .075, .1, 0, 3.2)]))
    f = fin_paint('#17181b'); m.fin(.34, .5, 1.45, [(0, .42), (.4, .45), (1, .25)], [(0, .17), (1, .1)], f, mirror=True, thick=.014, share=.16); m.tail(.95, .05, [(0, .08), (.5, .1), (1, .08)], f, flat=True)
    for sg in (1, -1): m.tube([(sg * .035, -.36, -.05), (sg * .04, -.5, -.06)], [(0, .014), (1, .02)], plain('#e8692b'), flat=.5)
    m.eyes(.17, 1.0, .012, '#a5452e'); return m.build('atlantic-puffin', 'fur', 30, .8, rough=.7)


@species('marine-iguana')
def _():
    m = Model(); m.body([(0, .025), (.04, .042), (.1, .046), (.15, .04), (.28, .072), (.42, .055), (.5, .03), (1, .004)], [(0, .025), (.04, .04), (.1, .045), (.15, .04), (.28, .058), (.42, .052), (.5, .04), (.8, .024), (1, .004)], [(0, 0), (1, 0)], skin('#35332f', '#57524a', mottle=.8, patches=[('#7a3f38', .2, .42, .7, 1.6)]))
    for s in np.linspace(.06, .92, 46):
        c = m.surf(float(s), 0); m.tube([c, c + np.array([0, -.012, .035 * (1 - s * .7)])], [(0, .006), (1, .001)], plain('#6a665c', '#3a3833'), nu=6, nv=6, share=.006)
    for sg in (1, -1):
        for s, fw in ((.2, 1), (.42, -1)):
            c = m.surf(s, 1.9); c[0] *= sg; k = c + np.array([sg * .07, .02 * fw, -.01]); e = k + np.array([sg * .02, .05, -.06]); m.tube([c, k, e], [(0, .022), (.5, .017), (1, .012)], plain('#35332f', '#5a554c'), share=.03)
            for d in np.linspace(-.6, .6, 5): m.tube([e, e + np.array([sg * .03 * math.cos(d), .035 * math.cos(d) + sg * d * .02, -.012]), e + np.array([sg * .045, .055 + d * .03, -.022])], [(0, .006), (1, .002)], plain('#26241f'), nu=6, nv=8, share=.008)
    m.eyes(.05, .95, .008, '#7a5a2a'); return m.build('marine-iguana', 'warts', 80, 1.4, rough=.75)


@species('icefish')
def _():
    """The long, flat snout and wide mouth take up most of the head, which is nearly a third of the fish."""
    m = Model(); top, side, belly, bar = hexc('#6f6d64'), hexc('#a5a69c'), hexc('#e3e5df'), hexc('#45453f')
    W = [(0, .001), (.003, .018), (.015, .034), (.06, .043), (.12, .051), (.17, .063), (.23, .078), (.3, .07), (.42, .05), (.62, .032), (.85, .015), (.96, .01), (1, .008)]
    H = [(0, .001), (.003, .006), (.015, .013), (.06, .019), (.11, .027), (.16, .043), (.22, .057), (.3, .062), (.42, .055), (.62, .039), (.85, .019), (.96, .016), (1, .015)]
    def coat(p, s, a):
        aa = np.minimum(a, 2 * PI - a); n = fbm(p, 9, 1); c = mix(np.broadcast_to(top, p.shape), side, sstep(.5, 1.5, aa + (n - .5))); c = mix(c, belly, sstep(1.6, 2.3, aa + (n - .5) * .6)); c = c * (.82 + .36 * fbm(p, 34, 2))[..., None]
        for at in (.36, .49, .62, .75, .87):  # uneven dark bars that fade towards the belly
            d = np.abs(s - at + (fbm(p, 13, 6) - .5) * .06 + .015 * aa); c = mix(c, bar, (1 - sstep(.014, .034, d)) * (1 - sstep(1.5, 2.3, aa)) * .75)
        c = mix(c, bar, (1 - sstep(.2, .34, cells(p, 40, 5))) * (1 - sstep(.9, 1.8, aa)) * .4)
        line = 1.72 + .12 * sstep(.05, .15, s); near = np.abs(aa - line) * .05; inside = 1 - sstep(.145, .152, s)
        c = mix(c, hexc('#efeae0'), (1 - sstep(.003, .009, near)) * inside * .6); c = mix(c, hexc('#1d1a18'), (1 - sstep(.0012, .0026, near)) * inside)
        gill = np.abs(s - .275 - .02 * np.cos(aa * 1.3)); return mix(c, bar, (1 - sstep(.001, .004, gill)) * sstep(.8, 1.1, aa) * (1 - sstep(2.5, 2.8, aa)) * .7)
    m.body(W, H, [(0, -.012), (.12, -.012), (.24, -.002), (.4, 0), (1, .004)], coat, nv=180, power=2.2)
    pale = fin_paint('#9d9d92', '#c3c5bd', rays=16, dark=.45); sail = fin_paint('#6b6a62', '#2f302d', rays=7, dark=.45, at=.45)
    m.fin(.285, .385, 0, [(0, .03), (.12, .105), (.4, .1), (.75, .06), (1, .004)], [(0, .03), (1, .05)], sail, thick=.005)
    m.fin(.43, .93, 0, [(0, .004), (.05, .05), (.2, .06), (.6, .05), (.92, .034), (1, .004)], [(0, .015), (1, .035)], fin_paint('#96968b', '#bfc1b8', rays=36, dark=.45), thick=.004)
    m.fin(.5, .93, PI, [(0, .004), (.06, .034), (.6, .034), (.92, .024), (1, .004)], [(0, .015), (1, .03)], fin_paint('#b4b6ad', rays=32, dark=.4), thick=.004)
    m.tail(.97, .07, [(0, .055), (.2, .083), (.5, .094), (.8, .083), (1, .055)], fin_paint('#8b8b80', '#6a6a61', rays=13, dark=.45), thick=.005)
    # The side fins are broad fans that lie back along the body.
    m.foil(lambda a: m.surf(.3 + .012 * a, 1.2 + .85 * a, .1), lambda a: np.array([.42, -1, (.5 - a) * 1.1]), [(0, .1), (.3, .15), (.65, .15), (1, .09)], [(0, 0), (1, 0)], pale, mirror=True, thick=.004, share=.16)
    m.fin(.215, .245, 2.55, [(0, .1), (.4, .085), (1, .045)], [(0, .055), (1, .03)], fin_paint('#c9cac2', '#8d8d83', rays=5, dark=.4), mirror=True, thick=.006)
    m.eyes(.178, .9, .028, '#8f7c4e', sink=.28); return m.build('icefish', 'skin', 90, .35, rough=.24)


# --- molluscs --------------------------------------------------------------------------------------------
def arms(m, n, base_y, base_r, length, r, paint, spread=.35, z=0, seed=1, droop=.3, share=.05, wave=.1):
    g = np.random.default_rng(seed)
    for i in range(n):
        a = 2 * PI * (i + .5) / n; d = np.array([math.sin(a), 0, math.cos(a)]); p0 = np.array([0, base_y, z]) + d * base_r; pts = [p0]
        for k in range(1, 7):
            t = k / 6; pts.append(p0 + d * spread * length * t**.8 + np.array([g.uniform(-wave, wave) * t * length * .4, -length * t, g.uniform(-wave, wave) * t * length * .4]))
        m.tube(pts, [(0, r), (.4, r * .62), (1, r * .08)], paint, share=share, nu=10, nv=30)


@species('vampire-squid')
def _():
    """A soft, round body with two fins like ears and very large eyes. Its eight arms are joined nearly to their tips by a web."""
    m = Model(); red, deep = '#571a17', '#1f0708'; long = .54  # where the head ends and the arms begin
    def velvet(p, *_):
        """Dull, dark skin: soft clouds of colour, and the tiny dots of its colour cells."""
        c = mix(np.broadcast_to(hexc(red), p.shape), hexc(deep), sstep(.34, .68, fbm(p, 7, 3)) * .8); c = mix(c, hexc('#7a2c22'), sstep(.55, .75, fbm(p, 17, 11)) * .45)
        c = mix(c, hexc('#190506'), (1 - sstep(.1, .24, cells(p, 78, 4))) * .55); return c * (.78 + .4 * fbm(p, 60, 8, 3))[..., None]
    def coat(p, s, ang):
        # Behind each fin is a light organ, which looks like a pale spot under a lid of skin.
        c = velvet(p); spot = np.hypot((p[..., 1] - .44) / .009, (np.abs(p[..., 0]) - .062) / .009); up = p[..., 2] > 0
        return mix(mix(c, hexc(deep), (1 - sstep(1.1, 1.9, spot)) * up), hexc('#8a5a50'), (1 - sstep(.4, .8, spot)) * up * .8)
    W = [(0, .001), (.015, .045), (.06, .09), (.17, .137), (.34, .163), (.52, .162), (.68, .147), (.8, .143), (.9, .138), (1, .117)]
    m.body(W, [(s, r * (.94 if .1 < s < .9 else 1)) for s, r in W], [(0, 0), (1, 0)], coat)
    for part in m.parts: part['P'][..., 1] = .5 - (.5 - part['P'][..., 1]) * long
    def on(s, a, sink=0.):
        q = m.surf(s, a, sink); q[1] = .5 - s * long; return q
    # The same bell as in `looks.ts`, which turns it inside out when the animal folds its arms over itself.
    top = .5 - long; bell = lambda t: .115 + .15 * np.sin(np.clip(t, 0, 1) * 2.1); reach = top + .5
    n = 193; a = np.linspace(0, 2 * PI, n); t = np.linspace(0, 1, 52); arm = np.abs(np.cos(a * 4))[:, None]  # 1 at each arm
    down = t[None] * (.66 + .27 * arm**1.3); slack = (1 - arm**.8) * np.sin(PI * np.clip(t, 0, 1) * .62)[None]
    # Between the arms the web hangs loose: it sags inwards and gathers in folds that run down from the head.
    sag = .036 * slack + .0045 * np.sin(a * 44 + 2.2 * np.sin(a * 3))[:, None] * slack * sstep(.1, .5, t)[None]
    outside = lambda p, u, v: mix(velvet(p), hexc(deep), sstep(.35, 1, v) * .7)
    inside = lambda p, u, v: mix(np.broadcast_to(hexc('#150607'), p.shape), hexc('#2e0e10'), sstep(.4, .65, fbm(p, 15, 5)))
    for lay, paint in ((.006, outside), (-.006, inside)):
        r = bell(down) - sag + lay * np.sin(PI * np.clip(t[None] * .6 + .1, 0, 1)); m.add(np.stack([np.sin(a)[:, None] * r, top - down * reach, np.cos(a)[:, None] * r], -1), paint, .3, None, True)
    for i in range(8):
        w = 2 * PI * i / 8; d = np.array([math.sin(w), 0, math.cos(w)]); side = np.array([math.cos(w), 0, -math.sin(w)]); g = np.random.default_rng(60 + i); lean, hook = g.uniform(-.02, .02), g.uniform(.02, .05)
        at = lambda t: d * float(bell(t) - .006 - hook * sstep(.8, 1, t)) + side * lean * float(sstep(.7, 1, t)) + np.array([0, top - t * reach, 0])
        m.tube([at(t) for t in np.linspace(0, 1, 13)], [(0, .024), (.3, .021), (.65, .014), (.9, .007), (1, .002)], lambda p, v, u: mix(velvet(p), hexc(deep), sstep(.4, 1, v) * .55), share=.05, nu=12, nv=36)
        for k in range(11):  # soft spines along the inside of each arm, and a sucker between each pair near the tip
            t_ = .2 + .068 * k; b = at(t_) - d * .008
            for sg in (1, -1): m.tube([b, b - d * .02 + side * sg * .012, b - d * .032 + side * sg * .022], [(0, .0035), (1, .0008)], plain('#8c4a44'), nu=5, nv=5, share=.002)
            if t_ > .5: m.ball(b - d * .008, [.005, .005, .005], plain('#a3695d'), nu=8, nv=6, share=.002)
    ear = lambda p, a, b: mix(velvet(p), hexc('#6e2a22'), (sstep(.25, .9, b) * (.25 + .25 * np.abs(np.sin(a * 26))))) 
    for sg in (1, -1):
        m.foil(lambda k, sg=sg: on(.2 + .2 * k, sg * (1.32 + .1 * k), .2), [sg * 1, .22, .34], [(0, .07), (.15, .125), (.45, .155), (.75, .14), (1, .08)], [(0, -.03), (.5, .01), (1, .05)], ear, thick=.03, nb=20, share=.1, curl=.03)
        # The eye looks out from a fold of skin, and only its front shows.
        c = on(.84, sg * 1.5, .2); r = .05; out = np.array([sg * 1., -.12, .1]); out /= np.linalg.norm(out); x = np.cross([0, 0, 1.], out); x /= np.linalg.norm(x); y = np.cross(out, x)
        def eye(p, v, u, c=c, r=r, out=out, x=x, y=y):
            q = (p - c) / r; e = np.hypot(q @ x, q @ y); col = mix(np.broadcast_to(hexc('#2c4152'), p.shape), hexc('#54758a'), sstep(.4, .7, fbm(q, 6, 2)) * .5); col = mix(col, hexc('#5a1d1a'), sstep(.62, .74, e))
            return mix(col, np.array([.008, .008, .014]), 1 - sstep(.46, .52, e))
        m.ball(c, r, eye, nu=40, nv=30, share=.07)
        ring = np.linspace(0, 2 * PI, 49); rows = []
        for h in np.linspace(0, 1, 9):  # the lid: it rises out of the head, rolls over and comes to rest on the eye
            rad = r * (1.42 - .7 * h); lift = r * (.3 + .62 * math.sin(h * PI * .62)); rows.append(c + np.cos(ring)[:, None] * x * rad + np.sin(ring)[:, None] * y * rad * .95 + out * lift)
        m.add(np.stack(rows, 1), lambda p, u, v: mix(velvet(p), hexc(deep), sstep(.6, 1, v) * .8), .05, None, True)
    return m.build('vampire-squid', 'skin', 46, .55, rough=.6)


@species('giant-clam')
def _():
    """Two shells with deep folds that fit into each other, hinge down, and the soft mantle spread between them."""
    m = Model(); n = 260; f = np.linspace(-1, 1, n); folds = 4.5
    turn = f * 1.38; wave = np.cos(f * PI * folds); ends = np.clip(1 - np.abs(f)**5, 0, 1)
    reach = .5 / np.sqrt((np.sin(turn) / 1.0)**2 + (np.cos(turn) / 1.16)**2)
    def valve(sg, t, inside=0.0):
        """Points on one shell, from the hinge (t = 0) to the lip (t = 1)."""
        ridge = wave * sg; r = reach * (1 + .13 * ridge * ends * t**2) * t
        round_ = .18 * np.sin(np.clip(t, 0, 1)**.62 * PI * .62) * (.04 + .96 * ends**.6)
        x = sg * (round_ - inside) + .05 * wave * ends * t**1.3
        return np.stack([x, np.sin(turn) * r, np.cos(turn) * r - .3], -1)
    def crust(p, u, v):
        g = fbm(p, 9, 3); c = mix(np.broadcast_to(hexc('#a9a492'), p.shape), hexc('#7f7d62'), sstep(.38, .62, g)); c = mix(c, hexc('#d8d2c2'), sstep(.5, .68, fbm(p, 24, 8)) * .75)
        c = mix(c, hexc('#8d6470'), sstep(.6, .7, fbm(p, 13, 21)) * .55); c = mix(c, hexc('#565a3e'), sstep(.58, .74, fbm(p, 33, 31)) * .6)  # pink and green algae that grow on it
        return c * (.72 + .5 * fbm(p, 70, 4, 3))[..., None]
    for sg in (1, -1):
        t = np.linspace(.03, 1, 86); grow = np.array([valve(sg, x) for x in t])
        # Growth lines: each year's edge stands out a little, most of all on the ribs.
        step = ((t * 11) % 1)**2 * .012 * sstep(.15, .5, t); out = np.stack([np.full(n, sg * 1.0), f * .5, np.full(n, -.1)], -1); grow = grow + out[None] * (step[:, None] * (1 + .8 * wave * sg)[None])[..., None]
        lump = (fbm(grow, 11, 40 + sg) - .5) * .03 + (fbm(grow, 37, 44 + sg) - .5) * .014; grow = grow + out[None] * (lump * sstep(.05, .3, t)[:, None])[..., None]
        lip = grow[-1]; inner = np.array([lip + np.array([-sg * .006, 0, .005]), lip + np.array([-sg * .016, 0, .002])] + [valve(sg, x, .022) for x in np.linspace(.97, .6, 12)])
        P = np.concatenate([grow, inner]); rim = len(t) / len(P)
        m.add(P, lambda p, u, v: mix(crust(p, u, v), hexc('#eeeae0') * .96, sstep(rim - .02, rim, u)), 1.0 if sg > 0 else .9)
    # The mantle fills the shells to the top. Its two thick, wavy edges swell up over the lips and hang down outside them.
    A, B = valve(1, .985), valve(-1, .985); k = np.linspace(-1, 1, 110); rows = []
    away = np.stack([0 * f, np.sin(turn), np.cos(turn)], -1)  # from the hinge towards the lip
    for x in k:
        e = abs(x); sg = 1. if x > 0 else -1.; inner = min(e / .72, 1); side = sg * np.array([1., 0, 0]); q = B + (A - B) * (sg * inner * .5 + .5)
        # The last part rolls round the lip: up from the inside, over the top and down the outside.
        roll = np.clip((e - .72) / .28, 0, 1) * PI * 1.12; fat = .03 + .005 * np.sin(f * 57 + np.sin(f * 9) * 2); swell = float(sstep(.25, 1, inner))
        q = q - side * (fat * swell * np.cos(roll) * (.25 + .75 * ends))[:, None] + away * ((fat * np.sin(roll) * (1 if roll < PI else 1.9) - .05 * (1 - inner)**1.5) * (.2 + .8 * ends))[:, None]
        q = q + away * (.011 * np.sin(f * 61 + x * 5) * np.sin(PI * inner) * ends)[:, None]; rows.append(q + away * (.006 * (fbm(q, 24, 7) - .5))[:, None])
    def flesh(p, u, v):
        x = np.abs(u * 2 - 1); g = fbm(p, 10, 6); c = mix(np.broadcast_to(hexc('#7a6231'), p.shape), hexc('#4b4422'), sstep(.38, .62, g)); c = mix(c, hexc('#a8924a'), sstep(.52, .7, fbm(p, 23, 9)) * .7)
        lines = np.abs(np.sin((fbm(p, 13, 12) * 2.4 + x * 1.3) * 11)); c = mix(c, hexc('#37351b'), (1 - sstep(.0, .35, lines)) * .55)
        # Rows of shining blue-green rings, which are thickest near the edge.
        spot = cells(p, 27, 5); near = sstep(.3, .6, x); c = mix(c, hexc('#1f6f7c'), (1 - sstep(.2, .3, spot)) * near * .9); c = mix(c, hexc('#56d0c4'), (1 - sstep(.1, .17, spot)) * near)
        return mix(c, mix(np.broadcast_to(hexc('#2b5f63'), p.shape), hexc('#4f9484'), sstep(.4, .6, fbm(p, 18, 15))), sstep(.86, .97, x) * .7)
    M = np.stack(rows, 0); m.add(M, flesh, 1.1)
    # Water comes in through a long slit and goes out through a short tube.
    mid = M[len(k) // 2]; a = mid[int(n * .3):int(n * .47)][::6] + np.array([0, 0, .004]); m.tube(a, [(0, .002), (.5, .012), (1, .002)], plain('#17130c', '#2d2413', 30), nu=12, nv=30, share=.03, flat=.5)
    o = mid[int(n * .64)]; ring = np.linspace(0, 2 * PI, 30); tube = [np.stack([np.cos(ring) * r, np.sin(ring) * r * 1.15, np.full(30, z)], -1) + o for r, z in ((.05, -.008), (.034, .012), (.027, .034), (.022, .042), (.017, .034), (.013, 0))]
    m.add(np.array(tube).transpose(1, 0, 2), lambda p, u, v: mix(flesh(p, .5 + 0 * u, v), hexc('#120f0a'), sstep(.74, .9, v)), .05, None, True)
    return m.build('giant-clam', 'crust', 60, 1.0, rough=.72)


@species('ammonite')
def _():
    m = Model(); n, k = 260, 26; th = np.linspace(0, 2 * PI * 3.2, n); R = .5 * np.exp((th - th[-1]) * .165); a = np.linspace(0, 2 * PI, k); r = R * .34  # wide enough for each turn to rest on the last
    rib = 1 + .06 * np.abs(np.sin(th * 9)); r = r * rib; rc = R - r * .9
    P = np.stack([np.sin(a)[:, None] * r * .75, np.cos(th)[None] * (rc[None] + np.cos(a)[:, None] * r), np.sin(th)[None] * (rc[None] + np.cos(a)[:, None] * r)], -1)
    def paint(p, u, v): return mix(np.broadcast_to(hexc('#d9bd8c'), p.shape), hexc('#7a4a2a'), sstep(.45, .6, fbm(p, 9, 2)) * .7 + .25 * np.abs(np.sin(v * 2 * PI * 3.2 * 9 / 2)))
    m.add(P, lambda p, u, v: paint(p, u, v), 1.0, None, True); e = th[-1]; c = np.array([0, math.cos(e) * rc[-1], math.sin(e) * rc[-1]]); t = np.array([0, -math.sin(e), math.cos(e)])
    m.ball(c + t * .05, (.1, .1, .12), plain('#c9715a', '#8a3f34')); g = np.random.default_rng(3)
    for i in range(8):
        d = np.array([math.sin(i * PI / 4), math.cos(i * PI / 4) * .6, 0]); m.tube([c + t * .1 + d * .06, c + t * .2 + d * .1, c + t * .34 + d * .13 + g.uniform(-.03, .03, 3)], [(0, .017), (1, .003)], plain('#c9715a', '#8a3f34'), share=.03)
    for sg in (1, -1): m.ball(c + t * .1 + np.array([sg * .09, 0, 0]), .025, plain('#0f0f10', '#c9a227', 30, .3))
    return m.build('ammonite', 'skin', 40, .6, rough=.4)


def spiral_shell(name, c1, c2, turns, grow, tall, foot, stripes=0, spikes=0, lip=None):
    """A real shell is one tube that grows by the same ratio every turn, so each whorl overlaps the last."""
    m = Model(); n, k = 260, 28; th = np.linspace(0, 2 * PI * turns, n); q = np.exp((th - th[-1]) * math.log(grow) / (2 * PI)); a = np.linspace(0, 2 * PI, k)
    r = .2 * q * (1 + (lip or 0) * sstep(th[-1] - 1.4, th[-1], th)); R = .2 * q; z = .62 * tall * (1 - q); b = np.clip(np.sin(th * spikes / 2), 0, 1)**4 if spikes else 0 * th
    out = R[None] + np.cos(a)[:, None] * r[None] + b[None] * .1 * q[None] * np.clip(np.cos(a - .7), 0, 1)[:, None]**3; up = z[None] + np.sin(a)[:, None] * r[None] * 1.15 + b[None] * .06 * q[None] * np.clip(np.sin(a), 0, 1)[:, None]
    # The spire lies along the back, with the opening beside the foot.
    P = np.stack([np.cos(th)[None] * out, -.06 - up * .8 + .1, np.sin(th)[None] * out + up * .12], -1)
    def paint(p, u, v): return mix(np.broadcast_to(hexc(c1), p.shape), hexc(c2), (np.abs(np.sin(u * PI * stripes)) * .5 if stripes else 0) + sstep(.4, .7, fbm(p, 14)) * .55)
    m.add(P, paint, 1.0, None, True); m.ball((.02, .08, -.17), (.13, .34, .055), plain(*foot), share=.1); m.ball((.1, .1, -.06), (.13, .1, .1), plain(*foot), share=.06)
    for sg in (1, -1): m.tube([(.02 + sg * .04, .34, -.14), (.02 + sg * .07, .47, -.08)], [(0, .02), (1, .012)], plain(*foot)); m.ball((.02 + sg * .07, .48, -.075), .017, plain('#101010', '#c9a227', 30, .5))
    return m.build(name, 'skin', 40, .8, rough=.45)


S['queen-conch'] = lambda: spiral_shell('queen-conch', '#dcae82', '#a8683f', 5, 1.75, 1.25, ('#8a8a5e', '#4f4f38'), spikes=9, lip=.35)
S['vent-snail'] = lambda: spiral_shell('vent-snail', '#5f7f6a', '#2f4a42', 3, 2.6, .6, ('#8f6a5e', '#5a3a34'), stripes=8)


@species('vent-mussel')
def _():
    m = Model()
    for sg in (1, -1):
        a = np.linspace(0, 2 * PI, 60); b = np.linspace(0, 1, 26); L = .5 * (1 + .12 * np.cos(a)); W = .23 * (1 - .22 * np.cos(a))
        P = np.stack([sg * (.004 + .13 * np.sqrt(np.clip(1 - b[None]**2, 0, 1)) * np.ones((60, 1))), np.cos(a)[:, None] * L[:, None] * b[None], np.sin(a)[:, None] * W[:, None] * b[None]], -1)
        def paint(p, u, v): return mix(np.broadcast_to(hexc('#6a4a26'), p.shape), hexc('#c9a869'), sstep(.3, .9, np.abs(np.sin(v * 40)) * v)) * (.7 + .6 * fbm(p, 14)[..., None])
        m.add(P if sg > 0 else P[::-1], paint, .5, None, True)
    m.ball((0, -.02, 0), (.03, .45, .19), plain('#e8d2b8')); return m.build('vent-mussel', 'shell', 60, .8, rough=.45)


# --- crustaceans -------------------------------------------------------------------------------------------
def crab(name, c1, c2, shell=(.5, .36, .15), claw=1.0, legs=.62, paddles=False, spines=0, spots=None, pie=False, eye='#111111'):
    m = Model(); w, l, h = shell; n = 60; a = np.linspace(0, 2 * PI, n); b = np.linspace(.001, PI - .001, 30)
    edge = 1 + (.05 * np.abs(np.sin(a * 9)) if pie else .045 * np.clip(np.cos(a * 22), 0, 1) * (np.cos(a) > -.2))
    prof = np.where(np.sin(a) > 0, 1, 1)
    P = np.stack([np.sin(b)[None] * np.sin(a)[:, None] * w * .5 * edge[:, None], np.sin(b)[None] * np.cos(a)[:, None] * l * .5 * edge[:, None] * (1 - .16 * np.abs(np.sin(a))[:, None]), np.broadcast_to(np.cos(b) * np.where(np.cos(b) > 0, h * .62, h * .4), (n, 30)) + .02], -1)
    def paint(p, u, v):
        c = mix(np.broadcast_to(hexc(c1), p.shape), hexc(c2), sstep(.4, .65, fbm(p, 10, 4))); c = mix(c, hexc('#e9dcc0'), sstep(.55, .75, v))
        return mix(c, hexc(spots[0]), 1 - sstep(spots[2] * .7, spots[2], cells(p, spots[1], 3))) if spots else c
    m.add(P, paint, 1.0, None, True); lp = plain(c1, c2, 14)
    if spines:
        for sg in (1, -1): m.tube([(sg * w * .46, .02, .03), (sg * w * .72, .03, .035)], [(0, .03), (1, .002)], lp)
    for sg in (1, -1):
        for i in range(4):
            y = l * (.22 - .19 * i); f = .5 - .33 * i; b0 = np.array([sg * w * .4, y, 0]); k = b0 + np.array([sg * legs * .33, f * legs * .3, .11]); e = b0 + np.array([sg * legs * .62, f * legs * .62, -.03]); t = b0 + np.array([sg * legs * .72, f * legs * .8, -.17])
            if paddles and i == 3: m.tube([b0, k * np.array([1, 1.2, .4]), e * np.array([1, 1.3, 0])], [(0, .028), (.6, .02), (.8, .045), (1, .02)], lp, flat=.35)
            else: m.tube([b0, k, e, t], [(0, .032), (.35, .026), (.7, .017), (1, .003)], lp, flat=.75)
        q = np.array([sg * w * .34, l * .38, 0]); e = q + np.array([sg * .13, .12, .03]) * claw; h2 = e + np.array([-sg * .06, .13, -.01]) * claw
        m.tube([q, e], [(0, .035 * claw), (1, .04 * claw)], lp); m.ball((e + h2) / 2 + np.array([0, .02, 0]), np.array([.055, .1, .05]) * claw, lp, share=.05)
        dark = plain('#1d1512' if pie else c1, c2)
        m.tube([h2, h2 + np.array([-sg * .05, .08, .02]) * claw, h2 + np.array([-sg * .08, .1, .005]) * claw], [(0, .026 * claw), (1, .004)], dark); m.tube([h2 + np.array([sg * .03, 0, -.01]), h2 + np.array([sg * .01, .09, -.005]) * claw, h2 + np.array([-sg * .05, .12, -.005]) * claw], [(0, .022 * claw), (1, .004)], dark)
        m.tube([(sg * .06, l * .44, .03), (sg * .065, l * .52, .06)], .012, lp); m.ball((sg * .065, l * .53, .065), .017, plain(eye)); m.tube([(sg * .03, l * .47, .02), (sg * .06, l * .66, .05)], .005, lp)
    return m.build(name, 'warts', 60, .9, rough=.5)


S['shore-crab'] = lambda: crab('shore-crab', '#4f5a34', '#2c3320')
S['vent-crab'] = lambda: crab('vent-crab', '#e6dccb', '#b9a58a', shell=(.5, .34, .14), eye='#d9b9a0')
S['brown-crab'] = lambda: crab('brown-crab', '#a3552f', '#7a3a20', shell=(.62, .38, .15), claw=1.25, legs=.5, pie=True)
S['sargassum-crab'] = lambda: crab('sargassum-crab', '#b3802c', '#6e4d18', shell=(.56, .3, .13), claw=1.05, paddles=True, spines=1, spots=('#f1e6c4', 9, .28))


def shrimp(name, c1, c2, eyes=True, antennae=1.3, rostrum=.12, hump=.1, clear=0, legs=5, bands=None, claws=False, fat=1.0, spines=False, dorsal=None):
    m = Model(); W = [(0, .02), (.08, .042 * fat), (.25, .056 * fat), (.42, .05 * fat), (.8, .03 * fat), (1, .014)]; H = [(0, .02), (.08, .05 * fat), (.25, .068 * fat), (.42, .062 * fat), (.8, .036 * fat), (1, .014)]
    C = [(0, 0), (.3, .02), (.5, hump * .8), (.7, hump * .45), (1, -.06)]
    base = skin(c1, c2, mottle=.3, bands=(bands, list(np.linspace(.42, .92, 6)), .012) if bands else None)
    def seg(p, s, a): c = base(p, s, a); g = np.abs(((s - .4) * 10.5) % 1 - .5) * 2; return c * (1 - .35 * (1 - sstep(.0, .16, g)) * (s > .4))[..., None]
    m.body(W, H, C, seg); f = plain(c1, c2, 16)
    if rostrum: m.tube([m.surf(.05, 0), m.surf(.0, 0) + np.array([0, rostrum, .02])], [(0, .012), (1, .001)], f)
    m.tail(.985, .075, [(0, .1), (.25, .12), (.5, .13), (.75, .12), (1, .1)], fin_paint(c1), flat=True)
    for sg in (1, -1):
        for i in range(legs):
            c = m.surf(.14 + i * .055, 2.6); c[0] *= sg; m.tube([c, c + np.array([sg * .05, .02, -.07]), c + np.array([sg * .045, .035 - .01 * i, -.15])], [(0, .009), (1, .002)], f, nu=6, nv=12, share=.015)
        for i in range(5):
            c = m.surf(.47 + i * .09, 2.8); c[0] *= sg; m.tube([c, c + np.array([sg * .012, -.01, -.055])], [(0, .012), (1, .006)], f, flat=.4, nu=6, nv=8, share=.012)
        if antennae: c = m.surf(.03, 1.2); c[0] *= sg; m.tube([c, c + np.array([sg * .1, .18, .1]), c + np.array([sg * .2, -.1, .16]) * antennae, c + np.array([sg * .24, -.5, .1]) * antennae], [(0, .0045), (1, .0008)], f, nu=5, nv=30, share=.015)
        if claws: c = m.surf(.12, 2.4); c[0] *= sg; m.tube([c, c + np.array([sg * .06, .1, -.03]), c + np.array([sg * .05, .22, -.02])], [(0, .012), (.7, .014), (1, .003)], f)
        if spines:
            for s in np.linspace(.12, .9, 12): c = m.surf(float(s), .9); c[0] *= sg; m.tube([c, c + np.array([sg * .05, -.01, .05])], [(0, .008), (1, .001)], f, nu=6, nv=6, share=.008)
        if eyes: c = m.surf(.04, .95); c[0] *= sg; m.ball(c * np.array([1.25, 1, 1]) + np.array([0, .01, .008]), .014, plain('#101014', '#4a3a2a', 40, .5))
    if dorsal: m.ball(m.surf(.24, 0) - np.array([0, 0, .006]), (.02, .05, .012), plain(dorsal, '#f7efe6', 12))
    return m.build(name, 'skin', 50, .5, rough=.25)


S['common-prawn'] = lambda: shrimp('common-prawn', '#cbbf9a', '#e6dfc6', bands='#8a4a2e', claws=True)
S['vent-shrimp'] = lambda: shrimp('vent-shrimp', '#e2cdbf', '#f3e6dc', eyes=False, antennae=.4, rostrum=0, fat=1.35, dorsal='#e59a8a')
S['hadal-prawn'] = lambda: shrimp('hadal-prawn', '#c2261f', '#d9483a', antennae=1.8, rostrum=.06)
S['cave-shrimp'] = lambda: shrimp('cave-shrimp', '#f0dcd4', '#f8ece7', eyes=False, antennae=1.5, rostrum=.03)
S['hadal-amphipod'] = lambda: shrimp('hadal-amphipod', '#ead7bf', '#f6ebdc', antennae=.35, rostrum=0, hump=.16, fat=1.45, legs=7)
S['baikal-amphipod'] = lambda: shrimp('baikal-amphipod', '#8a4a2a', '#c98a52', antennae=.6, rostrum=0, hump=.14, fat=1.3, legs=7, spines=True)


@species('hermit-crab')
def _():
    m = Model(); n, k = 180, 24; th = np.linspace(0, 2 * PI * 4, n); R = np.exp((th - th[-1]) * .17) * .24; a = np.linspace(0, 2 * PI, k); r = R * .7
    P = np.stack([np.cos(th)[None] * (R[None] * .5 + np.cos(a)[:, None] * r) , -.05 - (.24 - R)[None] * 1.9 + np.sin(a)[:, None] * r, .05 + np.sin(th)[None] * (R[None] * .5 + np.cos(a)[:, None] * r)], -1)
    m.add(P, lambda p, u, v: mix(np.broadcast_to(hexc('#b8a98a'), p.shape), hexc('#6d6350'), sstep(.4, .7, fbm(p, 12)) * .8), 1.0, None, True); f = plain('#c2562e', '#e8a06a', 18)
    for sg in (1, -1):
        cl = 1.35 if sg > 0 else .85; q = np.array([sg * .07, .14, -.02]); e = q + np.array([sg * .09, .12, -.03]); m.tube([q, e], [(0, .035 * cl), (1, .045 * cl)], f); m.ball(e + np.array([-sg * .01, .08, -.02]), np.array([.05, .09, .045]) * cl, f); t = e + np.array([-sg * .02, .15, -.02])
        m.tube([t, t + np.array([-sg * .04, .07, .015])], [(0, .024 * cl), (1, .004)], f); m.tube([t + np.array([sg * .035, -.01, -.005]), t + np.array([0, .08, -.01])], [(0, .02 * cl), (1, .004)], f)
        for i in range(2): b = np.array([sg * .1, .1 - i * .06, -.02]); m.tube([b, b + np.array([sg * .17, .08 - i * .06, .04]), b + np.array([sg * .24, .16 - i * .08, -.16])], [(0, .026), (.6, .018), (1, .003)], f)
        m.tube([(sg * .025, .17, .03), (sg * .035, .27, .08)], [(0, .009), (1, .01)], f); m.ball((sg * .035, .275, .085), .015, plain('#111318')); m.tube([(sg * .03, .18, .02), (sg * .1, .4, .07), (sg * .2, .55, .04)], [(0, .006), (1, .001)], f)
    return m.build('hermit-crab', 'warts', 60, .7, rough=.5)


@species('remipede')
def _():
    m = Model(); m.body([(0, .012), (.04, .024), (.09, .02), (.5, .018), (1, .007)], [(0, .008), (.04, .014), (.09, .013), (.5, .012), (1, .005)], [(0, 0), (.3, .015), (.6, -.012), (1, 0)], skin('#f0ddd2', '#fbf0ea', bands=('#d9b9aa', list(np.linspace(.1, .98, 32)), .004))); f = plain('#f0ddd2', '#d9b9aa')
    for sg in (1, -1):
        for i, s in enumerate(np.linspace(.11, .97, 32)): c = m.surf(float(s), 1.6); c[0] *= sg; l = .075 * (1 - s * .5); m.tube([c, c + np.array([sg * l * .7, -.012 + .01 * math.sin(i), -.004]), c + np.array([sg * l, -.035, -.01])], [(0, .006), (.6, .005), (1, .001)], f, flat=.35, nu=6, nv=10, share=.008)
        m.tube([(sg * .012, .49, .004), (sg * .06, .6, .02), (sg * .11, .66, .01)], [(0, .004), (1, .001)], f)
    return m.build('remipede', 'skin', 50, .4, rough=.25)


# --- echinoderms, cnidarians -----------------------------------------------------------------------------
@species('purple-sea-urchin')
def _():
    m = Model(); m.ball((0, 0, 0), (.27, .27, .19), plain('#4a2360', '#2a1238', 30), nu=40, nv=26, share=1); g = np.random.default_rng(5); n = 420; f = plain('#7a3fa0', '#43205c')
    m.parts[0]['share'] = 2
    # All of the spines share one strip of texture, so that hundreds of them stay cheap.
    for i in range(n):
        z = 1 - 1.75 * (i + .5) / n; a = i * 2.39996; r = math.sqrt(max(0, 1 - z * z)); d = np.array([r * math.cos(a), r * math.sin(a), z]); l = g.uniform(.13, .23); m.tube([d * [.26, .26, .18], d * [.26 + l, .26 + l, .18 + l]], [(0, .009), (1, .0015)], f, nu=5, nv=4, share=.001)
    return m.build('purple-sea-urchin', 'warts', 60, .6, rough=.45)


@species('common-starfish')
def _():
    m = Model(); n, k = 201, 24; a = np.linspace(0, 2 * PI, n); arm = np.abs(((a * 5 / (2 * PI)) % 1) - .5) * 2; R = .13 + .37 * sstep(.0, 1, arm)**2.6; b = np.linspace(0, 2, k * 2); rows = []
    for t in b:
        up = t <= 1; f = t if up else 2 - t; th = .075 * np.sqrt(np.clip(1 - f**2, 0, 1)) * (1 - .35 * arm * f); rows.append(np.stack([np.sin(a) * R * f, np.cos(a) * R * f, th if up else -th * .35], -1))
    def paint(p, u, v):
        c = mix(np.broadcast_to(hexc('#d9772e'), p.shape), hexc('#b5531c'), sstep(.4, .65, fbm(p, 12))); c = mix(c, hexc('#f3d3a4'), 1 - sstep(.12, .24, cells(p, 26, 2))); return mix(c, hexc('#f0d9b0'), (u > .5) * 1.0)
    m.add(np.stack(rows, 0), paint, 1.0); return m.build('common-starfish', 'warts', 110, 1.4, rough=.6)


def anemone(name, c1, c2, tip, n=110, height=.3, spread=.5, r=.016, length=.3, column=.17):
    m = Model(); g = np.random.default_rng(7)
    m._w = m._h = [(0, .1), (1, .1)]; m._c = [(0, 0), (1, 0)]; k = np.linspace(0, 1, 16); a = np.linspace(0, 2 * PI, 40); rad = column * (1 + .25 * (1 - k)**3 + .15 * k**4); P = np.stack([np.sin(a)[:, None] * rad, np.cos(a)[:, None] * rad, np.broadcast_to(k * height, (40, 16))], -1)
    m.add(P, plain(c1, c2, 12), 1.0, None, True); m.ball((0, 0, height), (column, column, .03), plain(c2, c1))
    T, B = hexc(tip), hexc(c1); f = lambda p, a, b: mix(np.broadcast_to(B, p.shape), T, sstep(.55, .95, a))
    for i in range(n):
        q = math.sqrt((i + .5) / n); t = i * 2.39996; d = np.array([math.cos(t), math.sin(t), 0]); b0 = d * q * column + np.array([0, 0, height]); l = length * g.uniform(.8, 1.2); m.tube([b0, b0 + d * l * .5 * q * spread * 2 + np.array([0, 0, l * .6]), b0 + d * l * q * spread * 2.6 + np.array([0, 0, l * (1.15 - .75 * q)])], [(0, r), (.8, r * .8), (1, r * .5)], f, nu=7, nv=12, share=.002)
    return m.build(name, 'skin', 40, .4, rough=.25)


S['beadlet-anemone'] = lambda: anemone('beadlet-anemone', '#8f1f1c', '#5a100f', '#c9483a', n=96, height=.24, column=.2, length=.2, r=.017)
S['vent-anemone'] = lambda: anemone('vent-anemone', '#e9d9c4', '#c9ad8e', '#fff6ea', n=90, height=.4, column=.15, length=.26, r=.013)
S['host-anemone'] = lambda: anemone('host-anemone', '#a8925a', '#7d5a8a', '#d9e6a0', n=230, height=.12, column=.3, length=.24, r=.014, spread=.45)


@species('hadal-sea-cucumber')
def _():
    m = Model(); m.body([(0, .05), (.1, .15), (.4, .19), (.8, .16), (1, .06)], [(0, .04), (.1, .11), (.4, .14), (.8, .12), (1, .05)], [(0, 0), (1, 0)], skin('#e2c2ba', '#f1ddd6', mottle=.4)); f = plain('#ecd3cb', '#d3aaa0')
    for sg in (1, -1):
        for s in (.2, .38, .56, .74): c = m.surf(s, 2.2); c[0] *= sg; m.tube([c, c + np.array([sg * .06, 0, -.05]), c + np.array([sg * .07, 0, -.14])], [(0, .035), (1, .022)], f)
        for s, l in ((.25, .3), (.35, .24)): c = m.surf(s, .35); c[0] *= sg; m.tube([c, c + np.array([sg * .04, .02, l * .6]), c + np.array([sg * .1, -.04, l])], [(0, .022), (1, .006)], f)
        for i in range(4): c = m.surf(.03, 1.6 + .4 * i); c[0] *= sg; m.tube([c, c + np.array([sg * .03, .06, -.05])], [(0, .014), (1, .018)], f)
    return m.build('hadal-sea-cucumber', 'skin', 30, .5, rough=.2)


def jelly(name, bell, rim, n, length, height=.5, r=.01, arms_n=8, thick=.05, curl=.2, up=False, lobes=8, seed=1):
    m = Model(); a = np.linspace(0, 2 * PI, 97); k = np.linspace(0, 1, 40); rad = .5 * np.sin(k * PI * .5)**.9 * (1 + .05 * (k**6)[None] * np.cos(a * lobes)[:, None]); z = height * .5 * np.cos(k * PI * .5)
    sg = -1 if up else 1; P = np.stack([np.sin(a)[:, None] * rad, np.cos(a)[:, None] * rad, np.broadcast_to(z * sg, (97, 40))], -1)
    def paint(p, u, v): c = mix(np.broadcast_to(hexc(bell), p.shape), hexc(rim), sstep(.45, 1, v)); return c * (.75 + .5 * fbm(p, 9)[..., None]) + (.12 * np.abs(np.cos(u * PI * lobes * 2))**8 * sstep(.2, .6, v))[..., None]
    m.add(P, lambda p, u, v: paint(p, u, v), 1.0, None, True); Q = P.copy(); Q[..., :2] *= .93; Q[..., 2] -= sg * .03; m.add(Q[::-1], lambda p, u, v: paint(p, u, v) * .8, .4, None, True); g = np.random.default_rng(seed)
    for i in range(arms_n):
        t = 2 * PI * i / arms_n; d = np.array([math.sin(t), math.cos(t), 0]); pts = [d * .06 + np.array([0, 0, -.02 * sg])] + [d * (.1 + (.32 if up else .1) * q) + np.array([g.uniform(-.05, .05), g.uniform(-.05, .05), (.32 * q if up else -length * .55 * q)]) for q in (.35, .7, 1)]
        m.tube(pts, [(0, .035), (.5, .05), (1, .01)], plain(rim, bell, 25, 1), share=.05, flat=.45)
    for i in range(n):
        t = g.uniform(0, 2 * PI); q = g.uniform(.6, .97) * .48; d = np.array([math.sin(t), math.cos(t), 0]); L = length * g.uniform(.6, 1); m.tube([d * q] + [d * (q + curl * j * .12) + np.array([g.uniform(-.06, .06), g.uniform(-.06, .06), -L * j]) for j in (.3, .6, 1)], [(0, r), (1, r * .2)], plain(rim, bell), nu=5, nv=16, share=.004)
    return m.build(name, 'skin', 30, .3, rough=.15)


S['lions-mane-jellyfish'] = lambda: jelly('lions-mane-jellyfish', '#b5532a', '#d98a3a', 130, 1.7, r=.007)
S['upside-down-jellyfish'] = lambda: jelly('upside-down-jellyfish', '#b8a878', '#6f8a6a', 0, .3, height=.22, up=True, arms_n=8, lobes=16)
S['jellyfish'] = lambda: jelly('jellyfish', '#b9c6e6', '#e2b9d9', 60, .9, r=.005, arms_n=4)


@species('portuguese-man-o-war')
def _():
    m = Model(); a = np.linspace(0, 2 * PI, 40); k = np.linspace(.01, .99, 50); r = .13 * np.sin(PI * k)**.6; P = np.stack([np.sin(a)[:, None] * r, np.broadcast_to(.5 - k, (40, 50)), np.cos(a)[:, None] * r + .12 * np.sin(PI * k)[None] * np.clip(np.cos(a), 0, 1)[:, None]**8], -1)
    m.add(P, lambda p, u, v: mix(np.broadcast_to(hexc('#7fa8e8'), p.shape), hexc('#e07ab8'), sstep(.06, .2, p[..., 2])), 1.0, None, True); g = np.random.default_rng(3)
    for i in range(46): x, y = g.uniform(-.06, .06), g.uniform(-.35, .35); L = g.uniform(.25, 1.5) if i % 3 else g.uniform(1.4, 2.2); m.tube([(x, y, -.1)] + [(x + g.uniform(-.06, .06), y + g.uniform(-.1, .1), -.1 - L * q) for q in (.3, .6, 1)], [(0, .012 if i % 3 else .006), (1, .002)], plain('#2f4fc0', '#6a3fa8'), nu=5, nv=24, share=.006)
    return m.build('portuguese-man-o-war', 'skin', 30, .3, rough=.12)


# --- people and equipment ----------------------------------------------------------------------------------
@species('buddy')
def _():
    """A diver in a wetsuit, seen swimming. The head points forwards."""
    m = Model(); suit = skin('#15191f', '#1b2027', mottle=.1, patches=[('#1f8f8a', .3, .52, 1.2, 1.75)]); m.body([(0, .035), (.04, .062), (.12, .07), (.17, .05), (.21, .1), (.3, .135), (.46, .115), (.55, .11), (.62, .09), (.66, .04), (1, .02)], [(0, .045), (.04, .075), (.12, .082), (.17, .05), (.21, .065), (.3, .085), (.46, .075), (.55, .085), (.62, .07), (.66, .03), (1, .02)], [(0, .03), (.17, .015), (.3, 0), (1, 0)], suit, bump=None)
    # Only the torso and head: the end of the loft is hidden between the legs.
    b = plain('#15191f', '#0d1014', 30, .5); skin_ = plain('#c98f6c', '#b67a58')
    for sg in (1, -1):
        m.tube([(sg * .055, -.09, -.005), (sg * .075, -.29, -.01), (sg * .08, -.36, -.012), (sg * .085, -.6, .02)], [(0, .066), (.35, .052), (.5, .046), (.85, .032), (1, .028)], b, share=.1, nu=20)
        fpt = fin_paint('#ffb21f', '#e08a12', rays=8); m.foil(lambda a, sg=sg: np.array([sg * .085 + (a - .5) * .06, -.6, .015]), [0, -1, -.05], [(0, .26), (.5, .3), (1, .26)], [(0, 0), (1, 0)], fpt, thick=.012, share=.08)
        m.tube([(sg * .125, .235, 0), (sg * .19, .1, -.05), (sg * .13, .06, -.14), (sg * .06, .16, -.17)], [(0, .048), (.4, .036), (.9, .025), (1, .024)], b, share=.09, nu=16); m.ball((sg * .05, .185, -.175), (.022, .036, .016), plain('#2a2f36'), share=.02)
    m.tube([(0, .2, .125), (0, -.12, .115)], [(0, .055), (.06, .066), (.9, .066), (1, .05)], plain('#d9dde0', '#aab2b8', 6, .4), nu=24, share=.12); m.ball((0, .235, .12), (.03, .03, .03), plain('#8a9096'), share=.02)
    m.tube([(0, .22, .115), (.1, .32, .07), (.075, .41, .0), (.02, .42, -.045)], .012, plain('#101214')); m.ball((0, .43, -.052), (.032, .024, .024), plain('#1a1d21'), share=.03)
    m.ball((0, .455, .005), (.058, .036, .036), lambda p, a, b: mix(np.broadcast_to(hexc('#0e1114'), p.shape), hexc('#9fc4d6'), sstep(.468, .476, p[..., 1])), share=.05); m.tube([(0, .1, -.095), (0, .22, -.1)], .02, plain('#1f8f8a'))
    return m.build('buddy', 'skin', 60, .5, rough=.6)


current = None

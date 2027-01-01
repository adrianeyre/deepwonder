"""Models of issue #377: more animals of the Amazon and of the Cretaceous sea. S maps each one to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import cells, curve, fbm, hexc, mix, noise, plain, sstep
from body import Body
from life.bodies import *
from life.amazon import barbel, finny, fold, rays, shade, side_fin
from life.cretaceous import diamonds, upright
from life.kelp import sheet

PI = math.pi
S, UNIT = {}, {}
V = lambda *v: np.array(v, float)


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


# --- the Amazon -----------------------------------------------------------------------------------------
@life('black-ghost-knifefish')
def _():
    # Apteronotus albifrons: velvet black, with a humped back, a small blunt head, one long fin below, and two white rings on a thin tail.
    top = [(0, -.018), (.008, -.009), (.03, .006), (.08, .03), (.16, .06), (.27, .086), (.38, .088), (.55, .068), (.7, .038), (.8, .018), (.88, .009), (.95, .0055), (1, .004)]; bot = [(0, -.024), (.008, -.034), (.03, -.044), (.08, -.055), (.16, -.064), (.27, -.067), (.4, -.064), (.55, -.051), (.7, -.028), (.8, -.011), (.88, -.008), (.95, -.0055), (1, -.004)]
    def coat(s, h, p, k):
        c = mix(np.broadcast_to(hexc('#16151a'), p.shape), hexc('#2a2830'), sstep(.45, .7, fbm(p * V(1, .4, 1), 26, 3)) * .6); c = mix(c, hexc('#32303a'), np.exp(-((h - .12) / .05)**2) * sstep(.16, .22, s) * .5)
        c = mix(c, hexc('#c9c2b4'), np.exp(-(p[..., 0] / .0042)**2) * (h > 0) * (1 - sstep(.05, .2, s + k * .05)) * .8)  # a pale streak on the nose
        w = k * .012; ring = sstep(.785, .792, s + w - .012 * h) * (1 - sstep(.846, .852, s + w)) + sstep(.938, .942, s + w) * (1 - sstep(.964, .968, s + w)); return mix(c, hexc('#eee5da') * (.86 + .2 * fbm(p, 40, 6))[..., None], np.clip(ring, 0, 1))
    m = finny('black-ghost-knifefish', top, bot, [(0, .006), (.008, .012), (.03, .021), (.08, .031), (.16, .039), (.27, .041), (.42, .036), (.58, .026), (.72, .0155), (.82, .0095), (.9, .0065), (1, .0035)], coat, (.05, -.006, .0058, '#4d5560', dict(pupil=.6, rim='#0c0c0e')), .135, [(0, -.019), (.018, -.025), (.036, -.03)], None, power=2.15, lips=('#3a363c', .0035), cover=.012, slack=.0018, rough=.4)
    fold(m, .15, .79, PI, [(0, .006), (.05, .03), (.3, .05), (.7, .046), (.93, .03), (1, .008)], [(0, .008), (.5, .018), (1, .02)], rays('#1b1a20', '#3c3a46', 130, at=.85, dark=.45), thick=.0045, na=130, nb=9, share=.2)
    side_fin(m, .15, 1.5, 2.0, [(0, .05), (.3, .07), (.7, .06), (1, .03)], rays('#1d1c22', '#34323c', 12), fan=(.1, -.8), lift=.45, thick=.003)
    m.tail(.985, .0135, [(0, .02), (.3, .034), (.5, .037), (.7, .034), (1, .02)], rays('#17161a', '#2a2830', 7), thick=.004); return m.build('black-ghost-knifefish', 'skin', 110, .45, rough=.4)


@life('amazon-puffer')
def _():
    # Colomesus asellus: a stout little fish, yellow-green with black saddles above and white below, with large golden eyes and a small beak.
    top = [(0, .006), (.012, .026), (.04, .042), (.09, .071), (.15, .103), (.24, .128), (.36, .138), (.52, .13), (.68, .102), (.82, .067), (.93, .05), (1, .048)]; bot = [(0, -.02), (.012, -.04), (.04, -.056), (.09, -.075), (.16, -.108), (.28, -.15), (.43, -.172), (.57, -.16), (.7, -.118), (.82, -.07), (.93, -.048), (1, -.046)]
    def coat(s, h, p, k):
        q = fbm(p * V(.55, 1, .8), 8, 11) - .5; f = fbm(p, 27, 5) - .5; low = h + q * .55
        c = mix(np.broadcast_to(hexc('#f0efe4'), p.shape), hexc('#c3c33a'), sstep(-.3, .12, low)); c = mix(c, hexc('#8d9a2a'), sstep(.35, .95, h) * .5); c = mix(c, hexc('#7e8628'), (1 - sstep(.14, .3, cells(p, 60, 4))) * sstep(0, .4, low) * .45); c = mix(c, hexc('#a7a77e'), (1 - sstep(.1, .15, s)) * sstep(-.35, .1, h) * .75)
        u = s + q * .12 + f * .045 + .05 * (1 - h) * .5
        for at, half, deep, dark in ((.125, .022, .5, .8), (.285, .034, -.34, 1), (.52, .066, -.2, 1), (.755, .05, -.22, 1), (.985, .052, -1.2, 1)):
            c = mix(c, hexc('#14140f'), (1 - sstep(half * .86, half * 1.1, np.abs(u - at + .012))) * sstep(deep - .1, deep + .05, h + f * .5) * dark)
        d = np.hypot((s - .335) / .034, (p[..., 2] + .035) / .05); c = mix(c, hexc('#14140f'), np.exp(-((d - 1.0 + f * .9) / .3)**2) * .92 * (h < .3)); return mix(c, hexc('#d9b9a6'), (1 - sstep(.012, .03, s)) * .8)
    m = finny('amazon-puffer', top, bot, [(0, .014), (.012, .026), (.04, .038), (.09, .063), (.16, .093), (.28, .121), (.45, .125), (.6, .101), (.75, .062), (.88, .033), (1, .022)], coat, (.152, .056, .037, '#d8b23a', dict(pupil=.5, rim='#15150f', flat=.5)), .3, [(0, -.008), (.016, -.014), (.026, -.022)], None, power=2.1, lips=('#dcbfae', .008), cover=.0, slack=.0001, rough=.32, skin=46)
    for z, t in ((-.0035, '#efe6d2'), (-.0125, '#e6dac2')): m.ball((0, .5, z), (.011, .006, .0044), plain(t, '#cbbd9c'), nu=14, nv=8, share=.02)  # the plates of its beak
    for sg in (1, -1): q = m.surf(.078, .62, .15) * [sg, 1, 1]; m.ball(q, (.0075, .0075, .009), plain('#8f8f60', '#6c6c48'), nu=12, nv=8, share=.01)
    clear = lambda n: rays('#a9ac62', '#c9d0b4', n, at=.5, dark=.35)
    fold(m, .735, .815, 0, [(0, .08), (.25, .14), (.6, .13), (1, .05)], [(0, .05), (1, .07)], clear(8), thick=.008); fold(m, .76, .83, PI, [(0, .07), (.3, .12), (.65, .11), (1, .04)], [(0, .05), (1, .06)], rays('#dcdccb', '#e6e9df', 8), thick=.008)
    side_fin(m, .335, 1.3, 1.95, [(0, .11), (.3, .135), (.7, .125), (1, .09)], rays('#c2c07e', '#d8dcc8', 12), fan=(.5, -.75), lift=.6, thick=.004)
    m.tail(.985, .1, [(0, .17), (.15, .195), (.5, .21), (.85, .195), (1, .17)], rays('#8f9460', '#c3ccb8', 11, at=.45, dark=.4), thick=.009); return m.build('amazon-puffer', 'skin', 120, .5, rough=.34)


@life('piraiba')
def _():
    # Brachyplatystoma filamentosum: a giant grey catfish with a broad flat head, tiny eyes, very long whiskers, a tall pointed fin and a forked tail.
    top = [(0, .002), (.01, .012), (.04, .024), (.1, .042), (.18, .068), (.27, .094), (.36, .108), (.5, .1), (.66, .077), (.8, .052), (.9, .038), (.96, .034), (1, .036)]; bot = [(0, -.012), (.01, -.02), (.04, -.03), (.1, -.044), (.18, -.06), (.28, -.078), (.42, -.088), (.58, -.076), (.74, -.05), (.88, -.032), (.96, -.029), (1, -.031)]
    def coat(s, h, p, k):
        edge = -.12 + .2 * (1 - sstep(.05, .22, s)) * 0 + k * .5; up = sstep(edge - .3, edge + .22, h); c = mix(np.broadcast_to(hexc('#e9e3da'), p.shape), hexc('#7e858a'), up); c = mix(c, hexc('#525a61'), sstep(.3, .95, h + k * .3) * .85)
        c = mix(c, hexc('#a9aba8'), sstep(.45, .65, fbm(p * V(1, .6, 1), 13, 7)) * up * .6); c = mix(c, hexc('#454c52'), (1 - sstep(.1, .34, cells(p * V(1, .7, 1), 52, 4) + .2 * fbm(p, 40, 9))) * up * sstep(.25, .6, fbm(p, 9, 2)) * .5)
        c = mix(c, hexc('#d9b9b0'), np.exp(-((h + .35) / .2)**2) * .22); return c
    m = finny('piraiba', top, bot, [(0, .024), (.01, .05), (.035, .07), (.09, .084), (.17, .09), (.27, .089), (.4, .08), (.55, .062), (.7, .04), (.84, .022), (.94, .014), (1, .013)], coat, (.125, .032, .0066, '#a39a6c', dict(pupil=.55, rim='#2e3438', flat=.6)), .29, [(0, -.004), (.04, -.008), (.085, -.018)], None, power=2.12, lips=('#c9b3a8', .005), cover=.035, slack=.0013, skin=50, rough=.4)
    g = lambda n: rays('#6d757b', '#4e565d', n, at=.7)
    fold(m, .355, .44, 0, [(0, .11), (.1, .138), (.35, .11), (.7, .07), (1, .03)], [(0, .07), (.2, .075), (1, .04)], g(8), thick=.01); fold(m, .68, .82, 0, [(0, .008), (.4, .04), (.75, .045), (1, .012)], [(0, .05), (1, .04)], g(7), thick=.01)
    pale = lambda n: rays('#cfc2b8', '#8f8f8e', n, at=.7); fold(m, .69, .785, PI, [(0, .055), (.2, .075), (.6, .05), (1, .018)], [(0, .06), (1, .03)], pale(9), thick=.008)
    side_fin(m, .305, 2.0, 2.45, [(0, .15), (.15, .14), (.5, .09), (1, .045)], g(10), fan=(.1, -.6), lift=.9, thick=.007); fold(m, .53, .57, 2.55, [(0, .075), (.3, .075), (1, .03)], [(0, .055), (1, .02)], pale(6), mirror=True, thick=.007)
    m.tail(.965, .155, [(0, .225), (.12, .19), (.27, .14), (.42, .092), (.5, .078), (.58, .092), (.73, .14), (.88, .19), (1, .225)], g(18), thick=.01)
    for sg in (1, -1):
        barbel(m, sg, .03, .055, .003, [(.06, .03, .01), (.12, -.05, .005), (.145, -.2, -.02), (.12, -.38, -.03), (.13, -.52, -.045)], .0044, '#62696e'); barbel(m, sg, .085, .052, -.035, [(.03, .02, -.03), (.055, -.03, -.065), (.06, -.13, -.085)], .003, '#dcd2c6'); barbel(m, sg, .07, .026, -.034, [(.01, .02, -.03), (.02, -.01, -.06), (.026, -.07, -.08)], .0027, '#dcd2c6')
    return m.build('piraiba', 'skin', 60, .5, rough=.34)


@life('hoatzin')
def _():
    # Opisthocomus hoazin: a small head with a bare blue face and a tall, ragged crest, a long neck, broad rounded chestnut wings and a long dark tail with a cream tip.
    W = [(0, .012), (.03, .03), (.075, .041), (.12, .036), (.17, .03), (.24, .036), (.33, .066), (.45, .1), (.57, .11), (.7, .092), (.83, .06), (.94, .032), (1, .016)]
    top = [(0, .07), (.03, .094), (.075, .107), (.12, .102), (.17, .088), (.24, .078), (.33, .084), (.45, .095), (.57, .095), (.7, .081), (.83, .062), (.94, .046), (1, .032)]
    bottom = [(0, .046), (.03, .033), (.075, .024), (.12, .026), (.17, .02), (.24, -.014), (.33, -.064), (.45, -.11), (.57, -.118), (.7, -.09), (.83, -.045), (.94, -.006), (1, .012)]
    buff, dark, chest, cream = hexc('#d9a86a'), hexc('#2f2620'), hexc('#7d3519'), hexc('#ead9b0')
    def plumage(c, p, s, aa, n):
        c = mix(np.broadcast_to(buff, p.shape), hexc('#e6c592'), sstep(.3, .7, fbm(p, 9, 4)) * .6); c = mix(c, hexc('#c9823f'), (1 - sstep(.18, .3, s)) * .6); c = mix(c, chest, sstep(.5, .66, s + (n - .5) * .12) * sstep(1.3, 1.9, aa))
        back = (1 - sstep(1.15, 1.5, aa + (n - .5) * .3)) * sstep(.14, .24, s); c = mix(c, dark, back); stripe = sstep(.72, .95, np.cos(aa * 15)) * sstep(.13, .2, s) * (1 - sstep(.42, .5, s)) * sstep(.35, .5, fbm(p * V(1, .35, 1), 24, 7)); c = mix(c, cream, stripe * back * .9)
        face = 1 - sstep(.95, 1.1, np.hypot((s - .062) / .043, (aa - 1.42) / .62)); c = mix(c, hexc('#4f7f9c') * (.85 + .3 * fbm(p, 60, 3))[..., None], face); return mix(c, hexc('#24586f'), (1 - sstep(.45, .62, np.hypot((s - .068) / .03, (aa - 1.3) / .42))) * .6)
    def bill(b, body):
        for z0, z1, r, y1 in ((.066, .054, .0155, .548), (.05, .0475, .0115, .536)): b.hard.tube([(0, .478, z0), (0, .512, z0 - .001), (0, y1 - .01, z1 + .004), (0, y1, z1 - .004)], [(0, r), (.4, r * .82), (.8, r * .45), (1, .0012)], plain('#4b5356', '#6d7574', 60), nu=14, nv=18, share=.03)
    def extra(b, body):
        make = b.build; b.build = lambda *a, **k: make(*a, **{**k, 'relief': lambda p, n: noise(p * V(1, .16, 1), 210) * .5 + fbm(p, 40, 3) * .25, 'bump': .45})  # fine feathers, without the edges of `bird`
        g = np.random.default_rng(5); m = b.hard
        for i in range(44):
            s = g.uniform(.03, .125); a = g.uniform(-.62, .62); q = m.surf(s, abs(a), .15) * [1 if a > 0 else -1, 1, 1]; l = g.uniform(.1, .165) * (.75 + .5 * sstep(.03, .09, V(s))[0]); up = V(math.sin(a) * g.uniform(.3, .7), -.25 - 5.5 * (s - .03) + g.uniform(-.2, .2), 1); up /= np.linalg.norm(up)
            e = q + up * l; mid = (q + e) / 2 + [0, .012, .004]; col = hexc('#c9622a') * g.uniform(.8, 1.15); m.tube([q, mid, e + [0, -.016, 0]], [(0, .0042), (.35, .0052), (.75, .003), (1, .0005)], lambda p, u, v, col=col: mix(np.broadcast_to(col, p.shape), hexc('#3b2016'), sstep(.6, 1, u) * .75), nu=5, nv=9, flat=.4, share=.006)
    def above(t, c, p):
        k = mix(np.broadcast_to(dark, p.shape), hexc('#4a3626'), sstep(.3, .7, fbm(p, 20, 3)) * .5); k = mix(k, chest * 1.05, sstep(.42, .56, t + .2 * sstep(.4, .8, c) - .05)); j = (fbm(p * V(1, .6, 1), 26, 8) - .5) * .16; k = mix(k, cream, sum(np.exp(-((c - q + j + .09 * t) / .013)**2) for q in (.2, .31, .43, .55)) * (1 - sstep(.34, .52, t)) * sstep(.33, .5, noise(p, 48, 3)) * .9)
        k = mix(k, buff, (1 - sstep(.05, .14, c)) * (1 - sstep(.3, .5, t)) * .8); return mix(k, hexc('#3a241a'), sstep(.88, 1, t) * .6)
    below = lambda t, c, p: mix(np.broadcast_to(hexc('#8a4020'), p.shape), hexc('#4d291b'), sstep(.75, 1, np.maximum(t, c)) * .7)
    wings = dict(root=(.05, .135, .05), half=.8, chord=[(0, .36), (.15, .4), (.4, .41), (.65, .4), (.82, .34), (.93, .23), (1, .07)], line=[(0, 0), (.2, .03), (.42, .06), (.7, .035), (.9, -.05), (1, -.13)], lift=[(0, 0), (.35, .05), (1, .06)], above=above, below=below, slots=.36, thick=.016, feathers=19, flap=.55, fold=.34, glide=.12)
    tail = lambda k, x, p: mix(np.broadcast_to(hexc('#1d1a1a'), p.shape) * (.9 + .5 * fbm(p, 30, 4))[..., None], cream, sstep(.8, .84, k + .03 * np.abs(x)))
    return bird('hoatzin', W, top, bottom, plumage, wings, (.045, .15, .62, [(0, 1), (.6, .96), (1, .84)], tail), bill, (.07, 1.28, .0145, '#d3352f'), ('#4a3f3c', .13), extra, voxel=.0042)


# --- the Cretaceous sea ---------------------------------------------------------------------------------
@life('globidens')
def _():
    # Globidens dakotensis: a stout mosasaur with a short, strong head, blunt ball-shaped teeth, small flippers and large pebbly scales.
    W = [(0, .004), (.006, .0125), (.02, .0195), (.045, .027), (.075, .036), (.105, .043), (.135, .046), (.17, .05), (.25, .067), (.37, .077), (.5, .066), (.64, .043), (.77, .023), (.87, .0115), (1, .004)]
    top = [(0, .0), (.006, .008), (.02, .0155), (.045, .025), (.075, .035), (.105, .042), (.135, .045), (.18, .049), (.27, .063), (.38, .068), (.52, .058), (.66, .042), (.78, .029), (.86, .017), (.93, -.028), (1, -.092)]
    rest = [(.135, -.046), (.18, -.053), (.27, -.077), (.38, -.088), (.52, -.072), (.66, -.046), (.78, -.03), (.86, -.033), (.93, -.07), (1, -.113)]
    upper = [(0, -.006), (.02, -.0065), (.05, -.008), (.078, -.0105), (.092, -.018), (.11, -.036)] + rest; closed = [(0, -.012), (.02, -.022), (.05, -.031), (.09, -.039), (.11, -.0425)] + rest
    b = Body(); upright(b, W, top, upper); body = Shape(W, top, closed); m = b.hard; m._w, m._h, m._c = W, body.H, body.C
    path = [(0, .5 - s, z) for s, z in ((.15, -.026), (.085, -.0315), (.045, -.0335), (.007, -.0335))]; jw, jh = [(0, .026), (.25, .038), (.45, .033), (.7, .0215), (.93, .0135), (1, .006)], [(0, .012), (.25, .0165), (.48, .0125), (.75, .0085), (1, .005)]; b.loft(path, jw, jh, tag='jaw', nv=60, nu=36, power=2.3)
    ivory = plain('#d9c8a0', '#8f7a55', 90); ys = [q[1] for q in path]; zs = [q[2] for q in path]
    for sg in (1, -1):
        for i in range(10):
            s = .0085 + .0078 * i; r = (.0021, .0023, .0024, .0029, .0036, .0041, .0043, .0042, .0037, .003)[i]; peg = 1.7 if i < 4 else 1.0
            m.ball((sg * float(body.at(W, s)) * (.8 if i < 7 else .74), .5 - s, float(body.at(upper, s)) - r * .25 * peg), (r, r, r * peg), ivory, nu=12, nv=9, share=.006)
            k = float(np.interp(.5 - s, ys, np.linspace(0, 1, 4))); m.ball((sg * float(curve(jw, V(k))[0]) * .76, .5 - s + .001, float(np.interp(.5 - s, ys, zs) + curve(jh, V(k))[0]) * 1.0 + r * .2 * peg - .0006), (r, r, r * peg), ivory, nu=12, nv=9, share=.006)
        for part, (s, ang, long, wide, sweep), lag in (('front', (.205, 2.15, .115, .066, .32), 0), ('hind', (.525, 2.2, .082, .05, .38), -1.6)):
            paddle(b, f'{part}{sg}', m.surf(s, ang, .2) * [sg, 1, 1], (sg * .86, -.32, -.44), long, wide, .0105, flat=(sg * .42, 0, .9), sweep=sweep, shape=[(0, .5), (.18, .74), (.45, 1), (.7, .88), (.88, .55), (1, .16)], beat=((0, 1, 0), sg * .2, lag, sg * .06, sg * .12), bend=((0, 1, 0), sg * .16, lag - .8, 0, 0))
        q = V(sg * .0335, .5 - .071, .0195); eyeball(m, q, .0064, (sg, .22, .12), '#b0883c', pupil=.42, white='#14110e'); b.ball(q + [-sg * .0045, -.001, .0068], (.0055, .0115, .0032)); b.ball(q + [-sg * .006, -.011, -.003], (.006, .009, .009))
    for path_, wide in (([(-.34, .0), (-.4, .026), (-.446, .066), (-.466, .1)], [(0, .012), (.3, .033), (.65, .023), (1, .004)]), ([(-.32, -.005), (-.4, -.035), (-.465, -.088), (-.51, -.148)], [(0, .015), (.35, .037), (.7, .026), (1, .004)])): b.loft([(0, y, z) for y, z in path_], [(0, .009), (.5, .0055), (1, .002)], wide, tag='fluke', nv=44, nu=26)
    slate, pale, rust = hexc('#5b5a4c'), hexc('#ddd3b6'), hexc('#8a6a48')
    def scale(p, s): return cells(p * V(1, .8, 1), 135, 6)
    def paint(p, n):
        s, k, aa = body.where(p); v = fbm(p, 8, 2); on = sstep(-.5, .0, k + (v - .5) * .6); c = mix(np.broadcast_to(pale, p.shape), mix(np.broadcast_to(slate, p.shape), rust, sstep(.48, .68, fbm(p * V(1, .7, 1), 15, 5)) * .65), on)
        c = mix(c, hexc('#33352f'), (sstep(.5, .95, k) * .55 + sstep(.55, .7, fbm(p * V(1, .6, 1), 21, 12)) * sstep(-.1, .4, k) * .6).clip(0, .8)); f = np.minimum(np.minimum(b.near(p, 'flipper')[0], b.near(p, 'fluke')[0] + .1), 2 - sstep(.8, .87, s)); c = mix(c, hexc('#3f4038') * (.82 + .36 * fbm(p, 45))[..., None], (1 - sstep(1.05, 1.6, f)) * .85)
        hole = np.exp(-(((s - .019) / .0028)**2 + ((aa - .9) / .2)**2)); ear = np.exp(-(((s - .128) / .006)**2 + ((aa - 1.25) / .15)**2)) * .6; c = mix(c, c * .2, np.clip(hole + ear, 0, 1))
        jaw = b.near(p, 'jaw')[0]; gap = (s < .104) * np.maximum(sstep(.5, .85, -n[..., 2]) * (p[..., 2] > np.interp(p[..., 1], ys[::-1] if ys[0] > ys[-1] else ys, zs[::-1] if ys[0] > ys[-1] else zs) + .006), sstep(.5, .85, n[..., 2]) * (p[..., 2] < -.012) * (jaw < 1.3)); c = mix(c, mix(slate, rust, .35), (1 - sstep(1.1, 1.7, jaw)) * sstep(-.55, .0, n[..., 2] + (v - .5) * .6) * (1 - sstep(.1, .135, s)) * (1 - gap) * .85); c = mix(c, hexc('#7d4a42'), gap * .9)
        return c * (.84 + .24 * sstep(.05, .3, scale(p, s)))[..., None]
    def bump(p, n): s, k, aa = body.where(p); return sstep(.0, .5, 1 - scale(p, s)) * .4 + fbm(p, 12, 4, 2) * .1
    return b.build('globidens', paint, voxel=.0028, soft=2, relief=bump, bump=.9, rough=.45)


@life('enchoteuthis')
def _():
    # Enchoteuthis melanae: a giant relative of the octopus, with a long body like a torpedo, two triangular fins at the back of it, eight short arms with a web and no long tentacles.
    b = Body(); m = b.hard
    b.loft([(0, .5, .0), (0, .32, .003), (0, .08, .002), (0, -.165, 0)], [(0, .004), (.05, .019), (.15, .04), (.35, .068), (.6, .083), (.82, .083), (.95, .076), (1, .068)], [(0, .004), (.05, .018), (.15, .037), (.35, .062), (.6, .074), (.82, .074), (.95, .068), (1, .06)], tag='mantle', nv=120, nu=48)
    b.loft([(0, -.13, 0), (0, -.2, .002), (0, -.26, .001), (0, -.32, 0)], [(0, .052), (.35, .058), (.65, .062), (1, .04)], [(0, .046), (.4, .051), (.7, .049), (1, .036)], tag='head', nv=50, nu=40); b.loft([(0, -.12, -.05), (0, -.185, -.058), (0, -.225, -.056)], [(0, .03), (1, .017)], tag='head', nv=24, nu=20)
    for sg in (1, -1):
        sheet(b, (0, .2), [(0, .492), (.03, .47), (.07, .42), (.12, .36), (.165, .305), (.19, .272), (.2, .25)], [(0, .19), (.06, .195), (.11, .206), (.16, .222), (.19, .236), (.2, .244)], [(0, .012), (.08, .008), (.15, .0045), (.2, .0022)], tag='fin', side=sg, nv=60, nu=24)
        b.ball((sg * .046, -.243, .012), (.022, .029, .025), tag='head'); eyeball(m, (sg * .0585, -.244, .014), .0155, (sg, -.1, .12), '#b08a48', pupil=.6, slit=(1, .42), white='#3b1a18')
    dirs = []
    for i in range(8):
        a = 2 * PI * (i + .5) / 8; d = V(math.sin(a), 0, math.cos(a)); dirs.append(d); long = (.185, .2, .205, .195)[min(i, 7 - i)]; side_ = V(math.cos(a), 0, -math.sin(a)) * (.012 if i % 2 else -.01)
        P = [d * .026 + [0, -.3, 0], d * .038 + [0, -.345, 0], d * .05 + side_ * .5 + [0, -.3 - long * .6, -.003], d * .043 + side_ + [0, -.3 - long * .85, -.006], d * .05 + side_ * 1.4 + [0, -.3 - long, -.008]]
        b.loft(P, [(0, .0185), (.35, .0145), (.7, .0085), (1, .0026)], tag='arm', nv=50, nu=16)
        for j in range(11):  # one row of suckers
            t = .22 + .066 * j; q = np.array([curve(list(zip(np.linspace(0, 1, 5), [v[x] for v in P])), V(t))[0] for x in range(3)]); r = .0145 * (1 - t * .75); m.ball(q - d * r * .92, (.0042 * (1.15 - t * .7),) * 3, plain('#d9b3a0', '#a86a5c', 90), nu=8, nv=5, share=.003)
    for i in range(8):  # the web between the arms
        d0, d1 = dirs[i], dirs[(i + 1) % 8]; u = np.linspace(0, 1, 9); w = np.linspace(0, 1, 8); rows = [np.stack([(d0 * (1 - k) + d1 * k) * (.03 + .016 * t) * (1 + .05 * math.sin(k * PI)) + [0, -.31 - .075 * t * (1 - .35 * math.sin(k * PI)), 0] for k in u]) for t in w]
        P = np.stack(rows, 0); P = np.concatenate([P, (P * [.93, 1, .93])[::-1]], 0); m.add(P, lambda p, u_, v: mix(np.broadcast_to(hexc('#7d332c'), p.shape), hexc('#a8584a'), fbm(p, 30, 3)), .02)
    def paint(p, n):
        y = p[..., 1]; w = fbm(p, 7, 2) - .5; up = sstep(-.8, .4, n[..., 2] + w * .7); c = mix(np.broadcast_to(hexc('#c49a84'), p.shape), hexc('#7d4034'), up); c = mix(c, hexc('#4d2320'), sstep(.48, .7, fbm(p * V(1, .6, 1), 12, 8)) * up * .75); c = mix(c, hexc('#b98268'), sstep(.6, .74, fbm(p * V(1, .7, 1), 17, 21)) * .4)
        c = mix(c, hexc('#45151a'), (1 - sstep(.16, .32, cells(p, 70, 6))) * (.2 + .45 * up)); f, _ = b.near(p, 'fin'); c = mix(c, hexc('#a5584a'), (1 - sstep(1., 1.4, f)) * .4 * (np.abs(p[..., 0]) > .06)); return mix(c, hexc('#3d1517'), np.exp(-((y + .166) / .005)**2) * .65)
    return b.build('enchoteuthis', paint, voxel=.0032, soft=2, relief=lambda p, n: fbm(p * V(1, .5, 1), 34, 3) * .5 + cells(p, 90, 4) * .15, bump=.5, rough=.3)


@life('ischyrhiza')
def _():
    # Ischyrhiza mira, a sawskate: a flat ray with a long pointed snout that has teeth along both sides, wide front fins, a thin tail and rows of thorns on its back.
    W = [(0, .005), (.02, .0105), (.1, .019), (.2, .029), (.28, .041), (.34, .06), (.4, .075), (.48, .074), (.58, .055), (.68, .035), (.8, .019), (.92, .0095), (1, .004)]
    top = [(0, .004), (.02, .007), (.1, .0095), (.2, .012), (.28, .019), (.34, .03), (.4, .037), (.48, .04), (.58, .036), (.68, .027), (.8, .017), (.92, .01), (1, .004)]
    bottom = [(0, -.004), (.02, -.006), (.1, -.0075), (.2, -.0095), (.28, -.014), (.34, -.019), (.4, -.022), (.48, -.022), (.58, -.019), (.68, -.014), (.8, -.009), (.92, -.006), (1, -.003)]
    b = Body(); body = Shape(W, top, bottom); body.loft(b, nv=160, nu=48); m = b.hard; g = np.random.default_rng(3)
    for sg in (1, -1):
        sheet(b, (0, .225), [(0, .235), (.03, .222), (.06, .172), (.1, .115), (.15, .066), (.195, .032), (.216, .012), (.225, -.01)], [(0, -.09), (.05, -.1), (.1, -.098), (.15, -.083), (.195, -.056), (.216, -.036), (.225, -.02)], [(0, .024), (.07, .017), (.14, .0085), (.225, .0024)], z=[(0, .004), (.1, .002), (.225, .006)], tag='fin', side=sg, nv=70, nu=30)
        sheet(b, (0, .095), [(0, -.1), (.03, -.108), (.07, -.135), (.095, -.165)], [(0, -.205), (.04, -.208), (.075, -.2), (.095, -.182)], [(0, .013), (.05, .008), (.095, .0025)], tag='fin', side=sg, nv=40, nu=22)
        for i in range(17):  # the teeth of its snout, with some shorter new ones
            s = .012 + .0168 * i; l = (.0135 + .008 * (i / 16)) * (1 if i % 5 != 3 else .6); x = float(body.at(body.W, s)); a = V(sg * x * .8, .5 - s, 0); e = a + V(sg * (l + x * .2), -.2 * l, 0); m.tube([a, (a + e) / 2 + [0, .0006, 0], e], [(0, .0031), (.55, .0024), (1, .0005)], plain('#d9c9a2', '#8d7448', 90), nu=7, nv=8, flat=.6, share=.006)
        q = m.surf(.345, .98, .06) * [sg, 1, 1]; b.ball(q, (.012, .017, .01), tag='brow'); eyeball(m, q + [sg * .0055, .001, .0035], .0085, (sg, .25, .5), '#a88c4c', pupil=.5, slit=(1, .5), white='#2b241c')
    for s0, s1, h in ((.775, .835, .062), (.868, .922, .054)): m.fin(s0, s1, 0, [(0, h * .35), (.25, h * .9), (.45, h), (.7, h * .55), (1, h * .2)], [(0, h * .5), (.4, h * .75), (1, h * .4)], tint('#5f4e39', '#3b3024', .7, .2), thick=.006, share=.05)
    m.tail(.97, .03, [(0, .075), (.25, .06), (.5, .035), (.75, .03), (1, .018)], tint('#5f4e39', '#3b3024', .7, .2), thick=.005)
    for i in range(26):  # thorns along the middle of the back and tail
        s = .4 + .0145 * i; q = m.surf(s, 0, .06); m.tube([q, q + [0, -.003, .006], q + [0, -.0085, .0095]], [(0, .0032), (.6, .0017), (1, .0003)], plain('#a08a62', '#7d6749', 80), nu=6, nv=6, share=.003)
    for i in range(44):
        x, y = g.uniform(-.13, .13), g.uniform(-.06, .12); y = min(y, .11 - .75 * abs(x)); q = V(x, y, float(np.interp(abs(x), (0, .07, .14), (.036, .019, .0105))) * (1 - .25 * abs(y - .02) / .1)); m.tube([q - [0, 0, .003], q + [0, -.003, .0045]], [(0, .0026), (1, .0004)], plain('#8f7a55', '#6b583d', 80), nu=5, nv=4, share=.002)
    def paint(p, n):
        s = .5 - p[..., 1]; up = sstep(-.25, .25, n[..., 2]); v = fbm(p * V(1, .8, 1), 9, 3); c = mix(np.broadcast_to(hexc('#7d6749'), p.shape), hexc('#4b3c2a'), sstep(.4, .65, v) * .8); c = mix(c, hexc('#a68d64'), (1 - sstep(.12, .3, cells(p * V(1, 1, .3), 26, 8))) * .55); c = mix(c, hexc('#33291d'), (1 - sstep(.16, .3, cells(p * V(1, 1, .3), 44, 2))) * .5)
        c = mix(c, hexc('#8f7a5a'), (1 - sstep(.24, .34, s)) * .45); x = np.abs(p[..., 0]); hole = np.exp(-(((x - .043) / .0075)**2 + ((p[..., 1] - .125) / .0065)**2)); c = mix(c, hexc('#15100c'), hole * .9)
        low = np.broadcast_to(hexc('#e6dcc8'), p.shape) * (.93 + .1 * v)[..., None]; low = mix(low, hexc('#5a3a30'), (1 - sstep(.0028, .005, np.abs(p[..., 1] - .135 + 3 * x * x))) * (x < .04))
        for j in range(5): low = mix(low, hexc('#8a6455'), 1 - sstep(.6, 1.1, np.hypot((x - .062 + .005 * j) / .012, (p[..., 1] - .085 + .024 * j) / .0028)))
        return mix(low, c, up)
    return b.build('ischyrhiza', paint, voxel=.0031, soft=3, relief=lambda p, n: (1 - np.minimum(cells(p, 110), .6)) * .6 + fbm(p, 20, 3) * .25, bump=.7, rough=.5)


@life('toxochelys')
def _():
    # Toxochelys latiremis: an early sea turtle with a flat oval shell, a low keel, a broad triangular head with eyes that look up, and flippers that are still short, with claws.
    W = [(0, .09), (.04, .15), (.13, .212), (.28, .25), (.47, .258), (.66, .24), (.83, .185), (.94, .11), (1, .03)]
    top = [(0, .026), (.06, .047), (.2, .074), (.4, .084), (.62, .07), (.82, .044), (.94, .022), (1, .006)]; bottom = [(0, -.03), (.06, -.046), (.2, -.06), (.4, -.064), (.62, -.054), (.82, -.034), (.94, -.016), (1, -.006)]
    brown, seam = hexc('#6d5638'), hexc('#33281b'); edges = (.045, .225, .415, .6, .775, .93)
    def seams(s, x):
        ax = np.abs(x); z = np.interp(s, [q for i in range(5) for q in (edges[i], (edges[i] + edges[i + 1]) / 2)] + [edges[5]], [v for i in range(5) for v in (.2, .3)] + [.16]); d = np.abs(ax - z) * .25
        for q in edges: d = np.minimum(d, np.where(ax < z, np.abs(s - q) * .62, 9))
        for i in range(5): q = (edges[i] + edges[i + 1]) / 2; d = np.minimum(d, np.where((ax > z) & (ax < .84), np.abs(s - q - .05 * (ax - .3)) * .62, 9))
        d = np.minimum(d, np.abs(ax - .84) * .25); k = np.abs(((s * 12) % 1) - .5); return np.minimum(d, np.where(ax > .84, k * .05, 9))
    def skin(p, n):
        v = cells(p, 62, 3); c = mix(np.broadcast_to(hexc('#d3c39a'), p.shape), mix(np.broadcast_to(hexc('#6f6545'), p.shape), hexc('#413a28'), 1 - sstep(.28, .58, v)), sstep(-.35, .25, n[..., 2] + (fbm(p, 12, 4) - .5) * .5)); x = np.abs(p[..., 0]); front = p[..., 1] > .3
        lip = np.exp(-((p[..., 2] + .01 + .09 * np.clip(.43 - p[..., 1], 0, .1)) / .0018)**2) * sstep(.325, .34, p[..., 1]); c = mix(c, hexc('#9a8a5e') * (.8 + .4 * fbm(p, 60, 7))[..., None], sstep(.425, .445, p[..., 1]) * .8); hole = np.exp(-(((p[..., 1] - .466) / .0025)**2 + ((x - .007) / .0025)**2)) * (p[..., 2] > 0); return mix(c, hexc('#1c1812'), np.clip(lip * .8 + hole, 0, 1) * front)
    def dome(p, s, x, n):
        c = mix(np.broadcast_to(brown, p.shape), hexc('#463622'), sstep(.42, .66, fbm(p, 12, 5)) * .8); c = mix(c, hexc('#a2854f'), sstep(.5, .75, fbm(p * V(1, 1, .4), 30, 9)) * .55); return mix(c, seam, (1 - sstep(.0016, .0046, seams(s, x))) * .85)
    under = lambda p, s, x: mix(np.broadcast_to(hexc('#dccb9c'), p.shape), hexc('#a89468'), sstep(.45, .7, fbm(p, 14, 6)) * .5)
    def beak(b, y, hz, hw, hh):  # a broad head that narrows to a blunt point, with eyes near the top
        b.loft([(0, y - .115, hz), (0, y - .05, hz), (0, y + .012, hz - .004), (0, y + .026, hz - .009)], [(0, hw), (.35, hw * .86), (.75, hw * .46), (.93, hw * .25), (1, hw * .1)], [(0, hh * .9), (.5, hh * .8), (.85, hh * .5), (1, hh * .25)], tag='head', nv=44, nu=32)
        for sg in (1, -1): c = V(sg * hw * .5, y - .042, hz + hh * .62); b.ball(c - [sg * .002, 0, .002], (.0125, .018, .011), tag='head'); eyeball(b.hard, c + [sg * .003, .003, .0035], .0102, (sg * .8, .3, .62), '#7a5c2c', pupil=.5, white='#15120d')
    def extra(b):
        horn = plain('#3d3322', '#8f7d55', 80)
        for sg in (1, -1):
            for y_, x_, z_, d, lean, long, ks, j in ((.15, .17, -.01, (.95, .18, -.12), .42, .27, (.62, .78), 'front'), (-.235, .15, -.012, (.62, -.78, -.12), .28, .185, (.8, .92), 'hind')):
                u = V(*d); u /= np.linalg.norm(u)
                for k in ks:
                    c = V(x_, y_, z_) + u * long * k + V(0, -1, 0) * lean * long * k * k; f = V(.25, 1, 0) if j == 'front' else V(1, -.2, 0); f = f / np.linalg.norm(f); half = .5 * (.105 if j == 'front' else .1) * float(np.interp(k, (.42, .7, .92), (.92, .6, .32) if j == 'front' else (.9, .97, .7))); a = (c + f * half * .8) * [sg, 1, 1]; e = (c + f * (half + .009) + u * .009) * [sg, 1, 1]
                    b.hard.tube([a, (a + e) / 2, e], [(0, .0042), (.6, .0028), (1, .0005)], horn, nu=7, nv=7, share=.005); moves(b.hard, 1, b.joints, f'{j}{sg}1')
    return turtle('toxochelys', (.215, -.43), W, top, bottom, (.17, .083, .05, .01, .05), (.15, .17, -.01, .27, .105, .42), (-.235, .15, -.012, .185, .1, .28), skin, dome, under, eye=('#5d4523', .003), tail=.085, relief=lambda p, s, x: np.exp(-(x / .05)**2) * (.7 + .5 * np.abs(np.sin(s * 5.5 * PI))) + sstep(.0, .006, seams(s, x)) * .45 + fbm(p, 45) * .25, extra=extra, beak=beak, amp=.5)

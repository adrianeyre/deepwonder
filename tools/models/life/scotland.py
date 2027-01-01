"""Supporting Life for issue #349. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
from lib import Grown, Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
from body import Body, eye, moves

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


def tone(p, colour, by=.14, scale=30, seed=0):
    """One colour with a soft, uneven grain."""
    return hexc(colour) * (1 - by + 2 * by * fbm(p, scale, seed))[..., None]


def along(path, *tables):
    """Widths given by the true distance along a path, for Body.loft, which counts the points of the path instead."""
    p = np.array(path, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); t = np.linspace(0, 1, len(p)); return [[(float(np.interp(q * d[-1], d, t)), v) for q, v in k] for k in tables]


# --- whales and dolphins --------------------------------------------------------------------------------
class Whale(Body):
    """A whale or dolphin in one skin: trunk, lower jaw, back fin, flukes and jointed flippers. The tables run from the snout
    (0) to the flukes, in parts of the whole length: the line of the back, the line of the belly, and half the width."""

    def __init__(self, top, bot, wide, end=.95, nv=150):
        super().__init__(); self.top, self.bot, self.wide = top, bot, wide; self.trunk(top, bot, wide, 0, end, nv)

    def trunk(self, top, bot, wide, start, end, nv, tag='body', power=2.):
        u = np.linspace(0, 1, nv); s = start + (end - start) * u**1.7; a, b, w = curve(top, s), curve(bot, s), curve(wide, s)  # closer together at the snout
        return self.loft([(0, .5 - q, (x + y) / 2) for q, x, y in zip(s, a, b)], list(zip(u, w)), list(zip(u, (a - b) / 2)), nv=nv, nu=48, tag=tag, power=power)

    def side(self, y, z, sg=1, sink=0.):
        """The point on the skin at this place along the body and this height."""
        s = np.array([.5 - y]); a, b, w = (float(curve(t, s)[0]) for t in (self.top, self.bot, self.wide)); k = min(abs((z - (a + b) / 2) / ((a - b) / 2)), .999)
        return np.array([sg * (w * math.sqrt(1 - k * k) - sink), y, z])

    def plate(self, path, chord, thick, up, move=None, tag=None, nv=110):
        """A flat, stiff fin. path: its middle line, chord: half its width, thick: half its thickness."""
        return self.loft(path, chord, thick, up=up, move=move, tag=tag, nu=26, nv=nv)

    def dorsal(self, lead, trail, high, thick=.0085):
        """The back fin. lead, trail: where its front and back edges are, from its foot (0) to its tip (1)."""
        k = np.linspace(0, 1, 16); a, b = curve(lead, k), curve(trail, k); foot = float(curve(self.top, np.array([.5 - (a[0] + b[0]) / 2]))[0])
        return self.plate([(0, (x + y) / 2, foot - .012 + (high + .012) * q) for q, x, y in zip(k, a, b)], list(zip(k, (a - b) / 2)), [(0, thick), (.6, thick * .62), (1, .0042)], (1, 0, 0), tag='dorsal')

    def flukes(self, lead, trail, half, z=0., thick=.0095, amp=.3):
        self.joint('flukes', (0, trail[0][1] + .1, z), (1, 0, 0), amp=amp, phase=0.); k = np.linspace(0, 1, 18); a, b = curve(lead, k), curve(trail, k)
        for sg in (1, -1): self.plate([(sg * (-.004 + (half + .004) * q), (x + y) / 2, z) for q, x, y in zip(k, a, b)], list(zip(k, (a - b) / 2)), [(0, thick), (.5, thick * .62), (1, .0042)], (0, 0, 1), move=[(-2, -1, 'flukes')], tag='flukes')
        self.pieces[0]['move'] = [(.86, .985, 'flukes')]; return self

    def flipper(self, root, d, long, chord, bend=.25, thick=.0085, face=(.5, -.1, .85)):
        """A flipper on each side with a joint at the shoulder, and one halfway that lets the tip bend."""
        for sg in (1, -1):
            r = np.array([sg * root[0], root[1], root[2]]); o = np.array([sg * d[0], d[1], d[2]]); o /= np.linalg.norm(o); s = f'{sg}'
            self.joint('flipper' + s, r, (0, sg, .25), amp=.13, phase=.5, bias=.05); self.joint('tip' + s, r + o * long * .5, (0, sg, .2), 'flipper' + s, amp=.1, phase=-.5)
            self.plate([r - o * .03, r + o * long * .3, r + o * long * .65 + [0, -bend * long * .22, 0], r + o * long + [0, -bend * long * .8, 0]], chord, [(0, thick * 1.4), (.35, thick), (.8, thick * .55), (1, .004)], (sg * face[0], face[1], face[2]), move=[(.16, .32, 'flipper' + s), (.42, .7, 'tip' + s)], tag='flipper')
        return self

    def mouth(self, p, line, w=.0022):
        """How much each point lies in the line of the mouth. line: [(y, z), ...] from its corner to the tip of the snout."""
        y = p[..., 1]; return (1 - sstep(w * .45, w, np.abs(p[..., 2] - curve(line, y)))) * sstep(line[0][0] - .004, line[0][0] + .003, y)

    def off(self, p):
        """How far each point is from the middle of the trunk. 1 is on its skin, and the fins are further out."""
        s = .5 - p[..., 1]; a, b, w = (curve(t, s) for t in (self.top, self.bot, self.wide)); return np.hypot(p[..., 0] / np.maximum(w, .004), (p[..., 2] - (a + b) / 2) / np.maximum((a - b) / 2, .004))

    def finned(self, p, c, colour):
        """Paints the fins and flukes, with a soft edge where they leave the body."""
        k, _ = self.near(p, 'flukes'); return mix(c, colour, np.maximum(sstep(1.06, 1.3, self.off(p)) * (p[..., 1] > -.36) * (p[..., 1] < .3), 1 - sstep(1.1, 1.7, k)))

    def eyeball(self, y, z, r, sink=.72, iris='#2a1c14'):
        for sg in (1, -1): c = self.side(y, z, sg, r * sink); eye(self.hard, c, r, (sg, .12, .05), iris, pupil=.6, white='#17120f', share=.03)
        return self


def hole(p, at, r, back=True):
    """A blowhole like a crescent with its points forwards."""
    x, y = p[..., 0], p[..., 1] - at[1]; d = np.hypot(x, y + (.35 * r if back else 0)); return (1 - sstep(r * .16, r * .3, np.abs(d - r))) * sstep(-.2 * r, .2 * r, (-y if back else y) + .1 * r) * (p[..., 2] > at[2])


@life('minke-whale')
def _():
    # Balaenoptera acutorostrata: a sharp, flat snout with one ridge, a white band on each flipper, a small hooked fin two
    # thirds of the way back, and folds in the throat that end just behind the flippers.
    top = [(0, -.01), (.02, -.002), (.06, .008), (.12, .022), (.16, .034), (.2, .047), (.28, .066), (.4, .076), (.55, .069), (.66, .056), (.8, .036), (.9, .022), (.95, .014)]
    bot = [(0, -.017), (.02, -.02), (.06, -.027), (.12, -.044), (.18, -.066), (.26, -.085), (.36, -.09), (.5, -.078), (.65, -.053), (.8, -.027), (.9, -.011), (.95, -.003)]
    b = Whale(top, bot, [(0, .003), (.02, .009), (.06, .021), (.12, .037), (.18, .054), (.28, .074), (.38, .08), (.52, .07), (.68, .043), (.82, .021), (.95, .008)])
    # The lower jaw is a little wider than the snout, so the snout lies in it like a lid.
    b.trunk([(0, -.016), (.06, -.017), (.14, -.026), (.2, -.042), (.3, -.06)], [(0, -.023), (.03, -.04), (.08, -.055), (.16, -.072), (.3, -.088)], [(0, .006), (.03, .021), (.08, .036), (.15, .05), (.2, .058), (.3, .05)], -.004, .3, 70, tag='jaw')
    b.loft([(0, .497, -.008), (0, .42, .012), (0, .34, .036)], [(0, .003), (.5, .006), (1, .007)], [(0, .003), (.5, .005), (1, .006)], tag='ridge')
    b.ball((0, .336, .036), (.016, .022, .009), tag='ridge')
    b.dorsal([(0, -.145), (.4, -.17), (.8, -.194), (1, -.207)], [(0, -.214), (.4, -.209), (.8, -.211), (1, -.213)], .043)
    b.flukes([(0, -.405), (.3, -.421), (.7, -.452), (1, -.487)], [(0, -.458), (.1, -.481), (.5, -.485), (1, -.498)], .145, z=.004)
    b.flipper((.062, .2, -.05), (.62, -.62, -.42), .135, [(0, .02), (.3, .021), (.6, .017), (.85, .009), (1, .003)], thick=.0075)
    line = [(.292, -.05), (.31, -.043), (.34, -.03), (.4, -.02), (.46, -.0165), (.51, -.0165)]
    b.eyeball(.302, -.022, .0062)
    dark, grey, white = hexc('#2d3338'), hexc('#7d868c'), hexc('#e6e8e6')
    def pleat(p):
        # Grooves that run along the throat and meet at the chin. They end a little behind the flippers.
        y = p[..., 1]; w = np.where(y > .2, curve([(.2, .058), (.35, .052), (.42, .036), (.47, .021), (.5, .008)], y), curve(b.wide, .5 - y)); z0 = curve([(.02, -.004), (.2, -.015), (.36, -.02), (.5, -.016)], y)
        a = np.arctan2(np.abs(p[..., 0]) / w, np.maximum(z0 - p[..., 2], 0) / np.maximum(z0 - curve(b.bot, .5 - y) + .004, .004)); on = (1 - sstep(1.15, 1.3, a)) * sstep(.03 + .05 * a, .06 + .05 * a, y) * (1 - sstep(.47, .49, y)) * (1 - sstep(1.06, 1.16, b.off(p)) * (y < .25))
        return on, np.abs(np.sin(a * 17))
    def paint(p, n):
        y, z = p[..., 1], p[..., 2]; f = fbm(p * np.array([1, .5, 1]), 9, 2); edge = -.026 + .02 * sstep(.2, -.3, y) + .012 * np.sin(y * 17) + (f - .5) * .03
        c = mix(np.broadcast_to(white, p.shape), dark, sstep(-.012, .016, z - edge)); low = -.004 + (f - .5) * .03
        # Pale smoke behind the flipper and along the flank, as the northern whales have.
        for y0, w, k in ((.13, .05, .75), (-.02, .07, .5), (-.2, .05, .3)): c = mix(c, grey, np.exp(-((y - y0 - (z - low) * 1.1) / w)**2) * np.exp(-((z - low) / .03)**2) * k)
        fl, t = b.near(p, 'flipper'); c = mix(c, mix(np.broadcast_to(dark, p.shape), white, sstep(.4, .45, t) * (1 - sstep(.66, .71, t))), sstep(1.06, 1.25, b.off(p)) * (y > -.1) * (y < .235)); c = mix(c, dark, sstep(1.1, 1.25, b.off(p)) * (y < -.1) * (y > -.36))
        k, t = b.near(p, 'flukes'); c = mix(c, mix(np.broadcast_to(dark, p.shape), hexc('#c9cecd'), sstep(.2, -.4, n[..., 2]) * (1 - sstep(.7, .95, t)) * .8), 1 - sstep(1.1, 1.7, k))
        on, wave = pleat(p); c = c * (1 - .42 * (1 - sstep(.05, .5, wave)) * on)[..., None]
        for sg in (1, -1): c = mix(c, hexc('#0b0c0d'), (1 - sstep(.0012, .0026, np.abs(p[..., 0] - sg * (.0045 + (.338 - y) * .18)))) * (np.abs(y - .333) < .013) * (z > .03))
        c = mix(c, hexc('#0d0e10'), b.mouth(p, line, .003)); return c * (.88 + .24 * fbm(p, 36, 3))[..., None]
    relief = lambda p, n: np.prod(pleat(p), 0)**.6 * .8 + (1 - pleat(p)[0]) * .5 + fbm(p, 20, 3) * .3 - b.mouth(p, line, .004) * .8
    return b.build('minke-whale', paint, voxel=.003, relief=relief, bump=.9, rough=.38)


@life('harbour-porpoise')
def _():
    # Phocoena phocoena: small and stout, no beak, a short mouth that turns up, and a low triangular fin.
    top = [(0, -.006), (.008, .008), (.025, .026), (.055, .044), (.1, .057), (.18, .076), (.3, .094), (.42, .1), (.55, .087), (.7, .06), (.85, .035), (.95, .018)]
    bot = [(0, -.016), (.008, -.028), (.03, -.043), (.07, -.058), (.14, -.078), (.26, -.1), (.38, -.105), (.52, -.09), (.68, -.055), (.82, -.024), (.9, -.01), (.95, -.004)]
    b = Whale(top, bot, [(0, .008), (.008, .02), (.025, .033), (.06, .048), (.12, .066), (.22, .088), (.34, .098), (.48, .088), (.64, .058), (.8, .027), (.9, .013), (.95, .009)])
    b.dorsal([(0, .055), (.5, .006), (.85, -.024), (1, -.036)], [(0, -.088), (.35, -.066), (.8, -.05), (1, -.045)], .068, thick=.01)
    b.flukes([(0, -.4), (.3, -.413), (.7, -.442), (1, -.482)], [(0, -.456), (.1, -.481), (.5, -.487), (1, -.496)], .135, z=.006)
    b.flipper((.066, .268, -.058), (.66, -.55, -.45), .13, [(0, .021), (.3, .024), (.6, .021), (.85, .013), (1, .005)], bend=.18)
    line = [(.436, -.001), (.447, -.01), (.462, -.016), (.485, -.017), (.51, -.013)]; b.eyeball(.418, .011, .0074)
    back, side, white, gape = hexc('#3f464b'), hexc('#8b9396'), hexc('#ecebe6'), hexc('#4a5054')
    def paint(p, n):
        y, z = p[..., 1], p[..., 2]; f = (fbm(p * np.array([1, .6, 1]), 8, 2) - .5) * .05; up = .02 + .03 * sstep(.35, 0, y) - .02 * sstep(-.1, -.4, y)
        c = mix(np.broadcast_to(white, p.shape), side, sstep(-.052, -.012, z + f + .02 * sstep(.2, -.1, y) - .012 * sstep(.35, .45, y))); c = mix(c, back, sstep(up - .03, up + .022, z + f))
        c = c * (.93 + .14 * noise(p * np.array([1, .3, 1]), 60, 5))[..., None]
        w = -.014 - (.432 - y) * .21; q = fbm(p, 24, 8) - .5; c = mix(c, gape, (1 - sstep(.001, .013, np.abs(z - w + q * .025))) * (1 - sstep(.4, .43, y)) * sstep(.255, .285, y) * .6)  # the dark line from the mouth to the flipper
        c = mix(c, hexc('#33383c'), (1 - sstep(.006, .013, np.abs(z - curve(line, y)))) * sstep(.455, .475, y) * .8)
        c = b.finned(p, c, back * .92)
        c = mix(c, hexc('#121416'), hole(p, (0, .4, .045), .0085)); return mix(c, hexc('#101214'), b.mouth(p, line, .0032)) * (.92 + .16 * fbm(p, 40, 3))[..., None]
    return b.build('harbour-porpoise', paint, voxel=.003, relief=lambda p, n: fbm(p, 16, 3) * .3 - b.mouth(p, line, .0045) * .9 - hole(p, (0, .4, .045), .0085) * .7, bump=.8, rough=.32)


@life('white-beaked-dolphin')
def _():
    # Lagenorhynchus albirostris: very stout, a short, thick, pale beak, a tall hooked fin, and pale patches along the
    # flank and over the back behind the fin.
    top = [(0, -.022), (.01, -.014), (.035, -.01), (.043, .004), (.06, .026), (.09, .045), (.14, .062), (.24, .084), (.38, .1), (.5, .096), (.64, .074), (.8, .045), (.9, .027), (.95, .016)]
    bot = [(0, -.032), (.01, -.04), (.04, -.046), (.08, -.058), (.15, -.08), (.27, -.1), (.4, -.104), (.54, -.088), (.68, -.056), (.8, -.03), (.9, -.013), (.95, -.004)]
    b = Whale(top, bot, [(0, .008), (.01, .017), (.035, .023), (.05, .034), (.08, .05), (.14, .068), (.24, .09), (.36, .1), (.5, .09), (.66, .056), (.8, .028), (.9, .014), (.95, .009)])
    b.dorsal([(0, .055), (.35, .008), (.7, -.036), (.92, -.071), (1, -.084)], [(0, -.07), (.25, -.052), (.6, -.055), (.9, -.08), (1, -.092)], .108, thick=.0105)
    b.flukes([(0, -.402), (.3, -.417), (.7, -.45), (1, -.49)], [(0, -.457), (.1, -.481), (.5, -.484), (1, -.498)], .14, z=.005)
    b.flipper((.072, .26, -.06), (.62, -.6, -.46), .165, [(0, .023), (.3, .025), (.6, .02), (.85, .011), (1, .003)], bend=.3)
    line = [(.39, -.018), (.402, -.026), (.42, -.029), (.46, -.028), (.51, -.027)]; b.eyeball(.383, .002, .0078)
    dark, grey, pale = hexc('#2b3035'), hexc('#5c646a'), hexc('#dfe1de')
    def paint(p, n):
        y, z = p[..., 1], p[..., 2]; f = (fbm(p * np.array([1, .5, 1]), 9, 4) - .5); q = f * .045
        c = mix(np.broadcast_to(pale, p.shape), dark, sstep(-.062, -.036, z + q + .012 * np.sin(y * 12 + .6)))
        blaze = np.exp(-((z + q - (.034 - .1 * (y - .1)**2 * 3 + .05 * sstep(-.05, -.32, y) * 0)) / .016)**2) * sstep(-.3, -.2, y) * (1 - sstep(.27, .35, y)) * (.55 + .45 * sstep(.02, -.1, y))  # from above the eye to the tail
        low = np.exp(-((z + q - (-.012 + .13 * sstep(.05, -.3, y))) / .024)**2) * sstep(-.36, -.24, y) * (1 - sstep(-.02, .08, y))
        c = mix(c, grey, np.exp(-((z + q) / .03)**2) * sstep(-.2, .05, y) * .4); c = mix(c, pale * .93, np.clip(blaze * .85 + low, 0, .92))
        c = mix(c, hexc('#a9afaf'), sstep(-.09, -.13, y + q) * (1 - sstep(-.33, -.27, -(y + q) * -1) * 0) * sstep(-.35, -.27, y) * sstep(.02, .055, z) * .75)  # the saddle
        beak = sstep(.448, .464, y - np.maximum(z + .012, 0) * .9 + q * .3); c = mix(c, hexc('#e9e6df') * (.86 + .28 * fbm(p, 70, 6))[..., None], beak * .92)
        c = b.finned(p, c, dark * .95)
        c = mix(c, hexc('#1c2023'), np.exp(-(((y - .383) / .02)**2 + ((z - .002) / .011)**2)) * .8); c = mix(c, hexc('#101214'), hole(p, (0, .385, .045), .009))
        return mix(c, hexc('#15171a'), b.mouth(p, line, .0026)) * (.9 + .2 * fbm(p, 34, 3))[..., None]
    return b.build('white-beaked-dolphin', paint, voxel=.003, relief=lambda p, n: fbm(p, 16, 3) * .3 - b.mouth(p, line, .0045) * .9 - hole(p, (0, .385, .045), .009) * .7, bump=.8, rough=.3)


@life('rissos-dolphin')
def _():
    # Grampus griseus: a blunt, square head with a crease down the forehead, no beak, a very tall fin, long pointed flippers,
    # and pale skin crossed with old scars from other dolphins and from squid.
    top = [(0, 0), (.003, .02), (.009, .038), (.025, .056), (.055, .068), (.1, .075), (.18, .084), (.3, .1), (.4, .102), (.52, .088), (.66, .06), (.8, .037), (.9, .022), (.95, .014)]
    bot = [(0, -.03), (.004, -.041), (.02, -.051), (.05, -.062), (.1, -.076), (.2, -.098), (.32, -.107), (.44, -.096), (.58, -.066), (.7, -.04), (.82, -.021), (.92, -.007), (.95, -.003)]
    b = Whale(top, bot, [(0, .014), (.004, .027), (.012, .039), (.03, .052), (.06, .063), (.12, .076), (.22, .093), (.33, .1), (.46, .084), (.6, .053), (.75, .028), (.88, .013), (.95, .008)])
    b.dorsal([(0, .07), (.35, .022), (.7, -.02), (.92, -.054), (1, -.068)], [(0, -.055), (.25, -.034), (.6, -.036), (.9, -.062), (1, -.076)], .128, thick=.0105)
    b.flukes([(0, -.402), (.3, -.418), (.7, -.452), (1, -.49)], [(0, -.456), (.1, -.481), (.5, -.483), (1, -.498)], .135, z=.005)
    b.flipper((.074, .275, -.062), (.6, -.62, -.46), .185, [(0, .023), (.3, .024), (.6, .018), (.85, .009), (1, .0025)], bend=.36)
    line = [(.425, -.006), (.44, -.017), (.46, -.024), (.485, -.027), (.51, -.028)]; b.eyeball(.418, .012, .0074)
    g = np.random.default_rng(12); cuts = []
    for _ in range(230):  # tooth marks come in twos to fives, side by side
        y = g.triangular(-.36, .2, .5); a = g.uniform(-1.5, 1.5) if g.random() < .85 else g.uniform(-3, 3); t = g.uniform(0, PI); long = g.uniform(.012, .06); gap = g.uniform(.0035, .006)
        for i in range(g.choice([1, 1, 2, 3, 4])): cuts.append((y + i * gap * math.sin(t), a - i * gap * math.cos(t) / .08, t, long * g.uniform(.6, 1), g.uniform(-9, 9), g.uniform(.0004, .0009), g.uniform(.3, 1)))
    def scars(p):
        y, z = p[..., 1], p[..., 2]; s = .5 - y; mid = (curve(top, s) + curve(bot, s)) / 2; a = np.arctan2(p[..., 0], z - mid); out = np.zeros(y.shape); r = curve(b.wide, s)
        for y0, a0, t, l, bend, w, k in cuts:
            m = np.abs(y - y0) < l + .004
            u, v = y[m] - y0, ((a[m] - a0 + PI) % (2 * PI) - PI) * r[m]; q = u * math.cos(t) + v * math.sin(t); e = -u * math.sin(t) + v * math.cos(t) - bend * q * q; out[m] = np.maximum(out[m], (1 - sstep(w * .6, w * 1.5, np.abs(e))) * (1 - sstep(l * .7, l, np.abs(q))) * k)
        ring = np.abs(cells(p, 20, 5) - .2); return np.maximum(out, (1 - sstep(.02, .05, ring)) * sstep(.62, .7, fbm(p, 7, 9)) * .6)  # round marks from squid
    crease = lambda p: (1 - sstep(.0016, .0055, np.abs(p[..., 0]))) * sstep(.425, .45, p[..., 1]) * sstep(-.012, .004, p[..., 2])
    dark, grey, pale, white = hexc('#3b3f43'), hexc('#6a6f73'), hexc('#9b9fa0'), hexc('#ebeae6')
    def paint(p, n):
        y, z = p[..., 1], p[..., 2]; f = fbm(p * np.array([1, .6, 1]), 8, 4); q = (f - .5) * .1; c = mix(np.broadcast_to(grey, p.shape), pale, sstep(.12, .42, y + q) * .85); c = mix(c, dark, sstep(-.05, -.32, y + q * 1.6) * .6)
        c = mix(c, hexc('#d6d6d2'), sstep(.62, .3, fbm(p, 5, 8)) * .0 + sstep(-.045, -.085, z + q * .5) * .8 * sstep(-.3, -.1, y)); c = mix(c, white, np.exp(-(((y - .3) / .09)**2 + ((z + .1) / .03)**2)) * .9)  # an anchor of white on the chest
        c = b.finned(p, c, dark * .85)
        c = mix(c, hexc('#f0efec'), scars(p) * .85); c = mix(c, hexc('#54585b'), np.exp(-(((y - .418) / .013)**2 + ((z - .012) / .009)**2)) * .8)
        c = c * (1 - .3 * crease(p))[..., None]; c = mix(c, hexc('#141618'), hole(p, (0, .385, .05), .009)); return mix(c, hexc('#232628'), b.mouth(p, line, .0028)) * (.9 + .2 * fbm(p, 34, 3))[..., None]
    return b.build('rissos-dolphin', paint, voxel=.003, relief=lambda p, n: fbm(p, 16, 3) * .3 - b.mouth(p, line, .0045) * .9 - crease(p) * 1.3 + scars(p) * .12 - hole(p, (0, .385, .05), .009) * .7, bump=.8, rough=.38)


# --- fish -------------------------------------------------------------------------------------------------
def rays(colour, edge=None, n=16, dark=.35, spots=None, clear=0., back='#6b7f84'):
    """Paint for a thin fin: rays that are darker than the skin between them, and a rim. clear: how much of the water shows through at the edge."""
    C = hexc(colour); E = hexc(edge) if edge else C; B = hexc(back)
    def f(p, a, b):
        r = np.abs(np.sin(a * n * PI)); c = mix(np.broadcast_to(C, p.shape), B, clear * r * sstep(.1, .7, b)); c = mix(c, E, sstep(.72, .97, b)); c = c * (1 - dark + dark * sstep(0, .55, r))[..., None]
        if spots: c = mix(c, hexc(spots[0]), 1 - sstep(spots[2] * .75, spots[2], cells(p, spots[1], 11)))
        return c * (.88 + .24 * fbm(p, 34))[..., None]
    return f


class Fish(Model):
    """A fish from three lines along its body, from the snout (0) to the root of the tail (1): back, belly and half the width.
    mouth: the line of the mouth, [(y, z), ...] from its corner to the snout. gill: the edge of the gill cover, [(z, y), ...].
    line: the lateral line, [(y, z), ...]. dents: more shape, (x, y, z, s, a) -> how far out."""

    def __init__(self, top, bot, wide, paint, mouth=None, gill=None, line=None, lip=.0022, dents=None, relief=None, scales=52, power=2., nu=96, nv=170, colours=('#14110f', None, '#4a3d30')):
        super().__init__(); q = np.linspace(0, 1, 90)**1.4; a, b = curve(top, q), curve(bot, q); self.top, self.bot, self.wide = top, bot, wide; self.gill_, self.mouth_, self.line_ = gill, mouth, line
        dark, cover, stripe = colours
        def on_mouth(p, w): y = p[..., 1]; return (1 - sstep(w * .4, w, np.abs(p[..., 2] - curve(mouth, y)))) * sstep(mouth[0][0] - .003, mouth[0][0] + .004, y) if mouth else np.zeros(y.shape)
        def edge(p): z = p[..., 2]; return p[..., 1] - curve(gill, z), sstep(gill[0][0], gill[0][0] + .012, z) * (1 - sstep(gill[-1][0] - .012, gill[-1][0], z))
        def on_line(p, w): return (1 - sstep(w * .4, w, np.abs(p[..., 2] - curve(line, p[..., 1])))) * (1 - sstep(line[-1][0] - .03, line[-1][0], p[..., 1])) if line else np.zeros(p.shape[:-1])
        def skin(p, s, a):
            c = paint(p, s, a)
            if line: c = mix(c, hexc(stripe), on_line(p, .0034) * .6)
            if gill: d, m = edge(p); c = c * (1 - .5 * m * np.exp(-(np.minimum(d + .001, 0) / .008)**2) * (d < .001) + .1 * m * np.exp(-((d - .006) / .006)**2))[..., None]
            return mix(c, hexc(dark), on_mouth(p, lip * 1.25))
        def bump(p, u, v):
            s = .5 - p[..., 1]; h = relief(p, u, s) if relief else 0
            if scales and not relief: i = s * scales * 2.2; j = u * scales + .5 * (np.floor(i) % 2); h = np.sqrt(np.clip(1 - ((i % 1)**2 * .8 + ((j % 1 - .5) * 1.7)**2), 0, 1)) * .14 * sstep(.14, .24, s) + noise(p, 160) * .15
            if gill: d, m = edge(p); h = h + m * .8 * sstep(-.003, .001, d) * (1 - sstep(.0, .05, d))
            return h - on_mouth(p, lip * 1.6) * 1. - on_line(p, .004) * .25
        self.body(list(zip(q, curve(wide, q))), list(zip(q, (a - b) / 2)), list(zip(q, (a + b) / 2)), skin, nu=nu, nv=nv, power=power, bump=bump)
        P = self.parts[0]['P']; x, y, z = P[..., 0], P[..., 1], P[..., 2]; s = .5 - y; A = np.broadcast_to(np.linspace(0, 2 * PI, nu)[:, None], x.shape); w = np.maximum(curve(wide, s), .002); h = np.maximum((curve(top, s) - curve(bot, s)) / 2, .002); m = (curve(top, s) + curve(bot, s)) / 2
        N = np.stack([x / w**2, 0 * x, (z - m) / h**2], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9; d = -on_mouth(P, lip * 2.4) * lip * 1.1
        if gill: e, k = edge(P); d = d + k * .0045 * sstep(-.004, .002, e) * (1 - sstep(.0, .06, e))
        if dents: d = d + dents(x, y, z, s, A)
        P = P + N * d[..., None]; r = [0, .5, .78, .93]
        for i, k in enumerate(r): c = np.array([0, P[0, i, 1], float(m[0, i])]); P[:, i] = c + (P[:, i] - c) * k + [0, (1 - k * k) * .12 * float(min(w[0, 3], h[0, 3])), 0]  # a round end to the snout
        P[:, -1] = P[:, -1].mean(0); self.parts[0]['P'] = P

    def at(self, y, z, sg=1, sink=0.):
        s = np.array([.5 - y]); a, b, w = (float(curve(t, s)[0]) for t in (self.top, self.bot, self.wide)); k = min(abs((z - (a + b) / 2) / ((a - b) / 2)), .999); return np.array([sg * (w * math.sqrt(1 - k * k) - sink), y, z])

    def out(self, y, z, sg):
        """The way that the skin faces there."""
        a, b, c = self.at(y, z, sg), self.at(y - .006, z, sg), self.at(y, z + .004, sg); n = np.cross(b - a, c - a); n /= np.linalg.norm(n); return n * (1 if n[0] * sg > 0 else -1)

    def paddle(self, y, z0, z1, fan, height, paint, n=13, off=.42, tilt=0., back=0., thick=.004, share=.05):
        """Pectoral fins that stand on edge against the flank. z0, z1: the top and foot of the root, fan: how far the rays spread up and down."""
        for sg in (1, -1):
            k = 2 * n + 1; q = np.linspace(0, 1, k); H = curve(height, q)
            self.foil(lambda a: self.at(y - back * a, z0 + (z1 - z0) * a, sg, .003), lambda a: [sg * off, -1, tilt + fan[0] + (fan[1] - fan[0]) * a], list(zip(q, H)), [(0, 0), (1, 0)], paint, thick, na=k, nb=9, share=share); self.parts[-1]['bump'] = lambda p, u, v: (1 - np.abs(np.sin(v * n * PI)))**2 * .8
        return self

    def look(self, y, z, r, iris, pupil=.44, white=None, sink=.62, up=.15, slit=None):
        for sg in (1, -1): d = self.out(y, z, sg); eye(self, self.at(y, z, sg) - d * r * sink, r, d + [0, .06, 0], iris, pupil=pupil, white=white or iris, share=.035, slit=slit)
        return self

    def web(self, s0, s1, ang, height, sweep, paint, n=14, ribs=.8, thick=.004, out=None, mirror=False, share=.06, notch=0., curl=0., nb=8, sink=.12):
        """A fin with n rays. notch: how deep the skin between the rays is cut."""
        out = ang if out is None else out; na = min(2 * n + 1, 71); k = np.linspace(0, 1, na); H = curve(height, k) * (1 - notch * (np.arange(na) % 2)); W = curve(sweep, k)
        self.foil(lambda a: self.surf(s0 + (s1 - s0) * a, ang, sink), [math.sin(out), 0, math.cos(out)], list(zip(k, H)), list(zip(k, W)), paint, thick, na=na, nb=nb, share=share, mirror=mirror, curl=curl)
        for q in self.parts[-2 if mirror else -1:]: q['bump'] = lambda p, u, v, n=n: (1 - np.abs(np.sin(v * n * PI)))**2 * ribs + noise(p, 200) * .15
        return self

    def rear(self, span, length, paint, n=22, thick=.006, s=.985):
        self.tail(s, span, length, paint, thick=thick, share=.09); self.parts[-1]['bump'] = lambda p, u, v: (1 - np.abs(np.sin(v * n * PI)))**2 * .8; return self


def cod_fins(m, f, first, pect, tail, chin=None):
    """The three back fins and two belly fins of the cod family."""
    for s0, s1, h, back in first: m.web(s0, s1, 0 if back else PI, h, [(0, .02), (.3, .035), (1, .045)], f, n=17)
    m.paddle(*pect, (.12, -.38), [(0, .115), (.3, .135), (.7, .11), (1, .05)], f, n=15)
    m.web(.21, .23, 2.7, [(0, .05), (.5, .04), (1, .015)], [(0, .07), (1, .03)], f, n=5, mirror=True, share=.02); return m.rear(*tail, f)


@life('atlantic-cod')
def _():
    # Gadus morhua: a heavy head whose upper jaw hangs over the lower, one barbel on the chin, three back fins and two belly
    # fins, a pale line along the side that bends over the pectoral fin, and brown spots.
    line = [(-.5, .003), (-.2, .004), (-.02, .012), (.08, .036), (.16, .054), (.25, .056)]
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 10, 2); up = sstep(-.062, .02, z + (f - .5) * .05); c = mix(np.broadcast_to(hexc('#e9e6da'), p.shape), hexc('#a08a5e'), up); c = mix(c, hexc('#6d6244'), sstep(.03, .1, z + (f - .5) * .04) * .85)
        d = cells(p * np.array([1, .8, 1]), 58, 3) + (fbm(p, 60, 5) - .5) * .9; c = mix(c, hexc('#5a4326'), (1 - sstep(.2, .5, d)) * sstep(-.05, .0, z) * .72 * sstep(.07, .16, s)); return c * (.9 + .2 * fbm(p, 60, 7))[..., None]
    m = Fish([(0, -.002), (.008, .014), (.03, .03), (.08, .053), (.14, .076), (.22, .096), (.32, .107), (.42, .102), (.56, .08), (.7, .055), (.85, .033), (.95, .026), (1, .029)],
             [(0, -.012), (.006, -.022), (.02, -.034), (.05, -.05), (.12, -.071), (.22, -.093), (.33, -.1), (.46, -.087), (.6, -.06), (.75, -.037), (.88, -.024), (1, -.027)],
             [(0, .007), (.008, .021), (.03, .035), (.08, .052), (.16, .066), (.26, .071), (.36, .066), (.52, .049), (.7, .028), (.88, .012), (1, .007)], paint,
             mouth=[(.41, -.041), (.43, -.036), (.46, -.029), (.485, -.024), (.51, -.022)], gill=[(-.07, .29), (-.045, .262), (-.01, .247), (.025, .257), (.05, .285)], line=line, colours=('#3a2c22', None, '#efe9d6'))
    f = rays('#8f7d55', '#6d5d3f', 17, clear=.12)
    cod_fins(m, f, [(.29, .42, [(0, .03), (.22, .088), (.5, .068), (1, .012)], 1), (.45, .65, [(0, .03), (.15, .068), (.5, .05), (1, .012)], 1), (.68, .84, [(0, .025), (.2, .052), (.6, .04), (1, .012)], 1), (.48, .66, [(0, .02), (.25, .056), (.6, .045), (1, .012)], 0), (.68, .83, [(0, .02), (.25, .046), (.6, .036), (1, .01)], 0)], (.233, .012, -.03), (.095, [(0, .1), (.15, .115), (.5, .098), (.85, .115), (1, .1)]))
    m.tube([(0, .452, -.044), (0, .45, -.066), (0, .438, -.088)], [(0, .0042), (1, .001)], plain('#cbb98d'), nu=7, nv=10, share=.01); m.look(.408, .021, .0185, '#b7a06a', pupil=.5); return m.build('atlantic-cod', bump_strength=.7, rough=.36)


@life('pollack')
def _():
    # Pollachius pollachius: slimmer than the cod, with a lower jaw that sticks out, no barbel, large eyes, a dark line that
    # drops sharply behind the gills, a dark back and brassy sides.
    line = [(-.5, .004), (-.15, .003), (.04, .006), (.1, .02), (.15, .043), (.2, .05), (.27, .05)]
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 9, 2); c = mix(np.broadcast_to(hexc('#dcdcc9'), p.shape), hexc('#a9ab7c'), sstep(-.06, .0, z + (f - .5) * .03)); c = mix(c, hexc('#4b4a30'), sstep(.012, .05, z + (f - .5) * .025 - .02 * sstep(-.1, -.4, p[..., 1])) * .95)
        net = np.abs(fbm(p * np.array([1, .55, 1.3]), 34, 5) - .5); c = mix(c, hexc('#96702f'), (1 - sstep(.012, .05, net)) * sstep(-.055, -.02, z) * (1 - sstep(.02, .05, z)) * sstep(.2, .3, s) * .65); return c * (.9 + .2 * fbm(p, 70, 7))[..., None]
    m = Fish([(0, -.006), (.008, .002), (.03, .013), (.08, .034), (.15, .058), (.24, .078), (.34, .086), (.45, .08), (.6, .06), (.75, .04), (.88, .026), (1, .027)],
             [(0, -.012), (.004, -.022), (.02, -.032), (.06, -.046), (.14, -.066), (.24, -.082), (.36, -.086), (.5, -.071), (.65, -.049), (.8, -.03), (.9, -.022), (1, -.026)],
             [(0, .006), (.008, .015), (.03, .025), (.08, .038), (.16, .051), (.28, .056), (.42, .049), (.6, .033), (.8, .016), (1, .006)], paint,
             mouth=[(.408, -.034), (.43, -.025), (.46, -.014), (.485, -.005), (.51, .001)], gill=[(-.06, .29), (-.04, .262), (-.005, .246), (.025, .256), (.045, .285)], line=line, colours=('#2a231a', None, '#4d4426'), scales=70)
    f = rays('#7d6c3c', '#544626', 17, clear=.1)
    cod_fins(m, f, [(.32, .42, [(0, .03), (.25, .078), (.55, .055), (1, .012)], 1), (.45, .64, [(0, .025), (.18, .066), (.5, .045), (1, .012)], 1), (.67, .84, [(0, .02), (.2, .05), (.6, .036), (1, .012)], 1), (.36, .62, [(0, .02), (.25, .062), (.6, .042), (1, .012)], 0), (.67, .83, [(0, .02), (.25, .046), (.6, .034), (1, .01)], 0)], (.235, .008, -.026), (.1, [(0, .135), (.12, .13), (.5, .085), (.88, .13), (1, .135)]))
    m.look(.402, .014, .021, '#c9b35a', pupil=.52); return m.build('pollack', bump_strength=.6, rough=.28)


@life('ballan-wrasse')
def _():
    # Labrus bergylta: a deep, heavy body, a small mouth with thick lips, one long back fin with spines in front, and a pale
    # spot in every scale.
    def lattice(p):  # a pale, uneven spot in the middle of each large scale
        i = (.5 - p[..., 1]) * 40 + (fbm(p, 16, 4) - .5) * 1.4; j = (p[..., 2] + .006 * np.sin(p[..., 1] * 9)) * 48 + .5 * (np.floor(i) % 2) + (fbm(p, 14, 9) - .5) * 1.4; return np.hypot((i % 1 - .5) * 1.05, (j % 1 - .5) * .85) + (fbm(p, 75, 8) - .5) * .75
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 6, 2); c = mix(np.broadcast_to(hexc('#8a4a2a'), p.shape), hexc('#5e5a34'), sstep(.4, .62, f)); c = mix(c, hexc('#4a2f20'), sstep(.02, .13, z) * .55); c = mix(c, hexc('#b88a55'), sstep(-.05, -.13, z) * .7)
        body = sstep(.19, .25, s); c = mix(c, hexc('#e6e0c8'), (1 - sstep(.16, .36, lattice(p))) * body * (.88 - .35 * sstep(.05, .14, z))); worm = cells(p, 60, 3) + (fbm(p, 60, 5) - .5) * .8; c = mix(c, hexc('#dfd3ae'), (1 - sstep(.18, .4, worm)) * (1 - body) * sstep(.02, .06, s) * .85); return c * (.86 + .28 * fbm(p, 60, 7))[..., None]
    def dents(x, y, z, s, a):  # thick, folded lips
        m = curve([(.44, -.02), (.51, -.012)], y); return .008 * np.exp(-(((np.abs(z - m) - .007) / .006)**2)) * sstep(.445, .465, y)
    m = Fish([(0, .002), (.008, .014), (.03, .026), (.08, .055), (.15, .09), (.24, .122), (.35, .138), (.5, .132), (.65, .11), (.8, .078), (.9, .06), (1, .056)],
             [(0, -.024), (.008, -.034), (.03, -.046), (.08, -.072), (.16, -.105), (.27, -.132), (.4, -.138), (.55, -.124), (.7, -.095), (.85, -.062), (1, -.052)],
             [(0, .01), (.008, .019), (.03, .028), (.08, .042), (.16, .058), (.28, .068), (.42, .068), (.6, .054), (.8, .03), (1, .014)], paint,
             mouth=[(.44, -.022), (.46, -.016), (.485, -.012), (.51, -.011)], gill=[(-.1, .3), (-.07, .268), (-.02, .245), (.03, .25), (.075, .285)], line=[(-.5, .006), (-.34, .012), (-.26, .05), (-.05, .078), (.12, .088), (.24, .08)], dents=dents, scales=0, relief=lambda p, u, s: (1 - np.minimum(lattice(p), .6)) * .5 * sstep(.2, .28, s) + noise(p, 150) * .15, colours=('#2a140d', None, '#3a2a1c'))
    f = rays('#8d4f2b', '#c9632a', 15, spots=('#dfd8bd', 60, .32))
    m.web(.25, .64, 0, [(0, .035), (.1, .05), (1, .052)], [(0, .012), (1, .025)], f, n=19, notch=.24); m.web(.63, .87, 0, [(0, .05), (.4, .078), (.8, .07), (1, .02)], [(0, .02), (1, .06)], f, n=11)
    m.web(.6, .85, PI, [(0, .035), (.4, .068), (.8, .062), (1, .02)], [(0, .02), (1, .055)], f, n=11); m.paddle(.232, .008, -.05, (.42, -.55), [(0, .11), (.35, .14), (.7, .128), (1, .08)], rays('#7a452a', '#b06a3c', 14, clear=.12), n=14)
    m.web(.3, .33, 2.75, [(0, .07), (.4, .08), (1, .03)], [(0, .085), (1, .05)], f, n=6, mirror=True, share=.03); m.rear(.09, [(0, .11), (.15, .14), (.5, .152), (.85, .14), (1, .11)], f, n=13); m.look(.372, .042, .0165, '#c8862c', pupil=.4); return m.build('ballan-wrasse', bump_strength=.8, rough=.42)


@life('atlantic-wolffish')
def _():
    # Anarhichas lupus: a huge blunt head with strong teeth that show, one fin along the whole back, broad round pectoral
    # fins, no pelvic fins, and dark bars on slate-blue skin.
    bars = np.linspace(.26, .88, 11)
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 8, 2); c = mix(np.broadcast_to(hexc('#8d979c'), p.shape), hexc('#66727a'), sstep(-.03, .07, z + (f - .5) * .06)); c = mix(c, hexc('#b9bdb9'), sstep(-.05, -.09, z) * .6); q = s + (fbm(p, 14, 6) - .5) * .035 + z * .06
        b = np.zeros(s.shape)
        for i, k in enumerate(bars): b = np.maximum(b, (1 - sstep(.006, .014, np.abs(q - k))) * sstep(-.075 + .02 * (i % 2), -.02, z))
        c = mix(c, hexc('#2f383e'), b * .82); wr = np.abs(fbm(p * np.array([1, 1.5, 1]), 24, 9) - .5); c = c * (1 - .1 * (1 - sstep(.0, .09, wr)) * (1 - sstep(.2, .3, s)))[..., None]; return c * (.86 + .28 * fbm(p, 55, 7))[..., None]
    def dents(x, y, z, s, a): m = curve([(.4, -.043), (.45, -.025), (.51, -.013)], y); return .007 * np.exp(-(((np.abs(z - m) - .011) / .008)**2)) * sstep(.4, .43, y) + .004 * (fbm(np.stack([x, y, z], -1), 26, 4) - .5) * (1 - sstep(.18, .28, s)) + .007 * np.exp(-(((y - .385) / .035)**2 + ((z + .02) / .03)**2))
    mouth = [(.395, -.047), (.42, -.038), (.45, -.026), (.48, -.017), (.51, -.013)]
    m = Fish([(0, .012), (.005, .026), (.02, .044), (.05, .062), (.1, .078), (.16, .086), (.25, .088), (.4, .08), (.6, .06), (.8, .038), (.95, .021), (1, .017)],
             [(0, -.034), (.005, -.046), (.02, -.06), (.06, -.075), (.12, -.086), (.2, -.092), (.32, -.092), (.45, -.075), (.6, -.054), (.8, -.034), (.95, -.02), (1, -.016)],
             [(0, .024), (.005, .036), (.02, .05), (.05, .062), (.1, .07), (.17, .071), (.28, .062), (.45, .045), (.65, .028), (.85, .014), (1, .006)], paint, mouth=mouth, lip=.0056, dents=dents, gill=[(-.085, .335), (-.055, .29), (-.02, .275), (.02, .29)], scales=0, relief=lambda p, u, s: fbm(p * np.array([1, 1.4, 1]), 30, 3) * .9, colours=('#1b1414', None, '#000000'))
    f = rays('#6a757c', '#444e55', 20, dark=.5); m.web(.16, .955, 0, [(0, .02), (.08, .05), (.5, .056), (.9, .038), (1, .02)], [(0, .015), (1, .03)], f, n=34, notch=.05, thick=.005, share=.12); m.web(.48, .955, PI, [(0, .02), (.15, .034), (.85, .03), (1, .018)], [(0, .015), (1, .03)], f, n=24, share=.07)
    m.paddle(.275, -.028, -.082, (.5, -.75), [(0, .1), (.3, .135), (.7, .135), (1, .09)], f, n=18, off=.62, thick=.006, share=.07); m.rear(.036, [(0, .04), (.25, .062), (.5, .068), (.75, .062), (1, .04)], f, n=11)
    g = np.random.default_rng(3); ivory = plain('#e6dcc0', '#b59f74', 60)
    for sg in (1, -1):
        for i, y in enumerate([.496, .488, .477, .464, .45]):  # strong, uneven teeth
            z = float(curve(mouth, np.array([y]))[0]); c = m.at(y, z, sg, .0035); long = [.013, .015, .011, .008, .007][i]
            m.tube([c + [0, 0, .0045], c + [sg * .001, .001, .0045 - long * .55], c + [0, -.001, .0045 - long]], [(0, .0032), (.6, .0025), (1, .0007)], ivory, nu=7, nv=8, share=.006); m.tube([c + [0, -.006, -.0055], c + [sg * .0012, -.004, -.0055 + long * .55], c + [0, -.004, -.0055 + long]], [(0, .003), (.6, .0024), (1, .0007)], ivory, nu=7, nv=8, share=.006)
    m.look(.412, .04, .0115, '#8a8f86', pupil=.45); return m.build('atlantic-wolffish', bump_strength=.9, rough=.45)


@life('lumpsucker')
def _():
    # Cyclopterus lumpus: a deep, lumpy body with a tall ridge in place of the first back fin, three rows of bony bumps on
    # each side, thousands of small warts, and a sucker under its throat.
    top = [(0, .0), (.01, .03), (.04, .058), (.1, .112), (.18, .187), (.27, .25), (.36, .273), (.46, .256), (.56, .2), (.66, .134), (.78, .08), (.9, .052), (1, .05)]
    bot = [(0, -.035), (.01, -.055), (.05, -.088), (.12, -.126), (.25, -.164), (.42, -.176), (.56, -.15), (.7, -.094), (.84, -.055), (1, -.046)]
    wide = [(0, .03), (.01, .048), (.05, .078), (.12, .108), (.25, .135), (.42, .132), (.56, .1), (.7, .06), (.85, .032), (1, .018)]
    rows = [(.28, .88, .025, .105, 11), (.385, .76, -.04, -.012, 8), (.37, .66, -.14, -.115, 7)]; lumps = [np.array([.5 - s, z0 + (z1 - z0) * math.sin((s - s0) / (s1 - s0) * PI)]) for s0, s1, z0, z1, n in rows for s in np.linspace(s0, s1, n)]
    def near(p):
        d = np.full(p.shape[:-1], 9.)
        for c in lumps: d = np.minimum(d, np.hypot((p[..., 1] - c[0]) * .8, p[..., 2] - c[1]))
        return np.where(np.abs(p[..., 0]) > .01, d, 9.)
    warts = lambda p: 1 - np.minimum(cells(p, 105, 3), .6) / .6
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 6, 2); c = mix(np.broadcast_to(hexc('#b4bcb8'), p.shape), hexc('#4d5b60'), sstep(-.1, .02, z + (f - .5) * .09)); c = mix(c, hexc('#24313a'), sstep(.05, .17, z + (f - .5) * .06) * .85)
        c = mix(c, hexc('#1d262c'), sstep(.55, .85, warts(p)) * .55 * sstep(-.09, 0, z)); c = mix(c, hexc('#c9d2cc'), (1 - sstep(.004, .012, near(p))) * .45); return c * (.86 + .28 * fbm(p, 50, 7))[..., None]
    def dents(x, y, z, s, a):
        p = np.stack([x, y, z], -1); crest = sstep(.12, .16, z) * .0; return .023 * np.exp(-(near(p) / .0125)**2) + crest + .0035 * (fbm(p, 30, 4) - .5)
    m = Fish(top, bot, wide, paint, mouth=[(.446, -.03), (.465, -.024), (.485, -.018), (.51, -.016)], lip=.0036, dents=dents, gill=[(-.09, .29), (-.05, .255), (.0, .245), (.04, .265)], scales=0, relief=lambda p, u, s: warts(p) * .5 + fbm(p, 60, 3) * .3, nu=150, nv=220, colours=('#12181c', None, '#000000'))
    # The ridge is thin at its top, with a row of bumps along it.
    P = m.parts[0]['P']; high = sstep(.07, .2, P[..., 2]) * sstep(.12, .2, .5 - P[..., 1]) * (1 - sstep(.58, .7, .5 - P[..., 1])); P[..., 0] *= 1 - .74 * high; P[..., 2] += high * .012 * np.abs(np.sin((.5 - P[..., 1]) * 62)) * (P[..., 2] > .15)
    f = rays('#5b7078', '#9fb0b2', 11, dark=.5, clear=.25); m.web(.68, .86, 0, [(0, .05), (.3, .085), (.75, .08), (1, .03)], [(0, .02), (1, .07)], f, n=10, thick=.007, notch=.06); m.web(.68, .85, PI, [(0, .04), (.3, .075), (.75, .07), (1, .025)], [(0, .02), (1, .07)], f, n=10, thick=.007, notch=.06)
    m.paddle(.245, .0, -.085, (.45, -.5), [(0, .1), (.35, .125), (.7, .125), (1, .085)], f, n=17, off=.5, thick=.006, share=.07); m.rear(.085, [(0, .13), (.2, .148), (.5, .152), (.8, .148), (1, .13)], f, n=11, thick=.009)
    # The sucker: a ring of flesh with twelve folds.
    q = np.linspace(0, 2 * PI, 49); k = np.linspace(0, 1, 12); r = .066 * k; h = -.012 * np.exp(-((k - .82) / .16)**2) - .002 * np.abs(np.sin(q[:, None] * 6)) * (k > .3); c = m.surf(.29, PI)
    m.add(np.stack([np.cos(q)[:, None] * r, c[1] + np.sin(q)[:, None] * r, c[2] - .001 + h + .012 * (1 - k)**2 + .02 * (np.cos(q)[:, None] * k)**2], -1), lambda p, u, v: mix(np.broadcast_to(hexc('#d5cdbf'), p.shape), hexc('#8d8b86'), .5 * (1 - sstep(.1, .5, np.abs(np.sin(u * 12 * PI))))), .05)
    m.look(.418, .035, .0165, '#b08d4a', pupil=.45); return m.build('lumpsucker', bump_strength=1.1, rough=.5)


@life('john-dory')
def _():
    # Zeus faber: as thin as a plate, with a mouth that opens upwards, ten long spines with streamers, long pelvic fins, and a
    # dark spot with a pale ring in the middle of each side.
    top = [(0, .0), (.02, .02), (.07, .055), (.14, .12), (.22, .185), (.32, .23), (.44, .248), (.58, .23), (.72, .172), (.83, .095), (.92, .04), (.96, .026), (1, .026)]
    bot = [(0, -.02), (.01, -.05), (.05, -.085), (.12, -.142), (.22, -.198), (.34, -.236), (.48, -.246), (.62, -.218), (.75, -.155), (.85, -.082), (.92, -.036), (.96, -.024), (1, -.024)]
    spot = (.01, .012)
    def paint(p, s, a):
        y, z = p[..., 1], p[..., 2]; f = fbm(p, 6, 2); c = mix(np.broadcast_to(hexc('#9a8350'), p.shape), hexc('#6d5a35'), sstep(-.05, .2, z + (f - .5) * .1)); c = mix(c, hexc('#c7bd96'), sstep(-.08, -.2, z) * .5)
        w = np.sin((z + .035 * np.sin(y * 13 + 1) + .02 * fbm(p, 12, 5)) * 105 + 9 * fbm(p, 7, 6) + 3 * fbm(p, 20, 8)); c = mix(c, hexc('#dcd2a8'), sstep(.1, .9, w) * .38 * sstep(.1, .22, s)); d = np.hypot(y - spot[0], z - spot[1]); c = mix(c, hexc('#e3dbb4'), (1 - sstep(.046, .052, d)) * .95); c = mix(c, hexc('#29251f'), (1 - sstep(.034, .041, d)) * .95); return c * (.88 + .24 * fbm(p, 55, 7))[..., None]
    mouth = [(.415, -.075), (.43, -.055), (.455, -.032), (.48, -.012), (.51, .004)]
    def dents(x, y, z, s, a): return .006 * np.exp(-((z - curve(mouth, y) + .02) / .012)**2) * sstep(.4, .43, y) - .004 * np.exp(-((z - curve(mouth, y) + .05) / .008)**2) * sstep(.38, .42, y)
    m = Fish(top, bot, [(0, .006), (.02, .016), (.07, .028), (.15, .04), (.28, .047), (.45, .043), (.65, .03), (.85, .014), (1, .007)], paint, mouth=mouth, lip=.004, dents=dents, gill=[(-.14, .3), (-.09, .262), (-.03, .235), (.03, .235), (.075, .26)], line=[(-.5, .001), (-.36, .012), (-.2, .07), (0, .125), (.15, .135), (.24, .115)], scales=0, relief=lambda p, u, s: noise(p, 170) * .35 + fbm(p, 24, 3) * .3, colours=('#2b2015', None, '#5a4a2c'), nv=190)
    f = rays('#8d7a4c', '#c4b88b', 12, dark=.5, clear=.2, back='#8f8f70'); m.web(.27, .56, 0, [(0, .07), (.25, .115), (1, .045)], [(0, .03), (1, .06)], f, n=9, notch=.32, thick=.005); m.web(.58, .87, 0, [(0, .035), (.4, .062), (.8, .06), (1, .02)], [(0, .02), (1, .06)], rays('#a3966c', '#c9c2a0', 22, dark=.45, clear=.45), n=22); m.web(.62, .87, PI, [(0, .035), (.4, .06), (.8, .056), (1, .02)], [(0, .02), (1, .06)], rays('#a3966c', '#c9c2a0', 20, dark=.45, clear=.45), n=20)
    m.web(.5, .6, PI, [(0, .06), (.5, .045), (1, .02)], [(0, .03), (1, .04)], f, n=4, notch=.3, share=.03)
    bone = lambda p, a, b: mix(np.broadcast_to(hexc('#9b8a5a'), p.shape), hexc('#ece4c4'), sstep(.3, .9, a))
    for i in range(9):  # the streamers
        s = .272 + .032 * i; c = m.surf(s, 0, .1); long = [.13, .22, .3, .33, .31, .27, .22, .17, .12][i]; m.tube([c, c + [0, -.03 - .01 * i, long * .45], c + [0, -.09 - .018 * i, long * .8], c + [0, -.17 - .026 * i, long * 1.02]], [(0, .0062), (.35, .0036), (1, .0009)], bone, nu=6, nv=16, share=.012)
    for i in range(16):  # small hooked plates along the edge of the back and the belly
        s = .59 + .27 * i / 15
        for a in (0, PI): c = m.surf(s, a, .02); m.tube([c, c + [0, -.008, .009 if a == 0 else -.009]], [(0, .0042), (1, .0008)], plain('#b5a878'), nu=6, nv=5, share=.004)
    m.web(.285, .32, 2.95, [(0, .2), (.35, .23), (.7, .18), (1, .1)], [(0, .1), (.5, .12), (1, .06)], rays('#6f5e38', '#4d4128', 7, dark=.55), n=7, mirror=True, notch=.12, thick=.006, share=.06); m.paddle(.222, -.03, -.062, (.4, -.5), [(0, .06), (.5, .075), (1, .05)], f, n=11, share=.03)
    m.rear(.085, [(0, .16), (.2, .178), (.5, .185), (.8, .178), (1, .16)], rays('#a3966c', '#d9d2b0', 13, dark=.55, clear=.4), n=13); m.look(.352, .078, .0215, '#cdb867', pupil=.48); return m.build('john-dory', bump_strength=.6, rough=.32)


@life('conger-eel')
def _():
    # Conger conger: a thick, smooth eel with a broad snout, a wide mouth with fleshy lips, large oval eyes, and one fin with a
    # black edge round the whole tail.
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p * np.array([1, .3, 1]), 14, 2); c = mix(np.broadcast_to(hexc('#d2cdbf'), p.shape), hexc('#6b7178'), sstep(-.034, -.004, z + (f - .5) * .012)); c = mix(c, hexc('#3c4148'), sstep(-.002, .03, z + (f - .5) * .014) * .9); c = mix(c, hexc('#8b8f93'), (1 - sstep(.0, .035, s)) * .35)
        for q in np.linspace(.03, .9, 58): c = mix(c, hexc('#d9d6cb'), (1 - sstep(.0006, .0014, np.hypot(p[..., 1] - (.5 - q), (z - .004)))) * .7)  # the pores of the lateral line
        return c * (.9 + .2 * fbm(p, 60, 7))[..., None]
    mouth = [(.436, -.0125), (.455, -.0095), (.475, -.0065), (.49, -.0055), (.51, -.005)]
    def dents(x, y, z, s, a): return .0032 * np.exp(-(((np.abs(z - curve(mouth, y)) - .0042) / .003)**2)) * sstep(.432, .445, y)
    m = Fish([(0, .002), (.003, .009), (.012, .0155), (.03, .0215), (.06, .029), (.1, .0355), (.16, .039), (.3, .041), (.45, .037), (.6, .03), (.75, .021), (.9, .011), (1, .004)],
             [(0, -.01), (.003, -.015), (.012, -.019), (.03, -.024), (.07, -.032), (.12, -.039), (.2, -.042), (.35, -.042), (.5, -.035), (.65, -.026), (.8, -.017), (.92, -.009), (1, -.004)],
             [(0, .009), (.003, .014), (.012, .019), (.03, .0235), (.06, .028), (.1, .033), (.18, .036), (.35, .035), (.5, .029), (.7, .018), (.88, .008), (1, .0025)], paint, mouth=mouth, lip=.0016, dents=dents, scales=0, relief=lambda p, u, s: fbm(p, 40, 3) * .5, nu=72, nv=260, colours=('#141518', None, '#000000'))
    f = lambda p, a, b: mix(tone(p, '#5d636a', .2, 60), hexc('#101114'), sstep(.62, .8, b)); m.web(.19, .985, 0, [(0, .008), (.06, .022), (.7, .02), (.95, .012), (1, .007)], [(0, .008), (1, .02)], f, n=35, thick=.004, share=.12); m.web(.36, .985, PI, [(0, .007), (.07, .018), (.7, .017), (.95, .011), (1, .007)], [(0, .008), (1, .02)], f, n=35, thick=.004, share=.1)
    m.rear(.011, [(0, .018), (.5, .034), (1, .018)], f, n=5, s=.985); m.paddle(.36, .004, -.02, (.3, -.45), [(0, .045), (.4, .058), (1, .032)], rays('#5b6067', '#24262a', 12), n=13, share=.04)
    for sg in (1, -1):
        c = m.at(.492, .0055, sg); m.tube([c - [sg * .002, 0, 0], c + [sg * .0035, .004, .001]], [(0, .0022), (1, .0016)], plain('#7d8186'), nu=8, nv=6, share=.008)  # a short tube for its nostril
        for i in range(1): k = m.at(.375, -.014, sg); m.ball(k, (.0014, .0032, .012), plain('#1a1b1e'), share=.012, nu=10, nv=8)  # the gill opening
    m.look(.449, .0085, .0092, '#8b999e', pupil=.48); return m.build('conger-eel', bump_strength=.5, rough=.25)


# --- sharks and the skate -----------------------------------------------------------------------------------
def slits(p, ys, z0, z1, w=.0014, lean=.12):
    """Five gill slits."""
    out = np.zeros(p.shape[:-1]); z = p[..., 2]
    for i, y in enumerate(ys): out = np.maximum(out, (1 - sstep(w * .4, w, np.abs(p[..., 1] - y - lean * (z - z0)))) * sstep(z0, z0 + .004, z) * (1 - sstep(z1 - .004, z1, z)))
    return out


def jaw(p, y0, half, deep, w=.0026):
    """The curved mouth on the underside of a shark: y0 is its front, half its width, and deep how far back its corners are."""
    x = np.abs(p[..., 0]); return (1 - sstep(w * .4, w, np.abs(p[..., 1] - (y0 - deep * (x / half)**2)))) * (1 - sstep(half * .95, half * 1.05, x))


@life('small-spotted-catshark')
def _():
    # Scyliorhinus canicula: a slim shark with a blunt head, cat-like eyes, both back fins far behind the middle, a long low
    # tail, and small dark spots all over its sandy back.
    ys = [.316, .305, .294, .283, .273]
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 8, 2); c = mix(np.broadcast_to(hexc('#ece4d3'), p.shape), hexc('#b08f63'), sstep(-.03, -.008, z + (f - .5) * .015)); up = sstep(-.022, -.006, z)
        for y0 in np.linspace(.3, -.4, 8): c = mix(c, hexc('#8a6a45'), np.exp(-((p[..., 1] - y0 + (f - .5) * .04) / .018)**2) * up * .45)  # faint saddles
        e = (fbm(p, 90, 9) - .5) * .3; c = mix(c, hexc('#4b3120'), (1 - sstep(.2, .34, cells(p, 74, 3) + e)) * up * .92); c = mix(c, hexc('#5d4029'), (1 - sstep(.14, .24, cells(p, 95, 8) + e)) * up * .7); c = mix(c, hexc('#e6d6b3'), (1 - sstep(.12, .2, cells(p, 48, 17))) * up * .4)
        c = mix(c, hexc('#3b2a20'), slits(p, ys, -.026, -.003)); c = mix(c, hexc('#4a2f28'), jaw(p, .456, .026, .022) * (z < 0)); return c * (.9 + .2 * fbm(p, 60, 7))[..., None]
    m = Fish([(0, .0), (.003, .006), (.012, .0125), (.03, .02), (.07, .03), (.13, .038), (.22, .043), (.35, .042), (.5, .035), (.65, .027), (.8, .019), (.92, .012), (1, .009)],
             [(0, -.006), (.003, -.011), (.012, -.0165), (.03, -.021), (.08, -.028), (.16, -.036), (.28, -.042), (.42, -.04), (.55, -.031), (.7, -.021), (.85, -.012), (1, -.007)],
             [(0, .008), (.003, .015), (.012, .0245), (.03, .035), (.07, .045), (.13, .048), (.22, .046), (.36, .041), (.52, .03), (.7, .018), (.85, .01), (1, .005)], paint, scales=0, dents=lambda x, y, z, s, a: -.0016 * slits(np.stack([x, y, z], -1), ys, -.026, -.003, .004) - .002 * jaw(np.stack([x, y, z], -1), .456, .026, .022, .005) * (z < 0), relief=lambda p, u, s: noise(p, 300) * .4 + cells(p, 150) * .3 - slits(p, ys, -.026, -.003) * .8 - jaw(p, .456, .026, .022) * (p[..., 2] < 0), nv=190)
    fin = lambda p, a, b: mix(tone(p, '#a98a61', .16, 40), hexc('#4b3120'), (1 - sstep(.2, .34, cells(p, 58, 3))) * .85) * (1 + .18 * sstep(.8, 1, b))[..., None]
    pale = lambda p, a, b: mix(fin(p, a, b), hexc('#e9e0cd'), (p[..., 2] < -.045) * .0)
    m.web(.245, .325, 2.05, [(0, .1), (.25, .115), (.7, .07), (1, .03)], [(0, .075), (.4, .085), (1, .05)], pale, ribs=0, n=9, thick=.007, mirror=True, out=1.95, share=.09)
    m.web(.455, .545, 2.55, [(0, .03), (.35, .045), (1, .012)], [(0, .03), (1, .06)], pale, ribs=0, n=7, thick=.006, mirror=True, out=2.35, share=.05)
    m.web(.545, .625, 0, [(0, .012), (.45, .052), (.75, .05), (1, .02)], [(0, .03), (.6, .045), (1, .05)], fin, ribs=0, n=7, thick=.005); m.web(.715, .775, 0, [(0, .01), (.45, .034), (.75, .033), (1, .014)], [(0, .025), (.6, .036), (1, .038)], fin, ribs=0, n=6, thick=.004); m.web(.63, .735, PI, [(0, .012), (.45, .03), (1, .012)], [(0, .02), (1, .04)], fin, ribs=0, n=6, thick=.004)
    # The tail hardly turns upwards. Its lower lobe is long, with a notch before the tip.
    m.web(.8, .995, 0, [(0, .003), (.5, .012), (1, .009)], [(0, .01), (1, .03)], fin, ribs=0, n=7, thick=.003, share=.04); m.web(.8, .93, PI, [(0, .01), (.3, .04), (.7, .034), (1, .012)], [(0, .015), (1, .03)], fin, ribs=0, n=7, thick=.003, share=.05); m.web(.935, .998, PI, [(0, .01), (.5, .026), (1, .02)], [(0, .02), (1, .035)], fin, ribs=0, n=5, thick=.003, share=.03); m.tail(.985, .02, [(0, .034), (.5, .05), (1, .034)], fin, thick=.004, share=.03)
    for sg in (1, -1): m.ball(m.at(.398, .0065, sg, .0005), (.0016, .0042, .0028), plain('#2a1d16'), share=.01, nu=10, nv=8); m.ball((sg * .013, .468, float(curve(m.bot, np.array([.032]))[0]) + .001), (.0075, .006, .002), plain('#a98a61', '#7d6240', 80), share=.012, nu=14, nv=8)  # the spiracle, and a flap of skin over each nostril
    m.look(.424, .0098, .0118, '#77724e', pupil=.8, slit=(1.05, .42), white='#33261b', sink=.72, up=.35); return m.build('small-spotted-catshark', bump_strength=.5, rough=.5)


@life('spurdog')
def _():
    # Squalus acanthias: a slim grey shark with a pointed snout, a sharp spine in front of each back fin, no anal fin, large
    # green eyes, and white spots along its sides.
    ys = [.292, .283, .274, .265, .256]; g = np.random.default_rng(8); spots = np.array([(g.uniform(-.3, .3), g.uniform(-.004, .03)) for _ in range(34)])
    def paint(p, s, a):
        z = p[..., 2]; f = fbm(p, 8, 2); c = mix(np.broadcast_to(hexc('#e8e7e1'), p.shape), hexc('#878c8d'), sstep(-.034, -.012, z + (f - .5) * .012)); c = mix(c, hexc('#565c60'), sstep(-.008, .03, z + (f - .5) * .01) * .85)
        d = np.full(z.shape, 9.)
        for y0, z0 in spots: d = np.minimum(d, np.hypot(p[..., 1] - y0, z - z0))
        c = mix(c, hexc('#f4f4ee'), (1 - sstep(.0022, .0042, d)) * .92); c = mix(c, hexc('#33383b'), slits(p, ys, -.026, -.006)); return mix(c, hexc('#54464a'), jaw(p, .408, .025, .008) * (z < 0)) * (.92 + .16 * fbm(p, 60, 7))[..., None]
    m = Fish([(0, -.003), (.006, .003), (.03, .0095), (.07, .02), (.13, .032), (.22, .043), (.33, .048), (.48, .042), (.62, .032), (.78, .021), (.92, .0145), (1, .012)],
             [(0, -.007), (.006, -.0125), (.03, -.0175), (.08, -.0245), (.16, -.034), (.28, -.044), (.4, -.046), (.54, -.036), (.68, -.023), (.82, -.013), (1, -.007)],
             [(0, .005), (.006, .0115), (.03, .0225), (.07, .034), (.13, .044), (.22, .049), (.34, .048), (.5, .036), (.68, .021), (.85, .013), (1, .007)], paint, scales=0, dents=lambda x, y, z, s, a: -.0016 * slits(np.stack([x, y, z], -1), ys, -.026, -.006, .004) - .002 * jaw(np.stack([x, y, z], -1), .408, .025, .008, .005) * (z < 0), relief=lambda p, u, s: noise(p, 300) * .35 + fbm(p, 40, 3) * .2 - slits(p, ys, -.026, -.006) * .8 - jaw(p, .408, .025, .008) * (p[..., 2] < 0), nv=190)
    fin = lambda p, a, b: mix(tone(p, '#6a7073', .12, 40), hexc('#d8dad6'), sstep(.86, .97, b) * .55)
    m.web(.25, .345, 2.1, [(0, .115), (.2, .13), (.6, .08), (1, .03)], [(0, .11), (.4, .1), (1, .055)], fin, ribs=0, n=8, thick=.008, mirror=True, out=2.0, share=.09); m.web(.61, .68, 2.5, [(0, .03), (.35, .04), (1, .012)], [(0, .03), (1, .06)], fin, ribs=0, n=6, thick=.006, mirror=True, out=2.2, share=.04)
    m.web(.355, .455, 0, [(0, .01), (.35, .06), (.5, .07), (.66, .05), (1, .012)], [(0, .04), (.5, .06), (1, .07)], fin, ribs=0, n=7, thick=.007); m.web(.735, .8, 0, [(0, .008), (.35, .04), (.5, .046), (.66, .032), (1, .01)], [(0, .03), (.5, .048), (1, .062)], fin, ribs=0, n=6, thick=.006)
    for s, h in ((.365, .036), (.742, .034)): c = m.surf(s, 0, .15); m.tube([c, c + [0, -.013, h * .6], c + [0, -.029, h]], [(0, .0042), (.5, .003), (1, .0006)], plain('#d9d2c0', '#8d8778', 60), nu=8, nv=12, share=.015)
    # The upper lobe of the tail is the longer one, and has no notch.
    m.tail(.985, .1, [(0, .2), (.1, .198), (.3, .15), (.5, .098), (.66, .088), (.85, .1), (1, .095)], fin, thick=.007, share=.09)
    for sg in (1, -1): m.ball(m.at(.376, .013, sg, .0004), (.002, .005, .0034), plain('#23282a'), share=.01, nu=10, nv=8)
    m.look(.418, .0045, .0122, '#7f9c86', pupil=.38, sink=.7); return m.build('spurdog', bump_strength=.4, rough=.4)


@life('flapper-skate')
def _():
    # Dipturus intermedius: a very wide, thin body with a long pointed snout and hollow front edges, a row of thorns along
    # the tail, two small fins near its tip, spiracles behind the eyes, and the mouth, nostrils and gills underneath.
    m = Model(); nu, nv = 121, 150; u = np.linspace(0, 1, nv); s = .5 - .5 * np.cos(np.linspace(.03, PI - .02, nv)); Y = .5 - s * .6
    half = curve([(0, .004), (.05, .018), (.14, .042), (.25, .08), (.36, .15), (.47, .245), (.57, .335), (.64, .378), (.69, .374), (.76, .32), (.84, .23), (.92, .13), (.97, .06), (1, .02)], s)
    rise = curve([(0, .003), (.08, .01), (.2, .022), (.32, .036), (.45, .046), (.6, .044), (.8, .032), (1, .014)], s); t = np.linspace(0, 2 * PI, nu); X = np.sin(t)
    core = curve([(0, .3), (.3, .24), (.6, .19), (1, .5)], s); a = np.abs(X)[:, None]; hump = np.exp(-(a / core[None])**2) * .82 + .18 * (1 - a**2); up = (np.cos(t) > 0)[:, None]
    z = np.where(up, rise * hump, -rise * .3 * (1 - a**4)); z = z * np.minimum(1, np.abs(np.cos(t))[:, None] * 5) + .02 * np.maximum(a - .55, 0)**1.5 * half[None] / .3
    for e in (1, -1): z = z + np.where(up, .011 * np.exp(-(((X[:, None] * half - e * .034) / .014)**2 + ((Y - .3) / .021)**2)), 0)  # the raised eyes
    def under(p): x, y = np.abs(p[..., 0]), p[..., 1]; g = np.zeros(x.shape); \
        g = np.maximum(g, (1 - sstep(.0016, .0036, np.abs(y - (.292 - .55 * x**2 / .05)))) * (1 - sstep(.043, .047, x))); \
        g = np.maximum(g, (1 - sstep(.003, .007, np.hypot(x - .038, (y - .318) * .7)))); \
        return np.maximum.reduce([g] + [(1 - sstep(.0012, .003, np.abs(y - (.222 - .02 * i) - .25 * (x - .06)))) * (1 - sstep(.008, .011, np.abs(x - .066 + .003 * i))) for i in range(5)])
    def paint(p, uu, v):
        x, y = p[..., 0], p[..., 1]; top = np.cos(uu * 2 * PI) > 0; f = fbm(p, 6, 2); c = mix(np.broadcast_to(hexc('#6f6449'), p.shape), hexc('#4e4a38'), sstep(.4, .65, f)); c = mix(c, hexc('#8d7f5e'), np.exp(-(np.abs(x) / .05)**2) * .4)
        c = mix(c, hexc('#c9bb8c'), (1 - sstep(.16, .3, cells(p * np.array([1, 1, 0]), 34, 5) + (fbm(p, 40, 8) - .5) * .5)) * .42); c = mix(c, hexc('#2c2a22'), (1 - sstep(.1, .2, cells(p * np.array([1, 1, 0]), 30, 9))) * .6); snout = sstep(.33, .42, y) * (np.abs(x) > .008); c = mix(c, hexc('#a3967a'), snout * .45)
        for e in (1, -1): d = np.hypot(x - e * .105, (y - .115) * 1.1); c = mix(c, hexc('#d6c999'), (1 - sstep(.014, .03, d)) * .3); c = mix(c, hexc('#3a3527'), (1 - sstep(.006, .016, d)) * .55)
        for e in (1, -1): c = mix(c, hexc('#15140f'), 1 - sstep(.6, 1, np.hypot((x - e * .04) / .008, (y - .272) / .0075)))
        low = mix(tone(p, '#b9b4a8', .14, 12), hexc('#77736a'), sstep(.55, .8, fbm(p, 9, 6)) * .5); low = mix(low, hexc('#4b4844'), (1 - sstep(.12, .24, cells(p, 95, 3))) * .55); low = mix(low, hexc('#3d2e2b'), under(p)); return np.where(top[..., None], c, low) * (.88 + .24 * fbm(p, 60, 7))[..., None]
    fibre = lambda p, uu, v: np.where(np.cos(uu * 2 * PI) > 0, .12 * np.sin(np.arctan2(p[..., 1] - .1, np.abs(p[..., 0]) + .02) * 130) * sstep(.09, .2, np.abs(p[..., 0])), -under(p)) + fbm(p, 44, 3) * .5
    m.add(np.stack([X[:, None] * half, np.broadcast_to(Y, (nu, nv)), z], -1), paint, 1., fibre, True)
    hide = lambda p, a, b: mix(tone(p, '#5f573f', .2, 26), hexc('#a8a08c'), sstep(.0, -.012, p[..., 2])); fin = lambda p, a, b: mix(hide(p, a, b), hexc('#38342a'), sstep(.6, 1, b) * .6)
    m.tube([(0, .02, .012), (0, -.13, .006), (0, -.32, .003), (0, -.5, .002)], [(0, .042), (.2, .034), (.38, .021), (.72, .0135), (1, .0035)], hide, nu=20, nv=50, share=.12, flat=.7)
    for e in (1, -1):
        m.foil(lambda a, e=e: np.array([e * (.018 + .012 * (1 - a)), -.055 - .055 * a, .0]), [e, -.35, 0], [(0, .05), (.35, .062), (.6, .046), (1, .05)], [(0, .03), (.6, .035), (1, .055)], fin, .008, share=.05)  # the two-part pelvic fins
        for y in np.linspace(-.13, -.41, 13): m.tube([(e * .012, y, .008), (e * .0155, y + .002, .0105), (e * .0185, y + .005, .0105)], [(0, .0028), (1, .0005)], plain('#b0a583', '#857a5c', 70), nu=6, nv=5, share=.004)
        eye(m, np.array([e * .0345, .3, .0235]), .0092, (e, .15, .45), '#7d8250', pupil=.5, white='#2a2a20', share=.03)
    for y in np.linspace(-.09, -.4, 16): m.tube([(0, y, .012), (0, y - .004, .018), (0, y - .009, .0205)], [(0, .0042), (.5, .0026), (1, .0005)], plain('#b0a583', '#857a5c', 70), nu=7, nv=7, share=.005)
    for y in (-.405, -.455): m.foil(lambda a, y=y: np.array([0, y - .036 * a, .006]), [0, -.3, 1], [(0, .012), (.35, .034), (.7, .032), (1, .012)], [(0, .008), (1, .024)], fin, .004, share=.03)
    return m.build('flapper-skate', bump_strength=.7, rough=.42)


# --- animals with limbs -----------------------------------------------------------------------------------------
@life('eurasian-otter')
def _():
    # Lutra lutra: a long, low body with a flat, broad head, small round ears, eyes near the top of its head, thick whiskers,
    # short legs with webbed feet, and a tail as wide as the body at its root. The throat is pale.
    b = Body(); 
    path = [(0, .492, .012), (0, .45, .022), (0, .39, .022), (0, .3, .01), (0, .16, .006), (0, .0, .014), (0, -.1, .008)]; w, h = along(path, [(0, .013), (.04, .022), (.1, .033), (.17, .0415), (.25, .037), (.42, .045), (.62, .055), (.84, .058), (1, .034)], [(0, .012), (.04, .019), (.1, .0265), (.17, .032), (.25, .034), (.42, .043), (.62, .051), (.84, .055), (1, .03)])
    b.loft(path, w, h, tag='body', nv=130, nu=44)
    b.joint('tail', (0, -.1, .008), (1, 0, 0), amp=.16, phase=-.3); b.joint('tail2', (0, -.24, .002), (1, 0, 0), 'tail', amp=.22, phase=-1.1); b.joint('tail3', (0, -.37, 0), (1, 0, 0), 'tail2', amp=.26, phase=-1.9)
    b.loft([(0, -.02, .01), (0, -.12, .006), (0, -.25, .001), (0, -.4, .0), (0, -.505, .002)], [(0, .05), (.12, .047), (.3, .037), (.55, .023), (.8, .013), (1, .004)], [(0, .047), (.12, .044), (.3, .032), (.55, .0185), (.8, .0095), (1, .0035)], move=[(.12, .26, 'tail'), (.42, .54, 'tail2'), (.68, .8, 'tail3')], tag='tail', nv=90)
    for sg in (1, -1):
        s = f'{sg}'; b.ball((sg * .0125, .478, .006), (.0135, .018, .011), tag='muzzle'); b.ball((sg * .0335, .386, .0405), (.0085, .0045, .0085), tag='ear')
        # Front legs: shoulder, wrist. Under water they paddle, and on land they step.
        a = np.array([sg * .034, .245, -.006]); k, f, e = a + [sg * .016, -.026, -.036], a + [sg * .02, .0, -.076], a + [sg * .024, .038, -.088]
        b.joint('arm' + s, a, (1, 0, 0), amp=.4, phase=0 if sg > 0 else PI, bias=-.75, rest=0.); b.joint('hand' + s, f + [0, -.004, .004], (1, 0, 0), 'arm' + s, amp=.3, phase=-1.2 if sg > 0 else PI - 1.2, bias=-.5, rest=0.)
        b.loft([a + [-sg * .01, 0, .016], k, f, e], [(0, .022), (.35, .0165), (.62, .0125), (.8, .017), (1, .012)], [(0, .024), (.35, .017), (.62, .0115), (.8, .0085), (1, .005)], move=[(.1, .32, 'arm' + s), (.58, .72, 'hand' + s)], tag='leg', nv=70)
        # Back legs: hip, ankle. They are larger and push harder.
        h = np.array([sg * .036, -.055, .0]); k2, f2, e2 = h + [sg * .02, .03, -.034], h + [sg * .021, -.026, -.071], h + [sg * .026, .034, -.084]
        b.joint('hip' + s, h, (1, 0, 0), amp=.45, phase=PI if sg > 0 else 0, bias=-.8, rest=0.); b.joint('foot' + s, f2 + [0, 0, .004], (1, 0, 0), 'hip' + s, amp=.4, phase=PI - 1.2 if sg > 0 else -1.2, bias=-.7, rest=0.)
        b.loft([h + [-sg * .008, -.004, .014], k2, f2, e2], [(0, .028), (.3, .022), (.58, .0125), (.8, .021), (1, .015)], [(0, .032), (.3, .024), (.58, .0125), (.8, .0085), (1, .005)], move=[(.1, .3, 'hip' + s), (.56, .7, 'foot' + s)], tag='leg', nv=70)
        for tip, w, j, l in ((e, .0082, 'hand' + s, .02), (e2, .0098, 'foot' + s, .024)):
            for i in range(5):  # webbed toes with small claws
                x = (i - 2) * w; c = tip + [x * .85, -.012, .0]; o = tip + [x * 1.25, l * (1 - .1 * abs(i - 2)), -.003]; b.loft([c, (c + o) / 2 + [0, 0, .002], o], [(0, .0062), (.6, .0058), (1, .0045)], [(0, .0056), (.6, .005), (1, .0038)], move=[(-2, -1, j)], tag='leg', nu=12, nv=16)
                b.hard.tube([o + [0, .002, .001], o + [x * .05, .009, .0], o + [x * .08, .0135, -.004]], [(0, .0019), (1, .0004)], plain('#2b2119'), nu=6, nv=6, share=.004); moves(b.hard, 1, b.joints, j)
        eye(b.hard, (sg * .0228, .4405, .0335), .0066, (sg * .8, .45, .4), '#2a1a10', pupil=.6, white='#120d0a')
        g = np.random.default_rng(3)
        for i in range(13):  # whiskers
            c = np.array([sg * g.uniform(.016, .0245), g.uniform(.47, .487), g.uniform(-.002, .009)]); d = np.array([sg * 1., -.25 + .5 * g.random(), g.uniform(-.75, .1)]); d /= np.linalg.norm(d); l = g.uniform(.028, .05); b.hard.tube([c, c + d * l * .55, c + d * l + [0, -.008, -.007]], [(0, .00065), (1, .0002)], plain('#e8dfcb'), nu=4, nv=7, share=.003)
    b.ball((0, .4985, .0145), (.0088, .005, .0062), tag='nose')
    def paint(p, n):
        y, z = p[..., 1], p[..., 2]; f = fbm(p * np.array([1, .35, 1]), 22, 2); c = mix(np.broadcast_to(hexc('#5a4331'), p.shape), hexc('#7a5d43'), sstep(.35, .7, f)); throat = sstep(.12, .3, y) * sstep(.012, -.018, z + (f - .5) * .02 - .012 * sstep(.4, .47, y)) * (1 - sstep(.25, .1, y) * .5)
        c = mix(c, hexc('#cdbfa6'), np.clip(throat, 0, 1) * .9); c = mix(c, hexc('#a18a6b'), sstep(-.02, -.05, z) * (y < .16) * .5); d, _ = b.near(p, 'leg'); c = mix(c, hexc('#4a3728'), (1 - sstep(1.1, 1.7, d)) * .7)
        c = c * (.8 + .4 * noise(p * np.array([1, .16, 1]), 430, 5))[..., None]; m = np.abs(z - curve([(.45, .003), (.48, .0065), (.51, .007)], y)); c = mix(c, hexc('#2a1c15'), (1 - sstep(.0008, .0022, m)) * sstep(.448, .455, y) * .85)
        d, _ = b.near(p, 'nose'); return mix(c, hexc('#1c1614') * (.8 + .4 * fbm(p, 120))[..., None], 1 - sstep(1.1, 1.4, d))
    return b.build('eurasian-otter', paint, voxel=.0027, soft=2, relief=lambda p, n: noise(p * np.array([1, .16, 1]), 430, 5) * .5 + noise(p * np.array([1, .2, 1]), 190, 3) * .22, bump=.9, rough=.55)


@life('common-guillemot')
def _():
    # Uria aalge in summer: chocolate-brown head and back, a white breast, a thin dagger of a bill, and small stiff wings that
    # are half open, as when it flies under water. Its feet trail behind as a rudder.
    b = Body(); path = [(0, .387, .015), (0, .345, .022), (0, .29, .018), (0, .2, .003), (0, .02, -.004), (0, -.2, .002), (0, -.34, .008)]; w, h = along(path, [(0, .012), (.03, .021), (.065, .0285), (.1, .031), (.18, .035), (.28, .056), (.46, .084), (.68, .074), (.88, .036), (1, .011)], [(0, .0115), (.03, .023), (.065, .031), (.1, .034), (.18, .0385), (.28, .06), (.46, .088), (.68, .073), (.88, .032), (1, .009)]); b.loft(path, w, h, tag='body', nv=130, nu=44)
    brown, white = hexc('#3b302a'), hexc('#efece4'); quill = lambda shade: (lambda p, a, v: hexc('#3a302b') * ((.72 + .42 * v) * shade * (.86 + .28 * noise(p * np.array([1, 8, 1]), 60, 3)))[..., None] * (1 - .45 * (1 - sstep(.02, .06, np.abs(a - .5))))[..., None])
    bill = lambda p, a, v: mix(tone(p, '#191615', .2, 80), hexc('#6b5f55'), (1 - sstep(.0003, .0011, np.abs(p[..., 2] - .0125 - (p[..., 1] - .38) * -.045))) * .8)
    b.hard.tube([(0, .365, .0135), (0, .405, .0145), (0, .442, .0125), (0, .472, .0085)], [(0, .0125), (.35, .0085), (.75, .0048), (1, .0008)], bill, nu=18, nv=26, share=.05); b.hard.parts[-1]['P'][..., 0] *= .62
    for sg in (1, -1):
        s = f'{sg}'; r = np.array([sg * .06, .125, .038]); w = r + [sg * .115, .022, .012]; t = w + [sg * .115, -.1, -.004]
        b.joint('wing' + s, r, (0, -sg, 0), amp=.55, phase=0, bias=-.02, rest=.12); b.joint('hand' + s, w, (.12, -sg, 0), 'wing' + s, amp=.42, phase=-.9, bias=.08, rest=.05)
        b.loft([r - [sg * .03, 0, .008], (r + w) / 2 + [0, .008, 0], w, w * .45 + t * .55 + [0, .012, 0], t], [(0, .036), (.3, .026), (.5, .02), (.8, .011), (1, .004)], [(0, .017), (.3, .0115), (.5, .009), (.8, .005), (1, .003)], up=(0, 0, 1), move=[(.1, .24, 'wing' + s), (.46, .6, 'hand' + s)], tag='wing', nv=80)
        def feather(c, d, long, wide, lift, shade, joint, tip=None):
            """One stiff feather: a thin leaf with a round end."""
            d = np.array(d, float); d /= np.linalg.norm(d); side = np.cross(d, [0, 0, 1.]); side /= np.linalg.norm(side); q = np.linspace(-1, 1, 5); k = np.linspace(0, 1, 9); wd = wide * np.sqrt(np.clip(1 - (np.maximum(k - .72, 0) / .285)**2, 0, 1)) * (.6 + .4 * np.minimum(k * 3, 1))
            P = np.stack([c + d * long * j + side * i * v + np.array([0, 0, lift + .003 * (1 - i * i)]) for i in q for j, v in zip(k, wd)]).reshape(5, 9, 3); paint = quill(shade)
            for dz in (0, -.0022): b.hard.add((P + [0, 0, dz])[::1 if dz == 0 else -1], (lambda p, a, v: mix(paint(p, a, v), white, sstep(.82, .9, v))) if tip else paint, .012)
            moves(b.hard, 2, b.joints, joint)
        for i in range(10): k = i / 9; c = w * (1 - k) + t * k + [0, -.002, 0]; a = .1 + 1.02 * k; feather(c, (sg * math.sin(a), -math.cos(a), 0), .1 + .035 * math.sin(k * PI * .8), .0125, -.001 - .0006 * i, 1., 'hand' + s)  # long wing feathers
        for i in range(10): k = i / 9; c = r * (1 - k) + w * k + [sg * .004, -.004, 0]; feather(c, (sg * .07, -1, 0), .092 - .008 * k, .0125, .001 + .0004 * i, 1.08, 'wing' + s, True)  # shorter ones with white tips, which make a bar
        for i in range(9): k = i / 8; c = r * (1 - k) + w * k + [0, .012, .0075]; feather(c, (sg * .1, -1, -.03), .055, .012, .003, 1.2, 'wing' + s)
        for i in range(6): k = i / 5; c = w * (1 - k) + t * k + [0, .006, .005]; feather(c, (sg * (.15 + .7 * k), -1, -.02), .05, .011, .002, 1.2, 'hand' + s)
        # The feet: short legs far back, with three webbed toes.
        h = np.array([sg * .032, -.25, -.034]); f = h + [sg * .018, -.075, -.012]; b.joint('foot' + s, h, (1, 0, 0), amp=.12, phase=1. * sg, rest=0.); b.loft([h + [-sg * .008, .02, .01], h, f], [(0, .016), (.4, .0075), (1, .006)], move=[(.2, .5, 'foot' + s)], tag='foot', nv=30)
        q = np.linspace(-1, 1, 13); k = np.linspace(0, 1, 9); toe = np.stack([f + np.array([sg * .004 + i * .03 * j, -.068 * j * (1 - .1 * i * i - .13 * abs(math.sin(i * PI))), -.004 * j]) for i in q for j in k]).reshape(13, 9, 3); skin = lambda p, a, v: mix(tone(p, '#3d3a33', .2, 90), hexc('#8b8466'), (1 - sstep(.05, .2, np.abs(np.abs(a * 2 - 1) * 1 % 1 - 0))) * .6)
        for dz in (.0016, -.0016): b.hard.add((toe + [0, 0, dz])[::1 if dz > 0 else -1], skin, .02)
        moves(b.hard, 2, b.joints, 'foot' + s); eye(b.hard, (sg * .0235, .348, .0285), .0064, (sg, .25, .15), '#1d130e', pupil=.7, white='#0d0a09')
    for i in range(9): x = (i - 4) / 4; d = np.array([x * .3, -1, 0]); c = np.array([x * .016, -.315, .012]); P = np.stack([c + d * (.105 - .02 * x * x) * j + np.array([o * .0095 * (1 - max(j - .7, 0) * 1.8), 0, .0015 * i % .003]) for o in np.linspace(-1, 1, 4) for j in np.linspace(0, 1, 7)]).reshape(4, 7, 3); b.hard.add(P, quill(.95), .012); b.hard.add((P - [0, 0, .002])[::-1], quill(.95), .012)
    def paint(p, n):
        y, z = p[..., 1], p[..., 2]; f = fbm(p, 18, 2) - .5; edge = curve([(-.4, -.002), (-.25, .0), (0, .012), (.12, .004), (.19, -.02), (.235, -.07), (.3, -.2)], y); c = mix(np.broadcast_to(white, p.shape), brown, sstep(-.004, .006, z - edge + f * .008)); d, t = b.near(p, 'wing'); on = 1 - sstep(1.1, 1.8, d)
        c = mix(c, brown, on); c = mix(c, hexc('#b9b2a8'), on * (n[..., 2] < -.2) * sstep(.08, .1, np.abs(p[..., 0])) * .7); d, _ = b.near(p, 'foot'); c = mix(c, hexc('#3d3a33'), 1 - sstep(1.1, 1.6, d))
        crease = np.abs(z - (.0325 - (.34 - y) * .28)); c = mix(c, hexc('#1c1512'), (1 - sstep(.0006, .002, crease)) * (y < .338) * (y > .285) * .7); return c * (.84 + .32 * noise(p * np.array([1, .3, 1]), 200, 5))[..., None]
    def relief(p, n): i = p[..., 1] * 75; j = np.arctan2(p[..., 0], p[..., 2]) * 13 + .5 * (np.floor(i) % 2); return np.sqrt(np.clip(1 - ((1 - i % 1)**2 * .8 + ((j % 1 - .5) * 1.7)**2), 0, 1)) * .1 * sstep(.26, .1, p[..., 1]) + noise(p * np.array([1, .3, 1]), 260, 4) * .4
    return b.build('common-guillemot', paint, voxel=.003, relief=relief, bump=.6, rough=.5)


@life('curled-octopus')
def _():
    # Eledone cirrhosa: a wide, egg-shaped body, one small horn over each eye, and thin arms with a single row of suckers
    # that curl up at their tips. Red-brown and warty above, white below.
    b = Body(); path = [(0, -.05, .05), (0, .02, .07), (0, .11, .088), (0, .2, .092), (0, .29, .084)]; w, h = along(path, [(0, .046), (.2, .05), (.42, .08), (.66, .094), (.84, .08), (.94, .054), (.985, .028), (1, .01)], [(0, .036), (.2, .042), (.42, .066), (.66, .078), (.84, .067), (.94, .045), (.985, .024), (1, .009)]); b.loft(path, w, h, tag='mantle', nv=80, nu=40)
    b.ball((0, -.055, .035), (.062, .062, .036), tag='head'); g = np.random.default_rng(9); C = np.array([0, -.06, .022])
    for sg in (1, -1):
        b.ball((sg * .036, -.03, .078), (.021, .023, .02), tag='brow'); b.loft([(sg * .036, -.03, .094), (sg * .038, -.032, .108), (sg * .04, -.036, .119)], [(0, .0075), (1, .003)], tag='brow', nv=14, nu=12)
        eye(b.hard, (sg * .0475, -.031, .081), .0125, (sg, .0, .12), '#c98a3c', pupil=.5, slit=(1.15, .42), white='#7a3f22', share=.05)
    b.loft([(-.03, -.0, .035), (-.052, .012, .028), (-.066, .0, .022)], [(0, .015), (.6, .012), (1, .011)], tag='mantle', nv=20, nu=16)  # the siphon
    paths = []
    for i in range(8):
        th = (i + .5) * PI / 4; d = np.array([math.sin(th), -math.cos(th), 0]); o = np.array([d[1], -d[0], 0]) * (1 if i % 2 else -1); long = [.34, .38, .4, .36, .36, .4, .38, .34][i] * g.uniform(.94, 1.06); wave = g.uniform(.03, .06); s = f'{i}'; q = np.linspace(0, 1, 40); pts = []
        turn = g.uniform(1.6, 1.95) * PI; ang = curve([(0, 0), (.3, .35), (.55, -.15), (.72, .5), (1, turn)], q); p = C + d * .04; dl = long * 1.55 / 40
        for k, a in zip(q, ang): r = 1 - .45 * sstep(.62, 1, k); pts.append(p.copy()); p = p + (d * math.cos(a) + o * math.sin(a)) * dl * r; p[2] = .0125 * (1 - k * .55) + .018 * (1 - sstep(0, .22, k)) + .011 * math.sin(k * 7 + i) * sstep(.1, .3, k) * (1 - sstep(.6, .8, k))
        P = np.array(pts); paths.append(P); ax = np.cross(d, [0, 0, 1.])
        b.joint('a' + s, P[4], ax, amp=.1, phase=i * 2.36, bias=.06, rest=0.); b.joint('b' + s, P[13], (0, 0, 1), 'a' + s, amp=.22, phase=i * 2.36 - 1.1, rest=0.); b.joint('c' + s, P[24], (0, 0, 1), 'b' + s, amp=.3, phase=i * 2.36 - 2.2, rest=0.)
        b.loft(P, [(0, .031), (.12, .0245), (.4, .0155), (.7, .009), (1, .0026)], [(0, .027), (.12, .02), (.4, .0135), (.7, .008), (1, .0026)], move=[(.07, .16, 'a' + s), (.28, .4, 'b' + s), (.54, .68, 'c' + s)], tag=f'arm{i}', nv=110, nu=14)
        for k in np.linspace(.1, .9, 20):  # one row of suckers
            j = k * 39; n = int(j); c = P[n] + (P[min(n + 1, 39)] - P[n]) * (j - n); r = float(np.interp(k, [0, .12, .4, .7, 1], [.0095, .0085, .0062, .0042, .0016])); h = float(np.interp(k, [0, .12, .4, .7, 1], [.027, .02, .0135, .008, .0026])); b.hard.ball(c - [0, 0, h * .88], (r, r, r * .7), lambda p, v, u: mix(np.broadcast_to(hexc('#f3e6da'), p.shape), hexc('#b98f80'), sstep(.72, .86, v)), nu=8, nv=5, share=.004)
    # The web between the arms.
    b.loft([(0, -.06, .008), (0, -.06, .03)], [(0, .01), (.06, .085), (.45, .08), (1, .03)], [(0, .01), (.06, .085), (.45, .08), (1, .03)], up=(0, 1, 0), tag='web', nv=16, nu=40)
    warts = lambda p: 1 - np.minimum(cells(p, 85, 3), .55) / .55
    def paint(p, n):
        f = fbm(p, 9, 2); c = mix(np.broadcast_to(hexc('#b4552b'), p.shape), hexc('#7d2f1a'), sstep(.38, .66, f)); c = mix(c, hexc('#d98a4f'), sstep(.6, .9, warts(p)) * .6); c = mix(c, hexc('#5e2314'), sstep(.62, .75, fbm(p, 30, 6)) * .4); low = sstep(-.1, -.55, n[..., 2] + (f - .5) * .3); c = mix(c, hexc('#efe2d4'), low * .92); return c * (.93 + .14 * fbm(p, 40, 7))[..., None]
    return b.build('curled-octopus', paint, voxel=.0035, sizes=(2048, 768, 256), relief=lambda p, n: warts(p) * .7 * sstep(-.3, .2, n[..., 2]) + fbm(p, 40, 3) * .15, bump=1., rough=.4)


def shell(ribs, flat, y0=-.47, long=.97, wide=.5, nu=145, nv=52):
    """One valve of a scallop, a fan of round ribs that meet at the hinge. flat: the profile from the hinge to the edge. The hinge is at -Y."""
    th = np.linspace(-1.2, 1.2, nu); r = np.linspace(.0, 1, nv); R = (np.cos(th)**.72)[:, None] * r[None]; x = np.sin(th)[:, None] * R; y = np.cos(th)[:, None] * R
    x = x / np.abs(x).max() * wide * (1); y = y0 + y / y.max() * long; rib = np.cos(th / 1.2 * ribs * PI)[:, None] * sstep(.03, .5, r)[None] * (1 - .5 * np.abs(th[:, None] / 1.2)**4)
    return x, y, rib, r, th


@life('king-scallop')
def _():
    # Pecten maximus: the lower shell is deep and pale and the upper one is flat and red-brown, each with about 16 round ribs
    # and two equal ears. Between them is a frilled edge with many tiny blue eyes. It swims by clapping, with its hinge behind.
    b = Body(); m = b.hard; hinge = (0, -.455, 0.); b.joint('upper', hinge, (1, 0, 0), amp=.16, phase=0, bias=.17, rest=.13)
    x, y, rib, r, th = shell(16, None); rings = lambda p: np.hypot(p[..., 0], p[..., 1] + .47)
    dome = lambda r: np.sin(np.clip(r, 0, 1) * PI * .5)**.6; edge = 1 - np.minimum(1, (1 - r) / .02)
    up = lambda r: .012 + .02 * np.sin(np.clip(r, 0, 1) * PI) - .018 * np.exp(-((r - .22) / .16)**2); down = lambda r: -.012 - .155 * np.sin(np.clip(r**.8, 0, 1) * PI)**.85
    def growth(p, k, seed): q = rings(p); return .5 + .5 * np.sin(q * 90 + 5 * fbm(p, 4, seed)) , sstep(.52, .7, noise(np.stack([q * 1.], -1) * np.ones(3), 15, seed))
    def top(p, u, v): g, band = growth(p, 0, 3); k = .5 + .5 * np.cos((u * 2 - 1) * 16 * PI); c = mix(np.broadcast_to(hexc('#6d3a2d'), p.shape), hexc('#a87660'), k * .75); c = mix(c, hexc('#e0c3ac'), band * .22); c = mix(c, hexc('#4d2620'), sstep(.6, .75, fbm(p, 9, 6)) * .5); c = mix(c, hexc('#6f7f5f'), sstep(.62, .75, fbm(p, 6, 9)) * .4); return c * (.86 + .1 * g + .18 * fbm(p, 60, 2))[..., None]
    def low(p, u, v): g, band = growth(p, 0, 5); k = .5 - .5 * np.cos((u * 2 - 1) * 16 * PI); c = mix(np.broadcast_to(hexc('#c9a483'), p.shape), hexc('#efe2cd'), k * .8); c = mix(c, hexc('#a5694e'), band * .25); return c * (.87 + .08 * g + .16 * fbm(p, 60, 2))[..., None]
    inner = lambda p, u, v: mix(tone(p, '#efe7dc', .08, 20), hexc('#a86a55'), sstep(.8, .97, v) * .6); rough = lambda p, u, v: .5 * np.cos((u * 2 - 1) * 16 * PI) + .35 * np.sin(rings(p) * 260 + 6 * fbm(p, 6)) + .3 * fbm(p, 60)
    close = ((1 - np.abs(th / 1.2)**5)**.7)[:, None]  # the two shells meet along the sides
    for z, paint, sgn, name in ((.006 + (up(r) - .006)[None] * close + rib * .0085, top, 1, 'upper'), (-.006 + (down(r) + .006)[None] * close + rib * .0085, low, -1, None)):
        P = np.stack([x, y, np.broadcast_to(z, x.shape)], -1); Q = P - np.array([0, 0, sgn * .011]) * np.minimum(1, (1 - r) / .02)[None, :, None]
        m.add(P if sgn > 0 else P[::-1], paint, .5, rough if sgn > 0 else (lambda p, u, v: 1 - rough(p, u, v))); m.add(Q[::-1] if sgn > 0 else Q, inner, .1); k = 2
        for e in (1, -1):  # the ears beside the hinge
            a, c = np.meshgrid(np.linspace(0, 1, 13), np.linspace(0, 1, 13), indexing='ij'); X = e * a * (.29 - .06 * c); Yy = -.482 + c * (.06 + .16 * a); Z = sgn * (.012 + .004 * np.cos(c * 5 * PI) - .004 * a); E = np.stack([X, Yy, Z], -1)
            m.add(E if e * sgn > 0 else E[::-1], (lambda q: lambda p, u, v: q(p, .5 + .22 * v, v))(paint), .06); m.add((E - [0, 0, sgn * .008])[::-1] if e * sgn > 0 else E - [0, 0, sgn * .008], inner, .03); k += 2
        if name: moves(m, k, b.joints, name)
    # The mantle: two frilled curtains round the opening, a fringe of tentacles, and a row of eyes.
    e0 = .945; ex, ey = np.sin(th), np.cos(th); q = np.cos(th)**.72; ex, ey = ex * q, ey * q; ex, ey = ex / np.abs(ex).max() * .5, -.47 + ey / ey.max() * .97
    def rim(k): return -.0 + (ex) * k, -.47 + (ey + .47) * k
    flesh = lambda p, u, v: mix(tone(p, '#c9987c', .2, 50), hexc('#5a2f28'), np.maximum(sstep(.45, .6, fbm(p, 26, 4)) * .8, (np.sin(u * 60 * PI) > .5) * .5))
    for name, z0, z1 in (('upper', .012, -.012), (None, -.028, .0)):
        k = np.linspace(0, 1, 9); C = np.stack([np.stack([rim(.95 - .06 * j)[0], rim(.95 - .06 * j)[1], z0 + (z1 - z0) * j + .0035 * np.sin(np.arange(len(th)) * .9) * j], -1) for j in k], 1); m.add(C, flesh, .08); m.add(C[::-1] - [0, .003, 0], flesh, .03); n = 2
        for i in range(0, 145, 5):
            X, Yy = rim(.955); c = np.array([X[i], Yy[i], z0 * .7]); d = np.array([ex[i], ey[i] + .3, 0]); d /= np.linalg.norm(d); l = .03 + .022 * ((i * 7) % 5) / 4; m.tube([c, c + d * l * .6, c + d * l + [0, 0, .008 if name else -.008]], [(0, .0036), (1, .0008)], plain('#e4c7ae', '#a86f58', 60), nu=5, nv=7, share=.004); n += 1
            if i % 10 == 5: m.ball(c + d * .008 + [0, 0, -.004 if name else .006], .0058, lambda p, v, u: mix(np.broadcast_to(hexc('#2e6f9e'), p.shape), hexc('#0b1420'), .3 + 0 * v), nu=9, nv=7, share=.004); n += 1
        if name: moves(m, n, b.joints, name)
    m.ball((0, -.02, -.055), (.1, .1, .05), plain('#ead9c0', '#cfae90', 20), share=.03); return b.build('king-scallop', lambda p, n: p * 0 + .5, rough=.5, bump=1.)


# --- what grows, and the rock ------------------------------------------------------------------------------------
LIGHT = dict(faces=(8800, 2150, 440), sizes=(1024, 512, 128))  # for things that grow in numbers


def levels(make):
    """Builds High, Medium and Low one by one, so that thin leaves and tentacles get fewer and wider instead of breaking up."""
    import lib
    lower = [make(1), make(2)]; high = make(0); lib.lower[:] = lower; return high


def ribbon(m, C, W, side, paint, share=.05, nu=5, cup=0., wave=None):
    """A leaf along the points C. W: half its width at each, side: the way that it is wide."""
    C = np.array(C, float); W = np.asarray(W, float); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; X = np.array(side, float); X = X - (T @ X)[:, None] * T if X.ndim == 1 else X; X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-9; N = np.cross(X, T); u = np.linspace(-1, 1, nu)
    P = C[None] + X[None] * W[None, :, None] * u[:, None, None] + N[None] * (cup * (u[:, None]**2 - .3) * W[None])[..., None]
    if wave is not None: P = P + N[None] * wave(u[:, None], np.linspace(0, 1, len(C))[None])[..., None]
    m.add(P, paint, share); return m


def holdfast(m, r, thick, n, g, paint, detail, spread=1.):
    """Root-like branches that grip the rock."""
    for i in range(n): a = 2 * PI * i / n + g.uniform(-.2, .2); d = np.array([math.cos(a), math.sin(a), 0]); l = r * g.uniform(.7, 1.1); m.tube([[0, 0, r * .75], d * l * .45 + [0, 0, r * .5], d * l * spread + [0, 0, .004]], [(0, thick), (.6, thick * .8), (1, thick * .45)], paint, nu=[7, 5, 3][detail], nv=[8, 5, 3][detail], share=.02)


@life('oarweed', 'z')
def _():
    # Laminaria digitata: a smooth stalk that bends, a clawed root, and a shiny brown blade split like the fingers of a hand.
    def make(k):
        g = np.random.default_rng(6); m = Model(); stalk = lambda p, a, b: mix(tone(p, '#4a3018', .2, 30), hexc('#7a5226'), sstep(.6, 1, a)); holdfast(m, .055, .009, [10, 8, 5][k], g, stalk, k)
        m.tube([(0, 0, .02), (.008, .004, .14), (.03, .008, .28), (.045, .0, .4)], [(0, .0125), (.6, .0095), (1, .013)], stalk, nu=[10, 6, 4][k], nv=[22, 10, 5][k], share=.06, flat=.75)
        fingers = [9, 9, 7][k]; nv = [30, 13, 7][k]; t = np.linspace(0, 1, nv); base = np.array([.045, 0, .39])
        def skin(p, a, b): c = mix(tone(p, '#5a3c16', .14, 14), hexc('#8d6526'), sstep(.3, 1, b) * .5); c = mix(c, hexc('#3f2a10'), (1 - sstep(.0, .12, np.minimum(a, 1 - a))) * .5); return mix(c, hexc('#d9cfae'), (1 - sstep(.08, .16, cells(p, 26, 4))) * .35 * sstep(.5, .9, b)) * (.9 + .2 * noise(p * np.array([1, 1, .1]), 220, 2))[..., None]
        for i in range(fingers):
            q = (i - (fingers - 1) / 2) / ((fingers - 1) / 2); long = (.62 - .16 * q * q) * g.uniform(.85, 1.08); out = q * .3 + g.uniform(-.04, .04); lean = g.uniform(-.09, .16); droop = g.uniform(.05, .3)
            C = np.stack([base[0] + q * .15 * sstep(0, .34, t) + out * np.maximum(t - .22, 0)**1.3 * 1.05 + .018 * np.sin(t * 7 + i * 1.7) * t, .06 * np.sin(t * 2.4 + i) * t + lean * t**1.5, base[2] + long * t - droop * long * t**3.2], -1)
            W = (.0184 * 9 / fingers) * (.1 + .9 * sstep(0, .34, t)) * (1 - .25 * sstep(.36, .5, t)) * (1 + .35 * np.sin(np.clip(t, .2, 1) * 3)) * np.sqrt(np.clip(1 - np.maximum(t - .8, 0)**2 / .042, .02, 1)); ribbon(m, C, W * 1.08, (1, .25 * math.sin(i * 2.), 0), skin, nu=[5, 3, 2][k], cup=.25, wave=lambda u, v, i=i: .0045 * np.sin(v * 19 + i) * u)
        return m.build('oarweed', bump_strength=.5, rough=.28)
    return levels(make)


@life('sugar-kelp', 'z')
def _():
    # Saccharina latissima: one long, undivided blade on a short stalk, puckered along its middle, with a wide frilled edge.
    def make(k):
        g = np.random.default_rng(6); m = Model(); stalk = lambda p, a, b: tone(p, '#6e4b20', .2, 30); holdfast(m, .04, .0065, [9, 7, 4][k], g, stalk, k); m.tube([(0, 0, .015), (.004, .004, .07), (.012, .01, .14)], [(0, .0075), (1, .008)], stalk, nu=[8, 5, 4][k], nv=[10, 5, 3][k], share=.04)
        nv = [120, 44, 14][k]; nu = [23, 9, 4][k]; t = np.linspace(0, 1, nv); C = np.stack([.012 + .06 * np.sin(t * 3.4) * t + .16 * t**2.2, .01 + .05 * np.sin(t * 4.5) + .3 * t**2.4, .135 + .98 * t - .27 * t**3.4], -1); W = curve([(0, .008), (.06, .032), (.18, .052), (.4, .062), (.65, .058), (.85, .042), (.96, .02), (1, .004)], t)
        frill = lambda u, v: (.017 * np.sin(v * 62 + 1.4 * np.sin(v * 9) + (u > 0) * 1.3) * np.abs(u)**2.6 + .0055 * np.sin(v * 118 + 2 * np.sin(v * 31)) * np.exp(-((np.abs(u) - .24) / .17)**2) * np.where(u > 0, 1, -1)) * [1, .85, .6][k] * sstep(0, .1, v)
        def skin(p, a, b): e = np.abs(a * 2 - 1); c = mix(tone(p, '#8f6420', .16, 12), hexc('#5f4014'), np.exp(-((e - .24) / .2)**2) * (.42 + .16 * np.sin(b * 118 + 2 * np.sin(b * 31)))); c = mix(c, hexc('#c39a3c'), sstep(.5, 1, e) * .65); return mix(c, hexc('#d8bd70'), sstep(.75, 1, b) * .3) * (.92 + .16 * fbm(p, 60, 3))[..., None]
        ribbon(m, C, W, (1, -.3, 0), skin, share=1., nu=nu, wave=frill); m.parts[-1]['bump'] = lambda p, u, v: .5 + .5 * np.sin(v * 118) * np.exp(-((np.abs(u * 2 - 1) - .24) / .17)**2) + .3 * fbm(p, 40)
        return m.build('sugar-kelp', bump_strength=.9, rough=.3)
    return levels(make)


@life('eelgrass', 'z')
def _():
    # Zostera marina: a tuft of long, flat green leaves with round tips, from white stems on a creeping root in the sand.
    def make(k):
        g = np.random.default_rng(4); m = Model(); nv = [18, 8, 5][k]; t = np.linspace(0, 1, nv)
        def leaf(p, a, b): c = mix(tone(p, '#4f8a35', .16, 14), hexc('#356a2a'), .5 * sstep(.4, .7, fbm(p, 6, 2))); c = mix(c, hexc('#dfe3c4'), 1 - sstep(.02, .12, b)); c = mix(c, hexc('#8a7440'), sstep(.78, 1, b) * .6 * sstep(.4, .6, fbm(p, 9, 5))); return c * (.86 + .14 * np.abs(np.sin(a * 5 * PI)))[..., None]
        root = plain('#a08a5e', '#6d5836', 40)
        if k < 2: m.tube([(-.13, -.03, .006), (-.03, .015, .012), (.06, -.01, .01), (.14, .04, .005)], [(0, .006), (1, .005)], root, nu=5, nv=9, share=.03)
        for s in range([8, 7, 5][k]):
            f = np.array([g.uniform(-.13, .13), g.uniform(-.09, .09), 0]); turn = g.uniform(0, PI)
            for j in range([5, 4, 3][k]):
                a = turn + (j % 2) * PI + g.uniform(-.35, .35); d = np.array([math.cos(a), math.sin(a), 0]); long = g.uniform(.5, 1.) * (1 if j else .55); bend = g.uniform(.03, .26); w = g.uniform(.0075, .0105) * [1, 1.25, 2.][k]
                C = f + d * (.006 + bend * t**2.2 + .012 * np.sin(t * 6 + j))[:, None] + np.stack([0 * t, 0 * t, long * (t - .16 * bend * t**3)], -1); ribbon(m, C, w * (.55 + .45 * sstep(0, .12, t)) * np.sqrt(np.clip(1 - np.maximum(t - .97, 0)**2 / .00095, .05, 1)), (-d[1], d[0], .1), leaf, share=.02, nu=3 if k == 0 else 2, cup=.2)
        return m.build('eelgrass', bump_strength=.3, rough=.35)
    return levels(make)


@life('maerl', 'x')
def _():
    # Phymatolithon calcareum: a loose bed of pink, chalky, branched pieces like tiny antlers. Dead ones turn white.
    g = np.random.default_rng(14); m = Grown(); dead = []
    for i in range(150): a = g.uniform(0, 2 * PI); r = .47 * math.sqrt(g.random()); c = np.array([math.cos(a) * r, math.sin(a) * r * .86, .006]); d = g.normal(size=3) * [1, 1, .15]; d /= np.linalg.norm(d); m.rod(c, c + d * g.uniform(.03, .06), .0135, .011)  # broken bits below
    for i in range(58):
        a = g.uniform(0, 2 * PI); r = .44 * math.sqrt(g.random()); c = np.array([math.cos(a) * r, math.sin(a) * r * .86, .028 + .05 * (1 - (r / .46)**2) * g.uniform(.4, 1.5)]); w = g.uniform(.75, 1.1)
        if g.random() < .16: dead.append(c)
        for j in range(int(g.integers(5, 8))):
            d = g.normal(size=3); d[2] = d[2] * .8 + .25; d /= np.linalg.norm(d); l = g.uniform(.03, .05) * w; e = c + d * l; e[2] = max(e[2], .008); m.rod(c, e, .0145 * w, .0105 * w)
            for q in range(int(g.integers(1, 4))): h = d + g.normal(size=3) * .55; h /= np.linalg.norm(h); o = e + h * g.uniform(.014, .028) * w; o[2] = max(o[2], .008); m.rod(e, o, .0105 * w, .0095 * w, True)
    dead = np.array(dead)
    def paint(p, n, near):
        d = np.full(len(p), 9.)
        for c in dead: d = np.minimum(d, np.linalg.norm(p - c, axis=1))
        c = mix(tone(p, '#94505f', .2, 24), hexc('#6d3644'), sstep(.45, .7, fbm(p, 7, 3)) * .7); c = mix(c, hexc('#d8a5a8'), (1 - sstep(.004, .02, near)) * .7); c = mix(c, hexc('#d9cfc0'), (1 - sstep(.03, .055, d)) * .85); return c * (.45 + .55 * sstep(.0, .055, p[:, 2]))[:, None]
    return m.build('maerl', paint, .0062, faces=8800, bump=(70, .3), rough=.75, soft=2, less=((2150, 512), (440, 128)))


@life('northern-sea-fan', 'z')
def _():
    # Swiftia pallida: a small, open sea fan with a few thin, whippy, pale branches that hardly divide, set with knobbly polyps.
    g = np.random.default_rng(21); m = Grown()
    def branch(p, a, l, r, depth):
        n = max(3, int(l / .035)); q = p
        for i in range(n):
            a += g.uniform(-.09, .09) - a * .09; d = np.array([math.sin(a), g.uniform(-.12, .12), math.cos(a)]); e = q + d * l / n; m.rod(q, e, r * (1 - .3 * i / n), r * (1 - .3 * (i + 1) / n), i == n - 1)
            for sg in (1, -1):  # polyps stand out on both sides, one after the other
                if (i + (sg > 0)) % 2 or depth: k = q + (e - q) * g.uniform(.2, .8); o = np.array([math.cos(a) * sg, g.uniform(-.7, .7), .35]); o /= np.linalg.norm(o); m.rod(k, k + o * (r + .0085), .0078, .0066, True)
            if depth and 2 < i < n - 5 and i % (3 if depth == 2 else 6) == 0: s = 1 if (i // 3) % 2 else -1; branch(e, a + s * g.uniform(.5, .8), l * (1 - i / n) * g.uniform(.6, .9), r * .85, depth - 1)
            q = e
    m.rod((0, 0, .012), (0, 0, .03), .024, .014); branch(np.array([0, 0, .01]), .05, .95, .0112, 2)
    def paint(p, n, near): c = mix(tone(p, '#d9b7a8', .12, 30), hexc('#f3ece2'), 1 - sstep(.004, .013, near)); return mix(c, hexc('#8f7a6c'), (1 - sstep(.01, .06, p[:, 2])) * .8) * (.88 + .2 * fbm(p, 60, 4))[:, None]
    return m.build('northern-sea-fan', paint, .0052, faces=8800, bump=(110, .35), rough=.7, less=((2150, 512), (600, 128)))


@life('dead-mans-fingers', 'z')
def _():
    # Alcyonium digitatum: a soft coral of fat, blunt lobes like swollen fingers. When it feeds it is furry with small white
    # polyps, each with eight feathery arms.
    b = Body(); g = np.random.default_rng(11); lobes = [(0, 0, .86, .1), (.15, .06, .7, .092), (-.17, .03, .72, .095), (.05, -.17, .6, .085), (-.09, .18, .58, .085), (.27, -.05, .46, .078), (-.28, -.06, .47, .076), (.12, .22, .42, .07), (-.13, -.21, .4, .072)]; b.ball((0, 0, .035), (.2, .17, .06), tag='foot')
    ways = []
    for x, y, h, r in lobes:
        P = [np.array([x * .35, y * .35, .04]), np.array([x * .8, y * .8, h * .45]), np.array([x * 1.18 + g.uniform(-.02, .02), y * 1.18, h * .82]), np.array([x * 1.3, y * 1.3, h - r * .25])]; b.loft(P, [(0, r * 1.05), (.35, r * .9), (.65, r * 1.08), (.87, r * .95), (.96, r * .6), (1, r * .2)], up=(0, 1, 0), nv=44, nu=22, tag='lobe'); ways.append((P, r))
    for P, r in ways:
        c = np.array(P); t = np.linspace(0, 1, 4); mid = lambda k: np.array([float(curve(list(zip(t, c[:, j])), np.array([k]))[0]) for j in range(3)])
        for i in range(44):  # polyps: a short white stalk that opens into four pairs of arms
            k = .26 + .72 * (i + .5) / 44; q = mid(k); T = mid(min(k + .02, 1)) - mid(k - .02); T /= np.linalg.norm(T); X = np.cross(T, [0, 1., 0]); X /= np.linalg.norm(X); Y = np.cross(T, X); a = i * 2.4; up = max(0., (k - .84) / .16); d = (X * math.cos(a) + Y * math.sin(a)) * math.sqrt(1 - .95 * up * up) + T * (.1 + .9 * up); d /= np.linalg.norm(d)
            w = r * float(np.interp(k, [0, .35, .65, .87, .96, 1], [1.05, .9, 1.08, .95, .66, .4])); f = q + d * w; x = np.cross(d, [.3, .2, 1.]); x /= np.linalg.norm(x); y = np.cross(d, x); v = np.linspace(0, 2 * PI, 9) + a; star = np.where(np.arange(9) % 2, .0075, .0195)[:, None]; way = np.cos(v)[:, None] * x + np.sin(v)[:, None] * y
            b.hard.add(np.stack([f - d * .012 + way * .006, f + d * .019 + way * star], 1), lambda p, a, u: mix(np.broadcast_to(hexc('#edd0ae'), p.shape), hexc('#f8efe0'), sstep(.1, .8, u)), .01)
    def paint(p, n): c = mix(tone(p, '#e29a55', .12, 12), hexc('#f0bd86'), sstep(.3, .8, p[..., 2])); c = mix(c, hexc('#fff3e2'), (1 - sstep(.15, .3, cells(p, 42, 4))) * .35); return mix(c, hexc('#a86a3c'), (1 - sstep(.0, .14, p[..., 2])) * .5)
    return b.build('dead-mans-fingers', paint, voxel=.012, soft=3, relief=lambda p, n: 1 - np.minimum(cells(p, 30, 4), .6), bump=.8, rough=.65, **LIGHT)


@life('devonshire-cup-coral', 'x')
def _():
    # Caryophyllia smithii: one hard cup with thin walls that stand out like the rays of a star, a zigzag of colour round the
    # mouth, and clear tentacles that each end in a small knob.
    def make(k):
        m = Model(); nu = [145, 73, 25][k]; nv = [16, 9, 5][k]; a = np.linspace(0, 2 * PI, nu); oval = np.stack([np.cos(a), .84 * np.sin(a)], -1); sep = np.arange(nu) % (6 if k == 0 else 3); order = np.array([1, 0, .45, 0, .72, 0])[sep] if k == 0 else np.array([1, 0, .3])[sep]
        z = np.linspace(0, 1, nv); R = curve([(0, .3), (.12, .25), (.5, .28), (.85, .355), (1, .385)], z); P = np.stack([oval[:, None, 0] * R * (1 + .025 * order[:, None]), oval[:, None, 1] * R * (1 + .025 * order[:, None]), np.broadcast_to(.36 * z, (nu, nv))], -1)
        m.add(P, lambda p, u, v: mix(tone(p, '#c9b9a5', .2, 18), hexc('#8d5a55'), sstep(.45, .7, fbm(p, 8, 3)) * .6) * (.8 + .2 * np.abs(np.sin(u * 24 * PI)))[..., None], .3, None, True)
        q = np.linspace(1, 0, nv + 4); deep = .36 - .2 * np.sqrt(np.clip(1 - (q / .98)**2, 0, 1)); lift = order[:, None] * (.075 * np.exp(-((q - .9) / .16)**2) + .11 * np.exp(-((q - .55) / .22)**2)); Rq = .385 * q; T = np.stack([oval[:, None, 0] * Rq, oval[:, None, 1] * Rq, deep + lift], -1)
        def disc(p, u, v): r = 1 - v; w = .5 + .5 * np.cos(u * 48 * PI); c = mix(tone(p, '#b8553f', .16, 16), hexc('#f0ded0'), w * .7); zig = np.abs(r - .42 - .07 * np.abs(((u * 24) % 1) * 2 - 1)); c = mix(c, hexc('#6f9468'), (1 - sstep(.03, .07, zig)) * .85); return mix(c, hexc('#5e241d'), 1 - sstep(.05, .16, r))
        m.add(T, disc, .6, None, True); g = np.random.default_rng(5); n = [44, 26, 0][k]
        for i in range(n):
            t = 2 * PI * i / n; d = np.array([math.cos(t), .84 * math.sin(t), 0]); r = .3 if i % 2 else .245; l = g.uniform(.1, .16); c = d * r + [0, 0, .33]; e = c + d * l * .8 + [0, 0, l * .75]
            m.tube([c, (c + e) / 2 + [0, 0, .015], e], [(0, .015), (.8, .0085), (1, .008)], lambda p, x, y: mix(tone(p, '#c98a6c', .1, 40), hexc('#f3e2d3'), (1 - sstep(.1, .25, cells(p, 60, 2))) * .8), nu=5, nv=5, share=.02); m.ball(e, .0135, plain('#fbf6ee', '#e8d2c4'), nu=6, nv=5, share=.008)
        return m.build('devonshire-cup-coral', bump_strength=.6, rough=.4)
    return levels(make)


@life('plumose-anemone', 'z')
def _():
    # Metridium senile: a tall, smooth trunk with a collar at its top, and a crown of folded lobes covered in hundreds of
    # fine tentacles, like a feather duster.
    def make(k):
        g = np.random.default_rng(3); m = Model(); nu = [40, 20, 10][k]; nv = [34, 14, 7][k]; a = np.linspace(0, 2 * PI, nu); z = np.linspace(0, 1, nv); R = curve([(0, .2), (.05, .165), (.2, .115), (.5, .092), (.8, .1), (.88, .118), (.9, .145), (.925, .148), (.94, .118), (1, .13)], z); bend = .03 * np.sin(z * 3)
        wob = 1 + (.05 * np.sin(a * 5) * 1)[:, None] * np.exp(-(z / .08)**2)[None]; m.add(np.stack([np.cos(a)[:, None] * R * wob + bend, np.sin(a)[:, None] * R * wob, np.broadcast_to(z * .74, (nu, nv))], -1), lambda p, u, v: mix(tone(p, '#ecdfd0', .06, 10), hexc('#e2a983'), .45 * sstep(.35, .7, fbm(p, 3, 2))) * (.9 + .1 * np.abs(np.sin(u * 20 * PI)))[..., None], .5, None, True)
        top = .74; nl = [97, 49, 21][k]; b = np.linspace(0, 2 * PI, nl); q = np.linspace(0, 1, [10, 6, 4][k]); lobe = 1 + .26 * np.cos(b * 5 + .6); X = lambda th, s: np.array([.03 * math.sin(3) + math.cos(th) * s, math.sin(th) * s])
        def crown(th, r): L = 1 + .26 * np.cos(th * 5 + .6); s = .1 + .19 * r * L; h = top + .15 * np.sin(np.clip(r, 0, 1) * PI * .7) - .15 * r**3 + .03 * np.sin(th * 10 + 1) * r**2; return np.stack([.004 + np.cos(th) * s, np.sin(th) * s, h], -1)
        B, Q = np.meshgrid(b, q, indexing='ij'); flesh = lambda p, u, v: mix(tone(p, '#e8d6c4', .08, 20), hexc('#fbf7ef'), sstep(.3, 1, v)) * (.86 + .14 * np.abs(np.sin(u * 60 * PI)))[..., None]; m.add(crown(B, Q), flesh, .25, None, True)
        rim = np.stack([np.stack([.1 * np.cos(b) * s, .1 * np.sin(b) * s, np.full(nl, top + .012 * (1 - s))], -1) for s in (1., .55, .08)], 1); m.add(rim, lambda p, u, v: mix(tone(p, '#dba57e', .1, 20), hexc('#8d4f36'), sstep(.75, 1, v)), .06, None, True)
        n = [330, 130, 46][k]; fine = [.0044, .0068, .015][k]
        for i in range(n):  # tentacles, short in the middle and longer at the edge
            r = math.sqrt(.08 + .92 * (i + .5) / n); th = i * 2.39996; c = crown(np.array(th), np.array(r)); d = np.array([math.cos(th) * (.35 + .75 * r), math.sin(th) * (.35 + .75 * r), 1.15 - 1.6 * r**3]) + g.normal(size=3) * .22; d /= np.linalg.norm(d); l = g.uniform(.05, .085) * (.7 + .5 * r)
            m.tube([c - d * .004, c + d * l * .55 + g.normal(size=3) * .006, c + d * l + g.normal(size=3) * .012], [(0, fine), (1, fine * .3)], lambda p, x, y: tone(p, '#fbf6ec', .05, 40), nu=4, nv=[4, 3, 2][k], share=.004)
        return m.build('plumose-anemone', bump_strength=.25, rough=.45)
    return levels(make)


@life('basalt-columns', 'z')
def _():
    # The rock of Staffa: lava that cooled into tight columns, most with six sides, cracked across at uneven heights and
    # broken off like steps. The sea has rounded their edges, and pink crusts and barnacles grow on them.
    b = Body(); g = np.random.default_rng(17); R = .068; n = 0
    def corner(x, y): h = (math.sin(round(x * 200) * 12.9898 + round(y * 200) * 78.233) * 43758.5453) % 1; return np.array([x + (h - .5) * R * .42, y + ((h * 7.13) % 1 - .5) * R * .42])
    def stone(p, u, v):
        f = fbm(p, 5, 2); c = mix(tone(p, '#4a4742', .16, 26), hexc('#33312e'), sstep(.4, .7, f)); c = mix(c, hexc('#7a5f45'), sstep(.55, .72, fbm(p, 9, 6)) * .5); up = sstep(.9, 1, v); c = mix(c, hexc('#a8657a'), sstep(.52, .62, fbm(p, 14, 8)) * (.2 + .4 * up)); c = mix(c, hexc('#5c6638'), sstep(.55, .7, fbm(p, 8, 12)) * up * .6)
        return mix(c, hexc('#d9d4c6'), (1 - sstep(.12, .22, cells(p, 62, 3))) * sstep(.55, .65, fbm(p, 6, 15)) * .8)
    for i in range(-7, 8):
        for j in range(-7, 8):
            x, y = R * math.sqrt(3) * (i + .5 * (j % 2)), R * 1.5 * j; d = math.hypot(x / .47, y / .42) + g.uniform(-.06, .06)
            if d > 1: continue
            step_ = .95 - .62 * sstep(.15, 1, d) - .3 * sstep(-.05, .4, x) * sstep(-.3, .2, -y); h = max(.07, step_ + g.uniform(-.075, .075)); h = 1. if (i, j) == (-1, 1) else min(h, .97)
            pts = np.array([corner(x + R * math.sin(PI / 3 * q), y + R * math.cos(PI / 3 * q)) for q in range(6)]); mid = pts.mean(0); ring = []
            for q in range(6): A, B, C = pts[q - 1], pts[q], pts[(q + 1) % 6]; ring += [B + (A - B) * .1, B + (C - B) * .1]  # narrow, worn corners
            ring = np.array(ring + ring[:1]); zs = [0.]; cracks = [];
            while zs[-1] < h - .1: cracks.append(zs[-1] + g.uniform(.09, .17)); zs.append(cracks[-1])
            rows = [(-.02, .965, 0.)]
            for c in cracks:
                if c < h - .03: o = g.uniform(-.0025, .0025); rows += [(c - .006, .965, o), (c, .925, o), (c + .006, .965, -o)]
            tilt = g.uniform(-.16, .16, 2); rows += [(h - .009, .965, 0.), (h, .9, 0.), (h - .004 * g.uniform(-1, 2), .55, 0.), (h - .006, .02, 0.)]; m = len(rows); P = np.zeros((13, m, 3))
            for k, (z, s, o) in enumerate(rows): xy = mid + (ring - mid) * s + o; P[:, k, :2] = xy; P[:, k, 2] = z + ((xy - mid) @ tilt if k >= m - 4 else 0)
            Z = np.array([r[0] for r in rows]); cr = np.array([c for c in cracks if c < h - .03] or [-9.])
            def paint(p, u, v, cr=cr, h=h): c = stone(p, u, np.clip(1 - (h - p[..., 2]) / .12, 0, 1)); d = np.abs(p[..., 2][..., None] + .004 * np.sin(u[..., None] * 30) - cr).min(-1); return c * (.4 + .6 * sstep(.001, .008, d))[..., None] * (.55 + .45 * sstep(0, .25, p[..., 2]))[..., None]
            b.hard.add(P[::-1], paint, .05, lambda p, u, v: fbm(p, 32, 3) * .9 + noise(p * np.array([1, 1, .25]), 70, 2) * .12)
    return b.build('basalt-columns', lambda p, n: tone(p, '#45423d'), sizes=(2048, 512, 256), bump=1.2, rough=.8)

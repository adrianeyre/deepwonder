"""Supporting Life for issue #351, the Arctic sea ice. S maps each model to the function that makes it, and UNIT says which side is 1 long."""
import math
import numpy as np
import lib
from lib import Model, curve, hexc, mix, sstep, fbm, cells, noise, plain
import body
from body import eye, frame
from species import between, slit_eye

PI = math.pi
S, UNIT = {}, {}


def life(name, unit='y'):
    def w(f): S[name] = f; UNIT[name] = unit; return f
    return w


class Body(body.Body):
    """When faces are merged, the numbers of the joints would be averaged too, and could then name a joint of another limb.
    So each point of a hard piece takes the joints of the point of that piece that was nearest to it before."""
    thin = 0  # 3 keeps only every third hard piece at the Low level, so that each one keeps its shape

    def trim(self, ob, faces):
        if self.thin and faces < 2000:
            import bmesh
            k = np.round(body.get(ob.data, 'field')[:, 0]).astype(int); m = bmesh.new(); m.from_mesh(ob.data); m.verts.ensure_lookup_table()
            bmesh.ops.delete(m, geom=[m.verts[i] for i in np.flatnonzero((k > 0) & (k % self.thin != 0))], context='VERTS'); m.to_mesh(ob.data); m.free()
        p0, w0, k0 = (body.coords(ob.data).astype(float), body.get(ob.data, 'own'), np.round(body.get(ob.data, 'field')[:, 0])); super().trim(ob, faces)
        p, w, k = (body.coords(ob.data).astype(float), body.get(ob.data, 'own'), np.round(body.get(ob.data, 'field')[:, 0]))
        for i in np.unique(k[k > 0]):
            a, b = np.flatnonzero(k == i), np.flatnonzero(k0 == i)
            for c in np.array_split(a, len(a) // 400 + 1): w[c] = w0[b[((p[c][:, None] - p0[b][None])**2).sum(-1).argmin(1)]]
        body.put(ob.data, 'own', w)


def full(c, p): return np.broadcast_to(hexc(c) if isinstance(c, str) else c, p.shape)


def cone(m, path, wide, high, paint, power=2., nu=18, nv=26, up=(0, 0, 1), share=.03):
    """A hard piece with its own width and height along a path, such as a bill or a spine. paint(p, t, a): t is along it, and a is round it from the top."""
    t, C, T, X, Z = frame(path, nv, up); w = np.maximum(curve(wide, t), 1e-4); h = np.maximum(curve(high or wide, t), 1e-4); a = np.linspace(0, 2 * PI, nu); e = 2 / power
    x = np.sign(np.sin(a)) * np.abs(np.sin(a))**e; z = np.sign(np.cos(a)) * np.abs(np.cos(a))**e
    m.add(C[None] + x[:, None, None] * X[None] * w[None, :, None] + z[:, None, None] * Z[None] * h[None, :, None], lambda p, u, v: paint(p, v, u), share, None, True); return m


def trunk(b, W, H, C, y0=.5, y1=-.5, nu=64, nv=120, tag='body', power=2.):
    """A body along the middle. Gives back a function for points on its surface, by how far along and the angle from the top."""
    s = np.linspace(0, 1, 40); b.loft(np.stack([0 * s, y0 + (y1 - y0) * s, curve(C, s)], -1), W, H, power=power, nu=nu, nv=nv, tag=tag); g = lambda t, k: float(curve(t, np.array([k]))[0])
    return lambda k, a, sink=0.: np.array([g(W, k) * math.sin(a) * (1 - sink), y0 + (y1 - y0) * k, g(H, k) * math.cos(a) * (1 - sink) + g(C, k)])


# --- seals ------------------------------------------------------------------------------------------------
def seal(name, coat, wide, high, line, skull, snout, pad, eyes, flip=(.1, .05), hind=.115, beard=None, extra=None, foot='#5b554d', nose=(.011, .006, .0075), relief=None):
    """A true seal: hind flippers that point backwards and scull from side to side, and short front flippers with claws.
    wide, high, line: tables along the body from the nose (0) to the root of the tail (1). skull, snout, pad: the middle (y, z) and the radii of
    the braincase, the muzzle and each whisker pad. eyes: (y, x, z, radius)."""
    b = Body(); t = np.linspace(0, 1, 40); path = [(0, .5 - .9 * k, z) for k, z in zip(t, curve(line, t))]; b.loft(path, wide, high, tag='body', nv=110, nu=48)
    b.ball((0, skull[0], skull[1]), skull[2], tag='head'); b.ball((0, snout[0], snout[1]), snout[2], tag='head'); front = pad[0] + pad[2][1]
    for sg in (1, -1):
        b.ball((sg * pad[2][0] * .82, pad[0], pad[1]), pad[2], tag='pad')
        s = f'{sg}'; root = np.array([sg * .068, .19, -.052]); out = np.array([sg * .75, -.45, -.5]); out /= np.linalg.norm(out)
        b.joint('arm' + s, root, (0, sg * .3, 1), amp=.12, bias=-sg * .35, rest=0, phase=PI / 2); b.joint('hand' + s, root + out * flip[0] * .45, (.3, sg, 0), 'arm' + s, amp=.18, phase=0)
        tip = root + out * flip[0] * 1.55; arm = [(.18, .42, 'arm' + s), (.5, .75, 'hand' + s)]
        b.loft([root - out * .03, root + out * flip[0] * .5, root + out * flip[0], tip], [(0, .03), (.4, flip[1] * .72), (.75, flip[1] * .8), (1, flip[1] * .35)], [(0, .026), (.4, .014), (1, .006)], move=arm, up=(sg * .35, -.3, 1), tag='flipper')
        for i in range(5):  # a claw on each finger
            side = np.cross(out, [sg * .35, -.3, 1]); side /= np.linalg.norm(side); c = root + out * flip[0] * (1.5 - .07 * abs(i - 1.5)) + side * (i - 2) * flip[1] * .26 * -sg
            b.hard.tube([c - out * .008, c + out * .010, c + out * .020 + np.array([0, 0, -.003])], [(0, .003), (.6, .0023), (1, .0004)], plain('#2a241e', '#4b4238', 90), nu=7, nv=7, share=.004)
        # Each hind flipper is a fan with a long toe at both edges.
        h = np.array([sg * .02, -.405, line[-1][1]]); b.joint('foot' + s, h, (0, 0, 1), amp=.32, phase=-2.2, rest=sg * .05); b.joint('toes' + s, h + [sg * .012, -.05, 0], (0, 0, 1), 'foot' + s, amp=.3, phase=-3.)
        b.loft([h + [0, .05, 0], h, h + [sg * .012, -.045, 0], h + [sg * .02, -.075, 0]], [(0, .016), (.5, .013), (1, .012)], [(0, .02), (.5, .018), (1, .026)], move=[(.25, .5, 'foot' + s), (.6, .95, 'toes' + s)], tag='flipper')
        for i in range(5):
            a = (i - 2) / 2; c = h + [sg * .014, -.055, 0]; e = c + np.array([sg * .02, -hind * (.62 + .38 * abs(a)**1.3), a * .062])
            b.loft([c, (c + e) / 2 + [sg * .004, 0, a * .006], e], [(0, .0085), (.6, .0062), (1, .0036)], [(0, .014), (.6, .017), (1, .008)], move=[(-2, -1, 'toes' + s)], tag='flipper', nu=14, nv=24)
        y, x, z, r = eyes; eye(b.hard, (sg * x, y, z), r, (sg * .8, .5, .3), '#241710', pupil=.7, white='#120e0c')
        if nose: b.hard.ball((sg * nose[0] * .55, front - .0012, snout[1] + snout[2][2] * .5), (nose[0] * .26, .003, nose[2] * .5), plain('#050404'), share=.006, nu=12, nv=8)
        g = np.random.default_rng(5); n, long, thick, curl = beard or (14, .04, .0006, .2)
        for i in range(n):
            k = i / max(1, n - 1); q = (i % 4) / 3; c = np.array([sg * pad[2][0] * (1. + .72 * q), pad[0] + pad[2][1] * (.7 - .8 * q), pad[1] + pad[2][2] * (.45 - 1.05 * k)]); d = np.array([sg, .25 - .3 * q, -.3 - .5 * k]) * g.uniform(.8, 1.1); d /= np.linalg.norm(d)
            b.hard.tube([c, c + d * long * .5, c + d * long * .85 + np.array([0, -.1, -.6]) * long * curl, c + d * long * .85 + np.array([-sg * .5 * curl, -.2, -1.2]) * long * curl], [(0, thick), (1, thick * .4)], plain('#e2dac8', '#b8ad98'), nu=5, nv=12, share=.004)
    if nose: b.ball((0, front - .003, snout[1] + snout[2][2] * .5), nose, tag='nose')
    b.loft([(0, -.4, line[-1][1]), (0, -.45, line[-1][1] - .004), (0, -.478, line[-1][1] - .008)], [(0, .014), (1, .006)], [(0, .012), (1, .005)], tag='tail')
    if extra: extra(b)
    def paint(p, n):
        c = coat(p, n); f, along = b.near(p, 'flipper'); on = 1 - sstep(1.1, 1.7, f); c = mix(c, hexc(foot) * (.75 + .5 * fbm(p, 60))[..., None], on * .6); x = np.abs(p[..., 0])
        # The mouth runs back under the pads, and there is a small ear hole behind each eye.
        lip = pad[1] - pad[2][2] * .75 + .25 * np.maximum(0, front - p[..., 1] - .008); c = mix(c, hexc('#1a1210'), np.exp(-((p[..., 2] - lip) / .0016)**2) * sstep(front - .062, front - .045, p[..., 1]) * .8)
        ear = np.hypot(p[..., 1] - (eyes[0] - .036), p[..., 2] - (eyes[2] - .003)) + 9 * np.maximum(0, .012 - x); c = mix(c, hexc('#1a1412'), 1 - sstep(.0018, .0032, ear))
        rim = np.sqrt((x - eyes[1])**2 + (p[..., 1] - eyes[0])**2 + (p[..., 2] - eyes[2])**2); c = mix(c, hexc('#15100e'), 1 - sstep(eyes[3] * 1.08, eyes[3] * 1.4, rim))
        if nose: d, _ = b.near(p, 'nose'); c = mix(c, hexc('#171210'), 1 - sstep(1.05, 1.35, d))
        return c
    return b.build(name, paint, voxel=.0032, soft=3, relief=relief or (lambda p, n: noise(p * np.array([1, .16, 1]), 330) * .4 + fbm(p, 30, 3, 3) * .3), bump=.7, rough=.5)


@life('bearded-seal')
def _():
    # Erignathus barbatus: a small, round head on a very large body, thick pale whiskers that curl when dry, and square front flippers.
    back, side, face = hexc('#625a4f'), hexc('#a1937e'), hexc('#8d6240')
    def coat(p, n):
        q = p * np.array([1, .45, 1]); c = mix(full(side, p), back, sstep(-.35, .75, n[..., 2] + (fbm(p, 5, 1) - .5) * .9)); c = mix(c, hexc('#4b4238'), sstep(.56, .68, fbm(q, 13, 7)) * .35 * sstep(-.2, .5, n[..., 2]))
        c = mix(c, hexc('#b9ab95'), sstep(.38, .44, p[..., 1]) * .5); c = mix(c, hexc('#54493d'), sstep(.012, .0, np.abs(p[..., 0])) * sstep(.38, .42, p[..., 1]) * sstep(.02, .045, p[..., 2]) * .6)
        c = mix(c, face, sstep(.44, .475, p[..., 1] + (fbm(p, 24, 4) - .5) * .05) * .35); return c * (.86 + .28 * fbm(p * np.array([1, .25, 1]), 110, 3, 2))[..., None]
    wide = [(0, .012), (.03, .022), (.07, .038), (.12, .046), (.17, .06), (.27, .104), (.42, .13), (.58, .124), (.75, .09), (.9, .044), (1, .025)]
    high = [(0, .01), (.03, .018), (.07, .032), (.12, .043), (.17, .058), (.27, .098), (.42, .117), (.58, .108), (.75, .075), (.9, .036), (1, .02)]
    return seal('bearded-seal', coat, wide, high, [(0, .008), (.05, .014), (.12, .016), (.25, .003), (.5, 0), (.8, -.012), (1, -.02)], (.427, .026, (.041, .045, .036)), (.47, .011, (.026, .027, .021)), (.482, .001, (.0175, .016, .0155)), (.45, .0272, .0378, .0082), flip=(.075, .054), beard=(26, .056, .0009, .42), nose=(.0095, .0055, .0065))


@life('harp-seal')
def _():
    # Pagophilus groenlandicus: an adult. Silvery white with a black face, and a dark saddle in the shape of a harp from the shoulders along both sides.
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; wob = fbm(p, 14, 3) - .5; fine = fbm(p, 46, 8) - .5; c = mix(full('#e6e2d6', p), hexc('#bdb9ae'), sstep(.1, 1, n[..., 2] + wob) * .6)
        a = np.arctan2(x, z + .02); mid = np.interp(y, [-.34, -.26, -.1, .06, .15, .21], [1.12, 1.2, 1.12, .82, .4, 0]); half = np.interp(y, [-.35, -.29, -.2, -.05, .07, .15, .21, .235], [-.4, .2, .34, .38, .42, .5, .4, -.9])
        c = mix(c, hexc('#26211f'), sstep(-.07, .05, half - np.abs(a - mid) + wob * .3 + fine * .14)); c = mix(c, hexc('#5d564d'), (1 - sstep(.18, .3, cells(p * np.array([1, .7, 1]), 21, 4))) * .55 * sstep(-.38, -.2, y) * (1 - sstep(.25, .32, y)))
        c = mix(c, hexc('#1f1b1a'), sstep(.408, .425, y + wob * .035 + fine * .012 - .25 * np.maximum(0, -z - .004))); return c * (.88 + .24 * fbm(p * np.array([1, .25, 1]), 110, 3, 2))[..., None]
    wide = [(0, .012), (.03, .024), (.07, .042), (.12, .05), (.17, .062), (.27, .098), (.42, .121), (.58, .115), (.75, .084), (.9, .042), (1, .024)]
    high = [(0, .01), (.03, .02), (.07, .036), (.12, .047), (.17, .06), (.27, .09), (.42, .106), (.58, .099), (.75, .071), (.9, .035), (1, .02)]
    return seal('harp-seal', coat, wide, high, [(0, .008), (.05, .014), (.12, .014), (.25, .002), (.5, 0), (.8, -.008), (1, -.012)], (.424, .022, (.047, .048, .041)), (.47, .008, (.029, .031, .022)), (.483, -.001, (.018, .017, .015)), (.45, .0296, .0335, .0112), flip=(.09, .046), hind=.12, nose=(.0088, .0055, .0068), foot='#8b857a')


@life('hooded-seal')
def _():
    # Cystophora cristata: an adult male. Its nose hangs over the mouth in a black bag that it can blow up. Silver-blue with large, ragged dark blotches.
    def hood(b):
        b.loft([(0, .405, .044), (0, .448, .058), (0, .489, .046), (0, .508, .012), (0, .5, -.024)], [(0, .012), (.25, .025), (.55, .031), (.8, .026), (1, .015)], [(0, .012), (.25, .02), (.55, .025), (.8, .022), (1, .014)], up=(0, 1, .3), tag='hood')
        for sg in (1, -1): b.hard.ball((sg * .008, .5105, -.024), (.004, .0045, .006), plain('#050404'), share=.006, nu=12, nv=8)
    def coat(p, n):
        y = p[..., 1]; q = p * np.array([1, .72, 1]); big = np.maximum(fbm(q, 11, 5), fbm(q + 3, 10, 17) - .02); small = fbm(p, 34, 9); c = mix(full('#c3c8c9', p), hexc('#8d969a'), sstep(-.2, .9, n[..., 2] + (fbm(p, 6, 2) - .5)))
        on = np.maximum(sstep(.545, .575, big), sstep(.58, .61, small) * sstep(-.02, .2, y)); c = mix(c, hexc('#23211f'), on * .95); c = mix(c, hexc('#191716'), sstep(.385, .405, y + (fbm(p, 20, 4) - .5) * .05)); return c * (.86 + .28 * fbm(p * np.array([1, .25, 1]), 110, 3, 2))[..., None]
    wide = [(0, .012), (.03, .026), (.07, .046), (.12, .056), (.17, .07), (.27, .108), (.42, .13), (.58, .122), (.75, .088), (.9, .044), (1, .026)]
    high = [(0, .01), (.03, .02), (.07, .04), (.12, .053), (.17, .068), (.27, .1), (.42, .116), (.58, .106), (.75, .076), (.9, .037), (1, .021)]
    return seal('hooded-seal', coat, wide, high, [(0, .002), (.05, .008), (.12, .01), (.25, .002), (.5, 0), (.8, -.01), (1, -.016)], (.416, .016, (.052, .052, .045)), (.455, .0, (.034, .036, .027)), (.474, -.012, (.022, .02, .016)), (.442, .0368, .028, .0098), flip=(.092, .05), hind=.12, extra=hood, nose=None, foot='#2e2b29')


# --- fish ---------------------------------------------------------------------------------------------------
def rays(inner, outer=None, n=16, dark=.4, edge=None, at=.9, bars=None, lead=None):
    """Paint for a fin with soft rays. edge: the colour of its rim. bars: (colour, how many, how much). lead: the colour of its front edge and how wide."""
    I, O = hexc(inner), hexc(outer or inner)
    def f(p, a, b):
        r = np.abs(np.sin((a + .01 * np.sin(b * 9)) * n * PI)); c = mix(np.broadcast_to(I, p.shape), O, sstep(.1, .85, b)); c = c * (1 - dark + dark * r**.45)[..., None]
        if bars: c = mix(c, hexc(bars[0]), sstep(.0, .25, np.sin((b + .05 * (fbm(p, 24, 6) - .5)) * bars[1] * 2 * PI) + (fbm(p, 40, 3) - .5) * 1.1) * bars[2])
        if edge: c = mix(c, hexc(edge), sstep(at, at + .05, b))
        if lead: c = mix(c, hexc(lead[0]), 1 - sstep(lead[1] * .7, lead[1], a))
        return c * (.88 + .24 * fbm(p, 60, 4))[..., None]
    return f


def ribs(n): return lambda p, u, v: np.abs(np.sin(v * n * PI))**.6 * .8 + fbm(p, 90, 3) * .2


@life('greenland-shark')
def _():
    # Somniosus microcephalus: a thick, heavy, cigar-shaped body, a short round snout, small low back fins, no anal fin, and tiny eyes that often carry a pale parasite.
    m = Model(); H, C = between([(0, .001), (.004, .015), (.014, .028), (.04, .044), (.1, .064), (.2, .083), (.33, .095), (.48, .091), (.62, .071), (.78, .043), (.92, .03), (1, .027)], [(0, -.001), (.004, -.012), (.014, -.021), (.04, -.033), (.1, -.055), (.2, -.079), (.33, -.095), (.5, -.088), (.64, -.058), (.8, -.03), (.92, -.022), (1, -.02)])
    W = [(0, .001), (.004, .02), (.014, .036), (.03, .049), (.06, .063), (.13, .078), (.25, .092), (.4, .093), (.55, .073), (.72, .043), (.88, .022), (1, .013)]
    gills = [(.182 + .0125 * i, 1.72 + .01 * i, 2.28 - .015 * i) for i in range(5)]
    def slits(s, a):
        a = np.minimum(a, 2 * PI - a); g = np.zeros(s.shape)
        for c, lo, hi in gills: g = np.maximum(g, np.exp(-((s - c - .005 * np.cos((a - lo) / (hi - lo) * PI - PI / 2)) / .0019)**2) * sstep(lo - .05, lo + .05, a) * (1 - sstep(hi - .05, hi + .05, a)))
        return g
    def mouth(p, a): x = np.abs(p[..., 0]); return np.exp(-(((.5 - p[..., 1]) - .062 - 9 * x**2) / .0026)**2) * (np.cos(a) < -.25) * (1 - sstep(.041, .047, x))
    def paint(p, s, a):
        n = fbm(p, 6, 2); k = np.cos(a); c = mix(full('#77736b', p), hexc('#56544f'), sstep(-.2, .9, k + (n - .5))); c = mix(c, hexc('#8d877c'), sstep(.5, .75, fbm(p, 9, 14)) * .5)
        c = c * (.93 + .14 * noise(np.stack([a * 1.6, s * 230, 0 * s], -1), 1, 6))[..., None]; c = mix(c, hexc('#bdb8ab'), (1 - sstep(.06, .24, cells(p * np.array([1, .7, 1.2]), 46, 7) + (fbm(p, 90, 5) - .5) * .25)) * .4); c = mix(c, hexc('#383632'), sstep(.6, .72, fbm(p, 17, 23)) * .45)
        x = np.abs(p[..., 0]); nose = np.exp(-(((.5 - p[..., 1] - .027) / .0035)**2 + ((x - .02) / .006)**2)) * (k < -.1); c = mix(c, hexc('#4a4742'), 1 - sstep(.0, .03, s)) ; return mix(c, hexc('#211e1c'), np.clip(slits(s, a) * .9 + mouth(p, a) * .9 + nose * .8, 0, 1)) * (.9 + .2 * fbm(p, 60, 4))[..., None]
    grid = lambda v: np.interp(v, np.linspace(0, 1, 120), .5 - .5 * np.cos(np.linspace(.02, PI - .02, 120)))
    m.body(W, H, C, paint, nu=64, nv=120, bump=lambda p, u, v: noise(p, 260) * .35 + fbm(p, 40, 3) * .3 + noise(np.stack([u * 8, grid(v) * 130, 0 * u], -1), 1, 6) * .25 - slits(grid(v), u * 2 * PI) * 2 - mouth(p, u * 2 * PI) * 2)
    f = rays('#625f58', '#4b4945', 1, 0, '#8d877c', .95); g = lambda h: [(0, h * .3), (.25, h * .8), (.5, h), (.75, h * .7), (1, h * .3)]
    m.fin(.42, .5, 0, g(.042), [(0, .02), (.5, .05), (1, .04)], f, thick=.012); m.fin(.735, .79, 0, g(.034), [(0, .015), (.5, .04), (1, .036)], f, thick=.01)
    m.fin(.262, .33, 1.98, [(0, .085), (.25, .125), (.55, .115), (.8, .07), (1, .03)], [(0, .05), (.4, .085), (1, .04)], f, mirror=True, thick=.012, out=2.0, sink=.3); m.fin(.66, .72, 2.4, [(0, .03), (.35, .056), (.7, .042), (1, .02)], [(0, .03), (1, .05)], f, mirror=True, thick=.009)
    m.tail(.955, .142, [(0, .15), (.08, .165), (.2, .155), (.35, .12), (.5, .1), (.64, .102), (.8, .118), (.9, .112), (1, .09)], f, thick=.014)
    c = m.surf(.083, 1.28, .05)
    for sg in (1, -1): m.ball(c * np.array([sg, 1, 1]), .0068, lambda p, v, u: mix(full('#5d6d5e', p), hexc('#0b0d0c'), 1 - sstep(.45, .6, np.hypot(p[..., 1] - c[1], p[..., 2] - c[2]) / .0068)), share=.02)
    e = c + np.array([.0045, 0, 0])
    m.tube([e, e + [.006, -.012, -.006], e + [.005, -.03, -.011]], [(0, .0011), (.4, .0016), (1, .0009)], plain('#d9d3b4', '#b7ad86', 60), nu=7, nv=12, share=.006)  # the parasite, on one eye
    return m.build('greenland-shark', 'skin', 140, .45, rough=.6)


@life('arctic-char')
def _():
    # Salvelinus alpinus, fresh from the sea: blue-green back, silver sides with pale pink spots, a flush of orange below, and a white front edge on the lower fins.
    m = Model(); H, C = between([(0, -.002), (.006, .01), (.015, .018), (.05, .035), (.1, .053), (.18, .074), (.3, .091), (.44, .093), (.6, .073), (.76, .047), (.88, .034), (1, .037)], [(0, -.003), (.006, -.012), (.015, -.018), (.05, -.036), (.1, -.054), (.18, -.075), (.32, -.093), (.48, -.088), (.62, -.068), (.76, -.043), (.88, -.032), (1, -.036)])
    W = [(0, .0006), (.005, .01), (.015, .018), (.06, .035), (.14, .046), (.26, .053), (.42, .053), (.6, .041), (.78, .023), (.9, .013), (1, .008)]
    grid = lambda v: np.interp(v, np.linspace(0, 1, 130), .5 - .5 * np.cos(np.linspace(.02, PI - .02, 130)))
    cover = lambda s, a: s - (.195 - .03 * ((np.minimum(a, 2 * PI - a) - 1.75) / 1.2)**2)
    line = lambda p: p[..., 2] + .002 + .13 * (.5 - p[..., 1])
    def gape(p, s): return np.exp(-(line(p) / .0018)**2) * (1 - sstep(.084, .092, s))
    def paint(p, s, u):
        a = np.minimum(u, 2 * PI - u); k = np.cos(u); n = fbm(p, 7, 2) - .5; body = sstep(-.003, .004, cover(s, u)); c = mix(full('#aeb8b7', p), hexc('#2f5058'), sstep(.12, .85, k + n * .4)); c = mix(c, hexc('#7f9da0'), np.exp(-((k - .4) / .22)**2) * .5)
        c = mix(c, hexc('#e59a72'), sstep(-.35, -.75, k + n * .35) * .75 * body); c = mix(c, hexc('#e6e1d6'), sstep(-.86, -.98, k) * .5); c = mix(c, hexc('#5d7073'), sstep(.93, .985, s + .02 * np.abs(np.sin(a * 1.)) ))
        spot = 1 - sstep(.17, .25, cells(p * np.array([.6, 1, 1]), 40, 9) + (fbm(p, 60, 8) - .5) * .12); c = mix(c, hexc('#f0cfc2'), spot * body * sstep(-.55, -.3, k) * (1 - sstep(.75, .95, k)) * .9); c = mix(c, hexc('#5d7d82'), np.exp(-((k - .06 - .1 * sstep(.6, .2, s)) / .018)**2) * body * .45)
        c = mix(c, hexc('#d9d3bd'), (1 - body) * sstep(.2, -.3, k) * .6); c = mix(c, hexc('#2f3f42'), np.exp(-(cover(s, u) / .003)**2) * sstep(.8, 1.3, a) * .7); inner = s - (.135 - .02 * ((a - 1.75) / .8)**2); c = mix(c, hexc('#7f8c8a'), np.exp(-(inner / .003)**2) * (a > 1) * (a < 2.5) * .5)
        return mix(c, hexc('#231f1d'), gape(p, s) * .95) * (.9 + .2 * fbm(p, 55, 4))[..., None]
    def relief(p, u, v):
        s = grid(v); q = np.stack([s * 95, u * 62 + .5 * (np.floor(s * 95) % 2), 0 * u], -1); d = np.hypot(q[..., 0] % 1 - .2, (q[..., 1] % 1 - .5) * 1.3); a = u * 2 * PI; return (1 - np.minimum(d, 1)) * .3 * sstep(0, .01, cover(s, a)) + fbm(p, 60, 3) * .12 - np.exp(-(cover(s, a) / .004)**2) * .8 * sstep(.7, 1.2, np.minimum(a, 2 * PI - a)) - gape(p, s) * 1.6
    m.body(W, H, C, paint, nu=64, nv=130, bump=relief); grey = rays('#6b7f80', '#55696b', 11, .45); red = lambda n: rays('#d98a66', '#c9674a', n, .4, lead=('#f7f3ea', .1))
    m.fin(.43, .545, 0, [(0, .03), (.12, .098), (.3, .092), (.6, .064), (1, .03)], [(0, .03), (.3, .05), (1, .05)], grey, thick=.006); m.fin(.805, .825, 0, [(0, .018), (.5, .03), (1, .012)], [(0, .02), (1, .03)], rays('#6b7f80', '#55696b', 1, 0), thick=.006)
    m.fin(.705, .785, PI, [(0, .025), (.12, .078), (.35, .068), (.7, .046), (1, .022)], [(0, .02), (.3, .045), (1, .04)], red(9), thick=.006); m.fin(.54, .575, 2.75, [(0, .07), (.3, .075), (1, .035)], [(0, .05), (1, .03)], red(8), mirror=True, thick=.006)
    m.fin(.205, .232, 2.3, [(0, .1), (.3, .108), (1, .05)], [(0, .075), (1, .03)], red(11), mirror=True, thick=.006, out=2.0); m.tail(.965, .108, [(0, .148), (.1, .14), (.3, .104), (.5, .088), (.7, .104), (.9, .14), (1, .148)], rays('#6b7f80', '#4f6264', 17, .45, '#a9b4b0', .95), thick=.006)
    slit_eye(m, .066, 1.18, .0125, '#a39a6a', '#2f3836', tall=.62, wide=.88, sink=.5)
    return m.build('arctic-char', 'skin', 60, .55, rough=.3)


@life('greenland-halibut')
def _():
    # Reinhardtius hippoglossoides: a long flatfish, dark on both sides. The left eye stops on the very edge of the head, and the wide jaws have strong teeth.
    # It lies with its right side up, so the edge with the back fin is on its left.
    m = Model(); edge = [(0, .0006), (.004, .014), (.012, .025), (.05, .052), (.1, .078), (.18, .118), (.3, .166), (.42, .18), (.56, .16), (.7, .108), (.82, .057), (.9, .04), (1, .043)]
    H = [(0, .0006), (.006, .009), (.03, .02), (.09, .034), (.2, .041), (.4, .043), (.6, .035), (.8, .02), (.92, .012), (1, .007)]
    grid = lambda v: np.interp(v, np.linspace(0, 1, 150), .5 - .5 * np.cos(np.linspace(.02, PI - .02, 150)))
    jaw = lambda p: p[..., 0] - .012 - .3 * (.5 - p[..., 1]); cover = lambda p: np.hypot((p[..., 1] - .36) / 1., (p[..., 0] - .0) / 1.35) - .098
    def gape(p): return np.exp(-(jaw(p) / .0026)**2) * sstep(.405, .412, p[..., 1])
    gill = lambda p: np.exp(-(cover(p) / .0035)**2) * (p[..., 1] < .345)
    def paint(p, s, u):
        up = np.cos(u); n = fbm(p, 7, 2) - .5; c = mix(full('#43372f', p), hexc('#241e1b'), sstep(-.1, .3, n)); c = mix(c, hexc('#6f5d50'), sstep(.5, .72, fbm(p, 16, 5)) * .5); c = mix(c, hexc('#7b7069'), sstep(.1, -.5, up) * .55)
        c = mix(c, hexc('#8d7b6b'), np.exp(-((p[..., 0] - .004 + .03 * sstep(.2, .3, p[..., 1])) / .0028)**2) * (p[..., 1] < .29) * .6); c = mix(c, hexc('#171210'), np.clip(gill(p) * .8 + gape(p) * .95, 0, 1))
        return c * (.86 + .28 * fbm(p, 60, 4))[..., None]
    def relief(p, u, v): s = grid(v); r = p * 95; q = np.hypot((r[..., 1] + .5 * (np.floor(r[..., 0]) % 2)) % 1 - .5, r[..., 0] % 1 - .5); return (1 - q) * .3 + fbm(p, 40, 3) * .25 - gill(p) * 1 - gape(p) * 2
    m.body(edge, H, [(0, 0), (.1, .004), (1, 0)], paint, nu=72, nv=150, bump=relief, power=1.75); f = rays('#3d322c', '#241e1c', 62, .55, '#54463c', .94)
    for ang, a0 in ((-PI / 2, .115), (PI / 2, .3)): m.foil(lambda a, ang=ang, a0=a0: m.surf(a0 + (.86 - a0) * a, ang, .06), [math.sin(ang), -.25, 0], [(0, .012), (.2, .036), (.5, .064), (.72, .058), (1, .008)], [(0, .01), (1, .03)], f, thick=.006, na=60, share=.13)
    m.tail(.965, .092, [(0, .152), (.12, .142), (.32, .118), (.5, .112), (.68, .118), (.88, .142), (1, .152)], rays('#453932', '#2a2321', 18, .5, '#6f5d50', .95), flat=True, thick=.007)
    for z, d, s in ((1, .5, .1), (-1, -.5, .085)): m.foil(lambda a, z=z: m.surf(.225 + .006 * a, (.35 if z > 0 else PI - .35) + .25 * a * z, .05), [.35, -1, .45 * z], [(0, s * .7), (.4, s), (1, s * .5)], [(0, 0), (1, 0)], rays('#3d322c', '#241e1c', 10, .5), thick=.005, share=.05)
    for c, out in ((m.surf(.082, .33, .02), (.1, .25, 1)), (m.surf(.098, -1.22, .02), (-.8, .2, .75))):  # the lower eye, and the one that is only half way round
        d = np.array(out, float); d /= np.linalg.norm(d); r = .0142; c = c - d * r * .45
        def look(p, v, u, c=c, d=d): q = (p - c) / r; k = q @ d; e = np.sqrt(np.maximum((q * q).sum(-1) - k * k, 0)); col = mix(full('#7d7146', p), hexc('#27201c'), sstep(.7, .86, e)); return mix(col, hexc('#08090a'), (1 - sstep(.6, .66, e)) * (k > 0))
        m.ball(c, r, look, nu=26, nv=20, share=.03)
    for i in range(9):  # teeth along the jaw
        y = .492 - .0085 * i; x = .012 + .3 * (.5 - y); s = .5 - y; z = float(curve(H, np.array([s]))[0]) * math.sqrt(max(0, 1 - (x / float(curve(edge, np.array([s]))[0]))**2)) * .82
        m.tube([(x - .003, y, z - .001), (x, y, z + .003), (x + .004 * (-1)**i, y, z + .0025)], [(0, .0013), (1, .0003)], plain('#e9e4d6'), nu=6, nv=6, share=.004)
    return m.build('greenland-halibut', 'skin', 60, .6, rough=.62)


@life('shorthorn-sculpin')
def _():
    # Myoxocephalus scorpius: a broad, spiny head with a huge mouth, large banded fans for side fins, and white spots on a dark orange belly.
    m = Model(); H, C = between([(0, -.002), (.005, .015), (.015, .03), (.05, .06), (.1, .094), (.16, .115), (.25, .128), (.35, .122), (.5, .09), (.68, .05), (.84, .03), (1, .03)], [(0, -.004), (.005, -.022), (.015, -.036), (.06, -.062), (.14, -.082), (.25, -.1), (.38, -.1), (.5, -.074), (.68, -.036), (.84, -.025), (1, -.029)])
    W = [(0, .001), (.004, .036), (.012, .062), (.05, .1), (.11, .134), (.18, .154), (.24, .148), (.32, .124), (.45, .086), (.6, .05), (.78, .026), (.92, .015), (1, .011)]
    grid = lambda v: np.interp(v, np.linspace(0, 1, 140), .5 - .5 * np.cos(np.linspace(.02, PI - .02, 140)))
    def lip(p): return p[..., 2] + .01 + .26 * np.clip(.5 - p[..., 1], 0, .2)
    def gape(p, s): return np.exp(-(lip(p) / .003)**2) * (1 - sstep(.125, .135, s))
    def paint(p, s, u):
        k = np.cos(u); n = fbm(p, 6, 2) - .5; c = mix(full('#5a4a34', p), hexc('#2c241c'), sstep(-.12, .2, fbm(p, 9, 3) - .5)); c = mix(c, hexc('#8f7a55'), sstep(.55, .7, fbm(p, 19, 6)) * .7)
        for at in (.27, .47, .66, .86): c = mix(c, hexc('#211a15'), (1 - sstep(.02, .055, np.abs(s - at + n * .1))) * sstep(-.5, .1, k) * .7)
        c = mix(c, hexc('#4a3a28'), sstep(.94, .99, s)); low = sstep(-.05, -.5, k + n * .5) * (1 - sstep(.9, .97, s)); c = mix(c, hexc('#b5672b'), low * .85); spot = 1 - sstep(.27, .37, cells(p * np.array([.7, .8, 1.1]), 24, 5) + (fbm(p, 50, 9) - .5) * .25); c = mix(c, hexc('#f3ead6'), spot * sstep(.1, -.2, k) * sstep(.17, .24, s)); c = mix(c, hexc('#e9dcc0'), sstep(-.8, -.95, k) * .8)
        c = mix(c, hexc('#d9b98a'), np.exp(-((lip(p) + .009) / .006)**2) * (1 - sstep(.1, .14, s)) * .75); return mix(c, hexc('#1a1210'), gape(p, s) * .95) * (.82 + .36 * fbm(p, 50, 4))[..., None]
    m.body(W, H, C, paint, nu=72, nv=140, bump=lambda p, u, v: (1 - np.minimum(cells(p, 34, 3), .7)) * .7 + fbm(p, 40, 3) * .5 - gape(p, grid(v)) * 2)
    band = lambda n, k: rays('#6f6250', '#8f7d60', n, .5, '#a8793c', .95, ('#1f1812', k, .85))
    def comb(n, h, low=.8): return [(0, h[0] * .3)] + [((i + .5 * j) / n + .02, float(np.interp((i + .5 * j) / n, np.linspace(0, 1, len(h)), h)) * (low if j else 1)) for i in range(n) for j in (0, 1)] + [(1.02, h[-1] * .3)]
    m.foil(lambda a: m.surf(.245 + .21 * a, 0, .1), [0, -.15, 1], comb(9, [.09, .118, .112, .08, .04]), [(0, .03), (1, .06)], band(9, 2.2), thick=.006, na=72, nb=12, share=.13)
    m.foil(lambda a: m.surf(.49 + .33 * a, 0, .1), [0, -.12, 1], comb(15, [.07, .108, .1, .075, .04], .92), [(0, .03), (1, .06)], band(15, 2.6), thick=.005, na=72, nb=12, share=.13)
    m.foil(lambda a: m.surf(.54 + .28 * a, PI, .1), [0, -.12, -1], comb(12, [.045, .072, .066, .045], .92), [(0, .03), (1, .05)], band(12, 2.4), thick=.005, na=60, nb=12, share=.1)
    for sg in (1, -1):
        base = lambda a, sg=sg: m.surf(.225 + .035 * a, 1.35 + 1.05 * a, .12) * np.array([sg, 1, 1]); way = lambda a, sg=sg: np.array([sg * (1.05 - .1 * a), -.75 + 1.1 * a, .3 - 1.05 * a])
        m.foil(base, way, comb(15, [.14, .23, .25, .23, .17, .11], .94), [(0, .03), (1, .0)], band(15, 3.2), thick=.005, na=72, nb=16, share=.18, curl=.015)
        cone(m, [m.surf(.27, 2.75, .1) * np.array([sg, 1, 1]), m.surf(.35, 2.72, -.12) * np.array([sg, 1, 1]), m.surf(.42, 2.7, -.12) * np.array([sg, 1, 1])], [(0, .012), (.6, .011), (1, .003)], [(0, .006), (1, .002)], band(4, 2), share=.04)
        horn = plain('#8a6f4a', '#4b3a28', 60); at = lambda s, a, k=.0: m.surf(s, a, k) * np.array([sg, 1, 1])
        for s, a, d, l, r in ((.165, 1.42, (.75, -.8, .15), .062, .0085), (.172, 1.66, (.8, -.6, -.2), .036, .0065), (.15, 2.0, (.7, .3, -.55), .026, .006), (.095, .5, (.25, -.35, 1), .024, .0075), (.175, .52, (.25, -.6, .9), .03, .0075), (.045, .42, (.2, -.2, 1), .018, .005)):
            d = np.array(d) * [sg, 1, 1]; d /= np.linalg.norm(d); c = at(s, a, .08); cone(m, [c, c + d * l * .55, c + d * l], [(0, r * 1.5), (.35, r), (1, .0006)], None, horn, nu=10, nv=12, share=.012)
        c = at(.088, .82, .05); cone(m, [c + [0, .024, 0], c, c - [0, .024, 0]], [(0, .004), (.3, .019), (.7, .019), (1, .004)], None, lambda p, t, a: full('#3a2e22', p) * (.8 + .4 * fbm(p, 60, 2))[..., None], share=.03)  # the ridge over the eye
        d = np.array([sg * .85, .2, .42]); d /= np.linalg.norm(d); c = c + d * .0085; r = .0165
        def look(p, v, u, c=c, d=d): q = (p - c) / r; k = q @ d; e = np.sqrt(np.maximum((q * q).sum(-1) - k * k, 0)); col = mix(full('#c98a3a', p) * (.7 + .6 * fbm(p, 120, 2))[..., None], hexc('#2b2018'), sstep(.78, .92, e)); return mix(col, hexc('#08090a'), (1 - sstep(.42, .48, e)) * (k > 0))
        m.ball(c, r, look, nu=26, nv=20, share=.03)
    m.tail(.965, .072, [(0, .13), (.2, .15), (.5, .158), (.8, .15), (1, .13)], band(12, 3), thick=.006, share=.12)
    return m.build('shorthorn-sculpin', 'warts', 60, .8, rough=.45)


# --- birds --------------------------------------------------------------------------------------------------
def feather(b, root, d, n, long, wide, paint, bend=0., tip=.3, weight=None, nu=5, nv=8, droop=0.):
    """One long feather: a thin, slightly arched blade with a rounded tip. paint(p, s, t): s is across it from -1 to 1, and t along it."""
    d = np.array(d, float); d /= np.linalg.norm(d); n = np.array(n, float); side = np.cross(d, n); side /= np.linalg.norm(side); n = np.cross(side, d); t = np.linspace(0, 1, nv)**.8; s = np.linspace(-1, 1, nu)
    w = wide * np.minimum(1, .7 + 1.2 * t) * np.sqrt(np.clip(1 - np.clip((t - 1 + tip) / tip, 0, 1)**2, 0, 1)) + wide * .03
    P = np.array(root)[None, None] + d * (long * t)[None, :, None] + side * (s[:, None] * w[None] + bend * long * t[None]**2)[..., None] - n * ((s[:, None]**2 * w[None] * .22) + droop * long * t[None]**2)[..., None]
    b.hard.add(P, lambda p, u, v: paint(p, u * 2 - 1, v), .01)
    if weight is not None: b.hard.parts[-1]['move'] = lambda p: np.broadcast_to(weight, (len(p), 3)).copy()


def quill(top, tip=None, at=.7, edge=None, inner=None, dark=.2):
    """Paint for a long feather: a pale shaft, fine barbs, a tip and an edge. inner: the colour of the half that points to the body."""
    T = hexc(top)
    def f(p, s, t):
        c = np.broadcast_to(T, p.shape)
        if inner: c = mix(c, hexc(inner), sstep(-.1, .35, s) * (1 - sstep(.75, .95, t)))
        if tip: c = mix(c, hexc(tip), sstep(at - .1, at + .1, t + .12 * np.abs(s)))
        if edge: c = mix(c, hexc(edge), sstep(.72, .9, np.maximum(np.abs(s), t)))
        c = c * (1 - dark + dark * noise(np.stack([s * 3 + t * 30, t * 90 - np.abs(s) * 8, 0 * s], -1), 1, 3))[..., None]; return mix(c, c * .55 + .02, (1 - sstep(.05, .12, np.abs(s))) * .7)
    return f


def tiles(p, s, k, rows, cols):
    """The rows of small feathers that lie over each other: 1 in the middle of each and 0 at its edge."""
    a = k * rows; y = a % 1; x = (s * cols + .5 * (np.floor(a) % 2)) % 1 - .5; return np.clip(1 - np.hypot(x * 1.7, y * .95), 0, 1)


def wing(b, sg, pts, chord, thick, angle, folds, above, below, n, long, wide, prim, under=0, roll=.1, amp=(.5, .35), first=.06, seat=.62, bend=0., rest=(0., 0.)):
    """A wing with two joints. pts: its front edge from the shoulder to the tip, on the right side. chord: how wide the part with small feathers is.
    angle: which way the feathers point there, from straight back (0) to straight out (pi / 2). folds: where along it each joint takes over.
    n: how many long feathers, and long and wide are their sizes. prim(k): the paint of the feather at k. above and below paint the small feathers."""
    K = np.linspace(0, 1, len(pts)); P_ = np.array(pts, float) * [sg, 1, 1]; lead = lambda s: np.stack([curve(list(zip(K, P_[:, i] * (sg if i == 0 else 1))), s) * (sg if i == 0 else 1) for i in range(3)], -1); key = f'{sg}'
    way = lambda s: np.stack([sg * np.sin(curve(angle, s)), -np.cos(curve(angle, s)), 0 * np.asarray(s, float)], -1); mid = lead(np.array([folds[1][0] * .5 + folds[1][1] * .5]))[0]; root = lead(np.array([0.]))[0] + [0, -.03, 0]
    hand = way(np.array([.75]))[0]; b.joint('wing' + key, root, (0, -sg, 0), amp=amp[0], bias=.06, rest=rest[0]); b.joint('hand' + key, mid, (0, -sg, 0), 'wing' + key, amp=amp[1], phase=-1., bias=-.05, rest=rest[1]); ramp = [(*folds[0], 'wing' + key), (*folds[1], 'hand' + key)]
    ns, na = 46, 26; s = np.linspace(0, 1, ns); a = np.linspace(0, 2 * PI, na); k = (1 - np.cos(a)) / 2; c = curve(chord, s); h = curve(thick, s); L, D = lead(s), way(s)
    P = L[None] + D[None] * ((k[:, None] - .1) * c[None])[..., None]; P[..., 2] += np.sin(a)[:, None] * (1 - .8 * k[:, None]) * h[None] + .25 * h[None] * np.sin(PI * k)[:, None]
    def coat(p, u, v): x = u * 2 * PI; q = (1 - np.cos(x)) / 2; return np.where((x < PI)[..., None], above(p, v, q), below(p, v, q))
    b.hard.add(P, coat, .3, bump=lambda p, u, v: tiles(p, v, (1 - np.cos(u * 2 * PI)) / 2, 7, 26) * .8 + noise(p, 200) * .2, closed_u=True); w = b.joints.weigh(np.broadcast_to(s, (na, ns)).ravel(), ramp); b.hard.parts[-1]['move'] = lambda p, w=w: w
    for i in range(n):
        k = first + (1 - first) * i / (n - 1); q = np.array([k]); at, d = lead(q)[0], way(q)[0]; m = np.array([0, 0, 1.]) + np.cross(d, [0, 0, 1.]) * roll * sg
        feather(b, at + d * (float(curve(chord, q)[0]) * seat - .02) + [0, 0, -float(curve(thick, q)[0]) * .12 - .0004 * (i % 3)], d, m, float(curve(long, q)[0]), float(curve(wide, q)[0]), prim(k), bend * sg, weight=b.joints.weigh(np.array([k]), ramp)[0])


def webbed(b, heel, d, up, long, colour, claw='#1a1715', joint=None, shin=None):
    """A foot with three toes joined by skin, and a leg if shin says where it comes from."""
    d = np.array(d, float); d /= np.linalg.norm(d); up = np.array(up, float); side = np.cross(d, up); side /= np.linalg.norm(side); up = np.cross(side, d); heel = np.array(heel, float); C = hexc(colour); n0 = len(b.hard.parts)
    skin = lambda p, t, a: C * (.75 + .4 * fbm(p, 90, 2))[..., None]
    if shin is not None: cone(b.hard, [np.array(shin), (np.array(shin) + heel) / 2, heel], [(0, long * .1), (1, long * .055)], None, skin, nu=8, nv=8, share=.01)
    tips = [heel + (d * math.cos(x) + side * math.sin(x)) * long * l for x, l in ((-.42, .92), (.02, 1.), (.42, .9))]
    for e in tips: cone(b.hard, [heel, (heel + e) / 2 + up * long * .03, e, e + (e - heel) * .07 - up * long * .03], [(0, long * .05), (.8, long * .034), (1, long * .006)], None, lambda p, t, a: mix(skin(p, t, a), hexc(claw), sstep(.9, .93, t)), nu=7, nv=12, share=.01)
    A = np.linspace(0, 1, 7); fan = []
    for x in np.linspace(0, 2, 13): i = min(int(x), 1); fan.append(heel[None] + ((tips[i] * (1 - x + i) + tips[i + 1] * (x - i)) - heel)[None] * (A * (.95 - .16 * math.sin((x - i) * PI)))[:, None])
    b.hard.add(np.array(fan), lambda p, u, v: C * (.62 + .3 * fbm(p, 60, 4))[..., None], .01)
    if joint:
        w = [0., b.joints.at(joint), 1.]
        for q in b.hard.parts[n0:]: q['move'] = lambda p: np.broadcast_to(w, (len(p), 3)).copy()


def down(p, n): return noise(p * np.array([1, .3, 1]), 240) * .4 + cells(p * np.array([1, .6, 1]), 60, 2) * .35


def split(b, mouth, half, tone='#0d0b0b'):
    """Wraps the paint of a bill, and adds the line between its halves."""
    return lambda p, t, a: mix(mouth(p, t, a), hexc(tone), np.exp(-((np.abs(a - .5 + (0 * t)) - .235) / half)**2) * (1 - sstep(.88, .97, t)))


def auk(name, W, H, C, bill, coat, above, below, prim, foot, eyes, tail='#1a1817', voxel=.0036):
    """A diving auk, as it flies under water: half-open wings that bend at the wrist, a straight body, and webbed feet that trail behind."""
    b = Body(); at = trunk(b, W, H, C, y0=.405, y1=-.37)
    path, bw, bh, paint = bill; cone(b.hard, path, bw, bh, split(b, paint, .012), nu=22, nv=30, share=.04)
    for i in range(12):  # a short, stiff tail
        x = (i - 5.5) / 5.5; feather(b, (x * .016, -.345, C[-1][1] + .004 - .004 * abs(x)), (x * .28, -1, .03), (x * .3, 0, 1), .115 - .022 * abs(x), .013, quill(tail))
    for sg in (1, -1):
        wing(b, sg, [(.045, .175, .022), (.13, .235, .03), (.215, .215, .026), (.3, .11, .016), (.345, .0, .008)], [(0, .125), (.35, .1), (.55, .07), (.8, .036), (1, .012)], [(0, .02), (.3, .015), (.6, .01), (1, .003)], [(0, .1), (.35, .2), (.55, .38), (.75, .52), (1, .48)], [(.04, .2), (.42, .6)], above, below, 25,
             [(0, .1), (.35, .12), (.55, .17), (.75, .22), (.9, .235), (1, .22)], [(0, .021), (.5, .021), (.8, .018), (1, .013)], prim, amp=(.6, .3), first=.16, bend=-.05)
        b.joint(f'foot{sg}', (sg * .032, -.33, -.03), (1, 0, 0), amp=.16, phase=sg * PI / 2); webbed(b, (sg * .036, -.385, -.034), (sg * .13, -1, -.06), (sg * .25, 0, 1), .125, foot, joint=f'foot{sg}', shin=(sg * .03, -.31, -.03))
        k, a, r, iris = eyes; c = at(k, a, 0) * [sg, 1, 1]; d = np.array([sg, .25, .2]); d /= np.linalg.norm(d); eye(b.hard, c - d * r * .5, r, d, iris, pupil=.75)
    return b.build(name, lambda p, n: coat(p, n) * (.88 + .24 * fbm(p * np.array([1, .35, 1]), 90, 3, 2))[..., None], voxel=voxel, soft=3, relief=down, bump=.6, rough=.62)


@life('thick-billed-murre')
def _():
    # Uria lomvia: black-brown above and white below, where the white runs up the throat to a sharp point. A thick, arched bill with a white line along the gape.
    W = [(0, .016), (.04, .033), (.09, .047), (.14, .052), (.2, .056), (.28, .074), (.4, .102), (.55, .112), (.7, .1), (.85, .064), (1, .024)]; H = [(0, .019), (.04, .038), (.09, .052), (.14, .055), (.2, .058), (.28, .076), (.4, .1), (.55, .107), (.7, .094), (.85, .06), (1, .022)]
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 40, 2) - .5; side = np.interp(y, [-.37, -.3, -.1, .1, .16, .2, .245, .26], [-.03, -.012, .0, .004, -.02, -.045, -.09, -.2]); c = mix(full('#e6e5de', p), hexc('#26211f'), sstep(-.006, .006, z - side + w * .02 + .1 * np.maximum(0, .03 - x) * (y > .16)))
        return mix(c, hexc('#3a2c24'), sstep(.24, .3, y) * .55 * sstep(.03, -.02, z))
    beak = lambda p, t, a: mix(mix(full('#1d1b1c', p), hexc('#5d5f60'), sstep(.75, 1, t) * .4), hexc('#dfe3e2'), np.exp(-((np.abs(a - .5) - .262) / .02)**2) * (1 - sstep(.42, .5, t)))
    dark = lambda p, s, k: mix(mix(full('#241f1d', p), hexc('#48403a'), sstep(.35, .0, tiles(p, s, k, 7, 26)) * .5), hexc('#efeee8'), sstep(.94, .97, k) * (1 - sstep(.45, .55, s)) * .0)
    pale = lambda p, s, k: mix(full('#e8e6df', p), hexc('#5a524c'), sstep(.55, .9, s + .3 * (1 - k)) * .8 + sstep(.4, .0, tiles(p, s, k, 6, 22)) * .12)
    def prim(k): return quill('#2a2422', '#f1efe8', .97, inner='#6d645d') if k < .5 else quill('#2a2422', '#191615', .8, inner='#6d645d')
    return auk('thick-billed-murre', W, H, [(0, .004), (.1, .012), (.2, .006), (.45, -.006), (1, .006)], ([(0, .37, .004), (0, .41, .004), (0, .46, .002), (0, .5, -.011)], [(0, .016), (.3, .0135), (.7, .0075), (1, .0008)], [(0, .02), (.3, .0185), (.65, .0125), (1, .001)], beak), coat, dark, pale, prim, '#3a3430', (.082, 1.18, .0085, '#2a1a12'))


@life('black-guillemot')
def _():
    # Cepphus grylle in summer: sooty black all over, with a large white oval on each wing, white under the wings, and bright red feet.
    W = [(0, .013), (.04, .031), (.09, .046), (.14, .05), (.2, .056), (.28, .08), (.4, .112), (.55, .122), (.7, .106), (.85, .066), (1, .024)]; H = [(0, .014), (.04, .034), (.09, .049), (.14, .052), (.2, .058), (.28, .08), (.4, .106), (.55, .113), (.7, .098), (.85, .061), (1, .022)]
    coat = lambda p, n: mix(full('#1b1a1b', p), hexc('#2b3533'), sstep(.0, .9, n[..., 2]) * sstep(.45, .7, fbm(p, 12, 4)) * .8)
    beak = lambda p, t, a: mix(full('#151415', p), hexc('#3c3d3e'), sstep(.7, 1, t) * .5)
    oval = lambda s, k, p: 1 - sstep(.92, 1.05, np.hypot((s - .27) / .235, (k - .52) / .4) + (fbm(p, 60, 4) - .5) * .12)
    dark = lambda p, s, k: mix(mix(full('#1c1a1a', p), hexc('#35312f'), sstep(.35, .0, tiles(p, s, k, 7, 26)) * .6), hexc('#f5f5f1') * (.88 + .12 * tiles(p, s, k, 7, 26))[..., None]**.4, oval(s, k, p))
    pale = lambda p, s, k: mix(full('#f0efea', p), hexc('#3b3633'), np.maximum(sstep(.82, .95, s), (1 - sstep(.06, .16, k)) * .8))
    return auk('black-guillemot', W, H, [(0, .0), (.1, .01), (.2, .004), (.45, -.006), (1, .006)], ([(0, .37, .0), (0, .41, .0), (0, .46, -.001), (0, .5, -.007)], [(0, .013), (.3, .0095), (.7, .0055), (1, .0007)], [(0, .014), (.3, .0105), (.7, .007), (1, .001)], beak), coat, dark, pale, lambda k: quill('#1f1c1b', '#141212', .85, inner='#5f5955'), '#d8281f', (.08, 1.15, .0088, '#1d1310'))


@life('northern-fulmar')
def _():
    # Fulmarus glacialis, light form: a thick neck, a stubby bill of separate plates with a tube on top, and stiff, narrow grey wings with a pale patch near the tip.
    b = Body(); W = [(0, .024), (.04, .048), (.09, .062), (.15, .068), (.24, .083), (.38, .108), (.52, .112), (.68, .096), (.85, .066), (1, .036)]; H = [(0, .026), (.04, .05), (.09, .064), (.15, .068), (.24, .08), (.38, .099), (.52, .1), (.68, .08), (.85, .048), (1, .018)]; at = trunk(b, W, H, [(0, .0), (.1, .012), (.25, .004), (.5, -.01), (1, .008)], y0=.425, y1=-.35)
    def bill(p, t, a):
        c = mix(full('#8f9a8e', p), hexc('#d9b35a'), sstep(.56, .68, t)); c = mix(c, hexc('#c9b878'), (np.abs(a - .5) < .2) * .6); c = mix(c, hexc('#3d443f'), np.exp(-((t - .6) / .018)**2) * .8); c = mix(c, hexc('#3d443f'), np.exp(-((np.abs(a - .5) - .36) / .02)**2) * (t < .6) * .6); return c
    cone(b.hard, [(0, .395, .001), (0, .43, .001), (0, .468, .0), (0, .492, -.006), (0, .5, -.021)], [(0, .023), (.35, .0185), (.65, .0155), (.85, .011), (1, .002)], [(0, .024), (.35, .02), (.62, .015), (.82, .0145), (1, .002)], split(b, bill, .012, '#2d2f2c'), nu=24, nv=36, share=.05)
    cone(b.hard, [(0, .415, .017), (0, .44, .021), (0, .459, .017)], [(0, .0095), (.7, .0095), (1, .008)], [(0, .008), (.7, .0085), (1, .0065)], lambda p, t, a: mix(full('#77827b', p), hexc('#1c1e1c'), sstep(.93, .97, t)), nu=16, nv=14, share=.02)  # the tube
    for i in range(14): x = (i - 6.5) / 6.5; feather(b, (x * .034, -.31, .008 - .004 * abs(x)), (x * .42, -1, .02), (x * .2, 0, 1), .19 - .035 * x * x, .023, quill('#a9b1b4', '#bcc2c3', .8))
    for sg in (1, -1):
        smooth = lambda p, s, k: mix(mix(mix(full('#737d83', p), hexc('#525b61'), sstep(.3, .0, tiles(p, s, k, 7, 30)) * .55), hexc('#525b61'), sstep(.6, .95, s) * .7), hexc('#c3c8c7'), np.exp(-((s - .74) / .07)**2) * sstep(.35, .7, k) * .8)
        under = lambda p, s, k: mix(full('#eceeed', p), hexc('#767f84'), np.maximum((1 - sstep(.05, .13, k)) * .75, sstep(.88, 1., s) * .6))
        prim = lambda k: quill('#626b71', '#33393d', .72 if k > .6 else .8, inner='#c9cdcb' if .62 < k < .86 else '#959da0')
        wing(b, sg, [(.05, .15, .035), (.25, .215, .065), (.47, .225, .075), (.76, .135, .07), (1.04, -.03, .055)], [(0, .16), (.25, .125), (.45, .095), (.7, .06), (1, .018)], [(0, .026), (.25, .02), (.45, .015), (.75, .008), (1, .003)], [(0, .0), (.35, .05), (.5, .25), (.7, .72), (.88, .98), (1, 1.08)], [(.02, .14), (.38, .54)], smooth, under, 30,
             [(0, .1), (.3, .115), (.5, .14), (.7, .2), (.9, .225), (1, .2)], [(0, .034), (.5, .033), (.8, .028), (1, .016)], prim, amp=(.42, .28), first=.07, bend=-.04)
        c = at(.105, 1.16, 0) * [sg, 1, 1]; d = np.array([sg, .3, .15]); d /= np.linalg.norm(d); eye(b.hard, c - d * .0045, .0105, d, '#1c1310', pupil=.8)
        webbed(b, (sg * .035, -.31, -.028), (sg * .06, -1, .02), (0, 0, 1), .085, '#a9a596', shin=(sg * .035, -.25, -.03))
    def coat(p, n):
        y, z = p[..., 1], p[..., 2]; w = fbm(p, 22, 2) - .5; c = mix(full('#e6e6e2', p), hexc('#737d83'), sstep(.15, .0, y + w * .1) * sstep(.022, .05, z + w * .03)); e = at(.09, 1.16); return mix(c, hexc('#5a6063'), np.exp(-(((y - e[1] - .014) / .012)**2 + ((z - e[2] + .001) / .008)**2)) * .75)
    return b.build('northern-fulmar', lambda p, n: coat(p, n) * (.9 + .2 * fbm(p * np.array([1, .35, 1]), 90, 3, 2))[..., None], voxel=.004, soft=3, relief=down, bump=.55, rough=.65)


@life('arctic-tern')
def _():
    # Sterna paradisaea in summer: a black cap down to the eye, a blood-red bill, pale grey wings you can almost see through, and a deeply forked tail with long streamers.
    b = Body(); W = [(0, .012), (.05, .026), (.11, .035), (.18, .036), (.28, .045), (.42, .056), (.58, .054), (.75, .038), (.9, .022), (1, .012)]; H = [(0, .013), (.05, .028), (.11, .036), (.18, .037), (.28, .046), (.42, .054), (.58, .05), (.75, .034), (.9, .019), (1, .01)]; at = trunk(b, W, H, [(0, .0), (.1, .008), (.25, .002), (.45, -.005), (1, .008)], y0=.405, y1=-.13)
    red = lambda p, t, a: mix(full('#b3121b', p), hexc('#7d0d14'), sstep(.7, 1, t) * .5); cone(b.hard, [(0, .38, .0), (0, .41, .0), (0, .46, -.001), (0, .5, -.007)], [(0, .0105), (.3, .0075), (.7, .0042), (1, .0006)], [(0, .012), (.3, .0095), (.7, .006), (1, .0008)], split(b, red, .014, '#3d060a'), nu=18, nv=26, share=.03)
    for i in range(6):
        k = i / 5
        for sg in (1, -1): feather(b, (sg * (.004 + .009 * k), -.11, .008 - .002 * k), (sg * (.06 + .2 * k**1.2), -1, .02), (0, 0, 1), .11 + .1 * k + .17 * k**5, .0125 - .005 * k**3, quill('#e6e9ea', '#a9b1b6' if k > .9 else None, .3), bend=sg * .03 * k, tip=.3 if k < .9 else .8, nv=9)
    for sg in (1, -1):
        smooth = lambda p, s, k: mix(full('#828d95', p), hexc('#68737b'), sstep(.3, .0, tiles(p, s, k, 6, 30)) * .4)
        under = lambda p, s, k: full('#e3e7e8', p)
        prim = lambda k: quill('#8c969d', '#3d4348' if k > .55 else '#dfe3e5', .93 if k > .55 else .8, inner='#d3d9dc')
        wing(b, sg, [(.028, .175, .02), (.16, .245, .05), (.36, .26, .065), (.7, .13, .06), (.98, -.05, .045)], [(0, .1), (.25, .075), (.42, .055), (.7, .032), (1, .01)], [(0, .014), (.25, .011), (.45, .009), (.75, .005), (1, .002)], [(0, .0), (.3, .04), (.42, .22), (.65, .72), (.85, .98), (1, 1.05)], [(.02, .12), (.32, .48)], smooth, under, 28,
             [(0, .085), (.3, .1), (.45, .13), (.7, .21), (.9, .25), (1, .23)], [(0, .03), (.5, .028), (.8, .023), (1, .0125)], prim, amp=(.55, .38), first=.07, bend=-.05)
        c = at(.125, 1.05, 0) * [sg, 1, 1]; d = np.array([sg, .3, .15]); d /= np.linalg.norm(d); eye(b.hard, c - d * .0032, .0068, d, '#140d0b', pupil=.85)
        webbed(b, (sg * .014, -.1, -.014), (sg * .05, -1, .03), (0, 0, 1), .035, '#c21f22', shin=(sg * .014, -.06, -.02))
    def coat(p, n):
        y, z = p[..., 1], p[..., 2]; w = fbm(p, 60, 2) - .5; c = mix(full('#adb6bc', p), hexc('#7b868d'), sstep(-.1, .5, n[..., 2]) * sstep(.23, .15, y)); c = mix(c, hexc('#eceeee'), np.maximum(sstep(-.03, -.07, y), sstep(.24, .28, y)))
        low = np.interp(y, [.19, .23, .27, .31, .345, .38, .41], [.05, .034, .018, .007, .003, .002, .003]); return mix(c, hexc('#171516'), sstep(-.0016, .0016, z - low + w * .004) * sstep(.19, .21, y))
    return b.build('arctic-tern', lambda p, n: coat(p, n) * (.92 + .16 * fbm(p * np.array([1, .35, 1]), 90, 3, 2))[..., None], voxel=.0028, soft=3, relief=down, bump=.5, rough=.65)


@life('king-eider')
def _():
    # Somateria spectabilis, the drake in spring, afloat: a blue-grey crown, green cheeks, an orange knob with a black edge over a red bill, a pink-cream breast, and two small black sails on its back.
    b = Body(); s = np.linspace(0, 1, 30); W = [(0, .05), (.06, .105), (.16, .152), (.32, .182), (.5, .186), (.68, .165), (.84, .115), (1, .04)]; H = [(0, .05), (.06, .092), (.16, .124), (.32, .14), (.5, .138), (.68, .118), (.84, .08), (1, .024)]; C = [(0, .005), (.16, -.004), (.5, -.004), (.8, .02), (1, .05)]
    b.loft(np.stack([0 * s, .3 - .69 * s, curve(C, s)], -1), W, H, tag='body', nu=60, nv=90)
    neck = [(0, .17, .02), (0, .245, .085), (0, .28, .15), (0, .29, .2)]; b.joint('neck', (0, .24, .08), (1, 0, 0), amp=.07, freq=2, phase=.4, rest=.05); b.joint('head', (0, .285, .175), (1, 0, 0), 'neck', amp=.09, freq=2, phase=-1.); up = [(.15, .45, 'neck'), (.7, .95, 'head')]; hd = [(-2, -1, 'head')]
    b.loft(neck, [(0, .13), (.3, .108), (.65, .074), (1, .064)], [(0, .13), (.3, .108), (.65, .078), (1, .072)], move=up, up=(0, 1, 0), tag='neck'); b.ball((0, .292, .217), (.066, .088, .072), move='head', tag='head'); b.ball((0, .262, .192), (.058, .07, .07), move='head', tag='head'); b.loft([(0, .31, .207), (0, .36, .197), (0, .398, .189)], [(0, .05), (.6, .037), (1, .025)], [(0, .056), (.6, .044), (1, .03)], move=hd, tag='head')
    n0 = len(b.hard.parts)
    def red(p, t, a): return mix(mix(full('#d8452f', p), hexc('#f08a6a'), np.exp(-((a - .0) / .1)**2) * .4), hexc('#f3e6dc'), sstep(.9, .97, t) * .9)
    cone(b.hard, [(0, .372, .19), (0, .42, .18), (0, .458, .167), (0, .484, .16)], [(0, .029), (.4, .026), (.75, .0255), (.93, .019), (1, .002)], [(0, .032), (.4, .025), (.75, .0155), (1, .002)], split(b, red, .014, '#5d1a12'), nu=26, nv=30, share=.05)
    for sg in (1, -1):  # the knob is made of two lobes with a groove between them
        c0 = np.array([sg * .0125, .388, .224]); r = np.array([.0225, .043, .047])
        def lobe(p, a, v, c0=c0, r=r): q = (p - c0) / r; rim = np.maximum(sstep(-.38, -.5, q[..., 1] - .25 * q[..., 2]), sstep(.8, .9, q[..., 2] + .1 * q[..., 1])); return mix(mix(full('#e98f16', p), hexc('#d9601a'), sstep(.1, -.8, q[..., 2])), hexc('#141113'), rim)
        b.hard.ball(c0, r, lobe, nu=30, nv=24, share=.04)
        d = np.array([sg, .22, .12]); d /= np.linalg.norm(d); eye(b.hard, np.array([sg * .0545, .325, .228]) - d * .003, .0092, d, '#2a1a12', pupil=.75)
    for q in b.hard.parts[n0:]: q['move'] = lambda p, w=[0., 2., 1.]: np.broadcast_to(w, (len(p), 3)).copy()
    black = quill('#1d1a1a', '#0f0d0e', .8); brown = quill('#2b2422', '#171313', .8)
    for sg in (1, -1):
        # The folded wing is a shield of small feathers, with the long ones under it reaching the tail.
        ns, na = 40, 16; k = np.linspace(0, 1, ns); a = np.linspace(-.72, .62, na); y = .2 - .5 * k; wd = curve([(0, .06), (.2, .148), (.5, .172), (.8, .14), (1, .075)], k) + .012; hg = curve([(0, .06), (.2, .1), (.5, .112), (.8, .092), (1, .05)], k); zc = curve([(0, .02), (.5, .02), (1, .045)], k)
        lift = np.cos(a / .72 * PI / 2 * .98)[:, None]**.5 * .012; an = 1.12 - a[:, None] * (.9 * np.sin(PI * np.clip(k * .9 + .08, 0, 1))**.6)[None]; P = np.stack([sg * (wd[None] + lift) * np.sin(an), np.broadcast_to(y, (na, ns)), zc[None] + (hg[None] + lift) * np.cos(an)], -1)
        def shield(p, u, v): t = tiles(p, u * .5, v, 9, 9); c = mix(full('#1c1919', p), hexc('#3a3230'), sstep(.35, 0, t) * .7); white = np.exp(-(((v - .36) / .25)**4 + ((u - .47 + .22 * (v - .36)) / .13)**4)); return mix(c, hexc('#e6e4de'), white * .97)
        b.hard.add(P, shield, .15, bump=lambda p, u, v: tiles(p, u * .5, v, 9, 9))
        for i in range(8): t = i / 7; feather(b, (sg * (.135 - .02 * t), -.12 - .1 * t, .1 - .055 * t), (-sg * (.12 + .16 * t), -1, -.02 + .1 * t), (sg * (.35 + .4 * t), 0, 1), .23 - .05 * t, .02, brown if i % 2 else black, bend=-sg * .06)
        # A sail: one long feather on the shoulder that stands up in a point.
        x = np.linspace(0, 1, 12); w = np.linspace(-1, 1, 5); base = np.array([sg * .075, -.045, .118]); Q = base + np.stack([sg * (.012 * x[None] + 0 * w[:, None]), -.035 * x[None] + w[:, None] * .03 * (1 - x[None])**.8 - .03 * x[None]**2, .056 * x[None]**1. + 0 * w[:, None]], -1); b.hard.add(Q, lambda p, u, v: black(p, u * 2 - 1, v), .02)
        for i in range(5): t = i / 4; feather(b, (sg * (.05 + .035 * t), .06 - .05 * t, .124 - .008 * t), (sg * .14, -1, -.03), (sg * .35, 0, 1), .19, .026, black, bend=sg * .05)
        b.joint(f'leg{sg}', (sg * .07, -.1, -.11), (1, 0, 0), amp=.5, phase=0 if sg > 0 else PI, bias=.1); webbed(b, (sg * .072, -.15, -.165), (sg * .15, -1, -.35), (0, .3, 1), .13, '#c98a3a', joint=f'leg{sg}', shin=(sg * .07, -.08, -.1))
    for i in range(14): x = (i - 6.5) / 6.5; feather(b, (x * .035, -.345, .05 - .006 * abs(x)), (x * .3, -1, .14), (x * .3, 0, 1), .15 - .035 * abs(x), .019, black)
    def coat(p, n):
        x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; w = fbm(p, 26, 2) - .5; c = full('#1b1818', p); breast = sstep(.115, .135, y + w * .025 - .2 * np.maximum(0, -z - .02)); c = mix(c, mix(full('#e8ab84', p), hexc('#eccfb4'), sstep(.03, .13, z)), breast)
        c = mix(c, hexc('#e9e7e1'), np.exp(-(((y + .235) / .05)**2 + ((z + .0) / .042)**2)**2) * sstep(.05, .08, x))  # the white patch in front of the tail
        c = mix(c, hexc('#e9e5dd'), sstep(.07, .13, z) * (y > .1)); on = sstep(.2, .23, z + .055) * (y > .1)
        # The crown and nape are blue-grey. A thin black line parts them from the pale green cheek.
        edge = np.interp(y, [.16, .215, .25, .29, .33, .37, .4], [.1, .13, .168, .207, .227, .235, .238]); crown = sstep(-.003, .003, z - edge + w * .003); head = np.clip(on, 0, 1)
        cheek = mix(full('#e4e8de', p), hexc('#62ad70'), np.exp(-(((y - .3) / .035)**2 + ((z - .2) / .026)**2)) * .95); c = mix(c, cheek, head); c = mix(c, mix(full('#7690a8', p), hexc('#587490'), sstep(.0, -1, n[..., 1])), np.maximum(crown * (z > .1), 0) * sstep(.14, .16, z) * (1 - sstep(.37, .38, y))); c = mix(c, hexc('#1a1b1c'), np.exp(-((z - edge + .0022) / .0019)**2) * (y > .235) * (y < .31) * .75)
        c = mix(c, hexc('#141113'), np.exp(-(((y - .362) / .0055)**4)) * sstep(.178, .186, z) * (y > .3)); return mix(c, hexc('#e9875a'), sstep(.386, .394, y) * sstep(.145, .165, z))
    return b.build('king-eider', lambda p, n: coat(p, n) * (.9 + .2 * fbm(p * np.array([1, .35, 1]), 90, 3, 2))[..., None], voxel=.0042, soft=3, relief=down, bump=.5, rough=.6)


# --- small, glassy drifters -----------------------------------------------------------------------------------
HARD = dict(paint=lambda p, n: full('#c9c4c8', p), relief=lambda p, n: 0 * p[..., 0])  # a Body that has only hard pieces


def web(b, grid, paint, joints, key):
    """A soft, thin wing of an animal without bones. grid: points by (across, along). joints: [(t0, t1, joint)] along it."""
    b.hard.add(grid, paint, .1); t = np.broadcast_to(np.linspace(0, 1, grid.shape[1]), grid.shape[:2]).ravel(); w = b.joints.weigh(t, joints); b.hard.parts[-1]['move'] = lambda p: w


def lobe(t, root, wide, at):
    """Half the width of a soft wing along its length: it widens from the root, and has a round end."""
    return np.where(t < at, root + (wide - root) * sstep(0, at, t), wide * np.sqrt(np.clip(1 - ((t - at) / (1 - at))**2, .0004, 1)))


@life('sea-angel', 'z')
def _():
    # Clione limacina, upright as it swims: a clear body that ends in a red point, orange insides, a round head with two short horns, and two small wings that row.
    b = Body(); s = np.linspace(0, 1, 40); z = .34 - .84 * s; path = np.stack([0 * s, .008 * np.sin(s * 5), z], -1)
    b.loft(path, [(0, .052), (.05, .062), (.12, .085), (.25, .1), (.4, .104), (.6, .084), (.8, .046), (1, .005)], [(0, .046), (.05, .055), (.12, .072), (.25, .088), (.4, .092), (.6, .074), (.8, .041), (1, .005)], up=(0, 1, 0), tag='body', nu=48, nv=90)
    b.loft([(0, 0, .3), (0, 0, .36), (0, 0, .4)], [(0, .055), (.5, .046), (1, .05)], up=(0, 1, 0), tag='neck')
    for sg in (1, -1):
        b.ball((sg * .029, 0, .41), (.049, .05, .052), tag='head'); b.loft([(sg * .04, .0, .43), (sg * .062, .0, .468), (sg * .068, -.002, .5)], [(0, .02), (.5, .012), (1, .002)], up=(0, 1, 0), tag='horn'); b.ball((sg * .022, .044, .315), (.02, .012, .032), tag='foot')
        j = f'{sg}'; root = np.array([sg * .06, -.005, .245]); b.joint('w' + j, root, (0, -sg, .5 * sg), amp=.75, bias=.1, rest=-.4); b.joint('t' + j, root + [sg * .11, 0, .01], (0, -sg, .7 * sg), 'w' + j, amp=.55, phase=-1.1, rest=-.3)
        t = np.sin(np.linspace(0, PI / 2, 22)); a = np.linspace(-1, 1, 11); half = lobe(t, .036, .092, .62); mid = curve([(0, .0), (.5, .012), (1, .03)], t)
        G = root + np.stack([sg * (-.012 + .25 * t)[None] - sg * .02 * (a[:, None]**2) * t[None], -.012 * t[None] * a[:, None] - .012 * np.sin(t * PI)[None], mid[None] + a[:, None] * half[None]], -1)
        def fin(p, u, v): r = np.abs(np.sin(v * 24 + 1.5 * np.abs(u - .5))) * np.abs(np.sin(u * 32)); return mix(mix(full('#cfe0ea', p), hexc('#f4fbff'), r**.5 * .6), hexc('#f0b8a8'), (1 - sstep(.0, .22, v)) * .6)
        web(b, G, fin, [(.02, .22, 'w' + j), (.42, .75, 't' + j)], j)
    def paint(p, n):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = fbm(p, 14, 3) - .5; c = mix(full('#c3d9e6', p), hexc('#eef8fd'), sstep(.4, .7, fbm(p * np.array([1, 1, .2]), 60, 2)) * .5); c = c * (.94 + .1 * np.abs(np.sin(np.arctan2(x, y) * 7)))[..., None]
        gut = np.hypot(x / .076, (z - .105 + .01 * np.sin(x * 40)) / .125); c = mix(c, mix(full('#ee8a3c', p), hexc('#d9522c'), sstep(-.02, .2, z)), 1 - sstep(.78, 1.05, gut + w * .3)); c = mix(c, hexc('#5a2a26'), (1 - sstep(.6, 1., np.hypot((x + .01) / .042, (z - .15) / .045) + w * .4)) * .75)
        c = mix(c, hexc('#e8483a'), (1 - sstep(.65, 1.05, np.hypot(x / .062, (z - .405) / .055) + w * .3)) * .9); c = mix(c, hexc('#ea7a55'), (1 - sstep(.5, 1.1, np.hypot(x / .03, (z - .33) / .05))) * .7)
        return mix(c, hexc('#d3301f'), sstep(-.33, -.42, z + w * .06) * .95)
    return b.build('sea-angel', paint, voxel=.0045, soft=4, relief=lambda p, n: fbm(p, 30, 3) * .4, bump=.35, rough=.14)


@life('sea-butterfly', 'x')
def _():
    # Limacina helicina: a sea snail with a thin, glassy, coiled shell with fine ribs. Its foot has become two broad wings, dark at the base.
    b = Body(); turns = 3.6; f = np.linspace(0, 1, 150); a = np.linspace(0, 2 * PI, 26); th = f * turns * 2 * PI; R = .158 * np.exp((f - 1) * turns * math.log(1.95)); c0 = np.array([0, 0, -.12]); end = th[-1] - 1.25
    ph = th - end; O = np.stack([.045 * np.exp((f - 1) * 3.2) * 0 + .062 * (1 - f)**1.2 * -1 + 0 * f, np.sin(ph) * R, np.cos(ph) * R], -1); out = np.stack([0 * f, np.sin(ph), np.cos(ph)], -1); tr = R * .62
    P = c0 + O[None] + (np.cos(a)[:, None, None] * out[None] * tr[None, :, None] + np.sin(a)[:, None, None] * np.array([1., 0, 0]) * (tr * .98)[None, :, None])
    def shell(p, u, v):
        rib = np.abs(np.sin(v**2.4 * 240)); c = mix(full('#85708f', p), hexc('#4a2c46'), sstep(.35, .7, fbm(p, 7, 2)) * .7); c = mix(c, hexc('#e9e3f3'), sstep(.7, 1, rib) * .22); c = mix(c, hexc('#f1ecf6'), np.exp(-((np.abs(u - .5) - .5) / .04)**2) * .4)
        c = mix(c, hexc('#3a2030'), sstep(.25, .6, v) * (1 - sstep(.72, .9, v)) * .45); return mix(c, hexc('#dcd9ee'), sstep(.985, 1, v) * .5)
    b.hard.add(P, shell, .5, bump=lambda p, u, v: np.abs(np.sin(v**2.4 * 240))**.7 * .5, closed_u=True); mouth = c0 + O[-1]; o = mouth + [0, .02, .03]
    dark = lambda p, x, y: mix(full('#43203a', p), hexc('#7d4460'), fbm(p, 24, 3)); b.hard.ball(o + [0, .004, .02], (.078, .058, .082), dark, nu=24, nv=18, share=.08)
    for sg in (1, -1):
        j = f'{sg}'; root = o + [sg * .02, .01, .045]; b.joint('w' + j, root, (0, -sg, 0), amp=.6, bias=.1, rest=.5); b.joint('t' + j, root + [sg * .2, 0, .1], (0, -sg, 0), 'w' + j, amp=.5, phase=-1.1, rest=.3)
        # Each wing is a broad, rounded lobe, set at a slant so that it pushes the water back.
        t = np.sin(np.linspace(0, PI / 2, 34)); k = np.linspace(-1, 1, 17); half = lobe(t, .04, .205, .6); x = curve([(0, -.01), (.3, .13), (.7, .32), (1, .47)], t); z = curve([(0, 0), (.3, .11), (.7, .235), (1, .28)], t)
        G = root + np.stack([sg * (x[None] + 0 * k[:, None]), k[:, None] * half[None] * .74 - .03 * t[None], z[None] + k[:, None] * half[None] * .62], -1)
        def fin(p, u, v): e = np.abs(u * 2 - 1); c = mix(full('#643656', p), hexc('#a7aeda'), sstep(.1, .42, v + .12 * (fbm(p, 12, 4) - .5))); c = mix(c, hexc('#dfe3f7'), sstep(.75, .97, np.maximum(e, v)) * .7); return c * (.88 + .16 * np.abs(np.sin(u * 40 + v * 6)))[..., None]
        web(b, G, fin, [(.02, .2, 'w' + j), (.4, .75, 't' + j)], j)
    return b.build('sea-butterfly', **HARD, bump=.6, rough=.16)


@life('arctic-comb-jelly', 'z')
def _():
    # Mertensia ovum: a clear egg, a little flattened, with eight rows of tiny beating combs that split the light into colours, and two long pink-orange fishing lines.
    b = Body(); n = 97; m = 60; a = np.linspace(0, 2 * PI, n); t = np.linspace(0, 1, m); c = np.linspace(.02, PI - .02, m); z0, hh = .27, .23; rows = (np.arange(8) + .5) * PI / 4
    prof = .172 * np.sin(PI * np.clip(t, 0, 1))**.94 * (1 + .1 * np.cos(PI * (1 - t))); zz = z0 + hh * np.cos(t * PI)
    def skin(ang, q, out=0.):
        r = np.interp(q, t, prof); k = 1 + .055 * np.cos(4 * (ang - PI / 8) * 2) * np.sin(PI * np.clip(q, 0, 1)); return np.stack([np.sin(ang) * (r * k + out) * 1.08, np.cos(ang) * (r * k + out) * .82, np.interp(q, t, zz)], -1)
    A, Q = np.meshgrid(a, t, indexing='ij')
    def glass(p, u, v):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; c = mix(full('#a9c2d2', p), hexc('#dcebf3'), sstep(.35, .7, fbm(p, 9, 2)) * .5); front = np.abs(y) > .03
        c = mix(c, hexc('#f0b9a8'), np.exp(-((np.abs(x) - .062 - .1 * np.maximum(0, .3 - z)) / .012)**2) * sstep(.12, .17, z) * (1 - sstep(.36, .41, z)) * .95)  # the sheaths of the fishing lines
        c = mix(c, hexc('#f7efe6'), np.exp(-(x / .018)**2) * sstep(.05, .09, z) * (1 - sstep(.3, .36, z)) * front * .7); return mix(c, hexc('#f3a48f'), sstep(.94, .985, v) * .6)  # the gut, and the mouth
    b.hard.add(skin(A, Q), glass, 1., closed_u=True)
    for i, r in enumerate(rows):  # each comb row stands up from the skin
        q = np.linspace(.09, .84, 84); w = np.linspace(-1, 1, 7); lift = .0035 * (1 - w[:, None]**2) + .002 * np.abs(np.sin(q * 118))[None]; wide = .0085 * np.sin(PI * np.linspace(.08, .95, 84))**.5; rad = np.interp(q, t, prof)
        G = skin(r + w[:, None] * (wide / rad)[None], np.broadcast_to(q, (7, 84)), lift)
        def comb(p, u, v, i=i):
            h = (v * 2.6 + i * .37 + .12 * np.sin(v * 9 + i)) % 1; C = np.stack([.5 + .5 * np.cos(2 * PI * (h + k)) for k in (0, .67, .33)], -1); glint = sstep(.38, .62, fbm(p, 9, 11 + i)); C = mix(mix(C, np.ones(3), np.full(h.shape, .3)), hexc('#dfe9ee'), .85 - .75 * glint); plate = np.abs(np.sin((v * .79 + .07) * 118))**.5; edge = sstep(.7, 1., np.abs(u * 2 - 1)); return mix(C * (.45 + .6 * plate)[..., None], hexc('#f1b9a6'), edge * .6)
        b.hard.add(G, comb, .08)
    line = lambda p, t, u: mix(full('#e8775a', p), hexc('#f6b79c'), np.abs(np.sin(t * 90)) * .6); g = np.random.default_rng(3)
    for sg in (1, -1):
        root = np.array([sg * .115, 0, .15]); path = np.array([root, [sg * .15, .0, .06], [sg * .165, -.012, -.06], [sg * .145, -.03, -.2], [sg * .165, -.035, -.35], [sg * .15, -.05, -.5]]); j = f'{sg}'
        b.joint('a' + j, path[1], (0, 1, .0), amp=.14, phase=sg * .6, freq=1.); b.joint('b' + j, path[2], (1, .4, 0), 'a' + j, amp=.2, phase=-1.); b.joint('c' + j, path[3], (.3, 1, 0), 'b' + j, amp=.26, phase=-2.1); ramp = [(.1, .3, 'a' + j), (.32, .5, 'b' + j), (.55, .75, 'c' + j)]
        nu, nv = 9, 60; b.hard.tube(path, [(0, .0085), (.15, .0065), (.6, .0052), (1, .002)], line, nu=nu, nv=nv, share=.08); w = b.joints.weigh(np.broadcast_to(np.linspace(0, 1, nv), (nu, nv)).ravel(), ramp); b.hard.parts[-1]['move'] = lambda p, w=w: w
        K = np.linspace(0, 1, len(path))
        for i in range(24):  # short side threads that hang from the line
            k = .16 + .82 * i / 23; o = np.array([curve(list(zip(K, path[:, q])), np.array([k]))[0] for q in range(3)]); d = np.array([g.uniform(-1, 1), g.uniform(-1, 1), -.9]); d /= np.linalg.norm(d); l = g.uniform(.03, .075)
            b.hard.tube([o, o + d * l * .5 + [0, 0, -.004], o + d * l + [0, 0, -.018]], [(0, .0022), (1, .0009)], plain('#f3b7a0', '#f9e3d8', 40), nu=5, nv=7, share=.006); w1 = b.joints.weigh(np.array([k]), ramp)[0]; b.hard.parts[-1]['move'] = lambda p, w1=w1: np.broadcast_to(w1, (len(p), 3)).copy()
    return b.build('arctic-comb-jelly', **HARD, bump=.3, rough=.12)


# --- sea ice --------------------------------------------------------------------------------------------------
def block(b, c, size, turn, tilt, roll, g, paint, sides=None):
    """A broken block of ice: a flat slab with a few straight sides, sharp corners and worn edges."""
    k = sides or g.integers(4, 7); a = np.sort((np.arange(k) + g.uniform(-.3, .3, k)) * 2 * PI / k); ring = np.stack([np.cos(a), np.sin(a)], -1) * g.uniform(.82, 1.08, (k, 1)); edge = []
    for i in range(k): p, q, r = ring[i - 1], ring[i], ring[(i + 1) % k]; edge += [q + (p - q) * .07, q + (r - q) * .07]
    edge = np.array(edge + edge[:1]); prof = [(.001, 1), (.93, 1), (1, .72), (1.02 + g.uniform(-.06, .03), -.7), (.92, -1), (.001, -1)]
    P = np.stack([np.stack([edge[:, 0] * r, edge[:, 1] * r, 0 * edge[:, 0] + z], -1) for r, z in prof], 1) * np.array(size) / 2; P = P + (noise(P / max(size) * 1. + np.array(c), 5, 3)[..., None] - .5) * min(size) * .22
    from mathutils import Euler; M = np.array(Euler((tilt, roll, turn), 'XYZ').to_matrix()); b.hard.add(P @ M.T + np.array(c), paint, .02)


def ice(water=0., deep=.4, algae=0.):
    """White, frosted ice above the water line, and clear blue-green ice below it that darkens with depth."""
    def f(p, u=None, v=None):
        z = p[..., 2] - water; n = fbm(p, 14, 7); up = mix(full('#f4f8fa', p), hexc('#c3dde8'), sstep(.42, .7, n) * .7); up = mix(up, hexc('#8fc6d8'), sstep(.62, .74, fbm(p * np.array([1, 1, 3]), 30, 5)) * .45); low = mix(full('#a5dbe3', p), hexc('#4f9fb2'), sstep(0, -deep, z)); low = mix(low, hexc('#d5eff1'), sstep(.5, .72, fbm(p, 24, 9)) * .55)
        if algae: low = mix(low, hexc('#8a7433'), sstep(.5, .68, fbm(p, 9, 44)) * algae * sstep(-.04, -.12, z))
        return mix(low, up, sstep(-.004, .008, z + (n - .5) * .012))
    return f


def level(ob, top, bottom):
    """Keeps the water line in the middle of the model: a loose point, which is never exported, balances its height."""
    far = max(top, -bottom)
    for o in [ob, *lib.lower]:
        k = len(o.data.vertices); o.data.vertices.add(2); o.data.vertices[k].co = (0, 0, far); o.data.vertices[k + 1].co = (0, 0, -far)
    return ob


@life('pressure-ridge', 'x')
def _():
    # Two sheets of sea ice pushed together. Broken blocks are piled along the line, and several times more of them hang below as a keel.
    b = Body(); b.thin = 3; g = np.random.default_rng(351); white = ice(0, .3, .5); bend = lambda x: .028 * math.sin(x * 7) + .012 * math.sin(x * 19 + 1)
    rough = lambda x, s: .72 + .56 * noise(np.array([[x, s, 0.]]), 7, s)[0]; X = np.linspace(-.47, .47, 15)
    sail = lambda x: .15 * max(.12, 1 - (abs(x) / .5)**2.2) * rough(x, 2); keel = lambda x: .36 * max(.12, 1 - (abs(x) / .5)**1.8) * rough(x, 5); t = np.linspace(0, 1, 15)
    b.loft([(x, bend(x), 0) for x in X], [(q, .05 + .42 * sail(x)) for q, x in zip(t, X)], [(q, sail(x) * .7) for q, x in zip(t, X)], power=1.5, up=(0, 0, 1), nu=40, nv=90)
    for i, x in enumerate(np.linspace(-.42, .42, 9)):  # the packed ice inside the keel
        h = keel(x); b.loft([(x, bend(x), .0), (x + .01, bend(x), -h * .5), (x, bend(x), -h * .95)], [(0, .085), (.5, .075), (1, .03)], [(0, .05 + .33 * h), (.5, .035 + .19 * h), (1, .025)], power=3, up=(0, 1, 0), nu=26, nv=30)
    for sg in (1, -1):  # the edges of the two sheets, broken off and tipped a little by the push
        k = -.46
        while k < .4:
            w = g.uniform(.17, .3); w = min(w, .47 - k); d = g.uniform(.13, .17); block(b, (k + w / 2, bend(k + w / 2) + sg * d * .72, .004 + g.uniform(-.006, .006)), (w * 1.12, d * 1.5, .05), g.uniform(-.12, .12), sg * g.uniform(.0, .12), g.uniform(-.04, .04), g, white, 6); k += w
    for i in range(74):  # the sail: slabs that lean on each other
        x = float(np.clip(g.normal(0, .25), -.45, .45)); q = g.uniform(.05, 1); sg = g.choice((1, -1)); h = sail(x); w = g.uniform(.07, .125); block(b, (x, bend(x) + sg * (.045 + .6 * h) * (1 - q) * .95, h * q * .95 + .008), (w, w * g.uniform(.6, .95), g.uniform(.024, .036)), g.uniform(0, PI), sg * g.uniform(-1.3, .2), g.uniform(-.55, .55), g, white, g.integers(4, 6))
    for i in range(80):  # the keel
        x = float(np.clip(g.normal(0, .25), -.45, .45)); q = g.uniform(0, 1)**.9; sg = g.choice((1, -1)); h = keel(x); w = g.uniform(.1, .18); block(b, (x, bend(x) + sg * (.05 + .33 * h) * (1 - q * .85), -.045 - h * q * .92), (w, w * g.uniform(.6, .95), g.uniform(.034, .052)), g.uniform(0, PI), sg * g.uniform(-.25, 1.), g.uniform(-.5, .5), g, white, g.integers(4, 6))
    ob = b.build('pressure-ridge', lambda p, n: white(p), voxel=.011, soft=3, relief=lambda p, n: fbm(p, 40, 3) * .6, bump=1., rough=.4); z = [v.co.z for v in ob.data.vertices]; return level(ob, max(z), min(z))


@life('seal-breathing-hole', 'x')
def _():
    # A hole that seals keep open with the claws of their front flippers. A raised, icy rim has built up from splashed water, and the wall is scraped. 1 is 5 m; the hole in the ice is .28 in radius.
    b = Body(); g = np.random.default_rng(7); na, nt = 145, 30; a = np.linspace(0, 2 * PI, na); ring = np.stack([np.cos(a), np.sin(a), 0 * a], -1); wob = (fbm(ring, 2.5, 4) - .5); fine = fbm(ring, 9, 8) - .5; wob[-1], fine[-1] = wob[0], fine[0]
    prof = np.array([(.268, -.2), (.266, -.12), (.266, -.05), (.267, .02), (.27, .068), (.281, .104), (.3, .124), (.325, .126), (.352, .114), (.385, .096), (.42, .084), (.455, .077), (.49, .071), (.497, .06), (.495, .0), (.46, -.06), (.4, -.12), (.33, -.18), (.268, -.2)]); t = np.linspace(0, 1, 19); s = np.linspace(0, 1, 60)
    r = np.interp(s, t, prof[:, 0]); z = np.interp(s, t, prof[:, 1]); hump = np.exp(-((r - .32) / .05)**2) * (z > .05); outer = sstep(.36, .49, r); R = r[None] + (outer[None] * (wob * .1 + fine * .06)[:, None]) - .004 * (r[None] < .28) * np.abs(np.sin(a * 23))[:, None]; Z = z[None] + hump[None] * (wob * .16 + fine * .07)[:, None]
    P = np.stack([np.cos(a)[:, None] * R, np.sin(a)[:, None] * R, Z], -1); P[..., 2] += (fbm(P, 16, 6) - .5) * .02 * (z[None] > .05); R1 = np.minimum(np.hypot(P[..., 0], P[..., 1]), .5) / np.maximum(np.hypot(P[..., 0], P[..., 1]), 1e-6); P[..., :2] *= R1[..., None]
    marks = [(g.uniform(0, 2 * PI), g.uniform(.0, .085), g.uniform(-.35, .35), g.uniform(.05, .09)) for _ in range(26)]
    def claws(p):
        """Sets of five scratches, from the claws of one flipper each."""
        th = np.arctan2(p[..., 1], p[..., 0]); rr = np.hypot(p[..., 0], p[..., 1]); up = p[..., 2] + np.maximum(0, rr - .285) * .9; m = np.zeros(rr.shape)
        for c, z0, lean, l in marks:
            d = ((th - c + PI) % (2 * PI) - PI) * .27 - lean * (up - z0); on = sstep(l, l * .8, np.abs(up - z0))
            for i in range(5): m = np.maximum(m, np.exp(-((d - (i - 2) * .0105) / .0021)**2) * on)
        return m * (rr < .345)
    base = ice(-.0, .2, .35)
    def paint(p, u, v):
        rr = np.hypot(p[..., 0], p[..., 1]); c = base(p); c = mix(c, hexc('#a9d5e2'), sstep(.33, .285, rr) * sstep(-.02, .04, p[..., 2]) * .75); c = mix(c, hexc('#e9f4f8'), sstep(.45, .7, fbm(p, 60, 3)) * .5); return mix(c, hexc('#3f8ba0'), claws(p) * .75)
    b.hard.add(P, paint, 1., bump=lambda p, u, v: fbm(p, 50, 3) * .35 - claws(p) * 1.1, closed_u=True)
    for i in range(16):  # lumps of ice and slush that were pushed out
        t = g.uniform(0, 2 * PI); r = g.uniform(.33, .44); w = g.uniform(.02, .05); block(b, (r * math.cos(t), r * math.sin(t), .115 - .2 * max(0, r - .33) + w * .1), (w, w * .8, w * .6), g.uniform(0, PI), g.uniform(-.6, .6), g.uniform(-.6, .6), g, lambda p, u, v: base(p))
    ob = b.build('seal-breathing-hole', **HARD, bump=1., rough=.32); z = [v.co.z for v in ob.data.vertices]; return level(ob, max(z), min(z))

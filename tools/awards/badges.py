"""The 19 Badges. Each kind has its own frame, and each Badge has its own subject standing in front of it.

discovery: a gold porthole with sea-blue enamel. learning: a steel hexagon with violet enamel.
conservation: a gold ring with green enamel and a wreath of kelp.
"""
import json, math, os
import numpy as np
import lib
from lib import *

BADGES = {}
def badge(name, kind, **look):
    def w(f): BADGES['badge-' + name] = (kind, look, f); return f
    return w


circle = lambda r, n=160, at=(0, 0): [(at[0] + r * math.cos(a), at[1] + r * math.sin(a)) for a in np.linspace(0, TAU, n, endpoint=False)]


def hexagon(r, corner=.3, n=14):
    return [tuple(p) for p in soften([(r * math.cos(PI / 2 + i * PI / 3), r * math.sin(PI / 2 + i * PI / 3)) for i in range(6)], corner, n, True)]


def leaf(size, mat, width=.34, fold=.16, curl=.25, n=26):
    """A pointed frond along +Y with a raised middle line and rippled edges."""
    t = np.linspace(0, 1, n); u = np.linspace(-1, 1, 11); w = width * np.sin(PI * t ** .75) ** .8 * (1 - .25 * t) + .004
    P = np.stack([w[:, None] * u[None], np.broadcast_to(t[:, None], (n, 11)), fold * w[:, None] * (1 - np.abs(u[None])) * 2 + curl * (t[:, None] - .5) ** 2 + .05 * width * np.sin(t[:, None] * 26) * np.abs(u[None]) ** 2], -1) * size
    Q = P.copy(); Q[..., 2] -= size * .035
    return join([grid(P, mat, smooth=60), grid(Q[:, ::-1], mat, smooth=60)])


def frame(kind, deep=None, colour=None):
    gold = metal(GOLD, .16); trim = metal('#f3cf74', .1, .25)
    if kind == 'learning':
        steel = metal('#c6ccd6', .17, .5); bright = metal('#e8ecf2', .1, .25); o = hexagon(1.0)
        plate(hexagon(.99), .1, enamel(colour or '#9a5fd0', deep or '#2b0f55', 'web'), at=(0, 0, -.05), bevel=.01, weight=1.0)
        sweep(o, [(-.09, -.12), (.07, -.12), (.09, .0), (.05, .11), (-.03, .13), (-.09, .06)], steel, .025, weight=1.3)
        sweep(hexagon(.875), [(-.018, -.02), (.018, -.02), (.018, .045), (-.018, .045)], trim, .012)
        sweep(hexagon(1.0), [(-.012, .1), (.024, .1), (.024, .155), (-.012, .155)], gold, .012)
        for i in range(6): bolt((1.0 * math.cos(PI / 2 + i * PI / 3) * .93, 1.0 * math.sin(PI / 2 + i * PI / 3) * .93, .115), .042, bright, 'hex', spin=30)
        back = plate(hexagon(1.0), .03, metal('#aeb4be', .3, brushed=True), at=(0, 0, -.115), weight=.45)
    else:
        green = kind == 'conservation'
        place(lathe([(0, .0), (.9, .0), (.9, -.1), (0, -.1)], enamel(colour or ('#3fae62' if green else '#1f9cc0'), deep or ('#06381f' if green else '#042f4a'), 'waves' if green else 'rays'), 160, .004), turn=(90, 0, 0))
        sweep(circle(.95), [(-.09, -.12), (.07, -.12), (.09, -.02), (.06, .08), (-.02, .11), (-.09, .06)], gold, .025, weight=1.3)
        ring(.852, .016, trim, (0, 0, .055)); C = np.array([(*p, .0) for p in circle(1.055, 400)])
        if not green:
            rope(C[::4], .042, metal('#dca63c', .22, .6), 46, 1100)
            for i in range(8): a = PI / 8 + i * PI / 4; bolt((.955 * math.cos(a), .955 * math.sin(a), .095), .042, trim, 'dome', spin=i * 37)
        else:
            ring(1.045, .024, trim, (0, 0, 0)); fronds = [enamel('#57c478', '#0d5a30', 'none', .16), enamel('#2f9457', '#063c20', 'none', .16)]
            for side in (1, -1):
                for i in range(11):
                    a = -PI / 2 + side * (.16 + i * .205); s = .36 - .012 * i
                    for k, out in enumerate((.52, -.42)):
                        l = leaf(s * (1 if k == 0 else .8), fronds[(i + k) % 2]); heading = math.degrees(a) + (0 if side > 0 else 180) - side * out * 57
                        place(l, turn=(0, 0, heading)); place(l, (.985 * math.cos(a), .985 * math.sin(a), .115 + .02 * k + .006 * (i % 3)))
                    ball((1.0 * math.cos(a + .08 * side), 1.0 * math.sin(a + .08 * side), .15), .021, trim, 16, 12)
            plate([(0, -.885), (.1, -.985), (0, -1.085), (-.1, -.985)], .1, trim, at=(0, 0, .16), bevel=.025)
        back = place(lathe([(0, 0), (.98, 0), (.98, -.03), (0, -.03)], metal('#c89a3d', .3, brushed=True), 128, .01), (0, 0, -.1), (90, 0, 0)); back['weight'] = .45
    # The back has the name of the game and a pin, as a real one does.
    dull = metal('#8f9399', .3); place(text('deepwonder', .2, .02, trim, bevel=.004, weight=.7), (0, -.32, -.137), (0, 180, 0))
    tube([(-.42, .22, -.2), (.44, .22, -.2)], .014, dull, n=8, smoothed=False)
    for x in (-.42, .4): box((.09, .13, .1), dull, (x, .22, -.17), .02)


def bubbles(spots, colour='#c8f1ff'):
    for x, y, z, r in spots: ball((x, y, z), r, clear(colour, .02, ior=1.18), 24, 18)


# --- the dive glove ---------------------------------------------------------------------------------------
def hand(flex, thumb, spread=(0, 0, 0, 0), size=1.0, at=(0, 0, 0), turn=(0, 0, 0), back=False):
    """The Avatar's own right glove. `flex` bends the three joints of the index, middle, ring and little finger.

    It is made with the fingers up and the palm to the Player. `thumb` holds turns about X, Y and Z for each joint.
    """
    g = json.load(open(os.path.join(lib.PARTS, 'glove.json'))); names = g['bones']; J = np.array(g['joints'], float); id_ = lambda n: names.index(n + '_r')
    w = J[id_('hand')]; mid = J[id_('middle_01')]; Y = mid - w; Y /= np.linalg.norm(Y); X = J[id_('index_01')] - J[id_('pinky_01')]; X -= Y * X.dot(Y); X /= np.linalg.norm(X); Z = np.cross(X, Y)
    R = np.stack([X, Y, Z]); k = size / (np.linalg.norm(J[id_('middle_03')] - w) * 1.28); to = lambda p: (np.asarray(p) - w) @ R.T * k; J = to(J)
    M = {i: np.eye(4) for i in range(len(names))}
    def turned(c, r):
        m = np.eye(4); a = np.radians(r); cx, sx, cy, sy, cz, sz = [f(v) for v in a for f in (np.cos, np.sin)]
        m[:3, :3] = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); m[:3, 3] = c - m[:3, :3] @ c; return m
    for f, b, s in zip(('index', 'middle', 'ring', 'pinky'), flex, spread):
        P = np.eye(4)
        for j in range(3): i = id_(f'{f}_0{j + 1}'); P = P @ turned(J[i], (b[j], 0, s if j == 0 else 0)); M[i] = P
    P = np.eye(4)
    for j in range(3): i = id_(f'thumb_0{j + 1}'); P = P @ turned(J[i], thumb[j]); M[i] = P
    T = np.array([M[i] for i in range(len(names))]); out = []; looks = {'main': paint('#1f93a6', .5, .3, .35, 240), 'accent': paint('#ff7a2f', .4, .3, .1), 'trim': paint('#11181d', .6, .3, .4, 200)}
    for p in g['pieces']:
        v = to(np.array(p['position']).reshape(-1, 3)); jo = np.array(p['joints']).reshape(-1, 4); we = np.array(p['weights'], float).reshape(-1, 4); we /= we.sum(1, keepdims=True); h = np.concatenate([v, np.ones((len(v), 1))], 1)
        q = np.einsum('nk,nkij,nj->ni', we, T[jo], h)[:, :3]; f = np.array(p['index']).reshape(-1, 3); f = f[(np.array(p['position']).reshape(-1, 3)[f][:, :, 0] < 0).all(1)]
        if len(f): used, ix = np.unique(f, return_inverse=True); out.append(mesh(q[used], ix.reshape(-1, 3).tolist(), looks.get(p['slot'], looks['trim']), 180, 1.5))
    for o in out:
        m = o.modifiers.new('s', 'SUBSURF'); m.levels = 1; settle(o); soft(o, 180)
    return place(out, at, turn)


def cuff(at, turn, r=.17, long=.3):
    a = lathe([(0, 0), (r, 0), (r * 1.06, long * .5), (r * 1.12, long), (r * .9, long), (r * .9, long * .8)], paint('#1f93a6', .5, .3, .35, 240), 64, .02, weight=1.2)
    b = lathe([(r * 1.0, long * .56), (r * 1.17, long * .56), (r * 1.17, long * .78), (r * 1.0, long * .78)], paint('#ff7a2f', .4, .3, .1), 64, .015)
    return place([a, b], at, turn)


# --- discovery --------------------------------------------------------------------------------------------
@badge('first-scan', 'discovery')
def _():
    model('clownfish', 1.12, (.0, -.01, .36), (0, 62, 0)); g = glow('#22cdf2', .9); s = metal('#dfe6ea', .16)
    for x in (-1, 1):
        for y in (-1, 1):
            c = np.array([x * .62, y * .5, .2]); p = [c + (-.22 * x, 0, 0), c, c + (0, -.2 * y, 0)]
            tube(soften(p, .05, 6), .032, s, smoothed=False, sides=14); tube(soften([q + (0, 0, .03) for q in p], .05, 6), .015, g, smoothed=False, sides=10)
    bubbles([(-.6, .22, .3, .05), (-.66, .36, .25, .032), (-.55, .43, .22, .022)])


@badge('ten-scans', 'discovery')
def _():
    armour = paint('#17262e', .6, .3, .5, 170); body = metal('#3c4a52', .3, dark='#10181c'); b = metal(GOLD, .16); parts = []
    for x in (-.3, .3):
        t = [lathe([(.0, -.36), (.19, -.36), (.2, -.2), (.2, 0), (.255, .16), (.275, .4), (.275, .5), (.235, .5), (.235, .42), (0, .42)], armour, 72, .02, weight=1.4), lathe([(.262, .43), (.29, .43), (.29, .52), (.235, .52), (.235, .46)], b, 72, .012), lathe([(.13, -.6), (.17, -.58), (.17, -.4), (.15, -.36), (.0, -.36), (0, -.55)], armour, 60, .02), lathe([(.185, -.35), (.21, -.35), (.21, -.29), (.185, -.29)], b, 60, .008)]
        t += [ball((0, .335, 0), (.236, .12, .236), enamel('#6d3fd8', '#071a52', 'none', .04), cut=(0, PI / 2), weight=1.6)]
        t += [lathe([(.2 + .0, y), (.215 + .003 * k, y), (.215 + .003 * k, y + .022), (.2, y + .022)], armour, 60, .008) for k, y in enumerate(np.arange(-.22, -.02, .045))]
        parts += place(t, (x, 0, 0))
    parts += [box((.34, .3, .1), body, (0, -.06, .06), .035), box((.3, .13, .1), body, (0, .2, .04), .03), lathe([(0, -.3), (.07, -.3), (.07, -.12), (0, -.12)], b, 48, .012), lathe([(0, -.25), (.045, -.25), (.045, .32), (0, .32)], body, 40, .01)]
    parts += [box((.012, .16, .02), b, (.07 * math.cos(a), -.21, .07 * math.sin(a)), .004, (0, -math.degrees(a), 0)) for a in np.linspace(0, TAU, 22, endpoint=False)]
    place(parts, turn=(48, 0, 0)); place(parts, (0, -.03, .36), (0, -14, -9), 1.02)
    tube([(-.52, .02, .22), (-.76, -.2, .12), (-.5, -.6, .14), (0, -.7, .16), (.5, -.58, .14), (.74, -.16, .12), (.5, .04, .22)], .022, paint('#c2552a', .7, .4, .5, 140), n=90, sides=10, flat=.45)


@badge('fifty-scans', 'discovery')
def _():
    model('green-turtle', 1.12, (-.05, .1, .42), (58, 0, 32)); model('king-angelfish', .44, (.47, -.42, .3), (0, 65, 0)); model('seahorse', .62, (-.55, -.36, .27), (0, 80, 0)); model('common-starfish', .34, (.1, -.62, .12), (80, 0, 20)); model('yellow-tang', .33, (.53, .48, .22), (0, 70, 8))
    bubbles([(-.62, .42, .2, .05), (-.7, .28, .16, .03), (.72, .1, .16, .035)])


@badge('reef-guide', 'discovery')
def _():
    ball((0, -.72, .1), (.62, .26, .3), grain('#e9d9ae', '#a88f5f', 60), cut=(0, PI * .6))
    model('flora-fan', .95, (-.36, .02, .1), (0, 0, 10)); model('coral-staghorn', .82, (.36, -.2, .2), (0, 20, 0), tint='#ffb45e'); model('coral-brain', .46, (-.14, -.5, .32), (0, 0, 0), tint='#e8c46a'); model('flora-soft', .42, (.14, -.5, .42)); model('flora-sponge', .5, (-.56, -.36, .24))
    model('clownfish', .5, (.02, .06, .52), (0, 65, 6)); model('yellow-tang', .36, (.42, .46, .3), (0, 70, -6)); model('king-angelfish', .34, (-.3, .52, .3), (0, -70, 0)); model('common-starfish', .22, (.42, -.6, .4), (55, 0, 10))
    bubbles([(.12, .42, .3, .04), (.18, .56, .26, .026)])


@badge('polar-guide', 'discovery', colour='#58b9dc', deep='#0a3f6b')
def _():
    s = metal('#e6eef5', .14, .2)
    for i in range(6):
        parts = [tube([(0, 0, 0), (0, .74, 0)], [.03, .018], s, n=6, smoothed=False)] + [tube([(0, y, 0), (x * l, y + l * .62, 0)], [.022, .012], s, n=6, smoothed=False) for y, l in ((.3, .17), (.45, .2), (.6, .12)) for x in (-1, 1)] + [ball((0, .75, 0), .03, s, 18, 12)]
        place(parts, (0, .06, .06), (0, 0, i * 60))
    ice = paint('#dff3fb', .12, .7, .3, 14, dark='#7cc3e2'); snow = grain('#ffffff', '#dcecf5', 80, .8, .6)
    rng = np.random.default_rng(4)
    for x, w, h, z in ((0, .92, .3, .3), (-.42, .36, .42, .2), (.45, .34, .34, .22), (.3, .3, .18, .48), (-.2, .34, .16, .5)):
        o = box((w, h, .34), ice, bevel=0); m = o.modifiers.new('s', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = 2; settle(o); q = points(o); o.data.vertices.foreach_set('co', (q + rng.normal(0, .02, q.shape)).astype('f4').ravel()); bevelled(o, .012, 2, 12); soft(o, 24); place(o, (x, -.62 + h / 2 - .06, z), (0, rng.uniform(-20, 20), 0))
        c = ball((x, -.62 + h - .055, z), (w * .5, .045, .17), snow, 40, 16); bend(c, lambda p: p + np.stack([p[:, 0] * 0, .014 * np.sin(p[:, 0] * 31) * np.cos(p[:, 2] * 23), p[:, 0] * 0], -1))
    model('emperor-penguin', 1.12, (.14, .2, .42), (90, 150, 0), 2); model('adelie-penguin', .62, (-.4, .06, .38), (90, 205, 0), 1.7)


@badge('deep-guide', 'discovery', colour='#1b3f8c', deep='#01040f')
def _():
    q = points(model('anglerfish', 1.3, (.06, -.06, .42), (0, 52, 0), 2)); g = glow('#7df3ff', 1.5)
    high = q[q[:, 1] > .3]; tip = high[np.linalg.norm(high - high[high[:, 0].argmin()], axis=1) < .05].mean(0); ball(tip, .06, g, 28, 20)  # Its lure is lit.
    model('lanternfish', .3, (.46, .52, .2), (0, 80, 12)); model('lanternfish', .22, (.18, .64, .14), (0, 80, 12))
    for x, y, r in ((-.62, -.4, .014), (-.45, -.62, .011), (.6, .2, .012), (.1, -.7, .013), (-.7, .05, .01), (.55, -.52, .014), (-.3, .74, .01)): ball((x, y, .1), r, g, 12, 8)


@badge('patient-watcher', 'discovery')
def _():
    b = metal(GOLD, .15); w = wood('#7a3f1d', '#3a1a0a', along='x'); glass = clear('#eefaff', .01, ior=1.08); sand = grain('#f0c477', '#b57f33', 110, .8, .5); parts = []
    for s in (1, -1):
        parts += [lathe([(0, s * .6), (.4, s * .6), (.42, s * .66), (.38, s * .72), (.3, s * .74), (0, s * .74)], w, 96, .02, weight=1.4), lathe([(.24, s * .55), (.3, s * .55), (.3, s * .61), (.24, s * .61)], b, 80, .012), lathe([(.395, s * .635), (.428, s * .635), (.428, s * .675), (.395, s * .675)], b, 96, .008)]
    for i in range(4):
        a = i * PI / 2 + PI / 4; parts.append(place(lathe([(0, -.6), (.045, -.6), (.045, -.54), (.022, -.5), (.03, -.3), (.02, -.12), (.042, 0), (.02, .12), (.03, .3), (.022, .5), (.045, .54), (.045, .6), (0, .6)], b, 28, .02), (.345 * math.cos(a), 0, .345 * math.sin(a))))
    wall = [(.0, -.57), (.2, -.57), (.265, -.46), (.262, -.32), (.17, -.13), (.032, -.02), (.032, .02), (.17, .13), (.262, .32), (.265, .46), (.2, .57), (0, .57)]
    parts.append(lathe(wall, glass, 80, .07)); parts.append(lathe([(0, -.55), (.19, -.55), (.245, -.46), (.243, -.36), (.12, -.24), (0, -.18)], sand, 72, .03)); parts.append(lathe([(0, .03), (.028, .03), (.15, .14), (.21, .24), (.1, .22), (0, .19)], sand, 72, .02)); parts.append(lathe([(0, -.3), (.009, -.3), (.009, .05), (0, .05)], sand, 12, 0))
    parts.append(ring(.045, .014, b, turn=(90, 0, 0), n=48)); place(parts, (0, 0, .4), (12, 18, -10))


@badge('world-traveller', 'discovery')
def _():
    b = metal(GOLD, .14); n = Nodes('earth'); img = bpy.data.images.load(os.path.join(lib.PARTS, 'land.png'), check_existing=True); img.colorspace_settings.name = 'Non-Color'
    t = n.t.nodes.new('ShaderNodeTexImage'); t.image = img; uvn = n.t.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; n.t.links.new(uvn.outputs[0], t.inputs['Vector']); land = t.outputs[0]; hill = n.noise(9, 6)
    ground = n.mix(n.span(hill, .38, .62, 0, 1), lin('#4f9a4a'), lin('#c9a45c')); m = n.out(Base_Color=n.mix(land, n.mix(n.span(n.noise(3), .3, .7, 0, 1), lin('#0b4f8f'), lin('#1583b8')), ground), Roughness=n.span(land, 0, 1, .1, .55), Coat_Weight=.8, Normal=n.bump(n.math('MULTIPLY', land, n.math('ADD', hill, .6)), .6, .02))
    N, K = 192, 96; a = np.linspace(0, TAU, N + 1); p = np.linspace(1e-3, PI - 1e-3, K); R = .53; P = np.stack([np.sin(p)[None] * np.sin(a)[:, None], np.broadcast_to(np.cos(p), (N + 1, K)), np.sin(p)[None] * np.cos(a)[:, None]], -1) * R
    me = bpy.data.meshes.new('globe'); me.from_pydata(P.reshape(-1, 3).tolist(), [], [(i * K + j, i * K + j + 1, (i + 1) * K + j + 1, (i + 1) * K + j) for i in range(N) for j in range(K - 1)]); uv = me.uv_layers.new(name='UVMap'); li = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li)
    uv.data.foreach_set('uv', np.stack([li // K / N, 1 - (li % K) / (K - 1)], -1).astype('f4').ravel()); g = link('globe', me, m, 180, 2.2); place(g, turn=(0, 15, 0)); parts = [g]
    parts += [ring(.615, .026, b, n=160, flat=.5), lathe([(0, .5), (.035, .52), (.03, .66), (.045, .68), (0, .73)], b, 32, .01), lathe([(0, -.5), (.035, -.52), (.03, -.66), (.045, -.68), (0, -.73)], b, 32, .01)]
    parts += [box((.006 if i % 3 else .01, .03 if i % 3 else .045, .006), metal('#6e4b12', .4), (.615 * math.sin(q), .615 * math.cos(q), .014), 0, (0, 0, -math.degrees(q))) for i, q in enumerate(np.linspace(0, TAU, 72, endpoint=False))]
    place(parts, (0, .06, .42), (0, 0, -23)); w = wood('#6d3617', '#2f1407', along='x')
    lathe_ = [lathe([(0, -.72), (.3, -.72), (.32, -.68), (.26, -.635), (.12, -.61), (0, -.61)], w, 80, .02), lathe([(0, -.62), (.085, -.62), (.05, -.585), (.06, -.55), (0, -.54)], b, 48, .012)]; place(lathe_, (0, -.02, .42))


@badge('both-ways', 'discovery')
def _():
    model('submarine', 1.05, (-.06, .3, .36), (0, 62, 0), 2); model('buddy', 1.12, (.05, -.36, .42), (0, 62, -10), 2); b = metal('#f3cf74', .1, .25)
    for s in (1, -1):
        a = np.linspace(-.5, .5, 30) + (0 if s > 0 else PI); tube([(.74 * math.cos(q), .74 * math.sin(q), .1) for q in a], .026, b, smoothed=False, sides=12); e = a[-1]
        h = lathe([(0, .13), (.072, 0), (0, 0)], b, 32, .008); place(h, (.74 * math.cos(e), .74 * math.sin(e), .1), (0, 0, math.degrees(e)))
    bubbles([(-.44, -.16, .4, .045), (-.5, -.04, .36, .03), (-.4, .02, .34, .022)])


@badge('photographer', 'discovery')
def _():
    shell = paint('#f2b01e', .3, .35, .1, dark='#b36c08'); black = paint('#14191c', .5, .3, .4, 180); s = metal('#cfd5da', .2); parts = [box((.96, .62, .3), shell, (0, 0, 0), .09, weight=1.4), box((.99, .1, .2), black, (0, -.17, .03), .04), box((.4, .13, .22), shell, (0, .35, 0), .05), box((.2, .07, .03), enamel('#2a5fae', '#061026', 'none', .05), (0, .36, .115), .012)]
    port = [lathe([(.0, 0), (.33, 0), (.33, .12), (.3, .16), (.3, .24), (.25, .24), (.25, .1), (0, .1)], black, 96, .015, weight=1.5), lathe([(.325, .02), (.35, .02), (.35, .09), (.325, .09)], s, 96, .01), lathe([(.24, .235), (.31, .235), (.31, .262), (.24, .262)], s, 96, .008), lathe([(.0, .1), (.2, .1), (.2, .16), (.15, .16), (.13, .12), (0, .12)], s, 80, .01), ball((0, .1, 0), (.15, .08, .15), enamel('#5a42d6', '#040a2c', 'none', .03), cut=(0, PI / 2), weight=2), ball((0, .235, 0), (.245, .15, .245), clear('#f2fbff', .01, ior=1.05), cut=(0, PI / 2))]
    port += [box((.014, .07, .02), black, (.302 * math.cos(a), .2, .302 * math.sin(a)), .005, (0, -math.degrees(a), 0)) for a in np.linspace(0, TAU, 40, endpoint=False)]; place(port, (0, -.02, .14), (90, 0, 0)); parts += port
    for x in (-1, 1):
        parts += [box((.1, .44, .16), black, (x * .57, -.03, .03), .045), tube([(x * .4, .3, 0), (x * .44, .44, .02), (x * .56, .5, .04)], .026, s, n=20, sides=12), ball((x * .42, .37, .01), .042, black, 24, 16)]
        f = [lathe([(0, -.13), (.09, -.13), (.115, -.05), (.14, .08), (.14, .12), (.115, .12), (.1, .07), (0, .07)], black, 60, .015), lathe([(0, .07), (.112, .07), (.112, .1), (0, .1)], glow('#fff3cf', 1.0), 60, .01), lathe([(.118, .1), (.148, .1), (.148, .13), (.118, .13)], shell, 60, .008)]; place(f, (x * .6, .52, .08), (78, x * 14, 0)); parts += f
    parts += [place(lathe([(0, 0), (.055, 0), (.055, .06), (0, .06)], s, 40, .012), (-.33, .31, 0)), place(lathe([(0, 0), (.04, 0), (.04, .05), (0, .05)], paint('#d23a22', .3), 40, .012), (.33, .31, 0))]
    parts += [bolt((x * .4, y * .24, .152), .026, s, spin=x * 20) for x in (-1, 1) for y in (-1, 1)]; place(parts, (0, -.08, .34), (6, -20, 0), 1.0)


# --- learning ---------------------------------------------------------------------------------------------
@badge('first-quiz', 'learning')
def _():
    plate([(.16, .78), (-.5, -.02), (-.12, -.02), (-.3, -.72), (.46, .16), (.04, .16), (.36, .78)], .1, enamel('#ffb238', '#d2590e', 'none', .1), at=(.14, 0, .12), bevel=.03)
    p = [(-.3, .22, .42), (-.27, .43, .42), (-.03, .58, .42), (.24, .46, .42), (.29, .22, .42), (.12, .03, .42), (0, -.1, .42), (-.01, -.27, .42)]; e = metal('#ffd778', .1, .25)
    tube(p, .112, e, n=90, sides=40, weight=1.8); ball(p[0], .112, e, weight=1.5); ball(p[-1], .112, e); ball((-.01, -.55, .42), .135, e, 64, 48, weight=1.6)
    for x, y, s in ((.52, .56, .09), (-.55, .56, .06), (-.52, -.42, .075), (.5, -.46, .05)): plate([(s * r * math.cos(a), s * r * math.sin(a)) for a, r in zip(np.arange(8) * PI / 4 + PI / 2, [1, .3] * 4)], .04, metal('#f6f8fb', .08, .1), at=(x, y, .16), bevel=.008)


@badge('ten-quizzes', 'learning')
def _():
    c = metal('#c9784a', .2, .8, dark='#4b2a18'); b = metal(BRASS, .16, .6, dark='#5e4212'); pane = enamel('#2f86a8', '#041a26', 'none', .04); parts = [ball((0, .16, 0), (.46, .48, .46), c, 96, 64, weight=1.8), lathe([(.3, -.3), (.42, -.3), (.42, -.24), (.38, -.22), (.38, -.17), (.42, -.15), (.42, -.1), (.3, -.1)], b, 96, .015)]
    chest = lathe([(.36, -.28), (.46, -.32), (.62, -.44), (.7, -.62), (.68, -.7), (.6, -.7), (.3, -.4)], c, 120, .05, weight=1.5); place(chest, scale=(1, 1, .66)); rim = lathe([(.64, -.7), (.73, -.7), (.75, -.66), (.71, -.61), (.64, -.63)], b, 120, .02); place(rim, scale=(1, 1, .67)); parts += [chest, rim]
    for a in np.linspace(0, TAU, 12, endpoint=False): parts.append(place(lathe([(0, .05), (.028, .05), (.03, .0), (.045, 0), (.045, -.02), (0, -.02)], b, 20, .008), (.6 * math.cos(a), -.5, .6 * .66 * math.sin(a)), (math.degrees(math.sin(a)) * .6, 0, -math.degrees(math.cos(a)) * .6)))
    def window(r, bars):
        w = [lathe([(r * 1.32, -.09), (r * 1.32, .03), (r * 1.22, .08), (r * 1.02, .08), (r * .98, .02), (r * .98, -.09)], b, 72, .012, weight=1.4), lathe([(0, .0), (r, .0), (r, -.03), (0, -.03)], pane, 60, .004, weight=1.3)] + [place(lathe([(0, .022), (.02, .018), (.024, 0), (0, 0)], b, 16, .006), (r * 1.17 * math.cos(a), .08, r * 1.17 * math.sin(a))) for a in np.linspace(0, TAU, 8, endpoint=False)]
        if bars: w += [tube([(x, .05, -math.sqrt(r * r - x * x) * 1.05), (x, .11, 0), (x, .05, math.sqrt(r * r - x * x) * 1.05)], .012, b, n=20, sides=10) for x in (-r * .5, 0, r * .5)] + [tube([(-math.sqrt(r * r - y * y) * 1.05, .05, y), (0, .11, y), (math.sqrt(r * r - y * y) * 1.05, .05, y)], .012, b, n=20, sides=10) for y in (-r * .45, r * .45)]
        return w
    parts += place(window(.2, False), (0, .16, .485), (90, 0, 0))
    for x in (-1, 1): parts += place(window(.13, True), (x * .4, .18, .19), (90, x * 64, 0))
    parts += place(window(.12, True), (0, .52, .26), (38, 0, 0)); parts += [tube([(.2, .5, -.2), (.3, .66, -.24), (.46, .7, -.2), (.6, .6, -.14)], .04, b, n=30), place(lathe([(0, -.05), (.065, -.05), (.065, .05), (0, .05)], b, 6, .008, smooth=20), (.3, .665, -.24), (0, 0, -70)), tube([(-.2, -.18, .4), (-.42, -.2, .34), (-.5, -.1, .24)], .022, b, n=20, sides=12)]
    place(parts, (-.04, .02, .42), (4, -16, 0), .9); bubbles([(.56, .62, .3, .05), (.63, .46, .28, .032), (.5, .74, .26, .026)])


@badge('signaller', 'learning')
def _():
    hand([(48, 52, 34), (14, 14, 8), (4, 8, 6), (-4, 6, 4)], [(28, 0, 14), (14, 0, 22), (6, 0, 24)], (0, 3, 10, 19), 1.12, (-.05, -.36, .3), (0, -18, 0)); cuff((-.05, -.32, .3), (180, 0, 0), .15, .34)
    for r in (.62, .72): 
        for s in (1, -1): a = np.linspace(-.32, .32, 20) + (0 if s > 0 else PI); tube([(r * math.cos(q), .12 + r * math.sin(q), .1) for q in a], .018, metal('#ffd778', .1, .25), smoothed=False, sides=10)


@badge('word-collector', 'learning')
def _():
    page = paint('#f8f1df', .7, .25, .15, 60, dark='#d9caa4'); cover = paint('#a3282c', .45, .4, .4, 120); gold = metal('#ffd778', .12, .3); parts = []
    x = np.linspace(0, .66, 40); arch = lambda x, k: .13 * np.sin(np.clip(x / .66, 0, 1) ** .55 * PI) * k + .015
    for s in (1, -1):
        for k, (z0, inset) in enumerate(((0.0, 0), (.03, .008), (.06, .016))):
            top = arch(x, 1) + z0; w = x * (1 - inset); P = np.stack([np.stack([w * s, np.full(40, y), top + dz], -1) for y, dz in ((-.45 + inset, -.03), (-.45 + inset, 0), (.45 - inset, 0), (.45 - inset, -.03))], 1); parts.append(grid(P, page, smooth=50, weight=1.5, caps=True))
        edge = [grid(np.stack([np.stack([x * s, np.full(40, y), arch(x, 1) * t], -1) for t in np.linspace(0, 1, 8)], 1), page) for y in (-.45, .45)]; parts += edge + [box((.7, .98, .035), cover, (s * .36, 0, -.012), .014), box((.03, .9, .06), page, (s * .655, 0, .03), .01)]
        for i, y in enumerate(np.arange(.32, -.36, -.085)):
            if s < 0 and i < 4: continue
            q = np.linspace(.1, .56 if i % 4 != 3 else .38, 24); parts.append(tube(np.stack([q * s, np.full(24, y), arch(q, 1) + .061], -1), .009, paint('#51606b', .7), smoothed=False, sides=6, flat=.4))
    parts += [lathe([(0, -.5), (.04, -.5), (.04, .5), (0, .5)], cover, 24, .01), grid(np.stack([np.stack([np.full(30, x), np.linspace(.47, -.66, 30), .1 + .02 * np.sin(np.linspace(0, 9, 30))], -1) for x in (.02, .09)], 1), paint('#f2a51f', .5, .3, .4), smooth=60)]
    place(parts, (0, -.18, .3), (-34, 0, 0), 1.02)
    f = ['#ff6f4e', '#ffc23d', '#39b7d8']
    for w, x, y, z, t, c in (('A', -.42, .42, .5, 12, f[0]), ('b', 0, .54, .54, -6, f[1]), ('c', .4, .4, .5, -14, f[2])): text(w, .5, .13, enamel(c, c, 'none', .1), (x, y, z), (0, 0, t), .03, weight=1.6)


@badge('curious-mind', 'learning')
def _():
    ball((-.1, .1, .05), (.6, .6, .06), grain('#efdcb0', '#bb9c64', 70), 64, 24); model('common-starfish', .74, (-.13, .13, .17), (90, 0, 14), 2.2); model('empty-shell', .22, (.2, .42, .16), (0, 60, 0))
    b = metal(GOLD, .14); w = wood('#6b2f16', '#2a0f06', along='y'); parts = [ring(.47, .05, b, n=160, flat=1.2, weight=1.5), ring(.45, .02, metal('#8a6420', .3), (0, 0, .055), n=160), place(ball((0, 0, 0), (.45, .07, .45), clear('#f1fbff', .0, ior=1.12), 80, 40), turn=(90, 0, 0))]
    h = [lathe([(0, -.5), (.06, -.5), (.06, -.58), (.045, -.6), (.045, -.66), (.075, -.68), (.075, -.72), (0, -.72)], b, 48, .012), lathe([(0, -.71), (.062, -.71), (.078, -.8), (.07, -.96), (.085, -1.12), (.06, -1.2), (0, -1.22)], w, 56, .03, weight=1.4), lathe([(0, -1.18), (.058, -1.18), (.05, -1.24), (0, -1.26)], b, 48, .012)]
    place(parts + h, (-.13, .13, .5), (0, 0, 42))


@badge('boat-scientist', 'learning')
def _():
    glass = clear('#f0fbff', .01, ior=1.07); parts = [lathe([(.0, -.55), (.42, -.55), (.47, -.5), (.45, -.42), (.13, .16), (.12, .5), (.16, .54), (.14, .56), (.1, .53)], glass, 96, .05), lathe([(0, -.53), (.41, -.53), (.45, -.49), (.43, -.41), (.27, -.115), (0, -.115)], enamel('#1fd0c4', '#04607e', 'none', .06), 96, .035, weight=1.5), lathe([(0, .44), (.1, .44), (.125, .62), (.115, .66), (0, .66)], grain('#c79a63', '#8a6235', 60, .9, .5), 40, .012)]
    parts += [ring(.137, .014, metal(GOLD, .14), (0, .3, 0), (90, 0, 0), 64)] + [box((.1 if i % 2 else .16, .012, .012), paint('#ffffff', .5), (.03 if i % 2 else .0, -.02 - i * .085, .2 + i * .056), .003, (-27, 0, 0)) for i in range(5)]
    parts += [ball(p, r, paint('#c9fff7', .08, .1), 20, 14) for p, r in (((-.1, -.1, .12), .05), ((.06, -.09, .16), .07), ((.17, -.11, .05), .04), ((-.02, -.1, .24), .035), ((-.2, -.12, .02), .035))]; place(parts, (-.12, .0, .42), (8, 0, -6), 1.05)
    c = enamel('#ff7a59', '#b3261e', 'none', .06); t = [lathe([(.075, .4), (.075, -.36), (.055, -.43), (0, -.46), (0, -.44)], glass, 48, .02), lathe([(0, .12), (.062, .12), (.062, -.36), (.045, -.42), (0, -.44)], c, 48, .012, weight=1.3), ring(.082, .012, glass, (0, .4, 0), (90, 0, 0), 48)]; place(t, (.5, -.05, .4), (0, 0, -16))
    bubbles([(-.2, .66, .4, .05), (-.05, .76, .38, .035), (.06, .62, .42, .026)], '#aef6ea'); model('krill', .3, (.36, .5, .22), (0, 75, 14))


# --- conservation -----------------------------------------------------------------------------------------
@badge('first-clean-up', 'conservation')
def _():
    model('litter-bottle', 1.2, (-.02, .1, .47), (90, 0, 8), 1.8)
    hand([(58, 66, 40), (62, 68, 40), (62, 68, 40), (58, 66, 40)], [(20, 0, 0), (30, 0, 12), (30, 0, 16)], (0, 0, 0, 0), 1.0, (.27, -.14, .24), (0, 0, 74)); cuff((.23, -.13, .24), (180, 0, 74), .13, .36); bubbles([(.5, .46, .26, .05), (.57, .3, .22, .032)])


@badge('clean-site', 'conservation', colour='#36b7a8', deep='#063b4a')
def _():
    t = np.linspace(0, PI, 60); prof = [(.5 * math.sin(a) * math.sin(a / 2) ** 1.25 + 1e-4, .62 * math.cos(a) + .04) for a in t]; lathe_ = lathe(prof, clear('#c9f4ff', .0, ior=1.12), 96, 0, smooth=180); place(lathe_, (0, .08, .42), scale=(1.02, 1.02, .8))
    model('clownfish', .46, (.0, -.1, .42), (0, 60, 0), 2); model('flora-seagrass', .42, (-.02, -.3, .34))
    for k, (y, z, c, d) in enumerate(((-.4, .2, '#2a9fd0', '#0b4f86'), (-.52, .34, '#46c3e6', '#0f6ca3'), (-.64, .48, '#7fe0f2', '#1c8dbd'))):
        x = np.linspace(-.72 + .06 * k, .72 - .06 * k, 90); top = y + .055 * np.sin(x * 11 + k * 1.9); top *= 1; o = list(zip(x, top)) + [(q, max(-.8, -math.sqrt(max(0, .8 ** 2 - q * q)))) for q in x[::-1]]
        plate(o, .1, enamel(c, d, 'none', .07), at=(0, 0, z - .08), bevel=.025, weight=1.3)
    for x, y, s in ((.5, .5, .1), (-.5, .42, .075), (.58, .22, .05)): plate([(s * r * math.cos(a), s * r * math.sin(a)) for a, r in zip(np.arange(8) * PI / 4 + PI / 2, [1, .28] * 4)], .04, metal('#ffffff', .06, .1), at=(x, y, .16), bevel=.008)


@badge('litter-expert', 'conservation')
def _():
    e = enamel('#8fe06a', '#2c8f3c', 'none', .1); parts = []
    for i in range(3):
        w = .115; p = [(-.33, -.44 - w), (.2, -.44 - w), (.2, -.44 - w * 2), (.46, -.44), (.2, -.44 + w * 2), (.2, -.44 + w), (-.22, -.44 + w), (-.33, -.44)]
        o = plate(p, .13, e, bevel=.03, weight=1.4);
        bend(o, lambda q: np.stack([q[:, 0], q[:, 1] + .22 * np.clip(-q[:, 0] - .12, 0, 1) ** 1.2, q[:, 2] + .07 * np.sin(q[:, 0] * 3)], -1)); place(o, turn=(0, 0, i * 120)); parts.append(o)
    place(parts, (0, -.02, .2), (0, 0, 0), 1.12)
    model('litter-can', .46, (-.15, -.05, .46), (90, 20, 14), 1.8); model('litter-bottle', .64, (.14, .04, .5), (90, 0, -18), 1.8)

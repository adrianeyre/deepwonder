"""Every part of the Avatar. Each function gives a Shape that fits all bodies and faces.

A slot is "<colour>:<material>". The colour is main, accent, trim, glow or fixed, and the game fills it in.
"""
import numpy as np
import human as H
import shape as S
import clothes as C
from shape import J, ix, VARIANTS, JOINT, EYE, EYES, HEAD, grid, tube, lathe, block, loft, shell, mirror, spline

ARM = ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
NV = len(VARIANTS); TAU = 2 * np.pi
at = lambda b, *o: JOINT[:, ix(b)] + np.asarray(o if o else (0, 0, 0), float)          # near a joint, in each variant
eye = lambda x=0, y=0, z=0: EYE + np.array([x, y, z], float)
both = lambda s: s + mirror(s)
def near(s, form=None):
    """Weights copied from the closest point of the smoothed body, so that a loose part moves with it."""
    f = form or C.form(); P = f.P[0]; W = np.empty((s.P.shape[1], s.W.shape[1])); q = s.P[0]
    for i in range(0, len(q), 400):
        d = ((q[i:i + 400, None] - P[None]) ** 2).sum(-1); j = np.argpartition(d, 8, 1)[:, :8]; w = 1 / (np.take_along_axis(d, j, 1) + 1e-6); W[i:i + 400] = (f.W[j] * w[..., None]).sum(1) / w.sum(1)[:, None]
    s.W = W; return s
_loose = [False]  # True while a jacket is being made: it hangs straight past the waist, and so does everything on it.
def _waist(y): return .017 * np.exp(-((y - .815) / .075) ** 2) * _loose[0]
def on(x, y, back=False, off=.0):
    """Points on the front (or back) of the smoothed trunk at x and height y, given on the medium body and moved with the joints."""
    f = C.form(); x, y = np.ravel(x), np.ravel(y); P = f.P[0]; ok = (C.group(f.W, 'spine', 'pelvis', 'clavicle') > .5) & ((P[:, 2] < 0) if back else (P[:, 2] > .02)); c = np.where(ok)[0]
    d = (P[c][None, :, 0] - x[:, None]) ** 2 + (P[c][None, :, 1] - y[:, None]) ** 2; j = np.argsort(d, 1)[:, :5]; w = 1 / (np.take_along_axis(d, j, 1) + 1e-7); w /= w.sum(1, keepdims=True); N = f.normals(); i = c[j]
    return (f.P[:, i] * w[None, ..., None]).sum(2) + (N[:, i] * w[None, ..., None]).sum(2) * (np.asarray(off) + _waist(y)[None, :, None]), (f.W[i] * w[..., None]).sum(1)
def strip(xy, width, off=.0, thick=.004, slot='trim:webbing', back=False, n=40):
    """A strap that lies on the trunk along a line of (x, y) points."""
    xy = np.asarray(xy, float); t = np.linspace(0, 1, len(xy)); T = np.linspace(0, 1, n); x, y = spline(t, xy[:, 0], T), spline(t, xy[:, 1], T); dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy); nx, ny = -dy / l, dx / l; rows, W = [], None
    for k, o in ((-1, 0), (-1, thick), (-.9, thick * 1.3), (.9, thick * 1.3), (1, thick), (1, 0)):
        q, w = on(x + nx * width / 2 * k, y + ny * width / 2 * k, back, off + o); rows.append(q); W = w if W is None else np.concatenate([W, w])
    return grid(np.stack(rows, 1), W, slot, flip=back)

# ---- suits -----------------------------------------------------------------------------------------------------
def _side(P): return np.abs(P[:, 0]) - .088 - .02 * np.cos((P[:, 1] - .8) * 9)
def _yoke(P): return np.maximum(P[:, 1] - 1.0 + .25 * np.abs(P[:, 0]), -1)
def _suit(sleeves=.004, legs=.008, thick=.006, neck=-.045, elbow=None, knee=None, calm=60):
    s = C.form(calm); s = s.cut(C.cover(s, wrist=sleeves, ankle=legs, neck=neck, elbow=elbow, knee=knee)); s.grow(thick); s.paint('main:neoprene'); return s
def _pad(P, joint, r, sy=1.0):
    k = J(joint); q = P - k; return r - np.sqrt(q[:, 0] ** 2 + (q[:, 1] / sy) ** 2 + np.minimum(0, q[:, 2] + .01) ** 2 * 4)
def _zip(y0, y1, back=True, x=0.0, off=.007):
    z = strip([(x, y0), (x, (y0 + y1) / 2), (x, y1)], .011, off, .0022, 'trim:rubber', back); p, w = on([x], [y1 - .012], back, off + .006); pull = lathe([(0, 0), (.001, .0035), (.02, .003), (.022, 0)], p[:, 0], (0, -1, 0), 'spine_03', 'fixed:metal', 12); return z + pull
def suit_full():
    s = _suit(); s = s.split(lambda P: np.minimum(_side(P), 1.06 - P[:, 1]), 'accent:neoprene', 'trim:stitch').hem(.004, 'trim:neoprene'); return s + _zip(.80, 1.075)
def suit_shorty():
    s = _suit(elbow=.03, knee=.05); s = s.split(_yoke, 'accent:neoprene', 'trim:stitch').hem(.004, 'trim:neoprene'); return s + _zip(.80, 1.075)
def suit_hooded():
    s = _suit(); s = s.split(lambda P: .035 - np.abs(P[:, 0] - .0), 'accent:neoprene', 'trim:stitch').hem(.004, 'trim:neoprene'); return s + _hood('main:neoprene') + _zip(.86, 1.05, False, 0)
def _hood(slot, off=.006):
    h = shell(None, (-80, 90), off, 96, 60, calm=8); h.paint(slot); a, b = h.a, h.b; e = HEAD[0]; q = h.P[0] - e; face = 1 - np.sqrt((q[:, 0] / .054) ** 2 + ((q[:, 1] + .036) / .072) ** 2); h = h.cut(np.where(q[:, 2] > 0, -face, 1) + 1e-6); h.hem(.003, 'trim:neoprene')
    neck = _collar([(.052, .062, -.050, .0), (.050, .058, -.015, .0), (.058, .066, .02, .004)], slot); return h + neck
def _collar(rings, slot, n=64, bend=.0):
    """Rings round the neck: (half width, half depth, height from the neck joint, forwards)."""
    a = np.linspace(0, TAU, n, endpoint=False); r = np.asarray(rings, float); T = np.linspace(0, 1, 20); r = np.stack([spline(np.linspace(0, 1, len(r)), r[:, k], T) for k in range(4)], 1); nk, hd = at('neck_01'), at('head'); out = []
    for w, d, y, z in r:
        t = np.clip(y / .08, -1, 1); c = nk + (hd - nk) * t + np.array([0, 0, z]); out.append(c[:, None] + np.stack([np.sin(a) * w, 0 * a - np.cos(a) * bend, np.cos(a) * d], -1)[None])
    k = np.clip((r[:, 2] + .05) / .11, 0, 1); W = np.zeros((len(r) * n, len(H.BONES))); kk = np.repeat(k, n); W[:, ix('head')] = kk ** 2; W[:, ix('neck_01')] = kk * (1 - kk) + kk * 0 + (1 - kk) * kk; W[:, ix('spine_03')] = (1 - kk) ** 2; W /= W.sum(1, keepdims=True); return grid(np.stack(out, 1), W, slot, close_v=True, flip=True)
def suit_longjohn():
    base = _suit(); base = base.split(lambda P: 1.0 - np.abs(P[:, 0]) * 2 - P[:, 1], 'accent:neoprene', 'trim:stitch').hem(.004, 'trim:neoprene')
    j = C.form(); f = C.reach(j); arm = C.group(j.W, 'upperarm', 'lowerarm', 'hand') > .5; j = j.cut(np.minimum(np.minimum(np.where(arm, 1, j.P[0][:, 1] - .73), f['elbow'] - .05), f['neck'] + .03)); j.grow(.0125); j.paint('main:neoprene'); return base + j.hem(.005, 'trim:neoprene') + _zip(.74, 1.05, False, 0, .0135)
def suit_dry():
    s = C.form(90); f = C.reach(s); s = s.cut(C.cover(s, wrist=.004, ankle=-.01, neck=-.035)); P = s.P[0]; loose = .012 + .0022 * np.sin(P[:, 1] * 62 + np.sin(P[:, 0] * 25) * 1.2) * np.clip(1 - np.abs(P[:, 1] - .36) * 6, 0, 1) + .0014 * np.sin(P[:, 1] * 45 + P[:, 0] * 38 + np.sin(P[:, 2] * 30))
    s.grow(loose); s.paint('main:shell'); s = s.split(lambda P: P[:, 1] - 1.0 + .0 * P[:, 0], 'accent:shell', 'trim:rubber', .004); s = s.split(lambda P: np.maximum(_pad(P, 'calf_l', .055, 1.35), _pad(P, 'calf_r', .055, 1.35)), 'trim:rubber'); s.hem(.012, 'trim:rubber')
    z = strip([(-.085, 1.0), (0, .90), (.085, .80)], .022, .014, .004, 'trim:rubber'); v = lathe([(0, 0), (0, .016), (.006, .016), (.009, .012), (.012, .012), (.013, 0)], on([-.05], [.90], False, .015)[0][:, 0], (0, 0, 1), 'spine_03', 'fixed:plastic', 32); return s + z + v + _collar([(.043, .049, -.03, 0), (.041, .046, -.005, 0), (.042, .047, .012, 0)], 'trim:rubber')
def suit_steamer():
    s = _suit(thick=.0075); s = s.split(lambda P: np.maximum(_pad(P, 'calf_l', .05, 1.4), _pad(P, 'calf_r', .05, 1.4)), 'trim:rubber', 'trim:stitch'); s = s.split(lambda P: np.minimum(np.abs(P[:, 0]) - .045, np.minimum(P[:, 1] - .92, 1.2 - P[:, 1])), 'accent:neoprene', 'trim:stitch'); s.hem(.004, 'trim:neoprene'); return s + _zip(1.06, 1.0, False, 0)

# ---- hands and feet ----------------------------------------------------------------------------------------------
def _hand(side='l', wrist=-.02):
    s = S.body(); f = C.reach(s)[f'wrist_{side}']; return s.cut(np.where(f < .9, .03 - wrist - f, -1.))
def _glove(grow=.0022, cuff=.045, slot='main:neoprene', tips=None):
    s = S.body(); f = C.reach(s)['wrist_l']; s = s.cut(np.where(f < .9, cuff - f, -1.)).subdivide(); s.smooth(2); s.uv = None
    if tips is not None: s = s.cut(tips(s))
    s.grow(grow); return s.paint(slot)
def _past(s, fingers, t):
    """Below zero beyond a point t along the first finger bone."""
    k = np.ones(s.P.shape[1])
    for f in fingers:
        a, b = J(f + '_01_l'), J(f + '_02_l'); u = S.along(s.P[0], a, b); m = C.group(s.W, f) > .5; k = np.where(m, t - u, k)
    return k
def _palm(P): a, b = J('hand_l'), J('middle_02_l'); n = np.cross(J('index_01_l') - J('hand_l'), J('pinky_01_l') - J('hand_l')); n /= np.linalg.norm(n); return ((P - (a + b) / 2) @ n)
def glove_five():
    s = _glove(); s = s.split(lambda P: _palm(P) - .002, 'accent:rubber'); return both(s.hem(.002, 'trim:neoprene') + _strap())
def _strap(): a, b = at('hand_l'), at('lowerarm_l'); d = (b - a)[0]; d /= np.linalg.norm(d); return lathe([(.018, .0225), (.018, .0265), (.036, .0275), (.036, .0235)], a, d, 'hand_l', 'trim:webbing', 40, squash=.86)
def glove_fingerless(): s = _glove(.0020, .035, 'main:cloth', lambda s: _past(s, ('index', 'middle', 'ring', 'pinky', 'thumb'), .75)); s = s.split(lambda P: _palm(P) - .002, 'accent:rubber'); return both(s.hem(.002, 'trim:cloth') + _strap())
def glove_reef():
    s = _glove(.0014, .06, 'main:cloth'); a, b = J('hand_l'), J('middle_01_l'); s = s.split(lambda P: .010 - np.abs(np.abs(S.along(P, a, b) - .55) - .28) * .09, 'accent:cloth'); return both(s.hem(.0015, 'trim:cloth'))
def glove_mitt():
    s = _glove(.0038, .06, 'main:neoprene', lambda s: _past(s, ('middle', 'ring', 'pinky'), .35)); s = s.split(lambda P: _palm(P) - .003, 'accent:rubber'); s.hem(.003, 'trim:neoprene'); m = lambda n, v: (JOINT[v, ix(f'middle_0{n}_l')] + JOINT[v, ix(f'ring_0{n}_l')] + JOINT[v, ix(f'pinky_0{n}_l')]) / 3
    R = []; a = np.linspace(0, TAU, 40, endpoint=False)
    for v in range(NV):
        c = [m(1, v), m(2, v), m(3, v), m(3, v) + (m(3, v) - m(2, v)) * .75]; w = JOINT[v, ix('pinky_01_l')] - JOINT[v, ix('middle_01_l')]; w /= np.linalg.norm(w); T = np.linspace(0, 1, 14); q = np.stack([spline(np.linspace(0, 1, 4), np.array(c)[:, k], T) for k in range(3)], 1); q[0] -= (q[1] - q[0]) * 1.2; d = np.gradient(q, axis=0); rr = []
        for i in range(14): u = np.cross(d[i], w); u /= np.linalg.norm(u); e = np.sqrt(max(0, 1 - (max(0, T[i] - .72) / .28) ** 2)) + .02; rr.append(q[i] + (np.cos(a)[:, None] * w * .0235 + np.sin(a)[:, None] * u * .0125) * e)
        R.append(rr)
    W = np.zeros((14 * 40, len(H.BONES))); t = np.repeat(np.linspace(0, 1, 14), 40)
    for n, c in ((1, .15), (2, .5), (3, .85)): W[:, ix(f'ring_0{n}_l')] = np.clip(1 - np.abs(t - c) / .35, 0, 1) + (1e-3)
    W /= W.sum(1, keepdims=True); return both(s + loft(np.array(R), W, 'main:neoprene'))
def _shoe(grow=.004, top=.066, toe=.0):
    """A shoe round the left foot, made of slices from heel to toe, with an ankle above it. No toes show."""
    c = at('foot_l') - J('foot_l'); T = np.linspace(0, 1, 34); n = 44; a = np.linspace(0, TAU, n, endpoint=False); k = [0, .06, .2, .38, .55, .72, .86, .96, 1]; g = grow
    wid = spline(k, [.012, .022, .028, .029, .031, .036, .034, .022, .006], T) + g; hi = spline(k, [.030, .050, .062, .066, .056, .042, .032, .024, .013], T) + g; mid = spline(k, [.151, .151, .151, .152, .154, .156, .155, .153, .152], T); z = spline(k, [-.040, -.034, -.014, .018, .055, .092, .125, .147, .156 + toe], T); z = z + np.where(T > .5, g, -g) * np.abs(T - .5) * 2; rows = []
    for w, h, m, q in zip(wid, hi, mid, z): cx, sy = np.cos(a), np.sin(a); y = np.where(sy > 0, h * np.abs(sy) ** .85, 0 * a); base = -.002 - g * .6; rows.append(np.stack([m + w * np.sign(cx) * np.abs(cx) ** .75, base + (y + .008 * (1 + np.minimum(sy, 0))) * (h + .012) / (h + .008), np.full(n, q)], -1))
    s = loft(np.stack(rows)[None] + c[:, None, None], 'foot_l', 'x', caps=True).weld(); P = s.P[0]; u = H.smooth(.085, .12, P[:, 2]); s.W = np.tile(S.rigid('foot_l'), (len(P), 1)) * (1 - u)[:, None] + S.rigid('ball_l') * u[:, None]
    f = S.body(); r = C.reach(f)['ankle_l']; up = np.linspace(.0, top + .012, 14); foot = J('foot_l'); calf = J('calf_l'); d = (calf - foot) / np.linalg.norm(calf - foot); A = []
    for v in range(NV):
        fv, cv = JOINT[v, ix('foot_l')], JOINT[v, ix('calf_l')]; dv = (cv - fv) / np.linalg.norm(cv - fv); A.append([[fv + dv * (h - .012) + np.array([np.cos(q) * (.0265 + g + .004 * h / .06), 0, np.sin(q) * (.031 + g + .002 * h / .06) + .000]) for q in a] for h in up])
    k = loft(np.array(A), 'foot_l', 'x', flip=False); w = np.clip((np.repeat(up, n) - .03) / .05, 0, 1)[:, None] * .6; k.W = S.rigid('foot_l') * (1 - w) + S.rigid('calf_l') * w; return s, k
def boot_l(slot='trim:neoprene', g=.004): s, k = _shoe(g); s.paint(slot); k.paint(slot); s = s.split(lambda P: .004 - P[:, 1], 'trim:rubber'); return s + k.hem(.003)
def boot(): return both(boot_l())
def _blade(outline, thick=.0035, ribs=(), slot='main:plastic', hole=None, drop=.12, bend=.0, y=.018, nu=33, nv=40):
    """A blade in front of the left foot. outline(t) -> (left, right) in metres."""
    t = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); L = np.array([outline(k) for k in t]); z0, z1 = .115, .115 + drop; rows = []
    for sgn in (1, -1):
        x = L[None, :, 0] + (u[:, None] + 1) / 2 * (L[None, :, 1] - L[None, :, 0]); z = z0 + (z1 - z0) * t[None] - .012 * np.abs(u[:, None]) ** 3 * t[None]; r = sum(np.exp(-((u[:, None] - c) / w) ** 2) * h for c, w, h in ribs) if ribs else 0; h = y - bend * t[None] ** 2 + sgn * (thick / 2 * (1 - .55 * t[None]) * np.sqrt(np.clip(1.02 - np.abs(u[:, None]) ** 8, 0, 1)) + r * (1 - .8 * t[None])); rows.append(np.stack([x, np.broadcast_to(h, x.shape), z], -1))
    a = at('ball_l') * [1, 0, 1] - J('ball_l') * [1, 0, 1]; mk = lambda q, f: grid(np.stack([q + d for d in a]), 'ball_l', slot, flip=f); top, bot = mk(rows[0], False), mk(rows[1], True)
    ed = [np.stack([rows[0][i], rows[1][i]], 0) for i in (0, -1)]; ex = mk(ed[0], True) + mk(ed[1], False) + mk(np.stack([rows[0][:, -1], rows[1][:, -1]], 0), False) + mk(np.stack([rows[0][:, 0], rows[1][:, 0]], 0), True); s = (top + bot + ex).weld(1e-6)
    if hole is not None: s = s.cut(hole(s.P[0]))
    return s
def _pocket(slot='main:rubber', open_heel=False):
    s, _ = _shoe(.0085); P = s.P[0]; s = s.cut(np.where(P[:, 2] < .030, (.026 if open_heel else .040) - P[:, 1], .090 - P[:, 1]) if not open_heel else np.minimum(P[:, 2] + .030 - P[:, 1] * .6, np.where(P[:, 2] < .030, .026 - P[:, 1], 1))); s.paint(slot); return s.hem(.003, 'trim:rubber')
def _fin(blade, slot='main:rubber', heel=False):
    a = np.array([J('foot_l')[0], 0, 0]); s = boot_l() + _pocket(slot, heel) + blade
    if heel:
        p = np.array([[.195, .035, .03], [.19, .045, -.02], [.152, .05, -.046], [.114, .045, -.02], [.110, .035, .03]]); s = s + tube(p[None] + (at('foot_l') - J('foot_l'))[:, None], .0055, 'foot_l', 'trim:rubber', 12, .5, steps=40)
        for x in (.194, .111): s = s + block((.010, .016, .026), np.array([x, .036, .026]) + (at('foot_l') - J('foot_l')), 'foot_l', 'fixed:plastic', .5)
    return both(s)
_c = .152
def fin_paddle(): return _fin(_blade(lambda t: (_c - .045 - .035 * t ** .6, _c + .045 + .035 * t ** .6), ribs=((-.92, .07, .005), (.92, .07, .005), (-.35, .05, .002), (.35, .05, .002)), drop=.27, bend=.02))
def fin_split(): return _fin(_blade(lambda t: (_c - .042 - .045 * t, _c + .042 + .045 * t), ribs=((-.9, .06, .006), (.9, .06, .006)), drop=.30, hole=lambda P: np.maximum(np.abs(P[:, 0] - _c) - .001 - .012 * np.clip((P[:, 2] - .19) / .2, 0, 1), .185 - P[:, 2]), bend=.03), heel=True)
def fin_long(): return _fin(_blade(lambda t: (_c - .045 - .028 * t ** .5, _c + .045 + .028 * t ** .5), ribs=((-.95, .05, .006), (.95, .05, .006)), drop=.46, bend=.05, nv=60))
def fin_travel(): return _fin(_blade(lambda t: (_c - .048 - .034 * np.sin(t * 1.9), _c + .048 + .034 * np.sin(t * 1.9)), ribs=((0, .10, .003), (-.55, .06, .002), (.55, .06, .002)), drop=.18, bend=.01), heel=True)
def fin_vented():
    h = lambda P: np.min([np.sqrt(((P[:, 0] - _c - x) / .015) ** 2 + ((P[:, 2] - .165) / .011) ** 2) - 1 for x in (-.045, 0, .045)], 0); return _fin(_blade(lambda t: (_c - .055 - .03 * t ** .5, _c + .055 + .03 * t ** .5), thick=.006, ribs=((-.95, .06, .007), (.95, .06, .007), (-.33, .05, .004), (.33, .05, .004)), drop=.25, hole=h, bend=.015, nu=61, nv=70), heel=True)

# ---- masks -------------------------------------------------------------------------------------------------------
def _ring(w, h, n=96, p=2.6, notch=0.0, nw=.018, cy=0.0, taper=0.0):
    """An outline in front of the face, round from the player's left. notch lifts the lower middle over the nose."""
    a = np.linspace(0, TAU, n, endpoint=False); c, s = np.cos(a), np.sin(a); x = w * np.sign(c) * np.abs(c) ** (2 / p); y = h * np.sign(s) * np.abs(s) ** (2 / p); x = x * (1 + taper * y / h); y = y + notch * np.exp(-(x / nw) ** 2) * (s < 0); return x, y + cy
def _band(prof, slot, x, y, zf, curve):
    """A loop round the face made of rings: (scale, forward from the rim)."""
    out = [np.stack([np.broadcast_to(x * k, zf.shape), EYE[:, 1:2] + y * k, zf + f - curve * (x * k) ** 2 * 1.0], -1) for k, f in prof]; return grid(np.stack(out, 1), 'head', slot, close_v=True)
def _mask(x, y, front, curve=2.2, frame='main:plastic', skirt='trim:rubber', wide=1.0, deep=.0):
    xs, ys = x * 1.10, y * 1.12; zs = S.face_z(xs, ys); zf = np.broadcast_to((EYE[:, 2:3] + front), (NV, len(x))).copy(); rows = []
    for t, sc in ((0, 1.10), (.12, 1.13), (.5, 1.06), (.85, 1.0), (1, 1.0)): rows.append(np.stack([np.broadcast_to(x * sc, zf.shape), EYE[:, 1:2] + y * sc, zs * (1 - t) + (zf - curve * x ** 2) * t + .0015], -1))
    s = grid(np.stack(rows, 1), 'head', skirt, close_v=True, flip=True); fr = _band(((1.0, -.006), (1.05, -.005), (1.06, .001), (1.03, .005), (.95, .005), (.93, .001), (.95, -.006)), frame, x, y, zf, curve); return s + fr, zf
def _lens(x, y, zf, curve, k=.955, slot='fixed:glass', f=.001):
    r = np.linspace(0, 1, 10); q = np.stack([np.stack([np.broadcast_to(x * k * t, zf.shape), EYE[:, 1:2] + (y - y.mean()) * k * t + y.mean() * k, zf + f - curve * (x * k * t) ** 2], -1) for t in r], 1); return grid(q, 'head', slot, close_v=True)
def _headstrap(w=.07, y=.0, slot='trim:rubber', z=.03, wide=.020):
    """Goes round the back of the head from the sides of the mask, over the hair."""
    a = np.linspace(-2.05, 2.05, 60) + np.pi; d = np.stack([np.sin(a), np.full_like(a, .12), np.cos(a)], -1); r = S.skull(d, True); rows = []
    for k, o in ((-1, .002), (-1, .0055), (1, .0055), (1, .002)): p = HEAD[:, None] + np.stack([np.sin(a) * (r + o), np.full_like(r, -.012) + k * wide / 2 * (1 + .5 * np.exp(-((a - np.pi) / .5) ** 2)), np.cos(a) * (r + o)], -1); rows.append(p)
    s = grid(np.stack(rows, 1), 'head', slot, flip=True)
    for sg in (1, -1): s = s + block((.008, .020, .022), eye(sg * (w + .003), -.002, -.030 + z * .3), 'head', 'fixed:plastic', .5)
    return s
def mask_two():
    x, y = _ring(.066, .034, notch=.020, cy=-.004); s, zf = _mask(x, y, .034); s = s + _headstrap()
    for sg in (1, -1): lx, ly = _ring(.028, .026, p=2.8, cy=-.001); X = lx + sg * .0325; z = np.broadcast_to(EYE[:, 2:3] + .036, (NV, len(X))); s = s + _lens(lx, ly, z, 0, 1.0).copy().__class__(_lens(lx, ly, z, 0, 1.0).P + [sg * .0325, 0, -2.2 * .0325 ** 2], np.tile(S.rigid('head'), (960, 1)), _lens(lx, ly, z, 0).faces, None, ['fixed:glass'] * len(_lens(lx, ly, z, 0).faces)); b = _band(((1.0, -.003), (1.1, -.003), (1.12, .003), (1.0, .004)), 'accent:plastic', lx, ly, np.array(z), 0); b.P = b.P + [sg * .0325, 0, -2.2 * .0325 ** 2]; s = s + b
    return s
def mask_single(): x, y = _ring(.067, .037, notch=.022, cy=-.003); s, zf = _mask(x, y, .036); return s + _lens(x, y, zf, 2.2) + _headstrap() + _band(((.96, .0045), (.93, .0062), (.90, .0045)), 'accent:plastic', x, y, zf, 2.2)
def mask_frameless(): x, y = _ring(.063, .035, notch=.018, cy=-.003, p=2.3); s, zf = _mask(x, y, .029, frame='trim:rubber', skirt='main:rubber'); return s + _lens(x, y, zf, 2.2, .99, f=.004) + _headstrap(slot='main:rubber')
def mask_panoramic(): x, y = _ring(.073, .037, notch=.022, cy=-.003, p=3.4); s, zf = _mask(x, y, .040, curve=4.6); s = s + _lens(x, y, zf, 4.6) + _headstrap(.076); return s + sum_([tube(np.stack([np.stack([np.full(9, sg * .043), EYE[v, 1] + np.linspace(-.036, .033, 9), np.full(9, EYE[v, 2] + .042 - 4.6 * .043 ** 2)], -1) for v in range(NV)]), .0028, 'head', 'accent:plastic', 10) for sg in (1, -1)])
def sum_(l):
    r = l[0]
    for q in l[1:]: r = r + q
    return r
def mask_full():
    x, y = _ring(.066, .062, cy=-.030, p=2.4, taper=.10); s, zf = _mask(x, y, .040, curve=3.2); s = s + _lens(x, y, zf, 3.2) + _headstrap(.07)
    p = np.stack([np.array([[0, e[1] + .034, e[2] + .036], [0, e[1] + .065, e[2] + .034], [0, e[1] + .11, e[2] + .012], [0, e[1] + .17, e[2] - .008], [0, e[1] + .245, e[2] - .012]]) for e in EYE]); s = s + tube(p, [.014, .013, .012, .012, .012], 'head', 'main:plastic', 24, 1.5, steps=36)
    return s + lathe([(0, 0), (0, .017), (.004, .0195), (.03, .0195), (.036, .015), (.037, 0)], eye(0, .235, -.012), (0, 1, 0), 'head', 'accent:plastic', 32) + _mouth(x, y)
def _mouth(x, y):
    m = lathe([(0, .016), (.006, .018), (.009, .014), (.010, 0)], eye(0, -.066, .032), (0, -.25, 1), 'head', 'accent:plastic', 32); return m

# ---- tanks and torches -------------------------------------------------------------------------------------------
def _cylinder(x, y, z, r, l, slot='main:paint', bone='spine_02', valve=True):
    c = at('spine_03') * [0, 1, 1] + np.array([x, y, z]); s = lathe([(0, 0), (0, r * .7), (.006, r * .93), (.02, r), (l - r, r), (l - r * .5, r * .86), (l - r * .12, r * .5), (l, r * .3), (l + .012, r * .28)], c, (0, 1, 0), bone, slot, 48); s = s + lathe([(0, r), (0, r * 1.035), (.05, r * 1.035), (.05, r)], c - [0, .004, 0], (0, 1, 0), bone, 'trim:rubber', 48) + lathe([(0, r + .0004), (.03, r + .0004)], c + np.array([0, l * .52, 0]), (0, 1, 0), bone, 'accent:paint', 48)
    if valve: t = c + np.array([0, l + .012, 0]); s = s + lathe([(0, .011), (.022, .011), (.026, .008), (.026, 0)], t, (0, 1, 0), bone, 'fixed:metal', 24) + lathe([(-.03, 0), (-.03, .012), (-.014, .012), (-.012, .007), (.012, .007), (.014, .012), (.016, .012), (.017, 0)], t + [0, .012, 0], (1, 0, 0), bone, 'fixed:metal', 24)
    return s
def _vest():
    f = C.form(); P = f.P[0]; ok = C.group(f.W, 'spine', 'pelvis', 'clavicle') > .55; ax = np.abs(P[:, 0]); y = P[:, 1]; fr = P[:, 2] > .012
    k = np.where(fr, np.minimum(.028 - np.abs(ax - .067), y - .80), .095 - ax); k = np.maximum(k, np.where(fr, .022 - np.abs(y - .765), .03 - np.abs(y - .77))); k = np.minimum(np.minimum(k, y - .735), 1.045 - y + np.where(fr, 0.03, 0)); v = f.cut(np.where(ok, k, -.05)); v.grow(.0135); v.paint('trim:cloth'); v.hem(.007, 'trim:webbing')
    for sg in (1, -1): v = v + block((.026, .018, .008), on([sg * .067], [.90], False, .018)[0][:, 0], 'spine_03', 'fixed:plastic', .5) + block((.05, .055, .012), on([sg * .078], [.80], False, .017)[0][:, 0], 'spine_02', 'accent:cloth', .4)
    return v + block((.046, .034, .008), on([0], [.765], False, .017)[0][:, 0], 'spine_01', 'fixed:plastic', .4)
def _reg(x0, y0, z0):
    """The hose over the shoulder, and the regulator at the mouth."""
    sp, hd = at('spine_03'), eye(0, 0, 0); P = np.stack([[[x0, sp[v, 1] + y0, sp[v, 2] + z0], [-.05, sp[v, 1] + y0 + .035, sp[v, 2] + z0 + .02], [-.115, hd[v, 1] - .115, hd[v, 2] - .075], [-.115, hd[v, 1] - .092, hd[v, 2] - .01], [-.075, hd[v, 1] - .074, hd[v, 2] + .045], [-.03, hd[v, 1] - .070, hd[v, 2] + .052]] for v in range(NV)]); s = tube(P, .0052, 'head', 'trim:rubber', 12, steps=60); k = np.repeat(np.clip((np.linspace(0, 1, 62) - .15) / .4, 0, 1)[None], 12, 0).ravel(); W = np.zeros((len(k), len(H.BONES))); W[:, ix('head')] = k; W[:, ix('spine_03')] = 1 - k; s.W = W
    c = eye(0, -.070, .044); s = s + lathe([(-.018, .010), (-.012, .013), (-.004, .021), (.008, .0265), (.014, .0265), (.017, .023), (.018, 0)], c, (0, -.05, 1), 'head', 'trim:plastic', 40) + lathe([(.0165, .017), (.020, .016), (.021, 0)], c, (0, -.05, 1), 'head', 'accent:plastic', 32)
    return s + block((.05, .016, .016), c + np.array([0, -.022, .0]), 'head', 'trim:plastic', .5)
def tank_single(): return _vest() + _cylinder(0, -.215, -.135, .058, .33) + _reg(-.02, .135, -.13)
def tank_twin(): s = _vest() + _cylinder(.049, -.205, -.125, .046, .30) + _cylinder(-.049, -.205, -.125, .046, .30); c = at('spine_03') * [0, 1, 1] + np.array([0, .115, -.125]); return s + lathe([(-.049, .006), (.049, .006)], c, (1, 0, 0), 'spine_02', 'fixed:metal', 20) + block((.075, .012, .04), c - [0, .20, -.0], 'spine_02', 'trim:webbing', .4) + _reg(-.049, .125, -.12)
def tank_pony(): return _vest() + _cylinder(.012, -.245, -.128, .048, .40) + _cylinder(-.066, -.19, -.105, .024, .22, 'accent:paint') + _reg(.0, .165, -.125)
def _grip():
    """The middle of the right palm, the way the fingers point, and the way up."""
    k, m, i, p = J('hand_r'), J('middle_01_r'), J('index_01_r'), J('pinky_01_r'); f = m - k; f /= np.linalg.norm(f); n = np.cross(i - k, p - k); n /= np.linalg.norm(n); n = n if n[0] > 0 else -n; return JOINT[:, ix('hand_r')] * .3 + JOINT[:, ix('middle_01_r')] * .7 + n * .024, f, n
def _head(c, d, r, l, slot='main:paint'): return lathe([(-l, 0), (-l, r * .62), (-l + .004, r * .68), (-.03, r * .68), (-.018, r), (-.002, r * 1.06), (.006, r * 1.06), (.008, r * .92)], c, d, 'hand_r', slot, 40) + lathe([(.002, r * .93), (.004, 0)], c, d, 'hand_r', 'glow:glass', 32) + lathe([(-.017, r * 1.0), (-.016, r * 1.09), (-.006, r * 1.12), (-.004, r * 1.05)], c, d, 'hand_r', 'accent:rubber', 40)
def torch_pistol(): c, d, n = _grip(); up = -np.cross(d, np.array([1., 0, 0])); up /= np.linalg.norm(up); return _head(c + d * .055 + up * .035, d, .024, .10) + tube(np.stack([c - up * .03, c, c + up * .03], 1), [.012, .0125, .013], 'hand_r', 'trim:rubber', 16, 1.3, steps=14)
def torch_stick(): c, d, n = _grip(); return _head(c + d * .075, d, .017, .16) + lathe([(-.05, .0118), (-.048, .0132), (.0, .0132), (.002, .0118)], c, d, 'hand_r', 'trim:rubber', 32)
def torch_canister():
    c, d, n = _grip(); s = _head(c + d * .05 - n * .055, d, .021, .055); s = s + block((.012, .034, .05), c - n * .035, 'hand_r', 'trim:plastic', .5); e = at('lowerarm_r'); h = at('spine_01'); P = np.stack([c - n * .055 - d * .01, (c + e) / 2 + [-.03, -.02, -.03], e + [-.05, -.01, -.03]], 1); s = s + tube(P, .0035, 'lowerarm_r', 'trim:rubber', 10, steps=30); return s + lathe([(0, 0), (0, .017), (.004, .019), (.09, .019), (.094, .017), (.094, 0)], e + [-.05, -.05, -.03], (0, 1, 0), 'lowerarm_r', 'main:paint', 32)

# ---- the head: glasses, hearing aids, hats and coverings ---------------------------------------------------------
def _glasses(w, h, p, r, slot='main:plastic', lens='fixed:glass', gap=.0315, drop=-.004, flat=1.0, lift=0.0):
    s = None; z = .0245
    for sg in (1, -1):
        a = np.linspace(0, TAU, 72, endpoint=False); x = w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / p); y = h * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / p) + lift * np.maximum(0, x * sg / w) * np.maximum(0, np.sin(a)); X = sg * gap + x; q = np.stack([X, y + drop, z - 2.6 * X ** 2 + 2.6 * gap ** 2], -1); P = EYE[:, None] + q; f = tube(P, r, 'head', slot, 12, flat, close=True); f2 = grid(np.stack([EYE[:, None] + np.array([sg * gap, drop, z]) * [1, 1, 1] + (q - [sg * gap, drop, z]) * k for k in np.linspace(0, 1, 6)], 1), 'head', lens, close_v=True); s = f + f2 if s is None else s + f + f2
        e = np.stack([EYE + [sg * (gap + w), drop + h * .35, z - 2.6 * (gap + w) ** 2 + 2.6 * gap ** 2], EYE + [sg * .0705, .002, -.012], EYE + [sg * .0745, -.001, -.055], EYE + [sg * .0735, -.010, -.072], EYE + [sg * .071, -.024, -.079]], 1); s = s + tube(e, [r, r * .9, r * .9, r, r * 1.1], 'head', slot, 10, .7, steps=40)
        s = s + tube(EYE[:, None] + np.array([[sg * (gap - w) * .95, drop + .001, z], [sg * .0075, drop - .006, z - .006], [sg * .0085, drop - .011, z - .010]]), .0014, 'head', 'fixed:metal', 8, steps=10)
    return s + tube(EYE[:, None] + np.array([[gap - w, drop + h * .3, z + .001], [0, drop + h * .45, z + .005], [-(gap - w), drop + h * .3, z + .001]]), r * .95, 'head', slot, 10, steps=14)
def glasses_round(): return _glasses(.0215, .0205, 2, .0013, 'main:metal')
def glasses_square(): return _glasses(.0235, .0165, 4, .0024)
def glasses_big(): return _glasses(.0245, .0215, 2.7, .0028, lift=.004)
def glasses_sport(): return _glasses(.0265, .0180, 2.8, .0030, 'main:rubber') + _headstrap(.071, slot='accent:webbing', wide=.012)
_EAR = np.array([.0745, .0, -.062])   # behind the top of the ear, from between the eyes
def _bte(sg, slot='main:plastic'):
    c = EYE + _EAR * [sg, 1, 1]; P = c[:, None] + np.array([[0, .016, .016], [sg * .001, .019, .004], [0, .010, -.008], [-sg * .002, -.006, -.011], [-sg * .003, -.020, -.006]]); return tube(P, [.0025, .0042, .0052, .0052, .003], 'head', slot, 16, .8, steps=30), c
def _aid(sg):
    s, c = _bte(sg); wire = tube(c[:, None] + np.array([[0, .016, .016], [sg * .003, .010, .024], [sg * .0035, -.008, .026], [sg * .001, -.018, .022]]), .0011, 'head', 'fixed:glass', 8, steps=24); return s + wire + block((.007, .010, .010), c + [sg * .000, -.020, .020], 'head', 'accent:plastic', 1)
def hearing_behind(): return _aid(1) + _aid(-1)
def hearing_in(): return sum_([block((.010, .017, .013), EYE + _EAR * [sg, 1, 1] + [sg * .0005, -.018, .020], 'head', 'main:plastic', 1) + lathe([(0, 0), (0, .0025), (.002, .002), (.0022, 0)], EYE + _EAR * [sg, 1, 1] + [sg * .0055, -.015, .020], (sg, 0, .2), 'head', 'accent:plastic', 14) for sg in (1, -1)])
def cochlear():
    s, c = _bte(-1); a = np.array([-.80, .55, -.62]); a /= np.linalg.norm(a); r = S.skull(a[None])[:, 0]; k = HEAD + a * (r[:, None] + .003); disc = lathe([(-.003, .0155), (.001, .0165), (.004, .015), (.0055, .008), (.0058, 0)], k, a, 'head', 'main:plastic', 40) + lathe([(.0052, .005), (.0066, .0048), (.007, 0)], k, a, 'head', 'accent:plastic', 24); return s + disc + tube(np.stack([c + [0, -.004, -.010], (c + k) / 2 + [-.012, -.002, -.012], k + a * .003], 1), .0012, 'head', 'accent:plastic', 8, steps=24)

def _crown(off=.010, brow=8, up=None, slot='main:cloth', nv=40, back=-14, height=0.0):
    """The part of a hat that covers the skull, down to the brow in front and lower behind."""
    low = lambda a: np.radians(brow + (back - brow) * (1 - np.cos(a)) / 2); s = shell(None, (-40, 90), off, 96, 64, slot=slot, calm=14); a, b = s.a, s.b; 
    if up: s.P = s.P + (s.P - HEAD[:, None]) * up(a, b)[None, :, None]
    if height: s.P[..., 1] += height * H.smooth(0, 1.2, b)[None]
    k = b - low(a); s = s.cut(k); return s, low
def _brim(low, prof, off=.010, slot='main:cloth', arc=None, n=120, droop=None, base=.0):
    """A brim that starts from the edge of a crown. prof(azimuth, t) -> (outwards, up) in metres."""
    a = np.linspace(-np.pi, np.pi, n, endpoint=False) if arc is None else np.linspace(-arc, arc, n); b = low(a) + np.radians(base); d = np.stack([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)], -1); r = S.skull(d)
    for _ in range(14): r = (r + (np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 2) / 2 if arc is None else np.concatenate([r[:, :1], (r[:, 1:-1] * 2 + r[:, 2:] + r[:, :-2]) / 4, r[:, -1:]], 1)
    e = HEAD[:, None] + d[None] * (r + off)[..., None]; out = np.stack([np.sin(a), 0 * a, np.cos(a)], -1); rows = []; T = np.linspace(0, 1, 12)
    for th in (.0014, -.0014):
        for t in (T if th > 0 else T[::-1]): u = np.array([prof(q, t) for q in a]); rows.append(e + out[None] * u[None, :, :1] + np.array([0, 1, 0]) * (u[None, :, 1:] + th))
    s = grid(np.stack(rows, 1), 'head', slot, close_v=arc is None); return s
def _hatband(low, off, h=.018, slot='accent:cloth'):
    rows = []; a = np.linspace(-np.pi, np.pi, 120, endpoint=False)
    for t, o in ((0, 0), (0, .002), (1, .002), (1, 0)): b = low(a) + t * h / .085; d = np.stack([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)], -1); r = S.skull(d); [r.__setitem__(slice(None), (r + (np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 2) / 2) for _ in range(14)]; rows.append(HEAD[:, None] + d[None] * (r + off + o)[..., None])
    return grid(np.stack(rows, 1), 'head', slot, close_v=True)
def hat_cap():
    s, low = _crown(.011, 14, back=-10); s = s.split(lambda P: P[:, 2] - .075, 'accent:cloth', 'trim:stitch'); s.hem(.003, 'trim:cloth'); return s + _brim(low, lambda a, t: (t * .062 * np.cos(a * .5 / 1.05 * 1.55) ** .6 if abs(a) < 1.06 else 0, -.016 * t ** 1.4 - .012 * (a / 1.05) ** 2), .011, 'accent:cloth', 1.05) + lathe([(-.002, .006), (.002, .006), (.004, 0)], HEAD + [0, S.skull(np.array([[0, 1., 0]]))[0, 0] + .012, 0], (0, 1, 0), 'head', 'accent:cloth', 20)
def hat_beanie():
    s, low = _crown(.013, 10, lambda a, b: .008 * np.abs(np.sin(a * 24)) * np.clip(1.5 - b, 0, 1), 'main:knit', back=-22, height=.012); s.hem(.004); r = _hatband(low, .0185, .034, 'accent:knit'); g = np.random.default_rng(3); c = HEAD + [0, S.skull(np.array([[0, 1., 0]]))[0, 0] + .045, 0]; b = S.grid; p = lathe([(np.cos(t) * -.028, np.sin(t) * .028) for t in np.linspace(0, np.pi, 24)], c, (0, 1, 0), 'head', 'accent:wool', 40); p.P = p.P + (p.P - c[:, None]) * (g.random(p.P.shape[1]) * .16)[None, :, None]; return s + r + p.weld()
def hat_sun(): s, low = _crown(.012, 10, back=-6, slot='main:straw', height=.01); s.hem(.003); return s + _brim(low, lambda a, t: (t * .085, -.020 * t ** 1.5 + .006 * np.sin(a * 3) * t), .012, 'main:straw') + _hatband(low, .0135, .022)
def hat_bucket(): s, low = _crown(.013, 12, lambda a, b: -.0 * a, back=0, height=.008); s.hem(.003, 'trim:cloth'); return s + _brim(low, lambda a, t: (t * .034, -.034 * t), .013) + _hatband(low, .0135, .012)
def hat_captain():
    s, low = _crown(.012, 14, lambda a, b: .22 * np.exp(-((b - .95) / .28) ** 2), 'main:cloth', back=0, height=.006); s.hem(.003); band = _hatband(low, .0165, .028, 'accent:cloth'); peak = _brim(low, lambda a, t: (t * .045 * np.cos(a * 1.35) ** .5 if abs(a) < 1.1 else 0, -.024 * t - .010 * (a / 1.1) ** 2), .013, 'trim:paint', 1.1); e = EYE + [0, .062, .018]; w = lathe([(-.002, 0), (.002, .011), (.004, .009), (.005, 0)], e, (0, .25, 1), 'head', 'fixed:brass', 24); return s + band + peak + w
def hat_souwester(): s, low = _crown(.014, 12, back=-18, slot='main:shell', height=.004); s = s.split(lambda P: .004 - np.minimum(np.abs(P[:, 0]), np.abs(P[:, 2] - HEAD[0, 2])), 'trim:rubber'); s.hem(.003, 'trim:rubber'); return s + _brim(low, lambda a, t: (t * (.034 + .05 * (1 - np.cos(a)) / 2), -.026 * t - .035 * t ** 1.4 * (1 - np.cos(a)) / 2 + .02 * t * np.exp(-(a / .8) ** 2)), .014, 'main:shell')

def _drape(rings, slot, n=128, fold=.0, k=9, seed=0, bones=None):
    """Cloth that hangs from the head to the shoulders: rings of (half width, half depth, height from the neck joint, forwards, dip at the front)."""
    a = np.linspace(-np.pi, np.pi, n, endpoint=False); r = np.asarray(rings, float); T = np.linspace(0, 1, 40); r = np.stack([spline(np.linspace(0, 1, len(r)), r[:, j], T) for j in range(r.shape[1])], 1); nk, hd = at('neck_01'), at('head'); out = []; y0 = r[0, 2]
    for i, (w, d, y, z, dip) in enumerate(r):
        c = nk + (hd - nk) * [0, 0, 0] + np.array([0, y, z]); t = T[i]; f = 1 + fold * t * (np.sin(a * k + t * 3 + seed) + .5 * np.sin(a * (2 * k + 1) - t * 4)); out.append(c[:, None] + np.stack([np.sin(a) * w * f, -dip * H.smooth(.2, 1, np.cos(a)) - .004 * np.sin(a * 5 + t * 6) * t, np.cos(a) * d * f], -1)[None])
    u = np.repeat(np.clip((r[:, 2] + .03) / .12, 0, 1), n); W = np.zeros((len(u), len(H.BONES))); W[:, ix('head')] = u; W[:, ix('spine_03')] = 1 - u; return grid(np.stack(out, 1), W, slot, close_v=True, flip=False)
def cover_hijab():
    h = shell(lambda a, b: .0014 * np.sin(b * 9 + np.abs(a) * 4) * np.clip(np.abs(a) - .8, 0, 1) + .012 * np.clip(-b, 0, 1) * (np.abs(a) > 1), (-78, 90), .010, 128, 72, slot='main:cloth', calm=16); q = h.P[0] - HEAD[0]; f = np.sqrt((q[:, 0] / .051) ** 2 + ((q[:, 1] + .030) / .066) ** 2) - 1; h = h.cut(np.where(q[:, 2] > 0, f, 1) + 1e-6); h.hem(.005, 'main:cloth', -.001); u = _hatband(lambda a: np.radians(26) + 0 * a, .003, .012, 'accent:cloth')
    # It starts well inside the part on the head, so that no neck shows, and ends above a Badge patch.
    d = _drape([(.052, .066, .098, .030, .0), (.060, .072, .052, .018, .0), (.066, .074, .015, .016, 0), (.082, .078, -.015, .010, .004), (.118, .088, -.045, .008, .008), (.150, .100, -.070, .008, .014), (.158, .108, -.088, .012, .012)], 'main:cloth', fold=.05); return h + d.hem(.003)
def _wrapped(k, tilt, off, brow, back, amp, height=0.0, slot='main:cloth'):
    """Cloth wound round and round: soft, overlapping layers that cross at the front."""
    def up(a, b): s = (b - tilt * np.sqrt(a ** 2 + .02) * np.where(np.abs(a) < 1.6, 1, 0) - tilt * 1.6 * (np.abs(a) >= 1.6)) * k + 20; w = s - np.floor(s); edge = np.radians(brow + (back - brow) * (1 - np.cos(a)) / 2); return amp * (np.sin(np.clip(w, 0, 1) * np.pi) ** .55 * .75 + w * .35) * np.clip(1.5 - b, 0, 1) * (.12 + .88 * H.smooth(-.02, .5, b - edge))
    return _crown(off, brow, up, slot, back=back, height=height)
def cover_turban(): s, low = _wrapped(3.4, .30, .009, 16, -10, .19, .024); s.hem(.007); f = shell(None, (0, 60), .010, 96, 30, slot='accent:cloth', calm=14); q = f.P[0] - HEAD[0]; f = f.cut(np.minimum(.032 - np.abs(q[:, 0]) - (.075 - q[:, 1]) * -.0 - np.maximum(0, .062 - q[:, 1]) * -1.0, np.minimum(q[:, 2] - .02, .085 - q[:, 1])) - np.maximum(0, .050 - q[:, 1]) * 9); return s + f.hem(.002)
def cover_patka():
    s, low = _crown(.007, 14, lambda a, b: .02 * np.abs(np.sin(a * 9)) * np.clip(b, 0, 1), 'main:cloth', back=-14); s.hem(.004); t = S.skull(np.array([[0, .97, .18]]))[:, 0]; c = HEAD + np.array([0, .97, .18]) * t[:, None]; k = lathe([(np.cos(q) * -.021 + .016, np.sin(q) * .024) for q in np.linspace(0, np.pi, 24)], c, (0, 1, .15), 'head', 'main:cloth', 40); return s + k + lathe([(-.004, .0215), (-.002, .024), (.005, .024), (.007, .0205)], c, (0, 1, .15), 'head', 'accent:cloth', 40) + _hatband(low, .008, .020)
def cover_headwrap():
    s, low = _wrapped(2.6, .42, .009, 12, -22, .15, .034); s.hem(.006); b = _hatband(low, .0165, .024, 'accent:cloth'); c = EYE + [0, .082, .012]; k = block((.030, .032, .024), c, 'head', 'main:cloth', 1, n=16)
    for sg in (1, -1): P = c[:, None] + np.array([[0, 0, 0], [sg * .022, .010, .004], [sg * .044, .008, -.006], [sg * .058, -.006, -.020]]); k = k + tube(P, [.012, .017, .016, .006], 'head', 'main:cloth', 20, .6, steps=24)
    return s + b + k

# ---- clothes for the Boat ----------------------------------------------------------------------------------------
def _coat(thick, wrist=.012, low=.70, neck=-.012, slot='main:cloth', wave=.003, calm=90, elbow=None):
    s = C.form(calm); P = s.P[0]; f = C.reach(s); arm = C.group(s.W, 'upperarm', 'lowerarm', 'hand') > .5; k = np.minimum(np.minimum(np.where(arm, 1, P[:, 1] - low), f['neck'] - neck), f['wrist'] - wrist)
    if elbow is not None: k = np.minimum(k, f['elbow'] - elbow)
    s = s.cut(k); P = s.P[0]; arm = np.clip(C.group(s.W, 'upperarm', 'lowerarm', 'hand'), 0, 1); fold = np.sin(P[:, 1] * 80 + P[:, 0] * 45 + np.sin(P[:, 2] * 50)) * wave * (.4 + .6 * arm) + wave * .7 * np.sin(P[:, 1] * 38 - P[:, 0] * 30); _loose[0] = True; waist = _waist(P[:, 1]) * (1 - arm); s.grow(np.maximum(thick * .7, thick * (1 - .35 * arm) + fold + waist)); s.uv = None; return s.paint(slot)
def _front(s, y0, y1, off, slot='trim:rubber', w=.012): return s + strip([(0, y0), (0, (y0 + y1) / 2), (0, y1)], w, off, .003, slot)
def _patch(off, r=.024):
    """A round patch on the left of the chest. Its picture is any Badge."""
    a = np.linspace(0, TAU, 48, endpoint=False); R = np.linspace(0, 1, 7); g = np.linspace(-1, 1, 5); gx, gy = np.meshgrid(g, g); q, w = on(.062 + gx * r, .955 + gy * r, False, off + .001); m = q.mean(1); u = (q.reshape(NV, 5, 5, 3)[:, :, -1] - q.reshape(NV, 5, 5, 3)[:, :, 0]).mean(1); v = (q.reshape(NV, 5, 5, 3)[:, -1] - q.reshape(NV, 5, 5, 3)[:, 0]).mean(1); u /= np.linalg.norm(u, axis=1, keepdims=True); v -= u * (v * u).sum(1, keepdims=True); v /= np.linalg.norm(v, axis=1, keepdims=True); n = np.cross(u, v)
    x, y = R[:, None] * np.cos(a) * r, R[:, None] * np.sin(a) * r; e = lambda k: k[:, None, None, :]; s = grid(e(m) + e(u) * x[None, ..., None] + e(v) * y[None, ..., None] + e(n) * (.0035 - 3.2 * x ** 2 - .4 * y ** 2)[None, ..., None], np.tile(w.mean(0), (7 * 48, 1)), 'fixed:patch', close_v=True); uv = np.stack([.5 + x / r / 2, .5 - y / r / 2], -1).reshape(-1, 2); s.uv = [uv[f] for f in s.faces]
    k = grid(np.stack([e(m)[:, 0] + e(u)[:, 0] * (np.cos(a) * r * o)[None, :, None] + e(v)[:, 0] * (np.sin(a) * r * o)[None, :, None] + e(n)[:, 0] * (h - 3.2 * (np.cos(a) * r) ** 2)[None, :, None] for o, h in ((.97, .0035), (1.0, .0055), (1.06, .0055), (1.10, .0015), (1.10, -.006))], 1), np.tile(w.mean(0), (5 * 48, 1)), 'trim:cloth', close_v=True); k.uv = [np.zeros((4, 2)) for _ in k.faces]; return s + k
def _stand(off, h=.035, slot='main:cloth', open_=True): w = .046 + off; return _collar([(w + .012, w + .014, -.022, .0), (w + .006, w + .010, .0, .002), (w + .004, w + .010, h - .012, .006)], slot, bend=-.006).hem(.004, slot)
def _hooddown(off, slot):
    a = np.linspace(.75, TAU - .75, 60); t = np.linspace(0, TAU, 28, endpoint=False); nk = at('neck_01'); b = np.sin((a - .75) / (TAU - 1.5) * np.pi) ** .7; R = np.stack([[nk[v] + np.stack([np.sin(a_) * (.066 + off + np.cos(t) * (.001 + .009 * min(1, k * 2.5) + .018 * k)), -.012 - .014 * k + np.sin(t) * (.001 + .011 * min(1, k * 2.5) + .022 * k), np.cos(a_) * (.060 + off + np.cos(t) * (.001 + .009 * min(1, k * 2.5) + .020 * k)) - .012 * k], -1) for a_, k in zip(a, b)] for v in range(NV)]); return near(loft(R, 'spine_03', slot, caps=True))
def _pockets(off, y=.79, slot='main:cloth', w=.05, h=.055): return sum_([strip([(sg * .066, y - h / 2), (sg * .066, y), (sg * .066, y + h / 2)], w, off, .004, slot) for sg in (1, -1)])
def _done(s, off, patch=True):
    r = s if not patch else _join(s, _patch(off)); _loose[0] = False; return r
def _join(a, b):
    if a.uv is None: a.uv = [np.zeros((len(f), 2)) for f in a.faces]
    return a + b
def jacket_wind(): s = _coat(.014); s = s.split(lambda P: P[:, 1] - .985 + .3 * np.abs(P[:, 0]), 'accent:shell', 'trim:stitch'); s.slot = [x.replace('main:cloth', 'main:shell') for x in s.slot]; s.hem(.005, 'trim:rubber'); return _done(_front(s, .70, 1.07, .015) + _stand(.012, .035, 'main:shell'), .0185)
def jacket_fleece(): s = _coat(.018, slot='main:fleece', wave=.002); s = s.split(lambda P: np.minimum(P[:, 1] - .93, .2 - np.abs(P[:, 0]) * 1), 'accent:fleece', 'trim:stitch'); s.hem(.007, 'trim:cloth'); return _done(_front(s, .88, 1.07, .0185, 'trim:rubber', .009) + _stand(.016, .04, 'main:fleece'), .0225)
def jacket_rain(): s = _coat(.021, low=.645, slot='main:shell', wave=.004); s.hem(.007, 'main:shell'); s = _front(s, .645, 1.06, .022, 'main:shell', .034) + _hooddown(.016, 'main:shell') + _pockets(.0265, .73, 'main:shell', .06, .05); return _done(s + sum_([lathe([(0, .008), (.003, .008), (.004, 0)], on([0], [y], False, .0265)[0][:, 0], (0, 0, 1), 'spine_02' if y > .75 else 'spine_01', 'fixed:brass', 20) for y in (.68, .77, .86, .95)]), .0255)
def jacket_puffer():
    s = _coat(.012, wave=0, slot='main:shell'); P = s.P[0]; arm = C.group(s.W, 'upperarm', 'lowerarm', 'hand') > .5; f = C.reach(s); u = np.where(arm, np.where(f['elbow'] < f['wrist'] * 2, f['elbow'], f['wrist']) , P[:, 1]); s.grow(.017 * np.abs(np.sin(P[:, 1] * np.pi / .042)) ** .55); s = s.split(lambda P: .93 - P[:, 1], 'accent:shell'); s.slot = ['main:shell' if x.startswith('accent') else 'accent:shell' for x in s.slot]; s.hem(.008, 'trim:rubber'); return _done(_front(s, .70, 1.06, .024, 'trim:rubber', .014) + _stand(.022, .042, 'accent:shell'), .031)
def jacket_hoodie(): s = _coat(.016, slot='main:fleece', wave=.0035); s = s.split(lambda P: .735 - P[:, 1], 'accent:knit'); s.hem(.006, 'accent:knit'); s = s + _hooddown(.012, 'main:fleece') + strip([(-.062, .80), (0, .80), (.062, .80)], .075, .017, .005, 'main:fleece') + sum_([tube(on([sg * .022, sg * .026, sg * .025], [1.045, .99, .945], False, .021)[0], .0022, 'spine_03', 'trim:cloth', 8, steps=20) for sg in (1, -1)]); return _done(s, .021)
def jacket_deck():
    s = _coat(.017, low=.655, wave=.0025, slot='main:wool'); s.hem(.007, 'main:wool'); s = _front(s, .655, 1.05, .018, 'main:wool', .07) + _stand(.018, .03, 'main:wool') + _pockets(.018, .72, 'main:wool'); return _done(s + sum_([lathe([(0, .0085), (.003, .0085), (.0045, .006), (.0046, 0)], on([sg * .024], [y], False, .0235)[0][:, 0], (0, 0, 1), 'spine_02' if y > .75 else 'spine_01', 'fixed:brass', 20) for sg in (1, -1) for y in (.73, .81, .89, .97)]), .0215)
def trousers():
    s = C.form(60); f = C.reach(s); P = s.P[0]; arm = C.group(s.W, *ARM) > .3; s = s.cut(np.minimum(np.where(arm, -1, .76 - P[:, 1]), P[:, 1] - .098)); P = s.P[0]; low = np.clip((.62 - P[:, 1]) / .5, 0, 1); s.grow(.008 + .010 * low + .0025 * np.sin(P[:, 1] * 75 + P[:, 0] * 50) * low + .013 * H.smooth(.24, .13, P[:, 1])); s.uv = None; s.paint('main:denim'); return s.hem(.005, 'main:denim')
def shoes():
    s, k = _shoe(.007, .05); s.paint('main:cloth'); s = s.split(lambda P: .014 - P[:, 1], 'accent:rubber', 'trim:stitch'); s = s.split(lambda P: P[:, 2] - .128 + .3 * np.abs(P[:, 0] - _c), 'accent:rubber'); k.paint('main:cloth'); s = s + k.hem(.004, 'accent:cloth'); c = at('foot_l') - J('foot_l')
    for t in np.linspace(0, 1, 4): x = np.linspace(-1, 1, 9); s = s + tube(np.stack([_c + .002 + x * .019, .0735 - t * .022 - x ** 2 * .012, np.full(9, .043 + t * .040)], -1)[None] + c[:, None], .0022, 'foot_l', 'trim:cloth', 8, .6)
    return both(s)

# ---- skin, eyes and hair -------------------------------------------------------------------------------------------
def skin_head(): s = S.body(); f = C.reach(s); return s.cut(-.004 - f['neck']).paint('skin:skin')
def _limb(field, thin=None):
    s = S.body(); f = C.reach(s)
    if thin: s.grow(-.006 * H.smooth(.035, .01, thin(f)))  # Slips inside the end of a sleeve.
    return s.cut(field(f)).paint('skin:skin')
def skin_hand(side): return _limb(lambda f: np.where(f[f'wrist_{side}'] < .9, .03 - f[f'wrist_{side}'], -1.))
def skin_forearm(side): return _limb(lambda f: np.where(f[f'wrist_{side}'] < .9, np.minimum(f[f'wrist_{side}'] - .029, .046 - f[f'elbow_{side}']), -1.), lambda f: .046 - f[f'elbow_{side}'])
def skin_shin(side): return _limb(lambda f: np.where(f[f'ankle_{side}'] < .9, np.minimum(f[f'ankle_{side}'] - .01, .066 - f[f'knee_{side}']), -1.), lambda f: .066 - f[f'knee_{side}'])
def made(pack, kind, name, slot):
    w = H.worn(pack, kind, name); return S.Shape(np.stack([w.fit(v) for v in S.RAW]), w.weights, w.faces, [w.uv[t] for t in w.tex], [slot] * len(w.faces))

# ---- prosthetics and wheelchairs -----------------------------------------------------------------------------------
def _along(a, b, prof, bone, slot, n=40, squash=1.0):
    """Turns a profile about the line from joint a to joint b, with distances as shares of its length."""
    A, B = at(a), at(b); out = None; L = np.linalg.norm(B - A, axis=1); d = (B - A) / L[:, None]; pr = np.asarray(prof, float); P = []
    for v in range(NV):
        s = lathe([(x * L[v], r) for x, r in pr], np.zeros(3), d[v], bone, slot, n, squash=squash); P.append(s.P[0] + A[v])
    s.P = np.stack(P); return s
def leg_socket(slot='main:paint'): return _along('calf_r', 'foot_r', [(-.16, .060), (-.13, .064), (-.02, .063), (.12, .058), (.28, .050), (.40, .036), (.44, .020), (.44, 0)], 'calf_r', slot) + _along('calf_r', 'foot_r', [(-.17, .058), (-.17, .0645), (-.13, .0655), (-.12, .062)], 'calf_r', 'accent:rubber')
def leg_foot(): s, _ = _shoe(-.001); s.paint('trim:rubber'); return leg_socket() + _along('calf_r', 'foot_r', [(.40, .013), (.44, .020), (.47, .020), (.49, .014), (.88, .014), (.90, .021), (.97, .023), (1.0, .018), (1.03, 0)], 'calf_r', 'fixed:metal') + mirror(s)
def leg_blade():
    c = at('foot_r'); k = at('calf_r'); out = []; T = np.linspace(0, 1, 60); p = np.array([[0, .19, -.012], [0, .15, -.045], [0, .09, -.062], [0, .035, -.045], [0, -.012, .015], [0, -.043, .075], [0, -.040, .115]]); q = np.stack([spline(np.linspace(0, 1, len(p)), p[:, i], T) for i in range(3)], 1); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([0 * T, d[:, 2], -d[:, 1]], 1); rows = [q + np.array([w * .024, 0, 0]) + n * h for w, h in ((-1, -.004), (-1, .004), (-.8, .0052), (.8, .0052), (1, .004), (1, -.004), (.8, -.0052), (-.8, -.0052))]; b = grid(np.stack([np.stack(rows) + v for v in c]), 'calf_r', 'accent:carbon', close_u=True); return leg_socket() + b + block((.044, .05, .035), c + [0, .20, -.008], 'calf_r', 'fixed:metal', .3) + block((.046, .012, .07), c + [0, -.047, .080], 'calf_r', 'trim:rubber', .5)
def arm_socket(): return _along('lowerarm_r', 'hand_r', [(-.18, .041), (-.15, .045), (-.02, .046), (.25, .041), (.55, .034), (.80, .029), (.86, .024), (.86, 0)], 'lowerarm_r', 'main:paint') + _along('lowerarm_r', 'hand_r', [(-.20, .040), (-.20, .0455), (-.15, .0465), (-.14, .044)], 'lowerarm_r', 'accent:rubber')
def arm_hand():
    s = arm_socket() + _along('lowerarm_r', 'hand_r', [(.84, .018), (.86, .0225), (.94, .0225), (.97, .017), (1.02, .017)], 'hand_r', 'fixed:metal'); k, m = at('hand_r'), at('middle_01_r'); g = _hand('r'); g = g.cut(.4 - np.ones(g.P.shape[1]) * .0) if False else None
    palm = tube(np.stack([k, (k + m) / 2, m], 1), [.015, .024, .022], 'hand_r', 'trim:plastic', 24, .58, steps=14); s = s + palm
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        q = [at(f'{f}_0{n}_r') for n in (1, 2, 3)]; q.append(q[2] + (q[2] - q[1]) * .8); r = .0072 if f != 'pinky' else .0062
        for n in range(3): s = s + tube(np.stack([q[n], q[n + 1]], 1), [r, r * .92, r * .86], f'{f}_0{n + 1}_r', 'main:plastic' if n < 2 else 'accent:rubber', 14, steps=8) + block((r * 2.3,) * 3, q[n], f'{f}_0{n + 1}_r', 'fixed:metal', 1, n=7)
    return s
def arm_swim():
    s = arm_socket(); a, b, m = at('lowerarm_r'), at('hand_r'), at('middle_01_r'); s = s + _along('lowerarm_r', 'hand_r', [(.84, .016), (.86, .020), (1.0, .020), (1.03, .012), (1.10, .010)], 'hand_r', 'fixed:metal'); w = J('pinky_01_r') - J('index_01_r'); w /= np.linalg.norm(w); T = np.linspace(0, 1, 30); u = np.linspace(-1, 1, 21); d = m - b; L = 1.75; n = np.cross(d[0], w); n /= np.linalg.norm(n); half = .012 + .034 * np.sin(np.clip(T * 1.25, 0, 1) * np.pi / 2) * np.sqrt(np.clip(1.0001 - np.clip((T - .7) / .3, 0, 1) ** 2, 0, 1)); rows = []
    for sg in (1, -1): rows.append(np.stack([b[v] + d[v] * (.15 + L * T[None, :, None]) + w * (u[:, None, None] * half[None, :, None]) + n * (sg * .0022 + .010 * (u[:, None, None] ** 2))[...] for v in range(NV)]))
    return s + grid(rows[0], 'hand_r', 'accent:plastic', flip=True) + grid(rows[1], 'hand_r', 'accent:plastic')
SEAT = .40
def _wheel(c, r, w, spokes, tyre=.012, rim=True, camber=0.0, knob=0.0, slot='main:paint'):
    """A wheel at c, turning about x. Rigid on Root."""
    ax = np.array([np.cos(camber), np.sin(camber), 0]); T = np.linspace(0, TAU, 25); s = lathe([(np.sin(t) * w / 2, r - tyre + np.cos(t) * tyre) for t in T], c, ax, 'Root', 'trim:tyre', 96)
    if knob: s.P = s.P + 0
    s = s + lathe([(-w * .35, r - 2 * tyre + .002), (-w * .4, r - 2 * tyre - .004), (w * .4, r - 2 * tyre - .004), (w * .35, r - 2 * tyre + .002)], c, ax, 'Root', slot, 72) + lathe([(-.022, 0), (-.022, .014), (-.014, .02), (.014, .02), (.022, .014), (.022, 0)], c, ax, 'Root', 'fixed:metal', 32); u = np.array([-ax[1], ax[0], 0]); z = np.array([0, 0, 1.])
    for i in range(spokes): a = i / spokes * TAU; d = u * np.cos(a) + z * np.sin(a); e = u * np.cos(a + .3 * (-1) ** i) + z * np.sin(a + .3 * (-1) ** i); s = s + tube(np.asarray(c) + np.stack([d * .016 + ax * .012 * (-1) ** (i // 2), e * (r - 2 * tyre - .002)]), .0011 if spokes > 12 else .008, 'Root', 'fixed:metal' if spokes > 12 else slot, 6 if spokes > 12 else 14)
    return s
def _bar(p, r=.0095, slot='main:paint', steps=40, close=False): return tube(np.asarray(p, float), r, 'Root', slot, 16, steps=steps)
def _cushion(y=SEAT, w=.30, d=.31): return block((w, .035, d), (0, y - .02, .02), 'Root', 'accent:cloth', .5, n=14)
def _back(y=SEAT, w=.29, h=.25, z=-.135): return block((w, h, .026), (0, y + .05 + h / 2, z), 'Root', 'accent:cloth', .4, (-.12, 0, 0), n=14)
def chair_active():
    s = _cushion() + _back(h=.21)
    for sg in (1, -1): s = s + _wheel((sg * .205, .262, -.05), .262, .026, 24, camber=-sg * .06) + _bar([[sg * .14, SEAT + .27, -.165], [sg * .14, SEAT + .02, -.135], [sg * .14, SEAT - .045, -.11], [sg * .14, SEAT - .045, .15], [sg * .135, SEAT - .07, .20], [sg * .115, .12, .27], [sg * .09, .075, .33]]) + _wheel((sg * .135, .052, .20), .052, .026, 5, .008) + _bar([[sg * .135, SEAT - .055, .165], [sg * .135, .13, .19], [sg * .135, .10, .20]], .010) + tube(np.array([sg * .223, .262, -.05]) + np.stack([np.zeros(72), np.cos(np.linspace(0, TAU, 72, endpoint=False)) * .235, np.sin(np.linspace(0, TAU, 72, endpoint=False)) * .235], -1), .006, 'Root', 'fixed:metal', 10, close=True) + block((.006, .11, .23), (sg * .168, SEAT + .05, -.02), 'Root', 'main:plastic', .5)
    return s + _bar([[-.2, .262, -.05], [0, .27, -.05], [.2, .262, -.05]], .012) + _bar([[-.14, SEAT - .045, .12], [0, SEAT - .045, .12], [.14, SEAT - .045, .12]]) + block((.21, .012, .11), (0, .068, .345), 'Root', 'trim:rubber', .4, (-.15, 0, 0)) + _bar([[-.14, SEAT + .2, -.16], [0, SEAT + .2, -.166], [.14, SEAT + .2, -.16]], .007)
def chair_beach():
    s = _cushion(w=.32) + _back(w=.31, h=.29)
    for sg in (1, -1): s = s + _wheel((sg * .245, .17, -.10), .17, .13, 6, .055) + _wheel((sg * .20, .125, .30), .125, .10, 5, .042) + _bar([[sg * .155, SEAT + .33, -.175], [sg * .155, SEAT + .05, -.14], [sg * .16, SEAT - .05, -.10], [sg * .16, SEAT - .06, .12], [sg * .15, .24, .24], [sg * .13, .13, .30]], .013) + _bar([[sg * .175, SEAT + .12, -.14], [sg * .18, SEAT + .135, 0], [sg * .175, SEAT + .12, .13], [sg * .165, SEAT - .05, .13]], .011) + block((.05, .022, .2), (sg * .18, SEAT + .15, -.005), 'Root', 'accent:rubber', .6)
    return s + _bar([[-.25, .17, -.10], [0, .17, -.10], [.25, .17, -.10]], .014) + _bar([[-.20, .125, .30], [0, .125, .30], [.20, .125, .30]], .014) + block((.24, .014, .13), (0, .10, .335), 'Root', 'trim:rubber', .4, (-.12, 0, 0)) + _bar([[0, .17, -.1], [0, .22, .05], [0, .125, .30]], .013)

"""Shapes that fit every body and every face at once.

A Shape holds one position for each vertex in every variant: four bodies, then the seven other faces on the first
body. Each operation works on all of them together, so a part that fits one child fits them all.
"""
import numpy as np
import human as H

B = H.bodies(); F = H.faces_delta()
VARIANTS = list(H.BODIES) + [f for f in H.FACE if f != 'f1']
SMILE = [('mouth/mouth-angles-up', .55), ('mouth/mouth-scale-horiz-incr', .15)] + H.pair('eyes/eye-scale-incr', .22) + [('eyebrows/eyebrows-angle-down', .25), ('eyebrows/eyebrows-trans-up', .2)]
_s = sum(k * H.target(n) for n, k in SMILE) * H.SCALE
#: positions of the whole base mesh, helpers included, for each variant
RAW = np.stack([B[b] + _s for b in H.BODIES] + [B['medium'] + _s + F[f] for f in VARIANTS[4:]])
def _fuller(v, d):
    """The weight shapes hardly change a child's body, so slim and broad are made a little clearer. Head, hands and feet stay."""
    f = np.array([[q[0], q[1], q[2], q[3]] for q, g in zip(H.FACES, H.GROUPS) if g == 'body' and len(q) == 4]); N = np.zeros_like(v); n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    for k in range(4): np.add.at(N, f[:, k], n)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); w = np.zeros(len(v))
    for b, k in (('spine_01', 1), ('spine_02', 1), ('spine_03', .8), ('pelvis', 1), ('thigh_l', .8), ('thigh_r', .8), ('calf_l', .4), ('calf_r', .4), ('upperarm_l', .55), ('upperarm_r', .55), ('lowerarm_l', .3), ('lowerarm_r', .3), ('clavicle_l', .4), ('clavicle_r', .4)): w += H.WEIGHTS[:, H.BONES.index(b)] * k
    return v + N * w[:, None] * d
RAW[1] = _fuller(RAW[1], -.005); RAW[2] = _fuller(RAW[2], .017)
JOINT = np.stack([H.joints(v)[0] for v in RAW]); TAIL = np.stack([H.joints(v)[1] for v in RAW])
ix = H.BONES.index


def J(name, n=0): return JOINT[n, ix(name)]


class Shape:
    def __init__(self, P, W, faces, uv=None, slot=None, bump=None):
        self.P, self.W, self.faces = np.asarray(P, float), W, faces
        self.uv = uv                       # one (u, v) for each corner of each face, or None
        self.slot = slot if slot is not None else ['main'] * len(faces)
        self.bump = bump or {}

    def copy(self): return Shape(self.P.copy(), self.W.copy(), list(self.faces), None if self.uv is None else list(self.uv), list(self.slot), dict(self.bump))

    def compact(self):
        used = np.unique(np.concatenate([np.asarray(f) for f in self.faces])); m = np.full(self.P.shape[1], -1); m[used] = np.arange(len(used))
        self.P = self.P[:, used]; self.W = self.W[used]; self.faces = [[int(m[i]) for i in f] for f in self.faces]; self.used = used; return self

    def pick(self, keep):
        s = self.copy(); k = [i for i, f in enumerate(s.faces) if keep(f)]
        s.faces = [s.faces[i] for i in k]; s.slot = [s.slot[i] for i in k]; s.uv = None if s.uv is None else [s.uv[i] for i in k]; return s.compact()

    def normals(self):
        N = np.zeros_like(self.P)
        by = {}
        for f in self.faces: by.setdefault(len(f), []).append(f)
        for n, fs in by.items():
            a = np.array(fs); p = self.P[:, a]
            m = np.cross(p[:, :, 1] - p[:, :, 0], p[:, :, 2] - p[:, :, 0]) if n == 3 else np.cross(p[:, :, 2] - p[:, :, 0], p[:, :, 3] - p[:, :, 1])
            for k in range(n):
                for v in range(len(N)): np.add.at(N[v], a[:, k], m[v])
        return N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)

    def edges(self):
        e = {}
        for f in self.faces:
            for a, b in zip(f, f[1:] + f[:1]): e[(min(a, b), max(a, b))] = e.get((min(a, b), max(a, b)), 0) + 1
        return e

    def smooth(self, times, mask=None, k=.5):
        e = np.array(list(self.edges())); n = np.zeros(self.P.shape[1]); np.add.at(n, e[:, 0], 1); np.add.at(n, e[:, 1], 1)
        m = (np.ones(len(n)) if mask is None else mask)[None, :, None] * k
        # Only the points that move are worked out, from a table of their neighbours.
        go = np.where(m[0, :, 0] > 1e-6)[0]; near = [[] for _ in range(len(n))]
        for a, b in e: near[a].append(b); near[b].append(a)
        go = go[n[go] > 0]; most = int(n[go].max()) if len(go) else 0
        if not most: return self
        table = np.array([near[i] + [i] * (most - len(near[i])) for i in go]); there = np.array([[1.] * len(near[i]) + [0.] * (most - len(near[i])) for i in go])[None, :, :, None]
        mm = m[:, go]; nn = n[go][None, :, None]
        for _ in range(times): self.P[:, go] += ((self.P[:, table] * there).sum(2) / nn - self.P[:, go]) * mm
        return self

    def grow(self, d):
        d = np.broadcast_to(np.asarray(d, float), self.P.shape[1]); self.P = self.P + self.normals() * d[None, :, None]; return self

    def subdivide(self):
        """One step of Catmull-Clark: smooth curves from a simple mesh."""
        nv = self.P.shape[1]; E = {}; ef = {}
        for fi, f in enumerate(self.faces):
            for a, b in zip(f, f[1:] + f[:1]):
                k = (min(a, b), max(a, b)); E.setdefault(k, len(E)); ef.setdefault(E[k], []).append(fi)
        ne, nf = len(E), len(self.faces); e = np.array(list(E)); cnt = np.array([len(ef[i]) for i in range(ne)]); rim = cnt != 2
        fi = np.repeat(np.arange(nf), [len(f) for f in self.faces]); fv = np.concatenate([np.array(f) for f in self.faces]); ln = np.array([len(f) for f in self.faces], float)
        ei = np.concatenate([np.full(len(ef[i]), i) for i in range(ne)]); eff = np.concatenate([np.array(ef[i]) for i in range(ne)])

        def op(A, sharp=False):
            c = np.zeros((nf, A.shape[1])); np.add.at(c, fi, A[fv]); c /= ln[:, None]
            mid = (A[e[:, 0]] + A[e[:, 1]]) / 2
            if sharp: return np.concatenate([A, mid, c])
            s = np.zeros((ne, A.shape[1])); np.add.at(s, ei, c[eff]); ep = np.where(rim[:, None], mid, (mid + s / np.maximum(cnt, 1)[:, None]) / 2)
            n = np.zeros(nv); np.add.at(n, fv, 1); q = np.zeros_like(A); np.add.at(q, fv, c[fi]); q /= np.maximum(n, 1)[:, None]
            m = np.zeros(nv); r = np.zeros_like(A)
            for k in (0, 1): np.add.at(m, e[:, k], 1); np.add.at(r, e[:, k], mid)
            r /= np.maximum(m, 1)[:, None]; nn = np.maximum(n, 1)[:, None]; v = (q + 2 * r + (nn - 3) * A) / nn
            rv = np.zeros(nv, bool); re = e[rim]; rv[re.ravel()] = True; o = np.zeros_like(A); on = np.zeros(nv)
            for k in (0, 1): np.add.at(o, re[:, k], A[re[:, 1 - k]]); np.add.at(on, re[:, k], 1)
            v = np.where(rv[:, None], np.where((on == 2)[:, None], .75 * A + .125 * o, A), v)
            return np.concatenate([v, ep, c])
        faces, uv, slot = [], [], []
        for i, f in enumerate(self.faces):
            n = len(f); es = [nv + E[(min(a, b), max(a, b))] for a, b in zip(f, f[1:] + f[:1])]
            u = None if self.uv is None else np.asarray(self.uv[i]); c = None if u is None else u.mean(0)
            for k in range(n):
                faces.append([f[k], es[k], nv + ne + i, es[k - 1]]); slot.append(self.slot[i])
                if u is not None: uv.append([u[k], (u[k] + u[(k + 1) % n]) / 2, c, (u[k] + u[k - 1]) / 2])
        W = op(self.W, True)
        return Shape(np.stack([op(p) for p in self.P]), W, faces, uv if self.uv is not None else None, slot, self.bump)

    def cut(self, field):
        """Keeps the part where field > 0, with a clean edge. field has one value for each vertex."""
        s = np.asarray(field, float); s = np.where(np.abs(s) < 1e-7, 1e-7, s); P, W = [self.P], [self.W]; new = {}; n = self.P.shape[1]; a_, b_, t_ = [], [], []
        faces, uv, slot = [], [], []

        def cross(a, b):
            k = (min(a, b), max(a, b))
            if k not in new:
                new[k] = n + len(new); t = s[k[0]] / (s[k[0]] - s[k[1]]); a_.append(k[0]); b_.append(k[1]); t_.append(t)
            return new[k]
        for i, f in enumerate(self.faces):
            z = [s[j] > 0 for j in f]
            if not any(z): continue
            u = None if self.uv is None else np.asarray(self.uv[i])
            if all(z): faces.append(f); slot.append(self.slot[i]); uv.append(u); continue
            o, ou = [], []
            for k in range(len(f)):
                a, b = f[k], f[(k + 1) % len(f)]
                if z[k]: o.append(a); ou.append(None if u is None else u[k])
                if z[k] != z[(k + 1) % len(f)]:
                    o.append(cross(a, b)); t = s[a] / (s[a] - s[b]); ou.append(None if u is None else u[k] * (1 - t) + u[(k + 1) % len(f)] * t)
            if len(o) >= 3: faces.append(o); slot.append(self.slot[i]); uv.append(ou)
        if new:
            t = np.array(t_)[:, None]; P.append(self.P[:, a_] * (1 - t) + self.P[:, b_] * t); W.append(self.W[a_] * (1 - t) + self.W[b_] * t)
        r = Shape(np.concatenate(P, 1), np.concatenate(W), faces, uv if self.uv is not None else None, slot, self.bump)
        if not faces: raise ValueError('nothing left after the cut')
        return r.compact()

    def weld(self, tol=2e-6):
        """Joins points that lie in the same place."""
        q = np.round(self.P[0] / tol).astype(np.int64); _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); f2, s2, u2 = [], [], []
        for i, f in enumerate(self.faces):
            g = [int(inv[j]) for j in f]; keep = [k for k in range(len(g)) if g[k] != g[k - 1]]
            if len(keep) < 3: continue
            f2.append([g[k] for k in keep]); s2.append(self.slot[i])
            if self.uv is not None: u2.append([self.uv[i][k] for k in keep])
        self.P, self.W, self.faces, self.slot, self.uv = self.P[:, first], self.W[first], f2, s2, u2 if self.uv is not None else None; return self

    def split(self, field, inside, seam=None, width=.0016):
        """Gives the part where field > 0 its own slot, with a seam along the edge."""
        f = field(self.P[0]) if callable(field) else np.asarray(field, float); w = width if seam else 0; n = self.W.shape[1]; s = self.copy(); s.W = np.concatenate([s.W, f[:, None]], 1); out = []

        def part(q, g, slot):
            try: r = q.cut(g(q.W[:, n]))
            except ValueError: return None
            if slot: r.slot = [slot] * len(r.faces)
            return r
        out.append(part(s, lambda x: x - w, inside)); out.append(part(s, lambda x: -x - w, None))
        if seam:
            q = part(s, lambda x: x + w, None); out.append(part(q, lambda x: w - x, seam) if q else None)
        r = None
        for q in out:
            if q is not None: r = q if r is None else r + q
        r.W = r.W[:, :n]; return r.weld()

    def paint(self, slot): self.slot = [slot] * len(self.faces); return self

    def hem(self, depth, slot=None, roll=0.0):
        """Folds every open edge inwards, so that cloth has a thickness."""
        self.weld(); N = self.normals(); side = {}
        for i, f in enumerate(self.faces):
            for a, b in zip(f, f[1:] + f[:1]): side[(a, b)] = i
        rim = [(a, b) for a, b in side if (b, a) not in side]
        if not rim: return self
        vs = sorted({i for e in rim for i in e}); n, k = self.P.shape[1], len(vs); at = {v: i for i, v in enumerate(vs)}; A = np.array([at[a] for a, _ in rim]); B_ = np.array([at[b] for _, b in rim]); base = self.P[:, vs]; M = N[:, vs]

        def even(q, times):
            """Shares a direction along the edge, so that small triangles cannot make it jump."""
            c = np.ones(k); np.add.at(c, A, 1); np.add.at(c, B_, 1)
            for _ in range(times):
                s = q.copy()
                for v in range(len(q)): np.add.at(s[v], A, q[v][B_]); np.add.at(s[v], B_, q[v][A])
                q = s / c[None, :, None]
            return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)
        M = even(M, 6); T = np.zeros_like(base); e = base[:, B_] - base[:, A]
        for v in range(len(T)): np.add.at(T[v], A, e[v]); np.add.at(T[v], B_, e[v])
        T = even(T, 6); way = np.cross(M, T); way /= np.maximum(np.linalg.norm(way, axis=-1, keepdims=True), 1e-9)  # to the left of the edge is always inside
        one = base - M * depth - way * roll; two = one + way * max(depth * 2.5, .008) - M * depth * .15
        self.P = np.concatenate([self.P, one, two], 1); self.W = np.concatenate([self.W, self.W[vs], self.W[vs]]); uvat = {}
        if self.uv is not None:
            for f, u in zip(self.faces, self.uv):
                for i, q in zip(f, u): uvat.setdefault(i, q)
        for a, b in rim:
            i, j = at[a], at[b]; own = slot or self.slot[side[(a, b)]]
            for q in ([b, a, n + i, n + j], [n + j, n + i, n + k + i, n + k + j]):
                self.faces.append(q); self.slot.append(own)
                if self.uv is not None: self.uv.append([uvat[b], uvat[a], uvat[a], uvat[b]])
        return self

    def __add__(self, o):
        n = self.P.shape[1]; uv = None if self.uv is None or o.uv is None else list(self.uv) + list(o.uv)
        return Shape(np.concatenate([self.P, o.P], 1), np.concatenate([self.W, o.W]), self.faces + [[i + n for i in f] for f in o.faces], uv, self.slot + o.slot, {**self.bump, **o.bump})


def body():
    """The whole body, once smoothed. Never exported: only parts of it are."""
    k = [i for i, g in enumerate(H.GROUPS) if g == 'body']
    return Shape(RAW, H.WEIGHTS, [H.FACES[i] for i in k], [H.UV[H.TEX[i]] for i in k]).compact()


def along(P, a, b):
    """How far each point is along the line from joint a to joint b: 0 at a, 1 at b."""
    d = b - a; return ((P - a) @ d) / (d @ d)


def rigid(bone):
    w = np.zeros(len(H.BONES)); w[ix(bone)] = 1; return w


def grid(P, bone, slot='main', close_u=False, close_v=False, flip=False):
    """A surface from rows of points. P is (variants, nu, nv, 3)."""
    P = np.asarray(P, float); P = np.broadcast_to(P, (len(VARIANTS), *P.shape[-3:])) if P.ndim == 3 else P
    V, nu, nv, _ = P.shape; faces = []
    for a in range(nu if close_u else nu - 1):
        for b in range(nv if close_v else nv - 1):
            q = [a * nv + b, ((a + 1) % nu) * nv + b, ((a + 1) % nu) * nv + (b + 1) % nv, a * nv + (b + 1) % nv]; faces.append(q[::-1] if flip else q)
    w = np.tile(rigid(bone), (nu * nv, 1)) if isinstance(bone, str) else bone
    return Shape(P.reshape(V, nu * nv, 3).copy(), w, faces, None, [slot] * len(faces))


def tube(path, r, bone, slot='main', n=16, flat=1.0, caps=True, close=False, steps=None):
    """A round bar along a path. path is (points, 3) or (variants, points, 3)."""
    path = np.asarray(path, float); path = np.broadcast_to(path, (len(VARIANTS), *path.shape)) if path.ndim == 2 else path
    if steps:
        t = np.linspace(0, 1, path.shape[1]); T = np.linspace(0, 1, steps); path = np.stack([np.stack([spline(t, p[:, k], T) for k in range(3)], -1) for p in path])
    m = path.shape[1]; R = np.broadcast_to(np.asarray(r, float) if np.ndim(r) == 0 or len(r) == m else spline(np.linspace(0, 1, len(r)), np.asarray(r, float), np.linspace(0, 1, m)), (m,)).copy(); out = []
    for p in path:
        T = np.gradient(p, axis=0) if not close else np.roll(p, -1, 0) - np.roll(p, 1, 0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        ref = np.array([0, 1.0, 0]) if abs(T[0][1]) < .9 else np.array([1.0, 0, 0]); n1 = np.zeros_like(p); prev = ref - T[0] * (ref @ T[0])
        for i in range(m): prev = prev - T[i] * (prev @ T[i]); prev /= max(np.linalg.norm(prev), 1e-9); n1[i] = prev
        n2 = np.cross(T, n1); a = np.linspace(0, 2 * np.pi, n, endpoint=False); q = p[None] + np.cos(a)[:, None, None] * n1[None] * R[None, :, None] + np.sin(a)[:, None, None] * n2[None] * R[None, :, None] * flat
        if caps and not close: q = np.concatenate([np.broadcast_to(p[0], (n, 1, 3)), q, np.broadcast_to(p[-1], (n, 1, 3))], 1)
        out.append(q)
    return grid(np.stack(out), bone, slot, close_u=True, close_v=close)


def spline(x, y, X):
    """A smooth curve through the points that never overshoots."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    if len(x) < 3: return np.interp(X, x, y)
    d = np.diff(y) / np.diff(x); m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-12), 0), [d[-1]]])
    i = np.clip(np.searchsorted(x, X) - 1, 0, len(d) - 1); h = x[i + 1] - x[i]; u = np.clip((X - x[i]) / h, 0, 1)
    return (2 * u**3 - 3 * u**2 + 1) * y[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (-2 * u**3 + 3 * u**2) * y[i + 1] + (u**3 - u**2) * h * m[i + 1]


def lathe(profile, centre, axis, bone, slot='main', n=40, steps=None, squash=1.0):
    """Turns a profile [(distance along the axis, radius), ...] about an axis."""
    pr = np.asarray(profile, float)
    if steps: t = np.linspace(0, 1, len(pr)); T = np.linspace(0, 1, steps); pr = np.stack([spline(t, pr[:, 0], T), spline(t, pr[:, 1], T)], -1)
    axis = np.asarray(axis, float) / np.linalg.norm(axis); ref = np.array([0, 1.0, 0]) if abs(axis[1]) < .9 else np.array([1.0, 0, 0]); a1 = np.cross(axis, ref); a1 /= np.linalg.norm(a1); a2 = np.cross(axis, a1)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); c = np.asarray(centre, float); c = np.broadcast_to(c, (len(VARIANTS), 3))
    q = axis * pr[None, :, None, 0].reshape(1, -1, 1) + (np.cos(a)[:, None, None] * a1 + np.sin(a)[:, None, None] * a2 * squash) * pr[:, 1][None, :, None]
    return grid(c[:, None, None] + q[None], bone, slot, close_u=True, flip=True)


def block(size, centre, bone, slot='main', round_=.25, turn=None, n=10):
    """A box with rounded edges. round_ 0 is square and 1 is an egg."""
    a = np.linspace(-1, 1, n); s = np.asarray(size, float) / 2; out = None; c = np.broadcast_to(np.asarray(centre, float), (len(VARIANTS), 3)); R = H.turn(*(turn or (0, 0, 0)))
    r = np.clip(round_, 0, 1); hard = 1 - r * .5
    for ax in range(3):
        for sg in (1, -1):
            u, v = np.meshgrid(a, a, indexing='ij'); q = np.zeros((n, n, 3)); q[..., ax] = sg; q[..., (ax + 1) % 3] = u; q[..., (ax + 2) % 3] = v
            inner = np.clip(q, -hard, hard); d = q - inner; L = np.linalg.norm(d, axis=-1, keepdims=True); q = inner + d / np.maximum(L, 1e-9) * np.minimum(L, 1 - hard)
            g = grid(c[:, None, None] + ((q * s) @ R.T)[None], bone, slot, flip=sg < 0); out = g if out is None else out + g
    return out


def mirror(s):
    """The same part on the other side of the body."""
    P = s.P.copy(); P[..., 0] *= -1; sw = [ix(b[:-2] + ('_r' if b.endswith('_l') else '_l')) if b[-2:] in ('_l', '_r') else i for i, b in enumerate(H.BONES)]
    return Shape(P, s.W[:, sw], [f[::-1] for f in s.faces], None if s.uv is None else [list(u)[::-1] for u in s.uv], list(s.slot), s.bump)


_b = body(); _h = np.where((_b.W[:, ix('head')] > .85))[0]
EYES = np.stack([(RAW[:, H.CUBES['joint-l-eye']].mean(1)), (RAW[:, H.CUBES['joint-r-eye']].mean(1))], 1)
EYE = EYES.mean(1)                                # between the eyes, in each variant
TOP = _b.P[:, :, 1].max(1)
HEAD = np.stack([np.zeros(len(VARIANTS)), EYE[:, 1] + .02, EYE[:, 2] - .058], 1)  # the middle of the skull


def skull(dirs, ears=False, k=10):
    """How far the head reaches in each direction from its middle. dirs is (n, 3). Gives (variants, n)."""
    d = np.asarray(dirs, float); d = d / np.linalg.norm(d, axis=-1, keepdims=True); out = []
    for v in range(len(VARIANTS)):
        q = _b.P[v][_h] - HEAD[v]
        if not ears: q = q[~((np.abs(q[:, 0]) > .0665) & (q[:, 1] < .012) & (q[:, 2] < .04))]
        r = np.linalg.norm(q, axis=1); u = q / r[:, None]; c = d @ u.T; j = np.argpartition(-c, k, 1)[:, :k]; w = 1 / (1.0005 - np.take_along_axis(c, j, 1)); out.append((r[j] * w).sum(1) / w.sum(1))
    return np.stack(out)


def shell(field, up=(-60, 90), off=0.0, nu=96, nv=48, bone='head', slot='main', calm=6):
    """A surface round the head. field(azimuth, height angle) gives extra distance; azimuth 0 is the face. Angles in radians."""
    a = np.linspace(-np.pi, np.pi, nu, endpoint=False); b = np.radians(np.linspace(up[0], up[1], nv)); A, B_ = np.meshgrid(a, b, indexing='ij'); d = np.stack([np.sin(A) * np.cos(B_), np.sin(B_), np.cos(A) * np.cos(B_)], -1)
    r = skull(d.reshape(-1, 3)).reshape(len(VARIANTS), nu, nv)
    for _ in range(calm): r = (r + (np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 2) / 2; r[:, :, 1:-1] = (r[:, :, 1:-1] + (r[:, :, 2:] + r[:, :, :-2]) / 2) / 2
    if up[1] >= 89: r[:, :, -1] = r[:, :, -1].mean(1, keepdims=True)
    r = r + off + (field(A, B_) if field else 0); s = grid(HEAD[:, None, None] + d[None] * r[..., None], bone, slot, close_u=True, flip=True); s.a, s.b = A.ravel(), B_.ravel(); return s


def face_z(x, y, k=6):
    """The front of the face at (x, y) from between the eyes, in each variant. Gives (variants, n)."""
    x, y = np.ravel(x), np.ravel(y); out = []
    for v in range(len(VARIANTS)):
        q = _b.P[v][_h]; q = q[q[:, 2] > HEAD[v, 2] + .012]; d = (q[None, :, 0] - x[:, None])**2 + (q[None, :, 1] - EYE[v, 1] - y[:, None])**2; j = np.argsort(d, 1)[:, :k]; w = 1 / (np.take_along_axis(d, j, 1) + 1e-6); out.append((q[j, 2] * w).sum(1) / w.sum(1))
    return np.stack(out)


def loft(rings, bone, slot='main', close=True, caps=False, flip=False):
    """A surface through rings of points: (rings, points, 3) or (variants, rings, points, 3)."""
    q = np.asarray(rings, float); q = np.broadcast_to(q, (len(VARIANTS), *q.shape)).copy() if q.ndim == 3 else q
    if caps: m0 = np.broadcast_to(q[:, :1].mean(2, keepdims=True), q[:, :1].shape); m1 = np.broadcast_to(q[:, -1:].mean(2, keepdims=True), q[:, -1:].shape); q = np.concatenate([m0, q, m1], 1)
    if not isinstance(bone, str) and caps: bone = np.concatenate([bone[:q.shape[2]], bone, bone[-q.shape[2]:]])
    return grid(q, bone, slot, close_v=close, flip=flip)

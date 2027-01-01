"""Sculpts animals as one dense skin, then bakes its fine shape, soft shade and painted colour onto light versions.

A body is built in Clay from distance fields, which join like real clay and leave no seams. Fins and wings are
closed blades that are cut into the skin exactly. Everything is painted for each pixel of the texture, from its
true place on the animal. Axes are the same as in lib.py: +Y is the nose and +Z is up.
"""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
import lib
from lib import curve, hexc, sstep, mix, fbm, cells, noise

PI = math.pi
V = lambda *a: np.array(a, float)


def scales(p, size, seed=0, loose=.8, where=None):
    """Scales or plates that fill the skin: how far each place is from the edge of its scale, from 0, and a number from 0 to 1
    that every place on one scale shares. size: how wide a scale is. where: only these places are worked out."""
    edge, own = np.ones(len(p)), np.zeros(len(p)); pick = np.arange(len(p)) if where is None else np.flatnonzero(where)
    for a in np.array_split(pick, max(1, len(pick) // 400000)):
        if not len(a): continue
        q = p[a] / size + 100; i = np.floor(q).astype(np.int64); f1 = np.full(len(a), 9.); f2 = f1.copy(); h = np.zeros(len(a))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    c = i + np.array([dx, dy, dz]); o = np.stack([lib._hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(4)], -1); d = np.sqrt(((c + .5 + (o[:, :3] - .5) * loose - q)**2).sum(1)); new = d < f1
                    f2 = np.where(new, f1, np.minimum(f2, d)); h = np.where(new, o[:, 3], h); f1 = np.where(new, d, f1)
        edge[a] = f2 - f1; own[a] = h
    return edge, own


# --- clay ---------------------------------------------------------------------------------------------
class Clay:
    """A block of space that shapes are added to and cut from. k is how softly two shapes run together."""

    def __init__(self, lo, hi, voxel):
        self.lo = np.array(lo, float) - voxel * 4; self.v = voxel; n = np.ceil((np.array(hi, float) + voxel * 4 - self.lo) / voxel).astype(int) + 1
        self.ax = [self.lo[i] + np.arange(n[i]) * voxel for i in range(3)]; self.d = np.full(n, 1.0, np.float32); self.sheets = []

    def _box(self, lo, hi, pad):
        s = tuple(slice(max(0, int((lo[i] - pad - self.lo[i]) / self.v)), max(0, int((hi[i] + pad - self.lo[i]) / self.v) + 2)) for i in range(3))
        X, Y, Z = np.meshgrid(*[self.ax[i][s[i]].astype(np.float32) for i in range(3)], indexing='ij', sparse=True); return s, X, Y, Z

    def put(self, f, lo, hi, k=.01, cut=False):
        """f(X, Y, Z) is the distance to a shape inside the box from lo to hi."""
        s, X, Y, Z = self._box(np.minimum(lo, hi), np.maximum(lo, hi), k + self.v * 3); a = self.d[s]
        if not a.size: return self
        b = np.broadcast_to(f(X, Y, Z), a.shape)
        if cut: b = -b; h = np.maximum(k - np.abs(a - b), 0) / max(k, 1e-6); self.d[s] = np.maximum(a, b) + h * h * k * .25
        else: h = np.maximum(k - np.abs(a - b), 0) / max(k, 1e-6); self.d[s] = np.minimum(a, b) - h * h * k * .25
        return self

    def ball(self, c, r, k=.01, turn=None, cut=False, mirror=False):
        """turn: (axis, degrees) or a list of them."""
        r = np.array(r if hasattr(r, '__len__') else [r] * 3, float); c = np.array(c, float); M = np.eye(3)
        for ax, deg in ([turn] if isinstance(turn, tuple) else turn or []): M = np.array(Matrix.Rotation(math.radians(deg), 3, ax)) @ M
        def f(X, Y, Z):
            q = [X - c[0], Y - c[1], Z - c[2]]; e = [(M[0, i] * q[0] + M[1, i] * q[1] + M[2, i] * q[2]) / r[i] for i in range(3)]
            n = np.sqrt(e[0]**2 + e[1]**2 + e[2]**2); g = np.sqrt((e[0] / r[0])**2 + (e[1] / r[1])**2 + (e[2] / r[2])**2); return np.where(n < .3, (n - 1) * r.min(), n * (n - 1) / np.maximum(g, 1e-9))
        self.put(f, c - r.max(), c + r.max(), k, cut)
        if mirror: self.ball(c * [-1, 1, 1], r, k, [(a, -d if a in 'YZ' else d) for a, d in ([turn] if isinstance(turn, tuple) else turn or [])], cut)
        return self

    def limb(self, path, r, k=.01, flat=(1, 1, 1), n=None, cut=False, mirror=False):
        """A limb along a smooth line. r: one radius for each point. flat: how much narrower it is along x, y and z."""
        p = np.array(path, float); r = np.array(r if hasattr(r, '__len__') else [r] * len(p), float); n = n or max(6, len(p) * 5)
        t = np.linspace(0, 1, len(p)); q = np.linspace(0, 1, n); C = np.stack([curve(list(zip(t, p[:, i])), q) for i in range(3)], -1) if len(p) > 2 else p[0] + (p[1] - p[0]) * q[:, None]
        R = curve(list(zip(t, r)), q) if len(p) > 2 else r[0] + (r[1] - r[0]) * q; F = np.array(flat, float)
        def f(X, Y, Z):
            best = None
            for a, b, ra, rb in zip(C[:-1] / F, C[1:] / F, R[:-1], R[1:]):
                e = b - a; L = max(e @ e, 1e-12); x, y, z = X / F[0] - a[0], Y / F[1] - a[1], Z / F[2] - a[2]
                h = np.clip((x * e[0] + y * e[1] + z * e[2]) / L, 0, 1); d = np.sqrt((x - e[0] * h)**2 + (y - e[1] * h)**2 + (z - e[2] * h)**2) - (ra + (rb - ra) * h)
                best = d if best is None else np.minimum(best, d)
            return best * F.min()
        self.put(f, C.min(0) - R.max(), C.max(0) + R.max(), k, cut)
        if mirror: self.limb(p * [-1, 1, 1], r, k, flat, n, cut)
        return self

    def loft(self, y, wide, up, down, mid, power=2.0, k=.01):
        """A body along the nose to tail line. Each table gives a value at a place from 0, the nose, to 1, the tail. y: where those are."""
        y0, y1 = y; W, U, D, C = (list(t) for t in (wide, up, down, mid)); P = list(power) if hasattr(power, '__len__') else [(0, power), (1, power)]
        def f(X, Y, Z):
            s = np.clip((Y - y0) / (y1 - y0), 0, 1); at = lambda t: np.asarray(curve(t, s.ravel()), np.float32).reshape(s.shape)
            w, u, d, c, p = at(W), at(U), at(D), at(C), at(P); z = Z - c; h = np.where(z > 0, u, d); w = np.maximum(w, 1e-4); h = np.maximum(h, 1e-4)
            r = ((np.abs(X) / w)**p + (np.abs(z) / h)**p)**(1 / p); out = np.maximum(np.maximum(Y - max(y0, y1), min(y0, y1) - Y), 0)
            return np.maximum((r - 1) * np.minimum(w, h), 0)**1 + np.minimum((r - 1) * np.minimum(w, h), 0) + out
        m = max(v for _, v in W); a = max(v for _, v in U) + max(abs(v) for _, v in C); b = max(v for _, v in D) + max(abs(v) for _, v in C)
        return self.put(f, V(-m, min(y0, y1), -b), V(m, max(y0, y1), a), k)

    def sheet(self, part, stations, k=.012, toes=0, bump=.25, scallop=0.0, round_tip=.1, mirror=False, shape=.5, bend=None, hollow=0.0):
        """A flipper or a web that grows out of the body with no seam. stations are as in blade. toes: ridges along it, which
        stand out by bump of the thickness, and reach past the edge by scallop. bend(c, v) moves it along its own normal. hollow: how far its edge curves back in the middle."""
        from mathutils.kdtree import KDTree
        st = list(stations); s = [a[0] for a in st]; T = lambda i, j, v: curve([(a, b[i][j]) for a, b in zip(s, st)], v); rough = np.linspace(0, 1, 30)
        F = np.stack([T(1, j, rough) for j in range(3)], -1); B = np.stack([T(2, j, rough) for j in range(3)], -1); span = np.linalg.norm(np.diff((F + B) / 2, axis=0), axis=1).sum(); wide = np.linalg.norm(F - B, axis=1).max(); step = self.v * .55
        nv, nu = max(8, int(span / step)), max(8, int(wide / step)); v = np.linspace(0, 1, nv); c = np.linspace(0, 1, nu); CC, VV = np.meshgrid(c, v, indexing='ij'); ridge = np.cos((CC * toes - .5) * 2 * PI) * .5 + .5 if toes else np.zeros_like(CC)
        W = np.clip(VV * (1 + scallop * (ridge - 1) * sstep(.5, 1, VV)), 0, 1) * (1 - hollow * np.sin(CC * PI) * sstep(.25, 1, VV)); g = lambda i, j: T(i, j, W.ravel()).reshape(W.shape); F = np.stack([g(1, j) for j in range(3)], -1); B = np.stack([g(2, j) for j in range(3)], -1); H = curve([(a, b[3]) for a, b in zip(s, st)], W.ravel()).reshape(W.shape)
        end = np.clip((VV - 1 + round_tip) / round_tip, 0, 1); q = np.sqrt(np.maximum(1 - end**2, .06))[..., None] if not hollow else 1.; M = (F + B) / 2; F, B = M + (F - M) * q, M + (B - M) * q; P = F + (B - F) * CC[..., None]
        R = H * np.maximum(4 * CC * (1 - CC), .02)**shape * (1 - bump + bump * ridge * (1 if toes else 0) + (0 if toes else bump)); R = np.maximum(R, self.v * .85)
        if bend is not None: A, Z = (np.stack([T(i, j, v) for j in range(3)], -1) for i in (1, 2)); N = np.cross(Z - A, np.gradient((A + Z) / 2, axis=0)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; P = P + N[None] * bend(CC, VV)[..., None]
        for sg in (1, -1) if mirror else (1,):
            pts = (P * [sg, 1, 1]).reshape(-1, 3); r = R.ravel(); t = KDTree(len(pts)); [t.insert(a, i) for i, a in enumerate(pts)]; t.balance(); lo, hi = pts.min(0) - r.max(), pts.max(0) + r.max()
            def f(X, Y, Z):
                X, Y, Z = np.broadcast_arrays(X, Y, Z); q = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(); out = np.empty(len(q), np.float32)
                for i, a in enumerate(q): _, j, d = t.find(a); out[i] = d - r[j]
                return out.reshape(X.shape)
            self.put(f, lo, hi, k); self.sheets.append((part, t, r, CC.ravel(), VV.ravel(), lo, hi))
        return self

    def rope(self, part, path, r, k=.01, wide=1.0):
        """A long arm that bends many times, with one radius for each point of its path. u is which way round it, v how far along."""
        from mathutils.kdtree import KDTree
        p = np.array(path, float); r = np.array(r, float); at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); q = np.linspace(0, at[-1], max(8, int(at[-1] / (self.v * .5)))); P = np.stack([np.interp(q, at, p[:, i]) for i in range(3)], -1); R = np.interp(q, at, r); t = KDTree(len(P)); [t.insert(a, i) for i, a in enumerate(P)]; t.balance()
        def f(X, Y, Z):
            X, Y, Z = np.broadcast_arrays(X, Y, Z); w = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(); out = np.empty(len(w), np.float32)
            for i, a in enumerate(w): _, j, d = t.find(a); out[i] = d - R[j]
            return out.reshape(X.shape)
        for a in range(0, len(P), 60):  # in short lengths, so that little empty space is measured
            c = P[max(0, a - 2):a + 62]; self.put(f, c.min(0) - R[a:a + 62].max(), c.max(0) + R[a:a + 62].max(), k if a == 0 else self.v)
        self.sheets.append((part, t, R, np.zeros(len(P)), q / at[-1], P.min(0) - R.max(), P.max(0) + R.max())); return self

    def mesh(self, name='clay', smooth=2):
        import openvdb
        g = openvdb.FloatGrid(1.0); g.copyFromArray(self.d); pts, quads = g.convertToQuads(isovalue=0.0)
        co = np.asarray(pts, float) * self.v + self.lo; me = bpy.data.meshes.new(name); me.from_pydata(co.tolist(), [], np.asarray(quads)[:, ::-1].tolist()); ob = link(name, me); tag(ob, 0)
        pick(ob); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        if smooth: relax(ob, np.ones(len(co)), smooth, .5)
        largest(ob)
        if self.sheets:
            co = coords(ob.data); own = np.zeros((len(co), 3), np.float32); best = np.full(len(co), self.v * .7)
            for part, t, r, u, v, lo, hi in self.sheets:
                for i in np.flatnonzero(((co > lo - self.v) & (co < hi + self.v)).all(1)):
                    _, j, d = t.find(co[i])
                    if d - r[j] < best[i]: best[i] = d - r[j]; own[i] = part, u[j], v[j]
            ob.data.attributes['own'].data.foreach_set('vector', own.ravel())
        return ob


def link(name, me):
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def pick(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; return ob


def coords(me):
    c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); return c.reshape(-1, 3).astype(float)


def normals(me):
    c = np.empty(len(me.vertices) * 3, np.float32); me.vertex_normals.foreach_get('vector', c); return c.reshape(-1, 3).astype(float)


def place(me, co):
    me.vertices.foreach_set('co', np.asarray(co, np.float32).ravel()); me.update()


def tag(ob, part, u=0.0, v=0.0):
    """Each point knows its part, and where it is on it, so that paint can follow a fin or an arm."""
    n = len(ob.data.vertices); a = ob.data.attributes.get('own') or ob.data.attributes.new('own', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', np.stack([np.full(n, float(part)), np.broadcast_to(u, n), np.broadcast_to(v, n)], 1).astype(np.float32).ravel())


def owns(me):
    a = np.empty(len(me.vertices) * 3, np.float32); me.attributes['own'].data.foreach_get('vector', a); return a.reshape(-1, 3)


def edges(me):
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); return e.reshape(-1, 2)


def relax(ob, weight, times=8, by=.5):
    """Smooths the skin where weight is above 0."""
    me = ob.data; co = coords(me); e = edges(me); deg = np.maximum(np.bincount(e.ravel(), minlength=len(co)), 1)[:, None]; w = (np.asarray(weight, float) * by)[:, None]
    for _ in range(times):
        s = np.zeros_like(co)
        for k in range(3): s[:, k] = np.bincount(e[:, 0], co[e[:, 1], k], len(co)) + np.bincount(e[:, 1], co[e[:, 0], k], len(co))
        co += (s / deg - co) * w
    place(me, co)


def largest(ob):
    """Drops specks that are not joined to the body."""
    me = ob.data; e = edges(me); lab = np.arange(len(me.vertices))
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == lab).all(): break
        lab = new
    big = np.bincount(lab).argmax()
    if (lab != big).any():
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(lab != big)], context='VERTS'); bm.to_mesh(me); bm.free()


def blade(name, part, stations, nu=46, nv=60, sharp=.75, mirror=False, ripple=None, tip=.08):
    """A closed fin, wing or fluke. stations: (how far out from 0 to 1, front edge, back edge, half thickness)."""
    s = [a[0] for a in stations]; v = np.sin(np.linspace(0, PI / 2, nv))**.9; T = lambda i, k: curve([(a, st[i][k]) for a, st in zip(s, stations)], v)
    F = np.stack([T(1, k) for k in range(3)], -1); B = np.stack([T(2, k) for k in range(3)], -1); H = curve([(a, st[3]) for a, st in zip(s, stations)], v)
    M = (F + B) / 2; near = np.clip((v - (1 - tip)) / tip, 0, 1); q = np.sqrt(np.maximum(1 - near**2, .0004))[:, None]; F, B = M + (F - M) * q, M + (B - M) * q  # the tip is round
    chord = B - F; span = np.gradient((F + B) / 2, axis=0); N = np.cross(chord, span); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    for i in range(1, nv):
        if N[i] @ N[i - 1] < 0: N[i] *= -1
    ang = np.linspace(0, 2 * PI, nu, endpoint=False); c = .5 - .5 * np.cos(ang); th = np.sign(np.sin(ang)) * np.abs(np.sin(ang))**.8 * (1 - c)**sharp * 1.5  # round in front, thin behind
    P = F[None] + chord[None] * c[:, None, None] + N[None] * (th[:, None] * H[None])[..., None]
    if ripple is not None: P = P + N[None] * ripple(c[:, None], v[None])[..., None]
    co = np.concatenate([P.transpose(1, 0, 2).reshape(-1, 3), [P[:, 0].mean(0)], [P[:, -1].mean(0)]]); n = nu * nv; faces = []
    for j in range(nv - 1):
        for i in range(nu): k = (i + 1) % nu; faces.append((j * nu + i, j * nu + k, (j + 1) * nu + k, (j + 1) * nu + i))
    for i in range(nu): k = (i + 1) % nu; faces.append((n, k, i)); faces.append((n + 1, (nv - 1) * nu + i, (nv - 1) * nu + k))
    U = np.concatenate([np.tile(c, nv), [.5, .5]]); W = np.concatenate([np.repeat(v, nu), [0, 1]]); out = []
    for sg in (1, -1) if mirror else (1,):
        me = bpy.data.meshes.new(name); me.from_pydata((co * [sg, 1, 1]).tolist(), [], faces); ob = link(name, me); tag(ob, part, U, W); pick(ob)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); out.append(ob)
    return out


def fuse(body, parts, reach=.012, times=14):
    """Cuts closed parts into the body, then softens the skin round each join as far as reach."""
    from mathutils.kdtree import KDTree
    for o in parts:
        m = pick(body).modifiers.new('b', 'BOOLEAN'); m.operation = 'UNION'; m.solver = 'MANIFOLD'; m.object = o; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(o)
    me = body.data; own = owns(me); e = edges(me); seam = np.abs(own[e[:, 0], 0] - own[e[:, 1], 0]) > .01; co = coords(me); at = co[np.unique(e[seam])]
    if len(at) and reach:
        t = KDTree(len(at)); [t.insert(p, i) for i, p in enumerate(at)]; t.balance(); near = np.array([t.find(p)[2] for p in co]); w = 1 - sstep(reach * .3, reach, near)
        relax(body, w, times, .5)
    return body


def push(ob, f):
    """Moves the skin along its own direction by f(place, direction, own), for folds, slits and wrinkles."""
    me = ob.data; co, n = coords(me), normals(me); place(me, co + n * f(co, n, owns(me))[:, None]); return ob


def skin(ob, y, z, reach=.006):
    """How far out to the side the skin is at a height and a length."""
    c = coords(ob.data); m = np.hypot(c[:, 1] - y, c[:, 2] - z) < reach; return float(c[m, 0].max())


def drop(ob, parts):
    """Takes whole parts away."""
    import bmesh
    own = np.round(owns(ob.data)[:, 0]); bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(np.isin(own, parts))], context='VERTS'); bm.to_mesh(ob.data); bm.free()


def join(obs):
    """Puts separate pieces with the body, which is first. A quarter is added to the number of a fin that is not cut into the
    body, and the bake then reads its paint straight from the light version, as rays could find the fin beside it."""
    for o in obs[1:]:
        a = owns(o.data)
        if (a[:, 0] < 5).all(): a[:, 0] += .25; o.data.attributes['own'].data.foreach_set('vector', a.ravel())
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); return obs[0]


def solid(name, part, co, faces, u=0.0, v=0.0):
    """A small separate piece, such as an eye, a tooth or a claw."""
    import bmesh
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(co, float).tolist(), [], faces); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()  # the outside faces out
    ob = link(name, me); tag(ob, part, u, v); return ob


def orb(part, c, r, nu=32, nv=20, turn=None):
    """An eye. Its u is how far a point is from the middle of the pupil side, which faces outwards along x."""
    r = np.array(r if hasattr(r, '__len__') else [r] * 3, float); a = np.linspace(0, 2 * PI, nu, endpoint=False); b = np.linspace(0, PI, nv + 1)[1:-1]
    q = np.concatenate([np.stack([np.cos(x) * np.ones(nu), np.sin(x) * np.cos(a), np.sin(x) * np.sin(a)], 1) for x in b] + [[[1, 0, 0], [-1, 0, 0]]]); m = len(b); F = []
    for j in range(m - 1):
        for i in range(nu): k = (i + 1) % nu; F.append((j * nu + i, (j + 1) * nu + i, (j + 1) * nu + k, j * nu + k))
    for i in range(nu): k = (i + 1) % nu; F.append((m * nu, i, k)); F.append((m * nu + 1, (m - 1) * nu + k, (m - 1) * nu + i))
    sg = 1 if c[0] >= 0 else -1; u = np.arccos(np.clip(q[:, 0], -1, 1)) / PI; v = np.arctan2(q[:, 2], q[:, 1]) / (2 * PI) + .5; p = q * r
    if turn is not None: p = p @ np.array(Matrix.Rotation(math.radians(turn), 3, 'Z')).T
    return solid('eye', part, p * [sg, 1, 1] + np.array(c, float), F if sg > 0 else [f[::-1] for f in F], u, v)


def cone(part, a, b, r, flat=1.0, bend=(0, 0, 0), nu=10, nv=8, side=None, cap=True):
    """A tooth, claw or spine from a to b. side: the way in which it is flat. cap=False leaves off the buried end, which bends the light on thin ones."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; s = np.array(side if side is not None else ([1, 0, 0] if abs(d[0]) < .9 else [0, 1, 0]), float); s -= d * (s @ d); s /= np.linalg.norm(s); t = np.cross(d, s)
    v = np.linspace(0, 1, nv); an = np.linspace(0, 2 * PI, nu, endpoint=False); co = []; u = []
    for x in v[:-1]:
        q = r * (1 - x)**.8; c = a + d * L * x + np.array(bend) * x * x
        for y in an: co.append(c + s * math.cos(y) * q * flat + t * math.sin(y) * q); u.append(x)
    co.append(b + np.array(bend)); u.append(1); m = nv - 1; F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(m - 1) for i in range(nu)] + [((m - 1) * nu + i, (m - 1) * nu + (i + 1) % nu, m * nu) for i in range(nu)] + ([tuple(range(nu))[::-1]] if cap else [])
    return solid('cone', part, co, F, np.array(u), 0)


def tube(part, path, r, nu=8, n=40):
    """A long thin feeler along a smooth line. r: one radius for each point of the line."""
    p = np.array(path, float); t = np.linspace(0, 1, len(p)); q = np.linspace(0, 1, n); C = np.stack([curve(list(zip(t, p[:, i])), q) for i in range(3)], -1); R = curve(list(zip(t, r)), q) if len(p) > 2 else np.interp(q, t, r)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); s = np.cross(T[0], [0, 0, 1.]); s = s if np.linalg.norm(s) > .1 else V(1, 0, 0); co = []; an = np.linspace(0, 2 * PI, nu, endpoint=False)
    for c, d, k in zip(C, T, R): s = s - d * (s @ d); s /= np.linalg.norm(s); b = np.cross(d, s); co += [c + (s * math.cos(a) + b * math.sin(a)) * k for a in an]
    F = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(n - 1) for i in range(nu)] + [tuple(range(nu))[::-1], tuple(range((n - 1) * nu, n * nu))]
    return solid('tube', part, co, F, np.repeat(q, nu), np.tile(an / (2 * PI), n))


def along(p, path):
    """How far each place is from a line of straight pieces, and how far along the line it is, from 0 to 1."""
    w = np.array(path, float); L = np.linalg.norm(np.diff(w, axis=0), axis=1); total = L.sum(); best, at = np.full(len(p), 9.), np.zeros(len(p)); s = 0
    for a, b, l in zip(w, w[1:], L):
        t = np.clip((p - a) @ (b - a) / l**2, 0, 1); d = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1); m = d < best; best[m] = d[m]; at[m] = (s + t[m] * l) / total; s += l
    return best, at


# Parts with this number or more are separate small pieces. Parts below it are one skin.
APART = 5


# --- baking -------------------------------------------------------------------------------------------
class Skin:
    """What paint can see at each pixel: its place p, direction n, part, place on that part (u, v), and how shaded it is."""

    def __init__(self, p, n, own, shade): self.p, self.n, self.part, self.u, self.v, self.shade = p, n, own[:, 0], own[:, 1], own[:, 2], shade

    def of(self, part): return (np.abs(self.part - part) < .5).astype(float)


def unwrap(ob):
    lib.flatten(pick(ob), True)


def busy(ob, detail, m):
    """Keeps more triangles where detail(p) is near 1, such as a face."""
    if not detail: return
    g = ob.vertex_groups.new(name='far'); w = 1 - .85 * np.clip(detail(coords(ob.data)), 0, 1); q = np.round(w * 20) / 20
    for x in np.unique(q): g.add(np.flatnonzero(q == x).tolist(), float(x), 'REPLACE')
    m.vertex_group = 'far'; m.vertex_group_factor = 1


def settle(low, high):
    """Thinning blurs where the points of a fin lie along it, and its stripes would smear. They are read again from the sculpture."""
    from mathutils.kdtree import KDTree
    a, b = owns(low.data), owns(high.data); fin = lambda o: np.abs(o[:, 0] % 1 - .25) < .05; pick = np.flatnonzero(fin(a))
    if not len(pick): return
    at, co = coords(low.data), coords(high.data)
    for part in np.unique(np.round(a[pick, 0] - .25)):
        src = np.flatnonzero(fin(b) & (np.round(b[:, 0] - .25) == part)); tree = KDTree(len(src))
        if not len(src): continue
        for i, v in enumerate(co[src]): tree.insert(v, i)
        tree.balance()
        for i in pick[np.round(a[pick, 0] - .25) == part]: a[i, 1:] = b[src[tree.find(at[i])[1]], 1:]
    low.data.attributes['own'].data.foreach_set('vector', a.astype(np.float32).ravel())


def bake(name, high, faces, size, paint, rough=.5, shade=.6, unwrapped=unwrap, detail=None, light=None):
    """One light version of the sculpture, with everything that was lost kept in its textures."""
    low = light(faces) if light else link(name, high.data.copy()); pick(low); n = sum(len(p.vertices) - 2 for p in low.data.polygons)
    if n > faces and not light: m = low.modifiers.new('d', 'DECIMATE'); m.ratio = faces / n; m.use_collapse_triangulate = True; busy(low, detail, m); bpy.ops.object.modifier_apply(modifier='d')
    if n > faces and not light and sum(len(p.vertices) - 2 for p in low.data.polygons) > faces * 1.3 and not owns(low.data).any():
        # A tangle of branches is full of holes, which thinning cannot close. From far away they can be closed.
        bpy.data.objects.remove(low); low = link(name, high.data.copy()); pick(low); m = low.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = max(high.dimensions) * .022; bpy.ops.object.modifier_apply(modifier='r'); tag(low, 0)
        m = low.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, faces / sum(len(p.vertices) - 2 for p in low.data.polygons)); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    if n > faces and not light: settle(low, high)
    for p in low.data.polygons: p.use_smooth = True
    unwrapped(low); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'  # the graphics card is not faster for a few samples, and can be busy
    span = max(high.dimensions); cage = span * (.0035 if faces > 15000 else .014 if faces > 3000 else .03)
    def pic(kind, colour=False): im = bpy.data.images.new(kind, size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 0, 0, 0); return im
    def read(im): a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(-1, 4)
    hm = bpy.data.materials.new('h'); hm.use_nodes = True; nt = hm.node_tree; em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes['Material Output']; add = nt.nodes.new('ShaderNodeVectorMath'); add.inputs[1].default_value = (4, 4, 4); nt.links.new(add.outputs[0], em.inputs[0]); geo = nt.nodes.new('ShaderNodeNewGeometry'); att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_name = 'own'
    high.data.materials.clear(); high.data.materials.append(hm); lm = bpy.data.materials.new('l'); lm.use_nodes = True; tex = lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active = tex; low.data.materials.clear(); low.data.materials.append(lm)
    def run(kind, samples, source=None):
        im = pic(kind); tex.image = im; sc.cycles.samples = samples
        if source: nt.links.new(source, add.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
        else: nt.links.new(nt.nodes['Principled BSDF'].outputs[0], out.inputs[0])
        bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 3, margin=max(4, size // 128), margin_type='EXTEND', use_clear=True); return read(im)
    a = run('EMIT', 1, geo.outputs['Position']); on = a[:, 3] > .5; p = a[:, :3] - 4; nrm = run('EMIT', 1, geo.outputs['Normal'])[:, :3] - 4; own = run('EMIT', 1, att.outputs['Vector'])[:, :3] - 4
    if sc.world is None: sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = span * .12; ao = run('AO', 32)[:, 0]; t = run('NORMAL', 4)[:, :3]
    # Missed rays leave holes, which take the place of the light version itself.
    own_p, own_n, own_o = lib.places(low, size, 'own'); whole = np.abs(own_o[:, 0] - np.round(own_o[:, 0])) < .04
    # A ray can also find the fin next to this one. Then the light version's own place is the true one.
    miss = ~on | (np.abs(p) > 3.5).any(1) | (whole & ((np.abs(own[:, 0] - own_o[:, 0]) > .5) | ((own_o[:, 0] > .5) & ((np.abs(own[:, 2] - own_o[:, 2]) > .07) | (np.abs(own[:, 1] - own_o[:, 1]) > .2) )))) | (np.linalg.norm(p - own_p, axis=1) > max(cage * .7, span * .006))
    fin = np.abs(own_o[:, 0] % 1 - .25) < .05; shade_ = np.where(fin & on & (np.abs(own[:, 0] - own_o[:, 0]) < .5), np.maximum(ao, .35), 1); miss |= fin
    p[miss] = own_p[miss]; nrm[miss] = own_n[miss]; t[miss] = (.5, .5, 1); ao[miss] = shade_[miss]; own[miss] = own_o[miss]
    turned = (nrm * own_n).sum(1) < -.2; nrm[turned] = own_n[turned]; t[turned] = (.5, .5, 1); ao[turned] = 1  # a thin edge can find the far side of a fin, and a leg the one beside it
    t[own[:, 0] > APART - .5] = (.5, .5, 1)  # eyes, teeth and claws are smooth
    k = Skin(p.astype(float), nrm.astype(float), own.astype(float), ao.astype(float)); c, h, r = paint(k); c = np.clip(c, 0, 1) * (1 - shade * (1 - ao[:, None]))
    # Fine bumps are real heights, so they look the same at every texture size.
    P = p.reshape(size, size, 3); H = np.asarray(h, np.float32).reshape(size, size); du = np.linalg.norm(np.roll(P, -1, 1) - np.roll(P, 1, 1), axis=-1); dv = np.linalg.norm(np.roll(P, -1, 0) - np.roll(P, 1, 0), axis=-1); good = lambda d: np.where((d > 1e-7) & (d < span * .05), d, 1e9)
    gx = np.clip((np.roll(H, -1, 1) - np.roll(H, 1, 1)) / good(du), -1.2, 1.2); gy = np.clip((np.roll(H, -1, 0) - np.roll(H, 1, 0)) / good(dv), -1.2, 1.2); t = t.reshape(size, size, 3) * 2 - 1; z = np.maximum(t[..., 2], .2)
    t = np.stack([t[..., 0] / z - gx, t[..., 1] / z - gy, np.ones_like(z)], -1); t /= np.linalg.norm(t, axis=-1, keepdims=True)
    low.data.materials.clear(); mat = lib.material(name, lib.image(name + '_c', c.reshape(size, size, 3).astype(np.float32)), lib.image(name + '_n', (t * .5 + .5).astype(np.float32), False), None, rough)
    if r is not None:  # the green of this picture is how rough the skin is, as glTF has it
        R = np.asarray(np.broadcast_to(r, len(p)), np.float32).reshape(size, size); q = max(1, size // 1024); R = R[::q, ::q]; im = lib.image(name + '_r', np.stack([np.ones_like(R), R, np.zeros_like(R)], -1), False); nd = mat.node_tree; b = nd.nodes['Principled BSDF']; ti = nd.nodes.new('ShaderNodeTexImage'); ti.image = im; sp = nd.nodes.new('ShaderNodeSeparateColor'); nd.links.new(ti.outputs[0], sp.inputs[0]); nd.links.new(sp.outputs['Green'], b.inputs['Roughness'])
    low.data.materials.append(mat); keep = [a.name for a in low.data.attributes if a.name == 'own']; [low.data.attributes.remove(low.data.attributes[x]) for x in keep]; return low


# Triangles and texture for High, Medium and Low. STANDARD can be changed to 'high' for the trial.
LEVELS = {'today': ((26000, 2048), (6500, 1024), (1150, 256)), 'high': ((100000, 4096), (6500, 1024), (1150, 256))}


def finish(name, high, paint, rough=.5, shade=.6, unwrapped=unwrap, rig=None, detail=None, thin=(), light=None, thinner=(), levels=None):
    """Bakes all three versions. levels: the triangles and texture of each, where they are not those of an animal. thinner: parts that the version for far away does not have either, such as most of many spines. rig: (joints, moves), where moves(p) gives two joints and the share of the second for
    each point, as body.Joints.weigh does. thin: parts such as whiskers that only the closest version has. light: makes
    each light version itself from a number of triangles, for shapes that thinning would spoil, such as frills and threads."""
    import os
    levels = levels or LEVELS[os.environ.get('STANDARD', 'today')]; out = []
    for k, (faces, size) in enumerate(levels):
        if k == 1 and thin: drop(high, thin)
        if k == 2 and thinner: drop(high, thinner)
        low = bake(name, high, faces, size, paint, rough, shade, unwrapped, detail, light)
        if rig:
            w = np.asarray(rig[1](coords(low.data)), float); w = np.stack([np.round(w[:, 0]) / 32, np.round(w[:, 1]) / 32, np.clip(w[:, 2], 0, 1)], -1)
            a = low.data.attributes.new('_BONE', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', w.astype(np.float32).ravel())
        low.hide_render = True; out.append(low)  # or it would shade the next version, which is in the same place
    for o in out: o.hide_render = False
    if rig: lib.joints = rig[0]
    bpy.data.objects.remove(high); lib.lower.clear(); lib.lower.extend(out[1:]); return out[0]

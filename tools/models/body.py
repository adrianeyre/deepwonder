"""Animals and plants whose limbs grow out of one skin, with joints. Runs inside Blender.

A Body is made of solid pieces (lofts, tubes, balls) that are fused into one skin, so that no limb shows a gap or a
fold where it joins. Thin or hard parts (eyes, claws, teeth, fins, feathers, whiskers) are added to `body.hard`, which
is a lib.Model. Axes are the same as in lib.py: +Y is the nose, +Z is up, and an animal is about 1 long.

Joints: `body.joint(...)` makes one, and a piece says which joints move it. The game turns each joint in the shader.
"""
import json, math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
import lib
from lib import Model, curve, sstep, mix, hexc, fbm, noise, cells, plain

PI = math.pi


class Joints:
    """The skeleton of a model. The angle of a joint is, while it moves: bias + amp * sin(beat * freq + phase),
    and at rest (hauled out, lying on the seabed, holding still): rest. Angles are in radians, by the right hand rule
    round `axis`. A joint moves with its parent. For a stance and a swing, `keys` is the angle at 8 to 16 even moments of
    one beat, used instead of the wave, and `rests` is the same for the time at rest, such as slow breathing."""

    def __init__(self):
        self.list = []

    def add(self, name, pivot, axis, parent=None, amp=0., phase=0., bias=0., rest=0., freq=1., keys=None, rests=None):
        a = np.array(axis, float)
        self.list.append(dict(name=name, pivot=[float(v) for v in pivot], axis=(a / np.linalg.norm(a)).tolist(), parent=self.at(parent), amp=amp, phase=phase, bias=bias, rest=rest, freq=freq, keys=keys, rests=rests))
        return name

    def at(self, name):
        """The number of a joint. 0 is the body itself, which no joint moves."""
        if name is None: return 0
        for i, b in enumerate(self.list):
            if b['name'] == name: return i + 1
        raise KeyError(f'no joint called {name}')

    def weigh(self, t, ramp):
        """ramp: [(t0, t1, joint), ...]. Each joint takes over from the one before it between t0 and t1."""
        t = np.asarray(t, float); a = np.zeros(t.shape); b = np.zeros(t.shape); w = np.zeros(t.shape); last = 0
        for t0, t1, name in ramp:
            k = self.at(name); on = t > t0
            a[on] = last; b[on] = k; w[on] = sstep(t0, t1, t[on]); last = k
        return np.stack([a, b, w], -1)

    def save(self, ob, centre, scale):
        """Writes the joints on the object in the game's axes and size."""
        if not self.list: return
        turn = lambda v: [round(float(v[0]), 5), round(float(v[2]), 5), round(float(-v[1]), 5)]
        ob['joints'] = json.dumps([dict(at=turn((np.array(b['pivot']) - centre) * scale), axis=turn(b['axis']), parent=b['parent'], move=[round(b[k], 4) for k in ('amp', 'phase', 'bias', 'rest', 'freq')], **{k: [round(float(v), 4) for v in b[k]] for k in ('keys', 'rests') if b[k]}) for b in self.list])


def frame(path, n, up=(0, 0, 1)):
    path = np.array(path, float); k = np.linspace(0, 1, len(path)); t = np.linspace(0, 1, n)
    C = np.stack([curve(list(zip(k, path[:, i])), t) if len(path) > 2 else np.interp(t, k, path[:, i]) for i in range(3)], -1)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    side = np.cross(T, np.array(up, float)); bad = np.linalg.norm(side, axis=1) < .08; side[bad] = np.cross(T[bad], [1., 0, 0])
    side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    for i in range(1, n):  # the frame never flips over
        if side[i] @ side[i - 1] < 0: side[i] *= -1
    return t, C, T, side, np.cross(side, T)


class Body:
    def __init__(self):
        self.pieces, self.hard, self.joints = [], Model(), Joints()

    def joint(self, *a, **k): return self.joints.add(*a, **k)

    def loft(self, path, wide, high=None, power=2., move=None, up=(0, 0, 1), nu=28, nv=64, tag=None):
        """A solid piece along a path. wide, high: half its width and height, as a number or [(t, r), ...] over the path.
        move: the joints along it, [(t0, t1, joint), ...]. tag: a name to ask for with body.near()."""
        t, C, T, X, Z = frame(path, nv, up); get = lambda r: curve(r, t) if isinstance(r, list) else np.full(nv, float(r))
        w = np.maximum(get(wide), 1e-4); h = w if high is None else np.maximum(get(high), 1e-4); a = np.linspace(0, 2 * PI, nu, endpoint=False); ex = 2 / power
        x = np.sign(np.sin(a)) * np.abs(np.sin(a))**ex; z = np.sign(np.cos(a)) * np.abs(np.cos(a))**ex
        P = C[None] + x[:, None, None] * X[None] * w[None, :, None] + z[:, None, None] * Z[None] * h[None, :, None]
        v = np.concatenate([P.reshape(-1, 3), [C[0] - T[0] * min(w[0], h[0]) * .5, C[-1] + T[-1] * min(w[-1], h[-1]) * .5]]); f = []
        for i in range(nu):
            j = (i + 1) % nu; f += [(i * nv + k, i * nv + k + 1, j * nv + k + 1, j * nv + k) for k in range(nv - 1)]
            f += [(nu * nv, i * nv, j * nv), (nu * nv + 1, j * nv + nv - 1, i * nv + nv - 1)]
        self.pieces.append(dict(v=v, f=f, C=C, t=t, w=w, h=h, X=X, Z=Z, move=move, tag=tag)); return self

    def ball(self, c, r, move=None, tag=None):
        """A solid lump. r: one radius, or three."""
        r = np.array(r if hasattr(r, '__len__') else [r] * 3, float); k = np.linspace(-1, 1, 24); s = np.sqrt(np.maximum(1 - k * k, 0)); c = np.array(c, float); j = move
        return self.loft([c - [0, r[1], 0], c, c + [0, r[1], 0]], list(zip((k + 1) / 2, s * r[0])), list(zip((k + 1) / 2, s * r[2])), move=[(-2, -1, j)] if isinstance(j, str) else j, nv=24, nu=24, tag=tag)

    def both(self, make):
        """Calls make(side) for the right (1) and the left (-1)."""
        for sg in (1, -1): make(sg)
        return self

    # --- which piece a point belongs to -----------------------------------------------------------------
    def _to(self, p, piece):
        """How far each point is from the middle line of a piece, compared with its thickness there, and how far along."""
        best = np.full(len(p), 1e9); at = np.zeros(len(p))
        for k in range(len(piece['t'])):
            d = p - piece['C'][k]; x = d @ piece['X'][k]; z = d @ piece['Z'][k]; y2 = np.maximum((d * d).sum(1) - x * x - z * z, 0)
            e = np.sqrt((x / piece['w'][k])**2 + (z / piece['h'][k])**2 + y2 / max(min(piece['w'][k], piece['h'][k]), .004)**2); m = e < best; best[m] = e[m]; at[m] = piece['t'][k]
        return best, at

    def near(self, p, tag):
        """For painting: how close each point is to the pieces with this tag (1 is on their surface), and how far along."""
        q = p.reshape(-1, 3); best = np.full(len(q), 1e9); at = np.zeros(len(q))
        for piece in self.pieces:
            if piece['tag'] != tag: continue
            for i in range(0, len(q), 400000):
                e, t = self._to(q[i:i + 400000], piece); m = e < best[i:i + 400000]; best[i:i + 400000][m] = e[m]; at[i:i + 400000][m] = t[m]
        return best.reshape(p.shape[:-1]), at.reshape(p.shape[:-1])

    def owned(self, p):
        """The joints that move each point: those of the piece that it lies on."""
        best = np.full(len(p), 1e9); out = np.zeros((len(p), 3))
        for piece in self.pieces:
            e, t = self._to(p, piece); m = e < best; best[m] = e[m]; out[m] = self.joints.weigh(t[m], piece['move']) if piece['move'] else 0
        return out

    # --- output -----------------------------------------------------------------------------------------
    def build(self, name, paint, voxel=.004, soft=3, relief=None, bump=1., rough=.5, faces=(25000, 6200, 1150), sizes=(2048, 1024, 256), glow=None, solidify=None, layer=None):
        """paint(p, n): the colour at points of the skin, given the way it faces. relief(p, n): its fine height, about 0 to 1.
        voxel: the smallest detail that the fused skin keeps. soft: how many times it is smoothed."""
        objs = []
        if self.pieces:
            v, f, o = [], [], 0
            for q in self.pieces: v.append(q['v']); f += [tuple(i + o for i in x) for x in q['f']]; o += len(q['v'])
            ob = mesh(name, np.concatenate(v), f); active(ob)
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
            r = ob.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; bpy.ops.object.modifier_apply(modifier='r')
            if soft: s = ob.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = soft; bpy.ops.object.modifier_apply(modifier='s')
            m = len(ob.data.vertices); put(ob.data, 'field', np.zeros((m, 3))); put(ob.data, 'span', np.zeros((m, 3))); objs.append(ob)
        for i, part in enumerate(self.hard.parts):
            P = part['P']; nu, nv = P.shape[:2]; g = [(a * nv + b, a * nv + b + 1, a * nv + nv + b + 1, a * nv + nv + b) for a in range(nu - 1) for b in range(nv - 1)]
            ob = mesh(name, P.reshape(-1, 3), g); U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
            put(ob.data, 'field', np.stack([np.full(U.shape, i + 1.), U, V], -1).reshape(-1, 3))
            lu = np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0).max(); lv = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1).max()
            put(ob.data, 'span', np.broadcast_to([lu, lv, 0], (nu * nv, 3))); objs.append(ob)
            if part.get('move'): put(ob.data, 'own', part['move'](P.reshape(-1, 3)))
            else: put(ob.data, 'own', np.full((nu * nv, 3), -1.))
        if self.pieces: put(objs[0].data, 'own', np.full((len(objs[0].data.vertices), 3), -1.))
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        whole = bpy.context.view_layer.objects.active; lib.lower.clear(); done = []
        for n, size in zip(faces, sizes):
            ob = bpy.data.objects.new(name, whole.data.copy()); bpy.context.scene.collection.objects.link(ob); active(ob); self.trim(ob, n)
            for p in ob.data.polygons: p.use_smooth = True
            chart(ob, layer); self.colour(ob, name, size, paint, relief, bump * size / 2048, rough, glow)
            if self.joints.list:
                own = get(ob.data, 'own'); co = coords(ob.data).astype(float)
                # Simplifying averages the numbers of the joints, which would name another joint. So they are worked out again.
                part = np.round(get(ob.data, 'field')[:, 0]).astype(int)
                for i, q in enumerate(self.hard.parts):
                    if q.get('move') and (part == i + 1).any(): own[part == i + 1] = nearest(q['P'].reshape(-1, 3), q['move'](q['P'].reshape(-1, 3)), co[part == i + 1])
                w = np.where(own[:, :1] < -.5, self.owned(co) if self.pieces else 0, own)
                w = np.stack([np.round(w[:, 0]) / 32, np.round(w[:, 1]) / 32, np.clip(w[:, 2], 0, 1)], -1); put(ob.data, '_BONE', w)
            for k in ('field', 'span', 'own'): ob.data.attributes.remove(ob.data.attributes[k])
            done.append(ob)
        bpy.data.objects.remove(whole); lib.lower.extend(done[1:]); lib.joints = self.joints; return done[0]

    def trim(self, ob, faces):
        for _ in range(3):
            n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            if n <= faces * 1.02: return
            d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = faces / n; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
        if not self.hard.parts and sum(len(p.vertices) - 2 for p in ob.data.polygons) > faces * 1.15:
            # Thinning cannot close the loops of a net. From far away they can be closed.
            r = ob.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = max(ob.dimensions) * .03; bpy.ops.object.modifier_apply(modifier='r'); m = len(ob.data.vertices)
            for k, x in (('field', 0.), ('span', 0.), ('own', -1.)):
                if k in ob.data.attributes: ob.data.attributes.remove(ob.data.attributes[k])
                put(ob.data, k, np.full((m, 3), x))
            d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, faces / sum(len(p.vertices) - 2 for p in ob.data.polygons)); d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')

    def colour(self, ob, name, size, paint, relief, bump, rough, glow):
        p, nrm, field = fields(ob, size); on = np.abs(field).sum(1) + np.abs(p).sum(1) > 1e-9; part = np.round(field[:, 0]).astype(int)
        col = np.zeros((size * size, 3), np.float32); hgt = np.full(size * size, .5, np.float32); glw = np.zeros((size * size, 3), np.float32); lit = False
        nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
        for i in range(len(self.hard.parts) + 1):
            m = np.flatnonzero(on & (part == i))
            if not len(m): continue
            if i == 0:
                col[m] = np.clip(paint(p[m], nrm[m]), 0, 1)
                hgt[m] = relief(p[m], nrm[m]) if relief else fbm(p[m], 70, 3) * .7 + fbm(p[m], 9, 5, 3) * .5
                if glow: glw[m] = np.clip(glow(p[m], nrm[m]), 0, 1); lit = True
            else:
                part_ = self.hard.parts[i - 1]; u, v = np.clip(field[m, 1], 0, 1), np.clip(field[m, 2], 0, 1); col[m] = np.clip(part_['paint'](p[m], u, v), 0, 1)
                hgt[m] = part_['bump'](p[m], u, v) if part_['bump'] else fbm(p[m], 60, 3) * .3
                if part_['glow'] is not None: glw[m] = np.clip(part_['glow'](p[m], u, v), 0, 1); lit = True
        col[~on] = col[on].mean(0) if on.any() else 0; sq = lambda a: a.reshape(size, size, *a.shape[1:]); ob.data.materials.clear()
        ob.data.materials.append(lib.material(name, lib.image(name + '_c', sq(col)), lib.image(name + '_n', lib.normal_map(sq(hgt), bump).astype(np.float32), False), lib.image(name + '_g', sq(glw)) if lit else None, rough))


# --- parts of `hard` ------------------------------------------------------------------------------------
def moves(model, count, joints, ramp, along=None, start=None):
    """Says which joints move the last `count` parts of a lib.Model. Without this they move with the skin under them.
    ramp: [(d0, d1, joint), ...], where d is the distance from `start` in the direction `along`. One joint name moves all."""
    if isinstance(ramp, str): f = lambda p, k=joints.at(ramp): np.broadcast_to([0., k, 1.], (len(p), 3)).copy()
    else: s = np.array(start, float); d = np.array(along, float); d /= np.linalg.norm(d); f = lambda p: joints.weigh((p - s) @ d, ramp)
    for part in model.parts[-count:]: part['move'] = f


def eye(model, c, r, out, iris='#c9a227', pupil=.45, slit=None, white=None, share=.03):
    """An eyeball at c that looks towards `out`. pupil: how much of it. slit: (wide, high) makes the pupil an oval. white: the colour round the iris."""
    c = np.array(c, float); d = np.array(out, float); d /= np.linalg.norm(d); x = np.cross([0, 0, 1.], d); x /= np.linalg.norm(x) + 1e-9; y = np.cross(d, x); W = hexc(white or '#0b0a0a'); I = hexc(iris)
    def paint(p, v, u):
        q = (p - c) / (np.linalg.norm(p - c, axis=-1, keepdims=True) + 1e-9); f = q @ d; a, b = q @ x, q @ y; s = slit or (1, 1); e = np.hypot(a / s[0], b / s[1]); front = f > 0
        col = mix(np.broadcast_to(W, p.shape), I * (.75 + .5 * fbm(q, 9))[..., None], (1 - sstep(.72, .8, np.hypot(a, b))) * front)
        return mix(col, np.array([.01, .01, .012]), (1 - sstep(pupil * .9, pupil, e)) * front)
    return model.ball(c, r, paint, share=share)


def fan(paint, rays=8, dark=.3):
    """Paint for a fin with rays."""
    C = hexc(paint) if isinstance(paint, str) else paint
    return lambda p, a, b: C * ((1 - dark + dark * np.abs(np.sin(a * rays * PI))**.4) * (.88 + .24 * fbm(p, 30)))[..., None]


# --- Blender --------------------------------------------------------------------------------------------
def nearest(P, V, q):
    """The values V of the points P, at the places q."""
    kd = KDTree(len(P)); [kd.insert(p, i) for i, p in enumerate(P)]; kd.balance(); return np.asarray(V)[[kd.find(x)[1] for x in q]]


def active(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob


def mesh(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, float).tolist(), [], f); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def put(me, name, v):
    at = me.attributes.get(name) or me.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.asarray(v, np.float32).ravel())


def get(me, name):
    v = np.zeros(len(me.vertices) * 3, np.float32); me.attributes[name].data.foreach_get('vector', v); return v.reshape(-1, 3)


def coords(me):
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); return co.reshape(-1, 3)


def chart(ob, layer=None):
    """Lays out the texture: the skin in a few large pieces, each seen straight on, and every hard part as one strip.
    layer: gives each place a number, and places with different numbers never share a piece, such as a net and what is below it."""
    me = ob.data; nf = len(me.polygons); co = coords(me); field = get(me, 'field'); span = get(me, 'span'); n = np.zeros(nf * 3, np.float32); me.polygons.foreach_get('normal', n); n = n.reshape(-1, 3)
    total = np.zeros(nf, np.int32); me.polygons.foreach_get('loop_total', total); loop = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', loop); face = np.repeat(np.arange(nf), total)
    first = np.concatenate([[0], np.cumsum(total)[:-1]]); part = np.round(field[loop[first], 0]).astype(int); area = np.zeros(nf, np.float32); me.polygons.foreach_get('area', area)
    owner = {}; pairs = []
    for p in me.polygons:
        if part[p.index]: continue
        for e in p.edge_keys:
            if e in owner: pairs.append((owner[e], p.index))
            else: owner[e] = p.index
    tag = part + 1000000; side = np.zeros(nf, int)
    if pairs:
        pairs = np.array(pairs); s = n * area[:, None]
        for _ in range(10):
            k = s.copy(); np.add.at(k, pairs[:, 0], s[pairs[:, 1]]); np.add.at(k, pairs[:, 1], s[pairs[:, 0]]); s = k / np.maximum(np.linalg.norm(k, axis=1, keepdims=True), 1e-9) * area[:, None]
        ways = np.array([(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)], float); side = np.argmax(s / np.maximum(area[:, None], 1e-12) @ ways.T + np.array([.12, .12, 0, 0, 0, 0]), 1); near = [[] for _ in range(nf)]
        if layer:
            wrong = (n * ways[side]).sum(1) < .1; side[wrong] = np.argmax(n[wrong] @ ways.T, 1)
            kind = layer(np.array([co[list(p.vertices)].mean(0) for p in me.polygons])); pairs = pairs[kind[pairs[:, 0]] == kind[pairs[:, 1]]]
        for x, y in pairs: near[x].append(y); near[y].append(x)
        def pieces():
            t = np.full(nf, -1); groups = []
            for i in np.flatnonzero(part == 0):
                if t[i] >= 0: continue
                t[i] = len(groups); todo = [i]; group = []
                while todo:
                    j = todo.pop(); group.append(j)
                    for k in near[j]:
                        if t[k] < 0 and side[k] == side[i]: t[k] = t[i]; todo.append(k)
                groups.append(group)
            return t, groups
        for _ in range(4):
            for group in pieces()[1]:
                if len(group) < 24:
                    beside = [side[k] for j in group for k in near[j] if side[k] != side[j]]
                    if beside: side[group] = np.bincount(beside).argmax()
        t, _ = pieces(); tag = np.where(part == 0, t, tag)
    _, tag = np.unique(tag, return_inverse=True); q = co[loop]; w = side[face]
    flat = np.where((w < 2)[:, None], q[:, [0, 1]], np.where((w < 4)[:, None], q[:, [1, 2]], q[:, [0, 2]])); strip = field[loop][:, 1:] * np.maximum(span[loop][:, :2], 1e-4)
    uv = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name='UVMap'); me.uv_layers.active = uv
    out = np.where((part[face] == 0)[:, None], flat, strip) + np.stack([tag[face] * 4., 0 * face], 1); uv.data.foreach_set('uv', out.astype(np.float32).ravel()); active(ob)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.004, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')


def fields(ob, size):
    """The place, the way it faces, and the part, u and v at every pixel of the texture."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'; active(ob); out = []
    for kind in ('Position', 'Normal', 'field'):
        im = bpy.data.images.new('at' + kind, size, size, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 0, 0, 0)
        m = bpy.data.materials.new('at'); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t; add = nt.nodes.new('ShaderNodeVectorMath'); add.inputs[1].default_value = (4, 4, 4)  # emission cannot be negative
        if kind == 'field': g = nt.nodes.new('ShaderNodeAttribute'); g.attribute_name = 'field'; nt.links.new(g.outputs['Vector'], add.inputs[0])
        else: g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs[kind], add.inputs[0])
        em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(add.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0]); ob.data.materials.clear(); ob.data.materials.append(m)
        bpy.ops.object.bake(type='EMIT', margin=10 if size > 600 else 4, use_clear=True); px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)[:, :3]; hit = px.sum(1) > .5; out.append(np.where(hit[:, None], px - 4, 0)); bpy.data.images.remove(im)
    ob.data.materials.clear(); return out

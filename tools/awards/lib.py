"""Shapes, surfaces, the photo studio and the baking that every Badge and Upgrade shares. Runs inside Blender.

Axes are those of the finished file: +X is right, +Y is up and +Z faces the Player. A Badge is about 2 units across.
"""
import bpy, json, math, os
import numpy as np
from mathutils import Matrix, Vector

PI = math.pi
TAU = PI * 2
PARTS = None  # The folder of animals and gear from the game itself, unpacked by scripts/awards.mjs.


def lin(h):
    """A colour written as on a web page, as the plain light values that Blender works in."""
    c = np.array([int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.0,)


# --- surfaces ---------------------------------------------------------------------------------------------
class Nodes:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True
        self.t = self.m.node_tree; self.b = self.t.nodes['Principled BSDF']; self._at = None

    def add(self, kind, **inputs):
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in inputs.items(): self.put(n.inputs[k.replace('_', ' ')], v)
        return n

    def put(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, socket)
        else: socket.default_value = v

    @property
    def at(self):
        """The place of each point on the model, so that patterns run straight across joins."""
        if not self._at: self._at = self.add('NewGeometry').outputs['Position']
        return self._at

    def math(self, op, a, b=0.0, c=0.0):
        n = self.t.nodes.new('ShaderNodeMath'); n.operation = op
        for s, v in zip(n.inputs, (a, b, c)): self.put(s, v)
        return n.outputs[0]

    def noise(self, scale, detail=4.0, rough=.55, squash=None):
        at = self.at
        if squash:
            mp = self.t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = squash; self.t.links.new(at, mp.inputs['Vector']); at = mp.outputs[0]
        return self.add('TexNoise', Vector=at, Scale=scale, Detail=detail, Roughness=rough).outputs[0]

    def span(self, v, lo, hi, a, b):
        n = self.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        for s, x in zip(n.inputs, (v, lo, hi, a, b)): self.put(s, x)
        return n.outputs[0]

    def mix(self, k, a, b):
        n = self.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
        self.put(n.inputs[0], k); self.put(n.inputs[6], a); self.put(n.inputs[7], b)
        return n.outputs[2]

    def bump(self, height, strength=.2, distance=.01, after=None):
        n = self.add('Bump', Height=height, Strength=strength, Distance=distance)
        if after: self.t.links.new(after, n.inputs['Normal'])
        return n.outputs[0]

    def out(self, **inputs):
        for k, v in inputs.items(): self.put(self.b.inputs[k.replace('_', ' ')], v)
        return self.m


_made = {}
def once(f):
    def g(*a, **k):
        key = (f.__name__, a, tuple(sorted(k.items())))
        if key not in _made: _made[key] = f(*a, **k)
        return _made[key]
    return g


GOLD, STEEL, BRASS, TITANIUM = '#f6b650', '#cfd4d8', '#e0a448', '#a9a7a3'


@once
def metal(colour=GOLD, rough=.2, wear=.5, brushed=False, dark=None):
    """Cast or machined metal, with faint scratches, uneven polish and darker metal where fingers do not reach."""
    n = Nodes('metal'); c = lin(colour)
    grain = n.noise(9, 5); fine = n.noise(150, 2, squash=(1, .03, 1) if brushed else None)
    tone = n.mix(n.span(grain, .35, .75, 0, .55 * wear), c, lin(dark) if dark else tuple(x * .55 for x in c[:3]) + (1,))
    r = n.math('ADD', n.span(grain, .3, .75, rough * .8, rough * 1.5), n.span(fine, .3, .7, 0, .12 * wear))
    return n.out(Base_Color=tone, Metallic=1.0, Roughness=r, Normal=n.bump(fine, .1 + .12 * wear, .004, n.bump(grain, .06, .02)))


@once
def enamel(colour, deep, pattern='rays', rough=.1):
    """Glassy enamel over engraved metal. The engraving shows through as lighter and darker colour."""
    n = Nodes('enamel'); x, y, _ = n.add('SeparateXYZ', Vector=n.at).outputs
    r = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', x, x), n.math('MULTIPLY', y, y))); a = n.math('ARCTAN2', y, x)
    if pattern == 'rays':  # Straight rays that ripple outwards, as on an engraved watch dial.
        w = n.math('SINE', n.math('ADD', n.math('MULTIPLY', a, 72.0), n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', r, 42.0)), 1.6)))
    elif pattern == 'waves':  # Overlapping swells.
        w = n.math('SINE', n.math('ADD', n.math('MULTIPLY', y, 78.0), n.math('MULTIPLY', n.math('SINE', n.math('MULTIPLY', x, 16.0)), 2.6)))
    elif pattern == 'web':  # Two spirals that cross.
        w = n.math('MULTIPLY', n.math('SINE', n.math('ADD', n.math('MULTIPLY', a, 36.0), n.math('MULTIPLY', r, 30.0))), n.math('SINE', n.math('SUBTRACT', n.math('MULTIPLY', a, 36.0), n.math('MULTIPLY', r, 30.0))))
    else: w = n.math('MULTIPLY', n.noise(20), 0.0)
    k = n.math('ADD', n.math('MULTIPLY', w, .2), n.span(r, .05, .95, .78, .14))
    return n.out(Base_Color=n.mix(k, lin(deep), lin(colour)), Metallic=.25, Roughness=n.span(n.noise(7), .3, .7, rough, rough * 1.7), Coat_Weight=1.0, Coat_Roughness=.04, Normal=n.bump(n.noise(5, 2), .05, .02))


@once
def paint(colour, rough=.35, wear=.4, bump=.12, scale=90, dark=None, metallic=0.0):
    """Paint, plastic, rubber or cloth. The roughness and the size of the grain tell them apart."""
    n = Nodes('paint'); c = lin(colour); big = n.noise(5, 5); fine = n.noise(scale, 3)
    tone = n.mix(n.span(big, .35, .72, 0, wear), c, lin(dark) if dark else tuple(x * .6 for x in c[:3]) + (1,))
    return n.out(Base_Color=tone, Metallic=metallic, Roughness=n.math('ADD', n.span(big, .3, .7, rough * .85, min(1, rough * 1.25)), n.span(fine, .3, .7, 0, .08)), Normal=n.bump(fine, bump, .006))


@once
def grain(a, b, scale=60, rough=.85, bump=.5, size=.01):
    """Sand, snow, stone or cork: two colours mixed in specks."""
    n = Nodes('grain'); f = n.noise(scale, 5, .7); big = n.noise(scale / 9, 4)
    return n.out(Base_Color=n.mix(n.span(n.math('ADD', n.math('MULTIPLY', f, .6), n.math('MULTIPLY', big, .4)), .38, .62, 0, 1), lin(a), lin(b)), Roughness=rough, Normal=n.bump(f, bump, size, n.bump(big, .4, .03)))


@once
def wood(a='#8a5427', b='#4d2912', rough=.35, along='y'):
    n = Nodes('wood'); s = {'x': (.12, 1, 1), 'y': (1, .12, 1), 'z': (1, 1, .12)}[along]
    g = n.noise(16, 6, .6, s); f = n.noise(110, 3, .6, s)
    return n.out(Base_Color=n.mix(n.span(n.math('ADD', n.math('MULTIPLY', g, .75), n.math('MULTIPLY', f, .25)), .36, .64, 0, 1), lin(a), lin(b)), Roughness=rough, Coat_Weight=.4, Normal=n.bump(f, .25, .005))


@once
def glow(colour, strength=1.0):
    n = Nodes('glow'); return n.out(Base_Color=lin(colour), Emission_Color=lin(colour), Emission_Strength=strength, Roughness=.4)


@once
def clear(colour='#ffffff', rough=.02, weight=1.0, ior=1.33):
    """Glass and water. These stay separate from the baked surfaces, because light has to pass through them."""
    n = Nodes('clear'); m = n.out(Base_Color=lin(colour), Roughness=rough, Transmission_Weight=weight, IOR=ior)
    m['clear'] = 1; return m


@once
def beam(colour, alpha=.35, strength=1.0):
    n = Nodes('beam'); m = n.out(Base_Color=lin(colour), Emission_Color=lin(colour), Emission_Strength=strength, Alpha=alpha, Roughness=.5)
    m['clear'] = 1; return m


# --- shapes -----------------------------------------------------------------------------------------------
def link(name, me, mat, smooth=40, weight=1.0):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.clear(); me.materials.append(mat)
    o['weight'] = weight
    if smooth is not None:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        if smooth < 180: me.set_sharp_from_angle(angle=math.radians(smooth))
    return o


def mesh(verts, faces, mat, smooth=40, weight=1.0, name='mesh'):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.validate()
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    return link(name, me, mat, smooth, weight)


def grid(P, mat, close_u=False, close_v=False, caps=False, **k):
    """A surface through a table of points."""
    P = np.asarray(P, float); a, b = P.shape[:2]; f = []
    for i in range(a if close_u else a - 1):
        for j in range(b if close_v else b - 1): f.append((i * b + j, i * b + (j + 1) % b, (i + 1) % a * b + (j + 1) % b, (i + 1) % a * b + j))
    if caps: f += [tuple(range(b)), tuple((a - 1) * b + j for j in range(b))]
    return mesh(P.reshape(-1, 3), f, mat, **k)


def soften(pts, r=.02, n=4, closed=False):
    """Rounds the corners of an outline, so that every edge catches the light."""
    p = [np.array(q, float) for q in pts]; out = []; m = len(p)
    for i in range(m):
        if not closed and i in (0, m - 1): out.append(p[i]); continue
        a, b, c = p[i - 1], p[i], p[(i + 1) % m]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        d = min(r, lu * .48, lv * .48)
        if d < 1e-6: out.append(b); continue
        s, e = b + u / lu * d, b + v / lv * d
        for t in np.linspace(0, 1, n + 1): out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e)
    return out


def lathe(profile, mat, n=96, r=.015, turn=TAU, **k):
    """Turns a profile of (radius, height) round the Y axis, as on a lathe."""
    q = np.array(soften(profile, r)) if r else np.array(profile, float); a = np.linspace(0, turn, n + (turn < TAU), endpoint=turn < TAU)
    P = np.stack([q[None, :, 0] * np.cos(a)[:, None], np.broadcast_to(q[:, 1], (len(a), len(q))), q[None, :, 0] * np.sin(a)[:, None]], -1)
    return grid(P, mat, close_u=turn >= TAU, **k)


def sweep(outline, profile, mat, r=.012, **k):
    """Runs a closed profile of (outwards, forwards) round a flat closed outline. Makes frames and rims."""
    o = np.array(outline, float); q = np.array(soften(profile, r, closed=True) if r else profile)
    t = np.roll(o, -1, 0) - np.roll(o, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); nrm = np.stack([t[:, 1], -t[:, 0]], -1)
    P = np.concatenate([o[:, None] + nrm[:, None] * q[None, :, :1], np.broadcast_to(q[None, :, 1:], (len(o), len(q), 1))], -1)
    return grid(P, mat, True, True, **k)


def smooth_path(pts, n=60, closed=False):
    """A curve that passes through every point."""
    p = np.array(pts, float); m = len(p); q = np.linspace(0, m if closed else m - 1, n, endpoint=not closed); i = np.minimum(q.astype(int), m - 1 if closed else m - 2); t = (q - i)[:, None]
    g = (lambda j: p[j % m]) if closed else (lambda j: np.where((j < 0)[:, None], 2 * p[0] - p[1], np.where((j >= m)[:, None], 2 * p[-1] - p[-2], p[np.clip(j, 0, m - 1)])))
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def frames(C, closed=False):
    T = (np.roll(C, -1, 0) - np.roll(C, 1, 0)) if closed else np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    u = np.cross(T[0], [0, 0, 1.0]); u = u if np.linalg.norm(u) > .1 else np.cross(T[0], [1.0, 0, 0]); U = []
    for t in T: u = u - t * u.dot(t); u = u / np.linalg.norm(u); U.append(u)
    U = np.array(U)
    if closed:  # Shares out the twist that is left when the curve comes back to its start.
        v = U[-1] - T[0] * U[-1].dot(T[0]); a = math.atan2(np.cross(U[0], v).dot(T[0]), U[0].dot(v)); k = -a * np.arange(len(C)) / len(C)
        V = np.cross(T, U); U = U * np.cos(k)[:, None] + V * np.sin(k)[:, None]
    return T, U, np.cross(T, U)


def tube(path, r, mat, n=60, sides=16, closed=False, flat=1.0, smoothed=True, **k):
    """A round bar, cable or limb along a path. `r` can be a list, and changes smoothly along it."""
    C = smooth_path(path, n, closed) if smoothed else np.array(path, float); m = len(C)
    R = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(r)), r) if hasattr(r, '__len__') else np.full(m, r)
    _, U, V = frames(C, closed); a = np.linspace(0, TAU, sides, endpoint=False)
    P = C[:, None] + (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * V[:, None] * flat) * R[:, None, None]
    return grid(P, mat, closed, True, caps=not closed, **k)


def rope(path, r, mat, turns, n=400, closed=True, strands=3, **k):
    """Twisted strands along a path."""
    C = smooth_path(path, n, closed); _, U, V = frames(C, closed); out = []
    for s in range(strands):
        a = np.linspace(0, TAU * turns, n, endpoint=not closed) + TAU * s / strands
        out.append(tube(C + (np.cos(a)[:, None] * U + np.sin(a)[:, None] * V) * r * .52, r * .56, mat, closed=closed, sides=10, smoothed=False, **k))
    return join(out)


def bevelled(o, width, segments=3, angle=35):
    m = o.modifiers.new('bevel', 'BEVEL'); m.width = width; m.segments = segments; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); m.harden_normals = False
    return settle(o)


def settle(o):
    """Makes modifiers permanent."""
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); old = o.data; o.modifiers.clear(); o.data = me
    if isinstance(old, bpy.types.Mesh): bpy.data.meshes.remove(old)
    return o


def box(size, mat, at=(0, 0, 0), bevel=.02, turn=(0, 0, 0), **k):
    x, y, z = (s / 2 for s in size); v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    o = mesh(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, **k)
    if bevel: bevelled(o, bevel); soft(o)
    return place(o, at, turn)


def soft(o, angle=40):
    o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); o.data.set_sharp_from_angle(angle=math.radians(angle)); return o


def plate(outline, depth, mat, holes=(), bevel=.015, at=(0, 0, 0), turn=(0, 0, 0), **k):
    """Cuts a shape out of sheet metal. `depth` is towards the Player."""
    cu = bpy.data.curves.new('plate', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = max(depth / 2 - bevel, .0005); cu.bevel_depth = bevel; cu.bevel_resolution = 3; cu.offset = -bevel
    for ring in (outline, *holes):
        s = cu.splines.new('POLY'); s.points.add(len(ring) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, ring): p.co = (q[0], q[1], 0, 1)
    return solid(cu, mat, at, turn, **k)


FONT = None
def text(words, size, depth, mat, at=(0, 0, 0), turn=(0, 0, 0), bevel=.008, **k):
    cu = bpy.data.curves.new('text', 'FONT'); cu.body = words; cu.size = size; cu.extrude = max(depth / 2 - bevel, .0005); cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 8
    if FONT: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    return solid(cu, mat, at, turn, **k)


def solid(cu, mat, at, turn, weight=1.0):
    t = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
    return place(link('plate', me, mat, 40, weight), at, turn)


def ball(c, r, mat, n=48, m=32, cut=(0, PI), **k):
    r = np.array(r if hasattr(r, '__len__') else [r] * 3, float); a = np.linspace(0, TAU, n, endpoint=False); b = np.linspace(max(cut[0], 1e-4), min(cut[1], PI - 1e-4), m)
    P = np.stack([np.sin(b)[None] * np.cos(a)[:, None], np.broadcast_to(np.cos(b), (n, m)), np.sin(b)[None] * np.sin(a)[:, None]], -1) * r + np.array(c, float)
    return grid(P, mat, close_u=True, **k)


def place(o, at=(0, 0, 0), turn=(0, 0, 0), scale=1.0):
    """Turns (in degrees, about X, then Y, then Z), then moves. The change is made to the points themselves."""
    s = scale if hasattr(scale, '__len__') else (scale,) * 3
    M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X') @ Matrix.Diagonal((*s, 1))
    for q in o if isinstance(o, (list, tuple)) else [o]: q.data.transform(M)
    return o


def aim(o, frm, to):
    """Points something made along +Y from one place to another."""
    d = Vector(to) - Vector(frm); M = Matrix.Translation(frm) @ Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4()
    for q in o if isinstance(o, (list, tuple)) else [o]: q.data.transform(M)
    return o


def join(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    return objs[0]


def copy(o):
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); return c


def ring(R, r, mat, at=(0, 0, 0), turn=(0, 0, 0), n=128, sides=20, flat=1.0, **k):
    a = np.linspace(0, TAU, n, endpoint=False)
    return place(tube(np.stack([np.cos(a) * R, np.sin(a) * R, a * 0], -1), r, mat, closed=True, sides=sides, smoothed=False, flat=flat, **k), at, turn)


def bolt(at, r, mat, kind='hex', turn=(0, 0, 0), spin=0):
    """A fastener that faces the Player."""
    if kind == 'dome':
        o = lathe([(0, r * .7), (r * .55, r * .58), (r * .9, r * .25), (r, 0), (r, -r * .3)], mat, 24, r * .2)
        place(o, turn=(90, 0, 0)); s = [box((r * 1.15, r * .16, r * .3), metal(rough=.5, colour='#5b4520'), (0, 0, r * .62), 0, (0, 0, spin))]
    else:
        n = 6; a = np.arange(n) * TAU / n + math.radians(spin); o = plate([(math.cos(q) * r, math.sin(q) * r) for q in a], r * .7, mat, bevel=r * .1); place(o, (0, 0, r * .3))
        s = [place(lathe([(0, 0), (r * 1.25, 0), (r * 1.25, -r * .15), (0, -r * .15)], mat, 24, r * .05), turn=(90, 0, 0))]
    return place(join([o, *s]), at, turn)


def capsule_hull(limbs, mat, voxel=.012, smooth=6, **k):
    """Joins round limbs into one soft skin, as clay does. Each limb is a path and a radius."""
    o = join([tube(p, r, mat, n=24, sides=20) if len(p) > 1 else ball(p[0], r, mat, 28, 20) for p, r in limbs] + [ball(p[e], (r[e] if hasattr(r, '__len__') else r), mat, 24, 16) for p, r in limbs if len(p) > 1 for e in (0, -1)])
    m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; s = o.modifiers.new('s', 'SMOOTH'); s.iterations = smooth; s.factor = .5; settle(o)
    return soft(o, 180)


def cut(o, tool, op='DIFFERENCE'):
    m = o.modifiers.new('b', 'BOOLEAN'); m.object = tool; m.operation = op; m.solver = 'EXACT'; settle(o); bpy.data.objects.remove(tool); return soft(o)


# --- things from the game ---------------------------------------------------------------------------------
def model(name, size, at=(0, 0, 0), turn=(0, 0, 0), weight=1.6, tint=None):
    """An animal or a piece of litter from the game. It faces away from the Player until it is turned."""
    had = set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PARTS, name + '.glb')); new = [o for o in bpy.context.scene.objects if o not in had]
    keep = [o for o in new if o.type == 'MESH']
    for o in keep:
        o.data.transform(Matrix.Rotation(-PI / 2, 4, 'X') @ o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o['weight'] = weight
        for m in o.data.materials:
            m.use_backface_culling = False; b = m.node_tree.nodes['Principled BSDF']
            for l in list(b.inputs['Alpha'].links): m.node_tree.links.remove(l)
            b.inputs['Alpha'].default_value = 1; b.inputs['Coat Weight'].default_value = .35; shade(m.node_tree, b.inputs['Base Color'], tint); b.inputs['Coat Roughness'].default_value = .25
    for o in new:
        if o not in keep: bpy.data.objects.remove(o)
    o = join(keep); co = points(o); lo, hi = co.min(0), co.max(0); k = size / (hi - lo).max(); o.data.transform(Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation(-Vector((lo + hi) / 2)))
    return place(o, at, turn)


def shade(t, socket, tint):
    """Colours a pale model without losing its markings."""
    if not tint or not socket.is_linked: return
    n = t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1; n.inputs[7].default_value = lin(tint); t.links.new(socket.links[0].from_socket, n.inputs[6]); t.links.new(n.outputs[2], socket)


def points(o):
    co = np.zeros(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', co); return co.reshape(-1, 3)


def bend(o, f):
    """Moves every point of a shape."""
    co = np.asarray(f(points(o).astype(float)), 'f4'); o.data.vertices.foreach_set('co', co.ravel()); o.data.update(); return o


# --- the studio -------------------------------------------------------------------------------------------
def studio(size, samples):
    """The same soft boxes as src/world/AwardView.tsx, so that a picture and its model match."""
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP'):
        try: p.compute_device_type = kind; p.get_devices()
        except TypeError: continue
        if any(d.type == kind for d in p.devices):
            for d in p.devices: d.use = d.type == kind
            s.cycles.device = 'GPU'; break
    s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 10; s.cycles.transparent_max_bounces = 16; s.cycles.caustics_refractive = False
    for o in s.objects:
        if o.type == 'MESH' and o.data.materials[0].get('clear'): o.visible_shadow = False  # What is inside glass is lit as if the glass were not there.
    s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = size; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .35
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.30, .36, .42, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    for at, wide, tall, power, colour in SOFTBOXES:
        l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size = wide; l.size_y = tall; l.energy = power; l.color = colour
        o = bpy.data.objects.new('l', l); s.collection.objects.link(o); o.location = at; o.rotation_euler = facing(at)


SOFTBOXES = [((-3.2, 3.6, 4.2), 3, 3, 420, (1, .96, .9)), ((4.2, 1.2, 3.2), 1.2, 4.5, 170, (.86, .94, 1)), ((0, 5, -1), 5, 1.6, 240, (1, 1, 1)), ((-4.5, -.5, -1.5), 1.2, 4, 160, (.7, .9, 1)), ((0, -4, 3), 4, 1, 60, (1, .9, .8))]


def facing(at):
    """How to turn a camera or a light at this place so that it looks at the middle, with +Y at the top."""
    z = Vector(at).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); return Matrix((x, z.cross(x), z)).transposed().to_euler()


def shoot(path, turn=(8, -16), zoom=2.42):
    cam = bpy.data.cameras.new('c'); cam.lens = 85; cam.sensor_width = 36; o = bpy.data.objects.new('c', cam); s = bpy.context.scene; s.collection.objects.link(o); s.camera = o
    d = zoom * 85 / 36; a, b = math.radians(turn[0]), math.radians(turn[1]); o.location = (math.sin(b) * math.cos(a) * d, math.sin(a) * d, math.cos(b) * math.cos(a) * d)
    o.rotation_euler = facing(o.location); s.render.filepath = path; bpy.ops.render.render(write_still=True)


# --- baking -----------------------------------------------------------------------------------------------
def wire(m, what):
    """Shows one property of a surface as plain light, so that it can be recorded whatever the surface is."""
    t = m.node_tree; b = t.nodes['Principled BSDF']; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); e = t.nodes.get('bake') or t.nodes.new('ShaderNodeEmission'); e.name = 'bake'
    for l in list(e.inputs[0].links): t.links.remove(l)
    if what is None: t.links.new(b.outputs[0], out.inputs['Surface']); return
    s = b.inputs[what]; e.inputs['Strength'].default_value = 1.0
    if what == 'Emission Color' and b.inputs['Emission Strength'].default_value == 0: e.inputs[0].default_value = (0, 0, 0, 1)
    elif s.is_linked: t.links.new(s.links[0].from_socket, e.inputs[0])
    else: v = s.default_value; e.inputs[0].default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)
    t.links.new(e.outputs[0], out.inputs['Surface'])


def bake(path, size, objs):
    """Turns everything solid into one mesh with one set of pictures, and writes it with the clear parts beside it."""
    s = bpy.context.scene; solids = [o for o in objs if not o.data.materials[0].get('clear')]; clears = [o for o in objs if o not in solids]
    for i, o in enumerate(solids):
        a = o.data.attributes.new('w', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), float(o.get('weight', 1)), 'f4'))
        for l in o.data.uv_layers: l.name = 'UVMap'
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers['UVMap'].active_render = True
    ob = join(solids); me = ob.data; ob.name = me.name = 'award'
    me.uv_layers.active = me.uv_layers.new(name='bake')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    # What the Player looks at gets more of the picture than the back does.
    w = np.zeros(len(me.polygons), 'f4'); me.attributes['w'].data.foreach_get('value', w); nz = np.zeros(len(me.polygons) * 3, 'f4'); me.polygons.foreach_get('normal', nz)
    count = np.zeros(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', count); uv = np.zeros(len(me.loops) * 2, 'f4'); layer = me.uv_layers['bake'].data; layer.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2) * np.repeat(w, count)[:, None]; layer.foreach_set('uv', uv.ravel()); me.attributes.remove(me.attributes['w'])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0015, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    mats = [m for m in me.materials]; s.cycles.use_denoising = False; pics = {}
    for o in s.objects: o.hide_render = o in clears or o.type == 'LIGHT'

    def run(name, kind, samples, srgb=False):
        im = bpy.data.images.new(name, size, size, alpha=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; s.cycles.samples = samples
        for m in mats:
            n = m.node_tree.nodes.get('to') or m.node_tree.nodes.new('ShaderNodeTexImage'); n.name = 'to'; n.image = im; m.node_tree.nodes.active = n
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type=kind, margin=6, use_clear=True)
        px = np.zeros(size * size * 4, 'f4'); im.pixels.foreach_get(px); pics[name] = im; return px.reshape(size, size, 4)
    def flat(name, prop, srgb=False):
        for m in mats: wire(m, prop)
        return run(name, 'EMIT', 1, srgb)
    flat('colour', 'Base Color', True); rough = flat('rough', 'Roughness'); met = flat('metal', 'Metallic'); lit = any(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value > 0 for m in mats)
    if lit: flat('light', 'Emission Color', True)
    for m in mats: wire(m, None)
    run('normal', 'NORMAL', 4); s.world.light_settings.distance = .6; ao = run('shade', 'AO', 48)
    orm = np.ones((size, size, 4), 'f4'); orm[..., 0] = np.clip(ao[..., 0] ** .8, 0, 1); orm[..., 1] = rough[..., 0]; orm[..., 2] = met[..., 0]; pics['orm'] = bpy.data.images.new('orm', size, size); pics['orm'].colorspace_settings.name = 'Non-Color'; pics['orm'].pixels.foreach_set(orm.ravel())

    n = Nodes('award'); t = n.t; pic = lambda k: (setattr(q := n.add('TexImage'), 'image', pics[k]), pics[k].pack(), q)[-1].outputs[0]
    sep = n.add('SeparateColor', Color=pic('orm')).outputs; n.out(Base_Color=pic('colour'), Roughness=sep[1], Metallic=sep[2], Normal=n.add('NormalMap', Color=pic('normal')).outputs[0])
    if lit: n.out(Emission_Color=pic('light'), Emission_Strength=1.0)
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat'); x = t.nodes.new('ShaderNodeGroup'); x.node_tree = g; t.links.new(sep[0], x.inputs[0])
    me.materials.clear(); me.materials.append(n.m); me.polygons.foreach_set('material_index', np.zeros(len(me.polygons), 'i4')); me.uv_layers.remove(me.uv_layers['UVMap'])
    for a in [a.name for a in me.color_attributes]: me.color_attributes.remove(me.color_attributes[a])
    bpy.ops.object.select_all(action='DESELECT')
    for o in [ob, *clears]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=False, export_animations=False, export_image_format='AUTO')

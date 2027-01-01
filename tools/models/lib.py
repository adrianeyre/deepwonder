"""Builds animal models from anatomical profiles, with painted 2K textures. Runs inside Blender.

Axes while building: +Y is the nose, +Z is up. glTF export turns that into -Z forward and +Y up.
"""
import bpy, math, numpy as np
from mathutils import Matrix, Vector

TEX = 2048
PI = math.pi


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def curve(table, xs):
    """Smooth (monotone cubic) interpolation through [(x, y), ...]."""
    t = np.array(sorted(table), float)
    x, y = t[:, 0], t[:, 1]
    if len(x) < 3:
        return np.interp(xs, x, y)
    d = np.diff(y) / np.maximum(np.diff(x), 1e-9)
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-12), 0), [d[-1]]])
    i = np.clip(np.searchsorted(x, xs) - 1, 0, len(d) - 1)
    h = x[i + 1] - x[i]
    u = np.clip((xs - x[i]) / h, 0, 1)
    return (2 * u**3 - 3 * u**2 + 1) * y[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (-2 * u**3 + 3 * u**2) * y[i + 1] + (u**3 - u**2) * h * m[i + 1]


def _hash(x, y, z, seed):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


def noise(p, scale, seed=0):
    q = p * scale + 100
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, scale, seed=0, octaves=4):
    s = 0; a = 0.5; t = 0
    for o in range(octaves):
        s = s + noise(p, scale * 2.03**o, seed + o * 7) * a
        t += a; a *= 0.5
    return s / t


def cells(p, scale, seed=0):
    """Distance to the nearest random point (Worley noise), for spots and tubercles."""
    q = p * scale + 100
    i = np.floor(q).astype(np.int64)
    best = np.full(q.shape[:-1], 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz])
                o = np.stack([_hash(c[..., 0], c[..., 1], c[..., 2], seed + k) for k in range(3)], -1)
                best = np.minimum(best, np.sqrt((((c + o) - q)**2).sum(-1)))
    return best


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-12), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


class Model:
    """Collects parts. Each part is a grid (nu x nv) that owns a rectangle of one shared texture."""

    def __init__(self):
        self.parts = []
        self.rects = []

    def add(self, P, paint, share, bump=None, closed_u=False, glow=None):
        self.parts.append(dict(P=P, paint=paint, share=share, bump=bump, closed=closed_u, glow=glow))

    # --- shapes -----------------------------------------------------------------------------------
    def body(self, width, height, centre, paint, nu=72, nv=130, power=2.0, bump=None, bend=None, glow=None, share=1.0):
        s = np.linspace(0, 1, nv) ** 1.0
        s = 0.5 - 0.5 * np.cos(np.linspace(0.02, PI - 0.02, nv)) if share >= 1 else s
        ang = np.linspace(0, 2 * PI, nu)
        w = np.maximum(curve(width, s), 1e-4); h = np.maximum(curve(height, s), 1e-4); c = curve(centre, s)
        sa, ca = np.sin(ang), np.cos(ang)
        ex = 2 / power
        X = np.sign(sa) * np.abs(sa)**ex; Z = np.sign(ca) * np.abs(ca)**ex
        P = np.stack([X[:, None] * w, np.broadcast_to(0.5 - s, (nu, nv)), Z[:, None] * h + c], -1)
        self._w, self._h, self._c = width, height, centre
        S = np.broadcast_to(s, (nu, nv)); A = np.broadcast_to(ang[:, None], (nu, nv))
        self.add(P, lambda p, u, v, S=s: paint(p, np.interp(v, np.linspace(0, 1, nv), S), u * 2 * PI), share, bump, True, glow)
        return self

    def surf(self, s, ang, sink=0.0):
        w = float(curve(self._w, np.array([s]))[0]); h = float(curve(self._h, np.array([s]))[0]); c = float(curve(self._c, np.array([s]))[0])
        return np.array([w * math.sin(ang) * (1 - sink), 0.5 - s, h * math.cos(ang) * (1 - sink) + c])

    def foil(self, roots, dirs, height, sweep, paint, thick=0.012, na=26, nb=14, share=0.12, mirror=False, curl=0.0):
        """A fin or flipper. roots: function a->xyz, dirs: outward direction, height(a), sweep(a) backwards."""
        a = np.linspace(0, 1, na); b = np.linspace(0, 1, nb)
        R = np.array([roots(t) for t in a]); D = np.array([dirs(t) for t in a]) if callable(dirs) else np.tile(np.array(dirs, float), (na, 1))
        D = D / np.linalg.norm(D, axis=1, keepdims=True)
        H = curve(height, a); W = curve(sweep, a)
        along = np.gradient(R, axis=0); along /= np.linalg.norm(along, axis=1, keepdims=True) + 1e-9
        N = np.cross(along, D); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        rows = []
        for side in (1, -1):
            B = b if side == 1 else b[::-1]
            for t in B:
                th = thick * np.sqrt(np.clip(np.sin(PI * np.clip(a, 0.0, 1.0)), 0, 1)) * (1 - t)**0.8 + 0.0006
                q = R + D * (H * t)[:, None] + np.array([0, -1.0, 0]) * (W * t**1.25)[:, None] + N * (side * th)[:, None] + np.array([0, 0, -1.0]) * (curl * t * t)
                rows.append(q)
        P = np.stack(rows, 0)
        f = lambda p, u, v: paint(p, v, 1 - np.abs(u * 2 - 1))
        self.add(P, f, share, None, False)
        if mirror:
            Q = P.copy(); Q[..., 0] *= -1
            self.add(Q[::-1], f, share, None, False)
        return self

    def fin(self, s0, s1, ang, height, sweep, paint, out=None, thick=0.01, mirror=False, share=0.12, curl=0.0, sink=0.12):
        out = ang if out is None else out
        d = np.array([math.sin(out), 0, math.cos(out)])
        return self.foil(lambda a: self.surf(s0 + (s1 - s0) * a, ang, sink), d, height, sweep, paint, thick, share=share, mirror=mirror, curl=curl)

    def tail(self, s, span, length, paint, flat=False, thick=0.01, share=0.14, notch=True):
        """Tail fin. length: table over a (0 top/left to 1 bottom/right) of how far it reaches back."""
        base = self.surf(s, 0, 1.0); hh = float(curve(self._h, np.array([s]))[0]); ww = float(curve(self._w, np.array([s]))[0])
        na, nb = 41, 14
        a = np.linspace(0, 1, na); L = curve(length, a); y = (a * 2 - 1) * span
        rootr = (ww if flat else hh)
        rows = []
        for side in (1, -1):
            for t in (np.linspace(0, 1, nb) if side == 1 else np.linspace(1, 0, nb)):
                spread = (a * 2 - 1) * rootr * (1 - t) + y * t**0.85
                back = L * t
                th = side * (thick * (1 - t)**0.7 * np.sqrt(np.clip(np.sin(PI * a), 0, 1)) + 0.0005)
                q = np.stack([spread, base[1] - back + 0.01, np.full(na, base[2]) + th], -1) if flat else np.stack([th, base[1] - back + 0.01, base[2] - spread], -1)
                rows.append(q)
        self.add(np.stack(rows, 0), lambda p, u, v: paint(p, v, 1 - np.abs(u * 2 - 1)), share)
        return self

    def tube(self, path, r, paint, nu=12, nv=40, share=0.05, flat=1.0, glow=None):
        """A tapered tube along a list of points: arms, tentacles, legs, antennae, spines."""
        path = np.array(path, float); k = np.linspace(0, 1, len(path)); t = np.linspace(0, 1, nv)
        C = np.stack([curve(list(zip(k, path[:, i])), t) for i in range(3)], -1)
        R = curve(r, t) if isinstance(r, list) else np.linspace(r, r * 0.15, nv)
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        ref = np.array([0, 0, 1.0]); n1 = np.cross(T, ref); bad = np.linalg.norm(n1, axis=1) < 0.05
        n1[bad] = np.cross(T[bad], np.array([1.0, 0, 0])); n1 /= np.linalg.norm(n1, axis=1, keepdims=True) + 1e-9
        n2 = np.cross(n1, T)
        ang = np.linspace(0, 2 * PI, nu)
        P = C[None] + np.cos(ang)[:, None, None] * n1[None] * R[None, :, None] + np.sin(ang)[:, None, None] * n2[None] * (R * flat)[None, :, None]
        self.add(P, lambda p, u, v: paint(p, v, u), share, None, True, glow)
        return self

    def ball(self, c, r, paint, nu=20, nv=14, share=0.04, glow=None, cut=None):
        r = np.array(r if hasattr(r, '__len__') else [r] * 3, float)
        a = np.linspace(0, 2 * PI, nu); b = np.linspace(0.001, PI * (cut or 0.9997), nv)
        P = np.stack([np.sin(b)[None] * np.cos(a)[:, None], np.sin(b)[None] * np.sin(a)[:, None], np.broadcast_to(np.cos(b), (nu, nv))], -1) * r + np.array(c, float)
        self.add(P, lambda p, u, v: paint(p, v, u), share, None, True, glow)
        return self

    def eyes(self, s, ang, r, iris='#c9a227', sink=0.05, white=False):
        c = self.surf(s, ang, sink); ic = hexc(iris)
        def paint(p, v, u):
            # The pupil faces outwards.
            q = np.abs(p[..., 0]) - np.abs(c[0])
            k = q / r
            col = mix(np.broadcast_to(ic, p.shape), np.array([0.01, 0.01, 0.015]), sstep(0.62, 0.7, k))
            return mix(np.broadcast_to(np.array([0.8, 0.8, 0.78]) if white else np.array([0.02, 0.02, 0.02]), p.shape), col, sstep(0.05, 0.15, k))
        for sgn in (1, -1):
            q = c.copy(); q[0] *= sgn
            self.ball(q, r, paint, share=0.03)
        return self

    # --- output -----------------------------------------------------------------------------------
    def build(self, name, bump_kind='skin', bump_scale=60.0, bump_strength=1.0, rough=0.5, metres=None):
        # Pack rectangles: the largest part takes the left of the texture, the rest are shelved on the right.
        order = sorted(range(len(self.parts)), key=lambda i: -self.parts[i]['share'])
        rect = {}
        main = order[0]
        single = len(order) == 1
        rect[main] = (0, 0, 1 if single else 0.68, 1)
        rest = order[1:]
        if rest:
            cols = max(1, int(math.ceil(math.sqrt(len(rest) / 3.0)))); rows = int(math.ceil(len(rest) / cols))
            for k, i in enumerate(rest):
                rect[i] = (0.68 + 0.32 * (k % cols) / cols, (k // cols) / rows, 0.32 / cols, 1 / rows)
        col = np.zeros((TEX, TEX, 3), np.float32); hgt = np.zeros((TEX, TEX), np.float32); glw = np.zeros((TEX, TEX, 3), np.float32)
        verts, faces, uvs = [], [], []
        off = 0; any_glow = False
        for i, part in enumerate(self.parts):
            P = part['P']; nu, nv = P.shape[:2]; x0, y0, w, h = rect[i]
            pad = 10 / TEX  # wide enough that no part takes colour from its neighbour, even on the smaller textures
            px0, px1 = int((x0) * TEX), int(round((x0 + w) * TEX)); py0, py1 = int(y0 * TEX), int(round((y0 + h) * TEX))
            U = np.clip((np.arange(px0, px1) / TEX + 0.5 / TEX - x0 - pad) / (w - 2 * pad), 0, 1); V = np.clip((np.arange(py0, py1) / TEX + 0.5 / TEX - y0 - pad) / (h - 2 * pad), 0, 1)
            fu = U * (nu - 1); iu = np.minimum(fu.astype(int), nu - 2); fu = (fu - iu)[None, :, None]
            fv = V * (nv - 1); iv = np.minimum(fv.astype(int), nv - 2); fv = (fv - iv)[:, None, None]
            g = lambda a, b: P[a][:, b].transpose(1, 0, 2)
            pos = (g(iu, iv) * (1 - fu) + g(iu + 1, iv) * fu) * (1 - fv) + (g(iu, iv + 1) * (1 - fu) + g(iu + 1, iv + 1) * fu) * fv
            UU, VV = np.meshgrid(U, V)
            c = np.clip(part['paint'](pos, UU, VV), 0, 1)
            col[py0:py1, px0:px1] = c[..., :3]
            if part['glow'] is not None:
                glw[py0:py1, px0:px1] = np.clip(part['glow'](pos, UU, VV), 0, 1); any_glow = True
            size = np.ptp(self.parts[main]['P'], axis=(0, 1)).max()
            q = pos / size
            if part['bump']:
                hh = part['bump'](pos, UU, VV)
            elif bump_kind == 'scales':
                a = VV * bump_scale * 2.2; b = UU * bump_scale
                b = b + 0.5 * (np.floor(a) % 2); fa, fb = a % 1, b % 1 - 0.5
                hh = np.sqrt(np.clip(1 - (fa**2 * 0.8 + (fb * 1.7)**2), 0, 1)) * 0.6 + noise(q, 160) * 0.2
            elif bump_kind == 'shell':
                hh = np.minimum(cells(q, bump_scale / 6), 0.6) + fbm(q, bump_scale) * 0.5
            elif bump_kind == 'fur':
                hh = noise(q * np.array([1, 0.08, 1]), bump_scale * 6) * 0.6 + fbm(q, 14) * 0.3
            elif bump_kind == 'pelt':  # short, sleek hair that lies towards the tail
                hh = noise(q * np.array([1, 0.16, 1]), 330) * 0.35 + fbm(q, 30, 3, 3) * 0.3
            elif bump_kind == 'feathers':  # small, stiff feathers that overlap like tiles
                a = VV * bump_scale * 1.5; b = UU * bump_scale + 0.5 * (np.floor(a) % 2)
                hh = np.sqrt(np.clip(1 - ((a % 1)**2 * 0.8 + ((b % 1 - 0.5) * 1.7)**2), 0, 1)) * 0.3 + noise(q * np.array([1, 0.3, 1]), 260) * 0.3
            elif bump_kind == 'crust':
                hh = fbm(q, bump_scale, 3, 4) * 0.9 + (1 - np.minimum(cells(q, 34), 0.7)) * 0.35
            elif bump_kind == 'warts':
                hh = 1 - np.minimum(cells(q, bump_scale / 2.5), 0.7) + fbm(q, bump_scale) * 0.3
            else:
                hh = fbm(q, bump_scale, 3, 4) * 0.7 + fbm(q, 9, 5, 3) * 0.5
            hgt[py0:py1, px0:px1] = hh * (1.0 if i == main or part['bump'] else 0.6)
            uu = x0 + pad + np.linspace(0, 1, nu) * (w - 2 * pad); vv = y0 + pad + np.linspace(0, 1, nv) * (h - 2 * pad)
            for a in range(nu):
                for b in range(nv):
                    verts.append(P[a, b]); uvs.append((uu[a], vv[b]))
            for a in range(nu - 1):
                for b in range(nv - 1):
                    k = off + a * nv + b
                    faces.append((k, k + 1, k + nv + 1, k + nv))
            off += nu * nv
        return finish(name, np.array(verts), faces, np.array(uvs), col, normal_map(hgt, bump_strength), glw if any_glow else None, rough)


def normal_map(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength * 3.0; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength * 3.0
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def image(name, arr, srgb=True):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    im.pixels.foreach_set(np.concatenate([arr, np.ones((h, w, 1), arr.dtype)], -1).astype(np.float32).ravel())
    im.pack()
    return im


def material(name, col, nrm=None, glow=None, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = col; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if nrm:
        t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = nrm; nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if glow:
        t3 = nt.nodes.new('ShaderNodeTexImage'); t3.image = glow; nt.links.new(t3.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1
    return m


def finish(name, verts, faces, uvs, col, nrm, glow, rough):
    me = bpy.data.meshes.new(name); me.from_pydata(verts.tolist(), [], faces)
    uv = me.uv_layers.new(name='UVMap'); li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); uv.data.foreach_set('uv', uvs[li].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material(name, image(name + '_c', col), image(name + '_n', nrm, False), image(name + '_g', glow) if glow is not None else None, rough))
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    for p in me.polygons: p.use_smooth = True
    return ob


def unit(ob, axis='y', at=None):
    """Centres the model and scales its length, height or width to 1. The game multiplies by the true size.
    axis: a number is the length in the model that becomes 1.
    at: the middle and scale of another version of the same model, which this one then shares."""
    n = len(ob.data.vertices); co = np.zeros(n * 3, np.float32); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lo, hi = co.min(0), co.max(0)
    if at: lo = hi = at[0]
    size = 1 / at[1] if at else axis if isinstance(axis, float) else (hi - lo)[{'x': 0, 'y': 1, 'z': 2, 'max': int(np.argmax(hi - lo))}[axis]]; co = (co - (lo + hi) / 2) / size; ob.data.vertices.foreach_set('co', co.ravel()); ob.data.update()
    return (lo + hi) / 2, 1 / size


def export(ob, path):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_image_format='AUTO', export_attributes=True, export_extras='joints' in ob)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def places(ob, size, also=None):
    """The point of the model, and the way it faces, at every pixel of its texture."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'; mats = list(ob.data.materials); which = np.zeros(len(ob.data.polygons), np.int32); ob.data.polygons.foreach_get('material_index', which); out = []
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    for kind in ('Position', 'Normal') + ((also,) if also else ()):
        im = bpy.data.images.new('at' + kind, size, size, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 0, 0, 0)
        m = bpy.data.materials.new('at'); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.nodes.active = t
        g = nt.nodes.new('ShaderNodeAttribute' if kind == also else 'ShaderNodeNewGeometry'); add = nt.nodes.new('ShaderNodeVectorMath'); add.inputs[1].default_value = (4, 4, 4)
        if kind == also: g.attribute_name = also
        nt.links.new(g.outputs['Vector' if kind == also else kind], add.inputs[0])  # emission cannot be negative
        em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(add.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0]); ob.data.materials.clear(); ob.data.materials.append(m)
        ob.data.polygons.foreach_set('material_index', np.zeros_like(which)); bpy.ops.object.bake(type='EMIT', margin=12, use_clear=True); px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); out.append(px.reshape(-1, 4)[:, :3] - 4); bpy.data.images.remove(im)
    ob.data.materials.clear()
    for m in mats: ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index', which); return out


def flatten(ob, blades=False, apart=(), layer=None):
    """Lays out the texture in a few large pieces, each seen straight on. The usual unwrap breaks a scanned skin into thousands.
    apart: parts that get pieces of their own, such as a fin that lies flat over the side of a fish.
    layer: gives each place a number, and places with different numbers never share a piece, such as a flat coral and the rock below it."""
    me = ob.data; nf = len(me.polygons); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); n = np.zeros(nf * 3, np.float32); me.polygons.foreach_get('normal', n); n = n.reshape(-1, 3); area = np.zeros(nf, np.float32); me.polygons.foreach_get('area', area)
    owner = {}; pairs = []
    for p in me.polygons:
        for e in p.edge_keys:
            if e in owner: pairs.append((owner[e], p.index))
            else: owner[e] = p.index
    pairs = np.array(pairs); smooth = n * area[:, None]
    for _ in range(12 if nf > 15000 else 6 if nf > 3000 else 1):  # the lighter it is, the larger its triangles
        nxt = smooth.copy(); np.add.at(nxt, pairs[:, 0], smooth[pairs[:, 1]]); np.add.at(nxt, pairs[:, 1], smooth[pairs[:, 0]]); smooth = nxt / np.maximum(np.linalg.norm(nxt, axis=1, keepdims=True), 1e-9) * area[:, None]
    ways = np.array([(0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)], float); unit = smooth / np.maximum(np.linalg.norm(smooth, axis=1, keepdims=True), 1e-9); side = np.argmax(unit @ ways.T + np.array([.12, .12, 0, 0, 0, 0]), 1)
    wrong = (n * ways[side]).sum(1) < .05; side[wrong] = np.argmax(n[wrong] @ ways.T, 1)  # the top and the bottom of a thin wing must not share a place
    near = [[] for _ in range(nf)]
    if apart:
        own = np.empty(len(me.vertices) * 3, np.float32); me.attributes['own'].data.foreach_get('vector', own); own = own[::3]; kind = np.array([next((a for a in apart if all(abs(own[v] - a) < .02 for v in p.vertices)), 0) for p in me.polygons]); pairs = pairs[kind[pairs[:, 0]] == kind[pairs[:, 1]]]
    if layer: kind = layer(np.array([co[list(p.vertices)].mean(0) for p in me.polygons])); pairs = pairs[kind[pairs[:, 0]] == kind[pairs[:, 1]]]
    for x, y in pairs: near[x].append(y); near[y].append(x)

    def pieces():
        tag = np.full(nf, -1); groups = []
        for i in range(nf):
            if tag[i] >= 0: continue
            tag[i] = len(groups); todo = [i]; group = []
            while todo:
                j = todo.pop(); group.append(j)
                for k in near[j]:
                    if tag[k] < 0 and side[k] == side[i]: tag[k] = tag[i]; todo.append(k)
            groups.append(group)
        return tag, groups
    for _ in range(4):  # small pieces join the piece beside them
        for group in pieces()[1]:
            if len(group) < (24 if nf > 3000 else 4):
                beside = [side[k] for j in group for k in near[j] if side[k] != side[j]]
                for w in np.argsort(-np.bincount(beside, minlength=6)) if beside else ():
                    if w in beside and (n[group] @ ways[w]).min() > .05: side[group] = w; break
    tag, groups = pieces(); uv = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name='UVMap'); me.uv_layers.active = uv
    loop = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', loop); total = np.zeros(nf, np.int32); me.polygons.foreach_get('loop_total', total); face = np.repeat(np.arange(nf), total); q = co[loop]; way = side[face]
    out = np.where((way < 2)[:, None], q[:, [0, 1]], np.where((way < 4)[:, None], q[:, [1, 2]], q[:, [0, 2]])) + np.stack([tag[face] * 3.0, 0 * face], 1)
    if blades:  # a separate fin or spine is laid out flat along its own length, one piece for each side
        lab = np.arange(len(co)); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
        while True:
            m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
            if (new == lab).all(): break
            lab = new
        big = np.bincount(lab).argmax(); mine = lab[loop]; shift = (tag.max() + 2) * 3.
        for i, c in enumerate(u for u in np.unique(lab) if u != big):
            v = co[lab == c]; mid = v.mean(0); w, ax = np.linalg.eigh(np.cov((v - mid).T))
            if len(v) < 8 or w[0] > .7 * w[1]: continue
            on = mine == c; up = (n[face[on]] @ ax[:, 0]) > 0; out[on] = (q[on] - mid) @ ax[:, [2, 1]] + np.stack([shift + i * 6 + up * 3., 0 * up], 1)
    uv.data.foreach_set('uv', out.astype(np.float32).ravel()); bpy.context.view_layer.objects.active = ob; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.004, rotate=True); bpy.ops.object.mode_set(mode='OBJECT'); print('PIECES', len(groups))


joints = None  # The skeleton of the last animal that has one. See body.py.
lower = []  # The versions of the last grown coral or animal for further away.


class Grown:
    """A coral that grows in branches. All its branches are fused into one skin, so that no joint shows a gap."""

    def __init__(self):
        self.a, self.b, self.ra, self.rb, self.tips = [], [], [], [], []

    def rod(self, a, b, ra, rb, tip=False):
        self.a.append(a); self.b.append(b); self.ra.append(ra); self.rb.append(rb)
        if tip: self.tips.append(b)
        return self

    def build(self, name, paint, voxel, faces=16000, bump=(90, 1.0), rough=.8, size=1024, soft=2, relief=None, less=((2600, 512), (1000, 256))):
        """relief: the fine shape of the skin, from the points of the texture. less: the faces and texture of the versions for further away."""
        import bmesh
        bm = bmesh.new()
        for a, b, ra, rb in zip(self.a, self.b, self.ra, self.rb):
            a, b = Vector(a), Vector(b); d = b - a; turn = d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); turn.translation = (a + b) / 2
            bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=ra, radius2=rb, depth=max(d.length, 1e-5), matrix=turn)
            for c, r in ((a, ra), (b, rb)):
                bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        r = ob.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; bpy.ops.object.modifier_apply(modifier='r')
        s = ob.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = soft; bpy.ops.object.modifier_apply(modifier='s')
        whole = ob.data.copy(); lower.clear()
        def skin(ob, faces, size):
            n = sum(len(p.vertices) - 2 for p in ob.data.polygons); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
            if n > faces: d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = faces / n; bpy.ops.object.modifier_apply(modifier='d')
            for p in ob.data.polygons: p.use_smooth = True
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
            ob.data.materials.clear(); ob.data.materials.append(bpy.data.materials.new('blank')); p, nrm = places(ob, size); near = np.full(len(p), 9.0, np.float32)
            for t in np.array(self.tips, np.float32).reshape(-1, 3): near = np.minimum(near, ((p - t)**2).sum(-1))
            c = np.clip(paint(p, nrm, np.sqrt(near)), 0, 1).reshape(size, size, 3)
            h = (relief(p, nrm) if relief else 1 - np.minimum(cells(p, bump[0]), .7) + fbm(p, bump[0] * 1.7) * .3).reshape(size, size); ob.data.materials.clear()
            ob.data.materials.append(material(name, image(name + '_c', c.astype(np.float32)), image(name + '_n', normal_map(h, bump[1]).astype(np.float32), False), None, rough)); return ob
        # The usual simplifier stops at the edges of the texture, and a branching skin is full of them. So each
        # version for a distance is cut down here, and gets a texture of its own.
        for share, small in less:
            o = bpy.data.objects.new(name, whole.copy()); bpy.context.scene.collection.objects.link(o); lower.append(skin(o, share, small))
        return skin(ob, faces, size)


# --- painters --------------------------------------------------------------------------------------
def skin(top, belly, line=0.15, soft=0.35, mottle=0.12, spots=None, bands=None, stripes=None, face=None, patches=None, countershade=True):
    """Body colours. line: where top turns to belly (cos of the angle)."""
    T, B = hexc(top), hexc(belly)
    def f(p, s, a):
        n = fbm(p, 7, 1)
        k = sstep(line - soft, line + soft, np.cos(a) + (n - 0.5) * 0.35)
        c = mix(np.broadcast_to(B, p.shape), T, k)
        c = c * (1 - mottle * 0.5 + mottle * 2 * (fbm(p, 26, 2)[..., None] - 0.25))
        if bands:
            colour, centres, wid = bands[:3]; edge = bands[3] if len(bands) > 3 else None
            for ctr in centres:
                d = np.abs(s + 0.012 * np.cos(a * 2) - ctr)
                if edge: c = mix(c, hexc(edge), 1 - sstep(wid * 1.1, wid * 1.35, d))
                c = mix(c, hexc(colour), 1 - sstep(wid * 0.8, wid, d))
        if stripes:
            colour, count, w, lo, hi = stripes
            g = np.abs(((np.cos(a) * 0.5 + 0.5) * count) % 1 - 0.5) * 2
            m = (1 - sstep(w * 0.7, w, g)) * sstep(lo - 0.02, lo + 0.02, s) * (1 - sstep(hi - 0.03, hi, s))
            c = mix(c, hexc(colour), m)
        if spots:
            colour, scale, size, where = spots
            d = cells(p, scale, 11); m = 1 - sstep(size * 0.75, size, d)
            if where == 'top': m = m * k
            c = mix(c, hexc(colour), m)
        if patches:
            for colour, s0, s1, a0, a1 in patches:  # angle from the top, both sides
                aa = np.minimum(a, 2 * PI - a) + (n - 0.5) * 0.25; ss = s + (n - 0.5) * 0.02
                m = sstep(s0 - 0.012, s0 + 0.012, ss) * (1 - sstep(s1 - 0.012, s1 + 0.012, ss)) * sstep(a0 - 0.06, a0 + 0.06, aa) * (1 - sstep(a1 - 0.06, a1 + 0.06, aa))
                c = mix(c, hexc(colour), m)
        if face: c = mix(c, hexc(face[0]), 1 - sstep(face[1] - 0.02, face[1] + 0.02, s))
        return c
    return f


def fin_paint(base, tip=None, rays=26, dark=0.25, at=0.7):
    B = hexc(base); T = hexc(tip) if tip else B
    def f(p, a, b):
        c = mix(np.broadcast_to(B, p.shape), T, sstep(at, min(1, at + 0.22), b))
        r = np.abs(np.sin(a * rays * PI)) ** 0.35 if rays else 1
        return c * (1 - dark + dark * np.asarray(r)[..., None] if rays else 1) * (0.88 + 0.24 * fbm(p, 30)[..., None])
    return f


def plain(c, d=None, scale=20, amount=0.6):
    C = hexc(c); D = hexc(d) if d else C * 0.7
    return lambda p, a, b: mix(np.broadcast_to(C, p.shape), D, sstep(0.4, 0.75, fbm(p, scale, 4)) * amount)


def dots(colour, scale, size):
    C = hexc(colour)
    return lambda p, a, b: C * (1 - sstep(size * 0.4, size, cells(p, scale, 21)))[..., None]

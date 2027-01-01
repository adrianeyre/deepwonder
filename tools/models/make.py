"""blender -b --factory-startup -P tools/models/make.py -- <cache dir> [name ...]

Turns downloaded scans into the game's axes and size, and builds the other animals from profiles.
"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, species, scenery, sculpted
LIFE = {}
for f in sorted(os.listdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'life'))):  # one file for each batch of Supporting Life
    if not f.endswith('.py'): continue
    try: LIFE[f[:-3]] = __import__('importlib').import_module('life.' + f[:-3])
    except Exception as e: print('SKIP', f, repr(e)[:300])  # a mistake in one batch does not stop the others; a model that is missing still does

args = sys.argv[sys.argv.index('--') + 1:]
cache, names = args[0], args[1:]
here = os.path.dirname(os.path.abspath(__file__))
SCANS = json.load(open(os.path.join(here, 'scans.json')))
out = os.path.join(cache, 'normal'); os.makedirs(out, exist_ok=True)


def join(cfg):
    dg = bpy.context.evaluated_depsgraph_get(); keep = []
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH' and cfg.get('drop'):  # Clear parts, such as the rim of a fin, would turn into a grey crust.
            import bmesh; gone = {i for i, m in enumerate(o.data.materials) if m and m.name.split('.')[0] in cfg['drop']}; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gone], context='FACES'); bm.to_mesh(o.data); bm.free()
        if o.type != 'MESH' or o.name.startswith('Icosphere') or len(o.data.polygons) <= cfg.get('min', 12): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); at = me.attributes.new('part', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.full(len(me.vertices), float(len(me.polygons)), np.float32))
        n = bpy.data.objects.new('part', me); keep.append(n)
    for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
    for o in keep: bpy.context.scene.collection.objects.link(o); o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    if len(keep) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=max(ob.dimensions) * 1e-6); bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def orient(ob, cfg):
    """head: the axis the head points along; it becomes +Y. stand: the model stands upright and should lie flat, belly down."""
    if 'spin' in cfg: ob.data.transform(Matrix.Rotation(math.radians(cfg['spin']), 4, 'Z'))
    turn = {'+Y': 0, '-Y': 180, '+X': 90, '-X': -90}[cfg.get('head', '+Y')]
    ob.data.transform(Matrix.Rotation(math.radians(turn), 4, 'Z'))
    if cfg.get('stand'): ob.data.transform(Matrix.Rotation(math.radians(-90), 4, 'X'))
    if cfg.get('pitch'): ob.data.transform(Matrix.Rotation(math.radians(cfg['pitch']), 4, 'X'))


def unbend(ob, end, share, stretch=1.0):
    """Straightens the head end or the tail end of an animal that was modelled in a bent pose.

    share: how much of the way from that end to the far end is straightened. stretch: how much longer that part becomes.
    Every vertex keeps its place around the middle line, so the skin does not fold.
    """
    import heapq
    from mathutils.kdtree import KDTree
    me = ob.data; co = coords(me).astype(float); n = len(co); near = [[] for _ in range(n)]
    for e in me.edges:
        a, b = e.vertices; d = float(np.linalg.norm(co[a] - co[b])); near[a].append((b, d)); near[b].append((a, d))

    def walk(start):
        far = np.full(n, np.inf); far[start] = 0; heap = [(0.0, start)]
        while heap:
            d, i = heapq.heappop(heap)
            if d > far[i]: continue
            for j, w in near[i]:
                if d + w < far[j]: far[j] = d + w; heapq.heappush(heap, (d + w, j))
        return far
    side = 1 if end == 'head' else -1
    middle = walk(int(np.argmin(np.abs(co[:, 1]) + np.abs(co[:, 0] - np.median(co[:, 0])))))
    tip = int(np.argmax(np.where(np.isfinite(middle) & (co[:, 1] * side > .15), middle, -1)))
    g = walk(tip); whole = np.isfinite(g); tree = KDTree(int(whole.sum()))
    for i in np.flatnonzero(whole): tree.insert(co[i], int(i))
    tree.balance()
    for i in np.flatnonzero(~whole): g[i] = g[tree.find(co[i])[1]]  # eyes and teeth follow the skin beside them
    last = g[whole].max() * share; m = 36; edge = np.linspace(0, last, m + 1)
    C = np.array([co[(g >= edge[i]) & (g <= edge[i + 1])].mean(0) for i in range(m)])[::-1]  # from the body to the tip
    for _ in range(4): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
    C = np.concatenate([C, [C[-1] * 2 - C[-2]]]); step = np.linalg.norm(np.diff(C, axis=0), axis=1); at = np.concatenate([[0], np.cumsum(step)]); L = at[-1]
    q = np.linspace(0, L, 400); C = np.stack([np.interp(q, at, C[:, k]) for k in range(3)], -1)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); goal = np.array([0, side, 0.0])
    k = lib.sstep(0, .35, q / L)[:, None]; U = T[:1] * (1 - k) + goal * k; U /= np.linalg.norm(U, axis=1, keepdims=True)
    grow = 1 + (stretch - 1) * lib.sstep(0, .2, q / L); D = C[:1] + np.concatenate([[[0, 0, 0]], np.cumsum((U * grow[:, None])[:-1] * (q[1] - q[0]), 0)])

    def frames(T):
        up = np.array([0, 0, 1.0]); out = []
        for t in T: up = up - t * up.dot(t); up /= np.linalg.norm(up); out.append(np.stack([t, up, np.cross(t, up)]))
        return np.array(out)
    A, B = frames(T), frames(U); new = co.copy()
    for i in np.flatnonzero(g < last * 1.12):
        guess = np.clip(L - g[i], 0, L); lo, hi = np.searchsorted(q, [guess - .16, guess + .16]); j = lo + int(np.argmin(((C[lo:hi] - co[i])**2).sum(1)))
        new[i] = D[j] + (A[j] @ (co[i] - C[j])) @ B[j]
    me.vertices.foreach_set('co', new.astype(np.float32).ravel()); me.update()
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    if me.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()


def reduce(ob, target):
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n > target:
        m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = target / n; bpy.ops.object.modifier_apply(modifier='d')


def coords(me):
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); return co.reshape(-1, 3)


PAINT = {
    'turtle': lambda p, hi: turtle(p, '#6b5a34', '#3b2f1a', '#e8dfb8'),
    'greenturtle': lambda p, n: greenturtle(p, n),
    'archelon': lambda p, hi: leather(p),
    'spermwhale': lambda p, hi: whale(p),
    'squid': lambda p, hi: hexmix('#b5402f', '#e6b9a4', lib.fbm(p, 30)) ,
    'anglerfish': lambda p, hi: hexmix('#3a2a22', '#1c1512', lib.fbm(p, 14)),
    'adelie': None,
}


def whale(p):
    """Dark grey-brown skin. Behind the head it is wrinkled, like a prune, in broken folds that run along the body."""
    c = hexmix('#45474a', '#5a5b5b', lib.fbm(p, 7)); fold = lib.fbm(p * np.array([1, .16, 1]), 62, 4); back = 1 - lib.sstep(.12, .2, p[:, 1])
    c = c * (1 - .3 * lib.sstep(.5, .66, fold) * back + .12 * lib.sstep(.5, .36, fold) * back)[:, None]
    jaw = lib.sstep(.2, .26, p[:, 1]) * (1 - lib.sstep(-.055, -.035, p[:, 2])) * (1 - lib.sstep(.03, .06, np.abs(p[:, 0]))); return c + (lib.hexc('#c9c8c2') - c) * (jaw * .6)[:, None]


def smallest(ob):
    """Marks the vertices that came from the mesh with the fewest faces: the eyes, on a model that has them."""
    v = np.zeros(len(ob.data.vertices), np.float32); ob.data.attributes['part'].data.foreach_get('value', v); return v < v.min() + 1


def hexmix(a, b, t):
    t = lib.sstep(.3, .7, t)[:, None]; return lib.hexc(a) * (1 - t) + lib.hexc(b) * t


def turtle(p, shell, dark, belly):
    # Plates on the shell and scales on the head and flippers, with pale edges.
    c = lib.cells(p, 15, 3); s = lib.cells(p, 46, 9); up = lib.sstep(-.02, .02, p[:, 2]); core = 1 - lib.sstep(.2, .3, np.hypot(p[:, 0], p[:, 1] * .8))
    a = hexmix(shell, dark, lib.fbm(p, 16)); plates = a * (1.25 - .5 * lib.sstep(.25, .6, c))[:, None]
    scales = lib.hexc(belly) * .8 + (lib.hexc(dark) - lib.hexc(belly) * .8) * (1 - lib.sstep(.45, .7, s))[:, None]
    top = scales + (plates - scales) * core[:, None]; return lib.hexc(belly) + (top - lib.hexc(belly)) * up[:, None]


def borders(p, scale, seed):
    """How far each point is from the edge between two scales: 0 on the edge."""
    q = p * scale + 100; i = np.floor(q).astype(np.int64); a = np.full(len(p), 9.0); b = a.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + np.array([dx, dy, dz]); o = np.stack([lib._hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(3)], -1)
                d = np.sqrt((((c + o) - q)**2).sum(-1)); b = np.where(d < a, a, np.minimum(b, d)); a = np.minimum(a, d)
    return b - a


# The large plates of a turtle's shell: five down the middle, and four on each side. Halves of the width and length.
SCUTES = [(0, .74), (0, .4), (0, .04), (0, -.32), (0, -.66)] + [(sg * x, y) for sg in (1, -1) for x, y in ((.5, .56), (.6, .18), (.58, -.2), (.42, -.56))]


def greenturtle(p, n):
    """A green turtle: an olive and brown shell with rays on each plate, brown scales with cream edges on the skin, and a pale underside."""
    skin = hexmix('#4a4029', '#2f2a1d', lib.fbm(p, 12)); cream = lib.hexc('#cdbf92'); gap = 1 - lib.sstep(.03, .13, borders(p, 28, 9))
    top = skin + (cream - skin) * (gap * .85)[:, None]
    # The shell is an oval on the back. Its plates are the areas nearest to each of these middles.
    x, y = p[:, 0] / .3, (p[:, 1] + .06) / .37; r = np.hypot(x, y); d = np.stack([np.hypot((x - a) * 1.05, y - b) for a, b in SCUTES], 1); k = np.argmin(d, 1); two = np.sort(d, 1); line = 1 - lib.sstep(.02, .06, two[:, 1] - two[:, 0])
    C = np.array(SCUTES)[k]; turn = np.arctan2(y - C[:, 1] + .12, x - C[:, 0]); ray = lib.fbm(np.stack([np.cos(turn) * 2, np.sin(turn) * 2, two[:, 0] * 1.6 + k], -1), 2, 4) * .75 + lib.fbm(p, 24, 6) * .25
    shell = hexmix('#6e5a2c', '#2f2614', ray); shell = shell + (lib.hexc('#a88a45') - shell) * (lib.sstep(.58, .78, ray) * .7)[:, None]
    shell = shell * (.82 + .36 * lib.fbm(p, 40))[:, None]; shell = shell + (lib.hexc('#1d180e') - shell) * (line * .75)[:, None]
    shell = shell + (lib.hexc('#5f6a3a') - shell) * (lib.sstep(.5, .75, lib.fbm(p, 5, 11)) * .3)[:, None]  # a film of algae
    core = 1 - lib.sstep(.97, 1.03, r); top = top + (shell - top) * core[:, None]
    under = hexmix('#efe6c4', '#dccf9f', lib.fbm(p, 9)) * (1 - .08 * (1 - lib.sstep(.03, .12, borders(p, 14, 5))))[:, None]
    up = lib.sstep(-.25, .15, n[:, 2] + (lib.fbm(p, 20) - .5) * .3); up = np.maximum(up, core * lib.sstep(-.006, .012, p[:, 2])); return under + (top - under) * up[:, None]


def leather(p):
    """Tough skin over the back, with low ridges from front to back instead of plates."""
    skin = hexmix('#4d4a40', '#35342e', lib.fbm(p, 9)) * (.86 + .28 * lib.fbm(p, 60))[:, None]; core = 1 - lib.sstep(.2, .3, np.hypot(p[:, 0], p[:, 1] * .8))
    ridge = np.exp(-((np.abs(np.mod(p[:, 0] + .035, .07) - .035)) / .006)**2) * core * lib.sstep(0, .04, p[:, 2]); skin = skin * (1 + .35 * ridge)[:, None]
    under = (1 - lib.sstep(-.07, -.02, p[:, 2])) * core; pale = hexmix('#a39d86', '#8c8671', lib.fbm(p, 12)); return skin + (pale - skin) * under[:, None]


def darken(node, power):
    """Deepens the colours of a texture. Its pale parts stay paler than the rest."""
    while node.type != 'TEX_IMAGE': node = next(l.from_node for i in node.inputs for l in i.links if l.from_node.type in ('TEX_IMAGE', 'MIX', 'MIX_RGB', 'GROUP', 'GAMMA'))
    im = node.image; px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4); grey = px[:, :3].mean(1, keepdims=True)
    px[:, :3] = (grey + (px[:, :3] - grey) * .55)**power * .62; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()


def dye(node, colour):
    """Gives a texture the colour of the living animal, for a scan of one whose colour has faded. Light and dark stay as they are."""
    while node.type != 'TEX_IMAGE': node = next(l.from_node for i in node.inputs for l in i.links if l.from_node.type in ('TEX_IMAGE', 'MIX', 'MIX_RGB', 'GROUP', 'GAMMA'))
    im = node.image; px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4); grey = px[:, :3].mean(1, keepdims=True); C = lib.hexc(colour)
    px[:, :3] = np.clip(np.minimum(grey / max(1e-3, float(np.percentile(grey, 90))), 1.04)**1.5 * C + (px[:, :3] - grey) * .25, 0, 1); im.pixels.foreach_set(px.ravel()); im.update(); im.pack()


def textures(ob):
    """The colour pictures of a model that came with its own."""
    seen = []
    for m in ob.data.materials:
        b = m and m.node_tree and m.node_tree.nodes.get('Principled BSDF')
        for node in (m.node_tree.nodes if b else []):
            if node.type == 'TEX_IMAGE' and node.image and node.image.colorspace_settings.name == 'sRGB' and node.image not in seen: seen.append(node.image)
    return seen


def recolour(ob, kind):
    for im in textures(ob):
        px = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4); c = px[:, :3]; hi, lo = c.max(1, keepdims=True), c.min(1, keepdims=True); grey = c.mean(1, keepdims=True); full = (hi - lo) / (hi + 1e-6)
        if kind == 'black':  # A black deep-sea fish. Its teeth and the light on its lure keep their colours.
            keep = np.maximum(lib.sstep(.5, .65, lo), lib.sstep(.6, .75, c[:, 1:2]) * lib.sstep(.4, .6, full)); new = (grey + (c - grey) * .14) * .42 * np.array([1.06, .97, .92])
        else:  # Krill: clear, pinkish skin with red dots.
            keep = 1 - lib.sstep(.08, .2, hi); red = lib.sstep(.12, .4, full); new = c * (1 - red) * np.array([.88, .78, .74]) + red * (c * .55 + grey * .45) * np.array([.84, .56, .5])
        px[:, :3] = new * (1 - keep) + c * keep; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()


def bake(ob, name, high, paint, rough, flat=False, eye=None, cage=.012):
    """Unwraps a model with no texture, then bakes its fine shape and painted colour into 2K textures."""
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    if flat: lib.flatten(ob)
    else: bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
    size = 2048; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
    p = coords(high.data); rgb = np.clip(paint(p, high), 0, 1) if not flat else p * 0; rgb = np.where(rgb < .04045, rgb / 12.92, ((rgb + .055) / 1.055)**2.4)  # paint colours are sRGB
    col = np.concatenate([rgb, np.ones((len(p), 1))], 1).astype(np.float32)
    at = high.data.color_attributes.new('paint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', col.ravel())
    hm = bpy.data.materials.new('h'); hm.use_nodes = True; nt = hm.node_tree; vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'paint'; em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(vc.outputs[0], em.inputs[0]); b0 = nt.nodes['Principled BSDF']; mo = nt.nodes['Material Output']
    high.data.materials.clear(); high.data.materials.append(hm)
    ims = {}
    for kind in ('c', 'n'):
        im = bpy.data.images.new(f'{name}_{kind}', size, size, float_buffer=False); im.colorspace_settings.name = 'sRGB' if kind == 'c' else 'Non-Color'; ims[kind] = im
        m = bpy.data.materials.new('bk'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t; ob.data.materials.clear(); ob.data.materials.append(m)
        nt.links.new((em if kind == 'c' else b0).outputs[0], mo.inputs[0])
        bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type='EMIT' if kind == 'c' else 'NORMAL', use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 4, margin=8); im.pack()
    if flat:  # painted pixel by pixel, so that it is as sharp as the texture
        at, face = lib.places(ob, size); rgb = np.clip(paint(at, face), 0, 1); rgb = eyes(rgb, at, eye) if eye else rgb; rgb = np.concatenate([rgb, np.ones((len(at), 1))], 1); ims['c'].pixels.foreach_set(rgb.astype(np.float32).ravel()); ims['c'].update(); ims['c'].pack()
    ob.data.materials.clear(); ob.data.materials.append(lib.material(name, ims['c'], ims['n'], None, rough))


def eyes(rgb, at, eye):
    """A coloured eye round a black pupil, with a dark rim. eye: where it is from the side, its size and its colour."""
    y, z, r, iris = eye; d = np.hypot(at[:, 1] - y, at[:, 2] - z) / r
    for colour, out in (('#1a1d1c', 1.35), (iris, 1.0), ('#07090a', .58)): rgb = rgb + (lib.hexc(colour) - rgb) * (1 - lib.sstep(out * .88, out, d))[:, None]
    return rgb


def mantle(ob):
    """Adds the soft, frilled tissue that shows between the shells of a living giant clam."""
    top = coords(ob.data); m = lib.Model(); n = 160; t = np.linspace(-1, 1, n); u = np.linspace(-1, 1, 24); rows = []
    bins = np.array([top[np.abs(top[:, 1] - y * .43) < .03][:, 2].max() for y in t]); bins = np.convolve(np.pad(bins, 6, 'edge'), np.ones(13) / 13, 'valid')
    for k in u: rows.append(np.stack([k * .13 * np.sqrt(np.clip(1 - t**4, 0, 1)) * (1 + .22 * np.sin(t * 17)) + .035 * np.sin(t * 17), t * .43, bins - .008 - .05 * (1 - k * k) + .018 * np.sin(t * 60 + k * 3) * abs(k)], -1))
    def paint(p, a, b):
        c = lib.mix(np.broadcast_to(lib.hexc('#1f4f6b'), p.shape), lib.hexc('#3fae9a'), lib.sstep(.35, .65, lib.fbm(p, 16))); c = lib.mix(c, lib.hexc('#7be0d6'), 1 - lib.sstep(.16, .28, lib.cells(p, 34))); return lib.mix(c, lib.hexc('#0c1c2b'), 1 - lib.sstep(.0, .08, np.abs(a - .5)))
    m.add(np.stack(rows, 0), paint, 1.0); soft = m.build('mantle', 'skin', 40, .6, rough=.25)
    bpy.ops.object.select_all(action='DESELECT'); soft.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join(); return ob


def scan(name, cfg):
    lib.reset(); bpy.ops.import_scene.gltf(filepath=os.path.join(cache, 'src', cfg['src'] + '.glb'))
    ob = join(cfg); orient(ob, cfg); lib.unit(ob, cfg.get('unit', 'y'))
    if cfg.get('keep'):  # Removes stray objects, such as colour charts and museum stands.
        x0, x1, y0, y1, z0, z1 = cfg['keep']; import bmesh; bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not (x0 <= v.co.x <= x1 and y0 <= v.co.y <= y1 and z0 <= v.co.z <= z1)], context='VERTS'); bm.to_mesh(ob.data); bm.free(); lib.unit(ob, cfg.get('unit', 'y'))
    if cfg.get('stretch'):
        s = cfg['stretch']; ob.data.transform(Matrix.Diagonal((*s, 1))); lib.unit(ob, cfg.get('unit', 'y'))
    if cfg.get('flippers'):  # Lengthens the flippers, which are ahead of the middle, from where they leave the body.
        root, by, back = cfg['flippers']
        for v in ob.data.vertices:
            more = abs(v.co.x) - root
            if more > 0 and v.co.y > 0: v.co.x += math.copysign(more * by, v.co.x); v.co.y -= more * back
    for u in cfg.get('unbend', []): unbend(ob, **u); lib.unit(ob, cfg.get('unit', 'y'))
    if cfg.get('subdivide'):
        m = ob.modifiers.new('s', 'SUBSURF'); m.levels = cfg['subdivide']; bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='s')
    for p in ob.data.polygons: p.use_smooth = True
    if cfg.get('paint'):
        high = ob.copy(); high.data = ob.data.copy(); bpy.context.scene.collection.objects.link(high); bpy.context.view_layer.objects.active = ob; reduce(ob, cfg.get('tris', 30000)); bake(ob, name, high, PAINT[cfg['paint']], cfg.get('rough', .5), cfg.get('flat', False), cfg.get('eye'), cfg.get('cage', .012)); bpy.data.objects.remove(high)
    else:
        reduce(ob, cfg.get('tris', 45000))
        if cfg.get('mantle'): ob = mantle(ob)
        if cfg.get('recolour'): recolour(ob, cfg['recolour'])
        for m in ob.data.materials:
            b = m and m.node_tree and m.node_tree.nodes.get('Principled BSDF')
            if not b: continue
            for k, v in (('Metallic', 0), ('Alpha', 1)):
                for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
                b.inputs[k].default_value = v
            m.blend_method = 'OPAQUE'
            if cfg.get('dark') and b.inputs['Base Color'].links: darken(b.inputs['Base Color'].links[0].from_node, cfg['dark'])
            if cfg.get('dye') and b.inputs['Base Color'].links: dye(b.inputs['Base Color'].links[0].from_node, cfg['dye'])
            if cfg.get('rough'): 
                for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
                b.inputs['Roughness'].default_value = cfg['rough']
    return ob


MADE = {**species.S, **scenery.S, **sculpted.S}; UNIT = {**scenery.UNIT, **sculpted.UNIT}
for m in LIFE.values(): MADE.update(getattr(m, 'S', {})); UNIT.update(getattr(m, 'UNIT', {}))
for n in names or [*SCANS, *MADE]:
    try:
        if n in SCANS:
            ob = scan(n, SCANS[n])
            # A coral of many thin branches keeps most of its triangles when `pnpm models` simplifies it, so Blender does it here.
            for k, tris in enumerate(SCANS[n].get('less', [])):
                o = ob.copy(); o.data = ob.data.copy(); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
                reduce(o, tris); lib.export(o, os.path.join(out, f'{n}.{k + 1}.glb')); bpy.data.objects.remove(o)
        else:
            lib.reset(); species.current = n
            import importlib; sys.modules['species'].current = n
            lib.lower.clear(); lib.joints = None; ob = MADE[n]()
            if not lib.joints:
                for k, o in enumerate(lib.lower): lib.unit(o, UNIT.get(n, 'y')); lib.export(o, os.path.join(out, f'{n}.{k + 1}.glb'))
            at = lib.unit(ob, 'z' if n in ('beadlet-anemone', 'vent-anemone') else 'x' if n in ('shore-crab', 'vent-crab', 'brown-crab', 'sargassum-crab', 'host-anemone', 'lions-mane-jellyfish', 'jellyfish', 'ammonite', 'manta-ray', 'marbled-ray', 'purple-sea-urchin') else UNIT.get(n, 'y'))
            if lib.joints:  # every version shares one skeleton, so they all have to be the same size
                for k, o in enumerate(lib.lower): lib.unit(o, at=at); lib.joints.save(o, *at); lib.export(o, os.path.join(out, f'{n}.{k + 1}.glb'))
                lib.joints.save(ob, *at)
            print('PLACED', n, 'moved', [round(float(-v), 4) for v in at[0]], 'then scaled', round(float(at[1]), 4))
        lib.export(ob, os.path.join(out, n + '.glb')); print('MADE', n, sum(len(p.vertices) - 2 for p in ob.data.polygons), [round(v, 2) for v in ob.dimensions])
    except Exception as e:
        import traceback; tb = traceback.extract_tb(e.__traceback__)[-1]; print('FAIL', n, repr(e)[:160], tb.filename.split('/')[-1], tb.lineno)

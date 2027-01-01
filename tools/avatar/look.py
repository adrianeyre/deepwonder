"""Renders a trial picture of parts, to look at while building. blender -b -P look.py -- <script.py> <out.png>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, glob, numpy as np
from mathutils import Vector
import human as H, shape as S
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = True
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.6, .72, .85, 1); b.inputs[1].default_value = .7
    for r, e in (((.8, .2, .5), 3), ((1.1, 0, -2.2), 1)):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.angle = .1; o = bpy.data.objects.new('s', l); o.rotation_euler = r; sc.collection.objects.link(o)
def mat(name, img=None, col=(1, 1, 1), rough=.5, alpha=False, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.01, .004, .002)
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    else: b.inputs['Base Color'].default_value = (*col, 1)
    return m
def add(s, variant, mats, x=0, angles=None, sub=0):
    """Shows a Shape in one variant. mats: slot -> material."""
    v = s.P[variant]; v = H.pose(v, s.W, S.JOINT[variant], angles) if angles else v
    me = bpy.data.meshes.new('m'); me.from_pydata([(a + x, -c, b) for a, b, c in v], [], s.faces); names = list(mats)
    for n in names: me.materials.append(mats[n])
    for p, n in zip(me.polygons, s.slot): p.material_index = names.index(n) if n in names else 0; p.use_smooth = True
    if s.uv is not None:
        u = me.uv_layers.new(); u.data.foreach_set('uv', np.concatenate([np.asarray(q) for q in s.uv]).ravel())
    o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o)
    if sub: q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = sub
    return o
def part(w):
    """A MakeHuman part as a Shape, fitted to every variant."""
    return S.Shape(np.stack([w.fit(v) for v in S.RAW]), w.weights, w.faces, [w.uv[t] for t in w.tex])
def shot(out, at, to, w=1300, h=900, lens=50):
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); sc.camera = o; c.lens = lens
    o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.filepath = out; bpy.ops.render.render(write_still=True)

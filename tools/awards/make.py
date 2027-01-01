"""blender -b --factory-startup -P tools/awards/make.py -- <cache dir> [--quick] [name ...]

Models every Badge and Upgrade, takes its picture and bakes it. --quick only takes a small picture.
"""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import lib
from badges import BADGES, frame
from upgrades import UPGRADES

args = sys.argv[sys.argv.index('--') + 1:]; quick = '--quick' in args; names = [a for a in args[1:] if a != '--quick']; cache = args[0]
lib.PARTS = os.path.join(cache, 'parts')
for d in ('raw', 'pictures'): os.makedirs(os.path.join(cache, d), exist_ok=True)
for name in names or [*BADGES, *UPGRADES]:
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); lib._made.clear()
        if name in BADGES: kind, look, build = BADGES[name]; frame(kind, **look); build()
        else: UPGRADES[name]()
        objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; lib.studio(420 if quick else 1280, 48 if quick else 256)
        lib.shoot(os.path.join(cache, 'pictures', name + '.png'), (6, -13) if name in BADGES else (12, -8))
        if not quick: lib.bake(os.path.join(cache, 'raw', name + '.glb'), 2048, objs)
        print('DONE', name, sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == 'MESH' for p in o.data.polygons), flush=True)
    except Exception: traceback.print_exc(); print('FAIL', name, flush=True)

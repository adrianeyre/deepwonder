"""Writes every part of the Avatar as a .glb with one shared skeleton, and the measurements the game needs.

    blender -b --factory-startup -P tools/avatar/export.py -- <folder> [names]

One mesh holds the medium body with the first face. Other bodies and faces are morph targets, kept only where they change it.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glob, json, struct, time
import numpy as np
import human as H, shape as S, clothes as C, parts as P

HAIR = {'short': ('system', 'short02'), 'side': ('system', 'short03'), 'back': ('system', 'short04'), 'curls': ('system', 'afro01'), 'bob': ('system', 'bob02'), 'fringe': ('hair01', 'toigo_blunt_bob_with_bangs'), 'long': ('system', 'long01'), 'ponytail': ('system', 'ponytail01'), 'braid': ('system', 'braid01'), 'rows': ('hair02', 'elvs_braided_rows'), 'puffs': ('hair02', 'elvs_micky_afro'), 'curly': ('hair02', 'elvs_wavy_bob')}
NAMES = {'hearing-behind': P.hearing_behind, 'hearing-in': P.hearing_in, 'cochlear': P.cochlear, 'boots': P.boot, 'trousers': P.trousers, 'shoes': P.shoes, 'skin-head': P.skin_head}
for k in ('suit', 'mask', 'fin', 'glove', 'tank', 'torch', 'hat', 'jacket', 'cover', 'glasses', 'arm', 'leg', 'chair'):
    for n in dir(P):
        if n.startswith(k + '_') and callable(getattr(P, n)) and n not in ('arm_socket', 'leg_socket'): NAMES[{'fin': 'fins', 'glove': 'gloves'}.get(k, k) + '-' + n.split('_', 1)[1]] = getattr(P, n)
for side in 'lr':
    for n in ('hand', 'forearm', 'shin'): NAMES[f'skin-{n}-{side}'] = lambda n=n, side=side: getattr(P, 'skin_' + n)(side)
for n, (p, f) in HAIR.items(): NAMES['hair-' + n] = lambda p=p, f=f: P.made(p, 'hair', f, 'hair:hair')
NAMES['eyes'] = lambda: P.made('system', 'eyes', 'low-poly', 'fixed:eye')
NAMES['brows'] = lambda: P.made('system', 'eyebrows', 'eyebrow001', 'hair:brow')
NAMES['lashes'] = lambda: P.made('system', 'eyelashes', 'eyelashes02', 'fixed:lash')


def glb(s, path):
    """Writes one part. Corners that share a point but not a texture position or a slot become separate points."""
    N = np.zeros_like(s.P[0]); q = np.round(s.P[0] / 2e-6).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); n0 = np.zeros((inv.max() + 1, 3))
    for f in s.faces:
        p = s.P[0][f]; c = np.cross(p[2] - p[0], p[3] - p[1]) if len(f) == 4 else sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(f) - 1))
        for i in set(inv[f]): n0[i] += c
    n0 /= np.maximum(np.linalg.norm(n0, axis=1, keepdims=True), 1e-15); N = n0[inv]; N[np.abs(N).sum(1) < .5] = (0, 1, 0)
    order = np.argsort(-s.W, 1)[:, :4]; w4 = np.take_along_axis(s.W, order, 1); w4 /= np.maximum(w4.sum(1, keepdims=True), 1e-9)
    moves = [(v, s.P[v] - s.P[0]) for v in range(1, len(S.VARIANTS))]; moves = [(S.VARIANTS[v], d) for v, d in moves if np.abs(d).max() > 2e-5]
    buf, views, acc, prims = bytearray(), [], [], []

    def add(a, kind, ctype, target=None, box=False):
        while len(buf) % 4: buf.append(0)
        views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes, **({'target': target} if target else {})}); buf.extend(a.tobytes()); acc.append({'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(a), 'type': kind, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if box else {})}); return len(acc) - 1
    slots = list(dict.fromkeys(s.slot))
    for slot in slots:
        key, tri, src, uv = {}, [], [], []
        for i, f in enumerate(s.faces):
            if s.slot[i] != slot: continue
            ids = []
            for c, v in enumerate(f):
                u = (0., 0.) if s.uv is None else tuple(np.round(s.uv[i][c], 6)); k = (v, u)
                if k not in key: key[k] = len(src); src.append(v); uv.append(u)
                ids.append(key[k])
            for j in range(1, len(ids) - 1): tri.append((ids[0], ids[j], ids[j + 1]))
        src = np.array(src); pos = s.P[0][src].astype('<f4'); at = {'POSITION': add(pos, 'VEC3', 5126, 34962, True), 'NORMAL': add(N[src].astype('<f4'), 'VEC3', 5126, 34962), 'JOINTS_0': add(order[src].astype('u1'), 'VEC4', 5121, 34962), 'WEIGHTS_0': add(w4[src].astype('<f4'), 'VEC4', 5126, 34962)}
        if s.uv is not None: t = np.array(uv, '<f4'); t[:, 1] = 1 - t[:, 1] if not slot.endswith('patch') else t[:, 1]; at['TEXCOORD_0'] = add(t, 'VEC2', 5126, 34962)
        prims.append({'attributes': at, 'indices': add(np.array(tri, '<u4').ravel(), 'SCALAR', 5125, 34963), 'material': slots.index(slot), **({'targets': [{'POSITION': add(d[src].astype('<f4'), 'VEC3', 5126, 34962, True)} for _, d in moves]} if moves else {})})
    doc = {'asset': {'version': '2.0', 'generator': 'deepwonder tools/avatar'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims, 'extras': {'targetNames': [n for n, _ in moves]}}], 'materials': [{'name': x, 'doubleSided': True} for x in slots], 'buffers': [{'byteLength': len(buf)}], 'bufferViews': views, 'accessors': acc}
    j = json.dumps(doc).encode(); j += b' ' * (-len(j) % 4)
    while len(buf) % 4: buf.append(0)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(buf)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]; out = args[0]; os.makedirs(out, exist_ok=True); r = lambda a, k=4: np.round(np.asarray(a, float), k).tolist()
    if len(args) == 1:
        a = np.linspace(-np.pi, np.pi, 24, endpoint=False); b = np.radians(np.linspace(-60, 90, 12)); A, B = np.meshgrid(a, b, indexing='ij'); d = np.stack([np.sin(A) * np.cos(B), np.sin(B), np.cos(A) * np.cos(B)], -1)
        json.dump({'bones': H.BONES, 'parents': H.PARENT, 'variants': S.VARIANTS, 'joints': r(S.JOINT[:4]), 'head': r(S.HEAD), 'eye': r(S.EYE), 'skull': r(S.skull(d.reshape(-1, 3))), 'floor': 0}, open(os.path.join(out, 'rig.json'), 'w'), separators=(',', ':'))
    for n, f in NAMES.items():
        if len(args) > 1 and n not in args[1:]: continue
        t = time.time()
        try: s = f(); s.weld() if s.uv is None else s; glb(s, os.path.join(out, n + '.glb')); print('ok', n, s.P.shape[1], round(time.time() - t, 1), flush=True)
        except Exception as e: import traceback; traceback.print_exc(); print('FAIL', n, e, flush=True)

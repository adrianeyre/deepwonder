"""The Avatar's body: loads the open MakeHuman base mesh, shapes it into a child, and fits other parts to it.

Everything here is plain numbers, in metres, with +Y up and the face looking along +Z, as in the game.
"""
import gzip, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(HERE, '..', '..', '.cache', 'avatar', 'packs')
DATA = os.path.join(PACKS, 'mpfb', 'mpfb2-master', 'src', 'mpfb', 'data')
SCALE = 0.1  # The base mesh is in decimetres.


def read_obj(path):
    v, vt, faces, tex, groups, g = [], [], [], [], [], ''
    for line in open(path, errors='replace'):
        p = line.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': g = p[1] if len(p) > 1 else ''
        elif p[0] == 'f':
            c = [q.split('/') for q in p[1:]]
            faces.append([int(q[0]) - 1 for q in c])
            tex.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in c]); groups.append(g)
    return np.array(v, float), np.array(vt, float).reshape(-1, 2), faces, tex, groups


_targets = {}
def target(name):
    """The change that one shape target makes to every vertex of the base mesh."""
    if name not in _targets:
        d = np.zeros((len(BASE), 3))
        with gzip.open(os.path.join(DATA, 'targets', name + '.target.gz'), 'rt') as f:
            for line in f:
                p = line.split()
                if len(p) == 4 and p[0][0] != '#': d[int(p[0])] = [float(x) for x in p[1:]]
        _targets[name] = d
    return _targets[name]


BASE, UV, FACES, TEX, GROUPS = read_obj(os.path.join(DATA, '3dobjs', 'base.obj'))
RIG = json.load(open(os.path.join(DATA, 'rigs', 'standard', 'rig.game_engine.json')))
BONES = []
while len(BONES) < len(RIG):  # Parents always come before their children.
    for k in RIG:
        if k not in BONES and (not RIG[k]['parent'] or RIG[k]['parent'] in BONES): BONES.append(k)
PARENT = [BONES.index(RIG[k]['parent']) if RIG[k]['parent'] else -1 for k in BONES]
_w = json.load(open(os.path.join(DATA, 'rigs', 'standard', 'weights.game_engine.json')))['weights']
WEIGHTS = np.zeros((len(BASE), len(BONES)))
for k, pairs in _w.items():
    if k in BONES:
        for i, x in pairs: WEIGHTS[int(i), BONES.index(k)] = x
WEIGHTS[:, 0] += WEIGHTS.sum(1) == 0
WEIGHTS /= WEIGHTS.sum(1, keepdims=True)
CUBES = {}
for f, g in zip(FACES, GROUPS):
    if g.startswith('joint'): CUBES.setdefault(g, set()).update(f)
CUBES = {k: sorted(s) for k, s in CUBES.items()}


def child(muscle='average', weight='average', tall=0.0, races=(1 / 3, 1 / 3, 1 / 3), extra=()):
    """A child of about ten. Every body mixes both sets of shapes equally, so none is tied to a gender."""
    v = BASE.copy()
    for sex in ('female', 'male'):
        for race, k in zip(('african', 'asian', 'caucasian'), races): v += 0.5 * k * target(f'macrodetails/{race}-{sex}-child')
        v += 0.5 * target(f'macrodetails/universal-{sex}-child-{muscle}muscle-{weight}weight')
        if tall: v += 0.5 * abs(tall) * target(f"macrodetails/height/{sex}-child-{muscle}muscle-{weight}weight-{'max' if tall > 0 else 'min'}height")
    for name, k in extra: v += k * target(name)
    return v


def pair(name, k):
    """The same change on the left and on the right."""
    d, n = name.split('/'); return [(f'{d}/l-{n}', k), (f'{d}/r-{n}', k)]


BODIES = {
    'medium': dict(),
    'slim': dict(muscle='average', weight='min', tall=0.05),
    'broad': dict(muscle='average', weight='max'),
    'tall': dict(muscle='average', weight='average', tall=0.3),
}
FACE = {
    'f1': dict(races=(.34, .33, .33)),
    'f2': dict(races=(1, 0, 0), extra=[('head/head-round', .35), ('mouth/mouth-upperlip-volume-incr', .25)]),
    'f3': dict(races=(0, 1, 0), extra=[('head/head-oval', .3)] + pair('cheek/cheek-volume-incr', .3)),
    'f4': dict(races=(0, 0, 1), extra=[('head/head-triangular', .3), ('nose/nose-base-up', .35)]),
    'f5': dict(races=(.7, .3, 0), extra=[('head/head-oval', .5), ('chin/chin-width-decr', .3)] + pair('eyes/eye-scale-incr', .25)),
    'f6': dict(races=(0, .45, .55), extra=[('head/head-square', .3), ('chin/chin-width-incr', .3), ('nose/nose-hump-incr', .3)]),
    'f7': dict(races=(.15, .15, .7), extra=[('head/head-round', .5), ('mouth/mouth-scale-horiz-incr', .3)] + pair('cheek/cheek-volume-incr', .5)),
    'f8': dict(races=(.2, .7, .1), extra=[('head/head-square', .25), ('mouth/mouth-lowerlip-volume-incr', .3)] + pair('eyes/eye-corner2-up', .3)),
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def ground(v):
    """Stands the body on the floor, in metres."""
    feet = np.array(CUBES['joint-ground']); v = v * SCALE; return v - np.array([0, v[feet, 1].mean(), 0])


def bodies():
    return {k: ground(child(**c)) for k, c in BODIES.items()}


def faces_delta():
    """How each face changes the head. It fades to nothing down the neck, so any head joins any body."""
    base = child(); neck = base[CUBES['joint-neck'], 1].mean(); head = base[CUBES['joint-head'], 1].mean()
    keep = smooth(neck + .15, head + .35, base[:, 1])[:, None] * (np.abs(base[:, :1]) < 1.6)
    pin = base[CUBES['joint-head']].mean(0); out = {}
    for k, c in FACE.items():
        v = child(**c); v = v - v[CUBES['joint-head']].mean(0) + pin; out[k] = (v - base) * keep * SCALE
    return out


def joints(v):
    """Where each bone starts, and where it points."""
    head = np.array([v[CUBES[RIG[b]['head']['cube_name']]].mean(0) for b in BONES])
    tail = np.array([v[CUBES[RIG[b]['tail']['cube_name']]].mean(0) if RIG[b]['tail'].get('cube_name') in CUBES else head[i] for i, b in enumerate(BONES)])
    return head, tail


def pose(v, w, head, angles):
    """Bends a mesh. angles: bone -> (x, y, z) turns in radians, about the body's own axes."""
    M = pose_matrices(head, angles); h = np.concatenate([v, np.ones((len(v), 1))], 1)
    return np.einsum('vb,bij,vj->vi', w, M, h)[:, :3]


def turn(x, y, z):
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return X @ Y @ Z


def pose_matrices(head, angles):
    M = []
    for i, b in enumerate(BONES):
        L = np.eye(4); R = turn(*angles.get(b, (0, 0, 0))); L[:3, :3] = R; L[:3, 3] = head[i] - R @ head[i]
        M.append(M[PARENT[i]] @ L if PARENT[i] >= 0 else L)
    return np.array(M)


class Worn:
    """A part made for the base mesh, such as hair or a hat. It follows any body and any face."""
    def __init__(self, path):
        self.dir = os.path.dirname(path); self.meta = {}; rows = []; scale = {}; kill = []; mode = None
        for line in open(path, errors='replace'):
            p = line.split()
            if line.startswith('#'):
                for k in ('license', 'licence', 'author'):
                    if k in line.lower() and k not in self.meta: self.meta[k] = line.strip('# \r\n').split(None, 1)[-1]
                continue
            if not p: continue
            if p[0] in ('verts', 'weights', 'delete_verts'): mode = p[0]; continue
            if p[0] in ('x_scale', 'y_scale', 'z_scale'): scale['xyz'.index(p[0][0])] = (int(p[1]), int(p[2]), float(p[3])); continue
            if p[0] in ('obj_file', 'material', 'name'): self.meta[p[0]] = p[1]; continue
            if mode == 'verts' and p[0].lstrip('-').isdigit(): rows.append([float(x) for x in p])
        self.scale = scale
        self.i = np.array([[int(r[0])] * 3 if len(r) == 1 else [int(x) for x in r[:3]] for r in rows])
        self.w = np.array([[1, 0, 0] if len(r) == 1 else r[3:6] for r in rows], float)
        self.o = np.array([[0, 0, 0] if len(r) < 9 else r[6:9] for r in rows], float)
        _, self.uv, self.faces, self.tex, _ = read_obj(os.path.join(self.dir, self.meta['obj_file']))
        w = np.einsum('nk,nkb->nb', self.w, WEIGHTS[self.i]); w = np.clip(w, 0, None); self.weights = w / np.maximum(w.sum(1, keepdims=True), 1e-9)

    def fit(self, v):
        k = np.array([abs(v[self.scale[a][0], a] - v[self.scale[a][1], a]) / self.scale[a][2] if a in self.scale else SCALE for a in range(3)])
        return np.einsum('nk,nkj->nj', self.w, v[self.i]) + self.o * k


def worn(pack, kind, name):
    return Worn(os.path.join(PACKS, pack, kind, name, name + '.mhclo'))

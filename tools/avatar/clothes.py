"""Clothes made from the smoothed outside of the body. No bare body is ever exported, only the head, hands, forearms and lower legs."""
import numpy as np
import human as H
import shape as S
from shape import J, ix

_form = {}
def group(W, *names):
    """How much of each point belongs to the bones whose names start like this."""
    return W[:, [i for i, b in enumerate(H.BONES) if b.startswith(names)]].sum(1)

def form(calm=60):
    """The body as cloth would drape over it: the trunk is smoothed until no detail of the skin is left."""
    if calm not in _form:
        s = S.body(); W = s.W
        trunk = np.clip(group(W, 'spine', 'pelvis', 'clavicle', 'Root') * 1.5, 0, 1); limbs = np.clip(group(W, 'thigh', 'calf', 'upperarm', 'lowerarm'), 0, 1)
        s.smooth(calm, trunk); s.smooth(6, limbs); s.smooth(4)
        # Smoothing alone leaves traces where the mesh is dense, so the whole front is filled afresh from its edges.
        # First a wide patch is spread out until it is only a gentle curve, then it is rounded a little.
        P = s.P[0]; N = s.normals()[0]; top, low = J('neck_01')[1] - .045, J('thigh_l')[1] - .16
        y = P[:, 1]; wide = abs(J('upperarm_l')[0]) - .012
        front = trunk * H.smooth(-.15, .25, N[:, 2]) * H.smooth(top, top - .05, y) * H.smooth(low, low + .05, y) * H.smooth(wide, wide - .03, np.abs(P[:, 0]))
        s.smooth(1500, front, 1.0)

        s.smooth(20, trunk)
        s = s.subdivide(); s.smooth(4); _form[calm] = s
    return _form[calm].copy()

def reach(s):
    """Fields that say where on the body each point is, measured on the first body, in metres."""
    P = s.P[0]; r = {}
    for side in 'lr':
        w, e, sh = J(f'hand_{side}'), J(f'lowerarm_{side}'), J(f'upperarm_{side}'); arm = group(s.W, f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}', *[f'{f}_0{n}_{side}' for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for n in (1, 2, 3)]) > .4
        d = (e - w) / np.linalg.norm(e - w); r[f'wrist_{side}'] = np.where(arm, (P - w) @ d, 1.)
        d = (sh - e) / np.linalg.norm(sh - e); r[f'elbow_{side}'] = np.where(arm, (P - e) @ d, 1.)
        leg = group(s.W, f'thigh_{side}', f'calf_{side}', f'foot_{side}', f'ball_{side}') > .4
        r[f'ankle_{side}'] = np.where(leg, P[:, 1] - J(f'foot_{side}')[1], 1.); r[f'knee_{side}'] = np.where(leg, P[:, 1] - J(f'calf_{side}')[1], 1.)
    n, h = J('neck_01'), J('head'); d = (h - n) / np.linalg.norm(h - n); up = (P - n) @ d; out = np.linalg.norm(P - n - up[:, None] * d, axis=1); r['neck'] = -up + 3 * np.maximum(0, out - .075) * (group(s.W, 'head') < .5)
    r['wrist'] = np.minimum(r['wrist_l'], r['wrist_r']); r['elbow'] = np.minimum(r['elbow_l'], r['elbow_r']); r['ankle'] = np.minimum(r['ankle_l'], r['ankle_r']); r['knee'] = np.minimum(r['knee_l'], r['knee_r'])
    return r

def cover(s, wrist=.0, neck=-.03, ankle=.0, elbow=None, knee=None):
    f = reach(s); k = np.minimum(f['wrist'] - wrist, f['neck'] - neck); k = np.minimum(k, f['ankle'] - ankle)
    if elbow is not None: k = np.minimum(k, f['elbow'] - elbow)
    if knee is not None: k = np.minimum(k, f['knee'] - knee)
    return k

def wetsuit(thick=.007, calm=60, **k):
    s = form(calm); s = s.cut(cover(s, **k)); s.grow(thick); return s.hem(.004)

def skin(feet=False):
    """Head, neck and hands, and the feet when they are bare. Never anything else."""
    s = S.body(); f = reach(s); k = np.maximum(-.005 - f['neck'], .03 - f['wrist'])
    if feet: k = np.maximum(k, .02 - f['ankle'])
    return s.cut(k)

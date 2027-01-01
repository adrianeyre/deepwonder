import * as THREE from 'three';
import type { AvatarLook } from '../../game/avatar';
import type { Item, View, Wear } from './outfit';
import type { Piece } from './pieces';
import rig from './rig.json';

type V3 = readonly number[];
const BODIES = ['medium', 'slim', 'broad', 'tall'];
const boneAt = (name: string) => rig.bones.indexOf(name);
const joint = (body: number, name: string): V3 => rig.joints[body][boneAt(name)];
const ramp = (x: number, a: number, b: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const inArm = new Set(
  rig.bones.flatMap((b, i) =>
    b.endsWith('_r') && /^(lowerarm|hand|index|middle|ring|pinky|thumb)/.test(b) ? [i] : [],
  ),
);
const upper = new Set(rig.bones.flatMap((b, i) => (/^(upperarm|lowerarm|hand)_/.test(b) ? [i] : [])));
const inLeg = new Set(rig.bones.flatMap((b, i) => (/^(calf|foot|ball)_r$/.test(b) ? [i] : [])));

/** Where the edge of each hat is, in degrees above the middle of the head, and how far it stands off. */
const HATS: Record<string, [front: number, back: number, off: number]> = {
  cap: [14, -10, 0.011],
  beanie: [10, -22, 0.013],
  sun: [10, -6, 0.012],
  bucket: [12, 0, 0.013],
  captain: [14, 0, 0.012],
  souwester: [12, -18, 0.014],
};
/** How far each jacket stands off at the back of the neck. */
const COLLARS: Record<string, number> = {
  wind: 0.022,
  fleece: 0.028,
  rain: 0.05,
  puffer: 0.034,
  hoodie: 0.048,
  deck: 0.03,
};

interface Head {
  at: V3;
  /** How far the head reaches from its middle, in 24 directions round and 12 up. */
  skull: number[];
}
function headOf(look: AvatarLook): Head {
  const body = BODIES.indexOf(look.body);
  const face = rig.variants.indexOf(look.face);
  const add = (a: number[][]) => a[body].map((v, i) => v + (face < 0 ? 0 : a[face][i] - a[0][i]));
  return { at: add(rig.head), skull: add(rig.skull) };
}
function reach(h: Head, a: number, b: number) {
  const x = ((a + Math.PI) / (Math.PI * 2)) * 24;
  const y = Math.min(10.999, Math.max(0, ((b * 180) / Math.PI + 60) / (150 / 11)));
  const i = Math.floor(x);
  const j = Math.floor(y);
  const at = (p: number, q: number) => h.skull[(((p % 24) + 24) % 24) * 12 + q];
  const u = x - i;
  const v = y - j;
  return (
    (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v
  );
}

/** Presses hair and coverings down where a hat or a mask goes over them, so that nothing comes through. */
export function tuck(p: Float32Array, look: AvatarLook, wear: Wear, hair: boolean) {
  const h = headOf(look);
  const neck = joint(BODIES.indexOf(look.body), 'neck_01');
  const hat = wear === 'boat' ? HATS[look.hat.id] : undefined;
  const mask = wear === 'dive';
  const chin = look.mask.id === 'full' ? -0.12 : -0.062;
  const collar = wear === 'boat' ? COLLARS[look.jacket.id] : 0;
  for (let i = 0; i < p.length; i += 3) {
    const x = p[i] - h.at[0];
    const y = p[i + 1] - h.at[1];
    const z = p[i + 2] - h.at[2];
    const r = Math.hypot(x, y, z);
    const a = Math.atan2(x, z);
    const b = Math.asin(y / r);
    let to = r;
    const press = (limit: number, k: number) => {
      if (to > limit) to += (limit - to) * k;
    };
    if (hat || mask) {
      const s = reach(h, a, b);
      if (hat) {
        const edge = ((hat[0] + ((hat[1] - hat[0]) * (1 - Math.cos(a))) / 2) * Math.PI) / 180;
        press(s + hat[2] - 0.0045, ramp(b, edge - 0.32, edge - 0.03));
        // Big hair is held in at the sides too, so that it does not stand out more on one side than the other.
        if (hair) press(s + 0.03, ramp(y, -0.13, -0.07));
      }
      if (mask) {
        const side = Math.abs(a);
        // Cloth is pressed in only under the strap itself, so that it still lies over the ears.
        const strap = 1 - ramp(Math.abs(y + 0.012), hair ? 0.014 : 0.01, hair ? 0.06 : 0.024);
        press(s + 0.0035, strap * ramp(side, 0.75, 1));
        if (hair)
          press(
            s - 0.006,
            (1 - ramp(side, 0.95, 1.15)) * ramp(y, chin - 0.01, chin) * (1 - ramp(y, 0.03, 0.045)),
          );
      }
    }
    if (to !== r) {
      p[i] = h.at[0] + (x * to) / r;
      p[i + 1] = h.at[1] + (y * to) / r;
      p[i + 2] = h.at[2] + (z * to) / r;
    }
    // Long hair and the back of a covering lie over the collar and not inside it.
    if (collar) {
      const low = hair
        ? 1 - ramp(p[i + 1], neck[1] - 0.005, neck[1] + 0.05)
        : 1 - ramp(p[i + 1], neck[1] - 0.035, neck[1] + 0.028);
      const back = 1 - ramp(p[i + 2], neck[2] - 0.045, neck[2] + (hair ? 0.01 : 0.03));
      p[i + 2] -= collar * low * back;
      if (!hair) {
        const out = Math.hypot(p[i], p[i + 2] - neck[2]) || 1;
        const grow = 0.022 * low;
        p[i] += (p[i] / out) * grow;
        p[i + 1] += grow * 0.8;
        p[i + 2] += ((p[i + 2] - neck[2]) / out) * grow;
      }
    }
  }
}

/** Lays the ears against the head, so that no mask strap pushes them through a hijab. */
function flatten(p: Float32Array, look: AvatarLook) {
  const h = headOf(look);
  for (let i = 0; i < p.length; i += 3) {
    const v = [p[i] - h.at[0], p[i + 1] - h.at[1], p[i + 2] - h.at[2]];
    const r = Math.hypot(...v);
    const a = Math.atan2(v[0], v[2]);
    const side = Math.abs(a);
    const limit = reach(h, a, Math.asin(v[1] / r)) - 0.004;
    if (r <= limit) continue;
    const to =
      r + (limit - r) * ramp(side, 1.25, 1.4) * (1 - ramp(side, 2.2, 2.5)) * ramp(v[1], -0.075, -0.055);
    for (let k = 0; k < 3; k++) p[i + k] = h.at[k] + (v[k] * to) / r;
  }
}

/** How far an aid stands out to rest on a hijab, in metres. */
const CLOTH = 0.012;
/** Wider than a Badge patch and its stitched edge, in metres. */
const PATCH = 0.031;
/** The middle of the patch on a jacket. */
function middleOf(p: Float32Array): V3 {
  const sum = [0, 0, 0];
  for (let i = 0; i < p.length; i++) sum[i % 3] += p[i];
  return sum.map((v) => (v * 3) / p.length);
}

/** Below zero, that point of the model is left out. The edge is a clean, straight cut. */
function cuts(piece: Piece, p: Float32Array, item: Item, body: number): Float32Array {
  const n = p.length / 3;
  const out = new Float32Array(n).fill(1);
  const below = (from: string, to: string, share: number, bones: Set<number>) => {
    const a = joint(body, from);
    const b = joint(body, to);
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const l = d[0] ** 2 + d[1] ** 2 + d[2] ** 2;
    for (let i = 0; i < n; i++) {
      let w = 0;
      for (let k = 0; k < 4; k++) if (bones.has(piece.joints[i * 4 + k])) w += piece.weights[i * 4 + k];
      if (w < 0.02) continue;
      const s = ((p[i * 3] - a[0]) * d[0] + (p[i * 3 + 1] - a[1]) * d[1] + (p[i * 3 + 2] - a[2]) * d[2]) / l;
      out[i] = Math.min(out[i], (share - s) * 5);
    }
  };
  const wide = item.name.startsWith('jacket') || item.name === 'trousers';
  if (item.arm === 'end') below('lowerarm_r', 'hand_r', wide ? 0.02 : -0.08, inArm);
  if (item.leg === 'end') below('calf_r', 'foot_r', wide ? 0.04 : -0.08, inLeg);
  // The legs of a wetsuit, and bare legs, end just inside the top of the boots.
  if (item.name.startsWith('suit') || item.name.startsWith('skin-shin')) {
    const y = joint(body, 'foot_l')[1] + 0.062;
    for (let i = 0; i < n; i++) out[i] = Math.min(out[i], (p[i * 3 + 1] - y) * 20);
  }
  if (item.arm === 'drop' || item.leg === 'drop') for (let i = 0; i < n; i++) if (p[i * 3] < 0) out[i] = -1;
  if (item.only) {
    const y = joint(body, 'spine_03')[1];
    for (let i = 0; i < n; i++) {
      let w = 0;
      for (let k = 0; k < 4; k++) if (upper.has(piece.joints[i * 4 + k])) w += piece.weights[i * 4 + k];
      out[i] = Math.min(out[i], item.only === 'arms' ? w - 0.75 : Math.min(0.4 - w, (y - p[i * 3 + 1]) * 5));
    }
  }
  if (item.collarless) {
    const y = joint(body, 'neck_01')[1] - 0.035;
    for (let i = 0; i < n; i++) out[i] = Math.min(out[i], (y - p[i * 3 + 1]) * 20);
  }
  if (item.neck) {
    const y = joint(body, 'neck_01')[1] + 0.004;
    for (let i = 0; i < n; i++) out[i] = Math.min(out[i], (p[i * 3 + 1] - y) * 20);
  }
  return out;
}

/** A surface: which close-up picture, how many times it repeats in a metre, how rough it is, and whether it is metal. */
const SURFACES: Record<string, readonly [number, number, number, number]> = {
  neoprene: [1, 15, 0.78, 0],
  rubber: [0, 9, 0.55, 0],
  cloth: [2, 26, 0.92, 0],
  webbing: [3, 22, 0.75, 0],
  stitch: [3, 44, 0.85, 0],
  metal: [0, 5, 0.28, 1],
  brass: [0, 5, 0.3, 1],
  plastic: [0, 7, 0.36, 0],
  paint: [0, 5, 0.24, 0.05],
  lash: [0, 5, 0.8, 0],
  shell: [10, 9, 0.5, 0],
  knit: [4, 12, 0.95, 0],
  fleece: [5, 13, 1, 0],
  wool: [6, 13, 0.95, 0],
  denim: [7, 24, 0.9, 0],
  straw: [8, 15, 0.8, 0],
  carbon: [9, 20, 0.3, 0.1],
  tyre: [0, 14, 0.92, 0],
  glass: [0, 5, 0.1, 0],
};
const FIXED: Record<string, string> = {
  lash: '#15100d',
  metal: '#c3c9cd',
  brass: '#c79f45',
  plastic: '#d9dcdc',
};
/** A pattern number that means light, such as the front of a torch. */
const LIT = 9;

/** The kinds of surface that are drawn in different ways. All pieces of one kind are drawn together. */
export const KINDS = ['solid', 'skin', 'hair', 'brows', 'lashes', 'eyes', 'patch', 'glass'] as const;
export type Kind = (typeof KINDS)[number];
const kindOf = (slot: string, material: string): Kind =>
  material === 'skin' || material === 'hair' || material === 'patch'
    ? material
    : material === 'brow'
      ? 'brows'
      : material === 'lash'
        ? 'lashes'
        : material === 'eye'
          ? 'eyes'
          : material === 'glass' && slot === 'fixed'
            ? 'glass'
            : 'solid';

const mirrored = rig.bones.map((b) => boneAt(b.replace(/_[lr]$/, (s) => (s === '_l' ? '_r' : '_l'))));
/** Moves something from the right hand to the left. Its points are mirrored, so its faces are turned back round. */
function otherHand(piece: Piece, p: Float32Array) {
  for (let i = 0; i < p.length; i += 3) p[i] = -p[i];
  const index = piece.index.slice();
  for (let i = 0; i < index.length; i += 3) [index[i + 1], index[i + 2]] = [index[i + 2], index[i + 1]];
  return { joints: piece.joints.map((j) => mirrored[j]), index };
}

/** The rim of a socket reaches past the knee or elbow. It bends with the joint, or it would stand up as an empty cup. */
export function hinge(
  piece: Pick<Piece, 'joints' | 'weights'>,
  p: Float32Array,
  body: number,
  limb: 'arm' | 'leg',
) {
  const [upperBone, lowerBone, end] =
    limb === 'leg' ? ['thigh_r', 'calf_r', 'foot_r'] : ['upperarm_r', 'lowerarm_r', 'hand_r'];
  const a = joint(body, lowerBone);
  const b = joint(body, end);
  const d = b.map((v, k) => v - a[k]);
  const l = d.reduce((n, v) => n + v * v, 0);
  const joints = piece.joints.slice();
  const weights = piece.weights.slice();
  for (let i = 0; i < p.length / 3; i++) {
    const share = d.reduce((n, v, k) => n + (p[i * 3 + k] - a[k]) * v, 0) / l;
    const up = 1 - ramp(share, -0.15, 0.08);
    if (up === 0) continue;
    joints.set([boneAt(lowerBone), boneAt(upperBone), 0, 0], i * 4);
    weights.set([1 - up, up, 0, 0], i * 4);
  }
  return { joints, weights };
}

const isPatch = (piece: Piece) => piece.material === 'patch';
/** Dresses one Avatar: every piece in its size and colours, joined by the way it is drawn. */
export function dress(
  look: AvatarLook,
  wear: Wear,
  worn: { item: Item; pieces: Piece[] }[],
): Partial<Record<Kind, THREE.BufferGeometry>> {
  const body = BODIES.indexOf(look.body);
  const groups = new Map<Kind, { item: Item; piece: Piece; p: Float32Array; cut: Float32Array }[]>();
  for (const { item, pieces } of worn) {
    let bare: V3 | null = null;
    // The patch comes first, so that its place is known before its edge is reached.
    for (const piece of pieces.toSorted((a, b) => Number(isPatch(b)) - Number(isPatch(a)))) {
      const p = piece.position.slice();
      for (const name of [look.body, look.face]) {
        const move = piece.morphs[name];
        if (move) for (let i = 0; i < p.length; i++) p[i] += move[i];
      }
      // With no Badge chosen, a jacket has no patch and no stitched edge where one would be.
      if (isPatch(piece) && !look.patch) {
        bare = middleOf(p);
        continue;
      }
      const { joints, index } = item.left ? otherHand(piece, p) : piece;
      if (item.flat) flatten(p, look);
      if (item.over) for (let i = 0; i < p.length; i += 3) p[i] += Math.sign(p[i]) * CLOTH;
      if (item.tuck) tuck(p, look, wear, item.name.startsWith('hair'));
      const kind = kindOf(piece.slot, piece.material);
      const list = groups.get(kind) ?? [];
      groups.set(kind, list);
      const cut = cuts(piece, p, item, body);
      if (bare && piece.slot === 'trim' && piece.material === 'cloth')
        for (let i = 0; i < cut.length; i++)
          if (Math.hypot(p[i * 3] - bare[0], p[i * 3 + 1] - bare[1], p[i * 3 + 2] - bare[2]) < PATCH)
            cut[i] = -1;
      const limb = /^(arm|leg)-/.exec(item.name)?.[1] as 'arm' | 'leg' | undefined;
      list.push({
        item,
        piece: { ...piece, joints, index, ...(limb && hinge(piece, p, body, limb)) },
        p,
        cut,
      });
    }
  }
  const out: Partial<Record<Kind, THREE.BufferGeometry>> = {};
  for (const [kind, list] of groups) {
    const n = list.reduce((s, l) => s + l.p.length / 3, 0);
    const position = new Float32Array(n * 3);
    const normal = new Float32Array(n * 3);
    const joints = new Uint16Array(n * 4);
    const weights = new Float32Array(n * 4);
    const uv = new Float32Array(n * 2);
    const main = new Float32Array(n * 3);
    const accent = new Float32Array(n * 3);
    const surface = new Float32Array(n * 4);
    const more = new Float32Array(n * 2);
    const index: number[] = [];
    let at = 0;
    const c = new THREE.Color();
    const d = new THREE.Color();
    for (const { item, piece, p, cut } of list) {
      const count = p.length / 3;
      position.set(p, at * 3);
      normal.set(piece.normal, at * 3);
      if (item.left) for (let i = at * 3; i < (at + count) * 3; i += 3) normal[i] = -normal[i];
      joints.set(piece.joints, at * 4);
      weights.set(piece.weights, at * 4);
      if (piece.uv) uv.set(piece.uv, at * 2);
      const { slot, material } = piece;
      c.set(
        slot === 'main' || slot === 'skin' || slot === 'hair'
          ? item.main
          : slot === 'accent' || material === 'patch'
            ? item.accent
            : slot === 'glow'
              ? '#fff3d0'
              : slot === 'fixed'
                ? (FIXED[material] ?? '#c3c9cd')
                : '#1d2225',
      );
      d.set(item.accent);
      const s = SURFACES[material] ?? SURFACES.plastic;
      const pattern = slot === 'glow' ? LIT : slot === 'main' ? item.pattern : 0;
      for (let i = at; i < at + count; i++) {
        c.toArray(main, i * 3);
        d.toArray(accent, i * 3);
        surface.set(s, i * 4);
        more[i * 2] = pattern;
        more[i * 2 + 1] = cut[i - at];
      }
      for (const v of piece.index) index.push(v + at);
      at += count;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(position, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
    g.setAttribute('skinIndex', new THREE.BufferAttribute(joints, 4));
    g.setAttribute('skinWeight', new THREE.BufferAttribute(weights, 4));
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('aMain', new THREE.BufferAttribute(main, 3));
    if (kind === 'solid') {
      g.setAttribute('aAccent', new THREE.BufferAttribute(accent, 3));
      g.setAttribute('aSurface', new THREE.BufferAttribute(surface, 4));
    }
    g.setAttribute('aMore', new THREE.BufferAttribute(more, 2));
    g.setIndex(index);
    out[kind] = g;
  }
  return out;
}

/** How high the eyes are above the floor. */
export const eyesOf = (look: AvatarLook) => rig.eye[BODIES.indexOf(look.body)][1];

/** One set of bones, in the size of this body. Every piece of the Avatar moves with it. */
export function bonesFor(look: AvatarLook) {
  const at = rig.joints[BODIES.indexOf(look.body)];
  const bones = rig.bones.map((name) => {
    const b = new THREE.Bone();
    b.name = name;
    return b;
  });
  bones.forEach((b, i) => {
    const up = rig.parents[i];
    const from = up < 0 ? [0, 0, 0] : at[up];
    b.position.set(at[i][0] - from[0], at[i][1] - from[1], at[i][2] - from[2]);
    if (up >= 0) bones[up].add(b);
  });
  bones[0].updateMatrixWorld(true);
  return new THREE.Skeleton(bones);
}

/** Where the two hands hold a bar, from the bones as they are bent now. An arm with no hand counts as a mirror of the other. */
export function barOf(s: THREE.Skeleton, look: AvatarLook, out: THREE.Vector3) {
  s.bones[0].updateMatrixWorld(true);
  const root = s.bones[0].parent;
  const at = (side: string, v: THREE.Vector3) => {
    v.setFromMatrixPosition(s.bones[boneAt(`middle_01_${side}`)].matrixWorld);
    return root ? root.worldToLocal(v) : v;
  };
  at('l', out);
  if (look.arm === 'swim') out.x = 0;
  else out.add(at('r', new THREE.Vector3())).multiplyScalar(0.5);
  return out;
}

/** The tube of a snorkel, from the mouth, round the left cheek and up past the top of the head. It is measured from the head bone. */
export function snorkelPath(look: AvatarLook): THREE.Vector3[] {
  const b = BODIES.indexOf(look.body);
  const head = joint(b, 'head');
  const eye = rig.eye[b];
  const h = headOf(look);
  const from = (x: number, y: number, z: number) => new THREE.Vector3(x, eye[1] + y - head[1], z - head[2]);
  const front = eye[2];
  const middle = h.at[2];
  // A mask over the whole face has its tube at the top.
  if (look.mask.id === 'full')
    return [
      from(0, 0.06, front + 0.02),
      from(0, 0.13, front - 0.005),
      from(0, 0.24, middle),
      from(0, 0.36, middle - 0.05),
    ];
  const side = reach(h, Math.PI / 2, 0) + 0.024;
  return [
    from(0, -0.07, front + 0.012),
    from(side * 0.55, -0.078, front + 0.012),
    from(side * 0.98, -0.06, front - 0.045),
    from(side, 0.02, middle + 0.015),
    from(side, 0.14, middle - 0.01),
    from(side * 0.92, 0.33, middle - 0.06),
  ];
}

export type Pose = 'stand' | 'wave' | 'sit' | 'swim';
/** Both hands on a bar: how the upper arm, the forearm and the hand on the left turn. The right side is the same, mirrored. */
const GRIPS = {
  /** Held out ahead of a swimmer, just below the way that they look. */
  all: [
    ['upperarm', -1.88, -1.06, 0.27],
    ['lowerarm', 0.54, 0.1, 0.16],
    ['hand', -0.09, 0.05, -0.05],
  ],
  /** Held in front of the diver's own eyes, low enough to leave the middle of the picture clear. */
  arms: [
    ['upperarm', -0.29, -0.37, 0.38],
    ['lowerarm', -0.46, -0.49, -0.04],
    ['hand', 0.3, -0.09, 0.15],
  ],
} as const;
/** The height of the seat of a wheelchair. */
const SEAT = 0.4;
/** Bends the bones for one moment of a pose. `t` is in seconds, and 0 is a good moment to hold still. */
export function bend(
  s: THREE.Skeleton,
  look: AvatarLook,
  wear: Wear,
  pose: Pose,
  view: View,
  t: number,
  kick = 1,
  holding = false,
) {
  const set = (name: string, x = 0, y = 0, z = 0) => s.bones[boneAt(name)].rotation.set(x, y, z);
  const rest = joint(BODIES.indexOf(look.body), 'pelvis');
  const hips = s.bones[boneAt('pelvis')];
  for (const b of s.bones) b.rotation.set(0, 0, 0);
  hips.position.y = rest[1];
  const breath = Math.sin(t * 1.5) * 0.012;
  set('spine_02', breath);
  if (pose === 'swim') {
    const f = t * 3.4;
    const swing = 0.2 * kick;
    set('thigh_l', 0.05 + Math.sin(f) * swing, 0, -0.13);
    set('thigh_r', 0.05 - Math.sin(f) * swing, 0, 0.13);
    set('calf_l', 0.16 + Math.sin(f - 0.9) * swing * 0.8);
    set('calf_r', 0.16 - Math.sin(f - 0.9) * swing * 0.8);
    const grip = () => {
      for (const [bone, x, y, z] of GRIPS[view === 'arms' ? 'arms' : 'all']) {
        set(`${bone}_l`, x, y, z);
        // An arm made for swimming has no hand to hold on with.
        if (look.arm !== 'swim') set(`${bone}_r`, x, -y, -z);
      }
    };
    const point = view === 'legs' ? 0.45 : 0.95;
    set('foot_l', point + Math.sin(f - 1.5) * swing);
    set('foot_r', point - Math.sin(f - 1.5) * swing);
    if (view === 'arms') {
      // Both hands are held out in front, low enough to leave the middle of the picture clear.
      const drift = Math.sin(t * 0.8) * 0.03;
      set('upperarm_l', -1.05 + drift, 0, -0.62);
      set('upperarm_r', -1.05 - drift, 0, 0.62);
      set('lowerarm_l', -0.45, -0.15, 0);
      set('lowerarm_r', -0.45, 0.15, 0);
      if (holding) grip();
      return;
    }
    // The left arm trails, and the right arm holds the torch out in front.
    set('neck_01', -0.4);
    set('head', -0.55);
    set('upperarm_l', 0.15 + Math.sin(t * 0.8) * 0.04, 0, -0.62);
    set('lowerarm_l', -0.25);
    if (look.arm === 'swim') {
      set('upperarm_l', -1.7, 0, -0.35);
      set('lowerarm_l', -0.3);
      set('upperarm_r', 0.15, 0, 0.62);
    } else {
      set('upperarm_r', -1.7, 0, 0.35);
      set('lowerarm_r', -0.3);
    }
    if (holding) grip();
    return;
  }
  const chair = wear === 'boat' && look.chair !== 'none';
  const seated = pose === 'sit' || chair;
  set('head', Math.sin(t * 0.6) * 0.02, Math.sin(t * 0.37) * 0.05);
  if (seated) {
    const h = SEAT + 0.075;
    hips.position.y = h + rest[1] - joint(BODIES.indexOf(look.body), 'thigh_l')[1];
    const swing = chair ? 0 : Math.sin(t * 1.1) * 0.06;
    set('thigh_l', -1.45, 0, chair ? -0.13 : 0);
    set('thigh_r', -1.45, 0, chair ? 0.13 : 0);
    set('calf_l', chair ? 1.25 : 1.4 + swing);
    set('calf_r', chair ? 1.25 : 1.4 - swing);
    set('foot_l', chair ? 0.2 : 0.12);
    set('foot_r', chair ? 0.2 : 0.12);
  }
  if (!seated)
    for (const [side, k] of [
      ['l', 1],
      ['r', -1],
    ] as const) {
      // The models are made with the feet apart. Here the legs stand nearly straight.
      set(`thigh_${side}`, 0, 0, -0.085 * k);
      set(`foot_${side}`, 0, 0, 0.085 * k);
    }
  // With the arms at the sides, or with the hands on the thighs when seated.
  const arm = seated ? -0.5 : -0.56 + breath;
  set('clavicle_l', 0, 0, -0.12);
  set('clavicle_r', 0, 0, 0.12);
  set('upperarm_l', seated ? -0.05 : 0, 0, arm);
  set('upperarm_r', seated ? -0.05 : 0, 0, -arm);
  if (seated) {
    set('lowerarm_l', -0.3, -0.75);
    set('lowerarm_r', -0.3, 0.75);
  }
  if (pose === 'wave') {
    set('upperarm_l', -0.15, 0, 1.25);
    set('lowerarm_l', -0.35, 0, 0.8 + Math.sin(t * 5) * 0.28);
    set('head', 0, Math.sin(t * 0.37) * 0.05, -0.06);
  }
}

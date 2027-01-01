import { clamp, forwardOf, lerp, type Vec3 } from '../sim/math';
import { seabed, type Solid, type TerrainSpec } from '../sim/terrain';

/** Where the camera can be on a Dive. The Player steers and Scans in the same way in all of them. */
export const VIEWS = ['first', 'behind', 'side', 'front', 'above'] as const;
export type ViewName = (typeof VIEWS)[number];
export const nextView = (v: ViewName): ViewName => VIEWS[(VIEWS.indexOf(v) + 1) % VIEWS.length];

/** A view, measured from the Player's body. There is no roll, so the horizon stays level in every one. */
export interface Spec {
  /** How far round the body the camera goes, in radians. */
  turn: number;
  /** How far above the body it goes, in radians. */
  lift: number;
  /** How far away it is. 1 is a comfortable distance for the size of the body. */
  far: number;
  /** Height added, as a share of the length of the body, so that the way ahead is not hidden. */
  up: number;
  /** How much the camera is tipped down. */
  tip: number;
  /** How far the camera looks up and down with the Player. */
  follow: number;
}
export const SPECS: Record<ViewName, Spec> = {
  first: { turn: 0, lift: 0, far: 0, up: 0, tip: 0, follow: 1 },
  behind: { turn: 0, lift: 0.14, far: 1, up: 0.24, tip: -0.1, follow: 1 },
  side: { turn: Math.PI / 2, lift: 0.06, far: 1.05, up: 0.04, tip: -0.05, follow: 0 },
  front: { turn: Math.PI, lift: 0.12, far: 1.1, up: 0.05, tip: -0.12, follow: 0 },
  above: { turn: 0, lift: 1.28, far: 1.25, up: 0, tip: -1.28, follow: 0 },
};
/** From behind, the diver's own body would hide the scooter that they hold, so the camera goes higher. */
export const RIDING: Spec = { turn: 0, lift: 0.62, far: 0.95, up: 0.2, tip: -0.5, follow: 0.6 };
/** Part of the way from one view to another. The camera travels round the body and never through it. */
export function between(a: Spec, b: Spec, k: number): Spec {
  const out = { ...a };
  for (const key of Object.keys(a) as (keyof Spec)[]) out[key] = lerp(a[key], b[key], k);
  return out;
}

export interface Sea {
  terrain: TerrainSpec;
  solids: Solid[];
}
export interface Placed {
  at: Vec3;
  yaw: number;
  pitch: number;
  /** How far the camera is from the body. */
  distance: number;
}
const CEILING = -0.3;
/** How close the camera may come to rock and seabed. */
const GAP = 0.4;

/** Puts the camera where a view asks for it, and brings it closer when the seabed or a rock is in the way. */
export function place(
  s: Spec,
  body: { pos: Vec3; yaw: number; pitch: number },
  length: number,
  sea: Sea,
  most = Infinity,
): Placed {
  const p = body.pos;
  const yaw = body.yaw + s.turn;
  const pitch = body.pitch * s.follow + s.tip;
  const want = Math.min(most, s.far * (1.1 + length * 1.45));
  if (want < 0.02) return { at: { ...p }, yaw, pitch, distance: 0 };
  const dir = forwardOf(yaw, body.pitch * s.follow * 0.6 - s.lift);
  const up = s.up * length;
  const spot = (d: number): Vec3 => {
    const k = Math.min(1, d / Math.max(0.01, want));
    const at = { x: p.x - dir.x * d, y: p.y - dir.y * d + up * k, z: p.z - dir.z * d };
    // Near the surface or the seabed it slides along instead of coming closer. From above it has to come closer.
    if (s.lift < 0.8) {
      const floor = seabed(sea.terrain, at.x, at.z) + GAP;
      at.y = clamp(at.y, Math.min(floor, p.y + length), Math.max(p.y, CEILING));
    }
    return at;
  };
  const free = (q: Vec3) =>
    q.y <= Math.max(p.y, CEILING) + 1e-6 &&
    q.y >= seabed(sea.terrain, q.x, q.z) + GAP * 0.9 &&
    sea.solids.every((o) => Math.hypot(q.x - o.pos.x, q.y - o.pos.y, q.z - o.pos.z) > o.radius + GAP);
  let d = 0;
  for (let k = 0.25; k < want + 0.25; k += 0.25) {
    const next = Math.min(want, k);
    if (!free(spot(next))) break;
    d = next;
  }
  return { at: spot(d), yaw, pitch, distance: d };
}
/** Closer than this, the body would fill the picture, so the Player sees through their own eyes instead. */
export const tooClose = (distance: number, length: number) => distance < 0.45 + length * 0.42;

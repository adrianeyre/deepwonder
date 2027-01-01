import { clamp, dist, fbm, lerp, type Vec3 } from './math';

export type TerrainKind = 'reef' | 'shelf' | 'abyss' | 'shore' | 'lagoon' | 'pinnacle' | 'cavern' | 'ridge';

export interface Solid {
  pos: Vec3;
  radius: number;
}
/** Dry land that rises out of the sea: a low, level shore on one side, and a hill behind it. */
export interface Land {
  x: number;
  z: number;
  /** From the middle to the edge of the water, in metres. */
  radius: number;
  /** How far its slope goes on under the water, in metres. */
  foot: number;
  /** The direction of the level shore from the middle, in radians from east towards south. */
  face: number;
  /** Height of the hill, in metres. */
  hill: number;
}
export interface TerrainSpec {
  kind: TerrainKind;
  seed: number;
  /** Half the width of the square area, in scene metres. */
  half: number;
  /** Depth of the shallowest and deepest seabed, in scene metres. */
  shallow: number;
  deep: number;
  /** Level places, for something large to rest on: x, z, radius and height. */
  pads?: [number, number, number, number][];
  land?: Land;
}

const step = (e0: number, e1: number, x: number) => {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
};

/** Height of the seabed (negative is below the surface). North (-z) is always the deep side. */
export function seabed(t: TerrainSpec, x: number, z: number): number {
  let y = shape(t, x, z);
  for (const [px, pz, r, h] of t.pads ?? []) {
    const k = 1 - step(r, r * 1.7, Math.hypot(x - px, z - pz));
    if (k > 0) y = lerp(y, h + (fbm(x * 0.3, z * 0.3, t.seed, 2) - 0.5) * 0.5, k);
  }
  return t.land ? raise(t.land, t.seed, x, z, y) : y;
}
/** Height of the level part of the land above the water, in metres. */
const SHELF = 0.9;
function raise(l: Land, seed: number, x: number, z: number, y: number): number {
  const dx = x - l.x;
  const dz = z - l.z;
  const flat = Math.hypot(dx, dz);
  if (flat > (l.radius + l.foot) * 1.2) return y;
  // The coast goes in and out a little, so that it is not a circle.
  const c = flat > 0.01 ? dx / flat : 1;
  const s = flat > 0.01 ? dz / flat : 0;
  const d = flat / (1 + (fbm(c * 1.6 + 20, s * 1.6 + 20, seed + 200, 2) - 0.5) * 0.3);
  const k = 1 - step(l.radius * 0.92, l.radius + l.foot, d);
  if (k <= 0) return y;
  const back = -(dx * Math.cos(l.face) + dz * Math.sin(l.face)) / l.radius;
  const hill = l.hill * step(-0.1, 0.55, back) * (1 - step(0.5, 0.98, d / l.radius));
  const top = SHELF + hill * (0.55 + 0.9 * fbm(x * 0.22, z * 0.22, seed + 210, 3));
  return lerp(y, top, k);
}
const rise = (t: TerrainSpec, x: number, z: number) => fbm(x * 0.055, z * 0.055, t.seed + 9, 3);
/** 0 on the open sand of a reef, up to 1 on the raised rock where coral grows. */
export const mound = (t: TerrainSpec, x: number, z: number) => step(0.47, 0.58, rise(t, x, z));
function shape(t: TerrainSpec, x: number, z: number): number {
  const u = z / t.half; // 1 is the shallow side, -1 the deep side
  const big = fbm(x * 0.022 + 9, z * 0.022 - 4, t.seed, 4) - 0.5;
  const small = fbm(x * 0.12, z * 0.12, t.seed + 50, 3) - 0.5;
  const range = t.deep - t.shallow;
  let depth: number;
  switch (t.kind) {
    case 'reef': {
      const edge = u + big * 0.45;
      depth = lerp(t.deep, t.shallow, step(-0.62, 0.28, edge));
      const bommies = Math.max(0, rise(t, x, z) - 0.56) * 26;
      // Coral heads rise towards the surface but never break it.
      depth = Math.max(depth - bommies * step(-0.3, 0.2, edge), Math.min(depth, t.shallow * 0.55 + 1.2));
      break;
    }
    case 'shelf':
      depth = lerp(t.deep, t.shallow, step(-0.9, 0.95, u + big * 0.35));
      break;
    case 'shore':
      depth = lerp(t.deep, -1.4, step(-0.5, 1.05, u + big * 0.5)) - Math.max(0, big) * 1.5;
      break;
    case 'lagoon':
      depth = t.shallow + range * (0.4 - big * 1.1);
      break;
    case 'pinnacle': {
      const r = Math.hypot(x, z) / t.half + big * 0.3;
      depth = lerp(t.shallow, t.deep, step(0.05, 0.75, r));
      break;
    }
    case 'cavern':
      depth = t.shallow + range * (0.55 + big * 0.9);
      break;
    case 'ridge': {
      const r = Math.abs(x) / t.half + big * 0.4;
      depth = lerp(t.shallow, t.deep, step(0.06, 0.7, r));
      break;
    }
    default:
      depth = t.deep - range * (0.25 + big * 0.8);
  }
  return -depth + small * (t.kind === 'reef' || t.kind === 'ridge' ? 2.2 : 1.1);
}

export function slopeAt(t: TerrainSpec, x: number, z: number) {
  const e = 0.8;
  const dx = seabed(t, x + e, z) - seabed(t, x - e, z);
  const dz = seabed(t, x, z + e) - seabed(t, x, z - e);
  return Math.hypot(dx, dz) / (2 * e);
}

export const SURFACE = 0;

/** Slides a swimmer back out to where the water is deep enough for it, because nobody swims up onto the land. */
function ashore(t: TerrainSpec, l: Land, pos: Vec3, radius: number): boolean {
  const dx = pos.x - l.x;
  const dz = pos.z - l.z;
  let d = Math.hypot(dx, dz);
  const most = (l.radius + l.foot) * 1.2;
  if (d > most) return false;
  const c = d > 0.01 ? dx / d : Math.cos(l.face);
  const s = d > 0.01 ? dz / d : Math.sin(l.face);
  let moved = false;
  while (d < most && seabed(t, l.x + c * d, l.z + s * d) + radius > SURFACE) {
    d += 0.2;
    moved = true;
  }
  if (moved) {
    pos.x = l.x + c * d;
    pos.z = l.z + s * d;
  }
  return moved;
}

/** Under the edge of a rock wall by more than this, in metres, a body is pushed out from it and not up to the top. */
const WALL = 3;
function aside(t: TerrainSpec, [x, z]: [number, number, number, number], pos: Vec3, radius: number): boolean {
  const dx = pos.x - x;
  const dz = pos.z - z;
  let d = Math.hypot(dx, dz);
  const c = d > 0.01 ? dx / d : 1;
  const s = d > 0.01 ? dz / d : 0;
  let moved = false;
  while (d < t.half && seabed(t, x + c * d, z + s * d) + radius > pos.y + WALL) {
    d += 0.2;
    moved = true;
  }
  if (moved) {
    pos.x = x + c * d;
    pos.z = z + s * d;
  }
  return moved;
}

/** Keeps a body above the seabed, inside the area, below the surface and outside solid rocks. */
export function confine(
  t: TerrainSpec,
  solids: Solid[],
  pos: Vec3,
  vel: Vec3 | null,
  radius: number,
  ceiling = SURFACE,
): boolean {
  let touched = false;
  const edge = t.half - radius - 2;
  for (const k of ['x', 'z'] as const) {
    if (Math.abs(pos[k]) > edge) {
      pos[k] = Math.sign(pos[k]) * edge;
      if (vel) vel[k] = 0;
      touched = true;
    }
  }
  for (const s of solids) {
    const d = dist(pos, s.pos);
    const min = s.radius + radius;
    if (d < min) {
      const k = d > 1e-4 ? min / d : 0;
      if (k === 0) pos.y = s.pos.y + min;
      else {
        pos.x = s.pos.x + (pos.x - s.pos.x) * k;
        pos.y = s.pos.y + (pos.y - s.pos.y) * k;
        pos.z = s.pos.z + (pos.z - s.pos.z) * k;
      }
      touched = true;
    }
  }
  if (pos.y > ceiling) {
    pos.y = ceiling;
    if (vel) vel.y = Math.min(0, vel.y);
  }
  if (t.land && ashore(t, t.land, pos, radius)) touched = true;
  for (const p of t.pads ?? [])
    if (
      p[3] > pos.y + WALL &&
      Math.hypot(pos.x - p[0], pos.z - p[1]) < p[2] * 1.7 &&
      aside(t, p, pos, radius)
    )
      touched = true;
  const floor = seabed(t, pos.x, pos.z) + radius;
  if (pos.y < floor) {
    pos.y = floor;
    if (vel) vel.y = Math.max(0, vel.y);
    touched = true;
  }
  return touched;
}

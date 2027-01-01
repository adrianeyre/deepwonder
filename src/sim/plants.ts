import { rng } from './math';
import { mound, seabed, slopeAt, type TerrainSpec } from './terrain';

/** How one kind of coral, plant or rock grows. Sizes are in metres. */
export interface Growth {
  size: [number, number];
  /** How deep it sits in the seabed, as a part of its size. */
  sink?: number;
  tilt?: number;
  tint?: string[];
  up?: 'surface' | 'ceiling';
}
export interface Plant {
  x: number;
  y: number;
  z: number;
  size: number;
  /** How much wider than its size it is, along each side. */
  wide: [number, number];
  tilt: number;
  turn: number;
  tint: string;
  shade: number;
  bleached: boolean;
}
/** Mangroves have their own entry, because animals shelter among their roots. */
export const MANGROVE: Growth = { size: [3.4, 5.5] };
/** So do the plants and corals that animals graze on. Their places depend on all of these numbers. */
export const GRAZED = {
  staghorn: { size: [0.7, 1.9], sink: 0.1, tint: ['#ffffff', '#f3e3bd', '#dfe6c4', '#d9dcf2'] },
  staghorn2: { size: [0.6, 1.8], sink: 0.1 },
  brain: { size: [0.7, 1.8], sink: 0.25, tint: ['#d9e0b0', '#e8d2a0', '#c9d8a8'] },
  table: { size: [1.2, 3], sink: 0.05, tint: ['#ffffff', '#f0e0c2', '#d3dcc6'] },
  pavona: { size: [0.9, 2.4], sink: 0.2 },
  seagrass: { size: [0.35, 0.8] },
} satisfies Record<string, Growth>;
/** What each kind of grazing animal can eat from. */
export const PASTURES: Record<'seagrass' | 'coral', (keyof typeof GRAZED)[]> = {
  seagrass: ['seagrass'],
  coral: ['staghorn', 'staghorn2', 'brain', 'table', 'pavona'],
};
/**
 * An open place at the edge of each coral, where a fish can eat from it without swimming through the ones beside
 * it. Corals in the middle of a thicket have none.
 */
export function edges(corals: Plant[]): (Plant & { stand?: { x: number; z: number } })[] {
  return corals.map((c) => {
    const close = corals.filter((o) => o !== c && Math.abs(o.x - c.x) < 5 && Math.abs(o.z - c.z) < 5);
    const away = c.size * 0.6 + 0.25;
    for (let i = 0; i < 8; i++) {
      const angle = c.turn + (i * Math.PI) / 4;
      const stand = { x: c.x + Math.cos(angle) * away, z: c.z + Math.sin(angle) * away };
      if (close.every((o) => Math.hypot(o.x - stand.x, o.z - stand.z) > o.size * 0.6 + 0.25))
        return { ...c, stand };
    }
    return c;
  });
}
/** Corals and sponges need something hard to grow on. */
const ON_ROCK = /^(staghorn|brain|table|pavona|organpipe|soft|fan|sponge|anemone$|clamrock)/;
/** How likely a patch is to start here: corals gather on the raised rock, and seagrass on the sand between. */
function suits(t: TerrainSpec, kind: string, x: number, z: number): number {
  if (t.kind !== 'reef') return 1;
  if (ON_ROCK.test(kind)) return 0.06 + 0.94 * mound(t, x, z);
  return kind === 'seagrass' ? 1 - 0.95 * mound(t, x, z) : 1;
}

/**
 * Where every plant of one kind stands. The same Dive Site always gives the same places, and fewer plants
 * are the first ones of the same list, so the picture and the animals agree at every level of detail.
 */
export function plants(
  t: TerrainSpec,
  kind: string,
  grow: Growth,
  o: {
    /** How many are wanted. */
    count: number;
    /** Gathers them in larger patches. */
    many: boolean;
    depth: [number, number];
    bleached?: number;
    /** Nothing grows taller than this, in metres. */
    tallest?: number;
    keep?: (x: number, z: number, size: number) => boolean;
    /** Gives kinds with similar names places of their own. */
    seed?: number;
    /** Keeps large ones this far from each other, as a part of their sizes. */
    apart?: number;
    /** What it grows on, for a kind that is not in the list above. */
    on?: 'rock' | 'sand';
  },
): Plant[] {
  const r = rng(t.seed + kind.length * 131 + kind.charCodeAt(0) * 7 + (o.seed ?? 0));
  const out: Plant[] = [];
  const { size } = grow;
  // Living things gather in patches, as they do on a real reef.
  const each = kind === 'kelp' || kind === 'flooded' || kind === 'mangrove' ? 4 : o.many ? 11 : 1;
  const [min, max] = o.depth;
  let cx = 0;
  let cz = 0;
  let left = 0;
  // A single landmark has to find its place, however narrow its depths are.
  const most = o.seed === undefined ? o.count * 40 : Math.max(20_000, o.count * 40);
  for (let tries = 0; out.length < o.count && tries < most; tries++) {
    if (left <= 0) {
      cx = (r() * 2 - 1) * t.half * 1.05;
      cz = (r() * 2 - 1) * t.half * 1.05;
      const cy = -seabed(t, cx, cz);
      if (
        cy < min ||
        cy > max ||
        r() > suits(t, o.on === 'rock' ? 'fan' : o.on === 'sand' ? 'seagrass' : kind, cx, cz)
      )
        continue;
      left = Math.ceil(each * (0.4 + r()));
    }
    left--;
    const spread = each === 1 ? 0 : 1.2 + size[1] * 1.5 + (each === 4 ? 5 : 0);
    const angle = r() * Math.PI * 2;
    const away = Math.sqrt(r()) * spread * 1.4;
    const x = cx + Math.cos(angle) * away;
    const z = cz + Math.sin(angle) * away;
    const floor = seabed(t, x, z);
    if (-floor < min - 1 || -floor > max + 1) continue;
    if (slopeAt(t, x, z) > 1.3 && kind !== 'fan' && kind !== 'rock') continue;
    let s = size[0] + (size[1] - size[0]) * r() ** 1.6;
    if (o.tallest) s = Math.min(s, o.tallest);
    let y = floor - s * (grow.sink ?? 0.02);
    if (kind === 'kelp') {
      s = -floor * (0.95 + r() * 0.12);
      y = floor;
    } else if (grow.up === 'surface') y = -0.05;
    else if (grow.up === 'ceiling') y = -0.4 - s * 0.45;
    const tilt = (grow.tilt ?? 0.12) * (r() - 0.5) * 2;
    const turn = r() * Math.PI * 2;
    const wide: [number, number] = kind === 'kelp' ? [1, 1] : [0.9 + r() * 0.2, 0.9 + r() * 0.2];
    const tint = grow.tint ? grow.tint[Math.floor(r() * grow.tint.length)] : '#ffffff';
    const shade = 0.85 + r() * 0.3;
    const pale = o.bleached ?? 0;
    const bleached = pale > 0 && /staghorn|brain|table|pavona|soft/.test(kind) && r() < pale;
    if (o.keep && !o.keep(x, z, s)) continue;
    if (o.apart && out.some((q) => Math.hypot(q.x - x, q.z - z) < ((q.size + s) / 2) * o.apart!)) continue;
    out.push({ x, y, z, size: s, wide, tilt, turn, tint, shade, bleached });
  }
  return out;
}

/** How many plants of a kind are drawn. Kinds with a few large ones are never thinned out. */
export const howMany = (count: number, density: number, thick: number) =>
  Math.round(count * (count > 40 ? density * thick : 1.5));

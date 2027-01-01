import { rng, v3, type Vec3 } from '../sim/math';
import { seabed, slopeAt } from '../sim/terrain';
import type { Dive } from './dive';

/** A small animal that lives alongside a Creature, and the Creature it stays with. */
export interface Partner {
  id: string;
  host: string;
  size: number;
  /** How many live with each host, and how many hosts have them. */
  each: number;
  hosts: number;
  /** clean: darts about. ride: holds on underneath. shell: sits on top. home: the host lives in it. */
  how: 'clean' | 'ride' | 'shell' | 'home';
}
export const PARTNERS: Record<string, Partner[]> = {
  reef: [
    { id: 'cleaner-wrasse', host: 'parrotfish', size: 0.1, each: 2, hosts: 3, how: 'clean' },
    { id: 'host-anemone', host: 'clownfish', size: 1, each: 1, hosts: 99, how: 'home' },
  ],
  rockpools: [{ id: 'cloak-anemone', host: 'hermit-crab', size: 0.012, each: 1, hosts: 4, how: 'shell' }],
  seamount: [{ id: 'remora', host: 'whale-shark', size: 0.6, each: 3, hosts: 1, how: 'ride' }],
};
/** Dive Sites where a goby and a snapping shrimp share a burrow. */
const BURROWS: Record<string, number> = { reef: 6 };
export const GOBY = 'shrimp-goby';
export const SHRIMP = 'snapping-shrimp';

/** Everything that lives alongside a Creature here, although it cannot be Scanned. `there` says which Creatures came. */
export const partnersAt = (site: string, there: (host: string) => boolean = () => true) => [
  ...(PARTNERS[site] ?? []).filter((p) => there(p.host)).map((p) => p.id),
  ...(BURROWS[site] ? [GOBY, SHRIMP] : []),
];

/** Level sand in shallow water, spread out from where a Dive starts. */
export function burrows(dive: Dive): Vec3[] {
  const t = dive.site.terrain;
  const r = rng(t.seed * 3 + 11);
  const out: Vec3[] = [];
  const want = BURROWS[dive.site.id] ?? 0;
  for (let i = 0; i < 900 && out.length < want; i++) {
    const away = 5 + (i / 900) * t.half * 0.9;
    const angle = r() * Math.PI * 2;
    const x = Math.cos(angle) * away;
    const z = dive.startZ + Math.sin(angle) * away;
    if (Math.max(Math.abs(x), Math.abs(z)) > t.half - 10) continue;
    const y = seabed(t, x, z);
    const clear =
      out.every((o) => Math.hypot(o.x - x, o.z - z) > 9) &&
      dive.env.solids.every((s) => Math.hypot(s.pos.x - x, s.pos.z - z) > s.radius + 1);
    if (clear && y < -3 && y > -22 && slopeAt(t, x, z) < 0.45) out.push(v3(x, y, z));
  }
  return out;
}
/** The goby warns the shrimp when something large comes close, and both go inside. */
export const BURROW_SHY = 1.6;

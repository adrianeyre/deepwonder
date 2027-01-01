import sizesJson from '../../content/cast-sizes.json';
import { creaturesAt, mission, site as siteOf, type Creature } from '../content';
import { animalsHere } from '../content/life';
import type { LifeAnimal } from '../content/schema';
import { hashString, rng } from '../sim/math';
import { PARTNERS } from './partners';
import { isHere } from './presence';
import type { DivePlan } from './store';

export interface CastOptions {
  /** Which Dive this is. Another number gives another choice, and the same number always gives the same one. */
  turn: number;
  scanned: Iterable<string>;
  /** Animals that the current Mission needs. They are always there. */
  needed?: readonly string[];
  /** With no connection, only what this device has saved can be shown. */
  saved?: ReadonlySet<string>;
  /** How many kinds, when it is not what the Dive Site says. The size check uses it. */
  size?: number;
  /** Whether animals that are not seen on every Dive can come on this one. */
  rareSights?: boolean;
}
export interface Cast {
  creatures: Creature[];
  life: LifeAnimal[];
}
/** What each animal takes to download, in MB, at a Dive Site that has a budget. */
const SIZES: Record<string, number> = sizesJson;
/** How likely an animal is to be chosen. Nothing in the game says so, and nothing is ever lost by waiting (ADR 0007). */
const LIKELY = { new: 3, scanned: 1.5, life: 1 };

/** The Creatures that the chosen Mission asks for by name. */
export const neededBy = (id: string | null | undefined) =>
  (id ? (mission(id)?.goals ?? []) : []).flatMap((g) => (g.creature ? [g.creature] : []));

/** Animals that live together, so that they are chosen together or not at all. */
function groups(ids: string[], pairs: [string, string][]) {
  const of = new Map(ids.map((id) => [id, [id]]));
  for (const [a, b] of pairs) {
    const x = of.get(a);
    const y = of.get(b);
    if (!x || !y || x === y) continue;
    x.push(...y);
    for (const id of y) of.set(id, x);
  }
  return [...new Set(of.values())];
}

/**
 * The animals of one Dive (ADR 0025). A Dive Site with many kinds shows some of them each time, so that a Dive is not
 * too large to download or too much to draw. Which animals can be there at all still follows the time, season and tide.
 */
export function chooseCast(
  siteId: string,
  plan: Pick<DivePlan, 'time' | 'season' | 'tide'>,
  o: CastOptions,
): Cast {
  const kept = (id: string) => !o.saved || o.saved.has(id);
  const needed = new Set(o.needed);
  const creatures = creaturesAt(siteId).filter(
    (c) => isHere(c, plan) && kept(c.id) && (!c.behaviour.rare || o.rareSights !== false || needed.has(c.id)),
  );
  const life = animalsHere(siteId, plan).filter((l) => kept(l.id));
  const size = o.size ?? siteOf(siteId).cast ?? Infinity;
  const budget = (o.size === undefined && siteOf(siteId).castMB) || Infinity;
  const weigh = (ids: string[]) => ids.reduce((n, id) => n + (SIZES[id] ?? 0), 0);
  const every = [...creatures, ...life].map((c) => c.id);
  if (every.length <= size && weigh(every) <= budget) return { creatures, life };

  const scanned = new Set(o.scanned);
  const likely = new Map<string, number>([
    ...life.map((l): [string, number] => [l.id, LIKELY.life]),
    ...creatures.map((c): [string, number] => [c.id, scanned.has(c.id) ? LIKELY.scanned : LIKELY.new]),
  ]);
  const together = groups(
    [...likely.keys()],
    [
      ...life.flatMap((l) => (l.with ?? []).map((w): [string, string] => [l.id, w])),
      ...(PARTNERS[siteId] ?? []).map((p): [string, string] => [p.id, p.host]),
    ],
  );
  // Each group draws a number, and likelier ones draw better numbers. What the Mission needs always comes first.
  const r = rng(hashString(`${siteId} ${o.turn}`));
  const order = together
    .map((ids) => ({
      ids,
      draw: ids.some((id) => needed.has(id))
        ? Infinity
        : r() ** (1 / Math.max(...ids.map((id) => likely.get(id)!))),
    }))
    .sort((a, b) => b.draw - a.draw);
  const cast = new Set<string>();
  const fits = (ids: string[]) => cast.size + ids.length <= size && weigh([...cast]) + weigh(ids) <= budget;
  for (const { ids, draw } of order) if (draw === Infinity || fits(ids)) for (const id of ids) cast.add(id);
  return {
    creatures: creatures.filter((c) => cast.has(c.id)),
    life: life.filter((l) => cast.has(l.id)),
  };
}

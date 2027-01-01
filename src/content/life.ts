import type { Life, LifeAnimal, LifeThing } from './schema';
import type { DivePlan } from '../game/store';
import { isHere } from '../game/presence';
import { CREATURES } from './index';

type Module = { default: Life[] };
export const EVERY_LIFE: readonly Life[] = Object.values(
  import.meta.glob('../../content/life/*.json', { eager: true }),
).flatMap((m) => (m as Module).default);
const pages = new Set(CREATURES.map((c) => c.id));
/** Animals that came after the others as Creatures. Badges that somebody earned before do not count them. */
export const LATER: ReadonlySet<string> = new Set(EVERY_LIFE.map((l) => l.id).filter((id) => pages.has(id)));
const ALL = EVERY_LIFE.filter((l) => !pages.has(l.id));
/**
 * Supporting Life: animals, plants, corals and landmarks that make a Dive Site believable. None of them can be
 * Scanned, and none has a page. An animal whose page has been checked is a Creature, and is
 * left out here.
 */
export const LIFE: readonly Life[] = ALL;
const byId = new Map(ALL.map((l) => [l.id, l]));
export const lifeOf = (id: string) => byId.get(id);
export const animalsAt = (site: string) =>
  ALL.filter((l): l is LifeAnimal => l.kind === 'animal' && l.site === site);
export const thingsAt = (site: string) =>
  ALL.filter((l): l is LifeThing => l.kind === 'thing' && l.site === site);
/** What stands or hangs on the Boat. It belongs to no Dive Site. */
export const BOAT = 'boat';
/** The animals that can be met at a Dive Site at this time of day, season and tide. */
export const animalsHere = (site: string, when: Pick<DivePlan, 'time' | 'season' | 'tide'>) =>
  animalsAt(site).filter((l) => isHere(l, when));
/** How many of a thing stand at its Dive Site. Large groups are thinned out on slow devices, and single ones never. */
export const thingCount = (l: LifeThing, density: number) =>
  l.count > 40 ? Math.round(l.count * Math.min(1, density)) : l.count;

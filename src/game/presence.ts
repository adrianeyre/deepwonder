import type { Creature } from '../content';
import type { DivePlan } from './store';

type When = Pick<DivePlan, 'time' | 'season' | 'tide'>;

/** Whether a Creature can be met on a Dive at this time of day, season and tide. */
export function isHere(c: Pick<Creature, 'behaviour'>, w: When) {
  const b = c.behaviour;
  return (
    (!b.when || b.when === w.time) &&
    (!b.seasons || b.seasons.includes(w.season)) &&
    (!b.tide || b.tide === (w.tide ?? 'low'))
  );
}
/** How a Creature behaves at this time of day. */
export function behaviourAt(c: Pick<Creature, 'behaviour'>, time: DivePlan['time']) {
  const { night, ...day } = c.behaviour;
  return time === 'night' ? { ...day, ...night } : day;
}

export interface Change {
  creature: Creature;
  state: 'away' | 'asleep' | 'different';
  /** The sourced reason. */
  why: NonNullable<Creature['night']>;
}
/** What is different from an ordinary day at a Dive Site, so that nobody searches for an animal that is not there. */
export function changes(list: Creature[], w: When): Change[] {
  return list.flatMap((c): Change[] => {
    const b = c.behaviour;
    if (c.season && b.seasons && !b.seasons.includes(w.season))
      return [{ creature: c, state: 'away', why: c.season }];
    if (!c.night) return [];
    if (b.when && b.when !== w.time) return [{ creature: c, state: 'away', why: c.night }];
    if (w.time !== 'night') return [];
    return [{ creature: c, state: b.night?.asleep ? 'asleep' : 'different', why: c.night }];
  });
}

import { CAPTAIN, CREATURES, MISSIONS } from '../content';
import { WORDS } from '../content/words';
import { EARNED, EARNED_KINDS, Gear, isUnlocked, keyOf } from './avatar';
import { BADGES, UPGRADES } from './progress';
import type { Profile } from './save';

const both = (a: string[], b: string[]) => [...new Set([...a, ...b])];
const ready = new WeakMap<Profile, Profile>();
/**
 * The same Player with everything open. It is only ever shown, and never saved, so real progress is still there
 * when everything is locked again. The same Profile always gives the same copy, so that pages do not draw again.
 */
export function withEverything(p: Profile): Profile {
  const known = ready.get(p);
  if (known) return known;
  const all: Profile = {
    ...p,
    points: Math.max(p.points, ...UPGRADES.map((u) => u.points)),
    scanned: both(
      p.scanned,
      CREATURES.map((c) => c.id),
    ),
    seen: both(
      p.seen,
      CREATURES.flatMap((c) => c.facts.filter((f) => f.behaviour).map((f) => `${c.id}:${f.id}`)),
    ),
    missionsDone: both(
      p.missionsDone,
      MISSIONS.map((m) => m.id),
    ),
    badges: both(
      p.badges,
      BADGES.map((b) => b.id),
    ),
    words: both(
      p.words,
      WORDS.map((w) => w.id),
    ),
    signals: both(
      p.signals,
      CAPTAIN.signals.map((s) => s.id),
    ),
    litterKinds: both(
      p.litterKinds,
      CAPTAIN.litter.map((l) => l.id),
    ),
    kept: both(
      p.kept,
      EARNED_KINDS.flatMap((kind) => EARNED[kind].map((i) => keyOf(kind, i.id))),
    ),
  };
  ready.set(p, all);
  return all;
}

/** Puts back anything that was only worn or painted while everything was unlocked. Colours stay as they are. */
export function onlyEarned(p: Profile): Profile {
  const look: Record<string, unknown> = { ...p.gear.look };
  const gear: Record<string, unknown> = { ...p.gear, look };
  let changed = false;
  for (const kind of EARNED_KINDS) {
    const starter = EARNED[kind][0].id;
    if (kind === 'paint' || kind === 'interior') {
      if (isUnlocked(p, kind, p.gear[kind])) continue;
      gear[kind] = starter;
    } else {
      if (isUnlocked(p, kind, p.gear.look[kind].id)) continue;
      look[kind] = { ...p.gear.look[kind], id: starter };
    }
    changed = true;
  }
  if (p.gear.look.patch && !p.badges.includes(p.gear.look.patch)) {
    look.patch = null;
    changed = true;
  }
  return changed ? { ...p, gear: Gear.parse(gear) } : p;
}

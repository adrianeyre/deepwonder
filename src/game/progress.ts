import { CREATURES, MISSIONS, SITES, has, mission, type Mission, type Site } from '../content';
import { LATER } from '../content/life';
import type { Doing } from '../sim/creatures';
import type { DepthRating } from '../sim/depth';
import { lessonRating } from './lesson';
import type { Profile } from './save';

/** Upgrades are earned from Missions and Scans, never bought and never lost. */
export const UPGRADES = [
  { id: 'lights', points: 3 },
  { id: 'rating-1000', points: 6 },
  { id: 'sonar', points: 9 },
  { id: 'rating-4000', points: 14 },
  { id: 'lights-2', points: 20 },
  { id: 'sonar-2', points: 26 },
] as const;
export type UpgradeId = (typeof UPGRADES)[number]['id'];

const SCANS_PER_POINT = 4;
export const totalPoints = (p: Profile) => p.points + Math.floor(p.scanned.length / SCANS_PER_POINT);
export const upgradesOf = (p: Profile): UpgradeId[] =>
  UPGRADES.filter((u) => totalPoints(p) >= u.points).map((u) => u.id);
export const nextUpgrade = (p: Profile) => UPGRADES.find((u) => totalPoints(p) < u.points) ?? null;
export function depthRating(p: Profile): DepthRating {
  const u = upgradesOf(p);
  return u.includes('rating-4000') ? 4000 : u.includes('rating-1000') ? 1000 : 200;
}
export const lightLevel = (p: Profile) => upgradesOf(p).filter((u) => u.startsWith('lights')).length;
export const sonarLevel = (p: Profile) => upgradesOf(p).filter((u) => u.startsWith('sonar')).length;
export const isOpen = (p: Profile, s: Site) => Math.max(depthRating(p), lessonRating(s)) >= s.needsRating;

/** Ranks count every kind of discovery. Nothing ever lowers them. */
export const RANKS = [0, 3, 8, 16, 28, 45, 70, 100, 150, 220] as const;
export const discoveries = (p: Profile) =>
  p.scanned.length +
  p.seen.length +
  p.missionsDone.length +
  p.badges.length +
  p.activities.length +
  p.signals.length;
export function rankOf(p: Profile) {
  const n = discoveries(p);
  let r = 0;
  while (r + 1 < RANKS.length && n >= RANKS[r + 1]) r++;
  return r;
}

export type BadgeKind = 'discovery' | 'learning' | 'conservation';
const ALL_BADGES: {
  id: string;
  kind: BadgeKind;
  /** False when this build does not have enough in it to earn the Badge. */
  can?: boolean;
  earned: (p: Profile) => boolean;
}[] = [
  { id: 'first-scan', kind: 'discovery', earned: (p) => p.scanned.length >= 1 },
  { id: 'ten-scans', kind: 'discovery', earned: (p) => p.scanned.length >= 10 },
  {
    id: 'fifty-scans',
    kind: 'discovery',
    can: CREATURES.length >= 50,
    earned: (p) => p.scanned.length >= 50,
  },
  { id: 'reef-guide', kind: 'discovery', earned: (p) => scannedAll(p, 'reef') },
  { id: 'polar-guide', kind: 'discovery', earned: (p) => scannedAll(p, 'antarctic') },
  { id: 'deep-guide', kind: 'discovery', earned: (p) => scannedAll(p, 'deep') },
  { id: 'patient-watcher', kind: 'discovery', earned: (p) => p.seen.length >= 10 },
  { id: 'world-traveller', kind: 'discovery', can: SITES.length >= 8, earned: (p) => p.visited.length >= 8 },
  {
    id: 'both-ways',
    kind: 'discovery',
    earned: (p) => (p.divesByWay.scuba ?? 0) > 0 && (p.divesByWay.submarine ?? 0) > 0,
  },
  { id: 'photographer', kind: 'discovery', earned: (p) => p.photoGoals.length >= 5 },
  { id: 'first-quiz', kind: 'learning', earned: (p) => p.quizzes >= 1 },
  { id: 'ten-quizzes', kind: 'learning', earned: (p) => p.quizzes >= 10 },
  { id: 'signaller', kind: 'learning', earned: (p) => p.signals.length >= 6 },
  { id: 'word-collector', kind: 'learning', can: has('F37'), earned: (p) => p.words.length >= 10 },
  { id: 'curious-mind', kind: 'learning', earned: (p) => p.activities.length >= 5 },
  { id: 'boat-scientist', kind: 'learning', earned: (p) => p.activities.length >= 25 },
  { id: 'first-clean-up', kind: 'conservation', earned: (p) => litterTotal(p) >= 1 },
  {
    id: 'clean-site',
    kind: 'conservation',
    earned: (p) => Object.values(p.litter).some((n) => n >= LITTER_GOAL),
  },
  { id: 'litter-expert', kind: 'conservation', earned: (p) => p.litterKinds.length >= 6 },
];
/** Only Badges that can be earned in this build. A promise that cannot be kept would be unkind. */
export const BADGES = ALL_BADGES.filter((b) => b.can !== false);
const scannedAll = (p: Profile, site: string) =>
  // Creatures that came later do not count, so that nobody loses a Badge that they have earned.
  CREATURES.filter(
    (c) => c.site === site && c.id !== 'giant-squid' && c.id !== 'bottlenose-dolphin' && !LATER.has(c.id),
  ).every((c) => p.scanned.includes(c.id));
export const litterTotal = (p: Profile) => Object.values(p.litter).reduce((a, b) => a + b, 0);
/** Collecting this many pieces makes a Dive Site visibly recover, for good. */
export const LITTER_GOAL = 8;

export const missionOpen = (p: Profile, m: Mission) => m.after.every((a) => p.missionsDone.includes(a));
export const missionsFor = (p: Profile, site?: string) =>
  MISSIONS.filter((m) => (!site || m.site === site) && missionOpen(p, m));

export type Deed =
  | { kind: 'scan' | 'photo'; creature: string; way: string }
  | { kind: 'behaviour'; creature: string; behaviour: Doing; way: string }
  | { kind: 'litter' | 'signal' | 'sonar'; way: string }
  | { kind: 'depth'; metres: number; way: string };

/** Counts something the Player did towards the current Mission. Returns the new profile fields, or null. */
export function credit(
  p: Profile,
  deed: Deed,
  siteId: string,
): { goals: number[]; finished: boolean } | null {
  const m = p.mission ? mission(p.mission) : undefined;
  if (!m || (m.site !== siteId && !m.goals.some((g) => g.creature))) return null;
  const now = m.goals.map((_, i) => p.goals[m.id]?.[i] ?? 0);
  let changed = false;
  m.goals.forEach((g, i) => {
    if (now[i] >= g.count || (g.way && g.way !== deed.way)) return;
    const hit =
      (g.kind === deed.kind &&
        (!('creature' in deed) || !g.creature || g.creature === deed.creature) &&
        (deed.kind !== 'behaviour' || g.behaviour === deed.behaviour)) ||
      (g.kind === 'scanAny' && deed.kind === 'scan');
    if (!hit) return;
    const next =
      deed.kind === 'depth' ? Math.min(g.count, Math.max(now[i], Math.floor(deed.metres))) : now[i] + 1;
    if (next !== now[i]) {
      now[i] = next;
      changed = true;
    }
  });
  return changed ? { goals: now, finished: m.goals.every((g, i) => now[i] >= g.count) } : null;
}

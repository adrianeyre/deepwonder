/** A reef with six kinds of living thing. Coral and seaweed are shares of the rock from 0 to 100; animals are counts. */
export interface Reef {
  coral: number;
  algae: number;
  graze: number;
  hunt: number;
  star: number;
  triton: number;
}
export const KINDS = ['coral', 'algae', 'graze', 'hunt', 'star', 'triton'] as const;
export type Kind = (typeof KINDS)[number];
export const START: Reef = { coral: 25, algae: 45, graze: 4, hunt: 0, star: 4, triton: 0 };
/** The most that one reef can hold, and how much each press adds. */
export const LIMIT: Reef = { coral: 90, algae: 90, graze: 40, hunt: 10, star: 24, triton: 10 };
export const ADD: Reef = { coral: 8, algae: 8, graze: 4, hunt: 1, star: 3, triton: 1 };

/** Moves the reef on by a part of a year. */
export function grow(r: Reef, dt: number): Reef {
  const room = Math.max(-0.2, 1 - (r.coral + r.algae) / 100);
  const eaten = (1.5 * r.graze * r.algae) / (r.algae + 12);
  const smother = Math.max(0, r.algae - 30) / 70;
  const next = {
    coral:
      r.coral +
      dt *
        (0.5 * r.coral * room + 0.4 - 0.5 * r.coral * smother - (0.75 * r.star * r.coral) / (r.coral + 12)),
    algae: r.algae + dt * (1.1 * r.algae * room + 2.5 + 0.25 * r.coral * smother - eaten),
    graze:
      r.graze + dt * r.graze * ((0.75 * r.algae) / (r.algae + 14) - 0.26 - 0.055 * r.hunt - r.graze * 0.007),
    hunt: r.hunt + dt * r.hunt * ((0.34 * r.graze) / (r.graze + 9) - 0.19),
    star:
      r.star + dt * r.star * ((0.62 * r.coral) / (r.coral + 25) - 0.24 - 0.11 * r.triton - r.star * 0.004),
    triton: r.triton + dt * r.triton * ((0.3 * r.star) / (r.star + 2.5) - 0.11),
  };
  for (const k of KINDS) {
    next[k] = Math.max(0, Math.min(LIMIT[k], next[k]));
    if (k !== 'coral' && k !== 'algae' && next[k] < 0.2) next[k] = 0;
  }
  return next;
}
export const year = (r: Reef) => {
  let q = r;
  for (let i = 0; i < 20; i++) q = grow(q, 0.05);
  return q;
};
/** What stands out most, so that the reason can be told. The first one that is true is used. */
export function reason(r: Reef, before: Reef) {
  if (r.algae > 45 && r.hunt > 3.4 && r.graze < 9) return 'wHunt';
  if (r.algae > 45) return 'wAlgae';
  if (r.star > 6 && r.star * 0.9 > r.triton * 3.5) return 'wStar';
  if (r.coral < 18) return 'little';
  if (r.graze < before.graze - 2.5 && r.algae < 12) return 'wGraze';
  if (r.hunt < before.hunt - 0.35 && r.hunt > 1.5) return 'wHungry';
  if (r.coral >= 32 && r.algae <= 38) return 'good';
  return 'slow';
}

import { dist, type Vec3 } from '../sim/math';

/**
 * Which animal light `n` should belong to. A light stays where it is while its animal is still among the nearest.
 * Otherwise it goes to the nearest animal that has no light.
 */
export function nextLamp(lamps: number[], n: number, agents: { pos: Vec3 }[], from: Vec3): number {
  const nearest: number[] = [];
  const most = Math.min(lamps.length, agents.length);
  const away = (i: number) => dist(agents[i].pos, from);
  for (let i = 0; i < agents.length; i++) {
    let k = nearest.length;
    while (k > 0 && away(nearest[k - 1]) > away(i)) k--;
    if (k < most) nearest.splice(k, 0, i);
    if (nearest.length > most) nearest.pop();
  }
  if (nearest.includes(lamps[n])) return lamps[n];
  const free = nearest.filter((i) => !lamps.some((l, k) => k !== n && l === i));
  return free[0] ?? lamps[n];
}

import { dist, wrapAngle, yawTo, type Vec3 } from './math';

export interface Echo {
  /** Radians from straight ahead. Positive is to the left. */
  bearing: number;
  distance: number;
  band: 'near' | 'middle' | 'far';
  above: -1 | 0 | 1;
  /** Only given once the Creature has been Scanned. */
  creature: string | null;
  /** The shape that a task asks for. It is always listed first. */
  target?: boolean;
}
export const SONAR_RANGE = [70, 110, 160];
export const SONAR_COOLDOWN = 4;

export function ping(
  eye: Vec3,
  yaw: number,
  things: { creature: string; pos: Vec3 }[],
  scanned: ReadonlySet<string>,
  range: number,
  /** Objects, which echo just as animals do. */
  shapes: { pos: Vec3; target: boolean }[] = [],
): Echo[] {
  const nearest = new Map<string, { d: number; pos: Vec3 }>();
  for (const t of things) {
    const d = dist(eye, t.pos);
    const seen = nearest.get(t.creature);
    if (d <= range && (!seen || d < seen.d)) nearest.set(t.creature, { d, pos: t.pos });
  }
  const echo = (creature: string | null, d: number, pos: Vec3): Echo => ({
    bearing: wrapAngle(yawTo(eye, pos) - yaw),
    distance: Math.round(d / 5) * 5,
    band: d < range / 4 ? 'near' : d < range * 0.6 ? 'middle' : 'far',
    above: (Math.abs(pos.y - eye.y) < 4 ? 0 : Math.sign(pos.y - eye.y)) as -1 | 0 | 1,
    creature,
  });
  return [
    ...[...nearest].map(([id, { d, pos }]) => echo(scanned.has(id) ? id : null, d, pos)),
    ...shapes
      .filter((s) => dist(eye, s.pos) <= range)
      .map((s) => ({ ...echo(null, dist(eye, s.pos), s.pos), ...(s.target ? { target: true } : {}) })),
  ].sort((a, b) => Number(!!b.target) - Number(!!a.target) || a.distance - b.distance);
}

/** A bearing in words, for captions and audio description. */
export function directionKey(bearing: number) {
  const a = Math.abs(bearing);
  if (a < 0.4) return 'ahead';
  if (a > 2.6) return 'behind';
  if (a < 1.1) return bearing > 0 ? 'aheadLeft' : 'aheadRight';
  return bearing > 0 ? 'left' : 'right';
}

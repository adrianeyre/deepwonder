import { clamp, dist, forwardOf, type Vec3 } from './math';

export const SCAN_SECONDS = 3;
/** Progress lost each second while looking away: a brief glance never starts again from nothing. */
const FADE = 0.35;

export interface Scannable {
  id: number;
  creature: string;
  pos: Vec3;
  size: number;
}
export interface ScanState {
  target: number | null;
  creature: string | null;
  progress: number;
}
export const noScan = (): ScanState => ({ target: null, creature: null, progress: 0 });

export const scanRange = (vessel: string, size: number) =>
  (vessel === 'submarine' ? 26 : 11) + Math.min(size * 2.2, 26);

/** Scores how well something is in view: 1 is dead centre, 0 or less is not in view. */
export function inView(eye: Vec3, yaw: number, pitch: number, o: Scannable, range: number, cone = 0.34) {
  const d = dist(eye, o.pos);
  if (d > range) return 0;
  if (d < 0.01) return 1;
  const f = forwardOf(yaw, pitch);
  const dot = ((o.pos.x - eye.x) * f.x + (o.pos.y - eye.y) * f.y + (o.pos.z - eye.z) * f.z) / d;
  const angle = Math.acos(clamp(dot, -1, 1));
  const allowed = cone + Math.atan2(o.size * 0.5, d);
  return 1 - angle / allowed;
}

/** One target at a time: the current target is kept while it stays in view, so it is clear which is Scanned. */
export function stepScan(
  s: ScanState,
  candidates: { item: Scannable; score: number }[],
  dt: number,
  speed = 1,
): string | null {
  let best: { item: Scannable; score: number } | null = null;
  for (const c of candidates) {
    if (c.score <= 0) continue;
    const bonus = c.item.id === s.target ? 0.35 : c.item.creature === s.creature ? 0.15 : 0;
    if (!best || c.score + bonus > best.score) best = { item: c.item, score: c.score + bonus };
  }
  if (!best) {
    s.progress = Math.max(0, s.progress - FADE * (dt / 1) * 0.5);
    if (s.progress === 0) {
      s.target = null;
      s.creature = null;
    }
    return null;
  }
  if (best.item.creature !== s.creature) s.progress = 0;
  s.target = best.item.id;
  s.creature = best.item.creature;
  s.progress = Math.min(1, s.progress + (dt / SCAN_SECONDS) * speed);
  return s.progress >= 1 ? best.item.creature : null;
}

import type { Quality } from '../game/store';

export interface Look3d {
  dpr: number;
  /** Fewer plants and rocks below 1. Never different models. */
  density: number;
  /** Above 1, detail drops sooner with distance. */
  bias: number;
  detail: number;
  specks: number;
  /** How many beams of sunlight come down through the water. */
  beams: number;
}
export const LEVELS: Record<Exclude<Quality, 'auto'>, Look3d> = {
  low: { dpr: 0.8, density: 0.45, bias: 2.1, detail: 0.3, specks: 350, beams: 10 },
  medium: { dpr: 1.15, density: 0.75, bias: 1.25, detail: 0.65, specks: 800, beams: 20 },
  high: { dpr: 1.75, density: 1, bias: 0.8, detail: 1, specks: 1400, beams: 30 },
};
export type Level3d = keyof typeof LEVELS;
/** The same three levels for a small scene in an activity. No level ever has fewer animals. */
export const SCENE_LEVELS: Record<
  Level3d,
  { dpr: number; ground: number; plants: number; bias: number; specks: number; beams: number }
> = {
  low: { dpr: LEVELS.low.dpr, ground: 0.2, plants: 0.5, bias: 2.6, specks: 200, beams: 10 },
  medium: { dpr: LEVELS.medium.dpr, ground: 0.45, plants: 0.8, bias: 1.5, specks: 350, beams: 18 },
  high: { dpr: LEVELS.high.dpr, ground: 0.7, plants: 1, bias: 1, specks: 500, beams: 26 },
};
/** A first guess, which the running frame rate then corrects. */
export function guess(): Level3d {
  if (typeof navigator === 'undefined') return 'medium';
  const touch = navigator.maxTouchPoints > 1;
  return touch || (navigator.hardwareConcurrency ?? 4) <= 4 ? 'low' : 'medium';
}

/** Frames each second that a laptop and a tablet have to reach (PRD section 13). */
export const targetRate = (touch: boolean) => (touch ? 30 : 60);
/**
 * The next level for a measured frame rate, or the same one. It goes down when the target is clearly missed, and
 * up only when the device keeps up easily and has not had to go down before, so it never swings back and forth.
 */
export function adapt(level: Level3d, fps: number, target: number, dropped: boolean): Level3d {
  if (fps < target * 0.85) return level === 'high' ? 'medium' : 'low';
  // A screen seldom shows more than 60 frames, so "easily" for a laptop is close to its target.
  const easy = target >= 60 ? 57 : target * 1.6;
  if (fps > easy && !dropped) return level === 'low' ? 'medium' : 'high';
  return level;
}

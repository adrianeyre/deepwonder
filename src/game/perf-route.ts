import type { Level3d } from '../world/quality';

/** The Dive Site of the test route. The guided autopilot visits the same Creatures there in the same order. */
export const ROUTE_SITE = 'reef';
/** Seconds that pass before measuring, while models load, and seconds measured. */
export const WARM_UP = 8;
export const MEASURED = 30;

export interface RouteResult {
  when: string;
  quality: Level3d | 'auto';
  screen: string;
  fps: number;
  /** The rate in the slowest hundredth of all frames. */
  low: number;
}

/** Turns the milliseconds that each frame took into rates. */
export function rates(times: number[]): { fps: number; low: number } {
  if (!times.length) return { fps: 0, low: 0 };
  const sorted = [...times].sort((a, b) => a - b);
  const mean = sorted.reduce((a, b) => a + b, 0) / sorted.length;
  const slow = sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.99))];
  return { fps: Math.round(10000 / mean) / 10, low: Math.round(10000 / slow) / 10 };
}

/** How a result compares with the one before it, in words. Results at another quality or size are not compared. */
export function compared(now: RouteResult, before: RouteResult | null): string {
  if (!before || before.quality !== now.quality || before.screen !== now.screen || !before.fps) return '';
  const change = Math.round((now.fps / before.fps - 1) * 100);
  return `${change > 0 ? '+' : ''}${change}% since ${before.when.slice(0, 10)}`;
}

const KEY = 'deepwonder-perf';
/** Kept only on this device, and only when a tester runs the route. */
export function lastResult(): RouteResult | null {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? 'null') as RouteResult | null;
  } catch {
    return null;
  }
}
export function keepResult(r: RouteResult) {
  try {
    localStorage.setItem(KEY, JSON.stringify(r));
  } catch {
    // Private windows cannot keep it. The result is still on the screen.
  }
}

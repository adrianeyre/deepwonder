import { create } from 'zustand';

/** Where a window is, in pixels. A height of null fits what is inside. */
export interface Box {
  x: number;
  y: number;
  w: number;
  h: number | null;
}
export interface Room {
  w: number;
  h: number;
}
export interface Placed {
  box?: Box;
  /** Fills the whole space. */
  big?: boolean;
  /** Only its title shows. */
  small?: boolean;
}
/** The first screen, ordinary pages and wide pages each remember their own place. */
export const KINDS = ['title', 'page', 'wide'] as const;
export type Kind = (typeof KINDS)[number];

export const LEAST = { w: 340, h: 260 };
/** The space that is always left around a window. */
export const EDGE = 8;

const between = (n: number, low: number, high: number) => Math.max(low, Math.min(n, Math.max(low, high)));
/** Keeps a window whole and in sight, even when it was placed on a larger screen. */
export function fit(b: Box, room: Room): Box {
  const w = between(b.w, Math.min(LEAST.w, room.w - EDGE * 2), room.w - EDGE * 2);
  const h = b.h === null ? null : between(b.h, Math.min(LEAST.h, room.h - EDGE * 2), room.h - EDGE * 2);
  return {
    x: between(b.x, EDGE, room.w - w - EDGE),
    y: between(b.y, EDGE, room.h - (h ?? LEAST.h) - EDGE),
    w,
    h,
  };
}
export const whole = (room: Room): Box => ({
  x: EDGE,
  y: EDGE,
  w: room.w - EDGE * 2,
  h: room.h - EDGE * 2,
});

const KEY = 'deepwonder-windows';
const finite = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n);
/** Reads what was saved. Anything that does not make sense is left out. */
export function parse(raw: string | null): Record<Kind, Placed> {
  const out: Record<Kind, Placed> = { title: {}, page: {}, wide: {} };
  try {
    const d = JSON.parse(raw ?? '{}') as Partial<Record<Kind, Placed>> | null;
    for (const k of KINDS) {
      const p = d?.[k];
      if (!p) continue;
      const b = p.box;
      if (b && finite(b.x) && finite(b.y) && finite(b.w) && (b.h === null || finite(b.h)))
        out[k].box = { x: b.x, y: b.y, w: b.w, h: b.h };
      if (p.big === true) out[k].big = true;
      if (p.small === true && k === 'title') out[k].small = true;
    }
  } catch {
    // Every window opens in its usual place.
  }
  return out;
}
const load = () => {
  try {
    return parse(localStorage.getItem(KEY));
  } catch {
    return parse(null);
  }
};

export const useWindows = create<Record<Kind, Placed>>(load);

export const isMoved = (s: Record<Kind, Placed>) => KINDS.some((k) => !!(s[k].box ?? s[k].big ?? s[k].small));
/** Saved apart from progress, so that a change here can never put progress at risk. */
function save() {
  const s = useWindows.getState();
  try {
    if (!isMoved(s)) localStorage.removeItem(KEY);
    // A page that was made small opens at its usual size the next time.
    else
      localStorage.setItem(
        KEY,
        JSON.stringify({
          title: s.title,
          page: { ...s.page, small: undefined },
          wide: { ...s.wide, small: undefined },
        }),
      );
  } catch {
    // It still works until the page is closed.
  }
}
export function place(kind: Kind, change: Placed, keep = true) {
  useWindows.setState((s) => ({ [kind]: { ...s[kind], ...change } }));
  if (keep) save();
}
export function resetWindows() {
  useWindows.setState({ title: {}, page: {}, wide: {} });
  save();
}
/** A page that somebody asks for is never still small from the time before. */
export function openWindows() {
  const s = useWindows.getState();
  for (const k of ['page', 'wide'] as const) if (s[k].small) place(k, { small: false });
}

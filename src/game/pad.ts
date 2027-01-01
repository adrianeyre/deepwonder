import { useSyncExternalStore } from 'react';
import { has } from '../content/release';

export type PadKind = 'xbox' | 'playstation' | 'nintendo';
/** What is printed on each button. Browsers number buttons by their place, so the names depend on the maker. */
const NAMES: Record<PadKind, string[]> = {
  xbox: ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Menu', 'LS', 'RS', '↑', '↓', '←', '→'],
  playstation: [
    '✕',
    '○',
    '□',
    '△',
    'L1',
    'R1',
    'L2',
    'R2',
    'Create',
    'Options',
    'L3',
    'R3',
    '↑',
    '↓',
    '←',
    '→',
  ],
  nintendo: ['B', 'A', 'Y', 'X', 'L', 'R', 'ZL', 'ZR', '−', '+', 'LS', 'RS', '↑', '↓', '←', '→'],
};
export const padName = (i: number, kind: PadKind = 'xbox') => NAMES[kind][i] ?? String(i + 1);
export function kindOf(id: string): PadKind {
  if (/054c|playstation|dualsense|dualshock/i.test(id)) return 'playstation';
  if (/057e|nintendo|switch pro|joy-?con/i.test(id)) return 'nintendo';
  return 'xbox';
}
/** The triggers always go up and down, and Menu always opens the settings, so an action cannot take them. */
export const FIXED_BUTTONS: readonly number[] = [6, 7, 9];
export const ZOOM_BUTTON = 10;

/** The gamepad to listen to. One with the standard layout comes first, because its buttons are known. */
export function findPad(): Gamepad | null {
  if (!has('F193')) return null;
  const list = [...(globalThis.navigator?.getGamepads?.() ?? [])].filter((g) => g?.connected);
  return list.find((g) => g!.mapping === 'standard') ?? list[0] ?? null;
}
const watch = (f: () => void) => {
  window.addEventListener('gamepadconnected', f);
  window.addEventListener('gamepaddisconnected', f);
  return () => {
    window.removeEventListener('gamepadconnected', f);
    window.removeEventListener('gamepaddisconnected', f);
  };
};
/** The kind of gamepad that is plugged in, or null. Prompts on the screen follow it. */
export const usePad = () =>
  useSyncExternalStore(watch, () => {
    const g = findPad();
    return g ? kindOf(g.id) : null;
  });

/** On while a page waits for a new key or button. Nothing else may use that press. */
export const listening = { on: false };

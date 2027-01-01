import { listening } from '../game/pad';
import { toggleUnlocked, useGame } from '../game/store';

/** Shift and the ` key. Keyboards disagree about its code and about what it types with Shift, so either will do. */
const isUnlockKey = (e: KeyboardEvent) =>
  e.shiftKey && (e.code === 'Backquote' || ['~', '`', '¬'].includes(e.key));

function press(e: KeyboardEvent) {
  if (!isUnlockKey(e) || e.repeat || e.ctrlKey || e.metaKey || e.altKey || listening.on) return;
  if ((e.target as HTMLElement).closest?.('input, textarea, [contenteditable]')) return;
  // A Player who has given this key another job keeps that job.
  const { keys, oneSwitch, switchKey } = useGame.getState().settings;
  if (Object.values(keys).includes(e.code) || (oneSwitch && switchKey === e.code)) return;
  e.preventDefault();
  toggleUnlocked();
}
export function listenUnlock() {
  window.addEventListener('keydown', press);
  return () => window.removeEventListener('keydown', press);
}

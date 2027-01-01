import type { ComponentType } from 'react';
import { has, type Text } from '../content';

export interface ActivityInfo {
  id: string;
  group: string;
  title: Text;
  about: Text;
  /** Opened from somewhere else, so it is left out of the list. */
  hidden?: boolean;
}
const lists = import.meta.glob<{ default: ActivityInfo[] }>('../../content/activity-lists/*.json', {
  eager: true,
});
export const ACTIVITIES: ActivityInfo[] = Object.values(lists)
  .flatMap((m) => m.default)
  .filter((a) => has(a.id))
  .sort((a, b) => Number(a.id.slice(1)) - Number(b.id.slice(1)));

/** What every activity is given. `data` is its own content file, and `arg` is what it was opened with. */
export interface ActivityProps {
  // Each activity gives its own content file a type.
  data: never;
  arg: string | null;
  /** Call this when the Player has finished. It is recorded once and never taken away. */
  finish: () => void;
}
const parts = import.meta.glob<{ default: ComponentType<ActivityProps> }>('./F*.tsx');
const content = import.meta.glob<{ default: unknown }>('../../content/activities/*.json');
export async function loadActivity(id: string) {
  const c = parts[`./${id}.tsx`];
  if (!c) throw new Error(`No activity ${id}`);
  const d = content[`../../content/activities/${id}.json`];
  const [m, data] = await Promise.all([c(), d?.()]);
  return { Part: m.default, data: data?.default as never };
}

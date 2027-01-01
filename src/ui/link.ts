import { SITES, creature, type Creature, type Site } from '../content';
import { ACTIVITIES, type ActivityInfo } from '../activities';
import { openPanel, setPlan, useGame } from '../game/store';
import { lesson, lessonWay } from '../game/lesson';
import { isPolicy } from './SiteFooter';

/** Classroom links look like #class=reef.F33 and hold nothing about any child. */
export const classLink = (site: string, topic: string) =>
  `${location.origin}${location.pathname}#class=${site}.${topic}`;
/** Pages for Grown-ups, and activities that are held back, are not something to send to a class. */
export const isTopic = (a: ActivityInfo) => a.group !== 'grownups' && !a.hidden;

export interface Lesson {
  site: Site;
  activity: string | null;
  creature: Creature | null;
}
/** Reads a classroom link. Gives null for anything that this game would not have made. */
export function readLesson(hash: string): Lesson | null {
  const m = /^#class=([a-z]{2,20})\.([A-Za-z0-9-]{1,40})$/.exec(hash);
  const site = m && SITES.find((s) => s.id === m[1]);
  if (!site) return null;
  if (m[2] === 'free') return { site, activity: null, creature: null };
  if (ACTIVITIES.some((a) => a.id === m[2] && isTopic(a))) return { site, activity: m[2], creature: null };
  const c = creature(m[2]);
  return c?.site === site.id ? { site, activity: null, creature: c } : null;
}

let off = () => {};
/** Anything unexpected in the address is ignored, and the normal first screen opens. */
export function readLink() {
  // The pages about Creatures and Dive Sites have no windows of their own, so their footers link to these.
  const policy = /^#open=([a-z]{2,20})$/.exec(location.hash)?.[1] ?? null;
  if (isPolicy(policy)) openPanel('policy', policy);
  off();
  const l = readLesson(location.hash);
  lesson.site = l?.site.id ?? null;
  lesson.creature = l?.creature?.id ?? null;
  if (!l) return;
  setPlan({ site: l.site.id, way: lessonWay(l.site) });
  const open = () => {
    if (useGame.getState().screen !== 'boat') return;
    off();
    if (l.activity) openPanel('activity', l.activity);
    else openPanel('plan', l.site.id);
  };
  const stop = useGame.subscribe(open);
  off = () => {
    stop();
    off = () => {};
  };
  // A link can also arrive while the game is already open.
  open();
}

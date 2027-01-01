import { walkText } from './text';

const LOCKER = ['lockerParts', 'pose', 'mainColour', 'secondColour', 'pattern', 'noPatch'];
/** What the Logbook says in its own words, so that a page with nothing found on it can be heard too. */
export const LOGBOOK = [
  'factsReview',
  'fossilIdea',
  'interpretation',
  'litterHint',
  'noAvatarPhotos',
  'noPairs',
  'noTows',
  'noWords',
  'noWrecks',
  'nothingScanned',
  'pairsNote',
  'quizNeeds',
  'reconstruction',
  'scanFirst',
  'towsNote',
];
type Json = Record<string, unknown>;
/** Each Creature has a pack of its own, so that a Dive only loads the voices of its Cast. */
export const animalPack = (id: string) => `animal-${id}`;
/** How a line is given to the voice: difficult names are spelled as they sound, and numbers have no commas. */
export const asSpoken = (line: string, hints: Record<string, string>) =>
  Object.entries(hints)
    .reduce((a, [from, to]) => a.replaceAll(from, to), line)
    .replace(/(\d),(\d{3})/g, '$1$2');
/**
 * Every line that can be heard, by the pack that carries it. A pack loads with its Dive Site,
 * so that narration works offline there.
 */
export function spokenPacks(c: {
  creatures: Json[];
  sites: Json[];
  missions: Json[];
  captain: Json;
  describe: Record<string, string>;
  activities: Record<string, Json>;
  words: { word: string }[];
  lists: unknown;
  sounds: unknown;
  ui: Record<string, string>;
}): Record<string, string[]> {
  const packs: Record<string, Set<string>> = {};
  const add = (pack: string, lines: string[]) => {
    const p = (packs[pack] ??= new Set());
    // A text can be left empty on purpose. There is nothing to say, so there is nothing to record.
    for (const l of lines) if (l) p.add(l);
  };
  add('core', walkText(c.captain));
  // What an activity is about is read on its own page, so it travels with the activity.
  for (const l of (c.lists as Json[][]).flat()) add(`act-${l.id as string}`, walkText(l));
  add('sounds', walkText(c.sounds));
  add('core', Object.values(c.describe));
  add(
    'core',
    LOGBOOK.flatMap((k) => c.ui[k] ?? []),
  );
  for (const s of c.sites) {
    // Audio description says the names of places anywhere. The rest is read when a Dive is planned.
    add('core', [s.name as string]);
    add(s.id as string, walkText(s));
  }
  for (const k of c.creatures) add(animalPack(k.id as string), [k.name as string, ...walkText(k)]);
  for (const m of c.missions) add(m.site as string, walkText(m));
  for (const [id, a] of Object.entries(c.activities)) add(`act-${id}`, walkText(a));
  // Each word is recorded by itself too, because hearing it is the best guide to how to say it.
  add('words', [...c.words.map((w) => w.word), ...walkText(c.words)]);
  // The Locker reads out the name of every choice, and Badges can be worn as patches.
  add(
    'locker',
    Object.entries(c.ui)
      .filter(
        ([k]) => /^((av|colour|pattern|ready|locker|pose)-|badge-(?!.*-how$))/.test(k) || LOCKER.includes(k),
      )
      .map(([, v]) => v),
  );
  return Object.fromEntries(Object.entries(packs).map(([k, v]) => [k, [...v]]));
}

import type { Creature, Fact, Mission, Site, Source, Text } from './schema';
import { textKey } from './key';
import { creatureRelease, upTo, waits } from './release';
import uiJson from '../../content/ui.json';
import captainJson from '../../content/captain.json';

type Module<T> = { default: T };
const all = <T>(m: Record<string, unknown>) => Object.values(m).map((x) => (x as Module<T>).default);

// The build has already checked these files against the schema.
// Everything here is limited to the releases that this build shows. The rest of the game asks no further.
export const SITES = all<Site>(import.meta.glob('../../content/sites/*.json', { eager: true }))
  .filter((s) => upTo(s.release))
  .sort(
    (a, b) =>
      a.release.localeCompare(b.release) || a.needsRating - b.needsRating || (a.id === 'reef' ? -1 : 1),
  );
const shown = new Set(SITES.map((s) => s.id));
export const CREATURES = all<Creature>(
  import.meta.glob('../../content/creatures/*.json', { eager: true }),
).filter((c) => shown.has(c.site) && upTo(creatureRelease(c.id) ?? '1.0') && !waits(c.id));
export const MISSIONS = all<Partial<Mission>[]>(
  import.meta.glob('../../content/missions/*.json', { eager: true }),
)
  .flat()
  .filter((m) => shown.has(m.site!))
  .map((m) => ({ after: [], ...m, goals: m.goals!.map((g) => ({ ...g, count: g.count ?? 1 })) }) as Mission);
export const SOURCES: Record<string, Source> = Object.assign(
  {},
  ...all<Record<string, Source>>(import.meta.glob('../../content/sources/*.json', { eager: true })),
);

export const creature = (id: string) => CREATURES.find((c) => c.id === id)!;
export const site = (id: string) => SITES.find((s) => s.id === id)!;
export const mission = (id: string) => MISSIONS.find((m) => m.id === id);
export const creaturesAt = (id: string) => CREATURES.filter((c) => c.site === id);
export const factsFor = (c: Creature, seen: ReadonlySet<string>) =>
  c.facts.filter((f: Fact) => !f.behaviour || seen.has(`${c.id}:${f.id}`));

export interface Signal {
  id: string;
  name: Text;
  meaning: Text;
  hands: Text;
  source: string;
}
export interface LitterKind {
  id: string;
  name: Text;
  text: Text;
  source: string;
  /** How large it is drawn, in metres. */
  size: number;
  /** Dive Sites that it is never at, because nobody lives close enough. */
  never?: string[];
}
export const CAPTAIN = captainJson as unknown as {
  greetings: Text[];
  air: { half: Text; low: Text; return: Text };
  depth: { near: Text; past: Text };
  lines: Record<string, Text>;
  signals: Signal[];
  litter: LitterKind[];
};

export type Level = 'easy' | 'full';
export const LANGUAGES = { en: 'English', cy: 'Cymraeg', fr: 'Français', es: 'Español' } as const;
export type Language = keyof typeof LANGUAGES;
/** Languages that a fluent speaker has checked. Only these are offered. The others are drafts in tools/languages. */
export const CHECKED_LANGUAGES: readonly Language[] = ['en'];

const packs = import.meta.glob('../../content/languages/*.json');
let words: Record<string, string> = {};
let level: Level = 'full';
export async function setLanguage(code: Language) {
  const load = packs[`../../content/languages/${code}.json`];
  words = load ? ((await load()) as Module<Record<string, string>>).default : {};
}
export const setLevel = (l: Level) => {
  level = l;
};
const translate = (s: string) => words[textKey(s)] ?? s;

/** Content text at the Player's reading level and in their language. */
export const say = (t: Text) => translate(t[level]);
/** The English original, which names the narration file. */
export const original = (t: Text) => t[level];

const UI = uiJson as Record<string, string>;
export type UiKey = keyof typeof uiJson;
/** Interface text. `{name}` is replaced from vars. */
export function t(key: UiKey, vars?: Record<string, string | number>) {
  let s = translate(UI[key] ?? key);
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}
/** Interface text that can be read aloud too. Its narration is in the core pack, from LOGBOOK in spoken.ts. */
export const uiText = (key: UiKey): Text => ({ easy: UI[key], full: UI[key] });
export { PREVIEW, has, reviewed, upTo } from './release';
export type { Creature, Fact, Mission, Site, Text };

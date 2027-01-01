import { openWindows } from './windows';
import { create } from 'zustand';
import { CHECKED_LANGUAGES, mission, setLanguage, setLevel, type Language, type Level } from '../content';
import { newItems } from './avatar';
import { BADGES, credit, rankOf, upgradesOf, type Deed, type UpgradeId } from './progress';
import type { ViewName } from '../world/views';
import { Profile, SAVE_VERSION, migrate, newProfile } from './save';
import { onlyEarned, withEverything } from './unlock';

export type Way = 'scuba' | 'submarine' | 'snorkel' | 'expedition';
export type Time = 'day' | 'night';
export type Weather = 'calm' | 'windy' | 'storm';
export type Season = 'spring' | 'summer' | 'autumn' | 'winter';
export type Quality = 'auto' | 'low' | 'medium' | 'high';
export const ACTIONS = [
  'forward',
  'back',
  'left',
  'right',
  'up',
  'down',
  'sonar',
  'photo',
  'lights',
  'signal',
  'autopilot',
  'finish',
  'tool',
  'view',
] as const;
export type Action = (typeof ACTIONS)[number];
export const DEFAULT_KEYS: Record<Action, string> = {
  forward: 'KeyW',
  back: 'KeyS',
  left: 'KeyA',
  right: 'KeyD',
  up: 'Space',
  down: 'KeyC',
  sonar: 'KeyQ',
  photo: 'KeyP',
  lights: 'KeyL',
  signal: 'KeyG',
  autopilot: 'KeyO',
  finish: 'KeyB',
  tool: 'KeyF',
  view: 'KeyV',
};

export const DEFAULT_PAD: Record<string, number> = {
  tool: 0,
  finish: 1,
  sonar: 2,
  photo: 3,
  lights: 4,
  signal: 5,
  autopilot: 8,
  // Pressing the right stick changes the camera in most games.
  view: 11,
};

export interface Settings {
  level: Level;
  language: Language;
  quality: Quality;
  calm: boolean;
  airLimit: boolean;
  tapToSwim: boolean;
  narration: boolean;
  captions: boolean;
  captionSize: number;
  textSize: number;
  readableFont: boolean;
  describe: boolean;
  symbols: boolean;
  quiet: boolean;
  oneSwitch: boolean;
  scanTime: number;
  lookSpeed: number;
  motion: 'auto' | 'reduce' | 'full';
  speech: number;
  music: number;
  effects: number;
  keys: Record<Action, string>;
  /** Gamepad button for each action. */
  pad: Record<string, number>;
  safetyStop: boolean;
  switchSpeed: number;
  /** A key that works as the switch, as well as Space and Enter. */
  switchKey: string;
  /** Where the camera is on a Dive. */
  view: ViewName;
}
export const DEFAULT_SETTINGS: Settings = {
  level: 'full',
  language: 'en',
  quality: 'auto',
  calm: false,
  airLimit: true,
  tapToSwim: true,
  narration: true,
  captions: true,
  captionSize: 1,
  textSize: 1,
  readableFont: false,
  describe: false,
  symbols: false,
  quiet: false,
  oneSwitch: false,
  scanTime: 1,
  lookSpeed: 1,
  motion: 'auto',
  speech: 1,
  music: 0.5,
  effects: 0.7,
  keys: DEFAULT_KEYS,
  pad: DEFAULT_PAD,
  safetyStop: true,
  switchSpeed: 1.6,
  switchKey: 'Space',
  view: 'first',
};

export type Screen = 'title' | 'boat' | 'dive' | 'encounter';
export interface DivePlan {
  site: string;
  way: Way;
  time: Time;
  weather: Weather;
  season: Season;
  /** Only used at Dive Sites on the shore. */
  tide?: 'low' | 'high';
  /** An optional activity that changes the Dive, such as a drift dive. */
  extra: string | null;
}
export interface Notice {
  id: number;
  kind: 'badge' | 'rank' | 'upgrade' | 'mission' | 'scan' | 'fact' | 'sound' | 'info';
  value: string;
}

interface Game {
  screen: Screen;
  panel: string | null;
  panelArg: string | null;
  profiles: Profile[];
  current: string | null;
  settings: Settings;
  plan: DivePlan;
  notices: Notice[];
  /** Creatures Scanned on the last Dive, for the Quiz. */
  lastDive: {
    site: string;
    scanned: string[];
    seconds: number;
    deepest: number;
    track: [number, number, number][];
    marks: { kind: 'scan' | 'photo'; creature: string | null; pos: [number, number, number]; at: number }[];
  } | null;
  storageOk: boolean;
  /** Everything is open, until the same keys are pressed again or the page is closed. It is never saved. */
  unlocked: boolean;
}

const KEY = 'deepwonder';
/** Gives a Player everything that they have earned for their Avatar and Submarine. The Boat tells them about it later. */
export function withItems(p: Profile): Profile {
  const now = newItems(p, rankOf(p));
  return now.length ? { ...p, kept: [...p.kept, ...now], fresh: [...p.fresh, ...now] } : p;
}
/** localStorage can be missing or full, for example in a private window. The game still works without it. */
function load(): Pick<Game, 'profiles' | 'current' | 'settings'> {
  const none = { profiles: [], current: null, settings: DEFAULT_SETTINGS };
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return none;
    const d = JSON.parse(raw) as {
      v?: number;
      profiles?: unknown[];
      current?: string;
      settings?: Partial<Settings>;
    };
    const profiles = (d.profiles ?? []).flatMap((p) => {
      const m = migrate({ v: d.v, profile: p }) as { profile: unknown };
      const r = Profile.safeParse(m.profile);
      return r.success ? [onlyEarned(withItems(r.data))] : [];
    });
    const settings = {
      ...DEFAULT_SETTINGS,
      ...d.settings,
      keys: { ...DEFAULT_KEYS, ...d.settings?.keys },
      pad: { ...DEFAULT_PAD, ...d.settings?.pad },
    };
    return { profiles, current: profiles.some((p) => p.id === d.current) ? d.current! : null, settings };
  } catch {
    return none;
  }
}

const start =
  typeof localStorage === 'undefined' ? { profiles: [], current: null, settings: DEFAULT_SETTINGS } : load();
export const useGame = create<Game>(() => ({
  screen: 'title',
  panel: null,
  panelArg: null,
  ...start,
  plan: { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null },
  notices: [],
  lastDive: null,
  storageOk: true,
  unlocked: false,
}));
const { setState: set, getState: get } = useGame;

function save() {
  const { profiles, current, settings } = get();
  try {
    localStorage.setItem(KEY, JSON.stringify({ v: SAVE_VERSION, profiles, current, settings }));
    if (!get().storageOk) set({ storageOk: true });
  } catch {
    if (get().storageOk) set({ storageOk: false });
  }
}
let timer: ReturnType<typeof setTimeout> | undefined;
useGame.subscribe((s, p) => {
  if (s.profiles === p.profiles && s.settings === p.settings && s.current === p.current) return;
  clearTimeout(timer);
  timer = setTimeout(save, 150);
});
if (typeof window !== 'undefined') window.addEventListener('pagehide', save);

setLevel(start.settings.level);
export const profile = () => get().profiles.find((p) => p.id === get().current) ?? null;
const shown = (s: Game) => {
  const p = s.profiles.find((x) => x.id === s.current) ?? null;
  return p && s.unlocked ? withEverything(p) : p;
};
/** What the Player can use now. It is the real Profile, unless everything is unlocked. Only "profile" is ever saved. */
export const shownProfile = () => shown(get());
export const useProfile = () => useGame(shown);

let noticeId = 1;
export const notify = (kind: Notice['kind'], value: string) =>
  set((s) => ({ notices: [...s.notices.slice(-4), { id: noticeId++, kind, value }] }));
export const dismiss = (id: number) => set((s) => ({ notices: s.notices.filter((n) => n.id !== id) }));

/** Opens everything, or goes back to what each Player has really earned. */
export function toggleUnlocked() {
  const unlocked = !get().unlocked;
  set((s) => ({ unlocked, profiles: unlocked ? s.profiles : s.profiles.map(onlyEarned) }));
  notify('info', unlocked ? 'unlockedAll' : 'lockedAgain');
}

export const goTo = (screen: Screen) => set({ screen, panel: null, panelArg: null });
export const openPanel = (panel: string | null, arg: string | null = null) => {
  openWindows();
  set({ panel, panelArg: arg });
};
export const setPlan = (p: Partial<DivePlan>) => set((s) => ({ plan: { ...s.plan, ...p } }));

/** In the practice pool nothing is recorded. */
let practice = false;
export const setPractice = (on: boolean) => {
  practice = on;
};
/** The only way that a profile changes. Awards follow from the new state, so they can never be missed or repeated. */
export function updateProfile(change: (p: Profile) => Partial<Profile>) {
  if (practice) return;
  const before = profile();
  if (!before) return;
  let next: Profile = { ...before, ...change(before) };
  const had = new Set<UpgradeId>(upgradesOf(before));
  const badges = BADGES.filter((b) => !next.badges.includes(b.id) && b.earned(next)).map((b) => b.id);
  if (badges.length) next = { ...next, badges: [...next.badges, ...badges] };
  next = withItems(next);
  set((s) => ({ profiles: s.profiles.map((p) => (p.id === next.id ? next : p)) }));
  for (const b of badges) notify('badge', b);
  for (const u of upgradesOf(next)) if (!had.has(u)) notify('upgrade', u);
  if (rankOf(next) > rankOf(before)) notify('rank', String(rankOf(next)));
}
const plus = (list: string[], x: string) => (list.includes(x) ? list : [...list, x]);

export function deed(d: Deed, siteId = get().plan.site) {
  if (practice) return;
  const p = profile();
  if (!p) return;
  const r = credit(p, d, siteId);
  if (!r) return;
  const id = p.mission!;
  if (!r.finished) return updateProfile((q) => ({ goals: { ...q.goals, [id]: r.goals } }));
  updateProfile((q) => ({
    goals: { ...q.goals, [id]: r.goals },
    missionsDone: plus(q.missionsDone, id),
    points: q.points + (q.missionsDone.includes(id) ? 0 : (mission(id)?.reward ?? 0)),
    mission: null,
  }));
  notify('mission', id);
}

export const recordScan = (creatureId: string, way: Way) => {
  const p = profile();
  const isNew = !!p && !p.scanned.includes(creatureId);
  if (isNew) updateProfile((q) => ({ scanned: plus(q.scanned, creatureId) }));
  deed({ kind: 'scan', creature: creatureId, way });
  return isNew;
};
export const recordFact = (creatureId: string, factId: string) =>
  updateProfile((q) => ({ seen: plus(q.seen, `${creatureId}:${factId}`) }));
export const recordActivity = (id: string) => updateProfile((q) => ({ activities: plus(q.activities, id) }));
export const recordWord = (id: string) => updateProfile((q) => ({ words: plus(q.words, id) }));
export const recordSignal = (id: string) => updateProfile((q) => ({ signals: plus(q.signals, id) }));
export const saveMade = (id: string, value: unknown) =>
  updateProfile((q) => ({ made: { ...q.made, [id]: value } }));

export const addProfile = (name: string) => {
  const p = newProfile(name);
  set((s) => ({ profiles: [...s.profiles, p], current: p.id }));
  return p;
};
export const chooseProfile = (id: string) => set({ current: id });
export const putProfile = (p: Profile) => {
  const fresh = onlyEarned(withItems({ ...p, id: crypto.randomUUID() }));
  set((s) => ({ profiles: [...s.profiles, fresh], current: fresh.id }));
  return fresh;
};
export const deleteProfile = (id: string) =>
  set((s) => ({
    profiles: s.profiles.filter((p) => p.id !== id),
    current: s.current === id ? null : s.current,
  }));

export function setSettings(patch: Partial<Settings>) {
  if (patch.level) setLevel(patch.level);
  set((s) => ({ settings: { ...s.settings, ...patch } }));
  if (patch.language)
    void setLanguage(patch.language).then(() => set((s) => ({ settings: { ...s.settings } })));
}
if (!CHECKED_LANGUAGES.includes(start.settings.language)) setSettings({ language: 'en' });
else if (start.settings.language !== 'en')
  void setLanguage(start.settings.language).then(() => set((s) => ({ settings: { ...s.settings } })));

export const prefersLessMotion = () => {
  const m = get().settings.motion;
  return (
    m === 'reduce' ||
    (m === 'auto' &&
      typeof matchMedia !== 'undefined' &&
      matchMedia('(prefers-reduced-motion: reduce)').matches)
  );
};

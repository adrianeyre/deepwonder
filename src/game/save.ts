import { z } from 'zod';
import { Gear, fromOldGear } from './avatar';

export const SAVE_VERSION = 3;
export const MAX_IMPORT_BYTES = 12_000_000;

const strings = z.array(z.string().max(120)).max(4000);
export const Profile = z.object({
  id: z.string().max(40),
  name: z.string().min(1).max(20),
  created: z.number(),
  scanned: strings.default([]),
  /** "creature:fact" for each Behaviour seen. */
  seen: strings.default([]),
  visited: strings.default([]),
  missionsDone: strings.default([]),
  mission: z.string().max(80).nullable().default(null),
  goals: z.record(z.string().max(80), z.array(z.number()).max(20)).default({}),
  points: z.number().min(0).default(0),
  badges: strings.default([]),
  litter: z.record(z.string().max(40), z.number()).default({}),
  litterKinds: strings.default([]),
  signals: strings.default([]),
  words: strings.default([]),
  activities: strings.default([]),
  quizzes: z.number().default(0),
  dives: z.number().default(0),
  divesByWay: z.record(z.string().max(20), z.number()).default({}),
  photoGoals: strings.default([]),
  gear: Gear.catch(() => Gear.parse({})).default(() => Gear.parse({})),
  /** Items earned for the Avatar and the Submarine, such as "suit-dry". They are kept for good. */
  kept: strings.default([]),
  /** Earned items that the Player has not been told about yet. */
  fresh: strings.default([]),
  /** Things made in activities. Each activity checks its own entry when it reads it. */
  made: z.record(z.string().max(40), z.unknown()).default({}),
  exported: z.number().default(0),
});
export type Profile = z.infer<typeof Profile>;

export const newProfile = (name: string): Profile =>
  Profile.parse({
    id: crypto.randomUUID(),
    name: name.trim().slice(0, 20),
    created: Date.now(),
    // The Boat offers a new Player an Avatar.
    fresh: ['avatar'],
  });

/** Brings a save from any earlier version up to date. */
export function migrate(raw: unknown): unknown {
  if (!raw || typeof raw !== 'object') return raw;
  const data = structuredClone(raw) as Record<string, unknown>;
  const v = typeof data.v === 'number' ? data.v : 1;
  if (v > SAVE_VERSION) throw new SaveError('newer');
  if (v < 2 && data.profile && typeof data.profile === 'object') {
    // Version 1 called Behaviours "behaviours".
    const p = data.profile as Record<string, unknown>;
    if (p.behaviours && !p.seen) p.seen = p.behaviours;
    delete p.behaviours;
  }
  if (v < 3 && data.profile && typeof data.profile === 'object') {
    // Version 2 had one colour for each kind of gear, and opened them by the number of discoveries.
    const p = data.profile as Record<string, unknown>;
    const size = (k: string) => (Array.isArray(p[k]) ? p[k].length : 0);
    const found = ['scanned', 'seen', 'missionsDone', 'badges', 'activities', 'signals'].reduce(
      (n, k) => n + size(k),
      0,
    );
    if (p.gear && typeof p.gear === 'object')
      Object.assign(p, fromOldGear(p.gear as Record<string, unknown>, found));
  }
  data.v = SAVE_VERSION;
  return data;
}

export class SaveError extends Error {
  constructor(public reason: 'newer' | 'large' | 'broken') {
    super(reason);
  }
}

const Photo = z.object({
  id: z.string().max(40),
  creature: z.string().max(60).nullable(),
  site: z.string().max(40),
  depth: z.number(),
  taken: z.number(),
  /** Only a picture made by the game's own canvas is accepted. */
  image: z
    .string()
    .max(1_500_000)
    .regex(/^data:image\/(jpeg|webp|png);base64,[A-Za-z0-9+/=]+$/),
});
export type Photo = z.infer<typeof Photo>;
const Backup = z.object({
  app: z.literal('deepwonder'),
  v: z.number(),
  profile: Profile,
  photos: z.array(Photo).max(60).default([]),
});

export const exportProfile = (profile: Profile, photos: Photo[]) =>
  JSON.stringify({ app: 'deepwonder', v: SAVE_VERSION, profile, photos: photos.slice(-40) });

/** Reads an exported file. It is untrusted: size and every field are checked, and unknown fields are dropped. */
export function importProfile(text: string): { profile: Profile; photos: Photo[] } {
  if (text.length > MAX_IMPORT_BYTES) throw new SaveError('large');
  let raw: unknown;
  try {
    raw = JSON.parse(text);
  } catch {
    throw new SaveError('broken');
  }
  const r = Backup.safeParse(migrate(raw));
  if (!r.success) throw new SaveError('broken');
  return { profile: r.data.profile, photos: r.data.photos };
}

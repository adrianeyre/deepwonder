import { z } from 'zod';
import type { Profile } from './save';

/** Every colour that can be worn, by name. All of them are free. */
export const PALETTE = {
  black: '#1c2226',
  grey: '#8a9499',
  white: '#eef0ea',
  navy: '#1c3158',
  blue: '#2a6fb0',
  sky: '#7fc4e4',
  teal: '#0d7a7c',
  green: '#3b8a4b',
  lime: '#a9c83a',
  yellow: '#e8b52e',
  orange: '#d9691e',
  red: '#b93226',
  pink: '#df7fa3',
  plum: '#5e2a52',
  purple: '#7a4aa0',
  brown: '#6b4a32',
  sand: '#c9b48c',
} as const;
export const SKINS = {
  s1: '#f3d3bd',
  s2: '#e2b18f',
  s3: '#c68a62',
  s4: '#9b6240',
  s5: '#6f422a',
  s6: '#452818',
  s7: '#d9a679',
  s8: '#573320',
} as const;
export const HAIR_COLOURS = {
  black: '#17120f',
  brown: '#4e3322',
  chestnut: '#6e3b22',
  blond: '#c9a158',
  ginger: '#a34f1f',
  grey: '#a9a9a6',
} as const;
export const PATTERNS = ['plain', 'stripes', 'waves', 'spots', 'scales'] as const;
export const colourOf = (id: string): string =>
  (PALETTE as Record<string, string>)[id] ??
  (SKINS as Record<string, string>)[id] ??
  (HAIR_COLOURS as Record<string, string>)[id] ??
  PALETTE.grey;

/** How an item is earned. `scans`, `behaviours`, `missions` and `rank` count up to `n`. */
export type Need =
  { by: 'scans' | 'behaviours' | 'missions' | 'rank'; n: number } | { by: 'badge'; badge: string };
interface Item {
  id: string;
  /** Left out when the item is free from the start. */
  need?: Need;
}
const scans = (n: number): Need => ({ by: 'scans', n });
const behaviours = (n: number): Need => ({ by: 'behaviours', n });
const missions = (n: number): Need => ({ by: 'missions', n });
const rank = (n: number): Need => ({ by: 'rank', n });
const badge = (id: string): Need => ({ by: 'badge', badge: id });

/**
 * Everything that can be earned, and how. The first of each kind is the starter, and is free.
 * Nothing here is bought, random, timed or lost, and no Quiz is ever needed.
 * The same table is in section 7.1 of the product document, and a test compares the two.
 */
export const EARNED = {
  suit: [
    { id: 'full' },
    { id: 'shorty', need: scans(3) },
    { id: 'steamer', need: missions(1) },
    { id: 'longjohn', need: behaviours(6) },
    { id: 'hooded', need: rank(3) },
    { id: 'dry', need: badge('polar-guide') },
  ],
  mask: [
    { id: 'two' },
    { id: 'single', need: scans(6) },
    { id: 'frameless', need: behaviours(4) },
    { id: 'panoramic', need: missions(3) },
    { id: 'full', need: rank(5) },
  ],
  fins: [
    { id: 'paddle' },
    { id: 'split', need: scans(8) },
    { id: 'travel', need: badge('both-ways') },
    { id: 'vented', need: behaviours(8) },
    { id: 'long', need: rank(4) },
  ],
  gloves: [
    { id: 'five' },
    { id: 'fingerless', need: scans(4) },
    { id: 'reef', need: badge('first-clean-up') },
    { id: 'mitt', need: missions(4) },
  ],
  tank: [{ id: 'single' }, { id: 'pony', need: rank(2) }, { id: 'twin', need: missions(6) }],
  torch: [{ id: 'pistol' }, { id: 'stick', need: scans(12) }, { id: 'canister', need: badge('deep-guide') }],
  hat: [
    { id: 'none' },
    { id: 'cap' },
    { id: 'beanie', need: scans(5) },
    { id: 'sun', need: behaviours(2) },
    { id: 'bucket', need: badge('reef-guide') },
    { id: 'souwester', need: missions(5) },
    { id: 'captain', need: rank(6) },
  ],
  jacket: [
    { id: 'wind' },
    { id: 'fleece', need: scans(10) },
    { id: 'hoodie', need: behaviours(5) },
    { id: 'rain', need: missions(2) },
    { id: 'deck', need: badge('first-scan') },
    { id: 'puffer', need: rank(4) },
  ],
  paint: [
    { id: 'yellow' },
    { id: 'white', need: scans(2) },
    { id: 'orangered', need: missions(1) },
    { id: 'teal', need: behaviours(5) },
    { id: 'purple', need: rank(4) },
  ],
  interior: [{ id: 'classic' }, { id: 'brass', need: missions(2) }, { id: 'modern', need: rank(3) }],
} satisfies Record<string, Item[]>;
export type EarnedKind = keyof typeof EARNED;

/** Everything about how a child looks. All of it is free from the start, and always will be. */
export const FREE = {
  body: ['medium', 'slim', 'broad', 'tall'],
  face: ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8'],
  skin: ['s1', 's2', 's7', 's3', 's4', 's5', 's8', 's6'],
  hair: [
    'short',
    'side',
    'back',
    'curls',
    'bob',
    'fringe',
    'long',
    'ponytail',
    'braid',
    'rows',
    'puffs',
    'curly',
    'none',
  ],
  hairColour: ['black', 'brown', 'chestnut', 'blond', 'ginger', 'grey'],
  cover: ['none', 'hijab', 'turban', 'patka', 'headwrap'],
  glasses: ['none', 'round', 'square', 'big', 'sport'],
  hearing: ['none', 'behind', 'in'],
  arm: ['none', 'hand', 'swim'],
  leg: ['none', 'foot', 'blade'],
  chair: ['none', 'active', 'beach'],
} as const;

/** An item from a later version, or one that has been taken away, becomes the starter. The save still opens. */
const pick = <const T extends string>(ids: readonly T[], starter: T) =>
  z
    .unknown()
    .optional()
    .transform((v): T => ((ids as readonly unknown[]).includes(v) ? (v as T) : starter));
const colours = Object.keys(PALETTE) as (keyof typeof PALETTE)[];
const worn = (ids: readonly string[], main: keyof typeof PALETTE, accent: keyof typeof PALETTE) => {
  const shape = z.object({
    id: pick(ids, ids[0]),
    main: pick(colours, main),
    accent: pick(colours, accent),
    pattern: pick(PATTERNS, 'plain'),
  });
  return shape.catch(() => shape.parse({})).default(() => shape.parse({}));
};
const ids = (kind: EarnedKind) => EARNED[kind].map((i) => i.id);

export const AvatarLook = z.object({
  body: pick(FREE.body, 'medium'),
  face: pick(FREE.face, 'f1'),
  skin: pick(FREE.skin, 's3'),
  hair: pick(FREE.hair, 'short'),
  hairColour: pick(FREE.hairColour, 'brown'),
  cover: worn(FREE.cover, 'teal', 'sand'),
  glasses: worn(FREE.glasses, 'black', 'grey'),
  hearing: pick(FREE.hearing, 'none'),
  cochlear: z.boolean().catch(false).default(false),
  arm: pick(FREE.arm, 'none'),
  leg: pick(FREE.leg, 'none'),
  chair: pick(FREE.chair, 'none'),
  aidColour: pick(colours, 'blue'),
  suit: worn(ids('suit'), 'black', 'teal'),
  mask: worn(ids('mask'), 'black', 'grey'),
  fins: worn(ids('fins'), 'yellow', 'black'),
  gloves: worn(ids('gloves'), 'black', 'grey'),
  tank: worn(ids('tank'), 'grey', 'yellow'),
  torch: worn(ids('torch'), 'black', 'yellow'),
  hat: worn(ids('hat'), 'navy', 'white'),
  jacket: worn(ids('jacket'), 'blue', 'white'),
  /** A Badge worn on the jacket. */
  patch: z.string().max(60).nullable().catch(null).default(null),
});
export type AvatarLook = z.infer<typeof AvatarLook>;
export type Worn = AvatarLook['suit'];

export const Gear = z.object({
  look: AvatarLook.catch(() => AvatarLook.parse({})).default(() => AvatarLook.parse({})),
  paint: pick(ids('paint'), 'yellow'),
  interior: pick(ids('interior'), 'classic'),
});
export type Gear = z.infer<typeof Gear>;

type Part<T> = { [K in keyof T]?: T[K] extends object ? Partial<T[K]> : T[K] };
const look = (o: Part<AvatarLook>) => AvatarLook.parse(o);
/** Ready-made Avatars, for anybody who would rather start diving. They wear only what is free. */
export const READY: { id: string; look: AvatarLook }[] = [
  { id: 'r1', look: look({}) },
  {
    id: 'r2',
    look: look({
      face: 'f2',
      skin: 's5',
      hair: 'puffs',
      hairColour: 'black',
      suit: { main: 'plum', accent: 'pink' },
      jacket: { main: 'yellow' },
    }),
  },
  {
    id: 'r3',
    look: look({
      face: 'f3',
      skin: 's2',
      hair: 'bob',
      hairColour: 'black',
      glasses: { id: 'round', main: 'red' },
      suit: { main: 'navy', accent: 'sky', pattern: 'waves' },
      jacket: { main: 'red' },
    }),
  },
  {
    id: 'r4',
    look: look({
      face: 'f4',
      skin: 's7',
      cover: { id: 'hijab', main: 'teal' },
      hair: 'none',
      suit: { main: 'teal', accent: 'white' },
      jacket: { main: 'navy' },
    }),
  },
  {
    id: 'r5',
    look: look({
      body: 'broad',
      face: 'f5',
      skin: 's1',
      hair: 'side',
      hairColour: 'ginger',
      hearing: 'behind',
      aidColour: 'green',
      suit: { main: 'green', accent: 'lime' },
      jacket: { main: 'green' },
    }),
  },
  {
    id: 'r6',
    look: look({
      body: 'slim',
      face: 'f6',
      skin: 's4',
      hair: 'curly',
      hairColour: 'black',
      chair: 'active',
      aidColour: 'orange',
      suit: { main: 'black', accent: 'orange', pattern: 'stripes' },
      jacket: { main: 'orange' },
    }),
  },
  {
    id: 'r7',
    look: look({
      body: 'tall',
      face: 'f7',
      skin: 's6',
      hair: 'rows',
      hairColour: 'black',
      leg: 'blade',
      suit: { main: 'blue', accent: 'yellow' },
      jacket: { main: 'purple' },
    }),
  },
  {
    id: 'r8',
    look: look({
      face: 'f8',
      skin: 's3',
      hair: 'long',
      hairColour: 'chestnut',
      cochlear: true,
      aidColour: 'purple',
      suit: { main: 'purple', accent: 'sky', pattern: 'spots' },
      jacket: { main: 'teal' },
    }),
  },
];

type Progress = Pick<Profile, 'scanned' | 'seen' | 'missionsDone' | 'badges'>;
/** How far a Player has got towards an item. `rank` is given because Ranks count many things. */
export function towards(p: Progress, need: Need, rankNow: number): { have: number; of: number } {
  if (need.by === 'badge') return { have: Number(p.badges.includes(need.badge)), of: 1 };
  const have = {
    scans: p.scanned.length,
    behaviours: p.seen.length,
    missions: p.missionsDone.length,
    rank: rankNow,
  }[need.by];
  return { have: Math.min(have, need.n), of: need.n };
}
export const keyOf = (kind: EarnedKind, id: string) => `${kind}-${id}`;
export const needOf = (kind: EarnedKind, id: string) =>
  (EARNED[kind] as Item[]).find((i) => i.id === id)?.need;
export const EARNED_KINDS = Object.keys(EARNED) as EarnedKind[];
/** Items that the Player has earned and that are not kept yet. */
export const newItems = (p: Progress & Pick<Profile, 'kept'>, rankNow: number): string[] =>
  EARNED_KINDS.flatMap((kind) =>
    (EARNED[kind] as Item[])
      .filter((i) => i.need && !p.kept.includes(keyOf(kind, i.id)))
      .filter((i) => {
        const { have, of } = towards(p, i.need!, rankNow);
        return have >= of;
      })
      .map((i) => keyOf(kind, i.id)),
  );
/** An item is open when it is free or has ever been earned. A change to the rules never closes it. */
export const isUnlocked = (p: Pick<Profile, 'kept'>, kind: EarnedKind, id: string) =>
  !needOf(kind, id) || p.kept.includes(keyOf(kind, id));

/** The locker of version 2 of the save, which had colours only. */
const OLD_COLOURS: Record<string, string> = { orangered: 'red', brass: 'yellow' };
const OLD_PAINT: [string, number][] = [
  ['white', 3],
  ['orangered', 8],
  ['teal', 14],
  ['purple', 24],
];
const OLD_INTERIOR: [string, number][] = [
  ['brass', 6],
  ['modern', 16],
];
const OLD_HAIR: Record<string, string> = { braids: 'braid', afro: 'curls', scarf: 'none' };
/** Dresses the Avatar in the matching new items, and keeps everything that had been opened. */
export function fromOldGear(old: Record<string, unknown>, found: number): { gear: unknown; kept: string[] } {
  const s = (k: string) => (typeof old[k] === 'string' ? old[k] : undefined);
  const colour = (k: string) => {
    const v = s(k);
    return v && (OLD_COLOURS[v] ?? v);
  };
  const aid = s('aid');
  const hair = s('hair');
  const kept = [
    // The old locker had a dry suit, so nobody who wore one loses it.
    'suit-dry',
    ...OLD_PAINT.filter(([id, n]) => found >= n || s('paint') === id).map(([id]) => `paint-${id}`),
    ...OLD_INTERIOR.filter(([id, n]) => found >= n || s('interior') === id).map(([id]) => `interior-${id}`),
  ];
  return {
    kept,
    gear: {
      paint: s('paint'),
      interior: s('interior'),
      look: {
        skin: s('skin'),
        hair: hair && (OLD_HAIR[hair] ?? hair),
        hairColour: s('hairColour'),
        cover: hair === 'scarf' ? { id: 'hijab', main: 'teal' } : undefined,
        glasses: aid === 'glasses' ? { id: 'round' } : undefined,
        hearing: aid === 'hearing' ? 'behind' : undefined,
        leg: aid === 'prosthetic' ? 'blade' : undefined,
        suit: { id: 'dry', main: colour('suit') },
        gloves: { main: colour('gloves') },
        fins: { main: colour('fins') },
      },
    },
  };
}

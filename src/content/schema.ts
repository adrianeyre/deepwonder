import { z } from 'zod';
import { DOINGS } from '../sim/creatures';
import type { Land } from '../sim/terrain';

/** Every piece of text a child can read, at both reading levels. */
export const Text = z.strictObject({ easy: z.string().min(1), full: z.string().min(1) });
export type Text = z.infer<typeof Text>;
const Id = z.string().regex(/^[a-z0-9-]+$/);
const SourceId = Id;

export const Source = z.strictObject({
  title: z.string().min(3),
  publisher: z.string().min(2),
  url: z.url(),
});
export type Source = z.infer<typeof Source>;

export const Sourced = z.strictObject({ text: Text, source: SourceId });
export type Sourced = z.infer<typeof Sourced>;

export const Fact = z.strictObject({
  id: Id,
  text: Text,
  source: SourceId,
  /** Seeing the Creature do this adds the Fact. Without it, the Fact comes with the Scan. */
  behaviour: z.enum(DOINGS).optional(),
  /** Marks a reconstruction or interpretation, which the game labels. */
  interpretation: z.boolean().optional(),
});
export type Fact = z.infer<typeof Fact>;

export const Question = z.strictObject({
  id: Id,
  ask: Text,
  options: z.array(Text).min(2).max(4),
  /** Index of the right option. */
  answer: z.number().int().min(0),
  hint: Text,
  why: Text,
  source: SourceId,
});
export type Question = z.infer<typeof Question>;

const Range = z.tuple([z.number(), z.number()]);
const Style = z.enum([
  'school',
  'roam',
  'patrol',
  'bottom',
  'fixed',
  'anemone',
  'drift',
  'swarm',
  'fly',
  'float',
]);
export const Behaviour = z.strictObject({
  style: Style,
  count: z.number().int().min(1).max(400),
  /** Depth band in true metres. */
  depth: Range,
  speed: z.number().min(0).max(12),
  shy: z.number().min(0).max(12),
  breath: z.number().optional(),
  special: z.array(z.enum(DOINGS)).optional(),
  hugsBottom: z.boolean().optional(),
  haulsOut: z.boolean().optional(),
  /** Also rests on dry land. A number is how many do, when the others keep to the ice and its breathing holes. */
  ashore: z.union([z.literal(true), z.number().int().min(1)]).optional(),
  hunts: Id.optional(),
  /** Feeds on the seabed instead of in open water. */
  grazes: z.boolean().optional(),
  eats: z.enum(['seagrass', 'coral']).optional(),
  /** Hides in the small spaces under the sea ice. */
  underIce: z.boolean().optional(),
  /** What it swims through with its mouth open. */
  feedsOn: Id.optional(),
  /** Stays among mangrove roots. */
  shelters: z.boolean().optional(),
  /** Hides by covering itself with sand. */
  buries: z.boolean().optional(),
  /** Walks to a dead fish that has sunk to the seabed, and eats there. */
  scavenges: z.boolean().optional(),
  /** Holds on to a plant of this kind with its tail. */
  holds: z.literal('seagrass').optional(),
  /** Not there on every Dive. */
  rare: z.boolean().optional(),
  when: z.enum(['day', 'night']).optional(),
  /** What is different at night. Everything else stays as it is by day. */
  night: z
    .strictObject({
      style: Style,
      depth: Range,
      special: z.array(z.enum(DOINGS)),
      hugsBottom: z.boolean(),
      shelters: z.boolean(),
      asleep: z.enum(['rest', 'hide']),
    })
    .partial()
    .optional(),
  seasons: z.array(z.enum(['spring', 'summer', 'autumn', 'winter'])).optional(),
  /** Only seen at this height of the tide. */
  tide: z.enum(['low', 'high']).optional(),
  side: z.number().min(-1).max(1).optional(),
  group: z.boolean().optional(),
  /** For a bird that flies: how high above the water, in metres. One that floats sits on the surface. */
  air: Range.optional(),
  /** Drifts right at the surface, such as a by-the-wind sailor. A number is how far its middle is above the water, times its size. */
  floats: z.union([z.boolean(), z.number()]).optional(),
  /** Lives this many metres from the foot of a hydrothermal chimney. 0 is on the chimney itself. */
  vent: Range.optional(),
  /**
   * Holds on to this animal, as a sharksucker does. `at` is where: how far towards the head from the middle, and how
   * far up, as parts of the length of its host.
   */
  clings: z.strictObject({ to: Id, at: z.array(Range).min(1) }).optional(),
  /** Walks along the edge of the sea at low tide. Its depth band can go below 0, which is dry. */
  wades: z.boolean().optional(),
});

export const GROUPS = [
  'mammal',
  'bird',
  'reptile',
  'bony fish',
  'shark or ray',
  'mollusc',
  'crustacean',
  'echinoderm',
  'cnidarian',
  'amphibian',
  'jawless fish',
  'sea spider',
  'single cell',
] as const;
export const STATUS = ['LC', 'NT', 'VU', 'EN', 'CR', 'DD', 'NE', 'EX'] as const;

export const Creature = z.strictObject({
  id: Id,
  name: z.string(),
  species: z.string(),
  /** A respelling for the narration voice and for readers, such as "ko-RO-ra". */
  say: z.string().optional(),
  site: Id,
  group: z.enum(GROUPS),
  size: z.strictObject({
    /** Usual length (or height, or width) in metres, true to scale in the size view. */
    metres: z.number().positive(),
    measure: z.enum(['long', 'tall', 'wide']),
    text: Text,
    source: SourceId,
  }),
  behaviour: Behaviour,
  /** Why it is seen only by day or only at night, or what it does differently at night. */
  night: Sourced.optional(),
  /** Why it is here for only part of the year. */
  season: Sourced.optional(),
  look: Text,
  hint: Text,
  facts: z.array(Fact).min(3),
  diet: Sourced,
  range: Sourced,
  status: z.strictObject({ code: z.enum(STATUS), text: Text, source: SourceId }),
  quiz: z.array(Question).min(3),
  /** Used by the food web, sorting and guessing games. */
  eats: z.array(z.string()),
  traits: z.array(z.string()).min(3),
  /** When an extinct Creature lived, in millions of years ago, oldest first. */
  lived: z.strictObject({ ago: Range, source: SourceId }).optional(),
  /** Works as camouflage or a hidden animal in F24. */
  hides: z.boolean().optional(),
});
export type Creature = z.infer<typeof Creature>;

/** A photograph or description that a model was compared with, and what was checked. */
const Reference = z.strictObject({ url: z.url(), checked: z.string().min(8) });
const Lives = z.strictObject({
  /** What the source says about where it lives, in a few words. Players never see it. */
  note: z.string().min(8),
  source: SourceId,
});
/** How the game draws and moves a model. The same settings as in src/world/looks.ts. */
const LifeLook = z.strictObject({
  motion: z.enum([
    'none',
    'fish',
    'whale',
    'wings',
    'turtle',
    'paddles',
    'tail',
    'penguin',
    'seal',
    'arms',
    'octopus',
    'jelly',
    'pulse',
    'ears',
    'whip',
    'crawl',
    'sway',
    'hold',
    'heave',
    'eel',
    'ripple',
    'sweep',
    'squid',
  ]),
  beat: z.number().min(0),
  pose: z.string().optional(),
  glow: z.number().optional(),
  tips: z.string().optional(),
  colour: z.string().optional(),
  lights: z
    .strictObject({ at: z.array(z.tuple([z.number(), z.number(), z.number()])), size: z.number() })
    .optional(),
  /** The colour of its own light. */
  shines: z.string().optional(),
  clear: z.number().min(0).max(1).optional(),
  crowd: z.number().int().optional(),
  model: Id.optional(),
  camouflage: z.boolean().optional(),
});
const living = {
  id: Id,
  name: z.string(),
  species: z.string(),
  site: Id,
  /** The source that shows that it lives, grows or forms at its Dive Site, and at that depth. */
  lives: Lives,
  size: z.strictObject({
    metres: z.number().positive(),
    measure: z.enum(['long', 'tall', 'wide']),
    source: SourceId,
  }),
  references: z.array(Reference).min(2),
};
export const LifeAnimal = z.strictObject({
  kind: z.literal('animal'),
  ...living,
  group: z.enum([...GROUPS, 'comb jelly', 'worm', 'sponge']),
  behaviour: Behaviour,
  look: LifeLook,
  /** Why it comes only by day, only at night or for part of the year. */
  when: Lives.optional(),
  /** Animals that are always chosen together with this one. */
  with: z.array(Id).optional(),
  /** When an extinct animal lived, in millions of years ago, oldest first. */
  lived: z.strictObject({ ago: Range, source: SourceId }).optional(),
  /** What nobody can know, such as the colours of an extinct animal. */
  guess: z.string().optional(),
});
export type LifeAnimal = z.infer<typeof LifeAnimal>;
export const LifeThing = z.strictObject({
  kind: z.literal('thing'),
  ...living,
  /** Set when it shares the model of another thing. */
  model: Id.optional(),
  /** How many there are on High. More than 40 grow in patches, and are thinned out on slow devices. */
  count: z.number().int().min(1).max(1500),
  /** Depth band of the seabed that it stands on, in true metres. */
  depth: Range,
  /** The smallest and largest that it grows, in metres. */
  grows: Range,
  sway: z.number().optional(),
  sink: z.number().optional(),
  tilt: z.number().optional(),
  tint: z.array(z.string()).optional(),
  /** Floats at the surface, or hangs from the roof of a cave, instead of standing on the seabed. */
  up: z.enum(['surface', 'ceiling']).optional(),
  /** For what floats: how far its middle is above the water, in metres. Below 0 it hangs under the surface. */
  rides: z.number().optional(),
  /** Exactly where each one is: across, along, and how far it is turned. Without this the place is chosen by chance. */
  at: z.array(z.tuple([z.number(), z.number(), z.number()])).optional(),
  /** When it was made or used, for a find from history. */
  period: z.string().min(3).optional(),
  /** Needs rock, or sand and mud. */
  on: z.enum(['rock', 'sand']).optional(),
  /**
   * Keeps animals and divers out: its width and height, as parts of its size. For something long, `length` is from its
   * front to its back, such as a wreck, and `across` is from side to side, such as a ridge of ice.
   */
  solid: z
    .strictObject({
      radius: z.number(),
      height: z.number(),
      length: z.number().positive().optional(),
      across: z.number().positive().optional(),
    })
    .optional(),
  /** Only one or a few are drawn, so the model may be as detailed as an animal. */
  large: z.boolean().optional(),
  /**
   * At each of the breathing holes in the ice; below the sheets of ice of winter; beside the chimneys of a vent field; far off, where it is only seen
   * from the surface; or on the Boat, where `deck` says how it lies. What is on the Boat has the site "boat".
   */
  place: z.enum(['holes', 'ice', 'vents', 'far', 'boat']).optional(),
  /** Where it is on the Boat, and how it is turned. */
  deck: z
    .strictObject({
      at: z.tuple([z.number(), z.number(), z.number()]),
      turn: z.tuple([z.number(), z.number(), z.number()]).optional(),
    })
    .optional(),
});
export type LifeThing = z.infer<typeof LifeThing>;
export const Life = z.discriminatedUnion('kind', [LifeAnimal, LifeThing]);
export type Life = z.infer<typeof Life>;

/** A Fact about a place and not about one Creature, such as why a vent smokes. */
export const SiteFact = z.strictObject({
  id: Id,
  text: Text,
  source: SourceId,
  /** When the Captain says it on a Dive. Every one can also be read before the Dive. */
  when: z.enum(['arrive', 'landmark']).optional(),
});

export const Site = z.strictObject({
  id: Id,
  name: z.string(),
  place: z.string(),
  release: z.string(),
  position: z.tuple([z.number(), z.number()]),
  ways: z.array(z.enum(['scuba', 'submarine', 'snorkel', 'expedition'])).min(1),
  /** Smallest Depth Rating that opens the site. 0 is open from the start. */
  needsRating: z.number(),
  /** How many kinds of animal a Dive shows. Left out, every kind that can be there is shown. */
  cast: z.number().int().min(8).optional(),
  /** The most that those animals may take to download, in MB, where the largest ones together would be too much. */
  castMB: z.number().positive().optional(),
  /** The season that is chosen first, for a place that is known for one time of year. */
  season: z.enum(['spring', 'summer', 'autumn', 'winter']).optional(),
  terrain: z.strictObject({
    kind: z.enum(['reef', 'shelf', 'abyss', 'shore', 'lagoon', 'pinnacle', 'cavern', 'ridge']),
    seed: z.number(),
    half: z.number(),
    shallow: z.number(),
    deep: z.number(),
    pads: z.array(z.tuple([z.number(), z.number(), z.number(), z.number()])).optional(),
  }),
  depthScale: z.array(Range),
  water: z.strictObject({
    colour: z.string(),
    visibility: z.number(),
    sky: z.enum(['sun', 'polar', 'grey', 'forest']),
  }),
  flora: z.array(
    z.strictObject({ kind: z.string(), count: z.number(), depth: Range, scale: Range.optional() }),
  ),
  props: z.array(z.string()),
  sound: z.string(),
  about: Text,
  /** More about the place, each with its own source. */
  notes: z.array(z.strictObject({ text: Text, source: SourceId })).optional(),
  whyNotScuba: Text.optional(),
  reconstruction: z.boolean().optional(),
  /** For a reconstruction: how many millions of years ago. Every Creature there has to have been alive then. */
  ago: z.number().positive().optional(),
  facts: z.array(SiteFact).optional(),
  source: SourceId,
});
/** The land beside the Boat is worked out when a Dive starts, so it is never in a content file. */
export type Site = z.infer<typeof Site> & { terrain: { land?: Land } };

export const Goal = z.strictObject({
  kind: z.enum(['scan', 'behaviour', 'photo', 'litter', 'depth', 'signal', 'sonar', 'scanAny']),
  creature: Id.optional(),
  behaviour: z.enum(DOINGS).optional(),
  count: z.number().int().min(1).default(1),
  /** The Way of Exploring that this goal needs, if any. */
  way: z.enum(['scuba', 'submarine', 'snorkel']).optional(),
  text: Text,
});
export const Mission = z.strictObject({
  id: Id,
  site: Id,
  title: Text,
  brief: Text,
  goals: z.array(Goal).min(1),
  done: Text,
  /** Points towards the next Submarine Upgrade. */
  reward: z.number().int().min(1),
  /** Missions that have to be finished first. */
  after: z.array(Id).default([]),
});
export type Mission = z.infer<typeof Mission>;

export const Asset = z.strictObject({
  file: z.string(),
  title: z.string(),
  author: z.string(),
  licence: z.enum([
    'CC0',
    'CC BY 4.0',
    'CC BY 3.0',
    'CC BY',
    'project-made',
    'OFL',
    'Apache-2.0',
    'Public domain',
  ]),
  source: z.string().min(3),
  changes: z.string().optional(),
  sha256: z.string().optional(),
});
export type Asset = z.infer<typeof Asset>;

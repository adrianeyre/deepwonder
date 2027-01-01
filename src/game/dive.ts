import {
  CAPTAIN,
  SITES,
  creature,
  creaturesAt,
  site as findSite,
  type Creature,
  type Site,
} from '../content';
import { LATER, animalsAt, thingCount, thingsAt } from '../content/life';
import type { LifeThing } from '../content/schema';
import { AIR_RETURN, airNotice, breathe } from '../sim/air';
import {
  bringAshore,
  populate,
  roomFor,
  sinkFish,
  stepCreatures,
  tooShallow,
  type Agent,
  type Floe,
  type Food,
  type Shore,
  type Surroundings,
  type Vent,
  inTheAir,
} from '../sim/creatures';
import {
  SCUBA_LIMIT,
  SCUBA_WARNING,
  sceneDepth,
  trueDepth,
  zoneAt,
  type DepthScale,
  type ZoneId,
} from '../sim/depth';
import { clamp, dist, ease, forwardOf, hashString, rng, v3, wrapAngle, yawTo, type Vec3 } from '../sim/math';
import { inView, noScan, scanRange, stepScan, type ScanState } from '../sim/scan';
import { GRAZED, MANGROVE, PASTURES, edges, howMany, plants, type Plant } from '../sim/plants';
import { WEATHER } from '../sim/weather';
import { SONAR_COOLDOWN, SONAR_RANGE, ping, type Echo } from '../sim/sonar';
import { HANDLING, makeBody, noInput, steerTo, swim, type Body, type SwimInput } from '../sim/swim';
import { SURFACE, confine, seabed, type Land, type Solid, type TerrainSpec } from '../sim/terrain';
import { chooseCast, type CastOptions } from './cast';
import { behaviourAt, isHere } from './presence';
import { Quest, courseSolids, toScene, type Course } from './quest';
import type { DivePlan, Way } from './store';

export type DiveEvent =
  | { type: 'air'; level: 'half' | 'low' | 'return' }
  | { type: 'depth'; level: 'near' | 'past' | 'rating' }
  | { type: 'zone'; zone: ZoneId }
  | { type: 'scan'; creature: string }
  | { type: 'scanStart'; creature: string }
  | { type: 'behaviour'; creature: string; doing: Agent['doing'] }
  | { type: 'echo'; echoes: Echo[] }
  | { type: 'litter'; kind: string; left: number }
  | { type: 'metres'; metres: number }
  | { type: 'point'; creature: string }
  | { type: 'step'; step: number }
  | { type: 'crowded'; creature: string }
  | { type: 'touch' }
  | { type: 'caught' }
  | { type: 'breath' }
  | { type: 'safety'; done: boolean }
  | { type: 'visit'; creature: string }
  | { type: 'lost' }
  | { type: 'pickup' }
  | { type: 'landmark' }
  | { type: 'home' };

export interface Litter {
  id: number;
  kind: string;
  pos: Vec3;
  spin: number;
  taken: boolean;
}
export interface DiveOptions {
  scanned: string[];
  rating: number;
  sonar: number;
  calm: boolean;
  airLimit: boolean;
  scanTime: number;
  litterDone: number;
  density: number;
  course?: Course;
  safetyStop?: boolean;
  /** Slower currents, for Players who prefer less motion. */
  gentle?: boolean;
  /** Whether animals that are rarely seen are here this time. Left out, they are. */
  rareSights?: boolean;
  /** Which of the animals of a Dive Site with many kinds are there. Left out, it is the first choice. */
  cast?: Partial<Pick<CastOptions, 'turn' | 'needed' | 'saved' | 'size'>>;
  /** Not 0 when this survey was done before. Animals that move about are not all there every time. */
  survey?: number;
  /** Squares of seabed that an earlier, unfinished survey has already reached. */
  mapped?: number[];
  /** Where the Boat was moored, when the Player chose the place on the map. */
  from?: { x: number; z: number };
}
export interface Cave {
  from: Vec3;
  to: Vec3;
  points: Vec3[];
}

/** Real divers wait for 3 minutes. The game says so, and shortens the wait. */
export const SAFETY_SECONDS = 20;
/**
 * The pace of food that swims away, compared with the animal that the Player is. Fleeing more than doubles it, and
 * the Player slows down on the way in to a tapped place, so this has to be well below the Player's own speed.
 */
const QUARRY = 0.1;
/** How long one breath lasts as an animal. Real ones last far longer, and the activity says so. */
export const BREATH_SECONDS = 100;
export const LITTER_KINDS = CAPTAIN.litter.map((l) => l.id);
/** Pieces of litter at each Dive Site. */
const PIECES = 8;
/** Hovering divers are kept this much further from the seabed than others, in metres. */
const CAREFUL = 0.9;
/** The tallest that corals grow on a hovering course, in metres, so that nobody ever swims through one. */
export const LOW_CORAL = 1.1;
/** How far the ice reaches around the hole that an ice diver goes in by, in metres. */
const ICE_SHEET = 46;
/** How far above the water the eyes come when a Player looks round at the surface. */
const HEAD_OUT = 0.75;
/** How wide the open pool of a cenote is, from its middle, and how far under the water its rock roof is, in metres. */
export const OPENING = 14;
const ROOF = 0.25;
/** With its eyes higher than this, in metres, somebody at the surface sees what is above the water. */
const EYES_OUT = -0.3;
/** How far the Scanner reaches through clear air, in metres. */
const AIR_RANGE = 36;
/** How far a sheet of sea ice reaches below the surface, in metres. */
const ICE_BOTTOM = 1.65;
/** The lowest density of plants that is ever drawn. See `LEVELS` in the world's quality settings. */
const FEWEST = 0.45;
/** Metres that the Submarine keeps between its middle and the outside of any Creature. */
export const SUB_ROOM = 4;
export const subRoom = (a: Agent) => SUB_ROOM + a.size * a.scale * 0.5;
/** Animals that are attached or at rest are never moved for the Submarine. */
const HELD_STYLES = new Set<Agent['spec']['style']>(['fixed', 'anemone']);
const HELD = new Set<Agent['doing']>(['rest', 'hide', 'surface', 'leap', 'haulout', 'toboggan']);
/** Moves a point straight away from another until it is far enough. Says whether it had to move. */
function moveOut(p: Vec3, from: Vec3, least: number): boolean {
  const d = dist(p, from);
  if (d >= least) return false;
  if (d < 0.01) {
    p.x += least;
    return true;
  }
  const k = (least - d) / d;
  p.x += (p.x - from.x) * k;
  p.y += (p.y - from.y) * k;
  p.z += (p.z - from.z) * k;
  return true;
}
const RADIUS: Record<Way, number> = { scuba: 0.6, snorkel: 0.5, submarine: 2.6, expedition: 2.6 };

/** How many large dead fish lie on the seabed, where there are animals that eat them. */
const FALLS = 2;
/** How close the Player comes to a chimney before the Captain explains it, in metres. */
const VENT_NEAR = 22;
/** Seconds without getting closer to a tapped place: first go over what is in the way, then stop trying. */
const TAP_BLOCKED = 2.5;
const TAP_GIVE_UP = 8;
/** From this depth the Expedition is at the floor of the trench, and the Captain says where they are, in metres. */
const TRENCH_FLOOR = 10_500;
/** Groups of chimneys. The first is close to the place where the Submarine comes down. */
const VENT_FIELDS: [number, number][] = [
  [1, -7],
  [-20, 34],
  [16, -52],
];
/** The chimneys of a hydrothermal vent field, tallest first in each group. */
function chimneys(t: Site['terrain']): Vent[] {
  const r = rng(t.seed * 3 + 1);
  return VENT_FIELDS.flatMap(([x, z]) => {
    const turn = r() * Math.PI * 2;
    return [11, 8, 6].map((h, i) => {
      const a = turn + i * 2.1 + r() * 0.5;
      const d = i ? 5.5 + r() * 2 : 0;
      const height = h + r() * 2;
      const p = v3(x + Math.cos(a) * d, 0, z + Math.sin(a) * d);
      p.y = seabed(t, p.x, p.z);
      return { pos: p, height, radius: height * 0.2 };
    });
  });
}
/** Fills a chimney with balls, so that nothing swims through it. */
const chimneySolids = (v: Vent): Solid[] =>
  Array.from({ length: 9 }, (_, i) => {
    const k = i / 8;
    return {
      pos: v3(v.pos.x, v.pos.y + v.height * k * 0.94, v.pos.z),
      radius: v.radius * (1 - 0.62 * Math.sqrt(k)),
    };
  });

/** Builds the fixed things that a Dive Site's props need: ice, breathing holes, arches, caves and chimneys. */
export function layout(s: Site, winter = false) {
  const r = rng(s.terrain.seed * 7 + 5);
  const t = s.terrain;
  const floes: Floe[] = [];
  const holes: Vec3[] = [];
  const solids: Solid[] = [];
  const caves: Cave[] = [];
  if (s.props.includes('floes')) {
    const icy = s.props.includes('ice') || s.id === 'baikal';
    // In winter the sea freezes over: far more ice, in much larger sheets.
    const frozen = winter && icy;
    // Arctic pack ice is wide sheets that nearly touch, with lanes of open water between them.
    const pack = s.props.includes('pack');
    const many = frozen ? 64 : pack ? 38 : icy ? 26 : 7;
    for (let i = 0; i < many; i++) {
      const a = (i / many) * Math.PI * (icy ? 9.7 : 2) + r();
      const d = t.half * (frozen ? Math.sqrt(r()) * 0.98 : 0.2 + r() * 0.75);
      floes.push({
        pos: v3(Math.cos(a) * d, 0, Math.sin(a) * d),
        radius: frozen ? 11 + r() * 12 : pack ? 8 + r() * 11 : icy ? 5 + r() * r() * 17 : 5 + r() * 6,
        height: icy ? 0.35 : 0.6,
      });
    }
  }
  if (s.props.includes('holes'))
    for (let i = 0; i < 3; i++) holes.push(v3((r() - 0.5) * t.half, -0.1, (r() - 0.5) * t.half));
  const arches = s.props.includes('caves')
    ? 3
    : s.props.includes('reefpass')
      ? 2
      : s.props.includes('lava')
        ? 2
        : 0;
  for (let i = 0; i < arches; i++) {
    // A swim-through: a double row of boulders that a diver fits between and the Submarine does not.
    const x = (r() - 0.5) * t.half * 1.1;
    const z = t.half * (0.1 + r() * 0.4);
    const heading = r() * Math.PI;
    const points: Vec3[] = [];
    for (let k = -4; k <= 4; k++) {
      const c = v3(
        x + Math.cos(heading) * k * 1.7,
        0,
        z + Math.sin(heading) * k * 1.7 + Math.sin(k * 0.7) * 1.2,
      );
      c.y = seabed(t, c.x, c.z) + 1.7;
      points.push(c);
      for (const side of [-1, 1]) {
        const o = v3(c.x - Math.sin(heading) * side * 2.6, c.y - 0.4, c.z + Math.cos(heading) * side * 2.6);
        solids.push({ pos: o, radius: 1.55 + r() * 0.3 });
      }
      if (Math.abs(k) < 4) solids.push({ pos: v3(c.x, c.y + 2.9, c.z), radius: 1.6 + r() * 0.25 });
    }
    caves.push({ from: points[0], to: points[points.length - 1], points });
  }
  const vents = s.props.includes('vents') ? chimneys(t) : [];
  return { floes, holes, solids, caves, vents };
}

/** A sheet of ice round the breathing hole that is furthest from the Boat, clear of the Boat and the shore. */
function iceRound(holes: Vec3[], boat: { x: number; z: number }, shore?: Shore): Floe | undefined {
  const radius = 8;
  const away = (p: { x: number; z: number }) => Math.hypot(p.x - boat.x, p.z - boat.z);
  const clear = (p: Vec3) =>
    away(p) > radius + 7 &&
    (!shore || Math.hypot(p.x - shore.pos.x, p.z - shore.pos.z) > radius + shore.radius + 4);
  const pos = [...holes]
    .sort((a, b) => away(b) - away(a))
    .flatMap((h) =>
      Array.from({ length: 12 }, (_, i) => {
        const a = (i / 12) * Math.PI * 2;
        return v3(h.x + Math.cos(a) * 3, 0, h.z + Math.sin(a) * 3);
      }),
    )
    .find(clear);
  return pos && { pos, radius, height: 0.35 };
}

/** From the middle of the land beside the Boat to the edge of the water, in metres. */
const LAND = 14;
/** Which way the land can be from the Player at the start, in degrees. The first ones are in view. */
const BEARINGS = [-42, 42, -28, 28, -58, 58, -75, 75, -95, 95, -120, 120];
/** Finds room for the land near the Boat, clear of caves and breathing holes. */
export function landBeside(t: TerrainSpec, at: { x: number; z: number }, avoid: Solid[]): Land | null {
  const foot = clamp(-seabed(t, at.x, at.z) * 0.55, 7, 20);
  const away = LAND + foot + 3.5;
  const most = t.half - LAND - 4;
  // Close to an edge there is less room, so it can come a little nearer to a cave there.
  for (const gap of [foot * 0.6 + 2, 2])
    for (const b of BEARINGS) {
      const a = (b * Math.PI) / 180;
      const x = at.x + Math.sin(a) * away;
      const z = at.z - Math.cos(a) * away;
      if (Math.max(Math.abs(x), Math.abs(z)) > most) continue;
      if (avoid.some((s) => Math.hypot(s.pos.x - x, s.pos.z - z) < LAND + s.radius + gap)) continue;
      return { x, z, radius: LAND, foot, face: Math.atan2(at.z - z, at.x - x), hill: 6.5 };
    }
  return null;
}

/** Where every one of a thing stands. The picture and the solid parts of the Dive both use this. */
export const standsAt = (t: TerrainSpec, l: LifeThing, density: number, keep?: Keep): Plant[] => {
  const seed = hashString(l.id) % 9973;
  const spots = l.at ?? (l.place === 'vents' ? besideVents(t, l, seed) : null);
  const float = (p: Plant): Plant => (l.rides === undefined ? p : { ...p, y: l.rides });
  if (spots)
    return spots.map(([x, z, turn], i) => {
      const r = rng(seed + i * 37);
      const size = l.grows[0] + (l.grows[1] - l.grows[0]) * r();
      const tilt = (l.tilt ?? 0) * (r() - 0.5) * 2;
      const y = l.up === 'ceiling' ? -0.2 - size / 2 : l.up ? 0 : seabed(t, x, z) - size * (l.sink ?? 0.02);
      const tint = l.tint?.[Math.floor(r() * l.tint.length)] ?? '#ffffff';
      return float({ x, y, z, size, wide: [1, 1], tilt, turn, tint, shade: 1, bleached: false });
    });
  return plants(
    t,
    l.id,
    { size: l.grows, ...pick(l, 'sink', 'tilt', 'tint', 'up') },
    {
      count: thingCount(l, density),
      many: l.count > 40,
      depth: l.depth,
      seed,
      on: l.on,
      // Two large landmarks never stand in each other. Smaller ones, such as pillow lava, may lie in heaps.
      apart: l.solid && l.large ? 1.1 : undefined,
      keep,
    },
  ).map(float);
};
/** What hangs below the sheets of sea ice of winter: on the sheets nearest to the start, each a little off its middle. */
export function underIce(dive: Dive, l: LifeThing): Plant[] {
  if (!dive.winter || dive.quest) return [];
  const r = rng(hashString(l.id));
  const from = { x: 0, z: dive.startZ };
  return [...dive.env.floes]
    .sort(
      (a, b) =>
        Math.hypot(a.pos.x - from.x, a.pos.z - from.z) - Math.hypot(b.pos.x - from.x, b.pos.z - from.z),
    )
    .map((f): Plant => {
      const way = r() * Math.PI * 2;
      const x = f.pos.x + Math.cos(way) * f.radius * 0.4;
      const z = f.pos.z + Math.sin(way) * f.radius * 0.4;
      const size = l.grows[0] + (l.grows[1] - l.grows[0]) * r();
      // The sheets are drawn about 1.5 metres thick. Its top is inside the ice, so that it grows out of it.
      return {
        x,
        y: -1 - size / 2,
        z,
        size,
        wide: [1, 1],
        tilt: 0,
        turn: way,
        tint: '#ffffff',
        shade: 1,
        bleached: false,
      };
    })
    .filter((p) => -seabed(dive.site.terrain, p.x, p.z) > p.size + 3)
    .slice(0, l.count);
}
/** Places on the seabed close to the chimneys of a vent field, shared out between them. */
function besideVents(t: TerrainSpec, l: LifeThing, seed: number): [number, number, number][] {
  const vents = chimneys(t);
  const r = rng(seed);
  const out: [number, number, number][] = [];
  const room = l.solid ? l.grows[1] * l.solid.radius : 0;
  for (let tries = 0; out.length < l.count && tries < l.count * 40; tries++) {
    const v = vents[tries % vents.length];
    const away = v.radius + room + 0.4 + r() * (l.solid ? 6 : 4);
    const a = r() * Math.PI * 2;
    const x = v.pos.x + Math.cos(a) * away;
    const z = v.pos.z + Math.sin(a) * away;
    if (vents.every((o) => Math.hypot(o.pos.x - x, o.pos.z - z) > o.radius + room + 0.3))
      out.push([x, z, r() * Math.PI * 2]);
  }
  return out;
}
type Keep = (x: number, z: number, size: number) => boolean;
const pick = <T extends object, K extends keyof T>(o: T, ...keys: K[]) =>
  Object.fromEntries(keys.filter((k) => o[k] !== undefined).map((k) => [k, o[k]])) as Partial<Pick<T, K>>;
/** Fills a landmark with balls: from its foot to its top, and from end to end when it is long, such as a wreck. */
export const landmarkSolids = (l: LifeThing, p: Plant): Solid[] => {
  const { radius: part, height, length = 0, across = 0 } = l.solid!;
  const radius = p.size * part;
  const up = Math.max(1, Math.ceil((p.size * height) / (radius * 1.2)));
  // The ends of the row stop where the thing does.
  const [x, z] = [across * p.wide[0], length * p.wide[1]].map((v) => Math.max(0, v * p.size - radius * 2));
  const steps = Math.ceil(Math.hypot(x, z) / (radius * 1.2));
  // What floats without `rides` hangs down from the surface.
  const down = l.up === 'surface' && l.rides === undefined;
  const low =
    l.rides === undefined ? p.y + radius * (down ? -0.6 : 0.6) : l.rides - (p.size * height) / 2 + radius;
  return Array.from({ length: up * (steps + 1) }, (_, i) => {
    const k = steps ? Math.floor(i / up) / steps - 0.5 : 0;
    // A model faces along -z, so a turn swings its ends round the middle, as in the picture of it.
    return {
      pos: v3(
        p.x + (x * Math.cos(p.turn) + z * Math.sin(p.turn)) * k,
        low + radius * (i % up) * (down ? -1.2 : 1.2),
        p.z + (z * Math.cos(p.turn) - x * Math.sin(p.turn)) * k,
      ),
      radius,
    };
  });
};

/** One Dive. It holds everything that changes each frame, and knows nothing about React or three.js. */
export class Dive {
  site: Site;
  way: Way;
  body: Body;
  env: Surroundings;
  caves: Cave[];
  /** There is something here to see above the water, such as a ship, a lighthouse or a seabird. */
  private afloat: boolean;
  /** The boulders of the Dive Site itself, which are drawn. */
  rocks: Solid[];
  agents: Agent[];
  /** Supporting Life. It is kept apart from the Creatures, so nothing here can be Scanned, counted or heard. */
  life: Agent[] = [];
  /** Large things that stand in the way, such as a sea stack. Plants keep clear of them. */
  landmarks: { thing: LifeThing; at: Plant[] }[] = [];
  quest: Quest | null = null;
  /** Somewhere that a Dive has to end, such as the hole in the ice. */
  exit: Vec3 | null = null;
  /** -1 breathed out, 1 breathed in. */
  lungs = 0;
  /** Seconds left at the safety stop. */
  safety: number | null = null;
  private safetyDone = false;
  /** What was found, and where, for the page of the Logbook that makes maps and films. */
  marks: { kind: 'scan' | 'photo'; creature: string | null; pos: [number, number, number]; at: number }[] =
    [];
  /** The Player has come close to what this place is known for. */
  private landmark = false;
  private touched = 0;
  private still = 0;
  private wander = 0;
  private lastWander = v3();
  private crowding = 0;
  creatures: Map<string, Creature>;
  /** Where the Boat waits. */
  startZ = 0;
  /** The sea has frozen over for the winter. */
  winter = false;
  scan: ScanState = noScan();
  scanned: Set<string>;
  air = 1;
  seconds = 0;
  deepest = 0;
  zone: ZoneId = 'sunlight';
  returning = false;
  ended = false;
  lights = false;
  scooter = false;
  robot: Body | null = null;
  autopilot = false;
  autoTarget: { agent: number; until: number } | null = null;
  tapTarget: Vec3 | null = null;
  litter: Litter[] = [];
  buddy: { pos: Vec3; yaw: number; pointing: number | null; timer: number; signal: string | null } | null =
    null;
  sonarReady = 0;
  pingAge = 99;
  track: [number, number, number][] = [];
  current = v3();
  /** The full strength of the water's movement here. `current` follows it smoothly. */
  private flow = v3();
  scannedNow: string[] = [];
  private seenFor = new Map<string, number>();
  private events: DiveEvent[] = [];
  private r = rng(1);
  private lifeR = rng(2);
  private warnedNear = false;
  private lastMetres = 0;
  private lastScanTarget: string | null = null;

  constructor(
    public plan: DivePlan,
    public opts: DiveOptions,
  ) {
    const course = opts.course;
    let s = findSite(plan.site);
    if (course)
      s = {
        ...s,
        water: { ...s.water, ...course.water },
        terrain: { ...s.terrain, pads: course.pads },
        flora: s.flora.filter((f) => !course.flora || course.flora.includes(f.kind)),
        props: course.bare ? [] : s.props,
      };
    this.site = s;
    this.way = plan.way;
    this.scanned = new Set(opts.scanned);
    if (s.props.includes('tide') && !course) {
      // The same rocks, with more water over them at high tide and less at low tide.
      const rise = plan.tide === 'high' ? 1.5 : -0.35;
      s = { ...s, terrain: { ...s.terrain, shallow: s.terrain.shallow + rise, deep: s.terrain.deep + rise } };
    }
    this.winter = plan.season === 'winter' && s.props.includes('ice') && !course;
    const { floes, holes, solids, caves, vents } = layout(s, this.winter);
    // The same trees that are drawn, at the lowest level of detail, so there are always roots where animals shelter.
    const trees = s.flora.find((f) => f.kind === 'mangrove');
    const roots = trees
      ? plants(s.terrain, 'mangrove', trees.scale ? { size: trees.scale } : MANGROVE, {
          count: howMany(trees.count, FEWEST, 3.4),
          many: trees.count > 40,
          depth: trees.depth,
        }).map((p) => v3(p.x, p.y, p.z))
      : [];
    // The coral and seagrass that animals eat from, or hold on to, are the ones that are drawn.
    const growing = (kinds: string[]) =>
      s.flora
        .filter((f) => kinds.includes(f.kind))
        .flatMap((f) =>
          plants(
            s.terrain,
            f.kind,
            { ...GRAZED[f.kind as keyof typeof GRAZED], ...(f.scale && { size: f.scale }) },
            {
              count: howMany(f.count, FEWEST, s.id === 'reef' ? 6 : 3.4),
              many: f.count > 40,
              depth: f.depth,
            },
          ),
        );
    const corals = growing(PASTURES.coral);
    const pastures: Record<string, Food[]> = {
      coral: edges(corals).map((p) => ({ x: p.x, y: p.y, z: p.z, stand: p.stand })),
      // Nobody can graze on grass that grows under a coral.
      seagrass: growing(PASTURES.seagrass)
        .filter((g) => !corals.some((c) => Math.hypot(c.x - g.x, c.z - g.z) < 2))
        .map((p) => v3(p.x, p.y, p.z)),
    };
    if (course?.exit === 'hole' && holes[0]) {
      // The sea is frozen all round the hole, so the ice really is a ceiling.
      this.winter = true;
      const r = rng(s.terrain.seed + 91);
      for (let i = 0; i < 40; i++) {
        const d = Math.sqrt(i / 40) * ICE_SHEET;
        const x = holes[0].x + Math.cos(i * 2.4) * d;
        const z = holes[0].z + Math.sin(i * 2.4) * d;
        if (Math.max(Math.abs(x), Math.abs(z)) < s.terrain.half)
          floes.push({ pos: v3(x, 0, z), radius: 9 + r() * 3, height: 0.35 });
      }
    }
    // Every Dive starts in water that is deep enough to look around in, near the Boat.
    const room = this.isSub() ? 9 : this.way === 'snorkel' ? 1.6 : 6;
    let z = s.terrain.half * (this.isSub() ? 0.1 : 0.5);
    while (z > -s.terrain.half * 0.8 && -seabed(s.terrain, 0, z) < room) z -= 2;
    this.startZ = z;
    let startX = 0;
    if (opts.from) {
      const most = s.terrain.half - 12;
      const x = clamp(opts.from.x, -most, most);
      const fz = clamp(opts.from.z, -most, most);
      if (-seabed(s.terrain, x, fz) > (this.isSub() ? 9 : 2.5)) {
        startX = x;
        this.startZ = fz;
      }
    }
    // Where animals rest on dry land, the Boat is moored beside some. A course keeps its own seabed.
    let shore: Shore | undefined;
    if (!course && creaturesAt(s.id).some((c) => c.behaviour.ashore)) {
      const land = landBeside(s.terrain, { x: startX, z: this.startZ }, [
        ...solids,
        ...holes.map((pos) => ({ pos, radius: 2 })),
      ]);
      if (land) {
        s = { ...s, terrain: { ...s.terrain, land } };
        this.site = s;
        shore = { pos: v3(land.x, 0, land.z), radius: land.radius, height: 0.9, face: land.face };
        // No ice lies on the land, or in the way of the animals that jump off it.
        const bay = v3(land.x + Math.cos(land.face) * 20, 0, land.z + Math.sin(land.face) * 20);
        const open = (f: Floe) =>
          Math.hypot(f.pos.x - land.x, f.pos.z - land.z) > land.radius + f.radius + 4 &&
          Math.hypot(f.pos.x - bay.x, f.pos.z - bay.z) > f.radius + 9;
        floes.splice(0, floes.length, ...floes.filter(open));
      }
    }
    // A hole that seals keep open needs ice round it. The other holes are left as they were.
    const sealed =
      !course && thingsAt(s.id).some((l) => l.place === 'holes')
        ? iceRound(holes, { x: startX, z: this.startZ }, shore)
        : undefined;
    if (sealed) floes.push(sealed);
    this.afloat =
      thingsAt(s.id).some((l) => l.up === 'surface' && (l.rides ?? 0) > 0) ||
      [...animalsAt(s.id), ...creaturesAt(s.id)].some(
        (l) => l.behaviour.style === 'fly' || l.behaviour.wades,
      );
    this.env = { terrain: s.terrain, solids, floes, holes, vents, roots, pastures, shore };
    if (s.props.includes('ceiling') && !course) this.env.opening = OPENING;
    this.caves = caves;
    this.rocks = [...solids];
    solids.push(...vents.flatMap(chimneySolids));
    if (course) {
      this.quest = new Quest(course, s.terrain);
      for (const n of opts.mapped ?? []) this.quest.mapped.add(n);
      solids.push(...courseSolids(s.terrain, course));
    }
    // A course names the animals that it needs, or has the ones that it was designed with. Later ones could get in its
    // way, and would make it larger to download. Any other Dive has a Cast.
    const cast = course
      ? null
      : chooseCast(s.id, plan, { turn: 0, scanned: opts.scanned, rareSights: opts.rareSights, ...opts.cast });
    const here =
      cast?.creatures ??
      creaturesAt(s.id).filter((c) => (course?.only ? course.only.includes(c.id) : !LATER.has(c.id)));
    this.creatures = new Map(here.map((c) => [c.id, c]));
    const scale = s.depthScale as DepthScale;
    const present = here.filter(
      (c) => cast || (isHere(c, plan) && (!c.behaviour.rare || opts.rareSights !== false)),
    );
    const list = present.map((c) => {
      const b = behaviourAt(c, plan.time);
      return {
        creature: c.id,
        size: c.size.metres,
        spec: {
          ...b,
          // Anemones close up when the tide leaves them. Under deep water they stay open.
          ...(plan.tide === 'high' && b.special?.includes('close') ? { special: [] } : {}),
          depth: [-sceneDepth(scale, b.depth[0]), -sceneDepth(scale, b.depth[1])] as [number, number],
        },
      };
    });
    const scavenger = list.find((p) => p.spec.scavenges);
    if (scavenger) this.env.falls = sinkFish(this.env, scavenger.spec, FALLS, rng(s.terrain.seed + 611));
    this.agents = populate(this.env, list, s.terrain.seed, opts.density);
    bringAshore(this.agents, this.env, rng(s.terrain.seed + 311));
    if (cast) {
      this.landmarks = thingsAt(s.id)
        .filter((l) => l.solid && l.place !== 'holes')
        .map((thing) => ({ thing, at: standsAt(s.terrain, this.inScene(thing), 1) }));
      for (const { thing, at } of this.landmarks) solids.push(...at.flatMap((p) => landmarkSolids(thing, p)));
      this.life = populate(
        this.env,
        cast.life.map((l) => {
          const b = behaviourAt(l, plan.time);
          return { creature: l.id, size: l.size.metres, spec: { ...b, depth: this.band(b.depth) } };
        }),
        s.terrain.seed + 7001,
        opts.density,
      );
    }
    for (const v of course?.visitors ?? []) this.invite(v);
    if (opts.survey && course?.steps.some((x) => x.kind === 'count')) this.scatter(opts.survey);
    if (this.winter) {
      // The crew keep a wide hole open around the Boat and over each breathing hole.
      const open = (f: Floe) =>
        Math.hypot(f.pos.x, f.pos.z - z) > f.radius + 7 &&
        (course?.exit === 'hole' ||
          holes.every((h) => Math.hypot(f.pos.x - h.x, f.pos.z - h.z) > f.radius + 2.5));
      const kept = floes.filter((f) => f === sealed || open(f));
      floes.splice(0, floes.length, ...kept);
    }
    this.body = makeBody(v3(startX, this.way === 'snorkel' ? -0.2 : -2.5, this.startZ), 0);
    if (course?.start) {
      this.body.pos = toScene(s.terrain, course.start);
      this.startZ = this.body.pos.z;
      this.body.yaw = -((course.face ?? 0) * Math.PI) / 180;
    }
    if (course?.exit === 'hole' && holes[0]) {
      this.exit = { ...holes[0] };
      this.body.pos = v3(holes[0].x, -1.6, holes[0].z);
    }
    confine(s.terrain, solids, this.body.pos, null, RADIUS[this.way]);
    if (this.way === 'scuba')
      this.buddy = {
        pos: v3(this.body.pos.x + 2.4, this.body.pos.y - 0.3, this.body.pos.z - 2),
        yaw: 0,
        pointing: null,
        timer: 6,
        signal: 'ok',
      };
    if (course?.animal) this.buddy = null;
    if (this.way === 'scuba' && !s.reconstruction && !course) {
      const left = Math.max(0, PIECES - opts.litterDone);
      // Each Dive Site goes on in the list where the one before it stopped, so together they have every kind.
      const kinds = CAPTAIN.litter.filter((l) => !l.never?.includes(s.id)).map((l) => l.id);
      const homes = SITES.filter((o) => o.ways.includes('scuba') && o.terrain.shallow < SCUBA_LIMIT);
      const first =
        Math.max(
          0,
          homes.findIndex((o) => o.id === s.id),
        ) * PIECES;
      // Some of the seabed is too deep for Scuba, so it keeps looking until every piece can be reached.
      for (let n = 0; n < 400 && this.litter.length < left; n++) {
        const i = this.litter.length;
        const x = (this.r() - 0.5) * s.terrain.half * 1.3;
        const lz = s.terrain.half * (0.05 + this.r() * (n < 100 ? 0.65 : 0.85));
        const floor = seabed(s.terrain, x, lz);
        if (floor < -SCUBA_LIMIT + 4 || floor > -0.8) continue;
        this.litter.push({
          id: i,
          kind: kinds[(first + i + opts.litterDone) % kinds.length],
          pos: v3(x, floor + 0.25, lz),
          spin: this.r() * 6,
          taken: false,
        });
      }
    }
    // Water always moves over a seamount, and the Submarine feels it a little too.
    const flow = WEATHER[plan.weather].current;
    if (s.id === 'seamount') this.current = v3(Math.max(0.22, flow), 0, 0.08);
    else if (!this.isSub()) this.current = v3(flow, 0, 0);
    if (course) this.current = course.drift ? v3(course.drift[0], 0, course.drift[1]) : v3();
    this.flow = { ...this.current };
    if (opts.gentle) this.current = v3(this.current.x * 0.5, 0, this.current.z * 0.5);
  }
  /** A depth band in true metres, as the scene has it. */
  private band(d: readonly [number, number]): [number, number] {
    const scale = this.site.depthScale as DepthScale;
    return [-sceneDepth(scale, d[0]), -sceneDepth(scale, d[1])];
  }
  /** The same thing, with its depths as the scene has them. */
  inScene = (l: LifeThing): LifeThing => ({ ...l, depth: this.band(l.depth) });
  /** Some animals are elsewhere on each later survey. What is fixed to the reef is always there. */
  private scatter(survey: number) {
    const r = rng(this.site.terrain.seed * 31 + survey * 101);
    const share = new Map<string, number>();
    const first = new Set<string>();
    this.agents = this.agents.filter((a) => {
      if (a.spec.style === 'fixed') return true;
      if (!share.has(a.creature)) share.set(a.creature, 0.45 + r() * 0.55);
      const keep = !first.has(a.creature) || r() < share.get(a.creature)!;
      first.add(a.creature);
      return keep;
    });
  }
  /** Brings animals to a part of a course, such as a shoal that lives in a wreck. */
  private invite(v: NonNullable<Course['visitors']>[number]) {
    const c = creature(v.creature);
    if (!c) return;
    this.creatures.set(c.id, c);
    const at = toScene(this.site.terrain, v.at);
    const old = this.agents.filter((a) => a.creature === c.id);
    const size = c.size.metres;
    const [group] = [
      old.length
        ? old.slice(0, v.count ?? old.length)
        : populate(
            this.env,
            [
              {
                creature: c.id,
                size,
                spec: {
                  ...c.behaviour,
                  count: v.count ?? Math.min(c.behaviour.count, 40),
                  depth: [Math.max(0.5, -at.y - 6), -at.y + 6],
                },
              },
            ],
            this.agents.length + 7,
          ).map((a) => ({ ...a, id: a.id + 5000 + this.agents.length })),
    ];
    const shift = group.length ? v3(at.x - group[0].home.x, 0, at.z - group[0].home.z) : v3();
    for (const a of group) {
      if (a.leader !== null && !old.length) a.leader += 5000 + this.agents.length;
      a.home = v3(a.home.x + shift.x, at.y, a.home.z + shift.z);
      a.pos = v3(at.x + a.offset.x, at.y + a.offset.y, at.z + a.offset.z);
      a.target = { ...at };
      a.stay = v.radius ?? 9;
      a.home = { ...at };
      confine(this.site.terrain, this.env.solids, a.pos, null, 0.3, -0.3);
    }
    if (!old.length) this.agents.push(...group);
  }
  /** What a course needs to know about this moment. */
  watch() {
    const b = this.active;
    return {
      terrain: this.site.terrain,
      pos: b.pos,
      yaw: b.yaw,
      moving: Math.hypot(b.vel.x, b.vel.z) > 0.4,
      lights: this.lights,
      calm: this.opts.calm,
      agents: this.agents,
    };
  }

  /** Where animals rest on ice or rocks, a boat floats or birds fly, a Player can come up and look at them above the water. */
  get lookout() {
    return (this.env.floes.length > 0 || !!this.env.shore || this.afloat) && !this.robot && !this.quest;
  }
  isSub() {
    return this.way === 'submarine' || this.way === 'expedition';
  }
  get scale() {
    return this.site.depthScale as DepthScale;
  }
  get depth() {
    return trueDepth(this.scale, (this.robot ?? this.body).pos.y);
  }
  /** The body the Player is steering: the diver, the vessel or the small robot. */
  get active() {
    return this.robot ?? this.body;
  }
  get size() {
    return this.robot ? 0.35 : RADIUS[this.way];
  }
  take(): DiveEvent[] {
    const e = this.events;
    this.events = [];
    return e;
  }

  ping() {
    if (this.sonarReady > 0) return;
    this.sonarReady = SONAR_COOLDOWN;
    this.pingAge = 0;
    // On Scuba the Player only has a short-range hand unit.
    const range = this.isSub() ? SONAR_RANGE[this.opts.sonar] : 35;
    this.quest?.pinged(this.watch(), this.isSub() ? 26 : 20);
    this.events.push({
      type: 'echo',
      echoes: ping(
        this.active.pos,
        this.active.yaw,
        // Sound that is made under water does not come back from a bird in the air.
        this.agents.filter((a) => !inTheAir(a)),
        this.scanned,
        range,
        this.shapes(),
      ),
    });
  }
  /** Objects that echo when the Player is finding the way by sound. */
  private shapes() {
    const q = this.quest;
    if (q?.course.sense !== 'echo') return [];
    const goal = q.step?.kind === 'echo' ? q.place : null;
    const things = (q.course.props ?? []).map((p) => toScene(this.site.terrain, p.at));
    return [
      ...(goal ? [{ pos: goal, target: true }] : []),
      ...things.filter((p) => !goal || dist(p, goal) > 4).map((pos) => ({ pos, target: false })),
    ];
  }
  finish() {
    if (this.quest?.course.drift && !this.returning) this.events.push({ type: 'pickup' });
    this.returning = true;
    this.autopilot = false;
    this.tapTarget = null;
    this.robot = null;
    this.scooter = false;
  }
  toggleScooter() {
    if (this.way === 'scuba') this.scooter = !this.scooter;
  }
  toggleRobot() {
    if (!this.isSub()) return;
    if (this.robot) this.robot = null;
    else {
      const f = forwardOf(this.body.yaw, 0);
      this.robot = makeBody(
        v3(this.body.pos.x + f.x * 4, this.body.pos.y - 0.8, this.body.pos.z + f.z * 4),
        this.body.yaw,
      );
    }
  }
  /** Swims as close to a tapped point as is allowed. */
  goTo(p: Vec3) {
    const goal = this.allowed(p);
    confine(this.site.terrain, this.env.solids, goal, null, this.size + 0.4);
    this.tapTarget = goal;
    this.autopilot = false;
  }
  /** The same place, but never so deep that going there would end the Dive. */
  private allowed(p: Vec3): Vec3 {
    return { ...p, y: Math.max(p.y, this.divesToLimit() ? this.lowestStop() : this.floorLimit() + 0.5) };
  }
  private divesToLimit() {
    return this.way === 'scuba' && !this.animal;
  }
  private lowestStop() {
    return sceneDepth(this.scale, SCUBA_LIMIT - 1);
  }
  /** The closest the Player has come to the tapped place, and the seconds since getting any closer. */
  private heading: Vec3 | null = null;
  private nearest = Infinity;
  private blocked = 0;
  /** Swims up and over whatever is in the way. If that does not help, this is as close as it gets. */
  private around(s: SwimInput, target: Vec3, dt: number): SwimInput {
    const d = dist(this.active.pos, target);
    // An animal that is being followed is a new place at every step, so nobody gives up on it.
    if (this.heading !== target || d < this.nearest - 0.2) {
      this.heading = target;
      this.nearest = d;
      this.blocked = 0;
      return s;
    }
    this.blocked += dt;
    if (this.blocked > TAP_GIVE_UP) this.tapTarget = null;
    return this.blocked > TAP_BLOCKED ? { ...s, rise: 1 } : s;
  }
  private floorLimit() {
    if (this.way === 'snorkel') return -2.2;
    if (this.isSub()) return sceneDepth(this.scale, this.way === 'expedition' ? 11000 : this.opts.rating);
    return -200;
  }

  /** The nearest thing the Player could tidy up. Only litter ever answers. */
  nearLitter() {
    if (this.way !== 'scuba') return null;
    return this.litter.find((l) => !l.taken && dist(l.pos, this.body.pos) < 2.6) ?? null;
  }
  collect() {
    const l = this.nearLitter();
    if (!l) return null;
    l.taken = true;
    this.events.push({ type: 'litter', kind: l.kind, left: this.litter.filter((x) => !x.taken).length });
    return l.kind;
  }

  step(dt: number, input: SwimInput) {
    if (this.ended) return;
    this.seconds += dt;
    this.sonarReady = Math.max(0, this.sonarReady - dt);
    this.pingAge += dt;
    this.steer(dt, input);
    this.env.others = this.life;
    stepCreatures(
      this.agents,
      this.env,
      {
        pos: this.active.pos,
        noise: this.scooter ? 3.4 : this.robot ? 0.8 : 1,
        calm: this.opts.calm,
        keepAway: this.robot ? 0.2 : this.isSub() ? 4 : 0.2,
        dark: this.plan.time === 'night' || this.site.needsRating > 0,
      },
      dt,
      this.r,
    );
    this.env.others = this.agents;
    if (this.life.length)
      stepCreatures(
        this.life,
        this.env,
        {
          pos: this.active.pos,
          noise: this.scooter ? 3.4 : 1,
          calm: this.opts.calm,
          keepAway: this.isSub() && !this.robot ? 4 : 0.2,
          dark: this.plan.time === 'night' || this.site.needsRating > 0,
        },
        dt,
        this.lifeR,
      );
    if (this.isSub()) this.keepClear(dt);
    this.look(dt);
    this.breatheAndDepth(dt);
    if (this.buddy) this.stepBuddy(dt);
    this.quest?.update(dt, this.watch());
    for (const n of this.quest?.takeNews() ?? []) this.events.push({ type: 'step', step: n });
    this.company(dt);
    this.lostAndFound(dt);
    if (
      !this.landmark &&
      (this.env.vents?.some((v) => dist(v.pos, this.active.pos) < VENT_NEAR) ||
        (this.way === 'expedition' && this.depth > TRENCH_FLOOR))
    ) {
      this.landmark = true;
      this.events.push({ type: 'landmark' });
    }
    if (
      Math.floor(this.seconds) % 2 === 0 &&
      this.track.length < Math.floor(this.seconds / 2) &&
      this.track.length < 900
    )
      this.track.push([this.body.pos.x, this.body.pos.y, this.body.pos.z]);
  }

  private steer(dt: number, input: SwimInput) {
    const b = this.active;
    let use = input;
    const manual = Math.abs(input.forward) + Math.abs(input.strafe) + Math.abs(input.rise) > 0.05;
    if (manual && !this.gasping) {
      this.tapTarget = null;
      this.follow = false;
    }
    if (this.returning) {
      const up =
        steerTo(this.body, v3(this.body.pos.x, SURFACE - 0.3, this.body.pos.z), 0.4, dt) ?? noInput();
      // Near ice it goes straight up, so that it cannot drift under the next sheet.
      use = { ...up, rise: 1, forward: this.frozen ? 0 : 0.12, yaw: input.yaw };
      const hole = this.exit;
      const under = !hole && this.iceAbove();
      if (hole && Math.hypot(hole.x - this.body.pos.x, hole.z - this.body.pos.z) > 1.2) {
        // Under ice the only way up is the way in, so the line is followed back first.
        const along = v3(hole.x, Math.min(-2.5, this.body.pos.y), hole.z);
        use = steerTo(this.body, along, 0.8, dt) ?? use;
      } else if (under) {
        // Solid ice overhead: out from under it first, at the same depth.
        const to = this.airAbove();
        use = steerTo(this.body, v3(to.x, Math.min(this.body.pos.y, this.iceLimit()), to.z), 0.2, dt) ?? use;
      } else if (this.stopping(dt)) use = { ...noInput(), yaw: input.yaw, pitch: input.pitch };
      const there = !hole || Math.hypot(hole.x - this.body.pos.x, hole.z - this.body.pos.z) < 1.8;
      if (this.body.pos.y > -0.8 && there && !under) {
        this.ended = true;
        this.events.push({ type: 'home' });
      }
    } else if (this.autopilot && !manual && !this.gasping)
      use = {
        ...this.pilot(dt),
        yaw: this.pilotLook.yaw + input.yaw,
        pitch: this.pilotLook.pitch + input.pitch,
      };
    else if (this.gasping && this.tapTarget) use = this.headUp(this.tapTarget, input, dt);
    else if (this.tapTarget) {
      const s = steerTo(b, this.tapTarget, this.isSub() ? 3 : 0.7, dt);
      if (s) {
        const go = this.around(s, this.tapTarget, dt);
        use = { ...go, yaw: s.yaw + input.yaw, pitch: Math.abs(input.pitch) > 0 ? input.pitch : s.pitch };
      } else this.tapTarget = null;
    }
    const h = this.robot
      ? HANDLING.robot
      : this.isSub()
        ? HANDLING.submarine
        : this.scooter
          ? HANDLING.scooter
          : this.way === 'snorkel'
            ? HANDLING.snorkel
            : HANDLING.scuba;
    const speed = this.returning
      ? { ...h, speed: this.isSub() ? Math.max(9, -this.body.pos.y / 20) : 2.4 }
      : this.animal
        ? { ...h, speed: this.animal.behaviour.speed, accel: 3.4 }
        : h;
    const hovering = !!this.quest?.course.breathing && !this.returning;
    if (hovering) {
      const to = this.tapTarget ?? (this.autopilot && !manual ? this.quest!.goal(this.watch()) : null);
      // Somebody who taps, or uses the autopilot, still goes up and down by breathing.
      const rise = to ? clamp((to.y - b.pos.y) * 0.9 - b.vel.y, -1, 1) : use.rise;
      use = { ...use, rise: this.breathe(rise, dt) };
    }
    swim(b, use, hovering ? { ...speed, level: true } : speed, dt);
    // Only a Player who steers down can pass the limit. Nobody glides past it on the way to a tapped place.
    if (!manual && !this.returning && this.divesToLimit() && b.pos.y < this.lowestStop())
      b.vel.y = Math.max(0, b.vel.y);
    // Nobody drifts during a safety stop. The water never starts, stops or changes with a jolt.
    const strength = this.safety !== null ? 0 : this.opts.gentle ? 0.5 : 1;
    this.current.x = ease(this.current.x, this.flow.x * strength, 1.2, dt);
    this.current.z = ease(this.current.z, this.flow.z * strength, 1.2, dt);
    // The Submarine holds its place against most of a current.
    const drift = b !== this.body ? 0 : this.isSub() ? 0.4 : 1;
    b.pos.x += this.current.x * dt * drift;
    b.pos.z += this.current.z * dt * drift;
    // The Boat follows a drift dive, and picks everyone up at the end of the wall.
    if (
      this.quest?.course.drift &&
      !this.returning &&
      Math.abs(b.pos.x) > this.site.terrain.half - 14 &&
      b.pos.x * this.flow.x > 0
    )
      this.finish();
    const lowest = this.floorLimit();
    if (b.pos.y < lowest) {
      b.pos.y = lowest;
      if (b.vel.y < -0.2) this.events.push({ type: 'depth', level: 'rating' });
      b.vel.y = 0;
    }
    const careful = this.quest?.course.breathing ? CAREFUL : 0;
    const hit = confine(this.site.terrain, this.env.solids, b.pos, b.vel, this.size + careful, this.topOf(b));
    if (this.frozen) this.keepOutOfIce(b);
    this.touched = Math.max(0, this.touched - dt);
    // The edge of the Dive Site also stops a diver, but there is no coral to explain there.
    const low = b.pos.y - seabed(this.site.terrain, b.pos.x, b.pos.z) < this.size + careful + 0.1;
    if (hit && low && careful && this.touched === 0) {
      this.touched = 12;
      this.events.push({ type: 'touch' });
    }
    if (this.robot && dist(this.robot.pos, this.body.pos) > 45) {
      const s = steerTo(this.robot, this.body.pos, 5, dt);
      if (s) swim(this.robot, s, HANDLING.robot, dt);
    }
  }

  /** The highest that a Player can be here. Under the roof of a cenote it is lower than in the open pool. */
  private topOf(b: Body) {
    const { opening } = this.env;
    if (opening && Math.hypot(b.pos.x, b.pos.z) > opening - this.size) return -ROOF - this.size * 0.6;
    return this.lookout ? HEAD_OUT : this.way === 'snorkel' ? -0.12 : SURFACE - 0.15;
  }
  /** Sheets of sea ice float here. A course that needs a ceiling of ice builds its own. */
  private get frozen() {
    return (
      this.env.floes.length > 0 &&
      !this.quest &&
      (this.site.props.includes('ice') || this.site.id === 'baikal')
    );
  }
  /** The highest that a Player can be under a sheet of ice. */
  private iceLimit() {
    return -ICE_BOTTOM - this.size * 0.6;
  }
  /** Solid ice is overhead, so the way up is somewhere else. */
  iceAbove() {
    return this.frozen && this.active.pos.y < 0 && this.underIce(this.active.pos);
  }
  /** Ice is solid. Somebody under it stays under it, and somebody beside it stays beside it. */
  private keepOutOfIce(b: Body) {
    const p = b.pos;
    const limit = this.iceLimit();
    if (p.y <= limit || !this.underIce(p)) return;
    const room = seabed(this.site.terrain, p.x, p.z) + this.size < limit;
    if (room && p.y < limit + 0.5) {
      p.y = limit;
      b.vel.y = Math.min(0, b.vel.y);
      return;
    }
    // Sheets can overlap, so leaving one can lead into the next.
    for (let i = 0; i < 6 && this.underIce(p); i++) {
      const f = this.env.floes.find((x) => Math.hypot(x.pos.x - p.x, x.pos.z - p.z) < x.radius)!;
      const d = Math.hypot(p.x - f.pos.x, p.z - f.pos.z);
      const k = d > 0.01 ? (f.radius + 0.01) / d : 0;
      p.x = k ? f.pos.x + (p.x - f.pos.x) * k : f.pos.x + f.radius + 0.01;
      p.z = f.pos.z + (p.z - f.pos.z) * k;
    }
    if (room && this.underIce(p)) p.y = limit;
  }
  private gap: { from: Vec3; to: Vec3 } | null = null;
  /** The nearest open water. It is kept until the Player has moved, so that the way never wavers. */
  private airAbove(): Vec3 {
    const p = this.active.pos;
    const old = this.gap;
    const near = old && Math.hypot(old.from.x - p.x, old.from.z - p.z) < 3;
    if (old && (near || this.returning) && !this.underIce(old.to)) return old.to;
    const to = this.openWater();
    this.gap = { from: { ...p }, to };
    return to;
  }

  /** Which side the Submarine is passing an animal on: -1 or 1, and 0 when nothing is in the way. */
  private passing = 0;
  private clearFor = 0;
  /**
   * Goes round animals that are in the way and will not move, such as a giant clam in shallow water. With several
   * close together it follows the outside of the whole group, so that it never stops in a corner between two.
   */
  private goRound(dt: number) {
    const b = this.body;
    const speed = Math.hypot(b.vel.x, b.vel.z);
    this.clearFor += dt;
    if (this.clearFor > 3) this.passing = 0;
    if (this.robot || speed < 0.1) return;
    // The way to each animal that it touches, one metre long.
    const touching: { x: number; z: number }[] = [];
    for (const a of [...this.agents, ...this.life]) {
      if (a.gone || a.pos.y > 0 || !(HELD_STYLES.has(a.spec.style) || HELD.has(a.doing))) continue;
      if (dist(a.pos, b.pos) > subRoom(a) + 0.4) continue;
      const x = a.pos.x - b.pos.x;
      const z = a.pos.z - b.pos.z;
      const away = Math.hypot(x, z);
      if (away > 0.01) touching.push({ x: x / away, z: z / away });
    }
    const first = touching.find((n) => b.vel.x * n.x + b.vel.z * n.z > 0.05 * speed);
    if (!first) return;
    // It keeps to the side that it started on, so it never swings to and fro in front of the animal.
    this.passing ||= b.vel.x * first.z - b.vel.z * first.x > 0 ? 1 : -1;
    this.clearFor = 0;
    const along = touching.map((n) => ({ x: n.z * this.passing, z: -n.x * this.passing }));
    const way = along.find((w) => touching.every((n) => w.x * n.x + w.z * n.z < 0.05));
    if (!way) return;
    b.pos.x += (way.x * speed - b.vel.x) * dt;
    b.pos.z += (way.z * speed - b.vel.z) * dt;
  }

  /**
   * The Submarine never comes closer to a Creature than this, whoever is moving. An animal that swims freely is
   * led round the vessel. The vessel gives way to one that is attached, resting or hiding.
   */
  private keepClear(dt: number) {
    const b = this.body;
    this.goRound(dt);
    const all = [...this.agents, ...this.life];
    for (const a of all) {
      if (a.gone || a.pos.y > 0 || HELD_STYLES.has(a.spec.style) || HELD.has(a.doing)) continue;
      // Nor is one that is eating what has sunk, or one with nowhere deep enough to go.
      if (a.spec.scavenges && a.doing === 'feed') continue;
      const was = { ...a.pos };
      if (!moveOut(a.pos, b.pos, subRoom(a))) continue;
      confine(this.site.terrain, this.env.solids, a.pos, null, Math.min(1, a.size * 0.25), 0.05);
      if (tooShallow(this.site.terrain, a, a.pos.x, a.pos.z)) a.pos = was;
    }
    // Moving clear of one animal can bring the vessel closer to another, so it looks again.
    for (let i = 0; i < 6; i++) {
      let moved = false;
      for (const a of all)
        if (!a.gone && a.pos.y <= 0 && moveOut(b.pos, a.pos, subRoom(a) - 0.01)) moved = true;
      if (!moved) break;
      confine(this.site.terrain, this.env.solids, b.pos, b.vel, RADIUS[this.way], SURFACE - 0.15);
      b.pos.y = Math.max(b.pos.y, this.floorLimit());
    }
  }

  /** Real divers steer up and down with their breath. The body answers a moment later. */
  private breathe(rise: number, dt: number) {
    this.lungs += clamp(clamp(rise, -1, 1) - this.lungs, -0.8 * dt, 0.8 * dt);
    if (Math.abs(rise) < 0.05) this.lungs *= Math.exp(-0.7 * dt);
    return this.lungs * 0.6;
  }
  /** Waits at 5 metres on the way up, as real divers do. */
  private stopping(dt: number) {
    const stop = sceneDepth(this.scale, 5);
    if (!this.opts.safetyStop || this.way !== 'scuba' || this.safetyDone || this.quest?.course.animal) {
      // It can be turned off in the settings, even in the middle of the wait.
      this.safety = null;
      return false;
    }
    if (this.safety === null) {
      if (this.deepest < 8 || this.body.pos.y < stop) return false;
      this.safety = SAFETY_SECONDS;
      // Something to spot while waiting.
      this.bringBy(0.12, 15);
      this.events.push({ type: 'safety', done: false });
    }
    this.safety -= dt;
    this.body.pos.y += clamp(stop - this.body.pos.y, -0.6 * dt, 0.6 * dt);
    if (this.safety <= 0) {
      this.safety = null;
      this.safetyDone = true;
      this.events.push({ type: 'safety', done: true });
    }
    return true;
  }
  endStop() {
    if (this.safety !== null) this.safety = 0;
  }

  /** Swimming beside an animal, or catching food as one. */
  private company(dt: number) {
    const q = this.quest;
    const s = q?.step;
    if (!q || !s) return;
    if (s.kind === 'with' && s.creature) {
      const id = q.companion(this.watch())?.id;
      const a = this.agents.find((x) => x.id === id);
      if (!a) return;
      const half = a.size * a.scale * 0.5;
      const least = half + 2.5;
      const d = dist(a.pos, this.body.pos);
      if (d < least && d > 0.01) {
        // A respectful distance is kept for the Player, whatever the controls say.
        const k = Math.min(1, dt * 3) * ((least - d) / d);
        this.body.pos.x += (this.body.pos.x - a.pos.x) * k;
        this.body.pos.y += (this.body.pos.y - a.pos.y) * k;
        this.body.pos.z += (this.body.pos.z - a.pos.z) * k;
      }
      const room = roomFor(a, this.opts.calm) + 0.2;
      if (this.crowding >= 0) {
        this.crowding = Math.max(0, this.crowding + (d < room + 0.6 ? dt : -dt * 0.5));
        if (this.crowding > 3) {
          // It has had enough, and swims off faster than anybody can follow.
          this.crowding = -14;
          const k = 45 / Math.max(0.1, d);
          a.target = v3(
            a.pos.x + (a.pos.x - this.body.pos.x) * k,
            a.pos.y,
            a.pos.z + (a.pos.z - this.body.pos.z) * k,
          );
          a.pace = 3.2;
          this.follow = false;
          this.tapTarget = null;
          this.events.push({ type: 'crowded', creature: a.creature });
        }
      }
      if (this.crowding < -5 && a.doing !== 'surface') {
        a.doing = 'flee';
        a.timer = 1;
      }
      if (this.crowding < 0) this.crowding = Math.min(0, this.crowding + dt);
      // It glides in a wide circle, slowly enough to keep up with.
      else {
        const c = q.place ?? v3();
        const ang = Math.atan2(a.pos.z - c.z, a.pos.x - c.x) + 0.35;
        const ring = 16 + half;
        a.stay = ring + 10;
        a.home = { ...c };
        a.target = v3(c.x + Math.cos(ang) * ring, c.y, c.z + Math.sin(ang) * ring);
        a.pace = Math.min(1.5, a.spec.speed);
        if (a.doing !== 'surface' && a.doing !== 'flee') a.doing = 'swim';
        a.timer = Math.max(a.timer, 1);
      }
      if (this.follow) this.tapTarget = d > room + 1.6 ? this.allowed(a.pos) : null;
    } else if (s.kind === 'catch' && s.creature) {
      for (const a of this.agents) {
        if (a.creature !== s.creature || a.gone) continue;
        // It still swims away, but never so fast that it cannot be caught.
        a.pace = a.doing === 'flee' && this.animal ? this.animal.behaviour.speed * QUARRY : undefined;
        if (dist(a.pos, this.body.pos) < 1.8) {
          // The fish is simply gone, with a few bubbles.
          a.gone = true;
          a.pos.y = -900;
          q.caught++;
          this.events.push({ type: 'caught' });
          break;
        }
      }
    }
  }
  /** Tapping the animal keeps the Player beside it. */
  follow = false;

  /** Guides someone who seems lost, and rewards someone who waits. */
  private lostAndFound(dt: number) {
    if (this.returning) return;
    const p = this.active.pos;
    this.still =
      Math.hypot(this.active.vel.x, this.active.vel.y, this.active.vel.z) < 0.35 ? this.still + dt : 0;
    const wait = this.opts.calm ? 12 : 25;
    if (this.site.props.includes('reference') && this.still >= wait && !this.visited) {
      this.visited = this.bringBy(0.8, 42);
    }
    if (this.still === 0) this.visited = false;
    // Two minutes in a small area with walls around it usually means that someone cannot find the way.
    if (this.caves.length && !this.autopilot) {
      this.wander += dt;
      if (dist(p, this.lastWander) > 18) {
        this.lastWander = { ...p };
        this.wander = 0;
      }
      const inside = this.caves.some((c) => c.points.some((x) => dist(x, p) < 5)) || p.y < -4;
      if (this.wander > 75 && inside) {
        this.wander = 0;
        this.lost = 40;
        this.events.push({ type: 'lost' });
      }
      this.lost = Math.max(0, this.lost - dt);
    }
  }
  private visited = false;
  /** Asks an animal to swim past in front of the Player, one that has not been scanned if there is one. */
  private bringBy(least: number, from: number) {
    const p = this.active.pos;
    const shy = this.agents
      .filter(
        (a) =>
          a.size >= least &&
          a.leader === null &&
          a.spec.style !== 'fixed' &&
          a.spec.style !== 'fly' &&
          !a.spec.clings &&
          // Nobody is called away from the land or the ice.
          a.pos.y < 0 &&
          -a.spec.depth[0] >= p.y - 4 &&
          dist(a.pos, p) > Math.min(14, from),
      )
      .sort((x, y) => Number(this.scanned.has(x.creature)) - Number(this.scanned.has(y.creature)))[0];
    if (!shy) return false;
    const f = forwardOf(this.active.yaw, 0);
    const near = shy.size * 0.5 + (least < 0.8 ? 5 : 9);
    shy.target = v3(p.x + f.x * near, clamp(p.y, -shy.spec.depth[1], -1.5), p.z + f.z * near);
    if (dist(shy.pos, p) > from + 3) {
      shy.pos = v3(p.x + f.x * from + 12, shy.target.y, p.z + f.z * from);
      confine(this.site.terrain, this.env.solids, shy.pos, null, 1, -0.5);
    }
    this.events.push({ type: 'visit', creature: shy.creature });
    return true;
  }
  /** Seconds for which the way out is shown. */
  lost = 0;
  /** The way out: the nearest end of a cave, a gap in the ice, or the open water by the Boat. */
  wayOut(): Vec3 {
    const p = this.active.pos;
    const c = this.caves.find((x) => x.points.some((y) => dist(y, p) < 5));
    if (c) return dist(c.from, p) < dist(c.to, p) ? c.from : c.to;
    if (this.iceAbove()) return this.airAbove();
    return this.exit ?? v3(0, Math.min(-2, p.y + 6), this.startZ);
  }

  private pilotLook = { yaw: 0, pitch: 0 };
  /** Guided autopilot: visits Creatures, new ones first, and slows down so that a Scan can be finished. */
  private pilot(dt: number): SwimInput {
    const b = this.active;
    const lowest = this.floorLimit();
    // Following an echo means asking for one first.
    if (this.quest?.step?.kind === 'echo') this.ping();
    if (this.quest?.step?.kind === 'map') {
      const gap = this.quest.gap(b.pos);
      if (gap) {
        // It sends out Sonar as it goes, and heads for the nearest gap.
        this.ping();
        const y = clamp(b.pos.y, Math.max(lowest + 1, seabed(this.site.terrain, gap.x, gap.z) + 6), -4);
        const to = v3(gap.x, y, gap.z);
        this.turnTowards(to, dt);
        return steerTo(b, to, 6, dt, 0.7) ?? noInput();
      }
    }
    const goal = this.quest?.step && this.quest.goal(this.watch());
    const friend = this.quest?.step?.kind === 'with' ? this.quest.companion(this.watch()) : null;
    if (friend) {
      const s = steerTo(b, friend.pos, roomFor(friend, this.opts.calm) + 1.8, dt, 0.7);
      // Close enough, it holds still and keeps the animal in view.
      this.turnTowards(friend.pos, dt);
      return s ?? noInput();
    }
    if (goal) {
      const s = steerTo(
        b,
        v3(goal.x, Math.max(goal.y, lowest + 1), goal.z),
        this.quest!.step!.kind === 'photo' ? 4 : 0.6,
        dt,
        0.7,
      );
      this.turnTowards(s ? goal : null, dt);
      return s ?? noInput();
    }
    if (!this.autoTarget || this.seconds > this.autoTarget.until) {
      const options = this.agents
        .filter((a) => a.pos.y > lowest - 4 && (this.isSub() || a.pos.y > -SCUBA_WARNING))
        .map((a) => ({
          a,
          cost:
            // Anything new comes first, however far away it is.
            dist(a.pos, b.pos) +
            (this.scanned.has(a.creature) ? 1000 : 0) +
            (a.doing === 'haulout' ? 500 : 0),
        }))
        .sort((x, y) => x.cost - y.cost);
      const pick = options[0]?.a;
      // Long enough to get there and Scan it.
      const speed = (this.isSub() ? HANDLING.submarine : HANDLING.scuba).speed * 0.6;
      this.autoTarget = pick
        ? { agent: pick.id, until: this.seconds + 20 + dist(pick.pos, b.pos) / speed }
        : null;
    }
    const a = this.agents.find((x) => x.id === this.autoTarget?.agent);
    if (!a) {
      this.turnTowards(null, dt);
      return noInput();
    }
    this.turnTowards(a.pos, dt);
    if (this.scanned.has(a.creature) && dist(a.pos, b.pos) < 14 && this.autoTarget!.until - this.seconds > 5)
      this.autoTarget!.until = this.seconds + 5;
    const reach = scanRange(this.isSub() ? 'submarine' : 'scuba', a.size);
    const stop = Math.max(reach, inTheAir(a) ? AIR_RANGE : 0) * 0.55;
    // For a bird it comes up to the surface, and then keeps looking at it.
    const up = inTheAir(a) && b.pos.y < EYES_OUT + 0.2;
    const s = up
      ? steerTo(
          b,
          v3(b.pos.x + (a.pos.x - b.pos.x) * 0.2, 1.5, b.pos.z + (a.pos.z - b.pos.z) * 0.2),
          0.2,
          dt,
          0.7,
        )
      : steerTo(b, a.pos, stop, dt, 0.7);
    if (s) return { ...s, forward: s.forward * 0.75 };
    // Right above it, the animal is out of view, so it backs away. Otherwise it holds still.
    const under = Math.atan2(b.pos.y - a.pos.y, Math.hypot(a.pos.x - b.pos.x, a.pos.z - b.pos.z));
    return under > 0.75 ? { ...noInput(), forward: -0.4 } : noInput();
  }
  /** Turns the view gently: the turn itself speeds up and slows down, so there is never a sudden swing. */
  private turnTowards(p: Vec3 | null, dt: number) {
    const b = this.active;
    let yaw = 0;
    let pitch = 0;
    if (p) {
      const flat = Math.hypot(p.x - b.pos.x, p.z - b.pos.z);
      if (flat > 0.5) yaw = wrapAngle(Math.atan2(-(p.x - b.pos.x), -(p.z - b.pos.z)) - b.yaw);
      pitch = clamp(Math.atan2(p.y - b.pos.y, flat), -0.7, 0.7) - b.pitch;
    }
    this.pilotTurn.yaw = ease(this.pilotTurn.yaw, clamp(yaw * 1.2, -0.7, 0.7), 2.5, dt);
    this.pilotTurn.pitch = ease(this.pilotTurn.pitch, clamp(pitch * 1.2, -0.42, 0.42), 2.5, dt);
    this.pilotLook = { yaw: this.pilotTurn.yaw * dt, pitch: this.pilotTurn.pitch * dt };
  }
  /** How fast the autopilot is turning now, in radians each second. */
  private pilotTurn = { yaw: 0, pitch: 0 };

  private look(dt: number) {
    const b = this.active;
    const vessel = this.robot ? 'robot' : this.isSub() ? 'submarine' : this.way;
    const list = this.agents
      // Through the waves nobody can make out a bird. With a head above the water it can be seen from far away.
      .filter((a) => dist(a.pos, b.pos) < 60 && (!inTheAir(a) || b.pos.y > EYES_OUT))
      .map((a) => ({
        item: { id: a.id, creature: a.creature, pos: a.pos, size: a.size * a.scale },
        score: inView(
          b.pos,
          b.yaw,
          b.pitch,
          { id: a.id, creature: a.creature, pos: a.pos, size: a.size },
          Math.max(scanRange(vessel, a.size), inTheAir(a) ? AIR_RANGE : 0),
        ),
      }));
    const fresh = list.filter((c) => !this.scannedNow.includes(c.item.creature));
    const done = this.returning ? null : stepScan(this.scan, fresh, dt, 1 / this.opts.scanTime);
    if (this.scan.creature && this.scan.creature !== this.lastScanTarget)
      this.events.push({ type: 'scanStart', creature: this.scan.creature });
    this.lastScanTarget = this.scan.creature;
    if (done) {
      this.scanned.add(done);
      this.scannedNow.push(done);
      const at = this.agents.find((x) => x.creature === done)?.pos ?? b.pos;
      this.marks.push({ kind: 'scan', creature: done, pos: [at.x, at.y, at.z], at: this.seconds });
      this.scan = noScan();
      this.events.push({ type: 'scan', creature: done });
    }
    // Watching a Scanned Creature do something adds a Fact.
    const watched = new Set<string>();
    for (const c of list) {
      if (c.score <= 0.15 || !this.scanned.has(c.item.creature)) continue;
      const a = this.agents.find((x) => x.id === c.item.id)!;
      // Calm Mode shows no hunting, so watching the hunter swim past counts instead and no Fact is lost.
      const resting = a.doing === 'patrol' || a.doing === 'swim' || a.doing === 'school';
      const hunter = a.spec.hunts || a.spec.special?.includes('hunt');
      const doing = this.opts.calm && hunter && resting ? 'hunt' : a.doing;
      const key = `${a.creature}:${doing}`;
      if (watched.has(key)) continue;
      watched.add(key);
      const t = (this.seenFor.get(key) ?? 0) + dt;
      if (t >= 1.2 && t - dt < 1.2) this.events.push({ type: 'behaviour', creature: a.creature, doing });
      this.seenFor.set(key, t);
    }
  }

  private breatheAndDepth(dt: number) {
    const depth = this.depth;
    this.deepest = Math.max(this.deepest, depth);
    const zone = zoneAt(depth);
    if (zone !== this.zone) {
      this.zone = zone;
      this.events.push({ type: 'zone', zone });
    }
    if (this.deepest - this.lastMetres > (this.isSub() ? 25 : 3)) {
      this.lastMetres = this.deepest;
      this.events.push({ type: 'metres', metres: this.deepest });
    }
    if (this.animal) return this.holdBreath(dt);
    if (this.way !== 'scuba' || this.returning) return;
    const before = this.air;
    this.air = Math.max(
      AIR_RETURN * 0.5,
      breathe(this.air, dt * (this.scooter ? 0.9 : 1), !this.opts.airLimit),
    );
    const n = airNotice(before, this.air);
    if (n) this.events.push({ type: 'air', level: n });
    if (n === 'return') this.finish();
    if (depth > SCUBA_WARNING && !this.warnedNear) {
      this.warnedNear = true;
      this.events.push({ type: 'depth', level: 'near' });
    }
    if (depth < SCUBA_WARNING - 3) this.warnedNear = false;
    if (depth > SCUBA_LIMIT) {
      // A scooter carries a lot of speed, so the descent stops here and does not glide on past the limit.
      this.body.vel.y = Math.max(0, this.body.vel.y);
      this.events.push({ type: 'depth', level: 'past' });
      this.finish();
    }
  }

  /** The animal that the Player is swimming as. */
  get animal() {
    return this.quest?.course.animal ? creature(this.quest.course.animal) : null;
  }
  /** Penguins and seals hold their breath. When it runs low the animal heads up by itself, and it always gets there. */
  private holdBreath(dt: number) {
    const b = this.body;
    if (b.pos.y > -1 && !this.underIce(b.pos)) {
      this.air = Math.min(1, this.air + dt * 0.4);
      if (this.air > 0.95 && this.gasping) {
        this.gasping = false;
        this.tapTarget = null;
      }
      return;
    }
    this.air = Math.max(0.05, this.air - dt / BREATH_SECONDS);
    if (!this.gasping && this.air > 0.8) return;
    // It keeps to one place once it has chosen, so that it never wavers under the ice.
    const up = this.gasping && this.tapTarget ? this.tapTarget : this.openWater();
    // It leaves early enough to swim there at its real speed, with some air to spare.
    const needed = (dist(b.pos, up) / this.animal!.behaviour.speed + 8) / BREATH_SECONDS;
    if (!this.gasping && this.air < Math.max(0.25, needed)) {
      this.gasping = true;
      this.events.push({ type: 'breath' });
    }
    if (this.gasping) this.tapTarget = up;
  }
  private gasping = false;
  /** Swims to the air by the shortest way, and straight up at the end. */
  private headUp(to: Vec3, input: SwimInput, dt: number): SwimInput {
    const b = this.body;
    const d = dist(b.pos, to) || 1;
    const turn = Math.hypot(to.x - b.pos.x, to.z - b.pos.z) > 1.5 ? wrapAngle(yawTo(b.pos, to) - b.yaw) : 0;
    const f = { x: -Math.sin(b.yaw), z: -Math.cos(b.yaw) };
    const [x, z] = [(to.x - b.pos.x) / d, (to.z - b.pos.z) / d];
    b.pitch = 0;
    return {
      forward: x * f.x + z * f.z,
      strafe: -x * f.z + z * f.x,
      rise: (to.y - b.pos.y) / d,
      yaw: clamp(turn, -1.2 * dt, 1.2 * dt) + input.yaw,
      pitch: 0,
    };
  }
  /** Solid ice overhead, where nothing can come up to breathe. */
  underIce(p: Vec3) {
    const over = (c: Vec3, r: number) => Math.hypot(c.x - p.x, c.z - p.z) < r;
    // A breathing hole is far too small for the Submarine.
    const holes = this.isSub() && !this.robot ? [] : this.env.holes;
    return this.env.floes.some((f) => over(f.pos, f.radius)) && !holes.some((h) => over(h, 1.4));
  }
  /** The nearest place to breathe: straight up, a breathing hole or the edge of the ice. */
  private openWater(): Vec3 {
    const p = this.active.pos;
    // Aiming just above the surface means that it does not stop short of the air.
    const at = (x: number, z: number) => v3(x, 0.2, z);
    if (!this.underIce(p)) return at(p.x, p.z);
    const most = this.site.terrain.half - 6;
    const nearest = (list: Vec3[]) =>
      list
        .filter((c) => Math.max(Math.abs(c.x), Math.abs(c.z)) < most && !this.underIce(c))
        .sort((a, b) => dist(p, a) - dist(p, b))[0] as Vec3 | undefined;
    const hole = nearest(this.env.holes.map((h) => at(h.x, h.z)));
    // Looks for the edge of the ice in wider and wider rings.
    for (let r = 1.5; r < 60 && !(hole && dist(p, hole) < r); r += 1.5) {
      const ring = Array.from({ length: 24 }, (_, i) => (i / 24) * Math.PI * 2);
      const edge = nearest(ring.map((a) => at(p.x + Math.cos(a) * r, p.z + Math.sin(a) * r)));
      if (edge) return hole && dist(p, hole) < dist(p, edge) ? hole : edge;
    }
    // The water by the Boat is always open.
    return hole ?? at(0, this.startZ);
  }

  /** The Buddy swims just ahead and to one side, and turns to point at Creatures that are new to the Player. */
  private stepBuddy(dt: number) {
    const b = this.buddy!;
    const p = this.body;
    const right = { x: Math.cos(p.yaw), z: -Math.sin(p.yaw) };
    const f = forwardOf(p.yaw, 0);
    const goal = v3(
      p.pos.x + right.x * 4 + f.x * 5,
      p.pos.y - 0.7 + Math.sin(this.seconds * 0.7) * 0.15,
      p.pos.z + right.z * 4 + f.z * 5,
    );
    const k = 1 - Math.exp(-1.3 * dt);
    const dx = goal.x - b.pos.x;
    const dz = goal.z - b.pos.z;
    b.pos.x += dx * k;
    b.pos.y += (goal.y - b.pos.y) * k;
    b.pos.z += dz * k;
    confine(this.site.terrain, this.env.solids, b.pos, null, 0.5);
    b.timer -= dt;
    const target = this.agents.find((a) => a.id === b.pointing);
    const face = target
      ? Math.atan2(-(target.pos.x - b.pos.x), -(target.pos.z - b.pos.z))
      : Math.hypot(dx, dz) > 0.6
        ? Math.atan2(-dx, -dz)
        : p.yaw;
    b.yaw = wrapAngle(b.yaw + clamp(wrapAngle(face - b.yaw), -2 * dt, 2 * dt));
    if (b.timer <= 0) {
      if (b.pointing !== null || b.signal) {
        b.pointing = null;
        b.signal = null;
        b.timer = 9;
      } else {
        const next = this.agents
          .filter((a) => !this.scanned.has(a.creature) && a.pos.y > -SCUBA_LIMIT)
          .sort((x, y) => dist(x.pos, p.pos) - dist(y.pos, p.pos))[0];
        b.timer = 5;
        if (next && dist(next.pos, p.pos) < 40) {
          b.pointing = next.id;
          b.signal = 'look';
          this.events.push({ type: 'point', creature: next.creature });
        }
      }
    }
  }
}

/** A stable number for a plan, so that the same choices give the same Dive. */
export const planSeed = (p: DivePlan) => hashString(JSON.stringify(p));

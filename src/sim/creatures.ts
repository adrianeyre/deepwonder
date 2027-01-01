import { clamp, dist, ease, flatDist, rng, v3, wrapAngle, yawTo, type Rng, type Vec3 } from './math';
import { confine, seabed, slopeAt, type Solid, type TerrainSpec } from './terrain';

/** What a Creature can be seen doing. Behaviour Facts refer to these names. */
export const DOINGS = [
  'swim',
  'school',
  'feed',
  'sand',
  'hide',
  'rest',
  'surface',
  'flee',
  'patrol',
  'crawl',
  'hold',
  'hunt',
  'haulout',
  'toboggan',
  'leap',
  'lunge',
  'fluke',
  'jet',
  'fold',
  'close',
  'glow',
  'gape',
  'camouflage',
  'clean',
  /** On stiff wings: a seabird that soars, or a flyingfish above the waves. */
  'glide',
  /** A bird that drops into the sea and comes up again. */
  'plunge',
] as const;
export type Doing = (typeof DOINGS)[number];

/** What the seabed around an animal looks like. */
export type Backdrop = 'sand' | 'coral' | 'seagrass';

export type Style =
  | 'school'
  | 'roam'
  | 'patrol'
  | 'bottom'
  | 'fixed'
  | 'anemone'
  | 'drift'
  | 'swarm'
  /** Above the water. */
  | 'fly'
  /** Sits on the surface, as resting seabirds do. */
  | 'float';

export interface BehaviourSpec {
  style: Style;
  /** Number of individuals. */
  count: number;
  /** Depth band in scene metres below the surface. */
  depth: [number, number];
  /** Metres each second. */
  speed: number;
  /** How close the Player can come before it moves away. */
  shy: number;
  /** Seconds between breaths for air-breathers. */
  breath?: number;
  /** Behaviours that it shows from time to time. */
  special?: Doing[];
  /** Lives this close to the seabed. */
  hugsBottom?: boolean;
  /** How high it flies above the water, in metres. */
  air?: [number, number];
  /** Drifts right at the surface. A number is how far its middle is above the water, times its size. */
  floats?: boolean | number;
  /** Leaves the water onto ice or shore. */
  haulsOut?: boolean;
  /** Also rests on dry land, and not only on sea ice. A number is how many of them do. */
  ashore?: true | number;
  /** The Creature that it is seen hunting. */
  hunts?: string;
  /** Feeds on the seabed, on rock or among plants, instead of in open water. */
  grazes?: boolean;
  /** What it grazes on, where that grows at the Dive Site. */
  eats?: 'seagrass' | 'coral';
  /** Hides in the small spaces under the sea ice, a group together. */
  underIce?: boolean;
  /** What it swims through with its mouth open, such as a swarm of krill. */
  feedsOn?: string;
  /** Stays among mangrove roots, and tucks itself in between them to hide. */
  shelters?: boolean;
  /** Hides by covering itself with sand. */
  buries?: boolean;
  /** Walks to what has sunk to the seabed, and eats there. */
  scavenges?: boolean;
  /** Holds on to a plant of this kind with its tail. */
  holds?: 'seagrass';
  /** A rare sight, which is not there on every Dive. */
  rare?: boolean;
  when?: 'day' | 'night';
  /** It spends the whole Dive resting or tucked away, unless the Player comes too close. */
  asleep?: 'rest' | 'hide';
  seasons?: ('spring' | 'summer' | 'autumn' | 'winter')[];
  tide?: 'low' | 'high';
  /** Preferred part of the Dive Site, from -1 (deep side) to 1 (shallow side). */
  side?: number;
  group?: boolean;
  /** Lives this far from the foot of a hydrothermal chimney, in metres. 0 is on the chimney itself. */
  vent?: [number, number];
  /** Holds on to another animal, and now and then swims beside it. */
  clings?: Clings;
  /** Walks along the edge of the sea, on what the tide has left dry and in the first few centimetres of water. */
  wades?: boolean;
}
export interface Clings {
  to: string;
  /** Where it holds on: how far towards the head from the middle, and how far up, as parts of the length of its host. */
  at: [number, number][];
}

export interface Agent {
  id: number;
  creature: string;
  pos: Vec3;
  vel: Vec3;
  yaw: number;
  pitch: number;
  size: number;
  /** Size of this individual compared with the usual size. */
  scale: number;
  doing: Doing;
  /** Seconds left in the current behaviour. */
  timer: number;
  /** Seconds until the next breath. */
  air: number;
  home: Vec3;
  target: Vec3;
  leader: number | null;
  /** 0 to 1: how far through its special pose it is (mouth open, folded, closed). */
  pose: number;
  spec: BehaviourSpec;
  flock: number;
  offset: Vec3;
  /** The moment in its swimming movement, in radians, when a scene decides it instead of its speed. */
  beat?: number;
  /** Keeps it within this many metres of its home. */
  stay?: number;
  /** Slows it down, so that the Player can keep up. */
  pace?: number;
  /** Seconds spent on the way down to feed. */
  descent?: number;
  /** Seconds left to reach the food that it has chosen. It opens its mouth only when it gets there. */
  seeking?: number;
  /** The plant or coral that it is eating from, or on its way to. */
  meal?: Food | null;
  /** What an animal with camouflage is matching. */
  backdrop?: Backdrop;
  /** Where it is hiding, or on its way to hide. */
  nook?: Vec3 | null;
  /** The ice that it is climbing onto, or resting on. */
  perch?: Floe | null;
  /** Lives on the land beside the Boat, and swims in the water in front of it. */
  local?: boolean;
  /** 0 to 1: how much of it is under the sand. */
  buried?: number;
  /** On its way to something that has sunk, to eat it. */
  hungry?: boolean;
  /** 0 to 1: how far it has settled onto the seabed to rest. */
  settled?: number;
  /** Caught by the animal that the Player is swimming as. */
  gone?: boolean;
  /** Seconds since a flyingfish left the water, or since a diving bird turned to come back up. */
  aloft?: number;
}

/** A plant or coral that something eats from. */
export interface Food extends Vec3 {
  /** The open place at the edge of a coral where an animal eats. A coral inside a thicket has none. */
  stand?: { x: number; z: number };
}
export interface Floe {
  pos: Vec3;
  radius: number;
  height: number;
}
/** The level side of the land beside the Boat. */
export interface Shore extends Floe {
  /** The direction of the water in front of it, in radians from east towards south. */
  face: number;
}
/** A chimney of a hydrothermal vent. */
export interface Vent {
  /** The middle of its foot, on the seabed. */
  pos: Vec3;
  height: number;
  /** How wide its foot is. */
  radius: number;
}
/** Something large that has sunk, which feeds the animals of the deep seabed. */
export interface Fall {
  pos: Vec3;
  /** Which way its head points. */
  yaw: number;
  /** In metres. */
  length: number;
}
export interface Surroundings {
  terrain: TerrainSpec;
  solids: Solid[];
  floes: Floe[];
  /** The land beside the Boat, at a place where animals come ashore. */
  shore?: Shore;
  holes: Vec3[];
  vents?: Vent[];
  /** Large dead fish that have sunk to the seabed. */
  falls?: Fall[];
  /** How wide the only open water is, from the middle, where the rest has a roof of rock. Birds stay over it. */
  opening?: number;
  /** Every other animal that is there, for one that rides on another. */
  others?: Agent[];
  /** The middle of each tangle of mangrove roots, on the seabed. */
  roots?: Vec3[];
  /** Where the plants and corals that animals graze on or hold stand, on the seabed. */
  pastures?: Record<string, Food[]>;
}
export interface Observer {
  pos: Vec3;
  /** How noticeable the Player is: a scooter is noisy, drifting quietly is not. */
  noise: number;
  calm: boolean;
  /** Extra clear water to keep, for the Submarine. */
  keepAway: number;
  /** Too dark for anything to cast a shadow. */
  dark?: boolean;
}

/** The room that an animal wants, in metres from its middle. Calm Mode gives large animals more. */
export const roomFor = (
  a: { size: number; scale: number; spec: { shy: number } },
  calm: boolean,
  noise = 1,
) => (a.spec.shy + a.size * a.scale * 0.5) * noise * (calm && a.size > 3.5 ? 2.2 : 1);

/** How much room its body takes, from the middle. The seabed and rocks never come closer than this. */
export const RADIUS = (a: Pick<Agent, 'size' | 'scale'>) => clamp(a.size * a.scale * 0.22, 0.08, 3);

/** Somewhere at the right distance from a chimney. */
function ventSpot(env: Surroundings, spec: BehaviourSpec, r: Rng): Vec3 {
  const t = env.terrain;
  const [min, max] = spec.vent!;
  let p = v3();
  for (let i = 0; i < 40; i++) {
    const v = env.vents![Math.floor(r() * env.vents!.length)];
    const a = r() * Math.PI * 2;
    const d = v.radius + min + r() * (max - min);
    p = v3(v.pos.x + Math.cos(a) * d, 0, v.pos.z + Math.sin(a) * d);
    // A crowd that lives on the chimney covers its sides, not only the seabed around it.
    p.y =
      spec.style === 'swarm' && min === 0
        ? v.pos.y + v.height * (0.12 + r() * 0.5)
        : seabed(t, p.x, p.z) + 0.15;
    const clear = env.vents!.every((o) => flatDist(o.pos, p) >= o.radius + min);
    if (clear && Math.max(Math.abs(p.x), Math.abs(p.z)) < t.half - 14) return p;
  }
  return p;
}

/** How far from the middle of a tree its roots reach, in metres. */
export const ROOTS = 1.5;
/** How many of the nearest trees a young animal chooses from, so that it seldom crosses open water. */
const NEARBY = 4;
/** Somewhere among the roots of a tree that stands in water of the right depth. */
function rootSpot(env: Surroundings, spec: BehaviourSpec, r: Rng, from?: Vec3): Vec3 {
  const t = env.terrain;
  const [min, max] = spec.depth;
  const inside = env.roots!.filter((p) => Math.max(Math.abs(p.x), Math.abs(p.z)) < t.half - 14);
  const deep = inside.filter((p) => -p.y >= min + 0.6 && -p.y <= max);
  let list = deep.length ? deep : inside;
  if (from) list = [...list].sort((a, b) => flatDist(a, from) - flatDist(b, from)).slice(0, NEARBY);
  const o = list[Math.floor(r() * list.length)];
  const a = r() * Math.PI * 2;
  const d = Math.sqrt(r()) * ROOTS;
  const x = o.x + Math.cos(a) * d;
  const z = o.z + Math.sin(a) * d;
  const floor = seabed(t, x, z);
  const up = spec.hugsBottom ? 0.15 : 0.4 + r() * Math.max(0, Math.min(1.4, -floor - min - 0.4));
  return v3(x, floor + up, z);
}

/** How far above the seabed an animal swims when it drifts just above it, in metres. */
const HOVER: [number, number] = [0.8, 2.6];
/** Which animals drift close to the seabed, and never leave their own depths. */
const hovers = (s: BehaviourSpec) => s.style === 'drift' && !!s.hugsBottom;
/** Whether an animal that lives only on the deepest seabed would be out of its depth here. */
export const tooShallow = (t: TerrainSpec, a: Agent, x: number, z: number) =>
  (hovers(a.spec) && -seabed(t, x, z) < a.spec.depth[0]) ||
  // Nothing swims through a rock wall.
  (!!t.pads && !ABOVE.has(a.spec.style) && seabed(t, x, z) > a.pos.y + 0.4);

/** Beside a plant that it can hold, in water of the right depth and on the side of the Dive Site that suits it. */
function stemSpot(env: Surroundings, spec: BehaviourSpec, r: Rng): Vec3 {
  const { half } = env.terrain;
  const inside = env.pastures![spec.holds!].filter((p) => Math.max(Math.abs(p.x), Math.abs(p.z)) < half - 14);
  const [min, max] = spec.depth;
  const deep = inside.filter((p) => -p.y >= min && -p.y <= max);
  const near = deep.filter((p) => spec.side === undefined || Math.abs(p.z / half - spec.side) < 0.25);
  const list = [near, deep, inside].find((l) => l.length) ?? env.pastures![spec.holds!];
  const p = list[Math.floor(r() * list.length)];
  return v3(p.x, seabed(env.terrain, p.x, p.z) + 0.15, p.z);
}

/** A place in the air, or on open water between the ice. */
function airSpot(env: Surroundings, spec: BehaviourSpec, r: Rng): Vec3 {
  const most = env.opening ?? env.terrain.half - 14;
  const [low, high] = spec.style === 'fly' ? (spec.air ?? [5, 12]) : [0, 0];
  let p = v3();
  for (let i = 0; i < 30; i++) {
    p = v3((r() * 2 - 1) * most, low + r() * (high - low), (r() * 2 - 1) * most);
    if (env.opening && Math.hypot(p.x, p.z) > env.opening - 5) continue;
    const open =
      seabed(env.terrain, p.x, p.z) < -0.6 && env.floes.every((f) => flatDist(f.pos, p) > f.radius + 1);
    if (spec.style === 'fly' || open) return p;
  }
  return p;
}
const ABOVE = new Set<Style>(['fly', 'float']);
/** Whether an animal is in the air, where it can only be seen from the surface. */
export const inTheAir = (a: Pick<Agent, 'pos' | 'spec'>) => ABOVE.has(a.spec.style) && a.pos.y > 0;
/** What a bird does besides flying or floating. */
const BIRD_DOINGS = new Set<Doing>(['glide', 'feed', 'hunt', 'plunge']);
/** How far ahead a bird comes down to the water, and how far from the Player it has to be, in metres. */
const SWOOP = 14;
const CLEAR = 9;
/** The longest that a bird takes to come down to the water, or to dive and come up again, in seconds. */
const LONG_DIVE = 16;
/** A place ahead of a bird where it can touch the water: not on ice or land, and not beside the Player. */
function waterAhead(a: Agent, env: Surroundings, player: Observer, r: Rng, away: number): Vec3 | null {
  const most = env.terrain.half - 8;
  for (let i = 0; i < 12; i++) {
    const yaw = a.yaw + (r() - 0.5) * (0.6 + i * 0.5);
    const p = v3(a.pos.x - Math.sin(yaw) * away, 0, a.pos.z - Math.cos(yaw) * away);
    if (Math.max(Math.abs(p.x), Math.abs(p.z)) > most || flatDist(p, player.pos) < CLEAR) continue;
    if (seabed(env.terrain, p.x, p.z) > -1.2) continue;
    if (env.opening && Math.hypot(p.x, p.z) > env.opening - 3) continue;
    if (env.floes.every((f) => flatDist(f.pos, p) > f.radius + 2)) return p;
  }
  return null;
}
/** Chooses what a bird does next: one of its own behaviours, and then ordinary flying or floating again. */
function nextForBird(a: Agent, env: Surroundings, player: Observer, r: Rng) {
  const own = (a.spec.special ?? []).filter((x) => BIRD_DOINGS.has(x) && !(player.calm && x === 'hunt'));
  const flying = a.spec.style === 'fly';
  const next = a.doing === 'swim' || a.doing === 'rest' ? own[Math.floor(r() * own.length)] : undefined;
  const at = next && next !== 'glide' ? waterAhead(a, env, player, r, flying ? SWOOP : 1.5) : null;
  a.aloft = undefined;
  if (!next || (next !== 'glide' && !at)) {
    a.doing = 'swim';
    a.timer = 6 + r() * 8;
    a.target = airSpot(env, a.spec, r);
    return;
  }
  a.doing = next;
  a.timer = next === 'glide' ? 9 + r() * 6 : LONG_DIVE;
  if (!at) return;
  const [shallow, deep] = a.spec.depth;
  const floor = -seabed(env.terrain, at.x, at.z) - 0.8;
  at.y =
    next === 'plunge' ? -Math.min(floor, Math.max(1, shallow + (deep - shallow) * (0.4 + r() * 0.6))) : 0;
  a.target = at;
}
/** How high above the water a bird is when it takes food from the surface, as a part of its length. */
const SKIM = 0.3;
/** The top of a small wave, in metres. Even the smallest bird stays above it. */
const CREST = 0.16;
/** Seconds that it stays there. */
const SKIM_SECONDS = 7;
/** A bird that is diving, or on its way back up. True when it is back where it started from. */
function plunge(a: Agent, top: number, dt: number) {
  const s = a.spec;
  const fast = Math.max(s.speed, 2.5);
  if (a.aloft === undefined) {
    // Down: head first and fast through the air, and slower under the water.
    head(a, a.target, a.pos.y > 0 ? fast * 1.7 : Math.min(fast, 3.2), dt, 1.6);
    if (a.pos.y > 0) a.pitch = ease(a.pitch, -1.15, 3, dt);
    if (a.pos.y <= a.target.y + 0.35 || a.timer < LONG_DIVE * 0.45) a.aloft = 0;
  } else {
    a.aloft += dt;
    const ahead = v3(a.pos.x - Math.sin(a.yaw) * 5, top + 1, a.pos.z - Math.cos(a.yaw) * 5);
    head(a, ahead, a.pos.y > 0 ? fast : Math.min(fast, 2.6), dt);
    a.vel.y = Math.max(a.vel.y, 1.2);
  }
  return a.aloft !== undefined && a.pos.y >= top;
}
/** One step of a bird above the water or on it. */
function stepBird(a: Agent, env: Surroundings, player: Observer, dt: number, r: Rng) {
  const s = a.spec;
  const flying = s.style === 'fly';
  const own = s.special?.some((x) => BIRD_DOINGS.has(x));
  if (player.calm && a.doing === 'hunt') a.timer = 0;
  if (own && a.timer <= 0 && a.doing !== 'plunge') nextForBird(a, env, player, r);
  else if (
    a.doing !== 'feed' &&
    a.doing !== 'hunt' &&
    a.doing !== 'plunge' &&
    (flatDist(a.pos, a.target) < (flying ? 6 : 1) || a.timer <= 0)
  ) {
    a.target = airSpot(env, s, r);
    if (!own) a.timer = 40;
  }
  const most = env.terrain.half - 6;
  const move = () => {
    a.pos.x = clamp(a.pos.x + a.vel.x * dt, -most, most);
    a.pos.y += a.vel.y * dt;
    a.pos.z = clamp(a.pos.z + a.vel.z * dt, -most, most);
  };
  const low = flying ? (s.air ?? [5, 12])[0] : 0;
  if (a.doing === 'plunge') {
    const done = plunge(a, low, dt);
    move();
    a.pos.y = Math.max(a.pos.y, seabed(env.terrain, a.pos.x, a.pos.z) + 0.3);
    if (!done) return;
    a.timer = 0;
    nextForBird(a, env, player, r);
    if (!flying) a.pitch = 0;
    return;
  }
  if (flying) {
    const was = a.pos.y;
    if (a.doing === 'feed' || a.doing === 'hunt') {
      // Down to the water, along it for a few seconds just above the waves, and up again.
      const skim = Math.max(CREST, a.size * a.scale * SKIM);
      const there = a.pos.y < skim + 0.25;
      if (there && a.aloft === undefined) {
        a.aloft = 0;
        a.timer = SKIM_SECONDS;
      }
      const on = v3(a.pos.x - Math.sin(a.yaw) * 6, skim, a.pos.z - Math.cos(a.yaw) * 6);
      const ice = env.floes.some((f) => flatDist(f.pos, on) < f.radius + 1);
      const near = a.aloft !== undefined && (ice || flatDist(on, player.pos) < CLEAR - 3);
      if (near) a.timer = 0;
      head(a, a.aloft === undefined ? v3(a.target.x, skim, a.target.z) : on, s.speed * (there ? 0.5 : 1), dt);
      if (there) a.pitch = ease(a.pitch, 0.12, 3, dt);
      move();
      a.pos.y = Math.max(a.pos.y, skim);
      return;
    }
    if (!own) a.doing = 'swim';
    head(a, a.target, s.speed, dt, a.size > 1.5 ? 1 : 0.5);
    a.pos.x += a.vel.x * dt;
    // After it has been down at the water it climbs back, and does not jump.
    a.pos.y = Math.max(Math.min(low, was), a.pos.y + Math.max(a.vel.y, was < low ? 1.5 : -99) * dt);
    a.pos.z += a.vel.z * dt;
    return;
  }
  // On the water it paddles a little, rests, and moves off when somebody comes close.
  const close = flatDist(a.pos, player.pos) < s.shy + a.size;
  if (close) a.target = v3(a.pos.x * 2 - player.pos.x, 0, a.pos.z * 2 - player.pos.z);
  a.doing = close || Math.sin(a.timer * 0.35 + a.id) > 0.1 ? 'swim' : 'rest';
  if (a.doing === 'swim') head(a, v3(a.target.x, a.pos.y, a.target.z), s.speed * (close ? 1.6 : 0.6), dt);
  else settle(a, dt);
  a.pitch = 0;
  a.pos.x = clamp(a.pos.x + a.vel.x * dt, -most, most);
  a.pos.z = clamp(a.pos.z + a.vel.z * dt, -most, most);
  a.pos.y = a.size * a.scale * 0.13 + Math.sin(a.timer * 1.1 + a.id) * 0.04;
}

/** How long a flyingfish stays above the water, in seconds, and how high it goes, in metres. */
const FLIGHT = 5;
const FLIGHT_HEIGHT = 0.9;
/** One step of a flyingfish that swims up, leaves the water, glides above the waves and drops back in. */
function stepGlide(a: Agent, env: Surroundings, player: Observer, dt: number, r: Rng) {
  const most = env.terrain.half - 10;
  const fast = a.spec.speed * 2.2;
  // It goes away from the Player, and never out of the Dive Site.
  const out = Math.max(Math.abs(a.pos.x), Math.abs(a.pos.z)) > most - 12;
  const near = flatDist(a.pos, player.pos) < 12;
  if (out) turn(a, Math.atan2(a.pos.x, a.pos.z), 2.5, dt);
  else if (near && a.aloft === undefined) turn(a, yawTo(player.pos, a.pos), 2.5, dt);
  a.vel.x = ease(a.vel.x, -Math.sin(a.yaw) * fast, 2.5, dt);
  a.vel.z = ease(a.vel.z, -Math.cos(a.yaw) * fast, 2.5, dt);
  if (a.aloft === undefined) {
    a.vel.y = ease(a.vel.y, 2.6, 2.5, dt);
    if (a.pos.y > 0.25) a.aloft = 0;
  } else {
    a.aloft += dt;
    const t = a.aloft / FLIGHT;
    const goal = 0.25 + FLIGHT_HEIGHT * Math.sin(Math.min(1, t) * Math.PI);
    a.vel.y = t < 1 ? clamp((goal - a.pos.y) * 3, -1.2, 1.6) : ease(a.vel.y, -2.4, 3, dt);
    if (a.pos.y < -1) {
      a.aloft = undefined;
      a.doing = a.leader === null ? 'swim' : 'school';
      a.timer = 8 + r() * 8;
      if (a.leader === null) a.target = spot(env, a.spec, r);
    }
  }
  a.pitch = ease(a.pitch, clamp(Math.atan2(a.vel.y, fast), -0.6, 0.6), 4, dt);
  a.pose = ease(a.pose, a.aloft !== undefined && a.aloft < FLIGHT ? 1 : 0, 6, dt);
  a.pos.x += a.vel.x * dt;
  a.pos.y += a.vel.y * dt;
  a.pos.z += a.vel.z * dt;
}

/** How long an animal holds on before it lets go for a while, in seconds. */
const HOLDING = 16;
/** One step of an animal that rides on a larger one. Returns false when there is nothing for it to ride on. */
function stepRider(a: Agent, agents: Agent[], env: Surroundings, dt: number, r: Rng): boolean {
  const { to, at } = a.spec.clings!;
  const hosts = [...agents, ...(env.others ?? [])].filter((b) => b.creature === to && !b.gone);
  if (!hosts.length) return false;
  const host = hosts[Math.floor(a.id / at.length) % hosts.length];
  const long = host.size * host.scale;
  const [along, up] = at[a.id % at.length];
  const c = Math.cos(host.pitch);
  const f = v3(-Math.sin(host.yaw) * c, Math.sin(host.pitch), -Math.cos(host.yaw) * c);
  // Up, as the host has it, when it swims with its head higher or lower than its tail.
  const u = v3(Math.sin(host.yaw) * f.y, c, Math.cos(host.yaw) * f.y);
  const place = (ahead: number, above: number) =>
    v3(
      host.pos.x + f.x * ahead + u.x * above,
      host.pos.y + f.y * ahead + u.y * above,
      host.pos.z + f.z * ahead + u.z * above,
    );
  const grip = place(along * long, up * long);
  if (a.settled === undefined) {
    // It is already holding on when the Dive begins.
    a.doing = 'hold';
    a.timer = HOLDING + r() * 10;
    a.pos = { ...grip };
    a.settled = 1;
  }
  if (a.timer <= 0) {
    a.doing = a.doing === 'hold' ? 'swim' : 'hold';
    a.timer = a.doing === 'hold' ? HOLDING + r() * 10 : 5 + r() * 4;
  }
  const beside = place(along * long, up * long - 0.5 - a.size);
  const goal = a.doing === 'hold' ? grip : beside;
  const gap = dist(a.pos, goal);
  const was = { ...a.pos };
  // It swims up to its host the first time and after it let go, and then moves as one with it.
  const most = (Math.hypot(host.vel.x, host.vel.y, host.vel.z) + a.spec.speed) * dt;
  const k = a.doing === 'hold' && a.settled === 1 ? 1 : Math.min(1, most / (gap || 1));
  a.pos = v3(
    a.pos.x + (goal.x - a.pos.x) * k,
    a.pos.y + (goal.y - a.pos.y) * k,
    a.pos.z + (goal.z - a.pos.z) * k,
  );
  a.settled = a.doing === 'hold' && gap < 0.06 ? 1 : a.doing === 'hold' ? a.settled : 0;
  a.vel = v3((a.pos.x - was.x) / dt, (a.pos.y - was.y) / dt, (a.pos.z - was.z) / dt);
  a.yaw = host.yaw;
  a.pitch = host.pitch;
  return true;
}

/** One step of a bird that walks along the edge of the sea. It walks off when somebody comes close. */
function stepWader(a: Agent, env: Surroundings, player: Observer, dt: number, r: Rng) {
  const t = env.terrain;
  const [min, max] = a.spec.depth;
  const fits = (x: number, z: number) => {
    const d = -seabed(t, x, z);
    return d >= min && d <= max && Math.max(Math.abs(x), Math.abs(z)) < t.half - 4;
  };
  const close = flatDist(a.pos, player.pos) < a.spec.shy + a.size;
  if (close) a.doing = 'flee';
  else if (a.timer <= 0 || a.doing === 'flee') {
    const own = (a.spec.special ?? []).filter((x) => x === 'feed' || x === 'rest');
    a.doing = a.doing === 'crawl' && own.length ? own[Math.floor(r() * own.length)] : 'crawl';
    a.timer = a.doing === 'crawl' ? 5 + r() * 8 : 5 + r() * 6;
  }
  if (a.doing === 'feed' || a.doing === 'rest') settle(a, dt);
  else {
    if (flatDist(a.pos, a.target) < 0.5 || !fits(a.target.x, a.target.z) || close)
      for (let i = 0; i < 20; i++) {
        const way = close ? yawTo(player.pos, a.pos) + (r() - 0.5) * (0.5 + i * 0.3) : r() * Math.PI * 2;
        const far = 2 + r() * 5;
        const x = a.pos.x - Math.sin(way) * far;
        const z = a.pos.z - Math.cos(way) * far;
        if (!fits(x, z)) continue;
        a.target = v3(x, 0, z);
        break;
      }
    head(a, v3(a.target.x, a.pos.y, a.target.z), a.spec.speed * (close ? 2.2 : 1), dt, 1.6);
    const x = a.pos.x + a.vel.x * dt;
    const z = a.pos.z + a.vel.z * dt;
    if (fits(x, z) || !fits(a.pos.x, a.pos.z)) {
      a.pos.x = x;
      a.pos.z = z;
    } else a.target = { ...a.home };
  }
  a.pitch = 0;
  a.pose = ease(a.pose, a.doing === 'feed' ? 1 : 0, 2.2, dt);
  a.pos.y = seabed(t, a.pos.x, a.pos.z) + 0.02;
}

function spot(env: Surroundings, spec: BehaviourSpec, r: Rng, from?: Vec3): Vec3 {
  if (ABOVE.has(spec.style)) return airSpot(env, spec, r);
  if (spec.holds && env.pastures?.[spec.holds]?.length) return stemSpot(env, spec, r);
  if (spec.vent && env.vents?.length) return ventSpot(env, spec, r);
  if (spec.shelters && env.roots?.length) return rootSpot(env, spec, r, from);
  const t = env.terrain;
  let best: Vec3 | null = null;
  for (let i = 0; i < 60; i++) {
    const x = (r() * 2 - 1) * (t.half - 14);
    const side = spec.side;
    const z =
      side === undefined
        ? (r() * 2 - 1) * (t.half - 14)
        : clamp(side + (r() - 0.5) * 0.5, -0.85, 0.85) * t.half;
    const floor = seabed(t, x, z);
    // Nothing starts on the sheer side of a rock wall.
    if (-floor < t.shallow - 20) continue;
    const [min, max] = spec.depth;
    if (spec.hugsBottom || spec.style === 'bottom' || spec.style === 'fixed' || spec.style === 'anemone') {
      const up = hovers(spec) ? HOVER[0] + r() * (HOVER[1] - HOVER[0]) : 0.15;
      const p = v3(x, floor + up, z);
      if (!best) best = p;
      if (-floor >= min && -floor <= max && slopeAt(t, x, z) < 0.9) return p;
    } else {
      const deepest = Math.min(max, -floor - 1.5);
      if (deepest > min) return v3(x, -(min + r() * (deepest - min)), z);
      if (!best) best = v3(x, Math.max(floor + 1.5, -max), z);
    }
  }
  return best ?? v3(0, -5, 0);
}

/** The flattest places that it finds at the right depth for something to have sunk to, well apart. */
export function sinkFish(env: Surroundings, spec: BehaviourSpec, many: number, r: Rng): Fall[] {
  const out: Fall[] = [];
  for (let n = 0; n < many; n++) {
    let best = v3();
    let least = Infinity;
    for (let i = 0; i < 24; i++) {
      const p = spot(env, spec, r);
      const near = out.some((f) => flatDist(f.pos, p) < 40) ? 5 : 0;
      const bad = slopeAt(env.terrain, p.x, p.z) + near;
      if (bad < least) [best, least] = [p, bad];
    }
    best.y = seabed(env.terrain, best.x, best.z);
    out.push({ pos: best, yaw: r() * Math.PI * 2, length: 0.9 });
  }
  return out;
}
/** Where one animal stands to eat, so that several fit round the same fish. */
function seat(a: Agent, f: Fall): Vec3 {
  const along = ((a.id % 3) - 1) * f.length * 0.27;
  const side = (a.id % 2 ? 1 : -1) * (f.length * 0.1 + a.size * a.scale * 0.5);
  const s = Math.sin(f.yaw);
  const c = Math.cos(f.yaw);
  return v3(f.pos.x - s * along + c * side, f.pos.y, f.pos.z - c * along - s * side);
}

/** How far round the land animals go in and out of the water, on each side of the way it faces, in radians. */
export const BAY = 0.75;
/** The way from the middle of the land to an animal, kept to the side where the shore is low. */
const bayward = (s: Shore, p: Vec3) =>
  s.face + clamp(wrapAngle(Math.atan2(p.z - s.pos.z, p.x - s.pos.x) - s.face), -BAY, BAY);
/** Where animals cross the edge of the land in one direction: the last dry place, and the first deep one. */
export function landing(env: Surroundings, shore: Shore, angle: number): { dry: number; wet: number } {
  let dry = shore.radius * 0.6;
  let d = dry;
  for (; d < shore.radius * 3; d += 0.25) {
    const y = seabed(env.terrain, shore.pos.x + Math.cos(angle) * d, shore.pos.z + Math.sin(angle) * d);
    if (y > 0.55) dry = d;
    if (y < -1.1) break;
  }
  return { dry, wet: d };
}
const onShore = (shore: Shore, angle: number, d: number, y: number) =>
  v3(shore.pos.x + Math.cos(angle) * d, y, shore.pos.z + Math.sin(angle) * d);
/** A place to stand on the land, close to the water. */
function standing(env: Surroundings, shore: Shore, angle: number, r: Rng): Vec3 {
  const p = onShore(shore, angle, landing(env, shore, angle).dry - 0.4 - r() * 2.4, 0);
  p.y = seabed(env.terrain, p.x, p.z);
  return p;
}

/** Somewhere to swim to next. Animals that live on the land stay in the water in front of it. */
function roam(a: Agent, env: Surroundings, r: Rng, from?: Vec3): Vec3 {
  const shore = env.shore;
  if (!a.local || !shore) return spot(env, a.spec, r, from);
  const [min, max] = a.spec.depth;
  const most = env.terrain.half - 14;
  for (let i = 0; i < 30; i++) {
    const angle = shore.face + (r() - 0.5) * 2.2;
    const p = onShore(shore, angle, landing(env, shore, angle).wet + 2 + r() * 16, 0);
    // Near the surface, where the light is good and the Player starts.
    const deepest = Math.min(max, 9, -seabed(env.terrain, p.x, p.z) - 1);
    if (deepest <= min || Math.max(Math.abs(p.x), Math.abs(p.z)) > most) continue;
    p.y = -(min + r() * (deepest - min));
    return p;
  }
  return spot(env, a.spec, r, from);
}

/** How far ahead of the whale the bottom of its deep dive is, in metres. */
const DIVE_AHEAD = 40;
/** The bottom of a deep dive: a little way ahead, over the deepest water there, and near the limit of its range. */
function deepDive(a: Agent, env: Surroundings, r: Rng): Vec3 {
  const t = env.terrain;
  const most = t.half - 14;
  const [min, max] = a.spec.depth;
  let best = v3(a.pos.x, 0, a.pos.z);
  let floor = seabed(t, best.x, best.z);
  for (let i = 0; i < 9; i++) {
    const yaw = a.yaw + (i - 4) * 0.35;
    const x = clamp(a.pos.x - Math.sin(yaw) * DIVE_AHEAD, -most, most);
    const z = clamp(a.pos.z - Math.cos(yaw) * DIVE_AHEAD, -most, most);
    const y = seabed(t, x, z);
    if (y < floor) {
      floor = y;
      best = v3(x, 0, z);
    }
  }
  const deepest = Math.max(min, Math.min(max, -floor - 1.5));
  best.y = -(min + (deepest - min) * (0.75 + r() * 0.25));
  return best;
}

/** How many of a kind that does not live in groups are on the land, unless it says. The others are out at sea. */
const LOCALS = 3;
/** How far a grazing animal goes for its food, in metres. */
const FORAGE = 14;
/** The nearest food of the right kind that it can go to without coming towards the Player. */
function meal(a: Agent, env: Surroundings, player: Observer): Food | null {
  const all = a.spec.eats ? (env.pastures?.[a.spec.eats] ?? []) : [];
  const away = roomFor(a, player.calm) + player.keepAway + a.size;
  let best: Food | null = null;
  let least = FORAGE;
  for (const p of all) {
    if (a.spec.eats === 'coral' && !p.stand) continue;
    const d = flatDist(p, a.pos);
    if (d < least && -p.y <= a.spec.depth[1] && dist(p, player.pos) > away) {
      best = p;
      least = d;
    }
  }
  return best;
}

/** Starts the Dive with animals on the land, which go into the water one after another. */
export function bringAshore(agents: Agent[], env: Surroundings, r: Rng) {
  const shore = env.shore;
  if (!shore) return;
  const kinds = [...new Set(agents.filter((a) => a.spec.ashore).map((a) => a.creature))];
  kinds.forEach((kind, k) => {
    const all = agents.filter((a) => a.creature === kind);
    const { group, ashore } = all[0].spec;
    const locals = group ? all : all.slice(0, typeof ashore === 'number' ? ashore : LOCALS);
    // Each kind has its own part of the shore.
    const middle = kinds.length > 1 ? (k / (kinds.length - 1) - 0.5) * BAY * 1.2 : 0;
    const wide = (BAY * 1.4) / kinds.length;
    locals.forEach((a, i) => {
      const angle = shore.face + middle + ((i + 0.5) / locals.length - 0.5) * wide;
      a.local = true;
      a.pos = standing(env, shore, angle, r);
      a.home = { ...a.pos };
      a.target = { ...a.pos };
      a.vel = v3();
      a.yaw = Math.atan2(-Math.cos(angle), -Math.sin(angle));
      a.perch = shore;
      a.doing = 'haulout';
      a.timer = 6 + k * 3 + (a.leader === null ? i * 7 : 60);
    });
  });
}

export interface Population {
  creature: string;
  size: number;
  spec: BehaviourSpec;
}

export function populate(env: Surroundings, list: Population[], seed: number, density = 1): Agent[] {
  const out: Agent[] = [];
  let id = 1;
  let flock = 1;
  for (const p of list) {
    const r = rng(seed + id * 97 + p.creature.length * 13);
    const n = p.spec.count > 12 ? Math.max(8, Math.round(p.spec.count * density)) : p.spec.count;
    const grouped = p.spec.style === 'school' || p.spec.style === 'swarm' || p.spec.group;
    const perFlock =
      p.spec.style === 'anemone' ? 3 : grouped ? Math.max(6, Math.ceil(n / Math.ceil(n / 60))) : 1;
    let home = v3();
    let leader: number | null = null;
    for (let i = 0; i < n; i++) {
      if (i % perFlock === 0) {
        home = spot(env, p.spec, r);
        // Animals that eat what sinks gather near it.
        if (p.spec.scavenges && env.falls?.length) {
          const f = env.falls[i % env.falls.length];
          const turned = r() * Math.PI * 2;
          const away = 1.5 + r() * 4;
          home = v3(f.pos.x + Math.cos(turned) * away, 0, f.pos.z + Math.sin(turned) * away);
          home.y = seabed(env.terrain, home.x, home.z) + 0.15;
        }
        leader = null;
        flock++;
      }
      const spread = p.spec.style === 'swarm' ? 4.5 : Math.max(0.5, p.size * 2.2) * Math.cbrt(perFlock);
      const offset = v3((r() - 0.5) * spread, (r() - 0.5) * spread * 0.6, (r() - 0.5) * spread);
      const first = i % perFlock === 0;
      // In a clownfish group the largest fish is the female and the next largest is the male.
      const scale =
        p.spec.style === 'anemone' ? [1.15, 0.85, 0.6][i % 3] : p.spec.count > 1 ? 0.88 + r() * 0.24 : 1;
      const pos = first ? { ...home } : v3(home.x + offset.x, home.y + offset.y, home.z + offset.z);
      const rooted = grouped && p.spec.style === 'fixed';
      if (rooted) {
        // A colony stands on the seabed, each at its own place and as far apart as its burrows are.
        const [min, max] = p.spec.depth;
        for (let n = 0; n < 12 && !first; n++) {
          const way = r() * Math.PI * 2;
          const away = Math.sqrt(r()) * Math.max(1, p.size * 0.5 * Math.sqrt(perFlock));
          pos.x = home.x + Math.cos(way) * away;
          pos.z = home.z + Math.sin(way) * away;
          const deep = -seabed(env.terrain, pos.x, pos.z);
          if (deep >= min && deep <= max) break;
        }
        pos.y = seabed(env.terrain, pos.x, pos.z) + 0.15;
      }
      const a: Agent = {
        id,
        creature: p.creature,
        pos,
        vel: v3(),
        // They all face the current.
        yaw: rooted ? 0.6 + (r() - 0.5) * 0.5 : r() * Math.PI * 2,
        pitch: 0,
        size: p.size,
        scale,
        doing:
          p.spec.asleep ??
          (p.spec.style === 'fixed'
            ? 'hold'
            : p.spec.style === 'bottom'
              ? 'rest'
              : grouped
                ? 'school'
                : 'swim'),
        timer: 2 + r() * 10,
        air: (p.spec.breath ?? 0) * (0.3 + r() * 0.7),
        home: { ...home },
        target: p.spec.vent || p.spec.scavenges ? { ...home } : spot(env, p.spec, r, home),
        leader,
        pose: 0,
        spec: p.spec,
        flock,
        offset,
        // Vent animals never leave their own chimney.
        ...(p.spec.vent ? { stay: p.spec.style === 'swarm' ? 1.5 : 4 } : {}),
      };
      if (first && grouped) leader = id;
      if (!ABOVE.has(p.spec.style) && !p.spec.wades)
        confine(env.terrain, env.solids, a.pos, null, RADIUS(a), -0.3);
      out.push(a);
      id++;
    }
  }
  return out;
}

const turn = (a: Agent, yaw: number, rate: number, dt: number) => {
  a.yaw = wrapAngle(a.yaw + clamp(wrapAngle(yaw - a.yaw), -rate * dt, rate * dt));
};

function head(a: Agent, to: Vec3, speed: number, dt: number, agility = 1) {
  const dx = to.x - a.pos.x;
  const dy = to.y - a.pos.y;
  const dz = to.z - a.pos.z;
  const d = Math.hypot(dx, dy, dz) || 1;
  const rate = (a.size > 5 ? 0.5 : a.size > 1.5 ? 0.9 : 2.2) * agility;
  turn(a, Math.atan2(-dx, -dz), rate, dt);
  const f = { x: -Math.sin(a.yaw), z: -Math.cos(a.yaw) };
  const flat = Math.hypot(dx, dz) / d;
  const facing = 0.35 + 0.65 * Math.max(0, (f.x * dx + f.z * dz) / (Math.hypot(dx, dz) || 1));
  a.vel.x = ease(a.vel.x, f.x * speed * flat * facing, 1.8, dt);
  a.vel.z = ease(a.vel.z, f.z * speed * flat * facing, 1.8, dt);
  a.vel.y = ease(a.vel.y, (dy / d) * speed, 1.8, dt);
  const pitch = Math.atan2(a.vel.y, Math.hypot(a.vel.x, a.vel.z) + 0.05);
  a.pitch = ease(a.pitch, clamp(pitch, -1.1, 1.1), 2, dt);
  return d;
}

const settle = (a: Agent, dt: number) => {
  a.vel.x = ease(a.vel.x, 0, 2.5, dt);
  a.vel.y = ease(a.vel.y, 0, 2.5, dt);
  a.vel.z = ease(a.vel.z, 0, 2.5, dt);
  a.pitch = ease(a.pitch, 0, 2, dt);
};

/** What a group does together. Anything else, such as resting on the ice, each animal does for itself. */
const SHARED = new Set<Doing>(['swim', 'school', 'patrol', 'feed', 'glow', 'lunge', 'gape', 'hunt', 'flee']);
/** How far away the ice can be for an animal that wants to hide under it, in metres. */
const ICE_NEAR = 45;
/** How far below the surface an animal hides under the ice, which is about a metre and a half thick there. */
const UNDER_ICE = 2.1;
const ON_ICE = new Set<Doing>(['haulout', 'toboggan', 'leap']);
const LEAP_SECONDS = 1.4;
/** How long a deep dive goes on before anything else, in seconds. */
const DIVE_SECONDS = 25;
/** How long an animal looks for its food before it gives up, in seconds. */
const SEEK_SECONDS = 45;
/** The longest that a seal swims down to rest on the seabed, in seconds. */
const DOWN = 40;

/** A place in the water beside the ice, on the side that the animal comes from. */
function beside(floe: Floe, from: Vec3, turned = 0): Vec3 {
  const ang = Math.atan2(from.z - floe.pos.z, from.x - floe.pos.x) + turned;
  const d = floe.radius + 1.2;
  return v3(floe.pos.x + Math.cos(ang) * d, -0.3, floe.pos.z + Math.sin(ang) * d);
}
const nearest = <T>(list: T[], at: (x: T) => Vec3, p: Vec3): T | null =>
  list.reduce<T | null>((a, b) => (a && flatDist(at(a), p) <= flatDist(at(b), p) ? a : b), null);

/** Longer than this, in metres, an animal is too big for a breathing hole and needs open water. */
const WHALE = 5;
/** The nearest open water with room for a whale, or for a family of them, to come up and dive again. */
function openWater(a: Agent, env: Surroundings): Vec3 | null {
  const room = a.size + (a.spec.group ? 6 : 0);
  const most = env.terrain.half - 6;
  for (let d = 6; d <= 60; d += 6)
    for (let i = 0; i < 12; i++) {
      // Straight ahead first, then further and further round to each side.
      const yaw = a.yaw + Math.ceil(i / 2) * (i % 2 ? 1 : -1) * (Math.PI / 6);
      const p = v3(a.pos.x - Math.sin(yaw) * d, -0.1, a.pos.z - Math.cos(yaw) * d);
      if (Math.max(Math.abs(p.x), Math.abs(p.z)) > most) continue;
      if (env.floes.every((f) => flatDist(f.pos, p) > f.radius + room)) return p;
    }
  return null;
}

/** Heads for the air: beside some ice that it will climb onto, at a breathing hole, or straight ahead. */
function goUp(a: Agent, env: Surroundings, r: Rng, lead?: Agent) {
  a.doing = 'surface';
  a.timer = 99;
  a.seeking = 0;
  if (a.local && env.shore && (!lead || lead.perch === env.shore)) {
    const s = env.shore;
    const angle = bayward(s, lead ? lead.target : a.pos) + (lead ? a.offset.x / s.radius : 0);
    a.perch = s;
    a.target = onShore(s, angle, landing(env, s, angle).wet, -0.3);
    return;
  }
  a.perch = lead ? lead.perch : a.spec.haulsOut && r() < 0.5 ? nearest(env.floes, (f) => f.pos, a.pos) : null;
  const big = a.size > WHALE;
  const hole = big ? null : nearest(env.holes, (h) => h, a.pos);
  const open = big && !lead && env.floes.length ? openWater(a, env) : null;
  if (a.perch)
    a.target = beside(a.perch, lead ? lead.pos : a.pos, lead ? (a.offset.x / a.perch.radius) * 0.4 : 0);
  else if (hole) a.target = { ...hole };
  else if (open) a.target = open;
  else if (lead) a.target = v3(lead.target.x + a.offset.x, -0.1, lead.target.z + a.offset.z);
  else a.target = v3(a.pos.x - Math.sin(a.yaw) * 6, -0.1, a.pos.z - Math.cos(a.yaw) * 6);
}
/** Out of the water onto the ice, or off the ice into the water. */
function leapTo(a: Agent, to: Vec3) {
  a.doing = 'leap';
  a.timer = LEAP_SECONDS;
  a.home = { ...a.pos };
  a.target = to;
}

const POSES: Partial<Record<Doing, true>> = {
  lunge: true,
  fold: true,
  close: true,
  gape: true,
  feed: true,
  jet: true,
  fluke: true,
  glow: true,
};

/** How far above an animal something can be and still put it in the shade, in metres. */
const SHADE = 12;
/** How long an animal that noticed a shadow stays closed, in seconds. */
const WARY = 2.5;
/** Whether the Player or a large animal is passing overhead. */
function inShadow(a: Agent, agents: Agent[], player: Observer): boolean {
  if (player.dark) return false;
  const over = (p: Vec3, reach: number) =>
    p.y - a.pos.y > 0.4 && p.y - a.pos.y < SHADE && flatDist(p, a.pos) < reach + a.size * a.scale * 0.4;
  return (
    over(player.pos, 0.8 + player.keepAway * 0.6) ||
    agents.some((b) => b !== a && !b.gone && b.size * b.scale >= 0.9 && over(b.pos, b.size * b.scale * 0.4))
  );
}

/** Behaviours that something else starts, such as a shadow, a leap onto ice or a chance to hunt. */
const REACTIONS = new Set<Doing>([
  'close',
  'fold',
  'hunt',
  'toboggan',
  'haulout',
  'leap',
  'flee',
  'surface',
  'jet',
  'fluke',
  'sand',
]);

/** How close coral or seagrass has to be for an animal to match it, in metres. */
const BESIDE = 2.4;
/** How far from the middle of a coral an animal of the seabed stays, in metres, so that it is never lost inside one. */
const CLEAR_OF_CORAL = 1.7;
/** What an animal on the seabed has around it. */
export function backdropAt(env: Surroundings, p: Vec3): Backdrop {
  for (const kind of ['coral', 'seagrass'] as const)
    if (env.pastures?.[kind]?.some((q) => flatDist(q, p) < BESIDE)) return kind;
  return 'sand';
}
/** Metres each second that an animal of the seabed sinks after it has swum. */
const SINK = 0.7;
/** Brings an animal down to the seabed, without a jump. */
function land(a: Agent, env: Surroundings, dt: number) {
  const floor = seabed(env.terrain, a.pos.x, a.pos.z) + RADIUS(a) * 0.6;
  a.pos.y = a.pos.y > floor ? Math.max(floor, a.pos.y - SINK * dt) : floor;
}
/** Eases an animal of the seabed out from under the corals. */
function sidestep(a: Agent, env: Surroundings, dt: number) {
  for (const c of env.pastures?.coral ?? []) {
    const away = flatDist(c, a.pos);
    if (away >= CLEAR_OF_CORAL) continue;
    // From the very middle, any way out will do.
    const way = away > 0.01 ? Math.atan2(a.pos.x - c.x, a.pos.z - c.z) : a.id;
    const step = (CLEAR_OF_CORAL - away) * Math.min(1, dt * 1.5);
    a.pos.x += Math.sin(way) * step;
    a.pos.z += Math.cos(way) * step;
  }
}
/** How often an octopus swims to its next place by jet instead of crawling there. */
const JETS = 0.4;
/** How far above the seabed it jets, in metres. */
const JET_RISE = 0.9;

/** Where an animal hides: between the nearest roots, on the seabed below it, or where it is in open water. */
function nookFor(a: Agent, env: Surroundings): Vec3 {
  const s = a.spec;
  const root = s.shelters && env.roots ? nearest(env.roots, (p) => p, a.pos) : null;
  if (root) return v3(root.x, root.y + (s.hugsBottom ? RADIUS(a) : 0.6), root.z);
  if (s.style === 'school' || s.style === 'drift' || s.style === 'swarm') return { ...a.pos };
  return v3(a.pos.x, seabed(env.terrain, a.pos.x, a.pos.z) + RADIUS(a), a.pos.z);
}

function nextBehaviour(a: Agent, r: Rng) {
  const s = a.spec;
  if (s.asleep) {
    a.doing = s.asleep;
    a.timer = 20 + r() * 20;
    return;
  }
  const options: Doing[] = [];
  const calmBase: Doing =
    s.style === 'school' || s.style === 'swarm'
      ? 'school'
      : s.style === 'patrol'
        ? 'patrol'
        : s.style === 'bottom'
          ? 'crawl'
          : s.style === 'fixed'
            ? 'hold'
            : 'swim';
  for (const x of s.special ?? []) if (!REACTIONS.has(x)) options.push(x);
  const idle = a.doing !== calmBase;
  const pick = !idle && options.length ? options[Math.floor(r() * options.length)] : calmBase;
  // It walks to its food first. Eating starts when it gets there.
  a.hungry = pick === 'feed' && s.scavenges;
  if (a.hungry) {
    a.doing = 'crawl';
    a.timer = 90;
    return;
  }
  a.doing = pick;
  a.timer = pick === calmBase ? 7 + r() * 12 : pick === 'rest' ? 10 + r() * 12 : 5 + r() * 5;
}

/**
 * Moves every Creature. No behaviour here moves a Creature towards the Player: the Player is only ever
 * something to keep away from, so nothing can attack.
 */
export function stepCreatures(agents: Agent[], env: Surroundings, player: Observer, dt: number, r: Rng) {
  const byId = new Map<number, Agent>();
  for (const a of agents) byId.set(a.id, a);
  for (const a of agents) {
    if (a.gone) continue;
    const s = a.spec;
    a.timer -= dt;
    if (ABOVE.has(s.style)) {
      stepBird(a, env, player, dt, r);
      continue;
    }
    if (s.wades) {
      stepWader(a, env, player, dt, r);
      continue;
    }
    if (s.clings && stepRider(a, agents, env, dt, r)) continue;
    if (a.doing === 'glide') {
      stepGlide(a, env, player, dt, r);
      continue;
    }
    const space = roomFor(a, player.calm, player.noise) + player.keepAway;
    const d = dist(a.pos, player.pos);
    const crowded = d < space;
    const speed = a.pace ?? s.speed;

    if (s.style === 'fixed') {
      const shadow = d < Math.max(space, 2.4);
      if (s.special?.includes('close')) {
        if (shadow || inShadow(a, agents, player)) {
          a.doing = 'close';
          a.timer = WARY;
        } else if (a.timer <= 0) a.doing = 'hold';
      } else a.doing = shadow && s.special?.includes('hide') ? 'hide' : 'hold';
      a.pose = ease(a.pose, a.doing === 'hold' ? 0 : 1, 3, dt);
      continue;
    }

    // Hunting stops at once when Calm Mode is turned on.
    if (player.calm && a.doing === 'hunt') nextBehaviour(a, r);
    const lead = a.leader !== null ? byId.get(a.leader) : undefined;
    // Air-breathers go up before anything else. A group goes up, climbs out and dives in together.
    if (s.breath && a.doing !== 'surface' && !ON_ICE.has(a.doing)) {
      if (!lead) {
        a.air -= dt;
        if (a.air <= 0) goUp(a, env, r);
      } else if (lead.doing === 'surface' || (ON_ICE.has(lead.doing) && lead.perch)) goUp(a, env, r, lead);
    }

    const onIce = ON_ICE.has(a.doing);
    if (crowded && a.doing !== 'surface' && !onIce && a.doing !== 'fold') {
      if (s.special?.includes('fold')) {
        a.doing = 'fold';
        a.timer = 6;
      } else {
        a.doing = s.style === 'anemone' ? 'hide' : s.special?.includes('jet') ? 'jet' : 'flee';
        a.timer = 2.5;
      }
    }

    switch (a.doing) {
      case 'surface': {
        const up = head(a, a.target, speed * 1.1, dt);
        a.pos.y += clamp(a.target.y - a.pos.y, -1, 1) * Math.min(speed, 1.4) * dt * 0.5;
        // Ice and breathing holes are exact places. After half a minute any open water will do.
        const big = a.size > WHALE;
        // A whale that arrives at the edge of some ice slides out from under it before it breathes.
        const under =
          big && a.pos.y > -4 ? env.floes.find((f) => flatDist(f.pos, a.pos) < f.radius + 0.5) : null;
        if (under) {
          const away = flatDist(under.pos, a.pos) || 1;
          const step = Math.min(under.radius + 0.5 - away, 3 * dt);
          a.pos.x += ((a.pos.x - under.pos.x) / away) * step;
          a.pos.z += ((a.pos.z - under.pos.z) / away) * step;
        }
        const exact = (!!a.perch || (big ? env.floes : env.holes).length > 0) && a.timer > 69;
        if (
          a.timer <= 4 ||
          (!under &&
            (exact ? flatDist(a.pos, a.target) < (big ? a.size * 0.5 : 1.4) : a.pos.y > -0.6 || up < 0.7))
        ) {
          if (a.timer > 4) {
            if (a.perch && flatDist(a.pos, a.target) > 3) a.perch = null;
            a.timer = 4;
          }
          settle(a, dt);
          a.pos.y = ease(a.pos.y, -0.12, 2, dt);
          // Nobody in a group leaves the surface before the one that leads it.
          if (a.timer <= 0 && lead?.doing !== 'surface') {
            a.air = s.breath! * (0.8 + r() * 0.4);
            const floe = a.perch;
            if (floe && (!lead || ON_ICE.has(lead.doing))) {
              if (floe === env.shore) {
                leapTo(a, standing(env, env.shore, bayward(env.shore, a.pos), r));
                break;
              }
              const ang = Math.atan2(a.pos.z - floe.pos.z, a.pos.x - floe.pos.x);
              const d = floe.radius * 0.72 - r() * Math.min(2, floe.radius * 0.3);
              leapTo(a, v3(floe.pos.x + Math.cos(ang) * d, floe.height, floe.pos.z + Math.sin(ang) * d));
              break;
            }
            a.perch = null;
            if (s.special?.includes('fluke')) {
              // The tail goes up because a deep dive follows.
              a.doing = 'fluke';
              a.timer = 3.5;
              a.target = deepDive(a, env, r);
            } else {
              nextBehaviour(a, r);
              a.target = roam(a, env, r);
            }
          }
        }
        break;
      }
      case 'leap': {
        const t = clamp(1 - a.timer / LEAP_SECONDS, 0, 1);
        a.pos.x = a.home.x + (a.target.x - a.home.x) * t;
        a.pos.z = a.home.z + (a.target.z - a.home.z) * t;
        a.pos.y = a.home.y + (a.target.y - a.home.y) * t + Math.sin(t * Math.PI) * 1.2;
        turn(a, Math.atan2(-(a.target.x - a.home.x), -(a.target.z - a.home.z)), 6, dt);
        a.pitch = (0.5 - t) * 1.4;
        if (a.timer <= 0) {
          a.pitch = 0;
          a.vel = v3();
          a.pos = { ...a.target };
          if (a.target.y < 0) {
            a.doing = 'swim';
            a.perch = null;
            a.air = s.breath ?? 60;
            a.timer = 10;
            a.target = roam(a, env, r);
          } else {
            a.doing = 'haulout';
            a.timer = 14 + r() * 16;
            a.home = { ...a.pos };
          }
        }
        continue;
      }
      case 'haulout':
      case 'toboggan': {
        const floe = a.perch ?? nearest(env.floes, (f) => f.pos, a.pos);
        const shore = floe && floe === env.shore ? env.shore : null;
        // The low shore is level right up to the water. Ice is rounded at its edge.
        const rim = shore ? 0.88 : 0.72;
        if (floe) {
          a.pos.y = shore ? seabed(env.terrain, a.pos.x, a.pos.z) : floe.height;
          const pace = a.doing === 'toboggan' ? 0.9 : a.creature.includes('penguin') ? 0.22 : 0;
          // It walks about near the edge, where it climbed out.
          if (flatDist(a.pos, a.target) < 0.5 || flatDist(a.pos, floe.pos) > floe.radius * (rim + 0.08)) {
            const x = a.home.x + (r() - 0.5) * 5;
            const z = a.home.z + (r() - 0.5) * 5;
            const k = Math.min(1, (floe.radius * rim) / (Math.hypot(x - floe.pos.x, z - floe.pos.z) || 1));
            a.target = v3(floe.pos.x + (x - floe.pos.x) * k, floe.height, floe.pos.z + (z - floe.pos.z) * k);
          }
          if (pace) {
            turn(a, Math.atan2(-(a.target.x - a.pos.x), -(a.target.z - a.pos.z)), 1.4, dt);
            a.pos.x -= Math.sin(a.yaw) * pace * dt;
            a.pos.z -= Math.cos(a.yaw) * pace * dt;
          }
        }
        const leaving = lead && (lead.target.y < 0 || !ON_ICE.has(lead.doing));
        // The others follow the first one in, a moment apart.
        if (leaving) a.timer = Math.min(a.timer, 0.2 + (a.id % 7) * 0.2);
        if (a.timer <= 0) {
          if (a.doing === 'haulout' && s.special?.includes('toboggan') && !leaving) {
            a.doing = 'toboggan';
            a.timer = 5;
          } else if (lead && !leaving) {
            a.doing = 'haulout';
            a.timer = 6 + r() * 6;
          } else if (shore) {
            const angle = bayward(shore, a.pos);
            leapTo(a, onShore(shore, angle, landing(env, shore, angle).wet, -0.8));
          } else leapTo(a, floe ? { ...beside(floe, a.pos), y: -0.8 } : v3(a.pos.x, -0.8, a.pos.z));
        }
        continue;
      }
      case 'flee':
      case 'jet': {
        // An animal of the seabed goes up into open water first.
        const least = s.style === 'bottom' ? seabed(env.terrain, a.pos.x, a.pos.z) + JET_RISE : -1e6;
        const away = v3(
          a.pos.x + (a.pos.x - player.pos.x) * 4,
          Math.max(least, a.pos.y + (a.pos.y - player.pos.y)),
          a.pos.z + (a.pos.z - player.pos.z) * 4,
        );
        if (crowded) head(a, away, speed * 2.2, dt, 2);
        else head(a, v3(a.target.x, Math.max(least, a.target.y), a.target.z), speed * 1.2, dt);
        if (a.timer <= 0) {
          if (a.leader !== null) a.doing = 'school';
          else nextBehaviour(a, r);
        }
        break;
      }
      case 'hide': {
        if (s.underIce) {
          const floe = nearest(env.floes, (f) => f.pos, lead?.pos ?? a.pos);
          // The others go in with the one that leads them, and come out with it.
          if (lead ? lead.doing !== 'hide' : !floe || flatDist(floe.pos, a.pos) > ICE_NEAR) {
            if (lead) a.doing = 'school';
            else nextBehaviour(a, r);
            break;
          }
          const ice = floe!;
          const k = Math.min(1, (ice.radius * 0.6) / (Math.hypot(a.offset.x, a.offset.z) || 1));
          const place = v3(
            ice.pos.x + a.offset.x * k,
            -UNDER_ICE - Math.abs(a.offset.y) * 0.3,
            ice.pos.z + a.offset.z * k,
          );
          if (dist(a.pos, place) > 0.5) {
            head(a, place, speed * 1.3, dt, 1.5);
            // The rest begins once it is there.
            a.timer = Math.max(a.timer, 8);
          } else settle(a, dt);
          if (!lead && a.timer <= 0) nextBehaviour(a, r);
          break;
        }
        // An animal that lives in one place goes home. Any other chooses the nearest cover when it starts.
        const homely = s.style === 'anemone' || s.asleep;
        if (!homely) a.nook ??= nookFor(a, env);
        const nook = a.nook ?? v3(a.home.x, a.home.y + 0.1, a.home.z);
        if (dist(a.pos, nook) > 0.25) head(a, nook, speed * (homely ? 1.8 : 1), dt, 2);
        else settle(a, dt);
        if (a.timer <= 0 && !crowded) nextBehaviour(a, r);
        break;
      }
      case 'fold':
      case 'hold':
        settle(a, dt);
        if (a.timer <= 0) nextBehaviour(a, r);
        break;
      case 'rest': {
        const floor = seabed(env.terrain, a.pos.x, a.pos.z) + RADIUS(a) * 0.8;
        const atBottom = a.pos.y - floor < (hovers(s) ? 0.03 : 0.3) || (s.style === 'drift' && !hovers(s));
        const lies = !!s.breath && s.haulsOut;
        if (!atBottom && hovers(s)) {
          // It sinks gently, and rests once it is down.
          settle(a, dt);
          a.vel.y = ease(a.vel.y, -Math.min(speed, (a.pos.y - floor) * 1.5 + 0.05), 3, dt);
          a.timer = Math.max(a.timer, 8);
        } else if (!atBottom) {
          // A seal swims down first. Its rest begins on the seabed, unless that is too far for one breath.
          if (lies) {
            a.descent = (a.descent ?? 0) + dt;
            if (a.descent > DOWN || seabed(env.terrain, a.pos.x, a.pos.z) < -s.depth[1]) {
              nextBehaviour(a, r);
              a.target = roam(a, env, r);
              break;
            }
            a.timer = Math.max(a.timer, 10);
          }
          const on = lies ? 3 : 1;
          head(
            a,
            v3(a.pos.x - Math.sin(a.yaw) * on, floor, a.pos.z - Math.cos(a.yaw) * on),
            speed * (lies ? 1 : 0.6),
            dt,
          );
        } else {
          settle(a, dt);
          if (lies) a.pos.y = ease(a.pos.y, floor, 1.5, dt);
        }
        if (a.timer <= 0) nextBehaviour(a, r);
        break;
      }
      case 'camouflage':
        settle(a, dt);
        if (s.style === 'bottom') {
          sidestep(a, env, dt);
          land(a, env, dt);
        }
        if (a.timer <= 0) nextBehaviour(a, r);
        break;
      case 'crawl': {
        const food = a.hungry && env.falls ? nearest(env.falls, (f) => f.pos, a.home) : null;
        if (food) {
          a.target = seat(a, food);
          if (flatDist(a.pos, a.target) < 0.15) {
            a.hungry = false;
            a.doing = 'feed';
            a.timer = 14 + r() * 12;
            break;
          }
        }
        if ((!food && flatDist(a.pos, a.target) < 0.6) || a.timer <= 0) {
          a.target = v3(a.home.x + (r() - 0.5) * 10, a.home.y, a.home.z + (r() - 0.5) * 10);
          if (a.timer <= 0) {
            nextBehaviour(a, r);
            if (s.special?.includes('jet') && r() < JETS) {
              a.doing = 'jet';
              a.timer = 3.5;
              a.target = v3(a.home.x + (r() - 0.5) * 18, a.home.y, a.home.z + (r() - 0.5) * 18);
            }
          }
        }
        head(a, v3(a.target.x, a.pos.y, a.target.z), speed * 0.5, dt);
        a.vel.y = 0;
        if (s.special?.includes('camouflage')) sidestep(a, env, dt);
        land(a, env, dt);
        break;
      }
      case 'fluke': {
        const down = v3(a.pos.x - Math.sin(a.yaw) * 3, a.pos.y - 8, a.pos.z - Math.cos(a.yaw) * 3);
        head(a, down, speed, dt);
        if (a.timer <= 0) {
          nextBehaviour(a, r);
          // It goes all the way down before it does anything else.
          a.timer = Math.max(a.timer, DIVE_SECONDS);
        }
        break;
      }
      default: {
        // swim, school, patrol, feed, lunge, gape, glow, hunt, clean
        if (s.scavenges && a.doing === 'feed') {
          const f = nearest(env.falls ?? [], (x) => x.pos, a.pos);
          settle(a, dt);
          if (f) {
            // It faces the nearest part of the fish.
            const at = seat({ ...a, size: 0 }, f);
            turn(a, Math.atan2(-(at.x - a.pos.x), -(at.z - a.pos.z)), 1.2, dt);
          }
          a.pos.y = seabed(env.terrain, a.pos.x, a.pos.z) + RADIUS(a) * 0.6;
          if (a.timer <= 0) nextBehaviour(a, r);
          break;
        }
        if (lead) {
          const wob = Math.sin(a.id * 1.7 + a.timer * 0.6) * 0.3;
          const c = Math.cos(lead.yaw);
          const sn = Math.sin(lead.yaw);
          const o = a.offset;
          const goal = v3(
            lead.pos.x + o.x * c + o.z * sn + wob,
            lead.pos.y + o.y + wob * 0.4,
            lead.pos.z - o.x * sn + o.z * c,
          );
          const gap = dist(a.pos, goal);
          head(
            a,
            gap < 0.8 ? v3(goal.x - sn * 3, goal.y, goal.z - c * 3) : goal,
            speed * clamp(0.7 + gap * 0.25, 0.7, 2),
            dt,
            1.6,
          );
          // A shoal of flyingfish leaves the water together.
          if (lead.doing === 'glide' && (lead.aloft ?? 0) < 0.5) a.doing = 'glide';
          else if (SHARED.has(lead.doing) || (lead.doing === 'hide' && s.underIce)) a.doing = lead.doing;
          a.timer = Math.max(a.timer, 0.5);
        } else {
          let goal = a.target;
          if (s.style === 'anemone') {
            const k = a.timer * 0.5 + a.id;
            goal = v3(
              a.home.x + Math.cos(k) * 0.6,
              a.home.y + 0.45 + Math.sin(k * 1.3) * 0.2,
              a.home.z + Math.sin(k) * 0.6,
            );
          } else if (s.hunts && s.special?.includes('hunt') && !player.calm) {
            const prey = a.doing === 'hunt' ? agents.find((p) => p.creature === s.hunts) : undefined;
            if (prey) goal = prey.pos;
          } else if (s.feedsOn && !player.calm && (a.doing === 'lunge' || a.seeking)) {
            const food = nearest(
              agents.filter((p) => p.creature === s.feedsOn && !p.gone),
              (p) => p.pos,
              a.pos,
            );
            if (food) {
              goal = food.pos;
              // It swims to the food with its mouth shut, and opens it there.
              if (dist(a.pos, food.pos) > a.size) {
                a.seeking = Math.max(0, (a.doing === 'lunge' ? SEEK_SECONDS : a.seeking!) - dt);
                a.doing = 'swim';
                a.timer = Math.max(a.timer, 0.1);
              } else if (a.seeking) {
                a.doing = 'lunge';
                a.seeking = 0;
                a.timer = 6;
              }
            }
          }
          if (s.grazes && a.doing === 'feed') {
            // It goes down to the rock, coral or seagrass just ahead, and stays there with its head low.
            const reach = RADIUS(a) + a.size * 0.12;
            const floor = seabed(env.terrain, a.pos.x, a.pos.z) + reach;
            // With a plant or coral in reach, it stops with its mouth there and not on bare sand.
            a.meal ??= meal(a, env, player);
            const away = a.meal ? flatDist(a.pos, a.meal) : 0;
            const beside = a.size * a.scale * 0.42;
            const k = a.meal ? Math.max(0, away - beside) / (away || 1) : 0;
            const stand = a.meal?.stand;
            const at =
              stand ??
              (a.meal && { x: a.pos.x + (a.meal.x - a.pos.x) * k, z: a.pos.z + (a.meal.z - a.pos.z) * k });
            const there = stand
              ? Math.hypot(stand.x - a.pos.x, stand.z - a.pos.z) < 0.4
              : away < beside + 0.3;
            // On the way it looks where it is going, and at its food once it is there.
            if (a.meal && away > 0.05 && (there || !stand))
              a.yaw += wrapAngle(yawTo(a.pos, a.meal) - a.yaw) * Math.min(1, dt * 2);
            if (a.pos.y - floor < 0.25 && there) {
              a.descent = 0;
              settle(a, dt);
              // On coral it bites again and again. In seagrass it keeps its head down.
              const bite = s.eats === 'coral' ? Math.sin(a.timer * 5) * 0.16 : 0;
              a.pitch = ease(a.pitch, -0.45 + bite, s.eats === 'coral' ? 6 : 2, dt);
              if (a.timer <= 0) {
                nextBehaviour(a, r);
                // The rock that it swallowed comes out as sand while it swims off.
                if (s.special?.includes('sand')) {
                  a.doing = 'sand';
                  a.timer = 5;
                }
              }
              break;
            }
            // Eating starts when it gets there, unless the way is too long or too deep for it.
            a.descent = (a.descent ?? 0) + dt;
            if (a.descent > 15 || -floor > s.depth[1] + 1) {
              a.descent = 0;
              nextBehaviour(a, r);
              a.target = roam(a, env, r);
              break;
            }
            a.timer = Math.max(a.timer, 4);
            const x = a.meal ? at!.x : a.pos.x - Math.sin(a.yaw) * 1.5;
            const z = a.meal ? at!.z : a.pos.z - Math.cos(a.yaw) * 1.5;
            head(a, v3(x, seabed(env.terrain, x, z) + reach - 0.1, z), speed, dt);
            break;
          }
          const lively =
            a.doing === 'lunge' || a.doing === 'hunt' || a.seeking ? 1.9 : a.doing === 'feed' ? 0.5 : 1;
          const left = head(a, goal, speed * lively * (s.style === 'anemone' ? 0.6 : 1), dt);
          if (left < Math.max(1.5, a.size) && s.style !== 'anemone')
            a.target = a.stay
              ? v3(
                  a.home.x + (r() - 0.5) * a.stay * 2,
                  a.home.y + (r() - 0.5) * 3,
                  a.home.z + (r() - 0.5) * a.stay * 2,
                )
              : roam(a, env, r, a.pos);
          if (a.timer <= 0) {
            nextBehaviour(a, r);
            // One without a named prey, such as an electric ray at night, just sets off a little faster.
            if ((s.hunts || s.special?.includes('hunt')) && !player.calm && r() < 0.2) {
              a.doing = 'hunt';
              a.timer = 5;
            }
          }
        }
      }
    }

    // Only a shining animal that has nothing else to show changes its shape to shine.
    const shown =
      (POSES[a.doing] && !(a.doing === 'glow' && s.special?.includes('gape'))) ||
      // It spreads its arms as it comes down to rest.
      (hovers(s) && a.doing === 'rest' && a.pos.y - seabed(env.terrain, a.pos.x, a.pos.z) < 0.4);
    a.pose = ease(a.pose, shown ? 1 : 0, 2.2, dt);
    if (a.doing !== 'hide') a.nook = null;
    if (a.doing !== 'rest' && a.doing !== 'feed') a.descent = 0;
    if (s.breath && s.haulsOut) {
      const down = a.doing === 'rest' && a.pos.y - seabed(env.terrain, a.pos.x, a.pos.z) < RADIUS(a) + 0.35;
      a.settled = ease(a.settled ?? 0, down ? 1 : 0, 1.5, dt);
    }
    if (a.doing !== 'feed') a.meal = null;
    if (s.style === 'bottom' && s.special?.includes('camouflage') && (!a.backdrop || a.doing === 'crawl'))
      a.backdrop = backdropAt(env, a.pos);
    if (s.buries) {
      const down = a.doing === 'hide' && a.nook && dist(a.pos, a.nook) < 0.4;
      a.buried = ease(a.buried ?? 0, down ? 1 : 0, down ? 1.2 : 4, dt);
    }
    const { x: wasX, z: wasZ } = a.pos;
    a.pos.x += a.vel.x * dt;
    a.pos.y += a.vel.y * dt;
    a.pos.z += a.vel.z * dt;
    // It turns back before the seabed under it becomes too shallow.
    if (tooShallow(env.terrain, a, a.pos.x, a.pos.z)) {
      a.pos.x = wasX;
      a.pos.z = wasZ;
      a.target = roam(a, env, r);
    }
    const hit = confine(
      env.terrain,
      env.solids,
      a.pos,
      a.vel,
      RADIUS(a),
      a.doing === 'surface' ? 0.05 : -0.35,
    );
    if (hit && a.leader === null && a.doing !== 'surface' && a.doing !== 'crawl' && r() < 0.04)
      a.target = s.vent ? { ...a.home } : roam(a, env, r);
    const [min, max] = s.depth;
    if (
      a.doing !== 'surface' &&
      a.doing !== 'fluke' &&
      !s.hugsBottom &&
      s.style !== 'bottom' &&
      s.style !== 'anemone'
    ) {
      if (a.pos.y < -max) a.pos.y = ease(a.pos.y, -max, 1, dt);
      if (a.pos.y > -min && !s.breath) a.pos.y = ease(a.pos.y, -min, 1, dt);
    }
    if (s.floats) {
      a.pos.y =
        Math.sin(a.timer * 1.1 + a.id) * 0.03 +
        (typeof s.floats === 'number' ? s.floats * a.size * a.scale : 0);
      a.vel.y = a.pitch = 0;
    }
    // Keep clear of the Player even when both are moving.
    const gap = dist(a.pos, player.pos);
    const least = Math.min(space, a.size * a.scale * 0.5 + 0.6 + player.keepAway);
    if (gap < least && gap > 0.001 && s.style !== 'anemone') {
      const push = Math.min((least - gap) * 2, speed * 2 + 0.5) * dt;
      const x = a.pos.x + ((a.pos.x - player.pos.x) / gap) * push;
      const z = a.pos.z + ((a.pos.z - player.pos.z) / gap) * push;
      if (!tooShallow(env.terrain, a, x, z)) {
        a.pos.x = x;
        a.pos.z = z;
      }
      confine(env.terrain, env.solids, a.pos, null, RADIUS(a), 0.05);
    }
  }
}

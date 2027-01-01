import type { Text } from '../content';
import { roomFor } from '../sim/creatures';
import { clamp, dist, v3, wrapAngle, yawTo, type Vec3 } from '../sim/math';
import { seabed, type Solid, type TerrainSpec } from '../sim/terrain';
import type { Season, Time, Way } from './store';

/** A place in a course: metres east, metres above the seabed, and metres south. */
export type Place = [number, number, number];

export interface Step {
  /**
   * go: swim to a place. with: keep an animal company. photo: photograph a find, which stays where it is.
   * ask: a question. echo: find something with clicks. lights: turn the lights off. catch: catch food.
   * map: sweep the seabed with sonar. count: count animals along a line. open: open a page.
   */
  kind: 'go' | 'with' | 'photo' | 'ask' | 'echo' | 'lights' | 'catch' | 'map' | 'count' | 'open';
  text: Text;
  hint?: Text;
  at?: Place;
  /** How close counts as there. */
  radius?: number;
  mark?: 'hoop' | 'lamp' | 'none' | 'smell' | 'electric' | 'buoy' | 'bubbles';
  turn?: number;
  /** The clue has to be enough, so no arrow is shown until a hint is asked for. */
  quiet?: boolean;
  /** Teaches a compass bearing, in degrees from north. */
  bearing?: number;
  creature?: string;
  seconds?: number;
  count?: number;
  to?: Place;
  options?: Text[];
  answer?: number;
  panel?: string;
  /** Said when the step is finished. */
  done?: { text: Text; source?: string; fact?: boolean };
}
export interface Course {
  id: string;
  name: Text;
  about: Text;
  /** Shown all through the Dive, for example to say that a place is invented. */
  label?: Text;
  site: string;
  way: Way;
  time?: Time;
  season?: Season;
  /** Kept in the middle of this part of the Dive Site. */
  start?: Place;
  /** Degrees from north. */
  face?: number;
  drift?: [number, number];
  /** Breathing in and out moves the diver up and down. */
  breathing?: boolean;
  /** A line that joins the start to every step. */
  rope?: boolean;
  /** Where the Dive has to end, such as a hole in the ice. */
  exit?: 'hole';
  animal?: string;
  sense?: 'shark' | 'echo';
  water?: { colour?: string; visibility?: number };
  /** Level ground: x, z, radius and height. */
  pads?: [number, number, number, number][];
  only?: string[];
  /** Plants and corals to keep. */
  flora?: string[];
  /** Leaves out the ice, arches and rocks of the Dive Site. */
  bare?: boolean;
  /** Offered only in Calm Mode, or never in it. */
  calm?: 'only' | 'never';
  /** Depth Rating that this Dive needs. */
  needs?: number;
  /** Corals round this place release their eggs, once the Player has put out the light and waited. */
  spawning?: Place;
  /** A paper chart of part of the Dive Site: the middle (x, z) and half its width. */
  chart?: [number, number, number];
  props?: {
    name: string;
    at: Place;
    turn?: number;
    tilt?: number;
    scale: number;
    /** Radius of something solid to swim round, or the name of a hollow shape to swim through. */
    solid?: number | 'wreck';
  }[];
  visitors?: { creature: string; at: Place; count?: number; radius?: number }[];
  steps: Step[];
  end: { text: Text; source?: string; fact?: boolean };
}

export const toScene = (t: TerrainSpec, p: Place): Vec3 =>
  v3(p[0], Math.min(-0.4, seabed(t, p[0], p[2]) + p[1]), p[2]);

/** Squares along each side of a chart. Letters run from west to east, and numbers from north to south. */
export const CHART_SQUARES = 6;
/** The square of a chart that holds a place, such as "B4", or null when the place is off the chart. */
export function squareAt([cx, cz, half]: [number, number, number], x: number, z: number) {
  const i = Math.floor(((x - cx + half) / (half * 2)) * CHART_SQUARES);
  const j = Math.floor(((z - cz + half) / (half * 2)) * CHART_SQUARES);
  if (Math.min(i, j) < 0 || Math.max(i, j) >= CHART_SQUARES) return null;
  return `${'ABCDEF'[i]}${j + 1}`;
}

/** The solid parts of a course. The wrecks are open at the top and both ends, so there is always a way out. */
export function courseSolids(t: TerrainSpec, c: Course): Solid[] {
  const out: Solid[] = [];
  for (const p of c.props ?? []) {
    const o = toScene(t, p.at);
    if (typeof p.solid === 'number') out.push({ pos: o, radius: p.solid });
    if (p.solid === 'wreck') {
      const a = ((p.turn ?? 0) * Math.PI) / 180;
      for (let k = -9; k <= 9; k++)
        for (const side of [-1, 1]) {
          // One side has a wide gap to swim through.
          if (side === 1 && k > 1 && k < 6) continue;
          const along = (k / 9) * 0.42 * p.scale;
          const out_ = side * 0.11 * p.scale * Math.sqrt(Math.max(0.1, 1 - (k / 9.4) ** 2));
          out.push({
            pos: v3(
              o.x + Math.cos(a) * out_ + Math.sin(a) * along,
              o.y - p.scale * 0.055,
              o.z - Math.sin(a) * out_ + Math.cos(a) * along,
            ),
            radius: p.scale * 0.034,
          });
        }
    }
  }
  return out;
}

export interface Seen {
  creature: string;
  pos: Vec3;
}
/** What a course can see of the Dive. */
export interface Watch {
  terrain: TerrainSpec;
  pos: Vec3;
  yaw: number;
  moving: boolean;
  lights: boolean;
  calm: boolean;
  /** `stay` is set for the visitors that a course brings. */
  agents: (Seen & {
    id: number;
    size: number;
    scale: number;
    doing: string;
    spec: { shy: number };
    stay?: number;
  })[];
}
export const MAP_CELLS = 16;
/** A survey is finished when this share of the squares is filled. The last corners are not worth a hunt. */
export const MAP_ENOUGH = 0.9;

/** How far through a course the Player is. There is no time limit and no way to do badly. */
export class Quest {
  at = 0;
  progress = 0;
  hint = false;
  idle = 0;
  wrong: number[] = [];
  /** -1 left, 1 right, 0 on course. */
  turn: -1 | 0 | 1 = 0;
  private off = 0;
  caught = 0;
  /** Squares of seabed that sonar has reached, row by row. */
  mapped = new Set<number>();
  tally: Record<string, number> = {};
  counted: Record<string, number> = {};
  private met = new Set<number>();
  finished = false;
  /** Steps that were finished since this was last read. */
  private news: number[] = [];
  /** Echoes make hidden things visible for a moment. */
  heard = 0;
  /** Whether this step has been listened for. Finding a shape by luck does not count. */
  clicked = false;

  constructor(
    public course: Course,
    private terrain: TerrainSpec,
  ) {}
  get step(): Step | undefined {
    return this.course.steps[this.at];
  }
  get place(): Vec3 | null {
    const p = this.step?.at;
    return p ? toScene(this.terrain, p) : null;
  }
  /** Whether the arrow is shown. */
  get guided() {
    const s = this.step;
    if (!s || !(s.at || s.creature)) return false;
    if (s.kind === 'echo') return this.heard > 0 || this.hint;
    return !s.quiet || this.hint;
  }
  takeNews() {
    const n = this.news;
    this.news = [];
    return n;
  }
  complete() {
    if (this.finished) return;
    this.news.push(this.at);
    this.at++;
    this.progress = 0;
    this.hint = false;
    this.idle = 0;
    this.wrong = [];
    this.turn = 0;
    this.off = 0;
    this.heard = 0;
    this.clicked = false;
    if (this.at >= this.course.steps.length) this.finished = true;
  }
  answer(i: number) {
    const s = this.step;
    if (s?.kind !== 'ask') return false;
    if (i === s.answer) {
      this.complete();
      return true;
    }
    this.wrong = [...this.wrong, i];
    this.hint = true;
    return false;
  }
  photographed(w: Watch) {
    const s = this.step;
    const p = this.place;
    if (s?.kind !== 'photo' || !p) return false;
    const d = dist(w.pos, p);
    if (d > (s.radius ?? 9)) return false;
    if (d > 2 && Math.abs(wrapAngle(yawTo(w.pos, p) - w.yaw)) > 0.7) return false;
    this.complete();
    return true;
  }
  pinged(w: Watch, range: number) {
    this.heard = 6;
    this.clicked = true;
    if (this.step?.kind !== 'map') return;
    const h = this.terrain.half;
    for (let j = 0; j < MAP_CELLS; j++)
      for (let i = 0; i < MAP_CELLS; i++) {
        const x = ((i + 0.5) / MAP_CELLS) * h * 2 - h;
        const z = ((j + 0.5) / MAP_CELLS) * h * 2 - h;
        if (Math.hypot(x - w.pos.x, z - w.pos.z) < range) this.mapped.add(j * MAP_CELLS + i);
      }
    this.progress = this.mapped.size / (MAP_CELLS * MAP_CELLS * MAP_ENOUGH);
    if (this.progress >= 1) this.complete();
  }
  /** The middle of the nearest square that sonar has not reached yet, level with the Player. */
  gap(from: Vec3): Vec3 | null {
    const h = this.terrain.half;
    let best: Vec3 | null = null;
    for (let n = 0; n < MAP_CELLS * MAP_CELLS; n++) {
      if (this.mapped.has(n)) continue;
      const x = (((n % MAP_CELLS) + 0.5) / MAP_CELLS) * h * 2 - h;
      const z = ((Math.floor(n / MAP_CELLS) + 0.5) / MAP_CELLS) * h * 2 - h;
      const p = v3(x, from.y, z);
      if (!best || dist(p, from) < dist(best, from)) best = p;
    }
    return best;
  }
  update(dt: number, w: Watch) {
    const s = this.step;
    if (!s) return;
    this.heard = Math.max(0, this.heard - dt);
    this.idle += dt;
    // Someone who has been looking for a while is offered help without having to ask.
    if (this.idle > 75) this.hint = true;
    const p = this.place;
    const r = s.radius ?? 3;
    if ((s.kind === 'go' || s.kind === 'echo' || s.kind === 'open') && p) {
      const d = dist(w.pos, p);
      if (d < r && (s.kind !== 'echo' || this.clicked)) return this.complete();
      if (s.bearing !== undefined && w.moving) {
        const e = wrapAngle(yawTo(w.pos, p) - w.yaw);
        this.off = Math.abs(e) > 0.6 ? this.off + dt : 0;
        this.turn = this.off > 1.5 ? (e > 0 ? -1 : 1) : 0;
      }
    } else if (s.kind === 'with') {
      const a = this.companion(w);
      if (!a) return;
      const d = dist(a.pos, w.pos);
      // An animal that wants more room can be kept company from further away. Chasing one does not count.
      const near = Math.max((s.radius ?? 9) + a.size * 0.5, roomFor(a, w.calm) + 5);
      if (d < near && a.doing !== 'flee') this.progress = clamp(this.progress + dt / (s.seconds ?? 20), 0, 1);
      if (this.progress >= 1) this.complete();
    } else if (s.kind === 'lights') {
      if (!w.lights) this.progress = clamp(this.progress + dt / (s.seconds ?? 3), 0, 1);
      if (this.progress >= 1) this.complete();
    } else if (s.kind === 'catch') {
      this.progress = this.caught / (s.count ?? 5);
      if (this.progress >= 1) this.complete();
    } else if (s.kind === 'count' && p && s.to) {
      const end = toScene(this.terrain, s.to);
      const along = v3(end.x - p.x, 0, end.z - p.z);
      const len = Math.hypot(along.x, along.z);
      const k = ((w.pos.x - p.x) * along.x + (w.pos.z - p.z) * along.z) / (len * len);
      this.progress = Math.max(this.progress, clamp(k, 0, 1));
      // Only what is within the belt counts, which is what makes one survey fair to compare with another.
      for (const a of w.agents)
        if (!this.met.has(a.id)) {
          const u = ((a.pos.x - p.x) * along.x + (a.pos.z - p.z) * along.z) / (len * len);
          const side = Math.abs((a.pos.x - p.x) * along.z - (a.pos.z - p.z) * along.x) / len;
          if (u > 0 && u < 1 && side < 6 && Math.abs(u - this.progress) * len < 9) {
            this.met.add(a.id);
            this.counted[a.creature] = (this.counted[a.creature] ?? 0) + 1;
          }
        }
      if (this.progress > 0.985) this.complete();
    }
  }
  /** Whether the corals have begun to spawn. */
  get spawning() {
    const n = this.course.steps.findIndex((s) => s.kind === 'lights');
    return !!this.course.spawning && (this.finished || this.at > n);
  }
  /** The animal that a step is about. */
  companion(w: Pick<Watch, 'agents' | 'pos'>) {
    const id = this.step?.creature;
    if (!id) return null;
    let best: Watch['agents'][number] | null = null;
    // Swimming alongside is about the visitor, even when another of its kind passes by.
    const own = this.step?.kind === 'with' && w.agents.some((a) => a.creature === id && a.stay !== undefined);
    for (const a of w.agents)
      if (
        a.creature === id &&
        (!own || a.stay !== undefined) &&
        (!best || dist(a.pos, w.pos) < dist(best.pos, w.pos))
      )
        best = a;
    return best;
  }
  /** Where the arrow points. */
  goal(w: Pick<Watch, 'agents' | 'pos'>): Vec3 | null {
    if (this.step?.kind === 'map') return this.hint ? this.gap(w.pos) : null;
    if (!this.guided) return null;
    if (this.step?.kind === 'count' && this.step.to && this.progress > 0)
      return toScene(this.terrain, this.step.to);
    const moving = this.step?.kind === 'with' || this.step?.kind === 'catch';
    return (moving ? this.companion(w)?.pos : null) ?? this.place;
  }
}

import { describe, expect, it } from 'vitest';
import F53 from '../../content/activities/F53.json';
import F54 from '../../content/activities/F54.json';
import F56 from '../../content/activities/F56.json';
import F57 from '../../content/activities/F57.json';
import F58 from '../../content/activities/F58.json';
import F60 from '../../content/activities/F60.json';
import F62 from '../../content/activities/F62.json';
import F63 from '../../content/activities/F63.json';
import F64 from '../../content/activities/F64.json';
import F65 from '../../content/activities/F65.json';
import { bestSail, polar, sailOn, setOff, type Trip } from '../../src/activities/F63';
import { solve } from '../../src/activities/F60';
import { CREATURES, SITES, SOURCES } from '../../src/content';
import { Dive, SAFETY_SECONDS, type DiveEvent, type DiveOptions } from '../../src/game/dive';
import { MAP_CELLS, MAP_ENOUGH, toScene, type Course } from '../../src/game/quest';
import { exportProfile, importProfile, newProfile } from '../../src/game/save';
import type { DivePlan } from '../../src/game/store';
import { AIR_RETURN, AIR_SECONDS } from '../../src/sim/air';
import { trueDepth, type DepthScale } from '../../src/sim/depth';
import { dist } from '../../src/sim/math';
import { noInput, type SwimInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';

const courses = (f: { courses: unknown }) => f.courses as Course[];
const begin = (c: Course | undefined, more: Partial<DiveOptions> = {}, plan: Partial<DivePlan> = {}) =>
  new Dive(
    {
      site: c?.site ?? 'reef',
      way: c?.way ?? 'scuba',
      time: 'day',
      weather: 'calm',
      season: c?.season ?? 'summer',
      extra: c ? 'F0' : null,
      ...plan,
    },
    {
      course: c,
      scanned: [],
      rating: 200,
      sonar: 0,
      calm: false,
      airLimit: false,
      scanTime: 1,
      litterDone: 0,
      density: 0.6,
      safetyStop: true,
      ...more,
    },
  );
const DT = 1 / 20;
const run = (d: Dive, seconds: number, input: Partial<SwimInput> = {}, each?: () => boolean | void) => {
  const all: DiveEvent[] = [];
  for (let t = 0; t < seconds && !d.ended; t += DT) {
    d.step(DT, { ...noInput(), ...input });
    all.push(...d.take());
    if (each?.()) break;
  }
  return all;
};

describe('F53, the kit check', () => {
  it('follows the order B, W, R, A, F, and explains every answer', () => {
    expect(F53.steps.map((s) => s.l).join('')).toBe('BWRAF');
    for (const s of F53.steps) {
      expect(s.does.full).toBeTruthy();
      expect(SOURCES[s.source]).toBeTruthy();
      expect(s.options.filter((o) => 'right' in o && o.right)).toHaveLength(1);
      for (const o of s.options) expect(o.say.full.length).toBeGreaterThan(20);
    }
  });
});

describe('F54, the buoyancy challenge', () => {
  const hoops = courses(F54)[0];
  it('goes up only by breathing in, and down only by breathing out', () => {
    const d = begin(hoops);
    d.body.pitch = 0.9;
    const y = d.body.pos.y;
    // Looking up and swimming forwards is not a way up.
    run(d, 1.2, { forward: 1, pitch: 0.0001 });
    expect(d.body.pos.y).toBeCloseTo(y, 1);
    run(d, 2, { rise: 1 });
    expect(d.lungs).toBeGreaterThan(0.5);
    const high = d.body.pos.y;
    expect(high).toBeGreaterThan(y + 0.5);
    run(d, 3, { rise: -1 });
    expect(d.lungs).toBeLessThan(-0.5);
    expect(d.body.pos.y).toBeLessThan(high);
  });
  it('answers a breath a moment later', () => {
    const d = begin(hoops);
    run(d, 0.2, { rise: 1 });
    expect(d.lungs).toBeLessThan(0.3);
  });
  it('can be finished with taps alone', () => {
    const d = begin(hoops);
    run(d, 300, {}, () => {
      if (d.quest!.place && !d.tapTarget) d.goTo(d.quest!.place);
      return d.quest!.finished;
    });
    expect(d.quest!.finished).toBe(true);
  });
  it('stops a diver above the coral, and explains why', () => {
    const d = begin(hoops);
    let lowest = 99;
    const events = run(d, 20, { rise: -1, forward: 0.4 }, () => {
      const p = d.body.pos;
      lowest = Math.min(lowest, p.y - seabed(d.site.terrain, p.x, p.z));
    });
    expect(events.some((e) => e.type === 'touch')).toBe(true);
    // The coral is kept lower than this below the course.
    expect(lowest).toBeGreaterThan(1.4);
  });
  it('does not talk about coral at the edge of the Dive Site', () => {
    const d = begin(hoops);
    d.body.pos = { x: d.site.terrain.half - 3, y: -1, z: 60 };
    d.body.yaw = -Math.PI / 2;
    expect(run(d, 3, { forward: 1 }).some((e) => e.type === 'touch')).toBe(false);
  });
});

describe('F55, the safety stop', () => {
  const deep = (site: string, more: Partial<DiveOptions> = {}) => {
    const d = begin(undefined, more, { site });
    const land = d.site.terrain;
    let z = d.body.pos.z;
    while (-seabed(land, 0, z) < 14 && z > -land.half + 5) z--;
    d.body.pos.z = z;
    d.body.pos.y = Math.max(-28, seabed(land, 0, z) + 1.5);
    d.step(DT, noInput());
    return d;
  };
  // The mangroves are too shallow to need a stop.
  for (const s of SITES.filter((x) => x.ways.includes('scuba') && x.id !== 'mangrove'))
    it(`${s.id}: waits at 5 metres with something to spot, and the last air is enough`, () => {
      const d = deep(s.id);
      d.finish();
      let from = 0;
      let waited = 0;
      const start = d.seconds;
      const events = run(d, 200, {}, () => {
        if (d.safety === null) return;
        waited += DT;
        // It settles at the right depth, and stays there.
        if (++from > 60)
          expect(Math.abs(trueDepth(s.depthScale as DepthScale, d.body.pos.y) - 5)).toBeLessThan(0.6);
      });
      expect(events.map((e) => e.type)).toEqual(expect.arrayContaining(['safety', 'visit', 'home']));
      expect(waited).toBeGreaterThan(SAFETY_SECONDS - 1);
      // The Gentle Return begins with this much air, which has to last for all of the way up.
      expect(d.seconds - start).toBeLessThan(AIR_RETURN * AIR_SECONDS);
    });
  it('can be turned off, even while waiting', () => {
    const off = deep('reef', { safetyStop: false });
    off.finish();
    expect(run(off, 100).some((e) => e.type === 'safety')).toBe(false);
    const d = deep('reef');
    d.finish();
    run(d, 100, {}, () => d.safety !== null);
    expect(d.safety).not.toBeNull();
    d.opts.safetyStop = false;
    run(d, 0.1);
    expect(d.safety).toBeNull();
    run(d, 15);
    expect(d.ended).toBe(true);
  });
});

describe('F56, the compass course', () => {
  it('has bearings that match where the buoys are', () => {
    for (const c of courses(F56)) {
      let from = c.start!;
      for (const s of c.steps) {
        const real = (Math.atan2(s.at![0] - from[0], from[2] - s.at![2]) * 180) / Math.PI;
        expect(Math.abs(((real - s.bearing! + 540) % 360) - 180), `${c.id} ${s.bearing}`).toBeLessThan(1);
        from = s.at!;
      }
    }
    expect(courses(F56)[0].id).toBe('learn');
  });
  it('says which way to turn after a wrong turn, and nothing when on course', () => {
    const d = begin(courses(F56)[0]);
    run(d, 2.5, { forward: 0.3 });
    expect(d.quest!.turn).toBe(0);
    const wrong = begin(courses(F56)[0]);
    // Facing east when the buoy is to the north, so left is the way back.
    wrong.body.yaw = -Math.PI / 2;
    run(wrong, 2.5, { forward: 0.3 });
    expect(wrong.quest!.turn).toBe(-1);
    expect(wrong.quest!.at).toBe(0);
  });
});

describe('F57, the drift dive', () => {
  const wall = courses(F57)[0];
  it('is carried along the wall and picked up, without swimming at all', () => {
    const d = begin(wall);
    const x = d.body.pos.x;
    const events = run(d, 600);
    expect(d.quest!.finished).toBe(true);
    expect(d.body.pos.x - x).toBeGreaterThan(150);
    expect(events.map((e) => e.type)).toEqual(expect.arrayContaining(['pickup', 'home']));
  });
  it('can be ended at any time, and the Boat still comes', () => {
    const d = begin(wall);
    run(d, 10);
    d.finish();
    expect(run(d, 100).map((e) => e.type)).toEqual(expect.arrayContaining(['pickup', 'home']));
  });
  it('never moves with a jolt, and slows down as soon as less motion is chosen', () => {
    const d = begin(wall);
    let last = d.current.x;
    const smooth = () => {
      expect(Math.abs(d.current.x - last)).toBeLessThan(0.1);
      last = d.current.x;
    };
    run(d, 5, {}, smooth);
    expect(d.current.x).toBeCloseTo(wall.drift![0], 1);
    d.opts.gentle = true;
    run(d, 6, {}, smooth);
    expect(d.current.x).toBeCloseTo(wall.drift![0] / 2, 1);
    d.finish();
    run(d, 100, {}, smooth);
  });
});

describe('F58, the ice dive', () => {
  const ice = courses(F58)[0];
  it('starts in a hole with solid ice all round it, over every part of the route', () => {
    const d = begin(ice);
    const h = d.exit!;
    expect(Math.hypot(d.body.pos.x - h.x, d.body.pos.z - h.z)).toBeLessThan(0.5);
    expect(d.underIce(h)).toBe(false);
    for (let a = 0; a < 6.28; a += 0.4)
      for (const r of [2, 6, 12, 20])
        expect(d.underIce({ x: h.x + Math.cos(a) * r, y: -2, z: h.z + Math.sin(a) * r }), `${a} ${r}`).toBe(
          true,
        );
    for (const s of ice.steps.slice(0, -1)) expect(d.underIce(toScene(d.site.terrain, s.at!))).toBe(true);
  });
  it('always shows the way to the hole, and always gets back to it', () => {
    for (const [x, z] of [
      [-100, 60],
      [90, -90],
      [100, 100],
      [-21, -100],
    ]) {
      const d = begin(ice);
      d.body.pos = { x, y: Math.max(-20, seabed(d.site.terrain, x, z) + 1.5), z };
      expect(dist(d.wayOut(), d.exit!)).toBe(0);
      d.finish();
      const events = run(d, 400);
      expect(
        events.some((e) => e.type === 'home'),
        `${x} ${z}`,
      ).toBe(true);
      expect(Math.hypot(d.body.pos.x - d.exit!.x, d.body.pos.z - d.exit!.z)).toBeLessThan(2);
    }
  });
  it('says before, during and after the Dive that real ice diving needs special training', () => {
    for (const x of [F58.first, ice.label!, ice.end.text])
      for (const words of [x.easy, x.full]) expect(words).toMatch(/special training/);
  });
});

describe('F60, repair puzzles', () => {
  it('follows the rules of circuits', () => {
    // Two lamps in one line share the voltage. Side by side, each gets all of it.
    const line = solve(3, [
      [1, 2, 12],
      [2, 0, 12],
    ]);
    expect(line[2]).toBeCloseTo(3);
    // A gap anywhere stops the current.
    expect(solve(3, [[1, 2, 12]])[2]).toBeCloseTo(6);
  });
  it('has hints and a sourced reason for every puzzle', () => {
    for (const p of F60.puzzles) {
      expect(p.hints.length).toBeGreaterThan(1);
      expect(p.why.full).toBeTruthy();
      expect(SOURCES[p.source]).toBeTruthy();
    }
  });
});

describe('F62, seabed mapping', () => {
  const reef = courses(F62)[0];
  it('fills in only what Sonar has reached, and points to the nearest gap', () => {
    const d = begin(reef);
    d.ping();
    const q = d.quest!;
    expect(q.mapped.size).toBeGreaterThan(4);
    expect(q.mapped.size).toBeLessThan(60);
    const gap = q.gap(d.body.pos)!;
    expect(Math.hypot(gap.x - d.body.pos.x, gap.z - d.body.pos.z)).toBeGreaterThan(20);
    expect(q.goal(d.watch())).toBeNull();
    q.hint = true;
    expect(q.goal(d.watch())).toEqual(gap);
  });
  for (const c of courses(F62))
    it(`${c.id} can be finished by the autopilot`, () => {
      const d = begin(c);
      d.autopilot = true;
      run(d, 900, {}, () => d.quest!.finished);
      expect(d.quest!.finished).toBe(true);
    });
  it('carries on with an unfinished map', () => {
    const d = begin(reef, { mapped: [1, 2, 3] });
    expect([...d.quest!.mapped]).toEqual([1, 2, 3]);
  });
  it('keeps maps in the Profile and in its backup, and opens a save from before', () => {
    const p = { ...newProfile('Coral'), made: { F62: { done: ['reef'], maps: { reef: [1, 2, 3] } } } };
    expect(importProfile(exportProfile(p, []))!.profile.made.F62).toEqual(p.made.F62);
    expect(MAP_CELLS * MAP_CELLS * MAP_ENOUGH).toBeLessThan(256);
  });
  it('says how much is mapped, with a source', () => {
    expect(F62.notes[0].text.full).toMatch(/28\.7%/);
    expect(SOURCES[F62.notes[0].source]).toBeTruthy();
  });
});

describe('F63, sailing', () => {
  const trips = F63.trips as unknown as Trip[];
  it('has no way to sail straight into the wind, and is fastest from the side', () => {
    expect(polar(0)).toBe(0);
    expect(polar(30)).toBe(0);
    expect(polar(90)).toBeGreaterThan(polar(50));
    expect(polar(90)).toBeGreaterThan(polar(180));
    expect(bestSail(40)).toBeLessThan(bestSail(170));
  });
  for (const trip of trips)
    for (const flow of [1, 0, -1])
      it(`${trip.name.full} can be finished with the tide at ${flow}`, () => {
        const b = setOff(trip);
        const tide: [number, number] = [trip.tide[0] * flow, trip.tide[1] * flow];
        let aim = b.h;
        let there = false;
        // A simple sailor: heads for the buoy, or as close to it as the wind and the shallows allow.
        for (let t = 0; t < 900 && !there; t += DT) {
          if (Math.round(t / DT) % 20 === 0) {
            const score = (h: number) => {
              const c = { ...b, h };
              let near = 1e9;
              for (let k = 0; k < 6; k += 0.2) {
                if (sailOn(c, { trip, tide, aim: h, trim: 1, dt: 0.2 }).shallow) return 1e6;
                near = Math.min(near, Math.hypot(trip.to[0] - c.x, trip.to[1] - c.y));
              }
              // Turning a long way costs speed, so it holds each tack for a while.
              return near + (Math.abs(((h - b.h + 540) % 360) - 180) > 60 ? 12 : 0);
            };
            aim = Array.from({ length: 24 }, (_, i) => i * 15).sort((p, q) => score(p) - score(q))[0];
          }
          sailOn(b, { trip, tide, aim, trim: 1, dt: DT });
          there = Math.hypot(trip.to[0] - b.x, trip.to[1] - b.y) < 13;
        }
        expect(there).toBe(true);
      });
  it('never leaves the chart or gets stuck, whatever is steered', () => {
    const trip = trips[2];
    for (let aim = 0; aim < 360; aim += 30) {
      const b = setOff(trip);
      for (let t = 0; t < 200; t += DT) sailOn(b, { trip, tide: trip.tide, aim, trim: 0.25, dt: DT });
      expect(Math.abs(b.x)).toBeLessThanOrEqual(188);
      expect(Math.abs(b.y)).toBeLessThanOrEqual(132);
      expect(Number.isFinite(b.h + b.v)).toBe(true);
    }
  });
});

describe('F64, the crew', () => {
  it('are a biologist, an engineer and a cook, with at least five things each to say', () => {
    expect(F64.crew.map((c) => c.id)).toEqual(['biologist', 'engineer', 'cook']);
    for (const c of F64.crew) expect(c.lines.length).toBeGreaterThanOrEqual(5);
    expect(F64.captions.full).toMatch(/captions only.*the Captain/);
  });
});

describe('F65, the Boat gull', () => {
  it('has a reaction for every kind of Creature', () => {
    const known = new Set(F65.moods.flatMap((m) => m.groups));
    for (const c of CREATURES) expect(known.has(c.group), c.group).toBe(true);
  });
  it('is a rescue that cannot be released, and wild gulls are not pets or to be fed', () => {
    expect(F65.intro.full).toMatch(/cannot be released/);
    expect(F65.wild.full).toMatch(/not pets/);
    expect(F65.wildNotes[0].text.full).toMatch(/Do not feed/);
  });
});

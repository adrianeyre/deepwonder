import { describe, expect, it } from 'vitest';
import F19 from '../../content/activities/F19.json';
import F20 from '../../content/activities/F20.json';
import F21 from '../../content/activities/F21.json';
import F22 from '../../content/activities/F22.json';
import F23 from '../../content/activities/F23.json';
import F26 from '../../content/activities/F26.json';
import F67 from '../../content/activities/F67.json';
import F69 from '../../content/activities/F69.json';
import F70 from '../../content/activities/F70.json';
import { SOURCES, creature, site } from '../../src/content';
import { Dive, type DiveEvent, type DiveOptions } from '../../src/game/dive';
import { GOBY, SHRIMP, burrows, partnersAt } from '../../src/game/partners';
import type { Course } from '../../src/game/quest';
import { exportProfile, importProfile, newProfile } from '../../src/game/save';
import { brightnessAt } from '../../src/sim/depth';
import { dist } from '../../src/sim/math';
import { noInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';
import { drawnBed, groundGrid } from '../../src/world/ground';

const courses = (f: { courses: unknown }) => f.courses as Course[];
const find = (f: { courses: unknown }, id: string) => courses(f).find((c) => c.id === id)!;
const begin = (c: Course, more: Partial<DiveOptions> = {}) =>
  new Dive(
    {
      site: c.site,
      way: c.way,
      time: c.time ?? 'day',
      weather: 'calm',
      season: c.season ?? 'summer',
      extra: 'F0',
    },
    {
      course: c,
      scanned: [],
      rating: Math.max(200, c.needs ?? 0),
      sonar: 0,
      calm: false,
      airLimit: false,
      scanTime: 1,
      litterDone: 0,
      density: 0.6,
      safetyStop: false,
      ...more,
    },
  );
const DT = 1 / 20;
const run = (d: Dive, seconds: number, each: () => boolean | void, input = noInput()) => {
  const all: DiveEvent[] = [];
  for (let t = 0; t < seconds; t += DT) {
    d.step(DT, input);
    all.push(...d.take());
    if (each()) break;
  }
  return all;
};

describe('F19, swim-alongs', () => {
  for (const id of ['manta', 'humpback']) {
    const course = find(F19, id);
    const animal = course.steps[0].creature!;
    const friend = (d: Dive) => d.agents.find((a) => a.creature === animal && a.stay !== undefined)!;
    it(`${id} can be finished with only a tap, at a respectful distance`, () => {
      const d = begin(course);
      const a = friend(d);
      // What a tap on the animal does.
      d.goTo(a.pos);
      d.follow = true;
      let closest = Infinity;
      run(d, 400, () => {
        closest = Math.min(closest, dist(a.pos, d.body.pos) - a.size * a.scale * 0.5);
        return d.quest!.finished;
      });
      expect(d.autopilot).toBe(false);
      expect(d.quest!.finished).toBe(true);
      expect(closest).toBeGreaterThan(1.5);
    });
    it(`${id} can still be finished in Calm Mode, when it wants more room`, () => {
      const d = begin(course, { calm: true });
      d.follow = true;
      run(d, 500, () => d.quest!.finished);
      expect(d.quest!.finished).toBe(true);
    });
    it(`${id} can be finished by the autopilot`, () => {
      const d = begin(course);
      d.autopilot = true;
      run(d, 500, () => d.quest!.finished);
      expect(d.quest!.finished).toBe(true);
    });
    it(`${id} leaves when it is crowded, and is never touched`, () => {
      const d = begin(course);
      const a = friend(d);
      let left = 0;
      let after = 0;
      let closest = Infinity;
      // Somebody who swims straight at the animal, again and again.
      for (let t = 0; t < 90 && !left; t += DT) {
        d.body.yaw = Math.atan2(-(a.pos.x - d.body.pos.x), -(a.pos.z - d.body.pos.z));
        d.body.pitch = 0;
        d.body.pos.y += (a.pos.y - d.body.pos.y) * 0.1;
        d.step(DT, { ...noInput(), forward: 1 });
        closest = Math.min(closest, dist(a.pos, d.body.pos) - a.size * a.scale * 0.5);
        if (d.take().some((e) => e.type === 'crowded')) left = dist(a.pos, d.body.pos);
      }
      expect(left).toBeGreaterThan(0);
      expect(closest).toBeGreaterThan(0.4);
      const waited = d.quest!.progress;
      run(d, 7, () => void (after = Math.max(after, dist(a.pos, d.body.pos))));
      expect(after).toBeGreaterThan(left + 3);
      // Chasing it earns nothing.
      expect(d.quest!.progress).toBeCloseTo(waited, 2);
    });
  }
});

describe('F20, shark senses', () => {
  it('has a sourced Fact for smell, electric fields and movement, and says that it is an interpretation', () => {
    const steps = courses(F20)[0].steps;
    expect(steps.map((s) => s.mark ?? s.kind)).toEqual(['smell', 'electric', 'ask']);
    for (const s of steps) expect(s.done?.fact && SOURCES[s.done.source!]).toBeTruthy();
    expect(F20.first.full).toMatch(/interpretation/);
  });
});

describe('F21, echolocation', () => {
  const course = courses(F21)[0];
  it('is played as the bottlenose dolphin, a Creature of the reef', () => {
    expect(course.animal).toBe('bottlenose-dolphin');
    expect(creature('bottlenose-dolphin').site).toBe('reef');
  });
  it('cannot be finished without clicking, even by somebody in the right place', () => {
    const d = begin(course);
    d.body.pos = { ...d.quest!.place! };
    run(d, 3, () => undefined);
    expect(d.quest!.at).toBe(0);
    d.ping();
    run(d, 1, () => undefined);
    expect(d.quest!.at).toBe(1);
  });
  it('gives the hidden shape an echo of its own, which is listed first', () => {
    const d = begin(course);
    d.ping();
    const echo = d.take().find((e) => e.type === 'echo');
    const first = echo?.type === 'echo' ? echo.echoes[0] : null;
    expect(first?.target).toBe(true);
    expect(first?.creature).toBeNull();
    expect(first!.distance).toBeCloseTo(Math.round(dist(d.body.pos, d.quest!.place!) / 5) * 5);
    // Nothing else is marked as the shape to find.
    expect(echo?.type === 'echo' && echo.echoes.filter((e) => e.target)).toHaveLength(1);
  });
  it('can be finished by the autopilot, which clicks for itself', () => {
    const d = begin(course);
    d.autopilot = true;
    run(d, 400, () => d.quest!.finished);
    expect(d.quest!.finished).toBe(true);
  });
});

describe('F22, playing as an animal', () => {
  it('swims at a speed that its sources give', () => {
    // 6 to 9 km an hour for the penguin, and about 1.3 m a second for the seal.
    const kmh = (id: string) => creature(id).behaviour.speed * 3.6;
    expect(kmh('emperor-penguin')).toBeGreaterThanOrEqual(6);
    expect(kmh('emperor-penguin')).toBeLessThanOrEqual(9);
    expect(creature('weddell-seal').behaviour.speed).toBeCloseTo(1.3, 0);
  });
  for (const c of courses(F22))
    it(`${c.id} always reaches air at its own speed, and never under solid ice`, () => {
      for (const [x, z] of [
        [0, 0],
        [-60, 30],
        [45, -50],
        [10, 80],
      ]) {
        const d = begin(c);
        d.body.pos = { x, y: -24, z };
        d.air = 0.5;
        let breathed = false;
        let least = 1;
        let fastest = 0;
        const events = run(
          d,
          200,
          () => {
            least = Math.min(least, d.air);
            fastest = Math.max(fastest, Math.hypot(d.body.vel.x, d.body.vel.y, d.body.vel.z));
            breathed = d.air > 0.95;
            return breathed;
          },
          // The Player keeps pushing down, which must not matter.
          { ...noInput(), rise: -1 },
        );
        expect(events.some((e) => e.type === 'breath')).toBe(true);
        expect(breathed, `from ${x}, ${z}`).toBe(true);
        expect(d.underIce(d.body.pos)).toBe(false);
        expect(least).toBeGreaterThan(0.05);
        expect(fastest).toBeLessThanOrEqual(d.animal!.behaviour.speed + 0.01);
        expect(d.ended).toBe(false);
      }
    });
  it('offers a version without hunting in Calm Mode, for both animals', () => {
    for (const animal of ['emperor-penguin', 'weddell-seal']) {
      const mine = courses(F22).filter((c) => c.animal === animal);
      const calm = mine.filter((c) => c.calm !== 'never');
      expect(calm.length).toBeGreaterThan(0);
      for (const c of calm) expect(c.steps.some((s) => s.kind === 'catch')).toBe(false);
      for (const c of mine.filter((x) => x.steps.some((s) => s.kind === 'catch')))
        expect(c.calm).toBe('never');
    }
  });
});

describe('F23, bioluminescence', () => {
  it('starts with the lights off and has at least three signals to decode, each with a source', () => {
    const steps = courses(F23)[0].steps;
    expect(steps[0].kind).toBe('lights');
    const asked = steps.filter((s) => s.kind === 'ask');
    expect(asked.length).toBeGreaterThanOrEqual(3);
    for (const s of asked) expect(SOURCES[s.done!.source!]).toBeTruthy();
  });
  it('gives a source for the colour of each kind of light', () => {
    for (const word of [/anglerfish’s lure/, /Lanternfish/, /vampire squid/])
      expect(F23.notes.some((n) => word.test(n.text.full) && n.source)).toBe(true);
  });
  it('stays bright enough to steer in Calm Mode', () => {
    expect(brightnessAt(700, true, true)).toBeGreaterThan(brightnessAt(700, true, false) + 0.1);
  });
});

describe('F26, migration', () => {
  it('runs from the Antarctic Peninsula to Central America in three or four stops', () => {
    const [from, to] = [F26.line[0], F26.line.at(-1)!];
    expect(from[1]).toBeLessThan(-60);
    expect(to[1]).toBeGreaterThan(7);
    expect(F26.stops.length).toBeGreaterThanOrEqual(3);
    expect(F26.stops.length).toBeLessThanOrEqual(4);
    expect(F26.stops.at(-1)!.at).toBe(F26.line.length - 1);
  });
  it('has a source for the timing of every stop', () => {
    for (const s of F26.stops) {
      expect(SOURCES[s.when.source]).toBeTruthy();
      expect(SOURCES[s.timing.source]).toBeTruthy();
    }
  });
});

describe('F67, cleaning stations', () => {
  it('shows manta rays and turtles, and somebody waiting for a turn at each', () => {
    expect(F67.places.map((p) => p.id)).toEqual(['manta', 'turtle']);
    for (const p of F67.places)
      expect(p.parts.some((x) => /waits for its turn/.test(x.text.full))).toBe(true);
  });
});

describe('F69, symbiosis pairs', () => {
  const names = F69.names as Record<string, unknown>;
  /** How each partner that has no Creature page can be met on a Dive. */
  const met: Record<string, string> = {
    anemone: 'host-anemone',
    wrasse: 'cleaner-wrasse',
    goby: GOBY,
    pistol: SHRIMP,
    remora: 'remora',
    cloak: 'cloak-anemone',
  };
  /** Too small to see. They live inside a Creature that can be met. */
  const tiny = ['algae', 'bacteria'];
  it('has at least five, and explains who benefits, with a source', () => {
    expect(F69.pairs.length).toBeGreaterThanOrEqual(5);
    for (const p of F69.pairs) {
      expect(p.ga.full && p.gb.full && p.why.full).toBeTruthy();
      expect(SOURCES[p.source]).toBeTruthy();
    }
  });
  it('appear together at their Dive Site', () => {
    for (const p of F69.pairs) {
      const here = partnersAt(p.site);
      for (const id of [p.a, p.b]) {
        if (tiny.includes(id)) continue;
        const own = id === 'hermit' ? 'hermit-crab' : id;
        if (names[id] && id !== 'hermit') expect(here, `${p.id}: ${id}`).toContain(met[id]);
        else expect(creature(own).site, `${p.id}: ${id}`).toBe(p.site);
      }
    }
  });
  it('knows the height of the seabed as it is drawn', () => {
    const t = site('reef').terrain;
    for (const detail of [0.3, 0.65, 1]) {
      const { n, width } = groundGrid(t, detail);
      const edge = (i: number) => (i / n) * width - width / 2;
      // It meets the true height at the corners of the grid, and runs straight between them.
      const [x, z] = [edge(50), edge(70)];
      const along = edge(51);
      expect(drawnBed(t, detail, x, z)).toBeCloseTo(seabed(t, x, z), 5);
      expect(drawnBed(t, detail, (x + along) / 2, z)).toBeCloseTo(
        (seabed(t, x, z) + seabed(t, along, z)) / 2,
        5,
      );
    }
  });
  it('gives gobies and shrimps burrows in the sand, where a diver can reach them', () => {
    const d = new Dive(
      { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null },
      { ...begin(courses(F21)[0]).opts, course: undefined },
    );
    const list = burrows(d);
    expect(list.length).toBeGreaterThanOrEqual(3);
    for (const p of list) expect(-p.y).toBeLessThan(25);
    expect(Math.min(...list.map((p) => dist(p, d.body.pos)))).toBeLessThan(35);
    expect(site('reef').ways).toContain('scuba');
  });
});

describe('F70, whale identification', () => {
  it('uses invented whales that say so, and no two look the same', () => {
    expect(F70.label.full).toMatch(/invented/);
    const looks = F70.whales.map((w) => JSON.stringify([w.white, w.notch, w.nicks, w.spots, w.rake, w.edge]));
    expect(new Set(looks).size).toBe(F70.whales.length);
  });
});

describe('saves from release 1.0', () => {
  it('keep a journey that was stopped half way, and the pairs that were found', () => {
    const p = {
      ...newProfile('Coral'),
      activities: ['F69'],
      made: { F26: { at: 2 }, F69: ['clown', 'goby'], F19: { done: ['manta'] } },
    };
    const back = importProfile(exportProfile(p, [])).profile;
    expect(back.made).toEqual(p.made);
    expect(back.activities).toEqual(['F69']);
  });
});

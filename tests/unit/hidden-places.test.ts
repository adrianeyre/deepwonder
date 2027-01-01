import { describe, expect, it } from 'vitest';
import { creature, creaturesAt, site } from '../../src/content';
import { LATER } from '../../src/content/life';
import { Dive, type DiveOptions } from '../../src/game/dive';
import type { DivePlan } from '../../src/game/store';
import { dist, type Vec3 } from '../../src/sim/math';
import { noInput, type SwimInput } from '../../src/sim/swim';
import { courseSolids, squareAt, toScene, type Course } from '../../src/game/quest';
import { confine, seabed } from '../../src/sim/terrain';
import hunts from '../../content/activities/F44.json';
import wrecks from '../../content/activities/F9.json';
import { inView, scanRange } from '../../src/sim/scan';

const dt = 1 / 30;
const begin = (plan: Partial<DivePlan>, opts: Partial<DiveOptions> = {}) =>
  new Dive(
    { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null, ...plan },
    {
      scanned: [],
      rating: 200,
      sonar: 0,
      calm: false,
      airLimit: false,
      scanTime: 1,
      litterDone: 8,
      density: 1,
      safetyStop: false,
      cast: { size: Infinity },
      ...opts,
    },
  );
const run = (d: Dive, seconds: number, input: Partial<SwimInput> = {}, each?: () => void) => {
  for (let i = 0; i < seconds / dt && !d.ended; i++) {
    d.step(dt, { ...noInput(), ...input });
    each?.();
  }
  return d.take();
};

describe('the underwater scooter (F7)', () => {
  it('is clearly faster than swimming', () => {
    const speed = (scooter: boolean) => {
      const d = begin({ site: 'bluewater' });
      if (scooter) d.toggleScooter();
      run(d, 5, { forward: 1 });
      return Math.hypot(d.body.vel.x, d.body.vel.z);
    };
    expect(speed(true)).toBeGreaterThan(speed(false) * 1.8);
  });
  it('still turns back at 30 metres', () => {
    const d = begin({ site: 'bluewater' });
    d.toggleScooter();
    const events = run(d, 60, { rise: -1 });
    expect(events.some((e) => e.type === 'depth' && e.level === 'past')).toBe(true);
    expect(d.deepest).toBeLessThan(32);
    expect(d.scooter).toBe(false);
  });
  it('can be picked up and put away at any time, on Scuba only', () => {
    const d = begin({});
    d.toggleScooter();
    expect(d.scooter).toBe(true);
    d.toggleScooter();
    expect(d.scooter).toBe(false);
    for (const [s, way] of [
      ['rockpools', 'snorkel'],
      ['reef', 'submarine'],
    ] as const) {
      const other = begin({ site: s, way });
      other.toggleScooter();
      expect(other.scooter).toBe(false);
    }
  });
  it('keeps shy Creatures away with its noise, and they come back when it stops', () => {
    const d = begin({});
    const a = d.agents.find((x) => x.creature === 'green-turtle')!;
    const middle = { ...a.pos };
    // The Player waits in one place, and the turtle's home is beside them.
    const hold = () => {
      d.body.pos = { ...middle };
      a.target = { ...middle };
      a.air = 60;
    };
    const average = (seconds: number) => {
      let sum = 0;
      let n = 0;
      run(d, seconds, {}, () => {
        hold();
        sum += dist(a.pos, middle);
        n++;
      });
      return sum / n;
    };
    average(20);
    const quiet = average(20);
    d.toggleScooter();
    average(20);
    const noisy = average(20);
    d.toggleScooter();
    average(40);
    const after = average(20);
    expect(noisy).toBeGreaterThan(quiet * 1.5);
    expect(after).toBeLessThan(noisy * 0.75);
  });
});

describe('Snorkel', () => {
  it.each(['reef', 'kelp', 'galapagos'])('is offered at %s, with something to see from the surface', (id) => {
    expect(site(id).ways).toContain('snorkel');
    const d = begin({ site: id, way: 'snorkel' });
    const { x, z } = d.body.pos;
    expect(-seabed(d.site.terrain, x, z), 'the seabed is close enough to look down at').toBeLessThan(8);
    // Somebody who swims over to them can Scan these without leaving the surface.
    const met = new Set<string>();
    run(d, 60, { forward: 0.3, rise: -1 }, () => {
      for (const a of d.agents)
        if (a.pos.y <= 0 && -a.pos.y < scanRange('snorkel', a.size) * 0.8) met.add(a.creature);
    });
    expect(met.size).toBeGreaterThan(2);
    expect(d.body.pos.y).toBeGreaterThan(-2.5);
    expect(d.air).toBe(1);
  });
});

describe('the small robot (F8)', () => {
  const sub = () => begin({ site: 'kelp', way: 'submarine' });
  it('launches only from the Submarine', () => {
    for (const [s, way] of [
      ['kelp', 'scuba'],
      ['rockpools', 'snorkel'],
    ] as const) {
      const d = begin({ site: s, way });
      d.toggleRobot();
      expect(d.robot).toBeNull();
    }
    const d = sub();
    d.toggleRobot();
    expect(d.robot).not.toBeNull();
  });
  it('fits along every cave, where the Submarine does not', () => {
    const d = sub();
    expect(d.caves.length).toBeGreaterThan(0);
    const moved = (p: Vec3, radius: number) => {
      const q = { ...p };
      confine(d.site.terrain, d.env.solids, q, null, radius);
      return dist(p, q);
    };
    for (const c of d.caves)
      for (const p of c.points) {
        expect(moved(p, 0.35), 'the robot').toBeLessThan(0.6);
        expect(moved(p, 2.6), 'the Submarine').toBeGreaterThan(0.6);
      }
  });
  it('Scans through its own camera', () => {
    const d = sub();
    d.toggleRobot();
    // The one that is furthest from its neighbours, so that the robot looks at nothing else.
    const room = (x: (typeof d.agents)[number]) =>
      Math.min(...d.agents.filter((o) => o !== x).map((o) => dist(o.pos, x.pos)));
    const a = d.agents
      .filter((x) => x.creature === 'purple-sea-urchin')
      .reduce((p, q) => (room(q) > room(p) ? q : p));
    let scanned = false;
    run(d, 12, {}, () => {
      const r = d.robot!;
      r.pos = { x: a.pos.x, y: a.pos.y + 0.4, z: a.pos.z + 1.6 };
      r.yaw = 0;
      r.pitch = -0.2;
      scanned ||= d.scannedNow.includes('purple-sea-urchin');
    });
    expect(scanned).toBe(true);
    // From the Submarine's own window it is out of range.
    expect(
      inView(
        d.body.pos,
        0,
        0,
        { id: a.id, creature: a.creature, pos: a.pos, size: a.size },
        scanRange('submarine', a.size),
      ),
    ).toBeLessThanOrEqual(0.15);
  });
  it('never goes out of reach, whichever way it is driven, and always comes back', () => {
    for (const yaw of [0, 1, 2, 3, 4, 5]) {
      const d = sub();
      d.toggleRobot();
      d.robot!.yaw = yaw;
      let far = 0;
      run(d, 90, { forward: 1 }, () => {
        far = Math.max(far, dist(d.robot!.pos, d.body.pos));
      });
      expect(far, `heading ${yaw}`).toBeLessThan(52);
      d.toggleRobot();
      expect(d.robot).toBeNull();
      expect(d.active).toBe(d.body);
    }
  });
  it('comes home by itself when the Dive ends', () => {
    const d = sub();
    d.toggleRobot();
    d.finish();
    expect(d.robot).toBeNull();
  });
});

describe('the kelp forest and its caves (F10)', () => {
  it('has six named Creatures, including the sea otter', () => {
    const ids = creaturesAt('kelp')
      .map((c) => c.id)
      .filter((id) => !LATER.has(id));
    expect(ids).toHaveLength(6);
    expect(ids).toContain('sea-otter');
  });
  it('lets a diver swim through every cave from end to end, and out again', () => {
    const d = begin({ site: 'kelp' });
    for (const c of d.caves)
      for (const line of [c.points, [...c.points].reverse()]) {
        d.body.pos = { ...line[0] };
        d.body.vel = { x: 0, y: 0, z: 0 };
        for (const p of line) {
          d.tapTarget = { ...p };
          run(d, 8, {}, () => {
            if (dist(d.body.pos, p) < 1.2) d.tapTarget = null;
          });
          expect(dist(d.body.pos, p)).toBeLessThan(2);
        }
      }
  });
  it('shows the way out to someone who has been in one place for a while', () => {
    const d = begin({ site: 'kelp' });
    const c = d.caves[0];
    const middle = c.points[4];
    const events = run(d, 90, {}, () => {
      d.body.pos = { ...middle };
    });
    expect(events.some((e) => e.type === 'lost')).toBe(true);
    expect(d.lost).toBeGreaterThan(0);
    expect([c.from, c.to]).toContainEqual(d.wayOut());
  });
  it('guides someone lost among the kelp back to the Boat', () => {
    const d = begin({ site: 'kelp' });
    let at: Vec3 = { x: 40, y: -8, z: 10 };
    while (d.caves.some((c) => c.points.some((p) => dist(p, at) < 8))) at = { ...at, x: at.x - 5 };
    const events = run(d, 90, {}, () => {
      d.body.pos = { ...at };
    });
    expect(events.some((e) => e.type === 'lost')).toBe(true);
    expect(d.wayOut()).toMatchObject({ x: 0, z: d.startZ });
  });
});

describe('the rock pools (F14)', () => {
  it('are for a Snorkel only, with six named Creatures', () => {
    expect(site('rockpools').ways).toEqual(['snorkel']);
    expect(creaturesAt('rockpools').filter((c) => !LATER.has(c.id))).toHaveLength(6);
  });
  it('have no air limit, even when the setting is on', () => {
    const d = begin({ site: 'rockpools', way: 'snorkel' }, { airLimit: true });
    const events = run(d, 900);
    expect(d.air).toBe(1);
    expect(d.returning).toBe(false);
    expect(events.some((e) => e.type === 'air')).toBe(false);
  });
  it('show different animals at low and high tide', () => {
    const at = (tide: 'low' | 'high') =>
      new Set(begin({ site: 'rockpools', way: 'snorkel', tide }).agents.map((a) => a.creature));
    expect([...at('low')].sort()).not.toEqual([...at('high')].sort());
  });
  it('have nothing that can be picked up', () => {
    const d = begin({ site: 'rockpools', way: 'snorkel' }, { litterDone: 0 });
    for (const a of d.agents) {
      d.body.pos = { ...a.pos };
      expect(d.collect()).toBeNull();
    }
    expect(creature('hermit-crab')).toBeTruthy();
  });
});

describe('the shipwrecks (F9)', () => {
  const courses = wrecks.courses as unknown as Course[];
  it('are at least two, each labelled as invented and full of life', () => {
    expect(courses.length).toBeGreaterThanOrEqual(2);
    for (const c of courses) {
      expect(c.label?.full, c.id).toMatch(/invented/i);
      expect(c.visitors!.length, c.id).toBeGreaterThanOrEqual(3);
    }
  });
  it('hold no human remains', () => {
    for (const c of courses)
      for (const p of c.props!) expect(p.name).not.toMatch(/bone|skull|skeleton|grave|coffin|body/i);
  });
  it('have open water straight above every place that a diver is led to', () => {
    for (const c of courses) {
      const land = { ...site(c.site).terrain, pads: c.pads };
      const solids = courseSolids(land, c);
      for (const s of c.steps) {
        const p = toScene(land, s.at!);
        // Some finds lie on the sand, closer to it than a diver can be.
        const lowest = Math.max(p.y, seabed(land, p.x, p.z) + 0.65);
        for (let y = lowest; y < -0.6; y += 0.25) {
          const q = { ...p, y };
          confine(land, solids, q, null, 0.6);
          expect(dist(q, { ...p, y }), `${c.id} ${s.text.full}`).toBeLessThan(0.01);
        }
      }
    }
  });
  it('say why real wrecks are left alone, with a source', () => {
    expect(wrecks.notes[0].text.full).toMatch(/graves/);
    expect(wrecks.notes[0].source).toBeTruthy();
  });
});

describe('the treasure hunts (F44)', () => {
  const courses = hunts.courses as unknown as Course[];
  it('are at least three, and every find is photographed and has a hint', () => {
    expect(courses.length).toBeGreaterThanOrEqual(3);
    for (const c of courses)
      for (const s of c.steps) {
        expect(s.kind).toBe('photo');
        expect(s.hint?.full).toBeTruthy();
      }
  });
  it('need both the compass and the chart, and name the right square', () => {
    for (const c of courses) {
      const at = (p: Vec3) => squareAt(c.chart!, p.x, p.z);
      const land = { ...site(c.site).terrain, pads: c.pads };
      expect(at(toScene(land, c.start!)), 'the start is on the chart').not.toBeNull();
      let named = 0;
      for (const s of c.steps) {
        const real = at(toScene(land, s.at!));
        expect(real).not.toBeNull();
        for (const words of [s.text.easy, s.text.full]) {
          const square = /square ([A-F][1-6])/.exec(words)?.[1];
          if (!square) continue;
          named++;
          expect(square, words).toBe(real);
        }
      }
      expect(named, `${c.id} uses the chart at both reading levels`).toBeGreaterThanOrEqual(2);
      const compass = c.steps.filter((s) =>
        /west|east|north|south|\b[NESW]\b/i.test(s.text.full + s.hint!.full),
      );
      expect(compass.length, `${c.id} uses the compass`).toBeGreaterThan(0);
    }
  });
  it('have squares that run from A1 in the north-west to F6 in the south-east', () => {
    expect(squareAt([0, 0, 30], -29, -29)).toBe('A1');
    expect(squareAt([0, 0, 30], 29, 29)).toBe('F6');
    expect(squareAt([0, 0, 30], 31, 0)).toBeNull();
  });
});

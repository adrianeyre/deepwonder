import { describe, expect, it } from 'vitest';
import F66 from '../../content/activities/F66.json';
import F71 from '../../content/activities/F71.json';
import F72 from '../../content/activities/F72.json';
import F73 from '../../content/activities/F73.json';
import F74 from '../../content/activities/F74.json';
import F75 from '../../content/activities/F75.json';
import F77 from '../../content/activities/F77.json';
import F78 from '../../content/activities/F78.json';
import assets from '../../content/assets.json';
import { GAP, dolphin, gannet, middle, part, shark } from '../../src/activities/F73';
import { MISSIONS, SOURCES, creature, creaturesAt, site } from '../../src/content';
import { LATER } from '../../src/content/life';
import { neededBy } from '../../src/game/cast';
import { Dive, type DiveOptions } from '../../src/game/dive';
import { toScene, type Course } from '../../src/game/quest';
import { exportProfile, importProfile, newProfile } from '../../src/game/save';
import { ROOTS } from '../../src/sim/creatures';
import { dist, flatDist } from '../../src/sim/math';
import { noInput } from '../../src/sim/swim';
import { seabed } from '../../src/sim/terrain';

type DivePlan = ConstructorParameters<typeof Dive>[0];
const DT = 1 / 20;
const begin = (plan: Partial<DivePlan>, more: Partial<DiveOptions> = {}) =>
  new Dive(
    { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null, ...plan },
    {
      scanned: [],
      rating: 4000,
      sonar: 0,
      calm: false,
      airLimit: false,
      scanTime: 1,
      litterDone: 9,
      density: 0.6,
      safetyStop: false,
      ...more,
    },
  );
const step = (d: Dive, seconds: number, each?: () => void) => {
  for (let t = 0; t < seconds; t += DT) {
    d.step(DT, noInput());
    each?.();
  }
};
/** Every line in a file that says it is a Fact, wherever it is. */
const factsIn = (x: unknown): { source?: string }[] => {
  if (!x || typeof x !== 'object') return [];
  const here = (x as { fact?: boolean }).fact ? [x as { source?: string }] : [];
  return [...here, ...Object.values(x).flatMap(factsIn)];
};

describe('every Fact in the activities of release 1.7', () => {
  for (const [id, file] of Object.entries({ F66, F71, F72, F73, F74, F78 }))
    it(`${id} names a source that exists`, () => {
      const facts = factsIn(file);
      expect(facts.length).toBeGreaterThan(2);
      for (const f of facts) expect(SOURCES[f.source!], f.source).toBeTruthy();
    });
});

describe('the research station (F66)', () => {
  const course = (F66.courses as unknown as Course[])[0];
  it('stands on the reef, no deeper than a Scuba Dive goes', () => {
    expect(course.site).toBe('reef');
    expect(course.way).toBe('scuba');
    const d = begin({ extra: 'F0' }, { course });
    for (const s of course.steps)
      if (s.at) expect(-toScene(d.site.terrain, s.at).y, 'depth').toBeLessThan(30);
  });
  it('offers at least three things to do inside, and a day and a night to live there', () => {
    const { looks, air, spot, day } = F66.inside;
    expect([looks, air, spot, day].filter(Boolean).length).toBeGreaterThanOrEqual(3);
    expect(day.times.map((t) => t.id)).toEqual(['morning', 'day', 'evening', 'night', 'home']);
    for (const t of day.times) expect(SOURCES[t.source], t.id).toBeTruthy();
  });
});

describe('the penguin colony (F71)', () => {
  it('stops further away first, and never comes closer than the real rule', () => {
    const at = F71.walk.stops.map((s) => s.metres);
    expect(at).toEqual([...at].sort((a, b) => b - a));
    expect(Math.min(...at)).toBeGreaterThan(5);
    const rule = F71.notes.find((n) => n.text.full.includes('5 metres'))!;
    expect(SOURCES[rule.source!].publisher).toMatch(/Antarctica Tour Operators/);
  });
});

describe('the octopus puzzle (F72)', () => {
  it('has hints for every lid, and the steps are all buttons that the Player has', () => {
    for (const level of F72.levels) {
      expect(level.hints.length).toBeGreaterThan(1);
      for (const s of level.steps) expect(Object.keys(F72.acts)).toContain(s);
    }
  });
});

describe('the baitball (F73)', () => {
  const at = (k: number) => ({ k, s: k * 46 }) as Parameters<typeof dolphin>[1];
  const closest = (from: number, to: number, place: (k: number) => { x: number; y: number; z: number }) => {
    let best = Infinity;
    for (let k = from; k < to; k += 0.002)
      best = Math.min(best, dist(place(k), { x: 0, y: middle(k), z: 0 }));
    return best;
  };
  it('has dolphins, sharks and birds all feeding on the same ball at the same time', () => {
    for (let i = 0; i < 5; i++) expect(closest(0.5, 0.86, (k) => dolphin(i, at(k)))).toBeLessThan(2.5);
    for (let i = 0; i < 3; i++) expect(closest(0.5, 0.86, (k) => shark(i, at(k)))).toBeLessThan(2.5);
    for (let i = 0; i < 5; i++) {
      expect(gannet(i, at(0.7)).hide).toBe(false);
      expect(closest(0.5, 0.86, (k) => gannet(i, at(k)))).toBeLessThan(2.5);
    }
  });
  it('opens round a hunter, and leaves fish that are far away where they are', () => {
    const hunter = { x: 0, y: -8, z: 0 };
    for (const d of [0.05, 0.5, 1, 2]) {
      const p = part({ x: d, y: -8, z: 0 }, [hunter]);
      expect(dist(p, hunter)).toBeGreaterThanOrEqual(GAP);
      expect(dist(p, hunter)).toBeLessThanOrEqual(GAP * 2);
    }
    const far = { x: GAP * 2 + 0.1, y: -8, z: 0 };
    expect(part(far, [hunter])).toEqual(far);
  });
  it('has another encounter with words of its own for Calm Mode, and no blood in either', () => {
    expect(F73.quiet.length).toBeGreaterThan(1);
    expect(F73.calm.full).not.toBe(F73.scene.full);
    expect(JSON.stringify(F73)).not.toMatch(/blood|kill/i);
  });
});

describe('coral spawning (F74)', () => {
  const course = (F74.courses as unknown as Course[])[0];
  it('is a night Dive on the reef in spring, when those corals spawn', () => {
    expect([course.site, course.way, course.time, course.season]).toEqual([
      'reef',
      'scuba',
      'night',
      'spring',
    ]);
  });
  it('gives the eggs room to rise from the corals before they reach the surface', () => {
    const d = begin({ time: 'night', extra: 'F0' }, { course });
    // Nothing is released until the light is out.
    expect(d.quest!.spawning).toBe(false);
    const [x, , z] = course.spawning!;
    expect(-seabed(d.site.terrain, x, z)).toBeGreaterThan(7);
  });
  it('explains why the corals choose the same nights', () => {
    const why = [course.steps.find((s) => s.kind === 'ask')!.done!, course.end];
    expect(JSON.stringify(why)).toMatch(/moon/);
    expect(JSON.stringify(why)).toMatch(/same night/);
  });
});

describe('the plankton microscope (F75)', () => {
  it('has at least eight kinds in one drop, each with a real size and a source', () => {
    expect(F75.kinds.length).toBeGreaterThanOrEqual(8);
    expect(new Set(F75.kinds.map((k) => k.id)).size).toBe(F75.kinds.length);
    for (const k of F75.kinds) {
      expect(k.mm, k.id).toBeGreaterThan(0);
      expect(SOURCES[k.source], k.id).toBeTruthy();
    }
  });
  it('says where much of our oxygen comes from', () => {
    expect(JSON.stringify(F75)).toMatch(/oxygen/);
  });
});

describe('Creature athletics (F77)', () => {
  it('compares speeds, dives and jumps, always with a person', () => {
    expect(F77.events.map((e) => e.id)).toEqual(['speed', 'dive', 'jump']);
    for (const e of F77.events) expect(e.list.map((x) => x.id)).toContain('human');
  });
  it('gives a source for every figure, and says whether it was measured', () => {
    for (const x of F77.events.flatMap((e) => e.list as { id: string; est: boolean; source: string }[])) {
      expect(SOURCES[x.source], x.id).toBeTruthy();
      expect(typeof x.est, x.id).toBe('boolean');
    }
  });
});

describe('tag tracking (F78)', () => {
  it('has real tracks of a seal and of turtles, in order and inside their maps', () => {
    expect(new Set(F78.animals.map((a) => a.creature))).toEqual(new Set(['grey-seal', 'green-turtle']));
    for (const a of F78.animals) {
      const [west, south, east, north] = a.box;
      let last = -1;
      for (const [day, x, y] of a.points) {
        expect(day).toBeGreaterThan(last);
        last = day;
        expect(x >= west && x <= east && y >= south && y <= north, `${a.id} day ${day}`).toBe(true);
      }
    }
  });
  it('records where the tracks came from, under an open licence', () => {
    const tracks = (assets as { file?: string; path?: string; licence: string }[]).filter((a) =>
      JSON.stringify(a).includes('F78.json'),
    );
    expect(tracks).toHaveLength(2);
    for (const t of tracks) expect(t.licence).toMatch(/^CC0/);
  });
  it('says plainly that it is not live', () => {
    for (const s of Object.values(F78.live)) expect(s).toMatch(/not live/);
  });
});

describe('the sardine run (F76)', () => {
  it('has six named Creatures, and tells when and where the shoal goes', () => {
    expect(creaturesAt('sardinerun').filter((c) => !LATER.has(c.id))).toHaveLength(6);
    const route = site('sardinerun').facts!.find((f) => f.when === 'arrive')!;
    expect(route.text.full).toMatch(/May and July.*north/);
    expect(SOURCES[route.source]).toBeTruthy();
  });
  it('has sardines in winter, and none in summer', () => {
    const shoal = (season: DivePlan['season']) =>
      begin({ site: 'sardinerun', season }).agents.filter((a) => a.creature === 'sardine').length;
    expect(shoal('winter')).toBeGreaterThan(5);
    expect(shoal('summer')).toBe(0);
  });
});

describe('the Creature nursery (F79)', () => {
  it('has six named Creatures, for Snorkel and for Scuba', () => {
    expect(creaturesAt('mangrove').filter((c) => !LATER.has(c.id))).toHaveLength(6);
    expect(site('mangrove').ways).toEqual(expect.arrayContaining(['snorkel', 'scuba']));
  });
  it('explains how the nursery feeds the reef', () => {
    const f = site('mangrove').facts!.find((x) => x.when === 'arrive')!;
    expect(f.text.full).toMatch(/reef/);
    expect(SOURCES[f.source]).toBeTruthy();
  });
  for (const way of ['snorkel', 'scuba'] as const)
    it(`shows young animals among the roots by ${way}`, () => {
      const d = begin({ site: 'mangrove', way });
      const young = d.agents.filter((a) => a.spec.shelters);
      expect(new Set(young.map((a) => a.creature))).toEqual(new Set(['lemon-shark', 'grey-snapper']));
      const roots = d.env.roots!;
      let near = 0;
      let all = 0;
      step(d, 60, () => {
        for (const a of young) {
          all++;
          if (roots.some((r) => flatDist(r, a.pos) < ROOTS + 3)) near++;
        }
      });
      expect(near / all).toBeGreaterThan(0.7);
    });
  it('lets a stingray bury itself, and come out again', () => {
    const d = begin({ site: 'mangrove' });
    const ray = d.agents.find((a) => a.creature === 'southern-stingray')!;
    let under = 0;
    let out = false;
    step(d, 240, () => {
      // From close by, but not so close that it is worried.
      d.body.pos = { x: ray.pos.x + 6, y: ray.pos.y + 1.5, z: ray.pos.z };
      under = Math.max(under, ray.buried ?? 0);
      if (under > 0.9 && (ray.buried ?? 0) < 0.1) out = true;
    });
    expect(under).toBeGreaterThan(0.9);
    expect(out).toBe(true);
  });
});

describe('Missions', () => {
  // A Mission that asks for a behaviour that never happens can never be finished.
  const goals = MISSIONS.flatMap((m) =>
    (m.goals as { creature?: string; behaviour?: string }[])
      .filter((g) => g.creature && g.behaviour)
      .map((g) => ({ mission: m.id, creature: g.creature!, behaviour: g.behaviour! })),
  );
  it('ask for some behaviours', () => expect(goals.length).toBeGreaterThan(5));
  for (const g of goals)
    it(`${g.mission} can see ${g.creature} ${g.behaviour}`, () => {
      const c = creature(g.creature)!;
      const s = site(c.site);
      const seen = new Set<string>();
      for (const close of [false, true]) {
        const d = begin(
          { site: s.id, way: s.ways[0], season: s.season ?? 'summer' },
          { cast: { needed: neededBy(g.mission) } },
        );
        const mine = d.agents.filter((a) => a.creature === g.creature);
        for (let t = 0; t < 240 && !seen.has(g.behaviour); t += 0.1) {
          d.step(0.1, noInput());
          if (close && mine.length) {
            const a = mine[Math.floor(t / 4) % mine.length];
            d.body.pos = { x: a.pos.x + 1.6, y: a.pos.y, z: a.pos.z + 1.6 };
          }
          for (const a of mine) seen.add(a.doing);
        }
      }
      expect([...seen]).toContain(g.behaviour);
    }, 30_000);
});

describe('a save from an earlier release', () => {
  it('keeps everything, although it knows nothing of the new places', () => {
    const p = { ...newProfile('Coral'), points: 640, scanned: ['clownfish'], activities: ['F66', 'F74'] };
    const back = importProfile(exportProfile(p, [])).profile;
    expect(back).toMatchObject({ name: 'Coral', points: 640, scanned: ['clownfish'] });
    expect(back.activities).toEqual(['F66', 'F74']);
  });
});

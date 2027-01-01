import { describe, expect, it } from 'vitest';
import { creature, site } from '../../src/content';
import { Dive } from '../../src/game/dive';
import { MAP_CELLS, toScene, type Course } from '../../src/game/quest';
import { seabed } from '../../src/sim/terrain';
import { dist, yawTo } from '../../src/sim/math';
import { noInput } from '../../src/sim/swim';

const files = import.meta.glob<{ default: { courses?: Course[] } }>('../../content/activities/*.json', {
  eager: true,
});
const courses = Object.entries(files).flatMap(([f, m]) =>
  (m.default.courses ?? []).map((c) => ({ file: f.replace(/.*\/(F\d+)\.json/, '$1'), c })),
);
const begin = (c: Course) =>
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
      safetyStop: true,
    },
  );

describe('catching food as an animal', () => {
  for (const { c } of courses.filter((x) => x.c.steps.some((s) => s.kind === 'catch')))
    it(`${c.id}: the food can always be caught by swimming after it`, () => {
      const d = begin(c);
      const q = d.quest!;
      while (q.step && q.step.kind !== 'catch') q.at++;
      const kind = q.step!.creature!;
      const prey = d.agents.find((a) => a.creature === kind && !a.gone)!;
      // Only one is left, and it is already on its way.
      for (const a of d.agents) if (a !== prey && a.creature === kind) a.gone = true;
      d.body.pos = { x: prey.pos.x + 2.2, y: prey.pos.y + 0.6, z: prey.pos.z };
      let seconds = 0;
      while (!prey.gone && seconds < 30) {
        d.tapTarget = { ...prey.pos };
        d.step(1 / 20, noInput());
        d.take();
        seconds += 1 / 20;
      }
      expect(seconds, 'seconds until it is caught').toBeLessThan(15);
    });
});

describe('special Dives', () => {
  it('has unique names', () => {
    expect(courses.length).toBeGreaterThan(20);
    expect(new Set(courses.map((x) => x.c.id)).size).toBe(courses.length);
  });
  for (const { file, c } of courses) {
    it(`${file} ${c.id} can be finished, and always ends at the Boat`, () => {
      const d = begin(c);
      const land = d.site.terrain;
      for (const v of [...(c.visitors ?? []), ...c.steps.filter((s) => s.creature)])
        expect(creature(v.creature!), v.creature).toBeTruthy();
      expect(site(c.site).ways).toContain(c.way);
      for (const s of c.steps)
        if (s.at) {
          const p = toScene(land, s.at);
          expect(Math.abs(p.x), 'inside the site').toBeLessThan(land.half - 3);
          expect(Math.abs(p.z), 'inside the site').toBeLessThan(land.half - 3);
          if (c.way === 'scuba' && !c.animal) expect(-p.y, 'within 30 metres').toBeLessThan(29.5);
          expect(p.y).toBeGreaterThan(seabed(land, p.x, p.z));
        }
      const q = d.quest!;
      d.autopilot = true;
      const dt = 1 / 20;
      let cell = 0;
      for (let i = 0; i < 20 * 900 && !q.finished; i++) {
        const s = q.step!;
        if (s.kind === 'ask') q.answer(s.answer!);
        else if (s.kind === 'photo' && q.place) {
          q.hint = true;
          if (dist(d.body.pos, q.place) < 7) {
            d.body.yaw = yawTo(d.body.pos, q.place);
            q.photographed(d.watch());
          }
        } else if (s.kind === 'echo') d.ping();
        else if (s.kind === 'lights') d.lights = false;
        else if (s.kind === 'with') d.follow = true;
        else if (s.kind === 'map') {
          // Steers from square to square, as a Player would.
          const half = land.half * 0.8;
          const x = -half + ((cell % 7) / 6) * half * 2;
          const z = -half + (Math.floor(cell / 7) / 6) * half * 2;
          d.body.pos.x = x;
          d.body.pos.z = z;
          cell = (cell + 1) % 49;
          d.sonarReady = 0;
          d.ping();
        } else q.hint = true;
        d.step(dt, noInput());
        d.take();
        expect(Number.isFinite(d.body.pos.x + d.body.pos.y + d.body.pos.z)).toBe(true);
      }
      expect(
        q.finished,
        `stopped at step ${q.at + 1} of ${c.steps.length}, ${JSON.stringify(d.body.pos)}`,
      ).toBe(true);
      if (q.mapped.size) expect(q.mapped.size).toBeGreaterThan(MAP_CELLS * MAP_CELLS * 0.85);
      d.finish();
      let home = false;
      for (let i = 0; i < 20 * 240 && !home; i++) {
        d.step(dt, noInput());
        home = d.take().some((e) => e.type === 'home');
      }
      expect(home).toBe(true);
      if (d.exit) expect(Math.hypot(d.body.pos.x - d.exit.x, d.body.pos.z - d.exit.z)).toBeLessThan(2.5);
      // A long Dive is a lot of steps, and a busy machine needs more than the usual five seconds.
    }, 30_000);
  }
});

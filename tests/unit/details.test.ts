import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import day from '../../content/activities/F167.json';
import drift from '../../content/activities/F57.json';
import { SITES, SOURCES, site } from '../../src/content';
import { Dive, type DiveEvent, type DiveOptions } from '../../src/game/dive';
import type { Course } from '../../src/game/quest';
import type { DivePlan } from '../../src/game/store';
import { noInput } from '../../src/sim/swim';

const options: DiveOptions = {
  scanned: [],
  rating: 11000,
  sonar: 0,
  calm: false,
  airLimit: true,
  scanTime: 1,
  litterDone: 0,
  density: 1,
};
const dive = (plan: Partial<DivePlan>, more: Partial<DiveOptions> = {}) =>
  new Dive(
    { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null, ...plan },
    { ...options, ...more },
  );

describe('the safety stop', () => {
  it.each([false, true])('brings an animal to look at while waiting (Calm Mode %s)', (calm) => {
    const d = dive({}, { safetyStop: true, calm });
    d.body.pos.z = -60;
    d.body.pos.y = -14;
    d.step(0.05, noInput());
    d.finish();
    const all: DiveEvent[] = [];
    for (let t = 0; t < 60 && d.safety === null; t += 0.05) {
      d.step(0.05, noInput());
      all.push(...d.take());
    }
    expect(all.map((e) => e.type)).toEqual(expect.arrayContaining(['safety', 'visit']));
    const seen = all.find((e) => e.type === 'visit') as { creature: string };
    let closest = 99;
    for (let t = 0; t < 19; t += 0.05) {
      d.step(0.05, noInput());
      for (const a of d.agents)
        if (a.creature === seen.creature)
          closest = Math.min(
            closest,
            Math.hypot(a.pos.x - d.body.pos.x, a.pos.y - d.body.pos.y, a.pos.z - d.body.pos.z),
          );
    }
    expect(closest).toBeLessThan(14);
  });
});

describe('currents', () => {
  it('are gentler for Players who prefer less motion', () => {
    const course = drift.courses[0] as unknown as Course;
    expect(dive({}, { course, gentle: true }).current.x).toBeCloseTo(dive({}, { course }).current.x / 2);
  });
  it('carry the Submarine slowly over the seamount', () => {
    const d = dive({ site: 'seamount', way: 'submarine' });
    const x = d.body.pos.x;
    for (let t = 0; t < 10; t += 0.05) d.step(0.05, noInput());
    expect(d.body.pos.x - x).toBeGreaterThan(0.4);
    expect(d.body.pos.x - x).toBeLessThan(3);
  });
});

describe('the notes about a place', () => {
  it('have sources, and explain what each of these Dive Sites is known for', () => {
    const words = (id: string) =>
      [...(site(id).notes ?? []), ...(site(id).facts ?? [])].map((n) => n.text.full).join(' ');
    expect(words('arctic')).toMatch(/penguins/);
    expect(words('galapagos')).toMatch(/Humboldt.*Panama/);
    expect(words('scotland')).toMatch(/four metres/);
    expect(words('mangrove')).toMatch(/reef/);
    expect(words('cenote')).toMatch(/special training/);
    for (const s of SITES) for (const n of s.notes ?? []) expect(SOURCES[n.source], n.source).toBeTruthy();
  });
});

describe('small promises', () => {
  it('has calm wording for every meal in the day of an animal that hunts', () => {
    // Parrotfish eat only the green film on coral.
    for (const a of day.animals.filter((x) => x.id !== 'parrotfish'))
      for (const h of a.hours)
        if (h.act === 'food') expect((h as { calm?: unknown }).calm, `${a.id} ${h.from}`).toBeTruthy();
  });
  it('has a picture for every icon that symbol support replaces', () => {
    const names = /new Set\(\s*'([^']+)'/.exec(readFileSync('src/ui/icons.tsx', 'utf8'))![1].split(' ');
    expect(names).toContain('up');
    for (const n of names) expect(existsSync(`public/symbols/${n}.svg`), n).toBe(true);
  });
});

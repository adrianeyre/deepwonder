import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CREATURES, MISSIONS, SITES, SOURCES, creature, creaturesAt, site } from '../../src/content';
import { LATER } from '../../src/content/life';
import { Dive, type DiveOptions } from '../../src/game/dive';
import { changes, isHere } from '../../src/game/presence';
import type { Course } from '../../src/game/quest';
import { exportProfile, importProfile, newProfile } from '../../src/game/save';
import type { DivePlan } from '../../src/game/store';
import { brightnessAt } from '../../src/sim/depth';
import { noInput } from '../../src/sim/swim';
import { WEATHER } from '../../src/sim/weather';

const read = <T>(id: string) => JSON.parse(readFileSync(`content/activities/${id}.json`, 'utf8')) as T;
interface Note {
  text: { easy: string; full: string };
  source?: string;
  fact?: boolean;
}
const sourced = (n: Note) => !!n.fact && !!n.source && n.source in SOURCES;
const SEASONS = ['spring', 'summer', 'autumn', 'winter'] as const;
const go = (plan: Partial<DivePlan>, more: Partial<DiveOptions> = {}) =>
  new Dive(
    { site: 'reef', way: 'scuba', time: 'day', weather: 'calm', season: 'summer', extra: null, ...plan },
    {
      scanned: [],
      rating: 12_000,
      sonar: 0,
      calm: false,
      airLimit: true,
      scanTime: 3,
      litterDone: 0,
      density: 0.6,
      // Every animal at once: how a Dive chooses some of them has tests of its own.
      cast: { size: Infinity },
      ...more,
    },
  );
const met = (d: Dive) => new Set(d.agents.map((a) => a.creature));
const run = (d: Dive, seconds: number) => {
  for (let i = 0; i < seconds * 20 && !d.ended; i++) d.step(0.05, noInput());
};

describe('day and night (F12)', () => {
  it('bring out different Creatures', () => {
    expect(met(go({})).has('octopus')).toBe(true);
    expect(met(go({ time: 'night' })).has('octopus')).toBe(false);
    expect(met(go({ site: 'scotland', way: 'snorkel' })).has('brown-crab')).toBe(false);
    expect(met(go({ site: 'scotland', way: 'snorkel', time: 'night' })).has('brown-crab')).toBe(true);
  });
  it('change what the same Creature does', () => {
    const night = go({ time: 'night' });
    night.body.pos = { x: 0, y: -2, z: site('reef').terrain.half - 15 };
    run(night, 40);
    const doing = (id: string) => night.agents.filter((a) => a.creature === id).map((a) => a.doing);
    expect(doing('parrotfish').filter((x) => x === 'rest').length).toBeGreaterThan(4);
    expect(doing('clownfish').every((x) => x === 'hide')).toBe(true);
    // The lanternfish come up from the deep.
    const high = (time: DivePlan['time']) =>
      Math.max(
        ...go({ site: 'deep', way: 'submarine', time })
          .agents.filter((a) => a.creature === 'lanternfish')
          .map((a) => a.pos.y),
      );
    expect(high('night')).toBeGreaterThan(high('day') + 10);
  });
  it('let a sleeping turtle go up for air', () => {
    const d = go({ time: 'night' }, { airLimit: false });
    const seen = new Set<string>();
    for (let i = 0; i < 20 * 150; i++) {
      d.step(0.05, noInput());
      for (const a of d.agents) if (a.creature === 'green-turtle') seen.add(a.doing);
    }
    expect(seen.has('rest')).toBe(true);
    expect(seen.has('surface')).toBe(true);
  });
  it('are brighter in Calm Mode', () => {
    for (const depth of [0, 10, 30, 200])
      expect(brightnessAt(depth, true, true)).toBeGreaterThan(brightnessAt(depth, true) * 1.5);
  });
  describe('do not depend on the clock of the device', () => {
    afterEach(() => void vi.useRealTimers());
    it('at noon or at midnight, in June or in December', () => {
      const at = (date: string) => {
        vi.useFakeTimers({ now: new Date(date) });
        const d = go({ time: 'day' });
        run(d, 5);
        vi.useRealTimers();
        return JSON.stringify([d.agents.map((a) => [a.creature, a.doing, a.pos]), d.current, d.winter]);
      };
      expect(at('2027-06-21T12:00:00')).toBe(at('2027-12-21T00:00:00'));
    });
  });
});

describe('weather and seasons (F13)', () => {
  it('make each kind of weather rougher, darker and louder than the one before', () => {
    const { calm, windy, storm } = WEATHER;
    for (const [a, b] of [
      [calm, windy],
      [windy, storm],
    ]) {
      expect(b.wind).toBeGreaterThan(a.wind);
      expect(b.sound).toBeGreaterThan(a.sound);
      expect(b.light).toBeLessThan(a.light);
      expect(b.rays).toBeLessThan(a.rays);
    }
  });
  it('change which Creatures appear, and give a source for each change', () => {
    const seasonal = CREATURES.filter((c) => c.behaviour.seasons);
    expect(seasonal.length).toBeGreaterThanOrEqual(6);
    for (const c of seasonal) expect(c.season!.source in SOURCES, c.id).toBe(true);
    for (const c of CREATURES.filter((x) => x.behaviour.when || x.behaviour.night))
      expect(c.night!.source in SOURCES, c.id).toBe(true);
    expect(met(go({ site: 'antarctic' })).has('humpback-whale')).toBe(true);
    expect(met(go({ site: 'antarctic', season: 'winter' })).has('humpback-whale')).toBe(false);
  });
  it('cover much more of the Antarctic with ice in winter', () => {
    const cover = (season: DivePlan['season']) =>
      go({ site: 'antarctic', season }).env.floes.reduce((n, f) => n + Math.PI * f.radius ** 2, 0);
    expect(cover('winter')).toBeGreaterThan(cover('summer') * 2);
  });
  it('never prevent a Dive, and always leave something to find', () => {
    for (const s of SITES)
      for (const way of s.ways)
        for (const time of ['day', 'night'] as const)
          for (const season of SEASONS)
            expect(
              met(go({ site: s.id, way, time, season })).size,
              `${s.id} ${time} ${season}`,
            ).toBeGreaterThan(2);
    for (const weather of ['windy', 'storm'] as const)
      for (const s of SITES) {
        const d = go({ site: s.id, way: s.ways[0], weather, season: 'winter' });
        run(d, 5);
        d.finish();
        run(d, 240);
        expect(d.ended, `${s.id} ${weather}`).toBe(true);
      }
  });
  it('start each Dive Site in a season when every Creature that varies with it can be met', () => {
    // The cahow and the great hammerhead are somewhere else in summer, and their pages say so.
    for (const s of SITES)
      for (const c of creaturesAt(s.id).filter((x) => !['bermuda-petrel', 'great-hammerhead'].includes(x.id)))
        expect(!c.behaviour.seasons || c.behaviour.seasons.includes(s.season ?? 'summer'), c.id).toBe(true);
  });
  it('tell the Player who is away, asleep or busy, and never list an animal that is not affected', () => {
    const first = creaturesAt('reef').filter((c) => !LATER.has(c.id));
    const reef = changes(first, { time: 'night', season: 'summer' });
    const state = Object.fromEntries(reef.map((x) => [x.creature.id, x.state]));
    expect(state).toEqual({
      octopus: 'away',
      parrotfish: 'asleep',
      clownfish: 'asleep',
      'green-turtle': 'asleep',
    });
    expect(changes(first, { time: 'day', season: 'summer' })).toEqual([]);
    for (const s of SITES)
      for (const time of ['day', 'night'] as const)
        for (const season of SEASONS) {
          const w = { time, season };
          const away = changes(creaturesAt(s.id), w)
            .filter((x) => x.state === 'away')
            .map((x) => x.creature.id);
          const gone = creaturesAt(s.id).filter((c) => !c.behaviour.tide && !isHere(c, w));
          expect(away, s.id).toEqual(gone.map((c) => c.id));
        }
  });
  it('leave every Mission possible at some time', () => {
    for (const g of MISSIONS.flatMap((m) => m.goals))
      if (g.creature)
        expect(
          (['day', 'night'] as const).some((time) =>
            SEASONS.some((season) =>
              (['low', 'high'] as const).some((tide) =>
                isHere(creature(g.creature!), { time, season, tide }),
              ),
            ),
          ),
          g.creature,
        ).toBe(true);
  });
});

describe('camouflage (F24)', () => {
  it('hides at least five animals that can be Scanned, each with a clue and a source', () => {
    const d = read<{ list: { creature: string; clue: Note['text']; why: Note }[] }>('F24');
    expect(d.list.filter((x) => CREATURES.some((c) => c.id === x.creature)).length).toBeGreaterThanOrEqual(5);
    for (const x of d.list) {
      expect(x.clue.easy && x.clue.full, x.creature).toBeTruthy();
      expect(sourced(x.why), x.creature).toBe(true);
    }
  });
  it('names the side at both reading levels, for a Player who cannot hear where the notes come from', () => {
    const d = read<Record<string, Note['text']>>('F24');
    for (const side of ['left', 'middle', 'right'])
      for (const level of ['easy', 'full'] as const) expect(d[`hint${side}`][level]).toContain(side);
  });
});

describe('life cycles (F25)', () => {
  const { lives } = read<{
    lives: {
      id: string;
      stages: { id: string; age: Note; size: Note; guess?: boolean }[];
      survive: { note: Note };
    }[];
  }>('F25');
  it('has a chapter for the turtle, the penguin and the clownfish', () => {
    expect(lives.map((l) => l.id)).toEqual(['green-turtle', 'emperor-penguin', 'clownfish']);
  });
  it('gives a source for the age and size at every stage, and says that few survive', () => {
    for (const l of lives) {
      for (const s of l.stages) expect(sourced(s.age) && sourced(s.size), `${l.id} ${s.id}`).toBe(true);
      expect(sourced(l.survive.note), l.id).toBe(true);
      expect(l.survive.note.text.full).toMatch(/\bfew\b|only/i);
      expect(JSON.stringify(l)).not.toMatch(/\b(dies|died|killed)\b/i);
    }
  });
});

describe('caring for the sea', () => {
  it('explains, with sources, that restoration alone cannot fix warming seas (F48)', () => {
    const d = read<{ notes: Note[] }>('F48');
    const said = d.notes.find((n) => /alone cannot fix warming seas/.test(n.text.full))!;
    expect(sourced(said)).toBe(true);
    expect(d.notes.some((n) => sourced(n) && /centimetres a year/.test(n.text.full))).toBe(true);
  });
  it('ends every rescue with checked advice, and keeps the Calm Mode visits gentle (F49)', () => {
    interface Step {
      team: Note['text'];
    }
    const d = read<{ calls: { id: string; steps: Step[]; gentle: Step[] }[]; notes: Note[] }>('F49');
    expect(d.notes.every(sourced)).toBe(true);
    const advice = d.notes.map((n) => n.text.full).join(' ');
    expect(advice).toMatch(/keep well back/i);
    expect(advice).toMatch(/01825 765546/);
    for (const c of d.calls) {
      expect(c.gentle.length, c.id).toBeGreaterThanOrEqual(2);
      expect(JSON.stringify(c.gentle)).not.toMatch(/\b(cut|hurt|ill|stuck|stranded|blood)\b/i);
      for (const s of [...c.steps, ...c.gentle])
        expect(s.team.full, c.id).not.toMatch(/\byou (lift|carry|touch)/i);
    }
  });
  it('gives a source for every claim about human impact (F50)', () => {
    const d = read<{ topics: { id: string; what: Note[]; better: Note[]; you: Note[] }[] }>('F50');
    expect(d.topics.map((x) => x.id)).toEqual(['bleaching', 'plastic', 'fishing']);
    for (const x of d.topics)
      for (const list of [x.what, x.better, x.you]) {
        expect(list.length).toBeGreaterThan(0);
        expect(list.every(sourced), x.id).toBe(true);
      }
  });
  it('shows the time passed and a source at every visit to the whale (F68)', () => {
    const d = read<{ stages: { time: Note['text']; note: Note }[] }>('F68');
    expect(d.stages.length).toBeGreaterThanOrEqual(4);
    for (const s of d.stages) {
      expect(s.time.full).toMatch(/months|years/);
      expect(sourced(s.note)).toBe(true);
    }
  });
  it('follows four kinds of litter back to land, with a source and a way to stop it at every step (F92)', () => {
    const d = read<{
      items: {
        id: string;
        steps: (Note & { id: string; place: string })[];
        stops: { id: string }[];
        act: Note;
      }[];
    }>('F92');
    expect(d.items.length).toBeGreaterThanOrEqual(4);
    for (const x of d.items) {
      expect(x.steps.every(sourced), x.id).toBe(true);
      expect(['sea', 'beach', 'river', 'pipe']).not.toContain(x.steps.at(-1)!.place);
      expect(x.stops.map((s) => s.id).sort()).toEqual(x.steps.map((s) => s.id).sort());
      expect(sourced(x.act), x.id).toBe(true);
    }
  });
});

describe('the reef survey (F91)', () => {
  const course = read<{ courses: Course[] }>('F91').courses[0];
  const count = (survey: number) => {
    const d = go({ extra: 'F91' }, { course, survey, airLimit: false });
    const n: Record<string, number> = {};
    for (const a of d.agents) n[a.creature] = (n[a.creature] ?? 0) + 1;
    return n;
  };
  it('changes from one survey to the next, except for clams, which never move', () => {
    const all = [0, 3, 7, 12, 20].map(count);
    expect(new Set(all.map((n) => n['giant-clam'])).size).toBe(1);
    expect(new Set(all.map((n) => JSON.stringify(n))).size).toBeGreaterThan(2);
    for (const n of all) for (const id of course.only!) expect(n[id], id).toBeGreaterThan(0);
    expect(count(3)).toEqual(count(3));
  });
});

describe('saves from release 1.0', () => {
  it('open with everything that was made in these activities', () => {
    const made = {
      F48: { at: 3 },
      F68: { stage: 2 },
      F91: { done: ['transect'], surveys: [{ at: 1, mine: { parrotfish: 4 }, real: { parrotfish: 5 } }] },
    };
    const old = { ...newProfile('Coral'), dives: 9, made };
    expect(importProfile(exportProfile(old, [])).profile).toEqual(old);
  });
});

import { readFileSync } from 'node:fs';
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import { BEACHES, sealsAt } from '../../src/activities/F88';
import { MOST, Shape } from '../../src/activities/F85';
import { BAY, NEAR, START, nextYear, type Rule } from '../../src/activities/F93';
import { ACTIVITIES } from '../../src/activities';
import { CREATURES, SITES, SOURCES, creature, creaturesAt, site, type Text } from '../../src/content';
import { lesson, lessonRating, lessonWay } from '../../src/game/lesson';
import { isOpen } from '../../src/game/progress';
import { importProfile, exportProfile, newProfile } from '../../src/game/save';
import { zoneAt } from '../../src/sim/depth';
import { classLink, isTopic, readLesson } from '../../src/ui/link';

/** Release 1.8, Ocean Studio. */
const read = <T>(id: string) => JSON.parse(readFileSync(`content/activities/${id}.json`, 'utf8')) as T;
interface Note {
  text: Text;
  source?: string;
  fact?: boolean;
}
const known = (s?: string) => !!s && s in SOURCES;
const assets = JSON.parse(readFileSync('content/assets.json', 'utf8')) as { file: string; licence: string }[];

describe('sea music (F85)', () => {
  const d = read<{ ideas: { rows: Record<string, number[]> }[] }>('F85');
  it('uses only recordings with an open licence', () => {
    const files = new Set(d.ideas.flatMap((i) => Object.keys(i.rows)));
    for (const f of files)
      expect(assets.find((a) => a.file === `sounds/${f}.mp3`)?.licence, f).toMatch(
        /^(CC0|CC BY [\d.]+|Public domain)$/,
      );
  });
  it('opens the one piece of an earlier release as the first of several', () => {
    const old = { speed: 0.28, rows: { orca: [1, 5] } };
    expect(Shape.parse(old)).toEqual({ at: 0, pieces: [old] });
  });
  it('keeps every piece in a backup, and refuses one that has been damaged', () => {
    const made = {
      at: 1,
      pieces: [
        { speed: 0.6, rows: { beluga: [0] } },
        { speed: 0.42, rows: {} },
      ],
    };
    const back = importProfile(exportProfile({ ...newProfile('Coral'), made: { F85: made } }, []));
    expect(JSON.stringify(back)).toContain('"beluga":[0]');
    expect(Shape.safeParse(made).success).toBe(true);
    expect(Shape.safeParse({ ...made, at: 2 }).success).toBe(false);
    expect(Shape.safeParse({ at: 0, pieces: Array(MOST + 1).fill(made.pieces[0]) }).success).toBe(false);
    expect(Shape.safeParse({ at: 0, pieces: [{ speed: 0.42, rows: { orca: [99] } }] }).success).toBe(false);
  });
});

describe('the X-ray view (F86)', () => {
  const d = read<{
    scans: { id: string; source: string; parts: { id: string; text: Text; source?: string }[] }[];
  }>('F86');
  it('scans at least ten Creatures, each with named parts and a source', () => {
    expect(d.scans.length).toBeGreaterThanOrEqual(10);
    for (const s of d.scans) {
      expect(creature(s.id), s.id).toBeTruthy();
      expect(s.parts.length, s.id).toBeGreaterThanOrEqual(5);
      expect(known(s.source), s.id).toBe(true);
      for (const p of s.parts) if (p.source) expect(known(p.source), `${s.id} ${p.id}`).toBe(true);
    }
  });
  it('says that the heart slows on a dive only for animals that hold their breath', () => {
    for (const s of d.scans)
      for (const p of s.parts)
        if (/slow/.test(p.text.full) && p.id === 'heart')
          expect(['mammal', 'bird'], s.id).toContain(creature(s.id).group);
  });
  it('never mentions blood being spilt, wounds or death', () => {
    expect(JSON.stringify(d)).not.toMatch(/bleed|wound|dead|kill|gore/i);
  });
});

describe('myth or fact (F87)', () => {
  const d = read<{ list: ({ id: string; verdict: string; real: Text; place: Text } & Note)[] }>('F87');
  it('matches at least six legends, each marked, placed and sourced', () => {
    expect(d.list.length).toBeGreaterThanOrEqual(6);
    for (const l of d.list) {
      expect(['myth', 'fact', 'part'], l.id).toContain(l.verdict);
      expect(l.real.full && l.place.full, l.id).toBeTruthy();
      expect(known(l.source), l.id).toBe(true);
    }
  });
});

describe('ocean careers (F88)', () => {
  it('explains the way into each of the three jobs, with sources', () => {
    const { jobs } = read<{ jobs: { id: string; path: Note[] }[] }>('F88');
    expect(jobs.map((j) => j.id)).toEqual(['vet', 'engineer', 'ranger']);
    for (const j of jobs) {
      expect(j.path.length, j.id).toBeGreaterThanOrEqual(2);
      expect(
        j.path.every((n) => known(n.source)),
        j.id,
      ).toBe(true);
    }
  });
  it('puts every seal on the beach, far enough apart to count', () => {
    for (const [at, n] of BEACHES.entries()) {
      const x = sealsAt(at);
      expect(x).toHaveLength(n);
      for (const [i, v] of x.entries()) {
        expect(v).toBeGreaterThan(40);
        expect(v).toBeLessThan(680);
        if (i) expect(v - x[i - 1]).toBeGreaterThan(35);
      }
    }
  });
});

describe('maths missions (F89)', () => {
  interface Q {
    id: string;
    topic: string;
    answer: number;
    steps: Text[];
    ks: string;
    pic: { kind: string; rows?: number[]; legs?: number[]; marks?: [number, string][] };
  }
  const d = read<{ levels: Text[]; sets: Q[][]; ks: Record<string, Text> }>('F89');
  it('has two levels, and each uses depth, distance and counting surveys', () => {
    expect(d.levels).toHaveLength(2);
    for (const set of d.sets)
      expect([...new Set(set.map((q) => q.topic))].sort()).toEqual(['count', 'depth', 'distance']);
  });
  it('explains the working of every answer, and names a Key Stage 2 skill', () => {
    for (const q of d.sets.flat()) {
      expect(d.ks[q.ks], q.id).toBeTruthy();
      const last = q.steps.map((s) => s.full.replaceAll(',', '')).join(' ');
      expect(last, q.id).toContain(String(q.answer));
    }
    expect(Object.keys(d.ks).filter((k) => !d.sets.flat().some((q) => q.ks === k))).toEqual([]);
  });
  it('has pictures that agree with the answers', () => {
    const q = (id: string) => d.sets.flat().find((x) => x.id === id)!;
    const sum = (l: number[]) => l.reduce((a, b) => a + b, 0);
    expect(sum(q('a3').pic.rows!)).toBe(q('a3').answer);
    expect(sum(q('a2').pic.legs!)).toBe(q('a2').answer);
    expect(sum(q('a6').pic.legs!)).toBe(q('a6').answer);
    expect(q('a1').pic.marks![1][0] - q('a1').pic.marks![0][0]).toBe(q('a1').answer);
    expect(q('b6').pic.legs![1] * 1000).toBe(q('b6').answer);
  });
});

describe('the ocean scale model (F90)', () => {
  const d = read<{
    landmarks: { m: number; source: string }[];
    stops: { m: number; creature?: string; source: string }[];
    bottom: { m: number; source: string };
  }>('F90');
  it('goes from the surface to the deepest known point through every Zone, and sources every depth', () => {
    expect(d.bottom.m).toBeGreaterThan(10_900);
    expect(new Set(d.stops.map((s) => zoneAt(s.m))).size).toBe(5);
    for (const s of [...d.stops, ...d.landmarks, d.bottom]) expect(known(s.source), String(s.m)).toBe(true);
    expect(d.landmarks.length).toBeGreaterThanOrEqual(3);
    expect(d.stops.map((s) => s.m)).toEqual(d.stops.map((s) => s.m).sort((a, b) => a - b));
  });
});

describe('the marine reserve (F93)', () => {
  const after = (rules: Rule[], years = 20) => {
    let y = START;
    for (let i = 0; i < years; i++) y = nextYear(y.fish, rules);
    return { fish: y.fish.reduce((a, b) => a + b), catch: y.catch };
  };
  const plan = (on: number[], small: number[] = []) =>
    BAY.map((_, i): Rule => (on.includes(i) ? 'on' : small.includes(i) ? 'small' : 'off'));
  const start = { fish: START.fish.reduce((a, b) => a + b), catch: START.catch };
  const reefs = BAY.flatMap((k, i) => (k === 'reef' ? [i] : []));
  it('loses fish when every boat can go everywhere, and gains them in a reserve', () => {
    expect(after(plan([])).fish).toBeLessThan(start.fish);
    expect(after(plan(reefs)).fish).toBeGreaterThan(start.fish * 2);
  });
  it('costs the boats at first, and pays them back later', () => {
    expect(after(plan(reefs), 1).catch).toBeLessThan(start.catch);
    expect(after(plan(reefs)).catch).toBeGreaterThan(start.catch);
  });
  it('leaves nothing to catch when the whole bay is shut', () => {
    expect(after(BAY.map(() => 'on' as const)).catch).toBe(0);
  });
  it('lets water for small boats recover, while they still fish there', () => {
    const small = after(plan([], NEAR));
    expect(small.fish).toBeGreaterThan(after(plan([])).fish);
    expect(small.catch).toBeGreaterThan(0);
    // Every square for small boats only: the fish recover, and there is still a catch.
    const all = after(BAY.map(() => 'small' as const));
    expect(all.fish).toBeGreaterThan(start.fish * 2);
    expect(all.catch).toBeGreaterThan(0);
  });
});

describe('sustainable fishing (F94)', () => {
  it('compares methods on every trip, with one best choice and a source for every claim', () => {
    const d = read<{
      trips: { id: string; about: Note; options: { level: string; best?: boolean; say: Note }[] }[];
      word: Note;
      fair: Note;
    }>('F94');
    for (const n of [d.word, d.fair]) expect(known(n.source)).toBe(true);
    for (const t of d.trips) {
      expect(known(t.about.source), t.id).toBe(true);
      expect(t.options.length, t.id).toBeGreaterThanOrEqual(2);
      expect(new Set(t.options.map((o) => o.level)).size, t.id).toBe(t.options.length);
      expect(
        t.options.filter((o) => o.best).map((o) => o.level),
        t.id,
      ).toEqual(['few']);
      for (const o of t.options) expect(o.say.fact && known(o.say.source), t.id).toBe(true);
    }
    expect(JSON.stringify(d)).not.toMatch(/\bdie|dead|kill|drown|suffer|greedy|cruel/i);
  });
});

describe('pledge cards (F95)', () => {
  it('asks for a Grown-up wherever an idea needs one', () => {
    const { ideas } = read<{ ideas: { id: string; text: Text; help?: boolean; source: string }[] }>('F95');
    expect(ideas.length).toBeGreaterThanOrEqual(8);
    for (const i of ideas) {
      expect(known(i.source), i.id).toBe(true);
      if (/Grown-up/.test(i.text.full)) expect(i.help, i.id).toBe(true);
    }
  });
});

describe('classroom links (F97)', () => {
  beforeAll(() => void vi.stubGlobal('location', { origin: 'https://example.org', pathname: '/' }));
  afterAll(() => void vi.unstubAllGlobals());
  const hash = (s: string, topic: string) => new URL(classLink(s, topic)).hash;
  it('open every Dive Site with free exploration, each of its Creatures, and every activity', () => {
    for (const s of SITES) {
      expect(readLesson(hash(s.id, 'free'))?.site.id).toBe(s.id);
      for (const c of creaturesAt(s.id)) expect(readLesson(hash(s.id, c.id))?.creature?.id).toBe(c.id);
    }
    for (const a of ACTIVITIES.filter(isTopic)) expect(readLesson(hash('reef', a.id))?.activity).toBe(a.id);
  });
  it('hold only a Dive Site and a topic', () => {
    expect(hash('reef', 'F33')).toBe('#class=reef.F33');
  });
  it('are ignored when they were changed or mistyped', () => {
    for (const bad of [
      '',
      '#class=',
      '#class=reef',
      '#class=reef.',
      '#class=reef.F999',
      '#class=reef.F97',
      // An animal that does not live there.
      '#class=reef.orca',
      '#class=nowhere.F33',
      '#class=reef.constructor',
      '#class=reef.F33.Coral',
      '#class=reef.F33&name=Coral',
      '#class=reef.%3Cscript%3E',
    ])
      expect(readLesson(bad), bad).toBeNull();
  });
  it('are what every lesson plan prints', () => {
    const plans = [
      ...readFileSync('content/activities/F187.json', 'utf8').matchAll(/"site": "(\w+)",\s+"open": "(\w+)"/g),
    ];
    expect(plans.length).toBeGreaterThan(3);
    for (const [, s, open] of plans) expect(readLesson(hash(s, open)), `${s}.${open}`).not.toBeNull();
  });
  describe('open a deep Dive Site for a new Player', () => {
    afterEach(() => void Object.assign(lesson, { site: null, creature: null }));
    it('and only the one that the teacher chose', () => {
      const p = newProfile('Coral');
      expect(isOpen(p, site('deep'))).toBe(false);
      lesson.site = 'deep';
      expect(isOpen(p, site('deep'))).toBe(true);
      expect(isOpen(p, site('vents'))).toBe(false);
    });
    it('and let everyone go deep enough to meet the Creature in the link', () => {
      for (const c of CREATURES) {
        const s = site(c.site);
        Object.assign(lesson, { site: s.id, creature: c.id });
        const way = lessonWay(s);
        const deepest = { scuba: 40, snorkel: 40, expedition: 11_000 }[way as string];
        const reach = deepest ?? Math.max(200, lessonRating(s));
        expect(c.behaviour.depth[0], c.id).toBeLessThan(reach);
      }
    });
  });
});

describe('seasonal events (F100)', () => {
  it('come back in the same months every year, with a source for each', () => {
    const { events } = read<{ events: { id: string; months: number[]; ask: Note; facts: Note[] }[] }>('F100');
    expect(events.length).toBeGreaterThanOrEqual(4);
    for (const e of events) {
      expect(e.months.length, e.id).toBeGreaterThan(0);
      expect(
        e.months.every((m) => m >= 1 && m <= 12),
        e.id,
      ).toBe(true);
      expect(
        [e.ask, ...e.facts].every((n) => known(n.source)),
        e.id,
      ).toBe(true);
    }
  });
});

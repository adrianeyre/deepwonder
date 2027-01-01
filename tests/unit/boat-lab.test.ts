import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import F32 from '../../content/activities/F32.json';
import F33 from '../../content/activities/F33.json';
import F35 from '../../content/activities/F35.json';
import F36 from '../../content/activities/F36.json';
import F37 from '../../content/words.json';
import { waits } from '../../src/content/release';
import F80 from '../../content/activities/F80.json';
import F81 from '../../content/activities/F81.json';
import F82 from '../../content/activities/F82.json';
import F83 from '../../content/activities/F83.json';
import assets from '../../content/assets.json';
import sounds from '../../content/sounds.json';
import { FEATURES } from '../../src/activities/b-shared';
import { inSentence } from '../../src/activities/D-shared';
import { CREATURES, SOURCES, creature } from '../../src/content';
import { textKey } from '../../src/content/key';

/** Release 1.1. Each test names the feature whose acceptance criteria it checks. */
const narrated = (pack: string) =>
  JSON.parse(readFileSync(`public/audio/en/${pack}.json`, 'utf8')) as Record<string, unknown>;

describe('F32, the food web', () => {
  it.each(F32.webs)('$site uses Creatures from that Dive Site, with a source for every link', (web) => {
    const names: Record<string, unknown> = F32.names;
    const ids = Object.keys(web.at);
    for (const id of ids) if (!names[id]) expect(creature(id)?.site, id).toBe(web.site);
    for (const l of web.links) {
      expect(ids).toContain(l.eater);
      expect(ids).toContain(l.food);
      expect(SOURCES[l.source], l.source).toBeDefined();
    }
  });
  it.each(F32.webs)('$site explains what changes when any one of them is removed', (web) => {
    const gone = web.gone as unknown as Record<string, { more?: string[]; less?: string[]; source: string }>;
    expect(Object.keys(gone).sort()).toEqual(Object.keys(web.at).sort());
    for (const [id, g] of Object.entries(gone)) {
      const changed = [...(g.more ?? []), ...(g.less ?? [])];
      expect(changed.length, id).toBeGreaterThan(0);
      expect(changed).not.toContain(id);
      for (const x of changed) expect(Object.keys(web.at)).toContain(x);
      expect(SOURCES[g.source], g.source).toBeDefined();
      // Whatever ate only this one has to go short.
      for (const l of web.links)
        if (l.food === id && web.links.filter((x) => x.eater === l.eater).length === 1)
          expect(g.less, `${l.eater} without ${id}`).toContain(l.eater);
    }
  });
});

describe('F33, sorting', () => {
  const items = F33.items.flat();
  it('has all five groups, and puts every Creature in its true one', () => {
    expect(new Set(items.map((i) => i.bin))).toEqual(new Set(['fish', 'mammal', 'bird', 'reptile', 'none']));
    const bin = (group: string) =>
      ['bony fish', 'shark or ray', 'jawless fish'].includes(group)
        ? 'fish'
        : ['mammal', 'bird', 'reptile'].includes(group)
          ? group
          : 'none';
    for (const i of items) expect(bin(creature(i.creature).group), i.id).toBe(i.bin);
  });
  it('explains every answer, and includes a whale and a seahorse', () => {
    for (const i of items) expect(i.why.full && i.hint.full && SOURCES[i.source], i.id).toBeTruthy();
    expect(items.map((i) => i.id)).toEqual(expect.arrayContaining(['humpback-whale', 'seahorse']));
  });
});

describe('F35, sounds', () => {
  it('uses only recordings that exist, with an open licence', () => {
    for (const id of Object.keys(F35.calls)) {
      expect(sounds.find((s) => s.file === `${id}.mp3`)?.creature, id).toBe(id);
      expect(existsSync(`public/sounds/${id}.mp3`), id).toBe(true);
      const licence = assets.find((a) => a.file === `sounds/${id}.mp3`)?.licence;
      expect(['CC0', 'CC BY 4.0', 'Public domain'], id).toContain(licence);
    }
  });
});

describe('F36, explorers', () => {
  it('includes the four people named in the product document', () => {
    const names = F36.people.map((p) => p.name.full);
    for (const n of ['Sylvia Earle', 'Marie Tharp', 'Jacques Piccard', 'Don Walsh'])
      expect(names).toContain(n);
  });
  it('has a source for every statement, and quotes nobody', () => {
    for (const f of F36.people.flatMap((p) => p.facts)) {
      expect(SOURCES[f.source], f.source).toBeDefined();
      expect(`${f.text.easy} ${f.text.full}`).not.toMatch(/[“”"]/);
    }
  });
});

describe('F37, words', () => {
  it('has a meaning at both reading levels and says every word aloud', () => {
    const index = narrated('words');
    for (const w of F37) {
      expect(w.say && w.meaning.easy && w.meaning.full, w.id).toBeTruthy();
      for (const line of [w.word, w.meaning.easy, w.meaning.full])
        expect(index[textKey(line)], line).toBeDefined();
    }
  });
});

describe('F38, names in a sentence', () => {
  it('keeps the capital letters of places and people only', () => {
    expect(inSentence('Orca')).toBe('orca');
    expect(inSentence('King angelfish')).toBe('king angelfish');
    expect(inSentence('Adélie penguin')).toBe('Adélie penguin');
    expect(inSentence('California sea lion')).toBe('California sea lion');
    expect(inSentence("Bryde's whale")).toBe("Bryde's whale");
  });
});

describe('F80, the Captain', () => {
  it('answers at least 30 questions, each with a source and narration', () => {
    const index = narrated('act-F80');
    expect(F80.all.length).toBeGreaterThanOrEqual(30);
    expect(new Set(F80.all.map((q) => q.id)).size).toBe(F80.all.length);
    for (const q of F80.all) {
      expect(SOURCES[q.source], q.id).toBeDefined();
      for (const line of [q.ask.easy, q.ask.full, q.text.easy, q.text.full])
        expect(index[textKey(line)], line).toBeDefined();
    }
  });
  it('has a question about every Creature, so that every Scan brings something to ask', () => {
    const about = new Set(F80.all.flatMap((q) => ('creature' in q ? [q.creature] : [])));
    expect(CREATURES.map((c) => c.id).filter((id) => !about.has(id))).toEqual([]);
    // One about a Creature that nobody has checked yet waits with it.
    for (const id of about) expect(!!creature(id!) || waits(id!), id).toBe(true);
  });
});

describe('F81, designs', () => {
  it('tries at least three Zones, and every part suits one but not all', () => {
    const zones = F81.zones.map((z) => z.id);
    expect(zones.length).toBeGreaterThanOrEqual(3);
    for (const o of F81.groups.flatMap((g) => g.options)) {
      expect(o.good.length, o.id).toBeGreaterThan(0);
      expect(o.good.length, o.id).toBeLessThan(zones.length);
      expect(zones).toEqual(expect.arrayContaining(o.good));
    }
  });
  it('never calls a design a failure', () => {
    expect(JSON.stringify(F81)).not.toMatch(/\b(fail\w*|wrong|bad|dies|died|lose|lost)\b/i);
  });
});

describe('F82, the sketchbook', () => {
  it('has parts to label on every page, far enough apart to tell which is meant', () => {
    const places = (p: { at: number[]; also?: number[][] }) => [p.at, ...(p.also ?? [])];
    for (const s of F82.subjects) {
      expect(creature(s.id), s.id).toBeDefined();
      expect(s.parts.length).toBeGreaterThanOrEqual(3);
      for (const [i, a] of s.parts.entries())
        for (const b of s.parts.slice(i + 1))
          for (const p of places(a))
            for (const q of places(b))
              expect(
                Math.hypot(p[0] - q[0], (p[1] - q[1]) * 0.75),
                `${s.id}: ${a.id} and ${b.id}`,
              ).toBeGreaterThan(0.105);
    }
  });
});

describe('F83, guess who', () => {
  it('can answer every question, and no question gives the same answer for all', () => {
    expect(F83.props.map((p) => p.id).sort()).toEqual(Object.keys(FEATURES).sort());
    for (const [id, f] of Object.entries(FEATURES)) {
      const yes = CREATURES.filter(f).length;
      expect(yes, id).toBeGreaterThan(0);
      expect(yes, id).toBeLessThan(CREATURES.length);
    }
  });
  it('answers accurately for Creatures that are easy to get wrong', () => {
    const yes = (id: string) => Object.keys(FEATURES).filter((f) => FEATURES[f](creature(id)));
    expect(yes('humpback-whale')).toEqual(['backbone', 'lungs', 'mammal', 'big', 'icy']);
    expect(yes('seahorse')).toEqual(['backbone', 'fish']);
    expect(yes('whale-shark')).toEqual(['backbone', 'fish', 'shark', 'big']);
    expect(yes('mosasaur')).toEqual(['backbone', 'lungs', 'reptile', 'big', 'extinct']);
    expect(yes('common-starfish')).toEqual([]);
    expect(yes('portuguese-man-o-war')).toEqual(['sting', 'small']);
  });
});

it('every activity of release 1.1 is in a list that the Boat shows', () => {
  const listed = readdirSync('content/activity-lists').flatMap((f) =>
    (JSON.parse(readFileSync(`content/activity-lists/${f}`, 'utf8')) as { id: string }[]).map((a) => a.id),
  );
  for (const n of [32, 33, 34, 35, 36, 37, 38, 46, 80, 81, 82, 83]) expect(listed).toContain(`F${n}`);
});

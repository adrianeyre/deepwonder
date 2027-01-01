import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import F162 from '../../content/activities/F162.json';
import F165 from '../../content/activities/F165.json';
import F166 from '../../content/activities/F166.json';
import F167 from '../../content/activities/F167.json';
import F168 from '../../content/activities/F168.json';
import F170 from '../../content/activities/F170.json';
import F182 from '../../content/activities/F182.json';
import F184 from '../../content/activities/F184.json';
import F185 from '../../content/activities/F185.json';
import F186 from '../../content/activities/F186.json';
import F187 from '../../content/activities/F187.json';
import F188 from '../../content/activities/F188.json';
import F189 from '../../content/activities/F189.json';
import F190 from '../../content/activities/F190.json';
import { ACTIVITIES } from '../../src/activities';
import { FOLDS } from '../../src/activities/D-folds';
import { chart, type Search } from '../../src/activities/F186';
import { SOURCES, creature, site } from '../../src/content';
import { readLesson } from '../../src/ui/link';
import { FIRST_24 } from './first';

/** Release 2.4. Each test names the feature whose acceptance criteria it checks. */
const sourced = (id: string | undefined) => expect(SOURCES[id ?? ''], id).toBeDefined();

describe('F166, sea legends', () => {
  it('has at least six stories, each from a different people, with a named source', () => {
    expect(F166.legends.length).toBeGreaterThanOrEqual(6);
    expect(new Set(F166.legends.map((l) => l.people.full)).size).toBe(F166.legends.length);
    for (const l of F166.legends) sourced(l.source);
  });
  it('keeps stories apart from Facts', () => {
    for (const l of F166.legends) {
      for (const p of l.parts) expect(p).not.toHaveProperty('fact');
      expect(l.fact.fact).toBe(true);
      expect(l.fact.source).not.toBe(l.source);
      sourced(l.fact.source);
    }
  });
});

describe('F182, kitchen science', () => {
  it('has at least six experiments, each with steps, what to look for and why', () => {
    expect(F182.labs.length).toBeGreaterThanOrEqual(6);
    for (const l of F182.labs) {
      expect(l.needs.length, l.id).toBeGreaterThan(0);
      expect(l.steps.length, l.id).toBeGreaterThan(2);
      sourced(l.why.source);
    }
  });
  it('asks for a Grown-up wherever something is cut, hot or sour', () => {
    for (const l of F182.labs) {
      const all = JSON.stringify([l.needs, l.steps]);
      if (/\bcut|chop|[Hh]ot water|[Vv]inegar/.test(all)) expect(l.help, l.id).not.toBeNull();
    }
  });
  it('never suggests tasting an experiment', () => {
    expect(F182.ui.safe.full).toMatch(/Do not eat or drink/);
    for (const l of F182.labs) expect(JSON.stringify(l), l.id).not.toMatch(/\btastes?\b/);
  });
});

describe('F185, water safety', () => {
  const text = JSON.stringify(F185);
  it('covers flags, currents and calling for help, with the UK number at both reading levels', () => {
    expect(F185.flags.map((f) => f.id)).toEqual(['redyellow', 'chequered', 'red', 'sock']);
    expect(F185.ripNotes.length).toBeGreaterThan(3);
    const number = F185.call[0];
    for (const level of ['easy', 'full'] as const) {
      expect(number.options[number.answer][level]).toContain('999');
      expect(number.why[level]).toContain('999');
      expect(F185.warn[level]).toMatch(/lessons/);
    }
    expect(text).toContain('Coastguard');
  });
  it('takes its advice on what to do from recognised safety organisations', () => {
    const advice = [...F185.flags.map((f) => f.say), ...F185.rules, ...F185.call.filter((c) => c.fact)];
    for (const a of advice) expect(['c-rnli-met', 'c-hmcg']).toContain(a.source);
  });
  it('shows the date on which it was last checked', () => {
    const date = new Date(`${F185.checkedOn}T00:00:00Z`).toLocaleDateString('en-GB', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
      timeZone: 'UTC',
    });
    expect(F185.checked.easy).toContain(date);
    expect(F185.checked.full).toContain(date);
  });
});

describe('F186, the family challenge', () => {
  const JOBS = ['life', 'depth', 'bed', 'temp'] as const;
  const all = F186.missions.flatMap((m, i) =>
    m.searches.map((s, round) => ({
      m,
      s: s as Search,
      seed: i * 10 + round + 3,
      name: `${m.id} ${round + 1}`,
    })),
  );
  it.each(all)('$name has one right square, and needs every person to find it', ({ m, s, seed }) => {
    const cells = chart(s, m.others, seed);
    expect(cells.filter((c) => JOBS.every((j) => c.fits[j]))).toHaveLength(1);
    for (const j of JOBS)
      expect(cells.filter((c) => JOBS.every((k) => k === j || c.fits[k])).length, j).toBeGreaterThan(1);
    for (const c of cells) {
      // What is on the chart agrees with each clue exactly.
      expect(c.depth > s.depth).toBe(c.fits.depth);
      expect(c.temp < s.temp).toBe(c.fits.temp);
      expect(c.bed === s.bed).toBe(c.fits.bed);
      expect(c.life === s.life).toBe(c.fits.life);
    }
  });
  it.each(F186.missions)('$id shows only animals that live at those depths', (m) => {
    const depths = m.searches.map((s) => s.depth);
    // The shallowest and deepest squares that a chart can hold.
    const [top, bottom] = [Math.min(...depths) * 0.3, Math.max(...depths) * 1.8];
    for (const id of [...m.others, ...m.searches.map((s) => s.life)]) {
      const [a, b] = creature(id).behaviour.depth;
      expect(a <= bottom && b >= top, `${id} at ${top} to ${bottom} m`).toBe(true);
    }
    for (const s of m.searches) expect(m.others, 'others').toContain(s.life);
  });
  it('puts each animal to find where its own page says that it lives', () => {
    for (const { s, name } of all) {
      const [a, b] = creature(s.life).behaviour.depth;
      expect(s.depth * 1.8 >= a && s.depth <= b * 2.5, `${name} ${s.life}`).toBe(true);
    }
  });
});

describe('F187, lesson plans', () => {
  const prd = readFileSync('docs/product-requirements-document/deepwonder-prd.md', 'utf8');
  const table = prd.slice(prd.indexOf('### 8.1'), prd.indexOf('### 8.2'));
  const topics = [...table.matchAll(/^\| ([A-Z][a-z ]+?) \|/gm)]
    .map((m) => m[1])
    .filter((t) => t !== 'Topic');
  it('has one plan for each curriculum topic in section 8.1', () => {
    expect(topics.length).toBeGreaterThanOrEqual(6);
    expect(F187.plans.map((p) => p.topic.full).sort()).toEqual([...topics].sort());
  });
  it.each(F187.plans)('$id adds up to its stated time, and its link opens for a class', (p) => {
    expect(p.plan.reduce((n, [minutes]) => n + Number(minutes), 0)).toBe(p.time);
    const l = readLesson(`#class=${p.site}.${p.open}`);
    expect(l?.activity).toBe(p.open);
    expect(l?.site.id).toBe(p.site);
  });
  it('names only activities and Dive Sites that exist, by their real names', () => {
    const text = F187.plans.map((p) => JSON.stringify([p.ready, p.plan])).join(' ');
    const titles = ACTIVITIES.map((a) => a.title.full);
    for (const name of [
      'Beach checklist',
      'Sorting game',
      'Food web puzzle',
      'Reef builder',
      'Life cycles',
      'Whose egg?',
      'Kitchen science',
      'Design a creature',
      'Submarine designer',
      'Photo editor',
      'Pledge cards',
      'People and the sea',
    ]) {
      expect(text, name).toContain(name);
      expect(titles, name).toContain(name);
    }
    for (const p of F187.plans) {
      const said = /the ([A-Z][\w ]+?) Dive Site/.exec(JSON.stringify(p.plan))?.[1];
      if (said) expect(site(p.site).name).toBe(said);
    }
  });
  it('says that no teacher has reviewed them yet, until one has', () =>
    expect(F187.ui.status.full).toMatch(/not been reviewed/));
});

describe('F190, craft guides', () => {
  it('has at least six makes, each with what is needed and when a Grown-up should help', () => {
    expect(F190.crafts.length).toBeGreaterThanOrEqual(6);
    for (const c of F190.crafts) {
      expect(c.needs.length, c.id).toBeGreaterThan(0);
      expect(c.help.full.length, c.id).toBeGreaterThan(10);
      sourced(c.source);
    }
  });
  it('has one drawing for every step of a folded make', () => {
    for (const [id, frames] of Object.entries(FOLDS))
      expect(frames(), id).toHaveLength(F190.crafts.find((c) => c.id === id)!.steps.length);
  });
  it('lists every tool that the steps use', () => {
    const tools: [RegExp, RegExp][] = [
      [/\b[Cc]ut\b/, /[Ss]cissors/],
      [/\b[Gg]lue\b/, /glue/],
      [/\b[Dd]raw\b/, /[Pp]en/],
      [/\b[Cc]olour a\b/, /colouring pens|crayons/],
      [/\bhole\b/, /hole punch/],
      [/\bstring\b/, /string/],
      [/\b[Ss]taple\b/, /stapler/],
    ];
    for (const c of F190.crafts) {
      const [steps, needs] = [c.steps, c.needs].map((x) => x.map((t) => t.full).join(' '));
      for (const [does, tool] of tools) if (does.test(steps)) expect(needs, `${c.id} ${does}`).toMatch(tool);
    }
  });
});

describe('the other features of release 2.4', () => {
  it('F165 crosses at least three Dive Sites, and F162 leads between them', () => {
    expect(new Set(Object.values(F165.nodes).map((n) => n.site)).size).toBeGreaterThanOrEqual(3);
    expect(new Set(F162.pages.map((p) => p.site)).size).toBeGreaterThanOrEqual(3);
    for (const p of F162.pages) sourced(p.fact.source);
  });
  it('F167 follows at least six Creatures through all 24 hours, with sources', () => {
    expect(F167.animals.length).toBeGreaterThanOrEqual(6);
    for (const a of F167.animals) {
      expect(a.hours[0].from, a.id).toBe(0);
      expect(a.hours.at(-1)!.to, a.id).toBe(24);
      a.hours.forEach((h, i) => {
        if (i) expect(h.from, a.id).toBe(a.hours[i - 1].to);
        sourced(h.source);
      });
    }
  });
  it('F168 has at least six inventions, and a source for every one', () => {
    expect(F168.items.length).toBeGreaterThanOrEqual(6);
    for (const i of F168.items) for (const n of i.notes) sourced(n.source);
  });
  it('F170 has at least three stories, each with endings to compare', () => {
    expect(F170.stories.length).toBeGreaterThanOrEqual(3);
    for (const s of F170.stories)
      expect(Object.values(s.nodes).filter((n) => 'ending' in n).length, s.id).toBeGreaterThan(1);
  });
  it('F184 gives a source and a date for every idea', () => {
    for (const a of F184.aisles)
      for (const i of a.ideas) {
        sourced(i.note.source);
        expect(i.date, i.id).toMatch(/\d{4}$/);
      }
  });
  it('F188 has a story for each of the first 24 Creatures', () => {
    const told = new Set(F188.tales.map((t) => t.id));
    expect(
      Object.values(FIRST_24)
        .flat()
        .filter((id) => !told.has(id)),
    ).toEqual([]);
  });
  it('F189 has entries with sources in all twelve months', () => {
    expect(F189.months).toHaveLength(12);
    for (const m of F189.months) {
      expect(m.list.length).toBeGreaterThan(0);
      for (const e of m.list) sourced(e.source);
    }
  });
});

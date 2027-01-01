import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import ui from '../../content/ui.json';
import {
  AvatarLook,
  EARNED,
  EARNED_KINDS,
  FREE,
  Gear,
  PALETTE,
  PATTERNS,
  READY,
  SKINS,
  isUnlocked,
  needOf,
  newItems,
} from '../../src/game/avatar';
import { textKey } from '../../src/content/key';
import { spokenPacks } from '../../src/content/spoken';
import { BADGES, RANKS, rankOf } from '../../src/game/progress';
import { exportProfile, importProfile, newProfile, type Profile } from '../../src/game/save';
import { withItems } from '../../src/game/store';

const words = ui as Record<string, string>;
const old = (gear: object, more: object = {}) =>
  importProfile(
    JSON.stringify({
      app: 'deepwonder',
      v: 2,
      profile: { id: 'a', name: 'Pearl', created: 1, gear, ...more },
    }),
  ).profile;

describe('saving the Avatar (#287)', () => {
  it('brings every choice back, with several aids at once', () => {
    const p = newProfile('Coral');
    p.gear.look = AvatarLook.parse({
      glasses: { id: 'round', main: 'red' },
      hearing: 'behind',
      cochlear: true,
      arm: 'swim',
      leg: 'blade',
      chair: 'active',
      mask: { id: 'single' },
      tank: { id: 'twin' },
      torch: { id: 'stick' },
      jacket: { id: 'fleece', main: 'pink', accent: 'navy', pattern: 'waves' },
      patch: 'first-scan',
    });
    p.kept = ['tank-twin'];
    expect(importProfile(exportProfile(p, [])).profile).toEqual(p);
  });
  it('opens a save with the old gear in the matching new items', () => {
    const { gear, kept } = old({
      suit: 'plum',
      gloves: 'red',
      fins: 'pink',
      paint: 'teal',
      interior: 'brass',
      skin: 's5',
      hair: 'braids',
      hairColour: 'ginger',
      aid: 'glasses',
    });
    expect(gear.look).toMatchObject({
      skin: 's5',
      hair: 'braid',
      hairColour: 'ginger',
      suit: { id: 'dry', main: 'plum' },
      gloves: { id: 'five', main: 'red' },
      fins: { id: 'paddle', main: 'pink' },
      glasses: { id: 'round' },
    });
    expect(gear).toMatchObject({ paint: 'teal', interior: 'brass' });
    // What is being worn stays open, whatever the new rules say.
    expect(kept).toEqual(expect.arrayContaining(['suit-dry', 'paint-teal', 'interior-brass']));
  });
  it('keeps old aids, a headscarf and everything that was already open', () => {
    expect(old({ aid: 'hearing' }).gear.look.hearing).toBe('behind');
    expect(old({ aid: 'prosthetic' }).gear.look.leg).toBe('blade');
    // An afro stays an afro.
    expect(words[`av-hair-${old({ hair: 'afro' }).gear.look.hair}`]).toBe('Afro');
    expect(old({ hair: 'scarf' }).gear.look.cover.id).toBe('hijab');
    const words24 = Array.from({ length: 24 }, (_, i) => `x${i}`);
    const { kept } = old({}, { activities: words24 });
    for (const k of ['paint-white', 'paint-orangered', 'paint-teal', 'paint-purple', 'interior-modern'])
      expect(kept).toContain(k);
  });
  it('gives a starter in place of an item that is unknown or damaged, and still opens', () => {
    const p = JSON.parse(exportProfile(newProfile('Coral'), [])) as { profile: { gear: unknown } };
    p.profile.gear = {
      paint: 'gold',
      interior: 7,
      look: { hair: 'mohawk', skin: null, suit: { id: 'space', main: 'tartan' }, hat: 'crown', cochlear: 3 },
    };
    const { gear } = importProfile(JSON.stringify(p)).profile;
    expect(gear).toEqual(Gear.parse({}));
    p.profile.gear = 'none';
    expect(importProfile(JSON.stringify(p)).profile.gear).toEqual(Gear.parse({}));
  });
});

describe('appearance (#288)', () => {
  it('offers the agreed number of each, all free', () => {
    const real = (k: 'cover' | 'glasses' | 'hearing' | 'arm' | 'leg' | 'chair' | 'hair') =>
      (FREE[k] as readonly string[]).filter((x) => x !== 'none').length;
    expect([FREE.body.length, FREE.face.length, real('hair'), real('cover'), real('glasses')]).toEqual([
      4, 8, 12, 4, 4,
    ]);
    expect([real('hearing'), real('arm'), real('leg'), real('chair')]).toEqual([2, 2, 2, 2]);
    for (const k of Object.keys(FREE)) expect(EARNED).not.toHaveProperty(k);
  });
});

describe('earning items (#291)', () => {
  const all = EARNED_KINDS.flatMap((kind) => EARNED[kind].map(({ id }) => ({ kind, id })));
  it('has the agreed number of each kind, and a free starter', () => {
    expect(Object.fromEntries(EARNED_KINDS.map((k) => [k, EARNED[k].length]))).toMatchObject({
      suit: 6,
      mask: 5,
      fins: 5,
      gloves: 4,
      tank: 3,
      torch: 3,
      // Six hats, and no hat.
      hat: 7,
      jacket: 6,
    });
    for (const k of EARNED_KINDS) expect(needOf(k, EARNED[k][0].id)).toBeUndefined();
    expect(needOf('hat', 'cap')).toBeUndefined();
  });
  it('asks only for things that exist, and never for a Quiz', () => {
    for (const { kind, id } of all) {
      const need = needOf(kind, id);
      if (need?.by === 'badge') {
        expect(BADGES.map((b) => b.id)).toContain(need.badge);
        expect(need.badge).not.toMatch(/quiz/);
      }
      if (need?.by === 'rank') expect(need.n).toBeLessThan(RANKS.length);
    }
  });
  it('matches the table in the product document', () => {
    const prd = readFileSync('docs/product-requirements-document/deepwonder-prd.md', 'utf8');
    for (const { kind, id } of all) {
      const need = needOf(kind, id);
      if (!need) continue;
      const how =
        need.by === 'badge'
          ? `Earn the Badge “${words[`badge-${need.badge}`]}”`
          : need.by === 'rank'
            ? `Reach the Rank “${words[`rank-${need.n}`]}”`
            : need.by === 'missions' && need.n === 1
              ? 'Finish a Mission'
              : words[`earn-${need.by}`].replace('{n}', String(need.n)).slice(0, -1);
      expect(prd).toContain(`| ${words[`av-${kind}`]} | ${words[`av-${kind}-${id}`]} | ${how} |`);
    }
  });
  it('counts progress that was already made, and keeps an item for good', () => {
    const p: Profile = { ...newProfile('Coral'), fresh: [], scanned: ['a', 'b', 'c'] };
    const now = withItems(p);
    expect(now.kept).toContain('suit-shorty');
    expect(now.fresh).toEqual(now.kept);
    expect(newItems(now, rankOf(now))).toEqual([]);
    // Even with nothing Scanned any more, the item stays.
    expect(isUnlocked({ kept: now.kept }, 'suit', 'shorty')).toBe(true);
    expect(withItems({ ...now, scanned: [] }).kept).toEqual(now.kept);
    expect(isUnlocked({ kept: [] }, 'suit', 'shorty')).toBe(false);
  });
});

describe('the editor (#292)', () => {
  it('has a name for every choice', () => {
    for (const [k, ids] of Object.entries(FREE))
      for (const id of ids)
        expect(words[k === 'skin' ? `colour-${id}` : `av-${k}-${id}`], `${k} ${id}`).toBeTruthy();
    for (const k of EARNED_KINDS)
      for (const { id } of EARNED[k]) expect(words[`av-${k}-${id}`], `${k} ${id}`).toBeTruthy();
    for (const id of [...Object.keys(PALETTE), ...Object.keys(SKINS)])
      expect(words[`colour-${id}`]).toBeTruthy();
    for (const id of PATTERNS) expect(words[`pattern-${id}`]).toBeTruthy();
  });
  it('can read out every choice, and every Badge that can be a patch', () => {
    const { locker } = spokenPacks({
      creatures: [],
      sites: [],
      missions: [],
      captain: {},
      describe: {},
      activities: {},
      words: [],
      lists: [],
      sounds: [],
      ui: words,
    });
    const recorded = JSON.parse(readFileSync('public/audio/en/locker.json', 'utf8')) as object;
    for (const { id } of BADGES) expect(locker).toContain(words[`badge-${id}`]);
    for (const k of ['locker-me', 'locker-sub', 'pose-stand', 'pose-wave', 'pose-sit'])
      expect(locker).toContain(words[k]);
    for (const line of locker) expect(recorded, line).toHaveProperty(textKey(line));
  });
  it('never asks for a recording of a text that was left empty', () => {
    const packs = spokenPacks({
      creatures: [],
      sites: [],
      missions: [],
      captain: {},
      describe: {},
      activities: { F38: { a: { easy: '', full: '' }, b: { easy: 'Print', full: 'Print' } } },
      words: [],
      lists: [],
      sounds: [],
      ui: {},
    });
    expect(packs['act-F38']).toEqual(['Print']);
  });
  it('has ready-made Avatars that wear only what is free', () => {
    expect(new Set(READY.map((r) => JSON.stringify(r.look))).size).toBe(READY.length);
    for (const { id, look } of READY) {
      expect(words[`ready-${id}`]).toBeTruthy();
      for (const k of ['suit', 'mask', 'fins', 'gloves', 'tank', 'torch', 'hat', 'jacket'] as const)
        expect(needOf(k, look[k].id)).toBeUndefined();
    }
  });
});

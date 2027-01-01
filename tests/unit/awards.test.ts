import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { BADGES, UPGRADES } from '../../src/game/progress';

const ids = [...BADGES.map((b) => `badge-${b.id}`), ...UPGRADES.map((u) => `upgrade-${u.id}`)];
const assets = JSON.parse(readFileSync('content/assets.json', 'utf8')) as {
  file: string;
  licence: string;
  changes?: string;
}[];

describe('the models of Badges and Upgrades', () => {
  it.each(ids)('%s has a picture, a full model and a light model', (id) => {
    for (const kind of ['webp', 'lod0.glb', 'lod1.glb'])
      expect(existsSync(`public/awards/${id}.${kind}`), kind).toBe(true);
  });
  it('credits the authors of the animals that are shown', () => {
    const fish = assets.find((a) => a.file === 'awards/badge-first-scan.glb');
    expect(fish?.licence).toBe('CC BY 4.0');
    expect(fish?.changes).toContain('Bindestrek');
  });
});

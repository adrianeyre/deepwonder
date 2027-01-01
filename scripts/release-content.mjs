// What this build shows. content/release.json says which release that is, and which one each feature belongs to.
// Everything is in release 1.0. A feature without a release was removed from the roadmap, and is left out.
import { readFileSync, readdirSync } from 'node:fs';

const read = (f) => JSON.parse(readFileSync(new URL(`../content/${f}`, import.meta.url), 'utf8'));
const file = JSON.parse(readFileSync(new URL('../content/release.json', import.meta.url), 'utf8'));
export const SHOWN = file.shown;
if (!/^\d+\.\d+$/.test(SHOWN))
  throw new Error(`"shown" in content/release.json has to be a release like 1.0, not ${SHOWN}`);
/** A preview says so on its first screen, and asks search engines to leave it out. */
export const PREVIEW = file.preview;
export const ROBOTS = PREVIEW ? 'noindex' : 'index, follow, max-image-preview:large, max-snippet:-1';
/** Where the build goes. */
export const DIST = process.env.DIST || 'dist';

const number = (r) => {
  const [a, b] = r.split('.').map(Number);
  return a * 1000 + b;
};
/** Whether something from this release is shown. Without a release, it is not ready for anybody. */
export const upTo = (r) => !!r && number(r) <= number(SHOWN);
export const showsSite = (s) => upTo(s.release);
/**
 * Creatures whose Facts nobody has checked yet. They are Supporting Life until somebody does, so each of them is in
 * content/life too. An entry in content/reviews.json opens its page. SHOW_UNCHECKED=1 opens them all, for whoever
 * checks or tests them, and is never used for the site that Players visit.
 */
export function waiting() {
  if (process.env.SHOW_UNCHECKED === '1') return [];
  const pages = new Set(readdirSync(new URL('../content/creatures/', import.meta.url)));
  const reviews = read('reviews.json');
  return readdirSync(new URL('../content/life/', import.meta.url))
    .flatMap((f) => read(`life/${f}`))
    .map((l) => l.id)
    .filter((id) => pages.has(`${id}.json`) && !reviews[id]);
}
const WAITING = new Set(waiting());
/** `home` is the Creature's Dive Site. */
export const showsCreature = (c, home) =>
  showsSite(home) && upTo(file.creatures[c.id] ?? home.release) && !WAITING.has(c.id);

/** How many places and animals this build has, for the descriptions that search engines read. */
export function counts() {
  const all = (d) => {
    const folder = new URL(`../content/${d}/`, import.meta.url);
    return readdirSync(folder)
      .filter((f) => f.endsWith('.json'))
      .map((f) => JSON.parse(readFileSync(new URL(f, folder), 'utf8')));
  };
  const sites = new Map(all('sites').map((s) => [s.id, s]));
  return {
    sites: [...sites.values()].filter(showsSite).length,
    creatures: all('creatures').filter((c) => showsCreature(c, sites.get(c.site))).length,
  };
}

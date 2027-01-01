import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { dirname, join, normalize } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ACTIVITIES } from '../../src/activities';
import { CREATURES, MISSIONS, SITES } from '../../src/content';

const pages = ['README.md', 'GLOSSARY.md'].concat(
  readdirSync('docs', { recursive: true, encoding: 'utf8' })
    .filter((f) => f.endsWith('.md'))
    .map((f) => join('docs', f)),
);
// Examples in code are not links.
const text = new Map(
  pages.map((p) => [p, readFileSync(p, 'utf8').replace(/```[\s\S]*?```|`[^`\n]*`/g, 'code')]),
);

/** Every file that a page links to or shows, with the heading it points at. */
const links = (page: string) =>
  [...text.get(page)!.matchAll(/\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"/g)]
    .map((m) => m[1] ?? m[2] ?? '')
    // The CI badge is a page of GitHub, in whichever repository this is.
    .filter((to) => !/^(https?:|mailto:|[.][.][/][.][.][/]actions[/])/.test(to))
    .map((to) => {
      const [file = '', heading] = decodeURI(to).split('#');
      return { to, file: file ? normalize(join(dirname(page), file)) : page, heading };
    });

/** The names that GitHub gives to the headings of a page, and those the page sets itself. */
const anchors = new Map<string, Set<string>>();
const headings = (page: string) => {
  let found = anchors.get(page);
  if (!found) {
    found = new Set();
    const body = readFileSync(page, 'utf8').replace(/```[\s\S]*?```/g, '');
    for (const [, id] of body.matchAll(/<a id="([^"]+)"/g)) found.add(id!);
    for (const [, title] of body.matchAll(/^#+ (.+)$/gm)) {
      const slug = title!
        .replace(/\]\([^)]*\)/g, '')
        .toLowerCase()
        .replace(/[^\p{L}\p{M}\p{N}\s_-]/gu, '')
        .trim()
        .replace(/\s/g, '-');
      let name = slug;
      for (let n = 1; found.has(name); n++) name = `${slug}-${n}`;
      found.add(name);
    }
    anchors.set(page, found);
  }
  return found;
};

describe('the documents', () => {
  it('have no broken links or missing pictures', () => {
    const broken = pages.flatMap((page) =>
      links(page)
        .filter(
          ({ file, heading }) =>
            !existsSync(file) || (heading && file.endsWith('.md') && !headings(file).has(heading)),
        )
        .map(({ to }) => `${page}: ${to}`),
    );
    expect(broken).toEqual([]);
  });
  it('can all be reached from the README', () => {
    const seen = new Set(['README.md']);
    for (const page of seen)
      for (const { file } of links(page)) if (file.endsWith('.md') && text.has(file)) seen.add(file);
    expect(pages.filter((p) => !seen.has(p))).toEqual([]);
    const index = new Set(links('docs/README.md').map((l) => l.file));
    const missing = pages.filter((p) => !/^(README|docs[/]README)[.]md$|^docs[/]models[/]/.test(p));
    expect(missing.filter((p) => !index.has(p))).toEqual([]);
  });
  it('show every 3D model, from several sides', () => {
    // "pnpm make-docs" makes what is missing.
    const models = (folder: string) =>
      readdirSync(`public/${folder}`)
        .filter((f) => f.endsWith('.lod0.glb'))
        .map((f) => f.replace('.lod0.glb', ''));
    const shown = new Set(pages.flatMap((p) => links(p).map((l) => l.file)));
    for (const folder of ['models', 'avatar', 'awards'])
      for (const id of models(folder))
        for (const end of ['', '-views']) {
          const picture = `docs/models/pictures/${folder === 'models' ? '' : `${folder}/`}${id}${end}.webp`;
          expect(shown.has(picture), picture).toBe(true);
        }
    const own = new Set(pages.map((p) => p.match(/^docs\/models\/[^/]+\/(.+)\.md$/)?.[1]));
    expect(models('models').filter((id) => !own.has(id))).toEqual([]);
  });
  // "pnpm test:later" opens more Creatures than Players see.
  it.skipIf(process.env['SHOW_UNCHECKED'])('give the numbers of the game in the README', () => {
    const readme = text.get('README.md')!;
    expect(readme).toContain(`${SITES.length} places to dive`);
    expect(readme).toContain(`${CREATURES.length} animals to find`);
    expect(readme).toContain(`${ACTIVITIES.length} activities`);
    expect(readme).toContain(`${MISSIONS.length} Missions`);
  });
});

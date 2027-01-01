// Everything that the person who checks the Facts has to read, in one file that can be sent to them.
//   pnpm facts                         the Creatures that Players see
//   pnpm facts --waiting              only the Creatures that are Supporting Life until somebody has checked them
//   pnpm facts --drafts                the pages in content/drafts, which have no narration or model yet
//   pnpm facts --sites reef,deep       only the ones at these Dive Sites, for somebody who has less time
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { showsCreature, showsSite, waiting } from './release-content.mjs';

const OUT = '.cache/facts-to-check.html';
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const folder = (d) => readdirSync(d).map((f) => read(`${d}/${f}`));
const esc = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const sites = folder('content/sites').filter(showsSite);
const siteOf = (id) => sites.find((s) => s.id === id);
const at = process.argv.indexOf('--sites');
const only = at > 0 ? (process.argv[at + 1] ?? '').split(',') : null;
const unknown = only?.filter((id) => !siteOf(id)) ?? [];
if (unknown.length) {
  console.error(
    `No Dive Site is called "${unknown.join('", "')}". They are: ${sites.map((s) => s.id).join(', ')}`,
  );
  process.exit(1);
}
const drafts = process.argv.includes('--drafts');
const held = process.argv.includes('--waiting') ? new Set(waiting()) : null;
const pages = !drafts
  ? folder('content/creatures')
  : existsSync('content/drafts')
    ? folder('content/drafts')
    : [];
const creatures = pages
  .filter((c) => siteOf(c.site) && (!only || only.includes(c.site)))
  .filter((c) => drafts || (held ? held.has(c.id) : showsCreature(c, siteOf(c.site))))
  .sort((a, b) => a.site.localeCompare(b.site) || a.name.localeCompare(b.name));

const sources = Object.assign({}, ...folder('content/sources'));
const cite = (id) =>
  sources[id]
    ? `<a href="${esc(sources[id].url)}">${esc(sources[id].title)}</a>, ${esc(sources[id].publisher)}`
    : '';
const row = (what, text, source) =>
  `<tr><th scope="row">${esc(what)}</th><td>${esc(text.full)}<br><small>Easier: ${esc(text.easy)}</small></td><td>${cite(source)}</td><td class="answer"></td></tr>`;
/** When an extinct animal lived, in the same words at both levels, because only the numbers need checking. */
const lived = (c) => {
  const text = `From about ${c.lived.ago[0]} to ${c.lived.ago[1]} million years ago.`;
  return { full: text, easy: text };
};
let lines = 0;
const sheet = creatures.map((c) => {
  const about = [
    ['Look', c.look],
    ...c.facts.map((f) => [f.interpretation ? 'Fact (an interpretation)' : 'Fact', f.text, f.source]),
    ['Size', c.size.text, c.size.source],
    ['Food', c.diet.text, c.diet.source],
    ['Range', c.range.text, c.range.source],
    [`Status: ${c.status.code}`, c.status.text, c.status.source],
    ...(c.night ? [['At night', c.night.text, c.night.source]] : []),
    ...(c.season ? [['Seasons', c.season.text, c.season.source]] : []),
    ...(c.lived ? [['Lived', lived(c), c.lived.source]] : []),
    ...c.quiz.map((q) => {
      const line = (l) =>
        `${q.ask[l]} Answers: ${q.options.map((o, i) => (i === q.answer ? `${o[l]} (right)` : o[l])).join('; ')}. ${q.why[l]}`;
      return ['Quiz', { full: line('full'), easy: line('easy') }, q.source];
    }),
  ];
  lines += about.length;
  return `<h2>${esc(c.name)} <small><i>${esc(c.species)}</i>, ${esc(siteOf(c.site).name)}</small></h2>
<table><thead><tr><th scope="col">What</th><th scope="col">What children read or hear</th><th scope="col">Source</th><th scope="col">True, wrong or misleading?</th></tr></thead><tbody>${about.map((x) => row(...x)).join('')}</tbody></table>`;
});
mkdirSync('.cache', { recursive: true });
writeFileSync(
  OUT,
  `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Facts to check</title><style>
body { font: 1rem/1.5 system-ui, sans-serif; max-width: 70rem; margin: 0 auto; padding: 1rem; color: #111; background: #fff; }
table { width: 100%; border-collapse: collapse; } th, td { border: 1px solid #bbb; padding: .4rem .6rem; text-align: left; vertical-align: top; overflow-wrap: anywhere; } th[scope=row] { width: 7rem; } td:nth-child(3) { width: 14rem; } .answer { width: 10rem; } small { color: #444; } h2 { break-after: avoid; margin-top: 2.5rem; } tr { break-inside: avoid; }
</style></head><body><h1>Facts to check: ${creatures.length} animals</h1>
<p>Each line is something that a child aged 7 to 11 reads or hears, at two reading levels. For each one, please say whether it is <b>true</b>, <b>wrong</b>, or <b>true but misleading</b> for a child, and what would be better.</p>
${sheet.join('\n')}</body></html>`,
);
console.log(`${creatures.length} animals and ${lines} lines to check, in ${process.cwd()}/${OUT}`);

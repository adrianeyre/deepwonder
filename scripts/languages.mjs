// Turns the reviewable translations in tools/languages/<code>.json into content/languages/<code>.json,
// which the game loads. Safe to run again whenever the English changes.
//
//   node scripts/languages.mjs          write the packs and report what is untranslated
//   node scripts/languages.mjs --check  write nothing; exit 1 if a pack is incomplete or out of date
//
// A translation whose English no longer exists is left out of the pack and reported. It stays in the source
// file, so that a small change to the English does not throw away somebody's wording.
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { textKey } from '../src/content/key.ts';

const root = new URL('../', import.meta.url);
const read = (path) => JSON.parse(readFileSync(new URL(path, root), 'utf8'));
const check = process.argv.includes('--check');

const english = new Set(Object.values(read('content/ui.json')));
const collect = (node) => {
  if (!node || typeof node !== 'object') return;
  if (typeof node.easy === 'string' && typeof node.full === 'string') {
    english.add(node.easy);
    english.add(node.full);
  } else Object.values(node).forEach(collect);
};
collect(read('content/captain.json'));

// Facts, Missions and activities are not in the packs yet. They are counted, so that nobody offers a language
// in which a child would meet English on every page.
const rest = new Set();
const words = (node) => {
  if (!node || typeof node !== 'object') return;
  if (typeof node.easy === 'string' && typeof node.full === 'string') {
    for (const s of [node.easy, node.full]) if (!english.has(s)) rest.add(s);
  } else Object.values(node).forEach(words);
};
for (const folder of ['creatures', 'sites', 'missions', 'activities', 'activity-lists'])
  for (const f of readdirSync(new URL(`content/${folder}/`, root)))
    if (f.endsWith('.json')) words(read(`content/${folder}/${f}`));
for (const f of ['words', 'sounds']) words(read(`content/${f}.json`));

const placeholders = (s) => (s.match(/\{\w+\}/g) ?? []).sort().join(' ');
const list = (title, items) => {
  if (items.length) console.log(`  ${title}:\n${items.map((s) => `    ${JSON.stringify(s)}`).join('\n')}`);
};

let problems = 0;
mkdirSync(new URL('content/languages/', root), { recursive: true });
for (const file of readdirSync(new URL('tools/languages/', root)).sort()) {
  if (!file.endsWith('.json')) continue;
  const { checked, strings } = read(`tools/languages/${file}`);
  const pack = {};
  const missing = [];
  const broken = [];
  for (const en of english) {
    const text = strings[en];
    if (typeof text !== 'string' || !text.trim()) missing.push(en);
    else if (placeholders(text) !== placeholders(en)) broken.push(en);
    else pack[textKey(en)] = text;
  }
  // A finished language carries everything. A draft carries only what is reviewed first.
  const untold = [...rest].filter((en) => !strings[en]?.trim());
  for (const en of rest) if (strings[en]?.trim()) pack[textKey(en)] = strings[en];
  const stale = Object.keys(strings).filter((en) => !english.has(en) && !rest.has(en));

  const target = new URL(`content/languages/${file}`, root);
  const json = `${JSON.stringify(pack, null, 2)}\n`;
  const outOfDate = !existsSync(target) || readFileSync(target, 'utf8') !== json;
  if (!check) writeFileSync(target, json);

  console.log(
    `${file}: ${english.size - missing.length - broken.length} of ${english.size} strings${checked === true ? '' : ' (draft, not checked by a fluent speaker)'}`,
  );
  console.log(`  ${rest.size - untold.length} of ${rest.size} pieces of learning content`);
  list('Untranslated, shown in English', missing);
  list('Left out, because the placeholders do not match', broken);
  list('Left out, because the English no longer exists', stale);
  if (check && outOfDate) console.log('  Out of date. Run: node scripts/languages.mjs');
  if (checked === true && (missing.length || untold.length)) {
    console.log('  Marked as checked, but not everything is translated. It cannot be offered yet.');
    problems++;
  }
  if (broken.length || (check && (missing.length || outOfDate))) problems++;
}
if (problems) process.exitCode = 1;

// Takes a page of content/drafts into the game, once the animal has a model.
//   pnpm promote greenland-shark
// The page moves to content/creatures. The animal stays Supporting Life until a person has checked the page and
// content/reviews.json says so, so nothing unchecked is shown.
import { existsSync, readFileSync, readdirSync, renameSync, writeFileSync } from 'node:fs';

const ids = process.argv.slice(2);
const read = (f) => JSON.parse(readFileSync(f, 'utf8'));
const stop = (why) => {
  console.error(why);
  process.exit(1);
};
if (!ids.length) stop('Say which pages to take in, for example: pnpm promote greenland-shark');
const files = readdirSync('content/life').map((f) => `content/life/${f}`);
// Everything is looked at first, so that a mistake in one name changes nothing.
const found = ids.map((id) => {
  if (!existsSync(`content/drafts/${id}.json`)) stop(`There is no page content/drafts/${id}.json`);
  if (!existsSync(`public/models/${id}.lod0.glb`)) stop(`${id} has no model yet`);
  const file = files.find((f) => read(f).some((l) => l.id === id && l.kind === 'animal'));
  if (!file) stop(`${id} is not an animal in content/life`);
  return { id, file };
});
const write = (f, what) => writeFileSync(f, `${JSON.stringify(what, null, 2)}\n`);
for (const { id, file } of found) {
  renameSync(`content/drafts/${id}.json`, `content/creatures/${id}.json`);
  const page = read(`content/creatures/${id}.json`);
  // It behaves in the same way before and after the check.
  const why = page.night ?? page.season;
  const old = read(file).find((l) => l.id === id);
  const when = why && !old.when ? { when: { note: why.text.full, source: why.source } } : {};
  write(
    file,
    read(file).map((l) => (l.id === id ? { ...l, ...when, behaviour: page.behaviour } : l)),
  );
  // The Captain has something to say about every Creature.
  const captain = read('content/activities/F80.json');
  const ask = `${page.name}: what is special about it?`;
  captain.all.push({
    id: `about-${id}`,
    creature: id,
    ask: { easy: ask, full: ask },
    text: page.facts[0].text,
    fact: true,
    source: page.facts[0].source,
  });
  write('content/activities/F80.json', captain);
}
console.log(`${ids.length} taken in. Then:
  npx prettier --write content/life content/creatures content/activities
  pnpm thumbs ${ids.join(' ')}     the Logbook picture
  pnpm narrate                     the narration, which a person has to listen to
  pnpm facts --waiting             the sheet for the person who checks the Facts`);

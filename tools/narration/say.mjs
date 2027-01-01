// Prints how the voice will say a name, in the International Phonetic Alphabet, without recording anything.
//   pnpm --dir tools/narration say "Galápagos penguin"
//   pnpm --dir tools/narration say                       every Creature, Dive Site and word in the glossary
import { readFileSync, readdirSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '../..');
// The same library, at the same version, that the voice itself uses.
const voice = createRequire(realpathSync(join(here, 'node_modules/kokoro-js/package.json')));
const { phonemize } = await import(pathToFileURL(voice.resolve('phonemizer').replace(/\.cjs$/, '.js')).href);
const read = (f) => JSON.parse(readFileSync(join(root, f), 'utf8'));
const hints = Object.entries(read('content/pronunciation.json'));
const asked = process.argv.slice(2).filter((a) => a !== '--');
const names = asked.length
  ? asked
  : [
      ...readdirSync(join(root, 'content/creatures')).map((f) => read(`content/creatures/${f}`).name),
      ...readdirSync(join(root, 'content/sites')).flatMap((f) => {
        const s = read(`content/sites/${f}`);
        return [s.name, s.place];
      }),
      ...read('content/words.json').map((w) => w.word),
    ];
for (const n of names) {
  const spoken = hints.reduce((s, [from, to]) => s.replaceAll(from, to), n);
  // Every British voice of Kokoro starts from these sounds.
  console.log(`${n}: ${(await phonemize(spoken, 'en')).join(' ')}`);
}
process.exit(0);

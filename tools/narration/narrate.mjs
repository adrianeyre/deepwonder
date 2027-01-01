// Makes the narration. "pnpm narrate" speaks only the lines that are new or changed, then packs them by Dive Site.
//
//   pnpm narrate                          English
//   pnpm narrate --language fr            the French translations, once a fluent speaker has checked them
//   pnpm narrate --language fr --draft    the same before the check, into .cache, for the checker to listen to
import { fork } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '../..');
const { createServer } = await import(join(root, 'node_modules/vite/dist/node/index.js'));
const flag = process.argv.indexOf('--language');
const LANG = flag > 0 ? process.argv[flag + 1] : 'en';
const draft = process.argv.includes('--draft');
const VOICE = process.env.VOICE ?? (LANG === 'en' ? 'bm_fable' : `piper-${LANG}`);
const workers = Number(process.env.WORKERS ?? 4);
// How many kbit/s the recordings have, and how many the ones in the game were made with. Change only "kbps", after the
// owner has listened to both with compare-quality.mjs. Everything is then recorded again.
const QUALITY = join(root, 'tools/narration/quality.json');
const quality = JSON.parse(readFileSync(QUALITY, 'utf8'));
const cache = join(root, '.cache/narration', quality.kbps === 40 ? VOICE : `${VOICE}-${quality.kbps}`);
const out = draft ? join(root, '.cache/drafts', LANG) : join(root, 'public/audio', LANG);
const translations =
  LANG === 'en' ? null : JSON.parse(readFileSync(join(root, `tools/languages/${LANG}.json`), 'utf8'));
// Nothing that no fluent speaker has read goes into the game, in words or in sound.
if (translations && !draft && translations.checked !== true) {
  console.error(
    `No fluent speaker has checked ${LANG} yet. Use --draft to make a copy for them to listen to.`,
  );
  process.exit(1);
}
mkdirSync(cache, { recursive: true });
mkdirSync(out, { recursive: true });

const vite = await createServer({
  root,
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'error',
  optimizeDeps: { noDiscovery: true },
});
const { asSpoken, spokenPacks } = await vite.ssrLoadModule('/src/content/spoken.ts');
const { textKey } = await vite.ssrLoadModule('/src/content/key.ts');
await vite.close();
const read = (f) => JSON.parse(readFileSync(join(root, f), 'utf8'));
const list = (d) =>
  existsSync(join(root, d)) ? readdirSync(join(root, d)).filter((f) => f.endsWith('.json')) : [];
const packs = spokenPacks({
  creatures: list('content/creatures').map((f) => read(`content/creatures/${f}`)),
  sites: list('content/sites').map((f) => read(`content/sites/${f}`)),
  missions: list('content/missions').flatMap((f) => read(`content/missions/${f}`)),
  captain: read('content/captain.json'),
  describe: read('content/describe.json'),
  activities: Object.fromEntries(
    list('content/activities').map((f) => [basename(f, '.json'), read(`content/activities/${f}`)]),
  ),
  lists: list('content/activity-lists').map((f) => read(`content/activity-lists/${f}`)),
  words: existsSync(join(root, 'content/words.json')) ? read('content/words.json') : [],
  ui: read('content/ui.json'),
  sounds: existsSync(join(root, 'content/sounds.json')) ? read('content/sounds.json') : [],
});

// Lines already in a pack do not need to be made again, unless another voice spoke them.
// The credit says which voice is in the packs. It is changed below, only once new packs are written.
const credits = read('content/assets.json');
const credit = LANG === 'en' && !draft ? credits.find((a) => a.file === 'audio/en') : undefined;
const sameVoice =
  (!credit || credit.title.endsWith(`voice ${VOICE}`)) && (!credit || quality.recorded === quality.kbps);
for (const f of sameVoice && existsSync(out) ? readdirSync(out).filter((x) => x.endsWith('.json')) : []) {
  const index = JSON.parse(readFileSync(join(out, f), 'utf8'));
  const data = readFileSync(join(out, f.replace('.json', '.mp3s')));
  for (const [key, [at, size]] of Object.entries(index)) {
    const file = join(cache, `${key}.mp3`);
    if (!existsSync(file)) writeFileSync(file, data.subarray(at, at + size));
  }
}
// These hints are for English only.
const hints = translations ? {} : read('content/pronunciation.json');
const spoken = (s) => asSpoken(s, hints);
const jobs = new Map();
// A recording is always named after the English words, whatever language it speaks. The game finds it by that name.
const words = (l) => (translations ? translations.strings[l] : l);
for (const lines of Object.values(packs)) for (const l of lines) if (words(l)) jobs.set(textKey(l), words(l));
if (translations) {
  const all = new Set(Object.values(packs).flat());
  console.log(`${LANG}: ${[...all].filter(words).length} of ${all.size} spoken lines have a translation`);
}
// A recording is named after its words, not after the hints, so a line whose hints changed is spoken again.
const RECORDED = 'tools/narration/recorded-with.json';
if (!translations) {
  const before = read(RECORDED);
  for (const [key, l] of jobs)
    if (asSpoken(l, before) !== spoken(l)) rmSync(join(cache, `${key}.mp3`), { force: true });
}
const todo = [...jobs].filter(([k]) => !existsSync(join(cache, `${k}.mp3`)));
console.log(`${jobs.size} lines, ${todo.length} to speak with ${VOICE}`);

let done = 0;
const started = Date.now();
const failed = [];
if (todo.length)
  await Promise.all(
    Array.from(
      { length: Math.min(workers, todo.length) },
      () =>
        new Promise((resolve) => {
          const w = fork(join(dirname(fileURLToPath(import.meta.url)), 'speak.mjs'), [
            cache,
            String(process.env.THREADS ?? 3),
            LANG,
            String(quality.kbps),
          ]);
          const next = () => {
            const job = todo.pop();
            if (!job) return (w.kill(), resolve());
            w.send({ key: job[0], text: spoken(job[1]), voice: VOICE });
          };
          w.on('message', (m) => {
            if (!m.ready) {
              if (m.ok) done++;
              else failed.push(m);
              if (done % 200 === 0)
                console.log(
                  `${done} spoken, ${todo.length} left, ${Math.round((Date.now() - started) / 1000)} s`,
                );
            }
            next();
          });
          w.on('exit', resolve);
        }),
    ),
  );
if (failed.length) console.log(`${failed.length} lines could not be spoken`, failed.slice(0, 3));
if (failed.length && !sameVoice) {
  console.error(
    'Nothing was packed, so that the game never mixes two voices or two qualities. Run this again.',
  );
  process.exit(1);
}
if (process.argv.includes('--no-pack')) process.exit(failed.length ? 1 : 0);

for (const f of readdirSync(out)) rmSync(join(out, f));
// Only once nothing is left to say. After a failure, the next run speaks the changed lines again.
if (!translations && !failed.length)
  writeFileSync(join(root, RECORDED), JSON.stringify(hints, null, 2) + '\n');
let total = 0;
for (const [pack, lines] of Object.entries(packs)) {
  const index = {};
  const parts = [];
  let at = 0;
  for (const l of lines) {
    const key = textKey(l);
    const file = join(cache, `${key}.mp3`);
    if (!existsSync(file) || index[key]) continue;
    const data = readFileSync(file);
    // 32 kbit/s is 4,000 bytes for each second.
    index[key] = [at, data.length, Math.round(data.length / (quality.kbps * 12.5)) / 10];
    parts.push(data);
    at += data.length;
  }
  if (!at) continue;
  writeFileSync(join(out, `${pack}.mp3s`), Buffer.concat(parts));
  writeFileSync(join(out, `${pack}.json`), JSON.stringify(index));
  total += at;
}
if (!sameVoice) {
  writeFileSync(QUALITY, `{ "kbps": ${quality.kbps}, "recorded": ${quality.kbps} }\n`);
  credit.title = `Kokoro-82M, voice ${VOICE}`;
  writeFileSync(join(root, 'content/assets.json'), JSON.stringify(credits, null, 2) + '\n');
}
console.log(`Packed ${Object.keys(packs).length} packs, ${(total / 1e6).toFixed(1)} MB`);
process.exit(failed.length ? 1 : 0);

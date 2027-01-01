// Speaks the same lines once, and saves each at 40, 32 and 24 kbit/s, so that a person can compare them:
//   node tools/narration/compare-quality.mjs
// It writes .cache/narration-quality. "pnpm review" then plays them, and keeps the answers.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { KokoroTTS } from 'kokoro-js';
import { toMp3 } from './mp3.mjs';

const QUALITIES = [40, 32, 24];
const OUT = '.cache/narration-quality';
/** Both reading levels, easy and hard words, names of animals, numbers, and sounds that suffer first: s, sh, f and th. */
const LINES = [
  ['Easy words', 'It is a big white bird. It dives into the sea to catch fish.'],
  ['Easy words with s and sh', 'She sees six small silver fish swish past the seaweed.'],
  ['Harder words', 'Gannets have air sacs under the skin of the face and chest, which cushion the splash.'],
  ['Hard words', 'Bioluminescence is light that an animal makes with chemicals in its own body.'],
  ['Names of animals', 'Piraíba, hoatzin, toxochelys, sarcastic fringehead and turquoise-browed motmot.'],
  ['Scientific words', 'Its skeleton is made of cartilage, and its skin is covered in dermal denticles.'],
  ['Numbers', 'It can dive to 1,500 metres, and hold its breath for more than 70 minutes.'],
  ['Safety', 'Stop. Look at your air. Tell your buddy, and go up slowly together.'],
  ['A question', 'How does a flyingfish stay above the waves for so long?'],
];
const hints = JSON.parse(readFileSync('content/pronunciation.json', 'utf8'));
const spoken = (l) =>
  Object.entries(hints)
    .reduce((a, [from, to]) => a.replaceAll(from, to), l)
    .replace(/(\d),(\d{3})/g, '$1$2');
mkdirSync(OUT, { recursive: true });
const tts = await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX', {
  dtype: 'fp32',
  device: 'cpu',
});
const size = Object.fromEntries(QUALITIES.map((k) => [k, 0]));
const index = [];
for (const [i, [about, text]] of LINES.entries()) {
  const { audio, sampling_rate: rate } = await tts.generate(spoken(text), { voice: 'bm_fable', speed: 0.94 });
  for (const kbps of QUALITIES) {
    const mp3 = toMp3(audio, rate, kbps);
    size[kbps] += mp3.length;
    writeFileSync(`${OUT}/${i}-${kbps}.mp3`, mp3);
  }
  index.push({ id: String(i), about, text });
}
writeFileSync(`${OUT}/index.json`, JSON.stringify(index, null, 2));
const smaller = (k) => `${k} kbit/s is ${Math.round((1 - size[k] / size[40]) * 100)}% smaller than 40`;
console.log(`${LINES.length} lines in ${OUT}. ${smaller(32)}, and ${smaller(24)}.`);

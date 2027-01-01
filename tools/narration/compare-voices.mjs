// Speaks one script with several open British male voices, so that a person can compare them:
//   node tools/narration/compare-voices.mjs
// It writes .cache/voice-comparison/*.mp3 and prints what a speech recogniser heard, as a rough check of clarity.
import { spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { KokoroTTS } from 'kokoro-js';
import { near, piper } from './piper.mjs';

const { pipeline } = near('@huggingface/transformers');

const SCRIPT = [
  'Welcome aboard. It is good to see you. Where shall we explore?',
  'You are 25 metres down, and you have half of your air left. We will rise gently together.',
  'The dumbo octopus, Grimpoteuthis, flaps its fins to swim, 4,000 metres below the surface.',
  'Elasmosaurs and mosasaurs were marine reptiles, not dinosaurs.',
  'Look closely. A remipede has no eyes, and a nudibranch has two feathery feelers.',
];
const out = '.cache/voice-comparison';
mkdirSync(out, { recursive: true });
const kokoro = await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX', {
  dtype: 'fp32',
  device: 'cpu',
});
const speakKokoro = (voice) => async (t) => {
  const r = await kokoro.generate(t.replace(/(\d),(\d)/g, '$1$2'), { voice, speed: 0.94 });
  return { audio: r.audio, rate: r.sampling_rate };
};
const vctk = { path: 'en/en_GB/vctk/medium/en_GB-vctk-medium', phonemes: 'en-gb' };
const VOICES = {
  'kokoro-bm-fable': speakKokoro('bm_fable'),
  'kokoro-bm-george': speakKokoro('bm_george'),
  'kokoro-bm-lewis': speakKokoro('bm_lewis'),
  'kokoro-bm-daniel': speakKokoro('bm_daniel'),
  // Speaker numbers come from speaker_id_map in the voice's settings: p226 is 95 and p258 is 57.
  'piper-vctk-p226': await piper({ ...vctk, speaker: 95 }),
  'piper-vctk-p258': await piper({ ...vctk, speaker: 57 }),
};
const ffmpeg = (args, input) => {
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', ...args], { input, maxBuffer: 1e9 });
  if (r.status !== 0) throw new Error(String(r.stderr));
  return r.stdout;
};
const listen = await pipeline('automatic-speech-recognition', 'onnx-community/whisper-base.en', {
  dtype: 'fp32',
});
const plain = (s) =>
  s
    .toLowerCase()
    .replace(/(\d),(\d)/g, '$1$2')
    .replace(/[^a-z0-9 ]/g, '')
    .split(/\s+/)
    .filter(Boolean);
/** Words that were added, lost or changed, as a share of the words in the script. */
function errors(a, b) {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 0; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++)
    for (let j = 1; j <= b.length; j++)
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[a.length][b.length];
}
for (const [name, speak] of Object.entries(VOICES)) {
  const parts = [];
  let wrong = 0;
  let words = 0;
  let seconds = 0;
  const started = Date.now();
  const said = [];
  for (const line of SCRIPT) said.push(await speak(line));
  const took = (Date.now() - started) / 1000;
  console.log(`\n${name}`);
  for (const [i, { audio, rate }] of said.entries()) {
    const pcm = Buffer.from(audio.buffer, audio.byteOffset, audio.byteLength);
    seconds += audio.length / rate;
    const raw = ffmpeg(
      ['-f', 'f32le', '-ar', String(rate), '-ac', '1', '-i', '-', '-f', 'f32le', '-ar', '16000', '-'],
      pcm,
    );
    const { text } = await listen(
      new Float32Array(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length)),
    );
    const a = plain(SCRIPT[i]);
    wrong += errors(a, plain(text));
    words += a.length;
    console.log(`  ${text.trim()}`);
    parts.push(
      ffmpeg(
        [
          '-f',
          'f32le',
          '-ar',
          String(rate),
          '-ac',
          '1',
          '-i',
          '-',
          '-af',
          'apad=pad_dur=0.6,aresample=24000',
          '-f',
          'f32le',
          '-',
        ],
        pcm,
      ),
    );
  }
  ffmpeg(
    [
      '-f',
      'f32le',
      '-ar',
      '24000',
      '-ac',
      '1',
      '-i',
      '-',
      '-af',
      'loudnorm=I=-18:TP=-2,aresample=24000',
      '-c:a',
      'libmp3lame',
      '-b:a',
      '48k',
      `${out}/${name}.mp3`,
    ],
    Buffer.concat(parts),
  );
  console.log(
    `  ${seconds.toFixed(1)} s of speech in ${took.toFixed(1)} s. ${wrong} of ${words} words were not recognised as written.`,
  );
}

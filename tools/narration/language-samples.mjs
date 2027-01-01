// Speaks the same few lines in each draft language, so that a fluent speaker can judge the voice before any
// other work is done:  node tools/narration/language-samples.mjs
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync } from 'node:fs';
import { VOICES, piper } from './piper.mjs';

const captain = JSON.parse(readFileSync('content/captain.json', 'utf8'));
const LINES = [
  captain.greetings[0],
  captain.lines.coralIsAlive,
  captain.air.half,
  captain.lines.safetyStop,
  captain.lines.wayOut,
].map((x) => x.full);
const out = 'docs/research/voices';
mkdirSync(out, { recursive: true });
for (const [code, voice] of Object.entries(VOICES)) {
  const { strings } = JSON.parse(readFileSync(`tools/languages/${code}.json`, 'utf8'));
  const speak = await piper(voice);
  const parts = [];
  let hz = 0;
  for (const line of LINES) {
    const { audio, rate } = await speak(strings[line]);
    hz = rate;
    parts.push(Buffer.from(audio.buffer, audio.byteOffset, audio.byteLength), Buffer.alloc(rate * 4 * 0.6));
  }
  const r = spawnSync(
    'ffmpeg',
    `-v error -y -f f32le -ar ${hz} -ac 1 -i - -af loudnorm=I=-18:TP=-2,aresample=24000 -c:a libmp3lame -b:a 48k ${out}/draft-${code}.mp3`.split(
      ' ',
    ),
    { input: Buffer.concat(parts.map((p) => p.subarray(0, p.length - (p.length % 4)))) },
  );
  if (r.status !== 0) throw new Error(String(r.stderr));
  console.log(`${code}: ${out}/draft-${code}.mp3`);
}

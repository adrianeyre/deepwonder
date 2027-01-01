// Speaks with an open Piper voice. The models are downloaded once, into .cache/voices.
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

// Both packages come with kokoro-js.
export const near = createRequire(createRequire(import.meta.url).resolve('kokoro-js'));
const ort = createRequire(near.resolve('@huggingface/transformers'))('onnxruntime-node');
const { phonemize } = await import(near.resolve('phonemizer'));
const cache = join(fileURLToPath(new URL('../../.cache/voices', import.meta.url)));

/**
 * The working voice for each language that has draft translations. docs/research/voices.md compares them.
 * A fluent speaker still has to approve each one.
 */
export const VOICES = {
  cy: { path: 'cy/cy_GB/bu_tts/medium/cy_GB-bu_tts-medium', phonemes: 'cy', speaker: 1 },
  fr: { path: 'fr/fr_FR/siwis/medium/fr_FR-siwis-medium', phonemes: 'fr-fr' },
  es: { path: 'es/es_ES/davefx/medium/es_ES-davefx-medium', phonemes: 'es' },
};

/** Sounds of speech. The package knows only English. The espeak-ng program, which it is made from, knows the rest. */
async function sounds(words, voice) {
  if (voice.startsWith('en')) return (await phonemize(words, voice)).join(' ');
  const r = spawnSync('espeak-ng', ['-q', '--ipa', '-v', voice, '--', words], { encoding: 'utf8' });
  if (r.status !== 0) throw new Error(r.error ? 'Install espeak-ng to speak this language.' : r.stderr);
  // Words from another language are marked, for example "(en)". Those marks are not sounds.
  return r.stdout
    .replace(/\([a-z-]+\)/g, '')
    .trim()
    .replace(/\s+/g, ' ');
}
const get = async (url, file) => {
  mkdirSync(cache, { recursive: true });
  const path = join(cache, file);
  if (!existsSync(path)) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${r.status} ${url}`);
    // Written under another name first, so that a broken download is never taken for a whole one.
    const part = `${path}.${process.pid}.part`;
    writeFileSync(part, Buffer.from(await r.arrayBuffer()));
    renameSync(part, path);
  }
  return path;
};
export async function piper({ path, phonemes, speaker = 0 }) {
  const name = path.split('/').at(-1);
  const base = `https://huggingface.co/rhasspy/piper-voices/resolve/main/${path}`;
  const model = await ort.InferenceSession.create(await get(`${base}.onnx`, `${name}.onnx`));
  const config = JSON.parse(readFileSync(await get(`${base}.onnx.json`, `${name}.onnx.json`), 'utf8'));
  const { noise_scale, length_scale, noise_w } = config.inference;
  const map = config.phoneme_id_map;
  return async (text) => {
    const said = [];
    // The phonemizer drops punctuation, so each part is done alone and the marks are put back.
    for (const part of text.replace(/(\d),(\d)/g, '$1$2').match(/[^,.?!:;]+[,.?!:;]*/g) ?? []) {
      const words = part.replace(/[,.?!:;¿¡«»"]+/g, '').trim();
      if (words) said.push((await sounds(words, phonemes)) + (part.match(/[,.?!:;]/)?.[0] ?? ''));
    }
    const ids = [...map['^'], ...map._];
    for (const c of said.join(' ').normalize('NFD')) if (map[c]) ids.push(...map[c], ...map._);
    ids.push(...map.$);
    const r = await model.run({
      input: new ort.Tensor('int64', BigInt64Array.from(ids, BigInt), [1, ids.length]),
      input_lengths: new ort.Tensor('int64', BigInt64Array.from([BigInt(ids.length)]), [1]),
      scales: new ort.Tensor('float32', Float32Array.from([noise_scale, length_scale, noise_w]), [3]),
      ...(config.num_speakers > 1
        ? { sid: new ort.Tensor('int64', BigInt64Array.from([BigInt(speaker)]), [1]) }
        : {}),
    });
    return { audio: r.output.data, rate: config.audio.sample_rate };
  };
}

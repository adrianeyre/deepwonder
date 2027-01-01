// One worker: reads { key, text, voice } lines and writes one MP3 for each.
// English is spoken by Kokoro, which has no Welsh and little French, so other languages use Piper.
import { renameSync, writeFileSync } from 'node:fs';
import { toMp3 } from './mp3.mjs';

const [, , out, threads, language = 'en', kbps = '40'] = process.argv;
async function kokoro() {
  const { KokoroTTS } = await import('kokoro-js');
  const tts = await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX', {
    dtype: process.env.DTYPE ?? 'fp32',
    device: 'cpu',
    session_options: { intraOpNumThreads: Number(threads ?? 2) },
  });
  return async (text, voice) => {
    const { audio, sampling_rate: rate } = await tts.generate(text, { voice, speed: 0.94 });
    return { audio, rate };
  };
}
async function other() {
  const { VOICES, piper } = await import('./piper.mjs');
  return piper(VOICES[language]);
}
const say = await (language === 'en' ? kokoro() : other());
process.on('message', async ({ key, text, voice }) => {
  try {
    const { audio, rate } = await say(text, voice);
    const tmp = `${out}/${key}.part`;
    writeFileSync(tmp, toMp3(audio, rate, Number(kbps)));
    renameSync(tmp, `${out}/${key}.mp3`);
    process.send({ key, ok: true });
  } catch (e) {
    process.send({ key, ok: false, error: String(e) });
  }
});
process.send({ ready: true });

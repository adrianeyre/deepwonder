// Turns spoken sound into the MP3 that the game plays. quality.json says how large the files are, in kbit/s.
import { spawnSync } from 'node:child_process';

const FILTER = 'silenceremove=start_periods=1:start_threshold=-50dB,loudnorm=I=-18:TP=-2,aresample=24000';
export function toMp3(audio, rate, kbps) {
  const args =
    `-v error -y -f f32le -ar ${rate} -ac 1 -i - -af ${FILTER} -c:a libmp3lame -b:a ${kbps}k -write_xing 0 -id3v2_version 0 -f mp3 -`.split(
      ' ',
    );
  const input = Buffer.from(audio.buffer, audio.byteOffset, audio.byteLength);
  const r = spawnSync('ffmpeg', args, { input, maxBuffer: 1e9 });
  if (r.status !== 0) throw new Error(String(r.stderr));
  return r.stdout;
}

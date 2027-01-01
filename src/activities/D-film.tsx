import { FONT } from './D-shared';

export const WIDTH = 1280;
export const HEIGHT = 720;
export interface Part {
  src: string;
  video: boolean;
  /** Photos fill the screen. Pictures of models keep their shape. */
  photo: boolean;
  seconds: number;
  caption: string;
}
export const PicTile = ({ video, src }: { video: boolean; src: string }) =>
  video ? (
    <video src={src} muted playsInline preload="metadata" style={{ width: 120, borderRadius: 8 }} />
  ) : (
    <img
      src={src}
      alt=""
      style={{ width: 120, height: 76, objectFit: 'contain', borderRadius: 8, background: '#d9eef4' }}
    />
  );
const TYPES = ['video/mp4;codecs=avc1', 'video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
export const canExport = () =>
  typeof MediaRecorder !== 'undefined' &&
  'captureStream' in HTMLCanvasElement.prototype &&
  TYPES.some((t) => MediaRecorder.isTypeSupported(t));

function lines(g: CanvasRenderingContext2D, text: string, max: number) {
  const out: string[] = [];
  let row = '';
  for (const word of text.split(/\s+/)) {
    const next = row ? `${row} ${word}` : word;
    if (row && g.measureText(next).width > max) {
      out.push(row);
      row = word;
    } else row = next;
  }
  if (row) out.push(row);
  return out.slice(0, 3);
}
function caption(g: CanvasRenderingContext2D, text: string) {
  if (!text.trim()) return;
  g.font = `700 40px ${FONT}`;
  const rows = lines(g, text, WIDTH - 220);
  const h = rows.length * 52 + 34;
  g.fillStyle = 'rgba(4,28,39,.82)';
  g.beginPath();
  g.roundRect(80, HEIGHT - h - 36, WIDTH - 160, h, 20);
  g.fill();
  g.fillStyle = '#fff';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  rows.forEach((r, i) => g.fillText(r, WIDTH / 2, HEIGHT - h - 36 + 43 + i * 52, WIDTH - 180));
}
function sea(g: CanvasRenderingContext2D) {
  const c = g.createLinearGradient(0, 0, 0, HEIGHT);
  c.addColorStop(0, '#2f93b4');
  c.addColorStop(1, '#063040');
  g.fillStyle = c;
  g.fillRect(0, 0, WIDTH, HEIGHT);
}
function card(g: CanvasRenderingContext2D, big: string, small: string) {
  sea(g);
  g.fillStyle = '#fff';
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.font = `800 76px Bricolage, ${FONT}`;
  const rows = lines(g, big, WIDTH - 200);
  rows.forEach((r, i) =>
    g.fillText(r, WIDTH / 2, HEIGHT / 2 - 30 + (i - (rows.length - 1) / 2) * 88, WIDTH - 160),
  );
  g.font = `400 34px ${FONT}`;
  g.fillText(small, WIDTH / 2, HEIGHT - 120);
}
const load = (p: Part) =>
  new Promise<HTMLVideoElement | HTMLImageElement | null>((resolve) => {
    if (!p.video) {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => resolve(null);
      i.src = p.src;
      return;
    }
    const v = document.createElement('video');
    v.muted = true;
    v.playsInline = true;
    v.preload = 'auto';
    v.onloadeddata = () => resolve(v);
    v.onerror = () => resolve(null);
    v.src = p.src;
  });
/** Plays the film on a canvas. When it is being saved, the canvas is recorded at the same time. */
export async function playFilm(
  canvas: HTMLCanvasElement,
  film: { title: string; by: string; parts: Part[] },
  file: boolean,
  signal: AbortSignal,
  progress: (part: number, done: number) => void,
): Promise<Blob | null> {
  const g = canvas.getContext('2d');
  if (!g) return null;
  const TITLE = 3;
  const total = TITLE + film.parts.reduce((n, p) => n + p.seconds, 0);
  let recorder: MediaRecorder | null = null;
  const chunks: Blob[] = [];
  card(g, film.title, film.by);
  if (file) {
    const type = TYPES.find((t) => MediaRecorder.isTypeSupported(t));
    recorder = new MediaRecorder(canvas.captureStream(30), { mimeType: type, videoBitsPerSecond: 6_000_000 });
    recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    recorder.start(1000);
  }
  let gone = 0;
  let told = -1;
  const show = (seconds: number, part: number, draw: (t: number) => void, over?: () => boolean) =>
    new Promise<void>((resolve) => {
      const start = performance.now();
      const step = () => {
        const s = (performance.now() - start) / 1000;
        if (signal.aborted || s >= seconds || over?.()) return resolve();
        draw(s);
        const tenth = Math.floor(((gone + s) / total) * 10);
        if (tenth !== told) {
          told = tenth;
          progress(part, tenth / 10);
        }
        requestAnimationFrame(step);
      };
      step();
    });
  await show(TITLE, 0, () => card(g, film.title, film.by));
  gone += TITLE;
  for (let i = 0; i < film.parts.length && !signal.aborted; i++) {
    const p = film.parts[i];
    const m = await load(p);
    progress(i, Math.min(1, gone / total));
    if (m) {
      const video = m instanceof HTMLVideoElement ? m : null;
      if (video) await video.play().catch(() => undefined);
      const mw = video ? video.videoWidth : (m as HTMLImageElement).naturalWidth;
      const mh = video ? video.videoHeight : (m as HTMLImageElement).naturalHeight;
      const k =
        (p.video || p.photo ? Math.max : Math.min)(WIDTH / mw, HEIGHT / mh) * (p.video || p.photo ? 1 : 0.86);
      await show(
        p.seconds + (video ? 0.4 : 0),
        i,
        () => {
          sea(g);
          g.drawImage(m, (WIDTH - mw * k) / 2, (HEIGHT - mh * k) / 2, mw * k, mh * k);
          caption(g, p.caption);
        },
        () => !!video?.ended,
      );
      video?.pause();
    }
    gone += p.seconds;
  }
  if (!recorder) return null;
  const done = new Promise<void>((resolve) => {
    recorder.onstop = () => resolve();
  });
  recorder.stop();
  await done;
  for (const t of recorder.stream.getTracks()) t.stop();
  return signal.aborted ? null : new Blob(chunks, { type: recorder.mimeType });
}

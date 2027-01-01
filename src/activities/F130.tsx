import { useState } from 'react';
import { Found, Guess, Readings, Reply, clamp, num, tag, words, type Words } from './a-shared';
import { Choice, Drawing, Fact, Pic, type ActivityProps, type Note, type Text } from './kit';
import { say } from '../content';

interface Eye {
  id: string;
  creature: string | null;
  name: Text;
  /** Light let in, compared with a person. */
  gain: number;
  blur: number;
  grey: number;
  size: number;
  note: Text;
  source: string;
}
interface Data extends Words {
  eyes: Eye[];
  win: Text;
  model: Note;
}
/** Light in the water, in powers of ten below sunlight. */
const DARK = [0, 3, 5, 6.5];
/** A person sees well down to about here, and nothing at all below the end. */
const seen = (e: Eye, dark: number) => clamp((6.2 - (dark - Math.log10(e.gain))) / 4.2, 0, 1);

/** One small scene, drawn as sharply as the eye allows. */
function view(g: CanvasRenderingContext2D, e: Eye, dark: number, t: number, W: number, H: number) {
  const b = seen(e, dark);
  const tone = (r: number, gr: number, bl: number) => {
    // Water lets blue through best, so dim light has no red left in it.
    const k = clamp(dark / 3, 0, 1);
    const [x, y, z] = [r * (1 - 0.75 * k), gr * (1 - 0.3 * k), bl];
    const m = 0.2 * x + 0.6 * y + 0.2 * z;
    const mix = e.grey || dark > 4 ? 1 : 0;
    return `rgb(${[x, y, z].map((v) => Math.round((mix ? m * (v === z ? 1.05 : 1) : v) * b ** 0.7)).join(' ')})`;
  };
  const f = g.createLinearGradient(0, 0, 0, H);
  f.addColorStop(0, tone(140, 215, 235));
  f.addColorStop(1, tone(20, 95, 125));
  g.fillStyle = f;
  g.fillRect(0, 0, W, H);
  if (e.size === 0) {
    // A patch that senses light has no picture at all, only more light or less.
    g.fillStyle = tone(120, 170, 180);
    g.fillRect(0, 0, W, H);
    return;
  }
  g.fillStyle = tone(110, 92, 74);
  g.beginPath();
  g.moveTo(0, H);
  g.lineTo(0, H * 0.62);
  g.quadraticCurveTo(W * 0.14, H * 0.42, W * 0.26, H * 0.66);
  g.quadraticCurveTo(W * 0.4, H * 0.92, W * 0.62, H * 0.86);
  g.lineTo(W, H * 0.8);
  g.lineTo(W, H);
  g.fill();
  g.fillStyle = tone(196, 74, 60);
  for (let i = 0; i < 4; i++) {
    g.beginPath();
    g.ellipse(W * (0.7 + i * 0.05), H * 0.8 - (i % 2) * 8, 5, 20, (i - 1.5) * 0.25, 0, 7);
    g.fill();
  }
  const x = W * 0.55 + Math.sin(t * 0.5) * 16;
  const y = H * 0.4 + Math.sin(t * 0.9) * 5;
  g.fillStyle = tone(250, 170, 60);
  g.beginPath();
  g.ellipse(x, y, 52, 25, 0, 0, 7);
  g.moveTo(x + 44, y);
  g.lineTo(x + 78, y - 22 + Math.sin(t * 4) * 4);
  g.lineTo(x + 78, y + 22 + Math.sin(t * 4) * 4);
  g.fill();
  g.fillStyle = tone(255, 246, 225);
  for (const s of [-18, 12]) g.fillRect(x + s, y - 21, 8, 42);
  g.beginPath();
  g.arc(x - 34, y - 6, 6, 0, 7);
  g.fill();
  g.fillStyle = tone(10, 20, 25);
  g.beginPath();
  g.arc(x - 35, y - 6, 3.4, 0, 7);
  g.fill();
}
/** A glow made by a living thing. It does not depend on light from above. */
function glow(g: CanvasRenderingContext2D, e: Eye, W: number, H: number) {
  const r = e.size === 0 ? 80 : 13 + e.blur;
  const f = g.createRadialGradient(W * 0.22, H * 0.28, 1, W * 0.22, H * 0.28, r);
  const a = clamp(0.5 + Math.log10(e.gain) * 0.2, 0, 1) * (e.size === 0 ? 0.35 : 1);
  f.addColorStop(0, `rgba(150,240,255,${a})`);
  f.addColorStop(1, 'rgba(90,200,255,0)');
  g.fillStyle = f;
  g.fillRect(0, 0, W, H);
}
const small = new Map<string, HTMLCanvasElement>();
function draw(g: CanvasRenderingContext2D, e: Eye, dark: number, t: number, W: number, H: number) {
  // A blurred eye is drawn on a tiny canvas and stretched, which works in every browser.
  const k = e.blur ? 1 / (1 + e.blur * 0.75) : 1;
  if (k === 1) view(g, e, dark, t, W, H);
  else {
    let c = small.get(e.id);
    if (!c) small.set(e.id, (c = document.createElement('canvas')));
    c.width = Math.max(6, Math.round(W * k));
    c.height = Math.max(4, Math.round(H * k));
    const q = c.getContext('2d')!;
    q.scale(c.width / W, c.height / H);
    view(q, e, dark, t, W, H);
    g.imageSmoothingEnabled = true;
    g.imageSmoothingQuality = 'high';
    g.drawImage(c, 0, 0, W, H);
  }
  glow(g, e, W, H);
}

function Look({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [level, setLevel] = useState(0);
  const [tried, setTried] = useState<number[]>([0]);
  const dark = DARK[level];
  const what = (e: Eye) =>
    e.size === 0
      ? w(seen(e, dark) > 0.05 ? 'glow' : 'none')
      : w(seen(e, dark) > 0.6 ? 'clear' : seen(e, dark) > 0.06 ? 'dim' : 'black');
  return (
    <>
      <Reply d={d} picked={picked} />
      <Choice
        label={w('light')}
        value={level}
        set={(n) => {
          setLevel(n);
          if (tried.includes(n)) return;
          setTried([...tried, n]);
          if (tried.length === 2) finish();
        }}
        options={DARK.map((_, i) => ({ value: i, label: w(`l${i}`) }))}
      />
      <div className="a-two">
        {d.eyes.map((e) => (
          <section key={e.id} aria-label={say(e.name)}>
            <h3>{say(e.name)}</h3>
            <Drawing
              label={w('pic', { name: say(e.name), what: what(e) })}
              width={440}
              height={250}
              draw={(g, t, W, H) => {
                draw(g, e, dark, t, W, H);
                tag(g, w('what'), W / 2, H - 18, { size: 14 });
              }}
            />
            <p aria-live="polite">{what(e)}</p>
            <Readings
              list={[
                [w('opens'), e.size ? w('mm', { n: e.size }) : w('na')],
                ...(e.id === 'squid' ? [[w('size'), w('x', { n: num(e.gain) })] as [string, string]] : []),
              ]}
            />
            {e.creature && <Pic id={e.creature} size={120} alt="" />}
            <Fact note={{ text: e.note, source: e.source, fact: true }} />
          </section>
        ))}
      </div>
      {tried.length >= 3 && <Found text={d.win} notes={d.facts} />}
      <Fact note={d.model} />
    </>
  );
}
export default function F130({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Look d={d} picked={n} finish={finish} />}</Guess>;
}

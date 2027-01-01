import { useRef, useState } from 'react';
import { creature } from '../content';
import {
  Found,
  Guess,
  Readings,
  Reply,
  clamp,
  creaturePic,
  mix,
  noise,
  num,
  sand,
  step,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Choice, Drawing, Fact, Slider, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  specks: { id: string; rate: number }[];
  floor: number;
  stops: { from: number; to: number; creature: string | null; x: number; note: Note }[];
  win: Text;
  model: Note;
}
/** Colour of the water by depth, down to no light at all. */
const water = (m: number) => {
  const k = Math.exp(-m / 260);
  return `rgb(${Math.round(3 + 90 * k)} ${Math.round(14 + 180 * k)} ${Math.round(24 + 192 * k)})`;
};
/** A speck of marine snow: a loose clump of threads and bits, or a dense pellet. */
function speck(g: CanvasRenderingContext2D, x: number, y: number, kind: string, t: number) {
  g.save();
  g.translate(x, y);
  g.rotate(Math.sin(t * 0.5) * 0.3);
  if (kind === 'pellet') {
    const f = g.createLinearGradient(0, -14, 0, 14);
    f.addColorStop(0, '#a98a58');
    f.addColorStop(1, '#5f4526');
    g.fillStyle = f;
    g.strokeStyle = '#e8d9b4';
    g.lineWidth = 2;
    g.beginPath();
    g.roundRect(-26, -14, 52, 28, 9);
    g.fill();
    g.stroke();
  } else {
    g.fillStyle = 'rgba(240,244,236,.28)';
    for (let i = 0; i < 12; i++) {
      g.beginPath();
      g.arc((noise(i) - 0.5) * 54, (noise(i + 20) - 0.5) * 44, 7 + noise(i + 9) * 11, 0, 7);
      g.fill();
    }
    g.strokeStyle = 'rgba(255,255,255,.75)';
    g.lineWidth = 1.4;
    for (let i = 0; i < 9; i++) {
      const a = noise(i + 60) * 6.3;
      g.beginPath();
      g.moveTo(Math.cos(a) * 6, Math.sin(a) * 6);
      g.quadraticCurveTo(Math.cos(a + 0.9) * 26, Math.sin(a + 0.9) * 22, Math.cos(a) * 38, Math.sin(a) * 32);
      g.stroke();
    }
    const bits = ['#c9d98a', '#e3c27c', '#fff', '#8fb3a4'];
    for (let i = 0; i < 16; i++) {
      g.fillStyle = bits[i % 4];
      g.beginPath();
      g.ellipse((noise(i + 80) - 0.5) * 50, (noise(i + 120) - 0.5) * 40, 2 + (i % 3), 1.8, i, 0, 7);
      g.fill();
    }
  }
  g.restore();
}

function Fall({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [kind, setKind] = useState(d.specks[0].id);
  const [m, setM] = useState(0);
  const [go, setGo] = useState(false);
  const [met, setMet] = useState<number[]>([0]);
  const sim = useRef({ t: 0, m: 0 });
  const rate = d.specks.find((s) => s.id === kind)!.rate;
  const at = d.stops.findIndex((s) => m >= s.from && m < s.to);
  const stop = d.stops[at];
  const days = (deep: number) => num(deep / rate, rate > 500 ? 1 : 0);
  const there = met.includes(d.stops.length - 1);
  const move = (v: number) => {
    sim.current.m = v;
    setM(v);
    const n = d.stops.findIndex((s) => v >= s.from && v < s.to);
    if (met.includes(n)) return;
    setMet([...met, n]);
    if (n === d.stops.length - 1) finish();
  };
  return (
    <>
      <Reply d={d} picked={picked} />
      <Choice
        label={w('which')}
        value={kind}
        set={(k) => {
          setKind(k);
          setGo(false);
          move(0);
        }}
        options={d.specks.map((s) => ({ value: s.id, label: w(s.id) }))}
      />
      <p>{w('rate', { n: num(rate) })}</p>
      <Drawing
        label={w('pic', { n: num(m), d: days(m) })}
        width={760}
        height={440}
        draw={(g, t, W, H) => {
          const s = sim.current;
          const dt = step(s, t);
          if (go) {
            // Both kinds take about 20 seconds here. The day counter shows the true time.
            s.m = Math.min(d.floor, s.m + dt * 175);
            const shown = Math.round(s.m / 10) * 10;
            if (shown !== m) {
              const keep = s.m;
              move(shown);
              s.m = keep;
            }
            if (s.m >= d.floor) setGo(false);
          }
          const f = g.createLinearGradient(0, 0, 0, H);
          f.addColorStop(0, water(Math.max(0, s.m - 60)));
          f.addColorStop(1, water(s.m + 90));
          g.fillStyle = f;
          g.fillRect(0, 0, W, H);
          // Other flakes, which slide upwards past the one that is followed.
          g.fillStyle = 'rgba(255,255,255,.55)';
          for (let i = 0; i < 80; i++) {
            const y = (((noise(i + 200) * H - s.m * (0.5 + noise(i) * 0.8)) % H) + H) % H;
            g.beginPath();
            g.arc(noise(i + 300) * W + Math.sin(t * 0.6 + i) * 5, y, 1 + noise(i + 5) * 2, 0, 7);
            g.fill();
          }
          if (s.m < 150) {
            const y = 40 - s.m * 1.6;
            g.fillStyle = '#e4f5f9';
            if (y > 0) g.fillRect(0, 0, W, y);
          }
          for (const q of d.stops) {
            if (!q.creature) continue;
            const end = q.to > d.floor;
            const near = end ? d.floor : (q.from + q.to) / 2;
            // Each animal comes into view as the speck passes its depth.
            const y = 230 + (near - s.m) * (q.to - q.from < 200 ? 2.6 : 1) + (end ? 95 : 0);
            if (y < -120 || y > H + 120) continue;
            const x = q.x * W + Math.sin(t * 0.4) * (end ? 4 : 18);
            const wide = q.creature === 'krill' ? 90 : q.creature === 'lanternfish' ? 130 : 210;
            if (s.m > 300 && !end) {
              const l = g.createRadialGradient(x, y, 10, x, y, 150);
              l.addColorStop(0, 'rgba(150,200,215,.42)');
              l.addColorStop(1, 'rgba(150,200,215,0)');
              g.fillStyle = l;
              g.fillRect(x - 150, y - 150, 300, 300);
            }
            if (end) {
              const l = g.createLinearGradient(0, y - 150, 0, y + 60);
              l.addColorStop(0, 'rgba(120,160,175,0)');
              l.addColorStop(1, 'rgba(120,160,175,.4)');
              g.fillStyle = l;
              g.fillRect(0, y - 150, W, 300);
              sand(g, W, H, y + 26);
            }
            creaturePic(g, q.creature, x, y, wide);
          }
          speck(g, W / 2, s.m >= d.floor ? 330 : 220 + Math.sin(t * 0.8) * 6, kind, t);
          tag(g, w('you'), W / 2, (s.m >= d.floor ? 330 : 220) - 52, { size: 15 });
          tag(g, w('m', { n: num(m) }), 20, 30, { size: 22, align: 'left' });
          tag(g, w('days', { n: days(m) }), W - 20, 30, { size: 22, align: 'right' });
          // A gauge down the side shows how far there is to go.
          g.fillStyle = 'rgba(251,246,234,.35)';
          g.fillRect(W - 26, 64, 8, H - 100);
          g.fillStyle = '#ffd672';
          g.beginPath();
          g.arc(W - 22, mix(64, H - 36, clamp(s.m / d.floor, 0, 1)), 9, 0, 7);
          g.fill();
        }}
      />
      <div className="row wrap">
        <Button kind="main" onClick={() => setGo(!go)} disabled={m >= d.floor}>
          {w(go ? 'stop' : 'sink')}
        </Button>
        <Button
          icon="again"
          onClick={() => {
            setGo(false);
            move(0);
          }}
        >
          {w('again')}
        </Button>
      </div>
      <Slider
        label={w('jump')}
        min={0}
        max={d.floor}
        step={50}
        value={m}
        set={(v) => {
          setGo(false);
          move(v);
        }}
        show={w('m', { n: num(m) })}
      />
      <Readings
        list={[
          [w('depth'), w('m', { n: num(m) })],
          [w('day'), w('days', { n: days(m) })],
          [
            w('seen'),
            d.stops
              .filter((s, i) => s.creature && met.includes(i))
              .map((s) => creature(s.creature!)?.name ?? '')
              .join(', '),
          ],
        ]}
      />
      <div aria-live="polite">{stop && <Fact note={stop.note} />}</div>
      {there && <Found text={d.win} notes={d.facts} />}
      <Fact note={d.model} />
    </>
  );
}
export default function F137({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Fall d={d} picked={n} finish={finish} />}</Guess>;
}

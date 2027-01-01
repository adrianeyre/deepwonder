import { useRef, useState } from 'react';
import {
  Found,
  Goals,
  Guess,
  Readings,
  Reply,
  clamp,
  num,
  sky,
  step,
  tag,
  words,
  type Words,
} from './a-shared';
import { Drawing, Fact, Slider, Toggle, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  goals: { id: string; text: Text }[];
  done: Text;
  win: Text;
  model: Note;
}
const G = 9.81;
/** The tank is 500 metres long. The seabed starts to rise at SLOPE, and the water ends at SHORE. */
const LONG = 500;
const SLOPE = 170;
const SHORE = 455;
const W0 = 760;
const LEVEL = 120;
const XK = W0 / LONG;
/** Heights are drawn 4 times larger than lengths. */
const YK = XK * 4;

/** Height and period of a sea that has built up fully under a steady wind (Pierson and Moskowitz). */
const seaOf = (u: number) => ({ h0: (0.21 * u * u) / G, w: (0.877 * G) / u });
/** Solves w^2 = g k tanh(k h) for k, the number of radians in a metre. */
function wave(w: number, h: number) {
  let k = (w * w) / G / Math.sqrt(Math.tanh(((w * w) / G) * h));
  for (let i = 0; i < 4; i++) {
    const th = Math.tanh(k * h);
    k -= (G * k * th - w * w) / (G * th + G * k * h * (1 - th * th));
  }
  return k;
}
/** Speed at which the energy of the waves travels. */
const energy = (w: number, k: number, h: number) =>
  ((w / k) * (1 + (2 * k * h) / Math.sinh(Math.min(2 * k * h, 300)))) / 2;
const depthAt = (x: number, deep: number) =>
  x < SLOPE ? deep : x < SHORE ? (deep * (SHORE - x)) / (SHORE - SLOPE) : 0;

interface Spot {
  h: number;
  k: number;
  phase: number;
  high: number;
  broken: boolean;
}
function tank(u: number, deep: number) {
  const { h0, w } = seaOf(u);
  const k0 = (w * w) / G;
  const cg0 = G / w / 2;
  const list: Spot[] = [];
  let phase = 0;
  let broken = false;
  let at = 0;
  let touch = -1;
  for (let x = 0; x <= SHORE; x += 2) {
    const h = Math.max(0.12, depthAt(x, deep));
    const k = wave(w, h);
    phase += k * 2;
    // Slower waves are packed closer together, so the same energy makes them taller.
    let high = h0 * Math.sqrt(cg0 / energy(w, k, h));
    const steep = high / ((2 * Math.PI) / k) > (1 / 7) * Math.tanh(k * h);
    if (!broken && (high > 0.78 * h || steep)) {
      broken = true;
      at = x;
    }
    if (broken) high = Math.min(high, 0.78 * h);
    if (touch < 0 && h < Math.PI / k0) touch = x;
    list.push({ h, k, phase, high, broken });
  }
  return { list, w, h0, long: (2 * Math.PI) / k0, at, breakDepth: depthAt(at, deep), touch };
}

function Tank({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [wind, setWind] = useState(8);
  const [deep, setDeep] = useState(40);
  const [dots, setDots] = useState(false);
  const [stop, setStop] = useState(false);
  const [done, setDone] = useState<string[]>([]);
  const clock = useRef({ t: 0, run: 0 });
  const s = tank(wind, deep);
  const reach = (...ids: string[]) => {
    const now = [...new Set([...done, ...ids])];
    if (now.length === done.length) return;
    setDone(now);
    if (done.length < 3 && now.length >= 3) finish();
  };
  return (
    <>
      <Reply d={d} picked={picked} />
      <Drawing
        label={w('pic', { h: num(s.h0, 1), b: num(s.breakDepth, 1) })}
        width={W0}
        height={430}
        draw={(g, t, W, H) => {
          const c = clock.current;
          const dt = step(c, t);
          if (!stop) c.run += dt * s.w * 1.5;
          sky(g, W, LEVEL + 40);
          // Wind, as streaks that move at a speed in step with the slider.
          g.strokeStyle = 'rgba(12,43,56,.35)';
          g.lineWidth = 2;
          for (let i = 0; i < Math.round(wind); i++) {
            const x = ((i * 137 + (stop ? 0 : t * wind * 14)) % (W + 80)) - 80;
            const y = 16 + ((i * 29) % 52);
            g.beginPath();
            g.moveTo(x, y);
            g.bezierCurveTo(x + 20, y - 5, x + 34, y + 5, x + 30 + wind * 3, y);
            g.stroke();
          }
          const eta = (x: number) => {
            const q = s.list[clamp(Math.round(x / 2), 0, s.list.length - 1)];
            // Waves in shallow water lean forwards and have sharp crests.
            const lean = clamp((q.high / q.h) * 0.9, 0, 0.7);
            const p = q.phase - c.run;
            const a = p + lean * Math.sin(p) * 0.6;
            const sharp = clamp((q.high * q.k) / 4 / Math.tanh(q.k * q.h) ** 3, 0, 0.28);
            return (q.high / 2) * (Math.cos(a) + sharp * Math.cos(2 * a));
          };
          const f = g.createLinearGradient(0, LEVEL - 20, 0, LEVEL + deep * YK);
          f.addColorStop(0, '#5fc0d3');
          f.addColorStop(1, '#0a4d61');
          g.fillStyle = f;
          g.beginPath();
          g.moveTo(0, H);
          for (let x = 0; x <= SHORE; x += 1.5) g.lineTo(x * XK, LEVEL - eta(x) * YK);
          g.lineTo(SHORE * XK, H);
          g.fill();
          g.strokeStyle = '#e9f7fa';
          g.lineWidth = 2.5;
          g.beginPath();
          for (let x = 0; x <= SHORE; x += 1.5) g.lineTo(x * XK, LEVEL - eta(x) * YK);
          g.stroke();
          // Foam where the waves have broken.
          g.fillStyle = 'rgba(255,255,255,.92)';
          for (let x = s.at; x < SHORE; x += 2) {
            const q = s.list[Math.round(x / 2)];
            const crest = Math.cos(q.phase - c.run);
            if (crest < 0.25) continue;
            const r = clamp(q.high * YK * 0.17 * crest, 1.2, 9);
            g.beginPath();
            g.arc(x * XK + ((x * 7) % 5), LEVEL - eta(x) * YK + ((x * 13) % 7) - 1, r, 0, 7);
            g.fill();
          }
          // The seabed and the beach.
          const b = g.createLinearGradient(0, LEVEL, 0, H);
          b.addColorStop(0, '#ecd9a8');
          b.addColorStop(1, '#a98f5b');
          g.fillStyle = b;
          g.beginPath();
          g.moveTo(0, H);
          g.lineTo(0, LEVEL + deep * YK);
          g.lineTo(SLOPE * XK, LEVEL + deep * YK);
          g.lineTo(SHORE * XK, LEVEL);
          g.lineTo(W, LEVEL - (deep * (LONG - SHORE) * YK) / (SHORE - SLOPE));
          g.lineTo(W, H);
          g.fill();
          if (dots) {
            // The path of the water under a wave: circles in deep water, flat ovals in shallow water.
            for (const x of [40, 110, 180, 250, 310, 360]) {
              const q = s.list[x / 2];
              if (q.broken) continue;
              for (let z = 0; z < q.h * 0.96; z += Math.max(4, q.h / 6)) {
                const sh = Math.sinh(Math.min(q.k * q.h, 300));
                const ax = ((q.high / 2) * Math.cosh(Math.min(q.k * (q.h - z), 300))) / sh;
                const ay = ((q.high / 2) * Math.sinh(Math.min(q.k * (q.h - z), 300))) / sh;
                const p = q.phase - c.run;
                g.strokeStyle = 'rgba(255,255,255,.55)';
                g.lineWidth = 1.5;
                g.beginPath();
                g.ellipse(x * XK, LEVEL + z * YK, ax * YK, ay * YK, 0, 0, 7);
                g.stroke();
                g.fillStyle = '#ffd672';
                g.beginPath();
                g.arc(x * XK - Math.sin(p) * ax * YK, LEVEL + z * YK - Math.cos(p) * ay * YK, 4, 0, 7);
                g.fill();
              }
            }
          }
          const mark = (x: number, text: string, y: number) => {
            g.strokeStyle = '#0c2b38';
            g.setLineDash([6, 5]);
            g.lineWidth = 2;
            g.beginPath();
            g.moveTo(x * XK, 92);
            g.lineTo(x * XK, y - 12);
            g.stroke();
            g.setLineDash([]);
            tag(g, text, clamp(x * XK, 150, W - 120), y, { size: 15 });
          };
          if (s.touch >= 0) mark(s.touch, w('touch'), H - 24);
          mark(s.at, w('here'), H - 58);
          tag(g, w('m', { n: deep }), 42, LEVEL + deep * YK - 16, { size: 15 });
          tag(g, w('beach'), W - 40, LEVEL + 26, { size: 15 });
        }}
      />
      <Slider
        label={w('wind')}
        min={3}
        max={16}
        step={1}
        value={wind}
        set={(v) => {
          setWind(v);
          if (v <= 5) reach('calm');
          if (v >= 13) reach('storm');
          if (tank(v, deep).touch === 0) reach('shallow');
        }}
        show={w('windV', { n: wind })}
      />
      <Slider
        label={w('depth')}
        min={8}
        max={48}
        step={1}
        value={deep}
        set={(v) => {
          setDeep(v);
          if (tank(wind, v).touch === 0) reach('shallow');
        }}
        show={w('m', { n: deep })}
      />
      <Toggle
        label={w('water')}
        note={w('waterNote')}
        on={dots}
        set={(v) => {
          setDots(v);
          reach('orbit');
        }}
      />
      <Toggle label={w('stop')} on={stop} set={setStop} />
      <Readings
        list={[
          [w('high'), w('m', { n: num(s.h0, 1) })],
          [w('long'), w('m', { n: num(s.long) })],
          [w('time'), w('s', { n: num((2 * Math.PI) / s.w, 1) })],
          [w('feel'), w('m', { n: num(s.long / 2) })],
          [w('breaks'), w('m', { n: num(s.breakDepth, 1) })],
        ]}
      />
      <Goals list={d.goals} done={done} word={d.done} />
      {done.length >= 3 && <Found text={d.win} notes={d.facts} />}
      <Fact note={d.model} />
    </>
  );
}
export default function F131({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Tank d={d} picked={n} finish={finish} />}</Guess>;
}

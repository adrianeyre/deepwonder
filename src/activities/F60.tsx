import { useState } from 'react';
import { say } from '../content';
import { Found, Lead, Readings, num, tag, words, type Words } from './a-shared';
import { Button, Choice, Drawing, Fact, Say, Toggle, type ActivityProps, type Text } from './kit';

interface Puzzle {
  id: string;
  title: Text;
  ask: Text;
  hints: Text[];
  why: Text;
  source: string;
}
interface Data extends Words {
  lead: Text;
  puzzles: Puzzle[];
}
type G = CanvasRenderingContext2D;
type W = ReturnType<typeof words>;

const VOLTS = 6;
/** Each lamp is made for 6 volts, and takes half an amp then. */
const LAMP = 12;
/** What each thing in a gap has for resistance, in ohms. Rubber and wood let almost nothing through. */
const OHMS = { none: Infinity, copper: 0.01, spoon: 0.02, rubber: 1e13, wood: 1e10 };
type Thing = keyof typeof OHMS;

/**
 * Finds the voltage at every point of a circuit, from the rule that as much current leaves each point as arrives
 * (Kirchhoff's law). Point 0 is the battery's minus end, and point 1 is its plus end.
 */
export function solve(points: number, parts: [a: number, b: number, ohms: number][]) {
  const n = points;
  const m = Array.from({ length: n }, () => Array.from({ length: n + 1 }, () => 0));
  for (const [a, b, r] of parts) {
    const c = 1 / r;
    m[a][a] += c;
    m[b][b] += c;
    m[a][b] -= c;
    m[b][a] -= c;
  }
  // The battery holds two points steady. A tiny leak keeps loose ends at zero.
  for (let i = 0; i < n; i++) m[i][i] += 1e-15;
  for (const i of [0, 1]) {
    m[i].fill(0);
    m[i][i] = 1;
    m[i][n] = i ? VOLTS : 0;
  }
  for (let i = 0; i < n; i++) {
    let best = i;
    for (let j = i + 1; j < n; j++) if (Math.abs(m[j][i]) > Math.abs(m[best][i])) best = j;
    [m[i], m[best]] = [m[best], m[i]];
    for (let j = 0; j < n; j++) {
      if (j === i || !m[j][i]) continue;
      const k = m[j][i] / m[i][i];
      for (let q = i; q <= n; q++) m[j][q] -= k * m[i][q];
    }
  }
  return m.map((row, i) => row[n] / row[i]);
}
/** Brightness of a lamp from 0 to 1, from the power it uses. */
const bright = (volts: number) => (volts / VOLTS) ** 2;
const look = (b: number) => (b > 0.9 ? 'on' : b > 0.02 ? 'dim' : 'off');

type P = [number, number];
function wire(g: G, p: P[], amps: number, t: number) {
  g.strokeStyle = '#8c3b1b';
  g.lineWidth = 7;
  g.lineJoin = 'round';
  g.beginPath();
  for (const q of p) g.lineTo(...q);
  g.stroke();
  g.strokeStyle = '#d98145';
  g.lineWidth = 2;
  g.stroke();
  if (amps < 0.01) return;
  // Dots show the current: twice the current, twice the speed.
  const long = p.slice(1).map((q, i) => Math.hypot(q[0] - p[i][0], q[1] - p[i][1]));
  const all = long.reduce((a, b) => a + b, 0);
  g.fillStyle = '#ffe08a';
  g.strokeStyle = '#0c2b38';
  g.lineWidth = 1.5;
  for (let s = (t * amps * 90) % 34; s < all; s += 34) {
    let left = s;
    let i = 0;
    while (i < long.length - 1 && left > long[i]) left -= long[i++];
    const k = left / long[i];
    g.beginPath();
    g.arc(p[i][0] + (p[i + 1][0] - p[i][0]) * k, p[i][1] + (p[i + 1][1] - p[i][1]) * k, 5, 0, 7);
    g.fill();
    g.stroke();
  }
}
function lampPic(g: G, x: number, y: number, b: number, text: string) {
  if (b > 0.01) {
    const f = g.createRadialGradient(x, y, 10, x, y, 46 + b * 50);
    f.addColorStop(0, `rgba(255,214,90,${0.25 + b * 0.7})`);
    f.addColorStop(1, 'rgba(255,214,90,0)');
    g.fillStyle = f;
    g.beginPath();
    g.arc(x, y, 100, 0, 7);
    g.fill();
  }
  g.fillStyle = `rgb(${120 + 135 * b} ${130 + 105 * b} ${134 - 10 * b})`;
  g.strokeStyle = '#0c2b38';
  g.lineWidth = 3;
  g.beginPath();
  g.arc(x, y, 27, 0, 7);
  g.fill();
  g.stroke();
  g.beginPath();
  g.moveTo(x - 27, y);
  g.lineTo(x - 9, y);
  g.lineTo(x - 5, y - 11);
  g.lineTo(x, y + 9);
  g.lineTo(x + 5, y - 11);
  g.lineTo(x + 9, y);
  g.lineTo(x + 27, y);
  g.stroke();
  if (text) tag(g, text, x, y - 46, { size: 16 });
}
function batteryPic(g: G, x: number, y: number, w: W, flip = false) {
  g.save();
  if (flip) {
    g.translate(2 * x, 0);
    g.scale(-1, 1);
  }
  g.fillStyle = '#0b6078';
  g.fillRect(x - 60, y - 24, 100, 48);
  g.fillStyle = '#f2b632';
  g.fillRect(x + 20, y - 24, 32, 48);
  g.fillStyle = '#5c6a70';
  g.fillRect(x + 52, y - 10, 10, 20);
  g.fillStyle = '#fff';
  g.fillRect(x - 50, y - 3, 16, 5);
  g.fillStyle = '#0c2b38';
  g.fillRect(x + 27, y - 2, 17, 5);
  g.fillRect(x + 33, y - 8, 5, 17);
  g.restore();
  tag(g, w('battery'), x, y + 44, { size: 15 });
}
const board = (g: G, width: number, height: number) => {
  g.fillStyle = '#e8dfc6';
  g.fillRect(0, 0, width, height);
  g.strokeStyle = 'rgba(12,43,56,.07)';
  g.lineWidth = 1;
  g.beginPath();
  for (let i = 0; i < width; i += 24) {
    g.moveTo(i, 0);
    g.lineTo(i, height);
  }
  for (let i = 0; i < height; i += 24) {
    g.moveTo(0, i);
    g.lineTo(width, i);
  }
  g.stroke();
};
function thingPic(g: G, x: number, y: number, what: Thing) {
  g.save();
  g.translate(x, y);
  g.lineCap = 'round';
  if (what === 'copper') {
    g.strokeStyle = '#b8602c';
    g.lineWidth = 8;
    g.beginPath();
    g.moveTo(-40, 0);
    g.quadraticCurveTo(-14, -20, 0, 0);
    g.quadraticCurveTo(14, 20, 40, 0);
    g.stroke();
  } else if (what === 'spoon') {
    g.fillStyle = '#8b9ba3';
    g.strokeStyle = '#46555c';
    g.lineWidth = 2;
    g.beginPath();
    g.ellipse(-26, 0, 20, 13, 0, 0.3, Math.PI * 2 - 0.3);
    g.lineTo(42, -4);
    g.lineTo(42, 4);
    g.closePath();
    g.fill();
    g.stroke();
  } else if (what === 'rubber') {
    g.strokeStyle = '#b63d20';
    g.lineWidth = 6;
    g.beginPath();
    g.ellipse(0, 0, 38, 13, 0, 0, 7);
    g.stroke();
  } else if (what === 'wood') {
    g.fillStyle = '#b98a4c';
    g.strokeStyle = '#7d5527';
    g.lineWidth = 2;
    g.fillRect(-42, -8, 84, 16);
    g.strokeRect(-42, -8, 84, 16);
    g.beginPath();
    g.moveTo(-36, -2);
    g.quadraticCurveTo(0, 4, 36, -2);
    g.stroke();
  }
  g.restore();
}

interface Props {
  w: W;
  solved: () => void;
}
function Lamp({ w, solved }: Props) {
  const [gap, setGap] = useState<{ a: Thing; b: Thing }>({ a: 'none', b: 'none' });
  const run = (q: typeof gap) => {
    // Points: 0 minus, 1 plus, 2 before the lamp, 3 after the lamp.
    const v = solve(4, [
      [1, 2, OHMS[q.a]],
      [2, 3, LAMP],
      [3, 0, OHMS[q.b]],
    ]);
    return v[2] - v[3];
  };
  const volts = run(gap);
  const amps = volts / LAMP;
  const s = w(look(bright(volts)));
  const set = (q: typeof gap) => {
    setGap(q);
    if (bright(run(q)) > 0.9) solved();
  };
  const names = Object.keys(OHMS) as Thing[];
  return (
    <>
      <Drawing
        label={w('picA', { a: w(gap.a), b: w(gap.b), s })}
        height={340}
        draw={(g, t, W, H) => {
          board(g, W, H);
          wire(
            g,
            [
              [422, 280],
              [610, 280],
              [610, 215],
            ],
            amps,
            t,
          );
          wire(
            g,
            [
              [610, 125],
              [610, 70],
              [390, 70],
            ],
            amps,
            t,
          );
          wire(
            g,
            [
              [330, 70],
              [110, 70],
              [110, 125],
            ],
            amps,
            t,
          );
          wire(
            g,
            [
              [110, 215],
              [110, 280],
              [300, 280],
            ],
            amps,
            t,
          );
          for (const [x, y, k] of [
            [610, 170, 'a'],
            [110, 170, 'b'],
          ] as const) {
            g.save();
            g.translate(x, y);
            g.rotate(Math.PI / 2);
            thingPic(g, 0, 0, gap[k]);
            g.restore();
            g.fillStyle = '#d98145';
            for (const e of [-45, 45]) {
              g.beginPath();
              g.arc(x, y + e, 7, 0, 7);
              g.fill();
            }
            tag(g, w(k === 'a' ? 'gapA' : 'gapB'), x + (k === 'a' ? -54 : 54), y, { size: 15 });
          }
          batteryPic(g, 360, 280, w);
          lampPic(g, 360, 70, bright(volts), '');
          tag(g, `${w('lamp')}: ${s}`, 360, 130, { size: 17 });
        }}
      />
      {(['a', 'b'] as const).map((k) => (
        <Choice
          key={k}
          label={w(k === 'a' ? 'gapA' : 'gapB')}
          value={gap[k]}
          set={(v) => set({ ...gap, [k]: v })}
          options={names.map((n) => ({ value: n, label: w(n) }))}
        />
      ))}
      <Readings
        list={[
          [w('lamp'), s],
          [w('current'), w('amps', { n: num(amps, 2) })],
        ]}
      />
    </>
  );
}

type End = 'mid' | 'far';
function Pair({ w, solved }: Props) {
  const [one, setOne] = useState<End>('mid');
  const [two, setTwo] = useState<End>('mid');
  const run = (a: End, b: End) => {
    // Lamp 1 starts at plus, and lamp 2 ends at minus. The other two ends can be moved.
    // Points: 0 minus, 1 plus, 2 the right side of lamp 1, 3 the left side of lamp 2, 4 where they can meet.
    const v = solve(5, [
      [1, 2, LAMP],
      [3, 0, LAMP],
      [2, a === 'mid' ? 4 : 0, 0.01],
      [3, b === 'mid' ? 4 : 1, 0.01],
    ]);
    return [v[1] - v[2], v[3] - v[0]];
  };
  const [a, b] = run(one, two);
  const set = (x: End, y: End) => {
    setOne(x);
    setTwo(y);
    if (run(x, y).every((v) => bright(v) > 0.9)) solved();
  };
  const [sa, sb] = [a, b].map((v) => w(look(bright(v))));
  return (
    <>
      <Drawing
        label={w('picB', { a: sa, b: sb })}
        height={400}
        draw={(g, t, W, H) => {
          board(g, W, H);
          const [i, j] = [a / LAMP, b / LAMP];
          // The plus rail is on the left, and the minus rail is on the right.
          const mid = one === 'mid' && two === 'mid';
          wire(
            g,
            [
              [298, 330],
              [80, 330],
              [80, 190],
            ],
            i + (mid ? 0 : j),
            t,
          );
          wire(
            g,
            [
              [80, 190],
              [80, 90],
              [213, 90],
            ],
            i,
            t,
          );
          if (one === 'mid')
            wire(
              g,
              [
                [267, 90],
                [360, 90],
                [360, 150],
              ],
              mid ? i : 0,
              t,
            );
          else
            wire(
              g,
              [
                [267, 90],
                [640, 90],
                [640, 210],
              ],
              i,
              t,
            );
          if (two === 'mid')
            wire(
              g,
              [
                [360, 150],
                [360, 210],
                [453, 210],
              ],
              mid ? j : 0,
              t,
            );
          else
            wire(
              g,
              [
                [80, 190],
                [80, 210],
                [453, 210],
              ],
              j,
              t,
            );
          wire(
            g,
            [
              [507, 210],
              [640, 210],
            ],
            j,
            t,
          );
          wire(
            g,
            [
              [640, 210],
              [640, 330],
              [422, 330],
            ],
            j + (one === 'far' ? i : 0),
            t,
          );
          g.fillStyle = '#0c2b38';
          if (one === 'mid' || two === 'mid') {
            g.beginPath();
            g.arc(360, 150, 8, 0, 7);
            g.fill();
          }
          batteryPic(g, 360, 330, w, true);
          lampPic(g, 240, 90, bright(a), `${w('lampN', { n: 1 })}: ${sa}`);
          lampPic(g, 480, 210, bright(b), `${w('lampN', { n: 2 })}: ${sb}`);
        }}
      />
      <Choice
        label={w('end1')}
        value={one}
        set={(v) => set(v, two)}
        options={[
          { value: 'mid', label: w('mid') },
          { value: 'far', label: w('minus') },
        ]}
      />
      <Choice
        label={w('end2')}
        value={two}
        set={(v) => set(one, v)}
        options={[
          { value: 'mid', label: w('mid') },
          { value: 'far', label: w('plus') },
        ]}
      />
      <Readings
        list={[
          [w('volts', { n: 1 }), w('v', { n: num(Math.abs(a), 1) })],
          [w('volts', { n: 2 }), w('v', { n: num(Math.abs(b), 1) })],
        ]}
      />
    </>
  );
}

type Join = 'series' | 'parallel';
function Hatch({ w, solved }: Props) {
  const [how, setHow] = useState<Join>('parallel');
  const [front, setFront] = useState(false);
  const [back, setBack] = useState(false);
  const [tests, setTests] = useState<Record<string, boolean>>({});
  const key = (a: boolean, b: boolean) => `${a}-${b}`;
  const run = (j: Join, a: boolean, b: boolean) => {
    const [ra, rb] = [a ? 0.01 : Infinity, b ? 0.01 : Infinity];
    // Points: 0 minus, 1 plus, 2 between the switches, 3 before the lamp.
    const v =
      j === 'series'
        ? solve(4, [
            [1, 2, ra],
            [2, 3, rb],
            [3, 0, LAMP],
          ])
        : solve(4, [
            [1, 3, ra],
            [1, 3, rb],
            [3, 0, LAMP],
          ]);
    return v[3];
  };
  const volts = run(how, front, back);
  const test = (a: boolean, b: boolean) => {
    setFront(a);
    setBack(b);
    const now = { ...tests, [key(a, b)]: bright(run(how, a, b)) > 0.9 === (a && b) };
    setTests(now);
    if (Object.keys(now).length === 4 && Object.values(now).every(Boolean)) solved();
  };
  const s = w(look(bright(volts)));
  const sw = (g: G, x: number, y: number, shut: boolean, name: string) => {
    g.fillStyle = '#0c2b38';
    g.strokeStyle = '#0c2b38';
    g.lineWidth = 7;
    for (const e of [-32, 32]) {
      g.beginPath();
      g.arc(x + e, y, 7, 0, 7);
      g.fill();
    }
    g.beginPath();
    g.moveTo(x - 32, y);
    if (shut) g.lineTo(x + 32, y);
    else g.lineTo(x + 22, y - 32);
    g.stroke();
    tag(g, name, x, y + 28, { size: 14 });
  };
  return (
    <>
      <Choice
        label={w('how')}
        value={how}
        set={(v) => {
          setHow(v);
          setTests({});
        }}
        options={[
          { value: 'parallel', label: w('parallel') },
          { value: 'series', label: w('series') },
        ]}
      />
      <Drawing
        label={w('picC', {
          s,
          how: w(how).toLowerCase(),
          a: w(front ? 'shut' : 'open'),
          b: w(back ? 'shut' : 'open'),
        })}
        height={400}
        draw={(g, t, W, H) => {
          board(g, W, H);
          const amps = volts / LAMP;
          wire(
            g,
            [
              [422, 325],
              [620, 325],
              [620, 190],
            ],
            amps,
            t,
          );
          wire(
            g,
            [
              [92, 190],
              [92, 325],
              [300, 325],
            ],
            amps,
            t,
          );
          if (how === 'series') {
            wire(
              g,
              [
                [620, 190],
                [620, 90],
                [532, 90],
              ],
              amps,
              t,
            );
            wire(
              g,
              [
                [468, 90],
                [372, 90],
              ],
              amps,
              t,
            );
            wire(
              g,
              [
                [308, 90],
                [92, 90],
                [92, 163],
              ],
              amps,
              t,
            );
            sw(g, 500, 90, front, `${w('s1')}: ${w(front ? 'shut' : 'open')}`);
            sw(g, 340, 90, back, `${w('s2')}: ${w(back ? 'shut' : 'open')}`);
          } else {
            const each = front && back ? amps / 2 : amps;
            const [i, j] = [front ? each : 0, back ? each : 0];
            wire(
              g,
              [
                [620, 190],
                [620, 60],
                [452, 60],
              ],
              i,
              t,
            );
            wire(
              g,
              [
                [620, 190],
                [452, 190],
              ],
              j,
              t,
            );
            wire(
              g,
              [
                [388, 60],
                [230, 60],
                [230, 125],
              ],
              i,
              t,
            );
            wire(
              g,
              [
                [388, 190],
                [230, 190],
                [230, 125],
              ],
              j,
              t,
            );
            wire(
              g,
              [
                [230, 125],
                [92, 125],
                [92, 163],
              ],
              amps,
              t,
            );
            sw(g, 420, 60, front, `${w('s1')}: ${w(front ? 'shut' : 'open')}`);
            sw(g, 420, 190, back, `${w('s2')}: ${w(back ? 'shut' : 'open')}`);
          }
          batteryPic(g, 360, 325, w);
          lampPic(g, 92, 190, bright(volts), '');
          tag(g, `${w('lamp')}: ${s}`, 92, 246, { size: 16 });
        }}
      />
      <Toggle label={w('t1')} on={front} set={(v) => test(v, back)} />
      <Toggle label={w('t2')} on={back} set={(v) => test(front, v)} />
      <Button onClick={() => test(front, back)}>{w('test')}</Button>
      <div className="a-scroll">
        <table className="a-table">
          <caption>{w('tests')}</caption>
          <tbody>
            {[
              [false, false],
              [true, false],
              [false, true],
              [true, true],
            ].map(([a, b]) => {
              const r = tests[key(a, b)];
              return (
                <tr key={key(a, b)}>
                  <th scope="row">
                    {`${w('s1')}: ${w(a ? 'shut' : 'open')}. ${w('s2')}: ${w(b ? 'shut' : 'open')}`}
                  </th>
                  <td>
                    {r === undefined
                      ? w('untested')
                      : `${w('lamp')}: ${w(r === (a && b) ? 'on' : 'off')}. ${w(r ? 'ok' : 'notyet')}`}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}

const MOTOR = 12;
const UNIT = 4.4;
function gear(g: G, x: number, y: number, teeth: number, turn: number, colour: string) {
  const r = teeth * UNIT;
  g.save();
  g.translate(x, y);
  g.rotate(turn);
  g.fillStyle = colour;
  g.strokeStyle = '#0c2b38';
  g.lineWidth = 2;
  g.beginPath();
  for (let i = 0; i < teeth; i++) {
    const a = (i / teeth) * Math.PI * 2;
    const s = Math.PI / teeth;
    for (const [da, dr] of [
      [-0.62, -7],
      [-0.28, 7],
      [0.28, 7],
      [0.62, -7],
    ])
      g.lineTo(Math.cos(a + da * s) * (r + dr), Math.sin(a + da * s) * (r + dr));
  }
  g.closePath();
  g.fill();
  g.stroke();
  g.fillStyle = '#fbf6ea';
  g.beginPath();
  g.arc(0, 0, r * 0.3, 0, 7);
  g.fill();
  g.stroke();
  // One mark, so that the turns can be counted.
  g.fillStyle = '#0c2b38';
  g.beginPath();
  g.arc(r * 0.66, 0, 6, 0, 7);
  g.fill();
  g.restore();
}
function Pump({ w, solved }: Props) {
  const [mid, setMid] = useState(0);
  const [end, setEnd] = useState(12);
  // Teeth that touch move at the same speed, so turns go down as the number of teeth goes up.
  const chain = [MOTOR, ...(mid ? [mid] : []), end];
  const speeds = chain.reduce<number[]>((s, z, i) => [...s, i ? (-s[i - 1] * chain[i - 1]) / z : 1], []);
  const out = speeds[speeds.length - 1];
  const set = (m: number, e: number) => {
    setMid(m);
    setEnd(e);
    if (m && e === MOTOR * 2) solved();
  };
  const dir = w(out > 0 ? 'sameway' : 'other');
  const turns = num(Math.abs(out) * 100);
  return (
    <>
      <Drawing
        label={w('picD', { dir, n: turns })}
        height={400}
        draw={(g, t, W, H) => {
          board(g, W, H);
          const wide = chain.reduce((a, z) => a + z * 2 * UNIT, 0);
          let x = (W - wide) / 2;
          let phase = 0;
          chain.forEach((z, i) => {
            const cx = x + z * UNIT;
            x += z * UNIT * 2;
            // Each gear starts turned so that its teeth fit into the gaps of the one before.
            if (i) phase = Math.PI + Math.PI / z - (phase * chain[i - 1]) / z;
            const base = i === 0 ? 0 : phase;
            gear(
              g,
              cx,
              200,
              z,
              base + speeds[i] * t * 0.9,
              ['#f2b632', '#9ec3cf', '#dd8a5c'][i && !mid ? 2 : i],
            );
            const name = i === 0 ? w('motor') : i === chain.length - 1 ? w('pump') : '';
            if (name) tag(g, name, cx, 200, { size: 15 });
            tag(g, w('teeth', { n: z }), cx, 200 + z * UNIT + 30, { size: 14 });
            // An arrow over each gear shows which way it turns.
            const r = z * UNIT + 20;
            const s = Math.sign(speeds[i]);
            g.strokeStyle = g.fillStyle = '#0c2b38';
            g.lineWidth = 4;
            g.beginPath();
            g.arc(cx, 200, r, -Math.PI / 2 - 0.5, -Math.PI / 2 + 0.5);
            g.stroke();
            const a = -Math.PI / 2 + 0.5 * s;
            g.save();
            g.translate(cx + Math.cos(a) * r, 200 + Math.sin(a) * r);
            g.rotate(a + (Math.PI / 2) * s);
            g.beginPath();
            g.moveTo(13, 0);
            g.lineTo(-4, 8);
            g.lineTo(-4, -8);
            g.fill();
            g.restore();
          });
        }}
      />
      <Choice
        label={w('middle')}
        value={mid}
        set={(v) => set(v, end)}
        options={[0, 8, 16].map((n) => ({ value: n, label: n ? w('teeth', { n }) : w('noGear') }))}
      />
      <Choice
        label={w('end')}
        value={end}
        set={(v) => set(mid, v)}
        options={[6, 12, 24, 36].map((n) => ({ value: n, label: w('teeth', { n }) }))}
      />
      <Readings
        list={[
          [w('want'), w('wantV')],
          [w('ratio'), w('ratioV', { n: turns })],
          [w('way'), dir],
        ]}
      />
    </>
  );
}
const PARTS = { lamp: Lamp, pair: Pair, hatch: Hatch, pump: Pump };

export default function F60({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [id, setId] = useState(d.puzzles[0].id);
  const [fixed, setFixed] = useState<string[]>([]);
  const [hints, setHints] = useState<Record<string, number>>({});
  const p = d.puzzles.find((q) => q.id === id)!;
  const Part = PARTS[id as keyof typeof PARTS];
  const n = hints[id] ?? 0;
  return (
    <>
      <Lead text={d.lead} />
      <Choice
        label={w('which')}
        value={id}
        set={setId}
        options={d.puzzles.map((q) => ({
          value: q.id,
          label: say(q.title) + (fixed.includes(q.id) ? ` ✓ ${w('fixed')}` : ''),
        }))}
      />
      <Lead text={p.ask} />
      <Part
        key={id}
        w={w}
        solved={() => {
          if (fixed.includes(id)) return;
          setFixed([...fixed, id]);
          if (fixed.length === 1) finish();
        }}
      />
      {fixed.includes(id) ? (
        <Found title={d.ui.fixed} notes={[{ text: p.why, source: p.source, fact: true }]} />
      ) : (
        <div aria-live="polite">
          {p.hints.slice(0, n).map((h, i) => (
            <p key={i} className="note">
              <Say text={h} />
            </p>
          ))}
          {n < p.hints.length && (
            <Button icon="light" onClick={() => setHints({ ...hints, [id]: n + 1 })}>
              {w('hint')}
            </Button>
          )}
        </div>
      )}
      <p className="a-small">{w('seen', { n: fixed.length, all: d.puzzles.length })}</p>
      {d.facts.map((f, i) => (
        <Fact key={i} note={f} />
      ))}
    </>
  );
}

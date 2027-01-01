import { useState } from 'react';
import { Found, Lead, noise, num, words, type Words } from './a-shared';
import {
  Button,
  Choice,
  Drawing,
  Fact,
  Say,
  Slider,
  Toggle,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Sample {
  id: string;
  age: number;
  k: number;
  a: number;
  b: number;
  /** A false ring, part of the way round, at this many years. */
  extra?: number;
}
interface Data extends Words {
  lead: Text;
  samples: Sample[];
  hints: Text[];
  win: Text;
  honest: Note;
  made: Note;
}
/** Fish grow fast when young and slowly when old, so later rings are closer together. */
const reach = (s: Sample, years: number) =>
  (1 - Math.exp(-s.k * (years + 0.35))) / (1 - Math.exp(-s.k * (s.age + 0.75)));
/** The outline of the slice, which is longer than it is high, with a notch at one side. */
const point = (a: number, r: number, seed: number): [number, number] => {
  const lump = 1 + 0.035 * Math.sin(a * 5 + seed) + 0.02 * Math.sin(a * 9 + seed * 2);
  const notch = 1 - 0.13 * Math.exp(-(((a - 0.5) / 0.2) ** 2)) * r;
  return [360 + Math.cos(a) * r * 300 * lump * notch, 205 + Math.sin(a) * r * 172 * lump * notch];
};
export default function F129({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [id, setId] = useState(d.samples[0].id);
  const [count, setCount] = useState(1);
  const [line, setLine] = useState(false);
  const [read, setRead] = useState<Record<string, number>>({});
  const s = d.samples.find((q) => q.id === id)!;
  const seed = d.samples.indexOf(s) + 1;
  const mine = read[id];
  const counts = mine === undefined ? [] : [mine, s.a, s.b];
  const off = mine === undefined ? 0 : Math.min(Math.abs(mine - s.a), Math.abs(mine - s.b));
  const all = Object.keys(read).length;
  const path = (g: CanvasRenderingContext2D, r: number, from = 0, to = Math.PI * 2) => {
    g.beginPath();
    for (let i = 0; i <= 120; i++) g.lineTo(...point(from + ((to - from) * i) / 120, r, seed));
  };
  const rings = Array.from({ length: s.age }, (_, i) => i + 1);
  return (
    <>
      <Lead text={d.lead} />
      <Choice
        label={w('which')}
        value={id}
        set={(v) => {
          setId(v);
          setCount(read[v] ?? 1);
        }}
        options={d.samples.map((q, i) => ({ value: q.id, label: w('one', { n: i + 1 }) }))}
      />
      <Drawing
        label={line ? w('pic', { list: rings.map((y) => num(reach(s, y) * 100)).join(', ') }) : w('picShort')}
        height={410}
        draw={(g, _t, W, H) => {
          g.fillStyle = '#1b2a30';
          g.fillRect(0, 0, W, H);
          path(g, 1);
          const f = g.createRadialGradient(360, 205, 8, 360, 205, 300);
          f.addColorStop(0, '#8f6f45');
          f.addColorStop(0.14, '#d9bd8a');
          f.addColorStop(0.6, '#f0dfb8');
          f.addColorStop(1, '#f8eed3');
          g.fillStyle = f;
          g.fill();
          g.save();
          g.clip();
          // Fine lines across the rings, as in a real slice.
          g.strokeStyle = 'rgba(120,88,44,.13)';
          g.lineWidth = 1;
          for (let i = 0; i < 90; i++) {
            const a = noise(i + seed) * Math.PI * 2;
            g.beginPath();
            g.moveTo(...point(a, 0.12 + noise(i * 3) * 0.4, seed));
            g.lineTo(...point(a, 1, seed));
            g.stroke();
          }
          g.strokeStyle = 'rgba(120,88,44,.16)';
          for (let i = 1; i < 46; i++) {
            path(g, i / 46);
            g.stroke();
          }
          for (const y of rings) {
            const r = reach(s, y);
            const thin = Math.max(3, 9 * (r - reach(s, y - 1)) * 4);
            g.strokeStyle = 'rgba(84,54,20,.3)';
            g.lineWidth = Math.min(13, thin * 1.7);
            path(g, r);
            g.stroke();
            g.strokeStyle = 'rgba(74,44,14,.72)';
            g.lineWidth = Math.min(6, thin * 0.7);
            path(g, r);
            g.stroke();
          }
          if (s.extra) {
            g.strokeStyle = 'rgba(84,54,20,.36)';
            g.lineWidth = 4;
            path(g, reach(s, s.extra), 1.9, 5.2);
            g.stroke();
          }
          g.restore();
          g.strokeStyle = '#6d5128';
          g.lineWidth = 2.5;
          path(g, 1);
          g.stroke();
          g.fillStyle = '#6b4c24';
          g.beginPath();
          g.ellipse(360, 205, 15, 9, 0, 0, Math.PI * 2);
          g.fill();
          if (line) {
            const a = -0.35;
            g.strokeStyle = '#0b6078';
            g.lineWidth = 3;
            g.beginPath();
            g.moveTo(...point(a, 0, seed));
            g.lineTo(...point(a, 1.04, seed));
            g.stroke();
            for (const y of rings) {
              const [x, z] = point(a, reach(s, y), seed);
              g.fillStyle = '#fff';
              g.strokeStyle = '#0b6078';
              g.beginPath();
              g.arc(x, z, s.age > 8 ? 5 : 7, 0, Math.PI * 2);
              g.fill();
              g.stroke();
            }
          }
        }}
      />
      <Slider
        label={w('count')}
        min={0}
        max={16}
        step={1}
        value={count}
        set={setCount}
        show={w('years', { n: count })}
      />
      <Toggle label={w('line')} note={w('lineNote')} on={line} set={setLine} />
      <Button
        kind="main"
        icon="tick"
        onClick={() => {
          const now = { ...read, [id]: count };
          setRead(now);
          if (Object.keys(now).length === 3) finish();
        }}
      >
        {w('check')}
      </Button>
      <div aria-live="polite">
        {mine !== undefined && (
          <div className="note">
            <table className="a-table">
              <caption>{w('table')}</caption>
              <thead>
                <tr>
                  <th scope="col">{w('you')}</th>
                  <th scope="col">{w('a')}</th>
                  <th scope="col">{w('b')}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  {counts.map((n, i) => (
                    <td key={i}>{n}</td>
                  ))}
                </tr>
              </tbody>
            </table>
            <p>
              {off > 1
                ? w('far')
                : Math.max(...counts) === Math.min(...counts)
                  ? w('same', { n: mine })
                  : w('close', { a: Math.min(...counts), b: Math.max(...counts) })}
            </p>
          </div>
        )}
      </div>
      <p className="a-small">{w('seen', { n: all, all: d.samples.length })}</p>
      {all < 3 &&
        d.hints.map((h, i) => (
          <p key={i} className="note">
            <Say text={h} />
          </p>
        ))}
      {all >= 3 && <Found text={d.win} notes={d.facts} />}
      <Fact note={d.honest} />
      <Fact note={d.made} />
    </>
  );
}

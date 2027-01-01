import { useState } from 'react';
import {
  Bar,
  Found,
  Lead,
  arrow,
  ball,
  creaturePic,
  num,
  sea,
  sky,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Choice, Drawing, ReadButton, Say, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  lead: Text;
  stepsG: { text: Text }[];
  stepsL: { text: Text }[];
  table: { q: Text; g: Text; l: Text }[];
  flowWhy: Text;
  why: Note;
  model: Note;
}
type G = CanvasRenderingContext2D;
type P = [number, number];
/** Rounds the corners of a path, so that blood and air flow in curves. */
function smooth(p: P[]): P[] {
  const shut = p[0][0] === p[p.length - 1][0] && p[0][1] === p[p.length - 1][1];
  const n = p.length - 1;
  const at = (i: number) => (shut ? p[((i % n) + n) % n] : p[Math.max(0, Math.min(n, i))]);
  const out: P[] = [];
  for (let i = 0; i < n; i++)
    for (let j = 0; j < 8; j++) {
      const k = j / 8;
      const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
      const curve = (q: 0 | 1) =>
        0.5 *
        (2 * b[q] +
          (c[q] - a[q]) * k +
          (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * k * k +
          (3 * b[q] - a[q] - 3 * c[q] + d[q]) * k ** 3);
      out.push([curve(0), curve(1)]);
    }
  return [...out, p[n]];
}
/** A point part of the way along a path of straight lines. */
function on(path: P[], part: number): P {
  // The very first frame can come a moment before the clock starts.
  const k = Math.max(0, part);
  const n = path.length - 1;
  const i = Math.min(n - 1, Math.floor(k * n));
  const f = k * n - i;
  return [path[i][0] + (path[i + 1][0] - path[i][0]) * f, path[i][1] + (path[i + 1][1] - path[i][1]) * f];
}
function oxygen(g: G, path: P[], t: number, n: number) {
  for (let i = 0; i < n; i++) {
    const [x, y] = on(path, (t * 0.16 + i / n) % 1);
    ball(g, x, y, 7, '#e8fbff');
    g.strokeStyle = '#0c2b38';
    g.lineWidth = 1.5;
    g.stroke();
  }
}
const stroke = (g: G, path: P[], colour: string, width: number) => {
  g.strokeStyle = colour;
  g.lineWidth = width;
  g.lineJoin = g.lineCap = 'round';
  g.beginPath();
  path.forEach(([x, y]) => g.lineTo(x, y));
  g.stroke();
};
const BLOOD_F = smooth([
  [262, 178],
  [262, 118],
  [340, 104],
  [520, 128],
  [600, 170],
  [520, 222],
  [340, 252],
  [262, 236],
  [262, 178],
]);
const PATH_G: P[][] = [
  [
    [20, 190],
    [96, 186],
    [150, 184],
  ],
  [
    [150, 184],
    [200, 180],
    [250, 176],
  ],
  [
    [222, 190],
    [240, 176],
    [262, 168],
  ],
  BLOOD_F,
  [
    [250, 190],
    [282, 226],
    [330, 276],
    [380, 306],
  ],
];
function fish(g: G, t: number, step: number, W: number, H: number) {
  sea(g, 0, 0, W, H, '#8bd8e6', '#1d7f99');
  const f = g.createLinearGradient(0, 70, 0, 290);
  f.addColorStop(0, '#5a8f9e');
  f.addColorStop(0.5, '#a9ccd2');
  f.addColorStop(1, '#f1f7f5');
  g.fillStyle = '#4d8291';
  g.beginPath();
  g.moveTo(600, 178);
  g.lineTo(696, 96 + Math.sin(t * 3) * 8);
  g.quadraticCurveTo(660, 180, 696, 268 + Math.sin(t * 3) * 8);
  g.fill();
  g.beginPath();
  g.moveTo(300, 84);
  g.quadraticCurveTo(380, 14, 480, 92);
  g.fill();
  g.fillStyle = f;
  g.beginPath();
  g.moveTo(92, 178);
  g.bezierCurveTo(160, 74, 420, 40, 628, 166);
  g.lineTo(628, 192);
  g.bezierCurveTo(430, 322, 170, 292, 92, 200);
  g.lineTo(140, 188);
  g.closePath();
  g.fill();
  g.fillStyle = '#0c2b38';
  g.beginPath();
  g.arc(166, 146, 10, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = '#fff';
  g.beginPath();
  g.arc(169, 143, 3.5, 0, Math.PI * 2);
  g.fill();
  // The gill chamber: four arches, each with a comb of thin threads.
  g.fillStyle = '#7c2430';
  g.beginPath();
  g.ellipse(250, 184, 52, 66, 0.12, 0, Math.PI * 2);
  g.fill();
  for (let i = 0; i < 4; i++) {
    const x = 214 + i * 20;
    g.strokeStyle = '#ffe3d8';
    g.lineWidth = 4;
    g.beginPath();
    g.arc(x - 34, 184, 48, -0.85, 0.85);
    g.stroke();
    g.strokeStyle = '#f2606a';
    g.lineWidth = 2;
    for (let j = 0; j < 13; j++) {
      const a = -0.8 + (j / 12) * 1.6;
      g.beginPath();
      g.moveTo(x - 34 + Math.cos(a) * 49, 184 + Math.sin(a) * 49);
      g.lineTo(x - 34 + Math.cos(a) * 64, 184 + Math.sin(a) * 62 + Math.sin(t * 3 + j) * 1.5);
      g.stroke();
    }
  }
  stroke(g, BLOOD_F, 'rgba(182,40,50,.85)', step === 3 ? 13 : 8);
  g.fillStyle = '#b6202c';
  g.beginPath();
  g.arc(300, 250, 13 + Math.sin(t * 6) * 1.5, 0, Math.PI * 2);
  g.fill();
  oxygen(g, smooth(PATH_G[step]), t, step === 3 ? 12 : 6);
  if (step === 4) arrow(g, 350, 286, 52, 34, '#0c2b38', 6);
  if (step === 0) arrow(g, 14, 226, 74, -6, '#0c2b38', 6);
}
const BLOOD_W = smooth([
  [330, 196],
  [420, 170],
  [560, 184],
  [640, 214],
  [560, 246],
  [420, 260],
  [330, 240],
  [330, 196],
]);
const PATH_L: P[][] = [
  [
    [210, 20],
    [206, 60],
    [206, 108],
  ],
  [
    [206, 108],
    [214, 150],
    [250, 176],
    [310, 206],
  ],
  [
    [290, 226],
    [312, 216],
    [338, 200],
  ],
  BLOOD_W,
  [
    [310, 206],
    [250, 176],
    [214, 150],
    [206, 108],
    [206, 50],
    [190, 12],
  ],
];
function whale(g: G, t: number, step: number, W: number, H: number) {
  sky(g, W, 110);
  sea(g, 0, 104, W, H - 104, '#6fc9dc', '#0d5a72');
  g.fillStyle = '#2f5a6b';
  g.beginPath();
  g.moveTo(640, 216);
  g.quadraticCurveTo(690, 190, 716, 150 + Math.sin(t) * 5);
  g.quadraticCurveTo(706, 206, 716, 246 + Math.sin(t) * 5);
  g.quadraticCurveTo(690, 236, 640, 232);
  g.fill();
  const f = g.createLinearGradient(0, 100, 0, 320);
  f.addColorStop(0, '#45798c');
  f.addColorStop(0.6, '#7fa7b4');
  f.addColorStop(1, '#e3eef0');
  g.fillStyle = f;
  g.beginPath();
  g.moveTo(42, 210);
  g.bezierCurveTo(70, 116, 190, 94, 300, 108);
  g.bezierCurveTo(440, 122, 560, 168, 660, 216);
  g.bezierCurveTo(560, 288, 380, 322, 220, 306);
  g.bezierCurveTo(110, 296, 50, 260, 42, 210);
  g.fill();
  g.strokeStyle = '#2f5a6b';
  g.lineWidth = 3;
  g.beginPath();
  g.moveTo(44, 220);
  g.quadraticCurveTo(110, 246, 168, 226);
  g.stroke();
  g.fillStyle = '#0c2b38';
  g.beginPath();
  g.arc(180, 206, 6, 0, Math.PI * 2);
  g.fill();
  g.fillStyle = '#2f5a6b';
  g.beginPath();
  g.ellipse(262, 306, 60, 17, 0.5, 0, Math.PI * 2);
  g.fill();
  const airway = smooth([
    [206, 104],
    [208, 140],
    [228, 166],
    [270, 184],
    [300, 200],
  ]);
  stroke(g, airway, '#fbe9e4', 13);
  const swell = 1 + 0.06 * Math.sin(t * 1.3);
  g.fillStyle = '#f0a5a8';
  g.strokeStyle = '#a4434d';
  g.lineWidth = 3;
  g.beginPath();
  g.ellipse(322, 216, 62 * swell, 36 * swell, 0.12, 0, Math.PI * 2);
  g.fill();
  g.stroke();
  // The branching tubes, and the air sacs at their ends.
  for (let i = 0; i < 9; i++) {
    const a = -0.9 + (i / 8) * 2;
    const x = 304 + Math.cos(a) * 50;
    const y = 212 + Math.sin(a) * 24;
    stroke(
      g,
      [
        [288, 200],
        [304, 208],
        [x, y],
      ],
      '#fbe9e4',
      3,
    );
    g.fillStyle = '#fff1ee';
    for (let j = 0; j < 3; j++) {
      g.beginPath();
      g.arc(x + (j - 1) * 5, y + (j % 2) * 5, 4.5, 0, Math.PI * 2);
      g.fill();
    }
  }
  stroke(g, BLOOD_W, 'rgba(182,40,50,.85)', step === 3 ? 13 : 8);
  g.fillStyle = '#b6202c';
  g.beginPath();
  g.arc(334, 262, 14 + Math.sin(t * 2) * 2, 0, Math.PI * 2);
  g.fill();
  if (step === 4) {
    g.fillStyle = 'rgba(255,255,255,.8)';
    for (let i = 0; i < 16; i++) {
      const k = (t * 0.5 + i / 16) % 1;
      g.beginPath();
      g.arc(206 + Math.sin(i * 2.1) * 30 * k, 100 - k * 90, 4 + k * 7, 0, Math.PI * 2);
      g.fill();
    }
  }
  oxygen(g, smooth(PATH_L[step]), t, step === 3 ? 12 : 6);
}

/** Exchange between two equal flows that pass side by side, with four transfer units of contact. */
const UNITS = 4;
const taken = (against: boolean) => (against ? UNITS / (1 + UNITS) : (1 - Math.exp(-2 * UNITS)) / 2);
function Flow({ d, finish }: { d: Data; finish: () => void }) {
  const w = words(d);
  const [against, setAgainst] = useState<boolean | null>(null);
  const [seen, setSeen] = useState<boolean[]>([]);
  const pick = (v: boolean) => {
    setAgainst(v);
    if (seen.includes(v)) return;
    setSeen([...seen, v]);
    if (seen.length === 1) finish();
  };
  const got = against === null ? 0 : taken(against) * 100;
  return (
    <>
      <h3>{w('flow')}</h3>
      <Choice
        label={w('blood')}
        value={against === null ? '' : against ? 'against' : 'same'}
        set={(v) => pick(v === 'against')}
        options={[
          { value: 'same', label: w('same') },
          { value: 'against', label: w('against') },
        ]}
      />
      {against !== null && (
        <>
          <Drawing
            label={w('picF', { n: num(got) })}
            height={230}
            draw={(g, t, W) => {
              g.fillStyle = '#f1e8d3';
              g.fillRect(0, 0, W, 230);
              // Oxygen in the water and in the blood at each point along the gill, from 0 to 1.
              const inWater = (x: number) =>
                against ? 1 - (UNITS / (1 + UNITS)) * x : (1 + Math.exp(-2 * UNITS * x)) / 2;
              const inBlood = (x: number) =>
                against ? (UNITS / (1 + UNITS)) * (1 - x) : (1 - Math.exp(-2 * UNITS * x)) / 2;
              for (let i = 0; i < 60; i++) {
                const x = i / 60;
                const a = inWater(x);
                const b = inBlood(x);
                g.fillStyle = `rgb(${210 - a * 180} ${232 - a * 110} ${238 - a * 60})`;
                g.fillRect(20 + x * 680, 46, 12, 58);
                g.fillStyle = `rgb(${110 + b * 120} ${40 + b * 10} ${80 - b * 40})`;
                g.fillRect(20 + x * 680, 112, 12, 58);
              }
              g.fillStyle = '#0c2b38';
              g.fillRect(20, 104, 680, 8);
              for (let i = 0; i < 5; i++) {
                const k = (t * 0.12 + i / 5) % 1;
                arrow(g, 30 + k * 620, 60, 40, 0, '#ffffff', 5);
                if (against) arrow(g, 690 - k * 620, 158, -40, 0, '#ffffff', 5);
                else arrow(g, 30 + k * 620, 158, 40, 0, '#ffffff', 5);
              }
              // Oxygen crosses fastest where the difference is greatest.
              for (let i = 0; i < 22; i++) {
                const x = (i + 0.5) / 22;
                const gap = inWater(x) - inBlood(x);
                if (gap < 0.05) continue;
                const k = (t * 0.7 + i * 0.37) % 1;
                ball(g, 20 + x * 680, 84 + k * 46, 3 + gap * 4, '#e8fbff');
                g.strokeStyle = '#0c2b38';
                g.lineWidth = 1;
                g.stroke();
              }
              tag(g, w('water'), 70, 26);
              tag(g, w('blood'), 70, 190);
              tag(g, w('pc', { n: num(got) }), against ? 60 : 660, 190, { size: 20 });
            }}
          />
          <Bar label={w('got')} value={got} text={w('pc', { n: num(got) })} colour="#b6202c" />
        </>
      )}
      {seen.length === 2 && (
        <p className="note good">
          <Say text={d.flowWhy} /> <ReadButton small text={d.flowWhy} />
        </p>
      )}
    </>
  );
}

export default function F122({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [show, setShow] = useState<'both' | 'gills' | 'lungs'>('both');
  const [step, setStep] = useState(0);
  const all = d.stepsG.length;
  const views = [
    { id: 'gills', steps: d.stepsG, draw: fish, pic: 'picG' },
    { id: 'lungs', steps: d.stepsL, draw: whale, pic: 'picL' },
  ].filter((v) => show === 'both' || show === v.id);
  return (
    <>
      <Lead text={d.lead} />
      <Choice
        label={w('show')}
        value={show}
        set={setShow}
        options={(['both', 'gills', 'lungs'] as const).map((v) => ({ value: v, label: w(v) }))}
      />
      <p className="eyebrow">{w('step', { n: step + 1, all })}</p>
      <div className="a-two" aria-live="polite">
        {views.map((v) => (
          <section key={v.id}>
            <b>{w(v.id)}</b>
            <Drawing
              label={w(v.pic, { what: '' })}
              height={350}
              draw={(g, t, W, H) => {
                v.draw(g, t, step, W, H);
                if (v.id === 'lungs' && step === 3) creaturePic(g, 'krill', 40, 320, 36);
              }}
            />
            <p>
              <Say text={v.steps[step].text} /> <ReadButton small text={v.steps[step].text} />
            </p>
          </section>
        ))}
      </div>
      <div className="row">
        <Button disabled={!step} onClick={() => setStep(step - 1)}>
          {w('back')}
        </Button>
        <Button kind="main" disabled={step === all - 1} onClick={() => setStep(step + 1)}>
          {w('next')}
        </Button>
      </div>
      <h3>{w('compare')}</h3>
      <div className="a-scroll">
        <table className="a-table">
          <thead>
            <tr>
              <th>{w('q')}</th>
              <th>{w('gills')}</th>
              <th>{w('lungs')}</th>
            </tr>
          </thead>
          <tbody>
            {d.table.map((r, i) => (
              <tr key={i}>
                <th>
                  <Say text={r.q} />
                </th>
                <td>
                  <Say text={r.g} />
                </td>
                <td>
                  <Say text={r.l} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Flow d={d} finish={finish} />
      <Found notes={[d.why, ...d.facts, d.model]} />
    </>
  );
}

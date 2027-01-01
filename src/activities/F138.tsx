import { useState } from 'react';
import {
  Bar,
  Found,
  Guess,
  Reply,
  arrow,
  clamp,
  mix,
  noise,
  num,
  sea,
  sky,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Drawing, Fact, Facts, Slider, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  ph: number[];
  result: Note;
  steps: (Note & { id: string })[];
  hope: Note[];
  end: Text;
  model: Note;
}
type G = CanvasRenderingContext2D;
/** The coiled shell of a sea butterfly, worn away by `k` from 0 to 1. */
function shell(g: G, x: number, y: number, size: number, k: number) {
  g.save();
  g.translate(x, y);
  const turns = 2.6;
  const at = (a: number) => size * (a / (turns * 2 * Math.PI)) ** 1.5;
  const end = turns * 2 * Math.PI;
  const N = 200;
  // Clear glass turns white and cloudy, then thin, with an edge that crumbles.
  const edge = (i: number) => 1 - (i > N * 0.55 ? k * 0.32 * noise(Math.floor(i / 3)) : 0);
  g.beginPath();
  for (let i = 0; i <= N; i++) {
    const a = (i / N) * end;
    const r = at(a) * edge(i);
    g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
  }
  for (let i = N; i >= 0; i--) {
    const a = (i / N) * end;
    const r = at(Math.max(0, a - Math.PI * 2));
    g.lineTo(Math.cos(a) * r, Math.sin(a) * r);
  }
  const f = g.createRadialGradient(-size * 0.3, -size * 0.35, size * 0.05, 0, 0, size);
  const c = (a: number, b: number) => Math.round(mix(a, b, clamp(k * 1.4, 0, 1)));
  f.addColorStop(0, `rgba(255,255,255,${mix(0.75, 0.95, k)})`);
  f.addColorStop(0.55, `rgba(${c(196, 238)},${c(232, 236)},${c(240, 228)},${mix(0.55, 0.85, k)})`);
  f.addColorStop(1, `rgba(${c(120, 214)},${c(186, 208)},${c(206, 194)},${mix(0.75, 0.7, k)})`);
  g.fillStyle = f;
  g.fill();
  g.strokeStyle = `rgba(${c(24, 120)},${c(92, 112)},${c(116, 98)},${mix(1, 0.75, k)})`;
  g.lineWidth = mix(3.2, 1.3, k);
  g.stroke();
  g.clip();
  g.lineWidth = 1.2;
  // Fine growth lines, which wear off first.
  g.strokeStyle = `rgba(24,92,116,${0.4 * (1 - k)})`;
  for (let i = 60; i < N; i += 4) {
    const a = (i / N) * end;
    g.beginPath();
    g.moveTo(Math.cos(a) * at(Math.max(0, a - 6.28)), Math.sin(a) * at(Math.max(0, a - 6.28)));
    g.lineTo(Math.cos(a + 0.08) * at(a), Math.sin(a + 0.08) * at(a));
    g.stroke();
  }
  // Cracks and pits come later.
  if (k > 0.2) {
    g.strokeStyle = `rgba(92,80,62,${(k - 0.2) * 0.9})`;
    for (let i = 0; i < 16; i++) {
      const a = noise(i + 3) * 6.28;
      const r = size * (0.35 + noise(i + 30) * 0.55);
      g.beginPath();
      g.moveTo(Math.cos(a) * r, Math.sin(a) * r);
      for (let j = 1; j < 4; j++)
        g.lineTo(
          Math.cos(a + j * 0.07) * r + (noise(i * 7 + j) - 0.5) * 14 * k,
          Math.sin(a + j * 0.07) * r + (noise(i * 5 + j) - 0.5) * 14 * k,
        );
      g.stroke();
    }
  }
  if (k > 0.5) {
    g.fillStyle = '#7fb3bd';
    for (let i = 0; i < 13; i++) {
      const a = noise(i + 90) * 6.28;
      const r = size * (0.5 + noise(i + 60) * 0.42);
      g.beginPath();
      g.ellipse(
        Math.cos(a) * r,
        Math.sin(a) * r,
        (k - 0.5) * 20 * noise(i + 1) + 1,
        (k - 0.5) * 13 + 1,
        a,
        0,
        7,
      );
      g.fill();
    }
  }
  g.restore();
}
/** One small picture for each step of the cause. */
function cause(g: G, id: string, t: number, W: number, H: number) {
  sky(g, W, H);
  sea(g, 0, 130, W, H - 130, '#6fc9dc', '#0b5268');
  g.fillStyle = '#8b7a4f';
  g.beginPath();
  g.moveTo(0, 150);
  g.lineTo(0, 112);
  g.lineTo(210, 112);
  g.quadraticCurveTo(250, 120, 262, 150);
  g.fill();
  g.fillStyle = '#5c6a70';
  g.fillRect(40, 62, 74, 50);
  g.fillRect(52, 24, 15, 40);
  g.fillRect(82, 34, 15, 30);
  g.fillStyle = '#7d3a2a';
  g.fillRect(420, 104, 130, 24);
  g.fillRect(500, 80, 34, 26);
  // Each ball is one bit of carbon dioxide: one carbon and two oxygens.
  const gas = (x: number, y: number) => {
    g.strokeStyle = '#0c2b38';
    g.lineWidth = 1.2;
    for (const [dx, r, c] of [
      [-8, 6, '#c8321e'],
      [8, 6, '#c8321e'],
      [0, 6.5, '#33383b'],
    ] as const) {
      g.fillStyle = c;
      g.beginPath();
      g.arc(x + dx, y, r, 0, 7);
      g.fill();
      g.stroke();
    }
  };
  const n = { air: 9, soak: 9, acid: 5, shell: 3 }[id] ?? 0;
  for (let i = 0; i < n; i++) {
    const k = (t * 0.08 + i / n) % 1;
    if (id === 'air') gas(60 + k * 520 + Math.sin(i) * 14, 40 - Math.sin(k * 3) * 14 + (i % 3) * 16);
    else gas(300 + i * 44, i % 3 === 0 ? 40 + k * 250 : 26 + (i % 3) * 22 + Math.sin(t + i) * 4);
  }
  if (id === 'soak') for (const x of [330, 470, 610]) arrow(g, x, 146, 0, 70, '#fbf6ea', 8);
  if (id === 'acid' || id === 'shell') {
    g.fillStyle = '#ffd672';
    g.strokeStyle = '#0c2b38';
    g.lineWidth = 1.5;
    for (let i = 0; i < 26; i++) {
      g.beginPath();
      g.arc(280 + noise(i) * 420 + Math.sin(t * 0.7 + i) * 6, 165 + noise(i + 40) * 110, 5, 0, 7);
      g.fill();
      g.stroke();
    }
  }
  if (id === 'shell') shell(g, 500, 220, 58, 0.55);
}

function Test({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [day, setDay] = useState(0);
  const [far, setFar] = useState(0);
  const [at, setAt] = useState(0);
  const k = day / 45;
  const acid = 10 ** (d.ph[0] - d.ph[1]);
  const how = k < 0.2 ? 'whole' : k < 0.75 ? 'cloudy' : 'holes';
  const s = d.steps[at];
  return (
    <>
      <Reply d={d} picked={picked} />
      <Drawing
        label={w('pic', { n: day, s: w(how) })}
        width={760}
        height={380}
        draw={(g, t, W, H) => {
          sky(g, W, H);
          d.ph.forEach((ph, i) => {
            const x = 20 + i * 368;
            sea(g, x, 62, 352, H - 82, i ? '#a9cfc9' : '#8bd8e6', i ? '#5f979a' : '#2d8ba3');
            // Dots of acid. There are twice as many in the second tank, as in the real water.
            g.fillStyle = '#ffd672';
            g.strokeStyle = '#0c2b38';
            g.lineWidth = 1.2;
            for (let n = 0; n < Math.round(14 * (i ? acid : 1)); n++) {
              g.beginPath();
              g.arc(
                x + 16 + noise(n + i * 50) * 320,
                82 + noise(n + 20 + i * 50) * (H - 124) + Math.sin(t + n) * 3,
                4.5,
                0,
                7,
              );
              g.fill();
              g.stroke();
            }
            shell(g, x + 172, 212 + Math.sin(t * 0.8 + i) * 3, 118, i ? k : 0);
            g.strokeStyle = '#3c5560';
            g.lineWidth = 5;
            g.strokeRect(x, 40, 352, H - 58);
            tag(g, `${w(i ? 'future' : 'today')}: ${w('ph', { n: num(ph, 1) })}`, x + 176, 24, { size: 15 });
            tag(g, w(i ? how : 'whole'), x + 176, H - 40, { size: 16 });
          });
        }}
      />
      <Slider
        label={w('days')}
        min={0}
        max={45}
        step={1}
        value={day}
        set={(v) => {
          setDay(v);
          setFar(Math.max(far, v));
        }}
        show={w('day', { n: day })}
      />
      <h3>{w('acid')}</h3>
      <Bar label={w('today')} value={1} of={2.2} text={w('x1')} />
      <Bar label={w('future')} value={acid} of={2.2} text={w('x2', { n: num(acid, 0) })} colour="#8a5a12" />
      <Fact note={d.facts[0]} />
      {far >= 45 && <Found notes={[d.result]} />}
      <h3>{w('cause')}</h3>
      <Drawing
        label={w('causePic', { n: at + 1, what: w('shell') })}
        width={760}
        height={300}
        draw={(g, t, W, H) => cause(g, s.id, t, W, H)}
      />
      <div aria-live="polite">
        <Fact note={s} />
      </div>
      <div className="row wrap">
        <Button disabled={at === 0} onClick={() => setAt(at - 1)}>
          {w('back')}
        </Button>
        <Button
          kind="main"
          disabled={at === d.steps.length - 1}
          onClick={() => {
            setAt(at + 1);
            if (at + 1 === d.steps.length - 1) finish();
          }}
        >
          {w('next')}
        </Button>
        <span>{`${at + 1} / ${d.steps.length}`}</span>
      </div>
      <Fact note={d.model} />
      <h3>{w('hope')}</h3>
      <Facts notes={d.hope} />
      <Found text={d.end} />
    </>
  );
}
export default function F138({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Test d={d} picked={n} finish={finish} />}</Guess>;
}

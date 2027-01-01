import { useRef, useState } from 'react';
import {
  Found,
  Goals,
  Lead,
  Readings,
  clamp,
  num,
  sand,
  sea,
  step,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Drawing, Fact, Pic, Say, Slider, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  lead: Text;
  goals: { id: string; text: Text }[];
  done: Text;
  hints: Text[];
  win: Text;
  model: Note;
  others: (Note & { creature: string })[];
}
const DEEP = 40;
/** Millilitres of gas at this depth, from its volume at the surface (Boyle's law). */
const squeezed = (gas: number, m: number) => gas / (1 + m / 10);
/** The body without its bladder: 950 ml of flesh with a mass of 1.025 kg, so 50 ml of gas makes it weightless. */
const BODY = 950;
const MASS = 1025;

export default function F123({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [gas, setGas] = useState(100);
  const [depth, setDepth] = useState(4);
  const [state, setState] = useState<'rise' | 'sink' | 'hover'>('rise');
  const [done, setDone] = useState<string[]>([]);
  const sim = useRef({ t: 0, y: 4, v: 0, still: 0 });
  const goal = d.goals[Math.min(done.length, d.goals.length - 1)].id;
  const target = goal === 'g30' ? 30 : 10;
  const volume = squeezed(gas, depth);
  return (
    <>
      <Lead text={d.lead} />
      <Drawing
        label={w('pic', { n: depth, state: w(state), v: num(volume) })}
        height={440}
        draw={(g, t, W, H) => {
          const s = sim.current;
          const dt = step(s, t) * 7;
          const v = squeezed(gas, s.y);
          // Newtons, taking down as positive. One millilitre of sea water weighs 1.025 grams.
          let net = ((MASS - (BODY + v) * 1.025) / 1000) * 9.81;
          // Fins can balance a small difference, as they do on a real fish.
          if (Math.abs(net) < 0.02) net = 0;
          const drag = 0.5 * 1025 * 0.02 * 1.1 * s.v * Math.abs(s.v) + 0.6 * s.v;
          s.v += ((net - drag) / 1.6) * dt;
          s.y += s.v * dt;
          if (s.y < 0.6 || s.y > DEEP) {
            s.y = clamp(s.y, 0.6, DEEP);
            s.v = 0;
          }
          const mode = Math.abs(s.v) < 0.03 && net === 0 ? 'hover' : (net || s.v) > 0 ? 'sink' : 'rise';
          if (mode !== state) setState(mode);
          if (Math.round(s.y) !== depth) setDepth(Math.round(s.y));
          s.still = mode === 'hover' && Math.abs(s.y - target) < 2.5 ? s.still + dt : 0;
          if (s.still > 4 && done.length < d.goals.length) {
            s.still = 0;
            setDone([...done, goal]);
            if (done.length === d.goals.length - 1) finish();
          }

          sea(g, 0, 0, W, H, '#8bd8e6', '#07384a');
          sand(g, W, H, H - 16);
          const k = (H - 50) / DEEP;
          const at = (m: number) => 18 + m * k;
          for (let m = 0; m <= DEEP; m += 10) {
            g.fillStyle = 'rgba(255,255,255,.4)';
            g.fillRect(0, at(m), 20, 2);
            tag(g, w('m', { n: m }), 56, at(m) + (m ? 0 : 4), { size: 14 });
          }
          g.setLineDash([12, 9]);
          g.strokeStyle = '#ffe08a';
          g.lineWidth = 3;
          g.strokeRect(150, at(target - 2.5), W - 170, 5 * k);
          g.setLineDash([]);
          tag(g, w('mark'), W - 80, at(target), { size: 15 });
          const x = 390;
          const y = at(s.y) + (mode === 'hover' ? Math.sin(t * 2) * 1.5 : 0);
          g.save();
          g.translate(x, y);
          g.rotate(clamp(s.v * 0.35, -0.3, 0.3));
          const tail = Math.sin(t * 5) * 9;
          g.fillStyle = '#c8741c';
          g.beginPath();
          g.moveTo(-82, 0);
          g.quadraticCurveTo(-112, -20 + tail, -138, -40 + tail);
          g.quadraticCurveTo(-122, tail, -138, 40 + tail);
          g.quadraticCurveTo(-112, 20 + tail, -82, 0);
          g.fill();
          g.beginPath();
          g.moveTo(-40, -38);
          g.quadraticCurveTo(-10, -78, 46, -40);
          g.fill();
          const f = g.createLinearGradient(0, -48, 0, 48);
          f.addColorStop(0, '#d9822a');
          f.addColorStop(0.55, '#ffc36e');
          f.addColorStop(1, '#fff1d6');
          g.fillStyle = f;
          g.beginPath();
          g.moveTo(110, 2);
          g.bezierCurveTo(70, -56, -30, -58, -92, -6);
          g.lineTo(-92, 6);
          g.bezierCurveTo(-30, 52, 70, 50, 110, 2);
          g.fill();
          // The window that shows the swim bladder. Its area follows the volume of the gas.
          const r = (v / 50) ** (1 / 3);
          g.fillStyle = 'rgba(255,255,255,.95)';
          g.strokeStyle = '#7d3c0c';
          g.lineWidth = 2.5;
          g.beginPath();
          g.ellipse(-4, -12, 40 * r, 14 * r, -0.05, 0, Math.PI * 2);
          g.fill();
          g.stroke();
          g.fillStyle = '#0c2b38';
          g.beginPath();
          g.arc(82, -8, 7, 0, Math.PI * 2);
          g.fill();
          g.fillStyle = '#fff';
          g.beginPath();
          g.arc(84, -10, 2.4, 0, Math.PI * 2);
          g.fill();
          g.strokeStyle = '#a45712';
          g.beginPath();
          g.arc(52, 0, 24, -1, 1);
          g.stroke();
          g.fillStyle = 'rgba(200,116,28,.9)';
          g.beginPath();
          g.ellipse(30, 18, 24, 9, 0.5 + Math.sin(t * 4) * 0.25, 0, Math.PI * 2);
          g.fill();
          g.restore();
          tag(g, w(mode), x, y + (s.y > 32 ? -80 : 72), { size: 17 });
        }}
      />
      <Slider
        label={w('gas')}
        min={0}
        max={300}
        step={5}
        value={gas}
        set={setGas}
        show={w('gasV', { n: gas })}
      />
      <p className="a-small">{w('gasNote')}</p>
      <div className="row wrap">
        <Button onClick={() => setGas(clamp(gas + 5, 0, 300))}>{w('add')}</Button>
        <Button onClick={() => setGas(clamp(gas - 5, 0, 300))}>{w('less')}</Button>
        <Button
          onClick={() => {
            sim.current.v = 0;
          }}
        >
          {w('calm')}
        </Button>
      </div>
      <Readings
        list={[
          [w('depth'), w('m', { n: depth })],
          [w('press'), w('pressV', { n: num(1 + depth / 10, 1) })],
          [w('size'), w('gasV', { n: num(volume) })],
          [w('state'), w(state)],
        ]}
      />
      <Goals list={d.goals} done={done} word={d.done} />
      {done.length === d.goals.length ? (
        <Found text={d.win} notes={[...d.facts, d.model]} />
      ) : (
        d.hints.map((h, i) => (
          <p key={i} className="note">
            <Say text={h} />
          </p>
        ))
      )}
      <h3>{w('without')}</h3>
      <div className="a-two">
        {d.others.map((o) => (
          <div key={o.creature}>
            <Pic id={o.creature} size={170} />
            <Fact note={o} />
          </div>
        ))}
      </div>
    </>
  );
}

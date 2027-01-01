import { useState } from 'react';
import {
  Bar,
  Found,
  Guess,
  Readings,
  Reply,
  arrow,
  clamp,
  creaturePic,
  mix,
  noise,
  num,
  tag,
  words,
  type Words,
} from './a-shared';
import { Button, Choice, Drawing, Fact, Slider, type ActivityProps, type Note, type Text } from './kit';

interface Data extends Words {
  win: Text;
  model: Note;
}
const ALL = 60;
/** Places in the picture: the back of the mouth, the way out, and the top and bottom of it. */
const BACK = 640;
const EXIT = 190;
const TOP = 96;
const BASE = 330;
/** Half the height of a krill as drawn, and the teeth: [top, height] of each one across the way out. */
const HALF = 7;
const TEETH = Array.from({ length: 5 }, (_, i) => [TOP + 4 + i * 47, 19]);
const KRILL = Array.from({ length: ALL }, (_, i) => {
  const y = TOP + 14 + noise(i + 3) * (BASE - TOP - 28);
  return {
    x: EXIT + 34 + noise(i + 90) * (BACK - EXIT - 60),
    y,
    /** Teeth stop only a krill that swims right into one. */
    bump: TEETH.some(([top, h]) => y + HALF * 0.4 > top && y - HALF * 0.4 < top + h),
  };
});
type Mouth = 'baleen' | 'teeth';
/** Water moves towards the way out as the tongue pushes, and takes the krill with it. */
const place = (k: (typeof KRILL)[number], push: number, mouth: Mouth) => {
  const x = k.x - push * (BACK - EXIT + 30);
  return mouth === 'baleen' || k.bump ? Math.max(x, EXIT + 24 + (k.x % 19)) : x;
};
const inside = (push: number, mouth: Mouth) => KRILL.filter((k) => place(k, push, mouth) > EXIT).length;

function Strain({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [mouth, setMouth] = useState<Mouth>('teeth');
  const [push, setPush] = useState(0);
  const [found, setFound] = useState<Partial<Record<Mouth, number>>>({});
  const [kg, setKg] = useState(30);
  const left = inside(push, mouth);
  const move = (v: number) => {
    setPush(v);
    if (v < 1 || found[mouth] !== undefined) return;
    const now = { ...found, [mouth]: inside(1, mouth) };
    setFound(now);
    if (Object.keys(now).length === 2) finish();
  };
  const both = Object.keys(found).length === 2;
  return (
    <>
      <Reply d={d} picked={picked} />
      <Choice
        label={w('mouth')}
        value={mouth}
        set={(m) => {
          setMouth(m);
          setPush(0);
        }}
        options={[
          { value: 'teeth', label: w('teeth') },
          { value: 'baleen', label: w('baleen') },
        ]}
      />
      <Drawing
        label={w('pic', { what: w(mouth), n: left, all: ALL, w: num((1 - push) * 100) })}
        draw={(g, t, W, H) => {
          g.fillStyle = '#0d5168';
          g.fillRect(0, 0, W, H);
          // The head: upper jaw, throat and the inside of the mouth.
          g.fillStyle = '#54788d';
          g.beginPath();
          g.moveTo(EXIT - 60, TOP - 8);
          g.bezierCurveTo(300, 10, 560, 0, W, 14);
          g.lineTo(W, H - 10);
          g.bezierCurveTo(500, H + 10, 300, H - 6, EXIT - 34, BASE + 8);
          g.lineTo(EXIT, BASE);
          g.lineTo(EXIT, TOP);
          g.fill();
          g.strokeStyle = 'rgba(12,43,56,.45)';
          g.lineWidth = 2;
          for (let i = 0; i < 4; i++) {
            g.beginPath();
            g.moveTo(EXIT + 10 + i * 16, BASE + 14 + i * 11);
            g.quadraticCurveTo(440, BASE + 24 + i * 13, W, BASE + 8 + i * 15);
            g.stroke();
          }
          g.fillStyle = '#d98f92';
          g.beginPath();
          g.roundRect(EXIT, TOP - 6, BACK - EXIT + 20, BASE - TOP + 12, 26);
          g.fill();
          const back = mix(BACK, EXIT + 60, push);
          g.fillStyle = '#7fd0e0';
          g.fillRect(EXIT, TOP, back - EXIT, BASE - TOP);
          // The tongue comes forward and pushes the water out.
          const f = g.createLinearGradient(back - 20, 0, back + 140, 0);
          f.addColorStop(0, '#b75a63');
          f.addColorStop(1, '#a4474f');
          g.fillStyle = f;
          g.beginPath();
          g.moveTo(back, TOP);
          g.quadraticCurveTo(back - 46, (TOP + BASE) / 2, back, BASE);
          g.lineTo(BACK + 20, BASE);
          g.lineTo(BACK + 20, TOP);
          g.fill();
          // The way out.
          if (mouth === 'baleen') {
            for (let i = 0; i < 6; i++) {
              const x = EXIT - 34 + i * 7;
              g.fillStyle = '#3d3a33';
              g.beginPath();
              g.moveTo(x, TOP - 14);
              g.lineTo(x + 5, TOP - 14);
              g.lineTo(x + 4, BASE - 8);
              g.lineTo(x + 1, BASE - 8);
              g.fill();
            }
            g.strokeStyle = '#a8986f';
            g.lineWidth = 1.2;
            g.beginPath();
            for (let y = TOP; y < BASE; y += 3.2) {
              g.moveTo(EXIT + 4, y);
              g.quadraticCurveTo(EXIT + 14, y + 3, EXIT + 20, y + 5 + Math.sin(t * 2 + y) * 2);
            }
            g.stroke();
          } else {
            g.fillStyle = '#fff7de';
            g.strokeStyle = '#8f7f58';
            g.lineWidth = 2;
            for (const [y, h] of TEETH) {
              g.beginPath();
              g.moveTo(EXIT + 12, y);
              g.quadraticCurveTo(EXIT - 34, y + h * 0.2, EXIT - 40, y + h / 2);
              g.quadraticCurveTo(EXIT - 34, y + h * 0.9, EXIT + 12, y + h);
              g.fill();
              g.stroke();
            }
          }
          // Specks in the water show that it flows out through both.
          g.fillStyle = 'rgba(255,255,255,.75)';
          for (let i = 0; i < 70; i++) {
            const x = EXIT + noise(i + 400) * (BACK - EXIT) - push * (BACK - EXIT + 60);
            const y = TOP + noise(i + 700) * (BASE - TOP);
            if (x < back - 26 && x > 8) g.fillRect(x, y + Math.sin(t + i) * 2, 3, 3);
          }
          KRILL.forEach((k, i) => {
            const x = place(k, push, mouth);
            if (x > 14)
              creaturePic(
                g,
                'krill',
                Math.min(x, back - 26),
                k.y + Math.sin(t * 1.6 + i) * 1.5,
                42,
                i % 2 > 0,
              );
          });
          if (push > 0 && push < 1) arrow(g, EXIT - 60, BASE + 34, -80, 0, '#fbf6ea', 7);
          tag(g, w(mouth), EXIT - 10, 44, { size: 19 });
          if (push > 0.05) tag(g, w('tongue'), Math.min(back + 60, 640), 210, { size: 17 });
          tag(g, w('out'), 74, BASE + 4, { size: 16 });
        }}
      />
      <Slider
        label={w('push')}
        min={0}
        max={1}
        step={0.05}
        value={push}
        set={move}
        show={w('pc', { n: num(push * 100) })}
      />
      <Button icon="again" onClick={() => setPush(0)}>
        {w('again')}
      </Button>
      <Readings
        list={[
          [w('water'), w('pc', { n: num((1 - push) * 100) })],
          [w('krill'), w('of', { n: left, all: ALL })],
          [w('gap'), w(mouth === 'baleen' ? 'gapB' : 'gapT')],
        ]}
      />
      {Object.keys(found).length > 0 && (
        <section>
          <h3>{w('result')}</h3>
          {(['teeth', 'baleen'] as const).map(
            (m) =>
              found[m] !== undefined && (
                <Bar
                  key={m}
                  label={w(m)}
                  value={found[m]}
                  of={ALL}
                  text={w('of', { n: found[m], all: ALL })}
                />
              ),
          )}
        </section>
      )}
      {both && (
        <>
          <Found text={d.win} notes={d.facts} />
          <h3>{w('mealT')}</h3>
          <Slider
            label={w('mass')}
            min={15}
            max={100}
            step={1}
            value={kg}
            set={setKg}
            show={w('kg', { n: kg })}
          />
          <Readings
            list={[
              [w('you'), w('day', { n: num(clamp(kg * 0.12, 0, 100), 1) })],
              [w('whale'), w('whaleV')],
            ]}
          />
        </>
      )}
      <Fact note={d.model} />
    </>
  );
}
export default function F128({ data, finish }: ActivityProps) {
  const d = data as Data;
  return <Guess d={d}>{(n) => <Strain d={d} picked={n} finish={finish} />}</Guess>;
}

import { useState } from 'react';
import { Found, Readings, along, clamp, num, sea, sky, tag, words, type Words } from './a-shared';
import {
  Choice,
  Drawing,
  Facts,
  Predict,
  Say,
  Slider,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';
import { say } from '../content';

interface Thing {
  id: string;
  name: Text;
  density: number;
  why: Text;
  source: string;
}
interface Data extends Words {
  ask: Text;
  options: Text[];
  right: Text;
  wrong: Text;
  waters: { id: string; salt: number; density: number }[];
  things: Thing[];
  safe: Note;
}
type G = CanvasRenderingContext2D;
/** Each shape is drawn so that `under` of its height is below the water line at y. */
function thing(g: G, id: string, x: number, y: number, under: number, t: number) {
  g.save();
  g.translate(x, y);
  if (id === 'egg') {
    g.translate(0, 34 * (2 * under - 1));
    const f = g.createRadialGradient(-9, -12, 3, 0, 0, 40);
    f.addColorStop(0, '#fff6ea');
    f.addColorStop(1, '#d8a271');
    g.fillStyle = f;
    g.beginPath();
    g.ellipse(0, 0, 26, 34, Math.sin(t) * 0.08, 0, Math.PI * 2);
    g.fill();
  } else if (id === 'ice') {
    g.translate(0, 34 * (2 * under - 1));
    g.fillStyle = 'rgba(236,250,255,.88)';
    g.strokeStyle = '#7fb6c8';
    g.lineWidth = 2.5;
    g.beginPath();
    g.roundRect(-38, -34, 76, 68, 9);
    g.fill();
    g.stroke();
    g.beginPath();
    g.moveTo(-24, -18);
    g.lineTo(-6, 10);
    g.moveTo(12, -20);
    g.lineTo(22, 6);
    g.stroke();
  } else if (id === 'nail') {
    g.translate(0, 8 * (2 * under - 1));
    g.fillStyle = '#5c6a70';
    g.fillRect(-44, -5, 76, 10);
    g.beginPath();
    g.moveTo(32, -5);
    g.lineTo(52, 0);
    g.lineTo(32, 5);
    g.fill();
    g.fillRect(-50, -14, 8, 28);
  } else {
    // Someone lying on their back, 34 pixels from front to back.
    g.translate(0, 17 * (2 * under - 1));
    g.fillStyle = '#9b6237';
    g.beginPath();
    g.ellipse(-62, -2, 15, 16, 0, 0, Math.PI * 2);
    g.fill();
    g.beginPath();
    g.roundRect(-24, -4, 104, 14, 7);
    g.fill();
    g.beginPath();
    g.roundRect(68, -14, 12, 22, 5);
    g.fill();
    g.beginPath();
    g.roundRect(-46, 8, 58, 8, 4);
    g.fill();
    g.fillStyle = '#b63d20';
    g.beginPath();
    g.roundRect(-46, -16, 62, 32, 12);
    g.fill();
    g.fillStyle = '#2b1a10';
    g.beginPath();
    g.ellipse(-70, 0, 10, 16, 0.1, Math.PI * 0.5, Math.PI * 1.5);
    g.fill();
  }
  g.restore();
}

function Test({ d, x, picked, tried }: { d: Data; x: Thing; picked: number; tried: () => void }) {
  const w = words(d);
  const [salt, setSalt] = useState(120);
  const own = along(
    d.waters.map((q) => [q.salt, q.density]),
    salt,
  );
  const tanks = [...d.waters, { id: 'own', salt, density: own }];
  const result = (density: number) =>
    x.density >= density ? w('sinks') : w('under', { n: num((x.density / density) * 100) });
  const floats = d.waters.filter((q) => x.density < q.density).length;
  return (
    <>
      <Drawing
        label={w('pic', {
          a: w('picOne', { place: w('lake'), what: result(1) }),
          b: w('picOne', { place: w('sea'), what: result(1.025) }),
          c: w('picOne', { place: w('dead'), what: result(1.24) }),
        })}
        width={900}
        height={360}
        draw={(g, t, W, H) => {
          sky(g, W, H);
          tanks.forEach((q, i) => {
            const left = 12 + i * 222;
            const wide = 208;
            const line = 128;
            const base = H - 20;
            sea(
              g,
              left,
              line,
              wide,
              base - line,
              ['#a8e4d6', '#6fc9dc', '#8fc6e8', '#9fd6e0'][i],
              ['#2f8d83', '#0b6078', '#2b6fa5', '#1d6d83'][i],
            );
            // Grains of salt, as many as the water really holds.
            g.fillStyle = 'rgba(255,255,255,.8)';
            for (let s = 0; s < q.salt / 3; s++) {
              const px = left + 8 + ((s * 61.8) % (wide - 16));
              const py = line + 12 + ((s * 37.7 + Math.sin(t * 0.6 + s) * 4) % (base - line - 20));
              g.fillRect(px, py, 2.6, 2.6);
            }
            const u = x.density / q.density;
            const drop = clamp(t * 90, 0, 1000);
            if (u >= 1) thing(g, x.id, left + wide / 2, Math.min(base - 36, line + drop), 0.5, 0);
            else thing(g, x.id, left + wide / 2, line + Math.sin(t * 1.5 + i) * 1.5, u, t);
            g.fillStyle = 'rgba(111,201,220,.28)';
            g.fillRect(left, line, wide, base - line);
            g.strokeStyle = '#3c5560';
            g.lineWidth = 5;
            g.beginPath();
            g.moveTo(left, 78);
            g.lineTo(left, base);
            g.lineTo(left + wide, base);
            g.lineTo(left + wide, 78);
            g.stroke();
            tag(g, w(q.id === 'own' ? 'mix' : q.id), left + wide / 2, 30, { size: 20 });
            tag(g, result(q.density), left + wide / 2, base - 10, { size: 17 });
          });
        }}
      />
      <Slider
        label={`${w('own')}. ${w('salt')}`}
        min={0}
        max={342}
        step={1}
        value={salt}
        set={setSalt}
        show={w('g', { n: salt })}
      />
      <Readings
        list={[
          [w('thingD'), w('kg', { n: num(x.density, 3) })],
          ...tanks.map((q): [string, string] => [
            `${w(q.id === 'own' ? 'mix' : q.id)}. ${w('dens')}`,
            w('kg', { n: num(q.density, 3) }),
          ]),
        ]}
      />
      <Reveal key={x.id} run={tried} />
      <p className="note" aria-live="polite">
        <b>
          <Say text={picked === floats ? d.right : d.wrong} />
        </b>
      </p>
      <Facts notes={[{ text: x.why, source: x.source, fact: true }]} />
    </>
  );
}
/** Records that a result has been seen, once it is on the page. */
function Reveal({ run }: { run: () => void }) {
  const [done, setDone] = useState(false);
  if (!done) {
    setDone(true);
    setTimeout(run, 0);
  }
  return null;
}

export default function F134({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [id, setId] = useState(d.things[0].id);
  const [seen, setSeen] = useState<string[]>([]);
  const x = d.things.find((q) => q.id === id)!;
  return (
    <>
      <Choice
        label={w('thing')}
        value={id}
        set={setId}
        options={d.things.map((q) => ({ value: q.id, label: say(q.name) }))}
      />
      <Predict key={id} ask={d.ask} options={d.options}>
        {(n) => (
          <Test
            d={d}
            x={x}
            picked={n}
            tried={() => {
              if (seen.includes(id)) return;
              setSeen([...seen, id]);
              if (seen.length === 2) finish();
            }}
          />
        )}
      </Predict>
      <p className="a-small">{w('seen', { n: seen.length, all: d.things.length })}</p>
      {seen.length > 0 && <Found notes={[...d.facts, d.safe]} />}
    </>
  );
}

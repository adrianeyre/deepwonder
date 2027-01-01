import { useState } from 'react';
import { Found, Readings, Reply, along, mix, noise, num, tag, words, type Words } from './a-shared';
import { say } from '../content';
import {
  Choice,
  Drawing,
  Facts,
  Pic,
  Predict,
  Slider,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Animal {
  id: string;
  pic?: string;
  name: Text;
  what: Text;
  mm: number;
  k: number;
  source: string;
  note: Text;
}
interface Data extends Words {
  animals: Animal[];
  model: Note;
}
/**
 * Resistance to heat, in square metres kelvin per watt. Muscle is 38 mm thick and conducts 0.56 W/m K, which is
 * the row for human muscle in table 2 of the `a-iop` review. The water touching the skin is our own round figure of
 * 200 W/m² K. It is small beside the muscle, so another choice would hardly change the comparison, and the page says so.
 */
const MUSCLE = 0.038 / 0.56;
const WATER = 1 / 200;
const loss = (sea: number, layer: number) => (37 - sea) / (MUSCLE + WATER + layer);

function Test({ d, picked, finish }: { d: Data; picked: number; finish: () => void }) {
  const w = words(d);
  const [id, setId] = useState(d.animals[0].id);
  const [sea, setSea] = useState(4);
  const [seen, setSeen] = useState<string[]>([d.animals[0].id]);
  const a = d.animals.find((q) => q.id === id)!;
  const layer = a.mm / 1000 / a.k;
  const bare = loss(sea, 0);
  const kept = loss(sea, layer);
  const what = say(a.what);
  const pick = (v: string) => {
    setId(v);
    if (seen.includes(v)) return;
    setSeen([...seen, v]);
    if (seen.length === 2) finish();
  };
  return (
    <>
      <Reply d={d} picked={picked} />
      <Choice
        label={w('animal')}
        value={id}
        set={pick}
        options={d.animals.map((q) => ({ value: q.id, label: say(q.name) }))}
      />
      <div className="a-two">
        <Pic id={a.pic ?? a.id} size={200} alt={a.pic ? '' : undefined} />
        <Facts notes={[{ text: a.note, source: a.source, fact: true }]} />
      </div>
      <Drawing
        label={w('pic', { what, t: sea, a: num(bare), b: num(kept) })}
        height={360}
        draw={(g, t, W) => {
          const half = 356;
          [0, 1].forEach((side) => {
            const x0 = side * (half + 8);
            const wide = side ? 26 + Math.min(110, a.mm * 0.55) : 0;
            const muscle = 110;
            const skin = x0 + muscle + wide;
            const r = [MUSCLE, side ? layer : 0, WATER];
            const all = r[0] + r[1] + r[2];
            const temps = [37, 37 - ((37 - sea) * r[0]) / all, 37 - ((37 - sea) * (r[0] + r[1])) / all, sea];
            // Warm is orange and cold is blue. The numbers are written on the picture as well.
            const warm = (c: number) => {
              const k = c / 37;
              return `rgb(${mix(35, 232, k)} ${mix(110, 120, k)} ${mix(160, 60, k)})`;
            };
            g.fillStyle = warm(sea);
            g.fillRect(x0, 0, half, 360);
            const f = g.createLinearGradient(x0, 0, skin, 0);
            f.addColorStop(0, warm(37));
            f.addColorStop(muscle / (muscle + wide), warm(temps[1]));
            f.addColorStop(1, warm(temps[2]));
            g.fillStyle = f;
            g.fillRect(x0, 0, muscle + wide, 360);
            g.strokeStyle = 'rgba(120,30,20,.35)';
            g.lineWidth = 3;
            for (let i = 0; i < 9; i++) {
              g.beginPath();
              g.moveTo(x0, 24 + i * 42);
              g.bezierCurveTo(x0 + 40, 10 + i * 42, x0 + 70, 40 + i * 42, x0 + muscle, 24 + i * 42);
              g.stroke();
            }
            if (side) {
              g.fillStyle = 'rgba(255,244,214,.55)';
              g.fillRect(x0 + muscle, 0, wide, 360);
              for (let i = 0; i < 90; i++) {
                g.strokeStyle = 'rgba(160,120,60,.35)';
                g.lineWidth = 1.4;
                g.beginPath();
                const px = x0 + muscle + noise(i) * wide;
                const py = noise(i + 200) * 360;
                if (a.what.full === 'feathers') {
                  g.moveTo(px, py);
                  g.quadraticCurveTo(px + 12, py + 5, px + 20, py + 18);
                } else g.arc(px, py, 5 + noise(i + 9) * 4, 0, Math.PI * 2);
                g.stroke();
              }
            }
            g.fillStyle = '#26363d';
            g.fillRect(skin - 4, 0, 6, 360);
            // Heat leaving. The number of dots is in step with the watts.
            const flow = (side ? kept : bare) / 507;
            const dots = Math.max(1, Math.round(46 * flow));
            for (let i = 0; i < dots; i++) {
              const p = (t * 0.22 + noise(i + side * 50)) % 1;
              const px = x0 + 12 + p * (half - 24);
              const py = 20 + noise(i * 3 + side) * 320 + Math.sin(t + i) * 5;
              g.fillStyle = `rgba(255,240,170,${along(
                [
                  [0, 0],
                  [0.1, 1],
                  [0.75, 1],
                  [1, 0],
                ],
                p,
              )})`;
              g.beginPath();
              g.arc(px, py, 6, 0, Math.PI * 2);
              g.fill();
              g.strokeStyle = '#7a3a08';
              g.lineWidth = 1.2;
              g.stroke();
            }
            tag(g, side ? w('with', { what }) : w('without'), x0 + half / 2, 26);
            tag(g, w('w', { n: num(side ? kept : bare) }), x0 + half / 2, 330, { size: 20 });
            tag(g, w('c', { n: 37 }), x0 + 38, 180, { size: 15 });
            tag(g, w('c', { n: sea }), x0 + half - 38, 180, { size: 15 });
          });
          g.fillStyle = '#fbf6ea';
          g.fillRect(half, 0, W - 2 * half, 360);
        }}
      />
      <Slider
        label={w('water')}
        min={0}
        max={25}
        step={1}
        value={sea}
        set={setSea}
        show={w('c', { n: sea })}
      />
      <Readings
        list={[
          [w('without'), w('w', { n: num(bare) })],
          [w('with', { what }), w('w', { n: num(kept) })],
          [w('thick'), w('mm', { n: a.mm })],
        ]}
      />
      <p className="note">{w('times', { what, n: num(bare / kept, bare / kept < 5 ? 1 : 0) })}</p>
      <div className="a-scroll">
        <table className="a-table">
          <caption>{`${w('table')}. ${w('loss')}`}</caption>
          <thead>
            <tr>
              <th>{w('name')}</th>
              <th>{w('without')}</th>
              <th>{w('with', { what: '…' })}</th>
            </tr>
          </thead>
          <tbody>
            {d.animals
              .filter((q) => seen.includes(q.id))
              .map((q) => (
                <tr key={q.id}>
                  <th>{say(q.name)}</th>
                  <td>{w('w', { n: num(bare) })}</td>
                  <td>{w('w', { n: num(loss(sea, q.mm / 1000 / q.k)) })}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      {seen.length > 2 && <Found notes={[...d.facts, d.model]} />}
    </>
  );
}

export default function F121({ data, finish }: ActivityProps) {
  const d = data as Data;
  return (
    <Predict ask={d.predict!.ask} options={d.predict!.options}>
      {(n) => <Test d={d} picked={n} finish={finish} />}
    </Predict>
  );
}

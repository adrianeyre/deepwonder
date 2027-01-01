import { useState } from 'react';
import { z } from 'zod';
import { say } from '../content';
import { plankton, type Plankton } from './a-plankton';
import { Found, Reply, along, noise, num, sea, tag, words, type Words } from './a-shared';
import {
  Button,
  Choice,
  Drawing,
  Good,
  Predict,
  Say,
  Slider,
  useMade,
  type ActivityProps,
  type Note,
  type Text,
} from './kit';

interface Kind {
  id: Plankton;
  name: Text;
  day: number;
  night: number;
  size: number;
}
interface Data extends Words {
  kinds: Kind[];
  made: Note;
  explain: Text;
}
type When = 'day' | 'night';
const Counts = z.record(z.string(), z.number().int().min(0).max(99));
const Saved = z.object({ day: Counts.optional(), night: Counts.optional() });
/** Depth of most of the migrating animals at each hour: down before dawn, and up after sunset. */
const DEPTHS = [
  [0, 30],
  [4, 40],
  [7, 380],
  [12, 420],
  [17, 380],
  [20, 40],
  [24, 30],
];

function Tow({ d, when, save }: { d: Data; when: When; save: (c: Record<string, number>) => void }) {
  const w = words(d);
  const [got, setGot] = useState<Record<string, number>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [right, setRight] = useState(false);
  const [back, setBack] = useState(false);
  // Each animal has its own place in the dish, in a loose grid so that none hides another.
  const places = d.kinds
    .flatMap((k, i) => Array.from({ length: k[when] }, (_, j) => ({ k, key: i * 31 + j })))
    .sort((a, b) => noise(a.key + 3) - noise(b.key + 3));
  const list = d.kinds
    .filter((k) => k[when])
    .map((k) => `${say(k.name)} ${k[when]}`)
    .join(', ');
  const check = () => {
    const off = d.kinds.find((k) => (got[k.id] ?? 0) !== k[when]);
    setRight(!off);
    setMsg(off ? w('again', { name: say(off.name) }) : w('right'));
  };
  return (
    <>
      <h3>{w('dish')}</h3>
      <Drawing
        label={back ? w('backDone') : w('picDish', { list })}
        height={400}
        draw={(g, t, W, H) => {
          g.fillStyle = when === 'day' ? '#dfeef0' : '#1c3440';
          g.fillRect(0, 0, W, H);
          g.fillStyle = 'rgba(0,0,0,.16)';
          g.beginPath();
          g.ellipse(W / 2 + 6, H / 2 + 12, 342, 186, 0, 0, Math.PI * 2);
          g.fill();
          const f = g.createRadialGradient(W / 2 - 80, H / 2 - 60, 30, W / 2, H / 2, 340);
          f.addColorStop(0, '#f7fdfc');
          f.addColorStop(1, '#bfdfe3');
          g.fillStyle = f;
          g.strokeStyle = '#7f9aa0';
          g.lineWidth = 7;
          g.beginPath();
          g.ellipse(W / 2, H / 2, 338, 184, 0, 0, Math.PI * 2);
          g.fill();
          g.stroke();
          if (back) return;
          // Rows across the dish, with fewer places in the short ones.
          const slots = [5, 8, 8, 5].flatMap((n, r) => Array.from({ length: n }, (_, c) => [r, c, n]));
          places.forEach(({ k, key }, i) => {
            const [r, c, n] = slots[places.length > 13 ? i : i * 2];
            const y = H / 2 + (r - 1.5) * 84 + (noise(key) - 0.5) * 16;
            const x =
              W / 2 +
              (c - (n - 1) / 2) * (n > 5 ? 78 : 88) +
              (noise(key + 40) - 0.5) * 10 +
              Math.sin(t * 0.5 + key) * 3;
            plankton(g, k.id, x, y, Math.min(k.size, 70), t + key, (noise(key + 7) - 0.5) * 1.2);
          });
        }}
      />
      {!back && (
        <div className="a-two">
          {d.kinds.map((k) => (
            <div key={k.id} className="entry">
              <Drawing
                label=""
                width={150}
                height={74}
                draw={(g, t) => {
                  g.fillStyle = '#eef7f6';
                  g.fillRect(0, 0, 150, 74);
                  plankton(g, k.id, 75, 37, k.id === 'krill' || k.id === 'arrow' ? 110 : 62, t);
                }}
              />
              <b>
                <Say text={k.name} />
              </b>{' '}
              <output aria-live="polite">{w('count', { n: got[k.id] ?? 0 })}</output>
              <div className="row">
                <Button
                  aria-label={`${say(k.name)}. ${w('less')}`}
                  disabled={right || !(got[k.id] ?? 0)}
                  onClick={() => setGot({ ...got, [k.id]: (got[k.id] ?? 0) - 1 })}
                >
                  −1
                </Button>
                <Button
                  aria-label={`${say(k.name)}. ${w('one')}`}
                  disabled={right || (got[k.id] ?? 0) > 29}
                  onClick={() => setGot({ ...got, [k.id]: (got[k.id] ?? 0) + 1 })}
                >
                  +1
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
      <p className="note" aria-live="polite">
        {back ? w('backDone') : (msg ?? w('dish'))}
      </p>
      {!right && (
        <Button kind="main" onClick={check}>
          {w('check')}
        </Button>
      )}
      {right && !back && (
        <Button
          kind="main"
          icon="down"
          onClick={() => {
            setBack(true);
            save(got);
          }}
        >
          {w('back')}
        </Button>
      )}
    </>
  );
}

function Rise({ d }: { d: Data }) {
  const w = words(d);
  const [hour, setHour] = useState(12);
  const deep = along(DEPTHS, hour);
  const light = along(
    [
      [0, 0.06],
      [5, 0.1],
      [8, 1],
      [16, 1],
      [19, 0.1],
      [24, 0.06],
    ],
    hour,
  );
  return (
    <>
      <Drawing
        label={w('picMove', { n: num(deep) })}
        height={360}
        draw={(g, t, W, H) => {
          const c = (a: number, b: number) => Math.round(a + (b - a) * light);
          g.fillStyle = `rgb(${c(12, 180)} ${c(24, 224)} ${c(48, 242)})`;
          g.fillRect(0, 0, W, 50);
          g.fillStyle = light > 0.5 ? '#ffd24d' : '#f3f1dc';
          g.beginPath();
          g.arc(610, 26, 15, 0, Math.PI * 2);
          g.fill();
          sea(g, 0, 50, W, H - 50, `rgb(${c(8, 110)} ${c(48, 205)} ${c(70, 222)})`, '#03141d');
          const y = (m: number) => 50 + (m / 500) * (H - 50);
          for (let i = 0; i < 34; i++) {
            const id = (['copepod', 'krill', 'arrow', 'copepod'] as const)[i % 4];
            const px = 30 + noise(i) * (W - 60) + Math.sin(t * 0.6 + i) * 8;
            plankton(
              g,
              id,
              px,
              y(Math.max(12, deep + (noise(i + 60) - 0.5) * 110)) + Math.sin(t + i) * 3,
              id === 'copepod' ? 24 : 34,
              t + i,
              0.2,
            );
          }
          for (let i = 0; i < 26; i++)
            plankton(g, 'round', 20 + noise(i + 300) * (W - 40), y(10 + noise(i + 400) * 60), 11, t);
          for (const m of [100, 200, 300, 400]) tag(g, w('m', { n: m }), 40, y(m), { size: 13 });
          tag(g, w('light'), W - 80, y(40), { size: 14 });
          tag(g, w('dark'), W - 80, y(470), { size: 14 });
        }}
      />
      <Slider
        label={w('showMove')}
        min={0}
        max={24}
        step={1}
        value={hour}
        set={setHour}
        show={w('hour', { n: String(hour % 24).padStart(2, '0') })}
      />
    </>
  );
}

export default function F145({ data, finish }: ActivityProps) {
  const d = data as Data;
  const w = words(d);
  const [log, setLog] = useMade('F145', Saved, {});
  const [when, setWhen] = useState<When>('day');
  const [towing, setTowing] = useState<When | null>(null);
  const both = !!log.day && !!log.night;
  const total = (c?: Record<string, number>) => (c ? d.kinds.reduce((n, k) => n + (c[k.id] ?? 0), 0) : null);
  return (
    <Predict ask={d.predict!.ask} options={d.predict!.options}>
      {(n) => (
        <>
          <Reply d={d} picked={n} />
          <Choice
            label={w('when')}
            value={when}
            set={(v) => {
              setWhen(v);
              setTowing(null);
            }}
            options={(['day', 'night'] as const).map((v) => ({ value: v, label: w(v) }))}
          />
          {towing ? (
            <Tow
              key={towing}
              d={d}
              when={towing}
              save={(c) => {
                setLog({ ...log, [towing]: c });
                if (log[towing === 'day' ? 'night' : 'day']) finish();
              }}
            />
          ) : (
            <>
              <Drawing
                label={w('picNet', { when: w(when) })}
                height={300}
                draw={(g, t, W, H) => {
                  const day = when === 'day';
                  const f = g.createLinearGradient(0, 0, 0, 90);
                  f.addColorStop(0, day ? '#8fd0ee' : '#0a1830');
                  f.addColorStop(1, day ? '#e6f5f8' : '#2b4260');
                  g.fillStyle = f;
                  g.fillRect(0, 0, W, 90);
                  g.fillStyle = day ? '#ffd24d' : '#f3f1dc';
                  g.beginPath();
                  g.arc(80, 38, 20, 0, Math.PI * 2);
                  g.fill();
                  if (!day)
                    for (let i = 0; i < 30; i++) g.fillRect(140 + noise(i) * 560, noise(i + 50) * 70, 2, 2);
                  sea(g, 0, 90, W, H - 90, day ? '#5bbfd3' : '#0d3b50', '#03161f');
                  const bob = Math.sin(t * 1.3) * 3;
                  g.fillStyle = '#b63d20';
                  g.beginPath();
                  g.moveTo(430, 70 + bob);
                  g.lineTo(610, 70 + bob);
                  g.quadraticCurveTo(596, 104 + bob, 574, 106 + bob);
                  g.lineTo(452, 106 + bob);
                  g.fill();
                  g.fillStyle = '#fbf6ea';
                  g.fillRect(488, 40 + bob, 66, 30);
                  g.fillStyle = '#0b6078';
                  g.fillRect(496, 47 + bob, 20, 13);
                  g.fillRect(526, 47 + bob, 20, 13);
                  g.strokeStyle = '#e9e2cf';
                  g.lineWidth = 2;
                  g.beginPath();
                  g.moveTo(440, 76 + bob);
                  g.lineTo(352, 138);
                  g.stroke();
                  g.beginPath();
                  g.ellipse(346, 142, 8, 28, 0, 0, Math.PI * 2);
                  g.stroke();
                  g.fillStyle = 'rgba(240,246,240,.35)';
                  g.beginPath();
                  g.moveTo(346, 114);
                  g.lineTo(196, 136 + bob);
                  g.lineTo(196, 150 + bob);
                  g.lineTo(346, 170);
                  g.fill();
                  g.stroke();
                  g.fillStyle = '#d9e8ea';
                  g.fillRect(176, 134 + bob, 22, 18);
                  for (let i = 0; i < 40; i++) {
                    const y = day ? 215 + noise(i + 9) * 70 : 112 + noise(i + 9) * 110;
                    plankton(
                      g,
                      'copepod',
                      ((noise(i) * W - t * 5 + 4000) % W) + 0,
                      y + Math.sin(t + i) * 3,
                      20,
                      t + i,
                    );
                  }
                }}
              />
              <Button kind="main" onClick={() => setTowing(when)}>
                {w('tow')}
              </Button>
            </>
          )}
          {(log.day || log.night) && (
            <div className="a-scroll">
              <table className="a-table">
                <caption>{w('log')}</caption>
                <thead>
                  <tr>
                    <th>{w('kind')}</th>
                    <th>{w('day')}</th>
                    <th>{w('night')}</th>
                  </tr>
                </thead>
                <tbody>
                  {d.kinds.map((k) => (
                    <tr key={k.id}>
                      <th>
                        <Say text={k.name} />
                      </th>
                      <td>{log.day ? (log.day[k.id] ?? 0) : w('none')}</td>
                      <td>{log.night ? (log.night[k.id] ?? 0) : w('none')}</td>
                    </tr>
                  ))}
                  <tr>
                    <th>{w('total')}</th>
                    <td>{total(log.day) ?? w('none')}</td>
                    <td>{total(log.night) ?? w('none')}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}
          {both && (
            <>
              <Good>
                <Say text={d.explain} />
              </Good>
              <Rise d={d} />
              <Found notes={[...d.facts, d.made]} />
            </>
          )}
        </>
      )}
    </Predict>
  );
}

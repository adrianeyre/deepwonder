import { useState } from 'react';
import {
  Ask,
  Cards,
  Line,
  blob,
  fill,
  sea,
  spot,
  usePictures,
  wave,
  type Note,
  type Quest,
  type Text,
} from './c-shared';
import { Face, type Look } from './c-people';
import { Button, Drawing, Good, Pic, Say, Slider, type ActivityProps } from './kit';
import { say } from '../content';
import { play } from '../audio/sound';

interface Job extends Look {
  id: string;
  name: Text;
  person: Text;
  who: Text;
  path: Note[];
}
type Words = Record<string, Text>;
interface Vet {
  parts: { id: string; name: Text; say: Text }[];
  plan: Quest;
}
interface Data {
  jobs: Job[];
  vet: Vet & Words;
  engineer: Words;
  ranger: { visitor: Quest } & Words;
}
const TURTLE = 34;

function VetDay({ w, done }: { w: Vet & Words; done: () => void }) {
  const [seen, setSeen] = useState<string[]>([]);
  const [kg, setKg] = useState(20);
  const checked = seen.length === w.parts.length;
  const level = kg === TURTLE;
  const pic = usePictures(['green-turtle']);
  const last = w.parts.find((p) => p.id === seen.at(-1));
  return (
    <>
      <p className="lead">
        <Say text={w.look} />
      </p>
      <div className="c-two">
        <Pic id="green-turtle" size={330} alt="" />
        <div>
          <ul className="options">
            {w.parts.map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  className={seen.includes(p.id) ? 'right' : ''}
                  onClick={() => setSeen([...seen.filter((x) => x !== p.id), p.id])}
                >
                  <Say text={p.name} />
                </button>
              </li>
            ))}
          </ul>
          <p aria-live="polite">{last && <Say text={last.say} />}</p>
          <small>
            <Say text={w.note} />
          </small>
        </div>
      </div>
      {checked && (
        <>
          <p className="lead">
            <Say text={w.weigh} />
          </p>
          <Drawing
            height={260}
            label={say(level ? w.level : kg < TURTLE ? w.heavy : w.light)}
            draw={(g, _s, W, H) => {
              fill(g, 0, 0, W, H, '#e6f1ee', '#cfe2dd');
              const turn = Math.max(-0.2, Math.min(0.2, (kg - TURTLE) * 0.014));
              g.fillStyle = '#22333b';
              g.fillRect(W / 2 - 7, 60, 14, H - 80);
              g.fillRect(W / 2 - 80, H - 26, 160, 12);
              const pan = (side: number) => {
                const x = W / 2 + side * 210 * Math.cos(turn);
                const y = 62 + side * 210 * Math.sin(turn);
                g.strokeStyle = '#22333b';
                g.lineWidth = 3;
                g.beginPath();
                g.moveTo(x, y);
                g.lineTo(x - 78, y + 104);
                g.moveTo(x, y);
                g.lineTo(x + 78, y + 104);
                g.stroke();
                g.fillStyle = '#b98a2f';
                g.beginPath();
                g.roundRect(x - 92, y + 102, 184, 12, 6);
                g.fill();
                if (side < 0) pic(g, 'green-turtle', x, y + 66, 150);
                else {
                  for (let i = 0; i < Math.ceil(kg / 5); i++) {
                    g.fillStyle = i % 2 ? '#7c8a90' : '#5d6b72';
                    g.beginPath();
                    g.roundRect(x - 62 + (i % 4) * 32, y + 78 - Math.floor(i / 4) * 26, 28, 24, 4);
                    g.fill();
                  }
                }
              };
              g.save();
              g.translate(W / 2, 62);
              g.rotate(turn);
              g.fillStyle = '#22333b';
              g.fillRect(-214, -6, 428, 12);
              g.restore();
              pan(-1);
              pan(1);
              blob(g, W / 2, 62, 13, 13, '#b98a2f');
            }}
          />
          <Slider label={say(w.weights)} value={kg} min={0} max={50} step={1} set={setKg} show={`${kg} kg`} />
          <p className="note" aria-live="polite">
            <Say text={level ? w.level : kg < TURTLE ? w.heavy : w.light} />
          </p>
          {level && <Ask q={w.plan} onDone={done} />}
        </>
      )}
    </>
  );
}

// Every push and pull is in newtons, for sea water of 1,025 kilograms in each cubic metre.
const G = 9.81;
const SEA = 1025;
const PARTS = { robot: [60, 0.04], foam: [1, 0.01], lead: [1, 1 / 11340], sampler: [5, 0.001] } as const;
function EngineerDay({ w, done }: { w: Words; done: () => void }) {
  const [foam, setFoam] = useState(0);
  const [lead, setLead] = useState(0);
  const [extra, setExtra] = useState(false);
  const use = [
    [1, PARTS.robot],
    [foam, PARTS.foam],
    [lead, PARTS.lead],
    [extra ? 1 : 0, PARTS.sampler],
  ] as const;
  const down = use.reduce((s, [k, p]) => s + k * p[0], 0) * G;
  const up = use.reduce((s, [k, p]) => s + k * p[1], 0) * SEA * G;
  const net = up - down;
  const level = Math.abs(net) < 6;
  return (
    <>
      <p>
        <Say text={w.sums} />
      </p>
      <div className="c-fit">
        <Drawing
          height={320}
          label={say(w.scene)}
          draw={(g, s, W, H) => {
            sea(g, s, W, H);
            fill(g, 0, H - 26, W, 26, '#cdb07a', '#a78a56');
            const y = Math.max(105, Math.min(H - 96, H / 2 - net * 0.7)) + Math.sin(s) * 3;
            const x = W / 2;
            g.fillStyle = '#ffd23f';
            g.beginPath();
            g.roundRect(x - 80, y - 34, 160, 62, 16);
            g.fill();
            g.strokeStyle = '#8a6400';
            g.lineWidth = 3;
            g.stroke();
            blob(g, x + 46, y - 4, 19, 19, '#0c2b38');
            blob(g, x + 41, y - 9, 6, 6, '#bfe6f2');
            g.fillStyle = '#22333b';
            g.fillRect(x - 118, y - 12, 38, 14);
            blob(g, x - 120, y - 5, 6, 8 + 16 * Math.abs(Math.sin(s * 3)), '#22333b');
            for (let i = 0; i < foam; i++) {
              g.fillStyle = '#ff8a5c';
              g.beginPath();
              g.roundRect(x - 78 + (i % 4) * 40, y - 56 - Math.floor(i / 4) * 21, 37, 19, 5);
              g.fill();
            }
            for (let i = 0; i < lead; i++) {
              g.fillStyle = '#4b5a61';
              g.fillRect(x - 78 + i * 20, y + 31, 16, 16);
            }
            if (extra) {
              g.fillStyle = '#dff3f7';
              g.beginPath();
              g.roundRect(x - 40, y - 24, 24, 42, 8);
              g.fill();
              g.stroke();
            }
            const arrow = (ax: number, dir: number, n: number, name: string) => {
              const l = n / 12;
              g.strokeStyle = '#fff';
              g.fillStyle = '#fff';
              g.lineWidth = 7;
              g.beginPath();
              g.moveTo(ax, H / 2);
              g.lineTo(ax, H / 2 + dir * l);
              g.stroke();
              g.beginPath();
              g.moveTo(ax - 13, H / 2 + dir * l);
              g.lineTo(ax + 13, H / 2 + dir * l);
              g.lineTo(ax, H / 2 + dir * (l + 17));
              g.fill();
              g.font = '700 17px Atkinson, sans-serif';
              g.textAlign = 'center';
              g.fillStyle = '#062a38';
              const tw = g.measureText(name).width + 16;
              g.fillRect(ax - tw / 2, H / 2 - 13, tw, 27);
              g.fillStyle = '#fff';
              g.fillText(name, ax, H / 2 + 6);
            };
            arrow(110, -1, up, `${Math.round(up)} N`);
            arrow(W - 110, 1, down, `${Math.round(down)} N`);
          }}
        />
      </div>
      <ul className="c-stats" aria-live="polite">
        <li>
          <Say text={w.up} />
          <b>{Math.round(up)} N</b>
        </li>
        <li>
          <Say text={w.down} />
          <b>{Math.round(down)} N</b>
        </li>
        <li>
          <b>
            <Say text={level ? w.level : net < 0 ? w.sinks : w.rises} />
          </b>
        </li>
      </ul>
      <Slider label={say(w.foam)} value={foam} min={0} max={8} step={1} set={setFoam} show={String(foam)} />
      <Slider label={say(w.lead)} value={lead} min={0} max={9} step={1} set={setLead} show={String(lead)} />
      {level && !extra && (
        <p className="note">
          <Say text={w.sampler} />{' '}
          <Button kind="main" onClick={() => setExtra(true)}>
            <Say text={w.add} />
          </Button>
        </p>
      )}
      {level && extra && (
        <Button
          kind="main"
          icon="tick"
          onClick={() => {
            play('right');
            done();
          }}
        >
          <Say text={w.good} />
        </Button>
      )}
    </>
  );
}

export const BEACHES = [4, 7, 5];
const WIDE = 720;
/** Where each seal lies across the beach, from left to right. */
export const sealsAt = (at: number, wide = WIDE) =>
  Array.from(
    { length: BEACHES[at] },
    (_, i) => 70 + ((wide - 140) * (i + 0.2 + 0.5 * spot(i + at * 9, 2))) / BEACHES[at],
  );
function RangerDay({ w, done }: { w: { visitor: Quest } & Words; done: () => void }) {
  const [at, setAt] = useState(0);
  const [wrong, setWrong] = useState(false);
  const pic = usePictures(['grey-seal']);
  const n = BEACHES[at];
  return (
    <>
      {n ? (
        <>
          <p className="eyebrow">
            <Say text={w.beach} /> {at + 1} / {BEACHES.length}
          </p>
          <Drawing
            height={300}
            // The seals in each third of the beach, so that they can also be counted by listening.
            label={`${say(w.scene)}. ${(['left', 'middle', 'right'] as const)
              .map(
                (k, i) =>
                  `${say(w[k])}: ${sealsAt(at).filter((x) => Math.floor((x / WIDE) * 3) === i).length}`,
              )
              .join('. ')}`}
            draw={(g, s, W, H) => {
              fill(g, 0, 0, W, H * 0.36, '#b5dcea', '#edf5f2');
              fill(g, 0, H * 0.32, W, H * 0.2, '#5aa7bb', '#9fd0d3');
              wave(g, H * 0.46, W, H, 5, s * 0.4, '#f3f8f6', 70);
              wave(g, H * 0.48, W, H, 5, s * 0.4, '#dfc88f', 70);
              for (let i = 0; i < 16; i++)
                blob(
                  g,
                  spot(i, at + 3) * W,
                  H * (0.56 + spot(i, at + 5) * 0.4),
                  26,
                  10,
                  i % 2 ? '#9aa08a' : '#bba877',
                );
              for (const [i, x] of sealsAt(at, W).entries()) {
                const y = H * (0.6 + 0.29 * spot(i + at * 9, 4));
                pic(g, 'grey-seal', x, y + Math.sin(s + i) * 0.8, 105, i % 2 === 0);
              }
            }}
          />
          <p className="lead">
            <Say text={w.ask} />
          </p>
          <div className="row c-row">
            {/* The right number is in a different place each time. */}
            {[0, 1, 2, 3]
              .map((i) => n - 1 - at + i)
              .map((k) => (
                <Button
                  key={k}
                  onClick={() => {
                    setWrong(k !== n);
                    play(k === n ? 'right' : 'hint');
                    if (k === n) setAt(at + 1);
                  }}
                >
                  {k}
                </Button>
              ))}
          </div>
          <p aria-live="polite">{wrong ? <Say text={w.again} /> : at > 0 && <Say text={w.good} />}</p>
        </>
      ) : (
        <>
          <ul className="c-stats">
            {BEACHES.map((b, i) => (
              <li key={i}>
                <Say text={w.beach} /> {i + 1}
                <b>{b}</b>
              </li>
            ))}
            <li>
              <Say text={w.total} />
              <b>{BEACHES.reduce((a, b) => a + b)}</b>
            </li>
          </ul>
          <Ask q={w.visitor} onDone={done} />
        </>
      )}
    </>
  );
}

export default function F88({ data, finish }: ActivityProps) {
  const d = data as unknown as Data & { choose: Text; pretend: Text; path: Text; done: Text };
  const [id, setId] = useState<string | null>(null);
  const [did, setDid] = useState<string[]>([]);
  const j = d.jobs.find((x) => x.id === id);
  const done = () => {
    if (id) setDid((x) => [...new Set([...x, id])]);
    finish();
  };
  return (
    <>
      <Cards
        items={d.jobs}
        value={id}
        set={setId}
        label={d.choose}
        seen={did}
        picture={(x) => <Face p={x} size={110} />}
      />
      {!j && (
        <p className="lead">
          <Say text={d.choose} />
        </p>
      )}
      {j && (
        <article key={j.id}>
          <p className="note">
            <b>
              <Say text={j.person} />:
            </b>{' '}
            <Say text={j.who} />
          </p>
          {j.id === 'vet' && <VetDay w={d.vet} done={done} />}
          {j.id === 'engineer' && <EngineerDay w={d.engineer} done={done} />}
          {j.id === 'ranger' && <RangerDay w={d.ranger} done={done} />}
          {did.includes(j.id) && (
            <Good>
              <Say text={d.done} />
            </Good>
          )}
          <h3>
            <Say text={d.path} />
          </h3>
          {j.path.map((n, i) => (
            <Line key={i} note={n} />
          ))}
        </article>
      )}
      <p>
        <small>
          <Say text={d.pretend} />
        </small>
      </p>
    </>
  );
}

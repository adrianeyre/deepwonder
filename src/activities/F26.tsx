import { useState } from 'react';
import { z } from 'zod';
import {
  Ask,
  Chart,
  Line,
  along,
  blob,
  num,
  sea,
  spot,
  usePictures,
  type Note,
  type Place,
  type Quest,
  type Text,
} from './c-shared';
import { Button, Drawing, Good, Say, Slider, useMade, type ActivityProps } from './kit';
import { play } from '../audio/sound';
import { say } from '../content';

interface Stop {
  at: number;
  place: Text;
  when: Note;
  /** The months, and how long real whales took. */
  timing: Note;
  game: 'net' | 'pace' | 'ask' | 'calf';
  title: Text;
  how?: Text;
  press?: Text;
  ready?: Text;
  well?: Note;
  ask?: Quest;
  speed?: Text;
  kmh?: Text;
  days?: Text;
}
interface Data {
  line: Place[];
  stops: Stop[];
  measured: Note;
}
const Shape = z.object({ at: z.number().int().min(0).max(4) });

export default function F26({ data, finish }: ActivityProps) {
  const d = data as Data & Record<string, Text>;
  const [saved, save] = useMade('F26', Shape, { at: 0 });
  const [n, setN] = useState(0);
  const [speed, setSpeed] = useState(10);
  const [ok, setOk] = useState(false);
  const pic = usePictures(['humpback-whale', 'krill']);
  const i = Math.min(saved.at, d.stops.length - 1);
  const s = d.stops[i];
  const past = d.line.slice(0, s.at + 1);
  const gone = along(past);
  const all = along(d.line);
  const over = saved.at >= d.stops.length;
  const go = (to: number) => {
    save({ at: to });
    setN(0);
    setOk(false);
    if (to === d.stops.length) finish();
  };
  const rings = 4;
  return (
    <div key={i}>
      <div className="c-two">
        <Chart
          box={[-115, -72, -38, 16]}
          line={d.line}
          past={past}
          label={say(d.map)}
          marks={d.stops.map((x, k) => ({
            at: d.line[x.at],
            here: k === i,
            done: k < saved.at,
            name: k === i ? say(x.place) : undefined,
          }))}
        />
        <div>
          <p className="eyebrow">
            <Say text={d.stop} /> {i + 1} / {d.stops.length}
          </p>
          <h3>
            <Say text={s.place} />
          </h3>
          <ul className="c-stats">
            <li>
              <Say text={d.total} />
              <b>
                {num(gone)} <Say text={d.km} />
              </b>
            </li>
            <li>
              <Say text={d.left} />
              <b>
                {num(all - gone)} <Say text={d.km} />
              </b>
            </li>
          </ul>
          <Line note={s.when} />
          <Line note={s.timing} />
          <p>
            <small>
              <Say text={d.saved} />
            </small>
          </p>
        </div>
      </div>
      {over ? (
        <Good>
          <p>
            <Say text={d.end} />
          </p>
          <Line note={d.measured} />
          <Button icon="again" onClick={() => go(0)}>
            <Say text={d.again} />
          </Button>
        </Good>
      ) : (
        <>
          <h3>
            <Say text={s.title} />
          </h3>
          {s.how && (
            <p>
              <Say text={s.how} />
            </p>
          )}
          {s.game === 'net' && (
            <Drawing
              label={say(s.how!)}
              height={360}
              draw={(g, t, w, h) => {
                sea(g, t, w, h, 0, '#3f8fa8', '#07364a');
                const r = 165 - n * 28;
                const up = ok;
                for (let k = 0; k < 60; k++) {
                  const a = spot(k) * 6.28 + t * 0.2;
                  const q = Math.sqrt(spot(k, 2)) * r * 0.85;
                  pic(
                    g,
                    'krill',
                    w / 2 + Math.cos(a) * q * 1.3,
                    h * 0.45 + Math.sin(a) * q * 0.7,
                    26,
                    k % 2 === 0,
                  );
                }
                for (let j = 0; j < n; j++)
                  for (let k = 0; k < 34; k++) {
                    const a = (k / 34) * 6.28 + j;
                    const q = 175 - j * 28;
                    blob(
                      g,
                      w / 2 + Math.cos(a) * q * 1.3,
                      h * 0.47 + Math.sin(a) * q * 0.72 - ((t * 9 + k * 7) % 14),
                      5,
                      5,
                      'rgba(255,255,255,0.75)',
                    );
                  }
                if (up) pic(g, 'humpback-whale', w / 2, h * 0.55, 420, false, -1.1);
                else pic(g, 'humpback-whale', w * 0.16 + Math.sin(t * 0.4) * 12, h * 0.84, 230);
              }}
            />
          )}
          {s.game === 'calf' && (
            <Drawing
              label={say(s.how!)}
              height={360}
              draw={(g, t, w, h) => {
                sea(g, t, w, h, 40, '#74d0dc', '#0d6d8a');
                const up = (n / 3) * 130;
                pic(g, 'humpback-whale', w * 0.46, h * 0.72 + Math.sin(t * 0.5) * 6, 440);
                pic(g, 'humpback-whale', w * 0.6, h * 0.62 - up + Math.sin(t * 0.8) * 4, 150);
                if (n >= 3)
                  for (let k = 0; k < 12; k++)
                    blob(
                      g,
                      w * 0.63 + Math.sin(k * 2) * 16,
                      58 - ((t * 20 + k * 6) % 44),
                      4,
                      5,
                      'rgba(255,255,255,0.85)',
                    );
              }}
            />
          )}
          {s.game === 'pace' && (
            <>
              <Slider
                label={say(s.speed!)}
                value={speed}
                min={5}
                max={20}
                step={1}
                set={setSpeed}
                show={`${speed} ${say(s.kmh!)}`}
              />
              <ul className="c-stats">
                <li>
                  <Say text={s.days!} />
                  <b>{num(all / (speed * 24))}</b>
                </li>
              </ul>
            </>
          )}
          {s.ask && <Ask q={s.ask} onDone={() => setOk(true)} />}
          {!s.ask && !ok && (
            <Button
              kind="main"
              onClick={() => {
                play('collect');
                const goal = s.game === 'net' ? rings : s.game === 'calf' ? 3 : 0;
                if (n + 1 > goal || (s.game === 'calf' && n + 1 >= goal)) setOk(true);
                setN(n + 1);
              }}
            >
              <Say text={s.game === 'net' && n >= rings ? s.ready! : s.press!} />
            </Button>
          )}
          <div aria-live="polite">
            {ok && s.well && (
              <Good>
                <Line note={s.well} />
              </Good>
            )}
          </div>
          {ok && (
            <Button kind="main" onClick={() => go(i + 1)}>
              <Say text={i + 1 === d.stops.length ? d.arrive : d.go} />
            </Button>
          )}
          <Line note={d.measured} />
        </>
      )}
    </div>
  );
}

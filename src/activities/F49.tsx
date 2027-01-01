import { useState } from 'react';
import {
  Ask,
  Cards,
  Line,
  blob,
  fill,
  usePictures,
  wave,
  type Note,
  type Quest,
  type Text,
} from './c-shared';
import { Button, Drawing, Good, Pic, Say, useCalm, type ActivityProps } from './kit';
import { say } from '../content';

interface Step {
  play: Quest;
  team: Text;
}
interface Call {
  id: string;
  name: Text;
  start: Text;
  calm: Text;
  steps: Step[];
  /** The whole visit in Calm Mode, when the animal is well. */
  gentle: Step[];
}
interface Data {
  calls: Call[];
  notes: Note[];
}
export default function F49({ data, finish }: ActivityProps) {
  const d = data as Data & Record<string, Text>;
  const calm = useCalm();
  const [id, setId] = useState<string | null>(null);
  const [at, setAt] = useState(0);
  const [ok, setOk] = useState(false);
  const [done, setDone] = useState<string[]>([]);
  const pic = usePictures(d.calls.map((c) => c.id));
  const c = d.calls.find((x) => x.id === id);
  const choose = (x: string | null) => {
    setId(x);
    setAt(0);
    setOk(false);
  };
  if (!c)
    return (
      <>
        {calm && (
          <p className="note">
            <Say text={d.calmOn} />
          </p>
        )}
        <h3>
          <Say text={d.choose} />
        </h3>
        <Cards
          items={d.calls}
          value={null}
          set={choose}
          label={d.choose}
          seen={done}
          picture={(x) => <Pic id={x.id} size={170} alt="" />}
        />
      </>
    );
  const steps = calm ? c.gentle : c.steps;
  const s = steps[at];
  const helpers = Math.min(3, at + (ok ? 1 : 0));
  return (
    <div key={`${c.id}${at}`}>
      <h3>
        <Say text={c.name} />
      </h3>
      <Drawing
        height={330}
        label={say(calm ? c.calm : c.start)}
        draw={(g, t, w, h) => {
          fill(g, 0, 0, w, h * 0.4, '#a9d3e4', '#e8f3f2');
          fill(g, 0, h * 0.34, w, h * 0.2, '#5fa9bd', '#a5d3d6');
          wave(g, h * 0.46 + Math.sin(t * 0.6) * 4, w, h, 5, t * 0.5, '#f7fbfa', 60);
          wave(g, h * 0.49 + Math.sin(t * 0.6) * 4, w, h, 5, t * 0.5, '#d8bd88', 60);
          wave(g, h * 0.72, w, h, 6, 1, '#e4cd9c', 120);
          // The space to keep, drawn as a dashed ring as well as a paler patch.
          g.setLineDash([12, 9]);
          g.lineWidth = 4;
          g.strokeStyle = '#0c2b38';
          g.beginPath();
          g.ellipse(w * 0.36, h * 0.7, 215, 88, 0, 0, 7);
          g.fillStyle = 'rgba(255,255,255,0.28)';
          g.fill();
          g.stroke();
          g.setLineDash([]);
          blob(g, w * 0.36, h * 0.82, 110, 12, 'rgba(80,60,30,0.25)');
          pic(g, c.id, w * 0.36, h * 0.68 + Math.sin(t * 1.1) * 1.5, 250);
          const person = (x: number, y: number, top: string, skin: string, k: number) => {
            blob(g, x, y + 4, 20, 5, 'rgba(80,60,30,0.3)');
            g.fillStyle = '#22333b';
            g.fillRect(x - 10, y - 38, 8, 40);
            g.fillRect(x + 2, y - 38, 8, 40);
            g.fillStyle = top;
            g.beginPath();
            g.roundRect(x - 15, y - 82, 30, 48, 10);
            g.fill();
            g.fillStyle = '#ffe07a';
            g.fillRect(x - 15, y - 62, 30, 6);
            blob(g, x, y - 95 + Math.sin(t + k) * 1, 12, 13, skin);
            blob(g, x, y - 102 + Math.sin(t + k) * 1, 13, 8, k % 2 ? '#1d1512' : '#c9372c');
          };
          person(w * 0.9, h * 0.92, '#0b6078', '#c08a5e', 0);
          for (let k = 0; k < helpers; k++)
            person(w * (0.72 + k * 0.055), h * 0.78, '#c2571a', ['#7a4a2c', '#e2b08c', '#a86f45'][k], k + 1);
        }}
      />
      {at === 0 && (
        <p className="lead">
          <Say text={calm ? c.calm : c.start} />
        </p>
      )}
      {s ? (
        <>
          <p className="eyebrow">
            <Say text={d.job} />
          </p>
          <Ask q={s.play} onDone={() => setOk(true)} />
          <div aria-live="polite">
            {ok && (
              <p>
                <b>
                  <Say text={d.team} />:
                </b>{' '}
                <Say text={s.team} />
              </p>
            )}
          </div>
          <Button
            kind="main"
            disabled={!ok}
            onClick={() => {
              setOk(false);
              setAt(at + 1);
              if (at + 1 === steps.length) {
                setDone((x) => [...new Set([...x, c.id])]);
                finish();
              }
            }}
          >
            <Say text={d.next} />
          </Button>
        </>
      ) : (
        <>
          <Good>
            <h3>
              <Say text={d.advice} />
            </h3>
            {d.notes.map((n, i) => (
              <Line key={i} note={n} />
            ))}
          </Good>
          <Button onClick={() => choose(null)}>
            <Say text={d.another} />
          </Button>
        </>
      )}
    </div>
  );
}

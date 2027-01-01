import { useEffect, useMemo, useRef, useState } from 'react';
import { Cards, Chart, Line, along, num, type Note, type Place, type Text } from './c-shared';
import { Button, Good, Pic, ReadButton, Say, Slider, type ActivityProps } from './kit';
import { say } from '../content';
import { play } from '../audio/sound';
import { prefersLessMotion } from '../game/store';

interface Animal {
  id: string;
  creature: string;
  name: Text;
  box: [number, number, number, number];
  from: string;
  points: [number, number, number][];
  story: Note[];
}
export default function F78({ data, finish }: ActivityProps) {
  const d = data as { animals: Animal[]; steps: Note[] } & Record<string, Text>;
  const [id, setId] = useState(d.animals[0].id);
  const [day, setDay] = useState(0);
  const [going, setGoing] = useState(false);
  const [linked, setLinked] = useState(1);
  const a = d.animals.find((x) => x.id === id)!;
  const last = a.points.at(-1)![0];
  const all = useMemo(() => a.points.map((p): Place => [p[1], p[2]]), [a]);
  const past = all.slice(0, a.points.filter((p) => p[0] <= day).length || 1);
  const end = day >= last;
  useEffect(() => {
    if (!going) return;
    const step = prefersLessMotion() ? 5 : 1;
    const t = setInterval(() => setDay((x) => Math.min(last, x + step)), prefersLessMotion() ? 700 : 90);
    return () => clearInterval(t);
  }, [going, last]);
  if (going && end) setGoing(false);
  const told = useRef(false);
  useEffect(() => {
    if (!end || told.current) return;
    told.current = true;
    finish();
  });
  const date = new Date(`${a.from.slice(0, 10)}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + Math.round(day));
  // The next step is always one of the steps not yet joined, shown in a steady mixed order.
  const rest = [2, 1, 3, 0].filter((i) => i >= linked);
  return (
    <>
      <Cards
        items={d.animals}
        value={id}
        label={d.choose}
        picture={(x) => <Pic id={x.creature} size={110} alt="" />}
        set={(x) => {
          setId(x);
          setDay(0);
          setGoing(false);
        }}
      />
      <p className="note">
        <Say text={d.live} /> <ReadButton small text={d.live} />
      </p>
      <div className="c-two">
        <Chart
          box={a.box}
          line={all}
          past={past}
          label={say(d.chart)}
          marks={[
            { at: all[0], name: say(d.start) },
            { at: past.at(-1)!, here: true },
          ]}
        />
        <div>
          <ul className="c-stats">
            <li>
              <Say text={d.date} />
              <b>
                {date.toLocaleDateString('en-GB', {
                  day: 'numeric',
                  month: 'long',
                  year: 'numeric',
                  timeZone: 'UTC',
                })}
              </b>
            </li>
            <li>
              <Say text={d.far} />
              <b>{num(along(past))} km</b>
            </li>
          </ul>
          <Slider
            label={say(d.day)}
            value={Math.round(day)}
            min={0}
            max={Math.ceil(last)}
            step={1}
            set={setDay}
            show={String(Math.round(day))}
          />
          <Button
            kind="main"
            icon={going ? 'pause' : 'play'}
            onClick={() => {
              if (end) setDay(0);
              setGoing(!going);
            }}
          >
            <Say text={going ? d.stop : d.go} />
          </Button>
          <Line note={a.story[0]} />
          {end && (
            <Good>
              <b>
                <Say text={d.end} />
              </b>
              <Line note={a.story[1]} />
            </Good>
          )}
          <small>
            <Say text={d.drawn} />
          </small>
        </div>
      </div>
      <h3>
        <Say text={d.how} />
      </h3>
      <ol aria-live="polite">
        {d.steps.slice(0, linked).map((s, i) => (
          <li key={i}>
            <Line note={s} />
          </li>
        ))}
      </ol>
      {linked < d.steps.length ? (
        <>
          <p className="lead">
            <Say text={d.join} />
          </p>
          <ul className="options">
            {rest.map((i) => (
              <li key={i}>
                <button
                  type="button"
                  onClick={() => {
                    play(i === linked ? 'right' : 'hint');
                    if (i === linked) setLinked(linked + 1);
                  }}
                >
                  <Say text={d.steps[i].text} />
                </button>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <Good>
          <Say text={d.linked} />
        </Good>
      )}
      <p>
        <small>
          <Say text={d.licence} />
        </small>
      </p>
    </>
  );
}

import { useState } from 'react';
import { Chart, Line, type Note, type Place, type Text } from './c-shared';
import { Button, Icon, Pic, ReadButton, Say, type ActivityProps } from './kit';
import { say } from '../content';

interface Entry extends Note {
  creature: string;
  at: Place;
  place: Text;
}
export default function F189({ data, finish }: ActivityProps) {
  const d = data as unknown as { months: { name: Text; list: Entry[] }[] } & Record<
    'pick' | 'now' | 'map' | 'tap' | 'always' | 'about',
    Text
  >;
  const [today] = useState(() => new Date().getMonth());
  const [m, setM] = useState(today);
  const [e, setE] = useState(0);
  const month = d.months[m];
  return (
    <>
      <p>
        <Say text={d.pick} />. <Say text={d.always} /> <ReadButton small text={[d.pick, d.always]} />
      </p>
      <ol className="c-months">
        {d.months.map((x, i) => (
          <li key={i}>
            <button
              type="button"
              aria-pressed={i === m}
              onClick={() => {
                setM(i);
                setE(0);
                finish();
              }}
            >
              <Say text={x.name} />
              {i === today && (
                <small>
                  <Icon name="flag" size={14} /> <Say text={d.now} />
                </small>
              )}
            </button>
          </li>
        ))}
      </ol>
      <h3>
        <Say text={month.name} />
      </h3>
      <Chart
        tall={48}
        label={say(d.map)}
        marks={month.list.map((x, i) => ({
          at: x.at,
          here: i === e,
          name: i === e ? say(x.place) : undefined,
        }))}
      />
      <p>
        <Say text={d.tap} />
      </p>
      <ul className="c-ends" aria-live="polite">
        {month.list.map((x, i) => (
          <li key={i} className={i === e ? 'note good' : 'note'}>
            <Button aria-pressed={i === e} onClick={() => setE(i)} icon="map">
              <Say text={x.place} />
            </Button>
            {x.creature && <Pic id={x.creature} size={150} />}
            <Line note={x} />
          </li>
        ))}
      </ul>
      <p>
        <small>
          <Say text={d.about} />
        </small>
      </p>
    </>
  );
}

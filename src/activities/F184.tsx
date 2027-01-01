import { useState } from 'react';
import { z } from 'zod';
import { Cards, Line, type Note, type Text } from './c-shared';
import { Button, Icon, Printable, ReadButton, Say, useMade, type ActivityProps } from './kit';
import { play } from '../audio/sound';
import { say } from '../content';

interface Idea {
  id: string;
  label: Text;
  date: string;
  note: Note;
}
interface Aisle {
  id: string;
  icon: Parameters<typeof Icon>[0]['name'];
  name: Text;
  ideas: Idea[];
}
const Shape = z.array(z.string());
export default function F184({ data, finish }: ActivityProps) {
  const d = data as unknown as { aisles: Aisle[]; name: string } & Record<
    'intro' | 'big' | 'choose' | 'date' | 'add' | 'added' | 'list' | 'empty' | 'what',
    Text
  >;
  const [at, setAt] = useState(d.aisles[0].id);
  const [list, setList] = useMade('F184', Shape, []);
  const a = d.aisles.find((x) => x.id === at)!;
  const chosen = d.aisles.flatMap((x) => x.ideas).filter((x) => list.includes(x.id));
  return (
    <>
      <p>
        <Say text={d.intro} /> <Say text={d.big} /> <ReadButton small text={[d.intro, d.big]} />
      </p>
      <Cards
        items={d.aisles}
        value={at}
        set={setAt}
        label={d.choose}
        seen={d.aisles.filter((x) => x.ideas.some((i) => list.includes(i.id))).map((x) => x.id)}
        picture={(x) => <Icon name={x.icon} size={40} />}
      />
      <ul className="c-path" key={at}>
        {a.ideas.map((i) => {
          const on = list.includes(i.id);
          return (
            <li key={i.id}>
              <h3>
                <Say text={i.label} />
              </h3>
              <Line note={i.note} />
              <p>
                <small>
                  <Say text={d.date} />: <b>{i.date}</b>
                </small>
              </p>
              <Button
                icon={on ? 'tick' : 'book'}
                aria-pressed={on}
                onClick={() => {
                  play('tap');
                  setList(on ? list.filter((x) => x !== i.id) : [...list, i.id]);
                  if (!on) finish();
                }}
              >
                <Say text={on ? d.added : d.add} />
              </Button>
            </li>
          );
        })}
      </ul>
      {chosen.length ? (
        <Printable name={d.name}>
          <h3>{say(d.list)}</h3>
          <ul className="c-ticks">
            {chosen.map((i) => (
              <li key={i.id}>☐ {say(i.label)}</li>
            ))}
          </ul>
        </Printable>
      ) : (
        <p className="note">
          <Say text={d.empty} />
        </p>
      )}
    </>
  );
}

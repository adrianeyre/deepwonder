import { useState } from 'react';
import { Ask, Cards, type Quest, type Text } from './c-shared';
import { Face, type Look } from './c-people';
import { ReadButton, Say, Source, type ActivityProps } from './kit';

interface Person extends Look {
  id: string;
  name: Text;
  job: Text;
  lines: { ask: Text; say: Text; source?: string }[];
  play: Quest;
}
export default function F64({ data, finish }: ActivityProps) {
  const d = data as { crew: Person[] } & Record<string, Text>;
  const [id, setId] = useState(d.crew[0].id);
  const [at, setAt] = useState(0);
  const [met, setMet] = useState<string[]>([]);
  const p = d.crew.find((c) => c.id === id)!;
  const l = p.lines[at];
  return (
    <>
      <Cards
        items={d.crew}
        value={id}
        label={d.choose}
        seen={met}
        picture={(c) => <Face p={c} size={96} />}
        set={(x) => {
          setId(x);
          setAt(0);
        }}
      />
      <article key={id}>
        <h3>
          <Say text={p.name} />, <Say text={p.job} />
        </h3>
        <div className="note" aria-live="polite">
          <b>
            <Say text={p.name} />:
          </b>{' '}
          <span className="lead">
            <Say text={l.say} />
          </span>{' '}
          <ReadButton small text={l.say} /> {l.source && <Source id={l.source} />}
        </div>
        <h4>
          <Say text={d.ask} />
        </h4>
        <ul className="options">
          {p.lines.map((x, i) => (
            <li key={i}>
              <button
                type="button"
                aria-pressed={i === at}
                className={i === at ? 'right' : ''}
                onClick={() => setAt(i)}
              >
                <Say text={x.ask} />
              </button>
            </li>
          ))}
        </ul>
        <h4>
          <Say text={d.tryIt} />
        </h4>
        <Ask
          q={p.play}
          onDone={() => {
            const now = [...new Set([...met, id])];
            setMet(now);
            if (now.length === d.crew.length) finish();
          }}
        />
      </article>
      <p>
        <small>
          <Say text={d.captions} /> <Say text={d.pretend} />
        </small>
      </p>
    </>
  );
}

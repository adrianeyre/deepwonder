import { useState } from 'react';
import { Cards, Line, type Note, type Text } from './c-shared';
import { Button, Icon, Rounds, Say, type ActivityProps, type Round } from './kit';

interface Person {
  id: string;
  name: Text;
  years: Text;
  from: Text;
  symbol: string;
  colour: string;
  facts: Note[];
}
interface Data {
  people: Person[];
  rounds: Round[];
}
const Badge = ({ p, size }: { p: Person; size: number }) => (
  <span
    aria-hidden="true"
    style={{
      background: `radial-gradient(circle at 35% 30%, #ffffff55, transparent 60%), ${p.colour}`,
      color: '#fff',
      width: size,
      height: size,
      borderRadius: '50%',
      display: 'grid',
      placeItems: 'center',
    }}
  >
    <Icon name={p.symbol} size={size * 0.5} />
  </span>
);
export default function F36({ data, finish }: ActivityProps) {
  const d = data as Data & Record<string, Text>;
  const [id, setId] = useState(d.people[0].id);
  const [seen, setSeen] = useState<string[]>([]);
  const [game, setGame] = useState(false);
  const p = d.people.find((x) => x.id === id)!;
  if (game)
    return (
      <>
        <h3>
          <Say text={d.match} />
        </h3>
        <Rounds list={d.rounds} finish={finish} />
        <p>
          <Button onClick={() => setGame(false)}>
            <Say text={d.back} />
          </Button>
        </p>
      </>
    );
  return (
    <>
      <p className="eyebrow">
        <Say text={d.order} />
      </p>
      <Cards
        items={d.people}
        value={id}
        set={(x) => {
          setId(x);
          setSeen((s) => [...new Set([...s, x])]);
        }}
        label={d.choose}
        seen={seen}
        picture={(x) => <Badge p={x} size={54} />}
      />
      <article className="c-page" aria-live="polite" style={{ borderLeftColor: p.colour }}>
        <h3>
          <Say text={p.name} />
        </h3>
        <p>
          <Say text={p.years} />. <Say text={p.from} />.
        </p>
        {p.facts.map((f, i) => (
          <Line key={i} note={f} />
        ))}
      </article>
      <p className="note">
        <Say text={d.note} />
      </p>
      <Button kind="main" icon="star" onClick={() => setGame(true)}>
        <Say text={d.open} />
      </Button>
    </>
  );
}

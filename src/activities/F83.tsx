import { useMemo, useState } from 'react';
import { play } from '../audio/sound';
import { creature, say } from '../content';
import { Cards, FEATURES, card, useSeed } from './b-shared';
import {
  Button,
  Good,
  Pic,
  ReadButton,
  Say,
  shuffled,
  useScanned,
  type ActivityProps,
  type Text,
} from './kit';

interface Prop {
  id: string;
  ask: Text;
  yes: Text;
  no: Text;
}
type Data = Record<
  | 'how'
  | 'need'
  | 'questions'
  | 'left'
  | 'guess'
  | 'yes'
  | 'no'
  | 'wrong'
  | 'found'
  | 'mattered'
  | 'ruled'
  | 'none'
  | 'again'
  | 'first',
  Text
> & { props: Prop[] };

export default function F83({ data, finish }: ActivityProps) {
  const d = data as Data;
  const scanned = useScanned();
  const [seed, again] = useSeed();
  const pool = useMemo(
    () =>
      shuffled(
        scanned.filter((id) => creature(id)),
        seed,
      ).slice(0, 16),
    [scanned, seed],
  );
  const [asked, setAsked] = useState<string[]>([]);
  const [wrong, setWrong] = useState<string[]>([]);
  const [won, setWon] = useState(false);
  if (pool.length < 4)
    return (
      <p className="note">
        <Say text={d.need} /> <ReadButton small text={d.need} />
      </p>
    );
  const mystery = creature(pool[seed % pool.length]);
  // Each question keeps only the Creatures whose answer matches.
  const fits = (questions: string[]) =>
    pool.filter((id) => questions.every((q) => FEATURES[q](creature(id)) === FEATURES[q](mystery)));
  const log = asked.map((q, i) => ({
    prop: d.props.find((p) => p.id === q)!,
    yes: FEATURES[q](mystery),
    out: fits(asked.slice(0, i)).length - fits(asked.slice(0, i + 1)).length,
  }));
  const left = fits(asked).filter((id) => !wrong.includes(id));
  const last = log.at(-1);
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <div aria-live="polite">
        {won ? (
          <Good>
            <h3>
              <Say text={d.found} /> {mystery.name}
            </h3>
            <Pic id={mystery.id} size={260} />
            <p>
              <Say text={mystery.look} /> <ReadButton small text={mystery.look} />
            </p>
            <h3>
              <Say text={d.mattered} />
            </h3>
            {log.length === 0 && (
              <p>
                <Say text={d.first} />
              </p>
            )}
            <ul>
              {log.map((l) => (
                <li key={l.prop.id}>
                  <Say text={l.yes ? l.prop.yes : l.prop.no} />{' '}
                  <b>
                    {l.out ? (
                      <>
                        {l.out} <Say text={d.ruled} />
                      </>
                    ) : (
                      <Say text={d.none} />
                    )}
                  </b>
                </li>
              ))}
            </ul>
            <Button
              icon="again"
              onClick={() => {
                again();
                setAsked([]);
                setWrong([]);
                setWon(false);
              }}
            >
              <Say text={d.again} />
            </Button>
          </Good>
        ) : (
          last && (
            <p className="note">
              <b>
                <Say text={last.yes ? d.yes : d.no} />
              </b>{' '}
              <Say text={last.yes ? last.prop.yes : last.prop.no} /> {last.out} <Say text={d.ruled} />.{' '}
              <ReadButton small text={last.yes ? last.prop.yes : last.prop.no} />
            </p>
          )
        )}
        {!won && wrong.length > 0 && (
          <p className="note">
            {creature(wrong.at(-1)!).name}: <Say text={d.wrong} />
          </p>
        )}
      </div>
      {!won && (
        <>
          <h3>
            <Say text={d.left} />: {left.length}
          </h3>
          <p>
            <Say text={d.guess} />
          </p>
          <Cards
            list={pool.filter((id) => left.includes(id)).map(card)}
            onPick={(id) => {
              if (id === mystery.id) {
                setWon(true);
                play('right');
                finish();
              } else {
                setWrong([...wrong, id]);
                play('hint');
              }
            }}
          />
          <h3>
            <Say text={d.questions} />
          </h3>
          <ul className="b-list">
            {d.props
              .filter((p) => !asked.includes(p.id))
              .map((p) => (
                <li key={p.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setAsked([...asked, p.id]);
                      play('tap');
                    }}
                  >
                    {say(p.ask)}
                  </button>
                </li>
              ))}
          </ul>
        </>
      )}
    </>
  );
}

import { useMemo, useState } from 'react';
import { play } from '../audio/sound';
import { creature } from '../content';
import { Cards, FEATURES, card, useSeed } from './b-shared';
import { Button, Good, ReadButton, Say, shuffled, useScanned, type ActivityProps, type Text } from './kit';

type Data = Record<'how' | 'need' | 'also' | 'hint' | 'look' | 'next', Text> &
  Record<'hints' | 'only' | 'not', Record<string, Text>>;
interface Four {
  ids: string[];
  odd: string;
  prop: string;
  has: boolean;
}
/** Finds groups of four from the Creatures that the Player has Scanned, where three share something. */
function deal(scanned: string[], seed: number, d: Data): Four | null {
  const pool = shuffled(
    scanned.filter((id) => creature(id)),
    seed,
  );
  for (const prop of shuffled(Object.keys(FEATURES), seed + 11)) {
    if (!d.only[prop] || !d.not[prop]) continue;
    const yes = pool.filter((id) => FEATURES[prop](creature(id)));
    const no = pool.filter((id) => !FEATURES[prop](creature(id)));
    const made =
      yes.length >= 3 && no.length
        ? { three: yes, one: no[0], has: false }
        : no.length >= 3 && yes.length
          ? { three: no, one: yes[0], has: true }
          : null;
    if (made)
      return {
        ids: shuffled([made.one, ...made.three.slice(0, 3)], seed + 5),
        odd: made.one,
        prop,
        has: made.has,
      };
  }
  return null;
}
/** Any other single thing that also sets this one apart from the other three. */
function reason(four: Four, id: string): { prop: string; has: boolean } | null {
  if (id === four.odd) return four;
  for (const prop of Object.keys(FEATURES)) {
    const has = FEATURES[prop](creature(id));
    if (four.ids.every((x) => x === id || FEATURES[prop](creature(x)) !== has)) return { prop, has };
  }
  return null;
}
export default function F155({ data, finish }: ActivityProps) {
  const d = data as Data;
  const scanned = useScanned();
  const [seed, next] = useSeed();
  const four = useMemo(() => deal(scanned, seed, d), [scanned, seed, d]);
  const [tried, setTried] = useState<string[]>([]);
  const [pick, setPick] = useState<string | null>(null);
  const [hint, setHint] = useState(false);
  if (!four)
    return (
      <p className="note">
        <Say text={d.need} /> <ReadButton small text={d.need} />
      </p>
    );
  const found = pick ? reason(four, pick) : null;
  const why = found && (found.has ? d.only : d.not)[found.prop];
  return (
    <>
      <p className="lead">
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Cards
        list={four.ids.map(card)}
        tried={tried}
        right={pick}
        onPick={(id) => {
          if (reason(four, id)) {
            setPick(id);
            play('right');
            finish();
          } else {
            setTried([...tried, id]);
            setHint(true);
            play('hint');
          }
        }}
      />
      <div aria-live="polite">
        {why && (
          <Good>
            <b>{creature(pick!).name}</b> {pick !== four.odd && <Say text={d.also} />} <Say text={why} />{' '}
            <ReadButton small text={why} />
          </Good>
        )}
        {!pick && tried.length > 0 && (
          <p className="note">
            <Say text={d.look} />
          </p>
        )}
        {!pick && hint && (
          <p className="note">
            <Say text={d.hints[four.prop]} /> <ReadButton small text={d.hints[four.prop]} />
          </p>
        )}
      </div>
      {pick ? (
        <Button
          kind="main"
          onClick={() => {
            next();
            setTried([]);
            setPick(null);
            setHint(false);
          }}
        >
          <Say text={d.next} />
        </Button>
      ) : (
        !hint && (
          <Button onClick={() => setHint(true)}>
            <Say text={d.hint} />
          </Button>
        )
      )}
    </>
  );
}

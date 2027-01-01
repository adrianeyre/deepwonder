import { useMemo, useState } from 'react';
import { play } from '../audio/sound';
import { captain } from '../audio/speech';
import { CREATURES, creature, say, site } from '../content';
import { Cards, card, useSeed } from './b-shared';
import {
  Button,
  Good,
  Pic,
  ReadButton,
  Say,
  Toggle,
  shuffled,
  useScanned,
  type ActivityProps,
  type Text,
} from './kit';

type Data = Record<
  'how' | 'need' | 'everyone' | 'everyoneNote' | 'clue' | 'site' | 'hint' | 'shadow' | 'no' | 'next',
  Text
> & { clues: Record<string, Text> };

export default function F153({ data, finish }: ActivityProps) {
  const d = data as Data;
  const scanned = useScanned();
  const [every, setEvery] = useState(false);
  const [seed, again] = useSeed();
  const [tried, setTried] = useState<string[]>([]);
  const [won, setWon] = useState(false);
  const [hints, setHints] = useState(0);
  const pool = every ? CREATURES.map((c) => c.id) : scanned.filter((id) => creature(id));
  const four = useMemo(() => {
    // Only Creatures with a shape that can really be told apart are asked about.
    const ask = shuffled(
      pool.filter((id) => d.clues[id]),
      seed,
    )[0];
    if (!ask || pool.length < 4) return null;
    const odd = shuffled(
      pool.filter((id) => id !== ask && creature(id).group !== creature(ask).group),
      seed + 3,
    );
    const like = shuffled(
      pool.filter((id) => id !== ask && creature(id).group === creature(ask).group),
      seed + 4,
    ).slice(0, 1);
    const three = [
      ...like,
      ...odd,
      ...pool.filter((id) => id !== ask && !like.includes(id) && !odd.includes(id)),
    ].slice(0, 3);
    return { ask, list: shuffled([ask, ...three], seed + 9) };
    // oxlint-disable-next-line react/exhaustive-deps
  }, [every, scanned, seed, d]);
  const deal = () => {
    again();
    setTried([]);
    setWon(false);
    setHints(0);
  };
  const all = (
    <Toggle
      label={say(d.everyone)}
      note={say(d.everyoneNote)}
      on={every}
      set={(v) => {
        setEvery(v);
        deal();
      }}
    />
  );
  if (!four)
    return (
      <>
        <p className="note">
          <Say text={d.need} /> <ReadButton small text={d.need} />
        </p>
        {all}
      </>
    );
  const c = creature(four.ask);
  return (
    <>
      <p className="lead">
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <div
        className="b-xray"
        style={{
          display: 'grid',
          placeItems: 'center',
          background: 'radial-gradient(#d8f3f9,#6fb7cb)',
          maxWidth: '36rem',
        }}
      >
        <Pic id={c.id} shadow={!won} size={380} alt={won ? c.name : say(d.shadow)} />
      </div>
      <Cards
        list={four.list.map((id) => (won ? card(id) : { id, name: creature(id).name }))}
        tried={tried}
        right={won ? c.id : null}
        onPick={(id) => {
          if (id === c.id) {
            setWon(true);
            play('right');
            captain(d.clues[c.id], true);
            finish();
          } else {
            setTried([...tried, id]);
            setHints(Math.max(1, hints));
            play('hint');
          }
        }}
      />
      <div aria-live="polite">
        {!won && tried.length > 0 && (
          <p className="note">
            <Say text={d.no} />
          </p>
        )}
        {!won && hints > 0 && (
          <p className="note">
            <Say text={d.site} /> <b>{site(c.site).name}</b>
          </p>
        )}
        {!won && hints > 1 && (
          <p className="note">
            <Say text={c.look} /> <ReadButton small text={c.look} />
          </p>
        )}
        {won && (
          <Good>
            <b>{c.name}</b>
            <p>
              <b>
                <Say text={d.clue} />:
              </b>{' '}
              <Say text={d.clues[c.id]} /> <ReadButton small text={d.clues[c.id]} />
            </p>
          </Good>
        )}
      </div>
      {won ? (
        <Button kind="main" onClick={deal}>
          <Say text={d.next} />
        </Button>
      ) : (
        hints < 2 && (
          <Button onClick={() => setHints(hints + 1)}>
            <Say text={d.hint} />
          </Button>
        )
      )}
      {all}
    </>
  );
}

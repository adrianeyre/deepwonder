import { useMemo, useState } from 'react';
import { captain } from '../audio/speech';
import { play } from '../audio/sound';
import { say, t } from '../content';
import { Cards, SOUNDS, card, soundOf, useSeed } from './b-shared';
import { Button, Call, Good, ReadButton, Say, Source, shuffled, type ActivityProps, type Text } from './kit';

interface Data {
  how: Text;
  again: Text;
  key: Text;
  note: Text;
  play: Text;
  fresh: Text;
  calls: Record<string, { hint: Text; why: Text; source: string }>;
}
export default function F35({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [seed, again] = useSeed();
  const [at, setAt] = useState(0);
  const [tried, setTried] = useState<string[]>([]);
  const [hint, setHint] = useState(false);
  const [right, setRight] = useState<string | null>(null);
  const rounds = useMemo(() => {
    const ids = shuffled(
      Object.keys(d.calls).filter((id) => SOUNDS.some((s) => s.file === `${id}.mp3`)),
      seed,
    );
    return ids.slice(0, 6).map((id, i) => ({
      id,
      options: shuffled(
        [
          id,
          ...shuffled(
            ids.filter((x) => x !== id),
            seed + i,
          ).slice(0, 3),
        ],
        seed + i * 7,
      ),
    }));
  }, [seed, d]);
  const r = rounds[at];
  const reset = () => {
    setTried([]);
    setHint(false);
    setRight(null);
  };
  if (!r)
    return (
      <Good>
        <p>{t('allDone')}</p>
        <p>
          <Say text={d.note} />
        </p>
        <Button
          icon="again"
          onClick={() => {
            again();
            setAt(0);
            reset();
          }}
        >
          <Say text={d.fresh} />
        </Button>
      </Good>
    );
  const c = d.calls[r.id];
  const s = soundOf(`${r.id}.mp3`);
  return (
    <>
      <p className="eyebrow">{t('roundOf', { n: at + 1, all: rounds.length })}</p>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <div className="b-two">
        <Call key={r.id} file={s.file} label={say(d.play)} drawn />
        <p>
          <Say text={d.again} /> <Say text={d.key} /> <ReadButton small text={[d.again, d.key]} />
        </p>
      </div>
      <Cards
        list={r.options.map(card)}
        tried={tried}
        right={right}
        onPick={(id) => {
          if (id === r.id) {
            setRight(id);
            play('right');
            captain(c.why, true);
          } else {
            setTried([...tried, id]);
            setHint(true);
            play('hint');
          }
        }}
      />
      <div aria-live="polite">
        {hint && !right && (
          <p className="note">
            <Say text={s.what} /> <Say text={c.hint} />{' '}
            <ReadButton small text={[s.what, c.hint]} pack="sounds" />
          </p>
        )}
        {right && (
          <Good>
            <Say text={c.why} /> <ReadButton small text={c.why} /> <Source id={c.source} />{' '}
            <Source id={s.source} />
          </Good>
        )}
      </div>
      <div className="row">
        {right ? (
          <Button
            kind="main"
            onClick={() => {
              if (at + 1 === rounds.length) finish();
              setAt(at + 1);
              reset();
            }}
          >
            {t('next')}
          </Button>
        ) : (
          !hint && <Button onClick={() => setHint(true)}>{t('hint')}</Button>
        )}
      </div>
      <p>
        <small>
          <Say text={d.note} />
        </small>
      </p>
    </>
  );
}

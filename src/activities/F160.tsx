import { useState } from 'react';
import { play, playRecording } from '../audio/sound';
import { say } from '../content';
import { Pattern, SOUNDS, soundOf, useSeed } from './b-shared';
import {
  Button,
  Choice,
  Good,
  Icon,
  Pic,
  ReadButton,
  Say,
  Source,
  shuffled,
  type ActivityProps,
  type Text,
} from './kit';

type Data = Record<
  | 'how'
  | 'size'
  | 'pairs'
  | 'card'
  | 'closed'
  | 'found'
  | 'same'
  | 'diff'
  | 'hear'
  | 'done'
  | 'again'
  | 'quiet'
  | 'turned',
  Text
>;

export default function F160({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [size, setSize] = useState(4);
  const [seed, next] = useSeed();
  const [open, setOpen] = useState<number[]>([]);
  const [got, setGot] = useState<string[]>([]);
  // Two humpback recordings sound much alike, so only one is dealt. Ice and rain are not animals.
  const files = shuffled(
    SOUNDS.filter((s) => s.creature && s.file !== 'humpback-whale-2.mp3').map((s) => s.file),
    seed,
  ).slice(0, size);
  const cards = shuffled([...files, ...files], seed + 17);
  const two = open.length === 2;
  const same = two && cards[open[0]] === cards[open[1]];
  const last = same ? soundOf(cards[open[0]]) : null;
  const deal = (n = size) => {
    setSize(n);
    next();
    setOpen([]);
    setGot([]);
  };
  const turn = (i: number) => {
    const file = cards[i];
    if (got.includes(file) || (open.includes(i) && !two)) {
      void playRecording(file);
      return;
    }
    const now = two ? [i] : [...open, i];
    setOpen(now);
    void playRecording(file);
    if (now.length === 2 && cards[now[0]] === file) {
      setGot([...got, file]);
      play('collect');
      if (got.length + 1 === size) finish();
    }
  };
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} /> <Say text={d.quiet} />
      </p>
      <Choice
        label={say(d.size)}
        value={size}
        options={[4, 6, 8].map((n) => ({ value: n, label: `${n} ${say(d.pairs)}` }))}
        set={deal}
      />
      <div aria-live="polite" style={{ minHeight: '4.5rem' }}>
        {last && (
          <Good>
            <b>
              <Say text={d.same} /> <Say text={last.name} />
            </b>{' '}
            <Say text={last.what} /> <ReadButton small text={last.what} /> <Source id={last.source} />
          </Good>
        )}
        {two && !same && (
          <p className="note">
            <Say text={d.diff} />
          </p>
        )}
      </div>
      <ul
        className="b-cards"
        style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(min(46%, 9.5rem), 1fr))' }}
      >
        {cards.map((file, i) => {
          const done = got.includes(file);
          const up = done || open.includes(i);
          const s = soundOf(file);
          return (
            <li key={i}>
              <button
                type="button"
                className={done ? 'right' : ''}
                style={{
                  minHeight: 132,
                  background: up ? undefined : 'radial-gradient(circle at 50% 40%, #1a7590, #0b3d50)',
                  color: up ? undefined : '#fff',
                }}
                onClick={() => turn(i)}
              >
                <span className="visually-hidden">{`${say(d.card)} ${i + 1}, ${say(done ? d.found : up ? d.turned : d.closed)}. `}</span>
                {up ? (
                  <>
                    <Pattern
                      file={file}
                      label={done ? say(s.name) : `${say(d.card)} ${i + 1}`}
                      width={240}
                      height={90}
                    />
                    {done ? (
                      <span>
                        <Icon name="tick" size={18} /> <Say text={s.name} />
                      </span>
                    ) : (
                      <span>
                        <Icon name="play" size={18} /> <Say text={d.hear} />
                      </span>
                    )}
                    {done && s.creature && <Pic id={s.creature} size={70} alt="" />}
                  </>
                ) : (
                  <span aria-hidden="true" style={{ fontSize: '1.6rem' }}>
                    <Icon name="sonar" size={44} />
                    <br />
                    {i + 1}
                  </span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
      {got.length === size && (
        <Good>
          <Say text={d.done} />
        </Good>
      )}
      <Button icon="again" onClick={() => deal()}>
        <Say text={d.again} />
      </Button>
    </>
  );
}

import { useEffect, useState } from 'react';
import { play, playRecording, recording } from '../audio/sound';
import { creature, say } from '../content';
import { Cards, Pattern, card, soundOf, type Card } from './b-shared';
import {
  Button,
  Choice,
  Good,
  Pic,
  ReadButton,
  Say,
  Source,
  shuffled,
  type ActivityProps,
  type Text,
} from './kit';

interface Post {
  name: Text;
  calls: { file: string; at: number; hint: Text }[];
  others: string[];
}
type Data = Record<
  | 'how'
  | 'posts'
  | 'left'
  | 'right'
  | 'facing'
  | 'dial'
  | 'bars'
  | 'play'
  | 'who'
  | 'hint'
  | 'cut'
  | 'wrong'
  | 'log'
  | 'nobody'
  | 'known'
  | 'all'
  | 'real',
  Text
> & { dirs: Text[]; strength: Text[]; list: Post[] };
const apart = (a: number, b: number) => Math.min((a - b + 8) % 8, (b - a + 8) % 8);

/** Animals that have a recording but no Creature page, drawn simply. */
function Drawn({ id }: { id: string }) {
  const eye = (x: number, y: number) => <circle cx={x} cy={y} r="2.6" fill="#10171a" />;
  return (
    <>
      {id === 'minke-whale' && (
        <>
          <path
            d="M8 50 Q34 34 74 34 Q82 33 86 27 L90 35 Q108 38 124 42 L134 34 L132 44 L137 52 L124 48 Q92 64 54 64 Q22 64 8 50z"
            fill="#4a565d"
            stroke="#20282c"
          />
          <path d="M10 52 Q34 56 60 54 Q90 54 116 48 Q88 64 54 64 Q22 64 10 52z" fill="#e9eef0" />
          <path d="M46 56 l22 14 l4 -5 l-14 -11z" fill="#4a565d" stroke="#20282c" />
          <path d="M53 61 l9 5 l5 -4 l-8 -5z" fill="#fff" />
          {eye(33, 49)}
        </>
      )}
      {id === 'harbour-seal' && (
        <>
          <path
            d="M10 48 Q12 34 26 34 Q36 34 42 42 Q74 30 108 50 L132 44 L126 54 L134 62 L108 60 Q70 74 38 64 Q12 64 10 48z"
            fill="#a3a59b"
            stroke="#4a4c45"
          />
          <path d="M48 62 l14 14 l8 -4 l-8 -12z" fill="#8a8c82" stroke="#4a4c45" />
          {[56, 66, 76, 86, 96, 62, 80, 91].map((x, i) => (
            <circle key={x} cx={x} cy={i > 4 ? 56 : 46 + (i % 2) * 3} r="2" fill="#5c5e56" />
          ))}
          {eye(22, 45)}
          <ellipse cx="11" cy="48" rx="2.6" ry="2" fill="#10171a" />
          <path d="M14 52 l-10 3 M14 54 l-8 6" stroke="#4a4c45" fill="none" />
        </>
      )}
      {id === 'toadfish' && (
        <>
          <path
            d="M8 52 Q12 30 40 30 Q70 32 108 44 Q124 38 132 48 Q132 58 108 58 Q72 74 36 72 Q12 70 8 52z"
            fill="#9a7a45"
            stroke="#4b3717"
          />
          <path
            d="M46 31 Q74 16 108 44 L98 44 Q70 32 46 34z M52 70 Q80 78 106 58 L96 60z"
            fill="#c09a58"
            stroke="#4b3717"
          />
          <path d="M34 54 q20 -8 22 8 q-8 14 -22 6z" fill="#c09a58" stroke="#4b3717" />
          {[62, 78, 94].map((x) => (
            <path
              key={x}
              d={`M${x} 38 q-5 12 0 24`}
              stroke="#5e441c"
              strokeWidth="5"
              opacity="0.6"
              fill="none"
            />
          ))}
          <path d="M9 56 Q20 60 34 52" stroke="#33240c" strokeWidth="2.4" fill="none" />
          <path d="M12 60 l-3 6 M18 63 l-2 7 M25 64 l0 7" stroke="#4b3717" strokeWidth="2" />
          <circle cx="27" cy="40" r="6" fill="#f0dca0" stroke="#4b3717" />
          {eye(27, 40)}
        </>
      )}
      {id === 'snapping-shrimp' && (
        <>
          <path
            d="M52 36 Q86 24 108 46 Q118 58 128 70 L112 72 Q100 56 84 58 L54 56z"
            fill="#cf7a45"
            stroke="#6b2f10"
          />
          <path d="M74 32 l-3 25 M88 32 l-3 25 M101 40 l-9 18" stroke="#6b2f10" fill="none" />
          <path d="M50 52 L28 60 Q8 62 6 48 Q12 38 30 44 L52 46z" fill="#e2945c" stroke="#6b2f10" />
          <path d="M7 48 L26 52" stroke="#6b2f10" strokeWidth="2" />
          <path
            d="M60 58 l-6 16 M70 58 l-3 17 M80 58 l1 16 M54 38 Q30 14 8 16 M54 38 Q36 24 22 26"
            stroke="#8d451b"
            strokeWidth="2"
            fill="none"
          />
          {eye(55, 41)}
        </>
      )}
    </>
  );
}
const keyOf = (file: string) => soundOf(file).creature ?? file.replace('.mp3', '');
const face = (id: string): Card =>
  creature(id)
    ? card(id)
    : {
        id,
        name: say(soundOf(`${id}.mp3`).name),
        art: (
          <svg viewBox="0 0 140 90" width="130" height="84" aria-hidden="true">
            <Drawn id={id} />
          </svg>
        ),
      };

export default function F142({ data, finish }: ActivityProps) {
  const d = data as Data;
  const [post, setPost] = useState(0);
  const [turn, setTurn] = useState(3);
  const [heard, setHeard] = useState<string | null>(null);
  const [got, setGot] = useState<string[]>([]);
  const [tried, setTried] = useState<string[]>([]);
  const [hint, setHint] = useState(false);
  const p = d.list[post];
  const dir = ((turn % 8) + 8) % 8;
  const near = Math.min(...p.calls.map((c) => apart(c.at, dir)));
  const level = near === 0 ? 2 : near === 1 ? 1 : 0;
  const call = p.calls.find((c) => c.at === dir);
  const who = call && soundOf(call.file);
  const known = !!call && got.includes(call.file);
  const all = p.calls.every((c) => got.includes(c.file));
  useEffect(() => {
    for (const c of d.list[post].calls) void recording(c.file);
  }, [d, post]);
  const aim = (n: number) => {
    setTurn(n);
    setHeard(null);
    setTried([]);
    setHint(false);
  };
  const options = call
    ? shuffled(
        [
          keyOf(call.file),
          ...shuffled(
            [...p.others, ...p.calls.filter((c) => c !== call).map((c) => keyOf(c.file))],
            post * 7 + call.at + 3,
          ).slice(0, 3),
        ],
        post + call.at * 5 + 2,
      )
    : [];
  const cut = hint ? options.filter((o) => !call || o !== keyOf(call.file)).slice(0, 2) : [];
  return (
    <>
      <p>
        <Say text={d.how} /> <ReadButton small text={d.how} />
      </p>
      <Choice
        label={say(d.posts)}
        value={post}
        options={d.list.map((x, i) => ({ value: i, label: say(x.name) }))}
        set={(i) => {
          setPost(i);
          aim(3);
        }}
      />
      <div className="b-two">
        <div>
          <svg
            className="b-pic"
            viewBox="0 0 320 300"
            role="img"
            aria-label={`${say(d.dial)} ${say(d.facing)} ${say(d.dirs[dir])}. ${say(d.strength[level])}`}
            style={{ maxWidth: 400 }}
          >
            <defs>
              <radialGradient id="dialg">
                <stop offset="0" stopColor="#1a7590" />
                <stop offset="1" stopColor="#062a38" />
              </radialGradient>
            </defs>
            <circle cx="160" cy="150" r="142" fill="#c9962e" />
            <circle cx="160" cy="150" r="130" fill="url(#dialg)" stroke="#6d490a" strokeWidth="3" />
            {[45, 80, 112].map((r) => (
              <circle key={r} cx="160" cy="150" r={r} fill="none" stroke="#8fe0ee" strokeOpacity="0.35" />
            ))}
            {d.dirs.map((x, i) => {
              const a = (i * Math.PI) / 4;
              return (
                <g key={i}>
                  <line
                    x1={160 + Math.sin(a) * 116}
                    y1={150 - Math.cos(a) * 116}
                    x2={160 + Math.sin(a) * 128}
                    y2={150 - Math.cos(a) * 128}
                    stroke="#fff"
                    strokeWidth="3"
                  />
                  {i % 2 === 0 && (
                    <text
                      x={160 + Math.sin(a) * 100}
                      y={155 - Math.cos(a) * 100}
                      fill="#fff"
                      fontSize="16"
                      fontWeight="800"
                      textAnchor="middle"
                    >
                      {say(x)[0].toUpperCase()}
                    </text>
                  )}
                </g>
              );
            })}
            {p.calls
              .filter((c) => got.includes(c.file))
              .map((c) => {
                const a = (c.at * Math.PI) / 4;
                return soundOf(c.file).creature ? (
                  <image
                    key={c.file}
                    href={`${import.meta.env.BASE_URL}thumbs/${keyOf(c.file)}.webp`}
                    x={160 + Math.sin(a) * 68 - 28}
                    y={150 - Math.cos(a) * 68 - 21}
                    width="56"
                    height="42"
                  />
                ) : (
                  <g
                    key={c.file}
                    transform={`translate(${160 + Math.sin(a) * 68 - 28} ${150 - Math.cos(a) * 68 - 18}) scale(0.4)`}
                  >
                    <Drawn id={keyOf(c.file)} />
                  </g>
                );
              })}
            <g
              style={{
                transform: `rotate(${turn * 45}deg)`,
                transformOrigin: '160px 150px',
                transition: 'transform .35s',
              }}
            >
              <path d="M160 150 L118 36 Q160 22 202 36z" fill="#ffd873" fillOpacity="0.26" />
              <path d="M160 40 l13 26 h-9 v66 h-8 v-66 h-9z" fill="#ffd873" stroke="#6d490a" />
              <rect
                x="146"
                y="132"
                width="28"
                height="42"
                rx="14"
                fill="#f3efe2"
                stroke="#6d490a"
                strokeWidth="2"
              />
            </g>
          </svg>
          <div className="row wrap">
            <Button onClick={() => aim(turn - 1)}>
              ↺ <Say text={d.left} />
            </Button>
            <Button onClick={() => aim(turn + 1)}>
              ↻ <Say text={d.right} />
            </Button>
          </div>
        </div>
        <div>
          <div aria-live="polite">
            <p>
              <Say text={d.facing} />:{' '}
              <b>
                <Say text={d.dirs[dir]} />
              </b>
            </p>
            <p>
              <Say text={d.bars} />{' '}
              <svg width="96" height="34" viewBox="0 0 96 34" aria-hidden="true">
                {[0, 1, 2, 3, 4].map((i) => (
                  <rect
                    key={i}
                    x={i * 19}
                    y={26 - i * 6}
                    width="14"
                    height={8 + i * 6}
                    rx="3"
                    fill={i < [1, 3, 5][level] ? '#0b6078' : 'none'}
                    stroke="#0c2b38"
                    strokeWidth="1.5"
                  />
                ))}
              </svg>{' '}
              <b>
                <Say text={d.strength[level]} />
              </b>
            </p>
          </div>
          {call && !heard && !known && (
            <Button
              kind="main"
              icon="play"
              onClick={() => {
                setHeard(call.file);
                void playRecording(call.file);
              }}
            >
              <Say text={d.play} />
            </Button>
          )}
          {call && (heard || known) && (
            <>
              <Pattern file={call.file} label={known ? say(who!.name) : '?'} />
              <Button icon="play" onClick={() => void playRecording(call.file)}>
                <Say text={d.play} />
              </Button>
            </>
          )}
          {known && (
            <Good>
              <b>{face(keyOf(call.file)).name}</b>
              <p>
                <Say text={who!.what} /> <ReadButton small text={who!.what} />
              </p>
              <Source id={who!.source} />
              {!heard && (
                <p>
                  <Say text={d.known} />
                </p>
              )}
            </Good>
          )}
        </div>
      </div>
      {call && heard && !known && (
        <>
          <h3>
            <Say text={d.who} />
          </h3>
          <Cards
            list={options.map(face)}
            tried={[...tried, ...cut]}
            onPick={(id) => {
              if (id === keyOf(call.file)) {
                const next = [...got, call.file];
                setGot(next);
                play('collect');
                if (p.calls.every((c) => next.includes(c.file))) finish();
              } else {
                setTried([...tried, id]);
                play('hint');
              }
            }}
          />
          <div aria-live="polite">
            {tried.length > 0 && (
              <p className="note">
                <Say text={d.wrong} />
              </p>
            )}
            {hint && (
              <p className="note">
                <Say text={call.hint} /> <Say text={d.cut} /> <ReadButton small text={call.hint} />
              </p>
            )}
          </div>
          {!hint && (
            <Button onClick={() => setHint(true)}>
              <Say text={d.hint} />
            </Button>
          )}
        </>
      )}
      {all && (
        <Good>
          <Say text={d.all} />
        </Good>
      )}
      <h3>
        <Say text={d.log} />
      </h3>
      {got.length === 0 && (
        <p>
          <Say text={d.nobody} />
        </p>
      )}
      <ul className="b-cards">
        {got.map((f) => (
          <li key={f} style={{ textAlign: 'center' }}>
            {face(keyOf(f)).art ?? <Pic id={keyOf(f)} size={120} alt="" />}
            <br />
            {face(keyOf(f)).name}
          </li>
        ))}
      </ul>
      <p>
        <small>
          <Say text={d.real} />
        </small>
      </p>
    </>
  );
}

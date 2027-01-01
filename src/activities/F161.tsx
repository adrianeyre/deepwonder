import { useState } from 'react';
import { z } from 'zod';
import { Line, blob, fill, sea, spot, usePictures, type Note, type Text } from './c-shared';
import { Button, Drawing, Good, Icon, ReadButton, Say, useMade, type ActivityProps } from './kit';
import { captain } from '../audio/speech';
import { play } from '../audio/sound';
import { say } from '../content';

interface Clue {
  id: string;
  name: Text;
  tool: Parameters<typeof Icon>[0]['name'];
  say: Text;
}
interface Idea {
  id: string;
  name: Text;
  fits: boolean;
  clue: string;
  why: Text;
}
type Data = { clues: Clue[]; ideas: Idea[]; facts: Note[]; hope: Note[]; spots: Text[] } & Record<
  | 'start'
  | 'made'
  | 'look'
  | 'found'
  | 'more'
  | 'weigh'
  | 'idea'
  | 'fits'
  | 'not'
  | 'think'
  | 'scene'
  | 'after'
  | 'then'
  | 'now'
  | 'sound'
  | 'many'
  | 'few'
  | 'solved'
  | 'help'
  | 'place'
  | 'end'
  | 'again',
  Text
>;
const Shape = z.object({
  seen: z.array(z.string()),
  judged: z.array(z.string()),
  speakers: z.array(z.number()),
});
const EMPTY = { seen: [], judged: [], speakers: [] };
const FISH = ['clownfish', 'parrotfish', 'king-angelfish'];

/** Loudness against time: many sharp clicks for a busy reef, hardly any for a quiet one. */
function Clicks({ busy, name, note }: { busy: number; name: string; note: Text }) {
  return (
    <figure className="c-clicks">
      <svg viewBox="0 0 300 70" role="img" aria-label={`${name} ${say(note)}`} width="100%">
        <rect width="300" height="70" rx="8" fill="#062a38" />
        {Array.from({ length: 74 }, (_, i) => {
          const v = 2 + (spot(i, 3) < busy / 100 ? spot(i, 7) * 28 : spot(i, 5) * 2);
          return (
            <path key={i} d={`M${6 + i * 3.9} ${35 - v}V${35 + v}`} stroke="#7fe0d0" strokeWidth="2.2" />
          );
        })}
      </svg>
      <figcaption>{name}</figcaption>
    </figure>
  );
}
export default function F161({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [m, save] = useMade('F161', Shape, EMPTY);
  const [msg, setMsg] = useState<Text | null>(null);
  const pic = usePictures(FISH);
  const all = m.seen.length === d.clues.length;
  const solved = d.ideas.every((i) => m.judged.includes(i.id));
  const back = m.speakers.length;
  return (
    <>
      <Drawing
        height={340}
        label={say(back ? d.after : d.scene)}
        draw={(g, s, w, h) => {
          sea(g, s, w, h, 0, '#54b8cf', '#0c5a78');
          fill(g, 0, h * 0.8, w, h * 0.2, '#d8c79c', '#a99468');
          const life = back / 3;
          for (let i = 0; i < 19; i++) {
            const x = (i / 18) * w + spot(i) * 16;
            const y = h * (0.82 + spot(i, 2) * 0.1);
            const alive = spot(i, 6) < life * 0.75;
            const c = alive ? ['#d9727f', '#dd9a48', '#8a78bd'][i % 3] : i % 4 === 0 ? '#9a8f63' : '#f1eee3';
            g.strokeStyle = c;
            g.lineCap = 'round';
            if (i % 2) {
              for (let k = -3; k <= 3; k++) {
                g.lineWidth = 9;
                g.beginPath();
                g.moveTo(x, y + 10);
                g.lineTo(x + k * 12, y - 46 + Math.abs(k) * 7);
                g.stroke();
              }
            } else {
              blob(g, x, y, 34, 26, c);
              g.lineWidth = 2;
              g.strokeStyle = 'rgba(0,0,0,0.14)';
              for (let k = 1; k < 4; k++) {
                g.beginPath();
                g.ellipse(x, y, k * 9, 25, 0, 0, 7);
                g.stroke();
              }
            }
          }
          for (let i = 0; i < 2 + back * 5; i++)
            pic(
              g,
              FISH[i % 3],
              ((spot(i, 9) * w + s * (9 + (i % 4) * 3)) % (w + 100)) - 50,
              h * (0.18 + spot(i, 4) * 0.5),
              54 + (i % 3) * 14,
            );
          m.speakers.forEach((k) => {
            const x = w * (0.2 + k * 0.3);
            const y = h * 0.8;
            g.fillStyle = '#22333b';
            g.fillRect(x - 17, y - 34, 34, 46);
            blob(g, x, y - 14, 12, 12, '#8fb3bf');
            blob(g, x, y - 14, 5, 5, '#22333b');
            g.strokeStyle = 'rgba(255,255,255,0.65)';
            g.lineWidth = 3;
            for (let r = 0; r < 3; r++) {
              g.beginPath();
              g.arc(x, y - 14, 22 + r * 18 + ((s * 8) % 18), 3.6, 5.8);
              g.stroke();
            }
          });
        }}
      />
      <p className="lead">
        <Say text={d.start} /> <ReadButton small text={d.start} />
      </p>
      <small>
        <Say text={d.made} />
      </small>
      <h3>
        <Say text={d.look} />
      </h3>
      <div className="row c-row">
        {d.clues.map((c) => (
          <Button
            key={c.id}
            icon={m.seen.includes(c.id) ? 'tick' : c.tool}
            aria-pressed={m.seen.includes(c.id)}
            onClick={() => {
              play('scan');
              captain(c.say, true);
              if (!m.seen.includes(c.id)) save({ ...m, seen: [...m.seen, c.id] });
            }}
          >
            <Say text={c.name} />
          </Button>
        ))}
      </div>
      {m.seen.length > 0 && (
        <div className="c-page" aria-live="polite">
          <h4>
            <Say text={d.found} />
          </h4>
          {m.seen.includes('listen') && (
            <div className="c-two">
              <Clicks busy={82} note={d.many} name={`${say(d.sound)}: ${say(d.then)}`} />
              <Clicks busy={12} note={d.few} name={`${say(d.sound)}: ${say(d.now)}`} />
            </div>
          )}
          <ul>
            {d.clues
              .filter((c) => m.seen.includes(c.id))
              .map((c) => (
                <li key={c.id}>
                  <Say text={c.say} /> <ReadButton small text={c.say} />
                </li>
              ))}
          </ul>
        </div>
      )}
      <h3>
        <Say text={d.idea} />
      </h3>
      <p>
        <Say text={all ? d.weigh : d.more} />
      </p>
      <ul className="c-path">
        {d.ideas.map((i) => {
          const done = m.judged.includes(i.id);
          return (
            <li key={i.id}>
              <b>
                <Say text={i.name} />
              </b>
              {done ? (
                <p>
                  <Icon name={i.fits ? 'tick' : 'close'} size={18} /> <Say text={i.why} />
                </p>
              ) : (
                <div className="row c-row">
                  {[true, false].map((v) => (
                    <Button
                      key={String(v)}
                      disabled={!all}
                      onClick={() => {
                        if (v !== i.fits) {
                          play('hint');
                          setMsg(d.clues.find((c) => c.id === i.clue)!.say);
                          return;
                        }
                        play('right');
                        captain(i.why, true);
                        setMsg(null);
                        save({ ...m, judged: [...m.judged, i.id] });
                      }}
                    >
                      <Say text={v ? d.fits : d.not} />
                    </Button>
                  ))}
                </div>
              )}
            </li>
          );
        })}
      </ul>
      <div aria-live="polite">
        {msg && (
          <p className="note">
            <Say text={d.think} /> <Say text={msg} />
          </p>
        )}
      </div>
      {solved && (
        <>
          <Good>
            <h3>
              <Say text={d.solved} />
            </h3>
            {d.facts.map((f, i) => (
              <Line key={i} note={f} />
            ))}
          </Good>
          <p className="lead">
            <Say text={d.help} />
          </p>
          <div className="row c-row">
            {d.spots.map((s, i) => (
              <Button
                key={i}
                icon="sonar"
                disabled={m.speakers.includes(i)}
                onClick={() => {
                  play('sonar');
                  const speakers = [...m.speakers, i];
                  save({ ...m, speakers });
                  if (speakers.length === 3) finish();
                }}
              >
                <Say text={d.place} />: <Say text={s} />
              </Button>
            ))}
          </div>
          {back === 3 && (
            <Good>
              <p className="lead">
                <Say text={d.end} />
              </p>
              {d.hope.map((f, i) => (
                <Line key={i} note={f} />
              ))}
              <Button icon="again" onClick={() => save(EMPTY)}>
                <Say text={d.again} />
              </Button>
            </Good>
          )}
        </>
      )}
    </>
  );
}

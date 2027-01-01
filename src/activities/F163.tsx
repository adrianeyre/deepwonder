import { useState } from 'react';
import { z } from 'zod';
import { Line, blob, fill, spot, type Note, type Text } from './c-shared';
import { Button, Drawing, Good, Icon, ReadButton, Say, useMade, type ActivityProps } from './kit';
import { captain } from '../audio/speech';
import { play } from '../audio/sound';
import { say } from '../content';
import { useProfile } from '../game/store';

interface Part {
  id: string;
  word: string;
  mean: Text;
  needs: string;
}
type Data = {
  tools: { id: string; icon: Parameters<typeof Icon>[0]['name']; name: Text; say: Text }[];
  genus: Part[];
  species: Part[];
  facts: Note[];
} & Record<
  | 'label'
  | 'tag'
  | 'scene'
  | 'study'
  | 'notes'
  | 'all'
  | 'name'
  | 'first'
  | 'second'
  | 'yours'
  | 'means'
  | 'save'
  | 'saved'
  | 'by'
  | 'how',
  Text
>;
const Shape = z.object({
  known: z.array(z.string()),
  genus: z.string(),
  species: z.string(),
  named: z.boolean(),
});
export default function F163({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [m, save] = useMade('F163', Shape, { known: [], genus: '', species: '', named: false });
  const who = useProfile()?.name;
  const [dark, setDark] = useState(false);
  const [ruler, setRuler] = useState(false);
  const all = m.known.length === d.tools.length;
  const g1 = d.genus.find((x) => x.id === m.genus);
  const s1 = d.species.find((x) => x.id === m.species);
  return (
    <>
      <p className="c-tag">
        <Say text={d.tag} />
      </p>
      <p>
        <Say text={d.label} /> <ReadButton small text={d.label} />
      </p>
      <Drawing
        height={360}
        label={say(d.scene)}
        draw={(g, s, w, h) => {
          fill(g, 0, 0, w, h, dark ? '#020a12' : '#1b5a78', dark ? '#010409' : '#06283a');
          for (let i = 0; i < 40; i++)
            blob(
              g,
              (spot(i) * w + s * 2) % w,
              (spot(i, 2) * h + s * 3) % h,
              1.6,
              1.6,
              'rgba(255,255,255,0.35)',
            );
          const x = w * 0.42;
          const y = h * 0.48 + Math.sin(s * 0.9) * 9;
          const flap = Math.sin(s * 1.5);
          const skin = (a: number) => (dark ? `rgba(70,120,150,${a * 0.35})` : `rgba(214,236,244,${a})`);
          // Tail: a long ribbon that follows the body.
          g.lineCap = 'round';
          for (let i = 0; i < 26; i++) {
            const tx = x + 88 + i * 8.6;
            const ty = y + Math.sin(s * 1.6 - i * 0.25) * i * 0.8;
            blob(g, tx, ty, 9, 11 * (1 - i / 29), skin(0.55));
          }
          // Two wide fins.
          for (const k of [-1, 1]) {
            g.fillStyle = skin(0.42);
            g.strokeStyle = skin(0.9);
            g.lineWidth = 2;
            g.beginPath();
            g.moveTo(x - 48, y + k * 12);
            g.bezierCurveTo(
              x - 70,
              y + k * (90 + flap * 32),
              x + 34,
              y + k * (132 + flap * 42),
              x + 66,
              y + k * (96 + flap * 30),
            );
            g.quadraticCurveTo(x + 52, y + k * 44, x + 74, y + k * 14);
            g.fill();
            g.stroke();
            for (let r = 1; r < 5; r++) {
              g.beginPath();
              g.moveTo(x - 36 + r * 20, y + k * 15);
              g.quadraticCurveTo(
                x - 40 + r * 22,
                y + k * 60,
                x - 34 + r * 21,
                y + k * (84 + flap * 24 - Math.abs(r - 2.6) * 9),
              );
              g.stroke();
            }
          }
          blob(g, x, y, 96, 30, skin(0.6));
          blob(g, x - 12, y + 3, 40, 12, dark ? 'rgba(190,80,60,0.18)' : 'rgba(226,120,92,0.55)');
          g.strokeStyle = skin(0.95);
          g.lineWidth = 2;
          g.beginPath();
          g.ellipse(x, y, 96, 30, 0, 0, 7);
          g.stroke();
          for (let i = 0; i < 9; i++) {
            const lx = x - 70 + i * 18;
            for (const k of [-1, 1]) {
              const ly = y + k * 19 * Math.sqrt(Math.max(0.1, 1 - ((lx - x) / 100) ** 2));
              if (dark) {
                const r = g.createRadialGradient(lx, ly, 1, lx, ly, 15);
                r.addColorStop(0, 'rgba(120,215,255,0.95)');
                r.addColorStop(1, 'rgba(40,140,255,0)');
                g.fillStyle = r;
                g.fillRect(lx - 15, ly - 15, 30, 30);
              }
              blob(g, lx, ly, 3.4, 3.4, dark ? '#d6f5ff' : '#4aa3d8');
            }
          }
          blob(g, x - 74, y - 7, 9, 9, '#0a1c26');
          blob(g, x - 77, y - 10, 3, 3, '#fff');
          g.strokeStyle = skin(0.9);
          for (const k of [-1, 1]) {
            g.beginPath();
            g.moveTo(x - 92, y + k * 5);
            g.quadraticCurveTo(x - 128, y + k * 14, x - 142, y + k * (28 + Math.sin(s * 2) * 5));
            g.stroke();
          }
          if (ruler) {
            const a = x - 96;
            const b = x + 310;
            g.fillStyle = '#f2d98a';
            g.fillRect(a, h - 52, b - a, 30);
            g.fillStyle = '#22333b';
            g.font = '700 14px Atkinson, sans-serif';
            g.textAlign = 'center';
            for (let c = 0; c <= 24; c++) {
              const cx = a + ((b - a) * c) / 24;
              g.fillRect(cx, h - 52, 1.5, c % 4 ? 8 : 13);
              if (c % 8 === 0 && c) g.fillText(`${c}`, cx - (c === 24 ? 11 : 0), h - 26);
            }
          }
        }}
      />
      <h3>
        <Say text={d.study} />
      </h3>
      <div className="row c-row">
        {d.tools.map((x) => (
          <Button
            key={x.id}
            icon={x.icon}
            aria-pressed={m.known.includes(x.id)}
            onClick={() => {
              play('scan');
              captain(x.say, true);
              setDark(x.id === 'light' ? !dark : false);
              setRuler(x.id === 'measure' ? !ruler : false);
              if (!m.known.includes(x.id)) save({ ...m, known: [...m.known, x.id] });
            }}
          >
            <Say text={x.name} />
          </Button>
        ))}
      </div>
      {m.known.length > 0 && (
        <div className="c-page" aria-live="polite">
          <h4>
            <Say text={d.notes} />
          </h4>
          <ul>
            {d.tools
              .filter((x) => m.known.includes(x.id))
              .map((x) => (
                <li key={x.id}>
                  <Say text={x.say} /> <ReadButton small text={x.say} />
                </li>
              ))}
          </ul>
        </div>
      )}
      <h3>
        <Say text={d.name} />
      </h3>
      {!all ? (
        <p className="note">
          <Say text={d.all} />
        </p>
      ) : (
        <>
          {(['genus', 'species'] as const).map((k) => (
            <fieldset className="choice" key={k}>
              <legend>
                <Say text={k === 'genus' ? d.first : d.second} />
              </legend>
              <div>
                {d[k].map((x) => (
                  <button
                    key={x.id}
                    type="button"
                    aria-pressed={m[k] === x.id}
                    onClick={() => save({ ...m, [k]: x.id, named: false })}
                  >
                    <i lang="la">{x.word}</i>
                    <br />
                    <small>
                      <Say text={x.mean} />
                    </small>
                  </button>
                ))}
              </div>
            </fieldset>
          ))}
          {g1 && s1 && (
            <div className="c-page" aria-live="polite">
              <p className="eyebrow">
                <Say text={d.yours} />
              </p>
              <p className="lead">
                <i lang="la">
                  {g1.word} {s1.word}
                </i>
              </p>
              <p>
                <Say text={d.means} />: <Say text={g1.mean} />, <Say text={s1.mean} />.{' '}
                {who && (
                  <>
                    <Say text={d.by} /> {who}.
                  </>
                )}
              </p>
              <span className="c-tag">
                <Say text={d.tag} />
              </span>
              <div>
                {m.named ? (
                  <Good>
                    <Say text={d.saved} />
                  </Good>
                ) : (
                  <Button
                    kind="main"
                    icon="tick"
                    onClick={() => {
                      save({ ...m, named: true });
                      play('reward');
                      finish();
                    }}
                  >
                    <Say text={d.save} />
                  </Button>
                )}
              </div>
            </div>
          )}
        </>
      )}
      <h3>
        <Say text={d.how} />
      </h3>
      {d.facts.map((f, i) => (
        <Line key={i} note={f} />
      ))}
    </>
  );
}

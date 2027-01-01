import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Cards, Line, blob, fill, spot, usePictures, type Note, type Text } from './c-shared';
import { Button, Drawing, Pic, ReadButton, Say, type ActivityProps } from './kit';
import { creature, say } from '../content';

type Place = 'reef' | 'antarctic' | 'deep';
interface Tale {
  id: string;
  art: Place;
  lines: Text[];
  facts: Note[];
}
type Data = { tales: Tale[]; places: Record<Place, Text> } & Record<
  'choose' | 'dim' | 'bright' | 'true' | 'night' | 'offline',
  Text
>;
const SKY: Record<Place, [string, string]> = {
  reef: ['#1c4a63', '#0a2233'],
  antarctic: ['#2a4d68', '#0c2030'],
  deep: ['#0a1a28', '#03080e'],
};
export default function F188({ data, finish }: ActivityProps) {
  const d = data as unknown as Data;
  const [id, setId] = useState<string | null>(null);
  const [heard, setHeard] = useState<string[]>([]);
  const [dim, setDim] = useState(false);
  const box = useRef<HTMLDialogElement>(null);
  const pic = usePictures(id ? [id] : []);
  const t = d.tales.find((x) => x.id === id);
  useEffect(() => {
    if (dim) box.current?.showModal();
  }, [dim]);
  const words = t && (
    <>
      <h3>{creature(t.id).name}</h3>
      {t.lines.map((l, i) => (
        <p key={i} className="lead">
          <Say text={l} />
        </p>
      ))}
      <p>
        <i>
          <Say text={d.night} />
        </i>
      </p>
      <ReadButton text={[...t.lines, d.night]} />
    </>
  );
  return (
    <>
      {t && (
        <article key={t.id}>
          <Drawing
            height={270}
            label={creature(t.id).name}
            draw={(g, s, w, h) => {
              fill(g, 0, 0, w, h, ...SKY[t.art]);
              if (t.art !== 'deep') {
                blob(g, w * 0.82, 48, 22, 22, 'rgba(244,238,210,0.9)');
                for (let i = 0; i < 6; i++)
                  blob(
                    g,
                    w * 0.82 + Math.sin(s * 0.4 + i) * 16,
                    96 + i * 15,
                    38 - i * 4,
                    2,
                    `rgba(244,238,210,${0.22 - i * 0.03})`,
                  );
              }
              for (let i = 0; i < 34; i++)
                blob(
                  g,
                  spot(i) * w,
                  (spot(i, 2) * h + s * (t.art === 'deep' ? 3 : 1)) % h,
                  1.4,
                  1.4,
                  `rgba(255,255,255,${0.2 + 0.15 * Math.sin(s * 0.5 + i)})`,
                );
              g.fillStyle = t.art === 'antarctic' ? '#8fb0c4' : '#0a1c26';
              g.beginPath();
              g.moveTo(0, h);
              for (let x = 0; x <= w; x += 20) g.lineTo(x, h - 24 - Math.sin(x / 80) * 9 - spot(x) * 5);
              g.lineTo(w, h);
              g.fill();
              pic(g, t.id, w * 0.44 + Math.sin(s * 0.25) * 12, h * 0.55 + Math.sin(s * 0.5) * 6, 250);
              g.fillStyle = 'rgba(8,20,34,0.22)';
              g.fillRect(0, 0, w, h);
            }}
          />
          <div className="c-page">{words}</div>
          <Button icon="light" onClick={() => setDim(true)}>
            <Say text={d.dim} />
          </Button>
          <h4>
            <Say text={d.true} />
          </h4>
          {t.facts.map((f, i) => (
            <Line key={i} note={f} />
          ))}
        </article>
      )}
      {dim &&
        createPortal(
          <dialog
            ref={box}
            className="c-dim"
            aria-label={t && creature(t.id).name}
            onClose={() => setDim(false)}
          >
            {words}
            <Button icon="light" onClick={() => box.current?.close()}>
              <Say text={d.bright} />
            </Button>
          </dialog>,
          document.body,
        )}
      <h3>
        <Say text={d.choose} />
      </h3>
      {(['reef', 'antarctic', 'deep'] as const).map((p) => (
        <section key={p} aria-label={say(d.places[p])}>
          <h4>
            <Say text={d.places[p]} />
          </h4>
          <Cards
            items={d.tales
              .filter((x) => x.art === p)
              .map((x) => ({ id: x.id, name: { easy: creature(x.id).name, full: creature(x.id).name } }))}
            value={id}
            label={d.places[p]}
            seen={heard}
            picture={(x) => <Pic id={x.id} size={96} alt="" />}
            set={(x) => {
              setId(x);
              setHeard([...new Set([...heard, x])]);
              finish();
              document.querySelector('.panel-body')?.scrollTo({ top: 0, behavior: 'instant' });
            }}
          />
        </section>
      ))}
      <p>
        <small>
          <Say text={d.offline} />
        </small>
      </p>
    </>
  );
}
